#!/usr/bin/env python3
"""check_fortran4_7030_ph21.py -- PH2-1 of the 7030 FORTRAN IV compiler (DATA
GLEAN, decks/fortran4_7030_ph21.smac) against the host's (strap/fortran4/glean.py),
each given the host's PH3 text.

>>> Both are RECONSTRUCTIONS, one written from the other: agreement says nothing
>>> of IBM's compiler. <<<

GREEN on the emulator 2026-12-25; it runs the emulator's binary itself, NOT YET ANYTHING ON
THE BLUESPEC MODEL (check_fortran4_7030_model.py is for that).  The checks are D, the decks and
example programs; F, the other forms; W, the wrong programs.

INJECTIONS, OBSERVED 2026-12-25 (--sub OLD NEW, one change in the phase's source):
  an EQUIVALENCE's place with the wrong sign (ALC72's operands exchanged): D F W.
  N a floating point letter: D F.
  a name only in an EXTERNAL statement a variable: F.
  SQRT(I)'s argument not converted: D F.
"""
import sys

import check_fortran4_7030_lib as L
from fortran4 import CompileError, glean, syntax

GOOD = ['''
FUNCTION F(X,A,N,G,I)
REAL I,N1,LOG
LOGICAL L,M1,AB
DIMENSION A(N,3),B(4),K(2,3,4)
EXTERNAL SIN,G2
SQ(X,Y) = X*Y+B(1)
AB(L,K1) = L.AND.K1.EQ.3
10 FORMAT(1H1)
F = SQ(X,2.)+G(1.)+A(I1,2)+FLOAT(K(1,J+1,2))
N1 = -F**2+F**X+SQRT(3)+FLOAT(J)
L = AB(M1,J).OR..NOT.X.GT.1.5E0
CALL S(SIN,G,A,B,B(1),1HX,X+1.,L.AND.M1)
CALL G(G2)
IF (F) 1,2,3
1 IF (L) GO TO 3
2 GO TO (1,2),J
3 GO TO J,(1,2)
ASSIGN 3 TO J
DO 4 J=1,N,2
4 CONTINUE
READ (J,10) A,((K(J,K2,1),X,J=1,2),K2=1,J),(X,Y)
WRITE (6) (B(J),J=1,4)
PRINT B,X
REWIND 7
STOP
5 END
''', '''
BLOCK DATA
COMMON /A/X(10),I,J(3)/B/L1,L2,Y
LOGICAL L1,L2
DATA (X(I),I=1,10,2)(1.,/3/-2.5E-3,4.),I(-17),L1,L2(.TRUE.,.FALSE.)
DATA (J(3)),J(1)(5HABCDE,16HABCDEFGHIJKLMNOP),X(2)(/0/1.,7.,8.),(X(2)),Y(9.,1.E-30)
END
''', '''
COMMON A(5),B,C(2,2),/X/D(3),E
EQUIVALENCE (B,G(2)),(D(2),H),(P,Q(3),R(2)),(R,S),(T,U(2,2)),(V,D(3))
DIMENSION G(3),Q(4),R(3),U(3,3),V(7),W(2,2,2)
DATA ((W(I,J,1),J=1,2),I=1,2)(1.,2.,3.,4.),(W(1,2,2)),W(2*1-1,4-2,1+0)(5.,6.),U(3,1)(1HU)
DATA (W(I,1,2),(W(J,2,2),J=2,2),I=1,2)(/9/0.)
X1 = W(1,1,1)+Z(2)
CALL SUB
RETURN
END
''', '''
SUBROUTINE MAX0X
INTEGER MAXI,GG
EXTERNAL GG
I = MAX0(1,J,K)+MIN1(X,2.)+MOD(I,3)+INT(AMAX0(I,J))+ISIGN(I,-J)+IFIX(AMOD(X,Y))
MAXI = 5
READ 1,MAXI
1 FORMAT(I5)
END
''']
BAD = [
    (41, 'A=B\nSUBROUTINE X\nEND'), (42, 'SUBROUTINE X(A,B,A)\nEND'),
    (43, 'SUBROUTINE X(A)\nCOMMON A\nEND'), (44, 'COMMON A,B,A\nEND'), (45, 'A = B'),
    (46, 'BLOCK DATA\nCOMMON/A/B\nB=1.\nEND'), (47, 'DIMENSION A(3),A(4)\nEND'),
    (48, 'DIMENSION A(N)\nEND'), (48, 'SUBROUTINE S(A)\nDIMENSION A(N)\nEND'), (49, 'DIMENSION A(3,0)\nEND'),
    (50, 'A(X+1.)=3.\nEND'), (50, 'A(X,X)=3.\nEND'), (50, 'A(1) = 3.\nEND'),
    (51, 'DIMENSION A(3)\nB = A\nEND'), (52, 'EXTERNAL F\nA = F\nEND'), (52, 'A = F(1.)\nB = F\nEND'),
    (53, 'LOGICAL L\nX = -L\nEND'), (54, 'LOGICAL L\nX = L+1.\nEND'), (55, 'I = J**2.\nEND'),
    (56, 'A = B*I\nEND'), (57, 'LOGICAL L\nL = A.GT.I\nEND'), (57, 'LOGICAL L\nL = A.GT.L\nEND'),
    (58, 'LOGICAL L\nL = .NOT.A\nEND'), (58, 'LOGICAL L\nL = L.OR.A\nEND'),
    (59, 'DIMENSION A(3)\nA(1,2)=1.\nEND'), (60, 'DIMENSION A(3)\nA(X)=1.\nEND'),
    (61, 'F(X)=X\nA = F(1.,2.)\nEND'), (62, 'F(X)=X\nA = F(I)\nEND'), (63, 'A = SQRT(B,C)\nEND'),
    (63, 'A = AMAX1(B)\nEND'), (64, 'I = IABS(B)\nEND'), (64, 'LOGICAL L\nA=SQRT(L)\nEND'),
    (65, 'A = B\nC = B(1.)\nEND'), (65, 'FUNCTION F(X)\nF = F(X)\nEND'),
    (66, 'A = F(1.)\nCALL S(F)\nEND'), (67, 'LOGICAL L\nL = 1.\nEND'), (67, 'LOGICAL L\nA = L\nEND'),
    (68, 'DO 5 X=1,2\n5 CONTINUE\nEND'), (68, 'GO TO (1,2),X\nEND'), (68, 'REWIND X\nEND'),
    (69, 'PRINT 5,F(X)\nEND'), (70, 'PRINT A,X\nEND'), (71, 'A = 1.\nF(1.) = 1.\nEND'),
    (72, 'LOGICAL L\nIF (L) 1,2,3\nEND'), (73, 'IF (A) STOP\nEND'), (74, 'A = 1.\nCALL A\nEND'),
    (74, 'DIMENSION A(3)\nCALL A(1)\nEND'), (76, 'SUBROUTINE S(A)\nEQUIVALENCE (A,B)\nEND'),
    (77, 'DIMENSION A(3)\nEQUIVALENCE (A(1),B),(A(2),B)\nEND'), (77, 'COMMON A,B\nEQUIVALENCE (A,C),(B,C)\nEND'), (78, 'COMMON A/X/B\nEQUIVALENCE (A,B)\nEND'),
    (79, 'COMMON A\nDIMENSION B(3)\nEQUIVALENCE (A,B(2))\nEND'),
    (80, 'DIMENSION A(3,3)\nEQUIVALENCE (A(1,2,3),B)\nEND'), (80, 'DIMENSION A(3,3)\nDATA A(1)(1.)\nEND'),
    (81, 'COMMON A\nDATA A(1.)\nEND'), (82, 'DIMENSION A(3)\nDATA A(1.)\nEND'),
    (83, 'DATA A(1)(1.)\nB = A(1)\nEND'), (84, 'DIMENSION A(3)\nDATA A(I)(1.)\nEND'),
    (86, 'DATA A(1.E400)\nEND'), (86, 'DATA A(2.E308)\nEND'),
    (40, 'END\nA = B'),
]


def host(cards):
    ph3 = syntax.run(cards)
    try:
        return ph3, glean.run(ph3)
    except CompileError as e:
        return ph3, e


def main():
    L.phase_check('ph21', 'ph3', GOOD, BAD, host, L.substitution(sys.argv))
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
