/-
id: A06
title: Fourier modes diagonalize a circulant matrix (Bloch's theorem, one site)
tier: A
theorems: Rtsc.circulant_mulVec_stdAddChar
-/
import Mathlib

/-!
# A06. Fourier modes diagonalize a circulant matrix (Bloch's theorem, one site)

A translation-invariant matrix on `N` cells is circulant, and every Fourier mode
`j ↦ e^{2π i k j / N}` is an eigenvector of it, with eigenvalue the discrete Fourier transform
of its first column. This is Bloch's theorem for one atom per cell.
-/

open Matrix

theorem Rtsc.circulant_mulVec_stdAddChar (N : ℕ) [NeZero N] (v : ZMod N → ℂ) (k : ZMod N) :
    circulant v *ᵥ (fun j => ZMod.stdAddChar (k * j)) =
      (∑ l, v l * ZMod.stdAddChar (-(k * l))) • fun j => ZMod.stdAddChar (k * j) := by
  sorry
