# The quickest route to PIMOS on the held microcode (plan, 2026-12-05)

The owner, 2026-12-05: "Make a plan to get to the end in the quickest way
possible", then "Make a higher level model of the pim/m and use that to
figure out the microcode. Bluesim seems like the slow part."

"The end" here is `docs/pu_microcode_plan.md`'s ladder:
- **U3:** PIMOS boots on the held KL1 microcode (`pimm.MEkbn` image 2)
  to the same milestones as `pimm.py`.
- **U4:** the Bluespec PU replaces `mkPimmExec`'s hand-written sequencer.
- **U5:** the PSI-III ESP store (`syspsi`).

The evidence rules do not change: labels, held words only,
discriminating injections. What changes is the order and the loop.

## Where we are (measured 2026-12-05)

The census (`tools/boot_census/`, from an instrumented full `pimm.py`
boot, `longrun_ipl.py --reference --go --fep`, 885 s):

| | |
|---|---|
| Full boot | **203,673,974** pimm.py instructions: link (`ipl_loader:load/4`, 20 files) 195,115,915, go 8,558,059 |
| U3e today | 1148 of the first 1157 link instructions match, the slit switch at 1150 runs in the firmware's order (1150.1-1150.4), and pimm.py's 1154-1156 are those steps, run earlier; stop 1157, the boot goal's code at cell 202, not given (1146 / stop 1152 before F3 (C) past 1152, 1144 / stop 1150 before F3 (C) continued, 1136 / stop 1142 before F3 (C)) |
| Instruction kinds | 158 executed (link 107, go 147) |
| Set-up forms | 79 kinds had one (`ref/pu/setup.FORMS`) and ran 93.5% of all instructions (98.0% of go); 79 had none. Since F3 (C): 80 and 78 (`enqueue_goal_with_priority`, 60 instructions) |
| Microcode words run | 1,098 of 18,343 in image 2 (1,084 before F3 (C)); 0 of 5,213 in `syspsi` |

The volume of the missing kinds is in built-ins inside loops: `add`
2.99M, `b_string_element` 2.48M, `string_element` 1.41M,
`exclusive_or` 1.41M, `b_and` 1.04M. The first 15 missing, in boot
order:
- `enqueue_goal_with_priority` (1142): done, F3 (C)
- `get_integer`
- `wait_constant`
- `change_element_size`
- `b_shift_right`
- `b_and`
- `b_exclusive_or`
- `read_atom`
- `b_string_element`
- `add`
- `equal`
- `b_or`
- `modulo`
- `new_string`
- `put_vector` (1740)

**Instruction 1157** is not an I/O instruction:
- On the bench route, `pimm.py` runs dry. The harness binds the open
  stream (`normal(F)`, OURS), and `load_file/9` resumes. This needs the
  firmware's empty-ready-queue path and a wake.
- On the real `ipl:boot0` route, the SCSI built-ins talk through a
  low-memory block at `1a0` (`scsi_init` 6153 reads `1a0`, writes
  `1a0+63`), not by a jump into `syspsi`. Only `scsi_command` (6030)
  reaches an upper-store word (6c06, from 6129).

So the board's undocumented I/O is a narrow boundary, a memory mailbox.
It does not block U3.

**Throughput:**
- The microcode engine runs about 103k words/s, at 20.4 words per
  pimm.py instruction (u3e's mix).
- A full boot on the engine alone would take about 11 h.
- Through today's compare harness it would take about 350 h.
  `u3_goals.run` copies the whole memory every instruction, and the
  heap reaches 77M cells after the link.
- `pimm.py` itself takes 590 s.

## Why the current loop is slow

Each U3e step decodes the one stop at the frontier, then:
- hand-writes its set-up form;
- declares the differences from `pimm.py`'s different state as OURS
  projections;
- mirrors the rule into `bsv/PimKl1Pu.bsv`;
- re-runs the Bluesim lockstep;
- runs the full suite.

Twenty-one steps (2026-11-30 to 12-05) reached instruction 1136 of 203.7M.

Three things make it slow:
- **One stop at a time.** Two agents can't work at once.
- **`pimm.py` keeps its state differently from the firmware.** Each
  step spends much of its work declaring and carrying projections.
- **Bluesim and the suite run on every step.**

## The approach: a firmware-level model of PIM/m

**`ref/pimf/`** is a model of the PIM/m processor one KL1-B instruction
at a time, kept in the firmware's own state:
- the PU registers by role: R10 argv, R13 foster parent, R15 crr,
  R16 mergers, R19 free list, R1a, R1f heap top;
- the heap layouts the firmware writes: goal records, merger record,
  foster-parent record, vector headers;
- the single-reference collection, the ready queues and the
  suspension records.

It has one function per micro-routine entry (rassy label), not per
microword.

**Its sources**, in order of authority:
1. Everything U2/U3/U3e has already run on the held words.
2. VPIM (`vpim.tar.Z`): ICOT's PSL source of the same KL1 processor for
   the other PIM models. It has reduction, suspension, shoen, GC,
   built-ins and SCSI, and is already used as HELD-SOURCE for the
   priority formula.
3. `pimm.py`, for KL1-level results.

Where PIM/m may differ from VPIM, the model is labelled INFERENCE until
the held words decide it.

**What it buys:**
1. **A prediction for every routine.** `ref/pu` runs the held words
   from the model's state before an instruction and compares with the
   model's state after it. A difference points at one field decision.
   Today the differences are mostly projection bookkeeping.
2. **Generated set-up.** The pre-state comes from the model, so "no
   set-up form" stops disappear. FORMS becomes a check, not a
   prerequisite.
3. **Routines out of boot order.** The census gives, for each kind and
   operand shape, real instruction indices in the boot. The model runs
   the boot at `pimm.py` speed and hands `ref/pu` a pre-state at any of
   them. Routines can then be decoded in parallel by family, instead of
   waiting for the frontier.
4. **No projections.** The model writes what the firmware writes. The
   OURS projections in `u3_goals` (PMV_DEREF, col_free, the merger,
   READ_DEREF, ...) become model behaviour that the held words confirm
   or refute.
5. **Speed.** The long run compares at routine boundaries, only the
   cells written, against the model, instead of copying the whole
   memory every instruction.

`pimm.py` stays the KL1-level oracle (oracle_suite, run_everything).
The model must give the same KL1 results (console, terms) on the same
runs.

**Bluesim leaves the per-step loop.** `PimKl1Pu.bsv` mirrors decided
rules in batches at milestones. Its lockstep runs on census samples
then, not on every step.

## Milestones (each with its check)

**F0. Close and measure (lead, now).**
- Commit the priority declaration change.
- Time the suite's Bluesim share, `bsv/run_pu_lockstep.sh` and the
  pimm lockstep, to confirm "Bluesim is the slow part".
- Check: the measured split, recorded here.
- **Measured 2026-12-05** (master 8ceca0cd, full `run_tests.sh` with
  per-section timestamps, PASS with the 21 expected formal FAILs):
  total 3461 s. `bsv/run_pimm_lockstep.sh` 1181 s (34%, the slowest
  section); `bsv/run_pu_lockstep.sh` 48 s; the other nine
  Bluesim/Bluespec sections 458 s (window framebuffer box 296 s, FEP
  emulator 135 s). Bluesim-titled sections total 1687 s (49%); the rest
  1774 s, led by the MENDELS bind-phase drives (470 s), the ESP compiler
  (192 s) and multi-PE M4 (178 s). So Bluesim is about half the suite,
  and the pimm lockstep alone is a third: moving it to census samples
  (F5) is the largest single saving. The ref/pu lockstep is not the
  slow part.

**F1. The model reproduces u3e.**
- `ref/pimf/` runs `ipl_loader:load/4` from the CSP-built start that
  u3e uses.
- At every one of u3e's 1136 matched instruction boundaries, the
  model's registers and memory equal `ref/pu`'s, with no projection.
- The same model, run on the oracle_suite programs it reaches, gives
  `pimm.py`'s results.
- Check: `pimf_vs_u3e.py` PASS 1136/1136 boundaries.
- Injections: drop the single-reference collection, the merger record
  layout, and the R19 refill. Each must fail at its first boundary.
- **Result, first part (2026-12-05, measured; superseded by "Closed" below).** `ref/pimf/` (state.py the layout
  F2 imports; pimf.py, guards.py, unify.py, bodies.py, heap.py,
  structs.py one function per decode entry, arms the held words did
  not run raise `Unreached`). `pimf_vs_u3e.py`: 1136/1136 boundaries
  equal (R file, A file, all memory, W1f, istr, the flags; no masked
  field) with ONE named harness input, A0 at 339
  (`u3_goals.align_merger_mrb`, OURS, a projection inside ref/pu's own
  trajectory, not pimf's); 337/1136 with none (`--strict`, pinned:
  pimf takes the merger's reuse arm, whose writes are u3e_merger.py's
  held `reuse` probe, ref/pu the copying arm). pimf drives itself: its
  own next pc is checked against ref/pu's at each boundary. It starts
  from ref/pu's recorded post-boot state (the CSP-built start); the
  boot itself is not modelled. `live_u3e.py`: the state left out (W but
  W1f, MAR/MDR/XR/YR, sreg but istr, CGCF/sw00/sw01) poisoned before
  every instruction leaves the compared state equal at all 1136.
  Injections (`--injections`), OBSERVED: single_ref first unequal at
  163 (R19), merger_layout at 167 (the record's cell 1), r19_refill at
  543 (R19). Speed: pimf alone ~270k instructions/s (CPython).
- **Closed (2026-12-05, measured; ref/pu/readme/u3e.md "U3e, F1
  close").** `pimf_vs_u3e.py` PASS 1136/1136 with no harness input and
  no projection (the --strict mode and the input bookkeeping removed).
  The held `put_list` 31d0 writes {LISTo, MAR1} (TGIF 2, EM1 04: MRB
  off), and nothing marks the list before 339; so `pimm.py`'s put_list
  (and put_reused_structure of a list) now give MRB off too, also in
  `bsv/PimmStages.bsv`, and `align_merger_mrb` is gone: both machines
  run the merger's reuse arm. u3e's pin: 1136 of 1157, STOP 1142
  unchanged, 23,182 -> 23,075 held words; the held trajectory adds
  collect_vector's row 4 at 358 (setup.S_MAR1_ODSF1, INFERENCE), the
  reused reference cell at 484 / 501 / 518 / 907 / 924 and get_value's
  col_free at 525. Injections single_ref 163, merger_layout 167,
  r19_refill 1132 (was 543). COND is now poisoned by `live_u3e.py`
  except into put_structured_constant (31db, F2's finding; its source
  not decided, `ref/pimf/state.py`). inject_rediff vs fd0fdeae: 439
  re-run, 0 lost (two carries of a marked reused list SUPERSEDED, 7
  added, alf_prev_off gained). KL1 results unchanged: the oracle_suite
  and run_everything pins moved only in addresses, and the pimm
  lockstep pins only in trace-line counts and xmod's call site.
- oracle_suite: **0 programs reached**. Every oracle_suite program runs
  at the PIMOS Listener from PROMPT.pkl (pimm.py's machine at the
  shell's prompt); pimf has neither PIMOS's boot nor a pimm.py-state
  import, and covers only u3e's kinds. On u3e itself pimm.py is
  already compared with ref/pu (u3_goals' compares), so pimf = ref/pu
  there.

**F2. Routine harness.**
- `ref/pu/routine_check.py KIND [SHAPE] [N]` takes N census sample
  points from the model's boot run, runs the held words from the
  model's pre-state, and compares the post-state.
- Check: the 79 kinds with forms pass on their census shapes from
  generated pre-states. 1142 `enqueue_goal_with_priority` passes or
  stops on a named field. u3e_ipl's pin unchanged.
- **Result (2026-12-05, measured; `ref/pu/readme/routine_check.md`).**
  - **The harness.** A fresh `PU` takes pimf's boundary state, with the
    dead parts poisoned and the S stage from `setup.FORMS`. Nothing
    carries over from an earlier ref/pu step, so every sample is
    MODEL-STARTED. The compare covers R, A, all memory, W1f, istr, the
    flags and the next pc. No field is masked.
  - **Reach.** pimf runs 1136 instructions (u3e's k 0-1141, about 270k
    instructions/s) and stops at k 1142: no routine and no form for
    `enqueue_goal_with_priority`. Every census sample at or after 1142
    is UNREACHED.
  - **Kinds.** 65 of the 79 form kinds are reached, and 64 pass on
    every sample (`--table 3`):
    - census shapes: 267 run at their census index, 264 equal;
    - model-only shapes: 12, all equal;
    - samples: 565 in all, 560 equal.
  - **Kinds not reached (14).** They are first seen at k 1184
    (`set_integer`) or later.
  - **Named field 1: `put_structured_constant`, 31db.** The entry
    word's JMPF 1 tests a COND that the previous instruction left.
    That is live state across the boundary, which F1's NOT STATE list
    and `live_u3e.py` miss. Two readings, `carried` (4/5 equal) and
    `s_tag` (the S stage's ODPF 4 tag test against 05, INFERENCE, 5/5
    equal). They are NOT discriminated: every constant met is STRGx.
  - **Named field 2: 1142 `enqueue_goal_with_priority`.** It stops at
    4c5f, select d with WRBF set and EM1 19, under both S-stage MDR1
    readings (the label, or A[x]); those two are NOT told apart at
    4c5c. The 4c5f candidates are R19 (R(10 | EM1) read past f) or W0d
    (mekbn's static print). With either, the next stop is 4c60, select
    d with WRBF clear and EM1 11.
  - **`--strict`** (no harness input): the merger's get_value at 339
    is equal from the model's own pre-state. The held words take the
    reuse arm.
  - **Checks.** `--suite` is in `run_tests.sh` and takes 15 s. It runs
    four injections, each OBSERVED at its first sample: model
    single_ref at 163, held_label_odsf at 32, npc_fallthrough at 34,
    poison W1f at 165. u3e_ipl's pin is unchanged, since no ref/pu
    rule or form was edited.

**F3. The 79 missing kinds, in parallel by family.**
Two agents, disjoint families, ordered by volume times first
occurrence:
- (A) arithmetic and bit built-ins: `add`, `subtract`, `modulo`,
  `equal`, `b_and`/`b_or`/`b_exclusive_or`/`b_shift_right`, ...
- (B) strings and vectors: `b_string_element`, `string_element`,
  `new_string`, `change_element_size`, `put_vector*`,
  `string_operation`, ...
- (C) goals and scheduling: `enqueue_goal_with_priority`, the empty
  ready queue, suspension and wake, shoen, `get_integer` /
  `wait_constant` / `read_atom` rows.
- (D) SCSI built-ins with the `1a0` mailbox as the board boundary (the
  device side OURS, labelled), `scsi_command`'s 6c06.

Each kind is done when every census shape of it passes on the held
words, with one discriminating injection per decided field. Agents
batch several kinds per milestone; quick checks between kinds and one
suite at the end.

- **Progress, family (C), first milestone (2026-12-05, measured;
  `ref/pu/readme/routine_check.md` "enqueue_goal_with_priority").**
  `enqueue_goal_with_priority` runs on the held words (45 words) and
  matches at u3e 1142 and in `prio`. F2's two open fields are decided by
  the compare with pimf (`routine_check.py --p1142`: only the label in
  MDR1 and 4c5f's YR = the immediate EM3 equal; the other five pairs
  differ in cell 12 or R16). The routine is VPIM's
  f_PushGoalToStackWithPriority_Sub (2.a) on PIM/m's goal stack entry
  table (PIMM.PARAM gseb / gsesh, hpr). u3e 1144 of 1157, STOP 1150
  `execute` 4cc5; `pimf_vs_u3e.py` PASS 1144/1144 with no harness input.
  The next stop is the slit event's arm 4cc5. Read statically (not run,
  INFERENCE): it calls the event handler 4cf4 and goes to 4c11, the goal
  switch, i.e. to the higher-priority goal (TR-715 4.1). pimm.py has no priorities, so from
  1150 its instruction order is not the firmware's. Families A, B and D
  sample kinds pimf first meets after 1150 (set_integer 1184 ...), so they
  need either that arm decoded (the compare then against pimf, not
  pimm.py's order) or pre-states that do not pass through 1150.
- **Progress, family (A), first milestone (2026-12-05, SYNTHETIC;
  `ref/pu/readme/family_a.md`).** `ref/pu/synth_check.py` takes pimf's
  state at a boundary before 1142 (less_than 67, b_add 455 / 636) and
  replaces the instruction cell (the kind's opcode, x / y / z kept) and
  A[x] / A[y]. The held words run against `ref/pimf/arith.py`, written
  from VPIM's guard / body arithmetic, the PIMOS manual and pimm.py, not
  from the held words.
  - Result: 18 kinds, 207 cases, all equal, 133 held words:
    less_than, not_less_than, equal, not_equal, add, subtract, and, or,
    exclusive_or, shift_left, shift_right, and b_add, b_subtract, b_and,
    b_or, b_exclusive_or, b_shift_left, b_shift_right.
  - Decisions (INFERENCE, word- or tag-scoped, 14 injections all caught):
    - forms by identical nano-code;
    - J1_CNDF 29b9 / 2933 / 2943 / 29bc;
    - JMPF 8 goto-if at 3b0d / 3b15 / 3b1d / 3af6 / 3af9;
    - CNDF 1 carry at the count checks;
    - shift_left at 3af2 only;
    - REFx as a body's x.
  - `lt_tested_x` (both operands tested) is now discriminated
    synthetically.
  - **None counts as done until re-run at a reached shape.**
  - Remaining: multiply / divide / modulo (bodies too), which use exsw00,
    the shared 24d2 / 250a / 24f8 and ALF 2 `prior`. Also not run: the
    bodies' REFx y, unbound operands, and the exceptions.
- **Progress, family (A), leftovers (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_a.md` "leftovers").** Readings word-scoped in
  synth_check (FAMA3 / FAMA4), no pu.py / BSV edit (F5's catch-up).
  - The bodies' exception arms (to 1924, W10 the code): compared at 1927,
    1924's first undecided word (R1c), as 'exc-equal'; W10 1 / 2 / 8 /
    10 / 11 (decimal) read as VPIM's illegal x / illegal y / range /
    overflow / zero division. FINDINGs (9 cases pinned): at an overflow
    the held words keep the old A[z] where VPIM writes the wrapped
    result first; the body multiply's overflow exit writes A[y] := W12,
    which its path never writes.
  - The bodies' y as a REFx (0da2, family (B)'s reading), complement,
    add_extended, subtract_extended (DFF 3 read as no S-stage
    dereference: entry | 4 calls 0d87).
  - All families: 41 kinds, 614 cases, 546 equal, 53 exc-equal, 15
    KNOWN_UNEQUAL.
  - Remaining: multiply_extended (STOP 2559), divide_extended (STOP
    25a2), the bignum kinds, unbound operands, REF chains.
- **Progress, family (A), the remaining kinds (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_a.md` "the remaining kinds").** FAMA5 readings,
  word-scoped in synth_check, no pu.py / BSV edit.
  - multiply_extended (254d-2575, shift-and-add over the smaller
    factor) 24 cases, divide_extended (2576-25c6, the 32-bit paths and a
    64-bit restoring loop; overflow to 1925) 32 cases: all equal or
    exc-equal, no FINDING; 150 held words newly run; 16 injections
    OBSERVED.
  - All families: 43 kinds, 670 cases, 588 equal, 67 exc-equal, 15
    KNOWN_UNEQUAL.
  - Remaining: the bignum compares (probed: the length arm 50cc-50d1
    undecided), add / subtract_bignum, multiply_bignum_word, unbound
    operands, REF chains, complement on a REF.
- **Progress, family (A), the bignum kinds (2026-12-07, SYNTHETIC;
  `ref/pu/readme/family_a.md` "the bignum kinds").** FAMA6 / FAMA7
  readings, word-scoped in synth_check, no pu.py / BSV edit.
  - bignum_less_than / bignum_not_less_than 39 + 39 cases, all equal;
    add_bignum 51, subtract_bignum 53, multiply_bignum_word 25 cases;
    the record sizes, the shrink, R03 / R04 and the string reclaim
    HELD-derived, each with a model injection.
  - FINDINGs (11 cases KNOWN_UNEQUAL): MRB-on operands passed through
    (VPIM copies), add_bignum's empty-X reclaim reads past Y,
    multiply_bignum_word by 1 returns X and tests Y's type before X's
    leading zero; multiply_bignum_word never reclaims X (modelled as
    held).
  - All families: 52 kinds, 982 cases, 852 equal, 104 exc-equal, 26
    KNOWN_UNEQUAL.
  - Remaining: REF / unbound bignum operands, records over 7 cells, REF
    chains, complement on a REF.
- **Progress, family (B), first milestone (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_b.md`).** `ref/pimf/vector.py` models
  vector_element, b_vector_element, string, b_string and put_vector_N
  1 / 2 / 5 / 6 from VPIM's struct built-ins; synth_check plants
  vectors and strings above the bases' cells.
  - 8 kinds, 44 cases, 42 equal, 2 KNOWN_UNEQUAL (FINDING: the guard's
    element keeps its own MRB; VPIM ORs in the vector's).
  - Word-scoped decisions: CNDF 1 at 5020, cancel keeps MAR2 at 0dcb /
    0dd0, ADF 3 at 0dab / 0da2, the pull at 3ae9 (BSV mirrored, sweep
    re-pinned +2 records); 18 injections, all discriminating.
  - Remaining: string_element / b_string_element (509a reads W0d,
    STALE), set_string_element, new_string, vector / b_vector, the rest.
- **Progress, family (B), second and third milestones (2026-12-06,
  SYNTHETIC; `ref/pu/readme/family_b.md`).** string_element,
  b_string_element, set_string_element (in place, and the copy of an
  MRB-on string), new_string, vector and b_vector; readings word-scoped
  in synth_check (FAMB2-FAMB5), no pu.py / BSV edit (F5's catch-up).
  - All families: 38 kinds, 501 cases, 495 equal, 6 KNOWN_UNEQUAL (new
    FINDING: b_vector passes an MRB-on vector through, VPIM copies it).
  - 1f0d decoded: rassy's base(goto(jr), 1E30), jr from 1f0c; the fill
    loop's end needed 1f0f / 1f15's own CNDF. 509a's YR discriminated
    by the copy (509c W1c := words + YR).
  - Remaining: new_string past 7 cells, change_element_size, the string
    compares, copy / move / search kinds.
- **Progress, family (B), fourth milestone (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_b.md`).** change_element_size, string_less_than,
  string_not_less_than, search_character (its second cell's layout
  HELD-SOURCE, klb_opr.kl1 p(r6)); FAMB6 readings in synth_check, no
  pu.py / BSV edit.
  - All families: 42 kinds, 606 cases, 600 equal, 6 KNOWN_UNEQUAL (no
    new FINDING); 236 held words run by no pinned run. Rebased on
    family (A)'s leftovers: 45 kinds, 719 cases, 651 equal, 53
    exc-equal, 15 KNOWN_UNEQUAL.
  - Remaining: copy_string_elements (STOP 2627 multiway), move_string_
    elements, search_characters, string_operation, new_string past 7
    cells.
- **Progress, family (C), continued (2026-12-05, measured;
  `ref/pu/readme/u3e.md` "U3e, F3 family (C) continued").** The slit
  event's arm runs on the held words, and the pre-emption is OBSERVED
  (given cell 201 = a proceed, INFERENCE, OURS placement):
  - 1150 `execute` requeues the goal on R14 and goes to cell 201.
  - The proceed there switches to the higher entry (22de-22e3, 2200-2208)
    and runs the higher goal, which suspends (1150.2-1150.4).
  - The empty arm takes the lower entry's requeued goal, and 1151 matches
    pimm.py again.
  - `shift_left` is decided word-scoped at 4cc5 / 4cc6 / 4c18 and in
    proceed's event arm (rassy's `xr shift_left N` form).
  - u3e 1146 of 1157, STOP 1152 6c81 (CCF 0e).
  - pimf models the requeue, the switch and the empty arm:
    `pimf_vs_u3e.py` PASS 1150/1150.
  - routine_check samples past 1151 by kind + shape (decision 4).
- **Progress, family (C), past 1152 (2026-12-06, measured;
  `ref/pu/readme/u3e.md` "U3e, F3 family (C), past 1152").** The u3e run
  reaches pimm.py's end:
  - 1152 `switch_on_non_vector` on a REFo to an unbound variable: its S
    stage dereferences (`setup.X_TDAR_DEREF`, INFERENCE, word-scoped; the
    REF row 2400 jumps to the syspsi micro-trap entry 6c07, so the old stop
    6c81 was inside a trap), the UNDF row notes the variable.
  - 1153 `otherwise` suspends; the firmware's pick is the boot goal, since
    pimm.py's pick is the higher goal the firmware ran at 1150.2-1150.4
    (`u3_goals.RAN_EARLIER`: pimm.py's 1154-1156 are those steps, not
    counted as matched).
  - u3e 1148 of 1157, STOP 1157: the boot goal's code, cell 202, which no
    held source gives. `pimf_vs_u3e.py` PASS 1152/1152.
  - Cell 202 (2026-12-06, `ref/pu/readme/u3e.md` "cell 202"): no held
    loader of the low KL1-B block 200-20c (negative list). The firmware
    forms those addresses itself (`ref/pu/dcode_sites.py`, 41 sites; the
    micro start sets pc := 20c, START's cell). BOOTREC reads as the idle
    goal, 202 its D-code (INFERENCE, VPIM TM-1044 s5/s6). Owner decision
    (2026-12-06): STOP 1157 stays the last pinned point, reworded "idle
    reached (INFERENCE)", and 202 is laid as a probe, HALT (INFERENCE):
    1 probe step, never matched (halt, 27 words), the console halt request
    80, the CSP stops the PE (`ref/pu/readme/u3e.md` "the cell 202 probe").
  - After idle (2026-12-06, `ref/pu/readme/u3e.md` "what the CSP sends
    after idle"; `psi/csp_after_start.py`, held CSP code run on kl0): the
    held boot's start(pimos, 20c) throws no goal, and the CSP sends
    nothing to an idle PE. Only start(pimos, 200) throws the goal packet
    and a read packet, then starts the PE at KL1-B 200. So nothing held
    carries the run past 1157. Missing: cell 200's code, the firmware's
    packet-receive path, and the pseudo PE processes in the start step.
  - The event arm past 4828 (2026-12-07, probes; `ref/pu/readme/u3e.md`
    "the event arm past 4828"): 4828's select 0 with WRBF set is DR
    (rassy, HELD-SOURCE name). Two values are missing. (10 : 9) has no
    held writer, so the probe lays it as OURS INT 0. With it, the packet
    reader, its type dispatch (4848, goto 4800 | jr) and a black import
    entry run, to STOP 4258 ('cond tag0'). wpkbb / wpkbl have no held
    value (OURS). START's own hash-table clears 2056-2061 now run in
    the boot.
  - **Owner decision, 2026-12-07, in-session: "Follow firmware".** u3e's
    boot runs START 209f-20c0 whole, in the firmware's order
    (`u3_goals.START_FULL_PROGS`). 20b4 writes (10 : 68) := {INT, 0}
    over the OURS atom supply, so u3e is pinned at 472 of 1157, STOP
    475 new_atom 4e8a (was 1148 / 1157 idle). The empty-supply arm 1e45
    -> 1e54 -> 4e4f -> 4e84 reads [3200 + k], which nothing in this
    boot writes. The held fill of (10 : 68) is top:go1/4's atom-number
    server (decompiled held binary, `ref/pimm/lockstep_atom.py`):
    `supply_atom_number(512, 15872, _)`, then blocks of 8192 from 16384.
  - **The atom supply (2026-12-07, `ref/pu/u3e_atom.py`, `ref/pu/readme/
    u3e.md` "the atom supply").**
    - Order: pimm.py runs the held ipl:boot0/0 and reaches the first
      new_atom at instruction 61255, before any supply_atom_number.
      boot0 enqueues top:go below load/4 (INFERENCE: pimm.py's order).
      So the firmware's empty-supply arm is the held path.
    - The held words of supply_atom_number: X is the first atom number,
      Y the count, and the goals waiting at (10 : 67) are woken.
    - The 3200 table is indexed by the instruction's opcode, not by a
      cluster number.
    - **Blocked:** no held writer of 3000-33ff was found. The firmware
      saves new_atom's goal where pimm.py hands out an atom at once,
      so matching past 475 needs an owner decision. pimf_vs_u3e compares 472/472; the
    packet probes run on the old boot (START's network set-up skipped,
    OURS order, labelled), and `u3e_ipl.py` runs that old boot second,
    pinned at 1148 / 1157, so the injections past 475 keep a run;
    pimf_vs_u3e's second compare (1152/1152) and its 8 injections, and
    routine_check's samples, use the old boot's record too.
    Pins moved: coverage 1187 -> 1220; lockstep ipl (43573, 1, '4e8a',
    2544), ipl_old_order (47335, 0, None, 6354).
  - **Leftovers (2026-12-08, `ref/pu/u3e_blttbl.py`, `ref/pu/readme/
    u3e.md` "F3 family (C) leftovers").**
    - 3000-33ff is the builtin table, one word per decode index. The
      CSP reads 32c0-33ff as `blttbl`, and its own table names 2d2
      `newatm` (HELD-SOURCE).
    - sysinit's loader writes 3000-320c only, with KL0 data (the
      format is MEASURED, the loader's mechanism INFERENCE).
    - No held writer of 32d2: searched in the microcode, sysinit, the
      CSP packages, the IPL and the PIMOS source.
    - So F4's real route also reads [32d2] at 475 (the first new_atom
      runs before any supply). Decision 5 needs a value for it, from a
      held writer or an owner decision.
    - TM-290 pp.30-31 (PRINTED, 1987): per-PE atom ranges, "to be done
      in firmware". That is not the held block supply.
    - 4258 is decided: rassy's JMPF 8 'goto if cond', word-scoped. The
      probe now stops at 11f9 (11f8's CNDF 7 EM1 03).
    - The pseudo drain arm is read: the OURS hop is clause 1 without
      unlock_buffer/1. It is not run (the process and stream are not
      stood in).
    - **Second pass (2026-12-10, `ref/pu/readme/u3e.md` "F3 (C)
      leftovers, second pass").**
      - Item 1, the table's writer: **closed as not held**, with the
        search recorded. 32d2 in F4's fourteenth milestone is a WCS
        microword (set_marked_value), not this memory cell; the
        question is unchanged.
        - The held names: the CSP's macros make 3000 / 32c0 / 33ff the
          KL1-B instruction type table, and each entry's bits 15..0 an
          instruction-type flag (apply_type 80 = is_apply's 80;
          body_builtin_type 1000). PIMM.PARAM's Console Break Control
          Table has step_control_table 16'3000 (HELD-SOURCE).
        - Searched with no writer: 5 CSP-side packages (433 classes,
          268,233 cells, get_integer and hash keys now included); 367
          archives and 34,875 members plus 2,847 loose files (ASCII and
          ESP two-byte forms); images 1 and 2, syspsi, sysinit and
          sysidat; about 1,611 OCR'd PDFs; VPIM (238 files: a counter,
          no table).
        - Likely writer (INFERENCE): boot.init's patch step,
          `pmpsi:pimm_patch.com` (not held).
        - VPIM's trace argument patterns confirm new_atom's 'o' (20 of
          31 exact). The counts of 8 built-ins differ: a FINDING, none
          is laid.
      - Item 2, 11f9: 11f8 is EM1 03 (re-checked), `cond alf_overflow`
        on 11f7's add, read as 101f / 1329 (INFERENCE, word-scoped, in
        its own check `c9_ovf`). The run goes on to STOP 4697 (447
        words). The value is NOT discriminated.
        - Injections: `c9_ovf_off` (STOP 11f9), `c9_ovf_taken` (calls
          1035, 413 words).
        - Not admitted to the lockstep's pkt group; that is for F5.
      - Item 3, the drain: not needed on F4's route, whose packets stay
        in the PE's own ring. The hop is still used for CSP -> PE packets
        (u3e_packet, FEP replies); the held drain belongs to P5b.
      - Open: lay 32d2's bits 15..0 as body_builtin_type 1000. It is not
        read on any run, and F4 lays the same cell. Recommended at F4's
        next pin move, not now.
  - Still open past 1150: 4cc7 / 4ccd, the lowest entry's empty arm,
    `prio` past its rejoin, `switch_on_constant` on a REF.
- **Progress, family (D), first milestone (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_d.md`).** `ref/pu/synth_scsi.py` runs `scsi_init`
  and `scsi_where` from pimf's state at 455, with the instruction and the
  CSP's parameter cells replaced. The model is `ref/pimf/scsi.py`, written
  from VPIM's PIM/s `kblt_b_simple_scsi_init` / `_where` and PIMOS's
  `scsi_conf.kl1`.
  - Result: 2 kinds, 28 cases, 17 equal, 0 unequal, 11 not modelled by
    pimf (the held lists pinned as OBSERVED); 88 held words.
  - **The "1a0" mailbox above is the old 6-bit reading.** It is (10 : 0),
    peno in the CSP's table. `scsi_init` writes (10 : 63) and (10 : 61),
    VPIM's `D_ScsiSelectVect` / `D_ScsiInterruptStr` (INFERENCE).
    `scsi_where` reads pecx / pecy (plain a4 / a5).
  - **6c06 is the micro-trap table's class 2** (6c34; read with mekbn's
    printer, rassy not yet run on it). It is reached from 21 unhandled rows
    of the jump table 6000-602f, which `scsi_command`'s 60b7-60bf jump
    into. It is not a device call (static reading). Where `scsi_command`'s
    device side is, is not established: PIMM.PARAM's `cmdrecn` 5 and
    `screcb` (10 : 15C00) are the candidate (INFERENCE). Not yet run.
  - Decisions (INFERENCE, word-scoped): 615c shift_left; 3346 (the sized
    allocator's return) leaves the S1 value unstamped. No pinned run
    moved but the WCS sweep (615c: 21262 -> 21263 records).
  - FINDING against pimm.py (left alone, decision 4): the firmware's Info
    is {16384, 4096, 1, V} and Obj is peno << 16. pimm.py's stand-in
    values are {MAX_BUFFER, 8, 4, 0} and 1.
- **Progress, family (D), second milestone (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_d.md` "second milestone").** `scsi_command`,
  `scsi_abort`, `scsi_reset`, `scsi_bus_reset` added; `scsi_where`'s 61ce
  / 61e0 decided (1 x 8 runs; 16 x 16 now STOPs at the refill 3347).
  - Result: 6 kinds, 77 cases, 24 equal, 37 class-equal, 5 class-unequal
    (FINDINGs), 11 not modelled; 437 held words.
  - **cmdrecn / screcb is the link, run on the held words.** The held
    6342 builds (10 : 5d)'s list of cmdrecn records 1030h apart from
    screcb; `scsi_command` pops it and writes its record at a0015c00.
    d4 / d5 (the other two pools) are OURS, the start path INFERENCE.
    The device side past the record is not established (no misc word in
    the ranges read).
  - 6c06 = cancel + call 6c34 (register dump to the console processor);
    6c35 sets class 2 (rassy).
  - FINDINGs against VPIM: the firmware never checks DataPos alone, checks
    Length + DataPos for Direction 0 too, and gives bus_reset's foreign
    Node code 8 (VPIM: illegal input).
  - New inert pu mechanism `ALU_EM2_MRB_OP_WORDS` (6051); every decision
    word-scoped in `synth_scsi.FAMD2_*`. No pinned run moved.
- **Progress, family (E), first milestone (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_e.md`).** `ref/pu/synth_code.py` runs
  `new_instruction`, `hash_on_constant`, `predicate_to_code` and `atom`
  (MRB-off operands held directly) against `ref/pimf/code.py`.
  - Result: 4 kinds, 123 cases, 87 equal, 17 class-equal, 5 FINDINGs, 14
    not modelled or STOP; 136 held words (106 not run by a pinned run).
  - Decisions word-scoped in `synth_code.py`: value_to_tag at 1ead (tag
    := value & ff), shift_left at 1aeb, four FORMS by nano-code; 14
    injections (4 harness-side, 10 model), all discriminating. No pinned
    run moved. All three F3 SYNTHETIC harnesses: 55 kinds, 933 cases.
  - FINDINGs: 2430 writes hash_on_constant's A[x] back with the MRB off
    (VPIM writes nothing); predicate_to_code makes the 3-vector for a
    negative Arity (manual: an exception; candidate). Against pimm.py:
    new_instruction takes Tags 4-1f, hash_on_constant compares values only.
  - Remaining: `new_module`, `apply`, `code`, `module`,
    `code_to_predicate`; atom's S-stage dispatch at 3abe.
- **Progress, family (H), first and second milestones (2026-12-06,
  SYNTHETIC; `ref/pu/readme/family_h.md`).** `ref/pu/synth_shoen.py`
  with `ref/pimf/shoen.py` (VPIM, PIMOS); every decision applied at run
  time (`apply_famh`), no pu.py / setup.py / BSV edit, no pin moved.
  - save / restore (the register save area at (10 : 1100), PLACEMENT),
    current_processor, current_node, calculate_priority_from_current
    (both arms equal), system_timer (held only: hardware registers 10 /
    3a); start_shoen, allow_shoen_resource_report, add_shoen_resource and
    raise classified by VPIM's checks.
  - 10 kinds, 83 cases, 34 equal, 6 exc-equal, 32 class-equal; 202 held
    words, 146 run by nothing before (137 on 6107fba6, past family (E));
    14 injections OBSERVED. All four F3 SYNTHETIC harnesses: 72 kinds,
    1279 cases.
  - FINDINGs: the processor / node outputs keep the cells' tags (VPIM
    stamps INT); raise waits for Info (VPIM: Tag only).
  - Left: create_shoen (STOP 1699), enqueue_goal_to_processor (ODPF 1 /
    ODSF 3 set-up), set_timer (22:FF decodes to modname_to_module),
    to_processor (pimm.py's own opcode, nothing held), 0d89's unbound arm
    (0de2).
- **Progress, family (G), first milestone (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_g.md`).** Data, unify and wait, the kinds with no
  family: `tag_and_value`, `get_integer`, `read_atom`, `mark_element` in
  `ref/pu/synth_data.py` against `ref/pimf/data.py`.
  - Result: 4 kinds, 60 cases, 41 equal, 12 FINDINGs, 1 OPEN, 6
    UNREACHED / STOP; 84 held words.
  - FINDINGs: mark_element does not mark an atomic element and turns an
    MRB-on one off (VPIM's atomic policy; PDSS marks it); get_integer
    through an MRB-on path binds {INTx, c16} (row 1, 3844; PDSS agrees,
    VPIM gives INTo).
  - OPEN: read_atom passes an integer of the atom's number (3438 CNDF 5
    on the values).
  - Decisions word- or kind-scoped in `synth_data.FAMG_*`; two new inert
    pu.py sets, `TTV_STAMP_WORDS` (18dd) and `DEREF_SETUP_WORDS` (3439).
    22 injections, all discriminating. No pinned run moved.
  - `unify_step` is pimm.py's stub (22:01, not in the decode table).
  - Second milestone: wait_list, wait_vector_0, wait_vector,
    wait_constant, get_constant, jump, diff. Together 11 kinds, 114
    cases, 87 equal, 13 FINDINGs, 4 OPEN, 10 UNREACHED / STOP; 176 held
    words; 34 injections. New FINDING: get_constant through a REFx binds
    {ATOMx, C}. New OPEN: wait_constant and diff compare an integer and
    an atom of the same number equal (CNDF 5 on the values); get_constant
    copies a constant cell held MRB-on with its tag (VPIM turns it off).
    147 of the 176 words run by no other run (`synth_data.py --new-words`).
  - Remaining: put_vector (STOP 320c shift_left / 320d select d EM1 1e,
    not decided in pu.py), read_eagerly, unbound.
- **Progress, family (F), first milestone (2026-12-06, SYNTHETIC;
  `ref/pu/readme/family_f.md`).** `ref/pu/synth_float.py` runs 23:E6, 23:FC
  (compares and conversions), 23:FD (+ - * /), the bodies 22:CE / 22:CF,
  and 23:6E's fail arms on non-extended operands. The model is
  `ref/pimf/float.py`.
  - Result: 26 kinds, 435 cases, 407 equal, 26 FINDINGs, 1 STOP, 1 not
    decided; 493 held words; 14 injections, all caught.
  - No FPU chip: IEEE single on the integer ALU (unpack 367f / 368d,
    classes 3666-367e, PRIORITIZE 37d7-37de, pack 369b-36a2).
  - FINDINGs against pimm.py, resolved 2026-12-07 (owner "Match the
    firmware", "Change both now": pimm.py, pimf and PimmFBox follow the
    held words; synth_float FINDINGS {}, 433 equal; the float piece of
    F5 pulled forward). They were: ties round away
    from zero (369b / 369c); a NaN fails every compare (35fa-35ff ->
    36a7) and propagates through + - * / (36ca -> 37cc); inf = inf fails
    (3671 -> 35f9-35ff); -2^31 to integer fails (363a-363c). The NaN
    propagation differs only from an OURS choice in pimm.py; the held
    words agree there with IEEE, the manual and VPIM (family_f.md
    "FINDINGs, oracle by oracle").
  - New inert pu sets `LOAD_JR_WORDS`, `JR_PLUS_N_WORDS`,
    `MCF_LC_ALF_WORDS`, `ALF_CARRY_WORDS`; every decision word-scoped in
    `synth_float.FAMF_*`. Left: the extended float itself.

**F4. The counted run.**
- The microcode from the start through the link and go, compared at
  routine boundaries against the model, with the real `ipl:boot0` /
  SCSI route instead of the bench bind at 1157.
- Profile the engine first: a per-word decode cache, and the
  written-cells compare.
- Check: the boot milestones and final heap terms of
  `docs/pu_microcode_plan.md` U3, and the console's "Shell>>".
- This closes U3 and, with the held console processor's start, P5b.
- Status (2026-12-08, first milestone, `ref/pu/readme/f4.md`):
  - **The profile.** The engine ran about 100k words/s. The time went to
    whole-memory compares and `deepcopy(pu)`. The fixes:
    `pu.changed_cells`, the per-word decode cache, `PU.__deepcopy__`,
    and kl1_entries / TGT built once. Every pu-consuming suite output is
    byte-identical. u3e_ipl takes 4.0 s of CPU (was 12.4), and
    u3e_merger, u3e_packet and synth_check are faster too (numbers in
    f4.md).
  - **The counted run (`ref/pu/f4_count.py`).** Held ipl:boot0/0 runs
    from u3e's held boot, the bench goal removed (OURS: boot0 is the
    entry, not stadr's boot/0). The held words' state is carried, and
    pimf is compared at every boundary, R / A / the written cells /
    W1f / istr / flags / next pc.
    - 71 instructions matched (22 kinds, 756 words). pimf's order
      equals pimm.py's on all 71.
    - STOP 71 `string_operation` (no set-up form, no pimf routine).
  - **Read on the way.** new_string past 7 cells: 1f07 shift_left, 1f08
    prior, 1f09 jr, 1f0a goto jr (INFERENCE, word-scoped, as family
    (B)'s twins). 17 cells take (10 : 0a)'s 32-cell record.
  - **Not reached.** u3e's 475, the atom supply (decision 5; first
    new_atom at pimm.py 61,255 on this route), the SCSI device, "Shell>>".
    This run does not answer decision 5 yet.
  - **What is left to 61,255** (`f4_count.py --census 62000`):
    - 118 firmware kinds in all;
    - 11 lack a set-up form or a pimf routine, 138 instructions:
      string_operation, enqueue_goal_to_processor, put_vector,
      read_eagerly, get_atom[..], put_nil, get_nil, put_marked_variable;
    - pimf arms not yet run raise on top of that;
    - pimm.py's own suspension stubs make its order differ from pimm.py's
      374 on.
  - **Open owner decisions.** The boot0 entry (OURS), and applying every
    F3 family's SYNTHETIC readings in one run.
- Status (2026-12-08, third milestone, `ref/pu/readme/f4.md`):
  - The counted loop is near the engine: `PU.run` is 75% of it on
    boot0's short instructions and 93% on long ones (84k words/s against
    the engine's ~105k). The ~400/s was u3e_ipl's harness (`--bench`).
    No speed change; f4_count's outputs byte-identical (7 commands, --bench by its rate only,
    vs 77267334).
  - Segments (`ref/pu/f4_segments.py`, decision 1, MODEL-STARTED from
    pimm.py's census route `census_shell/route.py`, which reproduces the
    census's marks exactly): the held words and pimf start at a goal
    start from a projection of pimm.py's state (OURS rows in f4.md);
    the gate: segments at 0 and 74 equal the carried run.
  - Sweep, one route pass: the first start of all 1,501 goal codes:
    1,187 GAP, 187 DIFF, 127 START-LIMIT, 135 rows in
    `ref/pu/f4_segments_distinct.tsv`. Top: read_variable_without_deref
    (no routine, 164), switch_on_non_atom (125), wait_vector_N on a REF
    (84 + 64 + 36), switch_on_constant through a REF (64), wait_atom
    (55), collect_value (54). Plus 201 spread starts
    (`ref/pu/f4_segments.tsv`).
  - Fixed: one REFx hop in the guards (pimf `guards.refx_value`: a LIST
    marked x, INT / ATOM left o; HELD from segments).
  - Estimate: 10 to 14 milestones to a B2 counted "Shell>>" (uncertain:
    the median segment matches 1 instruction).

**F5. Bluespec catch-up and U4.**
- `PimKl1Pu.bsv` takes the decided rules in batches. Bluesim lockstep
  runs on census samples per kind.
- Then the swap: `mkPimmExec`'s sequencer replaced by the held WCS
  (U4).
- Status (2026-12-08, first batch, `ref/pu/readme/u4a.md` "F5 first
  batch"): the harness-filled readings (F3 families, F4, decision 8's
  BLT rules) are in `PimKl1Pu.bsv`, their word lists generated into
  `PimKl1PuWords.bsv` and gated by a MODE register the recorder sets from
  pu.py's own sets. New lockstep runs na_run, f4_count, f4_boot,
  f4_seg (13 segments since F4's fourth milestone) and the on-sweep: 22
  runs, every word and stop equal; image-2 coverage 1220 -> 1724.
- Status (2026-12-09, second batch, `ref/pu/readme/u4a.md` "F5 second
  batch"): the packet group (`u3e_packet.admitted`: DR with WRBF, MCF 30
  '++ sr', JMPF 8 on cond tag0, the flag exsw02) is in `PimKl1Pu.bsv`
  under MODE bit 2; u3e_packet's 8 probes are lockstep run `pkt` (1378
  words, its 3 stops equal): 23 runs, every word and stop equal; image-2
  coverage 1724 -> 1893 (1945 merged with F4 fifth, 1776 there). The unmirrored fam mechanisms are still reached
  by no lockstep run (only the sweeps); they wait for a run that reaches
  them (F4's later segments), then U4's swap.
- Status (2026-12-09, U4's swap begun, `ref/pu/readme/u4b.md`): a staged
  swap, the hand-written arm kept as the default build and the oracle.
  Stage 1: put_value / put_integer / put_atom / put_nil (22% of the census
  instructions) run on the held WCS in the PIM/m core behind `PIMM_U4B`
  (`bsv/PimmUBox.bsv`), byte-identical on every lockstep bench
  (`bsv/run_u4b_compare.sh`). Next, stage 2: set_* / write_* (a write-only
  CU adapter, the argument record projected onto `PimmRegs.a`).
- Status (2026-12-20, third and fourth batches,
  `ref/pu/readme/f5_machine.md`): **the held microcode boots ipl:boot/0 to
  `Shell>> ` in Bluesim.** `bsv/PimKl1Machine.bsv` puts the D, A and S
  stages around `mkKl1Pu`; the instructions come from the memory, not a
  tape. One run from instruction 0: 200,226,415 instructions,
  1,094,520,003 microinstructions, 219 kinds, equal to ref/pu (registers,
  flags, every cell, the devices' log) at its 229 checkpoints and at the
  idle stop, in 38 minutes. The PU mirrors every reading the route uses:
  all 5049 of its held words also ran in checkpoint segments. Still not
  Bluespec: the memory (a C store) and the devices (the FEP model in
  Python, at the idle goal). Next: the memory unit behind a split-phase
  `PuMem`, then the FEP's SCSI side as a bridge on the machine's own bus.
- Status (2026-12-22, F5 CU, `ref/pu/readme/f5_cu.md`): the CU in Bluespec
  (`bsv/PimKl1Cu.bsv`: 1 K-word I-cache, 4 K-word D-cache, direct-mapped,
  4-word lines, store back, write_stack) under the PU, split-phase; the
  boot to `Shell>> ` through it equal to ref/pu at every checkpoint and the
  stop (I 98.3% hits, D reads 93.4%). Main memory behind it is still the C
  store. Next: the PU pipeline, D/A/R/S/E at one microinstruction a 65 ns
  cycle (owner, 2026-12-20).
- Status (2026-12-24, F5 pipeline second step, `ref/pu/readme/f5_pipeline.md`):
  the PU in stages since 2026-12-22 (E a microinstruction a cycle, D ahead);
  now R and S overlap E behind an interlock on the registers and cells they
  read (thesis p. 127's interlock flags, LKF not decoded) and rf_lock. The
  boot to `Shell>> ` equal at every checkpoint and the stop, 2.169 Bluesim
  cycles a microinstruction (2.456 before; 8.54 on the F5 CU alone).
- Status (2026-12-25, F5 CU Harvard step, `ref/pu/readme/f5_cu.md`
  "Harvard"; owner's "yes" the same day): the I-cache serves beside the
  D-cache (thesis pp. 121, 142; Giho 65(6) p. 606) over a shared main
  memory, a D miss first when both miss (INFERENCE). The boot to `Shell>> `
  equal at every checkpoint and the stop, 2.041 Bluesim cycles a
  microinstruction (2.087 after the instruction-boundary step).

**F6. U5, the same method for the PSI-III.**
- The higher-level model is `psi/`'s KL0 machine.
- Decode `sysidat` (KL0 decode table) and `sysinit`, then run held
  SIMPOS KL0 code on `syspsi` against `psi/`.
- It can start beside F3 if a slot is free, since it uses a different
  oracle.
- Status (2026-12-06, first milestone, `ref/psi3/README.md`): sysidat
  decoded (the KL0 half of `pimm.MEkbn`'s decode table, 496 of 512 equal,
  index class << 8 | opcode, pinned by `ref/psi3/sysidat.py`); held
  KL0 instructions of the six held packages run on syspsi against
  `psi/kl0.py` (`ref/psi3/kl0_check.py`): 7 kinds, 473 samples, 387
  equal, 0 differ, 86 STOP; `draw_box/7` (paragraph) 32 of 32 in
  lockstep, STOP at `get_list`.
- Status (2026-12-07, second milestone, `ref/psi3/README.md` "Second
  milestone"):
  - The KL0 tag table is decided by measurement: sysinit 5280, column
    7 - TDPF. 184 of 184 case_branch bytes land; no other candidate
    does.
  - multiply_constant, divide_constant and get_integer were added. The
    multiply and divide routines take their image-2 twins' readings,
    word-scoped. Over 10 kinds: 559 held samples, 432 equal, 0 differ,
    127 STOP.
  - A SYNTHETIC sweep of 15 cells, 9 kinds, ran 686 cases: 474 equal
    and one FINDING in 98 cases: a 32-bit overflow traps at 682c, where
    `psi/kl0.py` computes an unbounded integer. In 114 more cases
    kl0.py refuses (a divide with a negative operand, or by zero); the
    held words truncate toward zero (99), trap (11) or STOP (4).
  - 31 injections (4 of them rival readings), 29 caught; `div_alf_ovf_false` is not discriminated.
  - syspsi addresses 32K words (no address bit 15 anywhere). Integer
    multiply / divide are microcode loops, not the FPP the thesis
    p.130 names. Int-to-single appears to round in microcode (read,
    not executed: INFERENCE; tie rule open). Whether float arithmetic
    uses the FPP is not decided.
  - Next: environment / choice-point frames and the S-stage dereference
    (KL0 ref / undef tags).
- Status (2026-12-08, third milestone, `ref/psi3/README.md` "Third
  milestone"):
  - Decision 6 done. `psi/kl0.py` integers trap beyond 32 bits
    (`kl0.Trapped`), and divides truncate toward zero, a zero divisor
    trapping. The SYNTHETIC sweep has 16 cells and 712 cases, all 712
    equal (was 474 equal, 98 FINDING, 114 refused). Each trap is matched
    by the held words' W16 code (6 overflow, 9 zero divisor). One CSP
    census row moves from refused to exception. The census is unchanged
    (559 / 432 / 0 / 127).
  - No syspsi or sysinit word accesses the EDR, the FPP's path on the
    PSI/UX (MEASURED: 0 of 32,768 and 0 of 8,286; field values from the
    held rassy; the path is PRINTED, IPSJ ARC 91-7). Float add /
    multiply / divide enter microcode at 4000- / 40ea- / 4145-. So the
    FPP is not used (INFERENCE).
  - Int -> single was executed on the held words: 19 of 22 equal, 3
    FINDING. A tie rounds half away from zero; kl0.py rounded half to
    even. Changed by decision 7 (2026-12-08): 22 of 22 equal.
  - get_integer stays 7/47. The 40 STOPs bind an unbound variable: KL0
    tags 4 / 5 go to `unify_write` (INFERENCE), whose CCF 1b rule is
    undecided.
  - 41 injections, 39 caught; `div_alf_ovf_false` is now discriminated.
- Status (2026-12-10, fourth milestone, `ref/psi3/README.md` "Fourth
  milestone"):
  - Census 562 / 435 equal / 0 differ / 127 STOP (master fbc81b48) ->
    550 / **492 equal / 0 differ / 16 FINDING / 42 STOP**. SYNTHETIC
    712/712 and NtoSFL 22/22 unchanged. 52 injections, 50 caught.
  - get_integer 7/47 -> **47/47**: unbound variables bind on the held
    words. rassy's `unify_write mar1 mdr2` is CCF 1a (not 1b) and is
    read as a write of MDR2 at the old MAR1, word-scoped to 0012 / 0014
    (INFERENCE; the rule on the cell's old contents stays open, and
    ref/pu's 203a CCF 1b is not settled). 002e is the WAM's conditional
    trail push (CNDF 1 carry against R12 / R13; kl0.py trails always: a
    declared difference). Four arms per sample (gundf / lundf x above /
    below the boundary), all equal.
  - The KL0 tags 4-7 (gundf, lundf, ref, hook) and 0a (flt): kl0_tag's
    pairing and GINT's TGT column 6 agree. The harness now records each
    variable's state at the instruction (it read it after the workload).
  - S-stage dereference stand-in (OURS): add 61/61, add_constant 48/48.
    New kind get_nil 25/25 (nil = atom 0, INFERENCE).
  - FINDING (16): an unbound operand of subtract / subtract_constant /
    divide_constant: kl0.py refuses, the held words take 682c with W16
    2. Owner decision (not covered by decision 6); recommended: kl0.py
    traps with code 2, as for overflow. kl0.py unchanged.
  - Next: environment frames (GVARP 0450 tests for gundf in a register),
    get_list, get_short_constant.
- Status (2026-12-10, fifth milestone, `ref/psi3/README.md` "Fifth
  milestone"):
  - Census 550 / 492 equal / 16 FINDING / 42 STOP -> 590 / **550 equal /
    0 differ / 0 FINDING / 40 STOP**. SYNTHETIC 712/712 and NtoSFL 22/22
    unchanged. 65 injections, 61 caught.
  - Owner decision (2026-12-10, recommended option): `psi/kl0.py` raises
    `kl0.Trapped('illegal_input')`, code 2, for a non-number operand of
    blt 40-49 (`Machine._num`). The 16 FINDING are equal. It is MEASURED
    for an unbound operand of 8 kinds (12 cells, pinned). The name, blt
    44 / 47 and bound non-numbers are INFERENCE.
  - Ripple, pins re-explained: 31 CSP rows, 18 paragraph rows (test_kl0,
    espc behave) and 1 FEP row moved refused -> exception.
    `espc.behave` records an exception. The MENDELS tape is identical (251
    exchanges).
  - get_variable_t 29 -> 71/71. A register holds a variable as {ref 6,
    its cell}: read from put_variable's own stamps 0811 / 0812 / 0c00 /
    0c14 (INFERENCE). A non-variable is no variable tag at 0454.
  - get_list (write mode) is new. The gundf arms are equal (bind, trail).
    The lundf arms STOP at 0032 on 002c's COND (MDR2 not set under get_nil's
    form; GLIST's OS1F / ODSF / EMO1 differ from GNIL's): an
    open reading.
  - Correction: DFF counts the A registers an entry writes. It is not a
    dereference flag.
  - Next: get_list's lundf COND; GVARP / ALLOC (environment register);
    get_short_constant (the pool string form).
- Status (2026-12-10, sixth milestone, `ref/psi3/README.md` "Sixth
  milestone"):
  - Census 590 / 550 equal / 40 STOP -> 736 / **736 equal / 0 differ / 0
    FINDING / 0 STOP**. SYNTHETIC 712/712 and NtoSFL 22/22 unchanged.
  - get_list 0 -> 40/40 (owner decision 2026-12-10, the recommended
    option: find the evidence first). 002c's ALU reads MDR2 as it stood
    before the word. That is MEASURED on image 2 by `ref/psi3/alu_old.py`:
    the rival "the ALU sees the same word's S1 load" moves a pinned KL1
    run on six MDR2 words (1da1 is 002c's shape) and on 40 of the 61
    such words executed. The S stage loads MDR2 := R(10 | EMO1) = R12,
    carried from enqueue_goal_external (the one KL1 entry with OS1F 2 and
    ODSF 1), nano-scoped: INFERENCE. "The ALU sees the heap top" is
    refuted (`glist_alu_new` DIFFERs).
  - get_variable_p 146/146 (new) with Y traced from the model's frame;
    its address R10 + y is OURS and not discriminated.
  - DBGF: breakpoint / GEVC (PRINTED, thesis p.143 / p.113); 0452 /
    0456 run with the bit cleared (INFERENCE, word-scoped).
  - get_short_constant is read, not run. The code area's address against
    the heap decides 0242's sign arm: open.
  - `psi/kl0.py`: a refused before- or after-demon refuses loud
    (`with_refused_demons`, the brief's recommended option).
  - Decision 18 numbered (below).
  - Next: allocate's run (the environment register), unify_variable_t,
    get_short_constant's code area.
- Status (2026-12-11, seventh milestone, `ref/psi3/README.md` "Seventh
  milestone"):
  - Census 736 / 736 equal -> **955 / 955 equal**, 0 differ / FINDING /
    STOP; 16 kinds. SYNTHETIC 712 -> 1,112, all equal.
  - allocate is run on the held words (215 samples): a 4-cell header,
    then n cells {lundf, itself}, R10 := Y0. So get_variable_p's Y cell
    R10 + y is MEASURED (was INFERENCE / OURS); GVARP now writes into the
    cell allocate laid, and the R1d / offset rivals DIFFER.
  - blt f4 / f5: their non-integer arms are LESST's / noLESST's word for
    word but for branch targets (MEASURED, `--cmp`). `psi/kl0.py`'s f4 /
    f5 now compare as blt 66 / 67 (floats by value: blt 66's INFERENCE).
    The integer arm is run (the else byte from the IR). utter's repair
    route moves from fts##estimate @359 to blt 39 FRSTloc in qxt.
  - get_short_constant: run to 0317 / 031a (CCF 18 / 1b not modelled).
    0242's sign arm binds the younger cell, so the code area must lie
    below the variable cells (INFERENCE from function): an owner question.
  - Next: get_short_constant's unify_write, unify_variable_t, the f4
    non-integer arm.
- Status (2026-12-11, eighth milestone, `ref/psi3/README.md` "Eighth
  milestone"); owner decisions 19-21 below:
  - Census 955 / 955 equal -> **999 / 999 equal**, 0 differ / FINDING /
    STOP; 17 kinds (+ get_short_constant 44/44, every held sample).
  - get_short_constant runs on the held words with the code area below
    the variable cells (decision 19). CCF 18 / 1b read as writes at the
    old MAR1 / MAR2 (the CCF 1a family; 18 run, 1b read), 0316 / 031e's
    COND := sw00 although they are JMPF 1 words (otherwise the trail is
    never pushed), 0203 / 0205's carry as 0012 / 0014's. The variable is
    bound to {ref, the pool cell}. Seven new injections DIFFER or STOP;
    the eighth is the rival below.
  - NOT decided by the census: the rival "0202 / 0204 form a TDAR too"
    (the same JMPF 1 exception) sends a constant to the tag-indexed bind
    rows 0248-024d (CCF 1a, the variable bound to the pool word itself);
    it runs equal on all 44 (`gsc_tdar_pool`). Open decision.
  - blt 39 FRSTloc (decision 20): witness qxt lib.esp new_obj_term_cell/2
    (KNOWN-PLAINTEXT); name HELD (syspsi mnemonic, cil_kl0.esp wrapper);
    a location term PRINTED (Giho 8609 p16). Rows blt 39 first_location
    and 2d set_location_element, blt 25's location arm (syspsi LOCelm),
    `kl0.Loc`. utter's repair route runs on through qxt (the turn's
    m_content / m_gen terms) to tour##sancho_driver, which fails to
    create font:kanji_28.font; the turn backtracks and the session idles
    at the situation menu.
  - The f4 / f5 two-float arm stays open (decision 21).
  - Next: the 0202 TDAR decision; unify_variable_t; kanji_28 for utter.

## Decisions (owner, 2026-12-05, in-session)

1. **Mid-boot starts count as evidence**, labelled MODEL-STARTED; the
   counted from-the-start run (F4) stays the U3 check. ("Yes")
2. **The Bluespec mirror is batched at milestones** (F5), not per step
   ("Batch at milestones"); this replaces 2026-12-02's "batching not
   approved".
3. **Up to three pim agents at once** for this phase ("Allow 3"; the
   rule was two, 2026-11-30).
4. **Past u3e 1150, `ref/pimf/` is the order oracle** (owner,
   2026-12-05, "Do recommended"): `pimm.py` drops goal priority
   (pimm.py:3042), so past the first real goal switch its census
   indexes are not the firmware's order. u3e and routine_check past
   1150 follow pimf's own run and sample by kind+shape. `pimm.py` and
   `bsv/PimmStages.bsv` stay as they are; whether pimf replaces
   `pimm.py` in the core's lockstep is decided at U3 close.
5. **Past u3e 475, the atom supply comes from F4's real route** (owner,
   2026-12-08, "Do recommended"): `pimm.py` does not model the
   3000-33ff supply (option a); u3e past 475 is checked on the real
   `ipl:boot0` / SCSI route of F4 (option b). The writer of 3000-33ff is
   still sought (F3 (C) leftovers).
6. **`psi/kl0.py` integers follow the firmware** (owner, 2026-12-08, "Do
   recommended"; same rule as floats, 2026-12-07): a result beyond 32
   bits takes the overflow exception the held words take at 682c,
   instead of an unbounded integer (F6 FINDING, `ref/psi3/README.md`).
7. **`psi/kl0.py` int-to-single ties round half away from zero** (owner,
   2026-12-08, "Do recommended"), as the held syspsi words do when executed
   (F6 third milestone, `kl0_check.py --floats`, 22 cases). Evidence label:
   MEASURED on the held words, under four word-level readings that are
   INFERENCE (prior 1d5e, shift_left 1d60 and 1e7f, carry 1e90); not OURS,
   and not independent of those readings. kl0.py's round-half-to-even
   disagreed on 3 cases before the change. **Done (2026-12-08)**: blt 6c
   calls `Flt.of_int`; `--floats` 22 equal, 0 FINDING; held census
   unchanged (559/432/0/127); float arithmetic (`Flt.of`) stays half to
   even, OURS (`ref/psi3/README.md` "Decision 7").
8. **An OURS value at 32d2, the builtin table's new_atom entry** (owner,
   2026-12-08, "OURS value"). 3000-33ff is the KL1 builtin table (held
   reader: `pimmcsp` make_builtin_table; 2d2 = newatm); no held code writes
   it. Decode what 4e88-4e92 do with the word first, then lay the
   least-committal value they accept, labelled OURS, with an injection;
   keep searching for the writer (candidates: the patch file
   `pimm_patch.com` that the held `boot.init` names, the real machine's
   INIT `.mbn`; neither held). **Done 2026-12-08** (`ref/pu/u3e_blttbl.py`,
   `ref/pu/readme/u3e.md` "decision 8"): an entry is MRB << 24 | inputs
   << 20 | outputs << 16 | V (the firmware's run and the CSP's get_type
   agree on the split; the counts from PIMOS's compiler table); 32d2 :=
   {INTo, 00010000} and the D-code cell 3d2 := {COD, 2d2} laid OURS in a
   probe (rows in `ref/pu/readme/boot_assumptions.md`); new_atom runs to
   its end and defers the atom. A patch `.com` is a CSP command file
   whose `change` can write any of these cells: capability, not evidence.
9. **The counted run's entry** (owner, 2026-12-08): `ipl:boot0/0` now, as
   an OURS boot assumption; teach pimf the two-reference chain that stops
   stadr's own entry `ipl:boot/0` at instruction 3, then move the entry
   there.  **Status (F4 second milestone):** the chain is taken (0da3
   ADF 3, INFERENCE); boot/0 runs to 27 and stops at create_shoen, so the
   entry stays boot0 until create_shoen is modelled.
10. **`apply_families`** (owner, 2026-12-08): every F3 family's set-up
    forms and word-scoped readings are applied together in the counted
    run, and each family's own runner must still pass with them on.
    **Status:** `f4_count.py --families-check` (in run_tests.sh): all six
    runners pass; synth_scsi's held words run further on two pins (words
    373 -> 380, unit 7's stop 4690 -> 46be), pinned as FAMILY_MOVED.
11. **Code 210** (owner, 2026-12-09): the merger's vector / out_input
    goal is {COD, 210} (3d6d's immediate) and no held source gives the
    code there, so pimm.py's `$merger_unify` (get_value 0, 1; proceed) is
    laid at 210 as OURS (`f4_count.code210_words()`, a row in
    `ref/pu/readme/boot_assumptions.md`, injection `code210_unlaid`), as
    decision 8 did for 32d2.  **Status (F4 sixth milestone):** with pimf's
    merger vector arm (`unify.merger_vector`) boot0 runs 257 -> 266 and
    stops at enqueue_goal with the slit event pending (the held words
    alone stop at 4c08, shift_left); the goal at 210 is on the goal stack
    but not yet dispatched, so `code210_unlaid` is not yet caught.
    **(F4 seventh milestone):** the slit event read (4c08, 4ce4-4ce5):
    the goal at 210 is dispatched at 274 and `code210_unlaid` is caught
    (boot0 stops at 275 without it); boot0 runs 266 -> 377 and stops at
    scsi_command (the device: test_unit_ready's command to the FEP).
12. **The D-code table cell 3f1** (owner, 2026-12-09, "search, then
    OURS"): raise's 4ef2 read [R0c + R01] is the D-code table
    [300 + index] (4ef0's immediate 300, the table decision 8 laid 3d2
    in), index f1 = the CSP blttbl's `apply` (2f1); raise and
    create_shoen both enqueue an apply goal through it (VPIM's
    f_Raise_Sub, `f_DcodeEnqueue2OpeWithoutParentInfo_II(BLT_B_APPLY,
    ..)`). Searched: PMPSI.DIR (pimm.MEkbn, sysidat, sysinit, syspsi),
    the PIMOS sources, VPIM, PDSS, the CSP listings; no PIM/m writer of
    300-3ff is held (sysinit's 58e0 block has PSI-III 00:00010400 at
    3f1; kl1kp.kbn, pimm_patch.com and VPIM's D-code loader are not
    held). So 3f1 := {COD, 2f1} is laid as OURS in the decision-8 form,
    the code cell 2f1 itself NOT laid (`f4_count.DCODE_APPLY`, a row in
    `ref/pu/readme/boot_assumptions.md`, injection `dcode_apply_unlaid`).
    **Status (F4 eighth milestone):** ipl:boot/0's create_shoen runs to
    its end on the held words (423 words; f4_count pins it); the pimf
    routine and raise's pimf arm are not yet written (ref/pu/readme/f4.md).
    **F4 ninth:** pimf's create_shoen written (OBSERVED, matched at boot/0's
    27 and three sweep segments); boot/0 27 -> 33; raise's arm still not.
    **F4 tenth:** the dispatch under another foster parent (2250) and
    ^Shoen read as a SHREC (3363 unstamped, as 3346): boot/0 33 -> 44,
    stop start_shoen (accepted; pimf has no body past it). raise probed
    only: the held words build the apply goal {GOAL, 2} on {COD, 2f1} and
    stop at 1a5a (a read of W1b never set); pimf's arm not written.
13. **The FEP reply on the held path** (owner, 2026-12-09, "Held path";
    option 1 of f4.md's eighth milestone §4): boot0's scsi_command at 377
    (test_unit_ready to unit 7, the FEP) goes through the firmware's own
    packet builder into the held CSP's network buffer, the held CSP's
    pseudo_scsi_handler reads it, and the reply comes back by the
    firmware's receive path (multi-packet queue -> CSP -> read buffer ->
    46eb), the existing answerer (`ref/pimm/fep.py` Fep.command, which
    `psi/fep_bridge.py` inherits) giving the status; no second answerer.
    **Status (F4 ninth milestone):** the held network table laid
    (`f4_count.net_words`, a boot_assumptions row); the held words write
    both command packets and pimf matches them (`ref/pimf/scsi.py`
    fep_command), boot0 377 -> 378; the held CSP reads the two packets
    back (`psi/csp_to_fep.py`) and stops before the device: pseudo_scsi
    initialize/1 refuses in kl0 (a ptf constant). No reply is made yet;
    boot0 does not wait on it before its new stop (ref/pu/readme/f4.md).
14. **"Do recommended"** (owner, 2026-12-10; the F4 eleventh milestone's
    five items): (1) apply decision 8's builtin table (BLT_RULES) on the
    counted run and write pimf's deferred-atom arm for new_atom's slow
    path; (2) raise per decision 12's pattern: search for 2f1 and decode
    the 1a5a stop; if nothing is found, lay 2f1 as OURS with a row and an
    injection, then write raise's arm; (3) model start_shoen in pimf from
    the held words, taking 1464's EM1 + EM2 constant reading (word-scoped,
    labelled, an `off_` injection); (4) mirror 2216 END_PENDING_FRAMES in
    Bluespec, so lockstep does not rely on pokes for it; (5) if there is
    room, the kl0 ptf constant at pimscsi##pseudo_scsi @565.
    **Status (F4 eleventh milestone):** (1) done: boot0 896 -> 1589;
    (3) done: boot0 -> 1592, boot/0 44 -> 47, both stop at proceed on the
    packet event (pstr bit 20); (4) done: END_PENDING_FRAMES, with
    start_shoen's VALUE_TO_TAG_WORDS and DR_PREV_ALU_WORDS, mirrored;
    (2) 2f1 NOT laid: a FINDING says the D-code needs a second cell, which
    collides with index f2 (raise), so this needs an owner decision; the
    arm is not written; (5) checked only: kl0 still refuses at @565
    (ref/pu/readme/f4.md, eleventh milestone).
15. **2f1 stays unlaid** (owner, 2026-12-10, on the F4 eleventh
    milestone's FINDING that an apply-then-proceed D-code at 2f1 needs a
    second cell, colliding with 2f2 = raise's): code cell 2f1 stays
    UNLAID; raise's pimf arm waits until boot0 reaches raise under a child
    foster parent on the real route (not the root's 1a5a restore exit).
    **Status (F4 twelfth milestone):** nothing laid at 2f1; neither
    counted run reaches raise yet (both stop at proceed on the
    %supply_resource packet, past the packet event arm and
    add_shoen_resource: ref/pu/readme/f4.md, twelfth milestone).
    **Status (F4 thirteenth milestone):** nothing laid at 2f1. Both
    counted runs now STOP AT 2f1 itself: the proceed that runs
    %supply_resource resumes the child foster parent's parked goal, the
    apply goal create_shoen made ({COD, 2f1}), and dispatches it under the
    child C (boot0 1680, boot/0 126: "the instruction cell 000002f1 never
    written"). Raise is not reached; the child's route needs 2f1 first, so
    decision 15 now blocks the child's start itself, not only raise's arm
    (an owner question: ref/pu/readme/f4.md, thirteenth milestone §4).
    **Status (F4 fourteenth milestone):** superseded for 2f1 by decision
    17 (2f1 laid as an OURS apply instruction); 2f2 (raise's cell) is
    still not written. Neither counted run reaches raise: both stop in
    the packet event arm with seven packets in the ring (boot0 1878,
    boot/0 1805). Raise's pimf arm still waits for the real route.
    **Status (F4 fifteenth milestone):** 2f2 still not written and raise
    still not reached: both runs go past the seven packets, through
    allow_shoen_resource_report and the switch to the running child
    foster parent, and stop at new_atom's deferred goal's code cell 2d2
    (boot0 1947, boot/0 1973), unlaid by row 3d2 (an owner question in
    decision 17's form: ref/pu/readme/f4.md, fifteenth milestone §4;
    decided as decision 18).
16. **(10:9) and the five-bit JR** (owner, 2026-12-10, "recommended", on
    the F4 twelfth milestone's two open items): (1) keep (10 : 9) as an
    OURS seed (`f4_count.CELL9_VALUE` {INT, 0}, the BOOT-04 row in
    `ref/pu/readme/boot_assumptions.md`); (2) accept the five-bit JR
    reading at 4848 (`pu.MULTIWAY_JR5_WORDS`, INFERENCE from the 32-entry
    table 4800-481f; `off_pk_dispatch5` not caught, listed). Neither is
    to be re-opened.
17. **2f1 laid as an OURS apply instruction** (owner, 2026-12-10, on
    decision 15's question): code cell 2f1 holds an OURS apply
    instruction (22:f1, args 0 1, pimm_stubs' encoding, as pimm.py's stub
    for apply), and its continuation is an OURS proceed placed at another
    address, NOT 2f2, so raise's cell is left alone: cell 212 (after
    decision 11's 210-211), reached by an OURS A-stage rule
    (`state.A_STAGE_NEXT`: the A stage at 2f1 sets R04 := {COD, 212}; the
    held A stage would give 2f2, and the held apply ends leaving R04 as
    the A stage set it). Both cells and the rule are rows in
    `ref/pu/readme/boot_assumptions.md`; injections `apply_unlaid` (the
    runs stop at 2f1 again) and `apply_cont_off` (the runs reach 2f2,
    never written). **Status (F4 fourteenth milestone):** done. The held
    apply 1aa6-1ad4 runs to its end on both runs with six word-scoped
    readings (`ap_*`), pimf's `f4.apply_1aa6` matches it, and the runs go
    on: boot0 1680 -> 1878, boot/0 126 -> 1805 (ref/pu/readme/f4.md,
    fourteenth milestone).
18. **2d2 laid as an OURS new_atom instruction** (owner, 2026-12-10, on
    the F4 fifteenth milestone's question, in decision 17's form): code
    cell 2d2 (decision 8's 3d2 := {COD, 2d2}) holds an OURS new_atom
    instruction (22:d2, argument A0, pimm_stubs' encoding, as pimm.py's
    stub), and its continuation is an OURS proceed at 213 (after 212),
    reached by the OURS A-stage rule `state.A_STAGE_NEXT[2d2] = 213` (the
    held A stage would give 2d3, opcode d3's D-code cell, never written).
    Both cells and the rule are rows in `ref/pu/readme/boot_assumptions.md`;
    injections `new_atom_unlaid` (the runs stop at 2d2 again) and
    `new_atom_cont_off` (the runs reach 2d3, never written). With them,
    the F4 scout's `beyond` readings (`ref/pu/readme/f4_ahead.md` section
    5), each word-scoped with an `off_` injection: 3364 in
    LONG_EM1_FREE_W_WORDS (`na_refill_w1d`), shift_left at 2225
    (`na_event_shift`) and at 1c22 / 1c24 (`na_suspend_shift`). Both
    counted runs are carried to the dispatch of the boot goal's own record,
    code {COD, 202}. Cell 202 is expected from the held CSP-built start;
    if it is not there, record it and stop. **Status (F4 fifteenth
    milestone, second part):** done to that point. boot0 1947 -> 2027,
    boot/0 1973 -> 2216, end memory 0 differ; both stop at the dispatch of
    the boot goal's record, and cell 202 is NOT written on either start
    state (the u3e state pu.py's boot builds, which stands in for the
    CSP-built start): recorded, the stop (ref/pu/readme/f4.md, fifteenth
    milestone, second part).

(F6's sixth milestone recorded its owner decision, kl0's `illegal_input`
trap, in its status line above without a number. So the numbers below
follow 18 directly, and nothing was renumbered.)

19. **Cell 202 := the idle goal** (owner, 2026-12-10, on the F4 second
    scout's question): an OURS `execute 0` whose label is 202 itself.
    VPIM's `dcode_idle_goal` (TM-1044 s5) is HELD-SOURCE for the clause;
    the encoding is OURS. It is not HALT and not proceed. The counted
    run stops `idle` when it dispatches 202 with no event pending. It is
    a row in `ref/pu/readme/boot_assumptions.md`. Injections:
    - `idle_unlaid`: the runs stop at 202 again, never written;
    - `idle_proceed`: the scout's other form; it is caught by
      `--unifier-cells`.
20. **The wake: an OURS boundary** (owner, 2026-12-10). On boot/0's first
    dispatch of 202, `f4_count.deliver_reply` sets pstr bit 19 and
    slit_check by hand. It also lays the FEP's TEST UNIT READY reply,
    whose bytes stay OURS under decision 13: two type-1d packets, status
    GOOD, then message_in COMMAND COMPLETE, in the frame OBSERVED on the
    send side. The writes go into the held PU and pimf alike, between two
    instructions. It is a row. Injections: `wake_off`, `wake_no_slit`,
    `reply_unlaid`. Not read: the `interrupt` condition and the network
    poll 0353-0366, which are listed as next (f4.md, sixteenth
    milestone).
21. **The D-code unifiers 21d and 212** (owner, 2026-12-10), both OURS
    bodies:
    - 21d: VPIM `_Dcode_vect_unifier` uni_v/3, the scout's 17 cells
      21d-22d.
    - 212: `jump 22f` and VPIM `_Dcode_list_unifier` at 22f-23b. The
      body sits at 22f-23b because 213 is decision 18's cell and 22e is
      named by a held immediate.
    - Decision 17's apply continuation moves 212 -> 214, a free low
      cell.
    - Rows in boot_assumptions. Injections: `unify_vector_unlaid` (boot/0
      stops at 21d) and `list_unifier_unlaid`. The second is NOT caught
      by either counted run, because neither unifies two lists. The
      SYNTHETIC `--unifier-cells` decode catches it.
22. **Only boot/0 is carried past 202** (owner, 2026-12-10). boot0 stays
    pinned at 202, now with stop `idle` at 2027.

**Status (F4 sixteenth milestone, ref/pu/readme/f4.md):** decisions
19-22 are laid. boot0 2027 -> 2027 (stop `idle`). boot/0 2216 -> 2986.
The new stop is put_reused_structure on a long vector (VECTo, size 7),
which is not modelled: pimf raises `Unreached` there, and the held
words' header writes there look misread (a FINDING).

23. **Read 31f5-31f7 before adopting the put_vector twins** (owner,
    2026-12-11, on the sixteenth milestone's FINDING 1). Before the four
    size-class twins (31b1 / 31b3 / 31b4 / 31b5) are adopted, read the
    address / data pairing at 31f5-31f7 (select d, the MAR2 writes) and
    resolve it; then model long-vector reuse in pimf and carry boot/0 on.
    A reading that held words cannot settle comes back as an owner
    question with a recommendation, not as a guess.
24. **Keep decision 20's hand-set wake for now** (owner, 2026-12-11).
    pstr bit 19 and slit_check stay set by hand. The `interrupt`
    condition and the network poll 0353-0366 are not read in the
    seventeenth milestone. FEP replies stay OURS (decision 13) and are
    laid, labelled, as the route needs them.

**Status (F4 seventeenth milestone, ref/pu/readme/f4.md):** decision 23
is resolved as a set-up gap: put_reused_structure's ODPF 3 start did not
load MAR1 for a vector held directly. With MAR1 := the vector
(`prs_odsf1_mar1`, INFERENCE), the held words reuse it in place in 3
words. The twins 31b1-31b5 are not needed and not adopted. The 31f5-31f7
pairing is read but UNDECIDED, because no route runs it. boot0 stays
2027. boot/0 goes 2986 -> 3827. The new stop is a body builtin's
suspension (new_string on an unbound Length). Its held words need 4d82's
constant, the builtin table's 32d4 and the D-code cell 3d4, none of which
has a held writer: an owner question.

25. **A standing rule for any suspended body built-in** (owner,
    2026-12-11, on the seventeenth milestone's question). When a body
    built-in suspends (the shared code 4d80-4dbc):
    - 32xx := the CSP rule table's entry (in / out DERIVED, V as 32d2's);
    - 3xx := {COD, 2xx};
    - 2xx := an OURS instruction plus an OURS proceed, as decision 18
      did for new_atom;
    - 4d82's constant: EM2 = 1 (the 4c70 reading), labelled "not
      discriminated";
    - read and model the frame drop at 4dbc;
    - check that 2xx and every continuation cell is free (no held
      writer, no collision; decision 17's 212 collision);
    - apply the rule to every further suspended body built-in the route
      meets, each labelled, without stopping for a new decision.

**Status (F4 eighteenth milestone, ref/pu/readme/f4.md):** decision 25
is laid for three built-ins: new_string (2d4), string_operation (2b0)
and b_string (2cb). boot/0 goes 3827 -> 4411; boot0 stays 2027. Two
points of form, reported:
- each 2xx also holds a `get_value` per output, as pimm_stubs' stub
  does, so the goal's output variable gets bound (injection
  `*_susp_getv_off`);
- the two-cell built-ins use decision 21's jump form (2xx := jump to a
  body at 240 / 245).

The new stop is a second scsi_command to the FEP: WRITE(6), CDB 0a 00
00 00 48 00, not modelled.

26. **Each decision-25 2xx carries a get_value per output** (owner,
    2026-12-11, on the eighteenth milestone's first point of form). The
    suspended goal's fresh output variable is bound by the OURS
    continuation, as pimm_stubs' stub does.
27. **The same for decision 18's 2d2** (owner, 2026-12-11). new_atom's
    fresh variable gets bound: the A stage at 2d2 continues to 24b
    `get_value 1, 0`, then 24c proceed (213 is no longer laid). Re-pin
    what moves.
28. **The jump form for two-cell built-ins is accepted** (owner,
    2026-12-11): 2xx := jump to a body (240 / 245), as decision 21's 212.
29. **32b0's derived entry is accepted as INFERENCE** (owner,
    2026-12-11): the CSP names no rule-table entry at 2b0, so the entry
    is derived from asm/bltdir's directions (iioo) by the CSP's rule.

Decisions 25, 24 (the hand-set wake; `interrupt` and the poll
0353-0366 not read) and 13 (FEP replies OURS, laid and labelled as the
route needs them) stay in force.

**Status (F4 nineteenth milestone, ref/pu/readme/f4.md):** decisions
26-29 are laid. boot0 2027 -> 2030 (decision 27's get_value and
proceed). boot/0 4411 -> 4722:
- pimf's FEP command is general (scsi.fep_command / fep_send): the CDB,
  Data and Length come from the held record, and a second command while
  one is connected is queued on (10 : 56) (6669's J1 condition);
- the WRITE(6)'s reply is laid as OURS at the next idle (status GOOD +
  COMMAND COMPLETE, as TEST UNIT READY's);
- COMMAND COMPLETE sends the waiting READ (08 20 00 40 00, Direction 2;
  6622's J1 condition), and the woken goals run.

The stop is the idle goal with the READ connected: its data-in reply
(the FEP's answer to read_open, from ref/pimm/fep.py) is not laid. The
data-in arm 6410.. needs several more word readings and an undecided
select d at 63d6. f_CopyStringMRB (string_operation on an MRB-on S1)
is modelled; segments 1282 and 2000 pass it and stop at scsi_command's
own string copy (610b, JMPF 8 on CNDF 1, not decided).

30. **The READ's data_in packet layout is accepted as OURS** (owner,
    2026-12-11, on the nineteenth milestone's open point). The layout is
    [offset, length, one word a cell], inferred only from the receiver at
    6410-6419 (there is no held sender). Its data is ref/pimm/fep.py's
    answer to read_open (16 bytes: 0, 0, 1, 0), followed by status and
    COMMAND COMPLETE. Before laying it, read the held words on its path:
    the jr / multiway pairs 6428 / 6429, 6445 / 6446, 6524 / 6526 and
    63a7 / 63aa (their width, beyond offset 0, if it can be told), and
    63d6's select d with WRBF set and EM1 0d. Then model data_in in pimf
    and lay the reply. Decisions 13, 24, 25 and 26-29 stay in force.

**Status (F4 twentieth milestone, ref/pu/readme/f4.md):** decision 30 is
laid. boot0 stays 2030. boot/0 goes 4722 -> 5131:
- every reply now comes from fep.py, driven with each command as the held
  words built it (the WRITE fed to it, so the READ gets read_open's
  answer); the data_in packet, then status GOOD and COMMAND COMPLETE;
- pimf models the data_in arm (the words into the record's buffer at rec
  + 1ch, [rec + 10h] := the bytes) and the Direction 2 completion (the
  copy into the Data string), for the shape run only (16 bytes, offset
  0);
- the four pairs are read as sc_jr / sc_dispatch (INFERENCE, word-
  scoped); each table has four entries, so two bits are used and a
  wider width is NOT discriminated; a fifth pair 63d8 / 63d9 was met;
  63d6 is S2 select d = EM3 (rassy's sc2f arm d; EM1 0d is the word's
  own CNDF 7 lc_zero), NOT discriminated on the route;
- a FINDING on the nineteenth milestone: the dequeue's 62c4 forms its own
  COND (tail = head), so 62c5 empties the queue ((10 : 57) := {ATOM, 0});
  the nineteenth's (10 : 57) := [rec + 1] made the next completion trap;
- new_vector on an unbound Size suspends under decision 25 (2d3 -> 24d /
  24e), and put_marked_variable is modelled.

The stop is b_add on a REFx to an unbound variable. On pu.py's readings
the held words add it (0ce1 returns at once on a REFx; the only other arm,
2929's CNDF 7 EM1 09 -> 2976 -> the exception 1924, stops at 1927 CNDF 1).
pimm.py suspends the goal there. An owner question (f4.md twentieth
milestone, section 6).

31. **An ODPF 2 entry whose dereference ends at an unbound variable
    dispatches on TGT column 5's unbound row** (owner, 2026-12-11, "do
    recommended", on the twentieth milestone's b_add question). The
    S stage takes entry | 4 ('call 0d87') instead of the entry; 0d87 ->
    0dd9 -> 4d80 is decision 25's suspension. The bound-integer arm is
    unchanged. INFERENCE, scoped to the (kind, REF tag, end tag) triples
    run (`setup.ODPF2_UNBOUND`, f4_count F4_SETUP `odpf2_unbound_*`, each
    with its `off_` injection); the rival row 7 (the illegal-x exit) is
    the injection `odpf2_unbound_row7`, caught at 5131.

**Status (F4 twenty-first milestone, ref/pu/readme/f4.md):** decision 31
is laid; the held words reach 4d80 (0d87 -> 0dd9) and match decision 25's
cells for b_add, b_multiply and set_vector_element (32c0 / 32c2 / 32d0,
f4_count BB_SUSPEND). boot0 stays 2030. boot/0 goes 5131 -> 66757, through
the woken goals, getb's first reads (data_in of 1700 bytes), the sized
refills and a 13-argument goal's extension record; the stop is
put_marked_value on a REFx to a hooked variable, where the held words
stop in setup (the ODPF 0 immediate's row on tag 07, not run).

32. **An ODPF 0 immediate whose own word is the REFx twin (tag 07)
    starts at entry | 4, with TDAR from TGT column 5** (F4 twenty-second
    milestone, read from the held TGT under the standing brief; not an
    owner question). put_marked_value (TDPF 2, column 5 = 7 - TDPF) holds
    REFo 00, REFx 01, UNDF / HOOK / MHOOK 12, INTo 02 there. For the REFx
    twin the S stage sets MDR1 := the operand, MAR1 := its pointer, TDAR
    := column 5's entry for its tag, and goes to entry | 4. The held words
    then run 3281 -> the non-freeing walk; an unbound end gives 3292 ->
    {REFx, cell}. INFERENCE, scoped to the (kind, tag, end tag) triples
    run (`setup.ODPF0_REFX`, f4_count F4_SETUP `odpf0_refx_hooko` 66757,
    `odpf0_refx_undf` 68715, `odpf0_refx_wmv_undf` 72418 for
    write_marked_value, each with its `off_` injection). Rivals: row 3
    (`odpf0_refx_row3`, caught at 66757) and row 0, the own row's form
    (`odpf0_refx_row0`). Row 0 is NOT caught on boot/0's shape: its walk
    pushes and then undoes, leaving the same state. It is caught by
    f4_arms `pmv_refx_into` (SYNTHETIC, a REFx to an INT). MAR1 :=
    the pointer is read at 3241 (`odpf0_refx_mar1_stale`).

**Status (F4 twenty-second milestone, ref/pu/readme/f4.md):** decision 32
is laid. boot0 stays 2030. boot/0 goes 66757 -> 247030. The run goes
through the wakes onto another priority entry (decision 24's), the
sized lists 8 / 10-13, wait_value's string arms and collect_value's
1984-word string. The stop is set_string_element unbound on its third
operand (z). pimf's suspension runs operand 1 only, and the held words
stop at 0de2 (the operand exit's multiway on jr; 0dd2-0de2 not read).

**Status (F4 twenty-third milestone, ref/pu/readme/f4.md):** no new owner
decision. boot0 stays 2030 (37,726 -> 37,738 held words). boot/0 goes
247030 -> 660895 (149 kinds). Two control-flow readings, INFERENCE, carry
it:
- 34a1's JMPF 8 is read as rassy's arm 8: the goto to 349c, the REFx row,
  when R02's MRB is on (a shared structure);
- 502f's CNDF as J1_CNDF: set_vector_element tests V's MRB.

Without them, pimf freed a shared list's cell at 568367. Decision 25 now
covers set_string_element on its third operand, and b_and, b_or and
new_instruction. The stop is proceed at the OURS cell 201 with crr run
out after execute's run-out requeue; the held words stop at 219f. This
is an owner question, with rivals in f4.md section 5.

33. **Cell 201's crr run-out takes the held proceed's run-out arm**
    (owner, 2026-12-12, "do recommended" on the F4 twenty-third
    milestone's stop). The decision as adopted said 201's real code is
    not a plain proceed. Reading 217a-21a0 settled it differently, and
    this entry records that departure first: **cell 201 stays the OURS
    proceed** (u3_goals.CELL_201). The held proceed's own run-out arm,
    216d-2224 (620 words OBSERVED at ipl:boot/0 660895), already
    dispatches the requeued goal from R14 and charges the run to the
    foster parent's counter ([R13 + 6] += crr - 1). When that falls to the
    quota [c3] or below, it sets the request bit 17 in [R13 + 1] and
    sends the request packet. It then runs the packet loop and loads the
    next goal. What stopped the held words at 219f was not R06: 219b /
    219d's "R05 / R06" are mekbn's names for the EM1 / EM2 immediates, and
    the address read is **ECR cell 10** (area 5's Extended Control
    Registers). Nothing on the route had written it. The held cold start
    writes 1800 there (200e -> 2038, 203c), so f4_count now lays
    [10] := {INT, 1800} at start (DERIVED value, INFERENCE timing;
    boot_assumptions.md). pimf's arm is `shoen.crr_runout` (INFERENCE,
    scoped to the shape run). Its injections are `pimf_runout_off`,
    `_no_request` and `_no_charge`, and f4_count's `ecr10_unlaid` /
    `ecr10_bit0`; all are caught except as noted. Rivals:
    - (2) a run-out that sets R06 (`pimf_runout_r06`) is **NOT caught**:
      R06 is not read on this route.
    - (3) the run-out not going to 201 is contradicted by the held trace
      (4d02 4d00 4d01), and `ecr10_unlaid` restores the old stop.

**Status (F4 twenty-fourth milestone, ref/pu/readme/f4.md):** decision 33
is laid as above. boot0 stays 2030 (37,738 words). boot/0 goes
660895 -> 760052 (150 kinds). Along the way:
- the run-out arm;
- collect_value on long vectors of 32 and 128 cells;
- new_vector 32 from (10 : a);
- a 12-argument goal's extension onto R1a;
- new_module (1eb3; its misc words 1edc-1ede read as having no memory
  effect, INFERENCE, NOT discriminated).

The stop is b_shift_left with y a REFx to an unbound cell. The held
words do not suspend: they shift by the cell's value (2981 / 2982 not
taken, 2983 writes A[z]). This is an owner question (f4.md
twenty-fourth, section 5).

**Status (F4 twenty-fifth milestone, ref/pu/readme/f4.md):** the
twenty-fourth's stop had x and y swapped: the IR is c50b0a0a, x = A[b] a
REFx to an unbound cell, y = A[a] = {INT, 0}. 29b9 is read correctly
(mekbn 'w3 <- opda': it re-tests A[y] after x's detour), so the
recommended 29b9 misreading is not supported; the owner's remedy holds
as decision 31's unbound row (entry | 4 = 2984 'call 0d87') plus decision
25's cell for b_shift_left (and b_shift_right). boot0 stays 2030 (37,738
words). boot/0 goes 760052 -> 2730960 (15,696,109 words, 152 kinds,
end_diff 0). The stop is pimf's: wait_value whose strings differ in the
last word with A[y] held directly, where the held 3544 loads R03 := XR as
an earlier instruction left it (section 5 of the twenty-fifth).

34. **pimf keeps an XR shadow** (owner, 2026-12-13, the recommended
    reading of f4.md twenty-fifth section 5). `pimf.Machine.xr` is XR as
    the last instruction left it, or unknown. A routine whose last XR
    write is a known function of its own state sets it; every other
    routine leaves it unknown (the shadow lives one instruction). A read
    of XR as it stands (`Machine.xr_in`: wait_value's 3544 / 3547) uses
    it and raises when it is unknown. f4_count compares a known shadow
    with the held words' XR at every boundary. The writers laid (INFERENCE
    from mekbn, OBSERVED on every boundary of boot/0): read_variable's
    push 3498, XR := {VECT0x, R19's word before the push}; wait_value's
    fail exits 3543 / 3545 / 3919, XR := R11.

**Status (F4 twenty-sixth milestone, ref/pu/readme/f4.md):** decision 34
is laid. boot0 stays 2030 (37,738 words). boot/0 goes 2730960 ->
13474512 (75,605,414 words, 152 kinds, end_diff 0). Along the way:
- the run-out's packet budget exit;
- W10 carried through the packet arms (the old '2172 W10 := [R14 + 12]'
  reading withdrawn);
- new_module past 1000 code words;
- size rules for data_in, new_string and collect_value (INFERENCE);
- enqueue_goal_with_priority onto a non-empty entry.

`f4_count --missing-kinds` gives 126 of the census's 158 kinds
executed, 32 missing, 1 extra. The stop is set_vector_element with V
unbound two REFo away, where the held words stop in ref/pu at 0d94
(JMPF 3 without a set-up). This is an owner question (f4.md
twenty-sixth, section 5); the recommendation is to read 0d94 as 0d90.

35. **0d94 dispatches like 0d90** (owner, 2026-12-13, the recommended
    reading of f4.md twenty-sixth section 5). Verified on the held
    words: the trace is 0d90 0dc0 0d93 0d94, and 0dc0 is CNDF 7 EM1 35,
    rassy's `case_tag_setup mdr2 2` (HELD-SOURCE), the same set-up 0d8f
    makes for 0d90, on MDR2 = the cell the walk last read. 0d93 (JMPF 0,
    CNDF 0) forms none. So 0d94's JMPF 3 takes 0dc0's set-up held across
    0d93 (`pu.TDAR_HELD_WORDS`, as 354a; f4_count `sve_chain2_tdar_held`,
    INFERENCE, word-scoped). The only difference between 0d90 and 0d94
    is MCF EM1 03, rassy's reset_sw00. Rival 2 (tag 09 from 0d93) is the
    injection `sve_chain2_tdar_0d93`.

**Status (F4 twenty-seventh milestone, ref/pu/readme/f4.md):** decision
35 is laid. boot0 stays 2030 (37,738 words). boot/0 goes 13474512 ->
13476457 (75,621,697 words, 152 kinds, end_diff 0). Along the way:
0d93's S1 value unstamped (TGIF3_S1_PLAIN, as 3346), the suspension on
a chain of two REFo, REFx chains to a variable in read_variable /
b_vector_element / switch_on_non_list, 3457 select d = W1c,
write_marked_value on a REFx to a HOOKx (decision 32's row),
b_vector_element's decision-25 cells, and an arity-12 goal save (1c3d's
lc_one, J1_CNDF_WORDS). The stop is pimf's: get_bound_value binds a
merger input to a message list of more than one cons (the reuse arm's
loop, 159 held words): pimf work, not an owner question (f4.md
twenty-seventh, section 5).

**Status (F4 twenty-eighth milestone, ref/pu/readme/f4.md):** the
merger reuse arm's loop is modelled. boot0 stays 2030. boot/0 goes
13476457 -> 19303640 (108,955,467 words, 152 kinds, end_diff 0), past
about forty further pimf arms: REFo / REFx chain shapes in get_value,
b_vector_element, read_variable, wait, switch_on_non_vector and
set_marked_value; decision 34's XR shadow on switch_on_non_vector /
wait_integer / read_variable; new_string 33-64 off (10 : b); new_vector
1; reading 0e09; execute's and proceed's run-out on a negative crr
(signed tests). Existing decisions applied to new triples: 25 / 31 for
b_subtract (five OURS cells), 32 for write_marked_value on a REFx to a
HOOKo. The stop is pimf's: get_bound_value wakes goals of different
priority entries at once (110 held words): pimf work, not an owner
question (f4.md twenty-eighth, section 5). Estimate to "Shell>>": 15 to
30 further milestones (f4.md twenty-eighth, section 7).

**Status (F4 twenty-ninth milestone, ref/pu/readme/f4.md):** part 1
makes the counted run faster with every result unchanged: PyPy for
`--boot` and the injection table, and checkpoints every 1M instructions
that pimf injections resume from (`ref/pu/f4_ckpt.py`). `--boot` 1,407 s
-> 633 s; the injection table about 4.8 h -> 70 min. Part 2 models the
mixed-entry wake (110 held words, HELD for the chain met). boot/0 goes
19303640 -> 23385567 (132,243,332 words, 152 kinds, end_diff 0), past
five pimf arms and wait_value's ODSF 2 entry rule. The stop is an
**owner question**: collect_value frees a string record of 1910 words,
and pimf's class rule (bit length, capped at d) and ref/pu's cv_shift
reading (class by L's low byte) disagree for the first time. The
recommendation is to read 30c0's conditional return as leaving the class
path for L >= 256 (VPIM's page reclaim) (f4.md twenty-ninth, part 2,
section 5).

**Status (F4 thirtieth milestone, ref/pu/readme/f4.md):** owner decision
2026-12-16 ("do recommended"): 30c0's CNDF 2 on L >> 8, read by 30c1's
return, so a string record or long-vector body of 256 words or more goes
on no free list (INFERENCE, word-scoped; 280 such records on the run, all
leaving at 30c1). boot/0 goes 23385567 -> 35408447 (197,554,143 words,
152 kinds, end_diff 0), past seven pimf arms and the host's drain of its
network entry (HELD-SOURCE reset from the held CSP, OURS timing: an owner
item, recommended kept). The stop is pimf work: a crr run-out whose goal
holds a vector, not a foster parent, in cell 14 (OPEN). Estimate to
"Shell>>": 15 to 30 further milestones, nearer the lower end (f4.md
thirtieth, section 9).

**Status (F4 thirty-first milestone, ref/pu/readme/f4.md):** the
thirtieth's OPEN is resolved with no owner question: the vector in cell
14 is the held parent record b of a body built-in's suspension from heap
code (set_vector_element, 2d0; held 4e8b-4ede), and the run-out's
dispatch reads the foster parent through it (2251-2256), as the plain
dispatch already did. boot/0 goes 35408447 -> 58619151 (324,717,930
words, 152 kinds, end_diff 0), past W10 rules read from held words
(string_operation 540d / 5430, enqueue_goal 4c00, suspend 1c08), three
vector / string arms and suspend's slit arm. The stop is a
b_vector_element on a REFx element where ref/pu itself stops on an
undecided select (0e0c, EM1 1d). Estimate to "Shell>>": 15 to 30
further milestones, nearer the lower end (f4.md thirty-first, section 8).

**Status (F4 thirty-second milestone, ref/pu/readme/f4.md):** 0e0c is
the 0e00 table's VECT4o row, bit for bit the word of the rows already
read W1d := MDR1 (0e0b's reading, word-scoped); the thirty-first's
"REFx" element was a REFo printed with the vector's MRB ORed in.
boot/0 goes 58619151 -> 146682101 (815,021,547 words, 152 kinds,
end_diff 0) with no owner question, past fifteen pimf arms or rules,
each with an injection (f4.md thirty-second, section 2): among them the
run-out taken before a pending slit event (216e) with its high-priority
exit, the long-vector page edge at n - 1 >= 256 (30be), and
switch_on_constant's W10 (2425). The stop is read_variable on a REFo
whose cell holds another pointer (held 3440 / 3452 / 3458). The census route is 203.7M, so the
counted run is at about 72%. Estimate to "Shell>>": 5 to 15 further
milestones (f4.md thirty-second, section 7).

**Status (F4 thirty-third milestone, ref/pu/readme/f4.md):**
the counted run reaches PIMOS's prompt. boot/0 goes 146682101 -> 200226415
(1,094,520,003 words, 219 kinds, end_diff 0) and stops idle: PIMOS has sent
`Shell>> ` to window 32 and waits in getl for a typed line. The route
itself changed: 4d21's own condition (a goal enqueued below the current
priority raises no event) corrects the twenty-first milestone's reading, so
instruction numbers above 61258 in milestones 21-32 belong to the old
route; [a0] pmp_pes is 1. The timer, the SCSI reselect, the login and the
typed input are events of the FEP model and the harness (OURS). Injection
runs start from checkpoints at the first point where they can matter
(`f4_ckpt.py`, `f4_effects.py`). Four owner questions and the list of
shapes not run are in f4.md thirty-third, sections 8 and 9.

**F6 (PSI-III kl0) decisions** are numbered F6-1.. so they do not collide with the F4
series above (merge of 2026-12-11; F6-1 was called 18, F6-2..F6-4 were called 19-21 on the F6 branch).

F6-1. **`psi/kl0.py` traps `illegal_input` for a non-number operand of blt
    40-49** (owner, 2026-12-10, "recommended", on the F6 fourth
    milestone's FINDING: an unbound operand of subtract /
    subtract_constant / divide_constant, where kl0.py refused and the held
    words take 682c with W16 2). `kl0.Machine._num` replaces `_int` in the
    ten handlers. An integer is returned as before, a float keeps the
    refusal, and anything else raises `kl0.Trapped('illegal_input')`,
    code 2. **Status (F6 fifth milestone):** done. The 16 FINDING are
    equal. It is MEASURED for an unbound operand of 8 kinds (12
    SYNTHETIC cells). The name, blt 44 / 47 and bound non-numbers are
    INFERENCE (`ref/psi3/README.md` "Owner decision: an unbound operand
    of blt 40-49"). Numbered at the sixth milestone.

F6-2. **get_short_constant: the code area lies below the heap and the
    stack** (owner, 2026-12-11, on the F6 seventh milestone's question),
    adopted as INFERENCE from function: 0242's sign arm binds the younger
    cell to the older, so a pool constant binds right only so. Then
    decide CCF 18 / 1b from the held words and run the 44 samples.
    **Status (F6 eighth milestone):** done, 44/44 equal
    (`ref/psi3/kl0_pu.py` CODE_PC; rival `gsc_code_above` DIFFERed).
    Since F6-5 (ninth milestone) a constant no longer reaches 0242's sign
    arm, so `gsc_code_above` moves nothing: F6-2 stands only for variable
    pairs (read, not run by the census).

F6-3. **blt 39 FRSTloc: a witness and a primary source before a row**
    (owner, 2026-12-11): the held mnemonic table, TMs, sysidat; if found,
    implement and run utter's route on. **Status (F6 eighth
    milestone):** found and done (`psi/kl0_opcodes.tsv` rows blt 39, 2d;
    `psi/readme/utter.md`).

F6-4. **The f4 / f5 two-float arm stays open** (owner, 2026-12-11): no
    tag_to_value reading is adopted. Note: a raw-tag reading would put
    integer (tag 0) before atom (tag 1), against TM-388's atom < integer.
    **Status:** open; kl0.py's floats-by-value stays blt 66's INFERENCE.

F6-5. **get_short_constant: 0202 / 0204 form a TDAR** (owner, 2026-12-11,
    "do recommended", on the eighth milestone's open question): one rule
    for the KL0 JMPF 1 set-ups (0202, 0204, 02e8, 0316, 031e), so a
    constant goes through the dereference 02e7-02e8 to the tag-indexed
    bind rows 024a / 024c / 025a / 025c and A is bound to the pool word
    itself. INFERENCE (from function; the census does not discriminate
    it). Decision F6-2 is then needed only for variable pairs (0242's sign
    arm). **Status (F6 ninth milestone):** done, 44/44 equal on the new
    path (`ref/psi3/kl0_pu.py` GSC_TDAR; rival `gsc_tdar_off` moves the
    pinned path).

F6-6. **pmi c6 switch_on_term on an integer takes the constant target, as
    an atom** (owner, 2026-12-11, "do recommended": lay it only with a
    witness). Witnesses: syspsi's SWT (sysidat 0c6, start 0ce7, TDPF 3)
    case-branches on sysinit 5280 column 4; the integer byte 06 takes row
    0ce6, which is the atom row 0ce4's word (CCF 2) jumping to the atom
    row's end 0ce5 (HELD words, read, not run); and the held compiler puts
    integer keys in c6's constant chain at four sites (papyrus nj_prover
    big/2 @879, nj.esp.1:170-177 `big(1,_):-!,fail;`; mu_prover @1011;
    tree_editor @dd's cd00 table; pimscsi pseudo_scsi_handler @19a:
    KNOWN-PLAINTEXT layout). Label: INFERENCE, carried by the
    KNOWN-PLAINTEXT layout (the compiler expected an integer to reach the
    constant chain); the SWT words are support only (read, not run, and
    the case-branch column rests on the tag pairing). **Status (F6 ninth
    milestone):** done
    (`psi/kl0.py` op_switch_on_term, and pmi 6c into a c6); PAPYRUS's
    prover runs on to nj_prover @15c (pmi ce, a vector element 0).

F6-7. **A send naming the class, `Class:m(Recv, ...)`** (owner, 2026-12-11,
    "do recommended"; PRINTED, ESPtex program-e.tex:1489-1504): espc
    compiles it as a send whose selector cell is tagged 02 and followed by
    the class's name cell (OURS encoding: no held cell of the form is
    witnessed); kl0 runs that class's combined class method with Recv as
    the receiver, refusing a receiver whose class does not have it in its
    order. **Status:** done (`psi/espc.py` named_selector, `psi/kl0.py`
    Machine.send / dispatch); CAL's ccmenu.esp:37 rewrite and model removed.

F6-8. **unify_value in write mode stores the dereferenced value** (owner,
    2026-12-11, "do recommended"; the WAM's write mode): a structure built
    from a bound variable keeps the value when a backtrack unbinds the
    variable. INFERENCE. **Status:** done (`psi/kl0.py` Machine._uval);
    the as_superior input_data/6 freeze/melt copy (CAL FINDING 4) removed.

F6-9. **get_atom_token/3 returns the atom's interning number** (owner,
    2026-12-11, "do recommended"): 1 up in the order atoms are first made
    (`kl0.Atom.numbers`). INFERENCE (selector USAGE; the number OURS).
    **Status:** done (`psi/kl0.py` symbolizer_get_atom_token); CAL's
    session model removed.

F6-10. **pmi ce switch_on_vector: a bound non-atom element 0 gives the key N,
    an integer (the vector's length)** (2026-12-12, adopted under "do
    recommended": lay a reading only with a witness). KNOWN-PLAINTEXT, the
    held compiler's layout: the `cc` integer keys after a `ce` (kappa
    get_min_max_rid_from_to_info/4, PCPADDCOMP.ESP:602 `({0,0},...)` tests
    2; or_operation/11, PCPOROPE.ESP:107 `({0,_,_},...)` tests 3;
    check_parameter_information/6 HLCANACOM.ESP:928 and papyrus nj_prover
    alpha_unify/3 nj.esp.1:235-251 test 2 with a vector element 0). HELD
    words (syspsi EVCT, read, not run): XR := N from the length rows
    0cae-0cb8, and the int / list / vector / string / float rows of element
    0 are one word, opda := {int, XR}. List, string, float: INFERENCE from
    that row identity. **Status (F6 tenth milestone):** done
    (`psi/kl0.py` SWV_N_KEY); PAPYRUS's prover proves a=>(a=>b)=>b.

F6-11. **blt 6a search_string_difference(S, T, ^P)** (2026-12-12, "do
    recommended"): fails on equal strings; else P is the first differing
    index k (the shorter's length on a prefix), or ~k when S orders first.
    Shape KNOWN-PLAINTEXT (cil es_gin.esp:3849-3855 absolute_position /
    complement and substring; quixote subDirs; kappa comp_string) and HELD
    words (schSTdf 10f0: the fail word, opdb := W13 or ~W13). The sign is
    INFERENCE (kappa's quicksort template, PCPNEST.ESP:713 et al. against
    BCKCMN.ESP:834; sancho5.esp:217-219 with mor_eng.esp:130); rival the
    opposite sign (BCKCMN.ESP:825 "Big_list"). **Status (F6 tenth
    milestone):** done (`psi/kl0_opcodes.tsv` row blt 6a, status
    INFERENCE for the sign; `psi/kl0.py` op_search_string_difference);
    Utter's turn generates its three
    sentences.  **F6 thirteenth milestone (2026-12-22):** the sign is run
    on the held words (`ref/psi3/kl0_count.py`, the counted run's
    search_string_difference line): the values equal kl0.py's in all
    eight cases and the fail, both arms (26ef alf_carry, which held code
    needs; 10fd the sign), so the sign agrees with the held words. It is
    not settled: it also rests on the S stage's operand order (ODPF 3's
    rule; rival `ssd_operands_swapped` turns every sign), and the row
    stays INFERENCE. Open: the result word's tag (ref/psi3/README.md
    FINDING 11).

F6-12. **blt 6c integer_to_floating_point on a float gives the float**
    (2026-12-12, "do recommended"). HELD words (syspsi NtoSFL from 1354:
    1356 tests tag 0a, 1d63 saves MDR1, 1d68 / 1d6f put {0a, it} back; run
    to 1d63, read past it; an atom or string runs to the exception 682c)
    and held code (GOG KYOUDO.ESP's call on 16.0). INFERENCE. **Status
    (F6 tenth milestone):** done (`psi/kl0.py` NTOSFL_FLOAT_SELF); GOG's
    score route runs on to a putf/3 stand-in.

Also at the F6 tenth milestone (the brief's items, no new decision):
blt 15 structure/1 accepts a string (STRCT?'s tag-3 row, read at the
ninth milestone); pmi 3b / 3c's write mode stores the car's value (F6-8's
gap); the pool forms 8b00 9800 / 8b00 5800 / 8c00 not laid, a
recommendation in `ref/psi3/README.md` "Tenth milestone" (the class
record's cell image first).

F6-13. **`pkg##name` read as the term '##'(pkg, name); kl0's class
    lookups take the term or the atom** (2026-12-12, KWIC's questions 1-2,
    "do recommended"). HELD code: kwic-esp dtCompiler.esp:100-104 takes
    `P ## C` apart from a read file, and the held Librarian copy
    (ds_bep.esp:2732) builds '##'(P, N). INFERENCE: that SIMPOS's own
    reader gave the term (`psi/esp_reader.py` QUALIFIED_TERM; kl0
    `class_atom_name`, CLASS_TERM_NAME; get_class_id_in_package/6 in
    `psi/librarian_simpos.py`). `unparse` writes the term back as
    `pkg##name` (`##` is already a system operator, xfx 50). The coordinator stand-in's swept_first/1 takes the term
    too. Status: done. KWIC's file-scoped conversion and two wrappers
    are removed.
F6-14. **class_name/2 gives the bare name for every package** (KWIC's
    question 3). HELD code compares it with bare names (KWIC windows.esp:
    369-372, dbFile.esp:158-161). INFERENCE: that SIMPOS answered so for
    every package, not only simpos (kl0 CLASS_NAME_ANY_PACKAGE). Status:
    done.
F6-15. **value/2 = blt 12 (VALUE?), decoded and not executed; new_atom/1
    = blt 18 in espc** (KWIC's question 4). HELD compiled code: kappa##
    term_code str8_to_str16/1 @108 `12 01 01 00` and @116 `12 02 02 00`
    (TERMCODE.ESP:185 / :191 `value(String,ADR)`, each followed by word/3
    / set_word/3 on ADR). The held microcode names blt 12 VALUE?. The
    row is INFERENCE in its semantics only. The held use gives a string's
    storage address, which kl0 does not model. KWIC's operand
    (dbDM.esp:575) is an element of a WORD record read from the .cil text
    (dbDM.esp:363-371), its type not determined; no other value part is
    witnessed. So every operand is refused (a recommendation; owner
    decision if KWIC's INSTALL (5) is wanted). new_atom/1 is the existing
    blt 18 INFERENCE row, now in espc's BUILTINS. Status: with
    KWIC's OURS_BUILTINS off, dbD_Maker compiles; KWIC's second round runs
    INSTALL (5) through its OURS built-ins (flag on), which stay until kl0
    lays value/2's meaning.

F6-16. **The held asserted clauses are read** (F6 eleventh milestone,
    2026-12-12; PAPYRUS's stop "undefined type : a"). A class record
    whose class had clauses asserted before it was saved holds, after its
    template, one code object per clause (`1b00 L h1 h2 id`, one
    predicate, `pmi c2` try_me_else, head code, `f0`/`fe`, `pmi fd`)
    and a trailer (the clause as a term, an `8c00` link, the pool from
    cell 5). MEASURED on the ten PAPYRUS packages: 309 blocks, 26
    classes, 30 chains. kl0.load_held_clauses keeps each as a fact: a
    ground head from the term (HELD), a head with variables by running
    its held code once on fresh arguments (HELD code; the sharing is the
    code's). The storage is OURS (dynamic_store). Label HELD.
    system_macro##nj now expands `=>`, so PAPYRUS asks the types of a and
    b and proves a=>(a=>b)=>b (psi/readme/papyrus.md). Flag
    `kl0.HELD_CLAUSES`.

F6-17. **The 8c00 word: a clause chain and its links; the chain's order
    is the source's** (F6 eleventh milestone). MEASURED: `8c00 n` in a
    class pool heads a chain of n clause objects (30 of 30); `8c00 off
    id` in a clause trailer names the clause before it in the record at
    its c2 cell (309 of 309, the first `0008 0000`, the last carrying
    its own pair too); every clause's `pmi fd` lands on its cell 4, that
    link (309), every template stub's on its pool's `8c00 n` (30).
    INFERENCE: the chain is entered at the record's last clause and runs
    backwards, so the clauses are tried in the source's order (TYPE/
    nj.def and MACRO/nj.mac line by line, pinned). tour##
    tt_belief_system's `8c00 0000 0008 0000` cells read as empty chains.
    8b00 9800 / 8b00 5800 are still not laid. Rival: the record's order
    (`kl0.HELD_CLAUSES_RECORD_ORDER`; no route tells them apart, the key
    sequence pin does). `kl0.check_clause_links` refuses a mismatch
    (`HELD_CLAUSE_LINKS`).

F6-18. **symbolizer get_atom_string/3 on an unbound atom fails**
    (F6 eleventh milestone; CAL's `retrieve.`). INFERENCE from HELD-SOURCE
    cal2.12 control.esp:324-328, whose first goal asks the string of a
    variable that occurs nowhere else: failing, CAL answers ` no` and goes
    on, as for a string, an integer or a structure (the earlier fail
    rows). Rival: an exception (`kl0.SYMBOLIZER_UNBOUND_REFUSES`), which
    CAL's catcher (:229) would survive too. Either way `retrieve` shows no
    terms on the held 2.12 (psi/readme/cal_esp.md FINDING 5).
    **Owner decision, 2026-12-12:** get_atom_string/3 on an unbound atom
    fails (the recommended reading); the rival flag stays.

F6-19. **A file read with no operator pool falls back to the system
    operators** (F6 eleventh milestone; CAL's `load("ctx").`; KWIC's kl0
    question 6). INFERENCE from HELD-SOURCE cal2.12 control.esp:351-380:
    save/1 writes the tree with putt/2 (`x^2 = ...`) and load/1 reads it
    back with gett/2, no pool. Only files that did not read before read
    differently (the login files' three operators are tried first).
    Flag `kl0.INPUT_SYSTEM_OPS`. KWIC's driver keeps its own no-pool
    branch (kwic_input_terms, with a cache); it can go once its file is
    free (the font sweep).

F6-20. **A tab in a file is layout** (F6 eleventh milestone; KWIC's kl0
    question 5). kl0.file_text gives the reader '\t' for 0x0009 (layout
    between tokens) and _decode gives the code 9 back inside a string.
    INFERENCE: ESP's syntax is DEC-10 Prolog's, whose layout includes the
    tab; HELD use: kwic-esp db/idiom holds 12 tabs between the terms KWIC
    reads. Flag `kl0.INPUT_TAB_LAYOUT`. KWIC's `layout_tabs` can then go
    (its file, after the font sweep). Question 7 (esplex's `<+`) is a
    census lexer question, not kl0's: open.

F6-21. **value/2 (blt 12) executed for integers and atoms** (F6
    eleventh milestone; F6-15's open meaning). TR-044 App. A A.2 (PDF
    p39) prints value(?X, ^Value) beside type(?X, ^Type), so it is the
    word's value part; the held uses agree (TERMCODE.ESP:185 and
    KP_BFMOM.ESP:207-208 a string's address passed to word/3; cal-esp
    deb2.12 kernel.esp:392 a predicate header's bits). An integer gives
    itself, an atom its number (F6-9's interning number); an address (a
    string, a vector, an object, code) is still refused. INFERENCE.
    Rival: every operand refused (`kl0.VALUE_REFUSES`). KWIC's OURS
    value/2 (owner decision 1) gives the same answers for those kinds, so
    its rewrite can go once dbDM.esp:575's operand is seen to be one of
    them (recommendation; the driver is untouched here).

F6-4, examined (F6 eleventh milestone): two readings remain for f4 / f5
    on mixed operands: (a) blt 66's floats-by-value with an unbound
    operand the less (the held jmpULET non-integer arm is LESST's word
    for word, F6 seventh milestone; TM-388's standard order puts atom
    before integer), (b) a raw tag comparison (integer tag 0 before atom
    tag 1, against TM-388). No route meets two operands of different
    tags at f4 / f5 (Utter's are two floats; GOG's integers). Recommended:
    keep (a), the owner's 2026-12-11 status, until a held route meets a
    mixed pair.

F6 twelfth milestone (2026-12-19; `ref/psi3/README.md` "Twelfth
    milestone"): **our recreated SIMPOS boots on the held PSI-III
    microcode** to the quiet moment after Login PIMOS, 66,429
    instructions on held words and equal to kl0.py's, no store refused
    (169 until F6-22), 737 calls in Python for both sides; of 530 held
    census methods 433 end as kl0.py ends with nothing stepped over, and 89
    more only with the store of an unbound variable, which the held words
    refuse, taken from the model.
    The three questions it raised are decided below (F6-22 to F6-24).

F6 thirteenth milestone (2026-12-22; `ref/psi3/README.md` "Thirteenth
    milestone"): unify_variable_t (1,911 samples) and put_value_p (403)
    run on the sample path, and the lockstep goes from 33/33 to 35/35,
    stopping at @5c get_vector_2. allocate's MDR1 := R10 is decided on
    held code. F6-11's sign agrees with the held words (not settled);
    FINDING 11 is the result's tag. The counted boot is unchanged (66,429
    instructions; 737 Python models). The held routines that could
    replace `new` and the process switch are named: blt 1e nwOBJ, 97-9c
    iniPROC / crePROC / chgPROC / kilPROC. They are not yet in kl0.py.

F6 fourteenth milestone (2026-12-22; `ref/psi3/README.md` "Fourteenth
    milestone"): the 88 `new` calls of the counted boot run as an OURS
    kernel `new` (ESP) on the held nwOBJ (blt 1e) and set_slot words;
    Python models 737 -> 649; the counted boot 66,429 -> 71,293
    instructions, 310,147 -> 335,381 held words, all equal to kl0.py.
    nwOBJ's output byte is HELD (23a6), its template byte INFERENCE
    (nwHVCT's S stage). chgPROC read, not run. Decisions F6-25..F6-27.

F6 fifteenth milestone (2026-12-24; `ref/psi3/README.md` "Fifteenth
    milestone"): the counted boot's 7 process switches run the held
    chgPROC (blt 99, 4593-45bf and its calls, 5,398 held words, 279
    distinct) from a laid process control block per context, in place of
    `Lock.switch` (KERNEL_CHG, counted run only). Every one of 71,293 KL0
    instructions still equals kl0.py's, 0 stores refused, same stop. The
    PCB layout MEASURED (`kl0_chg.py --census`). Then the suspend/2
    model's dispatcher part as OURS ESP ending in change_process/1 (blt
    99, a new kl0.py built-in): 6 of the switches are KL0 instructions of
    the boot (71,564 instructions of 105 kinds, all equal). The model
    still routes the send (Python models 649).

F6-25. **An OURS kernel `new` over the held new_object (and new_word)**
    (owner, 2026-12-22, "do recommended"): names and arities HELD-SOURCE
    (cil `src/cil_kl0.esp`), the operand order read from the held words
    at 2390-23b9, every choice labelled OURS / INFERENCE (no held
    compiled code calls them). DONE 2026-12-22.

F6-26. **Then suspend/2 and the process switch on change_process** (and
    create / initialize_process if the switch needs them), the same way
    (owner, 2026-12-22). Read only at the fourteenth milestone.
    **Status (fifteenth milestone):** steps 1 (the PCB) and 2 (chgPROC in
    place of `Lock.switch`) done; step 3 in part: the dispatcher is OURS
    ESP and blt 99, the model still routes the send and refuses for a
    process not under the supervisor (ref/psi3/README.md "Fifteenth
    milestone", owner question 1).
    **Status (sixteenth milestone, 2026-12-26):** step 3 done for the
    send: suspend/2 runs its printed body, and the stand-in's after demon
    runs the dispatcher (ESP, change_process/1); a Python guard keeps the
    refusal. Python models 649 -> 642. The 5 first runs lay their PCB by
    the held iniPROC (blt 97); crePROC (blt 98) is read to 4642. The
    kernel's new by default is not kept: FINDING 13 (ref/psi3/README.md
    "Sixteenth milestone").
    **Status (seventeenth milestone, 2026-12-26):** FINDING 13 found (the
    application harnesses' wrapper of kl0.new_instance never saw blt 1e's
    objects; the machine ran the same) and the kernel's new is kl0.py's
    default (decision F6-37, 8 PSI pins re-pinned). get_vector_2 runs on
    the held words (39 of 39; lockstep 36/36). Python models 642: 625 are
    the display device's primitives, with no held routine (ref/psi3/README.md
    "Seventeenth milestone", owner question 1).
    **Status (eighteenth milestone, 2026-12-27):** the lockstep runs
    draw_box/7's clause to its return (108 of 108, four classes, the built
    term compared). crePROC (blt 98) runs to its end and makes the boot's
    first PCBs; WCS 7ff1, read at 4642, is the held sysinit's 10400. The
    display device is counted apart (F6-38: 630 calls, 12 models left);
    retrieve/3, /4 and end_of_input/1 are stand-in ESP, so 4 Python model
    calls remain (gett/2 3, get_class_object/3 1) (ref/psi3/README.md
    "Eighteenth milestone").

F6-27. **F6-11's sign stays INFERENCE**; no time spent on it (owner,
    2026-12-22).

F6-22. **No list is stored in a slot** (owner, 2026-12-20, "Do
    recommended"; ref/psi3/README.md FINDING 1). TM-388 (PDF p110, p138)
    and the held words (137f, 138f: exception 682c, code 2) agree. The
    stand-ins that did it are rewritten in a form the held words accept,
    ICOT's own where held source shows one; kl0.py refuses the store. A
    held class or a running app that stores one is reported, not
    rewritten: it would be evidence against the rule. DONE 2026-12-20:
    53 stand-ins, by freeze before the store and melt after the read
    (kappa2 97 places, MENDELS, paragraph), post_queue by a chain of heap
    vectors (paragraph's list_index_buffer); the boot has 0 stores refused
    and the same quiet point. No held class or app stores an unfrozen list.

F6-23. **An unbound variable against an integer: no change** (owner,
    2026-12-20; FINDING 2, open). The order follows from a reading of
    tag2v that is an INFERENCE; kl0.py keeps its own.

F6-24. **JNC / JNVCT / JNLST on a string, float, object or heap vector**
    (owner, 2026-12-20; FINDING 3): kl0.py follows the held words only
    where ICOT-compiled code confirms it, case by case; elsewhere kl0.py
    stays and the finding stays open. DONE 2026-12-20: no held switch
    decides (every one of the PIM packages, paragraph, kappa2 and utter
    read): the clauses only the held target reaches test for something no
    string, float or object is. kl0.py unchanged, the cases open. New
    beside it, an owner question: GVCT on a heap vector fails on the held
    words and matches in kl0.py (FINDING 8).

F6, the stricter held words (2026-12-20 on a7a0's branch, numbered F6-25 to
    F6-28 there; ported and renumbered 2026-12-27; `ref/psi3/README.md`
    "The stricter held words"): the four cases where the held KL0 words were stricter than
    kl0.py, decided by the owner ("Do recommended"). Rule for all four: a
    held class, or a held application's own text, that does the thing is
    evidence against the reading; it is reported, not rewritten, and kl0.py
    goes on accepting it.

F6-45. **melt of a list that is not frozen is refused** (owner,
    2026-12-20). DONE, a stack vector too (the same held row): 21ea-21ee to
    682c, code 2, run. It found two faults of ours, fixed: post_queue melted
    what the caller had frozen, and get_slot/3 / set_slot/3 (sends) melted
    and froze. No held text does it. The held words refuse an unbound
    variable too; kl0.py does not (not named by the decision; open).

F6-46. **A frozen list is not read without melt** (owner, 2026-12-20).
    DONE: a list pattern, a switch, unify and == stop with `frozen list`;
    list/1 fails. On the held words none of them takes it as a list (run,
    485 JNLST and 27 SWT of ICOT's code among them); they go to another
    clause, the stop is OURS, so that a new case is seen. No program did it.
    A frozen VECTOR is the same word and is still read: open.

F6-47. **An unbound variable or a stack vector in a slot** (owner,
    2026-12-20). DONE for the unbound variable: refused, as the held words
    refuse it (run); our classes were rewritten first, and freeze/2 of an
    unbound variable now gives a frozen term, as printed and as the held
    words do (ICOT's scsi reset stores one). **Stopped for the stack
    vector**: CAL's held source stores one (astrnd.esp:70, gritem.esp:31),
    but only under the owner's decision 8 that a cut in a primary is local
    to it; with TH p.244's method_cut it stores none (MEASURED). kl0.py
    still stores it: open, with the question of the cut.

F6-48. **A heap vector against a vector pattern: open, kl0.py unchanged**
    (owner, 2026-12-20: only if ICOT-compiled code confirms it). Nothing
    held decides. Of 19,882 slot reads in the held compiled code none is
    matched unmelted against a vector or list pattern, which agrees with
    the held words but works under both readings. Before kl0.py could
    follow, its dynamic clauses must stop making heap vectors.

### Boot milestones and the boot-assumption register (owner, 2026-12-08)

Three milestones, reported separately:

| Milestone | Meaning | State |
|---|---|---|
| B1 legacy order | u3e's bench boot, pimm.py's order | 1148 of 1157 |
| B2 firmware order, OURS-assisted | the real ipl:boot0 route counted against pimf; OURS values allowed, each in the register | F4 second milestone: ipl:boot0/0 257 matched, stop get_bound_value (merger input bound to a vector); ipl:boot/0 27 matched (the two-reference chain taken), stop create_shoen; first new_atom near pimm.py's 61,255 not reached by the carried run; third milestone: MODEL-STARTED segments from pimm.py's route, the first start of all 1,501 goal codes (ranked stops `ref/pu/f4_segments_distinct.tsv`), one reaches new_atom 4e8a; fourth milestone: the guards' REF arms and four routines, distinct matched 10,685 -> 26,148, median 1 -> 8; switch_on_constant's set-up form dereferences; fifth milestone: the MAR2 free, the hook chain, get_value's REFo free, the reduction end resets SUSPF, distinct matched 26,148 -> 48,636, median 8 -> 13, top stop the two-noting suspend (1d20); sixth milestone: the two-noting suspend (the MHOOK ring), its wake, read_eagerly's walk, the module walk's R03, set_marked_variable, the root's foster parent; distinct matched 48,636 -> 70,849, median 13 -> 20, START-LIMIT 342 -> 103; top stop switch_on_non_list on a REFo to a LISTx; decision 11 (owner): code 210 laid as OURS `$merger_unify` (boot_assumptions row) and pimf's merger vector arm, ipl:boot0/0 257 -> 266, distinct matched 70,849 -> 70,938; seventh milestone: the slit event, code 210 dispatched, put_vector (7-32), the middle unlink; ipl:boot0/0 266 -> 377 matched, stop scsi_command (the device); distinct matched 70,938 -> 89,213, median 20 -> 23; ninth: boot0 377 -> 378, boot/0 27 -> 33; tenth: get_value var-var (0950's set-up) and the other-foster-parent dispatch, boot0 378 -> 896 (stop the first new_atom, ipl_loader:set_ipl_atoms, the slow arm), boot/0 33 -> 44 (stop start_shoen); eleventh (decision 14): BLT_RULES on the counted run, new_atom's deferred goal, start_shoen, boot0 896 -> 1592, boot/0 44 -> 47 (stop proceed on the packet event, pstr bit 20); twelfth: the packet event arm (%start to the child's foster parent, %request_resource back, resource_low on the Report stream), boot0 1592 -> 1679, boot/0 47 -> 125 (packet event arm, add_shoen_resource; stop proceed on %supply_resource); thirteenth: 1020 alf_less_zero, pimf %supply_resource (the child C's parked goal resumed, its re-request supplied), boot0 1679 -> 1680, boot/0 125 -> 126, both stop at the apply goal's code cell 2f1 (unlaid, decision 15: an owner question); fourteenth (decision 17): 2f1 an OURS apply, 212 its OURS proceed (boot_assumptions rows), apply 1aa6-1ad4 on the held words, the merger close, the second create_shoen / start_shoen, the request to a foster parent's parent, boot0 1680 -> 1878, boot/0 126 -> 1805, both stop in the packet event arm with seven packets in the ring (the resource exchange); fifteenth: pimf runs the seven packets (several per event, the short supply, the distribution to a waiting child), allow_shoen_resource_report, the switch to a running child foster parent, a goal's cell 14 through a VECT3o, boot0 1878 -> 1947, boot/0 1805 -> 1973, both stop at new_atom's deferred goal's unlaid code cell 2d2 (row 3d2: an owner question); then decision 18: 2d2 an OURS new_atom, 213 its OURS proceed, the scout's readings 3364 / 2225 / 1c22-1c24, the shoen-pool refill, the packet arm's budget exit, a suspend into the arm, boot0 1947 -> 2027, boot/0 1973 -> 2216, both stop at the boot goal's record's code cell 202, never written (u3_goals' PROBE 202) (ref/pu/readme/f4.md) |
| B3 historically faithful | stadr's entry, no OURS value on the path | pending the original boot inputs |

Every boot result names its entry: the u3e test bench (regression
coverage), `ipl:boot0/0` (the current counted run, OURS), `ipl:boot/0`
(stadr's own, pending the two-reference chain), or a CSP-driven start
(the full historical boot). A result on boot0 does not stand for boot.
**Next milestone:** a counted run from `ipl:boot/0` through the first
new_atom, every OURS value in the register, 32d2 backed by a table-format
reading (what each 3000-33ff entry is, checked against the held CSP's
make_builtin_table), not just a value new_atom accepts. Performance
changes keep the rule F4 set: outputs byte-identical before and after.

Reaching "Shell>>" in B2 is an engineering milestone, not evidence that
the original boot is reconstructed. Every OURS value on a boot path gets
a row in `ref/pu/readme/boot_assumptions.md`: the value, its first
consumer (address / instruction), the invariants it must satisfy, the
candidate original producer, and the injection that shows what depends
on it. Rows today: the entry ipl:boot0/0; cell 202 laid as HALT (probe);
wpkbb / wpkbl; (10 : 9); the atom-supply seed; 32d2 and 3d2 (decision 8);
peno (10 : 0) (F4 second milestone).


The owner answered f4.md's thirty-third section 8 on 2026-12-20 ("Do
recommended"), all four as recommended:

36. **The hardware timer (cell 3a) stays as it is**: 0 at the start, still
    while instructions run, moved on only when an idle machine waits for an
    alarm (`f4_count.ECR3A_VALUE`, `fire_alarm`). OURS.

37. **ECR cell 10 is 1000** (`f4_count.ECR10_VALUE`). This supersedes the
    1800 decision 33 named: 2156-2159 read bit 11 and answer it by writing
    800 back, so bit 11 is laid clear. INFERENCE for the reading, OURS for
    the cell laid at the start.

38. **The D-code words 2ff and 272-276 are accepted as OURS**, in decision
    25's way (`f4_count.dcode_to_proc_words`).

39. **The harness's timing is accepted as OURS**: when the alarm fires, when
    the FEP disconnects and reselects, and the login's keystrokes
    (`f4_count.deliver_reply`, `fep.py`'s script).

## Order and rough size

```
F0 -> F1 -> F2 -> F3 (three families at a time) -> F4 -> F5;  F6 beside F3 if slots allow
```

- F1 and F2 are one agent milestone each.
- F3 is the bulk: 79 kinds, about 10 families. The built-ins are short
  routines, and agents take several kinds per milestone.
- F4 is mostly engine speed and the SCSI boundary.

Sizes are to be re-measured after F2 from how long the first families
take.
