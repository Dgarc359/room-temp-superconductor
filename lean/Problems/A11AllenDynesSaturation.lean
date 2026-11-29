/-
id: A11
title: The Allen-Dynes Tc stays below (ω_log / 1.2) exp(-1.04 / (1 - 0.62 μ*))
tier: A
theorems: Rtsc.allenDynesTc_lt
-/
import Mathlib
import Rtsc.Defs.Tc

/-!
# A11. The Allen-Dynes Tc stays below (ω_log / 1.2) exp(-1.04 / (1 - 0.62 μ*))

However strong the coupling, McMillan's formula saturates: with `μ* = 0` it stays below
`ω_log e^{-1.04} / 1.2 ≈ 0.295 ω_log`. A larger `Tc` needs a larger `ω_log`, which is why light
atoms (hydrogen) matter.
-/

open Rtsc

theorem Rtsc.allenDynesTc_lt (ω lam mu : ℝ) (hω : 0 < ω) (hmu : 0 ≤ mu) (hmu' : mu ≤ 1 / 2)
    (hlam : mu / (1 - 0.62 * mu) < lam) :
    allenDynesTc ω lam mu < ω / 1.2 * Real.exp (-(1.04 / (1 - 0.62 * mu))) := by
  sorry
