# F3 family (B): vectors and strings, SYNTHETIC (2026-12-06)

`docs/pu_fast_plan.md` F3, family (B): the vector and string built-ins.
The harness is `ref/pu/synth_check.py` (family (A)'s, extended), and the
model's routines are in `ref/pimf/vector.py`. Method as
`readme/family_a.md`.

## F3 family (B), first milestone

**Every result on this page is SYNTHETIC and MODEL-STARTED.** No kind
counts as done until it is re-run at a shape the boot reaches
(`routine_check.py`, once the u3e run passes 1152). The kinds are first
met past 1150 in the boot census (`tools/boot_census/full_kinds.tsv`:
`b_string_element` 1524, `string_element` 3448, `put_vector_5` 1873,
`b_vector_element` 522169, `vector_element` 523167), except `string`
(43, HELD at u3e; its other element sizes are SYNTHETIC here).

**The pre-states.** Family (A)'s bases (guard 67, body 455), with two
additions in `make()`'s `ext`:
- the instruction's register fields are set (x 2, y 1, z 0; a body's
  second cell `{00, 03 00 00 00}`, w4 = 3), since the bases' own fields
  overlap (b_add 455 has y = z = 0);
- the case plants its own structures at e0400000 (`FAMB_MEM`,
  `FAMB_SMEM`), above every cell either base holds:
  - a VECT3 {INT 11, ATOM 22, LIST}, a VECT1 {LISTx}, a VECT2 {INT 1,
    an unbound cell {UNDF, itself}};
  - a long vector of 7, header {VDESC, body}, {INT 7}, {INT 7} (the
    layout `heap.new_vector` and u3e's ninth step use);
  - strings of 16-bit x 4, 8-bit x 5 (pad 3), 32-bit x 2 and 1-bit x 27
    (pad 5), each {CDESC, pad << 27 | type << 24 | words} (pimm.py
    `string()`);
  - REFo cells to a vector, a string and an integer.

**The contract, not the held words** (`ref/pimf/vector.py`):
- VPIM `src/interpreter/klb_body_blt_struct.psl.c`
  `kblt_b_vector_element` 308-486 (index and vector dereferenced, the
  element read, its MRB put on and written back, A4 := A1),
  `kblt_b_string_length_element_size` 696-760.
- VPIM `src/structures/str_vector.psl.c` 591-643:
  `s_GetVectElementPosReg` reads the element "with the vector's MRB
  added in" (`s_ReadWithMRBor`, line 599); 243-275, `s_AllocVect1..6`
  (VECT1 off the one-cell list, VECT2 off the two-cell list).
- VPIM's guard file has no `vector_element` ("deleted (1990.02.14)",
  `klb_guard_blt_struct.psl.c` 17). Its guard built-ins take operands
  the instructions before dereferenced and type-checked (each
  `<PreCondition>`), so the guard's contract is the same read on a vector
  held directly and an index inside it.
- pimm.py `i_vector_element`, `i_b_vector_element`, `i_b_string`,
  `put_vector`, `marked()` ("integers and atoms are left alone").
- PDSS `emulator/deref.c` (through pimm.py's `deref`): a value reached
  through a REFx has its MRB on.

### Measured (`python3 ref/pu/synth_check.py`)

8 kinds, 44 cases: **42 equal, 2 pinned unequal** (FINDING below).
90 distinct held words run, 84 of them not run by family (A), **44 run
by neither family (A) nor any pinned run** (check_pu, u2_append,
u3_goals, u3e_ipl): 0d92 0d9c 0da2 0dab 0dcb 0dd0 3205-3208 333a-333c
3adb-3add 3ae9-3aeb 3df6 3df7 3e02 3e03 3e08 3e09 4d75 5000-5006
5011-5013 5018 5019 501c 501e 501f 5020 5021 5031.
All 32 kinds: 392 cases, 388 equal, 4 KNOWN_UNEQUAL.

| kind | cases | equal | words |
|---|---|---|---|
| vector_element | 11 | 9 | 28 |
| b_vector_element | 14 | 14 | 47 |
| string | 5 | 5 | 10 |
| b_string | 6 | 6 | 21 |
| put_vector_N[01] | 2 | 2 | 3 |
| put_vector_N[02] | 2 | 2 | 3 |
| put_vector_N[05] | 2 | 2 | 10 |
| put_vector_N[06] | 2 | 2 | 10 |

The cases:
- vector_element: every element of the VECT3 (o and x), the VECT1, the
  VECT2's unbound cell, the long vector's first, second and last (o and
  x);
- b_vector_element: the same, plus the vector and the index each through
  a REFo and a REFx, and both through REFos (two cells freed);
- string / b_string: the four element sizes, STRGx in the guard, and a
  REFo to a 16-bit and to an 8-bit string in the body;
- put_vector_N: each base once.

### The routines (the held words, read)

- **vector_element 5011-5013** loads MAR1 := A[x], MDR1 := A[y] itself
  and calls 501a, set_vector_element's bound check (seventeenth step):
  - 501a-501c: a short vector's n = (tag & f) >> 1 (tag_to_value);
  - 5020: index - n;
  - a long vector: 5022-5026, the size cell, then 502c.
  - 502d-502f read the element (4d70), and 502e writes R03 := the size
    word.
  - 5012 / 5013 write A[z]. An index out of range or a non-vector goes to
    5030 -> 504e -> the exception 1924 (not run).
- **b_vector_element 5000-5006**:
  - 0d87 (@(r1)) and 0d88 (@(r2)) dereference the vector and the index;
  - 5002 the same bound check 501a;
  - 5003 -> 3df6 / 3df7 put the element's MRB on through the tag table
    3e00-3e1f, e.g. 3e08 {LISTx, ..};
  - 5004 / 5005 write A[z] and A[w4] (the second cell, pulled);
  - 5006 R04 := next + 1 (the END_WORD_R04 form).
- **b_string 3adb-3aeb**: 0d87 on A[x], the descriptor's type and word
  count (3ae1-3ae8), A[z] := the element size, A[y] := the length, 3ae9
  R04 := R04 + 1 and the pull, 3aea A[w4] := the string.
- **put_vector_N[01] 31f9-31fb**: a cell off R19, A[x] and R02 :=
  {VECT1o, it}. **[02] 31fd-31ff**: off R1a. **[05] / [06]**: 3337 /
  333a, the sized pop beside 3331 / 3334.

### Decisions (each INFERENCE unless marked, word-scoped, each with an injection)

- **The forms** (`setup.FORMS`):
  - b_vector_element = set_vector_element's nano-code (ACF 0, DFF 3,
    ODPF 0, OS1F 0, ODSF 0, EMO2 14, the entry aside), and
    vector_element the same but DFF 2: no set-up (None, None). Each
    routine loads its own operands. `synth_vect_form_off`.
  - b_string = string's nano-code (ODPF 2, OS1F 4) but DFF 0 and the
    immediate: ('x', None). `synth_bstr_form_off`.
  - put_vector_5 / _6 = put_vector_3's / _4's: (None, None).
    `synth_pv56_form_off`.
- **CNDF 1 carry at 5020** (`pu.FAMB_CND1_WORDS`). This is the short
  vector's bound, as 502c is the long one's: COND = index >= n
  unsigned. It is discriminated by the in-range indices. The boundary n
  itself goes to the exception and is not run.
  `synth_famb_cnd1_off`, `synth_famb_cnd1_borrow`.
- **0dcb / 0dd0 keep MAR2** (`pu.FAMB_CANCEL_WORDS`, added to
  `CANCEL_KEEP_MAR2_WORDS`). These are the rows of 0d90's tag case for a
  VECT3 and a STRGo reached through a REFo, the same word as 0dcf. So
  0d95 returns the value reached. `synth_famb_cancel_off`.
- **ADF 3 at 0dab / 0da2** (`pu.FAMB_ADF3_WORDS`, added to
  `ADF3_WORDS`). These are the REFx rows of 0d87's and 0d88's
  dereference (0d9c's tag case): (mdr1, mar1) := the value reached
  (rassy's pair, HELD-SOURCE name). 0dab's em2_30 puts the REFx's MRB on
  the vector. Family (A) had left 0da2 STOP. `synth_famb_adf3_off`.
- **3ae9 pulls the second cell** (`pu.FAMB_PULL_WORDS`, added to
  `PULL_WRBF_WORDS`, as 500b). Without it, 3aea's opd8 is the first
  cell's opcode register (A0b). `synth_famb_pull_off`.
- **tag_to_value at 501a.** Its value is still NOT discriminated by
  an injection (`pu.TAG_TO_VALUE_WORDS`, only its presence:
  `synth_ttv_501a_off` takes the word out and it stops). What is new is
  that its result, a short vector's n = (tag & f) >> 1 read through R03
  and the bound, gives equal results on VECT1, 2 and 3 SYNTHETICALLY. No
  injection of a wrong value at 501a was run; a 6-bit vs 8-bit tag is
  NOT told apart.
- **pimf** (`ref/pimf/vector.py`):
  - R03 is the size word 502e writes, HELD-derived: {the vector's tag,
    n} for a short vector, {INT, n} for a long one. `model_vect_r03_off`.
  - 0d87 / 0d88 write R03 := the operand's position at their first word,
    whatever the operand (HELD-derived, as family (A)).
    `model_r03_pos_off`.
  - The guard ORs the vector's MRB into the element (VPIM).
    `model_vect_no_mrb_or`: the two FINDING cases become equal.
  - The body puts the element's MRB on and writes it back (VPIM).
    `model_vect_no_mrb_on`.
  - Through a REFx, the value's MRB is on (PDSS). `model_refx_no_mrb`.
  - w4 is the second cell's first byte (VPIM's layout).
    `model_w4_second_byte`.
  - put_vector 1 / 2 come off R19 / R1a (VPIM's `s_AllocVect1/2`), and
    5 / 6 off (10 : 5) / (10 : 6). The latter is INFERENCE from 3 / 4,
    not VPIM's sharing (`b_Alloc8`): the held words take (10 : 5) /
    (10 : 6) in both bases, whose (10 : 8) head is not empty, so
    `model_pv56_head8` gives a different record, not an Unreached.
    `model_famb_put_vector_off`, `model_pv1_r1a`, `model_pv56_head8`.

### Injections, OBSERVED (`synth_check.py --suite`, all on every case)

| injection | cases changed | kinds |
|---|---|---|
| synth_vect_form_off | 25 | b_vector_element vector_element |
| synth_bstr_form_off | 6 | b_string |
| synth_pv56_form_off | 4 | put_vector_N[05] [06] |
| synth_famb_cnd1_off | 16 | b_vector_element vector_element |
| synth_famb_cnd1_borrow | 16 | b_vector_element vector_element |
| synth_famb_cancel_off | 3 | b_string b_vector_element |
| synth_famb_adf3_off | 2 | b_vector_element |
| synth_famb_pull_off | 6 | b_string |
| synth_ttv_501a_off | 25 | b_vector_element vector_element |
| model_vect_r03_off | 23 | b_vector_element vector_element |
| model_vect_no_mrb_or | 2 | vector_element |
| model_vect_no_mrb_on | 3 | b_vector_element |
| model_refx_no_mrb | 1 | b_vector_element |
| model_r03_pos_off | 6 | b_string |
| model_w4_second_byte | 20 | b_string b_vector_element |
| model_famb_put_vector_off | 8 | put_vector_N[01] [02] [05] [06] |
| model_pv1_r1a | 2 | put_vector_N[01] |
| model_pv56_head8 | 4 | put_vector_N[05] [06] |

Family (A)'s 31 injections are unchanged: none of them changes a
family (B) case.

### FIRMWARE DIFFERS FROM THE CONTRACT (2 cases, `synth_check.FAMB_UNEQUAL`)

**FINDING (SYNTHETIC):** the guard vector_element on a vector held with
its MRB on (a VECT3x, a long VECTx) whose element is a pointer (a LISTo)
returns the element as it is, LISTo.
- The held words read the element at 502e (MDR1 := [MAR1]), go through
  4d70 / 4d71 / 4d74 (no change for a LIST), and write it at 5012 / 5013
  with no OR.
- VPIM's `s_GetVectElementPosReg` ORs the vector's MRB in, which gives
  LISTx.
- A constant element (INT 11 from the VECT3x) is equal either way.
- pimm.py's guard marks the element always (`taken()`), so it differs
  from both.
- Whether the compiler relies on a following `mark_element` (pimm.py's
  note) is not checked here.

### Observed, not compared (left out of the cases)

- **A constant held with its MRB on** (ATOMx 7 in a VECT1, ATOMx 3 in
  the long vector): the held words write it back with the MRB off
  (vector_element 5012, b_vector_element 3e05 {ATOMo, ..}).
  - VPIM's `s_MRBonReg` would set it.
  - pimm.py leaves constants alone.
  - Whether ref/pu's ALU path keeps a constant's MRB is itself not
    decided, so these cases were replaced by pointer elements.
- **An unbound element in b_vector_element** (the VECT2's {UNDF, itself}):
  - the held 3e12 writes {REFx, the cell} into A[z] and into the cell
    itself, a REFx to itself;
  - VPIM's MRB-on would give {UNDF with MRB}.
  - pimf raises Unreached (the representation of an unbound element is
    not decided).
- **A REF element**: b_vector_element on a REFo element goes 4d72 ->
  4d78 -> 0df0, STOP 0e02 (select d, EM1 1d, not decided). pimf:
  Unreached.
- The out-of-range index, a non-vector or non-integer operand: 504e ->
  the exception 1924, which is not run (pimf: Unreached).

### Bluespec and the sweep

`bsv/PimKl1Pu.bsv` mirrors the four word sets (5020; 0dcb, 0dd0; 0dab,
0da2; 3ae9). Lockstep PASS. The sweep moves (21262, 2293, 45879) ->
(21264, 2291, 45889), pinned. The FORMS and pimf changes reach no
pinned run.

### Re-diff (`tools/inject_rediff.sh 316f3d0d`, after the rebase)

472 injections re-run vs 316f3d0d: 0 lost, 0 gained, 1 changed, 0 added,
0 removed (caught in both 445, uncaught in both 27). The changed one is
again u3_goals `execute_mdr1_stale`, the traceback's path only.

Before the rebase, `tools/inject_rediff.sh 8c83441c`:

466 injections re-run vs 8c83441c: 0 lost, 0 gained, 1 changed, 0 added,
0 removed (caught in both 439, uncaught in both 27, the documented ones).
The changed one, u3_goals `execute_mdr1_stale`, differs only in the
traceback's file path (the temporary worktree vs this one).

### What remains in family (B)

- **string_element / b_string_element** (2.5M + 1.4M boot
  instructions). Probed to 50bb:
  - 509b / 509c is a multiway on the element type (DSTF e jr, 'goto jr'
    as 1da2 / 1da3: it runs with SPECIAL_DST_WRBF / MULTIWAY_JR there);
  - 50bb is CNDF 1;
  - 50ab / 50b2 shift_left;
  - 50b5 / 50ba are JMPF 1 returns with their own CNDF (J1_CNDF form);
  - 509a reads YR := W0d, a work register no word of the routine writes
    (STALE in the harness: 4 writers in image 2, 95 readers). Its value
    decides the even / odd element.

  NOT decided: the next milestone.
- set_string_element: 0d89's REF arm, STOP 0de2 (JMPF 1 multiway) on a
  REFo z.
- new_string: STOP 1e8d (JMPF 8, bit 26).
- vector / b_vector: STOP 3ad0 / 3ad1 (JMPF 3 case_branch with no set-up:
  ACF 4 / TDPF 4, the S stage's tag case not given).
- change_element_size, string_operation, copy_ / move_string_elements,
  search_character, string_less_than etc.: not probed.
- set_vector_element's synthetic arms:
  - a short vector writes R03 := {VECTn, n}, as vector_element, where
    pimf's `structs.set_vector_element_5007` writes {INT, n};
  - a long vector's last element takes a copy arm.

  Left for the owner of `structs.py` (the u3e path).
- put_vector_1 / 2's empty list (the refill), put_vector_N past 6 (the
  `put_vector` kind).
- Re-running every kind at a reached census shape, once the u3e run
  passes 1152.
