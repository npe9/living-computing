<!-- verbatim: ref/pu/README.md@80154f73 lines 1-24 -->
# `ref/pu/`: ICOT's held KL1 microprogram, executed

Rungs U1/U2 of `docs/pu_microcode_plan.md`. `pu.py` is a simulator of
the PU's E stage that executes the held microinstructions of
`PMPSI.DIR/pimm.MEkbn` image 2 (the Pseudo PIM/m KL1 firmware) word by
word, decoded generically by `asm/mekbn.py`'s field layout. `setup.py`
stands in for the D/A/R/S stages the decode entry's nano-code drives.
`check_pu.py` runs one KL1-B instruction on both this simulator and
`ref/pimm/pimm.py` and compares the results.

    python3 ref/pu/check_pu.py            the U1 check (in run_tests.sh, ~2 s)
    python3 ref/pu/check_pu.py -v         with every microinstruction executed
    python3 ref/pu/check_pu.py --inject NAME
    python3 ref/pu/measure.py             the counts behind the rules, pinned
    python3 ref/pu/u2_append.py [-v]      the U2 harness: append/3 whole (in run_tests.sh, ~3 s)
    python3 ref/pu/u2_append.py --inject NAME
    python3 ref/pu/u3_goals.py [-v]       U3: a multi-goal program, the boot and the scheduler held (in run_tests.sh, ~3 s)
    python3 ref/pu/u3_goals.py --inject NAME

The microcode is third-party and stays out of git: it is read from
`docs/nonlocal/psdpim.tar.Z` at run time, as `asm/psdpim.py` reads it.
Nothing here prints or stores image words except under `-v`, to the
terminal.

<!-- end verbatim -->

Also run by `run_tests.sh`: `u3e_ipl.py` (U3e), `u3e_merger.py` (the merger's cases at 339), `pu_coverage.py --check`
and `../../bsv/run_pu_lockstep.sh` (U4a, pins in `u4_lockstep.py`).
`u3_goals.py` also runs the U3d programs; `u3d_compile.py PROMPT.pkl`
remakes their cells with the held compiler (not in the suite: it needs
the prompt checkpoint). Every `--inject` of the four harnesses is re-run, against a clean
master, by `../../tools/inject_rediff.sh` (skill `pim-inject-rediff`).

## Where things are (since 2026-11-30)

This README was about 1,900 lines. Its sections moved verbatim into
the pages below (owner's token-economy rule, 2026-11-30: "split giant
READMEs"); this page keeps what the directory is, how to run it, and
the current state in a few lines per topic. **The pinned numbers are
in [`STATE.md`](STATE.md)**, generated from the pins by
`../../tools/state.py` (skill `pim-state`): read it first, then only
the page your task names. Each page is history, dated, newest last.

| Page | Lines | What |
|---|---|---|
| [`readme/u1.md`](readme/u1.md) | 260 | U1: the state of 2026-11-27, the rules, OURS, injections, the step interface |
| [`readme/u2.md`](readme/u2.md) | 428 | U2: append/3 on the held microcode, and proceed, the goal scheduler |
| [`readme/u3.md`](readme/u3.md) | 438 | U3: several goals on the held scheduler, the boot held, suspend and resume |
| [`readme/u3d.md`](readme/u3d.md) | 550 | U3d: a compiled KL1 program, the held paths, the unwritten cells, past collect_value |
| [`readme/rassy.md`](readme/rassy.md) | 99 | The rassy-decoding step |
| [`readme/u4a.md`](readme/u4a.md) | 192 | U4a: the Bluespec PU in lockstep |
| [`readme/f5_machine.md`](readme/f5_machine.md) | 150 | F5: the machine around the Bluespec PU (the D, A and S stages in Bluespec, no tape), the segments from the checkpoints, the boot to Shell>> in Bluesim, injections, what is still Python |
| [`readme/f5_pipeline.md`](readme/f5_pipeline.md) | 520 | F5 pipeline: the PU in stages (D / A / R / S / E with F), E a microinstruction a cycle, D fetching ahead, R and S overlapping E and since 2026-12-27 two modules ("The split"), the eop word taking the next set-up; every timing row with its source label, the cycles and stalls over the boot, the pipeline injections, the owner's questions |
| [`readme/f5_cu.md`](readme/f5_cu.md) | 167 | F5 CU: the PIM/m memory unit (1 K / 4 K direct-mapped caches) under the Bluespec PU, split-phase; its parameters and their sources, the counts over the boot, the injections |
| [`readme/f5_timing.md`](readme/f5_timing.md) | 483 | F5 timing: the critical path of each F5 step (CU, pipeline 1-3) by synthesis and placement on the ECP5-85 (`bsv/run_kl1_fit.sh`), the deepest paths by stage, the audit of every same-cycle dependency between stages, the verdict, the F1 fix, P1 and P3, the split of R and S and its decision |
| [`readme/f5_ulx3s.md`](readme/f5_ulx3s.md) | 128 | F5 on the ULX3S (2026-12-20, superseded by f5_timing.md for the timing): the first synthesis flow, resource use |
| [`readme/u4b.md`](readme/u4b.md) | 285 | U4b: the held WCS in place of `mkPimmExec`'s sequencer: what the hand-written stage does, the entry-run table per census kind, the state mapping, the staged swap; stage 1 (put_value / put_integer / put_atom / put_nil on the PU behind `PIMM_U4B`, `bsv/run_u4b_compare.sh`) |
| [`readme/u3e.md`](readme/u3e.md) | 3439 | U3e: the IPL's own stream, ALF 2 decoded, enqueue_goal_external's writes, execute_external and crr, the end word's R04, display_console's console request, put_marked_value's other row, new_vector's size limit, the vector layout and merge, MRP and the merger's unify, the merger's cases on the firmware, the CSP-built start, read_variable's refo row, the enqueue past 4d25 |
| [`readme/routine_check.md`](readme/routine_check.md) | 353 | F2 (docs/pu_fast_plan.md): the routine harness, the held words from the firmware-level model's pre-states, per kind; the two named fields (31db COND, 1142 4c5f) |
| [`readme/f4.md`](readme/f4.md) | 1445 | F4 (docs/pu_fast_plan.md): the engine profile (the written-cells compare, the decode cache, PU deepcopy), the counted run on held ipl:boot0/0 (`f4_count.py`), new_string past 7 cells (1f07-1f0a); second milestone: boot0 to 257, boot/0 to 27 (the two-reference chain), string_operation and enqueue_goal_to_processor, decision 10's families check; third milestone: segmented runs to "Shell>>" (`f4_segments.py`), the ranked stop list, one REFx hop; fourth milestone: the REF arms, four routines, `f4_arms.py`, the poison singletons |; fifth milestone: the MAR2 free, the hook chain, get_value's REFo free, the reduction end resets SUSPF, the marked moves on every tag
| [`readme/f4_ahead2.md`](readme/f4_ahead2.md) | 427 | F4 second scout (opt-in `f4_ahead2.py`, no pins): past the boot record's 202 (the idle form, the wake), the FEP's TUR reply on the PE side (type 1d, the SCSI phases, the frame), the D-code unifiers 21d and 212 (212 collides with decision 17's OURS proceed), boot0 at priority 0, decisions A-F, the estimate |
| [`readme/boot_assumptions.md`](readme/boot_assumptions.md) | 41 | the boot-assumption register: each OURS value on a boot path (the boot0 entry, cell 202, wpkb, (10 : 9), the atom seed, 32d2 / 3d2, (10 : 42), pmp_pes, peno), its consumer, invariants, candidate producer, injection |
| [`readme/family_a.md`](readme/family_a.md) | 831 | F3 family (A): the integer, extended and bignum built-ins on the held words from SYNTHETIC pre-states (`synth_check.py`), the decisions, what remains |
| [`readme/family_b.md`](readme/family_b.md) | 1039 | F3 family (B): vector_element, b_vector_element, string, b_string, put_vector_N 1/2/5/6; string_element, b_string_element, set_string_element; new_string (1f0d decoded), vector, b_vector, on the held words from SYNTHETIC pre-states, the FINDINGs, what remains |
| [`readme/family_d.md`](readme/family_d.md) | 629 | F3 family (D): the SCSI built-ins (`scsi_init`, `scsi_where`, `scsi_command`, `scsi_abort`, `scsi_reset`, `scsi_bus_reset`) from SYNTHETIC pre-states (`synth_scsi.py`); the board boundary is the (10 : N) parameter area; 6c06 the class-2 micro-trap; the command records at PIMM.PARAM's screcb |
| [`readme/family_e.md`](readme/family_e.md) | 236 | F3 family (E): the code and module built-ins (`new_instruction`, `hash_on_constant`, `atom`, `predicate_to_code`) from SYNTHETIC pre-states (`synth_code.py`); value_to_tag at 1ead; the FINDINGs (2430's MRB-off write-back, a negative Arity) |
| [`readme/family_f.md`](readme/family_f.md) | 228 | F3 family (F): the floating-point built-ins (23:E6, 23:FC, 23:FD, the bodies 22:CE / 22:CF, 23:6E on non-extended operands) from SYNTHETIC pre-states (`synth_float.py`); no FPU chip, single floats on the integer ALU; FINDINGs: ties round away from zero, NaN fails every compare and propagates through + - * /, inf = inf fails, -2^31 to integer fails |
| [`readme/family_h.md`](readme/family_h.md) | 194 | F3 family (H): save, restore, current_processor, current_node, calculate_priority_from_current, system_timer, start_shoen, allow_shoen_resource_report, add_shoen_resource, raise from SYNTHETIC pre-states (`synth_shoen.py`); the save area at (10 : 1100); FINDINGs (tags not stamped, raise waits for Info); create_shoen, enqueue_goal_to_processor, set_timer (22:FF is modname_to_module), to_processor left |
| [`readme/family_g.md`](readme/family_g.md) | 255 | F3 family (G): data, unify and wait (`tag_and_value`, `get_integer`, `read_atom`, `mark_element`; then the waits, `get_constant`, `jump`, `diff`) from SYNTHETIC pre-states (`synth_data.py`); the FINDINGs, the OPEN CNDF 5 question, `unify_step` not a firmware kind |

## Current state, per topic

**U1 (one KL1-B instruction, held microcode vs `pimm.py`).** Reached:
`check_pu.py`'s cases all PASS. The decided microcode rules (`pu.py`
`RULES`), each with its evidence, the OURS stand-ins and the step
interface are in [`readme/u1.md`](readme/u1.md).

**U2 (append/3 whole).** The standalone `u2_append.py` run stays at 15
of 16 instructions, because it seeds the scheduler; append's 16th
instruction is counted under U3 (owner decision, 2026-11-28,
`u3_goals.APPEND16_PINNED`). Story and the `proceed` scheduler:
[`readme/u2.md`](readme/u2.md).

**U3 (several goals on the held scheduler).** append2 runs whole on the
held boot (199 held words) and the held `enqueue_goal`/`proceed`;
suspend and resume run on held routines. Story:
[`readme/u3.md`](readme/u3.md).

**U3d (programs compiled by the held PIMOS compiler).** The stream
program runs to `pimm.py`'s answer; the other pinned runs (`slice`,
`crr_proceed`, their `_short` variants, `twovar`, `prio`) and their
stops are listed in `STATE.md`. Story, step by step, ending "past
`collect_value`": [`readme/u3d.md`](readme/u3d.md).

**Decoding the microcode fields.** The open fields were decoded by
running ICOT's own decoder (`pimmutil##rassy` on `psi/kl0.py`); what
is still undecided is the hand-kept list "Open undecoded fields" in
`STATE.md` (`tools/state.py` `PU_OPEN`, checked against
[`readme/rassy.md`](readme/rassy.md) and [`readme/u3e.md`](readme/u3e.md)).
ALF 2 is rassy's `byte_operation` (U3e, second step); ALF 2 EM2 0/10/8
are named, not modelled, but EM2 0 (`tag_to_value`) at `0f32` alone (U3e,
sixth step).

**U3e (the IPL's own stream).** `u3e_ipl.py` runs `ipl_loader:load/4`
on the held `pimos.ipl` list through the held boot to a pinned stop
(in `STATE.md`; sixth step: display_console's console request, the WCS
words the CSP's `register_halt` reads, through rassy's `load_jr` and
special registers; less_than, b_shift_left; seventh step:
put_marked_value's ODPF 0 other row, on to 165, `new_vector`, which reads
the parameter cell (10 : 42) no held source names; eighth step: (10 : 42)
the size limit (INFERENCE / OURS value), 165 runs to its end and FAILs on
the vector's layout, pinned; ninth step: SC2F e (WRBF clear) = W(EM2) gives
the header {VDESC, body} (kbnheap.kl1), the vector declared equal to
pimm.py's cell by cell, 165-166 match, 167 `merge` (SC2F 4-7 = A[op/x/y/z])
runs to its end and FAILs on the merger's representation, pinned; tenth
step: the merger record's layout from TR-466 Fig. 2 and PDSS's
merger_record, declared equal to pimm.py's at creation (`merger_layout`,
OURS projection; the unify-time merger not declared), b_subtract, to 176
`switch_on_non_list` on the merger's unbound output; eleventh step: 176 was
the reading of the flag MRP, now some MRB on (`MRP_SOME_ON`, INFERENCE,
PDSS's deref), 177-338 match, STOP 339 `get_value` in the merger's
unify-time half; twelfth step: 3c46 is rassy's `xr shift_left 10` on XR
= DR = istr (word-scoped DR, ALF and ADF 3 readings), the firmware's
unify-time half runs to its end on a list input (PDSS's
active_unify_stream_list, cons reused) and FAILs 339 against pimm.py's
`$merge_in` wake, pinned, not declared; the owner decision on `$merge_in`
stands, with the options set out in the step's last section; the
CSP-built start: the run takes the held CSP's ihp, stadr and bmadr, pimm.py's
heap moved above the firmware's, the same pins; thirteenth step: 34a1's
refo row, 349-350 match, STOP 351 `switch_on_constant` at 2481, MAR2
after an ODPF 2 entry; fourteenth step: to 388, STOP 390 at the 23:FC
float guards; fifteenth step: `pimm.py`'s write_variable in the
firmware's layout (an element is a reference to a separate variable
cell), the 23:FC set-up read with rassy, JMPF 2's five-bit TDAR and
SC2F 3 `dpt_ir_pull`, 390-415 match, STOP 417 at the `hash` built-in;
sixteenth step: the held hash (26e1) run, and it is the same function as
`pimm.py`'s PDSS one on every arm `pimm.py` had (`check_hash.py`: no pin
moved), `pimm.py` takes the firmware's long-vector and code/module/shoen
arms, 417-428 match, STOP 429 `set_vector_element`; seventeenth step:
`set_vector_element`, `put_vector_3`, `b_add` and `new_atom` on the held
words (new_atom's supply cells OURS), a merger stream's second and third
messages, `read_variable`'s dereference and R19's refill declared,
429-554 match, STOP 557 `put_marked_value` on a REFo; eighteenth step:
the firmware's single-reference collection run (`put_marked_value` and
`set_marked_value` walking a REFo, `set_vector_element` and `b_add`
through a REFo, freed cells declared), `otherwise` suspending, 557-1007
match, STOP 1012 `wait_value`; nineteenth step: `wait_value` on two
strings (34be's exit COND, the string compare), `set_marked_value` on an
INTo, `write_marked_value`, dereference pairs carried, 1012-1125 match,
STOP 1131 `calculate_priority_from_minimum` at 1d94, CNDF 1; twentieth
step: the builtin's radix-16 multiply 1d92-1da9 run (1d94 carry, jr at
1da2, 1da3's goto jr), its value VPIM's formula on the boot's shoen range
(declared against `pimm.py`'s OURS Y = X), 1131-1134 match, STOP 1135
`set_marked_value` on a REFx; twenty-first step: that REFx row run (32a1
reads the shared cell, frees nothing; the value reached declared against
`pimm.py`'s marked reference), 1135-1141 match, STOP 1142
`enqueue_goal_with_priority`; F3 family (C): that instruction run on the
held words (the label in MDR1, 4c5f's S2 select d the immediate EM3, the
goal onto its priority's goal stack entry, the high-priority event set),
1142-1149 match; F3 (C) continued: the slit event's arm and the goal
switch at cell 201 run in the firmware's order (1150.1-1150.4), 1150-1151
match; past 1152: `switch_on_non_vector`'s S stage dereferences a REF (its
REF row is the micro-trap entry 6c07, so 6c81 was a trap), 1152-1153 match,
pimm.py's 1154-1156 ran earlier in the firmware's order, 1148 of 1157 matched,
STOP 1157 "idle reached (INFERENCE)": the boot goal's code at cell 202,
which no held source gives; cell 202's search: a documented negative, the
firmware's own low KL1-B block 200-20c pinned by `dcode_sites.py`, the boot
goal read as the idle goal (INFERENCE, VPIM TM-1044); u3e.md "cell 202".
PROBE 202 (owner decision): 202 laid as HALT (INFERENCE), 1 probe step
apart from the matched (halt, 27 words), the console halt request 80, and
the CSP's halt_check/4 stops the PE; u3e.md "the cell 202 probe").
**Now (owner, 2026-12-07, "Follow firmware"):** the boot runs START
209f-20c0 in its own order, 20b4 zeroes the OURS atom supply (10 : 68),
and u3e is pinned at 472 of 1157, STOP 475 new_atom 4e8a; the 1148/1157
figures above are the old boot's (START's network set-up skipped), which
the packet probes still use; u3e.md "START in the firmware's own order".
After idle (`psi/csp_after_start.py`, held CSP run on kl0): boot.init's
start(pimos, 20c) throws no goal and the CSP sends nothing to an idle PE;
only start(pimos, 200) throws the goal and read packets, then starts the
PE at KL1-B 200 (not held). A documented negative; u3e.md "what the CSP
sends after idle". The packet drained (`u3e_packet.py`, probes, not
counted): the held network poll 035c-0366 sets pstr bit 19 when PE 0's
network entry holds bytes, proceed's event arm calls the receive routine
46eb, which copies the held CSP's 87 bytes into the receive ring
(rpkbb..), clears bit 19, sets bit 20; u3e.md "the packet drained".
Past 4828 (select 0 = DR, rassy): STOP 4833, where (10 : 9) has no held
writer. With it laid OURS, the packet reader, its type dispatch 4848 and a
black import entry run, to STOP 4258 ('cond tag0'). wpkbb / wpkbl are OURS
(no held value). START's own order zeroes the OURS atom supply: an owner
decision. u3e.md "the event arm past 4828". The atom supply
(`u3e_atom.py`): the held boot0 runs the first new_atom before
supply_atom_number (pimm.py's order, INFERENCE). supply_atom_number's
held words take X as the first atom and Y as the count. The 3200 table
is per opcode. Past 475 is blocked (no writer of 3000-33ff; the
firmware waits where pimm.py hands out an atom); u3e.md "the atom
supply". Decision 8 (`u3e_blttbl.py`): an entry is inputs << 20 |
outputs << 16 (bltdir's directions) plus bit 24 (the hook's MRB) and a
16-bit Value the CSP reads (80 = apply); 32d2 and the D-code cell 3d2
laid OURS in a probe, new_atom then runs to its end (100 words) and
defers the atom; u3e.md "decision 8". The table's held names (second
pass): the CSP's macros call 3000 / 32c0 / 33ff the instruction type
table, and the 16-bit Value an instruction-type flag (apply_type 80,
body_builtin_type 1000); PIMM.PARAM calls 3000 the Step Control Table.
Still no held writer; 11f8 read as alf_overflow in its own probe check
(`c9_ovf`, STOP 4697); u3e.md "F3 (C) leftovers, second pass". OURS boot values:
[`readme/boot_assumptions.md`](readme/boot_assumptions.md).
Story:
[`readme/u3e.md`](readme/u3e.md).

**U4a (the Bluespec PU, `../../bsv/PimKl1Pu.bsv`).** Runs in lockstep
with `pu.py` word for word on the lockstep runs counted in `STATE.md`, and over a sweep of the
whole WCS; counts in `STATE.md`. Story: [`readme/u4a.md`](readme/u4a.md).

**F5 (the machine around it, `../../bsv/PimKl1Machine.bsv`).** The D, A
and S stages in Bluespec: ipl:boot/0 runs from its memory on the held
words in Bluesim, with no tape, and is compared with `pu.py` at the
checkpoints of `f4_ckpt.py`. Run: `../../bsv/run_pu_machine.sh`; driver
`f5_machine.py`, the E stage's segments `f5_segments.py`, injections
`f5_inject.py`. Story: [`readme/f5_machine.md`](readme/f5_machine.md).
The memory is the CU (`../../bsv/PimKl1Cu.bsv`, 2026-12-22): I- and
D-caches over the C store, split-phase; [`readme/f5_cu.md`](readme/f5_cu.md).
Since 2026-12-22 in stages: E runs a microinstruction a cycle (F reads the
WCS the same cycle), D fetches ahead; since 2026-12-24 R and S overlap E,
behind an interlock on the registers and cells they read (row 16), and the
eop word fetches the next instruction's entry in its own cycle when S has
its set-up, with no end record (row 21; 2.087 cycles a microinstruction);
[`readme/f5_pipeline.md`](readme/f5_pipeline.md). Since 2026-12-25 the
I-cache serves beside the D-cache over a shared main memory (2.041 cycles
a microinstruction; `readme/f5_cu.md` "Harvard"). Since 2026-12-27 R and S
are two stages, each with its own latch (1.920 cycles a microinstruction, no
slower a clock; `readme/f5_pipeline.md` "The split", `readme/f5_timing.md`).
The yardstick, the pipeline and timing as the design papers give them, with
the Bluespec's deviations: [`../../docs/pimm_pipeline_spec.md`](../../docs/pimm_pipeline_spec.md).

**U4b (the held WCS in place of `mkPimmExec`'s sequencer).** Stage 1 of
the staged swap: put_value, put_integer, put_atom and put_nil run on the
Bluespec PU inside the PIM/m core behind the compile-time switch
`PIMM_U4B`, byte-identical to the default build on every
`run_pimm_lockstep.sh` bench (`../../bsv/run_u4b_compare.sh`). The plan,
the entry-run table per census kind and what blocks stage 2:
[`readme/u4b.md`](readme/u4b.md).

**F2, the routine harness (`routine_check.py`).** The held words run one
instruction from a pre-state the firmware-level model (`../pimf/`)
generated, and the result is compared with the model's step.
- Of the 93 form kinds (80 before F3 family (A), 91 before (D)), 66 are reached and 65 have every sample equal
  (MODEL-STARTED; `--suite` 281 of 284 samples equal; `switch_on_non_vector`'s
  REFo sample at k 1152 equal since F3 (C), past 1152).
- `put_structured_constant` stops at 31db: a COND carried across the
  boundary.
- `enqueue_goal_with_priority` (k 1142), F2's second named field, is
  decided (F3 family (C)): of the S-stage MDR1 readings and 4c5f's YR
  candidates only the label and the immediate EM3 equal pimf's step
  (`--p1142`).
- The model reaches pimm.py's end, k 1157, through the slit switch and the
  boot pick at 1153 (it stops at the boot goal's code, cell 202). Past 1151 census rows
  are sampled by kind + shape in the model's run (plan decision 4); the
  kinds the model never meets are UNREACHED.

Story and per-kind table: [`readme/routine_check.md`](readme/routine_check.md).

**F4, the counted run (`f4_count.py`).** The held words run held
ipl:boot0/0 from u3e's boot with their state carried (not
MODEL-STARTED), compared with pimf at every boundary on the written
cells, pimf's order checked against pimm.py's.
- ipl:boot0/0 (OURS entry): 266 instructions matched, 55 kinds (257
  before decision 11, which lays code 210 as OURS `$merger_unify` and
  runs pimf's merger vector arm), STOP 266 enqueue_goal with the slit
  event pending (the held words alone stop at 4c08 shift_left).
  pimm.py's order differs from 102 (its guard's alternative). Since the
  seventh milestone: 377 (below).
- ipl:boot/0 (stadr's): 27 matched, STOP 27 create_shoen (no form, no
  routine); the two-reference chain at 3 is taken (0da3, INFERENCE).
- string_operation (91 SYNTHETIC cases) and enqueue_goal_to_processor
  (7) added; new_string past 7 cells (1f07-1f0a) read on the way; every
  F3 runner passes with all families on (`--families-check`).
- The engine profile: the compare and the copies were the time, not the
  engine.
- Third milestone, segments (`f4_segments.py`, MODEL-STARTED from
  pimm.py's census route): every goal code's first start, 1,501
  segments, 1,187 GAP / 187 DIFF / 127 START-LIMIT, 135 rows in
  `f4_segments_distinct.tsv` (top: read_variable_without_deref, no
  routine, 164; the guards through a REF); 201 spread starts in
  `f4_segments.tsv`. pimf reads one REFx hop in the guards
  (`guards.refx_value`). The counted loop costs about 20% over the
  engine on short instructions.
- Fourth milestone, the REF arms and four routines (read_variable_without_deref,
  put_nil, get_nil, read_eagerly; `ref/pu/f4_arms.py`, 67 SYNTHETIC cases and 27
  injections); switch_on_constant's set-up form now dereferences (INFERENCE):
  distinct sweep 1,028 GAP / 160 DIFF / 313 START-LIMIT, 26,148 matched (was
  10,685), median 8 (was 1); top now read_variable_without_deref under a shared
  structure (76). OPEN: the single-reference free's R19 := MAR2 (2445 / 38c3 /
  3940) is not set up (86 top segments); the multi-goal hook form (about 180
  START-LIMIT segments).
- Fifth and sixth milestones and decision 11 (the MAR2 free, the hook
  chain, the two-noting suspend's MHOOK ring and its wake, read_eagerly's
  walk, set_marked_variable): distinct matched 26,148 -> 48,636 -> 70,849
  -> 70,938, median 8 -> 13 -> 20; the ranked stops are
  `f4_segments_distinct.tsv` (top rows also in `../../docs/gaps.md`).
- Seventh milestone (2026-12-09): ipl:boot0/0 now 377 matched, 64 kinds, STOP
  377 scsi_command (the device); the slit event (4c08, 4ce4-4ce5), code 210
  dispatched (`code210_unlaid` caught), put_vector 7-32 (320c-3210), the
  middle unlink (0ab8 S2 = EM3); `f4_arms.py` 276 cases, 74 injections. The
  Bluespec PU lacks 3439 / 34a1's readings: lockstep cuts those runs there
  (`u4_lockstep.BSV_UNMIRRORED`).
Story: [`readme/f4.md`](readme/f4.md).

**F3 family (A), SYNTHETIC (`synth_check.py`).** The integer built-ins,
first seen past 1150, run from pimf pre-states before 1142 with the
instruction and operands replaced: 18 kinds, 207 cases, all equal to
pimf's contract routines (`../pimf/arith.py`, from VPIM). None counts as
done until re-run at a reached shape. Since then: multiply / divide /
modulo (second milestone), and the leftovers (2026-12-06): the bodies'
exception arms compared at 1924's entry (45 exc-equal; FINDINGs: the
held words keep the old A[z] at an overflow where VPIM writes the
wrapped result, and the body multiply's overflow exit writes A[y] :=
W12, never set on its path), the
bodies' y as a REFx, complement, add_extended, subtract_extended (DFF 3:
no S-stage dereference); the remaining kinds (2026-12-06):
multiply_extended and divide_extended (24 + 32 cases, all equal or
exc-equal, 150 held words newly run). Then the bignum kinds (2026-12-07): bignum_less_than,
bignum_not_less_than, add_bignum, subtract_bignum, multiply_bignum_word
(207 cases, 162 held words newly read; FINDINGs: an MRB-on operand
passed through where VPIM copies it, add_bignum's reclaim of an empty X
reading past Y, multiply by 1 returns X, multiply never reclaims X,
multiply tests Y before X's leading zero). Family (A) 34 kinds; all
families 52 kinds, 982 cases, 852 equal, 104 exc-equal,
26 KNOWN_UNEQUAL (with family (B)'s fourth milestone).
Story: [`readme/family_a.md`](readme/family_a.md).

**F3 family (B), SYNTHETIC (`synth_check.py`, `../pimf/vector.py`).**
vector_element, b_vector_element, string, b_string, put_vector_N
1 / 2 / 5 / 6, string_element, b_string_element, set_string_element
(with the copy of an MRB-on string), new_string, vector and b_vector,
change_element_size, string_less_than / string_not_less_than and
search_character: 18 kinds of family (B); all families then 45 kinds, 719
cases, 651 equal, 53 exc-equal, 15 KNOWN_UNEQUAL (with family (A)'s
leftovers; 52 / 982 / 852 with its bignum kinds).
FINDINGs pinned: the guard copies the element without the vector's MRB
(VPIM ORs it in); b_vector passes an MRB-on vector through (VPIM copies
it). 1f0d decoded (rassy base(goto(jr), 1E30)). copy / move
string_elements, search_characters and string_operation remain.
Story: [`readme/family_b.md`](readme/family_b.md).

**F3 family (D), SYNTHETIC (`synth_scsi.py`).** `scsi_init` and
`scsi_where` (first met at boot instruction 195,117,227) run from a pimf
pre-state at 455 with the instruction and the CSP's parameter cells
(peno, pecx, pecy) replaced: 2 kinds, 28 cases, 17 equal to
`../pimf/scsi.py` (from VPIM's PIM/s firmware and PIMOS's scsi_conf.kl1),
11 that pimf does not model (the held lists pinned as OBSERVED). The
plan's "1a0 mailbox" is the (10 : N) area; `scsi_command`'s 6c06 is the
micro-trap table's class 2 (rassy: cancel, then the register dump to the
console processor). Second milestone: `scsi_command`, `scsi_abort`,
`scsi_reset`, `scsi_bus_reset`; 6 kinds, 77 cases, 24 equal, 37
class-equal (pimf names VPIM's exit class, the held words leave by it), 5
FINDINGs against VPIM. `scsi_command` takes its record from the pool that
the held 6342 builds from PIMM.PARAM's cmdrecn / screcb (HELD run; d4 / d5
OURS). Third milestone: `scsi_command` runs past 60c7 (GMI, rassy's
condition 28, set by the GC driver): the record's three dc_unify goals
are queued and the record goes back to (10 : 5d), or with GMI set the
record is parked on (10 : 5a) / (10 : 5b) for the GC exit's drain 60d8.
91 cases, 27 equal, 46 class-equal; the outputs differ from VPIM's PIM/s
(Result 20c00 not 20d00, ID the record address). Only unit 7 (the FEP)
leaves the SCSI words, into the FEP packet builder 468d (STOP 4690);
nothing held describes PIM/m's SCSI board, so the device side is OURS.
Story: [`readme/family_d.md`](readme/family_d.md).

**F3 family (E), SYNTHETIC (`synth_code.py`).** `new_instruction`,
`hash_on_constant`, `predicate_to_code` and `atom` (an operand held
directly, MRB off) from a pimf pre-state at 455 / 67 against
`../pimf/code.py` (PIMOS's compiler and loader, VPIM's hash_on_atom /
_integer, the PIMOS manual): 4 kinds, 123 cases, 87 equal, 17
class-equal, 5 FINDINGs (2430 writes hash_on_constant's A[x] back with
the MRB off; predicate_to_code makes the 3-vector for a negative Arity),
14 not modelled or STOP (held exits pinned). value_to_tag (1ead, ALF 2
EM2 10) decided word-scoped; atom's S-stage dispatch (3abe) not decided.
`new_module`, `apply`, `code`, `module`, `code_to_predicate` remain.
All three F3 SYNTHETIC harnesses: 55 kinds, 933 cases (synth_check 45 /
719, synth_scsi 6 / 91, synth_code 4 / 123).
Story: [`readme/family_e.md`](readme/family_e.md).
**F3 family (G), SYNTHETIC (`synth_data.py`).** Data, unify and wait,
first milestone: `tag_and_value`, `get_integer`, `read_atom`,
`mark_element` from synth_check's bases, against `../pimf/data.py`
(VPIM, PDSS, pimm.py's readings): 4 kinds, 60 cases, 41 equal, 12
FINDINGs (mark_element leaves atomic elements unmarked, as VPIM's atomic
policy and not PDSS; get_integer binds {INTx, ..} through an MRB-on
path, as PDSS and not VPIM), 1 OPEN (read_atom's CNDF 5 on the values).
`unify_step` is pimm.py's own stub, not a firmware kind. Second
milestone: `wait_list`, `wait_vector_0`, `wait_vector`, `wait_constant`,
`get_constant`, `jump`, `diff`: 11 kinds, 114 cases, 87 equal, 13
FINDINGs, 4 OPEN (three the CNDF 5 values-only compare, one
get_constant's MRB-on constant cell), 34 injections. All five F3
SYNTHETIC harnesses: 83 kinds, 1393 cases (synth_check 52 / 982,
synth_scsi 6 / 91, synth_code 4 / 123, synth_data 11 / 114, synth_shoen
10 / 83).
Story: [`readme/family_g.md`](readme/family_g.md).

**F3 family (H), SYNTHETIC (`synth_shoen.py`, `../pimf/shoen.py`).**
save / restore (the KL1-B register save area at (10 : 1100), PLACEMENT),
current_processor (peno, pecx, pecy), current_node (the foster parent's
cell 15, min << 16 | count, INFERENCE), calculate_priority_from_current
(both arms, VPIM's formula) and system_timer (held only: hardware
registers 10 / 3a) from a pimf pre-state at 455; start_shoen,
allow_shoen_resource_report, add_shoen_resource and raise classified by
VPIM's checks. 10 kinds, 83 cases, 34 equal, 6 exc-equal, 32
class-equal. FINDINGs: the processor / node outputs keep the cells' tags
(VPIM stamps INT); raise waits for Info (VPIM: Tag only). create_shoen,
enqueue_goal_to_processor, set_timer (22:FF decodes to
modname_to_module) and to_processor (pimm.py's own opcode) left.
Story: [`readme/family_h.md`](readme/family_h.md).
**F3 family (F), SYNTHETIC (`synth_float.py`).** The floating-point
built-ins run on the held words from pimf pre-states (u3e 67's guard,
455's body): 26 kinds, 435 cases, 433 equal to `../pimf/float.py`, 0
FINDINGs (26 against pimm.py until 2026-12-07, when pimm.py, pimf and
`bsv/PimmFBox.bsv` were made to follow the firmware, owner "Match the
firmware"), 1 STOP (the body's
-2^31 exception path at 1927), 1 not decided; 493 held words. There is
no FPU: the held words do IEEE single on the integer ALU, and round ties
away from zero (369b / 369c), fail every compare on a NaN, propagate a
NaN through + - * /, fail inf = inf, and fail -2^31 to integer. Each
FINDING names its oracles (pimm.py, the manual, IEEE, VPIM): the NaN
propagation differed only from an OURS choice in pimm.py. The extended
float itself (23:6E on an extended operand, 23:6F, 22:BC-BF) remains.
All six F3 SYNTHETIC harnesses: 109 kinds, 1828 cases (synth_check 52 /
982, synth_scsi 6 / 91, synth_code 4 / 123, synth_data 11 / 114,
synth_shoen 10 / 83, synth_float 26 / 435).
Story: [`readme/family_f.md`](readme/family_f.md).

**Injections.** Each harness's `--inject NAME` list is its `INJECT`
table; the observed failure sets are written in the step that added
them (the page above). Re-run them all with `../../tools/inject_rediff.sh`.

## Old section to page

Each heading of the old README, and where it is now (cite a section
as `ref/pu/readme/PAGE.md "heading"`):

- State (2026-11-27): [`readme/u1.md`](readme/u1.md)
- The rules, each with its evidence: [`readme/u1.md`](readme/u1.md)
- OURS (the stand-ins): [`readme/u1.md`](readme/u1.md)
- Fault injections (observed, `--inject`, in-process, no file edited): [`readme/u1.md`](readme/u1.md)
- First routine that would not run: [`readme/u1.md`](readme/u1.md)
- The step interface (for a harness): [`readme/u1.md`](readme/u1.md)
- U2: append/3 on the held microcode (2026-11-26, second session; 2026-11-27, third to seventh): [`readme/u2.md`](readme/u2.md)
- Next, for U2: [`readme/u2.md`](readme/u2.md)
  - `proceed`, the goal scheduler (eighth session, 2026-11-27): [`readme/u2.md`](readme/u2.md)
- U3: several goals on the held scheduler (2026-11-27, first session): [`readme/u3.md`](readme/u3.md)
- U3, second step: the boot held (2026-11-27, second session): [`readme/u3.md`](readme/u3.md)
- U3, third step: suspend and resume held (2026-11-28): [`readme/u3.md`](readme/u3.md)
- U3d, first step: a compiled KL1 program to its answer (2026-11-28): [`readme/u3d.md`](readme/u3d.md)
- U3d, second step: the held paths U3 had not run (2026-11-28): [`readme/u3d.md`](readme/u3d.md)
- U3d, third step: the cells the boot never wrote (2026-11-28): [`readme/u3d.md`](readme/u3d.md)
- U3d, fourth step: past `collect_value` (2026-11-28): [`readme/u3d.md`](readme/u3d.md)
- The rassy-decoding step (2026-11-28): [`readme/rassy.md`](readme/rassy.md)
- U4a: the Bluespec PU in lockstep (2026-11-28): [`readme/u4a.md`](readme/u4a.md)
- U4b: the staged swap, stage 1 (2026-12-09): [`readme/u4b.md`](readme/u4b.md)
- F5: the machine around the Bluespec PU (2026-12-20): [`readme/f5_machine.md`](readme/f5_machine.md)
- F5 CU: the memory unit under the PU (2026-12-22): [`readme/f5_cu.md`](readme/f5_cu.md)
- F5 timing: does the pipeline lengthen the critical path (2026-12-25): [`readme/f5_timing.md`](readme/f5_timing.md)
- U3e, first step: the IPL's own stream (2026-11-30): [`readme/u3e.md`](readme/u3e.md)
- U3e, second step: ALF 2 decoded (2026-11-30): [`readme/u3e.md`](readme/u3e.md)
- U3e, third step: enqueue_goal_external's writes declared (2026-11-30): [`readme/u3e.md`](readme/u3e.md)
- U3e, fourth step: execute_external, crr, and on to wait_integer (2026-11-30): [`readme/u3e.md`](readme/u3e.md)
- U3e, fifth step: the end word's R04, and on to display_console (2026-11-30): [`readme/u3e.md`](readme/u3e.md)
- U3e, sixth step: display_console's console request, and on to put_marked_value (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- U3e, seventh step: put_marked_value's other row, and on to new_vector (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- U3e, eighth step: new_vector's size limit, and the instruction to its end (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- U3e, ninth step: the vector's header and layout, and on to merge (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- U3e, tenth step: the merger record, and on to switch_on_non_list (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- U3e, eleventh step: MRP is "some MRB on", and on to the merger's unify (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- U3e, twelfth step: the merger's unify-time half on the held firmware, and the owner's merger decision (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- The merger replacement, first part: the merger's cases on the held firmware, 25 probes at 339 (`u3e_merger.py`) (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- The merger replacement, second part: pimm.py's merger the firmware's, 339 matched, on to 349 (2026-12-01): [`readme/u3e.md`](readme/u3e.md)
- The CSP-built start: u3e takes the held console processor's ihp, stadr, bmadr (2026-12-02): [`readme/u3e.md`](readme/u3e.md)
- U3e, thirteenth step: read_variable's refo row, and on to switch_on_constant (2026-12-02): [`readme/u3e.md`](readme/u3e.md)
- The enqueue past 4d25: ALF 3 EM2 19 and set_slit_check, six merger probes on (2026-12-02): [`readme/u3e.md`](readme/u3e.md)
- U3e, fourteenth step: switch_on_constant to put_constant, the merger probes past the slit arm (2026-12-03): [`readme/u3e.md`](readme/u3e.md)
- U3e, fifteenth step: write_variable in the firmware's layout, the 23:FC float guards, on to hash (2026-12-03): [`readme/u3e.md`](readme/u3e.md)
- U3e, sixteenth step: the firmware's hash, and on to set_vector_element (2026-12-03): [`readme/u3e.md`](readme/u3e.md)
