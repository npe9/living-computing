# More real 7030 user programs, from the DTIC reports

Same files and the same discipline as `decks/fortran/README.md` (cards, map,
notes, ink, pins); checked by `tests/verify_fortran_decks.py`, which reads both
directories. They stand apart because `tests/check_fortran4_decks.py` pins the
five decks there. The reports are in `docs/dtic/`; which of them hold a listing
at all is ranked in `docs/dtic/README.md`.

**Everything run here ran on the functional emulator only, not yet on the
Bluespec model**, through reconstructions: `strap/fortran4`, `strap/strap2`,
`decks/fortran_lib` and the scaffold loader `tests/fortran4_job.py`.

| deck | cards | what | run against the printed output |
|---|---|---|---|
| `ad0685715_imscat` | 1200 | MITRE 1968, electromagnetic scattering: 14 FORTRAN units, 2 STRAP subprograms | 276 matrix values of 7 digits, M = 1 and 2, digit for digit; the final sums to 1E-5; M = 0 to its noise |
| `ad0642369_has` | 177 | NWL Dahlgren 1966, helicopter armament suppression: main program and HAS | the whole page, line for line |

    cd stretch/emu
    ./with_emu.sh check_dtic_has.py          # 0.19M instructions
    ./with_emu.sh check_dtic_imscat.py       # 44M instructions, half a minute
    ./with_emu.sh check_dtic_imscat.py --inject [NAME]

## `ad0685715_imscat`

DTIC AD0685715, "Numerical solution of electromagnetic scattering problems".

**Source.** Appendix II, PDF pp.74-101 (printed pp.66-93), no sequence numbers:
the main program, RDDATA, BESSEL, GENLGP, ADDPRC, PRTRIT, **VECMUL (STRAP)**,
PRINTM, GENBSL, **DUMP (STRAP)**, PRCSSM, CNDTNQ, NRMQMX, PRNQOT, CALENP, GENKR.
Every page was read at 300 dpi. 38 notes. This printer puts & for +, E often
loses its foot and looks like F, and ( like I. I and 1 were also told apart by
measuring the serifs of all of them (p.93 apart, which is askew): the one conflict
with the first reading was card 994, below.

**What the listing shows.**
- **Card 994 prints `RRI(K,I)`** for `RR1(K,I)`: a call of a function that is
  nowhere. The printed run cannot have come from that card. Kept as printed; the
  run's copy has RR1.
- **DOUBLE PRECISION**, D exponents and DABS (BESSEL, GENBSL). C22-6751 p.20 has
  three type statements only, so this compiler is a later release.
- `SUBTYPE,FORTRAN,LMAP,LSTRAP`: two list options on one card.
- ATAN2, not in C22-6751.
- PRINTM has two END cards. FORMAT 540 is never used.

**VECMUL and DUMP are the first STRAP subprograms of a user's FORTRAN job in the
repository.** They have the form of C22-6751's Appendix C: PUNREL, PUNFPC, ENTER,
PUNCDC, COMBLOCK, SLCRCOM, `B,0.0($15)`. There is no printed machine code. What
VECMUL says about STRAP II and the machine:
- **`(F10)DD(U),240.0X38` is exactly 240.** VECMUL multiplies it by NRANK and
  uses the product as a word address. `strap/strap2` makes one unit less, the
  address comes out wrong and the sums with it (injection `dd240`); with the
  exact word they are the report's. This settles `docs/fortran4_compiler.md` §5
  item 4, which had only Appendix C's `1.0X38` to go by.
- **`LMR`, Load Multiply Register**, N28-1081 p.12's "New Instruction", in use:
  `LMR(U),a` then `*+(N),b` or `*N+(N),b`. Run as LOAD FACTOR it gives the
  report's numbers.
- **`FZ(BU,1,8)` and `F1(BU,1,8)`**, in no list held. They clear and set bit 20
  of the SRD at RFGGF and IFGGF, its negative sign modifier (comment: "SET SIGN
  FOR ANSWER STORAGE"). Run as CM0000 and CM1111 they give the report's numbers.
  DERIVED from use.
- DUMP is `B,$MCP / ,$ABEOJ`: a dump by the bad stop, C22-6751 p.23.

**Data.** Not printed. `tests/check_dtic_imscat.py` rebuilds the cards from the
run's own first page and tables. One value is fitted: BETA/RHO, echoed as .794,
is .7943954.

**Printed output.** Appendix III, PDF pp.104-131, 28 pages: M = 0 to 3, each with
the Q matrices, the orthogonalized Q, the T matrices and the accumulated sums.
`ad0685715_imscat.output` holds the part read by eye, 93 lines: p.104, and tables
or parts of tables of pp.105, 111, 114, 118 and 131 (their `#PAGE` lines). Eight
glyphs are `?`. **The other 22 pages are not transcribed.** The report's pages are
paste-ups with retouched headings: they show "ORTHOGONALIZED Q-hat" where the
program's FORMAT has "ORTHOGANILIZED Q", and leave out Q3, Q4 and the CURRENT
SUMS.

**Findings of the run.**
1. The five changes the run's copy needs, each with its reason, are in the
   check's header.
2. **OPEN: zeros with large exponents.** For M = 2 and 3 the Q matrix has rows of
   zeros. They are divided by their own zero norm, products and sums raise their
   exponents (to +50 here), and in PRCSSM's last loops such a zero swallows every
   other term: T and the sums are zero. On the 7030 they were not. The numbers of
   the report come out if the divided row is set to plain zeros. The cause is
   not known. Candidates: the zero-divide correction of FORTRAN's own table of
   exits (C22-6751 p.23, not held), or the order of the compiled operations. A
   correction at every zero product (indicator ZM) is unlikely: it would leave one
   sign over whole rows, and the printed rows have mixed signs. The report's
   signed zeros (`-.000000E 00`) are the data for whoever takes this up; ours
   already differ from them in the first row of Q1 for M = 2.
3. This installation's F format prints `.794` and `.00`. NWL's runs print `0.757`
   (HAS) and `0.305` (CHITRAN), and `decks/fortran_lib` follows NWL.
4. M = 0 agrees to 3 to 6 digits only. The integrand at 180 degrees is a
   cancellation over sin(theta), and the last bits of the sine show.

**Next.** Transcribe pp.119-123 (M = 2: the orthogonalized Q and T), with the
signs of the zeros, and look for the operation order that gives them. Then double
precision in the compiler, to run cards 262-296 and 787-855 unchanged.

## `ad0642369_has`

DTIC AD0642369, NWL Technical Memorandum K-62/66, October 1966.

**Source.** Appendix E, PDF pp.24-30 (printed E-1 to E-7), 177 cards with the TYPE
card and the closing `T SUBTYPE,DATA`. 19 notes: 7 stray or faint cells, the rest
damaged glyphs. The READ's FORMAT ends in an F4.2 nothing uses.

**Data.** Only the card layout is printed (PDF p.19). The run echoes every input
but TOL, NAX and NAY; the check's header says what the two results allow.

**Output.** `ad0642369_has.output`, PDF p.20 (printed C-1), complete. The
emulator's page is the same, 25 lines. RUNNING TIME is compared up to its number.

**Not in the deck:** ERF, SETIT, INTVL. ERF is made from the library's FREQ. The
results have two figures, so this is a check of the program's flow and of its
FORMATs, not of ERF's digits.
