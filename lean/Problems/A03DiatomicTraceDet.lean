/-
id: A03
title: Trace and determinant of the diatomic dynamical matrix
tier: A
theorems: Rtsc.diatomicD_trace, Rtsc.diatomicD_det
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# A03. Trace and determinant of the diatomic dynamical matrix

The trace `T = (K₁ + K₂)(1/m₁ + 1/m₂)` is the sum of the two `ω²`, and the determinant
`4 K₁ K₂ sin²(q a / 2) / (m₁ m₂)` their product. The determinant vanishes at `q = 0`, which is
the acoustic zero mode.
-/

open Rtsc Matrix

theorem Rtsc.diatomicD_trace (m₁ m₂ K₁ K₂ a q : ℝ) :
    (diatomicD m₁ m₂ K₁ K₂ a q).trace = (diatomicTrace m₁ m₂ K₁ K₂ : ℂ) := by
  sorry

theorem Rtsc.diatomicD_det (m₁ m₂ K₁ K₂ a q : ℝ) (h₁ : 0 < m₁) (h₂ : 0 < m₂) :
    (diatomicD m₁ m₂ K₁ K₂ a q).det =
      ((4 * K₁ * K₂ * Real.sin (q * a / 2) ^ 2 / (m₁ * m₂) : ℝ) : ℂ) := by
  sorry
