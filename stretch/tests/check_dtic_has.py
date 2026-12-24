#!/usr/bin/env python3
"""check_dtic_has.py -- NWL's helicopter armament suppression program (DTIC
AD0642369, 1966), a real 7030 FORTRAN IV deck, compiled by strap/fortran4 and
run on its report's example.

The deck is decks/fortran/ad0642369_has.cards (177 cards: a main program and
the subroutine HAS), the printed run ad0642369_has.output (PDF p.20, printed
p.C-1).  The compiler, the loader and the library are the project's
reconstructions; what is checked is that IBM's user's program prints what it
printed on the 7030.

INPUT.  The report prints no data cards, only the card layout (PDF p.19).  All
the inputs but three are echoed by the run; CARDS below puts them in the
layout's columns.  RECONSTRUCTED, not echoed:
  TOL   1.0.  The two printed results hold it between .75 and 1.25
        (0.5 gives 5.2 and 5.4, 1.5 gives 3.1 and 5.0).
  NAX, NAY   3 and 3.  From (1, 1) up every choice prints 3.7 and 4.8;
        (0, 0) gives 3.4 and 4.4.
TEST ROUTINES for what the deck calls and does not hold: ERF from the
library's FREQ, ERF(X) = 2 FREQ(X sqrt 2) - 1; SETIT does nothing; INTVL gives
0, so the RUNNING TIME line is not compared beyond its text.

CHECKS
  listing_compiles   the two units, through both assemblers alike
  run_ends           at $EOJ, RETURN in the main program with IRUN = 1
  printed_page       every line of the page as printed, column by column
  results            EXPECTED NUMBER OF SUPPRESSIONS 3.7 and, with the option, 4.8
  186,780 instructions.

INJECTIONS, OBSERVED on the emulator 2026-12-24 (--inject runs them again):
  IF(X-XDEL) 3,3,4 -> 4,3,3          printed_page, results (9.9 and 13.4)
  IW= SUM*FN -> SUM                  printed_page, results (3.7 and 3.7)
  F8.3 -> F7.3 in FORMAT 22          printed_page
  BX=(3.5*SIGBX).. -> (2.5*SIGBX)    nothing: two results of two figures do not
                                     see the outer cells of a burst
Passes on the emulator; not yet run on the Bluespec model.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'strap')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fortran4                                                  # noqa: E402
from fortran4 import assembly                                    # noqa: E402
import fortran4_job as fj                                        # noqa: E402

DECK = os.path.join(HERE, '..', 'decks', 'fortran', 'ad0642369_has')
# FORMAT 3: I2,3X,I3,3X,I4,2X,I4,2X,I4,3X,4(I3,2X),F5.2,2X,F5.2,3X,F6.3,3X,I3 /
#           I3,2X,F10.0,3X,F10.0,2X,4(F7.3,2X)..,3X,I1
CARDS = ['%2d   %3d   %4d  %4d  %4d   %3d  %3d  %3d  %3d  %5s  %5s   %6s   %3d'
         % (1, 45, 120, 9000, 1000, 4, 7, 3, 3, '10.', '6.', '1.', 45),
         '%3d  %10s   %10s  %7s  %7s  %7s  %7s   %1d'
         % (14, '-8.', '11.', '10.', '8.', '8.', '6.', 1)]
ROUTINES = """      FUNCTION ERF(X)
      ERF = 2.*FREQ(1.4142135623731*X)-1.
      RETURN
      END
      SUBROUTINE SETIT
      RETURN
      END
      SUBROUTINE INTVL(T)
      T = 0.
      RETURN
      END"""
# (text of the card file, its replacement, the checks seen to fail)
INJ = [
    ('      IF(X-XDEL) 3,3,4'.replace('      IF', '    2 IF'), '    2 IF(X-XDEL) 4,3,3',
     ['printed_page', 'results']),
    ('      BX=(3.5*SIGBX)/XDEL-.5', '      BX=(2.5*SIGBX)/XDEL-.5', []),
    ('      IW= SUM*FN', '      IW= SUM', ['printed_page', 'results']),
    ('     6 43H OF BULLETS IN EACH BURST IN Y-DIRECTION IS F8.3,5H FEET//',
     '     6 43H OF BULLETS IN EACH BURST IN Y-DIRECTION IS F7.3,5H FEET//', ['printed_page']),
]
fails = []


def check(ok, name, what):
    print('%s %s: %s' % ('PASS' if ok else 'FAIL', name, what))
    if not ok:
        fails.append(name)


def main(sub=None):
    text = open(DECK + '.cards').read()
    if sub:
        assert text.count(sub[0] + '\n') == 1, sub
        text = text.replace(sub[0] + '\n', sub[1] + '\n')
    units = fortran4.compile_deck(text.rstrip('\n').split('\n'))
    diff = sum(len(assembly.second_opinion(u.strap, assembly.assemble(u.strap).image.words)) for u in units)
    check(len(units) == 2 and not diff,
          'listing_compiles', '%d units, %d words apart between strap2 and strap_asm' % (len(units), diff))
    units += fortran4.compile_cards(ROUTINES.split('\n'))
    job = fj.Job(units, CARDS)
    job.run('DticHas', [(fj.PRINT, 17 * 60)])
    check(job.stop == '$EOJ', 'run_ends', 'at %s after %s steps' % (job.stop, job.steps))
    if job.stop is None:
        print(job.out[-800:])
        return
    want = [l.rstrip('\n') for l in open(DECK + '.output') if not l.startswith('#')]
    got = [l.rstrip() for l in job.lines()]
    bad = 0
    for k in range(max(len(want), len(got))):
        w = want[k] if k < len(want) else None
        g = got[k] if k < len(got) else None
        if w and w.startswith('0RUNNING TIME') and g:
            w, g = w[:27], g[:27]
        if w != g:
            bad += 1
            print('   line %d printed %r\n            here %r' % (k + 1, w, g))
    check(not bad, 'printed_page', '%d lines, %d not as printed' % (len(want), bad))
    res = [l.split('=')[1].strip() for l in got if l.startswith('0EXPECTED')]
    check(res == ['3.7', '4.8'], 'results', 'EXPECTED NUMBER OF SUPPRESSIONS %s' % ' and '.join(res))


if __name__ == '__main__':
    if '--inject' in sys.argv:
        for old, new, seen in INJ:
            fails.clear()
            print('INJECT %s -> %s' % (old.strip(), new.strip()))
            main((old, new))
            print('  failed: %s; recorded: %s' % (fails, seen))
        sys.exit(0)
    main()
    print('ALL CHECKS PASSED' if not fails else 'FAILED: ' + ', '.join(fails))
    sys.exit(1 if fails else 0)
