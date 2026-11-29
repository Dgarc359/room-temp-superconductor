# Spec: the Lean problem bank

2026-11-29. Implements option H of `docs/approaches.md`. `tools/lean_bank.py`
and `.github/workflows/lean.yml` follow this file. If they disagree with it,
this file decides.

## 1. What it is for

The bank holds statements in Lean 4 whose proofs we want and do not have.
Finding a proof costs a person's time, or an agent's or prover's compute;
checking one costs a few minutes of CI. That asymmetry is what makes it
crowdsourceable: anyone may spend their own compute on a problem, and the
kernel decides whether they succeeded.

The problems are about the mathematics the ledger and the screening pilot rely
on:
- **phonon stability:** force constants, mass-weighting, Bloch's theorem;
- **thermodynamic stability:** the convex hull;
- **the Tc formulas:** Allen-Dynes and the moments of alpha^2F;
- **BCS theory:** the gap equation, Tc, and the 3.53 ratio.

A proof does not find a superconductor. It makes a step the pipeline depends
on checked rather than trusted. The tier C certificates (section 3) work
toward stating "this computed structure is dynamically stable" as a theorem
about its force constants.

## 2. Layout

```
lean/
  lean-toolchain             leanprover/lean4:v4.36.0
  lakefile.toml              requires mathlib at v4.36.0; libraries Rtsc, Problems, Solutions
  lake-manifest.json         mathlib rev fc4f59e577feb1a4956671bc04ac18aaaf8cd842 and its dependencies
  Rtsc/Defs/<Topic>.lean     shared definitions that problems are stated with
  Problems/<Name>.lean       one problem: a header and its statements, proved by `sorry`
  Solutions/<Name>.lean      a solution: the same statements, proved
  exports/<Name>.ndjson.gz   optional: a solution's kernel export (section 6)
  withdrawn.txt              withdrawn problems, one "<ID> <reason>" per line
  README.md                  the problem table, generated (section 5)
```

`<Name>` is the problem's id followed by CamelCase words, such as
`A01AcousticZeroMode`. The id is the tier letter and two digits (`A01`), and is
unique.

## 3. Tiers

| Tier | Meaning |
|---|---|
| A | Warm-up: a short proof from Mathlib. A good first task, and a test of a prover setup |
| B | A real formalization: days of human work, or a large prover budget |
| C | A certificate instance: a statement about explicit numbers whose proof needs heavy computation (a sum-of-squares certificate, exact rational arithmetic). Elaborating it may exceed CI's budget, which is what the export path (section 6) is for |
| D | Research scale: a known theorem of the physics with no formal proof anywhere, such as the weak-coupling BCS asymptotics |

## 4. Files

### 4.1 Problem file

It starts with this header, before the imports. One `key: value` per line, in
this order:

```lean
/-
id: A01
title: The acoustic sum rule gives a zero mode
tier: A
theorems: Rtsc.acoustic_zero_mode
-/
import Mathlib.LinearAlgebra.Matrix.ToLin
```

| Key | Rule |
|---|---|
| `id` | as in section 2; equals the start of the file name; its letter equals `tier` |
| `title` | 1-100 characters |
| `tier` | `A`, `B`, `C` or `D` |
| `theorems` | 1-10 fully qualified names, separated by `, ` |

- **Imports:** every import line names a `Mathlib` module or an `Rtsc.Defs`
  module, and nothing else.
- **Declarations:** every listed theorem is declared at the start of a line as
  `theorem <full name>`. The file declares no other `theorem` or `lemma`, and no
  definition (`def`, `abbrev`, `instance`, `structure`, `inductive`, `class`,
  `axiom`, `opaque`): every definition a statement uses is in `Rtsc/Defs`,
  frozen and shared by the problem and its solution.
- **Proofs:** the file contains `sorry`, since its proofs are the open part.
- **Frozen once merged:** a problem file never changes after it is merged. A
  flawed problem is withdrawn by appending its id to `withdrawn.txt`, and its
  replacement gets a new id. That way nobody's proof is ever invalidated by an
  edit to the statement.

### 4.2 Solution file

`Solutions/<Name>.lean` for an existing `Problems/<Name>.lean`.

- **Imports:** the same rule as for problems.
- **Content:** it declares each theorem the problem lists, with the same name
  and statement, and proves it. It may declare its own lemmas.
- **Banned words:** `sorry`, `admit`, `native_decide`, `axiom`,
  `implemented_by` and `extern` are errors. This textual check gives quick
  feedback. The real check is `lake comparator` (section 6), which also
  rejects any statement that does not match and any axiom outside
  `propext`, `Quot.sound` and `Classical.choice`.

### 4.3 Shared definitions

`Rtsc/Defs/<Topic>.lean` holds the definitions problems are stated with, such
as the dynamical matrix of the diatomic chain or the Allen-Dynes formula.
They are frozen like problem files, since a solution is checked against them.
They import only `Mathlib` and other `Rtsc.Defs` modules.

### 4.4 Status (derived, never stored)

1. `withdrawn`: the id is in `withdrawn.txt`.
2. `solved`: `Solutions/<Name>.lean` exists. On `main` that means CI accepted
   it.
3. `open`: anything else.

## 5. `tools/lean_bank.py`

One file, standard library only, Python 3.9+, run with `python3 -I` like the
ledger checker. ROOT (default `.`) is the repository root; the bank is
`ROOT/lean`.

| Command | Does |
|---|---|
| `lean_bank.py [ROOT]` | Validates every rule in section 4 that a text check can decide, and that `lean/README.md` holds the current table (below). Prints `path: message` per error and exits 1 if there is any |
| `--wanted [ROOT]` | One line per open problem, sorted by id: `- [ ] lean/<ID>: prove "<title>" (tier <T>)` |
| `--table [ROOT]` | The Markdown table: columns `Id`, `Tier`, `Status`, `Problem`, one row per problem sorted by id. `Problem` links the title to `Problems/<Name>.lean` |
| `--comparator-config ID [ROOT]` | Prints the JSON configuration of section 6 for one problem |
| `--frozen BASE [ROOT]` | Runs `git diff --name-status BASE...HEAD -- lean/` in ROOT. It is an error to modify, delete or rename a file under `lean/Problems/` or `lean/Rtsc/`, or `lean/lakefile.toml`, `lean/lake-manifest.json` or `lean/lean-toolchain`, and to change `lean/withdrawn.txt` other than by appending lines. Prints the errors and exits 1 if there is any |
| `--changed-solutions BASE [ROOT]` | Prints the `<Name>` of each solution that is added or modified between BASE and HEAD, one per line, sorted |

**README table:** `lean/README.md` contains the `--table` output exactly,
between a line `<!-- problems:start -->` and a line `<!-- problems:end -->`.
Validation fails when the two differ, so the table cannot drift from the
files. Regenerate it by pasting the output of `--table`.

Withdrawn ids must exist as problems. A `withdrawn.txt` line is
`<ID> <reason>`, and the reason is 1-200 characters.

## 6. Checking a solution

The configuration for problem `A01AcousticZeroMode`:

```json
{
  "challenge_module": "Problems.A01AcousticZeroMode",
  "solution_module": "Solutions.A01AcousticZeroMode",
  "theorem_names": ["Rtsc.acoustic_zero_mode"],
  "permitted_axioms": ["propext", "Quot.sound", "Classical.choice"]
}
```

Lean's built-in judge checks a solution, from the `lean/` directory:

```sh
lake comparator --config comparator.json
```

It builds and exports the challenge and the solution inside a `bwrap`
sandbox with no network. It accepts only when every listed theorem in the
solution has the same statement as in the problem, uses no other axiom, and
passes the kernel. It needs Linux and `bubblewrap`, and Lean v4.35.0 or later.

**Export path (tier C).**
- **When to use it:** a solution too costly to elaborate within CI's budget.
- **What to submit:** the solver builds it on their own machine and commits
  both the solution source and its kernel export as
  `exports/<Name>.ndjson.gz` (at most 50 MB).
- **What CI does:** it decompresses the export and runs
  `lake comparator --config comparator.json --solution-from-export <file>`.
  That replays the export through the kernel and builds nothing from the
  solution source.
- **Proof search costs more than the kernel check:** the elaboration and
  search that took the solver's compute are not repeated, so the check
  costs only the kernel replay.

## 7. CI and security

`.github/workflows/lean.yml` runs on pull requests that touch `lean/` or
`tools/lean_bank.py`, on pushes to `main`, and by hand. It runs only on
GitHub's runners:

1. **Text checks:** `python3 -I tools/lean_bank.py .`; on a pull request also
   `--frozen BASE`.
2. **Toolchain:** installs elan (its installer pinned to a commit), the
   toolchain named in `lean-toolchain`, and `bubblewrap`, then fetches the
   Mathlib cache with `lake exe cache get`.
3. **Build:** `lake build Rtsc Problems` must succeed; `sorry` warnings are
   expected there.
4. **Judge:** each solution from `--changed-solutions BASE` (every solution on
   `main`) goes through `lake comparator`, from its export when one exists.
   Any rejection fails the job.

Security rules:
- **Lean is code:** a Lean file can run arbitrary programs while it is
  elaborated (`#eval`, `run_cmd`, macros). So a contributor's Lean file is
  never compiled on a maintainer's machine or on the project's own compute
  boxes. It is compiled only on GitHub's runners, and the comparator adds its
  own sandbox there.
- **No secrets:** the job token can only read, and no secrets are used.
- **Configuration is frozen:** a pull request cannot change the lakefile, the
  manifest, the toolchain, problem files or shared definitions without a
  failing `--frozen` check. Changing them is maintainer work, reviewed line
  by line (`SECURITY.md`).
- **The project's boxes:** they compile maintainers' own files (new problem
  batches) before those files are proposed.
- **Exports are not yet accepted on the boxes:** a kernel export holds data,
  not code, so replaying it with `--challenge-from-export` and
  `--solution-from-export` builds nothing. Even so, the boxes accept exports
  only after a maintainer decides to, and not yet.

## 8. Writing a problem (maintainers)

A statement that is false, or true for a silly reason, wastes everyone's
compute. Before a problem is proposed:

1. **Truth:** the statement is a known result, or checked numerically. The
   numbers for tier C instances must have been checked exactly, for example
   by a rational root count. A plot is not enough. The checks live in
   `tools/lean_statement_checks.py`, which CI runs: a new problem adds its
   check there. Tier C checks read the instance from the problem file itself,
   so the checked numbers are the stated ones.
2. **Junk values:** Lean's division by zero gives 0, and so do `Real.log` of a
   number <= 0 and `Real.sqrt` of a negative number. The hypotheses must rule
   these out wherever they would make the statement say something else.
3. **No vacuity:** the hypotheses must not contradict each other. Check this by
   instantiating them with one concrete example, in a comment or a test.
4. **It compiles:** `lake build` of the problem file passes with only `sorry`
   warnings.
5. **Independent review:** someone other than its author reads the statement
   against the mathematics.
