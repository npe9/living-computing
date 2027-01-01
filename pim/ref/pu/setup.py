"""The D/A/R/S stand-in: what the PU's non-microcoded stages leave in the
E stage's registers before the first microinstruction of a KL1-B
instruction runs (docs/pu_microcode_plan.md; M92 p.428, thesis
pp.125-129).

On the machine these stages are driven by the decode entry's nano-code
(Nakashima Fig. 3-22: ACF address calculation, DFF fetch kind, OS1F/OS2F
set-up sources, ODSF set-up destination, EMO1/EMO2 emits, TDPF the tag
branch set-up; docs/psi_microword.md 3a).  The held entries carry those
bits (asm/psdpim.py reads the table), but only some of their meanings
are decoded.  So:

  NANO_ODPF1 (INFERRED, generic): an entry whose nano-code field at
  Fig. 3-22's ODPF position is 1 pops a free list: the S stage loads the
  head register R(10 | EMO1) into MAR2 when ODSF is 0 and into MAR1 when
  ODSF is 1.  Fitted on set_variable (318b reads [MAR2], EMO1 9, ODSF 0)
  and put_list (31d0 reads [MAR1], EMO1 a, ODSF 1); predicted and met by
  every other ODPF 1 entry run here: put_variable, put_vector_1/2,
  write_variable.  Of the whole table, 14 entries have ODPF 1; read (not
  run), the others fit too: set_list, the *_marked_variable forms (pops
  through the MAR ODSF names), proceed (EMO1 0, ODSF 1: MAR1 := R10, the
  finished goal's record, which 216c-216d push on the R1b list,
  pseudo_pimm_microcode.md section 18), collect_list (EMO1 a, ODSF 2:
  the old R1a head is what 30a8 writes from MDR2, so ODSF 2 would be
  MDR2).  rassy's register-file names (binary_reverse_engineering.md
  section 3: 0 cgp, 9 fvp, 10 flp, 11 fgp, 15 hp) name R10, R19, R1a,
  R1b, R1f as the current goal pointer and the free variable, list and
  goal-record pointers and the heap pointer, as M92 p.427 lists them.
  Only ODSF 0 and 1 are run; any other raises.

  EMO2_TAG (MEASURED, pseudo_pimm_microcode.md section 3): the tag a
  constant operand carries is the entry's tag immediate (EMO2): INTo for
  the *_integer forms, ATOMo for the *_atom forms.

  FORMS (OURS): which operand goes where, per operand form, from
  pimm.py's operand readings (docs/pimm_semantics.md).  The A-stage
  address of a goal argument is R10 + argument number (R10: the goal
  record being built, pseudo_pimm_microcode.md section 18), of a
  structure element R02 (the structure pointer).
"""
import mekbn
import pu as _pu

R_REC, R_SP = 0x10, 0x02


def sx16(v):
    v &= 0xffff
    return v - 0x10000 if v & 0x8000 else v


def sx24(v):
    v &= 0xffffff
    return v - 0x1000000 if v & 0x800000 else v


NANO = {'ACF': (49, 47), 'DFF': (45, 44), 'ODPF': (35, 33), 'OS1F': (32, 30),
        'OS2F': (29, 27), 'ODSF': (26, 25), 'TDPF': (22, 20), 'EMO1': (19, 16),
        'EMO2': (15, 10), 'MAF': (9, 0)}
NANO_ODPF1 = True       # switch for injections
ODSF_MAR = {0: 'MAR2', 1: 'MAR1'}   # NANO_ODPF1's destination (check_pu.py injects a swap)
# U3e fourteenth step (2026-12-03): ODPF 1 with ODSF 2, the head register
# (tag and value) into MDR2 (INFERENCE: ODSF 2 is MDR2 as LABEL_ODSF and
# S_MDR2_OWN read it; collect_list's 30a8 writes [MAR1] := MDR2 and makes
# MAR1 the head).  Injection 'odsf_mdr_off' (empty: ODSF 2 raises again)
ODSF_MDR = {2: 'MDR2'}


def nano(fw, idx):
    """The decode entry as one 56-bit number: first word's low 16 bits,
    second word's tag byte and value (Fig. 3-22 right-aligned on it)."""
    (v1, _), (v2, t2) = fw.entry(idx)
    n = (v1 & 0xffff) << 40 | t2 << 32 | v2
    return {k: n >> lo & ((1 << (hi - lo + 1)) - 1) for k, (hi, lo) in NANO.items()}


def base(name):
    """pimm.py's method name for a decode-table name."""
    if name.startswith('put_vector_N['):
        return 'put_vector_%d' % int(name[13:15], 16)
    return name.split('[')[0]


# operand form: (MDR1 source, MAR1 source)
#   MDR1: 'y' / 'x' register, 'c16' / 'c24' / 'a24' a constant (tag EMO2)
#   MAR1: 'arg_x' R10 + x, 'arg_op' R10 + the opcode's low four bits, 'sp' R02
FORMS = {
    'set_value': ('y', 'arg_x'), 'set_integer': ('c16', 'arg_x'),
    'set_atom': ('a24', 'arg_op'), 'set_nil': (None, 'arg_x'),
    'set_variable': (None, 'arg_x'), 'set_marked_variable': (None, 'arg_x'),
    'write_marked_variable': (None, None), 'put_marked_variable': (None, None),
    'put_value': ('y', None), 'put_integer': ('c16', None), 'put_atom': ('a24', None),
    'put_nil': (None, None), 'put_list': (None, None), 'put_variable': (None, None),
    'put_vector_0': (None, None), 'put_vector_1': (None, None), 'put_vector_2': (None, None),
    'write_value': ('x', 'sp'), 'write_integer': ('c24', 'sp'), 'write_atom': ('a24', 'sp'),
    'write_nil': (None, 'sp'), 'write_variable': (None, None),
    # U2 (2026-11-26): try_me_else's label, an A-stage address
    # calculation (nano-code DFF 1): MDR1 = the label's absolute address,
    # pc + 2 + c16 as pimm.py's i_try_me_else.  OURS (the A stage).
    'try_me_else': ('label', None),
    # read_variable: the structure element's address, R02 (sp), in MAR1,
    # as write_value's; 34a0 reads [MAR1] itself.  OURS, with support
    # (ref/pu/readme/u2.md "U2"): OS1F 6 is source (6), the structure
    # pointer, in the thesis's numbered list of S-stage set-up sources
    # (printed p.128), whose (4) WR fits OS1F 4 in every ODPF 1 entry run;
    # not fitted (read_atom has OS1F 5).  DFF 2's fetch is not used on
    # the path run: 34a0 overwrites MDR1 before anything reads it.
    # EXECUTED in append (read_variable 3 and 4 match pimm.py).
    'read_variable': (None, 'sp'),
    # U3d (2026-11-28): read_variable_without_deref x (entry 345a, the
    # compiled stream program's consumer and producer, cells 28-29): the
    # element's address R02 in MAR1, as read_variable.  OURS (pimm.py's
    # i_read_variable_without_deref: read_variable's data movement), with
    # support: 345a reads R02 and fetches [MAR1] itself, as read_variable's
    # 34a0 does.  Injection 'rvwd_form_arg': MAR1 := R10 + x instead.
    'read_variable_without_deref': (None, 'sp'),
    # F4 fourth milestone (2026-12-08): read_eagerly (entry 1ce2, no
    # operand: the compiler's `alternatively.`, 23:6b000000).  OURS, with
    # support: 1ce2 loads MAR1 from R18 itself (the noted variable, sst)
    # and forms COND := SUSPF (CNDF 7 EM1 14, pu.FLAG_CONDS); 1ce3 is a
    # conditional end taken on COND false (JMPF 1, EM bits 0 and 1,
    # RULES 'j1_bit0_false'): with no suspension noted the instruction is
    # two words and does nothing (pimm.py's i_read_eagerly, PDSS's
    # ASSM_IGNORE, TM-1044 s3 "if external references are on the
    # suspension stack, perform Eager Read").  1ce4.. (SUSPF set: the
    # stack walk) NOT run.  Injection 'read_eagerly_form_off' (the old STOP).
    'read_eagerly': (None, None),
    # the tag-test entries (entries with a tag immediate): the S stage
    # below.  (form, the operand register's field)
    'switch_on_non_list': ('s_tag', 'x'),
    # U3e fourth step (2026-11-30): switch_on_non_atom x, label (entry
    # 32e2; nano-code ACF 5, DFF 2, ODPF 6, OS1F 4, ODSF 2, TDPF 0, tag
    # immediate ATOMo), switch_on_non_list's nano-code but for the
    # immediate: the same S-stage tag test on x.  OURS (pimm.py's
    # i_switch_on_non_atom reads r[x]), with support: its rows interleave
    # switch_on_non_integer's (32e0 / 32e2, two words apart, sixth
    # session's S_OTHER_ROW), rows 4-7 compute the label as
    # switch_on_non_list's 3310-331c.  Injection 'sona_form_off'.
    'switch_on_non_atom': ('s_tag', 'x'),
    # U3e thirteenth step (2026-12-02): switch_on_non_vector x, y (entry
    # 2401; nano-code ACF 5, DFF 0, ODPF 2, OS1F 4, ODSF 2, TDPF 4, no tag
    # immediate).  'x_tdar' (OURS, with support): MDR1 := A[x] (ODPF 2,
    # as b_shift_left's 'x'; DFF 0; since F3 (C) continued a REF is
    # dereferenced, X_TDAR_DEREF), MAR1 STALE (held directly), and the
    # S stage's multiway set-up S_TDAR: TDAR := the TGT byte of A[x]'s tag,
    # column 7 - TDPF = 3, for 2401's JMPF 2 case_branch (S_TDAR's own
    # reading of this entry: VECT1..VECT6 land on the six rows 2408-2412,
    # UNDF on 241a's suspension jump).  pimm.py's i_switch_on_non_vector
    # reads r[x].  Injection 'sonv_form_off' (no form: STOP 350).
    'switch_on_non_vector': ('x_tdar', None),
    # switch_on_constant x, n (entry 2425; nano-code ACF 5, DFF 0, ODPF 2,
    # OS1F 4, ODSF 2, TDPF 0, no tag immediate): switch_on_non_vector's
    # nano-code but TDPF 0, column 7 (S_TDAR: 2425's JMPF 2 -> 2420, row 0
    # the constants).  The same form (OURS, the same support); pimm.py's
    # i_switch_on_constant reads g_word(x).  Injection 'soc_form_off'.
    'switch_on_constant': ('x_tdar', None),
    # U3e sixth step (2026-12-01): switch_on_non_integer x, label (entry
    # 32e0; nano-code ACF 5, DFF 2, ODPF 6, OS1F 4, ODSF 2, TDPF 0, tag
    # immediate INTo): switch_on_non_atom's nano-code but for the
    # immediate, the same S-stage tag test on x.  OURS (pimm.py's
    # i_switch_on_non_integer reads g_word(x)), with support: the rows
    # interleave switch_on_non_atom's (32e0 / 32e2, two words apart).
    # Injection 'soni_form_off'.
    'switch_on_non_integer': ('s_tag', 'x'),
    # U3e sixth step: less_than / not_less_than x, y (ODPF 3, immediate
    # INTo): 's_odpf3_xy', INFERENCE (u3e.md "U3e, sixth step").  Injections
    # 'lt_form_off' STOP 67, 'nlt_form_off' STOP 159, 'lt_cond_false' FAIL
    # 67, 'lt_cond_none' FAIL 159; 'lt_tested_x' NOT caught.
    'less_than': ('s_odpf3_xy', None),
    'not_less_than': ('s_odpf3_xy', None),
    'b_shift_left': ('x', None),
    # U3e tenth step (2026-12-01): b_subtract x, y, z (entry 2938):
    # b_shift_left's nano-code but ACF 4 (DFF 2, ODPF 2, OS1F 4, ODSF 2,
    # TDPF 0, no immediate): the same set-up, MDR1 := A[x].  OURS (pimm.py's
    # i_b_subtract: r[x] - r[y]).  Injection 'bsub_form_off'.
    'b_subtract': ('x', None),
    # U3e seventeenth step (2026-12-04): b_add x, y, z (entry 2928):
    # b_subtract's nano-code exactly (ACF 4, DFF 2, ODPF 2, OS1F 4, ODSF
    # 2, immediate INTo): the same set-up.  OURS (pimm.py's i_b_add).
    # Injection 'badd_form_off'.
    'b_add': ('x', None),
    'get_atom': ('s_tag', 'op'),
    # U2 (2026-11-27, third session): get_bound_value x, y (entry 3880,
    # ODPF 4, tag immediate UNDF, like get_atom): the S-stage test on
    # x, and MDR2 := r[y], the bound value (S_CONST).  OURS from pimm.py's
    # i_get_bound_value (unify(reg[x], reg[y])); support: its OS1F is 3,
    # and the thesis's list of set-up sources (printed p.128) numbers (3)
    # the RF entry named by r0-r3 (not fitted: get_atom has OS1F 1).
    # 3880 writes MDR2 into the variable cell (MAR1) and ends, as
    # 3800-3801 do for get_atom with the stamp.
    'get_bound_value': ('s_tag', 'x'),
    # U2 (2026-11-27, sixth session): wait_nil x (entry 3980, ODPF 6, tag
    # immediate ATOMo): the S-stage test on x, pimm.py's i_wait_nil
    # (g_word(x)).  OURS (the operand field, pimm.py's reading).
    'wait_nil': ('s_tag', 'x'),
    # U3e eighteenth step (2026-12-04): wait_vector_N[k] x (decode 3a9-3ae,
    # entry 39e0, wait_list's entry and nano-code: ACF 5, DFF 2, ODPF 6,
    # OS1F 4, ODSF 2, TDPF 1, EMO1 0; the tag immediate VECTko, 10 + 2k):
    # the S-stage tag test on x, as wait_list's and wait_nil's.  OURS
    # (pimm.py's wait_vector(n, x) reads g_word(x)), with support: the
    # shared entry differs only in the immediate, so the S stage's test is
    # what tells a list from a vector of k.  Injection 'wvn_form_off'.
    'wait_vector_N': ('s_tag', 'x'),
    # U3e eighteenth step: set_marked_value x, y (entry 32b8; nano-code ACF
    # 0, DFF 2, ODPF 7 (its only user), OS1F 0, ODSF 0, TDPF 0, tag
    # immediate REFo).  's_odpf7' (INFERENCE from the held words read with
    # mekbn --rtl): one start, the entry, for every tag; MDR1 := A[y] as
    # held, MAR1 := the argument cell R10 + x, COND := A[y]'s tag is REFo.
    # Support: 32b8 MAR2 := mrb_on(MDR1), its CNDF 7 EM1 34 case_tag_setup
    # mdr1 2 on MDR1, and JMPF 8 'goto +2 if cond' on the condition before
    # it (the S stage's: no word before), to 32ba, the REFo walk (3278's
    # twin: R19 := {VECT0x, MAR2}, MDR1 := [MAR2]; 32bb links the freed cell
    # and tests REFo, 32bc goes back; 32bd's JMPF 2 on TDAR); otherwise 32b9
    # case-branches to the column-5 table at 32a0, whose rows write A[y]
    # and [MAR1] (32a2 the constants: A[y] := MDR1, [MAR1] := MDR1): so MAR1
    # is the destination cell, argv[x] as pimm.py's i_set_marked_value.
    # Only a REFo A[y] is run (u3e_ipl 946; ODPF7_TAGS_RUN).  Injections
    # 'smv_form_off', 'smv_cond_off', 'smv_cond_inverted', 'smv_mar1_off'.
    'set_marked_value': ('s_odpf7', 'y'),
    # U3e fourth step (2026-11-30): wait x (entry 38c0; nano-code ACF 5,
    # DFF 2, ODPF 6, OS1F 4, ODSF 2, TDPF 1, tag immediate INTo): wait_nil's
    # nano-code but for the immediate, the same S-stage tag test on x.
    # OURS (pimm.py's i_wait reads g_word(x)), with support: its rows
    # interleave wait_value's (38c0 / 38c2, two words apart).  Injection
    # 'wait_form_off'.
    'wait': ('s_tag', 'x'),
    # U3e nineteenth step (2026-12-04): wait_value x, y (entry 38c2;
    # nano-code ACF 5, DFF 3, ODPF 6, OS1F 4, ODSF 2, TDPF 1, tag immediate
    # INTo): wait's nano-code but DFF 3 (and 'wait' at 38c0, its rows two
    # words apart).  The S-stage tag test on x (OURS: pimm.py's
    # i_wait_value reads x and y), with support: the rows read y themselves
    # (38d6 'read opda', CNDF c: COND := A[y] is a REF; 392f / 390b, MAR1 /
    # MDR1 := opda).  x held directly {STRGx, ..} takes row 5 (as wait's,
    # S_DIRECT_MRB_ROW).  DFF 3's dereference (thesis printed p.128) is NOT
    # discriminated: x is held directly.  Injection 'wait_value_form_off'.
    'wait_value': ('s_tag', 'x'),
    # U3e fourth step (2026-11-30): wait_integer x, c16 (entry 39a0;
    # nano-code ACF 5, DFF 2, ODPF 4, OS1F 1, ODSF 0, TDPF 1, tag
    # immediate INTo): wait_atom's nano-code (3960) but EMO1 9 and the
    # immediate, and 39a0-39a3 are 3960-3963 word for word except the
    # operand field read (opd9, x, where wait_atom's opd8 is the register
    # in the opcode): the S-stage test on x, MDR2 := c16 (S_CONST).  OURS
    # (pimm.py's i_wait_integer).  Injection 'wait_integer_form_off'.
    'wait_integer': ('s_tag', 'x'),
    # U3e fourth step (2026-11-30): string x, y, z (entry 3ad7; nano-code
    # DFF 3, ODPF 2, OS1F 4, ODSF 0, EMO2 0e STRGo; no tag immediate):
    # MDR1 := A[x] ('x').  OURS (pimm.py's i_string reads g_word(x)), with
    # support: 3ad7 makes MAR1 := MDR1 and 3ad8 reads [MAR1], the string's
    # descriptor word, as pimm.py's string() does.  Whether the S stage
    # dereferences x first (DFF 3, the thesis's "dereference rooted in
    # memory", printed p.128) is NOT discriminated: the run's operand is
    # held directly ({STRGx, ..} in A0).  ODPF 2's start: the entry as it
    # is (3ad7; b_string sits at 3adb, so no row is added).  Injection
    # 'string_form_off'.
    'string': ('x', None),
    # U3d (2026-11-28): wait_atom a (entry 3960, ODPF 6, tag immediate
    # ATOMo; the opcode byte 80 | register, the low 24 bits the atom, as
    # get_atom's c0 | register): the S-stage test on the register the
    # opcode names, and MDR2 := the atom (S_CONST 'a24', as get_atom).
    # OURS (pimm.py's i_wait_atom reading), with support: 3960 forms
    # MDR1 - MDR2, the operand against the constant, before its branch.
    # Injection 'wait_atom_own' (MDR2 the operand, S_MDR2_OWN's reading).
    'wait_atom': ('s_tag', 'op'),
    # U3d: get_nil x (entry 3820, ODPF 6, tag immediate UNDF): the S-stage
    # test on x, as get_value's; 3820 makes MDR2 := nil itself and 3821
    # binds the cell (MAR1, S_ENTRY).  OURS (pimm.py's i_get_nil:
    # unify(reg[x], nil)), with support: rows 0-3 write {ATOMo, 0} or
    # {ATOMx, 0} through MAR1, the variable cell.  Injection
    # 'get_nil_form_y' (the y field, 0 here).
    'get_nil': ('s_tag', 'x'),
    # get_value x, y (entry 38a0, ODPF 6, tag immediate UNDF): the S-stage
    # test on x; the routine reads y itself (38a0, 38b2: MDR2 and MAR2
    # := opda, SD1F 3).  OURS (pimm.py's i_get_value unify(reg[x],
    # reg[y])), with support: row 0 (x unbound) loads A[y] to bind it with.
    'get_value': ('s_tag', 'x'),
    # U2 (2026-11-27, third session): the ODPF 3 start (ODPF3_START
    # below).  The operand is y, dereferenced (pimm.py's
    # i_put_reused_structure: deref(reg[y]), the result to reg[x]): OURS;
    # the side case put_reused_structure 3,0,2 in u2_append.py tells y
    # from x (31ec writes opd9, the x field).
    'put_reused_structure': ('s_odpf3', 'y'),
    # U2 (2026-11-27, fifth session): execute's label, the absolute code
    # address pc + 2 + c16 as pimm.py's i_execute, in MDR2 (no tag).  OURS
    # (the A stage's address calculation), with support: the entry's
    # nano-code is OS1F 2, the thesis's (2) "an operand field of the
    # instruction" (printed p.128), and ODSF 2, the destination read as
    # MDR2 for collect_list (above); the held words then use MDR2 as the
    # code address: 4cc2 R04 := {COD, MDR2}, 4ccf MAR1, R04 := {COD,
    # MDR2}, 4cd3 W10 := {COD, MDR2}.  Only ODSF 2 is run (raises
    # otherwise).  Injection 'execute_mdr1' (the label in MDR1).
    'execute': ('label_mdr2', None),
    # proceed (entry 216c; nano-code ODPF 1, EMO1 0, ODSF 1): no operand
    # (pimm.py's i_proceed takes none); NANO_ODPF1 puts R10, the finished
    # goal's record, in MAR1, which 216c-216d push on the R1b list.  OURS
    # (no operand set-up), U2 seventh session: it moves append's last stop
    # from "no set-up form" into the held routine, at 216c's read of R1b
    # (the goal-record free list, never set: scheduler state the harness
    # does not hold; ref/pu/readme/u2.md "Next, for U2").
    'proceed': (None, None),
    # PROBE 202 (2026-12-06, u3_goals.probe_segment, cell 202 laid as HALT,
    # INFERENCE): halt (entry 0ef0; nano-code ACF 5, ODPF 0, ODSF 1) has no
    # operand form decided.  OURS: none here; the probe gives MDR1 itself
    # (u3_goals.PROBE_HALT_MDR1, the code word 0ef1 tests and 7ff9 gets).
    # Injection 'probe_off' (u3e_ipl.py) leaves it unused.
    'halt': (None, None),
    # U3 (2026-11-27, first session): enqueue_goal n, label (entry 4c00;
    # nano-code DFF 1, ODPF 1, EMO1 b, ODSF 2).  INFERRED, two parts:
    # (1) the label, pc + 2 + c16 as pimm.py's i_enqueue_goal, in MDR1,
    # as try_me_else's: the four entries with DFF 1 (try_me_else,
    # enqueue_goal, _external, _with_priority) are the ones whose operand
    # is a label, and 4c00 copies MDR1 to W10 before 4c03 stamps it COD
    # for the record's cell 12; (2) the pop of the goal-record list R1b
    # (R(10 | EMO1), NANO_ODPF1) with its head in MAR2 for ODSF 2: 4c00
    # reads [MAR2] into MDR1 and 4c04 makes R1b := that MDR1 (the next
    # record) while 4c05 makes R10 := {HOOKo, old R1b}.  collect_list's
    # ODSF 2 (read, not run) was read as MDR2 (docstring); the two do not
    # agree on one destination, so ENQ_HEAD is kept apart from ODSF_MAR.
    # Injections 'enq_head_mar1', 'enq_label_mdr2'.
    'enqueue_goal': ('label', None),
    # U3 third step (2026-11-27): suspend n, label (entry 1c08; nano-code
    # DFF 0, ODPF 0, OS1F 0, ODSF 0, EMO2 7).  OURS: the label, pc + 2 +
    # c16 as pimm.py's suspend_goal (the entry the goal resumes at), in
    # MDR1, as enqueue_goal's; support: 1c08 stamps MDR1 COD into W10,
    # which 1c0c writes as the record's cell 12, the code, as enqueue_goal's
    # 4c00 / 4c03.  The nano-code does not say where the label goes (DFF
    # 0, unlike the four DFF 1 label entries): not decided.
    'suspend': ('label', None),
    # U3d second step (2026-11-28): calculate_priority_from_minimum x, y
    # (a 22:ED builtin cell, entry 1dda, nano-code ACF 5, DFF 2: neither
    # decided).  OURS: MDR1 = A[x], as put_value's y; support: 1dda tests
    # MDR1 (CNDF 9), 1ddb reads opd9 (A[y]) and tests its tag for INTo,
    # 1ddd keeps MDR1 in W12 and 1dde compares it with 310 (the range
    # check, X = 100 passes, X = 2000 takes 1def).  Run in 'prio' (u3_goals,
    # path c), stopping at 1d94.  Injection 'prio_form_off': STOP at the
    # builtin ('no set-up form').
    'calculate_priority_from_minimum': ('x', None),
    # U3d fourth step (2026-11-28): collect_value x (entry 3000, ODPF 6,
    # tag immediate INTo; nano-code ACF 5, OS1F 4, ODSF 2, as get_nil's
    # and wait_nil's): the S-stage test on x.  OURS (pimm.py's
    # i_collect_value reads r[x]; TR's "reclaim storage area pointed from
    # A_i if A_i is an SRP", docs/literature_gaps.md), with support: the
    # through-pointer rows 4 and 6 (3010, 3018, the same word) read opd9,
    # x, and test it for REFo (CNDF 8); rows 5 and 7 (an MRB on: not an
    # SRP) are bare ends.  Executed in 'twovar' (u3_goals.py): x a REFo to
    # a hooked variable, 3010 -> 303a -> 30c5-30c9 (the tag cases EXVAL,
    # HOOK, MGHOK, none met) -> 303b, the end: nothing written, as
    # pimm.py's no-op.  Rows 0-3 (3000-300d, INTo held directly) are read,
    # not run.  Injection 'collect_value_form_off' (STOP 'no set-up form').
    'collect_value': ('s_tag', 'x'),
    # U3e fourteenth step (2026-12-03): collect_vector x (entry 3002;
    # nano-code ACF 5, DFF 0, ODPF 6, OS1F 4, ODSF 1, TDPF 2, tag immediate
    # VECTo, the long vector's): collect_value's S-stage test on x.  OURS
    # (pimm.py's i_collect_vector reads r[x], a no-op), with support: the
    # rows as collect_value's: row 0 (3002, the immediate's tag, a long
    # vector) calls 30bc; row 4 (3012, another tag held directly, MRB off:
    # a short vector, the one reference) reads R19 / R1a and jumps to 3060;
    # rows 5 and 7 (3016, 301e: MRB on, not an SRP) end or call 6c21.
    # Run at u3e_ipl 358 on {VECT4x, ..} held directly: row 5
    # (S_DIRECT_MRB_ROW), the bare end, nothing written, as pimm.py.
    # Injection 'collect_vector_form_off' (STOP 358 'no set-up form').
    'collect_vector': ('s_tag', 'x'),
    # U3e fourteenth step: put_constant x (entry 31ca; nano-code ACF 0,
    # DFF 2, ODPF 0, ODSF 0, EMO2 c: no operand set-up): 31ca takes the
    # constant from the S2 bus itself (SC2F 2, pu.RULES['sc2_dpt_ir'], the
    # instruction's second cell) into MDR1 and R04 into XR, 31cb A[x] :=
    # MDR1, 31cc R04 := XR + 2 (END_WORD_R04).  OURS (no set-up: ODPF 0, as
    # put_vector_4's), with support: the routine reads nothing the S stage
    # loads.  Injection 'put_constant_form_off' (STOP 389).
    'put_constant': (None, None),
    # U3e (2026-11-30): put_structured_constant x, label (entry 31db;
    # nano-code DFF 2, ODPF 4, EMO2 5): MDR1 := the cell AT the label,
    # pc + 2 + c16, as pimm.py's i_put_structured_constant (a cell of the
    # module's GC area that points at the constant).  OURS (the A stage's
    # address and the D stage's fetch; pimm.py the only witness): DFF 2 is
    # put_value's (its operand fetched into MDR1), and 31db writes x :=
    # mrb_on(MDR1).  The entry's ODPF 4 and tag immediate 05 (LISTx) are
    # not used: the two constants met are strings {STRGx}, so a tag test
    # is NOT discriminated
    # (RULES['em2_mrb'] 30), then 31dc [MAR1] := MDR1 (LABEL_CELL_MAR1,
    # below).  Injection 'psc_form_label' (u3e_ipl.py:
    # MDR1 := the label's address, try_me_else's form).
    'put_structured_constant': ('label_cell', None),
    # U3e: put_vector_4 x (entry 3203; nano-code ODPF 0): no operand, as
    # put_vector_1 / _2.  OURS; the routine takes four cells off the size-4
    # list at (10 : 4) itself (3203 -> 3334, as the many-variable suspend)
    # and gives x {VECT4o, the cells}.  Injection 'pv4_form_off'.
    'put_vector_4': (None, None),
    # U3e seventeenth step (2026-12-04): put_vector_3 x (entry 3201;
    # nano-code DFF 2, ODPF 0): no operand, as put_vector_4.  OURS, with
    # support: 3201 calls 3331 (put_vector_4's 3334 one entry earlier: the
    # size-3 list's pop), 3202 @(r1) := MDR1 stamped to_DST(22), VECT3o
    # (10h + 2n), rassy.  Injection 'pv3_form_off'.
    'put_vector_3': (None, None),
    # U3e seventeenth step (2026-12-04): new_atom x (GMI 22:d2, entry
    # 1e40; nano-code DFF 2, ODPF 0): no operand read, OURS with support:
    # 1e40-1e47 read and step the supply cells (10 : 68) / (10 : 69)
    # themselves (u3e_ipl.ATOM_SUPPLY) and 1e44 writes @(r1) = A[x].
    # Injection 'new_atom_form_off'.
    'new_atom': (None, None),
    # U3e: enqueue_goal_external n, label (entry 4c0d; nano-code DFF 1,
    # ODPF 0, ODSF 1, EMO1 5).  The label's address in MAR1
    # ('label_odsf'): INFERENCE, ODSF 1 read as ODSF_MAR reads it for
    # NANO_ODPF1; support: 4c0d reads [MAR1++] (the descriptor's cache
    # field, {INT, 0}, as pimm.py's external() requires) and keeps MAR1 in
    # W15, and 4c31 reads the module field at label + 1.  What the S stage
    # puts in MDR2 (4c0e: R15 := MDR2 - 1): R(10 | EMO1) = R15, crr, since
    # the U3e fourth step (LABEL_ODSF_MDR2_EMO1, below).
    # Injection 'ege_label_mar2' (MAR2 for ODSF 1: STALE MAR1).
    'enqueue_goal_external': ('label_odsf', None),
    # F3 family (C), 2026-12-05: enqueue_goal_with_priority x, label (entry
    # 4c5c; nano-code DFF 1, ODPF 0, OS1F 2, ODSF 0, EMO1 5): the label in
    # MDR1, R15 (crr) in MDR2; the priority A[x] the held 4c5c reads itself
    # (opd9).  INFERENCE with support: LABEL_MDR1_ODSF, below.
    'enqueue_goal_with_priority': ('label_mdr1', None),
    # U3e fourth step (2026-11-30): execute_external label (entry 4cdc;
    # nano-code DFF 0, ODPF 0, OS1F 2, ODSF 3, EMO1 5): the same operand
    # type as enqueue_goal_external (assembler/klb_opr.kl1 p(c8_c16_ext);
    # pimm.py's external()), the label's address in MAR1 ('label_odsf',
    # LABEL_ODSF_MAR[3]).  INFERENCE, with support: 4cdc is 4c0d's word
    # without the YR load (reads [MAR1++], the cache field, keeps MAR1 in
    # W15, calls the same lookup 4c2f), so the label must be in MAR1 as
    # there.  MDR2 is left STALE: 4cdd loads it from R15 before anything
    # reads it.  Injections 'eex_form_off', 'eex_label_mar2'.
    'execute_external': ('label_odsf', None),
    # U3e sixth step (2026-12-01): display_console x (entry 0e97; nano-code
    # ACF 5, DFF 0, ODPF 0, OS1F 0, ODSF 1, EMO2 3, no tag immediate):
    # MDR1 := A[x] and MAR1 := A[x]'s value ('x_val').  INFERENCE, with
    # support: the routine reads its operand in both places, 0e99-0e9c test
    # MDR1's tag (VECTo, the vector family, STRGo) and the string arm 0ec2
    # reads [MAR1++], the descriptor; put_console and halt carry the same
    # nano-code, and put_console does the same (0ed8 MDR1's tag, 0ee4
    # [MAR1++]), halt uses MDR1 (0ef1).  PRINTED for the mechanism only:
    # TM-862 (ICCD'90) printed p.4 / PDF p.6 [OCR]: the A stage "calculates
    # the operand address by adding two of" an operand field, the program
    # counter and "An/Xn specified by an operand field"; printed p.6 / PDF
    # p.8: the S stage selects operands from, among others, "the operand
    # fetched by the R stage and its address" and "An/Xn specified by an
    # operand field".  Read so: ACF 5 the A[x] address with no fetch (DFF
    # 0), the address set up into MAR1 (ODSF 1, as ODSF_MAR reads 1), A[x]
    # itself into MDR1.  Discriminated in u3e_ipl instruction 56: with MAR1
    # so, 0ec2 reads the string's descriptor {25, 0b000003} and 0ecf-0ed6
    # make MDR2 = {INTo, 11}, pimm.py's length for that string.  Whether x
    # is dereferenced first (DFF 0: not by the reading above) is NOT
    # discriminated: A0 holds the string directly.  Injections
    # 'dc_form_off' (STOP 56, no set-up form), 'dc_mar1_off' (MAR1 as the
    # harness left it: STOP 56 at 0ecf).
    'display_console': ('x', 'x_val'),
    # U3e fourteenth step (2026-12-03): collect_list x (entry 30a8; nano-code
    # ACF 4, DFF 0, ODPF 1, OS1F 4, ODSF 2, TDPF 0, EMO1 a, tag immediate
    # LISTo).  30a8 is one word: CCF 12 ([MAR1] := MDR2, pu.CCF), R1a :=
    # MAR1 stamped VECT0x (TGIF 2, EM1 11), end: the list cell pushed on
    # R1a, the two-cell free list, as the free cells' {VECT0x, next} first
    # words (check_pu.seed_lists, MEASURED) are.  Set-up 'collect' (OURS,
    # with support): MAR1 := A[x]'s value (the cell; display_console's
    # 'x_val'), and ODPF 1's pop register R(10 | EMO1) = R1a into MDR2
    # (ODSF_MDR, below: the header's 'ODSF 2 would be MDR2', read until
    # now, run here).  Only A[x] held directly with the immediate's tag
    # (LISTo: MRB off, the one reference) is run; any other raises
    # (what the S stage does for LISTx or a REF is not decided).
    # pimm.py's i_collect_list is a no-op (no GC): the freed cell is
    # declared (u3_goals.declare_collect_list).  Injection
    # 'collect_list_form_off' (STOP 357 'no set-up form').
    'collect_list': ('collect', 'x_val'),
    # U3e seventh step (2026-12-01): put_marked_value x, y (entry 3278;
    # nano-code ACF 4, DFF 0, ODPF 0, OS1F 0, ODSF 0, TDPF 2, EMO2 6 = the
    # tag immediate REFo).  ODPF0_OTHER_ROW (INFERENCE): an ODPF 0 entry
    # with a tag immediate has two starts, the entry for the immediate's
    # tag and entry | 4 for the others; for the other row MDR1 := A[y]
    # (no dereference: DFF 0) and TDAR := the TGT byte of A[y]'s tag,
    # column 7 - TDPF (S_TDAR's set-up, for 327c's JMPF 2 case_branch).
    # HELD static support: the three ODPF 0 entries with an immediate all
    # have a second start at entry + 4 (put_marked_value 327c,
    # write_marked_value 323c: each re-stamps MDR1 and case-branches on
    # TDAR; mark_element 30a9 LISTo indexes the list, 30ad the others);
    # the entry rows 3278-327a are a REFo chain walk (3278 pushes the cell
    # at MAR1 on R19 and reads it, 3279's CNDF 9 tests the word read for
    # REFo, 327a branches back to 3278 on it), which only an operand with
    # the immediate's tag can enter.  The column-5 table at 3280 (REFo 0,
    # REFx 1: follow the pointer, 327d-327e; the constants 2: 3282
    # A[x] := mrb_off, end; INTx .. 4-7; the structures; UNDF: both
    # {REFx, cell}) is pimm.py's put_marked_value read as "dereference,
    # then mark" (pimm.py: TR-248 sec. 6 "the MRB of the destination is
    # always set").  Run at u3e_ipl instruction 164 (A1 = {INTo, 400}, held
    # directly since 163's wait dereferenced it): 327c, 3282, 3283, A2 =
    # A1 = {INTo, 400}.  The immediate's row (3278, MAR1 := A[y]'s value)
    # and the MRB-on REFx (entry or entry | 4: NOT decided) raise.
    # Injections (u3e_ipl.py): 'pmv_form_off', 'pmv_row_entry',
    # 'pmv_tdar_off', 'pmv_tdar_col6', 'pmv_tdar_col7'.
    'put_marked_value': ('s_odpf0', 'y'),
    # U3e nineteenth step (2026-12-04): write_marked_value x (entry 3238;
    # nano-code ACF 4, DFF 2, ODPF 0, OS1F 0, ODSF 0, TDPF 2, EMO2 6 = the
    # tag immediate REFo): put_marked_value's ODPF 0 start on x (the
    # immediate's own row 3238-323a, a REFo walk like 3278's; the others
    # entry | 4 = 323c with MDR1 := A[x] and TDAR column 5, the static
    # support above).  OURS (pimm.py's i_write_marked_value marks reg[x]
    # and writes it at sp).  Run at u3e_ipl 1121 on {STRGx, ..} held
    # directly: 323c (MAR2 := R02, MDR2 := MDR1 em2_30, R02 + 1), TDAR 3 ->
    # 3243 (A[x] := MDR2, [MAR2] := MDR2).  The own row is NOT run.
    # Injection 'wmv_form_off'.
    'write_marked_value': ('s_odpf0', 'x'),
    # U3e seventh step (2026-12-01): new_vector x, y (GMI 22:d3, entry 1e7a;
    # nano-code ACF 0, DFF 2, ODPF 0, OS1F 0, ODSF 0, EMO2 7): no set-up.
    # OURS, with support: 1e7a calls 0d87, which loads MDR1 and MAR1 from
    # opd9 (A[x], the size) itself before anything reads them, as the
    # *_extended entries' 0d87 call does.  DFF 2's dereference is not used
    # on the path run (A2 = {INTo, 400} held directly).  Injection
    # 'nv_form_off' (u3e_ipl.py).
    'new_vector': (None, None),
    # U3e ninth step (2026-12-01): merge x, y (GMI 22:f0, entry 3e54;
    # nano-code ACF 0, DFF 2, ODPF 0, OS1F 0, ODSF 0, EMO2 0f, new_vector's
    # but for the immediate): no set-up.  OURS, with support: 3e54-3e5c
    # walk the code back from R04 to the predicate's header (W10, and W11
    # the offset), and 3e5f reads the output stream itself, SC2F 5 = '@ r1'
    # = A[x] (pu.RULES['sc2_opd_4_7']), before anything reads MDR1 / MAR1.
    # DFF 2's dereference is not used (A3 is {REFo, f2000006}, the fresh
    # variable, written into the record as it is).  Injection
    # 'merge_form_off' (u3e_ipl.py).
    'merge': (None, None),
    # U3e fifteenth step (2026-12-03): the 23:FC float guards (entry 35e8,
    # the decode table's name integer_to_floating_point for the whole
    # family: f_r_r(F), the function F in the x field, the registers y and
    # z; docs/float.md; kbndis f_r_r).  Nano-code ACF 5, DFF 2, ODPF 0,
    # OS1F 1, OS2F 4, ODSF 0, EMO1 6, EMO2 0d.  'f_r_r' (INFERENCE, from
    # the held words as rassy prints them, HELD-SOURCE names): MDR1 :=
    # A[y], MDR2 := {INTo, F}.  Support: 35e8 waits on MDR2 (wait_mdr2),
    # YR := 4 and tests MDR2 shift_right_32m 1e (F >> 2) for zero: the
    # four compares F 0-3 against the conversions 4-5; 35e9 saves MDR2 in
    # W1a and its JMPF 1 sends F 4-5 to 3625, which waits on MDR2 again
    # and tests MDR2 - YR (F - 4) for zero; 35ea waits on MDR1, saves it
    # in W18 and tests its tag for FLTo (30), and loads MDR2 := A[z]
    # itself (SC1F @(r3)): so MDR1 is the first operand and MDR2 is not
    # A[z].  Whether the S stage dereferences A[y] is NOT discriminated
    # (the ipl's A4 is a string held directly); the function's value is
    # discriminated only as "under 4" (390 is floating_point_not_less_than,
    # F 3).  Injection 'frr_form_off' (STOP 390 'no set-up form'),
    # 'frr_f_as_y' (MDR2 := A[y]).
    'integer_to_floating_point': ('f_r_r', None),
    # U3e fifteenth step: otherwise (entry 1c00; nano-code all zero but
    # EMO2 7: ACF 0, DFF 0, ODPF 0, OS1F 0, ODSF 0): no set-up.  OURS (as
    # put_vector_4's), with support: the routine reads nothing the S
    # stage loads.  Injection 'otherwise_form_off'.
    # U3e eighteenth step (2026-12-04): ('label', None), suspend's form
    # (INFERENCE, with support): when an earlier guard waited, 1c01 does not
    # end and 1c02 jumps to suspend's entry 1c08, which stamps MDR1 COD as
    # the record's code (cell 12); run at u3e_ipl 931 (the old form left
    # MDR1 {REFo, f2000001} from before: cell 12 {COD, f2000001} against
    # pimm.py's label).  otherwise's operands are suspend's (n, label:
    # pimm.py's i_otherwise calls suspend_goal(pc, x, c16)) and its
    # nano-code is suspend's but MAF.  Injection 'otherwise_label_off'.
    'otherwise': ('label', None),
    # U3e sixteenth step (2026-12-03): hash x, y, z (GMI 22:f6, entry 26e1;
    # nano-code DFF 3, ODPF 0, OS1F 0, ODSF 0, EMO2 9): no set-up.  OURS,
    # with support: 26e1 loads MDR1 := @(r1) = A[x] itself (rassy SC1F
    # '@(r1)', SD1F 'mdr1') and tests its tag for a REF (CNDF c, EM1 6);
    # 26e3 saves it in W11 and sets up the tag case (case_tag_setup(mdr1,
    # 4)), 26e4 branches.  DFF 3's dereference (as string's) is NOT run: a
    # REF operand takes 26c0 -> 0d87, which stops at 0d95 (ADF 3), not
    # decoded here; the ipl's A[x] is a string held directly.  Injection
    # 'hash_form_off' (u3e_ipl.py: STOP 417 'no set-up form').
    'hash': (None, None),
    # U3e seventeenth step (2026-12-04): set_vector_element x, y, z then
    # w4 w5 (GMI 22:d0, entry 5007; nano-code DFF 3, ODPF 0, OS1F 0, ODSF
    # 0, EMO2 14): no set-up, as hash.  OURS, with support: the routine
    # dereferences its own operands, 5007 calling 0d87 (rassy: MDR1 :=
    # @(r1) = A[x], cond tag REF / 5, the dereference subroutine) and 5008
    # 0d88 (@(r2) = A[y]); 5009 keeps them in W11 / W12.  Injection
    # 'sve_form_off' (u3e_ipl.py: STOP 429 'no set-up form').
    'set_vector_element': (None, None),
    # U3e sixteenth step: integer x (guard type test, entry 3ac1; nano-code
    # ACF 0, DFF 0, ODPF 6, OS1F 4, ODSF 0, tag immediate INTo): the S-stage
    # tag test on x, as switch_on_non_integer's (ODPF 6, OS1F 4, the same
    # immediate).  OURS (pimm.py's i_integer reads g_int(x)), with support:
    # the run (424, A0 = the integer 422 left there) is one word, 3ac1, the
    # match row.  Its fail row and a REF operand are NOT run.  Injection
    # 'integer_form_off' (u3e_ipl.py: STOP 424).
    'integer': ('s_tag', 'x'),
    # U3e sixteenth step: and x, y, z (guard arithmetic, entry 3b08;
    # nano-code ACF 4, DFF 2, ODPF 3, OS1F 0, ODSF 2, tag immediate INTo):
    # less_than's nano-code but DFF 2, so less_than's 's_odpf3_xy' (MDR1 :=
    # A[x], MDR2 := A[y], both tested for INTo).  INFERENCE (as less_than),
    # with support: 3b08 forms MDR1 and MDR2 (the ALU's 'and'), 3b09 writes
    # A[z]; the run (425: the hash code and the pool's mask) matches
    # pimm.py's i_and value.  Only both-integers is run.  Injection
    # 'and_form_off' (u3e_ipl.py: STOP 425).
    'and': ('s_odpf3_xy', None),
    # F3 family (A) (2026-12-05, SYNTHETIC: ref/pu/synth_check.py, no
    # boot-reached shape yet).  Each entry's nano-code is a run kind's
    # exactly (setup.nano, fields ACF..EMO2, immediate INTo), so its
    # set-up is that kind's form (INFERENCE as theirs, with support):
    #   equal 3a58, not_equal 3a60 = less_than's (ACF 4, DFF 0, ODPF 3,
    #     OS1F 0, ODSF 2);
    #   add 3a68, subtract 3a70, or 3b10, exclusive_or 3b18 = and's (the
    #     same but DFF 2);
    #   b_and 29a0, b_or 29a8, b_exclusive_or 29b0 = b_shift_left's (ACF 5,
    #     DFF 2, ODPF 2, OS1F 4, ODSF 2).
    # Discriminated by synth_check's runs against pimf's contract routines
    # (ref/pimf/arith.py, VPIM); injections 'synth_form_y' (MDR1 := A[y]
    # for the bodies) and 'synth_xy_tested_x' (ODPF3_XY_TESTED 1).
    'equal': ('s_odpf3_xy', None),
    'not_equal': ('s_odpf3_xy', None),
    'add': ('s_odpf3_xy', None),
    'subtract': ('s_odpf3_xy', None),
    'or': ('s_odpf3_xy', None),
    'exclusive_or': ('s_odpf3_xy', None),
    'b_and': ('x', None),
    'b_or': ('x', None),
    'b_exclusive_or': ('x', None),
    # the same step, the shifts: shift_left 3af0, shift_right 3af8 = and's
    # nano-code; b_shift_right 2990 = b_shift_left's.
    'shift_left': ('s_odpf3_xy', None),
    'shift_right': ('s_odpf3_xy', None),
    'b_shift_right': ('x', None),
    # the second milestone (2026-12-05): multiply 3a78, divide 3a80, modulo
    # 3a88 = add's nano-code; b_multiply 2948, b_divide 2958, b_modulo 2968
    # = b_add's (ACF 4, DFF 2, ODPF 2, OS1F 4, ODSF 2).  Injection
    # 'synth_muldiv_form_y' (MDR1 := A[y] for the bodies).
    'multiply': ('s_odpf3_xy', None),
    'divide': ('s_odpf3_xy', None),
    'modulo': ('s_odpf3_xy', None),
    'b_multiply': ('x', None),
    'b_divide': ('x', None),
    'b_modulo': ('x', None),
    # F3 family (B), first milestone (2026-12-06, SYNTHETIC;
    # ref/pu/readme/family_b.md): b_vector_element 5000 has
    # set_vector_element's nano-code (ACF 0, DFF 3, ODPF 0, OS1F 0, ODSF 0,
    # EMO2 14; the entry aside) and vector_element 5011 the same but DFF 2:
    # no set-up, as set_vector_element.  INFERENCE by identical nano-code
    # (vector_element's by all but DFF), with support: 5000 / 5001 call
    # 0d87 / 0d88 (@(r1) / @(r2)), and 5011 loads MAR1 := A[x] and MDR1 :=
    # A[y] itself, before anything reads them.  Injection
    # 'synth_vect_form_off' (STOP 'no set-up form').
    'b_vector_element': (None, None),
    'vector_element': (None, None),
    # b_string 3adb (nano-code ACF 0, DFF 0, ODPF 2, OS1F 4, ODSF 0, EMO2 0e,
    # the immediate 85): string's (3ad7: 'x') but DFF 0 and the
    # immediate's tag: MDR1 := A[x].  INFERENCE (as string), with support:
    # 3adb calls 0d87 (@(r1), the dereference) when the entry's own tag
    # test fails, and otherwise reads the descriptor through MDR1.
    # Injection 'synth_bstr_form_off' (STOP 'no set-up form').
    'b_string': ('x', None),
    # put_vector_N[05] 3205 / [06] 3207: put_vector_3's and _4's nano-code
    # (the entry aside): no set-up.  INFERENCE by identical nano-code, with
    # support: each calls its sized pop (3337 / 333a, beside 3331 / 3334)
    # and reads nothing the S stage loads.  Injection 'synth_pv56_form_off'.
    'put_vector_5': (None, None),
    'put_vector_6': (None, None),
}
# F3 family (D) (2026-12-06, SYNTHETIC: ref/pu/synth_scsi.py,
# ref/pu/readme/family_d.md): scsi_init 6153 and scsi_where 61b2.  Their
# entries' nano-code is all zero but DFF (0 / 2) and EMO2 18h (ACF, ODPF,
# OS1F, ODSF, TDPF, EMO1 0, no tag immediate; scsi_command, scsi_reset,
# scsi_bus_reset share scsi_init's, scsi_abort scsi_where's): no S-stage
# operand.  (None, None): MDR1 and MAR1 STALE.  OURS, NOT discriminated:
# both routines write MAR1 and MDR1 before they read them (6159-615b,
# 61b2-61b4; set_nil has the same zero fields and a MAR1 form, so the
# nano-code alone does not decide it).  Injection 'synth_scsi_form_off'.
FORMS.update({'scsi_init': (None, None), 'scsi_where': (None, None)})
# F4 thirty-third milestone (2026-12-19): code (3aca) and module (3ac7), the
# nano-code of atom / integer (ODPF 6, OS1F 4, a tag immediate: COD, MOD) but
# ODSF 1: the S-stage tag test on x; unbound (1df1) and code_to_predicate
# (1b09): body built-ins that dereference x themselves (call 0d78 / 0d87), no
# S-stage operand.  OURS (pimm.py's readings), with support: the f4_arms cases
FORMS.update({'code': ('s_tag', 'x'), 'module': ('s_tag', 'x'),
              'unbound': (None, None), 'code_to_predicate': (None, None)})
# set_timer (22:FF, 2a0e; the held table's name is modname_to_module): ODPF
# 6, OS1F 4, the tag immediate INT: the S-stage tag test on x, as module /
# code (family_h.md's probe; OBSERVED ipl:boot/0 199287404)
FORMS['modname_to_module'] = ('s_tag', 'x')
# the injection 'frr_f_as_y': MDR2 := A[y] instead of the function
FRR_MDR2_FUNCTION = True
ODPF0_OTHER_ROW = 4     # injection 'pmv_row_entry': None (the entry)
# F4 fourth milestone (2026-12-08): COLLECT_OTHER_ROW.  collect_list x
# (FORMS 'collect', entry 30a8, ODPF 1, tag immediate LISTo) on a LISTx held
# directly (13 segments of the distinct sweep, MODEL-STARTED; the S stage
# raised 'only the immediate's tag held directly is run') starts at entry |
# 4, as ODPF0_OTHER_ROW's two starts: 30ac is a lone 'end' (0000000000800000,
# held), so a shared (MRB-on) list is left alone, not pushed on R1a.
# INFERENCE (the row offset as ODPF 0's; the meaning, a shared list not
# collected, is the MRB's own: VPIM / PDSS collect only MRB-off cells),
# scoped to collect_list and LISTx (COLLECT_OTHER_ROW_KINDS).  Injection
# 'collect_other_row_entry' (f4_segments, pinned): the entry itself, 30a8
# pushes the shared cell (pimf: nothing) -> a DIFF.  A REF operand NOT run.
COLLECT_OTHER_ROW = 4
COLLECT_OTHER_ROW_KINDS = {'collect_list'}
# U3e eighteenth step (2026-12-04): put_marked_value's own row, the entry
# (3278) for an operand with the immediate's tag held directly (a REFo,
# MRB off).  ODPF0_OWN_ROW (INFERENCE, from the held words read with
# mekbn --rtl): the S stage gives MAR1 := A[y]'s pointer, nothing else.
# Support: 3278 reads [MAR1] into MDR1 and pushes MAR1 on R19, the one-cell
# free list (XR, MDR2 := the old head; MAR2, R19 := {VECT0x, MAR1}); 3279
# links it ([MAR1] := the old head), A[x] := the word read, CNDF 9 its
# REFo test; 327a MAR1, A[y] := the word read and branches back to 3278
# on a REFo (the chain walk, each single reference freed as it is
# passed), and its CNDF 7 EM1 34 is case_tag_setup mdr1 2 (column 5) on
# the word read (pu.CASE_TAG_SETUP); 327b's JMPF 3 case-branches to 3260
# | that TDAR (an integer: 2, 3262: A[x] := MDR1, then 3297 end).  So no
# word of the row reads MDR1 or TDAR from the S stage: MDR1 is left STALE
# (whether the S stage loads it is NOT discriminated) and TDAR None; MAR1's
# tag is never read (R19 takes {VECT0x, MAR1's value}), so it is given 00
# (OURS).  Run at u3e_ipl 557 (put_marked_value 0, 0: x = y, so which of
# 3279's and 327a's register writes is A[x] and which A[y] is NOT
# discriminated; A0 = {REFo, f200000b}, the cell an integer): 3278, 3279,
# 327a, 327b, 3262, 3297.  The walk's second pass (a REFo to a REFo),
# 3260's other rows and the MRB-on twin (REFx: entry or entry | 4) are NOT
# run.  Injections (u3e_ipl.py): 'pmv_own_row_off' (the old raise),
# 'pmv_own_mar1_stale' (MAR1 not given).
ODPF0_OWN_ROW = True    # injection 'pmv_own_row_off'
ODPF7_TAGS_RUN = {0x06}     # set_marked_value's A[y] tags run (FORMS above)
# U3e nineteenth step (2026-12-04): an INTo A[y] too (u3e_ipl 1035): COND
# false, 32b8's goto not taken, 32b9 case-branches to the 32a0 table on
# 32b8's case_tag_setup (column 5: INTo 2, 32a2: A[y] := MDR1, [MAR1] :=
# MDR1, the argument cell).  The same set-up, INFERENCE as above; the
# integer written to argv[x] is pimm.py's.  Injection 'smv_into_off'.
ODPF7_TAGS_RUN.add(0x00)
# U3e twenty-first step (2026-12-05): a REFx A[y] too (u3e_ipl 1135).  The
# same set-up (INFERENCE as above): COND false (the immediate is REFo, the
# tag 07), so 32b8's goto is not taken and 32b9 case-branches on 32b8's
# case_tag_setup mdr1 2 (column 5, held TGT: REFx -> row 1) to 32a1, which
# reads the shared cell through MAR2 = mrb_on(MDR1) WITHOUT freeing it;
# 3298-3299 set up and branch on the word read (an ATOMx at 1135: row 5,
# 32a5 A[y] := {ATOMo, MDR1}; 32b4 [MAR1] := MDR1).  The value reached is
# declared against pimm.py's marked reference (u3_goals SMV_REFX_ROW).
# Injections 'smv_refx_off' (the old stop), 'smv_cond_mrb_blind' (COND
# compares the tag without its MRB bit, so a REFx takes the freeing walk).
ODPF7_TAGS_RUN.add(0x07)
# F4 fifth milestone (2026-12-08): the same set-up for the other tags the
# distinct sweep met (ATOMo 02 at 28 segments, STRGx 0f at 35) and the
# other tags f4_arms runs it on (INTx, LISTo/x, STRGo, VECT1-6 o/x, VECTo/x;
# INFERENCE as above: one start for every tag, COND := the tag is REFo;
# 32b9's table row is the held TGT column 5's).  f4_arms smv_*; injection 'smv_tags5_off'
# (f4_arms setup:smv_tags5_off: back to {00, 06, 07}).
ODPF7_TAGS_F5 = {0x01, 0x02, 0x04, 0x05, 0x0e, 0x0f} | set(range(0x12, 0x20))  # inert: f4_count.apply_f4
ODPF7_COND_MRB_BLIND = False   # injection 'smv_cond_mrb_blind'
ODPF7_COND = True           # injections 'smv_cond_off' (None), 'smv_cond_inverted' (False)
ODPF7_MAR1_ARG = True       # injection 'smv_mar1_off'
ODPF0_OWN_MAR1 = True   # injection 'pmv_own_mar1_stale'
ODPF0_TDAR = True       # injection 'pmv_tdar_off'
# F4 twenty-second milestone, owner decision 32 (2026-12-12, "do
# recommended"; docs/pu_fast_plan.md): ODPF0_REFX_ROW (INFERENCE).  An ODPF
# 0 entry with the tag immediate REFo (06) on an operand held as its
# MRB-on twin REFx (07) starts at the OTHER row, entry | 4, as any tag but
# the immediate's exactly (ODPF0_OTHER_ROW): MDR1 := the REFx, TDAR := TGT
# column 7 - TDPF (5 for put_marked_value's TDPF 2) of 07 = 01.  Support,
# the held words (mekbn --rtl): 327c 'MAR1 <- MDR1' JMPF 2 case-branches to
# 3280 | 01 = 3281, 'XR <- MAR1; MDR1 <- [MAR1]' -> 327d / 327e, the
# dereference loop that frees nothing (the walk's own REFx row 3261 also
# leaves the freeing walk 3278-327b for 3274 -> 3280 | TDAR: below a
# shared reference nothing is freed); on an unbound end (column 5's row 12
# for UNDF / HOOK / MHOOK) 3292 / 3291 give A[x] = A[y] := {REFx, XR}, the
# cell's address.  The entry itself (3278, the own row) pushes the shared
# cell onto R19 and links it, a single-reference free; on a hooked end
# 3272 / 3295 / 3296 undo it, so the two rows leave the same state there
# (NOT discriminated at that shape; f4.md twenty-second milestone).
# Scoped to the (kind, A[y]'s tag as held, the end's tag) triples run,
# inert outside F4 (f4_count F4_SETUP 'odpf0_refx_*'); write_marked_value,
# a chain of two, a bound end NOT run.  Injections 'off_odpf0_refx_*' (the
# old raise), 'odpf0_refx_row0' (the entry: the rival) and
# 'odpf0_refx_row3' (entry | 3, TGT column 0's REFx byte: a second rival).
ODPF0_REFX_ROW = 4
ODPF0_REFX = set()
ODPF0_REFX_MAR1 = True      # injection 'odpf0_refx_mar1_stale'
ODPF0_COLUMN = lambda tdpf: 7 - tdpf    # noqa: E731 (injections 'pmv_tdar_col6' / '_col7')
LABEL_CELL_ADDR = False     # injection 'psc_form_label' (u3e_ipl.py)
LABEL_CELL_MAR1 = True      # injection 'psc_mar1_off' (u3e_ipl.py)
LABEL_CELL_COND = False     # put_structured_constant's S-stage tag test; True in f4_count ('psc_cond', F4 thirty-third)
# 'label_odsf' (U3e): ODSF 1 (enqueue_goal_external) and 3 (execute_external)
# the label in MAR1; injections 'ege_label_mar2', 'eex_label_mar2' (u3e_ipl.py)
LABEL_ODSF_MAR = {1: 'MAR1', 3: 'MAR1'}
# U3e fourth step (2026-11-30): for enqueue_goal_external (ODSF 1) the S
# stage also loads R(10 | EMO1) into MDR2: EMO1 5, R15, rassy's crr, so
# 4c0e's R15 := MDR2 - 1 is crr - 1, one count per goal enqueued, as
# enqueue_goal's held 4c01-4c02 (R15 read directly) do.  INFERENCE, as
# EXECUTE_MDR1_EMO1 for execute (the same EMO1 5, OS1F 2); PRINTED
# support for the mechanism only: the thesis (PSI-III, printed p.128,
# sec. 3.3.3.4, page image read) lists among the S stage's set-up
# sources (4) the control / scratch-pad register file WR, "not operands
# as such, but set up to use the pipeline's parallelism", e.g.
# deallocate's E and B for an immediate comparison in E.  Which WR entry
# (EMO1) is not printed.  Read since this step: execute_external's 4cdd
# (MDR2 := R15) and 4ce0-4ce1 test crr, and a STALE R15 stops there.
# The value is NOT discriminated: under the held quota (crr near 2^24)
# any known value takes the same fast path.  Injection 'ege_mdr2_stale'
# (() : STALE, the third step's reading).
LABEL_ODSF_MDR2_EMO1 = (1,)
ENQ_HEAD = {2: 'MAR2'}
# F4 second milestone (2026-12-08, ref/pu/readme/f4.md): ODSF values whose
# head register the 'label' form leaves unloaded (STALE): OURS, NOT
# discriminated: enqueue_goal_to_processor (4c67, ODSF 3, EMO1 3) writes
# MAR1, MAR2 and MDR2 before it reads them.  Inert here; filled by
# ref/pu/f4_count.py (F4_FORMS).
ENQ_HEAD_STALE = set()
LABEL_ODSF = {2: 'MDR2'}    # 'label_mdr2': ODSF -> register (an injection changes it)
# execute's MDR1 after the S stage: STALE (OURS; U2 eighth session, in
# setup()).  The injection 'execute_mdr1_carried' keeps the previous
# instruction's MDR1 instead.
EXECUTE_MDR1_STALE = True
EXECUTE_MDR1_EMO1 = True     # U3: MDR1 := R(10 | EMO1) (in setup())
# F3 family (C), 2026-12-05: 'label_mdr1', enqueue_goal_with_priority's
# S stage (entry 4c5c; nano-code DFF 1, ODPF 0, OS1F 2, ODSF 0, EMO1 5).
# INFERENCE, from the nano-code pattern of the other OS1F 2 / EMO1 5
# entries: OS1F 2 is the thesis's (2) "an operand field of the
# instruction" (printed p.128), which in enqueue_goal_external (ODSF 1:
# MAR1), execute_external (ODSF 3: MAR1) and execute (ODSF 2: MDR2) is the
# label; so ODSF 0 is MDR1 here, the one destination left; and EMO1 5
# puts R15 (crr) in the other data register, as LABEL_ODSF_MDR2_EMO1 /
# EXECUTE_MDR1_EMO1.  Held-word support: 4c5c writes W10 := MDR1 (the
# S-stage value) while loading MDR1 := opd9 = A[x] (the priority, whose
# S1 tag CNDF a tests: COND = INT), 4c5d keeps that in W11, and the goal
# record's code cell is later {COD, W10} (4c7f / 4c9c), as enqueue_goal's
# 4c03; 4c5e's R15 := MDR2 - 1 is crr - 1 as 4c0e's.  Injections
# 'egp_mdr1_x' (MDR1 := A[x], the other reading F2 carried) and
# 'egp_mdr2_stale' (u3e_ipl.py).
LABEL_MDR1_ODSF = (0,)
LABEL_MDR1_MDR2_EMO1 = True     # injection 'egp_mdr2_stale'
LABEL_MDR1_X = False            # injection 'egp_mdr1_x': MDR1 := A[x], F2's other reading
# Entries whose constant operand is the low 8 bits (format r_r_c8,
# kl1_encoding.md): pu.RULES['sc2f1_ir'] raises where c8 and c16 differ.
IR_C8 = ('put_reused_structure',)

# The ODPF 3 start (INFERRED, U2 2026-11-27, third session).  Thesis
# printed p.129: the nano-code field ODPF controls how the start address
# is generated, its low bits modified by conditions, among them the tag
# test of section 3.3.4; printed p.136 gives the combination for add:
# "if (data.tag==int) start(for_int) else start(for_others)", data the
# dereferenced operand; printed p.133 the 2-bit code of a dereference
# set-up (equal to the immediate / other / ref, with the MRB for KL1) in
# TDAR bits 3-2.  Read here as: for an ODPF 3 entry with a tag immediate
# (EMO2), start = entry | code << 2, code 0 when the dereferenced
# operand's tag equals the immediate (MRB ignored, as pu.DEREF_SETUP),
# 1 otherwise; the dereference leaves no REF, so codes 2 and 3 do not
# arise (raise).  Static evidence (scratch census of the decode table):
# 25 entries have ODPF 3, 19 of them with a tag immediate.  Of those 19,
# 18 have INTo, and 14 of them reach the failure exit (XR := R11, R04 :=
# XR: try_me_else's alternative, the U2 rule for R11), p.136's
# for_others, from entry + 4: the 9 compare / arithmetic entries
# (less_than .. modulo) at entry + 4 itself, with entry + 8 the next
# entry (no third row), and shift_left .. exclusive_or after further
# tests (3b23); the 4 *_extended entries call 0d87 at entry + 4.  The
# 19th, put_reused_structure (immediate 1e, the vector with
# a descriptor): entry 31e8 reads [MAR1] and tests for VDESC (the
# descriptor), 31ec is the other row.  EXECUTED at 31ec (append's list).
# Injections: 'odpf3_entry' (start at the entry whatever the tag),
# 'odpf3_bits10' (the code in bits 1-0).
ODPF3_SHIFT = 2
ODPF3_XY_TESTED = 2     # 's_odpf3_xy': both operands tested (injection: 1, x alone)
ODPF3_XY_COND = True    # ... and the S stage's COND := the test (injections: None, False)
# S_TDAR_ODPF3 (U3d, 2026-11-28; INFERRED): S_TDAR's multiway set-up holds
# for the ODPF 3 start too: TDAR := the TGT byte of the dereferenced
# operand's tag, column 7 - TDPF.  Decided at put_reused_structure on a
# SHARED list (the stream program's consumer, A0 = {LISTx, cell}: 31ec's
# CNDF 7 EM1 29, the MRB, keeps 31ed from ending, so the structure is not
# reused): 31ee calls 31a1, whose case_branch (JMPF 2, base 31a0) reads
# TDAR.  put_reused_structure's TDPF is 4, column 3, S_TDAR's column for
# switch_on_non_vector; its bytes give 31a0's rows by size: LISTo/x 4 ->
# 31a4 (MAR1 := R1a, the two-cell list, jump 332b), VECT1 8 -> 31a8 (R19,
# one cell), VECT2 a -> 31aa (R1a), VECT3 c -> 31ac, VECT4 e -> 31ae
# (3334, the four-cell allocator), VECT0 6 -> 31a6 (6c21, an error): the
# structure's size class.  Injection 'tdar_odpf3_off' (no TDAR: raises
# at 31a1).
S_TDAR_ODPF3 = True
# get_atom's constant: the atom number, the instruction's low 24 bits, put
# in MDR2 by the S stage with no tag (the routine stamps it: 3800 ATOMo,
# 3804 ATOMx).  OURS: that the S stage leaves the constant in MDR2.
S_CONST = {'get_atom': 'a24', 'get_bound_value': 'y', 'wait_atom': 'a24'}
# U3e fourth step (2026-11-30): wait_integer's constant, the signed c16
# (pimm.py's i_wait_integer: g_int(x) == sx16(c16)), in MDR2 with no tag,
# as wait_atom's a24 (OURS, the same reading); 39a0 forms MDR1 - MDR2 (the
# operand against it) and 39a1's CNDF 7 EM1 0 (alf_zero) decides 3985's
# end.  Injection 'wait_integer_const_own' (no S_CONST: MDR2 left as the
# last instruction had it): NOT discriminated (8 against 16 fails either way).
S_CONST['wait_integer'] = 'c16'

# The S stage's tag mechanisms (Nakashima's thesis pp.134-137, DOCUMENTED:
# (1) the tag of an operand compared with the entry's tag immediate into
# COND, the p.135 box "MDR1 = data, COND = (A[i].tag==list)"; (2) the
# multiway set-up by the memory operand's tag (TGT into TDAR); (3) the
# start address changed by that comparison, "if (data.tag==list)
# start(for_list) else start(for_others)", the operand dereferenced
# first, p.137 "repeats the fetch until the tag is not ref").  How (3)
# changes the address is not documented:
#
#   S_ENTRY (INFERRED): when the dereferenced operand's tag equals the
#   decode entry's tag immediate (the whole tag, MRB included), the
#   routine starts at the entry itself, with COND = (the operand's OWN
#   tag, before dereference, == the immediate), as in the p.135 box, and
#   MAR1 = the address of the last cell the dereference read.  Decided
#   at 3800-3801 (get_atom on an unbound variable, immediate UNDF: the
#   cell must be bound to {ATOMo, atom}, and 3800 is the word that stamps
#   ATOMo on the constant; entering at entry + 1 binds it untagged: the
#   injection 's_imm_plus1' FAILs) and run at 3300-3301
#   (switch_on_non_list on a list held directly in A0: COND true, the
#   conditional jump to 3305 not taken, 3301 R02 <- MDR1, end: two
#   words, where the thesis's Table 3-6 gives get_list one step, an open
#   tension; entry + 1 gives one word and the same registers there).
#   Discriminated: the start (s_imm_plus1) and MAR1 (s_no_mar1: STOP at
#   3801).  The COND part: s_cond_true changes nothing, but s_cond_false
#   (sixth session) FAILs append at instruction 1 (3300's jump, a cell
#   written at 1ea), so the COND is pinned by its false side.  (Since
#   the seventh session it STOPs at 3309 instead, the write through
#   MAR1, which is STALE for an operand held directly: S_MAR1_DIRECT_
#   STALE.  The old FAIL wrote through the previous instruction's MAR1.)  Joint with S_CONST (OURS) above.  Read, not run: through a REF (COND false) 3300 jumps to
#   3305-3309, which put the variable cell the list was reached through
#   on the R19 list.
#   Any other tag takes the multiway set-up (2): for ODPF 6 entries,
#   S_OTHER_ROW below (sixth session); other chains and other ODPF still
#   raise.
S_ENTRY = 0             # the injections: 's_imm_plus1' 1; 's_imm_row' 'row'

# U2, 2026-11-27, sixth session: the tag test's other side, for ODPF 6
# entries (switch_on_non_list, switch_on_non_integer / _atom, wait_*,
# get_value):
#
#   S_OTHER_ROW (INFERRED): when the dereferenced operand's tag is NOT
#   the immediate's (MRB ignored), the routine starts at entry | (4 |
#   chain) << 2, chain 0 for an operand held directly (no pointer
#   followed, MRB off); any other chain code raises.  So the 32 words
#   behind such an entry are 8 rows of 4: rows 0-3 the immediate's tag,
#   rows 4-7 the others.  Static: switch_on_non_list (3300) rows 4-7
#   (3310, 3314, 3318, 331c) all compute the label (XR := R04 + the IR
#   field, jump 2447), and switch_on_non_integer (32e0) / _atom (32e2),
#   two words apart, interleave the same 8 rows (32f0 .. 32fe: the label
#   again in rows 4-7; rows 0-3 put x := the value, mark or free); the
#   row an operand held directly with its tag's MRB off takes on the
#   immediate's side is the entry itself (S_ENTRY, executed), so chain
#   0 is that operand.  The thesis (printed pp.134-137, DOCUMENTED) has
#   the start address changed by the tag test after the dereference and
#   the dereference report two chain bits to E (Fig. 3-23), which fits a
#   2-bit chain code beside the match bit; which code each chain gets
#   is read from rows 1-3 only (row 1 a marked list, row 2 a freed
#   variable cell, row 3 both, then 247b), not run.  Rows 5-7 differ
#   from row 4 in CNDF only.  The rejected reading, TGT column TDPF by
#   the dereferenced tag (the injection 's_imm_row'), sends LISTo to
#   row 2.  Executed at 3310 (nil).  Injection 'other_row_entry' (the
#   entry for every tag: since the seventh session a STOP at 3309, MAR1
#   STALE, where it FAILed at 12).
#
#   S_TDAR (INFERRED): the S stage's multiway set-up (thesis printed
#   p.134 mechanism (2), "a multiway-branch set-up by the memory
#   operand's tag", DOCUMENTED; the nano-code field TDPF, Fig. 3-22,
#   "set-up of the E-stage tag multiway branch") loads TDAR with the TGT
#   byte of the dereferenced operand's tag from column 7 - TDPF of the
#   KL1 table at 5300, for a later case_branch (pu RULES['jmpf2_case']).
#   The column is read from the shapes of the tables the entries'
#   first case_branch reaches (scratch dumps of image 2): TDPF 4
#   (switch_on_non_vector, 2401 -> 2400) column 3, whose VECT1..VECT6
#   bytes 8..18 land on the six rows 2408-2412 that differ only in EM1
#   1..6, and whose 26 (UNDF, HOOKs) lands on 241a's jump to 24b1;
#   TDPF 2 (write_marked_value 323c -> 3240, put_marked_value 327c ->
#   3280) column 5, byte for byte (REFo 0, REFx 1, INTo/ATOMo/VECT0o/FLTo
#   2, INTx 4 ... VECT0x 7 re-stamped o at 3244-3247, UNDF.. 18 {REFx,
#   XR}); TDPF 0 (switch_on_constant 2425 -> 2420, hash_on_constant 2437
#   -> 2430, switch_on_non_list's label branch 2447 -> 2440) column 7:
#   row 0 the constants (2420 starts the switch on them), 2 the
#   structures, 4 UNDF, 6 the hooks, 8 EXREF, 10 MGHOK/EXMRF (all four
#   jump to 24b1, the suspension path), 12 REF and the rest.  TDPF 1
#   (column 6): met at u3e_ipl's wait (38d4, STRGx: column 6 lands on
#   38ef, column 7 on 38e3, both x := MDR1 and end: NOT discriminated
#   there; since the U3e nineteenth step discriminated by wait_value's
#   38d6 case branch on STRGx, 'ipl_tdar_tdpf1_col7' FAIL 1012; wait_atom's
#   3979 too, below).  Executed at 2447 (nil, ATOMo: column 7
#   byte 0, row 2440).  Injections 'tdar_col_tdpf' (column = TDPF),
#   'tdar_col6' (column 6: nil is 0 there too; the side case on VECT0o
#   tells them apart).
#
#   S_MDR2_OWN (OURS, with support): for these entries the S stage
#   leaves the operand as it was before the dereference in MDR2 (ODSF 2
#   is MDR2, as LABEL_ODSF).  Support, read not run: the free-a-cell
#   rows put MDR2 on the R19 list (3309 R19 := MDR2, [MAR1] := the old
#   head), so MDR2 is the REF to the cell the dereference went through;
#   3310's CNDF 9 tests it for REFo.  Executed at 3310 (COND false for
#   nil held directly).
#
#   S_REPORTS (OURS): the chain reports (pu.FLAG_CONDS 'MRP', 'COL') for
#   an operand held directly: COL false; MRP not given (raises if
#   formed).  Injection 'col_true'.
S_OTHER_ROW = 4         # the match bit's row offset; None (injection): the entry
TDAR_COLUMN = lambda tdpf: 7 - tdpf     # noqa: E731 (an injection replaces it)
S_MDR2_OWN = True
S_REPORTS_DIRECT = {'COL': False}
# F4 twenty-second milestone (2026-12-12): S_OTHER_ROW_MRP (INFERENCE,
# entry-scoped, inert outside F4: f4_count F4_SETUP fills it).  For an
# operand held directly with its MRB off (S_OTHER_ROW), the S stage's
# report MRP is the word's own MRB, off: MRP false, as X_TDAR_REPORTS
# gives it for switch_on_non_vector's direct operand and S_DIRECT_MRB_ROW
# for an MRB-on one (the word itself counted; MRP_SOME_ON).  Met at
# ipl:boot/0 68014, switch_on_non_atom on a VECT2o held directly: 32f2
# 32f3 2447 -> 2442, whose CNDF 7 EM1 1e forms cond MRP (the distinct
# sweep's top stop, 44 segments).  Injection 'off_sona_direct_mrp' (the
# old raise) and 'sona_direct_mrp_true' (MRP true: the rival).
S_OTHER_ROW_MRP = set()
S_OTHER_ROW_MRP_VALUE = False
# U3e fourteenth step (2026-12-03): X_TDAR_MAR2, the 'x_tdar' entries
# (switch_on_non_vector 2401, switch_on_constant 2425, both ODPF 2, ODSF
# 2, DFF 0) find A[x] as held in MAR2 (INFERENCE).  Support, held words:
# 2425 (and hash_on_constant's 2437) copy MAR2 to W10 at the entry; the
# match exit 2470 (2439 for hash_on_constant) and the REF row's 24a8 put
# W10 back in MAR2 and test its tag for REFo (CNDF 8 EM1 06); 2481 / 248d
# then read [MAR2] and, for a REFo, walk the chain 2482-249f giving the
# cells to R19: the single reference consumed, as switch_on_non_list's
# chain rows free theirs (3305-3309).  So MAR2 holds the operand before any
# dereference.  Only "its tag is not REFo" is discriminated (u3e_ipl 351
# and 356, {INTo, 4} held directly: 2481 reads [4] and the result is not
# used, as 350's 2497 read the MAR2 349's 34a0 left).  A probe with A[x] =
# {REFo, c}, c = {INTo, 4} (scratch, not pinned) takes the REF row
# 242c -> 24a6 -> 24a8 -> 248d: the else label, not the key's, so under
# x_tdar's reading (MDR1 := A[x], no dereference) a bound REF would part
# from pimm.py's g_word: what the S stage does for a REF operand was NOT
# decided (the ipl run met none until 1152: X_TDAR_DEREF, for
# switch_on_non_vector only).  Injection 'x_tdar_mar2_off'
# (u3e_ipl.py; OBSERVED: STOP 351 at 2481, the old pin).
X_TDAR_MAR2 = True
# F4 fifth milestone (2026-12-08): S_TAG_MAR2, the same for the 's_tag'
# entries (ODPF 6 ODSF 2: wait, wait_value, switch_on_non_list / _atom /
# _integer, get_value, get_nil, collect_value, wait_nil, wait_vector_N;
# ODPF 4 ODSF 0: wait_atom, wait_integer, get_bound_value, get_atom):
# MAR2 := the operand as held, before any dereference (INFERENCE, as
# X_TDAR_MAR2: the S stage's first fetch address).  Before it no s_tag
# form wrote MAR2, so a word reading it saw the previous instruction's
# (a000001f in the sweep).  Support, held words (mekbn --rtl): the
# single-reference frees through one REFo come in pairs that must name
# the same cell: wait's 38c1 R19 := {REFo, MAR1} (the entry row) and
# 38e0 / 38e6 / 38ec / 38c9 R19 := {R19's tag, MAR2} (rassy prints the
# REFo immediate; the run stamps R19's own tag), each with [MAR1] := the
# old R19 (other tags, through one REFo; segment 2980 runs 38d8 -> 38ec
# on a REFo to a STRGo); 38c3 R19 := MAR2 with [MAR2] := the old R19
# (read, not run); 2445 R19 := MAR2, [MAR1] := the old R19 (the switch rows,
# switch_on_non_atom / _integer / _list and switch_on_constant through a
# REFo); 3940 / 3942 R19 := {REFo, MAR2}, [MAR1] := the old R19
# (wait_atom).  Only a MAR2 whose address is the cell [MAR1] the
# dereference read makes these a free (the R19 list's head the freed
# cell); for one hop A[x] as held is that pointer.  NOT discriminated:
# A[x] as held vs the last pointer followed (they differ only on a chain
# of two or more).  Discriminated (f4_arms setup:s_tag_mar2_off) for
# switch_on_non_atom / _integer / _list, wait and collect_value; NOT
# discriminated for the ODPF 4 kinds (wait_atom, wait_integer,
# get_bound_value, get_atom), get_value, get_nil, wait_value, wait_nil,
# wait_vector_N (no case reads MAR2 there).  Inert here, as F4's other
# readings: switched on by ref/pu/f4_count.apply_f4 (the F4 runs), so the
# pinned U2/U3/U3e runs and the Bluespec lockstep keep their MAR2.
S_TAG_MAR2 = False
# F3 (C) continued, past 1152 (2026-12-06): X_TDAR_DEREF.  For
# switch_on_non_vector the S stage dereferences a REF operand (thesis
# printed p.137, "repeats the fetch until the tag is not ref", DOCUMENTED
# for the S stage), despite its nano-code's DFF 0: MDR1 := the value
# reached, TDAR from ITS tag, MAR1 := the last pointer followed
# (X_TDAR_MAR1_PTR, as S_CHAIN_MAR1_PTR), MAR2 := A[x] as held
# (X_TDAR_MAR2), the chain's reports MRP / COL (chain_reports).
# INFERENCE, word-scoped to this kind.  Support, held words: TGT column 3
# (TDPF 4) gives REFo / REFx the byte 00, so 2401's case_branch sends a REF
# held in A[x] to the row 2400, a JMPF 1 jump to 6c07, an entry of the
# syspsi micro-trap table 6c00-6c25 (every entry 'cancel, call 6c3N', each
# 6c3N+1 loading its class 0-7 into MDR1 before 6c40; 6c21, the
# illegal-instruction trap, is class 7, 6c07 class 3; 6c7d-6c96 write the
# registers out by exec_misc_write): a REF there is a trap, not an arm.
# Run at u3e 1152 (A0 {REFo, f2000009} -> {UNDF}): the UNDF row 241a ->
# 24b1 (A[x] := MAR1) -> 3a34-3a40, the guard's noting, as pimm.py's
# g_word.  Discriminated: the dereference (injection 'sonv_deref_off'),
# MAR1's tag ('sonv_mar1_addr').  NOT discriminated: MAR1 the last
# pointer vs A[x] itself (one hop: the same word).  The reports MRP /
# COL false here, discriminated ('sonv_mrp_true': 241a's MRP arm stamps
# A0 REFx; 'sonv_col_true': 24b1's COL arm pushes [W10], a leftover, onto
# R19 (its W10 source NOT decided); OBSERVED in
# ref/pu/readme/u3e.md "U3e, F3 family (C), past 1152").  Not
# run: a REF to a bound word, a chain of two, an MRB on in the chain.
# switch_on_constant (the same nano-code but TDPF 0, column 7, whose REF
# byte 12 has its own row 242c) is left without the dereference: open.
# F4 fourth milestone (2026-12-08): switch_on_constant dereferences too
# (INFERENCE, OURS form; ref/pu/readme/f4.md "F4, fourth milestone" 3).
# Without it, a REF to an atom took the else label and 50 MODEL-STARTED
# segments reached suspend with nothing noted (R18 STALE); with it the
# held words match through the REF (REFx: A[x] := the atom, MRB off), note
# an unbound variable (R17 / R18 / SUSPF, 3a33-), and free a REFo's cell
# with R19 := MAR2 (the open MAR2 item).  f4_arms soc_*; injection
# 'soc_no_deref' (f4_arms setup:soc_no_deref).
X_TDAR_DEREF = {'switch_on_non_vector', 'switch_on_constant'}
X_TDAR_MAR1_PTR = True    # injection 'sonv_mar1_addr' (MAR1 := {INT, the cell})
X_TDAR_FORCE = {}         # injections 'sonv_mrp_true', 'sonv_col_true'
X_TDAR_REPORTS = True   # 'x_tdar' (switch_on_non_vector) gives MRP / COL; injection 'sonv_reports_off'
# U2, 2026-11-27, seventh session: for these entries, an operand held
# directly (no pointer followed) leaves MAR1 with a value the harness
# does not know: pu.STALE (OURS).  The S stage loads MAR1 with the last
# cell the dereference read (S_ENTRY); with none read, what MAR1 holds is
# not documented.  STALE may be copied (get_value's 0c0c W1d := MAR1,
# 0c0d XR := W1d) but an address, a write or a test with it raises, so a
# run that ends shows the value does not matter there.  Injection
# 's_mar1_kept' (MAR1 keeps the previous instruction's value, the old
# behaviour).
S_MAR1_DIRECT_STALE = True
# F1 close (2026-12-05): an ODPF 6 entry whose ODSF is 1 (collect_vector,
# code, module, log_event) and whose operand is held directly loads MAR1
# with the operand's value field, the structure's address (INFERENCE:
# ODSF 1 names MAR1 as NANO_ODPF1's ODSF_MAR does; the ODSF 2 entries
# keep S_MAR1_DIRECT_STALE).  Decided at collect_vector's row 4 (3012 ->
# 306c-307c, u3e_ipl 358, a VECT4o held directly, the one reference):
# 306c MDR1 := MAR1, 307a MDR2 := {VECT0x, MDR1}, 307b writes it into the
# size-4 free list's head (10 : 4) and 307c the old head into [MAR1]'s
# first cell: the vector freed onto its sized list (the inverse of
# u3_goals.declare_sized_pop).  Injection 's_mar1_odsf1_off' (u3e_ipl.py).
S_MAR1_ODSF1 = True
# F4 sixteenth milestone (ref/pu/readme/f4.md "sixteenth milestone"; the F4
# second scout's 'odsf2_direct' and 'odpf4_other', ref/pu/readme/
# f4_ahead2.md section 4), INFERENCE, entry-scoped, inert outside F4
# (f4_count.apply_f4 fills the sets):
#   S_MAR1_ODSF2_ENTRIES: an ODPF 6 ODSF 2 entry whose operand is held
#     directly loads MAR1 with its value field, as S_MAR1_ODSF1 (where
#     S_MAR1_DIRECT_STALE leaves STALE).  Decided at get_value's atomic row
#     (0c0c W1d := MAR1, 0802 MAR1 - XR, 0841 alf_equal, 0860 'end if'):
#     two equal atoms end the instruction, as pimf's unify;
#   S_OTHER_ODPF4_ENTRIES: S_OTHER_ROW's rule at an ODPF 4 entry (another
#     tag held directly, MRB off: row 4, COND := the tag test).  Decided at
#     get_bound_value 3, 0 on two VECT2o (3890 'jump 0cd0', the general
#     unify's vector arm 0810-081e, the goal {COD, 21d}); row 0 (3880)
#     would bind A3 as a variable.
S_MAR1_ODSF2_ENTRIES = set()
S_OTHER_ODPF4_ENTRIES = set()
# F4 thirty-third milestone, INFERENCE, entry-scoped, inert outside F4:
#   S_DIRECT_MRB_ODPF4_ENTRIES: S_DIRECT_MRB_ROW's rule (another tag held
#     directly, MRB on: SRP false, COL false, row 5) at an ODPF 4 entry.
#     Decided at get_bound_value on a constant VECT2x against a VECT2o
#     (ipl:boot/0 199293709, 3894 -> 0cd4 -> 0c0a, the unifier's vector arm)
S_DIRECT_MRB_ODPF4_ENTRIES = set()
# F4 seventeenth milestone (owner decision 23; ref/pu/readme/f4.md
# "seventeenth milestone"), INFERENCE, entry-scoped, inert outside F4:
#   S_MAR1_ODPF3_ENTRIES: an ODPF 3 entry whose nano-code ODSF is 1 and
#     whose operand is held directly (no REF followed) and takes the
#     immediate's own row with its MRB off loads MAR1 with the operand's
#     value field, the structure's address: S_MAR1_ODSF1's rule (ODSF 1
#     names MAR1) at ODPF 3.  put_reused_structure is the one ODPF 3
#     entry with ODSF 1 (census of the decode table: ODSF 2 20, 0 4, 1 1).
#     Decided at boot/0 instruction 2986 (A0 = {VECTo, h} held directly):
#     31e8 reads [MAR1] and 31e9 tests it for VDESC (CNDF 9 EM1 0d), so
#     the reading MAR1 = h makes 31e8-31e9-31f3 read the header and end
#     (the long vector reused in place, R02 := the descriptor); without it
#     MAR1 keeps the previous instruction's address and the run takes the
#     allocating arm 31f4-31f7 (the sixteenth milestone's FINDING 1, whose
#     header writes looked misread).  VECTx (MRB on) and a REF-reached
#     vector are NOT run (the existing last-cell rule stays for a REF).
S_MAR1_ODPF3_ENTRIES = set()
# U3, third step (2026-11-27): the other side of the tag test reached
# THROUGH pointers (an operand that is a REF to a variable cell: the
# suspension's first instruction, switch_on_non_list on an unbound
# argument).
#
#   S_CHAIN_ROW (INFERRED; the two reports DOCUMENTED): the row is 4 |
#   code, code = (SRP false) | (COL true) << 1, where the S stage's two
#   dereference reports are those of the thesis (printed p.138, Fig. 3-23,
#   read from the page image 2026-11-27): SRP "every MRB in the chain is
#   off" (the pointers followed and the word reached), COL "the first two
#   pointers' MRBs are off" (the figure's four cases: ref o -> list o
#   yes/yes; list o held directly yes/no; ref o -> ref o -> list x no/yes;
#   ref x -> list o no/no).  The code fits the match side's four rows of
#   switch_on_non_list as read (3300 row 0: held directly, SRP yes COL no;
#   3304 row 1: re-stamps the list LISTx, SRP no; 3308 row 2: frees the
#   variable cell through 3305-3309, COL yes; 330c row 3: both, then
#   247b), not run there: the match side keeps S_ENTRY.  The reports go
#   to the flags MRP (since U3e's eleventh step NOT SRP: MRP_SOME_ON) and COL.  MAR1 is
#   the last cell the dereference read (as S_ENTRY), MDR1 what it read,
#   MDR2 the operand as it was (S_MDR2_OWN).  Injections 'chain_row_srp'
#   (code from SRP true), 'chain_row_off' (raises again).
S_CHAIN_ROW = True
#   S_DIRECT_MRB_ROW (U3e fourth step, 2026-11-30; INFERENCE): S_CHAIN_ROW's
#   code for the chain of no pointers, an operand of another tag held
#   directly with its MRB ON (u3e_ipl instruction 39, switch_on_non_list
#   on {STRGx, ..} in A0): SRP false (Fig. 3-23's "every MRB in the
#   chain is off", the word reached counted, as chain_reports counts it
#   and as the figure's "list o held directly" gives SRP yes for MRB
#   off), COL false (no pointers, S_REPORTS_DIRECT): row 4 | 1.  With the
#   MRB off the same code gives row 4, S_OTHER_ROW, as executed.  Run
#   at instructions 39-41 (switch_on_non_list, switch_on_non_atom, wait,
#   each on a {STRGx, ..}).  NOT discriminated: rows 4 and 5 of the two
#   switches (3310 / 3314, 32f2 / 32f6) both compute the label and jump to
#   2447 (row 4 adds a CNDF 9 test of MDR2, not used on that path); wait's
#   row 4 (38d0: x := MDR1, end at 38fe) and row 5 (38d4, a case branch on
#   TDAR to 38ef: x := MDR1, end) are different words with the same
#   effect here.  Injections 'direct_mrb_row_off' (None: the old raise,
#   STOP 39), 'direct_mrb_row4' (PASS, as said).
S_DIRECT_MRB_ROW = 1
# U3e tenth step (2026-12-01): an ODPF 2 entry with a tag immediate
# (b_shift_left 2980, b_subtract 2938, b_add 2928: each a JMPF f 'call if
# not cond' to the operand's dereference, 29b8 / 2979) tests the S stage's
# tag test of A[x] against the immediate, as the s_tag forms' entries do
# (pu.cond, cond_cycle 'S').  INFERENCE (the S stage's test, s_tag's;
# the call's arm rassy jmpf/9 arm f HELD-SOURCE).  Before it the entry's
# JMPF f tested a COND some EARLIER instruction left: True at every
# b_shift_left of the ipl run (79-158, by chance), False at 170's
# b_subtract (the call to 2979 taken, then the exception path to 1927).
# Injection 'odpf2_s_cond_off' (u3e_ipl.py).
ODPF2_S_COND = True
# U3e eighteenth step (2026-12-04): the same ODPF 2 entry for an operand of
# ANOTHER tag (ODPF2_OTHER_ENTRY, INFERENCE): the start is the entry itself
# (no other row), MDR1 := A[x] as held, and the S stage's tag test COND
# false, so the entry's JMPF f takes its 'call if not cond' to the
# operand's dereference (b_add 2928 -> 2979: MAR1 := A[x], call 0ce0;
# 297a MDR2 := A[y] again, return).  Support: the call exists only for an
# operand that is not the immediate's tag, and it needs no other start.
# Scoped to the tags run (ODPF2_OTHER_TAGS: REFo, u3e_ipl 636 b_add);
# others still raise.  Injection 'odpf2_other_off' (u3e_ipl.py).
ODPF2_OTHER_ENTRY = True
ODPF2_OTHER_TAGS = {0x06}
# F3 family (A) (2026-12-05, SYNTHETIC: ref/pu/synth_check.py): REFx too
# (the census's commonest body operand after INTo: b_and 853797, b_shift_right
# 850030 instructions with A[x] a REFx).  The same entry, COND false, the
# call to the operand's dereference (2979 / 29b8: MAR1 := A[x], call 0ce0),
# where 0ce1 returns at once on the INTo it reads, nothing freed (the MRB
# on: a shared reference).  INFERENCE (as REFo); discriminated by the
# result on x = {REFx, -> 1} (b_add P + 1, b_and P & 1 = 0, and R19 kept).
# Injection 'synth_odpf2_refx_off' (STOP again).  A REFx y (0d88 -> 0da2's
# ADF 3) is NOT run.
ODPF2_OTHER_TAGS.add(0x07)
ODPF2_OTHER_DEREF = True
# F4 twenty-first milestone, owner decision 31 (2026-12-11, "do
# recommended"; docs/pu_fast_plan.md): ODPF2_UNBOUND_ROW (INFERENCE).  For
# the same ODPF 2 entry, an operand whose S-stage dereference ends at an
# unbound variable (TGT column 5's unbound row, UNBOUND_ROW5, the row
# get_nil and the wait instructions' chain rows key on: S_COL_ONE_UNBOUND)
# starts at the entry's other row, entry | 4: every body entry here has
# the same eight words, entry | 4 = 'call 0d87' (2928 | 4 = 292c, 2938 |
# 4 = 293c, 2980 | 4 = 2984, ...; family (A)'s FAMA3_ODPF2_ROW for a
# non-integer held directly), and 0d87's dereference reaches 0dd9 -> 4d80,
# the shared suspension (decision 25), on an unbound end.  Before it the
# entry itself ran with COND false: 2979 -> 0ce0 returned at once on the
# REFx, and 2929 added the unbound cell's 0 (A7 := {INTo, 2} at boot/0
# 5131), against pimm.py's suspension.  Scoped as narrowly as the evidence
# allows, and inert outside F4: ODPF2_UNBOUND starts empty and f4_count's
# F4_SETUP adds each (kind, x's tag as held, the end's tag) the counted
# run met on ipl:boot/0, one through one pointer each: (b_add, REFx, UNDF)
# 5131, (b_multiply, REFx, HOOKx) 5138 (a variable b_add's goal already
# waits on), (b_add, REFo, UNDF) 5140.  NOT run: y unbound (0d88), other
# kinds (b_subtract, b_shift_left, ...), the other combinations, a chain
# of two, HOOKo / MHOOK ends.  A bound end (REFx -> INTo, synth_check's
# synth_odpf2_refx; REFx -> INTx at boot/0 5206) keeps the entry.
# Injections 'off_odpf2_unbound_*' (f4_count: each triple left out) and
# 'odpf2_unbound_row7' (entry | 7, the illegal-x exit: the rival row).
ODPF2_UNBOUND_ROW = 4
ODPF2_UNBOUND = set()
#   S_MATCH_MRB_ON (U3e eleventh step, 2026-12-01; INFERENCE): S_CHAIN_MATCH
#   also when the word reached through pointers is the immediate's tag
#   with its OWN MRB on ({REFx, S} -> {LISTx, ..}), by the same chain code
#   (SRP false: an MRB on; COL from the reports): row 1 here.  Met in the
#   stream program at 35 / 52 (switch_on_non_list on {REFx, S}, S bound
#   by get_bound_value to {LISTx, ..} under MRP_SOME_ON / BIND_MRB): 3304
#   re-stamps A0 LISTx, then 3301, the list's arm, as for {LISTo, ..}
#   before.  The tag held directly with its MRB on (no pointer) is NOT
#   covered (still raises).  Injection 'match_mrb_on_off' (u3_goals: the
#   old raise, STOP 35).
S_MATCH_MRB_ON = True
#   S_MATCH_DIRECT_MRB (U3e seventeenth step, 2026-12-04; INFERENCE): the
#   immediate's tag held DIRECTLY with its MRB on (no pointer; u3e_ipl
#   472, switch_on_non_list on {LISTx, ..} in A0), by S_CHAIN_ROW's code
#   for a chain of no pointers, as S_DIRECT_MRB_ROW reads it for another
#   tag: SRP false (the word reached counted), COL false (no pointers,
#   S_REPORTS_DIRECT): row 0 | 1, switch_on_non_list's 3304 (re-stamps
#   the list LISTx, then 3301, the list's arm), as S_MATCH_MRB_ON's.
#   Injections, OBSERVED: 'match_direct_mrb_off' (None: the old raise,
#   STOP 472) and 'match_direct_mrb_row0' (row 0, the entry: STOP 472 at
#   3309, CCF; so row 1 is told from row 0 by a stop, not by a value).
S_MATCH_DIRECT_MRB = 1
#   S_MATCH_MRB_ODPF4 (F4 twenty-first milestone, 2026-12-11; INFERENCE,
#   entry-scoped, inert outside F4: f4_count F4_SETUP fills it):
#   S_MATCH_MRB_ON's rows (S_CHAIN_MATCH's code) for an ODPF 4 s_tag
#   entry.  wait_integer (39a0, ODPF 4, TDPF 1) on a REFx to {INTx, 0}
#   (ipl:boot/0 5229, the variable b_add's goal waited on, bound since):
#   SRP false (an MRB on), COL false (the REFx's own MRB): row 1 =
#   39a4-39a5, the compare with c16 and A[x] := {INTo, MDR1} (the MRB
#   dropped), the end if equal, else 39a6-39a7 to the alternative.  The
#   row's shape is the match-with-MRB-on row's (switch_on_non_list's 3304
#   re-stamps too).  Rows 2 / 3 (COL) and the INTx held directly NOT run.
#   Injection 'off_wint_mrb_match' (f4_count: the old raise).
S_MATCH_MRB_ODPF4 = set()
#   S_CHAIN_MATCH_ODPF4 (F4 thirty-third milestone; INFERENCE, entry-scoped,
#   inert outside F4): S_CHAIN_MATCH's row 1 for an ODPF 4 s_tag entry whose
#   operand reaches the immediate's tag, MRB off, through a chain with an
#   MRB on ({REFx, cell} -> {ATOMo, 0}, wait_atom, ipl:boot/0 199504818):
#   SRP false: 3964 3965 (the value re-tagged, nothing freed), where the
#   entry's row 0 (3961 3962) puts the cell on R19 although other words
#   still hold the REFx (two in memory at 199504818).  wait_integer's 39a4
#   39a5 the same; the fourth milestone read row 0 there (MODEL-STARTED
#   3334, 'the S stage's MRB test reads the value's MRB'), which this
#   replaces.
S_CHAIN_MATCH_ODPF4 = set()
#   S_OTHER_AT_ENTRY (F4 thirty-third milestone; INFERENCE, entry-scoped,
#   inert outside F4): no TGT row for a packed guard entry (3abe / 3ac1 /
#   3ac4 / 3ac7 / 3aca are three words apart, family_e.md's open question on
#   them): another tag held directly starts at the entry itself, whose own
#   branch then fails.  Decided at `code` on a VECT3o (ipl:boot/0 199878607):
#   with the row, 3ada alone adds 1 to the XR of the routine before and the
#   program loops on the instruction; at the entry, 3aca (XR := R04, MDR2 :=
#   R11) jumps to 3ac6, R04 := MDR2, the alternative.  module the same: 3ac7
#   jumps to 3ad9 3ada, R04 := R11 + 1 (3ad7 3ad8 are another routine's)
S_OTHER_AT_ENTRY = set()
#   S_CHAIN_MAR1_PTR (INFERRED): on these rows MAR1 holds the last pointer
#   the dereference followed, its tag included ({REFx, cell} for a shared
#   variable), not the bare address S_ENTRY gives (tag 0).  Decided at
#   24b1 (switch_on_non_list's suspension path: x := MAR1, and pimm.py
#   leaves the register as it is: the REF to the variable) and 3a34 (MDR1
#   := MAR1, kept in R18, rassy 'sst', the suspension stack's cache: a
#   pointer to the variable, as VPIM's s_PushSuspendStack takes a REF).
#   Injection 'chain_mar1_bare' (the bare address): FAILs at the
#   instruction (A0 rewritten untagged).
S_CHAIN_MAR1_PTR = True
#   S_CHAIN_MATCH (U3d, 2026-11-28; INFERRED): on the immediate's side,
#   an ODPF 6 operand reached through pointers with an MRB on in the chain
#   (SRP false) takes row 1 | COL << 1, the chain code of S_CHAIN_ROW, not
#   the entry.  Decided at the stream program's resumed consumer:
#   switch_on_non_list on {REFx, S}, S bound to a list, takes 3304 (A0 :=
#   {LISTx, cell}: the list re-stamped shared, then 3301), where the entry
#   (3300, COND false) jumps to 3305-3309 and puts S's cell, which the
#   other consumer still holds, on the R19 free list.  With SRP true, for
#   switch_on_non_list and wait_nil the two readings agree: row 0 with
#   COND false and row 2 both free the one cell the single reference
#   reached (3300 -> 3305 / 3308 -> 3305; 3981 frees MAR1, 3988-3989 MAR2
#   = the same cell), so S_ENTRY stands there.  OPEN TENSION: for get_nil
#   (3828), get_bound_value (3888) and get_value (38a8) row 2 first calls
#   0cf1 / 0cf0 (a pointer cell pushed on R19), where the entry's row 0
#   does not; the stream run takes row 0 through a REFo at get_nil
#   (instructions 32, 49, 66) and get_bound_value (41, 58), and pimm.py
#   frees nothing: NOT discriminated.
#   Read, not run: row 1 of get_nil (3824, {ATOMx, 0}) and wait_nil (3984).
#   Injection 'chain_match_off' (the entry, as before).
S_CHAIN_MATCH = True
#   S_CHAIN_ODPF4 (U3d, 2026-11-28; INFERRED): the same rows for an
#   ODPF 4 entry reached through pointers on another tag (get_bound_value
#   x, y with x a REFx to a hooked variable: the compiled stream
#   program's producer binding the stream two consumers wait on).  The
#   32 words behind 3880 are 8 rows of 4 as behind 3300: rows 0-3 bind
#   the variable ([MAR1] := MDR2; rows 2-3 first push the cell on R19
#   through 0cf1-0cf9, as switch_on_non_list's row 2 frees it; rows 1 and
#   3 go on to 0c08), rows 4-7 hand the pair to the unifier (0c0a: MDR2
#   := W18, jump 0c60), each after its own call (0cd0, 0cd4, 0cda,
#   0cdc).  Injection 'chain_odpf4_off' (raises again).
S_CHAIN_ODPF4 = True
#   S_TDAR_ODPF4 (U3d second step, 2026-11-28; INFERRED): an ODPF 4 entry
#   reached through pointers loads TDAR as S_TDAR does (column 7 - TDPF,
#   the dereferenced tag), for pu.RULES['jmpf3_s_tdar'].  Executed at
#   wait_atom's 3979 (TDPF 1, column 6, UNDF -> 16, 3950 -> 3a38); since
#   U3d's fourth step (S_COL_ONE_UNBOUND) at row 4's 3972, the same base.
#   Injection 'tdar_odpf4_off' (no TDAR: STOP at 3972, was 3979).
S_TDAR_ODPF4 = True
# The injection 'chain_row_srp' (CHAIN_SRP_TRUE: the row from SRP true,
# row 4 = 3310 for a REFx chain) changes nothing on the suspend program's
# path: 3310's CNDF 9 (MDR2, the operand {REFx, X}, a REFo?) is false as
# 3314's CNDF 3 with no ALU (pu.RULES['cnd_noalu_poison'] 'zero').  Since
# U3d it STOPs the stream program at 24 (get_bound_value row 4 for 5,
# 0c74): discriminated there.
CHAIN_SRP_TRUE = False


def last_pointer(mem, own):
    """The last pointer the dereference followed (tag and address): the
    word whose address is the cell reached."""
    w = own
    while mem.get(w[1], (0, 0))[0] & ~1 == 0x06:
        w = mem[w[1]]
    return w


# U3d fourth step (2026-11-28):
#
#   S_COL_ONE_UNBOUND (INFERENCE): COL is false when the dereference
#   followed ONE pointer and reached an unbound word (TGT column 5's row
#   12: UNDF, the hooks HOOKo/x, MHOOK, MGHOK, the exported forms EUNDF /
#   EHOOK / EMHOK, EXREF, EXVAL, RHOOK).  The cell reached is then the
#   variable itself, live, not a pointer cell to collect.  From the held
#   words: (1) row 6's (COL) unbound arm, 0d52 (behind get_nil's 0cda
#   multiway, column 5), goes to 0cf8, which pushes the cell the operand
#   points at on the R19 free list; under COL true for REFo -> {MHOOK, r}
#   it frees the hooked variable X and the bind at 0c26 then reads the
#   free list's link (0c26 -> 09fa -> 0a2e -> 6c21, the illegal-
#   instruction trap); its other entry, 0cf1-0cf7, reads [[MAR2]], a
#   chain of two pointer cells; (2) row 4's (no COL) unbound arm, 0d32
#   behind 0cd8, returns with nothing freed; (3) row 4's first word tests
#   the operand's own tag for REFo (get_nil 3830, wait_atom 3970,
#   collect_value 3010: CNDF 8 EM1 REFo), which only means something if
#   row 4 is also reached through one pointer.  It also fits S_CHAIN_MATCH's
#   open tension: get_nil on {REFo, UNDF} takes row 0, not row 2 (3828,
#   0cf1): the same COL-false reading on the match side.  Claimed for the
#   unbound class only; a bound word reached through one REFo (Fig. 3-23's
#   'ref o -> list o', COL yes) is unchanged.  Executed: twovar's two
#   wait_atoms (3970-3972, where 3978-3979 ran before; both match
#   pimm.py), collect_value (3010) and get_nil (3830 -> 0cd8 -> 0d32 ->
#   3832 -> 0c02: the bind and the MHOOK ring walk).  Injection
#   'col_one_unbound_off' (the literal pointer-MRB reading): twovar STOP
#   11 at 6c21.
S_COL_ONE_UNBOUND = True
UNBOUND_ROW5 = 0x12     # TGT column 5's row of the unbound tags (pu_sysinit.tgt)


# U3e eleventh step (2026-12-01): MRP_SOME_ON (INFERENCE).  The flag
# rassy calls MRP ('cond MRP', CNDF 7 EM1 1e; the name HELD-SOURCE) is
# the COMPLEMENT of Fig. 3-23's SRP: true when some MRB in the chain (the
# pointers followed or the word reached) is on, "a multiply referenced
# path".  Read before as SRP itself (S_CHAIN_ROW's note above, INFERRED,
# never discriminated: every word that tests it had run on chains with
# an MRB on, where the two readings differ only in what the next word
# does, and no pinned run compared that).  Decided at u3e_ipl 176,
# switch_on_non_list on {REFo, f2000006}, f2000006 {UNDF, 0}: 2444 forms
# cond MRP, 24b1 ('call if cond', RULES['jmpf_b_call']) calls 24b8, whose
# TGIF 3 stamp (EM2 07) rewrites A[x] and MAR1 as {REFx, ..}.  Under the
# SRP reading an all-white chain was stamped REFx, so the noted
# reference (R18) and the suspension's hook went shared where nothing
# shares them; under this one 24b8 marks only a variable reached through
# an MRB-on path, which is PDSS's dereference (emulator/deref.c,
# MRBGC_SWITCH: SetAll(reg, REF, var, MRBON) for an unbound end reached
# through a pointer with its MRB on, MRBOFF for an all-off chain;
# HELD-SOURCE, the lineage emulator) and pimm.py's deref.  The same
# reading at get_bound_value's 0cd4 (cond MRP -> 0cd7 set sw00 -> 0c84
# writes the bound list with its MRB on, the stream program's 24) gives
# PDSS's get_value (emulate.c 1679-1684: the value bound with Mrbof(regx)
# | Mrbof(regy)), declared against pimm.py's bind (u3_goals BIND_MRB).
# Injection 'mrp_srp' (u3e_ipl.py: the old reading, FAIL 176 as pinned
# before, sha1 ff8d1cb67c37).
MRP_SOME_ON = True


def mrp_flag(srp):
    """The flag MRP from the S stage's report SRP (every MRB in the chain
    off): MRP_SOME_ON reads MRP as its complement."""
    return not srp if MRP_SOME_ON else srp


def chain_reports(mem, own, data, tgt5=None):
    """The S stage's two dereference reports (Fig. 3-23) for the operand
    own, dereferenced to data: (SRP, COL).  tgt5: TGT column 5, for
    S_COL_ONE_UNBOUND."""
    ptrs = []
    w = own
    while w[0] & ~1 == 0x06:
        ptrs.append(w)
        w = mem[w[1]] if len(ptrs) < 64 else (0, 0)
    words = ptrs + [data]
    srp = not any(x[0] & 1 for x in words)
    col = bool(ptrs) and not any(x[0] & 1 for x in words[:2])
    if S_COL_ONE_UNBOUND and tgt5 is not None and len(ptrs) == 1 \
            and tgt5[data[0] & 63] == UNBOUND_ROW5:
        col = False
    return srp, col


class SStageUnknown(KeyError):
    """An S-stage set-up this stand-in does not model."""


def deref(pu, w):
    """The S stage's dereference (thesis p.137): follow REF cells until
    the tag is not a REF.  Returns (data, address of the last cell read
    or None).  OURS as a mechanism stand-in (DOCUMENTED that it is done
    in the S stage, not how its result is laid out in the registers)."""
    last = None
    while w[0] & ~1 == 0x06:
        last = w[1]
        if last not in pu.mem:
            raise SStageUnknown('S-stage dereference of %x, never written' % last)
        w = pu.mem[last]
    return w, last


def setup(pu, name):
    """Load the E-stage registers for the instruction pu.ir; return the
    start microaddress."""
    fw = pu.fw
    pu.tdar = None          # a multiway set-up never outlives its instruction
    for k in ('MRP', 'COL'):    # nor do the S stage's chain reports (S_REPORTS)
        pu.flags.pop(k, None)
    idx, start, imm = kl1_entries(fw)[name]
    nc = nano(fw, idx)
    form = FORMS.get(base(name))
    if form is None:
        raise KeyError('no set-up form for %s' % name)
    t, v = pu.ir
    mdr, mar = form
    pu.ir_c8 = base(name) in IR_C8
    if mdr == 's_odpf3':
        if nc['ODPF'] != 3 or imm is None:
            raise SStageUnknown('ODPF 3 start for %s: ODPF %d, immediate %s'
                                % (name, nc['ODPF'], imm))
        data, last = deref(pu, pu.an[pu.ir_field(mar)])
        pu.wr[mekbn.MDR1] = data
        if last is not None:
            pu.wr[mekbn.MAR1] = (0, last)
        code = 0 if data[0] & ~1 == imm & ~1 else 1
        if last is None and code == 0 and not data[0] & 1 and nc['ODSF'] == 1 \
                and base(name) in S_MAR1_ODPF3_ENTRIES:
            pu.wr[mekbn.MAR1] = (0, data[1])        # S_MAR1_ODPF3_ENTRIES (F4 seventeenth)
        if S_TDAR_ODPF3:
            # S_TDAR_ODPF3 (U3d, below): TDAR from the TGT, as ODPF 6
            pu.tdar = ('S', pu.tgt[TDAR_COLUMN(nc['TDPF'])][data[0] & 63])
        if ODPF3_SHIFT is None:         # injection: the entry whatever the tag
            return start
        return start | code << ODPF3_SHIFT
    if mdr == 's_odpf0':
        # the ODPF 0 start with a tag immediate (FORMS 'put_marked_value')
        if nc['ODPF'] != 0 or imm is None:
            raise SStageUnknown('ODPF 0 start for %s: ODPF %d, immediate %s'
                                % (name, nc['ODPF'], imm))
        own = pu.an[pu.ir_field(mar)]
        if ODPF0_OWN_ROW and not _pu.is_stale(own) and own[0] == imm:
            # the immediate's own row (U3e eighteenth step, ODPF0_OWN_ROW
            # below): the entry itself, MAR1 := A[y]'s pointer
            pu.wr[mekbn.MAR1] = (0, own[1]) if ODPF0_OWN_MAR1 else _pu.STALE
            pu.wr[mekbn.MDR1] = _pu.STALE
            pu.tdar = None
            return start
        if not _pu.is_stale(own) and own[0] == imm | 1 and ODPF0_REFX_ROW is not None \
                and (base(name), own[0], deref(pu, own)[0][0]) in ODPF0_REFX:
            # ODPF0_REFX_ROW (F4 twenty-second milestone, owner decision 32,
            # above): the twin starts at a row of its own (4: the other row)
            pu.wr[mekbn.MDR1] = own
            # MAR1 := the REF's pointer, as the own row gives it
            # (ODPF0_OWN_MAR1); write_marked_value's 3241 reads [MAR1]
            # (put_marked_value's 327c loads MAR1 itself).  Injection
            # 'odpf0_refx_mar1_stale'
            pu.wr[mekbn.MAR1] = (0, own[1]) if ODPF0_REFX_MAR1 else _pu.STALE
            pu.tdar = ('S', pu.tgt[ODPF0_COLUMN(nc['TDPF'])][own[0] & 63])
            if ODPF0_REFX_ROW == 0:     # the rival 'odpf0_refx_row0': the own row's form
                pu.wr[mekbn.MAR1] = (0, own[1])
                pu.wr[mekbn.MDR1] = _pu.STALE
                pu.tdar = None
            return start | ODPF0_REFX_ROW
        if _pu.is_stale(own) or own[0] & ~1 == imm & ~1:
            # the immediate's MRB-on twin (REFx): not run, so not decided
            # (entry or entry | 4) but ODPF0_REFX's triples
            raise SStageUnknown('ODPF 0 start for %s on tag %s: the immediate\'s row not run'
                                % (name, 'STALE' if _pu.is_stale(own) else '%02x' % own[0]))
        pu.wr[mekbn.MDR1] = own
        pu.wr[mekbn.MAR1] = _pu.STALE
        if ODPF0_TDAR:
            pu.tdar = ('S', pu.tgt[ODPF0_COLUMN(nc['TDPF'])][own[0] & 63])
        if ODPF0_OTHER_ROW is None:     # injection: the entry whatever the tag
            return start
        return start | ODPF0_OTHER_ROW
    if mdr == 's_odpf7':
        # FORMS 'set_marked_value' (U3e eighteenth step, below)
        if nc['ODPF'] != 7 or imm is None:
            raise SStageUnknown('ODPF 7 start for %s: ODPF %d, immediate %s'
                                % (name, nc['ODPF'], imm))
        own = pu.an[pu.ir_field(mar)]
        if _pu.is_stale(own) or own[0] not in ODPF7_TAGS_RUN:
            raise SStageUnknown('ODPF 7 start for %s on %s: not run'
                                % (name, 'STALE' if _pu.is_stale(own) else 'tag %02x' % own[0]))
        pu.wr[mekbn.MDR1] = own
        rec = pu.r.get(R_REC)
        pu.wr[mekbn.MAR1] = (0, (rec[1] + pu.ir_field('x')) & 0xffffffff) if ODPF7_MAR1_ARG \
            else _pu.STALE
        if ODPF7_COND is not None:
            t = own[0] & ~1 if ODPF7_COND_MRB_BLIND else own[0]
            pu.cond, pu.cond_cycle = (t == imm) == ODPF7_COND, 'S'
        return start
    if mdr == 'f_r_r':
        # FORMS 'integer_to_floating_point' (U3e fifteenth step, above)
        if nc['ODPF'] != 0 or nc['OS1F'] != 1 or nc['OS2F'] != 4:
            raise SStageUnknown('f_r_r start for %s: ODPF %d, OS1F %d, OS2F %d'
                                % (name, nc['ODPF'], nc['OS1F'], nc['OS2F']))
        d1, _ = deref(pu, pu.an[pu.ir_field('y')])
        pu.wr[mekbn.MDR1] = d1
        pu.wr[mekbn.MDR2] = (0, pu.ir_field('x')) if FRR_MDR2_FUNCTION else d1
        return start
    if mdr == 's_odpf3_xy':
        # the two-operand ODPF 3 start (FORMS 'less_than', below)
        if nc['ODPF'] != 3 or imm is None:
            raise SStageUnknown('ODPF 3 start for %s: ODPF %d, immediate %s'
                                % (name, nc['ODPF'], imm))
        d1, _ = deref(pu, pu.an[pu.ir_field('x')])
        d2, _ = deref(pu, pu.an[pu.ir_field('y')])
        pu.wr[mekbn.MDR1], pu.wr[mekbn.MDR2] = d1, d2
        ok = [d[0] & ~1 == imm & ~1 for d in (d1, d2)[:ODPF3_XY_TESTED]]
        if ODPF3_XY_COND is not None:
            pu.cond, pu.cond_cycle = all(ok) if ODPF3_XY_COND else not all(ok), 'S'
        return start | (0 if all(ok) else 1) << ODPF3_SHIFT
    if mdr == 'label':
        pu.wr[mekbn.MDR1] = (0, (pu.pc + 2 + sx16(v)) & 0xffffffff)
        if nc['ODPF'] == 1 and NANO_ODPF1:
            # enqueue_goal (U3): the pop of R(10 | EMO1) = R1b, the head
            # into ENQ_HEAD (ODSF 2), as NANO_ODPF1
            reg = {'MAR1': mekbn.MAR1, 'MAR2': mekbn.MAR2,
                   'MDR2': mekbn.MDR2}.get(ENQ_HEAD.get(nc['ODSF']))
            if reg is None and nc['ODSF'] in ENQ_HEAD_STALE:
                return start            # ENQ_HEAD_STALE: nothing loaded (below)
            if reg is None:
                raise SStageUnknown('label set-up with a pop, ODSF %d: not run here' % nc['ODSF'])
            pu.wr[reg] = (0, pu.r[0x10 | nc['EMO1']][1])
        return start
    if mdr == 'label_odsf':
        # U3e: the label's address into the register ODSF names, read as
        # ODSF_MAR names it (1: MAR1)
        reg = {'MAR1': mekbn.MAR1, 'MAR2': mekbn.MAR2}.get(LABEL_ODSF_MAR.get(nc['ODSF']))
        if reg is None:
            raise SStageUnknown('label set-up for %s with ODSF %d: not run here'
                                % (name, nc['ODSF']))
        pu.wr[reg] = (0, (pu.pc + 2 + sx16(v)) & 0xffffffff)
        if LABEL_ODSF_MDR2_EMO1 and nc['ODSF'] in LABEL_ODSF_MDR2_EMO1:
            # U3e fourth step: R(10 | EMO1) into MDR2 (LABEL_ODSF_MDR2_EMO1, above)
            pu.wr[mekbn.MDR2] = pu.r.get(0x10 | nc['EMO1'], _pu.STALE)
        else:
            pu.wr[mekbn.MDR2] = _pu.STALE   # what the S stage leaves there: not decided
        return start
    if mdr == 'label_cell':
        a = (pu.pc + 2 + sx16(v)) & 0xffffffff
        pu.wr[mekbn.MDR1] = (0, a) if LABEL_CELL_ADDR else pu.mem.get(a, _pu.POISON)
        if LABEL_CELL_MAR1:
            # INFERENCE: the fetch leaves its address in MAR1, as the S
            # stage's dereference leaves the last cell read (S_ENTRY); 31dc
            # writes [MAR1] := mrb_on(the cell), the constant's pointer
            # re-stamped MRB on in place (pimm.py's cell already is, so the
            # write changes nothing).  The injection tells a stale MAR1
            # from the label, not the label from another address holding
            # the same value: that is NOT discriminated
            pu.wr[mekbn.MAR1] = (0, a)
        w = pu.wr[mekbn.MDR1]
        if LABEL_CELL_COND and isinstance(w, tuple) and not _pu.is_stale(w) and not _pu.is_poison(w):
            # INFERENCE (routine_check.py's 's_tag', the tag compared as
            # the other ODPF rows here compare it, MRB included): 31db's
            # 'end?' ends when the constant is a LISTx already; else 31dc
            # writes it back marked
            pu.cond, pu.cond_cycle = w[0] == imm, 'S'
        return start
    if mdr == 'label_mdr1':
        # F3 (C), enqueue_goal_with_priority (LABEL_MDR1_ODSF, below): the
        # label into MDR1 (ODSF 0), R(10 | EMO1) into MDR2
        if nc['ODSF'] not in LABEL_MDR1_ODSF or nc['OS1F'] != 2:
            raise SStageUnknown('label set-up for %s with ODSF %d, OS1F %d: not run here'
                                % (name, nc['ODSF'], nc['OS1F']))
        pu.wr[mekbn.MDR1] = (0, (pu.pc + 2 + sx16(v)) & 0xffffffff) if not LABEL_MDR1_X \
            else pu.an.get(pu.ir_field('x'), _pu.STALE)
        pu.wr[mekbn.MDR2] = pu.r.get(0x10 | nc['EMO1'], _pu.STALE) if LABEL_MDR1_MDR2_EMO1 \
            else _pu.STALE
        return start
    if mdr == 'label_mdr2':
        reg = {'MDR1': mekbn.MDR1, 'MDR2': mekbn.MDR2}.get(LABEL_ODSF.get(nc['ODSF']))
        if reg is None:
            raise SStageUnknown('label set-up for %s with ODSF %d: not run here'
                                % (name, nc['ODSF']))
        pu.wr[reg] = (0, (pu.pc + 2 + sx16(v)) & 0xffffffff)
        if EXECUTE_MDR1_EMO1 and reg == mekbn.MDR2:
            # U3 (2026-11-27): the S stage loads R(10 | EMO1) into MDR1, as
            # NANO_ODPF1 reads R(10 | EMO1) for a pop and pu.RULES
            # ['wsel_d_em1'] names R(10 | EM1).  INFERRED: execute's EMO1
            # is 5, rassy's crr = R15, and 4cc0 then makes R15 := MDR1 - EM2
            # (crr - 2 as pimf's execute; TM-1260 p.35 prints CRR := mdr1 - 2).
            # A harness that does not hold R15 (u2_append) gets STALE, the
            # old behaviour.  Injection 'execute_mdr1_stale' (STALE always).
            pu.wr[mekbn.MDR1] = pu.r.get(0x10 | nc['EMO1'], _pu.STALE)
        elif EXECUTE_MDR1_STALE and reg == mekbn.MDR2:
            # what the S stage leaves in MDR1: STALE (before U3), so
            # 4cc0's R15 := MDR1 - EM2 (RULES['alu_sources']) is STALE too.
            pu.wr[mekbn.MDR1] = _pu.STALE
        return start
    if mdr == 's_tag':
        if imm is None:
            raise SStageUnknown('S-stage tag set-up for %s: no tag immediate' % name)
        own = pu.an[pu.ir_field(mar)]
        data, last = deref(pu, own)
        pu.wr[mekbn.MDR1] = data
        if S_TAG_MAR2:
            pu.wr[mekbn.MAR2] = own                 # S_TAG_MAR2 (F4 fifth milestone)
        if last is not None:
            pu.wr[mekbn.MAR1] = (0, last)
        elif S_MAR1_ODSF1 and nc['ODPF'] == 6 and nc['ODSF'] == 1:
            pu.wr[mekbn.MAR1] = (0, data[1])        # S_MAR1_ODSF1 (F1 close)
        elif nc['ODPF'] == 6 and nc['ODSF'] == 2 and base(name) in S_MAR1_ODSF2_ENTRIES:
            pu.wr[mekbn.MAR1] = (0, data[1])        # S_MAR1_ODSF2_ENTRIES (F4 sixteenth)
        elif S_MAR1_DIRECT_STALE and nc['ODPF'] == 6:
            pu.wr[mekbn.MAR1] = _pu.STALE
        if base(name) in S_CONST:
            src = S_CONST[base(name)]
            if src == 'a24':
                pu.wr[mekbn.MDR2] = (0, v & 0xffffff)
            elif src == 'c16':
                pu.wr[mekbn.MDR2] = (0, sx16(v) & 0xffffffff)
            else:
                pu.wr[mekbn.MDR2] = pu.an[pu.ir_field(src)]
        odpf6 = nc['ODPF'] == 6
        if odpf6:
            # S_TDAR, S_MDR2_OWN, S_REPORTS (sixth session, above)
            pu.tdar = ('S', pu.tgt[TDAR_COLUMN(nc['TDPF'])][data[0] & 63])
            if S_MDR2_OWN and base(name) not in S_CONST:
                pu.wr[mekbn.MDR2] = own
            if last is None:
                pu.flags.update(S_REPORTS_DIRECT)
        if S_ENTRY == 'row':    # the injection: every tag takes a TGT row
            return start | pu.tgt[nc['TDPF']][data[0] & 63] << 2
        # S_MATCH_MRB_ODPF4 (F4 twenty-first milestone, below): the same
        # match rows for the ODPF 4 entries run
        # (the sets asked last: f4_ckpt.KeyLog records when an entry first
        # decides a step)
        m4 = nc['ODPF'] == 4 and data[0] == imm | 1 \
            and data[0] != imm and last is not None and base(name) in S_MATCH_MRB_ODPF4
        # S_CHAIN_MATCH_ODPF4 (F4 thirty-third milestone, above)
        m4 = m4 or nc['ODPF'] == 4 and data[0] == imm and last is not None \
            and not chain_reports(pu.mem, own, data, pu.tgt[5])[0] and base(name) in S_CHAIN_MATCH_ODPF4
        if data[0] == imm or S_MATCH_MRB_ON and (odpf6 or m4) and data[0] == imm | 1 \
                and last is not None:
            # S_MATCH_MRB_ON (U3e eleventh step, below): the immediate's
            # tag reached through pointers with its own MRB on
            pu.cond, pu.cond_cycle = own[0] == imm, 'S'
            if (odpf6 or m4) and S_CHAIN_MATCH and last is not None and S_ENTRY == 0:
                # S_CHAIN_MATCH (U3d, below): a chain with an MRB on
                srp, col = chain_reports(pu.mem, own, data, pu.tgt[5])
                if not srp:
                    pu.flags.update(MRP=mrp_flag(srp), COL=col)
                    return start | (1 | (2 if col else 0)) << 2
            return start + S_ENTRY
        if odpf6 and S_MATCH_DIRECT_MRB is not None and data[0] == imm | 1 \
                and data[0] != imm and last is None:
            # S_MATCH_DIRECT_MRB (U3e seventeenth step, below): the
            # immediate's tag held directly with its MRB on
            pu.flags.update(MRP=mrp_flag(False), COL=False)
            pu.cond, pu.cond_cycle = own[0] == imm, 'S'
            return start | S_MATCH_DIRECT_MRB << 2
        if odpf6 and data[0] & ~1 != imm & ~1 and last is None and not data[0] & 1:
            # S_OTHER_ROW: another tag, held directly, MRB off: chain 0
            pu.cond, pu.cond_cycle = own[0] == imm, 'S'
            if base(name) in S_OTHER_ROW_MRP:
                # S_OTHER_ROW_MRP (F4 twenty-second milestone, below)
                pu.flags.update(MRP=S_OTHER_ROW_MRP_VALUE)
            if S_OTHER_ROW is None or base(name) in S_OTHER_AT_ENTRY:
                return start
            return start | S_OTHER_ROW << 2
        if nc['ODPF'] == 4 and last is None and data[0] & ~1 not in (imm & ~1, 0x06) \
                and not data[0] & 1 and base(name) in S_OTHER_ODPF4_ENTRIES:
            # S_OTHER_ODPF4_ENTRIES (F4 sixteenth milestone, above)
            pu.cond, pu.cond_cycle = own[0] == imm, 'S'
            return start | S_OTHER_ROW << 2
        if nc['ODPF'] == 4 and last is None and data[0] & ~1 not in (imm & ~1, 0x06) \
                and data[0] & 1 and base(name) in S_DIRECT_MRB_ODPF4_ENTRIES:
            # S_DIRECT_MRB_ODPF4_ENTRIES (F4 thirty-third milestone, above)
            pu.flags.update(MRP=mrp_flag(False), COL=False)
            if S_TDAR_ODPF4:
                # (the tag's set-up too, as the chain rows': 39b5's case on
                # it, wait_integer on a LISTx, 199411270)
                pu.tdar = ('S', pu.tgt[TDAR_COLUMN(nc['TDPF'])][data[0] & 63])
            pu.cond, pu.cond_cycle = own[0] == imm, 'S'
            return start | (4 | S_DIRECT_MRB_ROW) << 2
        if odpf6 and data[0] & ~1 != imm & ~1 and last is None and S_DIRECT_MRB_ROW is not None:
            # S_DIRECT_MRB_ROW (U3e fourth step, above): another tag, held
            # directly, MRB on: SRP false, COL false, row 4 | 1
            pu.flags.update(MRP=mrp_flag(False), COL=False)
            pu.cond, pu.cond_cycle = own[0] == imm, 'S'
            return start | (4 | S_DIRECT_MRB_ROW) << 2
        if (odpf6 or nc['ODPF'] == 4 and S_CHAIN_ODPF4) and S_CHAIN_ROW \
                and data[0] & ~1 != imm & ~1 and last is not None:
            # S_CHAIN_ROW (U3 third step, above): through pointers
            srp, col = chain_reports(pu.mem, own, data, pu.tgt[5])
            if CHAIN_SRP_TRUE:          # injection 'chain_row_srp'
                srp = True
            pu.flags.update(MRP=mrp_flag(srp), COL=col)
            if S_CHAIN_MAR1_PTR:
                pu.wr[mekbn.MAR1] = last_pointer(pu.mem, own)
            if not odpf6 and S_TDAR_ODPF4:
                pu.tdar = ('S', pu.tgt[TDAR_COLUMN(nc['TDPF'])][data[0] & 63])
            pu.cond, pu.cond_cycle = own[0] == imm, 'S'
            return start | (4 | (0 if srp else 1) | (2 if col else 0)) << 2
        raise SStageUnknown('S-stage multiway set-up: %s tag %02x, TDPF %d (row entry UNKNOWN)'
                            % (name, data[0], nc['TDPF']))
    if mdr == 'collect':
        own = pu.an[pu.ir_field('x')]
        if nc['ODPF'] == 1 and imm is not None and not _pu.is_stale(own) \
                and own[0] == imm | 1 and own[0] != imm \
                and COLLECT_OTHER_ROW is not None and base(name) in COLLECT_OTHER_ROW_KINDS:
            # COLLECT_OTHER_ROW (F4 fourth milestone, below): the
            # immediate's tag with its MRB on, held directly: entry | 4
            return start | COLLECT_OTHER_ROW
        if nc['ODPF'] != 1 or imm is None or _pu.is_stale(own) or own[0] != imm:
            raise SStageUnknown('collect start for %s on %s: only the immediate\'s tag held'
                                ' directly is run' % (name, own))
    if mdr == 'x_tdar':
        # FORMS 'switch_on_non_vector' (U3e thirteenth step)
        if nc['ODPF'] != 2 or imm is not None:
            raise SStageUnknown('x_tdar start for %s: ODPF %d, immediate %s'
                                % (name, nc['ODPF'], imm))
        own = pu.an[pu.ir_field('x')]
        if _pu.is_stale(own):
            raise SStageUnknown('x_tdar start for %s on a value the harness does not know' % name)
        data, last = own, None
        if own[0] & ~1 == 0x06 and base(name) in X_TDAR_DEREF:
            data, last = deref(pu, own)         # X_TDAR_DEREF (F3 (C) continued, 1152)
        pu.wr[mekbn.MDR1] = data
        pu.wr[mekbn.MAR1] = _pu.STALE if last is None else (
            last_pointer(pu.mem, own) if X_TDAR_MAR1_PTR else (0, last))
        if X_TDAR_MAR2:
            pu.wr[mekbn.MAR2] = own
        pu.tdar = ('S', pu.tgt[TDAR_COLUMN(nc['TDPF'])][data[0] & 63])
        if X_TDAR_REPORTS:
            # the chain reports for an operand held directly (S_REPORTS_DIRECT,
            # S_DIRECT_MRB_ROW: the word itself counted): COL false, MRP =
            # its own MRB (INFERENCE; 2401's CNDF 7 EM1 1e tests MRP);
            # through pointers (X_TDAR_DEREF) the chain's reports
            srp, col = chain_reports(pu.mem, own, data, pu.tgt[5])
            pu.flags.update(MRP=mrp_flag(srp), COL=col if last is not None else False)
        if last is not None:
            pu.flags.update(X_TDAR_FORCE)       # injections only
        return start
    if mdr in ('x', 'y'):
        pu.wr[mekbn.MDR1] = pu.an[pu.ir_field(mdr)]
        other = nc['ODPF'] == 2 and imm is not None and pu.wr[mekbn.MDR1][0] & ~1 != imm & ~1
        if other and ODPF2_OTHER_ENTRY and not _pu.is_stale(pu.wr[mekbn.MDR1]) \
                and pu.wr[mekbn.MDR1][0] in ODPF2_OTHER_TAGS:
            # ODPF2_OTHER_ENTRY (U3e eighteenth step, below): the entry
            # itself, COND false, its JMPF f calls the dereference
            _last = None
            if ODPF2_OTHER_DEREF:
                pu.wr[mekbn.MDR1], _last = deref(pu, pu.wr[mekbn.MDR1])
            pu.cond, pu.cond_cycle = False, 'S'
            if ODPF2_UNBOUND_ROW is not None and _last is not None \
                    and (base(name), pu.an[pu.ir_field(mdr)][0], pu.wr[mekbn.MDR1][0]) \
                    in ODPF2_UNBOUND \
                    and pu.tgt[5][pu.wr[mekbn.MDR1][0] & 63] == UNBOUND_ROW5:
                # ODPF2_UNBOUND_ROW (F4 twenty-first milestone, owner
                # decision 31, below): the unbound row, entry | 4
                return start | ODPF2_UNBOUND_ROW
            return start
        if other:
            # an ODPF 2 entry with a tag immediate (b_shift_left): only the
            # row for the immediate's tag is run (FORMS 'b_shift_left')
            raise SStageUnknown('ODPF 2 start for %s on tag %02x: the other row not decided'
                                % (name, pu.wr[mekbn.MDR1][0]))
        if nc['ODPF'] == 2 and imm is not None and ODPF2_S_COND:
            # ODPF2_S_COND (U3e tenth step): the S stage's tag test, as
            # s_tag's: COND := A[x]'s tag == the immediate (true here: the
            # other row raises above), which the entry word's JMPF f (rassy
            # jmpf/9 arm f, 'call if not cond') tests
            pu.cond, pu.cond_cycle = True, 'S'
    elif mdr and mdr != 'collect':
        val = {'c16': sx16(v), 'c24': sx24(v), 'a24': v & 0xffffff}[mdr]
        pu.wr[mekbn.MDR1] = (nc['EMO2'], val & 0xffffffff)
    if mar:
        rec, sp = pu.r.get(R_REC), pu.r.get(R_SP)
        a = {'arg_x': lambda: rec[1] + pu.ir_field('x'),
             'arg_op': lambda: rec[1] + (pu.ir_field('op') & 15),
             'sp': lambda: sp[1],
             'x_val': lambda: pu.an[pu.ir_field('x')][1]}[mar]()
        pu.wr[mekbn.MAR1] = (0, a & 0xffffffff)
    if nc['ODPF'] == 1 and NANO_ODPF1 and nc['ODSF'] in ODSF_MDR:
        # ODSF_MDR (U3e fourteenth step): the head register, as it stands,
        # into MDR2 (collect_list: the old head the freed cell links to)
        pu.wr[mekbn.MDR2] = pu.r[0x10 | nc['EMO1']]
    elif nc['ODPF'] == 1 and NANO_ODPF1:
        head = pu.r[0x10 | nc['EMO1']]
        reg = {'MAR1': mekbn.MAR1, 'MAR2': mekbn.MAR2}.get(ODSF_MAR.get(nc['ODSF']))
        if reg is None:
            raise KeyError('ODPF 1 with ODSF %d: not run here' % nc['ODSF'])
        pu.wr[reg] = (0, head[1])
    return start


def dispatch(pu):
    """Decode-table dispatch from the instruction cell pu.ir, as the D
    stage does: the cell's tag picks the class (0x22 GMI = 2, 0x23 KLB = 3,
    as asm/mekbn.py kl1_entries reads the table, MEASURED in
    pseudo_pimm_microcode.md section 3), its top byte the
    opcode, and the held decode table's entry (class << 8 | opcode) the
    start address.  Returns (name, start) after the S-stage set-up.
    An empty entry or another tag raises."""
    name = decode(pu)
    return name, setup(pu, name)


def decode(pu):
    """The decode-table name of the instruction cell pu.ir (dispatch's
    D-stage half)."""
    t, v = pu.ir
    cls = {0x22: 2, 0x23: 3}.get(t)
    if cls is None:
        raise KeyError('instruction tag %02x: no KL1 decode class' % t)
    idx = cls << 8 | (v >> 24) & 255
    name = kl1_names(pu.fw).get(idx)
    if name is None:
        raise KeyError('decode entry %03x empty' % idx)
    return name


def kl1_entries(fw):
    """fw.kl1_entries() (mekbn builds it once per Firmware since F4's
    profile, 2026-12-08)"""
    return fw.kl1_entries()


def kl1_names(fw):
    """{decode index: the first kl1_entries name with it}, as decode
    took names[0] of the entries in their order."""
    d = fw.__dict__.get('_kl1_names')
    if d is None:
        d = {}
        for n, e in kl1_entries(fw).items():
            d.setdefault(e[0], n)
        fw._kl1_names = d
    return d
