"""Tests for the online check with the network replaced by a stub: nothing here makes a request."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_ledger_check import GOOD  # noqa: E402
from test_predictions import PRED  # noqa: E402
from test_extractions import ext, KEY, path as ext_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ledger_check", os.path.join(ROOT, "tools", "ledger_check.py"))
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)

K = lc.author_key
# What each reference "resolves" to: (registered title, authors). Titles match the test files' titles.
REGISTRY = {
    "doi:10.1000/a": ("A", [K("Ann", "Able")]),
    "doi:10.1000/b": ("B", [K("Bob", "Baker")]),
    "arxiv:2101.00001": ("C", [K("Cy", "Cole")]),
    "doi:10.1000/p": ("P", [K("Pat", "Prior"), K("Quin", "Quill")]),
    "doi:10.1000/s": ("S", [K("Sam", "Stone")]),
    "doi:10.1038/nature14964": ("A paper", [K("Dee", "Dunn")]),
}


def fake_crossref(doi):
    got = REGISTRY.get("doi:" + doi)
    if got is None:
        raise KeyError(doi)
    return got


def fake_arxiv(ids):
    return {i[6:]: REGISTRY[i] for i in ("arxiv:" + x for x in ids) if i in REGISTRY}


def check(files):
    with mock.patch.object(lc, "crossref", fake_crossref), mock.patch.object(lc, "arxiv_batch", fake_arxiv):
        return lc.online_check(files, gap=0)


def pred(**edit):
    o = json.loads(json.dumps(PRED))
    o.update(edit)
    return o


class Online(unittest.TestCase):
    def test_everything_resolves(self):
        errs, warns = check({"claims/x-2020.json": GOOD, "predictions/x-pred-2017.json": PRED,
                             ext_path(): ext()})
        self.assertEqual((errs, warns), ([], []))

    def test_unresolved_refs_in_each_directory(self):
        claim = json.loads(json.dumps(GOOD))
        claim["sources"][1]["ref"] = "doi:10.1000/missing"
        p = pred()
        p["sources"][1]["ref"] = "doi:10.1000/missing2"
        e = ext(ref="doi:10.1000/missing3")
        errs, _ = check({"claims/x-2020.json": claim, "predictions/x-pred-2017.json": p,
                         "extractions/doi-10-1000-missing3/somehandle.json": e})
        text = "\n".join(errs)
        for ref in ("missing", "missing2", "missing3"):
            self.assertIn("doi:10.1000/%s does not resolve" % ref, text)

    def test_a_title_of_another_paper_is_an_error(self):
        # A real ref with a made-up or wrong title is how a hallucinated source looks.
        e = ext()
        e["title"] = "Superconductivity in an unrelated compound"
        errs, warns = check({ext_path(): e})
        self.assertEqual(len(errs), 1, (errs, warns))
        self.assertIn("is registered as another paper", errs[0])

    def test_a_nearly_matching_title_is_a_warning(self):
        lc.TITLE_CLOSE, saved = 0.99, lc.TITLE_CLOSE
        try:
            e = ext()
            e["title"] = "A papers"           # ratio about 0.93 against "A paper"
            errs, warns = check({ext_path(): e})
        finally:
            lc.TITLE_CLOSE = saved
        self.assertEqual(errs, [])
        self.assertEqual(len(warns), 1)
        self.assertIn("title differs", warns[0])

    def test_prediction_independence_uses_the_prediction_paper(self):
        p = pred()
        REGISTRY_S = ("S", [K("Quincy", "Quill")])           # a different first name: still independent
        with mock.patch.dict(REGISTRY, {"doi:10.1000/s": REGISTRY_S}):
            errs, _ = check({"predictions/x-pred-2017.json": p})
        self.assertEqual(errs, [])
        with mock.patch.dict(REGISTRY, {"doi:10.1000/s": ("S", [K("Q.", "Quill")])}):
            errs, _ = check({"predictions/x-pred-2017.json": p})
        self.assertEqual(len(errs), 1)
        self.assertIn("shares authors with the prediction paper: Q. Quill", errs[0])

    def test_claim_independence_still_uses_the_claim_paper(self):
        with mock.patch.dict(REGISTRY, {"doi:10.1000/b": ("B", [K("Ann", "Able")])}):
            errs, _ = check({"claims/x-2020.json": GOOD})
        self.assertEqual(len(errs), 1)
        self.assertIn("shares authors with the claim paper", errs[0])

    def test_a_synthesis_by_the_calculation_authors_only_matters_through_the_prediction_paper(self):
        p = pred()
        p["sources"].append({"role": "calculation", "ref": "doi:10.1000/b", "title": "B", "year": 2018,
                             "independent": True})
        with mock.patch.dict(REGISTRY, {"doi:10.1000/b": ("B", [K("Sam", "Stone")])}):
            errs, _ = check({"predictions/x-pred-2017.json": p})
        self.assertEqual(errs, [])

    def test_crossref_retraction_notice_needs_a_retraction_source(self):
        with mock.patch.dict(REGISTRY, {"doi:10.1000/p": ("Retracted Article: P", [K("Pat", "Prior")])}):
            errs, _ = check({"predictions/x-pred-2017.json": PRED})
        self.assertEqual(len(errs), 1)
        self.assertIn("marks doi:10.1000/p retracted", errs[0])


class UserAgent(unittest.TestCase):
    def test_default_has_no_address(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("LEDGER_MAILTO", None)
            self.assertEqual(lc.user_agent(), lc.USER_AGENT)
            self.assertNotIn("mailto", lc.USER_AGENT)

    def test_mailto_from_the_environment(self):
        with mock.patch.dict(os.environ, {"LEDGER_MAILTO": "me@example.org"}):
            self.assertEqual(lc.user_agent(), lc.USER_AGENT + " (mailto:me@example.org)")

    def test_a_bad_address_is_refused(self):
        for bad in ("me@example.org\r\nX: y", "no at sign", "a@b"):
            with mock.patch.dict(os.environ, {"LEDGER_MAILTO": bad}):
                with self.assertRaises(ValueError):
                    lc.user_agent()

    def test_the_request_carries_it(self):
        seen = {}

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, n):
                return b""

        def fake_urlopen(req, timeout):
            seen.update(req.header_items())
            return Resp()
        with mock.patch.dict(os.environ, {"LEDGER_MAILTO": "me@example.org"}), \
                mock.patch.object(lc.urllib.request, "urlopen", fake_urlopen):
            lc.http_get("https://example.org/")
        self.assertEqual(seen["User-agent"], lc.USER_AGENT + " (mailto:me@example.org)")


class Only(unittest.TestCase):
    def ledger(self, d):
        for name, body in {"claims/x-2020.json": GOOD, "predictions/x-pred-2017.json": PRED,
                           ext_path(): ext()}.items():
            p = os.path.join(d, name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                json.dump(body, f)

    def main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        seen = []

        def fake_online(files, gap=1.0):
            seen.extend(sorted(files))
            return [], []
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.object(lc, "online_check", fake_online):
            rc = lc.main(list(args))
        return rc, seen, out.getvalue() + err.getvalue()

    def test_only_limits_what_is_resolved(self):
        with tempfile.TemporaryDirectory() as d:
            self.ledger(d)
            rc, seen, _ = self.main("--online", d, "--only", "predictions/x-pred-2017.json")
            self.assertEqual((rc, seen), (0, ["predictions/x-pred-2017.json"]))
            rc, seen, _ = self.main("--online", d, "--only", "./claims/x-2020.json", ext_path())
            self.assertEqual((rc, seen), (0, ["claims/x-2020.json", ext_path()]))
            rc, seen, _ = self.main("--online", d)
            self.assertEqual(len(seen), 3)

    def test_an_unknown_path_is_a_warning_and_the_offline_check_still_runs(self):
        with tempfile.TemporaryDirectory() as d:
            self.ledger(d)
            rc, seen, out = self.main("--online", d, "--only", "claims/gone.json")
            self.assertEqual((rc, seen), (0, []))
            self.assertIn("warning: claims/gone.json", out)
            bad = json.loads(json.dumps(GOOD))
            bad["status"] = "retracted"
            with open(os.path.join(d, "claims/x-2020.json"), "w") as f:
                json.dump(bad, f)
            rc, seen, out = self.main("--online", d, "--only", "predictions/x-pred-2017.json")
            self.assertEqual(rc, 1, out)

    def test_usage(self):
        for args in (["--only", "a"], ["--online", "--only"], ["--wanted", "--only", "a"]):
            rc, _, _ = self.main(*args)
            self.assertEqual(rc, 2, args)


if __name__ == "__main__":
    unittest.main()
