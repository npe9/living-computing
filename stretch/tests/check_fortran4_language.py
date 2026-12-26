#!/usr/bin/env python3
"""check_fortran4_language.py [PROGRAM ...] [--sub MODULE OLD NEW] -- the
language of C22-6751 (May 1963), compiled by strap/fortran4 and RUN.

>>> strap/fortran4 is a RECONSTRUCTION (docs/fortran4_compiler.md); nothing
>>> here is evidence of what IBM's compiler generated. <<<

Eight programs hold the manual's example statements, Part I (pp.5-21) and
App. C, each read in the page image, with values given to what the page leaves
open and page numbers in the source's comments.  tests/fortran4_job.py loads
and runs them; then the variables are read from storage by the compiler's own
storage map and the printed lines compared.  EVERY EXPECTED VALUE WAS WORKED
BY HAND from the page.  For each unit, too: strap/strap2 assembles it with no
message and strap_asm gives the same words.

  EXPR      pp.5-7   constants, the seven subscripts, expressions, assignment
  CONTROL   pp.8-9   GO TOs, ASSIGN, both IFs, DO and nests, PAUSE, STOP
  BUILTIN   p.15     the 21 open functions; p.24 zero and the fixed product
  SUBPROG   pp.15-18, 31  statement functions, FUNCTION, SUBROUTINE, EXTERNAL,
                     adjustable dimensions, alphameric arguments, registers
  STORAGE   pp.18-21, 32  COMMON, EQUIVALENCE, types, DATA, BLOCK DATA
  LISTS     pp.10-14 lists, FORMAT compile-time and run-time, binary units
  APPC      p.34     App. C's program (SIN and COS stand-ins)

  LIBRARY   pp.6-7, 12-14, 23  ** through the library, EXP SIN COS TANH ALOG,
                     the P scale factor, END FILE and BACKSPACE

Also: statements the manual forbids must be refused (REFUSED).

GREEN RUN 2026-12-24 on the functional emulator only, NOT YET RUN ON THE
BLUESPEC MODEL: 179 checks, 131,128 instructions in all.

INJECTIONS, OBSERVED 2026-12-24 (--sub, in this process only):
  I1  smac1: truncation by one add of a zero with exponent 38: 6 FAILs (IG,
      IT, IU, I1 in EXPR; I in BUILTIN; QI in STORAGE).
  I2  index: arrays stored by rows: 3 FAILs (RES in SUBPROG, CVAL in STORAGE,
      line 22 of LISTS).
  I3  expand: a DO stops before its last value: 44 FAILs.
  I4  syntax: ** grouped from the right: 1 FAIL (IPOW, 512 for 64).
  I5  smac1: the fixed point product in single precision: 40 FAILs.
  I6  index: a variable that may be negative loaded straight into an index
      register: 1 FAIL (SUB in EXPR, by SUB(M+10) with M=-2).
  I7  glean: EQUIVALENCE offsets negated: the compiler refuses STORAGE's
      program (CompileError, no verdict).
  I8  expand: A=B with a normalizing load: 1 FAIL (RES, the alphameric word).
  I9  expand: a-b computed as b-a when b is the harder operand: 2 FAILs (X1,
      X2, QDRTIC's roots).
  I11 index: a2 of an array element's argument word is a1: NOT CAUGHT by any
      check; nothing reads a2 (fortran_bss_plan.md R3a).
  I12 expand: the arithmetic IF's middle branch dropped: 1 FAIL (LP).
  I13 smac1: only $15 restored on exit: 1 FAIL (NBAD, REGCHK's count).
  I14 syntax: a card not filled out to column 72: not caught here;
      check_fortran4_reports.py catches it.
  I15 smac1: STOP calls the good stop: 1 FAIL (CONTROL's end).
  I16 expand: BACKSPACE calls the rewind routine: 4 FAILs (LIBRARY).
"""
import os
import sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
import fortran4_job as J                                         # noqa: E402

T, N = True, False

# ---------------------------------------------------------------------------
# Each program: source, expected {(unit, variable): values}, printed lines,
# cards, the stop.  An expected value is an integer (the word must be in p.24's
# integer form), a Fraction or a decimal string (floating point, within 2 units
# of the 48th bit; exact when it is a dyadic fraction), T/N (bit 59), or None
# (not looked at).  They were worked by hand from the page.
# ---------------------------------------------------------------------------
PROGRAMS = {}

PROGRAMS['EXPR'] = dict(source="""
C     PP.5-7, CONSTANTS, SUBSCRIPTS, EXPRESSIONS, ARITHMETIC STATEMENTS
      DIMENSION KC(4),RC(6),SUB(10),K(3),BETA(8,6,3),G(4),LIMIT(9),SN(3)
      DIMENSION C(5),AA(5),BB(5),S7(3)
      LOGICAL TRUTH,LIES,TL,Q,R,TE,TT,TU
      DIMENSION TT(9),TU(6)
C     P.5 FIXED POINT CONSTANTS
      KC(1)=3
      KC(2)=+1
      KC(3)=-28987
      KC(4)=+31415928535
C     P.5 FLOATING POINT CONSTANTS
      RC(1)=17.
      RC(2)=5.0
      RC(3)=.0003
      RC(4)=5.0E3
      RC(5)=5.0E+3
      RC(6)=5.0E-7
C     P.5 LOGICAL CONSTANTS, P.6 LOGICAL VARIABLES
      TRUTH=.TRUE.
      LIES=.FALSE.
C     P.6 THE SEVEN FORMS OF A SUBSCRIPT, I, 3, I+3, 3*I, 3*I+3, 4*I-5
      I=2
      DO 1 J=1,10
    1 SUB(J)=0.
      SUB(I)=2.
      SUB(3)=3.
      SUB(I+3)=5.
      SUB(3*I)=6.
      SUB(3*I+3)=9.
      SUB(4*I-1)=7.
      SUB(I-1)=1.
      M=-2
      SUB(M+10)=8.
C     P.6 A(I), K(3), BETA(5*J-2,K+2,L)
      K(3)=33
      J=2
      KK=4
      L=3
      BETA(5*J-2,KK+2,L)=144.
      LBETA=0
      DO 2 J1=1,8
      DO 2 J2=1,6
      DO 2 J3=1,3
    2 IF(BETA(J1,J2,J3).EQ.144.)LBETA=100*J1+10*J2+J3
C     P.6 NOTE, A**B**C IS ((A**B)**C)
      IA=2
      IPOW=IA**3**2
C     P.7 G = -A+B/C+D**E*F, THE EXPONENT FIXED POINT HERE
      A=1.5
      B=7.
      CC=2.
      D=3.
      IE=2
      FF=.5
      G(1)=-A+B/CC+D**IE*FF
C     P.7 A.B.C.D.E GROUPS FROM THE LEFT
      G(2)=64./4.*2./8.*3.
      G(3)=10.-4.+3.-2.-1.
      IG=7/2*2
      G(4)=A+(-B)
C     P.7 THE RELATIONS, E BELOW, AT AND ABOVE F
      DO 3 J=1,3
      E=J
      TT(J)=E.GT.2.
      TT(J+3)=E.GE.2.
    3 TT(J+6)=E.LT.2.
      TU(1)=5.LE.5
      TU(2)=5.EQ.6
      TU(3)=5.NE.6
      TU(4)=.NOT.TRUTH.OR.LIES
      TU(5)=TRUTH.OR.LIES.AND.LIES
      TU(6)=(TRUTH.OR.LIES).AND.LIES
C     P.7 Q1=K, Y=N-LIMIT(J-2), TRUNCATION, CONVERSION
      Q1=KC(3)
      N=50
      J=5
      LIMIT(J-2)=8
      Y=N-LIMIT(J-2)
      IT=3.872
      IU=-3.872
      B=3.75
      A1=B
      I1=B
      I3=17
      A3=I3
      I3=I3+1
      A5=3.0*B
C     P.7 A(I)=B(I)*SIN(C(I)), SQRT FOR SIN
      I=4
      BB(I)=3.
      C(I)=6.25
      AA(I)=BB(I)*SQRT(C(I))
C     P.7 T=Q.AND.(.NOT.R).AND.(V.GT.5.)
      Q=.TRUE.
      R=.FALSE.
      V=5.5
      TL=Q.AND.(.NOT.R).AND.(V.GT.5.)
      V=5.
      TE=Q.AND.(.NOT.R).AND.(V.GT.5.)
C     P.6 A FIXED POINT EXPONENT, ** BEFORE THE UNARY MINUS
      S7(1)=-D**2
      S7(2)=(-D)**3
      S7(3)=2.**8
      IS=-IA**2
      RETURN
      END
""", expect={
    ('*MAIN*', 'KC'): [3, 1, -28987, 31415928535],
    ('*MAIN*', 'RC'): [F(17), F(5), '.0003', F(5000), F(5000), '.0000005'],
    ('*MAIN*', 'TRUTH'): [T], ('*MAIN*', 'LIES'): [N],
    # I=2: 4*I-1 = 7; M+10 = 8 with M=-2; 4 and 10 are untouched
    ('*MAIN*', 'SUB'): [F(1), F(2), F(3), F(0), F(5), F(6), F(7), F(8), F(9), F(0)],
    ('*MAIN*', 'K'): [None, None, 33],
    ('*MAIN*', 'LBETA'): [863],         # 5*2-2 = 8, 4+2 = 6, 3
    ('*MAIN*', 'IPOW'): [64],           # (2**3)**2, not 2**9
    # -1.5+3.5+4.5; ((64/4)*2/8)*3; ((((10-4)+3)-2)-1); 1.5-7
    ('*MAIN*', 'G'): [F(13, 2), F(12), F(6), F(-11, 2)],
    ('*MAIN*', 'IG'): [6],              # (7/2)*2, 7/2 = 3
    ('*MAIN*', 'TT'): [N, N, T, N, T, T, T, N, N],
    ('*MAIN*', 'TU'): [T, N, T, N, T, N],
    ('*MAIN*', 'Q1'): [F(-28987)], ('*MAIN*', 'Y'): [F(42)],
    ('*MAIN*', 'IT'): [3], ('*MAIN*', 'IU'): [-3],
    ('*MAIN*', 'A1'): [F(15, 4)], ('*MAIN*', 'I1'): [3],
    ('*MAIN*', 'A3'): [F(17)], ('*MAIN*', 'I3'): [18], ('*MAIN*', 'A5'): [F(45, 4)],
    ('*MAIN*', 'AA'): [None, None, None, F(15, 2), None],
    ('*MAIN*', 'TL'): [T], ('*MAIN*', 'TE'): [N],
    ('*MAIN*', 'S7'): [F(-9), F(-27), F(256)], ('*MAIN*', 'IS'): [-4],
})

PROGRAMS['CONTROL'] = dict(source="""
C     PP.8-9, CONTROL STATEMENTS.  KT(N) COUNTS OR RECORDS
      DIMENSION KT(30),A(10),N(10),VALUE(100),LP(4),NA(4)
      LOGICAL AL,BL,D
      DO 1 I=1,30
    1 KT(I)=0
C     GO TO 3
      GO TO 3
    2 KT(1)=99
    3 KT(1)=KT(1)+1
C     GO TO (30,42,50,9),I
      DO 8 I=1,4
      GO TO (30,42,50,9),I
    9 KT(5)=I
      GO TO 8
   42 KT(3)=I
      GO TO 8
   30 KT(2)=I
      GO TO 8
   50 KT(4)=I
    8 CONTINUE
C     ASSIGN 12 TO K, GO TO K, GO TO JOE,(10,20,30)
      ASSIGN 12 TO K
      GO TO K
   11 KT(6)=99
   12 KT(6)=KT(6)+1
      ASSIGN 20 TO JOE
      GO TO JOE,(10,20,31)
   10 KT(7)=10
      GO TO 21
   20 KT(7)=20
      GO TO 21
   31 KT(7)=30
C     IF(A.AND.B)F=SIN(R), IF(16.GT.L)GO TO 24, IF(D.OR.X.NE.Y)GO TO(18,20),I
   21 AL=.TRUE.
      BL=.TRUE.
      F=0.
      IF(AL.AND.BL)F=ABS(-2.5)
      BL=.FALSE.
      IF(AL.AND.BL)F=9.
      L=15
      IF(16.GT.L)GO TO 24
      KT(8)=99
   24 KT(8)=KT(8)+1
      L=16
      IF(16.GT.L)GO TO 25
      KT(9)=1
   25 D=.FALSE.
      X=1.
      Y=2.
      I=2
      IF(D.OR.X.NE.Y)GO TO(18,22),I
      KT(10)=99
   18 KT(10)=KT(10)+100
   22 KT(10)=KT(10)+1
C     THE ARITHMETIC IF, APP. B P.34
      DO 45 J=1,3
      IF(J-2)41,43,44
   41 LP(1)=J
      GO TO 45
   43 LP(2)=J
      GO TO 45
   44 LP(3)=J
   45 CONTINUE
      Z=0.
      IF(Z)46,47,46
   46 LP(4)=1
      GO TO 48
   47 LP(4)=2
C     DO 30 I=1,10 / I=1,M,3 / I=N,M / I=N,M,L
   48 M=11
      NN=4
      LL=3
      DO 51 I=1,10
   51 KT(11)=KT(11)+I
      DO 52 I=1,M,3
   52 KT(12)=100*KT(12)+I
      DO 53 I=NN,M
   53 KT(13)=KT(13)+I
      DO 54 I=NN,M,LL
   54 KT(14)=100*KT(14)+I
C     A RANGE IS EXECUTED ONCE BEFORE THE INDEX IS LOOKED AT
      DO 55 I=5,2
   55 KT(15)=KT(15)+I
C     10 DO 11 I=1,10 / 11 A(I)=I*N(I)
      DO 60 I=1,10
   60 N(I)=I+1
      DO 61 I=1,10
   61 A(I)=I*N(I)
C     P.9 A NEST, AND ITS TRANSFERS 1, 2 AND 3
      DO 70 I=1,3
      DO 71 J=1,4
      IF(J.EQ.3)GO TO 71
      KT(16)=KT(16)+1
      IF(I.EQ.3.AND.J.EQ.2)GO TO 72
   71 CONTINUE
      KT(17)=KT(17)+1
   70 CONTINUE
   72 KT(18)=10*I+J
C     P.9 THE TABLE SEARCH
      DO 80 I=1,100
   80 VALUE(I)=I*I
      ARG=1369.
      DO 82 I=1,100
      IF(ARG.NE.VALUE(I))GO TO 82
      GO TO 90
   82 CONTINUE
      KT(19)=1000
   90 KT(19)=KT(19)+I
C     PAUSE, THEN STOP
      PAUSE
      KT(20)=1
      IF(KT(20).EQ.1)STOP
      KT(20)=2
      RETURN
      END
""", stop='$ABEOJ', expect={
    ('*MAIN*', 'KT'): [1, 1, 2, 3, 4, 1, 20, 1, 1, 1,
                       55, 1040710, 60, 40710, 5, 8, 2, 32, 37, 1] + [0] * 10,
    ('*MAIN*', 'F'): [F(5, 2)], ('*MAIN*', 'LP'): [1, 2, 3, 2],
    ('*MAIN*', 'A'): [F(i * (i + 1)) for i in range(1, 11)],
})
# KT(12): 1,4,7,10; KT(14): 4,7,10; KT(16): I=1: J=1,2,4; I=2: the same; I=3: 1,2 = 8

PROGRAMS['BUILTIN'] = dict(source="""
C     P.15 FIGURE 2, THE 21 OPEN FUNCTIONS
      DIMENSION R(24),I(24),RM(4)
      X=-7.75
      Y=2.5
      M=-17
      N=5
      R(1)=ABS(X)
      I(1)=IABS(M)
      R(2)=AINT(X)
      I(2)=INT(X)
      R(3)=AMOD(X,Y)
      I(3)=MOD(M,N)
      R(4)=AMAX0(M,N,3)
      R(5)=AMAX1(X,Y,1.)
      I(4)=MAX0(M,N,3)
      I(5)=MAX1(X,Y,1.)
      R(6)=AMIN0(N,M,3)
      R(7)=AMIN1(1.,Y,X)
      I(6)=MIN0(3,N,M)
      I(7)=MIN1(1.,Y,X)
      R(8)=FLOAT(M)
      I(8)=IFIX(X)
      R(9)=SIGN(Y,X)
      R(10)=SIGN(X,Y)
      I(9)=ISIGN(N,M)
      R(11)=DIM(Y,X)
      R(12)=DIM(X,Y)
      I(10)=IDIM(N,M)
      I(11)=IDIM(M,N)
      R(13)=SQRT(6.25)
C     ARGUMENTS THAT ARE EXPRESSIONS
      R(14)=ABS(X*2.-Y)+AMAX1(X,-X,Y*Y)*AMIN1(4.,SQRT(Y*10.))
      I(12)=MOD(N*7,8)+MAX0(N,-M)*MIN0(N,3)
      R(15)=AMOD(1.E10,7.)
      R(16)=AINT(.5)
      I(13)=INT(-.5)
C     P.24 ZERO, AND A PRODUCT THAT NEEDS DOUBLE PRECISION
      I(14)=IFIX(.0)*N+N
      I(15)=99999*99999
      I(16)=-262144*524288
      I(17)=I(15)/99999
      I(18)=-7/2
C     THE ACCUMULATOR'S RIGHT HALF IS NOT ZERO AFTER A DOUBLE PRODUCT
      RIGHT=AMOD(10.1,3.3)
      I(20)=INT(X)
      I(21)=N/2
      RM(1)=0.
      IF(X-X.EQ.0.)RM(1)=1.
      Z=1.E20
      Z=Z-Z
      RM(2)=0.
      IF(Z.EQ.0.)RM(2)=1.
      I(19)=Z
      I(19)=I(19)+3
      RM(3)=0.
      IF(1.E-25.GT.0.)RM(3)=1.
      RM(4)=0.
      IF(0..LT.1.E-25)RM(4)=1.
      RETURN
      END
""", expect={
    ('*MAIN*', 'R'): [F(31, 4), F(-7), F(-1, 4), F(5), F(5, 2), F(-17), F(-31, 4), F(-17),
                      F(-5, 2), F(31, 4), F(41, 4), F(0), F(5, 2),
                      # |-18| + max(7.75, 6.25)*min(4, 5)
                      F(18) + F(31, 4) * 4, F(10 ** 10 % 7), F(0)] + [None] * 8,
    ('*MAIN*', 'I'): [17, -7, -2, 5, 2, -17, -7, -7, -5, 22, 0, 3 + 17 * 3, 0,
                      5, 9999800001, -137438953472, 99999, -3, 3, -7, 2] + [None] * 3,
    ('*MAIN*', 'RM'): [F(1), F(1), F(1), F(1)],
})

# Test routines in STRAP: REGSET puts a word of its own in $1-$14, REGCHK
# counts in its argument the registers that no longer hold it.
REGS = {
    'REGSET': ('REGSETS', '\n'.join(['REGSETS NOP'] + [
        '        LX, $%d, RGWD+%d.0' % (k, k) for k in range(1, 15)] + ['        B, 0.0($15)']) + '\n'),
    'REGCHK': ('REGCHKS', '\n'.join(['REGCHKS NOP'] + [
        '        SX, $%d, RGHV+%d.0' % (k, k) for k in range(1, 15)] + [
        '        LV, $1, 0.0($15)', '        L(U), RGZR', '        ST(U), 0.0($1)',
        '        LVI, $2, 1.0', 'RGC1    L(BU,64), RGHV($2)', '        K(BU,64), RGWD($2)',
        '        BAE, RGC2', '        L(U), 0.0($1)', '        +(U), RGZR+1.0', '        ST(U), 0.0($1)',
        'RGC2    V+I, $2, 1.0', '        KVI, $2, 15.0', '        BXL, RGC1', '        B, 1.0($15)',
        '        CNOP', 'RGWD    XW, 0, 0, 0'] + [
        '        XW, %d.0, %d, %d' % (1000 + k, 100 + k, 300 + k) for k in range(1, 15)] + [
        'RGHV    DR(N), (15)', 'RGZR    DD(BU,64,8), (8)%022o' % (38 << 53),
        '        DD(BU,64,8), (8)%022o' % (38 << 53 | 1 << 14)]) + '\n'),
}

PROGRAMS['SUBPROG'] = dict(source="""
C     PP.15-18, SUBPROGRAMS
      DIMENSION RES(20),X(2,3),Y(3,2),Z(2,2),R2(2,3),W(3)
      LOGICAL SEVNF,LG1,LG2,A1,B1,LOGF,LG3
      INTEGER SIXTH
      EXTERNAL ONE,TWO
C     P.16 ARITHMETIC AND LOGICAL STATEMENT FUNCTIONS
      FIRSTF(X)=A*X+B
      SECOND(X,B)=A*X+B
      THIRDF(D)=FIRSTF(E)/D
      FOURTH(F,G)=SECOND(F,THIRDF(G))
      FIFTH(I,A)=3.0*A**I
      SIXTH(J)=J+K
      SEVNF(A1,B1)=A1.AND.B1
      A=2.
      B=3.
      E=4.
      K=30
      RES(1)=FIRSTF(5.)
      RES(2)=SECOND(5.,7.)
      RES(3)=THIRDF(4.)
      RES(4)=FOURTH(5.,4.)
      RES(5)=FIFTH(3,2.)
      I=SIXTH(12)
      LG1=SEVNF(.TRUE.,K.EQ.30)
      LG2=SEVNF(.TRUE.,K.EQ.31)
C     P.16 FIRSTF(Z+Y(I))
      W(2)=1.5
      L=2
      ZZ=2.
      RES(6)=FIRSTF(ZZ+W(L))
C     P.15 C=AMIN0(M,L)+ABC(B*FORTF(Z),E)
      M=9
      RES(7)=AMIN0(M,L)+ABC(B*FORTF(ZZ),E)
C     P.16 FUNCTION KRUM, REAL FUNCTION, INTEGER FUNCTION, LOGICAL FUNCTION
      KR=KRUM(1.,2.,3.)
      RES(8)=RADIAN(180.)
      IN=INTRST(6.,2.)
      LG3=LOGF(IN)
C     P.17 CALL MATMPY(X,5,10,Y,7,Z), SMALLER
      DO 5 I1=1,2
      DO 5 J1=1,3
      X(I1,J1)=10*I1+J1
    5 Y(J1,I1)=I1-J1
      CALL MATMPY(X,2,3,Y,2,Z)
C     P.17 CALL QDRTIC(P*9.732,Q/4.536,R-S**2,X1,X2), X**2-5X+6
      P=1.
      Q=-10.
      R=10.
      S=2.
      CALL QDRTIC(P*1.,Q/2.,R-S**2,X1,X2)
C     P.17 ALPHAMERIC ARGUMENT, P.18 EXTERNAL
      CALL TEXT(9HEND POINT,RES(9),RES(10))
      CALL JOE(B,ONE,RES(11))
      CALL JOE(B,TWO,RES(12))
C     P.18 ADJUSTABLE DIMENSIONS
      CALL MATMY(R2,2,3)
C     P.31 CALL JOE(6.7,Q,3HEND,B,A(1,2,2)), THE ELEMENT'S PLACE
      CALL ELEM(X(2,2),RES(13))
C     P.31, A SUBPROGRAM RESTORES THE INDEX REGISTERS IT CHANGED
      CALL REGSET
      CALL NOARG
      CALL REGCHK(NBAD)
C     A SUBPROGRAM MAY CHANGE ITS ARGUMENT, AN ELEMENT TOO
      I=2
      CALL SETIT(W(I+1),IS)
      RETURN
      END
      FUNCTION ABC(X,Y)
      ABC=X-Y
      RETURN
      END
      FUNCTION FORTF(X)
      FORTF=X*X
      RETURN
      END
      FUNCTION KRUM(P,Q,R)
      KRUM=P+Q*10.+R*100.
      RETURN
      END
      REAL FUNCTION RADIAN(DEG)
      RADIAN=DEG/180.
      RETURN
      END
      INTEGER FUNCTION INTRST(RATE,YEARS)
      INTRST=100.*RATE*YEARS/100.
      IF(INTRST.GT.10)RETURN
      INTRST=0
      RETURN
      END
      LOGICAL FUNCTION LOGF(N)
      LOGF=N.EQ.12
      RETURN
      END
      SUBROUTINE MATMPY(A,N,M,B,L,C)
      DIMENSION A(N,M),B(M,L),C(N,L)
      DO 1 I=1,N
      DO 1 J=1,L
      C(I,J)=0.
      DO 1 K=1,M
    1 C(I,J)=C(I,J)+A(I,K)*B(K,J)
      RETURN
      END
      SUBROUTINE QDRTIC(B,A,C,ROOT1,ROOT2)
C     THE ARGUMENTS IN THE CALL'S ORDER, LEADING COEFFICIENT FIRST
      D=SQRT(A*A-4.*B*C)
      ROOT1=(-A+D)/(2.*B)
      ROOT2=(-A-D)/(2.*B)
      RETURN
      END
      SUBROUTINE TEXT(H,W1,W2)
      DIMENSION H(2)
      PRINT 1,H
    1 FORMAT(1H ,2A8)
      W1=H(1)
      W2=H(2)
      RETURN
      END
      SUBROUTINE JOE(X,F,Y)
      EXTERNAL F
      Y=F(X)
      CALL JOE2(F,X,Y)
      RETURN
      END
      SUBROUTINE JOE2(F,X,Y)
      Y=Y+100.*F(X)
      RETURN
      END
      FUNCTION ONE(X)
      ONE=X+1.
      RETURN
      END
      FUNCTION TWO(X)
      TWO=X+2.
      RETURN
      END
      SUBROUTINE MATMY(R,L,M)
      DIMENSION R(L,M)
      DO 100 I=1,L
      DO 100 J=1,M
  100 R(I,J)=I*J
      RETURN
      END
      SUBROUTINE ELEM(A,V)
      DIMENSION A(3)
      V=A(1)*100.+A(3)
      RETURN
      END
      SUBROUTINE NOARG
      COMMON /CELL/KCELL
      DIMENSION LA(5)
      DO 1 I=1,5
    1 LA(I)=I
      ASSIGN 2 TO K
      GO TO K
    2 KCELL=72+LA(5)
      RETURN
      END
      SUBROUTINE SETIT(X,I)
      X=9.5
      I=I**2+I
      RETURN
      END
""".replace("      CALL SETIT(W(I+1),IS)", "      IS=6\n      CALL SETIT(W(I+1),IS)"), expect={
    # 2*5+3; 2*5+7; (2*4+3)/4; 2*5+11/4; 3*2**3; 2*3.5+3; 2+(3*4-4); 180/180
    ('*MAIN*', 'RES'): [F(13), F(17), F(11, 4), F(51, 4), F(24), F(10), F(10), F(1),
                        'H:END POI-', 'H:T       ', F(404), F(505),
                        F(2223)] + [None] * 7,      # X(2,2)*100 + X(2,3)
    ('*MAIN*', 'I'): [2],
    ('*MAIN*', 'LG1'): [T], ('*MAIN*', 'LG2'): [N], ('*MAIN*', 'KR'): [321],
    ('*MAIN*', 'IN'): [12], ('*MAIN*', 'LG3'): [T],
    # X = 11 12 13 / 21 22 23, Y(J,I) = I-J: rows 0 1 / -1 0 / -2 -1
    ('*MAIN*', 'Z'): [F(-38), F(-68), F(-2), F(-2)],
    ('*MAIN*', 'X1'): [F(3)], ('*MAIN*', 'X2'): [F(2)],
    ('*MAIN*', 'R2'): [F(1), F(2), F(2), F(4), F(3), F(6)],
    ('NOARG', 'KCELL'): [77], ('*MAIN*', 'W'): [None, F(3, 2), F(19, 2)],
    ('*MAIN*', 'IS'): [42], ('*MAIN*', 'NBAD'): [0],
}, extra=REGS, lines=[' END POINT'])
# RES(9): A=B is a LOAD and a STORE, and LOAD zeroes the flag bits 61-63
# (Reference Manual printed p.88), so an eighth character N (45 octal) is
# stored as 40 octal, a minus sign.  The PRINT of the argument itself is whole.

PROGRAMS['STORAGE'] = dict(source="""
C     PP.18-21, 32: STORAGE.  P.18 DIMENSION A(10),B(5,15),CVAL(3,4,5)
      COMMON A,B,C/X/Q,R/Y/M,P,O
      COMMON/Z/G,H,J/ /D
      COMMON /E/EA,EB(10,2),EC
      COMMON /EQ/QA,QB,QC
      DIMENSION AD(10),BDD(5,15),CVAL(3,4,5)
      DIMENSION QD(3),AE(4),BE(6),CE(7),DE(20),EE(8)
      INTEGER QI,NAME
      REAL JR,S,IOTA
      LOGICAL F,GL,L
C     P.18 EQUIVALENCE (A,B(1),C(5)),(D(17),E(3)), P.19 (B,D)
      EQUIVALENCE (QE,BE(1),CE(5)),(DE(17),EE(3)),(QB,QD)
      DIMENSION DW(2),DB(15),DM(4),DX(3)
C     P.20 DATA A(3HEND),(B(I),I=1,15)(/8/4,23), DATA A(1.2),B(3.6),C(7.9)
      DATA DZ(3HEND),(DB(I),I=1,15)(/8/4,23)
      DATA DA(1.2),DE1(3.6),DC(7.9)
      DATA (DW(I),I=1,2)(11HTWO WORDS I)
      DATA ((DM(1)),(DM(2)),DM(3))(1.5,-2.5)
      DATA (DX(I),I=1,3)(7,8,9,10)
      FREQUENCY 30(1,2,1),40(11),50(1,7,1,1),10(1,7,1,1)
      A=1.
      B=2.
      C=3.
      D=4.
      Q=5.
      R=6.
      M=7
      P=8.
      O=9.
      G=10.
      H=11.
      J=12
      EA=1.
      EB(1,1)=2.
      EB(10,2)=21.
      EC=22.
      QA=100.
      QD(1)=101.
      QD(2)=102.
      QD(3)=103.
      BE(2)=6.
      CE(5)=5.
      DE(15)=15.
      IOTA=.5
      JR=IOTA+.25
      QI=7.9
      F=.TRUE.
      GL=F
      BDD(5,15)=75.
      CVAL(1,1,1)=1.
      CVAL(2,1,1)=2.
      CVAL(1,2,1)=4.
      CVAL(2,3,5)=56.
      DO 1 I=1,2
      DO 1 K=1,3
    1 AE(2*I-1)=K
      CALL ORDER
      RETURN
      END
      SUBROUTINE ORDER
C     THE SAME BLOCKS UNDER OTHER NAMES
      COMMON V(4)/X/VX(2)/Y/VY(3)/E/VE(22)/EQ/VEQ(4)/D/AX,BD(2,2),L
      COMMON /Z/VZ(3)
      COMMON /COPY/VV(4),XX(2),YY(3),EE(22),EQQ(4),ZZ(3)
      DO 1 I=1,4
      EQQ(I)=VEQ(I)
    1 VV(I)=V(I)
      DO 2 I=1,2
    2 XX(I)=VX(I)
      DO 3 I=1,3
      ZZ(I)=VZ(I)
    3 YY(I)=VY(I)
      DO 4 I=1,22
    4 EE(I)=VE(I)
      RETURN
      END
      BLOCK DATA
C     P.21, WHOSE LINE PRINTS I+1,2 FOR I=1,2
      COMMON/D/A,B,C
      DIMENSION B(2,2)
      INTEGER C
      DATA ((B(I,J),I=1,2),J=1,2)(1.1,1.2,1.3,1.4),
     1  C(16)
      END
""", expect={
    ('ORDER', 'VV'): [F(1), F(2), F(3), F(4)], ('ORDER', 'XX'): [F(5), F(6)],
    ('ORDER', 'YY'): [F(7), F(8), F(9)], ('ORDER', 'ZZ'): [F(10), F(11), F(12)],
    ('ORDER', 'EE'): [F(1), F(2)] + [None] * 18 + [F(21), F(22)],
    ('ORDER', 'EQQ'): [F(100), F(101), F(102), F(103)],
    ('*MAIN*', 'CE'): [None] * 4 + [F(5), F(6), None],
    ('*MAIN*', 'QE'): [F(5)], ('*MAIN*', 'EE'): [F(15)] + [None] * 7,
    ('*MAIN*', 'JR'): [F(3, 4)], ('*MAIN*', 'QI'): [7], ('*MAIN*', 'GL'): [T],
    ('*MAIN*', 'BDD'): [None] * 74 + [F(75)],
    # p.32's order: A(1,1,1), A(2,1,1), ... by columns; (2,3,5) is 1+6+48 = 55 on
    ('*MAIN*', 'CVAL'): [F(1), F(2), None, F(4)] + [None] * 51 + [F(56)] + [None] * 4,
    ('*MAIN*', 'AE'): [F(3), None, F(3), None],
    ('*MAIN*', 'DZ'): ['H:END     '], ('*MAIN*', 'DB'): [4] * 8 + [23] + [None] * 6,
    ('*MAIN*', 'DA'): ['1.2'], ('*MAIN*', 'DE1'): ['3.6'], ('*MAIN*', 'DC'): ['7.9'],
    ('*MAIN*', 'DW'): ['H:TWO WORD', 'H:S I     '],
    ('*MAIN*', 'DM'): [F(3, 2), F(-5, 2), None, None], ('*MAIN*', 'DX'): [7, 8, 9],
    ('ORDER', 'BD'): ['1.1', '1.2', '1.3', '1.4'], ('ORDER', 'L'): [16],
})

PROGRAMS['LISTS'] = dict(source="""
C     PP.10-14, INPUT AND OUTPUT
      DIMENSION B(3),C(10),D(10,3),E(10,4),F(4,3),A(2,3),FMT(9),CF(5)
      DIMENSION AK(5),BB(3),CV(3,1,9),M(6,6),Q(601),ZP(2,2),TITLE(4)
C     P.10 THE LIST A,B(3),(C(I),D(I,K),I=1,10),((E(I,J),I=1,10,2),F(J,3),J=1,K)
      K=2
      AS=1.
      B(3)=2.
      DO 1 I=1,10
      C(I)=100+I
      DO 2 J=1,3
    2 D(I,J)=200+10*J+I
      DO 1 J=1,4
    1 E(I,J)=300+10*J+I
      DO 3 J=1,4
    3 F(J,3)=400+J
      PRINT 10,AS,B(3),(C(I),D(I,K),I=1,10),((E(I,J),I=1,10,2),
     1F(J,3),J=1,K)
   10 FORMAT(1H ,10F6.0)
C     P.10 READ 1,((A(I,J),I=1,2),J=1,3), READ 1,A
      READ 11,((A(I,J),I=1,2),J=1,3)
   11 FORMAT(6F5.1)
      PRINT 12,A
   12 FORMAT(1H ,6F7.1)
      READ 11,A
      PRINT 12,((A(I,J),J=1,3),I=1,2)
C     P.10 K,(A(K)) AND K,(A(I),I=1,K)
      READ 13,K,(AK(K)),(AK(I),I=1,K)
   13 FORMAT(I3,4F4.0)
      PRINT 14,K,(AK(I),I=1,K)
   14 FORMAT(1H I3,3F5.0)
C     P.12 A FORMAT READ AT OBJECT TIME
      READ 5,(FMT(I),I=1,9)
    5 FORMAT(9A8)
      READ FMT,AF,BF,(CF(I),I=1,5)
      PRINT 15,AF,BF,CF
   15 FORMAT(1H0,7F8.3)
C     P.12 GROUPS, MULTIPLE RECORDS, THE LAST OPEN PARENTHESIS
      PRINT 16,AF,BF,CF(1),CF(2),K
   16 FORMAT(1H ,2(F10.3,E12.4),I4)
      PRINT 17,K,AF,BF,CF
   17 FORMAT(1H I2,F6.1/(1H ,2F7.3))
      PRINT 18
   18 FORMAT(33H SHE WAS POOR, BUT SHE WAS HONEST//5H LAST)
C     P.11 TEXT READ INTO AN H FIELD, AND A FIELDS
      READ 19
   19 FORMAT(12H             )
      PRINT 19
      READ 20,TITLE
   20 FORMAT(3A8,A3)
      PRINT 21,TITLE
   21 FORMAT(1H ,A8,A10,A1,A3)
C     P.13 -09321+2 UNDER E12.4 IS -0.9321E 02
      READ 22,I2,E1,F1
   22 FORMAT(I2,E12.4,F10.4)
      PRINT 23,I2,E1,F1
   23 FORMAT(1H ,I2,E12.4,F10.4)
C     P.13 PRINT FMT,K,(A(J),J=M,K,2)
      READ 5,(FMT(I),I=1,2)
      MM=1
      K=5
      PRINT FMT,K,(CF(J),J=MM,K,2)
C     P.13 READ(5)A,B,C(3,1,9), READ(J)(M(N,N),N=1,NMAX), P.14 WRITE
      REWIND 5
      P=1.5
      WRITE(5)P,B,K
      NMAX=6
      DO 30 N=1,NMAX
   30 M(N,N)=N*N
      JU=3
      REWIND JU
      WRITE(JU)(M(N,N),N=1,NMAX)
      REWIND 5
      REWIND JU
      READ(5)PP,BB(1),BB(2),CV(3,1,9)
      DO 31 N=1,NMAX
   31 M(N,N)=0
      READ(JU)(M(N,N),N=1,4)
C     P.14 WRITE(99,10)(Q(3*I-2),I=1,200), FOUR OF THEM
      DO 32 I=1,12
   32 Q(I)=I
      WRITE(99,12)(Q(3*I-2),I=1,4)
C     P.13 PUNCH 251,((Z(I,J),I=1,5),J=1,I)
      ZP(1,1)=1.
      ZP(2,1)=2.
      ZP(1,2)=3.
      ZP(2,2)=4.
      I=2
      PUNCH 12,((ZP(J,L),J=1,2),L=1,I)
      READ 11,A
      RETURN
      END
""", stop='no more cards', files=[(5, 2), (3, 2)], cards=[
    '  1.0  2.0  3.0  4.0  5.0  6.0',
    '  11.  12.  13.  14.  15.  16.',
    '  2  50   5   6',
    '(F5.1,F5.2/5F6.3)',
    ' 12.5 1.25',
    ' 1.125 2.250 3.375-4.500 5.625',
    '1TITLE CARD',
    'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
    '27    -09321+2   -0.0076',
    '(1HL,I3,3F9.3)',
], expect={
    ('*MAIN*', 'PP'): [F(3, 2)], ('*MAIN*', 'CV'): [None] * 26 + [F(2)],
    ('*MAIN*', 'M'): sum([[v] + [None] * 6 for v in (1, 4, 9, 16, 0)], []) + [0],
}, lines=[
    # E(I,J) = 300+10J+I for I = 1,3,5,7,9, F(J,3) = 400+J
    '     1.    2.  101.  221.  102.  222.  103.  223.  104.  224.',
    '   105.  225.  106.  226.  107.  227.  108.  228.  109.  229.',
    '   110.  230.  311.  313.  315.  317.  319.  401.  321.  323.',
    '   325.  327.  329.  402.',
    '     1.0    2.0    3.0    4.0    5.0    6.0',
    '    11.0   13.0   15.0   12.0   14.0   16.0',
    '   2   5.   6.',                 # K=2: AK(2)=50, then AK(1)=5, AK(2)=6
    '0  12.500   1.250   1.125   2.250   3.375  -4.500   5.625',
    '     12.500   .1250E+01     1.125   .2250E+01   2',
    '  2  12.5', '   1.250  1.125', '   2.250  3.375', '  -4.500  5.625',
    ' SHE WAS POOR, BUT SHE WAS HONEST', '', ' LAST',
    '1TITLE CARD', ' ABCDEFGH  IJKLMNOPQYZ', ' 27  -.9321E+02    -.0076',
    'L  5    1.125    3.375    5.625',
    '     1.0    4.0    7.0   10.0', '     1.0    2.0    3.0    4.0',
    '0 EOF ON $READER',                 # the library's FIEOF, from BI-CHI's run
])
# The E and F forms (.1250E+01, -.0076) are the library's, from CHITRAN's
# printed output (decks/fortran_lib/README.md), not p.11's 0.1250E 01.
# WRITE(99,f) and PUNCH go to the one printer: iocs_out does not look at the
# unit yet.

PROGRAMS['LIBRARY'] = dict(source="""
C     P.12 SCALE FACTORS, -93.2096, -.0075804, .55361
      DIMENSION X(3),Y(3),V(7),IV(3)
      X(1)=-93.2096
      X(2)=-.0075804
      X(3)=.55361
      I=27
      PRINT 1,I,X
    1 FORMAT(1H I2,1P3F11.3)
      PRINT 2,I,X
    2 FORMAT(1H I2,-1P3F11.3)
      PRINT 3,I,X
    3 FORMAT(1H I2,1P3E12.4)
C     P.14 END FILE, BACKSPACE, REWIND, ON DISK
      REWIND 5
      WRITE(5)X(1)
      WRITE(5)X(2),X(3)
      END FILE 5
      BACKSPACE 5
      BACKSPACE 5
      READ(5)Y(1),Y(2)
      M1=5
      REWIND M1
      READ(5)Y(3)
C     P.17 THE CLOSED FUNCTIONS, WHERE THEIR VALUES ARE KNOWN BY HAND
      V(1)=EXP(0.)
      V(2)=SIN(0.)
      V(3)=COS(0.)
      V(4)=TANH(0.)
      V(5)=ATAN(1.)*4.
      V(6)=EXP(ALOG(8.))
C     P.6 ** WITH A FIXED AND A FLOATING EXPONENT
      B=-1.5
      V(7)=16.**(B/2.)
      J=10
      IV(1)=2**J
      IV(2)=(-3)**(J-7)
      IV(3)=IFIX(2.**(5-J)*64.)
      RETURN
      END
""", files=[(5, 2)], expect={
    ('*MAIN*', 'Y'): ['-.0075804', '.55361', '-93.2096'],
    # 16**(-3/4) = 1/8
    ('*MAIN*', 'V'): ['~1', '~0', '~1', '~0', '~3.14159265358979', '~8', '~.125'],
    ('*MAIN*', 'IV'): [1024, -27, 2],
}, lines=[
    # the page prints -0.076, 0.055, E 01; the library prints as the 7030 did
    ' 27   -932.096      -.076      5.536', ' 27     -9.321      -.001      0.055',
    ' 27 -9.3210E+01 -7.5804E-03  5.5361E-01',
])

PROGRAMS['APPC'] = dict(source="""
C     APPENDIX C, P.34, CALLED TWICE.  SIN AND COS ARE NOT THE LIBRARY'S,
C     BUT TWO LINES THAT SHOW WHICH WAS CALLED WITH WHAT
      COMMON AN1(10)
      COMMON /BLOCK1/AN2,/BLOCK2/AN3(10)
      AN2=0.
      CALL STRAP
      CALL STRAP
      RETURN
      END
      SUBROUTINE STRAP
      COMMON ANAME1(10)
      COMMON/BLOCK1/ANAME2,/BLOCK2/ANAME3(10)
      ANAME2 = SIN(0.0)
      DO 1 I = 1, 10
      ANAME3(I) = I
      ANAME1(I) = COS (ANAME3(I))
    1 CONTINUE
      RETURN
      END
      FUNCTION SIN(X)
      SIN=X+100.
      RETURN
      END
      FUNCTION COS(X)
      COS=X*2.
      RETURN
      END
""", expect={
    ('*MAIN*', 'AN1'): [F(2 * i) for i in range(1, 11)], ('*MAIN*', 'AN2'): [F(100)],
    ('*MAIN*', 'AN3'): [F(i) for i in range(1, 11)],
})

# Example statements that need units or data this test does not give (their
# forms are run in LISTS and LIBRARY): compiled and assembled, NOT RUN.
COMPILED = """
C     P.14
      DIMENSION A(10,10),FORMAT(5),Q(600),X(5,10),Y(10,7),Z(5,7),AV(20)
      INTEGER D,T,U
      END FILE 10
      END FILE JTAPE
      BACKSPACE 3
      BACKSPACE M1
      REWIND 3
      REWIND K
      READ (6,10)A
      READ (ITAPE,707)K,(AV(I),I=1,K)
      WRITE (JFILE)((A(I,J),J=1,10),I=6,ITCH)
      WRITE (NO1)P,Q,R
      WRITE (LIST,FORMAT)D,AV,T,U,M
      WRITE (99,10)(Q(3*I-2),I=1,200)
C     P.17, P.12
      CALL MATMPY(X,5,10,Y,7,Z)
   10 FORMAT(I2,3E12.4/2F10.3,3F9.4/(10F12.4))
  707 FORMAT(I2/(E12.4,F10.4))
      END
"""

# Statements the manual forbids: (page, cards before, the statement, words of
# our message).  IBM's messages are not held.
REFUSED = [
    ('p.7', '', 'A=I*B', 'mixed'), ('p.7', '', 'A=3*B', 'mixed'),
    ('p.6', '', 'C=A+-B', 'two operators'), ('p.6', '', 'I=J**B', 'exponent'),
    ('p.7', '', 'IF(I.EQ.B)GO TO 1', 'mixed'), ('p.5', '', 'X=274877906944', '11 digits'),
    ('p.5', '', 'TOOLONG=1.', 'six characters'), ('p.8', '', 'IF(A.GT.B)DO 1 I=1,2', 'logical IF'),
    ('p.8', '', 'IF(A.GT.B)IF(A.GT.C)GO TO 1', 'logical IF'), ('p.8', '', 'GO TO 77', 'not defined'),
    ('p.8', '', 'DO 1 I=1,J+1', 'constant or a variable'), ('p.9', '', 'DO 5 K=1,2', 'no end'),
    ('p.10', '', 'PRINT 2,5', 'variables may be listed'), ('p.10', '', 'PRINT 77,A', 'FORMAT 77'),
    ('p.18', '', 'DIMENSION Z(3,3,3,3)', 'three dimensions'),
    ('p.18', '', 'DIMENSION Z(N)', 'not an argument'),
    ('p.19', '      COMMON A,B,C\n      DIMENSION D(3)', 'EQUIVALENCE (B,D(3))', 'below'),
    ('p.17', '', 'CALL JOE(B,SIN(A),SIN)', 'EXTERNAL'), ('p.20', '      COMMON A', 'DATA A(1.)', 'blank'),
    ('p.15', '', 'A=AMAX1(B)', 'arguments'), ('p.7', '', 'A=B.AND.C', 'logical'),
    ('p.20', '', 'REAL Z(5)', 'name'), ('p.10', '', 'NOT A STATEMENT', 'not a statement'),
]


def compare(want, w):
    if want is None:
        return True
    if want is T or want is N:
        return bool(w >> 4 & 1) == want
    if isinstance(want, str) and want.startswith('H:'):
        return w == J.text_words(want[2:])[0]
    got = J.number(w)
    if got is None:
        return False
    if isinstance(want, int):
        return got == want and J.is_integer_form(w)
    if isinstance(want, str) and want[0] == '~':
        # a library routine's result: 32 units of the 48th bit, which covers the
        # bounds decks/fortran_lib/README.md gives for these arguments
        v = F(want[1:])
        return abs(got - v) <= max(abs(v), 1) * F(32, 1 << 48)
    want = F(want)
    if want.denominator & want.denominator - 1 == 0:
        return got == want
    return abs(got - want) <= abs(want) * F(2, 1 << 47)


def show(w):
    v = J.number(w)
    return '%016x' % w + ('' if v is None else ' (%s)' % (int(v) if v == int(v) else float(v)))


def main():
    args, fails = sys.argv[1:], []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    if '--sub' in args:
        i = args.index('--sub')
        mod, old, new = args[i + 1:i + 4]
        del args[i:i + 4]
        inject(mod, old, new)
    total = 0
    for name, p in PROGRAMS.items():
        if args and name not in args:
            continue
        units = J.compile_text(p['source'])
        for u in units:
            p2 = J.assembly.assemble(u.strap)
            d = J.assembly.second_opinion(u.strap, p2.image.words)
            check(not d, '%s %s: strap2 has no message, and strap_asm gives the same %d words%s'
                  % (name, u.name, len(p2.image.words), '' if not d else ' but %d' % len(d)))
        job = J.Job(units, cards=p.get('cards', ()), files=p.get('files', ()),
                    extra=p.get('extra'))
        job.run('StretchFortran4%sTb' % name.capitalize(), job.span() + [(J.PRINT, 17 * 40)])
        total += job.steps or 0
        check(job.halted, '%s: halted (%s steps)' % (name, job.steps))
        if not job.halted:
            print(job.out[-600:])
            continue
        check(job.stop == p.get('stop', '$EOJ'), '%s: stopped by %s' % (name, job.stop))
        for (unit, var), want in p['expect'].items():
            got = job.words(unit, var)
            bad = ['%d: %s, want %s' % (k + 1, show(w), x)
                   for k, (x, w) in enumerate(zip(want, got)) if not compare(x, w)]
            check(len(want) == len(got) and not bad, '%s %s %s: %d values%s'
                  % (name, unit, var, sum(x is not None for x in want),
                     (' -- ' + '; '.join(bad[:4])) if bad else ''))
        got, want = job.lines(), p.get('lines', [])
        for k in range(max(len(got), len(want))):
            g, x = (v[k] if k < len(v) else None for v in (got, want))
            check(g == x, '%s line %d: %r%s' % (name, k + 1, g, '' if g == x else ', want %r' % x))
    if not args:
        for u in J.compile_text(COMPILED):
            d = J.assembly.second_opinion(u.strap, J.assembly.assemble(u.strap).image.words)
            check(not d, 'COMPILED %s: assembled, the two assemblers agree (not run)' % u.name)
        for page, before, stmt, text in REFUSED:
            src = (before + '\n' if before else '') + '      ' + stmt + \
                '\n    1 CONTINUE\n    2 FORMAT(I5)\n      END'
            try:
                J.compile_text(src)
                msg = 'accepted'
            except J.fortran4.CompileError as e:
                msg = str(e)
            check(text in msg, '%s, %s: %s' % (page, stmt, msg))
    print('STEPS %d in all' % total)
    print('%d checks failed' % len(fails) if fails else 'ALL CHECKS PASSED')
    return 1 if fails else 0


def inject(mod, old, new):
    """Replace one text in a compiler module, in this process only."""
    m = sys.modules['fortran4.' + mod]
    src = open(m.__file__).read()
    old, new = old.replace('\\n', '\n'), new.replace('\\n', '\n')
    if src.count(old) != 1:
        raise SystemExit('--sub: %r occurs %d times in %s' % (old, src.count(old), mod))
    exec(compile(src.replace(old, new), m.__file__, 'exec'), m.__dict__)
    for user in ('expand', 'deck'):         # they hold names from the others
        if user != mod:
            u = sys.modules['fortran4.' + user]
            exec(compile(open(u.__file__).read(), u.__file__, 'exec'), u.__dict__)
    J.fortran4.compile_deck = sys.modules['fortran4.deck'].compile_deck
    J.fortran4.compile_cards = sys.modules['fortran4.deck'].compile_cards
    print('INJECTED %s: %r -> %r' % (mod, old, new))


if __name__ == '__main__':
    sys.exit(main())
