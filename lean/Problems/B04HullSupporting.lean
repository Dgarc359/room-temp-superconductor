/-
id: B04
title: A phase on the convex hull has a supporting hyperplane
tier: B
theorems: Rtsc.exists_supporting_of_hullEnergy_eq
-/
import Mathlib
import Rtsc.Defs.Hull

/-!
# B04. A phase on the convex hull has a supporting hyperplane

The converse of A09 (linear-programming duality): if phase `k` is on the hull, an affine function
`α + β · x` lies below every phase and touches phase `k`. With A09, a phase is on the hull exactly
when such a certificate exists, so a stability claim can always be checked by a certificate.
-/

open Rtsc

theorem Rtsc.exists_supporting_of_hullEnergy_eq {ι : Type*} [Fintype ι] {d : ℕ}
    (x : ι → Fin d → ℝ) (E : ι → ℝ) (k : ι) (hk : hullEnergy x E (x k) = E k) :
    ∃ (α : ℝ) (β : Fin d → ℝ), (∀ i, α + β ⬝ᵥ x i ≤ E i) ∧ α + β ⬝ᵥ x k = E k := by
  sorry
