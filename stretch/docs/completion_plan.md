# The plan for full correctness and implementation

Written 2026-12-28 at the owner's request ("Do a plan for full correctness and
implementation"), from four read-only audits of the tree at d28ff9997. **This file is the
index: the order, the exit tests and the known gaps.** How a piece is built stays in
`fidelity_plan.md` (milestones A1-A13), `microarchitecture_plan.md` (§1a, §1c),
`NEXT.md` and the deck headers. A finished step here shrinks to one line with its commit.

Evidence marks: **[page]** = page image and code both read by the plan's author;
**[audit]** = an audit's reading of the code, no failing deck yet; **[measured]** = seen in
a run. An [audit] item may turn out not to be a fault: its first step is a deck.

## Where it stands

- **Function:** every defined operation executes and has at least one deck. The known
  wrong answers are listed in phases 1 to 3. At least three of the I/O faults there were unrecorded
  until this audit, so more should be expected. That is what phase 2 is for.
- **Inventory (§1a), 49 rows:** 8 done, 38 partial, 3 planned (index storage's cycles; SRT and
  conversion in unison; the exponent in the SAU). Most partial rows are short only in
  timing or structure.
- **Timing:** no current full measurement. The last whole-atlas runs are from November,
  before most of A3-A9 and before the 7-clock memory cycle (2026-12-25).
- **Structure:** the longest execution functions are 776, 526, 434 and 429 lines and `rl_io`
  is 502, against the rule's 400. VFL returns commit records; other arms still write state.
- **Software:** MCP boots and runs jobs on the model. STRAP II and all of FORTRAN run on the
  emulator, and only partly on the model.
- **Last full suite:** b79 at b327d8df, GREEN, 1340 sections.

## What "done" means (proposed, for the owner to confirm)

1. **Correct:** every normative sentence of the Reference Manual, printed pp.12-162, has a
   deck that would fail if the model broke it, or a recorded reason (phase 2's ledger).
   No unexplained difference is left in phase 2's random tests. Every IBM diagnostic held passes.
2. **Implemented:** every §1a row is done, or closed as **no-source** with the search named.
3. **Timed:** `fidelity_plan.md`'s rule 2 on a fresh full atlas.
4. **Structured:** its rule 3 (§1c-audit 8 of 8, no execution function over 400 lines,
   no direct state writes from execution).
5. **Used:** IBM's documented jobs run from cards under MCP on the model, and a person can
   work the operator's console.

Lost originals (SMAC II, IVY, COLASL, S2 FORTRAN, JB AV1C, MITRE's LISP) are outside it.

## Rules for every step

- **A wrong answer comes before a wrong clock, and a wrong clock before structure**, except for
  track R below.
- A fix starts with a deck that FAILS on the model, its expected value worked from the page.
  A fault may be in the emulator too: fix both, and never use one as the other's oracle.
- One writer at a time in `bsv/`. Small fixes merge as a batch, because each merge costs one
  green suite (2 h 20 min on the Mac; the cloud cannot finish MCP GO,FORTRAN beside other work).
- A step that should not change behaviour shows an empty `HALTREPORT_ALL` diff. The baseline is
  `docs/runs/b78_haltreports.txt`.
- A gap with no source is closed as no-source. It is not fitted.

## The phases

Size is in **merge batches**, each one green suite. These are estimates.

| # | phase | batches | needs | exit |
|---|---|---:|---|---|
| 0 | Measure and decide | 0 | - | a full atlas, saved in git; the owner's decisions recorded |
| 1 | The known wrong answers | 3 | - | each new deck fails before and passes after |
| 2 | Find the unknown ones | 3-6 | - (runs beside 1) | the stopping rule below |
| 3 | Tape blocks and the multiple flag | 2 | 1b | Figure 36's 16 rows; the DCP tape check without its stand-ins |
| 4 | The exchange beside the CPU (A11) | 4 | 3 | computing continues under a tape read at the printed cost; MCP boots |
| 5 | Devices, then IBM's exchange test BX-0 | 3-4 | 4 | BX-0's 36 named tests give their printed outcomes |
| R | The Bluespec structure (track, never idle) | 4-5 | - | done-rule 4 |
| 6 | Timing | 4-6 | 0, R's units | done-rule 3; every row done or no-source |
| 7 | The software on the model | 3 | 1, 3 | done-rule 5, first half |
| 8 | The operator's console, live | 1-2 | 5 | done-rule 5, second half |
| 9 | Last measurement, then publish | 1 | all | atlas, suite, ledger and §1a agree |

About 28 to 36 batches. Phases 4 and 6 carry the most risk.

### Phase 0: measure and decide

1. Run the whole atlas (`tests/atlas_oracle.py`, about 27,650 cells) on today's model, in shards. It
   is a measurement and not a merge gate, so the cloud can do it. Commit the result
   table per family; earlier ones were not kept. No timing work before it.
2. Record the owner's decisions (end of this file).

### Phase 1: the known wrong answers

**1a, the CPU (one batch).**
- STORE INSTRUCTION COUNTER IF to an uninstalled address in the main program: only addresses
  below 32 are tested (`StretchExecute.bsv:8692`), so no AD and the store is lost. The arm at `:8639` does
  test it (Ref. Man. pp.42, 52). [the code read; no deck yet]
- A VFL field that crosses into an uninstalled word; connectives too. Only the first word is tested
  (`:6037`, `:6405`). [audit]
- The second word of an EX/EXIC subject: no IF, AD or class S alert (`:9930-9960`), and a TRANSMIT
  subject is not ended at 1 ms. [audit]
- Storage check: MK rises for a word fetched ahead and never used; a BB word, a bare CBR refill
  and an E-box operand give MK where IJ may be meant (p.128 is ambiguous). [audit]

**1b, input-output, decided by a page and needing no overlap (one batch).**
**Done 2026-12-28**, each with a deck that failed on the model before; commits by subject:
- `stretch 1b.1` the exchange is channels 32-63, the disk 0-31 (`disk_subsystem.md` line 61: IBM's Performance
  Characteristics Vol. 1 p.A-5, so sourced). `io_exchange_reject`.
- `stretch 1b.2` COPY CONTROL WORD into a protected area. `io_ccw_protected`.
- `stretch 1b.3` the disk past arc 4095, by LOCATE (EKJ) and by running on (EPGK). `io_disk_arc_end`.
- `stretch 1b.4` AD and EPGK for addresses out of reach. `io_address_invalid`. For a control word address past
  storage p.111 (AD, nothing started) was taken; p.113 cause 4 and p.109 read EPGK.
- `stretch 1b.5` `model_vs_manual.md` cases 14, 16, 17. `mvm_unit_ready`, `ipl_chain`, `mvm_console_end`.
- `stretch 1b.6` the arc register after part of an arc; R and RCZ's index indicators.
  `io_disk_partial_read`, `refill_index_indicators`.
- `stretch 1b.7` the load key in a running program, from the reader or the tape. `ipl_midrun`. Left: the start address
  goes into the instruction counter (p.126 step 5 says not).
- `stretch 1b F1,F4` to `F9`, the ledger's nine faults (`refman_ledger.md`, "New faults found"). Left to phase 4: how
  long a rewind takes. Left to phase 5: the last card's EE comes one READ late.

**1c, interruptions (one batch).**
- Work run ahead before an I/O, timer or index indicator rises is not given back, and stores
  made ahead into words 0-15 block the recovery, so the interruption is late (`NEXT.md`, "AN
  INTERRUPTION RAISED BY A LEVEL", items 1, 3-5). [two audits]
- Decks that are missing: an MK interruption taken while enabled; the recoveries that
  `int_recovery_levels` case B and `int_recovery_index_stores` case 6 reached until 2026-12-26.

### Phase 2: find the unknown wrong answers

The emulator was written to follow the model, so the two can be wrong together; the channel
range is an example. Three independent nets:

1. **The manual ledger.** `docs/refman_ledger.md`: each normative sentence, its page, the deck
   that pins it, and match / differs / untested / no-source. Reading is parallel by chapter, and a second
   reader takes a sample. I/O first (pp.103-162): it had the most faults.
2. **Random differential testing.** None exists today. Generate programs (all formats, index and
   progressive modes, protection, interruptions enabled), run them on the model and on
   the emulator with `--manual`, and compare storage, registers, indicators and counter. The page
   settles every difference. Prove the tester by planting faults. After phase 4 it covers
   the CPU only; I/O then rests on the ledger, BX-0 and IBM's programs.
3. **IBM's own material not yet used:** the rest of I-Box 2, 3 and 4 and of JB AF1C (pp.180-280);
   C22-6578 Problems 4.1 and 4.2; the manual's Figures 8, 10, 17, 18, 29 and 33. Options with no check
   today: RNX's protection clauses, LCV's digit count, RCZ and the other forms sharing case 9's path.

**Stopping rule:** the ledger has no "untested" row; the tester catches at least 95% of 40
planted faults, and then 100,000 random programs in a row show no unexplained difference; every
held diagnostic runs or its reason is written. Every fault found goes into the next batch.

### Phase 3: tape blocks and the multiple flag

A reel is flat words today: a READ does not stop at a gap or a mark, SPACE BLOCK and BACKSPACE
BLOCK are not by block, and the multiple flag is never tested (case 19; Ref. Man. pp.109,
132-136). First a record format for the reel image, in the model and the emulator; then the operations.
The DCP, UPDATE-30 and the 1401 tapes then run without stand-ins.

### Phase 4: the exchange beside the CPU

1. Move `rl_io` and the I/O arm into an exchange module: state per channel, a disk engine beside
   it. No behaviour change.
2. Make exchange and disk bus requesters with their word spacing; the CPU still waits.
3. Let the CPU run on: control words fetched late, CBJ while busy, CCW and RELEASE in flight, WRITE's
   two words ahead (pp.119-124).
4. Several channels at once: priority by channel address (p.111), the report scanner (p.118), UK on overrun.

**Risk:** about 30 suite sections do I/O directly. Their clocks will move, and the emulator stops being a
check for them. The order of exchange and disk at the bus has no source: keep it a switch.

### Phase 5: devices, then BX-0

1. Device pacing behind a switch, because real card, seek and console times could pass a boot's step cap.
2. The printer by lines and carriage, the reader by cards, the 7553 punch (not built), the console's
   Ready key and ERASE.
3. A bench that does the operator's part at the exchange's console, and BX-0 (`ka_ex1`)
   transcribed from its listing. None of its 36 tests runs today.

### Track R: the Bluespec structure

Mandatory (AGENTS.md), and it keeps moving beside the phases. In order: split the four functions over 400
lines; end direct state writes outside VFL; VFL `*` and `*+` through `mkPAU` (one multiplier);
the SAU's byte-wide datapath; the exponent in the SAU, and SRT and conversion in unison. `rl_io`
and the I/O arm are phase 4 step 1; leave them alone here.

### Phase 6: timing

Order the families by phase 0's table, not by November's. Expected, from old figures: the I-box stages
as real stages (§1a rows Y-to-Z to indicator register); look-ahead occupancy by I-box and
recovery levels; the LAAR for every VFL store and store-to-fetch case 3; M+ and M+MG; VFL
crossings, LFT, LTRS and LCV; BAL. Small and separate: SHF by an indexed amount, words 1 and 2 as index
storage, early end of immediate compares. Then one benchmark program (GERB2).
`storeFetchForwarding`, `preClearLevels` and `pauAddStep` are built and OFF: each needs a source or is
closed as no-source.

### Phase 7: the software on the model

BSS without the stubs in `check_bss_mcp_go.py`; a job from cards alone; STRAP II and the FORTRAN chain as
jobs (large ones take hours: CHITRAN about 8, derived); UPDATE-30; MCP's dump and Internal Restart; STRAP II's
symbol cards and name listing; the assembler's open error flags (G3).

### Phase 8: the operator's console, live

A person types and presses keys while MCP runs: the emulator first, then the model.

### Phase 9: the last measurement, then publish

Refresh the atlas, ledger, §1a and tutorial, then follow `lessons_learned.md`, "Where to publish".

## Order of work

- **Now, together:** phase 0's atlas; 1b then 1a then 1c in `bsv/`; the ledger's I/O chapters and
  the random tester, which touch no model file.
- **Next:** track R's first split, phase 3, phase 4. Phase 7 beside them.
- **Then:** phases 5, 6, 8, 9.

## Decisions for the owner

**1 to 3 are accepted as recommended** (owner, 2026-12-28, "Do recommended"). 4 is still open: only the
owner can write to the museum.

1. Is "done" as defined above? In particular, may a gap with no source be closed as a documented limit?
   *Recommended: yes.*
2. Case 10 (a normalized sum with a zero high part), 15 (a branch below 32) and 18 (an exchange
   program check while disabled): the page and IBM's code or remarks disagree. *Recommended: follow the
   page, and record the other reading.*
3. The LAAR: one as in Perf. Char., or two as shipped; and D/ taking it (`fidelity_plan.md`, decisions 1 and
   2). *Recommended: two, as shipped, with one as a switch; D/ takes it.* Needed by phase 6.
4. Ask the Computer History Museum, best before phase 5: 102698893 (JB AV1C and three timing programs); JA EE3,
   JA NE4 and JA ES1D; 102698896-97 (arithmetic unit diagnostics); a second MCP listing for p.329.
   Only the owner can ask. The full ranking is in `archival_inventory.md`.
