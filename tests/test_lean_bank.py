"""Tests for tools/lean_bank.py (docs/specs/lean-problems.md)."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("lean_bank", os.path.join(ROOT, "tools", "lean_bank.py"))
lb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lb)

PROBLEM_A01 = """/-
id: A01
title: The acoustic sum rule gives a zero mode
tier: A
theorems: Rtsc.acoustic_zero_mode
-/
import Mathlib.LinearAlgebra.Matrix.ToLin

theorem Rtsc.acoustic_zero_mode (n : Nat) : n = n := by
  sorry
"""

SOLUTION_A01 = """import Mathlib.LinearAlgebra.Matrix.ToLin

theorem Rtsc.acoustic_zero_mode (n : Nat) : n = n := rfl
"""

PROBLEM_B02 = """/-
id: B02
title: Allen-Dynes | formula
tier: B
theorems: Rtsc.one, Rtsc.two
-/
import Mathlib
import Rtsc.Defs.Chain

theorem Rtsc.one : True := by
  sorry

theorem Rtsc.two
    : True := by
  sorry
"""


def make_problem(pid="A01", tier="A", title="T", theorems="Rtsc.t", extra="", body=None):
    if body is None:
        body = "theorem Rtsc.t : True := by\n  sorry\n"
    return "/-\nid: %s\ntitle: %s\ntier: %s\ntheorems: %s\n-/\nimport Mathlib\n%s\n%s" % (
        pid, title, tier, theorems, extra, body)


def write(root, path, text):
    full = os.path.join(root, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def run_main(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = lb.main(list(argv))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class BankCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = self._tmp.name

    def put(self, path, text):
        write(self.root, path, text)

    def write_readme(self):
        self.put("lean/README.md", "# Bank\n\n<!-- problems:start -->\n%s\n<!-- problems:end -->\n"
                 % lb.table(lb.load_bank(self.root)[0]))

    def make_valid(self):
        self.put("lean/Problems/A01AcousticZeroMode.lean", PROBLEM_A01)
        self.put("lean/Problems/B02AllenDynes.lean", PROBLEM_B02)
        self.put("lean/Rtsc/Defs/Chain.lean", "import Mathlib\n")
        self.write_readme()

    def errors(self):
        return lb.validate(self.root)

    def assertError(self, fragment):
        errs = self.errors()
        self.assertTrue(any(fragment in e for e in errs), "%r not in %r" % (fragment, errs))


class ValidBankTests(BankCase):
    def test_missing_lean_is_empty_bank(self):
        self.assertEqual(self.errors(), [])
        self.assertEqual(run_main("--wanted", self.root), (0, "", ""))
        self.assertEqual(run_main("--table", self.root), (0, lb.TABLE_HEADER + "\n", ""))

    def test_valid_bank_passes(self):
        self.make_valid()
        self.assertEqual(self.errors(), [])
        self.assertEqual(run_main(self.root), (0, "", ""))

    def test_real_repository_is_valid(self):
        self.assertEqual(lb.validate(ROOT), [])

    def test_errors_are_sorted_and_exit_1(self):
        self.make_valid()
        self.put("lean/Problems/B02AllenDynes.lean", PROBLEM_B02.replace("import Mathlib\n", "import Foo\n"))
        self.put("lean/Problems/A01AcousticZeroMode.lean", PROBLEM_A01.replace("sorry", "trivial"))
        code, out, _ = run_main(self.root)
        self.assertEqual(code, 1)
        lines = out.splitlines()
        self.assertEqual(lines, sorted(lines))
        self.assertTrue(lines[0].startswith("lean/Problems/A01AcousticZeroMode.lean: "))

    def test_usage_error_exits_2(self):
        self.assertEqual(run_main("--frozen")[0], 2)
        self.assertEqual(run_main("--wanted", "--table")[0], 2)


class HeaderTests(BankCase):
    def check(self, text, fragment, name="A01Test"):
        self.put("lean/Problems/%s.lean" % name, text)
        self.assertError(fragment)

    def test_must_begin_with_comment_open(self):
        self.check("import Mathlib\n" + PROBLEM_A01, "must begin with the line '/-'")

    def test_key_order(self):
        text = PROBLEM_A01.replace("id: A01\ntitle: The acoustic sum rule gives a zero mode\n",
                                   "title: The acoustic sum rule gives a zero mode\nid: A01\n")
        self.check(text, "line 2 must start with 'id: '")

    def test_missing_close(self):
        self.check(PROBLEM_A01.replace("\n-/\n", "\nxx\n", 1), "line 6 must be '-/'")

    def test_bad_id(self):
        self.check(PROBLEM_A01.replace("id: A01", "id: E01"), "id 'E01' must match")

    def test_file_name_must_start_with_id(self):
        self.check(PROBLEM_A01, "file name must start with the id A01", name="A02Test")

    def test_bad_file_name(self):
        self.check(PROBLEM_A01, "file name must match", name="A01lower")

    def test_id_letter_equals_tier(self):
        self.check(PROBLEM_A01.replace("tier: A", "tier: B"), "id letter A must equal tier B")

    def test_bad_tier(self):
        self.check(PROBLEM_A01.replace("tier: A", "tier: Z"), "tier 'Z' must be")

    def test_title_length(self):
        self.check(PROBLEM_A01.replace("The acoustic sum rule gives a zero mode", "x" * 101),
                   "title must be 1-100")
        self.check(PROBLEM_A01.replace("title: The acoustic sum rule gives a zero mode", "title: "),
                   "title must be 1-100")

    def test_theorem_needs_dot(self):
        self.check(PROBLEM_A01.replace("Rtsc.acoustic_zero_mode", "acoustic_zero_mode"), "fully qualified")

    def test_too_many_theorems(self):
        names = ["Rtsc.t%d" % i for i in range(11)]
        body = "".join("theorem %s : True := by\n  sorry\n" % n for n in names)
        self.check(make_problem(theorems=", ".join(names), body=body), "1-10 names")

    def test_duplicate_ids(self):
        self.put("lean/Problems/A01One.lean", make_problem())
        self.put("lean/Problems/A01Two.lean", make_problem())
        self.assertError("id A01 is already used")

    def test_listed_theorem_not_declared(self):
        self.check(make_problem(body="theorem Rtsc.other : True := by\n  sorry\n"),
                   "listed theorem Rtsc.t is not declared")

    def test_prefix_name_does_not_count_as_declared(self):
        self.check(make_problem(body="theorem Rtsc.tt : True := by\n  sorry\n"),
                   "listed theorem Rtsc.t is not declared")

    def test_unlisted_theorem_and_lemma(self):
        extra = "theorem Rtsc.t : True := by\n  sorry\ntheorem Rtsc.u : True := by\n  sorry\n"
        self.check(make_problem(body=extra), "declares Rtsc.u, which the header does not list")
        extra = "theorem Rtsc.t : True := by\n  sorry\nlemma helper : True := by\n  sorry\n"
        self.check(make_problem(body=extra), "declares helper")

    def test_definitions_belong_in_defs(self):
        for line, word in [("def Rtsc.k : Nat := 3", "def"),
                           ("noncomputable def Rtsc.k : Nat := 3", "def"),
                           ("@[simp] abbrev Rtsc.k : Nat := 3", "abbrev"),
                           ("  instance : Inhabited Nat := ⟨0⟩", "instance"),
                           ("structure Rtsc.S where", "structure"),
                           ("axiom Rtsc.ax : False", "axiom")]:
            self.check(make_problem(extra=line + "\n"), "declares a %s; definitions" % word)

    def test_keywords_in_comments_are_not_declarations(self):
        body = ("/-- A crystal\nstructure with no imaginary mode.\ndef-like words here. -/\n"
                "-- lemma helper : True\n/- nested /- theorem Rtsc.zz : True -/ still comment -/\n"
                "theorem Rtsc.t : True := by\n  sorry\n")
        self.put("lean/Problems/A01Test.lean", make_problem(body=body))
        self.write_readme()
        self.assertEqual(self.errors(), [])

    def test_commented_out_theorem_is_not_declared(self):
        self.check(make_problem(body="/-\ntheorem Rtsc.t : True := by\n  sorry\n-/\n"),
                   "listed theorem Rtsc.t is not declared")

    def test_definition_words_inside_names_are_fine(self):
        self.put("lean/Problems/A01Test.lean", make_problem(
            body="theorem Rtsc.t (definition : Nat) : True := by\n  sorry\n"))
        self.write_readme()
        self.assertEqual(self.errors(), [])

    def test_missing_sorry(self):
        self.check(make_problem(body="theorem Rtsc.t : True := trivial\n"), "must contain sorry")

    def test_bad_import(self):
        self.check(make_problem(extra="import Batteries\n"), "import of 'Batteries' is not allowed")
        self.check(make_problem(extra="import Rtsc.Other\n"), "import of 'Rtsc.Other' is not allowed")

    def test_every_module_on_an_import_line_is_checked(self):
        self.check(make_problem(extra="import Mathlib.Data.Real.Basic Evil.Mod\n"),
                   "import of 'Evil.Mod' is not allowed")

    def test_module_system_imports_are_checked(self):
        self.check(make_problem(extra="public import Evil.A\n"), "import of 'Evil.A' is not allowed")
        self.check(make_problem(extra="public meta import Evil.B\n"), "import of 'Evil.B' is not allowed")
        self.check(make_problem(extra="import all Evil.C\n"), "import of 'Evil.C' is not allowed")
        self.check(make_problem(extra="  import Evil.D -- comment\n"), "import of 'Evil.D' is not allowed")

    def test_trailing_comment_on_import_is_ignored(self):
        self.put("lean/Problems/A01Test.lean", make_problem(extra="import Mathlib.Data.Real.Basic -- reals\n"))
        self.write_readme()
        self.assertEqual(self.errors(), [])

    def test_good_imports(self):
        self.put("lean/Problems/A01Test.lean",
                 make_problem(extra="import Mathlib.Data.Real.Basic\nimport Rtsc.Defs.Chain\n"))
        self.write_readme()
        self.assertEqual(self.errors(), [])

    def test_rtsc_imports(self):
        self.put("lean/Rtsc/Defs/X.lean", "import Mathlib\nimport Rtsc.Defs.Y\nimport Std\n")
        self.assertError("import of 'Std' is not allowed")
        self.assertFalse(any("Rtsc.Defs.Y" in e for e in self.errors()))


class SolutionTests(BankCase):
    def setUp(self):
        super().setUp()
        self.put("lean/Problems/A01AcousticZeroMode.lean", PROBLEM_A01)
        self.put("lean/Solutions/A01AcousticZeroMode.lean", SOLUTION_A01)
        self.write_readme()

    def test_valid_solution(self):
        self.assertEqual(self.errors(), [])

    def test_banned_words(self):
        banned = {
            "sorry": "  sorry",
            "admit": "  admit",
            "native_decide": "  native_decide",
            "axiom": "axiom foo : False",
            "implemented_by": "@[implemented_by foo] def bar := 1",
            "extern": "@[extern \"c\"] def bar := 1",
        }
        for word, line in banned.items():
            with self.subTest(word):
                self.put("lean/Solutions/A01AcousticZeroMode.lean", SOLUTION_A01 + "\n" + line + "\n")
                self.assertError("banned word: " + word)

    def test_indented_axiom_is_banned(self):
        self.put("lean/Solutions/A01AcousticZeroMode.lean", SOLUTION_A01 + "\n  axiom foo : False\n")
        self.assertError("banned word: axiom")

    def test_axiom_inside_word_is_fine(self):
        self.put("lean/Solutions/A01AcousticZeroMode.lean", SOLUTION_A01 + "\ntheorem my_axiom_free : True := trivial\n")
        self.assertEqual(self.errors(), [])

    def test_missing_listed_theorem(self):
        self.put("lean/Solutions/A01AcousticZeroMode.lean", "import Mathlib\ntheorem Rtsc.other : True := trivial\n")
        self.assertError("does not declare the problem's theorem Rtsc.acoustic_zero_mode")

    def test_extra_lemmas_allowed(self):
        self.put("lean/Solutions/A01AcousticZeroMode.lean", "lemma helper : True := trivial\n" + SOLUTION_A01)
        self.assertEqual(self.errors(), [])

    def test_no_such_problem(self):
        self.put("lean/Solutions/A09Nothing.lean", SOLUTION_A01)
        self.assertError("lean/Solutions/A09Nothing.lean: no matching problem")

    def test_bad_import(self):
        self.put("lean/Solutions/A01AcousticZeroMode.lean", "import Lake\n" + SOLUTION_A01)
        self.assertError("import of 'Lake' is not allowed")


class WithdrawnAndStatusTests(BankCase):
    def setUp(self):
        super().setUp()
        self.make_valid()

    def set_withdrawn(self, text):
        self.put("lean/withdrawn.txt", text)

    def test_valid_withdrawn(self):
        self.set_withdrawn("B02 statement was false\n")
        self.write_readme()
        self.assertEqual(self.errors(), [])

    def test_bad_lines(self):
        for text, fragment in [
            ("B02\n", "line 1 must be"),
            ("B02 " + "x" * 201 + "\n", "line 1 must be"),
            ("B02 ok\n\nA01 ok\n", "line 2 must be"),
            ("B02 ok\nB02 again\n", "withdrawn twice"),
            ("C07 ok\n", "C07 is not a problem"),
        ]:
            with self.subTest(text=text):
                self.set_withdrawn(text)
                self.assertError(fragment)

    def test_status_order(self):
        self.put("lean/Solutions/A01AcousticZeroMode.lean", SOLUTION_A01)
        problems, _ = lb.load_bank(self.root)
        self.assertEqual(problems["A01"].status, "solved")
        self.assertEqual(problems["B02"].status, "open")
        self.set_withdrawn("A01 retired\n")
        problems, _ = lb.load_bank(self.root)
        self.assertEqual(problems["A01"].status, "withdrawn")


class TableAndQueryTests(BankCase):
    def setUp(self):
        super().setUp()
        self.make_valid()

    def test_table_exact(self):
        code, out, _ = run_main("--table", self.root)
        self.assertEqual(code, 0)
        self.assertEqual(out, (
            "| Id | Tier | Status | Problem |\n"
            "|---|---|---|---|\n"
            "| A01 | A | open | [The acoustic sum rule gives a zero mode](Problems/A01AcousticZeroMode.lean) |\n"
            "| B02 | B | open | [Allen-Dynes \\| formula](Problems/B02AllenDynes.lean) |\n"))

    def test_readme_missing(self):
        os.remove(os.path.join(self.root, "lean/README.md"))
        self.assertError("lean/README.md: missing")
        self.assertError("python3 tools/lean_bank.py --table")

    def test_readme_stale(self):
        self.put("lean/Solutions/A01AcousticZeroMode.lean", SOLUTION_A01)
        self.assertError("lean/README.md: the problem table is out of date")

    def test_readme_without_markers(self):
        self.put("lean/README.md", "# nothing\n")
        self.assertError("needs the lines")

    def test_readme_blank_lines_around_table_ignored(self):
        self.put("lean/README.md", "<!-- problems:start -->\n\n%s\n\n<!-- problems:end -->\n"
                 % lb.table(lb.load_bank(self.root)[0]))
        self.assertEqual(self.errors(), [])

    def test_wanted(self):
        self.put("lean/Solutions/A01AcousticZeroMode.lean", SOLUTION_A01)
        code, out, _ = run_main("--wanted", self.root)
        self.assertEqual(code, 0)
        self.assertEqual(out, '- [ ] lean/B02: prove "Allen-Dynes | formula" (tier B)\n')

    def test_comparator_config_exact(self):
        code, out, _ = run_main("--comparator-config", "B02", self.root)
        self.assertEqual(code, 0)
        self.assertEqual(out, (
            '{\n'
            '  "challenge_module": "Problems.B02AllenDynes",\n'
            '  "solution_module": "Solutions.B02AllenDynes",\n'
            '  "theorem_names": [\n'
            '    "Rtsc.one",\n'
            '    "Rtsc.two"\n'
            '  ],\n'
            '  "permitted_axioms": [\n'
            '    "propext",\n'
            '    "Quot.sound",\n'
            '    "Classical.choice"\n'
            '  ]\n'
            '}\n'))
        self.assertEqual(list(json.loads(out)), [
            "challenge_module", "solution_module", "theorem_names", "permitted_axioms"])

    def test_comparator_config_unknown_id(self):
        code, _out, err = run_main("--comparator-config", "A99", self.root)
        self.assertEqual(code, 2)
        self.assertIn("A99", err)


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class GitTests(BankCase):
    def git(self, *args):
        env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
             "-c", "commit.gpgsign=false", "-C", self.root] + list(args),
            check=True, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def rev(self):
        env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
        out = subprocess.run(["git", "-C", self.root, "rev-parse", "HEAD"], check=True, env=env,
                             stdout=subprocess.PIPE)
        return out.stdout.decode().strip()

    def setUp(self):
        super().setUp()
        env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
        subprocess.run(["git", "init", "-q", self.root], check=True, env=env)
        self.put("lean/Problems/A01One.lean", make_problem(pid="A01") + "-- padding line one\n" * 20)
        self.put("lean/Problems/A02Two.lean", make_problem(pid="A02") + "-- padding line two\n" * 20)
        self.put("lean/Problems/A03Three.lean", make_problem(pid="A03") + "-- padding line three\n" * 20)
        self.put("lean/Rtsc/Defs/Chain.lean", "import Mathlib\n")
        self.put("lean/lakefile.toml", "name = \"x\"\n")
        self.put("lean/lean-toolchain", "leanprover/lean4:v4.36.0\n")
        self.put("lean/withdrawn.txt", "A03 first\n")
        self.put("lean/Solutions/A01One.lean", "theorem Rtsc.t : True := trivial\n")
        self.put("lean/Solutions/A02Two.lean", "theorem Rtsc.t : True := trivial\n")
        self.commit("base")
        self.base = self.rev()

    def frozen(self):
        return run_main("--frozen", self.base, self.root)

    def test_no_change(self):
        self.assertEqual(self.frozen(), (0, "", ""))

    def test_modified_problem(self):
        self.put("lean/Problems/A01One.lean", make_problem(pid="A01") + "-- edited\n")
        self.commit("edit")
        code, out, _ = self.frozen()
        self.assertEqual(code, 1)
        self.assertEqual(out, "lean/Problems/A01One.lean: frozen file modified\n")

    def test_deleted_problem(self):
        os.remove(os.path.join(self.root, "lean/Problems/A02Two.lean"))
        self.commit("delete")
        self.assertEqual(self.frozen()[1], "lean/Problems/A02Two.lean: frozen file deleted\n")

    def test_renamed_problem_names_old_path(self):
        os.rename(os.path.join(self.root, "lean/Problems/A03Three.lean"),
                  os.path.join(self.root, "lean/Problems/A03Renamed.lean"))
        self.commit("rename")
        code, out, _ = self.frozen()
        self.assertEqual(code, 1)
        self.assertEqual(out, "lean/Problems/A03Three.lean: frozen file renamed\n")

    def test_config_and_rtsc_are_frozen(self):
        self.put("lean/lakefile.toml", "name = \"y\"\n")
        self.put("lean/lean-toolchain", "other\n")
        self.put("lean/Rtsc/Defs/Chain.lean", "import Mathlib\n-- x\n")
        self.commit("edit config")
        errors = self.frozen()[1].splitlines()
        self.assertEqual(errors, [
            "lean/Rtsc/Defs/Chain.lean: frozen file modified",
            "lean/lakefile.toml: frozen file modified",
            "lean/lean-toolchain: frozen file modified",
        ])

    def test_added_files_are_fine(self):
        self.put("lean/Problems/A04Four.lean", make_problem(pid="A04"))
        self.put("lean/Rtsc/Defs/New.lean", "import Mathlib\n")
        self.put("lean/lake-manifest.json", "{}\n")
        self.commit("add")
        self.assertEqual(self.frozen(), (0, "", ""))

    def test_withdrawn_append_ok(self):
        self.put("lean/withdrawn.txt", "A03 first\nA02 second\n")
        self.commit("append")
        self.assertEqual(self.frozen(), (0, "", ""))

    def test_withdrawn_edit_is_error(self):
        self.put("lean/withdrawn.txt", "A03 changed\n")
        self.commit("edit")
        code, out, _ = self.frozen()
        self.assertEqual(code, 1)
        self.assertIn("lean/withdrawn.txt: only appending", out)

    def test_withdrawn_append_without_newline_is_error(self):
        self.put("lean/withdrawn.txt", "A03 first")
        self.commit("strip newline")
        self.put("lean/withdrawn.txt", "A03 first, more\n")
        self.commit("extend")
        self.assertEqual(self.frozen()[0], 1)

    def test_withdrawn_delete_is_error(self):
        os.remove(os.path.join(self.root, "lean/withdrawn.txt"))
        self.commit("delete")
        self.assertEqual(self.frozen()[1], "lean/withdrawn.txt: withdrawn.txt deleted\n")

    def test_changed_solutions(self):
        self.put("lean/Solutions/A01One.lean", "theorem Rtsc.t : True := trivial\n-- edit\n")
        self.put("lean/Solutions/A03Three.lean", "theorem Rtsc.t : True := trivial\n")
        os.remove(os.path.join(self.root, "lean/Solutions/A02Two.lean"))
        self.put("lean/Problems/A04Four.lean", make_problem(pid="A04"))
        self.commit("solutions")
        code, out, _ = run_main("--changed-solutions", self.base, self.root)
        self.assertEqual((code, out), (0, "A01One\nA03Three\n"))

    def test_changed_solutions_rename_uses_new_path(self):
        os.rename(os.path.join(self.root, "lean/Solutions/A01One.lean"),
                  os.path.join(self.root, "lean/Solutions/A01Uno.lean"))
        self.commit("rename solution")
        self.assertEqual(run_main("--changed-solutions", self.base, self.root)[1], "A01Uno\n")

    def test_bad_base_exits_2(self):
        self.assertEqual(run_main("--frozen", "no-such-rev", self.root)[0], 2)


if __name__ == "__main__":
    unittest.main()
