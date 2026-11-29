#!/usr/bin/env python3
"""Phonons of a 1D diatomic chain, computed the way phonopy does it for a real crystal.

The model: masses m1 and m2 alternate along a line with lattice constant a, one of each per
cell. Spring K1 joins the two atoms inside a cell; spring K2 joins atom 1 to the next cell's
atom 0. With K1 == K2 this is the textbook chain.

Each step is checked against an answer worked out independently, and the script exits 1
if any check fails:

  1. Energy E(u) of a supercell of N cells, periodic; forces F = -grad E.
     Check: the analytic forces equal a numerical gradient of E (multivariable calculus).
  2. Force constants by central differences of the forces, as phonopy does:
     displace one atom by +-delta and take Phi_ij = -(F_i(+delta) - F_i(-delta)) / (2 delta).
     Check: Phi equals the exact Hessian assembled from the springs, and it is symmetric.
  3. Acoustic sum rule: every row of Phi sums to 0, since moving the whole chain costs no
     energy. So the constant vector is in the null space of Phi.
  4. Bloch: fold Phi into the 2x2 dynamical matrix
         D_jk(q) = sum_l Phi[(0,j),(l,k)] exp(i q l a) / sqrt(m_j m_k).
     Check: D(q) is Hermitian, and its eigenvalues equal the closed form at every q:
         w^2 = (T +- sqrt(T^2 - 16 K1 K2 sin^2(qa/2) / (m1 m2))) / 2,  T = (K1+K2)(1/m1 + 1/m2)
  5. Check: the eigenvalues of the whole 2N x 2N mass-weighted Phi are exactly the eigenvalues
     of D(q) at the N wavevectors the supercell allows, q = 2 pi n / (N a). The Fourier
     transform block-diagonalizes a translation-invariant matrix (the discrete Fourier transform).
  6. Experiments: a hydrogen-light atom, and a negative spring (an imaginary mode).

Units: masses in amu, springs in eV/A^2, frequencies in THz. Imaginary frequencies are
printed as negative numbers, as phonopy prints them.

Run: python3 docs/learn/diatomic_chain.py   (needs numpy only)
"""
import sys

import numpy as np

THZ = 15.633302   # sqrt(eV / (A^2 amu)) in THz (phonopy's VaspToTHz)
FAILED = []


def check(name, ok):
    print(("  PASS  " if ok else "  FAIL  ") + name)
    if not ok:
        FAILED.append(name)


def freq(w2):
    """Frequency in THz from w^2; negative w^2 (an unstable mode) gives a negative number."""
    return np.sign(w2) * np.sqrt(np.abs(w2)) * THZ


class Chain:
    def __init__(self, m1, m2, k1, k2, a=1.0, ncells=8):
        self.m = np.array([m1, m2], dtype=float)
        self.k1, self.k2, self.a, self.n = k1, k2, a, ncells
        # Springs as (atom index, atom index, constant); atom (cell l, site j) has index 2l + j.
        self.springs = []
        for l in range(ncells):
            self.springs.append((2 * l, 2 * l + 1, k1))                    # inside cell l
            self.springs.append((2 * l + 1, 2 * ((l + 1) % ncells), k2))   # to cell l+1 (periodic)
        self.masses = np.tile(self.m, ncells)

    def energy(self, u):
        return sum(0.5 * k * (u[j] - u[i]) ** 2 for i, j, k in self.springs)

    def forces(self, u):
        f = np.zeros_like(u)
        for i, j, k in self.springs:
            stretch = u[j] - u[i]
            f[i] += k * stretch       # a stretched spring pulls i toward j
            f[j] -= k * stretch
        return f

    def exact_hessian(self):
        h = np.zeros((2 * self.n, 2 * self.n))
        for i, j, k in self.springs:
            h[i, i] += k
            h[j, j] += k
            h[i, j] -= k
            h[j, i] -= k
        return h

    def force_constants(self, delta=0.01):
        """Phi by central differences of the forces, one displaced atom at a time (phonopy)."""
        size = 2 * self.n
        phi = np.zeros((size, size))
        for j in range(size):
            plus, minus = np.zeros(size), np.zeros(size)
            plus[j], minus[j] = delta, -delta
            phi[:, j] = -(self.forces(plus) - self.forces(minus)) / (2 * delta)
        return phi

    def dynamical_matrix(self, phi, q):
        """2x2 D(q) from the supercell's Phi, each cell l taken at its nearest periodic image."""
        d = np.zeros((2, 2), dtype=complex)
        for j in range(2):
            for k in range(2):
                for l in range(self.n):
                    shift = l if l <= self.n // 2 else l - self.n    # nearest image of cell l
                    d[j, k] += phi[j, 2 * l + k] * np.exp(1j * q * shift * self.a)
                d[j, k] /= np.sqrt(self.m[j] * self.m[k])
        return d

    def closed_form(self, q):
        m1, m2, k1, k2 = self.m[0], self.m[1], self.k1, self.k2
        t = (k1 + k2) * (1 / m1 + 1 / m2)
        root = np.sqrt(t * t - 16 * k1 * k2 * np.sin(q * self.a / 2) ** 2 / (m1 * m2) + 0j)
        return np.sort(np.real([(t - root) / 2, (t + root) / 2]))


def study(name, chain, show_table=True):
    print("\n%s: m1=%g, m2=%g amu, K1=%g, K2=%g eV/A^2, %d-cell supercell"
          % (name, chain.m[0], chain.m[1], chain.k1, chain.k2, chain.n))
    rng = np.random.default_rng(0)
    size = 2 * chain.n

    # 1. Forces are minus the gradient of the energy.
    u = rng.normal(scale=0.05, size=size)
    h = 1e-6
    numeric = np.array([-(chain.energy(u + h * e) - chain.energy(u - h * e)) / (2 * h) for e in np.eye(size)])
    check("forces equal -grad E (numerical gradient)", np.allclose(chain.forces(u), numeric, atol=1e-6))

    # 2. Force constants by finite differences equal the exact Hessian.
    phi = chain.force_constants()
    check("finite-difference Phi equals the exact Hessian", np.allclose(phi, chain.exact_hessian(), atol=1e-9))
    check("Phi is symmetric", np.allclose(phi, phi.T))

    # 3. Acoustic sum rule.
    check("every row of Phi sums to 0 (acoustic sum rule)", np.allclose(phi.sum(axis=1), 0, atol=1e-9))

    # 4. Bloch: D(q) is Hermitian and matches the closed form, on and off the supercell's q grid.
    qs = np.linspace(-np.pi / chain.a, np.pi / chain.a, 41)
    bands = np.array([np.linalg.eigvalsh(chain.dynamical_matrix(phi, q)) for q in qs])
    check("D(q) is Hermitian at every q",
          all(np.allclose(chain.dynamical_matrix(phi, q), chain.dynamical_matrix(phi, q).conj().T) for q in qs))
    check("eigenvalues of D(q) equal the closed form",
          np.allclose(bands, np.array([chain.closed_form(q) for q in qs]), atol=1e-8))

    # 5. The supercell's own eigenvalues are the D(q) eigenvalues at the allowed q.
    minv = 1 / np.sqrt(chain.masses)
    whole = np.sort(np.linalg.eigvalsh(minv[:, None] * phi * minv[None, :]))
    allowed = 2 * np.pi * np.arange(chain.n) / (chain.n * chain.a)
    folded = np.sort(np.concatenate([np.linalg.eigvalsh(chain.dynamical_matrix(phi, q)) for q in allowed]))
    check("supercell eigenvalues = D(q) eigenvalues at q = 2 pi n / (N a)", np.allclose(whole, folded, atol=1e-8))
    check("one zero mode at q = 0 (translation)", abs(np.linalg.eigvalsh(chain.dynamical_matrix(phi, 0.0))[0]) < 1e-9)

    if show_table:
        print("     q*a/pi   acoustic THz   optical THz")
        for q, (w2a, w2o) in list(zip(qs, bands))[20::4]:
            print("    %7.2f   %12.3f   %11.3f" % (q * chain.a / np.pi, freq(w2a), freq(w2o)))
    return qs, bands


def main():
    # A heavy and a medium atom (roughly silicon and oxygen masses), equal springs.
    _, base = study("Baseline", Chain(m1=28.086, m2=15.999, k1=5.0, k2=5.0))

    # A hydrogen-light second atom. The top of the optical branch (q = 0) is
    # w^2 = (K1 + K2)(1/m1 + 1/m2): it is set by the reduced mass, so lightening one atom
    # helps less than sqrt(m_O / m_H) would suggest.
    _, light = study("Light atom (hydrogen mass)", Chain(m1=28.086, m2=1.008, k1=5.0, k2=5.0))
    top_base, top_light = freq(base[:, 1].max()), freq(light[:, 1].max())
    predicted = np.sqrt((1 / 28.086 + 1 / 1.008) / (1 / 28.086 + 1 / 15.999))
    print("    top optical frequency: %.1f THz -> %.1f THz (x%.2f; reduced-mass prediction x%.2f,"
          " naive sqrt(m_O/m_H) x%.2f)" % (top_base, top_light, top_light / top_base, predicted,
                                           np.sqrt(15.999 / 1.008)))
    check("the speed-up equals the reduced-mass prediction", np.isclose(top_light / top_base, predicted))

    # A negative spring between cells: the energy surface is a saddle, and some mode is imaginary.
    qs, bands = study("Negative spring between cells", Chain(m1=28.086, m2=15.999, k1=5.0, k2=-1.0))
    worst = int(np.argmin(bands[:, 0]))
    print("    most unstable mode: q*a/pi = %.2f, frequency %.3f THz (imaginary)"
          % (qs[worst] * 1.0 / np.pi, freq(bands[worst, 0])))
    check("some mode has w^2 < 0 (an imaginary mode)", bands[:, 0].min() < -1e-9)
    check("the instability is worst at the zone boundary, q = +-pi/a",
          np.isclose(abs(qs[worst]), np.pi, atol=1e-9))

    print("\n%s" % ("all checks passed" if not FAILED else "FAILED: " + "; ".join(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
