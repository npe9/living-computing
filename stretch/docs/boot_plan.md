# A plan to boot MCP and the rest of the extant 7030 code

Written 2026-10-16. Everything here rests on sources already read; the
page citations are to documents in `docs/` and were verified
first-hand on the dates recorded in `NEXT.md` §5h-§5k.

## 0. The one-paragraph version

**Boot the plumbing before you boot the software.** The first
milestone needs *no transcription at all*: a hand-written ten-line
program, assembled by this repo's own assembler, wrapped as a tape
image, read off a file in Bluesim and off the SD card on hardware,
IPL'd by the mechanism Reference Manual p.126 specifies. Everything
after that is content. Getting the order wrong — transcribing MCP
first and discovering the IPL path is broken — is the expensive
mistake available here.

Then: **the Diagnostic Control Program, not MCP, is the better first
real target**, because it is the harness for the 243 programs this
project has already transcribed.

---

## 1. What "all other extant code" actually is

Every item below is a scanned listing in `docs/`. The column that
matters is whether it prints IBM's own machine code, because that is
what makes transcription self-checking under `AGENTS.md` rule 3 via
`listing_oracle.py`.

| artifact | file | listing pp. | machine code? | runnable? |
|---|---|---|---|---|
| **Diagnostic Control Program** (KA UA1) | `ka_ua1_diagnostic_ctl_pgm.pdf` | 19-152 (134) | **yes**, verified | **the harness** |
| **MCP** | `MCP_Mar63_001-249/250-445.pdf` | 445 | **yes**, verified | the OS |
| Load and Tape Write Utility (KA UL1) | `ka_ul1_load_and_tape_write_util.pdf` | — | **yes** | writes IPL tapes |
| SSIP | `ja_ua1_ssip.pdf` | — | yes | the error reporter every deck branches to |
| Maintenance tape (JA UC1A) | `ja_uc1a_maintenance_tape.pdf` | — | — | 32-program tape + its own IPL |
| I-Box 1-5 | `ja_ax1a`, `jb_ax2a/3a/4b/5b` | 787 combined | yes | **243 programs already transcribed** |
| Floating point | `jb_af1c_floating-point.pdf` | — | yes | diagnostic |
| Memory tests | `ja_bb6b`, `ja_bm6a`, `ja_bp6a` | — | yes | diagnostic |
| BX-0 | `ka_ex1`, `ka_ex1b` | 11-78 | yes | **NO** — manually operated, no instruction stream |

**Named, known to have existed, and absent** — worth asking CHM /
bitsavers / Paul Pierce for by name: `JA EE3` (BX/TAPE), `JA NE4`
(printer/BX), `JA ES1D` (I/O single channel), `JA CE1`/`CE2` (tape),
`JA NE5`/`NE6` (reader/punch), and for the disk `"High-Speed
Exchange"`, `"Disk"`, and the **SEVA Disk Routine**.

**There is no machine-readable artifact of any kind** — no tape image,
no card dump, no disk image (`archival_inventory.md`). Every tape this
plan boots has to be *manufactured* from a listing with this repo's
assembler. That is the whole difficulty, and it is why §2 exists.

---

## 2. Why the Diagnostic Control Program comes before MCP

`archival_inventory.md` on KA UA1, confirmed by rendering p.60:

> "The DCP is the master harness: it IPLs, reads a schedule of
> test-program IDs, loads and checksums each named diagnostic test off
> a *master tape*, sequences their execution, formats console/printer
> output, and — via its Utility section (control sections `J1`/`J2`) —
> **builds and maintains that master tape from individual test
> decks.**"

Five reasons it outranks MCP as the first real target:

1. **It is the harness for work already done.** 243 transcribed
   programs, 37,973 lines, 184 verify scripts. DCP is what sequences
   exactly those. Nothing else in the plan makes the existing corpus
   *run as a system* rather than as 243 separate testbenches.
2. **It is self-hosting.** `J1`/`J2` build the master tape from decks,
   so once DCP runs, adding a program is a data operation, not a model
   change.
3. **No disk.** MCP requires one at p.6's minimum configuration and
   touches it during bootstrap execution (§5i). Nothing says DCP does.
4. **Its listing has the machine-code column** — verified by render,
   not assumed.
5. **Partial DCP is useful.** Memory Compare (`G5`) and Panel Dump
   (`H7`) are near-complete dumps of programmer-visible state and are
   worth having on their own.

**The honest cost.** 134 listing pages at this repo's measured
96 rows/day is **~75 days** for all of DCP — more than MCP's bootstrap
(~4 days) and far less than all of MCP (~198 days). So the sequence
below reaches a demonstrable boot long before either.

---

## 3. The milestones

### M0 — the tape path, with no transcription at all  ·  ~1 week

The point is to make "boots from a tape image" true before any content
exists to boot.

1. `TapeSource` already exists and is request/response (committed
   today). Add **`mkTapeSourceFile`** behind it: value-typed
   `import "BDPI"`, which is **proven** — built and run, six streaming
   words out of a host file (`bsv/sd_reference/`, and the pattern is
   from the user's own `~/src/alto-bluespec/src/Disk.bsv`). Amend
   `StretchIO.bsv`'s header, which still claims `$fopen`/`$fgetc`
   being Actions forces pre-loaded `Vector`s.
2. Widen `TapeIndex` from 4 bits. A reel is ~16 MB; the 24-bit word
   address in `bsv/sd_reference/TapeSource.bsv` is the shape to take,
   with `atEnd` in the response so End Exception stops depending on a
   caller-side capacity compare.
3. **`mktape.py`** in `strap/`: assembled program → tape image. Per
   `ka_ul1`, an IPL tape is written by ONE `W` with **no tape mark, no
   label, no preamble**, and its first word is the control word the
   hardware's refill will fetch. This is a short script.
4. **`mkTapeSourceSD`** for the board. Measured at ≈ −237 LUT4,
   −304 FF, +112 CCU2C net. **Put the reader in the 25 MHz domain**,
   not the 3.33 MHz core clock: a 512-byte sector refills in 0.98 ms
   at 25 MHz against 7.37 ms at core clock, versus 8.19 ms of buffered
   play — 8× margin instead of 11%.

**Exit test:** a file-backed tape and an SD-backed tape deliver the
same bytes to the same `TapeSource` interface.

### M1 — IPL, still with no transcription  ·  ~1-2 weeks

The five model items, in `docs/tape_unit_contract.md` §2.2's order,
which is the right one (see `NEXT.md` §5k's correction):

| | item | where | status |
|---|---|---|---|
| 5 | **chaining** | `StretchCore.bsv` | **done** 2026-10-16, untested as a feature |
| 8 | **SEOP status bit 24** | `StretchIO.bsv` | **BLOCKED — see `NEXT.md` §5o.** p.121 sources "set at issue" and says nothing about clearing; the contract's "cleared at completion" is an inference, and the model hangs on the wrong reading |
| 6 | **the IPL mechanism** | both | ~60-120 lines |
| 7 | **channel signal** (not-ready→ready) | `StretchIO.bsv` | ~20-30 lines |
| — | a chaining **test** | `gen_tape_tb.py` | `pack_cw` already takes `chain`/`refill` |

The IPL mechanism is fully specified by RefMan printed p.126: plant
the fixed control word (data address 4, chain 1, count 1, refill 4) in
the signalling channel's control-word location; READ; the refill
chains to location 4, which now holds the word just read off the tape;
continue; send the initial-start signal; the CPU executes the
instruction at that word's data address **without placing it in the
instruction counter**. EOP, EE and CS must **not** be set on
completion.

**Exit test — and this is the one that matters:** a ten-line program
written by hand, beginning `BD` as p.126 requires, assembled, wrapped
by `mktape.py`, IPL'd from a file in Bluesim and from the SD card on
the board, halting on a known PC. **No listing transcribed. If this
works, every later milestone is content.**

### M2 — the first real artifact: KA UL1  ·  ~1 week

`ka_ul1`'s tape-write routine is **ten instructions** (PDF p.17,
header `@@@TAPE WRITE`) and its listing prints machine code. It is the
smallest extant IBM program that does something structural, and it
*writes IPL tapes* — so running it closes the loop with `mktape.py`:
the model can then produce its own boot media the way the real machine
did. It needs `LOC`, `W`, `UNLOAD` distinct from `REWIND`, and the
SEOP poll from M1.

### M3 — MCP's bootstrap  ·  TRANSCRIPTION DONE 2026-10-17

**ALL THIRTEEN PAGES ARE TRANSCRIBED AND IN THE SUITE** — printed
pp.2 through 14, roughly 495 checks across seven verifiers:

| printed pages | what | checks |
|---|---|---|
| 2 | clear registers, size core by faulting | 22 |
| 3 | find IPL channel, IO TEST, **space over tape mark** | 56 |
| 4 | FETCH PROSA, move the MCP IPL over the bootstrap | 49 |
| 5-6 | the ERROR ROUTINE, hunting for a console | 68 |
| 7-8 | `X ERR DD`, the error table, and its definitions | 90 |
| 9-12 | the error messages | 146 |
| 13 | three more messages, BOOTSTRAP DEFINITIONS | 23 |
| 14 | PROSA CWS — 39 chained control words | 41 |

One row of the 495 is a documented standoff (printed p.3 line 6's
`CCW,15.32,X IPL BS` prints `0011` where X22-6533 requires `1000`),
and the thirty-one `(IQS*)DD` message rows check their LENGTH only
because the listing prints no bytes for them.

**WHAT THE TRANSCRIPTION ITSELF SETTLED**, none of it known when this
plan was written:

* **The tape has a tape mark on it.** Printed p.3's SPACE OVER TAPE
  MARK means the bootstrap record is followed by one and the
  bootstrap spaces past it before reading anything else.
  `mktape.py` writes none and the model cannot space over one.
* **The bootstrap copies the next stage over itself** (printed p.4's
  `T,$11,X BUFER($1),X BS END`), which is why the tape mark has to be
  passed first.
* **39 chained PROSA control words, not 42**, each fetching 513 words
  512 words further along; the last is the only `CW(CR)` and is what
  stops the channel.
* **The size question is answered by a row**: `X IPL K` = 369 words
  including the control word, `X BS END - X IPL BS` = 368 without.

### M3 IS DONE: IT RUNS, 2026-10-18

**MCP's bootstrap executes end to end on the model**, off a tape
built by `mcp_image.py` + `mktape.py --cw-in-image --tape-mark` from
the thirteen transcribed pages, and hands off to printed p.15's MCP
INITIALIZATION. In the suite as "MCP'S OWN BOOTSTRAP RUNS".

| printed page | what it does | the evidence |
|---|---|---|
| 2 | clears the registers, **sizes core by faulting** | `X S ROOF` = word 98,304 = `InstalledWords` |
| 3 | finds the IPL channel by walking them | `X1 CCW`'s channel field 31 → **34** |
| 3 | `LVE` keeps the channel number | `$X15` = 1088 |
| 3 | IO TEST status loop | no error site ever ran |
| 3 | **spaces over the tape mark** | reaches FETCH PROSA |
| 4 | fetches PROSA, hits end of file, sets the marker | **word 16 bit 25** |
| 4 | moves the MCP IPL, branches to `X 10` | PC halts at 0 |

**The two checks that carry the claim.** Printed p.4 line 37's
`CM1111(BU,1),$0 +.25  -END OF PROSA FILE` sets word 16 bit 25, and
**nothing earlier in all thirteen pages writes it** — that bit is the
difference between finishing and stopping somewhere quiet. And
`X ERR AD` is **zero**: every error site does `SIC,X ERR AD` before
branching, and the instruction counter is never zero inside the
bootstrap, so zero means no error site ever ran. The indicator
register holds `XCZ`, `XVZ`, `RZ` and **neither OP nor AD** — the
model refused nothing.

**It halts at PC 0 and that is the hand-off, not a failure.**
Printed p.4's `B,X 10` goes to `000622.00`, one word past `X BS END`,
so the machine runs into the zeros above the image; a zero half-word
is `BE,0`, which branches to zero, and at zero it branches to itself.

> **CORRECTION, 2026-10-18 — THE TWO CHECKS DID NOT CARRY WHAT THEY
> SEEMED TO.** The run above never reached `B,X 10` at all. Printed
> p.4 line 29 is `REL(SEOP),0.0($X0)` — RELEASE **DISK**, channel
> zero — and with no disk installed the model rejected it with Unit
> Not Ready; line 30 branched to `X ERR 12`, on printed p.15 and
> outside the image; the machine ran into zeros there instead. Worse,
> a zero half-word is BRANCH ENABLED, which enabled the interrupt
> system with UNRJ pending, and **the interrupt reset the indicator
> register** — so `mcp_indicators_word11 = 0xA040`, the value this
> section read as "the model refused nothing", was measuring the
> register after a wipe. Giving channel 0 a disk removed the
> rejection, and the first thing that appeared was an **OP** bit that
> had been set all along by printed p.4 line 28's eleven-word
> `TRANSMIT`. See `docs/NEXT.md` "THE NEXT MCP BLOCKER IS TRANSMIT".
>
> What survives unchanged: `X ERR AD` = 0, `X S ROOF` = 98,304 words,
> the channel walk reaching 34, `$X15` = 1088, and the load itself.
> MCP still sizes the machine, finds its channel, spaces the tape
> mark and reads PROSA to end of file. What it does **not** do is
> move itself into storage.

### What had to close first, and why the order is the lesson

**None of the three was top of the predicted list.** The list was
`SPFL`, tape marks, `LOC`, `GONG`, the disk. What the model actually
reported, in order:

1. **Address Invalid on a store past installed core.** Printed p.2's
   clearing loop has **no terminating count** — AD is the only thing
   that ends it. The model raised AD for floating-point operands and
   nowhere else, so after twelve million steps the index had wrapped
   the 24-bit address field and was clearing from word 6 again.
   RefMan printed **p.21** (this repo cited p.20 in two places).
2. **`LVE`** (printed p.3 line 10). `bsv/README.md` had said it was
   left unimplemented because no page gave its behaviour distinctly
   from `LV`'s. **The page is printed p.29** — and `StretchExecute`'s
   own `SVA` arm already cited p.29 for the section immediately
   below it.
3. **`SPFL`** (printed p.3 line 35) and a tape mark for it to find.

**`LOC` and `GONG` were never reached**, because both are only in the
ERROR ROUTINE and the bootstrap never errs. They remain open and are
tracked in `NEXT.md` item 5 — but they are not on this path, and
building them first would have been work done for a guess.

**The disk was never reached either.** `FETCH PROSA` reads from the
TAPE, gets End Exception at the end of the reel, and printed p.4's
`X DONE` handles that as END OF PROSA FILE. So the disk is an M4
question, not an M3 one.

**Still open for M3+**: `$IPLD`, printed pp.15-36 — 22 pages, 3
sampled — which is now the actual next thing, because `X 10` is its
first instruction.

> **CLOSED 2026-10-22. ALL TWENTY-TWO PAGES ARE TRANSCRIBED, and so
> is everything before them: every page of the listing from printed
> p.2 through p.36 is bit-exact against the print.** The decks are
> `decks/mcp_bootstrap_p2.strap` … `p36.strap` (with pp.5-6, 7-8 and
> 9-12 combined), each with its own verifier in `tests/`. What is
> still open is not transcription but EXECUTION: pp.19-36 have never
> run a row, and the gate for that is A1, a PROSA record on the
> tape.

### M3+ — pp.15-18 ARE TRANSCRIBED, 2026-10-18, and they name the gate

Four pages, 118 printed rows, every one bit-exact against the
listing: `decks/mcp_bootstrap_p15.strap` through `p18`.

| printed page | what it does |
|---|---|
| 15 | MCP INITIALIZATION: move the communication region, patch the machine's own size into it, **LOCATE the disk to arc zero** |
| 16 | **WRITE PROSA ON DISK** and fetch from the MCPS tape; rewind and unload the tape when PROSA is refreshed |
| 17 | **PROCESS IOCD CARDS SETTING UP CST AND LST** — MCP reads its own configuration off punched cards |
| 18 | the unit-status half of the same, up to eight units per channel |

**THE GATE IS NOW NAMED, AND IT IS THE DISK AFTER ALL — but one page
later than the old guess said.** M3's note above is still right that
the disk was never reached *by the bootstrap*. Printed p.15 line 26
is the first disk instruction MCP executes.

**SAY PRECISELY WHAT IS AND IS NOT MEASURED HERE.** The boot test
still loads only the bootstrap image, printed pp.2-14 — `mcp_image.py`
deliberately excludes pp.15+, because the bootstrap is the tape record
and MCP proper is what the bootstrap *loads* — so the run still halts
at PC 0 exactly as the table above describes, and **nothing in this
repo has yet executed a single row of pp.15-18.** What is measured is
the transcription: 118 rows, bit-exact. What is read off the code
rather than run is everything below.

What the model will do when those rows do run is not a guess either,
but it is an inspection and not a measurement: `StretchExecute.bsv`'s
`3'b011` arm is one line, `ind = setOpInvalid(ind)`, with the comment
"LOC: not implemented". So the predicted next stop is a LOCATE — a
better place to stop than PC 0, because the next thing to build stops
being a guess.

What pp.15-16 ask of a disk, read off the transcriptions rather than
off the manual (`docs/disk_subsystem.md` §5.4's caveat 1 is
discharged there):

```
  p.15 line 26   LOC(SEOP),0.0,0.0            -POSITION TO ARC ZERO
  p.16 line 13   W(SEOP),0.0,X PRO WR         -WRITE PROSA
  p.16 line 22   CCW,0.0,X IPL BS+1.0         -ATTEMPT TO GET CW
```

and `CCW` is **MCP's write-completion poll**, not a convenience: it
reissues the `CCW` while channel-busy keeps refusing it, and the one
that finally succeeds is where the arc count comes from.

**AND p.17 ANSWERS "WHICH DEVICES".** MCP does not know its own
configuration. It reads one IOCD card per unit, converts the channel
number out of Hollerith, looks a two-letter equipment code up in
`X EQP T`, and fills in the channel and unit status tables. So the
set of devices the model must present is whatever the IOCD deck says
— which makes `strap/cards.py` and the 7503 reader part of booting
MCP, not just part of running diagnostic decks.

**Two operations moved from UNIMPLEMENTED to ENCODING_ONLY** in the
opcode ratchet because of p.17, and the pair is worth reading: `KF`
is the compare that decides whether a card IS an IOCD card, and
`LCV` is the radix conversion that turns its Hollerith channel digits
into a channel number. The two operations the model cannot execute
are the two standing between MCP and knowing what devices it has.

**The order this sets for M3+**, in the order MCP will hit them:

1. ~~`LOC` on a disk channel, the arc register, `RD`/`W` streaming
   arcs, the short-write tail zero-fill, and `CCW`~~ — **BUILT the
   same day**, `disk_subsystem.md` §9a, nineteen checks.
2. ~~A MULTI-WORD `TRANSMIT`~~ — **BUILT the same day**,
   `decks/transmit_multiword.strap`, fifteen checks.
3. ~~`LVS`, multiple indexing~~ — **BUILT 2026-10-19**,
   `decks/lvs_multiple_indexing.strap`, five checks. With it, **the
   bootstrap's indicator word has no `OP` bit: the model refuses
   nothing MCP executes.**

### M3++ — THE GATE IS NOW DATA, and this is the order from here

*Written 2026-10-19, after the three items above closed in two days.*

The bootstrap stops with `AD` and that indicator is the **tape**, not
the model: `mktape.py` writes 369 bootstrap words and a mark, so MCP
reads its PROSA dictionary out of empty tape, the `TRANSMIT`'s count
comes back zero — "never valid", Reference Manual printed p.30 — and
the transmit halts at the top of installed core. Everything below is
ordered by what unblocks what.

#### A. The critical path: make MCP run further

**A1. A PROSA RECORD ON THE TAPE.** The gate. Printed p.4 lines
19-27 give the dictionary's shape without any guessing — `LX,$X12,
X BUFER+1.0`, `LX,$X14,X BUFER+3.0`, `LX,$X11,X BUFER+5.0`,
`LX,$X10,X BUFER+7.0`, each followed by `SC,$Xn,$Xn` to bring the
count field into the value so `LVS` can sum it. So the record is
index words at odd offsets, carrying *sizes* in their count fields,
and `X1 = LVS(X12, X14)` is "words preceding MCP".
*Synthetic first, faithful later* — see the note below, because that
choice is the one judgement call in this plan.
**Unblocks: printed pp.15-18, which are transcribed and have never
executed a single row.**

> **DONE, and widened on 2026-10-22: the record now carries printed
> pp.15-36, 727 words.** All twenty-two pages are transcribed and
> they form one run from 000621.00 to 002147 with no gap, so the
> TRANSMIT on printed p.4 line 28 moves all of them and they execute.
> `mcp_image.merge()` cross-checks 253 symbols across the twenty-two
> pages every time the tape is built.
>
> **A1a — THE COMM REGION IS THE NEXT PIECE OF THE SAME FIXTURE.**
> printed p.15 lines 17-24 give its shape the way printed p.4 lines
> 19-27 gave the dictionary's:
>
> ```
> X10   LVS,$9,$12,$11,$14         -COMPUTE NUMBER OF WORDS PRECEEDING
>       LVE,$8,X BUFER($9)         - GET (MCP)
> X101  LC,$0,X BUFER+.32($9)      -GET SIZE OF COMM REGION
>       T,$0,X BUFER($9),S MCP     -MOVE COMM REGION
>       T,$10,X BUFER($9),0.0($8)  -PLACE MCP IN STORAGE
> ```
>
> Buffer offset `$9` = 3 + 727 + 5 = 735, just past the IPL image, is
> a **descriptor**: bits 0-23 are the address MCP goes to and the
> 18-bit field at bit 32 is the comm region's SIZE.
>
> **BUILT THE SAME DAY.** The descriptor is in the record, the region
> is fifteen words — the span of every comm-region symbol the
> twenty-two pages name, `S MCP` 002150.00 to `Y UNCOD` 002166.00 —
> and `S COMSZ` at 002150.40 *is* the bit-32 field, so the size sits
> where printed p.34 line 29 already reads it. **Address Invalid is
> gone from the boot run**: the indicator check's comment had said
> the AD was "a fixture artifact; it goes away when the record is
> real", and it did.

**A2. `KF` AND `LCV` IN THE MODEL — DONE, 2026-10-19/20.** Printed
p.17 line 30 is the compare that decides whether a card IS an IOCD
card and line 34 is the radix conversion that turns its Hollerith
channel digits into a channel number. **They were the two operations
standing between MCP and knowing what devices it has, and both are
now built**: `KF` from printed p.65 (`decks/compare_field.strap`),
`LCV` from printed pp.71-73 (`decks/load_converted.strap`). Neither
is in `ENCODING_ONLY` any more.

`LCV` looked like the harder of the two and was not, because this
plan was wrong about what one bit meant. It said building `LCV`
"means building decimal mode, not one arm", on the grounds that the
VFL arm refuses the decimal modifier outright. But printed p.71 says
the radix modifier "describes the format of the ORIGINAL field and
also determines the type of conversion" — on a radix conversion it
selects a DIRECTION. Letting code `000011` past that one guard was
most of the work. **Decimal arithmetic is still unimplemented**, so
B1/B2 are untouched; only the conversion is built, and only
decimal-to-binary, which is the direction MCP uses.

**A2a. WORD 7'S CONNECTIVE COUNTS — DONE, 2026-10-20, the day it was
found.** `decks/connective_counts.strap` is in the suite. The
account below is kept because the scheduling is the part worth
re-reading, and `docs/NEXT.md` has the full list of what did not
work.

~~THE BLOCKER A2 UNCOVERED.~~
Closing A2 did not make printed p.17 run. Lines 32-36 convert the
channel number out of Hollerith by taking CONNECT FOR TEST's
**left-zeros count** as the digit — `$LZC` is word 7 bit 17 — and the
model does not implement the counters at all. The specification is
settled (Reference Manual printed pp.75-76) and
`decks/connective_counts.strap` is already written against it, but
the implementation is a scheduling refactor of `execute()`'s result
channel rather than an instruction: word 7 gains a second writer in a
rule that already has one, and four successive fixes each moved the
conflict rather than removing it. `docs/NEXT.md` has the full
account and the route that should work. **Do this before A3**, which
cannot be tested without it.

**A3. IOCD CARD IMAGES ON THE SYSTEM TAPE.**

> **DONE 2026-10-22, and MCP read them.** `strap/prosa.py` puts five
> IOCD cards — one per channel `bsv/StretchIO.bsv` presents — at the
> end of the block printed p.15 line 24 places, so they land exactly
> at `X IN END` where printed p.17 line 8 points `$4`. The boot run
> processes all five and then prints, on the console,
> `<CR><RED>000760|0 INCORRECT CARD TYPE <EOM>` — printed p.19 line
> 25's own address, out of printed pp.7-8's error table.
>
> **A3a — DONE THE SAME DAY.** One IOD card terminates the scan, and
> its type field is three columns left-justified — settled by printed
> p.19 line 23's offset of twelve against Reference Manual printed
> p.65's "the contents of the accumulator left of the specified
> offset", which is one card column. The boot run now reaches
> **printed p.20 line 18's `XERR 20 BD,$ -YES *ERROR* NO CONSOLE`**
> with `X ERR AD` **zero** — no error site ran at all — and the
> console silent.
>
> **A3b — AND THE NEXT GATE IS A MISSING INSTRUCTION: TRANSMIT
> BACKWARD.** printed p.19 line 41 is `TB,3,0.0($11),0.0($13) -MOVE
> BIASED CTS`, and `StretchExecute.bsv` refuses it: `if (t.backward
> == 1 || t.swap == 1) ind = setOpInvalid(ind)`. Reference Manual
> printed p.30 specifies it ("modifier bit 55. A zero specifies
> forward transmission; a one specifies backward"), so it is an
> unbuilt arm and not an unknown. Without the move the channel status
> table is never relocated, which is exactly why p.20 cannot find the
> console it was told about. **Build the backward arm; SWAP is a
> different datapath and p.19 does not need it.**
>
> **A3b — BUILT THE SAME DAY, AND MCP TYPED A MESSAGE.** Three lines:
> `XmitXfer` carries the direction, `rl_xmit` decrements instead of
> incrementing when it is set, and the Transmit arm signs on
> `t.swap` alone. The CST relocates, p.20 finds the console, and the
> boot run ends with
> `<CR><RED> DATE OF IPL TAPE <CR>00 MONTH 00 DAY  <CR><EOM>` — five
> words out of printed pp.21-24's date routine. `X ERR AD` now holds
> printed p.3's `X ERR 05`, the shared I/O completion test, which
> printed p.7 line 12 maps to "UNSUCCESSFUL COMPLETION": a model
> question about what the console device leaves in the channel's
> status word, not a fixture one, because the message came out right.
> **CORRECTED BELOW THE SAME DAY: it is not the write.**
>
> **A3c — AND IT IS ONE GATE, NOT TWO: THE CONSOLE HAS NO SWITCHES.**
> The instruction `X7 3`'s `BRZ` returns to after the date message is
> printed p.21 line 24, `B,X IO`, and `X IO` is printed p.22 line 5:
> `RD(SEOP),0.0($15),X DCW 2` with `X DCW 2 = CW,X LR IN,3,0` — "GET
> IPL OPTIONS", **a three-word READ from the console**.
> `StretchExecute.bsv`'s `wrongUnit` guard excludes the console from
> `RD`'s legal units and sets `epgk` and `eop` — **control-word bits
> 19 and 22, both inside the five bits p.3's `CT0011` tests.** So the
> status bit above IS this read, and the arm's own comment said so
> before it happened: *"when the IPL needs the switches this is the
> line to change, and the capacity in StretchCore's rl_io is 3."*
>
> Reference Manual printed p.150: a console READ with the keyboard
> not enabled is "terminated when the **three words scanned from the
> switches** have been sent to the exchange", and the console's word
> weight is 3. Zero is a real configuration, not a stub, because
> printed p.22 line 12 is `KFI(BU,24),0,40 -NO TIME ENTERED`.
>
> **MEASURED, not just derived.** A 27th boot check reads `X IPL BS`
> — MCP's own copy of the control word, filled by printed p.3 line
> 23's `CCW,0($15),X IPL BS` on every I/O TEST — and it holds
> `0x008A920000000000`: EPGK and EOP on, every other status bit off,
> data word address `X DATE 1 + X DATE K`. The WRITE finished
> cleanly and the READ never started.
>
> **A4 — BUILT THE SAME DAY, IN FOUR PIECES.** `StretchIO.bsv`'s
> `switchImg` (three words, p.150's "word weight of 3"); `rl_io`'s
> `DevConsole` READ arm, *scanning* rather than consuming so nothing
> advances; a capacity of **3 on that direction only**; and the
> **`devIdx` origin**, which was missed and which the model caught in
> one word — a console READ left starting at `consolePos` (8, after
> the date message) begins past a capacity of 3, and the control word
> comes back `0x00870400000C0000`: End Exception on, data word
> address still `X LR IN`, count still 3.
>
> **MCP uses them, in BCD.** `X LR IN`'s first word ends the run at
> `0xAAAAAA00AAAAAA00` — nibble `1010` across bits 0-23 and 32-55 and
> nowhere else, which is `C22-6678-1` printed p.29's Time and Date
> key fields, filled by printed p.24 line 13's
> `LFI(BU,4),(2)1010,46  - BCD ZERO`.
>
> **An all-zero fixture cannot test an all-zero register**: the first
> injection — serve the console READ out of the card reader again —
> SURVIVED, both images being zero. The testbench now sets switch
> words 1 and 2 to markers, which MCP reads in and never touches
> (p.29's numeric switches), and the injection is caught in its own
> two checks.
>
> **A5 — IT FINISHED. 2026-10-23.** No error site runs, and the
> "PC 0" the run reported is `BE, 0.0` in untranscribed storage. The
> testbench's new `pc_trail` says the last non-zero program counter
> was half-word 2284 = **002166.00**, and printed p.37 line 45 names
> that address `S PRIME  SYN,$  - SAVED ADDRESS FOR PRIME ROUTINE`,
> with line 31 reading `S PR IN  VF,S PRIME  -ENTRY TO PRIME
> ROUTINE`. **MCP's IPL initialization ran printed pp.15-36 and
> handed off to the prime routine.** M3+ is closed.
>
> **A8 — AND MCP IS RUNNING THE UNCODE SUBROUTINE.** printed p.38
> line 4 IS 002166.00, and its name is `Y UNCOD`: the PRIME ROUTINE
> and the UNCODE SUBROUTINE are the same entry, which neither page
> says on its own. With p.38 in the image the class-column test on
> lines 6-8 passes — the card carries a `B` in the column C22-6728
> printed p.88 names — and the PC trail moves to **002422.00**,
> which is `S CA6`, the convert-to-six-bit-BCD routine line 12
> calls. Thirty-six rows, bit-exact on the first run; fourteen of
> its nineteen symbols are PREDICTIONS about pages not yet opened.
>
> **A10 — AND MCP EXECUTES A SWAP, 2026-10-23.** printed p.40 lines
> 24 and 28 are `SWAPI,3,$11,Y UX SAV`, three words from the UNCODE
> subroutine's normal exit, and the page carries its own control:
> line 33 is `TI,3,Y UX SAV,$11`, the same three words going the
> other way, printing `A0` where the SWAPs print `E0`. Lines 23-29
> are the REEL card's handler, which swaps three index registers out
> and swaps them back — which is what a two-way interchange is for.
> **Four files said "nothing in the corpus executes one" and all
> four are corrected.** The run does not reach p.40 yet (`S CA6` on
> p.43 comes first), so the refusal stands and the T3 injection
> still survives — with an expiry date.
>
> **A11 — AND THE PAGES CLOSE ON S CA6, 2026-10-23.** printed pp.41
> and 42 are transcribed. p.41 defines **fourteen** of the
> forty-three symbols pp.38-40 had been SYNning, every one where
> those pages said — including `Y UTOE`, which p.40 read off a VFL
> left half as the bit address 002334.64 and p.41 computes as
> `Y UCBF1+.372`, a decimal bit offset: two pages, two notations,
> one bit. p.42's last datum ends **exactly** at 002422.00, which is
> `S CA6`, the address printed p.38 predicted four pages earlier and
> the one the PC trail has been stopping at. The image is now
> contiguous from 000621 to 002421, and **printed p.43 holds `S CA6`
> itself** — the next page, and the one the run has been waiting
> for.
>
> **A18 — >>> MCP ACCEPTS ITS IOD CARD, AND THE BLOCKER WAS A STORE
> THE MODEL REFUSED, 2026-10-24. <<<** Every A-item from A12 on has
> ended "and MCP still rejects the card". It does not any more, and
> the reason was not on the card and not in the tape layout — it was
> in `bsv/StretchExecute.bsv`.
>
> MCP's Hollerith-to-BCD converter (printed p.43) stores six bits at
> a time and advances six bits at a time, and **sixty-four is not a
> multiple of six**: character ten of every card lands at bits 60-65
> and straddles the word boundary. The ST arm refused any crossing
> field, and because a suppressed VFL operation also skips its
> progressive index advance, the output pointer stuck at bit 60 and
> every later character was refused at the same place. **`IOD`
> arrived as `I`** — ten characters out of eighty — printed p.38 line
> 26's compare against `Y IOD MK` failed, and MCP left through
> printed p.25 line 44's `B,X 223  -NOT IOD OR REEL CARD`.
>
> The crossing store is built (`StretchStorage.writeWordTail`,
> `insertFieldBitsPair`), and the card's type field is now
> bit-for-bit the mark MCP tests it with. **`X ERR AD` is zero
> because no error site runs**, where for three A-items it held the
> address of one. Five swaps execute where one did, printed p.40's
> `Y REELC` among them, and the run reaches **printed p.54's TAPE IOD
> ROUTINE**.
>
> **WHAT A3 LOOKS LIKE NOW.** A3's remaining piece is unchanged —
> getting IOD/REEL/MCPP cards onto the system tape the way the real
> system did, rather than preloaded by a testbench — but the card
> that piece would deliver is now one MCP accepts, which it was not
> before. The run's new end is `L NORM`, a `SYN` on printed p.54 for
> a symbol defined on a page not yet transcribed: **printed p.55
> onward is the next transcription, and the page defining `L NORM` is
> the one to find first.** `docs/NEXT.md` has the measurements.
>
> **AND THAT PAGE IS printed p.58, FOUND THE SAME DAY BY BISECTING
> THE LOCATION COLUMN.** printed p.57's last compiled line (38) is
> `003237.00 | 003237.50 00 | B,L NORM` — a branch to the very next
> half word — and printed p.58's first (line 5) is
> `003237.40 | 002571.00 80  000023.20 E0 | L NORM  SWAPI,8,L...`,
> with line 6 `B,2.0($15)`. It is a NORMAL RETURN: restore eight
> indices by swap and return through `$15`, the same linkage printed
> p.43 line 53 uses. p.54's `SYN,(8)3237.40` for it is confirmed to
> the bit. **Printed p.58 is the next page to transcribe.**
>
> **A19 — printed pp.55, 56, 57 AND 58 ARE IN THE IMAGE, AND
> `prosa.py` IS WHY, 2026-10-24.** p.58 was transcribed and could not
> join: the record then had a hole at 003106-003236 and `prosa.py`
> refused it, because the only legitimate hole is a reservation
> proved by a `DR` in the listing. Three untranscribed pages are not
> that. So the three were read rather than the check weakened, and
> **printed pp.54-58 are now contiguous to the bit** — 123 rows, 122
> bit-exact first try.
>
> **The run goes THROUGH `L NORM` now instead of stopping at it.**
> Nine swaps execute where five did; the trail reaches half-word 3970
> = 003701.00, which printed p.27 carries as `T ASIGN`, a stand-in
> for a page around printed p.65. `X ERR AD` is still zero.
>
> **A3's remaining piece is unchanged** — IOD/REEL/MCPP cards onto
> the system tape the way the real system did — but the REEL card's
> own routine is now transcribed (p.56 line 5, `L REELR`) and its two
> exits are the dispatcher's two returns. When A3 lands, the code
> that consumes its card already exists in the image.
>
> **A21 — >>> MCP WALKS, SORTS AND SCANS ITS OWN UNIT TABLES,
> 2026-10-25. <<<** printed pp.66-73 are transcribed and in the
> image, and the run no longer stops at `T A9`. p.72 line 4 IS that
> address, under the heading **MACHINE CONFIGURATION CHANGE / ADJUST
> THE NECESSARY TABLES** — so the fixture's machine reports a
> configuration change and MCP walks the whole channel status table
> adjusting it. **The step count is the tell: 6.05 million before
> p.72, 22.04 million after**, because p.72 line 51 is
> `CB+,T IXF,T A9A`, a count-branch over the entire table.
>
> p.73 then **sorts** it: lines 8-18 are a two-deep bubble sort over
> the multi-unit count table, and lines 25-36 are the MULTI UNIT
> SCAN. The PC trail moves 004215.00 → 004263.00 → **004360.00**,
> and the step count barely moves for p.73 (22,045,771) because its
> loops are over a table this fixture's machine hardly fills.
>
> **And 004360.00 has a name: it is `T AREJX`.** printed p.66 line 16
> (`BB,T RJECT(T IXE),T AREJX` — *IF PP WAS REJECTED*) and printed
> p.71 line 47 (`BXF,T AREJX` — *NOT OVERLAP ASSIGNED*) both branch
> there, and both decks have carried it as a stand-in at 004360.0
> since they landed. The run branches to it and stops because the
> page that holds it is not in the image — the same way it stopped on
> 004263.00 before p.73 landed.
>
> **printed p.74 holds it, at its line 55, and the trail then moved
> by exactly two half words.** `T AREJX`'s two rows —
> `LVI,T X1,T MESSY` and `SV,T X1,0.0(T IXE)` — ran, for 424 more
> steps, and the run stopped on **004361.00, printed p.75 line 1**
> (`T AREJ R,T IXA  -RELOAD IX`).
>
> **And printed p.75 is the dispatch table, which MCP then USES.**
> The run walks the reject path — clearing the reel slot, the
> assigned bits and the mount bits — counts `T IXA` down through
> line 36's `CB+,T IXA,T AREJ1`, falls out at line 40's `B,T L` and
> dispatches to **`T PICA` at 004604.00**, 703 steps later. p.75
> line 50 is that exit, and its comment is *NOT OVERLAP JOB NOT
> ASSIGNED*.
>
> Nine of p.75's labels were already stand-ins in pp.66-74 and all
> nine agree — including `T M` (004422.00) and `T N` (004422.40),
> the two halves of one word, which p.72 line 31 and p.73 line 32
> reach by the same test on different index registers.
>
> The image now holds printed pp.15-75 gapless: 58 pages, 453
> stand-ins checked, 260 agreeing SYNs, 35 symbols still external —
> **a count predicted exactly before the build** (39 − 9 placed + 5
> new). **`T PICA` is printed p.80 line 4**, so printed pp.76-79 lie
> between and the merge needs all four before p.80 can join.
>
> **printed p.76 has landed** (59 pages, 457 stand-ins, 31 external,
> predicted exactly) — a data page of message buffers for *A PRINT
> SUB-ROUTINE THAT WILL PRINT ASSIGNMENTS*, which confirms four
> stand-ins including `T MESSY` at 004451.00 and `YSCRBT` at
> 004455.03, the latter down to the BIT. Only seven of its rows
> print machine code; the other check is that all seventeen of its
> labels land on their printed locations, which they did on the
> first assembly. The trail does not move — the run never executes
> there — but the step count rises to 22,047,265 because the IPL
> TRANSMIT moves thirty more words.
>
> **printed pp.76-79 have all landed.** p.76 is the print
> sub-routine's message store (checked by counting: seventeen labels
> on their printed locations); p.77 is `T SCRIB`, where four of
> p.75's ten dispatch exits go, and it uses printed p.47's DECODE
> LINKAGE FORMAT for real; p.78 converts the channel and unit fields
> and carries four rows with a `$` before the operation that **no
> IBM source describes** — measured four-for-four as bit-neutral and
> documented as dropped, not explained; p.79 writes the three
> messages and is what p.76's counting was checking for.
>
> **A22 — >>> MCP's ASSIGN ROUTINE RUNS TO ITS OWN RETURN, AND MCP
> HALTS THE MACHINE ON PURPOSE, 2026-10-25. <<<** printed p.80 is
> `T PICA` and the end of ASSIGN. Its line 30 restores twelve index
> registers with `SWAPI,12,$1,T ASAVE` — **byte for byte the same
> instruction printed p.65 line 6 saved them with**, fifteen pages
> back, because `SWAP` is an exchange — and line 31 returns through
> `$15`.
>
> **The return was predicted before it was run.** printed p.27 is
> ASSIGN's caller, so `$15` holds X242 = 001467.00 and the return
> lands at 001470.00, p.27 line 11. `X ERR AD` now holds
> **001471.40**, which is what p.27 line 12's `SIC,X ERR AD` stores
> — the path confirmed to the instruction.
>
> p.27 line 13's `BZXCZ,XERROR` **is taken**: the fixture's machine
> cannot satisfy the assignment. The run enters the IPL bootstrap's
> error routine at `XERROR` (000133.00) and **halts at 000167.40**,
> which assembles `000167.44 00` — `BD,$` — and is the last half
> word of `X6ERR`, the routine printed p.5 branches to with
> *EXHAUSTED ALL CHANNELS*.
>
> So the run no longer ends by falling into unwritten memory. **It
> ends on a halt MCP chose, in a routine MCP wrote, having recorded
> where the decision was made.** `pc_check` has read 0 for the whole
> life of this testbench and now reads 239: the instruction counter
> is sitting on the halt.
>
> The image is **63 pages gapless, 509 stand-ins checked, 306
> agreeing SYNs, 27 external** — printed pp.65-80 being MCP's ASSIGN
> routine entire.
>
> The image holds printed pp.15-73 gapless — 56 pages, 432 stand-ins
> checked against their definitions, 218 agreeing SYNs, 41 symbols
> still external.
>
> **One operation arrived with p.73 that no page had used**:
> `M+1`, add one to memory (line 55), compiling `004000.22 B0`
> against p.72 line 26's plain `M+` at `010000.20 90`. The encoding
> model it confirms — a VFL operation's low four bits in the byte's
> high nibble, its high bits in bits 22-23 of the second group —
> covers the whole of `opcodes.VFL_INT_CODES` without a change to
> it.
>
> **A20 — >>> MCP EXECUTES ITS ASSIGN ROUTINE, 2026-10-24. <<<**
> printed pp.59-65 are transcribed and in the image, and the run no
> longer stops at `T ASIGN`: p.65 line 6 IS that address, and the row
> is `SWAPI,12,$1,T ASAVE  -SAVE INDEXES`. MCP saves twelve index
> registers into p.61's fifteen-word save area, reads the caller's
> `XW` through `$15` exactly as p.59's LINKAGE FORMAT page says it
> will, resets its indicators, and branches on a
> machine-configuration change to `T A9` at 004215.00.
>
> **Two of the seven pages cost nothing**: p.59 is documentation and
> p.60 is six SYN cards the listing prints `NULL` for. The image now
> holds printed pp.15-65 gapless — 48 pages, 335 stand-ins checked,
> 88 agreeing SYNs.
>
> **printed p.66 onward is next**, and the run names its own target.
>
> **A17 — PRINTED pp.47-48, AND THE DECODE PROGRAM'S LINKAGE IS
> PRINTED IN FULL, 2026-10-23.** printed p.47 **compiles nothing**:
> twenty-three lines, of which the only non-comment is line 1's
> `SLC,$` at 002556.67 — where printed p.46's `Q BLNK` ends, to the
> bit. The rest is **THE DECODE PROGRAM LINKAGE FORMAT**, written out
> as a worked call:
>
> ```
>         LVI,$15,X
>         B,LDECOD
>   X     VF,A          LET A = FWA OF THE BREAK DOWN AREA
>         CF,B          LET B = THE MODE
>                         ZERO = OVERLAP MODE
>                         NOT ZERO = NOT OVERLAP MODE
>         VF,C          LET C = THE RETURN DISPOSITIONS
>         BEW,$   ERROR RETURN
>         BEW,$   NORMAL RETURN
>                       SEE THE DISTRIBUTED WRITE - UP
> ```
>
> So `L DECOD` is handed the area `S BRK8` filled, a mode, and a
> disposition list. `mcp_image.py` names p.47 in `NO_DECK_PAGES` so
> the gap in the range cannot be mistaken for a page someone forgot.
>
> **printed p.48 is that program's STORAGE** — ten self-refilling
> index words, a swap area of eight more, eight index-register SYNs
> and a block of counters, 002557 through 002601. Nothing on it is
> executable, and the boot run confirms the part that matters: the
> trail stays at 239 and every check passes.
>
> **THE STEP COUNT MOVES AND IT IS NOT A SIMPLE FUNCTION OF THE IMAGE
> SIZE**, which is worth recording because the obvious reading is
> wrong. p.48 adds nineteen words and costs **+1,033** clocks;
> printed p.49 adds ten more and costs **−692**. A first guess
> ("that is the extra tape words being read") fits the first and not
> the second, so the step count is NOT a tape-length meter and should
> not be read as one. What it is a meter for is still open; the
> trail and the checks are what the boot is judged on.
>
> **AND THE CARD TYPES ARE NOW DOCUMENTED FROM THE MANUAL.**
> `C22-6728` printed p.88: *"Three types of control cards are used:
> 1. I-O Configuration Definitions (IOCD) 2. MCP IOD's (IOD) 3. MCP
> Parameters (MCPP)."* MCPP's own fields are given — cols. 10-13
> `MCPP`, cols. 14-17 a mode of `OFFLINE`/`ONLINE`/`BYPASS` — and the
> IOD card's are not, because an IOD "perform[s] the same function
> for MCP as [it does] for the problem program". printed p.25 line
> 51's comment names the same three: *"TEST 12 ZONE OF THIRD LETTER
> IN IOD, REEL OR MCPP TYPE FIELD"*.
>

> **A16 — FORWARD SWAP IS BUILT, BECAUSE THE NEXT STEP NEEDS IT,
> 2026-10-23.** printed p.40's `Y REELC` — the REEL-card handler —
> executes two `SWAPI`s, so a REEL card cannot be the fixture's first
> card until `SWAP` works. An **IOD** card can: `Y IODC`, printed
> p.40 lines 14-22, does not swap. That ordering is the reason the
> model work came before the fixture work.
>
> Five blocks in `decks/swap_scope.strap`, every expected value
> computed from Reference Manual printed p.30 before the arm existed.
> Block 1 is IBM's own `jb_ax4b` routine 1246 TEST 2C, transcribed
> since the I-Box 4 work and until now **encoding-checked only**.
> Block 4 overlaps the two areas by one word, which is the only way
> to see the order the words are exchanged in — an injection that
> reverses that order passes every other block and fails block 4
> alone, with the hand-computed `3 1 2`.
>
> **AND THE BOOT WAS NOT UNCHANGED, which is the finding.** The step
> count moved from 6,036,053 to **6,036,135**, so rather than
> theorise, `StretchCore` was made to announce every swap that
> starts. The boot prints exactly one line — `SWAP started at
> half-word 2649, 6 words` — which is **002454.40, printed p.43 line
> 53's `Q FIN  SWAPI,6,Q SAV,$1  -RESTORE INDEXES`**. MCP executes
> one SWAP, and this project said three times that it executed none.
> `op_trail` counts RISING edges of OP and that refusal was raised
> while OP was already high, so it left no edge. Every check still
> passes and the run still stops at 000167.40.
>
> **The whole of the 82 is the arm**, counted rather than estimated:
> `rl_xmit` reports "SWAP finished, 82 clocks" and the step count
> moved by exactly 82, so MCP's execution after `Q FIN` takes the
> same clocks whether `$1`-`$6` were restored or not. Two new boot
> checks read `Q SAV`, which the SWAP exchanges with `$1`-`$6`, so
> the one real swap is observable in storage and not only in a
> `$display`.
>

> **A15 — THE TABLES ARRIVE AND MCP STILL REJECTS THE CARD, IN HALF
> THE STEPS, 2026-10-23.** printed p.46 is not just more code: it is
> the DATA the breakdown routine runs on. Until it was transcribed,
> `Q CMA`, `Q BLNK`, `Q SKIP`, `QCOUNT` and `QW CF9` were externals —
> the merge kept a stand-in for each ADDRESS and emitted **no storage
> at 002547-002556**. So `S BRK8` had been comparing every input
> character against `Q CMA` = 0, which is the BCD **blank**, not a
> comma; adding `Q SKIP` = 0 instead of sixteen bits between output
> fields; counting with `QW CF9`'s count field 0 instead of 9; and
> saving its index registers into words that were not there.
>
> **The run changes and the change is the measurement: 12,847,130
> steps to 6,036,053.** Less than half. With real tables the routine
> does its work and stops looping on a comma it could never find.
>
> **AND IT STILL REJECTS THE CARD.** `mcp_x_err_ad` is the same
> 001441.40, the indicators are the same, the stop is the same
> 000167.40. That was the prediction worth getting wrong: the missing
> tables were a plausible cause of printed p.25 line 44's "NOT IOD OR
> REEL CARD" and they are not the cause.
>
> **AND THE ANSWER IS THAT MCP IS RIGHT.** Five branches reach
> UNCODE's `Y UER`; the one that fires is printed p.38 line 41, the
> fall-through after line 39's `K(BU,48),Y RELMK  -TEST FOR REEL
> CARD`. Line 8's "IF NOT A B GIVE ERROR RETURN" passed — measured,
> because line 12 is `BD,S CA6` and the run reached it. The card the
> fixture punches is a class-B card whose TYPE is **IOCD**, and
> printed p.25 line 41's parameter word says "EXPECT IOD AND REEL
> CARDS". **The bug is in the fixture, not in MCP and not in the
> model.** `NEXT.md` has the chain and the one gap left open in it.
>

> **A14 — MCP RUNS THE WHOLE UNCODE PATH AND REJECTS THE CARD,
> 2026-10-23.** printed p.45 is THE BREAKDOWN ROUTINE and its line 10
> is `S BRK8` at 002502.00 — the address printed p.38 predicted seven
> pages earlier and the one the PC trail had been stopping at, on a
> zero word. With it in the image the run goes **more than twice as
> far**: 6,028,291 steps to **12,847,130**, ending at half-word 239 =
> **000167.40**, which is printed p.6 line 1's `BD,$  -LOOP`.
>
> THAT IS MCP'S OWN ERROR STOP, not a crash. The chain is printed on
> three different pages and reads end to end:
>
> * printed p.25 line 36 `B,Y UNCOD` enters the UNCODE routine with a
>   parameter block that says "EXPECT IOD AND REEL CARDS".
> * UNCODE converts the card (printed pp.42-44's tables), breaks it
>   into fields (`S BRK8`, printed pp.45-46) and returns through one
>   of two exits.
> * It takes line 44's, **`B,X 223  -NOT IOD OR REEL CARD`**.
> * `X 223` is line 46: `SIC,X ERRAD` / `B,X ERROR  -ERROR IN UNCODE`.
> * The bootstrap's error routine ends at printed p.5 line 56,
>   `X6ERR  TI,1,X ERRAD,$R  -DISPLAY ERROR ADDRESS IN CE CONSOLE`,
>   and p.6 line 1 loops.
>
> `X ERRAD` holds **001441.40**, which printed p.25 line 48 names
> `X 224` — the half word after the `SIC`/branch pair, which is what
> `SIC` stores (RefMan printed p.41: the two are one instruction).
>
> **SO THE NEXT QUESTION IS WHY THE CARD IS REJECTED**, and it is the
> first time this project has had MCP make a decision about its input
> and say so. The fixture punches an **IOCD** card and printed p.25
> is looking for an **IOD or REEL** card, so the first thing to
> establish is whether this path should be reached with this fixture
> at all — see `NEXT.md`.
>
> **UPDATE 2026-10-24: UNCODE WAS HANDED THE FIXTURE'S IOD CARD.**
> `$4` and `$7` both hold **005601.00** at the end of the run, which
> is the terminator IOD card's slot (`X IN END` = 0o5466, six cards
> fifteen words apart), and `$14` is `X 222A`. The gap flagged in
> commit `c6e3e60` is closed by measurement. `NEXT.md` has the
> register dump, a mechanism claim it corrects, and the new open
> question: the break-down output is **not** at `2.0($7)` where
> printed p.25 line 43 points.
>
> **AND THE SWAP REFUSAL SURVIVES, MEASURED THIS TIME.** p.45 lines
> 47-49 are three `SWAPI`s under `Q 2BIG`, the oversized-field path.
> `tests/gen_tb.py`'s new `op_trail` says the OP indicator is raised
> **once** in the whole run, at half-word 1304 = **001214.00**, in
> printed p.24's TIME CONVERSION — and a **control run with p.45
> taken back out of the image** raises it at the same address. So no
> `SWAP` executed, and that is a result rather than a reading. The
> refusal has six documented callers now: two on printed p.40, one on
> p.43, three here.
>
> **A SEPARATE REFUSAL WAS FOUND BY THE SAME TRAIL**, at 001214.00,
> and it has been in every run since printed p.24 joined the image
> without anything showing it. Which instruction it is, is open.
>

> **A13 — PRINTED p.44, AND THE RUN SAYS THE TABLES ARE LIVE,
> 2026-10-23.** p.44 is THE CHARACTER LOCATOR TABLES and THE TABLES,
> and it defines all four of the stand-ins printed p.43 had to SYN:
> `Q FLD` 002456.00, `Q` 002465.00, `Q SAV` 002472.00, `Q TB`
> 002500.00. Not one moves. Its last datum ends at **002501.71**,
> which A9 recorded as printed p.45's opening address before this
> page was rendered.
>
> THE PC TRAIL DOES NOT MOVE, and that was predicted before the log
> was read: p.44 is data, with no entry point and no executable row,
> and p.43's loop branches on `$LZC` and the `KFI` punch tests, none
> of which touch `Q`. The trail stays at **2692**, `S BRK8`, whose
> body is on printed p.45.
>
> WHAT DOES MOVE IS THE STEP COUNT: 6,028,051 before p.44, 6,028,291
> after. Two hundred and forty more steps to reach the same address.
> `Q FLD` and `Q` used to be past the end of the image, so p.43 line
> 46's `LVE` chain and line 47's `LF(BU,6,6),Q($6)` were reading
> zeros; now they read real BCD and the conversion loop runs
> differently on the way. That delta is the measurement that the
> tables are being used — there is no other page in the image whose
> addition could have changed the count.
>
> `mcp_indicators_word11` stays at `0x9240`, which was the other
> half of the prediction and the less interesting outcome: `RZ` was
> already set and the table going non-zero did not clear it.
>
> AND `UNTAIL` ARRIVES, making MCP's tailing two levels deep and
> NESTED. C28-6129 printed p.37 gives `TAIL, (n)DOG` with `(1)` the
> default and printed p.38 says an untail "will untail all levels up
> to and including the level specified". So printed p.2 line 10's
> `TAIL,(2)G` covers the whole program at level 2, p.43 line 9's
> `TAIL,A` opens level 1 over these two pages, and p.44 line 35
> closes level 1 and leaves G standing. Nothing before had shown the
> second level in use.
>

> **A12 — MCP RUNS S CA6 AND CALLS S BRK8, 2026-10-23.** printed
> p.43 line 5 IS 002422.00, `S CA6` — the address printed p.38
> predicted five pages earlier and the one the PC trail had been
> stopping at. With p.43 in the image MCP executes it and the trail
> moves to **002502.00**, `S BRK8`, printed p.38 line 17's "BREAK
> CARD INTO FIELDS", predicted by the same page and sitting on
> printed p.45 line 10. MCP has converted a system card from
> Hollerith to BCD and called the routine that breaks it into
> fields.
>
> `TAIL` appears on line 9, and `docs/NEXT.md` §5x predicted it
> would be **inert** for a single-program assembly — written
> 2026-10-17, before any page using it had been opened. First test,
> and it passes: the deck writes the line as printed, `strap_asm.py`
> discards it, and all forty-three rows match.
>
> **A9 — THE NEXT FIVE PAGES, AND WHY FIVE.** `S CA6` is on printed
> p.43 (p.42 ends at 002417.30, p.45 opens at 002501.71), and
> `mcp_ipl_image()` requires the image to be contiguous — a hole
> becomes a zero word, and a zero half-word is BRANCH ENABLED to
> zero. So printed pp.39-42 must be transcribed before p.43 helps.
> Five pages, in order.
>
> **A6 — AND PRINTED p.37 IS TRANSCRIBED**, bit-exact on the first
> run, 51 checks. It is a different source deck (card sequence
> restarts at 13000001) sharing the LOCATION counter, and it defines
> **twenty-one** of the forty-four externals pp.15-36 had been
> SYNning — every one decoded out of an instruction on one of nine
> earlier pages. merge(): externals 44 → 23, stand-ins checked
> 253 → 163, all agreeing. It also corrected `COMM_REGION_WORDS`
> from a derived 15 to IBM's own **14** (line 9's `S COM SZ`
> compiling to `000016.00+`), and taught the assembler that an
> omitted byte size is **eight** (C28-6129 printed p.16, "byte size
> is treated modulo 8").
>
> **A7 — AND THE REGION'S FINAL STATE IS SIX-EIGHTHS EXPLAINED.**
> printed p.15 lines 20-21 are `LC,$0,X BUFER+.32($9)  -GET SIZE OF
> COMM REGION` and `T,$0,X BUFER($9),S MCP  -MOVE COMM REGION`: a
> direct-count TRANSMIT whose count MCP loads out of the record, so
> the fixture's block is written over the real one, 002150 through
> 002163. **The fixture's descriptor field and IBM's own `S COM SZ`
> are the same thirty-two bits** — `LC` takes a half-word's 31:14,
> `comm_descriptor` writes `size_words << 14`, and p.37 line 9
> compiles `0x00038000` whose 31:14 is 14. The move covers
> 002150 **through 002165** — `0o2165 - 0o2150 + 1` is `0o16` — so
> the whole region, `S DATE` and `S TODAY` included. Confirmed by
> moving the boundary: a two-word block clears exactly two words.
>
> The communication region is populated on the way —
> `S YCOCH` holds **35**, which is `chanConsole`, and the decoding is
> not load-bearing: printed p.21 line 5 loads `$15` from it and every
> console WRITE addresses `0.0($15)`, so the date message coming out
> *is* the proof. `S MARK`, `S MCP`, `S XCHAN`, `S MAXRN`, `S DKMCP`
> and `S SYRFT` are all non-zero too. **`S YPRCH` holds the same 35
> and that is unexplained** — the IOCD deck puts the printer on
> channel 33 — so it is flagged, not interpreted. **Printed p.37, "THE COMMUNICATION REGION FOR MCP",
> is the next transcription**, and `pc_check=0` is what will notice
> when it lands.
>
> `strap/iocd.py` is the card builder, shared with
> `tests/gen_mcp_p17_tb.py`.

~~An IOCD card deck for the reader.~~ **CORRECTED 2026-10-19 before
anything was built on it** — see `docs/mcp_io_tables.md`. The IOCD
cards are not read from a 7503 at initialization: `C22-6678-1`
printed p.29's six-step operator procedure takes the master system
TAPE plus console binary keys and mounts no deck, printed p.17
SEARCHES `X BUFER` rather than issuing a card read, and printed p.13
line 38 names that buffer "SLOTS LEFT FOR IOCD + IODS". They are card
IMAGES placed on the tape when the system was built, which is what
the off-line IBM 1401 is for.

So A3 is about the tape's content.

**THE CARD'S FIELD MAP IS NOW DERIVED, 2026-10-21**, from p.17's own
increments rather than from an outside source — the same method the
PROSA dictionary's shape got from printed p.4. Under progressive
indexing the effective address IS the index register's value and the
instruction's address field is the INCREMENT, so the walk down a card
reads straight off the rows that do it:

| offset | len | field | instruction | advance |
|---|---|---|---|---|
| 0 | 8 | card type | `CT0111(V+I)(BU,8), 1.44($4)` | 108 |
| 108 | 48 | IOCD identifier | `L(V+I)(BU,48), .48+.2($4)` | 50 |
| 158 | 7 | tens column | `CT0011(V+I)(BU,7), .12($4)` | 12 |
| 170 | 16 | units column | `CT0011(V+I)(BU,16), .22($4)` | 22 |
| 192 | 12 | equipment letter | `L(V+I)(BU,12), .24($4)` | 24 |
| 204 | 1 | channel available | `BB, .12($4)` | — |

and two more facts fall out:

* **The hunt's test falls on the identifier's leading bit.** Line 13
  is `BB, 1.44($4)` commented "-IF ZONE BIT OF IOCD", and 1.44 is 108
  bits — exactly where the identifier starts. So `X IOCD` must have
  its top bit set.
* **The hunt steps a whole word.** `CB+` is "Add one in bit position
  17" and bit 17 of a 24-bit bit address is 64 bits, which is what
  line 12's "-TEST 14 WORDS FOR FIRST IOCD" means.

`decks/mcp_p17_card.strap` runs the whole per-card path — hunt,
identify, convert, look up — over a synthetic card built to that map,
and the equipment table's 29-bit entry layout is derived the same way
(`decks/mcp_p17_equipment_code.strap`).

**WHAT IS STILL INVENTED**, and must stay labelled: the card's
CONTENTS, `X IOCD`'s 48-bit pattern, and `X EQP T`'s ten entries. All
three live on untranscribed pages.

> **TWO OF THE THREE HAVE SINCE CROSSED THE LINE.** `X IOCD` is now
> the four characters punched through `C22-6678-1` Appendix F, and
> **`X EQP T` IS PRINTED p.35, TRANSCRIBED 2026-10-22** —
> `decks/mcp_bootstrap_p35.strap`, nine entries, not ten.
> `tests/gen_mcp_p17_tb.py` reads it instead of inventing it and all
> four of its modes still pass. What remains invented is the card's
> contents.

**AND THE PAGE ITSELF NOW EXECUTES, 2026-10-21.**
`tests/run_mcp_p17.sh` runs `decks/mcp_bootstrap_p17.strap` — the
bit-exact transcription, not a paraphrase — against a synthetic card
built to the map above. It clears the working area with a 1000-word
TRANSMIT, hunts for the card, identifies it, converts the channel
number to 35, presets 64 CST entries, indexes to the right one,
clears the not-available flag, looks up the equipment code and stores
it. The entry for channel 35 comes out `0x400000600`: available, not
assigned, equipment code 6.

> **The 6 was invented and is now 8.** `X EQP T` is printed p.35,
> transcribed 2026-10-22, and it gives TAPE octal 10. The entry the
> testbench reports is `0x400000800` where this paragraph says
> `0x400000600`; nothing else in the sentence changed.

**The CST's one-word-per-channel indexing is derived too.** Line 37
takes the channel out of `$R` — word 9, the accumulator's right half,
where the conversion left it at offset 46, i.e. IBM bits 12-17 of
that word. `LV` copies bits 0-24 into the value field, whose address
part is bits 0-23, so the address comes out `channel << 6`: one word
per channel, which is what makes line 22's "preset 64 entries" and
line 20's `64.0` to the UST base consistent.

**Two fixture traps worth knowing**, both found by running it:
* **The harness's fill pattern is card-shaped.** Unwritten core is
  `0xAAAA...` and bit 44 of that is SET, so `BB, 1.44($4)` finds a
  card in uninitialised memory on its first test. The buffer has to
  be explicitly zeroed — standing in for the rest of the assembled
  system that would really be there.
* **Channel-available is active-low.** Line 43's `BB` branches AWAY,
  past line 44, when the card's bit is ONE; the row commented "-YES *
  CHANNEL AVAILABLE FLAG TO ON" runs only when it is ZERO.

**>>> AND PRINTED p.19 IS TRANSCRIBED, 2026-10-21 — 46 rows,
bit-exact. <<<** The disk/console half of the IOCD processing, plus
the move of the status tables into upper storage. It is NOT yet in
the running testbench; see `docs/NEXT.md` for the one trap that must
be handled in the commit that adds it (`X18` and `X19` are both
addresses the generator currently plants halts at, and both are now
real instructions).

Both forward references into the page were recovered from encodings
before it was opened and both are exact: `X18` = `000740.40` off
p.18 line 2's branch field, `X19` = `000756.40` from p.17's indicator
encoding.

**p.18 IS NOW RUNNING WITH p.17, 2026-10-21, so the test is the card
LOOP and not one pass through it.** p.18 starts at `(8)713.0`,
contiguous with p.17's last row at `000712.00`, and ends with `B,
X131` — back into p.17 line 26. They were always one program; they
are now run as one, and the run exits at `X 19`, the row the page
itself comments "X 19 IS THE NORMAL END", which is the loop running
out of cards.

**THE CARD STRIDE IS A PUNCHED CARD.** p.18 line 43 is `V+I, $13,
15.0` — advance to the next card by FIFTEEN WORDS. Fifteen 64-bit
words is 960 bits, and 960 = 80 columns × 12 rows: one IBM card as a
bit image, with nothing left over. The field map above was derived
from the increments WITHIN a card; this is the number that says a
card ends where a card ends. It is also the first hard constraint on
what the IOD cards on the tape have to look like, which is the rest
of this item.

**THE 29TH BIT OF AN EQUIPMENT ENTRY IS A TAPE FLAG, NOT A SPARE.**
The entry was derived from p.17 lines 46-54 as 24 bits of Hollerith
letter + a 4-bit code + 1 spare. p.18 line 2 is `BZB, -.1($1), X18`,
commented "-TAPE EQUIPMENT TYPE ENTRY", and `X18` is `(8)740.40` —
the empty low half of p.18's last word, i.e. the first instruction of
**untranscribed p.19**. So p.19 is where tape units are handled, and
the structure's own page is still missing while the second program to
read it has now named its last field.

**THE UNIT LOOP RUNS TOO, as a second mode of the same test**
(`run_mcp_p17.sh StretchMcpP17UnitsTb units`), and every check passed
on the first run. **A UNIT IS A PUNCHED COLUMN**: p.18 line 13 reads
twelve bits and advances twelve, so a unit entry is twelve rows — one
column — which the 960-bit card stride confirms from the other end. A
**UST entry is one word**, derived twice: X15 1/X15 2 write bits .27
.28 .29 .39 of `($15)`, and `CB+` steps `$15` by one word. The two
synthetic units are punched on different rows on purpose, so the two
UST words differ in exactly bit 28 and the branch routing is measured
rather than read off comments that contradict it.

This is also the run that exercises **`-(BU,18)`, the unsigned
subtract Figure 12 caught on printed p.61** — lines 34-37 compute
8 − (what is left of the counter) and store the unit count in CST
bits 59-62. The no-units mode cannot reach it. So the repair is now
tested by MCP and not only by IBM's worked example.

**A THIRD MODE CLOSED THE LAST BRANCH: EVERY BRANCH OF PRINTED p.18
HAS NOW BEEN EXECUTED.** `units8` punches eight columns, so `CB+`
runs the counter out and falls into line 30's `CM1111(BU,1), .59($3)`
instead of the subtract. The two arms write the same field and the
VALUE cannot tell them apart — the subtract gives 8 − 0 = 8, exactly
what line 30's single bit gives — so two further columns are punched
past the eighth and never read. That, and nothing else in either
run, is what separates the arms; the injection that blanks the eighth
column makes the field read 7, which only the subtract can produce.

**>>> AND THE TABLE ITSELF IS PRINTED: `C22-6728` printed p.246,
"APPENDIX A — SYMBOLIC I-O CONTROL TABLES", Figures 137-138. EVERY
BIT DERIVED FROM pp.17-18 IS A NAMED FIELD ON THAT PAGE. <<<** The
opening paragraph is this item's own description — "The tables are
constructed by the Initializer program at IPL time **from IOCD cards
defining the I-O configuration**" — and it states what `CB+`'s
one-word step was used to derive: "An entry in these tables consists
of one word."

CST: bit 25 `SCHAVL`, 27 `SMULTI`, 29 `SUNASG`, 0-26 `SUNAA`
("Address of Unit Status Table"), 52-55 `SEQUIP`, 59-62 `SUNITK`.
UST: 27 `SDISPO`, 28 `SUNAVL`, 29 `SUNASG`, 39 `SSEL`. Ten for ten,
and the printed names are the listing comments' own words —
disposition, select, unit available. Where Figure 138's tick labels
are too coarse to fix a field's right edge, MCP's own writes settle
it: `SUNITK` must be exactly 59-62, because line 30 sets one bit at
`.59` and calls the result eight.

So A3's remaining question is narrower again. The TABLES are
specified; what is still unlocated is the IOCD CARD that feeds them.

**AND THE CST ENTRY IS DERIVED ONE PRINTED LINE AT A TIME**, which is
the form these expectations should take from here: preset (p.17
l.22), `CM0000` clearing the not-available bit (l.44), equipment
code (l.54), UST address (p.18
l.5), "meaningless assign" bit off (l.7), MULTI bit on (l.9), and
then X17's `CM0000(BU,17)` taking SEVENTEEN bits of the address back
out again (l.42) — because line 33's `BXE, X17`, "NO UNITS AT ALL ON
MULTI CHANNEL", fires for a card with no unit entries. A channel with
no units gets no unit status table. One correction en route: `SV`
stores the value AND its sign, so the 24-bit address is at bits 0-23
and the sign at 24; writing it as one 25-bit field put every bit of
it one place too low.

**>>> C22-6728 PRINTED p.215 CORROBORATES THE CARD GEOMETRY FROM
OUTSIDE MCP, 2026-10-21. <<<** The stride and the field map were both
derived from p.17's and p.18's own increments, which makes them
derivations from a single source. p.215 is a second source and it
agrees on both counts.

**"Since information on the master tape is written in COLUMN BINARY
CARD IMAGE..."** — printed p.215, in the 1401 utility writeup. A
column-binary card image is 80 columns of 12 rows read as bits: 960
bits, **which is exactly fifteen 64-bit words, which is exactly p.18
line 43's `V+I, $13, 15.0`.** The stride derived from MCP's own
increment and the format named by the Analysis Guide are the same
number, reached from opposite ends.

**AND EVERY FIELD OFFSET LANDS ON A CARD COLUMN.** Printed p.216
shows MCP's control cards punched with a tag in column 1 and the
operation field **starting in column 10** ("B ␣ HED, operation,
ttaaaaaa, LOAD"; the library control cards are "punched starting in
column 10"). Dividing p.17's derived offsets by twelve:

| field | bits | column | |
|---|---|---|---|
| card type | 0, len 8 | col 1 | the tag field |
| IOCD identifier | 108, len 48 | **cols 10-13** | four columns = four characters |
| channel tens | 158, len 7 | col 14, rows 0-6 | the digit rows |
| channel units | 170, len 16 | col 15, rows 0-9 | the digit rows |
| equipment letter | 192, len 12 | col 17 | one column = one character |
| channel available | 204, len 1 | col 18, row 12 | a zone punch |
| unit entries | 216, 228, … | cols 19, 20, … | one column each |

**The identifier starts at column 10 — where the Analysis Guide says
a control card's operation field starts — and it is FOUR COLUMNS
LONG, which is four characters: `IOCD`.** Nothing in p.17 says
"column"; the number 12 never appears in the page. The map was read
off `1.44`, `.48+.2`, `.12`, `.22`, `.24` and it comes out
column-aligned anyway.

**AND IT EXPLAINS A COMMENT THAT PREVIOUSLY ONLY MADE STRUCTURAL
SENSE.** p.17 line 13 is `BB, 1.44($4)`, commented **"-IF ZONE BIT OF
IOCD"**. Bit 108 is column 10 row 12 — the zone row — and column 10
is the first character of `IOCD`. The hunt finds a card by testing
the zone punch of a letter, and the letter is the `I`.

**TWO OF `X EQP T`'s VALUES ARE NOW KNOWN, 2026-10-22**, both from
the programs that use them rather than from the table, whose page is
still missing. MCP printed p.20 line 14 is `LFI(BU,4),(8)2` —
"ENTER CONSOLE EQUIPMENT CODE" — and printed p.25 line 17 is
`LFI(BU,4),(8)5` — "ENTER PRINTER EQUIPMENT CODE". Both then compare
against `.52($10)`, the `SEQUIP` field. **Console 2, printer 5.**

> **AND THE TABLE'S PAGE WAS FOUND THE SAME DAY: printed p.35, "MCP
> IPL DEFINITIONS".** `X EQP T` is at 001752.00, nine entries of
> `DD(BU,24) + DD(BU,4) + DD(BU,1)` — a second-letter card column, a
> four-bit code, a multi-unit flag:
>
> | entry | column | letter | code | multi | the page's comment |
> |---|---|---|---|---|---|
> | 0 | 000000 | — | 0 | 0 | `-NO EQUIPMENT` |
> | 1 | 002200 | K (11-2) | 1 | 0 | `-DISK * DK` |
> | 2 | 002020 | N (11-5) | 2 | 0 | `-CONSOLE *CN` |
> | 3 | 004040 | D (12-4) | 3 | 0 | `-READER * RD` |
> | 4 | 001040 | U (0-4) | 4 | 0 | `-PUNCH *PU` |
> | 5 | 002001 | R (11-9) | 5 | 0 | `-PRINTER * PR` |
> | 6 | 000000 | — | 0 | 0 | `-UNUSED` |
> | 7 | 000000 | — | 0 | 0 | `-UNUSED` |
> | 8 | 002004 | P (11-7) | 10 | 1 | `-TAPE MULTI * TP` |
>
> **Console 2 and printer 5 both match**, which is two derivations
> twenty pages apart checked against the table they came from. The
> twelve-bit columns match `strap/cards.py`'s independent Appendix F
> transcription for all six letters, so two manuals agree as well.
> And the table is why one column is enough: MCP matches on the
> SECOND letter, and N, K, R, U, P, D are all distinct.

**>>> A3's CENTRAL QUESTION IS ANSWERED: THE IOCD CARD'S COLUMN
FORMAT IS PRINTED, `C22-6728` printed p.88 = PDF p.88. <<<** Found
through that document's own INDEX — "IOCD CARDS ... 88" — which the
back-matter sweep had just revealed exists.

> "**I-O Configuration Definitions:** The IOCD cards define the
> distribution of I-O units at initializing time. Each card describes
> a channel. Channels which are not so defined are assumed to have no
> attached units. The IOCD cards, which do not have to be in order of
> channel number, have the following fixed fields:
> **Cols. 10-13 — Card Type: contains the characters, IOCD.**
> **Cols. 14-15 — Channel Number: contains the decimal number of the
> channel.**
> **Cols. 16-17 — Equipment:** must contain one of the following
> codes: CN Console, DK Disk, PR Printer, PU Punch, TP Tape, RD
> Reader"

**EVERY DERIVATION BELOW IS CONFIRMED EXACTLY** — four columns of
keyword at 10-13 (and the keyword *is* the literal `IOCD`, which was
labelled "a strong inference rather than a derivation"), two channel
digits at 14-15, and a **two-letter** equipment code at 16-17 of
which p.17 line 46 reads the **second letter**. The page also says
"there must be one card for each channel physically in the system
**whether that channel is available or not**", which is the
availability flag line 43 tests.

**AND IT EXPLAINS WHY ONE COLUMN IS ENOUGH.** The six codes' second
letters are N, K, R, U, P, D — all distinct. MCP never needs the
first letter, which is why line 46 reads twelve bits and not
twenty-four.

**SO THE FIXTURE NOW PUNCHES A REAL CARD.** `gen_mcp_p17_tb.py`
builds an eighty-column line — `B`, blanks, `IOCD`, `35`, `TP`, a
blank availability column, then one column per unit — and runs it
through `strap/cards.py`, the same path `decks/` take to the 7503.
Nothing in the fixture knows a bit address any more. All three modes
pass.

Two things fell out of punching it. **The channel digits read
correctly through MCP's own Hollerith conversion**: `3` in column 14
gives a left-zeros count of 3 and `5` in column 15 gives 5. And the
16-bit units window comes out `0x0409` rather than `0x0400`, because
it overruns into column 16's `T` — **and the count is still 5**,
because those bits fall to the RIGHT of the punch. That was the
prediction made when the 16-bit field looked anomalous, and it is now
measured.

**ONE CORRECTION, from `C22-6728` printed p.90, Figure 44 "The
Initialization Program - Chart 1"** (in the `-1` edition the same
chart is **Figure 49, printed p.99** -- see the edition concordance in
`docs/source_audit.md`; `-1`'s own Figure 44 is "The Relocation Table
Structure", a different chart, so the bare number must never be
carried between editions) — which is the flowchart of
printed pp.17-18, with the same label names (`X131` "IS THIS AN IOCD
CARD", `X19`, `X18`, `X171`). Its decision box **"IS EQUIPMENT TAPE"
goes to `X18` on NO**. So bit 29 of an equipment entry means **IS
tape**, not "not tape" as recorded here earlier, and the path p.18
transcribes is the TAPE path. That also explains the eight: p.18's
counter is 8 because a tape channel carries up to eight units, while
Figure 44's `X18` branch for disk and console says "SET UNIT COUNT TO
TWO". The card must therefore be `TP` for p.18 to be the page under
test.

**AND THE COLUMN-10 SKELETON IS THE WHOLE CONTROL-CARD FAMILY'S**,
confirmed in the Reference Manual rather than only the Analysis
Guide. `C22-6678-1` printed p.8 (offset +0) prints the LIM card's
diagram with the boundaries **1 | 2…9 | 10…72 | 73…80**, "B" in
column 1 and `LIM,n1,n2` beginning at column 10, and specifies the
IOD card the same way: "Column 1 contains the single character 'B'";
"Columns 2-9 contain a problem program symbol … the IODNAME"; the
processors punch columns 63-66 and 67-72, "thus, when writing an IOD
statement, the programmer can use only columns 1-62." The REEL and
HED cards share the skeleton.

So p.17's card-type field at column 1 and its identifier at columns
10-13 are **the class character and the statement keyword** of an
ordinary MCP control card. Four columns is four characters, and the
statement keyword of this card is `IOCD` — a strong inference rather
than a derivation, resting on three things at once: the field is
exactly four columns, it is exactly at the keyword position, and
line 13's "-IF ZONE BIT OF IOCD" tests column 10's row 12, which the
`I` has and most letters do not.

**BUT IOD IS NOT IOCD, and the distinction matters for A3.** The IOD
card of printed p.8 is a *problem program's* symbolic request — "An
IOD card describes symbolically an I/O requirement, or logical I/O
unit" — in four variants (PRINTER/CONSOLE, READER/PUNCH, DISK/TRACK,
TAPE), and the deck carries a real one: `B PROSA  IOD,DISK,CDIDEX`.
The IOCD card is the other side of the same paragraph, the one that
opens the IOD section:

> "The configuration of I/O devices can vary not only from
> installation to installation but also, at times, within a single
> installation. **MCP assumes the responsibility of maintaining an
> up-to-date record of the status and availability of all I/O devices
> attached to the exchange.** The system can then assign I/O devices
> to problem programs and prevent conflicting assignments."

That record **is** the channel and unit status tables pp.17-18 build,
and the IOCD cards are how the installation tells MCP what it has.
**The IOCD card's own printed column assignment is still unlocated**
— C22-6728 pp.215-217 is the UPDATE-30 writeup and does not carry
it, and C22-6718 is not in `docs/` or on bitsavers.

ONE THING THE COLUMN ARITHMETIC SAYS THAT IS WORTH CHASING: there is
**no comma** after the keyword. The identifier ends at column 14 row
12 and the tens digit begins at column 14 row 0 — the same column,
with its two zone rows skipped, which is exactly how one reads an
unzoned digit. So the statement runs `IOCD` then the channel digits
directly, unlike `LIM,n1,n2` and `IOD,type,exit`. Either the IOCD
card is punched differently from its siblings or one of these
readings is off; it is recorded here rather than resolved.

**What is left of A3** is narrower than it was: getting this data to
MCP the way the real system would — on the tape, as card images
placed there when the system was built — rather than preloaded by a
testbench. That needs more of MCP's loader than is transcribed, and
it is a separate job from proving the page works, which is done.

**p.40 WAS READ, 2026-10-19, AND IT MOVED THE ITEM ALONG TWICE.**

First, it NAMES THE CARD AND PLACES IT. Under "Initial Preparation
of the MCP Deck for Updating", step A lists what the punched MCP
assembly tape produces, in order:

```
 1. JOB card              11. HED card MCP Mainleg Type Area
 2. TYPE card             12. Binary cards with PUNID 11D11MCP
 3. LIM card              13. HED card MCP Loader Type Area
 4. IOD cards             14. Binary cards with PUNID 22LOADER
 5. HED card MCP Bootstrap Type Area      ... (through 20)
 6. Binary cards with PUNID 11E11BSP      21. BRANCH card.
 7. HED card IPL Type Area
 8. Binary cards with PUNID 11C11IPL
```

The cards are **IOD** cards, they sit FOURTH — immediately before the
bootstrap's own binary deck — and this page independently corroborates
two PUNIDs the transcription already carries: `11E11BSP` is the
header of the bootstrap listing pages, and `11C11IPL` is the operand
of printed p.15 line 5's `PUNID,11C11IPL`, the statement that proves
pp.3-15 and pp.16+ are one assembly.

**The column format is still not in hand**, but the page says where
it is: "For a complete writeup of the UPDATE 30 program, see page 215
of the MCP Programming Systems Analysis Guide (C22-6728), or the
bulletin published on the UPDATE 30 program (C22-6718)."
**`C22-6728` IS IN `docs/`** — the standing lesson again — and
printed p.215 = PDF 215 in the base revision. Read it; pp.216-217
already show IOD cards being used by name ("the third IOD card (for
the change tape, named CHT)", "a REEL card must be added behind the
third IOD", "IOD and REEL cards for the new IPL tape ... named
NWIPL"), so an IOD card carries at least a device name. C22-6718 is
NOT in `docs/` and is not on bitsavers.

**SECOND, AND LARGER: p.215 GIVES THE MASTER TAPE'S LAYOUT**, which
is item A1's problem, not A3's:

> "The master tape contains two binary files in odd parity, high
> density. **The first is a single record containing the IPL
> bootstrap program. The second consists of 513-word records each
> containing an image of an arc of PROSA on the disk.** Each change
> affects an entire logical unit of PROSA called a type area."

**AND THAT IS NOT NEW, WHICH IS THE INTERESTING PART.** This
paragraph first called it "a hard constraint on the PROSA fixture
that was guessed at before". It was not guessed at:
`decks/mcp_bootstrap_p14.strap` derived 513-and-512 from MCP's own
chained control words, including the one-word header per record, and
`strap/prosa.py` already says so in its header. The fixture is
shorter than one chunk deliberately.

So p.215 is an **independent second witness to a derivation**, plus
three things the derivation could not give: that there are two binary
FILES (hence the tape mark that printed p.3 only implied), that the
tape is odd parity and high density, and that each record is an image
of a disk ARC — which ties the 513 to `arcWords = 512` in
`bsv/StretchDiskSource.bsv`. Three sources, one number.

See `docs/mcp_tape_manufacture.md` §2.0, which carries the correction
in full.

**AND THE TABLES IT FILLS IN ARE ALREADY SPECIFIED.** `C22-6728-1`
Appendix A, printed pp.261-268, gives the Channel and Unit Status
Tables bit by bit, and it agrees with the transcription of printed
pp.17-18 on every bit those pages touch — including three bits whose
sense is NEGATIVE (1 means *not* available, *not* assigned) and
including which of the two tables each bit lives in.
`docs/mcp_io_tables.md` has the comparison. That is the
specification an IOCD fixture is built against, and it is also an
independent check on two pages of transcription.

**A4. THE OPERATOR'S CONSOLE (7152 + 7623).** The largest remaining
device and the one MCP's minimum configuration names that nothing
answers. MCP's ERROR ROUTINE already walks the channels looking for
it (printed p.5, `GONG`), so the model's refusal of `GONG` and of
Exchange `LOC` are part of this item rather than separate ones.

**A5. FOUR TAPES INSTEAD OF ONE.** `C22-6678-1` printed p.6's
minimum is four 729 IVs. `StretchTapeSource` is already an interface
with two implementations, so this is a vector of them and a channel
map, not new mechanism.

#### B. The ISA tail — not on MCP's path, cheap, closes the audit

Seven mnemonics set Operation Code Invalid, in three clusters:

**B1.** radix conversion — `CV`, `DCV`, `LCV`, `LTRCV`
**B2.** compare variants — `KE`, `KF`, `KFE`, `KFR`
**B3.** `LTRS`, `RNX`

and four gaps below mnemonic granularity: `LOC` on an Exchange
channel (SELECT UNIT), `TRANSMIT` backward and `SWAP`, decimal-mode
VFL, and most `CTL` function codes.

`LCV` is in B1 and `KF` is in B2, so A2 is a slice of both — which is
the argument for doing each family whole rather than cherry-picking
the two MCP needs.

#### C. Hygiene

**C1. `step()` → a `running` register.** Raised 2026-10-19: Bluespec
has a clock, and `tick` is a clock *enable* whose only load-bearing
job is keeping the core frozen while the harness loads storage one
word per clock. A `Reg#(Bool)` with `start`/`stop` is the same gate,
more idiomatic, and drops `EN_step`/`RDY_step` from the synthesised
boundary. Touches one generator (`tests/gen_tb.py`) and therefore
every testbench, plus the `CYCLES<=N` bounds, which would read the
core's own `clk` instead of the harness's counter. **Its own commit,
green either side.**

#### D. Cycle accuracy — deliberately second, per the stated ordering

**D1. Device timing.** None exists. `docs/disk_subsystem.md` §4 has
the 353's three-point seek, its rotational distribution and 8 µs per
word waiting to be imposed; the tape and reader have nothing.

**D2. The interrupt hole.** An I-box-class instruction that has
overtaken a pending look-ahead level is committed and cannot be taken
back, so an indicator set by a level is still not reported before it.
`iboxHazard` keeps it narrow; closing it needs the look-ahead to
unwind.

#### The one judgement call: synthetic PROSA

A1 can be done two ways.

*Faithful* means transcribing enough of the 451-page listing to
assemble the real PROSA record — the honest answer, and the eventual
one, but it is the whole of MCP rather than a step toward it.

*Synthetic* means building a record whose **format** is read off the
transcribed rows (which is real evidence) and whose **contents** are
a labelled fixture: a dictionary with chosen sizes and a body of
recognisable words. It makes pp.15-18 execute tomorrow, and it makes
every later transcription worth doing because there is somewhere for
it to run.

**Recommendation: synthetic first**, in a file that says so in its
first line, with the faithful record as the thing it is eventually
replaced by. The risk is the usual one — a fixture quietly becoming
evidence — and the mitigation is the one this repo already uses on
`charsets.py` and `cards.py`: say at length, in the file, what is
derived and what is chosen.

### M4 — the Diagnostic Control Program  ·  ~75 days, in slices

Transcribe in this order, each useful alone:

1. **The STRETCH MAINTENANCE COMPOOL**, PDF pp.129-130, 65 `SYN`
   entries. `archival_inventory.md` calls it "the Rosetta stone that
   resolves symbols referenced by *every other* 7030 diagnostic deck"
   — without it every other listing's symbols dangle. Two pages.
   **UNBLOCKED, 2026-10-16: see `NEXT.md` §5m.** The operator prints
   as `&` at 600 dpi but is addition — 11 of 11 rows check out against
   their own printed addresses, including one row where the glyph is
   absent entirely. Transcribe as `+` with the print recorded as a
   substitution, the way the corpus already handles `%8@n`.
2. **Panel Dump** (`H7`, pp.125-129) — dumps LC, index/boundary/
   channel registers, both accumulator halves, indicator/mask/
   remainder/factor/transit. A near-complete state dump is a debugging
   instrument for everything else here.
3. **Memory Compare** (`G5`, pp.92-93).
4. The IPL and schedule reader — makes DCP boot.
5. `J1`/`J2`, the master-tape builder — makes it self-hosting.

### M5 — the rest of the corpus under DCP

Once M4.4 and M4.5 exist, adding one of the 243 transcribed programs
to the master tape is a data operation. SSIP (`ja_ua1_ssip.pdf`) is
the error reporter every deck's `SIC,SEN / BZXL,SERS` pair branches
to, and is needed for failures to be legible rather than silent.

---

## 4. The hardware track, which is NOT on this path

Everything above runs in Bluesim. The ULX3S is **blocked on a
rewrite**, and two independent measurements say so:

- **Area:** nextpnr places no configuration on any ULX3S.
  `TRELLIS_COMB` 433-826%, while block RAM, multipliers and
  flip-flops are all comfortable. 4.3× over.
- **Depth:** `depth_census.py` reports **844 LUT levels** at
  `st_indicators`, through a divide. At the 0.436 ns/level
  carry-chain rate measured in `fpga_feasibility.md` §9 — the fastest
  path type on the part — that is 367.7 ns = **2.72 MHz against a
  3.333 MHz target.** The design misses its own clock on depth alone,
  before area.

So M0's `mkTapeSourceSD` is worth building and testing in isolation,
and the SD card is worth having working, but **"boots off the SD card
on real hardware" is gated on the multi-cycle E-box rewrite**, not on
anything in §3. Build the rewrite's instrument first — the `mkEBox`
wrapper, 2-3 days (`NEXT.md` §5j) — and use `depth_census.py` (36 s,
no P&R) as the per-commit regression metric.

---

## 5. Order of work, condensed

```
NOW      the COMPOOL (2 pages)          unblocks every other listing
         chaining test                  pack_cw already supports it
M0  1w   TapeSource file + SD, mktape.py
M1  2w   SEOP, IPL, channel signal  ->  BOOTS A TAPE IMAGE
M2  1w   KA UL1                     ->  the model writes its own tapes
M3  1w+  MCP bootstrap + disk       ->  IBM's OS starts
M4  ~75d DCP in slices              ->  the harness for 243 programs
M5       the corpus under DCP       ->  "all other extant code"

parallel: mkEBox wrapper, then the E-box rewrite, measured by
          depth_census.py -- the only route to hardware
```

**The single highest-value cheap action in this document** is the
two-page COMPOOL transcription, because every other listing in
`docs/diag/` depends on it. **The single highest-risk assumption** is
that DCP needs no disk; nothing has checked, and it should be checked
before M4 starts, the same way `$IPLD` should be read before M3.

### Where MOVE ends, and what printed p.99 actually is, 2026-10-30

MOVE is transcribed through printed p.96 and `MCP_IPL_PAGES` reaches
it. pp.97 and 98 are in flight. **The range must not be widened past
p.98 without reading this section.**

**Printed p.99 is NOT a new assembly**, although it looks like one at
a glance and was first reported that way. It reprints the whole title
block (`IBM 7030 MASTER CONTROL PROGRAM / DEPT. 271, BLDG. 705 /
POUGHKEEPSIE,N.Y. / MARCH 15, 1963`), its `PUNID` changes from
`11011MCP` to `11011IPL`, and its card IDs restart at `AA000001`.
All three of those say a new SOURCE DECK was concatenated. None of
them says a new assembly, and the LOCATION column settles it:

```
  9* 005466.00            (CC*)DD(BU,,12),B   HED, REP, 11D11MCP, LOAD,,
 10* 005476.34            (CC*)DD(BU,,12),              11D11MCP*
 11* 215000.00            SLC,(8)215000. -    80K
 12*                      PUNORG
 13*                      PUNID,11D11MCP
 14*                      RESEQ
```

Line 9 is at 005466.00, which is exactly where printed p.98 leaves
the counter: **the location counter runs straight through the title
block.** It is one assembly. What line 11 does is an ordinary `SLC`,
moving the origin to 0o215000 -- the card's own comment reads "80K"
-- after a header/trailer `DD` pair closes the preceding region.

So the real question for the range is not "is this a different
program" but **"does prosa.py's word accounting tolerate a deck whose
origin jumps to 0o215000"**, which is a different question and is
unanswered. Check it before registering p.99, not after.

**Printed p.100 compiles nothing** and belongs in `NO_DECK_PAGES`
whenever the range reaches it, for the same reason as pp.47, 59, 60,
81 and 82. All sixteen of its lines are comment cards: a boxed
`MCP IOD CARDS` heading and twelve commented-out `SYN` cards naming
the IOD reference numbers 1.0-12.0 (`PROSA`, `VRTP`, `VCRD`, `VWTP`,
`JCIOD`, `PCDEF2`, `OT11`, `OT21` and four unused/reserved slots).
Both its LOCATION and BINARY columns are empty on every row, so there
is nothing for `verify_mcp_page.py` to check and a registered line
would be a permanent red.

**TWO tells identify a comment card, and a third that looked good
does not.** Both printed columns are empty, and **the card image is
printed raw from column 2 on, so nothing aligns** -- p.100's twelve
comments land at twelve different x positions, where a card that
assembles is printed field by field and lines up. The ragged column
is the decisive one.

> **THE "FLAG COLUMN DASH" IS NOT A TELL.** An earlier version of
> this section said a one-character column between BINARY OUTPUT and
> NAME prints `-` on a comment card. Printed p.101 refutes it in both
> directions: its line 2 is unambiguously a comment card
> (`-***** UNIT AREA TABLE DEFINITIONS *****-`, both columns empty)
> and prints NO dash there at 1200 dpi, while lines 1, 3 and 4 of the
> same box do; and printed p.102 line 10 prints a dash followed by
> `S REELDSYN(BU,3),2.29`, a SYN card commented out with its name and
> statement jammed together. The column is simply **card column 2 of
> the raw image**, which holds `-` on some cards and a blank on
> others. What marks a comment card in STRAP's own card format is NOT
> established from a primary source here; C22-6729 is in `docs/` and
> would settle it.

### THE `DFREE` COLLISION, 2026-10-30 — ANSWERED, see the section after

**Two pages print `D FREE` with two different values, and neither is
a transcription error.**

```
  printed p.98  line 27   D FREE  SYN, 0          -> 000000.00
  printed p.104 line 44   D FREE  SYN, 10.32      -> 000012.40
```

`C22-6678-1_7030_MCP_Reference_Jun64.pdf` printed p.42, Appendix A
"MCP Pseudo-Operation Codes", independently gives `$FREE 10.32`,
siding with p.104. But **the IPL deck's own rows prove 0 was in force
where they sit**: printed pp.71, 75 and 97 each print the parameter
half-word `,DFREE` as `000000.00 80`, and at 0o12.40 they would have
printed `000012.40 80`.

So both values are real at the points they are used, and the question
is which of these is true:

* **One assembly in which STRAP permits a SYN to be REDEFINED** --
  DFREE is 0 for pp.15-98 and 10.32 from p.104 line 44 onward; or
* **two assemblies sharing a TIME CLOCK.**

printed p.99's evidence for one assembly -- the location counter does
not restart across its reprinted title block, line 9 sits at
005466.00 where p.98 leaves it -- is good, and **it does not rule out
redefinition**, which is the whole difficulty. Nothing read so far
decides it. C22-6531 on SYN redefinition would.

**WHAT IT GATES.** `DFREE` is the ONLY one of printed p.104's 23
names that any other deck in the corpus mentions; the other 22 appear
nowhere else. So this is a MERGE-TIME collision, not a transcription
defect, and `mcp_image`'s symbol-agreement guard will reject a merged
image containing both -- which is the guard working. **printed p.104
must stay OUT of `MCP_IPL_PAGES` until this is settled.** Its deck is
transcribed and verified (23 symbols, 0 rows) and can land in
`decks/` with a page check meanwhile.

**AND ONE PLACE AN ERROR COULD HIDE.** printed p.104 line 6 prints
`SLC,$`; its deck writes the hard `SLC,(8)215020.71`, because `$` is
zero in an isolated deck. **A hard SLC cannot disagree with the
arriving location counter -- it overrides it silently.** When pp.100
to 103 land, the counter they leave has to be compared BY HAND
against that printed 215020.71. A bare `SLC,$` would make the join
self-checking; it is written hard only because the deck is checked
standing alone.


### IT IS ONE ASSEMBLY WITH TWO TAIL SCOPES, AND THE BOUNDARY IS p.98 LINE 37

The section above left `DFREE` open between "one assembly with a
redefined SYN" and "two assemblies". **Both were wrong, and the
answer was already in two decks.**

* **printed p.2 line 10 is `TAIL,(2)G`.** C28-6129 printed p.37: TAIL
  "appends the symbol that appears in its address field as a tail to
  every symbol in the statements that follow."
* **printed p.98 line 37 is `UNTAIL,(2)`, and nothing follows it.**

So pp.2-98 sit inside one tailed block and **everything from printed
p.99 on is outside it**. The tail boundary is exactly the seam the
addresses already pointed at.

**That means the colliding names are not collisions at all.** Inside
the block, `DFREE` is really `DFREE$G`; on printed p.104 it is plain
`DFREE`. Two different symbols that look identical only because
`strap_asm` discards TAIL and UNTAIL. The same goes for `SMCP`,
`SCOMRG`, `SXCHAN`, `ZFINIS`, `SPRIME`, `SPRIMR`, `STERMI`, `SYSMOD`
and `SCORG` on printed p.103, and it is why the SAME statement
`S TERMI VF,ZFINIS` can compile to two values with neither wrong.

**THE LISTING ITSELF CORROBORATES IT.** C28-6129's update says STRAP
"prints the MULTI error flag on the output listing line immediately
preceding both definitions" of a multiply defined symbol, and CONTAG
before any instruction referencing one. A genuinely redefined `DFREE`
would therefore be flagged twice in this very listing. **No page
transcribed so far prints MULTI or CONTAG.** IBM's own assembler did
not think these were duplicates. **What would falsify this: a MULTI
flag on printed p.98 line 27 or p.104 line 44.** Neither has been
looked for at high resolution yet, and that is the one check left.

**WHAT IT MEANS FOR THE BUILD.** printed p.2's deck already notes that
one tail over a whole program mangles every definition and every
reference alike, so *a standalone assembly is bit-identical with or
without it*. That is true per page, and it **stops being true the
moment a page from inside the tail is merged with a page from outside
it** -- which is exactly pp.99+. So `mcp_image` cannot merge across
printed p.98 line 37 until `strap_asm` implements tails, and the
duplicate-symbol rejection there is the guard being right for a
reason better than the one first written down.

This refines, and partly corrects, the "second image" wording in
`tests/run_tests.sh`: the ORIGIN change at printed p.99 line 11
(`SLC,(8)215000.`) and the TAIL SCOPE change at printed p.98 line 37
are two separate facts that happen to fall one page apart.

### PAST T MOVE THE FIXTURE'S MCP ADDRESS IS FALSIFIED, 2026-11-06

An exploratory run of the boot test with both tape units available
was let continue past T MOVE (step cap 40,000,000). **It halted at
PC 0 after 6,149,303 steps**, its last non-zero half-word address
5631 (005377.40). No interruption was taken. MOVE's `B,TMREJB` at
005376 went to 005377, and **005377 no longer held MOVE's code**.
Its check read `0x4400000000` where the assembled word is
`0x258200801ef0`, and 005376 read `0x2c8801000000104`.

A store watch (a temporary `$display` in `StretchStorage.bsv`,
since reverted) caught the writer: printed p.19's move of the status
tables into upper storage, at half-words 1009 and 1018-1021
(000770.40, 000775-000776), at t≈60.2M. Those rows place the tables
just below `$13`. Printed p.19 line 32 is `SV,$8,$13` "TEMPORARILY
SAVE BASE OF MCP", and `$8` is printed p.15's `LVE,$8,X BUFER($9)`
"address MCP goes to". So `$13` is the fixture's own choice,
`prosa.MCP_DEST_WORD = X IN END − 14` = 005450, and the tables grew
down into MOVE.

**That choice cannot be repaired by a different offset.** The body is
assembled absolute at 215000 (printed p.99 line 11
`SLC,(8)215000.`). And the body's own first word, printed p.103's
`SMCP VF,SMCP` with `SCOMSZ VF,SENDCM-SMCP` at .40, assembles to
`4680000000038000`. That is bit for bit what
`prosa.comm_descriptor(0o215000, 14)` builds. **The descriptor p.15
reads is IBM's first word of the body**, so the MCP block in the
record is the resident image itself, and `$8` is 215000.

**And the cards go with the IPL program, not after MCP.** C22-6728-1
printed p.96 (PDF p.96): the master IPL tape's second file holds the
type areas 11A11DIC, 11B11IND, **11C11IPL** and **11D11MCP** in that
order, and "The control cards are included with the initializing
program". Printed p.4's first TRANSMIT moves the IPL type area to
X BS END, and the IPL image is exactly X IN END − X BS END = 2469
words long. So cards that follow the image in the same type area,
counted in X11, land at X IN END, where printed p.17 hunts for them.

Capacity: printed p.14's 39 control words read about 39 × 512 words
into X BUFER (011406.00). The resident body spans 215000-236523
(9,044 words, Y MPBUF's DRZ included). Dictionary, IPL, cards and
body fit, and the buffer stays far below 215000.

Two side findings from the same run:
- **OP set at 004553.40.** This is printed p.78 `CM0101,TREELX`, a
  64-bit connective field that crosses a word
  (`conn/CM-crossing-field`, len 64 off 40). It also happens in the
  ASSIGN run. Nothing interrupts on it yet, which is why it is
  invisible. *(Superseded later the same day: once the display
  carried a PC, the site in the p.1-deck run was 004542.00, p.78
  line 42, len 40 off 40. Crossing CM is now built, and the ASSIGN
  run sets no OP at all. See "IPL COMPLETES" below.)*
- **Four `vflIntOp/unimplemented-code` sites after T MOVE.** They
  have no addresses, because OP was already set and the `OP site`
  display prints no PC. Add one at the next core rebuild.

**THE FIX, AND WHERE THE RUN STOPS NOW (same day).** `strap/prosa.py`
now carries the resident body (printed pp.99-319, 215000-236523,
9,044 words) as the 11D11MCP block, and the cards inside the IPL
block. MOVE's code survives: 005376-005377 read back as assembled.
The run then stopped in two of IPL's own checks in turn.

1. **XERR26, "PROSA ARC COUNT INCORRECT"** (X ERR AD 001520.40).
   Printed p.28 lines 18-22 compare S DK MCP, the arcs printed p.16
   line 29 counted while writing PROSA (22.0), against XUPDAT. That
   is printed p.15 line 16's `XUPDAT BE,0 -NUMBER OF PROSA ARCS`, a
   slot the tape's maker fills. The record was 11,660 words, 22 arcs
   and a fraction. Each record is "an image of an arc" (C22-6728-1
   printed p.229, PDF p.228), so the record is now padded to 23 whole arcs and
   XUPDAT carries 23. S DK MCP then reads 24.0, after p.28 lines
   24-26 round it up to whole tracks.
2. **XERR29, "SPOOL INPUT ASSIGNMENTS NOT MADE"** (printed p.13 line
   20, read at 300 dpi). X ERR AD is 001647.40, at printed p.32 line
   28. p.32 searches the mount messages for the spool tapes the real
   comm region names: S R TAPE `VF,VRTP` and S W TAPE `VF,VWTP`
   (printed p.103 lines 32-33), which are IOD reference numbers 4
   and 6. The fixture's IOD deck has only 1-3.

**This is still inside IPL**, before PREPARE FOR RETURN: no body
instruction has executed. `StretchMcpPastMoveTb` pins the stop by
address.

Moving MCP's base also moves everything placed relative to it, and
three boot checks were re-derived rather than refitted:
- TABSCH in ASSIGN's request table is the CST entry's ADDRESS
  (base + channel), not a channel number.
- S MCP's high half follows the base. In both placements the base
  sits 42 words below the placed address: 005450 → 005376, and
  215000 → 214726.
- p.37's S DATE and S TODAY equal p.103's, so the comm move's extent
  is now witnessed at 002163 (S IA), the last word whose two copies
  differ.

**NEXT: MCP'S OWN IOD DECK IS IN THE LISTING.** Printed p.1 (volume 1
PDF p.8) prints the cards, binary column included, and printed p.100
(PDF p.107) SYNs their reference numbers. In OCR, a finding aid only:

| Ref | Name | Card |
|---|---|---|
| 1 | PROSA | DISK |
| 2, 7 | UNUSE1, UNUSE2 | not used |
| 3, 9 | UNAGN3, UNAGN9 | reserved for unassign |
| 4 | VRTP | TAPE, VRTEXT, CH32 |
| 5 | VCRD | READER, VCREXT |
| 6 | VWTP | TAPE, VWTEXT, CH33 |
| 8 | JCIOD | CONSOLE |
| 10 | PCDEF2 | CONSOLE |
| 11 | CT11 | TAPE, AXITA, CH34, UN0 |
| 12 | CT21 | TAPE, AXITB, CH34, UN1 |

The tape IODs carry REEL cards. Transcribing p.1 retires the
fixture's invented IODNAMEs and `MCP_IOD_EXIT`. It also gives
`iocd.iod_card` its first oracle: columns 63-72 print the octal
reference number and exit. All eight punched exits equal the body's
assembled symbols: CDICEX 234354, VRTEXT 224133, VCREXT 224115,
VWTEXT 224124, JCFIX 232723, PDBEX 232653, AXITA 222541 and AXITB
222553.

**"CH32" IS NOT CHANNEL 32.** C22-6678-1 printed p.9 (PDF p.9):
"Channel is a programmer symbol (it is not used for compilation)
that corresponds to an absolute channel number which will be
assigned by MCP. The same channel symbol on several IOD cards ... is
a request to assign them to the same channel. A different channel
symbol ... is a request to assign them to different channels. MCP
will honor such requests as the I/O configuration and its current
usage allow."

So the model's channel numbers need not match IBM's. The deck asks
for FOUR TAPE UNITS (VRTP, VWTP, and CT11/CT21 on distinct unit
symbols), ideally on three channels. That is A5's documented minimum
of four 729 IVs. Whether a one-channel machine with four units
satisfies ASSIGN is to be MEASURED, not assumed.

Printed p.1 is now transcribed (`tests/mcp_iod_deck_p1.tsv`) and
checked (`tests/check_iod_deck_p1.py`). Its line 11 is UNAGN9, not
the OCR's UNAGN1. Its NOT USED and RESERVED FOR UNASSIGN cards
(refs 2, 3, 7 and 9) are not IOD types C22-6678-1 lists, and they
read "PULL THIS CARD BEFORE UPDATING". **READING, NOT YET
EVIDENCE:** the tape would then carry refs 1, 4-6, 8 and 10-12 with
their REEL cards.

### WITH MCP'S OWN IOD DECK, IPL COMPLETES, 2026-11-06

`strap/prosa.py` can now build the tape with printed p.1's deck
(`MCP_IODS_P1`, selected by `PROSA_IOD_DECK=P1`), declaring the four
tape units it asks for. `tests/run_mcp_p1deck_test.sh` runs it. The
fixture deck stays the default, because the boot and ASSIGN checks pin
it. Five obstacles stood between XERR29 and the end of IPL, one after
another:

1. **XERR29, passed.** p.1 has refs 4 (VRTP) and 6 (VWTP), which are
   the spool tapes printed p.103 lines 32-33 name.
2. **The "PULL" cards are load-bearing, measured.** Keeping p.1's
   NOT USED / RESERVED FOR UNASSIGN cards (refs 2, 3, 7, 9) stops IPL
   in XERR22, "INCORRECT CARD TYPE WITHIN IODS" (printed p.8 line
   14), with X ERR AD 001441.40. With them pulled, as the cards say,
   it does not. The remaining cards keep their printed reference
   numbers, gaps included.
3. **LFT and \*+ were unimplemented.** MOVE uses them (printed p.95
   lines 49 and 55: `LFT,TIODCT(TMXA)`, `*I+,TFLLGN,46`). They are
   built from Reference Manual printed p.69 and checked by
   `decks/vfl_load_factor.strap`.
4. **XERR05 was the model's console running out of paper.** The
   console shared the reader's and printer's 32-word image, and MCP's
   messages filled it. The next write ended in End Exception (bit 21
   of X IPL BS), and printed p.3's IO test took XERR05. The console
   now has its own `ConsoleWords` = 256. **That number is chosen, not
   documented**: it is a model buffer standing in for paper.
5. **CONNECT TO MEMORY across a word boundary.** Printed p.78 line 42,
   `SF(BU,40,8),TREELX` at 004542.00, is CM0101 of 40 bits at bit 40.
   The model refused it with OP, so the mount messages carried a blank
   reel name, and MCP's body later reported the OP interrupt. Crossing
   CM is now built the way crossing ST is
   (`decks/cm_crossing_field.strap`). The reel is typed as OUTPT, from
   p.1's `REEL,NLBOUTPT`: "The first three characters are not part of
   the reel identification" (C22-6678-1 printed p.11, read in the ink).

The console now reads:

    DATE OF IPL TAPE 00 MONTH 00 DAY
    MCPIPL* MOUNT - REEL NUMBER OUTPT ON CHANNEL 34 UNIT 0
    MCPIPL* MOUNT - REEL NUMBER OUTPT ON CHANNEL 34 UNIT 1
    READER IS INPUT SOURCE ON CHANNEL 32
    MCPIPL* TYPE 16 ERROR

**WHERE IT STOPPED: TYPE 16** *(explained and fixed in the next section)*. C22-6678-1 printed p.54 says: "16 The
problem program executed a successful branch to location 32.0 or
32.32." So the body is running, and S DISP (printed p.147) believes
an error came from problem-program level. **NEXT:** find the
instruction that branched to 32.0, and what level MCP thought it was
at.

**NOT A MODEL BUG: the OP at 217455.40.** On the way to typing, the
run passes through S DSPDS (printed p.148 lines 21-30). There, line 26
`BE,STLR+1.32(.26,2)111101` (assembled `215231.47 A0`) sets OP in the
model. The `(.26,2)111101` lays a pattern over bits 21-26. Read
against Figure 6 (Reference Manual printed p.18), the half-word is
then no unconditional branch: bits 22-27 must be 000000 for that
(printed p.39). It has the FLOATING-POINT shape instead: an 18-bit
address, N/U = 1 at bit 18, S = 00, and the literal `10` at bits 26-27.
Its code, `1111010`, is not one of the 29 FP codes the pocket card
X22-6533 lists (the same 29 `strap/opcodes.py` carries). So on the
7030 it is an undefined operation, and OP is the documented result.
The very next statement, line 27 `BOPZ,$.32` (indicator 15, "set
indicator to zero"), tests OP and turns it off. MCP appears to execute
it on purpose; why is not yet read.

### HOW MCP IS ENTERED, AND THREE MODEL FAULTS ON THE WAY IN, 2026-11-06

IPL hands over to MCP through an IF trap. Printed p.34 lines 23-26
fill word 32 with S IF DMP, `BD,SDISIC+.32` (a branch to S DSPDS,
whose error code is SBR40, "-16 SUCCESSFUL B,$MCP", printed p.107
line 21). Line 31 turns IF's mask on, and printed p.36 lines 39-40 set
the boundaries to 32-33. Then line 44 executes `BE,32.0` DISABLED,
with `,DRET` after it. BE enables and *then* branches (Reference
Manual printed p.40). The target is protected, so the branch is
suppressed (printed p.32) and IF interrupts. MCP's table entry is
`SIC,STIC` / `BD,SIFAE` (printed p.111 lines 2-3), and the IF analyzer
checks that the counter -.32 holds a B,$MCP (printed p.117 lines
9-12). This is MCP's calling convention, and C22-6678-1 printed p.54's
errors 01 and 16 are its two failure modes.

The model got three things wrong, each found when the run reached the
next. `decks/be_sic_interrupt_entry.strap` checks all three:

1. **BE's target was judged with the enable state from before the
   BE.** Monitoring is "ineffective" while disabled (printed p.32), so
   the trap BD ran. MCP typed **TYPE 16**.
2. **A SIC whose branch half is BD dropped the disable.** The IF
   analyzer ran enabled. Printed p.117 line 7 is `STM(U)`, hand-
   assembled as `BE,STLR+1.32(.26,2)111101` because STRAP II has no
   STM. On a machine without $MR it sets OP, which line 8's
   `BOPZ,$.32 -FOR LASL LRL` resets. C22-6728-1 Appendix C (printed
   p.277, read in the ink): "It takes the precaution of resetting $OP
   in the event the machine has no multiplier register." Enabled, the
   OP interrupted first, and MCP typed "OP INTERRUPT".
3. **That SIC stored the table word's fall-through**, not the
   instruction counter, which "is not stepped during execution of
   either interruption instruction" (printed p.48). MCP typed
   **TYPE 1**.

**THE MODEL IS A K-1 FOR $MR, AND THAT IS NOW A STATED CHOICE.**
Appendix C: K-2 and later machines have the floating-point multiplier
register, with LMR (=LFT's code), STM (11110) and *+ using it. MCP's
listing runs on both kinds. Without $MR, MCP takes the "FOR LASL LRL"
path, so nothing here forces the K-2 register yet. The FP LFT/*+ in
the model use $FT, which is the K-1 behaviour.

**WHERE IT STOPPED NEXT** *(found and fixed the same day, see the
end of this section)*. No error is typed. The run ends at location
4.0 after 6.6M steps, reached from 232722.00. That word is printed
p.295 line 30, `YXCOMD LX,1,Y XW CMD`, and it is **overwritten**:
storage holds `0014008000010000` there, and `00FBC00000030000` at
232723. Word 232723 is JCFIX, which printed p.1's console IOD names
as its table of exits. **NEXT:** find what writes 232722-232723. That
starts with what MCP does with an IOD's exit address, and whether it
writes at exit-1.

**FOUND: A LOOK-AHEAD RACE ON $L.** A write-watch on 232722 caught
printed p.142 lines 11-13 (M UP 5A). That is a progressive copy of
32-bit fields to `.32($2)`, with $2 = 232715.00, J TENT (the tentacle,
printed p.295 line 7). It copied 66 half-words. The length comes from
printed p.141 line 50, `L(BU,4),0.0($2),-19`, J TENT's 4-bit 5, and
p.142 line 1, `LV,$0,$L`. The model ran the LV **before** the VFL L
had loaded the accumulator. The direct-index hold asked only whether a
pending level fetches or stores the LV's operand word, and an L writes
the accumulator, not a storage word. The LV read the old accumulator
(33.0). Direct-index instructions now hold on `eboxRegister` the way Z
and SIC already did (`decks/lv_reads_acc_after_l.strap`).

**WHERE IT STOPS NOW.** Past the copy, MCP types "OP INTERRUPT AT
ABOVE LOCATION". OP was set at half-word 147495 (220023.40).

That is printed p.159 line 8, `LVE,0,K IOD RN-.32`, and its target,
printed p.177 line 15, is itself an LVE: its address is filled from
the IOD by p.177 line 11's SVA. The model refused every chained LVE
with OP.

**FIXED: LVE CHAINS AND THEIR MILLISECOND** (2026-11-07). Reference
Manual printed p.29, read in the ink: an LVE "which extends the
indirect addressing to another level, is always executed". The final
effective address goes to the J of the *original* instruction. A loop
"will be terminated, if still active, after one millisecond and
indicator USA ... will be turned on". The E-box's `resume()` now
follows the chain one read at a time. After 3334 clocks (1 ms at the
model's 0.3 µs) it stores the last address formed and turns on USA.
`decks/lve_chain_usa.strap` tests this with four measured injections.
p.177 lines 17-18 (`BUSAZ,$+.32`, `BADZ,$+.32`) are half-length
branches to the next instruction. They only clear USA and AD.

**HOW THE P1-DECK RUN PINS IT.** MCP runs p.159 disabled, so a refused
LVE leaves OP as a pending indicator. The counter still passes
220024.00 and 220025.00, and the console text is the same. Measured
with the chain shape removed: both stops are reached, and every check
passes, except the core's own "OP SET by the instruction at half-word
147495". So `tests/run_mcp_p1deck_test.sh` fails on that line, and the
run stops deliberately at 220025.00 (p.159 line 10). The wrapper also
now fails on any failed testbench check. Before this, only the console
text counted.

**WHERE IT GOES NOW: THE DISK'S LOCATE NEVER REPORTS.** *(An earlier
version of this paragraph, in commit 6fb24fc, said the pass left at
line 46 for "unit not available". That was wrong: the 220731.00 seen
between line 45 and K NO GO is a fetch transient lasting 6 steps, not an
execution, and the UST word at 214770 has bit 28 clear.)* No error is
typed. Run past that stop, MCP loops through K FRONT (printed p.177)
16,255 times by step 32.5M. A PC-change trace of the first two passes
(steps 6,613,800-6,640,000, decoded against every transcribed !CHECK
row) shows the mechanism:

1. Pass 1 is a disk request. p.159 line 24 `BXE,K DISK` runs, line 41
   `CM1111(BU,1),S CH OP($10)` marks channel 0 operating, and K SLECT
   (line 33) issues `LOC,0.0($14),0`. M IO REJ (p.185 lines 9-11)
   finds no reject. K SUPP (p.128) then rewrites its `BE,$` to return
   to the requester.
2. The requester is printed p.317's CREAD, which goes straight back
   through `B,D MCP` / `,D RD`. On pass 2, p.177 line 45
   `BZRZ,K NO GO` finds the channel still operating, and p.179 sends
   the request to K CHOP N (p.180), which goes back to K SUPP.
   Passes 2 onward repeat this.
3. S CH OP is cleared only by the receptor, K GATE (p.123 line 6,
   `CM0000(BU,1),SCHOP($10)`), which runs when a channel's status
   report interrupts. **The model never makes a status report.** The
   disk LOC's EOP is written into channel 0's control word, and
   nothing promotes it to the indicator register (bsv/README.md
   already lists "propagating EOP/EPGK/UK/EE/CS into the CPU's own
   indicator register and the Channel Address register" as a gap).

**NEXT: the input-output status report**, Reference Manual printed
p.118 "Setting up of Input-Output Indicators", read in the ink. When
an operation has terminated and a control word holds any of EPGK, UK,
EE, EOP or CS, the exchange sets those indicators as a group and puts
the channel address into CA (word 5, bits 12-18). It does this only
when the five indicators are all zero and the system is enabled, and
it clears the bits in the control word. Until then, instructions to
that channel are rejected with CBJ. If several channels are waiting,
a scanner orders them.

### THE STATUS REPORT IS MADE, AND MCP GOES IDLE, 2026-11-07

Implemented as above (rule rl_io_report in StretchCore.bsv; the
indicators and CA in StretchStorage.bsv; the control word cleared in
StretchIO.bsv), tested by decks/io_status_report.strap with five
measured injections. The two documented gaps are CBJ while a report
waits and the scanner's reset to the last-addressed channel.

**THE FIRST REPORT MCP RECEIVED WAS A MODEL ARTIFACT.** With the
report in place, the P1 run got End Exception on channel 0 as soon as
MCP enabled, took the owner's EE exit (p.318 line 15) and fell idle.
The EE came from rl_io's "runs out of material" arm: IPL's disk WRITE
reached word 1024 of the two-arc disk source with 11,264 words still to
go (measured). That is 12,288 words in all, 24 arcs: PROSA_ARCS = 23
rounded up to whole tracks of eight, as printed p.28 lines 24-26 do. A
353 holds 2^21 words (Reference Manual printed p.157). So the host
builds now carry a full-size disk in host memory
(bsv/StretchDiskSourceFile.bsv, host_tape.c's host_disk_*), and the
EE is gone.

**WHERE IT GOES NOW.** The disk LOCATE (p.159 lines 41-46) reports
EOP, then a second channel-0 operation does too. Both go through
p.177's IOD routine, and the second request is not yet attributed.
MCP then reaches `BEW,$` at 222046.00 (half-word 149580, printed
p.198 line 47) in K UNSTC, with the request queue empty, at step
6,737,977. That is enable-and-wait: MCP is up and has nothing to do.
The P1 test pins that PC. The PC alone does not discriminate, because
the EE run ended at the same BEW,$, so the wrapper checks for no
channel-0 EE and exactly two channel-0 EOP reports. Measured: putting
the host build back on the two-arc disk fails exactly those two
checks.

**NEXT:** give the idle MCP work. That means an operator action, such
as a Channel Signal from the reader or from a tape being readied, and
then attributing the second disk operation.

### WHY MCP IS IDLE: THE BYPASS TRANSITION STOPS INSIDE ITS DISK FETCH, 2026-11-07

Two scratch experiments, both decoded against every transcribed
!CHECK row. Neither is committed as a test yet.

**1. PRESSING THE READER'S START KEY DOES NOT HELP, and the manual says
why.** Printed p.141 (PDF p.144), read in the ink: "Cards are loaded
and depression of the start key causes ready and channel signal
conditions to be set ... Channel signal should be recognized by the
program as a signal to copy control word. If the reader is ready ...
reading of the file begins." With channel 32's control word given
unit-ready and CS while MCP idled, the report was made (CS = 00001).
MCP took it through K STORE, K SINGL, K GATE, K INT TY, RSKBND,
K CANCL and K C SIGL (p.124 line 38) to the reader owner's CS exit
(p.214 line 21). V RDCSS (p.215 line 36) is `B,V RTN`, with bit .19
as V CSAW, a "channel signal seen" flag. MCP returned to idle 3,438
steps later, read nothing and typed nothing. The reader's owner is the
INPUT PROGRAM, and C22-6728-1 ("The Initial Start of the Input
Program") says it "starts when the command package issues one of the
transition commands to it"; in bypass mode VBSTRT "starts up the card
reader". The deck's MCPP card says BYPASS (strap/prosa.py MCPP_MODE).

**2. THE TRANSITION IS UNDER WAY AND STOPS IN A DISK FETCH.** The full
trace from IPL's exit to the idle:
- p.118 M TC goes to p.295 line 30 `YXCOMD LX,1,Y XW CMD`, the command
  package entry, and then to p.269 `YMPFCH`, which requests `,DFETCH`.
- DISK FETCH (p.311 C FETCH, p.317 C NDX F) LOCATEs (p.159, the first
  channel-0 report) and then READs the dictionary's first arc (p.151
  K GO `RD,0.0($14),0`, the SECOND channel-0 report, now attributed).
- The read protocol is p.317 lines 14-32: `CREAD` sets ADSKRD (read in
  progress), requests `,D RD`, and returns through `CRDBR` (set by
  `SIC,CRDBR`) to `BB,ADSKRD,$` (line 32), which spins until the
  read-complete exit clears ADSKRD.
- The read's EOP goes through K GATE and K INT TY to p.124 line 35
  `BE,5.0($1)`, then p.318 line 19 `CM0000(BU,1),A DSK RD` (the clear),
  then C XIT `B,C MCP / ,D RET`.
- **Then C RETN (p.140) takes the empty-queue path to K UNSTC, not
  M D RET**, so the spin at p.317 line 32 is never resumed. The
  dictionary search, the command program and the input program never
  run.

**THE FRONTIER is that resume.** On the first pass after IPL, C RETN
line 8 `BZBZ,S AS($9),M D RET` did branch. After the fetch it does not.
Candidates, unranked:
- a model fault in how the interrupted IC is saved or restored around
  the wait;
- the harness: `BB,ADSKRD,$` and `B,$` are self-branches, and
  `isHalt` treats any self-branch that does not count as a halt;
- an S AS / queue bookkeeping fault upstream.

Read p.140-142 and S AS's setters before changing anything.

### M-1 ADDED ONE: THE RESUME WAS A MODEL FAULT, AND THE FETCH NOW RUNS, 2026-11-07

**FOUND by dumping MCP's own tables at the idle** (core octal
215000-215500, a scratch testbench). S PROG S's MCP entry (215022) had
S Q K = 2, while the 128-slot queue S QUE (215420) was empty. C RETN's
"interrupts stacked" branch therefore went to K UNSTC, which found
nothing and waited. C22-6728-1's "Type 77 error" names this exact
state ("an interrupt was not found in the queue when the queue count was
non-zero").

**THE CAUSE.** K Q IN counts up with "M+1(BU,18),S Q K($9)" (p.123 line
30). Z PACK counts down with "M-1(BU,18),S Q K($9) -REDUCE Q K" (p.198
line 25). The two words differ only in bit 52, the negative sign
modifier, and the model's M+1 arm built its addend as +1 whatever that
bit said. Reference Manual printed p.62-63, read in the ink: "A plus or
minus one is algebraically added ... if it is one, a minus one is
added." Fixed in StretchExecute.bsv and tested by
decks/vfl_m_minus_one.strap.

**THE HARNESS HALF.** MCP waits for I/O with BEW,$, and the bench used
to stop at every self-branch. StretchCore.bsv now has idle() (halted
and nothing can wake it), and the P1 bench stops on that
(gen_tb.py wait_for_io / WAITIO; decks/bew_wait_io.strap).

**WHERE IT GOES NOW.** The fetch resumes and completes:
- four channel-0 operations: the dictionary's LOCATE and READ, then the
  index arc's LOCATE and READ (p.317 lines 23-44);
- the index search, X SQ SCH (p.316);
- then p.312 line 13 "BXVZ,C URD -TYPE NOT IN INDEX". The type area the
  command package asked for is not in the PROSA index, because PROSA
  is a fixture (strap/prosa.py) whose dictionary and index carry only
  what the transcribed IPL rows pin.
- Y MP FCH then waits at p.269 line 30, half-word 156886, with nothing
  to wake it.

**NEXT: a faithful PROSA.** The system library on the master tape (the
type areas: command package, input program, loader, and so on), with
the dictionary and index DISK FETCH searches, built from the transcribed
listing and documented in C22-6728-1. Until MCP can fetch its command
package, no transition command is issued, the input program never
starts, and no card is read (docs/programming_environment.md E1).


### THE COMMAND PACKAGE RUNS: PROSA'S DICTIONARY AND INDEX, RECONSTRUCTED, 2026-11-07

**WHAT WAS BUILT.** `strap/prosa_dict.py` is a RECONSTRUCTION of the
type areas 11A11DIC and 11B11IND. IBM's UPDATE-30 made them, so no
listing of them exists. The formats are read in the ink from C22-6728
(the -0 edition) printed p.164. The March 1963 code is the -0 scheme;
the -1 edition's p.178 describes a later "short dictionary". The code
that reads the tables fixes the rest:
- p.317's `CW,CINDEX,40,0` reads the index from the start of an arc, so
  the dictionary fills whole arcs and the index is 40 words;
- p.316's X SQ SCH compares all 40 index words, and p.312's C RODE stops
  on a zero WORD, so unused index words are zero.

PROSA now carries every type area the listing holds: DIC, IND, IPL,
MCP, then 22SCOMD, 22LOADER, 22$DUMP and 22$EOJ (33 arcs, was 22).
`tests/check_prosa_dict.py` decodes the tables back out of the tape
record, field by field from the printed figure.

**WHAT IT DID.**
- DISK FETCH finds 22SCOMD: eight channel-0 operations, where there
  were four, and no "TYPE NOT IN INDEX".
- Y MP FCH loads the type area into Y MPBUF and MCP enters J COMD. The
  P1 bench now stops there, and checks that the first, middle and last
  words at Y MPBUF are printed pp.361-380's image.
- MCP then types the IPL program's own command, `COMD,CLOCK,00,00,01,
  00/00/00`. C22-6678-1 printed p.39: "The console, system input, or
  IPL program can be the source of this command"; the zeros are the
  console's binary keys, which are zero at power-on.

**A MODEL ARTIFACT REMOVED ON THE WAY.** The console's "paper" was a
256-word buffer whose end gave End Exception. MCP's typing outgrew it
and retried 13,457 times. A 7152 does not run out of paper, so console
writes no longer end, and every word is logged as it is typed
(`CONSOLE_TYPED`, read by tests/check_console_text.py).

**THE TWO OP SETS IN THE LOG ARE EXPECTED.** Half-words 145014 and
145300 are printed p.117 line 7 and p.122 line 7, `BE,STLR+1.32(.26,2)
111101 -STM(U),STLR+1.0 - SAVE $MR`, each followed by `BOPZ,$.32 -FOR
LASL LRL`. STM does not exist on X-1 or K-1 (Chen, CHM 102634375), so
MCP probes for it on every interruption and clears OP.

**THE NEW FRONTIER (ANSWERED below, "THE START RUNS TO THE READER": a
model fault, the WRITE's end address).** After the CLOCK echo, MCP types
a five-word message holding `//////` forever: the message's first word is
0x262626262626128a, and four blank words follow. The PC trail ends at
half-word 159071 (233257.40), in the resident body. This is not yet
explained. Candidates, unranked:
- the command scanner running off the end of the IPL-built card image,
  which holds 0x26 bytes after the date;
- SCOMD's two trailer cards (printed p.381 lines 2-3), which are CC
  entry-mode data that strap_asm does not assemble, so they are zero in
  the type area;
- a model fault.

Read the CLOCK processor in SCOMD (printed pp.361-380) before changing
anything.

**THE LOADER HAS A HOLE.** Printed p.329 is missing from the scan. Its
34 words in 22LOADER carry a 0x6A6A tag. The loader must not be run
(step E4) until that page is found.

### THE START RUNS TO THE READER, 2026-11-08

**WHERE IT STOPS NOW.** MCP finishes its bypass-mode start. In order, the
console types `TIME AFTER CALIBRATION 00:00:01`, `BYPASS COMMAND
ACCEPTED.`, `PRESENT JOB REJECTED - NO JOB CARD.` and `SERVICE THE CARD
READER`. The input program has READ the reader on channel 32, once. JC4
then polls for a job card, for good. `tests/run_mcp_start_test.sh` runs
this and stops at the 200th arrival at the poll, 8,238,421 steps in.

**THE STOP IS MCP'S OWN WAIT, NOT A LOOP IN THE MODEL.** Hypothesis
written first: either MCP waits, or an interruption is being redelivered.
A PC trail over 20,000 steps at step 8M decided it. The period is 6418
steps, it does no I/O, and it is this printed code:
- p.381 lines 44-47, YC4B2: JC4 primes itself again;
- p.381 lines 48-56 and p.382 lines 1-3: back through MCP to WSYSCA;
- p.391 line 31, `BZB,SJ1FUL,ZJOBC1`: the J1 buffer is not full, so
- p.391 lines 37-42, ZJOBC1: prime JC4, `B,DMCP`, `,SDRET`.

SJ1FUL is set at p.268 line 18. C22-6678-1 describes the message: "The
system expects more cards and will not reference the reader until the
system gets the channel signal from the reader." So what comes next is
road items E2 (the reader's START, unit ready + CS) and E3 (a deck).

**THE ONE FIXTURE IN THE ANSWER.** The model's reader holds an empty image
and answers a READ with EE EOP (report 00110; since 2026-12-28 EE alone, 00100, the READ being multiple-block: Ref. Man. p.140). A real empty hopper is not
ready: C22-6678-1 has `$OPTR READY CHXX UNY` for that. So `PRESENT JOB
REJECTED - NO JOB CARD.` comes from the fixture. It should go when the
reader has a deck. This has not been run.

**WHAT WAS FETCHED.** DISK FETCH found 22SCOMD and 22$EOJ. Nothing on this
path asks for 22LOADER or 22$DUMP, so those two are still unexercised.
(2026-11-24, fidelity M-a: `tests/check_bss_mcp_go.py` now runs DISK
FETCH for every `$FETCH` of its GO job, against the disk this IPL
wrote. 22LOADER is fetched there, from resume load, by YMPFCH. 22$DUMP
is still unexercised. See `NEXT.md` "MCP'S OWN DISK FETCH SERVES THE
GO JOB".)

**FOUR MODEL FAULTS, IN THE ORDER MCP FOUND THEM.** Each
hypothesis was written down with the run that would kill it before any
instrumenting. Each row of the table is a whole run, so a row also holds
every fault below it.

| run | fixed by then | what MCP did |
|---|---|---|
| s0 | nothing | `COMD,CLOCK,...`, then `//////` forever |
| s1 | WRITE's end address | `LEGAL COMMAND, ILLEGAL SITUATION`, `ONLINE COMMAND ACCEPTED`, `SERVICE THE CARD READER` |
| s3 | + guessed branch's target | `ILLEGAL COMMAND` for CLOCK, `BYPASS COMMAND ACCEPTED.`, `SERVICE THE CARD READER` |
| s4 | + STRAP's blank | CLOCK reaches `$TIME`; OP at half-word 158899; `MCP ERROR` |
| s5 | + decimal unsigned store | the start above |

1. **A terminated WRITE's channel word.** Reference Manual printed p.124
   (PDF 127), read in the ink: a WRITE terminated by End Exception leaves
   the data word address at A_n+2. The model left A_n, deliberately, and
   its header said so. MCP's commentator (printed p.309 line 2, `V-I,JXTEM,
   2.0 -REDUCE CW BY 2`) relies on the +2, so it came out two words short
   and retyped five words for ever: the three of SLITES (JSCWD1) and two of
   stack. `StretchCore.bsv` `writeEndLead`; the I/O, tape and disk
   benches now expect +2. A WRITE ended by RELEASE keeps its address (p.124:
   "these rules do not hold"), and a CCW during a WRITE is still unbuffered.
2. **A wrongly guessed branch recomputed its target.** Printed p.362 lines
   37-43, the command lookup, is `BAE,JTABL(JX1)` followed by `CBH,JX1,
   ZLOOK4`. The CBH overtook the BAE, and the recovery read JX1 after it had
   stepped, so every command dispatched one entry high: CLOCK to ZABEND,
   BYPASS to ZONLIN. Recovery now goes to the address computed at the guess.
   Recorded in the code: whether the branch is taken is still decided from a
   recomputed address, and that residual case has not been reached.
   `decks/la_guess_target_index.strap`.
3. **STRAP's mode A blank was 0, and it is 0o20.** QBLNK in the listing is a
   mode A blank, and ZCONVC (printed p.368 line 33) tests 0o20, so the CLOCK
   operands were refused. C28-6129 printed p.16 calls mode A "the 6-bit IBM
   tape BCD format", and Appendix F's column and GRADA (printed p.260 lines
   32-38) both say 0o20. `strap/charsets.py`, pinned by
   `verify_c22_6678_appendix_f.py`. Punching a blank is still no punches.
4. **Decimal unsigned store was refused.** Printed p.300 line 33,
   `ST(DU,63,8),0.0($1)`, stores the time as digits. The census of MCP's
   non-radix decimal is ST(DU) at 17 sites (pp.297, 300, 336, 339, 340, 341,
   357, 371), L(DU) 4, LF(DU) 2, +(DU) 2. Only ST(DU) is built, because it is
   the only one the start reaches, and it has no arithmetic in it. Reference
   Manual printed p.63. `decks/vfl_st_decimal.strap`. The 63-bit field at
   8-bit bytes is the source's own confirmation of the zone reading: zone
   0011 shifted one bit gives 0x60+2n, exactly the IQS digits.

The `//////` still appears in s1 and s3: the command echo on an error hard
copy prints an A6 of zero that way, which is MCP's behaviour and not a fifth
fault.

**STILL REFUSED, ON PURPOSE.** Signed decimal store, and the rest of decimal
arithmetic. L(DU), LF(DU) and +(DU) are on no path the start reaches; the
first of them reached will stop with a loud OP.

**NOT CHANGED.** The binary VFL store's arm sets no MOP, PF or result
indicator, though printed p.63 gives it all three. Measured with a scratch
deck: after `L(BU,24,8)` of 123456 and `ST(BU,8,8)`, MOP and PF are off. RGZ
was on, but the LOAD had already set it, so that says nothing about the store.
Nothing on the start's path was seen to depend on it, and it is left for the
instruction-set work. The decimal path sets them.
