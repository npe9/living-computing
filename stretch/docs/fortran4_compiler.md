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
| language: C22-6751's example statements, run, 8 programs | all values and printed lines as worked by hand; 131,128 instructions | `./with_emu.sh check_fortran4_language.py` |
| five real decks (30 program units) | all compile; `strap2` gives no message; `strap_asm` gives the same words | `python3 ../tests/check_fortran4_decks.py` |
| CHITRAN (16 units) compiled, loaded, run on its cards and tape | 324 of the report's 350 lines exactly, every FREQUENCY cell among them; the 26 others explained in §6 | `./with_emu.sh check_fortran4_chitran.py` |
| CHITRAN loaded by `decks/bss_7030.strap` and MCP's own loader instead of the scaffold | the same printed lines | `./with_emu.sh check_fortran4_bss.py` |
| PH1 as SMAC I generators, on the 7030 SMAC, for all five decks and the example programs | every card as `smac1.py` writes it | `./with_emu.sh check_fortran4_smac.py` |
| Kolmogorov | every line but §6's list | `./with_emu.sh check_fortran4_reports.py kolmogorov` |
| BI-CHI | the same | `./with_emu.sh check_fortran4_reports.py bichi` |
| NECKLACE | every line to the end of the parameter block; then stops (§7) | `./with_emu.sh check_fortran4_reports.py necklace` |

Run lengths: CHITRAN 2,785,896 instructions, Kolmogorov 905,000, BI-CHI
2,193,355, NECKLACE 286,492.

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
CHOSEN: SMAC II's language is not documented.

PH1 exists twice. `smac1.py` is the reference and does the work.
`ph1.smac` is the same expansion as 41 SMAC I generators in J28-6128's
Generator Language, and `smacgen.py` writes the SMAC I statements for them, one
for each macro. `strap/smac.py` and the 7030 SMAC both turn those statements into
`smac1.py`'s STRAP, card for card (comments left out). Still in Python: the
tables (constants, labels, transfer vector, storage), whose cards pass through
SMAC as they stand.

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
- A main program first calls the initializing routine (p.23); its RETURN is
  the good stop and STOP the bad one (pp.9, 18, 23). These are the library's
  `FISIP`, `FIRET` and `FISTP` (`decks/fortran_lib/README.md`).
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
  the library's `XPII`, `XPRI` or `XPRR`.
- **Input-output**: the library's calls, one per list item: `IOWS IOWI IOWE`,
  `IORS IORI IORE`, `IOBWS ...`, `IOBRS ...`, `IOREW`, `IOEFL`, `IOBSP`. a2 of
  the first is 0 for READ f and PRINT f, 1.0 for PUNCH f, else the unit.
- **PAUSE** is `B,$MCP / ,$HOLD` in line, so that the console shows the
  statement's address (`stop.strap`'s header gives the reason).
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

1. Three faults of `strap/strap2`'s relocatable punch, **fixed 2026-12-24**
   (`check_strap2_punch.py` R22-R24): a TypeError at a CNOP that fills a
   half-word under PUNREL; a refusal when a relocatable instruction card fills
   up at the rounding before a unit; the loading base lost when an SLC follows
   a named common's data. The images and punched cards of all 921 decks in
   `decks/` are unchanged by the fixes.
2. App. C (p.35) writes the fixed point one as `(F10)DD(U),1.0X38`. How it
   bears on STRAP II's `1.0`: `NEXT.md`, "DD(N) 1.0 IS 1 - 2^-48". It decides
   nothing.
3. `XW,,2` (p.31's and App. C's form) is count 2 in `strap2` and all zero in
   `strap_asm`. The compiler writes `XW,0,2`, on which they agree.

4. `decks/bss_7030.strap` lost the name that lies across two data cards when
   a transfer vector has more than eleven, **fixed 2026-12-24**
   (`check_fortran4_bss.py`).

## 6. The printed outputs, and what differs

**CHITRAN.** 324 of 350 lines are the report's, character for character (a
`?` in the transcription matches anything). The rest:

- *26 lines*: a last digit of CHI SQU CONTR or THEO FR, or CHISQUARE by less
  than 0.0005. The library's FREQ is Phi and NWL's was not (plan R3,
  finding 1).
- Four lines more are printed than the report shows, on two pages it leaves
  out (the transcription's notes), and the library's `EOF ON $READER` at the
  end.

Every FREQUENCY cell of the eight tests agrees. Before the library's input
conversion rounded to nearest, ten lines of tests 1 and 4 had an observation
on an interval's edge one interval off.

**Kolmogorov, BI-CHI.** All lines but these, each pinned by its count in
`check_fortran4_reports.py`:

| cause | Kolmogorov | BI-CHI |
|---|---|---|
| RANGE OVERFLOW, from GRF, a stub here | 18 | 11 |
| the running times | 1 | 2 |
| FREQ: F(J) and two columns from it, within 2.5E-6 | 36 | |
| ln(1.): .43231173E-14 there, .53290705E-14 here | 1 | |
| a comma where the listing has a period | 8 | |
| `EOF ON $READER`, which the report does not show | 1 | agrees |
| C2(15), never assigned: 9.99999999+614 there, zero here | | 2 |

U(J) agrees to all 11 decimals in both of Kolmogorov's runs.

## 7. What stops each deck

| deck | stand-ins used | stopped by |
|---|---|---|
| CHITRAN | none | nothing |
| Kolmogorov | GRF, CRTID, GRSI, SETIT (nothing done), MOVE, INTVL | nothing; plots and their messages are absent |
| BI-CHI | the same, and SEND | nothing; the same |
| NECKLACE | none reached before the stop | SORTB, at the first use of the power table; then SPLIN1, SPLIN2, MAXV: LASL's, not held |
| HOTFLO | not run | 14 LASL routines; no printed output to compare |

The library has every routine the compiler calls. It is used as it stands;
the only switch set is `IOBLZ`, for NECKLACE.

## 8. The loader, and what is next

There are two ways to load.

`tests/check_fortran4_bss.py` takes the real path: CHITRAN's punched cards and
the library's go through the reconstructed BSS processor, then MCP's own loader
and resume load (IBM's code) load the job from the table BSS leaves. Around
them the disk is core images, `$FETCH` is a stub, and the job's own MCP calls
stop it. The library is cut into seven decks (CHOSEN).

`tests/fortran4_job.py` stands in for both and is SCAFFOLD. It reads
the punched relocatable cards, lays the programs out from 33.0 with the
library above and the commons at the top, fills the transfer vectors, and
turns the MCP calls into stops. Cards, tape, disk arcs and printed lines are
core images.

Not done, in order:

1. Run the four checks on the Bluespec model.
2. ~~A compiled job under MCP from its TYPE card, with MCP's own `$FETCH`, disk
   and input-output in place of the stubs.~~ Done 2026-12-24 on the emulator,
   the compile step on the host: `docs/fortran_jobs.md`.
3. ~~The phases as a 7030 program (R5a-R5f).~~ Done 2026-12-25 on the emulator:
   `fortran4_7030.md`.
4. PH2-3: DO indexes in index registers. Nothing depends on it but speed.

Found by the 7030 version, open: DATA for a dummy argument is taken without a
word, and makes the dummy a variable of the program.

Known limits: transfers into a DO's range, and changes to its index inside
it, are not diagnosed; a zero with a large exponent added to a much smaller
number loses it, as the machine does (`FLOAT(0)` has exponent 38, so a number
below about 2**-58 added to it vanishes); a fixed point result of 2**38 or
more is not detected.
