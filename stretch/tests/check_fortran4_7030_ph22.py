#!/usr/bin/env python3
"""check_fortran4_7030_ph22.py -- PH2-2 of the 7030 FORTRAN IV compiler
(EXPANSION, decks/fortran4_7030_ph22.smac) against the host's
(strap/fortran4/expand.py), each given the host's PH2-1 text.

>>> Both are RECONSTRUCTIONS, one written from the other: agreement says nothing
>>> of IBM's compiler. <<<

GREEN on the emulator 2026-12-25; it runs the emulator's binary itself, NOT YET ANYTHING ON
THE BLUESPEC MODEL (check_fortran4_7030_model.py is for that).  The checks are D, the decks and
example programs; F, the other forms; W, the wrong programs.

INJECTIONS, OBSERVED 2026-12-25 (--sub OLD NEW, one change in the phase's source):
  a+b always with b stored first (BIN1 a branch to BIN2): D.
  a DO index taken as possibly negative (XACT's test out): D F.
  a list item's temporaries not given back (IOI9): D F.
  a power's one bits passed over (always to BPO3X): D F.
"""
import sys

import check_fortran4_7030_lib as L
from fortran4 import CompileError, expand, glean, syntax

GOOD = ['''
FUNCTION F(X,A,N,M,G,C)
DIMENSION A(N,3),B(4,5),C(2,N),K(6)
LOGICAL L,M1,LF
EXTERNAL H
SQ(X) = X*X+Y
LF(X,L) = X.GT.0..OR.L
IS(X) = X
CT(I) = 4HABCD
F = X**2+Y**3-Z**4*W**5/U**6+V**7**8+X**1+(X+1.)**3+A(I,J)**2
F = X**9+FLOAT(I**J)+X**J+X**Y+X**0+FLOAT(I**2)
I = IFIX(SQ(X+1.))+IS(Y)+MOD(I,J)+MOD(I+1,K(J+1))+IABS(-I)+ISIGN(I,J*2)+IDIM(I,J)
X = AMAX0(I,J+1,3)+FLOAT(MAX1(X,Y)+MIN0(I,J))+AMIN1(X,Y+1.)+AINT(X)+FLOAT(INT(Y)+IFIX(X))
Y = AMOD(X,Y*2.)+SIGN(X,-Y)+DIM(X,1.)+SQRT(X)+SQRT(I)+FLOAT(K(I*J))
B(I,J) = B(J+1,2)-B(3,J)*B(K(1),K(2))+A(I,2)-(X+Y)+(X*Y)*A(1,1)
B(2*I-1,3) = -B(I*J+1,2)
K(I+1) = K(2*I)+K(I+3)+K(3)+K(I-2)
L = X.GT.Y.AND.(L.OR.M1).AND..NOT.LF(X,L)
L = .TRUE.
IF (.NOT.(L.OR.X.EQ.0.)) K(1) = 5HAB CD
IF (L.AND.M1) GO TO 10
IF (LF(Y,M1)) GO TO 20
IF (.FALSE..OR.X.NE.0.0E5.OR.K(1).LE.2) STOP
IF (X-Y) 10,10,20
IF (K(1)) 10,20,10
IF (X) 10,20,20
IF (X) 10,20,30
10 GO TO (10,20,30),N
20 ASSIGN 30 TO J
GO TO J,(10,30)
GO TO J
30 DO 40 I=1,N
DO 40 J=1,3,M
K(I+1) = K(J)
40 K(J+I) = B(I+1,J)
CALL S(A,G,B(1,2),X,X+1.,X.GT.Y,5HHELLO,B(I,J),K(I+1),L,3)
CALL S
CALL G(1)
READ 5,A,B,C,X,(K(I),(B(I,J),J=1,2),I=1,N,2),K(I*2)
READ (N) K
WRITE (6,FM) X
PRINT 5
PUNCH 6,X
WRITE (3) (X,Y)
REWIND N
BACKSPACE 3
END FILE 3
PAUSE
RETURN
5 FORMAT(1H1)
6 FORMAT(I5)
DIMENSION FM(3)
END
''', 'BLOCK DATA\nCOMMON/A/B\nDATA B(1.)\nEND', 'END', '5 FORMAT(I5)\nEND', 'STOP\n7 END']
BAD = [
    (90, 'GO TO 5\nEND'), (90, 'GO TO 5\n5 FORMAT(I5)\nEND'), (90, 'IF (A) 1,2,1\n1 STOP\nEND'),
    (90, 'ASSIGN 7 TO J\nEND'), (90, 'GO TO J,(3)\nEND'), (91, 'PRINT 5\nEND'),
    (92, 'DO 5 I=1,2\nDO 5 I=1,3\n5 A=B\nEND'), (92, 'DO 5 I=1,2\n5 PRINT 6,(A,I=1,2)\n6 FORMAT(I5)\nEND'),
    (93, 'FORMAT(I5)\nEND'), (94, '5 A=B\n5 A=B\nEND'), (95, 'DO 5 I=1,2\nEND'),
    (95, '5 A=B\nDO 5 I=1,2\nEND'),
]


def host(cards):
    ph21 = glean.run(syntax.run(cards))
    try:
        return ph21, expand.run(ph21)
    except CompileError as e:
        if e.text.startswith('the range'):      # no card is to blame
            e.card = None
        return ph21, e


def main():
    L.phase_check('ph22', 'ph21', GOOD, BAD, host, L.substitution(sys.argv))
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
