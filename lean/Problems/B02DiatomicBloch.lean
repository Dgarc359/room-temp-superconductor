/-
id: B02
title: Bloch's theorem for the diatomic chain: the supercell spectrum is the D(q) bands
tier: B
theorems: Rtsc.diatomic_bloch_charpoly
-/
import Mathlib
import Rtsc.Defs.Phonons

/-!
# B02. Bloch's theorem for the diatomic chain: the supercell spectrum is the D(q) bands

The `2N` squared frequencies of a periodic supercell of `N` cells are exactly the eigenvalues of
`D(q)` at the `N` wavevectors `q = 2π n / (N a)` the supercell allows, with multiplicity. This
is why phonopy can compute a supercell's force constants and then read off bands at any `q`.
Checked numerically for `N = 1` to 6.
-/

open Rtsc Matrix

theorem Rtsc.diatomic_bloch_charpoly (m₁ m₂ K₁ K₂ a : ℝ) (h₁ : 0 < m₁) (h₂ : 0 < m₂)
    (ha : a ≠ 0) (N : ℕ) [NeZero N] :
    ((massWeight (fun i : ZMod N × Fin 2 => ![m₁, m₂] i.2) (diatomicPhi K₁ K₂ N)).map
        ((↑) : ℝ → ℂ)).charpoly =
      ∏ n : Fin N, (diatomicD m₁ m₂ K₁ K₂ a (2 * Real.pi * ((n : ℕ) : ℝ) / ((N : ℝ) * a))).charpoly := by
  sorry
