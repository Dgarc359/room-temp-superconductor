/-
id: D01
title: Weak-coupling BCS: Tc ≈ 1.13 ω_D e^{-1/g} and 2Δ₀/Tc → 3.53
tier: D
theorems: Rtsc.bcs_weak_coupling_tc, Rtsc.bcs_weak_coupling_ratio
-/
import Mathlib
import Rtsc.Defs.BCS

/-!
# D01. Weak-coupling BCS: Tc ≈ 1.13 ω_D e^{-1/g} and 2Δ₀/Tc → 3.53

The two textbook results of BCS theory, with no formal proof anywhere. As `g → 0⁺`,
`Tc / (ω_D e^{-1/g}) → 2 e^γ / π ≈ 1.134`, and the zero-temperature gap `Δ₀ = ω_D / sinh(1/g)`
(A13) gives `2Δ₀ / Tc → 2π / e^γ ≈ 3.528`. The first rests on
`∫₀^∞ ln x sech² x dx = -ln(4 e^γ / π)`. `Tc g` is any solution of the Tc equation, which B06
shows exists and is unique, so the hypothesis is satisfiable.
-/

open Rtsc Filter Topology

theorem Rtsc.bcs_weak_coupling_tc (ωD : ℝ) (hω : 0 < ωD) (Tc : ℝ → ℝ)
    (hTc : ∀ g, 0 < g → 0 < Tc g ∧ g * tcIntegral ωD (Tc g) = 1) :
    Tendsto (fun g => Tc g / (ωD * Real.exp (-1 / g))) (𝓝[>] 0)
      (𝓝 (2 * Real.exp Real.eulerMascheroniConstant / Real.pi)) := by
  sorry

theorem Rtsc.bcs_weak_coupling_ratio (ωD : ℝ) (hω : 0 < ωD) (Tc : ℝ → ℝ)
    (hTc : ∀ g, 0 < g → 0 < Tc g ∧ g * tcIntegral ωD (Tc g) = 1) :
    Tendsto (fun g => 2 * (ωD / Real.sinh (1 / g)) / Tc g) (𝓝[>] 0)
      (𝓝 (2 * Real.pi / Real.exp Real.eulerMascheroniConstant)) := by
  sorry
