# FORTRAN IV census of the transcribed user decks

This is what the real 7030 FORTRAN IV user decks in `decks/fortran/` use,
mapped to C22-6751 (*IBM 7030 FORTRAN IV Reference Manual*, May 1963;
PDF page = printed page; every C22-6751 page cited was read in the page
image).
It sets the order of the reconstruction (workflow E7,
`docs/reading_notes/fortran_bss_plan.md` §3 R5-R6).

The counts are generated, not hand-made:

    cd stretch/tests && python3 verify_fortran_decks.py --census

That run's statement classifier is the same one the suite runs, so a
statement form missing from C22-6751 fails the suite rather than going
uncounted. Census as of 2026-12-02. Five decks, 2539 cards:

| deck | report | cards | units |
|---|---|---|---|
| `ad0646577_chitran` | DTIC AD0646577, CHITRAN, NWL 1967 | 416 | main, 4 SUBROUTINEs, 11 FUNCTIONs |
| `ad0663887_bichi` | DTIC AD0663887, BI-CHI, NWL 1967 | 732 | main |
| `ad0665291_kolmogorov` | DTIC AD0665291, Kolmogorov test, NWL 1968 | 432 | main |
| `la3115_necklace` | LA-3115-MS, NECKLACE NEK-4, LASL | 465 | main, PWR, QINTGL, RADMAS, CP |
| `la3428_hotflo` | LA-3428-MS, HOTFLO, LASL | 494 | main, 5 SUBROUTINEs, GRAFCP |

Not transcribed, with what is there recorded:
- **AD0685715 IMSCAT** (MITRE 1968, 134 pp.) prints its FORTRAN IV
  listing as Appendix II, PDF pp.73-101 (printed from p.65). It has about
  20 subprograms behind `T SUBTYPE,FORTRAN,LMAP,LSTRAP` cards, plus
  **STRAP subprograms** behind `SUBTYPE,STRAP`: PDF pp.86-89 and
  p.93. Appendix III, from PDF p.103, is the sphere-cone-sphere
  numerical example. Page map confirmed in the image (contact sheet of
  PDF pp.72-104 at 30 dpi, 2026-12-03): p.73 is the Appendix II title
  page, the listing runs pp.74-101, p.102 is a BLANK PAGE sheet and
  p.103 the Appendix III title. The STRAP pages were only located at that
  resolution; read them at 300 dpi or more before transcribing.

  The page map comes from the OCR finding aid. These boundary pages
  were confirmed in the page image (2026-12-02, 60 dpi):
  - PDF 73 = printed 65, the Appendix II title page;
  - PDF 86 = printed 78, `SUBTYPE,STRAP`, "A ROUTINE TO GET THE F1,G1
    AND F2,G2 VECTORS", `ENTER,SVXRS`;
  - PDF 93 = printed 85, `SUBTYPE,STRAP`, "A ROUTINE TO DUMP CORE";
  - PDF 101 = printed 93, the last listing page, the FORTRAN routine
    GENKR ending in END;
  - PDF 103 = printed 95, the Appendix III title page.
  The pages in between were not read.
- **LA-3416** (LASL, 109 pp.) has these appendices:
  - Appendix G, PDF pp.71-72: "Listing of input cards and printed
    output" for the FITA example (Fig. 4).
  - Appendix H, PDF pp.73-95: the FORTRAN programs for FIT, the main
    program plus LSS, PSI, G, DERIV, FINC and CCNPL.
  - Appendix I, PDF pp.96-109: the FITA programs not used in FIT
    (FLC, FLO, CCNPL1, ZCCNA and others).
  These are about 37 listing pages. The page map comes from the OCR
  finding aid. These boundary pages were confirmed in the page image
  (2026-12-02):
  - PDF 71 = printed 68, the Appendix G heading and the input cards for
    FITA;
  - PDF 73 = printed 70, the Appendix H heading, `SUBTYPE,FORTRAN` and
    FIT's main program (READ (10,f), PUNCH, WRITE (9,f));
  - PDF 95 = printed 92, a routine's END;
  - PDF 96 = printed 93, the Appendix I heading;
  - PDF 109 = printed 106, a routine's END.
  The pages in between were not read.

## 1. Statements, by kind (counts per deck; C22-6751 page of the general form)

| statement | page | CHITRAN | BI-CHI | KOLMOG. | NECKLACE | HOTFLO |
|---|---|---|---|---|---|---|
| arithmetic assignment | 7 | 123 | 183 | 103 | 151 | 173 |
| statement function | 16 | | | | 2 | 1 |
| GO TO n | 8 | 25 | 44 | 34 | 22 | 19 |
| computed GO TO | 8 | 10 | 2 | 2 | 6 | |
| ASSIGN / assigned GO TO | 8 | | | 12 / 1 | | |
| logical IF | 8 | 11 | 42 | 8 | 38 | 41 |
| arithmetic IF | 34 (App. B: "will accept") | 13 | 1 | 36 | 2 | |
| DO | 8 | 18 | 45 | 23 | 11 | 10 |
| CONTINUE | 9 | 8 | 11 | 6 | 4 | 1 |
| STOP | 9 | 1 (+1 in IF) | 1 | | | |
| END | 10 | 16 | 1 | 1 | 5 | 7 |
| FORMAT | 11 | 18 | 33 | 23 | 17 | 20 |
| READ f (system) | 13 | 5 | 8 | 4 | | 3 |
| PRINT f | 13 | 19 | 30 | 25 | | 22 (+2 in IF) |
| READ (u) binary | 13 | 2 | | | | |
| READ (u,f) decimal | 14 | 2 | 1 | 1 | 14 | |
| WRITE (u) binary | 14 | 2 | | | | |
| WRITE (u,f) decimal | 14 | | | | 36 | 1 |
| REWIND | 14 | 5 | | | | |
| SUBROUTINE / FUNCTION | 17 / 16 | 4 / 11 | | | 2 / 2 | 5 / 1 |
| CALL | 17 | 16 (+1 in IF) | 11 | 16 | 6 | 48 |
| EXTERNAL | 17 | 1 | | | | |
| RETURN | 18 | 15 | | | 17 | 9 (+1 in IF) |
| DIMENSION | 18 | 5 | 1 | 2 | 2 | 1 |
| EQUIVALENCE | 18 | 2 | 1 | 3 | | |
| COMMON (blank / labelled) | 19 | 20 blank | 1 | 1 (/PRIME/) | 5 | 8 (/BLKA/, /SUBS/) |
| INTEGER / REAL / LOGICAL | 20 | 2 / 2 / - | | | - / - / 2 | - / 1 / 2 |
| DATA | 20 | 6 | 30 | 6 | 5 | 7 |

Never used: PAUSE, PUNCH, BACKSPACE, END FILE, FREQUENCY, BLOCK DATA.
Logical IF holds a GO TO in 118 of its 140 uses. Every deck relies on
the arithmetic IF that App. B (p.34) says the compiler accepts "without
flow analysis", except HOTFLO.

## 2. FORMAT codes (pp.11-12)

| code | CHITRAN | BI-CHI | KOLMOG. | NECKLACE | HOTFLO |
|---|---|---|---|---|---|
| Iw | 14 | 35 | 47 | 4 | 5 |
| Ew.d | 7 | 37 | 6 | 7 | 14 |
| Fw.d | 8 | 16 | 21 | 1 | 4 |
| Aw | 10 | 10 | 5 | 2 | 3 |
| wH | 32 | 143 | 103 | 16 | 7 |
| wX | 8 | 62 | 95 | 8 | 8 |
| nP scale | | | | 4 | 12 |
| / records | 2 | 18 | 12 | 2 | 10 |
| r( ) groups | 1 | 5 | 2 | 1 | 3 |
| `$text$` literal (NOT in C22-6751) | | | | | 17 |

FORMAT read at run time (p.12) appears in CHITRAN (`READ(TAPE,FORM)`),
BI-CHI and Kolmogorov (`READ (5,FMT)`, `READ (MEDIUM,FMT)`).

The decks also need these output conventions, none of them in
C22-6751:
- `1H$` carriage control for the CRT (BI-CHI, Kolmogorov);
- `L` as a carriage character (CHITRAN FORMAT 2050);
- an H field running into the next descriptor with no comma (CHITRAN
  `NO.I4`; p.11 allows it only for X).

## 3. Functions and subroutines

**Built-in (p.15 Fig. 2):** ABS, AMAX1, AMIN1, MAX0, MIN0, MOD, FLOAT,
SQRT.

**Closed library (p.17):** ALOG, ATAN, SIN, COS, EXP. Every deck uses at least one
of them.

**Not in C22-6751, needed to run:**

| routine | decks | what it is | can it be rebuilt? |
|---|---|---|---|
| FREQ | CHITRAN, Kolmogorov | normal CDF | yes: CHITRAN's THEO FR pins it to ~1e-6; Kolmogorov prints F(J)=FREQ(U) to 12 digits (13 through its F(J)-S(J) columns), 36 points over two runs, now transcribed; NWL's FREQ differs from the exact CDF by up to 2.2E-6 (fortran_bss_plan.md R3), so against the CDF it is a ~1e-6 check, and against a rebuilt FREQ an exact one |
| BOOL | CHITRAN | moves an 8-character word unconverted | trivial |
| GRF, CRTID, SETIT, MOVE, SEND, GRSI | BI-CHI, Kolmogorov | NWL CRT plot package | stubbable; GRF also prints RANGE OVERFLOW lines into the output |
| INTVL | BI-CHI, Kolmogorov | run timer | stub (timings are not an oracle) |
| MAXV, SORTB, SPLIN1, SPLIN2 | NECKLACE | LASL library: max, sort, spline | needed for the printed cycles; not printed |
| CLOCK, ASCL, MAXV, ADV, DGA, DLNLN, SLLIN, SBLIN, CONVRT, PLOT, PLT, LINCNT, WLCH, WLCV | HOTFLO | Basic Los Alamos Program Library: plotting and timing | stubbable; there is no printed output to compare |

## 4. I/O units, IOD and REEL

| deck | control cards printed | units the program uses |
|---|---|---|
| CHITRAN | SUBTYPE per unit; FIOD: 2D $READER, 3D $PRINTER, 5D TAPE (EVEN, SAVE) with `REEL,PUL`, 10B and 12B DISK (101 and 2899 arcs, p.26 Fig. 6) | system reader and printer; TAPE=5 (decimal, tape 4156); disks 10 and 12, binary scratch written and read back |
| Kolmogorov | the TYPE card `B TYPE,COMPILGO,FORTRAN,PM`; FIOD: 1D TAPE (EVEN, SAVE) with `REEL,NULXXXX`, `2 IOD,$READER` | MEDIUM = 1 or 2 |
| BI-CHI | none | system reader and printer; READ (5,FMT) |
| NECKLACE | SUBTYPE per unit, no IOD | ITP=10 and JTP=9, set by DATA |
| HOTFLO | SUBTYPE per unit, with a deck id in columns 67-71; no IOD | system reader and printer; unit 12 (film plot caption) |

The unit suffix is C22-6751 p.25's (rules 1-2, read in the page image):
B for a binary-type IOD (disk or binary tape), D for a decimal-type one
(printer, decimal tape, system pseudo-IOD). p.25 lets a DISK omit the B,
a PRINTER or pseudo-IOD omit the D, and a TAPE carry a bare unit,
assumed binary. CHITRAN's `12B` and `10B` print a B that looks like an 8;
B is the reading by p.25, and the fourth field (2899, 101) is the number
of disk arcs reserved (p.26 Fig. 6; Fig. 8 for more than one disk file).
The ink is argued in CHITRAN's notes.tsv, cards 6-7.

The SUBTYPE options go beyond p.28's list: LMAP (every DTIC deck) and
PUNCH (Kolmogorov). Kolmogorov's TYPE card has a fourth field, PM. Both
point to a compiler release later than May 1963 (Q1 in
`fortran_bss_plan.md`).

## 5. What each deck needs to run, and whether its output is an oracle

| deck | input data | printed output | oracle? |
|---|---|---|---|
| CHITRAN | **transcribed**: 6 data cards and tape 4156 (275 values); the DATA check matches the printed MEAN and SD | **transcribed**: 12 pages, 8 tests; the OUTPUT check is consistent | **yes, strongest.** Every number is checked; FREQ to ~1e-6; four bin-edge observations fingerprint 7030 floating point |
| Kolmogorov | **transcribed**: 8 cards from the handwritten sheet (FMT, controls, 20 observations), read through the deck's FORMATs | **transcribed**: PDF pp.28-41, two runs, 159 records (plot bodies not transcribed); every record checked against its FORMAT | **yes.** U(J) matches to 11 decimals, F(J) is FREQ to 2.5E-6, D(n) exact; run 2's MINIMUM `.43231173E-14` (ALOG(1.) is not 0) fingerprints the 7030 library |
| BI-CHI | **transcribed**: 28 cards from the coding form, PDF p.30 | **transcribed**: PDF pp.31-47, 429 records; statistics, Q and chi-square recomputed | yes for the 8-digit tables; not for the plots or timings |
| NECKLACE | **transcribed**: 87-card UHTREX data deck | **transcribed**: PDF pp.73-78, 304 records, parameter block and 12 cycles checked against the program's identities | the parameter block is exact; the 12 cycles hold only if MAXV, SORTB, SPLIN1 and SPLIN2 are rebuilt |
| HOTFLO | 24 input cards, PDF p.46; not transcribed | **none printed** | no: plots and hand-made tables give 2-4 figures |

## 6. Ranked: the first end-to-end target

1. **CHITRAN (AD0646577).**
   - It is the only deck whose input *and* output are both transcribed
     and checked.
   - It needs no plot package. The two missing routines are FREQ (pinned
     by its own output) and BOOL (trivial).
   - Its language surface is moderate: arithmetic and logical IF,
     computed GO TO, DO, blank COMMON, DATA with Hollerith, EXTERNAL
     function arguments, and FORMAT read at run time.
   - It exercises the parts of MCP I/O the others skip: binary disk
     scratch units, a SAVE tape with a REEL card, and REWIND.
   - It also has the largest single oracle: 8 chi-square tests whose
     every column is internally consistent.
   - Risk: it is the largest program (16 units).
2. **Kolmogorov (AD0665291).** One main program, the smallest surface
   apart from ASSIGN and assigned GO TO. Its input and printed output
   are now transcribed and checked, like CHITRAN's. But the CRT plot
   package is woven through it (GRF also writes the RANGE OVERFLOW
   lines into the printed output).
3. **BI-CHI (AD0663887).** One main program, sequence-numbered, good
   8-digit output. Its input and both runs are now transcribed and
   checked: every printed value of the tables is recomputed from the
   data. It is the largest deck, and it needs the plot package and a
   unit-5 IOD that is not printed.
4. **NECKLACE (LA-3115-MS).** Its data is transcribed, but the
   comparable output depends on four missing LASL library routines.
5. **HOTFLO (LA-3428-MS).** No printed output, 14 missing library
   routines, and `$` FORMAT literals outside C22-6751.

So: **compile CHITRAN first.** Before that, the compiler should pass
every C22-6751 example statement, R5's language-coverage oracle.
