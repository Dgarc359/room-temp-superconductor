/-
id: A09
title: A supporting hyperplane puts a phase on the convex hull
tier: A
theorems: Rtsc.hullEnergy_le, Rtsc.hullEnergy_eq_of_supporting
-/
import Mathlib
import Rtsc.Defs.Hull

/-!
# A09. A supporting hyperplane puts a phase on the convex hull

The hull energy at a phase's composition is at most the phase's own energy. If an affine function
`α + β · x` lies below every phase and touches phase `k`, then phase `k` is on the hull: the
affine function is a checkable certificate of thermodynamic stability. Problem B04 is the
converse.
-/

open Rtsc

theorem Rtsc.hullEnergy_le {ι : Type*} [Fintype ι] {d : ℕ} (x : ι → Fin d → ℝ) (E : ι → ℝ)
    (k : ι) : hullEnergy x E (x k) ≤ E k := by
  sorry

theorem Rtsc.hullEnergy_eq_of_supporting {ι : Type*} [Fintype ι] {d : ℕ} (x : ι → Fin d → ℝ)
    (E : ι → ℝ) (k : ι) (α : ℝ) (β : Fin d → ℝ) (h : ∀ i, α + β ⬝ᵥ x i ≤ E i)
    (hk : α + β ⬝ᵥ x k = E k) : hullEnergy x E (x k) = E k := by
  sorry
