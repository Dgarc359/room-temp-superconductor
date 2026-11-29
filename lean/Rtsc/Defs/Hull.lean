import Mathlib

/-!
# The convex hull of formation energies

The definition that the thermodynamic-stability problems are stated with. Phase `i` has
composition `x i` (the fraction of each of `d` elements) and formation energy per atom `E i`.
A phase is thermodynamically stable when no mixture of phases with the same overall composition
has lower energy, that is, when it lies on the lower convex hull.

This file is frozen once merged (`docs/specs/lean-problems.md`, section 4.3).
-/

namespace Rtsc

/-- The convex-hull energy at composition `c`: the least energy per atom of a mixture of the
phases whose average composition is `c`. -/
noncomputable def hullEnergy {ι : Type*} [Fintype ι] {d : ℕ} (x : ι → Fin d → ℝ) (E : ι → ℝ)
    (c : Fin d → ℝ) : ℝ :=
  sInf {e | ∃ w : ι → ℝ, (∀ i, 0 ≤ w i) ∧ ∑ i, w i = 1 ∧ ∑ i, w i • x i = c ∧
    ∑ i, w i * E i = e}

end Rtsc
