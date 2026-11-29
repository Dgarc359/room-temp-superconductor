/-
id: C01
title: The weak-coupling BCS ratio 2π/e^γ lies between 3.527 and 3.529
tier: C
theorems: Rtsc.bcs_ratio_bounds
-/
import Mathlib

/-!
# C01. The weak-coupling BCS ratio 2π/e^γ lies between 3.527 and 3.529

`2Δ₀ / Tc → 2π / e^γ = 3.52775…` in weak coupling (D01). Pinning it to three digits needs the
Euler-Mascheroni constant `γ = 0.57721…` to about `2 · 10⁻⁴`; Mathlib's bounds on `γ` are far
coarser. Checked with certified rational bounds on `π` (Machin's formula) and `γ`
(`1/(2(n+1)) < H_n - ln n - γ < 1/(2n)` at `n = 1024`): margins `7.5 · 10⁻⁴` and `1.2 · 10⁻³`.
-/

theorem Rtsc.bcs_ratio_bounds :
    3.527 < 2 * Real.pi / Real.exp Real.eulerMascheroniConstant ∧
      2 * Real.pi / Real.exp Real.eulerMascheroniConstant < 3.529 := by
  sorry
