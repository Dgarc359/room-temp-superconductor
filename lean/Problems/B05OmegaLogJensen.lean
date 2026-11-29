/-
id: B05
title: ω_log is at most the second-moment frequency ω̄₂
tier: B
theorems: Rtsc.omegaLog_le_omegaTwo
-/
import Mathlib
import Rtsc.Defs.Tc

/-!
# B05. ω_log is at most the second-moment frequency ω̄₂

By Jensen's inequality for the probability weight `(2 / λ) α²F(ω) / ω`, the geometric mean
`ω_log` is at most the root mean square `ω̄₂`. Allen and Dynes' strong-coupling factor `f₂`
depends on the ratio `ω̄₂ / ω_log ≥ 1`. Example satisfying the hypotheses: `f = 1` on `[1, 2]`.
-/

open Rtsc

theorem Rtsc.omegaLog_le_omegaTwo (f : ℝ → ℝ) (a b : ℝ) (ha : 0 < a) (hab : a < b)
    (hf : ContinuousOn f (Set.Icc a b)) (hf0 : ∀ x ∈ Set.Icc a b, 0 ≤ f x)
    (hl : 0 < eliashbergLambda f a b) : omegaLog f a b ≤ omegaTwo f a b := by
  sorry
