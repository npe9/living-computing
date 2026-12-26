# The 7030 STRAP II's Pass 2

`decks/strap2_7030_pass2.strap` is section A2 and section 2 of C22-6729 p.174
(SCSTRAP2, which overlays Pass 1's sections A1 and 1). It is a RECONSTRUCTION:
no code of IBM's Pass 2 survives. This file records its conventions, as
`strap2_7030.md` does for Pass 1. Page numbers are C22-6729's unless another
document is named. "Host" is `strap/strap2/`, the executable specification.

Everything here has been run on the emulator (`stretch/emu`). On the Bluespec model
the listing check has run (2026-12-26), and what `bluespec_runs_2026-12-24.md` lists.

## The join

`strap/strap2/join7030.py` puts `strap2_7030_pass2.strap` into
`strap2_7030.strap`, after Pass 1's cells and before the operation tables at
their fixed origin. Run by itself it writes the whole deck. CHOSEN: both passes
are in core at once, where p.174 has SCSTRAP2 overlay sections A1 and 1. The
joined program ends at word 55410 octal, below the tables at 77570.

- `STRAP2` (`SIC, S2LK; B, STRAP2`) is a whole assembly: PASS1, UITER, Pass 2a,
  UITER, Pass 2b. The caller sets PASS1's areas (`strap2_7030.md`, "The interface
  at the end of Pass 1") and CDST and CDLIM, the card file's.
- VALUE, ERR and SYMCB are in sections 0 and A0 of the first file, "common to both
  passes" (p.174). Pass 1 calls VALUE for a dds field and for MULTI's Box 13.
- UITER passes by $00, whose two data are Pass 2's counters: VALUE has those in
  VABSC and VSYMC (CHOSEN).
- The binary stream holds one unit's records (OSBUF, 1,000 words, CHOSEN). The
  cell OSKP keeps every unit's, for the tests that compare phase by phase.

`tests/check_strap2_7030_join.py` runs the whole program.
`tests/check_strap2_7030_p2_*.py` run the same program from UITER on, over the
HOST's Pass 1 written out in the 7030's form (the library's header lists the
fields that differ), so that a fault is found in its phase.

## The disk

Read in the ink 2026-12-24: pp.8-12, 89-91 (INTOUT, chart IO), 138 and 143
(INTIN). COMREC says where each file is, as pp.9-10 lay it out.

- **DSKIO is a stand-in for MCP** (CHOSEN) except under MCP ("Under MCP" below), where
  $LOC, $RD or $W and $WAIT do its work: it drives channel 0 itself with LOCATE,
  READ or WRITE, and COPY CONTROL WORD (Reference Manual pp.157-162). IBM's STRAP
  II asked MCP, and went on while the disk worked. Here each operation is complete
  before the next step, so the interrupt counters of the charts have nothing to
  do. A status of program check, unit check or end exception halts 22. Arc numbers
  are absolute (COMREC's are relative).
- **The unit files.** Three buffers A, B and C lie one after another. INTOUT writes
  each as it is filled and flags bit 25 of the last control word in it. A unit may
  lie across two buffers. When C has no room the next unit starts in A. "A unit
  occupies the same area each time it is in memory" (p.12), so the addresses that
  a DD, a DR or a PUNID keeps in its own unit still hold. Pass 2a reads COMREC word
  11's file and writes word 12's, and Pass 2b reads that one.
  - CHOSEN: C must have 1,200 words left (IBROOM), where IBM's Box 4 asks for ten
    and has IOFULL move a unit that runs out. So no unit is ever moved, and
    IOFULL is not written. A unit longer than a buffer halts 18.
  - CHOSEN: a buffer is 8 arcs (IBSAR), and a file goes toward arc zero a buffer
    at a time (Fig. 2 draws the direction only).
  - CHOSEN: an arc of 0 in COMREC word 11 keeps the units in core, as before.
- **The input** (word 8, unit 11) and **the binary cards** (word 10, unit 11) are arcs
  with p.10's index word, a dummy word and the records. 51 IQS cards of ten words,
  or 34 binary cards of fifteen, fill an arc exactly. CHOSEN: the input has the
  output's format, since p.9 gives none; the binary arcs follow one another, and the
  listing's are a file of their own (p.11's "sandwiched" files are not made).
- NOT WRITTEN: the overlay (SCSTRAP2 over sections A1 and 1). It is not needed for
  room: the program, the tables, the buffers and the symbol table of its own
  source take 72,116 words of 98,304.

## Self-hosting

`python3 check_strap2_7030_disk.py SELF`, on the emulator:

1. The program, assembled by the host, assembles its own source (16,951 cards with
   the test's driver, comment cards left out as in every deck; 422M instructions). It
   punches 1,147 cards, equal in every column to the host STRAP II's.
2. Read back by the card format, those cards hold the 23,425 words of the program that
   made them.
3. The program loaded from its own cards assembles five sample decks to the host's
   cards, p.48's among them against IBM's printed code, and
4. its own source again, to the same cards.

Self-hosting shows that the program is consistent with the host it was written
from. It is not evidence about IBM's STRAP II. The loading is done by the test
(`check_strap2_punch.py`'s `decode_and_load`), not by a 7030 loader.

## Relocation

Read in the ink 2026-12-25: pp.183-188 (Figs. 17-19); N28-1081 pages 2-3 as
`strap2/punch.py` cites them.

- **PUNREL mode** is settled in Pass 1 (RELM, p.186's bit Punrel). CHOSEN: it holds
  when PUNREL comes before any statement that takes a location; the counter then
  starts at 0 (p.33). PUNREL after absolute output halts 210.
- **A symbol** (p.185): Zstcom and Zstcon say what it is relative to, set by Pass 2a
  from the common an SLCRCOM opened, or for a COMBLOCK its own number (p.186).
  Zst35 and Zst36 settle whether a SYN depends on the location counter. CHOSEN: the
  bit after them says that it stands for more than one such symbol.
- **VALUE** counts the location counter dependent symbols of an expression, and
  gives the region of the last (Fig. 18's Sincom and Sinua).
- **INSERT** (NRELF) puts the region into Zicomm (Fig. 17): the first half for the
  first address, the second for a second address or a refill field. More than one
  such symbol is message 123. CHOSEN, on the host too since 2026-12-25: the field is
  then not relocated, since the page does not say what VALUE returned.
- **Errors** (p.178's texts; CHOSEN, when each is given): 141 a COMBLOCK without a
  name, which goes out with a blank one, as an ENTER does ("an error message is given,
  and the address field is still encoded", p.186); 142 an SLCRCOM of what is no
  common, which is then blank common.
- **Cards** (pp.187-188): relocatable data and instruction cards, the FORTRAN program,
  common definition and branch cards, the special origin card. The relocation bits
  are as MCP's own loader reads them (printed p.325 ll.5-33). CHOSEN, the host's: a
  unit's rounding is left behind when it starts an instruction card; an SLC leaves
  a common; END punches no branch card.
- The names of ENTER and COMBLOCK come from the dictionary, as an IOD's.

The acceptance is the compiler's text: `python3 check_strap2_7030_join.py FORTRAN` puts
the STRAP II text of every program unit `strap/fortran4` compiles from
`decks/fortran` (CHITRAN's 16, BI-CHI, KOLMOGOROV and the rest: 25 units) through the 7030
STRAP II, files on the disk. All 25 decks of cards are the host's, column for column
(14,206 statements, 916 cards, 113M instructions).

## Under MCP

A source deck goes in as a job (`TYPE,COMPILE,STRAP` or `TYPE,COMPILGO,STRAP`), and the
7030 STRAP II assembles it under IBM's MCP. For COMPILGO, MCP then loads the program from
the disk and runs it. Nothing of the job is assembled on the host. On the emulator only
(MCP itself is IBM's March 1963 listing); **not yet run on the Bluespec model**.

    cd emu
    ./strap_job.py jobs/hello.strap             # COMPILGO: the listing, the deck, the run
    ./strap_job.py jobs/hello.strap --compile   # COMPILE only
    ./check_strap_job.py                        # and ./check_strap_job.py SELF

`emu/strap2_mcp.strap` is the MCP side, put after Pass 2 by `strap/strap2/join7030.py`;
`emu/scstrap0.strap` the bootstrap; `emu/strap_job.py` makes the type areas and the job.
All are RECONSTRUCTIONS. Pages read in the ink 2026-12-25: C22-6729 pp.7-11, 147-148,
174, 208; C22-6728-1 pp.208-209, 233; C22-6678-1 pp.8, 19-22. The MCP listing's
pp.384-397 are cited from the transcribed decks.

| step | what says so |
|---|---|
| MCP fetches PC and the TYPE card's third field, PCSTRAP | listing p.395 ll.47-49 |
| PCSTRAP: a card naming SCSTRAP0; LIM,000042,(upper limit); IOD,TRACK, number 1 | C22-6729 p.208 |
| SCSTRAP0 is a binary deck, which MCP loads; SCSTRAP1 is a LOAD area, a deck already loaded and written down as it lay in core | C22-6729 p.208; C22-6728-1 p.233 |
| the bootstrap fetches SCSTRAP1 ($FETCH) and enters it | CHOSEN: p.174 gives the bootstrap no contents |
| $FECRG brings the communication region, which is COMREC; $CHEX gives TWS's exits | C22-6728-1 pp.208-209 |
| the first link takes its input from the System Input, and must itself see the last card | the same, p.208 |
| for compile and go the binary goes on the disk from relative arc 0; the listing, and the deck if the punch option is on, to the System Output | C22-6729 p.9 |
| 7.41-7.43 say what was wrong; for COMPILGO 7.41 or 7.42 turn the reject bit on | C22-6729 p.8 |
| word 7 the arcs of the compiled program; $STRG; $EOJ | C22-6728-1 p.209 |
| MCP reads the program from TWS, 34 cards an arc after two words, from the second card: so the deck there begins with TYPE,GO | listing p.397 l.16, p.387 ll.22-27 |

CHOSEN, each at its place in `strap2_mcp.strap` (S1-S7):

- **No overlay.** p.174 has SCSTRAP2, sections A2 and 2, lie over A1 and 1. Both are in
  SCSTRAP1 here. The whole ends at word 56005 octal, and with the tables, the buffers and
  the symbol table's room it stays below BSS's upper limit, 214471.
- **The files on TWS**, N arcs (N is region word 1): the binary from 0, the listing from
  N/16, the unit files from 7N/8 and 5N/8 downward, the name file from N - 1 downward.
  Nothing checks that one does not reach another.
- **The listing and the punched deck are copied out at the end**, since the bounds in the
  listing and the LIM card in the deck are known only then.
- **The last card** is the first whose statement begins with END or FEND. An END after a
  semicolon is not seen in time.
- **The comma.** C22-6678-1 App. F punches it 4-8, but MCP reads 0-3-8 on its own cards
  (`strap/iocd.py`, OPEN there). A source card's comma is 4-8, and 0-3-8 the apostrophe; on
  a card with B in column 1, 0-3-8 is a comma too. The TYPE, LIM, IOD and REEL cards made
  here have 0-3-8.
- A halt prints `STRAP II STOPPED, CODE n`, rejects the job and leaves by $EOJ.
- 44 lines a page, as p.48 has. SEM does not keep a message from 7.43.

STRAP II as a later link of a chain: COMREC's words are then the
pre-processor's and are left alone. `emu/check_no_host.py` runs it so, after the FORTRAN
phases (`docs/lpc.md`). NOT DONE: the TYPE card's
options NRL and SEQ, and PUNREL decks as a COMPILGO job (they need BSS as the next link).

Measured 2026-12-25, on the emulator:

| run | result |
|---|---|
| `check_strap_job.py` | `hello.strap`, `copy.strap` with its data after the source, and a deck with an IOD,DISK: assembled, loaded and run; the listing and the cards off MCP's output reel are the host's; the punched deck runs as the GO job it is; COMPILE, NOLIST and NOPUNCH; a deck with an undefined or doubly defined symbol or an illegal op is not run, and the next job is; C22-6678-1 p.48 as a COMPILE job, IBM's 67 printed rows |
| `check_strap_job.py SELF` | STRAP II assembles its own source, 17,262 cards, as a COMPILE job: 1,164 binary cards, which hold the 23,741 words of SCSTRAP1 that made them; 494M instructions |

SELF shows consistency, not that IBM's would do the same.

## Messages

MSG gives the number to ERRPUT (pp.37-38): one list for both passes, by the
unit's number, which Pass 2 counts in UNITC as Pass 1 does. MSG1T gives a
message once for a unit, since 2a and 2b meet an expression twice.

## The listing

Read in the ink 2026-12-25: pp.8-12, 88, 160-172; C28-6129 printed pp.18-21;
N28-1081 App. E; C22-6678-1 pp.20, 48. The host's `strap2/listing.py` has its own
citations, and is followed line by line.

- **GNLOAD** (p.88, Pass 1) writes every name with its length and check digit to the
  name file, and **NAMEIN** (pp.160-161) reads it back in Pass 2b, message 14 if the
  check digits differ. CHOSEN: one buffer of an arc; the file goes from COMREC word
  13's arc toward zero (Fig. 2 draws the direction).
- **OEDIT and OPLIST** make 17-word lines for $SPR (C22-6678-1 p.20): the carriage
  control, 132 A8 characters, three of padding. They go into arcs of p.10's form,
  thirty a time, from COMREC word 9's arc; at the end word 9 is put in word 8 with
  the last arc (p.11). CHOSEN: with LSLIM set, into core instead, for a machine
  without a disk.
- A page has COMREC 9.32-9.39 lines, and each new page a heading.
- The two bounds stand at the listing's head, but are known at its end: CHOSEN, the
  lines are filled in then.
- **NUNDSY** (pp.170-172) gives message 131 for a legal multiple, and lists the
  undefined, the unused (not under SPNUS), the multiply and the circularly defined,
  and under PRNTALL every symbol. CHOSEN: an address prints without a sign.
- **ERRPRT** (p.39) prints the messages in the order of page and line. Its texts are
  `strap2/errtab.py`'s; `strap2/errtab7030.py` writes the table into the deck.
- **An EXT** has no location. The location and the bits extracted stand on the
  line of the statement they came from: MCP listing p.265, lines 7-8, read in the ink.
  Corrected on the host too: it printed them on the EXT's line.
- The time clock and the seconds print as blank and zero. OPEN: OEDIT's own print
  positions; these are measured from the three printed pages.
- Only the 1961 form (Fig. 3's and p.48's) is written, not App. E's heading of 1963,
  its lower bound or its NULL.

IBM's own printed lines, from the 7030's program (`check_strap2_7030_listing.py`): the
67 rows of C22-6678-1 p.48, the 24 of C28-6129 Fig. 3 and the 25 of App. E, every field
of them, and the lines each page stars. A list of all symbols, the flags, and the
messages have no printed example; there the check is against the host only.

## VALUE (step 5)

Read in the ink 2026-12-24: chart RD p.54 and pp.55-60, 135-137, 32-36, 175.

- **Linkage** p.55's: `LVI,15,$+2; B,VALUE; B,fix-up; normal`. Valinx locates
  the expression and is left after its g.p. chain. The output is Fig. 9's.
- **CHOSEN: VALUE recurses.** IBM's VALUE, meeting a symbol not yet complete,
  took the break return and UITER worked on that symbol through its table Utab
  (p.135). How Utab is popped is not described. This VALUE evaluates the symbol
  from its own definition where it meets it, as the host does. It takes the
  break return once, at the end, if some part had no value. There is no Vrtrn,
  Vpunt or Vcb bit.
- **The push list** (Fig. 10) has a uniform heading of twelve words. CHOSEN:
  the B and I values in it are integers, where Fig. 10 has normalized floating
  point, so `*` and `/` truncate as the host's do.
- **Sindds** holds the function address of the last datum's symbol. The dds
  itself is in VODDS. **Sindim** holds the symbol whose dimensions a SYN is to
  carry.
- **CHOSEN: a SYN carrying dimensions** (C28-6129 printed p.40) gets the other
  symbol's ZDIMX and ZDIMN, and the length of its element in ZFLM. The host keeps
  this outside the table (`syn_dims`).
- A value over 24 bits loses its high-order bits. `mcp_bootstrap_p226.strap` has
  one, an address past the end of storage.

## UITER and Pass 2a

- **UITER** (chart GB p.136) walks the vles and values each symbol. Since VALUE
  does the recursion, Boxes 16-36 (the dds of a symbol, Kamms) have nothing of
  their own to do: a symbol's dds is worked out where it is used (VSYMD).
  CHOSEN: names (ID S) and special symbols (ID Y) are walked together in the
  order made; ANEXT looks for one ID.
- **Undefined symbols** get the next full word above the highest high-low
  candidate, in the order met (p.205, C28-6129 p.20), in the second UITER.
- **A unit and its symbol.** p.33 says only that the location of the function "is
  computed and saved". CHOSEN, from p.13 and p.127: every name on a unit has a
  vle of its own, made in the order of the units, so the next vle of ID S is the
  next named unit's. The corpus runs below depend on it.
- **The `$` entry** (Box 13) is two cells, VABSC and VSYMC. CHOSEN.
- **Counters are stored before DECODE**, where chart FB has them after (Box 14F).
  CHOSEN, the host's: a statement can then refer to its own label in Pass 2a.
- **High-low candidates** are vles of ID H as Fig. 22 draws them (the host keeps a
  list): the start, each SLC, END, and the counter at the end of the file.
- **A DD or DR of unknown length** (14J) makes a special symbol. Its vle names a vle
  of ID D that holds the expression (or a DR's expressions), with the count
  of fields, or the field length, as the multiplier ZFLM.

## DECODE and INSERT (step 6)

- All of a unit's fields are evaluated before the first is inserted. CHOSEN: the
  convention dds may be the first field's symbol's.
- **Zifall** follows p.140: on, a unit is finished, and Pass 2b does not decode it
  again. CHOSEN: Pass 2a does not test it (Box 1), because MAIN leaves it on in
  a unit with no address field, whose dds is still to be put in. A unit not complete in Pass 2a keeps its skeleton. A message from DECODE
  or INSERT waits until the unit is complete or it is Pass 2b.
- An ambiguous op is settled in Pass 2a even if its values are not known: its
  op index and skeleton go into the unit.
- **A bare immediate op is (BU,24,8)**, p.140 Box 5 rule 3.
- INSERT's 27 routines are those of the generated tables' FILL_ROUTINES; ITAB
  turns their PROVISIONAL numbers into addresses.
- NOT WRITTEN, by the host or here: INSERT's messages 114-118 and 120, and
  DECODE's 89, 90, 92, 93, 97-99 and 130.

## Pass 2b

- The unit's location is the Pass 2a setting. CHOSEN: Boxes 27-28 compare nothing,
  so message 6 is not given (the host's reading; the gap a rounding leaves is
  where the two settings differ).
- **The binary stream**, CHOSEN: each unit leaves a record in core (location,
  kind, length in bits, the unit, the bits). The punch and the listing are to
  read it. Its form is in the deck beside OBEGN.
- A gap before an instruction is filled with zeros to a half word and then NOPs.
- **Numeric DDs** are converted from MQDD's own Fig. 26 entries (Pass 1's layout,
  not the host's), in the modes N, U, B, BU, D and DU, with Fn, S, X and g.p.s.
- **A DDI** (DECODE Boxes 16-17; C28-6129 pp.16-17) is converted by OUTPUT's own
  routine as (BU,24), and its value goes into the symbol.
  CHOSEN, where the pages are silent: a floating mode ("not acceptable") or a dds
  not known yet is message 132, CANNOT EVALUATE DDI, and the value zero; a negative
  datum is a negative value; of an alphabetic datum the last 24 bits are kept.
- An EXT's second unit is compiled at location zero, and the piece is taken from
  its first word.
- **An EXT whose count is not known in Pass 2a** (p.146 Boxes 8, 10-11) makes a
  special symbol as a DD does. CHOSEN: for J - I + 1, two of them, one on the other,
  I's with the multiplier negative (ZFLM's top bit).
- CHOSEN, the errors of an EXT (p.177's texts): 106 fewer than two parameters, 98 I or
  COUNT negative, 99 COUNT over 64 or a last bit past the second word. The statement
  then extracts nothing. COUNT rules when all three are given.
- CHOSEN: a negative dimension of a DR, and a negative SLC, are complemented, message
  90. A dimension counts as its magnitude in Pass 2a too.

## The binary cards

Charts OP p.149, OS p.152 and OV p.155 were read in the ink; `strap2/punch.py`,
with its own page citations and CHOSENs, is followed card by card.

- CHOSEN: a punched card is fifteen words (80 columns of twelve bits, row 12 high), in
  a file in core from CDST or on the disk; under MCP the file is on TWS and is copied to
  the System Output. OPPUN (p.163) itself is not followed.
- Origin, flow, branch and full (PUNFUL) cards; skips before and after loading; SLC,
  SLCR, DR, DRZ, TLB, END, PUNID, PUNFUL, NOPUN, PUNNOR, PUNORG, NOSEQ, RESEQ.
- Column 2, "12 bits of $TC", is the cell PCLOK, set by the hand-off (0 in the
  tests).
- PUNID: the unit's Ziotpt value field locates the eight A8 characters (p.27).
- **The control cards** (NMCP, chart EA p.147, p.148; C22-6678-1 pp.8-10, read in the
  ink 2026-12-24): `B` and `TYPE,GO` from column 10; `LIM,n1,n2`; each IOD as
  submitted with its reference number in columns 63-66 and its exit's word in 67-72,
  left blank if there is none (p.148); each REEL. They go out at their own units,
  ahead of the binary card in process. CHOSEN: LIM's n1 is the lowest origin card's
  origin, known only at the end, so the second card of the file is filled in then
  (on the disk its arc is read again and rewritten). The name comes from the
  dictionary's entry for the unit's vle. **TYPE,GO,FORTRAN** (p.147 Boxes 6B-6C) is
  punched for a FORTRAN job. CHOSEN: that is a deck in PUNREL mode with a PUNFPC, and it
  has no LIM card, as the chart's route by Box 6C has none.
- NOT WRITTEN: the symbol cards of PUNSYM, PUNALL and PUNSYN
  (halt 227; the host passes them by without a word).

## Findings

- **Fixed in the host, 2026-12-24.** Each made the host stop, or punch wrongly,
  where the page says what to do:
  - an undefined symbol first met in Pass 2a after a special symbol was made: p.48,
    ADDORD on the unordered table adds the entry by ADDUNO (`symtab.py`);
  - a bare immediate op, `LI,5`: p.140 Box 5 rule 3, (BU,24,8) (`pass2.py`);
  - a DR whose symbolic field length is not known in Pass 2a: p.34, a special
    symbol, as a DD's (`pass2.py`). CHOSEN: the length's expression stands after
    the dimensions' as one more factor. An unknown byte size does not matter to it;
  - an IOD with no exit had 000000 in columns 67-72: p.148 leaves them blank;
  - TYPE,GO and LIM stood at column 11: C22-6678-1 p.8 draws LIM at 10.
  `check_strap2_7030_join.py`'s CONTROL and LATER hold them, against values worked by
  hand, on both programs.
- **Fixed in the host, 2026-12-25**: an EXT of a DD was punched from location 0 to
  the counter; an EXT, a DDI and a negative dimension or SLC that stopped the host now
  follow the rules above.
- **The host's Pass 1 drops a statement after an EXT on the same card.** C28-6129
  p.19's own example has one, and the MCP listing's p.265 prints two lines with one
  card number. The 7030's Pass 1 makes the two units. OPEN for the host.
- **The host gives no message 41, 46, 58, 59 or 111** where the 7030's Pass 1 does.
  In the corpus: SEM,6,G in three JA decks (111), and six MCP pages.
- **ZOFPU is never on in the generated tables.** `optab7030.py` reads
  `fp_default_u` off the entry, and `optable.py` never sets it. DECODE does not
  need it, because the skeleton of E and E+I has the bit on.
- Neither assembler of this repository gives message 117, "ONLY K FIELD ALLOW."
  (p.178): `BB,X,Y($15)` assembles, with the register cut to one bit.

## Not written (each halts with its own code; the deck's header lists them)

PUNREL after absolute output and an instruction in a named common (210); a relocatable
value where no relocation bits reach (229); the symbol cards (227).

Not written, and NOT halted on: the masks of SEM and REM (every message prints); the
name reference listing, SKIP and the other print controls the host does not have either.

## Measured, on the emulator, 2026-12-24

Agreement with the host is agreement with the specification this was written
from, not with IBM. Only the p.48 row below has an oracle of IBM's.

| command (from `stretch/tests`) | result |
|---|---|
| `python3 check_strap2_7030_join.py ALL` | the WHOLE program, cards in and binary cards out, against the host: 922 of 924 decks equal in every column of 7,657 cards, the units' error flags and the messages (64,665 units, 388M instructions, the most 13.3M). op_ad_indicators differs (it writes CMI0000; IBM prints CM0000I). `strap2_7030.strap` does not fit in core |
| `python3 check_strap2_7030_join.py DISK=3 ALL` (2026-12-25) | the same with the input, the units and the cards on the disk, three arcs a buffer: 930 of 931 decks equal, `strap2_7030.strap` among them (76,009 units, 8,506 cards with the control cards, 572M instructions); op_ad_indicators as above |
| `python3 check_strap2_7030_listing.py ALL` (2026-12-25) | every deck's listing on the disk, 44 lines a page: 928 of 930 the host's, line for line, but for the messages the host does not give (below); 518M instructions. mcp_bootstrap_p261 differs in a name's tail (the host prints `*01`, the 7030 `*1`: OPEN), op_ad_indicators as above |
| `../emu/with_emu.sh check_strap2_7030_listing.py` | the listing of p.48, Fig. 3 and App. E against IBM's printed lines, and the statements in error against the host |
| `../emu/with_emu.sh check_strap2_7030_disk.py` | 467 cards on the disk, 467 units in 5 buffers, 93 cards; 3.9M instructions |
| `../emu/with_emu.sh check_strap2_7030_join.py` | C22-6678-1 p.48: IBM's 60 printed rows of machine code, read off the cards the 7030 punched, and nine symbols; 335,157 instructions |

The rows below are Pass 2 alone, over the host's Pass 1, measured before the join
on the 904 decks of the time.

| command | result |
|---|---|
| `python3 check_strap2_7030_p2_value.py ALL` | 902 decks in three states of the table, 188,139 expressions: no difference. The two longest did not fit the test's buffers |
| `python3 check_strap2_7030_p2_decks.py ALL` | 903 of 904 decks, 64,686 units and 5,685 cards: no difference in the table, the counters, the flags, the binary, the cards or the messages. The other, `strap2_7030.strap` (6,652 units), does not fit: its units want 63,775 words and the model has 96K in all (IBM's were on the disk) |
| `../emu/with_emu.sh check_strap2_7030_p2_punch.py` | 42 cards of every kind and pseudo-op, every column |
| `../emu/with_emu.sh check_strap2_7030_p2_decks.py` | C22-6678-1 p.48: IBM's 60 printed rows of machine code and nine symbols |
