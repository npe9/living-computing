#!/usr/bin/env python3
"""check_fortran4_reports.py [kolmogorov | bichi | necklace] [--sub MODULE OLD
NEW] -- three more real 7030 FORTRAN IV decks COMPILED by strap/fortran4, RUN
on their transcribed data, and their printed output compared with the
reports' (decks/fortran/, tests/verify_fortran_decks.py).

  Kolmogorov  AD0665291, NWL 1968: complete but for the plot package
  BI-CHI      AD0663887, NWL 1967: complete but for the plot package
  NECKLACE    LA-3115-MS, LASL: the parameter block; then its missing spline
              routines stop it

STAND-INS (test side, below, in FORTRAN and compiled with the deck; never the
library's): the NWL routines GRF, CRTID, GRSI, SETIT do nothing; MOVE fills
and SEND copies, as the decks' use of them implies; INTVL, the timer, gives
0.; SIN and COS stop the run (no run here reaches them); EXP and RPOWR, a
series, for NECKLACE's one cube root; MAXV, SORTB, SPLIN1, SPLIN2 stop it.

THE LIBRARY'S COPY IS CHANGED IN ONE PLACE FOR THESE RUNS (NOLEADING): under
Fw.d with w = d+1 a positive value below 1 loses the 0 before its point, as
Kolmogorov prints .2510053769633 under F14.13; decks/fortran_lib/iocs_out
stops there (no room).  A FINDING for the library.

STORAGE NOT LOADED IS ZERO here.  BI-CHI prints C2(15), which it never sets;
the report shows 9.99999999+614 there, so the 7030 had put something large
in it.

ALLOWED DIFFERENCES, each pinned by its line; a '?' in a transcription
matches anything:
  - lines written by GRF and by MCP (RANGE OVERFLOW, EOF ON $READER): absent;
  - the running times;
  - a blank F or E field reads as MINUS zero on the 7030 and prints
    -.000000: the library reads +0 (decks/fortran/README.md notes the print);
  - Kolmogorov's F(J) and what is computed from it: the library's FREQ is
    Phi, NWL's is not: within 2.5E-6 (fortran_bss_plan.md R3 finding 1);
  - Kolmogorov run 2's MINIMUM, ln(1.): .43231173E-14 there, .53290705E-14
    here (ALOG is C22-6578's printed code, not the library's);
  - Kolmogorov's CRT headings print a comma after FREQUENCY where the listing
    of the deck has a period (decks/fortran/README.md);
  - BI-CHI's C2(15).
Everything else is the report's, character for character: among it
Kolmogorov's U(J) to 11 decimals and BI-CHI's 100 values of Q to 8 digits.

NECKLACE: FORMAT 10 has scale factors (1P8E14.6), which the library does not
build, so the card is changed to E14.7, the same seven digits without the
shift, and the numbers are compared, not the lines.  Card 44's semicolon is
read as a comma (check_fortran4_decks.py).

GREEN RUN 2026-12-24 on the functional emulator only, NOT YET RUN ON THE
BLUESPEC MODEL: Kolmogorov 903,034 instructions, BI-CHI 2,171,908, NECKLACE
284,794.

INJECTIONS, OBSERVED 2026-12-24 (--sub; the numbers are
check_fortran4_language.py's list).  Caught:
  I3  a DO that stops before its last value: 7 FAILs, all three decks.
  I5  the fixed point product in single precision: 2 FAILs, Kolmogorov (100
      lines).
  I9  a-b computed as b-a when b is the harder operand: 4 FAILs, Kolmogorov
      (2 lines) and BI-CHI, which ends in FLIBER.
  I14 a card not filled out to column 72 before its continuation: 1 FAIL,
      Kolmogorov (6 lines, alphameric fields that cross a card).
  I7  EQUIVALENCE offsets negated: the compiler refuses the deck.
The rest change nothing here.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
import fortran4_job as J                                         # noqa: E402
from check_fortran4_language import inject                       # noqa: E402

DECKS = os.path.join(HERE, '..', 'decks', 'fortran')
NOLEADING = [('''        BB, IOCBF, IOCF6
        V+I, $5, 1.0
''', '''        BB, IOCBF, IOCF6
        LV, $3, IOFW
        V-I, $3, 1
        KV, $3, IOFD
        BXE, IOCF6                      !w = d+1: no room for the 0
        V+I, $5, 1.0
''')]

NWL = """
      SUBROUTINE GRF(A1,A2,A3,A4,A5,A6,A7,A8,A9,B1,B2,B3,B4,B5,B6,B7,B8,
     1B9,C1)
      RETURN
      END
      SUBROUTINE MOVE(V,A,N)
C     N WORDS OF A BECOME V
      DIMENSION A(2)
      DO 1 I=1,N
    1 A(I)=V
      RETURN
      END
      SUBROUTINE SEND(N,A,B)
C     N WORDS OF A ARE COPIED TO B
      DIMENSION A(2),B(2)
      DO 1 I=1,N
    1 B(I)=A(I)
      RETURN
      END
      SUBROUTINE SETIT
      RETURN
      END
      SUBROUTINE CRTID(A)
      RETURN
      END
      SUBROUTINE GRSI(A,B,C,D)
      RETURN
      END
      SUBROUTINE INTVL(T)
      T=0.
      RETURN
      END
      FUNCTION SIN(X)
      STOP
      END
      FUNCTION COS(X)
      STOP
      END
"""
LASL = """
      SUBROUTINE MAXV(U,I1,N,I,UM)
      STOP
      END
      SUBROUTINE SORTB(N,T,P)
      STOP
      END
      SUBROUTINE SPLIN1(T,P,N,W,G,I,A,B)
      STOP
      END
      SUBROUTINE SPLIN2(T,P,N,W,X,Y)
      STOP
      END
      FUNCTION EXP(X)
C     A SERIES ON X/2**10, SQUARED TEN TIMES
      Y=X/1024.
      S=1.
      T=1.
      DO 1 I=1,10
      T=T*Y/FLOAT(I)
    1 S=S+T
      DO 2 I=1,10
    2 S=S*S
      EXP=S
      RETURN
      END
      FUNCTION RPOWR(A,B)
      RPOWR=EXP(B*ALOG(A))
      RETURN
      END
"""


def read(name, ext):
    return [l.rstrip('\n') for l in open(os.path.join(DECKS, name + ext))]


def matches(want, got):
    return len(want) == len(got) and all(w in ('?', g) for w, g in zip(want, got))


def same_but(want, got, places):
    """Equal in every field but the numbered ones (from 0); places: {field:
    tolerance}."""
    a, b = want.split(), got.split()
    if len(a) != len(b):
        return False
    for k, (x, y) in enumerate(zip(a, b)):
        if matches(x, y):
            continue
        if k not in places:
            return False
        lo, hi = float(x.replace('?', '0')), float(x.replace('?', '9'))
        if not lo - places[k] <= float(y) <= hi + places[k]:
            return False
    return True


def reason(want, got, table):
    """Why a line may differ, or None."""
    if matches(want.replace('-.000000 ', '0.000000 ').replace('-.000000', '0.000000'), got) or \
            matches(want.replace('-.00000000E 00', ' .00000000E 00'), got):
        return 'minus zero'
    if 'IN SECONDS =' in want and want.split('=')[0] == got.split('=')[0]:
        return 'time'
    if want[:1] == '$' and matches(want.replace('FREQUENCY,', 'FREQUENCY.'), got):
        return 'comma'
    if re.match(r' +\d+ +-?[\d.]+ +\d+ +-?\d?\.\d+ ', want) and table and \
            same_but(want, got, {4: 2.5e-6, 6: 2.5e-6, 7: 2.5e-6}):
        return 'FREQ'
    if 'MINIMUM =   .43231173E-14' in want and \
            matches(want.replace('.43231173E-14', '.53290705E-14'), got):
        return 'ln 1'
    if matches(re.sub(r'9\.99999999\+[\d?]{3}', ' .00000000E 00', want), got):
        return 'C2(15)'
    return None


ABSENT = ('0RANGE OVERFLOW', '0 EOF ON $READER')
REPORTS = {
    'kolmogorov': dict(deck='ad0665291_kolmogorov', stand=NWL, readers=(2,),
                       want={'absent': 18, 'minus zero': 4, 'time': 1, 'comma': 8, 'FREQ': 36,
                             'ln 1': 1}),
    'bichi': dict(deck='ad0663887_bichi', stand=NWL, readers=(5,),
                  want={'absent': 12, 'minus zero': 2, 'time': 2, 'C2(15)': 2}),
}


def main():
    args, fails = sys.argv[1:], []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    if '--sub' in args:
        i = args.index('--sub')
        inject(*args[i + 1:i + 4])
        del args[i:i + 4]
    for name, r in REPORTS.items():
        if args and name not in args:
            continue
        units = J.fortran4.compile_deck(read(r['deck'], '.cards')) + J.compile_text(r['stand'])
        job = J.Job(units, cards=read(r['deck'], '.data'), readers=r['readers'], fill=0,
                    lib_sub=NOLEADING)
        job.run('StretchFortran4%sTb' % name.capitalize(), [(J.PRINT, 17 * 500)])
        check(job.halted and job.stop == 'no more cards',
              '%s: ran to %s (%s steps)' % (name, job.stop, job.steps))
        if not job.halted:
            print(job.out[-600:])
            continue
        want = [l for l in read(r['deck'], '.output') if not l.startswith('#')]
        got, count, bad, same = job.lines(), {}, [], 0
        times = [l for l in want if '0TIME IN' in l]
        if times:           # printed on the last page of tables, before the
            want.remove(times[0])       # CRT frames the report shows after it
            want.append(times[0])
        at = 0
        for k, w in enumerate(want, 1):
            if w in ABSENT:
                count['absent'] = count.get('absent', 0) + 1
                continue
            g = got[at] if at < len(got) else ''
            at += 1
            if matches(w, g):
                same += 1
                continue
            why = reason(w, g, name == 'kolmogorov')
            if why:
                count[why] = count.get(why, 0) + 1
            else:
                bad.append((k, w, g))
        for k, w, g in bad[:10]:
            print('DIFFERS %s line %d:\n  printed %s\n  here    %s' % (name, k, w, g))
        check(not bad and at == len(got), '%s: %d lines as the report prints them, %d not, %d left over'
              % (name, same, len(bad), len(got) - at))
        check(count == r['want'], '%s: the differences allowed above, by reason: %s'
              % (name, ', '.join('%s %d' % x for x in sorted(count.items()))))
    if not args or 'necklace' in args:
        necklace(check)
    print('%d checks failed' % len(fails) if fails else 'ALL CHECKS PASSED')
    return 1 if fails else 0


def necklace(check):
    cards = read('la3115_necklace', '.cards')
    for k, old, new in ((44, 'I=1;N', 'I=1,N'), (26, '1P8E14.6/(1PE21.6,1P7E14.6)',
                                                 '8E14.7/(E21.7,7E14.7)')):
        assert old in cards[k - 1]
        cards[k - 1] = cards[k - 1].replace(old, new)
    units = J.fortran4.compile_deck(cards) + J.compile_text(LASL)
    job = J.Job(units, cards=read('la3115_necklace', '.data')[1:], readers=(10,), fill=0)
    job.run('StretchFortran4NecklaceTb', [(J.PRINT, 17 * 60)])
    check(job.halted and job.stop == '$ABEOJ', 'necklace: ran to %s in a missing routine (%s steps)'
          % (job.stop, job.steps))
    if not job.halted:
        return
    want = [l for l in read('la3115_necklace', '.output') if not l.startswith('#')]
    end = [k for k, l in enumerate(want) if l.startswith(' MISC.')][0] + 2
    got, n, bad = job.lines(), 0, []
    if len(got) != end:
        bad.append('%d lines, want %d' % (len(got), end))
    for w, g in zip(want[:end], got):
        nums = r'-?\d*\.\d+E[ +-]\d\d'
        if not re.search(nums, w):
            if w != g:
                bad.append('%r, want %r' % (g, w))
            continue
        a, b = re.findall(nums, w), re.findall(nums, g)
        if len(a) != len(b) or w[:7] != g[:7]:
            bad.append('%r, want %r' % (g, w))
            continue
        for x, y in zip(a, b):
            n += 1
            u, v = float(x.replace(' ', '')), float(y.replace(' ', ''))
            if u != v:
                bad.append('%s, want %s in %s' % (y, x, w[:7]))
    check(not bad, 'necklace: %d lines, %d numbers of the parameter block to 7 digits%s'
          % (len(got), n, ' -- ' + '; '.join(bad[:6]) if bad else ''))


if __name__ == '__main__':
    sys.exit(main())
