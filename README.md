# room-temp-superconductor

An open, checkable literature map of superconductivity claims at or near room
temperature: what was claimed, who tried to reproduce it, what held up, and
what was retracted.

Each claim is one JSON file under `claims/`. Two more kinds of file sit
beside the claims: a theory prediction is one file under `predictions/`, and
one person's or agent's reading of one paper is one file under
`extractions/<paper>/`. A program (`tools/ledger_check.py`) checks every file
on every pull request and derives each status from the cited sources. A file
whose stated status disagrees with its sources does not merge.

A second part, the Lean problem bank (`lean/`), holds the mathematics the
screening of candidate materials relies on, stated in Lean 4 and waiting for
proofs: phonon stability, the convex hull, the Tc formulas and BCS theory.
Proofs are costly to find and cheap to check, so anyone can spend their own
compute on a problem, and CI's Lean kernel decides.

This repository does no lab work and confirms no material. A superconductor is
established in a lab, by several groups, on raw data. What this repository can
do is keep the record of claims and replications straight, with a link for
every number.

## Scope

A claim belongs in the ledger when it reports Tc of 77 K or more at any
pressure, or when it set a Tc record at the time it was published (for its
family, or for ambient pressure). Every current file qualifies.

## Status rules

The checker derives the status of a claim from its `sources` list, in this
order:

1. `retracted`: any source has role `retraction`.
2. `reproduced`: at least two sources have role `replication` and
   `independent: true`.
3. `not-reproduced`: at least one source has role `null-result`.
4. `unreplicated`: anything else.

A source is `independent` when none of its authors is an author of the claim
paper.

A prediction gets its status the same way, from its sources, in this order:

1. `retracted`: any source has role `retraction`.
2. `confirmed`: a `synthesis` source measured a Tc within 20% of the predicted
   Tc (the difference is at most 0.2 times the predicted value).
3. `missed`: at least one `synthesis` source, and none is within 20%. A
   synthesis that saw no superconductivity counts, as long as it measured
   down to below 80% of the predicted Tc.
4. `not-made`: at least one `attempt` source (someone tried to make the
   predicted phase and did not get it), and no `synthesis`.
5. `untested`: anything else.

Extractions have no stored status. Two readings of one paper agree when their
measurements pair off one to one with the same sample label, kind and Tc
definition, and pressure, field and Tc within small tolerances (CONTRIBUTING.md
has the numbers). A paper with one extraction is `single`, with two or more of
which a pair agrees is `agreed`, and otherwise is `disputed`. A third
extraction settles a dispute.

## Run the checker

Python 3.9 or later, standard library only. `ROOT` is the directory that holds
`claims/`, `predictions/` and `extractions/`, and defaults to `.`:

```
python3 tools/ledger_check.py                   # check every file
python3 tools/ledger_check.py --online          # also resolve every DOI and arXiv id
python3 tools/ledger_check.py --online --only predictions/lah10-2017.json
                                                # resolve only the listed files
python3 tools/ledger_check.py --wanted          # the open tasks, one checklist line each
python3 tools/ledger_check.py --compare extractions/<paper>
                                                # how the extractions of one paper differ
python3 -m unittest discover -s tests           # the checker's own tests
```

Older instructions that say `ledger_check.py claims` no longer work: pass the
root, not the `claims/` directory.

Set `LEDGER_MAILTO` to your e-mail address to have `--online` send it with
each request, which Crossref asks of heavy users. Nothing in the repository
holds an address.

See `CONTRIBUTING.md` for the file formats and how to add a claim, a
prediction or an extraction.

## Where this is going

- `docs/approaches.md`: the ways a crowd of contributors and their agents
  could work on this problem, how each would be verified, and a proposed
  order. Open for discussion.
- `docs/lab-outreach.md`: an initial proposal for asking labs to run
  independent replications of claims the ledger marks unreplicated.
- `docs/specs/ledger-v2.md`: the file formats and rules for claims,
  predictions and extractions. The checker and the site both follow it.
- `lean/README.md`: the Lean problem bank and how to solve a problem;
  `docs/specs/lean-problems.md` is its spec.
- `docs/learn/phonons.md`: the physics and mathematics of phonon
  calculations, from linear algebra and calculus, with a runnable example.
- `docs/distributed-compute.md`: architectures for distributed screening of
  candidate materials.
- `docs/sponsorship.md`: a plan for sponsors and lab funding.

## Licenses

Code (`tools/`, `tests/`, `.github/`, `lean/`): Apache-2.0, in `LICENSE`.
Data (`claims/`, `predictions/`, `extractions/`): CC BY 4.0, in `LICENSE-DATA`.
