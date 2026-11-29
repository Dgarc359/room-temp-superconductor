/-
id: C04
title: With coupling g = 1/4, the BCS Tc is 0.02077 ω_D to four digits
tier: C
theorems: Rtsc.bcs_tc_quarter_coupling
-/
import Mathlib
import Rtsc.Defs.BCS

/-!
# C04. With coupling g = 1/4, the BCS Tc is 0.02077 ω_D to four digits

For `g = 1/4` and `ω_D = 1`, the solution of the Tc equation (unique by B06) is
`T = 0.0207675…`. Two independent checks: Gauss-Legendre quadrature of the integral, and the
asymptotic formula `(2 e^γ / π) e^{−1/g}`, whose error at this coupling is below `10⁻¹⁴`.
Margins: `7.5 · 10⁻⁶` and `1.25 · 10⁻⁵`. A proof needs certified bounds on the integral, for
example by interval arithmetic on many subintervals.
-/

open Rtsc

theorem Rtsc.bcs_tc_quarter_coupling (T : ℝ) (hT : 0 < T) (h : 1 / 4 * tcIntegral 1 T = 1) :
    0.02076 < T ∧ T < 0.02078 := by
  sorry
