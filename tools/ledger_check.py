#!/usr/bin/env python3
"""Check every claim file in a directory (default: claims/).

Offline (the default): each file must match the format in CONTRIBUTING.md, and
its stated status must equal the status the rules derive from its sources:

  1. retracted       any source has role "retraction"
  2. reproduced      at least two "replication" sources with independent: true
  3. not-reproduced  at least one "null-result" source
  4. unreplicated    anything else

--online also looks up every DOI (api.crossref.org) and arXiv id
(export.arxiv.org) and fails when a reference does not resolve, when a source
marked independent shares an author with the claim paper, or when Crossref
marks the claim paper retracted and the file lists no retraction. A title far
from the registered one (similarity below TITLE_MISMATCH) is an error, since the
ref then points at another paper; a smaller difference is a warning.

--wanted prints the open tasks the ledger shows, one Markdown checklist line
each: unreplicated claims that need an independent replication or a null
result, and measurements nobody has checked in the claim paper yet.

Standard library only, Python 3.9+. Exit status 0 when every file passes.
"""
import difflib
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from fractions import Fraction

ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DOI_RE = re.compile(r"^doi:10\.[0-9]{4,9}/[!-~]+$")
ARXIV_RE = re.compile(r"^arxiv:([0-9]{4}\.[0-9]{4,5}|[a-z-]+(\.[A-Z]{2})?/[0-9]{7})$")
FAMILIES = ("hydride", "cuprate", "nickelate", "iron-based", "other")
TC_DEFINITIONS = ("onset", "midpoint", "zero-resistance", "magnetization-onset", "other")
STATUSES = ("retracted", "reproduced", "not-reproduced", "unreplicated")
ROLES = ("claim", "replication", "null-result", "retraction", "comment")
MEASUREMENTS = ("zero_resistance", "diamagnetism", "flux_expulsion", "heat_capacity")
TOP_KEYS = ("id", "material", "family", "tc_k", "tc_definition", "pressure_gpa", "year", "status",
            "summary", "measurements", "sources")
SOURCE_KEYS = ("role", "ref", "title", "year", "independent")
SOURCE_OPTIONAL = ("note",)
MAX_SOURCES = 50
TITLE_CLOSE = 0.85     # below this similarity to the registered title: a warning (formatting, a subtitle)
TITLE_MISMATCH = 0.5   # below this: an error, the ref points at another paper
PREDICTION_TOLERANCE = 0.2   # a synthesis confirms a prediction within this share of the predicted Tc
NOT_STATED = "not-stated"     # mu_star: the paper gives no mu*
NOT_REPORTED = "not-reported" # stability: the paper does not say
LOWEST_T_SHARE = 0.8         # a null synthesis must have cooled below this share of the predicted Tc
PREDICTION_STATUSES = ("retracted", "confirmed", "missed", "not-made", "untested")
PREDICTION_ROLES = ("prediction", "calculation", "synthesis", "attempt", "retraction", "comment")
METHODS = ("eliashberg", "allen-dynes", "mcmillan", "ml", "other")
PREDICTION_KEYS = ("id", "material", "family", "structure", "pressure_gpa", "predicted_tc_k", "method",
                   "mu_star", "stability", "year", "status", "summary", "claims", "sources")
STABILITY_KEYS = ("thermodynamic", "dynamic")
EXTRACTION_KEYS = ("ref", "title", "extractor", "samples")
SAMPLE_KEYS = ("label", "material", "pressure_gpa", "field_t", "measurements")
MEASUREMENT_KEYS = ("kind", "tc_k", "tc_definition", "location")
MEASUREMENT_KINDS = ("resistance", "magnetization", "heat-capacity", "other")
MAX_SAMPLES = 50
MAX_READINGS = 50
# Two records match when each pair of values is within max(floor, share x the larger one).
PRESSURE_TOLERANCE = (1, 0.05)   # GPa, share
FIELD_TOLERANCE = (0.1, 0.05)    # T, share
TC_TOLERANCE = (1, 0.02)         # K, share
# role -> (required extra source keys, optional extra source keys)
PREDICTION_SOURCE_EXTRA = {"calculation": ((), ("computed_tc_k",)),
                           "synthesis": (("measured_tc_k",), ("lowest_t_k",))}
USER_AGENT = "room-temp-superconductor-ledger-check"


class DuplicateKey(ValueError):
    pass


def no_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise DuplicateKey("duplicate key %r" % k)
        out[k] = v
    return out


def derive_status(sources):
    roles = [s.get("role") for s in sources if isinstance(s, dict)]
    if "retraction" in roles:
        return "retracted"
    independent = [s for s in sources if isinstance(s, dict) and s.get("role") == "replication"
                   and s.get("independent") is True]
    if len(independent) >= 2:
        return "reproduced"
    if "null-result" in roles:
        return "not-reproduced"
    return "unreplicated"


def is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def mu_star_ok(mu):
    """A number from 0 to 0.5, a range [low, high] with 0 <= low < high <= 0.5, "not-stated"
    (the paper gives none), or null (nobody has checked yet)."""
    if mu is None or mu == NOT_STATED:
        return True
    if is_number(mu):
        return 0 <= mu <= 0.5
    return (isinstance(mu, list) and len(mu) == 2 and all(is_number(x) for x in mu)
            and 0 <= mu[0] < mu[1] <= 0.5)


def is_tristate(x):
    """true, false or null (1 and 0 are not booleans here, although 1 == True)."""
    return x is None or isinstance(x, bool)


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def text_ok(x, maxlen):
    if not isinstance(x, str) or not x.strip() or len(x) > maxlen:
        return False
    return not any(unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs") for c in x)


def check_keys(obj, required, optional, where, errs):
    missing = [k for k in required if k not in obj]
    unknown = [k for k in obj if k not in required and k not in optional]
    if missing:
        errs.append("%s: missing %s" % (where, ", ".join(missing)))
    if unknown:
        errs.append("%s: unknown key %s" % (where, ", ".join(sorted(unknown))))


def check_source(s, where, roles, required_extra, optional_extra, refs, errs):
    """The keys every source has (role, ref, title, year, independent, optional note),
    plus the extra keys the caller allows for this source's role."""
    check_keys(s, SOURCE_KEYS + tuple(required_extra), SOURCE_OPTIONAL + tuple(optional_extra), where, errs)
    if s.get("role") not in roles:
        errs.append("%s: role must be one of %s" % (where, ", ".join(roles)))
    ref = s.get("ref")
    if not isinstance(ref, str) or not (DOI_RE.match(ref) or ARXIV_RE.match(ref)):
        errs.append("%s: ref must be doi:10.NNNN/... or arxiv:NNNN.NNNNN" % where)
    elif ref.lower() in refs:
        errs.append("%s: %s is listed twice" % (where, ref))
    else:
        refs.append(ref.lower())
    if not text_ok(s.get("title"), 400):
        errs.append("%s: title must be the paper's title" % where)
    if not is_int(s.get("year")) or not 1900 <= s.get("year") <= 2100:
        errs.append("%s: year must be a whole year" % where)
    if not isinstance(s.get("independent"), bool):
        errs.append("%s: independent must be true or false" % where)
    if "note" in s and not text_ok(s["note"], 600):
        errs.append("%s: note must be a text of at most 600 characters" % where)


def check_claim(name, obj):
    """Errors for one parsed claim file; name is its path under ROOT (claims/<id>.json)."""
    errs = []
    if not isinstance(obj, dict):
        return ["%s: the file must hold one JSON object" % name]
    check_keys(obj, TOP_KEYS, (), name, errs)
    cid = obj.get("id")
    if not isinstance(cid, str) or not ID_RE.match(cid) or len(cid) > 64:
        errs.append("%s: id must be lowercase words joined by '-'" % name)
    elif os.path.basename(name) != cid + ".json":
        errs.append("%s: the file name must be the id plus .json (%s.json)" % (name, cid))
    if not text_ok(obj.get("material"), 120):
        errs.append("%s: material must be a short text" % name)
    if obj.get("family") not in FAMILIES:
        errs.append("%s: family must be one of %s" % (name, ", ".join(FAMILIES)))
    tc = obj.get("tc_k")
    if not is_number(tc) or not 0 < tc < 1000:
        errs.append("%s: tc_k must be a number of kelvin between 0 and 1000" % name)
    if obj.get("tc_definition") not in TC_DEFINITIONS + (None,):
        errs.append("%s: tc_definition must be one of %s, or null" % (name, ", ".join(TC_DEFINITIONS)))
    p = obj.get("pressure_gpa")
    if not is_number(p) or not 0 <= p < 1000:
        errs.append("%s: pressure_gpa must be a number of GPa from 0 (ambient) to 1000" % name)
    year = obj.get("year")
    if not is_int(year) or not 1900 <= year <= 2100:
        errs.append("%s: year must be a whole year" % name)
    if obj.get("status") not in STATUSES:
        errs.append("%s: status must be one of %s" % (name, ", ".join(STATUSES)))
    if not text_ok(obj.get("summary"), 600):
        errs.append("%s: summary must be a text of at most 600 characters" % name)
    m = obj.get("measurements")
    if not isinstance(m, dict):
        errs.append("%s: measurements must be an object" % name)
    else:
        check_keys(m, MEASUREMENTS, (), name + " measurements", errs)
        for k in MEASUREMENTS:
            if k in m and not is_tristate(m[k]):
                errs.append("%s: measurements.%s must be true, false or null" % (name, k))
    sources = obj.get("sources")
    if not isinstance(sources, list) or not sources or len(sources) > MAX_SOURCES:
        errs.append("%s: sources must be a list of 1 to %d sources" % (name, MAX_SOURCES))
        return errs
    refs = []
    for i, s in enumerate(sources):
        where = "%s sources[%d]" % (name, i)
        if not isinstance(s, dict):
            errs.append("%s: must be an object" % where)
            continue
        check_source(s, where, ROLES, (), (), refs, errs)
        if s.get("role") == "claim" and s.get("independent") is True:
            errs.append("%s: the claim paper cannot be independent of itself" % where)
    claims = [s for s in sources if isinstance(s, dict) and s.get("role") == "claim"]
    if len(claims) != 1:
        errs.append("%s: exactly one source must have role claim (found %d)" % (name, len(claims)))
    if obj.get("status") in STATUSES:
        derived = derive_status(sources)
        if derived != obj["status"]:
            errs.append("%s: status is %r but its sources make it %r (see the status rules)"
                        % (name, obj["status"], derived))
    return errs


def exact(x):
    """A number as the exact decimal it was written as, so that a comparison at a
    boundary (a measured Tc exactly 20% off) does not depend on binary rounding."""
    return Fraction(repr(x))


def derive_prediction_status(sources, predicted_tc_k):
    """The status the rules give a prediction (README): retracted, confirmed, missed,
    not-made, untested, from the role of each source and each synthesis' measured Tc."""
    ok = [s for s in sources if isinstance(s, dict)]
    roles = [s.get("role") for s in ok]
    if "retraction" in roles:
        return "retracted"
    syntheses = [s for s in ok if s.get("role") == "synthesis"]
    if is_number(predicted_tc_k):
        limit = exact(PREDICTION_TOLERANCE) * exact(predicted_tc_k)
        for s in syntheses:
            m = s.get("measured_tc_k")
            if is_number(m) and abs(exact(m) - exact(predicted_tc_k)) <= limit:
                return "confirmed"
    if syntheses:
        return "missed"
    if "attempt" in roles:
        return "not-made"
    return "untested"


def check_prediction(name, obj, claim_ids=None):
    """Errors for one parsed prediction file; name is its path under ROOT
    (predictions/<id>.json). claim_ids, when given, is the set of ids that exist
    as claims/<id>.json, which every entry of `claims` must be."""
    errs = []
    if not isinstance(obj, dict):
        return ["%s: the file must hold one JSON object" % name]
    check_keys(obj, PREDICTION_KEYS, (), name, errs)
    pid = obj.get("id")
    if not isinstance(pid, str) or not ID_RE.match(pid) or len(pid) > 64:
        errs.append("%s: id must be lowercase words joined by '-'" % name)
    elif os.path.basename(name) != pid + ".json":
        errs.append("%s: the file name must be the id plus .json (%s.json)" % (name, pid))
    if not text_ok(obj.get("material"), 120):
        errs.append("%s: material must be a short text" % name)
    if obj.get("family") not in FAMILIES:
        errs.append("%s: family must be one of %s" % (name, ", ".join(FAMILIES)))
    if not text_ok(obj.get("structure"), 60):
        errs.append("%s: structure must be a short text of at most 60 characters" % name)
    p = obj.get("pressure_gpa")
    if not is_number(p) or p < 0:
        errs.append("%s: pressure_gpa must be a number of GPa, 0 or more" % name)
    tc = obj.get("predicted_tc_k")
    if not is_number(tc) or tc <= 0:
        errs.append("%s: predicted_tc_k must be a number of kelvin above 0" % name)
    if obj.get("method") not in METHODS:
        errs.append("%s: method must be one of %s" % (name, ", ".join(METHODS)))
    if not mu_star_ok(obj.get("mu_star")):
        errs.append("%s: mu_star must be a number from 0 to 0.5, a range [low, high] within it, "
                    "\"not-stated\", or null" % name)
    st = obj.get("stability")
    if not isinstance(st, dict):
        errs.append("%s: stability must be an object" % name)
    else:
        check_keys(st, STABILITY_KEYS, (), name + " stability", errs)
        for k in STABILITY_KEYS:
            if k in st and not (is_tristate(st[k]) or st[k] == NOT_REPORTED):
                errs.append("%s: stability.%s must be true, false, \"not-reported\" or null" % (name, k))
    year = obj.get("year")
    if not is_int(year) or not 1900 <= year <= 2100:
        errs.append("%s: year must be a whole year" % name)
    if obj.get("status") not in PREDICTION_STATUSES:
        errs.append("%s: status must be one of %s" % (name, ", ".join(PREDICTION_STATUSES)))
    if not text_ok(obj.get("summary"), 600):
        errs.append("%s: summary must be a text of at most 600 characters" % name)
    cl = obj.get("claims")
    if not isinstance(cl, list):
        errs.append("%s: claims must be a list of claim ids" % name)
    else:
        for i, c in enumerate(cl):
            if not isinstance(c, str) or not ID_RE.match(c) or len(c) > 64:
                errs.append("%s: claims[%d] must be a claim id" % (name, i))
            elif cl.index(c) != i:
                errs.append("%s: claims lists %s twice" % (name, c))
            elif claim_ids is not None and c not in claim_ids:
                errs.append("%s: claims lists %s, but claims/%s.json does not exist" % (name, c, c))
    sources = obj.get("sources")
    if not isinstance(sources, list) or not sources or len(sources) > MAX_SOURCES:
        errs.append("%s: sources must be a list of 1 to %d sources" % (name, MAX_SOURCES))
        return errs
    refs = []
    for i, s in enumerate(sources):
        where = "%s sources[%d]" % (name, i)
        if not isinstance(s, dict):
            errs.append("%s: must be an object" % where)
            continue
        role = s.get("role")
        req, opt = PREDICTION_SOURCE_EXTRA.get(role, ((), ()))
        check_source(s, where, PREDICTION_ROLES, req, opt, refs, errs)
        if role == "prediction" and s.get("independent") is True:
            errs.append("%s: the prediction paper cannot be independent of itself" % where)
        for k in ("computed_tc_k", "measured_tc_k", "lowest_t_k"):
            if k in s and k in req + opt and not (k == "measured_tc_k" and s[k] is None):
                if not is_number(s[k]) or s[k] <= 0:
                    errs.append("%s: %s must be a number of kelvin above 0%s"
                                % (where, k, ", or null" if k == "measured_tc_k" else ""))
        if role == "synthesis" and "measured_tc_k" in s and s["measured_tc_k"] is None:
            low = s.get("lowest_t_k")
            if low is None:
                errs.append("%s: a synthesis with measured_tc_k null needs lowest_t_k, the lowest "
                            "temperature reached" % where)
            elif is_number(low) and is_number(tc) and exact(low) >= exact(LOWEST_T_SHARE) * exact(tc):
                errs.append("%s: lowest_t_k must be below %s x predicted_tc_k, or the source did not "
                            "test the prediction: list it as a comment" % (where, LOWEST_T_SHARE))
    preds = [s for s in sources if isinstance(s, dict) and s.get("role") == "prediction"]
    if len(preds) != 1:
        errs.append("%s: exactly one source must have role prediction (found %d)" % (name, len(preds)))
    if obj.get("status") in PREDICTION_STATUSES:
        derived = derive_prediction_status(sources, tc)
        if derived != obj["status"]:
            errs.append("%s: status is %r but its sources make it %r (see the status rules)"
                        % (name, obj["status"], derived))
    return errs


def ref_key(ref):
    """The extraction directory name for a paper: the ref lowercased, every run of
    characters outside [a-z0-9] replaced by one '-', leading and trailing '-' removed."""
    return re.sub(r"[^a-z0-9]+", "-", ref.lower()).strip("-")


def check_extraction(name, obj):
    """Errors for one parsed extraction file; name is its path under ROOT
    (extractions/<key>/<extractor>.json)."""
    errs = []
    if not isinstance(obj, dict):
        return ["%s: the file must hold one JSON object" % name]
    check_keys(obj, EXTRACTION_KEYS, (), name, errs)
    directory = os.path.basename(os.path.dirname(name))
    stem = os.path.basename(name)[:-5]
    ref = obj.get("ref")
    if not isinstance(ref, str) or not (DOI_RE.match(ref) or ARXIV_RE.match(ref)):
        errs.append("%s: ref must be doi:10.NNNN/... or arxiv:NNNN.NNNNN" % name)
    elif ref_key(ref) != directory:
        errs.append("%s: the directory must be named for the ref (%s)" % (name, ref_key(ref)))
    if not text_ok(obj.get("title"), 300):
        errs.append("%s: title must be the paper's title, at most 300 characters" % name)
    ex = obj.get("extractor")
    if not isinstance(ex, str) or not ID_RE.match(ex) or len(ex) > 64:
        errs.append("%s: extractor must be your lowercase GitHub handle" % name)
    elif ex != stem:
        errs.append("%s: the file name must be the extractor plus .json (%s.json)" % (name, ex))
    samples = obj.get("samples")
    if not isinstance(samples, list) or not samples or len(samples) > MAX_SAMPLES:
        errs.append("%s: samples must be a list of 1 to %d samples" % (name, MAX_SAMPLES))
        return errs
    for i, smp in enumerate(samples):
        where = "%s samples[%d]" % (name, i)
        if not isinstance(smp, dict):
            errs.append("%s: must be an object" % where)
            continue
        check_keys(smp, SAMPLE_KEYS, (), where, errs)
        if not text_ok(smp.get("label"), 60):
            errs.append("%s: label must be the paper's name for the sample, at most 60 characters" % where)
        if not text_ok(smp.get("material"), 120):
            errs.append("%s: material must be a short text" % where)
        for k in ("pressure_gpa", "field_t"):
            if not is_number(smp.get(k)) or smp[k] < 0:
                errs.append("%s: %s must be a number, 0 or more" % (where, k))
        ms = smp.get("measurements")
        if not isinstance(ms, list) or not ms or len(ms) > MAX_READINGS:
            errs.append("%s: measurements must be a list of 1 to %d measurements" % (where, MAX_READINGS))
            continue
        for j, m in enumerate(ms):
            w = "%s measurements[%d]" % (where, j)
            if not isinstance(m, dict):
                errs.append("%s: must be an object" % w)
                continue
            check_keys(m, MEASUREMENT_KEYS, (), w, errs)
            if m.get("kind") not in MEASUREMENT_KINDS:
                errs.append("%s: kind must be one of %s" % (w, ", ".join(MEASUREMENT_KINDS)))
            tc = m.get("tc_k")
            if tc is not None and (not is_number(tc) or tc <= 0):
                errs.append("%s: tc_k must be a number of kelvin above 0, or null" % w)
            if m.get("tc_definition") not in TC_DEFINITIONS:
                errs.append("%s: tc_definition must be one of %s" % (w, ", ".join(TC_DEFINITIONS)))
            if not text_ok(m.get("location"), 60):
                errs.append("%s: location must say where in the paper, at most 60 characters" % w)
    return errs


def norm_label(label):
    return " ".join(unicodedata.normalize("NFKC", label).lower().split())


def records(obj):
    """One record per measurement of a checked extraction, sorted:
    (label, pressure_gpa, field_t, kind, tc_definition, tc_k)."""
    out = [(norm_label(smp["label"]), smp["pressure_gpa"], smp["field_t"], m["kind"], m["tc_definition"], m["tc_k"])
           for smp in obj["samples"] for m in smp["measurements"]]
    # Sorted by (label, pressure_gpa, field_t, kind, tc_definition, tc_k with null first).
    return sorted(out, key=lambda r: (r[0], exact(r[1]), exact(r[2]), r[3], r[4], r[5] is not None,
                                      exact(r[5]) if r[5] is not None else 0))


def within(a, b, tolerance):
    floor, share = tolerance
    return abs(exact(a) - exact(b)) <= max(exact(floor), exact(share) * max(exact(a), exact(b)))


def records_match(a, b):
    """Whether two records describe the same reading (section 3.2 of the spec)."""
    (la, pa, fa, ka, da, ta), (lb, pb, fb, kb, db, tb) = a, b
    if la != lb or ka != kb or da != db:
        return False
    if not within(pa, pb, PRESSURE_TOLERANCE) or not within(fa, fb, FIELD_TOLERANCE):
        return False
    if ta is None or tb is None:
        return ta is None and tb is None
    return within(ta, tb, TC_TOLERANCE)


def maximum_matching(a, b):
    """A maximum matching of the records in a with those in b, by augmenting paths:
    returns {index in a: index in b}. Only records with the same (label, kind,
    tc_definition) can match, so each such group is matched on its own."""
    groups = {}
    for i, r in enumerate(a):
        groups.setdefault((r[0], r[3], r[4]), ([], []))[0].append(i)
    for j, r in enumerate(b):
        if (r[0], r[3], r[4]) in groups:
            groups[(r[0], r[3], r[4])][1].append(j)
    matched = {}                                  # index in b -> index in a
    for left, right in groups.values():
        def augment(i, seen):
            for j in right:
                if j not in seen and records_match(a[i], b[j]):
                    seen.add(j)
                    if j not in matched or augment(matched[j], seen):
                        matched[j] = i
                        return True
            return False
        for i in left:
            augment(i, set())
    return {i: j for j, i in matched.items()}


def pair_records(a, b):
    """Pair two sorted record lists by a maximum matching. Returns (pairs, unmatched in a,
    unmatched in b), the unmatched lists in sorted order."""
    m = maximum_matching(a, b)
    used = set(m.values())
    return ([(a[i], b[j]) for i, j in sorted(m.items())], [r for i, r in enumerate(a) if i not in m],
            [r for j, r in enumerate(b) if j not in used])


def extractions_agree(a, b):
    """a and b are two checked extraction objects: same number of records, and a perfect matching."""
    ra, rb = records(a), records(b)
    if len(ra) != len(rb):
        return False
    _, left_a, left_b = pair_records(ra, rb)
    return not left_a and not left_b


def paper_status(extractions):
    """extractions: {extractor: object} for one paper. single, agreed or disputed."""
    if len(extractions) < 2:
        return "single"
    names = sorted(extractions)
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            if extractions_agree(extractions[x], extractions[y]):
                return "agreed"
    return "disputed"


def format_record(r):
    label, p, f, kind, definition, tc = r
    return "%r at %s GPa, %s T: %s %s Tc %s" % (label, p, f, kind, definition, "none" if tc is None else "%s K" % tc)


def compare(extractions):
    """The --compare report for {extractor: object}: one block per pair."""
    names = sorted(extractions)
    lines = []
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            _, left_x, left_y = pair_records(records(extractions[x]), records(extractions[y]))
            if not left_x and not left_y:
                lines.append("%s and %s: agree" % (x, y))
                continue
            lines.append("%s and %s: disagree" % (x, y))
            lines += ["  only %s: %s" % (x, format_record(r)) for r in left_x]
            lines += ["  only %s: %s" % (y, format_record(r)) for r in left_y]
    return lines


def load(path):
    with open(path, "rb") as f:
        raw = f.read(1 << 20)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicates)


# --- online lookups -------------------------------------------------------------------------

MAILTO_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def user_agent():
    """USER_AGENT, plus ' (mailto:ADDRESS)' when LEDGER_MAILTO is set, which puts the
    requests in Crossref's polite pool. The address comes only from the environment."""
    mail = os.environ.get("LEDGER_MAILTO", "").strip()
    if not mail:
        return USER_AGENT
    if not MAILTO_RE.match(mail):
        raise ValueError("LEDGER_MAILTO must be one e-mail address")
    return "%s (mailto:%s)" % (USER_AGENT, mail)


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(4 << 20)


def norm_title(t):
    t = re.sub(r"<[^>]*>", "", t)
    t = unicodedata.normalize("NFKD", t)
    t = re.sub(r"^\s*(retracted article|retraction note)\s*:\s*", "", t, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", t.lower())


def ascii_lower(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def author_key(given, family):
    """(first given name, family name), letters only. The first given name is
    one letter when the record gives only an initial ("H." or "J.-F.")."""
    parts = [re.sub(r"[^a-z]", "", p) for p in re.split(r"[\s.]+", ascii_lower(given))]
    first = next((p for p in parts if p), "")
    return (first, re.sub(r"[^a-z]", "", ascii_lower(family)))


def same_author(a, b):
    """Whether two author keys may be one person. Full first names must match
    (Hanyu Liu and Haozhe Liu are two people); an initial or a missing first
    name matches any first name it fits, so the check errs toward overlap."""
    (fa, la), (fb, lb) = a, b
    if la != lb:
        return False
    if not fa or not fb:
        return True
    if len(fa) == 1 or len(fb) == 1:
        return fa[0] == fb[0]
    return fa == fb


def author_name(key):
    first, family = key
    return "%s %s" % (first.upper() + "." if len(first) == 1 else first.capitalize(), family.capitalize())


def crossref(doi):
    d = json.loads(http_get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/")))
    m = d["message"]
    title = (m.get("title") or [""])[0]
    authors = [author_key(a.get("given"), a.get("family")) for a in m.get("author") or []
               if a.get("family")]
    return title, authors


def arxiv_batch(ids):
    out = {}
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for i in range(0, len(ids), 20):
        chunk = ids[i:i + 20]
        q = urllib.parse.urlencode({"id_list": ",".join(chunk), "max_results": str(len(chunk))})
        root = ET.fromstring(http_get("https://export.arxiv.org/api/query?" + q))
        for e in root.findall("a:entry", ns):
            eid = re.sub(r"v[0-9]+$", "", (e.findtext("a:id", "", ns) or "").rsplit("/abs/", 1)[-1])
            title = " ".join((e.findtext("a:title", "", ns) or "").split())
            names = [" ".join((a.findtext("a:name", "", ns) or "").split()) for a in e.findall("a:author", ns)]
            authors = [author_key(n.rsplit(" ", 1)[0] if " " in n else "", n.rsplit(" ", 1)[-1])
                       for n in names if n]
            if eid and title and title.lower() != "error":
                out[eid] = (title, authors)
        time.sleep(3)
    return out


def online_sources(path, obj):
    """(sources, role of the primary source) of a checked file, whichever directory it is in.
    The primary source is the paper the file is about: the claim paper of a claim, the
    prediction paper of a prediction. An extraction has one source, its paper, and no primary."""
    top = path.split("/")[0]
    if top == "claims":
        return obj["sources"], "claim"
    if top == "predictions":
        return obj["sources"], "prediction"
    return [{"role": "extraction", "ref": obj["ref"], "title": obj["title"], "independent": False}], None


def online_check(files, gap=1.0):
    """files: {path under ROOT: object} of files that passed offline. Every reference must
    resolve; a source marked independent must share no author with the primary source; the
    primary source must not be marked retracted by Crossref unless the file says so.
    Returns (errors, warnings)."""
    errs, warns, cache = [], [], {}
    items = {path: online_sources(path, o) for path, o in files.items()}
    arx = sorted({s["ref"][6:] for srcs, _ in items.values() for s in srcs if s["ref"].startswith("arxiv:")})
    try:
        for k, v in arxiv_batch(arx).items():
            cache["arxiv:" + k] = v
    except Exception as e:  # network or parse failure: every arXiv ref below then fails to resolve
        warns.append("arXiv lookup failed: %s" % type(e).__name__)
    for srcs, _ in items.values():
        for s in srcs:
            if s["ref"].startswith("doi:") and s["ref"] not in cache:
                try:
                    cache[s["ref"]] = crossref(s["ref"][4:])
                except Exception as e:
                    cache[s["ref"]] = e
                time.sleep(gap)
    for name, (srcs, primary) in sorted(items.items()):
        primary_authors = set()
        for s in srcs:
            got = cache.get(s["ref"])
            if not isinstance(got, tuple):
                errs.append("%s: %s does not resolve (%s)" % (name, s["ref"], type(got).__name__ if got else "not found"))
                continue
            title, authors = got
            ratio = difflib.SequenceMatcher(None, norm_title(s["title"]), norm_title(title)).ratio()
            if ratio < TITLE_MISMATCH:
                errs.append("%s: %s is registered as another paper, %r: the ref or the title is wrong"
                            % (name, s["ref"], title[:160]))
            elif ratio < TITLE_CLOSE:
                warns.append("%s: %s title differs from the registered one: %r" % (name, s["ref"], title[:160]))
            if s["role"] == primary:
                primary_authors = set(authors)
                if title.strip().lower().startswith("retracted article") and files[name]["status"] != "retracted":
                    errs.append("%s: Crossref marks %s retracted, but no source has role retraction" % (name, s["ref"]))
        for s in srcs:
            got = cache.get(s["ref"])
            if s["independent"] and isinstance(got, tuple):
                shared = sorted({b for b in got[1] for a in primary_authors if same_author(a, b)})
                if shared:
                    errs.append("%s: %s is marked independent but shares authors with the %s paper: %s"
                                % (name, s["ref"], primary, ", ".join(author_name(k) for k in shared)))
    return errs, warns


MEASUREMENT_NAMES = {"zero_resistance": "zero resistance",
                     "diamagnetism": "a diamagnetic transition (shielding, or field history not stated)",
                     "flux_expulsion": "flux expulsion (Meissner effect, field-cooled)",
                     "heat_capacity": "a heat-capacity jump"}


def wanted_claims(claims):
    """The open tasks the claim files show, as (claim id, task), for files that
    passed the offline check. Retracted claims are settled, and a not-reproduced
    claim already has its answer, so only unreplicated claims ask for
    replications; every unsettled claim asks for its unchecked measurements and
    for the definition of its Tc."""
    tasks = []
    # By id, which the site's copy of this rule also uses: file-name order differs
    # when one id is a prefix of another ("a-b.json" sorts before "a.json").
    for o in sorted(claims.values(), key=lambda o: o["id"]):
        if o["status"] == "retracted":
            continue
        if o["status"] == "unreplicated":
            n = sum(1 for s in o["sources"] if s["role"] == "replication" and s["independent"] is True)
            tasks.append((o["id"], "find a second independent replication, or a null result" if n
                          else "find an independent replication or a null result"))
        for k in MEASUREMENTS:
            if o["measurements"][k] is None:
                tasks.append((o["id"], "check whether the claim paper reports %s (measurements.%s is null)"
                              % (MEASUREMENT_NAMES[k], k)))
        if o["tc_definition"] is None:
            tasks.append((o["id"], "check how the claim paper defines its Tc (tc_definition is null)"))
    return tasks


def wanted_predictions(predictions):
    """The open tasks the prediction files show, as (prediction id, task), by id."""
    tasks = []
    for o in sorted(predictions.values(), key=lambda o: o["id"]):
        if o["status"] == "retracted":
            continue
        if o["status"] in ("untested", "not-made"):
            tasks.append((o["id"], "find a synthesis or a synthesis attempt, or an independent calculation"))
        for k in STABILITY_KEYS:
            if o["stability"][k] is None:
                tasks.append((o["id"], "check whether the prediction paper reports %s stability (stability.%s is null)"
                              % (k, k)))
        if o["mu_star"] is None and o["method"] in ("eliashberg", "allen-dynes", "mcmillan"):
            tasks.append((o["id"], "check which mu* the prediction paper uses (mu_star is null)"))
    return tasks


def wanted_extractions(claims, predictions, extractions, directories):
    """The open tasks for papers, as (extraction key, task), by key. extractions is
    {key: {extractor: object}} for the files that passed; directories is every key
    that has a directory under extractions/."""
    tasks = []
    for key in sorted(extractions):
        status = paper_status(extractions[key])
        if status == "single":
            tasks.append((key, "needs a second, independent extraction (do not open the existing one first)"))
        elif status == "disputed":
            tasks.append((key, "extractions disagree; a third extraction settles it"))
    cited = set()
    for o in claims.values():
        cited.update(ref_key(s["ref"]) for s in o["sources"] if s["role"] in ("claim", "replication", "null-result"))
    for o in predictions.values():
        cited.update(ref_key(s["ref"]) for s in o["sources"] if s["role"] == "synthesis")
    tasks += [(key, "needs a first extraction") for key in cited - set(directories)]
    return sorted(tasks, key=lambda t: t[0])


def wanted(claims, predictions, extractions, directories):
    """Every open task as its Markdown checklist line, in three groups (claims,
    predictions, extractions), each sorted by id or key."""
    groups = (("claims", wanted_claims(claims)), ("predictions", wanted_predictions(predictions)),
              ("extractions", wanted_extractions(claims, predictions, extractions, directories)))
    return ["- [ ] %s/%s: %s" % (g, i, t) for g, tasks in groups for i, t in tasks]


USAGE = ("usage: ledger_check.py [--online | --wanted] [ROOT]\n"
         "       ledger_check.py --online [ROOT] --only PATH...\n"
         "       ledger_check.py --compare extractions/<key> [ROOT]")


def list_json(root, sub, errs):
    """Sorted file names of the .json files in root/sub; other files are errors.
    A missing directory is empty."""
    d = os.path.join(root, sub)
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    out = []
    for n in names:
        if n.startswith(".") or not os.path.isfile(os.path.join(d, n)):
            continue
        if n.endswith(".json"):
            out.append(n)
        else:
            errs.append("%s/%s: only .json files belong in %s/" % (sub, n, sub))
    return out


def load_claims(root, errs):
    """{path: object} of the claim files that pass the offline check, and the file count."""
    good = {}
    names = list_json(root, "claims", errs)
    for n in names:
        path = "claims/" + n
        try:
            obj = load(os.path.join(root, path))
        except (ValueError, UnicodeDecodeError) as e:
            errs.append("%s: not valid JSON: %s" % (path, e))
            continue
        e = check_claim(path, obj)
        errs += e
        if not e:
            good[path] = obj
    return good, len(names)


def load_predictions(root, claim_ids, errs):
    """{path: object} of the prediction files that pass the offline check, and the file count."""
    good = {}
    names = list_json(root, "predictions", errs)
    for n in names:
        path = "predictions/" + n
        try:
            obj = load(os.path.join(root, path))
        except (ValueError, UnicodeDecodeError) as e:
            errs.append("%s: not valid JSON: %s" % (path, e))
            continue
        e = check_prediction(path, obj, claim_ids)
        errs += e
        if not e:
            good[path] = obj
    return good, len(names)


def load_extractions(root, errs, only_key=None):
    """({key: {extractor: object}}, file count) for the extraction files that pass the offline
    check. Every directory under extractions/ is one paper. A directory whose files all fail
    is left out of the result; the errors say why."""
    good, count = {}, 0
    d = os.path.join(root, "extractions")
    try:
        entries = sorted(os.listdir(d))
    except OSError:
        return good, count
    for key in entries:
        if key.startswith(".") or (only_key is not None and key != only_key):
            continue
        if not os.path.isdir(os.path.join(d, key)):
            errs.append("extractions/%s: only directories, one per paper, belong in extractions/" % key)
            continue
        names = list_json(root, "extractions/" + key, errs)
        count += len(names)
        for n in names:
            path = "extractions/%s/%s" % (key, n)
            try:
                obj = load(os.path.join(root, path))
            except (ValueError, UnicodeDecodeError) as e:
                errs.append("%s: not valid JSON: %s" % (path, e))
                continue
            e = check_extraction(path, obj)
            errs += e
            if not e:
                good.setdefault(key, {})[obj["extractor"]] = obj
    return good, count


def main(argv):
    online = want = False
    only, root, compare_dir = None, None, None
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--online":
            online = True
        elif a == "--wanted":
            want = True
        elif a == "--compare" and args and not args[0].startswith("-"):
            compare_dir = args.pop(0)
        elif a == "--only":
            only = []
            while args and not args[0].startswith("-"):
                only.append(args.pop(0))
        elif a.startswith("-") or root is not None:
            print(USAGE, file=sys.stderr)
            return 2
        else:
            root = a
    if (online and want) or (only is not None and (not online or not only)) or \
            (compare_dir is not None and (online or want)):
        print(USAGE, file=sys.stderr)
        return 2
    root = root if root is not None else "."
    try:
        entries = os.listdir(root)
    except OSError as e:
        print("cannot list %s: %s" % (root, e), file=sys.stderr)
        return 2
    if any(n.endswith(".json") and os.path.isfile(os.path.join(root, n)) for n in entries):
        print("%s holds .json files directly. The old usage 'ledger_check.py claims' is gone: "
              "give the ledger's root, as in 'ledger_check.py [--online | --wanted] [ROOT]' "
              "(default '.'), which holds claims/, predictions/ and extractions/." % root, file=sys.stderr)
        return 2
    if not os.path.isdir(os.path.join(root, "claims")):
        print("%s has no claims/ directory; is it the ledger's root?" % root, file=sys.stderr)
        return 2
    errs = []
    if compare_dir is not None:
        parts = os.path.normpath(compare_dir).split(os.sep)
        if len(parts) != 2 or parts[0] != "extractions" or not os.path.isdir(os.path.join(root, *parts)):
            print("--compare takes one extraction directory under ROOT, as in extractions/<key>", file=sys.stderr)
            return 2
        got, _ = load_extractions(root, errs, parts[1])
        for e in errs:
            print("error: " + e)
        for line in compare(got.get(parts[1], {})) or ["fewer than two valid extractions: nothing to compare"]:
            print(line)
        return 1 if errs else 0
    claims, n_claims = load_claims(root, errs)
    claim_ids = {n[:-5] for n in os.listdir(os.path.join(root, "claims")) if n.endswith(".json")}
    predictions, n_predictions = load_predictions(root, claim_ids, errs)
    extractions, n_extractions = load_extractions(root, errs)
    if want:
        for e in errs:
            print("error: " + e, file=sys.stderr)
        directories = [n for n in os.listdir(os.path.join(root, "extractions"))
                       if os.path.isdir(os.path.join(root, "extractions", n))] \
            if os.path.isdir(os.path.join(root, "extractions")) else []
        for line in wanted(claims, predictions, extractions, directories):
            print(line)
        return 1 if errs else 0
    warns = []
    if online:
        try:
            user_agent()
        except ValueError as e:
            print(e, file=sys.stderr)
            return 2
        every = {**claims, **predictions}
        for key, by_extractor in extractions.items():
            for ex, o in by_extractor.items():
                every["extractions/%s/%s.json" % (key, ex)] = o
        if only is not None:
            chosen = {os.path.normpath(p).replace(os.sep, "/") for p in only}
            warns += ["%s: not a checked file under claims/, predictions/ or extractions/, skipped" % p
                      for p in sorted(chosen - set(every))]
            every = {p: o for p, o in every.items() if p in chosen}
        if every:
            e, warns2 = online_check(every)
            errs += e
            warns += warns2
    for w in warns:
        print("warning: " + w)
    for e in errs:
        print("error: " + e)
    print("%d claim files, %d prediction files, %d extraction files, %d errors%s"
          % (n_claims, n_predictions, n_extractions, len(errs), " (online)" if online else ""))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
