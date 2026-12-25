# The 7030 STRAP II's Pass 2

`decks/strap2_7030_pass2.strap` is section A2 and section 2 of C22-6729 p.174
(SCSTRAP2, which overlays Pass 1's sections A1 and 1). It is a RECONSTRUCTION:
no code of IBM's Pass 2 survives. This file records its conventions, as
`strap2_7030.md` does for Pass 1. Page numbers are C22-6729's unless another
document is named. "Host" is `strap/strap2/`, the executable specification.

Everything here has been run on the emulator (`stretch/emu`) only. **It is not
yet run on the Bluespec model.**

## The join

`strap/strap2/join7030.py` puts `strap2_7030_pass2.strap` into
`strap2_7030.strap`, after Pass 1's cells and before the operation tables at
their fixed origin. Run by itself it writes the whole deck. CHOSEN: both passes
are in core at once, where p.174 has SCSTRAP2 overlay sections A1 and 1. The
joined program ends at word 42340 octal, below the tables at 77570.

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

- **DSKIO is a stand-in for MCP** (CHOSEN): it drives channel 0 itself with LOCATE,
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
  output's format, since p.9 gives none; the binary arcs follow one another, as no
  listing goes between them yet.
- NOT WRITTEN: the overlay (SCSTRAP2 over sections A1 and 1). It is not needed for
  room: the program, the tables, the buffers and the symbol table of its own
  source take 72,288 words of 98,304. The name file (GNLOAD) waits for the listing.

## Self-hosting

`python3 check_strap2_7030_disk.py SELF`, on the emulator:

1. The program, assembled by the host, assembles its own source (13,589 cards with
   the test's driver, comment cards left out as in every deck). It punches 921
   cards, equal in every column to the host STRAP II's.
2. Read back by the card format, those cards hold the 19,326 words of the program
   that made them.
3. The program loaded from its own cards assembles five sample decks to the host's
   cards, p.48's among them against IBM's printed code, and
4. its own source again, to the same 921 cards.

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
(14,206 statements, 113M instructions).

## Messages

MSG gives the number to ERRPUT (pp.37-38): one list for both passes, by the
unit's number, which Pass 2 counts in UNITC as Pass 1 does. MSG1T gives a
message once for a unit, since 2a and 2b meet an expression twice. ERRNUM and
ERRPRT are not written.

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
- An EXT's second unit is compiled at location zero, and the piece is taken from
  its first word.

## The binary cards

Charts OP p.149, OS p.152 and OV p.155 were read in the ink; `strap2/punch.py`,
with its own page citations and CHOSENs, is followed card by card.

- CHOSEN: a punched card is fifteen words in core (80 columns of twelve bits, row
  12 high), in a file from CDST. OPPUN (p.163), the System Output and the disk are
  not written.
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
  dictionary's entry for the unit's vle. NOT WRITTEN: TYPE,GO,FORTRAN.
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
- **The host punches far too much for an EXT of a DD.** `pass2.py` compiles the
  DD at location 0 and notes it as printed there, so `_punch_unit` punches every
  bit from 0 to the counter. OPEN for the host; no deck in the corpus has one.
- **ZOFPU is never on in the generated tables.** `optab7030.py` reads
  `fp_default_u` off the entry, and `optable.py` never sets it. DECODE does not
  need it, because the skeleton of E and E+I has the bit on.
- Neither assembler of this repository gives message 117, "ONLY K FIELD ALLOW."
  (p.178): `BB,X,Y($15)` assembles, with the register cut to one bit.

## Not written (each halts with its own code; the deck's header lists them)

PUNREL after absolute output, an instruction in a named common and a COMBLOCK
without a name (210); an EXT whose parameters are
not known in Pass 2a (211); a negative dimension (213); the symbol cards (227); a DDI in a floating mode, or with an alphabetic or negative datum (214).

Not written, and NOT halted on, because the binary cards do not show it: the
listing, ERRPRT (messages are only recorded), SEM, REM and NUNDSY.

**Next step**: the listing (GNLOAD, NAMEIN, OPLIST, OEDIT, NUNDSY, ERRPRT) against
`strap2/listing.py`, p.48's printed page and N28-1081 App. E.

## Measured, on the emulator, 2026-12-24

Agreement with the host is agreement with the specification this was written
from, not with IBM. Only the p.48 row below has an oracle of IBM's.

| command (from `stretch/tests`) | result |
|---|---|
| `python3 check_strap2_7030_join.py ALL` | the WHOLE program, cards in and binary cards out, against the host: 922 of 924 decks equal in every column of 7,657 cards, the units' error flags and the messages (64,665 units, 388M instructions, the most 13.3M). op_ad_indicators differs (it writes CMI0000; IBM prints CM0000I). `strap2_7030.strap` does not fit in core |
| `python3 check_strap2_7030_join.py DISK=3 ALL` | the same with the input, the units and the cards on the disk, three arcs a buffer: 923 of 924 decks equal, `strap2_7030.strap` among them (74,623 units, 8,341 cards with the control cards, 554M instructions); op_ad_indicators as above |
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
