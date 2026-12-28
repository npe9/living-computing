#!/usr/bin/env python3
"""The PSI-III PU running the held KL0 firmware (F6 / U5): ref/pu's E-stage
simulator (ref/pu/pu.py, unchanged) on the held syspsi control store, with
a KL0 decode (sysidat.py) and a KL0 S-stage stand-in.

WHAT IS HELD AND WHAT IS STOOD IN

- HELD: every microinstruction executed is the syspsi word at that
  address (PMPSI.DIR/syspsi, 32 Kw, the PSI-III ESP/KL0 WCS; read in
  memory, never copied), decoded by ref/pu's generic field rules.  The
  start address is sysidat's (sysidat.py, MEASURED).
- CARRIED FROM KL1, NOT DISCRIMINATED ON KL0 UNTIL A RUN DOES (INFERENCE):
  ref/pu's generic rules (field meanings: DSTF 9/a/b = A[x/y/z]
  (RULES['opd_fields']), AS1F 4 = MDR1, ALF, TGIF 2's stamp, CNDF 7's
  rare conditions, the end word).  docs/pu_microcode_inference.md 5a
  found KL0 ADD / SUB / EQ / LESST to be KL1's words but for the target,
  so the same reading is expected; kl0_check.py's injections show which
  of them a KL0 run discriminates.
- GUARDED: ref/pu's word-scoped rules (every pu.*_WORDS / *_FRAMES set)
  name image-2 addresses; below 0x6800 syspsi holds different code at
  those addresses, so a KL0 run that executes one of them raises
  (KL1_SCOPED) instead of borrowing a KL1 decision.  The KL1 tag table
  (5300) is replaced by KL0's, sysinit 5280 read at column 7 - TDPF
  (second milestone, MEASURED: sysidat.py item 6).  pu.py's KL1
  dereference (setup.deref, KL1 tag numbers) is not used: the stand-in
  refuses a non-integer where the KL1 form dereferences.
- CARRIED, WORD-SCOPED (second milestone): the multiply and divide
  routines' words take their image-2 twins' readings (KL0_WORDS).
  Fourth milestone: CCF 1a (rassy 'unify_write mar1 mdr2') read as a
  write at 0012 / 0014 only (UNIFY_WRITE_WORDS), and their CNDF 1 as
  carry; the S-stage dereference stand-in (sderef) and get_nil's form.
  Fifth milestone: get_list's 002a / 0032 join UNIFY_WRITE_WORDS and 0034
  CND1_WORDS; get_variable_t's 'x_reg' (a register holds a variable as
  {ref 6, its cell}, read from put_variable's words) and
  NONVAR_TEST_WORDS {0454}.
  Eighth milestone: get_short_constant's 0203 / 0205 (CND1_WORDS), 0316
  / 031e (J1_CNDF_WORDS) and CCF 18 / 1b at 0317 / 031f / 031a
  (UNIFY_WRITE_WORDS, the CCF read from the word: UW_REGS).
- OURS: the S stage (FORMS0 below), the instruction register (the KL0
  cell's tag and value, cell tag 0x20 pmi / 0x21 blt), and the
  projection of psi/kl0.py's terms to (tag, value) words (kl0_check.py).

FORMS0: each KL0 form is the KL1 form (ref/pu/setup.FORMS) of the KL1
decode entry whose nano-code is the KL0 entry's in every field from ACF
to TDPF (the "nano twin"); the twin is checked at run time, and an entry
whose fields differ from the declared ones raises (SStageUnknown).
INFERENCE (twin): the nano-code drives the same S-stage hardware for
both languages (thesis p.125: one decode table, a KL0/KL1 flag per
entry).

    pmi a3 put_value_t A, X   PVALT 0c02  twin put_value (31da, same word)
                              MDR1 := A[y]
    pmi a7 put_integer A, n   PINT 0806   twin put_integer (31cd, same word)
                              MDR1 := (EMO2, sign-extended imm16)
    blt 40 add A, B, R        ADD 1120    twin add (3a68; ACF 5 vs 4)
    blt 41 subtract A, B, R   SUB 1130    twin subtract (3a70; ACF 5 vs 4)
                              MDR1 := A[x], MDR2 := A[y]; start | 4 unless
                              both tags are the immediate's (EMO2 0), COND
                              := both are (setup 's_odpf3_xy')
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(PIM, 'asm'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pu'))
sys.path.insert(0, HERE)
import mekbn          # noqa: E402
import pu as PU       # noqa: E402
import pu_store       # noqa: E402
import pu_sysinit     # noqa: E402
import setup as S     # noqa: E402
import sysidat        # noqa: E402

M32 = 0xffffffff
SHARED_LO = 0x6800     # syspsi words from here up are the ones ref/pu runs for KL1 too
NANO_TWIN_FIELDS = ('ACF', 'DFF', 'ODPF', 'OS1F', 'OS2F', 'ODSF', 'TDPF', 'EMO1')
# ACF (the A stage's address calculation) is not used by a register form;
# where the twin differs only there, the difference is listed per form.


def kl1_scoped():
    """Every image-2 address a ref/pu rule is scoped to."""
    out = set()
    for k, v in vars(PU).items():
        if k.isupper() and (k.endswith('WORDS') or k.endswith('FRAMES')) \
                and isinstance(v, (set, frozenset, dict, list, tuple)):
            out |= {a for a in v if isinstance(a, int)}
    return out


_SCOPED = []


class NoTGT(object):
    """A tag table that raises (the injection 'tgt_none': the first
    milestone's state, before sysidat.py's kl0_tgt measurement)."""

    def __getitem__(self, k):
        raise PU.Unmodelled(PU._UPC[0], 'KL0 tag dispatch: no tag table')


# The KL0 tag table (second milestone, MEASURED by sysidat.py 'kl0_tgt'):
# sysinit 5280, read with KL1's column rule 7 - TDPF (setup.TDAR_COLUMN).
# Of the 19 KL0 entries with TDPF non-zero whose first case_branch takes
# the S stage's TDAR, 5280 at 7 - TDPF lands every byte of its column on a
# non-zero syspsi word (184 of 184, no byte clashing with the base); 52c0
# and the KL1 table 5300 do not, nor does column TDPF.  Injections
# 'tgt_52c0', 'tgt_col_tdpf', 'tgt_none'.
KL0_TGT = 0x5280
TGT_COLUMN = S.TDAR_COLUMN    # 7 - TDPF (injection tgt_col_tdpf: TDPF)

# Where a KL0 instruction leaves the routine other than by its end word
# (second milestone; INFERENCE from the held words, MEASURED counts):
# 08c3 the common fail word (145 held jumps to it, each after XR := R18;
# FAIL's own start 08c1 enters beside it), 682c the exception entry (155
# held jumps; the words before it put the code in W10, as 11a5 / 11af).
# A run that reaches one stops there with pu.reached = ('fail' | 'exception',
# address); the micro stack is dropped (a fail / exception does not return).
LEAVE = {0x08c3: 'fail', 0x682c: 'exception'}
# Registers the model does not hold (the firmware's W and R files) start
# STALE: a non-decisive read passes, a decisive use raises (OURS; as the
# A registers the model never set).  Second milestone: before, a read of
# one raised at once ('never set'), which stopped the divide at 1490.
SEED_STALE = True

# FORMS0: decode index -> (form, the KL1 twin's name, nano fields that may
# differ from the twin's)
FORMS0 = {
    0x0a3: ('y', 'put_value', ()),
    0x0a7: ('c16', 'put_integer', ()),
    0x140: ('xy_imm', 'add', ('ACF',)),
    0x141: ('xy_imm', 'subtract', ('ACF',)),
    # no KL1 twin (OURS, with support): get_variable_t's words 0454-0457
    # write DSTF a = A[y] from AS1F 4 = MDR1, so the S stage must leave
    # A[x] in MDR1 (KL1's 'x' form, b_shift_left: ODPF 2, OS1F 4; ODSF
    # 2 there, 0 here).  Fifth milestone: 'x_reg', the same with a
    # variable presented as {REGVAR_TAG, its cell} (see REGVAR_TAG)
    0x021: ('x_reg', None, ()),     # fifth milestone: 'x' with a variable as {ref, cell}
    # add_constant / subtract_constant (OURS, with support): 11a1 / 11a7
    # are ADD's / SUB's first word (MDR1 +/- MDR2, CNDF 7 EM1 09, result
    # to A[z]), so the S stage must leave A[x] in MDR1 and the constant
    # (the y byte, tag EMO2) in MDR2.  The routine has no tag test before
    # the add (the ODPF 3 start of ADD is absent), so a non-integer A[x]
    # is refused here, not computed.
    0x145: ('x_c8', None, ()),
    0x146: ('x_c8', None, ()),
    # second milestone: multiply_constant / divide_constant have
    # add_constant's nano-code in every field (MEASURED, kl0_pu --counts),
    # so the same form (OURS, with the same support): 11ad / 11b1 test
    # MDR1 and go to the multiply 1412 / the divide 1439.
    0x148: ('x_c8', None, ()),
    0x149: ('x_c8', None, ()),
    # multiply / divide (blt 42 / 43) have add's nano-code but MAF, so
    # add's form (OURS, with support: 1140 / 1150 go to the same multiply
    # 1412 / divide 1489 on two integers).  No held cell of them runs in
    # the census (their held uses are on floats); the SYNTHETIC sweep
    # runs them on integers.
    0x142: ('xy_imm', None, ()),
    0x143: ('xy_imm', None, ()),
    # get_integer A, n (OURS, with support): 0026 compares MDR1 - MDR2
    # (CNDF 5, eq) and case_branches (JMPF 3) to 0010 | TDAR, where the
    # TGT byte of an integer (tag 0, column 7 - 1 = 6) is 08: 0018 ends
    # if the values were equal, else 0019 goes to the fail word.  So the
    # S stage leaves A[x] in MDR1, the sign-extended immediate (tag EMO2)
    # in MDR2 and TDAR := TGT[7 - TDPF][A[x]'s tag].  Only an integer
    # A[x] is run (a variable binds: memory, not modelled).
    0x027: ('x_c16_tag', None, ()),
}
# KL0_WORDS: ref/pu rules decided on image-2 words, carried to the syspsi
# words a KL0 run reaches (INFERENCE, word-scoped to syspsi; see
# README.md "Carried rules").  {pu.py set name: syspsi addresses}.  Each
# address joins the set only while that word is evaluated, so no KL1 run
# in the same process sees it; kl1_scoped() is measured without them.
#
# The multiply 1412-1430 (multiply_constant 11ad -> 11ae -> 1412; second
# milestone).  It is the radix-16 digit loop of image 2's 24c0-24e8 (the
# multiply of F3 family (A), itself U3e's 1d92-1da7) at offset 10c0, with
# its digit table at 1400 | JR (24c0 | jr) and its own tail 1428-1430.
# 1400-1428 against 24c0-24e8 (kl0_pu.py --counts): 9 words equal, 7 differ
# only in page bits, 13 in at most 4 bits, 12 in more (the table rows,
# 1424, 1428).  Readings carried:
#   CND1_WORDS 1414 1418 1419 (= 24d4 24d8 24d9, equal words: 'carry'
#     a >= b, the factor order |x| - |y| and the signs);
#   GSET_SHIFT_WORDS 141d 1425 1427 (= 24dd 24e5 24e7, within 4 bits) and
#     1424 142c 142e (shift_right_32m / shift_left with no close twin: the
#     generic ALF 3 reading only);
#   SPECIAL_DST_WRBF_WORDS 1427 (= 24e7: JR := the ALU result);
#   MULTIWAY_JR_WORDS 1428 (goto 1400 | JR; 24e8's role, not its word).
# All INFERENCE, word-scoped to syspsi.  Discriminated by the product
# (kl0_check.py: the held samples and the SYNTHETIC sweep); injections
# 'mul_cnd1_off', 'mul_shift_off', 'mul_jr_off'.
KL0_WORDS = {
    'CND1_WORDS': {0x1414, 0x1418, 0x1419},
    'GSET_SHIFT_WORDS': {0x141d, 0x1424, 0x1425, 0x1427, 0x142c, 0x142e},
    'SPECIAL_DST_WRBF_WORDS': {0x1427},
    'MULTIWAY_JR_WORDS': {0x1428},
}
# The divide 1489-14a4 (divide_constant 11b1 -> 1439 -> call 1489) is
# image 2's 2521-253c word for word but for register selects and the page
# bits (offset 1098; 148d = 2525, 148e = 2526, 1494 = 252c, 1496 = 252e,
# ... equal), and divide_constant's tail 1439-1444 repeats 147d-1488 =
# 2515-2520.  Each syspsi word takes its twin's reading (F3 family (A),
# SYNTHETIC there; INFERENCE here, word-scoped):
#   PRIOR_WORDS 148d (= 2525, the leading zeros);
#   GSET_SHIFT_WORDS 148e 1492 1493 1494 1497 1498 149b 149c 1485 1486
#     1441 1442 (= DIV_SHIFT_WORDS 2526 252a 252b 252c 252f 2530 2533 2534
#     251d 251e, the last two through 1485 / 1486's equal words);
#   ALF_OVF_WORDS 1490 (= 2528, the latched overflow; W14 for W12);
#   MCF_EM1_CONST_WORDS 1494 1498 149b (= 252c 2530 2533);
#   J1_CNDF_WORDS 1496 (= 252e, the return word forms its own COND).
# Discriminated by the quotient; injections 'div_prior_off',
# 'div_shift_off', 'div_alf_ovf_off', 'div_const_off', 'div_j1_off'.
KL0_WORDS['PRIOR_WORDS'] = {0x148d}
KL0_WORDS['GSET_SHIFT_WORDS'] |= {0x148e, 0x1492, 0x1493, 0x1494, 0x1497, 0x1498, 0x149b,
                                  0x149c, 0x1485, 0x1486, 0x1441, 0x1442}
KL0_WORDS['ALF_OVF_WORDS'] = {0x1490}
KL0_WORDS['MCF_EM1_CONST_WORDS'] = {0x1494, 0x1498, 0x149b}
KL0_WORDS['J1_CNDF_WORDS'] = {0x1496}
# Third milestone: int -> single float, NtoSFL (blt 6c, 1350 -> 1d5e-1d62
# -> call 1e8f-1e94 -> 1e7f-1e82).  rassy (the held pimmutil##rassy
# basic_mode/4, run under psi/kl0.py, OURS runner) names 1d5e
# '{prior, xr}', 1d60 and 1e7f 'shift_left', 1e90 'xr := xr + yr, cond
# carry' with 1e8f 'yr := 80'.  ref/pu's readings of those names are
# carried, word-scoped (INFERENCE; no image-2 twin is close: the best
# offsets match 3 of 5 and 6 of 23 words):
#   PRIOR_WORDS 1d5e (the leading-zero count, as 148d);
#   GSET_SHIFT_WORDS 1d60 1e7f (shift_left);
#   CND1_WORDS 1e90 (carry, as 1414: the rounding add's carry out).
# The other shift words on the path (1e80 shift_right_32m, 1e93) run on
# ref/pu's generic rules.  Discriminated by the result word against IEEE
# single (kl0_check.py --floats); injections 'ntos_prior_off',
# 'ntos_shift_off', 'ntos_cnd1_off'.
NTOS_WORDS = {'PRIOR_WORDS': {0x1d5e}, 'GSET_SHIFT_WORDS': {0x1d60, 0x1e7f},
              'CND1_WORDS': {0x1e90}}
for _k, _ws in NTOS_WORDS.items():
    KL0_WORDS.setdefault(_k, set()).update(_ws)
# NtoSFL's S stage (OURS, with support): 1350 tests MDR1 (rassy: '>>
# MDR1' cond zero; 1351 cond sign; 1352 tag test), so A[x] in MDR1, as
# get_variable_t's 'x'.  The result is written to A[y] by 1e82 (DSTF a)
# with the stamp TGIF 2 EM1 0a: tag 0a, the float pool cell's tag
# (asm/ptfdump.py, MEASURED).
FORMS0[0x16c] = ('x', None, ())

# The EDR (third milestone).  rassy (basic_mode/4 over every field value,
# HELD-SOURCE names) prints 'edr write_command' for DSTF e / f with EM1
# 30, 'edr write_data' for DSTF e / f with EM1 31, '{edr, read}' for SC1F
# e / f with EM1 30 and 'edr' for SC1F e / f with EM1 31: the EDR is a
# special register (rassy special_registers/3: 31 = edr).  On the PSI/UX
# the EDR / EADR join the PU's data-cache bus to the internal I/O bus that
# carries the FPP and the IOC (PRINTED: IPSJ ARC 91-7, PDF p.6, Fig. 5).
EDR_DSTF_SC1F = (0xe, 0xf)
EDR_EM1 = (0x30, 0x31)


def edr_words(img):
    """Addresses of IMG whose DSTF or SC1F is an EDR access (rassy's
    reading above)."""
    f = mekbn.field
    return [a for a, x in enumerate(img) if f(x, 'EM1') in EDR_EM1 and
            (f(x, 'DSTF') in EDR_DSTF_SC1F or f(x, 'SC1F') in EDR_DSTF_SC1F)]
# Fourth milestone (2026-12-10): get_integer on an unbound variable, the
# bind.  GINT 0026 case_branches on TGT 5280 column 6 (7 - TDPF 1): tag 5
# -> 0012, tag 4 -> 0014 (third milestone, MEASURED).  The KL0 tag names
# are pimmcsp##kl0_tag's (docs/simpos/layers/KL0.md 2; the pairing by
# symbol order is INFERENCE): 4 gundf, 5 lundf, 6 ref, 7 hook, 0a flt
# (0a is also the float pool cell's tag and NtoSFL's stamp, MEASURED, a
# seventh anchor).  So column 6 sends both unbound tags to a bind, a ref
# to the trap 6c07 (a ref must not survive the S stage's dereference),
# and a hook to a COL test.
GUNDF, LUNDF, KL0_REF = 4, 5, 6
# The words (held, syspsi; field values ref/pu's generic decode):
#   0026  XR := R13 (SC1F 13, SD1F 1), YR := R12 (SC2F 12, SD2F 1), the
#         compare MDR1 - MDR2, case_branch 0010 | TDAR
#   0012  (lundf) CCF 1a, MAR1 := R1f (SC1F 1f, SD1F 6), ALU MAR1 - YR
#         (AS1F 6, AS2F 1, ALF 1), CNDF 1, goto 002d
#   0014  (gundf) the same with ALU MAR1 - XR (AS1F 3, AS2F 2)
#   002d  end if COND
#   002e  CCF 16 (write_stack ++ mar1 mdr1), R1f := MAR1 + 1 (DSTF 1f,
#         AS1F 2 AS2F 2, EM2 1), end
# rassy names CCF 1a 'unify_write mar1 mdr2' (pu.CCF_NAMES, HELD-SOURCE).
# READING (INFERENCE, word-scoped to 0012 / 0014, UNIFY_WRITE_WORDS): a
# write of MDR2 at the OLD MAR1, as CCF 12 'write mar1 mdr2' (KL1's bind,
# get_bound_value 3880 and get_atom 3801, is CCF 12 after the same ODPF 4
# set-up: setup.S_CHAIN_ODPF4).  The same word loads MAR1 := R1f, so the
# write must use the MAR1 the word found.  What 'unify' adds to a write is
# NOT decided here: GINT's case_branch has already found the cell unbound,
# so "write" and "write only if the cell is still unbound" give the same
# result on this path; any side effect not on the PU's registers or memory
# (rassy's TRB: undo 05, reset_TRB 06, read_TRB_top 07) is not modelled.
# syspsi has 201 words of CCF 18-1b, image 2's KL1 code 0 of 18-1a (ref/pu
# u3d.md "U3d fourth step"): KL0 binds through unify_write, KL1 through
# write (MEASURED counts; why: INFERENCE, KL0 backtracks).  This does NOT
# decide ref/pu's 203a CCF 1b (MC-OPEN-1, image 2's ECR cells).
# Injections: 'uw_off' (STOP), rivals 'uw_mdr1' (data MDR1), 'uw_keep_tag'
# (the cell keeps its tag), 'uw_new_mar1' (the address the word loads).
UNIFY_WRITE_WORDS = {0x0012, 0x0014}
UW_RULE = 'mdr2'
# 0012 / 0014's CNDF 1: 'carry' (a >= b unsigned, as pu.CND1_WORDS): the
# cell at or above the boundary (YR = R12 for lundf, XR = R13 for gundf)
# ends at 002d; below it, 002e pushes MDR1 (the cell's own word, its
# address) on the stack at R1f and steps R1f: the WAM's conditional trail
# (a binding older than the choice point is trailed).  INFERENCE: carry
# for the WAM's direction; psi/kl0.py trails every binding (Machine.bind),
# so the model does NOT decide carry against borrow (injection
# 'gint_cnd1_borrow' moves only the per-arm trail pin).  R12 / R13 read as
# the local / global boundaries, R1f as the trail top: OURS names.
KL0_WORDS['CND1_WORDS'] |= {0x0012, 0x0014}
# Fifth milestone: get_list (pmi 2a, GLIST, start 0028), write mode.
# Nano-code ODPF 0 with the tag immediate EMO2 2 and TDPF 1, as get_nil:
# 'x_tag0' (KL1's ODPF 0 rule, INFERENCE as for get_nil), so tag 2 is the
# list tag (INFERENCE; 0028, the entry, makes SR := {6, MDR1}, a ref to
# the list cell).  An unbound A takes entry | 4 = 002c (rassy: MDR2 :=
# {2, gr} (TGIF 1 EM1 2, SC1F 2 = R02 'gr'), YR := cfpp (R13), COND :=
# carry(MAR1 - MDR2), case_branch on 0030 | TDAR): get_list's own rows.
#   0034 (gundf): COND := carry(MAR1 - YR), goto 002a, a copy of 0012's
#     compare without its write: CND1_WORDS (carry, as 0012; INFERENCE).
#   002a: unify_write mar1 mdr2, MAR1 := R1f, end if COND (as 0012 / 002d):
#     UNIFY_WRITE_WORDS (INFERENCE, as 0012 / 0014); 002b pushes MDR1 at
#     R1f and steps it (as 002e).
#   0032 (lundf): unify_write mar1 mdr2, MAR1 := R1f, end if COND: the
#     COND 002c formed, carry(MAR1 - old MDR2), and MDR2 was not set by
#     the S stage (KL1's ODPF 0 rule sets MDR1 and MAR1 only).  Whether
#     the ALU sees the MDR2 its own word loads (the heap top) is NOT
#     decided: the lundf arms STOP there (GLIST_LUNDF below).
# The bound word is {2, R02} (R02 'gr' read as the heap top where the
# list cell is built: OURS name, the value OURS: kl0_check.HEAP_TOP).
# Injections: 'glist_form_off', 'glist_uw_off', 'glist_cnd1_borrow'.
FORMS0[0x02a] = ('x_tag0', None, ())
UNIFY_WRITE_WORDS |= {0x002a, 0x0032}
KL0_WORDS['CND1_WORDS'] |= {0x0034}
LIST_TAG = 2
# Thirteenth milestone (2026-12-22): unify_variable_t (pmi 41, UVART,
# start 0140), write mode.  The counted run's S-stage rule
# (kl0_count.sstage, op 41; S_RULES: MDF / LNF, the unify_* take entry | 4
# in write mode) carried to the sample path: MAR1 := gr (R02, the heap
# top), MDR1 := {gundf 4, gr}.  The one held word 0144 then writes
# [MAR1] := MDR1 (a new unbound global cell), A[x] := {ref 6, the cell}
# and R02 := gr + 1 (MEASURED on the counted census: 1,911 of 1,911
# executions in write mode, every one the single word 0144).  Read mode
# (entry 0140) is read, not run: neither the census nor the boot reaches
# it with a structure to read (kl0.census() calls with unbound
# arguments).  INFERENCE: the S-stage loads (as kl0_count's); the held
# word decides the cell's word, the register word and the step of R02.
# Injections: 'uvar_form_off', 'uvar_row_read' (rival: entry 0140 in
# write mode), 'uvar_lundf' (rival: the new cell lundf 5).
FORMS0[0x041] = ('uvar', None, ())
# Thirteenth milestone: put_value_p A, Y (pmi a2 PVALP, start 0c01; ACF 4,
# DFF 2, the rest 0: put_value_t's entry 0c02 less one).  The counted run's
# S-stage rule (kl0_count.sstage, op a2): MDR1 := Y's cell word, the cell
# R10 + y (allocate's frame, MEASURED at the seventh milestone).  The one
# held word 0c01 then writes A[x] := MDR1 and ends (MEASURED on the counted
# census: 552 of 552 executions, the single word 0c01).  The cell word is
# given as the harness presents any term (kl0_check.Proj: the same term,
# the same word), so what is decided is the destination (the IR's x byte),
# that nothing else is written, and the end.  INFERENCE: no dereference in
# the S stage (DFF 2 names one destination, not a dereference; fifth
# milestone).  Injections 'pvalp_form_off', and 'gvarp_y_offset' (rival:
# the cell R10 + y + 1), which now moves PVALP too.
FORMS0[0x0a2] = ('y_env', None, ())
# Seventeenth milestone (2026-12-26): get_vector_2 A (pmi 32 GVCT2), write
# mode only.  The counted run's S-stage rule (kl0_count.sstage, ops 30-36,
# the get_vector_* family) carried to the sample path, as unify_variable_t
# was: MDR1 := A's dereferenced word, MAR1 := MAR2 := its cell, MDR2 := R02
# (the heap top), TDAR from its tag (column 7 - TDPF), entry | 4 when the
# tag is not the immediate's (EMO2), the unify mode := write (MDF 1) when
# the word is unbound.  A register holding {ref, a cell} (unify_variable_t's
# new element, REGVAR_TAG) is followed one step to the cell's word
# (VEC_REF_DEREF; the S stage follows references, thesis p.137, DOCUMENTED
# for the S stage).  Read mode (a vector already there) is read, not run:
# the projection gives a vector no KL0 word.  INFERENCE: the S-stage loads
# (as kl0_count's); the held words decide what they write.
# Injections: 'gvct2_form_off', 'gvct2_mdr2_stale' (no heap top in MDR2),
# 'gvct2_row_entry' (rival: the entry, not entry | 4, for an unbound A).
FORMS0[0x032] = ('vec_w', None, ())
# Eighteenth milestone (2026-12-27): the atom cells.  A code cell of tag 60
# holds its operation in the low byte (get A[n] 00-1f, unify 4c, put A[n]
# 80-9f) and an atom; the instruction word is {20, operation << 24 | the
# atom's number} (kl0_count.Lock.word_of's reading, the loader's; the number
# is the harness's serial, OURS, 24 bits).  The 32 get entries (GATOM, start
# 0025) are one entry repeated and so are the 32 puts (PATOM, 0805): the same
# nano-code and start (MEASURED), the register named by the operation's low
# five bits.  The S stage is kl0_count.sstage's rule carried: the atom as
# {atom, v & ffffff}, into MDR2 for a get (with MDR1 := A's word
# dereferenced, MAR1 := its cell, TDAR from its tag: get_integer's ODPF 4
# rule) and into MDR1 for a put; for unify in write mode MDR1 := the atom,
# MAR1 := MAR2 := R02, the entry | 4.  INFERENCE: the S-stage loads; the
# held words decide what is written.  Read mode is read, not run (no
# sample).  Injections 'gatom_form_off', 'uatom_form_off', 'patom_form_off',
# 'atom_tag_int', 'atom_reg_x', 'uatom_row_read', 'uatom_mar_stale'.
for _i in range(0x20):
    FORMS0[_i], FORMS0[0x80 | _i] = ('op_atom', None, ()), ('atom', None, ())
FORMS0[0x04c] = ('uatom', None, ())
# Eighteenth milestone, the rest of draw_box/7's clause, write mode only,
# each kl0_count.sstage's rule carried in the same way:
#   pmi 37 GVCT A, n      get_vector_2's rule but MDR2 := {0, n} (16 bits)
#   pmi 43 / 45 UVALT / ULVALT A   MDR2 := A's word dereferenced, MAR1 := its
#                         cell, MAR2 := R02, TDAR from its tag; the entry |
#                         8 (write mode) and | 4 when the word is bound
#   pmi 47 UINT n         unify atom's rule with {0, n}
#   pmi 2b GRTRTL A, B, C get_list's bind with MAR2 := R02 (both elements
#                         new variables, given to A[B] and A[C]); on a list
#                         (read mode) the entry itself, 0070
# INFERENCE: the S-stage loads; the held words decide what is written.
# Injections 'gvct_size_plus1', 'uval_row_unbound', 'uval_mode_read',
# 'uint_tag_atom', 'grtrtl_mar2_stale', and each kind's form off.
FORMS0[0x037] = ('vec_n', None, ())
FORMS0[0x043] = FORMS0[0x045] = ('uval', None, ())
FORMS0[0x047] = ('uint', None, ())
FORMS0[0x02b] = ('list_rr', None, ())
VEC_N_ADD = 0
UVAL_BOUND_ROW, UVAL_W_ROW = 4, 8
UINT_TAG = 0
LIST_RR_HEAP = True
ATOM_REG = 'op'
ATOM_IMM_TAG = 1
UATOM_W_ROW = 4
UATOM_HEAP = True
VEC_REF_DEREF = True
VEC_MDR2_HEAP = True
VEC_W_ROW = 4
PVALP_DEREF = False
UVAR_NEW_TAG = GUNDF
UVAR_W_ROW = True
# Sixth milestone (2026-12-10): get_list's lundf COND.  002c loads MDR2 :=
# {2, R02} on the S1 bus (SD1F 5) and forms COND := carry(MAR1 - MDR2) in
# the same word; 0032 (lundf) ends on that COND or pushes the trail (0033,
# as 002e).  Two readings, each word- or nano-scoped:
# (1) The ALU reads MDR2 as it stood before the word (ref/pu's rule for
#     every ALU input).  MEASURED on image 2 by alu_old.py: the rival "the
#     ALU sees the S1 load", one word at a time, moves a pinned KL1 run on
#     six image-2 words that load MDR2 on S1 and read it in the ALU (1da1,
#     MDR2 := R07 with COND zero on MDR2 and YR, is 002c's shape; 1da2,
#     3322, 3324, 334e, 3390), and on none it leaves the 'old' reading
#     wrong.  PRINTED support: the thesis p.126 (psi_microword.md 3b), the
#     E stage's two phases run concurrently.  Carried to syspsi 002c:
#     INFERENCE (the same PU).  So 002c's COND is on the MDR2 the S stage
#     left, not the heap top.  002c's CNDF 1 joins CND1_WORDS (carry, as
#     0012 / 0034).  Injection 'glist_alu_new' (rival: MDR2 = the heap top).
# (2) What the S stage leaves in MDR2: R(10 | EMO1) = R12.  GLIST's
#     nano-code differs from get_nil's in OS1F 2, ODSF 1 and EMO1 2.  The
#     one KL1 entry with OS1F 2 and ODSF 1 is enqueue_goal_external (ODPF
#     0, EMO1 5; it differs in ACF, DFF, TDPF and EMO1's value), whose form
#     (ref/pu setup.LABEL_ODSF_MDR2_EMO1) loads R(10 | EMO1) into MDR2:
#     carried here, nano-scoped to OS1F 2 / ODSF 1 (INFERENCE; KL1's own
#     value there was not discriminated).  Support from the words: 0012,
#     get_integer's lundf row, compares the cell with R12 (YR := R12 at
#     0026); 002c loads only R13 (YR, for 0034's gundf compare), so
#     nothing else in get_list's routine supplies the lundf boundary R12.
#     The harness gives R12 and R13 opposite sides of the cell on every
#     arm (kl0_check.BOUNDARY), so R12, R13 and R02 are told apart.
#     Injections: 'glist_mdr2_stale' (no load: the fifth milestone's
#     STOP), 'glist_mdr2_r02' (R(EMO1), no 10), 'glist_mdr2_r13'.
KL0_WORDS['CND1_WORDS'] |= {0x002c}
GLIST_OS1F_ODSF = (2, 1)
GLIST_MDR2 = lambda emo1: 0x10 | emo1     # noqa: E731 (an injection replaces it)
ALU_NEW_WORDS = set()   # injection 'glist_alu_new': {0x002c}
# get_nil (pmi 26, GNIL, start 0020; setup0's 'x_tag0'): its own row and
# get_integer's bind rows (fourth milestone).  GNIL_OTHER_ROW: KL1's
# setup.ODPF0_OTHER_ROW (injection 'gnil_row_entry': 0, the entry)
FORMS0[0x026] = ('x_tag0', None, ())
GNIL_OTHER_ROW = 4
TAG_CNDF = (8, 9, 0xa, 0xb, 0xc, 0xd, 0xe, 0xf)   # pu.COND_RULES' tag tests
OPAQUE = 0x3f          # kl0_check.Proj's word for a term with no decided KL0 form
# injection switches (kl0_check.py --inject)
STORE = 'psi'          # 'kl1_store': the KL1 configuration (image 2 under 6800)
TWIN_CHECK = True
C16_SIGNED = True      # put_integer's immediate sign-extended (INFERENCE, as psi/kl0.py)
S_COND = True          # the S stage's COND when the tag test passes ('s_cond_false')
# Fifth milestone: get_variable_t (GVART, start 0454) and how a register
# holds a variable.  The words that make a variable write its register
# word with the stamp TGIF 2 EM1 6 (rassy: 'to_DST 6'), a ref, to the
# cell's address: put_variable_t 0811 / 0812 (A[x], A[y] := {6, MDR1}
# after 080f made {MDR1, MAR1} := {4, the cell} and 0810 pushed it),
# put_variable_p 0c00 and put_unsafe_value 0c14 (A[x] := {6, MDR1}).  The
# cell's own word is {gundf 4, the cell} (080f).  So a register holds an
# unbound variable as {ref, its cell} (READ from the held words, not
# run: INFERENCE that every register variable the census meets was made
# so; unify_variable_t could leave a cell's raw word, which no sample
# says).  GVART's routine 0454 A[y] := MDR1, COND := MDR1's tag is 4;
# 0455 ends unless COND; 0456 (a DBGF word, not modelled) rewrites A[y].
# 'x_reg': MDR1 := A[x] as the register holds it, with no dereference
# (OURS, with that support); a variable gives {REGVAR_TAG, its cell}.
# Injections: 'regvar_gundf' (rival: the cell's own word, tag 4: every
# variable sample reaches the DBGF word 0456), 'regvar_lundf' (rival, tag
# 5: copied as 6 is, NOT discriminated by GVART).
REGVAR_TAG = KL0_REF
# The same routine's 0454 on a bound non-variable (a vector, an
# instance, a string: Proj's opaque word): its tag is none of the
# variable tags 4-7 (gundf, lundf, ref, hook; kl0_tag's pairing and GINT's
# column 6, fourth milestone), so a tag test against one of them is
# false whatever the KL0 tag of the term is (INFERENCE, word-scoped to
# NONVAR_TEST_WORDS).  Injection 'nonvar_test_off' (the old STOP),
# 'nonvar_as_gundf' (rival: the test true, 0456).
NONVAR_TEST_WORDS = {0x0454}
# Sixth milestone: get_variable_p Y, A (pmi 20, GVARP, start 0450; ACF 4,
# DFF 0, ODPF 2, OS1F 4, ODSF 0).  The words (held; ref/pu's generic
# decode): 0450 COND := MDR1's tag is 4 (CNDF 9 EM1 4, as 0454); 0451
# [MAR1] := MDR1 (CCF 10), end unless COND (JMPF 1 EM3 3, as 0455); 0452
# / 0453 (gundf, DBGF) MDR1 := {1, 1}, [MAR1] := MDR1.  So the S stage
# leaves A[x] in MDR1 as get_variable_t's 'x_reg' (the register word, no
# dereference; a variable as {ref 6, its cell}) and Y's cell in MAR1:
# 'x_env' (OURS, with that support).  Y's cell is ENV_REG + Y_OFFSET + y:
#   ENV_REG R10: allocate's 0461 writes XR, R10 := {ref, R1d + YR}, the
#     new frame, and 0465 R1d := {ref, XR} (INFERENCE: R10 names the
#     environment; R1d is the stack top it was made from).  The KL1 A
#     stage's goal-record address is R10 + the operand too (ref/pu
#     setup.R_REC, 'arg_x'): the same register, another ACF (INFERENCE).
#   Y_OFFSET 0: OURS (the frame's header is below R10: 0461-0468 write
#     [MAR1++] from R1d, before R10 = R1d + YR).
# Neither was discriminated at the sixth milestone (kl0.py has no
# addresses; the harness set R10 := kl0_check.ENV_BASE).  Seventh milestone:
# both are MEASURED by a run of the held allocate (FORMS0 'alloc' below):
# its frame is a 4-cell header, then the Y cells, R10 := the first Y cell;
# kl0_check now lays that frame (alloc_frame) and expects Y's write at the
# cell allocate's loop laid for y.  Rivals 'gvarp_env_r1d' (R1d) and
# 'gvarp_y_offset' (+1) DIFFER.  What else is checked: the word written
# (the register word as it stands, Y traced from the model's frame,
# kl0_check Sample.env) and that nothing else is written.  Injections: 'gvarp_form_off', 'gvarp_deref'
# (rival: the S stage dereferences A first), 'gvarp_nonvar_off' (0450 not
# in NONVAR_TEST_WORDS).
NONVAR_TEST_WORDS |= {0x0450}
FORMS0[0x020] = ('x_env', None, ())
REGVAR_BOUND = True     # a bound variable's register word too (injection 'regvar_bound_off')
X_ENV_DEREF = False     # injection 'gvarp_deref': the S stage dereferences A first
ENV_REG = 0x10
Y_OFFSET = 0
NONVAR_AS = None        # injection 'nonvar_as_gundf': the opaque word's tag read as this
VAR_TAGS = (4, 5, 6, 7)

XY_SHIFT = 2           # the ODPF 3 start modification bit (setup.ODPF3_SHIFT)

# Sixth milestone: what DBGF does (bit 63; pu.py raises 'DBGF set').
# PRINTED: the thesis's PSI-III microinstruction (Fig. 3-25, p.143) has
# DBGF "as PSI-II", whose DBGF (p.113) is "as PSI-I, breakpoint or GEVC
# increment, chosen by a control flag", and PSI-I's (p.74) "set breakpoint
# or increment evaluation counters GEVC1/2" (docs/psi_microword.md 1-3).
# So DBGF does not name a data-path operation: with breakpoints off (no
# console debugger) the word's other fields run, and a GEVC count, if
# selected, is not on the PU's registers or memory (INFERENCE: the thesis
# lists DBGF as one field beside the others).  MEASURED (kl0_pu.py
# --counts): DBGF is set in 86 syspsi words, 82 of them with no data-path
# field set (6ac6-6ade, 7fd0-7ffb among them: filler / trap targets); the
# four others are 03fc, 0452, 0456 and 1586 (0452 and 0456 are
# get_variable_p / _t's gundf arms).  Image 2's 57 have no data-path
# field set.  Read: 0452 (GVARP) and 0456
# (GVART) are the arms a register holding a raw gundf word takes, which
# put_variable's words never make (a register holds {ref 6, its cell},
# fifth milestone), so a breakpoint on an arm that should not be reached
# (an assertion) fits (INFERENCE).  Word-scoped: DBGF_RUN_WORDS run with
# bit 63 cleared, each recorded in pu.dbgf_hits.  0456 makes A[y] := {1,
# EM2 2} (AS1F 3 with AS2F 0: the constant EM2, ref/pu's rule), 0452 MDR1
# := {1, 1} for 0453's write.  Injection 'dbgf_raise' (the set emptied:
# pu.py's raise, the fifth milestone's state); 'regvar_gundf' and
# 'nonvar_as_gundf' now run 0456 to its end and DIFFER instead of STOP.
DBGF_RUN_WORDS = {0x0452, 0x0456}

# Seventh milestone: the test-and-branch less_than (blt f4 jmpULET, start
# 1830) and not_less_than (blt f5 jmpILET, 1840): 'xy_br'.  Nano-code ACF 5,
# DFF 0, ODPF 3, ODSF 2, TDPF 7, EMO2 0, the same in every field as LESST /
# noLESST (blt 66 / 67) but MAF (MEASURED, sysidat --row).  So add's ODPF 3
# rule (xy_imm, INFERENCE as the twin): MDR1 := A[x], MDR2 := A[y], start
# when both are integers.  The integer arm (held words):
#   1830 (1840) MDR1 - MDR2, CNDF 7 EM1 0a (lt, signed: ref/pu's reading);
#   1831 (1841) XR := R04, MDR2 := the IR's field (SC2F 1: ref/pu's
#     RULES['sc2f1_ir'] 'ext_ir', rassy ext_ir/2's field EM2 & 15, a
#     HELD-SOURCE rule; it gives the cell's low byte c), end if lt (f5: end
#     unless lt);
#   1832 R04 := XR + MDR2 + 1 (ALF 3 add_with_one), 1833 end.
# So 'go on' ends with R04 as it was, and the jump is R04 := R04 + c + 1.
# R04 is the next cell (KL1's A stage leaves pc + 1 there: ref/pu
# f4_ahead.md, the same PU; OURS seed BR_PC), so pc + 1 + c + 1 is
# kl0_opcodes.tsv's `cell + 2 + u8`: the held words agree with the tsv's
# else target (asm/mekbn's rtl prints SC2F 1 as 'R01'; ref/pu reads it as
# the IR).
# The non-integer arm (1834-1839, 184a-1853) is LESST's 102c-1031 and
# 1046-104f word for word but for branch targets and 1838's XR := R04
# (MEASURED, kl0_check.py --cmp); it is read, not run (a run reaches 1561,
# the same-tag case_branch, under three more readings: README "Seventh
# milestone"), so only two integers are run (BR_INT_ONLY: kl0_check
# counts the other shapes as not run).  Injections 'br_lt_unsigned' (the
# lt read unsigned), 'br_ir_c16' (the IR field read as the low 16 bits),
# 'br_pc_off' (R04 not seeded), 'br_form_off', 'br_all_shapes'.
# Seventh milestone: allocate n (pmi 5f ALLOC, start 0460; ACF 0, DFF 1,
# ODPF 1, OS1F 4, ODSF 0, TDPF 0, EMO1 0): 'alloc'.  The held words, run
# (kl0_check.py census; ref/pu's generic decode, nothing word-scoped):
#   0460 MAR1 := {VECT2o, R1d} (the stack top), YR := 4 (EM3), MDR1 :=
#        {VECT2o, MDR1} (the S stage's MDR1), COND := CNDF 7 EM1 14 (rassy
#        position 20, the flag ref/pu names SUSPF; its KL0 meaning is open);
#   0461 XR, R10 := {REFo, R1d + 4}, R03 := n (SC2F 1: the IR byte a),
#        [MAR1++] := {VECT2o, MDR1}; 0462 / 0463 [MAR1++] := R11, MDR1 :=
#        {UNDF 8 | REFo, R12} by the flag; 0464 [MAR1++] := that; 0465 / 0466
#        [MAR1++] := R14;
#   n = 0: 0465 R1d := XR (= R10), end;
#   n > 0: 0466 MDR1 := {5, XR}, 0467 (a loop on R03) [MAR1++] := {5, the
#        cell}, 0468 R1d := R10 + n, end.
# So the frame is a 4-cell header at the old R1d, then n cells each {lundf
# 5, itself} (a fresh local unbound variable: the fourth milestone's tag
# 5), R10 := the first of them and R1d := the cell after the last.  So
# get_variable_p's Y cell y is R10 + y: ENV_REG R10 and Y_OFFSET 0 are now
# MEASURED on the held words (they were INFERENCE / OURS), and kl0_check
# derives GVARP's cell from this run (alloc_frame), not from ENV_BASE.
# The S stage (OURS, with support): MAR2 := R10 (NANO_ODPF1, EMO1 0, ODSF
# 0: KL1's pop rule; nothing on the path reads MAR2), MDR1 := ALLOC_MDR1,
# an OURS value: DFF 1 / OS1F 4's source is not decided (the tsv row's
# "keeps the continuation" suggests the continuation; INFERENCE).  The
# header's contents (MDR1, R11, R12, R14: seeded by the harness) are not
# compared, only where it lies.  Injections 'alloc_form_off',
# 'gvarp_env_r1d' (rival ENV_REG R1d), 'gvarp_y_offset' (rival Y_OFFSET
# 1), 'alloc_ir_c16' is not needed: n comes through the same IR field as
# f4's else byte.
FORMS0[0x05f] = ('alloc', None, ())
# Thirteenth milestone: MDR1 := R10, the caller's environment (0460 / 0461
# stamp it into the header's first cell; the return reads it back as R10).
# Decided on the counted run (kl0_count injections 'alloc_mdr1_r1d' and
# 'alloc_mdr1_r11': the held census goes from 5 to 83 / 125 Diff methods,
# each a return whose R10 is not the model's frame).  ALLOC_MDR1 None is
# that reading; the seventh milestone's OURS value is injection
# 'alloc_mdr1_ours' here (the sample path does not compare the header).
ALLOC_MDR1 = None
FORMS0[0x1f4] = ('xy_br', None, ())
FORMS0[0x1f5] = ('xy_br', None, ())
BR_PC_REG = 0x04
BR_PC = 0x00001000      # OURS: the next cell's address, R04's seed (injection 'br_pc_off': None)
# Eighth milestone (2026-12-11): get_short_constant A, pool (pmi 29 GSCNST,
# start 0165; ACF 0, DFF 0, ODPF 2, OS1F 4, ODSF 2, TDPF 2): 'x_pool'.  The
# census's 44 samples are all an unbound A (write mode) bound to a string
# (42) or a list (2) from the code's pool.  The S stage (OURS, with
# support): MAR1 := A's cell, MDR1 := {its unbound tag, the cell} (as
# get_integer's ODPF 4 rule), MDR2 := {ref 6, the pool cell's address}
# (kl0_opcodes.tsv: pool cell = cell + s16; the instruction's cell is the
# OURS CODE_PC), TDAR from A's tag (TGT column 7 - TDPF).  The held words
# (ref/pu's generic decode, the readings below word-scoped):
#   0165  XR := R13, YR := R12, case_branch on A's tag: lundf 0202, gundf 0204
#   0202 / 0204  MAR2 := MDR2; CNDF 7 EM1 33 (case_tag_setup mdr2) in a
#         JMPF 1 word, which under ref/pu's rule (cndf_free) forms nothing
#   0203 / 0205  COND := carry(MAR1 - YR) / carry(the gundf twin): the
#         words are 0012 / 0014's compares, field for field (AS1F 6 AS2F 1
#         / AS1F 3 AS2F 2, ALF 1, CNDF 1), MCF 03 reset_sw00; case_branch
#         0240 / 0250 | TDAR, A's tag again: 0242 / 0254
#   0242 / 0254  sign(MDR1 - MDR2), the cell against the pool address;
#         below the boundary (COND false) 0243 / 0255 set_sw00 (MCF 0b)
#   0315 / 031d  the sign arm: the pool below the cell -> 0316 / 031e,
#         above -> 0319 (both tags; 031d also YR := R13)
#   0316 / 031e  MDR1 := {ref 6, MDR2} (a TGIF 3 stamp; ref/pu's decode
#         gives tag 6, EM2 6, from a tag-0 seed: scratch run), COND :=
#         sw00 (CNDF 7 EM1 10) in a JMPF 1 word
#   0317 / 031f  CCF 18 'unify_write mar1 mdr1', MAR1 := R1f, MDR1 :=
#         {lundf / gundf, the cell}, end unless COND; 0318 / 0320 push MDR1
#         at R1f and step R1f (as 002e: the trail)
#   0319 / 031a  (pool above) MDR2 := {ref, the cell}, CCF 1b 'unify_write
#         mar2 mdr2' at the pool cell, COND := carry(MAR2 - YR); 031b ...
# READINGS, each word-scoped:
# (1) The code area lies below the heap and the stack (owner, 2026-12-11:
#     adopted as INFERENCE from function).  0242's sign arm binds the
#     younger cell to the older, so a pool constant is bound right only if
#     the code is below every variable cell: CODE_PC (OURS) is below
#     kl0_check's VAR_AREA, STACK_TOP, HEAP_TOP and TRAIL_TOP.  Injection
#     'gsc_code_above' (the rival: the pool cell above the cells: 0319 /
#     031a write into the pool cell).
# (2) 0203 / 0205's CNDF 1 is carry (CND1_WORDS), as 0012 / 0014's, whose
#     words they repeat (INFERENCE, as the fourth milestone's).  Injection
#     'gsc_cnd1_off' (STOP).
# (3) CCF 18 (0317 / 031f) is a write of MDR1 at the OLD MAR1, and CCF 1b
#     (031a) a write of MDR2 at the old MAR2: rassy's names (HELD-SOURCE,
#     pu.CCF_NAMES) give the registers, and the fourth milestone's CCF 1a
#     reading (a write, as CCF 12) gives the rest (INFERENCE, the same
#     family).  0317 loads MAR1 := R1f and MDR1 := {tag, the cell} in the
#     same word, the trail's set-up for 0318, so the write uses the
#     registers as they stood before the word (ref/pu's rule for a memory
#     write).  CCF 1b is reached only under 'gsc_code_above' (read, not
#     decided by a run).  Rivals 'gsc_uw_new_mar1' (the MAR1 the word
#     loads) and 'gsc_uw_new_mdr1' (the MDR1 it loads).
# (4) 0316 / 031e form COND := sw00 although they are JMPF 1 words
#     (J1_CNDF_WORDS, as ref/pu's 1ef6 / 1ef8; INFERENCE from function:
#     otherwise 0203's reset_sw00 and 0243's set_sw00 are dead, and a cell
#     below the boundary is never trailed, unlike get_integer's 002e).
#     Injection 'gsc_j1_off' (the below arms bind with no trail: DIFFER).
# DECIDED F6-5 (below; the census does not discriminate it; README "Eighth
# milestone", "Ninth milestone"): 0202 / 0204's case_tag_setup does form a TDAR too (the
# same exception as (4)), 0203 / 0205 case on the constant's tag, not A's:
# MDR2 {ref, pool} goes through the dereference 0240 / 0250 -> 02e7-02e9
# (whose return 02e8 is again a JMPF 1 case_tag_setup) to the bind rows
# 0248-024d / 0258-025d (CCF 1a, the fourth milestone's reading), and A is
# bound to the pool word itself, not a ref to it, with no sign test.  The
# 44 samples run equal either way: injection 'gsc_tdar_off' moves the path.
# By construction: the pool address is the S stage's seed; no pool content
# is compared under the pinned reading (only that A's cell gets {ref, it});
# MDR2 is seeded already tagged ref 6, so the pinned run does not test
# 0316's stamp (a scratch run with a tag-0 seed did: tag 6).
FORMS0[0x029] = ('x_pool', None, ())
CODE_PC = 0x00000fff    # OURS: the instruction's cell (the code area, below every variable cell)
GSC_POOL_WORD = {'str': (3, 0x00300000), 'cons': (2, 0x00200000)}   # OURS values; tags strg 3 / list 2 (KL0.md pairing)
KL0_WORDS['CND1_WORDS'] |= {0x0203, 0x0205}
KL0_WORDS['J1_CNDF_WORDS'] |= {0x0316, 0x031e}
GSC_UW_WORDS = {0x0317, 0x031f, 0x031a}
UNIFY_WRITE_WORDS |= GSC_UW_WORDS
# the unify_write CCFs: rassy's names (HELD-SOURCE): (address, data) register
UW_REGS = {0x18: (mekbn.MAR1, mekbn.MDR1), 0x19: (mekbn.MAR2, mekbn.MDR1),
           0x1a: (mekbn.MAR1, mekbn.MDR2), 0x1b: (mekbn.MAR2, mekbn.MDR2)}
GSC_UW_RULE = 'old'     # injections 'gsc_uw_new_mar1', 'gsc_uw_new_mdr1'
# Owner decision F6-5 (2026-12-11, "do recommended", docs/pu_fast_plan.md):
# the reading NOT DECIDED above is the rule.  0202 / 0204 / 02e8's
# case_tag_setup forms a TDAR in a JMPF 1 word, as 0316 / 031e's COND
# (one rule for the KL0 JMPF 1 set-ups), so a constant goes through the
# dereference to the tag-indexed bind rows 0248-024d / 0258-025d and A is
# bound to the pool word itself.  INFERENCE (from function and the tag-
# indexed rows; the census does not discriminate it).  Rival injection
# 'gsc_tdar_off' (the eighth milestone's reading: A bound to {ref, pool}).
GSC_TDAR = True
GSC_TDAR_WORDS = {'J1_CNDF_WORDS': {0x0202, 0x0204, 0x02e8}, 'CND1_WORDS': {0x0241, 0x0251}}
GSC_TDAR_UW = {0x0248, 0x024a, 0x024c, 0x0258, 0x025a, 0x025c}
for _k, _ws in GSC_TDAR_WORDS.items():
    assert not (KL0_WORDS[_k] & _ws), _k     # 'gsc_tdar_off' removes exactly these
    KL0_WORDS[_k] |= _ws
assert not (UNIFY_WRITE_WORDS & GSC_TDAR_UW)
UNIFY_WRITE_WORDS |= GSC_TDAR_UW


# eighteenth milestone: GRTRTL's bind rows (0062 lundf, 0064 gundf, get_list's
# 0032 / 0034 again) and UVALT's globalising row (01ba): CCF 1a as the write
# at the old MAR1, and the carry it forms with the boundary register
E18_WORDS = {0x0062, 0x0064, 0x01ba}
UNIFY_WRITE_WORDS |= E18_WORDS
KL0_WORDS['CND1_WORDS'] |= E18_WORDS


class _DbgfClear(object):
    """IMG with bit 63 of one word cleared (DBGF_RUN_WORDS)."""

    def __init__(self, img, a):
        self.img, self.a = img, a

    def __getitem__(self, k):
        x = self.img[k]
        return x & ~(1 << 63) if k == self.a else x

    def __len__(self):
        return len(self.img)


class KL0PU(PU.PU):
    def __init__(self):
        st = pu_store.stores()
        PU.PU.__init__(self, fw=st.fw)
        self.st = st
        self.img = st.psi if STORE == 'psi' else st.kl1_wcs
        self.tgt = NoTGT() if KL0_TGT is None else pu_sysinit.tgt(st, KL0_TGT)
        self.reached = None
        # the S-stage dereference stand-in (sderef): opaque word -> ('unbound',
        # cell address) | ('bound', the word the chain reaches); set by the
        # harness from the model's variables (kl0_check.py); undf_tag: the
        # tag an unbound cell is given (GUNDF or LUNDF, an arm of the run)
        self.vars = {}
        self.undf_tag = LUNDF
        self.structs = {}       # eighteenth: an opaque structure's word -> its {tag, address} (kl0_check)
        self.regvar = {}        # x_reg: the register word presented -> the variable's opaque word
        self.dbgf_hits = []     # DBGF words run (DBGF_RUN_WORDS)
        if SEED_STALE:
            for n in range(32):
                self.w.setdefault(n, PU.STALE)
                self.r.setdefault(n, PU.STALE)
        if not _SCOPED:
            _SCOPED.append(kl1_scoped())
        self.scoped = _SCOPED[0]

    def step(self, upc):
        if upc in DBGF_RUN_WORDS and self.img[upc] >> 63 & 1:
            # sixth milestone: DBGF (DBGF_RUN_WORDS above) is a breakpoint /
            # GEVC count, not modelled; the word's other fields run
            self.dbgf_hits.append(upc)
            img = self.img
            self.img = _DbgfClear(img, upc)
            try:
                return self.step_kl0(upc)
            finally:
                self.img = img
        return self.step_kl0(upc)

    def step_kl0(self, upc):
        if upc in LEAVE:
            self.reached = (LEAVE[upc], upc)
            self.mstk = []
            return None
        if upc is not None and upc < SHARED_LO and upc in self.scoped:
            raise PU.Unmodelled(upc, 'KL1_SCOPED: a ref/pu rule scoped to image 2\'s word'
                                ' %04x; syspsi holds other code there' % upc)
        return PU.PU.step(self, upc)

    def alu(self, upc, x, old):
        if upc in ALU_NEW_WORDS:
            # injection 'glist_alu_new' (rival of GLIST reading (1)): the ALU
            # sees the value this word's S1 bus loads (SD1F 5: MDR2)
            v = self.s1_seen
            if v is not None and mekbn.field(x, 'TGIF') & 1 and not PU.is_stale(v):
                v = (self.stamp_tag(x), v[1])
            old = dict(old)
            old[mekbn.field(x, 'SD1F')] = v
        return PU.PU.alu(self, upc, x, old)

    def evaluate(self, upc):
        carried = [(name, PU.__dict__[name]) for name, ws in KL0_WORDS.items() if upc in ws]
        for name, ws in carried:
            ws.add(upc)
        uw = upc in UNIFY_WRITE_WORDS and UW_RULE
        # eighth milestone: the word's own unify_write CCF (18, 1a or 1b)
        ccf = mekbn.field(self.img[upc], 'CCF') if uw else 0x1a
        had = PU.CCF_RASSY.get(ccf)
        if uw:
            PU.CCF_RASSY[ccf] = ('write',) + UW_REGS[ccf] + (False,)
        try:
            c = PU.PU.evaluate(self, upc)
        finally:
            for name, ws in carried:
                ws.discard(upc)
            if uw:          # word-scoped: ref/pu's table as it was
                if had is None:
                    PU.CCF_RASSY.pop(ccf, None)
                else:
                    PU.CCF_RASSY[ccf] = had
        if uw and ccf == 0x18 and GSC_UW_RULE != 'old':
            # eighth milestone's rivals (injections): the registers this word loads
            (a, d), = c['mem_writes']
            if GSC_UW_RULE == 'new_mar1':
                a = c['wr'][mekbn.MAR1][1]
            elif GSC_UW_RULE == 'new_mdr1':
                d = c['wr'][mekbn.MDR1]
            c['mem_writes'] = [(a, d)]
        if uw and ccf == 0x1a and uw != 'mdr2':
            # the rival readings (injections): the same write, otherwise read
            (a, d), = c['mem_writes']
            if not isinstance(self.wr.get(mekbn.MDR1), tuple) and uw != 'new_mar1' or \
                    uw == 'new_mar1' and mekbn.MAR1 not in c['wr']:
                # (eighteenth: 01ba, whose S stage leaves MDR1 alone and
                # which loads no MAR1: the rival has no value there)
                raise PU.Unmodelled(upc, 'the rival unify_write reading %s: no value' % uw)
            if uw == 'mdr1':
                d = self.wr[mekbn.MDR1]
            elif uw == 'keep_tag':
                d = (self.wr[mekbn.MDR1][0], d[1])
            elif uw == 'new_mar1':
                a = c['wr'][mekbn.MAR1][1]
            c['mem_writes'] = [(a, d)]
        if mekbn.field(self.img[upc], 'CNDF') in TAG_CNDF:
            seen = [v for _, v in c['reg_reads']] + list((c['alu_seen'] or ())[:2]) + \
                [getattr(self, 's1_seen', None)]
            x = self.img[upc]
            if upc in NONVAR_TEST_WORDS and mekbn.field(x, 'CNDF') == 9 \
                    and mekbn.field(x, 'EM1') in VAR_TAGS and NONVAR_AS is None \
                    and not any(isinstance(v, tuple) and v in self.vars for v in seen):
                # a non-variable's opaque word: the test against a variable
                # tag is false (fifth milestone; pu's rule compares 3f)
                return c
            if any(isinstance(v, tuple) and v[0] == OPAQUE for v in seen):
                raise PU.Unmodelled(upc, 'CNDF %x tag test on an opaque word (a term whose'
                                    ' KL0 tag is not decided)' % mekbn.field(self.img[upc], 'CNDF'))
        return c


def twin(st, name):
    idx, _, imm = st.fw.kl1_entries()[name]
    return S.nano(st.fw, idx), imm


def wderef(pu, w):
    """sderef, after following a {ref, cell} register word (an element made
    earlier in the lockstep) one step to the cell's word (VEC_REF_DEREF)."""
    if VEC_REF_DEREF and isinstance(w, tuple) and w[0] == KL0_REF and w[1] in pu.mem:
        w = pu.mem[w[1]]
    return known(pu, sderef(pu, w))


def known(pu, w):
    if not isinstance(w, tuple) or PU.is_stale(w):
        raise S.SStageUnknown('an operand word that is not known: %r' % (w,))
    return w


def heap_top(pu, what):
    gr = pu.r.get(0x02)
    if not isinstance(gr, tuple) or PU.is_stale(gr):
        raise S.SStageUnknown('%s: no heap top (R02)' % what)
    return (0, gr[1])


def setup0(pu, idx):
    """Load MDR/MAR for the KL0 instruction pu.ir (decode index idx);
    return the microprogram start address.  Raises S.SStageUnknown for
    an entry with no form, or an operand the form does not cover."""
    st = pu.st
    if idx not in FORMS0:
        raise S.SStageUnknown('no KL0 set-up form for %03x %s' % (idx, st.mnemonic(idx)))
    form, tname, free = FORMS0[idx]
    w = st.idat[idx]
    nc = sysidat.fields(w)
    start = sysidat.start(st.idat, idx)
    paged = (w >> 35) & 3 != 0
    imm = nc['EMO2'] if paged else None
    if TWIN_CHECK and tname:
        tn, timm = twin(st, tname)
        diff = [f for f in NANO_TWIN_FIELDS if f not in free and nc[f] != tn[f]]
        if diff or (imm is None) != (timm is None):
            raise S.SStageUnknown('%03x %s: nano-code differs from its twin %s in %s' % (
                idx, st.mnemonic(idx), tname, ' '.join(diff) or 'the start form'))
    pu.tdar = None
    t, v = pu.ir
    if form == 'y':
        pu.wr[mekbn.MDR1] = operand(pu, 'y')
        return start
    if form == 'x':
        pu.wr[mekbn.MDR1] = operand(pu, 'x')
        return start
    if form in ('x_reg', 'x_env'):
        # get_variable_t (fifth milestone, REGVAR_TAG above): no
        # dereference; a variable is the register word {ref, its cell}
        w = operand(pu, 'x')
        v = pu.vars.get(w)
        if v is not None:
            # sixth milestone: a bound variable is its register word too,
            # {ref, its cell} (the same reading; the harness gives it a cell)
            cell = v[1] if v[0] == 'unbound' else (v[2] if len(v) > 2 and REGVAR_BOUND else None)
            if cell is None:
                raise S.SStageUnknown('%s on a bound variable: its register word (a ref to'
                                      ' its cell) has no cell here' % st.mnemonic(idx))
            pu.regvar[(REGVAR_TAG, cell)] = w
            w = (REGVAR_TAG, cell)
        elif NONVAR_AS is not None and isinstance(w, tuple) and w[0] == OPAQUE:
            w = (NONVAR_AS, w[1])
        if form == 'x_env' and X_ENV_DEREF:     # injection 'gvarp_deref' (rival)
            w = sderef(pu, operand(pu, 'x'))
        pu.wr[mekbn.MDR1] = w
        if form == 'x_env':
            # get_variable_p (sixth milestone, ENV_REG above): MAR1 := Y's cell
            e = pu.r.get(ENV_REG)
            if e is None or PU.is_stale(e):
                raise S.SStageUnknown('%s: no environment register (R%02x)' % (st.mnemonic(idx), ENV_REG))
            pu.wr[mekbn.MAR1] = (0, (e[1] + Y_OFFSET + pu.ir_field('y')) & M32)
        return start
    if form == 'c8_mdr1':           # injection only: the operands the other way round
        pu.wr[mekbn.MDR2] = operand(pu, 'x')
        pu.wr[mekbn.MDR1] = (nc['EMO2'], (v >> 8) & 255)
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start
    if form == 'x_c8':
        d1 = sderef(pu, operand(pu, 'x'))
        if d1[0] != imm and d1[0] not in UNDF_TAGS_RUN:
            raise S.SStageUnknown('%s on tag %02x: only an integer operand or an unbound'
                                  ' variable is run' % (st.mnemonic(idx), d1[0]))
        pu.wr[mekbn.MDR1] = d1
        pu.wr[mekbn.MDR2] = (nc['EMO2'], (v >> 8) & 255)
        # COND := the operand's tag is the immediate's (INFERENCE: as
        # 's_odpf3_xy' / ODPF3_XY_COND; 11a1's JMPF e tests a condition
        # no earlier word of the routine forms).  Fourth milestone: an
        # unbound variable's cell gives COND false (the same reading)
        pu.cond, pu.cond_cycle = S_COND if d1[0] == imm else not S_COND, 'S'
        return start
    if form == 'x_c16_tag':
        d1 = sderef(pu, operand(pu, 'x'))
        if d1[0] in UNDF_TAGS_RUN and S_BIND:
            # fourth milestone: an unbound variable (ODPF 4, as KL1's
            # S_CHAIN_ODPF4 for get_bound_value / wait_integer: MAR1 := the
            # variable's cell, MDR1 := the cell's word, TDAR from its tag;
            # OURS, with support: 0012 / 0014 write at MAR1 and 002e pushes
            # MDR1, so MDR1 must name the cell)
            pu.wr[mekbn.MAR1] = (0, d1[1])
        elif d1[0] != nc['EMO2']:
            raise S.SStageUnknown('%s on tag %02x: only an integer operand or an unbound'
                                  ' variable is run' % (st.mnemonic(idx), d1[0]))
        c = v & 0xffff
        if C16_SIGNED and c & 0x8000:
            c -= 0x10000
        pu.wr[mekbn.MDR1] = d1
        pu.wr[mekbn.MDR2] = (nc['EMO2'], c & M32)
        pu.tdar = ('S', pu.tgt[TGT_COLUMN(nc['TDPF'])][d1[0] & 63])
        return start
    if form == 'x_tag0':
        # get_nil A (fourth milestone; OURS, with support).  Nano-code ODPF
        # 0 with the tag immediate EMO2 1 (atom), TDPF 1: KL1's ODPF 0 rule
        # (setup 's_odpf0': the entry when A's tag is the immediate's, else
        # entry | 4 with TDAR from the TGT, column 7 - TDPF; INFERENCE as
        # that rule).  The held words agree with it: 0020 (the entry) tests
        # MDR1's value for zero and ends or fails (0021 / 0022); 0024
        # (entry | 4) makes MDR2 := {atom, 0} (TGIF 2 EM1 1, ALU 0 + 0, ADF
        # 5) and case_branches on 0010 | TDAR, get_integer's rows: so nil
        # is atom 0 (INFERENCE; kl0_check.Proj projects kl0.NIL so) and an
        # unbound A binds through 0012 / 0014.
        d1 = wderef(pu, operand(pu, 'x'))     # (eighteenth: or an element made earlier in the lockstep)
        pu.wr[mekbn.MDR1] = d1
        if d1[0] == nc['EMO2']:
            return start
        if d1[0] not in UNDF_TAGS_RUN or not S_BIND:
            raise S.SStageUnknown('%s on tag %02x: only an atom or an unbound variable is run'
                                  % (st.mnemonic(idx), d1[0]))
        pu.wr[mekbn.MAR1] = (0, d1[1])
        # fifth milestone (get_list's 002c reads the old MDR2 in its ALU):
        # the registers the rule does not set are not known (STALE: a
        # decisive use raises)
        for r in (mekbn.MDR2, mekbn.XR):
            if pu.wr.get(r) is None:
                pu.wr[r] = PU.STALE
        if (nc['OS1F'], nc['ODSF']) == GLIST_OS1F_ODSF and GLIST_MDR2 is not None:
            # sixth milestone: get_list's S stage loads MDR2 (GLIST_MDR2 above)
            pu.wr[mekbn.MDR2] = pu.r.get(GLIST_MDR2(nc['EMO1']), PU.STALE)
        pu.tdar = ('S', pu.tgt[TGT_COLUMN(nc['TDPF'])][d1[0] & 63])
        return start | GNIL_OTHER_ROW
    if form == 'x_pool':
        # eighth milestone: get_short_constant in write mode (GSCNST above)
        d1 = sderef(pu, operand(pu, 'x'))
        if d1[0] not in UNDF_TAGS_RUN or not S_BIND:
            raise S.SStageUnknown('%s on tag %02x: only an unbound variable (write mode) is run'
                                  % (st.mnemonic(idx), d1[0]))
        c = v & 0xffff
        c -= 0x10000 if c & 0x8000 else 0
        pool = (CODE_PC + c) & M32
        pu.wr[mekbn.MAR1] = (0, d1[1])
        pu.wr[mekbn.MDR1] = d1
        pu.wr[mekbn.MDR2] = (KL0_REF, pool)
        pu.wr[mekbn.XR] = PU.STALE
        if getattr(pu, 'pool_word', None) is not None:
            pu.mem[pool] = pu.pool_word     # read under GSC_TDAR (decision F6-5)
        pu.tdar = ('S', pu.tgt[TGT_COLUMN(nc['TDPF'])][d1[0] & 63])
        return start
    if form == 'uvar':
        # unify_variable_t (thirteenth milestone, UVAR_W above), write mode
        # only: MAR1 := R02 (the heap top), MDR1 := {gundf, R02}, start | 4
        if not pu.flags.get('WMODE'):
            raise S.SStageUnknown('%s in read mode: not run (no read-mode sample; the'
                                  ' entry word 0140 is read, not run)' % st.mnemonic(idx))
        gr = pu.r.get(0x02)
        if not isinstance(gr, tuple) or PU.is_stale(gr):
            raise S.SStageUnknown('%s: no heap top (R02)' % st.mnemonic(idx))
        pu.wr[mekbn.MAR1] = (0, gr[1])
        pu.wr[mekbn.MDR1] = (UVAR_NEW_TAG, gr[1])
        # the S stage's COND (kl0_count.sstage gives every instruction COND
        # true at S; 0144's conditional end reads it)
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start | (4 if UVAR_W_ROW else 0)
    if form == 'vec_w':
        # get_vector_2 (seventeenth milestone, FORMS0[0x032] above), write mode
        w = operand(pu, 'x')
        if VEC_REF_DEREF and isinstance(w, tuple) and w[0] == KL0_REF and w[1] in pu.mem:
            w = pu.mem[w[1]]
        d1 = sderef(pu, w)
        if d1[0] not in UNDF_TAGS_RUN or not S_BIND:
            raise S.SStageUnknown('%s on tag %02x: only an unbound variable (write mode) is run'
                                  % (st.mnemonic(idx), d1[0]))
        gr = pu.r.get(0x02)
        if VEC_MDR2_HEAP and (not isinstance(gr, tuple) or PU.is_stale(gr)):
            raise S.SStageUnknown('%s: no heap top (R02)' % st.mnemonic(idx))
        pu.wr[mekbn.MDR1] = d1
        pu.wr[mekbn.MAR1] = pu.wr[mekbn.MAR2] = (0, d1[1])
        pu.wr[mekbn.MDR2] = gr if VEC_MDR2_HEAP else PU.STALE
        pu.wr[mekbn.XR] = PU.STALE
        pu.tdar = ('S', pu.tgt[TGT_COLUMN(nc['TDPF'])][d1[0] & 63])
        return start | (VEC_W_ROW if d1[0] != nc['EMO2'] else 0)
    if form == 'atom':
        # put atom (eighteenth milestone, FORMS0[0x080] above)
        pu.wr[mekbn.MDR1] = (ATOM_IMM_TAG, v & 0xffffff)
        return start
    if form == 'op_atom':
        # get atom: get_integer's rule, the register the operation names
        d1 = known(pu, sderef(pu, operand(pu, ATOM_REG)))
        d1 = pu.structs.get(d1, d1)     # a structure's own tag, where the harness gives it
        if d1[0] in UNDF_TAGS_RUN and S_BIND:
            pu.wr[mekbn.MAR1] = (0, d1[1])
        elif d1[0] == OPAQUE:
            raise S.SStageUnknown('%s on tag %02x: a term whose KL0 tag is not given' % (st.mnemonic(idx), d1[0]))
        pu.wr[mekbn.MDR1] = d1
        pu.wr[mekbn.MDR2] = (ATOM_IMM_TAG, v & 0xffffff)
        pu.tdar = ('S', pu.tgt[TGT_COLUMN(nc['TDPF'])][d1[0] & 63])
        return start
    if form in ('uatom', 'uint', 'uval') and not pu.flags.get('WMODE'):
        raise S.SStageUnknown('%s in read mode: not run (no read-mode sample)' % st.mnemonic(idx))
    if form == 'uval':
        # unify_value_t / unify_local_value_t, write mode
        d1 = wderef(pu, operand(pu, 'x'))
        unb = d1[0] in UNDF_TAGS_RUN
        pu.wr[mekbn.MDR2] = d1
        pu.wr[mekbn.MAR1] = (0, d1[1]) if unb else PU.STALE
        pu.wr[mekbn.MAR2] = heap_top(pu, st.mnemonic(idx))
        pu.tdar = None if d1[0] == OPAQUE else ('S', pu.tgt[TGT_COLUMN(nc['TDPF'])][d1[0] & 63])
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start | UVAL_W_ROW | (0 if unb else UVAL_BOUND_ROW)
    if form in ('vec_n', 'list_rr'):
        # get_vector n / get_list of two new variables, write mode
        d1 = wderef(pu, operand(pu, 'x'))
        if form == 'list_rr':
            d1 = pu.structs.get(d1, d1)
        if form == 'list_rr' and d1[0] == nc['EMO2']:
            # a list already there: its two cells' addresses go to A[B], A[C]
            pu.wr[mekbn.MDR1], pu.wr[mekbn.MAR1] = d1, (0, d1[1])
            pu.wr[mekbn.MAR2] = (0, d1[1])
            pu.wr[mekbn.MDR2] = pu.wr[mekbn.XR] = PU.STALE
            return start
        if d1[0] not in UNDF_TAGS_RUN or not S_BIND:
            raise S.SStageUnknown('%s on tag %02x: only an unbound variable (write mode) is run'
                                  % (st.mnemonic(idx), d1[0]))
        gr = heap_top(pu, st.mnemonic(idx))
        pu.wr[mekbn.MDR1], pu.wr[mekbn.MAR1] = d1, (0, d1[1])
        pu.wr[mekbn.XR] = PU.STALE
        if form == 'vec_n':
            pu.wr[mekbn.MAR2] = (0, d1[1])
            pu.wr[mekbn.MDR2] = (0, (v & 0xffff) + VEC_N_ADD)
        else:
            pu.wr[mekbn.MAR2] = gr if LIST_RR_HEAP else PU.STALE
            pu.wr[mekbn.MDR2] = PU.STALE
        pu.tdar = ('S', pu.tgt[TGT_COLUMN(nc['TDPF'])][d1[0] & 63])
        return start | VEC_W_ROW
    if form in ('uatom', 'uint'):
        # unify atom / unify_integer, write mode
        gr = heap_top(pu, st.mnemonic(idx))
        pu.wr[mekbn.MDR1] = (ATOM_IMM_TAG, v & 0xffffff) if form == 'uatom' else (UINT_TAG, v & 0xffff)
        pu.wr[mekbn.MAR1] = pu.wr[mekbn.MAR2] = gr if UATOM_HEAP else PU.STALE
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start | UATOM_W_ROW
    if form == 'y_env':
        # put_value_p A, Y (thirteenth milestone, FORMS0[0x0a2] below):
        # MDR1 := Y's cell word, [R10 + Y_OFFSET + y], no dereference
        e = pu.r.get(ENV_REG)
        if e is None or PU.is_stale(e):
            raise S.SStageUnknown('%s: no environment register (R%02x)' % (st.mnemonic(idx), ENV_REG))
        cell = (e[1] + Y_OFFSET + pu.ir_field('y')) & M32
        if cell not in pu.mem:
            raise S.SStageUnknown('%s: Y cell %x never written' % (st.mnemonic(idx), cell))
        pu.wr[mekbn.MDR1] = pu.mem[cell] if not PVALP_DEREF else sderef(pu, pu.mem[cell])
        return start
    if form == 'c16':
        c = v & 0xffff
        if C16_SIGNED and c & 0x8000:
            c -= 0x10000
        pu.wr[mekbn.MDR1] = (nc['EMO2'], c & M32)
        return start
    if form == 'alloc':
        head = pu.r.get(0x10 | nc['EMO1'])
        if not isinstance(head, tuple):
            raise S.SStageUnknown('%s: no head register R%02x' % (st.mnemonic(idx), 0x10 | nc['EMO1']))
        pu.wr[mekbn.MAR2] = (0, head[1])
        pu.wr[mekbn.MDR1] = pu.r.get(0x10, PU.STALE) if ALLOC_MDR1 is None else ALLOC_MDR1
        return start
    if form == 'xy_br':
        d1, d2 = sderef(pu, operand(pu, 'x')), sderef(pu, operand(pu, 'y'))
        if not all(d[0] == imm for d in (d1, d2)):
            raise S.SStageUnknown('%s on tags %02x, %02x: the non-integer arm (LESST\'s words)'
                                  ' is read, not run' % (st.mnemonic(idx), d1[0], d2[0]))
        pu.wr[mekbn.MDR1], pu.wr[mekbn.MDR2] = d1, d2
        if BR_PC is not None:
            pu.r[BR_PC_REG] = (0, BR_PC)
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start
    if form == 'xy_imm':
        d1, d2 = sderef(pu, operand(pu, 'x')), sderef(pu, operand(pu, 'y'))
        pu.wr[mekbn.MDR1], pu.wr[mekbn.MDR2] = d1, d2
        ok = all(d[0] & ~1 == imm & ~1 for d in (d1, d2))
        if not ok and all(d[0] & ~1 == imm & ~1 or d[0] in UNDF_TAGS_RUN for d in (d1, d2)):
            # fourth milestone: an unbound variable's cell, the twin's rule
            # (setup 's_odpf3_xy'): start | 4, COND false (INFERENCE as the
            # twin).  1124 / 1134 / ... test the tag for flt 0a and bflt 1a
            # and otherwise take the exception 682c with W16 2
            pu.cond, pu.cond_cycle = not S_COND, 'S'
            return start | 1 << XY_SHIFT
        if not ok:
            raise S.SStageUnknown('%s on tags %02x, %02x: the S stage dereferences (DFF %d);'
                                  ' a KL0 dereference of this word is not modelled' % (
                                      st.mnemonic(idx), d1[0], d2[0], nc['DFF']))
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start
    raise S.SStageUnknown('form %s' % form)


# The S-stage dereference (fourth milestone), a stand-in (OURS, as
# ref/pu's setup.deref): the thesis says the S stage follows reference
# words until the tag is not a reference (printed p.137, DOCUMENTED for
# the S stage, not how the registers hold a variable).  A register's word
# for a variable stays the opaque word (kl0_check.Proj); pu.vars says what
# its chain reaches at the instruction (the model's variable at that
# moment): a bound variable gives the word of its value, an unbound one
# its cell (setup0's x_c16_tag).  Used by the arithmetic forms (add,
# subtract, add / subtract / multiply / divide _constant, multiply,
# divide: xy_imm, x_c8), ODPF 4 (get_integer, as KL1's ODPF 4 entries) and
# ODPF 0 (get_nil, get_list).  Fifth milestone correction: DFF is NOT a
# dereference flag.  Over the 471 decode entries DFF 2 is every entry that
# writes one A register (the puts, get_variable_t, unify_variable_t, the
# built-ins with one output: PATOM, PINT, ADD, NtoSFL, ...), DFF 3 the
# ones that write two (put_variable_t, the *ext / DIVwREM built-ins), DFF 0
# none (get_*, unify_*_p, the calls), DFF 1 ALLOC / CALL / DEALOC and kin
# (MEASURED, sysidat --table all; INFERENCE: DFF names the destinations).
# So which forms dereference is OURS here, not read from DFF.  Not used
# by 'x' / 'y' / 'x_reg' (put_value, get_variable_t).  Injection
# 'sderef_off' (S_DEREF False: the first three milestones' refusal).
S_DEREF = True
S_BIND = True           # injection 'gint_bind_off': the unbound arm refused


# An unbound variable's chain ends at its cell, whose word sderef gives
# for the arithmetic forms (xy_imm, x_c8): (pu.undf_tag, the cell).  The
# forms run such a word on the not-integer arm (UNDF_TAGS_RUN); an opaque
# word (vector, instance, string, ...) is still refused.
UNDF_TAGS_RUN = (GUNDF, LUNDF)


def sderef(pu, w):
    v = pu.vars.get(w) if S_DEREF else None
    if v is not None and v[0] == 'bound':
        return v[1]
    if v is not None and v[0] == 'unbound':
        return (pu.undf_tag, v[1])
    return w


def operand(pu, which):
    r = pu.ir_field(which)
    if r not in pu.an:
        raise S.SStageUnknown('A%02x read, never set' % r)
    return pu.an[r]


def run(pu, cell_tag, value, limit=400):
    """Run one KL0 instruction: decode, S stage, the held words to the end.
    Returns (decode index, start, words)."""
    cls = {0x20: 'pmi', 0x21: 'blt'}[cell_tag]
    idx = sysidat.index(cls, value >> 24)
    pu.ir = (cell_tag, value)
    a = setup0(pu, idx)
    n = pu.run(a, limit)
    return idx, a, n


def counts():
    """The README's counts that no pin covers (they move when ref/pu adds
    word-scoped sets or KL1 forms): word-scoped addresses, nano twins."""
    st = pu_store.stores()
    kl1 = {}
    for n, (i, _, imm) in st.fw.kl1_entries().items():
        f = S.nano(st.fw, i)
        kl1.setdefault(tuple(f[k] for k in NANO_TWIN_FIELDS) + (imm is None,), []).append(n)
    pop = [i for i in range(0x200) if st.idat[i]]
    key = [tuple(sysidat.fields(st.idat[i])[k] for k in NANO_TWIN_FIELDS)
           + ((st.idat[i] >> 35) & 3 == 0,) for i in pop]
    tw = [k for k in key if k in kl1]
    formed = [k for k in tw if any(n in S.FORMS for n in kl1[k])]
    cnst = sysidat.fields(st.idat[0x145])
    same = [i for i in (0x146, 0x148, 0x149) if sysidat.fields(st.idat[i]) == dict(
        cnst, MAF=sysidat.fields(st.idat[i])['MAF'])]
    print('word-scoped image-2 addresses (KL1_SCOPED): %d' % len(kl1_scoped()))
    print('populated KL0 entries %d; with an exact nano twin in KL1 (ACF..EMO1 and the start'
          ' form) %d, of them with a KL1 set-up form %d' % (len(pop), len(tw), len(formed)))
    print('entries with add_constant\'s nano-code but MAF: %s' % ' '.join('%03x' % i for i in same))
    f = mekbn.field
    ops = ('SD1F', 'SD2F', 'AS1F', 'AS2F', 'ALF', 'ADF', 'DSTF', 'CNDF', 'TGIF', 'CCF', 'MCF')
    for name, img in (('syspsi', st.psi), ('image 2', st.kl1_wcs[:SHARED_LO])):
        d = [a for a, x in enumerate(img) if x >> 63 & 1]
        live = [a for a in d if any(f(img[a], k) for k in ops)]
        print('DBGF words, %s: %d, with a data-path field set %d: %s' % (
            name, len(d), len(live), ' '.join('%04x' % a for a in live)))
    for what, lo, hi, off in TWIN_RANGES:
        print('%s %04x-%04x against image 2 %04x-: %s' % (what, lo, hi, lo + off,
                                                          twin_compare(st, lo, hi, off)))


# The KL0 routines whose words take their image-2 twins' readings (KL0_WORDS)
TWIN_RANGES = (('multiply', 0x1400, 0x1428, 0x10c0), ('divide', 0x1485, 0x14a4, 0x1098))


def twin_compare(st, lo, hi, off):
    """Counts of syspsi words lo..hi against image 2's lo + off ..: equal,
    differing only in the page-relative address bits 9..0, in at most 4
    other bits, more."""
    import collections
    c = collections.Counter()
    for a in range(lo, hi + 1):
        x, y = st.psi[a], st.kl1_wcs[a + off]
        if not x and not y:
            continue
        c['equal' if x == y else 'page bits' if x >> 10 == y >> 10 else
          '<= 4 bits' if bin(x ^ y).count('1') <= 4 else 'more'] += 1
    return ', '.join('%s %d' % (k, c[k]) for k in ('equal', 'page bits', '<= 4 bits', 'more'))


if __name__ == '__main__':
    if sys.argv[1:] == ['--counts']:
        counts()
