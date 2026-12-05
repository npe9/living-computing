#!/usr/bin/env python3
"""study_chitran_bin_edges.py -- HOST-ONLY STUDY, not a suite check
(docs/reading_notes/fortran_bss_plan.md "CHITRAN test 4's FREQ_DIFFER").

CHITRAN's FREQUENCY column bins JJ=(OBSERV(K)-MIN)/DELTA (deck lines 169
and 196).  For several observations of sample 1 that quotient is an EXACT
integer in real arithmetic, so the bin is decided by the last bit of the
floating point.  This script simulates 48-bit normalized floating point
(fraction in [1/2, 1)) under four conventions -- each decimal input
converted truncated ('t') or to nearest ('n'), each +, -, / truncated or
to nearest -- and prints, for test 4 (pooled X, 40 intervals), which
observations land off their exact-arithmetic bin, and for tests 1 and 3
(X, one sample) which printed FREQUENCY cells each convention misses.
The truncated arithmetic is an ASSUMPTION about the 7030 (and the model),
not measured here.

MEASURED 2026-12-04: input to nearest with truncated arithmetic reproduces
the printed columns of tests 1-4 in every cell; truncated input
(and exact arithmetic) gives the model's test-4 counts (FREQ_DIFFER in
check_fortran_iocs_bin.py).  Usage: python3 study_chitran_bin_edges.py
"""
import os
import re
import sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "strap"), HERE]
import check_fortran_iocs_out as O     # noqa: E402

N = 48


def q(x, mode):
    """x to a 48-bit normalized float: 't' truncated toward 0, 'n' nearest."""
    if x == 0:
        return F(0)
    s = -1 if x < 0 else 1
    a = abs(x)
    e = 0
    while a >= 1:
        a /= 2
        e += 1
    while a < F(1, 2):
        a *= 2
        e -= 1
    m = a * 2 ** N
    mi = int(m) if mode == 't' else int(m + F(1, 2))
    if mi == 2 ** N:
        mi //= 2
        e += 1
    return s * F(mi, 2 ** N) * F(2) ** e


def pooled(conv, arith, tv):
    """Test 4: each observation's JJ under the convention."""
    s = [[q(F(v), conv) for v in smp] for smp in tv[:2]]
    A = lambda x: q(x, arith)   # noqa: E731
    means = []
    for smp in s:
        acc = F(0)
        for v in smp:
            acc = A(acc + v)
        means.append(A(acc / len(smp)))
    m1 = means[0]
    mx, mn = A(max(s[0]) - m1), A(min(s[0]) - m1)
    D = A(A(mx - mn) / 40)
    out = {}
    for k, smp in enumerate(s):
        for v, raw in zip(smp, tv[k]):
            d = A(v - means[k])
            out.setdefault((k + 1, raw), set()).add(int(A(A(d - mn) / D)))
    return out


def printed_tables():
    outp = [l.rstrip("\n") for l in open(O.DECK + ".output")]
    tables = []
    i = 0
    while i < len(outp):
        if "UPPER BOUND  FREQUENCY" in outp[i]:
            rows = []
            i += 1
            while i < len(outp) and not outp[i].startswith("0X REPRESENTS"):
                mm = re.match(r"\s+(-?[\d.?]+)\s+(\S+)\s", outp[i])    # '?' an illegible digit
                if mm:
                    rows.append(mm.group(2))
                i += 1
            tables.append(rows)
        i += 1
    return tables


def single(conv, arith, vals, nint):
    """Tests 1-3: the FREQUENCY column of one sample under the convention."""
    A = (lambda x: q(x, arith)) if conv else (lambda x: x)    # noqa: E731
    xs = [q(F(v), conv) for v in vals] if conv else [F(v) for v in vals]
    mx, mn = max(xs), min(xs)
    D = A(A(mx - mn) / nint)
    c = [0] * (nint + 1)
    for x in xs:
        c[int(A(A(x - mn) / D))] += 1
    c[nint - 1] += c[nint]          # line 171
    return c[:nint]


def main():
    tv = O.tape_values()
    m = [sum(F(v) for v in smp) / len(smp) for smp in tv[:2]]
    mn = min(F(v) for v in tv[0]) - m[0]
    D = (max(F(v) for v in tv[0]) - m[0] - mn) / 40
    ex = {(k + 1, raw): int((F(raw) - m[k] - mn) / D)
          for k, smp in enumerate(tv[:2]) for raw in smp}
    edge = sorted(set(kr for kr in ex if ((F(kr[1]) - m[kr[0] - 1] - mn) / D).denominator == 1))
    print("test 4: observations on an exact bin edge (sample, value):", edge)
    for conv in 'tn':
        for arith in 'tn':
            got = pooled(conv, arith, tv)
            low = sorted(kr for kr, js in got.items() if min(js) < ex[kr])
            high = sorted(kr for kr, js in got.items() if max(js) > ex[kr])
            print("test 4, input %s, arithmetic %s: one bin LOW %s; HIGH %s"
                  % (conv, arith, low, high))
    tables = printed_tables()
    for tno, (smp, nint) in enumerate(((0, 20), (0, 25), (1, 15)), 1):
        pr = tables[tno - 1]
        if len(pr) != nint:
            print("test %d: %d printed rows transcribed, not %d; not compared" % (tno, len(pr), nint))
            continue
        for conv, arith in (('', ''), ('t', 't'), ('n', 't'), ('t', 'n'), ('n', 'n')):
            c = single(conv, arith, tv[smp], nint)
            diff = [(r + 1, pr[r], c[r]) for r in range(nint) if pr[r].rstrip('.') != str(c[r])]
            print("test %d, input %s, arithmetic %s: cells differing from the print "
                  "(row, printed, computed) %s" % (tno, conv or 'exact', arith or 'exact', diff))


if __name__ == "__main__":
    main()
