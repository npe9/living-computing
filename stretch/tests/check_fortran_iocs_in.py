#!/usr/bin/env python3
"""check_fortran_iocs_in.py [--sub OLD NEW]... [--asm-only] -- R3d item 2:
the IOCS input conversion and the run-time FORMAT
(decks/fortran_lib/iocs_in.strap on iocs_fmt.strap's scanner) run on the
model under a driver that replays CHITRAN's READ statements on its own
data cards and tape 4156, then computes the DATA check's MEAN and
STANDARD DEVIATION on the model from the converted values and prints them
with FORMAT 30 through iocs_out.strap.  Plan:
docs/reading_notes/fortran_bss_plan.md "R3d for CHITRAN", item 2.

THE READS, in CHITRAN's order (decks/fortran/ad0646577_chitran.cards):
  main  READ 400,FORM                       (10A8)      card 1, "(8F10.0)"
        READ 100,NOSAM,TAPE,GROUP,NOTRAN,(IT(I),I=1,NOTRAN)   (16I5) card 2
        READ 400,POOLID                                 card 3
        READ 101,INTOVP,NOINTP,(INTERP(L),L=1,NOINTP)
                                  (5X,15I5/((16I5)))    card 4
        READ 100,NOBS,INTOV,NOINT,(INTER(L),L=1,NOINT)  cards 5, 6
  CHI   READ(TAPE,100)IDENT                 (10A8)      tape, per sample
        READ(TAPE,FORM)(OBSERV(I),I=1,NOBS) FORM, the array read from card
                                            1: THE RUN-TIME FORMAT
Each READ is one call per item (iocs_in.strap's IORS / IORI / IORE).  An
implied DO runs at run time: its limit is the FORTRAN integer just read
(NOTRAN, NOINTP, NOINT, NOBS: bits 12-49, C22-6751 p.24), and the item's
address is stored into the call's a1 word before each call, as compiled
code with a subscript must.  FIOGET (SCAFFOLD) serves the reader's cards
or, when IORS's a2 is TAPE's address, tape 4156's records, 80 characters
each.

THE ORACLES.
  - The data cards' integers and texts, exactly (NOSAM 2, TAPE 5, ...;
    FORM = "(8F10.0)" and blanks; POOLID; IDENT).
  - Every observation, as converted, within 1 unit of its 48-bit
    fraction of the decimal punched on the tape, and (since 2026-12-24)
    exactly the word nearest it: the routine divides 204 by 10 and rounds
    (iocs_in.strap; the printed reason is check_fortran_iocs_bin.py's).
  - THE DATA CHECK: CHITRAN's printed MEAN and STANDARD DEVIATION (FORMAT
    30, output lines 29, 58, 113, 137, 210, 239, 294, 318; tests 1-8),
    computed on the model in CHITRAN's order (CHI lines 122-150: SUM,
    MEAN=SUM/FNOBS, SUM2 of (x-MEAN)**2, SDEV=SQRT(SUM2/(FNOBS-1.));
    pooled MEAN=0.0, SDEV=SQRT(SUM2P/(FNOBSP-FLOAT(NOJOBS)))) from the
    converted values, LN X through decks/fortran_lib/alog.strap, and
    printed by iocs_out.strap; each line equal to the transcription ("?"
    matches anything).  verify_fortran_decks.py checks the same numbers
    on the host.
  - FORMAT 101's "/" and its rescan from ((16I5)), which CHITRAN's own
    pool card does not reach (NOINTP = 1): a SYNTHETIC three-card set,
    NOINTP = 40 (13 on the first card after INTOVP and NOINTP, 16 on the
    second, 11 on the third after the rescan).
  - p.13's input forms, on one SYNTHETIC card: -09321+2 under E12.4
    (-93.21, the page's own example), 1234 under F10.2 (12.34), 1.5E02,
    +2.5-01, 125E1 under E10.3 (1.25), "  1 2" under I5 (102, a blank is
    a zero), -17, A3 and A10.
  - $0, $1, $5-$14 unchanged ($2-$4 are the driver's loop registers;
    IOCS clobbering them would break the loops); no FLIBER.

GREEN RUN 2026-12-02: 0 checks failed, 1,872,953 model steps (24 s);
every observation within 0.8 unit of the rounded word of the punched
decimal, 163 of 275 equal to it (the conversion multiplies by exact
powers of ten, one rounding per step).
2026-12-24, on the emulator only (not yet re-run on the Bluespec model):
the conversion rounds to nearest; 275 of 275, worst .400 unit; 0 failed.

INJECTIONS, OBSERVED 2026-12-02 (each through --sub, a temporary copy;
the fragments on disk untouched), every one caught:
  I1 an inner blank skipped, not read as a zero: 1 FAIL, p.13 form 6
     ("  1 2" -> 12, want 102).
  I2 no implied d places: 3 FAILs, p.13 forms 1, 2, 5 (-93.21, 12.34,
     1.25). CHITRAN's own reads all have d = 0 or a punched point.
  I3 the exponent's sign ignored: 1 FAIL, p.13 form 4 (+2.5-01).
  I4 the rescan from the start, not the last group: 1 FAIL, the
     synthetic READ 101 (CHITRAN's pool card stops before the rescan).
  I5 a field repeat n read as n+1: the step cap (60M), 35 FAILs, every
     check after the first read.
  I6 2 significant digits kept, not 14: 24 FAILs, the READ 100 cards,
     both samples, all 8 DATA lines, the READ 101 set, p.13 forms 1-9.

--sub OLD NEW replaces the one occurrence of OLD in the assembled source
in a temporary copy; --asm-only prints the source.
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
from check_fortran_iocs_out import (a8word, a8_words, fword, iword, statements,
                                    format_text, decode_line, DECK)  # noqa: E402
from verify_problem_4_fp import fp_value, units                     # noqa: E402

getcontext().prec = 60
LIBDIR = os.path.join(HERE, '..', 'decks', 'fortran_lib')
FRAGMENTS = ['iocs_fmt.strap', 'iocs_out.strap', 'iocs_in.strap', 'alog.strap']
MODULE = 'StretchFortranIocsInTb'
MEAN_LINES = {1: 29, 2: 58, 3: 113, 4: 137, 5: 210, 6: 239, 7: 294, 8: 318}

# The synthetic cards (not CHITRAN's): FORMAT 101 over NOINTP = 40, then
# one card of p.13's forms.
POOL = list(range(101, 141))
SYN101 = ['     ' + ''.join('%5d' % v for v in [5, 40] + POOL[:13]),
          ''.join('%5d' % v for v in POOL[13:29]),
          ''.join('%5d' % v for v in POOL[29:])]
FORMS_FMT = '(E12.4,F10.2,E10.0,E10.0,E10.3,I5,I5,A3,A10)'
FORMS_CARD = ('    -09321+2' + '      1234' + '    1.5E02' + '   +2.5-01'
              + '     125E1' + '  1 2' + '  -17' + 'XYZ' + 'ABCDEFGHIJ')
FORMS_WANT = [('R', D('-93.21')), ('R', D('12.34')), ('R', D(150)), ('R', D('.25')),
              ('R', D('1.25')), ('I', 102), ('I', -17), ('A', 'XYZ     '), ('A', 'CDEFGHIJ')]


def cards():
    return [l.rstrip('\n').ljust(80) for l in open(DECK + '.data')]


def tape():
    return [l.rstrip('\n').ljust(80) for l in open(DECK + '.tape4156')]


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
    stm = statements(10, 75)                         # the main program
    fm = {k: format_text(v) for k, v in stm.items() if v.lstrip().startswith('FORMAT')}
    chi = statements(77, 259)
    fc = {k: format_text(v) for k, v in chi.items() if v.lstrip().startswith('FORMAT')}
    check(fm['400'] == '(10A8)' and fm['100'] == '(16I5)' and fc['100'] == '(10A8)'
          and fm['101'] == '(5X,15I5/((16I5)))',
          'the FORMATs from the cards: 400 %s, 100 %s, 101 %s, CHI 100 %s, CHI 30 %s'
          % (fm['400'], fm['100'], fm['101'], fc['100'], fc['30']))
    data = cards()
    tp = tape()
    nobs = [int(data[4][:5]), int(data[5][:5])]
    L = ['! check_fortran_iocs_in.py driver (SCAFFOLD)', '        SLC, 1000.0']
    L += ['START   LX, $0, XIN'] + ['        LX, $%d, XIN+%d.0' % (r, r) for r in range(1, 15)]
    lab = [0]

    def call(tv, a1, a2='0', label=None):
        return ['        CNOP', '        LVI, $15, $+1.0', '        B, TV' + tv,
                '%-7s VF, %s; VF, %s' % (label or '', a1, a2)]

    def item(addr):
        return call('IORI', addr)

    def loop(count_word, base):
        """(ITEM(I), I=1,N): N the FORTRAN integer at count_word."""
        lab[0] += 1
        n = lab[0]
        return ['        L(BU,38), %s+0.12' % count_word,      # the integer
                '        ST(BU,19), LCNT',
                '        LV, $3, LCNT',                        # N half-words
                '        LVI, $2, %s' % base,
                'LP%d    KVI, $3, 0' % n,
                '        BXE, LQ%d' % n,
                '        SV, $2, LA%d' % n] + call('IORI', '0', label='LA%d' % n) + [
                '        V+I, $2, 1.0',
                '        V-I, $3, 1',
                '        B, LP%d' % n,
                'LQ%d    NOP' % n]

    def read(fmt, its, unit='0'):
        out = call('IORS', fmt, unit)
        for it in its:
            out += item(it) if isinstance(it, str) else loop(*it)
        return out + call('IORE', '0')
    L += read('F400', ['FORM+%d.0' % k for k in range(10)])
    L += read('F100', ['NOSAM', 'TAPE', 'GROUP', 'NOTRAN', ('NOTRAN', 'IT')])
    L += read('F400', ['POOLID+%d.0' % k for k in range(10)])
    L += read('F101', ['INTOVP', 'NOINTP', ('NOINTP', 'INTERP')])
    for s in range(2):
        L += read('F100', ['NOBS%d' % s, 'INTOV%d' % s, 'NOINT%d' % s, ('NOINT%d' % s, 'INTER%d' % s)])
    for s in range(2):
        L += read('C100', ['IDENT%d+%d.0' % (s, k) for k in range(10)], 'TAPE')
        L += read('FORM', [('NOBS%d' % s, 'OBS%d' % s)], 'TAPE')
    # the DATA check on the model, CHI lines 122-150, X then LN X
    for t in range(2):
        L += ['        L(BU,64), ZERO', '        ST(BU,64), SUM2P', '        ST(BU,64), FNOBSP']
        for s in range(2):
            n = 'NOBS%d' % s
            arr = 'OBS%d' % s
            if t == 1:                  # OBSERV(I)=ALOG(OBSERV(I)), into LOBS
                lab[0] += 1             # (CHITRAN rereads the tape instead)
                k = lab[0]
                arr = 'LOBS%d' % s
                L += ['        L(BU,38), %s+0.12' % n, '        ST(BU,19), LCNT',
                      '        LV, $3, LCNT', '        LVI, $2, OBS%d' % s,
                      '        LVI, $4, LOBS%d' % s,
                      'LP%d    KVI, $3, 0' % k, '        BXE, LQ%d' % k,
                      '        SV, $2, LA%d' % k] + call('ALOG', '0', label='LA%d' % k) + [
                      '        ST(U), 0($4)', '        V+I, $2, 1.0', '        V+I, $4, 1.0',
                      '        V-I, $3, 1', '        B, LP%d' % k, 'LQ%d    NOP' % k]
            lab[0] += 1
            k = lab[0]
            L += ['        L(N), %s' % n, '        ST(U), FNOBS',      # FNOBS=NOBS
                  '        L(BU,64), ZERO', '        ST(BU,64), SUM', '        ST(BU,64), SUM2',
                  '        L(BU,38), %s+0.12' % n, '        ST(BU,19), LCNT',
                  '        LV, $3, LCNT', '        LVI, $2, %s' % arr,
                  'LP%d    KVI, $3, 0' % k, '        BXE, LQ%d' % k,
                  '        L(N), SUM', '        +(N), 0($2)', '        ST(U), SUM',
                  '        V+I, $2, 1.0', '        V-I, $3, 1', '        B, LP%d' % k,
                  'LQ%d    L(N), SUM' % k, '        /(N), FNOBS', '        ST(U), MEAN']
            lab[0] += 1
            k = lab[0]
            L += ['        LV, $3, LCNT', '        LVI, $2, %s' % arr,
                  'LP%d    KVI, $3, 0' % k, '        BXE, LQ%d' % k,
                  '        L(N), 0($2)', '        -(N), MEAN', '        ST(U), TMP',
                  '        *(N), TMP', '        +(N), SUM2', '        ST(U), SUM2',
                  '        V+I, $2, 1.0', '        V-I, $3, 1', '        B, LP%d' % k,
                  'LQ%d    L(N), FNOBS' % k, '        -(N), ONE', '        ST(U), TMP',
                  '        L(N), SUM2', '        /(N), TMP', '        SRT(N), $L',
                  '        ST(U), SDEV',
                  '        L(N), SUM2P', '        +(N), SUM2', '        ST(U), SUM2P',
                  '        L(N), FNOBSP', '        +(N), FNOBS', '        ST(U), FNOBSP',
                  '        L(BU,64), MEAN', '        ST(BU,64), RES+%d.0' % (4 * t + 2 * s),
                  '        L(BU,64), SDEV', '        ST(BU,64), RES+%d.0' % (4 * t + 2 * s + 1)]
        L += ['        L(N), NOSAM', '        ST(U), TMP', '        L(N), FNOBSP',
              '        -(N), TMP', '        ST(U), TMP', '        L(N), SUM2P',
              '        /(N), TMP', '        SRT(N), $L', '        ST(U), PSD+%d.0' % t]
    # PRINT 30,MEAN,SDEV for tests 1-8: (sample 1, 1 and 2 intervals),
    # (sample 2), (pooled) per transformation
    order = []
    for t in range(2):
        for s, reps in ((0, 2), (1, 1)):
            for _ in range(reps):
                order.append(('RES+%d.0' % (4 * t + 2 * s), 'RES+%d.0' % (4 * t + 2 * s + 1)))
        order.append(('ZERO', 'PSD+%d.0' % t))
    for m, sd in order:
        L += call('IOWS', 'C30') + call('IOWI', m) + call('IOWI', sd) + call('IOWE', '0')
    # synthetic: FORMAT 101 over three cards, then p.13's forms
    L += read('F101', ['SINTO', 'SNINT', ('SNINT', 'SINT')])
    L += read('FFORMS', ['SF+%d.0' % k for k in range(len(FORMS_WANT))])
    L += ['        SX, $0, XOUT'] + ['        SX, $%d, XOUT+%d.0' % (r, r) for r in range(1, 15)]
    L += ['HALT    BEW, $']
    L += ['FLIBER  SX, $14, ERS14              !SCAFFOLD error exit: count it',
          '        LX, $14, ERRN', '        V+I, $14, 1', '        SX, $14, ERRN',
          '        LX, $14, ERS14', '        B, 1.0($15)',
          'FIOGET  SX, $13, PUTS13             !SCAFFOLD reader / tape',
          '        SX, $14, PUTS14',
          '        LV, $13, 0.32($15)          !a2: IOUNIT\'s address',
          '        LV, $13, 0($13)             !its value: 0, or TAPE\'s address',
          '        KVI, $13, 0',
          '        BXE, FIOG1',
          '        LX, $14, TPX',
          '        B, FIOG2',
          'FIOG1   LX, $14, RDX',
          'FIOG2   LV, $13, 0.0($15)           !a1: the line']
    for k in range(10):
        L += ['        L(BU,64), %d.0($14)' % k, '        ST(BU,64), %d.0($13)' % k]
    L += ['        V+I, $14, 10.0', '        LV, $13, 0.32($15)', '        LV, $13, 0($13)',
          '        KVI, $13, 0', '        BXE, FIOG3', '        SX, $14, TPX', '        B, FIOG4',
          'FIOG3   SX, $14, RDX', 'FIOG4   LX, $13, PUTS13', '        LX, $14, PUTS14',
          '        B, 1.0($15)',
          'FIOPUT  SX, $13, PUTS13             !SCAFFOLD printer: capture the line',
          '        SX, $14, PUTS14', '        LV, $13, 0.0($15)', '        LX, $14, CAPX']
    for k in range(17):
        L += ['        L(BU,64), %d.0($13)' % k, '        ST(BU,64), %d.0($14)' % k]
    L += ['        V+I, $14, 17.0', '        SX, $14, CAPX', '        LX, $13, PUTS13',
          '        LX, $14, PUTS14', '        B, 1.0($15)']
    for name in ('IOWS', 'IOWI', 'IOWE', 'IORS', 'IORI', 'IORE', 'ALOG'):
        L += ['        CNOP', 'TV%-6sB, %s' % (name, name), '        NOP']
    # data
    Dd = ['        CNOP']
    Dd += ['XIN     XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r) for r in range(1)]
    Dd += ['        XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r) for r in range(1, 15)]
    Dd += ['XOUT    DD(BU,64), 0', '        DR(N), (14)']
    words = lambda lab_, ws: ['%-7s DD(BU,64,8), (8)%022o' % (lab_ if k == 0 else '', w)
                              for k, w in enumerate(ws)]
    for name, f in (('F400', fm['400']), ('F100', fm['100']), ('F101', fm['101']),
                    ('C100', fc['100']), ('C30', fc['30']), ('FFORMS', FORMS_FMT)):
        Dd += words(name, a8_words(f))
    Dd += words('READER', [w for c in data + SYN101 + [FORMS_CARD] for w in a8_words(c.ljust(80))])
    Dd += words('TAPEIM', [w for c in tp for w in a8_words(c)])
    Dd += ['RDX     XW, READER, 0, 0', 'TPX     XW, TAPEIM, 0, 0', 'CAPX    XW, CAP, 0, 0',
           'ERRN    XW, 0, 0, 0', 'ERS14   DD(BU,64), 0', 'PUTS13  DD(BU,64), 0',
           'PUTS14  DD(BU,64), 0', 'LCNT    DD(BU,64), 0']
    Dd += words('ONE', [fword(1)])
    for name in ('ZERO', 'SUM', 'SUM2', 'SUM2P', 'MEAN', 'SDEV', 'FNOBS', 'FNOBSP', 'TMP',
                 'NOSAM', 'TAPE', 'GROUP', 'NOTRAN', 'INTOVP', 'NOINTP', 'SINTO', 'SNINT',
                 'NOBS0', 'INTOV0', 'NOINT0', 'NOBS1', 'INTOV1', 'NOINT1'):
        Dd += ['%-7s DD(BU,64), 0' % name]
    for name, n in (('FORM', 10), ('POOLID', 10), ('IT', 12), ('INTERP', 100), ('INTER0', 100),
                    ('INTER1', 100), ('IDENT0', 10), ('IDENT1', 10), ('OBS0', nobs[0]),
                    ('OBS1', nobs[1]), ('LOBS0', nobs[0]), ('LOBS1', nobs[1]), ('RES', 8), ('PSD', 2), ('SINT', 100),
                    ('SF', len(FORMS_WANT))):
        Dd += ['%-7s DD(BU,64), 0' % name, '        DR(N), (%d)' % (n - 1)]
    Dd += ['CAP     DD(BU,64), 0']
    src = '\n'.join(L) + '\n'
    for fr in FRAGMENTS:
        src += '\n! ---- decks/fortran_lib/%s ----\n' % fr
        src += open(os.path.join(LIBDIR, fr)).read()
    src += '\n' + '\n'.join(Dd) + '\n        END, START\n'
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
    w = lambda s: sym[s] // 64
    nprint = len(order)
    first = w('XIN')
    last = w('CAP') + 17 * nprint
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, 'iocs_in_driver.strap')
        with open(deck, 'w') as f:
            f.write(src)
        env = dict(os.environ, STRETCH_HALT_REPORT='1')
        r = subprocess.run(['./run_program.sh', deck, MODULE, 'PC=%d' % (sym['HALT'] // 32),
                            'DUMP=%d,%d' % (first, last - first), 'STEPS=60000000',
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
    for reg in (0, 1) + tuple(range(5, 15)):      # $2-$4: the driver's loops
        check(dump[w('XOUT') + reg] == img[first + reg], 'REGS $%d unchanged' % reg)
    check(dump[w('ERRN')] >> 40 == 0, 'FLIBER not reached (%d)' % (dump[w('ERRN')] >> 45))

    def ints(c, n, skip=0):
        return [int(c[skip + 5 * k:skip + 5 * k + 5]) for k in range(n)]
    c2 = ints(data[1], 6)
    for name, v in zip(('NOSAM', 'TAPE', 'GROUP', 'NOTRAN', 'IT', 'IT+1.0'), c2):
        got = dump[sym[name] // 64 if '+' not in name else w('IT') + 1]
        check(got == iword(v), 'READ 100 (16I5) card 2: %s = %016x, the integer %d %016x'
              % (name, got, v, iword(v)))
    check([dump[w('FORM') + k] for k in range(10)] == a8_words(data[0]),
          'READ 400 (10A8) card 1: FORM = %r' % data[0].rstrip())
    check([dump[w('POOLID') + k] for k in range(10)] == a8_words(data[2]),
          'READ 400 card 3: POOLID = %r' % data[2].rstrip())
    c4 = ints(data[3], 3, 5)
    check([dump[w('INTOVP')], dump[w('NOINTP')], dump[w('INTERP')]] == [iword(v) for v in c4],
          'READ 101 card 4 (5X,15I5/((16I5))): INTOVP, NOINTP, INTERP(1) = %s' % c4)
    for s in range(2):
        cs = ints(data[4 + s], 3 + int(data[4 + s][10:15]))
        got = [dump[w('NOBS%d' % s)], dump[w('INTOV%d' % s)], dump[w('NOINT%d' % s)]] + \
              [dump[w('INTER%d' % s) + k] for k in range(len(cs) - 3)]
        check(got == [iword(v) for v in cs], 'READ 100 card %d: NOBS, INTOV, NOINT, INTER = %s'
              % (5 + s, cs))
    import check_fortran_iocs_out as O
    texts = O.tape_values()
    idents = O.tape_idents()
    exact = 0
    worst = D(0)
    for s in range(2):
        check([dump[w('IDENT%d' % s) + k] for k in range(10)] == a8_words(idents[s].ljust(80)),
              'READ(TAPE,100) IDENT, sample %d: %r' % (s + 1, idents[s]))
        bad = []
        for k, x in enumerate(texts[s]):
            got = fp_value(dump[w('OBS%d' % s) + k])
            u = units(got, D(x)) if got is not None else D('Infinity')
            worst = max(worst, u)
            exact += dump[w('OBS%d' % s) + k] == fword(D(x))
            if u > 1:
                bad.append((k + 1, x, got))
        check(not bad, 'READ(TAPE,FORM) sample %d: all %d observations within 1 unit of the '
              'punched decimal under the run-time FORMAT %r%s'
              % (s + 1, len(texts[s]), data[0][:8], (': ' + str(bad[:5])) if bad else ''))
    check(exact == 275, 'OBSERVATIONS: worst %.3f units; %d of 275 equal to the word nearest '
          'the punched decimal' % (worst, exact))
    out = [l.rstrip('\n') for l in open(DECK + '.output')]
    cap = w('CAP')
    for t, (q, no) in enumerate(sorted(MEAN_LINES.items())):
        got = decode_line([dump[cap + 17 * t + j] for j in range(17)]).rstrip()
        want = out[no - 1].rstrip()
        ok = len(got) == len(want) and all(p in ('?', o) for p, o in zip(want, got))
        check(ok, 'DATA check, test %d: the model\'s MEAN and SD printed %r, output line %d %r'
              % (q, got, no, want))
    got = [dump[w('SINTO')], dump[w('SNINT')]] + [dump[w('SINT') + k] for k in range(40)]
    check(got == [iword(v) for v in [5, 40] + POOL],
          'SYNTHETIC READ 101 over three cards: "/" and the rescan from ((16I5)) give '
          'INTOVP 5, NOINTP 40, INTERP 101..140')
    for k, (kind, v) in enumerate(FORMS_WANT):
        got = dump[w('SF') + k]
        if kind == 'I':
            ok = got == iword(v)
        elif kind == 'A':
            ok = got == a8word(v)
        else:
            gv = fp_value(got)
            ok = gv is not None and units(gv, v) <= 1
        check(ok, 'SYNTHETIC p.13 form %d under %s: %016x, want %s' % (k + 1, FORMS_FMT, got, v))
    print('check_fortran_iocs_in: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
