import Mathlib

/-!
# Tc formulas

The definitions that the Allen-Dynes and `α²F` problems are stated with.

* `Rtsc.allenDynesExponent`, `Rtsc.allenDynesTc`: McMillan's formula with Allen and Dynes'
  prefactor `ω_log / 1.2`, without their strong-coupling factors `f₁ f₂`.
* `Rtsc.eliashbergLambda`, `Rtsc.omegaLog`, `Rtsc.omegaTwo`: the moments of an Eliashberg
  function `α²F(ω) = f ω` supported in `[a, b]`.

Frequencies and temperatures share one unit (kelvin, with `k_B = 1`).

This file is frozen once merged (`docs/specs/lean-problems.md`, section 4.3).
-/

namespace Rtsc

/-- The exponent `1.04 (1 + λ) / (λ − μ* (1 + 0.62 λ))` of McMillan's formula. -/
noncomputable def allenDynesExponent (lam mu : ℝ) : ℝ :=
  1.04 * (1 + lam) / (lam - mu * (1 + 0.62 * lam))

/-- `Tc = (ω_log / 1.2) exp(−1.04 (1 + λ) / (λ − μ* (1 + 0.62 λ)))`. It is meaningful when the
denominator `λ − μ* (1 + 0.62 λ)` is positive. -/
noncomputable def allenDynesTc (ω lam mu : ℝ) : ℝ :=
  ω / 1.2 * Real.exp (-allenDynesExponent lam mu)

/-- The electron-phonon coupling `λ = 2 ∫ α²F(ω) / ω dω`, for `α²F = f` supported in `[a, b]`. -/
noncomputable def eliashbergLambda (f : ℝ → ℝ) (a b : ℝ) : ℝ :=
  2 * ∫ x in a..b, f x / x

/-- The logarithmic average frequency `ω_log = exp((2 / λ) ∫ ln ω · α²F(ω) / ω dω)`. -/
noncomputable def omegaLog (f : ℝ → ℝ) (a b : ℝ) : ℝ :=
  Real.exp (2 / eliashbergLambda f a b * ∫ x in a..b, Real.log x * f x / x)

/-- The second-moment frequency `ω̄₂ = √((2 / λ) ∫ ω α²F(ω) dω)`. -/
noncomputable def omegaTwo (f : ℝ → ℝ) (a b : ℝ) : ℝ :=
  Real.sqrt (2 / eliashbergLambda f a b * ∫ x in a..b, x * f x)

end Rtsc
