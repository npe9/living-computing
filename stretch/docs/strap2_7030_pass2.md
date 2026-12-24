# The 7030 STRAP II's Pass 2

`decks/strap2_7030_pass2.strap` is section A2 and section 2 of C22-6729 p.174
(SCSTRAP2, which overlays Pass 1's sections A1 and 1). It is a RECONSTRUCTION:
no code of IBM's Pass 2 survives. This file records its conventions, as
`strap2_7030.md` does for Pass 1. Page numbers are C22-6729's unless another
document is named. "Host" is `strap/strap2/`, the executable specification.

Everything here has been run on the emulator (`stretch/emu`) only. **It is not
yet run on the Bluespec model.**

## The join

Pass 2 reuses section 0 as it stands. `tests/check_strap2_7030_p2_lib.py`
joins, in this order:

1. sections 0 and A0: `strap2_7030.strap` from its first line to the banner of
   section A1;
2. `strap2_7030_pass2.strap`;
3. the test's driver;
4. the OPTAB block (the operation tables) of `strap2_7030.strap`, between its
   markers, at its own fixed origin.

So TABMAN, ERROR, AUVTAB and the tables are Pass 1's, at Pass 1's addresses. Run
by itself, the library checks that, name by name and word by word.

- `GFKEY`: section A0's SYSCB names this cell of section A1. Pass 2 defines a
  cell of the name so that A0 assembles; it does not use SYSCB.
- `SYMCB`, the symbol table's control block, is in Pass 1's section A1, which
  Pass 2 overlays. Pass 2 has its own cell, filled by the hand-off. CHOSEN;
  it should move to section A0 when the overlay is written.
- `OPIBI`: no op index exists for the branches on indicator (MIBA, p.94, is not
  written, and the generated tables leave the family out, p.22). Pass 2 defines
  one. CHOSEN; it belongs beside OPIVFL in the generated block, where MIBA
  can name it.

## The hand-off from Pass 1

Until the overlay is written the test stands in for it. Pass 1 is the host's:
its symbol table is laid at the deck's addresses, and its units are written out
in the 7030's form. The library's header lists the fields that differ (ZIOPX,
ZIOTPT, ZILBO of an ambiguous op, the control word).

Cells: SYMCB; AUVTAB; P2UN the first unit; VSTKA, VSTKLM the push list; MSLA,
MSGP, MSLLM the message list. CHOSEN: the buffers (section A3) start at word
110000 octal, above the tables.

## Messages

CHOSEN, until ERR, ERRNUM and ERRPRT (pp.37-38) are written: MSG puts a word in
a list for each message, the unit's address and the number.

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
  again. A unit not complete in Pass 2a keeps its skeleton. A message from DECODE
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
- NOT WRITTEN: the control cards (TYPE,GO; LIM; IOD; REEL), which want NMCP and the
  name file, and PUNREL's cards.

## What Pass 2 needs of Pass 1

1. **A DDI must be told from a DD.** MQDD Box 3 stores the data's place in Ziotpt
   bits 32-56, over the pseudo-op's number, and Zifdd is on for both. Pass 2 reads
   Ziotpt bit 28 as "a DDI". CHOSEN; Pass 1 has to set it.
2. **MIBA** has to put OPIBI's address in a branch on indicator's Ziopx.
3. SYMCB and AUVTAB as they stand, the first unit's address, and bit 26 on in the
   control word of the last unit (Fig. 20 p.189).

## Findings

- **The host stops on a legal program.** `symtab.py` refuses an ADDORD once
  ADDUNO has made a special symbol. An undefined symbol first met in Pass 2a
  after a DD of unknown length is such an ADDORD. p.48 gives the outcome (the
  entry is added by ADDUNO, and the error exit taken), and the 7030 TABMAN does
  that. OPEN for the host; the tests use a table that follows p.48.
- **The host stops on a bare immediate op**: `LI,5` is compiled as (BU,64,8), and
  then refused for the bits below the top 24. p.140 says (BU,24,8). OPEN for the
  host.
- **The host punches far too much for an EXT of a DD.** `pass2.py` compiles the
  DD at location 0 and notes it as printed there, so `_punch_unit` punches every
  bit from 0 to the counter. OPEN for the host; no deck in the corpus has one.
- **ZOFPU is never on in the generated tables.** `optab7030.py` reads
  `fp_default_u` off the entry, and `optable.py` never sets it. DECODE does not
  need it, because the skeleton of E and E+I has the bit on.
- **The host stops on a DR whose symbolic field length is not known in Pass
  2a** (`Unresolved`). p.34 gives it a special symbol, as it does a DD. OPEN for
  the host.
- Neither assembler of this repository gives message 117, "ONLY K FIELD ALLOW."
  (p.178): `BB,X,Y($15)` assembles, with the register cut to one bit.

## Not written (each halts with its own code; the deck's header lists them)

The relocation pseudo-ops (PUNREL and the rest, 210); an EXT whose parameters are
not known in Pass 2a (211); a DR whose symbolic field length is not known in Pass
2a (213); a DDI in a floating mode, or with an alphabetic or negative datum (214).

Not written, and NOT halted on, because the binary cards do not show it: the
listing, the error routine (messages are only recorded), PUNSYM, SEM, REM, NUNDSY,
and the control cards.

**Next step**, in this order: the control cards; then the listing (OPLIST, OEDIT, NAMEIN,
NUNDSY, ERRPRT) against `strap2/listing.py`; then the relocation pseudo-ops.

## Measured, on the emulator, 2026-12-24

Agreement with the host is agreement with the specification this was written
from, not with IBM. Only the p.48 row below has an oracle of IBM's.

All through the host's Pass 1 and this Pass 2, against the host's Pass 2. "Decks" are
the 904 of `decks/*.strap`, this file among them.

| command (from `stretch/tests`) | result |
|---|---|
| `python3 check_strap2_7030_p2_value.py ALL` | 902 decks in three states of the table, 188,139 expressions: no difference. The two longest did not fit the test's buffers |
| `python3 check_strap2_7030_p2_decks.py ALL` | 903 of 904 decks, 64,686 units and 5,685 cards: no difference in the table, the counters, the flags, the binary, the cards or the messages. The other, `strap2_7030.strap` (6,652 units), does not fit: its units want 63,775 words and the model has 96K in all (IBM's were on the disk) |
| `../emu/with_emu.sh check_strap2_7030_p2_punch.py` | 42 cards of every kind and pseudo-op, every column |
| `../emu/with_emu.sh check_strap2_7030_p2_decks.py` | C22-6678-1 p.48: IBM's 60 printed rows of machine code and nine symbols |
