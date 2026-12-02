#!/usr/bin/env python3
"""check_fortran_lib_chitran.py -- (a module, not a check: no main) CHITRAN's THEO FR column, recomputed from its own
input and a FREQ function, for tests/check_fortran_lib.py.

CHITRAN (decks/fortran/ad0646577_chitran.*) calls FREQ in one place,
TRAN's PROBN=FREQ(STEP(J)/SDEV) (deck line 293), and prints the result as
the THEO FR column of each chi-square table: CMPFR(J) = OB*(PROBN-PROBO)
for a group that closes at interval J, REMAIN = OB*(1-PROBO) for the last
(TRAN, deck lines 261-326).  This module replays the program's arithmetic
on the host, in double precision, from the transcribed input (the data
cards and tape 4156, read as CHI reads them, deck lines 114-171):

  per sample: OBSERV = TFUNC(x) (T1: x, T2: ln x); MEAN = SUM/N;
  SDEV = SQRT(SUM2/(N-1)) with SUM2 over (x - MEAN)**2; MAX, MIN;
  DELTA = (MAX-MIN)/INTERV; STEP(1) = MIN+DELTA, STEP(J) = STEP(J-1)+DELTA,
  STEP(INTERV) = MAX; STIP = STEP - MEAN.
  pooled (GROUP 4, lines 145-150): MAX = max(MAX-MEAN), MIN = min(MIN-MEAN)
  over the samples, MEAN = 0, SDEV = SQRT(SUM2P/(FNOBSP-NOJOBS)).

The grouping (which intervals close a group) depends only on the
probabilities and INTOV, never on the observed frequencies, so the THEO
FR values follow from FREQ alone.  The 7030's 48-bit arithmetic differs
from double by parts in 1E14, far below the 1E-6 in probability that a
printed third decimal resolves.

arguments() lists every FREQ argument the run makes, test by test;
theo(test, freqs) gives that test's THEO FR values from FREQ's results
in the same order; printed(test) reads the printed column.
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.join(HERE, '..', 'decks', 'fortran', 'ad0646577_chitran')


def _samples():
    cards = [l.rstrip('\n').ljust(80) for l in open(DECK + '.data')]
    tape = [l.rstrip('\n').ljust(80) for l in open(DECK + '.tape4156')]

    def i5(c, n):
        return [int(c[5 * j:5 * j + 5]) for j in range(n)]
    nosam = i5(cards[1], 1)[0]
    intovp, nointp = i5(cards[3][5:], 2)
    interp = i5(cards[3][15:], nointp)
    out = []
    pos = 0
    for k in range(1, nosam + 1):
        nobs, intov, noint = i5(cards[3 + k], 3)
        inter = i5(cards[3 + k][15:], noint)
        pos += 1                                   # the IDENT record
        vals = []
        while len(vals) < nobs:
            rec = tape[pos]
            pos += 1
            nf = min(8, nobs - len(vals))
            vals += [float(rec[10 * j:10 * j + 10]) for j in range(nf)]
        out.append((vals, intov, inter))
    return out, intovp, interp


def tests():
    """The eight tables in print order: (test number, OB, INTOV, STIP list,
    SDEV).  Tests 1-4 are TFUNC = T1 (X), 5-8 T2 (LN X); within each, the
    sample tests in order of INTER, then the pooled one."""
    samples, intovp, interp = _samples()
    out = []
    q = 0
    for tf in (lambda x: x, math.log):
        maxp = minp = None
        sum2p = 0.0
        nobsp = 0
        for vals, intov, inter in samples:
            ob = [tf(x) for x in vals]
            n = len(ob)
            mean = sum(ob) / n
            sum2 = sum((x - mean) ** 2 for x in ob)
            sdev = math.sqrt(sum2 / (n - 1))
            mx, mn = max(ob), min(ob)
            maxp = mx - mean if maxp is None else max(maxp, mx - mean)
            minp = mn - mean if minp is None else min(minp, mn - mean)
            sum2p += sum2
            nobsp += n
            for interv in inter:
                q += 1
                out.append((q, float(n), intov,
                            [s - mean for s in _steps(mn, mx, interv)], sdev))
        sdev = math.sqrt(sum2p / (nobsp - len(samples)))
        for interv in interp:
            q += 1
            out.append((q, float(nobsp), intovp, _steps(minp, maxp, interv), sdev))
    return out


def _steps(mn, mx, interv):
    delta = (mx - mn) / interv
    st = [mn + delta]
    for _ in range(2, interv + 1):
        st.append(st[-1] + delta)
    st[-1] = mx
    return st


def arguments():
    """[(test, [STEP(J)/SDEV for J = 1..INTERV-1])]: FREQ is not called for
    J = INTERV (PROBN = 1.0, line 290)."""
    return [(q, [s / sdev for s in stip[:-1]]) for q, _, _, stip, sdev in tests()]


def theo(test, freqs):
    """TRAN's THEO FR values (CMPFR at each group's last interval, REMAIN
    for the last group) for one test, given FREQ at arguments()'s points."""
    q, ob, intov, stip, sdev = [t for t in tests() if t[0] == test][0]
    interv = len(stip)
    fntov = float(intov)
    out = []
    probo = 0.0
    for j in range(1, interv + 1):
        probn = 1.0 if j == interv else freqs[j - 1]
        foc = ob * (probn - probo)
        if foc - fntov <= 0:
            continue
        remain = ob * (1.0 - probo)
        if ob * (1.0 - probn) - fntov <= 0:
            out.append(remain)
            break
        out.append(foc)
        probo = probn
    return out


def printed():
    """{test: [THEO FR strings as printed]} from the transcribed output."""
    lines = [l.rstrip('\n') for l in open(DECK + '.output')]
    rowc = re.compile(r' {2}(.{15}) {2}(.{7}) {4}I(.{65}) (.{8}) (.{10}) {2}(.{10})$')
    out = {}
    test = None
    for ln in lines:
        m = re.match(r'0CHI SQUARE TEST +(\d+) WITH', ln)
        if m:
            test = int(m.group(1))
            out.setdefault(test, None)
            continue
        if ln.startswith('0     UPPER BOUND'):
            if out.get(test) is None:
                out[test] = []
                collecting = True
            else:
                collecting = False       # the table is printed once per test
            continue
        if ln.startswith('0X REPRESENTS'):
            collecting = False
            continue
        if test is not None and out.get(test) is not None and len(ln) > 100:
            mc = rowc.match(ln)
            if mc and collecting:
                out[test].append(mc.group(6).strip())
    return out


def variances():
    """[(test, SUM2/(N-1))]: the argument of SQRT for each printed STANDARD
    DEVIATION, tests 1-8 in print order (CHI lines 133 and 149: SDEV =
    SQRT(SUM2/(FNOBS-1.)), pooled SQRT(SUM2P/(FNOBSP-FLOAT(NOJOBS))))."""
    samples, intovp, interp = _samples()
    out = []
    q = 0
    for tf in (lambda x: x, math.log):
        sum2p = 0.0
        nobsp = 0
        for vals, intov, inter in samples:
            ob = [tf(x) for x in vals]
            n = len(ob)
            mean = sum(ob) / n
            sum2 = sum((x - mean) ** 2 for x in ob)
            sum2p += sum2
            nobsp += n
            for _ in inter:
                q += 1
                out.append((q, sum2 / (n - 1)))
        for _ in interp:
            q += 1
            out.append((q, sum2p / (nobsp - len(samples))))
    return out


def printed_sd():
    """{test: the printed STANDARD DEVIATION string} (FORMAT 30, E14.8)."""
    out = {}
    test = None
    for ln in open(DECK + '.output'):
        m = re.match(r'0CHI SQUARE TEST +(\d+) WITH', ln)
        if m:
            test = int(m.group(1))
        m = re.search(r'STANDARD DEVIATION= (\S+)', ln)
        if m:
            out[test] = m.group(1)
    return out


def ln_listing():
    """[(x as on tape 4156, printed ln x)] for every observation: PRINT1's
    listings after TFUNC = T2 = ALOG(X) (FORMAT 93, 8E15.8; the third and
    fourth "A LISTING OF THE OBSERVATIONS" of the output), in tape order."""
    samples, _, _ = _samples()
    out_lines = [l.rstrip('\n') for l in open(DECK + '.output')]
    raw = [l.rstrip('\n').ljust(80) for l in open(DECK + '.tape4156')]
    hdr = [i for i, l in enumerate(out_lines) if 'A LISTING OF THE OBSERVATIONS' in l]
    res = []
    pos = 0
    for h, (vals, _, _) in zip(hdr[2:], samples):
        printed = []
        i = h + 2
        while i < len(out_lines) and (re.match(r'^ +\d+\) ', out_lines[i])
                                      or out_lines[i].startswith('#PAGE')):
            if not out_lines[i].startswith('#PAGE'):
                printed += out_lines[i].split(')', 1)[1].split()
            i += 1
        pos += 1                                   # the IDENT record
        texts = []
        while len(texts) < len(vals):
            nf = min(8, len(vals) - len(texts))
            texts += [raw[pos][10 * j:10 * j + 10].strip() for j in range(nf)]
            pos += 1
        assert len(printed) == len(texts), (len(printed), len(texts))
        res += list(zip(texts, printed))
    return res
