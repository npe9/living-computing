# The Reference Manual ledger: input-output, printed pp.103-162

Phase 2, net 1 of `completion_plan.md`. Source: `docs/22-6530-2_7030RefMan.pdf`; PDF page =
printed page + 3. Every page was read as an image, 2026-12-28, against the tree at 6814be701.
One row is one normative sentence, or a few that say one thing. The claims are short
paraphrases; go to the page for the wording.

**What stands behind a row.** *Match* names a check that is registered in the suite and compares the
thing claimed; the deck, its expected values and where possible its recorded injections were
read, but no injection was run for this ledger. The new faults were also run as small programs on the
**emulator**, which was built from this tree. On the Bluespec model they come from reading the
code, except F1 and F4, which registered decks pin.

**2026-12-28, after phase 1b:** F1 to F9 and every row marked 1b were fixed in the model and the emulator, or
their rows say what is left. The faults below are described as they were.

| status | meaning |
|---|---|
| match | a registered check would fail if the model broke it |
| differs (phase N) | already a step of `completion_plan.md` |
| differs (recorded) | admitted in the code or bench, in no step of the plan |
| untested | the code looks right or cannot be told, and no check would notice |
| not modelled | nothing in the model can show it and no phase builds it: mostly error sources |
| no-source | the page leaves it open |

## Count

| status | rows |
|---|---:|
| match | 222 |
| differs | 184 |
| - phase 3 | 60 |
| - phase 4 | 42 |
| - phase 5 | 79 |
| - phase 8 | 1 |
| - recorded | 2 |
| untested | 62 |
| not modelled | 31 |
| no-source | 1 |
| **all** | **500** |

## New faults found, all fixed 2026-12-28

Ranked by what a program would notice. The model and the emulator agree in all nine, so
neither can find them from the other. None is recorded as a fault in `completion_plan.md`,
`model_vs_manual.md`, `exchange_and_io.md`, `tape_unit_contract.md`, `bsv/README.md` or the emulator's notes of differences (searched by
word; `NEXT.md` and `fidelity_plan.md` too). `exchange_and_io.md` quotes several of the same sentences without comparing the model. F1, F3 and F8 are touched by a code comment or a
document that calls the behaviour a choice or a gap.

**F1 (`decks/io_epgk_no_eop.strap`). EPGK comes with EOP; the manual says they are never on together** (p.114 left column; p.116
summary; Fig. 39 row 12, p.117; Fig. 41, p.138). The model turns EOP on beside EPGK for an undefined CONTROL code,
CONTROL to the disk and LOCATE to a unit without selection (`StretchExecute.bsv:7400`), a backspace at
the load point (`:7575-7576`), and READ or WRITE to a unit that cannot do it (`:7758`, even under
SEOP). Emulator `io.rs:293-294, 296, 302-304, 322-323`. Three registered decks pin the wrong
answer: `io_reader_printer` CCWC, `io_tape` CCWI, `io_tape_control_modes` c9. *Program:* RD to the
printer, then CCW: bit 19 on and bit 22 off expected; bit 22 is on. A program that takes EOP
for success is told so after a failure.

**F2 (`decks/io_ee_and_eop.strap`). Under SEOP, an operation that completes with EE must turn EOP on as well** (p.116 left
column; p.117 right column; p.121 right column; p.135 for spacing). The model gives EE alone:
`StretchCore.bsv:2582-2583` (SPACE FILE) and `:2605-2606` (the ERASE key); `io.rs:517`. *Program:*
CTL(SEOP) 077 over a tape mark, then CCW: bits 21 and 22 expected, only 21 is on. MCP's bootstrap (printed p.3
ll.45-47) wants EE on and EPGK off, which holds either way.

**F3 (`decks/io_console_read_block.strap`). A console READ of more than three words, with the keyboard not enabled, ends in End
Exception** (p.150 left column; p.154 left column: the console limits the block to three words and the
operation simply ends; p.115 gives the causes of EE, and this is not one). `StretchCore.bsv:2272-2274`
with `:2344-2345`; `io.rs:374-383`. The comment there and `console.md` 1.5 call it a choice because no
status is printed; Fig. 36 (count not zero, end of block, multiple 0) and p.115 give it: EOP, and
nothing under SEOP. *Program:* RD on channel 35 with a count of 8, then CCW: count 5 and EOP; EE must be off.

**F4 (`decks/io_epgk_no_eop.strap`). A READ or WRITE to a unit that cannot do it still fetches its control word** (p.113
right column). The model keeps the old one: `StretchExecute.bsv:7749-7759`; `io.rs:321-323`.
`io_reader_printer` CCWC pins the old one. *Program:* RD to the printer with a control word of
address BUF, count 5, then CCW: the new address and count are expected; the last operation's come back.

**F5 (`decks/io_control_codes.strap`). CONTROL sends only bits 42-49 of the right effective address** (p.113 cause 2; p.120 left
column: the rest is ignored). The model compares all 18 bits: `StretchExecute.bsv:7489, 7506`;
`io.rs:263`. *Program:* CTL to the tape with code 256+94 must rewind; it gives EPGK. An index
register with anything above the byte does the same.

**F6 (`decks/io_rewind_unreleased.strap`). The channel signal at the end of a rewind waits until the program has cleared the
channel's status** (p.116: CS can come at any time and its bit goes on at once; p.137: at
the load point CS comes 8 us before EOP; Fig. 41: "CS & EOP"). The model holds back both CS and Unit Ready while
any status bit is on: `StretchIO.bsv:1043, 1049-1053`; `io.rs:193`. *Program:* disabled, CTL 136, then
CCW in a loop until bit 23, with no RELEASE. It never ends: 3,000 passes, still not ready. A rewind
from the load point must report CS and EOP together; the model makes two reports.

**F7 (`decks/io_unitless_channel.strap`). LOCATE, RELEASE and COPY CONTROL WORD must never give UNRJ** (Fig. 40, p.123; p.120, p.121,
p.122). On an installed channel without a unit the model rejects every operation:
`StretchExecute.bsv:7434-7441`; `io.rs:237-240`. *Program:* CCW on channel 40: a word with bit 18 off and no
reject is expected; the store does not happen and UNRJ is on. REL there must give EOP. So a program
cannot ask whether a channel has a unit in the way p.117 describes. Limits: p.112 states UNRJ for "no unit attached"
in general words, and Fig. 40 is the narrower statement; p.161 makes the DISK an exception, where
these three do give UNRJ; and a LOCATE to a dead control may never end (p.121).

**F8 (`decks/io_control_codes.strap`). The card reader and the printer refuse CONTROL codes their pages list** (p.130; reader 016,
017, 057, 116, 157, p.139; printer 016, 017, 116, p.145). Both give EPGK:
`StretchExecute.bsv:7496-7499`; `io.rs:296`. The comment there says only that the model knows no function.
The reader's own CE manual, printed p.62, has the same five codes (`card_reader_7503_7614.md` section 3.3).
*Program:* CTL 017 to channel 32 or 33, then CCW: EOP alone expected; EPGK and EOP are on.

**F9 (`decks/io_right_index_bit50.strap`). The right half's index arithmetic loses bit 50** (p.111 right column: it runs over bits 32-50 and
the index value, and then 32-49 are used). The decoder keeps 32-49: `StretchDecode.bsv:178`,
`StretchExecute.bsv:815-820`; `emu/src/decode.rs:82`, `machine.rs:225`. *Program:* CCW with address C.32
and an index value of 0.32 must store at C+1; it stores at C. The instruction word has to be planted as
data, because `strap_asm.py` drops the bit too. No IBM program held is known to do this.

### Recorded in the code or the bench, in no step of the plan

- **The load's start address goes into the instruction counter** (p.126 step 5 says not). With SIC and BD first, the
  page keeps the OLD counter for the programmer; the model stores the new one.
  `StretchCore.bsv:2700-2722` admits it; `io.rs:524`.
- **START on a ready unit gives CS** in the bench (`StretchIO.bsv:1266-1269`; `io.rs:198-201`); pp.129 and 131
  say it does nothing.

### Known, with something the plan does not say

- **The report scanner** (p.118; plan, phase 4 step 4; `StretchCore.bsv:3031-3034`) needs no overlap to show, so it
  could go into 1b. With EOP waiting on 32 and 33, CCW on 33 and then BE must report 33 first; 32 comes first.
- **The end of the tape** (pp.133, 136, Fig. 41) is UK alone and a unit not ready. The model gives EE and
  EOP and stays ready, and `io_tape` CCWJ and CCWP pin that. Phase 3 must change them.
- **The last card** (pp.140-141): EE comes with its own transfer, and then the reader is not ready. The model
  gives EE one READ later and stays ready. The reader's CE manual, printed p.29, agrees with the page.
- **The two addresses past a WRITE's area are not tested** (p.124). Nothing tests addresses today; 1b's AD and EPGK
  must not start to.
- **The console decks pinned Unit Ready off** (`console_keyboard` cck, ccx, ccs); 1b's case 14 moved them.

## The manual against itself

Recorded; nothing should be changed for these without another source.

- A control word address beyond storage in a READ or WRITE: AD (p.111) or EPGK (p.113 cause 4). p.108 gives AD
  for 0-31 only, and p.158 for the disk also only 0-31.
- WRITE on a protected reel: EPGK and not executed (p.136), or UK and EOP (Fig. 41, p.138). MCP's error list, C22-6678-1
  printed p.43, has EPGK (`tape_unit_contract.md` rule 35).
- REWIND AND UNLOAD: no CS (p.132), but from the load point p.137 gives it CS before EOP as for REWIND.
- UNRJ and a channel without a unit: p.112 against Fig. 40 (see F7).
- RELEASE: p.116 speaks of the control word reset to zero, pp.120-121 of its status bits only. The model does the second.
- The disk's longest access: 265 ms (p.157) or 180 ms (p.158).
- Nothing printed here: the "+2" after a disk WRITE (p.124 is about the exchange), and LOCATE to a reader, printer or
  console giving EPGK. The second has other sources: the reader's CE manual, printed p.76 (`card_reader_7503_7614.md`), MCP's
  own error list, C22-6678-1 printed p.43 (`tape_unit_contract.md`), and MCP's listing, printed p.5 ll.36-42.

## Where the code is

The rows cite these by letter. "none" means that the code has no such test.

| mark | what | model (`stretch/bsv`) | emulator (`emu/src`) |
|---|---|---|---|
| [ad] | AD and EPGK for low or absent addresses | none: StretchExecute.bsv:7705-7769, StretchCore.bsv:2627-2660, devStore :627 | none: io.rs:316, 325, 456 |
| [ap] | arc register after a READ inside an arc | StretchCore.bsv:2681 | io.rs:510-514 |
| [bl] | tape blocks, cards and lines as blocks | flat words: StretchCore.bsv:2315-2348, 2455-2466 | io.rs:374-383, 430-461 |
| [ce] | the END code of a console WRITE | StretchCore.bsv:2660-2670 (ends by count only) | io.rs:468-478 |
| [ch] | installed channels | StretchIO.bsv:417-418 | io.rs:20, 239 |
| [ch16] | a chained load's start | StretchCore.bsv:2303 | io.rs:495 |
| [da] | the disk's arc range | StretchExecute.bsv:7666-7691, StretchCore.bsv:2315-2348 | io.rs:300, 374-383 |
| [ds] | COPY CONTROL WORD and protection | StretchExecute.bsv:7707 | io.rs:316 |
| [eot] | the physical end of the tape | StretchCore.bsv:2315-2348 | io.rs:374-383 |
| [F1]-[F9] | the new faults | above | above |
| [ic] | the load and the instruction counter | StretchCore.bsv:2700-2722 | io.rs:524 |
| [ipl] | what the load key does | StretchCore.bsv:3550-3562 | io.rs:350-357 |
| [d1] | several disks, seek and rotation, access elimination | none: one disk, channel 0, StretchIO.bsv:423-425 | io.rs:20 |
| [key] | unit keys, lights, hubs and not-ready states that are not built | none | none; the console's keys, io.rs:162-174 |
| [lv] | drawing the display | none | none |
| [mode] | ECC, parity and density modes, the long gap | tape codes accepted, no effect: StretchExecute.bsv:7534 | io.rs:275 |
| [mu] | the multiple flag | never tested: StretchCore.bsv:2632 | io.rs:449, 471 only |
| [ov] | overlap | the program waits in rl_io, StretchCore.bsv:2233 | io.rs:368 (all in one step) |
| [pr] | the printer | 32 words, no lines: StretchExecute.bsv:7819-7827 | io.rs:338 |
| [pu] | the 7553 punch | no such device: StretchIO.bsv:423-425 | io.rs:20 |
| [rd] | the reader out of cards | StretchCore.bsv:2315-2348 | io.rs:374-383 |
| [sb] | SPACE BLOCK, BACKSPACE FILE | StretchExecute.bsv:7619 | io.rs:278, 296 |
| [sc] | the scanner | StretchCore.bsv:3045-3068 | io.rs:213-231 |
| [t] | device times | none | none |
| [tm] | a tape mark in a READ | StretchCore.bsv:2466 (stored as data) | io.rs:443-453 (right with --manual) |
| [ur] | Unit Ready and bits 19-23 from core | StretchExecute.bsv:7760-7798 | io.rs:308-311, 361-365 |

## The probe programs

Run on the emulator only, in the scratch directory; not in the repository. All start with BD. Channels: reader 32, printer 33,
tape 34, console 35, no unit 40. Tape of 16 words. Values are the control word's bits 18-23 as read by CCW.

| probe | program | page | result |
|---|---|---|---|
| A c0 | RD printer (F1, F4) | EPGK; new address and count | EPGK EOP; old word |
| A c1 | CTL 176 at load point (F1) | EPGK | EPGK EOP |
| A c2 | CTL(SEOP) 077 over a mark (F2) | EE EOP | EE |
| A c3 | CTL 256+94 to the tape (F5) | EOP, rewinding | EPGK EOP |
| A c5 | RD console, count 8 (F3) | EOP, count 5 | EE EOP, count 5 |
| A c6, B c0 | CTL 017 to reader, printer (F8) | EOP | EPGK EOP |
| B s1-s3 | CCW, REL, LOC on channel 40 (F7) | no UNRJ | UNRJ each time, nothing stored |
| B c4 | CTL 136, 3,000 CCWs, no REL (F6) | ready, EOP CS | not ready, EOP |
| B c5 | CTL 136 at the load point (F6) | EOP CS | not ready, EOP |
| C ca1, ca2 | EOP on 32 and 33, CCW 33, BE | 33, then 32 | 32, then 33 |
| C p0, p1 | WRITE with the skip flag | written | written |
| D c0 | RD tape, count 0, 16 words left | count 2^18-16 | count 2^18-16 |
| F | CCW with bit 50 and an index of a half word (F9) | stored at C+1 | stored at C |

## The rows

### p.103: Floating point: the end of ADD IMMEDIATE TO EXPONENT

| id | claim | check or code | status |
|---|---|---|---|
| 103.1 | Exponent addition is algebraic, with both signs | fp_exp_shift (E+I +1 only; no negative operand seen there) | untested |
| 103.2 | The operand's sign (effective address bit 11) obeys the sign modifiers | - | untested |
| 103.3 | MOP, the result, exponent-range and ZM indicators are set as in ADD EXPONENT | - | untested |
| 103.4 | A 96-bit fraction can be normalized with E+I and a zero operand | - | untested |
| 103.5 | Figure 33: integer quotient and remainder of A/B by DL, SHFR, D/, ST, L, +, E+I, ST | no deck; the plan lists Figure 33 as unused material | untested |

### p.104: What the exchange does; channels

| id | claim | check or code | status |
|---|---|---|---|
| 104.1 | The exchange works beside the computer; only core cycles are taken | [ov] | differs (phase 4) |
| 104.2 | The computer does the address modification, then the exchange fetches the control word | io_reader_printer (channel through an index register) | match |
| 104.3 | A unit that is not ready is rejected with an indicator | io_rewind_signal s0, s3 | match |
| 104.4 | The computer waits for accept or reject only, not for the operation | [ov] | differs (phase 4) |
| 104.5 | Up to 32 channels, 32 to 63 (Figure 34) | io_exchange_reject T1-T12 | match |
| 104.6 | Channels come in groups of eight, from 8 to 32 | the model is the full exchange; a smaller one cannot be configured [ch] | not modelled |
| 104.7 | One control unit per channel | one device per channel is built in (built in: nothing to break) | untested |

### p.105: Simultaneity

| id | claim | check or code | status |
|---|---|---|---|
| 105.1 | One device at a time operates on a channel; the program selects which | io_tape_unit_ready c1, c4; check_tape_reels | match |
| 105.2 | A buffered unit is delayed under overload, with no loss and no indication | [ov] | differs (phase 4) |
| 105.3 | An unbuffered unit loses data under overload and gives UK | [ov] | differs (phase 4) |
| 105.4 | Byte weights: 256 is the greatest safe load | a programming rule; the exchange has no load [ov] | differs (phase 4) |
| 105.5 | Word weight = 2560/(T-11), doubled for chaining; 100,000 words a second at most | [ov] | differs (phase 4) |

### p.106: Weights; READ and WRITE; the variations

| id | claim | check or code | status |
|---|---|---|---|
| 106.1 | Weights must fall with rising channel address | a programming rule no load is modelled [ov] | differs (phase 4) |
| 106.2 | READ and WRITE name a channel and a control word that defines the area | io_reader_printer DEST0-2, PRINTER0-1 | match |
| 106.3 | After each word the address goes up by one and the count down by one | io_reader_printer CCWA; io_tape CCWA, CCWB | match |
| 106.4 | The control word in core is not changed by the transfer | no deck reads the core copy back | untested |
| 106.5 | A single-block operation ends at count zero or at the end of the block, whichever is first | count: io_tape CCWA. Block end: [bl] | differs (phase 3) |
| 106.6 | Chaining goes on with another control word | io_tape CCWQ, CHBLK1, CHBLK2 | match |
| 106.7 | Several blocks can be moved by one instruction | [mu] | differs (phase 3) |
| 106.8 | Skipping suppresses the entry into storage on reading | io_reader_printer DEST2_0-2_2 | match |
| 106.9 | A block is a card, a printed line, or the data between two tape gaps | [bl] | differs (phase 3) |

### p.107: The control word

| id | claim | check or code | status |
|---|---|---|---|
| 107.1 | Address in 0-17, count in 28-45, refill in 46-63 | io_reader_printer CCWA; io_tape CCWQ (refill) | match |
| 107.2 | Bits 18-24 of a word fetched from core are ignored and taken as zero | mvm_unit_ready C, D, E, G | match |
| 107.3 | Unit Ready (18) is on when the unit can take, or is executing, an instruction: tape | io_tape_unit_ready c1, c2; io_rewind_signal c0, c2 | match |
| 107.4 | The same for the reader, printer, console and disk | mvm_unit_ready A, B, C | match |
| 107.5 | Bits 19-22 give the cause of the termination | io_reader_printer CCWA (EOP); io_tape_mark c2; console_keyboard ccx (EE) | match |
| 107.6 | CS (23) is an operator's request, or a unit gone from not ready to ready | io_channel_signal held; io_rewind_signal c2 | match |
| 107.7 | Bits 19-23 have indicators, turned on under conditions | io_status_report ca1, count | match |
| 107.8 | SEOP (24) is on during a SEOP operation | the transfer is over before CCW can look [ov] | differs (phase 4) |
| 107.9 | The chain flag brings another control word at count zero | io_tape CHBLK2 | match |
| 107.10 | The multiple flag allows more than one block | [mu] | differs (phase 3) |
| 107.11 | The skip flag suppresses storing on reading | io_reader_printer CCWE, DEST2_* | match |
| 107.12 | The skip flag has no effect on writing | probe C: the printer got both words; no deck | untested |
| 107.13 | Data go to consecutive rising addresses | io_reader_printer DEST0-2 | match |
| 107.14 | At count zero the operation ends or chains | io_tape CCWA, CCWQ | match |
| 107.15 | Nothing is moved beyond the area defined, even if the block is longer | io_tape BLOCK1 then BLOCK2 (4 of 16 words, then the next 4) | match |

### p.108: Blocks, access, chaining

| id | claim | check or code | status |
|---|---|---|---|
| 108.1 | An area starts at the left of a word and holds whole words | word addresses only (built in: nothing to break) | untested |
| 108.2 | Bytes go left to right; a word cut short on reading is filled with zeros | console_keyboard k4_30_end_fill, x3_abc_erase | match |
| 108.3 | The exchange reaches core addresses 32 and up only; elsewhere EPGK | io_address_invalid a1-a6, b1-b7 | match |
| 108.4 | A control word address in 0-31 gives AD and nothing is started | io_address_invalid a1-a5 | match |
| 108.5 | Location 4 is allowed during initial program loading | run_ipl_test ipl_word4_control_word | match |
| 108.6 | Chain flag zero: the last control word, and the refill address is not used | io_tape CCWA-CCWP all have chain 0 | match |
| 108.7 | Chain flag one: the refill address gives the next control word | io_tape CHBLK2, CCWQ | match |
| 108.8 | The unit can stop the chain at the end of a block | [bl] | differs (phase 3) |
| 108.9 | Multiple flag zero: end at the block's end or at count zero | [bl] | differs (phase 3) |
| 108.10 | A chained word's own multiple flag counts while it is in force | [mu] | differs (phase 3) |
| 108.11 | Fewer words than the block may be moved | io_tape CCWA (4 of 16) | match |
| 108.12 | Multiple flag one: go on by blocks until the count is out | [mu] | differs (phase 3) |
| 108.13 | Chaining exactly at the end of a block follows the OLD word's multiple flag | [mu] | differs (phase 3) |

### p.109: Figure 36; skipping

| id | claim | check or code | status |
|---|---|---|---|
| 109.1 | EPGK, UK or EE stops a multiple operation at the end of that block | [mu] | differs (phase 3) |
| 109.2 | A new block starts with the next full core word; the last word of a short block is zero-filled; on writing the rest is ignored | [bl] | differs (phase 3) |
| 109.3 | Multiple and chain on, count out inside a block: disconnect, run to the end of the block, then chain | [mu] | differs (phase 3) |
| 109.4 | Fig. 36, multiple 0, chain 0, count 0, block not ended: disconnect, end | io_tape CCWA (no rest of block is skipped) [bl] | differs (phase 3) |
| 109.5 | Fig. 36, multiple 0, chain 1, count 0, block not ended: chain and go on | io_tape CHBLK2, CCWQ | match |
| 109.6 | Fig. 36, count not zero, block not ended: go on (4 rows) | io_reader_printer CCWA (3 words) | match |
| 109.7 | Fig. 36, multiple 0, block ended (4 rows): end the operation | [bl] | differs (phase 3) |
| 109.8 | Fig. 36, multiple 1, block ended or count out (6 rows) | [mu] | differs (phase 3) |
| 109.9 | A skipped read runs the unit and changes the control word as usual, and stores nothing | io_reader_printer CCWE, DEST2_* | match |
| 109.10 | Skipping chosen parts by a chain with different skip flags | no deck chains with skip | untested |
| 109.11 | Skipping past the end of core gives no EPGK for data | io_address_invalid | match |
| 109.12 | A control word fetch from an inaccessible address always gives EPGK | io_address_invalid | match |
| 109.13 | Skipping past 2^18 wraps the address to 0, which is invalid for a store | io_address_invalid | match |
| 109.14 | Skipping does not change how UK and EE are treated | no deck | untested |

### p.110: Figures 37 and 38; the SEOP forms

| id | claim | check or code | status |
|---|---|---|---|
| 110.1 | Fig. 37: writing with chain and multiple flags, three cases | [bl] [mu] | differs (phase 3) |
| 110.2 | Fig. 38: reading 15-word blocks, seven cases | [bl] [mu] | differs (phase 3) |
| 110.3 | A SEOP instruction is the plain one without the EOP at a normal end | io_tape CCWK, CCWL, CCWO; io_disk CCWE; io_tape_mark c1 | match |

### p.111: Addresses; format; AD

| id | claim | check or code | status |
|---|---|---|---|
| 111.1 | Channel addresses are 32 to 63 | io_exchange_reject T1-T12 | match |
| 111.2 | A lower channel address has priority for bytes and for core | [ov] | differs (phase 4) |
| 111.3 | LOCATE's right address selects a unit; READ, WRITE and CONTROL then go to it | check_tape_reels; io_rewind_signal s1 | match |
| 111.4 | The channel address is bits 12-18 of the left effective address | io_reader_printer; io_channel_busy_reject | match |
| 111.5 | Left half: index arithmetic over 24 bits and the sign; the bits outside 12-18 are ignored | decks index with whole channels only; no stray bits, no negative index | untested |
| 111.6 | Right half: 18 bits, 32-49, are used; some instructions use fewer | io_tape_unit_ready (3 bits) | match |
| 111.7 | Right half: index arithmetic runs over bits 32-50 and the value field; then 32-49 are used | io_right_index_bit50 A | match |
| 111.8 | EK: an exchange failure not tied to one channel | nothing in the model can fail so | not modelled: no error source |
| 111.9 | AD when the right effective address of READ, WRITE or CCW is 0-31 or beyond storage | io_address_invalid a1-a5, w0-w2 | match |
| 111.10 | After AD the unit is not started and the exchange's control word stays | io_address_invalid a6, a8 | match |

### p.112: Protection; the rejects

| id | claim | check or code | status |
|---|---|---|---|
| 112.1 | I/O never turns DS or DF on: COPY CONTROL WORD | io_ccw_protected A, B, E | match |
| 112.2 | I/O never turns DS or DF on: data and control words of READ and WRITE | no deck puts an area under protection; the code has no test there | untested |
| 112.3 | Each of EKJ, UNRJ and CBJ interrupts when the system is enabled | every reject deck runs disabled | untested |
| 112.4 | The interruption comes before the next instruction, a higher indicator first | as above | untested |
| 112.5 | Reject indicators stay on until an interruption or a BRANCH ON INDICATOR | io_rewind_signal clears them with BUNRJZ, BCBJZ; no check that they stay | untested |
| 112.6 | An accepted instruction does not reset them | no deck | untested |
| 112.7 | Only the reject of highest priority is given: UNRJ before CBJ | io_rewind_signal s0 (injection: order swapped) | match |
| 112.8 | A rejected instruction starts nothing and leaves the control word | io_channel_busy_reject c0, x0, b0 | match |
| 112.9 | EKJ for equipment errors while an instruction is set up | - | not modelled: no error source |
| 112.10 | EKJ for a channel not installed; the wrong range | io_exchange_reject T1-T12 | match |
| 112.11 | A channel installed with no unit is not an EKJ case | io_exchange_reject ekj_not_raised_for_a_missing_unit | match |
| 112.12 | UNRJ when the unit is not ready | io_rewind_signal s0, s3 | match |
| 112.13 | UNRJ when no unit is on the channel (READ, WRITE, CONTROL) | io_exchange_reject unrj_for_installed_channel_with_no_unit | match |
| 112.14 | CBJ while an operation is still under way | [ov] | differs (phase 4) |
| 112.15 | CBJ while the channel waits to interrupt | io_channel_busy_reject s1-s4, s7 | match |
| 112.16 | No CBJ for another unit of a control that rewinds one | io_rewind_signal s1 | match |

### p.113: Status indicators; EPGK

| id | claim | check or code | status |
|---|---|---|---|
| 113.1 | The channel address goes to its register at the interruption | io_status_report ca1, ca2 | match |
| 113.2 | The five indicators' priority is EPGK, UK, EE, EOP, CS | no deck has two of them on at an enabled interruption | untested |
| 113.3 | They cannot be masked | no deck | untested |
| 113.4 | Status bits come up at the end of the block; the indicators only after the operation ends | [ov] | differs (phase 4) |
| 113.5 | Only the unit last selected can set status bits, except CS | io_tape_unit_ready c2 (CS) | untested |
| 113.6 | EPGK 1: an operation the unit cannot do (READ to a printer) | io_reader_printer CCWC (the EPGK bit) | match |
| 113.7 | EPGK 2: a CONTROL code not defined for the unit; only the eight low bits count | io_control_codes A1, A2, R6, P4; io_epgk_no_eop C | match |
| 113.8 | EPGK 3: not possible in the unit's present state (backspace at load point) | io_tape CCWI, CCWM (the EPGK bit) | match |
| 113.9 | EPGK 4: data address, refill or control word address not accessible | io_address_invalid | match |
| 113.10 | EPGK comes soon after acceptance; the unit is not started | io_reader_printer CCWC (nothing printed); the delay is phase 4 | match |
| 113.11 | READ or WRITE to a unit that cannot do it still fetches the control word | io_epgk_no_eop A, B | match |
| 113.12 | A bad refill address: the old word's data are all moved, count zero | io_address_invalid | match |
| 113.13 | A bad data address: the transfer goes up to it; the control word is one past it | io_address_invalid | match |
| 113.14 | A WRITE with no data to fetch records a word of zeros; a READ stores nothing | io_address_invalid | match |

### p.114: EPGK, UK

| id | claim | check or code | status |
|---|---|---|---|
| 114.1 | A first control word that cannot be fetched leaves the exchange's word alone | io_address_invalid | match |
| 114.2 | Several blocks and an invalid address: which blocks move | [mu] [ad] | differs (phase 3) |
| 114.3 | EPGK and EOP are never on together | io_epgk_no_eop A-E; io_tape CCWI; io_reader_printer CCWC | match |
| 114.4 | EPGK does not change Unit Ready | io_tape CCWI (bit 18 still on) | match |
| 114.5 | A WRITE ended by the unit can give EPGK for the word after the last | the read-ahead is not modelled [ov] | differs (phase 4) |
| 114.6 | UK 1: data errors in five ways | - | not modelled: no error source |
| 114.7 | UK 2: exchange failures for one channel | - | not modelled: no error source |
| 114.8 | UK 3: a unit's failure, a card jam, broken tape | - | not modelled: no error source |

### p.115: UK, EE, EOP

| id | claim | check or code | status |
|---|---|---|---|
| 115.1 | UK 4: the STOP key on some units | no STOP key [key] | differs (phase 5) |
| 115.2 | UK for a data error comes with EOP at the end of the block, multiple or not | - | not modelled: no error source |
| 115.3 | UK for a bad control code or selection address: with EOP, and no EPGK | - | not modelled: no error source |
| 115.4 | UK for a malfunction: transfer ends at once, UK alone | - | not modelled: no error source |
| 115.5 | Unit Ready after UK depends on the cause | - | not modelled: no error source |
| 115.6 | EE for out of material | the reader gives it one READ late [rd] | differs (phase 5) |
| 115.7 | EE for a tape mark met in spacing | io_tape_mark; MCP printed p.3 l.46 needs it | untested |
| 115.8 | EE for a tape mark met in reading | [tm] | differs (phase 3) |
| 115.9 | EE for the ERASE key | console_keyboard ccx_erase_ee_eop | match |
| 115.10 | An EE that needs the operator turns Unit Ready off | [rd] | differs (phase 5) |
| 115.11 | EE from a tape mark does not turn Unit Ready off | probe A c2; no deck | untested |
| 115.12 | EOP for every operation but CCW, and SEOP ones that end without UK or EE | io_tape CCWA-CCWL; io_ee_and_eop A, B | match |
| 115.13 | EOP on READ and WRITE when count, chain and multiple are satisfied | io_tape CCWA, CCWQ | match |

### p.116: EOP, CS, the summary

| id | claim | check or code | status |
|---|---|---|---|
| 116.1 | CONTROL and LOCATE give EOP when done | io_tape_control_modes c2-c8; io_disk CCWF | match |
| 116.2 | A rewind gives EOP when it starts | io_rewind_signal c0 | match |
| 116.3 | RELEASE of an idle unit gives EOP at once | io_reader_printer CCWD; io_status_report held1 | match |
| 116.4 | RELEASE of a working unit gives EOP when that ends | [ov] | differs (phase 4) |
| 116.5 | COPY CONTROL WORD ends before the next instruction and gives no EOP | io_tape_unit_ready c0, c1, c4, c5 (no EOP after earlier copies) | match |
| 116.6 | Under SEOP the EOP bit stays off, unless UK or EE comes with it: the off half | io_tape CCWK, CCWL | match |
| 116.7 | The same: EE with a completed operation brings EOP | io_ee_and_eop A | match |
| 116.8 | CS from the SIGNAL key | console_keyboard ccs_switches_only; io_channel_signal held | match |
| 116.9 | CS when a unit goes from not ready to ready, also after a rewind | io_rewind_signal c2; io_tape_unit_ready c2 | match |
| 116.10 | CS can come at any time, and its bit is set at once, whatever else is on | io_rewind_unreleased C, D | match |
| 116.11 | CS does not disturb the operation; the indicator waits for its end | [ov] | differs (phase 4) |
| 116.12 | CS can stand alone in a report, or with any other bits | io_channel_signal ca (alone) | untested |
| 116.13 | Which unit sent CS cannot be told | io_tape_unit_ready c2 | untested |
| 116.14 | EE without EOP when the operation was not completed (multiple mode) | [mu] | differs (phase 3) |
| 116.15 | Several exceptions are all shown; EOP never with EPGK | io_epgk_no_eop A-E | match |

### p.117: Figure 39; Unit Ready; SEOP

| id | claim | check or code | status |
|---|---|---|---|
| 117.1 | Fig. 39 row 1: completed, EOP, nothing for SEOP | io_tape CCWA, CCWK | match |
| 117.2 | Fig. 39 row 2: EE and completed gives EE and EOP; no SEOP exception | console_keyboard ccx (plain); io_ee_and_eop A (SEOP) | match |
| 117.3 | Fig. 39 row 3: EE and not completed gives EE alone | [mu] | differs (phase 3) |
| 117.4 | Fig. 39 rows 4-11: with UK | - | not modelled: no error source |
| 117.5 | Fig. 39 row 12: EPGK alone | io_epgk_no_eop D | match |
| 117.6 | Fig. 39 rows 13-19: EPGK with UK or EE | - | not modelled: no error source |
| 117.7 | Not ready: out of material, operator stop, power off | [rd] | differs (phase 5) |
| 117.8 | Not ready: no unit on the channel; CCW must then show bit 18 off | io_unitless_channel A, D | match |
| 117.9 | A rewinding unit is not ready, and is ready again at the end | io_rewind_signal c0, c2 | match |
| 117.10 | UNRJ for an instruction to a unit that is not ready | io_rewind_signal s0, s3 | match |
| 117.11 | Once started, the operation ignores Unit Ready | [ov] | differs (phase 4) |
| 117.12 | STOP holds a multiple-block operation between blocks | no STOP key [key] | differs (phase 5) |
| 117.13 | Out of material always gives EE and ends the operation | [rd] | differs (phase 5) |
| 117.14 | The SEOP bit is off when the operation has ended | io_tape CCWK (whole word compared) | match |
| 117.15 | Under SEOP with an exception that does not preclude completion, EOP is on | io_ee_and_eop A | match |

### p.118: The status report

| id | claim | check or code | status |
|---|---|---|---|
| 118.1 | Under SEOP, an operation ended early gives the cause alone, SEOP off | io_tape CCWM (backspace at load point: EPGK alone) | match |
| 118.2 | All indicators of one channel are set together, with its address | only one bit is on in the decks that take the report | untested |
| 118.3 | Condition 1: the five indicators must be off | io_status_report's header: not tested | untested |
| 118.4 | Condition 2: the system must be enabled | io_status_report held1, held2 | match |
| 118.5 | Until then the bits stay in the control word and the attempt is repeated | io_status_report held1, count; bew_wait_io cnt | match |
| 118.6 | While they stay, instructions for the channel get CBJ | io_channel_busy_reject s1-s4 | match |
| 118.7 | When reported, the bits in the control word go to zero | io_status_report after1, after2 | match |
| 118.8 | The channel then accepts instructions | io_status_report held2 (RELEASE only, never rejected) | untested |
| 118.9 | One channel at a time; others are held | no deck has two channels waiting | untested |
| 118.10 | Every I/O instruction sets the scanner to its channel | [sc] probe C | differs (phase 4) |
| 118.11 | After that the order is by rising address, wrapping | no deck (the code scans so) | untested |

### p.119: The report's delay; the channel address register; READ, WRITE

| id | claim | check or code | status |
|---|---|---|---|
| 119.1 | A report can wait a few 10 us cycles behind data | [ov] | differs (phase 4) |
| 119.2 | Disabled, a program can read the bits by CCW and clear them by RELEASE SEOP | io_channel_busy_reject c1, s8 | match |
| 119.3 | The register is word 5, bits 12-18 | io_status_report ca1; io_channel_signal ca | match |
| 119.4 | It holds the address until the next report is possible, then is zero | held: ca1. The zero: no deck | untested |
| 119.5 | Addressed while it changes: IK or IJ | not in the code no page gives the moment [ov] | differs (phase 4) |
| 119.6 | It can only be read; what is stored is lost | no deck (StretchStorage.bsv:1284 drops it) | untested |
| 119.7 | READ goes to the device last selected | check_tape_reels | match |
| 119.8 | READ gives EOP when complete as specified | io_reader_printer CCWA | match |
| 119.9 | WRITE is like READ but ignores the skip flag | the flag: probe C, no deck | untested |
| 119.10 | The first control word is fetched after the computer has gone on | [ov] | differs (phase 4) |
| 119.11 | Chained control words are fetched only when needed, so they can be changed in flight | [ov] | differs (phase 4) |

### p.120: CONTROL, LOCATE, RELEASE

| id | claim | check or code | status |
|---|---|---|---|
| 120.1 | CONTROL's function code is the low byte, 42-49; the rest is ignored | io_control_codes A1, A2 | match |
| 120.2 | EOP when done, also when the function changes nothing | io_tape_control_modes c2-c8 | match |
| 120.3 | REWIND: EOP at the start, not ready, then CS and ready | io_rewind_signal c0, c2 | match |
| 120.4 | Another unit can be selected and used after that EOP | io_rewind_signal c1, s1 | match |
| 120.5 | A parity error in the code: UK with EOP, no EPGK | - | not modelled: no error source |
| 120.6 | LOCATE selects a device until the next LOCATE | io_tape_unit_ready; check_tape_reels | match |
| 120.7 | LOCATE uses bits 47-49 and ignores the rest | io_tape_unit_ready c5 (9 selects unit 1) | match |
| 120.8 | LOCATE gives EOP when done (exchange) | every tape deck uses LOC(SEOP) | untested |
| 120.9 | LOCATE is accepted when the old or the new unit is not ready | io_tape_unit_ready c1, c4; io_rewind_signal c1 | match |
| 120.10 | LOCATE can give EKJ, CBJ, EPGK, UK, EOP, and no UNRJ | CBJ: io_channel_busy_reject s4. No UNRJ: io_unitless_channel F | match |
| 120.11 | RELEASE clears EPGK, UK, EE, EOP, CS and SEOP, then gives EOP | io_channel_signal after; io_reader_printer CCWD | match |
| 120.12 | RELEASE of a READ or WRITE: stop after the word, run to the block's end, then EOP | [ov] | differs (phase 4) |
| 120.13 | RELEASE of a CONTROL or LOCATE: it runs normally, its exceptions are dropped | [ov] | differs (phase 4) |

### p.121: RELEASE and the SEOP forms

| id | claim | check or code | status |
|---|---|---|---|
| 121.1 | With nothing under way all bits but Unit Ready are cleared and EOP comes at once | io_reader_printer CCWD | match |
| 121.2 | RELEASE's second address is not used | no deck gives it a nonzero one | untested |
| 121.3 | RELEASE is accepted whatever Unit Ready says; no unit: [F7] | io_rewind_signal; io_unitless_channel B, D | match |
| 121.4 | RELEASE cannot free a LOCATE sent to a dead control | [ov] | differs (phase 4) |
| 121.5 | RELEASE never gets CBJ | io_channel_busy_reject s6 | match |
| 121.6 | A report may come between RELEASE and the next instruction, then RELEASE's own EOP | [ov] | differs (phase 4) |
| 121.7 | RELEASE right after READ moves a block and no data; after WRITE it writes one word | [ov] | differs (phase 4) |
| 121.8 | A READ from a manual device is released only at a word's end | [ov] | differs (phase 4) |
| 121.9 | A SEOP instruction sets the SEOP bit for its duration | [ov] | differs (phase 4) |
| 121.10 | EOP is on after all when UK or EE accompanies it | io_ee_and_eop A | match |
| 121.11 | EPGK, UK and EE still interrupt under SEOP | no deck takes such an interruption | untested |
| 121.12 | CS during a SEOP operation does not bring EOP | [ov] | differs (phase 4) |
| 121.13 | RELEASE SEOP clears all five bits and gives no EOP | io_channel_busy_reject c1, b0, s10 | match |
| 121.14 | RELEASE SEOP leaves the SEOP bit on only while a unit still works | io_reader_printer CCWF (bit off when idle) | match |

### p.122: COPY CONTROL WORD

| id | claim | check or code | status |
|---|---|---|---|
| 122.1 | CCW is complete before the next instruction, with no EOP | every deck reads the copy at once | match |
| 122.2 | Bits 18-24 show the selected unit | io_tape_unit_ready c1, c4 | match |
| 122.3 | Refill and flags come back as they were in core | io_reader_printer CCWE (skip); no deck with a nonzero refill at the end | untested |
| 122.4 | CCW is accepted whatever the unit's status | io_unitless_channel A, D | match |
| 122.5 | CCW is not subject to CBJ | io_channel_busy_reject s5, c0 | match |
| 122.6 | CCW can run during an operation without disturbing it | [ov] | differs (phase 4) |
| 122.7 | CCW turns on no status bit, and reports its errors by EKJ only | io_ccw_protected B, E | match |
| 122.8 | CCW after EKJ stores nothing | no deck | untested |
| 122.9 | During a WRITE the address is two words ahead of the word being written | [ov] | differs (phase 4) |
| 122.10 | A copied control word must not be one of the next two instruction words | a rule for programs | no-source: what the machine did is not said |

### p.123: Figure 40; zero count; the word in the exchange

| id | claim | check or code | status |
|---|---|---|---|
| 123.1 | Fig. 40, EKJ: all operations | io_exchange_reject T3-T10 (CONTROL and others) | match |
| 123.2 | Fig. 40, UNRJ: READ, WRITE, CONTROL yes | io_rewind_signal s0 (CONTROL) | match |
| 123.3 | Fig. 40, UNRJ: LOCATE, RELEASE, CCW never | io_unitless_channel D, F, H | match |
| 123.4 | Fig. 40, CBJ: READ, WRITE, CONTROL, LOCATE yes; RELEASE, CCW no | io_channel_busy_reject s1-s7 | match |
| 123.5 | Fig. 40: the computer waits only for CCW | [ov] | differs (phase 4) |
| 123.6 | Fig. 40: EPGK, UK, EOP for LOCATE and no EE | io_disk CCWF (EOP) | untested |
| 123.7 | CS is caused by a program only through a rewind | io_rewind_signal c2, c3 | match |
| 123.8 | Count zero means 2^18 | probe D: 16 words, then count 2^18-16. No deck | untested |
| 123.9 | Data transfer ends when the address passes the end of core; no wrap to 0 | io_address_invalid | match |
| 123.10 | Status bits are not in the way when a control word is used as an index word | a plain index load (built in: nothing to break) | untested |
| 123.11 | After the end the word stays until the next READ or WRITE fetches its own | io_reader_printer CCWB->CCWC, CCWD; io_tape CCWD | match |
| 123.12 | It stays when that READ or WRITE is rejected | io_channel_busy_reject c0 | match |
| 123.13 | It stays when the first control word address is not accessible | io_address_invalid | match |
| 123.14 | At a count end the count is zero | io_tape CCWA-CCWC | match |
| 123.15 | READ: the address is one past the last word stored | io_reader_printer CCWA | match |

### p.124: The control word at the end

| id | claim | check or code | status |
|---|---|---|---|
| 124.1 | READ: address + count is constant | io_reader_printer CCWA; io_tape CCWJ (count left 4) | match |
| 124.2 | WRITE: three past the last word at the end (A+N+2, C-N) | io_reader_printer CCWB; io_tape CCWC | match |
| 124.3 | WRITE in progress: address + count is two greater, unless the first count is one | [ov] | differs (phase 4) |
| 124.4 | The two addresses past the area are not tested for validity | the validity test looks only at words to be transferred (exchangeMay in StretchCore); no deck | untested |
| 124.5 | The same rules when the unit ends the operation | io_tape CCWJ (READ); a WRITE ended by the unit: [bl] | differs (phase 3) |
| 124.6 | After a RELEASE the rules may not hold | [ov] | differs (phase 4) |
| 124.7 | A bad data address leaves the address one past it | io_address_invalid | match |

### p.125: Chaining's timing; initial program load

| id | claim | check or code | status |
|---|---|---|---|
| 125.1 | READ: the new control word is fetched after the first word for it is assembled | [ov] | differs (phase 4) |
| 125.2 | WRITE: chaining when the count goes from 2 to 1; at once after a count of one | [ov] | differs (phase 4) |
| 125.3 | The old word's multiple flag rules at the block's end | [mu] | differs (phase 3) |
| 125.4 | Multiple and chain on writing: the new word is fetched after the block has ended | [mu] | differs (phase 3) |
| 125.5 | A load can come from any unit of the exchange | ipl_midrun 32 and 34 (reader, tape); the console by code | match |
| 125.6 | The key and then the first CS start the load | ipl_midrun: the key resets, then a signal starts the READ; the two are one bench action | untested |
| 125.7 | The key ends the program and all I/O, and disables the system | ipl_midrun (HANG in a READ) | match |
| 125.8 | The key clears all control words | ipl_midrun printer, tape, console words | match |
| 125.9 | The key resets the units: selection 0, no-ECC, odd parity; a ready unit stays ready | ipl_midrun tape_cw_unit_0; ECC and parity are no modes here [mode] | match |
| 125.10 | The punch finishes its card with zeros | no punch [pu] | differs (phase 5) |
| 125.11 | Up to two old cards can still be read from a ready reader | no card stations [key] | differs (phase 5) |

### p.126: The load sequence

| id | claim | check or code | status |
|---|---|---|---|
| 126.1 | The fixed control word: address 4, chain, count 1, refill 4 | run_ipl_test (it loads only if this is right) | match |
| 126.2 | Word 1 goes to location 4 and is the next control word | run_ipl_test ipl_word4_control_word | match |
| 126.3 | The rest goes where that word says | run_ipl_test ipl_loaded_entry_word, _second_word | match |
| 126.4 | Any unit of the control can start the load by its CS | any channel: ipl_midrun 32, 34; which UNIT of one control: not modelled, unit 0 is selected | untested |
| 126.5 | Without EPGK or UK the computer is started; EE does no harm | run_ipl_test ipl_program_executed; EE: no deck | match |
| 126.6 | EOP and EE are not turned on by the load | MCP's boots would be interrupted; no direct check | untested |
| 126.7 | Execution starts at the address in the control word at location 4 | ipl_chain started_at_first_word | match |
| 126.8 | That address is not placed in the instruction counter | [ic] | differs (recorded) |
| 126.9 | After the first instruction the system is as enabled as it was | no deck; the first instruction of every load is BD | untested |
| 126.10 | A load that fails does not start; the key must be pressed again | the EE arm returns without a start, StretchCore.bsv:2340-2348; no deck | untested |
| 126.11 | The first CS is not recorded in the control word; later ones are | ipl_midrun reader and tape words (no CS) | match |

### p.127: After the load; data errors

| id | claim | check or code | status |
|---|---|---|---|
| 127.1 | No channel has EPGK, UK, EE or EOP on when the load ends | ipl_midrun printer_cw_reset | match |
| 127.2 | A rewind that ends after the key sends the CS that starts the load | iplKey names its channel; a rewind in progress does not start the load | differs (phase 4) |
| 127.3 | Data errors: parity on every byte, UK with EOP at the end of the block | - | not modelled: no error source |
| 127.4 | A skipped or disconnected part of a block is still checked, by unit | - | not modelled: no error source |

### p.128: Error correction

| id | claim | check or code | status |
|---|---|---|---|
| 128.1 | A single error in a core word is corrected silently, a double one is UK | I/O reads core without a check | not modelled: no error source on this path |
| 128.2 | Consoles and printers take no ECC bits; the exchange supplies them on input | - | not modelled: storage words carry no I/O ECC |
| 128.3 | Tape, reader and punch: an ECC mode with 72-bit words, set by CONTROL | codes accepted on tape only [mode] | differs (phase 3) |
| 128.4 | ECC records read without ECC give nine words for eight | [mode] | differs (phase 3) |
| 128.5 | A double error goes to core unaltered and is met again there | - | not modelled: no error source |

### p.129: Standard keys

| id | claim | check or code | status |
|---|---|---|---|
| 129.1 | START makes the unit ready and sends CS | io_channel_signal held; io_tape_unit_ready c2 | match |
| 129.2 | START on a ready unit sends no CS | the bench's operatorReadyTape always sends it (StretchIO.bsv:1266; io.rs:198) | differs (recorded) |
| 129.3 | START puts the check light out | the bench has no START for lights [key] | differs (phase 5) |
| 129.4 | STOP: not ready after the current operation | no STOP key [key] | differs (phase 5) |
| 129.5 | SIGNAL gives CS, delayed to the end of an operation under way | io_channel_signal held (idle unit) | match |
| 129.6 | UNLOAD works only when the unit is not ready | [key] | differs (phase 5) |
| 129.7 | Ready light off when out of material or while rewinding | rewinding: io_rewind_signal c0 | match |

### p.130: Lights and standard codes; the 729 IV

| id | claim | check or code | status |
|---|---|---|---|
| 130.1 | CONTROL 017 and 016 turn the reserved light on and off: console | console_keyboard reserved_on; console_write_lights reserved_off | match |
| 130.2 | CONTROL 116 turns the check light on; only START turns it off | console_write_lights check_on | match |
| 130.3 | 016, 017, 116 are common to most units: reader and printer | io_control_codes R1, R2, R4, P1-P3 (accepted; no lights on these units) | match |
| 130.4 | 057 and 157 set and end the ECC mode | tape: io_tape_control_modes c5, c8 (accepted, no effect) [mode] | differs (phase 3) |
| 130.5 | Out of material: light on and not ready | [rd] | differs (phase 5) |
| 130.6 | The load key resets to no-ECC and puts the reserved and check lights out | ipl_midrun reserved_light_off, check_light_off (console) | match |
| 130.7 | Two densities, 556 and 200; 170 and 474 us a word | accepted, no effect and no pacing [t] | differs (phase 5) |
| 130.8 | Up to eight units on one control, one at a time | check_tape_reels; io_tape_unit_ready | match |
| 130.9 | Six-bit tape bytes and eight-bit exchange bytes are converted without gaps | a reel is 64-bit words [bl] | differs (phase 3) |

### p.131: Tape bytes; tape keys

| id | claim | check or code | status |
|---|---|---|---|
| 131.1 | A block not a multiple of 6 bits is filled with zeros; reading can give an extra zero word | [bl] | differs (phase 3) |
| 131.2 | Track order B A 8 4 2 1, B leftmost | host tools only (mktape and the 1401 readers) [bl] | differs (phase 3) |
| 131.3 | Weights 32/17 and 9/6 | [ov] | differs (phase 4) |
| 131.4 | LOAD-REWIND, CHANGE DENSITY, UNLOAD, RESET keys | no unit keys [key] | differs (phase 5) |
| 131.5 | START when loaded: ready and CS; when ready already: nothing | first half: io_tape_unit_ready c2; second: K, p.129 | match |
| 131.6 | Address switch: 0-7 can be selected, 8 and 9 cannot | units are fixed 0-7 (built in: nothing to break) | untested |

### p.132: The tape's CONTROL codes

| id | claim | check or code | status |
|---|---|---|---|
| 132.1 | Tape-indicator light: every WRITE then ends with EE after a block; LOCATE to such a unit: EE and EOP | no end-of-tape strip [eot] | differs (phase 3) |
| 132.2 | Every function gives EOP unless SEOP | io_tape_control_modes c1-c8; io_tape_mark c1, c2 | match |
| 132.3 | 016 remove end-of-tape condition | c2: accepted; no light [mode] | differs (phase 3) |
| 132.4 | 036, 037 density | c3, c4: accepted, no effect [mode] | differs (phase 3) |
| 132.5 | 056 erase long gap | c5: accepted, no gap [mode] | differs (phase 3) |
| 132.6 | 057, 156, 157 modes | c6-c8: accepted, no effect [mode] | differs (phase 3) |
| 132.7 | 076 SPACE BLOCK, with EE at a tape mark | io_tape_control_modes c9 pins a refusal [sb] | differs (phase 3) |
| 132.8 | 077 SPACE FILE: past the mark, EE and EOP | io_tape_mark b3 (position). Status: probe A c2, no deck | untested |
| 132.9 | 117 WRITE TAPE MARK | io_tape_mark b0, b1 | match |
| 132.10 | 136 REWIND: EOP at the start, not ready, then ready and CS | io_rewind_signal c0, c2; io_tape CCWD | match |
| 132.11 | 137 the same, but not ready at the end and no CS | io_rewind_signal c3, s3 | match |
| 132.12 | 176 BACKSPACE BLOCK | io_tape CCWF, CCWG: one WORD back [bl] | differs (phase 3) |
| 132.13 | 177 BACKSPACE FILE, to before the mark | program check today [sb] | differs (phase 3) |

### p.133: Tape under program control

| id | claim | check or code | status |
|---|---|---|---|
| 133.1 | A single-block READ moves one block | [bl] | differs (phase 3) |
| 133.2 | Reading or spacing past the recorded data pulls the tape off the reel | [eot] | differs (phase 3) |
| 133.3 | Backspace after WRITE erases half an inch ahead | no effect on programs, says the page | not modelled: no effect to show |
| 133.4 | LOCATE: three low bits | io_tape_unit_ready c5 | match |
| 133.5 | LOCATE to a unit that is not there: the channel is not ready | io_tape_unit_ready c1 | match |
| 133.6 | LOCATE gives EOP in every case | every tape deck uses LOC(SEOP) | untested |
| 133.7 | Two units with one address | - | not modelled: units are fixed 0-7 |
| 133.8 | Parity and ECC mode belong to the control, density to the unit | [mode] | differs (phase 3) |
| 133.9 | Reading in the wrong density: errors, and marks not seen | - | not modelled: no density on a reel |

### p.134: Tape resets; ECC; parity

| id | claim | check or code | status |
|---|---|---|---|
| 134.1 | Power-on or the load key: odd parity, no ECC, high density, unit 0 | ipl_midrun tape_cw_unit_0; parity, ECC and density are no modes here [mode] | match |
| 134.2 | ECC mode: 72 bits, 12 tape bytes a word | [mode] | differs (phase 3) |
| 134.3 | Vertical parity odd or even, longitudinal always even | [mode] | differs (phase 3) |
| 134.4 | Even parity: two zero bytes end a block being written; first in a record: EPGK | [mode] | differs (phase 3) |
| 134.5 | Reading errors give UK and EOP; one per word is corrected in ECC mode | - | not modelled: no error source |

### p.135: Parity on writing; tape marks; defects

| id | claim | check or code | status |
|---|---|---|---|
| 135.1 | Writing is checked by reading back: UK and EOP | - | not modelled: no error source |
| 135.2 | Errors in spacing are ignored | - | not modelled: no error source |
| 135.3 | A tape mark is a block of one byte with gaps | one word with a fixed pattern [bl] | differs (phase 3) |
| 135.4 | A tape mark ends a READ: EE, nothing stored, the control word not modified | [tm] (emulator right with --manual) | differs (phase 3) |
| 135.5 | EE and EOP in the single mode, EE alone in the multiple mode | [tm] [mu] | differs (phase 3) |
| 135.6 | Spacing over a mark always gives EE and EOP | io_ee_and_eop A, B | match |
| 135.7 | The mark's pattern inside data is not a mark | a data word equal to it stops SPACE FILE [bl] | differs (phase 3) |
| 135.8 | ERASE LONG GAP applies to the next WRITE or WRITE TAPE MARK only | [mode] | differs (phase 3) |

### p.136: Both ends of the tape; file protection; CS

| id | claim | check or code | status |
|---|---|---|---|
| 136.1 | Backspace at the load point does not move, and gives EPGK | io_tape CCWI, CCWM; io_epgk_no_eop D | match |
| 136.2 | End-of-tape strip in writing: EE after the block, EOP if it was the last | no strip [eot] | differs (phase 3) |
| 136.3 | The strip is ignored in reading and spacing | no strip [eot] | differs (phase 3) |
| 136.4 | Tape off the reel: UK and not ready | [eot] io_tape CCWJ pins EE, EOP and ready | differs (phase 3) |
| 136.5 | A protected reel refuses WRITE and WRITE TAPE MARK | two pages differ on the status, see "The manual against itself"; no protect ring [eot] | differs (phase 3) |
| 136.6 | CS from any unit when it goes from not ready to ready | io_tape_unit_ready c2; io_rewind_signal c2 | match |
| 136.7 | WRITE: 5 ms before the data; EOP 136 us after the last byte is read back | [ov] | differs (phase 5) |

### p.137: Tape timing

| id | claim | check or code | status |
|---|---|---|---|
| 137.1 | READ, spacing and backspacing times | [t] | differs (phase 5) |
| 137.2 | Light and mode functions 28 us, density 10 ms | [t] | differs (phase 5) |
| 137.3 | REWIND: EOP about 20 ms after acceptance, 1.2 minutes to rewind | the pulse of the oscillator that ends it is a model choice [t] | differs (phase 5) |
| 137.4 | REWIND at the load point: CS 8 us BEFORE the EOP | io_rewind_unreleased A, B (together; the 8 us are phase 4) | match |

### p.138: Figure 41; the card reader

| id | claim | check or code | status |
|---|---|---|---|
| 138.1 | Fig. 41, load point, backspace: EPGK alone | io_tape CCWI; io_epgk_no_eop D | match |
| 138.2 | Fig. 41, load point, REWIND: CS and EOP; SEOP: CS | io_rewind_unreleased A, B | match |
| 138.3 | Fig. 41, tape mark, READ | [tm] | differs (phase 3) |
| 138.4 | Fig. 41, tape mark, SPACE and BACKSPACE: EOP and EE | SPACE FILE plain: right, no deck; the others [sb] | differs (phase 3) |
| 138.5 | Fig. 41, reflective strip | no strip [eot] | differs (phase 3) |
| 138.6 | Fig. 41, end of tape, mechanical: UK | [eot] | differs (phase 3) |
| 138.7 | Fig. 41, file protect | no protect ring [eot] | differs (phase 3) |
| 138.8 | A card is 960 bits: column 1 rows 12, 11, 0-9, then column 2 | card_reader CARD1, CARD2 | match |
| 138.9 | Fifteen words a card, a hole is a one | card_reader CARD1, CARD2 | match |
| 138.10 | Weights 0 and 5 | [ov] | differs (phase 4) |

### p.139: Reader keys, codes, operation

| id | claim | check or code | status |
|---|---|---|---|
| 139.1 | STOP during a multiple READ holds it between cards | [key] | differs (phase 5) |
| 139.2 | A misfeed gives UK and not ready | - | not modelled: no error source |
| 139.3 | CONTROL 016, 017, 057, 116, 157 are executed by the reader | io_control_codes R1-R6 (accepted; lights and ECC not modelled) | match |
| 139.4 | EOP when the card is in core (single mode) | io_reader_printer CCWA | match |
| 139.5 | A card is a block | a READ runs on into the next card [bl] | differs (phase 5) |
| 139.6 | The next card is fed when the buffer is empty; a late READ waits | successive cards: card_reader CARD2 | match |
| 139.7 | An uncorrectable error: UK and EOP | - | not modelled: no error source |
| 139.8 | No-ECC: 64 bits, 5 1/3 columns a word | card_reader CARD1 | match |
| 139.9 | ECC: 72 bits, six columns a word | [mode] | differs (phase 5) |

### p.140: Reader: ECC, out of material, timing

| id | claim | check or code | status |
|---|---|---|---|
| 140.1 | ECC: 13 words a card, the last two columns ignored | [mode] | differs (phase 5) |
| 140.2 | The last card's transfer itself ends with EE, with EOP in the single mode | [rd] | differs (phase 5) |
| 140.3 | In the multiple mode EE alone unless the operation was complete | [mu] | differs (phase 5) |
| 140.4 | After it the reader is not ready | [rd] | differs (phase 5) |
| 140.5 | A full stacker gives EE after the next READ | [key] | differs (phase 5) |
| 140.6 | A card cycle is 60 ms, a byte 62 us, a card 7.5 ms | [t] | differs (phase 5) |

### p.141: Reader: timing and operating

| id | claim | check or code | status |
|---|---|---|---|
| 141.1 | Start delays; CONTROL takes 62-117 us | [t] | differs (phase 5) |
| 141.2 | After out of material a new READ is needed | [rd] | differs (phase 5) |
| 141.3 | START after a stop: CS comes when the READ ends | [key] | differs (phase 5) |
| 141.4 | A feed check keeps the reader not ready, without CS | [key] | differs (phase 5) |

### p.142: End of file; the punch

| id | claim | check or code | status |
|---|---|---|---|
| 142.1 | SIGNAL sets CS even when the reader is not ready (end of file) | no deck; the bench can only signal a ready reader | untested |
| 142.2 | IBM 7553 punch: 15-word card images | no punch [pu] | differs (phase 5) |
| 142.3 | Codes 016, 017, 056 card run-out, 057, 116 with offset, 157 | no punch [pu] | differs (phase 5) |
| 142.4 | EOP at the end of the card cycle; a card is a block | no punch [pu] | differs (phase 5) |

### p.143: Punch: errors, ECC, out of material

| id | claim | check or code | status |
|---|---|---|---|
| 143.1 | UK reports the card before or a transmission error | no punch [pu] | differs (phase 5) |
| 143.2 | ECC: 13 words in 78 columns | no punch [pu] | differs (phase 5) |
| 143.3 | The last card: EE, then not ready | no punch [pu] | differs (phase 5) |
| 143.4 | Card run-out feeds two blank cards | no punch [pu] | differs (phase 5) |

### p.144: Punch: offset and timing

| id | claim | check or code | status |
|---|---|---|---|
| 144.1 | Check light on offsets the next card | no punch [pu] | differs (phase 5) |
| 144.2 | A cycle is 240 ms, data within the first 22 ms | no punch [pu] | differs (phase 5) |

### p.145: The 1403-2 printer

| id | claim | check or code | status |
|---|---|---|---|
| 145.1 | 132 positions, one line up to 17 words, printed when loaded | the printer is 32 flat words, each WRITE from word 0 [pr] | differs (phase 5) |
| 145.2 | A carriage control field comes before each line | [pr] | differs (phase 5) |
| 145.3 | STOP, carriage and selective printing keys | [key] | differs (phase 5) |
| 145.4 | CONTROL 016, 017 and 116 are executed by the printer | io_control_codes P1-P4 (accepted; lights not modelled) | match |

### p.146: Carriage control

| id | claim | check or code | status |
|---|---|---|---|
| 146.1 | The carriage moves one line after printing; 0-223 skip more | [pr] | differs (phase 5) |
| 146.2 | 224-239 select reports, 240 no post-spacing, 241 restore, 255 nothing | [pr] | differs (phase 5) |
| 146.3 | 242-253 are ignored | [pr] | differs (phase 5) |
| 146.4 | 254 END stops the block; the rest is ignored | [pr] | differs (phase 5) |
| 146.5 | Overflow at channel 12 restores to channel 1, with no signal | [pr] | differs (phase 5) |

### p.147: Printing a line

| id | claim | check or code | status |
|---|---|---|---|
| 147.1 | Forms out and channel 12 sensed: EE, EOP if the line was the last | [pr] | differs (phase 5) |
| 147.2 | A line is a block; 132 characters end it whatever the count | [pr] | differs (phase 5) |
| 147.3 | A short count ends the line | io_reader_printer CCWB (2 words) | match |
| 147.4 | END ends the block whatever the count | [pr] | differs (phase 5) |
| 147.5 | Multiple mode prints several lines, each from a new word | [mu] | differs (phase 5) |
| 147.6 | EOP when the printing is done, before post-spacing | [pr] | differs (phase 5) |
| 147.7 | UK: a character printed wrongly, always with EOP | - | not modelled: no error source |

### p.148: Selective printing; codes; timing

| id | claim | check or code | status |
|---|---|---|---|
| 148.1 | Report codes 224-239 against the select keys | [pr] | differs (phase 5) |
| 148.2 | A suppressed line still takes its data, and gives EOP | [pr] | differs (phase 5) |
| 148.3 | Out of paper: EE at the end of the line | [pr] | differs (phase 5) |
| 148.4 | Codes: bits 1-6; bit 0 must be zero; undefined ones print blank | host tools print the text, the device does not [pr] | differs (phase 5) |
| 148.5 | A line is 100 ms, a byte 64 us | [t] | differs (phase 5) |

### p.149: The 7152 console

| id | claim | check or code | status |
|---|---|---|---|
| 149.1 | READ gives three switch words, then the keyboard | console_write_lights r0-r2; console_keyboard k0-k3 | match |
| 149.2 | WRITE's first three words go to lights and display, the rest to the printer | console_write_lights keylights, display, binlights | match |
| 149.3 | Typing is also printed | the paper keeps WRITEs only (docs/console.md section 3) [key] | differs (phase 5) |
| 149.4 | After SIGNAL a READ ends with the switch words | console_keyboard ccs_switches_only; io_console_read_block | match |
| 149.5 | After ENTER the READ takes the keyboard until the count, END or ERASE | console_keyboard cck_end_eop, ccx | match |

### p.150: Console keys, lights, codes

| id | claim | check or code | status |
|---|---|---|---|
| 150.1 | SIGNAL gives CS and disables the keyboard | CS: ccs. That it disables an ENABLED keyboard: no deck | untested |
| 150.2 | READY makes ready without CS; NOT READY holds the operation | the console is always ready [key] | differs (phase 5) |
| 150.3 | ENTER enables; the keyboard is active after the three switch words | console_keyboard k2_enabled_ff, k3_hello70 | match |
| 150.4 | A READ without the keyboard ends by itself after three words | io_console_read_block A, B | match |
| 150.5 | END enters its code and ends the READ with EOP | console_keyboard cck_end_eop, k4_30_end_fill | match |
| 150.6 | END in the multiple mode goes on with the switches | [mu] | differs (phase 3) |
| 150.7 | END at another time only disables the keyboard | no deck | untested |
| 150.8 | ERASE ends the READ with EE, and EOP in the single mode | console_keyboard ccx_erase_ee_eop; under SEOP by code | match |
| 150.9 | ERASE during a WRITE ends it with EE | not built (docs/console.md section 3) [key] | differs (phase 5) |
| 150.10 | ERASE at another time does nothing | no deck | untested |
| 150.11 | Ribbon shift | [key] | differs (phase 5) |
| 150.12 | The enter light shows an active keyboard; off after | console_keyboard enter_off | match |
| 150.13 | The wait light goes on with SIGNAL or ENTER, off after three words | console_keyboard wait_off (the off half) | match |
| 150.14 | 016, 017, 116, 177 | console_write_lights reserved_off, check_on, gong_strokes; console_keyboard reserved_on | match |

### p.151: Gong; key-lights; switches; display

| id | claim | check or code | status |
|---|---|---|---|
| 151.1 | The gong's EOP comes at once | gong_strokes counts the strokes; no deck reads the status | untested |
| 151.2 | WRITE function codes: F7 blank, FB tab, FC backspace, FD return, FE end | mvm_console_end; the device keeps the codes | match |
| 151.3 | A latched key holds its light; a neutral one takes WRITE's | console_write_lights r0_keylights, keylights | match |
| 151.4 | Key-lights are input word 1 and output word 1 | r0_keylights, keylights | match |
| 151.5 | A numerical column without a key gives 1111; digits 0000-1001 | the bench sets the word as it likes | not modelled: the switch is the bench's |
| 151.6 | The 16 switches are input word 2 | r1_numswitches | match |
| 151.7 | Output word 2 is the display and stays until the next WRITE | console_write_lights display; console_keyboard display_off | match |

### p.152: Display codes; switches; lights; potentiometers

| id | claim | check or code | status |
|---|---|---|---|
| 152.1 | 1010 point, 1011 minus, 1100-1111 blank | the display holds the raw word; drawing is the live view's [lv] | differs (phase 8) |
| 152.2 | Binary switches are the first four bytes of input word 3 | r2_composed | match |
| 152.3 | Pluggable entries and exits share those bits; one more entry gives CS | no hubs [key] | differs (phase 5) |
| 152.4 | Binary lights are the first four bytes of output word 3, until the next WRITE | binlights; binlights_off | match |
| 152.5 | Potentiometers: 7 bits in bytes 5-7, the left bit zero | r2_composed (FF in gives 7F) | match |

### p.153: Keyboard and codes

| id | claim | check or code | status |
|---|---|---|---|
| 153.1 | Each key sends its 8-bit code; the space bar sends zeros | console_keyboard k3_hello70 (codes are the bench's) | match |
| 153.2 | The keyboard is locked unless active | the bench queues keys; no check | untested |
| 153.3 | Ribbon-shift codes (Fig. 47) | [key] | differs (phase 5) |

### p.154: Entering information

| id | claim | check or code | status |
|---|---|---|---|
| 154.1 | CS comes from SIGNAL or ENTER | console_keyboard (both wait loops end) | match |
| 154.2 | The end of the READ disables the keyboard | console_keyboard kbd_disabled | match |
| 154.3 | With the keyboard not enabled the block is three words and the operation ends normally | io_console_read_block A-D5 | match |
| 154.4 | In the multiple mode the switches are scanned again until the count is out | [mu] | differs (phase 3) |
| 154.5 | With the keyboard enabled the block has any length | console_keyboard cck_end_eop (count left 3) | match |
| 154.6 | END and ERASE send their codes before the end | k4_30_end_fill (FE), x3_abc_erase (F7) | match |

### p.155: Writing on the console

| id | claim | check or code | status |
|---|---|---|---|
| 155.1 | Words after the third go to the printer | check_ssip_run (messages typed) | match |
| 155.2 | A line is at most 83 characters; no signal at its end; return is the program's | [key] | differs (phase 5) |
| 155.3 | END ends a single-block WRITE with EOP whatever the count | mvm_console_end A-F | match |
| 155.4 | END in the multiple mode begins a new WRITE at the next word | mvm_console_end lamps, display | match |
| 155.5 | END itself prints nothing; ERASE prints a blank | the device keeps the codes and types nothing [lv] | not modelled |

### p.156: Formats

| id | claim | check or code | status |
|---|---|---|---|
| 156.1 | Any bit pattern is allowed in the first three output words | no deck with FE there; must hold once [ce] is built | untested |
| 156.2 | Input word 3's last byte is FF when the keyboard is enabled, FE when not | k2_enabled_ff; s2_disabled_fe, r2_composed | match |
| 156.3 | The second half of output word 3 is ignored | console_write_lights binlights (low half given) | untested |
| 156.4 | Every WRITE first turns all lights and the display off | console_keyboard display_off, binlights_off | match |
| 156.5 | Redundant codes (Fig. 49) | [key] | differs (phase 5) |

### p.157: The disk: synchronizer and unit

| id | claim | check or code | status |
|---|---|---|---|
| 157.1 | The computer goes on while the disk works | [ov] | differs (phase 4) |
| 157.2 | Up to 32 units, each with its own channel | one disk, channel 0; the range 0-31 is right (io_exchange_reject) | differs (phase 5) |
| 157.3 | One unit transmits at a time while others seek | [d1] | differs (phase 5) |
| 157.4 | Capacity 2^21 words | check_disk_image size | match |
| 157.5 | 4096 arcs of 512 words | io_disk arc 1; check_disk_image dump (arcs 32, 33, 4095) | match |
| 157.6 | One word in 8 us | [d1] | differs (phase 5) |
| 157.7 | The arms move by themselves for successive arcs | check_disk_image ipl (one WRITE over arcs) | match |

### p.158: Disk times; differences; AD

| id | claim | check or code | status |
|---|---|---|---|
| 158.1 | Seek and rotation times (the page gives 265 and 180 ms for the longest) | the pages disagree, see "The manual against itself" [d1] | differs (phase 5) |
| 158.2 | Only one disk reads or writes at a time | [d1] | differs (phase 5) |
| 158.3 | Flags and refill are not used and are discarded | io_disk DISK_CCWA_flags_discarded (the plan's 1b lists this to check: it is right) | match |
| 158.4 | CCW returns the address and the count only | io_disk_arc_end P1-P5; io_disk DISK_CCWA (the other bits are stored as zeros since 2026-12-28, where the page only says they are not given) | match |
| 158.5 | CCW runs only when no disk reads or writes | [ov] | differs (phase 4) |
| 158.6 | AD for a right address in 0-31 | io_address_invalid | match |
| 158.7 | EKJ for parity errors | - | not modelled: no error source |

### p.159: Disk indicators

| id | claim | check or code | status |
|---|---|---|---|
| 159.1 | EKJ for a channel with no disk; UNRJ if it is only disconnected | io_exchange_reject T1-T12 | match |
| 159.2 | EKJ for LOCATE to an arc above 4095 | io_disk_arc_end E1-E4, run_disk_arc_end_test.sh | match |
| 159.3 | UNRJ for a disk that is not ready | the disk is always ready [key] | differs (phase 5) |
| 159.4 | CBJ for READ, WRITE, LOCATE to a disk that works or waits | waits: the code is the exchange's; no deck on channel 0 | untested |
| 159.5 | CBJ for READ or WRITE while another disk transmits | [d1] | differs (phase 5) |
| 159.6 | CBJ for CCW while a disk transmits | [ov] | differs (phase 4) |
| 159.7 | Each channel keeps its status until it can interrupt | MCP's disk request; no direct check | untested |
| 159.8 | EPGK for CONTROL to a disk | EPGK alone by code (programCheck); no deck | untested |
| 159.9 | EPGK for data outside core; a WRITE then records zeros in the arc | io_address_invalid part E | match |
| 159.10 | EPGK for reading or writing beyond arc 4095 | io_disk_arc_end P1-P5; io_disk | match |
| 159.11 | UK, two classes | - | not modelled: no error source |
| 159.12 | EOP for all but CCW and SEOP; not suppressed when UK is on | io_disk CCWA, CCWE, CCWF | match |

### p.160: Disk operations

| id | claim | check or code | status |
|---|---|---|---|
| 160.1 | READ moves successive arcs until the count is zero | io_disk CCWC, CCWD; run_ipl and MCP boots | match |
| 160.2 | The count need not fill an arc | io_disk CCWC (5 words) | match |
| 160.3 | READ SEOP, WRITE SEOP, LOCATE SEOP drop the EOP | io_disk DISK_CCWE_locseop_leaves_eop | match |
| 160.4 | CONTROL has no meaning for the disk: EPGK | EPGK alone by code (programCheck); no deck | untested |
| 160.5 | WRITE goes on over arcs until the count is zero | check_disk_image ipl | match |
| 160.6 | The rest of the last arc is filled with zeros | io_disk DISK_arc0_fill3, arc1_fill2 | match |
| 160.7 | LOCATE: the arc in bits 38-49; 32-37 must be zero | io_disk DEST2; io_disk_arc_end E1-E4 | match |

### p.161: Disk: LOCATE, RELEASE, CCW

| id | claim | check or code | status |
|---|---|---|---|
| 161.1 | LOCATE gives EOP when both arms are in place | EOP: io_disk CCWF. The time: phase 5 | match |
| 161.2 | LOCATE is accepted while other disks work | [d1] | differs (phase 5) |
| 161.3 | READ or WRITE starts at the located arc | io_disk DEST1-DEST3 | match |
| 161.4 | The arc register goes up by one for each arc used | io_disk CCWB, DEST2 (WRITE); check_disk_image ipl | match |
| 161.5 | After a READ that ends inside an arc | io_disk_partial_read B | match |
| 161.6 | RELEASE leaves the register at the arc not finished; a released WRITE fills it with zeros | [ov] | differs (phase 4) |
| 161.7 | RELEASE to a disk that is not ready: UNRJ | the disk is always ready [key] | differs (phase 5) |
| 161.8 | RELEASE SEOP: no EOP, all status bits cleared | every io_disk step needs it (else CBJ) | match |
| 161.9 | CCW: address and count in their usual places | io_disk CCWA-CCWD | match |
| 161.10 | CCW gives no EOP | io_disk CCWE | match |
| 161.11 | The two registers belong to the last channel that transmitted | one disk only [d1] | differs (phase 5) |

### p.162: Automatic access elimination

| id | claim | check or code | status |
|---|---|---|---|
| 162.1 | Arc 0 of a track, data address a multiple of 4096, count 4096: start at the next arc met | not built [d1] | differs (phase 5) |
| 162.2 | The data address is adjusted to that arc and wraps at arc 7 | not built; the final storage contents are the same [d1] | differs (phase 5) |
| 162.3 | The arc register ends at arc 0 of the next track | no deck of 4096 words | untested |
| 162.4 | The address register then depends on the arc where it started | not built; today A+N [d1] | differs (phase 5) |
