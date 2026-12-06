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
