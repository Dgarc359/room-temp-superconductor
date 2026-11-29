"""Tests for tools/lean_statement_checks.py (docs/specs/lean-problems.md section 8)."""
import contextlib
import decimal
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


def problem_root(d, name, text):
    """A repository root under d whose lean/Problems/<name> holds text."""
    os.makedirs(os.path.join(d, "lean", "Problems"))
    with open(os.path.join(d, "lean", "Problems", name), "w", encoding="utf-8") as fh:
        fh.write(text)
    return d


C01_TEXT = """theorem Rtsc.bcs_ratio_bounds :
    LO < 2 * Real.pi / Real.exp Real.eulerMascheroniConstant ∧
      2 * Real.pi / Real.exp Real.eulerMascheroniConstant < HI := by
  sorry
"""
C04_TEXT = """theorem Rtsc.bcs_tc_quarter_coupling (T : ℝ) (hT : 0 < T) (h : G * tcIntegral W T = 1) :
    LO < T ∧ T < HI := by
  sorry
"""


def fill(template, **values):
    for key, value in values.items():
        template = template.replace(key, value)
    return template


class Enclosures(unittest.TestCase):
    # π and γ: OEIS A000796 and A001620. Logarithms and exponentials: the decimal module,
    # whose ln() and exp() are correctly rounded, at 50 digits.
    @staticmethod
    def dec(fn, x):
        with decimal.localcontext() as ctx:
            ctx.prec = 50
            return F(fn(decimal.Decimal(x.numerator) / decimal.Decimal(x.denominator)))

    REF = [
        ("pi", lambda: lsc.pi_enclosure(), lambda: F("3.14159265358979323846264338327950288")),
        ("gamma", lambda: lsc.gamma_enclosure(), lambda: F("0.57721566490153286060651209008240243")),
        ("ln 10", lambda: lsc.ln_enclosure(10), lambda: Enclosures.dec(decimal.Decimal.ln, F(10))),
        ("ln 3/8", lambda: lsc.ln_enclosure(F(3, 8)), lambda: Enclosures.dec(decimal.Decimal.ln, F(3, 8))),
        ("ln 24.07", lambda: lsc.ln_enclosure(F(2407, 100)), lambda: Enclosures.dec(decimal.Decimal.ln, F(2407, 100))),
        ("exp -1", lambda: lsc.exp_enclosure(-1), lambda: Enclosures.dec(decimal.Decimal.exp, F(-1))),
        ("exp 7/3", lambda: lsc.exp_enclosure(F(7, 3)), lambda: Enclosures.dec(decimal.Decimal.exp, F(7, 3))),
    ]

    def test_enclosures_contain_reference_values(self):
        for name, fn, reference in self.REF:
            lo, hi = fn()
            ref = reference()
            with self.subTest(name):
                self.assertLess(lo, hi)
                # ref is rounded to 35 or more digits, so allow that much slack.
                self.assertLessEqual(lo, ref + F(1, 10 ** 34))
                self.assertGreaterEqual(hi, ref - F(1, 10 ** 34))

    def test_enclosures_are_tight(self):
        lo, hi = lsc.pi_enclosure()
        self.assertLess(hi - lo, F(1, 10 ** 40))
        lo, hi = lsc.gamma_enclosure()
        self.assertLess(hi - lo, F(1, 10 ** 6))

    def test_gamma_bounds_hold_numerically_for_small_n(self):
        gamma = 0.5772156649015329
        for n in range(1, 200):
            lo, hi = lsc.gamma_enclosure(n)
            self.assertLess(float(lo), gamma)
            self.assertGreater(float(hi), gamma)


class CertifiedBcs(unittest.TestCase):
    def c01(self, lo, hi):
        with tempfile.TemporaryDirectory() as d:
            return lsc.check_c01(problem_root(d, "C01BcsRatioDigits.lean",
                                              fill(C01_TEXT, LO=lo, HI=hi)))

    def c04(self, lo, hi, g="1 / 4", w="1"):
        with tempfile.TemporaryDirectory() as d:
            root = problem_root(d, "C04BcsTcNumber.lean", fill(C04_TEXT, LO=lo, HI=hi, G=g, W=w))
            return lsc.check_c04(root), lsc.check_c04_quadrature(root)

    def test_c01_true_bounds_pass(self):
        self.assertTrue(self.c01("3.5277", "3.5278")[0])

    def test_c01_bounds_past_the_value_fail(self):
        # 2π/e^γ = 3.52775397...
        self.assertFalse(self.c01("3.52776", "3.529")[0])
        self.assertFalse(self.c01("3.527", "3.52775")[0])

    def test_c04_true_bounds_pass(self):
        (ok, _), (qok, _) = self.c04("0.0207674", "0.0207676")
        self.assertTrue(ok)
        self.assertTrue(qok)

    def test_c04_bounds_past_the_value_fail(self):
        # T = 0.02076747869...
        for lo, hi in [("0.0207675", "0.020775"), ("0.020765", "0.0207674")]:
            (ok, _), (qok, _) = self.c04(lo, hi)
            self.assertFalse(ok, (lo, hi))
            self.assertFalse(qok, (lo, hi))

    def test_c04_reads_coupling_and_cutoff(self):
        # g = 1/5, omega_D = 2: T = (2 e^γ / π) · 2 · e^-5 = 0.0152800...
        t = 2 * 2 * 1.7810724179901979 / 3.141592653589793 * 2.718281828459045 ** -5
        (ok, detail), (qok, _) = self.c04("%.7f" % (t - 1e-6), "%.7f" % (t + 1e-6), g="1 / 5", w="2")
        self.assertTrue(ok, detail)
        self.assertTrue(qok)

    def test_unreadable_statement_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = problem_root(d, "C04BcsTcNumber.lean", "theorem X : True := trivial\n")
            self.assertFalse(lsc.check_c04(root)[0])


if __name__ == "__main__":
    unittest.main()
