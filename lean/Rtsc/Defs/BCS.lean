import Mathlib

/-!
# BCS theory in weak coupling

The definitions that the BCS problems are stated with. The pairing interaction is attractive
with strength `g = N(0) V > 0` within `ω_D` of the Fermi level (energies measured from it, with
`k_B = 1`). The gap equation at temperature `T` is `g · gapIntegral ω_D Δ T = 1`, and `Tc` is
the temperature at which its solution `Δ` reaches 0: `g · tcIntegral ω_D Tc = 1`.

This file is frozen once merged (`docs/specs/lean-problems.md`, section 4.3).
-/

namespace Rtsc

/-- The zero-temperature gap integral `∫₀^{ω_D} dξ / √(ξ² + Δ²)`. -/
noncomputable def gapIntegralZero (ωD Δ : ℝ) : ℝ :=
  ∫ ξ in (0 : ℝ)..ωD, 1 / Real.sqrt (ξ ^ 2 + Δ ^ 2)

/-- The gap integral at temperature `T`, `∫₀^{ω_D} tanh(E / 2T) / E dξ` with
`E = √(ξ² + Δ²)`. -/
noncomputable def gapIntegral (ωD Δ T : ℝ) : ℝ :=
  ∫ ξ in (0 : ℝ)..ωD,
    Real.tanh (Real.sqrt (ξ ^ 2 + Δ ^ 2) / (2 * T)) / Real.sqrt (ξ ^ 2 + Δ ^ 2)

/-- The `Tc` integral `∫₀^{ω_D} tanh(ξ / 2T) / ξ dξ`, the gap integral at `Δ = 0`. -/
noncomputable def tcIntegral (ωD T : ℝ) : ℝ :=
  ∫ ξ in (0 : ℝ)..ωD, Real.tanh (ξ / (2 * T)) / ξ

end Rtsc
