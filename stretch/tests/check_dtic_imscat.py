#!/usr/bin/env python3
"""check_dtic_imscat.py -- MITRE's electromagnetic scattering program IMSCAT
(DTIC AD0685715, 1968): 14 FORTRAN IV units compiled by strap/fortran4 and two
STRAP subprograms assembled by strap/strap2, run together on the report's
example, the sphere-cone-sphere, against its printed output.

The deck is decks/dtic/ad0685715_imscat.cards (1200 cards), the part of the
printed run that was read ad0685715_imscat.output (PDF pp.104-131; README
there says which lines).  Compiler, library and loader are the project's
reconstructions; VECMUL and DUMP are MITRE's own machine code sources.

INPUT, RECONSTRUCTED.  The report prints no data cards.  The first page echoes
all but three things: M (each case's pages say it: 0, 1, 2, 3), the angles
(printed in the tables: 0 to 180 by 4) and the digits of BETA/RHO below .794.
BRXT = .7943954 is FITTED: at .7943950, .7943952, .7943954 the M = 1 matrix
moves by one to seven units of the last printed place, and at .7943954 all of
its transcribed values are the printed ones.  One number fits 132 values of
7 digits, and then 144 more for M = 2.

CHANGED IN THIS RUN'S COPY of the deck, never in the card file (units()):
  1. card 994 RRI(K,I) -> RR1(K,I): the listing's own slip (notes.tsv).
  2. DOUBLE PRECISION dropped, D exponents to E, DABS to ABS (BESSEL,
     GENBSL): the compiler has no double precision yet.
  3. VECMUL: LMR(U) -> LFT(U), FZ -> CM0000, F1 -> CM1111, which strap2 does
     not know.  LMR is N28-1081 p.12's "Load Multiply Register"; the *+ after
     it takes its factor there, which is what LOAD FACTOR loads.  FZ and F1 are
     in no held list; they set bit 20, the sign modifier, of an SRD.
  4. VECMUL's constant (F10)DD(U),240.0X38 -> the word whose integer is 240.
     strap2 makes one unit below it, and VECMUL then computes with 239: see the
     injection.  FINDING: IBM's STRAP II made 240 exactly.
  5. PRCSSM, for M >= 2 only a difference: a row of zeros divided by its zero
     norm is set to plain zeros.  FINDING, OPEN: without this the zeros' exponents
     grow (to +50 here), a zero with a large exponent swallows what is added to
     it, and T(1) to T(4) and the sums come out zero for M = 2 and 3; on the
     7030 they did not.  What differed there is not known: the zero-divide
     handling of FORTRAN's own mask and table of exits (C22-6751 p.23, not
     held), or the order of the compiled operations.  The printed signs of the
     zeros are evidence either way; they do not agree with ours, and are not
     compared.
TEST ROUTINE: ATAN2, a FORTRAN function on the library's ATAN.
FIOPUT keeps the last 600 lines (RING), so case M is read from a job of the
cases 0 .. M.

CHECKS
  compiles      14 FORTRAN units; strap2 and strap_asm agree on them; VECMUL
                and DUMP assemble with no message
  stops         each job ends at "no more cards", after its last case (GO TO 20)
  heading       the first page.  FINDING: it prints .794 and .00 under F where the
                library, after the NWL reports, prints 0.794 and 0.00
  M1_exact      Q1 and T(1), M = 1: every value, digit for digit
  M2_exact      Q1 and Q2, M = 2: every value (a zero's sign apart)
  M0_noise      Q1, M = 0, 60 values: within 2E-2 of the row's largest value, and
                not equal (worst 1.1E-2).  The integrand at theta = 180 degrees is
                a cancellation over sin(theta), about 1E-13, so the last bits of
                SIN and of the sum of 192 angles show.  MEASURED here: BRXT from
                .7943950 to .7943952 moves the element (2,6) of Im Q4 by 1E-3 and
                to .7943960 by 1E-2, where the M = 1 values move by 1E-6 of
                themselves.  An INFERENCE that the report's values carry the same
                noise; the library's SIN is not IBM's
  M3_sums       the accumulated sums of all four cases, 0 to 60 degrees, 112 values:
                within 1E-5 of themselves (M = 0's noise is in them)

INJECTIONS, OBSERVED on the emulator 2026-12-24 (--inject NAME):
  dd240     strap2's word for (F10)DD(U),240.0X38      M3_sums (2.5 of itself apart)
  zero_row  change 5 left out                          M3_sums (1.6)
  f1        F1(BU,1,8),RFGGF+0.20 -> FZ                M3_sums (3.1)
  n2f1i     VECMUL, N2F1I: LMR(U),0.0($12) -> 1.0      M3_sums (.31)
  simpson   SMULSS(2) = 12.0 -> 14.0                   M1_exact, M2_exact, M0_noise,
                                                       M3_sums
The first four act after the matrices compared here are printed, so only the
sums see them.
4 to 18M instructions a job, 4 jobs, 44M in all.  Passes on the emulator; not yet run on the
Bluespec model.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'strap')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fortran4                                                  # noqa: E402
from fortran4 import assembly                                    # noqa: E402
from fortran4.common import int_word                             # noqa: E402
import fortran4_job as fj                                        # noqa: E402

DECK = os.path.join(HERE, '..', 'decks', 'dtic', 'ad0685715_imscat')
BRXT = '.7943954'
KEEP = 600                          # printed lines kept, the last
ATAN2 = """      FUNCTION ATAN2(Y,X)
      IF(X)20,10,30
   10 ATAN2 = SIGN(1.5707963267949,Y)
      RETURN
   20 ATAN2 = ATAN(Y/X)+SIGN(3.1415926535898,Y)
      RETURN
   30 ATAN2 = ATAN(Y/X)
      RETURN
      END"""
ZERO_ROW = ['      IF(SUM1)87,85,87', '   85 DO 86 K = 1,NBGR', '      RR1(NROW,K) = 0.0',
            '      RI1(NROW,K) = 0.0', '   86 CONTINUE', '      GO TO 100', '   87 CONTINUE']
STRAP_OPS = [(' LMR(U),', ' LFT(U),'), (' FZ(BU,', ' CM0000(BU,'), (' F1(BU,', ' CM1111(BU,')]
CON240 = 'TWFRTY  DD(BU,64,8), (8)%022o' % int_word(240)
RING = [("        V+I, $2, 17.0\n        SV, $2, PRX\n",
         "        V+I, $2, 17.0\n        KVI, $2, %d.0\n        BXL, FIOPR\n        LVI, $2, %d.0\n"
         "FIOPR   SV, $2, PRX\n" % (fj.PRINT + 17 * KEEP, fj.PRINT))]
# name: (old, new) in the card file, or a word units() knows
INJ = {
    'dd240': 'strap2\'s own word for (F10)DD(U),240.0X38',
    'zero_row': 'change 5 left out',
    'f1': (' F1(BU,1,8),RFGGF+0.20', ' FZ(BU,1,8),RFGGF+0.20'),
    'n2f1i': ('N2F1I   LMR(U),0.0($12)', 'N2F1I   LMR(U),1.0($12)'),
    'simpson': ('      SMULSS(2) = 12.0', '      SMULSS(2) = 14.0'),
}
fails = []


class StrapUnit:
    def __init__(self, name, strap):
        self.name, self.strap, self.ph21 = name, strap, []


def units(inject=None):
    text = open(DECK + '.cards').read()
    if isinstance(INJ.get(inject), tuple):
        assert text.count(INJ[inject][0]) == 1, inject
        text = text.replace(*INJ[inject])
    out = []
    for ctl, first, cards in fortran4.split_deck(text.rstrip('\n').split('\n')):
        new = []
        if ctl.rstrip().endswith('SUBTYPE,STRAP'):
            for c in cards:             # column 1 is the class; ' begins a comment
                s = c[1:].split("'")[0].rstrip()
                for a, b in STRAP_OPS:
                    s = s.replace(a, b)
                new.append(CON240 if '240.0X38' in s and inject != 'dd240' else s)
            name = next(c[1:9].strip() for c in cards if ' ENTER,' in c)
            out.append(StrapUnit(name, '\n'.join(new) + '\n'))
            continue
        drop = False
        for c in cards:
            if c.startswith('      DOUBLE PRECISION') or drop and c[5:6] not in ' ':
                drop = True
                new.append('C')
                continue
            drop = False
            if c[:1] != 'C':
                c = c.replace('RRI(K,I)', 'RR1(K,I)').replace('DABS(', 'ABS(')
                c = re.sub(r'(\d\.\d*)D(-?\d)', r'\1E\2', c)
            if c == '      DO 88 K = 1,NBGR' and inject != 'zero_row':
                new += ZERO_ROW
            new.append(c)
        while new[-2:] == ['      END', '      END']:
            new.pop()                   # PRINTM's second END card
        out += fortran4.compile_cards(new, first)
    return out


def data(cases, brxt=BRXT):
    f = '%12.1f'
    ang = [f % (4 * k) for k in range(46)]
    return ['%12d%12d%12d%12d%12d' % (cases, 6, 3, 9, 46), '%12s%12s%12s' % ('1.0', brxt, '15.0'),
            ''.join(f % m for m in range(cases)), '%12d' % 64 * 3] + \
           [''.join(ang[k:k + 6]) for k in range(0, 46, 6)]


def run(us, cases):
    job = fj.Job(us, data(cases), lib_sub=RING)
    job.run('DticImscat', [(fj.PRINT, 17 * KEEP)], steps=60000000)
    if not job.halted:
        print(job.out[-600:])
        return job, []
    n = ((job.core[int(job.sym['PRX'])] >> 46) - fj.PRINT) // 17
    ks = [k for k in list(range(n, KEEP)) + list(range(n)) if job.core[fj.PRINT + 17 * k] != 0xAAAAAAAAAAAAAAAA]
    return job, [fj.decode_line([job.core[fj.PRINT + 17 * k + i] for i in range(17)]).rstrip() for k in ks]


def check(ok, name, what):
    print('%s %s: %s' % ('PASS' if ok else 'FAIL', name, what))
    if not ok:
        fails.append(name)


def pages():
    out = {}
    for l in open(DECK + '.output'):
        l = l.rstrip('\n')
        if l.startswith('#PAGE'):
            cur = out.setdefault(int(l.split()[1]), [])
        else:
            cur.append(l)
    return out


def fields(l):
    """The numbers of a table line, after its ROW n or its angle."""
    return [l[k:k + 15].strip() for k in range(10 if ' ROW' in l[:5] else 15, len(l), 15)]


def pairs(want, got):
    """(printed, here) for every number under each heading of want, found in
    the LAST such table of the job."""
    out, at = [], None
    for l in want:
        if l[:1] in '01' and ' ROW' not in l[:5]:
            hits = [k for k, g in enumerate(got) if g[1:].strip() == l[1:].strip()]
            if l.startswith('0CLASS') or not hits:
                if not hits:
                    return [(l, None)]
            at = hits[-1]
            continue
        key = l[:10] if ' ROW' in l[:5] else l[:15].strip().lstrip('0')
        g = next(g for g in got[at + 1:] if g[:15].strip().lstrip('0') == key or g[:10] == key)
        out += list(zip(fields(l), fields(g)))
    return out


def same(a, b):
    """Digit for digit; ? in the transcription matches anything, and a zero's
    sign is not compared."""
    if re.fullmatch(r'-?\.000000E 00', a) and re.fullmatch(r'-?\.000000E 00', b):
        return True
    return b is not None and len(a) == len(b) and all(x == y or x == '?' for x, y in zip(a, b))


def exact(name, want, got, what):
    ps = pairs(want, got)
    bad = [p for p in ps if not same(*p)]
    check(not bad, name, '%d values of %s, %d not as printed %s' % (len(ps), what, len(bad), bad[:3]))


def main(inject=None):
    us = units(inject)
    four = [u for u in us if not isinstance(u, StrapUnit)]
    diff = sum(len(assembly.second_opinion(u.strap, assembly.assemble(u.strap).image.words)) for u in four)
    check(len(four) == 14 and len(us) == 16 and not diff, 'compiles',
          '%d FORTRAN units and %d STRAP subprograms, %d words apart' % (len(four), len(us) - len(four), diff))
    us += fortran4.compile_cards(ATAN2.split('\n'))
    P = pages()
    jobs = {m: run(us, m + 1) for m in range(4)}
    check(all(j.stop == 'no more cards' for j, _ in jobs.values()), 'stops',
          ', '.join('%s after %s' % (j.stop, j.steps) for j, _ in jobs.values()))
    if any(not g for _, g in jobs.values()):
        return
    got = [l for l in jobs[0][1] if l.strip()][1:]
    want = [l.replace('  .794', ' 0.794') for l in P[104]]
    want[4] = want[4][:44] + '1' + want[4][45:]        # this job has one case, the report's 4
    check(got[:len(want)] == want, 'heading', '%d lines, .794 and the number of cases apart' % len(want))
    exact('M1_exact', P[111] + P[114], jobs[1][1], 'Q1 and T(1), M = 1')
    exact('M2_exact', P[118], jobs[2][1], 'Q1 and Q2, M = 2')
    worst = 0
    ps = pairs(P[105], jobs[0][1])
    for k in range(0, len(ps), 6):
        top = max(abs(float(a)) for a, _ in ps[k:k + 6])
        worst = max([worst] + [abs(float(a) - float(b)) / top for a, b in ps[k:k + 6]])
    check(0 < worst < 2e-2, 'M0_noise', '%d values, the worst %.1e of its row' % (len(ps), worst))
    ps = pairs(P[131], jobs[3][1])
    off = [abs(float(b.replace(' ', '+')) / float(a.replace('?', '5')) - 1) for a, b in ps]
    check(max(off) < 1e-5, 'M3_sums', '%d values, %d digit for digit, the worst %.1e of itself apart'
          % (len(ps), sum(same(*p) for p in ps), max(off)))


if __name__ == '__main__':
    if '--inject' in sys.argv:
        for name in sys.argv[sys.argv.index('--inject') + 1:] or INJ:
            fails.clear()
            print('INJECT %s: %s' % (name, INJ[name]))
            main(name)
            print('  failed:', ', '.join(fails))
        sys.exit(0)
    main()
    print('ALL CHECKS PASSED' if not fails else 'FAILED: ' + ', '.join(fails))
    sys.exit(1 if fails else 0)
