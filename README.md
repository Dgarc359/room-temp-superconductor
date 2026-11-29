# room-temp-superconductor

An open, checkable literature map of superconductivity claims at or near room
temperature: what was claimed, who tried to reproduce it, what held up, and
what was retracted.

Each claim is one JSON file under `claims/`. A program (`tools/ledger_check.py`)
checks every file on every pull request and derives each claim's status from
its cited sources. A file whose stated status disagrees with its sources does
not merge.

This repository does no lab work and confirms no material. A superconductor is
established in a lab, by several groups, on raw data. What this repository can
do is keep the record of claims and replications straight, with a link for
every number.

## Status rules

The checker derives the status from the `sources` list, in this order:

1. `retracted`: any source has role `retraction`.
2. `reproduced`: at least two sources have role `replication` and
   `independent: true`.
3. `not-reproduced`: at least one source has role `null-result`.
4. `unreplicated`: anything else.

A source is `independent` when none of its authors is an author of the claim
paper.

## Run the checker

Python 3.9 or later, standard library only:

```
python3 tools/ledger_check.py claims            # check every claim file
python3 tools/ledger_check.py --online claims   # also resolve every DOI and arXiv id
python3 -m unittest discover -s tests           # the checker's own tests
```

See `CONTRIBUTING.md` for the file format and how to add a claim.

## Where this is going

- `docs/approaches.md`: the ways a crowd of contributors and their agents
  could work on this problem, how each would be verified, and a proposed
  order. Open for discussion.
- `docs/lab-outreach.md`: an initial proposal for asking labs to run
  independent replications of claims the ledger marks unreplicated.

## Licenses

Code (`tools/`, `tests/`, `.github/`): Apache-2.0, in `LICENSE`.
Data (`claims/`): CC BY 4.0, in `LICENSE-DATA`.
