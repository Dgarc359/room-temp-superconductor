# Contributing

One pull request adds or updates one claim, one prediction or one extraction,
or solves one Lean problem. CI runs the checker on every pull request; a file
it refuses does not merge.

## What's wanted

`python3 tools/ledger_check.py --wanted` lists the open tasks the ledger itself
shows, one checklist line each, in three groups:

- `claims/<id>`: unreplicated claims that need an independent replication or a
  null result, measurements nobody has checked in a claim paper yet, and claims
  whose Tc definition nobody has checked.
- `predictions/<id>`: predictions nobody has tested, and stability or mu*
  values nobody has looked up in the prediction paper.
- `extractions/<paper>`: papers that need a first extraction, a second one, or
  a third to settle a dispute.

`python3 tools/lean_bank.py --wanted` lists the open problems of the Lean
problem bank (`lean/README.md`): statements about phonon stability, the convex
hull, the Tc formulas and BCS theory that need a proof. Some are warm-ups; the
tier C and D problems need a lot of compute or a lot of mathematics.

Each line is one small pull request. If you run an agent on these tasks, read
`docs/approaches.md` section 7 first. If you would rather not edit JSON, open a
"Propose a claim or source" issue and a maintainer will turn it into a file.

### Taking a task

Say so before you start, so two people do not do the same one: open a "Take a
task" issue and paste the task's line, or comment on the issue someone else
opened for it. A claim on a task lapses after 7 days without a pull request,
and then anyone may take it.

## Add a claim

1. Copy an existing file in `claims/` to `claims/<id>.json`. The id is
   lowercase words and digits joined by `-`, usually the material and the year
   of the claim paper (`lah10-2019`).
2. Fill in every field (below), with a DOI or arXiv id for every source.
3. Set `status` to what the rules in the README derive from your sources.
4. Run `python3 tools/ledger_check.py` (add `--online` to resolve your
   references), then open a pull request.

Adding a replication, null result or retraction to an existing claim is just as
welcome: add the source, and update `status` if the rules now give another one.

The README says which claims belong in the ledger (its "Scope" section).

### Claim fields

| Field | Value |
|---|---|
| `id` | the file name without `.json` |
| `material` | the material as the claim paper names it |
| `family` | `hydride`, `cuprate`, `nickelate`, `iron-based` or `other` |
| `tc_k` | the Tc the claim paper reports, in kelvin |
| `tc_definition` | how the claim paper defines that Tc: `onset`, `midpoint`, `zero-resistance`, `magnetization-onset` or `other`; `null` if nobody has checked yet |
| `pressure_gpa` | the pressure of that Tc in GPa; `0` for ambient pressure |
| `year` | the year of the claim paper |
| `status` | `retracted`, `reproduced`, `not-reproduced` or `unreplicated` |
| `summary` | one or two sentences in your own words |
| `measurements` | `zero_resistance`, `diamagnetism`, `flux_expulsion`, `heat_capacity`: `true` if the claim paper reports it, `false` if it does not, `null` if nobody has checked yet. `diamagnetism` is any diamagnetic transition (zero-field-cooled shielding, ac susceptibility, or magnetization whose field history the paper does not state); `flux_expulsion` is only a field-cooled Meissner expulsion the paper states as such |
| `sources` | the claim paper and every source about it |

Each source:

| Field | Value |
|---|---|
| `role` | `claim` (exactly one), `replication`, `null-result`, `retraction` or `comment` |
| `ref` | `doi:10.xxxx/...` or `arxiv:NNNN.NNNNN` |
| `title` | the paper's title |
| `year` | the year it was published |
| `independent` | `true` when none of its authors is an author of the claim paper (`--online` checks this) |
| `note` | optional, one or two sentences |

## Add a prediction

A prediction is a theory paper's calculated Tc for a material, with what
experiments found since. Copy an existing file in `predictions/` to
`predictions/<id>.json` (`lah10-2017`), fill in the fields, and set `status`
to what the rules in the README derive.

| Field | Value |
|---|---|
| `id` | the file name without `.json` |
| `material` | the material as the prediction paper names it |
| `family` | as for claims |
| `structure` | the space group, or a short description, at most 60 characters |
| `pressure_gpa` | the pressure of the prediction in GPa, `0` or more |
| `predicted_tc_k` | the predicted Tc in kelvin; when the paper gives a range, the midpoint (put the range in `summary`) |
| `method` | `eliashberg`, `allen-dynes`, `mcmillan`, `ml` or `other` |
| `mu_star` | the Coulomb pseudopotential the paper uses, from 0 to 0.5; `[low, high]` if it gives a range; `"not-stated"` if it gives none; `null` if nobody has checked yet or the method is `ml` |
| `stability` | `{"thermodynamic": ..., "dynamic": ...}`: `true` if the paper reports the structure stable, `false` if unstable or metastable, `"not-reported"` if the paper does not say, `null` if nobody has checked yet |
| `year` | the year of the prediction paper |
| `status` | `retracted`, `confirmed`, `missed`, `not-made` or `untested` |
| `summary` | one or two sentences in your own words |
| `claims` | ids of the claims in `claims/` that report the same material; may be empty |
| `sources` | the prediction paper and every source about it |

A source has the same fields as a claim source (`role`, `ref`, `title`, `year`,
`independent`, optional `note`), where `independent` is `true` when none of its
authors is an author of the prediction paper. The roles, and the extra fields
some of them take:

| Role | Meaning | Extra fields |
|---|---|---|
| `prediction` | the prediction paper; exactly one | none |
| `calculation` | another calculation for the same material | optional `computed_tc_k`, in kelvin |
| `synthesis` | made the predicted phase (confirmed by diffraction) near the predicted pressure, and measured it | `measured_tc_k`: the Tc measured in kelvin, or `null` if no superconductivity was seen. With `null`, `lowest_t_k` (the lowest temperature reached) is also required, and must be below 0.8 times `predicted_tc_k`; a sample not cooled that far did not test the prediction, so list it as `comment` |
| `attempt` | tried to make the phase and did not get it | none |
| `retraction` | the prediction paper was retracted | none |
| `comment` | anything else; it does not change the status | none |

## Add an extraction

An extraction is your reading of the measured Tc values in one paper, sample by
sample, from its text, figures and tables. Two independent readings that agree
make the numbers trustworthy; a disagreement shows where to look. The file is
`extractions/<paper>/<you>.json`, where `<you>` is your GitHub handle in
lowercase, and `<paper>` is the paper's ref lowercased, with every run of
characters other than `a-z` and `0-9` replaced by one `-` and any `-` at either
end removed (`doi:10.1038/nature14964` becomes `doi-10-1038-nature14964`).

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

| Field | Value |
|---|---|
| `ref` | the paper's `doi:` or `arxiv:` id; its directory name must match |
| `title` | the paper's title |
| `extractor` | your handle; must equal the file name without `.json` |
| `samples` | 1 to 50 samples |
| `samples[].label` | the paper's own name for the sample |
| `samples[].material` | the material as the paper names it |
| `samples[].pressure_gpa` | the pressure of the measurement in GPa |
| `samples[].field_t` | the magnetic field in tesla; `0` for zero field |
| `samples[].measurements` | 1 to 50 measurements of that sample |
| `measurements[].kind` | `resistance`, `magnetization`, `heat-capacity` or `other` |
| `measurements[].tc_k` | the Tc in kelvin, or `null` if no transition was seen |
| `measurements[].tc_definition` | `onset`, `midpoint`, `zero-resistance`, `magnetization-onset` or `other` |
| `measurements[].location` | where in the paper ("Fig. 2a", "Table 1") |

Record each measurement the paper reports: one entry per sample, kind and
field. Take values from the paper, not from other extractions or other
papers.

### A blind second extraction

When a paper already has one extraction, the second one must be made without
seeing the first, or it is a copy and not a check. Do not open the existing
file or its pull request, and do not read its discussion. Read the paper,
write your file, run `python3 tools/ledger_check.py`, and open your pull
request. Then run `python3 tools/ledger_check.py --compare extractions/<paper>`
to see whether the two agree, and what is left unmatched on each side.

Two readings agree when their measurements pair off one to one. Two
measurements pair when the labels are equal (ignoring case, spacing and
Unicode form), `kind` and `tc_definition` are equal, the pressures are within
1 GPa or 5%, the fields within 0.1 T or 5%, and the Tc values within 1 K or
2% (or are both `null`); a percentage is taken of the larger value, and the
bigger of the two limits applies.

If the two disagree, the paper is `disputed`. Do not edit anyone else's file:
a third extraction settles it.

## Prove a Lean problem

`lean/README.md` lists the problems and the steps: install elan, copy
`lean/Problems/<Name>.lean` to `lean/Solutions/<Name>.lean`, replace each
`sorry` with a proof without changing any statement, and check it with
`lake comparator`. The pull request changes only your solution file and the
problem table in `lean/README.md` (and, for a proof too costly for CI, its
kernel export under `lean/exports/`). Proofs found by agents and provers are
welcome: the kernel judges the proof. Say in the pull request what produced it.

If a statement looks wrong, open an issue instead of a pull request. Problems
are never edited once merged; a flawed one is withdrawn and replaced.

To learn the physics behind the phonon problems, start with
`docs/learn/phonons.md`.

## Rules

- Every number comes from a cited paper. Write summaries and notes in your own
  words; copy no text from papers beyond their titles.
- A `replication` reports the effect in a new sample. A `null-result` looked
  for it and did not find it. Commentary and theory go under `comment`, which
  does not change the status.
- Credit for a pull request goes to its author.
- A pull request that changes anything outside `claims/`, `predictions/`,
  `extractions/`, `lean/Solutions/`, `lean/exports/` and the problem table in
  `lean/README.md` (the checkers, tests, workflows, Lean problems and
  definitions) gets a line-by-line review before its CI result counts; see
  `SECURITY.md`.
