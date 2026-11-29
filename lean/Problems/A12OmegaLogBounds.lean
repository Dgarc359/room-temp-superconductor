/-
id: A12
title: ω_log lies within the support of α²F
tier: A
theorems: Rtsc.omegaLog_mem_Icc
-/
import Mathlib
import Rtsc.Defs.Tc

/-!
# A12. ω_log lies within the support of α²F

`ω_log` is a geometric mean of the phonon frequencies, weighted by `α²F(ω) / ω`, so it lies
between the lowest and highest frequency where `α²F` is supported. Example satisfying the
hypotheses: `f = 1` on `[1, 2]`.
-/

open Rtsc

theorem Rtsc.omegaLog_mem_Icc (f : ℝ → ℝ) (a b : ℝ) (ha : 0 < a) (hab : a < b)
    (hf : ContinuousOn f (Set.Icc a b)) (hf0 : ∀ x ∈ Set.Icc a b, 0 ≤ f x)
    (hl : 0 < eliashbergLambda f a b) : omegaLog f a b ∈ Set.Icc a b := by
  sorry
