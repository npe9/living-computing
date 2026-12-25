# LPC, the Language Processor Coordinator

**A RECONSTRUCTION, 2026-12, from C22-6729 printed pp.7-11, C22-6728-1 pp.208-209,
C22-6751 pp.25-30 and the MCP listing of March 1963 (pp.271, 384-397). Not IBM's
code; none is known to survive.** (C22-6729 p.7's diagram has the name: LANGUAGE
PROCESSOR COORDINATOR.) All of it is for the functional emulator so far; nothing
here has been run on the Bluespec model.

**Status 2026-12-25.** The LPC is `decks/lpc_7030.strap` and runs under MCP on the
emulator, with STUBS for the processors (`cd emu; ./run_job.py --chain jobs/small.cards`,
`./check_lpc.py`) or with the 7030's own (`--no-host`, `./check_no_host.py`). Section 5 has what works and what does not.

> **THE INTERFACE (sections 1 to 4) IS FIXED FOR THE OTHER STREAMS since 2026-12-25.**
> If it does not suit a processor, say so rather than work round it.

## 1. What the documents say

| | source, read in the page image |
|---|---|
| the chains: FORTRAN IV = LPC, STRAP, LPC, BSS; SMAC II = LPC, STRAP, LPC; SMAC I = PPC (sic), STRAP, LPC; STRAP = STRAP alone | C22-6729 p.7 |
| the SMAC and FORTRAN phases (PH3, PH2-1, PH2-2/2-3, PH1) are in one box with the LPC, not links of the chain | C22-6729 p.7 Figure 1 |
| a link is a problem program; it gets and puts the 25-word communication region (COMREC, KSILO) by `$FECRG`, `$STRG`; limits and IODs belong to the chain; each link gives its table of exits by `$CHEX` | C22-6728-1 pp.208-209 |
| words 0-6 of the region: 0.0 number of links, 0.25 last link flag, 0.32 position of the current link, 1.0 arcs in TWS, 1.18 type of run, 1.21 list, 1.22 punch, 2 to 6 the links' names in A6; 7.0 arcs of the compiled program, 7.25 reject | p.209 |
| "If a link is to modify any of these seven words, any change must be consistent with subsequent usage by MCP" | p.209 |
| words 7.40-7.43 and 8 to 13: STRAP II's error bits and its files | C22-6729 pp.8-10 |
| arcs of a processor's file: an index word, a dummy word, the records | C22-6729 p.10 |
| MCP at a link's `$EOJ`: position + 1; above word 0's count, the chain is over; else it loads the type area named in word 1 + position | listing p.396 ll.30-56 |
| "BSS loader" is known by word 2 beginning with BSS, once the chain is over | listing p.396 l.56, p.332 ll.2-6 |
| SUBTYPE cards, the order of a deck, DATA | C22-6751 pp.28-29 |

## 2. How the LPC runs the processors (CHOSEN)

The chain card of `PCFORTRA` and `PCSMAC` names the links p.7 prints. The LPC does not load
a phase itself: **it writes the next processor's name into the second link's place
(region word 3) and sets the position to 1**, so that MCP's own loader brings that
processor in, and after it link 3, the LPC again. The chain is thus LPC, *processor*,
LPC, *processor*, LPC, ..., STRAP, LPC, and at last BSS, always inside the four printed
links. p.209 allows the change, and MCP's code (p.396) needs nothing else.

- The LPC knows where it is from its own words, 14 to 24 of the region.
- Before the last link the LPC puts `BSS     ` in word 2, because MCP and its loader
  look for BSS there (this settles the plan's R0.5 "tension"). Word 5 still names BSS.
- With nothing to go on to (COMPILE, or an error), the LPC sets the position to the
  number of links, and MCP ends the chain. An error in a COMPILGO also sets 7.25.

For each subprogram of a deck the LPC runs the processors its SUBTYPE calls for:

| SUBTYPE | processors (type-area names, all CHOSEN) |
|---|---|
| FORTRAN | `FTNPH3`, `FTNPH21`, `FTNPH22`, `FTNPH23`, `FTNPH1`, then `STRAP` |
| A1 | `SMAC`, then `STRAP` |
| STRAP | `STRAP` |
| FIOD | the LPC itself makes the processed IOD cards and a STRAP source, then `STRAP` |
| BIN | none: the cards are taken as they are |
| DATA | ends the LPC's reading; the data cards stay in system input |

(Names are eight A6 characters, blanks after. The LPC is `LPC`, BSS is `BSS`.) A SUBTYPE
deck of several FORTRAN programs is run one program at a time, cut at the END cards.

## 3. What a processor finds and leaves: THE INTERFACE

**A processor** (a FORTRAN phase, SMAC, STRAP II) is an absolute binary deck in a type
area of its name, 15 words a card, ending in its branch card. MCP's loader loads and
enters it. Storage: 000041 to 214470 octal (the chain's LIM card is `000041,214471`),
cleared before each processor. Nothing in storage survives from one to the next:
only the region and TWS do.

1. `B,$MCP / ,$FECRG / ,region.` fetches the region. Then `B,$MCP / ,$CHEX / ,1.0 / ,toe.`
   gives the processor's own table of exits for **TWS, which is IOD reference number 1**
   (`TWS IOD,TRACK`, all the free disk). Arc numbers are relative to it: `$LOC`, `$RD`,
   `$W`, `$WAIT` as `decks/bss_7030.strap` ARCW and `emu/iocs_mcp.strap` FIODSK have them.
2. **Input: word 8.** 8.0-8.17 the file's first arc; 8.25-8.27 its code; 8.28-8.31 the
   unit, 11 (disk); 8.48-8.63 records an arc.
3. **Output: word 10**, the same fields: 10.0-10.17 the first arc to write, 10.25 the
   code, 10.28 = 11, 10.48 the records an arc.
4. Word 9 (STRAP's listing), 11, 12, 13 (work files, from the arc given toward arc 0):
   section 4. A phase that needs work files may use 11 to 13's arcs too.
5. **Every file is a chain of arcs** (p.10): word 0 an index word: bits 0-17 the arc
   where the file goes on; 20, 21, 22, 26 binary, A6, A8, IQS code; 24 off listing, on
   binary; 25 the last arc; 28-45 the records in this arc. Word 1 a dummy. Records from word 2.
   The writer sets bits 0-17 even where the next arc is the next number; the reader
   must follow them.
6. **Codes and records:**

   | file | code | record | an arc |
   |---|---|---|---|
   | FORTRAN, SMAC or STRAP source, from the LPC; STRAP source, to STRAP | 5 (IQS) | a card, 80 characters, 10 words | 51 |
   | between the FORTRAN phases | 3 (A8) | the phases' own; the LPC does not look inside | their own |
   | STRAP's binary | 6 | a card image, 15 words | 34 |
   | STRAP's listing | 3 (A8) | a line for `$SPR`, 17 words, `$SPR`'s carriage byte first (32 single space, 33 double) | 30 |

   **A card has its column 1**: a STRAP card's name is in columns 2-9 and its statement
   from column 10 on. This repository's `.strap` files leave column 1 out;
   `strap2.cards.deck_cards` puts it in, and so must a phase that writes STRAP source.

   A processor may give another code or count for its output by changing word 10; the
   LPC hands word 10 on as the next processor's word 8, whatever it says.
7. **The end.** Put the region back by `$STRG` and give `B,$MCP / ,$EOJ`. Leave words 0-6 and 14-24
   alone. `$ABEOJ` makes MCP reject the job.
8. **Errors.** Region bit **7.40** ("A pre-processor can turn on this bit", p.8) says that
   this source program is wrong. The LPC then skips its remaining processors, goes on
   with the next subprogram, and does not let the job run. STRAP's 7.41 and 7.42 do the
   same. The LPC clears 7.40-7.43 before each source program.
9. **Messages and listings** go to system output by `$SPR`; cards by `$SPU` (p.208).
   1.21 and 1.22 are set for each subprogram from its SUBTYPE card (list, punch).

**STRAP II as a link.** Region 0.25 (last link flag) is off under the LPC: so its input
is word 8, its listing goes on the disk from the arc in word 9 up and its binary from the
arc in word 10 up (2048 and 2304; pp.9-10). (C22-6729 p.11 Fig. 2 has the two
"interspersed" in one region. CHOSEN: apart, which is simpler, and the same to a reader who
goes by the index words.) Bits 0-17 of an arc's index word lead to the next arc **of
its own kind**, bit 25 is on in the last of each kind. STRAP does not print the listing
itself when it is not the last link (p.9: "Listing will be written on the disk"); the LPC
prints it. It punches its cards if 1.22 is on (p.9: "on the disk and the System Output").
It assembles **one program**, to its END card, each time it is called. The LPC follows both
chains; before the call it writes an
empty last arc (bit 25, no records) at both places, so a kind that is not wanted need not
be written. In a chain of its own (`TYPE,...,STRAP`, area `PCSTRAP`) STRAP is first
and last, and pp.8-9's other rules hold; the LPC has no part in it.

**BSS as the last link** reads its cards from the disk (C28-6379 p.7), arc 0 on, in the
form MCP's loader reads: two words, then 34 cards.

**An absolute program** (`TYPE,COMPILGO,SMAC` or `,STRAP`): MCP passes over the first card
on TWS and takes the second for the LIM card (listing p.397 l.16's read source, which
p.387 l.23 steps before it reads). So STRAP's cards begin with its TYPE card there, as they
do when it punches them. After BSS the first card is not passed over (p.397 l.18).

## 4. The arcs of TWS (CHOSEN)

| arcs (decimal) | what | words |
|---|---|---|
| 0-511 | the compiled program, 34 cards an arc, consecutive | 7.0 its arcs, at the end |
| 512-1023 | the job's cards as the LPC read them | |
| 1024-1535 | work file A | 8 or 10 |
| 1536-2047 | work file B | 10 or 8 |
| 2048-2303 | STRAP's listing | 9 |
| 2304-2815 | STRAP's binary | 10 |
| 2816-3327 | STRAP's intermediate file 1, from 3327 down | 11 |
| 3328-3711 | intermediate file 2, from 3711 down | 12 |
| 3712-3839 | the name file, from 3839 down | 13 |

The LPC gives up if word 1.0 has fewer than 3,840 arcs. A and B change places from one processor to the next.

## 5. The program, and what is open

`decks/lpc_7030.strap` is one deck, entered anew each time. On its first entry it copies
the job's cards from system input to the disk, up to the SUBTYPE,DATA card, which it
takes too; the data stay for the program. FORTRAN and SMAC source goes to work file A in
IQS by Appendix F (C22-6678-1 p.56); a punch that is not there becomes a question mark.
Its own messages: JOB NOT RUN - ERRORS IN ITS SUBPROGRAMS; UNKNOWN DECK DESCRIPTION ON A
SUBTYPE CARD; AN IOD CARD THE FORTRAN SYSTEM HAS NO ROUTINE FOR; TOO MANY CARDS, OR TOO
LITTLE DISK, FOR THE LPC. All CHOSEN.

**The FIOD deck.** The IOD cards get their reference numbers and lose the exit field,
as C22-6751 p.25 says, and go to the compiled program first; the tables IOCS needs
become a STRAP II subprogram (`emu/iocs_mcp.strap`), neither listed nor punched.

**Commas.** Appendix F prints 4-8 for the comma, and MCP wants 0-3-8 between subfields
(`strap/iocd.py`). The LPC takes either on B and T cards and writes 0-3-8.

**With the stubs** (`emu/lpc_stub.strap`, `emu/lpc_system.py`) the phases copy their input,
and STRAP recognizes each source program by the sum of its words and hands over the
cards the host's compiler and STRAP II made of it. So the translation is the host's and
the rest is the 7030's: CHITRAN's 16 programs go through 96 processor calls, BSS and MCP's
loader, and print the report's lines (40.0 million instructions for the deck). A real
processor replaces a stub when its type area is given: `run_job.py --chain --areas FILE`,
FILE a JSON `{"areas": [["FTNPH3  ", ["<16 hex digits>", ...]]]}`, 15 words a card.

**With the 7030's own processors** (`run_job.py --no-host`, `emu/check_no_host.py`): the
five FORTRAN phases of `docs/fortran4_7030.md` (SMAC is in the last) and STRAP II of
`docs/strap2_7030_pass2.md`. A FORTRAN source deck goes in, the program's lines come out, and
no part of the job is done on the host. The printed lines pass the same comparisons as the
host-compiled jobs':

| job | instructions, the deck |
|---|---|
| `jobs/small.cards` | 13,218,883 |
| Kolmogorov | 84,421,996 |
| CHITRAN | 98,880,820 |
| BI-CHI | 121,856,973 |

The host still assembles the system tape these programs come from. The processors are on
branches of their own as of 2026-12-25; `check_no_host.py` says SKIPPED in a tree without them.
STRAP II needs one line for its place in the middle of a chain: at `MLST` in
`emu/strap2_mcp.strap`, `BZB, COMREC+.25, XMPUN`, since only the last link prints the listing
itself (C22-6729 p.9). Without it every listing is printed twice.

OPEN:
- No page says how the real LPC called the phases, what the type areas were called, or
  what words 14-24 held.
- What "PPC" is, SMAC I's first link (p.7). Here it is the LPC.
- Processed IOD cards are not punched, though p.29 says a compilation punches them.
- `TYPE,...,STRAP` (area `PCSTRAP`) is not on the tape: STRAP II alone, the other stream's.
- A SUBTYPE,BIN deck's IOD cards (C22-6751 p.29, Example 2) go to the compiled program as they
  are, but nothing checks that they come first.
