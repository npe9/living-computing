#!/usr/bin/env python3
"""check_fortran4_7030_ph3.py -- PH3 of the 7030 FORTRAN IV compiler (SYNTAX,
decks/fortran4_7030_ph3.smac) against the host's (strap/fortran4/syntax.py).

>>> Both are RECONSTRUCTIONS, one written from the other: agreement says nothing
>>> of IBM's compiler. <<<

GREEN on the emulator 2026-12-25; it runs the emulator's binary itself, NOT YET ANYTHING ON
THE BLUESPEC MODEL (check_fortran4_7030_model.py is for that).  The checks are D, the decks and
example programs; F, the other forms; W, the wrong statements.

INJECTIONS, OBSERVED 2026-12-25 (--sub OLD NEW, one change in the phase's source):
  an nH field may continue a name ("MIN, $9, 0, SN6" out): F.
  16.GT.L read as the number 16. (the compares with KTRUE and KFALS out): D F.
  leading zeros kept (GNU3's compare made a branch): F.
  ten continuation cards allowed: W.
  no comma before /k/ in DATA (VAL20's compare made a branch): F.
"""
import sys

import check_fortran4_7030_lib as L
from fortran4 import CompileError, syntax

# one statement each: the forms the real decks do not use
GOOD = '''
A = B
A(I,J+1) = -B**2**C*D/E + F(1,X)
X = .5E-3 + 1.E+5*2.E7-3.
L = .NOT.A.GT.B.AND.C.OR..NOT.(D.LE.1..OR.E.EQ..5)
L = 16.GT.L.OR.1.EQ.J
L = .TRUE.
L = .FALSE..OR.A.NE.-3
A = 5HA B C
A = F(1H*,2H)(,I*3H***)
X12 3 = 0 0 1 2
X5HAB = 1.
Z=000000000000012345678901
FORMAT = 3
F O R M A T (I5 , 3H A) )  
GO TO 10
GO TO 0010
GOTO(1,2,003),I
GO TO (7) ,J
GO TO N
GO TO N,(1,2)
ASSIGN 12 TO KTO
ASSIGN 3 TO TO
IF (A-B) 1,2,003
IF (A.GT.B) GO TO 7
IF (L) A(1) = 1H)
IF (L) GO TO (1,2),K
IF (L) CALL SUB(5H,,,((,.TRUE.)
IF (L) READ (5,10) A,(B(I),I=1,3)
IF(L)STOP
DO 10 I = 1,N
DO 5 J=K,20,2
DO10I=5.0
CONTINUE
PAUSE
RETURN
PRINT 10
PRINT 10,A,B(3)
PRINT FMT,A
PUNCH 5,((A(I,J),I=1,3),J=1,N,2)
READ 1,(A,B,(C(I),I=J,K)),K,(A(K))
READ (5,10)
READ(N,F) X
READ (5) A
WRITE (6,1) (A(I),B,I=1,3)
WRITE(KT)A,B
REWIND 7
BACKSPACE N
END FILE 07
SUBROUTINE S
SUBROUTINE S(A,B)
FUNCTION F(X)
REAL FUNCTION F(X,Y)
INTEGER FUNCTION FUNCTI(X)
LOGICAL FUNCTION L(X)
BLOCK DATA
CALL S
CALL S()
CALL S(A,B(1),-C,F(X,Y(3)))
COMMON A,B(3),C(2,N,3)
COMMON //A/B/C,D(2)
COMMON /X/A,B,/YY/C,/  /D
COMMON/X/A//B
DIMENSION A(1),B(N,M),C(010,2,3)
EQUIVALENCE (A,B)
EQUIVALENCE (A(1),B(2,3)),(C,D,E(5))
EXTERNAL F,G
FREQUENCY 10(1,2,3),5(7)
INTEGER A,B
REAL I
LOGICAL L1,L2
DATA A(1.0),B(2)
DATA A,B(3)(1.,-2/3/4.),C(5HHELLO),(X(I),I=1,3)(/3/0.)
DATA ((A(I,J),I=1,2),J=1,2)(/2/.TRUE.,/2/-5)
END
READX
PRINTO,A
DATA = 3
CALL = 4
REAL(I) = 5
'''.strip('\n').split('\n')
# the wrong ones, each with the code its message has
BAD = [
    (4, ' 12A  A = B'), (1, '     1A = B'), (2, '      A = B\n 1   1C'),
    (3, '      A = B\n' + '\n'.join('     %sC' % c for c in '1234567891')),
    (5, 'A = 70HABC'), (5, 'A=0H'), (6, 'IF ((A) GO TO 5'), (6, 'DATA A(B'), (7, 'A = B$C'),
    (7, 'A = .XY.'), (7, 'A = B.'), (8, 'ABCDEFG = 1'), (8, 'CALL ABCDEFG'), (8, 'REAL A,ABCDEFG'),
    (9, 'A = (B,C)'), (9, 'A = F(B+C'), (10, 'A = B C)'), (10, 'A = B+(C)D'), (11, 'A = B+-C'),
    (12, 'I = 123456789012'), (13, 'A ='), (13, 'A = B**-C'), (13, 'A = )'), (13, 'A = .OR.B'),
    (14, 'PRINT 1,(A)B'), (15, 'PRINT 1,(I=1,3)'), (15, 'PRINT 1,(A,I=1)'),
    (16, 'PRINT 1,A+B'), (16, 'PRINT 1,5'), (17, 'DO 5 I=1,2.'), (17, 'PRINT 1,(A(I),I=1,B(1))'),
    (18, 'READ (5A)B'), (18, 'REWIND 5A'), (18, 'READ (A(1),2) B'), (19, 'READ (5,2.) B'),
    (20, 'COMMON A(1.)'), (20, 'DIMENSION A(1)B'), (21, 'DIMENSION A(1,2,3,4)'),
    (22, 'EXTERNAL A(1)'), (22, 'INTEGER 5'), (22, 'SUBROUTINE S(A,1)'),
    (23, 'IF (L) DO 5 I=1,3'), (23, 'IF (L) IF (M) A=B'), (23, 'IF(L) END'), (23, 'IF(L)REAL A'),
    (24, 'DO 5 I=1,2,3,4'), (25, 'FUNCTION F'), (25, 'REAL FUNCTION F()'),
    (26, 'DIMENSION A'), (27, 'FREQUENCY A(1)'), (27, 'FREQUENCY 5(1)A'),
    (28, 'REED 5'), (28, 'IF (L)'), (28, 'READ (1,2,3) A'), (28, 'STOP 5'), (28, '5'), (28, 'A(1 = B'),
    (29, 'COMMON /A(1)/B'), (30, 'EQUIVALENCE A,B'), (31, 'EQUIVALENCE (A(I),B)'),
    (31, 'EQUIVALENCE (A,1)'), (32, 'EQUIVALENCE (A)'), (33, 'DATA 5(1)'), (33, 'DATA A(1)(2)B(3)'),
    (34, 'DATA A'), (35, 'DATA A(B)'), (35, 'DATA A(1+2)'), (35, 'DATA A(-.TRUE.)'),
    (36, 'GO TO 5X'), (36, 'GO TO (1,2)'), (36, 'ASSIGN X TO 5'), (36, 'IF (L) GO TO'),
]


def card(text):
    return '\n'.join(('' if l[:6].strip() and l[0] == ' ' else '      ') + l for l in text.split('\n'))


def main(edit=lambda text: text):
    p = L.phase('ph3', edit)
    bad, cards_, steps = [], 0, 0
    us = L.units()
    for name, u in us:
        r, got = L.run_ph3(p, u.cards, u.first)
        cards_, steps = cards_ + len(u.cards), steps + r.steps
        if got != u.ph3:
            bad.append('%s (code %d at card %d): %s' % (name, r.err, r.card, L.difference(got, u.ph3)))
    L.result(not bad, 'the decks and example programs: %d units, %d cards, %d instructions%s'
             % (len(us), cards_, steps, ''.join('\n  ' + b for b in bad[:5])))
    # one to a card; the host reads them first, so a line it refuses is this file's fault
    cs = ['      ' + t.strip() for t in GOOD] + [
        '  100 FORMAT(1H1,5X,', '     1  3HA B)', '', 'C     A COMMENT', '     0A=B', '    7 CONTINUE',
        ' 0 12 CONTINUE']
    want = syntax.run(cs, 1)
    r, got = L.run_ph3(p, cs)
    L.result(got == want, '%d statement forms%s' % (len(want), '' if got == want else
                                                  ' (code %d at card %d): ' % (r.err, r.card) + L.difference(got, want)))
    bad = []
    for n, t in BAD:
        cs = (t if t[:1] == ' ' else card(t)).split('\n')
        try:
            syntax.run(cs, 1)
            bad.append('the host takes %r' % t)
            continue
        except CompileError as e:
            if L.code_of(e.text) != n:
                bad.append('%r: the host says %r, code %s' % (t, e.text, L.code_of(e.text)))
                continue
        r, got = L.run_ph3(p, cs)
        if r.err != n or r.done:
            bad.append('%r: code %d, want %d' % (t, r.err, n))
    L.result(not bad, '%d wrong statements, %d codes%s' % (len(BAD), len({n for n, _ in BAD}),
                                                         ''.join('\n  ' + b for b in bad)))
    return L.finish()


if __name__ == '__main__':
    sys.exit(main(L.substitution(sys.argv)))
