#!/usr/bin/env python3
"""Check every claim file in a directory (default: claims/).

Offline (the default): each file must match the format in CONTRIBUTING.md, and
its stated status must equal the status the rules derive from its sources:

  1. retracted       any source has role "retraction"
  2. reproduced      at least two "replication" sources with independent: true
  3. not-reproduced  at least one "null-result" source
  4. unreplicated    anything else

--online also looks up every DOI (api.crossref.org) and arXiv id
(export.arxiv.org) and fails when a reference does not resolve, when a source
marked independent shares an author with the claim paper, or when Crossref
marks the claim paper retracted and the file lists no retraction. A title that
differs from the registered one is a warning.

--wanted prints the open tasks the ledger shows, one Markdown checklist line
each: unreplicated claims that need an independent replication or a null
result, and measurements nobody has checked in the claim paper yet.

Standard library only, Python 3.9+. Exit status 0 when every file passes.
"""
import difflib
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DOI_RE = re.compile(r"^doi:10\.[0-9]{4,9}/[!-~]+$")
ARXIV_RE = re.compile(r"^arxiv:([0-9]{4}\.[0-9]{4,5}|[a-z-]+(\.[A-Z]{2})?/[0-9]{7})$")
FAMILIES = ("hydride", "cuprate", "nickelate", "iron-based", "other")
TC_DEFINITIONS = ("onset", "midpoint", "zero-resistance", "magnetization-onset", "other")
STATUSES = ("retracted", "reproduced", "not-reproduced", "unreplicated")
ROLES = ("claim", "replication", "null-result", "retraction", "comment")
MEASUREMENTS = ("zero_resistance", "flux_expulsion", "heat_capacity")
TOP_KEYS = ("id", "material", "family", "tc_k", "tc_definition", "pressure_gpa", "year", "status",
            "summary", "measurements", "sources")
SOURCE_KEYS = ("role", "ref", "title", "year", "independent")
SOURCE_OPTIONAL = ("note",)
MAX_SOURCES = 50
USER_AGENT = "room-temp-superconductor-ledger-check"


class DuplicateKey(ValueError):
    pass


def no_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise DuplicateKey("duplicate key %r" % k)
        out[k] = v
    return out


def derive_status(sources):
    roles = [s.get("role") for s in sources if isinstance(s, dict)]
    if "retraction" in roles:
        return "retracted"
    independent = [s for s in sources if isinstance(s, dict) and s.get("role") == "replication"
                   and s.get("independent") is True]
    if len(independent) >= 2:
        return "reproduced"
    if "null-result" in roles:
        return "not-reproduced"
    return "unreplicated"


def is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def text_ok(x, maxlen):
    if not isinstance(x, str) or not x.strip() or len(x) > maxlen:
        return False
    return not any(unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs") for c in x)


def check_keys(obj, required, optional, where, errs):
    missing = [k for k in required if k not in obj]
    unknown = [k for k in obj if k not in required and k not in optional]
    if missing:
        errs.append("%s: missing %s" % (where, ", ".join(missing)))
    if unknown:
        errs.append("%s: unknown key %s" % (where, ", ".join(sorted(unknown))))


def check_claim(name, obj):
    """Errors for one parsed claim file; name is its path under ROOT (claims/<id>.json)."""
    errs = []
    if not isinstance(obj, dict):
        return ["%s: the file must hold one JSON object" % name]
    check_keys(obj, TOP_KEYS, (), name, errs)
    cid = obj.get("id")
    if not isinstance(cid, str) or not ID_RE.match(cid) or len(cid) > 64:
        errs.append("%s: id must be lowercase words joined by '-'" % name)
    elif os.path.basename(name) != cid + ".json":
        errs.append("%s: the file name must be the id plus .json (%s.json)" % (name, cid))
    if not text_ok(obj.get("material"), 120):
        errs.append("%s: material must be a short text" % name)
    if obj.get("family") not in FAMILIES:
        errs.append("%s: family must be one of %s" % (name, ", ".join(FAMILIES)))
    tc = obj.get("tc_k")
    if not is_number(tc) or not 0 < tc < 1000:
        errs.append("%s: tc_k must be a number of kelvin between 0 and 1000" % name)
    if obj.get("tc_definition") not in TC_DEFINITIONS + (None,):
        errs.append("%s: tc_definition must be one of %s, or null" % (name, ", ".join(TC_DEFINITIONS)))
    p = obj.get("pressure_gpa")
    if not is_number(p) or not 0 <= p < 1000:
        errs.append("%s: pressure_gpa must be a number of GPa from 0 (ambient) to 1000" % name)
    year = obj.get("year")
    if not is_int(year) or not 1900 <= year <= 2100:
        errs.append("%s: year must be a whole year" % name)
    if obj.get("status") not in STATUSES:
        errs.append("%s: status must be one of %s" % (name, ", ".join(STATUSES)))
    if not text_ok(obj.get("summary"), 600):
        errs.append("%s: summary must be a text of at most 600 characters" % name)
    m = obj.get("measurements")
    if not isinstance(m, dict):
        errs.append("%s: measurements must be an object" % name)
    else:
        check_keys(m, MEASUREMENTS, (), name + " measurements", errs)
        for k in MEASUREMENTS:
            if k in m and m[k] not in (True, False, None):
                errs.append("%s: measurements.%s must be true, false or null" % (name, k))
    sources = obj.get("sources")
    if not isinstance(sources, list) or not sources or len(sources) > MAX_SOURCES:
        errs.append("%s: sources must be a list of 1 to %d sources" % (name, MAX_SOURCES))
        return errs
    refs = []
    for i, s in enumerate(sources):
        where = "%s sources[%d]" % (name, i)
        if not isinstance(s, dict):
            errs.append("%s: must be an object" % where)
            continue
        check_keys(s, SOURCE_KEYS, SOURCE_OPTIONAL, where, errs)
        if s.get("role") not in ROLES:
            errs.append("%s: role must be one of %s" % (where, ", ".join(ROLES)))
        ref = s.get("ref")
        if not isinstance(ref, str) or not (DOI_RE.match(ref) or ARXIV_RE.match(ref)):
            errs.append("%s: ref must be doi:10.NNNN/... or arxiv:NNNN.NNNNN" % where)
        elif ref.lower() in refs:
            errs.append("%s: %s is listed twice" % (where, ref))
        else:
            refs.append(ref.lower())
        if not text_ok(s.get("title"), 400):
            errs.append("%s: title must be the paper's title" % where)
        if not is_int(s.get("year")) or not 1900 <= s.get("year") <= 2100:
            errs.append("%s: year must be a whole year" % where)
        if not isinstance(s.get("independent"), bool):
            errs.append("%s: independent must be true or false" % where)
        if s.get("role") == "claim" and s.get("independent") is True:
            errs.append("%s: the claim paper cannot be independent of itself" % where)
        if "note" in s and not text_ok(s["note"], 600):
            errs.append("%s: note must be a text of at most 600 characters" % where)
    claims = [s for s in sources if isinstance(s, dict) and s.get("role") == "claim"]
    if len(claims) != 1:
        errs.append("%s: exactly one source must have role claim (found %d)" % (name, len(claims)))
    if obj.get("status") in STATUSES:
        derived = derive_status(sources)
        if derived != obj["status"]:
            errs.append("%s: status is %r but its sources make it %r (see the status rules)"
                        % (name, obj["status"], derived))
    return errs


def load(path):
    with open(path, "rb") as f:
        raw = f.read(1 << 20)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicates)


# --- online lookups -------------------------------------------------------------------------

def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(4 << 20)


def norm_title(t):
    t = re.sub(r"<[^>]*>", "", t)
    t = unicodedata.normalize("NFKD", t)
    t = re.sub(r"^\s*(retracted article|retraction note)\s*:\s*", "", t, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", t.lower())


def ascii_lower(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def author_key(given, family):
    """(first given name, family name), letters only. The first given name is
    one letter when the record gives only an initial ("H." or "J.-F.")."""
    parts = [re.sub(r"[^a-z]", "", p) for p in re.split(r"[\s.]+", ascii_lower(given))]
    first = next((p for p in parts if p), "")
    return (first, re.sub(r"[^a-z]", "", ascii_lower(family)))


def same_author(a, b):
    """Whether two author keys may be one person. Full first names must match
    (Hanyu Liu and Haozhe Liu are two people); an initial or a missing first
    name matches any first name it fits, so the check errs toward overlap."""
    (fa, la), (fb, lb) = a, b
    if la != lb:
        return False
    if not fa or not fb:
        return True
    if len(fa) == 1 or len(fb) == 1:
        return fa[0] == fb[0]
    return fa == fb


def author_name(key):
    first, family = key
    return "%s %s" % (first.upper() + "." if len(first) == 1 else first.capitalize(), family.capitalize())


def crossref(doi):
    d = json.loads(http_get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/")))
    m = d["message"]
    title = (m.get("title") or [""])[0]
    authors = [author_key(a.get("given"), a.get("family")) for a in m.get("author") or []
               if a.get("family")]
    return title, authors


def arxiv_batch(ids):
    out = {}
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for i in range(0, len(ids), 20):
        chunk = ids[i:i + 20]
        q = urllib.parse.urlencode({"id_list": ",".join(chunk), "max_results": str(len(chunk))})
        root = ET.fromstring(http_get("https://export.arxiv.org/api/query?" + q))
        for e in root.findall("a:entry", ns):
            eid = re.sub(r"v[0-9]+$", "", (e.findtext("a:id", "", ns) or "").rsplit("/abs/", 1)[-1])
            title = " ".join((e.findtext("a:title", "", ns) or "").split())
            names = [" ".join((a.findtext("a:name", "", ns) or "").split()) for a in e.findall("a:author", ns)]
            authors = [author_key(n.rsplit(" ", 1)[0] if " " in n else "", n.rsplit(" ", 1)[-1])
                       for n in names if n]
            if eid and title and title.lower() != "error":
                out[eid] = (title, authors)
        time.sleep(3)
    return out


def online_check(claims, gap=1.0):
    """claims: {name: obj} of files that passed offline. Returns (errors, warnings)."""
    errs, warns, cache = [], [], {}
    arx = sorted({s["ref"][6:] for o in claims.values() for s in o["sources"] if s["ref"].startswith("arxiv:")})
    try:
        for k, v in arxiv_batch(arx).items():
            cache["arxiv:" + k] = v
    except Exception as e:  # network or parse failure: every arXiv ref below then fails to resolve
        warns.append("arXiv lookup failed: %s" % type(e).__name__)
    for o in claims.values():
        for s in o["sources"]:
            if s["ref"].startswith("doi:") and s["ref"] not in cache:
                try:
                    cache[s["ref"]] = crossref(s["ref"][4:])
                except Exception as e:
                    cache[s["ref"]] = e
                time.sleep(gap)
    for name, o in sorted(claims.items()):
        claim_authors = set()
        for s in o["sources"]:
            got = cache.get(s["ref"])
            if not isinstance(got, tuple):
                errs.append("%s: %s does not resolve (%s)" % (name, s["ref"], type(got).__name__ if got else "not found"))
                continue
            title, authors = got
            ratio = difflib.SequenceMatcher(None, norm_title(s["title"]), norm_title(title)).ratio()
            if ratio < 0.85:
                warns.append("%s: %s title differs from the registered one: %r" % (name, s["ref"], title[:160]))
            if s["role"] == "claim":
                claim_authors = set(authors)
                if title.strip().lower().startswith("retracted article") and o["status"] != "retracted":
                    errs.append("%s: Crossref marks %s retracted, but no source has role retraction" % (name, s["ref"]))
        for s in o["sources"]:
            got = cache.get(s["ref"])
            if s["independent"] and isinstance(got, tuple):
                shared = sorted({b for b in got[1] for a in claim_authors if same_author(a, b)})
                if shared:
                    errs.append("%s: %s is marked independent but shares authors with the claim paper: %s"
                                % (name, s["ref"], ", ".join(author_name(k) for k in shared)))
    return errs, warns


MEASUREMENT_NAMES = {"zero_resistance": "zero resistance", "flux_expulsion": "flux expulsion (Meissner effect)",
                     "heat_capacity": "a heat-capacity jump"}


def wanted(claims):
    """The open tasks the ledger itself shows, as (claim id, task), for files
    that passed the offline check. Retracted claims are settled, and a
    not-reproduced claim already has its answer, so only unreplicated claims
    ask for replications; every unsettled claim asks for its unchecked
    measurements."""
    tasks = []
    # By id, which the site's copy of this rule also uses: file-name order differs
    # when one id is a prefix of another ("a-b.json" sorts before "a.json").
    for o in sorted(claims.values(), key=lambda o: o["id"]):
        if o["status"] == "retracted":
            continue
        if o["status"] == "unreplicated":
            n = sum(1 for s in o["sources"] if s["role"] == "replication" and s["independent"] is True)
            tasks.append((o["id"], "find a second independent replication, or a null result" if n
                          else "find an independent replication or a null result"))
        for k in MEASUREMENTS:
            if o["measurements"][k] is None:
                tasks.append((o["id"], "check whether the claim paper reports %s (measurements.%s is null)"
                              % (MEASUREMENT_NAMES[k], k)))
    return tasks


USAGE = "usage: ledger_check.py [--online [--only PATH...] | --wanted] [ROOT]"


def list_json(root, sub, errs):
    """Sorted file names of the .json files in root/sub; other files are errors.
    A missing directory is empty."""
    d = os.path.join(root, sub)
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    out = []
    for n in names:
        if n.startswith(".") or not os.path.isfile(os.path.join(d, n)):
            continue
        if n.endswith(".json"):
            out.append(n)
        else:
            errs.append("%s/%s: only .json files belong in %s/" % (sub, n, sub))
    return out


def load_claims(root, errs):
    """{path: object} of the claim files that pass the offline check, and the file count."""
    good = {}
    names = list_json(root, "claims", errs)
    for n in names:
        path = "claims/" + n
        try:
            obj = load(os.path.join(root, path))
        except (ValueError, UnicodeDecodeError) as e:
            errs.append("%s: not valid JSON: %s" % (path, e))
            continue
        e = check_claim(path, obj)
        errs += e
        if not e:
            good[path] = obj
    return good, len(names)


def main(argv):
    online = want = False
    only, root = None, None
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--online":
            online = True
        elif a == "--wanted":
            want = True
        elif a == "--only":
            only = []
            while args and not args[0].startswith("-"):
                only.append(args.pop(0))
        elif a.startswith("-") or root is not None:
            print(USAGE, file=sys.stderr)
            return 2
        else:
            root = a
    if (online and want) or (only is not None and (not online or not only)):
        print(USAGE, file=sys.stderr)
        return 2
    root = root if root is not None else "."
    try:
        entries = os.listdir(root)
    except OSError as e:
        print("cannot list %s: %s" % (root, e), file=sys.stderr)
        return 2
    if any(n.endswith(".json") and os.path.isfile(os.path.join(root, n)) for n in entries):
        print("%s holds .json files directly. The old usage 'ledger_check.py claims' is gone: "
              "give the ledger's root, as in 'ledger_check.py [--online | --wanted] [ROOT]' "
              "(default '.'), which holds claims/, predictions/ and extractions/." % root, file=sys.stderr)
        return 2
    if not os.path.isdir(os.path.join(root, "claims")):
        print("%s has no claims/ directory; is it the ledger's root?" % root, file=sys.stderr)
        return 2
    errs = []
    claims, n_claims = load_claims(root, errs)
    if want:
        for e in errs:
            print("error: " + e, file=sys.stderr)
        for cid, task in wanted(claims):
            print("- [ ] claims/%s: %s" % (cid, task))
        return 1 if errs else 0
    warns = []
    if online and claims:
        e, warns = online_check(claims)
        errs += e
    for w in warns:
        print("warning: " + w)
    for e in errs:
        print("error: " + e)
    print("%d claim files, %d errors%s" % (n_claims, len(errs), " (online)" if online else ""))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
