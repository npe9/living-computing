#!/usr/bin/env python3
"""check_fortran_lib_math.py [--sub OLD NEW]... [--asm-only] -- the FORTRAN IV
runtime library's EXP, SIN, COS, TANH and the ** helpers XPII, XPRI, XPRR
(decks/fortran_lib/ exp, sincos, tanh, power; alog beside them), run under a
driver that calls them by the 7030 FORTRAN convention.  Plan and record:
docs/reading_notes/fortran_bss_plan.md R3c.  check_fortran_lib.py is the
same for the routines CHITRAN calls, and explains the call forms; here too
even calls use LVI and a2 = a1, odd ones SIC and a2 = 0.

THE DECK is generated here (SCAFFOLD) and assembled with the fragments by
strap_asm.  FLIBER, the library's error exit, puts the marker ERRMK in $L
and returns past the argument words.  $0-$14 hold sentinels, stored after
each routine's group of calls.

THE ORACLES (120-digit Decimal, from the argument words as assembled):
  EXP    8 + 2|x| units of the 48-bit fraction (C22-6578 Problem 4.11's
         kernel: its 1/ln2 is one word, problem_4_11.strap).  Past the
         format's top: the error exit; below its bottom: zero.
  SIN COS  6 units, relative, also next to multiples of pi/2; |x| >= 2.5E11
         the error exit.
  TANH   8 units.
  XPRI   2(|J| + 1) units.  XPII bit for bit, magnitude modulo 2**38.
  XPRR   8 + 2 |B ln A| + 8 |B| s units, s ALOG's larger part.
  A zero with exponent 300 (C22-6751 p.24: "a zero fraction part and an
  arbitrary exponent may be generated") must act as zero.
  REGS   $0-$14 equal the sentinels after each routine.
  NECKLACE, the 7030's own printed numbers (decks/fortran/la3115_necklace):
    R(1..11): RADMAS computes R(I) = RA3A**B, B = 1.0/3.0 (cards 418-432),
      from the data deck's RIR.  XPRR rounded to the printed 7 digits must
      be the printed value.
    SP HT: FUNCTION CP (cards 440-463) is 4.6495E6*UX**0.2027 above 3000,
      2.0237E6*UX**0.3066 from 600.  UX is not printed, but U = TEMP -
      DULEAK from the same print cycle is it (cards 187-190), to TEMP's 7
      digits.  Every such cell (46 of them) must agree within the
      rounding of the two printed numbers.
  They pin the value to 7 digits, not IBM's algorithm.
  No printed number pins EXP, SIN, COS or TANH: the printed runs take none
  of the statements that call them (docs/reading_notes/fortran_bss_plan.md R3c).

RUN 2026-12-24 ON THE EMULATOR ONLY (emu/with_emu.sh); not yet run on the
Bluespec model.  393 PASS lines, no FAIL.  Worst: EXP .59 of its bound,
SIN 1.62 units, COS 2.15, TANH 1.64, XPRI .29 of its bound, XPRR .40.

INJECTIONS, OBSERVED 2026-12-24 on the emulator (--sub on the temporary
deck; no file is touched).  FAIL lines, the summary line not counted:
  1 EXRL2 (1/ln2) + 1.1E-11                       82: 12 EXP, 5
    TANH, the rest XPRR (its printed NECKLACE cells all pass)
  2 EXP without its zero test                                1: EXP of the
    zero with exponent 300
  3 EXP without the exponent-flag test                       1: EXP(709.5)
  4 no a C2 (2/pi in one word)                              15: 9 SIN, 6 COS,
    the ones beside a multiple of pi/2 and the large arguments
  5 COS with q = n + 3                                      26: every COS that
    reaches the reduction
  6 the sine's 1/20 + 1E-10                                 17: 7 SIN, 10 COS,
    those that take the sine series with a large angle
  7 SIN without the sign of x                                7: the negative
    arguments that reach the reduction
  8 TANH's fraction used up to 1.5, not .35                  1: TANH(-1)
  9 TANH's 11 as 10                                          2: TANH(.3), (-.3499)
 10 XPRI without the reciprocal                              4: the J < 0 cases
 11 XPII's product shifted 37, not 38                       17: every XPII that
    multiplies
 13 SIN/COS without restoring $2                             6: REGS after SIN
    and after every later routine
 14 XPII without the |I| = 1 test for J < 0                  2: (2,-1), (-9,-3)
 15 XPRR without its zero-base test                          3: the zero bases
 16 EXCON's first entry as 1/15!, not 1/(10*15!)      SURVIVED: under a unit,
    as problem_4_11.strap says
 17 the kernel's 2 pi + 1E-10                               21: 11 SIN, 10 COS,
    those that take the cosine series

--sub OLD NEW replaces the one occurrence of OLD in the assembled source in
a temporary copy; "\\n" in either is a newline.
"""
import os
import re
import subprocess
import sys
import tempfile
from decimal import Decimal as D, getcontext, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)
from verify_problem_4_fp import fp_value, units   # noqa: E402

getcontext().prec = 120
LIBDIR = os.path.join(HERE, '..', 'decks', 'fortran_lib')
DECKS = os.path.join(HERE, '..', 'decks', 'fortran')
FRAGMENTS = ['alog.strap', 'exp.strap', 'sincos.strap', 'tanh.strap', 'power.strap']
MODULE = 'StretchFortranLibMathTb'
ERRMK = 0xE0E0E0E0E0E0E0E5
M38 = 1 << 38
PI = D('3.1415926535897932384626433832795028841971693993751058209749445923'
       '07816406286208998628034825342117067982148086513282306647')
LN2 = D(2).ln()


# ---- the host's functions, to 120 digits ------------------------------------
def h_sincos(x):
    """(sin x, cos x) by reduction to [-pi/4, pi/4] and the series."""
    n = (x / (PI / 2)).to_integral_value()
    r = x - n * PI / 2
    s = t = r
    k = 1
    while t != 0 and abs(t) > D(10) ** -110:
        t = -t * r * r / ((k + 1) * (k + 2))
        s += t
        k += 2
    c = t = D(1)
    k = 0
    while t != 0 and abs(t) > D(10) ** -110:
        t = -t * r * r / ((k + 1) * (k + 2))
        c += t
        k += 2
    return [(s, c), (c, -s), (-s, -c), (-c, s)][int(n) % 4]


def h_tanh(x):
    if abs(x) < D(10) ** -30:
        return x
    if abs(x) > 200:                                 # 1 to 170 digits
        return D(1).copy_sign(x)
    return 1 - 2 / ((2 * x).exp() + 1)


# ---- the cases ------------------------------------------------------------------
Z300 = '#%016x' % (300 << 53)      # a zero fraction with exponent 300 (p.24)
EXP_ARGS = ['0', '1', '-1', '.5', '-2.5', '3.14159265358979', '.001', '1E-20',
            '-1E-300', '20.25', '-40.5', '300', '-300', '709', '-709.5', '709.5',
            '750', '-709.78', '-750', '1E10', '-1E10', Z300]
TRIG_ARGS = ['0', '1E-20', '-1E-300', '1E-9', '1.4E-8', '2E-8', '.1', '-.1', '.5',
             '.7853981', '.7853982', '-.7853982', '1', '1.5707963267949', '2', '-2',
             '2.3561945', '3', '3.14159265358979', '-3.14159265358979', '4', '5',
             '6.28318530717959', '-7.5', '10', '100', '-1000.25', '12345.678',
             '1E8', '-3E10', '2.4E11', '2.5E11', '-1E15', Z300]
TANH_ARGS = ['0', '1E-20', '-1E-300', '1.4E-8', '1E-4', '-.01', '.1', '.3', '-.3499',
             '.35', '.3501', '.5', '-1', '2', '5', '-10', '17.9', '18', '18.5', '-400',
             '1E9', Z300]
# real ** integer
RI = [('2', 0), ('0', 0), ('0', 5), ('0', -1), ('2', 10), ('-2', 3), ('-2', 4),
      ('1.1', 2), ('1.1', 3), ('1.1', 7), ('1.1', 100), ('.9', -1), ('.9', -13),
      ('-3.7', -5), ('10', 21), ('10', 300), ('1.0000001', 1000000), ('3', 1),
      ('2', 1022), ('1.5', -1000)]
# integer ** integer
II = [(0, 0), (7, 0), (0, 3), (0, -2), (2, 10), (-2, 5), (-2, 6), (3, 23), (7, 13),
      (1, -5), (-1, -5), (-1, -6), (-1, 7), (2, -1), (-9, -3), (2, 37), (2, 38),
      (12345, 3), (-99999, 2), (5, 1), (3, 24), (M38 - 1, 1), (524287, 2)]
# real ** real; C22-6751 p.6 allows it
RR = [('2', '.5'), ('10', '.3010299956639812'), ('1.0000001', '1E6'), ('2', '-3'),
      ('9.25', '1.57'), ('.001', '2.5'), ('1E100', '-2.25'), ('3', '0'), ('1', '55'),
      ('0', '2.5'), ('0', '0'), ('0', '-1.5'), ('-2', '2'), ('1E200', '2'),
      ('1E200', '-2'), ('.5', '1000.5'), ('12345.678', '.3333333333333333')]


def necklace():
    """NECKLACE's printed parameter block and SP HT cells: (R, R4, CP)."""
    out = open(os.path.join(DECKS, 'la3115_necklace.output')).read().splitlines()

    def rows(i, n):
        """The n values of the FORMAT-10 array that starts at line i."""
        vals = []
        while len(vals) < n:
            body = out[i][1:] if not vals else out[i]
            body = body[7:] if not vals else body[8:]
            vals += [body[j:j + 14].strip() for j in range(0, len(body.rstrip()), 14)]
            i += 1
        return vals
    first = {}
    for i, ln in enumerate(out):
        first.setdefault(ln[1:8].strip(), i)
    r = rows(first['R'], 11)
    r4 = rows(first['R**4'], 11)
    cycles = []
    for i, ln in enumerate(out):
        if ln[1:8].strip() == 'SP HT':
            j = i
            while out[j][1:8].strip() != 'DULEAK':
                j -= 1
            k = i
            while out[k][1:8].strip() != 'TEMP':
                k += 1
            cycles.append((rows(j, 11), rows(i, 11), rows(k, 11)))
    return r, r4, cycles


# RADMAS, JR = 3 (la3115_necklace.cards 418-432), with the data deck's
# RIR (.data line 6: 9-03, 19-02, 325-02 under E12.7) and IR = 4, 8, 11.
RIR = ['.009', '.019', '.0325']
IR = [4, 8, 11]


def radmas():
    """RA3A and B = 1.0/3.0 of each R(I) = RA3A**B, exact rationals to 28 digits."""
    args = []
    ra3 = D(0)
    ia = 0
    for x, ib in zip(RIR, IR):
        rb3 = D(x) ** 3
        a = (rb3 - ra3) / (ib - ia)
        t = ra3
        for _ in range(ia, ib):
            t += a
            args.append(('%.28f' % t, '.3333333333333333333333333333'))
        ra3, ia = rb3, ib
    return args


def num(s):
    return D(s.replace(' ', '+')) if re.match(r'^-?\.?\d', s) else D(s)


def cp_cells():
    """[(cycle, i, U, printed SP HT, lo, hi)] of FUNCTION CP's ** branches (cards
    440-463): SPHT(I) = CP(IRR,U(I)) with U before DULEAK is added, so U =
    TEMP - DULEAK from the same print cycle, known to TEMP's 7 digits."""
    cells = []
    _, _, cycles = necklace()
    for c, (dl, sp, tp) in enumerate(cycles):
        for i in range(4, 11):                        # regions 2 and 3
            if '?' in dl[i] + sp[i] + tp[i]:
                continue
            u = num(tp[i]) - num(dl[i])
            if num(tp[i]) >= 4000 or not (u > 600 or u <= 250) or abs(u - 3000) < 1:
                continue
            cells.append((c + 1, i + 1, u, num(sp[i]),
                          D(1).scaleb(num(tp[i]).adjusted() - 6)))
    return cells


def cp_const(u):
    return ('4.6495E6', '.2027') if u > 3000 else \
        ('2.0237E6', '.3066') if u >= 600 else ('1000.75', '1.57')


def e14_6(v):
    """1PE14.6 of v, as a number: 7 digits rounded."""
    return v.quantize(D(1).scaleb(v.adjusted() - 6), rounding=ROUND_HALF_UP)


# ---- the deck -----------------------------------------------------------------
def int_word(n):
    return (38 << 53) | ((abs(n) % M38) << 14) | (8 if n < 0 else 0)


def lit(a):
    if isinstance(a, int):
        return 'DD(BU,64,8), (8)%022o' % int_word(a)
    if a.startswith('#'):
        return 'DD(BU,64,8), (8)%022o' % int(a[1:], 16)
    return 'DD(BU,64), 0' if a == '0' else 'DD(N), ' + a


def call(name, args, k):
    """One call, even k by LVI and a2 = a1, odd k by SIC and a2 = 0 (R3a)."""
    out = ['        CNOP', '        ' + ('LVI, $15, $+1.0' if k % 2 == 0 else 'SIC, $X15'),
           '        B, TV' + name]
    return out + ['        VF, %s; VF, %s' % (a, a if k % 2 == 0 else '0') for a in args]


def tables():
    rr = RR + radmas() + [('%s' % u, cp_const(u)[1]) for _, _, u, _, _ in cp_cells()]
    return [('EXP', 'QEX', [(a,) for a in EXP_ARGS]),
            ('SIN', 'QSI', [(a,) for a in TRIG_ARGS]),
            ('COS', 'QCO', [(a,) for a in TRIG_ARGS]),
            ('TANH', 'QTA', [(a,) for a in TANH_ARGS]),
            ('XPRI', 'QRI', RI), ('XPII', 'QII', II), ('XPRR', 'QRR', rr)]


def source():
    L = ['! check_fortran_lib_math.py driver (SCAFFOLD)', '        SLC, 1000.0']
    L += ['START   LX, $0, XIN'] + ['        LX, $%d, XIN+%d.0' % (r, r) for r in range(1, 15)]
    for name, tag, cases in tables():
        n = len(cases[0])
        L += ['        LI(BU,1), %d' % (n - 1), '        ST(BU,1), FLTWO']
        for k in range(len(cases)):
            L += call(name, ['%sA+%d.0' % (tag, n * k + j) for j in range(n)], k)
            L += ['        ST(U), %sR+%d.0' % (tag, k)]
        # $0-$14 after this routine's calls
        L += ['        SX, $%d, %sX+%d.0' % (r, tag, r) for r in range(15)]
    L += ['HALT    BEW, $']
    # FLIBER, SCAFFOLD: the marker as the result, and back past the
    # argument words (two of them when FLTWO is set)
    L += ['FLIBER  LWF(U), ERRMK', '        BB, FLTWO, FLIB2', '        B, 1.0($15)',
          'FLIB2   B, 2.0($15)', '        CNOP', 'FLTWO   DD(BU,64), 0']
    for name, _, _ in tables():
        L += ['        CNOP', 'TV%-6sB, %s' % (name, name), '        NOP']
    src = '\n'.join(L) + '\n'
    for fr in FRAGMENTS:
        src += '\n! ---- decks/fortran_lib/%s ----\n' % fr
        src += open(os.path.join(LIBDIR, fr)).read()
    L = ['        SLC, 9000.0', 'XIN     XW, 1000.0, 100, 300']
    L += ['        XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r)
          for r in range(1, 15)]
    L += ['ERRMK   DD(BU,64,8), (8)%022o' % ERRMK]
    for _, tag, cases in tables():
        flat = [a for c in cases for a in c]
        L += ['%-7s %s' % (tag + 'A' if k == 0 else '', lit(a)) for k, a in enumerate(flat)]
        L += ['%-7s DD(BU,64), 0' % (tag + 'R'), '        DR(N), (%d)' % (len(cases) - 1)]
        L += ['%-7s DD(BU,64), 0' % (tag + 'X'), '        DR(N), (14)']
    L += ['DEND    DD(BU,64), 0']
    return src + '\n' + '\n'.join(L) + '\n        END, START\n'


def main():
    args = sys.argv[1:]
    subs = []
    while '--sub' in args:
        i = args.index('--sub')
        subs.append((args[i + 1].replace('\\n', '\n'), args[i + 2].replace('\\n', '\n')))
        del args[i:i + 3]
    from strap_asm import assemble
    src = source()
    for old, new in subs:
        if src.count(old) != 1:
            raise SystemExit('--sub: %r occurs %d times, need exactly 1' % (old, src.count(old)))
        src = src.replace(old, new)
        print('INJECTED: %r -> %r' % (old, new))
    if '--asm-only' in args:
        print(src)
        return 0
    prog = assemble(src)
    sym, img = prog.symtab, prog.words
    first, last = sym['XIN'] // 64, sym['DEND'] // 64
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, 'fortran_lib_math.strap')
        with open(deck, 'w') as f:
            f.write(src)
        r = subprocess.run(['./run_program.sh', deck, MODULE, 'PC=%d' % (sym['HALT'] // 32),
                            'DUMP=%d,%d' % (first, last - first + 1), 'STEPS=10000000',
                            'FASTLOAD=' + os.path.join(tmp, MODULE + '.hex')],
                           cwd=HERE, capture_output=True, text=True)
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    print('\n'.join(ln for ln in r.stdout.splitlines()
                    if ln.startswith(('PASS', 'FAIL', 'ALL TESTS', 'StretchCore', 'NOTE'))))
    check(r.returncode == 0 and 'ALL TESTS PASSED' in r.stdout,
          'run_program.sh: halted at HALT (PC %d)' % (sym['HALT'] // 32))
    dump = {int(a): int(v, 16) for a, v in
            re.findall(r'^MEMDUMP (\d+) ([0-9a-f]{16})$', r.stdout, re.M)}
    if len(dump) != last - first + 1:
        print(r.stdout[-2000:], r.stderr[-2000:])
        print('FAILED: the dump holds %d of %d words' % (len(dump), last - first + 1))
        return 1

    def show(v):
        return 'FLAGGED' if v is None else '%.17E' % v
    res = {}
    worst = {}
    for name, tag, cases in tables():
        n = len(cases[0])
        res[name] = [dump[sym[tag + 'R'] // 64 + k] for k in range(len(cases))]
        for reg in range(15):
            got = dump[sym[tag + 'X'] // 64 + reg]
            want = img[sym['XIN'] // 64 + reg]
            check(got == want, 'REGS after %s: $%d = %016x, sentinel %016x' % (name, reg, got, want))
        for k, case in enumerate(cases):
            words = [img.get(sym[tag + 'A'] // 64 + n * k + j, 0) for j in range(n)]
            got_w = res[name][k]
            what = '%s(%s)' % (name, ', '.join(str(c) for c in case))
            if name == 'XPII':
                i, j = case
                if i == 0 and j < 0:
                    want_w = ERRMK
                elif j < 0:
                    want_w = int_word(i ** -j if abs(i) == 1 else 0)
                else:
                    want_w = int_word(-(abs(i) ** j) if i < 0 and j % 2 else abs(i) ** j)
                check(got_w == want_w, '%s = %016x, want %016x' % (what, got_w, want_w))
                continue
            vals = [fp_value(w) for w in words]
            x = vals[0]
            want, bound = None, None                    # None: the error exit
            if name == 'EXP':
                bound = 8 + 2 * abs(x)
                want = D(0) if x < 0 and (x / LN2) < -1024 else \
                    None if x / LN2 >= 1023 else x.exp()
            elif name in ('SIN', 'COS'):
                bound = 6
                want = None if abs(x) >= D('2.5E11') else h_sincos(x)[name == 'COS']
            elif name == 'TANH':
                bound, want = 8, h_tanh(x)
            elif name == 'XPRI':
                j = case[1]
                bound = 2 * (abs(j) + 1)
                want = D(1) if j == 0 else None if x == 0 and j < 0 else x ** j
            elif name == 'XPRR':
                y = vals[1]
                if x < 0 or (x == 0 and y <= 0):
                    want = None
                elif x == 0:
                    want, bound = D(0), 0
                else:
                    e = 0
                    while x / D(2) ** e >= 1:
                        e += 1
                    while x / D(2) ** e < D('.5'):
                        e -= 1
                    fr = x / D(2) ** e
                    scale = max(abs((e - D('.5')) * LN2), abs((fr * D(2).sqrt()).ln()))
                    p = y * x.ln()
                    bound = 8 + 2 * abs(p) + 8 * abs(y) * scale
                    want = None if p / LN2 >= 1023 else D(0) if p / LN2 < -1024 else p.exp()
            if want is None:
                check(got_w == ERRMK, '%s: the error exit, $L = %016x' % (what, got_w))
                continue
            got = fp_value(got_w)
            u = units(got, want) if got is not None else D('Infinity')
            worst[name] = max(worst.get(name, D(0)), u / bound if name[0] in 'EX' and bound else u)
            check(u <= bound, '%s = %s, want %.17E, off %.2f units (bound %.1f)'
                  % (what, show(got), want, u, bound))
    for name, u in worst.items():
        print('%s worst %.2f %s' % (name, u, 'of its bound' if name[0] in 'EX' else 'units'))

    # NECKLACE's printed numbers
    r_p, r4_p, _ = necklace()
    k0 = len(RR)
    for i in range(11):
        got = fp_value(res['XPRR'][k0 + i])
        check(e14_6(got) == num(r_p[i]), 'NECKLACE R(%d) = RA3A**B = %.9E, printed %s'
              % (i + 1, got, r_p[i]))
    k0 += 11
    for k, (c, i, u, printed, tol) in enumerate(cp_cells()):
        coef, b = cp_const(u)
        got = D(coef) * fp_value(res['XPRR'][k0 + k])
        # TEMP is known to half a unit of its 7th digit, SP HT to half of its
        slack = D(b) * got / u * tol / 2 + D(1).scaleb(printed.adjusted() - 6) / 2
        check(abs(got - printed) <= slack * D('1.000001'),
              'NECKLACE cycle %d SP HT(%d) = %s*U**%s = %.9E at U = %s, printed %s (slack %.1E)'
              % (c, i, coef, b, got, u, printed, slack))
    print('check_fortran_lib_math: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
