# F3 family (G): data, unify and wait, SYNTHETIC (2026-12-06)

`docs/pu_fast_plan.md` F3, family (G): the kinds with no family before
(the census counts are `tools/boot_census/full_missing.tsv`'s). The
harness is `ref/pu/synth_data.py`, and its header has the method (family
(A)'s `synth_check.py` method, in a file of its own). The model's routines
are in `ref/pimf/data.py`.

## F3 family (G), first milestone

**Every result on this page is SYNTHETIC and MODEL-STARTED.** The boot
first meets these kinds after u3e's 1157 (`get_integer` 1382, `read_atom`
1483, `tag_and_value` 523,141, `mark_element` 523,168), so
`routine_check` cannot sample them. No kind counts as done until it is
re-run at a shape the boot reaches. Their census operand shapes were NOT
measured: `form_shapes.tsv` covers only the kinds with a form, and the
full census re-run takes hours; the cases below take their shapes from
the contracts and the compiler's uses.

**The pre-states.** synth_check's bases (u3e step 67, `less_than`, for
a guard; 455, `b_add`, for a body). The instruction cell becomes the
kind's opcode and the case's low 24 bits; the second cell, the argument
registers, R02 and cells planted at e0400100 are the case's (OURS).

**The contracts.** VPIM's KL1-B is not PIM/m's: it reads structures by
offset (`klb_read*`, `klb_test_*`), and of these four only
`kblt_tag_and_value` has a VPIM routine of the same name. So:
- `tag_and_value` (23:76 function 4, the decode table's
  `register_tag_and_value`; the opcode also carries export_entry ..
  word): VPIM `klb_pimos.psl.c` `kblt_tag_and_value` 52-71. R1 copied, not
  dereferenced; R2 := {INT, its tag}, R3 := {INT, its value}, MRB off, R2
  first.
- `get_integer` (23:B9 r_c16): VPIM `klb_unify_bound.psl.c`
  `klb_unify_integer` 96-114 -> `i_KlbUnifyBound` 192-216. Dereferenced;
  unbound: := {INT, c16} with the MRB off (`s_TurnMRBoffIfAtomic`); an
  equal integer: nothing; otherwise the active unification fails (not
  modelled).
- `read_atom` (23:B3 atom_no_length): `pimm.py` `i_read_atom` (OURS; as
  VPIM's `klb_read_wait` then `klb_test_atom`, INFERENCE). The element at
  R02, dereferenced, must be the atom in the low 24 bits, MRB ignored:
  R02 + 1. Unbound: noted, to the alternative. Otherwise the guard
  fails.
- `mark_element` (23:1C r_r): PDSS `emulate.c` `KL1B_MARK_ELEMENT`
  2629-2635: the element of A[x] at A[y], its MRB set on, nothing
  dereferenced. VPIM deleted `klb_mark_element` (`klb_mark.psl.c`,
  90.02.14). A list's two cells are read as a vector of two (pimm.py;
  PIMOS's compiler `body.kl1` 437-460, INFERENCE).

`unify_step` (6,501 in the census) is not a firmware kind. The decode
table has no 22:01 (`set_atom[01]` is 23:01), and pimm.py line 384 adds it
as its own stub (`asm/pimm_stubs.py`, OURS). The firmware does the
structure unification in micro-subroutines (0c60 and on). This is a
documented negative: there are no cases.

### Measured (`python3 ref/pu/synth_data.py`)

4 kinds, 60 SYNTHETIC cases, **41 equal**, 13 unequal (12 FINDING, 1
OPEN), 6 UNREACHED or STOP. 84 distinct held words run, 69 of them run by no pinned run and no other family before (`--new-words tag_and_value get_integer read_atom mark_element`, against check_pu, u2_append, u3_goals, u3e_ipl, synth_check and synth_scsi; synth_code since the rebase onto 6624f8da, synth_shoen since b21c5867).
The new words: 0c04-0c05, 0c16-0c17, 0c30, 0d42, 186c, 1870-1873, 18dd-18e0,
1945, 3040, 3044-3045, 304a-304f, 3054-3055, 30a9-30ab, 30ad-30ae, 30b3,
3402, 3405, 3416-3417, 3432, 3434, 3438-343c, 343f, 3496-3497, 349a-349b,
349e-349f, 3840-3841, 3844-3845, 3850-3852, 3854-3855, 3858-385a, 3a35, 3e00,
3e04-3e05, 3e0b, 3e10.

| kind | cases | equal | unequal | UNREACHED / STOP | held words |
|---|---|---|---|---|---|
| tag_and_value | 14 | 14 | 0 | 0 | 9 |
| get_integer | 15 | 9 | 2 FINDING | 4 | 24 |
| read_atom | 12 | 10 | 1 OPEN | 1 | 25 |
| mark_element | 19 | 8 | 10 FINDING | 1 | 26 |

The cases:
- `tag_and_value`: INTo 5 and -1; ATOMo / ATOMx; LISTo / LISTx;
  REFo / REFx (not followed); STRGo; a code word; z = y; w4 = y and
  w4 = z (the value last, as VPIM); a guard base.
- `get_integer`: through a REFo to an unbound cell with c16 5, 0, -5,
  7fff and 8000 (sign extended); through a REFx; through two pointers
  (REFo REFo and REFo REFx); INTo 5 and 6, ATOMo 5, ATOMx 5 and INTx 5
  held directly; a REFo to INTo 5; a guard base.
- `read_atom`: the element ATOMo / ATOMx (the atom), another atom, an
  integer of the atom's number, a REFo or REFx to an unbound cell, a REFo
  to ATOMo / ATOMx / another atom, a list, atom ffffff, a body base.
- `mark_element`: a 3-vector of {INTo, ATOMo, LISTo} (VECT3o and VECT3x);
  a long vector of 8 integers; a list's car and cdr (LISTo, LISTx); a
  4-vector of pointers (REFo, LISTo, VECT3o, STRGo); a 2-vector of
  {ATOMx, INTx}; a REF operand; a guard base.

### Decisions (each INFERENCE, kind- or word-scoped, each with an injection)

All of them are applied by `synth_data.apply_famg()` only. pu.py gains
two empty, word-scoped sets that the harness fills (`TTV_STAMP_WORDS`,
`DEREF_SETUP_WORDS`). setup.py is not edited. The pinned runs and the
lockstep sweep see none of this (plan F5 moves it).

| decision | words / kind | label | injection | OBSERVED |
|---|---|---|---|---|
| FORMS `tag_and_value` = ('y', None): MDR1 := A[y] as it stands (nano-code ACF 5, ODPF 0, no immediate) | register_tag_and_value | OURS (pimm.py, VPIM's R1) | `synth_tav_form_off` | 14 cases STOP |
| DSTF e jr := the previous word's ALU result (1870 YR := IR's x, the function; 1871 alu := YR) | 1872 | INFERENCE, as 1da2 | `synth_tav_jr_off` | 14 cases |
| base(goto(jr), 1868): the function table 1868-186f, function 4 -> 186c -> 18dd | 1873 | INFERENCE, as 1da3 (rassy form) | `synth_tav_multiway_off` | 14 cases |
| tag_to_value honours TGIF 2 (the result tagged INTo, `pu.TTV_STAMP_WORDS`) | 18dd | INFERENCE | `synth_tav_stamp_off` | 10 cases (the tag word's tag kept) |
| FORMS `get_integer` = ('s_tag', 'x'), MDR2 := sx16(c16) (`S_CONST`) | get_integer | OURS (get_bound_value's form; nano-code ODPF 4, immediate UNDF) | `synth_gi_form_off` | 15 cases STOP |
| the ODPF 4 match side takes S_CHAIN_MATCH's rows: an MRB-on path to the unbound cell -> row 1 (3844 writes {INTx, c16}) | get_integer | INFERENCE (rows 1 of get_atom 3804, get_nil 3824, get_integer 3844 all write the MRB-on constant) | `synth_gi_match_rows_off` | 2 cases (the two FINDINGs) |
| another tag held directly: S_OTHER_ROW 4 (MRB off), S_DIRECT_MRB_ROW 5 (MRB on) | get_integer | INFERENCE, the ODPF 6 rows | `synth_gi_direct_rows_off` / `synth_gi_direct_row5` | 5 / 3 cases |
| FORMS `read_atom` = 'sp_ir': MAR2 := R02's address, MDR2 := the instruction word (3434 extracts /24), MDR1 / MAR1 STALE | read_atom | INFERENCE (OS1F 5; 3434 reads [MAR2]); the whole word vs its low 24 bits NOT discriminated | `synth_ra_form_off` | 12 cases STOP |
| CNDF 7 EM1 2f in the 'end ?' word 3439 is the dereference set-up (`pu.DEREF_SETUP_WORDS`, as 2d), every row run: tag == EM2 3492, other 3496, REFo 349a, REFx 349e | 3439 | INFERENCE (pu.py's DEREF_SETUP note: 343a after 2f, read, not run) | `synth_ra_deref_off` | 7 cases STOP 343a |
| FORMS `mark_element` = ('s_odpf0', 'x'), and MDR2 := A[y] | mark_element | INFERENCE (put_marked_value's ODPF 0 start; OS1F 3 as get_bound_value's r[y]) | `synth_me_form_off` / `synth_me_mdr2_off` | 18 / 18 cases |
| the other row (entry \| 4, 30ad) gets A[x]'s pointer in MAR1 AND MAR2 | mark_element | INFERENCE | `synth_me_ptr_mar1_only` / `synth_me_ptr_mar2_only` | 2 (the long vector) / 13 (the short ones) |
| LISTx (the immediate's MRB-on twin) takes the other row | mark_element | INFERENCE; the own row NOT tried | `synth_me_twin_off` | 1 case STOP |

### The model (`ref/pimf/data.py`)

pimf follows the contracts above. The side effects that only the held
words show are modelled with the label OBSERVED (held only), each with an
injection:

| injection | what | OBSERVED |
|---|---|---|
| `model_tav_deref` | A[y] dereferenced (pimm.py) | 2 cases (REFo, REFx) |
| `model_tav_tag_mrb_off` | the tag returned with its MRB off | 5 cases |
| `model_gi_mrb_reg` | PDSS's MRB (the register's) | 2 cases (the FINDINGs become equal) |
| `model_gi_no_free` | a REFo to the equal integer not freed (OBSERVED: its cell onto R19 with the REFo's tag, as switch_on_non_integer) | 1 case |
| `model_ra_sp_fail_kept` | R02 kept on the fail and the suspension (OBSERVED: R02 + 1 on every exit, the fail rows read [MAR2++]) | 5 cases |
| `model_ra_no_collect` | the element reached through one REFo not collected (OBSERVED: the element cell := the value, the atom ATOMo where it matched; the REFo's cell onto R19 with R19's tag where the value's MRB is off, as read_variable's READ_DEREF) | 3 cases |
| `model_me_off` | nothing marked | 16 cases |

### FINDINGs and OPEN (`KNOWN_UNEQUAL`, the suite asserts exactly this set)

- **mark_element, 10 cases: the firmware does not mark an atomic
  element, and turns an MRB-on one off.** 3df6 is case_tag_setup mdr1 2
  (TGT column 5) on the element. Its multiway 3df7 -> 3e00 sends INTo /
  ATOMo to 3e02 (a bare return: the word written back as read) and ATOMx
  / INTx to 3e04 / 3e05 ({INTo, ..}, {ATOMo, ..}). The pointers go to
  REFx, LISTx, VECTnx and STRGx (3e00, 3e08-3e10). PDSS's SetMrbof sets the
  MRB on every element. VPIM's `s_TurnMRBoffIfAtomic` policy matches
  the held words. Held words: 30a9-30ab, 30ad-30ae, 3040-3055, 3df6-3df7,
  3e00-3e10.
- **get_integer, 2 cases: a variable reached through an MRB-on pointer
  (REFx, or REFo then REFx) is bound to {INTx, c16}.** Row 1, 3844-3845.
  PDSS agrees (`SetAll(var, INT, inte, Mrbof(reg))`, its dereference
  marking the register). VPIM gives INTo (`s_TurnMRBoffIfAtomic`). This
  FINDING rests on the row reading above (`synth_gi_match_rows_off` makes
  both equal).
- **OPEN, read_atom, 1 case: an integer element whose value is the
  atom's number passes.** 3438's `alu := MDR1 - YR` with CNDF 5 (zero,
  `pu._cnd5`, on the values) and 3439's conditional end let it through.
  The contract fails it. Either the firmware does too, or CNDF 5 there
  also compares the tags. Not decided: no held word separates the two.

### UNREACHED and STOP (`NOT_EQUAL`, OBSERVED)

- get_integer on INTo 6 (held STOP 1946, CNDF 1) and ATOMo 5 (held ends
  at 0c16): the unification fails, which pimf does not model. On ATOMx 5
  and INTx 5 (row 5) the held words STOP at 0d65 / 0d64.
- read_atom through a REFo to an unbound cell: held STOP 3412 (select d,
  EM1 1d), pimf notes the suspension.
- mark_element on a REF operand: the held words trap (6c21, the table's
  REF row), and pimf raises (PDSS does not dereference).

### Labels

- INFERENCE: every row of the decisions table above.
- OURS: the pre-states (synth_check's bases), the planted cells and
  registers, the forms' operand choices marked OURS, and read_atom's
  contract (pimm.py's).
- OBSERVED (held only): get_integer's collection of the REFo, read_atom's
  R02 + 1 and its collection, the held ends of the UNREACHED cases.
- NOT discriminated: read_atom's MDR2 (the whole word against its low
  24 bits); mark_element's LISTx own row; get_integer's chain rows 2 / 3
  (COL, 0cf1: no case has an all-white chain of two to an MRB-on end).

### Injections

`--suite` (in `run_tests.sh`) runs all 22 injections on every case. It
asserts how many cases change in result or detail, and which kinds. Every
injection changes at least one case, and only cases of its own kind.

## F3 family (G), second milestone: the waits and the short ones

Kinds: `wait_list`, `wait_vector_0`, `wait_vector`, `wait_constant`,
`get_constant`, `jump`, `diff`. Contracts (header of `ref/pimf/data.py`):
pimm.py's `i_*` for the waits; VPIM `klb_is_list` / `klb_is_vector` /
`klb_test_vect_size` (klb_index.psl.c 117, 134, 297) for the type and
size tests; VPIM `i_KlbUnifyBound` for `get_constant`; VPIM `klb_jump`
(klb_control.psl.c 680) and PDSS KL1B_JUMP for `jump`; the PIMOS manual
(e-builtin.tex 114-143), KLIC `gblt_diff` and PDSS KL1B_G_DIFF for `diff`.
The long vector's planted layout now follows family (B)'s (header ->
body at +3, the size at +1 and +2); the first milestone's counts and
sets did not move.

| kind | cases | equal | unequal | UNREACHED / STOP | held words |
|---|---|---|---|---|---|
| wait_list | 9 | 9 | 0 | 0 | 23 |
| wait_vector_0 | 6 | 6 | 0 | 0 | 15 |
| wait_vector | 7 | 7 | 0 | 0 | 25 |
| wait_constant | 9 | 7 | 1 OPEN | 1 | 29 |
| get_constant | 6 | 3 | 1 FINDING, 1 OPEN | 1 | 16 |
| jump | 6 | 6 | 0 | 0 | 1 |
| diff | 11 | 8 | 1 OPEN | 2 | 29 |

Both milestones together: 11 kinds, 114 cases, 87 equal, 176 distinct
held words run, 147 of them run by no pinned run and no other family (`--new-words`, against the same set as above; the second milestone adds 78). Both re-measured after the rebases onto 552f66a4 (families (A), (B) fourth and (D) third milestones in) 6624f8da (family (E) first milestone in, synth_code added to `OTHER_RUNS`) 6107fba6 (family (A) extended and bignum in) and b21c5867 (families (H) and (C) in, synth_shoen added to `OTHER_RUNS`): unchanged. `--new-words` runs each other run in its own process and counts every word it evaluates, as `pu_coverage.py`.

Decisions (each a FORMS entry, kind-scoped; injection `synth_<k>_form_off`
moves every case of its kind: `synth_wl_form_off`, `synth_wv0_form_off`,
`synth_wv_form_off`, `synth_wc_form_off`, `synth_gc_form_off`,
`synth_jump_form_off`, `synth_diff_form_off`, OBSERVED 9 / 6 / 7 / 9 / 6 / 6 / 11):

| kind | form | label |
|---|---|---|
| wait_list, wait_vector_0, wait_vector | ('s_tag', 'x') | INFERENCE: the S-stage tag test on A[x] (nano-code ODPF 6, the type's immediate) |
| wait_constant | ('s_tag', 'x') | INFERENCE: wait's nano-code (ODPF 6, immediate INTo) |
| get_constant | ('s_tag', 'x') | INFERENCE: get_nil's nano-code (ODPF 6, immediate UNDF) |
| jump | ('label_mdr2', None) | INFERENCE: ODSF 2, the label pc + 2 + c16 in MDR2; 24bd is `R04 <- MDR2 + 1 \| end` |
| diff | ('x', None) | OURS: MDR1 := A[x] (ODPF 0, DFF 3) |

The model's OBSERVED side effects (held only, each with an injection):

| injection | what | OBSERVED |
|---|---|---|
| `model_wl_no_collect` | wait_list through one REFo to a list: A[x] := the list, the REFo's cell onto R19 with R19's tag (as wait's) | 1 case |
| `model_wv0_keep_mrb` | an MRB-on {} held directly is re-stamped VECT0o in A[x] | 1 case |
| `model_wv_sp_on_fail_off` | wait_vector writes R02 := the body before the size test (3a16), so a size fail leaves it written (3a17) | 1 case |
| `model_wc_keep_mrb` | wait_constant: an MRB-on value held directly is re-stamped off; an ATOMx ends without R04 + 1 (row 5), an INTx with it | 2 cases |
| `model_end_word_r04_off` | the pass of wait_constant / get_constant ends by an end word: R04 := next + 1 (END_WORD_R04's rule); get_constant on C held directly does not | 7 cases |

`jump`'s R04 := label + 1 is written with the tag 00 (MDR2's tag as the
form gives it): the tag is NOT decided, the address is.

FINDING and OPEN (in `KNOWN_UNEQUAL`):
- FINDING `get_constant` 1: an unbound variable reached through a REFx is
  bound to {ATOMx, 3}, the path's MRB kept, as get_integer's FINDING.
  VPIM's s_TurnMRBoffIfAtomic gives ATOMo. Held words: get_constant's
  3860 entry and its row-1 word (`--words`).
- OPEN `wait_constant` 3 and `diff` 3: INTo 3 against the atom 3 passes
  wait_constant, and INTo 5 / ATOMo 5 fails diff. The values compare equal
  and the tags do not enter (CNDF 5 on the values, as read_atom's OPEN).
  The contracts have the tags differ. Either the firmware compares the
  values only, or CNDF 5 compares the tags too: not decided.
- OPEN `get_constant` 5: a constant cell held with the MRB on (ATOMx; OURS,
  the assembler emits it off) is copied with its tag. VPIM turns it off.

UNREACHED / STOP (`NOT_EQUAL`): wait_constant through a REFo to the atom
(held end 3940, not modelled); get_constant ATOMo 4 against 3 (STOP 1946,
CNDF 1, the failure); diff with an unbound second operand (STOP 347e, ADF
3); diff on two terms not atomic (pimf: the CSP's "Illegal DIFF"; STOP
3483).

Left, in the brief's order: `put_vector` (with the form ('c16', None) the
held words STOP at 320c, `shift_left`, and with that and 320d's `prior`
granted at 320d, a select d with EM1 1e: not decided in pu.py, so not
added), `read_eagerly` (2217 words), `unbound` (941 words), `unify_step`
(a documented negative, above).

The suite now runs 34 injections (22 + 12), each changing at least one
case and only cases of its own kinds.
