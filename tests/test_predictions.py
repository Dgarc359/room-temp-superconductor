"""Tests for prediction files: the schema, the cross-file `claims` check and the role-limited keys."""
import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_ledger_check import GOOD, run  # noqa: E402

PRED = {
    "id": "x-pred-2017", "material": "X", "family": "hydride", "structure": "Fm-3m", "pressure_gpa": 200,
    "predicted_tc_k": 200, "method": "allen-dynes", "mu_star": 0.1,
    "stability": {"thermodynamic": True, "dynamic": None}, "year": 2017, "status": "confirmed",
    "summary": "A test prediction.", "claims": ["x-2020"],
    "sources": [
        {"role": "prediction", "ref": "doi:10.1000/p", "title": "P", "year": 2017, "independent": False},
        {"role": "synthesis", "ref": "doi:10.1000/s", "title": "S", "year": 2019, "independent": True,
         "measured_tc_k": 180, "note": "Near 190 GPa."},
    ],
}
PATH = "predictions/x-pred-2017.json"


def variant(**changes):
    o = copy.deepcopy(PRED)
    o.update(changes)
    return o


def files(pred, name=PATH):
    return {"x-2020.json": GOOD, name: pred}


class Predictions(unittest.TestCase):
    def assertFails(self, pred, needle, name=PATH, extra=None):
        rc, out = run({**files(pred, name), **(extra or {})})
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)

    def assertPasses(self, pred):
        rc, out = run(files(pred))
        self.assertEqual(rc, 0, out)

    def test_good_prediction_passes(self):
        self.assertPasses(PRED)

    def test_missing_directory_is_empty(self):
        rc, out = run({"x-2020.json": GOOD})
        self.assertEqual(rc, 0, out)
        self.assertIn("0 prediction files", out)

    def test_claims_must_exist(self):
        self.assertFails(variant(claims=["nope-2020"]), "claims/nope-2020.json does not exist")
        self.assertPasses(variant(claims=[]))
        self.assertFails(variant(claims=["x-2020", "x-2020"]), "twice")
        self.assertFails(variant(claims="x-2020"), "claims must be a list")

    def test_stated_status_must_match(self):
        self.assertFails(variant(status="untested"), "its sources make it 'confirmed'")

    def test_status_follows_tolerance(self):
        o = variant(status="missed")
        o["sources"][1]["measured_tc_k"] = 100
        self.assertPasses(o)
        o["sources"][1]["measured_tc_k"] = 240
        self.assertFails(o, "its sources make it 'confirmed'")
        o["sources"][1]["measured_tc_k"] = 240.01
        self.assertPasses(o)

    def test_null_synthesis_needs_lowest_t_below_80_percent(self):
        o = variant(status="missed")
        o["sources"][1]["measured_tc_k"] = None
        self.assertFails(o, "needs lowest_t_k")
        o["sources"][1]["lowest_t_k"] = 160
        self.assertFails(o, "lowest_t_k must be below 0.8 x predicted_tc_k")
        o["sources"][1]["lowest_t_k"] = 159.9
        self.assertPasses(o)

    def test_extra_keys_are_limited_by_role(self):
        o = variant()
        o["sources"][0]["measured_tc_k"] = 5
        self.assertFails(o, "unknown key measured_tc_k")
        o = variant()
        o["sources"][1]["computed_tc_k"] = 5
        self.assertFails(o, "unknown key computed_tc_k")
        o = variant(status="confirmed")
        o["sources"].append({"role": "calculation", "ref": "doi:10.1000/c", "title": "C", "year": 2018,
                             "independent": True, "computed_tc_k": 190})
        self.assertPasses(o)
        o["sources"][2]["measured_tc_k"] = 190
        self.assertFails(o, "unknown key measured_tc_k")
        o = variant()
        del o["sources"][1]["measured_tc_k"]
        self.assertFails(o, "missing measured_tc_k")

    def test_tc_numbers(self):
        for k, v in (("measured_tc_k", 0), ("measured_tc_k", "250"), ("lowest_t_k", -1)):
            o = variant(status="untested")
            o["sources"][1][k] = v
            self.assertFails(o, "%s must be a number of kelvin above 0" % k)

    def test_exactly_one_prediction_source(self):
        o = variant()
        o["sources"][1]["role"] = "prediction"
        o["sources"][1].pop("measured_tc_k")
        o["status"] = "untested"
        self.assertFails(o, "exactly one source must have role prediction (found 2)")

    def test_prediction_paper_is_not_independent_of_itself(self):
        o = variant()
        o["sources"][0]["independent"] = True
        self.assertFails(o, "cannot be independent of itself")

    def test_scalars(self):
        self.assertFails(variant(predicted_tc_k=0), "predicted_tc_k must be")
        self.assertFails(variant(pressure_gpa=-1), "pressure_gpa must be")
        self.assertFails(variant(method="dft"), "method must be one of")
        self.assertFails(variant(family="pnictide"), "family must be one of")
        self.assertFails(variant(mu_star=0.6), "mu_star must be")
        self.assertFails(variant(mu_star="0.1"), "mu_star must be")
        self.assertPasses(variant(mu_star=None))
        self.assertPasses(variant(mu_star=0.5))

    def test_mu_star_range_and_not_stated(self):
        # A paper that gives a range or no mu* has been checked: neither may look like null.
        self.assertPasses(variant(mu_star=[0.1, 0.13]))
        self.assertPasses(variant(mu_star=[0, 0.5]))
        self.assertPasses(variant(mu_star="not-stated"))
        for bad in ([0.13, 0.1], [0.1, 0.1], [0.1], [0.1, 0.2, 0.3], [0.1, 0.6], [-0.1, 0.1], [0.1, True],
                    [0.1, "0.2"], "unknown", {"low": 0.1}):
            self.assertFails(variant(mu_star=bad), "mu_star must be")
        self.assertFails(variant(structure="x" * 61), "structure must be")
        self.assertFails(variant(year=True), "year must be")

    def test_stability_keys(self):
        self.assertFails(variant(stability={"thermodynamic": True}), "missing dynamic")
        self.assertFails(variant(stability={"thermodynamic": True, "dynamic": 1}), "stability.dynamic must be")
        self.assertPasses(variant(stability={"thermodynamic": "not-reported", "dynamic": False}))
        self.assertFails(variant(stability={"thermodynamic": True, "dynamic": "unknown"}), "stability.dynamic must be")
        self.assertFails(variant(stability={"thermodynamic": True, "dynamic": None, "x": 1}), "unknown key x")

    def test_file_name_is_id(self):
        self.assertFails(PRED, "the file name must be the id", name="predictions/other.json")

    def test_unknown_key_and_duplicate_key(self):
        self.assertFails(variant(tc_k=1), "unknown key tc_k")
        raw = json.dumps(PRED)[:-1] + ', "status": "missed"}'
        rc, out = run({"x-2020.json": GOOD, PATH: raw})
        self.assertEqual(rc, 1, out)
        self.assertIn("duplicate key", out)

    def test_non_json_file_refused(self):
        self.assertFails(PRED, "only .json files belong in predictions/", extra={"predictions/notes.txt": "hi"})


if __name__ == "__main__":
    unittest.main()
