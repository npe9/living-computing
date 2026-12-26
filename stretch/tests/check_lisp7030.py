#!/usr/bin/env python3
"""check_lisp7030.py [--long] [--mcp] [--only NAME] [--sub OLD NEW]... --
decks/lisp7030.strap, the LISP 1.5 written for the 7030 in 2026 from the LISP
1.5 Programmer's Manual (docs/lisp7030.md), run on cards.

HOW.  The deck is a problem program for MCP.  Here it runs without MCP: in a
temporary copy MCPSW is 0, HEAPE makes the cells as many as a run wants, and the
cards, punched by strap/cards.py, are appended at INB.  The lines it would give
$SPR are read back from OUTB.  Assembled by strap_asm.

WHAT IS CHECKED
  cases   144 doublets, their printed values.  M marks one whose input and value
          the manual gives (read in its text layer, not in the page image; the
          small functions they need are written here after its description);
          O is ours, the value worked out from the manual's rule or by
          arithmetic.
  errors  a doublet for each error number the interpreter can give, the number
          and the object printed (G2 and GC2: --long; R4 and GC1 are NOT
          tested); ERRORSET; TRACE.
  wang    decks/lisp/wang.lisp: the two theorems the manual proves, and four of
          ours, two of them false.  The program is ours, not the manual's.
  diff    decks/lisp/diff.lisp: derivatives, one evaluated.
  gc      wang in 3000 cells collects, and prints what it prints in 50000.
  layout  the push-down list ends below the cells (it once did not: atoms lost
          their names when a recursion went deep).
  --long  cases, wang and diff in as few cells as they fit in; endless recursion
          (G2) and endless growth (GC2), and the next doublet evaluated.
  --mcp   the same decks as jobs under MCP, by emu/run_job.py: the printer lines
          must be OUTB's.  EMULATOR ONLY.

RUN 2026-12-25 on the emulator (emu/with_emu.sh), 215 checks, 229 with --long
--mcp; and 2026-12-26 on the Bluespec model, the 215.

INJECTIONS, OBSERVED 2026-12-25 on the emulator (--sub on the temporary deck;
no file is touched): the number of checks that fail, and which.
   1 EVAL without APVAL: 24: whatever uses T, F or CSET
   2 FUNCTION as QUOTE: 1: the FUNARG whose variable is rebound
   3 FUNARG applied with the caller's a-list: 1: the same
   4 a COND in a PROG that runs out gives NIL: 3: REV, LENG, the A3 case
   5 RETURN leaves every PROG: 2: REV, the nested PROG
   6 GC: the cdr of a list cell is not kept: 39: the run ends early: cases, wang
     in 3000
   7 GC: the push-down list is not a root: 1: the RECLAIM case made for it; an
     earlier, simpler one SURVIVED, its cell still being in an index register
   8 GC: registers $1 and $2 are not roots: 2: wang in 3000 cells
   9 a silent ERRORSET leaves the push-down list: 1: the list around it;
     SURVIVED until that case was added
  10 EQUAL compares only the cars: 1: EQUAL ((A B) (A C))
  11 no overflow test on a fixed sum: 1: the G1 case
  12 a comma is a letter: 1: the card with commas
  13 Q numbers are decimal: 3: LOGAND, LOGXOR, the Q list
  14 column 73 is read: 202: everything: the first card is
     never asked for
  15 the printed exponent is one too small: 1: the list of floating numbers
  16 DEFLIST adds instead of replacing: 6: the YB cases
  17 the cells begin inside the push-down list: 1: layout (the runs pass: they
     do not go deep)
  18 APPLY passes over EXPR: 19: every DEFINEd function
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(STRETCH, 'strap'))
import cards                                  # noqa: E402
from charsets import A                        # noqa: E402
from strap_asm import assemble                # noqa: E402

DECK = os.path.join(STRETCH, 'decks', 'lisp7030.strap')
LISP = os.path.join(STRETCH, 'decks', 'lisp')
MODULE = 'StretchLisp7030Tb'
OUTB, OUTW = 0o220000, 24000                  # the deck's OUTB, to the end of storage
ENTER = 'FUNCTION EVALQUOTE HAS BEEN ENTERED, ARGUMENTS..'
VALUE = 'END OF EVALQUOTE, VALUE IS..'
END = 'END OF LISP RUN'
CHAR = {v: k for k, v in A.items()}
M, O = 'manual', 'ours'
CASES = [
    (M, 'CAR ((A B C))', 'A'),
    (M, 'CDR ((A B C))', '(B C)'),
    (M, 'CONS (A (B C))', '(A B C)'),
    (M, 'CADR ((A B C))', 'B'),
    (M, 'CADDR ((A B C))', 'C'),
    (M, 'EQ (A A)', '*T*'),
    (M, 'EQ (A B)', 'NIL'),
    (M, 'ATOM ((U . V))', 'NIL'),
    (M, '(LAMBDA (X) (ATOM (CAR X))) ((U . V))', '*T*'),
    (M, '(LAMBDA (X Y) (CONS (CAR X) Y)) ((A B) (C D))', '(A C D)'),
    (M, 'DEFINE (((FF (LAMBDA (X) (COND ((ATOM X) X) (T (FF (CAR X)))))) ))', '(FF)'),
    (M, 'FF (((A . B) . C))', 'A'),
    (M, 'SUBST ((X . A) B ((A . B) . C))', '((A X . A) . C)'),
    (M, 'APPEND ((A B) (C D E))', '(A B C D E)'),
    (M, 'PAIR ((A B C) (U V W))', '((A . U) (B . V) (C . W))'),
    (M, 'SUBLIS (((X . SHAKESPEARE) (Y . (THE TEMPEST))) (X WROTE Y))', '(SHAKESPEARE WROTE (THE TEMPEST))'),
    (M, 'DEFINE ((\n(MEMBR (LAMBDA (A X) (COND ((NULL X) F) ((EQ A (CAR X)) T)\n (T (MEMBR A (CDR X))))))\n(UNION (LAMBDA (X Y) (COND ((NULL X) Y) ((MEMBR (CAR X) Y) (UNION (CDR X) Y))\n (T (CONS (CAR X) (UNION (CDR X) Y))))))\n(INTERSECTION (LAMBDA (X Y) (COND ((NULL X) NIL) ((MEMBR (CAR X) Y)\n (CONS (CAR X) (INTERSECTION (CDR X) Y))) (T (INTERSECTION (CDR X) Y)))))\n))', '(MEMBR UNION INTERSECTION)'),
    (M, 'INTERSECTION ((A1 A2 A3) (A1 A3 A5))', '(A1 A3)'),
    (M, 'UNION ((X Y Z) (U V W X))', '(Y Z U V W X)'),
    (M, '(LAMBDA (L) (MAPLIST L (FUNCTION (LAMBDA (J) (CONS (CAR J) (QUOTE X)))))) ((A B (C D)))', '((A . X) (B . X) ((C D) . X))'),
    (M, 'DEFINE (( (REV (LAMBDA (X) (PROG (Y Z)\nA (COND ((NULL X) (RETURN Y))) (SETQ Z (CAR X)) (COND ((ATOM Z) (GO B)))\n (SETQ Z (REV Z)) B (SETQ Y (CONS Z Y)) (SETQ X (CDR X)) (GO A)))) ))', '(REV)'),
    (M, 'REV ((A ((B C) D)))', '((D (C B)) A)'),
    (M, 'DEFINE (((LENG (LAMBDA (L) (PROG (U V) (SETQ V 0) (SETQ U L)\n A (COND ((NULL U) (RETURN V))) (SETQ U (CDR U)) (SETQ V (ADD1 V)) (GO A))))))', '(LENG)'),
    (M, 'LENG ((A B C D))', '4'),
    (M, 'DEFINE (((FACT (LAMBDA (N) (COND ((ZEROP N) 1) (T (TIMES N (FACT (SUB1 N)))))))))', '(FACT)'),
    (O, 'FACT (5)', '120'),
    (O, 'FACT (16)', '20922789888000'),
    (M, '(LAMBDA () (MAX 3 2.0)) ()', '3.0'),
    (O, 'LENGTH ((A (B C) D))', '3'),
    (O, 'REVERSE ((A (B C) D))', '(D (B C) A)'),
    (O, 'MEMBER ((A B) (X (A B) Y))', '*T*'),
    (O, 'MEMBER (Q (X (A B) Y))', 'NIL'),
    (O, 'EFFACE (B (A B C B))', '(A C B)'),
    (O, 'EFFACE (A (A B))', '(B)'),
    (O, 'EFFACE (Z (A B))', '(A B)'),
    (O, 'NCONC ((A B) (C))', '(A B C)'),
    (O, 'NCONC (NIL (C))', '(C)'),
    (O, 'COPY ((A (B . C) 3))', '(A (B . C) 3)'),
    (O, '(LAMBDA () (CONC (QUOTE (A)) (QUOTE (B C)) (QUOTE (D)))) ()', '(A B C D)'),
    (O, 'ATTRIB (ZZ (COLOR RED))', '(COLOR RED)'),
    (O, 'GET (ZZ COLOR)', 'RED'),
    (O, 'GET (ZZ SIZE)', 'NIL'),
    (O, 'PROP (ZZ COLOR (LAMBDA () NONE))', '(RED)'),
    (O, 'PROP (ZZ SIZE (LAMBDA () (QUOTE NONE)))', 'NONE'),
    (O, 'REMPROP (ZZ COLOR)', 'NIL'),
    (O, 'GET (ZZ COLOR)', 'NIL'),
    (O, 'DEFLIST (((YA 1) (YB (2 3))) IND)', '(YA YB)'),
    (O, 'GET (YB IND)', '(2 3)'),
    (O, 'DEFLIST (((YB 9)) IND)', '(YB)'),
    (O, 'GET (YB IND)', '9'),
    (O, 'CDR (YB)', '(IND 9)'),
    (O, 'FLAG ((YA YB) HOT)', 'NIL'),
    (O, 'CDR (YB)', '(HOT IND 9)'),
    (O, 'FLAG ((YB) HOT)', 'NIL'),
    (O, 'CDR (YB)', '(HOT IND 9)'),
    (O, 'REMFLAG ((YB) HOT)', 'NIL'),
    (O, 'CDR (YB)', '(IND 9)'),
    (O, 'CSET (PI 3.14159265)', '3.14159265'),
    (O, '(LAMBDA () PI) ()', '3.14159265'),
    (O, 'CSETQ (KK (PLUS 1 2))', '3'),
    (O, '(LAMBDA () KK) ()', '3'),
    (O, 'SASSOC (B ((A . 1) (B . 2)) (LAMBDA () NIL))', '(B . 2)'),
    (O, 'SASSOC (C ((A . 1) (B . 2)) (LAMBDA () (QUOTE NO)))', 'NO'),
    (O, 'SEARCH ((A 3 B) (LAMBDA (X) (NUMBERP (CAR X))) (LAMBDA (X) (CDR X)) (LAMBDA (X) (QUOTE NONE)))', '(B)'),
    (O, 'SEARCH ((A B) (LAMBDA (X) (NUMBERP (CAR X))) CDR (LAMBDA (X) (QUOTE NONE)))', 'NONE'),
    (O, 'MAPLIST ((A B C) (LAMBDA (J) J))', '((A B C) (B C) (C))'),
    (O, 'MAPCON ((A B) (LAMBDA (J) (LIST (CAR J) (CAR J))))', '(A A B B)'),
    (O, 'MAP ((A B) CAR)', 'NIL'),
    (O, '(LAMBDA (X) (SELECT X ((QUOTE A) 1) ((QUOTE B) 2) 99)) (B)', '2'),
    (O, '(LAMBDA (X) (SELECT X ((QUOTE A) 1) ((QUOTE B) 2) 99)) (Z)', '99'),
    (O, '(LAMBDA (X) (AND X (NOT NIL) (NUMBERP 3))) (Q)', '*T*'),
    (O, '(LAMBDA (X) (AND X NIL)) (Q)', 'NIL'),
    (O, '(LAMBDA (X) (OR NIL X)) (Q)', '*T*'),
    (O, '(LAMBDA () (OR)) ()', 'NIL'),
    (O, '(LAMBDA () (AND)) ()', '*T*'),
    (O, 'RPLACA ((A B) C)', '(C B)'),
    (O, 'RPLACD ((A B) C)', '(A . C)'),
    (O, 'PROG2 (A B)', 'B'),
    (O, 'EQUAL ((A (B 3) . 1.5) (A (B 3) . 1.5))', '*T*'),
    (O, 'EQUAL ((A B) (A C))', 'NIL'),
    (O, 'EQUAL (1.0 1.000001)', '*T*'),
    (O, 'EQUAL (1.0 1.00001)', 'NIL'),
    (O, 'EQUAL (3 -3)', 'NIL'),
    (O, '(LAMBDA (X) (LIST X T F NIL (QUOTE T))) (1)', '(1 *T* NIL NIL T)'),
    (O, '(LABEL LAST (LAMBDA (X) (COND ((NULL (CDR X)) (CAR X)) (T (LAST (CDR X)))))) ((A B C))', 'C'),
    (O, '(LAMBDA (X) (MAPLIST (QUOTE (1 2 3)) (FUNCTION (LAMBDA (J) (PLUS X (CAR J)))))) (10)', '(11 12 13)'),
    (O, '(LAMBDA (F) (F 3 4)) (CONS)', '(3 . 4)'),
    (O, '(LAMBDA (X) ((FUNCTION (LAMBDA (Y) (CONS X Y))) 2)) (1)', '(1 . 2)'),
    (O, '(LAMBDA (X) ((LAMBDA (G X) (G 5)) (FUNCTION (LAMBDA (Y) (CONS X Y))) 7)) (1)', '(1 . 5)'),
    (O, '(LAMBDA (X) ((LAMBDA (G X) (G 5)) (QUOTE (LAMBDA (Y) (CONS X Y))) 7)) (1)', '(7 . 5)'),
    (O, 'EVAL ((CONS X (QUOTE B)) ((X . A)))', '(A . B)'),
    (O, 'EVLIS ((X 3 Y) ((X . A) (Y . B)))', '(A 3 B)'),
    (O, '(LAMBDA () (PLUS 1 2 -10)) ()', '-7'),
    (O, '(LAMBDA () (PLUS 1 2.5)) ()', '3.5'),
    (O, '(LAMBDA () (TIMES 3 -4 5)) ()', '-60'),
    (O, '(LAMBDA () (TIMES 1.5 2)) ()', '3.0'),
    (O, 'DIFFERENCE (3 5)', '-2'),
    (O, 'MINUS (0)', '0'),
    (O, 'MINUS (2.5)', '-2.5'),
    (O, 'QUOTIENT (17 5)', '3'),
    (O, 'QUOTIENT (-17 5)', '-3'),
    (O, 'REMAINDER (-17 5)', '-2'),
    (O, 'DIVIDE (17 5)', '(3 2)'),
    (O, 'QUOTIENT (1.0 3)', '0.333333333'),
    (O, 'REMAINDER (7.5 2.0)', '1.5'),
    (O, 'REMAINDER (1.5 2)', '1.5'),
    (O, 'RECIP (4.0)', '0.25'),
    (O, 'RECIP (4)', '0'),
    (M, 'RECIP (1)', '0'),
    (O, '(LAMBDA (X) (LIST (CONS X 2) ((LAMBDA (Y) (LIST Y (RECLAIM))) (LIST 4 5))\n (CONS 3 X))) (A)',
     '((A . 2) ((4 5) NIL) (3 . A))'),
    (O, 'EXPT (2 47)', '140737488355328'),
    (O, 'EXPT (2.0 -2)', '0.25'),
    (O, 'EXPT (-3 3)', '-27'),
    (O, 'EXPT (5 0)', '1'),
    (O, 'LESSP (2 2.5)', '*T*'),
    (O, 'LESSP (3 -4)', 'NIL'),
    (O, 'GREATERP (3 -4)', '*T*'),
    (O, 'ZEROP (0)', '*T*'),
    (O, 'ZEROP (0.0)', '*T*'),
    (O, 'ONEP (1.0)', '*T*'),
    (O, 'ONEP (2)', 'NIL'),
    (O, 'MINUSP (-1)', '*T*'),
    (O, 'NUMBERP (A)', 'NIL'),
    (O, 'FIXP (3)', '*T*'),
    (O, 'FLOATP (3)', 'NIL'),
    (O, 'FLOATP (3.0)', '*T*'),
    (O, '(LAMBDA () (LOGOR 14Q 3Q)) ()', '15'),
    (O, '(LAMBDA () (LOGAND 14Q 6Q)) ()', '4'),
    (O, '(LAMBDA () (LOGXOR 14Q 6Q)) ()', '10'),
    (O, 'LEFTSHIFT (5 3)', '40'),
    (O, 'LEFTSHIFT (40 -3)', '5'),
    (O, '(LAMBDA () (MIN 3 2 7)) ()', '2'),
    (O, 'CAR ((1 . 2))', '1'),
    (O, 'CDR ((77Q 77Q3 -5Q 281474976710655))', '(32256 -5 281474976710655)'),
    (O, 'CDR ((X 1.5 -0.001 1.0E10 -2.5E-7 123456789.0 1.0E9 0.00099 6.02E23 1.0E-300 0.1 12.0E-1 999999999.9))', '(1.5 -0.001 1.0E10 -2.5E-7 123456789.0 1.0E9 9.9E-4 6.02E23 1.0E-300 0.1 1.2 1.0E9)'),
    (O, 'CDR ((A,B , C.D))', '(B C . D)'),
    (O, 'CAR ((()))', 'NIL'),
    (O, 'CDR ((A . (B . (C . NIL))))', '(B C)'),
    (O, 'CDR ((X $$*A B(C* * + -))', '(A B(C * + -)'),
    (O, 'CAR ((ABCDEFGHIJKLMNOPQRSTUVWXYZ1234))', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ1234'),
    (O, 'READ () (P Q)', '(P Q)'),
    (O, 'GENSYM ()', 'G00001'),
    (O, 'GENSYM ()', 'G00002'),
    (O, 'RECLAIM ()', 'NIL'),
]
# (doublet, the lines after its arguments).  The numbers are Section VI's.
ERRORS = [
    ('UNDEF (A)', ['ERROR NUMBER A2', 'UNDEF']),
    ('APPLY (LOGOR (1.5) NIL)', ['ERROR NUMBER A2', 'LOGOR']),
    ('3 (A)', ['ERROR NUMBER A2', '3']),
    ('EVAL (FOO NIL)', ['ERROR NUMBER A8', 'FOO']),
    ('EVAL ((FOO 1) NIL)', ['ERROR NUMBER A9', '(FOO 1)']),
    ('EVAL ((1.5) NIL)', ['ERROR NUMBER A9', '(1.5)']),
    ('(LAMBDA (X) (COND (NIL 1))) (3)', ['ERROR NUMBER A3', 'NIL']),
    ('(LAMBDA (X) (PROG () (COND (NIL 1)) (RETURN X))) (3)', [VALUE, '3']),
    ('(LAMBDA (X) (SETQ Y 1)) (3)', ['ERROR NUMBER A4', 'Y']),
    ('(LAMBDA (X) (SET (QUOTE Y) 1)) (3)', ['ERROR NUMBER A5', 'Y']),
    ('(LAMBDA (X) (PROG2 (SET (QUOTE X) 4) X)) (3)', [VALUE, '4']),
    ('(LAMBDA (X) (PROG (Y) (GO L))) (3)', ['ERROR NUMBER A6', 'L']),
    ('(LAMBDA (X) (CONS (GO L) 1)) (3)', ['ERROR NUMBER A6', 'L']),
    ('ERROR ((WRONG THING))', ['ERROR NUMBER A1', '(WRONG THING)']),
    ('(LAMBDA (X) X) (1 2)', ['ERROR NUMBER F2', '(2)']),
    ('(LAMBDA (X Y) X) (1)', ['ERROR NUMBER F3', '(Y)']),
    ('PAIR ((A) (C D))', ['ERROR NUMBER F2', '(D)']),
    ('PAIR ((A B) (C))', ['ERROR NUMBER F3', '(B)']),
    ('QUOTIENT (3 0)', ['ERROR NUMBER G1', 'NIL']),
    ('REMAINDER (3.0 0)', ['ERROR NUMBER G1', 'NIL']),
    ('EXPT (10 15)', ['ERROR NUMBER G1', 'NIL']),
    ('(LAMBDA () (TIMES 1.0E300 1.0E300)) ()', ['ERROR NUMBER G1', 'NIL']),
    ('(LAMBDA () (TIMES 1.0E-300 1.0E-300)) ()', [VALUE, '0.0']),
    ('(LAMBDA () (PLUS 281474976710655 1)) ()', ['ERROR NUMBER G1', 'NIL']),
    ('(LAMBDA (X) (PLUS X (QUOTE B))) (3)', ['ERROR NUMBER I3', 'B']),
    ('LEFTSHIFT (1.5 2)', ['ERROR NUMBER I4', '1.5']),
    ('EXPT (2 1.5)', ['ERROR NUMBER NB1', '1.5']),
    ('DEFINE (((3 4)))', ['ERROR NUMBER NB2', '3']),
    ('PRIN1 ((A))', ['ERROR NUMBER P1', '(A)']),
    ('CAR (NIL)', [VALUE, 'NIL']),
    ('CDR ((7))', [VALUE, 'NIL']),
    ('(LAMBDA (X) (ERRORSET (QUOTE (CONS X 1)) 9 T\n (LIST (CONS (QUOTE X) X)))) (Z)', [VALUE, '((Z . 1))']),
    ('ERRORSET ((FOO 1) 9 T NIL)', ['ERROR NUMBER A9', '(FOO 1)', VALUE, 'NIL']),
    ('ERRORSET ((FOO 1) 9 NIL NIL)', ['((FOO 1) 9 NIL NIL)', VALUE, 'NIL']),
    ('(LAMBDA (X) (LIST X (ERRORSET (QUOTE (CONS 1 (CONS 2 (FOO))))\n 9 NIL NIL) X)) (3)', [VALUE, '(3 NIL 3)']),
    ('ERRORSET ((CONS (ERRORSET (QUOTE (FOO 1)) 1 NIL NIL) (BAR)) 9 T NIL)', ['ERROR NUMBER A9', '(BAR)', VALUE, 'NIL']),
    ('(LAMBDA (X) (PROG (Y) (SETQ Y (PROG (Z) (RETURN X)))\n (RETURN (LIST X Y)))) (3)', [VALUE, '(3 3)']),
    ('(LAMBDA (X) (PROG (Y))) (3)', [VALUE, 'NIL']),
    ('(LAMBDA (X) (PROG () (PRIN1 (QUOTE ABC)) (PRIN1 BLANK) (PRIN1 LPAR)\n (TERPRI) (PRINT X) (RETURN DOLLAR))) (3)', ['ABC (', '3', VALUE, '$']),
    ('DEFINE (((FF (LAMBDA (X) (COND ((ATOM X) X) (T (FF (CAR X))))))))', [VALUE, '(FF)']),
    ('TRACE ((FF))', [VALUE, 'NIL']),
    ('FF (((A) B))', ['ARGUMENTS OF FF', '(((A) B))', 'ARGUMENTS OF FF', '((A))', 'ARGUMENTS OF FF', '(A)', 'VALUE OF FF', 'A', 'VALUE OF FF', 'A', 'VALUE OF FF', 'A', VALUE, 'A']),
    ('UNTRACE ((FF))', [VALUE, 'NIL']),
    ('FF (((A) B))', ['(((A) B))', VALUE, 'A']),
    ('CAR ((LAST ONE)) 12345678901234567890', [VALUE, 'LAST', 'ERROR NUMBER R6', 'NIL']),
    ('CAR ((LAST ONE)) )', [VALUE, 'LAST', 'ERROR NUMBER R1', 'NIL']),
    ('CAR ((LAST ONE)) ( . B)', [VALUE, 'LAST', 'ERROR NUMBER R2', 'NIL', 'ERROR NUMBER R1', 'NIL']),
    ('CAR ((LAST ONE)) ABCDEFGHIJKLMNOPQRSTUVWXYZ12345', [VALUE, 'LAST', 'ERROR NUMBER R5', 'NIL']),
    ('CAR ((LAST ONE)) 12AB', [VALUE, 'LAST', 'ERROR NUMBER R3', 'NIL']),
    ('CAR ((LAST ONE)) 1.0E999', [VALUE, 'LAST', 'ERROR NUMBER CH2', 'NIL']),
]
LONG = [
    ('DEFINE (((LOOP (LAMBDA (X) (CONS 1 (LOOP X))))))', [VALUE, '(LOOP)']),
    ('LOOP (1)', ['ERROR NUMBER G2', 'X']),
    ('DEFINE (((GROW (LAMBDA (X) (PROG () A (SETQ X (CONS 1 X)) (GO A))))))', [VALUE, '(GROW)']),
    ('GROW (NIL)', ['ERROR NUMBER GC2']),
    ('CAR ((STILL HERE))', [VALUE, 'STILL']),
]
WANG = ['(THEOREM PROVE MEET LEFT LEFT2 RIGHT RIGHT2)', '*T*', '*T*', 'NIL', '*T*', '*T*', 'NIL']
DIFF = ['(D SUM PROD)', '(PLUS TIMES EXPT)', '(PLUS (TIMES 3 (TIMES 2 X)) A)',
        '(TIMES 3 (EXPT (PLUS X 1) 2))', '(PLUS (TIMES X X) (TIMES X (PLUS X X)))', '37']


def card_lines(doublets):
    """Doublets on cards of 72 columns, broken at blanks, and STOP."""
    out = []
    for d in doublets:
        for ln in d.split('\n'):
            while len(ln) > 72:
                k = ln.rfind(' ', 0, 72)
                out.append(ln[:k])
                ln = ln[k:]
            out.append(ln)
    return out + ['STOP)))']


def one(text, old, new):
    if text.count(old) != 1:
        raise SystemExit('%r occurs %d times in the deck, need exactly 1' % (old, text.count(old)))
    return text.replace(old, new)


def build(lines, cells, subs):
    if max(map(len, lines)) > 72:
        raise SystemExit('a card goes past column 72')
    src = open(DECK).read()
    for old, new in subs:
        src = one(src, old, new)
    src = re.sub(r'^MCPSW .*$', 'MCPSW   DD(BU,64), 0', src, count=1, flags=re.M)
    src = one(src, 'HEAP+61440.0', 'HEAP+%d.0' % cells)
    src = one(src, 'INE     VF, INB\n', 'INE     VF, INB+%d.0\n' % (15 * len(lines)))
    data = ['        SLC, (8)200000.0'] + ['        DD(BU,64), (8)%o' % w
                                          for ln in lines for w in cards.card_words(ln)]
    return one(src, '        END, START', '\n'.join(data) + '\n        END, START')


def text_line(words):
    return ''.join(CHAR.get(c, '?') for w in words for c in w.to_bytes(8, 'big'))[1:].rstrip()


def run(lines, cells, subs):
    """(halted well, the printed lines, collections, symbols)"""
    src = build(lines, cells, subs)
    sym = assemble(src).symtab
    gcn = sym['GCN'] // 64
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, 'lisp7030.strap')
        with open(deck, 'w') as f:
            f.write(src)
        r = subprocess.run(['./run_program.sh', deck, MODULE, 'PC=%d' % (sym['HALT'] // 32),
                            'DUMP=%d,%d' % (gcn, OUTB + OUTW - gcn), 'STEPS=200000000',
                            'FASTLOAD=' + os.path.join(tmp, MODULE + '.hex')],
                           cwd=HERE, capture_output=True, text=True)
    mem = {int(a): int(v, 16) for a, v in re.findall(r'^MEMDUMP (\d+) ([0-9a-f]{16})$', r.stdout, re.M)}
    out = []
    for i in range(OUTW // 17):
        w = [mem.get(OUTB + 17 * i + j, 0) for j in range(17)]
        if w[0] >> 56 != 32:                  # no carriage control: the last line was before
            break
        out.append(text_line(w))
    ok = r.returncode == 0 and 'ALL TESTS PASSED' in r.stdout
    if not ok:
        print('\n'.join(ln for ln in (r.stdout + r.stderr).splitlines() if 'MEMDUMP' not in ln)[-600:])
    return ok, out, mem.get(gcn, 0) >> 46, sym


def results(out):
    """Per doublet, the lines after ENTER; the value's first line."""
    parts, cur = [], None
    for ln in out:
        if ln == ENTER:
            cur = []
            parts.append(cur)
        elif cur is not None and ln != END:
            cur.append(ln)
    return parts, [p[p.index(VALUE) + 1] if VALUE in p[:-1] else None for p in parts]


def main():
    args, subs, only = sys.argv[1:], [], None
    while '--sub' in args:
        i = args.index('--sub')
        subs.append((args[i + 1].replace('\\n', '\n'), args[i + 2].replace('\\n', '\n')))
        del args[i:i + 3]
    if '--only' in args:
        i = args.index('--only')
        only = args[i + 1]
        del args[i:i + 2]
    fails = 0

    def check(ok, what):
        nonlocal fails
        fails += not ok
        print(('PASS ' if ok else 'FAIL ') + what)

    def wanted(name):
        return only in (None, name)
    cases = card_lines(c[1] for c in CASES)
    files = {n: open(os.path.join(LISP, n + '.lisp')).read().splitlines() for n in ('wang', 'diff')}
    seen = {}

    def go(name, lines, cells):
        ok, out, n, sym = run(lines, cells, subs)
        check(ok and out[-1:] == [END], '%s in %d cells: runs to its end (%d lines, %d collections)'
              % (name, cells, len(out), n))
        return out, n, sym
    if wanted('cases'):
        out, _, sym = go('cases', cases, 50000)
        seen['cases'] = out
        got = results(out)[1]
        for k, (src, d, want) in enumerate(CASES):
            v = got[k] if k < len(got) else None
            check(v == want, '%-6s %s = %s' % (src, ' '.join(d.split())[:60], want) + ('' if v == want else ': got %r' % v))
        check(len(got) == len(CASES), 'cases: %d doublets, no more' % len(CASES))
        check(sym['PDL'] + 4096 * 64 <= sym['HEAP'], 'layout: the push-down list ends below the cells')

    def pairs(name, table, cells):
        out, _, _ = go(name, card_lines(d for d, _ in table), cells)
        parts = results(out)[0]
        for k, (d, want) in enumerate(table):
            p = parts[k] if k < len(parts) else []
            check(p[-len(want):] == want and (VALUE in want or VALUE not in p),
                  '%s: %s: %s' % (name, ' '.join(d.split())[:60], ' / '.join(want))
                  + ('' if p[-len(want):] == want else ': got %r' % p[-len(want):]))
    if wanted('errors'):
        pairs('errors', ERRORS, 50000)
    for name, want in (('wang', WANG), ('diff', DIFF)):
        if wanted(name):
            out, _, _ = go(name, files[name], 50000)
            seen[name] = out
            got = results(out)[1]
            for k, w in enumerate(want):
                v = got[k] if k < len(got) else None
                check(v == w, '%s %d = %s' % (name, k + 1, w) + ('' if v == w else ': got %r' % v))
    if wanted('gc'):
        ref = seen.get('wang') or run(files['wang'], 50000, subs)[1]
        out, n, _ = go('wang', files['wang'], 3000)
        check(n > 0 and out == ref, 'gc: %d collections, and the same lines' % n)
    if '--long' in args:
        for name, lines, cells in (('cases', cases, 1400), ('wang', files['wang'], 1700), ('diff', files['diff'], 1300)):
            ref = seen.get(name) or run(lines, 50000, subs)[1]
            out, n, _ = go(name, lines, cells)
            check(n > 4 and out == ref, 'gc: %s: %d collections, and the same lines' % (name, n))
        pairs('long', LONG, 9000)
    if '--mcp' in args:
        # with_emu.sh's import settings are not for run_job.py
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONSAFEPATH')}
        for name, lines in (('cases', cases), ('wang', files['wang'])):
            ref = seen.get(name) or run(lines, 50000, subs)[1]
            with tempfile.TemporaryDirectory() as tmp:
                p = os.path.join(tmp, name + '.lisp')
                with open(p, 'w') as f:
                    f.write('\n'.join(lines) + '\n')
                r = subprocess.run([sys.executable, os.path.realpath(os.path.join(STRETCH, 'emu', 'run_job.py')), '--job', 'LISP',
                                    os.path.realpath(DECK), p], capture_output=True, text=True, env=env)
            got = [ln.rstrip() for ln in re.findall(r'^PRINTER  -(.*)$', r.stdout, re.M)]
            got = got[got.index(ENTER):] if ENTER in got else got
            got = got[:got.index(END) + 1] if END in got else got
            if r.returncode or got != ref:
                print((r.stdout + r.stderr)[-800:])
            check(r.returncode == 0 and got == ref, 'mcp: %s: the job prints the same %d lines' % (name, len(ref)))
    print('%d CHECK(S) FAILED' % fails if fails else 'ALL CHECKS PASSED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
