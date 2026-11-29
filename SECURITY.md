# Security

## What CI can reach

CI holds no secrets. The workflow token can only read this repository, and
checkout keeps no credentials.

- **Ledger:** nothing is installed. The runner's own `python3` runs the
  standard-library checker over the claim files, which it reads as data. The
  online check sends only DOIs and arXiv ids to Crossref and arXiv.
- **Lean bank** (`.github/workflows/lean.yml`): it installs elan from a pinned
  release whose checksum it verifies, the Lean toolchain that
  `lean/lean-toolchain` names, and `bubblewrap`, and downloads Mathlib's
  prebuilt cache. A solution is built and judged by `lake comparator` inside a
  `bwrap` sandbox, with no network once dependencies are resolved.

## Reviewing pull requests

A pull request's own version of the workflow and the checker is what runs on
that pull request. So:

- A pull request that changes anything outside `claims/`, `predictions/`,
  `extractions/`, `lean/Solutions/`, `lean/exports/` and the problem table in
  `lean/README.md` (the checkers, their tests, the workflows, the docs, the
  Lean problems and definitions) is read line by line before its CI result
  counts. A passing check from a pull request that edits a checker or a
  workflow proves nothing.
- **Lean is code.** Elaborating a Lean file can run arbitrary programs, through
  commands and macros that execute while the file is compiled. A contributor's
  Lean file is compiled only on GitHub's runners, inside the comparator's
  sandbox: never on a maintainer's machine or the project's own compute.
- Workflows from first-time and outside contributors wait for the owner's
  approval before they run.
- Never run a contributor's code from a pull request on your own machine.

## Reporting a problem

Report security problems privately through this repository's "Report a
vulnerability" button (Security tab), not in an issue.
