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
  index is below 1142 is run AT that index (u3e's step k), and at N - 1
  more of the model's occurrences of the shape the model has there.
  - The census shape is taken on `pimm.py`'s registers, the model's on
    the firmware's. They differ where `pimm.py` keeps a reference the
    firmware has dereferenced, or marks a pointer. Both shapes are
    printed.
  - Shapes no census row lands on are MODEL-ONLY rows.
  - `tools/boot_census/form_shapes.tsv` holds the census rows.
- **Reach.** pimf runs 1136 instructions (u3e's k 0-1141, at about 270k
  instructions/s) and stops at k 1142 `enqueue_goal_with_priority`. That
  instruction has no routine in pimf and no `setup.FORMS` entry. Every
  census shape first seen at or after 1142 is UNREACHED. None is filled
  from FORMS or from `pimm.py`.

## Measured (2026-12-05, `--table 3`)

- **Kinds.** 65 of the 79 form kinds run. 64 have every sample equal.
  `put_structured_constant` stops on a named field (31db, below). The
  other 14 kinds are first seen at k 1184 or later, so they are not
  reached.
- **Census shapes.** 267 run at their census index, 264 of them equal.
  One is not run: `wait_nil` at 177, a step u3e skips as declared.
- **Model-only shapes.** 12, all equal.
- **Samples.** 565 in all (MODEL-STARTED), 560 equal.
- **Unreached shapes.** 8022.
- **Other runs.**
  - `--calibrate` runs every boundary the model reaches: 1137, of which
    1131 are equal. The six that differ are the 5
    `put_structured_constant` samples and k 1142.
  - `--strict` runs the model with no harness input. It reaches 356
    instructions, and 351 of 357 boundaries are equal. The merger's
    `get_value` (u3e's k 339) is equal from the model's own pre-state:
    the held words take the reuse arm, as pimf does. The stop is
    `collect_vector`, and there both pimf and ref/pu stop.
- **Time.** `--suite` takes 15 s.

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

**`enqueue_goal_with_priority`, k 1142 (`--p1142`).** The model's
pre-state has x = 0e, A[0e] = {INT, ed7ff128}
(`calculate_priority_from_minimum`'s result) and R15 = {GOAL, ffff50}.
The entry is 4c5c, nano-code DFF 1, ODPF 0, OS1F 2, ODSF 0, EMO1 5.

- With no S-stage MDR1, 4c5d's JMPF f has no usable COND. 4c5c forms it
  from MDR1 (CNDF a; R0d := MDR1).
- The two S-stage readings, applied in-process only (`setup.FORMS` is
  untouched):
  - MDR1 := the label (enqueue_goal's form);
  - MDR1 := A[x], the priority.

  Both give COND true, because both values have tag INT. So 4c5d's call
  of 4caa is not taken, and the two readings are NOT told apart.
- Under both readings the run stops at **4c5f**: `YR := select d`, WRBF
  set, EM1 19. ref/pu reads a WRBF-set select d as R(10 | EM1) only for
  EM1 0-f, and every other such word in the image has EM1 0-f. The
  candidates:
  - R19 (fvp): R(10 | EM1) read past f;
  - W0d: the select's own number, as in `asm/mekbn.py --rtl`'s static
    `YR<-W0d` and the `wsel_d_off` reading.

  Given either one in-process, the run stops next at 4c60: select d with
  WRBF clear, EM1 11. W(EM1) needs EM1 10-1f, and 4c60's EM is also its
  jump to 4c92. So the value 4c5f reads is not used before that stop.

This is the F3 family (C) frontier.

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
