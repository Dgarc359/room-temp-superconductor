"""Tests for --wanted, the open-task list derived from the claim files."""
import contextlib
import importlib.util
import io
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ledger_check", os.path.join(ROOT, "tools", "ledger_check.py"))
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)


def claim(cid, sources, measured=(True, True, True)):
    obj = {"id": cid, "sources": [{"role": "claim", "independent": False}] + sources,
           "measurements": dict(zip(lc.MEASUREMENTS, measured))}
    obj["status"] = lc.derive_status(obj["sources"])
    return {cid + ".json": obj}


def rep(independent=True):
    return {"role": "replication", "independent": independent}


class Wanted(unittest.TestCase):
    def tasks(self, claims):
        return [t for _, t in lc.wanted(claims)]

    def test_replication_tasks_follow_the_status(self):
        self.assertEqual(self.tasks(claim("a", [])), ["find an independent replication or a null result"])
        self.assertEqual(self.tasks(claim("a", [rep(False)])), ["find an independent replication or a null result"])
        self.assertEqual(self.tasks(claim("a", [rep()])), ["find a second independent replication, or a null result"])
        self.assertEqual(self.tasks(claim("a", [rep(), rep()])), [])
        self.assertEqual(self.tasks(claim("a", [{"role": "null-result", "independent": True}])), [])

    def test_claims_come_in_id_order(self):
        claims = {**claim("a-b", []), **claim("a", [])}
        self.assertEqual([cid for cid, _ in lc.wanted(claims)], ["a", "a-b"])

    def test_retracted_claims_ask_for_nothing(self):
        self.assertEqual(lc.wanted(claim("a", [{"role": "retraction", "independent": False}], (None, None, None))), [])

    def test_each_unchecked_measurement_is_a_task(self):
        got = lc.wanted(claim("a", [rep(), rep()], (True, None, None)))
        self.assertEqual([t.split("measurements.")[1] for _, t in got], ["flux_expulsion is null)", "heat_capacity is null)"])
        self.assertEqual(lc.wanted(claim("a", [rep(), rep()], (False, True, True))), [])

    def test_the_real_ledger(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = lc.main(["--wanted", os.path.join(ROOT, "claims")])
        self.assertEqual((rc, err.getvalue()), (0, ""))
        lines = out.getvalue().splitlines()
        self.assertTrue(lines and all(l.startswith("- [ ] ") for l in lines), lines[:3])
        for name in os.listdir(os.path.join(ROOT, "claims")):
            o = lc.load(os.path.join(ROOT, "claims", name))
            asks = any(l.startswith("- [ ] %s: find " % o["id"]) for l in lines)
            self.assertEqual(asks, o["status"] == "unreplicated", name)

    def test_wanted_and_online_together_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(lc.main(["--wanted", "--online"]), 2)


if __name__ == "__main__":
    unittest.main()
