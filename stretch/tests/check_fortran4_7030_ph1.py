#!/usr/bin/env python3
"""check_fortran4_7030_ph1.py -- the tables of PH1 of the 7030 FORTRAN IV compiler
(decks/fortran4_7030_ph1.smac): PH2-3's text to SMAC I cards, against the host's
strap/fortran4/smacgen.py, column for column, each given the host's PH2-3 text.

>>> Both are RECONSTRUCTIONS, one written from the other: agreement says nothing
>>> of IBM's compiler. <<<

GREEN on the emulator 2026-12-25; it runs the emulator's binary itself, NOT YET ANYTHING ON
THE BLUESPEC MODEL (check_fortran4_7030_model.py is for that).  The checks are D, the decks and
example programs; F, the other forms.

INJECTIONS, OBSERVED 2026-12-25 (--sub OLD NEW, one change in the phase's source):
  63 characters let on a card (MLIM 7.56): D F.
  TST put out where the indicators are set already: D F.
  no exit before the first statement function: D F.
  a library routine's label filled to four letters: D F.
  NOT CAUGHT, and nothing can tell: REM's constants made in another order (MRE1 a NOP): the LOD
      and DIV before it have already put both in the pool.
"""
import sys

import check_fortran4_7030_lib as L
import check_fortran4_7030_ph23 as P
import check_fortran4_smac
from fortran4 import expand, glean, index, smacgen, syntax

GOOD = P.GOOD + [check_fortran4_smac.CALLS, '''
SUBROUTINE S(ALPHAB,B)
COMMON /BLK1/X(3),Y,/Q/Z,//W(5)
DATA X(1)(1HA),(X(3)),Z(2.,3.)
DIMENSION T(9)
DATA T(3)(1.),T(5)(5.,6.)
P(ARG1,ARG2) = ARG1*ARG2
V(ARG1) = P(ARG1,2.)
Y = P(X(1),1.0)+V(1.)+1.00+.1E1+FLOAT(1)
CALL IOX
CALL FIOX1(1H1,17H12345678901234567,8HABCDEFGH)
STOP
END
''', '''
COMMON A
A = 1.
END
''']


def host(cards):
    ph23 = index.run(expand.run(glean.run(syntax.run(cards))))
    return ph23, smacgen.smac_cards(ph23)


def main():
    p = L.phase('ph1', L.substitution(sys.argv))
    bad, steps, n, us = [], 0, 0, L.units()
    for name, u in us:
        r, got = L.run_ph1(p, u.ph23)
        want = smacgen.smac_cards(u.ph23)
        steps, n = steps + r.steps, n + len(want)
        if got != want:
            bad.append('%s (code %d): %s' % (name, r.err, L.difference(got, want)[:300]))
    L.result(not bad, 'the decks and example programs: %d units, %d SMAC cards, %d instructions%s'
             % (len(us), n, steps, ''.join('\n  ' + b for b in bad[:5])))
    bad = []
    for k, t in enumerate(GOOD):
        inp, want = host(L.program(t))
        r, got = L.run_ph1(p, inp)
        if got != want:
            bad.append('program %d (code %d): %s' % (k, r.err, L.difference(got, want)[:300]))
    L.result(not bad, '%d programs of other forms%s' % (len(GOOD), ''.join('\n  ' + b for b in bad)))
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
