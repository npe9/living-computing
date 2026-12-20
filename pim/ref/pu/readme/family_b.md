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
All 32 kinds: 392 cases, 388 equal, 4 KNOWN_UNEQUAL. (After the second
milestone: 35 kinds, 450 cases, 446 equal.)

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

- string_element / b_string_element: done SYNTHETIC in the second
  milestone (below). Its probe note here ("509a reads YR := W0d, STALE;
  its value decides the even / odd element") is corrected there.
- set_string_element: done SYNTHETIC in the second milestone (below);
  the 0de2 stop noted here is not reached there.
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

## F3 family (B), second milestone (2026-12-06)

**SYNTHETIC and MODEL-STARTED, as the first milestone.** Same harness
and bases. **Where the readings live:** in `ref/pu/synth_check.py`
(`FAMB2_*`, `apply_famb2()`), applied to pu.py's sets for synth_check's
own runs only (its `main()`, before `save()`). So no pinned run and no
lockstep sweep word moves, and `bsv/PimKl1Pu.bsv` is not mirrored: moving
them into pu.py and the BSV is plan F5's batched catch-up. pu.py gets two
INERT mechanisms (code in pu.py that acts only on words in its set),
empty sets that only synth_check fills:
`MSTK_READ_POP_WORDS`, `SHIFT_LOW5_WORDS`, `SUB_WITH_ONE_WORDS` and
`ALU_CONST_EM1_SHARED_WORDS`.

### string_element (guard, 5058) and b_string_element (body, 505c)

Both call the subroutine 5098-50c1 (set_string_element 5062 calls it
too, below). The words, read from the runs (`synth_check.py -v`):
- 5058: MAR1 := A[x], MDR2 := A[y], CNDF c (STRGo, MRB-blind), call 5098.
  The body's 505c / 505d call 0d87 / 0d88 first, and 505e calls 5098.
- 5098: MDR1 := [MAR1] (the descriptor), MAR1 + 1, W1d := the index
  (CNDF d; 509d / 509e are the exits, XR := 1 not a string, XR := 2 the
  index not an integer).
- 5099: MDR2 := the type (ALF 2 EM2 7, the descriptor's top byte & 7).
- 509a: XR := W1d, YR := 1, and ALU MDR2 and 7.
- 509b: jr := 509a's ALU result.
- 509c: goto 50a8 | jr. The type picks the arm: 0 (1-bit) 50a8, 3 (8-bit)
  50ab, 4 (16-bit) 50ac, 5 (32-bit) 50ad. 50a9 / 50aa / 50ae / 50af go
  to the trap 6c21.
- Each size's arm forms the length from the word count and the pad
  (50a0 / 50b0 / 50b6 YR := descriptor shift_right_32m 5, the pad).
  Then it calls 50bb, the bound and the word.
- 50bb: MAR2 - XR, the index against the length.
- 50bc: MDR2 := index >> (32 - k), the word offset; k = 1b / 1e / 1f
  from 50a1 / 50b1 / 50b7.
- 50bd: MAR1 += it.
- Then each arm reads the word:
  - 1-bit 50a2-50a4: YR := index & 1f, << YR, >> 31;
  - 8-bit 50b2-50b4: YR := index << 3, << YR, >> 24;
  - 16-bit 50b8-50ba: index & 1 picks the low (50b9) or high (50ba) half;
  - 32-bit 50bf-50c1: the word.
- 5059: A[z] := MDR2 (INTo stamped), and ends unless COND. The guard's
  fail is 505a (A[z] restored) and 505b (R04 := R11 + 1). The body's is
  505f's branch to the exception 50c2.
- The body's 5060 / 5061: A[w4] := the string.

The first milestone's probe note "509a reads YR := W0d, which decides
even / odd" was wrong:
- 509a's S2 select d with WRBF set read R17 (ssp, by wsel_d_em1) before.
- rassy's sc2f/8 arm d prints EM3 there, an immediate (HELD-SOURCE, as
  4c5f), so YR := 1.
- Every path then overwrites YR before reading it, so the value is NOT
  discriminated.
- The parity is 50b8's 'XR and 1' on the index (W1d, 5098's).

**Decisions** (`synth_check.FAMB2_*`). Each is INFERENCE unless marked,
word-scoped, and has an injection:
- **509a S2 imm** (S2_IMM_WRBF_WORDS): HELD-SOURCE form, value NOT
  discriminated (`synth_se_s2imm_off`: 0 cases).
- **509b jr / 509c multiway** (SPECIAL_DST_WORDS, MULTIWAY_JR_WORDS, as
  1da2 / 1da3; rassy's jr and base(goto(jr)) names HELD-SOURCE): the
  previous word's ALU result.
  - `synth_se_jr_off`, `synth_se_multiway_off`: STOP.
  - `synth_se_jr_same_alu`: 509b's own result, the word count, takes the
    wrong arm or the trap.
- **50bb / 50ad CNDF 1 = carry** (CND1_WORDS, as 5020 / 502c): COND is
  index >= length, unsigned, so -1 is outside. Discriminated in both
  directions: the in-range indices and the boundary n (the guard fails
  at n, the body STOPs at the exception's 1927, so the body has no
  boundary case). `synth_se_cnd1_off`, `synth_se_cnd1_borrow`.
- **J1 CNDF at 509e and 50ba** (J1_CNDF_WORDS, as 297a):
  - 509e CNDF 2 with no ALU = zero (cnd_noalu 'zero'): COND true, the
    fail. `synth_se_j1_509e_off`: the non-integer index succeeds.
  - 50ba CNDF 3 = the element's sign: false, the end.
    `synth_se_j1_50ba_off`: the even 16-bit elements fail.
  - The other exits' CNDF are NOT decided, and none is needed. 509d and
    50b5 find COND already true (5098's CNDF d, 50bb's carry). 50b4 and
    50a4 find it false (50bb's). Each was taken out alone; no case
    changes.
- **50be pops the micro stack** (pu.MSTK_READ_POP_WORDS). SC1F e, EM1
  13, no destination: a read of 'mstk', rassy's special-register name
  for EM1 13 (SREG_READ_NAMES, HELD-SOURCE). The pop is INFERENCE. 50be
  is the out-of-range exit at 50bb's call level (from 50a1 / 50b1 /
  50b7). Without the pop, 50b5's return goes into 50b8's element read.
  - It is the only such word in image 2; syspsi has 72.
  - `synth_se_mstk_pop_off`: the 16-bit out-of-range cases succeed with an
    element (2 cases). In the 8-bit and 1-bit arms the wrong return also
    fails, so they do not discriminate the pop.
- **shift_left at 50a8, 50ab, 50b2, 50b3, 50a3** (GSET_SHIFT_WORDS, rassy's
  name HELD-SOURCE, as 3af2). `synth_se_shl_off` (STOP).
- **50b3's amount: its low five bits** (pu.SHIFT_LOW5_WORDS). 50b2's
  YR := index << 3 is not masked, so the 8-bit element 4 (amount 32) is
  read right only so. The GSET rule gives 0 for amounts 32-63, an OURS
  rule never discriminated before. Counter-evidence, kept: 50a2's
  'and 1f' before 50a3, a mask a 5-bit shifter would not need.
  `synth_se_low5_off`: the 8-bit element 4, guard and body (2 cases).
- **5060 pulls the second cell** (PULL_WRBF_WORDS, as 3ae9 / 500b), so
  5061 writes A[w4]. Without the pull it writes A0d, the first cell's
  op field. `synth_se_pull_off`.
- **0db0 ADF 3** (ADF3_WORDS, rassy's (mdr1, mar1), HELD-SOURCE name).
  0db0 is 0d87's REFx row for a string, the same word as 0dab. The
  string reached through a REFx gets its MRB on (em2_30).
  `synth_se_adf3_off` (STOP 0db0).
- **FORMS** (`FAMB2_FORMS`): string_element takes vector_element's
  nano-code, b_string_element b_vector_element's (DFF 2 / 3, EMO2 14,
  ACF 0, ODPF 0, OS1F 0, ODSF 0): no set-up, (None, None).
  `synth_se_form_off`.

**The contract** (`ref/pimf/vector.py` string_elem, string_element_5058,
b_string_element_505c):
- **The element:** VPIM `src/structures/str_string.psl.c`
  s_GetStringElement 707-748 (HELD-SOURCE): word pos / per-word + 1, then
  >> (per-word - 1 - pos mod per-word) x size, masked, INT with the MRB
  off. pimm.py string_element gives the same: element 0 is the top of
  the first word. `model_str_elem_low_first` (element 0 at the bottom).
- **The guard** (pimm.py i_string_element): anything but a string and an
  index inside it fails the guard. VPIM's guard kblt_string_element
  (klb_guard_blt_struct.psl.c 179-210) has the operands dereferenced and
  type-checked as its precondition. So the cases hold the operands
  directly, and a REF operand is Unreached. The held words fail the
  guard on a REFo string or index (observed, not compared).
- **The body** (VPIM kblt_b_string_element, klb_body_blt_struct.psl.c
  975-1070; pimm.py i_b_string_element): S and I dereferenced, A3 := the
  element, A4 := S (p_MoveWord, as dereferenced). An index outside, a
  non-string or a non-integer: the exception (Unreached). The end is the
  plain next pc (5060 R04 := R04 + 1 a word before the end, as b_string).

**Cases** (25 guard, 13 body, all equal):
- guard: the 16-bit string's four elements (even, odd, first, last),
  4 = n and -1 (fail), the 16-bit string with its MRB on;
- guard: 8-bit 0, 3, 4 and 5 = n (fail);
- guard: 32-bit 0, 1 and 2 (fail);
- guard: 1-bit 0, 1, 26 and 27 (fail);
- guard: a 1-bit string of 40 (FAMB2_SMEM at e0400350): 31, 32, 34, 39
  and 40 (fail);
- guard: a non-string (fail) and an atom index (fail);
- body: 16-bit 0, 1, 3; 8-bit 0, 4; 32-bit 1; 1-bit 26; the 40-bit 34; the
  16-bit with its MRB on; the string through a REFo and a REFx; the index
  through a REFo and a REFx.

**Held words:** 57 run, 45 of them not run by the earlier synth kinds,
and all 45 run by no pinned run either: 0db0 5058-5061 5098-509e
50a0-50a4 50a8 50ab-50ad 50b0-50c1.

**tag_to_value at 501a: a wrong value now.** synth_check wraps
`PU._alf2` at 501a (`TTV_501A_MODE`, injections only):
- `synth_ttv_501a_plus2` (the tag + 2, n + 1): 15 cases change;
- `synth_ttv_501a_value` (the value field instead of the tag): 16 change.

The tag's width is still NOT told apart (6-bit vs 8-bit): every vector
tag is under 40. Nor is the MRB bit, which 501b's 'and f' / '>> 1' drops.

### Injections, OBSERVED (`synth_check.py --suite`)

| injection | cases changed | kinds |
|---|---|---|
| synth_se_form_off | 38 | b_string_element string_element |
| synth_se_s2imm_off | 0 | (NOT discriminated) |
| synth_se_jr_off | 56 | b_string_element set_string_element string_element |
| synth_se_jr_same_alu | 56 | b_string_element set_string_element string_element |
| synth_se_multiway_off | 56 | b_string_element set_string_element string_element |
| synth_se_cnd1_off | 56 | b_string_element set_string_element string_element |
| synth_se_cnd1_borrow | 56 | b_string_element set_string_element string_element |
| synth_se_j1_509e_off | 1 | string_element |
| synth_se_j1_50ba_off | 5 | b_string_element set_string_element string_element |
| synth_se_mstk_pop_off | 2 | string_element |
| synth_se_shl_off | 29 | b_string_element set_string_element string_element |
| synth_se_low5_off | 2 | b_string_element string_element |
| synth_se_pull_off | 13 | b_string_element |
| synth_se_adf3_off | 1 | b_string_element |
| synth_ttv_501a_plus2 | 15 | b_vector_element vector_element |
| synth_ttv_501a_value | 16 | b_vector_element vector_element |
| model_str_elem_low_first | 21 | b_string_element string_element |

The first milestone's injections that also change b_string_element (the
shared 0d87 / 0d88), re-pinned:
- synth_famb_cancel_off 3 -> 5;
- synth_famb_adf3_off 2 -> 5;
- model_refx_no_mrb 1 -> 2;
- model_r03_pos_off 6 -> 39;
- model_w4_second_byte 20 -> 53.

(The counts include set_string_element's cases, below: they share 0d87 /
0d88 and 5098-50c1.)

No other injection changes.

### set_string_element (body, 5062)

**The words.**
- 5062-5064 call 0d87 / 0d88 / 0d89: S, I and E are dereferenced, with
  R03 := 1 / 2 / 3, into W11 / W12 / W13.
- 5065 calls 5098, string_element's subroutine. It reads the old element
  and leaves 509b's jr (the type) set.
- 5066 tests that E is an integer; if not, 506a, the exception.
- 5067 / 5068 send an MRB-on S to the copy: 506c calls 1ee7, the
  allocation. It STOPs at 1f0d and is not run.
- 5069 is a multiway on the type, base 5078:
  - 5078: 1-bit (508d);
  - 507b: 8-bit (5080, the rotate path);
  - 507c: 16-bit (5082);
  - 507d: 32-bit (5091);
  - 5079 / 507a / 507e / 507f: to 6c21.
- 5090 writes the word and does R04 += 1.
- 5091 ends with A[w4] := S, stamped STRGo.
- An index outside the string, or an element too wide for the size, goes
  to the exception 1924 (STOP 1927, not compared).

**The 1-bit arm.** 508d tests the element (element - 1, zero test).
- Element 1:
  - 508e YR := ~index;
  - 5092 MDR2 := 1 << ~index;
  - 5093 ors it into the word.
- Element 0:
  - 5094 MDR2 := ~index;
  - 5095 rotates the word left by the index (the bit to the top);
  - 5096 shifts it left by 1 (the bit drops out);
  - 5097 rotates left by ~index (back into place, the bit now 0).

**Decisions.** Each is INFERENCE unless marked, word-scoped, and lives in
`FAMB3_*` / `apply_famb3()` in synth_check.py; its injection follows it.
- 5069 `goto jr` = 5078 | jr (MULTIWAY_JR_WORDS, as at 509c).
  Injection `synth_sse_multiway_off`.
- shift_left at 5082, 5092 and 5096 (GSET_SHIFT_WORDS; the name is
  rassy's, HELD-SOURCE). At 5092 only the amount's low five bits count
  (SHIFT_LOW5_WORDS, as at 50b3): the amount is ~index. Injections
  `synth_sse_shl_off` and `synth_sse_low5_off`.
- ALU 7 at 508e / 5094 is rassy's 'sub_with_one' (the name HELD-SOURCE),
  read as a - b - 1 (SUB_WITH_ONE_WORDS): 0 - index - 1 = ~index.
  Injection `synth_sse_sub1_off`.
- 5096's ALU constant is EM1 (1), although SC2F 8's S2 immediate also
  takes EM1 (ALU_CONST_EM1_SHARED_WORDS: one field feeds both, as with
  MCF_EM1_CONST_WORDS). Without this reading the word STOPs ("EM1 and EM2
  both in use"). With it, every 1-bit clear gives the contract's word.
  Injection `synth_sse_const_off`: the 3 element-0 cases STOP.
- FORMS set_string_element = (None, None): string_element's nano-code,
  with no set-up. Injection `synth_sse_form_off`.

**The contract** (`ref/pimf/vector.py`, `set_string_element_5062`) comes
from VPIM, HELD-SOURCE: `kblt_b_set_string_element`
(klb_body_blt_struct.psl.c 1141-1300) and `s_PutStringElement`
(str_string.psl.c 777-).
- An MRB-off S is updated in place, and A[w4] := S with the MRB off.
- Element 0 is at the top of the word.
- pimm.py's set_element always copies; its own note says the machine may
  update in place. So pimm.py is not used as the contract here.
- An MRB-on S (the copy) and every exception arm are Unreached.

**Cases:** 20, all equal (`FAMB3_PIN` (20, 20, 76)):
- 16-bit: indexes 0, 1 and 3, including the element 0xffff;
- 8-bit: indexes 1, 3 and 4 (4 is in the second word);
- 32-bit: index 0, and the element -1;
- 1-bit, set and clear: indexes 0, 1, 2 and 26, and the 40-bit string at
  32, 34 and 39;
- S through a REFo; I and E each through a REFo and a REFx.

**Held words:** 76 run. 35 of them are run by no other synth kind and by
no pinned run: 0d89 5062-5069 5078 507b-507d 5080 5082-508e 5090-5097
(the 1-bit and 16-bit arms, the rotate path, and the write at 5090 /
5091). 5081 and 508f are not run.

**Observed, not compared:**
- an MRB-on S: STOP 1f0d (the copy's allocation, 1f0d's JMPF 1
  multiway);
- an index out of range, a negative or over-wide element, or an atom
  element: STOP 1927 (the exception).

No case reaches 0de2, the stop the first milestone noted: every operand
form above, REFo and REFx included, runs to the end.

| injection | cases changed | kinds |
|---|---|---|
| synth_sse_form_off | 20 | set_string_element |
| synth_sse_multiway_off | 20 | set_string_element |
| synth_sse_shl_off | 15 | set_string_element |
| synth_sse_low5_off | 1 | set_string_element |
| synth_sse_sub1_off | 7 | set_string_element |
| synth_sse_const_off | 3 | set_string_element |
| synth_sse_sub1_as_sub | 7 | set_string_element |
| model_set_str_low_first | 18 | set_string_element |

`synth_sse_sub1_as_sub` is a WRONG VALUE (sub_with_one read as a - b, at
508e / 5094), not a STOP: the same 7 cases change. The shift and
sub_with_one words were also removed one at a time: each is needed (5082
8 cases, 5092 4, 5096 3; 508e 4, 5094 3).

`model_set_str_low_first` makes the contract put element 0 at the bottom.
The 2 cases it does not change are the 32-bit ones, which have one
element per word.

### What remains after the second milestone

- **new_string (body, 1e8a).** Probed, not added. 1e8a / 1e8b call 0d87
  / 0d88. Read so far, scratch only, INFERENCE:
  - 1e8d needs a JMPF 8 reading (as JMPF8_FAMA_WORDS);
  - 1ea0 is a shift_left;
  - 1ea1 is a CNDF 1.
  With those, the run reaches the allocation 1ee8 and STOPs at 1f0d:
  "JMPF 1 EM bit 2: multiway, low-bit source UNKNOWN". That is an
  undecoded field. A guess there (goto jr) runs on into the fill loop
  1f12, where 1f11 sets R03 := -1 and the loop does not end (the step
  limit). Deciding 1f0d's low-bit source comes first; the copy path of
  set_string_element (an MRB-on S, also STOP 1f0d) waits on the same
  decision.
- **vector / b_vector (STOP 3ad0), change_element_size, string_operation,
  and the copy / search / compare kinds:** not probed in this milestone.
- **509a's YR := EM3:** still NOT discriminated (0 cases change).
- **set_vector_element's synthetic arms:** structs.py's R03 tag issue is
  left to that file's owner, as recorded above.

## F3 family (B), third milestone (2026-12-06)

**SYNTHETIC and MODEL-STARTED, as before.** Same harness and bases. The
readings live in `ref/pu/synth_check.py` (`FAMB4_*`, `apply_famb4()`;
`FAMB5_*`, `apply_famb5()`), applied for synth_check's own runs only.
No pu.py, setup.py, pimm.py or BSV edit: no pinned run and no sweep word
moves (plan F5 moves them).

All families now: **38 kinds, 501 cases, 495 equal, 6 KNOWN_UNEQUAL**
(the 2 multiply, the 2 vector_element and 2 new b_vector FINDING cases).
Family (B) adds new_string, vector and b_vector, and 8 copy cases to
set_string_element.

| kind | cases | equal | words |
|---|---|---|---|
| new_string | 23 | 23 | 82 |
| vector | 11 | 11 | 14 |
| b_vector | 9 | 7 | 22 |
| set_string_element | 28 (was 20) | 28 | 107 (was 76) |

### 1f0d decoded (the second milestone's blocker)

1f0d (`JMPF 1, EM 1e3d`) is **base(goto(jr), 1E30)**:
- **HELD-SOURCE.** rassy's `special_jump/8` (@30ec) keys a JMPF 1 word
  on EM3. Key d (@31a1) prints `base`, then the pool constant its
  `pmi 49 00 cf 2e` operand names, then the long address. That operand
  lands on the third of special_jump's pool slots: the one after
  `if cond` / `if not cond`, holding `goto jr` (`ptfdump.py pimmutil
  rassy --list`). Key c prints `base(goto(N), jr)` instead.
- **The census.** Image 2 has 70 JMPF 1 words with EM3 = d, which is
  rassy.md's count for `base(goto(jr), N)`. 1f0d is one of them, beside
  1da3, 509c and 5069 (already read so), and 1f0a, 1c3e, 1c54, 31b1,
  3210 and 4e39 (the size tables of docs/pseudo_pimm_microcode.md).
- **jr is written by 1f0c.** Its DSTF e, EM1 10, WRBF clear is `jr`
  (rassy `special_registers/3`, HELD-SOURCE name, as 509b). It takes the
  previous word's ALU result (SPECIAL_DST_PREV_ALU, INFERENCE): 1f0b's
  MAR1 := MDR1 + 0, the record's cell count n.
- So 1f0d = 1e30 | n (MULTIWAY_JR_WORDS; base | jr is INFERENCE, as
  1da3). The entries are 1e31 R19 (1 cell), 1e32 R1a (2), and 1e33-1e37
  the sized allocators 3 .. 7. 1e30 is {VECT0o, 0}.
- **The endless fill loop was not 1f0d.** With the goto jr reading it
  still looped. The cause was 1f0f: a JMPF 1 conditional return whose
  CNDF 3 (the sign of n - 4) formed no COND. So 1f10's branch to the
  short tail was not taken, and 1f11 set lc := n - 4 = -1.

### new_string (body, 1e8a)

Operands: x Length, y ElementSize, z ^String, one cell (`asm/bltdir.py`
'iio'; pimm.py `i_new_string`). VPIM's b_new_string has two cells and
A1 the output: a different order.

The words:
- 1e8a / 1e8b call 0d87 / 0d88 (W11 / W12).
- 1e8c-1e94 test the tags and the size 1 / 8 / 16 / 32.
- 1e95-1ea2 form the descriptor's top bits and the word count, and check
  the count against (10 : 2a).
- 1ea3 calls 1ee8, new_vector's allocation, with MDR1 = words + 1.
- 1ea4 calls 1f0e, the zero fill. 1ea5-1ea7 write the descriptor and
  A[z] := {STRGo, it}.
- Length 0 is a one-cell record: 1e96 -> 1ea8 -> 3326 (R19), no fill.

**Decisions** (`FAMB4_*`; INFERENCE unless marked, word-scoped, each with
an injection):
- 1f0d goto jr (above). Injections: `synth_ns_multiway_off`,
  `synth_ns_jr_off` (STOP), `synth_ns_jr_same_alu` (1f0c's own ALU, 0:
  1e30, a WRONG record), `synth_ns_jr_plus1` (a WRONG VALUE: one size
  up).
- 1f0f and 1f15 J1_CNDF_WORDS (as 297a / 509e: a return has no target
  nibble for CNDF to select):
  - 1f0f CNDF 3 = sign, so n < 4 takes the tail 1f15-1f17.
  - 1f15 CNDF 6 = lc_one (lc before the word), which 1f16's `return ?`
    tests.
  - `synth_ns_j1_1f0f_off`: the 2- and 3-cell records loop to the step
    limit.
  - `synth_ns_j1_1f15_off`: only the 2-cell records change. The fill
    writes a third zero into the next free record's first cell.
- 1e8d JMPF 8 `goto if cond` on 1e8c's CNDF 8 (Length's tag INTo), as
  JMPF8_FAMA_WORDS (rassy arm 8, the kind HELD-SOURCE). Injection
  `synth_ns_jmpf8_off`. Family (A)'s `synth_jmpf8_not` / `_off` act on
  the whole set and now change new_string too (re-pinned 13 -> 36,
  18 -> 41).
- 1ea0 shift_left (rassy name HELD-SOURCE): the pad into the
  descriptor. Injection `synth_ns_shl_off`.
- 1ea1 CNDF 1 = carry: the word count against (10 : 2a). That cell's
  value is OURS, so the boundary is NOT discriminated. Injections
  `synth_ns_cnd1_off` and `synth_ns_cnd1_borrow`.
- FORMS new_string = (None, None). Injection `synth_ns_form_off`.

**The contract** (`ref/pimf/vector.py` new_string_1e8a):
- **Sources.** pimm.py `new_string` / `make_string` give the descriptor
  {CDESC, pad << 27 | type << 24 | words} (PRINTED, kbnheap.kl1
  string_cdesc) and the zero words. VPIM `kblt_b_new_string`
  (klb_body_blt_struct.psl.c 803-) and `f_AllocString` /
  `f_InitializeString` (f_reduce_string_ope.psl.c 49-100), HELD-SOURCE,
  give the checks and the fill.
- **The free list per size: HELD-derived, labelled.** words + 1 cells
  off R19 (1), R1a (2) or (10 : n) (3 .. 7), the lists put_vector_N
  takes. VPIM's size classes are powers of two
  (`s_AllocStrgMRBoffWithDesc_Sub`, str_string.psl.c 438-).
  `model_new_string_pow2` (VPIM's classes): 19 cases change.
- **R03: HELD-derived, labelled.** It is the fill's lc: n - 1 for 2 or 3
  cells, -1 from 4, and 3326's 0d for 1 cell. `model_new_string_r03_off`.
- `model_new_string_fill_off`: the 21 cases with words change.
- 8 cells or more, a negative or non-integer Length, and a size not
  1 / 8 / 16 / 32 are Unreached.

**Cases (23, all equal):**
- cells 1 to 7, each element size, including 1f11's lc 0 at 4 cells;
- the 1-bit 33 (pad 31) and 192;
- Length through a REFo and a REFx, and ElementSize through a REFx.

**Observed, not compared:**
- 8 cells or more (13 16-bit elements on): STOP 1f07 shift_left, ahead
  of 1f08's prior and 1f0a's second goto jr into 1e38-1e3d.
- Length -1 or an atom, and size 4 or an atom: the exception, STOP 6c81
  (CCF 0e).

### set_string_element's copy (an MRB-on S)

The words:
- 5067 / 5068 -> 506c call 1ee7: new_string's allocation (the readings
  above).
- 506d-5071 copy the descriptor and the words.
- 5072-5075 re-read the copy's type.
- 5076 (DSTF e, EM1 10, WRBF clear) writes jr := 5075's ALU result (the
  type: SPECIAL_DST_WORDS, as 1f0c) and returns to 5069, whose goto jr
  picks the size's arm.

Without 5076, jr is still 1f0c's cell count, and a 16-bit string is set
by the 8-bit arm (`synth_sse_copy_jr_off`: 8 cases).

The contract (VPIM `kblt_b_set_string_element`, `f_CopyStringMRB`):
- the copy is allocated as new_string's and updated in place;
- A[w4] := {STRGo, the copy}, and the original is not written;
- R03 := {CDESC, 0}, the copy loop's counter (HELD-derived:
  `model_set_str_copy_r03_off`);
- `model_set_str_copy_off` (in place): 8 cases change.

Cases (8, all equal): a 16-bit (two), an 8-bit, a 32-bit, a 1-bit (two),
the 40-bit 1-bit, each with its MRB on, and a 16-bit through a REFx.

### 509a's YR := EM3: discriminated now

509c is `W1c := MDR2 + YR`: the word count plus 509a's YR = 1, so W1c is
the cell count. The copy path reads it at 5068 (MDR1 := W1c, the size
1ee7 allocates) and in the copy loop. The other paths overwrite YR, as
the second milestone found, and never read W1c.
- `synth_se_s2imm_off` (YR := R17 / ssp) now changes the 8 copy cases
  (STOP 5071, a read past the string). It was 0 before.
- `synth_se_s2imm_plus1` (YR := 2, a WRONG VALUE): the same 8 cases
  (STOP 5072).

### vector (guard, 3ad0) and b_vector (body, 3ad1)

Nano-code: ACF 4, DFF 2 / 3, ODPF 0, TDPF 4, no tag immediate. Each
entry is a JMPF 3 case_branch, 3aa0 / 3aa1 | TDAR: the guard's rows
even, the body's odd.

**The form `x_tdar0`** (INFERENCE, a wrapper round `setup.setup` in
synth_check, word-scoped to these two kinds; `FAMB5_FORMS`):
- MDR1 := A[x], TDAR := the TGT byte of its tag, column 7 - TDPF = 3.
  That is switch_on_non_vector's `x_tdar` (HELD table, S_TDAR's reading)
  on ODPF 0, as the ODPF 0 entries put_marked_value and
  write_marked_value load MDR1 := the operand.
- Column 3 maps VECT0 .. VECT6 to 6, 8, .. 12 and VECT to 14, all
  MRB-blind; REF 0, INT 2, LIST 4, STRG 16. So 3aa6 / 3aa8 .. 3aae write
  the sizes 0 .. 4, 3ab4 a long vector's size cell (3ad4-3ad6), and the
  rest fail the guard (3ad9 / 3ada) or go to the body's exception (3ade).
  The body's REF row 3aa1 calls 0d87 and re-enters 3ad1.
- `synth_vec_form_off` (STOP): 20 cases. `synth_vec_tdar_col5` (the other
  S_TDAR column): 14.

**The contract** (vector_3ad0, b_vector_3ad1):
- Sources: pimm.py `i_vector` / `i_b_vector`, VPIM `kblt_vector_size`
  (guard, operand pre-dereferenced) and `kblt_b_vector_size`
  (klb_body_blt_struct.psl.c 80-145).
- Guard cases (11, all equal): VECT0 .. VECT3, VECT3x, a long vector o
  and x, and the fails (a string, an integer, an atom, a list).
- Body cases (9, 7 equal): VECT0 .. VECT3, a long vector, through a REFo
  (V3 and the long one), and the 2 FINDING cases below.

**FINDING (SYNTHETIC, 2 cases, `FAMB5_UNEQUAL`):** b_vector on an MRB-on
short vector (V3x held directly, or V3 through a REFx) passes the vector
through as it is.
- The held words: 3ad1 -> 3aad, A[z] := MDR1, no memory written.
- VPIM's `kblt_b_vector_size` copies it (`f_CopyShortVectorMRB`: "A3 :=
  a copy of A1").
- pimm.py gives X itself (OURS).
- `model_b_vector_no_copy`: both cases become equal.
- An MRB-on long vector's copy is not modelled (Unreached).

### Held words

185 distinct run by the new kinds and copy cases. 99 of them were not
run by an earlier synth kind, and **79 are run by no pinned run either**:
1e32-1e37 1e8a-1e8d 1e90-1ea9 1ee7 1f0b-1f0d 1f15-1f16 332d 333e-333f
3aa1-3aa2 3aa4 3aa6-3aad 3ab4-3ab6 3ad0-3ad6 3ad9-3ada 506c-5076.

### INFERENCE list (this milestone)

- 1f0c / 5076 jr := the previous word's ALU result (the jr name is
  HELD-SOURCE);
- 1f0d base | jr (the goto jr form is HELD-SOURCE);
- 1f0f / 1f15 a JMPF 1 return's CNDF forms COND;
- 1e8d JMPF 8 timing;
- 1ea1 carry;
- the x_tdar0 form;
- the free list per string size (HELD-derived), and 7 cells off
  (10 : 7) by the same table;
- R03 after new_string and after the copy (HELD-derived).

### Injections, OBSERVED (`synth_check.py --suite`, PASS)

| injection | cases changed | kinds |
|---|---|---|
| synth_ns_form_off | 23 | new_string |
| synth_ns_jmpf8_off | 23 | new_string |
| synth_ns_shl_off | 21 | new_string |
| synth_ns_cnd1_off | 21 | new_string |
| synth_ns_cnd1_borrow | 21 | new_string |
| synth_ns_jr_off | 29 | new_string set_string_element |
| synth_ns_jr_same_alu | 29 | new_string set_string_element |
| synth_ns_jr_plus1 | 12 | new_string set_string_element |
| synth_ns_multiway_off | 29 | new_string set_string_element |
| synth_ns_j1_1f0f_off | 11 | new_string |
| synth_ns_j1_1f15_off | 6 | new_string |
| model_new_string_pow2 | 19 | new_string set_string_element |
| model_new_string_r03_off | 23 | new_string |
| model_new_string_fill_off | 21 | new_string |
| synth_sse_copy_jr_off | 8 | set_string_element |
| synth_se_s2imm_plus1 | 8 | set_string_element |
| model_set_str_copy_off | 8 | set_string_element |
| model_set_str_copy_r03_off | 8 | set_string_element |
| synth_vec_form_off | 20 | b_vector vector |
| synth_vec_tdar_col5 | 14 | b_vector vector |
| model_b_vector_no_copy | 2 | b_vector |

Re-pinned by the new cases (the shared 0d87 / 0d88, 5098-50c1, the copy
cases):
- synth_jmpf8_not 13 -> 36; synth_jmpf8_off 18 -> 41;
- synth_famb_cancel_off 5 -> 6; synth_famb_adf3_off 5 -> 8;
- model_refx_no_mrb 2 -> 3; model_r03_pos_off 39 -> 41;
- model_w4_second_byte 53 -> 61; synth_se_s2imm_off 0 -> 8;
- synth_se_jr_off, _jr_same_alu, _multiway_off, _cnd1_off and
  _cnd1_borrow 56 -> 64; synth_se_shl_off 29 -> 33;
- synth_se_adf3_off 1 -> 2;
- synth_sse_form_off and _multiway_off 20 -> 28; synth_sse_shl_off
  15 -> 21; _low5_off 1 -> 2; _sub1_off and _sub1_as_sub 7 -> 10;
  _const_off 3 -> 5;
- model_set_str_low_first 18 -> 25.

The kinds each changes are in `synth_check.py`'s INJECT dicts.

### Re-diff and the pinned runs

`tools/inject_rediff.sh 6a62e5f8`: 487 injections re-run, 0 lost, 0
gained, 1 changed (u3_goals `execute_mdr1_stale`, the traceback's path
only, as before). u3e_ipl 1148/1157 unchanged; pimf_vs_u3e 1152/1152
PASS; quick_checks PASS (35 checks).

### Probed, not added (step 3)

Each with form (None, None), strings planted:
- change_element_size and string_less_than / string_not_less_than share
  5715-571d. They STOP at 571b shift_left. With 571b read so (probe
  only), they STOP at 56ff / 570d and 56e2, more shift_left words.
  string_less_than of an 8-bit and a 16-bit string ran to its end there
  (37 words, not compared).
- copy_string_elements, move_string_elements and search_character read
  A[17..19] at 0d8a: their second cell's operand layout is not set.
- search_characters and string_operation went to the exception (STOP
  1927) on the operands tried.

### What remains

- new_string past 7 cells (1f07 shift_left, 1f08 prior, 1f0a's goto jr
  into 1e38-1e3d).
- An MRB-on long vector in b_vector (VPIM's copy).
- The step-3 kinds above.
- set_vector_element's R03 tag issue (structs.py), left to its owner.


## F3 family (B), fourth milestone (2026-12-06)

**SYNTHETIC and MODEL-STARTED, as before.** Same harness and bases
(guard 67, body 455). The readings live in `ref/pu/synth_check.py`
(`FAMB6_*`, `FAMB6_SCH`, `apply_famb6()` / `apply_famb6_sch()`), applied
for synth_check's own runs only. No pu.py, setup.py, pimm.py or BSV edit
(owner decision 4: pimm.py untouched), so no pinned run and no sweep word
moves. The contracts are in `ref/pimf/vector.py` (the fourth-milestone
block at its end).

All families now: **42 kinds, 606 cases, 600 equal, 6 KNOWN_UNEQUAL**
(unchanged: the 2 multiply, 2 vector_element, 2 b_vector). No new
FINDING: every new case is equal. (After the rebase onto family (A)'s
leftovers: 45 kinds, 719 cases, 651 equal, 53 exc-equal, 15
KNOWN_UNEQUAL; see the re-pins below.)

| kind | entry | cases | equal | words |
|---|---|---|---|---|
| string_less_than | guard 56cb | 28 | 28 | 45 |
| string_not_less_than | guard 56d2 | 28 | 28 | 45 |
| change_element_size | body 56f1 | 28 | 28 | 82 |
| search_character | body 5570 | 21 | 21 | 166 |

### string_less_than / string_not_less_than (guards)

The contract's order is VPIM's `s_WhichIsLessString`
(`str_string.psl.c` 1797-1990, HELD-SOURCE): element sizes first, then
the words from the first as unsigned, then the word count, then the
element count. The held words agree on all 28 pairs (8 / 16 / 1 / 32 bit,
equal prefixes, a top-bit word, the empty string, a string and its copy,
a word before the last differing). A REF operand is Observed, not
compared (Unreached in the contract: the guard suspends).

- 5712-571d compute a string's length in words; 571b, 56e2, 56ff, 5702,
  5703, 570b, 570d are shift_left (`FAMB6_SHIFT_WORDS`, rassy's name,
  HELD-SOURCE).
- The loop: 56e2-56e4 set lc (R03) from the shorter string; 56e8 is MCF
  EM1 11, which rassy prints `{--(lc),set_alf}` (names HELD-SOURCE; the
  semantics, R03 - 1 together with set_alf, INFERENCE).
- 56ea / 56ef return COND = alf_carry, read as S1's word >= S2's
  unsigned (`FAMB6_CARRY_WORDS`, INFERENCE). **NOT discriminated:** >=
  against >; the two words are reached only when the words differ.
- 56e1 / 56f0 / 56ea / 56ef are JMPF 1 returns whose own CNDF forms the
  COND returned (J1_CNDF, as 1f0f / 1f15).
- R03 after the compare (HELD-derived, labelled): lc0 = ceil(min(n) x
  size / 32) - 1; -1 if the words before the last are equal; n - 2 - k
  if word k differs; not written for two sizes or an empty string.

### change_element_size (body)

VPIM `kblt_b_change_element_size` (`klb_body_blt_struct` 3555-3720),
`f_ChangeElementSize_Sub` and `s_GetConvertedStrDesc` (HELD-SOURCE). The
held words rewrite the descriptor **in place** when the MRB is off (as
VPIM: the string itself, `f_CopyStringMRB`), copy it through 1ee7's
copy_string when the MRB is on, and clear the bits past the old end in
the last word (5709-570c) when the length is not a whole word. The
clear is seen only with a pad that is not zero (SG8, SG1: outside
VPIM's / pimm.py's representation, which pads with zero), so it is
recorded, not a FINDING.

### search_character (body, two cells, r6)

The second cell's layout is HELD-SOURCE: PIMOS
`library/assembler/klb_opr.kl1` p(r6) (Reg4 << 24 | Reg5 << 16 | Reg6 <<
8) and `inst_tab.kl1` (22:D9 r6); `compiler/blt.kl1` 663-665 gives four
in, two out. So A[w4] is the code, A[w5] ^Position, A[w6] ^NewString.
The contract is VPIM `kblt_b_search_character` (2728-3088, HELD-SOURCE):
End < Start searches from the rear; -1 if none; a code too wide for the
element is the exception (any integer for 32 bits).

Readings (word-scoped in `FAMB6_SCH`, INFERENCE unless marked):
- 5579 pulls the second cell (PULL_WRBF, rassy's dpt_ir_pull, HELD name).
- 55ac / 55c4 shift_left: (Start & 3) << 1.
- 55ad / 55c5 jr := the previous ALU result (SPECIAL_DST; the jr name
  HELD-SOURCE); 55ae / 55c6 go to base | jr (MULTIWAY_JR; rassy's
  base(goto(jr), N) form HELD-SOURCE): the byte to start at.
- JMPF 8 with lc_zero = goto if the previous COND (JMPF8_FAMA): 55b9,
  55bb, 55bd, 55bf, 55d4, 55d6, 55d8, 55e8, 55ea, 55f9, 560a.
- 560f select d with WRBF clear, EM1 11: W11, the string
  (LONG_EM1_FREE_W, as 3da2 / 3452).
- 559b: the ALU constant is EM2 (1), which also feeds the S1 immediate
  (`FAMB6_SETS['const_em2']`); 558f, the forward step, has its constant
  in EM2 = 1. Discriminated against EM1 (`synth_sch_const_em1`, 1 case).
- R03 (HELD-derived): |End - Pos| at a find, -1 when none is found.

The loops read one word past the string; a cell is planted after S16 and
S32 holding a code that is searched for and not found.

### Held words

264 distinct run by the four kinds; 236 were not run by an earlier synth
kind, and **all 236 are run by no pinned run**: 0d8a 5570-5590 5592-559c
559e-55a0 55a3-55ae 55b0-55b5 55b8-55c0 55c2-55c6 55c8-55c9 55d0-55e5
55e8-55eb 55ed-55f3 55f6-55fa 55fc-560b 560d-5611 56cb-5727 575a-575b.

### INFERENCE list (this milestone)

- 56e8 MCF 11's semantics (R03 - 1 with set_alf; the names HELD-SOURCE);
- 56ea / 56ef alf_carry as >= unsigned (> not discriminated);
- 56e1 / 56f0 / 56ea / 56ef J1 returns' CNDF forms COND;
- 571b ... 570d, 55ac / 55c4 shift_left (names HELD-SOURCE);
- 5579's pull; 55ad / 55c5 jr; 55ae / 55c6 base | jr;
- the JMPF 8 words of search_character;
- 560f W(EM1) with WRBF clear;
- 559b's constant from EM2;
- R03 after the compares and after search_character (HELD-derived).

### Injections, OBSERVED (`synth_check.py --suite`, PASS)

| injection | cases changed | kinds |
|---|---|---|
| synth_sc_form_off | 84 | change_element_size string_less_than string_not_less_than |
| synth_sc_shl_off | 101 | change_element_size search_character string_less_than string_not_less_than |
| synth_ces_shl_off | 28 | change_element_size |
| synth_sc_j1_56e1_off | 10 | string_less_than string_not_less_than |
| synth_sc_j1_56f0_off | 12 | string_less_than string_not_less_than |
| synth_sc_j1_56ea_off | 6 | string_less_than string_not_less_than |
| synth_sc_j1_56ef_off | 6 | string_less_than string_not_less_than |
| synth_sc_mcf11_off | 36 | string_less_than string_not_less_than |
| synth_sc_mcf11_no_lc | 36 | string_less_than string_not_less_than |
| synth_sc_carry_off | 24 | string_less_than string_not_less_than |
| synth_sc_carry_borrow | 24 | string_less_than string_not_less_than |
| model_strcmp_signed | 8 | string_less_than string_not_less_than |
| model_strcmp_r03_off | 28 | string_less_than string_not_less_than |
| model_ces_copy_always | 24 | change_element_size |
| model_ces_tail_off | 5 | change_element_size |
| synth_sch_form_off | 21 | search_character |
| synth_sch_pull_off | 21 | search_character |
| synth_sch_shl_off | 9 | search_character |
| synth_sch_jr_off | 9 | search_character |
| synth_sch_jr_same_alu | 7 | search_character |
| synth_sch_multiway_off | 9 | search_character |
| synth_sch_jmpf8_off | 14 | search_character |
| synth_sch_longw_off | 6 | search_character |
| synth_sch_const_off | 2 | search_character |
| synth_sch_const_em1 | 1 | search_character |
| model_second_cell_swap | 21 | search_character |
| model_search_r03_off | 21 | search_character |
| model_search_first_last | 5 | search_character |

Re-pinned by the new cases (the shared 0d87-0d8b, the 5712-571d length,
string_elem's byte order, the copy through 1ee7, the JMPF 8 reading):
- synth_jmpf8_not 36 -> 50; synth_jmpf8_off 41 -> 55;
- synth_famb_cancel_off 6 -> 8; synth_famb_adf3_off 8 -> 10;
- model_refx_no_mrb 3 -> 5; model_r03_pos_off 41 -> 65;
- synth_se_adf3_off 2 -> 4; model_str_elem_low_first 21 -> 31;
- synth_ns_jr_off, _jr_same_alu, _multiway_off 29 -> 33;
- model_new_string_pow2 19 -> 23;
- model_set_str_copy_off, _copy_r03_off 8 -> 12.

Rebased onto master 6887f074 (2026-12-07), after family (A)'s leftovers
had widened `synth_famb_adf3_off` to 30 (the extended and b_ bodies,
`readme/family_a.md`): with both, it changes 32 cases (30 + this
milestone's change_element_size and search_character), OBSERVED; the
synth_check suite then reports 45 kinds, 719 cases, 651 equal, 15
KNOWN_UNEQUAL, and no other injection moved.

### Probed, not added

- copy_string_elements (body 25c8, r7; second cell 25d1's pull): with a
  second string planted, it runs 2681-2691 (the length / bound checks)
  and, on an 8-bit case whose Length ran past S2 (so the exception is
  right), goes to 1925 and STOPs at 1927 (CNDF 1 not decided); for 16-bit it reaches the copy loop 2608-2627 and STOPs at 2627
  (JMPF 1 multiway, low-bit source not decided) after 2623 shift_left.
  The operand order is PIMOS `mpimos/utl.kl1` / manual e-builtin.tex:
  (S1, P1, L, S2, P2, ^NewS1, ^NewS2).
- move_string_elements, search_characters, string_operation: not probed
  further this milestone.

### What remains

- copy_string_elements (2627's multiway, 1927's CNDF 1), then
  move_string_elements (25ea; manual: String, Position, Length,
  ShiftCount, ^NewString).
- search_characters and string_operation on the normal path.
- new_string past 7 cells (1f07 shift_left, 1f08 prior, 1f0a's goto jr).
- An MRB-on long vector in b_vector (VPIM's copy).
- set_vector_element's R03 tag issue (structs.py), left to its owner.

## Moved by F4's thirty-third milestone (2026-12-19)

b_vector on a short vector with its MRB on: pimf follows the held words
(no copy; VPIM copies), OBSERVED on ipl:boot/0, so the two FINDING cases
are equal. The injection is `model_b_vector_copy`.
