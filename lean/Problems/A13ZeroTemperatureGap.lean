/-
id: A13
title: The zero-temperature BCS gap is ω_D / sinh(1/g)
tier: A
theorems: Rtsc.gapIntegralZero_eq, Rtsc.bcs_gap_zero_temperature
-/
import Mathlib
import Rtsc.Defs.BCS

/-!
# A13. The zero-temperature BCS gap is ω_D / sinh(1/g)

At `T = 0` the gap integral is `arsinh(ω_D / Δ)`, so the gap equation `g · ∫ = 1` has exactly
one positive solution, `Δ₀ = ω_D / sinh(1/g) ≈ 2 ω_D e^{-1/g}` for small `g`.
-/

open Rtsc

theorem Rtsc.gapIntegralZero_eq (ωD Δ : ℝ) (hΔ : 0 < Δ) :
    gapIntegralZero ωD Δ = Real.arsinh (ωD / Δ) := by
  sorry

theorem Rtsc.bcs_gap_zero_temperature (ωD g Δ : ℝ) (hω : 0 < ωD) (hg : 0 < g) (hΔ : 0 < Δ) :
    g * gapIntegralZero ωD Δ = 1 ↔ Δ = ωD / Real.sinh (1 / g) := by
  sorry
