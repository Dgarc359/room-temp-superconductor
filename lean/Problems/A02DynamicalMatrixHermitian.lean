/-
id: A02
title: The diatomic dynamical matrix is Hermitian
tier: A
theorems: Rtsc.diatomicD_isHermitian
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# A02. The diatomic dynamical matrix is Hermitian

Force constants are symmetric, so `D(q)` is Hermitian at every `q` and its eigenvalues `ω²` are
real. This holds for any real parameters.
-/

open Rtsc Matrix

theorem Rtsc.diatomicD_isHermitian (m₁ m₂ K₁ K₂ a q : ℝ) :
    (diatomicD m₁ m₂ K₁ K₂ a q).IsHermitian := by
  sorry
