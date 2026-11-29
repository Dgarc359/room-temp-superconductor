/-
id: B01
title: The diatomic chain is stable exactly when both springs are nonnegative
tier: B
theorems: Rtsc.diatomic_stable_iff
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# B01. The diatomic chain is stable exactly when both springs are nonnegative

With positive masses and `a ≠ 0`, `D(q)` is positive semidefinite at every `q` exactly when
`K₁ ≥ 0` and `K₂ ≥ 0`. A negative spring gives an imaginary mode. With exactly one negative
spring it is worst at the zone boundary `q = π / a`, as in the third experiment of
`docs/learn/diatomic_chain.py`; with both negative it is worst at `q = 0`.
-/

open Rtsc Matrix
open scoped ComplexOrder

theorem Rtsc.diatomic_stable_iff (m₁ m₂ K₁ K₂ a : ℝ) (h₁ : 0 < m₁) (h₂ : 0 < m₂) (ha : a ≠ 0) :
    (∀ q, (diatomicD m₁ m₂ K₁ K₂ a q).PosSemidef) ↔ 0 ≤ K₁ ∧ 0 ≤ K₂ := by
  sorry
