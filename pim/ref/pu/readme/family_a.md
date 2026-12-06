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
