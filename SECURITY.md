# Security

## What CI can reach

CI holds no secrets. The workflow token can only read this repository, checkout
keeps no credentials, and nothing is installed: the runner's own `python3` runs
the standard-library checker over the claim files, which it reads as data. The
online check sends only DOIs and arXiv ids to Crossref and arXiv.

## Reviewing pull requests

A pull request's own version of the workflow and the checker is what runs on
that pull request. So:

- A pull request that changes anything outside `claims/`, `predictions/` and
  `extractions/` (the checker, its tests, the workflow, the docs) is read line
  by line before its CI result counts. A passing check from a pull request that edits the checker proves
  nothing.
- Workflows from first-time and outside contributors wait for the owner's
  approval before they run.
- Never run a contributor's code from a pull request on your own machine.

## Reporting a problem

Report security problems privately through this repository's "Report a
vulnerability" button (Security tab), not in an issue.
