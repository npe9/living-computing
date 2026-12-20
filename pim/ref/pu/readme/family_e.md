# F3 family (E): the code and module built-ins, SYNTHETIC (2026-12-06)

`docs/pu_fast_plan.md` F3, family (E): the code and module built-ins.
The harness is `ref/pu/synth_code.py`; its header has the method (family
(A)'s, in a file of its own, as family (D)'s `synth_scsi.py`). The model's
routines are in `ref/pimf/code.py`.

## F3 family (E), first milestone

**Every result on this page is SYNTHETIC and MODEL-STARTED.** The boot
meets these kinds only past u3e's 1157 (`tools/boot_census/full_missing.tsv`,
first instruction): `hash_on_constant` 2,445, `new_instruction` 523,134,
`atom` 730,529, `predicate_to_code` 194,525,984. No kind counts as done
until it is re-run at a shape the boot reaches.

Done: `new_instruction` (805,285 instructions in the census),
`hash_on_constant` (18,309), `predicate_to_code` (108), and `atom` (1,019)
for an operand held directly with its MRB off. Left: `new_module` (502),
`apply` (164), `code` (161), `code_to_predicate` (9), `module` (4), and
`atom`'s other rows.

### Measured (`python3 ref/pu/synth_code.py`)

4 kinds, 123 SYNTHETIC cases: 87 equal, 17 class-equal, 5 FINDINGs
(unequal or class-unequal, below), 14 not modelled or STOP (the held exits
pinned as OBSERVED). 136 distinct held words, 106 of them run by no pinned
run (check_pu, u2_append, u3_goals, u3e_ipl):
0d89, 0d92, 0d9c, 0da2, 0dc2, 0dd2, 0dd9-0dda, 0de0-0de1, 0de3, 1920,
19bd-19c8, 1ae4-1af7, 1b03-1b05, 1b27-1b28, 1b2b, 1eaa-1eb2, 1f2b, 1f2d-1f2e,
2430-2433, 2435, 2437, 2439, 243b-243d, 2471-247a, 248d-2491, 2494-2495,
24ab-24ad, 3abe-3ac0, 3ac9, 4c57-4c58, 4d80-4d81, 6c22, 6c3e, 6c7d-6c80.

| kind | cases | equal | class-equal | FINDING | not modelled / STOP | held words |
|---|---|---|---|---|---|---|
| new_instruction | 40 | 28 | 10 | 0 | 2 | 50 |
| hash_on_constant | 35 | 26 | 0 | 3 | 6 | 32 |
| atom | 15 | 11 | 0 | 0 | 4 | 4 |
| predicate_to_code | 33 | 22 | 7 | 2 | 2 | 88 |

"Class-equal" is family (D)'s: pimf raises `Unreached` naming the exit
class (exception illegal / range, suspend), and the held words leave by
that class. The held class is read from the trace. 1920 entered is an
exception, with code W10. Here it is 1920, not family (D)'s 1924: 1f2e
and 1b2b jump to 1920. Codes 1-3 (the operand's position) are illegal
input, and 8 is range (INFERENCE, VPIM's `_ILLEGAL_INPUT_EXCP` /
`_RANGE_OVERFLOW_EXCP`). 4d70-4d8f entered is a suspension.

### new_instruction 1eaa (22:D5)

- **Contract** (HELD-SOURCE, PIMOS; VPIM has no such built-in and the
  manual does not list it): `blt.kl1` 611-613 gives the operand order.
  The machine's `new_instruction(Tag, Value, ^Inst)` has x Tag, y Value
  and z the result. Its callers make the cell {Tag, Value}: `loader.kl1`
  254-331, `kbn.kl1` 364-420 and `decoder.kl1` 325 (tag_and_value's
  inverse).
- **The held routine.** 0d87 / 0d88 dereference x and y (R03 := 1, then
  2). 1eac puts Tag in MDR1, and Value in W12 and YR (ADF 2). Then:
  - 1ead: MDR2 := value_to_tag(MDR1). Its CNDF 8 sends a non-INTo Tag to
    1eb1 (code 1).
  - 1eae: a non-INTo Value goes to 1eb2 (code 2).
  - 1eaf: A[z] := {MDR2's tag, YR}, and the routine ends if the Tag is
    under 100h. Otherwise 1eb0 puts A[z] back and goes to 1f2b (code 8).
- **Cases**: every tag class from 0 to ff (0-3 the atomic tags, 4 and 6
  the pointer tags, 10 and 1f, 20-26 the instruction tags, 3f-ff), Values
  0 / ffffffff / 80000000 / 12345678, a REFo and a REFx operand, z aliased
  to x or to y, x = y, registers 0-2. Then the exceptions: Tag 100,
  ffffffff, 12345; Tag or Value not an integer; the double fault, where
  Tag is checked first and Value before the range. The last cases are an
  unbound Tag or Value (suspend).
- **Not modelled (OBSERVED, held only)**: an INTx Tag or Value held
  directly gives `exception illegal` on the held words. 0d87 / 0d88 take
  their MRB-on arm 0d92 (MCF EM1 04), and 1ead's CNDF 8 tests the 6-bit
  tag with its MRB, so INTx is not INTo. The MRB-on arm's MCF operation
  is not decided, so this is NOT a FINDING. pimf raises `Unreached`.

### hash_on_constant 2437 (23:2D)

- **Contract** (HELD-SOURCE): VPIM `klb_index.psl.c` `klb_hash_on_atom` /
  `klb_hash_on_integer` (316-420). The precondition is "Reg is
  dereferenced and its type decided", an ATOM or an INT only.
  `str_code.psl.c` `s_GetAddressHashOnValue` (836-960) gives the rest:
  - the slot is value & mask;
  - the collision list is searched comparing VALUES;
  - a hit jumps to the entry's offset, and a miss goes on.
- The layout is PIMOS's: `klb_opr.kl1` 484-498 and `kbn.kl1` 295-340.
  - The instruction cell is {23:2D, op | reg << 16 | mask}.
  - The else cell is next: miss = pc + 3 + it, sx16.
  - mask + 1 slots follow. An empty slot is {ATOM, 0}; otherwise
    {INT, count << 16 | the pairs' offset from the slot}.
  - A pair is {key, {INT, off}}; a hit goes to the pair's second cell
    + 1 + off.
  - pimm.py's `i_hash_on_constant` reads the same layout.
- **Cases**:
  - a hit at each collision position;
  - a miss after walking the list, and a miss on an empty slot;
  - an INT key in an ATOM table, which VPIM's value compare finds;
  - masks 0, 3 and f, a negative pair offset, a negative else offset;
  - registers b and 0;
  - R03 preset to 55 for the loop count's exits.
- **R03** is a side effect that no contract names. pimf models it so:
  - at a hit at pair k of n, n - 2 - k, 0 at the last pair (as
    switch_on_constant's lc, HELD at u3e 351 / 356 / 942);
  - after a walk, 0;
  - on an empty slot, the slot's word >> 16 with its tag, i.e. {ATOM, 0}.
    2473 loads R03 from the slot before the test (OURS, read from the
    held word).
- **Not modelled (OBSERVED, held only)**: a REFo, a REFx, a chain of two
  and an unbound variable all leave at pc + 34, one cell short of the
  else label. The S stage of `x_tdar` does not dereference here (the open
  REF question of `switch_on_constant`, `setup.py` X_TDAR_MAR2). A
  LISTo / VECTo leaves at the else label. All of these are outside VPIM's
  precondition.

### atom 3abe (23:E1)

- **Contract**: the PIMOS manual, e-builtin.tex 37-43. atom(X) succeeds
  for an atom, fails otherwise, and suspends if X is unbound.
- **Cases (equal)**: an ATOMo held directly (on, one word, 3abe) and nine
  other MRB-off tags held directly (INTo, LISTo, VECTo, STRGo, COD). These
  fail through 3abf-3ac0, R04 := R11. Register 0 is used too.
- **Not modelled (OBSERVED)**: ATOMx, INTx, a REFo to an atom and an
  unbound REF. Each leaves by the fail exit (pc + 6, R11) on the held
  words, which contradicts the manual for ATOMx, the REF and the unbound
  variable. The cause is the S-stage form, not the firmware. The form
  borrowed from `integer` (`s_tag`) dispatches `start | row << 2`, but
  the entries 3abe / 3ac1 / 3ac4 are packed three apart. 3abe has bits
  2-4 set, so every row lands on 3abe. The same form sends integer's
  INTx to 3ac5, inside the next guard. The S stage's dispatch for these
  three entries is **not decided**, so none of these is a FINDING.

### predicate_to_code 1ae4 (22:F3, two cells)

- **Contract**: the PIMOS manual, e-builtin.tex 1289-1302.
  - Module, Name and Arity give the module's code.
  - A missing predicate gives a 3-vector {Module, Name, Arity}.
  - It is an exception if Module is not a module, Name not an atom, or
    Arity not a non-negative integer. It suspends on an unbound operand.
- The key is pimm.py's and the loader's: arity << 24 | (atom + arity),
  an ATOM cell (`kbnatom.kl1`). The walk is the external call's, 4c4c-4c5b
  (pimf `module_entry`, HELD 32).
- **Cases**:
  - nine predicates found in three of the boot's own modules (e00007a6,
    e0000001, e0000e4d); w4 = 0, 7 and 1f;
  - no such predicate: wrong arity, wrong name, an empty slot, arity ff,
    100 and 7fffffff;
  - REF operands;
  - the exceptions and suspensions.
- **Held routine**: 1ae4-1aef finds the code (A[w4] := {COD, code},
  R04 := pc + 2). 1af0-1af7 makes the vector off f3p (VECT3o, R03 := 5).
  Exceptions go through 1b27 / 1b28 / 1b2b, codes 1, 2 and 3.
- **R03 after a hit** is the walk's count, n - 2 - k, 0 at the last pair,
  as hash_on_constant's. `pimf.module_entry` gives n - 1 - k, which is
  the same at the last pair, its one HELD sample (u3e 32). The two differ
  by one before it (`model_p2c_r03_entry`: 2 cases). `module_entry`
  (execute_external) is not changed here. It is open, to check where an
  external call finds its key before the last pair.
- **STOP (OBSERVED)**: a REFo to the module STOPs at 0dc3 (ADF 3, not
  decided). An unbound Arity STOPs at 0de2 (JMPF 1 multiway, the low-bit
  source unknown).

### Decisions (word-scoped, in synth_code.py; inert in pu.py)

| decision | words | label | injection | OBSERVED |
|---|---|---|---|---|
| FORMS new_instruction (None, None) = new_atom / new_vector's nano-code; hash_on_constant ('x_tdar', None) = switch_on_constant's; atom ('s_tag', 'x') = integer's; predicate_to_code (None, None) = new_atom's | - | INFERENCE (identical nano-code but EMO2 / MAF) | `synth_code_forms_off` | 123 cases, all four kinds (STOP: no set-up form) |
| ALF 2 EM2 10 value_to_tag: tag := AS1 value & ff | 1ead | name HELD-SOURCE (rassy); width INFERENCE | `synth_code_v2t_off` | 38 cases, new_instruction (STOP 1ead) |
| the width 8 bits, not 6 | 1ead | INFERENCE | `synth_code_v2t_tag6` | 5 cases (Tags 40, 7f, 80, fe, ff) |
| shift_left: arity << 24 for the key | 1aeb | INFERENCE (the key form is the loader's) | `synth_code_p2c_shl_off` | 24 cases, predicate_to_code (STOP 1aeb) |

The value half of value_to_tag's result is NOT discriminated. 1eaf
takes the value from YR, so the value 1ead writes is never read.

pimf model injections (`ref/pimf/code.py`):

| injection | what | OBSERVED |
|---|---|---|
| `model_newinst_swap` | x is Value and y Tag (blt.kl1's order misread) | 30 cases, new_instruction |
| `model_newinst_tag6` | the tag masked to 6 bits | 5 cases, new_instruction |
| `model_r03_pos_off` | R03 not set by the dereference | 28 cases, new_instruction |
| `model_hash_compare_tag` | the key's tag compared too (pimm.py's compare) | 4 cases, hash_on_constant |
| `model_hash_miss_pc2` | the else cell read relative to pc + 2 | 14 cases, hash_on_constant |
| `model_hash_r03_off` | R03 left alone | 13 cases, hash_on_constant |
| `model_atom_fail_plus1` | the fail exit R11 + 1 (the END_WORD_R04 form) | 7 cases, atom |
| `model_p2c_key_no_plus` | the key without + arity | 16 cases, predicate_to_code |
| `model_p2c_no_sign_check` | a negative Arity not an exception | 2 cases, predicate_to_code |
| `model_p2c_r03_entry` | R03 = module_entry's n - 1 - k | 2 cases, predicate_to_code |

`--suite` (in `run_tests.sh`) asserts the counts, the FINDINGs, the
OBSERVED exits, the held-word count and the 14 injections. An injection
counts a case as changed when its result, its detail or its held
observation changes. `tools/inject_rediff.sh` does not run these
injections, as for synth_check and synth_scsi.

### FINDINGs

Pinned in `FINDINGS`.

- **hash_on_constant writes A[x] back with its MRB off** (cases 26-28:
  ATOMx 5, INTx 3, ATOMx 1). The word is 2430, `MDR2, opd9 <- MDR1
  em2_20` (ALF 3 EM2 20, `mrb_off`). switch_on_constant's 2420 is the
  same word, not run at u3e on an MRB-on key. Neither VPIM's
  `klb_hash_on_atom` / `_integer` nor pimm.py writes a register. The hit
  or miss itself agrees with VPIM: the value compare finds the key.
- **predicate_to_code takes a negative Arity** (cases 28-29: -1 and
  ffffff00). The held words make the 3-vector {Module, Name, Arity}
  (1af0-1af7). The manual says that an Arity "anything other than a
  non-negative integer" is an exception. This is a FINDING candidate, not
  a firm one: 1ae7-1aea test only the three tags. 1aea's conditional
  JMPF 1 (CNDF 3, the sign of XR + MDR1, EM 1b0b) is not taken on either
  case under pu's reading, and that reading is INFERENCE.
- **Against pimm.py** (OURS, left alone by decision 4):
  - `i_new_instruction` refuses the Tags 4-1f, the pointer and
    descriptor tags. The held words make the cell for every Tag 0-ff and
    give code 8 only from 100.
  - `i_hash_on_constant` compares the key's tag. The held words compare
    the value alone, so an INT key in an ATOM table hits, as in VPIM.

### Left (family E)

- `new_module` 1eb3: the in-place arm (1ec2-1ec7, MRB off: the vector
  becomes {CDESC, ..} and the result {MOD, ..}), the copy (0b40) and the
  check 1ed4 (call 6c22 on a bad size).
- `apply` 1aa6: builds a goal record and enqueues it (4d1a), which needs
  priority and goal-stack state.
- `code_to_predicate` 1b09: STOP 1b0a, the ALU constant with EM1 and EM2
  both in use.
- `code` 3aca and `module` 3ac7: the guards that read the code's head /
  the module's descriptor (3acb-3acd, 3ac8). The `s_tag` form STOPs:
  3acc and 3ac8 read memory that was never written, and a COD operand of
  `module` raises the S-stage multiway set-up.
- The S stage's dispatch for the guard entries 3abe / 3ac1 / 3ac4 (atom,
  integer, list), so that atom's MRB-on, REF and unbound rows can run.
- hash_on_constant on a REF (X_TDAR_MAR2's open question) and on an
  MRB-on key with a contract.
- The R03 of `module_entry` before the last pair.
- Re-run every kind at a shape the boot reaches.

## Answered by F4's thirty-third milestone (2026-12-19)

- hash_on_constant through a REF: the S stage dereferences (X_TDAR_DEREF,
  as switch_on_constant; OBSERVED on ipl:boot/0, INFERENCE as a reading).
  Cases 30 and 32 are equal, 29 differs only in R19 (STALE in this suite).
- `code` and `module` on an operand of another tag start at the entry
  (f4_count S_OTHER_AT_ENTRY).
- predicate_to_code case 20 (a MOD through a REFo): the held row 0dc3 keeps
  the REFo's cell; pimf freed it until `bo_refo_code_off`'s rule.
