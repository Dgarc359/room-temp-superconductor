/-
id: A01
title: The acoustic sum rule gives a zero mode at q = 0
tier: A
theorems: Rtsc.diatomicD_acoustic_zero_mode
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# A01. The acoustic sum rule gives a zero mode at q = 0

At `q = 0` the whole chain can move rigidly at no cost in energy. After mass-weighting, that
rigid translation is the vector `(√m₁, √m₂)`, and `D(0)` maps it to zero: the acoustic branch
starts at `ω = 0`.
-/

open Rtsc Matrix

theorem Rtsc.diatomicD_acoustic_zero_mode (m₁ m₂ K₁ K₂ a : ℝ) (h₁ : 0 < m₁) (h₂ : 0 < m₂) :
    diatomicD m₁ m₂ K₁ K₂ a 0 *ᵥ ![(Real.sqrt m₁ : ℂ), (Real.sqrt m₂ : ℂ)] = 0 := by
  sorry
