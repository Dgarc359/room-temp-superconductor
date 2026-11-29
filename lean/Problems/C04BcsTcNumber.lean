/-
id: C04
title: With coupling g = 1/4, the BCS Tc is 0.02077 ω_D to four significant figures
tier: C
theorems: Rtsc.bcs_tc_quarter_coupling
-/
import Mathlib
import Rtsc.Defs.BCS

/-!
# C04. With coupling g = 1/4, the BCS Tc is 0.02077 ω_D to four significant figures

For `g = 1/4` and `ω_D = 1`, the solution of the Tc equation (unique by B06) is
`T ≈ 0.0207675`, which rounds to `0.02077`. Margins: `2.5 · 10⁻⁶` below and `7.5 · 10⁻⁶` above.
Checked two ways in `tools/lean_statement_checks.py`. First, certified rational bounds:
integrating by parts and using `∫₀^∞ ln x sech² x dx = ln(π/4) - γ`, the integral is
`ln X + ln(4/π) + γ` up to `10⁻¹²` at `X = 1/(2T)`, so `T = (2 e^γ / π) e^{-4}` to that
accuracy. Second, Simpson quadrature with bisection, which agrees to `10⁻¹⁵`. A proof needs
certified bounds on the integral at the two ends (by interval arithmetic on many subintervals, or
through that identity) and the strict monotonicity of `tcIntegral` in `T` behind B06.
-/

open Rtsc

theorem Rtsc.bcs_tc_quarter_coupling (T : ℝ) (hT : 0 < T) (h : 1 / 4 * tcIntegral 1 T = 1) :
    0.020765 < T ∧ T < 0.020775 := by
  sorry
