"""Exhaustive check of the prediction status rule (derive_prediction_status in
tools/ledger_check.py), plus the boundary at exactly 20%.

The rule reads each source's role and, for a synthesis, its measured Tc. Every
kind below is tried 0, 1 or 2 times, so all 3^9 = 19,683 source lists of that
shape are covered, in both orders. A synthesis' `independent` flag is a kind of
its own to show that it changes nothing.
"""
import importlib.util
import itertools
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ledger_check", os.path.join(ROOT, "tools", "ledger_check.py"))
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)
derive = lc.derive_prediction_status

PREDICTED = 200
# role, measured_tc_k (None for kinds that do not measure), independent
KINDS = [("calculation", None, False),
         ("synthesis", 200, False), ("synthesis", 200, True),        # confirms
         ("synthesis", 100, False), ("synthesis", 100, True),        # measured, far off
         ("synthesis", "null", False),                               # no superconductivity seen
         ("attempt", None, False), ("retraction", None, False), ("comment", None, False)]


def src(role, measured, independent):
    s = {"role": role, "ref": "doi:10.0/x", "title": "T", "year": 2000, "independent": independent}
    if role == "synthesis":
        s["measured_tc_k"] = None if measured == "null" else measured
    return s


def every_list():
    for counts in itertools.product(range(3), repeat=len(KINDS)):
        sources = [src(*k) for k, n in zip(KINDS, counts) for _ in range(n)]
        yield dict(zip(KINDS, counts)), sources


def total(counts, pred):
    return sum(n for k, n in counts.items() if pred(k))


def spec(counts):
    """The rule as the README states it, written separately from the checker."""
    if total(counts, lambda k: k[0] == "retraction"):
        return "retracted"
    if total(counts, lambda k: k[0] == "synthesis" and k[1] == 200):
        return "confirmed"
    if total(counts, lambda k: k[0] == "synthesis"):
        return "missed"
    if total(counts, lambda k: k[0] == "attempt"):
        return "not-made"
    return "untested"


class PredictionStatusRule(unittest.TestCase):
    def test_matches_the_stated_rule_everywhere(self):
        n = 0
        for counts, sources in every_list():
            self.assertEqual(derive(sources, PREDICTED), spec(counts), counts)
            self.assertEqual(derive(sources[::-1], PREDICTED), spec(counts), "order matters: %r" % counts)
            n += 1
        self.assertEqual(n, 3 ** len(KINDS))
        self.assertEqual(len(KINDS), 9)

    def test_properties(self):
        for counts, sources in every_list():
            s = derive(sources, PREDICTED)
            self.assertIn(s, lc.PREDICTION_STATUSES)
            self.assertEqual(s == "retracted", total(counts, lambda k: k[0] == "retraction") > 0)
            for role in ("comment", "calculation", "prediction"):
                self.assertEqual(derive(sources + [src(role, None, False)], PREDICTED), s, role)
            if s == "confirmed":
                self.assertEqual(derive(sources + [src("synthesis", 100, True)], PREDICTED), "confirmed",
                                 "a later miss does not unconfirm")
            if s in ("untested", "not-made"):
                self.assertEqual(derive(sources + [src("synthesis", 200, True)], PREDICTED), "confirmed")

    def test_boundary_is_inclusive_at_exactly_twenty_percent(self):
        def status(predicted, measured):
            return derive([src("synthesis", measured, True)], predicted)
        for predicted, edge_hi, edge_lo in ((100, 120, 80), (200, 240, 160), (280, 336, 224), (3, 3.6, 2.4),
                                            (250, 300, 200), (0.7, 0.84, 0.56), (1.1, 1.32, 0.88)):
            self.assertEqual(status(predicted, edge_hi), "confirmed", (predicted, edge_hi))
            self.assertEqual(status(predicted, edge_lo), "confirmed", (predicted, edge_lo))
            self.assertEqual(status(predicted, edge_hi * 1.001), "missed", (predicted, edge_hi))
            self.assertEqual(status(predicted, edge_lo * 0.999), "missed", (predicted, edge_lo))

    def test_tolerance_is_the_named_constant(self):
        self.assertEqual(lc.PREDICTION_TOLERANCE, 0.2)

    def test_a_null_measurement_never_confirms(self):
        self.assertEqual(derive([src("synthesis", "null", True)], 100), "missed")


if __name__ == "__main__":
    unittest.main()
