/-
id: A05
title: The eigenvalues of D(q) are the closed-form acoustic and optical branches
tier: A
theorems: Rtsc.diatomicD_charpoly
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# A05. The eigenvalues of D(q) are the closed-form acoustic and optical branches

The characteristic polynomial of `D(q)` factors as `(X - ω²_ac(q)) (X - ω²_op(q))` with the
closed-form branches `(T ∓ √disc) / 2`. This is the formula that `docs/learn/diatomic_chain.py`
checks numerically at every `q`.
-/

open Rtsc Matrix Polynomial

theorem Rtsc.diatomicD_charpoly (m₁ m₂ K₁ K₂ a q : ℝ) (h₁ : 0 < m₁) (h₂ : 0 < m₂) :
    (diatomicD m₁ m₂ K₁ K₂ a q).charpoly =
      (X - C (diatomicAcoustic m₁ m₂ K₁ K₂ a q : ℂ)) *
        (X - C (diatomicOptical m₁ m₂ K₁ K₂ a q : ℂ)) := by
  sorry
