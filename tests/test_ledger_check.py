"""Tests for tools/ledger_check.py: each case writes claim files to a temp dir and runs the checker."""
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKER = os.path.join(ROOT, "tools", "ledger_check.py")

GOOD = {
    "id": "x-2020", "material": "X", "family": "other", "tc_k": 100, "pressure_gpa": 0, "year": 2020,
    "status": "reproduced", "summary": "A test claim.",
    "measurements": {"zero_resistance": True, "flux_expulsion": None, "heat_capacity": False},
    "sources": [
        {"role": "claim", "ref": "doi:10.1000/a", "title": "A", "year": 2020, "independent": False},
        {"role": "replication", "ref": "doi:10.1000/b", "title": "B", "year": 2021, "independent": True},
        {"role": "replication", "ref": "arxiv:2101.00001", "title": "C", "year": 2021, "independent": True},
    ],
}


def run(files):
    """files: {name: object or raw str}. Returns (exit code, output)."""
    with tempfile.TemporaryDirectory() as d:
        for name, body in files.items():
            with open(os.path.join(d, name), "w") as f:
                f.write(body if isinstance(body, str) else json.dumps(body))
        p = subprocess.run([sys.executable, "-I", CHECKER, d], capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr


def variant(**changes):
    o = copy.deepcopy(GOOD)
    o.update(changes)
    return o


class LedgerCheck(unittest.TestCase):
    def assertFails(self, files, needle):
        rc, out = run(files)
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)

    def test_good_claim_passes(self):
        rc, out = run({"x-2020.json": GOOD})
        self.assertEqual(rc, 0, out)

    def test_stated_status_must_match_sources(self):
        self.assertFails({"x-2020.json": variant(status="unreplicated")}, "its sources make it 'reproduced'")

    def test_one_independent_replication_is_not_reproduced(self):
        o = variant()
        o["sources"][2]["independent"] = False
        self.assertFails({"x-2020.json": o}, "its sources make it 'unreplicated'")

    def test_null_result_makes_not_reproduced(self):
        o = variant(status="not-reproduced")
        o["sources"] = [o["sources"][0], {"role": "null-result", "ref": "doi:10.1000/n", "title": "N",
                                          "year": 2021, "independent": True}]
        rc, out = run({"x-2020.json": o})
        self.assertEqual(rc, 0, out)

    def test_retraction_wins_over_replications(self):
        o = variant()
        o["sources"].append({"role": "retraction", "ref": "doi:10.1000/r", "title": "R", "year": 2022,
                             "independent": False})
        self.assertFails({"x-2020.json": o}, "its sources make it 'retracted'")
        o["status"] = "retracted"
        rc, out = run({"x-2020.json": o})
        self.assertEqual(rc, 0, out)

    def test_exactly_one_claim_source(self):
        o = variant()
        o["sources"][1]["role"] = "claim"
        o["sources"][1]["independent"] = False
        o["status"] = "unreplicated"
        self.assertFails({"x-2020.json": o}, "exactly one source must have role claim (found 2)")

    def test_ref_format(self):
        o = variant()
        o["sources"][1]["ref"] = "https://example.org/paper"
        self.assertFails({"x-2020.json": o}, "ref must be doi:")

    def test_duplicate_ref(self):
        o = variant()
        o["sources"][2]["ref"] = "doi:10.1000/B"
        self.assertFails({"x-2020.json": o}, "is listed twice")

    def test_unknown_key(self):
        self.assertFails({"x-2020.json": variant(tc_celsius=1)}, "unknown key tc_celsius")

    def test_file_name_is_id(self):
        self.assertFails({"other.json": GOOD}, "the file name must be the id")

    def test_duplicate_json_key(self):
        raw = json.dumps(GOOD)[:-1] + ', "status": "retracted"}'
        self.assertFails({"x-2020.json": raw}, "duplicate key")

    def test_measurement_values(self):
        o = variant()
        o["measurements"]["heat_capacity"] = "yes"
        self.assertFails({"x-2020.json": o}, "must be true, false or null")

    def test_numbers(self):
        self.assertFails({"x-2020.json": variant(tc_k=True)}, "tc_k must be a number")
        self.assertFails({"x-2020.json": variant(pressure_gpa=-1)}, "pressure_gpa must be a number")

    def test_claim_cannot_be_independent(self):
        o = variant()
        o["sources"][0]["independent"] = True
        self.assertFails({"x-2020.json": o}, "cannot be independent of itself")

    def test_non_json_file_refused(self):
        self.assertFails({"x-2020.json": GOOD, "notes.txt": "hi"}, "only .json claim files")

    def test_real_claims_pass(self):
        d = os.path.join(ROOT, "claims")
        p = subprocess.run([sys.executable, "-I", CHECKER, d], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
