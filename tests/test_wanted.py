"""Tests for --wanted, the open-task list derived from the claim, prediction and extraction files."""
import contextlib
import importlib.util
import io
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ledger_check", os.path.join(ROOT, "tools", "ledger_check.py"))
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)


def claim(cid, sources, measured=(True, True, True, True), tc_definition="onset"):
    obj = {"id": cid, "tc_definition": tc_definition, "sources": [{"role": "claim", "ref": "doi:10.1/" + cid, "independent": False}] + sources,
           "measurements": dict(zip(lc.MEASUREMENTS, measured))}
    obj["status"] = lc.derive_status(obj["sources"])
    return {cid + ".json": obj}


def rep(independent=True):
    return {"role": "replication", "independent": independent}


class Wanted(unittest.TestCase):
    def tasks(self, claims):
        return [t for _, t in lc.wanted_claims(claims)]

    def test_replication_tasks_follow_the_status(self):
        self.assertEqual(self.tasks(claim("a", [])), ["find an independent replication or a null result"])
        self.assertEqual(self.tasks(claim("a", [rep(False)])), ["find an independent replication or a null result"])
        self.assertEqual(self.tasks(claim("a", [rep()])), ["find a second independent replication, or a null result"])
        self.assertEqual(self.tasks(claim("a", [rep(), rep()])), [])
        self.assertEqual(self.tasks(claim("a", [{"role": "null-result", "independent": True}])), [])

    def test_claims_come_in_id_order(self):
        claims = {**claim("a-b", []), **claim("a", [])}
        self.assertEqual([cid for cid, _ in lc.wanted_claims(claims)], ["a", "a-b"])

    def test_retracted_claims_ask_for_nothing(self):
        self.assertEqual(lc.wanted_claims(claim("a", [{"role": "retraction", "independent": False}], (None, None, None, None))), [])

    def test_each_unchecked_measurement_is_a_task(self):
        got = lc.wanted_claims(claim("a", [rep(), rep()], (True, True, None, None)))
        self.assertEqual([t.split("measurements.")[1] for _, t in got], ["flux_expulsion is null)", "heat_capacity is null)"])
        self.assertEqual(lc.wanted_claims(claim("a", [rep(), rep()], (False, True, True, True))), [])

    def test_unchecked_tc_definition_is_a_task_unless_retracted(self):
        got = lc.wanted_claims(claim("a", [rep(), rep()], tc_definition=None))
        self.assertEqual(got, [("a", "check how the claim paper defines its Tc (tc_definition is null)")])
        self.assertEqual(lc.wanted_claims(claim("a", [{"role": "retraction", "independent": False}], tc_definition=None)), [])

    def test_the_real_ledger(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = lc.main(["--wanted", ROOT])
        self.assertEqual((rc, err.getvalue()), (0, ""))
        lines = out.getvalue().splitlines()
        groups = [l.split("/")[0][len("- [ ] "):] for l in lines]
        self.assertEqual(groups, sorted(groups, key=("claims", "predictions", "extractions").index))
        self.assertIn("claims", groups)
        self.assertIn("extractions", groups)
        self.assertTrue(lines and all(l.startswith("- [ ] ") for l in lines), lines[:3])
        for name in os.listdir(os.path.join(ROOT, "claims")):
            o = lc.load(os.path.join(ROOT, "claims", name))
            asks = any(l.startswith("- [ ] claims/%s: find " % o["id"]) for l in lines)
            self.assertEqual(asks, o["status"] == "unreplicated", name)

    def test_wanted_and_online_together_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(lc.main(["--wanted", "--online"]), 2)


def pred(pid, status="confirmed", method="allen-dynes", mu_star=0.1, thermo=True, dyn=True):
    return {pid + ".json": {"id": pid, "status": status, "method": method, "mu_star": mu_star,
                            "stability": {"thermodynamic": thermo, "dynamic": dyn}, "sources": []}}


class WantedPredictions(unittest.TestCase):
    def tasks(self, preds):
        return lc.wanted_predictions(preds)

    def test_untested_and_not_made_ask_for_evidence(self):
        text = "find a synthesis or a synthesis attempt, or an independent calculation"
        self.assertEqual(self.tasks(pred("a", "untested")), [("a", text)])
        self.assertEqual(self.tasks(pred("a", "not-made")), [("a", text)])
        self.assertEqual(self.tasks(pred("a", "confirmed")), [])
        self.assertEqual(self.tasks(pred("a", "missed")), [])

    def test_retracted_asks_for_nothing(self):
        self.assertEqual(self.tasks(pred("a", "retracted", mu_star=None, thermo=None, dyn=None)), [])

    def test_null_stability_and_mu_star(self):
        got = self.tasks(pred("a", mu_star=None, thermo=None, dyn=None))
        self.assertEqual(got, [
            ("a", "check whether the prediction paper reports thermodynamic stability (stability.thermodynamic is null)"),
            ("a", "check whether the prediction paper reports dynamic stability (stability.dynamic is null)"),
            ("a", "check which mu* the prediction paper uses (mu_star is null)")])

    def test_checked_values_ask_for_nothing(self):
        # A range, "not-stated" and "not-reported" record a check; only null asks for one.
        for mu in ([0.1, 0.13], "not-stated"):
            self.assertEqual(self.tasks(pred("a", mu_star=mu, thermo="not-reported", dyn=False)), [])

    def test_mu_star_task_only_for_methods_that_use_it(self):
        for method in ("eliashberg", "allen-dynes", "mcmillan"):
            self.assertEqual(len(self.tasks(pred("a", method=method, mu_star=None))), 1, method)
        for method in ("ml", "other"):
            self.assertEqual(self.tasks(pred("a", method=method, mu_star=None)), [], method)

    def test_by_id(self):
        preds = {**pred("a-b", "untested"), **pred("a", "untested")}
        self.assertEqual([i for i, _ in self.tasks(preds)], ["a", "a-b"])


def cited(role, ref):
    return {"role": role, "ref": ref}


def extraction(tc=100):
    return {"samples": [{"label": "s", "pressure_gpa": 1, "field_t": 0,
                         "measurements": [{"kind": "resistance", "tc_k": tc, "tc_definition": "onset"}]}]}


class WantedExtractions(unittest.TestCase):
    def tasks(self, claims=None, preds=None, extractions=None, dirs=()):
        return lc.wanted_extractions(claims or {}, preds or {}, extractions or {}, dirs)

    def test_single_and_disputed(self):
        got = self.tasks(extractions={"b": {"x": extraction()},
                                      "a": {"x": extraction(100), "y": extraction(150)},
                                      "c": {"x": extraction(100), "y": extraction(100)}},
                         dirs=["a", "b", "c"])
        self.assertEqual(got, [("a", "extractions disagree; a third extraction settles it"),
                               ("b", "needs a second, independent extraction (do not open the existing one first)")])

    def test_papers_without_a_directory_need_a_first_extraction(self):
        claims = {"c.json": {"sources": [cited("claim", "doi:10.1/A"), cited("replication", "arxiv:2001.00001"),
                                         cited("null-result", "doi:10.1/N"), cited("retraction", "doi:10.1/R"),
                                         cited("comment", "doi:10.1/C")]}}
        preds = {"p.json": {"sources": [cited("prediction", "doi:10.1/P"), cited("synthesis", "doi:10.1/S"),
                                        cited("attempt", "doi:10.1/T"), cited("calculation", "doi:10.1/K")]}}
        first = "needs a first extraction"
        self.assertEqual(self.tasks(claims, preds), [("arxiv-2001-00001", first), ("doi-10-1-a", first),
                                                     ("doi-10-1-n", first), ("doi-10-1-s", first)])
        self.assertEqual(self.tasks(claims, preds, dirs=["doi-10-1-a", "doi-10-1-s"]),
                         [("arxiv-2001-00001", first), ("doi-10-1-n", first)])


class WantedOutput(unittest.TestCase):
    def test_lines_have_the_prefix_of_their_group(self):
        lines = lc.wanted(claim("c", []), pred("p", "untested"), {"k": {"x": extraction()}}, ["k", "doi-10-1-c"])
        self.assertEqual([l.split(":")[0] for l in lines],
                         ["- [ ] claims/c", "- [ ] predictions/p", "- [ ] extractions/k"])


if __name__ == "__main__":
    unittest.main()
