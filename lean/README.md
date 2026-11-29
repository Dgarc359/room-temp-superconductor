# Lean problem bank

Statements in Lean 4 whose proofs we want and do not have. They cover the mathematics that the
ledger and the screening pilot rely on: phonon stability, the convex hull, the Tc formulas and
BCS theory. Finding a proof costs your time or your compute. Checking one costs a few minutes of
CI, and the Lean kernel decides. The rules are in
[`docs/specs/lean-problems.md`](../docs/specs/lean-problems.md).

A proof does not find a superconductor. It turns a step that the pipeline trusts into a step that
has been checked. The tier C problems are prototypes of the certificate that will one day state
"this computed structure has no imaginary mode" as a theorem about its force constants.

## Tiers

| Tier | Meaning |
|---|---|
| A | Warm-up: a short proof from Mathlib. A good first task, and a test of a prover setup |
| B | A real formalization: days of human work, or a large prover budget |
| C | A certificate instance: explicit numbers whose proof needs heavy computation |
| D | Research scale: a known theorem of the physics with no formal proof anywhere |

## Problems

<!-- problems:start -->
| Id | Tier | Status | Problem |
|---|---|---|---|
| A01 | A | open | [The acoustic sum rule gives a zero mode at q = 0](Problems/A01AcousticZeroMode.lean) |
| A02 | A | open | [The diatomic dynamical matrix is Hermitian](Problems/A02DynamicalMatrixHermitian.lean) |
| A03 | A | open | [Trace and determinant of the diatomic dynamical matrix](Problems/A03DiatomicTraceDet.lean) |
| A04 | A | open | [The closed-form phonon branches are real: the discriminant is nonnegative](Problems/A04RealFrequencies.lean) |
| A05 | A | open | [The eigenvalues of D(q) are the closed-form acoustic and optical branches](Problems/A05DiatomicCharpoly.lean) |
| A06 | A | open | [Fourier modes diagonalize a circulant matrix (Bloch's theorem, one site)](Problems/A06CirculantFourier.lean) |
| A07 | A | open | [Mass-weighting does not change whether force constants are stable](Problems/A07MassWeighting.lean) |
| A08 | A | open | [Springs with nonnegative constants give a stable crystal](Problems/A08PositiveSprings.lean) |
| A09 | A | open | [A supporting hyperplane puts a phase on the convex hull](Problems/A09HullCertificate.lean) |
| A10 | A | open | [The Allen-Dynes Tc rises with λ and falls with μ*](Problems/A10AllenDynesMonotone.lean) |
| A11 | A | open | [The Allen-Dynes Tc stays below (ω_log / 1.2) exp(-1.04 / (1 - 0.62 μ*))](Problems/A11AllenDynesSaturation.lean) |
| A12 | A | open | [ω_log lies within the support of α²F](Problems/A12OmegaLogBounds.lean) |
| A13 | A | open | [The zero-temperature BCS gap is ω_D / sinh(1/g)](Problems/A13ZeroTemperatureGap.lean) |
| B01 | B | open | [The diatomic chain is stable exactly when both springs are nonnegative](Problems/B01DiatomicStability.lean) |
| B02 | B | open | [Bloch's theorem for the diatomic chain: the supercell spectrum is the D(q) bands](Problems/B02DiatomicBloch.lean) |
| B03 | B | open | [The convex-hull energy is a convex function of composition](Problems/B03HullConvex.lean) |
| B04 | B | open | [A phase on the convex hull has a supporting hyperplane](Problems/B04HullSupporting.lean) |
| B05 | B | open | [ω_log is at most the second-moment frequency ω̄₂](Problems/B05OmegaLogJensen.lean) |
| B06 | B | open | [The BCS Tc equation has exactly one solution](Problems/B06BcsTcUnique.lean) |
| B07 | B | open | [The BCS gap equation has one positive solution below Tc and none above](Problems/B07BcsGapBelowTc.lean) |
| C01 | C | open | [The weak-coupling BCS ratio 2π/e^γ lies between 3.527 and 3.529](Problems/C01BcsRatioDigits.lean) |
| C02 | C | open | [A monatomic chain with competing springs out to sixth neighbours is stable](Problems/C02CompetingSprings.lean) |
| C03 | C | open | [A two-site chain with three negative springs is stable](Problems/C03DiatomicCompetingSprings.lean) |
| C04 | C | open | [With coupling g = 1/4, the BCS Tc is 0.02077 ω_D to four significant figures](Problems/C04BcsTcNumber.lean) |
| D01 | D | open | [Weak-coupling BCS: Tc ≈ 1.13 ω_D e^{-1/g} and 2Δ₀/Tc → 3.53](Problems/D01WeakCouplingBcs.lean) |
<!-- problems:end -->

The table is generated: after adding a solution, run `python3 tools/lean_bank.py --table` from
the repository root and paste its output between the markers.

## Solving a problem

1. Install [elan](https://github.com/leanprover/elan). Then, in this directory, run
   `lake exe cache get` to download Mathlib's build, and `lake build Rtsc Problems`. The
   toolchain is pinned in `lean-toolchain` (Lean v4.36.0) and Mathlib in `lake-manifest.json`.
2. Copy `Problems/<Name>.lean` to `Solutions/<Name>.lean` and replace every `sorry` with a proof.
   Keep each listed theorem's name and statement exactly as they are. You may add lemmas of your
   own. Import only `Mathlib` and `Rtsc.Defs` modules.
3. `lake build Solutions.<Name>` must pass with no `sorry` warning. `sorry`, `admit`,
   `native_decide`, `axiom`, `implemented_by` and `extern` are not allowed anywhere in the file,
   not even in a comment.
4. On Linux with `bubblewrap` installed, run the judge that CI runs, from this directory:

   ```sh
   python3 ../tools/lean_bank.py --comparator-config <ID> .. > /tmp/<Name>.json
   lake comparator --config /tmp/<Name>.json
   ```

   Exit code 0 means accepted.
5. Regenerate the table above, then open a pull request that changes only
   `Solutions/<Name>.lean` and this README. CI checks the text rules, builds the problems and
   runs `lake comparator` on your solution.

Problem files, `Rtsc/`, the lakefile, the manifest and the toolchain are frozen: a pull request
that changes them fails CI. If you think a statement is wrong (false, or true for a silly
reason), open an issue. A flawed problem is withdrawn in `withdrawn.txt` and replaced under a new
id, so a proof is never invalidated by an edit.

### Proofs too costly for CI (tier C)

A proof that takes longer to elaborate than CI allows can be submitted with its kernel export,
`exports/<Name>.ndjson.gz` (at most 50 MB), made by the toolchain's `leanexport`. CI then replays
the export through the kernel instead of building the solution (section 6 of the spec). This path
has not been used end to end yet. If you need it, open an issue first, and we will check it with
you.

## Using an AI prover

Provers and agents are welcome; the kernel judges the proof, not its author. Say in the pull
request what produced the proof. Compute spent on a problem is yours; nothing here pays for it.
