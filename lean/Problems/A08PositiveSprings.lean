/-
id: A08
title: Springs with nonnegative constants give a stable crystal
tier: A
theorems: Rtsc.springBloch_posSemidef
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# A08. Springs with nonnegative constants give a stable crystal

A crystal held together only by springs with `k ≥ 0` has no imaginary mode at any `q`. Problems
C02 and C03 are crystals with some negative springs, where stability depends on the numbers.
-/

open Rtsc Matrix
open scoped ComplexOrder

theorem Rtsc.springBloch_posSemidef {s : ℕ} (springs : List (Spring s))
    (h : ∀ sp ∈ springs, 0 ≤ sp.k) (q : ℝ) : (springBloch springs q).PosSemidef := by
  sorry
