#!/usr/bin/env python3
"""check_fortran4_7030_ph23.py -- PH2-3 of the 7030 FORTRAN IV compiler
(INDEXING, decks/fortran4_7030_ph23.smac) against the host's
(strap/fortran4/index.py), each given the host's PH2-2 text.

>>> Both are RECONSTRUCTIONS, one written from the other: agreement says nothing
>>> of IBM's compiler. <<<

GREEN on the emulator 2026-12-25; it runs the emulator's binary itself, NOT YET ANYTHING ON
THE BLUESPEC MODEL (check_fortran4_7030_model.py is for that).  The checks are D, the decks and
example programs; F, the other forms.

INJECTIONS, OBSERVED 2026-12-25 (--sub OLD NEW, one change in the phase's source):
  the constant part of an offset not multiplied by the dimension: D F.
  a dummy array's address loaded, not added: D F.
  the second address of an argument word put in the first half: F.
  a dummy procedure's address in $1, not $2: D F.
"""
import sys

import check_fortran4_7030_lib as L
import check_fortran4_7030_ph22 as P
from fortran4 import expand, glean, index, syntax

GOOD = P.GOOD + ['''
SUBROUTINE S(A,B,C,I,J,N,M,G,X,F1)
DIMENSION A(N,M,3),B(N,3,M),C(4,N),D(3,1,5),E(7),X(9)
A(I,J,2) = B(I,J,3)+C(I+1,J)-D(I,J,2)*D(2*I-1,1,3*J+4)
A(3,2,1) = B(1,1,1)+C(2,2)+D(3,1,4)+E(7)+X(3)
A(I,2,1) = B(N-1,1,1)+C(2*I,I)+D(I,1,4)+E(I)+X(I)+E(I-3)+X(I-1)
D(K,L,2*K-3) = D(2,L,K+1)+E(4*K)+E(4*K-1)+E(K+2)
DO 5 K=1,3
5 E(K+1) = E(K)+X(K+2)+X(K-2)+D(K,1,1)
E(E1(K)) = E(K*K+1)
CALL T(A,B(1,1,1),B(I,J,K),X,X(3),X(I),D,D(1,1,2),E(K),E(K-1),D(K,1,3),X(4),G,I,F1,3,K,X(K-2))
CALL G(X(1),D(K,J,1))
A(1,1,1) = F1(X,E,I)
READ 7,(A(I,J,2),X(I),I=1,3),X,A,D,((D(I,1,J),J=1,K),I=1,3,K)
WRITE (I,E) J,X(I)
WRITE (K,X) E(K+1)
GO TO (5,6),I
6 ASSIGN 5 TO J
7 FORMAT(I5)
GO TO J
RETURN
INTEGER E1
EXTERNAL Z
END
''']


def host(cards):
    ph22 = expand.run(glean.run(syntax.run(cards)))
    return ph22, index.run(ph22)


def main():
    L.phase_check('ph23', 'ph22', GOOD, [], host, L.substitution(sys.argv))
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
