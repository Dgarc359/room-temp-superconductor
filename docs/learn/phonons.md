# Phonons for people who know linear algebra and calculus

This note takes ideas from linear algebra and multivariable calculus and shows
what each one does in a phonon calculation. Each section ends with an exercise
whose answer can be checked. You need no solid-state physics.

The worked example is [`diatomic_chain.py`](diatomic_chain.py), next to this
file. It needs numpy only. Run it from the repository root:

    python3 docs/learn/diatomic_chain.py

It covers sections 1-5. Run it, then break it on purpose and watch which check
fails.

Part A (sections 1-7) is enough to ask whether a candidate crystal is stable
and to read a Tc prediction critically. Part B lists what electron-phonon
calculations of Tc need beyond that. The last section maps the statements of
part A to problems that can be proved in Lean.

## Part A: linear algebra and calculus, applied

### 1. The crystal is a function: energy and forces

Multivariable calculus: partial derivatives and gradients.

- The total energy E(u) depends on every atomic displacement, 3N variables for
  N atoms. Forces are F = -grad E.
- Relaxing a structure means minimizing E. Codes run gradient descent and
  quasi-Newton methods (BFGS) on exactly this function.
- **Exercise:** step 1 of the script checks the forces against a numerical
  gradient. Flip one sign in `forces()` and watch that check fail.

### 2. The Hessian decides stability

Multivariable calculus: the second-derivative test. Linear algebra: symmetric
matrices and quadratic forms.

- At equilibrium the gradient vanishes, so E is approximately
  E0 + 1/2 u^T Phi u, where Phi is the Hessian, which physicists call the
  force constants.
- In calculus terms, a minimum needs Phi positive semidefinite, and a negative
  eigenvalue means a saddle.
- In linear-algebra terms, orthogonally diagonalize Phi. The eigenvectors are
  the principal axes of the quadratic form, and the signs of the eigenvalues
  classify it.
- A negative eigenvalue is a direction in which the crystal lowers its energy
  by moving. That is an "imaginary mode", and a stability check looks for it.
- **Exercise:**
  1. By hand, write the 2x2 Hessian of two atoms joined by one spring. Find
     its eigenvalues. One of them is 0: why?
  2. Run the script's negative-spring case, and explain why its unstable mode
     sits at q = pi/a. (Hint: what does a mode at the zone boundary do to
     neighbouring cells?)

### 3. From springs to normal modes

Physics background: simple harmonic motion.

- **One mass on a spring:** m x'' = -k x, so omega = sqrt(k/m).
- **Many atoms:** M u'' = -Phi u. Substituting u = e cos(omega t) gives
  Phi e = omega^2 M e.
- **Mass-weighting:** D = M^(-1/2) Phi M^(-1/2) turns that into an ordinary
  symmetric eigenproblem. D is a congruence of Phi, so by Sylvester's law of
  inertia it has the same number of negative eigenvalues. Masses change how
  fast a structure vibrates, never whether it is stable.
- **Light atoms vibrate fast:** in the script's hydrogen case the top of the
  optical branch rises by a factor of 3.24. That is the reduced-mass factor
  sqrt((1/m1 + 1/m2) / (1/m1 + 1/m_O)), smaller than the naive
  sqrt(m_O/m_H) = 3.98. This is why hydrides have high phonon frequencies.
- **Exercise:** take two masses and three springs between two walls (the
  classic coupled oscillators). Find both normal modes by hand, then check them
  with `numpy.linalg.eigh`.

### 4. Bloch's theorem is the discrete Fourier transform

Linear algebra: complex vector spaces, Hermitian matrices, the spectral
theorem, the DFT as a unitary map.

- **Translation symmetry:** a crystal is the same in every cell, so Phi
  commutes with translation by one cell. A matrix that commutes with the cyclic
  shift is circulant (here block circulant), and the DFT diagonalizes every
  circulant matrix. Physicists call this Bloch's theorem.
- **D(q):** after the transform, each wavevector q gets its own small matrix
  D(q), which is Hermitian. By the spectral theorem its eigenvalues omega^2 are
  real. Plotted against q, they are the dispersion curves.
- **The script's model:** masses m1 and m2 alternate along a line with lattice
  constant a. Spring K1 joins the two atoms inside a cell and spring K2 joins
  atom 1 to the next cell's atom 0. Then
  D_jk(q) = sum_l Phi[(0,j),(l,k)] exp(i q l a) / sqrt(m_j m_k), and its
  eigenvalues are
  omega^2 = (T +- sqrt(T^2 - 16 K1 K2 sin^2(qa/2) / (m1 m2))) / 2,
  with T = (K1 + K2)(1/m1 + 1/m2).
  Their sum is T and their product is 4 K1 K2 sin^2(qa/2) / (m1 m2). At q = 0
  the lower root is 0 (the acoustic mode) and the upper is T.
- **Units:** masses in amu, springs in eV/A^2. The script converts
  sqrt(eV / (A^2 amu)) to THz with THZ = 15.633302, the constant phonopy uses.
  Imaginary frequencies print as negative numbers, as phonopy prints them.
- **Exercise:** a monatomic chain (one mass m, springs K) has a circulant Phi.
  1. Diagonalize Phi with the DFT by hand and show that
     omega^2(q) = (4K/m) sin^2(qa/2).
  2. Step 5 of the script checks the same thing numerically for the two-atom
     chain: the 16x16 supercell's eigenvalues are exactly those of D(q) at the
     8 allowed q.

### 5. The numerics behind the codes

Linear algebra: iterative eigenvalue methods.

- **The finite-difference trade-off:** codes such as phonopy build Phi by
  displacing one atom by +-delta and taking
  Phi_ij = -(F_i(+delta) - F_i(-delta)) / (2 delta). Truncation error shrinks
  like delta^2, and rounding error grows like eps/delta. The script's springs
  are exactly quadratic, which hides this.
  - **Exercise:** add a cubic term to the spring energy. Scan delta from 1e-1
    down to 1e-8 and plot the force-constant error. Find the minimum. This is
    why phonopy displaces atoms by about 0.01 A.
- **DFT codes never form the full matrix.** A plane-wave Hamiltonian is too
  large to store, so they find a few eigenvalues iteratively, with Davidson-
  and Lanczos-type methods (relatives of the power iteration).

### 6. Stable against decomposition: the convex hull

Convexity.

- Dynamic stability (section 2) asks whether the structure falls apart by
  vibrating. Thermodynamic stability asks whether it would rather turn into a
  mix of other compounds.
- **The hull:** plot formation energy per atom against composition. The stable
  phases lie on the lower convex envelope, the hull, and "energy above hull" is
  the distance down to it.
- **Mg2IrH6, a test case:** predicted dynamically stable but above the hull
  (metastable). The prediction paper proposes making Mg2IrH7 at about 15 GPa
  and then removing hydrogen. A 2026 diamond-anvil attempt (arXiv:2602.23675)
  made Mg2IrH7, which turned into Mg2IrH5 on release, not Mg2IrH6. This is in
  the ledger, [`predictions/mg2irh6-2024.json`](../../predictions/mg2irh6-2024.json).
- **Exercise:** given formation energies at five compositions of a binary A-B,
  construct the lower hull by hand. Compute each phase's energy above hull.

### 7. Tc is an integral

Calculus: integrals and quadrature; partial derivatives.

- **Two integrals over alpha^2F(omega):** the electron-phonon calculation
  produces a spectral function alpha^2F(omega), and two integrals summarize it:
  - lambda = 2 * integral of alpha^2F(omega) / omega d omega
  - omega_log = exp[(2/lambda) * integral of ln(omega) alpha^2F(omega) / omega d omega]
- **Allen-Dynes:** in the form most papers use (the correction factors f1 and
  f2 set to 1),
  - Tc = (omega_log / 1.2) exp[-1.04 (1 + lambda) / (lambda - mu* (1 + 0.62 lambda))]
  - mu* is the Coulomb pseudopotential, usually 0.10-0.16. It is not computed:
    the paper picks it, and that is why the ledger records it.
- **Exercise:**
  1. For an Einstein spectrum (all weight at one frequency omega_E), show
     omega_log = omega_E.
  2. Differentiate the exponent and show that Tc rises with lambda wherever
     the denominator is positive. You should get
     d(exponent)/d(lambda) = 1.04 (1 + 0.38 mu*) / (lambda - mu*(1 + 0.62 lambda))^2.
  3. Show that Tc falls as mu* rises.
  4. In numpy, take a Gaussian peak for alpha^2F and compute lambda and
     omega_log by quadrature, then Tc for mu* = 0.10 and 0.16. The spread is
     the uncertainty that the choice of mu* alone puts on a prediction.
- **Why this matters for the ledger:** convergence here means quadrature
  convergence, over the k- and q-grids and the smearing of delta functions.
  An underconverged integral can give a plausible but wrong lambda, so a
  first-principles Tc needs an expert reviewer.

## Part B: what to add for electron-phonon Tc

| Step | Topic | Source | Rough time |
|---|---|---|---|
| 1 | Phonons in 1D, as a bridge from part A | Steven Simon, *The Oxford Solid State Basics*: free Oxford lecture recordings (CC BY-NC-SA), lecture 6 (monatomic chain) and lecture 7 (diatomic chain, the script's model), and the book's matching chapters | 2 weeks |
| 2 | Modern physics, then intro quantum mechanics: the Schrodinger equation, particle in a box, the hydrogen atom, perturbation theory | MIT OCW 8.04, or a standard text | 2-3 months |
| 3 | Solid-state physics: the reciprocal lattice, Bloch electrons and bands, the Fermi surface, superconductivity | the rest of Simon's book; Kittel or Ashcroft and Mermin as references | 2-3 months, alongside step 4 |
| 4 | Density functional theory in practice: Kohn-Sham as a self-consistent eigenproblem, pseudopotentials, k-points, cutoffs, smearing, convergence | Sholl and Steckel, *Density Functional Theory: A Practical Introduction*, then the Quantum ESPRESSO tutorials (silicon bands, then phonons with `ph.x`) | 2 months |
| 5 | Electron-phonon coupling and Eliashberg theory: alpha^2F, lambda, omega_log, mu* | F. Giustino, "Electron-phonon interactions from first principles", *Rev. Mod. Phys.* 89, 015003 (2017), then the EPW tutorials | 2 months |
| 6 | Calibration: compute Tc for aluminium (1.2 K), lead (7.2 K) and MgB2 (39 K, the hard one), and compare with experiment | your own runs | ongoing |

## The 3D step (after part A)

1. **Silicon:** compute its phonon dispersion with ASE, phonopy and a
   universal ML potential, and compare with the published curve.
2. **Mg2IrH6:** check the 2024 paper's claim that it has no imaginary modes.
   That is an acceptance test for a stability pipeline.

Both need extra installs (ASE, phonopy, and an ML potential with its weights
and license).

## Formalizing it in Lean

The script checks each fact numerically for one chain. A Lean proof covers
every chain. The repository keeps a bank of such statements, with proofs
wanted. [`lean/README.md`](../../lean/README.md) explains how to solve one.
Each topic above maps to problems that state it:

| Topic | Problems |
|---|---|
| Diatomic chain: D(q) is Hermitian (section 4) | [A02](../../lean/Problems/A02DynamicalMatrixHermitian.lean) |
| Acoustic sum rule: a zero mode at q = 0 (section 2) | [A01](../../lean/Problems/A01AcousticZeroMode.lean) |
| Trace and determinant of D(q) (section 4) | [A03](../../lean/Problems/A03DiatomicTraceDet.lean) |
| The two branches are real (section 4) | [A04](../../lean/Problems/A04RealFrequencies.lean) |
| Closed-form eigenvalues (section 4) | [A05](../../lean/Problems/A05DiatomicCharpoly.lean) |
| Fourier modes of a circulant matrix (section 4) | [A06](../../lean/Problems/A06CirculantFourier.lean) |
| Mass-weighting keeps stability (section 3) | [A07](../../lean/Problems/A07MassWeighting.lean) |
| Nonnegative springs give a positive semidefinite Hessian (section 2) | [A08](../../lean/Problems/A08PositiveSprings.lean) |
| Stable iff both springs are nonnegative (section 2) | [B01](../../lean/Problems/B01DiatomicStability.lean) |
| Supercell spectrum = union of the bands (Bloch, section 4) | [B02](../../lean/Problems/B02DiatomicBloch.lean) |
| Competing springs, some negative, that still leave the chain stable: exact certificates (section 2) | [C02](../../lean/Problems/C02CompetingSprings.lean), [C03](../../lean/Problems/C03DiatomicCompetingSprings.lean) |
| Convex hull (section 6) | [A09](../../lean/Problems/A09HullCertificate.lean), [B03](../../lean/Problems/B03HullConvex.lean), [B04](../../lean/Problems/B04HullSupporting.lean) |
| Allen-Dynes monotonicity and saturation (section 7) | [A10](../../lean/Problems/A10AllenDynesMonotone.lean), [A11](../../lean/Problems/A11AllenDynesSaturation.lean) |
| Moments of alpha^2F: omega_log bounds (section 7) | [A12](../../lean/Problems/A12OmegaLogBounds.lean), [B05](../../lean/Problems/B05OmegaLogJensen.lean) |
| BCS theory (Part B, step 5) | [A13](../../lean/Problems/A13ZeroTemperatureGap.lean), [B06](../../lean/Problems/B06BcsTcUnique.lean), [B07](../../lean/Problems/B07BcsGapBelowTc.lean), [C01](../../lean/Problems/C01BcsRatioDigits.lean), [C04](../../lean/Problems/C04BcsTcNumber.lean), [D01](../../lean/Problems/D01WeakCouplingBcs.lean) |
