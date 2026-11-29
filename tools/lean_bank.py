#!/usr/bin/env python3
"""Tooling for the Lean problem bank, following docs/specs/lean-problems.md.

Standard library only, Python 3.9+, one file (it runs under `python3 -I`, so
it imports no sibling module).  ROOT (default ".") is the repository root and
the bank is ROOT/lean.  A missing lean/ directory is an empty bank: validation
passes, --wanted prints nothing and --table prints only the table header.

Text checks run on the raw file text, with only the header block excluded.
That is strict on purpose: a solution that mentions "sorry" in a comment is
rejected, and that is acceptable.
"""
import argparse
import json
import os
import re
import subprocess
import sys

BANK_DIR = "lean"
WITHDRAWN = "lean/withdrawn.txt"

# Paths under lean/ that never change after they are merged (spec 7).
FROZEN_PREFIXES = ("lean/Problems/", "lean/Rtsc/")
FROZEN_FILES = ("lean/lakefile.toml", "lean/lake-manifest.json", "lean/lean-toolchain")

PERMITTED_AXIOMS = ["propext", "Quot.sound", "Classical.choice"]

# (regex, flags, description) for solution files.
BANNED_IN_SOLUTIONS = (
    (r"\bsorry\b", 0, "sorry"),
    (r"\badmit\b", 0, "admit"),
    (r"\bnative_decide\b", 0, "native_decide"),
    (r"^\s*axiom\b", re.MULTILINE, "axiom"),
    (r"implemented_by", 0, "implemented_by"),
    (r"\bextern\b", 0, "extern"),
)

ID_RE = re.compile(r"^[ABCD][0-9]{2}$")
NAME_RE = re.compile(r"^[ABCD][0-9]{2}[A-Z][A-Za-z0-9]*$")
THEOREM_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_']*(\.[A-Za-z_][A-Za-z0-9_']*)+$")
# An import line: optional module-system modifiers (`public`, `private`, `meta`),
# `import`, an optional `all`, then one or more module names. Lean accepts several
# modules on one line, so every name on the line is checked.
IMPORT_RE = re.compile(r"^[ \t]*(?:(?:public|private|meta)[ \t]+)*import(?:[ \t]+all)?\b(.*)$",
                       re.MULTILINE)
DECL_RE = re.compile(r"^(?:theorem|lemma)\s+([^\s(\[{:]+)", re.MULTILINE)
# A definition in a problem file. Every definition a statement uses belongs in
# lean/Rtsc/Defs, which is frozen and shared by the problem and its solution.
DEFINITION_RE = re.compile(
    r"^[ \t]*(?:@\[[^\]\n]*\][ \t]*)?(?:(?:noncomputable|private|protected|partial|nonrec)[ \t]+)*"
    r"(def|abbrev|instance|structure|inductive|class|axiom|opaque)\b",
    re.MULTILINE,
)
WITHDRAWN_RE = re.compile(r"^([ABCD][0-9]{2}) (.{1,200})$")

HEADER_KEYS = ("id", "title", "tier", "theorems")
HEADER_LINES = 6  # "/-", four key lines, "-/"

TABLE_HEADER = "| Id | Tier | Status | Problem |\n|---|---|---|---|"
README_START = "<!-- problems:start -->"
README_END = "<!-- problems:end -->"
REGENERATE = "regenerate with: python3 tools/lean_bank.py --table"

IMPORT_PREFIXES = ("Mathlib.", "Rtsc.Defs.")


class Problem:
    def __init__(self, name, pid, title, tier, theorems):
        self.name = name
        self.id = pid
        self.title = title
        self.tier = tier
        self.theorems = theorems
        self.status = "open"


# ---------------------------------------------------------------- helpers

def read_text(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def list_lean(directory):
    if not os.path.isdir(directory):
        return []
    return sorted(n for n in os.listdir(directory) if n.endswith(".lean"))


def rel(root, path):
    return os.path.relpath(path, root).replace(os.sep, "/")


def has_header_shape(lines):
    return (
        len(lines) >= HEADER_LINES
        and lines[0] == "/-"
        and lines[HEADER_LINES - 1] == "-/"
        and all(lines[i + 1].startswith(k + ":") for i, k in enumerate(HEADER_KEYS))
    )


def strip_header(text):
    """The text without a leading header block, if it has one."""
    lines = text.split("\n")
    if has_header_shape(lines):
        return "\n".join(lines[HEADER_LINES:])
    return text


def strip_comments(text):
    """The text with Lean comments blanked out: `--` to the end of the line, and
    `/- ... -/` blocks, which nest. Newlines are kept, so lines stay where they were.
    Declaration checks read this text, so a commented-out declaration does not
    count and a comment line starting with a keyword is not a declaration. The
    banned-word and `sorry` checks read the raw text and stay strict."""
    out = []
    depth = 0
    i, n = 0, len(text)
    while i < n:
        two = text[i:i + 2]
        if depth == 0 and two == "--":
            while i < n and text[i] != "\n":
                out.append(" ")
                i += 1
        elif two == "/-":
            depth += 1
            out.append("  ")
            i += 2
        elif depth > 0 and two == "-/":
            depth -= 1
            out.append("  ")
            i += 2
        else:
            ch = text[i]
            out.append(ch if depth == 0 or ch == "\n" else " ")
            i += 1
    return "".join(out)


def parse_header(text):
    """Returns (fields, errors); fields maps each key to its raw value."""
    lines = text.split("\n")
    if lines[0] != "/-":
        return None, ["header: the file must begin with the line '/-'"]
    fields = {}
    for i, key in enumerate(HEADER_KEYS):
        line = lines[i + 1] if i + 1 < len(lines) else ""
        prefix = key + ": "
        if not line.startswith(prefix):
            return None, ["header: line %d must start with '%s'" % (i + 2, prefix)]
        fields[key] = line[len(prefix):]
    if len(lines) < HEADER_LINES or lines[HEADER_LINES - 1] != "-/":
        return None, ["header: line %d must be '-/'" % HEADER_LINES]
    return fields, []


def declares(text, name):
    pattern = r"^theorem\s+" + re.escape(name) + r"(?=[\s({\[:]|$)"
    return re.search(pattern, text, re.MULTILINE) is not None


def import_errors(text):
    errors = []
    for m in IMPORT_RE.finditer(text):
        modules = m.group(1).split("--", 1)[0].split()
        if not modules:
            errors.append("an import line names no module")
        for module in modules:
            if module == "Mathlib" or module.startswith(IMPORT_PREFIXES):
                continue
            errors.append("import of '%s' is not allowed" % module)
    return errors


# ------------------------------------------------------------- validation

def check_problem(root, filename, errors, problems, seen_ids):
    path = os.path.join(root, BANK_DIR, "Problems", filename)
    shown = rel(root, path)

    def err(msg):
        errors.append((shown, msg))

    name = filename[: -len(".lean")]
    ok = True
    if not NAME_RE.match(name):
        err("file name must match ^[ABCD][0-9]{2}[A-Z][A-Za-z0-9]*$")
        ok = False
    try:
        text = read_text(path)
    except (OSError, UnicodeDecodeError) as e:
        err("cannot read: %s" % e)
        return
    fields, header_errors = parse_header(text)
    for msg in header_errors:
        err(msg)
    if fields is None:
        return

    pid, title, tier = fields["id"], fields["title"], fields["tier"]
    if not ID_RE.match(pid):
        err("id %r must match ^[ABCD][0-9]{2}$" % pid)
        ok = False
    else:
        if not name.startswith(pid):
            err("file name must start with the id %s" % pid)
            ok = False
        if pid in seen_ids:
            err("id %s is already used by %s" % (pid, seen_ids[pid]))
            ok = False
        else:
            seen_ids[pid] = shown
    if not 1 <= len(title) <= 100:
        err("title must be 1-100 characters")
        ok = False
    if tier not in ("A", "B", "C", "D"):
        err("tier %r must be A, B, C or D" % tier)
        ok = False
    elif ID_RE.match(pid) and pid[0] != tier:
        err("id letter %s must equal tier %s" % (pid[0], tier))
        ok = False

    theorems = fields["theorems"].split(", ")
    if not 1 <= len(theorems) <= 10:
        err("theorems must list 1-10 names")
        ok = False
    for t in theorems:
        if not THEOREM_RE.match(t):
            err("theorem name %r must be fully qualified (contain a dot)" % t)
            ok = False
    if len(set(theorems)) != len(theorems):
        err("theorems lists a name twice")
        ok = False

    body = strip_header(text)
    code = strip_comments(body)
    for t in theorems:
        if THEOREM_RE.match(t) and not declares(code, t):
            err("listed theorem %s is not declared as 'theorem %s' at the start of a line" % (t, t))
    for m in DECL_RE.finditer(code):
        if m.group(1) not in theorems:
            err("declares %s, which the header does not list" % m.group(1))
    for m in DEFINITION_RE.finditer(code):
        err("declares a %s; definitions a problem uses belong in lean/Rtsc/Defs" % m.group(1))
    if re.search(r"\bsorry\b", body) is None:
        err("a problem file must contain sorry")
    for msg in import_errors(text):
        err(msg)

    if ok:
        problems[pid] = Problem(name, pid, title, tier, theorems)


def check_solution(root, filename, errors, problems_by_name):
    path = os.path.join(root, BANK_DIR, "Solutions", filename)
    shown = rel(root, path)

    def err(msg):
        errors.append((shown, msg))

    name = filename[: -len(".lean")]
    problem = problems_by_name.get(name)
    if problem is None:
        err("no matching problem lean/Problems/%s.lean" % name)
    try:
        text = read_text(path)
    except (OSError, UnicodeDecodeError) as e:
        err("cannot read: %s" % e)
        return
    body = strip_header(text)
    code = strip_comments(body)
    for pattern, flags, word in BANNED_IN_SOLUTIONS:
        if re.search(pattern, body, flags):
            err("banned word: %s" % word)
    for msg in import_errors(text):
        err(msg)
    if problem is not None:
        for t in problem.theorems:
            if not declares(code, t):
                err("does not declare the problem's theorem %s" % t)


def check_rtsc(root, errors):
    base = os.path.join(root, BANK_DIR, "Rtsc")
    for dirpath, _dirs, files in sorted(os.walk(base)):
        for f in sorted(files):
            if not f.endswith(".lean"):
                continue
            path = os.path.join(dirpath, f)
            try:
                text = read_text(path)
            except (OSError, UnicodeDecodeError) as e:
                errors.append((rel(root, path), "cannot read: %s" % e))
                continue
            for msg in import_errors(text):
                errors.append((rel(root, path), msg))


def check_withdrawn(root, problems, errors):
    """Returns the set of withdrawn ids."""
    path = os.path.join(root, WITHDRAWN)
    withdrawn = set()
    if not os.path.isfile(path):
        return withdrawn
    try:
        text = read_text(path)
    except (OSError, UnicodeDecodeError) as e:
        errors.append((WITHDRAWN, "cannot read: %s" % e))
        return withdrawn
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    for n, line in enumerate(lines, 1):
        m = WITHDRAWN_RE.match(line)
        if not m:
            errors.append((WITHDRAWN, "line %d must be '<ID> <reason>' with a reason of 1-200 characters" % n))
            continue
        wid = m.group(1)
        if wid in withdrawn:
            errors.append((WITHDRAWN, "line %d: %s is withdrawn twice" % (n, wid)))
        elif wid not in problems:
            errors.append((WITHDRAWN, "line %d: %s is not a problem" % (n, wid)))
        withdrawn.add(wid)
    return withdrawn


def load_bank(root):
    """Returns (problems by id, errors as (path, message) pairs)."""
    errors = []
    problems = {}
    if not os.path.isdir(os.path.join(root, BANK_DIR)):
        return problems, errors
    seen_ids = {}
    for f in list_lean(os.path.join(root, BANK_DIR, "Problems")):
        check_problem(root, f, errors, problems, seen_ids)
    by_name = {p.name: p for p in problems.values()}
    solved = set()
    for f in list_lean(os.path.join(root, BANK_DIR, "Solutions")):
        check_solution(root, f, errors, by_name)
        solved.add(f[: -len(".lean")])
    check_rtsc(root, errors)
    withdrawn = check_withdrawn(root, problems, errors)
    for p in problems.values():
        if p.id in withdrawn:
            p.status = "withdrawn"
        elif p.name in solved:
            p.status = "solved"
    return problems, errors


# ----------------------------------------------------------------- output

def table(problems):
    rows = [TABLE_HEADER]
    for pid in sorted(problems):
        p = problems[pid]
        title = p.title.replace("|", "\\|")
        rows.append("| %s | %s | %s | [%s](Problems/%s.lean) |" % (p.id, p.tier, p.status, title, p.name))
    return "\n".join(rows)


def wanted(problems):
    return [
        '- [ ] lean/%s: prove "%s" (tier %s)' % (p.id, p.title, p.tier)
        for pid, p in sorted(problems.items())
        if p.status == "open"
    ]


def check_readme(root, problems, errors):
    readme = "lean/README.md"
    path = os.path.join(root, readme)
    if not os.path.isfile(path):
        errors.append((readme, "missing; it must hold the problem table (%s)" % REGENERATE))
        return
    lines = read_text(path).split("\n")
    if README_START not in lines or README_END not in lines:
        errors.append((readme, "needs the lines %s and %s around the table" % (README_START, README_END)))
        return
    start, end = lines.index(README_START), lines.index(README_END)
    if end < start:
        errors.append((readme, "%s comes before %s" % (README_END, README_START)))
        return
    held = "\n".join(lines[start + 1:end]).strip("\n")
    if held != table(problems):
        errors.append((readme, "the problem table is out of date (%s)" % REGENERATE))


def validate(root):
    problems, errors = load_bank(root)
    if os.path.isdir(os.path.join(root, BANK_DIR)):
        check_readme(root, problems, errors)
    return sorted("%s: %s" % e for e in errors)


def comparator_config(problem):
    return {
        "challenge_module": "Problems." + problem.name,
        "solution_module": "Solutions." + problem.name,
        "theorem_names": problem.theorems,
        "permitted_axioms": PERMITTED_AXIOMS,
    }


# -------------------------------------------------------------------- git

def git(root, *args):
    result = subprocess.run(
        ["git", "-C", root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    if result.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), result.stderr.decode("utf-8", "replace").strip()))
    return result.stdout.decode("utf-8")


def name_status(root, base):
    """Returns (status letter, old path, new path) for each change under lean/."""
    out = git(root, "diff", "--name-status", "-z", "-M", base + "...HEAD", "--", BANK_DIR + "/")
    fields = out.split("\0")
    if fields[-1] == "":
        fields.pop()
    changes = []
    i = 0
    while i < len(fields):
        status = fields[i]
        if status[0] in "RC":
            changes.append((status[0], fields[i + 1], fields[i + 2]))
            i += 3
        else:
            changes.append((status[0], fields[i + 1], fields[i + 1]))
            i += 2
    return changes


def is_frozen(path):
    return path.startswith(FROZEN_PREFIXES) or path in FROZEN_FILES


def withdrawn_errors(root, base):
    try:
        old = git(root, "show", "%s:%s" % (base, WITHDRAWN))
        new = git(root, "show", "HEAD:" + WITHDRAWN)
    except RuntimeError as e:
        return ["%s: cannot compare old and new content (%s)" % (WITHDRAWN, e)]
    if not new.startswith(old) or (old != "" and not old.endswith("\n")):
        return ["%s: only appending whole lines is allowed" % WITHDRAWN]
    return []


def frozen_errors(root, base):
    verbs = {"M": "modified", "D": "deleted", "R": "renamed", "C": "copied", "T": "modified"}
    errors = []
    for status, old, _new in name_status(root, base):
        if status not in verbs:
            continue  # A (added) is fine
        if old == WITHDRAWN:
            if status == "M":
                errors.extend(withdrawn_errors(root, base))
            else:
                errors.append("%s: withdrawn.txt %s" % (old, verbs[status]))
        elif is_frozen(old):
            errors.append("%s: frozen file %s" % (old, verbs[status]))
    return sorted(errors)


def changed_solutions(root, base):
    prefix, suffix = BANK_DIR + "/Solutions/", ".lean"
    names = set()
    for status, _old, new in name_status(root, base):
        if status in "AMR" and new.startswith(prefix) and new.endswith(suffix):
            names.add(new[len(prefix):-len(suffix)])
    return sorted(names)


# -------------------------------------------------------------------- cli

def build_parser():
    p = argparse.ArgumentParser(prog="lean_bank.py", description="Validate and query the Lean problem bank.")
    p.add_argument("root", nargs="?", default=".", metavar="ROOT", help="repository root (default: .)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--wanted", action="store_true", help="list the open problems")
    mode.add_argument("--table", action="store_true", help="print the README problem table")
    mode.add_argument("--comparator-config", metavar="ID", help="print the comparator JSON for a problem")
    mode.add_argument("--frozen", metavar="BASE", help="check that frozen files are unchanged since BASE")
    mode.add_argument("--changed-solutions", metavar="BASE", help="list solutions added or modified since BASE")
    return p


def emit(lines):
    if lines:
        print("\n".join(lines))


def main(argv=None):
    args = build_parser().parse_args(argv)
    root = args.root
    try:
        if args.frozen is not None:
            errors = frozen_errors(root, args.frozen)
            emit(errors)
            return 1 if errors else 0
        if args.changed_solutions is not None:
            emit(changed_solutions(root, args.changed_solutions))
            return 0
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 2

    if args.table or args.wanted or args.comparator_config is not None:
        problems, _errors = load_bank(root)
        if args.table:
            print(table(problems))
        elif args.wanted:
            emit(wanted(problems))
        else:
            found = [p for p in problems.values() if p.id == args.comparator_config]
            if not found:
                print("no valid problem with id %s" % args.comparator_config, file=sys.stderr)
                return 2
            print(json.dumps(comparator_config(found[0]), indent=2))
        return 0

    errors = validate(root)
    emit(errors)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
