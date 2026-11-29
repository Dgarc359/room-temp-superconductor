import Mathlib

/-!
# Phonons

The definitions that the phonon problems are stated with.

* `Rtsc.massWeight`: mass-weighting of a force-constant matrix, `M^{-1/2} Φ M^{-1/2}`.
* `Rtsc.diatomicD`: the dynamical matrix `D(q)` of the one-dimensional diatomic chain.
* `Rtsc.diatomicTrace`, `Rtsc.diatomicDisc`, `Rtsc.diatomicAcoustic`, `Rtsc.diatomicOptical`:
  the closed form of its two branches.
* `Rtsc.bond`, `Rtsc.diatomicPhi`: the force constants of an `N`-cell periodic supercell of the
  chain.
* `Rtsc.Spring`, `Rtsc.springBloch`: a one-dimensional crystal given by its springs, and its
  Bloch matrix.

The chain: masses `m₁` and `m₂` alternate along a line with lattice constant `a`, one of each per
cell. Spring `K₁` joins the two atoms of a cell, and spring `K₂` joins the second atom of cell `l`
to the first atom of cell `l + 1`. `docs/learn/phonons.md` derives every formula here, and
`docs/learn/diatomic_chain.py` checks them numerically.

This file is frozen once merged (`docs/specs/lean-problems.md`, section 4.3).
-/

namespace Rtsc

open Matrix

/-- Mass-weighting `M^{-1/2} Φ M^{-1/2}` of a force-constant matrix `Φ`, where atom `i` has mass
`m i`. Its eigenvalues are the squared frequencies `ω²` of the normal modes. -/
noncomputable def massWeight {ι : Type*} (m : ι → ℝ) (Φ : Matrix ι ι ℝ) : Matrix ι ι ℝ :=
  Matrix.of fun i j => Φ i j / Real.sqrt (m i * m j)

/-- The dynamical matrix `D(q)` of the diatomic chain at wavevector `q`,
`D(q) j k = Σ_l Φ((0, j), (l, k)) e^{i q l a} / √(m_j m_k)`. Its eigenvalues are the squared
frequencies `ω²` of the two phonon branches at `q`. -/
noncomputable def diatomicD (m₁ m₂ K₁ K₂ a q : ℝ) : Matrix (Fin 2) (Fin 2) ℂ :=
  !![(((K₁ + K₂) / m₁ : ℝ) : ℂ),
      -((K₁ : ℂ) + K₂ * Complex.exp (-((q * a : ℝ) : ℂ) * Complex.I)) /
        (Real.sqrt (m₁ * m₂) : ℂ);
    -((K₁ : ℂ) + K₂ * Complex.exp (((q * a : ℝ) : ℂ) * Complex.I)) / (Real.sqrt (m₁ * m₂) : ℂ),
      (((K₁ + K₂) / m₂ : ℝ) : ℂ)]

/-- The trace of `D(q)`, which does not depend on `q`: `T = (K₁ + K₂) (1/m₁ + 1/m₂)`. -/
noncomputable def diatomicTrace (m₁ m₂ K₁ K₂ : ℝ) : ℝ :=
  (K₁ + K₂) * (1 / m₁ + 1 / m₂)

/-- The discriminant `T² - 16 K₁ K₂ sin²(q a / 2) / (m₁ m₂)` of the characteristic polynomial
of `D(q)`; `4 K₁ K₂ sin²(q a / 2) / (m₁ m₂)` is its determinant. -/
noncomputable def diatomicDisc (m₁ m₂ K₁ K₂ a q : ℝ) : ℝ :=
  diatomicTrace m₁ m₂ K₁ K₂ ^ 2 - 16 * K₁ * K₂ * Real.sin (q * a / 2) ^ 2 / (m₁ * m₂)

/-- The acoustic branch `ω²(q) = (T - √disc) / 2`. -/
noncomputable def diatomicAcoustic (m₁ m₂ K₁ K₂ a q : ℝ) : ℝ :=
  (diatomicTrace m₁ m₂ K₁ K₂ - Real.sqrt (diatomicDisc m₁ m₂ K₁ K₂ a q)) / 2

/-- The optical branch `ω²(q) = (T + √disc) / 2`. -/
noncomputable def diatomicOptical (m₁ m₂ K₁ K₂ a q : ℝ) : ℝ :=
  (diatomicTrace m₁ m₂ K₁ K₂ + Real.sqrt (diatomicDisc m₁ m₂ K₁ K₂ a q)) / 2

/-- The displacement pattern `e_i - e_j`: a spring between atoms `i` and `j` with constant `K`
has energy `½ K (bond i j ⬝ᵥ u)²` and Hessian `K (bond i j) (bond i j)ᵀ`. -/
noncomputable def bond {ι : Type*} [DecidableEq ι] (i j : ι) : ι → ℝ :=
  Pi.single i 1 - Pi.single j 1

/-- The force constants (the Hessian of the spring energy) of a periodic supercell of `N` cells
of the diatomic chain. Atom `(l, j)` is site `j` of cell `l`, and the energy is
`E(u) = Σ_l ½ K₁ (u(l,1) - u(l,0))² + ½ K₂ (u(l+1,0) - u(l,1))²`. -/
noncomputable def diatomicPhi (K₁ K₂ : ℝ) (N : ℕ) [NeZero N] :
    Matrix (ZMod N × Fin 2) (ZMod N × Fin 2) ℝ :=
  ∑ l : ZMod N,
    (K₁ • vecMulVec (bond (l, 1) (l, 0)) (bond (l, 1) (l, 0)) +
      K₂ • vecMulVec (bond (l + 1, 0) (l, 1)) (bond (l + 1, 0) (l, 1)))

/-- A spring of a one-dimensional crystal with `s` sites per cell and lattice constant 1. It
joins site `i` of cell 0 to site `j` of cell `l`, and so, by translation, site `i` of every cell
`n` to site `j` of cell `n + l`. Its spring constant is `k`. -/
structure Spring (s : ℕ) where
  /-- The site in cell 0. -/
  i : Fin s
  /-- The site in cell `l`. -/
  j : Fin s
  /-- The cell offset. -/
  l : ℤ
  /-- The spring constant. -/
  k : ℚ

/-- The Bloch vector `e_i - e^{-i q l} e_j` of a spring at wavevector `q`. -/
noncomputable def Spring.blochVector {s : ℕ} (sp : Spring s) (q : ℝ) : Fin s → ℂ :=
  Pi.single sp.i 1 - Complex.exp (-((q * sp.l : ℝ) : ℂ) * Complex.I) • Pi.single sp.j 1

/-- The Bloch matrix `Φ(q) = Σ_springs k w wᴴ`, where `w` is the spring's Bloch vector: the
Fourier transform `Φ(q) i j = Σ_l Φ((0, i), (l, j)) e^{i q l}` of the force constants, before
mass-weighting. Mass-weighting is a congruence, so it does not change whether a matrix is
positive semidefinite (problem A07). The crystal is dynamically stable, with no imaginary mode,
exactly when `Φ(q)` is positive semidefinite at every `q`. -/
noncomputable def springBloch {s : ℕ} (springs : List (Spring s)) (q : ℝ) :
    Matrix (Fin s) (Fin s) ℂ :=
  (springs.map fun sp =>
    (sp.k : ℂ) • vecMulVec (sp.blochVector q) (star (sp.blochVector q))).sum

end Rtsc
