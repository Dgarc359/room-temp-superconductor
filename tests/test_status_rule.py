"""Exhaustive check of the status rule (derive_status in tools/ledger_check.py).

The rule reads only each source's role and its `independent` flag. Every
role/flag kind is tried 0, 1 or 2 times, so all 3^10 = 59,049 source lists
of that shape are covered, plus a 3rd copy of each kind to show that counts
above 2 change nothing. Over that domain this is a complete check of the
properties below, without any outside tooling.
"""
import importlib.util
import itertools
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ledger_check", os.path.join(ROOT, "tools", "ledger_check.py"))
ledger_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ledger_check)
derive = ledger_check.derive_status

ROLES = ("claim", "replication", "null-result", "retraction", "comment")
KINDS = [(r, i) for r in ROLES for i in (False, True)]


def src(role, independent):
    return {"role": role, "ref": "doi:10.0/x", "title": "T", "year": 2000, "independent": independent}


def every_list():
    """Every source list with each kind 0-2 times, as (counts, sources)."""
    for counts in itertools.product(range(3), repeat=len(KINDS)):
        sources = [src(r, i) for (r, i), n in zip(KINDS, counts) for _ in range(n)]
        yield dict(zip(KINDS, counts)), sources


def spec(counts):
    """The rule as the README states it, written separately from the checker."""
    if counts[("retraction", False)] + counts[("retraction", True)] > 0:
        return "retracted"
    if counts[("replication", True)] >= 2:
        return "reproduced"
    if counts[("null-result", False)] + counts[("null-result", True)] > 0:
        return "not-reproduced"
    return "unreplicated"


class StatusRule(unittest.TestCase):
    def test_matches_the_stated_rule_everywhere(self):
        n = 0
        for counts, sources in every_list():
            self.assertEqual(derive(sources), spec(counts), counts)
            self.assertEqual(derive(sources[::-1]), spec(counts), "order matters: %r" % counts)
            n += 1
        self.assertEqual(n, 3 ** len(KINDS))

    def test_properties(self):
        for counts, sources in every_list():
            s = derive(sources)
            self.assertIn(s, ledger_check.STATUSES)
            has_retraction = counts[("retraction", False)] + counts[("retraction", True)] > 0
            self.assertEqual(s == "retracted", has_retraction, "a retraction always wins, and only it")
            for i in (False, True):
                self.assertEqual(derive(sources + [src("comment", i)]), s, "a comment never changes status")
                self.assertEqual(derive(sources + [src("claim", i)]), s, "the claim source never changes status")
            self.assertEqual(derive(sources + [src("replication", False)]), s,
                             "a replication by the claim's own authors never counts")
            more = derive(sources + [src("replication", True)])
            if s == "reproduced":
                self.assertEqual(more, "reproduced", "adding a replication never lowers the status")
            if s == "unreplicated":
                self.assertIn(more, ("unreplicated", "reproduced"))
            if s == "reproduced":
                self.assertEqual(derive(sources + [src("null-result", True)]), "reproduced",
                                 "two independent replications outweigh a null result")

    def test_counts_above_two_change_nothing(self):
        for counts, sources in every_list():
            for kind in KINDS:
                if counts[kind] == 2:
                    self.assertEqual(derive(sources + [src(*kind)]), derive(sources), kind)


if __name__ == "__main__":
    unittest.main()
