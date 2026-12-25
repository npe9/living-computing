# The 7030 FORTRAN IV compiler as a 7030 program

**A RECONSTRUCTION, 2026-12**, from C22-6751 (May 1963, the language), C22-6729
p.7 Fig. 1 (the phases) and J28-6128 (SMAC I). Not IBM's code; none is known to
survive. It is the machine's own version of `strap/fortran4`, the host-side
executable specification (`fortran4_compiler.md`), and was written from it. So
agreement between the two shows that this program does what that one does. It is
no evidence about IBM's compiler.

Page numbers of C22-6751 are the host modules', which were read in the page images when
those were written; they were not read again for this. C22-6729 p.7 and C22-6728-1 p.240 were.

Everything here ran on the functional emulator (`emu/`) only. **None of it has
been run on the Bluespec model.**

## 1. Status, 2026-12-25

All five boxes of Fig. 1 run on the machine: source cards in, STRAP II source out.

| what | result | command (in `tests/`) |
|---|---|---|
| constants to words | 325 floating point, 43 fixed point, 18 alphameric | `python3 check_fortran4_7030_num.py` |
| PH3 SYNTAX | 78 program units, 4,375 cards; 83 statement forms; 72 wrong statements | `python3 check_fortran4_7030_ph3.py` |
| PH2-1 DATA GLEAN | the 78 units; 4 programs of other forms; 61 wrong programs | `..._ph21.py` |
| PH2-2 EXPANSION | the 78 units; 5 programs; 12 wrong programs | `..._ph22.py` |
| PH2-3 INDEXING | the 78 units; 6 programs | `..._ph23.py` |
| PH1's tables, the constant pool, labels, transfer vector, storage | the 78 units, 20,817 SMAC cards; 9 programs | `..._ph1.py` |
| the chain: cards, five phases, the 7030 SMAC, STRAP II source | CHITRAN's 16 units: the host compiler's 3,124 cards. With `ALL`, all 78 units the same | `../emu/with_emu.sh check_fortran4_7030_chain.py [ALL]` |
| the compiler's own source through the 7030 SMAC with its own macros | 7,726 cards to 17,070, as `strap/smac.py` gives them | `../emu/with_emu.sh check_fortran4_7030_smac.py` |
| the phases by `run_program.sh` (for the model) | one small subroutine | `../emu/with_emu.sh check_fortran4_7030_model.py` |
| as links of MCP's chain, under the reconstructed LPC | a small job and CHITRAN compile, load and print; a job with errors is given up with a line for each | `python3 check_fortran4_7030_lpc.py`; needs branch `stretch-emu-mcp` |

"The same" is record for record, or column for column of the cards. The 78 units are
C22-6751's example programs, the five decks of `decks/fortran`, and HAS and IMSCAT
of `decks/dtic` (IMSCAT with the changes `check_dtic_imscat.py` makes).

**In the LPC run STRAP is still a stub** (`emu/lpc_stub.strap`). It knows a source
program by the sum of its words and gives the cards the host STRAP II punched for it.
The sums are the host compiler's, so a program is found only if the 7030's source has
the same sum. That is weaker than the card-for-card comparison of the chain check.
Everything else in that run is a 7030 program: MCP, the LPC, the five phases with SMAC
in the last, BSS, the loader, the library. CHITRAN prints the report's lines as the
host-compiled job does (324 exactly, 26 off in a last digit by FREQ): 71.8 million
instructions for the job.

## 2. The files

| `decks/fortran4_7030_*.smac` | what |
|---|---|
| `macros` | 39 SMAC I generators of our own, for writing the rest |
| `lib` | in every phase: storage, atoms, lists, the text between phases, integers |
| `alone` / `link` | where a phase's input comes from and its output goes: core, for the tests, or TWS under MCP |
| `num` | constants to machine words (PH2-1's DATA, PH1's pool) |
| `ph3 ph21 ph22 ph23 ph1` | the phases |
| `smacgo` | FTNPH1 only: PH1's cards through the SMAC shell |

A phase is `lib` + `alone` or `link` + (`num`) + the phase, one assembly.
`tests/check_fortran4_7030_lib.py` puts them together.

**They are `.smac`, not `.strap`**: SMAC I source, STRAP II and macros mixed.
CHOSEN, because it shortens the source; no page says IBM wrote its compiler so. 9,200 cards of source make
19,800 STRAP cards, the resident part counted in each of the five phases. `strap/smac.py` expands them for the
checks; the 7030 SMAC gives the same cards.

## 3. Conventions (all CHOSEN)

- **Registers.** $1 and $2 are the macros' own. $3 to $6 pass arguments, and $3 the
  result. $7 to $12 and $14 belong to a procedure: MPROC saves X7-X15 on the stack with
  one TRANSMIT, and the common return brings them back. $13 is the stack, $15 the link.
  So procedures recurse, as the grammar and the expressions want.
- **A small integer n is the value n.0**, a word address, so that an index immediate
  holds it. Limit 131,071.
- **An atom** is a text kept once, found by a hash; two atoms are the same text if they
  have the same address. A word the program knows is an atom assembled in place, whose
  first half-word is its own address: `LV` and `KV` with its tag give and compare it. Its
  value may be the place that handles it, which makes each phase's dispatch table.
- **A list** is a count and a half-word to an item. Lists lie above HEAP, atoms below, so
  one compare tells them apart. A statement's lists are dropped when it has gone out.
- **The text between the phases** is the host's (`sx.py`), in IQS, a record to a line: its
  length in bits, the words to the next record, the characters. The host writes `%` and
  `#` in names of its own; the 7030's sets have neither (Reference Manual printed p.166),
  so they are `&` and `?` there, which FORTRAN has not.
- **PH3** works on characters one to a half-word, blanks out, each nH field replaced by its
  atom's address. A part of a statement is cut off by a zero.
- **PH2-1 and PH2-2 read their input twice.** PH2-1's tables and PH1's first cards are known
  last and go out first: the rest of the file is written higher up and joined.
- **Floating point constants** are converted exactly, in limbs of 24 bits, to the nearest
  48-bit fraction, as the host's are (`check_fortran4_7030_num.py`: 325 reals, 43 integers, 18 texts).
- **An error halts**, at the first one, with its code in ERRC and the card in ERCARD. Under
  the LPC it sets region bit 7.40 and prints `FORTRAN IV ERROR nnn AT CARD nnnnn`, the
  card counted from the program's first.

## 4. As links of MCP's chain

`docs/lpc.md` (branch `stretch-emu-mcp`) fixes the interface, and `link` follows its
section 3. The type areas are its names: FTNPH3, FTNPH21, FTNPH22, FTNPH23, FTNPH1. That
settles the storage plan: each phase is loaded whole, with nothing left in core from the
last. An overlay on a resident part is not needed.

LFORTRAN, LPASSONE and LPASSTWO are not names for the phases' own areas: C22-6728-1 p.240
lists them, with LSMACONE, as the four **generator libraries**, each with a table of contents,
used "to locate generators for expansion of FORTRAN and MACRO statements". Here only
PH1 has generators, and they are in FTNPH1's deck. PH2's expansions are code. Keeping PH1's
generators in LFORTRAN, and FTNPH1 fetching them, is not done.

- A text is one stream of words, 510 to an arc; the arc's count is of words (the LPC does
  not look inside). STRAP source has 51 cards to an arc.
- **FTNPH1 has the SMAC processor in it.** The LPC's list has no SMAC between FTNPH1 and
  STRAP, and Fig. 1 has SMAC I source enter PH1 EXPANSION. PH1's cards are staged 256 arcs up
  in the output's place. Then `decks/smac7030_shell.strap`, moved to 49501.0 with the 41
  generators of `strap/fortran4/ph1.smac` behind it, takes them 250 at a time. The build makes
  three changes in the shell's text: its origin and its two halts, which come back.
- Storage ends below 71,992, the chain's LIM. Cards: 210 to 440 a phase.
- Card numbers in the text start at 1 in each program, since the LPC cuts the deck.

## 5. Limits, each with its own halt

| code | |
|---|---|
| 201 | the output does not fit (alone), a record over 4,000 words or a head over 20 arcs (link) |
| 202 | atoms and nodes over 16,300 words |
| 203 | lists over 11,900 words |
| 205 | a quote not closed in the text between phases (its parentheses are not checked) |
| 206 | an integer over 131,071 where an index register holds it: a dimension, a subscript's constant, a DO's place. A FORTRAN constant itself may have p.5's eleven digits |
| 207 | a macro, class or operator the phase does not know |
| 209 | a table is full: 998 names, 60 commons, 200 EQUIVALENCE sets, 300 DATA lists, 300 FORMATs, 200 statement functions (31 if they need temporaries), 29 open DOs, 250 routines called, 698 constants or 1,400 words of them, 250 cells of statement functions and their dummies |
| 212 | a card over 63 columns |
| 230 | the SMAC shell stopped, or gave more cards than there is room for |

Nothing checks the stack's end (210 levels). BI-CHI's main program, 732 cards, is the largest
tried. It fits.

## 6. Error codes

The texts are the host's, and OURS: IBM's messages are not held. Page numbers are C22-6751's.

| code | | code | |
|---|---|---|---|
| 1 | a continuation card with no statement | 49 | a dimension of zero |
| 2 | columns 1-5 of a continuation card | 50 | ... is not dimensioned, and not a statement function |
| 3 | more than nine continuation cards | 51 | the array ... has no subscript here |
| 4 | statement number ... | 52 | the procedure ... is used as a variable |
| 5 | an alphameric field runs past | 53 | a minus sign before |
| 6 | parentheses do not balance | 54 | ... joins quantities that |
| 7 | cannot read (a character) | 55 | a fixed point quantity has a floating |
| 8 | the name ... more than six | 56 | mixed expression |
| 9 | ... where ... is needed | 57 | mixed relation |
| 10 | ... after an expression | 58 | ... needs logical quantities |
| 11 | two operators in sequence | 59 | ... dimensions and ... subscripts |
| 12 | a fixed point constant has more than 11 | 60 | a subscript of ... is not fixed point |
| 13 | ... where a quantity is needed | 61 | ... is defined with ... arguments |
| 14 | cannot read the list item | 62 | an argument of ... wrong type (p.16) |
| 15 | cannot read the indexing | 63 | ... has ... arguments (p.15 Fig. 2) |
| 16 | only variables may be listed (p.10): an expression | 64 | an argument of ... wrong type (p.15 Fig. 2) |
| 17 | a DO parameter must be | 65 | ... is a variable and has no DIMENSION |
| 18 | an input-output unit must be a constant | 66 | the subprogram ... in no EXTERNAL |
| 19 | a format must be | 67 | a logical and an arithmetic quantity |
| 20 | cannot read the declaration | 68 | ... must be a non-subscripted |
| 21 | more than three dimensions | 69 | only variables may be listed (p.10): a function |
| 22 | cannot read the name | 70 | the format ... is not an array |
| 23 | a logical IF may not hold | 71 | the left side is not a variable |
| 24 | cannot read the DO statement | 72 | an arithmetic IF needs |
| 25 | a FUNCTION has at least | 73 | IF needs a logical |
| 26 | a DIMENSION entry has no subscripts | 74 | ... is not a subroutine |
| 27 | cannot read the FREQUENCY | 75 | ... in COMMON has a variable dimension |
| 28 | not a statement of C22-6751 | 76 | the dummy argument ... is in an EQUIVALENCE |
| 29 | cannot read the COMMON | 77 | the EQUIVALENCE of ... contradicts |
| 30 | cannot read the EQUIVALENCE statement | 78 | an EQUIVALENCE joins two COMMON |
| 31 | cannot read the EQUIVALENCE entry | 79 | an EQUIVALENCE extends |
| 32 | an EQUIVALENCE set has one entry | 80 | ... has n dimensions |
| 33 | cannot read the DATA statement | 81 | DATA in blank COMMON |
| 34 | a DATA list has no data | 82 | the array ... is not subscripted in a DATA |
| 35 | a DATA literal must be a constant | 83 | DATA for ..., which is not |
| 36 | cannot read the GO TO or ASSIGN | 84 | ... in a DATA list is not a constant |
| 40 | a statement after END | 85 | fixed point constant ... 2**38 |
| 41 | ... is not the first statement | 86 | floating point constant out of range |
| 42 | a dummy argument is named twice | 90 | statement number ... is not defined |
| 43 | the dummy argument ... is in COMMON | 91 | FORMAT ... is not defined |
| 44 | ... is in COMMON twice | 92 | the index ... is already in use |
| 45 | the program has no END | 93 | a FORMAT without a statement number |
| 46 | a BLOCK DATA program holds | 94 | statement number ... is defined twice |
| 47 | ... is dimensioned twice | 95 | the range of DO ... has no end |
| 48 | the variable dimension |  |  |

"mixed expression" and the like stand for the host's longer texts. Where a statement has two
errors the two compilers may name different ones.

## 7. Found on the way

- **Fixed in the host**: a GO TO or ASSIGN it could not read (`GO TO 5X`) recursed until
  Python stopped it. It is now an error (code 36).
- **Open in the host, and copied here**: DATA for a dummy argument is taken without a word, and
  makes the dummy a variable of the program (`glean.py` data_names).
- STRAP's `(IQS=)DD(BU,64,8), TEXT=` compiles the blank after the comma. The macros write none.
- A branch on a bit takes only one bit of index register in its second address (`BB,X,Y($15)`
  loses it; `strap2_7030_pass2.md` has the finding); so does a branch on an indicator. A leaf's
  conditional return therefore goes by way of `RET15`.
- LVI and the other index immediates hold a half-word address: `.8` has to come from storage.

## 8. Not done, in order

1. The Bluespec model: `check_fortran4_7030_model.py` first.
2. The 7030 STRAP II in the stub's place under the LPC. Then a FORTRAN job is compiled with
   nothing of the host's in it. Its relocatable cards are on branch `stretch-strap2-pass2`.
3. Assembling these sources with the 7030 STRAP II, which would make the compiler wholly the
   machine's own work.
4. The listing of the source program, and errors past the first.
