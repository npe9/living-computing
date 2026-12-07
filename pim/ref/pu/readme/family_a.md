# F3 family (A): the integer built-ins, SYNTHETIC (2026-12-05)

`docs/pu_fast_plan.md` F3, family (A): the integer arithmetic and bit
built-ins. The harness is `ref/pu/synth_check.py`, and its header has the
method. The model's routines are in `ref/pimf/arith.py`.

## F3 family (A), first milestone

**Every result on this page is SYNTHETIC and MODEL-STARTED.** No kind
counts as done until it is re-run at a shape the boot reaches, which
means through `routine_check.py` once the u3e run passes k 1150.

**Why synthetic.** The u3e run stops at 1150 (`execute` 4cc5, the slit
event). Every family (A) kind is first seen later in the boot census
(`tools/boot_census/form_shapes.tsv` `(later)` rows: `b_shift_right`
1457, `b_and` 1459, `add` 1649, `equal` 1650, ...), so `routine_check`
cannot sample them.

**The pre-states.** Each case starts from the model's (`ref/pimf`) state
at a boundary it reaches before 1142, so `pstr` and the slit flag are as
the boot leaves them:
- `less_than` at 67 for the guards;
- `b_add` at 455 (INTo,INTo) for the bodies;
- `b_add` at 636 (A[x] a REFo to an INTo) for the reference operands.

Two things change. The instruction cell becomes the family (A) kind's
opcode, with the x, y, z fields kept. A[x] and A[y] become the case's
operands. The held words then run through `routine_check.held_run`, pimf
steps the same state, and `routine_check.compare` compares R, A, all
memory, W1f, istr, the flags and the next pc, with no field masked.

**The contract, not the held words.** `arith.py` is written from
VPIM's `klb_guard_blt_arith.psl.c` (the guards: operands integers, an
overflow or a shift count outside 0..31 goes to the fail label) and
`klb_body_blt_arith.psl.c` (the bodies: dereference, a non-integer or an
overflow is the exception), from the PIMOS manual (a guard fails on a
non-integer; `shift_right` is logical), and from `pimm.py`'s results.
The one exception is a side effect no contract names: the y dereference
writes R03 := 2 (below).

**Operands.** The census shapes of these kinds (this branch's census
re-run) are INTo,INTo for most instructions, plus REFo or REFx to an
INTo in either place (e.g. `b_and` REFx,INTo 853,797, `b_shift_right`
REFx,INTo 850,030). The cases cover INTo,INTo with:
- values that split the operations: 0f0f1234 and 00ff00f0, -5, equal
  operands, both orders;
- overflow of each sign: 7fffffff + 1, 80000000 - 1, 80000000 + -1;
- shift counts 0, 1, 4, 31, 32 and -1;
- a non-integer (ATOMo 123, and ATOMo 3 as a count);
- a REFo or REFx to an INTo as x or y.

### Measured (`python3 ref/pu/synth_check.py`)

18 kinds, 207 cases, **207 equal**, 133 distinct held words.

| kind | cases | words | kind | cases | words |
|---|---|---|---|---|---|
| less_than | 12 | 7 | shift_left | 13 | 10 |
| not_less_than | 12 | 7 | shift_right | 13 | 12 |
| equal | 12 | 7 | b_shift_left | 8 | 24 |
| not_equal | 12 | 7 | b_shift_right | 8 | 24 |
| add | 15 | 6 | b_add | 9 | 22 |
| subtract | 15 | 6 | b_subtract | 9 | 22 |
| and | 15 | 10 | b_and | 8 | 21 |
| or | 15 | 10 | b_or | 8 | 21 |
| exclusive_or | 15 | 10 | b_exclusive_or | 8 | 21 |

`less_than`, `not_less_than`, `and`, `b_add`, `b_subtract` and
`b_shift_left` are HELD at u3e (67, 159, 425, 455, 170, 79). Their other
arms here (the fail exits, the reference operands, the counts) are
SYNTHETIC. `or` is never executed in the boot census.

### Decisions (each INFERENCE, word- or tag-scoped, each with an injection)

- **The S-stage forms** (`setup.FORMS`). Each entry's nano-code equals a
  run kind's (`setup.nano`, ACF..EMO2, immediate INTo):
  - `equal`, `not_equal` = less_than's;
  - `add`, `subtract`, `or`, `exclusive_or`, `shift_left`, `shift_right` =
    and's;
  - `b_and`, `b_or`, `b_exclusive_or`, `b_shift_right` = b_shift_left's.
  Injection `synth_body_form_y` (MDR1 := A[y] for the bodies): 21 cases.
- **Both operands tested in the S stage** (`ODPF3_XY_TESTED` 2). This
  was NOT discriminated at u3e (`lt_tested_x`). It now is, synthetically:
  read as x alone, `add`, `subtract`, `not_equal`, `not_less_than` and
  the shifts succeed on an integer x and an atom y, against the manual's
  contract (`synth_xy_tested_x`: 6 cases). The and family re-tests y
  itself (3b08's CNDF d), so it cannot tell the two readings apart.
- **`J1_CNDF_WORDS` += 29b9, 2933, 2943, 29bc.** Each is the return word
  of a body's operand detour, and its own CNDF forms the COND that the
  caller tests, as 297a does for `b_add` (u3e eighteenth step):
  - 29b9: A[y] is an integer, for the ACF 5 bodies' x detour 29b8;
  - 2933 / 2943: the redone add / subtract's overflow, for `b_add` /
    `b_subtract`'s y detour 2930 / 2940;
  - 29bc: CNDF 2 zero on the dereferenced count, which `b_shift_right`'s
    2992 tests after the y detour 29ba.

  Injections: `synth_j1_29b9_off` (13 cases: an integer y goes through
  0d88, R03 := 2), `synth_j1_2933_off` (2: the sum ends at the exception
  1924), `synth_j1_29bc_off` (1: a count of 1 read as 0, z := x).
- **`JMPF8_FAMA_WORDS` 3b0d / 3b15 / 3b1d / 3af6 / 3af9.** JMPF 8 'goto
  if' (rassy arm 8, HELD-SOURCE kind; timing 'prev') with CNDF d or 1:
  - the and family's other row: 3b0c tests x, 3b0d goes to 3b09, where y
    is tested;
  - `shift_left`'s other row: 3af6 goes to 3af1, the count check;
  - `shift_right`: 3af9 goes to 3b00 on a zero count, z := x.

  Injections `synth_jmpf8_not` (11 cases: 'goto if not', e.g. an atom x
  passes) and `synth_jmpf8_off` (18: STOP).
- **`FAMA_CND1_WORDS` 3af0 / 3af6 / 3af9 / 2992 / 2989**, CNDF 1 'carry'
  as 2981: the count check `count - 32`, where carry means count >= 32
  unsigned, so a negative count fails too (VPIM 475-497, 541-563; the
  bodies' InvalidArgRange). Injections `synth_cnd1_off` (31) and
  `synth_cnd1_borrow` (27).
- **`FAMA_SHIFT_WORDS` 3af2**: ALU shift_left at the guard's result word,
  the same word as 2983. This is scoped to this family's word only. It is
  not 4cc5 and not any word on the 1150 path, which belong to the
  critical-path agent. Injection `synth_shl_3af2_off` (8: STOP 3af2).
- **`setup.ODPF2_OTHER_TAGS` += REFx.** A body's x held as a REFx takes
  the entry's detour as a REFo does. 0ce0's 0ce1 returns at once on the
  INTo, and nothing is freed (the MRB is on, so the reference is shared).
  Injection `synth_odpf2_refx_off` (7: STOP).
- **pimf** (`arith.py`, `bodies.int_operand`):
  - a guard's S-stage dereference frees nothing (`model_guard_deref_frees`:
    42 cases);
  - a body's y through a REFo is freed by 0d88 onto R19 with VECT1o, as
    set_vector_element's 0d87 / 0d88 (HELD 429), and R03 := 2. 0d87 /
    0d88 / 0d89 load R03 with EM2 = 1 / 2 / 3, read as VPIM's
    `D_WorkExcepArgPos` (`klb_body_blt_arith.psl.c` 83, 106-112),
    INFERENCE. Injections `model_y_free_own_tag` (7) and
    `model_y_no_r03` (7).

`tools/inject_rediff.sh 72b67858` re-ran 455 injections: 0 lost and 1
changed. `u3e_ipl j1_cndf_297a_off` is still caught, but at 636 b_add
now runs 19 words through the y detour 2930 and 2933's COND, where it
used to STOP at 1927. synth_check's injections are not in that script;
`--suite` asserts them.

`--suite` (in `run_tests.sh`) runs all 14 injections on every case and
asserts the number of cases whose result changed, and their kinds.

The Bluespec PU (`bsv/PimKl1Pu.bsv`) mirrors the four `pu.py` word sets
(J1_CNDF, JMPF8_FAMA, FAMA_CND1, FAMA_SHIFT). The u4_lockstep sweep
now has 9 more records and 9 fewer stops, all identical
(21135 / 2420, pinned).

### What remains in family (A)

- **multiply, divide, modulo and b_multiply, b_divide, b_modulo.**
  - Their entries set / reset exsw00 (MCF EM1 0a / 02 with sub-key 15,
    rassy's `set_exsw00` / `reset_exsw00`: the guard sets it, the body
    resets it, and both jump into the shared routines 24d2 / 250a / 24f8).
    INFERENCE not taken: the guard-or-body switch for the shared
    overflow exit.
  - Probed (forms as add's / b_add's, exsw00 admitted): multiply stops
    at 24d4 (CNDF 1 in the sign handling); divide and modulo stop at
    2525 (ALF 2 EM2 8, rassy `prior`, named in STATE, not modelled).
    These are a milestone of their own, with ~60 shared words, `prior`,
    and several shift_left words.
- The bodies' y as a REFx (0d88 -> 0da2 ADF 3: STOP), an unbound operand
  (the guards' suspension arm and the bodies' D-code suspension), a
  body's non-integer operand or overflow (the exception 1924), a REF
  chain of two or more.
- `add_extended` and the `*_bignum` built-ins; `complement` (3b20, not
  in the census).
- Re-running every kind above at a reached census shape, once the u3e
  run passes 1150.

**Depends on 1150.** Nothing in these routines reads W1f or tests the
slit flag: no family (A) word run here has CNDF 7 EM1 19. They wait on
1150 only for reach.

## F3 family (A), second milestone

multiply, divide, modulo and b_multiply, b_divide, b_modulo (2026-12-05).
**SYNTHETIC and MODEL-STARTED**, from the first milestone's three bases
(guard 67, body 455, ref 636), with the same harness. None counts as
done until it is re-run at a reached shape.

### Measured (`python3 ref/pu/synth_check.py`)

6 new kinds, 141 cases: **139 equal, 2 pinned unequal** (below), 165
distinct held words (148 not run by the first milestone; 119 of them in
the shared routines 24c0-2550). All 24 kinds: 348 cases, 346 equal, 281
held words.

| kind | cases | equal | words | kind | cases | equal | words |
|---|---|---|---|---|---|---|---|
| multiply | 28 | 26 | 58 | b_multiply | 17 | 17 | 65 |
| divide | 27 | 27 | 59 | b_divide | 21 | 21 | 70 |
| modulo | 27 | 27 | 56 | b_modulo | 21 | 21 | 67 |

The cases are the signs (all four for each kind), the overflow of each
sign (2^16 x 2^15 against -2^16 x 2^15, which fits; 46340^2 against
46341^2), the least integer 2^31 in either place (by 1, -1, 2, -2, 7,
itself), a zero factor, dividend and divisor, the divide by zero and
2^31 / -1 (both fail), a non-integer either side, and a REFo / REFx to an
INTo as x or y. A body's overflow or zero divisor is the built-in's
exception (1924) and is not run (pimf raises Unreached), so the bodies
carry no such case.

### The routines (the held words, read)

- **The entries.** Each sets or resets exsw00 (below). The guards then
  jump into the shared routines with XR := R11 (the fail label): the
  multiply 24d2, the divide 250a, the modulo 24f8. The bodies run
  b_add's operand detours first (the same words, 2979 / 0d88 / 0d87).
- **The multiply, 24d2-24f7,** is calculate_priority_from_minimum's
  1d92-1da9 (U3e twentieth step) again, word for word at 24d2-24e7 =
  1d92-1da7 + 740, except for the jumps and the tail. It takes both
  magnitudes (24d3-24d7, sw00 := the product's sign) and orders them
  (CNDF 1 at 24d4 / 24d8 / 24d9). It then adds a radix-16 digit of the
  smaller one per pass through the jr table at 24c0 | digit (24e6-24e8,
  '-- lc' from 6). The tail 24e9-24f7 checks the high part and the
  sign, puts the product in A[z] (24f0) or restores A[z] (24f7), then
  goes to the shared overflow exit 253e.
- **The divide, 2521-2537,** is called by 24fb / 24fe / 2502 / 2505 (the
  modulo) and 250e / 2512 / 2516 / 2519 (the divide), one per sign pair.
  It is a non-restoring division:
  - 2521-2523: the zero divisor goes to 2541, and the zero dividend to
    253d (0, 0).
  - 2524-2527: the dividend is normalised with `prior` (below), and
    lc := its bit count.
  - 2528-2529: the least integer goes to 2539.
  - 252a-2537: one quotient bit per pass. 2531 rotates a 1 in and 2534
    shifts a 0 in, so the -1 << bits mask built at 252b ends as the
    quotient.
  - 2517-251f: fix the signs and write A[z].
- **The exits.** 253e (overflow, code 10) and 2541 (zero divisor, code
  11) test exsw00. Set: R04 := R11, end (2547-2548, the guard fails).
  Clear: W10 := the code, then the exception 1924 (2549-254c).

### Decisions (each INFERENCE unless marked, word-scoped, each with an injection)

- **exsw00** (`pu.EXSW00_OPS`, `FLAG_CONDS` 15). MCF EM1 0a / 02 with
  sub-key 15 are rassy's set_exsw00 / reset_exsw00, and cond position
  21 is exsw00 (HELD-SOURCE names). Reading set / reset and the cond as
  one flag is INFERENCE (as PMPF's). Injections:
  - `synth_exsw00_off`: 135 cases, STOP at the entries;
  - `synth_exsw00_reversed`: 15 guard cases, where the fail exit becomes
    the exception.
- **`prior` = the Am29332's PRIORITIZE** (`pu.PRIOR_WORDS` 2525).
  - rassy names the operation (byte_operation 8, HELD-SOURCE). The
    thesis names the Am29332 as PSI-II's ALU for ALF type 2
    (docs/psi_microword.md).
  - AMD's Am29300 Family Handbook (1985), "Priority Encoder", PDF page
    119, says the encoder gives "a 5-bit wide binary code to indicate
    location of the most significant one in the operand". The output is
    zero when none is set or when the MSB is set. Table 2, 32-bit width:
    bit 31 -> 0 .. bit 0 -> 31. The file is kept on disk only, recorded
    in `docs/nonlocal/LIT_MANIFEST.md` (addendum 2026-12-05).
  - So prior(v) is the count of leading zeros, and 0 for v = 0. The
    32-bit width is INFERENCE: rassy gives no width.
  - At 2525 YR := prior(XR), 2526 XR := XR << YR, and 2527 R03 := 32 -
    YR. 2527 loops back to 2525 while the sign is clear, so a reading
    that counts fewer than the leading zeros (a byte-limited count) is
    made up by the loop and is **NOT discriminated**. A larger count
    loses bits.
  - Injections: `synth_prior_plus1` (clz + 1: 45 cases),
    `synth_prior_index` (31 - clz, the bit's index: 45),
    `synth_prior_off` (STOP: 56).
- **`MUL2_*`, the multiply's copy of the twentieth step's readings**:
  - CND1_WORDS 24d4 / 24d8 / 24d9 (carry, as 1d94);
  - GSET_SHIFT_WORDS 24dd / 24e5 / 24e7 / 24ed;
  - jr's write at 24e7 (SPECIAL_DST_WRBF_WORDS);
  - the multiway goto jr at 24e8 (MULTIWAY_JR_WORDS).

  Here the factor order **is** discriminated: with the larger factor as
  the multiplier, the 5-digit cap makes products that fit overflow.
  Injections: `synth_mul_cnd1_borrow` (23), `synth_mul_cnd1_off` (43),
  `synth_mul_jr_off` (31), `synth_mul_shl_off` (43).
- **The divide's shift words** (`pu.DIV_SHIFT_WORDS`: 2526, 252a-252c,
  252f, 2530, 2533, 2534, 251d, 251e) and **`MCF_EM1_CONST_WORDS`**
  (252c, 2530, 2533). Those three shift MDR2 by the EM1 constant while
  MCF set_alf reads EM1 01 in the same word. Read as one field feeding
  both, a shift by 1. Injection `synth_div_const_off` (72: STOP 252c).
- **252e's own CNDF 3** (`DIV_J1_CNDF_WORDS`, a JMPF 1 return word, as
  297a): the sign of R - D, which 252f's JMPF 8 tests. Injection
  `synth_j1_252e_off` (62).
- **`cond alf_overflow`** (rassy position 3, HELD-SOURCE name) at 2528
  (`ALF_OVF_WORDS`). It reads the set_alf latch's add / subtract
  overflow: 250c's 0 - x for a negative dividend, true only for the
  least integer. Injections:
  - `synth_alf_ovf_off` (POISON: 78, STOP 2529);
  - `synth_alf_ovf_false` (6: 2^31 / +-1 and 2^31 mod 1 go through the
    loop and leave R03 0; the quotient is the same).
- **The end at 2548 discards a pending return** (`END_DROPS_MSTK_WORDS`):
  the zero divisor's exit is reached from inside the subroutine 2521.
  Injection `synth_end_mstk_off` (8: STOP 2548).
- **The forms** (`setup.FORMS`): multiply / divide / modulo have add's
  nano-code, and the bodies have b_add's. Injection `synth_muldiv_form_y`
  (48).
- **pimf** (`ref/pimf/arith.py`):
  - The contract is VPIM's guards and bodies: an overflow or a zero
    divisor fails, and 2^31 / -1 is the division overflow, modulo
    included (INFERENCE: VPIM holds no `_Divide` / `_Modulo` body).
  - **FINDING (SYNTHETIC):** the held words truncate the quotient toward
    zero and give the remainder the dividend's sign, which is pimm.py's
    and PDSS's C convention. It was "not established for PIM/m" before.
  - HELD-derived side effects: R03 (rassy's lc). For the multiply it is
    6 - the passes (the smaller magnitude's hex digits, at most 5; 6
    for a zero factor or a 2^31 magnitude). For the divide it is
    unchanged for a zero divisor or dividend, 32 for 2^31 / +-1, and 0
    otherwise. Injections `model_mul_lc_off` (29) and `model_div_lc_off`
    (50).

**FIRMWARE DIFFERS FROM THE CONTRACT (2 cases, pinned in
`synth_check.KNOWN_UNEQUAL`).** Take a guard multiply whose larger
magnitude is 2^31 and whose product is positive: 2^31 x -1 and 2^31 x
2^31. The held 24e3 writes A[z] := 0 (XR, the empty product) before the
fail exit. VPIM fails before any write, and arith.py keeps VPIM's. A
guard's A[z] is the clause's output register, so the fail exit makes the
value dead. This is a state difference, not a semantic one. When the
product is negative, 24e2 / 24e3 restore A[z], and 2^31 x 1 = 2^31
fits.

Old pins re-observed (the new kinds widen them): `synth_xy_tested_x` 9
(was 6), `synth_odpf2_refx_off` 10 (7), `model_guard_deref_frees` 54
(42), `model_y_free_own_tag` 10 (7).

The Bluespec PU (`bsv/PimKl1Pu.bsv`) mirrors every word set above, the
exsw00 flag (`fExsw00`; the flag indices renumbered, u4_lockstep.FLAGS
sorted) and the alf_overflow latch. Lockstep PASS. The sweep moves
21150 / 2405 -> 21262 / 2293 (pinned, on F3 (C) continued bbd4a08a),
all identical. exsw00 is
admitted as a flag, not word by word (33 MCF writers and 41 cond readers
in image 2, the float routines among them). The pinned runs reach none
of the new words, so the BSV's prior / alf_overflow / multiway-24e8
arms are checked only by the sweep's one-word form.

`tools/inject_rediff.sh 129488c4` re-ran 455 injections: 0 lost and 1
changed. `u3e_ipl frr_f_as_y` is still caught, but under it 390
(integer_to_floating_point) now runs 9 words where it used to STOP at
3625, the float routine's set_exsw00, which is now admitted.
After the rebase, `tools/inject_rediff.sh bbd4a08a` (F3 (C) continued)
re-ran 466 injections: 0 lost, 0 gained, 0 added and 2 changed. One is
the same `frr_f_as_y`. The other, `u3_goals execute_mdr1_stale`, is only
the traceback's path (the temporary tree against this one); it fails at
the same place.

### What remains in family (A)

- The bodies' overflow / zero divisor (the exception 1924 with W10 :=
  10 / 11: not run), a body's y as a REFx (0d88 -> 0da2 ADF 3: STOP), an
  unbound operand, and a REF chain of two or more.
- `add_extended`, `multiply_extended` (29e8), `divide_extended` (29f8),
  the `*_bignum` built-ins, and `complement`.
- Re-running every kind at a reached census shape once the u3e run
  passes 1150.

(The first two items are taken up in "leftovers" below.)

## F3 family (A), leftovers: the bodies' exceptions and REFx y (2026-12-06)

**SYNTHETIC and MODEL-STARTED**, the first milestone's bases (body 455,
ref 636), the same harness. The readings live in `synth_check.py`
(`FAMA3_*`, `apply_fama3()`), not in `pu.py`: the pinned runs, the
lockstep sweep and the Bluespec PU do not see them (plan F5 moves them).
None counts as done until it is re-run at a reached shape.

### Measured (`python3 ref/pu/synth_check.py`)

10 body kinds widened by 73 cases: 54 exception cases (**45 exc-equal,
9 pinned exc-unequal**, two FINDINGs below), 18 with y a REFx (all
equal) and one plain b_multiply case. Each exception case puts x, y and
z in three different registers (`FAMA3_REGS`: x 2, y 1, z 0 at 'body';
x 7, the REFo, at 'ref'), since the bases' own y and z are both 0 and a
write to A[y] would hide A[z]'s. 229 held words run by the new cases, **68 not run by any case
before**: 1924, 1926, 24eb, 2540, 2543, 2549-254c, 292b-292f, 293b-293f,
294c-294f, 2952, 295c-295f, 2963, 296c-296f, 2973-2978, 2984-2987,
2994-2997, 29a4-29a7, 29ac-29af, 29b4-29b7, 29bd-29c5.

| kind | cases | equal | exception cases | exc-equal |
|---|---|---|---|---|
| b_add | 18 | 11 | 7 | 4 |
| b_subtract | 16 | 11 | 5 | 3 |
| b_and / b_or / b_exclusive_or | 14 each | 10 | 4 | 4 |
| b_shift_left / b_shift_right | 15 each | 9 | 6 | 6 |
| b_multiply | 26 | 20 | 6 | 2 |
| b_divide | 29 | 23 | 6 | 6 |
| b_modulo | 29 | 23 | 6 | 6 |

### The exception arms (the held words, read)

Every body exit to the exception routine loads W10 := YR, the code, and
jumps to 1924: 2974-2978 (the add / subtract / multiply / divide
entries), 29be-29c5 (the and / or / shift family), 2549-254c (the
multiply / divide's overflow 253e and zero divisor 2541). Before W10 the
exits write A[x] := MDR1 and A[y] := MDR2 (opd9 / opda), the dereferenced
operands, as VPIM's in-place `f_ActiveDeref` leaves A1 / A2.

**1924 is not run.** 1924 / 1926 load XR := R04, MDR1 := 1 and YR := a
constant, and 1927's CNDF 1 STOPs. Admitted as carry for a probe, the
routine ran to 1984 and stopped on "read of R1c, never set", so these
pre-states cannot carry it. The compare is made at the STOP at 1927:
R, A, all memory, W1f, istr and the flags (none of 1924-1926 writes
them), only the next pc excepted, plus W10 against the class pimf raises
(`arith.BodyException`, a subclass of `Unreached`: VPIM's class and
D_WorkExcepArgPos). The result is `exc-equal`, counted apart from
`equal`.

### Decisions (each INFERENCE unless marked, scoped to these kinds, each with an injection)

- **The codes** (`FAMA3_EXC_CODES`), each read against VPIM's class
  (`f_reduce_exception_handler.psl.c` 2243-2263,
  `klb_body_blt_arith.psl.c` 1062-1109 and 1120-1215, HELD-SOURCE), and
  in agreement with family (D)'s `synth_scsi.EXCEPTION_CODES` (1, 2, 8):
  - 1: illegal input, x (2975 / 29be);
  - 2: illegal input, y (2974 / 29c1);
  - 8: range overflow, the shift count (29c4);
  - 10 (decimal; W10 = 0a): integer overflow (2976, 253e);
  - 11 (decimal; W10 = 0b): zero division (2541).

  Injections `synth_exc_codes_1_2` (37 cases, the extended's too) and
  `synth_exc_codes_10_11` (8: b_add / b_subtract's overflow cases are
  pinned unequal on A[z], so only the divide / modulo's show).
- **The entry's other row for a non-integer x held directly**
  (`FAMA3_ODPF2_ROW` 4, a wrapper round `setup.setup` for these ten
  kinds). Each body entry here has the same eight words:
  - entry | 4: call 0d87 (MDR1 := A[x], R03 := 1);
  - entry | 5 / 6: a branch back to entry + 1 on an integer;
  - entry | 7: the jump to the illegal-x exit.

  Entry | 4 is S_OTHER_ROW's "entry | 4 | chain", chain 0 for an
  operand held directly, in rows of one word. Entry | 7 gives the same
  W10 but leaves R03 as it was. Injections `synth_odpf2_row7` (14: R03)
  and `synth_odpf2_row_off` (14: STOP). **Row 4 vs 7 is NOT discriminated
  by a contract value:** pimf's R03 := 1 for x was written from this same
  reading, and row 7 run with `model_exc_x_no_r03` changes 0 cases. Row
  4 is chosen on the S_OTHER_ROW analogy alone.
- **R03 at the illegal-input exits** (pimf `body_x`, `int_operand_y`):
  1 for x (0d87), 2 for y (0d88), the 1-based argument position, read as
  VPIM's D_WorkExcepArgPos + 1 (OURS for x; see row 4 above). Injection
  `model_exc_x_no_r03` (14).
- **A[x], A[y] at the exits** (pimf `raise_exception`): the
  dereferenced operands. Injection `model_exc_no_args` (11: the REF
  operands).
- **A[z] at an overflow** (pimf `overflow_dst`, HELD-SOURCE): VPIM
  writes A3 := the result's low 32 bits BEFORE its overflow test
  (`b_AddWithTag` / `b_SubtractWithTag` / `b_MultiplyWithTag`,
  `bsc_reg_ope.psl.c` 474-517: `p_Add` etc., then `p_MoveTag(src1,
  dst)`; `p_IfOverflow` comes after). The shift's range test comes
  before the shift (A3 unwritten), and the divide's zero divisor leaves
  A3 to the host's `_Divide` (unspecified; left as it was, OURS).
  Injection `model_exc_dst_kept` (5).
- **The bodies' y as a REFx.** 0d88's REFx row ends at 0da2 (ADF 3,
  family (B)'s `FAMB_ADF3_WORDS` reading, unchanged here). Nothing is
  freed, because the MRB is on and the reference is shared, as for a
  REFx x. R03 := 2. Injection `model_y_refx_frees` (18; 20 with the
  extended kinds). Family (B)'s `synth_famb_adf3_off` now changes these
  cases too (8 -> 26; 30 with the extended kinds).

The exception cases also discriminate `synth_exsw00_reversed` on the
bodies (15 -> 23): b_divide / b_modulo's zero divisor then ends at the
guard's fail exit 2547.

**FIRMWARE DIFFERS FROM THE CONTRACT (9 cases, pinned in
`FAMA3_UNEQUAL`), two ways.**

*A[z] at an overflow* (all 9: b_add 3, b_subtract 2, b_multiply 4).
VPIM's exception sees A3 = the wrapped result (above). The held words
restore A[z]: the add / subtract read XR := A[z] at 292a and write it
back at 292b; the multiply saves MAR1 := A[z] at 24ef and writes it
back at 24f7, except 2^31 x -1, where 24e3 writes A[z] := 0 (as the
guard's KNOWN_UNEQUAL). So the exception sees the old A[z].

*A[y] at a multiply's overflow* (4 of the 9). These are a body multiply's overflow cases
(2^16 x 2^15, 2^31 x -1, 46341^2, 2^31 x 2). The exit 253e -> 2549-254b
writes A[x] := W11 (x, saved at 2949) and A[y] := W12 (254a: select d,
WRBF clear, W(EM1 12)). But no word on the multiply's path writes W12
(2948-2952, 24d2-24f7); the divide's 250b and the modulo's 24f9 save y
there. So the exception sees A[y] = whatever W12 last held (STALE in the
harness). VPIM leaves A2 the dereferenced y, and arith.py keeps VPIM's.

Old pins re-observed (the new cases widen them): `synth_body_form_y`
36, `synth_j1_29b9_off` 15, `synth_j1_2933_off` 6, `synth_j1_29bc_off`
2, `synth_cnd1_off` 37, `synth_cnd1_borrow` 33, `synth_odpf2_refx_off`
18, `model_y_no_r03` 19, `synth_exsw00_off` 153, `synth_mul_jr_off` 34,
`synth_mul_shl_off` 46, `synth_mul_cnd1_off` 46, `synth_mul_cnd1_borrow`
25, `synth_prior_plus1` / `_index` / `_off` 48 / 48 / 60,
`synth_alf_ovf_off` / `_false` 84 / 8, `synth_div_const_off` 76,
`synth_j1_252e_off` 66, `synth_muldiv_form_y` 63, `model_mul_lc_off` 31,
`model_div_lc_off` 56, and family (B)'s `synth_famb_adf3_off` 26.

### complement, add_extended, subtract_extended

The same day, the same harness (`FAMA4_*` in `synth_check.py`).

**The contracts.**
- complement: the PIMOS manual (`e-builtin.tex` 405-419: "inverts each
  bit", a non-integer fails). VPIM deleted `kblt_integer_complement` on
  1990-02-28 and pimm.py has none, so the manual is the only contract.
  complement is not in the boot census.
- add_extended / subtract_extended: the manual (622-638), VPIM's
  `kblt_b_add_extended` / `_subtract_extended` and
  `i_BodyBltExtendedInt4Arg_Sub` (`klb_body_blt_bignum.psl.c` 92-160,
  426-475) and pimm.py's `i_add_extended` / `i_subtract_extended`. X and Y
  are read as 32-bit unsigned. A[z] := Zh (the carry, or the borrow) and
  A[w4] := Zl, with w4 the second cell's first byte. add_extended runs 26
  times in the census (from 202667064); subtract_extended does not run.

**Measured.** complement 8 cases, 8 equal, 6 held words.
add_extended and subtract_extended each 16 cases, 12 equal, 4
exception cases exc-equal (illegal x, illegal y, and both through a
REFo x), 28 held words. 31 held words not run by any case before:
29c8-29d4 and 29d8-29e4 (less 29cb / 29db, which are empty), 2a07-2a09,
2a0d, and 3b20-3b22. All 41 kinds: 614 cases, 546 equal, 53 exc-equal,
15 KNOWN_UNEQUAL.

**Decisions** (INFERENCE unless marked, scoped to these kinds):
- **complement's form `('x', None)`.** This is OURS with support: 3b20's
  ALU and 3b22's xor read MDR1, and no word loads it. No run kind has
  complement's nano-code (ACF 4, DFF 2, ODPF 0, EMO2 14). A REF x is NOT
  run: whether this S stage dereferences is not decided. Injection
  `synth_comp_form_y` (8). Model injection `model_complement_neg`
  (negation for inversion: 6).
- **The extended entries' form `s_odpf3_dff3`.** This is `s_odpf3_xy`
  (the guards' ODPF 3 both-tested start) **without the S stage's
  dereference**, read from the nano-code's DFF 3 where the guards have DFF
  2. Both operands are tested as held, and entry | 4 is taken when either
  is not an INTo. Static support: the guards' entry | 4 is their fail
  exit (3a6c: their S stage has dereferenced), but the extended's entry |
  4 calls the dereference subroutine 0d87 (29cc / 29dc / 29ec / 29fc),
  which is useful only if a REF can arrive there. Run, a REFo x is
  dereferenced by 0d87 and its cell freed onto R19 with VECT1o, R03 := 1.
  Injections `synth_ext_s_deref` (the guards' dereference instead: 10
  cases, the REF cases, the cell kept and R03 left) and `synth_ext_form_x`
  (32: STOP). **The support is static only:** pimf's `ext_x` (the free,
  R03 := 1) was written from this reading, so `synth_ext_s_deref` bites
  only against a model fitted to it. DFF 3 against the guards' DFF 2 is
  weak evidence too: b_add and b_and have DFF 2 and also dereference in
  the microcode.
- **CNDF 1 carry at 29c8 / 29d0 and 29d8 / 29e0** (`FAMA4_CND1_WORDS`,
  rassy's `cond carry`, HELD-SOURCE name, word-scoped as at 2981). For
  the add (ALF 0) it is the carry out of the sum, and 29d1's JMPF 8 takes
  29d3 (Zh := 1). For the subtract (ALF 1) "carry" means X >= Y unsigned,
  and 29e1's JMPF c takes 29e3 (Borrow := 1) when it is false.
  Injections `synth_ext_cnd1_off` (28: STOP) and `synth_ext_cnd1_borrow`
  (12, subtract_extended only: the add's carry does not depend on the
  mode). Model injection `model_ext_no_carry` (4).
- **R04 := pc + 2** (pimf `extended`, HELD-derived): the end at 29d4 /
  29e4 does not add the END_WORD_R04 + 1 that the two-cell vector bodies'
  end does.

**Not run:** multiply_extended (29e8 -> 254d-2575: STOP 2559, `prior`
on a new word, then rotates) and divide_extended (29f8 -> 2576-: STOP
25a2, shift_left). Each is a milestone of its own, like the second
milestone's 24d2 / 2521. The bignum kinds were not attempted. The
bignum compares 50c8 / 50e3 are short loops over string elements.
bignum_not_less_than, subtract_bignum and multiply_bignum_word run in
the census (1, 2 and 1 times).

Pins widened by these cases: `model_y_free_own_tag` 12,
`model_y_no_r03` 23, `synth_exc_codes_1_2` 37, `model_exc_no_args` 12,
`model_y_refx_frees` 20, and family (B)'s `synth_famb_adf3_off` 30.

### What remains in family (A)

See "the remaining kinds" below.

## F3 family (A), the remaining kinds: multiply_extended, divide_extended (2026-12-06)

**SYNTHETIC and MODEL-STARTED**, the body base (455) and the ref base
(636), the same harness. The readings live in `synth_check.py`
(`FAMA5_*`, `apply_fama5()`, called from `apply_fama3()`), not in
`pu.py`: the pinned runs, the lockstep sweep and the Bluespec PU do not
see them (plan F5 moves them). None counts as done until it is re-run at
a reached shape.

### Measured (`python3 ref/pu/synth_check.py`)

| kind | cases | equal | exception cases | exc-equal | held words |
|---|---|---|---|---|---|
| multiply_extended | 24 | 20 | 4 | 4 | 66 |
| divide_extended | 32 | 22 | 10 | 10 | 140 |

No FINDING: every case equals the contract (no new KNOWN_UNEQUAL).
190 held words run by the new cases, **150 not run by any case before**:
1925, 254d-25c6, 29e8-29ea, 29ec-29f1, 29f8-2a06, 2a0a-2a0c. The pinned
cases run every word of 254d-2575 and 2576-25c6. Besides the pins, 300
random operand pairs of each kind (a scratch run, not in the suite) were
all equal or exc-equal.

All families: **43 kinds, 670 cases, 588 equal, 67 exc-equal, 15
KNOWN_UNEQUAL**.

The contracts (`ref/pimf/arith.py`): the PIMOS manual (`e-builtin.tex`
638-660, `devide_extended`), VPIM `kblt_b_multiply_extended` /
`kblt_b_divide_extended` (`klb_body_blt_bignum.psl.c` 221-405: Y = 0 is
the zero-division exception, then Xh >= Y the overflow) and pimm.py's
`i_multiply_extended` / `i_divide_extended`. divide_extended's operands:
Xh = A[x], Xl = A[y], Y = A[z], Z = A[w4], Mod = A[w5] (the second
cell's first two bytes).

### The routines (the held words, read)

- **multiply_extended, 254d-2575.** 254d orders the factors (CNDF 1: the
  smaller is the multiplier, in XR; the larger in YR). Zero: 2552 / 2553
  write 0, 0. Otherwise 2557-255b normalise a copy with `prior`, so lc
  := 33 - the leading zeros (the bits, plus one), and call 2565. That is
  a right-shifting shift-and-add, one multiplier bit per pass, the bit
  rotated into the sign of XR:
  - 2567 / 256d: W10 := hi + multiplicand, set_alf; taken when the bit is
    1.
  - 256e: COND := alf_carry. 256f -> 2570-2575 when it carries: the
    carry goes into hi's top, by 2572's + 1 on an even sum before 2573's
    rotate.
  - 2568: W11 := hi rotated right 1, '-- lc'. Its own CNDF 3 forms the
    sign, the bit leaving hi, which 2569's JMPF 8 tests.
  - 256a / 256b-256c: hi >> 1, and MAR2 (the low word) shifted right
    (bit 0) or rotated (bit 1). MAR2 starts as all ones (2565), so a
    rotate always brings in a 1: the sentinel.
  - The last pass (bit 'bits', always 0) returns at 2568. 255d-2561
    align: Zh := hi >> (32 - n), Zl := hi << n | MAR2 >> (32 - n). A
    32-bit multiplier (2558 -> 2562) is already aligned: 2563 / 2564.
- **divide_extended, 29f8 -> 2576-25c6.**
  - The entry: x and y as add_extended's. 29f8 tests A[z]'s tag (CNDF a),
    and a non-integer z goes through 0d89 (R03 := 3) to the exit
    2a0a-2a0d, W10 := 3.
  - 2576-2578: lc := 32. A zero divisor goes to 257f, W10 := 0b, 1924.
  - **Xh = 0** (alf_zero on 2576's latch):
    - Xl < Y: Z := 0, Mod := Xl (257c-257e, 258f-2590).
    - Xl < 2^31: the shared signed divide 2521 (2580), then 2581-2587, as
      the body divide's 2516-251f.
    - Xl >= 2^31: Y >= 2^31 gives Z := 1 (258d / 258e); otherwise a
      restoring loop, 2591-25a0, a copy of 252c-2537 with CNDF 1 carry at
      2593.
  - **Xh != 0:**
    - 25a1: R04 := the next instruction.
    - 25a3: Xh >= Y (CNDF 1) is the overflow: 25aa W10 := 0a (YR := 10,
      decimal, at 25a3), to **1925**. 1925 differs from 1924 only in
      MDR1 := 2 for 1, which is not compared at 1927: meaning not
      decided.
    - Otherwise 25a4-25c6: a 64-bit restoring loop on (MAR1, MAR2), the
      quotient built in XR.

### Decisions (each INFERENCE unless marked, word-scoped, each with an injection)

- **CNDF 1 carry** (`FAMA5_CND1_WORDS`, rassy's `cond carry`,
  HELD-SOURCE name, as 2981 / 24d4). The words: 254d (the factor
  order), 257a (Xl >= Y), 2593 (the 32-bit loop), 25a3 (the overflow),
  25bc / 25c1 (the 64-bit loop). Injections:
  - `synth_mx_cnd1_off` (20: STOP 254d);
  - `synth_dx_cnd1_off` (25);
  - `synth_dx_cnd1_borrow` (24: wrong quotients, the overflow taken or
    missed).

  **254d's order is NOT discriminated by the product.**
  `synth_mx_cnd1_borrow` (6) changes only R03: the zero arm, and lc for
  a 32-bit multiplier.
- **`prior` at 2559** (`FAMA5_PRIOR_WORDS`, the Am29332 PRIORITIZE, as
  2525). 255b loops back while the sign is clear, so a count below the
  leading zeros is again **NOT discriminated**. Injections:
  - `synth_mx_prior_off` (13);
  - the second milestone's `synth_prior_plus1` / `_index` / `_off`, which
    widen to 64 / 64 / 76 (multiply_extended's normalisation and
    divide_extended's 2521).
- **A JMPF 1 word's own CNDF** (`FAMA5_J1_WORDS`, as 297a / 252e): 2568
  (CNDF 3, the bit leaving hi) and 256e (CNDF 7 EM1 02). Injection
  `synth_mx_j1_off` (13: wrong products).
- **`cond alf_carry`** (rassy position 2, HELD-SOURCE name) on the
  set_alf latch = the carry out of the latched add (2567 / 256d, MCF
  set_alf). It is read at 256e only, on an add only (anything else
  raises). Injections:
  - `synth_mx_alf_carry_off` (POISON: 18);
  - `synth_mx_alf_carry_false` (4, the cases whose hi + multiplicand
    carries: wrong Zh).
- **The ALU constant EM1 = set_alf's 01** (`FAMA5_EM1_CONST_WORDS`,
  `MCF_EM1_CONST_WORDS`' reading: a shift by 1):
  - 2591 / 2596 / 2599 are 252c / 2530 / 2533 word for word;
  - 25a8;
  - 258b, where EM1 feeds three fields (the S1 immediate MDR1 := 1, the
    ALU constant, set_alf's code).

  Injection `synth_dx_em1_const_off` (11).
- **ADF 3 = (MDR1, MAR1) at 25a4** (`FAMA5_ADF3_WORDS`, rassy's pair,
  HELD-SOURCE name). Injection `synth_dx_adf3_off` (12).
- **shift_left** at 25 words (`FAMA5_SHIFT_WORDS`, the GSET reading).
  Injection `synth_fama5_shl_off` (29).
- **JMPF 8 'goto if cond' with CNDF a in the word** at 2a00 (the y
  detour's return to the z test; `FAMA5_JMPF8_WORDS`, added to
  `JMPF8_CTS_WORDS`). Injection `synth_dx_jmpf8_off` (3: the REF y cases
  and the illegal y).
- **W10 3 = illegal input, position 2** (`FAMA3_EXC_CODES[3]`, the
  position + 1 as 1 / 2). Injection `synth_exc_codes_2_3` (24).
- **pimf, HELD-derived side effects:**
  - R03 after multiply_extended (`mul_ext_lc`): unchanged for a zero
    factor, 1 for a smaller factor with bits 31 and 0 set, else 0.
  - R03 after divide_extended (`div_ext_r03`): 32 at the zero divisor,
    at the overflow and on the paths with no loop (Xh = 0 with Xl < Y or
    Y >= 2^31), else 0.
  - At divide_extended's overflow, R04 := the next instruction (25a1
    writes it before 25a3's test).

  Model injections `model_mul_ext_lc_off` (18), `model_div_ext_lc_off`
  (27), `model_div_ext_r04_late` (3).

Old pins re-observed (the new cases widen them):
- the second milestone's: `synth_prior_plus1` / `_index` / `_off` 64 /
  64 / 76, `synth_alf_ovf_off` 87, `synth_div_const_off` 90,
  `synth_j1_252e_off` 69;
- the leftovers': `model_y_free_own_tag` 14, `synth_ext_s_deref` 15,
  `synth_exc_codes_1_2` 44, `synth_exc_codes_10_11` 13,
  `model_exc_no_args` 12, `model_y_refx_frees` 22;
- family (B)'s `synth_famb_adf3_off` 33, re-pinned from `FAMA5_INJECT`
  so `FAMB_INJECT` is untouched.

### INFERENCE list (this step)

- CNDF 1 = carry at 254d, 257a, 2593, 25a3, 25bc, 25c1.
- prior at 2559.
- The own CNDF of the JMPF 1 words 2568 and 256e.
- alf_carry at 256e = the carry out of the latched add.
- EM1 as the ALU constant at 258b, 2591, 2596, 2599, 25a8.
- ADF 3 at 25a4.
- JMPF 8 with CNDF a at 2a00.
- The 25 shift_left words.
- W10 3 = illegal input, position 2.
- divide_extended's z read through 0d89 with R03 := 3, and a REFo z's
  cell freed with VECT1o (as int_operand_y).
- multiply_extended's operands as add_extended's (`s_odpf3_dff3`).
- 1925's MDR1 := 2: its meaning is not decided.

## F3 family (A), the bignum kinds (2026-12-07)

**SYNTHETIC and MODEL-STARTED**, the guard base (67) for the compares and
the body base (455) for the bodies. The readings live in `synth_check.py`
(`FAMA6_*` / `FAMA7_*`, `apply_fama6()` / `apply_fama7()`, called from
`apply_fama5()`), not in `pu.py`: the pinned runs, the lockstep sweep and
the Bluespec PU do not see them. None counts as done until it is re-run
at a reached shape.

### Measured (`python3 ref/pu/synth_check.py`)

| kind | cases | equal | exception cases | exc-equal | KNOWN_UNEQUAL | held words |
|---|---|---|---|---|---|---|
| bignum_less_than | 39 | 39 | 0 | 0 | 0 | 27 |
| bignum_not_less_than | 39 | 39 | 0 | 0 | 0 | 32 |
| add_bignum | 51 | 32 | 15 | 15 | 4 | 122 |
| subtract_bignum | 53 | 35 | 15 | 15 | 3 | 174 |
| multiply_bignum_word | 25 | 14 | 8 | 7 | 4 | 135 |

All families: **52 kinds, 982 cases, 852 equal, 104 exc-equal, 26
KNOWN_UNEQUAL** (with family (B)'s fourth milestone; before: 47 / 775 / 693 / 67 / 15).

The contracts (`ref/pimf/arith.py`): the PIMOS manual (703-727), VPIM
`s_IfBignumLessThan` / `s_IfBignumNotLessThan` (`str_bignum.psl.c`),
`kblt_b_add_bignum` / `kblt_b_subtract_bignum` /
`kblt_b_multiply_bignum_by_word` (`klb_body_blt_bignum.psl.c`) and
`f_Add_BIGNUM_Sub` / `f_Subtract_BIGNUM_Sub` /
`f_Multiply_BIGNUM_By_Word_Sub` (`f_reduce_bignum.psl.c`), and pimm.py.
What VPIM leaves to the implementation is HELD-derived and labelled so in
the code, each with a model injection: R03 after a compare
(`bignum_lc`), the result record's size (add: the longer + 1, + 1 more
when the top words can carry; subtract: from the first differing word;
multiply: X's length + 1), the leading-zero shrink that moves the words
down and leaves the record's last cells as written, R03 / R04 after
each body, and the string reclaim (`free_string`: 1 cell to R19, 2 to
R1a, 3-7 to the sized head at a0000000 + n; an MRB-on string kept).

The cases plant their own bignums (compares at e0400400, bodies at
e0400a00; an empty string's next cell set, because 5114 / 5116 read it).
Exceptions are compared at 1927 (exc-equal), as the leftovers.

### The routines (the held words, read)

- **The compares, 50c8 / 50e3.** The `s_odpf3_bn` form (MDR1 / MDR2 :=
  A[x] / A[y] dereferenced, MAR2 := A[y]); the length arm and the word
  loop (50d2's subtract, alf_carry at 50d5, CNDF 1 at 50d8 / 50db /
  50f8 / 50fb, the J1 words 50d6 / 50d9 / 50f4 / 50fa forming their own
  COND).
- **add_bignum, 5103-5148.** The type tests 510f-5113, the lengths 511e,
  the empty cases 5117-511c, the carry tests 5120 / 5121, the allocator
  1ee2, the add_with_carry loops 5134-513b, the descriptor 5140, the
  carry word 5142-5144, the shift down 5145-5148, then 5207 / 5208
  reclaim X then Y through 520a and 30b4-30bb.
- **subtract_bignum, 5149-51bc.** The lengths 5168, the word compare
  51b6-51bc (borrow), the one-word path 518c-5193 (a 2-cell record), the
  equal case 5194-5197 (a new empty string), the sub_with_carry loops
  519f / 51a3, the leading-zero shrink 51a5-51b5 (R03 := MDR2 - 1 at
  51ae).
- **multiply_bignum_word, 51bd-5206.** Y = 0 at 51d2-51d5 (a new empty
  string), the product loop 51de-51e5 over 51f0-5206, which calls the
  word multiply 2565 (multiply_extended's), the descriptor 51e6-51e8 and
  the shrink 51ea-51ee.

### Readings (INFERENCE, word-scoped)

- CNDF 1 'carry' at 511e, 5126, 5168, 5120, 51f0, 51e2 and the reclaim's
  30b9 (FAMA7_CND1_WORDS); JMPF 8 at 30b9.
- The Am29332 carry chain: add_with_carry / sub_with_carry (rassy EM2
  names) take the carry out of the set_alf latch's operation; CNDF 1 on
  an ALF 3 word is its own carry out (5136 / 513a, 519f / 51a3, 5121).
- alf_carry at 5142, 51b9 / 51bc; J1 own CNDF at 51b9 / 51bc.
- sub_with_one at 517e / 5187; the ALU constant from EM2 at 5142 / 51ae;
  W(EM1) at the long word 511c; prior at 51f9; shift_left at 51fa / 51ff.
- The body form `s_bn_body`: MAR1 := A[x], MDR2 := A[y], no S-stage
  dereference (the REF arms call 0d87 / 0d88, not run).

### FINDINGs (KNOWN_UNEQUAL, OBSERVED 2026-12-07)

- X empty and Y MRB on (either order): the held words put the MRB-on
  pointer itself in the result; VPIM copies it (`f_CopyStringMRB`).
  subtract_bignum's `Ex - E2` likewise passes Ex through.
- add_bignum with X and Y both empty reclaims X only when the cell after
  Y's descriptor holds 0 (5117's zero test on that cell reaches 520c and
  skips 5118's MRB test): `E + E2`, `E0 + E` unequal, `E + E0` equal.
- multiply_bignum_word with Y = 1 returns X itself (VPIM: a new string);
  of an empty MRB-on X, X itself (VPIM: a copy).
- multiply_bignum_word does not reclaim X after a product: 51ee tests W11,
  which the word multiply 2565 has overwritten. VPIM reclaims an MRB-off
  X. This one is modelled as the firmware does (not KNOWN_UNEQUAL);
  injection `model_mul_bignum_reclaim` puts VPIM's reclaim back.
- multiply_bignum_word tests Y's type before X's leading zero (X = [0, 1],
  Y an atom: position 1, R03 := 2); VPIM tests X's leading zero first
  (position 0).

### Injections (OBSERVED; `synth_check.py --suite`)

See `FAMA6_INJECT` / `FAMA7_INJECT` in `synth_check.py` for the pinned
counts; every reading and every HELD-derived model rule has one, and
each changes only the bignum kinds.

### What remains in family (A)

- REF operands of the bignum kinds (0dd3 ADF 3 stops), unbound operands
  (suspension), a REF chain of two or more, complement on a REF.
- A bignum record of more than 7 cells (the reclaim's large-record path,
  not modelled: Unreached).
- 1924 / 1925 past 1927 (needs R1c, a real pre-state).
- Re-running every kind at a reached census shape once the u3e run
  passes 1150.
