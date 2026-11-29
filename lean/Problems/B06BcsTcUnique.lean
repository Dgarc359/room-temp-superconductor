/-
id: B06
title: The BCS Tc equation has exactly one solution
tier: B
theorems: Rtsc.bcs_tc_existsUnique
-/
import Mathlib
import Rtsc.Defs.BCS

/-!
# B06. The BCS Tc equation has exactly one solution

For any coupling `g > 0` and cutoff `ω_D > 0`, exactly one temperature `T > 0` solves
`g ∫₀^{ω_D} tanh(ξ / 2T) / ξ dξ = 1`. The integral decreases strictly in `T`, grows like
`ln(ω_D / T)` as `T → 0`, and tends to 0 as `T → ∞`.
-/

open Rtsc

theorem Rtsc.bcs_tc_existsUnique (ωD g : ℝ) (hω : 0 < ωD) (hg : 0 < g) :
    ∃! T, 0 < T ∧ g * tcIntegral ωD T = 1 := by
  sorry
