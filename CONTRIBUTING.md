# Contributing

One pull request adds or updates one claim. CI runs the checker on every pull
request; a file it refuses does not merge.

## What's wanted

`python3 tools/ledger_check.py --wanted` lists the open tasks the ledger itself
shows: unreplicated claims that need an independent replication or a null
result, and measurements nobody has checked in a claim paper yet. Each line is
one small pull request. If you run an agent on these tasks, read
`docs/approaches.md` section 7 first. If you would rather not edit JSON, open a "Propose a
claim or source" issue and a maintainer will turn it into a file.

## Add a claim

1. Copy an existing file in `claims/` to `claims/<id>.json`. The id is
   lowercase words and digits joined by `-`, usually the material and the year
   of the claim paper (`lah10-2019`).
2. Fill in every field (below), with a DOI or arXiv id for every source.
3. Set `status` to what the rules in the README derive from your sources.
4. Run `python3 tools/ledger_check.py claims` (add `--online` to resolve your
   references), then open a pull request.

Adding a replication, null result or retraction to an existing claim is just as
welcome: add the source, and update `status` if the rules now give another one.

## Fields

| Field | Value |
|---|---|
| `id` | the file name without `.json` |
| `material` | the material as the claim paper names it |
| `family` | `hydride`, `cuprate` or `other` |
| `tc_k` | the Tc the claim paper reports, in kelvin |
| `pressure_gpa` | the pressure of that Tc in GPa; `0` for ambient pressure |
| `year` | the year of the claim paper |
| `status` | `retracted`, `reproduced`, `not-reproduced` or `unreplicated` |
| `summary` | one or two sentences in your own words |
| `measurements` | `zero_resistance`, `flux_expulsion`, `heat_capacity`: `true` if the claim paper reports it, `false` if it does not, `null` if nobody has checked yet |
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

## Rules

- Every number comes from a cited paper. Write summaries and notes in your own
  words; copy no text from papers beyond their titles.
- A `replication` reports the effect in a new sample. A `null-result` looked
  for it and did not find it. Commentary and theory go under `comment`, which
  does not change the status.
- Credit for a pull request goes to its author.
- A pull request that changes anything outside `claims/` (the checker, tests,
  workflows) gets a line-by-line review before its CI result counts; see
  `SECURITY.md`.
