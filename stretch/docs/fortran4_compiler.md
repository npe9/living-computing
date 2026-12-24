# `strap/fortran4`: a host-side 7030 FORTRAN IV compiler

**RECONSTRUCTION.** No code, listing or generated object program of IBM's
7030 FORTRAN IV compiler is held. This is the executable specification that
the plan's R5 asks for before a 7030 program is written
(`reading_notes/fortran_bss_plan.md` §3 R5), as `strap/smac.py` and
`strap/strap2/` were for theirs. It is written in Python, reads FORTRAN IV
cards and writes STRAP II source.

What can be checked is behaviour, and that is what the tests check. Every
generated instruction is CHOSEN.

Everything measured here ran on the functional emulator (`emu/`) only. **None
of it has been run on the Bluespec model.**

## 1. Status, 2026-12-24

| what | result | command (in `emu/`) |
|---|---|---|
| language: C22-6751's example statements, run, 7 programs | all values and printed lines as worked by hand; 85,856 instructions | `./with_emu.sh check_fortran4_language.py` |
| five real decks (30 program units) | all compile; `strap2` gives no message; `strap_asm` gives the same words | `python3 ../tests/check_fortran4_decks.py` |
| CHITRAN (16 units) compiled, loaded, run on its cards and tape | 318 of the report's 350 lines exactly; the 32 others explained in §6 | `./with_emu.sh check_fortran4_chitran.py` |
| Kolmogorov | every line but §6's list | `./with_emu.sh check_fortran4_reports.py kolmogorov` |
| BI-CHI | the same | `./with_emu.sh check_fortran4_reports.py bichi` |
| NECKLACE | parameter block, 87 numbers to 7 digits; then stops (§7) | `./with_emu.sh check_fortran4_reports.py necklace` |

Run lengths: CHITRAN 2,769,681 instructions, Kolmogorov 903,034, BI-CHI
2,171,908, NECKLACE 284,794.

## 2. Phases

C22-6729 p.7 Fig. 1 names five boxes. There is one module for each. What
passes between them is text, one statement or macro to a line in
parenthesized prefix form (`sx.py`), and a phase reads nothing else.

| module | box | does |
|---|---|---|
| `syntax.py` | PH3 SYNTAX | cards to statements; expressions by p.6-7's hierarchy |
| `glean.py` | PH2-1 DATA GLEAN | names, types, mode checks, COMMON / EQUIVALENCE / DATA, the storage map, statement functions |
| `expand.py` | PH2-2 EXPANSION | statements to one-accumulator macros |
| `index.py` | PH2-3 INDEXING | subscripts to index registers; every operand gets an address |
| `smac1.py` | PH1 EXPANSION | macros to STRAP II |

`deck.py` splits the job deck and drives the chain. A `Unit` keeps each
phase's text as `.ph3 .ph21 .ph22 .ph23 .strap`. `assembly.py` is the STRAP
step. The names of the boxes are IBM's. What each one does with its text is
CHOSEN: SMAC II's language is not documented, and PH1 here is Python, not
SMAC I generators (§8).

## 3. Conventions followed from the sources

Read in the page images (C22-6751's printed page = its PDF page) unless
marked.

- Program deck: PUNREL, PUNFPC / ENTER, PUNCDC / COMBLOCK, SLCRCOM (pp.30-31,
  App. C pp.34-35).
- Transfer vector of A8 names from cell 1, its length in cell 0 (p.31).
- 16 words after it for the index registers, all saved on entry and restored
  on exit (pp.31-32).
- The call: `CNOP / LVI,$15,$+1.0 / B,name / VF,a1;VF,a2`, by the plan's R3a
  ruling (AD0642331 pp.58-59, as recorded there). Return `B,n.0($15)`; a
  function's value in `$L` (p.32).
- Fixed point: unnormalized, exponent 38, always, zero included (p.24).
- The fixed point product in double precision (p.24).
- Logical quantities in bit 59, set by CONNECT (p.24).
- Arrays by columns, forward (p.32).
- RETURN in a main program `B,$MCP / ,$EOJ`; STOP `,$ABEOJ` (pp.9, 18, 23;
  App. C p.35).
- A main program first calls the initializing routine (p.23). Its name,
  `FISIP*`, is from C28-6379 p.17's map, an inference from the name (plan
  R3b).
- An integer's right half-word is its value as a word address. App. C does
  it: `LV,$0,$L+0.32`.

## 4. CHOSEN

- **Constants.** Converted by the compiler to the nearest 48-bit fraction and
  written as octal words. STRAP II's `DD(N)` is not used: as `strap2` reads
  the guide, `1.0` comes out one unit low (§5).
- **`A=B`** is `L(U)` / `ST(U)`. The three flag bits (61-63) are lost, since
  LOAD zeroes them (Reference Manual printed p.88, as
  `decks/fortran_lib/bool.strap` quotes it), so an eighth character may
  change. That is what NWL's BOOL is for.
- **Real arithmetic**: normalized single precision, truncating (`+(N)`,
  `*(N)`, `/(N)`, `ST(U)`).
- **Truncation to an integer**: add a zero with exponent 48, normalize, add a
  zero with exponent 38; a zero result is replaced by the fixed point zero. A
  single add with exponent 38 leaves ten fraction bits. A shift brings in the
  accumulator's stale right half. The first version did each in turn, and
  CHITRAN lost observations to the second.
- **Comparison** by subtraction and the sign of the result, never COMPARE:
  COMPARE judges by exponent when they differ by more than 48. A comparison
  with a zero constant tests the other side alone.
- **Order of evaluation**: an operand that is not addressable first; `.AND.`
  and `.OR.` stop at the operand that decides.
- **DO**: the range runs once before the test. The index lives in storage.
- **Indexing**: nothing is kept in an index register between macros. A
  one-variable subscript is loaded straight from the integer. Any other, and
  a variable that may be negative (`I+3`), goes through the accumulator.
- **Exponents**: 1 to 8 constant in line by squaring; otherwise a call of
  `IPOWI`, `RPOWI` or `RPOWR`. These names are ours.
- **Input-output**: the calls of `decks/fortran_lib` (`IOWS IOWI IOWE`,
  `IORS IORI IORE`, `IOBWS ...`, `IOBRS ...`, `IOREW`), one per list item.
  PUNCH is `IOWS` with a2 the address of a fixed point -1. END FILE is
  `IOEOF`, BACKSPACE `IOBSP`, PAUSE `PAUSE`: names of ours, with no routine
  yet.
- **FORMAT**: kept as A8 text, as the library's scanner wants.
- **DATA**: a literal keeps its own form whatever the variable's type.
- **A fixed point argument of a built-in that wants floating point** is
  converted. Fig. 2 gives the mode, but the real compiler took `SQRT(N)`
  (AD0665291 card 346).
- **Labels**: a FORTRAN name is its own STRAP symbol; the compiler's have
  seven characters.
- **Passing END** without RETURN or STOP is a STOP.
- **Error messages** are ours. IBM's are not held.

## 5. Found on the way (for the owners of those files)

1. `strap2` Pass 2 raises TypeError at a CNOP that fills a half-word under
   PUNREL (`_punch_unit`: `cnop_b` records nothing in `printed`).
2. `strap2`'s punch stops ("no relocation bits reach") when a relocatable
   instruction card fills up at the rounding before a unit: the new card
   starts off a half-word.
3. `strap2`'s punch puts the last data of a named common on a card with
   loading base 0 when an SLC follows, as App. C's does: `Punch.slc` clears
   the region before the card goes out.

   `assembly.py` works around 1-3 in subclasses.
4. App. C (p.35) writes FORTRAN's integer one as `(F10)DD(U),1.0X38`.
   `strap2` makes that `04C0000000003FF0`, whose word address field is 0, not
   1, so App. C's own program would not work. This is evidence against
   `strap2`'s reading that `1.0` converts to one unit below 1.
5. `XW,,2` (p.31's and App. C's form) is count 2 in `strap2` and all zero in
   `strap_asm`. The compiler writes `XW,0,2`, on which they agree.

## 6. The printed outputs, and what differs

**CHITRAN.** 318 of 350 lines are the report's, character for character (a
`?` in the transcription matches anything). The rest:

- *10 lines, tests 1 and 4*: observations exactly on an interval's edge (11.4
  twice, 22.8) fall one interval lower in the report; two of the ten are the
  CHISQUARE sums. **Settled:** with the F input conversion of a test-side copy
  of `iocs_in.strap` ending in `D/(N)` and STORE ROUNDED instead of `/(N)`,
  every FREQUENCY cell of all eight tests is the report's. This confirms, in
  the program's own statements, what `tests/study_chitran_bin_edges.py`
  inferred on the host: IBM's input conversion rounded to nearest, and the
  arithmetic truncated. The library itself is not changed here.
- *22 lines* (26 with the rounded input): a last digit of CHI SQU CONTR or
  THEO FR, or CHISQUARE by less than 0.0005. The library's FREQ is Phi and
  NWL's was not (plan R3, finding 1).
- Four lines more are printed than the report shows, on two pages it leaves
  out (the transcription's notes).

**Kolmogorov and BI-CHI.** All lines but these, each pinned in
`check_fortran4_reports.py`:

- RANGE OVERFLOW (from GRF, a stub here), EOF ON $READER, and the running
  times.
- Kolmogorov's F(J) and the two columns computed from it, within 2.5E-6: FREQ
  again. U(J) agrees to all 11 decimals in both runs.
- A blank numeric field read on the 7030 as **minus** zero and prints
  `-.000000`; the library reads +0.
- ln(1.) is .43231173E-14 in the report, .53290705E-14 here.
- Kolmogorov's CRT headings: a comma where the listing has a period.
- BI-CHI's C2(15), never assigned: 9.99999999+614 in the report, and here the
  zero that the test-side loader put in unloaded storage.

**Needed of the library** for these runs, patched in the test's copy only:
under Fw.d with w = d+1 a positive value below 1 loses the 0 before its point
(Kolmogorov's F14.13 prints `.2510053769633`); `iocs_out.strap` fails loud.

## 7. What stops each deck

| deck | stand-ins used | stopped by |
|---|---|---|
| CHITRAN | initializing routine | nothing |
| Kolmogorov | GRF, CRTID, GRSI, SETIT (nothing done), MOVE, INTVL, RPOWI; SIN, COS (never reached) | nothing; plots and their messages are absent |
| BI-CHI | the same less RPOWI, and SEND | nothing; the same |
| NECKLACE | RPOWR and EXP (a series) | SORTB, at the first use of the power table; then SPLIN1, SPLIN2, MAXV. Also P scale factors, not in `iocs_fmt.strap`: FORMAT 10 is changed to E14.7 for the comparison |
| HOTFLO | not run | P scale factors, `$` literals in FORMAT, 14 LASL routines; no printed output to compare |

Library routines the compiler calls that `decks/fortran_lib` did not have on
this branch: `FISIP*`, `IPOWI`, `RPOWI`, `RPOWR`, `PAUSE`, `IOEOF`, `IOBSP`,
EXP, SIN, COS, TANH, and P scale factors in FORMAT.

## 8. The loader, and what is next

`tests/fortran4_job.py` stands in for BSS and MCP and is SCAFFOLD. It reads
the punched relocatable cards, lays the programs out from 33.0 with the
library above and the commons at the top, fills the transfer vectors, and
turns the MCP calls into stops. Cards, tape, disk arcs and printed lines are
core images. Its stand-in routines are marked and stay there.

Not done, in order:

1. Run the four checks on the Bluespec model.
2. Load a compiled job through `decks/bss_7030.strap` and MCP instead of the
   scaffold.
3. PH1 as SMAC I generators (`strap/smac.py`), then the phases as a 7030
   program (R5a-R5f).
4. PH2-3: DO indexes in index registers. Nothing depends on it but speed.

Known limits: transfers into a DO's range, and changes to its index inside
it, are not diagnosed; a zero with a large exponent added to a much smaller
number loses it, as the machine does (`FLOAT(0)` has exponent 38, so a number
below about 2**-58 added to it vanishes); a fixed point result of 2**38 or
more is not detected.
