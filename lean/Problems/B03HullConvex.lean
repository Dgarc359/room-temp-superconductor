/-
id: B03
title: The convex-hull energy is a convex function of composition
tier: B
theorems: Rtsc.hullEnergy_convexOn
-/
import Mathlib
import Rtsc.Defs.Hull

/-!
# B03. The convex-hull energy is a convex function of composition

On the compositions that some mixture of the phases can reach, the hull energy is convex. Outside
them the defining set is empty and `sInf` gives 0, which is why the domain is the convex hull of
the phases' compositions.
-/

open Rtsc

theorem Rtsc.hullEnergy_convexOn {ι : Type*} [Fintype ι] {d : ℕ} (x : ι → Fin d → ℝ)
    (E : ι → ℝ) : ConvexOn ℝ (convexHull ℝ (Set.range x)) (hullEnergy x E) := by
  sorry
