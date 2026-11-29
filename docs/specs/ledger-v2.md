# Spec: ledger v2 (claims, predictions, extractions)

2026-11-29. Implements options A, B and C of `docs/approaches.md`. The checker
(`tools/ledger_check.py`) and the site (`rtsc-frontend`) both follow this file.
If they disagree, this file decides, and the one that differs is a bug.

## 0. Layout and command line

```
claims/<id>.json                      a claim (option A)
predictions/<id>.json                 a theory prediction (option C)
extractions/<key>/<extractor>.json    one person's or agent's reading of one paper (option B)
```

`python3 tools/ledger_check.py [--online | --wanted] [ROOT]` checks all three
directories under ROOT (default `.`). A missing `predictions/` or
`extractions/` directory counts as empty. A ROOT that holds `.json` files
directly (the old `ledger_check.py claims` usage) is a usage error, exit 2,
naming the new form.

`--online --only PATH...` resolves only the references in the listed files
(paths relative to ROOT). The offline check still covers every file.

`--compare extractions/<key>` prints the per-record comparison of every pair
of extractions in that directory (section 3.3).

The script stays one file using only the standard library, Python 3.9+. CI
runs it with `python3 -I`, which leaves the script's directory off
`sys.path`, so it cannot import a sibling module.

## 1. Claims (changes from v1)

- `family` is one of `hydride`, `cuprate`, `nickelate`, `iron-based`,
  `other`. Migrate `la3ni2o7-2023` to `nickelate` and `lafeaso-2008` to
  `iron-based`.
- A new required key, `tc_definition`: one of `onset`, `midpoint`,
  `zero-resistance`, `magnetization-onset`, `other`, or `null` (not checked
  yet). Every existing file gets `null`; nobody guesses.
- `measurements` gains `diamagnetism`, between `zero_resistance` and
  `flux_expulsion`. It is any diamagnetic transition: zero-field-cooled
  shielding, ac susceptibility, or magnetization whose field history the
  paper does not state. `flux_expulsion` is now only a field-cooled Meissner
  expulsion that the paper states as such. A shielding signal and an
  expulsion are different evidence, and one field cannot hold both
  consistently. Its wanted task reads "check whether the claim paper reports
  a diamagnetic transition (shielding, or field history not stated)
  (measurements.diamagnetism is null)", and the flux task's name becomes
  "flux expulsion (Meissner effect, field-cooled)".
- The status rule is unchanged.

**Scope** (goes in the README): a claim belongs in the ledger when it reports
Tc >= 77 K at any pressure, or when it set a Tc record at the time it was
published (for its family, or for ambient pressure). Every current file
qualifies.

## 2. Predictions

### 2.1 File

```json
{
  "id": "lah10-2017",
  "material": "LaH10",
  "family": "hydride",
  "structure": "Fm-3m",
  "pressure_gpa": 210,
  "predicted_tc_k": 280,
  "method": "allen-dynes",
  "mu_star": 0.1,
  "stability": {"thermodynamic": true, "dynamic": true},
  "year": 2017,
  "status": "confirmed",
  "summary": "One or two sentences in the contributor's own words.",
  "claims": ["lah10-2019"],
  "sources": [
    {"role": "prediction", "ref": "doi:...", "title": "...", "year": 2017, "independent": false},
    {"role": "synthesis", "ref": "doi:...", "title": "...", "year": 2019, "independent": true,
     "measured_tc_k": 250, "note": "Measured near 170 GPa."}
  ]
}
```

(The example's values are only illustrative.)

| Key | Rule |
|---|---|
| `id` | the file name without `.json`, the same id pattern as for claims |
| `material` | text, 1-120 characters |
| `family` | as for claims |
| `structure` | space group or a short description, 1-60 characters |
| `pressure_gpa` | number >= 0, the pressure of the prediction |
| `predicted_tc_k` | number > 0. When the paper gives a range, the midpoint; the range goes in `summary` |
| `method` | `eliashberg`, `allen-dynes`, `mcmillan`, `ml`, `other` |
| `mu_star` | a number in [0, 0.5]; a range `[low, high]` with 0 <= low < high <= 0.5 when the paper gives one; `"not-stated"` when the paper gives none; `null` only when nobody has checked yet (and for `ml`) |
| `stability` | object with exactly the keys `thermodynamic` and `dynamic`: `true` means the paper reports it stable, `false` unstable or metastable, `"not-reported"` the paper does not say, `null` not checked yet |

`null` always means "not checked yet" and nothing else, because every `null`
becomes a `--wanted` task. A value the paper leaves open has its own word, so
that a field someone has checked never asks to be checked again.
| `year`, `summary` | as for claims |
| `status` | `retracted`, `confirmed`, `missed`, `not-made`, `untested` |
| `claims` | list of claim ids, possibly empty; each must exist as `claims/<id>.json` |
| `sources` | 1-50 sources |

Source keys: `role`, `ref`, `title`, `year`, `independent`, optional `note`,
as for claims, plus:

| Role | Meaning | Extra keys |
|---|---|---|
| `prediction` | the prediction paper; exactly one | none |
| `calculation` | another calculation of the same material | optional `computed_tc_k` (number > 0) |
| `synthesis` | made the predicted phase (confirmed by diffraction) near the predicted pressure, and measured it | `measured_tc_k`: number > 0, or `null` for no superconductivity seen; when `null`, `lowest_t_k` (number > 0) is required and must be below 0.8 x `predicted_tc_k`, or the source is an error (it did not test the prediction: list it as `comment`) |
| `attempt` | tried to make it and did not get the predicted phase | none |
| `retraction` | the prediction paper was retracted | none |
| `comment` | anything else; it does not affect the status | none |

`measured_tc_k`, `lowest_t_k` and `computed_tc_k` are allowed only on the
roles listed. `independent` means none of the source's authors wrote the
prediction paper, and `--online` checks it just as it does for claims, with
the `prediction` source in place of the `claim` source.

### 2.2 Status rule (in this order)

1. `retracted`: any source has role `retraction`.
2. `confirmed`: some `synthesis` source has a `measured_tc_k` with
   |measured - predicted| <= 0.2 x predicted.
3. `missed`: at least one `synthesis` source, and none confirms.
4. `not-made`: at least one `attempt` source, and no `synthesis`.
5. `untested`: anything else.

The tolerance is a named constant (`PREDICTION_TOLERANCE = 0.2`).

### 2.3 Wanted tasks

For each prediction that is not retracted:

- `untested` or `not-made`: "find a synthesis or a synthesis attempt, or an
  independent calculation"
- `stability.thermodynamic` null: "check whether the prediction paper reports
  thermodynamic stability (stability.thermodynamic is null)"; and the same
  task with "dynamic" for `stability.dynamic`. These are two separate tasks.
- `mu_star` null and `method` is one of `eliashberg`, `allen-dynes`,
  `mcmillan`: "check which mu* the prediction paper uses (mu_star is null)"

## 3. Extractions

### 3.1 File

`extractions/<key>/<extractor>.json`, where `<key>` is the paper's ref
lowercased with every run of characters outside `[a-z0-9]` replaced by one `-`
and leading or trailing `-` removed (`doi:10.1038/nature14964` becomes
`doi-10-1038-nature14964`), and `<extractor>` is the extractor's GitHub
handle, lowercased (the id pattern).

```json
{
  "ref": "doi:10.1038/nature14964",
  "title": "...",
  "extractor": "somehandle",
  "samples": [
    {"label": "sample 1", "material": "H3S", "pressure_gpa": 155, "field_t": 0,
     "measurements": [
       {"kind": "resistance", "tc_k": 203, "tc_definition": "onset", "location": "Fig. 1a"}
     ]}
  ]
}
```

| Key | Rule |
|---|---|
| `ref` | doi or arXiv form; its key must equal the directory name |
| `title` | the paper's title, 1-300 characters |
| `extractor` | must equal the file name without `.json` |
| `samples` | 1-50 objects |
| `samples[].label` | the paper's own name for the sample, 1-60 characters |
| `samples[].material` | 1-120 characters |
| `samples[].pressure_gpa` | number >= 0 |
| `samples[].field_t` | number >= 0 (0 for zero field) |
| `samples[].measurements` | 1-50 objects |
| `measurements[].kind` | `resistance`, `magnetization`, `heat-capacity`, `other` |
| `measurements[].tc_k` | number > 0, or `null` (no transition seen) |
| `measurements[].tc_definition` | as for claims, without `null` |
| `measurements[].location` | where in the paper, 1-60 characters ("Fig. 2a", "Table 1") |

Duplicate keys, NaN and extra keys are errors, as for claims. A file other
than `*.json` in an extraction directory is an error.

### 3.2 Records and agreement

Flatten each file into records, one per measurement: (label, pressure_gpa,
field_t, kind, tc_definition, tc_k). To compare two records, their labels are
normalized: NFKC, lowercased, runs of whitespace collapsed, ends trimmed.

Two records **match** when the labels are equal after normalization, `kind`
and `tc_definition` are equal, pressures are within max(1 GPa, 5%), fields
are within max(0.1 T, 5%), and either both `tc_k` are null or they are within
max(1 K, 2%). Percentages are taken of the larger of the two values.

Two extractions **agree** when they have the same number of records and there
is a one-to-one pairing of their records in which every pair matches (a
perfect matching).

- Compute the pairing as a maximum bipartite matching using augmenting paths.
  Only records with equal (normalized label, `kind`, `tc_definition`) can
  match, so run it within each such group.
- A greedy pass is not enough. Matching within a tolerance is not transitive,
  so greedy can miss a perfect matching that exists, and its answer then
  depends on which file comes first. The matching makes "agree" symmetric in
  the two files by construction.
- "Within" is inclusive (`<=`) for every tolerance in this spec.
- `--compare` lists the records a maximum matching leaves unmatched on each
  side. They are sorted by (normalized label, pressure_gpa, field_t, kind,
  tc_definition, tc_k with null first).

### 3.3 Status per paper (derived, never stored)

- `single`: one extraction.
- `agreed`: two or more, and at least one pair agrees.
- `disputed`: two or more, and no pair agrees. A third extraction settles it,
  as a quorum does; nobody edits another extractor's file.

`--compare` prints, for each pair, `agree` or the records that are left
unmatched on each side.

### 3.4 Wanted tasks

- every `single` paper: "needs a second, independent extraction (do not open
  the existing one first)"
- every `disputed` paper: "extractions disagree; a third extraction settles it"
- every `ref` of a `claim`, `replication` or `null-result` source of a claim,
  and of a `prediction`'s `synthesis` source, with no extraction directory:
  "needs a first extraction". This includes the sources of retracted claims,
  and `synthesis` sources whose `measured_tc_k` is null.

There is at most one task per paper (key). Within a prediction, tasks come in
the order of the list in 2.3, and within a claim, the tc_definition task comes
last.

## 4. `--wanted` output

One Markdown checklist line per task, in three groups, each sorted by id or key:

```
- [ ] claims/<id>: <task>
- [ ] predictions/<id>: <task>
- [ ] extractions/<key>: <task>
```

The claim tasks are those of v1, plus "check how the claim paper defines its
Tc (tc_definition is null)" for every claim that is not retracted. Task text is
part of the interface: the site reproduces it word for word.

## 5. Online check

- It resolves the references of predictions and extractions as well as claims.
  For an extraction, the ref must resolve and the title must match, just as
  for claims.
- Titles are compared as normalized strings (`difflib` ratio). Below 0.5 is an
  error: the ref points at another paper, which is what a made-up source with
  a real DOI looks like. From 0.5 to 0.85 is a warning (formatting, a
  subtitle).
- The `User-Agent` gains ` (mailto:ADDRESS)` when the environment variable
  `LEDGER_MAILTO` is set (Crossref's polite pool). It is never hard-coded.
- CI: on `pull_request`, `--online --only` runs on the files the PR changed
  (checkout with `fetch-depth: 0`, `git diff --name-only BASE...HEAD`, under
  `claims/`, `predictions/` and `extractions/`), and is skipped when the PR
  changed none of those files. On a push to `main`, a manual run, and a weekly
  schedule, it checks every file.
