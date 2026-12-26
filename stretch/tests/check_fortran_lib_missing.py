#!/usr/bin/env python3
"""check_fortran_lib_missing.py -- (host only, no deck is run) what the printed
runs pin about two library routines nobody holds: LASL's splines SPLIN1 and
SPLIN2, and NWL's plot routine GRF.  These are measurements for whoever
reconstructs them, not reconstructions; the text of the record is
docs/reading_notes/fortran_bss_plan.md "The routines nobody holds".

1. SPLIN1(T,P,NN,W,G,2,1.0,1.0), SPLIN2(T,P,NN,W,TIME,PVR) (la3115_
   necklace.cards 303-307).  FUNCTION PWR returns PVR(1)*TPWR(1), and the
   main prints it as POWER, CONST's third value, in 12 print cycles, at TIME =
   TIMEA + XN*DT.  T and P are the data deck's 176 pairs, TPWR(1) = 3.632E+07.
   MEASURED, the 12 POWERs to their printed 7 digits:
     piecewise linear       none
     four-point Lagrange    none
     cubic spline           9 with the data as transcribed; the 3 others lie
                            beside two T values whose digits are not legible
                            in the scan (la3115_necklace.data_notes.tsv, cards
                            43 and 50)
     cubic spline, T(134) = 1.3306036E-02, T(174) = 1.7888601E-02, the end
     second derivatives 1.0 times their neighbours' (M1 = M2, Mn = Mn-1)
                            all 12
   The two readings are fitted, one digit (the last of card 43's "1.3306030")
   and two (card 50's "1.7808001", for which the note already gives 1.78880
   01).  Three of the 12 numbers judge them, so 9 are independent of the fit
   and 3 are not.  T(134)'s fitted digit also makes its step to T(135) the
   deck's regular 9.5984E-05.  With T(174)'s last free digit at any value, end
   conditions of a zero second derivative, of .5 times the neighbour's, or a
   slope of 1.0 or 0. do not give the last POWER; 1.0 times, the call's own
   last two arguments, does.
   HOW STRONG: that it is a cubic spline rests on 9 to 11 numbers.  The end
   condition rests on one, the last POWER, which moves 6 units of its last
   place for each step of the free digit, so a wrong condition would fit about
   one time in six.  It is an INFERENCE.  The scan (docs/lasl) is not in this
   checkout: the two readings have not been looked at in the ink.
2. GRF prints "0RANGE OVERFLOW".  Rule tested: one line for each CALL with any
   point outside the limits (XMIN,YMIN,XMAX,YMAX), limits of four zeros
   meaning the last ones given.  BI-CHI's calls after each run (cards
   638-723), recomputed from its data cards: 7 calls in run 1 and 4 in run 2,
   and the output has 7 and 4 lines.

INJECTIONS, OBSERVED 2026-12-24 (--tamper):
  t134  T(134) as transcribed           1 FAIL, the 12 POWERs (11)
  t174  T(174) as transcribed           1 FAIL, the same (10)
  ends  zero second derivatives         1 FAIL, the same (11)
  grf   a line for each point           2 FAIL, both counts
"""
import math
import os
import sys
from bisect import bisect_right

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)
from check_fortran_iocs_forms import FDeck     # noqa: E402

TAMPER = sys.argv[sys.argv.index('--tamper') + 1] if '--tamper' in sys.argv else ''
FITTED = {134: ('.01330603', .013306036), 174: ('.017808001', .017888601)}


def spline(t, p, end):
    """The cubic spline through (t, p); end = ('M', c): M1 = c M2 and Mn = c
    Mn-1, or ('D', s): end slopes s."""
    n = len(t)
    h = [t[k + 1] - t[k] for k in range(n - 1)]
    a, b, c, r = [0.0] * n, [1.0] * n, [0.0] * n, [0.0] * n
    for k in range(1, n - 1):
        a[k], b[k], c[k] = h[k - 1], 2 * (h[k - 1] + h[k]), h[k]
        r[k] = 6 * ((p[k + 1] - p[k]) / h[k] - (p[k] - p[k - 1]) / h[k - 1])
    if end[0] == 'M':
        c[0] = a[-1] = -end[1]
    else:
        b[0], c[0], r[0] = 2 * h[0], h[0], 6 * ((p[1] - p[0]) / h[0] - end[1])
        b[-1], a[-1], r[-1] = 2 * h[-1], h[-1], 6 * (end[1] - (p[-1] - p[-2]) / h[-1])
    for k in range(1, n):
        m = a[k] / b[k - 1]
        b[k] -= m * c[k - 1]
        r[k] -= m * r[k - 1]
    M = [0.0] * n
    M[-1] = r[-1] / b[-1]
    for k in range(n - 2, -1, -1):
        M[k] = (r[k] - c[k] * M[k + 1]) / b[k]

    def f(x):
        k = min(max(bisect_right(t, x) - 1, 0), n - 2)
        A, B = (t[k + 1] - x) / h[k], (x - t[k]) / h[k]
        return A * p[k] + B * p[k + 1] + ((A ** 3 - A) * M[k] + (B ** 3 - B) * M[k + 1]) * h[k] ** 2 / 6
    return f


def necklace_power():
    """(T, P, [(XN, printed POWER)]) of the sample problem."""
    d = FDeck('la3115_necklace')
    i = [k for k, ln in enumerate(d.data) if ln.strip() == '176'][0]
    f = [ln.ljust(80)[1 + 14 * k:15 + 14 * k] for ln in d.data[i + 1:] for k in range(5)]

    def num(s):
        return float(s.replace(' ', ''))
    t, p = [num(s) for s in f[:176]], [num(s) for s in f[180:356]]
    out = []
    for r in d.recs:
        if r.startswith(' CONST '):
            v = [r[7 + 14 * k:21 + 14 * k].strip() for k in range(8)]
            out.append((float(v[7]), v[2]))
    return t, p, out


def agree(f, power):
    return sum('%.6E' % (f(8.159E-3 + xn * 1E-6) * 3.632E7) == p for xn, p in power)


def bichi_overflows():
    """Calls (or points, tampered) out of range after each run of BI-CHI."""
    d = FDeck('ad0663887_bichi')
    f = [ln.ljust(80)[5 + 5 * k:10 + 5 * k] for ln in d.data[8:23] for k in range(14)]
    v = [float(s) for s in f[:200]]
    x1, x2 = v[0::2], v[1::2]
    n = 100
    out = []
    for x, y, probs in (
            (x1, x2, [.1 * k for k in range(1, 9)] + [.9, .95]),
            ([math.log(25 + a) for a in x1], [math.log(50 + a) for a in x2],
             [.05, .1] + [.1 * k for k in range(2, 10)] + [.95])):
        mx, my = sum(x) / n, sum(y) / n
        sx = math.sqrt((sum(a * a for a in x) - n * mx * mx) / (n - 1))
        sy = math.sqrt((sum(a * a for a in y) - n * my * my) / (n - 1))
        r = (sum(a * b for a, b in zip(x, y)) - n * mx * my) / ((n - 1) * sx * sy)
        x0, xm, y0, ym = min(x), max(x), min(y), max(y)
        yp = 5 / 6 * (xm - x0) + y0                       # statements 3875-4000
        if yp > ym:
            ym = yp
        elif yp < ym:
            xm = 6 / 5 * (ym - y0) + x0
        qx, qy = (xm - x0) / 4, (ym - y0) / 4
        handy = [(mx, my)]
        for a in (x0 + qx, xm - qx):
            u = (a - mx) * sy / sx
            handy += [(a, my + r * u), (a, my + u / r)]
        for b in (y0 + qy, ym - qy):
            u = (b - my) * sx / sy
            handy += [(mx + r * u, b), (mx + u / r, b)]
        calls = [list(zip(x, y)), handy]
        for p in probs:                                   # the ellipses, DO 5500
            c = -2 * math.log(1 - p)
            u = sx * math.sqrt(c)
            step = 1.999 * u / 499
            a = mx - u - step
            pts = []
            for _ in range(500):
                a += step
                z = (a - mx) / sx
                e = math.sqrt(abs((c - z * z) * (1 - r * r)))
                pts += [(a, my + sy * (r * z + e)), (a, my + sy * (r * z - e))]
            calls.append(pts)
        bad = [sum(not (x0 <= a <= xm and y0 <= b <= ym) for a, b in c) for c in calls]
        out.append(sum(bad) if TAMPER == 'grf' else sum(k > 0 for k in bad))
    runs, k = [0, 0], -1
    for t in d.recs:
        if 'CONTROL CARDS' in t:
            k += 1
        runs[k] += t == '0RANGE OVERFLOW'
    return out, runs


def main():
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    t, p, power = necklace_power()
    check(len(t) == len(p) == 176 and len(power) == 12 and t == sorted(t),
          'NECKLACE: 176 pairs in order of T (so SORTB(NN,T,P) has nothing to move), 12 POWERs')
    for k, (was, _) in FITTED.items():
        check(t[k - 1] == float(was), 'T(%d) is transcribed as %s' % (k, was))
    n = agree(spline(t, p, ('M', 1.0)), power)
    check(n == 9, 'as transcribed, a cubic spline gives %d of 12 POWERs to 7 digits (pinned 9)' % n)

    def linear(x):
        k = min(max(bisect_right(t, x) - 1, 0), 174)
        return p[k] + (p[k + 1] - p[k]) * (x - t[k]) / (t[k + 1] - t[k])
    check(agree(linear, power) == 0, 'piecewise linear: %d (pinned 0)' % agree(linear, power))
    u = list(t)
    for k, (_, new) in FITTED.items():
        if TAMPER != 't%d' % k:
            u[k - 1] = new
    n = agree(spline(u, p, ('M', 0.0 if TAMPER == 'ends' else 1.0)), power)
    check(n == 12, 'with T(134), T(174) as fitted and M1 = M2, Mn = Mn-1: %d of 12 POWERs' % n)
    for name, end in (('M = 0', ('M', 0.0)), ('M1 = .5 M2', ('M', .5)), ('slopes 1.0', ('D', 1.0)),
                      ('slopes 0.', ('D', 0.0))):
        hits = 0
        for c in range(10):
            u[173] = .0178880 + .0000001 * c + .000000001
            hits += agree(spline(u, p, end), power[-1:])
        check(hits == 0, 'end condition %s: the last POWER for none of T(174) = 1.7888d01E-02' % name)
    ours, printed = bichi_overflows()
    for run in (0, 1):
        check(ours[run] == printed[run], 'BI-CHI run %d: %d GRF calls with a point out of range, %d '
              'RANGE OVERFLOW lines printed' % (run + 1, ours[run], printed[run]))
    print('check_fortran_lib_missing: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
