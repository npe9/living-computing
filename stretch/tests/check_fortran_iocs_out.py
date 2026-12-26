#!/usr/bin/env python3
"""check_fortran_iocs_out.py [--sub OLD NEW]... [--asm-only] -- R3d item 1:
the IOCS output conversion (decks/fortran_lib/iocs_fmt.strap and
iocs_out.strap) run on the model under a driver that replays CHITRAN's
PRINT statements, every line of its printed output compared character for
character.  Plan: docs/reading_notes/fortran_bss_plan.md "R3d for
CHITRAN", item 1 (no MCP: the line image is captured, not printed).

THE DECK.  The driver below (SCAFFOLD, generated here) and the two
fragments are assembled as one program by strap_asm and run once through
run_program.sh, with a DUMP of the capture area.  Nothing is written to
the repository.  Each PRINT is the R3a call sequence, one call per item:
    CNOP / LVI,$15,$+1.0 / B,TVIOWS / VF,FMTnnn;VF,0
    CNOP / LVI,$15,$+1.0 / B,TVIOWI / VF,ITM+k;VF,0      per list item
    CNOP / LVI,$15,$+1.0 / B,TVIOWE / VF,0;VF,0
The FORMATs are CHITRAN's own, taken from its cards
(decks/fortran/ad0646577_chitran.cards, columns 7-72 of the statement and
its continuations, each padded to column 72 since the transcription
strips trailing blanks) from the "(" to its matching ")", stored as A8
text: the form the plan's CHOSEN single scanner reads.  fmt_layout()
below is a host model of the same scan (C22-6751 p.12); every FORMAT must
parse to its last character, which checks the H counts that cross card
ends (FORMATs 88, 888, 91).  FIOPUT (SCAFFOLD) copies each 17-word line
to the capture area; FLIBER (SCAFFOLD) counts errors and returns.

THE ORACLE is decks/fortran/ad0646577_chitran.output, all 350 printed
lines of its 12 pages, in order, compared after the line's trailing
blanks are stripped; "?" (an illegible cell) matches any character.
COLUMN 1 OF THE TRANSCRIPTION IS THE TRANSCRIBER'S INFERENCE from the
page's spacing, not ink (a carriage character is not printed, C22-6751
p.13): the captured byte 0 is mapped back from $SPR's codes ("-" single
-> blank, "J" double -> 0, "1" restore) before the comparison.

WHERE EACH VALUE COMES FROM.  Every printed field is classified:
  INDEPENDENT (from the cards, the data cards, tape 4156, or the host
  replay of check_fortran_lib_chitran in double precision):
    - the observation listings (PRINT 93, 8E15.8): x as punched on the
      tape (X) and ln x to 60 digits (LN X); LC and K;
    - IDENT / POOLID (10A8), Q, NOBS, FNOBSP, INTERV, INTOV, TDENT;
    - MEAN, SDEV, RANGE, MAX, MIN, DELTA (E14.8 / E15.8);
    - the table's UPPER BOUND (STEP, F15.4), FREQUENCY (IFREQ, F7.0),
      the bar chart (65A1 from IFREQ and SCALE), THEO FR (CMPFR, F10.3,
      from Phi) and SCALE (F10.4).
  ROUND-TRIP (the printed digits fed back in, so they check the layout
  and the conversion of a value already rounded, not the value): CHI
  SQU CONTR (F8.3), OBS FR (F10.1), CHISQUARE (F16.6), its degrees of
  freedom (I4) -- TRAN's arithmetic is not replayed.
A differing INDEPENDENT field is a FINDING line, pinned in
INDEP_DIFFER (the host replay is not the 7030's arithmetic: bin edges,
NWL's FREQ, 8th-digit ties).  A differing ROUND-TRIP field, or any
literal text, is a FAIL: that is the routine.

ALSO CHECKED: synthetic cases the output does not reach (CARRY: a value
that rounds up to the next power of ten under E, F and I; negative I;
A10; a group repeat and the rescan from the last top-level group; "/"),
each against the string the conventions above give; three errors that
must fail loud through FLIBER ("P5", which has no list
field once P is read as a zero scale factor, 2026-12-24; a field too narrow; an
exponent past 99) and leave IOCS usable; $0-$14 unchanged across all
the calls.

GREEN RUN 2026-12-02: 0 checks failed.  The suite's line set takes
13,407,880 model steps (2 min) and agrees on 4954 independent and 100
round-trip fields.  --full takes 27,701,557 steps (4 min) and agrees on
14428 and 306.  The 41 pinned findings are in INDEP_DIFFER.

INJECTIONS, OBSERVED 2026-12-02 (O1-O7, all caught; the failure set of
each): decks/fortran_lib/README.md, "Injections, OBSERVED".

--sub OLD NEW replaces the one occurrence of OLD in the assembled source
in a temporary copy ("\\n" is a newline); --asm-only prints the source.
"""
import math
import os
import re
import subprocess
import sys
import tempfile
from decimal import Decimal as D, getcontext

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)

getcontext().prec = 60
LIBDIR = os.path.join(HERE, '..', 'decks', 'fortran_lib')
DECK = os.path.join(HERE, '..', 'decks', 'fortran', 'ad0646577_chitran')
FRAGMENTS = ['iocs_fmt.strap', 'iocs_out.strap']
MODULE = 'StretchFortranIocsOutTb'

# Independent fields that differ from the printed output: (output line,
# field index on the line from 0, printed, ours).  MEASURED 2026-12-02 on
# the full run.  Every one is the host replay, not the routine:
#  - FREQUENCY (F7.0) and its bar (A1): tests 1 and 4 bin four
#    observations (7.6, 11.4 twice, 22.8) differently in the 7030's
#    arithmetic and in IEEE double (decks/fortran/README.md), 28 fields;
#  - THEO FR (F10.3), the 12 cells where NWL's FREQ is not Phi
#    (check_fortran_lib.py CHITRAN_DIFFER), plus line 360's 8.0?7, a
#    cell that check skips for its illegible digit: 13 fields.
INDEP_DIFFER = [
    (33, 1, '4.', '5.'), (33, 6, '', 'X'), (34, 1, '8.', '7.'), (34, 9, 'X', ''),
    (37, 1, '10.', '8.'), (37, 10, 'X', ''), (37, 11, 'X', ''), (37, 69, '11.886', '11.887'),
    (38, 1, '18.', '20.'), (38, 20, '', 'X'), (38, 21, '', 'X'), (39, 69, '13.283', '13.284'),
    (49, 1, '3.', '2.'), (49, 4, 'X', ''), (50, 1, '2.', '3.'), (50, 4, '', 'X'),
    (51, 69, '11.710', '11.709'), (116, 69, '13.686', '13.685'), (143, 1, '1.', '2.'), (143, 3, '', 'X'),
    (144, 1, '3.', '2.'), (144, 4, 'X', ''), (151, 1, '12.', '10.'), (151, 12, 'X', ''),
    (151, 13, 'X', ''), (151, 69, '12.374', '12.375'), (152, 1, '14.', '16.'), (152, 16, '', 'X'),
    (152, 17, '', 'X'), (175, 1, '3.', '2.'), (175, 4, 'X', ''), (176, 1, '2.', '3.'),
    (176, 4, '', 'X'), (225, 69, '12.322', '12.323'), (226, 69, '10.802', '10.803'), (232, 69, '10.137', '10.136'),
    (252, 69, '9.782', '9.783'), (256, 69, '10.619', '10.620'), (302, 69, '12.991', '12.992'), (336, 69, '10.498', '10.499'),
    (360, 69, '8.0?7', '8.086'),
]
# The suite runs every line except the tables of tests 2, 3 and 5-8
# (their 65A1 bar charts are 85% of the model's steps); --full runs all.
SUITE_TABLES = (1, 4)


# ---------------------------------------------------------------------
# A8 text, FORTRAN words
# ---------------------------------------------------------------------
def a8_codes():
    import charsets
    return charsets.A


def a8word(text):
    A = a8_codes()
    text = text.ljust(8)[:8]
    w = 0
    for c in text:
        w = (w << 8) | A[c]
    return w


def a8_words(text):
    text = text + ' ' * (-len(text) % 8)
    return [a8word(text[i:i + 8]) for i in range(0, len(text), 8)]


def fword(v):
    """A normalized 7030 floating word for Decimal v, rounded to nearest."""
    v = D(v)
    if v == 0:
        return 0
    neg = v < 0
    a = abs(v)
    e = 0
    while a >= 1:
        a /= 2
        e += 1
    while a < D('0.5'):
        a *= 2
        e -= 1
    f = int((a * (1 << 48)).to_integral_value())
    if f == 1 << 48:
        f >>= 1
        e += 1
    return ((abs(e) & 0x3FF) << 53) | ((1 << 52) if e < 0 else 0) | (f << 4) | (8 if neg else 0)


def iword(n):
    """A FORTRAN integer: unnormalized, exponent 38, the integer ending at
    bit 49 (C22-6751 p.24)."""
    return (38 << 53) | (abs(n) << 14) | (8 if n < 0 else 0)


# ---------------------------------------------------------------------
# FORMATs from the cards, and a host model of the scan (C22-6751 p.12)
# ---------------------------------------------------------------------
def statements(first, last):
    """{label: statement text} for card lines first..last (1-based), the
    text columns 7-72 of a statement and its continuations, padded."""
    cards = open(DECK + '.cards').read().split('\n')
    out = {}
    cur = None
    for ln in cards[first - 1:last]:
        if not ln or ln[0] in 'CTB':
            continue
        ln = ln.ljust(72)[:72]
        if ln[5] not in ' 0':
            out[cur] += ln[6:]
            continue
        cur = ln[:5].strip() or None
        if cur is not None and cur in out:
            raise SystemExit('label %s twice in lines %d-%d' % (cur, first, last))
        out.setdefault(cur, '')
        out[cur] = ln[6:]
    out.pop(None, None)
    return out


def format_text(stmt):
    """The FORMAT's text from "(" to its matching ")" (H text skipped)."""
    s = stmt.replace(' ', '', 0)
    m = re.match(r'^\s*FORMAT\s*', s)
    assert m, stmt
    body = s[m.end():]
    end = fmt_scan(body)[1]
    return body[:end]


def fmt_scan(fmt):
    """Tokens of a FORMAT and the index after its closing parenthesis."""
    toks = []
    i = 0
    depth = 0
    n = len(fmt)
    while i < n:
        c = fmt[i]
        if c in ' ,':
            i += 1
            continue
        start = i
        num = None
        if c.isdigit():
            j = i
            while j < n and (fmt[j].isdigit() or fmt[j] == ' '):
                j += 1
            num = int(fmt[i:j].replace(' ', ''))
            i = j
            c = fmt[i]
        if c == 'H':
            toks.append(('H', fmt[i + 1:i + 1 + num]))
            assert len(toks[-1][1]) == num, (fmt, num)
            i += 1 + num
        elif c == 'X':
            toks.append(('X', num))
            i += 1
        elif c == '(':
            depth += 1
            toks.append(('(', num or 1, start))
            i += 1
        elif c == ')':
            depth -= 1
            toks.append((')',))
            i += 1
            if depth == 0:
                return toks, i
        elif c == '/':
            toks.append(('/',))
            i += 1
        elif c in 'EFIA':
            j = i + 1
            while j < n and (fmt[j].isdigit() or fmt[j] == ' '):
                j += 1
            w = int(fmt[i + 1:j].replace(' ', ''))
            d = 0
            if c in 'EF':
                assert fmt[j] == '.', fmt
                k = j + 1
                while k < n and (fmt[k].isdigit() or fmt[k] == ' '):
                    k += 1
                d = int(fmt[j + 1:k].replace(' ', '')) % 14
                j = k
            toks.append(('F', c, w, d, num or 1))
            i = j
        else:
            raise ValueError('FORMAT %r: %r at %d' % (fmt, c, i))
    raise ValueError('FORMAT %r: no closing parenthesis' % fmt)


def fmt_layout(fmt, nitems):
    """The records an output statement with nitems list items makes:
    each a list of ('t', text) / ('x', n) / ('f', code, w, d).  The scan
    of iocs_fmt.strap, on the host: groups (two levels), the rescan from
    the last top-level group, the end at a list field or the closing
    parenthesis when no items remain."""
    toks, _ = fmt_scan(fmt)
    # match parentheses
    stack, match = [], {}
    for k, t in enumerate(toks):
        if t[0] == '(':
            stack.append(k)
        elif t[0] == ')':
            match[k] = stack.pop()
    recs = [[]]
    left = nitems
    k = 1
    rescan = 1
    counts = {}
    seen = False
    while True:
        t = toks[k]
        if t[0] == 'H':
            recs[-1].append(('t', t[1]))
        elif t[0] == 'X':
            recs[-1].append(('x', t[1]))
        elif t[0] == '/':
            recs.append([])
        elif t[0] == '(':
            counts[k] = t[1]
            if sum(1 for o in match.values() if o < k and match_close(match, o) > k) == 1:
                rescan = k
        elif t[0] == ')':
            o = match[k]
            if o == 0:
                if left == 0:
                    return recs
                assert seen, fmt
                seen = False
                recs.append([])
                k = rescan
                continue
            counts[o] -= 1
            if counts[o] > 0:
                k = o + 1
                continue
        else:
            for _ in range(t[4]):
                if left == 0:
                    return recs
                recs[-1].append(('f', t[1], t[2], t[3]))
                left -= 1
                seen = True
        k += 1


def match_close(match, o):
    return [c for c, op in match.items() if op == o][0]


def slice_fields(rec, line):
    """The printed strings of the list fields of one record."""
    line = line.ljust(133)
    col = 0
    out = []
    for seg in rec:
        if seg[0] == 't':
            col += len(seg[1])
        elif seg[0] == 'x':
            col += seg[1]
        else:
            out.append((seg[1], seg[2], seg[3], line[col:col + seg[2]], col))
            col += seg[2]
    return out


def printed_value(code, s):
    """A printed field back to the value to feed in ("?" read as 0)."""
    s = s.replace('?', '0')
    if code == 'A':
        return ('A', s.ljust(8)[:8] if len(s) <= 8 else s[-8:])
    t = s.strip()
    if code == 'I':
        return ('I', int(t))
    if code == 'E':
        t = t.replace('E ', 'E+').replace('E-', 'E-')
    return ('R', D(t))


# ---------------------------------------------------------------------
# The host replay (independent values)
# ---------------------------------------------------------------------
def replay():
    """{test: dict(mean, sdev, range, max, min, delta, step[], ifreq[],
    scale, theo[], nobs, interv, intov, sample, igo)} in double precision,
    from the transcribed input (check_fortran_lib_chitran's reading)."""
    import check_fortran_lib_chitran as C
    samples, intovp, interp = C._samples()
    out = {}
    q = 0
    for igo, tf in ((1, lambda x: x), (2, math.log)):
        maxp = minp = None
        sum2p = 0.0
        nobsp = 0
        pooled = []
        for si, (vals, intov, inter) in enumerate(samples):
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
            pooled += [x - mean for x in ob]
            for interv in inter:
                q += 1
                out[q] = table(ob, mean, sdev, mx, mn, interv)
                out[q].update(nobs=n, intov=intov, sample=si + 1, igo=igo)
        sdev = math.sqrt(sum2p / (nobsp - len(samples)))
        for interv in interp:
            q += 1
            out[q] = table(pooled, 0.0, sdev, maxp, minp, interv)
            out[q].update(nobs=nobsp, intov=intovp, sample=0, igo=igo)
    for t, v in out.items():
        fr = [math.erfc(-x / math.sqrt(2)) / 2 for x in C.arguments()[t - 1][1]]
        v['theo'] = C.theo(t, fr)
    return out


def table(ob, mean, sdev, mx, mn, interv):
    delta = (mx - mn) / interv
    step = [mn + delta]
    for _ in range(2, interv + 1):
        step.append(step[-1] + delta)
    step[-1] = mx
    ifreq = [0.0] * (interv + 1)
    for x in ob:
        ifreq[int((x - mn) / delta)] += 1.0
    ifreq[interv - 1] += ifreq[interv]
    ifreq = ifreq[:interv]
    xam = max(ifreq)
    scale = xam / 65.0 if xam > 65.0 else 1.0
    return dict(mean=mean, sdev=sdev, range=mx - mn, max=mx, min=mn,
                delta=delta, step=step, ifreq=ifreq, scale=scale)


def tape_values():
    """[(sample, [x strings])]: the observations as punched on tape 4156."""
    import check_fortran_lib_chitran as C
    samples, _, _ = C._samples()
    raw = [l.rstrip('\n').ljust(80) for l in open(DECK + '.tape4156')]
    pos = 0
    out = []
    for vals, _, _ in samples:
        pos += 1
        texts = []
        while len(texts) < len(vals):
            nf = min(8, len(vals) - len(texts))
            texts += [raw[pos][10 * j:10 * j + 10].strip() for j in range(nf)]
            pos += 1
        out.append(texts)
    return out


def tape_idents():
    raw = [l.rstrip('\n').ljust(80) for l in open(DECK + '.tape4156')]
    return [raw[i] for i in range(len(raw)) if raw[i].startswith('SAMPLE')]


TDENT13 = ['TRANSFOR', 'MATION X', ' TO     ']
TADD = {1: 'X.      ', 2: 'LN X.   '}
TADD2_1 = '        '


# ---------------------------------------------------------------------
# The PRINTs that made each output line
# ---------------------------------------------------------------------
def prints(fmts):
    """[(format label, [items], [output line numbers], [field sources])]
    for every printed line, in order.  An item is ('R', Decimal) /
    ('I', int) / ('A', 8 chars) / ('W', word).  A source is 'I'
    (independent) or 'T' (round-trip) per list field."""
    lines = [l.rstrip('\n') for l in open(DECK + '.output')]
    rep = replay()
    tv = tape_values()
    idents = tape_idents()
    data = [l.rstrip('\n').ljust(80) for l in open(DECK + '.data')]
    poolid = data[2]
    out = []
    q = None
    row = 0
    theo_k = 0
    listing = None
    i = 0
    while i < len(lines):
        ln = lines[i]
        no = i + 1
        i += 1
        if ln.startswith('#PAGE'):
            continue

        def fields(label, n, text=ln):
            return slice_fields(fmt_layout(fmts[label], n)[0], text)
        if ln.startswith('1'):
            # PRINT 13, IDENT / POOLID: the next CHI SQUARE line says which
            nxt = [l for l in lines[i:i + 3] if l.startswith('0CHI')][0]
            qq = int(nxt[16:20])
            s = rep[qq]['sample']
            text = poolid if s == 0 else idents[s - 1].ljust(80)
            items = [('A', text[8 * k:8 * k + 8]) for k in range(10)]
            out.append(('13', items, [no], 'I' * 10))
        elif ln.startswith('0CHI SQUARE TEST'):
            q = int(ln[16:20])
            r = rep[q]
            # TDENT(4) = TADD(IGO), (5) = TADD2(IGO), (6) = TADD2(1): CHI
            # lines 103-108; TADD2(1) and TADD2(2) are blank (line 94)
            td = TDENT13 + [TADD[r['igo']], TADD2_1, TADD2_1]
            if 'POOLED' in ln:
                items = [('I', q), ('R', D(r['nobs'])), ('I', len(r['step']))]
                lab = '77'
            else:
                items = [('I', q), ('I', r['nobs']), ('I', len(r['step']))]
                lab = '7'
            items += [('A', t) for t in td]
            out.append((lab, items, [no], 'I' * 9))
            row = 0
            theo_k = 0
        elif ln.startswith(' THE DEGREES'):
            r = rep[q]
            out.append(('88', [('I', r['intov']), ('I', len(r['step']))], [no], 'II'))
        elif ln.startswith('0MEAN='):
            r = rep[q]
            out.append(('30', [('R', D(repr(r['mean']))), ('R', D(repr(r['sdev'])))], [no], 'II'))
        elif ln.startswith('0RANGE'):
            r = rep[q]
            out.append(('8', [('R', D(repr(r[k]))) for k in ('range', 'max', 'min', 'delta')], [no], 'IIII'))
        elif ln.startswith('0     UPPER BOUND'):
            out.append(('888', [], [no], ''))
        elif ln.startswith('0X REPRESENTS'):
            out.append(('694', [('R', D(repr(rep[q]['scale'])))], [no], 'I'))
        elif ln.startswith('0CHISQUARE'):
            f = fields('2039', 2)
            out.append(('2039', [printed_value(c, s) for c, w, d, s, col in f], [no], 'TT'))
        elif ln.startswith('0A LISTING'):
            k = int(ln[44:48])
            listing = (k, rep[q]['igo'], 0)
            out.append(('91', [('I', k)], [no, no + 1], 'I'))
            i += 1                                   # the "0" line: same PRINT
        elif re.match(r'^ +\d+\) ', ln):
            k, igo, done = listing
            lc = int(ln[1:6])
            xs = tv[k - 1][done:done + 8]
            listing = (k, igo, done + len(xs))
            vals = [D(x) if igo == 1 else D(x).ln() for x in xs]
            items = [('I', lc)] + [('R', v) for v in vals]
            out.append(('93', items, [no], 'I' * len(items)))
        elif re.match(r'^  .{15}  .{7}    I', ln):
            r = rep[q]
            nit = 70 if len(ln) > 100 else 67
            f = fields('2029', nit)
            step = r['step'][row]
            ifq = r['ifreq'][row]
            g = int(ifq / r['scale'] + .5)
            bar = 'X' * g + ' ' * (65 - g)
            items = [('R', D(repr(step))), ('R', D(repr(ifq)))]
            items += [('A', c + ' ' * 7) for c in bar]
            src = 'II' + 'I' * 65
            if nit == 70:
                items += [printed_value(c, s) for c, w, dd, s, col in f[67:69]]
                items.append(('R', D(repr(r['theo'][theo_k]))))
                theo_k += 1
                src += 'TTI'
            out.append(('2029', items, [no], src, q))
            row += 1
        else:
            raise SystemExit('output line %d not placed: %r' % (no, ln))
    return out


# Synthetic cases: (FORMAT text, items, expected lines).  The expected
# strings follow the conventions in the header (CARRY etc.).
SYNTH = [
    ('(1H ,E15.8,F8.3,I5)', [('R', D('.999999996')), ('R', D('9.9996')), ('R', D('-47.9'))],
     ['   .10000000E+01  10.000  -47']),
    ('(1H ,E15.8,E15.8,E15.8)', [('R', D('99999999.7')), ('R', D('.0999999996')), ('R', D('-1E-30'))],
     ['   .10000000E+09  .10000000E-00 -.10000000E-29']),
    ('(1H ,F6.2,F6.2,F6.0,I3,I3)', [('R', D('-.004')), ('R', D('.004')), ('R', D('.4')), ('I', 0), ('R', D('-0.7'))],
     ['   -.00  0.00    0.  0  0']),
    ('(1H0,A10,A3,2HXY,3X,1H/)', [('A', 'ABCDEFGH'), ('A', 'IJKLMNOP')],
     ['0  ABCDEFGHIJKXY   /']),
    ('(1H ,I2/1H1,2(I2,1H*)/(1H ,2I3))', [('I', k) for k in range(1, 9)],
     ['  1', '1 2* 3*', '   4  5', '   6  7', '   8']),
    ('(1HL,3HABC)', [], ['LABC']),
]
ERRORS = [('(1H ,P5)', [('R', D(1))]), ('(1H ,F3.1)', [('R', D('123.45'))]),
          ('(1H ,E15.8)', [('R', D('1E120'))])]


def build(fmts, plist):
    """The driver source and the metadata to read the capture back."""
    fmt_used = {}
    for lab, _, _, _ in plist:
        fmt_used[lab] = fmts[lab]
    for k, (f, _, _) in enumerate(SYNTH):
        fmt_used['S%d' % k] = f
    for k, (f, _) in enumerate(ERRORS):
        fmt_used['E%d' % k] = f
    items = []

    def item(it):
        kind, v = it
        if kind == 'R':
            items.append(fword(v))
        elif kind == 'I':
            items.append(iword(v))
        else:
            items.append(a8word(v))
        return 'ITM+%d.0' % (len(items) - 1)
    L = ['! check_fortran_iocs_out.py driver (SCAFFOLD)', '        SLC, 1000.0']
    L += ['START   LX, $0, XIN'] + ['        LX, $%d, XIN+%d.0' % (r, r) for r in range(1, 15)]

    def call(tv, a1):
        return ['        CNOP', '        LVI, $15, $+1.0', '        B, TV' + tv,
                '        VF, %s; VF, 0' % a1]

    def stmt(lab, its):
        out = call('IOWS', 'FMT' + lab)
        for it in its:
            out += call('IOWI', item(it))
        out += call('IOWE', '0')
        return out
    for lab, its, _, _ in plist:
        L += stmt(lab, its)
    for k, (f, its, _) in enumerate(SYNTH):
        L += stmt('S%d' % k, its)
    for k, (f, its) in enumerate(ERRORS):
        L += stmt('E%d' % k, its)[:-4]          # no IOWE: the error ends it
        L += stmt('S0', SYNTH[0][1])            # IOCS still works after it
    L += ['        SX, $0, XOUT'] + ['        SX, $%d, XOUT+%d.0' % (r, r) for r in range(1, 15)]
    L += ['HALT    BEW, $']
    L += ['FLIBER  SX, $14, ERS14              !SCAFFOLD error exit: count it',
          '        LX, $14, ERRN',
          '        V+I, $14, 1',
          '        SX, $14, ERRN',
          '        LX, $14, ERS14',
          '        B, 1.0($15)',
          'FIOGET  B, FLIBER                   !SCAFFOLD: no input here',
          'FIOPUT  SX, $13, PUTS13             !SCAFFOLD printer: capture the line',
          '        SX, $14, PUTS14',
          '        LV, $13, 0.0($15)',
          '        LX, $14, CAPX']
    for k in range(17):
        L += ['        L(BU,64), %d.0($13)' % k, '        ST(BU,64), %d.0($14)' % k]
    L += ['        V+I, $14, 17.0', '        SX, $14, CAPX', '        LX, $13, PUTS13',
          '        LX, $14, PUTS14', '        B, 1.0($15)']
    for name in ('IOWS', 'IOWI', 'IOWE'):
        L += ['        CNOP', 'TV%-6sB, %s' % (name, name), '        NOP']
    D_ = []
    D_ += ['XIN     XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r) for r in range(1)]
    D_ += ['        XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r) for r in range(1, 15)]
    D_ += ['XOUT    DD(BU,64), 0', '        DR(N), (14)']
    D_ += ['ERRN    XW, 0, 0, 0', 'ERS14   DD(BU,64), 0', 'PUTS13  DD(BU,64), 0',
           'PUTS14  DD(BU,64), 0', 'CAPX    XW, CAP, 0, 0']
    for lab, f in fmt_used.items():
        ws = a8_words(f)
        D_ += ['%-7s DD(BU,64,8), (8)%022o' % ('FMT' + lab if k == 0 else '', w)
               for k, w in enumerate(ws)]
    D_ += ['%-7s DD(BU,64,8), (8)%022o' % ('ITM' if k == 0 else '', w) for k, w in enumerate(items)]
    D_ += ['CAP     DD(BU,64), 0']
    return L, D_


def decode_line(words):
    A = a8_codes()
    inv = {v: k for k, v in A.items()}
    bs = []
    for w in words:
        bs += [(w >> (56 - 8 * k)) & 0xFF for k in range(8)]
    # byte 0 holds $SPR's code: Single "-" is the blank, Double "J" the 0,
    # Restore "1" itself; an untranslated blank or 0 reads as "~"
    cc = {0o40: ' ', 0o41: '0', 0o20: '~', 0o12: '~'}.get(bs[0], inv.get(bs[0], '~'))
    return cc + ''.join(inv.get(b, '~') for b in bs[1:133])


def main():
    args = sys.argv[1:]
    subs = []
    while '--sub' in args:
        i = args.index('--sub')
        subs.append((args[i + 1].replace('\\n', '\n'), args[i + 2].replace('\\n', '\n')))
        del args[i:i + 3]
    from strap_asm import assemble
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    st = statements(77, 259)                  # SUBROUTINE CHI
    st.update({k: v for k, v in statements(342, 361).items()     # PRINT1
               if k in ('91', '93')})
    fmts = {}
    for lab, s in st.items():
        if s.lstrip().startswith('FORMAT'):
            fmts[lab] = format_text(s)
    for lab in ('13', '7', '77', '88', '30', '8', '888', '2029', '694', '2050', '2039', '91', '93'):
        rest = st[lab][st[lab].index(fmts[lab]) + len(fmts[lab]):]
        check(lab in fmts and rest.strip() == '',
              'FORMAT %s parses to its last character (H counts across cards): %s'
              % (lab, fmts.get(lab)))
    plist = prints(fmts)
    full = '--full' in args
    plist = [p[:4] for p in plist if full or p[0] != '2029' or p[4] in SUITE_TABLES]
    lines_in = {no for p in plist for no in p[2]}
    src = '\n'.join(build(fmts, plist)[0]) + '\n'
    for fr in FRAGMENTS:
        src += '\n! ---- decks/fortran_lib/%s ----\n' % fr
        src += open(os.path.join(LIBDIR, fr)).read()
    src += '\n' + '\n'.join(build(fmts, plist)[1]) + '\n        END, START\n'
    for old, new in subs:
        if src.count(old) != 1:
            raise SystemExit('--sub: %r occurs %d times, need exactly 1' % (old, src.count(old)))
        src = src.replace(old, new)
        print('INJECTED: %r -> %r' % (old, new))
    if '--asm-only' in args:
        print(src)
        return 0
    prog = assemble(src)
    sym = prog.symtab
    nlines = sum(len(p[2]) for p in plist) + sum(len(s[2]) for s in SYNTH) \
        + len(ERRORS) * len(SYNTH[0][2])
    cap = sym['CAP'] // 64
    first = sym['XIN'] // 64
    last = cap + 17 * nlines + 1
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, 'iocs_out_driver.strap')
        with open(deck, 'w') as f:
            f.write(src)
        env = dict(os.environ, STRETCH_HALT_REPORT='1')
        r = subprocess.run(['./run_program.sh', deck, MODULE,
                            'PC=%d' % (sym['HALT'] // 32),
                            'DUMP=%d,%d' % (first, last - first),
                            'STEPS=60000000',
                            'FASTLOAD=' + os.path.join(tmp, MODULE + '.hex')],
                           cwd=HERE, capture_output=True, text=True, env=env)
    shown = [ln for ln in r.stdout.splitlines()
             if ln.startswith(('PASS', 'FAIL', 'ALL TESTS', 'StretchCore'))]
    print('\n'.join(shown))
    m = re.search(r'^HALTREPORT cycles=(\d+)', r.stdout, re.M)
    print('STEPS %s (model steps to HALT)' % (m.group(1) if m else '?'))
    check(r.returncode == 0 and any(ln.startswith('ALL TESTS PASSED') for ln in shown),
          'run_program.sh: halted at HALT (PC %d)' % (sym['HALT'] // 32))
    dump = {int(a): int(v, 16) for a, v in
            re.findall(r'^MEMDUMP (\d+) ([0-9a-f]{16})$', r.stdout, re.M)}
    if len(dump) != last - first:
        print(r.stdout[-3000:], r.stderr[-3000:])
        check(False, 'the dump holds %d of %d words' % (len(dump), last - first))
        print('FAILED')
        return 1
    img = prog.words
    for reg in range(15):
        check(dump[sym['XOUT'] // 64 + reg] == img[first + reg],
              'REGS $%d unchanged across the IOCS calls' % reg)
    check(dump[sym['CAPX'] // 64] >> 40 == (cap + 17 * nlines) * 64,
          'FIOPUT was called %d times' % nlines)
    check((dump[sym['ERRN'] // 64] >> 40) == len(ERRORS) * 32,
          'FLIBER reached %d times (P, F3.1 of 123.45, E of 1E120): got %d'
          % (len(ERRORS), (dump[sym['ERRN'] // 64] >> 40) // 32))
    got = [decode_line([dump[cap + 17 * k + j] for j in range(17)]).rstrip()
           for k in range(nlines)]
    out = [l.rstrip('\n') for l in open(DECK + '.output')]
    k = 0
    differ = []
    nfield = {'I': 0, 'T': 0}
    for lab, its, nos, srcs in plist:
        recs = fmt_layout(fmts[lab], len(its))
        for j, no in enumerate(nos):
            want = out[no - 1].rstrip()
            ours = got[k]
            k += 1
            ok = len(ours) == len(want) and all(p in ('?', o) for p, o in zip(want, ours))
            if ok:
                for s in srcs if j == 0 else '':
                    nfield[s] += 1
                continue
            # field by field: which differ, and are they independent?
            fw = slice_fields(recs[j], want)
            fo = slice_fields(recs[j], ours)
            lit_ok = True
            mask = [' '] * 133
            for (c, w, d, s, col) in fw:
                for x in range(col, col + w):
                    mask[x] = 'f'
            for x, (p, o) in enumerate(zip(want.ljust(133), ours.ljust(133))):
                if mask[x] == ' ' and p not in ('?', o):
                    lit_ok = False
            check(lit_ok, 'output line %d, the text outside the fields: printed %r, ours %r'
                  % (no, want, ours))
            for n, ((c, w, d, s, col), (_, _, _, so, _)) in enumerate(zip(fw, fo)):
                same = all(p in ('?', o) for p, o in zip(s, so))
                if same:
                    nfield[srcs[n]] += 1
                elif srcs[n] == 'I':
                    differ.append((no, n, s.strip(), so.strip()))
                    print('FINDING output line %d field %d (%s%d.%d, independent): printed %r, ours %r'
                          % (no, n + 1, c, w, d, s.strip(), so.strip()))
                else:
                    check(False, 'output line %d field %d (%s%d.%d, round-trip): printed %r, ours %r'
                          % (no, n + 1, c, w, d, s.strip(), so.strip()))
    print('FIELDS AGREEING: %d independent, %d round-trip' % (nfield['I'], nfield['T']))
    check(k == sum(len(p[2]) for p in plist), 'all %d output lines compared' % k)
    pinned = [d for d in INDEP_DIFFER if d[0] in lines_in]
    check(differ == pinned, 'the independent fields that differ are the pinned %d (of %d): %s'
          % (len(pinned), len(INDEP_DIFFER), differ if differ != pinned else ''))
    for f, its, want in SYNTH:
        for wl in want:
            check(got[k] == wl.rstrip(), 'synthetic %s: %r, want %r' % (f, got[k], wl))
            k += 1
    for f, its in ERRORS:
        for wl in SYNTH[0][2]:
            check(got[k] == wl.rstrip(), 'after the error %s, IOCS prints %r, want %r'
                  % (f, got[k], wl))
            k += 1
    print('check_fortran_iocs_out: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
