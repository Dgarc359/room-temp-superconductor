"""Tests for tools/lean_statement_checks.py (docs/specs/lean-problems.md section 8)."""
import contextlib
import importlib.util
import io
import os
import tempfile
import unittest
from fractions import Fraction as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "lean_statement_checks", os.path.join(ROOT, "tools", "lean_statement_checks.py"))
lsc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lsc)

SAMPLE = """theorem X (q : ℝ) :
    (springBloch ([⟨0, 0, 1, 1⟩, ⟨0, 1, -2, -1/5⟩, ⟨1, 1, 3, 9/40⟩] :
        List (Spring 2)) q).PosSemidef := by
  sorry
"""


class RealRepo(unittest.TestCase):
    def test_all_checks_pass(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = lsc.main([ROOT])
        self.assertEqual(code, 0, out.getvalue())
        self.assertNotIn("FAIL", out.getvalue())


class Sturm(unittest.TestCase):
    def test_two_roots(self):
        p = lsc.mul([F(-1, 2), F(1)], [F(1, 2), F(1)])
        self.assertEqual(lsc.roots_in(p, F(-1), F(1)), 2)

    def test_no_roots(self):
        self.assertEqual(lsc.roots_in([F(1), F(0), F(1)], F(-1), F(1)), 0)

    def test_positive_on(self):
        self.assertTrue(lsc.positive_on([F(1), F(0), F(1)]))
        self.assertFalse(lsc.positive_on([F(-1), F(0), F(1)]))


class ExactCheck(unittest.TestCase):
    def test_unstable_monatomic_fails(self):
        ok, _ = lsc.check_instance([(0, 0, 1, F(1)), (0, 0, 2, F(-1, 2))], 1)
        self.assertFalse(ok)

    def test_stable_monatomic_passes(self):
        ok, _ = lsc.check_instance([(0, 0, 1, F(1)), (0, 0, 2, F(-1, 10))], 1)
        self.assertTrue(ok)

    def test_parser(self):
        springs, s = lsc.parse_springs(SAMPLE)
        self.assertEqual(s, 2)
        self.assertEqual(springs, [(0, 0, 1, F(1)), (0, 1, -2, F(-1, 5)), (1, 1, 3, F(9, 40))])

    def test_no_negative_spring_fails(self):
        text = "theorem X : (springBloch ([⟨0, 0, 1, 1⟩, ⟨0, 0, 2, 1/2⟩] : List (Spring 1)) q) := by\n"
        ok, detail = lsc.exact_check_text(text)
        self.assertFalse(ok)
        self.assertIn("negative", detail)

    def test_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as d:
            ok, detail = lsc.check_c02(d)
        self.assertFalse(ok)
        self.assertIn("missing", detail)

    def test_no_springs_fails(self):
        ok, _ = lsc.exact_check_text("theorem X : True := trivial\n")
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
