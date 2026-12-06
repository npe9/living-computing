# F2: the routine harness (`routine_check.py`, 2026-12-05)

`docs/pu_fast_plan.md` F2. `ref/pu/routine_check.py` runs the held words
for one KL1-B instruction from a pre-state the firmware-level model
(`ref/pimf/`, F1) generated, and compares the post-state with the model's
own step. The method, the labels and the injections are in the file's
header. In short:

- **Pre-state.** pimf runs from u3e's CSP-built start and drives itself.
  At a sample point its state (`ref/pimf/state.py`) goes into a FRESH
  `PU`. The dead parts are poisoned or unset, and R04 is set to
  {COD, pc + 1}. The held words then run through `setup.FORMS` (the S
  stage). Nothing carries over from an earlier ref/pu step, so every
  sample is MODEL-STARTED.
- **Compared.** R (with R04), A, the whole memory, W1f, istr, the
  `state.FLAGS` and the next pc. No field is masked.
- **Samples.** Each census row of a kind and operand shape whose first
  index is below 1151 (ORDER_SPLIT) is run AT that index (u3e's step k), and at N - 1
  more of the model's occurrences of the shape the model has there.
  - The census shape is taken on `pimm.py`'s registers, the model's on
    the firmware's. They differ where `pimm.py` keeps a reference the
    firmware has dereferenced, or marks a pointer. Both shapes are
    printed.
  - Shapes no census row lands on are MODEL-ONLY rows.
  - `tools/boot_census/form_shapes.tsv` holds the census rows.
- **Reach.** pimf runs 1150 instructions: u3e's k 0-1151, with the
  firmware-order segment 1150.1-1150.4 (the slit switch) between 1150
  and 1151, at about 265k instructions/s. It stops at k 1152,
  `switch_on_non_vector` on an unbound REFo. (It stopped at k 1150 after
  F3 (C), at 1142 before.) None is filled from FORMS or from `pimm.py`.
  Since F3 (C), past 1152 (2026-12-06; `u3e.md` "U3e, F3 family (C), past
  1152"): pimf runs 1152 instructions to u3e's k 1153, whose otherwise
  picks the boot goal, and stops at its code, cell 202 (no instruction
  cell); `REACH_STOP` 1157, pimm.py's end. `--suite` re-pinned: 65 of 66
  form kinds all equal (`switch_on_non_vector`'s REFo sample at 1152
  equal), 281 of 284 samples; `--strict` 1152 boundaries, 1147 equal. The
  `--table 3` / `--calibrate` counts on this page predate that step and
  were not re-measured.
- **Past 1150: by kind + shape (plan decision 4, owner 2026-12-05).**
  From 1150 on, the firmware's order is not `pimm.py`'s, so a census index
  at or after `ORDER_SPLIT` (1151) names `pimm.py`'s instruction, not the
  model's. Such a census row is sampled by kind + shape in pimf's own run:
  the model's occurrences of the same kind and MRB-blind key, marked "by
  kind + shape" in the row. It is never sampled at its index. With no
  model occurrence it is UNREACHED. A step k written `K.J` is the J-th
  firmware-order instruction after u3e's K.
  - The match is the census key against the model's key, and the two are
    known to differ where pimm.py keeps a reference the firmware has
    dereferenced (e.g. census REFo,REFo,VECT3o, model REFo,VECT3o,-). So a
    by-shape row can miss (UNREACHED though the model runs the kind) or
    pair with a model shape that is not the census's.
  - The model's start holds cell 201 (`u3_goals.CELL_201`, an OURS
    placement, INFERENCE), so its pre-states past 1150 rest on it.

## Measured (2026-12-05, `--table 3`, after F3 family (C) continued)

- **Kinds.** 66 of the 91 form kinds run (80 before F3 family (A)). 64 have every sample equal.
  - `put_structured_constant` stops on a named field (31db, below).
  - `switch_on_non_vector`'s model-only REFo,REFo,REFo sample is k 1152,
    the reach stop, where pimf and ref/pu both stop.
  - The other 25 kinds never occur in the model's run (the 14 of
    the 80 first seen in the census at k 1184 or later), so they are not reached.
- **Census shapes.** 271 run, 268 of them equal. Two are run by kind +
  shape past 1151, both equal: `wait_atom` REFo,REFo,REFo (census first
  1155) and `otherwise` STRGo,INTo,- (census first 1156). One is not
  run: `wait_nil` at 177, a step u3e skips as declared.
- **Model-only shapes.** 13, 12 equal. New: `proceed` REFo,REFo,REFo
  (the proceed at cell 201, equal) and `switch_on_non_vector` (k 1152).
- **Samples.** 572 in all (MODEL-STARTED), 566 equal.
- **Unreached shapes.** 8056 (8019 with the 80 kinds before F3 family (A)).
- **Other runs.**
  - `--calibrate` runs every boundary the model reaches: 1151, of which
    1145 are equal. The six that differ are the 5
    `put_structured_constant` samples and k 1152.
  - `--suite`'s N = 1 sample: 66 kinds, 64 all equal, 271 census shapes,
    13 model-only, 284 samples, 280 equal (SUITE_PIN). `--strict` equals
    `--calibrate`: 1151 / 1145, stop at the model's j 1150 (k 1152).
- **Time.** `--suite` takes about 18 s.
- After F3 (C), before it continued: 66 kinds, 65 equal, 269 shapes,
  568 / 562 samples, 1145 / 1139 boundaries, stop k 1150. At F1's close:
  65 of 79 kinds, 267 shapes, 565 / 560 samples, 1137 / 1131 boundaries,
  stop k 1142.

## The named fields

**`put_structured_constant`, 31db.** The entry word's JMPF 1 `end?`
tests a COND that no word of the instruction formed. ref/pu's continuous
u3e run carries the previous instruction's COND across the boundary: it
is False at all 5 occurrences, formed 2-5 cycles earlier by the previous
instruction's words. So COND is a live latch at this boundary.
`ref/pimf/state.py`'s NOT STATE list ("COND ... never outlive a word")
and `live_u3e.py`'s poison probe, which does not poison COND, both miss
it. `--fields` tries two readings:

- **`carried`:** the previous instruction's last COND, from its held
  words run cold one step earlier. 4/5 equal. At k 0 there is no previous
  instruction in the model.
- **`s_tag`:** the S stage's ODPF 4 tag test of the fetched cell (MDR1)
  against the entry's immediate 05 (LISTx), MRB-blind. 5/5 equal.
  Labelled INFERENCE: the nano-code has ODPF 4 and the immediate, and
  `setup.FORMS` 'label_cell' does not use them.

Both readings give False on every sample, because the constants met are
STRGx. So the two are NOT discriminated.

**`enqueue_goal_with_priority`, k 1142 (`--p1142`): decided (F3 family
(C), 2026-12-05).** F2 left two questions open here. Both are now decided
on the held words, MODEL-STARTED from pimf's pre-state (x = 0e, A[0e] =
{INT, ed7ff128}, R12 = cpr = 0, R15 = {GOAL, ffff50}). The routine runs
to its end: 45 words, 4c5c-4c66 with 4c25-4c2e, 3349 and 4d1a-4d3e.

`--p1142` runs all six combinations against pimf's own step, OBSERVED:

| S-stage MDR1 | 4c5f YR | result |
|---|---|---|
| the label | EM3 (1) | **equal** |
| the label | R19 | R16 = ccc + R19's address (e0008fd2) |
| the label | W0d | R16 STALE (W0d is dead) |
| A[x] | EM3 | cell 12 {COD, ed7ff128}: the priority as the code |
| A[x] | R19 / W0d | both differences |

**The S-stage MDR1 is the label** (setup FORMS `label_mdr1`,
`LABEL_MDR1_ODSF`). R15 goes into MDR2 (`LABEL_MDR1_MDR2_EMO1`).
- Nano-code: OS1F 2 is the thesis's source (2), "an operand field of the
  instruction" (printed p.128). The three other OS1F 2 / EMO1 5 entries
  put the label in the register their ODSF names (enqueue_goal_external
  ODSF 1 and execute_external ODSF 3: MAR1; execute ODSF 2: MDR2) and
  R(10 | EMO1) = R15 in a data register. So ODSF 0 is MDR1, the one left.
  INFERENCE with support.
- The held words: 4c5c writes W10 := MDR1 (the S-stage value) while it
  loads MDR1 := opd9 = A[x]. CNDF a tests the S1 tag (A[x]'s, INT), so
  COND is the priority's tag. That is why F2 saw COND true under both
  readings: COND never looked at the S-stage MDR1. 4c5d keeps the
  priority in W11. The record's code cell is {COD, W10} (4c26), as in
  enqueue_goal's 4c03.
- Discriminated. With MDR1 := A[x], cell 12 holds the priority, where
  pimm.py's code is the label (u3e FAIL 1142, injection `egp_mdr1_x`).
- R15 in MDR2: 4c5e makes R15 := MDR2 - 1, crr - 1, as 4c0e does. Only
  "known vs STALE" is discriminated (`egp_mdr2_stale`: R15 STALE). The
  value is not, as for enqueue_goal_external (quota near 2^24).

**4c5f's YR is the immediate EM3**, neither F2 candidate
(`pu.RULES['s2_imm_wrbf']`, word-scoped `S2_IMM_WRBF_WORDS = {4c5f}`).
- The select is on the S2 bus (SC2F d, SD2F 1), not S1 or DSTF.
  HELD-SOURCE: rassy's `sc2f/8` (@24b7, a hash on SC2F) arm d
  (@266f-2674) prints hex(EM3), its argument 4, and tests no WRBF. Its
  arm e (@2675) is the one that reads more arguments. So the S2 select
  d is EM3 with WRBF set as well as clear (`S2_IMM` covered only WRBF
  clear).
- Here EM3 = 1, and 4c60's R16 := MAR2 + YR is ccc + 1, enqueue_goal's
  count.
- Census: 21 image-2 words have SC2F d, WRBF set and an S2 destination,
  and none was run before. EM3 is 1-7 or f in all of them. EM1 is over f
  in 9 of them, where R(10 | EM1) would name no register. 8 of
  `wsel_d_em1`'s 14 counter-examples (0517, 0ab4-0abc, 1989, 357c, 4172,
  4c5f, 63d6) are such S2 selects, not that rule's at all.
- Word-scoped, as `PULL_WRBF_WORDS` (500b) is for the same arm table.
  The other 20 words are read, not run.
- Injections: `s2_imm_wrbf_off` STOP 1142 at 4c5f; `egp_yr_r19` FAIL
  1142 R16 e0008fd2; `egp_yr_w0d` STOP 1142 at 4c5f (read of W0d, never
  set).

**4c60**: SC1F select d, WRBF clear, EM1 11, JMPF b to 4c92 (EM2 09, EM3
2): MDR1 := W11, the priority 4c5d kept. `LONG_EM1_FREE_W_WORDS` gets
4c60 (INFERENCE, as 3452). Injection `long_em1_free_w_4c60_off`: STOP
1142 at 4c60. Not taken (no slit event), so 4c61 carries on.

**The routine** (u3_goals `cmp_enqueue_priority`, pimf
`enqueue_goal_with_priority_4c5c`). It is VPIM's
`f_PushGoalToStackWithPriority_Sub` (`functions/f_reduce_goal_queue.psl.c`
194-310, HELD-SOURCE for the algorithm), with PIM/m's own entry layout:
- the record (R10's): {GOAL, n}, the arguments, 12 {COD, label}, 13 the
  priority, 14 R13, 15 the link (4c25-4c2e). R10 := R1b as it stands (4c2e
  MAR1 := R1b, 4c62 R10 := MAR1: HOOKo in u3e, REFo in `prio`, so the two
  samples tell "as is" from {HOOKo, ..}). R1b := its link (3349); crr - 1,
  ccc + 1.
- the goal stack entry: gseb (cell b6) + (priority >> gsesh (cell b7)) x 4
  (4d38-4d3e), the PIMM.PARAM names. VPIM `s_GetEntryPosition`
  (`structures/str_pr_goal_stack.psl.c` 460-472) also uses 4-cell
  entries. The current goal's entry C uses R12 (cpr).
- E differs from C (4d1c-4d1d): the goal goes onto E's own stack, [E] :=
  {HOOKo, record}, cell 15 the old [E] (4d1f-4d21). R14 is untouched.
- E was empty (4d20 CNDF 9 on nil), above C (4d21 CNDF 3) and no higher
  entry is set (pstr = W1f bit 16 clear, 4d22). This is VPIM's (2.a),
  "the first goal of a priority above the current one":
  - pstr |= 10000 (4d25, ALF 3 EM2 19 = or) and MCF set_slit_check;
  - hpr := {REFo, E} ((10 : 20) decimal is `hpr` in the CSP's
    csp_system_address_table, cell a0000014);
  - [E + 1] := {REFo, C}, the lower link;
  - [C + 2] := {REFo, E}, the higher link.

  The VPIM counterparts are s_InsertAsHighestStackEntry, s_SetMaxPriority
  and b_SetEventFlag(_HIGH_PRIO_GOAL_EVENT).
- Labels:
  - PIM/m's entry offsets (0 goal, 1 lower, 2 higher) are the held
    words'. VPIM's are 2, 0, 3, with the physical priority in 1.
  - Bit 16 as the high-priority event is INFERENCE from VPIM (its flag
    is `_SCR_FLAG_10`).
  - The index is PRINTED: PIMM.PARAM's own comment on gsesh is "Goal
    Stack Entry Table "GSET" Shift Count (16'20 - log2(Entry))"
    (`docs/pseudo_pimm_microcode.md` "gseb = 10:B800"). The held 4d3b
    computes exactly 32 - [b7] = log2(entries) = 8, and 4d3c shifts
    the priority right by 32 minus that (rassy `shift_right_32m`).
  - The structure is PRINTED for Multi-PSI/V2: "a goal stack table ...
    pointers to goal stacks corresponding to physical priorities. The
    processor picks up the topmost goal of the highest non-empty goal
    stack" (TR-585 sec. 3). The pre-emption is printed there too: the
    leftmost goal runs next "unless the goal stack of the higher priority
    has a goal" (TR-715 4.1), and every reduction ends with a slit check
    (TR-715 4.1). These are quoted in `docs/literature_gaps.md`
    "Multi-PSI/V2".
  - No TM-862 page and no other pim/docs text gives hpr, the entry's
    cell order or pstr's bits; grep of pim/docs found only PIMM.PARAM's
    names.
- R16 (ccc) counts the goals on higher entries too (u3_goals `r16_check`
  `prio_goals`, VPIM's `D_GoalCntInStack` at PUSH). Injection
  `r16_no_prio`: FAIL 1142.
- pimm.py has one ready queue and drops the priority (OURS). Its record
  is mapped to the firmware's, and its link is not compared.
- Arms not run (each a named FAIL in u3_goals, an Unreached in pimf):
  - a non-INT priority (4caa, the dereference);
  - a slit event at 4c60 / 4c28;
  - the R1b refill (3350);
  - E = C (4d1e, R14's push);
  - a non-empty E;
  - E below C (4d23, VPIM (1.c));
  - an existing higher entry (4d26, VPIM (3.a) / (3.b)).

**Samples.** k 1142 (u3e) and u3_goals `prio`'s 4 (priority 063fff9c,
entry a000b818) both take the (2.a) arm. The census has 60 occurrences in
all, in three shapes (a census re-run on this branch, `tools/boot_census/`
README): A[x] INTo and A[y] INTo 40 times, first 1142, sampled and equal
(`routine_check.py enqueue_goal_with_priority`); A[y] a REFo to a REFo 8
times, first 1606, and a REFo to an INTo 12 times, first 173,575,787,
both UNREACHED (past the 1150 stop).

**Injections, OBSERVED** (`u3e_ipl.py --inject NAME`, the first STOP /
FAIL; `pimf_vs_u3e.py --inject NAME` for the last):

| injection | what is broken | observed |
|---|---|---|
| `egp_form_off` | no set-up form | STOP 1142: no set-up form |
| `egp_mdr1_x` | MDR1 := A[x] | FAIL 1142: cell 12 26:ed7ff128, pimm.py's code {COD, e00027b2} |
| `egp_mdr2_stale` | MDR2 not R15 | FAIL 1142: R15 STALE, want crr - 1 |
| `s2_imm_wrbf_off` | `s2_imm_wrbf` off | STOP 1142 at 4c5f: select d (WRBF) with EM1 19 not decided |
| `egp_yr_r19` | 4c5f YR := R19 | FAIL 1142: R16 00:e0008fd2 |
| `egp_yr_w0d` | 4c5f YR := W0d | STOP 1142 at 4c5f: read of W0d, never set |
| `long_em1_free_w_4c60_off` | 4c60 not W(EM1) | STOP 1142 at 4c60: select d with EM1 11 not decided |
| `egp_undeclared` | the compare off | FAIL 1142: hpr a0000014, a000b802, a000bbb4/5, the record cells written, pimm.py no write |
| `r16_no_prio` | R16 not counting higher entries | FAIL 1142: R16 00:00000009 |
| `egp_no_links` (pimf) | no hpr / entry links in pimf | first unequal boundary 1142: mem a0000014 |

**Where it stopped next (F3 (C)).** 4d25 sets slit_check, so the next
instruction that tests it takes its event arm: u3e's 1150 `execute`,
4cc0's CNDF 7 EM1 19, then 4cc5. F3 (C) continued decided that arm and
runs it on the held words (the static reading "4cc5-4cd4 jump to 4c11,
the goal switch" was half right: execute only requeues; the switch is
proceed's event arm at cell 201): see [`u3e.md`](u3e.md) "U3e, F3 family
(C) continued". The census indices past 1150 are `pimm.py`'s order; this
harness samples them by kind + shape (above).

## Per kind (`--table 3`; samples = the census index + up to 2 more per shape)

| kind | census first | count | census shapes run (equal) | model-only (equal) | samples equal | UNREACHED shapes (instructions) |
|---|---|---|---|---|---|---|
| put_structured_constant | 0 | 2095 | 3 (0) | 0 (0) | 0/5 (31db) | 16 (1551) |
| put_vector_4 | 1 | 141293 | 4 (4) | 0 (0) | 6/6 | 180 (141272) |
| write_atom | 2 | 509673 | 3 (3) | 0 (0) | 6/6 | 191 (498425) |
| write_value | 3 | 6458268 | 11 (11) | 1 (1) | 27/27 | 391 (4595490) |
| write_marked_variable | 4 | 1296 | 1 (1) | 0 (0) | 2/2 | 38 (1294) |
| put_list | 6 | 2098246 | 3 (3) | 0 (0) | 4/4 | 284 (2095920) |
| write_variable | 8 | 4824560 | 7 (7) | 1 (1) | 14/14 | 348 (2108756) |
| set_atom | 18 | 300 | 1 (1) | 0 (0) | 1/1 | 24 (296) |
| set_value | 19 | 7084516 | 19 (19) | 1 (1) | 43/43 | 311 (2890374) |
| set_variable | 24 | 2141443 | 16 (16) | 0 (0) | 34/34 | 271 (1305715) |
| set_nil | 26 | 135 | 1 (1) | 0 (0) | 1/1 | 9 (133) |
| enqueue_goal | 28 | 1608880 | 10 (10) | 0 (0) | 23/23 | 194 (1076547) |
| enqueue_goal_external | 32 | 741 | 1 (1) | 0 (0) | 1/1 | 13 (512) |
| execute_external | 34 | 13953 | 2 (2) | 0 (0) | 3/3 | 15 (1046) |
| execute | 37 | 7767013 | 12 (12) | 1 (1) | 28/28 | 242 (3695568) |
| try_me_else | 38 | 17178867 | 9 (9) | 0 (0) | 24/24 | 128 (6204140) |
| switch_on_non_list | 39 | 5395407 | 7 (7) | 0 (0) | 15/15 | 113 (1787305) |
| switch_on_non_atom | 40 | 2842647 | 4 (4) | 0 (0) | 12/12 | 123 (2842535) |
| wait | 41 | 6486215 | 8 (8) | 0 (0) | 20/20 | 181 (4978802) |
| string | 43 | 2685529 | 4 (4) | 0 (0) | 10/10 | 73 (1093120) |
| wait_integer | 44 | 4698320 | 4 (4) | 0 (0) | 11/11 | 51 (4308761) |
| get_value | 48 | 4062463 | 7 (7) | 0 (0) | 17/17 | 99 (2044625) |
| proceed | 49 | 1854272 | 5 (5) | 0 (0) | 10/10 | 58 (372517) |
| display_console | 56 | 27 | 1 (1) | 0 (0) | 1/1 | 4 (4) |
| collect_value | 57 | 883421 | 3 (3) | 0 (0) | 6/6 | 247 (736836) |
| put_integer | 62 | 9599048 | 12 (12) | 0 (0) | 25/25 | 387 (6325681) |
| switch_on_non_integer | 65 | 9307102 | 7 (7) | 0 (0) | 17/17 | 126 (3466163) |
| less_than | 67 | 4152742 | 1 (1) | 0 (0) | 3/3 | 5 (183901) |
| b_shift_left | 79 | 823813 | 1 (1) | 0 (0) | 3/3 | 2 (16657) |
| not_less_than | 159 | 353848 | 1 (1) | 0 (0) | 2/2 | 6 (220601) |
| put_marked_value | 164 | 3610764 | 2 (2) | 1 (1) | 6/6 | 66 (2657027) |
| new_vector | 165 | 7589 | 2 (2) | 0 (0) | 2/2 | 27 (7561) |
| put_variable | 166 | 412540 | 4 (4) | 0 (0) | 10/10 | 211 (380077) |
| merge | 167 | 864 | 1 (1) | 0 (0) | 2/2 | 45 (672) |
| b_subtract | 170 | 49216 | 1 (1) | 0 (0) | 2/2 | 5 (47608) |
| put_value | 171 | 32817667 | 24 (24) | 3 (3) | 65/65 | 429 (7379011) |
| wait_nil | 177 | 233569 | 1 (1) +1 not run | 0 (0) | 1/1 | 4 (2721) |
| suspend | 178 | 1238822 | 3 (3) | 1 (1) | 5/5 | 17 (12686) |
| write_nil | 187 | 1777 | 1 (1) | 0 (0) | 1/1 | 27 (867) |
| read_variable | 348 | 13393217 | 12 (12) | 0 (0) | 33/33 | 334 (5972126) |
| switch_on_non_vector | 350 | 5275716 | 7 (7) | 1 (1) | 16/16 | 281 (5220949) |
| switch_on_constant | 351 | 2782188 | 3 (3) | 0 (0) | 9/9 | 101 (2019151) |
| collect_list | 357 | 2077022 | 1 (1) | 0 (0) | 3/3 | 42 (745820) |
| collect_vector | 358 | 2077516 | 1 (1) | 0 (0) | 3/3 | 134 (1959716) |
| put_constant | 389 | 254583 | 3 (3) | 0 (0) | 8/8 | 22 (239142) |
| floating_point_not_less_than | 390 | 30865 | 2 (2) | 0 (0) | 4/4 | 2 (30858) |
| otherwise | 391 | 3075278 | 2 (2) | 1 (1) | 6/6 | 20 (678483) |
| hash | 417 | 41636 | 1 (1) | 0 (0) | 3/3 | 3 (41629) |
| integer | 424 | 2010889 | 2 (2) | 0 (0) | 6/6 | 20 (1980024) |
| and | 425 | 244901 | 2 (2) | 0 (0) | 6/6 | 5 (202855) |
| set_vector_element | 429 | 1169866 | 2 (2) | 0 (0) | 4/4 | 21 (42634) |
| put_atom | 439 | 2183869 | 1 (1) | 0 (0) | 3/3 | 84 (2183865) |
| put_vector_0 | 447 | 49115 | 1 (1) | 0 (0) | 3/3 | 39 (20944) |
| get_bound_value | 448 | 3226107 | 3 (3) | 0 (0) | 9/9 | 23 (755052) |
| put_vector_3 | 449 | 447375 | 2 (2) | 0 (0) | 4/4 | 199 (420557) |
| write_integer | 452 | 129016 | 1 (1) | 0 (0) | 3/3 | 41 (45506) |
| b_add | 455 | 2766576 | 2 (2) | 0 (0) | 5/5 | 10 (23684) |
| new_atom | 475 | 10033 | 2 (2) | 0 (0) | 3/3 | 1 (10030) |
| put_reused_structure | 481 | 1023222 | 3 (3) | 0 (0) | 6/6 | 55 (816842) |
| wait_vector_3 | 898 | 494315 | 1 (1) | 0 (0) | 2/2 | 51 (494313) |
| set_marked_value | 946 | 305361 | 2 (2) | 1 (1) | 3/3 | 88 (76921) |
| wait_value | 1012 | 882848 | 1 (1) | 0 (0) | 2/2 | 20 (211309) |
| wait_atom | 1115 | 2014864 | 1 (1) | 0 (0) | 1/1 | 136 (2002491) |
| write_marked_value | 1121 | 273607 | 1 (1) | 0 (0) | 1/1 | 123 (273585) |
| calculate_priority_from_minimum | 1131 | 60 | 1 (1) | 0 (0) | 1/1 | 2 (19) |
| set_integer | 1184 | 37200 | 0 (0) | 0 (0) | 0/0 | 61 (37200) |
| put_vector_2 | 1194 | 1532752 | 0 (0) | 0 (0) | 0/0 | 289 (1532752) |
| wait_vector_2 | 1473 | 73521 | 0 (0) | 0 (0) | 0/0 | 63 (73521) |
| get_atom | 1491 | 269663 | 0 (0) | 0 (0) | 0/0 | 73 (269663) |
| get_nil | 8985 | 5366 | 0 (0) | 0 (0) | 0/0 | 51 (5366) |
| put_nil | 522640 | 12264 | 0 (0) | 0 (0) | 0/0 | 48 (12264) |
| put_vector_1 | 980731 | 604 | 0 (0) | 0 (0) | 0/0 | 33 (604) |
| read_variable_without_deref | 195116020 | 878007 | 0 (0) | 0 (0) | 0/0 | 422 (878007) |
| wait_vector_4 | 195117591 | 1360 | 0 (0) | 0 (0) | 0/0 | 37 (1360) |
| put_marked_variable | 195119510 | 838 | 0 (0) | 0 (0) | 0/0 | 82 (838) |
| wait_vector_6 | 195120787 | 195 | 0 (0) | 0 (0) | 0/0 | 9 (195) |
| wait_vector_5 | 195122342 | 144 | 0 (0) | 0 (0) | 0/0 | 13 (144) |
| wait_vector_1 | 195132314 | 199 | 0 (0) | 0 (0) | 0/0 | 7 (199) |
| set_marked_variable | 202668380 | 349 | 0 (0) | 0 (0) | 0/0 | 16 (349) |

**Injections re-run** (`tools/inject_rediff.sh 3b4ba3ff`): 446
injections, 0 lost, 0 superseded, 9 added (the u3e_ipl ones in the table above, all caught),
1 gained: u3_goals `reverse_sub_plain` (4d3b's `alu_gset` read as a - b)
now moves `prio`, FAIL 4: with its non-zero priority the goal lands on
another entry and the path takes 4d1e. It was not discriminated before
(priority 0). The 246 CHANGED differ in the pinned count or stop text
only (the moved u3e and `prio` pins).

