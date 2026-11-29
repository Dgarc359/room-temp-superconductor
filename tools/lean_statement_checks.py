#!/usr/bin/env python3
"""Re-check, mechanically, the facts that the Lean problem bank's statements depend on.

docs/specs/lean-problems.md section 8 requires every statement in lean/ to be checked
numerically, and tier C numbers exactly. This tool is that check, runnable in CI with the
standard library only:

    python3 -I tools/lean_statement_checks.py [ROOT]

It prints one `PASS <name>` or `FAIL <name>: <detail>` line per check and exits 1 if any fails.

* C02, C03: the spring lists are parsed out of the problem files and decided exactly (rational
  arithmetic, Sturm sequences) to be positive semidefinite at every wavevector.
* C01, C04: the BCS constants, certified with rational enclosures of π, γ and logarithms,
  with the bounds read from the problem files; C04 is also solved by quadrature plus
  bisection, as a check of the identity its certified bound relies on.
* A01-A05, B01, B02: the diatomic chain's dynamical matrix, including supercells of N = 1..6
  cells against the cyclic Jacobi eigenvalues of the real mass-weighted force-constant matrix.
* A10-A13, B05: Allen-Dynes monotonicity and saturation, omega moments, the gap integral.
"""
import cmath
import math
import os
import random
import re
import sys
from fractions import Fraction as F

# ---------------------------------------------------------------- exact polynomials in c
# A polynomial is a list of Fractions, index = power of c.


def trim(p):
    while len(p) > 1 and p[-1] == 0:
        p = p[:-1]
    return p


def add(p, q):
    n = max(len(p), len(q))
    return trim([(p[i] if i < len(p) else 0) + (q[i] if i < len(q) else 0) for i in range(n)])


def scale(p, s):
    return trim([s * a for a in p])


def mul(p, q):
    r = [F(0)] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            r[i + j] += a * b
    return trim(r)


def divmod_(p, q):
    p = list(p)
    out = [F(0)] * max(1, len(p) - len(q) + 1)
    while len(p) >= len(q) and any(p):
        k = len(p) - len(q)
        f = p[-1] / q[-1]
        out[k] = f
        for i, b in enumerate(q):
            p[i + k] -= f * b
        p = trim(p)
        if len(p) < len(q) or (len(p) == 1 and p[0] == 0):
            break
    return trim(out), trim(p)


def ev(p, x):
    r = F(0)
    for a in reversed(p):
        r = r * x + a
    return r


def deriv(p):
    return trim([i * p[i] for i in range(1, len(p))]) if len(p) > 1 else [F(0)]


def sturm(p):
    seq = [p, deriv(p)]
    while len(seq[-1]) > 1 or seq[-1][0] != 0:
        _, r = divmod_(seq[-2], seq[-1])
        if len(r) == 1 and r[0] == 0:
            break
        seq.append(scale(r, -1))
    return seq


def sign_changes(seq, x):
    vals = [v for v in (ev(s, x) for s in seq) if v != 0]
    return sum(1 for a, b in zip(vals, vals[1:]) if (a > 0) != (b > 0))


def roots_in(p, a, b):
    """Number of distinct real roots of p in (a, b]."""
    s = sturm(p)
    return sign_changes(s, a) - sign_changes(s, b)


def positive_on(p, a=F(-1), b=F(1)):
    """p > 0 on [a, b], exactly."""
    return ev(p, a) > 0 and roots_in(p, a, b) == 0


def cheb(n):
    """Chebyshev polynomial T_n in c = cos q."""
    t0, t1 = [F(1)], [F(0), F(1)]
    if n == 0:
        return t0
    for _ in range(n - 1):
        t0, t1 = t1, add(scale(mul([F(0), F(1)], t1), 2), scale(t0, -1))
    return t1


# ------------------------------------------------ Laurent polynomials in z = e^{iq}
# dict power -> complex number as a (re, im) pair of Fractions.


def lp_add(a, b):
    r = dict(a)
    for k, v in b.items():
        o = r.get(k, (F(0), F(0)))
        r[k] = (o[0] + v[0], o[1] + v[1])
    return {k: v for k, v in r.items() if v != (0, 0)}


def lp_mul(a, b):
    r = {}
    for k1, (x1, y1) in a.items():
        for k2, (x2, y2) in b.items():
            k = k1 + k2
            o = r.get(k, (F(0), F(0)))
            r[k] = (o[0] + x1 * x2 - y1 * y2, o[1] + x1 * y2 + y1 * x2)
    return {k: v for k, v in r.items() if v != (0, 0)}


def lp_neg(a):
    return {k: (-x, -y) for k, (x, y) in a.items()}


def bloch(springs, s):
    """springBloch as an s x s matrix of Laurent polynomials in z.

    Spring (i, j, l, k) has Bloch vector w = e_i - z^{-l} e_j, and adds k w w^H: k to entries
    (i, i) and (j, j), -k z^l to (i, j), -k z^{-l} to (j, i).
    """
    M = [[{} for _ in range(s)] for _ in range(s)]
    for (i, j, l, k) in springs:
        M[i][i] = lp_add(M[i][i], {0: (k, F(0))})
        M[j][j] = lp_add(M[j][j], {0: (k, F(0))})
        M[i][j] = lp_add(M[i][j], {l: (-k, F(0))})
        M[j][i] = lp_add(M[j][i], {-l: (-k, F(0))})
    return M


def to_cos(lp):
    """A real symmetric Laurent polynomial sum a_n z^n (a_-n = a_n) as a polynomial in cos q."""
    out = [F(0)]
    for n, (x, y) in lp.items():
        assert y == 0, lp
        assert lp.get(-n) == (x, y), ("not symmetric", lp)
        if n == 0:
            out = add(out, [x])
        elif n > 0:
            out = add(out, scale(cheb(n), 2 * x))
    return out


def check_instance(springs, s):
    """(stable, details): the Bloch matrix is positive semidefinite for every q, exactly."""
    M = bloch(springs, s)
    if s == 1:
        f = to_cos(M[0][0])
        quot, rem = divmod_(f, [F(1), F(-1)])  # f = (1 - c) * quot
        assert rem == [F(0)], rem
        return positive_on(quot), {"f": f, "p": quot}
    if s == 2:
        tr = to_cos(lp_add(M[0][0], M[1][1]))
        det = to_cos(lp_add(lp_mul(M[0][0], M[1][1]), lp_neg(lp_mul(M[0][1], M[1][0]))))
        quot, rem = divmod_(det, [F(1), F(-1)])
        assert rem == [F(0)], rem
        return positive_on(tr) and positive_on(quot), {"tr": tr, "det": det, "p": quot}
    raise ValueError(s)


# ---------------------------------------------------------------- parsing the Lean files
_SPRING_RE = re.compile(r"⟨\s*(\d+)\s*,\s*(\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+(?:\s*/\s*\d+)?)\s*⟩")
_SITES_RE = re.compile(r"List\s*\(\s*Spring\s+(\d+)\s*\)")


def parse_springs(text):
    """([(i, j, l, k)], s) from a Lean source string; s is None if no `List (Spring s)`."""
    start = text.find("theorem")
    body = text[start:] if start >= 0 else text
    springs = [(int(i), int(j), int(l), F(k.replace(" ", "")))
               for i, j, l, k in _SPRING_RE.findall(body)]
    m = _SITES_RE.search(body)
    return springs, (int(m.group(1)) if m else None)


def exact_check_text(text):
    """(ok, detail) for the exact stability check of a problem file's text."""
    springs, s = parse_springs(text)
    if not springs:
        return False, "no springs parsed"
    if s not in (1, 2):
        return False, "site count %r is not 1 or 2" % (s,)
    if any(i >= s or j >= s for i, j, _, _ in springs):
        return False, "a spring site index is out of range for Spring %d" % s
    if not any(k < 0 for _, _, _, k in springs):
        return False, "no negative spring, so the problem is trivial by A08"
    ok, info = check_instance(springs, s)
    if ok:
        return True, "%d springs, s = %d" % (len(springs), s)
    return False, "Bloch matrix is not positive semidefinite: %s" % (info,)


def exact_check_file(path):
    if not os.path.isfile(path):
        return False, "missing file %s" % path
    with open(path, encoding="utf-8") as fh:
        return exact_check_text(fh.read())


# ---------------------------------------------------------------- numerical helpers
def jacobi_eigenvalues(A, tol=1e-13):
    """Sorted eigenvalues of a real symmetric matrix (list of lists) by cyclic Jacobi."""
    n = len(A)
    A = [row[:] for row in A]
    for _ in range(100):
        off = math.sqrt(sum(A[i][j] ** 2 for i in range(n) for j in range(n) if i != j))
        if off < tol:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(A[p][q]) < 1e-300:
                    continue
                theta = (A[q][q] - A[p][p]) / (2 * A[p][q])
                t = (1.0 if theta >= 0 else -1.0) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):  # A <- A J
                    akp, akq = A[k][p], A[k][q]
                    A[k][p], A[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):  # A <- J^T A
                    apk, aqk = A[p][k], A[q][k]
                    A[p][k], A[q][k] = c * apk - s * aqk, s * apk + c * aqk
    return sorted(A[i][i] for i in range(n))


def eig2(h):
    """Sorted eigenvalues of a 2x2 Hermitian matrix of complex numbers."""
    a, d, b = h[0][0].real, h[1][1].real, h[0][1]
    mean, rad = (a + d) / 2, math.sqrt(((a - d) / 2) ** 2 + abs(b) ** 2)
    return [mean - rad, mean + rad]


def diatomic_d(m1, m2, K1, K2, a, q):
    s = math.sqrt(m1 * m2)
    return [[(K1 + K2) / m1 + 0j, -(K1 + K2 * cmath.exp(-1j * q * a)) / s],
            [-(K1 + K2 * cmath.exp(1j * q * a)) / s, (K1 + K2) / m2 + 0j]]


def supercell_phi(K1, K2, N):
    """Force constants of N cells, atom (l, j) at index 2 (l mod N) + j."""
    P = [[0.0] * (2 * N) for _ in range(2 * N)]

    def idx(l, j):
        return 2 * (l % N) + j

    for l in range(N):
        for (i, j, K) in ((idx(l, 1), idx(l, 0), K1), (idx(l + 1, 0), idx(l, 1), K2)):
            v = [0.0] * (2 * N)
            v[i] += 1
            v[j] -= 1
            for r in range(2 * N):
                for c in range(2 * N):
                    P[r][c] += K * v[r] * v[c]
    return P


def gauss_legendre(n):
    """Nodes and weights of n-point Gauss-Legendre on [-1, 1], by Newton on P_n."""
    xs, ws = [], []
    for i in range(n):
        x = math.cos(math.pi * (i + 0.75) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1)
            dx = p1 / dp
            x -= dx
            if abs(dx) < 1e-15:
                break
        xs.append(x)
        ws.append(2 / ((1 - x * x) * dp * dp))
    return xs, ws


_GL = gauss_legendre(60)


def integ(f, a, b, pieces=1):
    """Composite Gauss-Legendre integral of f over [a, b]."""
    xs, ws = _GL
    edges = [a + (b - a) * i / pieces for i in range(pieces + 1)]
    tot = 0.0
    for lo, hi in zip(edges, edges[1:]):
        h, m = (hi - lo) / 2, (hi + lo) / 2
        tot += h * sum(w * f(h * x + m) for x, w in zip(xs, ws))
    return tot


def close(x, y, rtol=1e-8, atol=1e-12):
    return abs(x - y) <= atol + rtol * max(abs(x), abs(y))


# ---------------------------------------------------------------- certified enclosures
# An enclosure is a pair (lo, hi) of Fractions with lo <= x <= hi. Results are rounded
# outward onto the grid 2^-PREC, which keeps denominators small and every bound valid.
PREC = 160
_TOL = F(1, 2 ** PREC)


def _down(x):
    return F(math.floor(x * 2 ** PREC), 2 ** PREC)


def _up(x):
    return F(math.ceil(x * 2 ** PREC), 2 ** PREC)


def atanh_enclosure(y):
    """atanh(y) = sum y^(2k+1)/(2k+1) for a rational 0 <= y <= 1/2. Every term is positive,
    and once the next term is y^(2k+1)/(2k+1) the rest sum to at most that over (1 - y²)."""
    assert 0 <= y <= F(1, 2), y
    s, term, k = F(0), F(y), 0
    while True:
        s += term / (2 * k + 1)
        k += 1
        term *= y * y
        tail = term / ((2 * k + 1) * (1 - y * y))
        if tail < _TOL:
            return _down(s), _up(s + tail)


def ln_enclosure(r):
    """ln r for a rational r > 0: write r = 2^k u with 1 <= u < 2, then
    ln r = 2 atanh((u - 1)/(u + 1)) + 2k atanh(1/3), since ln 2 = 2 atanh(1/3)."""
    r = F(r)
    assert r > 0, r
    k = 0
    while r >= 2:
        r /= 2
        k += 1
    while r < 1:
        r *= 2
        k -= 1
    ulo, uhi = atanh_enclosure((r - 1) / (r + 1))
    tlo, thi = atanh_enclosure(F(1, 3))
    if k >= 0:
        return _down(2 * ulo + 2 * k * tlo), _up(2 * uhi + 2 * k * thi)
    return _down(2 * ulo + 2 * k * thi), _up(2 * uhi + 2 * k * tlo)


def exp_enclosure(x):
    """e^x for a rational x with |x| <= 8. For x >= 0 the Taylor partial sums rise to e^x, and
    after the term x^n/n! the rest sum to at most x^(n+1)/(n+1)! / (1 - x/(n+2)) once
    n + 2 > x. For x < 0, e^x = 1 / e^(-x)."""
    x = F(x)
    assert abs(x) <= 8, x
    if x < 0:
        lo, hi = exp_enclosure(-x)
        return _down(1 / hi), _up(1 / lo)
    s, term, n = F(1), F(1), 0
    while True:
        n += 1
        term = term * x / n
        s += term
        if n + 2 > 2 * x:
            tail = term * x / (n + 1) / (1 - x / (n + 2))
            if tail < _TOL:
                return _down(s), _up(s + tail)


def atan_enclosure(y):
    """atan(y) = sum (-1)^k y^(2k+1)/(2k+1) for a rational 0 < y < 1: the terms alternate and
    shrink, so the value lies between any two consecutive partial sums."""
    s, term, k = F(0), F(y), 0
    while True:
        s += (-1) ** k * term / (2 * k + 1)
        k += 1
        term *= y * y
        nxt = term / (2 * k + 1)
        if nxt < _TOL:
            t = s + (-1) ** k * nxt
            return _down(min(s, t)), _up(max(s, t))


def pi_enclosure():
    """π = 16 atan(1/5) - 4 atan(1/239) (Machin)."""
    alo, ahi = atan_enclosure(F(1, 5))
    blo, bhi = atan_enclosure(F(1, 239))
    return _down(16 * alo - 4 * bhi), _up(16 * ahi - 4 * blo)


GAMMA_N = 1024


def gamma_enclosure(n=GAMMA_N):
    """The Euler-Mascheroni constant γ, from 1/(2(n+1)) < H_n - ln n - γ < 1/(2n).

    Proof of the bounds: d_n = H_n - ln n - γ decreases to 0, and
    d_m - d_(m+1) = ln(1 + 1/m) - 1/(m+1) = ∫_m^(m+1) dx/x - 1/(m+1). The function 1/x is
    convex, so that integral lies strictly between the midpoint value 1/(m + 1/2) and the
    trapezoid value (1/m + 1/(m+1))/2. Hence 1/(2(m+1)(m+2)) < 1/(2(m+1/2)(m+1))
    < d_m - d_(m+1) < 1/(2m(m+1)), and summing over m >= n telescopes to the bounds.
    """
    h = sum(F(1, k) for k in range(1, n + 1))
    llo, lhi = ln_enclosure(n)
    return _down(h - lhi - F(1, 2 * n)), _up(h - llo - F(1, 2 * (n + 1)))


# ---------------------------------------------------------------- the checks
def lean_path(root, name):
    return os.path.join(root, "lean", "Problems", name)


def check_c02(root):
    return exact_check_file(lean_path(root, "C02CompetingSprings.lean"))


def check_c03(root):
    return exact_check_file(lean_path(root, "C03DiatomicCompetingSprings.lean"))


def read_problem(root, name):
    path = lean_path(root, name)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return fh.read()


_DEC = r"(\d+(?:\.\d+)?)"
_RATIO = r"2\s*\*\s*Real\.pi\s*/\s*Real\.exp\s+Real\.eulerMascheroniConstant"
_C01_LO = re.compile(_DEC + r"\s*<\s*" + _RATIO)
_C01_HI = re.compile(_RATIO + r"\s*<\s*" + _DEC)
_C04_EQ = re.compile(r"\(\s*h\s*:\s*(\d+)\s*/\s*(\d+)\s*\*\s*tcIntegral\s+" + _DEC + r"\s+T\s*=\s*1\s*\)")
_C04_BOUNDS = re.compile(_DEC + r"\s*<\s*T\s*∧\s*T\s*<\s*" + _DEC)


def c01_bounds(text):
    """(lo, hi) as Fractions from C01's statement `lo < 2π/e^γ ∧ 2π/e^γ < hi`, or None."""
    body = text[text.find("theorem"):]
    a, b = _C01_LO.search(body), _C01_HI.search(body)
    return (F(a.group(1)), F(b.group(1))) if a and b else None


def c04_data(text):
    """(g, omega_D, lo, hi) as Fractions from C04's statement, or None."""
    body = text[text.find("theorem"):]
    e, b = _C04_EQ.search(body), _C04_BOUNDS.search(body)
    if not (e and b):
        return None
    return F(int(e.group(1)), int(e.group(2))), F(e.group(3)), F(b.group(1)), F(b.group(2))


def ratio_enclosure():
    """A certified enclosure of 2π / e^γ."""
    plo, phi = pi_enclosure()
    glo, ghi = gamma_enclosure()
    elo, _ = exp_enclosure(-ghi)
    _, ehi = exp_enclosure(-glo)
    return _down(2 * plo * elo), _up(2 * phi * ehi)


def check_c01(root):
    text = read_problem(root, "C01BcsRatioDigits.lean")
    if text is None:
        return False, "missing C01BcsRatioDigits.lean"
    bounds = c01_bounds(text)
    if bounds is None:
        return False, "could not read the bounds from C01's statement"
    lo, hi = bounds
    rlo, rhi = ratio_enclosure()
    detail = "%s < 2 pi / e^gamma in [%.10f, %.10f] < %s, certified" % (
        lo, float(rlo), float(rhi), hi)
    return (lo < rlo and rhi < hi), detail


def tc_integral_enclosure(X):
    """A certified enclosure of F(X) = ∫₀^X tanh(x)/x dx for a rational X >= 1.

    Integrating by parts, F(X) = tanh(X) ln X - ∫₀^X ln x sech²x dx. The full integral
    ∫₀^∞ ln x sech²x dx = ln(π/4) - γ is the standard one behind the BCS constant 2e^γ/π (the
    quadrature check C04-quadrature confirms it numerically). So F(X) = ln X + ln(4/π) + γ + δ
    with δ = ∫_X^∞ ln x sech²x dx - (1 - tanh X) ln X. For X >= 1, sech²x <= 4e^(-2x),
    ln x <= x and 1 - tanh X <= 2e^(-2X) give |δ| <= e^(-2X) (2X + 1 + 2 ln X). Since e > 2
    and ln X <= X, that is at most 2^(-floor(2X)) (4X + 1).
    """
    assert X >= 1, X
    xlo, xhi = ln_enclosure(X)
    plo, phi = pi_enclosure()
    glo, ghi = gamma_enclosure()
    # ln(4/π) is decreasing in π.
    k_lo = ln_enclosure(_down(4 / phi))[0] + glo
    k_hi = ln_enclosure(_up(4 / plo))[1] + ghi
    eta = F(4 * X + 1, 2 ** math.floor(2 * X))
    return _down(xlo + k_lo - eta), _up(xhi + k_hi + eta)


def check_c04(root):
    """Certified: g · tcIntegral ω_D T = 1 has its solution T strictly inside (lo, hi).

    tcIntegral ω_D T = F(ω_D / 2T), and F increases strictly (its integrand is positive), so
    T > lo exactly when F(ω_D / 2lo) > 1/g, and T < hi exactly when F(ω_D / 2hi) < 1/g.
    """
    text = read_problem(root, "C04BcsTcNumber.lean")
    if text is None:
        return False, "missing C04BcsTcNumber.lean"
    data = c04_data(text)
    if data is None:
        return False, "could not read g, omega_D and the bounds from C04's statement"
    g, wd, lo, hi = data
    target = 1 / g
    _, f_at_hi = tc_integral_enclosure(wd / (2 * hi))
    f_at_lo, _ = tc_integral_enclosure(wd / (2 * lo))
    ok = f_at_hi < target < f_at_lo
    detail = "g = %s: F(w/2hi) <= %.3e below 1/g and F(w/2lo) >= %.3e above, certified" % (
        g, float(target - f_at_hi), float(f_at_lo - target))
    return ok, detail


def tanh_over_x(x):
    return 1.0 if x == 0 else math.tanh(x) / x


def simpson(f, a, b, n):
    h = (b - a) / n
    s = f(a) + f(b)
    s += 4 * sum(f(a + (2 * i - 1) * h) for i in range(1, n // 2 + 1))
    s += 2 * sum(f(a + 2 * i * h) for i in range(1, n // 2))
    return s * h / 3


def check_c04_quadrature(root):
    """Independent of the identity check_c04 relies on: solve F(X) = 1/g by Simpson quadrature
    and bisection, and compare with the weak-coupling formula (2e^γ/π) ω_D e^(-1/g)."""
    text = read_problem(root, "C04BcsTcNumber.lean")
    data = c04_data(text) if text else None
    if data is None:
        return False, "could not read C04's statement"
    g, wd, blo, bhi = (float(v) for v in data)
    gamma = 0.57721566490153286060651209  # the Euler-Mascheroni constant, OEIS A001620

    def panels(X):
        return 2 * int(math.ceil(200 * X))  # step h = 1/400

    def integral(X):
        return simpson(tanh_over_x, 0.0, X, panels(X))

    lo, hi = 1.0, 1000.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if integral(mid) < 1 / g:
            lo = mid
        else:
            hi = mid
    X = (lo + hi) / 2
    T = wd / (2 * X)
    fine = simpson(tanh_over_x, 0.0, X, 2 * panels(X))
    if abs(fine - integral(X)) > 1e-12:
        return False, "quadrature not converged: halving the step changes it by %.2e" % abs(
            fine - integral(X))
    asym = 2 * math.exp(gamma) / math.pi * wd * math.exp(-1 / g)
    rel = abs(T / asym - 1)
    if not blo < T < bhi:
        return False, "T = %.10f outside (%s, %s)" % (T, blo, bhi)
    if rel > 1e-9:
        return False, "weak-coupling formula differs by relative %.2e" % rel
    return True, "T = %.10f, weak-coupling formula agrees to relative %.1e" % (T, rel)


def check_diatomic(root):
    rng = random.Random(7)
    for trial in range(20):
        m1, m2 = rng.uniform(0.5, 30), rng.uniform(0.5, 30)
        K1, K2 = rng.uniform(-3, 5), rng.uniform(-3, 5)
        a = rng.uniform(0.3, 3) * rng.choice([-1, 1])
        q = rng.uniform(-5, 5)
        d = diatomic_d(m1, m2, K1, K2, a, q)
        T = (K1 + K2) * (1 / m1 + 1 / m2)
        disc = T ** 2 - 16 * K1 * K2 * math.sin(q * a / 2) ** 2 / (m1 * m2)
        det = d[0][0] * d[1][1] - d[0][1] * d[1][0]
        if abs(d[0][1] - d[1][0].conjugate()) > 1e-12:
            return False, "A02: D(q) not Hermitian (trial %d)" % trial
        if not close(d[0][0].real + d[1][1].real, T):
            return False, "A03: trace (trial %d)" % trial
        if (not close(det.real, 4 * K1 * K2 * math.sin(q * a / 2) ** 2 / (m1 * m2))
                or abs(det.imag) > 1e-10):
            return False, "A03: determinant (trial %d)" % trial
        if disc < -1e-12:
            return False, "A04: discriminant negative (trial %d)" % trial
        want = [(T - math.sqrt(max(disc, 0))) / 2, (T + math.sqrt(max(disc, 0))) / 2]
        got = eig2(d)
        if not all(close(g, w, 1e-9, 1e-9) for g, w in zip(got, want)):
            return False, "A05: branches %r vs %r (trial %d)" % (got, want, trial)
        z0 = diatomic_d(m1, m2, K1, K2, a, 0)
        u = [math.sqrt(m1), math.sqrt(m2)]
        if any(abs(z0[r][0] * u[0] + z0[r][1] * u[1]) > 1e-10 for r in range(2)):
            return False, "A01: acoustic zero mode at q = 0 (trial %d)" % trial
        for N in range(1, 7):
            mm = [m1, m2] * N
            P = supercell_phi(K1, K2, N)
            W = [[P[r][c] / math.sqrt(mm[r] * mm[c]) for c in range(2 * N)] for r in range(2 * N)]
            whole = jacobi_eigenvalues(W)
            bands = sorted(e for n in range(N)
                           for e in eig2(diatomic_d(m1, m2, K1, K2, a, 2 * math.pi * n / (N * a))))
            if not all(abs(x - y) < 1e-9 for x, y in zip(whole, bands)):
                return False, "B02: supercell N = %d eigenvalues differ (trial %d)" % (N, trial)
    return True, "A01-A05 and B02 (N = 1..6) on 20 random parameter sets"


def check_b01(root):
    def stable(m1, m2, K1, K2, a):
        n = 400
        return min(eig2(diatomic_d(m1, m2, K1, K2, a, -math.pi / abs(a) + 2 * math.pi / abs(a) * i / n))[0]
                   for i in range(n + 1)) >= -1e-9

    cases = [(1, 2, 1, 1), (1, 2, 1, -0.1), (1, 2, -0.1, 1), (3, 1, 0, 2), (3, 1, -1, -1)]
    bad = [c for c in cases if stable(*c, 1.3) != (c[2] >= 0 and c[3] >= 0)]
    return (not bad), "cases disagreeing with 'stable iff both springs nonnegative': %r" % bad


def check_a10_a11(root):
    def expo(lam, mu):
        # Allen-Dynes exponent; Tc = (w/1.2) exp(-expo). Compared as exponent to avoid underflow.
        return 1.04 * (1 + lam) / (lam - mu * (1 + 0.62 * lam))

    for mu in (0, 0.1, 0.25, 0.5):
        lo = mu / (1 - 0.62 * mu)
        lams = [lo + 1e-3 + (20 - lo - 1e-3) * i / 3999 for i in range(4000)]
        e = [expo(l, mu) for l in lams]
        if not all(x > y for x, y in zip(e, e[1:])):
            return False, "A10: exponent not strictly decreasing in lambda (mu* = %s)" % mu
        limit = 1.04 / (1 - 0.62 * mu)  # lambda -> infinity: A11
        if not all(x > limit for x in e):
            return False, "A11: exponent not above its saturation value (mu* = %s)" % mu
    for lam in (0.3, 1, 3):
        top = lam / (1 + 0.62 * lam) - 1e-3
        e = [expo(lam, top * i / 1999) for i in range(2000)]
        if not all(x < y for x, y in zip(e, e[1:])):
            return False, "A10: exponent not strictly increasing in mu* (lambda = %s)" % lam
    return True, "monotone in lambda and mu*, saturation bound"


_SHAPES = [(lambda t: 1.0, 1, 2), (lambda t: t ** 2, 0.5, 4),
           (lambda t: math.exp(-(t - 3) ** 2 * 5), 0.2, 6), (lambda t: (t - 1) ** 2, 1, 1.5)]


def check_a12_b05(root):
    for f, a, b in _SHAPES:
        lam = 2 * integ(lambda t: f(t) / t, a, b)
        wlog = math.exp(2 / lam * integ(lambda t: math.log(t) * f(t) / t, a, b))
        w2 = math.sqrt(2 / lam * integ(lambda t: t * f(t), a, b))
        if not (a <= wlog <= b):
            return False, "A12: omega_log %.6f outside [%s, %s]" % (wlog, a, b)
        if not wlog <= w2 + 1e-12:
            return False, "B05: omega_log %.6f > omega_2 %.6f" % (wlog, w2)
    return True, "a <= omega_log <= b and omega_log <= omega_2"


def check_a13(root):
    for wd, gap in [(1, 0.1), (3, 2), (0.5, 0.01)]:
        got = integ(lambda t: 1 / math.sqrt(t * t + gap * gap), 0, wd, 4)
        if not close(got, math.asinh(wd / gap)):
            return False, "integral %.12f vs arsinh %.12f" % (got, math.asinh(wd / gap))
    for g in (0.2, 0.5, 1.0):
        gap = 1 / math.sinh(1 / g)
        if not close(g * math.asinh(1 / gap), 1):
            return False, "gap does not solve its equation at g = %s" % g
    return True, "gap integral and zero-temperature gap"


CHECKS = [
    ("C01", check_c01),
    ("C02", check_c02),
    ("C03", check_c03),
    ("C04", check_c04),
    ("C04-quadrature", check_c04_quadrature),
    ("A01-A05,B02", check_diatomic),
    ("B01", check_b01),
    ("A10,A11", check_a10_a11),
    ("A12,B05", check_a12_b05),
    ("A13", check_a13),
]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = argv[0] if argv else "."
    failed = 0
    for name, fn in CHECKS:
        try:
            ok, detail = fn(root)
        except Exception as exc:  # a crashing check is a failing check
            ok, detail = False, "%s: %s" % (type(exc).__name__, exc)
        if ok:
            print("PASS %s (%s)" % (name, detail))
        else:
            print("FAIL %s: %s" % (name, detail))
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
