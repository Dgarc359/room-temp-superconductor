"""Tests for extraction files: schema, key derivation, matching, pairing, per-paper status, --compare."""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_ledger_check import GOOD, run  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ledger_check", os.path.join(ROOT, "tools", "ledger_check.py"))
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)

REF = "doi:10.1038/nature14964"
KEY = "doi-10-1038-nature14964"


def ext(extractor="somehandle", ref=REF, samples=None):
    return {"ref": ref, "title": "A paper", "extractor": extractor,
            "samples": samples if samples is not None else [sample()]}


def sample(label="sample 1", pressure=155, field=0, tc=203, kind="resistance", definition="onset"):
    return {"label": label, "material": "H3S", "pressure_gpa": pressure, "field_t": field,
            "measurements": [{"kind": kind, "tc_k": tc, "tc_definition": definition, "location": "Fig. 1a"}]}


def path(extractor="somehandle", key=KEY):
    return "extractions/%s/%s.json" % (key, extractor)


def rec(obj):
    return lc.records(obj)


class Keys(unittest.TestCase):
    def test_ref_key(self):
        self.assertEqual(lc.ref_key(REF), KEY)
        self.assertEqual(lc.ref_key("arxiv:2310.12345"), "arxiv-2310-12345")
        self.assertEqual(lc.ref_key("arxiv:cond-mat/0102334"), "arxiv-cond-mat-0102334")
        self.assertEqual(lc.ref_key("doi:10.1103/PhysRevB.77.174503"), "doi-10-1103-physrevb-77-174503")
        self.assertEqual(lc.ref_key("doi:10.1002/(SICI)1521-3773(19980119)37:1/2<75::AID-X>3.0.CO;2-R"),
                         "doi-10-1002-sici-1521-3773-19980119-37-1-2-75-aid-x-3-0-co-2-r")


class Schema(unittest.TestCase):
    def check(self, obj, p=None):
        return lc.check_extraction(p or path(), obj)

    def test_good(self):
        self.assertEqual(self.check(ext()), [])

    def test_key_and_extractor_must_match_the_path(self):
        self.assertIn("the directory must be named for the ref", " ".join(self.check(ext(), path(key="other"))))
        self.assertIn("the file name must be the extractor", " ".join(self.check(ext("someone"))))
        self.assertIn("extractor must be", " ".join(self.check(ext("Some_One"), path("Some_One"))))

    def test_fields(self):
        bad = {
            "samples": [],
            "ref": "https://example.org",
        }
        for k, v in bad.items():
            o = ext()
            o[k] = v
            self.assertTrue(self.check(o), k)
        for k, v, needle in (("pressure_gpa", -1, "pressure_gpa must be"), ("field_t", "0", "field_t must be"),
                             ("label", "x" * 61, "label must be"), ("material", "", "material must be")):
            o = ext()
            o["samples"][0][k] = v
            self.assertIn(needle, " ".join(self.check(o)))
        for k, v, needle in (("kind", "xrd", "kind must be"), ("tc_k", 0, "tc_k must be"),
                             ("tc_definition", None, "tc_definition must be"),
                             ("tc_definition", "peak", "tc_definition must be"),
                             ("location", "", "location must say")):
            o = ext()
            o["samples"][0]["measurements"][0][k] = v
            self.assertIn(needle, " ".join(self.check(o)))

    def test_null_tc_is_allowed(self):
        self.assertEqual(self.check(ext(samples=[sample(tc=None)])), [])

    def test_extra_keys_are_errors(self):
        o = ext()
        o["samples"][0]["measurements"][0]["note"] = "x"
        self.assertIn("unknown key note", " ".join(self.check(o)))
        o = ext()
        o["extra"] = 1
        self.assertIn("unknown key extra", " ".join(self.check(o)))

    def test_empty_lists(self):
        o = ext()
        o["samples"][0]["measurements"] = []
        self.assertIn("measurements must be a list", " ".join(self.check(o)))


class Files(unittest.TestCase):
    def test_good_file_passes_end_to_end(self):
        rc, out = run({"x-2020.json": GOOD, path(): ext()})
        self.assertEqual(rc, 0, out)
        self.assertIn("1 extraction files", out)

    def test_bad_files_fail(self):
        rc, out = run({"x-2020.json": GOOD, path("someone"): ext()})
        self.assertEqual(rc, 1, out)
        raw = json.dumps(ext())[:-1] + ', "title": "again"}'
        rc, out = run({"x-2020.json": GOOD, path(): raw})
        self.assertEqual(rc, 1, out)
        self.assertIn("duplicate key", out)
        rc, out = run({"x-2020.json": GOOD, path(): ext(), "extractions/%s/notes.txt" % KEY: "hi"})
        self.assertEqual(rc, 1, out)
        self.assertIn("only .json files belong", out)
        rc, out = run({"x-2020.json": GOOD, "extractions/stray.json": ext()})
        self.assertEqual(rc, 1, out)
        self.assertIn("only directories", out)


class Matching(unittest.TestCase):
    def match(self, a, b):
        return lc.records_match(rec(ext(samples=[a]))[0], rec(ext(samples=[b]))[0])

    def test_labels_are_normalized(self):
        self.assertTrue(self.match(sample(label="Sample  A"), sample(label=" sample a ")))
        self.assertTrue(self.match(sample(label="Ｓample 1"), sample(label="sample 1")))  # NFKC
        self.assertFalse(self.match(sample(label="sample 1"), sample(label="sample 2")))

    def test_kind_and_definition_must_be_equal(self):
        self.assertFalse(self.match(sample(), sample(kind="magnetization")))
        self.assertFalse(self.match(sample(), sample(definition="midpoint")))

    def test_pressure_is_max_1_gpa_or_5_percent_of_the_larger(self):
        self.assertTrue(self.match(sample(pressure=10), sample(pressure=11)))
        self.assertFalse(self.match(sample(pressure=10), sample(pressure=11.01)))
        self.assertTrue(self.match(sample(pressure=100), sample(pressure=105)))
        self.assertFalse(self.match(sample(pressure=100), sample(pressure=106)))
        self.assertTrue(self.match(sample(pressure=0), sample(pressure=1)))
        self.assertTrue(self.match(sample(pressure=95), sample(pressure=100)))   # 5 of the larger (100)
        self.assertTrue(self.match(sample(pressure=100), sample(pressure=95)))

    def test_field_is_max_point_1_t_or_5_percent(self):
        self.assertTrue(self.match(sample(field=0), sample(field=0.1)))
        self.assertFalse(self.match(sample(field=0), sample(field=0.11)))
        self.assertTrue(self.match(sample(field=10), sample(field=10.5)))
        self.assertFalse(self.match(sample(field=10), sample(field=10.6)))

    def test_tc_is_max_1_k_or_2_percent(self):
        self.assertTrue(self.match(sample(tc=10), sample(tc=11)))
        self.assertFalse(self.match(sample(tc=10), sample(tc=11.01)))
        self.assertTrue(self.match(sample(tc=200), sample(tc=204)))
        self.assertFalse(self.match(sample(tc=200), sample(tc=204.1)))
        self.assertTrue(self.match(sample(tc=None), sample(tc=None)))
        self.assertFalse(self.match(sample(tc=None), sample(tc=1)))


class Pairing(unittest.TestCase):
    def two(self, *tcs):
        return ext(samples=[sample(label="s%d" % i, tc=t) for i, t in enumerate(tcs)])

    def test_agree_needs_every_record_paired_one_to_one(self):
        a = self.two(100, 100)
        self.assertTrue(lc.extractions_agree(a, self.two(100, 100)))
        self.assertFalse(lc.extractions_agree(a, self.two(100)))
        one = ext(samples=[sample(label="s", tc=100), sample(label="s", tc=100)])
        self.assertFalse(lc.extractions_agree(one, ext(samples=[sample(label="s", tc=100)])))
        self.assertTrue(lc.extractions_agree(one, copy.deepcopy(one)))

    def test_a_perfect_matching_is_found_where_greedy_fails(self):
        def e(*pairs):
            return ext(samples=[sample(label="s", pressure=p, tc=t) for p, t in pairs])
        a = e((10, 100), (11, 98))
        b = e((10, 100), (11, 101.5))
        ra, rb = lc.records(a), lc.records(b)
        # a1 matches b1 and b2; a2 matches only b1. Taking b1 for a1 first strands a2.
        self.assertTrue(lc.records_match(ra[0], rb[0]) and lc.records_match(ra[0], rb[1]))
        self.assertTrue(lc.records_match(ra[1], rb[0]) and not lc.records_match(ra[1], rb[1]))
        self.assertTrue(lc.extractions_agree(a, b))
        pairs, left_a, left_b = lc.pair_records(ra, rb)
        self.assertEqual((len(pairs), left_a, left_b), (2, [], []))

    def test_agree_is_symmetric(self):
        import itertools
        pool = [(p, t) for p in (10, 11) for t in (98, 100, 101.5)]
        for na, nb in ((2, 2), (2, 3), (3, 3)):
            for xs in itertools.combinations(pool, na):
                for ys in itertools.combinations(pool, nb):
                    a = ext(samples=[sample(label="s", pressure=p, tc=t) for p, t in xs])
                    b = ext(samples=[sample(label="s", pressure=p, tc=t) for p, t in ys])
                    self.assertEqual(lc.extractions_agree(a, b), lc.extractions_agree(b, a), (xs, ys))

    def test_unmatched_records_come_from_a_maximum_matching_in_sorted_order(self):
        a = ext(samples=[sample(label="s", pressure=10, tc=100), sample(label="s", pressure=11, tc=98),
                         sample(label="s", pressure=50, tc=5)])
        b = ext(samples=[sample(label="s", pressure=10, tc=100), sample(label="s", pressure=11, tc=101.5),
                         sample(label="s", pressure=40, tc=None), sample(label="s", pressure=30, tc=7)])
        _, left_a, left_b = lc.pair_records(lc.records(a), lc.records(b))
        self.assertEqual([r[1] for r in left_a], [50])
        self.assertEqual([r[1] for r in left_b], [30, 40])
        self.assertFalse(lc.extractions_agree(a, b))

    def test_order_of_samples_does_not_matter(self):
        self.assertTrue(lc.extractions_agree(self.two(100, 50), ext(samples=[sample(label="s1", tc=50),
                                                                              sample(label="s0", tc=100)])))

    def test_status_per_paper(self):
        a, b, c = ext("a"), ext("b"), ext("c", samples=[sample(tc=150)])
        self.assertEqual(lc.paper_status({"a": a}), "single")
        self.assertEqual(lc.paper_status({"a": a, "b": b}), "agreed")
        self.assertEqual(lc.paper_status({"a": a, "c": c}), "disputed")
        self.assertEqual(lc.paper_status({"a": a, "b": b, "c": c}), "agreed")
        d = ext("d", samples=[sample(tc=250)])
        self.assertEqual(lc.paper_status({"a": a, "c": c, "d": d}), "disputed")
        self.assertEqual(lc.paper_status({"a": a, "c": c, "e": ext("e")}), "agreed")


class Compare(unittest.TestCase):
    def run_compare(self, files, key=KEY):
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, "claims"))
            for name, body in files.items():
                p = os.path.join(d, name)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    json.dump(body, f)
            p = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "ledger_check.py"),
                                "--compare", "extractions/" + key, d], capture_output=True, text=True, timeout=60)
            return p.returncode, p.stdout + p.stderr

    def test_agree_and_disagree(self):
        rc, out = self.run_compare({path("a"): ext("a"), path("b"): ext("b")})
        self.assertEqual((rc, out.strip()), (0, "a and b: agree"))
        rc, out = self.run_compare({path("a"): ext("a"), path("b"): ext("b", samples=[sample(tc=150)])})
        self.assertEqual(rc, 0, out)
        self.assertIn("a and b: disagree", out)
        self.assertIn("only a:", out)
        self.assertIn("only b:", out)
        self.assertIn("150", out)

    def test_bad_directory_is_a_usage_error(self):
        rc, out = self.run_compare({path("a"): ext("a")}, key="nope")
        self.assertEqual(rc, 2, out)


if __name__ == "__main__":
    unittest.main()
