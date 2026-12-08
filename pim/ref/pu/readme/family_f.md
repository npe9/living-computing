# F3 family (F): the floating-point built-ins, SYNTHETIC (2026-12-06)

`python3 ref/pu/synth_float.py` runs the held pimm.MEkbn words (image 2)
for the floating-point built-ins. Each case starts from a pimf pre-state:
u3e step 67's guard for the guards, u3e 455's `b_add` for the bodies.
Only the instruction and its operands are replaced (SYNTHETIC). Each case
is compared with `ref/pimf/float.py`, cell by cell, through
`routine_check.compare`. `--suite` (run_tests.sh) checks three pins:
`PIN` (the counts per kind), `FINDINGS` (the cases where the held words
and the contract differ, each by its index) and `INJECT` (below).

## F3 family (F), first milestone

### The float format and the FPU question

- **The format.** The single float is IEEE single, held immediately in
  the value word with the tag `30h` (FLTo). The source is `docs/float.md`
  §1 (HELD-SOURCE `kbnheap.kl1`:144-146 and 236; HELD-OBJECT, the
  constants in the `.sav` files). The extended float is tag `3Fh`, boxed.
- **There is no FPU chip on the PIM/m path.** The held words compute
  single floats on the integer ALU, so there is no datasheet to cite and
  nothing goes in LIT_MANIFEST. The words are:
  - unpack at 367f / 368d, which set exsw00 / exsw01 for a zero operand;
  - the operand-class dispatch at 3666-367e. It compares the exponents
    with `ff` and leaves by `JR + n` to the class exits;
  - prior-normalise at 37d7-37de (the Am29332's PRIORITIZE);
  - round and pack at 369b-36a2 and 37ce-37e9.
  The MC68882 in `docs/float.md` is PSI-UX's inference unit, not PIM/m.

### The kinds and sub-operations

The decode table's names are given with each sub-operation's mnemonic
(`docs/kl1_encoding.md`). The census's 20932 floating_point uses are
these instructions. Its 14 extended uses are 23:6E.

| entry | form | sub-operations run |
|---|---|---|
| 23:E6 `floating_point` (35e0) | x | the type test |
| 23:FC f_r_r(F) (35e8) | f_r_r | F0 equal, F1 not_equal, F2 less_than, F3 not_less_than, F4 floating_point_to_integer, F5 integer_to_floating_point |
| 23:FD f_r_r_r(F) (3649) | f_r_r (23:FC's nano-code) | F0 add, F1 subtract, F2 multiply, F3 divide; A[w] with w the second cell's top byte; R04 := pc + 3 |
| 22:CE f_r_r(F) (3651) | x | F0 b_floating_point_to_integer, F1 b_integer_to_floating_point |
| 22:CF f_r_r_r(F) (365b) | x | F0-F3 b_add .. b_divide |
| 23:6E f_r_r(F) (5860) | f_r_r | F0-F8 on operands that are NOT extended floats: the fail arms only |

### Measured (`python3 ref/pu/synth_float.py`)

26 kinds, 435 SYNTHETIC cases, 433 equal, 0 FINDINGs (26 until
2026-12-07, below), 1 STOP, 1 not decided. 493 held words were run
(`--words`). The table's equal counts are those of 2026-12-06; since
2026-12-07 every kind but the two below is all equal.

| kind | cases | equal | held words |
|---|---|---|---|
| floating_point | 8 | 7 | 4 |
| floating_point_equal / not_equal / less_than / not_less_than | 24 each | 23 / 21 / 24 / 23 | 77 / 74 / 81 / 82 |
| floating_point_to_integer | 21 | 20 | 37 |
| integer_to_floating_point | 20 | 17 | 32 |
| floating_point_add / subtract / multiply / divide | 33 each | 29 / 30 / 31 / 31 | 151 / 152 / 158 / 168 |
| extended_floating_point_* (F0-F7) | 4 or 3 each | all | 7-13 |
| extended_floating_point (F8, the type test) | 4 | 4 | 7 |
| b_floating_point_to_integer | 14 | 13 | 42 |
| b_integer_to_floating_point | 18 | 15 | 32 |
| b_floating_point_add / subtract / multiply / divide | 23 each | 21 / 22 / 23 / 23 | 131 / 132 / 141 / 149 |

- **The STOP** is b_floating_point_to_integer of -2^31 (cf000000). The
  range check sends it to the exception path, which stops at 1927
  (CNDF 1 not decided there). It is not run further. It is kept on
  purpose (owner 2026-12-07; 14 cases): since pimm.py follows FINDING 5,
  pimf raises the overflow exception too, so the case reports UNREACHED
  (pimf) with the held STOP beside it.
- **Not decided:** floating_point on a REFo. The held words fail, but the
  form has DFF 0, so whether the guard dereferences first is not decided
  (pimf raises Unreached).

### FINDINGs, oracle by oracle (2026-12-06; resolved 2026-12-07)

**Owner, 2026-12-07, in-session: "Match the firmware"; "Change both
now".** pimm.py, `ref/pimf/float.py` and `bsv/PimmFBox.bsv` follow the
held words on all five, so `synth_float.FINDINGS` is `{}`: each of the
26 cases below is equal, and in the table's pimm.py column read
**"pimm.py follows the firmware (owner 2026-12-07)"**. The held probes
beyond the pinned cases (mul / div / subnormal ties, NaN signs, two NaNs,
inf against -inf) and the rules are in `docs/float.md` "The held
behaviour". The table is kept as the record of 2026-12-06.

pimf (`float.py`) computes each result from pimm.py's float section and
the PIMOS manual `e-builtin.tex`:423-610 (PRINTED), so a FINDING is first
of all a difference from pimm.py. The table also gives the other oracles.
Each FINDING is pinned by its case index in `synth_float.FINDINGS`.
Labels: the held side is HELD (the words run), SYNTHETIC and
MODEL-STARTED; each difference is OBSERVED. 12 + 3 + 8 + 2 + 1 = 26.

| # | FINDING (cases) | pimm.py | PIMOS manual (PRINTED) | IEEE 754 | VPIM (SECONDARY) |
|---|---|---|---|---|---|
| 1 | ties round away from zero (12) | differs: nearest even (INFERENCE, `docs/float.md` "Rounding") | silent on rounding; `e-syntax.tex`:243 says single precision "in accordance with IEEE" | differs, if the default mode (nearest even) is meant (INFERENCE) | differs: keeps doubles in FPU registers, so these results are exact (header, `klb_guard_blt_floating_point.psl.c`:16-18, HELD-SOURCE) |
| 2 | a NaN fails not_equal (3) | differs: succeeds (Python `!=`) | silent on NaN ("Succeeds if Float1 is not equal to Float2", :484) | differs: unordered, so not_equal holds | not readable: not_equal fails iff `p_If_FLT_EQ` after `p_FLT_Compare` (HELD-SOURCE), but `_FLT_Compare` / `_If_FLT_*` are not in `vpim.tar.Z` |
| 3 | + - * / propagate a NaN operand (8) | differs: fails, an OURS choice (`pimm.py` `f32_op` docstring) | agrees (INFERENCE): Fail, Exception lists only a non-float operand and the invalid operations (:508-573) | agrees: a quiet NaN propagates (its sign is unspecified, so sub's ffc00000 is allowed) | agrees: NaN and infinite results are not failures (header :18, HELD-SOURCE) |
| 4 | inf = inf fails: equal, not_less_than (2) | differs: succeeds | silent (:467) | differs: inf = inf | not readable (as 2) |
| 5 | floating_point_to_integer(-2^31) fails (1) | differs: 80000000 | differs (INFERENCE): fails only "If an overflow occurs" (:588), and -2^31 is a 32-bit integer | differs: in range | not readable: `_IfOverflow` / `_FloatingPointToInteger` are not in `vpim.tar.Z` |

So FINDING 3 is a difference from an OURS choice in pimm.py, not from a
contract. The held words agree with IEEE, the manual and VPIM there.
FINDINGs 1, 2, 4 and 5 differ from IEEE as well as from pimm.py. A NaN
operand is OURS in every case: no case here makes one (inf - inf, 0 * inf,
0 / 0 and inf / inf fail on both sides).

1. **Ties round away from zero, not to nearest even.** 12 cases:
   - int-to-float 16777217 gives 4b800001, -16777217 gives cb800001, and
     16777221 gives 4b800003;
   - add 1 + 2^-24 gives 3f800001, and -16777218 + 1 gives cb800001;
   - sub 16777218 - 1 gives 4b800001.
   The guards and the bodies alike. The held words are the pack at 369b
   `YR <- #wide` (half an ulp) and 369c `XR <- XR + YR`, then a truncating
   shift. No sticky bit and no even test is read.
2. **A NaN operand fails every compare, not_equal included.** 3 cases
   (the other compares fail on a NaN in pimm.py too, so they are equal).
   The class dispatch 3666-3671 sends an exponent of `ff` to the class
   exits 35fa-35ff. Those load XR := R11 and go to 36a7 / 36a8
   (R04 := R11, end), which is the fail.
3. **+ - * / propagate a NaN operand instead of failing.** 8 cases.
   Add (NaN, 1) runs 3672 / 3673 / 3677 and then 36ca: `MDR1 <- W18`
   (the NaN operand), and 37cc / 37cd write it as FLTo with
   R04 := pc + 3. sub (1, NaN) gives ffc00000, the sign flipped.
4. **Two infinities are not equal.** equal(inf, inf) and
   not_less_than(inf, inf) fail. 3671 takes the two-`ff` class to 35f9,
   which compares the mantissas (35fd `alu <- XR - YR`). 35ff then takes
   the class fail, 36a7.
5. **floating_point_to_integer(-2^31) fails.** The range check is
   symmetric: 363a `YR <- #wide`, 363b `MDR1 <- MAR2 - YR`, and 363c, a
   CNDF 1 carry test on the exponent. So exponent 9e fails for either
   sign.

**HELD-derived side effects (equal, not FINDINGs).** `float.py` models the
side effects no contract states from the held words, so the 407 equal
cases include them:

- **R03 (rassy's lc).** add / sub leave the alignment distance in R03
  (`lc_align`). multiply / divide leave {INTo, 0} after their mantissa
  loops, 3763-376f and 37b0-37bf (`lc_muldiv`). The loops do not run for
  a zero or infinite operand, nor for a multiply of two subnormals. The
  bodies' 0d88 / 0d89 detours load R03 with the operand's position
  (2 / 3) first.
- **23:6E F8 writes NewX before it fails.** 58e1 `W11 <- MDR1` writes
  A[z] := X before the tag test. Against pimm.py (it writes nothing),
  not a contract FINDING, as `family_h.md` FINDING 3: pimf follows the
  held words, so the case is equal and not among the 26.
- **23:6E F4-F7 fail to R11 + 1** (58e0 -> 5a2b / 5a2c).

### Decisions (word-scoped, inert in pu.py; synth_float's FAMF_* fills them)

Each decision is INFERENCE, read from rassy's listing and
mekbn's printer, and each has an injection. Four sets are new in pu.py
and empty by default:

- `LOAD_JR_WORDS`: EM3 f is load_jr, JR := the target.
- `JR_PLUS_N_WORDS`: EM3 c is base(goto(N), jr), going to JR + (target >> 4).
- `MCF_LC_ALF_WORDS`: MCF EM1 11 is `-- lc` plus set_alf.
- `ALF_CARRY_WORDS`: alf_carry is a + b >= 2^32.

The family's word lists in `synth_float.py`:

- SPECIAL_DST 364b / 3662 (jr := the previous word's ALU) and 3600
  (WRBF);
- MULTIWAY 364d / 3601 / 3664, which jump to 35dc | F;
- LOAD_JR (7 words), JR_PLUS_N (8 words);
- SHIFT (24 words), PRIOR 3634 / 37d7 / 37da / 37de;
- CND1 (20 words, including 5861), where CNDF 1 is carry;
- J1_CNDF 3602 / 360a / 360f / 361a / 3622;
- END_DROPS_MSTK 37f5;
- the flags exsw01 / exsw02, MCF sub-keys 16 / 17 (rassy's set_ / reset_
  list, cond positions 22 / 23);
- FORMS. floating_point is x (INFERENCE). 23:FD and 23:6E are f_r_r.
  22:CE and 22:CF are x, as calculate_priority_from_minimum, whose
  nano-code is the same (ACF 5, DFF 2, ODPF / OS1F / OS2F / ODSF 0).

### Injections, OBSERVED (`--inject NAME`; every third case, `INJ_STEP`)

| injection | cases changed | kinds |
|---|---|---|
| form_frrr_y (23:FD as y) | 40 | the 4 guard arithmetic kinds |
| form_body_off (22:CF unformed) | 32 | the 4 body arithmetic kinds |
| multiway_off | 96 | 12: arithmetic (guards and bodies) and the 4 compares |
| load_jr_off | 100 | the same 12 |
| jr_plus_n_off | 100 | the same 12 |
| shift_off | 122 | 16: everything but the type tests and 23:6E |
| prior_plus1 | 24 | 8: sub, mul, div and int-to-float, guards and bodies |
| cnd1_off | 118 | 23, including all of 23:6E |
| alf_carry_off | 14 | floating_point_multiply, b_floating_point_multiply |
| j1_cndf_off | 2 | less_than, not_equal |
| end_drops_off | 2 | floating_point_divide, floating_point_subtract |
| exsw_flags_off | 54 | add / sub / div, guards and bodies |
| model_round_zero (pimf rounds toward zero) | 20 | add / sub / div and int-to-float, guards and bodies (2026-12-07; 13 before, when int-to-float did not take the injection) |
| model_lc_off (pimf leaves R03) | 60 | the 8 arithmetic kinds |

Each injection changed only the kinds whose words it names. None was
silent.

### Labels

- **HELD.** The words run (493).
- **HELD-derived.** `lc_align`, `lc_muldiv`, the bodies' R03 := 2 / 3,
  F8's NewX write, and the 23:6E F4-F7 fail exit R04 := R11 + 1 (58e0 ->
  5a2b / 5a2c).
- **INFERENCE.** Every pu.py rule set above, and the FORMS.
- **OURS.**
  - The pre-states: the operand values, the string at e0400100, and
    e0400110 / e0400111 = 1.0 / 2.0 behind the REFo registers.
  - R03 planted {INTo, 5}, so that the mul / div loops' R03 shows.
  - W = 3, the output register.
- **SECONDARY.** VPIM's `klb_guard_blt_floating_point` (FPU registers
  holding doubles). It is not used as the contract; it is an oracle column
  in the FINDINGs table.

### Left (family F)

- The extended float itself: 23:6E on an extended operand, 23:6F, and
  22:BC-BF. It is not modelled (`docs/float.md`); only the fail arms on
  non-extended operands are run.
- The body exceptions and suspensions. They include the -2^31 STOP at
  1927 and a REF operand's detour through 0d88 / 0d89 into the
  suspension.
- floating_point on a REFo (the dereference).
- (Done 2026-12-07: pimm.py follows the held words on FINDINGs 1-5,
  owner "Match the firmware".)
- Compares on mixed-sign infinities were probed 2026-12-07 (not pinned
  cases): they do NOT all fail. inf against -inf compares in IEEE's
  order; only two infinities of one sign fail (the sign decides first).
  The prediction above, from FINDING 4's mechanism, was wrong.
