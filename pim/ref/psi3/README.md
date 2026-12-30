# `ref/psi3/`: the PSI-III's held KL0 firmware, executed (F6 / U5)

`docs/pu_fast_plan.md` F6 (`docs/pu_microcode_plan.md` rung U5): the
method of `ref/pu/` and `ref/pimf/` applied to the PSI-III that SIMPOS
runs on. The held control store is `PMPSI.DIR/syspsi` (32 Kw, the
PSI-III ESP/KL0 WCS). The higher-level model is `psi/kl0.py` (OURS). The
held stores are third-party and stay out of git: they are read in memory
from `docs/nonlocal/psdpim.tar.Z`, and no table or dump of them is
committed (the tools print rows at run time and pin counts and a digest).

    python3 ref/psi3/sysidat.py --check          the decode table's pins (in run_tests.sh)
    python3 ref/psi3/sysidat.py --injections     its injections (in run_tests.sh)
    python3 ref/psi3/sysidat.py --row 140        one entry decoded; --table all; --names vs kl0_opcodes.tsv
    python3 ref/psi3/kl0_check.py                the census table
    python3 ref/psi3/kl0_check.py --suite        the pins, one line (in run_tests.sh, ~3 s)
    python3 ref/psi3/kl0_check.py --seq          the longest held stretches in lockstep
    python3 ref/psi3/kl0_check.py --synth        the SYNTHETIC sweep, every case not equal printed
    python3 ref/psi3/kl0_check.py --floats       int -> single (NtoSFL) on the held words vs kl0.py
    python3 ref/psi3/kl0_check.py --cmp          blt f4 / f5's arms against LESST's / noLESST's, word by word
    python3 ref/psi3/kl0_check.py --injections --check   every injection against its OBSERVED set (126, four at a time: ~6 min)
    python3 ref/psi3/kl0_count.py --check        whole methods and our recreated SIMPOS's boot, counted (in run_tests.sh, ~1 min)
    python3 ref/psi3/kl0_count.py --inject       its injections (113, three at a time: ~30 min; not in run_tests.sh)
    python3 ref/psi3/kl0_pu.py --counts          the counts no pin covers (scoped addresses, nano twins, routine twins, DBGF words)
    python3 ref/psi3/alu_old.py --check          the ALU reads a register as it stood before the word: rival on image 2 (~1 min, not in run_tests.sh)

Files: `sysidat.py` (the decode table), `kl0_pu.py` (the KL0 PU: ref/pu's
`PU` on syspsi, unchanged, plus the KL0 S-stage stand-in), `kl0_check.py`
(the harness), `alu_old.py` (sixth milestone: a rival run on ref/pu's
pinned KL1 runs, ref/pu patched in memory only). Nothing in `ref/pu/` was changed. `psi/kl0.py` was changed
by owner decisions 6 and 7 (third milestone) and by the owner's
2026-12-10 decision (fifth milestone: a non-number operand of blt 40-49
traps `illegal_input`, W16 2), and at the sixth milestone (the brief's
kl0.py items, not decisions): a refused before- or after-demon refuses
loud (`with_refused_demons`, no pin moved), and four rows from PAPYRUS's
cells: blt f3 if_not_identical (KNOWN-PLAINTEXT, dev.esp:71), blt e5
if_list (KNOWN-PLAINTEXT on utter CTS.esp:190/196; the register byte
and jump INFERENCE), e9 if_atomic and pmi 31 get_vector_1 (INFERENCE
from the mnemonic table: jmpUAMC, GVCT1). Those four moved 5 CSP census
rows (2 refused -> success, 3 now stop later; unnamed cells 72 -> 32),
test_kl0's table pins (196 -> 200 rows), the sysidat / pu_sysinit
mnemonic pins (189 -> 193 rows), and utter's `--route repair` (past
e5 to fts##estimate @359, blt f4 if_less_than on a float 5, with five
more fts trace lines; psi/readme/utter.md).  Seventh milestone (the
brief's item, not a decision): blt f4 / f5 compare as blt 66 / 67
(`Machine._lt_keys`; the held arms are LESST's word for word), which moved
one census row (scroll_bar_icon code/4 refused -> success), four refusal
details (the two operands now named) and utter's repair-route stop
(fts##estimate @359 -> blt 39 in qxt##lib @2da).  Eighth milestone
(owner decision 20, `docs/pu_fast_plan.md`): rows blt 39
first_location and 2d set_location_element, blt 25's location arm, the
term `kl0.Loc` (witness qxt lib.esp new_obj_term_cell/2); utter's repair
route runs on to tour##sancho_driver (psi/readme/utter.md).  Ninth
milestone (owner decisions F6-5..F6-9, `docs/pu_fast_plan.md`): the
GSC_TDAR reading is the rule (here); kl0.py's c6 takes an integer as an
atom, a send naming the class runs, unify_value's write mode stores the
value, and get_atom_token/3 is kl0's (see "Ninth milestone").

## State at the ninth milestone (2026-12-11)

- **Census**: 999 samples run, **999 equal** (unchanged). GSCNST's 44
  samples take the TDAR path now (decision F6-5): the constant's tag picks
  the bind row and A is bound to the pool word.
- **pmi c6 on an integer** (decision F6-6): read on syspsi's SWT words,
  not run (no c6 kind in the census): the integer row joins the atom row.
- Open: the f4 / f5 two-float arm (F6-4); blt 6c on a float (GOG's stop,
  not reached this milestone); pmi ce with a vector element 0 (PAPYRUS's
  new stop).

## Current state (2026-12-27, eighteenth milestone)

- **The lockstep runs a whole clause**: draw_box/7 to its return, 108 of
  108 instructions in each of four icon classes, and the term it built is
  the model's (67 words). kl0_check 3,725 of 3,725 samples (atom cells,
  GVCT, UVALT, ULVALT, UINT, GRTRTL new).
- **crePROC (blt 98) runs to its end** and makes the PCB of the boot's five
  first runs, the "made" bit too; iniPROC then writes the same words (210
  of 210). The variable it reads at 4642 is WCS word 7ff1, as the held
  sysinit leaves it (10400).
- (Since the printer system, integrate-2 2026-12-27: 6; its two at the
  coordinator's start are printer_spooler waiting/1 and net_print next_job/5.)
- **Python models on the counted boot: 4** (gett/2 3, get_class_object/3 1),
  with 630 device calls and 15 guard calls counted apart (F6-38; the split
  alone read 12, not 17). retrieve/3, /4 and end_of_input/1 are OURS ESP
  (`kl0.ESP_ROUTE`). 74,017 instructions, 1,097 distinct held words, 0
  stores refused, the same stop.
- FINDING 14, open: the held get_list fails on a frozen list, kl0.py's
  does not.

## State at the seventeenth milestone (2026-12-26)

- **The kernel's new is kl0.py's default** (decision F6-37): every new/2
  in every PSI test makes its object by blt 1e and fills it by set_slot/3
  (blt 2f). FINDING 13 was the harnesses' view, not the machine: their
  wrapper of `kl0.new_instance` never saw blt 1e's objects
  (`kl0.announce_made` now hands them over). 8 PSI pins moved, all step
  counts or census rows that reach the step limit first (table below).
- **get_vector_2 runs on the held words** (`kl0_pu` 'vec_w', write
  mode): 39 of 39 census samples equal; kl0_check 3,352 of 3,352; the
  lockstep 36/36, stopping at an atom cell (@5d) the workload does not
  sample.
- Python models 642 (unchanged): 625 are the display device's
  primitives, which have no held routine (owner question 1).

- **The stricter held words** (decisions F6-45..F6-48, ported 2026-12-27
  from a7a0's unmerged branch): kl0.py refuses melt of an unfrozen list or
  stack vector, a frozen list read unmelted, and an unbound variable in a
  slot; freeze of one gives a frozen term. The held census ends alike in
  522 of 522 (433), 0 stores refused (192). Open: a stack vector in a slot
  (CAL), a heap vector against a vector pattern.

## State at the sixteenth milestone (2026-12-26)

- **Counted run** (`kl0_count --check`): 0 stores refused, the same
  stop, 71,580 instructions of 105 kinds, all equal to kl0.py. The 5
  first runs lay their PCB by the held iniPROC (blt 97), compared word
  by word with the hand-laid image (27 equal, 2 differ, 6 held only).
  crePROC (blt 98) runs in a census, to a WCS read at 4642. R07 equals
  the saved R0e at all 7 switches.
- **suspend/2 is no longer a Python model** (all PSI tests, not only the
  counted run): the printed body runs, and the stand-in's after demon
  runs the dispatcher (`kernel_dispatch/1`, ESP, change_process/1).
  **Python models 649 -> 642.**
- The kernel's new by default: tried, not kept. It empties windows in 13
  PSI test files (FINDING 13).

## State at the fifteenth milestone (2026-12-24)

- **Counted run** (`kl0_count --check`): 0 stores refused, the same
  stop; its 7 process switches run the held chgPROC (blt 99, 5,398 held
  words) from a laid PCB per context (KERNEL_CHG, counted run only),
  and the PCB census (`kl0_chg.py --census`) is pinned. 6 of the 7 are
  blt 99 instructions of an OURS ESP dispatcher (change_process/1, a new
  kl0.py built-in): 71,564 instructions of 105 kinds, all equal to
  kl0.py. Python models 649 (the suspend/2 model still routes the send:
  owner question 1).

## State at the fourteenth milestone (2026-12-22)

- **Counted run** (`kl0_count --check`): 71,293 KL0 instructions and
  335,381 held words, all equal to kl0.py; **Python models 649** (737):
  the 88 `new` calls run as the kernel's new (OURS ESP) on the held
  nwOBJ (blt 1e) and set_slot words. Decisions F6-25..F6-27.
- Open: suspend/2 and the process switch (chgPROC, read only); the
  kernel's new as kl0.py's default (an owner question).

## State at the thirteenth milestone (2026-12-22)

- **Census** (`kl0_check --suite`): 3,313 samples run, 3,313 equal. New
  forms: unify_variable_t (all 1,911, write mode) and put_value_p (all
  403). Lockstep `draw_box/7` 35/35, stop @5c get_vector_2.
- **Counted run** (`kl0_count --check`): unchanged at 66,429 instructions
  and 310,147 held words, all equal to kl0.py; Python models 737. New
  line: search_string_difference/3 on held words, whose values equal
  kl0.py's in 8 of 8 cases plus the fail, so F6-11's sign agrees with
  the held words, under three readings (not settled).
  FINDING 11: the result's tag. allocate's MDR1 := R10 is decided on held
  code.

## State at the tenth milestone (2026-12-12)

- **Census**: 999 run, 999 equal (unchanged; none of the tenth
  milestone's kinds is in it).
- kl0.py (decisions F6-10..F6-12, "Tenth milestone"): pmi ce keys a bound
  non-atom element 0 by its length N; blt 6a search_string_difference/3
  (new row); blt 6c gives a float itself; blt 15 accepts a string; pmi 3b
  / 3c's write mode stores the car's value. PAPYRUS, Utter and GOG run past
  their kl0 stops.
- Open: the pool's cell image (8c00 / 8b00 9800 / 8b00 5800; a
  recommendation, "Tenth milestone"); F6-4's two-float arm; F6-11's sign
  (INFERENCE, rival documented).
- F6 eleventh milestone (2026-12-12; docs/pu_fast_plan.md F6-16..F6-21):
  kl0 reads the held asserted clauses after a class template (PAPYRUS's
  309 blocks); 8c00 laid as a clause chain's head (`8c00 n`) and its
  links (`8c00 off id`), MEASURED, with the try order (the source's)
  INFERENCE (section "The pool word forms", addendum); get_atom_string/3
  on an unbound atom fails (F6-18, owner decision 2026-12-12: fail, the
  recommended reading; rival flag SYMBOLIZER_UNBOUND_REFUSES kept); a
  no-pool read falls back to the system
  operators; a tab is layout; blt 12 value/2 runs for integers and
  atoms. F6-4 examined, two readings kept, (a) recommended. 8b00 9800 /
  8b00 5800 still open.

## State at the eighth milestone (2026-12-11)

- **Census**: 999 samples run, **999 equal, 0 differ, 0 FINDING, 0
  STOP** (was 955 / 955). 17 kinds (+ get_short_constant, all 44 held
  samples: `SHAPE_CAP`).
- **get_short_constant run** (owner decision 19: the code area lies
  below the heap and the stack, INFERENCE from function). An unbound A
  is bound to {ref 6, the pool cell} in all four arms, and the trail is
  pushed below the boundary. Readings (word-scoped): CCF 18 / 1b as
  writes at the old MAR1 / MAR2 (18 run, 1b read), 0316 / 031e's COND
  := sw00 in a JMPF 1 word, 0203 / 0205's carry.
- **Open (recommendation: decide it next)**: if 0202 / 0204's
  case_tag_setup forms a TDAR too (the same JMPF 1 exception), a constant
  takes the tag-indexed bind rows 0248-024d and A is bound to the pool
  word itself. All 44 samples are equal that way too (`gsc_tdar_pool`):
  the census does not decide between the two.
- **blt 39 first_location**: witness and sources found (decision 20);
  utter's route stops no more on KL0 (see "Eighth milestone").

## State at the seventh milestone (2026-12-11)

- **Census**: 955 samples run, **955 equal, 0 differ, 0 FINDING, 0
  STOP** (was 736 / 736). 16 kinds (+ allocate, blt f4, blt f5).
  SYNTHETIC 1,112 cases, all equal (was 712: + f4 / f5, 400).
- **allocate run on the held words** (215 samples, 11 shapes): a 4-cell
  header at the stack top R1d, then n cells {lundf 5, itself}, R10 := the
  first Y cell, R1d := past the last. So get_variable_p's Y cell is R10 +
  y: ENV_REG R10 and Y_OFFSET 0 are MEASURED (were INFERENCE / OURS), and
  GVARP's 146 samples now write into the cell allocate laid.
- **blt f4 / f5 = blt 66 / 67** (MEASURED as words, `--cmp`): the
  test-and-branch's non-integer arm is LESST's / noLESST's word for word
  but for branch targets and 1838 / 1848's XR := R04. `psi/kl0.py`'s
  f4 / f5 now compare as blt 66 / 67 do. The integer arm is run: go on,
  or R04 := pc + 1 + c + 1 with c read from the IR (ref/pu's ext_ir rule).
- **get_short_constant** (pmi 29): run on the held words to 0317 / 031a,
  where CCF 18 / 1b (unify_write) are not modelled. 0242's sign arm picks
  which cell is written: the variable's, or the pool cell's. Open.
- utter's repair route: past fts##estimate @359 (5.0 < 4.0) to `blt 39`
  (FRSTloc) in qxt##lib @2da.

## State at the sixth milestone (2026-12-10)

- **Census**: 736 samples run, **736 equal, 0 differ, 0 FINDING, 0
  STOP** (was 590 / 550 / 0 / 0 / 40). 13 kinds (+ get_variable_p).
- **get_list 0/40 -> 40/40.** The lundf COND at 002c is on the MDR2 from
  before the word, and the S stage loads that MDR2 with R(10 | EMO1) =
  R12. The ALU half is MEASURED on image 2 (`alu_old.py`); the S-stage
  half is INFERENCE (KL1's enqueue_goal_external).
- **get_variable_p 146/146** (new, 2,289 executed). Y is traced from the
  model's frame. The address R10 + y is OURS and not discriminated.
- **DBGF** is a breakpoint / GEVC count (thesis, PRINTED); 0452 / 0456
  run with the bit cleared (INFERENCE, word-scoped).
- **Lockstep**: `draw_box/7` 33/33, it stops at @5a unify_variable_t (no form).
- get_short_constant: the route is read, not run (open: the code area's
  address against the heap decides 0242's sign arm).
- Decision 18 numbered in `docs/pu_fast_plan.md` (the fifth milestone's
  illegal_input trap).

## State at the fifth milestone (2026-12-10)

- **Census**: 590 samples run, **550 equal, 0 differ, 0 FINDING, 40
  STOP** (was 550 / 492 / 0 / 16 / 42). 12 kinds (+ get_list).
- **Owner decision (2026-12-10)**: `psi/kl0.py` traps
  `kl0.Trapped('illegal_input')`, code 2, for a non-number operand of blt
  40-49. The 16 FINDING are equal. Ripple: 31 CSP, 18 paragraph and 1
  FEP census rows move from refused to exception (pins re-explained);
  MENDELS's tape identical (251 exchanges).
- **get_variable_t 71/71** (was 29/71): a register holds an unbound
  variable as {ref 6, its cell}, read from put_variable's own words
  (INFERENCE); a vector / instance is no variable tag at 0454.
- **get_list** (new, write mode, 40 of 1835 run): the gundf arms bind
  `{2, heap top}` and trail as get_integer does (equal); the lundf arms
  STOP at 0032 on a COND 002c forms from an MDR2 the S stage does not
  set. All 40 samples are STOP until that is decided.
- **Correction**: DFF is not a dereference flag (it counts the A
  registers an entry writes).
- SYNTHETIC 712/712 and NtoSFL 22/22 unchanged; 12 unbound-operand cells
  equal. 65 injections, 61 caught.

## State at the fourth milestone (2026-12-10)

- **Census**: 550 samples run, **492 equal, 0 differ, 16 FINDING, 42
  STOP** (was 562 / 435 / 0 / 0 / 127 on master fbc81b48). 11 kinds.
- **get_integer 47/47** (was 7/47): the 40 unbound variables bind on the
  held words, through rassy's `unify_write` (CCF 1a, read as a write,
  word-scoped to 0012 / 0014; INFERENCE) and the conditional trail push
  002e, in four arms each (gundf / lundf, above / below the boundary).
- **S-stage dereference** (a stand-in, OURS as ref/pu's `setup.deref`):
  a variable bound to an integer when the instruction ran gives its
  value: add 61/61, add_constant 48/48 (were 40 each).
- **FINDING (16)**: an unbound operand of subtract (10),
  subtract_constant (5) and divide_constant (1). `psi/kl0.py` refuses
  ("unbound argument"); the held words take the exception 682c with W16
  2. An owner decision ("Fourth milestone" below); kl0.py is unchanged.
- **New kind get_nil** (pmi 26) 25/25; nil is atom 0 (INFERENCE).
- SYNTHETIC sweep 712/712 equal and NtoSFL 22/22, unchanged. 52
  injections, 50 caught.

## State at the third milestone (2026-12-08)

- **Decision 6 done** ("Third milestone" below): `psi/kl0.py`'s
  integers follow the held words. A result outside [-2^31, 2^31) traps
  (`kl0.Trapped`, integer_overflow), divides truncate toward zero, a
  zero divisor traps (integer_zero_division). The SYNTHETIC sweep:
  **712 cases, 712 equal** (was 686: 474 equal, 98 FINDING, 114
  REFUSED). Each trap is compared by the code the held words leave in
  W16 (6 overflow, 9 zero divisor).
- **The FPP**: no syspsi or sysinit word reads or writes the EDR
  (MEASURED: 0 of syspsi's 32,768 words and of sysinit's 8,286; the
  field values come from the held rassy, HELD-SOURCE). The EDR is the
  path to the FPP on the PSI/UX (PRINTED, IPSJ ARC 91-7). Float add,
  multiply and divide branch on the float tag 0a into microcode at
  4000- / 40ea- / 4145-, which rassy reads as ALU shifts, prior and xor.
  Those routines were entered but not run to the end (the probe stops at
  4009, 40f8 and 4153). So this firmware does not use the FPP
  (INFERENCE).
- **Int -> single, executed**: NtoSFL runs on the held words for 22
  cases, **22 equal to `psi/kl0.py`** since decision 7 (2026-12-08): a
  tie rounds half away from zero (2^24 + 1 -> 4b800001), and kl0.py's
  blt 6c (`Flt.of_int`) now does too. The rule is MEASURED on the held
  words under four INFERENCE readings (prior 1d5e, shift_left 1d60 and
  1e7f, carry 1e90). Before it, kl0.py's round-half-even gave 19 equal,
  3 FINDING (see "Decision 7").
- **get_integer 7/47**: unchanged. The 40 STOPs are unbound
  variables. GINT's case_branch now reads (column 6): tags 4 and 5 go
  to `unify_write` words (bind), tag 6 to the trap 6c07, tag 7 to a
  COL test. Running a bind needs CCF 1b (`unify_write`), whose rule
  ref/pu leaves undecided, and the S-stage dereference.

The second milestone's state, kept for reference:

- **sysidat decoded** (`sysidat.py`; source `PMPSI.DIR/sysidat`): the
  KL0 half of the decode table of `pimm.MEkbn`, in the same 56-bit
  nano-code, indexed by class << 8 | opcode. Pinned (below).
- **The KL0 tag table decided** (second milestone, MEASURED): sysinit
  5280, read at column 7 - TDPF as KL1's 5300 is. 184 of 184 case_branch
  bytes of 19 entries land on held words; no other table or column does
  ("Second milestone" below).
- **Held KL0 code on syspsi against `psi/kl0.py`**: 559 samples of 10
  instruction kinds from the held six-package workload, **432 equal, 0
  differ, 127 STOP**. New kinds: multiply_constant 16/16, divide_constant
  22/23 (1 STOP: a variable operand), get_integer 7/47 (40 STOP: a
  variable binds through memory). The lockstep stretch `paragraph##
  predicate_bottom_icon` `draw_box/7` @39-@58 (`p_icon2.esp:43-51`)
  still matches **32 of 32, STOP @59 `get_list`**.
- **SYNTHETIC sweep**: 15 cells of 9 kinds run on 686 integer operand
  sets: 474 equal, **one FINDING in 98 cases** (32-bit overflow: the
  held words trap at 682c, `psi/kl0.py` computes an unbounded integer),
  114 where kl0.py refuses (a negative operand of a divide: the held
  words truncate toward zero in 99, trap in 11, STOP in 4).
- **Control store**: syspsi is a 32K-word store by its own layout (no
  address field reaches bit 15). This agrees with TM-862, TR-564,
  Giho 65(6) Fig. 3 and the thesis p.124 (TR-799 not re-checked here),
  and not with TM-858's 64 Kw.
- **Floats**: the int-to-single and int-to-double conversions round and
  normalise in microcode. Whether float add, multiply and divide use the
  FPP is not decided ("Second milestone", Floats).
- **sysinit**: not re-decoded here. `asm/pu_sysinit.py` and
  `docs/pu_microcode_inference.md` 5 hold its map (init microcode at
  5000, three tag tables 5280 / 52c0 / 5300, messages, the mnemonic
  table at 5b81 + index, the decode-table copy at 6800). KL0 facts added
  here: sysidat.py items 5 and 6 (5280 is KL0's table; 52c0's role is
  open). Still open: what the init microcode at 5000 initialises.

## sysidat (step 1)

| Item | Finding | Label |
|---|---|---|
| Packing | `sysidat[i] = (v1 & 0xffff) << 48 \| t2 << 32 \| v2` of `pimm.MEkbn`'s entry i, classes 0/1, in 496 of 512 entries; bits 47-40, 56, 61-63 zero in all 1040 words; so the 56-bit nano-code is `(w >> 48) << 40 \| w & (2^40 - 1)`, the value `ref/pu/setup.nano` reads for KL1, and Fig. 3-22 (thesis p.127) lies on it as `setup.NANO` | MEASURED (HELD-SOURCE comparison) |
| The other 16 | 0x1a0-0x1af (putBYTE .. getwTAG, the byte / vector / string I/O built-ins) differ; `pimm.MEkbn`'s versions of all 16 are sysidat 0x400-0x40f, in order | MEASURED; "two variants of the I/O built-ins" INFERENCE |
| Index | class << 8 \| opcode, class 0 = pmi (cell tag 0x20), 1 = blt (0x21): all 182 pmi / blt rows of `psi/kl0_opcodes.tsv` land on populated entries (175 with blt as class 0; 177 and 170 before KNOV's five rows, 2026-12-09), and sysinit's mnemonic for each names the row (put_value_t PVALT, add ADD, proceed PROC, allocate ALLOC, get_integer GINT, ...; `--names`) | MEASURED (two witnesses) |
| Start | bits 36-35 zero: the low 15 bits; else (index >> 7) << 11 \| the low 10 bits (MAF): 471 of 471 populated entries land on non-zero syspsi words; the KL1 table's rule on the same bits | MEASURED (`docs/psi_microword.md` 4.4) |
| Field meanings | ODPF, ODSF, OS1F / OS2F, EMO1 / EMO2 read as for KL1 (the nano twin, below) | INFERENCE |

Pins: 471 populated (455 KL0 + 16), digest `9db1d85d19e57f27`, the
counts above, the six named rows, the svct columns (5280 col 5, 52c0 col
1).

Found in passing (not acted on; `psi/` is another agent's critical
path): sysinit's names read some kl0_opcodes.tsv rows differently, for
example pmi c4 / e4 (both `try_me_else` in the tsv) are TRYM / FTRYM,
pmi d0 / d2 / dc are CUTM / CUTMP / MCUTM, blt 25 (`class_object`) is
LOCelm. A follow-up for the PSI side.

## The harness (step 3, first part)

The method is `ref/pu/routine_check.py`'s (F2). `psi/kl0.py` runs a
held workload and drives itself through `Machine.trace` (kl0.py is not
edited). Each executed instruction is censused by decode index and
operand shape. For a kind with a set-up form, the model's register
file before and after it go into a FRESH PU (MODEL-STARTED). The held
syspsi words run from sysidat's start to the end word, and the PU's
registers are compared with the model's.

- **Workload (HELD-SOURCE).** `kl0.census()`: every method of the
  classes of the six held packages (`pimfep`, `pimscsi`, `pimmcsp`,
  `pimmutil`, `mpsicspR`, `paragraph`) that need no SIMPOS class, each
  called once. These are compiled ESP programs that ran under SIMPOS.
  SIMPOS's own classes are not held (`docs/simpos/README.md`). 24,860
  pmi / blt instructions of 98 kinds are executed (24,718 before Utter,
  2026-12-09); 1,534 of them are of a
  kind with a form.
- **Projection (OURS).** int -> (0, v mod 2^32) (KL0 tag 0 = int,
  layers/KL0.md 2 anchor; PINT's own nano immediate EMO2 is 0). atom ->
  (1, serial). Anything else -> (3f, serial), an opaque word. An
  unset register is STALE.
- **Compared.** Every A register (0..31) after the instruction; no
  memory written; the routine reached its end word with no micro
  return pending.
- **Agreement by construction.** The routing of operands into MDR1 /
  MDR2 is the stand-in's (OURS). What the held words decide is the
  destination (DSTF 9 / a / b = A[x] / A[y] / A[z]), the value passed
  or computed (ALU add / subtract, CNDF 7 EM1 09 overflow), the result
  tag (TGIF 2 stamp), and the routine's path and end (sysidat's start,
  the conditional ends 0455 / 1121 / 1131 / 11a2 / 11a8). An opaque
  word that reaches a tag condition (CNDF 8-f) is a STOP, not an arm
  picked by the projection.

### The KL0 PU and S stage (`kl0_pu.py`)

- `KL0PU` is `ref/pu/pu.py`'s `PU` with the WCS set to syspsi.
  `pu.py`'s 121 word-scoped addresses (every `*_WORDS` / `*_FRAMES`
  set, all image-2 addresses below 6800; `kl0_pu.py --counts`) raise if
  a KL0 run executes one (KL1_SCOPED); none is executed on the paths
  run. The tag table is sysinit 5280 since the second milestone (it
  raised before). The KL1 dereference is not used.
- FORMS0. Each form is the KL1 form (`ref/pu/setup.FORMS`) of the KL1
  entry with the same nano-code from ACF to EMO1 (the "nano twin"),
  checked at run time. Otherwise it is OURS, with the support named:

| KL0 kind | Start | Form | Basis |
|---|---|---|---|
| pmi a3 put_value_t A, X | 0c02 | MDR1 := A[y] | twin put_value, the same nano-code and the same word (31da): INFERENCE |
| pmi a7 put_integer A, n | 0806 | MDR1 := (EMO2, sign-extended n) | twin put_integer (31cd, the same word): INFERENCE; the sign extension INFERENCE as kl0.py's |
| blt 40 add, 41 subtract | 1120, 1130 | MDR1 := A[x], MDR2 := A[y]; COND := both int | twin add / subtract (ACF 5 vs 4): INFERENCE; a non-integer operand is a STOP (the S-stage dereference, DFF 2, is not modelled) |
| pmi 21 get_variable_t A, X | 0454 | MDR1 := A[x] | no twin: OURS, with support (0454 writes A[y] from MDR1) |
| blt 45 add_constant, 46 subtract_constant | 11a1, 11a7 | MDR1 := A[x], MDR2 := (EMO2, the y byte); COND := A[x] int | no twin: OURS, with support (11a1 / 11a7 are ADD's / SUB's first word); COND INFERENCE as ADD's |

Of the 455 populated KL0 entries, 116 have an exact nano twin in KL1
(93 of them with a KL1 form; `kl0_pu.py --counts`, measured at master
7650e09c: the counts move when ref/pu adds forms, so they are not pinned). The kinds executed most often (GVARP,
ALLOC, UVART, TRYM, ...) have none. They need the environment and
choice-point frames in memory, which is the next step.

### Census (`--suite`, pinned)

| Kind | Run | Equal | Stop | Held words (equal runs) | Stop reason |
|---|---|---|---|---|---|
| pmi a3 PVALT | 196 | 196 | 0 | 0c02 | |
| pmi a7 PINT | 42 | 42 | 0 | 0806 (2 negative immediates) | |
| blt 40 ADD | 61 | 40 | 21 | 1120 1121 | bound-variable operand: S-stage dereference not modelled |
| blt 41 SUB | 11 | 1 | 10 | 1130 1131 | the same |
| blt 45 ADDcnst | 48 | 40 | 8 | 11a1 11a2 | the same |
| blt 46 SUBcnst | 45 | 40 | 5 | 11a7 11a8 | the same |
| pmi 21 GVART | 70 | 28 | 42 | 0454 0455 | 0454 CNDF 9 tag test on an opaque word (a variable, vector or instance: KL0 tag not decided) |

Samples are capped at 40 per shape. No sample differs.

**Lockstep (`--seq`).** The longest stretch of consecutive held
instructions all of a formed kind is `paragraph##predicate_bottom_icon`
(and `predicate_top_icon`) `draw_box/7` @39-@58: ADD / SUBcnst / ADDcnst,
32 instructions. Source: `p_icon2.esp:43-51`, held in
`pimos.tar.Z src_util/paragraph` (KNOWN-PLAINTEXT). It runs in one PU,
registers carried and never re-seeded, every register compared at every
boundary: **32 of 32 matched**. **STOP @59: pmi 2a get_list** (GLIST),
which has no set-up form.

## Injections, OBSERVED (`--injections --check`, `sysidat.py --injections`)

The "Moves" column of the first-milestone rows is what they moved on
2026-12-06. Since the second milestone most also move the new kinds and
the SYNTHETIC pins. The full observed set of every injection is
`kl0_check.INJ_OBSERVED`, re-observed on 2026-12-07: 31 injections, 29
caught (`no_scope_guard` and `div_alf_ovf_false` move nothing). Since the
third milestone (2026-12-08): 41 injections, 39 caught
(`no_scope_guard`, `ntos_cnd1_borrow`); `div_alf_ovf_false` is now caught
("Third milestone"). Since the fourth milestone (2026-12-10): 52
injections, 50 caught; the 11 new ones are in "Fourth milestone".

| Injection | What it plants | Moves (observed) |
|---|---|---|
| sysidat `pack_shift40` | high half read at bit 40 (the KL1 compaction) | equal_kl1_table |
| sysidat `start_low15` | always the low 15 bits | start_lands |
| sysidat `blt_class0` | blt indexed as class 0 | tsv_populated, named |
| `kl1_store` | WCS = the KL1 configuration (image 2 under 6800) | all 7 kinds, seq |
| `start_low15` | the same in the harness | ADD, SUB, ADDcnst, SUBcnst, PINT, seq |
| `blt_class0` | the same in the harness | ADD, SUB, ADDcnst, SUBcnst, GVART, seq, total |
| `opd_xy_swap` | DSTF/SC1F 9 <-> a (A[x] <-> A[y]) | GVART, PVALT, PINT |
| `opd_b_is_x` | DSTF/SC1F b = A[x] | ADD, ADDcnst, SUBcnst, seq (SUB's one sample has R = A) |
| `c16_unsigned` | put_integer's / get_integer's immediate not sign-extended | PINT, synth GINT 2700ffff |
| `int_tag1` | the projection's int tag 1 (atom 0) | ADD, ADDcnst, SUBcnst, PINT, seq |
| `twin_off_put_value_as_integer` | put_value_t given put_integer's form | PVALT |
| `s_cond_false` | the S stage's COND false | ADD, SUB, ADDcnst, SUBcnst, seq |
| `c8_in_mdr1` | add/subtract_constant's operands swapped | ADDcnst, SUBcnst, seq |
| `opaque_guard_off` | opaque words may reach a tag test | GVART: all 70 "equal", the 42 opaque samples taking 0454's not-undefined arm, an agreement the projection makes (why the guard exists) |
| `no_scope_guard` | the KL1_SCOPED guard off | nothing: no word-scoped address is on the paths run (expected) |
| `tgt_52c0` | the tag table 52c0 | GINT, synth GINT |
| `tgt_col_tdpf` | the column TDPF, not 7 - TDPF | GINT, synth GINT |
| `tgt_none` | no tag table (the first milestone) | GINT, synth GINT |
| `cnd5_ne` | CNDF 5 = not equal | GINT, synth GINT |
| `leave_off` | no fail / exception exits (LEAVE) | GINT, synth ADD, SUB, ADDcnst, SUBcnst, MULcnst, GINT |
| `seed_stale_off` | W / R registers not seeded STALE | DIVcnst, GINT, synth DIVcnst, GINT, refused |
| `mul_cnd1_off` | 1414 / 1418 / 1419 carry not carried | MULcnst, synth MULcnst |
| `mul_shift_off` | the multiply's shift words not carried | MULcnst, synth MULcnst |
| `mul_jr_off` | 1428 goto jr not carried | MULcnst, synth MULcnst |
| `div_prior_off` | 148d prior not carried | DIVcnst, synth DIVcnst, refused |
| `div_shift_off` | the divide's shift words not carried | DIVcnst, synth DIVcnst, refused |
| `div_alf_ovf_off` | 1490 alf_overflow not carried | DIVcnst, synth DIVcnst, refused |
| `div_const_off` | 1494 / 1498 / 149b EM1 constant not carried | DIVcnst, synth DIVcnst, refused |
| `div_j1_off` | 1496's own COND not carried | DIVcnst, synth DIVcnst, refused |
| `gint_form_off` | get_integer has no form | GINT, total, synth GINT |
| `mul_cnd1_borrow` | 1414 / 1418 / 1419 read as a borrow (rival reading) | synth MULcnst (10 DIFFER), MUL |
| `div_prior_plus1` | prior read as count + 1 (rival reading) | DIVcnst (5 DIFFER), synth DIVcnst, DIVIDE, refused |
| `div_alf_ovf_false` | 1490's alf_overflow always false (rival reading) | nothing: no sample overflows there (NOT discriminated). Third milestone: synth DIVIDE (-2^31 / -1 ends normally where both trap) |
| `c8_in_mdr1_muldiv` | multiply / divide_constant's operands swapped | DIVcnst (19 DIFFER), synth DIVcnst, refused; the multiply is symmetric |

Since the third milestone the 'synth refused' key is retired (kl0.py
refuses no SYNTHETIC case), so it no longer appears in any moved set; the
first-milestone rows above that list "refused" moved it then. Every
current set, the new 'floats' and 'edr' keys included, is
`kl0_check.INJ_OBSERVED`. The third milestone's new injections:

| Injection | What it plants | Moves (observed 2026-12-08) |
|---|---|---|
| `model_no_trap` | kl0.int32 never traps (kl0.py patched in-process) | synth ADD, SUB, MUL, DIVIDE, ADDcnst, SUBcnst, all three MULcnst (FINDING again) |
| `model_div_floor` | kl0.trunc_div floors | synth DIVIDE, DIVcnst /3, /10, /2, /4 |
| `trap_codes_swapped` | Trapped.CODES 6 <-> 9 | every synth cell with a trap |
| `either_flag_off` | no flag arms | synth DIVIDE (4 STOP) |
| `ntos_prior_off`, `ntos_shift_off`, `ntos_cnd1_off` | NtoSFL's carried readings removed | floats (21 of 22 STOP) |
| `ntos_cnd1_borrow` | 1e90's carry read as a borrow (rival) | nothing (NOT discriminated) |
| `model_round_half_even` | kl0.py's Flt.of_int rounds half to even again (decision 7 undone) | floats (19 equal, 3 FINDING) |
| `edr_em1_shift` | the EDR count looks for special registers 22 / 23 | edr (85 words) |

PSI-side injections (`python3 tools/inject_run.py
tools/injections/kl0_decision6.json`, OBSERVED 2026-12-08, each planted in
psi/kl0.py and restored by reversing the patch; tests
`psi/test_kl0.py::Decision6Integers`):

| Injection | What it plants | Failed (observed) |
|---|---|---|
| `no_overflow_trap` | int32 never traps | test_census_outcome, test_divide_truncates, test_overflow_edges |
| `bound_off_by_one` | 2^31 accepted | test_census_outcome, test_divide_truncates, test_overflow_edges |
| `div_floor` | x // y | test_divide_truncates |
| `zero_div_as_overflow` | a zero divisor traps integer_overflow | test_zero_divisor |
| `add_const_unchecked` | add_constant unbounded | test_overflow_edges |
| `trap_not_raised_subclass` | Trapped not a Raised | test_divide_truncates, test_overflow_edges, test_zero_divisor |

## Second milestone (2026-12-07)

### The KL0 tag table (`sysidat.py` item 6, pin `kl0_tgt`)

Of the KL0 entries with TDPF non-zero, 19 reach a case_branch on their
straight line from the start before any E-stage case_tag_setup. So the
TDAR each one ORs in is the S stage's (JMPF 2: base = address + EM3
signed; JMPF 3 with CNDF 0: the page-relative base). Every byte of each
candidate column was ORed into each base:

| Table, column | Bytes | Land on a non-zero word | Overlap the base |
|---|---|---|---|
| **5280, 7 - TDPF** | 184 | **184** | **0** |
| 5280, TDPF | 144 | 131 | 12 |
| 52c0, 7 - TDPF | 157 | 118 | 28 |
| 52c0, TDPF | 139 | 118 | 11 |
| 5300 (KL1), 7 - TDPF | 295 | 189 | 87 |
| 5300 (KL1), TDPF | 299 | 205 | 72 |

So KL0's table is 5280, read by KL1's column rule (MEASURED). The PU
runs with it (`kl0_pu.KL0_TGT`). get_integer runs on it: the integer
tag's byte in column 6 is 08, and 0026's case_branch goes to 0010 | 08 =
0018, which ends if the values were equal and otherwise goes on to 0019
(fail). What 52c0 is for stays open.

### New kinds

| Kind | Start | Form (`kl0_pu.FORMS0`) | Run | Equal | Stop |
|---|---|---|---|---|---|
| blt 48 MULcnst | 11ad | x_c8, as add_constant (the same nano-code but MAF) | 16 | 16 | 0 |
| blt 49 DIVcnst | 11b1 | x_c8 | 23 | 22 | 1 (a variable operand) |
| pmi 27 GINT | 0026 | x_c16_tag: MDR1 := A[x], MDR2 := (EMO2, sign-extended n), TDAR := TGT[7 - TDPF][tag] | 47 | 7 (6 go on, 1 fails as the model does) | 40 (a variable: binding is memory) |

Each form is OURS with support. The multiply and the divide are long
loops. They run on the held words because each word takes the reading
its image-2 twin already has. The twin readings are carried word-scoped
to syspsi in `kl0_pu.KL0_WORDS`; each word joins ref/pu's set only while
it is evaluated:

- **Multiply 1412-1430** (11ad -> 1412) is the radix-16 digit loop of
  image 2's 24c0-24e8, at offset 10c0, with its digit table at 1400 | JR.
  Comparing 1400-1428 with 24c0-24e8: 9 words equal, 7 differ only in
  page bits, 13 in at most 4 bits, 12 in more. The carried readings:
  CND1 1414 / 1418 / 1419 (equal words), shifts 141d / 1425 / 1427, JR's
  write 1427, goto jr 1428. Three shift words have no close twin and
  take only the generic ALF 3 reading: 1424, 142c and 142e.
- **Divide 1489-14a4** (11b1 -> 1439 -> call 1489) is image 2's
  2521-253c at offset 1098. Comparing 1485-14a4: 21 words equal, 5
  differ only in page bits, 3 in at most 4 bits, 3 in more. The carried
  readings: prior 148d, shifts (DIV_SHIFT), alf_overflow 1490,
  MCF_EM1_CONST 1494 / 1498 / 149b, 1496's own COND. divide_constant's
  tail 1439-1444 repeats 147d-1488.
- **Leaving the routine** (`kl0_pu.LEAVE`, INFERENCE): 08c3 is the
  common fail word (145 held jumps to it, after XR := R18) and 682c is
  the exception entry (155). A run stops there, and the micro stack is
  dropped.
- **Registers the model does not hold**: W and R start STALE (OURS).
  Before, a read of one stopped the run at once (the divide at 1490,
  W14).

What the injections show about the carried readings (observed
2026-12-07, `--inject NAME --suite`):

- **Discriminated** (a wrong reading gives a wrong answer, DIFFER):
  `div_j1_off` (1496 read by the generic COND: 22 DIFFER),
  `div_prior_plus1` (prior read as count + 1: 5 DIFFER, the rest STOP),
  `mul_cnd1_borrow` (1414 / 1418 / 1419 as a borrow, not a carry: the
  held samples stay equal, 10 SYNTHETIC cases DIFFER), `c8_in_mdr1_muldiv`
  (the constant in MDR1: the divide DIFFERs 19 + 57; the multiply is
  symmetric and does not move), `cnd5_ne` (GINT 7 DIFFER),
  `c16_unsigned` (the held `27 00 ffff` cell: 1 DIFFER).
- **Needed only** (without the reading the run STOPs; no rival
  reading was tried): `mul_shift_off`, `mul_jr_off`, `div_shift_off`,
  `div_const_off`, `div_alf_ovf_off`, `seed_stale_off`, `tgt_*`.
- **Not discriminated**: `div_alf_ovf_false` (1490's alf_overflow read
  as always false) moves nothing. No sample overflows there.

### SYNTHETIC sweep (`--synth`, pinned)

Each cell is run with the register bytes and constant it has, A[x]
(and A[y]) taking every value of `SYNTH_VALUES` (pairs from
`SYNTH_PAIRS`). The cells are: the first held cell of each kind; each
other held constant of multiply_constant / divide_constant (on the first
cell's registers); the held `27 00 ffff` (`fep_message_assembler
take_argument/5` @17d, which the census does not reach); and SYNTHETIC
cells for multiplier 7, divisors 3 and 10, and multiply / divide (blt
42 / 43). multiply / divide have no executed held cell (their held uses
are on floats) and are given add's form: they have add's nano-code but
MAF, and 1140 / 1150 go to the same loops 1412 / 1489 (OURS, with
support). Each result is compared with `psi/kl0.py`'s own `op_` method
on the same registers (a bare Machine; kl0.py is unchanged).

| Cell | Cases | Equal | FINDING | Model refuses |
|---|---|---|---|---|
| ADD 40010302 | 100 | 82 | 18 | |
| SUB 41000400 | 100 | 82 | 18 | |
| MUL 42010201 (SYNTHETIC) | 100 | 57 | 43 | |
| DIVIDE 43010201 (SYNTHETIC) | 100 | 30 | | 70 |
| ADDcnst 45030103 | 26 | 25 | 1 | |
| SUBcnst 46020107 | 26 | 25 | 1 | |
| MULcnst 48000700 (SYNTHETIC, x7) | 26 | 21 | 5 | |
| MULcnst 48030404 (x4) | 26 | 21 | 5 | |
| MULcnst 48031404 (x20) | 26 | 19 | 7 | |
| DIVcnst 49000300 (SYNTHETIC, /3) | 26 | 15 | | 11 |
| DIVcnst 49000a00 (SYNTHETIC, /10) | 26 | 15 | | 11 |
| DIVcnst 49030203 (/2) | 26 | 15 | | 11 |
| DIVcnst 49030403 (/4) | 26 | 15 | | 11 |
| GINT 2700ffff (held, not reached) | 26 | 26 | | |
| GINT 27010005 | 26 | 26 | | |

- **FINDING, one kind of difference, 98 cases**: on a result beyond 32 bits, the held words take the
  exception entry 682c. ADD goes 1120 (CNDF 7 EM1 09, the overflow) ->
  1121, which ends only without overflow -> 1122 -> 1129 -> 1128 -> 682c.
  SUB does the same from 1130. The multiplies go through the loop's
  tail 1436 -> 1429 -> 142a. `psi/kl0.py` computes the
  unbounded Python integer (e.g. 2147483647 + 1 = 2147483648). This is a
  gap in the PSI side, not acted on here: `psi/` belongs to another
  agent's path.
- **Model refuses (114)**: `psi/kl0.py` refuses a divide with a
  negative operand ("rounding of a negative quotient unwitnessed") and
  a divide by zero. The held words truncate toward zero in all 99 such
  cases with an answer (divisors 2, 3, 4, 10 and DIVIDE's divisors of
  either sign): -7 / 4 = -1, -10 / 3 = -3, -1 / -1 = 1, -2147483648 / 4
  = -536870912. They take the exception 682c for a zero divisor (10)
  and for -2147483648 / -1 (1). Four cases (0 / a negative) STOP at
  1482, whose flag sw01 the model does not give. All are pinned in
  `SYNTH_REFUSED_PINNED`, as an input for the PSI side.
- get_integer: the held cell's immediate succeeds and every other value
  fails, as the model does. This discriminates CNDF 5's polarity and the
  tag table on KL0 (`cnd5_ne`, `tgt_*`).

### Control-store size (what syspsi's layout says)

- syspsi has 32,768 words, non-zero up to 7fff.
- None of its 1455 absolute calls (JMPF 5, a 16-bit EM operand) targets
  8000 or above, and none of its 3973 JMPF 1 jumps sets EM bit 15.
- The highest decode start is 775a. The 11 sysidat words with bit 15
  set are all paged-form entries, where bit 15 is not part of the
  start address.
- So the KL0 microprogram addresses a 32K-word store with 15-bit
  addresses (MEASURED).

The sources, with page images checked:

- Agree with 32K: Giho 65(6) printed p.84 (PDF p.90) Fig. 3, the PSI/UX
  inference part, "WCS 32Kx64 ビット" with `WCS_ADR<14:0>`; TM-862 PDF
  p.6 (printed p.4) "32K-word WCS"; TR-564 PDF p.3 Fig. 1 "WCS
  (32Kw x 64b)". The thesis also gives 64 bit x 32 Kw on p.124
  (`docs/psi_microword.md` 3b). TR-799 was not re-checked here.
- Disagrees: TM-858 PDF p.1 (printed p.2), "64-bit by 64-Kword writable
  control store" and a "16-bit by 32-word microprogram address stack"
  (16 bits would address 64K).

INFERENCE: TM-858 describes the PU chip's design limit (its address
stack is 16 bits wide). The boards and the held firmware use 32K, and
KL0 and KL1 are swapped into it (`docs/icot_software_survey.md`:
"dynamically swapped"). The same TM-858 page gives the decode table as
54-bit by 512 words and the TGT as 8-bit by 512 words. sysidat's nano
field is 56 bits, and its KL0 half has 512 entries (+16). Each tag
table is 64 tags x 8 columns = 512 bytes.

### Floats (for the owner's 2026-12-07 float decision; nothing changed then; the tie rule was decided at the third milestone, see "Decision 7")

- **int -> single (NtoSFL, blt 6c)**: 1350 -> 1d5e-1d60 -> 1e8f-1e94
  -> 1e7f-1e82. It normalises in microcode (1d5e `prior(XR)`, 1d60
  shift_left, looping). At 1e8f it loads YR := 80, adds it to the
  left-justified 32-bit mantissa (1e90), shifts right (1e93), and
  assembles the result word (1e82). So the rounding is done by the
  microcode: an add of half the dropped byte, then a shift (INFERENCE).
  Whether a tie is then made even (1e91-1e94: xor and a conditional
  jump) is not decided.
- **int -> double (NtoDFLT, blt 60)**: 1338 -> 1d13-1d19 -> 1e83-1e8e.
  It normalises in microcode (prior, shift) and splits the mantissa
  over two words written to memory (1342 / 1343, 1e89 / 1e8a). This is
  exact, so no rounding is needed.
- These were read from the words, not executed (INFERENCE), and the
  walk stopped at 6800 (shared code). On the words walked, no field
  that rassy names `edr` was identified; the memory writes above and
  1eb6's read of [R05] are ordinary memory operations.
- **Float add / multiply / divide**: not traced. multiply / divide's
  integer arms are the microcode loops above. Their float arms go into
  shared code (6800 and above) that this milestone does not follow.
  rassy names `edr write_command`, `edr write_data` and `edr read`
  (EDR: Giho Fig. 3's bus to the FPP), but which microword field values
  those are is not decoded. So **whether the float arithmetic calls the
  FPP is not decided**.
- The thesis p.130 (PDF p.69, page image checked) says that multiply
  and divide are done fast with the floating-point processor, so the
  ALU has no function for them. syspsi's KL0 integer multiply / divide
  / multiply_constant / divide_constant are instead loops of ALU shifts
  and adds in the PU's microcode (1412-1430, 1489-14a4), executed equal
  here. INFERENCE: the thesis describes the PSI-III design target, and
  this firmware does integer multiply and divide without the FPP.

## Third milestone (2026-12-08)

### Decision 6: kl0.py integers follow the firmware

Owner decision 6 (2026-12-08, "Do recommended", `docs/pu_fast_plan.md`):
the second milestone's FINDING is closed in `psi/kl0.py`.

- `kl0.int32(r, what)`: a result outside [-2^31, 2^31) raises
  `kl0.Trapped('integer_overflow', ...)`. Used by add, subtract,
  multiply, add / subtract / multiply_constant, and also by minus and
  floating_point_to_integer (INFERENCE: their words are not run).
- `kl0.trunc_div(x, y, what)`: the quotient truncated toward zero; a
  zero divisor raises `Trapped('integer_zero_division')`, and -2^31 / -1
  raises integer_overflow. Used by divide, divide_constant and
  divide_with_remainder (INFERENCE for blt 44: its own words are not
  run). These replace the old refusals (a negative or zero operand).
- `Trapped` subclasses `Raised`: nothing catches it, as with any uncaught
  exception (OURS). What SIMPOS's handler does after 682c is not
  modelled. A census row that traps is an 'exception' with cause 'trap'.
- The codes, MEASURED on the held words: on the way to 682c the words
  write a constant into W16. It is 6 on an overflow (1129 from ADD /
  SUB, 1429 from the multiplies, 14a5 from divide's -2^31 / -1) and 9 on
  a zero divisor (14a7). `Trapped.CODES` holds them, and `kl0_check`
  compares a trap by them: the model's kind must give the held W16. The
  values are read under ref/pu's SC2F 8 reading. The kind names come
  from PIMOS's KL1 exceptions, integer_overflow / integer_zero_division
  (`docs/wp5_evidence.md`, INFERENCE). Lineage, PRINTED for the PSI-I
  only: TR-021's microword has a 32-bit overflow flag v32 and
  multiply / divide shift steps (`docs/psi1_microassembler.md`, Tables
  4.3 and 4.4a).

Effects outside ref/psi3, row by row:

- `psi/test_csp.py`: one CSP census row moves from refused to exception.
  `random_scheduler next_pe/3`, called with unbound arguments, reaches
  divide_with_remainder 0 / 0. The categories move run +1, artefact -1.
- `psi/test_espc.py` `test_divide_signs`: divide_with_remainder by zero
  now traps (it refused).
- `psi/kl0_opcodes.tsv`: the rows blt 40-49 say so.
- No other psi test moved (quick_checks PASS). MENDELS: the re-tape
  could not run here, because no PROMPT.pkl is on disk (the last one was
  in a cleared scratch directory). `psi/test_mendels.py` replays the
  pinned tape and passes, so the PSI side sends the same packets.

### SYNTHETIC sweep after decision 6 (`--synth`, pinned)

| | Second milestone | Third milestone |
|---|---|---|
| Cells | 15 | 16 (+ divide_constant 49000000, by zero, SYNTHETIC) |
| Cases | 686 | 712 |
| equal | 474 | **712** |
| FINDING (overflow) | 98 | 0 (the 98 equal: both trap, W16 6) |
| REFUSED by kl0.py | 114 | 0 |
| ... of which held truncation | 99 | equal (trunc_div) |
| ... of which held zero-divisor trap | 10 | equal (both trap, W16 9) |
| ... of which -2^31 / -1 | 1 | equal (both trap, W16 6) |
| ... of which 0 / a negative (STOP at 1482, sw01) | 4 | equal, either sw01 |

The four 0 / negative cases: the divide subroutine returns at 14a9 on a
zero dividend, before 1491's `reset_sw01` or 14a4's `set_sw01` (rassy
names; MCF EM1 04 / 0c), and 1482 branches on sw01. So sw01 is
whatever the instruction found. `kl0_check.either_flag` runs such a case
once with each value: both give the quotient 0, equal (OURS: the sweep
has no caller to set the flag).

Census of held samples: unchanged, 559 run, 432 equal, 0 differ, 127
STOP.

### The FPP and the EDR

- What the EDR is, PRINTED: on the PSI/UX, the PU's data-cache bus goes
  through EDR / EADR onto the internal I/O bus that carries the FPP and
  the IOC (IPSJ ARC 91-7, Masuda, Matsumoto, Ikeda 1991, PDF p.6,
  Fig. 5; the same figure gives WCS 32K x 64 bits, agreeing with the
  control-store result above). The PSI-I read the FPP as source
  registers frdr0-7 instead (TR-021, `docs/psi1_microassembler.md`).
- How a word accesses it, HELD-SOURCE: the held rassy was run under
  `psi/kl0.py` on every field value (OURS runner, scratch, as the ref/pu
  rassy step). It prints `edr write_command` for DSTF e / f with EM1 30,
  `edr write_data` for DSTF e / f with EM1 31, `{edr, read}` for SC1F
  e / f with EM1 30 and `edr` for SC1F e / f with EM1 31. Its
  special_registers/3 numbers edr 31. No other field value prints edr.
- Which words do, MEASURED: **none**. 0 of syspsi's 32,768 words (and 0
  of pimm.MEkbn's two images) have those values (`kl0_pu.edr_words`;
  pin `edr` = 0; the injection `edr_em1_shift` looks for special
  registers 22 / 23 instead and finds 85 words (84 in syspsi, 1 in
  sysinit), so the count can find words). sysinit (8,286 words, the init
  microcode 5000-523f included) has none either. rassy over all 32,768 words prints no `edr` either.
- Where the float arithmetic goes (MODEL-STARTED probe, OURS S stage):
  add, multiply and divide on two tag-0a operands (the float tag:
  ptfdump's pool cell 0a, and NtoSFL's result stamp below) leave the
  integer path at 1124 / 1144 / 1154 and enter 4000- / 40ea- / 4145-.
  rassy reads 4000-42ff as ALU work (19 shift_left, 16
  shift_right_32m, 6 shift_left_rotate, 6 reverse_sub, 5 xor, 2 prior)
  with no misc-bus access.
- The routines were entered, not run: the probe stops at 4009 (MCF
  EM1 0a), 40f8 and 4153 (CNDF 1). So the claim rests on the EDR count.
- So **this firmware does not use the FPP** (INFERENCE from the zero EDR
  count, which is MEASURED, and the PRINTED PSI/UX bus): integer multiply and divide
  were already microcode loops (second milestone), and float arithmetic
  is microcode too. The thesis p.130's FPP is the design target or a
  later machine (the PSI/UX of ARC 91-7), not this control store
  (INFERENCE).

### Int -> single, executed (`--floats`, pinned)

NtoSFL (blt 6c, cell `6c 07 01 00`, c_bar_v.esp:250's) runs on the held
words: 1350 -> 1d5e-1d62 (normalise) -> call 1e8f-1e94 (round) ->
1e7f-1e82 (assemble). Its form is 'x' (MDR1 := A[x]; 1350 tests MDR1,
OURS with support). Four readings are carried, word-scoped
(`kl0_pu.NTOS_WORDS`, INFERENCE, the names HELD-SOURCE from rassy):
prior 1d5e, shift_left 1d60 and 1e7f, and the add's carry 1e90.

| Cases | equal to kl0.py | FINDING | Result tag |
|---|---|---|---|
| 22 | 19 | 3 | 0a on all 22 (the float pool cell's tag) |

As measured at the third milestone; since decision 7 the pin is 22 equal, 0 FINDING.

- **The tie rule (MEASURED)**: 1e8f sets YR := 80, 1e90 adds it below
  the kept 24 bits (cond carry), 1e91 tests the sign, 1e92-1e93
  renormalise on a carry (2^31 - 64 and 2^31 - 1 take them), and 1e94
  (rassy `xr xor yr`) returns; 1e95 is never executed. The only
  conditions formed on the path are carry and sign, so a tie cannot
  branch on the kept bit's parity. So a
  tie rounds **half away from zero**, on the magnitude, with the sign
  applied apart (1351 / 135c). 2^24 + 1 -> 4b800001, -(2^24 + 1) ->
  cb800001, 2^25 + 2 -> 4c000001. kl0.py's `Flt.of` rounded half to even
  (4b800000, cb800000, 4c000000): these were the 3 FINDING cases, 0
  since decision 7. Ties
  where both rules round up (2^24 + 3, 2^25 + 6, 2^31 - 64) and every
  non-tie case are equal.
- Acted on by decision 7 (2026-12-08): see "Decision 7" below.
- Injections: `ntos_prior_off`, `ntos_shift_off` and `ntos_cnd1_off`
  each STOP 21 of 22 cases (needed). `model_round_half_away` (kl0.py
  rounding as the held words) turned the 3 FINDING cases equal; since
  decision 7 it is replaced by `model_round_half_even`, which turns
  them back to FINDING.
  `ntos_cnd1_borrow` (1e90's carry read as a borrow) is NOT
  discriminated.

### get_integer 7/47 (what STOPs it; run at the fourth milestone: 47/47)

The 40 STOPs are A[x] unbound: kl0.py binds a variable, and the held
words would bind it in memory. GINT 0026 case_branches on TGT 5280
column 6 (`7 - TDPF`). rassy reads the rows:

| TGT byte | Tags (KL0) | Row | rassy |
|---|---|---|---|
| 00 | 6 | 0010 | call 6c07 (the trap table, class 3) |
| 02 | 5 | 0012 | `unify_write(mar1, mdr2)`, cond carry |
| 04 | 4 | 0014 | `unify_write(mar1, mdr2)`, cond carry |
| 06 | 7 | 0016 | cond COL |
| 08 | 0, 1, a-f, 10, 1b-22, 24, 25, 28 | 0018 | end if equal, else 0019 fail |

INFERENCE: KL0's unbound-variable tags are 4 and 5 (bound by a write of
the integer to the variable's cell at MAR1), and 6 is a tag that must
not reach get_integer (a trap). The numbering is not rassy's own tag
list (PIM's: undf 08, flto 30), since KL0's float is 0a. Raising 7/47
needs CCF 1b's rule (`unify_write`, undecided in ref/pu,
`ref/pu/readme/rassy.md`) and the S stage's dereference into MAR1.
Neither is decided here, so the count stays 7/47.

### Decision 7: kl0.py int -> single ties half away from zero

Owner decision 7 (2026-12-08, `docs/pu_fast_plan.md`): `psi/kl0.py`'s
blt 6c (`op_integer_to_floating_point`) now calls `Flt.of_int`, which
rounds the magnitude to 24 bits, a tie half away from zero, and applies
the sign apart, as the held words do (1e8f-1e90, above). Label: MEASURED
on the held words under four INFERENCE readings (prior 1d5e, shift_left
1d60 and 1e7f, carry 1e90); not OURS, and not independent of those
readings.

- `--floats` before / after: 19 equal + 3 FINDING -> 22 equal. The only
  lines that changed are 2^24 + 1, -(2^24 + 1) and 2^25 + 2 (kl0.py
  4b800000 / cb800000 / 4c000000 -> 4b800001 / cb800001 / 4c000001);
  the other 19 kl0.py words are unchanged. A scratch sweep of 468,000
  integers (300,000 random 32-bit, every integer in +-70,000, and 32,000
  constructed ties) found old and new differ only on a tie whose kept
  bit is even, by one ulp up in magnitude.
- Held census unchanged: `--suite` PASS, 559 run, 432 equal, 0 differ,
  0 FINDING, 127 stop. `--injections --check` PASS (41, 39 caught).
- The helper is used only by blt 6c. `Flt.of` (float add, subtract,
  multiply, divide, negation, and the PSI tests' float constants) still
  rounds through struct, half to even: OURS, unmeasured. blt 6d
  (float -> int) truncates toward zero and shares no helper. kl0.py has
  no double-precision path. `psi/espc.py`'s decimal literals (`3.14`)
  are packed by struct at compile time, a different conversion.
- MENDELS reach: the retape was NOT run (the only PROMPT.pkl found is
  a dangling symlink to a deleted checkpoint). Instead blt 6c's helper
  was wrapped and
  psi/test_mendels, test_mendels_drive, test_kl1graph, test_espc,
  test_tutorial, test_kl0 and test_librarian were run (401 tests OK):
  2212 calls, largest |n| 2^25 + 2, and only 3 calls round differently,
  all from test_float_ties' own ties. test_mendels_drive runs the PSI
  side against the pinned tapes (doc.json, execute.json, port.json,
  tsl.json), so no taped MENDELS operand of blt 6c is a tie and the
  packets PSI sends cannot change through it.
- PSI test `psi/test_mendels.py` Compile.test_float_ties (ESP through
  espc, blt 6c on the three ties, a both-rules-up tie and an exact case;
  control: float addition 2^24 + 1.0 stays 4b800000). Injections,
  OBSERVED (`python3 tools/inject_run.py tools/injections/kl0_decision7.json`):

| Injection | What it plants | Failed (observed) |
|---|---|---|
| `of_int_half_even` | blt 6c back to Flt.of (half to even) | test_float_ties |
| `of_int_truncates` | no rounding add (truncate) | test_float_ties |
| `of_int_sign_lost` | the sign dropped | test_float_ties |
| `add_half_away` | float addition rounds as blt 6c (the control) | test_float_ties |

## Fourth milestone (2026-12-10)

### Census before / after (`--suite`, pinned)

| | master fbc81b48 | fourth milestone |
|---|---|---|
| samples run | 562 | 550 |
| equal | 435 | **492** |
| differ | 0 | 0 |
| FINDING | 0 | **16** |
| STOP | 127 | **42** (GVART's opaque words only) |
| kinds with a form | 10 | 11 (+ get_nil) |

(The brief's 559 / 432 was the third milestone's; Utter's rows had
moved master to 562 / 435 before this milestone.) Row by row: GINT 7 ->
47 equal of 47; ADD 40 -> 61 of 61; ADDcnst 40 -> 48 of 48; SUB 10 STOP
-> 10 FINDING; SUBcnst 5 STOP -> 5 FINDING; DIVcnst 1 STOP -> 1
FINDING; GNIL new, 25 of 25. PVALT 196 -> 159 run and GVART 5 -> 4
shapes are the shape correction below, not a change in any run.

### Variables at the instruction (`Sample.vars`)

`workload()` kept `dict(self.x)`, a shallow copy: a variable's binding
was read after the whole workload, so all 666 get_integer variables
showed as `var-bound` (bound by the instruction itself). The trace now
records each variable's state when the instruction runs and when the
next one does. MEASURED: all 666 GINT variables are unbound at the
instruction and bound to an integer after it (chain length 1); the 21
ADD and 8 ADDcnst `var-bound` operands are bound to an integer before
it; the 10 SUB, 5 SUBcnst and 1 DIVcnst variables are unbound. Shapes now
use this state, so PVALT's 88 `var` and 79 `var-bound` samples are 164
unbound at put_value_t (one shape, capped at 40) and 3 bound (196 -> 159
run), and GVART's two variable shapes are one.

### The KL0 tag names, a second witness

GINT's TGT column 6 (third milestone, MEASURED) sends tags 4 and 5 to a
bind, 6 to the trap 6c07, 7 to a COL test. `pimmcsp##kl0_tag`'s
pairing (layers/KL0.md 2, INFERENCE by symbol order) names them gundf,
lundf, ref, hook, and 0a flt (the float tag measured from ptfdump's pool
cell and NtoSFL's stamp). Two independent readings agree on 4-7 and 0a.
Also: add's not-integer arm 1134 / 1124 tests 0a (to 4074 / 4000-) and
then 1a (bflt) before the exception.

### get_integer's bind (`kl0_pu.UNIFY_WRITE_WORDS`)

| Word | Fields (ref/pu's generic decode) | Reading |
|---|---|---|
| 0026 | SC1F 13 -> SD1F 1, SC2F 12 -> SD2F 1, MDR1 - MDR2, CNDF 5, JMPF 3 | XR := R13, YR := R12; case_branch 0010 \| TDAR |
| 0012 (lundf) | CCF 1a, SC1F 1f -> SD1F 6, MAR1 - YR (AS1F 6 AS2F 1, ALF 1), CNDF 1, goto 002d | [old MAR1] := MDR2; MAR1 := R1f; COND := carry |
| 0014 (gundf) | the same with MAR1 - XR (AS1F 3 AS2F 2) | the same, against R13 |
| 002d | end if COND | |
| 002e | CCF 16 (write_stack ++ mar1 mdr1), R1f := MAR1 + 1 (DSTF 1f) | [R1f] := the cell's word; R1f + 1 |

- **CCF 1a** (rassy: `unify_write mar1 mdr2`, HELD-SOURCE name) is read
  as a write of MDR2 at the MAR1 the word found, as CCF 12. Label:
  INFERENCE, word-scoped to 0012 / 0014. Support: KL1's bind after the
  same ODPF 4 set-up (`get_bound_value` 3880, `get_atom` 3801) is CCF
  12; syspsi has 201 words of CCF 18-1b, image 2's KL1 code none of
  18-1a (MEASURED; KL0 backtracks, KL1 does not: INFERENCE).
- **What this does not decide**: GINT's case_branch has already found the
  cell unbound, so "write" and "write only if still unbound" agree here.
  Any effect off the PU's registers and memory (rassy's TRB: undo,
  reset_TRB, read_TRB_top) is not modelled. ref/pu's open CCF 1b at
  203a (MC-OPEN-1, image 2's ECR cells) is NOT settled by this.
- **The trail**: 0012 / 0014's CNDF 1 is read as carry (a >= b, as
  `pu.CND1_WORDS`): a cell at or above the boundary ends at 002d, one
  below it is pushed at R1f (002e): the WAM's conditional trail. R12 /
  R13 as the local / global boundaries and R1f as the trail top are OURS
  names. `psi/kl0.py` trails every binding (`Machine.bind`): a declared
  difference with no effect on an answer, not a FINDING. carry against
  borrow is NOT decided by the model: the rival `gint_cnd1_borrow` is
  caught only against the WAM direction the arms expect.
- **S stage (OURS, with support)**: as KL1's ODPF 4 entries
  (`setup.S_CHAIN_ODPF4`), MAR1 := the variable's cell, MDR1 := the
  cell's word (gundf or lundf, the cell), TDAR from its tag. Support:
  0012 / 0014 write at MAR1, and 002e pushes MDR1 after MAR1 was
  reloaded, so MDR1 must name the cell.
- **Arms**: `kl0.Var` has no address, no gundf / lundf and no boundary.
  Each binding sample runs four times (tag 4 / 5, the cell above /
  below R12 = R13), cells at 40000000 + serial, trail top 60000000
  (OURS). Equal only if all four bind the cell to the model's value and
  write nothing else but, below the boundary, the trail push and R1f + 1.
  All 40 GINT samples run (of 666) and the 19 GNIL samples do.

### The S-stage dereference (`kl0_pu.sderef`)

A stand-in, OURS, as ref/pu's `setup.deref` (the thesis printed p.137:
the S stage follows references; DOCUMENTED that it is done there, not
how a register holds a variable). A register's word for a variable stays
opaque; sderef gives what its chain reached at the instruction: a bound
variable its value's word, an unbound one its cell. Used by the forms
whose nano-code dereferences (DFF 2 [corrected at the fifth milestone: DFF
is not a dereference flag]: xy_imm, x_c8; ODPF 4: GINT; ODPF
0: GNIL). Not by put_value_t / get_variable_t (whether they dereference
is open; GVART's 42 STOPs stay).

### FINDING: an unbound operand of an arithmetic built-in

| Kind | Samples | Held words | kl0.py |
|---|---|---|---|
| blt 41 SUB `41000400` (`paragraph##icon_button` @68) | 10 | 1134 (start \| 4, COND false) 1135-1138 -> 682c, W16 2 | Refusal 'unbound argument' |
| blt 46 SUBcnst `46020107`, `46020100` | 5 | 11a7 11ab 11ac 1143 -> 682c, W16 2 | the same |
| blt 49 DIVcnst `49020201` | 1 | 11b1 11b3 11b4 -> 682c, W16 2 | the same |

The not-integer arm tests the tag for flt (0a) and bflt (1a) and
otherwise writes W16 := 2 and enters the exception. Both tags 4 and 5
give it. xy_imm's start | 4 with COND false is KL1's `s_odpf3_xy` rule
(INFERENCE, the twin); x_c8's COND false likewise. **Owner decision**
(not covered by decision 6, which is about 32-bit results): should
`psi/kl0.py` raise `kl0.Trapped` (code 2) for a non-number operand of
blt 40-49, as it does for overflow? Recommendation: yes, as decision 6
(the firmware's exception, code 2; the kind name, e.g.
`illegal_argument`, INFERENCE until a PIMOS / SIMPOS source names code
2). It would turn the 16 FINDING equal and change the census rows whose
methods refuse there; MENDELS and the SIMPOS apps need their tests
re-run.

### get_nil (pmi 26, form `x_tag0`)

Nano-code ODPF 0, tag immediate atom (EMO2 1), TDPF 1. KL1's ODPF 0 rule
(`setup` `s_odpf0`): the entry when the operand's tag is the immediate's,
else entry | 4 with TDAR (INFERENCE as that rule). The held words fit it:
0020 tests MDR1's value for zero, 0021 ends, 0022 fails; 0024 (= entry
| 4) makes MDR2 := {atom, 0} (TGIF 2 EM1 1, ALU 0 + 0) and case_branches
on 0010 | TDAR, get_integer's rows. So nil is atom 0 (INFERENCE), and
`Proj` projects `kl0.NIL` so. 25 of 25 equal: 3 nil and 3 bound to nil
(0020 0021), 19 unbound (0024, then 0012 / 0014, four arms each).

### Injections (`--injections`, OBSERVED 2026-12-10)

52 injections, 50 caught (`no_scope_guard`, `ntos_cnd1_borrow` as
before). Every set re-observed; GNIL joins the sets of the injections
that move get_integer's rows (`kl1_store`, `start_low15`, `int_tag1`,
`tgt_*`, `mul_cnd1_off`), and `leave_off` now also moves SUB, SUBcnst
and DIVcnst (the FINDING runs leave by 682c). New:

| Injection | What it plants | Moves (observed) | Outcome |
|---|---|---|---|
| `uw_off` | CCF 1a not modelled | GNIL, GINT | STOP (needed) |
| `uw_mdr1` | rival: the data MDR1 | GNIL, GINT | DIFFER: the cell gets its own word |
| `uw_keep_tag` | rival: the cell keeps its tag | GNIL, GINT | DIFFER |
| `uw_new_mar1` | rival: the address the word loads (R1f) | GNIL, GINT | DIFFER: the bind lands on the trail |
| `gint_cnd1_off` | 0012 / 0014's carry not carried | GNIL, GINT | STOP |
| `gint_cnd1_borrow` | rival: borrow | GNIL, GINT | DIFFER: the trail on the other arm (the WAM direction, not kl0.py) |
| `sderef_off` | no dereference stand-in | ADD, SUB, ADDcnst, SUBcnst, DIVcnst, GNIL, GINT | STOP |
| `gint_bind_off` | the unbound arm refused | GNIL, GINT | STOP |
| `gnil_row_entry` | get_nil's other row the entry | GNIL | DIFFER: the 19 unbound fail |
| `nil_serial` | nil projected as any other atom | GNIL | DIFFER: nil fails at 0020; the bind is {atom, 0} |
| `undf_as_ref` | rival: the unbound cell tagged 6 (ref) | GNIL, GINT | STOP: column 6 sends ref to the trap 6c07 (6c81, CCF 0e) |

## Fifth milestone (2026-12-10)

### Census before / after (`--suite`, pinned)

| | fourth milestone | fifth milestone |
|---|---|---|
| samples run | 550 | 590 |
| equal | 492 | **550** |
| differ | 0 | 0 |
| FINDING | 16 | **0** |
| STOP | 42 | **40** (get_list's lundf arm only) |
| kinds with a form | 11 | 12 (+ get_list) |
| executed with a form | 1,563 | 3,398 |

Row by row:
- SUB 1 -> 11 equal of 11, SUBcnst 40 -> 45 of 45 and DIVcnst 22 -> 23
  of 23: the FINDINGs, closed by the owner decision.
- GVART 29 -> 71 of 71 (24 var, 1 vec, 17 instance).
- GLIST is new: 40 run, 0 equal (all STOP).
- Every other row is unchanged.

The lockstep `draw_box/7` now runs into get_list @59 (33 instructions, 32
matched). There A5 is unbound (write mode): lockstep now hands the PU the
sample's unbound variables, as `run_one` does. In the carried state MDR2
holds the previous instruction's value, so 002c's own carry(MAR1 - MDR2)
decides, and 002c is not in CND1_WORDS: STOP @59 at 002c.

### Owner decision: an unbound operand of blt 40-49 (`psi/kl0.py`)

Owner decision, 2026-12-10 (the recommended option of "Fourth milestone"
taken).
- **The change.** `kl0.Machine._num` replaces `_int` in the ten handlers
  of blt 40-49: add, subtract, multiply, divide, divide_with_remainder,
  add_constant, subtract_constant, minus, multiply_constant and
  divide_constant. An integer is returned as before. A float keeps
  `_int`'s refusal: a float is a number, and the float routines are not
  run. Anything else raises `kl0.Trapped('illegal_input')`, and
  `Trapped.CODES['illegal_input'] = 2`.
- **MEASURED on the held words, for an unbound operand:**
  - the 16 census samples (subtract, subtract_constant, divide_constant);
  - 12 SYNTHETIC cells, pinned as `unbound` (`UNBOUND_CELLS`): add,
    subtract, multiply and divide with the variable as either operand,
    and add / subtract / multiply / divide_constant.

  Every one takes 682c with W16 2 in both tag arms, by the kind's
  not-integer arm: 1124-1128, 1134-1138, 1144-1148 / 1143, 1154-1158 /
  1153, 11a1 11a5 11a6 1143, 11a7 11ab 11ac 1143, 11ad 11af 11b0, and 11b1
  11b3 11b4.
- **INFERENCE:** blt 44 and blt 47 (their words have no form here), and a
  bound non-number such as an atom or a vector (the same not-integer arm,
  which tests only flt 0a and bflt 1a).
- **The name is INFERENCE.** `illegal_input` is PIMOS's language-defined
  exception for a built-in's wrong-type argument (`docs/wp5_evidence.md`),
  and no PSI source names code 2. The held PIM/m firmware numbering
  (`excpt_tbl.kl1`: illegal_input 0, integer_overflow 3,
  integer_zero_division 4) is not W16's (6, 9), so its row 2
  (`out_of_bounds`) is not taken.
- **The harness.** `run_sample` asks the model (`model_op`) about a held
  blt 40-49 sample that did not go on. A trap is compared by its code, as
  the sweep compares one.

Ripple: every pin that moved, row by row against the tree before. The
four censuses (CSP, the six packages, FEP plain and with recipes) were
run in one process with and without `_num` (`_int` restored), with
variable names normalised. 31, 18, 1 and 1 rows change, every one from
refused 'unbound argument' to exception 'illegal_input'. Nothing else
changes.

| Pin | Before | After | Rows |
|---|---|---|---|
| `psi/test_csp.py` test_totals | refused 5,732, exception 1 | 5,701 / 32 | 31 CSP rows called with unbound arguments: add 13, subtract 8, multiply 7, divide_with_remainder 3. By class: csp_eyecon draw_* 13, the music classes 7, performance_meter 3, the create/8 of six csp_* classes, csp_dummy_master_pe init/3, pseudo_pe_process initiate/4 |
| `psi/test_csp.py` test_categories | run 5,204, artefact 5,367 | 5,235 / 5,336 | the same 31 (an exception runs to completion) |
| `psi/test_kl0.py` test_census | refused 183 | 165, exception 18 | paragraph icons: get_code/4 (subtract, 10) and draw/6 (subtract 5, divide_with_remainder 2, divide_constant 1), the rows the 16 FINDING samples came from |
| `psi/test_espc.py` Behaviour test_census | both refused 83, same outcome 142 | 65 / 160 | the same 18, trapping on both sides. `espc.behave` now records an exception as `kl0.census_row` does; it had no `except` for one |
| `psi/test_espc.py` test_fep_census, test_step3f_census_recipes | refused 456 / 375, exception 16 | 455 / 374, 17 | pimscsi scsi_handler release_TMSG/2 (subtract) |
| `psi/test_espc.py` MendelsMinus | `neg` on an atom refuses | traps | blt 47 on an atom (INFERENCE) |

- **MENDELS.** The tape was re-recorded from
  `~/pim-checkpoints/PROMPT.pkl`: 251 exchanges, identical byte for byte
  to the pin.
- **SIMPOS apps.** No app route moved: the gog_esp, fuzclust and
  test_csp app pins did not change beyond the rows above.
- **Other checks.** `tools/run_everything.py --check` and
  `psi/esp_census.py --check` PASS.
- **Not edited.** `psi/kl0_opcodes.tsv`'s blt 40-49 rows are unchanged,
  because the description column feeds generated docs. This README and
  `kl0.Machine._num` hold the rule.

### get_variable_t: how a register holds a variable (`kl0_pu` 'x_reg')

Read from the held words, using ref/pu's generic decode and the held
rassy's names (run under `psi/kl0.py`, scratch runner):

| Word | Fields | rassy | Reading |
|---|---|---|---|
| 080f (put_variable_t) | ADF 3, AS1F 6, TGIF 2 EM1 4 | `{mdr1, mar1} := mar1`, to_DST 4 | MDR1 := {4, the new cell} |
| 0810 | CCF 16 | `write_stack ++mar1 mdr1` | the cell := its own word {gundf, itself} |
| 0811 / 0812 | DSTF 9 / a, AS1F 4, TGIF 2 EM1 6 | `@r1` / `@r2` := mdr1, to_DST 6 | A[x], A[y] := **{6, the cell}** |
| 0c00 (put_variable_p), 0c14 (put_unsafe_value) | DSTF 9, TGIF 2 EM1 6 | `@r1` := mdr1, to_DST 6 | A[x] := {6, the Y cell} |
| 0454 (get_variable_t) | DSTF a, AS1F 4, CNDF 9 EM1 4 | `@r2` := mdr1, cond tag(mdr1 = 4) | A[y] := MDR1; COND := its tag is gundf |
| 0455 | JMPF 1 EM3 3 | | end unless COND |
| 0456 | **DBGF**, DSTF a, AS1F 3, TGIF 2 EM1 1 EM2 2 | `@r2` := 0 + #, to_DST 1 | not modelled (pu.py: DBGF set) |

- **The reading.** A register holds an unbound variable as {ref 6, its
  cell}, and the cell holds {gundf 4, itself}. INFERENCE: the words are
  read, not run, and a register that unify_variable_t loads from a
  cell's raw word is not covered.
- **How it is run.** GVART runs 0454 0455 on that word: A[y] := the same
  register word. 'x_reg' presents a model variable this way: MDR1 :=
  {REGVAR_TAG, its cell}, with no dereference. The harness reads the
  word back as the same variable.
- **A raw gundf word in a register** takes 0456; GVARP's 0452 is also a
  DBGF word. DBGF is set in 86 of 32,768 syspsi words: 0000, 0002, 0452,
  0456, 6ac6-6ade, 7fd0-7ff5 and a few more. These look like trap or
  debug vectors, so a gundf word in a register is likely an exceptional
  path (INFERENCE, not decided).
- **A vector or an instance** is Proj's opaque word. At 0454 a test
  against a variable tag (4-7) is false whatever the term's KL0 tag,
  since a bound structure is none of gundf, lundf, ref or hook
  (INFERENCE, word-scoped: `NONVAR_TEST_WORDS` = {0454}).

**DFF is not a dereference flag.** This corrects "Fourth milestone".
Over the 471 decode entries (MEASURED: 173 / 21 / 264 / 13 entries; the
reading is INFERENCE):
- DFF 2 is every entry that writes one A register: GVART, UVART, PVARP,
  PVALT, PUVAL, PATOM, PINT and the one-output built-ins, ADD and NtoSFL
  among them.
- DFF 3 is the entries that write two: PVART, the *ext built-ins and
  DIVwREM.
- DFF 0 is the entries that write none: get_*, unify_*_p and the calls.
- DFF 1 is ALLOC / CALL / DEALOC and kin.

Which forms dereference is therefore OURS (`kl0_pu.sderef`), not read
from DFF.

### get_list in write mode (pmi 2a, `x_tag0`)

- **The form.** The nano-code is ODPF 0 with tag immediate EMO2 2 and
  TDPF 1, as get_nil's, so get_nil's form is used (KL1's ODPF 0 rule,
  INFERENCE), and tag 2 is the list tag (INFERENCE). 0028, the entry for
  a list, makes SR := {6, MDR1}.
- **Where the nano-codes differ.** GLIST's nano-code differs from
  GNIL's in OS1F 2, ODSF 1 and EMO1 2 (GNIL 0, 0, 0). No KL1 entry is its
  twin: the closest, display_console, halt and put_console, differ in
  three fields. Whether those fields make the S stage load MDR2 is open.
  For example, R(EMO1) = R02 could be loaded by ODSF, as KL1's ODPF 1 rule
  loads R(10 | EMO1).
- **The unbound entry.** All 1,835 census samples are unbound and take
  entry | 4 = 002c, which does four things:
  - MDR2 := {2, R02} (TGIF 1 EM1 2; rassy names SC1F 2 `gr`);
  - YR := R13 (`cfpp`);
  - COND := carry(MAR1 - MDR2);
  - a case_branch on 0030 | TDAR, which lands on get_list's own rows:

| Row | Words | Reading | Arms |
|---|---|---|---|
| gundf | 0034, 002a, 002b | 0034: COND := carry(MAR1 - YR), goto 002a (CND1_WORDS, as 0012); 002a: unify_write [MAR1] := MDR2, MAR1 := R1f, end if COND (UNIFY_WRITE_WORDS, as 0012 / 002d); 002b pushes MDR1 at R1f (as 002e) | 4/above **equal** (bind), 4/below **equal** (bind + trail), 40 each |
| lundf | 0032 (0033) | unify_write [MAR1] := MDR2, then end if COND, where COND is 002c's carry(MAR1 - old MDR2) | 5/above, 5/below **STOP** at 0032: under get_nil's form the S stage does not set MDR2 (KL1's ODPF 0 rule sets MDR1 and MAR1 only; GLIST's own OS1F / ODSF / EMO1 may), so the COND is not known |

- **What is expected.** The model's binding, a new list cell, is
  expected as {2, HEAP_TOP} at the variable's cell. R02 is read as the
  heap top where the list cell is built; the name and the value
  (50000000) are OURS.
- **Why all 40 STOP.** A sample is equal only if all four arms are, so
  all 40 are STOP. `GLIST_ARMS_PINNED` pins the arms one at a time.
- **The open question.** Does 002c's ALU see the MDR2 its own word loads
  (then the lundf arm compares the cell with the heap top), or the old
  one? ref/pu's rule is the old one.

get_short_constant (pmi 29, 44 samples) is not started.
- Every sample binds an unbound variable to a pool string (42) or a list
  (2).
- The words read the pool cell (0168 / 0169 `read mar2 mdr2`, `++ sr`)
  and case_branch on its tag (016a).
- That needs a KL0 form for a pool string and the code area in memory.
  Neither is modelled.

### Injections (`--injections`, OBSERVED 2026-12-10)

65 injections, 61 caught. Four are not caught:
- `no_scope_guard` and `ntos_cnd1_borrow`, as before;
- `opaque_guard_off`: no sample reaches the opaque guard now (it moved
  GVART before);
- `regvar_lundf`: 0454 copies a lundf register word as it copies a ref,
  so GVART does not tell 6 from 5.

Every set was re-observed.
- The new pin keys `glist arms` and `unbound` join the sets of the
  injections that move get_list's gundf arms (uw_*, gint_bind_off,
  mul_cnd1_off, tgt_*, sderef_off) and the unbound-operand cells
  (c8_in_mdr1*, sderef_off).
- `seq` joins the sets of tgt_none, seed_stale_off, sderef_off,
  gint_bind_off, gnil_row_entry and undf_as_ref, since the lockstep now
  runs get_list's set-up at @59.
- `undf_as_ref` now also moves SUB, SUBcnst and DIVcnst. Only their path
  strings change, and they stay equal: tag 6 takes the same not-integer
  arm.

New:

| Injection | What it plants | Moves (observed) | Outcome |
|---|---|---|---|
| `model_trap_off` | the harness does not ask the model | SUB, SUBcnst, DIVcnst, unbound | DIFFER: held exception, the model not asked |
| `model_refuses_unbound` | kl0.py's `_num` back to `_int` | the same | FINDING |
| `illegal_input_code_6` | rival: code 6 | the same | DIFFER: held W16 2 |
| `regvar_gundf` | rival: the register holds the cell's own word {4, cell} | GVART | STOP at 0456 (DBGF) for the 24 variables |
| `regvar_lundf` | rival: {5, cell} | (none) | not discriminated |
| `nonvar_test_off` | the 0454 reading removed | GVART | the 18 STOP again |
| `nonvar_as_gundf` | rival: an opaque term's tag is 4 | GVART | STOP at 0456 |
| `gvart_form_x` | GVART back to 'x' | GVART | the 24 STOP |
| `glist_form_off` | no get_list form | GLIST, seq, total, glist arms | |
| `glist_uw_off` | 002a / 0032 not written | glist arms | gundf STOP |
| `glist_cnd1_off` | 0034's carry not carried | glist arms | gundf STOP |
| `glist_cnd1_borrow` | rival: borrow at 0034 | glist arms | DIFFER: the trail on the other arm |
| `glist_list_tag_atom` | the expected bind tagged 1 | glist arms | DIFFER: the held words stamp 2 |

## Sixth milestone (2026-12-10)

### Census before / after (`--suite`, pinned)

| | fifth milestone | sixth milestone |
|---|---|---|
| samples run | 590 | **736** |
| equal | 550 | **736** |
| differ | 0 | 0 |
| FINDING | 0 | 0 |
| STOP | 40 | **0** |
| kinds with a form | 12 | 13 (+ get_variable_p) |
| executed with a form | 3,398 | 5,687 |

Row by row:
- GLIST goes from 0 to 40 equal of 40, in all four arms.
- GVARP is new: 146 run of 2,289 executed, all equal.
- Every other row is unchanged.
- The lockstep `draw_box/7` goes from 32 to 33 matched of 33, and now
  stops at @5a, pmi 41 unify_variable_t, which has no form.
- SYNTHETIC 712/712, NtoSFL 22/22 and the 12 unbound-operand cells are
  unchanged.

### get_list's lundf COND (owner decision 2026-12-10, the recommended option)

The open question was this: 002c loads MDR2 := {2, R02} on the S1 bus
(SD1F 5) and forms COND := carry(MAR1 - MDR2) in the same word. Which
MDR2 does the ALU read? The owner asked for an image-2 twin, and for
"the ALU sees the heap top" not to be adopted without evidence. Two
readings decide it.

**(1) The ALU reads MDR2 as it stood before the word.** MEASURED on image 2
(`alu_old.py`, ref/pu patched in memory only):
- Of the 1,269 image-2 words where a bus load and the ALU meet on one
  register, 61 SD1F words are executed by ref/pu's pinned runs.
- One word at a time, the rival "the ALU sees the S1 load" was run on
  check_pu, u2_append, u3_goals and u3e_ipl, each with `--check`. Those
  runs compare against pimm.py.
- It moves a pinned run on 40 of the 61 words.
- Pinned: the six that load MDR2 and read it in the ALU. They are 1da1
  (`MDR2 := R07; MDR2 and YR, cond zero`, 002c's shape), 1da2, 334e and
  3390 (u3_goals, u3e_ipl), and 3322 and 3324 (check_pu). Three such
  words move nothing: 3333, 3339 and 3a41.
- PRINTED support: the thesis p.126 (`docs/psi_microword.md` 3b) says
  the E stage's phase 1 (register file -> MAR / MDR) and phase 2 (the
  operations on MAR / MDR) run concurrently.
- A KL0-side check: ACUT 0848 (`MDR2 := R01; MDR2 - MDR1`) and ACUTF 0858
  (`MDR2 - MDR1`, no load) begin the same cut. Under the old-value rule
  they compute the same thing.
- Carried to syspsi 002c: INFERENCE (the same PU).

So "the ALU sees the heap top" is out: the injection `glist_alu_new` DIFFERs.

**(2) What the S stage leaves in MDR2: R(10 | EMO1) = R12.** INFERENCE.
- GLIST's nano-code differs from get_nil's in OS1F 2, ODSF 1 and EMO1 2.
- The one KL1 entry with OS1F 2 and ODSF 1 is enqueue_goal_external
  (ODPF 0, EMO1 5). Its form, `setup.LABEL_ODSF_MDR2_EMO1`, loads
  R(10 | EMO1) into MDR2. It is a partial twin: it differs in ACF, DFF,
  TDPF and EMO1's value, and KL1's own MDR2 value was never
  discriminated. This corrects the fifth milestone's "no KL1 entry is
  its twin": none is a twin in every field, one is in these two.
- Nano-scoped as `kl0_pu.GLIST_MDR2`.
- Support from the words: 0012, get_integer's lundf row, compares the
  cell with R12. 002c loads only R13 (into YR, for 0034's gundf compare),
  so nothing else in get_list supplies the lundf boundary.
- Held-out, read: the other KL0 entries with OS1F 2 and ODSF 1 read MDR2
  before loading it.
  - get_var_varp_list (EMO1 3, R13): 007c `MAR2 - MDR2`, an address
    against the gundf boundary.
  - The four cuts ACUT, RCUT, ACUTF and RCUTF (EMO1 4, R14): 0848, 0850,
    0858 and 0860 `MDR2 - MDR1`.

Then 002c's carry joins `CND1_WORDS` (carry, as 0012 and 0034). The lundf
arms end at 0032 above the boundary and push the trail at 0033 below it.

**The harness.**
- R12 and R13 were equal until now, so a rival "MDR2 := R13" could not be
  told apart. `kl0_check.ARM_BOUNDARY` now puts the arm's own register
  (lundf R12, gundf R13) on the arm's side of the cell and the other one
  on the other side. GINT, GNIL and GLIST stay equal under it.
  `glist_mdr2_r13` is caught only with the split (checked: without it,
  40/40 equal).
- The lockstep seeds the arm registers once (`SEQ_ARM`: lundf, above).

### get_variable_p (pmi 20, `x_env`)

- **The words.** 0450 tests MDR1's tag for 4 (CNDF 9 EM1 4, as 0454).
  0451 writes [MAR1] := MDR1 (CCF 10) and ends unless COND. 0452 and
  0453 are the gundf arm (DBGF).
- **The form.** MDR1 := A[x] as get_variable_t's `x_reg`: the register
  word, no dereference, a variable as {ref 6, its cell}. A bound variable
  is presented the same way (`REGVAR_BOUND`, the fifth milestone's
  reading carried). MAR1 := R10 + y.
- **Y traced.** The workload records each instruction's environment
  (`Sample.env`: Y before and after, and whether it is one frame). The
  harness checks two things: the model's Y after the instruction is A's
  term, and the held words write A's register word at Y's cell and
  nothing else.
- **The address is not discriminated.**
  - R10 is named from allocate's 0461 (`XR, R10 := {ref, R1d + YR}`;
    0465 `R1d := {ref, XR}`): INFERENCE.
  - The offset 0 and R10's value (`ENV_BASE`) are OURS.
  - kl0.py has no addresses, and a write-then-read pair on one Y uses ACF
    4 both ways. Only a run of allocate itself (pmi 5f) would put the
    header cells and R10 side by side.
  - A scratch run of allocate stops at 0460 (MDR1 from the S stage, DFF
    1, not decided).
- 0450 joins `NONVAR_TEST_WORDS`.

### What DBGF does (0452, 0456)

- **PRINTED.** The PSI-III's DBGF (Fig. 3-25, p.143) is "as PSI-II":
  "breakpoint or GEVC increment, chosen by a control flag" (p.113, and
  PSI-I p.74). So DBGF names no data-path operation.
- **MEASURED** (`kl0_pu.py --counts`). DBGF is set in 86 syspsi words,
  82 of them with no data-path field set. The other four are 03fc, 0452,
  0456 and 1586. Image 2's 57 DBGF words have no data-path field set.
- **The reading (INFERENCE, word-scoped `DBGF_RUN_WORDS`).** With
  breakpoints off the word's other fields run, and a GEVC count is not
  modelled.
  - 0452 and 0456 are the arms a register holding a raw gundf word takes.
    put_variable's words never make one, so this is a breakpoint on an
    arm that should not be reached, an assertion.
  - 0456 makes A[y] := {1, 2} (AS1F 3, the constant EM2).
- **Discrimination.** No held sample reaches either word, so `dbgf_raise`
  is not caught. The rivals `regvar_gundf` and `nonvar_as_gundf` now run
  0456 to its end and DIFFER (24 and 18) instead of STOP.

### get_short_constant (pmi 29): read, not run

- **What a scratch run on the held words shows.**
  - 0165 compares, then case_branches to 0200 | TDAR. lundf takes 0202,
    gundf 0204. Each sets MAR2 := MDR2, then `case_tag_setup mdr2 1`.
  - 0203 / 0205 carry against the boundary, then case_branch to 0240 /
    0250 | TDAR.
  - 0242 / 0254 test the sign of MDR1 - MDR2: the variable's cell against
    the constant's address, so which is older.
  - Then 0315 / 031d, 0316 / 031e stamp {10, MDR2}, and 0317 / 031f
    `unify_write mar1 mdr1` (CCF 18) at R1f.
- **What it needs, open.**
  - The S stage's MDR2 for ODSF 2: the pool cell's address (as KL1
    execute's label) or its word. Both take the same path as far as 0317.
  - The code area's address against the heap and the stack. It decides
    0242's sign arm, so it is not a free OURS value.
  - CCF 18's reading.

### Injections (`--injections`, OBSERVED 2026-12-10)

77 injections, 72 caught. Not caught:
- `no_scope_guard`, `ntos_cnd1_borrow`, `opaque_guard_off` and
  `regvar_lundf`, as before;
- `dbgf_raise`: no sample reaches 0452 / 0456.

23 sets re-observed. Every injection that moves get_list's arms now also
moves the GLIST row; kl1_store, blt_class0, regvar_gundf, nonvar_test_off
and nonvar_as_gundf also move GVARP (0450 is get_variable_t's 0454 test). `seq` changes: it moves for `uw_off`,
`glist_uw_off` and `mul_cnd1_off` (get_list @59 no longer ends), and no
longer for `seed_stale_off` and `gnil_row_entry` (the lockstep seeds).

New:

| Injection | What it plants | Moves (observed) |
|---|---|---|
| `glist_mdr2_stale` | no S-stage MDR2 (the fifth milestone) | GLIST, glist arms: lundf STOP |
| `glist_mdr2_r02` | rival R(EMO1) = R02, the heap top | GLIST, glist arms: 5/above DIFFER (trail) |
| `glist_mdr2_r13` | rival R13 | GLIST, glist arms: both lundf arms DIFFER |
| `glist_alu_new` | rival: 002c's ALU sees its own S1 load | GLIST, glist arms: 5/above DIFFER |
| `glist_002c_cnd1_off` | 002c's carry not carried | GLIST, seq, glist arms: STOP at 002c |
| `glist_002c_borrow` | rival borrow at 002c | GLIST, glist arms: lundf DIFFER |
| `seq_seed_off` | no lockstep seeds | seq (STOP @59 at 0032, R02 STALE) |
| `gvarp_form_off` | no get_variable_p form | GVARP, total |
| `gvarp_deref` | rival: the S stage dereferences A | GVARP: 44 DIFFER (the variables) |
| `gvarp_nonvar_off` | 0450 not in NONVAR_TEST_WORDS | GVARP: 84 STOP |
| `regvar_bound_off` | a bound variable's register word refused | GVARP: 4 STOP |
| `dbgf_raise` | DBGF words raise again | (none) |

`alu_old.py --check` (not in run_tests.sh): PASS, 9 words, 6 discriminating.

## Seventh milestone (2026-12-11)

### Census before / after (`--suite`, pinned)

| | sixth milestone | seventh milestone |
|---|---|---|
| samples run | 736 | **955** |
| equal | 736 | **955** |
| differ / FINDING / STOP | 0 / 0 / 0 | 0 / 0 / 0 |
| kinds with a form | 13 | 16 (+ ALLOC, jmpULET, jmpILET) |
| executed with a form | 5,687 | 7,791 |
| executed (all) | 24,883 | 24,884 |
| SYNTHETIC cases | 712 | 1,112 |

Row by row:
- ALLOC is new: 215 run of 2,095 executed (n = 1 to 11 and more), all
  equal.
- jmpULET is new: its 4 samples on two integers go on, equal. Its 4
  samples on two unbound variables are not run (kl0.py refuses them; the
  non-integer arm is read only).
- jmpILET is new: its one sample (integer, unbound) is not run.
- SYNTHETIC: four new cells, f4010000 and f5000101 (held) and f4000205 /
  f5000209 (an else byte and a middle byte not zero), 100 pairs each, all
  equal. Both outcomes are taken, and the pairs 0x7fffffff / -0x80000000
  tell a signed lt from an unsigned one.
- GVARP stays 146/146, but Y's cell now comes from the held allocate.
- Executed + 1: kl0.py's f5 lets the census row
  paragraph##scroll_bar_icon code/4 run past @27e (refused -> success).
- Every other row, the lockstep (33/33), NtoSFL 22/22 and the 12
  unbound-operand cells are unchanged.

### allocate (pmi 5f, `alloc`), run

ALLOC's nano-code is ACF 0, DFF 1, ODPF 1, OS1F 4, ODSF 0, EMO1 0. The S
stage is OURS, with support: MAR2 := R10 (KL1's ODPF 1 pop rule; nothing
on the path reads MAR2), and MDR1 := `ALLOC_MDR1`. The held words then
run on ref/pu's generic decode, with no word-scoped rule:

- 0460: MAR1 := {VECT2o, R1d}, YR := 4 (EM3), MDR1 := {VECT2o, MDR1}.
  COND := CNDF 7 EM1 14, the flag ref/pu names SUSPF (rassy position 20).
- 0461: XR, R10 := {REFo, R1d + 4}; R03 := n (SC2F 1, the IR byte);
  [R1d] := {VECT2o, MDR1}.
- 0462-0465: three more header cells, R11, {UNDF 8 or REFo by the flag,
  R12} and R14.
- n = 0: 0465 R1d := R10.
- n > 0: 0466-0468 write n cells {5, the cell's own address}, with 0467
  looping on R03. Then R1d := R10 + n.

So the frame is a 4-cell header, then n fresh local unbound variables
(the fourth milestone's lundf tag 5), and R10 points at Y0. Readings:
- MEASURED (held words run): R10 is the environment register, and Y's
  cell is R10 + y. kl0_check now lays the frame by running allocate
  (`alloc_frame`), and GVARP's write must land in the cell the loop laid
  for y. The rivals `gvarp_env_r1d` (R1d) and `gvarp_y_offset` (+1)
  DIFFER. At the sixth milestone neither was discriminated.
- MEASURED: kl0.py's Frame(n) (n fresh unbound Y variables) is what the
  held words make; `run_alloc` checks it per sample, with the flag either
  way.
- Not compared (OURS seeds): the header's contents (MDR1, R11, R12, R14),
  and the flag's KL0 meaning. The S stage's MDR1 is not decided: DFF 1 /
  OS1F 4. The tsv row's "keeps the continuation" suggests the
  continuation (INFERENCE).
- n arrives through the IR field (SC2F 1), the same rule that gives f4
  its else byte.

### blt f4 / f5 (`xy_br`), and kl0.py's f4 / f5 on floats

- **Nano-code**: f4 (jmpULET, 1830) and f5 (jmpILET, 1840) are LESST /
  noLESST (blt 66 / 67) in every field but MAF (sysidat --row).
- **The arms against LESST's** (`--cmp`, MEASURED, pinned `CMP_PINNED`):
  - jmpULET's non-integer arm 1834-1839 against LESST's 102c-1031: 1
    equal, 4 differ in EM only (branch targets), 1 other. The other is
    1838 against 1030: the XR := R04 load, the jump's set-up.
  - jmpILET's 1844-1849 against noLESST's 103c-1041: 2 equal, 3 targets,
    1 other (1848's XR := R04).
  - The subroutine 184a-1853 against 1046-104f: 7 equal, 3 targets.
  - The exits 1854 / 1856 stand where LESST's 1029 / 1039 stand.
  - So f4 / f5 do on a non-integer whatever blt 66 / 67 do.
- **kl0.py** (`Machine._lt_keys`, shared by 66, 67, f4, f5): an unbound
  operand is the less (TM-388, PRINTED), two floats compare by value,
  and an integer is below a float. Before, f4 / f5 took integers only.
  The float-by-value reading stays blt 66's INFERENCE.
- **The integer arm, run** (census and SYNTHETIC):
  - 1830 / 1840: MDR1 - MDR2, CNDF 7 EM1 0a (lt, signed: ref/pu's
    reading).
  - 1831 / 1841: XR := R04, MDR2 := the IR field (SC2F 1: ref/pu's
    `ext_ir` rule, rassy ext_ir/2, HELD-SOURCE; it gives c). f4 ends if
    lt, f5 ends unless lt.
  - 1832: R04 := XR + MDR2 + 1. 1833: end.
  - R04 = pc + 1 is an OURS seed (`BR_PC`; KL1's A stage). The jump lands
    at pc + 1 + c + 1, the tsv's `cell + 2 + u8`.
  - asm/mekbn's rtl prints SC2F 1 as 'R01'. ref/pu reads it as the IR,
    and the run agrees: `br_ir_c16` (the low 16 bits) DIFFERs.
- **The non-integer arm, run as far as it goes** (scratch, three more
  readings: CNDF 4 as rassy's `same_tag`, word-scoped tag_to_value at
  1850 / 1852, a TDAR from the S stage):
  - Two floats go 1834 -> 184e -> 1850 -> 1851 -> 1561. 1561 is the
    same-tag case_branch (JMPF 2); it reads [MAR2++] at the float's bits
    as an address, and MAR2 is STALE there. So the run did not converge:
    read, not run (`BR_INT_ONLY`).
  - Mixed types go 1852 -> 1853 (a tag_to_value compare) -> 1835, which
    tests rassy's `alf_carry` (CNDF 7 EM1 02), not modelled.
  - If tag_to_value is the raw tag, the held order would put integer 0
    before atom 1, against TM-388's atom < integer. That is not run, only
    a note for the owner.

### get_short_constant (pmi 29): run to 0317 / 031a, open

The census's 44 samples are all an unbound A (write mode). A scratch run
on the held words used these readings: the variable's cell in MAR1, {5,
cell} in MDR1, MDR2 := the pool cell's address, and 0203 / 0205's carry
as 0012's. It goes 0165 -> 0202 -> 0203 -> 0242 for lundf.

- 0202 is a JMPF 1 word, so under ref/pu's rule its CNDF 7 EM1 33 (case_tag_setup mdr2 1)
  does not form a TDAR (`cndf_free`). 0203's case_branch uses the S
  stage's TDAR (A's tag), so a lundf A always reaches the sign test.
- 0242 tests the sign of MDR1 - MDR2, the variable's cell against the
  pool address:
  - pool below the cell: 0316 MDR1 := {tag, pool}, then 0317 (CCF 18,
    unify_write mar1 mdr1) writes it into the variable's cell. That is a
    bind, as kl0.py does.
  - pool above the cell: 0319 MDR2 := {tag, cell}, then 031a (CCF 1b,
    unify_write mar2 mdr2) writes into the pool cell, which is code.
- So the held words bind the younger cell to the older. A pool constant
  can be bound correctly only if the code area lies below every variable
  cell (INFERENCE from function, not from a layout source).
- Not run further: CCF 18 / 1b are not modelled, and 0317 reads and
  writes [MAR1] in one word (with the trail push from R1f).
- If 0202's case_tag_setup does form a TDAR (a JMPF 1 exception, as
  `J1_CNDF_WORDS`), the pool word's tag picks another row (0248-024d,
  bind rows with no sign test). Then the S stage's MDR2 would be the
  word, not the address. ref/pu's rule says it does not.

### Injections (`--injections`, OBSERVED 2026-12-11)

86 injections, 81 caught. Not caught: `no_scope_guard`, `ntos_cnd1_borrow`,
`opaque_guard_off`, `regvar_lundf` and `dbgf_raise`, as before.

Five sets were re-observed. kl1_store, start_low15, int_tag1 and
s_cond_false now also move the f4 / f5 rows (kl1_store moves ALLOC too).
blt_class0 moves every kind and the SYNTHETIC cells; it no longer raises in
allocate's S stage, because a missing head register now STOPs.

New:

| Injection | What it plants | Moves (observed) |
|---|---|---|
| `alloc_form_off` | no allocate form | ALLOC, GVARP (no frame: STOP), total |
| `alloc_header_3` | a 3-cell header expected | ALLOC, GVARP |
| `gvarp_env_r1d` | rival ENV_REG R1d | GVARP: 146 DIFFER |
| `gvarp_y_offset` | rival Y_OFFSET 1 | GVARP: 146 DIFFER |
| `br_form_off` | no f4 / f5 form | f4, f5, total, the four SYNTHETIC cells |
| `br_pc_off` | R04 not seeded | f4, the four SYNTHETIC cells |
| `br_ir_c16` | the IR field read as 16 bits | f4000205, f5000101, f5000209, ALLOC and GVARP (n read wrong) |
| `br_lt_unsigned` | 1830 / 1840's lt read unsigned | the four SYNTHETIC cells (48 DIFFER each) |
| `br_all_shapes` | f4 / f5's non-integer shapes run | f4 (4 STOP), f5 (1 STOP) |

PSI side (`tools/injections/kl0_f4_floats.json`, `tools/inject_run.py`):
see the result in `psi/test_kl0.py` Step3mRows.

## Eighth milestone (2026-12-11)

### Census before / after (`--suite`, pinned)

| | seventh milestone | eighth milestone |
|---|---|---|
| samples run | 955 | **999** |
| equal | 955 | **999** |
| differ / FINDING / STOP | 0 / 0 / 0 | 0 / 0 / 0 |
| kinds with a form | 16 | 17 (+ GSCNST) |
| executed with a form | 7,791 | 7,835 |
| executed (all) | 24,884 | 24,884 |
| SYNTHETIC cases | 1,112 | 1,112 |

Row by row: GSCNST is new, 44 run of 44 executed (one shape, 'var':
42 strings and 2 lists from the pool), all equal. Every other row, the
lockstep (33/33), SYNTHETIC, NtoSFL and the unbound cells are unchanged.

### get_short_constant (pmi 29 GSCNST, `x_pool`), run

The S stage (OURS, with support): MAR1 := A's cell, MDR1 := {its unbound
tag, the cell} (get_integer's ODPF 4 rule), MDR2 := {ref 6, the pool
cell's address} (the tsv's `cell + s16`, the cell at the OURS
`CODE_PC`), TDAR from A's tag. The held words, run:

| arm | words | result |
|---|---|---|
| lundf, above | 0165 0202 0203 0242 0315 0316 0317 | bind |
| lundf, below | 0165 0202 0203 0242 0243 0315 0316 0317 0318 | bind + trail |
| gundf, above | 0165 0204 0205 0254 031d 031e 031f | bind |
| gundf, below | 0165 0204 0205 0254 0255 031d 031e 031f 0320 | bind + trail |

- 0203 / 0205 repeat 0012 / 0014's boundary compares field for field
  (AS1F 6 AS2F 1 / AS1F 3 AS2F 2, ALF 1, CNDF 1). They join CND1_WORDS
  (carry), and their MCF 03 resets sw00.
- 0242 / 0254: sign(cell - pool). With the pool below the cell (decision
  19) 0315 / 031d go to 0316 / 031e. Below the boundary, 0243 / 0255 set
  sw00 (MCF 0b).
- 0316 / 031e: MDR1 := {ref 6, MDR2} (a TGIF 3 stamp: EM2 6; EM1 10
  is the condition select), COND := sw00 (CNDF 7 EM1 10). They are JMPF 1 words, and ref/pu's rule
  (`cndf_free`) forms no COND there. They join J1_CNDF_WORDS
  (INFERENCE from function, as ref/pu's 1ef6 / 1ef8): without it sw00's
  reset and set are dead, and a cell below the boundary is never trailed,
  unlike get_integer's 002e.
- 0317 / 031f: CCF 18 'unify_write mar1 mdr1' writes MDR1 at the old
  MAR1. The same word loads MAR1 := R1f and MDR1 := {tag, the cell}, the
  trail word 0318 / 0320 push. Rassy's names give the registers
  (HELD-SOURCE), and the fourth milestone's CCF 1a reading gives the rest
  (INFERENCE). CCF 1b (031a, 'unify_write mar2 mdr2') is read the same
  way. It is reached only with the pool above the cell (the rival
  `gsc_code_above`), so it is read, not decided by a run.
- Compared: A's cell gets {ref, the pool address}; nothing else is
  written but the trail push; the model's binding is the constant kl0.py's
  own op_get_constant loads (Sample.pool, the repr taken when the
  instruction ran). By construction: the pool address is the S stage's
  seed, and no pool content is compared; MDR2 is seeded already tagged
  ref 6, so the pinned run does not test 0316's stamp (a scratch run
  with a tag-0 seed did: the word written is tagged 6).
- The census is not evidence for decision 19: the 44 samples are equal
  under the rival below too.

### Not decided: does 0202 / 0204 form a TDAR?

0202 / 0204 (MAR2 := MDR2, CNDF 7 EM1 33 'case_tag_setup mdr2') are JMPF
1 words too. If the exception that 0316 needs holds for them as well,
0203 / 0205's case_branch takes the constant's tag, not A's:

- {ref, pool} goes 0240 / 0250 (MDR2 := [MAR2]) -> 02e7-02e9, a
  dereference subroutine whose return 02e8 is again a JMPF 1
  case_tag_setup, -> 0241 / 0251 (CND1) -> the bind rows 0248-024d /
  0258-025d. These are CCF 1a words, get_integer's 0012 in form, one per
  tag (024a list, 024c strg).
- A is then bound to the pool word itself ({strg, ...} or {list, ...}),
  with the same trail rule and no sign test. 0242 is then the
  variable-to-variable arm, and decision 19 is not needed for a
  constant.
- Run as the injection `gsc_tdar_pool` (the pool word seeded at the pool
  address, OURS values): all 44 samples are equal; only the pinned path
  moves.
- Evidence for the rival: the rows 0240-024f are indexed by tag; 0165
  has already split on A's tag (to 0202 / 0204), so a second case on the
  same TDAR reaches one row per base; and 02e8's set-up is what 0241's
  case_branch needs. Against it: ref/pu's `cndf_free` rule (KL1, image
  2), which this milestone already breaks for 0316 / 031e.
- Bearing on kl0.py: both readings bind A to the one pool cell (a ref to
  it, or its word), not a fresh copy. That favours `POOL_STR_PER_CELL =
  True` (one string per pool cell). kl0.py is unchanged; note for the
  owner. The workload does mutate a loaded pool string
  (pimmcsp##state_pe @13c / @1a3: ' ' becomes '<0000>').

### blt 39 FRSTloc (owner decision 20)

- Witness (KNOWN-PLAINTEXT): utter source/QXT/lib.esp
  `new_obj_term_cell(Cell,Loc) :- new_heap_vector(Cell,1),
  first_location(Cell,Loc), new_heap_vector(Instance,6),
  set_location_element(Loc,Instance),!;` is qxt##lib @2d7-2df: `39 00
  00 00` and `2d 01 00 00`. Also new_var_cell @2ad / @2b2 and
  new_list_element @25f (`39 02 03 00`: V and ^L told apart).
- Name (HELD): syspsi's mnemonic table, entries 138 Velmloc, 139
  FRSTloc, 13a SCNDloc, 12d stLCelm, 125 LOCelm; cil
  src/cil_kl0.esp:128 / 238 wrap first_location/2 and
  set_location_element/2.
- The term (PRINTED): the debugger prints a location as `loc@1:25C066`,
  and location_element/2 reads the term it names (Giho 8609 p16,
  SCREENSHOT; docs/simpos/subsystems/shell.md). KL0 tag 11 is `loc` in
  kl0_tag's table (pairing INFERENCE).
- Meaning (INFERENCE from the names and the witness): first_location
  names element 0 of the vector; set_location_element writes there;
  blt 25 (LOCelm, kl0.py's class_object) reads it. `kl0.Loc` (OURS form).
- Rows: blt 39 first_location, blt 2d set_location_element; blt 25's
  location arm. psi/test_kl0.py test_location_rows; injections
  tools/injections/kl0_location.json (3, all caught).
- utter's repair route: past qxt (the turn's m_content / m_gen terms on
  standard output) to tour##sancho_driver show_surface/3, whose
  initialize creates font:kanji_28.font (s_drive.esp:27-28), held by no
  file. Not a KL0 question: psi/readme/utter.md.

### Injections (`--injections --check`, OBSERVED 2026-12-11)

94 injections, 89 caught (the five not caught are as before). Eleven
sets now also move GSCNST: kl1_store, blt_class0, tgt_52c0,
tgt_col_tdpf, tgt_none, cnd5_ne, mul_cnd1_off, sderef_off,
gint_bind_off, undf_as_ref, uw_off; div_j1_off too (it empties
J1_CNDF_WORDS). New:

| Injection | What it plants | Moves (observed) |
|---|---|---|
| `gsc_form_off` | no form | GSCNST, total |
| `gsc_code_above` | the pool above the cells | GSCNST: 44 DIFFER (0319 / 031a write the pool cell) |
| `gsc_cnd1_off` | 0203 / 0205 not carry | GSCNST: 44 STOP |
| `gsc_j1_off` | 0316 / 031e form no COND | GSCNST: 44 DIFFER (no trail below) |
| `gsc_uw_off` | CCF 18 / 1b not read | GSCNST: 44 STOP |
| `gsc_uw_new_mar1` | the write at the MAR1 0317 loads | GSCNST: 44 DIFFER |
| `gsc_uw_new_mdr1` | the write of the MDR1 0317 loads | GSCNST: 44 DIFFER |
| `gsc_tdar_pool` | the rival above | GSCNST's path only (44 equal) |

## Ninth milestone (2026-12-11)

### Census before / after (`--suite`, pinned)

999 run, 999 equal, before and after. Row by row: only GSCNST's pinned
path moved (44 equal either way); every other row, the lockstep (33/33),
SYNTHETIC (1,112), NtoSFL (22) and the unbound cells are unchanged.

### Decision F6-5: 0202 / 0204 form a TDAR (`kl0_pu.GSC_TDAR`)

The eighth milestone's rival is the rule. GSCNST's paths are now, per
base (lundf 5 / gundf 4) and pool word (list / string):

| arm | words | result |
|---|---|---|
| lundf, list, above | 0165 0202 0203 0240 02e7 02e8 0241 024a | bind |
| lundf, list, below | ... 0241 024a 024b | bind + trail |
| lundf, string | ... 0241 024c (024d below) | as above |
| gundf | 0165 0204 0205 0250 02e7 02e8 0251 025a / 025c (025b / 025d below) | as above |

A's cell gets the pool word itself (`GSC_POOL_WORD`, OURS values: the
census compares the word written, not the pool's content). The sign arm
0242 / 0254 -> 0315-0320 is not reached by a constant any more, so its
readings (decision F6-2's code area, 0316 / 031e's COND, CCF 18 / 1b) are
read, not run. INFERENCE as before; the census does not discriminate it.

### Decision F6-6: pmi c6 on an integer (psi/kl0.py), the witness search

Searched: syspsi's SWT microcode (sysidat entry 0c6 SWT, start 0ce7, TDPF
3), the held compiled packages (pimfep, pimscsi, pimmcsp, pimmutil,
mpsicspR, paragraph, kappa, fts, qxt, sancho2, tour, and PAPYRUS's ten
.pak files: 215 c6 sites), and the c6 row's own witnesses.

- **syspsi (HELD words, read, not run).** 0ce7 case-branches at base 0ce0
  on the S-stage TDAR, sysinit 5280 column 4 (7 - TDPF, the second
  milestone's rule). Column 4's bytes: int 06, atom 04, list 08, tag 3 and
  0a-0f 0c, gundf / lundf / hook 02, ref 00, 08-09 0e, 10-17 0a. Row 0ce4
  (atom) is `08400003e0000000` (CCF 2) then 0ce5 the end; row 0ce6 (int)
  is `08400003e0a80ce8`, the same word but its jump fields (JMPF 1, CNDF
  5), going to 0ce5. So an integer does the atom row's work and ends where
  it ends: the constant target.
- **The held compiler's layout (KNOWN-PLAINTEXT where source is held).** 4
  of the 215 c6 sites have integer keys at the constant target: papyrus
  nj_prover @879 (`cc 00 00 14` + integer 1 at @87c; nj.esp.1:170-177,
  `big(1,_):-!,fail;`), mu_prover @1011 (the same form), tree_editor @dd
  (a cd00 table with keys 1, 2, 3), pimscsi pseudo_scsi_handler @19a
  (keys 0, 1). The compiler expected an integer to reach that chain.
- **Row** (`psi/kl0_opcodes.tsv` pmi c6; `kl0.SWT_INT_AS_ATOM`): an integer
  goes to base, as an atom. Label: INFERENCE, carried by the
  KNOWN-PLAINTEXT layout above; the SWT words are support only (read, not
  run); also in pmi 6c's carried c6 dispatch. A string
  or an object still refuses. Test `test_kl0 F6NinthMilestone`, injection
  `swt_int_refuses` (`tools/injections/kl0_f6_ninth.json`).
- PAPYRUS's prover runs past big/2 to nj_prover @15c: pmi ce on a vector
  whose element 0 is a vector (`{=>,{a,1},{b,1}}`); kl0.py's ce row takes
  only an unbound or atom element 0 (the miss target hi16(W) unsettled).
  Next kl0.py question.

### Decisions F6-7..F6-9 (psi/kl0.py, psi/espc.py)

From CAL in ESP's three kl0.py questions (psi/readme/cal_esp.md):
F6-7 a send naming the class (`Class:m(Recv, ...)`: espc's selector cell
tagged 02 then the class's name cell, OURS encoding; kl0 runs that class's
combined method with Recv), F6-8 unify_value's write mode stores the
dereferenced value, F6-9 get_atom_token/3 the atom's interning number.
CAL's driver rewrite, its two session models and the as_superior copy are
removed; test_cal_esp passes unchanged.

### ATMIC? / STRCT? on a string (read for Utter, no row changed)

Utter's repair route (kanji_28 substituted, psi/readme/utter.md) now fails
where qxt's objterm create/4 meets a display string: its local functor/3
starts with blt 14 atomic/1. Read on syspsi (not run): ATMIC? (sysidat 114,
start 1085, TDPF 6) and STRCT? (115, start 1086) case-branch at 1050 / 1051
| sysinit 5280 column 1. Column 1's bytes: int / atom / float (0a) 04, list
0c, tag 3 08, gundf / lundf / hook 02, ref 00, 0b-0d 08, 0e-0f 04, 08-09
0e, 10-17 0c. The rows: 1054 (int, atom, float) ends (success), 1058 (tag
3) goes to the fail word 08c3, 105c (list, vectors) fails; for STRCT? the
odd rows: 1055 fails, 1059 (tag 3) and 105d (list, vectors) end. So under
the KL0.md pairing (tag 3 a string, INFERENCE) a string is not atomic (as
kl0.py's blt 14) and is a structure, where kl0.py's blt 15 takes only a
vector or a list cell: a kl0.py question for the owner (not changed here).

### Injections (`--injections --check`, OBSERVED 2026-12-12)

94 injections, 84 caught (PASS: each moved the pins observed; the five
below that move nothing now join the five not caught before). `gsc_tdar_pool` is replaced by `gsc_tdar_off` (the eighth
milestone's reading), which moves GSCNST's pinned path. `uw_mdr1`,
`uw_keep_tag` and `uw_new_mar1` now also move GSCNST (the bind rows are
CCF 1a). `gsc_code_above`, `gsc_j1_off`, `gsc_uw_off`, `gsc_uw_new_mar1`
and `gsc_uw_new_mdr1` move nothing now: their words are off the constant's
path.

## Tenth milestone (2026-12-12)

The brief's six kl0.py items, under "do recommended": the held syspsi
words are read first, and a reading is laid only where they or held code
witness it. Decisions F6-10..F6-12 (`docs/pu_fast_plan.md`). The census
runs none of these kinds: 999 run, 999 equal, before and after, every
row unchanged.

### Decision F6-10: pmi ce with a bound non-atom element 0 (PAPYRUS)

syspsi EVCT (sysidat 0ce, start 0ca1, TDPF 2; HELD words, read, not run).
0ca1 case-branches at 0ca0 on 5280 column 5, which steps over the vector
tags 11..16: the rows 0cae-0cb8 put the length in XR with SC1F 6 / 7,
rassy's EM2 / EM3 immediates (`pu.S1_IMM`): 1, 2 .. 6. A case_tag_setup
on element 0 (column 4, SWT's column) then branches at 0cc0 (0cc0-0cc1 /
0d2b-0d2c are the dereference loop). The rows: unbound 0cc2-0cc3 (R04 :=
base + lo16 W), atom 0cc4-0ccb (the Name/N key, tag atom), and int, list,
vector, string / float and tags 08-09 (0cc6, 0cc8, 0cca, 0ccc, 0cce) all
the one word `00a0000080820000`: opda := {int, XR}, end. So the key of a
bound non-atom element 0 is the integer N.

The held compiler agrees (KNOWN-PLAINTEXT): over the eleven held
packages, 10 `cc` keys after a `ce` are integers (729 are atoms). With
source: kappa get_min_max_rid_from_to_info/4 @6ad / @51e (PCPADDCOMP.ESP:
602 `({0,0},...)`, element 0 the integer 0) tests 2, and or_operation/11
@14b (PCPOROPE.ESP:107 `({0,_,_},...)`) tests 3: the length, not the
element. check_parameter_information/6 @102 (HLCANACOM.ESP:928
`({{@key,R},N},...)`) and papyrus nj_prover alpha_unify/3 @15e
(nj.esp.1:235-251, every clause `({Formula,N},...)`) test 2 with a vector
element 0.

Row: `kl0.SWV_N_KEY`. Integer and vector element 0 KNOWN-PLAINTEXT; list,
string and float INFERENCE from the row identity; an object or a Loc
still refuses. hi16(W) is still not taken by kl0: on the held words it is
reached from the tag-17 row (a vector longer than 6, 0cba-0d2a, after a
compare with 0x100), read only. PAPYRUS's prover runs to "Proving
success !!" (psi/readme/papyrus.md). Test `test_kl0 F6TenthMilestone`,
injection `swv_n_key_off`.

### Decision F6-11: blt 6a search_string_difference/3 (Utter)

syspsi schSTdf (sysidat 16a, start 10f0, ODPF 3; read, not run): the
string set-up 10f0-10f1 (as noEQSTR 10e8), the shared compare routine
from 271d; 10f2 / 10f3 the fail word 08c3; the result is written to opdb
(the third byte) as W13 or `0 sub_with_one W13` = ~W13 (10fd-1100 on CNDF
3, the sign; 26ef-26f2 on CNDF 7 EM1 02, the latched carry). Which
operand order gives which sign is set by those conditions, whose
operands were not run.

Held code: cil es_gin.esp:3849-3855 (`absolute_position(P,P):-P>=0,!;
absolute_position(P,Pos):-complement(P,Pos);` then `substring(R1,0,Pos,
Common)`: |P| is the first differing index, the common prefix's length);
quixote subDirs accepts `P=L ; complement(L,P)` for a path of length L
that is a prefix of the other; kappa comp_string / check_attr go on only
on success (equal strings fail). The sign (INFERENCE): kappa's quicksort
template puts Head into L1 when Head < Base in its numeric versions
(PCPNEST.ESP:713, PCPSETCCNV.ESP:1175, PCPUNNEST.ESP:384, REPDB.ESP:585)
and when Pos < 0 in its string versions (BCKCMN.ESP:834, PATCH.ESP:739),
so P < 0 when the first string orders first; sancho5.esp:217-219's `P>0`
for "Y is jgmor_subname of X" (mor_eng.esp:130) holds for a prefix Y only
so. The row's status is therefore INFERENCE (the INFERENCE list).
Rival: the opposite sign (BCKCMN.ESP:825's header names L1
Big_list); injection `ssd_sign_swapped`. On Utter's repair route the
rival turns the second generated sentence's あいています into あいている
although its m_gen asks mood 丁寧 (the adopted sign keeps all three
sentences polite).

### structure/1 on a string (blt 15; the brief's item, no decision number)

The ninth milestone's reading (STRCT? 1086, column 1: the tag-3 row 1059
ends, as the list / vector row 105d does) is laid: `kl0.STRCT_STRING`. No
app pin moved (see the commit); injection `strct_string_fails`.

### The pool word forms 8b00 9800, 8b00 5800, 8c00: not laid (recommendation)

A census of the first word `kl0.read_pool` reads as 'raw' in each class of
the eleven held packages (later 'raw's are misaligned reads past the pool
into predicate headers and code): `8b00 9800 nnnn` (pimmutil
as_graphics_menu cell 17, as_scrolling_window cell 24), `8b00 5800 0064
0320 ...` (pimscsi pseudo_scsi cell 13) and `8c00 0000 0008 0000` (tour
tt_belief_system cell 18). tt_belief_system was followed with its source
(utter source/Tour/tour_bel.esp):

- Its held references do not agree with kl0's numbering (cell = 13 +
  index) of the words after the 13 trailer terms: get_reason/2 @161 / @162
  (`29 00 fe af`, `29 01 fe af`: cells 12 / 13) must be
  neg(開いている(銀行)) and イースターの休日(今日) (tour_bel.esp:609), which
  are indexes 3 and 4 there (cell = 15 + index); assert_system_belief @62
  (cell f) is #tt_basic_predicate (:167), index 0.
- The cells 1d (get_current_goal_with_path's (nil,nil,nil), :253), 26 / 27
  (get_better_expression's neg(開いている(銀行)) and 休み(銀行), :610) and
  the 19 dynamic-predicate cells (pmi fd targets 14-1c, 1e-25, 28-29; the
  `:- dynamic` list :177-195) are found in that order at the END of the
  class record (words 5957-6046), each dynamic cell the four words `8c00
  0000 0008 0000`.

So 8c00 is a four-word cell (a dynamic predicate's table entry), and the
class's constants are not all where `read_pool` looks. Recommendation (its
own step): find the record's cell image (here its tail), check the rule on
sancho5 (the ninth milestone's witness), kappa and espc's comparison, then
decode 8b00 9800 / 5800 in it. Rival: keep reading the words after the
trailer (right for sancho5, wrong here). No route meets these cells now
(Utter's dynamic predicates use the OURS store; their table cell is not
read).

Addendum, F6 eleventh milestone (2026-12-12): the clause blocks that
PAPYRUS's records hold after their templates settle 8c00's two forms
(MEASURED on 309 blocks, 30 chains; kl0.py "The 8c00 word"). In a class
pool, `8c00 n` is followed in the record by the n clause code objects of
one dynamic predicate (a chain head); in a clause trailer, `8c00 off id`
names the clause before it (code object `id`, cell `off`, its `pmi c2`),
the first clause `8c00 0008 0000`, the last with a second pair, its own.
Every clause's `pmi fd` lands on its cell 4 (that link), every template
stub's on its pool's chain head. So tt_belief_system's `8c00 0000 0008
0000` is an empty chain (n = 0, then a first clause's link), which fits
the dynamic predicates that had no clause when the class was saved
(INFERENCE). The try order (the chain run from the record's last block
backwards: the source's) is INFERENCE, pinned on TYPE/nj.def and
MACRO/nj.mac. 8b00 9800 / 8b00 5800 do not occur in the clause blocks:
still not laid.

### Decision F6-12: blt 6c on a float (GOG), and F6-4

syspsi NtoSFL (start 1350): a non-integer starts at 1354 (start | 4, as
the xy forms; INFERENCE). Run from 1354 on the held words (scratch): an
atom or a string goes 1354 1355 1356 1358 1359 135a 1363 to the exception
entry 682c (MEASURED); tag 1a goes to 1d70; tag 0a (the float) to 1d63,
which saves MDR1 in W18 and calls the unpack routine 1da5 (not run: it
reads MAR1, which the stand-in S stage does not set). Read on, 1d64's arm
1d68 / 1d6f ends with opda := {0a, W18}, the operand. Held code: GOG
KYOUDO.ESP calls it (cgs##kyoudo_attribute @823) on 16.0 and computes
with the result as a float. Row: a float gives itself
(`kl0.NTOSFL_FLOAT_SELF`, INFERENCE); injection `ntosfl_float_refuses`.
An atom or string still refuses in kl0 (the held words trap; not met).

F6-4 (the f4 / f5 two-float arm) stays open: not examined this
milestone, so kl0.py keeps blt 66's floats-by-value INFERENCE.

### F6-8's gap: pmi 3b / 3c on a list made for an unbound A

`Machine._list_car_value`: the new list's car takes the dereferenced value,
no trailed binding, as unify_value's write mode (INFERENCE: the WAM's
get_list + unify_value, of which GLTRTL is the fused form; its words from
00e0 were listed, not decoded). `kl0.LIST_CAR_DEREF`; injection
`list_car_trailed`.

### KWIC's kl0 questions (decisions F6-13..F6-15)

KWIC in ESP (`psi/readme/kwic_esp.md`) merged with four questions for
kl0. Each is answered by held code first.

1. **`pkg##name` read as the term '##'(pkg, name)** (F6-13). HELD:
   kwic-esp dtCompiler.esp:100-104 takes `P ## C` apart from a read
   file; the held Librarian copy (ds_bep.esp:2732) builds '##'(P, N).
   `psi/esp_reader.py` QUALIFIED_TERM (INFERENCE that SIMPOS's reader
   did so). `psi/simpos_files.py` unparse writes the term back as
   `pkg##name` (`##` is a system operator, xfx 50; test_kl0
   test_unparse_qualified_term). Reach: the login file's menu items become terms. The
   coordinator stand-in's swept_first/1 takes the term (the PMACS sweep:
   test_tutorial's screens are unchanged). test_boot_route's reader pin
   and the debugger lookup, and test_espc test_step3l_b6_b8's item
   class, now compare by class name.
2. **check_info/3, get_class_object, get_class_id_in_package/6 accept
   the term** (F6-13): `kl0.class_atom_name` (CLASS_TERM_NAME) and
   `psi/librarian_simpos.py`. KWIC's driver loses its file-scoped
   conversion and its two wrappers. One OURS wrapper stays: a term naming
   a class that is not catalogued stops loudly
   (`library: class %s is not catalogued`).
3. **class_name/2 gives the bare name for every package** (F6-14,
   INFERENCE from KWIC windows.esp:369-372, dbFile.esp:158-161;
   CLASS_NAME_ANY_PACKAGE).
4. **value/2 and new_atom/1** (F6-15). value/2 is blt 12, VALUE? in the
   held mnemonic table. KNOWN-PLAINTEXT for the opcode and operands:
   kappa##term_code str8_to_str16/1 @108 `12 01 01 00` and @116
   `12 02 02 00` (TERMCODE.ESP:185 / :191 `value(String,ADR)`, each
   followed by word/3 / set_word/3 on ADR). The meaning is not laid. The
   held use gives a string's storage address (not modelled). KWIC's
   operand (dbDM.esp:575) is an element of a WORD record read from the
   .cil text (dbDM.esp:363-371), its type not determined. So `op_value` refuses every operand (recommendation: an
   owner decision, if KWIC's INSTALL (5) is wanted). That
   str8_to_str16/1 is still refused in espc check kappa2 (built-in
   inhibit_interrupt/0), so the held cells do not check espc's row.
   new_atom/1 is the existing blt 18 row (INFERENCE), now in espc's
   BUILTINS. With KWIC's OURS_BUILTINS off (its second round, merged
   after this was begun, rewrites the calls to OURS models when on),
   dbD_Maker compiles (refused 205 -> 160, test_builtins_off); CAL's
   2 refusals go (contrainte##graph make_database/1), and kappa2
   compares 3 more predicates (19,770 -> 19,773, exact unchanged).

### Injections (OBSERVED 2026-12-12)

`tools/injections/kl0_f6_tenth.json`: 12 injections, 12 caught, each the
set in `test_kl0 F6TenthMilestone`'s header (six of them run
psi/test_kwic_esp.py too). `kl0_check --injections --check` as at the
ninth milestone (no syspsi rule changed).

## Twelfth milestone (2026-12-19)

Whole methods, then **our recreated SIMPOS on the held PSI-III
microcode** (never ICOT's SIMPOS: its classes are `psi/standin/*.esp`,
compiled by `psi/espc.py`, both OURS). `kl0_count.py` keeps one PU from
instruction to instruction beside `psi/kl0.py` and compares, at each
boundary, the next address, the argument registers, the environment cells
written, the structure elements, the bindings made and undone, the strings
changed in place, R10 and R12. It stops loud with the class, the cell and
the micro-addresses. Its docstring lists what is compared and what is
stood in (OURS).

### What ran (MEASURED, `kl0_count.py --check`)

| Run | KL0 instructions | Held words | Result |
|---|---|---|---|
| `paragraph##predicate_bottom_icon` draw_box/7, call to return | 109, 13 kinds | 195 (28 distinct) | 0 differences |
| `paragraph##array_index_buffer` get_at/7, call to return: three shallow clauses, a failure that undoes a binding, a call, recursion | 154, 22 kinds | 660 (109 distinct) | 0 differences; the two rows asked for |
| freeze, melt and the refused stores, nine cases (the program OURS) | 321 | 4,459 (467 distinct) | 5 answers equal, 4 stores of a list refused on both sides |
| the held census, 530 methods of ICOT's compiled code, a fresh PU each | 28,504, 98 kinds | 196,250 (657 distinct) | **433 end as kl0.py ends with nothing stepped over**; 89 more end alike only because the model's store of an unbound variable stands for one the held words refuse (FINDING 1); 5 differ (FINDING 2); 3 stop |
| our recreated SIMPOS's boot, `boot_process` to the quiet moment after Login PIMOS | 66,429, 103 kinds | 310,147 (948 distinct) | every instruction is run and equal; **0 stores refused** (169 before F6-22) |

On kl0.py alone the boot needs 66,427 instructions to that moment (27,374
to the first quiet moment, the login window). The run takes 66,429, two
more by FINDING 3's longer chain, all on held words. Before F6-22 it was
64,845: the stand-ins now freeze and melt.
The stop is the model's own: every process waits, and PIMOS is not attached to this run.
The arguments of the two paragraph methods are OURS (predicate_top_icon's
draw_box/7 has the same cells as predicate_bottom_icon's, so it is not a
second method). Of the 522, 163 are "refused by kl0.py": the run is
compared up to the refusal, not the refused instruction. The census calls every method with
unbound arguments, so many of its methods end early.

1,665 sends of the boot were dispatched by the held words (CALMI 1,156,
EXEMI 246, EXEMID 263), on class tables of OURS. What is not microcode on
the boot, each counted: 737 calls act in Python
for both sides (630 `bitmap_display` drawing calls, 88 new objects,
7 `suspend/2`, 12 file, directory and library calls; the tally by name is
`Lock.models`), 1,276 steps of combined methods run held words on KL0 cells
of OURS (kl0.py's `Syn`), and process switches are the model's. The S stage
is a stand-in, as in `kl0_check.py`. So this is not evidence about the held
routines for process switching, interrupts or object creation.

Kinds with an S-stage form: the sample path (`kl0_check.py`) is unchanged;
(17 kinds); in the counted run all 98 census kinds run, and 21 more on the
boot, 119.

### FINDINGS

1. **Our stand-ins stored lists in slots: fixed (decision F6-22,
   2026-12-20).** `stSLOT`, `stVelm`, `stFRST` and `stSCND` go to the
   exception entry 682c with code 2 on a list (137f-138f; HELD words, run).
   TM-388 prints the same rule (PDF p110 and p138: "Use freeze/melt to
   store terms"). kl0.py now refuses it (`heap_value`, illegal_input) and
   the run checks that both sides do (`both_refuse`); the stand-in store is
   gone for lists, and the boot stores none (it was 169). **ICOT's form** is
   freeze before the store: kappa2 97 places, MENDELS and paragraph
   too; and a chain of heap vectors (paragraph's `list_index_buffer`). 53
   stand-ins freeze and melt; `post_queue` is the chain, so that adding
   stays one step. No held class and no program compiled from held source
   stores a list that is not frozen, on the boot or in any app or tutorial
   test (MEASURED: every refusal was logged). MENDELS freezes even its
   initial values (data_class.esp:495).
   An unbound variable or a stack vector is refused by the held words too:
   decided since (F6-47, "The stricter held words" below).
2. **An unbound variable against an integer.** On the held words `LESST`,
   `noLESST` and `jmpILET` order two different tags by tag number (104a-104f), so an
   unbound variable (tag 4 / 5) is the greater; TM-388 p.67-68 prints it the
   least, and kl0.py follows the manual. 5 census methods differ. This rests
   on rassy's `tag2v` read as the raw tag (INFERENCE;
   `rule:TAG_TO_VALUE_WORDS`), so it is not settled which is right. It adds
   a run to F6-4's reading (b).
3. **JNC, JNVCT, JNLST on a string, float, object or heap vector** go to the
   unbound argument's target, the chain over every clause (decode column 3,
   value 12; 0d1c, 0cdc, 0d0c). kl0.py goes to its `other` target.
   **Open, case by case; kl0.py is unchanged** (decision F6-24: follow the
   held words only where ICOT-compiled code confirms it). Every such switch
   of the held code was read (MEASURED, a static scan of the clauses only
   the full chain reaches, 2026-12-20):

   | Held code | JNC | JNVCT | JNLST |
   |---|---|---|---|
   | PIM packages and paragraph | 648 switches | 74 | 500 |
   | kappa2 | 1,017 | 223 | 1,456 |
   | utter | 86 | 31 | 216 |

   The first test of each of those clauses is an atom, an integer, [], a
   list, a vector, a constant that is a list or a stack vector (never a
   string, float or object), or `unbound?` (4 clauses). None can match a
   string, a float or an object, so both targets give the same answer and
   only the choice points differ: **nothing held decides, for any of the
   three instructions and those three types**. Once on the boot; the run
   follows the held words there.

   A **heap vector** also meets FINDING 8 at JNVCT.
4. **Four faults in `espc.py` (OURS), fixed**, each shown by the boot
   stopping and each checked against held compiled code first; kl0.py is
   indifferent to all four. (a) e4 chains where a clause allocates or calls
   before it cuts: e4 makes no choice point. (b) `dc` in a local, where no
   barrier was passed. (c) a class constant without LOCelm (held: 3,298 of
   3,300 have it). (d) GVCT with its size for vectors of 4-6 (held: GVCT
   only from 7 on, 204 of 204). Exact rows: paragraph 300 -> 336, kappa2
   2,022 -> 2,235, none lost.
5. **espc's a2 after a4: fixed (2026-12-20, `espc.UNSAFE_KEPT`).** A Y
   variable made by PVARP (a0) is loaded by a4 every time, until a 44 or a
   22 of it, then by a2; before a call that gives the environment back an
   argument is loaded by a5 and a send's receiver by a4. Held loads after an
   a0 (MEASURED): after a4 / a5 only, a4 2,794, a5 354, a2 3; after a 44 or
   22, a2 95 of 95; before 62 / 75, an argument a5 1,729 against a4 6, the
   receiver a4 324 of 324. Exact rows 347 -> 350 and 2,275 -> 2,284, none
   lost. The boot ends the same either way, so it does not decide this.
6. **value_to_tag** (ALF 2, EM2 10) puts the ALU input's value into the tag
   of the DESTINATION's old word (HELD: 18c3-18c4, 287c-287d, 29c8-29c9;
   run at 26a2). `ref/pu` keeps the input's own value, which F4 notes as not
   discriminated (147d / 147f). For F4 to look at; `ref/pu` is not changed.

7. **espc overwrote argument registers where the held compiler never does:
   fixed (2026-12-20, `espc.SHALLOW_ARGS`).** A shallow clause (e4 / e2)
   makes no frame. Of the held compiler's 6,656 such clauses none writes a
   register below the arity and can then fail before its cut (157 move a
   value into one, each with nothing after it that can fail); arithmetic on
   an argument goes straight to a register from the arity up (143 of 143).
   Of espc's 1,126, 146 broke this (MEASURED, a static scan), and kl0.py
   hides it: it gives the registers back. The held words show no give-back
   (0d41-0d44, 08c5-08cd). espc now writes no argument register before the
   cut, the boot needs none given back (it needed 192), and the stand-in
   that gave them back is gone: such a failure now stops the run. Exact
   rows 336 -> 347 and 2,235 -> 2,275, none lost, no row moved back.
8. **A heap vector against a vector pattern: new, open (owner question).**
   `GVCT2` on a heap vector fails on the held words (run on our cells,
   2026-12-20: the PU goes to the next clause); kl0.py's `get_struct` takes
   it apart. ICOT's classes read heap vectors with first / second /
   vector_element and melt a frozen one first, which agrees with the held
   words but does not prove it. kl0.py is unchanged.
9. **What freeze and melt share (HELD, run): kl0.py follows.** Frozen data
   is the word {1d, A}: A the number of variables, A + 1 the term, each
   variable {34, its number}. A heap vector or a frozen term inside is the
   same word afterwards, not a copy; kl0.py used to copy the vector and
   drop the inner mark. melt gives back an atom, number, string, object or
   heap vector itself. Still different: melt of a list or stack vector that
   is not frozen stops on the held words (682c, code 2), and since F6-45 on
   kl0.py;
   freeze of an atom, string or heap vector reaches 2008 / 201c, whose
   operand select is not decided, so the stand-ins never freeze [].
10. **stack_vector/2's size is an integer (a misreading of ours, fixed).**
   The TGIF stamp on a tag_to_value word (1075) was not applied, giving
   {10 + n, n}; 97 held places give that size to get_integer. `rule:ttv`.

### What PIM/m taught

| Reading (F4, `ref/pu`) | On a KL0 run |
|---|---|
| CCF 0f cancel keeps MAR2 and MDR2 | needed: without it a later word reads a register never loaded (48 census methods stop, the boot at instruction 5) |
| JMPF 8 `goto if c` whatever CNDF, ADF 3, the multiway on JR, shift_left, sub_with_one, alf overflow, prior, tag_to_value | needed: the word cannot run without the rule, and with it the results equal kl0.py's. That is agreement, not the refusal of a rival reading. goto JR: the same, on our espc cells only |
| an end drops pending micro returns | needed, on held code and the boot |
| value_to_tag keeps the input's value | generalised: the value is the DESTINATION's old word. F4's words 147d / 147f write the register they read, where the two readings are one |
| TDAR_HELD (a case set-up holds over a word) | needed since F6-22: the held FREEZE words 202f-2031 cannot run without it (the boot at instruction 74, on our espc cells) |
| CASE_OLD_TDAR, the shared ALU constants, JR + n, the DR words | carried, not discriminated (the last: no such word ran on the boot) |
| flag names SUSPF / PMPF / COL, the KL1 word lists | not carried: KL0 uses the flags for choice points, and the lists are widened for syspsi in `install_rules`. CNDF 5 is read as comparing the tag too (INFERENCE, not discriminated) |

### New readings

- HELD: MAR1 keeps the operand's tag (129a tests it for 18); stSTelm's
  MDR2 is the value, the index comes from A[y] (15cc); a shared substring is
  {0f, bit offset << 27 | type << 24 | length}, {06, data} (162a-164a); a
  shallow choice becomes a frame when the general unify starts (68f0-6907;
  47 times on the boot before F6-22).
- PLVAL has two rows (HELD: 0800 a reference to an unbound local cell, 0804
  a bound cell's word); that the nano tag 5 chooses is INFERENCE
  ('plval_one_row'), and only our espc cells show it. With
  only the first, this milestone first read "an operand register is written
  back dereferenced"; that reading is withdrawn, nothing needs it.
- INFERENCE: special register 1 is the mask of the argument registers in
  use ('amask_off', shown on our espc cells only); UTRVAR's MDR1 is R12 ('utrvar_off'); CNDF 4 is "same tag".
- OURS: addresses, the trail buffer's layout, trail words read as cleared,
  the interrupt words 1-1f and 30 zero.

### Injections, OBSERVED (`kl0_count.py --inject`, 2026-12-20)

55, 42 caught. Run on commit 32f23c0b; after the merge of master and the
three later stand-in fixes the plain run is the same, word for word
(`--check`), so the table was not repeated. In brackets: the boot's instruction count at its stop.

- **Caught on code ICOT's compiler made** (a paragraph method, the census,
  or a held class on the boot): trb_undo_off, trb_push_off, trb_reset_off,
  r04_plain, v2t_own_value (get_at/7 only), utrvar_off, mar_tag_off and
  jump1_4_off (census only), other_target (63,271, in a held pimfep class;
  one instruction), the seeds seed_areg, seed_frame, seed_ycell, and the
  rules ends, cancel2 (the boot at 5), jmpf8, shl, sub1,
  alf_ovf, ADF3, TAG_TO_VALUE, END_DROPS_MSTK, MULTIWAY_JR,
  SPECIAL_DST_WRBF, PRIOR, cancelm.
- **Caught only on cells our espc.py made**, so weaker evidence for the
  microcode reading: same_tag_off (36,031), amask_off (36,033),
  plval_one_row (1,371; the census only runs other words), commit_off
  (394), ststelm_index (537), rule:sr (318), rule:LOAD_JR (322), and
  two new since F6-22: rule:TDAR_HELD (74, in FREEZE) and rule:ttv
  (27,394). The compiler's own six: espc_class_loc (166), espc_try_f
  (277), espc_shallow (356), espc_local_dc (377), espc_gvct (28,497), and
  espc_unsafe, which moves only the word count.
- **kl0.py's old behaviour, caught by the freeze / melt line** (held words
  on our cells; the boot does not move): kl0_list_in_slot (cases 11-14: the
  held words refuse, kl0.py does not), kl0_freeze_copies_heap (case 3).
- **Not caught, the words run** (word counts of the boot before F6-22):
  eq_value_only, JR_PLUS_N (67), CASE_OLD_TDAR (43), SPECIAL_DST (7),
  ALU_CONST_EM2_SHARED (3).
- **Not caught, no word of the rule was seen to run on that boot**: carry,
  sra, alf_eq, alf_lz, ALU_CONST_EM1_SHARED, DR_WORDS, DR_SEL_WRBF; and
  VALUE_TO_TAG, which this run replaces by its own reading
  (v2t_own_value). These runs are no evidence for any of the 13.

The espc rules' unit tests (`psi/test_espc.py`), each flag off: TRY_KIND and
LOCAL_CUT fail TryKind.test_standins; VEC_SIZED fails
SmallVectorsAndClassConstants.test_ours; CLASS_LOC fails
test_class_constant_argument. SHALLOW_ARGS fails ShallowArguments'
test_standins and test_arithmetic, UNSAFE_KEPT UnsafeLoads' test_standins
and test_receiver (TRY_KIND and LOCAL_CUT fail ShallowArguments'
test_standins too). Pins moved, offsets and step counts only, the
instructions there the same and the old pins holding with the flag off: by
CLASS_LOC in test_disc, test_icotext, test_gog_esp, test_sum (offsets),
test_csp_pmp (+6 steps) and test_csp_impl (+1); by SHALLOW_ARGS in
test_papyrus (an offset), test_csp_impl (+2, +4) and test_csp_ipl (+2); by
UNSAFE_KEPT none.

### Next (twelfth milestone)

- Attach PIMOS (or the recorded exchanges) so the boot goes past its login.
- nwHVCT's overflow arm (72e1; 3 census methods).
- The held routines for new objects, process switches and interrupts in
  place of the Python models.

## Thirteenth milestone (2026-12-22)

The brief's items, in its order. Every reading below runs held words; the
S-stage loads stay the stand-in's (OURS).

### unify_variable_t (pmi 41, `kl0_pu` 'uvar'): the lockstep's stop, passed

MEASURED on the counted census (`kl0_count`, 2026-12-22): all 1,911
executions of UVART are in write mode, every one the single held word
0144: `[MAR1] := MDR1` (the new cell {gundf 4, R02}), A[x] := {ref 6, the
cell}, R02 := R02 + 1. kl0_count's S-stage rule (MAR1 := R02, MDR1 :=
{gundf, R02}, entry | 4 in write mode) is now the sample path's form too,
with the S stage's COND (0144 ends on it). Read mode (entry 0140) is read,
not run: nothing in the census or the boot reaches it with a structure to
read, since every census method is called with unbound arguments.

- Census: 1,911 of 1,911 UVART samples run, all equal (`SHAPE_CAP`); the
  sample records the model's unify mode (`Sample.smode`) and which
  registers hold an unbound variable after it (`Sample.post_vars`).
- Lockstep `draw_box/7` 33/33 -> 35/35; **the new stop is @5c pmi 32
  get_vector_2 (GVCT2), no set-up form**.
- INFERENCE: the S-stage loads. The new cell's tag (gundf) is the S
  stage's, so `uvar_lundf` below moves only the harness's own expectation:
  the held word copies MDR1 and does not decide the tag.

### put_value_p (pmi a2, `kl0_pu` 'y_env')

MEASURED on the counted census: 552 of 552 executions are the single
word 0c01, A[x] := MDR1. Its S stage (kl0_count's, carried) is MDR1 :=
Y's cell word at R10 + y, with no dereference. The cell is the held
allocate's (`alloc_frame`). All 403 census samples are run, and all are
equal. On the counted run the rival reading (`pvalp_deref`: the S stage
dereferences Y) breaks the held census, Diff 5 -> 97. That is weaker
evidence than it looks: the run compares register words strictly, so a
dereferenced word differs even where it means the same term.

What a Y made by put_variable_p holds (MEASURED, the counted census):
all 279 executions of pmi a0 are the single word 0c00. It writes no
memory and sets A := {ref 6, the Y cell}. The cell keeps the word that
allocate laid there, {lundf 5, itself}. Each of put_value_p's 552
executions gives A the cell's word exactly as it stands. In none of the
552 did a2 read the word that a0's time had left at that address. This
was measured only coarsely, keyed by address across methods and not per
frame. It agrees with FINDING 5: a2 reads such a Y only after a 44 or a 22
of it, and those rewrite the cell. So the pair "the Y cell made by
put_variable_p, read back" is answered for the cell's word. No run
reads back an unbound one, and the per-frame trace (a0, a4, a5, 22, 44,
a2) is open.

get_value_p (pmi 22, 5 executions on the counted census, the general
unify 0163-0313) gets no sample form. It runs on the counted run only.

### allocate's S-stage MDR1: settled (R10)

The header's first cell is {VECT2o, MDR1} (0460 / 0461), and the return
reads it back as R10. kl0_count's MDR1 := R10 (the caller's environment)
is decided on held code. The rivals `alloc_mdr1_r1d` and
`alloc_mdr1_r11` (MDR1 := R1d / R11) take the held census from 5 Diff
methods to 83 / 125, each a return whose R10 is not the model's frame,
and the boot stops at its first `new/2`. The sample path now uses R10
too (`ALLOC_MDR1 None`; the seventh milestone's OURS value is the
injection `alloc_mdr1_ours`, which moves nothing because the sample path
does not compare the header).

### F6-11's sign, on the held words (`kl0_count` 'search_string_difference')

The counted run now calls search_string_difference/3 on nine pairs of
strings. The program is OURS; the words are held. schSTdf's nano-code is
EQSTR's except for DFF, so its S stage is EQSTR's (`_eqstr`, INFERENCE).
The held words give:

| S, T | held value | kl0.py |
|---|---|---|
| "abc", "abd" | -3 (~2), at 26ef-26f1 | -3 |
| "abd", "abc" | 2, at 26f2 | 2 |
| "ab", "abc" (prefix) | -3, at 10fd-10ff | -3 |
| "abc", "ab" | 2, at 1100 | 2 |
| "abc", "abc" | fails | fails |
| "xbc", "abc" | 0 | 0 |
| "abc", "xbc" | -1 | -1 |
| "abcdefgh", "abcdefgx" | -8 | -8 |
| "abcdefgx", "abcdefgh" | 7 | 7 |

So **decision F6-11's sign agrees with the held words: P < 0 when S
orders first.** This is agreement, not settlement. The tsv row keeps its
INFERENCE status, because the sign rests on three readings:

- The first-difference arm is 26ef's CNDF 7 EM1 02, alf_carry read as the
  carry (`kl0_count` alf_cond). Its rival `alf_borrow` turns case 1 to +2
  and also breaks the held census (Gap 3 -> 18, 28,504 -> 8,483
  instructions) and the boot (17 instructions). So held code needs the
  carry reading.
- The prefix arm is 10fd's CNDF 3, the sign. Flipping it (scratch only)
  sends cases 3 and 4 down other words, so it is decisive but has no
  clean rival.
- The S stage's operand order: A[S] goes to MDR1 / MAR1 and A[T] to MAR2.
  The rival `ssd_operands_swapped` turns all eight signs and breaks
  nothing else. EQSTR is symmetric, so it never tested the order.
  schSTdf's nano word is SUB's in every routing field (ACF 5, DFF 2,
  ODPF 3, OS1F 0, OS2F 0, ODSF 2, TDPF 0, EMO1 0; `sysidat.py --row 141`
  against `--row 16a`). Only EMO2 (3 against 0) and the start differ, and
  the census decides SUB's order by its values. That supports the reading
  but does not prove it for schSTdf.

Recommendation: keep F6-11 as it is. The held words agree with it under
the readings above; a run that the held code itself makes (a held
caller of blt 6a on the counted run) would settle it.

kl0.py's rival `kl0_ssd_sign_swapped` changes cases 1-4 and 6 to Diff.

**FINDING 11 (open, for F4 to look at): the result word's tag.** The
held words write W13 or ~W13 with no TGIF stamp. Under ref/pu's readings
the word keeps a string operand's tag: 03 for cases 1, 2 and 6 to 9,
and 0e for cases 3 and 4. kl0.py and every held caller treat it as an integer
(es_gin.esp:3849 `P>=0`). The last writes (traced, 2026-12-22): case 1 sets W13 := {0e, 3} at
2723, then A0 := {03, ~2} at 26f1; case 3 sets W13 := {0e, 2} at 1102,
then A0 := {0e, ~2} at 10ff. There are three possible causes. Either
ref/pu's default result tag (TGIF 0) is
not what the hardware does here, or W13 is stamped by an earlier word
whose reading is missing, or our own S-stage stand-in for schSTdf
(EQSTR's, `_eqstr`) hands the held words string words where the hardware
would not. The pinned line records "value equal, tag 03 / 0e". `ref/pu` is not changed, and schSTdf does not join the boot's form
table (`S_BLT_SSD` is installed only for this run).

### What did not move: the Python models (737)

Before and after: 737. By name: bitmap_display 630 (glyph 330, line 118,
has_glyph 91, fill 57, surface 23, get_size 4, default_font 4, save,
restore, load_font 1 each), `new` 88 (26 lists, 8 waiting queues, 7 post
queues, 7 streams, ...), suspend/2 7, files and directories 12. None of
the brief's items (sample forms, a reading, a decision's sign) runs any
of them.

The held routines that could replace them (MEASURED, 2026-12-22): syspsi's
mnemonic table names all 455 populated decode entries. The 202 rows of
`kl0_opcodes.tsv` are only those kl0.py runs; `st.mnemonic` names the rest.
Among them:

- **blt 1e nwOBJ** (new_object, start 2390; 23a4 is one of the two
  syspsi words that stamp tag 0d, an object);
- blt 1f nwWORD (23ba);
- the processes: blt 97 iniPROC (1888), 98 crePROC (1889), 99 chgPROC
  (4593), 9c kilPROC (188a).

Their names and arities are HELD-SOURCE: the cil kl0 capsule
(`cil src/cil_kl0.esp`, the archive psi/cil.py reads) lists the KL0
built-ins new_object/2 (:179, :389), new_word/3 (:183), create_process/3
(:113), initialize_process/2 (:150), change_process/1 (:100) and
kill_process/1 (:156).

No held compiled code calls any of them (MEASURED, 2026-12-22): the
1,455 class templates of the eleven held packages hold 87,473 blt cells
and none is blt 1e, 1f, 97, 98, 99 or 9c. Only SIMPOS's kernel would
call them, and it is not held. kl0.py has no row for any of them. So a
row would have the name, the arity and the held words, but no
ICOT-compiled use to confirm its operand order. That is decision F6-24's
situation, hence the owner question. Running the 88 `new` calls on held
words needs four things:

- nwOBJ's operands, read from 2390-23b9;
- a kl0.py row for blt 1e that makes the model's Instance;
- an OURS kernel `new` in ESP that calls it;
- kl0_count's object layout matched to nwOBJ's.

The same holds for suspend/2 through chgPROC. This is the next
milestone's work (an owner question in the report).

The class record's cell image (8b00 9800 / 8b00 5800) was not attempted
this milestone.

### Injections, OBSERVED (2026-12-22)

kl0_check (new, each `--inject NAME --suite`): `uvar_form_off` moves UVART,
seq and total; `uvar_row_read` moves UVART (all 1,911 STOP at 0140's MCF
EM1 30) and seq; `uvar_lundf` moves UVART (the harness's own expectation,
see above); `pvalp_form_off` moves PVALP and total; `alloc_mdr1_ours`
moves nothing. Eleven older injections now move UVART, PVALP or seq too
(none lost a pin): kl1_store, alloc_form_off, gvarp_env_r1d,
gvarp_y_offset (Y's cell, PVALP's rival too), alloc_header_3, br_ir_c16,
start_low15, blt_class0, opd_xy_swap, s_cond_false, seed_stale_off. The
full table is in `INJ_OBSERVED`; `--injections --check` PASS: 99 injections, 88 caught.

kl0_count (`--inject`, re-run in full at commit ede17902): **61, 49
caught** (twelfth: 55, 42). The six new ones:

- `alloc_mdr1_r1d`, `alloc_mdr1_r11`, `pvalp_deref` and `alf_borrow` are
  caught by held code (the census) and by our cells.
- `ssd_operands_swapped` and `kl0_ssd_sign_swapped` are caught by our
  cells: the string program is OURS.

One older injection is now caught: `rule:JR_PLUS_N_WORDS`. schSTdf's
compare uses JR + n, so it is caught by our cells, the string program
(the twelfth milestone had it "not caught, the words run"). The other 41
keep their outcome. Some that were caught by held code alone are now
also caught by our cells, through the new line. Not caught (12):
eq_value_only, rule:carry, sra, alf_eq, alf_lz, CASE_OLD_TDAR,
VALUE_TO_TAG, ALU_CONST_EM1_SHARED, ALU_CONST_EM2_SHARED, SPECIAL_DST,
DR_WORDS, DR_SEL_WRBF.

## Fourteenth milestone (2026-12-22)

### Owner decisions F6-25..F6-27 (2026-12-22, "do recommended" on the thirteenth milestone's questions)

F6-25. **An OURS kernel `new` over the held new_object (and new_word).**
    The names and arities are HELD-SOURCE (cil `src/cil_kl0.esp`); the
    operand order is read from the held words; every choice is labelled
    OURS / INFERENCE, since no held compiled code calls these built-ins.
    `new` first. DONE (below).
F6-26. **Then suspend/2 and the process switch, on change_process** (and
    create / initialize_process if the switch needs them), the same way.
    NOT DONE this milestone: read only (below, "chgPROC").
F6-27. **F6-11's sign stays INFERENCE**; no time is spent on it.

### The Python models: 737 -> 649

| Model | Thirteenth | Fourteenth |
|---|---|---|
| bitmap_display (glyph 330, line 118, has_glyph 91, fill 57, surface 23, get_size 4, default_font 4, save, restore, load_font 1 each) | 630 | 630 |
| `new` (26 lists, 8 waiting queues, 7 post queues, 7 streams, 6 process clocks, 6 contexts, 5 processes, ...: 30 classes) | 88 | **0** |
| process suspend/2 | 7 | 7 |
| files, directories, the library (end_of_input 4, retrieve 4, gett 3, get_class_object 1) | 12 | 12 |
| **total** | **737** | **649** |

The 88 are now **the kernel's new** (`kl0_count` `Lock.knew`), each
running new_object/2 (blt 1e) and one set_slot/3 (blt 2f) per slot on
the held words. MEASURED, `kl0_count --check` (2026-12-22):

| Counted boot | Thirteenth | Fourteenth |
|---|---|---|
| KL0 instructions | 66,429 | 71,293 |
| kinds | 103 | 104 (+ nwOBJ: 88) |
| held words | 310,147 | 335,381 |
| distinct held words | 948 | 982 |
| first quiet moment | 27,374 | 30,543 |
| stop | would suspend (every process waits) | the same |

Every instruction is equal to kl0.py's, 0 stores refused. The other five
pinned lines (the paragraph methods, freeze / melt, search_string_
difference, the held census) are unchanged, word for word.

### nwOBJ, read from the held words (blt 1e, start 2390)

Run on a scratch PU (`kl0_count`'s CPU, the S stage `_size`), then on
the boot. HELD, run:

- 2392: COND := MDR1's tag = 18 (a heap vector); else 2394 -> 2315,
  682c with code 2 (illegal input).
- 2393 / 2395: MAR1 := MDR1 + 1, MDR1 := its element 0; W12 := the vector.
- 2397: COND := element 0's tag = 1e (CNDF b, EM2 1e); else 2399 ->
  2315, code 2. 2398: W13 := element 0's value + 1, the object's size.
- 239a-239e: the free words [32] against W13 (an overflow arm 23ad ->
  2322, not run); 239f calls the heap allocator 72bc (nwHVCT's too).
- 23a2-23a3: [32] := [32] - W13. 23a3 stamps tag 25 and 23a4 forms
  {25, n} (n = W13 - 1), which 23a6 writes to the object's word 0;
  **23a4 stamps tag 0d on R1c, the object** (one of the two syspsi words
  that stamp 0d).
- **23a6: A[x] := {0d, R1c}**: DSTF 9 is the first operand byte (x).
- 23a7-23a8: R1c := R1c + W13 (the heap top stepped by the size).
- 23cb-23df: the n slots := {0, 0}; 23ab-23ac: word 0 := {18, W12}, the
  template, over 23a6's {25, n}.

So an object is {0d, a}; [a] = {18, the template}; [a + 1 ..] its
slots. That is the layout `kl0_count` already gave OURS objects (dispatch
03a0-03ba and slot access 10b0-10d4 read it): the template is the class's
information vector, and its element 0 is now {1e, the slot count}
(`Lock.infovec`; with (0, 0) there, as before, nwOBJ takes 682c).

**The operand order.** The output in the first byte is HELD (23a6,
DSTF 9). The template in the second byte is INFERENCE: no word of
2390-23b9 selects y or z; the template arrives in MDR1 from the S stage,
and the S stage is nwHVCT's (`_size`, MDR1 := A[b]), because decode
entry 11e equals 119 (nwHVCT) in every routing field (ACF 5, DFF 2, ODPF
0, OS1F 0, OS2F 0, ODSF 0, TDPF 0, EMO1 0; only EMO2, 8 against 9, and
the start differ: `sysidat.py --row 11e`, `--row 119`), and
new_heap_vector's `^V, N` is KNOWN-PLAINTEXT. It is the new_* family's
order, the output first, as in held source: cal-esp `deb2.12/pmod.esp:570`
`new_word(New_pred_head,16#"24",Mask)`. The arities agree with the held
cil names (`new_object(_0,_1)`, `new_word(_0,_1,_2)`), so nothing here
contradicts HELD-SOURCE. Row `blt 1e new_object ^O, T` in
`psi/kl0_opcodes.tsv` (INFERENCE); espc `('new_object', 2): ('1e',
('out', 'in'))`.

**new_word** (blt 1f, start 23ba; read, run on a scratch PU only): with
the S stage `_size2` (MDR2 := A[b], MDR1 := A[c]; INFERENCE, entry 11f's
ODSF 2 / OS1F 3 / EMO1 1) it writes A[x] := {A[b]'s value, A[c]'s value}
at 23c4-23c5 (Tag 24, Value 1234 gave {24, 1234}), as pmod.esp:570 uses
it. The kernel does not need it: the template's word is the loader's. No
kl0.py row (no program in the boot or the tests calls it).

### The kernel's new (`psi/kl0.py` KERNEL_ESP, KERNEL_NEW; OURS)

```
class kernel_new has
local
make(Obj, Template, Names, Values) :-
    new_object(O, Template), fill(O, Names, Values), Obj = O;
fill(_, [], []) :- !;
fill(O, [N | Ns], [V | Vs]) :- set_slot(O, N, V), fill(O, Ns, Vs);
end.
```

Class `class`'s new/2 (TM-388 3.6; a combined method's `new` step) calls
make/4 with A0 the object argument, A1 the template (`kl0.Template`),
A2 the slot names and A3 the initial values. The values are computed as
before (constants, `is Class`, the slot-initialisation predicates, which
run on the held words in their own context), in the slots' order, before
the object exists (so the creation order, `Instance.serial`, is
unchanged). set_slot/3 is the PRINTED expansion of `Obj!Slot := X`
(blt 2f, KNOWN-PLAINTEXT). KERNEL_NEW is off by default and on only in
`kl0_count.run_simpos`: on, every new/2 takes more instructions
(MEASURED on the boot: 66,429 -> 71,293 instructions, +4,864 for the 88
news, the fill/3 recursion and the unification included), which would
move the step pins of every other test (an owner question).

What the counted run compares at each new (`Lock.made`,
`Lock.kernel_slot`):

- after blt 1e: A[x] is {0d, the old R1c}; word 0 {18, the template};
  every slot {0, 0}; R1c stepped by n + 1 and [32] down by n + 1. The
  model's instance is then that object (no second copy).
- after each blt 2f on such an object: the slot's word stands for the
  model's value. The value is then marked written, so the sync after a
  Python model does not write it again (it would hide a wrong store).

The 88 news' initial slot values (MEASURED on the kernel run,
2026-12-24, `kl0.slot_values` under KERNEL_NEW): 384 slots, 197 integers,
140 atoms, 47 objects (the slot-initialisation predicates' streams and
post queues); no list (a list would be refused by set_slot, decision
F6-22). An earlier tally (456 / 146 / 51, 34 classes) counted every
`new_instance` call, 125, including the instances Python models make
directly; it is withdrawn.

| Choice | Label |
|---|---|
| the kernel's make/4 and fill/3, their place (class `kernel_new`, compiled at first use, not a stand-in file) | OURS |
| the template: the class's information vector (`Lock.infovec`), element 0 {1e, the slot count} | OURS layout; the tag 1e and the size = value + 1 HELD (2397, 2398); "the slot count" INFERENCE |
| the template handed to make/4 by the combined method's step (no held path from a class object to it) | OURS |
| the initial values computed by kl0.py, then stored by held set_slot words | OURS (the values: the loader's constants and the held / stand-in slot predicates) |
| the template operand in the second byte (nwHVCT's S stage) | INFERENCE |
| the output in the first byte | HELD (23a6) |
| KERNEL_NEW only on the counted run | OURS (an owner question) |

### chgPROC (blt 99, start 4593): read, not run

decode entry 199: ACF 5, DFF 0, ODSF 1, EMO2 11 (`sysidat.py --row 199`).
On a scratch PU, with an object in A0 and the S stage `_vec1`: 4593
reads R04, 4594-4595 read memory [2b] (a low-memory word the harness
never wrote), 4596 [27]; an object operand takes 4625 / 4629, code 1.
An integer operand goes on: 4595 tests its tag for 0, 4597 reads [27]
and 4598 [5], each compared with it; 300 and 4096, against [2b] = 256
and [27] = 512 laid by hand, take code 4 at 4628. So the operand is a
number checked against low-memory bounds (a process number or a PCB
address: INFERENCE, not decided).
The routine (4593-45bf and its calls 79b8, 4594, 79c9) reads and writes
low memory ([27], [2b], the interrupt words), the process's own areas
(R1b-R1f) and the stacks through CCF 9 / b / 13 / 15. Running it needs a
laid process control block for each of the lock's contexts (OURS today:
`Ctx`), so suspend/2's seven calls and the process switch stay Python
models this milestone. iniPROC 1888, crePROC 1889 and kilPROC 188a each
jump at once into 4664 / 4630 / 4726.

### Injections, OBSERVED (2026-12-22)

kl0_count (`--summary NAME`; the boot's line, at its stop):

| Injection | What it breaks | Outcome |
|---|---|---|
| `nwobj_operands_swapped` | the S stage takes the template from the first byte | caught: the first new (instruction 32) takes 682c code 2 at 2394 |
| `template_int` | element 0 stays {0, 0} | caught: 682c code 2 at 2399 (instruction 32) |
| `template_count_plus1` | element 0 says n + 1 | caught: Diff at the first new, R1c stepped by 3 for 2 words |
| `nwobj_tag_0e` | 23a4 stamps 0e, not 0d | caught: Diff, A4 is {0e, ...} at the first new |
| `nwobj_header_kept` | 23ac does not write word 0 | caught: Diff, word 0 is {25, 1} |
| `nwobj_top_restored` | R1c not stepped (put back after nwOBJ) | caught: the second object overlaps the first; the boot stops at instruction 406 (a Gap in a send) |
| `nwobj_stamp_26` | 23a3's stamp 25 -> 26 | NOT caught, as expected: 23ac writes word 0 over it |

All seven are "caught by our cells" in `kl0_count`'s terms: the kernel
is OURS, so they show the held nwOBJ words running on OURS input, and the
comparisons `Lock.made` makes, not an ICOT caller's use.

kl0_count, the full table (`--inject`, re-run 2026-12-22 on this
milestone's code): **68 injections, 55 caught** (thirteenth: 61, 49).
The seven above are the new ones, six caught. The other 61 keep their
outcome, none lost. Not caught (13): eq_value_only, rule:carry, sra,
alf_eq, alf_lz, CASE_OLD_TDAR, VALUE_TO_TAG, ALU_CONST_EM1_SHARED,
ALU_CONST_EM2_SHARED, SPECIAL_DST, DR_WORDS, DR_SEL_WRBF, and
nwobj_stamp_26.

kl0_check (`--injections --check`): PASS, 99 injections, 88 caught, each
moving the pins observed at the thirteenth milestone (the sample path is
unchanged: no held census method calls blt 1e).

## Fifteenth milestone (2026-12-24)

Owner decision F6-26: the counted boot's process switches run the held
chgPROC (blt 99, decode entry 199, start 4593) on a laid process control
block (PCB) per context, in place of `Lock.switch` (steps 1 and 2). For
step 3, suspend/2's Python dispatcher is replaced by an OURS ESP
dispatcher that ends in change_process/1, a new kl0.py built-in (blt 99),
so 6 of the 7 switches are KL0 instructions of the boot compared on the
held words. The suspend/2 model itself stays (the send's route and the
refusal for a process not under the supervisor): Python models stay 649
(owner question 1). Code: `ref/psi3/kl0_chg.py` (the readings, the PCB,
the switch, `--census`); `kl0_count.py` (KERNEL_CHG, the hook on
kl0.py's `switch_to`, `S_BLT[0x99]`, blt 99 in `step`); `psi/kl0.py`
(KERNEL_CHG, KERNEL_CHG_ESP, `op_change_process`); `psi/espc.py` and
`psi/kl0_opcodes.tsv` (the blt 99 row).

### Before and after (the counted boot, `kl0_count --check`)

| | fourteenth | steps 1-2 | step 3 |
|---|---|---|---|
| KL0 instructions, all equal to kl0.py | 71,293 | 71,293 | 71,564 |
| kinds | 104 | 104 | 105 (chgPROC) |
| held words (distinct) | 335,381 (982) | 335,381 (982) | 336,873 (987) |
| combined steps | 1,276 | 1,276 | 1,279 |
| Python models | 649 | 649 | 649 |
| process switches on the held chgPROC | 0 (`Lock.switch`) | 7 OURS cells | 6 blt 99 instructions, 1 OURS cell |
| chgPROC's held words (distinct), counted apart | - | 5,398 (279) | 5,398 (279) |
| registers the held restore does not load, put back (OURS) | - | 336 | 336 |
| stores refused | 0 | 0 | 0 |
| quiet at | 30,543 71,293 | the same | 30,724 71,564 |
| stop | would suspend: no process is ready | the same | the same |

Steps 1-2 ran chgPROC as a cell of OURS at the yield step (the
dispatcher was kl0.py's Python), so the boot's counts did not move. At
step 3 the 7 suspend/2 calls run the printed body and then the kernel's
dispatcher (`kl0.KERNEL_CHG_ESP`, compiled by espc): its code is the 271
new instructions (+1,492 held words). In 6 calls it finds a ready
process and runs change_process(N): a blt 99 of the boot, its operand
register checked against kl0.py's N, chgPROC run on the held words from
the compiled cell (its words still counted apart). In the 7th (the stop)
no process is ready, dispatch/0 does nothing and the yield after it
refuses with the same words. Combined steps +3: +7 kernel calls, and the
yield step of the 4 processes that never run again is no longer reached
(the switch is before it). The 7th switch kept as an OURS cell is the
dispatch after the idle interrupt (instruction 31,606 at steps 1-2),
which is kl0.py's `dispatch_after_interrupt`, not suspend/2.

Python models stay 649: the suspend/2 model is still what routes the
send (and refuses for a process the supervisor does not know); only its
dispatcher part moved into ESP. The choice of process is made twice, in
the ESP and in kl0.py's `op_change_process` (yield_processor's rule),
which refuses any other N (injection `kl0_dispatch_n_plus1`).

### What the held words do (MEASURED, `kl0_chg.py --census`)

chgPROC once on a scratch PU, from process 2 (PCB at 100200) to process 5
(100500, every word a marker 60000 + its offset): 976 microcycles, 304
distinct words, ending at R04 = {1c, word 70}.

- 4593-4598: the operand N must be an integer (an object: 4625, code 1);
  N above [2b] takes code 4 (4628), N equal to [27] code 0x16. So [2b] is
  the highest process number and [27] the running one (INFERENCE from the
  arms).
- 4599-459a: the PCB is at [5] + N << 8 (256 words each).
- 459b-459d: PCB word 0 shifted left by 2 must be negative: bit 29 set,
  else 462a, code 0x18 ("made", our name).
- 79c9-7b8e: the running process is saved into the PCB at [1e]; 7a28-7a54
  drive the misc unit (two 33- and two 32-step loops, read as a purge of
  the address translation: INFERENCE); 7a57-7a5a [27] := N, [1e] := the
  new PCB; 7a5d-7af4 load the new PCB; 76d0-7758 write the ECR cells
  [08] [0a] [18] [1c].
- R1c (the heap top) is exchanged through the cell [5] + [31] + e0
  (7a96-7a9a): R1c := that cell, and the old R1c goes to the cell + its
  area (heap area 3: e3).

### The PCB (`kl0_chg.PCB_LAYOUT`)

| Words | What | Label |
|---|---|---|
| 0 | low [30]; bit 29 "made" (459b) | HELD (save 79df, restore 7a94); the name OURS |
| 1 | low [31]; the heap cell is [5] + it + e0 | HELD; the census runs [31] = 0 only; the boot lays 3f00 (PCB 63, no process's) in every PCB: one heap, OURS |
| 2-7 | low [32-37]; [32] the heap's free words | HELD; the boot lays the live words before each switch (one low memory, OURS) |
| 40-5f | A0-A1f | HELD |
| 60-65, 67-69 | R10-R15, R17-R19; 6a R1e (saved only) | HELD |
| 6c | W1d (restored only) | HELD |
| 70 | the address the process goes on at: R04 := {1c, it} | HELD (save 7b7c) |
| 71 | R01, saved with tag 00 | HELD |
| 73 | R1a | HELD |
| 74 | saved from R0e (79ee-79ef), restored into R07 with tag 00 (7ab9) | HELD (census markers 5307 / 530e) |
| 76-7b | low [11-16] | HELD |
| 7c-7f | special registers sw, istr, bpr, alf_cc | HELD |
| af | special register jr (restored only) | HELD |
| e0, e2, e4, e6 | low [10] (restored as {06, it}), R02, R1d, R1f | HELD |
| e8-ff | special registers 1a (e8-ef, saved), 19, 18 | HELD; ref/pu has one wcs0/1/2 each, so the index (EM bits 7-4) is not modelled |

Low memory the boot lays at the first switch (`lay_low`, OURS values):
[5] = 100000 (the PCB table), [2b] = 62 (context.esp numbers contexts
0..62), [27] and [1e] the running process's, [30] bit 29, [31] = 3f00,
and 0 in the low words chgPROC reads that nothing wrote (00, 0f, 10-16,
30-3a, 40-48). A process's number is its context's (`Process!context!
number`, context.esp).

Not restored by chgPROC: R00, R03 (loaded, not compared), R05, R06,
R08-R0f, R16, R1b, R1e, most W registers, the flags and the trail
buffer. The switch puts these back from the context (336 over the 7
switches, counted).

### The switch (`kl0_chg.switch`)

kl0.py's dispatcher (`switch_to`, Python) chooses the next process; the
hook records it and, at the Syn step where the trail changes, the PU:

1. lays, for a process never run, its PCB from the registers
   `Lock.enter` gives a new context (OURS); for a resumed one, its PCB is
   the one chgPROC saved when it left;
2. lays the live low words and the live heap top into the incoming PCB
   (one low memory and one heap, as kl0.py has: OURS);
3. runs chgPROC with N in A1f (OURS register) at the step's last cell,
   so the saved address is the next step's;
4. compares: every A register, R01 (value), R02, R10-R15, R17-R19, R1a,
   R1d, R1f, W1d and low [10-16], [30-37] with the context's own;
   R04 with the context's address and kl0.py's pc. A difference is a
   Diff.

How much the comparison proves: of the 7 switches, 5 start a process
never run, whose PCB the harness laid from `Lock.enter`'s registers, and
2 (the 4th and 6th) resume a process from the PCB chgPROC itself wrote:
those two are the real save-then-restore round trips. R1b / R1c and the
low words are laid by the harness and compared with the live values, so
they check the restore's offsets, not the values. R07 takes word 74, the
save's R0e: not compared, the held value kept (INFERENCE: R0e and R07
are both the argument-register mask). At the first resume (the 4th
switch) the held restore gave R07 = (0, 3) where the context had (0, 0):
kept, and the boot stays equal (owner question 6). A1f holds the operand
N when the save runs, so its saved image is N; it is left out of the
comparison and put back from the context (OURS). The idle interrupt, the
sub-machines and the program end still switch with `Lock.switch`.

The 6th switch (instruction 31,606) follows process 4's exit (30,543)
and the idle interrupt, both on `Lock.switch`. Its save writes the
registers of the context running then (the lock's sixth context, after
the interrupt) into PCB 4, the exited process's ([27] is still 4, as no
chgPROC ran at the exit). Process 4 never runs again, so nothing reads
them; at the exit chgPROC is not run (kl0.py's `exit` ends the process
without `switch_to` until the interrupt's dispatch).

Found on the way: without laying the live [32] (the heap's free words)
into the incoming PCB, the two resumes put [32] back by 105 and 72 words
(MEASURED); the boot stayed equal because no later nwOBJ ran out.

### Readings taken while a chgPROC cell runs (CHG_ON)

| | Reading | Label |
|---|---|---|
| r1 | S2 select d with WRBF is the immediate EM3 (459b YR := 1) | HELD-SOURCE (rassy sc2f arm d) |
| r2 | CNDF 7 EM1 by rassy's condition list (excond_0, excond_1, mm_trap, micro_trap, non_KL0, GMI, KL1F, ic_trap, dc_trap_d, dc_trap_e, ovf_trap); every value false | names HELD-SOURCE; values OURS |
| r3 | 7b78's select d (WRBF clear) is W(EM1) | INFERENCE |
| r4 | DR after a WRBF special-register read | HELD-SOURCE (rassy sc1f/7) |
| r5 | 7b7d 7b81 ... 7b8d: the JMPF 1 jump not taken; each reads special register 1a into DR | INFERENCE (the restore's twins 7a62-7a8f) |
| r6 | set_misc_command / exec_misc_write change nothing | INFERENCE (F4's reading) |
| r6read | exec_misc_read gives 0 in MDR2 and the next DR | OURS (device stub) |
| r8 | a special register never written reads 0 | OURS |
| S_BLT[99] | chgPROC's S stage is `_vec1` (decode entry 199 routes as 129 / 12a) | INFERENCE |

A seventh reading, CCF 1b at 76d3 as ref/pu's ECR_WRITE_WORDS plain
write, was dropped: its injection changed nothing, because 76d3 is in
kl0_count's unify_write set (`uw_words`), which takes it first. So the
ECR write at 76d3 runs as unify_write (a write at MAR2 that may push the
trail buffer; the census ends with one entry), an inherited INFERENCE.

### Injections, OBSERVED (2026-12-24)

kl0_count (`--summary NAME`; the counted boot's line and the census's):

| Injection | What it breaks | Outcome |
|---|---|---|
| `kernel_chg_off` | KERNEL_CHG off: `Lock.switch` as before | caught: change_process 0 on the boot's line (the rest as the fourteenth milestone's) |
| `chg_sblt_off` | no S stage for blt 99 | caught: Gap at the first switch (instruction 3411); census Gap |
| `chg_r1_off` | r1 off (459b) | caught: Gap at 459b, select d with WRBF not decided (boot 3411, census 8 cycles) |
| `chg_r2_off` | r2 off | caught: Gap at 79c9, CNDF 7 EM1 1d (KL1F) unknown |
| `chg_r3_off` | r3 off (7b78) | caught: Gap at 7b78 (census 89 cycles) |
| `chg_r4_off` | r4 off | caught: Gap at 7a01, DR read not after a special-register read |
| `chg_r5_jump` | 7b7d-7b8d jump as ref/pu reads them | caught: boot still equal, but chgPROC takes 6,608 words (272 distinct), not 5,398; census 363 cycles, the save of e8-ef lost |
| `chg_r6_off` | the misc no-ops off | caught: Gap at 7a42, CCF 0e not modelled |
| `chg_r6read_off` | exec_misc_read's 0 off | caught: Gap at 7a48, CCF 1d not modelled |
| `chg_r8_off` | no special-register seeds | caught: Gap at 79e3, bpr never set (boot) |
| `chg_made_off` | PCB word 0 bit 29 cleared | caught: 682c code 0x18 at the first switch |
| `chg_pcb_offset` | a new PCB's A registers laid one word late | caught: Diff, the restore loaded A00 (0, 0), the context has {0d, ...} |
| `chg_heap_unlaid` | the heap cell not laid | caught: Gap at 7a9a, a read of memory never written |
| `chg_low_unlaid` | the live [32] not laid into the incoming PCB (word 0, 1 and the rest laid) | caught: Diff at the first switch, the restore loaded low [32] (0, 0), it was 16776925 |
| `chg_opreg` | the cell names A1e, N is in A1f | caught: 682c code 4 (N above [2b]) |
| `chg_pc_off` | a new PCB's word 70 one past the step | caught: Diff at the first switch, the held words go on at 24000064, the context at 24000063 |
| `chg_r_offset` | a new PCB's R12 laid at word 66, not 62 | caught: Diff at the first switch, the restore loaded R12 (0, 0), the context has {06, c0000000} |
| `kernel_dispatch_off` | step 3 off: suspend/2's Python dispatcher, chgPROC as OURS cells | caught: 71,293 instructions, 104 kinds, 0 blt 99 (steps 1-2's line) |
| `chg_operand_wrong` | the PU's operand register holds N + 1 at the blt 99 | caught: Diff at the first switch, the PU's A00 is (0, 2), kl0.py went to context 1 |
| `kl0_dispatch_n_plus1` | the kernel's dispatcher passes the context number + 1 | caught: kl0.py refuses, change_process(2): the dispatcher would choose process 1 (instruction 3,447) |

`chg_r_offset` was first written as R1a laid at word 72, not 73: NOT
CAUGHT on the boot (no context `Lock.enter` makes has R1a set, so the
word is not laid), only the census's pin covers word 73. It was moved to
R12, which every new context has.

r7's injection (`chg_r7_off`) changed nothing and the reading was
dropped (above). All are "caught by our cells": the switch's cell and
the census's PU state are OURS.

kl0_count, the full table (`--inject`, re-run 2026-12-25 on the step-3
code): **88 injections, 76 caught** (fourteenth: 68, 55). The 20 above
are the new ones, all caught. The other 68 keep their outcome, none
lost, and one is gained: `rule:DR_SEL_WRBF_WORDS` (NOT
CAUGHT before) now changes the census's save line (chgPROC's WRBF DR
reads). Not caught (12): eq_value_only, rule:carry, sra, alf_eq, alf_lz,
CASE_OLD_TDAR, VALUE_TO_TAG, ALU_CONST_EM1_SHARED, ALU_CONST_EM2_SHARED,
SPECIAL_DST, DR_WORDS, and nwobj_stamp_26.

kl0_check (`--injections --check`): PASS, 99 injections, 88 caught,
unchanged (no held census method calls blt 99); `kl0_check --suite`
PASS, 3,313 of 3,313 equal.

psi/test_kl0.py `test_change_process`: blt 99 compiled with its operand
in the first byte, a non-integer N trapped, an integer refused without a
dispatcher. Injections, OBSERVED: espc's row removed, the test fails;
op_change_process's integer test removed, it errors (a Refusal, not the
Trap). Table pins re-pinned: 211 rows, blt 99 INFERENCE. Regenerated:
docs/gaps.md (729 rows; BLT-change_process_1 gone), docs/esp_census.md
and apps_plan.md E5 (built-ins espc lacks 104 -> 103).

### Owner questions

1. **The suspend/2 model's route (F6-26 step 3, the rest).** The
   printed suspend/2 (TM-100 Fig. 3.1) only marks the process suspended;
   what gives the processor away after it is not printed or held. Done
   here: the dispatcher is OURS ESP ending in change_process/1 (blt 99),
   on the counted run only. Left: the model still routes the send to the
   printed body and the ESP, and refuses for a process not under the
   supervisor. Removing it means calling the dispatcher from inside
   SIMPOS's own code, e.g. the stand-in `:allow_interrupt(#process)` (a
   no-op today, OURS), which every allow_interrupt caller would then run,
   moving every PSI test's step pins unless gated. Recommendation: keep
   the model as the route (it is 7 calls), and decide this with the
   kernel's new as kl0.py's default (both move the same pins).
2. **The device stubs** (r6read, r8): accept exec_misc_read = 0 and the
   unwritten special registers = 0 as OURS. Recommendation: accept; no
   held source names the misc unit's data.
3. **One heap** ([31] = 3f00 in every PCB, the live top laid before each
   switch). Recommendation: keep, as kl0.py has one heap, until a held
   source shows how SIMPOS divides it.
4. **r5** (7b7d-7b8d read special register 1a by index). Recommendation:
   keep INFERENCE; an indexed wcs model in ref/pu is out of this
   directory's scope (ref/pu belongs to another agent).
5. **iniPROC / crePROC** for first runs (1888 / 1889, into 4664 / 4630):
   the harness lays a new process's PCB itself. Recommendation: run
   crePROC for the 5 first runs at the next milestone, so no PCB is
   laid by hand.
6. **R07 at a resume**: the held restore loads PCB word 74, which the
   save fills from R0e, into R07; at the 4th switch that gave (0, 3) for
   a context whose R07 was (0, 0). Kept, not compared. Recommendation:
   accept R07 := the saved R0e as the held words' rule (INFERENCE), and
   compare R07 with the context's R0e at the next milestone.

## Sixteenth milestone (2026-12-26)

### Owner decisions F6-28..F6-33 (2026-12-26, "do recommended" on the fifteenth milestone's questions)

F6-28. **The suspend/2 model stays the route for now**, decided together
    with the kernel's new as kl0.py's default (both move the same step
    pins). Done below: the route moved into the stand-in (the brief's
    step 3), and the kernel's new by default was tried and not kept
    (FINDING 13): "suspend/2 no longer a Python model".
F6-29. **The device stubs are OURS**: exec_misc_read gives 0 (r6read) and
    a special register never written reads 0 (r8). No held source names
    the misc unit's data.
F6-30. **One heap**: [31] = 3f00 in every PCB, the live heap top laid
    before each switch, as kl0.py has one heap, until a held source shows
    how SIMPOS divides it.
F6-31. **r5 stays INFERENCE** (7b7d-7b8d read special register 1a by
    index); an indexed wcs model belongs to ref/pu, out of this directory.
F6-32. **crePROC for the first runs**: run the held crePROC (blt 98,
    1889 -> 4630) for the five processes the boot starts, so that the
    harness lays no PCB by hand. Below, "crePROC".
F6-33. **R07 := the saved R0e** (PCB word 74, filled from R0e at
    79ee-79ef, loaded into R07 at 7ab9) is accepted as the held words'
    rule, INFERENCE, and R07 is compared with the context's R0e at every
    switch. DONE (below, "R07 at a switch").

### R07 at a switch (decision F6-33, `kl0_chg.switch`, `Lock.chg_r07`)

At every chgPROC switch the R07 the held restore loads is compared, by
value (7ab9 zeroes the tag), with the R0e the incoming context had when
the held save ran (for a resumed process, the context's registers kept
at its last switch; for a new one, `Lock.enter`'s R0e; a register never
set counts as 0, which `seed_out` gives the save). A difference is a
Diff. A new process's PCB word 74 is now laid from its R0e, not its R07
(`lay_pcb`; both are {06, 0} from `Lock.enter`, so no value moved).
MEASURED, pinned (`kl0_count --check`, a new line after the SIMPOS line):

    process switches: R07 equals the saved R0e at resumes 2 of 2 (7 7), at first runs 5 of 5 (0 0 0 0 0)

The two resumes (the 4th and 6th switches, processes 1 and 2) load
R07 = 7, the R0e each had when it left; the context's own R07 was 0
then. So the held words' rule holds on both round trips the boot makes.
(The fifteenth milestone's text gave R07 = (0, 3) at the 4th switch,
measured at steps 1-2, before the kernel's dispatcher moved the switch
into the ESP code; on the current boot it is 7.) The resumes and the
first runs are separate fields, so crePROC can move only the first runs.

| Injection | What it breaks | Outcome (OBSERVED, `--summary NAME`) |
|---|---|---|
| `chg_save74_wrong` | after each held save, PCB word 74 of the leaving process overwritten with 0x55 | caught: Diff at the first resume (context 1): the restore loaded R07 (0, 85), the saved R0e is 7; the line reads resumes 0 of 1 (85/7) |
| `chg_pcb74_wrong` | a new process's word 74 laid as R0e + 1 | caught: Diff at the first switch: R07 (0, 1), the saved R0e is 0; first runs 0 of 1 (1/0) |

### iniPROC at the first runs, crePROC read (decision F6-32; `kl0_chg.ini_first`, `kl0_chg.py --ini`)

**What the held words do** (MEASURED, `kl0_chg.py --ini`, pinned after
the chgPROC census):

- blt 97 iniPROC (decode entry 197, 1888 -> 4664) and blt 98 crePROC
  (198, 1889 -> 4630) have INTE?'s S stage (`_one`): the decode entries
  equal entry 101 in every routing field, and a non-integer N takes the
  |4 entries 188c / 188d, then 188f -> 682c (W10 2, W11 1). INFERENCE
  (the twin); `kl0_count._ini_s`.
- iniPROC N, Code: Code must carry tag 0c (CODE; 4666 -> 46f2-46f4, any
  other tag takes code 2); the PCB at [5] + N << 8 must be made (word 0
  bit 29; clear: exception at 4725, W10 0x18, chgPROC's 462a code). It
  then writes PCB words 60-80, bf and e0-e7 (95 microcycles, 74
  distinct words) and ends (no jump: the next instruction):
  60 R10 {06, c000000c}, 61 R11 {1c, 400}, 62 R12 {06, c0000000}, 63 R13
  {06, a0000020}, 64 R14 {34, 1}, 67 R17 {06, e0000000}, 70 {1c, Code},
  7c (sw) 10, e0-e7 the eight areas' bases {06, 80000000}, {06,
  90000000}, ... {06, f0000000} (e2 a0000020, e4 c000000c as R02 / R1d),
  every other word 0. These are the KL0 boot's constants (0410-0430) that
  `Lock.enter` already gave a new context. 467e-4680: with W1b's tag 00
  it ends; otherwise it writes a hook {0a, R06} at [W1b]. W1b is written
  by crePROC (4702); crePROC is not run, so the boot seeds W1b {00, 0}
  (OURS).
- crePROC N, Code, Vector: N above [2b] or a made PCB (word 0 bit 29)
  take code 1 (4640); PCB words f8-ff must all be negative (4639 / 4640
  otherwise). Its own error exit 4714-471c rewrites e8-f7 := 0 and
  f8-ff := ffffffff: that is the held free image, laid by the census.
  At 4642-4646 it reads a WCS word: 4642 is a JMPF 1 EM 7fff (S9) word
  (load_jr 7ff9 by ref/pu's console reading) and 4643 / 4645 read
  special registers wcs3 / wcs2 with EM3 c, which ref/pu reads as `goto
  JR + N` (to 06b9). The value is a firmware variable no held source
  gives. Then Vector (tag 17, a stack vector) is walked from 46fb: its
  words are used as addresses (4700-4713, eight entries into f8-ff,
  W1b, W1c, W1d): the process's page map, which kl0_count does not
  model (one memory per process, OURS). **So crePROC is not run on the
  boot**: the census pins where it stops (4642, S9 special form
  UNKNOWN, after 31 microcycles), and the arms. Owner question 1 below.

**At the boot's five first runs** the harness still lays the PCB from
`Lock.enter`'s registers (the hand image, as before), then lays a PCB that
is only made (zeros, word 0 bit 29, the live low words), runs the held
iniPROC on it as a cell of OURS (N and Code in A1e / A1f, Code = the
address `Lock.enter` gives the process: OURS registers), and compares
every word it wrote with the hand image. Pinned (`kl0_count --check`):

    iniPROC at first runs: 5, 475 held words, 74 distinct; PCB words it writes equal to the hand image 27 (60 62 63 64 65 66 68 69 6a 6b 6c 6d 6e 6f 70 72 73 74 75 7d 7e 7f 80 bf e2 e4 e6), differ 2 (61 71) [61={1c,400}/{1c,30002900} 71={00,0}/{00,a0000020}], held only 6 (67 7c e1 e3 e5 e7), live low words 7; laid by hand still 2 (40 41)

- **Equal (27):** R10, R12, R13, R14, word 70 (the start address), R1a,
  word 74 (R0e), W1d, e2 / e4 / e6 (R02 / R1d / R1f) and the zero words.
  So the registers the harness took from the boot words are the ones the
  held iniPROC lays.
- **Differ (2), the hand image kept (OURS):** word 61, R11, the
  continuation: iniPROC gives {1c, 400}, a code address of the held
  firmware's (what a process returns to when its goal ends: INFERENCE),
  where the harness has its HALT stub (30002900), which kl0_count needs
  to end a process. Word 71, R01: iniPROC 0, the harness a0000020 (the
  global stack, `Lock.enter`'s R01). FINDING 12: R01's start value;
  owner question 2.
- **Held only (6), iniPROC's kept:** R17 {06, e0000000}, sw (7c) 10, and
  the bases of areas 1, 3, 5, 7. The restore loads them; no context
  compares them (the model has no R17), so the boot does not move.
- **Live low words (7)** (0-7 of them written by iniPROC are laid again
  from the live low memory, decision F6-30), and **laid by hand still
  (2):** A0, A1, the process's arguments, which neither built-in writes
  (a kernel's set_pcb/3 would: not held, OURS).

The boot itself does not move (71,564 instructions, all equal; 7
switches; 0 stores refused): the comparison is the new evidence. Python
models stay 649 (no model was a PCB layer).

| Injection | What it breaks | Outcome (OBSERVED, `--inject`, 2026-12-26) |
|---|---|---|
| `kernel_ini_off` | iniPROC not run | caught: the first-runs line reads 0 |
| `ini_sblt_off` | no S stage for blt 97 / 98 | caught: Gap at the first switch (boot 3,446 instructions); census lines Gap |
| `ini_sblt_no4` | stFRST's `_vec1` (no \|4 entry) | caught: only the arms line (an atom N runs on: 97 ends at 467f, 98 reaches 4642); the boot's N are all integers |
| `ini_code_off` | Code one past the process's address | caught: word 70 moves to differ ({1c, 24000064} / {1c, 24000063}) |
| `ini_w1b_off` | W1b not seeded | caught: Gap at 467f, the end tests a STALE W1b (boot 3,446) |
| `ini_tag_46ab` | 46ab stamps 07 (R13's word) | caught: word 63 differs ({07, a0000020}); census write line |
| `ini_store_46ac` | 46ac neither writes nor steps | caught: 63, 64, 70 differ, the later words one lower; census line |

### suspend/2 no longer a Python model: the dispatcher in the stand-in (decision F6-28; `psi/standin/process.esp`, `kl0.KERNEL_ROUTE`)

Until now kl0.py sent suspend/2 to its Python model, which ran the
printed body and then the OURS dispatcher (the fifteenth milestone's
`KERNEL_CHG_ESP`, a Syn frame `simpos##process:suspend/2 + dispatcher`).
Now (`KERNEL_ROUTE`, on by default) a suspend/2 sent to a process runs
as compiled:

- **The printed body as sent**, a combined method, with a Python guard
  in front (`Machine.suspend_guard`, OURS): it refuses `would suspend`
  for a process whose status is neither ready nor suspended (the model's
  old refusal; owner question 3).
- **An after demon in the stand-in** (`after:suspend(Process, Reason) :-
  kernel_dispatch(#process)`, OURS). It runs `kernel_dispatch/1`, the
  dispatcher moved out of kl0.py into `process.esp`. If the running
  process is now suspended, the first ready process in the ready queue
  (not the running one) gets the processor by change_process/1 (blt 99).
  If none is ready, it runs inhibit_interrupt/0 then allow_interrupt/0
  (blt 9a / 9b, a pair: the held alowINT 45b9-45bd takes exception 682c,
  code 4, when the mask count is already 0). kl0.py's blt 9b then waits:
  the idle hook, or the refusal `would suspend: no process is ready`.
  TM-100 Fig. 3.4 elides SIMPOS's own dispatcher (`%RELEASE PROCESSOR
  ...`), so it is not held.
- **espc.py**: a bare zero-arity built-in goal (`inhibit_interrupt`,
  `allow_interrupt`) compiles to the built-in cell, as held: KNOWN-PLAINTEXT
  kappa2 TERMCODE.ESP:181-193 holds bare 9a / 9b cells.

A first try put the dispatcher in the stand-in's `:allow_interrupt/1`.
That broke 9 PSI test files: every critical section that closed while a
process was suspended now yielded (inside the idle interrupt's handler,
and in Window tests after `m.reset()`). The after demon runs only after
a suspend, which is what the model did. That try is not kept.

**Counted boot** (`kl0_count --check`, re-pinned by `tools/repin.py
--kl0-count`): 71,564 -> 71,580 instructions (+16), held words 336,873
-> 336,876, distinct 987 -> 986, combined steps 1,279 -> 1,291 (+12, the
demon's combined method), quiet at 30,724 -> 30,729, the same stop, 0
stores refused, every clause 1. **Python models 649 -> 642** (the
suspend/2 model on 7 process classes). The iniPROC line's HALT stub
moves 30002900 -> 30002940: the stand-in grew, so the stubs after it
shift.

**PSI test pins moved** (by `tools/repin.py --write`, each explained in
the test):

- `test_csp_pmp` create8: 5,463 -> 5,488 steps (+25): activate/1's
  suspend runs the printed body and the demon in place of the model.
- `test_papyrus` route / manual route: the first waiting frame
  `simpos##process:suspend/2 + dispatcher @4` -> `simpos##process @47e`,
  kernel_dispatch/1 at its blt 9b. The other 5 frames are unchanged.
- `test_mendels_drive` doit: each waiting chain now has two frames
  (`simpos##process`, `simpos##process:suspend/2`) where it had the one
  Syn, so the DOIT_CHAIN slice moves from c[3:8] to c[4:9]. The chain is
  unchanged. This slice was changed by hand: it is a slice, not a pin
  value repin.py reads.

**The kernel's new by default: tried, not kept (FINDING 13).** With
`KERNEL_NEW` on by default (and with the route on or off), 13 PSI test
files fail on behaviour, not only on step counts:

- windows left empty: CIL's install transcript, the KWIC aliases,
  DISC's menus (`disc.py run` reports `menus: []`), KNOV's windows,
  CAL's `CAL ver1.4` lines, Utter's answers, the shell's
  standard_popup_menu / error_window;
- test_csp's census categories move (refused 5,783; the mixin artefacts
  2,158 / 2,125 -> 2,177 / 2,144);
- test_csp_pmp create8: 5,463 -> 6,907 steps.

The counted boot, the one run with it on, ends the same. So some new/2
outside the boot does not give what `class_new` gives. A likely place:
a slot initialised by `is Class` or by code, or a class whose
new/2 is a combined method. Not yet found. `KERNEL_NEW` stays off
outside the counted run (owner question 4).

| Injection | What it breaks | Outcome (OBSERVED, `--inject`, 2026-12-26) |
|---|---|---|
| `kernel_route_off` | the Python suspend/2 model again | caught: models 649, 71,564 instructions |
| `kernel_dispatch_off` | the counted run's chgPROC off | caught: 0 blt 99, 71,293 instructions |
| `kl0_dispatch_n_plus1` | the stand-in passes N+1 to change_process | caught: refused change_process(2) at 3,448 instructions |
| `route_no_alow` | the dispatcher's idle wait without blt 9a / 9b | caught: Gap 0d56 (STALE MDR2), models 681 |
| `route_no_demon` | no after demon | caught: Diff at b3n_boot @26 at 4,152 instructions |
| `route_pick_self` | the dispatcher may pick the running process | caught: 71,572 instructions, distinct 982 |
| `route_guard_off` | `suspend_guard` a no-op | NOT CAUGHT on the counted boot (no suspend there has another status); caught by `psi/test_csp.py` test_categories, test_totals (`tools/inject_run.py`, the guard's `if` made `if False`; test_kl0, test_csp_pmp, test_boot_route pass): the census's boot-process suspends then reach the printed body |

kl0_count, the full table (`--inject`, re-run 2026-12-26): **102
injections, 89 caught** (fifteenth: 88, 76). The 14 new ones (R07, iniPROC,
the route) are all caught on the counted boot except `route_guard_off`
(caught by test_csp, above). The other 88 keep caught / not caught as
before, none lost.
Not caught (13): the fifteenth milestone's 12 and `route_guard_off`.

### Owner questions (sixteenth milestone)

1. **crePROC's WCS read and page map.** Recommended: read the firmware
   variable at 4642 from syspsi's WCS image (a held word, not a guess),
   and model the page map only when a created process needs one. Until
   then, keep the iniPROC route for the first runs.
2. **R01 / R11 at a first run** (FINDING 12): iniPROC gives R01 0 and R11
   {1c, 400}; the harness keeps a0000020 and its HALT stub. Recommended:
   keep the hand values as OURS (kl0_count needs the stub to end a
   process), and record iniPROC's as the held reading.
3. **suspend_guard stays a Python guard** (it computes nothing; the
   census's boot process needs it). Recommended: keep it, and count it
   as a guard, not a model.
4. **The kernel's new by default** (FINDING 13). Recommended: keep it
   off outside the counted run until FINDING 13 is found, then switch it
   on with a scripted re-pin.

## Seventeenth milestone (2026-12-26)

### Owner decisions F6-34..F6-37 (2026-12-26, "do recommended" on the sixteenth milestone's questions)

F6-34. **crePROC's WCS read**: read the firmware variable at 4642 from
    syspsi's WCS image (a held word), and model the page map only when a
    created process needs one. Until then the iniPROC route stays for the
    first runs. Not started this milestone (open, "Next").
F6-35. **R01 / R11 at a first run (FINDING 12)**: the hand values stay
    OURS (a0000020, the HALT stub, which kl0_count needs to end a
    process); iniPROC's values (R01 0, R11 {1c, 400}) are the held
    reading, recorded in the iniPROC line's "differ" field.
F6-36. **suspend_guard stays a Python guard**, counted as a guard, not a
    model (it computes nothing; the census's boot processes need it). The
    Python-model count never included it: kl0_count counts calls through
    the model table (`Counted`), and the guard is called directly from
    kl0.py's dispatch (MEASURED by reading kl0.py, line 1350).
F6-37. **The kernel's new stays off until FINDING 13 is found, then is
    switched on with a scripted re-pin.** Done below: found, switched on,
    re-pinned by `tools/repin.py` (the pins it cannot read by hand, each
    explained in its test).

### FINDING 13 found: the harnesses lost sight of the windows (`kl0.announce_made`)

**Cause.** The machine ran the same with the kernel's new; what changed
was what the application harnesses could see. `disc.py`, `knov.py`,
`cil.py`, `kwic_esp.py`, `sum.py`, `utter.py`, `simpos_shell.py` and
`test_simpos_disk.py` hold a program's windows by wrapping
`kl0.new_instance` for the run (nothing on the machine lists a program's
instances; OURS harness plumbing). `Machine.class_new` called
`new_instance`; `Machine.kernel_new` computes the slot values with
`slot_values` and makes the object by blt 1e, so the wrapper never saw a
window and the reports read empty. MEASURED on DISC (`disc.py run`,
KERNEL_NEW on, before the fix): the same stop (`would suspend: no
process is ready`), 3,428,908 steps against 3,403,864 with class_new
(+25,044, the kernel's make/4 and fill/3), and `menus: []`,
`transcripts: []`; after the fix, the same steps and `menus` (1, 2, 0
items), `transcripts` (2, 11 lines), as with class_new.

**Fix (OURS).** blt 1e (`op_new_object`) hands the object it made to a
wrapper of `new_instance`, if one is installed (`announce_made`): the
wrapper's call of the real `new_instance` then returns that object, with
no slot computed again and nothing run on the machine. Without a
wrapper nothing happens. The object is the one set_slot/3 fills after,
so a harness reading its slots at the end sees the held stores.

**The census categories** (test_csp) moved for another reason, also not
the kernel's: 30 rows went from refused to step limit (19 'no slot', 7
'receiver a slot constant', 4 simpos) because a row that makes objects
takes more instructions under the kernel's new and the census stops a
row at 20,000. MEASURED: those 30 rows run again at 40,000 steps end the
same with the kernel's new and with class_new (30 of 30). The other 354
rows that differ between the two runs differ only in a variable's name
(`_G1013` / `_G1095`).

**Ruled out** (sixteenth milestone and here): a list stored in a slot (no
blt 2f trap under DISC; F6-22 refuses one, and none was refused); a
step-count-dependent behaviour (interrupt / idle timing): DISC, the
other 8 window tests and the counted boot stop at the same place with
the same outcome; a combined new/2: no test moved outcome once the
wrapper saw the objects.

**The kernel's new is kl0.py's default now** (`KERNEL_NEW = [True]`).
ref/psi3/kl0_check.py's workload, the held census, keeps class_new
(`workload()` switches it off for its run): make/4 and fill/3 are OURS
ESP, and their cells would join the held samples (OURS choice; the counted
run checks the kernel's new). MEASURED with it on: 27,638 instructions
of 99 kinds, 3,509 samples run, 3,469 equal, 40 STOP, all in
`simpos##kernel_new` fill/3 @22: its first clause's get_nil on a list
(the projection gives a list no KL0 word, so the S stage stops); its
get_nil on nil (40) and put_value_t (40) are equal. kl0_count's held
census and freeze-and-melt lines, which run whole methods on the held
words (not samples), do take the kernel's new (below). Owner question 2.
All 47 PSI test files pass.

**PSI test pins moved** (each explained in its test; the merges with the
application agents should take these values, or re-run
`tools/repin.py` on a tree that has both):

| Test | Pin | Before -> after | How |
|---|---|---|---|
| test_csp_impl test_impl_pins | `r['steps']` | 14,714,377 -> 14,714,753 (+376) | repin.py |
| test_csp_impl test_boot_stops_at_version | `BOOT_STEPS` | 16,610,364 -> 16,611,610 (+1,246) | by hand (a tuple) |
| test_csp_impl test_clear_and_init | `INIT_STEPS` | 49,082 -> 49,447 (+365) | by hand (a module constant) |
| test_csp_ipl test_ipl_pins | `r['ipl_steps']` | 1,843,419 -> 1,843,795 (+376) | repin.py |
| test_csp_pmp test_create8_completes | `r['steps']` | 5,488 -> 6,907 (+1,419; 236 new/2, 700 slots) | repin.py |
| test_csp test_totals | outcomes | refused 5,813 -> 5,783, step limit 30 -> 60 | by hand (a dict) |
| test_csp test_categories | categories | artefact 5,566 -> 5,570, files 132 -> 128 | by hand (a dict) |
| test_csp test_mixin_artefacts | supplied | (2,177, 2,144) -> (2,158, 2,125) | by hand (a tuple) |

No other PSI pin moved: the window tests' step pins, MENDELS's tape
(re-recorded: 251 exchanges, identical byte for byte) and the counted
boot (which already ran the kernel's new) are unchanged. kl0_count's two
lines outside the counted boot now run the kernel's new too, with the
same outcomes (`tools/repin.py --kl0-count`, which now also reads a pin
quoted with `"`): freeze and melt 321 -> 546 instructions (4,459 ->
5,575 held words, 467 -> 538 distinct); the held census 28,504 -> 31,258
instructions of 98 -> 99 kinds (196,250 -> 209,678 held words, 657 ->
711 distinct).

| Injection | What it breaks | Outcome (OBSERVED, `tools/inject_run.py`, 2026-12-26) |
|---|---|---|
| `f13_announce_off` (`tools/injections/kernel_new.json`) | `announce_made` never calls the wrapper (the sixteenth milestone's state, KERNEL_NEW on) | caught in all 9 window-test files run (43 tests): test_simpos_shell 21, test_cil 7, test_knov 5, test_utter 4, test_disc 2, test_kwic_esp 2, test_cal_esp, test_simpos_disk, test_sum 1 each (the windows' texts read empty again); the 9 files pass on the clean tree |

### get_vector_2 (pmi 32 GVCT2, `kl0_pu` 'vec_w'): the lockstep's stop, passed

GVCT2 (decode entry 032, start 0051; ACF 5, OS1F 4, ODSF 2, TDPF 1,
EMO2 12) gets the counted run's S-stage rule for the get_vector family
(`kl0_count.sstage`, ops 30-36), carried to the sample path as
unify_variable_t's was: MDR1 := A's dereferenced word, MAR1 := MAR2 :=
its cell, MDR2 := R02 (the heap top), TDAR from its tag (column 7 -
TDPF), entry | 4 when the tag is not EMO2. A register that holds {ref, a
cell} (unify_variable_t's new element) is followed one step to the cell's
word. Write mode only: a vector already there (read mode) is read, not
run, since the projection gives a vector no KL0 word.

- Census (`kl0_check --suite`): 39 of 39 held samples run, all equal, in
  the four arms: 0055 (entry | 4) takes TDAR into get_integer's bind
  rows, which write {12, R02} at A's cell (12 = GVCT2's EMO2, the vector
  tag the S stage tests) and push the trail below the boundary, as
  get_list's. MEASURED: R02 is not stepped by GVCT2 (the elements'
  unify_variable_t step it). Samples 3,313 -> 3,352, executed with a form
  10,149 -> 10,188.
- Lockstep `draw_box/7` 35/35 -> 36/36. The next cell, @5d, is an atom
  cell (tag 60, unify draw_line), which the workload does not sample:
  the stop now reads `STOP @5d: a cell that is not pmi / blt (not
  sampled)` (before, the report named the instruction after the gap,
  @5e UVART, as having no form, which was wrong).
- INFERENCE: the S-stage loads (as kl0_count's); the held words decide
  what they write.

| Injection | What it breaks | Outcome (OBSERVED, `--injections --check`) |
|---|---|---|
| `gvct2_form_off` | no form | caught: GVCT2, seq, total |
| `gvct2_mdr2_stale` | MDR2 not the heap top | caught: GVCT2, seq |
| `gvct2_row_entry` | the entry, not entry \| 4, for an unbound A | caught: GVCT2 (the lockstep compares registers only) |
| `gvct2_no_ref_deref` | a {ref, cell} register not followed | caught: seq (the census gives the variable as an opaque word) |
| `gvct2_tag_list` | the harness expects the list tag at A's cell | caught: GVCT2 |

kl0_check `--injections --check`: PASS, 104 injections (5 new), 93 caught. The 15 earlier injections
that break the S stage, the bind rows or the store (kl1_store,
start_low15, tgt_52c0, tgt_col_tdpf, tgt_none, mul_cnd1_off, uw_off,
uw_mdr1, uw_keep_tag, uw_new_mar1, gint_cnd1_off, gint_cnd1_borrow,
sderef_off, gint_bind_off, undf_as_ref) now move GVCT2 too (tgt_52c0
and gint_cnd1_off also the lockstep); none lost a pin (sixteenth: 99
injections, 88 caught).

kl0_count `--inject` (re-run 2026-12-26 on the kernel's new as default):
102 injections, 89 caught, the same 13 not caught as at the sixteenth
milestone (the fifteenth milestone's 12 and `route_guard_off`); none
lost.

### The Python models (642, unchanged)

(Corrected at the eighteenth milestone: the primitives below sum to 630, not
625, and the methods to 12, not 17; MEASURED by separate counters.)

The counted boot's 642 model calls (MEASURED, `kl0_count.run_simpos`,
`lock.models`): 625 are the display device's primitives,
`simpos##bitmap_display` glyph/6 330, line/8 118, has_glyph/3 91, fill/6
57, surface/2 23, get_size/3 4, default_font/4 4, save/7, restore/3,
load_font/5 1 each (psi/windev.py, the window M0-M8 frame buffer); 17
are file and library methods (standard_input_file end_of_input/1 4,
gett/2 3; directory retrieve/3 3, /4 1; library get_class_object/3 1).
syspsi's mnemonic table has no raster built-in (blt 100-1ff,
`asm/pu_sysinit.py --mnemonics`, MEASURED); that the PSI-III's display
is reached through the I/O built-ins (1a0-1af putBYTE ... getwTAG) or
physical words (PHYWRD / stPHWRD) is INFERENCE from those names, and
SIMPOS's own display class is not held. The 17 are SIMPOS methods with
INTERPOLATED Python bodies: end_of_input/1 and gett/2 read through the
OURS term reader's state (`input_terms`), retrieve/3, /4 resolve
pathnames over the world's aliases (TR-524, TR-056), get_class_object/3
looks the library up. Each could become stand-in ESP as suspend/2 did,
but the term reader and the path resolution are large and live in
files the application agents edit (standin/directory.esp,
standard_input_file.esp); not attempted. **So the brief's "Python-model
count reduced" is not met this milestone**; owner question 1 below.

### Owner questions (seventeenth milestone)

1. **The display device's primitives (625 of the 642 model calls).**
   Recommended: count `simpos##bitmap_display` as a device, apart from
   the Python models (as suspend_guard is a guard, F6-36): it stands for
   the PSI-III's bitmap display hardware, which no held routine draws
   through. The model count on the boot would then read 17 (files and
   library), with the device line beside it. The rival: route glyph /
   line / fill through the held I/O built-ins (putVCT / putSTR) to an
   OURS display device; no held source gives that protocol.
2. **kl0_check's held census keeps class_new** while kl0_count's held
   census runs the kernel's new. Recommended: keep both (kl0_check
   compares single instructions of held code against the model, and the
   kernel's OURS fill/3 meets a shape the projection cannot give; kl0_count
   runs whole methods, where the kernel's new is just more held words).
3. **The CSP census's step budget.** Under the kernel's new 30 census
   rows reach the 20,000-step limit before the refusal they reached
   before (the same refusal at 40,000, MEASURED); test_csp's mixin count
   drops 2,177 -> 2,158 for that reason only. Recommended: raise the
   census budget (`fep_machine(max_steps=...)`) to 40,000 in a later
   step, re-pinning test_csp once, so the census sees as far as before;
   accepted as re-pinned for now.

## Eighteenth milestone (2026-12-27)

### Owner decisions F6-38..F6-40 (2026-12-27, "do recommended" on the seventeenth milestone's questions)

F6-38. **The display device's primitives are a DEVICE's**: calls to
    `simpos##bitmap_display` are counted apart from the Python models, as
    suspend_guard is a guard (F6-36). DONE (`kl0_count.DEVICES`,
    `GUARDS`): the SIMPOS line reads `Python models N (device calls D,
    guard calls G)`. **The figures given with the question were wrong**:
    the seventeenth milestone's text says 625 and 17, but its own list of
    primitives (330 118 91 57 23 4 4 1 1 1) sums to 630 and its list of
    methods (4 3 3 1 1) to 12. MEASURED by the new counters: 630 device
    calls, 12 models. So the count after the split read 12, not 17.
F6-39. **kl0_check keeps class_new, kl0_count's held census runs the
    kernel's new.** Both kept; nothing to change.
F6-40. **fep_machine's step budget is 40,000** (it was 20,000). DONE:
    test_csp's five figures go back to what they were before the kernel's
    new (table below); test_espc's FEP censuses, which use the same
    budget, do not move.

### The atom cells and the rest of the clause (`kl0_check`, `kl0_pu`): lockstep 108 of 108

The workload samples the atom cells now (code cells of tag 60: get atom
A[n], operation 00-1f; unify atom 4c; put atom 80-9f). The instruction
word is {20, operation << 24 | the atom's number}, as kl0_count's loader
lays it. The 32 get entries of the decode table are one entry repeated,
and so are the 32 puts (the same nano-code and start: MEASURED), so each
is one kind here. The S-stage rules are kl0_count's, carried as GVCT2's
was, and so are those of the five other kinds the clause uses:

| Kind | Samples run | Held words (MEASURED) |
|---|---|---|
| get atom GATOM | 98 of 98 | an unbound A by get_integer's rows; an atom or an integer 0025 0018 (0019 fails); a stack vector 001a 001b, fails |
| unify atom UATOM, put atom PATOM | 40, 40 | 016c: the atom at R02, R02 + 1; 0805: A[n] := the atom |
| get_vector n GVCT (37) | 40 | 0044: the size word {0e, n} at R02; then {17, R02} at A's cell |
| unify_value_t, unify_local_value_t (43, 45) | 59, 23 | 01bf a bound A's word; an unbound heap cell: {ref, cell}, nothing bound; **an unbound local cell is globalised**: a new variable at R02, the local cell bound to it (01b9 01ba 01bd), the trail pushed below the boundary (01be) |
| unify_integer UINT (47) | 40 | 016d |
| get_list of two variables GRTRTL (2b) | 33 | 0074 0062 / 0064 0073 0075 0076; read mode (3 samples, a list there) 0070 0071: references to its two cells |

- Census: 3,725 of 3,725 samples equal (3,352 before); executed 24,884
  -> 28,941 (the 4,057 atom cells), 98 -> 101 kinds, with a form 10,188
  -> 14,530.
- **Lockstep: draw_box/7's clause runs to its return**, @39 to @a4, 108 of
  108 (36 of 36 before), in the four icon classes that have it (pinned:
  predicate_bottom_icon, predicate_top_icon, time_bottom_icon,
  time_top_icon; the last two have bound variables as operands, whose
  words the lockstep now gives as the census does).
- New check at the return: the term the held words built in the lockstep's
  memory is walked and compared with the term the model's variable is
  bound to (67 words: a list of six draw_line commands). Until now the
  lockstep compared registers only, so a wrong element went unseen
  (`gvct_size_plus1` moves `seq` by this check alone).
- Next stop: `proceed` (pmi f0) and the caller, i.e. a lockstep across
  clauses; kl0_count does that on its own state already.

| Injection | What it breaks | Outcome (OBSERVED, `--injections`) |
|---|---|---|
| `gatom_form_off` | no form for get atom | caught: GATOM, total |
| `patom_form_off` | none for put atom | caught: PATOM, total |
| `uatom_form_off` | none for unify atom | caught: UATOM, seq, total |
| `gvct_form_off` | none for get_vector n | caught: GVCT, seq, total |
| `uval_form_off` | none for unify_value_t | caught: UVALT, ULVALT, seq, total |
| `uint_form_off` | none for unify_integer | caught: UINT, seq, total |
| `grtrtl_form_off` | none for GRTRTL | caught: GRTRTL, seq, total |
| `atom_cells_off` | the atom cells not sampled | caught: GATOM, UATOM, PATOM, seq, total |
| `atom_tag_int` | the atom given tag 00 | caught: GATOM, UATOM, PATOM, seq |
| `atom_reg_x` | get atom's register from the x byte | caught: GATOM |
| `uatom_row_read` | the entry, not entry \| 4 (unify atom, integer) | caught: UINT, UATOM, seq |
| `uatom_mar_stale` | no heap top in MAR1 / MAR2 | caught: UINT, UATOM, seq |
| `gvct_size_plus1` | the size word one more | caught: GVCT, seq |
| `uval_row_unbound` | a bound word on the unbound row | caught: UVALT, ULVALT, seq |
| `uval_mode_read` | the read-mode entry | caught: UVALT, ULVALT, seq |
| `uint_tag_atom` | the integer given tag 01 | caught: UINT, seq |
| `grtrtl_mar2_stale` | no heap top in MAR2 | caught: GRTRTL, seq |
| `e18_uw_off` | CCF 1a at 0062 0064 01ba not a write | caught: GRTRTL, UVALT, ULVALT, seq |
| `e18_cnd1_off` | their CNDF 1 not decided | caught: GRTRTL, UVALT, ULVALT, seq |
| `e18_cnd1_borrow` | their carry read as a borrow | caught: GRTRTL, UVALT, ULVALT |
| `seq_bound_off` | the lockstep not given a bound variable's word | caught: seq |
| `built_check_off` | the built term not compared | caught: seq |

kl0_check `--injections --check`: **126 injections (22 new), 115 caught, none lost** (seventeenth:
104, 93). It runs four at a time now (about 6 minutes here; it was serial).

### crePROC runs to its end (decision F6-34; `kl0_chg.wcs_evaluate`, `sysinit_var`, `cre_first`)

**4642 reads a word of the WCS as data.** 4642 (JMPF 1, EM3 f) is
rassy's `load_jr` (HELD-SOURCE name): JR := (EM & 7ff0) | CNDF = 7ff1.
4643 and 4645 (JMPF 1, EM3 c, SC1F e, EM1 1b / 1a) read parts wcs3 and
wcs2 of the WCS word at JR + N (N = EM2 = 0) for the next word's DR, and go
on at the next word. INFERENCE; rassy's `base(goto(N), jr)` is then the
data word's address. Support, MEASURED:

- With that reading chgPROC's restore writes PCB words e8-ff into WCS
  7fe8-7fef (parts 2, 1, 0) and the next save reads e8-ef back from the same
  words, 8 of 8 (`chgPROC with the WCS as data`, pinned). This is also
  what r5's index N = 8..f is (JR is 7fe0 there). The boot's chgPROC keeps
  r5 as it is (decision F6-31): owner question 1.
- The same reading runs sysinit's words without a gap.

**The value is not the image's.** WCS 7ff1 in syspsi's image is filler
(DBGF alone, as all of 7fe0-7ffb): the variable is written at
initialisation. Its writer is held: sysinit 5092-509c. Run here on the held
words (MEASURED): for a memory of 65 pages or more it stores 10400 in parts
3 2, for less, pages << 10 | 3ff; parts 1 0 get pages << 10. So crePROC reads
10400 whatever the size the console gave (DERIVED; the page count in the
harness, 1000, is OURS). What crePROC does with it agrees: it refuses an
area whose half is over the value less 401, which is ffff, the most the
16-bit map word can hold; the filler would allow 7ffffbff. This departs from
F6-34's letter ("from syspsi's WCS image"): owner question 2.

**crePROC N, Code, Vector** (blt 98, 1889 -> 4630), on a PCB in the held
free image (MEASURED, 638-693 microcycles, 158-164 distinct words, no
write outside the PCB):

- Vector (tag 17) must have exactly 8 elements (else exception code 2,
  argument 3, at 4725), one for each area. An element is even and within
  the limit above, or -1, an area with no map; areas 2, 4 and 6 (the
  global, local and trail stacks: R02, R1d, R1f) may not be -1. The unit
  is not decided.
- It writes the map words e8+i, f0+i, f8+i := 1, ffff, half the element
  (0, 0, -1 for a -1), then the same 42 words iniPROC writes, and word 0 :=
  20000000. **So bit 29, "the process is made", is crePROC's** (INFERENCE
  until now). Words 1 and 2 := 2 and 3ffffff ([31], [32]).
- It counts pages in WCS 7ff0 (parts 3 2 down by one an area, parts 1 0 up
  by one). Its start value is not known: the image's filler is left there
  (OURS). MEASURED with eight start values: no PCB word depends on it;
  with 8 or 9 pages left the words go on to 7b41, not followed.

**At the boot's five first runs** the held crePROC now makes the PCB from
the free image and iniPROC runs on it (before, a PCB of zeros with bit 29
set by hand). Pinned (`kl0_count --check`):

    crePROC at first runs: 5, 3465 held words, 158 distinct; the PCB made by the held words (word 0 bit 29) 5 of 5; iniPROC on it writes the same words 210 of 210; map words e8-ef 1 f0-f7 ffff f8-ff 400

The vector is OURS (eight areas of 800), and the three registers. The
iniPROC line does not move (27 equal, 2 differ, 6 held only), nor does the
boot. The PCB's map words come from the held words; the memory
translation they describe is still not modelled (one memory a process,
OURS).

### retrieve/3, retrieve/4 and end_of_input/1 no longer Python models (`kl0.ESP_ROUTE`, `standin/directory.esp`, `standin/standard_input_file.esp`): 12 -> 4

No held routine exists for these methods. Their bodies are now OURS ESP in
the stand-ins, as suspend/2's dispatcher is (owner, 2026-12-26):

- `directory.esp`: retrieve/3 and /4, with the resolution kl0.py's
  directory_retrieve documents (`>` from the root; `Alias:Rest` in the
  world's aliases, then the system's; the world's default; the latest
  version, or `.N`).
- `standard_input_file.esp`: end_of_input/1. gett/2 (still Python) leaves
  in a slot how many terms it has not given; after a gett/2 the stream is
  at its end when that is 0, otherwise when every character is read. OURS:
  operators added to a pool after the last gett/2 do not change the answer.
- kl0.py keeps two guards that compute nothing and refuse what the models
  refused (`retrieve_guard`, `end_guard`; counted as guards). EUODHILOS's
  harness changes the Python walk of the tree (names ending in `..`), so a
  machine it marked keeps the Python model.
- MEASURED: 1,538 lookups (every path of the mounted tree, aliases,
  versions, defaults, malformed names) give the same answer by both
  routes but for 10, all an alias defined by itself, which the Python
  refused (`nested over 8 deep`) and the ESP fails on (OURS).

**What the boot now runs on the held words** (`kl0_count --check`):

| | Before | After |
|---|---|---|
| Python models | 12 (642 with the device) | **4** (gett/2 3, library get_class_object/3 1) |
| device / guard calls | 630 / 7 | 630 / 15 |
| instructions, kinds | 71,580, 105 | 74,017, 106 |
| held words, distinct | 336,876, 986 | 352,335, 1,097 |
| combined steps | 1,291 | 1,283 |
| quiet at, stop | 30,729, the same | 32,394, the same |

Stores refused 0, every clause 1, as before. Two readings were needed:

- **search_character** (blt 5c schCHA, entry 15c, 2d8c) loads nothing in
  the S stage (every routing field 0, as inhbINT's); its words fetch the
  second cell by R04 and the four operands themselves. INFERENCE.
- **MCF EM1 11** (`-- lc` and set_alf in one word, ref/pu's reading of
  rassy) for every syspsi word: EQSTR's 279a, reached by strings of three
  characters or more.

**FINDING 14: a frozen list and get_list.** The held GLIST (2a) fails on a
frozen list (002c 0038, then the failure); kl0.py's get_list takes it as a
list. MEASURED on the boot: the first form of the ESP read the world's
frozen alias list without melt/2, ran in kl0.py and stopped in kl0_count
(injection `retrieve_no_melt`). The stand-in melts, as define/3 did;
kl0.py is not changed (owner question 3).

**Left in Python (4 calls):** gett/2 is a term reader (an operator
grammar, psi/esp_reader.py, shared by MENDELS, KWIC, CAL and others), and
get_class_object/3 looks a name up in the table of loaded classes, which
only the host has. Owner question 4.

**PSI test pins moved:**

| Test | Pin | Before -> after | Why |
|---|---|---|---|
| test_csp test_totals | outcomes | refused 5,783 -> 5,813, step limit 60 -> 30 | F6-40 |
| test_csp test_categories | categories | artefact 5,570 -> 5,566, files 128 -> 132 | F6-40 |
| test_csp test_mixin_artefacts | supplied | (2,158, 2,125) -> (2,177, 2,144) | F6-40 |
| test_csp_impl test_boot_stops_at_version | `BOOT_STEPS` | 16,611,610 -> 16,613,100 (+1,490) | retrieve as ESP, the same stop |
| test_csp_pmp test_create8_completes | `r['steps']` | 6,907 -> 7,896 (+989) | the same |

All were re-pinned by hand: test_csp's are dicts and a tuple,
`BOOT_STEPS` a module constant, and create8's is one line. No window
test's pin or outcome moved. New: `psi/test_esp_route.py` (4 tests: the
two routes compared, versions, refusals, the end of input; 9 injections,
all caught, `tools/injections/esp_route.json`). It holds the case the first run
of test_cil found: the tree also holds `table_file` nodes, which did
not answer is_directory/1 (`psi/table_file.py` does now, OURS).

| Injection (`kl0_count --inject`) | What it breaks | Outcome (OBSERVED 2026-12-27) |
|---|---|---|
| `cre_wcs_off` | the WCS not read as data (the state before) | caught: Gap 4642 at the first switch (3,447 instructions); census lines |
| `cre_free_off` | the PCB not in the free image | caught: exception 682c code 2 at the first switch |
| `cre_first_off` | iniPROC on a PCB made by hand (the state before) | caught: the crePROC line reads 0 (the boot does not move) |
| `cre_7ff1_image` | 7ff1 the image's filler | caught: an area of 20000 is taken (census); the boot does not move |
| `cre_jr_plain` | JR without CNDF (7ff0) | caught: sysinit's words write 7ff0 (error) |
| `schcha_off` | no S stage for schCHA | caught: Gap at directory @79 (3,549) |
| `rule:lc_alf` | MCF EM1 11 not read | caught: Gap 279a in EQSTR (5,878) |
| `retrieve_no_melt` | the world's alias list read frozen | caught: Diff, the held GLIST fails (3,596), FINDING 14 |
| `esp_route_off` | the Python models again | caught: models 12, 71,589 instructions |
| `end_never` | end_of_input/1 false after gett/2 | caught: models 5, 74,023 instructions |
| `retrieve_oldest` | the oldest version wins | NOT CAUGHT on the boot (one version a file); caught by test_esp_route |

kl0_count, the full table: **113 injections (11 new), 100 caught**
(seventeenth: 102, 89). None lost; `rule:ALU_CONST_EM2_SHARED_WORDS` is
caught now, by the longer boot. Not caught (13): the fifteenth milestone's
other 11, `route_guard_off` and `retrieve_oldest` (each caught by a PSI test).

The MENDELS tape re-recorded (`tools/mendels_retape.py`): 251 exchanges,
identical byte for byte.

The PSI test files (47 and the new one) pass. In this cloud container, about
ten times slower than the machine the limits were set on, three of them
(test_cil, test_gog_esp, test_kwic_esp) needed their wall-clock LIMIT
raised for the run; the files' limits are not changed. MEASURED on GOG's
session: 154 s with the ESP routes, 157 s without, 11,899,163 steps against
11,881,041, the same end.

### Owner questions (eighteenth milestone)

1. **r5 as reads of WCS 7fe8-7fef.** The round trip above supports it.
   Recommended: take it for the boot's chgPROC too (it replaces r5 and
   the eight identical `wcs2` words of the census's save line), revising
   F6-31.
2. **WCS 7ff1's value.** Recommended: sysinit's 10400, as done, not the
   image's filler (8000000000000000), which F6-34's wording names.
3. **FINDING 14.** Recommended: make kl0.py's get_list (2a, 2b, 3b, 3c)
   fail on a frozen list as the held words do, in a step of its own: a
   stand-in or an app that relies on it would show, and pins may move.
4. **The last four model calls.** Recommended: get_class_object/3 as a
   host service, counted with the guards (it stands for the loader's
   table), and gett/2 as OURS ESP in a milestone of its own, checked
   against esp_reader.py over every file the apps read. The rival: leave
   both as models.

### Owner decisions F6-41..F6-44 (2026-12-27, the standing answer "do recommended")

F6-41. r5 is read as WCS 7fe8-7fef at the boot's chgPROC too, revising F6-31.
    Not made yet.
F6-42. WCS 7ff1 is sysinit's 10400. As done.
F6-43. kl0.py's get_list (2a, 2b, 3b, 3c) is to fail on a frozen list
    (FINDING 14), in a step of its own; `ref/psinative` with it. Not made yet.
    On cloud/integrate-3 the older F6-46, ported beside it, refuses the frozen
    list there instead of failing, in both engines: a list pattern no longer
    takes it. Whether the stop then becomes the silent failure is open.
F6-44. get_class_object/3 is a host service, counted with the guards, and
    gett/2 becomes OURS ESP in a milestone of its own. Not made yet.

## The Bluespec PU (G4, 2026-12-27)

`bsv/Psi3Pu.bsv` runs the held syspsi words in Bluesim, and `kl0_bsv.py`
compares it with this directory's PU word by word. Structure, sources and
unknowns: `../../docs/psi3_hw_spec.md`. Nothing here was changed:
`kl0_bsv.py` wraps `PU.run` and `KL0PU.step` in its own process.

    bsv/run_psi3_lockstep.sh check synth sweep simpos held rest    (in run_tests.sh, about 1.5 min)
    python3 ref/psi3/kl0_bsv_inject.py --jobs 4              the injections (about 20 min, not in run_tests.sh)

**What is compared.** The harness pokes state only between two KL0
instructions: the S stage's set-up, and what psi/kl0.py's side wrote to
registers and memory. Then the PU gets an entry address and sequences itself
to the end of the instruction. Each word's record is compared: the reads,
every register and memory write, COND, TDAR, MCF, flags, the ALF latch, the
micro stack, special registers, the trail buffer's depth, the next
microaddress. The cycle count is pinned.

| Job | Harness | Instructions | Words, all equal | Distinct |
|---|---|---|---|---|
| check | `kl0_check`'s census, each arm | 4,775 (3,636 samples of 3,636) | 13,984 | 147 |
| synth | its SYNTHETIC sweep and int -> single | 1,142 | 21,843 | 179 |
| simpos | `kl0_count`'s counted boot, whole, with chgPROC and iniPROC | 77,865 | 374,359 | 1,462 |
| held | `kl0_count`'s held census | 31,433 | 211,549 | 721 |
| sweep | every non-zero syspsi word, from synthetic states (OURS), as itself and as a chgPROC word, up to six words on | 48,821 | 198,119 | 23,106 |
| rest | the two whole predicates, freeze / melt, search_string_difference, `kl0_chg`'s census | 2,761 | 23,758 | 1,165 |

(These are `cloud/integrate-3`'s, 2026-12-27, with F6-45 to F6-47 and F6 eighteenth's samples,
the stand-ins of the applications and gap G1's cut of a primary; the branch alone had 4,139, 72,875 and
198,716 in the first rows.) Two things came with F6 eighteenth. MCF EM1 11,
"-- lc" and set_alf in one word (279a, EQSTR), was missing in the Bluespec and
is in `Psi3Phase2.bsv` now (injection lc_alf_no_lc). **crePROC is not in this
lockstep**: its words read and write the control store as data, which the
Bluespec PU's store does not do. They run on ref/psi3 alone and are counted and
pinned (3,476 words in simpos, 7,379 in rest, sysinit's few included); then the
bench is given every register again. Open: a data port on `Psi3Pu.bsv`'s store.

Stops agree too, by address and reason: 374 in the runs (the exception entries
682c and 682d, the fail word) and 17,389 in the sweep. In the sweep another
686 are ref/psi3's alone (a Python error on a synthetic state, memory never
written): the bench halts there, and the words before are compared. Instructions here count every start of the PU, so
simpos has more than `kl0_count`'s 75,738: the combined methods' cells (OURS)
and the process switches are in it.

**One rule set.** The Bluespec has `kl0_count`'s readings, taken at every word;
the word-scoped ones of `kl0_pu` agree with them on every sample but for a
marker (CCF 0f, words 1138 and 1143; the bench's MODE bit 0). chgPROC's
readings r1-r8 are on only while a chgPROC or iniPROC cell runs (MODE bit 1),
as in `kl0_chg.py`.

**FINDING G4-1** (spec section 3): `kl0_count.install_rules` reads a JMPF 9
call whose target ends in f as load_jr. Word 2212 runs 28 times in the freeze and
melt job, never with COND true, so no result changed. The comparison drops ref's jr
write there and pins the count.

**FINDING G4-2**: a special register written through DSTF e is not the one DR
reads back, but for jr and 18-1f. `pu.SPECIAL_REGS` and `SREG_READ_NAMES` give
the two sides different names (`sreg22` and `istr`). The boot is not touched:
chgPROC's restore writes 08, 09 and 22, always with 0. The Bluespec has one
register a number; the sweep ends a run after such a write.

**Not covered.** The S stage, D, A, R and the caches are not in Bluespec
(spec section 7). A reading that both sides share is not tested by the
lockstep: it checks the Bluespec against this directory, and this directory
against psi/kl0.py.

**Injections, OBSERVED 2026-12-27** (`kl0_bsv_inject.py`, a private copy of the
Bluespec each; per injection the jobs that fail and the first word that does
are in its OBSERVED table). 46 of 47 are caught: phase 1 (8), the ALU, MCF and
CCF (14), the sequencer (14), the trail buffer (3 of 4), the fetch, the
registers and the timing (7). Worth knowing:

- Nine are caught by the sweep and by none of check, synth and rest:
  lc_alf_no_lc, cnd4_off, cnd5_value_only, const_em1_when_free, dbgf_stop, deref_ref_other,
  load_over_step_off, shl_low5, wmode_off. No run at all, the boot and the
  held census included, tells CNDF 5 on tag and value from CNDF 5 on the value
  alone (cnd5_value_only), or reaches 0452 / 0456 (dbgf_stop).
- Two only the long runs catch: chg_r8_off (the boot) and trb_oldest (the
  boot and the held census).
- pipe_jump_bubble (a word every second cycle) and g41_as_ref (G4-1 read as
  ref/psi3 reads it) leave every word equal: the pinned cycles and the pinned
  declared count catch them.
- trb_hold_off is gone with what it broke (2026-12-29): the trail buffer
  holds addresses only, so there is no old word to bypass. Its replacement
  trb_reset_gundf (undo's reset word always gundf) is caught by the held
  census (30 PUs) and the boot, at 08c7.

## The cut of a primary on the held words (gap G1, 2026-12-27)

`kl0.METHOD_CUT` now holds 'primary': a cut in a primary goes back to the
send (`psi/readme/gog_esp.md` "The cut of a primary"). What the held words add:

- HELD, run: d3 (0c3c-0c49) cuts to the choice point the environment saved at
  its allocate. So with d0-d6 a predicate cuts its own alternatives only;
  dc / dd / de cut to the barrier in A_arity, which the send wrote.
- MEASURED (`psi/method_cuts.py`): in the
  eleven held packages no primary has a d0-d6 at all, and dc / dd / de are in
  primaries only (8,005).
- FINDING, `psi/espc.py` (OURS): it writes d0-d6 after the neck in a primary
  too (432 of d0 / d1 / d3 / d4 in the stand-ins). kl0.py gives the right answer for them; the
  held words would cut locally. `kl0_count.given_cut` therefore runs such a
  cell as the held compiler's (dc / dd / de, the barrier in A_arity). Without
  it the run stops in Diff at `simpos##boot_process @86` (d3), OBSERVED.
  espc writing dd / de itself (A_arity kept in a Y register) is open.
- The harness's own call step gave a combined method's part the youngest
  choice point as its barrier; it now gives the one kl0.py gives.
- The runs: the recreated SIMPOS 72,424 instructions (71,580), 340,624 held
  words, 993 distinct (986), quiet at 30,744 and 72,424, no Diff. The held
  census as before but csp_mm_reg/3 (success -> failure), Diff 5, Gap 3.
  kl0_check: 11 executed fewer, the same row.
- FOUND ON THE WAY: `kl0_count.py --check` crashed on cloud/integrate-1,
  since HELIC-II's `method_cut` had given enter_pred/1 a second argument the
  harness's wrapper did not take. The argument went with the switch.

## The stricter held words: a7a0's branch, reviewed and ported (2026-12-20; ported 2026-12-27)

A second "thirteenth" agent (worktree a7a0, 11 commits on 3831df68, branch
`cloud/base-a7a0`) worked beside the thirteenth milestone above and was
never merged. Its decisions were numbered F6-25 to F6-28, numbers master
later gave to other decisions (the kernel's new, the process switch, F6-11's
sign, suspend/2's route); they are **F6-45 to F6-48** here. (They were ported as F6-38 to F6-41,
and renumbered at cloud/integrate-3: the eighteenth milestone had meanwhile
taken those numbers.) Reviewed
2026-12-27: none of its changes was on master and no later owner decision
contradicts one, so all were ported and every pin re-measured on master
aed53cfe (after the seventeenth milestone). No text of the owner's answer
other than a7a0's own record of it ("Do recommended", 2026-12-20) is in the
repository.

Decisions F6-45 to F6-48 (docs/pu_fast_plan.md): the four cases where the
held words were stricter than kl0.py. Every refusal below was run on the held
words (`kl0_count.py --check`, "freeze and melt" cases 15-29, and ICOT's
switches), except where it says so.

| Decision | Held words (run) | kl0.py now | State |
|---|---|---|---|
| F6-45 melt of a list or stack vector not frozen | 21ea-21ee to 682c, code 2 | refused, illegal_input | done |
| F6-46 a frozen list read as a list | GLIST, GVALT, EQ, LIST? fail; JNLST and SWT do not take the list target: 485 JNLST, 27 SWT at the start of ICOT's predicates | pattern, switch, unify, == stop (`frozen list`); list/1 fails | done |
| F6-47 an unbound variable stored | stSLOT, stFRST, stSCND, stVelm to 682c, code 2; stsubVC to 682d | refused | done |
| F6-47 freeze of an unbound variable | 202f gives {1d, A}, a slot and a heap vector take it, melt gives a new variable | the same (FrozenVar); before, the variable itself | done (a fault of ours) |
| F6-47 a stack vector stored | stSLOT, stFRST the same trap | stored, as before | **stopped: held text does it, under the owner's reading of the cut (FINDING 2)** |
| F6-48 a heap vector against a vector pattern | GVCT fails | matches, as before | **open** |

### What ran (MEASURED on this tree, 2026-12-27)

| Run | Before (master aed53cfe) | Now |
|---|---|---|
| the held census, 530 methods | 433 of 522 end alike with nothing stepped over; 192 stores of an unbound variable taken from the model | **522 of 522; 0 stores taken from the model**; the 5 Diff (FINDING 2 of the twelfth milestone) and 3 Gap rows stay |
| our recreated SIMPOS's boot | 71,580 instructions, 336,876 held words | 72,168 and 338,526, the same stop, 0 stores refused, Python models 642; post_queue's cell has one element more |
| `kl0_check --suite` | 24,884 cells, 10,188 with a form | 24,528 and 10,098; every sample equal |
| the CSP census (kl0.py alone, 11,225 rows; compared row by row, variable numbers apart) | success 3950, failure 1399, refused 5783, exception 33, step limit 60 | 993 rows changed, every one now the store of an unbound variable: 3101, 1394, 5645, 1025, 60 |

On cloud/integrate-3 (2026-12-27, beside the eighteenth milestone, the cut of
a primary and integrate-1's and -2's stand-ins) the same differences: the held
census 433 -> 522 of 522 and 192 -> 0 stores (exception 102, failure 13, refused
161, success 245; 30,889 instructions, 208,417 held words, 703 distinct); the
boot 75,738 -> 76,326 instructions (+588, as above) and 361,346 held words
(76,513 and 363,418 with PAPYRUS's window sweeps in the coordinator); the
CSP census 990 rows of 11,680 (3342, 1478, 5802, 1026, 32); `kl0_check` 28,929 ->
28,462 cells, 14,324 with a form. Three stand-ins and programs written since
met the refusals and were changed: `list_index.esp` (melts what it froze,
the marked vector; a list its caller froze is kept as it is), FORMULA's
`to_slot` (stack vectors too) and ASTRON's `or_of/2` (a needless melt).

On a7a0's own tree (2026-12-20) each of the 993 was checked to be the
census's own argument, by identity; the six packages' census (530), the FEP
census (1,691) and the same with recipes changed 89, 314 and 334 rows, the
census's own argument in 89, 314 and 326; 2 a size our pmacs_window did not
get from an unset slot; 6 have a pathname now and stop at the file system.
psi/test_kl0.py's pins of those censuses hold here unchanged.

### FINDINGS

1. **Two faults of ours that kl0.py's copying hid, fixed.** (a) post_queue
   melted whatever it gave back, also what the caller had frozen itself;
   GRAPE freezes its messages and melts what it takes out (msgport.grape:
   30-36), so it melted twice. A cell now says whose freezing it is. (b)
   `get_slot/3` and `set_slot/3` as sends went through the Python models'
   helper, which melts and freezes; they now act on the slot's own word, as
   blt 27 and 2f do. GRAPE melts after get_slot/3 (ctl.grape:73-74).
2. **CAL stores a stack vector in a slot only because a cut in a primary is
   local to it** (the owner's decision 8, psi/readme/gog_esp.md). trnode.esp:20
   `:name_and_id(Node,Vector,Name,Name):-!, vector_element(Vector,0,Name)`
   takes the name "root" out of {"root"} and cuts. as_tree_node's create/4
   then fails on purpose (astrnd.esp:22), and the run backs into the
   INHERITED primary, astrnd.esp's name_and_id/4, which gives the vector
   itself; astrnd.esp:70 and gritem.esp:31 store it (12 stores in the start
   route). MEASURED, with a cut that prunes the other classes' primaries
   (TH p.244 `method_cut`; patched at run time, nothing committed): CAL
   stores NO stack vector and its start route prints the same; CAL's text
   compares those slots as strings (ctree.esp:522, gritem.esp:83). Three
   things cannot hold together: the held words' trap, CAL's text, the local
   cut. The same patch moves GOG: after [yes], select(start)'s `fail` goes
   back to its select_input/2 and waits for a click, where gog_esp.md says
   it was meant to go (its `repeat`), and no new game starts. An
   owner question; kl0.py unchanged.
   Since gap G1 (2026-12-27, `kl0.METHOD_CUT`) a primary's cut goes back to
   the send, the cut this finding tried by a patch: refusing a stack vector
   too is now possible as far as CAL goes. Not tried on cloud/integrate-3.
3. **freeze/2 of an unbound variable was wrong in kl0.py.** PRINTED,
   program-e.tex:1913: "If the data is a undefined variable, stack vector,
   or list, it is converted to a special format on the heap"; the held words
   do it (202f). kl0.py gave the variable back, so with F6-47 it refused
   what ICOT's code does: scsi_low_if reset/2 makes a result variable, and
   scsi_communicator @242-243 freezes and stores it. Now a frozen term;
   pimscsi##scsi reset/1 runs in lockstep past the store. With it **no held
   class was seen to store an unbound variable of its own** (the four
   censuses). CIL's position_parser (ds_fep.esp:1716-1725) stored one our
   search_table stand-in had left unbound; get_table/3 now gives nil there
   (OURS).
4. **Heap vector against a vector pattern: nothing held decides.** In the
   held compiled code (32,901 predicates): 19,882 slot reads, none met by a
   vector or list pattern before a melt (the values go to heap_vector/2, 11
   calls, or melt, 9); 69 vector elements met by a vector pattern, none from
   a vector the predicate shows to be a heap vector; 13 predicates name a
   heap_vector test and a vector pattern on one register, 12 of them after
   the register was written again, the last (csp_spy_manager csspy/6) size 3
   against size 2 (the scan's first version had hits; each was a register
   written again, and the scan was tightened). All of it agrees with the held words and none of it needs
   them. (Static scan, following registers within a clause.)
5. **Programs that match a heap vector today** (would change under F6-48):
   Utter (tour), PAPYRUS (cc_main, cc_trans, system_filter), SUM
   (cogito_v32), and our editor_command_interpreter (Pmacs, MENDELS, the
   live runs). Those of Utter and PAPYRUS are all made by kl0.py's dynamic clauses** (`copy_fresh(..., heap=True)`): ICOT's
   compiled tour classes take facts apart by pattern. A compiled clause would
   build a stack vector, so this copy is probably wrong (INFERENCE), and
   kl0.py cannot follow the held words on F6-48 before it is changed. Not
   changed here.
6. **Open beside the decisions**: melt of an unbound variable traps on the
   held words, kl0.py gives a new one; a frozen VECTOR read by first, second
   or vector_element traps and by a pattern fails, kl0.py reads it
   (`simpos##set` and `simpos##list` compare two by ==/unify in EUODHILOS,
   Utter and KNOV, where the held EQ fails); heap_vector/2 on a frozen vector
   succeeds on the held words with a size that is not the vector's;
   set_location_element has no run (FRSTloc's S stage), so an unbound
   variable is still stored there; the code 682d puts in W16 is not read;
   the 737 calls of Python models in the boot are not checked for a frozen
   list handed to one.

7. **DISC stores an unbound variable, one goal before its known stop**
   (found at the port, 2026-12-27; a7a0's tree had no such route). On route
   `syntax` (psi/readme/disc.md) the held sentence.esp's sen_set/10 leaves
   both the paragraph number and BN unbound after two empty lines; its last
   clause then files the sentence under that unbound number, which our
   list_index keeps as the entry's key, and next runs `BN2 is BN + 1`. On
   master the add trapped (illegal_input); now the store traps, the same
   exception, one goal earlier. It is held text that does it, but on a run
   that could not go on under either reading, so it is not evidence against
   F6-47 (INFERENCE); route `syntax_repair` is unchanged. Only our
   list_index's layout (INTERPOLATED, the key at element 2 as KPPOOL.ESP
   reads it) makes the key reach a heap vector.

### Injections, OBSERVED (all re-run on this tree, 2026-12-27)

`tools/inject_run.py tools/injections/kl0_held_stricter.json`
(psi/test_kl0.py HeldStricter and SlotListSharing), 11 of 11 caught:

| Injection | Fails |
|---|---|
| melt_copies, melt_stack_vector_copied | test_melt_not_frozen |
| frozen_list_read | test_frozen_list_read, test_queue_keeps_the_callers_freezing |
| frozen_list_eq, frozen_list_unify | test_frozen_list_read |
| unbound_stored | test_unbound_stored, test_unbound_not_made_a_list |
| freeze_gives_the_variable | test_unbound_frozen_is_stored |
| queue_melts_the_callers, queue_all_melted | test_queue_keeps_the_callers_freezing |
| slot_sends_by_the_model | test_slot_sends_are_the_slot |
| stack_vector_refused (the decision's stopped half) | test_stack_vector_still_stored |

`kl0_check --injections --check`: 104 injections, 93 caught, the counts of
master aed53cfe. Six sets lose blt 46 SUBcnst (leave_off, sderef_off,
undf_as_ref, model_trap_off, model_refuses_unbound, illegal_input_code_6),
whose five trapping samples are gone; each is still caught.

`kl0_count --inject`: **105 injections, 92 caught** (master: 102, 89), the
same 13 not caught as at the seventeenth milestone, none lost. The three new
ones put kl0.py's old behaviour back: kl0_unbound_stored and kl0_frozen_read
are caught on held code (the census; ICOT's switches) and on our cells,
kl0_melt_copies on our cells only (cases 15 and 16: no held run melts what
is not frozen).

Spec files: 24 more injections, those that plant in a stand-in the port
changed (cal_esp, fuzclust, live_memory, papyrus, pmacs_features,
pmacs_program, simpos_tools, tutorial_t7, whiteboard), DISC's two that
name test_held_stop, kl0_if_list_get_vector_1 and kl0_slot_lists: all
caught, as documented. kl0_if_list_get_vector_1's two sets now name
test_repair_sancho and test_repair_halt, tests newer than the spec (master
fails the same set).

## INFERENCE list

- (eighteenth) The S-stage loads of the atom cells, GVCT, UVALT, ULVALT,
  UINT and GRTRTL (kl0_count's rules carried); schCHA's empty S stage; MCF
  EM1 11 on syspsi; a JMPF 1 word with EM3 c and SC1F e as a read of the
  WCS word at JR + N. DERIVED: WCS 7ff1 = 10400 (sysinit's held words run).
  OURS: the page count, crePROC's vector, operand registers and 7ff0's
  start; the ESP bodies of retrieve/3, /4 and end_of_input/1.
- (seventeenth) get_vector_2's S-stage loads (kl0_count's rule carried),
  and the one-step follow of a {ref, cell} register. OURS: blt 1e's
  object handed to a harness's wrapper (`kl0.announce_made`); kl0_check's
  held census on class_new.
- (sixteenth) The stand-in's dispatcher, `kernel_dispatch/1` (OURS, run
  by an after demon of suspend/2): the first ready process in the queue.
  SIMPOS's own is not held (TM-100 Fig. 3.4). The pair blt 9a / 9b for
  the idle wait (the held alowINT's mask count).
- (sixteenth) R07 := the saved R0e at a switch (decision F6-33), and r5
  (decision F6-31).

- Packing and field reading: the KL1 table's 56-bit nano-code and
  `setup.NANO` (Fig. 3-22 right-aligned), carried to sysidat. The 496
  equal entries make the packing a measurement; the field meanings are
  KL1's.
- 0x1a0-0x1af against 0x400-0x40f: two variants of the I/O built-ins.
  Which one a machine loads is not stated.
- sysinit 5280 / 52c0 are KL0 tag tables (svct columns); 5280 is the
  one the S stage reads (MEASURED, second milestone).
- The twin readings carried to the multiply and divide words
  (`kl0_pu.KL0_WORDS`), the fail / exception exits (`LEAVE`), the
  get_integer / multiply_constant / divide_constant forms.
- The nano-twin forms (put_value_t, put_integer, add, subtract). The
  S-stage COND of add / subtract (KL1's ODPF3_XY_COND) and of
  add/subtract_constant.
- put_integer's sign extension (as `psi/kl0.py`).
- The KL0 tag numbers used by the projection: int 0, atom 1 (anchors of
  layers/KL0.md 2). They are consistent with PINT's EMO2 0 and ADD's
  result stamp (1121 TGIF 2 EM1 0).
- ref/pu's generic field rules on syspsi words (DSTF 9/a/b, AS1F 4,
  ALF, TGIF 2, CNDF 7 EM1 09, CNDF 9, the conditional end). They are
  discriminated on KL0 by the injections above, where they move a pin.
- Fourth milestone: CCF 1a as a write of MDR2 at the old MAR1, and
  carry at 0012 / 0014 (word-scoped); the KL0 tags gundf 4, lundf 5, ref
  6, hook 7 (kl0_tag's pairing with GINT's column 6); get_integer's and
  get_nil's unbound set-up (KL1's ODPF 4 / ODPF 0 rules); nil = atom 0;
  the not-integer start of xy_imm and x_c8 (COND false). OURS: the
  dereference stand-in, cell and trail addresses, the boundary arms.
- Fifth milestone: a register holds a variable as {ref 6, its cell}
  (read from 0811 / 0812 / 0c00 / 0c14, not run); a non-variable is no
  variable tag at 0454; get_list's form (get_nil's ODPF 0 rule), the list
  tag 2, 0034's carry and 002a / 0032's unify_write (word-scoped); DFF as
  the count of A registers written; the name `illegal_input` for W16 2,
  and the trap for blt 44 / 47 and bound non-numbers. OURS: R02 as the
  heap top, and its value.
- Sixth milestone: 002c's ALU on the MDR2 before the word (MEASURED on
  image 2, carried to syspsi); get_list's S-stage MDR2 := R(10 | EMO1)
  (enqueue_goal_external's form, nano-scoped); 002c's carry; a bound
  variable's register word {ref, cell}; get_variable_p's form and R10 as
  the environment register; DBGF as breakpoint / GEVC with 0452 / 0456's
  data path run. OURS: Y_OFFSET 0, ENV_BASE, the split boundaries'
  values.
- Seventh milestone: R10 as the environment register and Y_OFFSET 0 are
  now MEASURED (allocate run). INFERENCE: allocate's S stage (MAR2 := R10
  by KL1's pop rule) and its MDR1 (OURS value, the continuation by the
  tsv row); 0460's flag (ref/pu's SUSPF) run either way; f4 / f5's
  nano-twin form (add's ODPF 3 rule, two integers); blt 66's float-by-
  value reading, carried to f4 / f5 by the measured word identity; the
  code area below the variable cells (get_short_constant, from function).
  OURS: BR_PC (R04 = pc + 1), STACK_TOP, ALLOC_SEEDS.
- Tenth milestone (kl0.py only): ce's key N for a list, string or float
  element 0 (F6-10; integer and vector KNOWN-PLAINTEXT); blt 6a's sign
  (F6-11, the row INFERENCE); blt 6c on a float (F6-12, the float arm
  past 1d63 read, not run); pmi 3b / 3c's write-mode car (F6-8's gap, by
  the WAM analogy; GLTRTL's words not decoded). KWIC's questions:
  `pkg##name` as the term '##'(pkg, name) (F6-13), class_name/2's bare
  name for every package (F6-14), blt 12 as value/2 (F6-15: opcode
  KNOWN-PLAINTEXT, meaning not laid; every operand refused).
- Thirteenth milestone: unify_variable_t's S-stage loads (MAR1 := R02,
  MDR1 := {gundf, R02}, entry | 4 in write mode) and its COND, which
  0144's end reads; put_value_p's S stage with no dereference (MDR1 := the
  Y cell's word); schSTdf's S stage as EQSTR's (its nano word is SUB's in
  every routing field), the three readings F6-11's sign rests on
  (alf_carry, CNDF 3, ODPF 3's operand order). Settled: allocate's MDR1 :=
  R10 (held code decides it; kl0_pu.py's seventh-milestone note near
  ALLOC_MDR1 still calls it undecided, and is corrected by the note
  beside it). MEASURED: put_variable_p (0c00) writes no memory.
- Fourteenth milestone: nwOBJ's template operand in the second byte
  (nwHVCT's S stage, `_size`); element 0 of a template as the slot count;
  new_word's S stage (`_size2`, scratch only). OURS: the kernel's new
  (KERNEL_ESP), the template as the class's information vector, the
  step that hands make/4 its arguments.
- Fifteenth milestone: chgPROC's S stage as `_vec1`; r3 (7b78's free
  W select); r5 (7b7d-7b8d read special register 1a, no jump); r6 (the
  misc unit's command and write as no-ops); 76d3 as unify_write; [2b] /
  [27] as the highest and the running process number; R07 := word 74
  kept. OURS: the PCB table's place and [2b]'s value, one heap and one
  low memory laid into every PCB, a new process's PCB from
  `Lock.enter`, the operand register A1f, exec_misc_read = 0, the
  unwritten special registers = 0, r2's values; the kernel's dispatcher
  (KERNEL_CHG_ESP) and change_process's N as a context number.
- Ninth milestone: 0202 / 0204 / 02e8 forming a TDAR in a JMPF 1 word
  (decision F6-5); 0241 / 0251's carry; the bind rows as CCF 1a. OURS:
  GSC_POOL_WORD is now on the pinned path. kl0.py: c6's integer arm (read
  on syspsi, F6-6), F6-7..F6-9.
- Eighth milestone: the code area below the variable cells (owner
  decision 19); 0203 / 0205's carry; CCF 18 / 1b as writes at the old
  MAR1 / MAR2; 0316 / 031e forming COND in a JMPF 1 word; get_short_
  constant's S stage (MDR2 := {ref, the pool address}). OURS: CODE_PC,
  GSC_POOL_WORD (the rival's pool words). kl0.py: first_location /
  set_location_element / location_element's meaning, `kl0.Loc`.

## Next

- Done at the eighteenth milestone: the atom cells and the rest of
  draw_box/7's clause in the lockstep, crePROC past 4642, the device /
  guard / model split, three of the five Python models as ESP.
- gett/2 as OURS ESP, get_class_object/3 (owner question 4, eighteenth
  milestone): the boot's last 4 model calls.
- FINDING 14: kl0.py's get_list on a frozen list (owner question 3).
- r5 read as WCS 7fe8-7fef at the boot too (owner question 1); the memory
  map crePROC's words e8-ff describe is not modelled.
- A lockstep across clauses (proceed, the caller's next cell), and the
  stretches that stop at allocate (no R10 seeded) or put_variable_p.
- R01's and R11's start values at a first run (FINDING 12, owner
  question 2).
- Done at the sixteenth milestone: the suspend/2 route (now the
  stand-in's after demon), crePROC / iniPROC for the first runs, R07 at a
  resume.
- new_word (blt 1f): a kl0.py row when a program needs it (cal-esp
  pmod.esp:570).
- FINDING 11 (thirteenth milestone): the tag of schSTdf's result (W13 /
  ~W13), for F4.
- The class record's cell image (tenth milestone's recommendation): where
  a class's constants and dynamic cells lie (tt_belief_system: its tail),
  then 8b00 9800 / 8b00 5800 / 8c00.
- blt 6c's float arm past 1da5 (an S-stage MAR1 for NtoSFL), and the
  double (tag 1a) arm 1d70.
- pmi ce's hi16(W) (the tag-17 row, a vector longer than 6).
- The f4 / f5 non-integer arm: CNDF 4 (rassy `same_tag`), tag_to_value
  on KL0, `alf_carry`, and the 1561 case_branch. Then two floats run on
  the held words.
- 0460's flag (allocate).
- get_value_p (pmi 22) on the sample path (the general unify).
- unify_variable_t in read mode (entry 0140): a workload that reads a
  structure.

## Next (at the twelfth milestone)

- unify_variable_t (done at the thirteenth), allocate's MDR1 (done),
  put_value_p (done), F6-11's sign (done, FINDING 11 open).

## Next (at the seventh milestone)

- get_short_constant's unify_write (done at the eighth milestone), blt
  39 FRSTloc (done), unify_variable_t, the f4 non-integer arm.

## Next (at the sixth milestone)

- allocate (pmi 5f, 2,095 executed): its S stage, then a run that puts
  the frame's header cells beside R10 (done at the seventh milestone).
- get_short_constant: the code area's address against the heap (0242's
  sign arm), the S stage's MDR2 for ODSF 2, CCF 18.
- unify_variable_t (pmi 41, 1,911 executed): the lockstep's next stop.

## Next (at the fifth milestone)

- get_list's lundf arm: does GLIST's nano-code (OS1F 2, ODSF 1, EMO1 2,
  unlike GNIL's) load MDR2 in the S stage, and does 002c's ALU read the
  MDR2 its own word loads (the heap top) or the old one? Find a twin word in image 2 whose
  reading ref/pu decided, or a run that discriminates. Then get_list's
  40 samples, and `draw_box/7` past @59 (002c's carry, the same
  question).
- GVARP (pmi 20, 2,289 samples): ACF 4 (Y in the environment frame).
  The environment register is to be read from ALLOC's words (pmi 5f).
  kl0.py has no addresses, so only a write-then-read pair on one Y
  (GVARP then PVALP / GVALP in a `--seq` stretch) discriminates it, and
  the workload must trace Y.
- get_short_constant (pmi 29, 44): a KL0 form for a pool string, and the
  code area in memory.
- What DBGF does (0452, 0456; 86 words).

## Next (at the fourth milestone)

- Environment and choice-point frames (Y registers in memory: GVARP,
  PVALP, ALLOC, PROC, TRYM, RETRYM). Read, not run (fourth milestone):
  GVARP 0450 tests A's tag for gundf (CNDF 9 EM1 4), 0451 writes [MAR1]
  := MDR1 and ends otherwise, 0452-0453 write another word for a gundf;
  GVART 0454 the same with A[y]. So a KL0 register can hold a gundf
  word, and how the S stage presents a variable in a register (its own
  cell's word, or a ref) decides GVART's 42 STOPs and GVARP. The A
  stage's address for Y (ACF 4) needs the environment register.
- Owner decision (fourth milestone): kl0.py's unbound operand of blt
  40-49 (FINDING, W16 2).
- More kinds: get_short_constant (pmi 29, 44 samples, all binding a
  string or list), get_list (pmi 2a, 1835, all unbound: a structure in
  write mode), unify_*, the jumps (JNLST, JNC).
- Float arithmetic ties (blt 40-43 on floats, negation): kl0.py's
  `Flt.of` still rounds half to even, OURS and unmeasured; the held
  float routines (4000-, 40ea-, 4145-) are not run to the end.
- A longer lockstep: `draw_box/7` continues with `get_list` @59 and
  `unify_*`.
- sysinit's init microcode (5000-523f) on the PU: what it writes.

## The trail buffer holds addresses (2026-12-29)

TR-709 (the PIM/m CU chip; PSI-III shares it by INFERENCE,
`docs/pimm_pipeline_spec.md` §8 "Which machine") prints the trail buffer as
16 entries x 32 bits and undo as "the variable is reset by the address data"
(PDF pp. 10, 15, 26). `kl0_count` and `bsv/Psi3MBox.bsv` now keep the address
alone and write {lundf, a} in the local stack, {gundf, a} elsewhere
(`trb_reset_word`; the tag INFERENCE, `docs/psi3_hw_spec.md` §5). Results:
`kl0_count --check` unchanged (PASS); lockstep check, synth, held, rest,
simpos unchanged; sweep re-pinned (686 -> 51 harness stops: a unify_write
no longer reads the cell, so a cell never written no longer stops the
harness; the stop classes against master 11cbf1abc: KeyError 635 -> 0,
TypeError 7 -> 7 (older), stops 17,411 -> 17,412; 198,119 -> 199,492
words, every word equal). Shadow check (a scratch probe that kept each
pushed cell's old word beside the address): at all 1,805 undos of
`kl0_count --check` the reset word equals the old word, 0 mismatches. Injections, OBSERVED:
`kl0_count --inject trb_reset_gundf` caught only by our recreated SIMPOS's
held-word count (360,764 -> 360,054 held words, 1,109 -> 1,110 distinct, the
same 75,815 instructions); trb_undo_off, trb_push_off, trb_reset_off still
caught by held code. `kl0_bsv_inject.py trb_reset_gundf`: held 30 at 08c7,
simpos 1 at 08c7.

`kl0_count --inject` on this tree (2026-12-29): 117 injections, 104 caught;
the 13 not caught are eq_value_only, nwobj_stamp_26, retrieve_oldest,
route_guard_off and nine rule: switches (carry, sra, alf_eq, alf_lz,
CASE_OLD_TDAR_WORDS, VALUE_TO_TAG_WORDS, ALU_CONST_EM1_SHARED_WORDS,
SPECIAL_DST_WORDS, DR_WORDS), the same count as the recorded table; none of
the trail injections lost.
