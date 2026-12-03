#!/usr/bin/env python3
"""check_fortran_lib.py [--sub OLD NEW]... -- the FORTRAN IV runtime
library routines CHITRAN calls, run on the model under a driver that calls
them by the 7030 FORTRAN convention.  Plan: docs/reading_notes/
fortran_bss_plan.md R3 (R3a is the convention ruling) and "Next" item N2.

THE DECK.  The driver below (SCAFFOLD, generated here) and the library
fragments in ../decks/fortran_lib/ (alog, atan, freq, bool) are assembled
as one program by strap_asm and run once through run_program.sh, with a
DUMP of the data region.  Nothing is written to the repository.

THE CALLS.  Every library call is the one C22-6751 and AD0642331 print,
through a transfer-vector word as MCP's loader leaves it (B,entry;NOP,
fortran_bss_plan.md l.687):
    CNOP
    LVI,$15,$+1.0          (even k: AD0642331 printed p.58, App. C p.34)
 or SIC,$X15               (odd k:  C22-6751 printed p.31, "must be")
    B,TVname
    VF,ARG+k; VF,a2        (a2 = a1 for even k, p.31; 0 for odd k, p.59)
    ST(U),RES+k            (the caller stores the $L result, p.32)
Before the first call $0-$14 are loaded with sentinel index words; after
the last they are stored and must be unchanged ("Restoring any altered
index register", p.32).  FLIBER, the library's error exit (under MCP the
bad stop, B,$MCP / ,$ABEOJ, p.23), is SCAFFOLD here: it puts the marker
ERRMK in $L and returns, so an error case is one row of the table.
SQRT is not called: C22-6751 p.15 Fig. 2 makes it an open (in-line)
function, so the driver compiles it in line as L(N), x / SRT(N), $L.

THE CONVENTION CASES (R3a), each a probe routine that stores $X15 at
entry and returns B,1.0($15), $15 loaded first with the sentinel XW,
100.31, 12345, 54321 (value bits 19-23 all ones):
  CV0  CNOP; LVI,$15,$+1.0; B,TV   $X15 = value of the arg word, the whole
                                    value field written (bits 18-23 zero),
                                    count and refill untouched (printed
                                    p.24 of the Reference Manual)
  CV1  CNOP; SIC,$X15; B,TV        the same value 0-18; SIC's store is 19
                                    bits, so 19-23 keep the sentinel's
                                    ones (OBSERVED; see R3a)
  CV2  SIC at a half word          $X15 = B's half word + .32, i.e. the
                                    half word after the branch: the pair
                                    must start on a full word, or
                                    B,n.0($X15) lands mid-word.  The probe
                                    returns to that half word + 1.0, where
                                    the driver continues.

THE ORACLES.
  SQRT  Decimal sqrt of the argument word as assembled; within 1 unit of
        the 48-bit fraction (Reference Manual printed p.94, STORE ROOT:
        "the square root of the 48- or 49-bit fraction is obtained", a
        48-bit result).  Printed: CHITRAN's 8 STANDARD DEVIATIONs (CHI:
        SDEV = SQRT(SUM2/(N-1)), the argument host-computed from its
        input), as E14.8 rounded.
  ALOG  Decimal ln; within 4 units of max(|(E - 1/2) ln2|, |ln(F sqrt2)|),
        problem_4_10's measure (the two parts cancel near 1).  x <= 0:
        ERRMK, bit for bit.  Printed: CHITRAN's two LN X listings (PRINT1
        after T2 = ALOG(X), 8E15.8), every readable cell = the model's
        ALOG of the tape value rounded to 8 digits (pinned LN_*).
  ATAN  math.atan (double, about 1/32 of a 48-bit unit); within 4 units of
        the result.
  FREQ  math.erfc: Phi(x) = erfc(-x/sqrt2)/2; within 32 units of 2**-49
        (absolute: Phi = 1/2 + phi S, so a unit of the 1/2 is the floor;
        S's truncated sum of up to ~140 terms adds the rest: 23 units
        measured worst, at x = -8.9, where the result is -4.1E-14, a
        NEGATIVE probability from the cancellation freq.strap describes).
        Kolmogorov, AD0665291 PDF p.30 (printed p.24), run 1, read in the
        ink: the 18 printed U(J) are the arguments, the printed F(J) the
        oracle to 2.5E-6 (NWL's FREQ is not Phi to working precision; see
        freq.strap).  Each printed F is checked first against the page's
        own two difference columns, F(J)-S(J-1) and F(J)-S(J), which
        print it to 13 digits.  Every per-point difference is printed as
        a FINDING line.
  BOOL  The caller's ST(U) of the result equals the argument word, all 64
        bits.  Arguments: CHITRAN's 8H literals (deck lines 88-97 of
        decks/fortran/ad0646577_chitran.cards) in the A8 code (strap/
        charsets.py A, 8 bits a character), and three words of extreme
        bits.  The printed heading: FORMAT 7, ...2A8,A4,3A8 (lines 175-
        176) over TDENT(1..6) must read "TRANSFORMATION X TO X." for IGO
        = 1 and "... TO LN X." for IGO = 2, as the output prints (decks/
        fortran/ad0646577_chitran.output lines 3 and 184).
  REGS  $0-$14 stored after the last call equal the sentinels.
  CONV  CV0-CV2 above, bit for bit; the run halts at HALT.

GREEN RUN, 2026-12-02: 545 PASS lines, no FAIL.  Worst errors: SQRT
0.91 units, ALOG 3.00, ATAN 1.62, FREQ 23 units of 2**-49; CHITRAN's
THEO FR 131 of 143 readable cells, the 12 others pinned (CHITRAN_DIFFER);
its 8 STANDARD DEVIATIONs and 273 of 273 readable LN X listing cells
(ALOG rounded to 8 digits; truncated, 147) as printed.  ATAN has no
printed value: the run held used transformations 1 and 2 only.

INJECTIONS, OBSERVED 2026-12-02 (1-10 a --sub on the temporary deck, so
no file is touched; 11 a sed on this file and its exact inverse).  FAIL
lines counted, the closing FAILED line included:
 1 ALOG's q as printed in C22-6578 (1/1.41421356205080)   142: the 140
   positive ALOG cases (incl. the 125 tape values) and the LN X listing
   (270 of 273; cells 2, 7, 23 differ), nothing else
 2 ALOG without "LX, $1, ALSV1" before its return           2: REGS $1
 3 ATAN's pi/6 + 3E-14                                      9: the 8 ATAN
   cases that take the pi/6 reduction (.268 .. 3.73), nothing else
 4 FREQ's -1/2 as -.5001                                  247: 237 FREQ
   lines (223 against Phi, all but 0, 1E-3, 9.5, -12; 14 Kolmogorov F(J),
   the 4 nearest u = 0 surviving the 2.5E-6), 8 CHITRAN tests and the
   pinned 131/143 (37 agree)
 5 FREQ's 1/sqrt(2 pi) + 1E-14 (2.5E-14 relative)        SURVIVED: under
   the 32-unit bound, the floor of the FREQ check
10 FREQ's 1/sqrt(2 pi) + 1E-12                            218: 217 FREQ
   cases against Phi, nothing else (brackets 5)
 6 BOOL by L(U) for LWF(U)                                 14: the 11
   literals whose last character's low 3 bits are not 0, and the two
   extreme words with flag bits; the headings pass (X. and LN X. end in
   blanks)
 7 BOOL reading a2 (LV, $1, 0.32($15)) for a1              17: the 14
   odd-k calls (a2 = 0, AD0642331's form) and both headings
 8 SQRT of the wrong word for CHITRAN test 3 (QSQA+12)      3: that SQRT
   case and test 3's STANDARD DEVIATION
 9 the LVI probe as LVI,$15,$+2.0                           3: CONV CV0
   (1010.0) and CV1 (1012.0, bits 19-23 now 0: PRB0's B,1.0($15) skipped
   the next LX,$15,X15S); CV2 passes
11 Kolmogorov F(J=15) .809086423934 -> .809086433934        2: that row's
   difference-column check; the model's FREQ still within 2.5E-6 of it

--sub OLD NEW replaces the one occurrence of OLD in the assembled source
(driver plus fragments) in a temporary copy; the files are never written
("\\n" in OLD or NEW is a newline).  --asm-only prints that source and
stops.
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
from verify_problem_4_fp import fp_value, units   # noqa: E402

getcontext().prec = 60
LIBDIR = os.path.join(HERE, '..', 'decks', 'fortran_lib')
FRAGMENTS = ['alog.strap', 'atan.strap', 'freq.strap', 'bool.strap']
MODULE = 'StretchFortranLibTb'
LN2 = D(2).ln()
SQRT2 = D(2).sqrt()
ERRMK = 0xE0E0E0E0E0E0E0E5

SQRT_ARGS = ['2', '3', '.5', '1E-10', '12345.678', '4', '24.7', '1E300',
             '.15']
ALOG_ARGS = ['12.945333', '24.7', '5.7', '1', '2', '.5', '.75', '3',
             '2.5', '.001', '1E6', '1E-300', '1.0000001', '13.945333',
             '2.6347', '0', '-1']
ATAN_ARGS = ['0', '1E-20', '.1', '.2679', '.268', '.5', '1', '-1', '2',
             '10', '1E10', '-3', '.57735026918962576', '-.0001',
             '3.7320508075688772', '1.7320508', '-25.3']
FREQ_ARGS = ['0', '.5', '-.5', '1', '-1', '1.96', '-1.96', '2.5', '3',
             '-3', '4.5', '-6', '8.9', '-8.9', '9.5', '-12', '.001']
# Kolmogorov, AD0665291 PDF p.30 (printed p.24), run 1: U(J), F(J) as
# printed (12 digits), and the two difference columns F(J)-S(J-1),
# F(J)-S(J) (13 digits; S(0) = 0), with S(J) as printed.
KOLMO = [
    # U(J)              F(J)             S(J)  |F-S(J-1)|       |F-S(J)|
    ('-.67133468619', '.251005376963', '.05', '.2510053769633', '.2010053769633'),
    ('-.66136128324', '.254191995335', '.10', '.2041919953354', '.1541919953354'),
    ('-.65886793250', '.254991951900', '.15', '.1549919519005', '.1049919519005'),
    ('-.65388123103', '.256595807833', '.25', '.1065958078329', '.0065958078329'),
    ('-.65138788029', '.257399701526', '.30', '.0073997015265', '.0426002984735'),
    ('-.64390782808', '.259819211035', '.35', '.0401807889647', '.0901807889647'),
    ('-.62894772365', '.264693193728', '.40', '.0853068062717', '.1353068062717'),
    ('-.62146767143', '.267147504709', '.45', '.1328524952909', '.1828524952909'),
    ('-.59154746258', '.277078242255', '.50', '.1729217577448', '.2229217577448'),
    ('-.54417379856', '.293162163623', '.55', '.2068378363766', '.2568378363766'),
    ('-.35717249321', '.360481896148', '.60', '.1895181038518', '.2395181038518'),
    ('-.02306349433', '.490799882937', '.65', '.1092001170631', None),
    ('.14149765438', '.556261363036', '.70', '.0937386369638', None),
    ('.25619178832', '.601098282164', '.80', '.0989017178364', None),
    ('.87454277134', '.809086423934', '.85', '.0090864239343', None),
    ('1.17873156137', '.880745227933', '.90', '.0307452279333', '.0192547720667'),
    ('1.52281396320', '.936095490092', '.95', '.0360954900925', '.0139045099075'),
    ('3.13102518918', '.999128962704', '1.0', '.0491289627045', '.0008710372955'),
]
# The F(J)-S(J) cells of J = 12..15 are faint in the scan (the last
# digits of 12, 14 and 15 and the middle of 13 are not legible); they
# are not used.  The F(J)-S(J-1) column is legible for all 18.

# CHITRAN's 8H literals: deck lines 88-97.  TADD(1..11), TADD2(1..11).
TADD = ['X.      ', 'LN X.   ', 'LN(LN(X)', 'LN(1+X).', 'LN(1+LN(',
        'SQRT(X).', '1/X.    ', '1/(1+X).', 'ARCSIN(X', '2*ARCSIN',
        'ARCSIN( ']
TADD2 = ['        ', '        ', ').      ', '        ', '1+X)).  ',
         '        ', '        ', '        ', ').      ', '(SQRT(X)',
         'SQRT(X))']
# The THEO FR cells (test, group) where Phi, rounded to three decimals, is
# not the printed value: NWL's FREQ differs from Phi by up to 2.2E-6
# (freq.strap).  Measured with Phi on the host and the model's FREQ alike.
CHITRAN_DIFFER = [(1, 6), (1, 8), (1, 15), (3, 1), (4, 10), (5, 10), (5, 11),
                  (5, 15), (6, 7), (6, 11), (7, 5), (8, 10)]
# CHITRAN's LN X listings (275 cells, 2 with an illegible digit): every
# readable cell is ALOG rounded (not truncated) to 8 digits.  MEASURED.
LN_AGREE, LN_CELLS, LN_DIFFER = 273, 273, []
TDENT13 = ['TRANSFOR', 'MATION X', ' TO     ']
PLUS = '.       '
BOOL_EXTRA = [0xFFFFFFFFFFFFFFFF, 0x8000000000000007, 0]


def chitran_args():
    """FREQ's arguments in CHITRAN's run, test by test (check_fortran_lib_chitran.py)."""
    import check_fortran_lib_chitran
    return check_fortran_lib_chitran.arguments()


def sqrt_args():
    """SQRT_ARGS, then CHITRAN's 8 SDEV arguments SUM2/(N-1) (host-computed
    from its input, check_fortran_lib_chitran.variances())."""
    import check_fortran_lib_chitran
    return SQRT_ARGS + ['%.17f' % v for _, v in check_fortran_lib_chitran.variances()]


def alog_args():
    """ALOG_ARGS, then every distinct observation of CHITRAN's samples as
    punched on tape 4156 (the LN X listings print ALOG of each)."""
    import check_fortran_lib_chitran
    seen = []
    for x, _ in check_fortran_lib_chitran.ln_listing():
        if x not in seen:
            seen.append(x)
    return ALOG_ARGS + seen


def e15_8(v):
    """FORTRAN's .dddddddd and decimal exponent for v, rounded half up."""
    from decimal import ROUND_HALF_UP
    if v == 0:
        return '00000000', 0
    e = v.copy_abs().adjusted() + 1
    m = (v.copy_abs().scaleb(-e)).quantize(D('1E-8'), rounding=ROUND_HALF_UP)
    if m >= 1:
        e += 1
        m = (v.copy_abs().scaleb(-e)).quantize(D('1E-8'), rounding=ROUND_HALF_UP)
    return ('%.8f' % m)[2:], e


def printed_match(v, text):
    """v's E15.8 form against a printed '.ddddddddE+nn' ('?' illegible)."""
    m = re.match(r'^(-?)\.([0-9?]{8})E([-+ ])([0-9?]{2})$', text)
    if not m:
        return False
    digits, e = e15_8(v)
    if (m.group(1) == '-') != (v < 0):
        return False
    if not all(p in ('?', d) for p, d in zip(m.group(2), digits)):
        return False
    pe = m.group(3) + m.group(4)
    return '?' in pe or int(pe.replace(' ', '+')) == e


def freq_args():
    out = FREQ_ARGS + [u for u, *_ in KOLMO]
    for _, a in chitran_args():
        out += ['%.17f' % x for x in a]
    return out


def a8(text):
    import charsets
    assert len(text) == 8
    w = 0
    for c in text:
        w = (w << 8) | charsets.A[c]
    return w


def a8_text(w):
    import charsets
    inv = {v: k for k, v in charsets.A.items()}
    return ''.join(inv.get((w >> (56 - 8 * i)) & 0xFF, '?') for i in range(8))


def call(name, arg, k):
    """One call, even k by LVI and a2 = a1, odd k by SIC and a2 = 0."""
    a2 = arg if k % 2 == 0 else '0'
    link = 'LVI, $15, $+1.0' if k % 2 == 0 else 'SIC, $X15'
    return ['        CNOP', '        ' + link, '        B, TV' + name,
            '        VF, %s; VF, %s' % (arg, a2)]


def driver(bool_words):
    L = ['! check_fortran_lib.py driver (SCAFFOLD)', '        SLC, 1000.0']
    L += ['START   LX, $0, XIN'] + ['        LX, $%d, XIN+%d.0' % (r, r)
                                     for r in range(1, 15)]
    # convention cases
    L += ['        LX, $15, X15S', '        CNOP', '        LVI, $15, $+1.0',
          '        B, TVPRB0', '        VF, CV0; VF, CV0']
    L += ['        LX, $15, X15S', '        CNOP', '        SIC, $X15',
          '        B, TVPRB1', '        VF, CV1; VF, 0']
    L += ['        LX, $15, X15S', '        CNOP', '        NOP',
          '        SIC, $X15', '        B, TVPRB2', '        VF, CV2',
          '        B, MISBAD', '        NOP']
    # SQRT in line (p.15 Fig. 2: an open function)
    for k in range(len(sqrt_args())):
        L += ['        L(N), QSQA+%d.0' % k, '        SRT(N), $L',
              '        ST(U), QSQR+%d.0' % k]
    for name, n in (('ALOG', len(alog_args())), ('ATAN', len(ATAN_ARGS)),
                    ('FREQ', len(freq_args())),
                    ('BOOL', len(bool_words))):
        tag = 'Q' + name[:2]
        for k in range(n):
            L += call(name, '%sA+%d.0' % (tag, k), k)
            L += ['        ST(U), %sR+%d.0' % (tag, k)]
    L += ['        SX, $0, XOUT'] + ['        SX, $%d, XOUT+%d.0' % (r, r)
                                     for r in range(1, 15)]
    L += ['HALT    BEW, $', 'MISBAD  BEW, $']
    L += ['FLIBER  LWF(U), ERRMK                 !SCAFFOLD error exit',
          '        B, 1.0($15)']
    for p in range(3):
        L += ['PRB%d    SX, $15, CV%d' % (p, p), '        B, 1.0($15)']
    for name in ('PRB0', 'PRB1', 'PRB2', 'ALOG', 'ATAN', 'FREQ', 'BOOL'):
        L += ['        CNOP', 'TV%-6sB, %s' % (name, name), '        NOP']
    return L


def data(bool_words):
    L = ['        SLC, 8000.0']
    L += ['XIN     XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r)
          for r in range(1)]
    L += ['        XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r)
          for r in range(1, 16)]
    L += ['XOUT    DD(BU,64), 0', '        DR(N), (15)']
    L += ['X15S    XW, 100.31, 12345, 54321']
    L += ['CV0     DD(BU,64), 0', 'CV1     DD(BU,64), 0', 'CV2     DD(BU,64), 0']
    L += ['ERRMK   DD(BU,64,8), (8)%022o' % ERRMK]

    def table(tag, args):
        out = []
        for k, a in enumerate(args):
            dd = 'DD(BU,64), 0' if a == '0' else 'DD(N), ' + a   # no DD(N) zero
            out.append('%s %s' % (('%sA' % tag).ljust(7) if k == 0
                                  else ' ' * 7, dd))
        return out

    def res(tag, n):
        return ['%-7s DD(BU,64), 0' % (tag + 'R'), '        DR(N), (%d)' % (n - 1)] \
            if n > 1 else ['%-7s DD(BU,64), 0' % (tag + 'R')]
    L += table('QSQ', sqrt_args()) + res('QSQ', len(sqrt_args()))
    L += table('QAL', alog_args()) + res('QAL', len(alog_args()))
    L += table('QAT', ATAN_ARGS) + res('QAT', len(ATAN_ARGS))
    L += table('QFR', freq_args())
    L += res('QFR', len(freq_args()))
    L += ['%s DD(BU,64,8), (8)%022o' % ('QBOA   ' if k == 0 else ' ' * 7, w)
          for k, w in enumerate(bool_words)]
    L += res('QBO', len(bool_words))
    L += ['DEND    DD(BU,64), 0']
    return L


def main():
    args = sys.argv[1:]
    subs = []
    while '--sub' in args:
        i = args.index('--sub')
        subs.append((args[i + 1].replace('\\n', '\n'), args[i + 2].replace('\\n', '\n')))
        del args[i:i + 3]
    from strap_asm import assemble
    bool_texts = TADD + TADD2 + TDENT13 + [PLUS]
    cards = open(os.path.join(HERE, '..', 'decks', 'fortran',
                              'ad0646577_chitran.cards')).read()
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    for t in bool_texts:
        check(('8H' + t) in cards.replace('\n     1', '').replace('\n     2', ''),
              'BOOL literal 8H%s is on CHITRAN\'s cards' % t)
    bool_words = [a8(t) for t in bool_texts] + BOOL_EXTRA
    # Kolmogorov: each printed F against the page's own difference columns
    for u, f, s, d1, d2 in KOLMO:
        prev = KOLMO[KOLMO.index((u, f, s, d1, d2)) - 1][2] if u != KOLMO[0][0] else '0'
        f13 = D(prev) + D(d1) if D(f) > D(prev) else D(prev) - D(d1)
        ok = abs(f13 - D(f)) <= D('5E-13')
        if d2 is not None:
            f13b = D(s) + D(d2) if D(f) > D(s) else D(s) - D(d2)
            ok = ok and f13b == f13
        check(ok, 'Kolmogorov U=%s: F(J) %s agrees with its difference columns (%s)'
              % (u, f, f13))
    src = '\n'.join(driver(bool_words)) + '\n'
    for fr in FRAGMENTS:
        src += '\n! ---- decks/fortran_lib/%s ----\n' % fr
        src += open(os.path.join(LIBDIR, fr)).read()
    src += '\n' + '\n'.join(data(bool_words)) + '\n        END, START\n'
    for old, new in subs:
        if src.count(old) != 1:
            raise SystemExit('--sub: %r occurs %d times, need exactly 1'
                             % (old, src.count(old)))
        src = src.replace(old, new)
        print('INJECTED: %r -> %r' % (old, new))
    prog = assemble(src)
    sym = prog.symtab

    def w(s):
        return sym[s] // 64
    first, last = w('XIN'), w('DEND')
    if '--asm-only' in args:
        print(src)
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, 'fortran_lib_driver.strap')
        with open(deck, 'w') as f:
            f.write(src)
        r = subprocess.run(['./run_program.sh', deck, MODULE,
                            'PC=%d' % (sym['HALT'] // 32),
                            'DUMP=%d,%d' % (first, last - first + 1),
                            'STEPS=40000000',
                            'FASTLOAD=' + os.path.join(tmp, MODULE + '.hex')],
                           cwd=HERE, capture_output=True, text=True)
    shown = [ln for ln in r.stdout.splitlines()
             if ln.startswith(('PASS', 'FAIL', 'ALL TESTS', 'StretchCore'))]
    print('\n'.join(shown))
    check(r.returncode == 0 and any(ln.startswith('ALL TESTS PASSED') for ln in shown),
          'run_program.sh: halted at HALT (PC %d)' % (sym['HALT'] // 32))
    dump = {int(a): int(v, 16) for a, v in
            re.findall(r'^MEMDUMP (\d+) ([0-9a-f]{16})$', r.stdout, re.M)}
    check(len(dump) == last - first + 1, 'the dump holds %d of %d words'
          % (len(dump), last - first + 1))
    if len(dump) != last - first + 1:
        print(r.stdout[-2000:], r.stderr[-2000:])
        print('FAILED')
        return 1
    img = prog.words

    # REGS
    for reg in range(15):
        a = w('XIN') + reg
        check(dump[w('XOUT') + reg] == img[a],
              'REGS $%d after the calls = %016x, sentinel %016x'
              % (reg, dump[w('XOUT') + reg], img[a]))
    # CONV: the argument word is the word after the B; it holds CVn
    sent = img[w('X15S')]
    keep = sent & ((1 << 40) - 1)              # bits 24-63: count, refill
    b19_23 = sent & (0x1F << 40)               # value bits 19-23
    want = {}
    for cv in (0, 1):
        hits = [k for k, v in img.items()
                if (v >> 40) == sym['CV%d' % cv] and k < w('HALT')]
        assert len(hits) == 1, hits
        want[cv] = hits[0] * 64
    hits = [k for k, v in img.items()
            if (v & 0xFFFFFFFF) >> 8 == sym['CV2'] and k < w('HALT')]
    assert len(hits) == 1, hits
    want[2] = hits[0] * 64 + 32
    for cv, exp, form in (
            (0, (want[0] << 40) | keep, 'LVI at a full word'),
            (1, (want[1] << 40) | b19_23 | keep, 'SIC at a full word'),
            (2, (want[2] << 40) | b19_23 | keep, 'SIC at a half word')):
        got = dump[w('CV%d' % cv)]
        check(got == exp, 'CONV CV%d %s: $X15 at entry = %016x, want %016x '
              '(value %d.%d)' % (cv, form, got, exp, got >> 46, (got >> 40) & 63))

    def res(tag, k):
        return dump[w(tag + 'R') + k]

    def argval(tag, k):
        return fp_value(img[w(tag + 'A') + k])

    def show(v):
        return 'FLAGGED' if v is None else '%.17E' % v

    # SQRT
    worst = D(0)
    import check_fortran_lib_chitran
    sa = sqrt_args()
    for k, a in enumerate(sa):
        x = argval('QSQ', k)
        want_v = x.sqrt()
        got = fp_value(res('QSQ', k))
        u = units(got, want_v) if got is not None else D('Infinity')
        worst = max(worst, u)
        check(u <= 1, 'SQRT(%s) = %s, off %.2f units (bound 1)' % (a, got, u))
    print('SQRT worst %.2f units' % worst)
    # CHITRAN's printed STANDARD DEVIATION = SQRT(SUM2/(N-1)), E14.8
    psd = check_fortran_lib_chitran.printed_sd()
    for i, (test, _) in enumerate(check_fortran_lib_chitran.variances()):
        got = fp_value(res('QSQ', len(SQRT_ARGS) + i))
        check(got is not None and printed_match(got, psd[test]),
              'CHITRAN test %d: STANDARD DEVIATION from the model\'s SQRT %s, '
              'printed %s' % (test, e15_8(got) if got is not None else None, psd[test]))
    # ALOG
    worst = D(0)
    la = alog_args()
    for k, a in enumerate(la):
        x = argval('QAL', k)
        got_w = res('QAL', k)
        if x <= 0:
            check(got_w == ERRMK, 'ALOG(%s): the error exit, $L = %016x' % (a, got_w))
            continue
        e = 0
        fr = x
        while fr >= 1:
            fr /= 2
            e += 1
        while fr < D('0.5'):
            fr *= 2
            e -= 1
        p1 = (e - D('0.5')) * LN2
        p2 = (fr * SQRT2).ln()
        scale = max(abs(p1), abs(p2))
        want_v = x.ln()
        got = fp_value(got_w)
        # units of `scale`: 2**(e-48), 2**(e-1) <= scale < 2**e
        u = units(scale + (got - want_v), scale) if got is not None else D('Infinity')
        worst = max(worst, u)
        check(u <= 4, 'ALOG(%s) = %s, ln = %.17E, off %.2f units of %.4E (bound 4)'
              % (a, show(got), want_v, u, scale))
    print('ALOG worst %.2f units' % worst)
    # CHITRAN's LN X listings: ALOG of each observation, printed E15.8
    agree = cells = trunc = 0
    differ = []
    for j, (x, p) in enumerate(check_fortran_lib_chitran.ln_listing()):
        if '?' in p:
            continue
        cells += 1
        got = fp_value(res('QAL', la.index(x)))
        if printed_match(got, p):
            agree += 1
        else:
            differ.append(j + 1)
            print('FINDING CHITRAN LN X listing cell %d: ALOG(%s) = %.10E, printed %s'
                  % (j + 1, x, got, p))
        from decimal import ROUND_DOWN
        e = got.copy_abs().adjusted() + 1
        if ('%.8f' % got.copy_abs().scaleb(-e).quantize(D('1E-8'), rounding=ROUND_DOWN))[2:] \
                == p[1:9]:
            trunc += 1
    check((agree, cells) == (LN_AGREE, LN_CELLS) and differ == LN_DIFFER,
          'CHITRAN LN X listings: %d of %d readable cells = the model\'s ALOG '
          'rounded to E15.8 (pinned %d of %d, differing %s); truncated would '
          'give %d' % (agree, cells, LN_AGREE, LN_CELLS, differ, trunc))
    # ATAN
    worst = D(0)
    for k, a in enumerate(ATAN_ARGS):
        x = argval('QAT', k)
        want_v = D(math.atan(float(x)))
        got = fp_value(res('QAT', k))
        if want_v == 0:
            u = D(0) if got == 0 else D('Infinity')
        else:
            u = units(got, want_v) if got is not None else D('Infinity')
        worst = max(worst, u)
        check(u <= 4, 'ATAN(%s) = %s, want %.17E, off %.2f units (bound 4)'
              % (a, show(got), want_v, u))
    print('ATAN worst %.2f units' % worst)
    # FREQ
    worst = D(0)
    half_unit = D(2) ** -49
    fa = freq_args()
    for k, a in enumerate(fa):
        x = argval('QFR', k)
        want_v = D(math.erfc(-float(x) / math.sqrt(2)) / 2)
        got = fp_value(res('QFR', k))
        u = abs(got - want_v) / half_unit if got is not None else D('Infinity')
        worst = max(worst, u)
        check(u <= 32, 'FREQ(%s) = %s, Phi = %.17E, off %.2f units of 2**-49 (bound 32)'
              % (a, show(got), want_v, u))
        if len(FREQ_ARGS) <= k < len(FREQ_ARGS) + len(KOLMO):
            f = D(KOLMO[k - len(FREQ_ARGS)][1])
            check(abs(got - f) <= D('2.5E-6'),
                  'FREQ(%s) = %.12f vs Kolmogorov\'s printed F(J) %s: within 2.5E-6'
                  % (a, got, f))
            print('FINDING Kolmogorov U(J)=%s: printed F(J) - FREQ = %+.3E'
                  % (a, f - got))
    print('FREQ worst %.2f units of 2**-49' % worst)
    # CHITRAN's THEO FR column from the model's FREQ
    import check_fortran_lib_chitran
    printed_theo = check_fortran_lib_chitran.printed()
    k = len(FREQ_ARGS) + len(KOLMO)
    agree = cells = 0
    differ = []
    for test, a in chitran_args():
        fr = [float(fp_value(res('QFR', k + i))) for i in range(len(a))]
        k += len(a)
        ours = check_fortran_lib_chitran.theo(test, fr)
        exact = check_fortran_lib_chitran.theo(test, [math.erfc(-x / math.sqrt(2)) / 2 for x in a])
        pr = printed_theo[test]
        check(len(ours) == len(pr), 'CHITRAN test %d: %d groups, printed %d THEO FR cells'
              % (test, len(ours), len(pr)))
        check(max(abs(x - y) for x, y in zip(ours, exact)) < 1E-9,
              'CHITRAN test %d: THEO FR from the model\'s FREQ = from Phi, to 1E-9' % test)
        for i, (t, p) in enumerate(zip(ours, pr)):
            if '?' in p:
                continue
            cells += 1
            if abs(t - float(p)) <= 0.0005 + 1e-9:
                agree += 1
            else:
                differ.append((test, i + 1))
                print('FINDING CHITRAN test %d group %d: THEO FR %.5f, printed %s'
                      % (test, i + 1, t, p))
    check((agree, cells) == (131, 143) and differ == CHITRAN_DIFFER,
          'CHITRAN THEO FR: %d of %d readable cells agree after print rounding '
          '(pinned 131 of 143); the differing cells are the pinned 12' % (agree, cells))
    # BOOL
    for k, word in enumerate(bool_words):
        got = res('QBO', k)
        check(got == word, 'BOOL(%r) stored by ST(U) = %016x, the argument %016x'
              % (a8_text(word) if k < len(bool_texts) else 'extreme', got, word))

    def heading(igo):
        t4 = res('QBO', TADD.index(TADD[igo - 1]))
        t5 = res('QBO', len(TADD) + igo - 1)
        t6 = res('QBO', len(TADD))                   # BOOL(TADD2(1)), IGO < 10
        s = TDENT13[0] + TDENT13[1] + TDENT13[2][:4]   # DATA, not BOOL
        return (s + a8_text(t4) + a8_text(t5) + a8_text(t6)).rstrip()
    out = open(os.path.join(HERE, '..', 'decks', 'fortran',
                            'ad0646577_chitran.output')).read().splitlines()
    for igo, line in ((1, 3), (2, 184)):
        printed = out[line - 1].split('INTERVALS.', 1)[1].rstrip()
        check(heading(igo) == printed, 'BOOL heading IGO=%d %r, printed %r'
              % (igo, heading(igo), printed))
    print('check_fortran_lib: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
