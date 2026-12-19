# F3 family (H): the shoen, processor and timer built-ins, SYNTHETIC (2026-12-06)

`docs/pu_fast_plan.md` F3, family (H): the shoen, processor and timer
built-ins. The harness is `ref/pu/synth_shoen.py` (its header has the
method, family (A)'s and (D)'s); the model is `ref/pimf/shoen.py`, written
from VPIM and PIMOS, not from the held words, except one address marked
PLACEMENT. Every decision is applied at run time (`apply_famh`); `pu.py`,
`setup.py` and `PimKl1Pu.bsv` are untouched, so no pinned run moved.

**Every result on this page is SYNTHETIC and MODEL-STARTED.** The boot
meets these kinds only past u3e's 1157 (`tools/boot_census/full_kinds.tsv`:
the first is `enqueue_goal_to_processor` at 195,117,616, `save` at
195,130,542). No kind counts as done until it is re-run at a shape the boot
reaches.

## F3 family (H), first and second milestones

Each case takes pimf's state at u3e's 455 (`synth_check`'s base `body`)
and replaces the instruction cell, the registers and cells the case
names. The values are OURS; each cell's meaning is cited in
`ref/pimf/shoen.py`.

### Measured (`python3 ref/pu/synth_shoen.py --suite`)

10 kinds, 83 SYNTHETIC cases: 34 equal, 6 exc-equal (compared at 1927, as
family (A)), 32 class-equal (pimf names VPIM's exit class and the held
words leave by it, as family (D)). Pinned: 2 unequal and 2 class-unequal
cases (the FINDINGs below), 7 UNREACHED (pimf does not model them; the
held result pinned), and the STOP each accepted shoen case reaches.
202 distinct held words, **146 run by no pinned run, synth_check or
synth_scsi** (158 by no pinned run), among them every word of 3211-321a,
1db0-1dd9, 2152-2160, the shoen entries' checks, and the multiply's table
rows 1d81-1d85, 1d90, 1d9b, 1d9c, 1d9e (on 05eaeafd; scratch count:
the words `pu_coverage.measure` collects from its four drivers, synth_scsi's
`--words`, and synth_check's `run_case` words, as it has no `--words`).
Rebased onto 6107fba6 (families (A) extended, (B) fourth, (C) goal packet,
(D) third and (E) first merged): the suite passes with every pin
unchanged; 137 of the 202 are run by no pinned run, synth_check,
synth_scsi or synth_code (the same scratch count).

| kind | census | cases | equal | exc-equal | class-equal | pinned other | held words |
|---|---|---|---|---|---|---|---|
| save | 3738 | 6 | 5 | | | 1 UNREACHED (offset 100h) | 4 |
| restore | 2478 | 5 | 4 | | | 1 UNREACHED (slot never written: held STOP 3219) | 6 |
| current_processor | 396 | 6 | 5 | | | 1 unequal (FINDING 1) | 7 |
| current_node | 285 | 7 | 6 | | | 1 unequal (FINDING 1) | 7 |
| calculate_priority_from_current | 36 | 21 | 14 | 6 | | 1 UNREACHED (X unbound: held suspend, STOP 4d82) | 76 |
| system_timer | 3 | 4 | | | | 4 UNREACHED (held only, below) | 12 |
| start_shoen | 18 | 7 | | | 7 | | 36 |
| allow_shoen_resource_report | 17 | 7 | | | 7 | | 36 |
| add_shoen_resource | 20 | 12 | | | 11 | 1 class-unequal (STOP 0de2) | 38 |
| raise | 73 | 8 | | | 7 | 1 class-unequal (FINDING 2) | 52 |

The ten kinds are 7,064 of the boot's instructions (census counts above).

### The routines

- **save 3211 / restore 3215** (VPIM `klb_save` / `klb_restore`,
  `klb_argument.psl.c` 1031-1090; `str_klbreg_save_area.psl.c`): the
  register's word, as it is (a REFo, REFx, LISTx, ATOMx all copied, no
  dereference, no tag change), to or from the KL1-B register save area at
  the offset. The area is at **(10 : 1100)**: 3212 / 3216 build the
  immediate 1100 (rassy SC2F b) and 3213 / 3217 add (10 : 0). PLACEMENT,
  INFERENCE: no held source names that cell (PIMM.PARAM's area-5 map has
  A:001000 "Original Network Path Table", onptb, then A:001800; the CSP's
  `csp_system_address_table` names no (10 : N) past c0). The offset is the
  S-stage MDR1 (c16, below); a never-written slot STOPs at 3219 on the held
  words, and pimf refuses it too.
- **current_processor 1db0**: A[x], A[y], A[z] := (10 : 0) peno, a4 pecx,
  a5 pecy, read whole (`MDR1 <- [MAR1++]`). The contract is PIMOS's use
  (`current_processor(Cluster, X, Y)`, X * Y the PEs; pimm.py's note);
  VPIM's PIM/s form has two outputs.
- **current_node 1db7** (VPIM `kblt_b_current_node`, `klb_body_blt_cont.
  psl.c` 1803-1820): Node := peno - the foster parent's min node, Total :=
  its node count. The held words read the foster parent's (R13) cell 15
  and take min from its upper 16 bits (1dbb), the count from its lower 16
  (1dbd). VPIM keeps the two in separate words (`str_fp_record.psl.c`
  284-285, offsets 24 / 25); the packing is INFERENCE read off the held
  words (circular for the packing only). Cell 15 is the one the held boot
  fills from [a0], `pmp_pes` in the CSP's table (`u3_goals.PARAM_A0`,
  {INT, 1} since F4's thirty-third milestone, {INT, 0} before).
- **calculate_priority_from_current 1dbe** (VPIM `kblt_b_calculate_
  priority_from_current`, `klb_body_blt_cont.psl.c` 1253-1338): X
  dereferenced, -4096..4096; X >= 0: P := cur + ((high - cur) >> 12) * X;
  X < 0: P := cur + ((cur - low) >> 12) * X; high / low the foster parent's
  cells 9 / 10, cur R12 (cpr). The held 1dc3-1dd5 are those two arms
  (1dc4 R13 + 9, 1dce R13 + 10, 1dcc negates X), the shift logical, and the
  multiply 1d92. Every arm run is equal: zero, 1, 7, 100, 0x123, 1000,
  4096, -1, -7, -100, -4096, a zero span (high = cur, low = cur), and X
  through a REFo (the cell freed onto R19 with VECT1o: the 0d87 detour, as
  `arith.int_operand_y`) and a REFx. R03 after the multiply is
  `arith.mul_lc`'s count (HELD-derived scratch). Range and illegal input
  are exc-equal (W10 8 / 1; R03 := 1 on the illegal arm; a REF to an atom
  leaves A[x] := the atom, VPIM's in-place dereference).
- **system_timer 2152**: reads the plain cells 10 and 3a in PIMM.PARAM's
  "Extended Control Registers (constant area)", A:000000-00003F (3a read
  until two reads agree, 215a-215d: a hardware counter). No held source
  gives those registers, so pimf does not model it. Held only, on OURS
  cell values: A[x] := {INTo, [3a]}, A[y] := 0 - [3a] (4 cases pinned);
  [10] changes nothing in them. The 2154 branch to 2161-2167 is NOT run.
- **start_shoen 1400, allow_shoen_resource_report 133e,
  add_shoen_resource 131c, raise 1adc**: classified (no held source gives
  PIM/m's shoen record, so an accepted arm compared for equality would be
  circular). pimf names VPIM's class (`klb_body_blt_shoen.psl.c`: SHREC
  accepted, unbound suspends, else illegal input at the argument; add
  checks Shoen, High, Low in that order; raise checks Tag); the harness
  reads the held exit: 1924 / 1920 entered with W10 = argument + 1
  (`ILLEGAL_AT`: 1 / 2 / 3, the third seen for the first time here,
  INFERENCE), 4d70-4d8f entered (suspend), or the routine's first word past
  its checks (`ACCEPT_WORDS` 1403 / 1341 / 1325 / 1ae1, read off the
  traces). The held words check in VPIM's order and refuse a foster parent
  record ({FPREC, R13}). Accepted cases run until the shoen record's first
  read and STOP there (pinned, held only): 157f (start / allow), 15d3
  (add), 195d (raise, its new record off 3331).

### FINDINGs (pinned in `synth_shoen.FINDINGS`)

1. **current_processor / current_node keep the cells' tags.** The held
   1db3-1db5 and 1dbc / 1dbd write the words as read ({ATOM, 3} at (10 : 0)
   gives A[x] {ATOM, 3} / {ATOM, 1}); VPIM stamps INT on every output
   (`p_SetImmediateType(INT, ...)`). Held words 1db3, 1db4, 1db5, 1dbc,
   1dbd. Equal while the CSP's cells hold INTo (u3_goals' PARAMS, OURS).
2. **raise waits for Info.** The held 1adf calls 0d88 on A[y] and suspends
   on an unbound Info (4d80); VPIM's `kblt_b_raise` dereferences Tag only
   and pimm.py's `i_raise` waits for Tag only. Data is dereferenced by the
   non-suspending 0d80 (1ae0; unbound Data accepted, as VPIM). Held words
   1adf, 0d88, 0d8e, 0d8f, 0d90, 0dd2, 0de0, 0de1, 0dda, 0de3, 4d80, 4d81.
3. **Against pimm.py** (decision 4: pimm.py untouched), not a contract
   FINDING: on the boot's state current_node's Total was 0 (cell 15 =
   PARAM_A0, then OURS {INT, 0}) where pimm.py gives 1; since F4's
   thirty-third milestone PARAM_A0 is {INT, 1} and the two agree; current_processor gives
   the CSP's peno / pecx / pecy where pimm.py gives 0, 1, 1; save / restore
   use (10 : 1100) .. (10 : 11ff), pimm.py its own 256-slot area (OURS).

### Decisions (each with its injection; OBSERVED in `synth_shoen.INJECT`)

| decision | words / kinds | label | injection | observed |
|---|---|---|---|---|
| save / restore form ('c16', None): MDR1 := the offset (wait_integer's OS1F 1) | save, restore | INFERENCE | `synth_h_saverestore_form_off` | 11 cases, save restore |
| c16 vs z (the offset's low byte) | save, restore | NOT discriminated (every y 0 but the UNREACHED case) | `model_h_save_offset_z` | 0 cases |
| current_processor / current_node (None, None) | 1db0, 1db7 | OURS (as scsi_init) | `synth_h_proc_node_form_off` | 13 cases, both |
| calculate_priority_from_current ('x', None) | 1dbe | INFERENCE, identical nano-code to calculate_priority_from_minimum | `synth_h_cpc_form_off` | 21 cases |
| 2156 shift_left (rassy 'xr shift_left N' form) | 2156 | INFERENCE, word-scoped; result NOT discriminated | `synth_h_timer_shl_off` | 4 cases, system_timer (STOP 2156) |
| 0dd3 ADF 3 = (mdr1, mar1): the same microword as 0da2 (family (B)) | 0dd3 | INFERENCE, word-scoped | `synth_h_adf3_0dd3_off` | 3 cases (the REF-to-SHREC ones) |
| start / allow / add ('x', None), raise (None, None) | 1400, 133e, 131c, 1adc | INFERENCE (EMO2 differs) / OURS; NOT discriminated by value (each entry calls 0d87, which reads A[x]) | `synth_h_shoen_forms_off` | 34 cases, all four |
| model: peno / pecx / pecy in that order | current_processor | HELD-SOURCE (PIMOS) | `model_h_prc_xy_swap` | 5 cases |
| model: INT stamped (VPIM) | both | HELD-SOURCE | `model_h_prc_keep_tag` | 2 cases (the FINDING cases turn equal) |
| model: cell 15 min << 16 \| count | current_node | INFERENCE | `model_h_node_halves_swap` | 6 cases |
| model: the range is +-4096 | calculate_priority_from_current | HELD-SOURCE | `model_h_cpc_limit_4097` | 2 cases |
| model: X < 0 uses cell 10 (low) | calculate_priority_from_current | HELD-SOURCE | `model_h_cpc_low_is_high` | 3 cases |
| model: only SHREC is a shoen (not FPREC) | start, allow | HELD-SOURCE | `model_h_shrec_any_record` | 2 cases |
| model: add checks High before Low | add_shoen_resource | HELD-SOURCE | `model_h_asr_low_first` | 2 cases |

`--suite` (in `run_tests.sh`) asserts the counts, the FINDINGs and the 14
injections. `tools/inject_rediff.sh` does not run these, as for
synth_check and synth_scsi.

### INFERENCE / OURS

- INFERENCE: the save area's place (10 : 1100); the forms above; 2156's
  shift; 0dd3's ADF 3; cell 15's packing; W10 = argument + 1 (3 new);
  `ACCEPT_WORDS`; system_timer's cells as hardware registers.
- OURS: every case's values; peno / pecx / pecy and the timer cells; the
  shoen handles' records (not planted).
- HELD-derived scratch, compared because nothing is masked: R03 after the
  multiply, R03 := 1 on the illegal arm, VECT1o on the freed REFo cell.

### Not run, or left

- **create_shoen** (27): the entry reads MinPrio (0d87) and MaxPrio
  (0d88), then STOPs at 1699 (CNDF 1, not decided at that word); MinPrio
  not an integer exits by 1925 (W10 not read). PIMOS's operand order
  (MinPrio, MaxPrio, ExcepMask, Code, Argv, ^Report, ^Shoen, two cells) is
  not VPIM's (Code, Argv, ParamVect, ^Report, ^Shoen), so the class
  contract needs the PIMOS kernel's shoen.kl1 read first. Not pinned.
- **enqueue_goal_to_processor** (279): its set-up (ODPF 1 with ODSF 3) is
  not decided; the critical-path work on goal delivery owns that routine's
  receive side. Not run.
- **to_processor** (137): pimm.py's own opcode 22:02 (`asm/pimm_stubs.py`
  TO_PROCESSOR, "not a PIM/m instruction either"); the firmware's decode
  table has no entry there. Nothing held to run: closed as a negative.
- **set_timer** (1): 22:FF decodes to **modname_to_module** (2a0e) in the
  held table; the image has no entry named set_timer, and no timer or
  alarm entry but system_timer. PIMOS's assembler gives 22:FF to both
  names (`inst_tab.kl1` 371 / 373). Probed (not pinned): with the s_tag
  form (ODPF 6, tag immediate INTo), an INT first operand takes 2a0e and
  reads (10 : 47) (named by neither the CSP's table nor PIMM.PARAM),
  STOP 2a2b; a string takes the other row 2a1e, a new variable (3320),
  then 3d6a, STOP 3d72. Which built-in 22:FF is on PIM/m is not decided.
- **add_shoen_resource with an unbound Low**: 0d89's unbound arm STOPs at
  0de2 (JMPF 1 multiway on 0dd8, the low-bit source not decided), where
  0d87's and 0d88's arms (0dd9 / 0dda) run. Pinned class-unequal (a STOP,
  not a FINDING).
- The accepted shoen arms (the record's layout), raise's exception record
  (195d), system_timer's 2161 arm, the suspensions past 4d82.

## Moved by F4's thirty-third milestone (2026-12-19)

system_timer is modelled (4 equal): X1 is main memory's cell 3a, X2 is
0 - the register [3a], R0e := 0; the cells' values stay OURS
(boot_assumptions.md). raise runs on ipl:boot/0 (ref/pimf/raises.py); here
its 8 cases are class-equal. current_node's Total is 1 (PARAM_A0).
