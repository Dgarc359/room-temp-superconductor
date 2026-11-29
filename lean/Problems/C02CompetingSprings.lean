/-
id: C02
title: A monatomic chain with competing springs out to sixth neighbours is stable
tier: C
theorems: Rtsc.competing_springs_stable
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# C02. A monatomic chain with competing springs out to sixth neighbours is stable

Three of the six springs are negative, so A08 does not apply. The chain is still stable at every
`q`, with little to spare: `ω²(q) = (1 - cos q) p(cos q)`, and the minimum of `p` on `[-1, 1]`
is about `1.3 · 10⁻⁴`, against coefficients as large as 16. Checked exactly: a Sturm sequence over the
rationals shows `p` has no root in `[-1, 1]`. A proof is a positivity certificate, which is
what a stability theorem for a computed structure will look like.
-/

open Rtsc
open scoped ComplexOrder

theorem Rtsc.competing_springs_stable (q : ℝ) :
    (springBloch ([⟨0, 0, 1, 1⟩, ⟨0, 0, 2, 9/40⟩, ⟨0, 0, 3, -1/5⟩, ⟨0, 0, 4, -7/40⟩,
      ⟨0, 0, 5, -1/40⟩, ⟨0, 0, 6, 1/4⟩] : List (Spring 1)) q).PosSemidef := by
  sorry
