/-
id: C03
title: A two-site chain with three negative springs is stable
tier: C
theorems: Rtsc.diatomic_competing_springs_stable
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# C03. A two-site chain with three negative springs is stable

Two sites per cell and eight springs out to the second cell; three are negative. The Bloch
matrix is positive semidefinite at every `q`: its trace is positive on `[-1, 1]` as a polynomial
in `cos q`, and its determinant is `(1 - cos q) p(cos q)` with `p` positive there, its minimum
about `10⁻⁴` of its scale. Checked exactly with Sturm sequences over the rationals. A proof is a
matrix positivity certificate, a step up from C02.
-/

open Rtsc
open scoped ComplexOrder

theorem Rtsc.diatomic_competing_springs_stable (q : ℝ) :
    (springBloch ([⟨0, 1, 0, 1⟩, ⟨1, 0, 1, 1/2⟩, ⟨0, 0, 1, 1/10⟩, ⟨1, 1, 1, 11/40⟩,
      ⟨0, 1, 1, -1/5⟩, ⟨1, 0, 2, -1/10⟩, ⟨0, 0, 2, -7/40⟩, ⟨1, 1, 2, 1/4⟩] :
        List (Spring 2)) q).PosSemidef := by
  sorry
