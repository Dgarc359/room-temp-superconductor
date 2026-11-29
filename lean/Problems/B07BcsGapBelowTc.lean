/-
id: B07
title: The BCS gap equation has one positive solution below Tc and none above
tier: B
theorems: Rtsc.bcs_gap_existsUnique, Rtsc.bcs_no_gap_above_tc
-/
import Mathlib
import Rtsc.Defs.BCS

/-!
# B07. The BCS gap equation has one positive solution below Tc and none above

Below `Tc` the finite-temperature gap equation has exactly one solution `Δ(T) > 0`; at or above
`Tc` every `Δ > 0` makes `g · ∫` fall short of 1, so only the normal state `Δ = 0` remains. The
integrand `tanh(E / 2T) / E` decreases strictly in `E` and in `T`. The hypotheses on `Tc` are
satisfiable by B06.
-/

open Rtsc

theorem Rtsc.bcs_gap_existsUnique (ωD g Tc T : ℝ) (hω : 0 < ωD) (hg : 0 < g) (hTc : 0 < Tc)
    (hTc' : g * tcIntegral ωD Tc = 1) (hT : 0 < T) (hTlt : T < Tc) :
    ∃! Δ, 0 < Δ ∧ g * gapIntegral ωD Δ T = 1 := by
  sorry

theorem Rtsc.bcs_no_gap_above_tc (ωD g Tc T Δ : ℝ) (hω : 0 < ωD) (hg : 0 < g) (hTc : 0 < Tc)
    (hTc' : g * tcIntegral ωD Tc = 1) (hT : Tc ≤ T) (hΔ : 0 < Δ) :
    g * gapIntegral ωD Δ T < 1 := by
  sorry
