#!/usr/bin/env python3
"""verify_fortran_decks.py -- host-side checks on the transcribed 7030
FORTRAN IV user decks in ../decks/fortran/ and ../decks/dtic/ (READMEs there).  Pure Python,
standard library only; no compiler exists yet, so these checks are what
stands between a transcription slip and the reconstructed compiler's
acceptance suite.

Language source: C22-6751, "IBM 7030 Data Processing System Reference
Manual, FORTRAN IV", May 1963 (docs/C22-6751_7030_FORTRAN_IV_May63.pdf;
PDF page = printed page).  Every page number below was read in the page
image.

What is checked, per deck (DECKS below):

  INK   Each card's non-blank columns against the ink layout measured
        from the page image by fortran_ink_layout.py (<deck>.ink.tsv,
        generated, committed).  A mismatch passes only when
        <deck>.notes.tsv lists that card and column as faint (character
        transcribed, cell blank in the ink), stray (ink, no character)
        or drift (the glyph printed off the grid).  A note no mismatch
        uses fails too, so the notes cannot go stale.
  COUNT Cards per page: ink lines on the page minus the non-card lines
        named in <deck>.map.tsv must equal the card range of that page.
  NOTES Each note's "reading" must be what the card holds at that column.
  COLS  Column discipline (C22-6751 p.5; control cards p.28 Figs. 12-14;
        IOD cards p.25 Fig. 4 and p.28): C in column 1 is a comment;
        label digits only in columns 1-5; column 6 continuation, and a
        continuation card leaves 1-5 blank; at most nine continuation
        cards; columns 73-80 blank unless the deck prints sequence
        numbers, which must then increase.
  LANG  Every statement's kind is in C22-6751, cited by page (STATEMENTS);
        the SUBTYPE fields are p.28's (LMAP is a recorded exception);
        names are 1-6 characters, the first alphabetic (p.5); every
        FORMAT parses under pp.11-12 with each nH count landing on a
        field boundary; parentheses balance; every function referenced
        is built in (p.15 Fig. 2), a closed library function (p.17), a
        FUNCTION in the deck, a dummy argument, or a recorded exception.
  LABEL Per program unit: no duplicate labels; every branch target is a
        defined, non-FORMAT statement; every format reference is a
        FORMAT; DO targets follow their DO; undefined and unreferenced
        labels are pinned (UNDEF_OK, UNREF).
  NAMES Names used exactly once in a program unit are pinned
        (SINGLETONS): a misread letter in a name shows as a new
        singleton.
  STRAP (IMSCAT) the subprograms behind T SUBTYPE,STRAP cards: C28-6129
        Fig. 1's columns; every symbol used is defined, once, in its unit;
        unused ones are pinned; a COMBLOCK reserves as many words as the
        FORTRAN units' labelled COMMON of that name.
  OUTPUT (CHITRAN) the printed run: FORMAT 2029 row layout, bars,
        frequency and group sums, CHISQUARE and degrees of freedom.
  DATA  (CHITRAN) the input cards and the tape read as the program reads
        them; each sample's mean, SD, max and min against the printed run.
  DATA, OUTPUT (Kolmogorov, AD0665291) the data sheet read as the program
        reads it (FORMATs 110-150, then READ (MEDIUM, FMT) with the FMT
        punched on the sheet), and the printed run: every record against
        the FORMAT that wrote it (literals at their columns, each number
        right-justified in its field), the echo against the cards, the
        data against ln(A + x), the E15.8 statistics recomputed, the test
        table's U(J), S(J), F(J) (normal CDF to 2.5E-6) and both
        absolute-difference columns to 13 decimals, D(n), the CRT plot
        headings' ALPHA and D(ALPHA) from the deck's own DATA lists.
  OUTPUT (NECKLACE, LA-3115-MS) the printed run: each record against its
        FORMAT (10 for the labelled arrays), the parameter block against the
        data deck read as E12.7, R**4 = R^4, and per print cycle TIME =
        TIMEA + XN*DT, ERGS = POWER*DT*SMC, E-DIST = ERGS*FE, the row
        totals, SUM-Q total = QPWR, QCK = SQT + QSUM + QLOSS, TEMP = UAI +
        DUSUM.
  OUTPUT (BI-CHI, AD0663887) both runs: each record against a FORMAT of
        the main program, the echoes against the data, the listings
        (run 2 ln(ATRAN+X)), the statistics and Q recomputed, the Q listing
        by C2 interval, the chi-square tables recounted and summed.
  OUTNOTES Each output note stands at its record and column; every '?'
        has an illegible or damaged note.  DNOTES the same for a
        <deck>.data_notes.tsv on single cards.
  IOD   Every constant unit in READ/WRITE/REWIND/BACKSPACE/END FILE has
        an IOD card (p.25), binary statements go to a B unit, decimal
        ones to a D unit (p.25 rules 1-2).  The name field is the unit
        and a B or D suffix (p.25 rules 1-2); a bare unit, which p.25
        allows for a DISK, a TAPE (assumed binary; p.26 Fig. 5) and a
        PRINTER or pseudo-IOD, must be pinned (iod_bare), because in
        this print B looks like 8 and "128" is a misread "12B".  A DISK
        IOD gives its arc count as the fourth field (p.26 Figs. 6-8),
        which only a job's single disk file may omit.

Injections, OBSERVED 2026-12-02 (each made in the CHITRAN transcription,
the run's FAIL lines recorded, the edit reversed by its exact inverse and
the file's sha256 compared with the original; clean run after each):
  [0] card 184 shifted one column right    INK card 184 cols 7, 12, 13, 22 (4 FAIL)
  [1] card 150 (label 202) deleted         COUNT 415 cards vs map 416; COUNT map
                                           covers 416 of 415; LABEL 202 undefined
                                           (cards 135, 145); INK and NOTES on every
                                           card after it (3951 FAIL)
  [2] FORMAT 7: 16H -> 15H (card 175)      LANG card 175 FORMAT unexpected 'T,I4,5H '
                                           (1 FAIL)
  [3] OBSERV -> OBSFRV (card 127)          NAMES CHI used once gains OBSFRV (1 FAIL)
  [4] label 27 -> 97 (card 180)            NOTES card 180; LABEL 97 twice (180, 206);
                                           LABEL 27 undefined x2 at card 178 (4 FAIL)
  [5] REWIND -> REW1ND (card 108)          LANG statement not in C22-6751 (1 FAIL)
  [6] continuation digit col 6 -> 5 (92)   INK card 92 cols 5, 6; LANG parentheses
                                           cards 91, 92; LANG statement not in the
                                           language; LABEL 1 twice (6 FAIL)
  [7] E15.8 -> E15,8 (card 358)            LANG FORMAT E15 without .d (1 FAIL)
  [8] IOD 12B -> 12D (card 6)              IOD 12D on DISK; binary WRITE (card 144)
                                           and READ (card 192) on a D unit (3 FAIL)
  [9] PBIN -> PRIN (card 260)              NOTES card 260; LANG punch option not on
                                           p.28 (2 FAIL)
  [10] GO TO 250 -> GO TO 25 (card 51)     INK card 51 col 15; LABEL 25 undefined
                                           (2 FAIL)
  [11] notes.tsv: card 116 note col 12->13 NOTES card 116 col 13 (1 FAIL)
  [12] card 115 put back to its first      NOTES card 115; INK card 115 col 12;
       reading GO TO(20,20,20,2001)        LABEL 2001 undefined; LABEL CHI
                                           unreferenced gains 204 (4 FAIL)
  [13] tape4156 record 32: 12.5 -> 12.3    DATA sample 2 mean 9.73200000 sd
                                           3.04123808 vs printed (1 FAIL)
  [14] tape4156 record 2: 20.4 one column  DATA record 2 field 1 not
       left                                right-justified F10.0 (1 FAIL)
  [15] data card 5: NOBS 150 -> 151        DATA record 20 field 7 blank; DATA
                                           sample 1 statistics (2 FAIL)
  Paths added for the LASL decks (OBSERVED 2026-12-02):
  [n1] la3115_necklace card 195: remark    INK card 195 col 73 (1 FAIL): with
       F115MAXV one column right           "remarks" in 73-80 the ink still
                                           places every character
  [n2] la3428_hotflo card 27: closing $    INK card 27 col 72; LANG FORMAT
       of the last literal removed         unclosed $ literal (2 FAIL)
  [n3] chitran card 23: FORMAT($X$,10A8)   INK cols 19-22; LANG FORMAT
       ($ not allowed in that deck)        unexpected '$X$,10A8' (5 FAIL)
  [n4] la3115_necklace card 461:           NAMES CP gains F4 (1 FAIL): an
       6.02E4 -> 6.02F4                    exponent is not a name, a misread is
  [n5] la3428_hotflo card 1: SUBTYPE,      LANG deck description 'FORTRAM' not
       FORTRAM (deck id in cols 67-71)     on p.28 (1 FAIL)
  [n6] ad0665291_kolmogorov card 1:        COLS TYPE card not p.28 Fig. 13
       TYPE,COMPILG0,FORTRAN,PM            (1 FAIL)
  [n7] ad0665291_kolmogorov card 3: tape   INK card 3 col 3; COLS card 3 IOD
       IOD name 1D -> 1                    name field '1' has no B/D suffix
                                           and is not pinned (2 FAIL; re-run
                                           2026-12-02 after p.25's "pure
                                           integer" TAPE rule was read in)
  Kolmogorov data and run (OBSERVED 2026-12-03):
  [k1] data card 7: 775. -> -775.          77 FAIL: ORIGINAL/TRANSFORMED DATA 12,
                                           MINIMUM .. SD, every row's X(J), U(J)
                                           and F(J) of run 1; A + x < 0 so run 2
                                           would print ERROR IN TRANSFORMATION;
                                           records left unaccounted for
  [k2] p.30 row 5 F(J) ...526 -> ...536    F(J)-S(J-1) and F(J)-S(J) of row 5
                                           (2 FAIL)
  [k3] p.30 row 9 F(J)-S(J) last digit     F(J)-S(J) row 9; the two columns'
       8 -> 3                              F(J) disagree in the 13th decimal
                                           (2 FAIL)
  [k4] D(  10) -> D(  11)                  D(11) vs the table's D(10) (1 FAIL)
  [k5] data card 3: NBR 7 one column left  DNOTES card 3 col 75; card 3 field
       (it would read as 70)               '7 ' not right-justified (2 FAIL)
  [k6] p.36 2.0794415417 -> ...427         run 2 TRANSFORMED DATA 1 vs ln(751 +
                                           x) (1 FAIL)
  [k7] p.29 MEAN -.48075000 -> -.48075100  OUTNOTES p.29 line 13; run 1 MEAN
                                           (2 FAIL)
  [k8] p.31 D(ALPHA) 0.190 -> 0.180        run 1 plot A vs ALPHA(4),
                                           TABLE(17,4) (1 FAIL)
  [k9] output_notes: p.30 line 8 col       OUTNOTES p.30 line 8 col 51 (1 FAIL)
       50 -> 51
  [k10] p.30 row 5 U(J) one column right   p.30 line 10 col 49 not F14.11
                                           (1 FAIL)
  [k11] one RANGE OVERFLOW line deleted    OUTNOTES p.30 line 33; 8 RANGE
                                           OVERFLOW lines, 9 printed (2 FAIL)
  BI-CHI input and printed runs (OBSERVED 2026-12-03):
  [b1] data card 9 X1(1) 5 -> 6           123 FAIL (run-1 listing, stats, every Q)
  [b2] p.38 OBS FREQ(6) 19 -> 18          OBS recount, CONTR(6), total (3 FAIL)
  [b3] p.38 C2(4) last digit 6 -> 7       C2(4) = -2 ln(1-P) (1 FAIL)
  [b4] p.34 MAX X1 40 -> 39               MAX X1 (1 FAIL)
  [b5] p.35 Q(30) ...7392 -> ...7382      Q(30) (1 FAIL)
  [b6] p.35 row 40 deleted                interval 1 lists (1 FAIL)
  [b7] p.42 transformed X1(1) 4 -> 5      ln(ATRAN1+X1(1)), its note (2 FAIL)
  [b8] p.38 total 21.5 -> 21.4            total vs contributions, its note (2 FAIL)
  [b9] p.38 row 3 one column right        layout, rows, total (3 FAIL)
  [b10] data card 24 NOTIC 15 -> 16       control echo, its note (2 FAIL)
  [b11] p.45 OBS FREQ(3) 1 -> 2           OBS recount, CONTR(3), total (3 FAIL)
  NECKLACE printed run (OBSERVED 2026-12-03):
  [n7] p.73 cycle 1 TEMP(1) 2.930290 ->    TEMP(1) vs UAI + DUSUM (1 FAIL)
       2.930390
  [n8] p.73 DENSTY 1.050000 -> 1.060000    DENSTY(1) vs CARD 5 (1 FAIL)
  [n9] p.73 E-DIST(5) ...9528 -> ...9628   E-DIST(5) = ERGS*FE (1 FAIL)
  [n10] p.73 cycle 2 TIME 8.161 -> 8.162   TIME = TIMEA + XN*DT (1 FAIL)
  [n11] p.73 E-DIST(5) one column left     line 53 col 64 not E14.6 (1 FAIL)
  [n12] data CARD 4 field 2 190 -> 180     BNDRYS(2) vs CARD 4 (1 FAIL)
  [n13] p.73 cycle 2 QCK 9.273245 ->       QCK = SQT + QSUM + QLOSS (1 FAIL)
        9.274245
  FIOD unit suffix, p.25-26 (OBSERVED 2026-12-02):
  [f1] chitran card 6: 12B -> 128 (the     NOTES card 6 col 6; COLS card 6 bare
       ink's B read as an 8)               '128' not pinned; IOD unit 12 has no
                                           IOD card at cards 109, 144, 189, 192
                                           (6 FAIL)
  [f2] chitran card 7: 10B -> 108          NOTES card 7 col 6; COLS card 7 bare
                                           '108' not pinned; IOD unit 10 has no
                                           IOD card at cards 20, 45, 108, 116
                                           (6 FAIL)
  [f3] chitran card 6: arc count 2899      INK card 6 cols 18-24 (7); COLS DISK
       dropped (IOD,DISK)                  IOD wants the arc count with 2 disk
                                           files (8 FAIL)
  [f4] kolmogorov pins.json: iod_bare      COLS card 5 '2' not pinned (1 FAIL)
       emptied
  IMSCAT, a deck with STRAP subprograms (OBSERVED 2026-12-24; line of the
  card file):
  [m1] 637 B,EMLF1R -> B,FMLF1R            STRAP FMLF1R not defined (1 FAIL)
  [m2] 749 DR(N),3120 -> DR(N),3130        STRAP COMMON /MTXCOM/ 43272 words vs the
                                           FORTRAN units' 43262 (1 FAIL)
  [m3] 758 SLCRCOM,VCMCOM -> ,VGMCOM       STRAP not defined; no COMBLOCK; /VCMCOM/
                                           empty vs 4 words (3 FAIL)
  [m4] 994 RRI -> RR1 (what was meant)     NOTES; NAMES loses RRI (2 FAIL)
  [m5] BESSEL PROD -> PR0D                 NAMES gains PR0D (1 FAIL)
  [m6] 670 name SMLF1I one column right    INK cols 2, 8; COLS name field (3 FAIL)
  [o1] chitran.output test 1 row 1         OUTPUT bar 4 X for frequency 5; OBS
       frequency 4. -> 5.                  FR 4.0 vs group sum 5.0; frequencies
                                           sum 151 vs NOBS 150 (3 FAIL)
  [o2] CHI SQU CONTR 4.045 -> 4.145        OUTPUT contributions sum 30.745 vs
                                           CHISQUARE 30.644881 (1 FAIL)
  [o3] test 1 DOF 12 -> 13                 OUTPUT 15 groups - IDFF vs printed 13
                                           (1 FAIL)
  [s1] ad0663887_bichi card 100: sequence COLS sequence 'BC000990' not after
       BC001000 -> BC000990                ('BC', 990) (1 FAIL; the ink mask is
                                           the same, only this check sees it)
  [s2] ad0663887_bichi.ink_params.tsv      433 FAIL: COUNT p.54 "58, map says cards
       PDF p.54 row loses its 'split'      60-118 (59)"; COUNT "map covers 731 of
       column; ink.tsv regenerated         732 cards"; 431 INK on cards 68-71,
                                           78, 80, 88-91, 98-101, 108-111, 117
                                           (the merged bands are dropped, so
                                           the rows below them shift)
  [s3] ad0663887_bichi.cards: card 120     8448 FAIL: COUNT "card file holds 731
       (PDF p.55, a split page) deleted    cards, the page map 732" and "map
                                           covers 732 of 731 cards"; 9 COLS
                                           "more than nine continuations"
                                           (cards 120-128); 16 NOTES; 8421 INK
                                           on 469 cards from 120 on. The
                                           sequence check stays silent: it
                                           checks order, not gaps of 10.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECKDIR = os.path.join(HERE, '..', 'decks', 'fortran')
DTICDIR = os.path.join(HERE, '..', 'decks', 'dtic')     # the decks of 2026-12-24 on


def deck_file(name, ext):
    """<deck><ext>, in decks/fortran or decks/dtic."""
    d = DTICDIR if os.path.exists(os.path.join(DTICDIR, name + '.cards')) else DECKDIR
    return os.path.join(d, name + ext)

# ---------------------------------------------------------------- tables
# Statement kinds -> C22-6751 printed page of the GENERAL FORM box (read
# in the page image).
STATEMENTS = {
    'assignment':      7,   # Ch.3 "Normal Arithmetic Statements"
    'stmt-function':  16,   # Arithmetic statement functions, general form p.16
    'GO TO':           8,   # unconditional
    'GO TO computed':  8,
    'GO TO assigned':  8,
    'ASSIGN':          8,
    'IF logical':      8,
    'IF arithmetic':  34,   # App. B Changes 1: "will accept the arithmetic-IF"
    'DO':              8,
    'CONTINUE':        9,
    'PAUSE':           9,
    'STOP':            9,
    'END':            10,
    'FORMAT':         11,
    'READ system':    13,
    'PUNCH':          13,
    'PRINT':          13,
    'READ binary':    13,
    'READ decimal':   14,
    'WRITE binary':   14,
    'WRITE decimal':  14,
    'END FILE':       14,
    'BACKSPACE':      14,
    'REWIND':         14,
    'FUNCTION':       16,
    'SUBROUTINE':     17,
    'CALL':           17,
    'EXTERNAL':       17,
    'RETURN':         18,
    'DIMENSION':      18,
    'EQUIVALENCE':    18,
    'COMMON':         19,
    'INTEGER':        20,
    'REAL':           20,
    'LOGICAL':        20,
    'FREQUENCY':      20,
    'DATA':           20,
}
BUILTIN_P15 = set('ABS IABS AINT INT AMOD MOD AMAX0 AMAX1 MAX0 MAX1 AMIN0 '
                  'AMIN1 MIN0 MIN1 FLOAT IFIX SIGN ISIGN DIM IDIM SQRT'.split())
CLOSED_P17 = set('ALOG SIN COS EXP ATAN TANH'.split())
# SUBTYPE fields, p.28: deck description, list option, punch option.
DECK_DESC = {'FORTRAN', 'A1', 'STRAP', 'BIN', 'DATA', 'FIOD'}
LIST_OPT = {'', 'LSTRAP', 'NOLIST'}
PUNCH_OPT = {'', 'PBIN', 'NOPUN'}
KEYWORDS = set('''GO TO IF DO CALL READ WRITE PRINT PUNCH REWIND BACKSPACE END
FILE FORMAT COMMON DIMENSION EQUIVALENCE INTEGER REAL LOGICAL EXTERNAL DATA
SUBROUTINE FUNCTION RETURN CONTINUE STOP PAUSE ASSIGN FREQUENCY'''.split())

# ----------------------------------------------------------- per-deck pins
DECKS = {
  'ad0646577_chitran': dict(
    sequence=False,      # the listing prints no columns 73-80
    data=lambda d: (chitran_data(d), chitran_output(d)),
    # Not in C22-6751 (May 1963), recorded rather than rejected:
    list_opt_extra={'LMAP'},      # every FORTRAN SUBTYPE card, pp.46-52
    functions_extra={
        'BOOL',   # CHI, printed p.47: TDENT(6)=BOOL(TADD2(3)) etc.
        'FREQ',   # TRAN, printed p.50: PROBN=FREQ(STEP(J)/SDEV); not in the deck
    },
    # Every label referenced is defined.  (A first reading of card 115 as
    # GO TO(20,20,20,2001) left 2001 undefined AND 204 unreferenced in
    # the same unit: that pair is the signature of a misread label.)
    UNDEF_OK=set(),
    # Labels nothing refers to: CHI's FORMAT 1 (a duplicate of MAIN's
    # 16I5, never used) and 11 (first statement of a DO range); TRAN 3,
    # MAXMIN 220, PRINT1 98.
    UNREF={('CHI', (1, 11)), ('TRAN', (3,)), ('MAXMIN', (220,)),
           ('PRINT1', (98,))},
    # Names used once per unit.  Most are blank-COMMON positions a unit
    # never touches; the rest are the unit's own name and functions
    # called once.  A misread letter in a name adds one here.
    SINGLETONS={
      'MAIN': ('CHISUM', 'CHS', 'CMPFR', 'FGRAPH', 'FNOBS', 'IDF', 'IFREQ',
               'INTERV', 'IOBFR', 'MAX', 'MIN', 'OBSERP', 'OBSERV', 'SDEV',
               'STEP', 'STIP'),
      'CHI': ('AMAX1', 'AMIN1', 'CHI', 'FLOAT'),
      'TRAN': ('FGRAPH', 'FNOBS', 'FORM', 'FREQ', 'GROUP', 'IGO', 'INTER',
               'INTERP', 'INTOVP', 'IPRINT', 'NOBS', 'NOBSA', 'NOINTP',
               'NOJOBS', 'OBSERP', 'OBSERV', 'POOLID', 'STAP', 'STIP', 'TAPE',
               'TRAN'),
      'MAXMIN': ('MAXMIN',),
      'PRINT1': ('CHISUM', 'CHS', 'CMPFR', 'FGRAPH', 'FNOBS', 'FORM', 'GROUP',
                 'IDF', 'IFREQ', 'IGO', 'INTER', 'INTERP', 'INTERV', 'INTOV',
                 'INTOVP', 'IOBFR', 'IPRINT', 'MAX', 'MIN', 'NOBSA', 'NOINTP',
                 'NOJOBS', 'OBSERP', 'POOLID', 'PRINT1', 'SDEV', 'STEP',
                 'STIP', 'TAPE'),
      'T2': ('ALOG',), 'T4': ('ALOG',), 'T6': ('SQRT',),
      'T9': ('ATAN', 'SQRT'), 'T10': ('ATAN',), 'T11': ('ATAN',),
    },
  ),
}


def die(msg):
    print('ERROR:', msg)
    sys.exit(2)


# ------------------------------------------------------------- utilities
def load_tsv(path):
    rows = []
    for ln in open(path):
        if ln.startswith('#') or not ln.strip():
            continue
        rows.append(ln.rstrip('\n').split('\t'))
    return rows


def hollerith_strip(s):
    """Replace every nH... field (n preceded by a delimiter) by a blank
    placeholder; returns (text, list of (n, chars)).  Used outside FORMAT
    (DATA lists, CALL arguments)."""
    out, hs, i = [], [], 0
    while i < len(s):
        m = re.match(r'(\d+)H', s[i:])
        if m and (i == 0 or s[i - 1] in '(,/ '):
            n = int(m.group(1))
            j = i + len(m.group(0))
            hs.append((n, s[j:j + n]))
            out.append(' ')
            i = j + n
            continue
        out.append(s[i]); i += 1
    return ''.join(out), hs


class FormatError(Exception):
    pass


def parse_format(spec, dollar=False):
    """spec is the text after FORMAT, starting at '(' (blanks kept, since
    blanks inside nH fields count, p.11).  Returns the list of field
    descriptors; raises FormatError.  Grammar from C22-6751 pp.11-12:
    Iw, Ew.d, Fw.d, Aw (repeat count before E, F, I or A), wH, wX, scale
    nP (optionally signed), groups r(...), separators ',' and '/'."""
    i = 0; n = len(spec); depth = 0; fields = []

    def skip():
        nonlocal i
        while i < n and spec[i] == ' ':
            i += 1
    skip()
    if i >= n or spec[i] != '(':
        raise FormatError('no opening parenthesis')
    i += 1; depth = 1
    expect_sep = False
    while True:
        skip()
        if i >= n:
            raise FormatError('unbalanced: %d open at end' % depth)
        c = spec[i]
        if c == ')':
            depth -= 1; i += 1
            if depth == 0:
                skip()
                if i != n:
                    raise FormatError('text after closing parenthesis: %r' % spec[i:])
                return fields
            expect_sep = True
            continue
        if c in ',/':
            i += 1; expect_sep = False; continue
        if c == '$' and dollar:
            # $text$ literal: not in C22-6751 pp.11-12; accepted only for a
            # deck whose pins say so (a LASL form, see its pins.json "why")
            j = spec.find('$', i + 1)
            if j < 0:
                raise FormatError('unclosed $ literal')
            fields.append(('$', spec[i + 1:j])); i = j + 1; expect_sep = False
            continue
        m = re.match(r'([+-]?\d*)', spec[i:])
        num = m.group(1); i += len(num); skip()
        if i >= n:
            raise FormatError('ends after %r' % num)
        c = spec[i]
        if c == 'H':
            if not num or not num.isdigit() or int(num) == 0:
                raise FormatError('H without a count')
            w = int(num); i += 1
            if i + w > n:
                raise FormatError('%dH runs past the end' % w)
            fields.append(('H', spec[i:i + w])); i += w
            expect_sep = False   # p.11: X need not be separated; deck usage shows H too
            continue
        if expect_sep:
            raise FormatError('missing separator before %r at %d' % (spec[i:i + 6], i))
        if c == '(':
            depth += 1; i += 1; continue
        if c == 'X':
            if not num.isdigit():
                raise FormatError('X without a count')
            fields.append(('X', int(num))); i += 1; expect_sep = False; continue
        if c == 'P':
            i += 1; fields.append(('P', int(num or '0')))
            skip()
            continue
        if c in 'EFIA':
            i += 1
            m2 = re.match(r' *(\d+)(?: *\. *(\d+))?', spec[i:])
            if not m2:
                raise FormatError('%s without a width' % c)
            if c in 'EF' and m2.group(2) is None:
                raise FormatError('%s%s without .d' % (c, m2.group(1)))
            if c in 'IA' and m2.group(2) is not None:
                raise FormatError('%s%s.%s has a .d' % (c, m2.group(1), m2.group(2)))
            fields.append((c, int(num or '1'), m2.group(0).replace(' ', '')))
            i += len(m2.group(0)); expect_sep = True
            continue
        raise FormatError('unexpected %r at %d' % (spec[i:i + 8], i))


def balanced(s):
    d = 0
    for c in s:
        if c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d < 0:
                return False
    return d == 0


def top_level(s, ch):
    """Indices of ch at parenthesis depth 0."""
    d = 0; out = []
    for i, c in enumerate(s):
        if c == '(':
            d += 1
        elif c == ')':
            d -= 1
        elif c == ch and d == 0:
            out.append(i)
    return out


def close_paren(s, i):
    """s[i] == '('; index of its match."""
    d = 0
    for j in range(i, len(s)):
        if s[j] == '(':
            d += 1
        elif s[j] == ')':
            d -= 1
            if d == 0:
                return j
    return -1


# ------------------------------------------------------------ the checker
class Deck:
    def __init__(self, name, cfg):
        self.name = name; self.cfg = cfg
        self.fails = []; self.passes = 0
        self.cen = dict(kinds={}, format={}, functions={}, calls={}, io={})
        p = lambda ext: deck_file(name, ext)
        self.cards = [ln.rstrip('\n') for ln in open(p('.cards'))]
        self.map = [r for r in load_tsv(p('.map.tsv')) if r[0] == name]
        self.notes = load_tsv(p('.notes.tsv'))
        self.strap_u = self.strap_units()
        self.ink = {}
        for r in load_tsv(p('.ink.tsv')):
            self.ink.setdefault(int(r[0]), []).append(r[6])

    def check(self, cond, what):
        if cond:
            self.passes += 1
        else:
            self.fails.append(what)
            print('FAIL', self.name, what)

    def card(self, k):
        if k > len(self.cards):
            return ' ' * 80
        return self.cards[k - 1].ljust(80)

    # STRAP units -----------------------------------------------------------
    def strap_units(self):
        """Cards of the STRAP subprograms (after T SUBTYPE,STRAP, up to the
        next T card), kept in deck order among the FORTRAN ones.  Returns
        [(first card, [(card, name, statement)])]; fills self.strap."""
        self.strap = set(); units = []; on = False
        for k in range(1, len(self.cards) + 1):
            c = self.card(k)
            if c[0] == 'T':
                on = c[9:72].strip().split(',')[1:2] == ['STRAP']
                if on:
                    units.append((k, []))
                continue
            if on:
                self.strap.add(k)
                text = c[:72].split("'")[0].ljust(72)
                if text.strip():
                    units[-1][1].append((k, text[1:9].strip(), text[9:].strip()))
        return units

    def strap_card(self, k, c):
        """C28-6129 Fig. 1 (PDF p.5): class column 1, name columns 2-9,
        statement from column 10, comment after ' (8-4 punch)."""
        self.check(c[0] == ' ', 'COLS card %d: STRAP card with column 1 %r' % (k, c[0]))
        self.check(c[72:].strip() == '', 'COLS card %d: columns 73-80 %r' % (k, c[72:]))
        if c[1] == "'":
            return
        self.check(re.fullmatch(r'([A-Z][A-Z0-9]*)? *', c[1:9]) is not None,
                   'COLS card %d: STRAP name field %r' % (k, c[1:9]))
        self.check(c[9] != ' ', 'COLS card %d: STRAP statement not at column 10' % k)

    def strap_checks(self, units, fcommon):
        """STRAP: every symbol a statement names is defined once in its unit;
        each COMBLOCK name is a labelled COMMON of the FORTRAN units, and
        the words reserved for it (DR, DRZ: count) are the FORTRAN block's."""
        for k0, st in units:
            defs = {}
            for k, nm, t in st:
                if nm:
                    self.check(nm not in defs, 'STRAP card %d: %s defined twice' % (k, nm))
                    defs[nm] = k
            blocks = [nm for k, nm, t in st if t.startswith('COMBLOCK')]
            used = set()
            for k, nm, t in st:
                m = re.match(r'(?:\(F\d+\))?[A-Z0-9+*/-]*(?:\([A-Z0-9,]+\))?,?(.*)$', t)
                self.check(m is not None, 'STRAP card %d: statement %r' % (k, t))
                for x in re.findall(r'(?<![$A-Z0-9.])[A-Z][A-Z0-9]*', m.group(1)) if m else ():
                    if re.fullmatch(r'X\d+', x):
                        continue    # 240.0X38, a floating point exponent
                    used.add(x)
                    self.check(x in defs, 'STRAP card %d: %s is not defined in the unit' % (k, x))
            unused = tuple(sorted(set(defs) - used - {nm for k, nm, t in st if t.startswith('ENTER')} - set(blocks)))
            pin = tuple(sorted(self.cfg.get('strap_unused', {}).get(
                next((nm for k, nm, t in st if t.startswith('ENTER')), ''), ())))
            self.check(unused == pin, 'STRAP unit at card %d: names never used %s, pinned %s' % (k0, unused, pin))
            size = {}; cur = None
            for k, nm, t in st:
                if t.startswith('SLCRCOM'):
                    cur = t.partition(',')[2]
                    self.check(cur in blocks + [''], 'STRAP card %d: SLCRCOM %s has no COMBLOCK' % (k, cur))
                m = re.match(r'DRZ?\([UN]\),(\d+)$', t)
                if m and cur:
                    size[cur] = size.get(cur, 0) + int(m.group(1))
            for b in blocks:
                self.check(fcommon.get(b) == {size.get(b)}, 'STRAP COMMON /%s/ holds %s words, the FORTRAN '
                           'units give it %s' % (b, size.get(b), fcommon.get(b)))

    # INK / COUNT / NOTES ------------------------------------------------
    def ink_checks(self):
        last = max(int(r[4]) for r in self.map)
        self.check(len(self.cards) == last,
                   'COUNT the card file holds %d cards, the page map %d'
                   % (len(self.cards), last))
        allowed = {}
        for r in self.notes:
            k, col, kind, reading = int(r[0]), r[1], r[2], r[3]
            c0 = int(col.split('-')[0])
            got = self.card(k)[c0 - 1:c0 - 1 + len(reading)]
            want = reading.replace('_', ' ')
            if kind == 'stray':
                want = ' ' * len(reading)
            self.check(got == want, 'NOTES card %d col %s: note reads %r, card has %r'
                       % (k, col, want, got))
            if kind in ('faint', 'stray', 'drift'):
                a, b = (col.split('-') + [col])[:2] if '-' in col else (col, col)
                for c in range(int(a), int(b) + 1):
                    allowed[(k, c)] = [kind, False]
        covered = set()
        for r in self.map:
            page, first, last = int(r[1]), int(r[3]), int(r[4])
            skip = set() if r[5] == '-' else {int(x) for x in r[5].split(',')}
            masks = self.ink.get(page, [])
            cardmasks = [m for i, m in enumerate(masks, 1) if i not in skip]
            self.check(len(cardmasks) == last - first + 1,
                       'COUNT pdf p.%d (printed p.%s): %d ink lines - %d non-card = %d, '
                       'map says cards %d-%d (%d)' % (page, r[2], len(masks), len(skip),
                       len(cardmasks), first, last, last - first + 1))
            for k, m in zip(range(first, last + 1), cardmasks):
                covered.add(k)
                c = self.card(k)
                for col in range(1, 81):
                    has = c[col - 1] != ' '
                    ink = m[col - 1] == '#'
                    if has == ink:
                        continue
                    a = allowed.get((k, col))
                    if a and ((has and a[0] in ('faint', 'drift')) or
                              (ink and a[0] in ('stray', 'drift'))):
                        a[1] = True
                        continue
                    self.check(False, 'INK card %d col %d: transcription %r, ink %s'
                               % (k, col, c[col - 1], 'present' if ink else 'blank'))
                self.passes += 1
        self.check(covered == set(range(1, len(self.cards) + 1)),
                   'COUNT map covers %d of %d cards' % (len(covered), len(self.cards)))
        for (k, c), (kind, used) in sorted(allowed.items()):
            self.check(used, 'NOTES card %d col %d listed %s but ink and card agree'
                       % (k, c, kind))

    # COLS ----------------------------------------------------------------
    def column_checks(self):
        seq_prev = None
        conts = 0
        for k in range(1, len(self.cards) + 1):
            c = self.card(k)
            if k in self.strap:
                self.strap_card(k, c); conts = 0
                continue
            if self.cfg['sequence'] == 'remarks':
                pass   # columns 73-80 carry free remarks; the INK check still places them
            elif self.cfg['sequence']:
                # Sequence field: an alphabetic deck id then a number;
                # compare (id, number) so 100 sorts after 99.
                s = c[72:80].strip()
                if s:
                    m = re.fullmatch(r'([A-Z ]*?)\s*(\d+)', s)
                    self.check(m is not None, 'COLS card %d sequence field %r' % (k, s))
                    key = (m.group(1), int(m.group(2))) if m else (s, 0)
                    if seq_prev is not None and key[0] == seq_prev[0]:
                        self.check(key[1] > seq_prev[1], 'COLS card %d sequence %r not after %r'
                                   % (k, s, seq_prev))
                    seq_prev = key
            else:
                self.check(c[72:80].strip() == '', 'COLS card %d: columns 73-80 %r'
                           % (k, c[72:80]))
            if c[0] == 'C':
                continue
            if c[0] == 'T':
                self.check(c[1:9].strip() == '' and c[9:16] == 'SUBTYPE',
                           'COLS card %d: T card is not SUBTYPE at column 10 (p.28 Fig. 14)' % k)
                continue
            if c[0] == 'B' and c[1:9].strip() == '' and c[9:14] == 'TYPE,':
                # TYPE card, class B, p.28 Fig. 13: TYPE, processing option, FORTRAN
                f = c[9:72].split()[0].split(',')
                self.check(len(f) >= 3 and f[1] in ('COMPILE', 'COMPILGO', 'GO') and
                           f[2] == 'FORTRAN' and all(x in self.cfg.get('type_extra', ())
                                                     for x in f[3:]),
                           'COLS card %d: TYPE card %r (p.28 Fig. 13)' % (k, c[9:72].strip()))
                continue
            if c[0] == 'B':
                # p.25 rules 1-2: the decimal unit, then B (binary: disk or
                # binary tape) or D (decimal: printer, decimal tape, system
                # pseudo-IOD).  p.25 also lets a DISK omit the B, a PRINTER
                # or pseudo-IOD omit the D, and a TAPE carry "a pure
                # integer" (assumed binary; p.26 Fig. 5 shows u alone).
                nm = re.fullmatch(r' *(\d+)([BD]?) *', c[1:9])
                body = c[9:72].strip().split(',')
                dev = (body + ['', ''])[1].strip()
                self.check(c[1:9].strip() == '' or (nm is not None and (
                           nm.group(2) or dev in ('DISK', 'TAPE') or dev.startswith('$'))),
                           'COLS card %d: IOD name field %r (p.25 rules 1-2)' % (k, c[1:9]))
                # A bare unit is legal, but in this print B looks like 8
                # (CHITRAN's 12B / 10B), so "128" is the signature of a
                # misread suffix: each bare unit is pinned with its reason.
                if nm is not None and not nm.group(2):
                    self.check(int(nm.group(1)) in self.cfg.get('iod_bare', ()),
                               'COLS card %d: IOD name field %r has no B/D suffix and is '
                               'not pinned (iod_bare)' % (k, c[1:9]))
                if body[0] == 'IOD' and dev == 'DISK':
                    # p.26 Fig. 6: IOD, DISK, exit, channel, number (arcs
                    # reserved); Fig. 7 omits them for a job's only disk
                    # file; Fig. 8: with more than one, each gives n.
                    ndisk = sum(1 for x in self.cards if x.ljust(80)[0] == 'B' and
                                x.ljust(80)[9:72].replace(' ', '').startswith('IOD,DISK'))
                    self.check(len(body) <= 5 and
                               (len(body) == 5 and re.fullmatch(r'\d+', body[4]) or
                                len(body) == 2 and ndisk == 1),
                               'COLS card %d: DISK IOD %r: p.26 Figs. 6-8 want the arc '
                               'count as the fourth field when there are %d disk files'
                               % (k, c[9:72].strip(), ndisk))
                self.check(c[9:13] in ('IOD,', 'REEL'),
                           'COLS card %d: IOD card body not at column 10' % k)
                self.check(c[62:72].strip() == '',
                           'COLS card %d: IOD card text past column 62 (p.25 Fig. 4)' % k)
                continue
            if c[:9].strip() == '' and c[9:12] == 'END' and c[12:].strip() == '':
                continue   # the FIOD deck's END, column 10 (p.28)
            self.check(c[0] == ' ' or c[0].isdigit(),
                       'COLS card %d: column 1 %r is not C, T, B, blank or a digit' % (k, c[0]))
            lab = c[0:5]
            self.check(re.fullmatch(r' *\d* *', lab) is not None,
                       'COLS card %d: label field %r' % (k, lab))
            if c[5] not in ' 0':
                conts += 1
                self.check(lab.strip() == '', 'COLS card %d: continuation with a label' % k)
                self.check(conts <= 9, 'COLS card %d: more than nine continuations (p.5)' % k)
            else:
                conts = 0
                self.check(c[6:72].strip() != '', 'COLS card %d: empty statement' % k)

    # statements ------------------------------------------------------------
    def statements(self):
        """Program units: list of (unit_name, [(first_card, label, text)])."""
        units = []; cur = None; stmts = None
        for k in range(1, len(self.cards) + 1):
            c = self.card(k)
            if k in self.strap:
                stmts = None
                continue
            if stmts is None and k in self.cfg.get('extra_end', ()):
                self.check(c[6:72].strip() == 'END', 'LANG card %d: pinned as a second END' % k)
                continue
            if c[0] in 'CTB' or (c[:9].strip() == '' and c[9:12] == 'END'
                                 and c[12:].strip() == ''):
                if c[0] == 'T':
                    self.subtype(k, c)
                continue
            if c[5] not in ' 0':
                stmts[-1][2] += c[6:72]
                continue
            if stmts is None:
                stmts = []; units.append([None, stmts])
            lab = c[0:5].strip()
            stmts.append([k, int(lab) if lab else None, c[6:72]])
            sq = c[6:72].replace(' ', '')
            if sq == 'END':
                stmts = None
        for u in units:
            sq = u[1][0][2].replace(' ', '')
            m = re.match(r'(?:REAL|INTEGER|LOGICAL)?(SUBROUTINE|FUNCTION)([A-Z][A-Z0-9]*)', sq)
            u[0] = m.group(2) if m else 'MAIN'
        return units

    def subtype(self, k, c):
        f = c[9:72].split()[0].split(',')
        self.check(f[0] == 'SUBTYPE', 'LANG card %d: %r' % (k, f[0]))
        f = (f[1:] + ['', ''])[:3] if len(f) > 1 else ['', '', '']
        self.check(f[0] in DECK_DESC, 'LANG card %d: deck description %r not on p.28' % (k, f[0]))
        self.check(f[1] in LIST_OPT | self.cfg['list_opt_extra'],
                   'LANG card %d: list option %r not on p.28' % (k, f[1]))
        self.check(f[2] in PUNCH_OPT | self.cfg.get('punch_opt_extra', set()), 'LANG card %d: punch option %r not on p.28' % (k, f[2]))

    def classify(self, sq):
        """sq: statement with blanks removed.  Returns (kind, labels
        referenced as [(label, 'branch'|'format'|'do')], rest) where rest is
        the expression text for name scanning."""
        m = re.match(r'GOTO(\d+)$', sq)
        if m:
            return 'GO TO', [(int(m.group(1)), 'branch')], ''
        m = re.match(r'GOTO\(([\d,]+)\),?([A-Z][A-Z0-9]*)$', sq)
        if m:
            return 'GO TO computed', [(int(x), 'branch') for x in m.group(1).split(',')], m.group(2)
        m = re.match(r'GOTO([A-Z][A-Z0-9]*)(,\(([\d,]+)\))?$', sq)
        if m:
            labs = m.group(3).split(',') if m.group(3) else []
            return 'GO TO assigned', [(int(x), 'branch') for x in labs], m.group(1)
        m = re.match(r'ASSIGN(\d+)TO([A-Z][A-Z0-9]*)$', sq)
        if m:
            return 'ASSIGN', [(int(m.group(1)), 'branch')], m.group(2)
        if sq.startswith('IF('):
            j = close_paren(sq, 2)
            cond, tail = sq[3:j], sq[j + 1:]
            m = re.fullmatch(r'(\d+),(\d+),(\d+)', tail)
            if m:
                return 'IF arithmetic', [(int(x), 'branch') for x in m.groups()], cond
            kind, labs, rest = self.classify(tail)
            if kind in ('DO', 'IF logical', 'IF arithmetic', None):
                return None, [], sq
            return 'IF logical', labs, cond + ',' + rest
        m = re.match(r'DO(\d+)([A-Z][A-Z0-9]*)=([A-Z0-9]+),([A-Z0-9]+)(,[A-Z0-9]+)?$', sq)
        if m:
            return 'DO', [(int(m.group(1)), 'do')], ','.join(x for x in m.groups()[1:] if x)
        for kw in ('CONTINUE', 'PAUSE', 'STOP', 'END', 'RETURN'):
            if sq == kw:
                return kw, [], ''
        m = re.match(r'(PRINT|PUNCH|READ)(\d+)(,(.*))?$', sq)
        if m:
            kind = 'READ system' if m.group(1) == 'READ' else m.group(1)
            return kind, [(int(m.group(2)), 'format')], m.group(4) or ''
        m = re.match(r'(PRINT|PUNCH|READ)([A-Z][A-Z0-9]*)(,(.*))?$', sq)
        if m and m.group(1) != 'READ' or (m and m.group(3)):
            kind = 'READ system' if m.group(1) == 'READ' else m.group(1)
            return kind, [], m.group(2) + ',' + (m.group(4) or '')
        m = re.match(r'(READ|WRITE)\(', sq)
        if m:
            j = close_paren(sq, len(m.group(1)))
            inner, lst = sq[len(m.group(1)) + 1:j], sq[j + 1:]
            parts = inner.split(',')
            if len(parts) == 1:
                return m.group(1) + ' binary', [], inner + ',' + lst
            labs = [(int(parts[1]), 'format')] if parts[1].isdigit() else []
            return m.group(1) + ' decimal', labs, inner + ',' + lst
        m = re.match(r'(REWIND|BACKSPACE|ENDFILE)([A-Z0-9]+)$', sq)
        if m:
            return {'ENDFILE': 'END FILE'}.get(m.group(1), m.group(1)), [], m.group(2)
        if sq.startswith('DOUBLEPRECISION') and '=' not in sq:
            return 'DOUBLE PRECISION', [], sq[15:]    # not in C22-6751; see statements_extra
        for kw in ('COMMON', 'DIMENSION', 'EQUIVALENCE', 'EXTERNAL', 'FREQUENCY',
                   'INTEGER', 'REAL', 'LOGICAL', 'DATA'):
            if sq.startswith(kw) and not re.match(kw + r'[A-Z0-9]*(\(.*\))?=', sq):
                if kw in ('INTEGER', 'REAL', 'LOGICAL') and 'FUNCTION' in sq[:len(kw) + 8]:
                    break
                return kw, [], sq[len(kw):]
        m = re.match(r'(?:REAL|INTEGER|LOGICAL)?(SUBROUTINE|FUNCTION)([A-Z][A-Z0-9]*)(\((.*)\))?$', sq)
        if m:
            return m.group(1), [], m.group(2) + ',' + (m.group(4) or '')
        m = re.match(r'CALL([A-Z][A-Z0-9]*)(\((.*)\))?$', sq)
        if m:
            return 'CALL', [], m.group(1) + ',' + (m.group(3) or '')
        if sq.startswith('FORMAT('):
            return 'FORMAT', [], ''
        eq = top_level(sq, '=')
        if len(eq) == 1 and not top_level(sq[eq[0]:], ',') and \
                re.match(r'[A-Z][A-Z0-9]*(\(.*\))?$', sq[:eq[0]]):
            return 'assignment', [], sq
        return None, [], sq

    def lang_label_name_checks(self):
        units = self.statements()
        functions_in_deck = {u[0] for u in units
                             if re.match(r'(REAL|INTEGER|LOGICAL)?FUNCTION',
                                         u[1][0][2].replace(' ', ''))}
        subroutines = {u[0] for u in units
                       if u[1][0][2].replace(' ', '').startswith('SUBROUTINE')}
        subroutines |= {nm for _, st in self.strap_u for k, nm, t in st if t.startswith('ENTER,')}
        fcommon = {}    # labelled COMMON -> the set of lengths the units give it
        allnames = {}
        units_seen = set()
        for uname, stmts in units:
            self.check(uname not in units_seen, 'LABEL duplicate program unit %s' % uname)
            units_seen.add(uname)
            defs = {}; refs = []; arrays = set(); dummies = set(); stfuncs = set()
            names = {}
            for idx, (k, lab, text) in enumerate(stmts):
                if lab is not None:
                    self.check(lab not in defs, 'LABEL %s: label %d twice (cards %s, %d)'
                               % (uname, lab, defs.get(lab, (None,))[0], k))
                    defs.setdefault(lab, (k, idx, None))
                sq = text.replace(' ', '')
                if sq.startswith('FORMAT('):
                    try:
                        spec = text[text.index('('):].rstrip()
                        for f in parse_format(spec, self.cfg.get('format_dollar', False)):
                            self.cen['format'][f[0]] = self.cen['format'].get(f[0], 0) + 1
                        sp = re.sub(r'\$[^$]*\$', ' ', hollerith_strip(spec)[0]).replace(' ', '')
                        if '/' in sp:
                            self.cen['format']['/'] = self.cen['format'].get('/', 0) + 1
                        if '(' in sp[1:]:
                            self.cen['format']['group'] = self.cen['format'].get('group', 0) + 1
                        self.cen['kinds']['FORMAT'] = self.cen['kinds'].get('FORMAT', 0) + 1
                        self.passes += 1
                    except FormatError as e:
                        self.check(False, 'LANG card %d: FORMAT %s' % (k, e))
                    if lab is not None:
                        defs[lab] = (k, idx, 'FORMAT')
                    else:
                        self.check(False, 'LABEL card %d: FORMAT without a label' % k)
                    continue
                stripped, hs = hollerith_strip(text)
                self.check(balanced(stripped), 'LANG card %d: parentheses do not balance' % k)
                sq = stripped.replace(' ', '')
                kind, labs, rest = self.classify(sq)
                self.check(kind in STATEMENTS or kind in self.cfg.get('statements_extra', ()), 'LANG card %d: statement not in C22-6751: %r'
                           % (k, sq[:40]))
                if kind is None:
                    continue
                if kind in ('SUBROUTINE', 'FUNCTION'):
                    dummies |= set(rest.split(',')[1:]) - {''}
                if kind in ('DIMENSION', 'COMMON'):
                    for m in re.finditer(r'([A-Z][A-Z0-9]*)\(', rest):
                        arrays.add(m.group(1))
                if kind == 'COMMON':
                    m = re.match(r'/([A-Z0-9]+)/(.*)$', rest)
                    if m:
                        n = 0
                        for x in re.findall(r'[A-Z][A-Z0-9]*(\([\d,]+\))?', m.group(2)):
                            q = 1
                            for y in x.strip('()').split(',') if x else ():
                                q *= int(y)
                            n += q
                        fcommon.setdefault(m.group(1), set()).add(n)
                if kind == 'assignment':
                    m = re.match(r'([A-Z][A-Z0-9]*)\(', sq)
                    if m and m.group(1) not in arrays:
                        kind = 'stmt-function'; stfuncs.add(m.group(1))
                self.cen['kinds'][kind] = self.cen['kinds'].get(kind, 0) + 1
                if kind == 'IF logical':
                    inner = self.classify(sq[close_paren(sq, 2) + 1:])[0]
                    self.cen['kinds']['  (inside logical IF) ' + inner] = \
                        self.cen['kinds'].get('  (inside logical IF) ' + inner, 0) + 1
                if kind.startswith(('READ', 'WRITE', 'PRINT', 'PUNCH', 'REWIND',
                                    'BACKSPACE', 'END FILE')):
                    unit = rest.split(',')[0] if not kind in ('READ system', 'PRINT',
                                                                'PUNCH') else 'system'
                    key = '%s unit %s' % (kind, unit)
                    fm = rest.split(',')[1] if 'decimal' in kind else \
                        (rest.split(',')[0] if kind in ('READ system', 'PRINT', 'PUNCH')
                         and not labs else '')
                    if fm and not fm.isdigit():
                        key += ' (FORMAT in array %s, p.12)' % fm
                    self.cen['io'][key] = self.cen['io'].get(key, 0) + 1
                for lb, how in labs:
                    refs.append((k, idx, lb, how))
                # names
                body = re.sub(r'\.(GT|GE|LT|LE|EQ|NE|AND|OR|NOT|TRUE|FALSE)\.', ',', rest)
                exp = '[ED]' if 'DOUBLE PRECISION' in self.cfg.get('statements_extra', ()) else 'E'
                body = re.sub(r'(\d+\.?\d*|\.\d+)%s[+-]?\d+' % exp, '0', body)
                body = re.sub(r'\d+\.\d*|\.\d+', '0', body)
                for m in re.finditer(r'[A-Z][A-Z0-9]*', body):
                    nm = m.group(0)
                    self.check(len(nm) <= 6, 'LANG card %d: name %s longer than six (p.5)'
                               % (k, nm))
                    names[nm] = names.get(nm, 0) + 1
                    after = body[m.end():m.end() + 1]
                    if after == '(' and kind not in ('DIMENSION', 'COMMON', 'DATA',
                                                     'EQUIVALENCE', 'SUBROUTINE',
                                                     'FUNCTION', 'stmt-function') \
                            and not (kind == 'CALL' and m.start() == 0):
                        if nm not in arrays and nm not in dummies:
                            self.cen['functions'][nm] = self.cen['functions'].get(nm, 0) + 1
                        ok = (nm in arrays or nm in stfuncs or nm in dummies or
                              nm in BUILTIN_P15 or nm in CLOSED_P17 or
                              nm in functions_in_deck or nm in self.cfg['functions_extra'])
                        self.check(ok, 'LANG card %d: %s( is no array, built-in (p.15), '
                                   'closed function (p.17) or FUNCTION in the deck' % (k, nm))
                if kind == 'CALL':
                    callee = rest.split(',')[0]
                    self.cen['calls'][callee] = self.cen['calls'].get(callee, 0) + 1
                    self.check(callee in subroutines or callee in self.cfg.get('subroutines_extra', ()),
                               'LANG card %d: CALL %s, no such SUBROUTINE in the deck' % (k, callee))
                self.iod_use(k, kind, rest)
            # labels
            for k, idx, lb, how in refs:
                d = defs.get(lb)
                if d is None:
                    self.check((uname, lb) in self.cfg['UNDEF_OK'],
                               'LABEL %s card %d: label %d is not defined' % (uname, k, lb))
                    continue
                if how == 'format':
                    self.check(d[2] == 'FORMAT', 'LABEL %s card %d: %d is not a FORMAT'
                               % (uname, k, lb))
                else:
                    self.check(d[2] != 'FORMAT', 'LABEL %s card %d: branch to FORMAT %d'
                               % (uname, k, lb))
                if how == 'do':
                    self.check(d[1] > idx, 'LABEL %s card %d: DO %d ends before it starts'
                               % (uname, k, lb))
            unref = tuple(sorted(set(defs) - {r[2] for r in refs}))
            pin = dict(self.cfg['UNREF']).get(uname, ())
            self.check(unref == pin, 'LABEL %s: unreferenced labels %s, pinned %s'
                       % (uname, unref, pin))
            singles = tuple(sorted(n for n, c in names.items() if c == 1 and n not in KEYWORDS))
            allnames[uname] = singles
            pin = self.cfg['SINGLETONS'].get(uname, ())
            self.check(singles == pin, 'NAMES %s: used once: %s; pinned %s'
                       % (uname, singles, pin))
        self.singles = allnames
        self.fcommon = fcommon
        if self.strap_u:
            self.strap_checks(self.strap_u, fcommon)

    # IOD -----------------------------------------------------------------
    def iod_units(self):
        u = {}
        for c in self.cards:
            c = c.ljust(80)
            m = re.fullmatch(r' *(\d+)([BD]?) *', c[1:9])
            if c[0] == 'B' and m and c[9:13] == 'IOD,':
                dev = c[9:72].split(',')[1].strip()
                # no suffix: p.25 makes a DISK or a TAPE binary, a $ device decimal
                bd = m.group(2) or ('D' if dev.startswith('$') else 'B')
                u[int(m.group(1))] = (bd, dev)
        return u

    def iod_use(self, k, kind, rest):
        if not hasattr(self, '_iod'):
            self._iod = self.iod_units()
            for n, (bd, dev) in self._iod.items():
                want = 'B' if dev == 'DISK' else 'D' if dev.startswith('$') else bd
                self.check(bd == want, 'IOD unit %d%s on %s (p.25 rules 1-2)' % (n, bd, dev))
        if kind not in ('READ binary', 'WRITE binary', 'READ decimal', 'WRITE decimal',
                        'REWIND', 'BACKSPACE', 'END FILE'):
            return
        unit = rest.split(',')[0]
        if not unit.isdigit():
            return
        if self.cfg.get('no_fiod'):
            return   # the listing prints no IOD cards (pins.json "why")
        iod = self._iod.get(int(unit))
        self.check(iod is not None, 'IOD card %d: unit %s has no IOD card (p.25)' % (k, unit))
        if iod and 'binary' in kind:
            self.check(iod[0] == 'B', 'IOD card %d: binary %s on unit %s%s' % (k, kind, unit, iod[0]))
        if iod and 'decimal' in kind:
            self.check(iod[0] == 'D', 'IOD card %d: decimal %s on unit %s%s' % (k, kind, unit, iod[0]))


def chitran_data(d):
    """DATA: CHITRAN's input cards (PDF p.28, printed p.24) and tape 4156
    (PDF p.29, printed p.25), read the way the program reads them (main
    program cards 22-45; CHI cards 116-120), against the statistics the
    run printed for the untransformed samples (test 1, printed p.29; test
    3, printed p.32).  Two printed eight-digit means and SDs pin every
    value's sum and sum of squares."""
    import math
    cards = [l.rstrip('\n').ljust(80) for l in open(deck_file(d.name, '.data'))]
    tape = [l.rstrip('\n').ljust(80) for l in open(os.path.join(DECKDIR, d.name + '.tape4156'))]
    i5 = lambda c, n: [int(c[5 * j:5 * j + 5]) for j in range(n)]
    d.check(cards[0].strip() == '(8F10.0)', 'DATA card 1: variable FORMAT %r' % cards[0].strip())
    nosam, tp, group, notran = i5(cards[1], 4)
    it = i5(cards[1][20:], notran)
    d.check((nosam, tp, group, notran, it) == (2, 5, 1, 2, [1, 2]),
            'DATA card 2: %r' % ((nosam, tp, group, notran, it),))
    # FORMAT(5X,15I5): INTOVP, NOINTP, INTERP(1..NOINTP)
    intovp, nointp = i5(cards[3][5:], 2)
    d.check((intovp, nointp, i5(cards[3][15:], nointp)) == (5, 1, [40]), 'DATA card 4')
    pos = 0
    printed = {1: (12.945333, 4.2691745, 24.7, 5.7), 2: (9.7336000, 3.0426523, 18.5, 5.1)}
    for k in range(1, nosam + 1):
        nobs, intov, noint = i5(cards[3 + k], 3)
        d.check(tape[pos].startswith('SAMPLE NO. %d' % k), 'DATA tape record %d: %r'
                % (pos + 1, tape[pos].strip()))
        pos += 1
        vals = []
        while len(vals) < nobs:
            rec = tape[pos]; pos += 1
            nf = min(8, nobs - len(vals))
            d.check(rec[10 * nf:].strip() == '',
                    'DATA tape record %d: text past field %d' % (pos, nf))
            for j in range(nf):
                f = rec[10 * j:10 * j + 10]
                d.check(re.fullmatch(r' *\d+\.\d', f) is not None,
                        'DATA tape record %d field %d %r: not right-justified F10.0 with a point'
                        % (pos, j + 1, f))
                vals.append(float(f) if f.strip() else 0.0)
        n = len(vals); m = sum(vals) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1))
        pm, psd, pmax, pmin = printed[k]
        d.check(abs(m - pm) < 1e-6 * pm and abs(sd - psd) < 2e-7 * psd and
                max(vals) == pmax and min(vals) == pmin,
                'DATA sample %d: mean %.8f sd %.8f max %s min %s; printed %s'
                % (k, m, sd, max(vals), min(vals), printed[k]))
    d.check(pos == len(tape), 'DATA tape has %d records, the program reads %d' % (len(tape), pos))


def load_json_decks():
    """Decks other than those configured above carry their pins in
    decks/fortran/<deck>.pins.json:
      {"sequence": bool, "list_opt_extra": [...], "functions_extra": [...],
       "subroutines_extra": [...], "undef_ok": [[unit, label], ...],
       "unref": {unit: [labels]}, "singletons": {unit: [names]},
       "why": {key: reason}}
    Every exception must carry its reason (cited by printed page) in "why"."""
    import glob, json
    out = {}
    for f in sorted(sum((glob.glob(os.path.join(d, '*.pins.json')) for d in (DECKDIR, DTICDIR)), []),
                    key=os.path.basename):
        name = os.path.basename(f)[:-len('.pins.json')]
        if name in DECKS:
            continue
        j = json.load(open(f))
        out[name] = dict(
            sequence=j['sequence'],
            format_dollar=j.get('format_dollar', False),
            punch_opt_extra=set(j.get('punch_opt_extra', [])),
            type_extra=set(j.get('type_extra', [])),
            no_fiod=j.get('no_fiod', False),
            statements_extra=set(j.get('statements_extra', [])),
            extra_end=set(j.get('extra_end', [])),
            strap_unused=j.get('strap_unused', {}),
            iod_bare=set(j.get('iod_bare', [])),
            data=DATA_CHECKS.get(name),
            list_opt_extra=set(j.get('list_opt_extra', [])),
            functions_extra=set(j.get('functions_extra', [])),
            subroutines_extra=set(j.get('subroutines_extra', [])),
            UNDEF_OK={tuple(x) for x in j.get('undef_ok', [])},
            UNREF={(u, tuple(sorted(v))) for u, v in j.get('unref', {}).items()},
            SINGLETONS={u: tuple(sorted(v)) for u, v in j.get('singletons', {}).items()},
        )
        for key in ('list_opt_extra', 'punch_opt_extra', 'type_extra', 'functions_extra',
                    'subroutines_extra', 'undef_ok', 'iod_bare', 'statements_extra', 'extra_end'):
            for x in j.get(key, []):
                if str(x) not in j.get('why', {}) and str(x[1] if isinstance(x, list) else x) not in j.get('why', {}):
                    print('FAIL', name, 'pins.json: %s %r has no reason in "why"' % (key, x))
                    out[name]['_bad'] = True
    return out


def chitran_output(d):
    """OUTPUT: the run's printed output (ad0646577_chitran.output, PDF
    pp.32-43 = printed pp.28-39), checked for internal consistency and
    against the source's FORMATs: each test table row has FORMAT 2029's
    exact column layout; the bar has round(FREQ/SCALE+.5) X's (CHI cards
    218-225); frequencies sum to the test's NOBS; each group's OBS FR is
    the sum of its interval frequencies; the CHI SQU CONTR column sums to
    CHISQUARE within print rounding; DEGREES OF FREEDOM = groups - IDFF
    (3 per sample, NOJOBS+2 = 4 pooled; CHI cards 113, 251, TRAN card 324).
    Cells holding '?' (illegible, see output_notes.tsv) are skipped."""
    lines = [l.rstrip('\n') for l in open(os.path.join(DECKDIR, d.name + '.output'))]
    row = re.compile(r' {2}(.{15}) {2}(.{7}) {4}I(X*) *$')
    rowc = re.compile(r' {2}(.{15}) {2}(.{7}) {4}I(.{65}) (.{8}) (.{10}) {2}(.{10})$')
    tests = 0
    i = 0
    while i < len(lines):
        m = re.match(r'0CHI SQUARE TEST +(\d+) WITH +(\d+)\.? (POOLED )?OBSERVATIONS', lines[i])
        if not m or not any(l.startswith('0     UPPER BOUND') for l in lines[i:i + 6]):
            i += 1; continue
        test, nobs, pooled = int(m.group(1)), int(m.group(2)), bool(m.group(3))
        j = i + 1
        while not lines[j].startswith('0     UPPER BOUND'):
            j += 1
        j += 1
        freqs = []; groups = []; csum = 0.0; ok_c = True; run = 0.0
        while j < len(lines) and not lines[j].startswith('0X REPRESENTS'):
            ln = lines[j]   # FORMAT 2029's leading 2X supplies the carriage blank
            mc = rowc.match(ln) if len(ln) > 100 else None
            mr = mc or row.match(ln)
            d.check(mr is not None, 'OUTPUT test %d line %d: not FORMAT 2029 layout: %r'
                    % (test, j + 1, lines[j][:60]))
            if mr:
                fs = mr.group(2).strip()
                f = float(fs) if '?' not in fs else None
                bar = mr.group(3).rstrip()
                if f is not None:
                    freqs.append(f); run += f
                    d.check(bar == 'X' * len(bar) and len(bar) == int(f + .5),
                            'OUTPUT test %d line %d: bar %d X for frequency %s'
                            % (test, j + 1, len(bar), fs))
                else:
                    freqs.append(None)
                if mc:
                    obs = mc.group(5).strip(); con = mc.group(4).strip()
                    if '?' not in obs and None not in freqs:
                        d.check(abs(float(obs) - run) < 1e-9,
                                'OUTPUT test %d line %d: OBS FR %s, group sum %s'
                                % (test, j + 1, obs, run))
                    groups.append(1); run = 0.0
                    if '?' in con:
                        ok_c = False
                    else:
                        csum += float(con)
            j += 1
        mx = re.match(r'0CHISQUARE = +([\d.?]+) WITH +([\d?]+) DEGREES', lines[j + 1])
        d.check(mx is not None, 'OUTPUT test %d: no CHISQUARE line' % test)
        if None not in freqs:
            d.check(sum(freqs) == nobs, 'OUTPUT test %d: frequencies sum %s, NOBS %d'
                    % (test, sum(freqs), nobs))
        if mx and ok_c and '?' not in mx.group(1):
            d.check(abs(csum - float(mx.group(1))) <= 0.0005 * len(groups) + 1e-9,
                    'OUTPUT test %d: contributions sum %.3f, CHISQUARE %s'
                    % (test, csum, mx.group(1)))
        if mx and '?' not in mx.group(2):
            d.check(len(groups) - (4 if pooled else 3) == int(mx.group(2)),
                    'OUTPUT test %d: %d groups - IDFF, printed %s degrees of freedom'
                    % (test, len(groups), mx.group(2)))
        tests += 1
        i = j + 2
    d.check(tests == 8, 'OUTPUT %d test tables, expected 8 (2 samples x 2 interval '
            'counts + pooled, for X and LN X)' % tests)


# ------------------------------------------------- FORMAT layout of a run
# A printed record is checked against the FORMAT that wrote it: its H
# literals at their columns, each numeric field right-justified in its
# span (C22-6751 pp.11-12), nothing outside the FORMAT.  Format control
# follows the usual rules: it stops at the first data descriptor with no
# list item left (or at the final ')'), and when the list is not done it
# starts a new record at the last top-level group.

def fmt_tokens(spec):
    """FORMAT text from '(' (blanks kept) -> nested list of ('H', text),
    ('X', n), ('/',), ('P', n), (code, w, d), ('G', repeat, [items])."""
    pos = [0]

    def skip():
        while pos[0] < len(spec) and spec[pos[0]] == ' ':
            pos[0] += 1

    def group():
        out = []
        while True:
            skip()
            c = spec[pos[0]]
            if c == ')':
                pos[0] += 1
                return out
            if c == ',':
                pos[0] += 1; continue
            if c == '/':
                pos[0] += 1; out.append(('/',)); continue
            m = re.match(r'([+-]?\d*) *', spec[pos[0]:])
            num = m.group(1); pos[0] += len(m.group(0))
            c = spec[pos[0]]
            if c == 'H':
                n = int(num); out.append(('H', spec[pos[0] + 1:pos[0] + 1 + n]))
                pos[0] += 1 + n; continue
            if c == '(':
                pos[0] += 1; out.append(('G', int(num or 1), group())); continue
            if c == 'X':
                pos[0] += 1; out.append(('X', int(num))); continue
            if c == 'P':
                pos[0] += 1; out.append(('P', int(num or 0))); continue
            if c in 'EFIA':
                m = re.match(r'( *\d+)(?:( *\. *)(\d+))?', spec[pos[0] + 1:])
                pos[0] += 1 + len(m.group(0))
                for _ in range(int(num or 1)):
                    out.append((c, int(m.group(1)), int(m.group(3)) if m.group(3) else None))
                continue
            raise FormatError('token %r' % spec[pos[0]:pos[0] + 8])
    skip()
    pos[0] += 1
    return group()


def fmt_records(spec, nvals):
    """The records a PRINT of nvals list items lays out: lists of
    (col0, 'lit', text) and (col0, 'num', (code, w, d), item); col0 is
    0-based, column 0 being the carriage character."""
    top = fmt_tokens(spec)
    recs = [[]]; col = [0]; used = [0]

    class Stop(Exception):
        pass

    def run(items):
        for it in items:
            if it[0] == 'H':
                recs[-1].append((col[0], 'lit', it[1])); col[0] += len(it[1])
            elif it[0] == 'X':
                col[0] += it[1]
            elif it[0] == '/':
                recs.append([]); col[0] = 0
            elif it[0] == 'G':
                for _ in range(it[1]):
                    run(it[2])
            elif it[0] != 'P':
                if used[0] >= nvals:
                    raise Stop
                recs[-1].append((col[0], 'num', it, used[0]))
                col[0] += it[1]; used[0] += 1
    rev = max([i for i, it in enumerate(top) if it[0] == 'G'] + [0])
    try:
        run(top)
        while used[0] < nvals:
            recs.append([]); col[0] = 0
            before = used[0]
            run(top[rev:])
            if used[0] == before:
                raise FormatError('reversion consumes no list item')
    except Stop:
        pass
    return recs


# E: '.12945333E+02' (no scale), '9.000000E-03' (1P scale), and zero as
# '.000000E 00' with a blank exponent sign (NECKLACE, LA-3115 p.69)
NUMPAT = {'I': r' *-?\d+', 'F': r' *-?\d*\.\d{%d}', 'E': r' *-?\d?\.\d{%d}E[+ -]\d\d'}


def match_record(line, rec):
    """(errors, {item: field text}) for one printed line against one record.
    '?' (illegible, noted) matches any digit."""
    errs = []; vals = {}; covered = set()
    L = line.ljust(200)
    for t in rec:
        c = t[0]
        if t[1] == 'lit':
            got = L[c:c + len(t[2])]
            if got != t[2]:
                errs.append('col %d %r, FORMAT literal %r' % (c + 1, got.rstrip(), t[2]))
            covered |= set(range(c, c + len(t[2])))
            continue
        code, w, dd = t[2]
        got = L[c:c + w]
        covered |= set(range(c, c + w))
        if code != 'A':
            pat = NUMPAT[code] % dd if code != 'I' else NUMPAT[code]
            if not re.fullmatch(pat, re.sub(r'\?', '0', got)):
                errs.append('col %d %r is not %s%d%s' % (c + 1, got, code, w,
                                                         '.%d' % dd if dd is not None else ''))
        vals[t[3]] = got if code == 'A' else got.strip()
    for i, ch in enumerate(L):
        if i not in covered and ch != ' ':
            errs.append('col %d %r outside the FORMAT' % (i + 1, L[i:i + 12].rstrip()))
            break
    return errs, vals


def render_template(rec, fill=None):
    """Lay out a record, each numeric field filled by fill(item, code, w, d)."""
    out = []
    for t in rec:
        if t[1] == 'lit':
            s = t[2]
        else:
            s = (fill(t[3], *t[2]) if fill else '#' * t[2][1]).rjust(t[2][1])
        out += [' '] * (t[0] - len(out))
        out[t[0]:t[0] + len(s)] = list(s)
    return ''.join(out).rstrip()


def deck_formats(d):
    """{label: FORMAT text from '('} of the main program (the first unit
    to define a label keeps it), continuation cards joined over columns
    7-72 (blanks kept: they count inside nH)."""
    fmts = {}; cur = None; seen = set()
    for c in d.cards:
        c = c.ljust(80)
        if c[0] in 'CTB':
            continue
        if c[5] not in ' 0' and cur is not None:
            fmts[cur] += c[6:72]; continue
        body = c[6:72]
        if body.replace(' ', '') == 'END':
            seen |= set(fmts)       # later units' labels do not replace the main program's
        if body.replace(' ', '').startswith('FORMAT(') and int(c[:5]) not in seen:
            cur = int(c[:5]); fmts[cur] = body[body.index('('):]
        else:
            cur = None
    return {k: v.rstrip() for k, v in fmts.items()}


def read_card(spec, card, nvals):
    """Read one card under a FORMAT (input positions = output positions):
    list of field strings, nvals items, columns from fmt_records' first
    record (a READ that needs several cards is read card by card)."""
    rec = fmt_records(spec, nvals)
    out = []
    for r in rec[:1]:
        for t in r:
            if t[1] == 'num':
                c, (code, w, dd) = t[0], t[2]
                out.append((code, dd, card.ljust(80)[c:c + w]))
    return out


def field_value(code, dd, f):
    """C22-6751 p.12 input conversion of one field: blanks are zeros; an
    F/E field without a punched point takes d implied decimals."""
    s = f.strip()
    if code == 'I':
        return int(s) if s else 0
    if code == 'A':
        return f
    if not s:
        return 0.0
    return float(s) if '.' in s else float(s) / 10 ** dd


def load_output(d, ext='.output'):
    """[(pdf_page, line_on_page, text)] of a transcribed run, and its notes."""
    recs = []; page = None; n = 0
    for l in open(os.path.join(DECKDIR, d.name + ext)):
        l = l.rstrip('\n')
        m = re.match(r'#PAGE pdf=(\d+) printed=(\d+)', l)
        if m:
            page = int(m.group(1)); n = 0; continue
        n += 1
        recs.append((page, n, l))
    notes = load_tsv(os.path.join(DECKDIR, d.name + ext + '_notes.tsv'))
    return recs, notes


def output_note_checks(d, recs, notes):
    """Each note's reading stands at its column; each '?' is covered by an
    illegible or damaged note.  Returns {(page, line): [(col, reading,
    kind)]} for the asprinted exemptions."""
    at = {(p, n): t for p, n, t in recs}
    covered = set(); asp = {}
    for r in notes:
        p, n, col, kind, reading = int(r[0]), int(r[1]), int(r[2]), r[3], r[4]
        if n == 0 or col == 0 or kind in ('speck', 'not-output') or ' .. ' in reading:
            continue    # a note on the page, a record, a column range or a mark on the sheet
        t = at.get((p, n), '')
        d.check(t[col - 1:col - 1 + len(reading)] == reading,
                'OUTNOTES p.%d line %d col %d: note reads %r, record has %r'
                % (p, n, col, reading, t[col - 1:col - 1 + len(reading)]))
        if kind in ('illegible', 'damaged'):
            covered |= {(p, n, col + i) for i in range(len(reading))}
        if kind == 'asprinted':
            asp.setdefault((p, n), []).append((col, reading))
    for p, n, t in recs:
        for i, ch in enumerate(t, 1):
            if ch == '?':
                d.check((p, n, i) in covered, 'OUTNOTES p.%d line %d col %d: ? with no '
                        'illegible/damaged note' % (p, n, i))
    return asp


def kolmogorov(d):
    """DATA and OUTPUT (AD0665291): the data sheet (PDF p.27, printed p.21)
    read as the program reads it (READ 110, 120, 130, 150, then READ
    (MEDIUM, FMT) with the FMT punched on card 2), and the printed run
    (PDF pp.28-41, printed pp.22-35): every record against the FORMAT that
    wrote it (PRINT 750-1040, 1360 on the printer; 1170-1250 on the CRT
    plot headings), the echo against the cards, ORIGINAL/TRANSFORMED DATA
    against the 20 values and ln(A + x), the E15.8 statistics recomputed,
    the KOLMOGOROV TEST table (U(J) to 11 decimals, S(J) exact, F(J) =
    FREQ(U) against the normal CDF to 2.5E-6, both absolute-difference
    columns against F and S to 13 decimals and against each other) and
    D(n) as their maximum."""
    import math
    F = deck_formats(d)
    cards = [l.rstrip('\n') for l in open(deck_file(d.name, '.data'))]
    job = cards[0].ljust(80); fmt = cards[1].ljust(80)
    vals = lambda spec, card, n: [field_value(*f) for f in read_card(spec, card, n)]
    ifile = vals(F[120], cards[2], 35)
    for code, dd, f in read_card(F[120], cards[2], 35):
        d.check(f.strip() == '' or re.fullmatch(r' *-?\d+', f),
                'DATA card 3 field %r is not a right-justified I field' % f)
    nrun, itran, medium, iabcd = ifile[0], ifile[1:14], ifile[14], ifile[15:19]
    notic, ira, nbr, nc = ifile[19], ifile[20:33], ifile[33], ifile[34]
    d.check((nrun, medium, notic, nbr, nc) == (2, 2, 15, 7, 1) and
            [i for i, t in enumerate(itran, 1) if t] == [1, 4],
            'DATA card 3: NRUN %d, ITRAN %s, MEDIUM %d, NOTIC %d, NBR %d, NC %d'
            % (nrun, itran, medium, notic, nbr, nc))
    # MEDIUM 2 is the reader: the FIOD deck's '2 IOD,$READER' (card 5)
    d.check(d.iod_units().get(medium, (None, ''))[1] == '$READER',
            'DATA MEDIUM %d is not the $READER unit of the FIOD deck' % medium)
    ialpha = vals(F[130], cards[3], 65)
    ia = lambda i, j: ialpha[(j - 1) * 5 + (i - 1)]       # IALPHA(5,13), column order
    d.check([(i, j) for j in range(1, 14) for i in range(1, 6) if ia(i, j)] == [(4, 1), (4, 4)],
            'DATA card 4: IALPHA set at %s' % [(i, j) for j in range(1, 14)
                                               for i in range(1, 6) if ia(i, j)])
    abcde = vals(F[150], cards[4], 5) if nc else [0.0] * 5
    # READ (MEDIUM, FMT) ITEST, (XX(I), I = K, KK): NBR values a card
    xx = []; pos = 5; k = 1
    while True:
        f = read_card(fmt[:fmt.rindex(')') + 1], cards[pos], 1 + nbr)
        for code, dd, s in f[1:]:
            d.check(s.strip() == '' or re.fullmatch(r' *-?\d*\.\d* *', s),
                    'DATA card %d field %r: not a value with a punched point' % (pos + 1, s))
        v = [field_value(*x) for x in f]
        itest = v[0]; xx += v[1:]; pos += 1
        if itest:
            break
        k += nbr
    n = k + itest - 1
    xx = xx[:n]
    d.check(pos == len(cards), 'DATA %d cards, the program reads %d' % (len(cards), pos))
    d.check(n == 20, 'DATA N = %d, the sheet holds 20 observations' % n)

    recs, notes = load_output(d)
    asp = output_note_checks(d, recs, notes)
    prn = [r for r in recs if not r[2].startswith('$')]
    crt = [r for r in recs if r[2].startswith('$')]
    state = {'prn': 0, 'crt': 0}

    def take(stream, label, nv, nrec=None):
        recs_ = fmt_records(F[label], nv)
        got = {}
        lst = prn if stream == 'prn' else crt
        for rec in recs_:
            if state[stream] >= len(lst):
                d.check(False, 'OUTPUT FORMAT %d: the transcription ends early' % label)
                return [None] * nv
            p, ln, t = lst[state[stream]]; state[stream] += 1
            for col, reading in asp.get((p, ln), []):
                if ',' in reading:      # a comma printed where the FORMAT has '.'
                    want = render_template(rec)
                    if want[col - 1:col - 1 + len(reading)] == reading.replace(',', '.'):
                        t = t[:col - 1] + reading.replace(',', '.') + t[col - 1 + len(reading):]
            errs, v = match_record(t, rec)
            d.check(not errs, 'OUTPUT p.%d line %d (FORMAT %d): %s' % (p, ln, label, '; '.join(errs)))
            got.update(v)
        return [got.get(i) for i in range(nv)]

    def num(s):
        return None if s is None or '?' in s else float(s)

    def close(a, b, tol, what):
        if a is None:
            return
        d.check(abs(a - b) <= tol, 'OUTPUT %s: printed %r, expected %.13g' % (what, a, b))

    # the deck's own DATA lists: ALPHA(5) and TABLE(28,5) (printed p.37)
    txt = ''.join(c.ljust(80)[6:72] for c in d.cards if c[:1] != 'C')
    datal = lambda pat: [float(x) for x in re.search(pat + r' *\(([^)]*)\)', txt)
                         .group(1).replace(' ', '').split(',')]
    alpha = datal(r'DATA *\(ALPHA\(I\), *I *= *1, *5\)')
    table = {c: datal(r'DATA *\(TABLE *\(I,%d\), *I *= *1, *28\)' % c) for c in range(1, 6)}
    phi = lambda u: 0.5 * math.erfc(-u / math.sqrt(2))
    for run, (it, irun) in enumerate([(1, 1), (4, 2)], 1):
        tag = 'run %d' % run
        if it == 4 and min(abcde[0] + v for v in xx) <= 0:
            # cards 340-350: ARG = A + XX(I) negative prints ERROR IN
            # TRANSFORMATION, which the run does not show
            d.check(False, 'DATA A + x <= 0: run 2 would print ERROR IN TRANSFORMATION 4')
            break
        x = list(xx) if it == 1 else [math.log(abcde[0] + v) for v in xx]
        # PRINT 750, 760, 770, 790: the echo
        e = take('prn', 750, 20)
        d.check(''.join(s for s in e[:10] if s) == job and ''.join(s for s in e[10:] if s) == fmt,
                'OUTPUT %s: JOB/FMT echo differs from data cards 1-2' % tag)
        e = take('prn', 760, 20)
        want = [nrun, irun] + itran + [medium] + iabcd
        d.check([int(s) if s and '?' not in s else s for s in e] == want,
                'OUTPUT %s: FORMAT 760 echo %s, cards give %s' % (tag, e, want))
        e = take('prn', 770, 82)
        want = [notic] + ira + [nbr, nc, itest] + ialpha
        d.check([int(s) if s and '?' not in s else s for s in e] == want,
                'OUTPUT %s: FORMAT 770 echo differs from cards 3-4 and ITEST' % tag)
        e = take('prn', 790, 5)
        for s, v in zip(e, abcde):
            # a blank field reads as minus zero and prints -.000000
            d.check(s == '-.000000' if v == 0 else (s is not None and '?' not in s
                                                    and float(s) == v),
                    'OUTPUT %s: FORMAT 790 %r for %r' % (tag, s, v))
        # PRINT 820: ORIGINAL and TRANSFORMED DATA, in XXP/XP pairs
        e = take('prn', 820, 2 * n)
        for i in range(n):
            j = (i // 2) * 4 + (i % 2) * 2
            close(num(e[j]), xx[i], 0, '%s ORIGINAL DATA %d' % (tag, i + 1))
            close(num(e[j + 1]), x[i], 1.5e-10, '%s TRANSFORMED DATA %d' % (tag, i + 1))
        # PRINT 920: the statistics, E15.8 (8 digits)
        e = take('prn', 920, 7)
        xs = sorted(x); xbar = sum(x) / n
        s2 = (sum(v * v for v in x) - n * xbar ** 2) / (n - 1); sg = math.sqrt(s2)
        for s, v, what in zip(e, [xs[0], xs[-1], xs[-1] - xs[0], n, xbar, s2, sg],
                              'MINIMUM MAXIMUM RANGE N MEAN VARIANCE SD'.split()):
            if s is None or '?' in s:
                continue
            tol = 6e-9 * max(abs(v), 1e-300) * 10 if what != 'N' else 0
            if what == 'MINIMUM' and it == 4:
                # ln(751 - 750) = 0; the 7030 ALOG left .43231173E-14 (a
                # fingerprint of its library, recorded, not an error)
                d.check(0 < float(s) < 1e-13, 'OUTPUT %s MINIMUM %s: expected a residue '
                        'below 1E-13 for ALOG(1.)' % (tag, s))
                continue
            close(float(s), v, tol, '%s %s' % (tag, what))
        # PRINT 1010 + 1020: the test table
        take('prn', 1010, 0)
        rows = 0
        while state['prn'] + rows < len(prn) and not prn[state['prn'] + rows][2].startswith('0D('):
            rows += 1
        e = take('prn', 1020, 8 * rows)
        dist = sorted(set(xs)); cum = 0; prevS = 0.0; prevF = None; best = (-1, 0)
        d.check(rows == len(dist), 'OUTPUT %s: %d table rows, %d distinct values'
                % (tag, rows, len(dist)))
        for j in range(min(rows, len(dist))):
            r = e[8 * j:8 * j + 8]
            v = dist[j]; cnt = xs.count(v); cum += cnt
            u = (v - xbar) / sg; S = cum / n
            d.check(r[0] == str(j + 1), 'OUTPUT %s row %d: index %r' % (tag, j + 1, r[0]))
            close(num(r[1]), v, 5.0001e-7, '%s row %d X(J)' % (tag, j + 1))
            d.check(r[2] == str(cnt), 'OUTPUT %s row %d: FREQUENCY %r, data give %d'
                    % (tag, j + 1, r[2], cnt))
            close(num(r[3]), u, 1.5e-11, '%s row %d U(J)' % (tag, j + 1))
            fj = num(r[4])
            close(fj, phi(u), 2.5e-6, '%s row %d F(J) vs the normal CDF' % (tag, j + 1))
            close(num(r[5]), S, 0, '%s row %d S(J)' % (tag, j + 1))
            sn1, sn = num(r[6]), num(r[7])
            if fj is not None:
                close(sn1, abs(fj - prevS), 6e-13, '%s row %d F(J)-S(J-1)' % (tag, j + 1))
                close(sn, abs(fj - S), 6e-13, '%s row %d F(J)-S(J)' % (tag, j + 1))
            if None not in (sn1, sn, fj):
                # both columns carry F(J) to 13 decimals: they must agree
                f_a = prevS + sn1 if fj >= prevS else prevS - sn1
                f_b = S - sn if fj <= S else S + sn
                close(f_a, f_b, 1.5e-13, '%s row %d: F(J) from F-S(J-1) vs from F-S(J)'
                      % (tag, j + 1))
            if fj is not None:
                z = max(abs(fj - prevS), abs(fj - S))
                if z > best[1] + 1e-12:
                    best = (j + 1, z)
            prevS = S
        e = take('prn', 1040, 2)
        d.check(e[0] == str(best[0]) and e[1] is not None and abs(float(e[1]) - best[1]) <= 5.0001e-5,
                'OUTPUT %s: D(%s) = %s, the table gives D(%d) = %.4f' % (tag, e[0], e[1], *best))
        # GRF's RANGE OVERFLOW lines (the plot routine is not in the deck)
        ov = 0
        while state['prn'] < len(prn) and prn[state['prn']][2] == '0RANGE OVERFLOW':
            state['prn'] += 1; ov += 1
        d.check(ov == 9, 'OUTPUT %s: %d RANGE OVERFLOW lines, 9 printed' % (tag, ov))
        # CRT headings, plot types A-D for the ALPHA flagged in IALPHA(.,IT)
        ii = [i for i in range(1, 6) if ia(i, it)][0]
        # cards 1080-1090: DALPHA = TABLE(N-3, II) for N <= 30
        dal = table[ii][n - 3 - 1] if n <= 30 else table[ii][27] / math.sqrt(n)
        icb = int(100. * (1. - alpha[ii - 1]) + .5)
        for kk, (label, nv) in enumerate([(1190, 2), (1210, 2), (1230, 1), (1250, 0)]):
            h = take('crt', 1170, 12)
            d.check(''.join(s for s in h[:10] if s) == job and h[10:] == [str(irun), str(n)],
                    'OUTPUT %s plot %s heading: %s' % (tag, 'ABCD'[kk], h[10:]))
            h = take('crt', label, nv)
            want = {1190: ['%.2f' % alpha[ii - 1], '%.3f' % dal], 1210: [str(icb), '%.3f' % dal],
                    1230: [str(icb)], 1250: []}[label]
            d.check(h == want, 'OUTPUT %s plot %s: %s, the deck gives %s (ALPHA(%d), TABLE(%d,%d))'
                    % (tag, 'ABCD'[kk], h, want, ii, n - 3, ii))
    take('prn', 1360, 1)
    d.check(state['prn'] == len(prn) and state['crt'] == len(crt),
            'OUTPUT %d of %d printer and %d of %d CRT records accounted for'
            % (state['prn'], len(prn), state['crt'], len(crt)))


def data_note_checks(d):
    """DNOTES: each note in <deck>.data_notes.tsv (card, col, kind, reading,
    note) must stand at its card and column of <deck>.data."""
    p = deck_file(d.name, '.data_notes.tsv')
    if not os.path.exists(p):
        return
    cards = [l.rstrip('\n').ljust(80) for l in open(deck_file(d.name, '.data'))]
    for r in load_tsv(p):
        if not r[0].isdigit():
            continue        # a note on a card range (layout), not on one cell
        k, col, reading = int(r[0]), int(r[1].split('-')[0]), r[3]
        got = cards[k - 1][col - 1:col - 1 + len(reading)] if k <= len(cards) else ''
        d.check(got == reading.replace('_', ' '), 'DNOTES card %d col %d: note reads %r, card has %r'
                % (k, col, reading, got))


def e12_7(f):
    """C22-6751 p.12 E12.7 input with no punched point: blanks are zeros,
    seven implied decimals, then the exponent."""
    f = f.ljust(12)
    mant, ex = (f[:9], f[9:]) if f[9] in '+-' else (f, '+00')
    if '.' in mant:
        return float(mant.replace(' ', '') or 0) * 10 ** int(ex)
    sg = -1 if '-' in mant else 1
    return sg * int(mant.replace(' ', '0').replace('-', '0').replace('+', '0')) / 1e7 * 10 ** int(ex)


def necklace(d):
    """OUTPUT (LA-3115-MS NEK-4): the printed run, PDF pp.73-78 (printed
    pp.69-74).  Every record against the FORMAT that wrote it (10 for the
    labelled arrays, 1, 8, 11, 12, 5, 15 otherwise); the parameter block
    against the data deck read as E12.7 (cards 2-10, la3115_necklace.data);
    R**4 = R^4; and, in each print cycle, the program's own identities
    (main program, printed pp.46-48): TIME = TIMEA + XN*DT, ERGS =
    POWER*DT*SMC, E-DIST = ERGS*FE, SUM-Q's total = QPWR, the row totals
    of SUM-Q, Q-INTL and Q SUM, QCK = SQT + QSUM + QLOSS, TEMP = UAI + DUSUM."""
    F = deck_formats(d)
    recs, notes = load_output(d)
    output_note_checks(d, recs, notes)
    blocks = []; i = 0
    lab = re.compile(r' ([A-Z][A-Z0-9 .*/-]{5})( |-|\.)')
    while i < len(recs):
        p, ln, t = recs[i]
        m = lab.match(t)
        if m and not t.startswith(' NEK'):
            j = i + 1
            while j < len(recs) and recs[j][2][:7] == ' ' * 7 and recs[j][2].strip():
                j += 1
            text = ' '.join(r[2][7:] for r in recs[i:j])
            nv = len(re.findall(r'E[+ -]\d\d', text))
            exp = fmt_records(F[10], 1 + nv)
            got = recs[i:i + len(exp)]
            vals = {}
            for (pp, ll, tt), rec in zip(got, exp):
                errs, v = match_record(tt, rec)
                d.check(not errs, 'OUTPUT p.%d line %d (FORMAT 10): %s' % (pp, ll, '; '.join(errs)))
                vals.update(v)
            num = lambda s: None if s is None or '?' in s else float(s.replace('E ', 'E+'))
            blocks.append((vals.get(0, '').strip(), [num(vals.get(k)) for k in range(1, nv + 1)], (p, ln)))
            i += len(exp); continue
        # FORMAT 1 (12A6) takes any text, so only the run's first record
        cand = [(12, 0), (8, 0), (5, 0), (15, 0)] + \
            ([(11, len(t.split()))] if re.fullmatch(r'[ \d]+', t) else []) + \
            ([(1, 12)] if i == 0 else [])
        for label, nv in cand:
            exp = fmt_records(F[label], nv)
            if len(recs) - i >= len(exp) and all(not match_record(r[2], e)[0]
                                                 for r, e in zip(recs[i:], exp)):
                blocks.append(('#%d' % label, [r[2] for r in recs[i:i + len(exp)]], (p, ln)))
                i += len(exp); break
        else:
            d.check(False, 'OUTPUT p.%d line %d: no FORMAT of the deck writes %r' % (p, ln, t[:40]))
            i += 1
    names = [b[0] for b in blocks]
    # the parameter block, against the data deck (FORMAT 2 = 6E12.7)
    cards = [l.rstrip('\n').ljust(80) for l in open(deck_file(d.name, '.data'))]
    card = {c[72:80].strip(): c for c in cards if c[72:80].strip().startswith('CARD')}
    f12 = lambda c, k: e12_7(card[c][12 * (k - 1):12 * k])
    first = lambda nm: next((b for b in blocks if b[0] == nm), (nm, [], None))
    ints = [b for b in blocks if b[0] == '#11'][0][1][0].split()
    want = card['CARD 2'][:12].split() + card['CARD 3'][:18].split()
    d.check(ints == want, 'OUTPUT integer line %s, cards 2-3 give %s' % (ints, want))

    def same(a, b, what, rel=6e-7):
        if a is None:
            return
        d.check(abs(a - b) <= rel * max(abs(b), 1e-300) + 1e-300,
                'OUTPUT %s: printed %r, expected %.9g' % (what, a, b))
    for nm, c, k in [('BNDRYS', 'CARD 4', 3), ('DENSTY', 'CARD 5', 3), ('K-MTRL', 'CARD 6', 3)]:
        v = first(nm)[1]
        d.check(len(v) == k, 'OUTPUT %s has %d values, NR = %d' % (nm, len(v), k))
        for j, x in enumerate(v):
            same(x, f12(c, j + 1), '%s(%d) vs %s' % (nm, j + 1, c))
    same(first('PWR-CF')[1][0], f12('CARD 7', 1), 'PWR-CF(1) vs CARD 7')
    fe = [f12('CARD 8A', k) for k in range(1, 7)] + [f12('CARD 8B', k) for k in range(1, 6)]
    for j, x in enumerate(first('E-FRAC')[1]):
        same(x, fe[j], 'E-FRAC(%d) vs cards 8A-8B' % (j + 1))
    misc = first('MISC.')[1]
    for j, k in [(0, 3), (1, 1), (2, 2)]:          # DT, UAI, TIMEA from card 9
        same(misc[j], f12('CARD 9', k), 'MISC.(%d) vs CARD 9 field %d' % (j + 1, k))
    same(misc[5], f12('CARD 10', 5), 'MISC.(6) UQ vs CARD 10 field 5')
    dt, uai, timea, smc = misc[0], misc[1], misc[2], misc[4]
    for x, r in zip(first('R**4')[1], first('R')[1]):
        same(x, r ** 4, 'R**4 vs R^4', 3e-6)
    # print cycles: CONST then the ten arrays
    cyc = 0
    for bi, b in enumerate(blocks):
        if b[0] != 'CONST':
            continue
        cyc += 1
        get = lambda nm: next((x[1] for x in blocks[bi:bi + 12] if x[0] == nm), [])
        tm, prt, pw, ergs, qloss, qpwr, qck, xn = (b[1] + [None] * 8)[:8]
        tag = 'cycle %d (XN %s)' % (cyc, xn)
        d.check(prt == cyc, 'OUTPUT %s: PRINT %s' % (tag, prt))
        same(tm, timea + xn * dt, '%s TIME = TIMEA + XN*DT' % tag, 2e-6)
        same(ergs, pw * dt * smc, '%s ERGS = POWER*DT*SMC' % tag, 2e-6)
        for j, x in enumerate(get('E-DIST')):
            same(x, ergs * fe[j], '%s E-DIST(%d) = ERGS*FE' % (tag, j + 1), 2e-6)
        for nm in ('SUM-Q', 'Q-INTL', 'Q SUM'):
            v = get(nm)
            if None in v or not v:
                continue
            tol = sum(abs(x) for x in v) * 6e-7 + 1e-300
            d.check(abs(sum(v[:-1]) - v[-1]) <= tol, 'OUTPUT %s %s: values sum %.7g, total %.7g'
                    % (tag, nm, sum(v[:-1]), v[-1]))
        sq = get('SUM-Q')
        if sq and None not in sq:
            same(sq[-1], qpwr, '%s SUM-Q total = QPWR' % tag, 2e-6)
        qi, qs = get('Q-INTL'), get('Q SUM')
        if qi and qs and None not in (qi[-1], qs[-1], qck):
            same(qck, qi[-1] + qs[-1] + qloss, '%s QCK = SQT + QSUM + QLOSS' % tag, 2e-6)
        for j, (t_, u_) in enumerate(zip(get('TEMP'), get('DUSUM'))):
            if None not in (t_, u_):
                d.check(abs(t_ - (uai + u_)) <= 6e-7 * abs(t_) + 6e-7 * abs(u_),
                        'OUTPUT %s TEMP(%d) %r vs UAI + DUSUM %r' % (tag, j + 1, t_, uai + u_))
    d.check(cyc == 12, 'OUTPUT %d print cycles, 12 printed' % cyc)
    d.check(names[-4:] == ['#5', '#15', '#12', 'Q-MAX'],
            'OUTPUT the run ends %s, not INCOMPLETE., EXIT ON TIME, 0, Q-MAX' % names[-4:])


def bichi(d):
    """DATA/OUTPUT (AD0663887 BI-CHI, NWL K-72/67): the input form (PDF
    p.30) and both printed runs (PDF pp.31-47).  Every record against the
    FORMATs of the main program (the system lines RANGE OVERFLOW and EOF ON
    $READER excepted); the control-card echoes against the data cards; the
    listings against the data (run 2: ln(ATRAN+X), code 4, the program's
    statement 730); MIN/MAX, R, means, variances, standard deviations and
    both regression lines recomputed from the data; each Q in the run-1
    listing recomputed (statement 1800) and listed under the right C2
    interval, every point once; the chi-square tables: C2 = -2 ln(1-P),
    observed frequencies recounted from Q, THEO = N*dP, each contribution,
    the total and its degrees of freedom NT-6.  A printed E14.8 value must
    be the rounded recomputed one (within 0.6 of its last digit)."""
    import math
    F = deck_formats(d)
    recs, notes = load_output(d)
    output_note_checks(d, recs, notes)
    noted = {(int(r[0]), int(r[1])) for r in notes if int(r[1]) and int(r[2])}
    # layout: each record is one record of some FORMAT of the main program
    pool = {}
    for lab, spec in F.items():
        for nv in range(0, 16):
            try:
                rs = fmt_records(spec, nv)
            except Exception:
                continue
            for r in rs:
                pool.setdefault(repr(r), r)
    pool = list(pool.values())
    unset = re.compile(r'\d\.\d{8}[+-][\d?]{3}')
    for p, ln, t in recs:
        if t[1:] in ('RANGE OVERFLOW', ' EOF ON $READER'):
            continue                      # supervisor lines, no FORMAT of the deck
        tt = t
        if (p, ln) in noted and unset.search(t):
            tt = unset.sub(' .00000000E+00', t)   # C2(15), never assigned (noted)
        d.check(any(not match_record(tt, r)[0] for r in pool),
                'OUTPUT p.%d line %d: no FORMAT of the deck writes %r' % (p, ln, t[:50]))
    cards = [l.rstrip('\n').ljust(80) for l in open(deck_file(d.name, '.data'))]
    x1 = []; x2 = []
    for c in cards[8:23]:                 # (I5,14F5.0): IEND, 7 pairs
        n = int(c[:5]) if c[:5].strip() else 7
        for k in range(n):
            x1.append(float(c[5 + 10 * k:10 + 10 * k])); x2.append(float(c[10 + 10 * k:15 + 10 * k]))
    d.check(len(x1) == 100, 'DATA %d points, 100 printed' % len(x1))

    def e8(s, v, what):
        if s is None or '?' in s:
            return
        s = s.strip().replace('E ', 'E+')
        m = re.fullmatch(r'(-?)\.(\d{8})E([+-]\d\d)', s)
        if not m:
            d.check(False, 'OUTPUT %s: %r is not an E14.8 value' % (what, s)); return
        val = float(s); ulp = 10.0 ** (int(m.group(3)) - 8)
        d.check(abs(val - v) <= 0.6 * ulp, 'OUTPUT %s: printed %s, recomputed %.9e' % (what, s, v))

    def efind(t):
        return re.findall(r'-?\.[\d?]{8}E[+ -]\d\d', t)

    def e5_14(f):                         # E14.8 input, no exponent letter allowed
        f = f.strip().replace('E', '')
        m = re.fullmatch(r'(.*?)([+-]\d+)?', f)
        return float(m.group(1)) * 10 ** int(m.group(2) or 0)
    at1, at2 = e5_14(cards[26][:14]), e5_14(cards[27][:14])   # run 2 ATRAN1, ATRAN2
    runs = [(range(31, 41), x1, x2, 3, 4), (range(41, 48), [math.log(at1 + x) for x in x1],
                                            [math.log(at2 + y) for y in x2], 23, 26)]
    pp = {}
    for ri, (pages, t1, t2, c0, ce) in enumerate(runs, 1):
        R = [(p, ln, t) for p, ln, t in recs if p in pages]
        txt = [t for p, ln, t in R]
        # control echo (FORMAT 155) against READ 150's first card
        lines = [t for t in txt if t.startswith('0NPRINT') or t.startswith('0ITRAN2')]
        got = [int(v) for v in re.findall(r'= *(\d+)', ' '.join(lines))]
        want = [int(v) for v in cards[c0].split()]
        d.check(got == want, 'OUTPUT run %d control echo %s, card %d %s' % (ri, got, c0 + 1, want))
        pl = [t for t in txt if re.match(r' {6}\d\.\d{3}\(', t)]
        for t, ci in zip(pl, (c0 + 1, c0 + 2)):
            got = [float(v) for v in re.findall(r'\d\.\d{3}', t)]
            want = [float(cards[ci][5 * k:5 * k + 5]) for k in range(15) if cards[ci][5 * k:5 * k + 5].strip()]
            d.check(got == want, 'OUTPUT run %d P echo %s, card %d %s' % (ri, got, ci + 1, want))
        pp[ri] = [float(cards[c0 + 1][5 * k:5 * k + 5]) for k in range(9)]
        for t in txt:
            m = re.match(r'    ATRAN([12]) = (.{15})', t)
            if m:
                e8(m.group(2), e5_14(cards[ce + int(m.group(1)) - 1][:14]),
                   'run %d ATRAN%s vs card %d' % (ri, m.group(1), ce + int(m.group(1))))
        # listing (FORMAT 955)
        rows = [re.match(r' ([ \d]{4})  (.{14})  (.{14})   (.{14})  (.{14})$', t) for t in txt]
        rows = [m for m in rows if m]
        d.check([int(m.group(1)) for m in rows] == list(range(1, 101)),
                'OUTPUT run %d listing rows are not I = 1..100' % ri)
        for m in rows:
            i = int(m.group(1)) - 1
            e8(m.group(2), x1[i], 'run %d X1(%d) vs data' % (ri, i + 1))
            e8(m.group(3), x2[i], 'run %d X2(%d) vs data' % (ri, i + 1))
            e8(m.group(4), t1[i], 'run %d transformed X1(%d)' % (ri, i + 1))
            e8(m.group(5), t2[i], 'run %d transformed X2(%d)' % (ri, i + 1))
        # statistics (FORMATs 1250, 1400, 1450), statements 950-1450
        n = len(t1); s1 = sum(t1); s2 = sum(t2)
        q1 = sum(x * x for x in t1) - s1 ** 2 / n; q2 = sum(x * x for x in t2) - s2 ** 2 / n
        r = (sum(a * b for a, b in zip(t1, t2)) * n - s1 * s2) / (n * math.sqrt(q1 * q2))
        v1, v2, m1, m2 = q1 / (n - 1), q2 / (n - 1), s1 / n, s2 / n
        sd1, sd2 = math.sqrt(v1), math.sqrt(v2)
        a1 = r * sd2 / sd1; a3 = r * sd1 / sd2
        i0 = next(k for k, t in enumerate(txt) if t.startswith('1MIN X1'))
        vals = sum((efind(t) for t in txt[i0:i0 + 6]), [])
        want = [min(t1), max(t1), min(t2), max(t2), r, m1, m2, v1, v2, sd1, sd2,
                m2 - a1 * m1, a1, m1 - a3 * m2, a3]
        names = 'MIN X1,MAX X1,MIN X2,MAX X2,R,MEAN X1,MEAN X2,VARIANCE X1,VARIANCE X2,' \
                'STAN DEV X1,STAN DEV X2,X2 intercept,X2 slope,X1 intercept,X1 slope'.split(',')
        d.check(len(vals) == 15, 'OUTPUT run %d statistics: %d values, 15 printed' % (ri, len(vals)))
        for s, v, nm in zip(vals, want, names):
            e8(s, v, 'run %d %s' % (ri, nm))
        rc = 1 / (1 - r * r)
        Q = [rc * (((a - m1) / sd1) ** 2 - 2 * r * ((a - m1) / sd1) * ((b - m2) / sd2) + ((b - m2) / sd2) ** 2)
             for a, b in zip(t1, t2)]
        P = []
        for ps, pd, pe in zip(pp[ri][0::3], pp[ri][1::3], pp[ri][2::3]):
            P += [ps + k * pd for k in range(int((pe - ps) / pd + 1e-4) + 1)]
        C2 = [0.0] + [-2 * math.log(1 - p) for p in P]
        NT = len(P) + 1
        # the Q listing (FORMATs 1900, 2100, 2300); run 1 only (NPRINT=1)
        heads = [k for k, t in enumerate(txt) if re.match(r'. C2\( *\d+\) = ', t)]
        if ri == 1:
            d.check(len(heads) == NT, 'OUTPUT run 1 Q listing has %d intervals, NT = %d' % (len(heads), NT))
        for hi, k in enumerate(heads):
            j = hi + 1
            if j < NT:
                e8(efind(txt[k])[0], C2[j], 'run %d listing C2 for P(%d)' % (ri, j))
            end = heads[hi + 1] if hi + 1 < len(heads) else next(
                kk for kk in range(k, len(txt)) if txt[kk].startswith('1   ') and 'CHI' in txt[kk])
            got = []
            for t in txt[k + 1:end]:
                m = re.match(r' ( *\d+)-\((.{14}),(.{14})\)-(.{14})$', t)
                if not m:
                    continue
                i = int(m.group(1)) - 1; got.append(i + 1)
                e8(m.group(2), x1[i], 'run %d Q row %d X1' % (ri, i + 1))
                e8(m.group(3), x2[i], 'run %d Q row %d X2' % (ri, i + 1))
                e8(m.group(4), Q[i], 'run %d Q(%d)' % (ri, i + 1))
            want = [i + 1 for i in range(n) if (C2[j - 1] <= Q[i] <= C2[j] if j < NT else Q[i] > C2[NT - 1])]
            d.check(got == want, 'OUTPUT run %d interval %d lists %s, Q gives %s' % (ri, j, got, want))
        # chi-square table (FORMATs 2700, 3100, 3700)
        hd = next(t for t in txt if 'RUN NUMBER' in t and 'INTERVALS' in t)
        d.check(re.findall(r'\d+', hd[1:]) == [str(ri), str(n), str(NT)],
                'OUTPUT run %d chi-square heading %r' % (ri, hd.strip()))
        obs = [0] * (NT + 1)
        for q in Q:
            k = next((k for k in range(2, NT + 1) if C2[k - 1] > q >= C2[k - 2]), NT + 1)
            obs[k - 1] += 1
        tab = [re.match(r' {3}( *\d+) {5}(.{14}) {5}(.{8}) {7}(.{4}) {10}(.{8}) {9}(.{8})$', t) for t in txt]
        tab = [m for m in tab if m]
        d.check([int(m.group(1)) for m in tab] == list(range(1, NT + 1)),
                'OUTPUT run %d chi-square rows %s' % (ri, [m.group(1) for m in tab]))
        csum = 0; Pt = P + [1.0]
        for m in tab:
            j = int(m.group(1))
            if j < NT:
                e8(m.group(2), C2[j], 'run %d C2(%d) = -2 ln(1-P)' % (ri, j + 1))
            d.check(abs(float(m.group(3)) - Pt[j - 1]) < 5e-4, 'OUTPUT run %d P(%d) %s' % (ri, j, m.group(3)))
            d.check(int(m.group(4)) == obs[j], 'OUTPUT run %d OBS FREQ(%d) %s, Q recount %d'
                    % (ri, j, m.group(4).strip(), obs[j]))
            e = n * (Pt[j - 1] - (Pt[j - 2] if j > 1 else 0))
            csc = (int(m.group(4)) - e) ** 2 / e; csum += csc
            d.check(abs(float(m.group(5)) - e) < 6e-5, 'OUTPUT run %d THEO(%d) %s, N*dP %.4f' % (ri, j, m.group(5), e))
            d.check(abs(float(m.group(6)) - csc) < 6e-5, 'OUTPUT run %d CHI-SQU CONTR(%d) %s, %.4f' % (ri, j, m.group(6), csc))
        tot = next(t for t in txt if t.startswith('0CHI-SQUARE ='))
        m = re.match(r'0CHI-SQUARE =(.{12}) WITH (.{3})', tot)
        d.check(abs(float(m.group(1)) - csum) < 6e-7 and int(m.group(2)) == NT - 6,
                'OUTPUT run %d %r, contributions sum %.6f with %d' % (ri, tot.strip(), csum, NT - 6))
    # the run-1 CRT caption (FORMAT 3830) prints XID1 and XID2 (cards 7-8)
    cap = [t for p, ln, t in recs if p == 39]
    for t, ci in zip(cap, (6, 7)):
        a, b = t[2:].rstrip(), cards[ci][:80].rstrip()
        d.check(len(a) == len(b) and all(x == y or x == '?' for x, y in zip(a, b)),
                'OUTPUT p.39 caption %r, card %d %r' % (a.strip(), ci + 1, b.strip()))


# Data and printed-run checks of the decks whose pins are in pins.json.
DATA_CHECKS = {
    'ad0665291_kolmogorov': kolmogorov,
    'la3115_necklace': necklace,
    'ad0663887_bichi': bichi,
}


def main():
    total_f = 0
    decks = dict(DECKS)
    decks.update(load_json_decks())
    only = [a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--deck=')]
    for name, cfg in decks.items():
        if only and name not in only:
            continue
        if cfg.get('_bad'):
            total_f += 1
        d = Deck(name, cfg)
        d.ink_checks()
        d.column_checks()
        d.lang_label_name_checks()
        data_note_checks(d)
        if cfg.get('data'):
            cfg['data'](d)
        if '--census' in sys.argv:
            print('CENSUS', name, 'cards', len(d.cards))
            for key in ('kinds', 'format', 'functions', 'calls', 'io'):
                print('  %s: %s' % (key, ', '.join('%s %d' % kv for kv in sorted(d.cen[key].items()))))
            for n, (bd, dev) in sorted(d.iod_units().items()):
                print('  IOD %d%s %s' % (n, bd, dev))
        if '--show-singletons' in sys.argv:
            for u, s in d.singles.items():
                print('  SINGLETONS', u, s)
        print('%s: %d checks passed, %d failed' % (name, d.passes, len(d.fails)))
        total_f += len(d.fails)
    if total_f:
        print('FORTRAN DECKS: %d FAILED' % total_f)
        sys.exit(1)
    print('FORTRAN DECKS: all checks passed')


if __name__ == '__main__':
    main()
