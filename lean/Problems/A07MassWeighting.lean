/-
id: A07
title: Mass-weighting does not change whether force constants are stable
tier: A
theorems: Rtsc.massWeight_posSemidef_iff
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# A07. Mass-weighting does not change whether force constants are stable

With positive masses, `M^{-1/2} Φ M^{-1/2}` is positive semidefinite exactly when `Φ` is. So a
structure has an imaginary mode exactly when its force constants have a negative direction
(Sylvester's law of inertia), whatever the masses.
-/

open Rtsc Matrix

theorem Rtsc.massWeight_posSemidef_iff {ι : Type*} [Fintype ι] (m : ι → ℝ) (hm : ∀ i, 0 < m i)
    (Φ : Matrix ι ι ℝ) : (massWeight m Φ).PosSemidef ↔ Φ.PosSemidef := by
  sorry
