#!/usr/bin/env python3
"""check_fortran4_reports.py [kolmogorov | bichi | necklace] [--sub MODULE OLD
NEW] -- three more real 7030 FORTRAN IV decks COMPILED by strap/fortran4, RUN
on their transcribed data, and their printed output compared with the
reports' (decks/fortran/, tests/verify_fortran_decks.py).

  Kolmogorov  AD0665291, NWL 1968: complete but for the plot package
  BI-CHI      AD0663887, NWL 1967: complete but for the plot package
  NECKLACE    LA-3115-MS, LASL: the parameter block; then its missing sort and
              spline routines stop it

The library is decks/fortran_lib's as it stands.  STAND-INS (test side, below,
in FORTRAN and compiled with the deck; never the library's): the NWL routines
GRF, CRTID, GRSI, SETIT do nothing; MOVE fills and SEND copies, as the decks'
use of them implies; INTVL, the timer, gives 0.; LASL's MAXV, SORTB, SPLIN1,
SPLIN2 stop the run.

STORAGE NOT LOADED IS ZERO here.  BI-CHI prints C2(15), which it never sets;
the report shows 9.99999999+614 there, so the 7030 had put something large
in it.

ALLOWED DIFFERENCES, each pinned by its count; a '?' in a transcription
matches anything:
  absent    RANGE OVERFLOW, written by GRF
  time      the running times, INTVL's
  FREQ      Kolmogorov's F(J) and the two columns computed from it: the
            library's FREQ is Phi, NWL's is not: within 2.5E-6
            (fortran_bss_plan.md R3 finding 1)
  ln 1      Kolmogorov run 2's MINIMUM: .43231173E-14 there, .53290705E-14
            here (ALOG is C22-6578's printed code, not IBM's library's)
  comma     Kolmogorov's CRT headings: a comma after FREQUENCY where the
            listing of the deck has a period (decks/fortran/README.md)
  EOF line  the library's EOF ON $READER at the end of Kolmogorov, which its
            report does not show (BI-CHI's does, and there it agrees)
  C2(15)    BI-CHI's unset word
Everything else is the report's, character for character: among it
Kolmogorov's U(J) to 11 decimals and BI-CHI's 100 values of Q to 8 digits.

NECKLACE: every line to the end of the parameter block, FORMAT 10's scale
factors and all; then PWR calls SORTB.  A blank numeric field is plus zero in
its run (iocs_in.strap's IOBLZ).  Card 44's semicolon is read as a comma
(check_fortran4_decks.py).

GREEN RUN 2026-12-24 on the functional emulator only, NOT YET RUN ON THE
BLUESPEC MODEL: Kolmogorov 905,000 instructions, BI-CHI 2,193,355, NECKLACE
286,492.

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
  I15 STOP calls the good stop: 1 FAIL, NECKLACE.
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


ABSENT = ('0RANGE OVERFLOW',)
REPORTS = {
    'kolmogorov': dict(deck='ad0665291_kolmogorov', stand=NWL, readers=(2,),
                       want={'absent': 18, 'EOF line': 1, 'time': 1, 'comma': 8, 'FREQ': 36,
                             'ln 1': 1}),
    'bichi': dict(deck='ad0663887_bichi', stand=NWL, readers=(5,),
                  want={'absent': 11, 'time': 2, 'C2(15)': 2}),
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
        job = J.Job(units, cards=read(r['deck'], '.data'), readers=r['readers'], fill=0)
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
        if at == len(got) - 1 and got[at] == '0 EOF ON $READER':
            count['EOF line'] = 1
            at += 1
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
    assert 'I=1;N' in cards[43]
    cards[43] = cards[43].replace('I=1;N', 'I=1,N')
    units = J.fortran4.compile_deck(cards) + J.compile_text(LASL)
    job = J.Job(units, cards=read('la3115_necklace', '.data')[1:], readers=(10,), fill=0,
                blank_plus=True)
    job.run('StretchFortran4NecklaceTb', [(J.PRINT, 17 * 60)])
    check(job.halted and job.stop == '$ABEOJ', 'necklace: ran to %s in a missing routine (%s steps)'
          % (job.stop, job.steps))
    if not job.halted:
        return
    want = [l for l in read('la3115_necklace', '.output') if not l.startswith('#')]
    end = [k for k, l in enumerate(want) if l.startswith(' MISC.')][0] + 2
    got = job.lines()
    bad = ['line %d: %r, want %r' % (k, g, w) for k, (w, g) in enumerate(zip(want[:end], got), 1)
           if not matches(w, g)]
    check(not bad and len(got) == end, 'necklace: %d lines, all to the end of the parameter block, '
          'as the report prints them%s' % (len(got), ' -- ' + '; '.join(bad[:4]) if bad else ''))


if __name__ == '__main__':
    sys.exit(main())
