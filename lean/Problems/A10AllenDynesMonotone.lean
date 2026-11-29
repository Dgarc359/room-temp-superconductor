/-
id: A10
title: The Allen-Dynes Tc rises with λ and falls with μ*
tier: A
theorems: Rtsc.allenDynesTc_strictMonoOn_lambda, Rtsc.allenDynesTc_strictAntiOn_mu
-/
import Mathlib
import Rtsc.Defs.Tc

/-!
# A10. The Allen-Dynes Tc rises with λ and falls with μ*

Where the denominator `λ − μ* (1 + 0.62 λ)` is positive, `Tc` is strictly increasing in `λ` and
strictly decreasing in `μ*`. The derivatives of the exponent are `−1.04 (1 + 0.38 μ*) / d²` and
`1.04 (1 + λ)(1 + 0.62 λ) / d²`, `d` the denominator (checked numerically).
-/

open Rtsc

theorem Rtsc.allenDynesTc_strictMonoOn_lambda (ω mu : ℝ) (hω : 0 < ω) (hmu : 0 ≤ mu)
    (hmu' : mu ≤ 1 / 2) :
    StrictMonoOn (fun lam => allenDynesTc ω lam mu) (Set.Ioi (mu / (1 - 0.62 * mu))) := by
  sorry

theorem Rtsc.allenDynesTc_strictAntiOn_mu (ω lam : ℝ) (hω : 0 < ω) (hlam : 0 < lam) :
    StrictAntiOn (fun mu => allenDynesTc ω lam mu) (Set.Ico 0 (lam / (1 + 0.62 * lam))) := by
  sorry
