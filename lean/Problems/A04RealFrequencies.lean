/-
id: A04
title: The closed-form phonon branches are real: the discriminant is nonnegative
tier: A
theorems: Rtsc.diatomicDisc_nonneg
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# A04. The closed-form phonon branches are real: the discriminant is nonnegative

For any real springs, including negative ones, the discriminant `T² - 16 K₁ K₂ sin²(q a / 2) /
(m₁ m₂)` is nonnegative, so the two branches `ω²` are real numbers. (A negative `ω²` is an
imaginary frequency, which is still a real `ω²`.)
-/

open Rtsc

theorem Rtsc.diatomicDisc_nonneg (m₁ m₂ K₁ K₂ a q : ℝ) (h₁ : 0 < m₁) (h₂ : 0 < m₂) :
    0 ≤ diatomicDisc m₁ m₂ K₁ K₂ a q := by
  sorry
