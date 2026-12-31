#!/usr/bin/env python3
"""A microcode-level simulator of the PIM/m / PSI-III PU's E stage that
executes ICOT's held KL1 microprogram (rungs U1/U2 of
docs/pu_microcode_plan.md).

The microinstructions are image 2 of PMPSI.DIR/pimm.MEkbn, read from
docs/nonlocal/psdpim.tar.Z through asm/mekbn.py (third-party binary: it
is never copied into the repository, and neither is any dump of it).
Field positions are asm/mekbn.py's FIELDS (Nakashima Fig. 3-25); field
VALUES are the measured readings of docs/pseudo_pimm_microcode.md
sections 8-21, plus the rules in RULES below, each labelled.

What runs here is HELD: every microinstruction executed is the held
word at that microaddress, decoded generically; there is no Python per
KL1-B instruction in the E stage.  What is stood in is hardware the
microprogram does not give:

  - the D/A/R/S stages, which the decode entry's nano-code drives
    (setup.py, OURS per operand form, one nano-code rule INFERRED);
  - the condition multiplexer behind CNDF (COND_RULES, INFERRED each);
  - memory (a dict of 40-bit cells, OURS).

Anything met on an executed path whose meaning is not modelled raises
Unmodelled with the microaddress: "fail loud".

Values are (tag, value) with an 8-bit tag and a 32-bit value.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import mekbn  # noqa: E402
from mekbn import bit, flow  # noqa: E402
import pu_store  # noqa: E402
import pu_sysinit  # noqa: E402

# The per-word decode cache (docs/pu_fast_plan.md F4, the profile,
# 2026-12-08).  A field of a microword is a pure function of the 64-bit
# word, so each (word, field) is extracted once.  Keyed by the word's
# VALUE, never by its address: a harness or an injection may lay or
# change control-store words (synth_check writes img[upc] and restores
# it), and a changed word is a new key.  Nothing else is cached: no RULES,
# no *_WORDS set, no machine state (injections flip those at run time).
_FIELD_CACHE = {}
_TGT_CACHE = {}
_mekbn_field = mekbn.field


def field(x, name):
    """mekbn.field(x, name), memoised per word (the decode cache)."""
    d = _FIELD_CACHE.get(x)
    if d is None:
        d = _FIELD_CACHE[x] = {}
    v = d.get(name)
    if v is None:
        v = d[name] = _mekbn_field(x, name)
    return v


def _int_pair(v):
    return type(v) is tuple and len(v) == 2 and type(v[0]) is int and type(v[1]) is int


def changed_cells(new, old):
    """The keys, sorted, whose value differs between two {key: value}
    dicts (.get on both: a key in one only, or with a different value),
    exactly as `[a for a in sorted(set(new) | set(old)) if new.get(a) !=
    old.get(a)]` but at C speed: the items' symmetric difference is a
    superset of those keys (two unequal values are two distinct items),
    and each candidate is then tested with the same != (F4's written-cells
    compare, 2026-12-08).  An unhashable value falls back to the scan."""
    try:
        cand = {a for a, _ in new.items() ^ old.items()}
    except TypeError:
        cand = set(new) | set(old)
    return sorted(a for a in cand if new.get(a) != old.get(a))

M32 = 0xffffffff
# kbn.TAGS values used by name below (asm/kbn.py, from the PIMOS inspector)
INT, ATOM, LIST, REF, UNDF, VECT0 = 0x00, 0x02, 0x04, 0x06, 0x08, 0x10
VECT0x = 0x11

# Work-register numbering of SD1F / ADF / AS1F (mekbn: MEASURED).
XR, MDR1, MDR2, MAR1, MAR2 = 1, 4, 5, 6, 7
WNAME = {XR: 'XR', MDR1: 'MDR1', MDR2: 'MDR2', MAR1: 'MAR1', MAR2: 'MAR2'}


class Unmodelled(Exception):
    """A field value, table or path the simulator does not model."""

    def __init__(self, upc, what):
        Exception.__init__(self, '%04x: %s' % (upc, what))
        self.upc, self.what = upc, what


class Trap(Unmodelled):
    """Control reached the illegal / unimplemented-instruction trap 6c21
    (upper syspsi, resident under the KL1 image; 244 image-2 call sites;
    CORROBORATED, docs/pu_microcode_inference.md section 7 item 4).  A
    trap is an outcome, not a gap in the model."""


TRAP_ILLEGAL = 0x6c21
# rassy's ccf/2 table (RULES['ccf_rassy'], HELD-SOURCE): CCF -> (kind,
# MAR, MDR, step) for the memory operations modelled; the other names
# raise where a strobe bit is set.
CCF_RASSY = {0x08: ('read', 6, 4, False), 0x09: ('read', 7, 4, False),
             0x0a: ('read', 6, 5, False), 0x0b: ('read', 7, 5, False),
             0x0c: ('read', 6, 4, True), 0x0d: ('read', 7, 5, True),
             0x10: ('write', 6, 4, False), 0x11: ('write', 7, 4, False),
             0x12: ('write', 6, 5, False), 0x13: ('write', 7, 5, False),
             0x14: ('write', 6, 4, True), 0x15: ('write', 7, 5, True),
             0x16: ('write', 6, 4, True), 0x17: ('write', 7, 5, True),    # 16, 17 write_stack
             # 0f 'cancel': no memory operation (INFERRED: the name only;
             # executed at 3494, read_variable's end, where the bit reading's
             # read ++ mar2 mdr2 is not used either way: NOT discriminated)
             0x0f: ("cancel", 7, 5, False),
             # 04 'wait': no memory operation, nothing changed (INFERRED: the
             # name; this simulator has no memory latency to wait out).
             # 7 words of image 2 (201f, 202f, 215f, 2167, 408b, 4667, 466a);
             # executed at 202f (start: R10 := MDR1 after 202d's pop, 3349).
             # Injection 'ccf_wait_raise' (u3_goals.py): STOP at 202f.
             0x04: ('wait', 6, 4, False)}
CCF_NAMES = {0x04: 'wait', 0x05: 'undo', 0x06: 'reset_TRB', 0x07: 'read_TRB_top mdr1',
             0x0e: 'set_misc_command mdr1', 0x18: 'unify_write mar1 mdr1',
             0x19: 'unify_write mar2 mdr1', 0x1a: 'unify_write mar1 mdr2',
             0x1b: 'unify_write mar2 mdr2', 0x1c: 'write_byte mar1 mdr1',
             0x1d: 'exec_misc_read mar2 mdr2', 0x1e: 'write_hword mar1 mdr1',
             0x1f: 'exec_misc_write mar2 mdr2'}
# F4 twenty-fourth milestone: rassy's set_misc_command mdr1 (CCF 0e) and
# exec_misc_write mar2 mdr2 (CCF 1f) at MISC_NOP_WORDS change no memory
# cell and no register (INFERENCE, word-scoped, empty unless a harness
# fills it: f4_count 'nm_misc').  These are the misc channel family_d.md
# names (the 6c7d trap dump to the console processor, the 0367-036c loop;
# "the device side is not established").  new_module's 1edc-1ede issue
# one command per step of 4 (1edd's with_constant EM2 4) for
# (length + 2) >> 2 steps (1edb) over the module's code.  The command is
# PRINTED (2026-12-29): TR-709 Table 1 (PDF p. 24) names CCF 0e
# set_misc_command (the code into MCR) and 1f execute_misc_write; 1edc's
# MDR1 is 1eda's EM1, 02 (observed {INT, 2} at 1edc in f4_count's boot),
# and Table 2 (PDF p. 25) row 00010 under exec_misc_write is clear_D_Cache:
# "invalidate data of DCM according to data of address bus, if the data of
# the block is renewed, the data is written back to main memory" (PDF
# p. 17).  So new_module writes the D-cache lines holding the new code back
# to main memory, for the I-cache to refill from (not an I-cache purge,
# the earlier guess).  ref/pu has no cache, so the reading "no memory cell
# and no register changes" is exact here, not INFERENCE; only a cache model
# (F5's CU) sees the command.  The rival (mekbn's strobe reading, a read /
# write of [MAR2++] each step) is excluded by the printed command, not by
# a run: only 'off_nm_misc' (the held words stop at 1edc) is caught.
# F5 clear_D_Cache (2026-12-29): the F5 CU models it (bsv/PimKl1Cu.bsv
# QExecMiscW; the Bluespec PU sends 1edc's MDR1 and 1edd / 1ede's MAR2 to
# the CU at these words; ref/pu/readme/f5_cu.md "clear_D_Cache").
MISC_NOP_WORDS = set()
# F4 thirty-third milestone: CCF 1b, rassy's 'unify_write mar2 mdr2', at
# these words is a plain write of MDR2 at MAR2 (both as loaded by the words
# before), the Extended Control Register cells 08-3c (the only cells its 20
# words name).  INFERENCE, word-scoped, empty unless a harness fills it
# (f4_count 'timer_ecr')
ECR_WRITE_WORDS = set()
# F4 thirty-third milestone: address 3a on the MAR1 port is main memory, on
# the MAR2 port the ECR cell.  system_timer's 2152 loads MAR1 and 2155 MAR2
# with the one immediate 3a: X1 (the upper 16 bits, PIMOS manual) comes from
# the first, X2 from the second; when cell 10's bit 11 is set (the timer
# passed 0), 2157-2158 write the first back one more, as a software count
# of the passes, while CCF 1b writes ECR cells on MAR2 alone.  INFERENCE,
# word-scoped, empty unless a harness fills it (f4_count 'timer_high'): the
# words' [3a] is the cell TIMER_HIGH, an address outside the 32-bit space
TIMER_HIGH_WORDS = set()
TIMER_HIGH = 0x10000003a
SPECIAL_EM = 0x7fff     # S9: JMPF 1 with EM = 7fff, a special form (INFERRED, open)
TGT_KL1 = 0x5300        # sysinit's KL1 tag table, 64 tags x 8 columns
# set-up EM1 -> column by the ALU's AS1 input (the old rule): since U2's
# seventh session every EM1 30-3f is CASE_TAG_SETUP below (3a -> column 2,
# VERIFIED at 2d3e, is one of them); this table is kept for injections.
TGT_COLUMN = {}
# U2, 2026-11-27, seventh session: CNDF 7 with EM1 30-3f is rassy's
# 'case_tag_setup mdrN k' (HELD-SOURCE: cndf_others/5 keys 30-3f, pool
# slots 0106-0115, in the order mdr1 0, mdr2 0, mdr1 1, .. mdr2 7: EM1 even
# names MDR1, odd MDR2, k = (EM1 - 30) >> 1).  TDAR := the TGT byte (KL1
# table 5300) of that MDR's tag, as it stood before the word, from column
# 7 - k (INFERRED: 3a = mdr1 5 is column 2, VERIFIED at 2d3e, and
# setup.S_TDAR's 7 - TDPF).  MEASURED (scratch census, image 2, 165
# words; CCF bits 59..58 against the parity): mdr1 words 00 8, 01 69,
# 10 4, 11 22; mdr2 words 00 7, 01 0, 10 49, 11 6 (a correlation, not
# a proof of the parity: the rule does not lean on it).  Shapes met:
# 0c0c (mdr2 7, column 0 on a REFo: 0e38; REFx 0e3b; LISTx, LISTo and
# the others 0e39, 0e3a, 0e3c, all calls of the trap 6c21: the routine is
# called only for a REF); 0e38 (mdr2 2, column 5: 20 rows 0e60-0e73 for
# bytes 0..19, UNDF 18 -> 0e72); 0c0d (mdr1 1, column 6) and 0840 (mdr2
# 0, column 7).  Admitted in any word whose EM1 is free of the jump
# operand (JMPF 0, 3, 4, 6, 7, 8, a, b, e: all met in the census);
# JMPF 1 / 5 / 9 / d words raise.  Injection 'cts_as1' (CTS_SOURCE
# 'as1'): the tag taken from the ALU's AS1 input, as the old 3a rule did
# (0c0c's AS1 is MAR1).
CASE_TAG_SETUP = True
CTS_SOURCE = 'mdr'
CTS_MDR = {0: MDR1, 1: MDR2}            # EM1 parity -> register (injection 'cts_mdr_swapped')
CTS_COLUMN = lambda k: 7 - k            # noqa: E731 (injection 'cts_col_k')
# The dereference multiway set-up (thesis printed p.133, section 3.3.4.1,
# DOCUMENTED: "the tag of the AS1 bus is ref, equal to an immediate the
# microinstruction gives, or other: a 2-bit code into TDAR bits 3-2"; for
# KL1 a four-way form that also tells the MRB of a ref).  CNDF 7 with
# these EM1 values sets TDAR := code << 2 from the AS1 input's tag;
# 'case_branch' then ORs it into the base.  INFERRED (U2, 2026-11-27),
# decided at 34a1 (read_variable; the oracle wants row 3494, x := the
# element, for an atom).  Evidence that 2d is not a TGT column: the two
# bases 3490 (34a2, after 2d) and 3492 (343a, after 2f) interleave 2-word
# rows in 3490-349f, and no column of 5300 sends ATOMo to 3494 without
# sending some tag to a zero word or a row's second word (column 0:
# LISTx -> 3491, REFx -> 3493); the other 2d site (41b6 -> 41b0) has
# 4-word rows at 41b0/41b4/41b8/41bc.  The codes, read from the rows of
# 3490-349f (EXECUTED: only 'other'):
#   1 other           3494: x := the element (MAR1), R02 + 1 (MCF 20)
#   0 tag == EM2      3490 (EM2 1e at 34a1: VECTo; 3490 stamps VECTx and
#                     tests for VDESC) -- read, not run: raises
#   2 REFo (MRB off)  3498: the cell pointed to goes on the R19 list,
#                     then the 3440 table.  EXECUTED since U3e's
#                     thirteenth step (2026-12-02, u3e_ipl 349
#                     read_variable on {REFo, an unbound variable}):
#                     3498-3499 put the cell on R19 and link it, the
#                     3440 table's unbound row 3452 / 3458 undoes both
#                     (R19 := XR, the cell rewritten as it was) and takes
#                     x := {REFo, cell} (DEREF_RUN 'refo', INFERENCE as
#                     the row order is; injection 'deref_refo_off')
#   3 REFx (MRB on)   349c: follow without freeing, the 3460 table.
#                     EXECUTED since U3e's eighteenth step (2026-12-04,
#                     u3e_ipl 940 / 941 read_variable on an element
#                     {REFx, an unbound variable}): 349c-349d, 3472 x :=
#                     {REFx, the variable} (W1d), 3473 end: pimm.py's
#                     value (DEREF_RUN 'refx', INFERENCE as the row order
#                     is; injection 'deref_refx_off')
DEREF_SETUP = {0x2d: 4}         # EM1 -> ways; 2f (343a, read_atom..), 2a, 2b read, not run
DEREF_CODE = {'imm': 0, 'other': 1, 'refo': 2, 'refx': 3}   # an injection swaps these
DEREF_SHIFT = 2                 # TDAR bits 3-2 (thesis p.133); an injection moves it
DEREF_RUN = {'other', 'refo', 'refx'}   # the codes run; the others raise (injection 'deref_refo_off')
DEREF_TGT_COLUMN = None         # injection only: read the set-up as this TGT column
# F4 seventh milestone (2026-12-09): the 'imm' row (code 0) run at these
# words only (empty here; ref/pu/f4_count.py fills it, inert elsewhere):
# 34a1 (read_variable on an element whose tag is EM2's, VECTo: boot0
# instruction 370, 3490's VECTx stamp).  INFERENCE as the other rows (the
# row order); injection f4_count 'off_rv_imm_row'.
DEREF_IMM_WORDS = set()
# F3 family (G) (2026-12-06, ref/pu/synth_data.py): words whose CNDF 7 EM1
# (upc -> EM1) is the dereference set-up above although the word is not
# JMPF 0 (3439, read_atom's 'end ?' word, EM1 2f, before 343a's case
# branch), every row run there.  INFERENCE, word-scoped; empty here,
# filled by synth_data.apply_famg() only.
DEREF_SETUP_WORDS = {}
# CNDF 7 EM1 values that are conditions whose meaning is UNKNOWN: COND
# becomes POISON, which raises if a later word tests it.  28: 24 of its
# 54 words carry a conditional JMPF a/e (a condition, not a set-up); the
# only other word with a branch two words on (572c -> 572e) has a JMPF b
# there, not a case_branch; at 34a0 nothing tests it before read_variable
# ends.  Contributes nothing on the executed path: NOT discriminated.
COND_UNKNOWN = {0x28}
# CNDF 7 with these EM1 values: COND := a hardware flag (U2, 2026-11-27,
# fifth session; INFERRED).  Thesis printed p.144 (psi_microword.md 3):
# CNDF is the branch condition, "rare conditions selected by EM1"
# (DOCUMENTED that CNDF 7's EM1 selects a condition).  The numbering is
# rassy's condition constants in the order the class holds them
# (asm/ptfdump.py pimmutil rassy: 'cond alf_zero' .. 'cond ovf_trap',
# 40 names, then case_gc_setup / case_tag_setup), read as EM1 = the
# position: three independent checks fit it.  Position 9 is over_flow
# and 10 less, where EM1 09 (overflow) and 0a (lt) were found apart from
# rassy (pu_smt, inference doc 6.3 items 4-5); and positions 21-31
# (exsw00 .. COL) carry the very numbers rassy's own flag set/reset
# tables give the same flags (--pairs: set_exsw00 21 .. set_slit_check
# 25 .. set_COL 31, the same for reset_).  So 19 (= 25) is slit_check,
# 21 (= 33, inside the list but outside the 21-31 run) interrupt_all.
# Slit check: "asynchronous events (GC request, packet arrival, signals
# from other PEs) are latched in flag registers and polled once per
# reduction through one summary flag ... called slit-checking" (PIM/p,
# literature_gaps.md [P1] pp. 16, 19, s.5.4; PIM/m's own is TR-715 3.3,
# docs/multi_pe.md: "decoded at a slit of reductions").  execute ends a
# reduction: 4cc0 forms it, 4cc1 branches on it, 4cc2 forms
# interrupt_all, 4cc3 ends unless it holds.  The flags' values are the
# harness's (OURS, PU.flags; an unset flag raises): a single PE with no
# event pending, so both are false.  Which flag is which is NOT
# discriminated on the path run (both false).
# rassy's own decoder confirms the numbering (sixth session, HELD-SOURCE,
# no longer by position): cndf/7's arm 7 hands off to cndf_others/5
# (@3321), a hash switch on EM1 (op cd00 mask 7f, 64 keys, 0..3f); key k's
# arm takes the pool constant at slot 00dc + k for k = 00..27 (the 40
# 'cond' names: 00 alf_zero, 09 over_flow, 0a less, 19 slit_check, 1e
# MRP, 1f COL, 21 interrupt_all), keys 28 / 29 build 'cond tag0', 2c-2f
# '3_way_set_up' / '4_way_set_up' (2e / 2f with '/'), 2a / 2b
# case_gc_setup mdr1 / mdr2 (slots 0104 / 0105), and 30-3f slots
# 0106-0115: case_tag_setup mdr1 0, mdr2 0, .. mdr1 7, mdr2 7 (so 3a is
# case_tag_setup mdr1 5, the column-2 set-up VERIFIED at 2d3e: column
# 7 - k, as setup.S_TDAR; and 3f is case_tag_setup mdr2 7).  Pool slots
# are resolved from each arm's relative 'pmi 49' operand
# (scratch cndo.py; asm/ptfdump.py pimmutil rassy --list).
FLAG_CONDS = {0x19: 'slit_check', 0x21: 'interrupt_all'}
# U2, 2026-11-27, sixth session: EM1 1e and 1f are positions 30 and 31 of
# the same rassy list, 'cond MRP' and 'cond COL' (and rassy's flag
# tables number set_MRP / reset_MRP 30 and set_COL / reset_COL 31, the
# 21-31 run above).  The thesis (printed p.138, Fig. 3-23,
# psi_microword.md 3b, DOCUMENTED) has the S stage's dereference report
# two such bits to the E stage: whether every MRB in the chain was off,
# and whether the first two pointers' MRBs were off (the data can be
# collected).  So 1e / 1f are the S stage's chain reports, formed into
# COND like the other flags.  INFERRED (the name HELD-SOURCE, rassy's key; that they
# are the Fig. 3-23 reports).  Their values are the S stage's
# (setup.py S_REPORTS, OURS): for an operand held directly, no pointer
# followed, COL is false (nothing to collect); MRP is not given (raises).
# Executed at 2440 (switch_on_non_list on nil: CNDF 7 EM1 1f, tested by
# 2461's JMPF e).  U3e eleventh step (2026-12-01): MRP is the complement
# of the first report (some MRB on), setup.MRP_SOME_ON (INFERENCE).
FLAG_CONDS.update({0x1e: 'MRP', 0x1f: 'COL'})
# U2, 2026-11-27, seventh session: EM1 10-12 are 'cond sw00' .. 'sw02'
# (positions 16-18 of the same list, HELD-SOURCE), software switches the
# microprogram itself sets and resets with MCF (MCF_FLAG_OPS below).
# Executed at 0864 (get_value: the unifier's binding of an unbound
# variable to an atomic value forms sw01; 09d0 ends when it is clear and
# otherwise 09d1 writes the value again with its MRB on).  sw01 is set by
# the dereference rows that follow a REF with its MRB on (0e3b, 0e61,
# 0e63: MCF 0c) and reset where the first pointer is a REFo (0e75: MCF
# 04): the variable was reached through a shared pointer.  INFERRED (the
# reading of what sw01 records); the names HELD-SOURCE.
FLAG_CONDS.update({0x10: 'sw00', 0x11: 'sw01', 0x12: 'sw02'})
# U3 second session (2026-11-27): EM1 1a is 'cond PMPF' (position 26 of
# the same list, HELD-SOURCE), a flag the firmware sets and resets itself
# (MCF_SUB_FLAGS: the entry vector's 2021 / 2022).  The name: PMP is the
# held parameter file's "Pseudo Multi-PSI" (PIMM.PARAM 'pmp_ncas', "PMP
# Network Comm. Area Size"), so PMPF reads as the Pseudo-Multi-PSI flag:
# INFERENCE.  Fits the boot's two arms at 209f-20a7: set, crr (R15) is
# read from the cell 10 + start's operand a (20a1-20a3), tested against 17
# at 20a4-20a5 (not run), a per-PE reduction limit like the Pseudo PIM/m CSP's
# "Reduction Limit" (pimmcsp next_candidate, PRINTED string); reset, crr
# is 17 (20a6-20a7).  The CSP prints "$GO/PIMos <Start Address> ... = 2000
# (Multi-PSI)" (pimmcsp csp_help_command, PRINTED): the cold start 2000,
# whose path resets PMPF at 2014.  Executed at 209f (formed) and 20a1
# (tested), and in proceed's 217c / 12e3 only under injections.
FLAG_CONDS[0x1a] = 'PMPF'
# CNDF 7 EM1 00-08: 'cond alf_zero' .. 'alf_less_zero' (positions 0-8,
# HELD-SOURCE), the ALU flags latched by MCF set_alf (MCF_NAMED 01).  The
# meaning of each latched flag against the ALU's inputs is not decided:
# COND := POISON (raises if tested), as COND_UNKNOWN.  Formed at 0841
# (EM1 05, alf_equal, in a JMPF 3 word) on 0802's latch; 0864 forms a new
# COND before anything tests it: NOT discriminated.
# U2 eighth session: alf_zero is formed from the latch (alf_cond below):
# the result was 0.  Executed at proceed's 216e (alf_zero on 216d's
# R15 - 1), tested by 216f (crr exhausted: to 217a).  Injections
# 'alf_poison' (POISON again), 'alf_zero_false'.  alf_sign and alf_equal
# stay POISON: alf_cond has their readings, but nothing run tests them
# (0841's alf_equal is overwritten at 0864).
ALF_LATCHED = ('alf_zero',)
GSET_SHIFT_WORDS = {0x4d3d}   # RULES['alu_gset']: where shift_left is modelled
# U3d second step (2026-11-28): 4c28 too, the goal switch's test of the
# slit-check cause register (4c27 XR := W1f; 4c28 W1f shift_left YR, CNDF 3
# the sign, JMPF c): W1f is 0 from the boot (20a8) on the path run, so every
# shift reading gives 0 and 4c28 goes to 4c2d: NOT discriminated (recorded).
GSET_SHIFT_WORDS.add(0x4c28)
# And 219c, proceed's run-out arm (217d's call 219b): 219b XR := 1, 219c
# MAR1 := XR shift_left EM (4): the address 10 that 219e reads, in area
# 5's 'Extended Control Registers (constant area)' (PIMM.PARAM, PRINTED),
# a cell no held source gives: the 'crr_proceed' run stops at 219e's test
# of it.  Discriminated only as an address (u3_goals 'crr_proceed' pins
# 'cell 10'); injection 'gset_219c_off' (219c raising again): STOP 219c.
GSET_SHIFT_WORDS.add(0x219c)
# U3d third step (2026-11-28): 2093, start's GSET set-up (208e-2098): 2092 w2 := XR -
# MDR2 forms 20 - [b7] on the latch, 2093 R03 := XR shift_left YR, the
# entry count the clear loop 2095-2098 counts down (lc).  INFERENCE (as
# 4d3d).  Executed in u3_goals.py's boot; injection 'gset_2093_off'.
GSET_SHIFT_WORDS.add(0x2093)
# U3e fourth step (2026-11-30): string's 3ae3 (z := 1 shift_left the
# descriptor's size code, the element size in bits) and 3ae7 (XR := the
# word count shift_left YR, the elements per word's log2, before 3ae8's
# length := XR - the unused count).  INFERENCE (as 4d3d); discriminated
# by pimm.py's values in u3e_ipl instruction 43 (A3 = {INT, 8}, A2 =
# {INT, 11}: descriptor {25, 0b000003}).  Injection 'string_shl_off'
# (both raise again: STOP 43 at 3ae3).
GSET_SHIFT_WORDS.update({0x3ae3, 0x3ae7})
# U3e sixth step (2026-12-01): display_console's 0ed5 (MDR2 := the word count
# shift_left YR, in the length subroutine 0ecf-0ed6 that 0ec2 / 0ec6 call,
# before 0ed6's length := MDR2 - the unused count), 3ae7's operation in the
# same routine shape.  INFERENCE (as 4d3d); discriminated in u3e_ipl
# instruction 56: MDR2 = {INTo, 11}, the length pimm.py's string() gives for
# the descriptor {25, 0b000003} (instruction 54's string computes the same
# 11).  Injection 'dc_shl_off' (u3e_ipl.py: STOP 56 at 0ed5).
GSET_SHIFT_WORDS.add(0x0ed5)
# U3e sixth step (2026-12-01): b_shift_left's 2983 (z := {INTo, MDR1
# shift_left MDR2}, the built-in's result).  INFERENCE (as 4d3d);
# discriminated by pimm.py's result in u3e_ipl instruction 79.  Injection
# 'bsl_shl_off' (STOP 79 at 2983).
GSET_SHIFT_WORDS.add(0x2983)
# U3e eighth step (2026-12-01): new_vector's allocation 1ee8 (1e80 XR :=
# W1f, the slit-check cause register; 1ee8 W1f shift_left YR := R0d, CNDF
# 3 the sign, 1ee9's JMPF a to 1f19 on it), 4c28's test of W1f in the same
# shape.  INFERENCE (as 4c28); W1f is 0 from the boot on the path run, so
# every shift reading gives 0 and 1ee9 falls through: NOT discriminated.
# Injection 'nv_shl_off' (u3e_ipl.py).
# And 1ef7, in the page loop's subroutine 1ef4-1ef8 (1ef6 XR := W1f, YR :=
# 400; 1ef7 W1f shift_left YR, CNDF 3; 1ef8's conditional return): the same
# test, the same reading; W1f 0, NOT discriminated.  Injection 'nv_shl_off'
# turns both off.
GSET_SHIFT_WORDS.update({0x1ee8, 0x1ef7})
# U3e twelfth step (2026-12-01): get_value's merger arm, 3c44-3c46 (the
# input cell {MGHOK, R} read at 3c42, R + 2 at 3c43).  rassy (the held
# pimmutil##rassy basic_mode/4, run on these words under psi/kl0.py with a
# hex printer standing in for convert_to_hex_atom/2, OURS runner) prints
# 3c44 sc1f 'istr' (SC1F e, EM1 22: rassy's special register 34, the
# interrupt status register, 16 bits in the CSP's pimmcsp##pe_registers),
# no destination; 3c45 sd1f xr from sc1f 'dr'; 3c46 'xr shift_left 10'
# (AS1F 3 / AS2F 1: XR with the constant EM1 = 10h, as alu_pair reads
# it; the word's 'YR <- cfpp' is 3c47's operand), cond(sign).  So 3c46 is
# XR << 16, the sign its bit 15: with XR the 16-bit istr (DR_WORDS
# below), COND := istr's top bit.  The shift as 4d3d's (INFERENCE, the
# name HELD-SOURCE); the amount and source HELD-SOURCE (rassy's form).
# 3c47's JMPF a takes 3c49 on it (3c49 -> 3c57 .. 3c5a jump 0350, the arm
# 3c48 also takes when 3c47's cond slit_check holds): istr 0 (the
# harness's, u3_goals.SREG_OURS, OURS) gives COND false and the run goes
# on at 3c48 / 3cff.  Discriminated only by injection ('istr_bit15':
# istr 8000 turns the path to 3c49, STOP 339 at 3c57, the next shift_left;
# 'mg_shl_off': STOP 339 at 3c46).  The shift amount (16 against any other
# with XR = 0) is NOT discriminated by the pinned run.
GSET_SHIFT_WORDS.add(0x3c46)
# The merger-replacement step (2026-12-01): 3c4c, the same 'xr shift_left
# 10' on the DR read at 3e40 (a REFx to the input cell: 3e35-3e40 make a
# new input cell, then join the direct arm here).  Run by the probes
# 'strmx*' (ref/pu/u3e_merger.py); amount NOT discriminated (istr 0).
GSET_SHIFT_WORDS.add(0x3c4c)
# U3e fourteenth step (2026-12-03): 3c57, the slit/istr arm's first word
# (3c52 / 3c49 call it when 3c4d's / 3c47's cond slit_check holds, which
# 4d25's set_slit_check makes true after a goal enqueue): the same ALU
# fields as 3c4c and 3c46 (AS1F 3, AS2F 1, ALF 3, EM2 c, CNDF 3, EM1 10:
# 'xr shift_left 10' in rassy's form, XR the istr 3c45 read), INFERENCE
# by the identical encoding (rassy not re-run on this word).  Run by the
# merger probes past 4d25 (u3e_merger.py vect2 ...); istr 0 (OURS), the
# amount NOT discriminated.  Injection 'shl_3c57_off' (u3e_merger.py).
GSET_SHIFT_WORDS.add(0x3c57)
# And 3c5c, the arm's cause test: 3c5b XR := W1f (the slit-check cause
# register, as 1e80 reads it), YR := the immediate 3c5b's SC2F 8 builds;
# 3c5c XR shift_left YR (AS1F 1, AS2F 1, ALF 3, EM2 c), no destination,
# the flags for 3c5d's CNDF 7 test: the shape of 1ee8 / 1ef7 (W1f shift_left
# YR, the sign tested).  INFERENCE (as those); W1f 0 on the probes' path
# (the boot's), so every shift reading gives 0: NOT discriminated.  The
# same injection 'shl_3c57_off' turns it off.
GSET_SHIFT_WORDS.add(0x3c5c)
# U3e sixteenth step (2026-12-03): the hash instruction's string arm,
# 26f1 YR := MDR1 shift_left 1 (rassy 'yr, mdr1, 1, shift_left', AS2F
# the EM immediate 1; MDR1 the string's last word, read at 26f0).  The
# arm 26e9-26f6 is, term by term in rassy's names, h := the descriptor's
# low 24 bits (26ea), + a + a >> 16 (26ed, shift_right_32m 10) + a >> 24
# (26ef) with a the first word, + b << 1 (26f1) + b >> 15 (26f3,
# shift_right_32m 11) + b >> 23 (26f5, shift_right_32m 9) with b the last
# word, into A[y] (26f6).  INFERENCE (as 4d3d; the name HELD-SOURCE).
# Discriminated: u3e_ipl instruction 417 and check_hash.py's strings (a
# last word with bits set: any other shift gives another code than
# pimm.py's).  Injection 'hash_shl_off' (u3e_ipl.py: STOP 417 at 26f1).
GSET_SHIFT_WORDS.add(0x26f1)
# U3e twentieth step (2026-12-05): the multiply subroutine 1d92-1da9
# (MULTIWAY_JR_WORDS): 1d9d MAR1, W16 := MDR1 shift_left 4 (AS1F 2 / AS2F
# 0: mdr1 with the EM1 constant 4, rassy's with_constant), 1da0 W16 :=
# MDR1 shift_left 4 (the next pass's 16m), 1da2 MAR2 := MDR1 shift_left
# MDR2 (MDR2 = 3 from 1da1's S1 EM3 immediate: 8m), and 1da5 MDR1 :=
# MDR1 shift_left 2 (the overflow check's digit count x 4).  INFERENCE
# (as 4d3d; the name HELD-SOURCE); discriminated by the product, u3e_ipl
# 1131 (VPIM's formula, which pimm.py computes too).  Injection
# 'mul_shl_off' (u3e_ipl.py: STOP 1131 at 1d9d).
MUL_SHIFT_WORDS = {0x1d9d, 0x1da0, 0x1da2, 0x1da5}
GSET_SHIFT_WORDS.update(MUL_SHIFT_WORDS)
# F3 family (A) (2026-12-05, SYNTHETIC: ref/pu/synth_check.py; this
# agent's words only, NOT 4cc5 or any word on the 1150 path): the guard
# shift_left's 3af2 (z := {INTo, MDR1 shift_left MDR2}), b_shift_left's
# 2983 word exactly.  INFERENCE (as 2983); discriminated by the built-in's
# contract (VPIM klb_guard_blt_arith.psl.c 475-497: A1 shifted left A2
# places, A2 in 0..31) on synth_check's counts 0, 1, 4, 31.  Injection
# 'synth_shl_3af2_off' (STOP 3af2, ALU operation shift_left).
FAMA_SHIFT_WORDS = {0x3af2}
GSET_SHIFT_WORDS.update(FAMA_SHIFT_WORDS)
# F3 family (C) continued (2026-12-05): execute's slit-event arm, entered by
# 4cc1's JMPF b (a call, RULES['jmpf_b_call']) when 4cc0's slit_check holds
# (1142's enqueue_goal_with_priority set it, 4d25).  4cc1 XR := W1f (pstr);
# 4cc5 'xr shift_left d' and 4cc6 'xr shift_left a' (AS1F 3 / AS2F 1, ALF
# 3, EM2 c, CNDF 3: XR with the EM1 constant, the form rassy printed for
# 3c46, 'xr shift_left 10', as1f_and_as2f/6, RULES['alu_sources'] 'rassy';
# EM1 d / a here, so the sign is pstr bit 18 / bit 21; the YR load in the
# same words, R0d / W0d, is not an ALU input), and 4c18 the same 'xr
# shift_left d' on W1f again (4c11 XR := W(EM1 1f)) after the event's
# requeue.  The name HELD-SOURCE (rassy), the operation INFERENCE (as
# 4d3d).  4ccc's YR := opda (SC2F a, (EM2 & f) << 4 | EM1 & f = df ror 16 =
# df0000) and 4cd1's XR and YR test the other event bits, bits 21 and 18
# apart: pstr 10000 (bit 16, 1142's high-priority event) gives both shifts'
# signs clear and a non-zero and, so 4cd2's conditional return is not
# taken and the arm requeues the goal (4cd3 -> 4cf4 -> 4cd4 -> 4c11 -> 4c18
# -> 4c12 -> 4c25 -> 4c13-4c15).  Discriminated: the shift amounts only as
# far as bit 16 is not moved to the sign (any amount but 15 gives the same
# run); the injections 'slit_bit18' / 'slit_bit21' (u3e_ipl.py, pstr bits
# poked) take the other arms.  Injection 'slit_shl_off' (all three
# raise again: STOP 1150 at 4cc5).
SLIT_SHIFT_WORDS = {0x4cc5, 0x4cc6, 0x4c18}
GSET_SHIFT_WORDS.update(SLIT_SHIFT_WORDS)
# And proceed's event arm (u3e 1150.1, the proceed at cell 201,
# u3_goals.CELL_201): 21d7 XR := W1f, then one 'xr shift_left EM1' per
# event bit, each a sign test (CNDF 3) branched on by the next word: 21d8
# c (bit 19), 21d9 e (bit 17), 21e0 9 .. (21e0 EM1 9: bit 22), 21e6 8 (bit
# 23), 21ed b (bit 20), 21fb f (bit 16, set: 21fc-2203 clear it, 22de the
# entry switch).  The same form as 4cc5 (rassy's 'xr shift_left N'); the
# EM1 amounts differ word by word, so a reading that ignored EM1 would
# test one bit eight times.  Discriminated: only 21fb's amount (f puts
# bit 16, the one set, on the sign; with any other the arm passes the
# event by and 22de is not reached); the others give sign clear for any
# amount but f.  And 21c0 'mdr1 shift_left 0' in the entry subroutine
# 21bb-21c1 (gseb + (prio >> gsesh) << 2 as 4d38-4d3e, 4d3d's twin;
# priority 0 here, NOT discriminated).  Injection 'proceed_shl_off'.
# 21b3, the empty arm (21b2, reached when R14 is nil: here the
# suspension's pick in 'otherwise' after the higher goal suspends): 21b2
# XR := W1f, 21b3 'xr shift_left f', bit 16 on the sign, 21b4's
# conditional return on it.  pstr is 0 there (2203 cleared it): NOT
# discriminated (any amount gives sign clear).  U2's pinned stop at 21b3
# (u2_append, the empty queue) was the same word; it moves to 21be.
PROCEED_EVENT_SHIFT_WORDS = {0x21d8, 0x21d9, 0x21e0, 0x21e6, 0x21ed, 0x21fb, 0x21c0, 0x21b3}
GSET_SHIFT_WORDS.update(PROCEED_EVENT_SHIFT_WORDS)
# PROBE 202 (2026-12-06, u3_goals.probe_segment; run only by the probe,
# cell 202 laid as HALT, INFERENCE): halt's 0ef5 'xr shift_left yr' (AS1F
# 1 / AS2F 1, ALF 3, EM2 c, CNDF 3: rassy's names, the amount from YR, which
# 0ef4 loads with EM1 d, and XR := W1f (pstr) in the same word), so the sign
# is pstr bit 18, as 4cc5's.  The operation INFERENCE (as 4cc5 / 4d3d);
# the operand pair is rassy's.  NOT discriminated in the probe's run: 0ef5's
# own JMPF c tests 0ef1's zero (MDR1 = 1000?), not this sign, which only
# 0ef6's conditional end (reached when MDR1 is 1000) would read.  0ef2 (the
# interrupt arm's twin) is not run and not admitted.  Injection
# 'halt_shl_off' (u3e_ipl.py: STOP 1157.P1 at 0ef5).
HALT_SHIFT_WORDS = {0x0ef5}
GSET_SHIFT_WORDS.update(HALT_SHIFT_WORDS)
# An instruction may end with a return still on the micro stack when the
# frame is 4cc1's call (return address 4cc2): execute's slit-event arm
# returns (4cd2) only when no event bit of df0000 is set; every other path
# out of it (4cd3 -> 4c11 -> 4c15 / 4c17, 4ccd, 4cd0) ends the instruction
# with 4cc1's frame unused.  INFERENCE (word-scoped): the MSTK is a 32-word
# microprogram address stack (thesis p.126, Fig. 3-21; TM-858 "16-bit by
# 32-word"), with its own address register (rassy special register 17
# 'mstkar'), so a frame left at an end is overwritten, not an error.  The
# frame is dropped at the end.  Off (injection 'end_pending_off'): STOP
# 1150 at 4c15 'end with 1 return(s) pending'.
END_PENDING_FRAMES = {0x4cc2}
# F4 ninth milestone (2026-12-09, ref/pu/readme/f4.md "ninth milestone"):
# a zero word reached by a return is executed as a no-operation, every field
# 0 (no source, no destination, no ALU, JMPF 0 = the next word).  65fd 'MDR1
# <- W18 | call 65e8' returns to 65fe (zero), and 65ff 'R0e <- 0 | return'
# ends the FEP command hand-off (scsi_command's 65f5 arm).  INFERENCE
# (word-scoped; each field's 0 is its 'none' value in the words run
# elsewhere); 43 of image 2's 3077 call words are followed by a zero word.
# Its ALU result is {0, 0}, as pu.py computes for 65ff / 6601 (no ALU field
# set): 65ff's jr (FAMD2_JR_WORDS, the previous word's result) is then 0 and
# 60b7 goes to 6000 -> 60b8.  NOT discriminated from an ALU latch keeping
# 65ec's a0015c00 (its low four bits are 0 too).  Filled by f4_count (F4_STROP 'zero_nop'), empty here: other zero words
# still raise.
ZERO_NOP_WORDS = set()
SHIFT_AMOUNT_OVERRIDE = {}      # injections only: {upc: a shift_left amount in place of the word's}
# U3e twelfth step: S1 select 0 ('dr', rassy's sc1f/7 name for select 0,
# HELD-SOURCE) is DR, the phase-1 register "that is the interface when
# the sequence controller's and the other stages' registers are accessed"
# (Nakashima's thesis, printed p.129, Fig. 3-21 'DR: Data Reg', read from
# the page image).  INFERENCE (DR_SREG): a word with SC1F e (WRBF clear)
# and no S1 destination reads the special register EM1 names into DR, and
# the next word's select 0 takes it.  Static support: of the 326 image-2
# words that load a register from select 0, 278 directly follow such a
# read (special registers 8 .. 34 by EM1; 14 of them istr, as 3c44 /
# 3c45, and 3e3f / 3e40 before 3c4c's same test); the 48 others follow
# WRBF-set reads or nothing named.  Word-scoped: select 0 is DR at
# DR_WORDS only (elsewhere still 0: no pinned run met another).
# Read as 0 (RULES['dr_sreg'] False), the run is the same with istr 0: NOT
# discriminated by the pinned run alone; the injections 'istr_unset' (STOP
# 339 at 3c45) and 'istr_bit15' (STOP 339 at 3c57) show 3c45 reads istr.
DR_WORDS = {0x3c45}
# The merger-replacement step (2026-12-01): 3e40 takes DR from 3e3f, the
# same istr read (SC1F e, EM1 22) as 3c44 but with WRBF set; read_dr
# admits WRBF there only (DR_WRB_WORDS).  INFERENCE: the census above
# already counts 3e3f / 3e40 with 3c44 / 3c45; whether WRBF bears on an
# SC1F e read is NOT decided.  Run by the probes 'strmx*' (a REFx to the
# input cell), which 3e40 -> 3c4c joins to the direct arm.
DR_WORDS.add(0x3e40)
DR_WRB_WORDS = {0x3e40}
# F3 family (C), 2026-12-07 (ref/pu/readme/u3e.md "the event arm past
# 4828"): S1 select 0 with WRBF set ON THE SELECTING WORD is DR too, at
# DR_SEL_WRBF_WORDS (empty here; ref/pu/u3e_packet.py fills it with 4828
# while a probe runs).  HELD-SOURCE: rassy's sc1f/7 prints 'dr' for select
# 0 with WRBF 0 and 1 alike (the note at RULES['s1_imm_wrbf']); the
# word's WRBF is its DSTF's (4828 writes W1d).  And R00 / W00 can never be
# written (DSTF 0 is no destination), so a register reading has no
# writer.  INFERENCE that DR holds the previous word's special-register
# read (4827: SC1F e, EM1 22, istr), as at 3c45.
DR_SEL_WRBF_WORDS = set()
# F4 eleventh milestone (2026-12-10, ref/pu/readme/f4.md): S1 select 0
# (WRBF clear) at DR_PREV_ALU_WORDS is the previous word's ALU result, not
# a special-register read: the network send's own-PE arm 46d9-46df (start_
# shoen's message to its own PE) has 46da 'MDR2 <- MAR1 - MDR2' = (10 : 2f)
# - 15 = (10 : 1a), rpkbwp, then 46db 'MAR2 <- select 0' and 46de / 46df
# read [MAR2++], [MAR2]: rpkbwp / rpkbrp, the pair the receive routine 46eb
# reads.  INFERENCE (that DR latches the ALU result as it latches a
# special-register read; thesis p.129 DR, the stages' interface register),
# word-scoped.  Census (image 2): of the 38 words loading MAR/MDR from
# select 0, 35 follow a special-register read (DR_WORDS' pattern), 46db
# alone follows a plain ALU word, 02cf / 1efc neither.  Inert here; filled
# by ref/pu/f4_count.py ('dr_prev_alu').
DR_PREV_ALU_WORDS = set()
# F4 eleventh milestone (f4_count 'ss_v2t'): rassy's value_to_tag (ALF 2,
# EM2 10) on XR: tag := the value's low byte, the value kept.  Word-scoped,
# INFERENCE: start_shoen's 147d / 147f stash R02 / R03 into a tag that
# 1483 / 1484's tag_to_value (TAG_TO_VALUE_WORDS) take back after the call
# 1485; the round trip is what a run discriminates, not the value half.
VALUE_TO_TAG_WORDS = set()
# rassy's special_registers/3 names by EM1 (binary_reverse_engineering.md
# section 3, HELD-SOURCE): those a DR read may name
SREG_READ_NAMES = {0x08: 'alf_cc', 0x09: 'sw', 0x0a: 'refr', 0x0c: 'tdar', 0x10: 'jr',
                   0x11: 'mstkar', 0x12: 'mstkdr', 0x13: 'mstk', 0x14: 'mpc',
                   0x18: 'wcs0', 0x19: 'wcs1', 0x1a: 'wcs2', 0x1b: 'wcs3',
                   0x1c: 'gevc_low', 0x1d: 'gevc_high', 0x1e: 'mcr', 0x1f: 'msr',
                   0x20: 'bpr', 0x21: 'imskr', 0x22: 'istr'}
# U3e twelfth step: 3cff's 'cond alf_zero' (CNDF 7 EM1 0), tested by 3d00's
# JMPF d (call 3de7 if NOT cond).  3de7-3dee read the merger record's word
# 2 (the foster parent, {FPREC, p}), then p's word 1 (3de9 MAR1 := p + 1,
# read by the merger probes: u3e_merger.py) and test its fields (3deb the
# low 16 bits = 0: return; 3ded the low 8 bits - 5, read, not run) and may
# end: the foster parent's status, PDSS's
# IsParentAborted(PrecOf(merger->parent)) at the head of every
# active_unify_stream_* (unify.c 531, 611; HELD-SOURCE, lineage).  The
# sibling arms decide the same call on p = cfpp: 3c4e (the LISTx arm)
# forms CNDF 2 zero of 3c4d's YR := p - cfpp and 3c4f's JMPF d calls 3c54
# -> 3de8 unless it holds; the slit-check arm's 3c5c-3c5f recomputes p -
# cfpp with MCF set_alf before 3c4a jumps to 3cff; proceed's 2214 / 2215
# call 2250 unless a goal's foster parent equals cfpp (the same shape).
# On the direct arm (3c47 YR := p - cfpp, 3c48 alu <- YR, CNDF 2, JMPF e
# to 3cff) no word sets the latch since 0802 (MAR1 - XR, XR from the S
# stage's STALE MAR1): read on it 3d00 has no condition.  INFERENCE
# (ALF_PREV_WORDS): at these words 'cond alf_*' reads the flags of the
# previous word's ALU operation when it had one (3c48's 0 + YR, so
# alf_zero = p is cfpp), else the set_alf latch (3c5f's, the slit-check
# arm).  Whether the hardware's ALF follows every ALU operation (and what
# MCF set_alf then adds) is NOT decided; word-scoped.  Injection
# 'alf_prev_off' (STOP 339 at 3d00, no usable condition; since 2026-12-01 in
# u3e_merger.py, the reuse-arm probes STOP 3d00).  The call's other
# side (p not cfpp: 3de7, the parent's status) is NOT run.
ALF_PREV_WORDS = {0x3cff}
# U3e twelfth step: ADF 3 writes MDR1 and MAR1 both.  HELD-SOURCE: rassy's
# adf/2 prints ADF 3 as the pair ','(mdr1, mar1) (basic_mode/4 run on
# 3d02), as SD1F 2's pair (RULES['sd1_pairs']).  71 image-2 words; scoped
# to ADF3_WORDS (the words a pinned run executes).  3d02: MDR1, MAR1 :=
# {UNDF, R19}, the head of the one-cell free list (R19, rassy 'fvp') made
# a fresh variable (PDSS active_unify_stream_list's AllocUndef(tailvar),
# unify.c 685).  Injection 'adf3_off' (STOP 339 at 3d02).
ADF3_WORDS = {0x3d02, 0x3d64}
# The merger's other arms (ref/pu/u3e_merger.py, the probes of the
# merger-replacement step, 2026-12-01): the same pair at 3c7f (the []
# arm: MDR1, MAR1 := the output, then dereferenced and closed), 3d92
# (the copying arm: the new cons off R1a), 3e3e (a REFx to the input
# cell: the new input cell off R19) and 3d5c (after a woken output).
# Word-scoped as above; each run by a probe.
ADF3_WORDS.update({0x3c7f, 0x3d92, 0x3e3e, 0x3d5c})
# U3e eighteenth step (2026-12-04): 0d95, the end of 0d87's dereference
# (set_vector_element's A[x] through a REFo to a long vector, u3e_ipl
# 610): MDR1, MAR1 := MAR2 (the value reached), [MAR1] := MDR2's old value
# (the old R19 head: 0dcf pushed the REFo's cell on R19), return.
# Word-scoped as above (rassy's adf/2 name, keyed on ADF alone).
# Injection 'adf3_0d95_off' (u3e_ipl.py).
ADF3_WORDS.add(0x0d95)
# U3e eighteenth step: CCF 0f 'cancel' (rassy's name, HELD-SOURCE: no
# memory operation, CCF_RASSY) leaves MAR2 as it was at 0dcf (INFERENCE,
# word-scoped).  0d8f put the word the REFo pointed at in MAR2 (the value
# reached, {1e, e0004803} at u3e_ipl 610), 0d90 cased on its tag (TDAR f,
# a long vector), 0dcf (row f: MDR2 := R19, R19 := {VECT1o, MAR1}, the
# REFo's cell freed) cancels, and 0d95 returns MAR2 in MDR1 and MAR1 as the
# dereference's result, which 5009-5026 read as the vector (tag_to_value,
# the two length cells after it).  The bit reading's 'read ++ mar2'
# would return the vector + 1.  And 0dc2, the same word in the atom's row
# (check_hash.py's REF case: hash through a REF to an atom now runs to its
# end and gives pimm.py's A1 / A2; before, STOP 0d95).  The table's other
# identical rows (0dc8-0dce) and 0d91 are NOT run with it.  Injections
# 'cancel_keep_mar2_off' (u3e_ipl: 0dcf; check_hash: 0dc2), 'cancel_step_mar2'.
CANCEL_KEEP_MAR2_WORDS = {0x0dcf, 0x0dc2}
CANCEL_STEP_MAR2_WORDS = set()      # injection 'cancel_step_mar2': the bit reading's ++
# U3e twelfth step: 3d8a, a JMPF 3 case_branch whose own CNDF 7 is a
# case_tag_setup (rassy: case_tag_setup(mdr1, 2), the word's 'wait_mdr1'
# on the cell 3d83 reads).  INFERENCE (CASE_OLD_TDAR): the branch takes
# the TDAR the word before set up (3d83's case_tag_setup(mdr1, 7) on the
# pointer it reads through), and the word's own set-up stands for the
# next case_branch, as a JMPF tests the COND formed before it
# (RULES['cjump_time'] 'prev').  3d80 / 3d83 / 3d86 / 3d87 (each W.. :=
# MAR1; MDR1 := [MAR1]; set-up; call 3d8a) and 3d8a (dispatch, set-up of
# the cell read) read so as a dereference loop.  Scoped to these words.
# Injection 'case_old_tdar_off' (STOP 339 at 3d8a).
CASE_OLD_TDAR_WORDS = {0x3d8a}
# U3e fourteenth step (2026-12-03): 0e36, the JMPF 3 case_branch of the
# marking dereference 0e20-0e38 (base 0e20: per tag, W1d := MDR1 stamped
# MRB on and return; the REF rows loop to 0e35), reached from 3cfe (jump
# 0e36), which skips 0e35, the loop's own set-up (CNDF 7 EM1 34).  The
# merger's dispatch 3d8a made that same set-up (CNDF 7 EM1 34 on MDR1,
# CASE_OLD_TDAR_WORDS: its own set-up stands for the next case_branch)
# and 3cfb (JMPF 6, MCF 1, no CNDF) and 3cfe (JMPF 1) form none.  So
# 0e36 takes the last set-up, 3d8a's (INFERENCE; held words: the skipped
# 0e35 equals the set-up already made).  RULES['tdar_holds'] allowed only
# JMPF 1 words between; scoped to this word.  Injection 'tdar_held_off'
# (u3e_merger.py).
TDAR_HELD_WORDS = {0x0e36}
# U3e nineteenth step (2026-12-04): 354a, the string compare's JMPF 3
# case_branch (wait_value on two strings, u3e_ipl 1012: 390d -> 3548).
# 3548 makes the set-up (CNDF 7 EM1 38, case_tag_setup mdr1 4, on the x
# string); 3549 (JMPF 0, CNDF 0) forms none; 354a branches on the TGT
# byte, base 3520 (STRG -> 3536).  INFERENCE as 0e36's: the TDAR holds
# across a word that sets nothing up.  Word-scoped.  Injection
# 'tdar_held_354a_off' (u3e_ipl.py).
TDAR_HELD_WORDS.add(0x354a)
# U3e sixth step (2026-12-01): the console service request (S9 and the
# special registers), word-scoped to the console routines' tail 0f1f-0f33.
#
# HELD-SOURCE, the PE side: rassy (pimmutil##rassy, special_jump/8 @30e8)
# keys a JMPF 1 word on EM3 and prints key f as 'load_jr' (EM1 and EM2 then
# not free), so the S9 words (JMPF 1, EM 7fff, EM3 f) load the jump
# register; they are not jumps.  rassy's special_registers/3 (@2d40) names
# DSTF / SC1F e by EM1: 10 jr, 18-1b wcs0-wcs3, 1c / 1d gevc_low / _high,
# 1e mcr, 1f msr (and others), so 0f21 / 0f31-0f33 (EM1 18, 18, 19, 1a)
# write wcs0-wcs2 and 0f2a / 0f2e (EM1 1e) write mcr: the WCS access
# registers and the micro control register, not R0e.
# HELD-SOURCE, the CSP side: pimmcsp##csp_halt_interrupt register_halt/2
# (@42f) reads the WCS word at 7ff8 and keys register_halt/3 (@44a) on its
# low byte: 80, a0 read_console (puts the answer at WCS 7ff9), a4
# display_console_word (reads 7ff9), a8 display_console_vector, aa
# display_console_mutable_vector, ac display_console (reads 7ff9, 7ffa, then
# main memory), b0 get_console (puts 7ff9), b4 / b8 put_console.  The nine
# codes the console routines put in YR before their jump to 0f1f (0e9f a4,
# 0eac / 0eb9 a8, 0ec7 ac, 0ede b4, 0ee9 b8, 0efa 80, 0f04 b0, 0f12 a0) are
# all among register_halt/3's keys, each in the routine of its name.
#
# INFERENCE (S9_LOAD_JR): JR := 7ff8 | CNDF & 7, the WCS word the next
# special-register writes fill (0f1f CNDF 8: the code word, 0f22 9: MDR1,
# 0f25 a: MDR2, the three words the CSP's clauses read), and the word goes
# on to upc + 1.
# INFERENCE (SPECIAL_DST_PREV_ALU): a special register written through
# DSTF e takes the PREVIOUS word's ALU result.  Static support: every such
# write in the console tail follows a word whose only work is an ALU read
# (0f20 alu<-XR before 0f21, 0f30 alu<-XR before 0f31, 0f3e alu<-YR before
# 0f2e), and the same shape stands at the other S9 sites (3483 alu<-XR /
# 3484, 4d05 alu<-MDR1 / 4d06).  So wcs0 := XR (the low half), wcs1 := XR
# >> 16 (the high half, 0f31), wcs2 := its tag (0f32's tag_to_value), and
# the code word's wcs0 is the code (0f20's XR), which the CSP reads as the
# low byte at 7ff8; mcr := 49 (0f3d's YR) asks for the service.  Read so,
# the words the console request leaves are discriminated by the u3e
# harness (u3_goals.cmp_console) against pimm.py's console line.
# Not modelled: how the WCS word is assembled from wcs0-wcs3 (the harness
# takes value = wcs1 << 16 | wcs0 & ffff, tag = wcs2), the halt itself and
# the CSP's service (OURS: the display clauses write nothing the PE reads);
# the reply path (0f35, SC1F e reads) raises.  Injections (u3e_ipl.py):
# 's9_off' (STOP 56 at 0f1f), 'special_dst_r0e' (the old R0e reading:
# FAIL 56, the console request empty), 'special_dst_same_alu'.
S9_LOAD_JR_WORDS = {0x0f1f, 0x0f22, 0x0f25}
CND1_WORDS = {0x2981,   # RULES['cnd1_scoped'] (U3e sixth step)
              0x1e7e,   # new_vector's size check, limit - size (U3e eighth step)
              0x502c,   # set_vector_element's bound, index - length (seventeenth step)
              0x1d94}   # the multiply's factor order, MDR1 - MDR2 (twentieth step)
# F3 family (A) (2026-12-05, SYNTHETIC: ref/pu/synth_check.py): the shift
# built-ins' count checks, 'as1_2 - YR' with YR = EM2 20 (32) and CNDF 1:
# 3af0 (shift_left), 3af6 (its other row), 3af9 (shift_right), 2992
# (b_shift_right), 2989 (b_shift_left's y detour).  'carry' as 2981: COND
# = count >= 32 unsigned, so a negative count too (VPIM 475-497 / 541-563:
# A2 >= 32 or A2 < 0 goes to the fail label; the bodies' InvalidArgRange,
# klb_body_blt_arith.psl.c 1157-1165).  INFERENCE (as 2981); discriminated
# by counts 31, 32 and -1.  Injection 'synth_cnd1_off' (STOP 3af0 etc.),
# 'synth_cnd1_borrow' (CND1_MODE 'borrow' at these words: FAIL).
FAMA_CND1_WORDS = {0x3af0, 0x3af6, 0x3af9, 0x2992, 0x2989}
CND1_WORDS.update(FAMA_CND1_WORDS)
# U3e eighth step (2026-12-01): a JMPF 1 word's CNDF forms a condition, as
# any other word's, at J1_CNDF_WORDS only (cndf_free).  HELD-SOURCE for the
# reading: rassy's special_jump/8 (@30ec) is keyed on EM3, not CNDF (the
# sixth step's load_jr, key f, with CNDF varying), and its arms 2/3 and 6/7
# print 'eop' / 'return' with pool slots cc-cf, [if, cond] and [if, [not,
# cond]], nowhere marking cndf_used, so rassy prints the word's own CNDF
# beside the jump.  INFERENCE that the hardware forms it (cndf_free's old
# reason, 'CNDF is the key', fell with the EM3 key).  Word-scoped: made
# global, the boot already stops (JMPF 1 words with CNDF values pu has no
# rule for).  Executed at new_vector's page loop 1eef-1ef8: 1ef6 / 1ef8
# CNDF 7 EM1 0d form lc_zero (lc before, RULES['lc_ops'] 'old'), which
# 1ef0's JMPF e ('goto 1eef if not cond', '-- lc') tests; without them the
# loop tests 1ef7's W1f sign forever.  DISCRIMINATED as 'some lc
# condition ends the loop' (injection 'j1_cndf_off': micro step limit at
# 1ef5); the count of passes (lc + 1 = 2 for 1024 words, the second page
# mark at body + 400, beyond the body) is NOT discriminated by pimm.py.
J1_CNDF_WORDS = {0x1ef6, 0x1ef8}
# U3e eighteenth step (2026-12-04): 297a, the return of b_add's 2979 (the x
# operand's call when the S stage's tag test fails: MAR1 := A[x], call 0ce0,
# the REFo chain's cells back on R19).  297a repeats 2928's data part
# exactly (SC1F a, SD1F 3: MDR2, MAR2 := A[y]; CNDF 8 EM1 00: COND := A[y]'s
# tag is INTo), so 2929's JMPF f ('call if not cond') tests A[y] after the
# detour as it does after 2928 on the direct path (u3e_ipl 455).
# INFERENCE (as 1ef6); without it 2929 tests the condition 0ce3 left, calls
# 2930 and ends at the exception (1924 -> 1927).  Injection
# 'j1_cndf_297a_off' (u3e_ipl.py).
J1_CNDF_WORDS.add(0x297a)
# F3 family (A) (2026-12-05, SYNTHETIC: ref/pu/synth_check.py): 29b9, the
# same return for the ACF 5 bodies' x detour (b_shift_left 2980, b_shift_right
# 2990, b_and 29a0, b_or 29a8, b_exclusive_or 29b0 all call 29b8: MAR1 :=
# A[x], call 0ce0).  29b9 repeats their entry word's data part (SC1F a, SD1F
# 3, CNDF c EM1 00: COND := A[y]'s tag is INTo, MRB-blind), and the next
# word's JMPF d ('call if not cond', 29a1) or JMPF f tests it, as 297a for
# b_add.  INFERENCE (as 297a).  Without it 29a1 tests 0ce3's COND and an
# integer y goes through 29ba's dereference 0d88, whose 0d88 writes R03 :=
# 2 (FAIL: R03 against pimf, whose built-ins do not touch R03).  Injection
# 'synth_j1_29b9_off' (synth_check.py).
J1_CNDF_WORDS.add(0x29b9)
# F3 family (A), the same step: 2933 / 2943, the returns of b_add's /
# b_subtract's y detour (2929 / 2939 'call 2930 if not cond': W11 := MDR1,
# 0d88 dereferences A[y], 2931-2932 test it and restore MDR1, then 2933
# redoes the operation and returns).  2933 repeats 2929's operation word
# (AS1F 4, AS2F 3, ALF 0 / 1, CNDF 7 EM1 09, the overflow condition), and
# 292a's 'end?' tests it as it does 2929's on the direct path (HELD 455).
# INFERENCE (as 297a).  Without them 292a tests 2931's tag COND and an
# integer sum ends at the exception (1924, STOP 1927).  SYNTHETIC
# (synth_check 'ref' P, xref).  Injection 'synth_j1_2933_off'.
J1_CNDF_WORDS.update({0x2933, 0x2943})
# And 29bc, the return of the ACF 5 bodies' y detour 29ba (W11 := MDR1,
# 0d88 dereferences A[y], 29bb tests its tag, 29bc MDR1 := W11, MDR2 :=
# the count, 'return?' on 29bb's test).  Its CNDF 2 (zero, on its AS1 input
# MDR1 as read: the dereferenced count) is what b_shift_right's 2992
# ('jump 2998 if not cond': a non-zero count shifts, a zero one ends at
# 2993 with z := x) tests after the detour, as 2991's on the direct path.
# b_shift_left re-tests the count itself after the detour (2989); b_and,
# b_or, b_exclusive_or read no COND after it.  INFERENCE (as 297a);
# SYNTHETIC (synth_check b_shift_right 'ref' P, xref: count 1).  Injection
# 'synth_j1_29bc_off' (z := x, the zero-count arm).
J1_CNDF_WORDS.add(0x29bc)
# U3e nineteenth step (2026-12-04): 34db, an exit of the freeing
# dereference 34be-34dd (wait_value's 390b calls it for a REF y; 391c,
# 3573 and 3577 too).  Every caller tests the COND the routine returns
# with (390c 'jump 3a36 if cond', 391d / 3574 / 3578 branches): 3a36 is
# the suspension (opda := MDR1, R04 := R11, the variable pushed on R18 /
# R17).  The routine's exits other than the unbound one are JMPF 1 words
# with CNDF 1 or 2 (34c2 / 34d3, the same word: MDR1 + 0, CNDF 1; 34c8-
# 34d1: an ALF 3 em2_30 on MDR1, CNDF 1; 34db: XR + 0, CNDF 2); the
# unbound exit 34dc (from 34d2, column 5's row 12) has none and keeps
# 34d2's COND (W1d a REFo).  Read with the word's own CNDF forming COND
# (as J1_CNDF_WORDS above), 34db returns COND false (XR, a cell address,
# is not zero); read without, 390c tests 34d5's 'W1d is a REFo' and a
# bound string reached through a REFo suspends.  34d3 (an unbound
# variable whose last pointer is not a REFo) does not fit either reading
# simply: NOT run, not decided.  Static support, the routine's REFx side
# (34d6 -> 34d9 -> the 34e0 table, after a REFx pointer): 34d9 (JMPF 3, a
# word whose CNDF is free) forms CNDF 1 itself before the branch, and
# that table's bound exits carry no CNDF (34e2 = 34c2 but for CNDF 1,
# 34e8-34ed and 34f0 / 34f1 none, where 34c8-34d1 have 1) while its unbound
# exit 34f2 forms CNDF c (W1d a REF): where COND is already false the
# exits leave it, where 34d5 left 'REFo' (the 34c0 table) they re-form it.  INFERENCE, word-scoped to 34db
# (the exit run: 1012's y = {REFo, c}, c = {STRGx, ..}, 34c3 -> 34da ->
# 34db gives c back, as READ_DEREF_KEPT).  Injection 'j1_cndf_34db_off'
# (u3e_ipl.py).
J1_CNDF_WORDS.add(0x34db)
_UPC = [None]           # the word being evaluated (cndf_free reads it)
CND1_MODE = {}          # upc -> 'borrow': a one-word injection (u3e_ipl 'nv_cnd1_borrow')
# ALF 2 EM2 0, rassy's tag_to_value (HELD-SOURCE name, pu.RULES['alf2']):
# the value := the AS1 input's tag (6 bits), the tag kept.  INFERENCE from
# the name, word-scoped to 0f32 (wcs2 := the tag of the word sent); the
# tag kept is NOT discriminated (only the value goes to wcs2).  Injection
# 'ttv_off' (u3e_ipl.py: STOP 56 at 0f32).
TAG_TO_VALUE_WORDS = {0x0f32}
# The merger-replacement step (2026-12-01, ref/pu/u3e_merger.py 'vect2'):
# 0b6c, in the vector-size routine 0b67-0b6e the merger's vector arm calls
# (3c08), tag_to_value of XR (the vector pointer, MAR1): then 0b6d
# shift_right_arithmetic (SRA_WORDS) and 0b6e 'and 7' give n for VECTn
# (tag 10h + 2n): INFERENCE, the same reading as 0f32; the size 2 the
# probe's vector has is what the arm then counts (count + n - 1).
TAG_TO_VALUE_WORDS.add(0x0b6c)
# U3e seventeenth step (2026-12-04): 501a, set_vector_element's vector
# arm, tag_to_value of MAR1 (the dereferenced vector, 5009 MAR1 := W11):
# 501b 'and' YR (0f) and 501c shift_right_32m 1f give n, as 0b6c-0b6e.
# INFERENCE, the same reading; word-scoped.  Injection (u3e_ipl.py)
# 'sve_ttv_off'.
TAG_TO_VALUE_WORDS.add(0x501a)
# F3 family (G) (2026-12-06, ref/pu/synth_data.py): tag_to_value words whose
# TGIF 2 stamps the result's tag (18dd, tag_and_value: {INTo, the tag}, as
# VPIM kblt_tag_and_value).  INFERENCE, word-scoped; empty here, filled by
# synth_data.apply_famg() only (0b6c's TGIF 2 is NOT discriminated).
TTV_STAMP_WORDS = set()
# ALU shift_right_arithmetic (rassy's name, HELD-SOURCE, special_operation
# 15) at SRA_WORDS: a >> (32 - (b & 63)), sign-extended, as
# shift_right_32m's amount (RULES['alu_gset']).  INFERENCE: at 0b6d
# (EM1 1f: a shift by 1) it makes tag >> 1, so that 0b6e's 'and 7' is n;
# shown only on the probe's VECT2 (n = 2), NOT discriminated otherwise.
SRA_WORDS = {0x0b6d}
SPECIAL_DST_WORDS = {0x0f21, 0x0f2a, 0x0f2e, 0x0f31, 0x0f32, 0x0f33}
# U3e twentieth step (2026-12-05): the multiply subroutine 1d92-1da9 that
# calculate_priority_from_minimum calls (1de6) for VPIM's
# 'low + ((high - low) >> 12) * ratio' (kblt_b_calculate_priority_from_
# minimum, interpreter/klb_body_blt_cont.psl.c, HELD-SOURCE): a radix-16
# shift-and-add, one multiplier digit per pass.  Each pass 1da1 forms the
# digit (MDR2 and YR, YR = f from 1d92), 1da2 writes 'jr' (DSTF e, EM1 10:
# rassy prints jr as 1da2's destination although its WRBF is set,
# ref/pu/readme/rassy.md "The rassy-decoding step", row 'JMPF 1 at 1da3',
# HELD-SOURCE) and 1da3 is rassy's 'base(goto(jr), 1D80)' (same row,
# HELD-SOURCE form): a jump to 1d80 | the digit, the table 1d81-1d8f that
# adds digit x MDR1 into XR from MDR1 = m, MDR2 = 2m (1da3), MAR2 = 8m
# (1da2) and MAR1 = 16m (1da3).  INFERENCE: jr takes the PREVIOUS word's
# ALU result (SPECIAL_DST_PREV_ALU, as the console words; WRBF ignored at
# SPECIAL_DST_WRBF_WORDS only), and the base's low four bits are JR's
# (MULTIWAY_JR_WORDS, RULES['multiway_jr']; the base is 16-aligned, so OR
# and + agree).  Lineage: the PSI-I microword's BJF, 'indirect branch to
# JR' (Nakashima thesis Fig. 3-11, printed p.74, docs/psi_microword.md),
# and JR among the PIM/m PU's sequencer registers (Fig. 3-21, printed
# p.126).  Discriminated by the product (u3e_ipl 1131 against VPIM's
# formula, u3_goals.PRIO_FORMULA): injections 'mul_jr_same_alu',
# 'mul_jr_plus1', 'mul_jr_off' (u3e_ipl.py).
SPECIAL_DST_WRBF_WORDS = {0x1da2}
SPECIAL_DST_SAME_WORDS = set()   # injection 'mul_jr_same_alu': the word's own result there
MULTIWAY_JR_WORDS = {0x1da3}
# F4 twelfth milestone (2026-12-10): the packet type dispatch 4848 (goto
# 4800 | jr) takes FIVE bits of JR at MULTIWAY_JR5_WORDS (INFERENCE,
# word-scoped): its table 4800-481f has 32 entries, 4820 is the loop's
# code, and the entries past 480f are handlers (4811 -> 13bf, 481d ->
# 6400, 481e -> 42f4, 481f -> 4215), unreachable with '& f'.  VPIM's
# _NW_ numbering (str_int_cl_packet.psl.c: 0 throw_goal, 3 start, 17
# request_resource, HELD-SOURCE for the protocol, not the layout) gives
# the start handler's reply type 11.  Inert outside F4 (f4_count fills
# it); injection 'off_pk_dispatch5' (f4_count: & f, 4801 -> 148b).
MULTIWAY_JR5_WORDS = set()
# F4 thirty-third milestone: the packet term encoder's 4477 (goto 44c0 | jr)
# and decoder's 4043 (goto 4000 | jr) take SIX bits of JR: their tables have
# 64 entries, one per tag.  INFERENCE, word-scoped (f4_ahead.md sec. 1, 2:
# four bits trap in 6c21); inert here, filled by ref/pu/f4_count.py
# ('ex_jr6').
MULTIWAY_JR6_WORDS = set()
SPECIAL_REGS ={0x10: 'jr', 0x18: 'wcs0', 0x19: 'wcs1', 0x1a: 'wcs2', 0x1b: 'wcs3',
                0x1c: 'gevc_low', 0x1d: 'gevc_high', 0x1e: 'mcr', 0x1f: 'msr'}
# U3 third step (2026-11-27): alf_high (rassy position 7) is formed from the
# latch as well: the ALU's first input above its second, unsigned (the
# 'high' of a compare, the result of a - b taken without borrow and not
# zero).  INFERRED from the name (HELD-SOURCE).  Decided at suspend's
# 1c2e (formed on 1c2d's latch: W1a := the arity - 11) and 1c2f (JMPF b to
# 1c34 if high): a goal of arity 3 must take 1c30, the counted copy of
# the argument registers into the record's cells 1.. (11 argument cells
# below the trailer 12-15, U3's record); above 11, 1c34-1c39 go on to an
# allocation by size.  Injection 'alf_high_reversed' (b above a).
ALF_LATCHED += ('alf_high',)
# U3e fourteenth step (2026-12-03): alf_sign (rassy position 1) formed from
# the latch too: the result's bit 31 (alf_cond's reading, INFERRED from the
# name, HELD-SOURCE).  Formed at 3c5d on 3c5c's set_alf latch (W1f
# shift_left 14: the slit-check cause register's bit 17 brought to the
# sign), tested by 3c5e's JMPF a.  On the merger probes past 4d25 W1f is
# 10000 (bit 16), the sign clear.  Whether bit 17 is what 3c5c means is
# NOT discriminated (no run sets it).  Injection 'alf_sign_poison'
# (u3e_merger.py).
ALF_LATCHED += ('alf_sign',)
# U3e nineteenth step (2026-12-04): alf_same_tag (rassy cndf_others
# position 4, HELD-SOURCE name) formed from the latch too: the two inputs'
# tags (6 bits) equal.  INFERENCE from the name.  Formed at 3536 (the
# string row of 354a's case_branch) on 354a's set_alf latch (MCF EM1 01:
# MDR1 - MDR2, the two strings' pointers, both stamped by 3548 / 3549's
# em2_20), tested by 354b's 'jump 35a1 if not cond' (35a1-35a2: R04 :=
# R11, the guard fails): two strings go on to 354c and the word compare
# 353f-3544.  Only equal tags run (u3e_ipl 1012); whether the MRB bit is
# compared is NOT discriminated (both stamped 0e).  Injections
# 'alf_same_tag_poison' (STOP 1012 at 354b), 'alf_same_tag_false'.
ALF_LATCHED += ('alf_same_tag',)
ALF_SAME_TAG_FALSE = False    # injection 'alf_same_tag_false'
ALF_HIGH_REVERSED = False     # the injection
# Also decided at suspend's 1c64 (alf_high on 1c63's latch: [b4], the
# suspension stack base sspb, against R17, ssp, which the first noting's
# 3a3f left at sspb - 1, RULES['sc2_a_imm']), tested by 1c65's JMPF e
# ('goto long if not cond') to 1d20, the many-variable path that walks
# the stack from the base (1d22-1d29, up to R18): with one variable noted
# the single-waiter path 1c66 -> 1c70 is taken.  A signed reading was
# tried while 3a3c read A0 (R17 = ffffffff) and withdrawn with it
# (ALF_HIGH_SIGNED, kept False; the injection 'alf_high_signed').
ALF_HIGH_SIGNED = False
ALF_CONDS = {0x00: 'alf_zero', 0x01: 'alf_sign', 0x02: 'alf_carry', 0x03: 'alf_overflow',
             0x04: 'alf_same_tag', 0x05: 'alf_equal', 0x06: 'alf_less', 0x07: 'alf_high',
             0x08: 'alf_less_zero'}
# MCF (bit 18) with these EM1 values: an operation of UNKNOWN meaning on
# state this simulator does not hold (a flag or counter: PSI-II's TYPF
# "counter/flag control", thesis printed p.144).  Recorded in the cycle
# record ('mcf') and nothing else; INFERRED that it touches no register
# or memory the routines run here read.  06: 75 words, 59 of them in
# words that put a freed cell on the R19 list (wait_*, switch_on_*,
# hash_on_constant, 3309) and 4 at execute's / execute_external's ends
# (4cc3, 4cd0, 4ce1, 4cef).  rassy's flag reset table numbers 6
# reset_SUSPF (a reduction-end reset would fit execute; the freeing
# words do not suggest it): not decided.  Executed at 4cc3.  07: 11
# words, all at goal or reduction boundaries: proceed (2170, 217a, 2212
# R04 := the next goal's pc), execute (4cc1), execute_external (4ce0,
# 4ced, 4cf3), suspend (1c60), merge (4040, 4079) and the boot (20a8,
# W1f := 0); rassy's reset table numbers 7 reset_CGCF.  Since U2's
# seventh session the names are HELD-SOURCE by rassy's MCF decoder
# (MCF_FLAG_OPS below: 06 reset_SUSPF, 07 reset_CGCF); what the flags
# do is still not modelled, and nothing run here reads them.  Executed at 4cc1.  (The EM bits 15-10 of
# a page-relative jump word are free of its 10-bit target, so 4cc1's
# EM1 is 07.)  Injection 'mcf_unknown_raise': raises at 4cc1.
MCF_UNKNOWN = {0x06, 0x07}
# U2, 2026-11-27, sixth session: MCF with EM1 08 is pipeline_cancel,
# position 8 of the rassy flag-control table that numbers 6 reset_SUSPF
# and 7 reset_CGCF (ptfdump.py pimmutil rassy --pairs: ... 6 reset_SUSPF,
# 7 reset_CGCF, 8 pipeline_cancel, 9 set_cc).  INFERRED (the name by
# position; HELD-SOURCE table).  Static fit: the words with MCF EM1 08
# are the ones that load R04 (rassy's pc) with a new instruction address
# (2453, 245d, 2461 R04 := XR + YR, the label branch; 31ee XR := R04
# before 31a1's R04 := XR; 2035, execute_first_predicate): a branch must
# discard the instructions the pipeline fetched after it.  This
# simulator has no pipeline (the harness's A stage takes the next
# instruction from pimm.py's order and compares R04): recorded only, as
# MCF_UNKNOWN.  Executed at 2461.  Injection 'mcf08_raise': raises.
MCF_NAMED = {0x08: 'pipeline_cancel'}
# F3 family (C), 2026-12-07: MCF EM1 30 = mc1 key 3, rassy's pool slot
# 0118 '++ sr' (HELD-SOURCE name, the decoder note below), read as R01 :=
# R01 + 1 as EM1 20 '++ gr' is R02 + 1 (S1 select 1 is rassy's 'sr').
# INFERENCE, word-scoped (empty here; ref/pu/u3e_packet.py fills it with
# 41fd-41ff, the packet word assembly, while a probe runs).
MCF_30_SR_WORDS = set()
# U2, 2026-11-27, seventh session: rassy's MCF decoder, HELD-SOURCE
# (asm/ptfdump.py pimmutil rassy --list: mcf/5 @2ce4 hands the field to
# mc1/2 @355b, a 4-way switch whose key 0 calls mc2/3 @357b and whose keys
# 1, 2, 3 take pool slots 0116, 0117, 0118, '-- lc', '++ gr', '++ sr'
# (each arm's relative 'pmi 29' operand resolved as cndf_others' are,
# key 3f's landing on 0115 = case_tag_setup mdr2 7); mc2/3 is a hash
# switch on a 4-bit key: 0 nop, 1 set_alf, 2 (a sub-switch: set_cc_ovf,
# set_cc_comps, rf_unlock, deref_lock, f_jump, unlock_CPR, reset_exsw00 ..
# reset_COL), 3 / 4 / 5 reset_sw00 / 01 / 02, 6 reset_SUSPF, 7
# reset_CGCF, 8 pipeline_cancel, 9 set_cc, a (the set_ sub-switch), b / c
# / d set_sw00 / 01 / 02, e set_SUSPF, f set_CGCF).  Read as EM1 = mc1's
# key << 4 | mc2's key: INFERRED, and two rules decided before fit it on
# their own: MCF EM1 20 = '++ gr', R02 + 1 (RULES['mcf_20_sp'], decided
# from pimm.py's write_integer; rassy's second register bank names 2
# 'gr'), and EM1 10 = '-- lc' in the counted loops beside CNDF 6
# ('cond lc_one'; R03 is rassy's lc, RULES['as1f3_em2']).  So 08 is
# pipeline_cancel by this table too, and 06 / 07 (MCF_UNKNOWN) are
# reset_SUSPF / reset_CGCF (kept recorded-only: nothing run reads them).
# The sw flags are held (PU.flags) and read by FLAG_CONDS 10-12.
# Executed: 0e75 (04, reset_sw01).  Injection 'sw01_set' (0e75 sets it):
# 0864's COND true, 09d0 does not end.
MCF_FLAG_OPS = {0x03: ('sw00', False), 0x04: ('sw01', False), 0x05: ('sw02', False),
                0x0b: ('sw00', True), 0x0c: ('sw01', True), 0x0d: ('sw02', True)}
# MCF 01, set_alf: the word's ALU flags are latched for 'cond alf_*'
# (ALF_CONDS).  Executed at 0802 (an ALU input not modelled: the latch is
# POISON).
MCF_NAMED[0x01] = 'set_alf'
# U2 eighth session: rassy's set_up_mcf/3 (@cdd) hands mcf/5 the keys
# EM bits 15-14 (mc1), 13-10 (mc2) and 8-4 (a sub-key, EM2 & 1f); mc2's
# key 2 and key a are switches on the sub-key (reset_ / set_: 0 cc_ovf,
# 1 cc_comps, 2 rf_unlock / rf_lock, 3 deref_lock, 4 f_jump, ...), key e
# set_SUSPF.  HELD-SOURCE; recorded only (nothing run here reads them).
# Executed in proceed's dequeue: 2215 set_SUSPF, 2217 rf_lock, 2224
# rf_unlock, which bracket the argument loads.
MCF_NAMED[0x0e] = 'set_SUSPF'
MCF_SUB = {(0x0a, 2): 'rf_lock', (0x02, 2): 'rf_unlock'}
# U3 third step (2026-11-27): sub-key 4 of mc2 key 2, 'f_jump' (rassy, the
# same reset_ list: HELD-SOURCE), recorded only.  It is carried by every
# row of the guard-failure table 3a31-3a3a (EM 84x: mc2 2, sub-key 4, EM3
# the JMPF 4 offset to 3a33), whose words load R04 from R11 (the
# alternative, rassy 'ap'); INFERRED: a fetch-side control (the I-stream
# redirected to R04), nothing this simulator reads; the next PC itself
# is compared with pimm.py's.  Executed at 3a34.  Injection
# 'f_jump_raise' (raises again).
MCF_SUB[(0x02, 4)] = 'f_jump'
# U3 third step (2026-11-27): the two flags rassy names SUSPF and CGCF,
# now held (they were recorded only: MCF 06 / 07 MCF_UNKNOWN, 0e
# MCF_NAMED).  rassy disagrees with itself on which is which, read
# against the firmware's use:
#   - its condition list (the decoder's keys, HELD-SOURCE): 13 'cond CGCF',
#     14 'cond SUSPF';
#   - its MCF number lists (HELD-SOURCE): 06 reset_SUSPF, 07 reset_CGCF,
#     0e set_SUSPF, 0f set_CGCF.
# The use (a scan of image 2): cond 14 is tested where a guard notes an
# unbound variable (3a33, 3a3b), by otherwise (1c00), by suspend (1c0f,
# 1c20), read_eagerly (1ce2) and merge; MCF 0f is in exactly three words,
# 3a3e (the path that puts the first noted variable in R18, rassy 'sst')
# and merge's 4064 / 407a; MCF 07 at every reduction boundary (proceed
# 2170 / 217a / 2212, execute 4cc1, execute_external, suspend 1c60, merge,
# the boot's 20a8).  MCF 0e is proceed's 2215 alone (at the dispatch);
# 06 is in 75 words, 59 of them freeing a cell onto R19, and execute's
# ends; cond 13 is tested in execute (4cb6) and nearby (4d34, 4ea5, 4eb5).
# So the flag cond 14 reads is set by 0f and reset by 07: "a suspension
# reason is held" (the first noting sets it, each reduction starts with
# it clear), as in VPIM's suspend stack (vpim.tar.Z, src/structures/
# str_suspend_stack.psl.c, HELD-SOURCE, the same machine family's
# emulator: s_PushSuspendStack caches the first variable in
# D_SuspendStackCache and marks the stack valid; s_ResetSuspendStack runs
# before each reduction).  Under rassy's MCF names (0e set_SUSPF) the
# first noting of a fresh goal would take 3a3c's goto and push a stale
# R18: refuted by the use.  INFERRED: the pairing below (by the use;
# which of rassy's two lists has the names crossed is not decided; the
# names are kept by the condition list).  CGCF (0e / 06, cond 13) is
# held the same way; nothing run tests it.  Executed: 3a33 (formed), 3a3c
# (tested), 3a3e (set).  Injection 'susp_flags_rassy' (the MCF lists'
# pairing: 06 / 0e SUSPF, 07 / 0f CGCF).
# U3e seventeenth step (2026-12-04): SC2F 3 with WRBF SET is the pull
# too, at PULL_WRBF_WORDS.  HELD-SOURCE: rassy's sc2f/8 (@24b7) is keyed
# on SC2F alone (32 keys, key 3 'dpt_ir_pull', 25b7-25ba, no WRBF test),
# and basic_mode/4 prints 'dpt_ir_pull' for 500b (WRBF set: its DSTF
# prints 'wr17').  Census (image 2): 67 SC2F 3 words, 15 with WRBF set,
# none of the 67 with an S2 destination (SD2F 0): the field is never a
# data read.  INFERENCE that the pull is the same with WRBF set; word-
# scoped to 500b (set_vector_element: the second cell's w4 / w5 for
# 500d's @(r0) and 500e's @(r1)).  Injection (u3e_ipl.py)
# 'pull_wrbf_off' (IR kept: Old and V1 written to A16 / A4).
PULL_WRBF_WORDS = {0x500b}
# Decision 8 (2026-12-08, ref/pu/u3e_blttbl.py "entry"): S2 select 0 with
# WRBF clear = rassy's 'ir' (sc2f/8 key 0, @25a5-25a6 'get r6, ir':
# HELD-SOURCE name), the whole instruction word, tag and value, where
# pu.py read R00.  INFERENCE that the bus carries the whole word: 4e86
# shifts it right 24 (the opcode, d2 for new_atom, so 4e87 makes 32d2,
# the CSP's blttbl index 2d2 'newatm') and tests its tag against 23 (KLB:
# CNDF 9 EM1 23, the class-3 arm 4dbd).  Word-scoped to 4e85, new_atom's
# slow arm (1980 / 1b88 read the opcode from memory, not IR).  INERT here:
# filled only by ref/pu/u3e_blttbl.py's probe (blttbl_rules()), so the
# pinned u3e run and the Bluespec lockstep keep the R00 reading (plan
# decision 2: the Bluespec catch-up is batched).  Injection (u3e_blttbl.py)
# 'ir_s2_off' (R00 again: [3200], never written).
IR_S2_WORDS = set()
JMPF8_GOTO_CNDF = {0x2}       # RULES['jmpf8_goto_cndf']
# U3e eighteenth step (2026-12-04): JMPF 8 'goto if cond' (rassy arm 8,
# HELD-SOURCE kind; the timing 'prev' as above) also in a word whose CNDF 7
# is a case_tag_setup (EM1 30-3f: it sets TDAR, forms no COND), at
# JMPF8_CTS_WORDS: the only two such words of image 2 (census: 29 JMPF 8
# CNDF 7 words, 2 with EM1 30-3f), set_marked_value's 32b8 (goto 32ba on
# the S stage's COND, A[y] a REFo: the walk) and 32bc (goto 32ba again on
# 32bb's CNDF 9, the word read a REFo), the loop 3278-327a has as a branch.
# INFERENCE; executed at u3e_ipl 946 (32b8 taken, 32bc not).  Injection
# 'jmpf8_cts_off' (u3e_ipl.py).
JMPF8_CTS_WORDS = {0x32b8, 0x32bc}
# F4 twenty-third milestone (2026-12-12): the same 'goto if cond' (rassy
# arm 8) in a word whose CNDF 7 is the dereference set-up (DEREF_SETUP, which
# RULES['jmpf8_setup'] otherwise sequences as JMPF 0): 34a1, read_variable,
# on 34a0's CNDF 7 EM1 28 (em1_28_s1_mrb: R02's MRB), to 34a1 - 5 = 349c,
# the REFx row, when the structure read is shared.  Resolves the tension
# recorded at RULES['jmpf8_goto_cndf'] for 34a1.  INFERENCE, word-scoped;
# inert here, filled by ref/pu/f4_count.py (F4_STROP 'rv_shared_jmpf8').
JMPF8_SETUP_GOTO_WORDS = set()
# F3 (C) leftovers (2026-12-08): the same 'goto if cond' (rassy arm 8,
# HELD-SOURCE kind, timing 'prev' INFERENCE) in a word whose CNDF 7 is
# EM1 28 'cond tag0' (COND_UNKNOWN for a JMPF 0 word: it forms the next
# word's COND).  Inert here; filled per probe by ref/pu/u3e_packet.py
# (PACKET_JMPF8_TAG0_WORDS, 4258).  JMPF8_TAG0_NOT: injection only.
JMPF8_TAG0_WORDS = set()
JMPF8_TAG0_NOT = [False]
# F3 family (A) (2026-12-05, SYNTHETIC: ref/pu/synth_check.py): JMPF 8
# 'goto if cond' (rassy arm 8, HELD-SOURCE kind; timing 'prev' as above)
# also with CNDF d, at the guard and / or / exclusive_or's other row
# (entry | 4: 3b0c COND := A[x]'s tag is INTo, CNDF d EM1 00 on the AS1
# input MDR1; 3b0d XR := MDR2 op MDR1, its own CNDF d on MDR2 = A[y], and
# 'goto 3b09 if' 3b0c's COND, where 3b09's 'end?' takes 3b0d's test of
# A[y]; else 3b0e -> 3b23, the fail exit).  INFERENCE, word-scoped to the
# three words (census: image 2 has other JMPF 8 CNDF d words, not run).
# Discriminated by the contract (VPIM klb_guard_blt_arith.psl.c, pimm.py,
# the PIMOS manual: a guard fails on a non-integer): read 'goto if not
# cond' (injection 'synth_jmpf8_cndd_not'), a non-integer x with an
# integer y succeeds.  Injection 'synth_jmpf8_cndd_off' (STOP again).
JMPF8_FAMA_WORDS = {0x3b0d, 0x3b15, 0x3b1d}
# and, by the same reading, the shift guards' JMPF 8 words whose own CNDF
# is 1 (the count check): 3af9 (shift_right: 'goto 3b00 if' 3af8's CNDF 2,
# a zero count, where 3b00 writes z := x) and 3af6 (shift_left's other row:
# 'goto 3af1 if' 3af5's CNDF d, A[y] an integer, where 3af1 tests 3af6's
# own count check and 3af2 shifts).  Discriminated: a zero count against
# counts 1 and 4 (shift_right); x an integer with y the atom 3, a value
# under 32 (shift_left: read 'goto if not cond', it shifts).
JMPF8_FAMA_WORDS.update({0x3af9, 0x3af6})
JMPF8_FAMA_NOT = [False]    # the injection 'synth_jmpf8_cndd_not'
# U3d second step (2026-11-28): CNDF 3 too, by the same reading (rassy's
# arm 8 is 'goto' short 'if cond' for every JMPF 8 word, HELD-SOURCE for
# the kind; the timing 'prev' INFERRED).  Executed at 1d93 (the priority
# builtin's step routine 1d92: 1d92's CNDF 3 tested, false, fall through
# to 1d94).  Injection 'jmpf8_cndf3_off': STOP at 1d93 (the 'prio' run).
JMPF8_GOTO_CNDF.add(0x3)
# U3e (2026-11-30): CNDF c too, by the same reading (HELD-SOURCE for the
# kind, the timing 'prev' INFERRED).  Executed at 4c34
# (enqueue_goal_external's module walk, ref/pu/u3e_ipl.py).  Injection
# (u3e_ipl.py) 'jmpf8_cndfc_off': STOP at 4c34.
JMPF8_GOTO_CNDF.add(0xc)
# U3e eighth step (2026-12-01): CNDF b too, by the same reading
# (HELD-SOURCE for the kind, the timing 'prev' INFERRED).  Executed at
# 1ef5 (new_vector's page loop, the subroutine 1ef4-1ef8 each pass calls:
# 1ef4's 'cond interrupt' (FLAG_CONDS 20, false, OURS) tested, fall
# through to 1ef6).  NOT discriminated (no interrupt is pending in any
# run).  Injection (u3e_ipl.py) 'jmpf8_cndfb_off'.
JMPF8_GOTO_CNDF.add(0xb)
# U3e thirteenth step (2026-12-02): CNDF 6 (lc_one, RULES['lc_ops']) too,
# by the same reading (HELD-SOURCE for the kind, the timing 'prev'
# INFERRED).  Executed at 246b, switch_on_constant's pair search.
# Injection (u3e_ipl.py) 'jmpf8_cndf6_off'.
JMPF8_GOTO_CNDF.add(0x6)
# U3e seventeenth step (2026-12-04): CNDF f (cndf_ef_upper, the ALU
# input's top tag bits) too, by the same reading (HELD-SOURCE for the
# kind, the timing 'prev' INFERRED).  Executed at 501b, set_vector_element:
# 501a's CNDF d (tag(MAR1) = 1e / 5, a long vector) taken, to 5022 (the
# long-vector arm: its length cell, 5023-5024).  Injection (u3e_ipl.py)
# 'jmpf8_cndff_off'.
JMPF8_GOTO_CNDF.add(0xf)
SUSP_FLAG_OPS = {
    'usage': {0x07: ('SUSPF', False), 0x0f: ('SUSPF', True),
              0x06: ('CGCF', False), 0x0e: ('CGCF', True)},
    'rassy': {0x06: ('SUSPF', False), 0x0e: ('SUSPF', True),
              0x07: ('CGCF', False), 0x0f: ('CGCF', True)},
}
FLAG_CONDS.update({0x13: 'CGCF', 0x14: 'SUSPF'})
# U3 third step: EM1 20 is 'cond interrupt' (position 32 of the same rassy
# list, HELD-SOURCE; 21 is interrupt_all), a hardware flag whose value is
# the harness's (OURS, as interrupt_all: a single PE with nothing
# pending, false).  Formed at suspend's 1c0d, tested by its JMPF 6 /
# 1c0e (to 1c21 when an interrupt is pending).  Injection (u3_goals.py)
# 'interrupt_pending'.
FLAG_CONDS[0x20] = 'interrupt'
# U3d second step (2026-11-28): EM1 23 is 'cond csbrk' (position 35 of the
# same rassy list, HELD-SOURCE: ... 32 interrupt, 33 interrupt_all, 34
# trcmd, 35 csbrk, 36 ic_trap), read as the console-break flag (INFERENCE
# from the name and from the word before it, 4cf6, which loads 70, the
# Console Break Control Table's address in PIMM.PARAM's area 5 map,
# 'A:000070 Console Break Control Table (constant area)', PRINTED).  A
# hardware flag whose value is the harness's (OURS, as interrupt: no
# console break set, false).  Formed at execute's slow path 4cf7.
FLAG_CONDS[0x23] = 'csbrk'
# The rassy-decoding step (2026-11-28): EM1 22 is 'cond trcmd' (position
# 34 of the same list, HELD-SOURCE), read as a trace-command flag
# (INFERENCE from the name).  A hardware flag whose value is the
# harness's (OURS, as csbrk: no trace command pending, false).  Formed at
# execute's slow path 4cf8 on its PMPF-set arm only (u3_goals, entered at
# 2003 with RCNT_SHORT; no pinned run, no injection).
FLAG_CONDS[0x22] = 'trcmd'
# U3 second session (2026-11-27): PMPF, key 26 of the same two
# sub-switches (HELD-SOURCE: ptfdump.py pimmutil rassy --pairs: under mc2
# key 2 'reset_' 21 exsw00 .. 25 slit_check, 26 PMPF, .. 31 COL; under key
# a 'set_' the same numbers).  MCF EM1 02 / 0a with EM2 & 1f = 1a resets /
# sets the flag that 'cond' position 26 reads (FLAG_CONDS 1a).  INFERRED
# that the set / reset and the condition are one flag (rassy numbers both
# lists alike).  The image's only PMPF writers (scan, image 2): 2014 and
# 2021 reset, 2022 set (the entry vector 2000-2004: 2000 -> 200b .. 2014
# reset, 2001 -> 2021 reset, 2003 -> 2022 set; no held word of either
# image branches to 2001 or 2003), 68e2 reset.  Executed: 2021 (and 2022
# in u3_goals.py's second run).  Only PMPF is admitted: the other keys
# (21 exsw00 .. 31 COL, 20ac's reset_slit_check) are not run and raise.
# Injection 'mcf_pmpf_off' (u3_goals.py): STOP at 2021.
MCF_SUB_FLAGS = {(0x02, 0x1a): ('PMPF', False), (0x0a, 0x1a): ('PMPF', True)}
# U3e, the enqueue past 4d25 (2026-12-02): MCF EM1 0a with sub-key 19 (25)
# is rassy's set_slit_check (the same --pairs table, HELD-SOURCE), INFERRED
# to set the flag 'cond slit_check' (FLAG_CONDS 19) reads, as PMPF's pair.
# 4d25 (the enqueue of a goal from the merger's unify, 4d1x-4d3x) sets it:
# a new goal is an event the next slit check sees.  Only the set is
# admitted (reset_slit_check, 20ac, not run).  Injection
# 'mcf_set_slit_off' (u3e_merger.py): STOP 4d25 (MCF with EM1 0a).
MCF_SUB_FLAGS[(0x0a, 0x19)] = ('slit_check', True)
# F3 family (C) continued (2026-12-05): MCF EM1 02 with sub-key 19 is
# rassy's reset_slit_check (the same --pairs table, HELD-SOURCE name),
# INFERRED to clear the flag 4d25 sets, as PMPF's pair.  Executed at 2208,
# proceed's event arm, after 2200-2203 clear pstr bit 16 and 22de-22e3
# switch R14 to the higher entry's stack (u3e 1151, the proceed at cell 201).
# Injection 'mcf_reset_slit_off' (u3e_ipl.py): STOP 1151 at 2208.
MCF_SUB_FLAGS[(0x02, 0x19)] = ('slit_check', False)
# F3 family (A), multiply / divide / modulo (2026-12-05, SYNTHETIC:
# ref/pu/synth_check.py; ref/pu/readme/family_a.md "second milestone").
# exsw00: MCF EM1 0a / 02 with sub-key 15 (21) is rassy's set_exsw00 /
# reset_exsw00 (the --pairs table above, HELD-SOURCE), and 'cond exsw00'
# is position 21 (15) of the cond list.  INFERRED, as PMPF's pair, that
# they are one flag.  The guards' entries (3a78 / 3a80 / 3a88) set it, the
# bodies' (2949 / 2959 / 2969) reset it, and the shared exits 253e /
# 2541 test it: set, R04 := R11 (the guard's fail label, 2547); clear,
# W10 := the code and the exception 1924 (2549-254c).  Discriminated by a
# guard's overflow / zero divisor (the fail exit).  Injection
# 'synth_exsw00_off' (the MCF raises: STOP at the entry) and
# 'synth_exsw00_reversed' (set and reset swapped: a guard's overflow goes
# to 1924 and STOPs, a body's 'fails').
EXSW00_OPS = {(0x0a, 0x15): ('exsw00', True), (0x02, 0x15): ('exsw00', False)}
MCF_SUB_FLAGS.update(EXSW00_OPS)
FLAG_CONDS[0x15] = 'exsw00'
# The multiply 24d2-24f7 (multiply 3a79, b_multiply 2950 / 2951) is the
# same routine as calculate_priority_from_minimum's 1d92-1da9 (U3e
# twentieth step: CND1_WORDS 1d94, MUL_SHIFT_WORDS, SPECIAL_DST_WRBF_WORDS
# 1da2, MULTIWAY_JR_WORDS 1da3) word for word at 24d2-24e7 = 1d92-1da7
# + 740, but the jumps (the digit table at 24c0 | jr, 24e8 = 1da3) and the
# tail 24e9-24f7 (the overflow check of the high digits).  The same
# readings, word-scoped to this copy: MUL2_CND1_WORDS (24d4 / 24d8 / 24d9
# = 1d94 / 1d98 / 1d99, the factor order |x| - |y|: NOT discriminated by
# value, a swap leaves the product), MUL2_SHIFT_WORDS (24dd / 24e5 / 24e7
# / 24ed = 1d9d / 1da0 / 1da2 / 1da5), 24e7 jr's write (= 1da2) and 24e8
# the multiway (= 1da3).  INFERENCE (as the twentieth step's); discriminated
# by the product against the contract (arith.py, VPIM's multiply) on
# synth_check's cases.  Injections 'synth_mul_jr_off' (STOP 24e8),
# 'synth_mul_shl_off' (STOP 24dd).
MUL2_CND1_WORDS = {0x24d4, 0x24d8, 0x24d9}
CND1_WORDS.update(MUL2_CND1_WORDS)
MUL2_SHIFT_WORDS = {0x24dd, 0x24e5, 0x24e7, 0x24ed}
GSET_SHIFT_WORDS.update(MUL2_SHIFT_WORDS)
SPECIAL_DST_WRBF_WORDS.add(0x24e7)
MULTIWAY_JR_WORDS.add(0x24e8)
# The divide 2521-2537 (divide 3a81 -> 250a, modulo 3a89 -> 24f8, the
# bodies 2960-2962 / 2970-2972 the same).  2525 is ALF 2 EM2 8, rassy's
# byte_operation 'prior' (HELD-SOURCE name, ref/pu/readme/rassy.md).
# Read as the Am29332's PRIORITIZE (the ALU docs/psi_microword.md names
# for PSI-II's ALF type 2, thesis printed p.144): 'a 5-bit binary code to
# indicate location of the most significant one in the operand ... If
# none of the inputs are HIGH or the most significant bit of the data
# type specified is HIGH then the output is zero' (AMD, Am29300 Family
# Handbook, 1985, p. 1-17 'Priority Encoder', PDF page 119, Table 2: for
# the 32-bit width bit 31 -> 0 .. bit 0 -> 31; docs/nonlocal/
# LIT_MANIFEST.md, disk only).  So prior(v) = the count of leading zeros,
# 0 for v = 0, the 32-bit width (INFERENCE: rassy names no width).  At
# 2525 YR := prior(XR) and 2526 XR := XR shift_left YR normalise the
# dividend, 2527 R03 := 32 - YR (its bits, the loop count), and 2527
# loops back to 2525 while the sign is clear (a count smaller than the
# leading zeros would be made up by the loop: NOT discriminated from a
# byte-limited count; a larger one loses bits).  Injections
# 'synth_prior_plus1' (clz + 1), 'synth_prior_index' (31 - clz: the bit's
# index) and 'synth_prior_off' (STOP 2525).
PRIOR_WORDS = {0x2525}
PRIOR_MODE = ['clz']        # injections: 'plus1', 'index'
DIV_SHIFT_WORDS = {0x2526}
GSET_SHIFT_WORDS.update(DIV_SHIFT_WORDS)
# 'cond alf_overflow' (rassy position 3, HELD-SOURCE name) on the set_alf
# latch: the latched add / subtract overflowed (signed), as CNDF 7 EM1 09
# reads the word's own (INFERENCE).  At 2528 it reads 250c's / 24fd's
# latch, 0 - x of a negative dividend: x the least integer (the one
# dividend whose magnitude has bit 31 set; 2524 skips the normalisation
# for it).  ALF_OVF_WORDS only.  Injections 'synth_alf_ovf_off' (COND
# POISON: STOP 2529) and 'synth_alf_ovf_false' (always clear: the least
# integer's quotient wrong).
ALF_OVF_WORDS = {0x2528}
ALF_OVF_FALSE = [False]      # injection 'synth_alf_ovf_false'
# F4 thirteenth milestone (2026-12-10): 'cond alf_less_zero' (rassy
# position 8, HELD-SOURCE name; f4.md "thirteenth milestone") on the
# set_alf latch of an add / subtract: the exact (unbounded) result is
# below zero, i.e. the result's sign bit XOR the latched overflow
# (INFERENCE: the name, beside alf_sign at position 1, which is the sign
# bit alone; the usual N xor V of a two's-complement ALU).  Word-scoped:
# ALF_LESS_ZERO_WORDS only (f4_count F4_STROP); elsewhere position 8 stays
# POISON.  ALF_LESS_ZERO_MODE 'sign' (an injection): the sign bit alone.
ALF_LESS_ZERO_WORDS = set()
ALF_LESS_ZERO_MODE = ['true']
# F4 sixteenth milestone (owner decision 21's route, ref/pu/readme/f4.md
# "sixteenth milestone"): CNDF 7 EM1 05 'alf_equal' (rassy position 5,
# HELD-SOURCE name) at the general unify's atomic row 0841, formed on
# 0802's set_alf latch (MAR1 - XR: the two operands' values) and tested
# by 0860's JMPF 1 'end if': the two values equal (alf_cond's reading,
# INFERENCE from the name; the tags are not in the ALU compare, 0841's
# JMPF 3 cases them).  Word-scoped: ALF_EQUAL_WORDS only (f4_count
# F4_STROP 'uv_alf_equal'); elsewhere alf_equal stays POISON.
ALF_EQUAL_WORDS = set()
# The divide's loop 252c / 2530 / 2533: ALU 'shift_left' of MDR2 by a
# constant (AS1F 2), with MCF set_alf in the same word.  EM2 is the ALU
# operation and EM3 the jump, so the constant is EM1, which is also
# set_alf's code 01: read as one field feeding both, a shift by 1 (the
# restoring division's one bit per pass).  INFERENCE, word-scoped
# (MCF_EM1_CONST_WORDS, only with MCF EM1 01); discriminated by the
# quotient.  Injection 'synth_div_const_off' (STOP 252c).
MCF_EM1_CONST_WORDS = {0x252c, 0x2530, 0x2533}
# The divide's loop 252e-2537 is a non-restoring division, one quotient
# bit per pass: 252e R := R - D (-- lc) and its own CNDF 3 forms the sign
# that 252f's JMPF 8 tests (to the add loop 2533-2537 when negative), as
# the return words of J1_CNDF_WORDS (INFERENCE, as 297a); 2530 / 2533 form
# alf_sign on the latch BEFORE their own set_alf, the dividend's next bit
# (as the existing latch reading); 2531 rotates a 1 into the quotient,
# 2534 shifts a 0 in; 251d / 251e shift the last bit in (DIV_SHIFT_WORDS).
# Discriminated by the quotient and the remainder against the contract.
# Injection 'synth_j1_252e_off' (FAIL: the wrong quotient).
DIV_J1_CNDF_WORDS = {0x252e}
J1_CNDF_WORDS.update(DIV_J1_CNDF_WORDS)
DIV_SHIFT_WORDS.update({0x252a, 0x252b, 0x252c, 0x252f, 0x2530, 0x2533, 0x2534, 0x251d, 0x251e})
GSET_SHIFT_WORDS.update(DIV_SHIFT_WORDS)
# The shared fail exit 2547-2548 (R04 := R11, end) is reached from inside
# the divide subroutine (2516 / 2502 ... call 2521, whose 2522 goes to the
# zero divisor's 2541): the end discards the pending return.  INFERENCE
# (the end starts the next instruction's decode; the micro return stack
# is the sequencer's), word-scoped to 2548.  Injection
# 'synth_end_mstk_off' (STOP 2548: an end with a return pending).
END_DROPS_MSTK_WORDS = {0x2548}
# F3 family (B), first milestone (2026-12-06, SYNTHETIC: ref/pu/synth_check.py,
# ref/pu/readme/family_b.md): the short vector's bound check 5020, 'XR -
# MDR2' (the index less the size 501a-501c take from the vector's tag),
# CNDF 1: 'carry' as 502c, the long vector's (seventeenth step), so COND =
# index >= n unsigned, and the next word's goto takes it to 5030, the
# exception (5030 -> 504e -> 1924).  INFERENCE (as 502c), word-scoped.
# Discriminated by the in-range indices (0 .. n-1 pass); the boundary n
# itself NOT run (the exception).  Injections 'synth_famb_cnd1_off' (STOP
# 5020), 'synth_famb_cnd1_borrow' (an in-range index goes to the exception).
FAMB_CND1_WORDS = {0x5020}
CND1_WORDS.update(FAMB_CND1_WORDS)
# The same milestone: 0dcb and 0dd0, the rows of 0d90's tag case for a
# short vector of three (VECT3, b_vector_element's A[x] through a REFo)
# and a string (STRGo, b_string's), the same word as 0dcf (MDR2 := R19,
# R19 := {VECT1o, MAR1}, CCF f cancel): MAR2 kept (CANCEL_KEEP_MAR2_WORDS,
# INFERENCE as 0dcf, word-scoped), so 0d95 returns the value reached.
# Injection 'synth_famb_cancel_off' (0d95 returns STALE: STOP 501b / 3add).
FAMB_CANCEL_WORDS = {0x0dcb, 0x0dd0}
CANCEL_KEEP_MAR2_WORDS.update(FAMB_CANCEL_WORDS)
# The same milestone: 0dab and 0da2, the REFx rows of 0d87's and 0d88's
# dereference (0d9c's tag case on the word the REFx points at; 0dab for a
# short vector, 0da2 for an integer): ADF 3 = (mdr1, mar1) := the value
# reached (ADF3_WORDS, rassy's pair, HELD-SOURCE name, as 0d95), 0dab's
# 'em2_30' the REFx's MRB put on it (the vector reached through a REFx is
# shared: PDSS deref.c SetAll(.., MRBON), as pimm.py's deref).
# Word-scoped (family (A) left 0da2 STOP: "a body's y as a REFx").
# Injection 'synth_famb_adf3_off' (STOP 0dab / 0da2).
FAMB_ADF3_WORDS = {0x0dab, 0x0da2}
ADF3_WORDS.update(FAMB_ADF3_WORDS)
# The same milestone: 3ae9, b_string's last data word (MDR1 := W11, the
# string; R04 := R04 + 1, SC2F 3 with WRBF set): the second cell pulled
# into IR (PULL_WRBF_WORDS, INFERENCE as 500b, word-scoped), so 3aea's
# opd8 is the second cell's w4 (^NewString).  Without it opd8 is the
# first cell's opcode register (A0b).  Injection 'synth_famb_pull_off'.
FAMB_PULL_WORDS = {0x3ae9}
PULL_WRBF_WORDS.update(FAMB_PULL_WORDS)
# F3 family (D) (2026-12-06, SYNTHETIC: ref/pu/synth_scsi.py,
# ref/pu/readme/family_d.md; this agent's words only).
# scsi_init's 615c MDR1 := MDR1 shift_left 10 (AS1F 2 / AS2F 0: MDR1 with
# the EM1 constant 10h, rassy's with_constant, as 1d9d / 1da5), MDR1 the
# cell (10 : 0) that 6159-615b read (the CSP's csp_system_address_table
# names it peno).  INFERENCE (as 4d3d; the name HELD-SOURCE); the amount
# discriminated by synth_scsi's peno values 1, 5, 7f, 12345 against VPIM's
# kblt_b_simple_scsi_init (b_ShiftLeftImmediateWithTag ..., _SHIFT_LEN_16).
# Injection 'synth_scsi_shl_off' (STOP 615c, ALU operation shift_left).
SCSI_SHIFT_WORDS = {0x615c}
GSET_SHIFT_WORDS.update(SCSI_SHIFT_WORDS)
# 3346, the sized allocator's return word (3331-3346, every size; TGIF 3,
# SD1F 2, SC1F d = W(EM1) = W1c, the {VECTko, cell} 3343 made; JMPF 1, so
# EM2 06 is also return-address bits): the S1 value goes to MDR1 and MAR1
# WITHOUT the EM2 stamp; the ALU's (R1f's) stamp stays.  INFERENCE,
# word-scoped.  Discriminated: scsi_init's 6165 (A[z] := MDR1, no stamp of
# its own) and scsi_where's 61ea (the list's car := MDR1) must give a
# 4-vector (VPIM s_AllocVect4; PIMOS scsi_conf.kl1's [{0,0,0,6}]); the
# stamp gives {REFo, cell} (an INTo when dereferenced) and an EM1 stamp
# VECT6o.  Every other caller of 3331-333f (new_vector 1e85, ...) stamps
# MDR1 itself, so no pinned run moves.  The other 47 image-2 words with
# TGIF 3 and an S1 destination keep the stamp.  Injection
# 'synth_scsi_3346_stamped'.
TGIF3_S1_PLAIN_WORDS = {0x3346}
# F3 family (B), second milestone (2026-12-06, SYNTHETIC): four mechanisms,
# INERT while their sets are empty (as here: no pinned run and no sweep word
# changes); their code is the mstk pop in evaluate, the shift amount's low
# five bits, the sub_with_one arm and em1_busy's exemption.  The
# words are named by ref/pu/synth_check.py (FAMB2_*), which fills these
# sets for its own SYNTHETIC cases only; ref/pu/readme/family_b.md "second
# milestone".  Moving them here (and mirroring PimKl1Pu.bsv) is plan F5's.
#  MSTK_READ_POP_WORDS: SC1F e with EM1 13 and no S1 destination reads
#   'mstk' (rassy's special-register name for EM1 13, SREG_READ_NAMES,
#   HELD-SOURCE): the micro return stack's top, popped (INFERENCE).
#  SHIFT_LOW5_WORDS: shift_left takes its amount's low five bits (an
#   amount of 32 shifts by 0), where the GSET rule gives 0 for 32-63
#   (INFERENCE).
#  SUB_WITH_ONE_WORDS: ALU operation 7, rassy's 'sub_with_one' (HELD-SOURCE
#   name), is a - b - 1 (INFERENCE: '-' is operation 4, and as
#   add_with_one is a + b + 1).
#  ALU_CONST_EM1_SHARED_WORDS: the ALU constant is EM1 where an S2
#   immediate also takes EM1 (one field feeding both, as
#   MCF_EM1_CONST_WORDS; INFERENCE).
MSTK_READ_POP_WORDS = set()
SHIFT_LOW5_WORDS = set()
SUB_WITH_ONE_WORDS = set()
ALU_CONST_EM1_SHARED_WORDS = set()
# F3 family (D), second milestone (2026-12-06, SYNTHETIC): INERT here (empty
# sets).  ref/pu/synth_scsi.py (FAMD2_*) fills them for its own SYNTHETIC
# cases only; ref/pu/readme/family_d.md "second milestone".  Moving them
# here (and mirroring PimKl1Pu.bsv) is plan F5's.
#  ALU_EM2_MRB_OP_WORDS: ALF 3 EM2 21-2f / 31-3f is rassy's
#   [mrb_off, op] / [mrb_on, op] (special_operation/4's 20 / 30 clauses,
#   HELD-SOURCE form): the value of op (EM2 & f, RASSY_ALU), its tag's MRB
#   bit (bit 0) cleared / set (INFERENCE, as RULES['em2_mrb'] for 20 / 30).
ALU_EM2_MRB_OP_WORDS = set()
# F3 family (F), floating point (2026-12-06, SYNTHETIC): INERT here (empty
# sets).  ref/pu/synth_float.py (FAMF_*) fills them for its own SYNTHETIC
# cases only; ref/pu/readme/family_f.md.  Moving them here (and mirroring
# PimKl1Pu.bsv) is plan F5's.
#  LOAD_JR_WORDS: a JMPF 1 word with EM3 f is rassy's 'load_jr'
#   (special_jump/8 key f, HELD-SOURCE name, as the S9 words): JR := the
#   word's printed target ((EM & 7ff0) | CNDF, which gives the S9 words'
#   7ff8 | CNDF & 7), no jump (INFERENCE, generalising S9_LOAD_JR).
#  JR_PLUS_N_WORDS: a JMPF 1 word with EM3 c is rassy's 'base(goto(N), jr)'
#   (special_jump/8 key c, HELD-SOURCE form): goto JR + N, N = EM >> 4
#   (INFERENCE: base JR, N the printed target's high digits).
#  MCF_LC_ALF_WORDS: MCF EM1 11 is mc1 1 '-- lc' with mc2 1 set_alf (rassy
#   mcf/5 -> mc1/2, the EM1 = mc1 << 4 | mc2 reading of MCF_NAMED's note,
#   INFERENCE): both effects in one word.
#  ALF_CARRY_WORDS: 'cond alf_carry' (rassy position 2, HELD-SOURCE name)
#   on a latched add: the carry out, a + b >= 2^32 unsigned (INFERENCE).
LOAD_JR_WORDS = set()
JR_PLUS_N_WORDS = set()
MCF_LC_ALF_WORDS = set()
ALF_CARRY_WORDS = set()
# F4 second milestone (2026-12-08, ref/pu/readme/f4.md): string_operation's
# 5431 reads SC2F 0 with WRBF SET (074b00c0b80000c0), where IR_S2_WORDS'
# reading (decision 8, 4e85) is guarded by WRBF clear.  IR_S2_WRBF_WORDS
# lifts that guard per word: rassy's 'ir' on the S2 bus with WRBF set too
# (INFERENCE, word-scoped; the value as 5433-5438 use it, the tag NOT
# discriminated).  Inert here; filled per run by ref/pu/f4_count.py
# (F4_STROP 'strop_ir', together with IR_S2_WORDS).
IR_S2_WRBF_WORDS = set()
# The same milestone: DSTF c ('++ rfar') addresses the A file by RFAR's low
# byte, as the instruction's register fields are bytes (INFERENCE: at
# string_operation's 5439 RFAR is the whole instruction word read by 5431's
# 'ir', and the byte is its z field; 5 bits or 8 NOT discriminated).
# Inert here; filled by ref/pu/f4_count.py (F4_RFAR_LOW_WORDS).
RFAR_LOW_WORDS = set()
# The same milestone: the ALU constant is EM2 where an S2 immediate (SC2F 9)
# also takes EM2 (one field feeding both, as ALU_CONST_EM1_SHARED_WORDS
# for EM1; INFERENCE).  At enqueue_goal_to_processor's 4c70 (R16 := R16 +
# EM2 1, ccc + 1, as enqueue_goal's 4c07 with YR #1) the constant and the
# YR immediate are both 1: EM2 vs YR NOT discriminated.  Inert here;
# filled by ref/pu/f4_count.py.
ALU_CONST_EM2_SHARED_WORDS = set()
# The same milestone: CCF 0f 'cancel' leaves MDR2 as it was (INFERENCE, as
# CANCEL_KEEP_MAR2_WORDS for MAR2): switch_on_non_vector's 24a1, the free
# of the REFo cell a bound REF went through (2497 MDR2 := MAR2, the cell;
# 24a1 cancel, MAR1 := it, MDR1 := R19; 24a2 R19 := MDR2, [MAR1] := the old
# head).  Inert here; filled by ref/pu/f4_count.py.
CANCEL_KEEP_MDR2_WORDS = set()


class _Poison(object):
    """A value with no meaning yet: COND formed by an unknown condition,
    or a memory read of a cell never written (absent_read_poison).  Any
    use raises Unmodelled (the caller checks with is_poison)."""

    def __init__(self, name='POISON'):
        self.name = name

    # copy.deepcopy / copy.copy keep the object itself (F4 fourth
    # milestone): POISON, STALE and UNKNOWN are tested by identity
    # (is_poison, is_stale), so a PU copied with copy.deepcopy (the
    # probes, f4_segments' projection) must hold the same singletons; a
    # clone would read as an ordinary value.  A _Poison is never changed
    # after it is made, so sharing it is the same copy.
    def __deepcopy__(self, memo):
        return self

    def __copy__(self):
        return self

    def __repr__(self):
        return self.name


POISON = _Poison()
# A register value the harness does not know (OURS): a scratch register
# such as R0d at execute, whatever the routine before left there.  It may
# be copied between registers and through the ALU (the result is STALE,
# as is a COND formed from it), but testing it, writing it to memory,
# addressing with it or comparing it with pimm.py raises or FAILs.  So a
# STALE value that reaches the end of a run is shown not to matter on
# that path.  (Distinct from POISON, whose ALU use still raises at once.)
STALE = _Poison('STALE')


# An ALU result whose input source is not decided (RULES
# ['as1f3_open_unknown']): it may only feed a condition or the alf latch,
# which become POISON.
UNKNOWN = _Poison('UNKNOWN')


def is_poison(v):
    return v is POISON


def is_stale(v):
    return v is STALE


# ---------------------------------------------------------------------------
# The rules.  Each entry: the rule, its label and the evidence.  The keys
# are the names injections perturb (check_pu.py); RULES is data so that a
# rule can be switched off and the run observed.
RULES = {
    # Operand-register selects (WRBF clear): 8 = the register in the
    # opcode's low bits, 9 = x, a = y, b = z.  8/9: MEASURED by mekbn
    # (put_atom/put_integer differ in one bit, section 10).  a = y,
    # b = z: INFERRED, decided at 318f (set_variable writes its REF to
    # opda, pimm.py i_set_variable reg[y]) and 31d7 (put_variable,
    # reg[y]); b at 3a69 (add's result to opdb, pimm.py i_add reg[z]).
    'opd_fields': {8: 'op', 9: 'x', 0xa: 'y', 0xb: 'z'},
    # TGIF: 1 stamps the tag immediate on what SD1 loads, 2 on the ALU
    # result (mekbn, VERIFIED / DERIVED).  3: INFERRED, both stamps with
    # the tag taken from EM2 (thesis p.144: "EM2 can also be the DST-Bus
    # tag immediate"), decided at 3193 (write_nil: EM1 = 20, EM2 = 02,
    # and the cell written must be ATOM 0, pimm.py i_write_nil).
    'tgif3_tag': 'EM2',
    # A write with bit 59 set stores MDR2.  INFERRED (section 16 left it
    # open): decided at 31d7 (put_variable: the cell must get the UNDF
    # that 31d6 put in MDR2; MDR1 holds the link just read) and 3001
    # (collect_value: the old head stamped VECT0x is in MDR2).
    'w59_mdr2': True,
    # A write stores the MDR as it stood before its own word (mekbn
    # WRITE_SAME_WORD False; section 16, VERIFIED on new_vector).
    'write_old_mdr': True,
    # U3 (2026-11-27, first session): the memory operation is rassy's
    # CCF value table (CCF_RASSY below), not the strobe bits read one by
    # one.  HELD-SOURCE: ptfdump.py pimmutil rassy --list, ccf/2 (@1b5b),
    # a 32-key switch on CCF (62..58); keys 0, 1, 2, 4, 5, 6, f name atoms
    # (nop, wait_mdr1, wait_mdr2, wait, undo, reset_TRB, cancel), the
    # others take one pool slot each through a relative 'pmi 29' operand
    # (slot = cell + 2 + c16): 03 -> 0076 ... 0e -> 007e, 10 -> 007f ...
    # 1f -> 008e, in the pool's order ', wait_mdr1 mdr2', 'read_TRB_top
    # mdr1', 'read mar1 mdr1', 'read mar2 mdr1', 'read mar1 mdr2', 'read
    # mar2 mdr2', 'read ++ mar1 mdr1', 'read ++ mar2 mdr2',
    # 'set_misc_command mdr1', 'write mar1 mdr1' .. 'write mar2 mdr2',
    # 'write ++ mar1 mdr1', 'write ++ mar2 mdr2', 'write_stack ++ mar1
    # mdr1', 'write_stack ++ mar2 mdr2', then unify_write, write_byte,
    # exec_misc_read, write_hword, exec_misc_write.  It agrees with the
    # bit reading (61 read, 62 write, 60 step, 58 MAR2, 59 MDR2) on 08-0c
    # and 10-14 and 17, and differs on 0d (read ++ mar2 MDR2), 15 (write
    # ++ mar2 MDR2), 16 (write_stack ++ mar1 MDR1), 0e and 0f (not memory
    # reads).  Decided at enqueue_goal's 4c05 / 4c06 (CCF 15): the cells
    # 13 and 14 of the record get MDR2 = R12 and R13, loaded the word
    # before (pseudo_pimm_microcode.md section 18 had left these two
    # writes against the bit reading); proceed's 2213-2214 read them back
    # as the priority and the foster parent.  'write_stack' is stored as
    # 'write' (INFERRED: the name, not its difference, is known).  Off
    # (the injection 'ccf_bits'): the bit reading.
    'ccf_rassy': True,
    # MCF (bit 18) with EM1 = 20 steps the structure pointer R02 by one.
    # INFERRED, decided at 31c7 (write_integer: one word, MCF, EM1 20;
    # pimm.py i_write_integer _sp += 1; set_integer 3182 has neither and
    # does not move sp) and 3193 (write_nil).
    'mcf_20_sp': True,
    # Switch for COND_RULES below (CNDF 9 / b: the tag compared with EM1 /
    # EM2).  In a free-list pop the word that takes the link into the head
    # register compares its tag with ATOMo, the refill's end marker
    # (3368), and the conditional end that follows goes on to the refill
    # (3378 / 337d) when they are equal.  Decided at 31fa/31fb
    # (put_vector_1), 31d1/31d2 (put_list), 318c/318f, 31d6/31d8.
    'cnd9_link': True,
    # R06 and R07 hold zero: {ATOMo, R06} is written where nil stands
    # (section 17), {UNDF, R07} where pimm.py writes UNDF 0 (31d6).
    # INFERRED (OURS as initial state).
    'zero_regs': (0x06, 0x07),
    # JMPF bit 26 (codes b, c, e) makes a page-relative or relative jump
    # conditional; codes 3, 4, 6 jump unconditionally whatever CNDF holds,
    # and their CNDF only forms COND for a later word.  INFERRED from a
    # measurement (ref/pu/readme/u1.md "Conditions"): the word after a JMPF
    # 3/4/6 word is zero or an explicit target in 47-83% of cases with or
    # without CNDF (image 2 and syspsi alike), after a b/c/e word in
    # 3-17%; all 23 self-jumping words of image 2 are c or e, 36 of 37 of
    # syspsi (ref/pu/measure.py, pinned).  Decided at 318c (set_variable:
    # JMPF 4 CNDF b must jump over set_marked_variable's words 318d-318e
    # to 318f).  This replaces mekbn.tested() (CNDF != 0) inside the
    # simulator; under it mekbn's flow pins move (measure.py
    # 'mekbn_under_bit26': the call/return separation improves).  Which
    # way a conditional b/c/e jump goes on COND is not decided: raises.
    'bit26_cond': True,
    # The timing of a conditional JMPF b/c/e/a (does it test the COND
    # its own word forms, 'same', or the previous word's, 'prev'?) is
    # 'prev' since U2's fifth session (INFERRED; the evidence below the
    # RULES dictionary, with CJUMP_TAKEN_ON); None raises, 'same' is the
    # injection 'cjump_same'.  A conditional JMPF 1
    # (end, return, jump) tests the COND the PREVIOUS executed word
    # formed: EXECUTED for ends by pu_smt (less_than / not_less_than
    # share a first word).  A word with CNDF 0 leaves COND as it was:
    # EXECUTED at put_variable 31d6-31d8 (31d6 forms COND with CNDF b,
    # 31d7 has CNDF 0, the conditional end 31d8 tests 31d6's COND and
    # matches pimm.py in both arms, the last-cell case included).  With
    # j1_cond_prev_strict (the injection 'cond_prev_strict') a COND not
    # formed by the very previous word raises, and put_variable stops.
    'cjump_time': 'prev',
    'j1_cond_prev_strict': False,
    # A conditional JMPF 1 (EM bit 1) with EM bit 0 set is taken when
    # COND is false.  INFERRED, decided at 31fb/31d2/318f/31d8: the
    # pop's end must be taken when the link is not the end marker.  With
    # EM bit 0 clear: RULES['j1_bit0_clear_true'] below (U2, decided at
    # the return 2050).
    'j1_bit0_false': True,
    # AS1F 3 with AS2F 0: the AS1 bus carries the constant EM2.  INFERRED
    # (thesis p.144: "AS1F modifies AS2F's meaning for constants"; open in
    # mekbn).  Decided at 3321 (the one-cell allocator loads R03 with it);
    # the words that load R03 (rassy's lc) this way carry EM2 13 beside
    # the one-cell list (3321, 3378) and 5 beside the two-cell list (332f,
    # 337b): 16 / 1 - 3 and 16 / 2 - 3, the refill's loop count for a
    # 16-word chunk (ref/pu/readme/u1.md "First routine that would not run").
    'as1f3_em2': True,
    # SC2F b, the "wide" immediate (704 words of image 2; layout open in
    # mekbn): the 10 bits EM2:EM3, zero-extended.  INFERRED.  Static
    # evidence: the 223 words whose wide value is 1a0 carry EM1 0 or a
    # TGIF 1/2 stamp tag (2071 {REFo, 1a0}, 2077 {INTo, 1a0}), so EM1 is
    # not part of the value where it is a tag.  Decided at 204b-204d
    # (start's heap-top routine: 1a0 + 4a is the parameter cell read;
    # the alternative EM1:EM2 reading, the injection 'wide_em1em2', reads
    # 1a + 4 and stops on memory never written).  A wide word whose EM1 is
    # non-zero and not a stamp raises (width UNKNOWN: 16 bits or 10).
    'sc2_wide': 'EM2:EM3',
    # U3 second session: a wide word whose EM1 MCF consumes (bit 18) is
    # EM2:EM3 too; EM1 is MCF's key there.  INFERRED (as the stamp case:
    # EM1 belongs to another field).  6 words of image 2 (EM1 07 x2, 01
    # x2, 08, 30); executed at 20a8 (YR := b8 with MCF EM1 07 reset_CGCF,
    # then 20a9 MAR1 := b8).  Injection 'wide_mcf_off' (u3_goals.py):
    # STOP at 20a8 in the boot.
    'sc2_wide_mcf': True,
    # U3d second step (2026-11-28): the same for a wide word whose EM1 the
    # condition select consumes (CNDF 7, EM1 the condition's number, pu
    # FLAG_CONDS): EM2:EM3.  INFERRED (as sc2_wide_mcf: EM1 belongs to
    # another field).  Executed at 4cf6 (execute's slow path: MDR1 := 70,
    # with COND := PMPF).  Injection 'wide_cndf7_off' (u3_goals.py).
    'sc2_wide_cndf7': True,
    # U3d second step (2026-11-28): a wide SC2F b word whose EM1 is not a
    # stamp and is consumed by no other field (no TGIF 1/2, MCF, CNDF 7)
    # reads the 10 bits EM2:EM3 too, EM1 ignored.  INFERENCE: the
    # allocator-by-size rows 3331 / 3334 / 3337 / 333a carry EM1 3, 4, 5,
    # 6 beside the same 1a0, each followed by a word stamping VECT3o ..
    # VECT6o (the row's own size), so EM1 there names the row, not part
    # of the value.  Executed at 3334 (suspend's many-variable path, 1d3a
    # 'call 3334'), as the table base 1a0 that 3335 adds the size to (the
    # run stops at that cell, 1a4, either way).  EM1 is free only with no
    # MCF and CNDF not 7 (those words keep sc2_wide_mcf / sc2_wide_cndf7).
    # Injections 'wide_em1_raise' (None: STOP at 3334) and 'wide_em1_16'
    # (16, the whole EM: twovar reads cell 11a4 instead, MOVED).
    'sc2_wide_em1': 10,
    'mcf_sub_flags': True,
    # U3 second session: ALU operation add_with_one (rassy's EM2 3) is
    # a + b + 1.  INFERRED from the name (HELD-SOURCE, mekbn.RASSY_ALU)
    # and decided at 3370, R1b's refill (3380 -> 336b-3375): the link it
    # makes, {REFo, MAR1 + 16 + 1} with MAR1 at the record's cell 15, is
    # the next record's cell 0, so the 8 records are 16-aligned and
    # chained.  Injection 'with_one_plain' (a + b): the links fall one
    # short (cell 15 of the next record) and the third pop's record is
    # misaligned (u3_goals.py, observed in its header).
    'alu_with_one': True,
    # U3 third step (2026-11-27): three more ALU operations by rassy's names
    # (mekbn.RASSY_ALU, HELD-SOURCE): reverse_sub is b - a; shift_right_32m
    # is a shifted right (logical) by 32 - b; shift_left is a shifted left
    # by b.  INFERRED from the names, and from PIMM.PARAM's comment on gsesh,
    # "Goal Stack Entry Table "GSET" Shift Count (16'20 - log2(Entry))"
    # (docs/pseudo_pimm_microcode.md): the wake path's 4d38-4d3e finds a
    # priority's entry as [b6] + (prio >> [b7]) << 2, computing 4d3b
    # MDR2 := 20 - [b7] (EM1 20, reverse_sub) and 4d3c MDR1 := prio
    # shift_right_32m MDR2.  NOT discriminated on the path run: the woken
    # goal's priority is 0 (its record's cell 13), so every reading gives
    # entry 0.  shift_left is enabled only at GSET_SHIFT_WORDS (4d3d):
    # proceed's empty arm 21b3 (U2's pinned stop, not this step's) keeps
    # raising.  Injections: 'reverse_sub_plain' (a - b), 'shr_by_b'
    # (shift by b): both change nothing on the path (recorded).
    'alu_gset': True,
    # U3e twelfth step: S1 select 0 is DR at DR_WORDS (read_dr), and 'cond
    # alf_*' reads the previous word's ALU flags at ALF_PREV_WORDS (both
    # INFERENCE, word-scoped; see the notes at DR_WORDS / ALF_PREV_WORDS).
    # Injections 'istr_unset', 'istr_bit15', 'alf_prev_off' (u3e_ipl.py).
    'dr_sreg': True,
    # shift_right_arithmetic at SRA_WORDS (the merger-replacement step);
    # False (injection 'sra_off', u3e_merger.py): it stops there again
    'alu_sra': True,
    'adf3_pair': True,
    'case_old_tdar': True,
    'alf_prev': True,
    # A conditional JMPF 1 with EM bit 0 CLEAR is taken when COND holds:
    # the static agent's INFERRED polarity (pu_microcode_inference.md 6.3
    # item 4, "EM bit 0 = 0 ends if the condition holds"), now EXECUTED on
    # a conditional return at 2050 (start's heap-top rounding, below).
    'j1_bit0_clear_true': True,
    # CNDF 2: COND := the ALU result (32 bits) is zero (rassy's alf_zero;
    # CNDF 5 is the static agent's eq).  INFERRED, decided at 204f-2052:
    # 204f MDR2 := hp & 15 forms COND, 2050 R1f := hp & ~15 and returns
    # if COND, 2051-2052 add 16.  The contract: the heap top start
    # leaves is the parameter rounded UP to 16 (never below it: the cells
    # below are in use).  Under 'not zero' (the injection 'cnd2_nonzero')
    # an unaligned top is rounded DOWN: FAIL.  Jointly with the polarity
    # above (the pair (zero, taken if COND) and (not zero, taken if not
    # COND) are the two that satisfy the contract).
    'cnd2_zero': True,
    # A read of a cell never written gives MDR the value POISON instead
    # of raising at once; any use of it (an ALU input, write data) raises.
    # OURS (the hardware reads whatever is there).  Needed at 34a2: the
    # word that reads [MAR1] where MAR1 holds the element itself, an atom
    # for append, not an address (the next words of a REF row read it;
    # row 3494 does not).  Off (the injection 'absent_read_raise'): the
    # old rule, a read of a cell never written raises at the read.
    'absent_read_poison': True,
    # JMPF 8 (bit 26 with kind 0) sequences as JMPF 0 (falls through) in a
    # word whose CNDF 7 is a dereference set-up (DEREF_SETUP): INFERRED,
    # admitted only in that combination (34a1); thesis printed p.144 (7)
    # says part of condition generation moved from CNDF to JMPF, so bit 26
    # may change what the set-up forms -- not decided, and every other
    # JMPF 8 word still raises.  The JMPF 0 / 8 twins (0517 / 051c with
    # EM1 2b, 0563 / 06bf with 2a) are both followed by a case_branch.
    'jmpf8_setup': True,
    # SC2F 1 with WRBF clear puts a field of the instruction register IR
    # on the S2 bus, not a register R01: the instruction's low 16 bits,
    # sign-extended, tag 0.  INFERRED (U2, 2026-11-27, third session).
    # Thesis printed p.129 (section 3.3.3.5): the S1 bus reaches every
    # register EXCEPT IR, the S2 bus reaches RF, WR and IR, and IR has
    # field extraction (rassy lists the extractions ir/8, ir/16, ir/24
    # and signed forms, binary_reverse_engineering.md section 3).  The
    # image agrees: 46 words read select 1 through SC2F and none of the 26
    # words that write select 1 (DSTF) is in a KL1 instruction routine
    # that reads it; the 8 label words 32f0-32ff add it to R04 (pc) and
    # jump to the label branch 2447 (pimm.py: pc + 2 + sx16(c16)), and
    # wait_vector (3a03, 3a06, 3a0b) subtracts it from the vector's
    # length (pimm.py: c16).  The width per instruction is NOT decided:
    # put_reused_structure is r_r_c8 (n = z), so where its y field is not
    # zero the c8 and c16 readings differ and the read raises
    # (setup.IR_C8).  Executed at 31ec (append's y is 0); the value is not
    # used on the path run (MDR2 is loaded and the routine ends): NOT
    # discriminated.  Off (the injection 'sc2f1_reg'): the old reading,
    # a register R01 never set, raises at 31ec.
    # U2 eighth session: the field is chosen by EM2 & 15, by rassy's
    # ext_ir/2 (@2e72, HELD-SOURCE: a switch on EM2 & 15 whose arms name
    # the pool's '/ ir 16', '/ ir 24', '/ (>> ir 16) 16', ... in order;
    # sc2f/8's arm 1 sets em2_not_free and does not test WRBF): EXT_IR
    # below.  It decides the width: 31ec (put_reused_structure, r_r_c8)
    # carries EM2 4 = ir/8 (c8); the label word 32f0 9 = ir/s16 (pimm.py
    # sx16(c16)); wait_vector 3a03 / 3a06 1 = ir/16 (c16); enqueue_goal
    # 4c00 (WRBF set, the old reading W01) 6 = (ir >> 16)/8, the x field
    # (the arity).  Census of SC2F 1 loads (image 2), EM2 & 15: 1 in 4,
    # 4 in 3, 5 in 1, 6 in 18, 7 in 5, 9 in 22.  'c16s' (the old reading)
    # is the injection 'ext_ir_off'.
    'sc2f1_ir': 'ext_ir',
    # U3e fourteenth step (2026-12-03): SC2F 2 on the S2 bus = rassy's
    # 'dpt_ir' (sc2f/8 @24b7, its key-2 clause 25b3-25b6: 'get r6, dpt_ir';
    # key 3 25b7 'dpt_ir_pull'; HELD-SOURCE names, the clause not testing
    # WRBF).  Read as the instruction's second cell, the word after IR in
    # the instruction stream (INFERENCE: the six two-cell instructions'
    # routines, set_constant 3180, write_constant 3191, put_constant 31ca,
    # read_constant 3437, get_constant 3860 / 3869, wait_constant 39c0 /
    # 39c8, each take it at their first word as the constant, and their
    # exits make R04 := R04 + 2, u2_append.END_WORD_R04's two-cell half;
    # pimm.py's i_put_constant takes cells[pc + 1]).  Census (image 2,
    # WRBF clear, an S2 destination): 20 words, those plus 0c07, 4c5e,
    # 4c6b, 4cad.  The old reading was R02 (select 2 as a register).
    # Injection 'sc2_dpt_ir_off' (u3e_ipl.py).
    'sc2_dpt_ir': True,
    # U3e fifteenth step (2026-12-03): SC2F 3 with WRBF clear = rassy's
    # 'dpt_ir_pull' (sc2f/8 key 3, HELD-SOURCE name): the instruction's
    # second cell is pulled into IR, so that a later 'ir' read (SC2F 1,
    # rassy '/(ir, s16)') takes its fields.  INFERENCE: switch_on_non_vector
    # x, label is two cells (the label in the second, kbndis r_r_c16_i);
    # its non-vector rows 2405 / 2417 pull, and 24ba makes XR + the IR's
    # signed low 16 bits, 24bb R04 := it: the label pimm.py takes
    # (pc + 2 + c16 of the second cell) only if the pull replaced IR.
    # Executed at u3e_ipl 413 (a string, 2416 -> 24bc -> 2417 -> 24ba).
    # Injection 'dpt_ir_pull_off' (IR kept: FAIL 413, R04 from the first
    # cell's low half).
    'sc2_dpt_ir_pull': True,
    # U3e seventeenth step (2026-12-04): the pull with WRBF set too, at
    # PULL_WRBF_WORDS (below).
    # CNDF 7 with EM1 29: COND := the MRB (tag bit 0) of the ALU's AS1
    # input is ON.  INFERRED (U2, 2026-11-27, third session).  Decided at
    # 31ec-31ed (put_reused_structure's 'other' row, MDR1 = the
    # dereferenced structure pointer): 31ed ends (x and R02 := the
    # pointer: the structure reused in place) when COND is false
    # (j1_bit0_false), and falls to 31ee (the allocating arm: a call to
    # 31a1, then 31f0 jumps to put_list) when it holds.  The contract: a
    # structure whose pointer has its MRB on is shared and must not be
    # reused in place; one with its MRB off is single-referenced and is
    # reused (TR-466 4.2: "When the input cons cell is single-referenced,
    # it can be reused as the new output cons cell"; thesis printed p.138,
    # Fig. 3-23: the S stage tells the E stage whether the data reached
    # is collectable).  pu_smt (contract 'reuse_kl1') eliminates every
    # value relation, 'never' and 'always' and keeps the MRB test up to
    # the global end polarity, as for CNDF 5.  Static support for an
    # MRB test on the AS1 input: 0ac9-0acb and 0ace-0ad0 form it from
    # MDR2 alone and then stamp EHOOKo or EHOOKx (EUNDFo or EUNDFx) by
    # it.  Not decided: whether the S stage's chain report (SRP: every
    # MRB in the chain off) takes part; append's operand is held directly
    # (no REF), where the two agree.  Injection 'em1_29_off' (COND = MRB
    # off): append's instruction 4 STOPs at 31ee (MCF with EM1 08), the
    # LISTx side case ends at 31ed (a shared list reused: FAIL).
    'em1_29_mrb': 'on',
    # CNDF 7 with EM1 28 (U3 third step, 2026-11-27): COND := tag bit 0 of
    # the word's S1-bus value.  rassy's cndf_others arms 28 and 29 both
    # build 'cond tag0' (asm/ptfdump.py pimmutil rassy --list @34c6-34d8;
    # they differ in one small operand, 2 against 3, not resolved),
    # HELD-SOURCE for 'tag bit 0'; 29 is the AS1 input's (em1_29_mrb).
    # INFERRED that 28 reads the S1 bus.  Formed at suspend's 1c0e, on R13
    # (the foster parent, {FPREC, record}: bit 0 set), tested by 1c0f's
    # JMPF c ('goto if not cond'): clear, 1c12 re-stamps R13 FPREC (both
    # arms leave R13 the same).  Discriminated at 1c66 (tag0 of R18, the
    # noted {REFx, X}) tested by 1c80 (JMPF 1 'jump 2209 ?'): set, 1c81
    # rewrites the hook {HOOKx, record} over 1c80's {HOOKo, record}.  The
    # injection 'em1_28_false' (COND false): FAIL at suspend, X left
    # {HOOKo, record}.  A word with no S1 value keeps COND_UNKNOWN (POISON).
    'em1_28_s1_mrb': True,
    # U3 third step: a CNDF 7 EM1 28 word with an SC1F and no SD1F reads the
    # S1 bus for the condition alone, as CNDF 8 / a / c do ('read R18' in
    # mekbn's RTL).  INFERRED.  Run at suspend's 1c66 (cond tag0 on R18,
    # the noted variable's pointer; the word's JMPF 3 case_branch takes
    # its TDAR from 1c65's case_tag_setup mdr2 5 on [variable], EM1 3b
    # free in a JMPF e word, whose target is EM2:EM3 page-relative).  The
    # COND it forms is tested at 1c80 (RULES['em1_28_s1_mrb']).  Injection
    # 'em1_28_read_off': STOP at 1c66 (CNDF 7 EM1 28 with no ALU operation).
    'em1_28_s1_read': True,
    # AS1F 2 puts YR on the AS1 bus.  INFERRED (U2, 2026-11-27, fifth
    # session).  AS1F is in SD1F's numbering (MEASURED, mekbn), whose
    # value 2 is yr in rassy's adder-source table (0 nop, 1 xr, 2 yr,
    # 4 mdr1, 5 mdr2, 6 mar1, 7 mar2; binary_reverse_engineering.md
    # section 3), and the thesis (printed p.126, psi_microword.md 3b) has
    # XR, YR, MDR1/2 reach AS1.  Static: of 446 words with AS1F 2 and
    # AS2F 0, 157 are ALF 3 operations on it alone (shift_left,
    # shift_right_32m by EM2), 112 copies (MAR1 <- as1_2 ...).  The ALU
    # reads YR as it stood before the word (the existing 'old' rule for
    # every ALU input: 0306 'YR <- #1; W1d <- as1_2 - 0' with a zero test
    # is a test of the old YR).  Executed at 4cc0 (execute: R15 := YR,
    # not compared).  Off (the injection 'as1f2_off'): raises.
    'as1f2_yr': True,
    # CNDF 3: COND := the ALU result is negative (bit 31).  INFERRED from
    # rassy's short condition table, in the class's order 'cond carry',
    # 'cond zero', 'cond sign', 'cond same_tag', 'cond equal', 'cond
    # lc_one', read as CNDF 1..6: 2 (zero, RULES['cnd2_zero'], decided at
    # 204f-2052), 5 (eq, pu_smt) and 6 (the counted loops on lc,
    # ref/pu/readme/u1.md "Conditions") fit it independently.  Executed at 4cc1 on a
    # STALE input, where nothing tests it (cjump_time 'prev'): NOT
    # discriminated.
    'cnd3_sign': True,
    # CNDF 2 / 3 in a word with no ALU operation (no AS1F input, no ALF):
    # the ALU's output is then 0 (0 + 0), so CNDF 2 (zero) is true and
    # CNDF 3 (negative) false.  INFERRED.  U3 third step: switch_on_non_list's
    # through-pointer rows 5-7 (3314 CNDF 3, 3318 CNDF 2, 331c CNDF 3, the
    # S stage's chain reports, setup.S_CHAIN_ROW) differ from row 4 (3310,
    # CNDF 9 on MDR2) in CNDF only and carry no ALU input; their next word
    # (3315 / 3319 / 331d) is a JMPF 1, whose CNDF is the special jump's
    # kind, so the COND reaches 2440's JMPF e ('goto long if not cond' to
    # 2461, the non-list end).  Decided at the resumed goal's
    # switch_on_non_list on X, now {ATOMx, 0} through {REFx, X} (row 5,
    # 3314): pimm.py's next instruction is the label (6655), as for a
    # directly held nil (3310's COND false), which COND false gives;
    # true would take 2441 (a cell given to the R19 list: row 6, both
    # reports set, Fig. 3-23's collectable case, has CNDF 2).  At the
    # first visit (X unbound, row 5) 2444 forms a new COND first.
    # Injections 'cnd_noalu_poison' (POISON, the first reading: STOP at
    # 2440) and 'cnd_noalu_raise' (raises at 3314).
    'cnd_noalu_poison': 'zero',
    # SUSP_FLAG_OPS (U3 third step): which pairing of rassy's names the
    # MCF 06 / 07 / 0e / 0f words write; None: recorded only, as before.
    'susp_flags': 'usage',
    # JMPF 8 sequences as JMPF 0 in a word whose CNDF 7 selects a flag
    # condition (FLAG_CONDS): INFERRED, as RULES['jmpf8_setup'], and
    # admitted only there (4cc2, interrupt_all; what bit 26 adds to the
    # condition is not decided).  Off (the injection 'jmpf8_flag_off'):
    # raises at 4cc2.
    'jmpf8_flag': 'goto',
    # JMPF 2 (4-bit; S10, open until now) is a case_branch with a short
    # base: target = (upc + EM3, EM3 signed as in JMPF 4) | TDAR.
    # INFERRED (U2, 2026-11-27, sixth session).  rassy's jmpf table
    # (asm/ptfdump.py pimmutil rassy --list, predicate jmpf/9 @2a5c, a
    # 16-way switch on the JMPF value): arm 2 names 'base' and
    # 'case_branch' and formats its operand with short/3, the form arm 4
    # ('goto', the relative JMPF 4) uses; arm 3 names 'base' and
    # 'case_branch' with long/4 and em2_not_free (the page-relative
    # JMPF 3 case_branch, S8).  HELD-SOURCE for the kind; the base
    # arithmetic is JMPF 4's (mekbn J4_SIGNED).  Static: of the 16 JMPF 2
    # words of image 2, 15 put upc + EM3 on a 16-word boundary (all but
    # 0207: 0202), where 1 in 16 would by chance; e.g. 2447 -> 2440,
    # 2455 -> 2450, 31a1 -> 31a0 (the base 31a3's JMPF 3 also uses),
    # 2425 -> 2420, 2437 -> 2430, 2401 -> 2400, 323c -> 3240, 327c -> 3280.
    # EM2 is free (an ALU operation in 6 of the 16).  The TDAR it ORs in
    # is the S stage's multiway set-up (setup.S_TDAR) when no E-stage
    # set-up precedes it.  Executed at 2447 (switch_on_non_list on nil:
    # 2440 | 0).  Injections: 'jmpf2_off' (raises), 'jmpf2_unsigned'
    # (EM3 unsigned: 2447 -> 2450).
    'jmpf2_case': 'signed',
    # U3e fifteenth step (2026-12-03): the TDAR a JMPF 2 case_branch ORs
    # in is five bits, not four: base | TDAR with base & 31 & TDAR clear
    # (before: TDAR over f raised).  INFERENCE from held words: the TGT
    # column switch_on_non_vector takes (TDPF 4, column 3) holds the even
    # codes 02-1c (strings 0e/0f -> 16, nil and floats -> 02, VECTn -> 06
    # + 2n), and 2400's table answers every one: 2416 / 2417 are 2404 /
    # 2405 word for word (the non-vector row: read A[x], jump 24bc / 24ba),
    # 2408-2413 the VECTn rows.  Executed at u3e_ipl 413 (a string, 2416).
    # Injection 'jmpf2_tdar4' (the old four-bit check: STOP 413 at 2401).
    'jmpf2_tdar5': True,
    # ALF 3 with EM2 20 / 30 (ALF 2 returns before it: RULES['alf2']; no
    # ALF 2 word has them): the MRB off / on operations, the result
    # the AS1 input with its tag's bit 0 cleared / set.  rassy's
    # special_operation/4 (@3030, a switch on EM2): 0 '+', 2
    # add_with_carry, ... 15 shift_right_arithmetic, 32 (20) 'mrb_off',
    # 48 (30) 'mrb_on' (HELD-SOURCE for the names; the value passing
    # unchanged is INFERRED).  Executed at 2447 (MDR2 := mrb_off(MDR1),
    # then 2440 writes it to x: nil stays {ATOMo, 0}).  Injection
    # 'mrb_swapped' (20 = on): the firmware writes A0 := {ATOMx, 0}, FAIL.
    'em2_mrb': {0x20: 'off', 0x30: 'on'},
    # U3e (2026-11-30): ALF 2 is not ALF 3.  Every special operation the
    # pinned runs had executed (18 words: 3370 .. 4d3d, 2447, 09d0, 0a5c)
    # is ALF 3; the first ALF 2 words met are 4c52 / 4c53
    # (enqueue_goal_external's entry-table walk, ref/pu/u3e_ipl.py).  Read
    # as ALF 3's rassy table they take the slot word {INT, 10001} (a count
    # and an offset, both 1) whole: lc := 10002 and MAR1 += 10001, a
    # 65537-turn loop off the table.  The image's census also differs
    # (ALF 2: EM2 0-10, mostly 0, 1, 2, 4, 7; ALF 3: mostly 8, 9, c, e,
    # 20, 30).  So an ALF 2 operation is undecided and stops (False); True
    # restores the old reading (ALF 2 read as ALF 3), the injection
    # 'alf2_as_alf3' (u3e_ipl.py).
    'alf2_as_alf3': False,
    # U3e, second step (2026-11-30): ALF 2 decoded.  rassy (HELD-SOURCE,
    # ptfdump.py pimmutil rassy --list): set_up_alf/5 (@d34) passes ALF
    # (bits 28-27), EM1 and EM2 (bits 9-4) to alf/7 (@2a05), a switch on
    # ALF whose arm 3 alone calls special_operation/4 (@3030, ALF 3's
    # table).  Arm 2 is five clauses on EM2: 0 and 20 print
    # 'tag_to_value', 10 and 30 'value_to_tag', every other EM2 goes to
    # byte_operation/3 (@2f3c), one operand: 1 '/16', 2 '/24', 3 '>>16
    # /16', 4 '/8', 5 '>>8 /8', 6 '>>16 /8', 7 '>>24 /8', 8 'prior', 9-f
    # the same with s16 / s24 / s8 (signed); 11-1f as 1-f, 2x / 3x
    # wrapped in mrb_off / mrb_on.  Keys 1-7, 9-f are ext_ir/2's
    # numbering arm for arm (EXT_IR, executed at 4c00, 32f0), so ALF 2
    # is a field extract of the AS1 input by EXT_IR.  Census (image 2):
    # all 438 ALF 2 words have AS2F 0 and AS1F XR / MDR1 / MDR2 / MAR1
    # / MAR2, EM2 only 0-c and 10 (ALF 3: 2-f, 19, 20, 30, 34).
    # 'byte_operation': EM2 1-7, 9-f executed (ALF2_FIELDS); the result
    # tag is AS1's or the TGIF stamp, as for every ALU word (INFERENCE,
    # rassy prints no tag).  EM2 0 / 10 (tag_to_value / value_to_tag),
    # 8 (prior), anything above f or with an AS2 input still stop.
    # Executed at 4c52 (lc := MDR1 >> 16, the slot's count) and 4c53 /
    # 4c57 / 4c59 (s16 of MDR1, the offset).  False (injection
    # 'alf2_off'): every ALF 2 word stops, the old reading.
    'alf2': 'byte_operation',
    # JMPF 9: a call taken "if cond" (rassy's jmpf/9 arm 9: 'call',
    # em1_not_free and em2_not_free, the absolute 16-bit form of arm 5,
    # and the 'if cond' constant; CJUMP_TAKEN_ON's evidence).  INFERRED
    # (HELD-SOURCE for the kind).  Until the eighth session only the arm
    # not taken was modelled; the taken arm's target is now decided
    # (RULES['jmpf9_vlong'] below).  Executed at
    # 38b1 (get_value's row 4: the S stage's COND, x not UNDF, is false).
    'jmpf9_call_if': True,
    # U2 eighth session: the taken arm's target is the absolute 16-bit EM
    # (HELD-SOURCE: rassy jmpf/9 arm 9 prints its target with vlong/2
    # (@32da), convert_to_hex_atom of the whole EM, as arm 5 (JMPF 5, the
    # absolute call mekbn reads) does; the page-relative arms 6, 7, a, b,
    # e, f use long/4 (@32cd: upc & fc00 | EM2 << 4 | EM3)).  Static: of
    # the JMPF 9 words around proceed, 21b8 carries EM 6c21 (the trap,
    # outside image 2), 217b / 220b 21b2 and 2210 21b5 (in-page either
    # way).  Executed taken at 217b (proceed's empty arm with crr
    # exhausted), where both readings land on 21b2: the target reading
    # is HELD-SOURCE plus the static 21b8 -> 6c21, NOT discriminated by
    # execution.  Injection 'jmpf9_taken_raise' restores the old raise.
    'jmpf9_vlong': True,
    'jmpf9_cndf': True,             # pu.cndf_free
    # JMPF f: a page-relative call taken if NOT cond (rassy jmpf/9 arm f,
    # 'call' long and the 'if not cond' pool slot, as arm b is 'if cond';
    # CJUMP_TAKEN_ON's evidence).  HELD-SOURCE (the kind).  Executed at
    # 2215 (proceed's dequeue: call 2250 unless the next goal's cell 14
    # equals R13, the current foster parent), not taken.
    'jmpf_f_call_ifnot': True,
    # U3d second step (2026-11-28): JMPF d, an absolute call taken if NOT
    # cond.  HELD-SOURCE (the kind): rassy's jmpf/9 arm d (@2b40-2b4b)
    # names 'call', marks em1_not_free and em2_not_free and prints the
    # target with vlong/2 (@32da), as arms 5 and 9; its 'pmi 49' operand
    # (@2b41) is the 'if not cond' pool slot (arms c-f, CJUMP_TAKEN_ON's
    # evidence).  INFERRED: the target is the whole EM, as JMPF 9's
    # (RULES['jmpf9_vlong']).  Executed at proceed's 217d (crr exhausted,
    # 217c's PMPF reset under the boot's entry): taken, to 219b.
    # Injection 'jmpf_d_off' (u3_goals.py): STOP at 217d.
    'jmpf_d_call_ifnot': True,
    # U3 (2026-11-27, first session): JMPF 8 in a word that forms no
    # condition of its own (outside jmpf8_setup / jmpf8_flag) is a short
    # goto taken if COND, COND as the word before left it.  HELD-SOURCE
    # for the kind: rassy's jmpf/9 arm 8 (@2afb) names 'goto' and formats
    # its operand with short/3 (@7ef), as arm 4 (the relative JMPF 4,
    # mekbn J4_SIGNED: upc + EM3, signed), and takes the pool slot 00af
    # 'if cond' (CJUMP_TAKEN_ON's evidence).  INFERRED that COND is the
    # previous word's (the cjump_time 'prev' rule).  Executed at 4c01
    # (enqueue_goal): 4c00 forms COND := slit_check (CNDF 7 EM1 19,
    # FLAG_CONDS), and 4c01 goes to 4c08 (XR := R16, YR := R0d, a shift:
    # the priority-bit path, as execute's 4cc5) when it holds; with the
    # flag clear it falls through to the trailer 4c02-4c07.  Off (the
    # injection 'jmpf8_goto_off'): raises at 4c01.
    'jmpf8_goto_if': True,
    # U3 third step (2026-11-27): the same short goto 'if cond' in a JMPF 8
    # word that also forms a condition of its own, CNDF 2 (JMPF8_GOTO_CNDF):
    # the goto tests the COND the word before formed (cjump_time 'prev', as
    # every conditional jump here) and the word's CNDF forms the next one.
    # rassy's arm 8 is 'goto' short 'if cond' for every JMPF 8 word
    # (HELD-SOURCE, the kind); the timing INFERRED.  Decided at 3a3c (the
    # second noting's goto to 3a41 on SUSPF, formed at 3a33; its CNDF 2
    # forms 'R18 = the variable' for 3a41's conditional end).  Off (the
    # injection 'jmpf8_cndf_off'): raises at 3a3c.
    'jmpf8_goto_cndf': True,
    # Tension, recorded not resolved: rassy's arm 8 covers EVERY JMPF 8
    # word, but 34a1 (jmpf8_setup) and 4cc2 (jmpf8_flag) still fall
    # through unconditionally here; on the paths run their COND would
    # have to be false for the two readings to agree.  F4 twenty-third
    # milestone: resolved for 34a1 in the counted run (JMPF8_SETUP_GOTO_WORDS,
    # filled by f4_count 'rv_shared_jmpf8': the goto taken when R02's MRB
    # is on); this default still falls through.
    # U3 (2026-11-27, first session): a register select d (SC1F, SC2F,
    # DSTF) with WRBF set names the register-file entry R(10 | EM1), EM1
    # 0-f, not a work register "W0d".  INFERRED from the image (no rassy
    # arm read: sc1f/7's arm d sits with arms 8-b, not decoded here):
    # the four such writers carry EM1 0, 9, b, 2 (21e4 after a call of
    # 3349, the R1b pop, as 202f R10 := MDR1; 0d93 a list push shaped as
    # 216c-216d), and at the words run no other field of the word uses
    # EM1.  Decided at enqueue_goal's 4c01 (EM1 5): MAR1 := R15, so that
    # 4c02 is R15 := R15 - 1 as proceed's 216d and execute's 4cc0 (before,
    # "W0d" was never set and the run stopped).  Held-out, read not run:
    # the refill's 3365 / 3366 (EM1 0f) take MAR1 := R1f, the heap
    # pointer, the cells a refill would carve.  EM1 10-3f raise, and so
    # does a word where another field also
    # consumes EM1 (em1_other_use: TGIF 1 / 2, CNDF 7, MCF, an EM1 or wide
    # S2 immediate, an EM jump target).  Counter-evidence kept: of the 99
    # words, 14 also use EM1 elsewhere (0517, 0ab4-0abc, 1989, 357c, 3c39,
    # 4172, 4c5f, 63d6, 75a4, 79c9 by CNDF 7 / MCF / SC2F 8), where the
    # reading would double-use the field.  F3 (C), 2026-12-05: of those,
    # 0517, 0ab4-0abc, 1989, 357c, 4172, 4c5f and 63d6 are S2 selects
    # (SC2F d, WRBF set): rassy's sc2f/8 prints EM3 there, an immediate
    # (RULES['s2_imm_wrbf'], decided at 4c5f and word-scoped there), so
    # 8 of the 14 counter-examples are not this reading's at all: support
    # for R(10 | EM1) being a DSTF / SC1F reading.  Off (the injection
    # 'wsel_d_off'): W0d again.  Census: 53 of the 99 select-d words
    # are admitted (EM1 0-f, no other EM1 consumer).
    'wsel_d_em1': True,
    # U3d (2026-11-28): a register select d (DSTF, SC1F) with WRBF CLEAR
    # names the work register W(EM1), EM1 10-1f, where pu.py read R0d
    # before.  INFERRED.  Census of image 2 (scratch, every word): of the
    # DSTF-d words with WRBF clear, 47 of 47 carry EM1 10-1d (34 admitted:
    # no other EM1 consumer); of the SC1F-d words with WRBF clear, 151 of
    # 152 carry EM1 10-1f (122 admitted; 32d2: EM1 09); with WRBF set, all
    # 4 DSTF-d and 62 SC1F-d words carry EM1 0-f (wsel_d_em1).  So select
    # d is a register named by EM1, the bank by WRBF.  Executed through
    # this branch (every harness): 3894 (get_bound_value row 5: W18 :=
    # MDR2, the value y, which 0c0a reads back as W18 after the call) and
    # 3375 (the boot's refill: W1c, read into w2, unused).  Read, not
    # run: 3888 / 388a (row 4), 0cf8 (W1d, which 3889 writes).  EM1 under
    # 10 raises.  Off (the injection 'wsel_d_w_off'): R0d again.
    'wsel_d_w_em1': True,
    # U3d third step (2026-11-28): a word that loads the MAR its CCF also steps
    # (write_stack, CCF 16, with DSTF MAR1) leaves the load in the MAR: the
    # step is lost.  INFERENCE (the sized refills' loop 3367, MAR1 := W1d,
    # the next record, while [MAR1++] := MDR1 writes the link into the
    # record's cell 0: with the step winning, the link of a size-N record
    # would land in its cell 1 and the chain's next record one cell on).
    # For size 1 (R19's refill) both readings agree.  Executed at 3367 and
    # 3369 in start's refills (2063-206f).  Injection 'step_over_load'
    # (u3_goals.py, the step wins): see the header there.
    'ccf_load_over_step': True,
    # U3d third step (2026-11-28): CNDF 1, rassy's 'cond carry' (HELD-SOURCE: the
    # name, first of the short condition table, as 'cnd3_sign' says).  For
    # a subtract a - b the carry of a + ~b + 1, i.e. a >= b unsigned
    # ('carry'), or its complement, the borrow ('borrow').  NOT DECIDED:
    # rassy gives the name only, and at 1d94 (calculate_priority_from_
    # minimum's multiply set-up, 1d92-1d9c: VPIM's kblt_b_calculate_
    # priority_from_minimum, klb_body_blt_cont.psl.c, multiplies (max -
    # min) >> 12 by the ratio) both readings reach 1d9d, the multiply
    # loop's first shift_left (unmodelled there), 'carry' through 1d9a
    # (1d95 before U3d's third step),
    # 'borrow' through 1d9a: the run does not tell them apart.  None
    # raises (the pinned stop); the probes are u3_goals.py's injections
    # 'cnd1_carry' and 'cnd1_borrow'.
    'cnd1_carry': None,
    # U3e sixth step (2026-12-01): CNDF 1 decided as 'carry' (a >= b
    # unsigned after a subtract, the Am29332's no-borrow) at the words of
    # CND1_WORDS only: b_shift_left's range check 2981 (as1_2 - YR, the
    # count against 32; 2982 goes to the exception exit 29c3 on COND).
    # INFERENCE, DISCRIMINATED in u3e_ipl instruction 79 (count in range:
    # 'carry' ends with pimm.py's result, 'borrow' takes the exception
    # exit: FAIL 79).  Kept word-scoped: 1d94 (prio) stays the open stop.
    # Injections 'cnd1_2981_borrow', 'cnd1_2981_off' (u3e_ipl.py).
    # U3e eighth step (2026-12-01): also new_vector's 1e7e, [(10 : 42)] -
    # size (1e7f's JMPF e takes the exception, YR 8, on no carry).  The
    # same reading, INFERENCE; discriminated only with the limit (u3e_ipl
    # VECTOR_LIMIT): 'nv_cnd1_borrow', 'nv_cnd1_off'.
    'cnd1_scoped': 'carry',
    # U3 third step (2026-11-27): a page-relative JMPF 3 / 6 / 7 / b / e / f
    # (rassy jmpf/9 prints their target with long/4, @32cd: upc & fc00 |
    # EM2 << 4 | EM3, HELD-SOURCE) leaves EM1 to the other fields:
    # em1_other_use no longer counts the jump.  Static evidence in the
    # path run: 3377 (JMPF 6) stamps with EM1 (TGIF 2), 1c65 (JMPF e)
    # carries case_tag_setup mdr2 5 in EM1, which 1c66's case_branch
    # uses.  Decided at the wake path's 4d1b (JMPF 7 call 4d3a, select d
    # with EM1 2: MDR1 := R12, cpr, the current priority, for the second
    # GSET entry).  Census: the select-d words admitted rise from 53 of
    # 99 (RULES['wsel_d_em1']'s count) by those with such a jump.
    # Injection 'long_em1_busy': STOP at 4d1b (select d not decided).
    'long_em1_free': True,
    # the same for the WRBF-clear select d at LONG_EM1_FREE_W_WORDS (below)
    'long_em1_free_w': True,
    # U3 third step: ADF 2 ('w2' in mekbn's RTL) is YR.  INFERRED.  Decided
    # on the wake path (enqueue by priority, 4d1a-4d1e): 4d1a / 4d1b call
    # 4d38 / 4d3a for the GSET entry of the woken goal's priority (its
    # record's cell 13) and of the current one (R12, cpr); 4d1b's ADF 2
    # keeps the first entry while 4d3a-4d3e compute the second, 4d1c
    # (CNDF 2) forms 'MDR1 - YR = 0', the two entries equal, and 4d1d's
    # JMPF c then falls to 4d1d-4d1e, the push onto R14 (gsp, the current
    # queue: cell 15 := old R14, R14 := {HOOKo, record}); otherwise 4d1f-
    # 4d23 push onto the GSET entry in memory and mark W1f.  With ADF 2
    # writing no register, YR is still b7 at 4d1c and a goal of the
    # current priority goes to the GSET entry, which R14 caches: the two
    # diverge.  ADF 2 may not write MAR1: 4d3a reads [MAR1] as the shift
    # count, MAR1 = b7 where 4d3d's '[MAR1++]' left it (so not SD1F's
    # pair MDR1 + MAR1, RULES['sd1_pairs']).  Injections 'adf2_none'
    # (the GSET path) and 'adf2_pair': observed in u3_goals.py.
    'adf2': 'yr',
    # U3 third step: SC2F e (with WRBF) reads the first-bank register
    # R(10 | EM2).  rassy's sc2f/8 arm e (@2675-2705) is a 16-way switch on
    # one operand naming cgp, ap, cpr, cfpp, gsp, crr, ccc, ssp, sst, fvp,
    # flp, fgp, fwep, fwip, rcnt, hp (the R10-R1f names), each arm
    # marking em2_not_free: HELD-SOURCE for the names and that EM2 is the
    # field; INFERRED that the operand is EM2's value (as select d's
    # R(10 | EM1), RULES['wsel_d_em1']).  mekbn's RTL printed 'W0e'.
    # Census: 56 SC2F e words with an S2 destination, 16 with WRBF (the
    # others keep their old reading).  Decided at the wake path's 4d1c
    # (EM2 4: MDR1 := R14, gsp, the ready queue) and read, not run, at
    # 1d28 (EM2 8: YR := R18, sst, the end of the many-variable walk).
    # Injection 'sc2_e_off': STOP at 4d1c (read of W0e, never set).
    # (Corrected U3e ninth step: the arm is a 32-way switch on EM2, below.)
    'sc2_e_em2': True,
    # U3e ninth step (2026-12-01): SC2F e with WRBF CLEAR reads the work
    # register W(EM2), EM2 10-1f.  rassy's sc2f/8 arm e (@2675-2794,
    # asm/ptfdump.py pimmutil rassy --list) is a 32-way switch: each
    # clause tests r0 = e and r3 (EM2; set_up_sc2f/3's argument order
    # SC2F, WRBF, EM1, EM2, EM3) = 0 .. 1f, names cgp .. hp for 0-f and
    # wr10 .. wr1e, pstr for 10-1f, marks em2_not_free, and tests no WRBF:
    # HELD-SOURCE for the names and the field.  INFERRED that WRBF picks
    # the half: census of image 2, the 16 SC2F e words with an S2
    # destination and WRBF set all carry EM2 0-f, the 40 with WRBF clear
    # all carry EM2 10-1f (none em2_busy), as select d's W(EM1) /
    # R(10 | EM1) (RULES['wsel_d_w_em1'], 'wsel_d_em1').  pu.py read R0e
    # before (sel_name's default).  Decided at new_vector's 1e85 (EM2 19:
    # MDR1 := W19 = {VDESC, body}, 1e83's, the vector header's first word
    # as kbnheap.kl1 116-124 writes it; R0e there held the boot's 202e
    # constant {INTo, 10}, the eighth step's 'header word').  Injection
    # 'sc2_e_w_off' (u3e_ipl.py): R0e again.
    'sc2_e_w_em2': True,
    # U3e ninth step (2026-12-01): SC2F 4-7 with WRBF CLEAR read the
    # operand registers A[op], A[x], A[y], A[z].  rassy's sc2f/8 keys 4-7
    # (@253b-2541 -> 25bb-25e1) are two clauses each, on WRBF 0 / 1, that
    # take pool slots a3-aa (slot = cell + c16, kl0.read_pool, k - 13):
    # '@ r0', '@ r1a0', '@ r1', '@ r1a1', '@ r2', '@ r1b0', '@ r3', '@ r1b1'
    # (HELD-SOURCE), the names dstf/5 gives its selects 8-b, which pu.py
    # reads as A[op / x / y / z] (RULES['opd_fields'], decided at 318f,
    # 31d7, 3a69): on the S2 bus selects 8-c are immediates
    # (RULES['sc2_imm']), and the operand registers sit at 4-7.  INFERRED
    # (the parallel names).  Census of image 2: 11 words, all WRBF clear
    # (SC2F 4 at 1abf / 37ec, 5 at 3e5f, 6 at 2895 / 2896 / 30ad / 353c /
    # 355e / 5011 / 5058, 7 at 505f); pu.py read R04-R07 before.  Decided
    # at merge's 3e5f (MDR1 := '@ r1' = A[x], the output stream, written
    # into the merger record at 3e60).  Injection 'sc2_opd_off'
    # (u3e_ipl.py): R05 again.
    'sc2_opd_4_7': True,
    # U3 third step: SC2F a (WRBF clear) on the S2 bus is an immediate,
    # EM2 << 4 | EM1, not the operand register y.  rassy's sc2f/8 arm a
    # (@2613-261a) marks em1_not_free and em2_not_free (HELD-SOURCE: it
    # consumes both fields; arms 8 / 9 mark one each, the EM1 / EM2
    # immediates).  The combination is INFERRED from the census of the 62
    # SC2F a words: 0xb0 from two encodings (EM1 10 / EM2 0a in 21 words,
    # 30 / 08 at 05c2 and 289a), 0x20 / 0x40 / 0x80 at 18cb-18cd and
    # 3392 / 3394, 0xff at 4ccc / 4ceb, 0xb4 at 3a3c, the parameter area
    # a0-bf and masks.  Decided at the first noting 3a3c-3a3f: MDR2 :=
    # b4, 3a3d MAR2 := it, 3a3e reads [b4] (sspb), 3a3f R17 := sspb - 1, the
    # empty suspension stack (3a41-3a42 push at R17 + 1); 1c62-1c64's
    # alf_high ([b4] above R17) then takes the single-waiter path.  As
    # opd y it read A0 and made R17 := [X] - 1 = ffffffff.  Also met at
    # the boot's 20a1 (YR := b0, overwritten at 20a6 on the path run; the
    # 2003 entry's 20a2-20a3 read [R05 + b0]).  Injection 'sc2_a_opd':
    # observed in u3_goals.py.
    'sc2_a_imm': True,
    # DSTF c: rassy's dstf/5 key 12 prints '++ rfar' (pool slot 95, after
    # '@ r0' .. '@ r1b1' for keys 8-b): the register-file entry that RFAR
    # (DSTF / second-bank 6, 'rfar') names, RFAR then stepped.  INFERRED
    # (name HELD-SOURCE) that the entry is the argument register A[rfar].
    # Executed at proceed's 2219-2223 (the next goal's arguments: 2215
    # R06 := 0, then one '++ rfar' write per argument).  Injection
    # 'rfar_off': DSTF c is a register R0c again.
    'dstf_c_rfar': True,
    # U3 third step (2026-11-27): the same entry as a SOURCE.  SC1F / SC2F
    # c with WRBF clear reads A[rfar] and steps RFAR.  rassy prints the
    # same '@ r0' .. '@ r1b1', '++ rfar' run of names in its source-select
    # tables as in dstf/5 (asm/ptfdump.py pimmutil rassy --list: the run
    # occurs three times), so HELD-SOURCE for the name by the parallel
    # list, INFERRED that it is the argument register read with RFAR
    # stepped, as the write.  Decided at suspend's 1c30 (the counted copy
    # of the goal's arguments into its record, 1c2e having made RFAR 0).
    # Injection 'src_c_rfar_off': SC1F c reads R0c again (raises).
    'src_c_rfar': True,
    # The loop counter lc (R03, rassy's second-bank 3): MCF EM1 10 is
    # mc1's '-- lc' (pool slot 0116, HELD-SOURCE), R03 := R03 - 1; CNDF 6
    # is 'cond lc_one' (the short table's sixth) and CNDF 7 EM1 0d 'cond
    # lc_zero' (cndf_others key 0d), each on lc as it stood before the
    # word.  INFERRED (the names HELD-SOURCE; the timing 'old').  Executed
    # at proceed's 2218-2222, the argument loop; the side case's arities
    # 1-6 and 11 tell the timing (injection 'lc_new': the conditions see
    # the decremented lc).
    'lc_ops': 'old',
    # CNDF 8 / a: COND := the tag of the value on the S1 bus == EM1 / EM2
    # (beside CNDF 9 / b, the ALU's AS1 input).  INFERRED (U2, 2026-11-27,
    # sixth session).  rassy's cndf/7 (@82a, a switch on CNDF): arms 8
    # and 9 both 'cond' (an operand's) 'tag = ' EM1 (em1_not_free), a and
    # b 'tag = ' EM2, 8 / a on one operand of the predicate and 9 / b on
    # the other (HELD-SOURCE).  MEASURED (scratch census, image 2, words
    # not JMPF 1): all 217 CNDF 8 words and all 20 CNDF a words read an
    # S1 source (SC1F or WRBF), 114 and 9 of them with no S1 destination
    # (rtl's 'read X': a read for the condition alone), and 61 / 3 have
    # no ALU operation at all; every CNDF 9 (453) and b (56) word has an
    # ALU input.  Executed at 38b0 (get_value: MAR2 := A[x], EM1 REFo;
    # false for nil, so 38b1's conditional call is not taken).
    # CNDF c: the same on the S1 value with the MRB ignored (tag / 5 =
    # EM1: rassy's arm c, 'cond' 'tag' '/' 5 '=' EM1, the tag's upper 5
    # bits; arm d the same on the other operand).  Census: 100 CNDF c
    # words, every EM1 an 'o' tag (REFo 51, INTo 15, VECTo 11, ...), 12
    # with neither an S1 destination nor an ALU operation; all 232 CNDF
    # d words have an ALU input.  Executed at 38b2 (get_value: A[y], a
    # REF either way).  CNDF d: RULES['cndd_tag5'] below (U3d fourth step).
    'cnd8_s1': True,
    # U3d fourth step (2026-11-28): CNDF d, COND := the tag of the ALU's AS1
    # input with the MRB ignored == EM1 (tag / 5).  HELD-SOURCE: rassy's
    # cndf/7 arm d (@8f2, asm/ptfdump.py pimmutil rassy --list) prints
    # 'cond' '/' 5 'tag' '=' EM1 on the second operand, the arm that
    # is arm c's (the S1 value, cnd8_s1) as arm 9 is arm 8's; the operand
    # as CNDF 9's (the AS1 input), INFERENCE.  Census (scratch, image 2,
    # words not JMPF 1): all 232 CNDF d words have an ALU input; their EM1
    # values are 'o' tags but one (KLB, 1 word): INTo 78, STRGo 38, REFo
    # 33, VECTo 17, EXVALo 9, ...  Executed at collect_value's 30c5 and
    # 30c8 (EM1 EXVALo, false on {MHOOK, record}: the twovar program).
    # Injections 'cndd_exact' (the whole tag: unchanged there, so the mask
    # is NOT discriminated) and 'cndd_off' (raises again).
    'cndd_tag5': True,
    # U3e sixth step (2026-12-01): S9_LOAD_JR_WORDS / SPECIAL_DST_WORDS
    # above (rassy's load_jr and special registers; the CSP's mailbox).
    # 's9_load_jr' False: the S9 words raise again; 'special_dst' None:
    # DSTF e there is R0e again (the old reading), 'same': the word's own
    # ALU result
    's9_load_jr': True,
    'tag_to_value': True,
    'special_dst': 'prev',
    # U3e twentieth step: 1da3's goto jr (MULTIWAY_JR_WORDS); False raises
    # again (injection 'mul_jr_off'); multiway_jr_add != 0 is the probe
    # 'mul_jr_plus1' (the digit off by one)
    'multiway_jr': True,
    'multiway_jr_add': 0,
    # SD1F 2 / 3: the S1 value goes to MDR1 and MAR1 / MDR2 and MAR2 at
    # once.  rassy's sd1f/2 (@2959): 0 nop, 1 xr, 2 the pair ', mdr1
    # mar1', 3 ', mdr2 mar2' (the two pool constants just before the
    # jmpf 'if cond' ones), 4 mdr1, 5 mdr2, 6 mar1, 7 mar2 (HELD-SOURCE;
    # 1 and 4-7 are mekbn's MEASURED numbering); thesis printed p.144
    # (psi_microword.md 3, DOCUMENTED): "SD1F codes include writing the
    # same value to MAR1+MDR1 and MAR2+MDR2".  Executed at 38b2
    # (get_value: A[y] into MDR2 and MAR2).
    'sd1_pairs': {2: (MDR1, MAR1), 3: (MDR2, MAR2)},
    # JMPF b: a page-relative CALL taken if cond (not mekbn's page jump;
    # the open conflict of docs/pu_microcode_inference.md S7, decided).
    # U2, 2026-11-27, seventh session; INFERRED, kind HELD-SOURCE.  (1)
    # rassy's jmpf/9 arm b names 'call' with the long (page-relative)
    # operand and 'if cond', as arm f ('call', 'if not cond') and arm 7
    # (the unconditional call, S7 VERIFIED).  (2) The twins 0c0c (JMPF b)
    # and 0c0f / 0c12 (JMPF 7) are the same word, W1d := MAR1 with the
    # set-up EM1 3f, to the same 0c15, whose rows (0e38 -> 0e60-0e76)
    # all end in returns.  (3) MEASURED (scratch census, image 2: from
    # each target, the words reachable before a return or an end, calls
    # taken as returning): of the 47 JMPF b targets, 38 reach only
    # returns, 9 both, none only ends; JMPF 7 (calls) 144 / 42 / 4, JMPF f
    # 24 / 6 / 0, but JMPF 6 (page jumps) 338 / 185 / 510 and JMPF e 130
    # / 15 / 218.  (4) execute's 4cc1 (JMPF b to 4cc5, the slit-check
    # path) is consistent: that path's conditional return 4cd2 would
    # return into 4cc2, the fast path's next word.  Executed taken at
    # 0c0c (get_value: A[y] a REF, 38b2's COND), returning to 0c0d;
    # not taken at 4cc1.  Off (the injection 'jmpf_b_jump'): the old
    # page jump; the return at 0e72 meets an empty micro stack.
    'jmpf_b_call': True,
    # A case_branch (JMPF 3) ORs the whole TGT byte into its base, not
    # only 4 bits, when the base's low bits are free of it: 0e75's base
    # 0e60 takes column 5's bytes 0..19 (rows 0e60-0e73; UNDF 18 ->
    # 0e72, a return).  INFERRED (U2, seventh session; S8's "low 4 bits"
    # was the 2d3f / 31a3 tables'); bytes over 15 elsewhere still need a
    # base whose low bits clear them.  Off (the injection 'case_4bit'):
    # a byte over 15 raises, as before (a guard only).  'low4' (the
    # injection 'case_low4', S8 read literally, byte & 15): UNDF 18 lands
    # on 0e62, the row that frees the cell: FAIL.
    'case_wide': True,
    # TDAR holds from its set-up across words that form nothing (a JMPF 1
    # word, whose CNDF bits are the jump's low address bits), so a
    # case_branch may follow its set-up two words on.  INFERRED (U2,
    # seventh session; rassy names 'tdar' among the registers): the
    # three twins 0c0d -> 0c0e (JMPF 1) -> 0802, 0c10 -> 0c11 -> 0800,
    # 0c13 -> 0c14 -> 0801 all put their set-up (EM1 32 / 33) two words
    # before the JMPF 3.  Executed at 0802.  Off (the injection
    # 'tdar_one_word'): the set-up must be the word just before (the old
    # rule): a guard fires, so the rule is needed, but NOT discriminated
    # (no rival reading of the multiway runs and is compared).
    'tdar_holds': True,
    # U3e fourteenth step: TDAR_HELD_WORDS (above)
    'tdar_held': True,
    # U3d second step (2026-11-28): a JMPF 3 case_branch with no E-stage
    # set-up takes the S stage's TDAR (setup.S_TDAR, and for ODPF 4 entries
    # setup.S_TDAR_ODPF4), as JMPF 2's does.  INFERRED from the table it
    # reaches: wait_atom's row 6 (an operand through REFo pointers to an
    # unbound cell, 3978) has no set-up word, and 3979's JMPF 3 base 3940
    # is 16 rows: with column 6 (7 - TDPF 1), UNDF's byte 16 lands on 3950,
    # 'jump 3a38', inside the noting words 3a22-3a3f, the even bytes 0-10
    # on 3a38 and the odd on 3a2c (tag bit 0, the MRB, as in the noting).
    # Executed at 3979 (the two-variable suspend, U3d second step, path
    # b); since U3d's fourth step (setup.S_COL_ONE_UNBOUND: row 4, not 6)
    # at 3972, row 4's JMPF 3 to the same base.  Injection
    # 'jmpf3_s_tdar_off' (raises again: twovar STOP 6 at 3972).
    'jmpf3_s_tdar': True,
    # U3d second step (2026-11-28): WRBF switches only selects 10-1f to the
    # W bank; a select 0-f with WRBF set names R0-Rf as without it.
    # INFERENCE: rassy's name lists give two banks of 16 only for 10-1f
    # (cgp .. hp, wr10 .. wr1e, pstr) and the low names once (nop sr gr lc
    # pc ir rfar rvfr); the static 'W06' writers 26b0 / 26b2 / 26b4 and
    # 37ef / 37f1 are each followed by a DSTF c (++ rfar) word, R06's use;
    # allocator row 3335 carries WRBF for its destination W1d while its
    # sibling 334e reads R06 with WRBF clear.  Executed at 3335 (the
    # twovar suspend's allocator: MDR2 := R06 = 3, then R03 := 3), and
    # 4c12 / 4c27 (the slice: R0d, R0e, unchanged results).  Injection
    # 'wrbf_low_w' (the W bank, as before): STOP at 3335 (W06 never set).
    'wrbf_low_r': True,
    # AS1F 3 with AS2F not 0 (0802: 'as1_3 - MDR1'; the EM bits there are
    # the JMPF 3 base, not a constant, so RULES['as1f3_em2'] does not
    # apply): the AS1 source is not decided.  The result is UNKNOWN: a
    # word that writes it raises; a COND or an alf latch formed from it
    # is POISON (raises when tested).  OURS (fail loud on use).  At 0802
    # it feeds only CNDF 5 and set_alf, and 0864 forms a new COND before
    # anything tests them: NOT discriminated.
    'as1f3_open_unknown': True,
    # The ALU's input pair, read from rassy (HELD-SOURCE; U2, 2026-11-27,
    # eighth session).  'rassy' supersedes as1f2_yr, as1f3_em2 and
    # as1f3_open_unknown above, which stay only as the injection
    # 'alu_old'.  rassy's as1f_and_as2f/6 (@29b1, a switch on AS1F whose
    # clause k starts 'get_integer A0, k'): 0 '0' and 1 xr, each with
    # as2f/2 (@2efc: 0 '0', 1 yr, 2 mdr1, 3 mdr2); 4 mdr1, 5 mdr2, 6 mar1,
    # 7 mar2 likewise; 2 sets the slot special_case := 1 and calls
    # with_constant/2 (@2f1c), which names the AS1 input by AS2F
    # (0 mdr1, 1 mdr2, 2 mar1, 3 mar2) and leaves AS2 to the constant;
    # 3 calls special_case/5 (@800): AS2F 0 '0' and 1 xr with the
    # constant as AS2 (slot special_case := 1), 2 mar1 and 3 mar2 with
    # xr as AS2 (no constant).  The constant is printed by alf/7's
    # $or$70 / $or$71 (@3d09, @3d1a; '-' through $or$72 / $or$73): EM2,
    # or EM1 when the slot em2_not_free is set (EM2 used by another field).
    # Census (image 2, scratch): with ALF 0/1, EM2 is 1 in 68 of 155
    # (2,0,add), 52 of 97 (2,0,sub), ... 46 of 61 (2,3,sub), 156 of 402
    # (3,1,add): an increment; with AS1F 3 / AS2F 2-3 (no constant) EM2 is
    # spread (0 in 4 of 9).  Held-out check: 220f (AS1F 3 AS2F 1, EM2
    # 12, EM1 the CNDF 9 tag) gives MAR1 := R14 + 12, the goal record's
    # cell 12 that enqueue_goal's trailer writes (4c03: the same 12).
    # So 'a word that loads YR and uses it' (216d, 4cc0) does not use
    # YR at all, and 0802's AS1F 3 / AS2F 2 is MAR1 against XR.
    # ALF 2/3 with a constant (EM2 is the operation, so em2_not_free):
    # EM1, by $or$71's other arm; raises when EM1 is used by MCF, CNDF
    # 7/8/9/c/d, a TGIF stamp or SC2F 8 (not met on a path run).
    # Injections: 'alu_old' (the three old rules), 'const_em3' (EM3 as
    # the constant), 'as1f3_xr_off' (AS1F 3 AS2F 2/3 UNKNOWN again).
    'alu_sources': 'rassy',
    'alu_const': 'EM2',
    'as1f3_mar_xr': True,
    # The rassy-decoding step (2026-11-28): rassy's own field printers run
    # (held pimmutil##rassy under psi/kl0.py, SIMPOS sends stubbed and
    # convert_to_hex_atom/2 stood in; ref/pu/readme/rassy.md "The rassy-decoding step").
    # SC2F 8 / 9 / a / b / c: the S2-bus immediate is assembled from 4-bit
    # pieces of the emit fields and rotated right by 8 x the top two bits
    # of one of them (sc2_imm_rassy below).  HELD-SOURCE: sc2f/8 arms 8-c
    # (@25e3-@266e) print 'v >> 8k' (k = EM1 >> 4 for 8, a, c; EM2 >> 4
    # for 9, b), v = EM1 & f (8), EM2 & f (9), (EM2 & f) << 4 | EM1 & f
    # (a), (EM2 & f) << 4 | EM3 (b), (EM1 & f) << 8 | (EM2 & f) << 4 | EM3
    # (c).  '>>' a ROTATE right: INFERENCE (PSI-II, thesis pp.113-118:
    # "constants from emit fields, concatenated, byte-rotated",
    # psi_microword.md 2, DOCUMENTED for PSI-II), corroborated twice: (1)
    # the 223 SC2F b words 'EM2 1a, EM3 0' (the old '1a0') are a0 ror 8 =
    # a0000000, area_address(10, 0) of PIMM.PARAM's '(10 : N)' cells
    # (csp area_address/3, A << 28 | N, HELD-SOURCE), so the old
    # INFERENCE '(10 : N) sits at 1a0 + N' is the held encoding; (2) 2085's
    # 'SC2F 8 EM1 31' is 1 ror 24 = 100: the boot's 2070 loop calls 2089
    # 58 times, 12 + 8 + 10 + 10 hex (bets 1200, bits 800, wets 1000, wits
    # 1000 >> 8), each a 100-cell chunk, the tables' sizes exactly (the old
    # 6-bit reading gave 49 = 0x31 cells a chunk).  Census (image 2, words
    # with SD2F): EM1 >> 4 non-zero in 105 of 718 SC2F 8 words, EM2 >> 4 in
    # 39 of 211 SC2F 9, EM1 >> 4 in 39 of 84 SC2F a, EM2 >> 4 in 370 of 704
    # SC2F b, EM1 >> 4 in 15 of 72 SC2F c; EM2 >> 4 is 0 in every SC2F a
    # and c word (the bits rassy drops are never set).  Injection
    # 'sc2_imm_6bit': the old readings (8 / 9 the whole EM1 / EM2, a EM2 <<
    # 4 | EM1, b EM2:EM3, c a register).
    'sc2_imm': 'rassy',
    # The rassy-decoding step: S1 selects 5 / 6 / 7 are the immediates EM1 /
    # EM2 / EM3 with WRBF set too (not W05-W07).  HELD-SOURCE: rassy's
    # sc1f/7 run for every select with WRBF 0 and 1 prints the same text
    # for 0-7 and c-f (dr sr gr lc pc, the three numbers, @(++(rfar)), and
    # by EM1 for d-f); WRBF changes only 8-b (@(r0).. / @(r1a0)..) and 10-1f
    # (cgp .. hp / wr10 .. pstr).  Census: of the image-2 words with WRBF
    # set, SC1F 5 in 77, 6 in 25, 7 in 5 (scratch).  Executed at 33a4
    # (twovar: SC1F 5, EM1 25, the old 'W05'; rassy prints '25').
    # Injection 's1_imm_wrbf_off': W05-W07 again (the old wrbf reading).
    's1_imm_wrbf': True,
    # F3 family (C), 2026-12-05: S2 select d is the immediate EM3 with WRBF
    # set too (S2_IMM; before, a WRBF-set S2 select d fell to sel_name's
    # R(10 | EM1), RULES['wsel_d_em1']).  HELD-SOURCE: rassy's sc2f/8
    # (@24b7, a hash on SC2F) arm d (@266f-2674) prints hex(EM3), its
    # argument 4, and reads no other argument (no WRBF test; arm e at
    # @2675 is the one that does).  Census (image 2): 21 words with SC2F
    # d, WRBF set and an S2 destination, none run before; EM3 is 1-7 or f
    # in all, EM1 over f in 9 of them (0175 0517 0ab4-0abc 1989), so
    # R(10 | EM1) would not even name a register there.  Run at 4c5f
    # (enqueue_goal_with_priority, u3e 1142): YR := 1, and 4c60's
    # R16 := MAR2 + YR is ccc + 1, enqueue_goal's count (pimf enqueue).
    # Word-scoped (S2_IMM_WRBF_WORDS, as PULL_WRBF_WORDS for the same arm
    # table): only 4c5f is run; the other 20 are read, not run.  Injections
    # (u3e_ipl.py): 's2_imm_wrbf_off' (the old R(10 | EM1) reading: STOP at
    # 4c5f, EM1 19 used by CNDF 7), 'egp_yr_r19' / 'egp_yr_w0d' (F2's two
    # candidates given at 4c5f: R16 = ccc + R19 / a STALE YR).
    's2_imm_wrbf': True,
    # The rassy-decoding step: CNDF e / f, a masked compare of a tag's top
    # bits (COND_RULES, _cnd_tag_upper).  HELD-SOURCE: rassy's cndf/7 arms e
    # (@907) and f (@922), run on every EM1, print 'cond tag(OPD = EM1 &
    # 1c) / (4 - (EM1 & 3))', e on the operand of arms 8 / a / c (the S1
    # value) and f on that of 9 / b / d (the ALU input), the '/ n' of arms
    # c / d (tag / 5); DOCUMENTED for PSI-II (thesis p.116, psi_microword.md
    # 2: CNDF does a "masked upper-bit compare" of a tag immediate).  The
    # compare is the tag's top 4 - k bits against EM1's (k = EM1 & 3, the
    # low 2 tag bits never compared): INFERENCE, with EM1 bit 5 part of the
    # value although rassy's mask 1c drops it.  Census (image 2, scratch;
    # all 16 CNDF f words have an ALU input, both CNDF e words an S1
    # source): EM1 12 / 1e (k 2: tags 10-1f, the vectors) 8 words, 00 (k 0:
    # 00-03, INT and ATOM) 4, 1c (1c-1f) 1, 03 (k 3: tags under 20) 1, and
    # the two with bit 5 set: 23 (k 3: tags 20-3f, the exported and other
    # high tags) at 0ae2, beside 0ae4 / 0ae6's EMHOKo / EMHOKx tests, where
    # COND picks EUNDFo over UNDF for the variable's reset (0af7 -> 0ace);
    # and 2c (k 0: 2c-2f, EHOOKo .. EMHOKx) at 1814, the HOOKo row of a tag
    # table whose UNDF row 1810 tests EUNDFo (CNDF 9 2a).  Read without bit
    # 5 (rassy's literal mask) 23 and 03 would be one test and 2c would be
    # 0c-0f (MHOOK, VDESC, STRGo, STRGx) in the HOOK row.  Executed at
    # 0ae2 (twovar: Y's {MHOOK, record}, COND false, {UNDF, 0}).
    # Injections 'cndf_ef_rassy_literal' (EM1 & 1c) and 'cndf_ef_off'.
    'cndf_ef_upper': 'em1',
    # The rassy-decoding step: ALU operation 13, rassy's 'shift_left_rotate'
    # (HELD-SOURCE, the name), a 32-bit rotate left by the second input
    # (INFERENCE from the name).  Corroborated by the general allocator's
    # 14 entries 33a1-33b5: each puts a size code (S1 immediate EM1 1d, 25,
    # .., 3d, or SC2F a 45, 55, 5d, 65, 6d) through 33af's rotate left by
    # 1d (29), which gives a0000000 | code >> 3, (10 : 3) .. (10 : d): the
    # CSP's f3p .. f256p cells, the heads the boot's refills write
    # (u3_goals sized_check), as 33b6 then reads.  Executed at 33af (twovar,
    # 33a4's 25: f4p).  Injection 'alu_rotate_off'.
    'alu_rotate': True,
    # U3e, the enqueue past 4d25 (2026-12-02): ALF 3 with EM2 11-1f.
    # rassy's special_operation/4 (@3030, HELD-SOURCE; ptfdump.py pimmutil
    # rassy --list) hashes EM2 on 17 keys (0, 2-f, 20, 30); its next
    # clause (30c4-30ca) takes EM2 under 20, subtracts 10 and calls itself
    # (no wrapper printed), as the 20 / 30 clauses (30cc / 30dc) subtract
    # 20 / 30 and wrap the result in mrb_off / mrb_on: so EM2 1x prints as
    # x, the same as byte_operation's 11-1f (alf2 above).  That bit 4 does
    # nothing to the value is INFERENCE (rassy prints no difference).
    # Census: ALF 3 EM2 19 is the only 1x key; 19 = 'or'.  Executed at 4d25
    # (enqueue: W1f := MAR2 or MDR2, the merger probes past their old stop).
    # Injection 'alu_em2_1x_off' (u3e_merger.py): STOP 4d25 again.  The
    # value is NOT discriminated (xor, and, pass_as2 in its place: as pinned).
    'alu_em2_1x': True,
}


def param_base():
    """Where the firmware's '(10 : N)' parameter cells start: SC2F b 'EM2
    1a, EM3 0' as RULES['sc2_imm'] reads it (a0000000; 1a0 under the old
    reading)."""
    return 0xa0000000 if RULES['sc2_imm'] == 'rassy' else 0x1a0


def ror32(v, n):
    v &= M32
    n &= 31
    return (v >> n | v << (32 - n)) & M32 if n else v


def sc2_imm_rassy(x, sc2):
    """The S2-bus immediate of SC2F 8-c as rassy's sc2f/8 prints it
    (RULES['sc2_imm'] 'rassy'), or None for another select."""
    e1, e2, e3 = field(x, 'EM1'), field(x, 'EM2'), field(x, 'EM3')
    if sc2 == 8:
        v, k = e1 & 15, e1 >> 4
    elif sc2 == 9:
        v, k = e2 & 15, e2 >> 4
    elif sc2 == 0xa:
        v, k = (e2 & 15) << 4 | e1 & 15, e1 >> 4
    elif sc2 == 0xb:
        v, k = (e2 & 15) << 4 | e3, e2 >> 4
    elif sc2 == 0xc:
        v, k = (e1 & 15) << 8 | (e2 & 15) << 4 | e3, e1 >> 4
    else:
        return None
    return ror32(v, 8 * k)


# rassy's sc1f/7 (@21bf; set_up_sc1f/3 @c68 passes SC1F, WRBF, EM1, EM2,
# EM3 in that order) names S1 selects 0-4 dr, sr, gr, lc, pc, and for 5,
# 6, 7 prints a hex number from EM1, EM2, EM3 (convert_to_hex_atom @d74):
# an immediate, not a register.  sc2f/8 (@24b7; set_up_sc2f/3 @c85, the
# same argument order) prints EM3 for select d.  HELD-SOURCE (the
# listing); INFERRED that the hardware reads the field as rassy prints it.
# Fits the never-set census (R05 549 reads / 14 DSTF writes, R06, R07:
# ref/pu/readme/u2.md's 'constant or hardware source'): {ATOMo, R06} where nil
# stands = EM2 0, {UNDF, R07} at 31d6 = EM3 0, '1a0 + R05' = a parameter
# cell 1a0 + EM1.  Supersedes RULES['zero_regs'] (kept for 'em_imm_off').
S1_IMM = {5: 'EM1', 6: 'EM2', 7: 'EM3'}
# ext_ir's arms 0-15: (shift, width, signed); 0 and 8 the whole IR
EXT_IR = {0: (0, 32, False), 1: (0, 16, False), 2: (0, 24, False), 3: (16, 16, False),
          4: (0, 8, False), 5: (8, 8, False), 6: (16, 8, False), 7: (24, 8, False),
          8: (0, 32, False), 9: (0, 16, True), 0xa: (0, 24, True), 0xb: (16, 16, True),
          0xc: (0, 8, True), 0xd: (8, 8, True), 0xe: (16, 8, True), 0xf: (24, 8, True)}
S2_IMM = {0xd: 'EM3'}
S2_IMM_WRBF_WORDS = {0x4c5f}    # RULES['s2_imm_wrbf'], word-scoped (F3 (C))
# ALF 2's byte_operation (RULES['alf2']): EM2 -> (shift, width, signed),
# rassy's keys 1-7 and 9-f, EXT_IR's rows; 0 and 8 are not field
# extracts (tag_to_value, prior) and are left out.
ALF2_FIELDS = {k: v for k, v in EXT_IR.items() if k not in (0, 8)}
EM_IMM = True
# The conditional page-relative / relative jumps JMPF a/b/c/e
# (RULES['cjump_time'] above).  U2, 2026-11-27, fifth session: 'prev',
# INFERRED.  (1) Thesis printed p.130 (psi_microword.md 3b, DOCUMENTED):
# the condition is selected into COND one step and branched on the next.
# (2) The conditional END already tests the previous word's COND
# (EXECUTED, pu_smt).  (3) execute 4cc0-4cc1: 4cc0 forms the slit check
# (CNDF 7 EM1 19) and 4cc1, a JMPF b to 4cc5, forms CNDF 3 itself; under
# 'same' 4cc0's slit check would be overwritten untested on every path,
# under 'prev' 4cc1 branches on it.  (4) Static (scratch census, image 2,
# non-self jumps): of the JMPF b words, 27 have no CNDF of their own
# but a CNDF in the word before, 4 the opposite (a: 97 / 51, c: 123 / 23,
# e: 94 / 45).  Polarity, CJUMP_TAKEN_ON: which COND value takes the
# jump, per JMPF code; only b is EXECUTED (4cc1: taken on COND, the slit
# check pending; not taken with no event, the fast path 4cc2-4cc3 that
# sets R04 := the label).  Other codes raise.
#
# U2, 2026-11-27, sixth session: a and e.  rassy's jmpf/9 arms 8-f
# carry one more constant than arms 0-7, and the class's constant pool
# holds, in order, 'if cond' four times, 'if not cond' four times, then
# the same again for jmpf/10 (HELD-SOURCE: ptfdump.py pimmutil rassy
# --list; resolved: each arm's 'pmi 49' operand is a relative reference,
# and arms 8-f of jmpf/9 land on pool slots 00af-00b6 (jmpf/10's on
# 00b7-00be), 00af-00b2 'if cond' and 00b3-00b6 the vector [if, [not,
# cond]], one slot each; sd1f/2's arms 2 / 3 land on 00ad / 00ae, ',
# mdr1 mar1' / ', mdr2 mar2', just before).  So JMPF 8-b are taken "if cond"
# and c-f "if not cond", arms 8-f repeating 4-7's kinds (goto short,
# call, goto long, call long).  Executed: e at 2440 and 2461
# (switch_on_non_list on nil: 2440 must jump to 2461 and 2461 to the
# end 241d for a directly held nil, whose 3310 COND -- MDR2 a REFo -- and
# COL are false; taken on COND, 2441 would put a cell on the R19 list
# and 2462 read [MAR2]), a at 3980 (wait_nil on nil: taken on the
# S stage's COND to the end 3985; not taken, 3981 frees a cell).  This
# also gives b "call long if cond": the existing 'jump taken on COND' at
# 4cc1 agrees on the polarity; the call-or-jump question is not met on
# the path run (4cc1 is not taken) and is recorded open.  Injections:
# 'e_on_true' (e taken on COND), 'a_on_false'.
CJUMP_TAKEN_ON = {0xb: True, 0xa: True, 0xe: False}
# U3 second session: c, rassy's arm c ("goto short", 'if not cond',
# the same constants as above: HELD-SOURCE).  Executed at 20a1 (start:
# taken when PMPF is reset, to 20a6, crr := 17; not taken when set, 20a2
# reads the reduction limit).  Injection 'c_on_true' (u3_goals.py).
CJUMP_TAKEN_ON[0xc] = False

# Conditions.  COND is formed by a word's CNDF and tested by a later
# conditional word (thesis p.130: condition into the flag COND one step,
# branch on it the next); it stands until a word forms a new one.  key:
# CNDF.  A rule returns a bool from the ALU's first input as the word
# saw it (the tag of a register compared with an immediate, M92 p.428).
def _cnd_tag_eq(which, mask=None):
    """CNDF 9 / b (mask None, RULES['cnd9_link']) and CNDF d (mask 62,
    RULES['cndd_tag5']: the MRB ignored)."""
    def rule(pu, upc, x, a):
        if not RULES['cnd9_link' if mask is None else 'cndd_tag5']:
            raise Unmodelled(upc, 'CNDF %x (rule off)' % field(x, 'CNDF'))
        if a is None:
            raise Unmodelled(upc, 'CNDF %x with no ALU input' % field(x, 'CNDF'))
        if mask is None:
            return a[0] == field(x, which)
        if is_stale(a):
            return STALE
        m = CNDD_MASK[0]
        return a[0] & m == field(x, which) & m
    return rule


CNDD_MASK = [62]        # CNDF d's tag mask (the injection 'cndd_exact': 63)


# CNDF 9: tag of the ALU's AS1 input == EM1.  CNDF b: == EM2.
# INFERRED.  Evidence: CNDF 9 words leave EM1 free (TGIF 0 in 448 of
# 453, image 2) and their EM1 values are tags (ATOMo 105, INTo 94,
# REFo 32, VDESC 26, FPREC 24, SHREC 20, MOD 17, ...); CNDF b words often
# use EM1 for a stamp (TGIF non-zero in 24 of 56) and their EM2 values are
# tags (ATOMo 15, INTo 14, VDESC 4, ...).  Decided at 31fa and 31d1 (EM1
# ATOMo: the refill's last link is {ATOMo, 0}, 3368) and 318c, 3196, 31d6
# (EM2 ATOMo), each tested by the conditional end that follows.
def _signed(v):
    v &= M32
    return v - (1 << 32) if v >> 31 else v


def cndf_free(x):
    """Whether this word's CNDF forms a condition.  Not in a JMPF 1 word:
    rassy's jmpf/9 arm 1 calls special_jump/8 (@30ec), a 15-key switch
    on CNDF, so CNDF selects the special jump's kind (HELD-SOURCE).  Arm 9
    (JMPF 9) prints its target with vlong/2 (@32da), which marks only
    em1_not_free / em2_not_free, not cndf_used (elong/5 @32df does): its
    CNDF is a condition (RULES['jmpf9_cndf'], HELD-SOURCE).  Static: the
    JMPF 9 words with a CNDF (2 in 9, 5 in 1) all carry an ALU add or
    subtract.  Executed at 2214 (CNDF 5, the next goal's foster parent
    against R13, tested by 2215's JMPF f).  Injection 'jmpf9_cndf_off'."""
    if mekbn.jk(x) != 1:
        return True
    if _UPC[0] in J1_CNDF_WORDS:
        return True
    return field(x, 'JMPF') == 9 and RULES['jmpf9_cndf']


def alf_cond(latch, name):
    """A 'cond alf_*' on the set_alf latch (ALU inputs a, b, result v).
    alf_zero: v is 0; alf_sign: v negative; alf_equal: a and b equal in
    value.  INFERRED from the names (HELD-SOURCE, rassy positions 0, 1, 5);
    the others are POISON (raise when tested).  A STALE latch gives a
    STALE COND."""
    if latch is POISON or is_poison(latch):
        return POISON
    a, b, v = latch
    if is_stale(v) or is_stale(a) or is_stale(b):
        return STALE
    if name not in ALF_LATCHED:
        return POISON
    if name == 'alf_zero':
        return v & M32 == 0
    if name == 'alf_sign':
        return bool(v >> 31 & 1)
    if name == 'alf_high':
        x, y = (b, a) if ALF_HIGH_REVERSED else (a, b)
        if ALF_HIGH_SIGNED:
            return _signed(x[1] & M32) > _signed(y[1] & M32)
        return x[1] & M32 > y[1] & M32
    if name == 'alf_same_tag':
        return a[0] & 63 == b[0] & 63 and not ALF_SAME_TAG_FALSE
    return a[1] & M32 == b[1] & M32


def lc_cond(pu, upc, k, lc):
    """lc_zero (k 0) / lc_one (k 1) on lc as it stood before the word
    (RULES['lc_ops'] 'old'; 'new': after this word's '-- lc')."""
    if lc is None or is_stale(lc):
        raise Unmodelled(upc, 'lc condition with R03 unset or not known')
    v = lc[1]
    if RULES['lc_ops'] == 'new' and pu._lc_dec:
        v -= 1
    return v & M32 == k


def _cnd5(pu, upc, x, a):
    """CNDF 5: the word's ALU result is zero (eq).  EXECUTED up to one
    global polarity by pu_smt (inference doc 6.3 item 4); eq chosen
    INFERRED, with 'EM bit 0 = 0: end if the condition holds'."""
    if pu.alu_seen is None:
        raise Unmodelled(upc, 'CNDF 5 with no ALU operation')
    return pu.alu_seen[2] & M32 == 0


def _cnd7(pu, upc, x, a):
    """CNDF 7, by EM1: 0a lt (EXECUTED up to the polarity, inference doc
    6.3 item 4), 09 overflow of the add/subtract (INFERRED, item 5), 29
    the MRB of the AS1 input (RULES['em1_29_mrb'], INFERRED), 3a
    the case_tag_setup of a JMPF 3 multiway, 2d the dereference set-up
    (DEREF_SETUP), 28 a condition of UNKNOWN meaning (COND_UNKNOWN: COND
    becomes POISON); the last three are handled in evaluate.  Any other
    EM1 is UNKNOWN and raises."""
    em1 = field(x, 'EM1')
    if pu.alu_seen is None:
        raise Unmodelled(upc, 'CNDF 7 EM1 %02x with no ALU operation' % em1)
    a1, b1, v = pu.alu_seen
    if em1 == 0x0a:
        if field(x, 'ALF') != 1:
            raise Unmodelled(upc, 'CNDF 7 EM1 0a (lt) without a subtract')
        return _signed(a1[1]) < _signed(b1[1])
    if em1 == 0x29 and RULES['em1_29_mrb']:
        if is_poison(a1) or a1 is None:
            raise Unmodelled(upc, 'CNDF 7 EM1 29 with no ALU input')
        on = bool(a1[0] & 1)
        return on if RULES['em1_29_mrb'] == 'on' else not on
    if em1 == 0x09:
        if field(x, 'ALF') not in (0, 1):
            raise Unmodelled(upc, 'CNDF 7 EM1 09 (overflow) without an add/subtract')
        return not -(1 << 31) <= _signed(a1[1]) + (1 if field(x, 'ALF') == 0 else -1) * _signed(b1[1]) < (1 << 31)
    raise Unmodelled(upc, 'CNDF 7 EM1 %02x (condition UNKNOWN)' % em1)


def _cnd2(pu, upc, x, a):
    """CNDF 2: the word's ALU result is zero (RULES['cnd2_zero'])."""
    if pu.alu_seen is None or pu.alu_seen[2] is None:
        if RULES['cnd_noalu_poison'] and pu.as1_seen is None:
            return True if RULES['cnd_noalu_poison'] == 'zero' else POISON
        raise Unmodelled(upc, 'CNDF 2 with no ALU operation')
    z = pu.alu_seen[2] & M32 == 0
    return z if RULES['cnd2_zero'] else not z


def _cnd3(pu, upc, x, a):
    """CNDF 3: the word's ALU result is negative (RULES['cnd3_sign'])."""
    if not RULES['cnd3_sign']:
        raise Unmodelled(upc, 'CNDF 3 (rule off)')
    if pu.alu_seen is None or pu.alu_seen[2] is None:
        if RULES['cnd_noalu_poison'] and pu.as1_seen is None:
            return False if RULES['cnd_noalu_poison'] == 'zero' else POISON
        raise Unmodelled(upc, 'CNDF 3 with no ALU operation')
    return bool(pu.alu_seen[2] >> 31 & 1)


def _cnd_s1_tag_eq(which, mask=63):
    """CNDF 8 / a: the tag of the S1-bus value == EM1 / EM2
    (RULES['cnd8_s1'])."""
    def rule(pu, upc, x, a):
        if not RULES['cnd8_s1']:
            raise Unmodelled(upc, 'CNDF %x (condition not known)' % field(x, 'CNDF'))
        v = pu.s1_seen
        if v is None or is_poison(v):
            raise Unmodelled(upc, 'CNDF %x with no S1-bus value' % field(x, 'CNDF'))
        if is_stale(v):
            return STALE
        return v[0] & mask == field(x, which) & mask
    return rule


# F4 thirty-third milestone (f4_count 'wv_exit_cnd1'): CNDF 1 on a word whose
# ALU operation is no add / subtract (ALF 3, 34c8-34d1's MRB stamp): no
# carry, COND false (INFERENCE, word-scoped)
CND1_NOADD_WORDS = set()


def _cnd1(pu, upc, x, a):
    """CNDF 1, rassy's 'cond carry' (RULES['cnd1_carry']): the carry out of
    the word's add / subtract."""
    if upc in CND1_NOADD_WORDS and field(x, 'ALF') not in (0, 1):
        return False
    mode = RULES['cnd1_carry'] or (CND1_MODE.get(upc, RULES['cnd1_scoped'])
                                   if upc in CND1_WORDS else None)
    if not mode:
        raise Unmodelled(upc, 'CNDF 1 (condition not known)')
    if pu.alu_seen is None or pu.alu_seen[2] is None or field(x, 'ALF') not in (0, 1):
        raise Unmodelled(upc, 'CNDF 1 without an add / subtract')
    va, vb = pu.alu_seen[0][1] & M32, pu.alu_seen[1][1] & M32
    if field(x, 'ALF') == 0:
        return va + vb > M32
    return va >= vb if mode == 'carry' else va < vb


def _cnd_tag_upper(on_s1):
    """CNDF e (the S1-bus value) / f (the ALU's AS1 input), RULES
    ['cndf_ef_upper']: the tag's top 4 - k bits equal EM1's, k = EM1 & 3
    (tag >> (2 + k) == EM1 >> (2 + k)); 'rassy': EM1 & 1c as rassy prints
    it (the injection 'cndf_ef_rassy_literal')."""
    def rule(pu, upc, x, a):
        mode = RULES['cndf_ef_upper']
        if not mode:
            raise Unmodelled(upc, 'CNDF %x (condition not known)' % field(x, 'CNDF'))
        v = pu.s1_seen if on_s1 else a
        if v is None or is_poison(v):
            raise Unmodelled(upc, 'CNDF %x with no %s' % (field(x, 'CNDF'),
                                                          'S1-bus value' if on_s1 else 'ALU input'))
        if is_stale(v):
            return STALE
        em1 = field(x, 'EM1')
        sh = 2 + (em1 & 3)
        pat = em1 if mode == 'em1' else em1 & 0x1c
        return (v[0] & 63) >> sh == pat >> sh
    return rule


COND_RULES = {1: _cnd1, 9: _cnd_tag_eq('EM1'), 0xb: _cnd_tag_eq('EM2'), 5: _cnd5, 7: _cnd7, 2: _cnd2,
              3: _cnd3, 8: _cnd_s1_tag_eq('EM1'), 0xa: _cnd_s1_tag_eq('EM2'),
              0xc: _cnd_s1_tag_eq('EM1', 62), 0xd: _cnd_tag_eq('EM1', 62),
              0xe: _cnd_tag_upper(True), 0xf: _cnd_tag_upper(False)}


def em1_other_use(x):
    """Another field of the word consumes EM1 (RULES['wsel_d_em1'] is
    admitted only where none does): a TGIF 1 / 2 stamp, CNDF 7, MCF, an
    EM1 / wide S2 immediate, or a jump whose target is in the EM."""
    if field(x, 'TGIF') in (1, 2) or field(x, 'CNDF') == 7 or bit(x, 18):
        return True
    if field(x, 'SC2F') in (mekbn.SC2_EM1, mekbn.SC2_WIDE):
        return True
    if RULES['long_em1_free'] and field(x, 'JMPF') in LONG_JMPF:
        return False
    return mekbn.jk(x) not in (0, 2, 4) or field(x, 'JMPF') in (9, 0xd)


def em1_other_field(x):
    """As em1_other_use, with the sequencing judged by em_jump_busy (a
    return or a fall-through leaves the EM free): RULES['wsel_d_w_em1']."""
    if field(x, 'TGIF') in (1, 2) or field(x, 'CNDF') == 7 or bit(x, 18):
        return True
    if field(x, 'SC2F') in (mekbn.SC2_EM1, mekbn.SC2_WIDE):
        return True
    return em_jump_busy(x)


def em1_other_field_no_jump(x):
    """em1_other_field without the sequencing (RULES['long_em1_free_w'])."""
    return (field(x, 'TGIF') in (1, 2) or field(x, 'CNDF') == 7 or bit(x, 18)
            or field(x, 'SC2F') in (mekbn.SC2_EM1, mekbn.SC2_WIDE))


# The merger replacement (2026-12-01, probe u3e_merger 'listx_tail_vect2'):
# the long_em1_free reading (a page-relative JMPF's target is printed by
# rassy with long/4 from EM2 / EM3, HELD-SOURCE) taken for the WRBF-clear
# select d too (W(EM1), RULES['wsel_d_w_em1'], INFERENCE), word-scoped:
# 3da2 (DSTF d, EM1 1a, JMPF 6 to 3da9), the vector arm reached with the
# vector MRB on.  Injection 'long_em1_free_w_off' (u3e_merger.py).  The
# destination W(1a) is not discriminated before the enqueue stop 4d25
# (no probe reads it there): only that the select is decided.
# U3e thirteenth step (2026-12-02): 3452 too (DSTF MAR1 select d, EM1 1d,
# JMPF 6 to 3458), read_variable's unbound row in the 3440 table after the
# refo row (DEREF_RUN): MAR1 := W1d, the element 34a1 kept, which 3458
# then gives x.  Discriminated: off, STOP 349 at 3452 (injection
# 'long_em1_free_w_3452_off', u3e_ipl.py).
LONG_EM1_FREE_W_WORDS = {0x3da2, 0x3452}
# U3e fourteenth step: 3c5e (above, LONG_JMPF_W): MDR1 := W18, restoring
# what 3c58 saved (W18 := MDR1) after 3c5c's cause test.  INFERENCE as
# 3da2's; support: the save / restore pair.  Run by the merger probes past
# 4d25.  Injection 'long_em1_free_w_3c5e_off' (u3e_merger.py).
LONG_EM1_FREE_W_WORDS.add(0x3c5e)
# U3e eighteenth step (2026-12-04): 0e0b (DSTF d, EM1 1d, JMPF 6 to 0dfb), the
# row of the 0e00 dereference table for the old element of
# set_vector_element (u3e_ipl 999, 4d70 -> 0df0 -> 0e0b): W1d := MDR1, the
# value reached, as its sibling rows 0e03-0e07 write W1d (rassy-free:
# their DSTF prints wr1d) before 0dfb frees the cell and returns.
# INFERENCE as 3452's.  The same word at 0e02, 0e08-0e0a, 0e0c-0e0f is NOT
# run.  Injection 'long_em1_free_w_0e0b_off' (u3e_ipl.py).
LONG_EM1_FREE_W_WORDS.add(0x0e0b)
# And 3443 (SC1F select d, EM1 1d, JMPF 6 to 3455): the same 3440 table as
# 3452, MAR1 := W1d (the element 34a1 kept), x := MDR1, then 3455 R19 := XR,
# [MAR1] := MDR1 (u3e_ipl 1009, read_variable through a REFo element to a
# bound value).  INFERENCE as 3452's.  Injection 'long_em1_free_w_3443_off'.
LONG_EM1_FREE_W_WORDS.add(0x3443)
# F3 family (C), 2026-12-05: 4c60 (SC1F select d, WRBF clear, EM1 11, JMPF
# b to 4c92 = 4c00 | EM2 09 << 4 | EM3 2): MDR1 := W11, the priority 4c5d
# kept there (enqueue_goal_with_priority, u3e 1142).  INFERENCE as 3452's.
# Injection 'long_em1_free_w_4c60_off' (u3e_ipl.py).
LONG_EM1_FREE_W_WORDS.add(0x4c60)
# F4 fourteenth milestone (2026-12-10): a select d with WRBF CLEAR and EM1
# under 10 names the register-file entry R(10 | EM1), as with WRBF set
# (RULES['wsel_d_em1']).  The census (RULES['wsel_d_w_em1']) found one such
# word of 152, 32d2 (EM1 09): set_marked_value's MHOOK row (32bd's JMPF 2
# on the tag), where 32ba pushed the variable's cell on R19 (R19 :=
# {VECT0x, cell}) and 32bb overwrote the cell with the free link; 32d2
# MAR2 := R19 (the cell), R19 := XR (32ba's old R19: the push undone),
# MDR2 := W1b (the MHOOK word 32bb saved), and 32d4 writes it back.
# INFERENCE (support: the undo pair; the WRBF-set reading's form).
# Word-scoped; inert here, filled by ref/pu/f4_count.py ('smv_mhook_r19').
SEL_D_LOW_R_WORDS = set()

# RULES['long_em1_free']: the page-relative JMPF kinds whose target rassy
# prints with long/4 (upc & fc00 | EM2 << 4 | EM3): EM1 is not theirs
LONG_JMPF = (3, 6, 7, 0xb, 0xe, 0xf)
# U3e fourteenth step (2026-12-03): for the word-scoped W(EM1) select
# (LONG_EM1_FREE_W_WORDS) JMPF a too: rassy's jmpf/9 arm a (2b15-2b22:
# 'goto', em2_not_free, then long/4 @32cd) prints its target as arms 6 and
# e do (HELD-SOURCE).  3c5e (the slit/istr arm: MDR1 := select d with EM1
# 18 = W18, which 3c58 saved from MDR1; JMPF a to 3c60, EM2 6, EM3 0) is
# the word that needs it.  LONG_JMPF itself (em1_other_use, the WRBF-set
# select) is left as it was.
LONG_JMPF_W = LONG_JMPF + (0xa,)


def em_jump_busy(x):
    """Does the word's sequencing use EM1/EM2 (a target in the EM bits)?
    JMPF 0 / 8 none; JMPF 1 only when it jumps (mekbn.J1_JUMP); JMPF 4
    and c only EM3 (upc + EM3, as mekbn reads both); every other kind is
    taken to use them."""
    j = field(x, 'JMPF')
    if j in (0, 8) or mekbn.jk(x) == 4:     # 4 / c: upc + EM3
        return False
    if j == 1:
        return bool(field(x, 'EM') & mekbn.J1_JUMP)
    return True


def em2_busy(x):
    """rassy's slot em2_not_free, as far as the fields run here use EM2:
    a jump target, an EM2 tag compare (CNDF a/b/d), a TGIF 3 stamp, an EM2
    or wider S2 immediate, the S1 immediate EM2, an ALF 2/3 operation."""
    return (em_jump_busy(x) or field(x, 'CNDF') in (0xa, 0xb, 0xd)
            or field(x, 'TGIF') == 3 or field(x, 'ALF') in (2, 3)
            or (field(x, 'SD2F') and field(x, 'SC2F') in (9, 0xa, 0xb, 0xc))
            or (field(x, 'SD1F') and field(x, 'SC1F') == 6 and not bit(x, mekbn.WRB_BIT)))


def em1_busy(x):
    return (em_jump_busy(x) or bit(x, 18) or field(x, 'CNDF') in (7, 8, 9, 0xc, 0xd)
            or field(x, 'TGIF') in (1, 2)
            or (field(x, 'SD2F') and field(x, 'SC2F') in (8, 0xa, 0xc))
            or (field(x, 'SD1F') and field(x, 'SC1F') == 5 and not bit(x, mekbn.WRB_BIT)))


class PU:
    def __init__(self, fw=None):
        self.fw = fw or mekbn.Firmware()
        st = pu_store.stores()
        # the KL1 control store: image 2, then syspsi from 6800 up,
        # resident (CORROBORATED, inference doc sections 4 and 7 item 1)
        self.img = st.kl1_wcs
        # the tag-dispatch RAM: sysinit's KL1 table at 5300, [column][tag]
        # built once per store and base (F4's profile, 2026-12-08); the
        # table is read-only, as img is
        key = (id(st), TGT_KL1)
        if key not in _TGT_CACHE:
            _TGT_CACHE[key] = pu_sysinit.tgt(st, TGT_KL1)
        self.tgt = _TGT_CACHE[key]
        self.tdar = None        # (cycle, byte) the last case_tag_setup selected
        self.cond_cycle = None  # the cycle whose word formed COND
        self.an = {}            # the An/Xn register file (RF, 32 words): pimm.py reg[]
        self.r = {}             # WRBF clear, selects 01-07, 0c-1f: R01 .. R1f
        self.w = {}             # WRBF set: W00 .. W1f
        self.wr = {XR: None, 'YR': None, MAR1: None, MAR2: None, MDR1: None, MDR2: None}
        self.mem = {}
        self.mstk = []
        self.cond = None        # COND, set by the previous word (None = not formed)
        self.flags = {}         # FLAG_CONDS' hardware flags, set by a harness (OURS)
        self.mcf_log = []       # (upc, EM1) of each MCF_UNKNOWN operation executed
        self.alf = None         # the set_alf latch (MCF_NAMED 01, ALF_CONDS)
        self.alf_ovf = None     # its add / subtract's overflow (ALF_OVF_WORDS)
        self.ir = None          # the KL1-B instruction (tag, value) in the E stage
        self.pc = None          # its address (the A stage's, OURS: set by a harness)
        self.ir_c8 = False      # the instruction's constant is c8 (setup.IR_C8)
        self.trace = []         # (upc, word)
        self.writes = []        # (upc, address, (tag, value))
        self.sreg = {}          # special registers (SPECIAL_REGS names): jr, wcs0-3, mcr
        self.sreg_log = []      # (upc, name, value, jr) of each special-register write
        self.alu_prev = None    # the previous word's ALU result (SPECIAL_DST_PREV_ALU)
        self.alu_seen_prev = None   # its (a, b, result) (ALF_PREV_WORDS)
        self.cycles = []        # one record per microcycle (README "Trace format")
        self._reads = []
        self._rfar_step = []
        for z in RULES['zero_regs']:
            self.r[z] = (0, 0)

    def __deepcopy__(self, memo):
        """copy.deepcopy(pu), as the default would make it, but sharing
        what no run changes (F4's profile, 2026-12-08: the probes'
        deepcopy was 90% of u3e_merger's time): the held stores (fw, img,
        tgt; every fresh PU already shares pu_store's) and the committed
        microcycle records (self.cycles' dicts: written once by evaluate,
        only read after commit).  Everything else, poison values included,
        is copied through the same memo, as before."""
        import copy
        for o in (self.fw, self.img, self.tgt):
            memo[id(o)] = o
        for c in self.cycles:
            memo[id(c)] = c
        # a list / dict whose items are all (int, int) pairs: deepcopy would
        # return each pair itself, so a shallow copy is the same copy
        if all(_int_pair(v) for v in self.trace):
            memo[id(self.trace)] = list(self.trace)
        if all(_int_pair(v) for v in self.mem.values()):
            memo[id(self.mem)] = dict(self.mem)
        q = self.__class__.__new__(self.__class__)
        memo[id(self)] = q
        q.__dict__.update(copy.deepcopy(self.__dict__, memo))
        return q

    # -- operand fields of the instruction in the E stage
    def ir_field(self, which):
        t, v = self.ir
        return {'op': (v >> 24) & 31, 'x': (v >> 16) & 255, 'y': (v >> 8) & 255,
                'z': v & 255}[which]

    def sel_name(self, x, sel):
        if bit(x, mekbn.WRB_BIT):
            if sel == 0xd and RULES['wsel_d_em1']:
                # RULES['wsel_d_em1']: the register-file entry R(10 | EM1)
                if field(x, 'EM1') > 0xf or em1_other_use(x):
                    raise Unmodelled(self._upc, 'select d (WRBF) with EM1 %02x: not decided'
                                     ' (EM1 over f, or used by another field)' % field(x, 'EM1'))
                return ('R', 0x10 | field(x, 'EM1'))
            if sel < 0x10 and RULES['wrbf_low_r']:
                return ('R', sel)
            return ('W', sel)
        if sel == 0xd and self._upc in SEL_D_LOW_R_WORDS and field(x, 'EM1') <= 0xf \
                and not em1_other_field(x):
            # SEL_D_LOW_R_WORDS (F4 fourteenth milestone): WRBF clear, EM1
            # under 10: the register-file entry R(10 | EM1)
            return ('R', 0x10 | field(x, 'EM1'))
        if sel == 0xd and RULES['wsel_d_w_em1']:
            # RULES['wsel_d_w_em1']: the work register W(EM1)
            if not 0x10 <= field(x, 'EM1') <= 0x1f or (
                    em1_other_field(x) and not (
                        RULES['long_em1_free_w'] and self._upc in LONG_EM1_FREE_W_WORDS
                        and field(x, 'JMPF') in LONG_JMPF_W and not em1_other_field_no_jump(x))):
                raise Unmodelled(self._upc, 'select d (WRBF clear) with EM1 %02x: not decided'
                                 ' (EM1 under 10 or over 1f, or used by another field)'
                                 % field(x, 'EM1'))
            return ('W', field(x, 'EM1'))
        opd = RULES['opd_fields']
        if sel in opd:
            return ('A', self.ir_field(opd[sel]))
        return ('R', sel)

    def read_sel(self, upc, x, sel, bus=1):
        if sel == 0 and bus == 1 and upc in DR_SEL_WRBF_WORDS and RULES['dr_sreg']:
            return self.read_dr(upc)
        if sel == 0 and not bit(x, mekbn.WRB_BIT):
            if bus == 1 and upc in DR_WORDS and RULES['dr_sreg']:
                return self.read_dr(upc)
            if bus == 1 and upc in DR_PREV_ALU_WORDS:
                v = self.alu_prev
                if v is None or v is UNKNOWN:
                    raise Unmodelled(upc, 'select 0 (DR_PREV_ALU_WORDS): no previous ALU result')
                return v                # not logged as a read: the previous word's record has it
            return (0, 0)
        imm = (S1_IMM if bus == 1 else S2_IMM).get(sel) if EM_IMM else None
        if imm and (not bit(x, mekbn.WRB_BIT) or (bus == 1 and RULES['s1_imm_wrbf'])
                    or (bus == 2 and RULES['s2_imm_wrbf'] and upc in S2_IMM_WRBF_WORDS)):
            # an EM-field immediate on the bus (S1_IMM / S2_IMM, rassy)
            v = (0, field(x, imm))
            self._reads.append((imm, v))
            return v
        if sel == 0xc and not bit(x, mekbn.WRB_BIT) and RULES['src_c_rfar']:
            # RULES['src_c_rfar']: A[rfar], RFAR stepped
            rfar = self.r.get(6)
            if rfar is None or is_stale(rfar):
                raise Unmodelled(upc, 'select c (++ rfar) read with RFAR unset')
            if rfar[1] not in self.an:
                raise Unmodelled(upc, 'read of A%02x (++ rfar), never set' % rfar[1])
            self._reads.append(('A%02x' % rfar[1], self.an[rfar[1]]))
            self._rfar_step.append((rfar[0], rfar[1] + 1))
            return self.an[rfar[1]]
        f, n = self.sel_name(x, sel)
        store = {'W': self.w, 'A': self.an, 'R': self.r}[f]
        if n not in store:
            raise Unmodelled(upc, 'read of %s%02x, never set' % (f, n))
        self._reads.append(('%s%02x' % (f, n), store[n]))
        return store[n]

    def read_dr(self, upc):
        """S1 select 0 at DR_WORDS (RULES['dr_sreg']): DR, the special
        register the previous word read (SC1F e, WRBF clear, no S1
        destination; SREG_READ_NAMES by its EM1)."""
        if not self.trace:
            raise Unmodelled(upc, 'DR read with no previous word')
        y = self.trace[-1][1]
        if field(y, 'SC1F') != 0xe or (bit(y, mekbn.WRB_BIT) and upc not in DR_WRB_WORDS) \
                or field(y, 'SD1F'):
            raise Unmodelled(upc, 'DR read not after a special-register read')
        name = SREG_READ_NAMES.get(field(y, 'EM1'))
        if name is None:
            raise Unmodelled(upc, 'DR: special register %02x not named' % field(y, 'EM1'))
        if name not in self.sreg:
            raise Unmodelled(upc, 'DR: special register %s never set' % name)
        v = self.sreg[name]
        self._reads.append((name, v))
        return v

    def ir_s2(self, upc, x=None):
        """The IR field SC2F 1 puts on the S2 bus (RULES['sc2f1_ir'])."""
        if self.ir is None:
            raise Unmodelled(upc, 'SC2F 1: no instruction in IR')
        if RULES['sc2f1_ir'] == 'ext_ir':
            # rassy ext_ir/2 (@2e72): EM2 & 15 names the field (EXT_IR)
            shift, width, signed = EXT_IR[field(x, 'EM2') & 15]
            v = self.ir[1] >> shift & ((1 << width) - 1)
            if signed and v >> (width - 1):
                v -= 1 << width
            self._reads.append(('IR', (0, v & M32)))
            return (0, v & M32)
        v = self.ir[1] & 0xffff
        if self.ir_c8 and (v >> 8) & 255:
            raise Unmodelled(upc, 'SC2F 1: IR field width UNKNOWN (c8 %d, c16 %d differ)'
                             % (v & 255, v))
        self._reads.append(('IR', (0, v)))
        return (0, (v - 0x10000 if v & 0x8000 else v) & M32)

    def write_sel(self, x, sel, v, out):
        if sel == 0xc and not bit(x, mekbn.WRB_BIT) and RULES['dstf_c_rfar']:
            rfar = self.r.get(6)
            if rfar is None or is_stale(rfar):
                raise Unmodelled(self._upc, 'DSTF c (++ rfar) with RFAR unset')
            out.append((('A', rfar[1] & 255 if self._upc in RFAR_LOW_WORDS else rfar[1]), v))
            out.append((('R', 6), (rfar[0], rfar[1] + 1)))
            return
        out.append((self.sel_name(x, sel), v))

    def stamp_tag(self, x):
        t = field(x, 'TGIF')
        if t == 3:
            return field(x, 'EM2') if RULES['tgif3_tag'] == 'EM2' else field(x, 'EM1')
        return field(x, 'EM1')

    def imm2(self, upc, x, sc2):
        if sc2 == mekbn.SC2_EM1:
            return (0, field(x, 'EM1'))
        if sc2 == mekbn.SC2_EM2:
            return (0, field(x, 'EM2'))
        if sc2 == mekbn.SC2_WIDE and RULES['sc2_wide'] == 'EM2:EM3':
            if field(x, 'EM1') and field(x, 'TGIF') not in (1, 2) \
                    and not (RULES['sc2_wide_mcf'] and bit(x, 18)) \
                    and not (RULES['sc2_wide_cndf7'] and field(x, 'CNDF') == 7):
                em1_free = not bit(x, 18) and field(x, 'CNDF') != 7
                if RULES['sc2_wide_em1'] == 16 and em1_free:
                    return (0, field(x, 'EM') & 0xffff)
                if not (RULES['sc2_wide_em1'] and em1_free):
                    raise Unmodelled(upc, 'SC2F b with EM1 %02x not a stamp (width UNKNOWN)'
                                     % field(x, 'EM1'))
            return (0, field(x, 'EM') & 0x3ff)
        if sc2 == mekbn.SC2_WIDE and RULES['sc2_wide'] == 'EM1:EM2':
            return (0, field(x, 'EM') >> 4)         # injection only
        raise Unmodelled(upc, 'SC2F %x immediate' % sc2)

    def alu(self, upc, x, old):
        as1, as2 = mekbn.alu_in(x)
        if RULES['alu_sources'] == 'rassy':
            return self._alu_values(upc, x, *self.alu_pair(upc, x, old))
        a = {0: (0, 0), XR: old[XR], MDR1: old[MDR1], MDR2: old[MDR2],
             MAR1: old[MAR1], MAR2: old[MAR2]}.get(as1, 'open')
        if as1 == 3 and as2 == 0 and RULES['as1f3_em2']:
            a = (0, field(x, 'EM2'))
        if as1 == 2 and RULES['as1f2_yr']:
            a = old['YR']
        if as1 == 3 and as2 != 0 and RULES['as1f3_open_unknown']:
            self.as1_seen = UNKNOWN
            self.alu_seen = (UNKNOWN, None, UNKNOWN)
            return UNKNOWN
        if a == 'open':
            raise Unmodelled(upc, 'AS1F %d' % as1)
        b = {0: (0, 0), 1: old['YR'], 2: old[MDR1], 3: old[MDR2]}[as2]
        return self._alu_values(upc, x, a, b, as1 and as1 != 3)

    def alu_const(self, upc, x):
        """The ALU constant of an AS1F 2 / AS1F 3 (AS2F 0-1) word
        (RULES['alu_sources'] 'rassy'): EM2, or EM1 when EM2 is in use."""
        if RULES['alu_const'] == 'EM3':                 # injection only
            return (0, field(x, 'EM3'))
        if not em2_busy(x) or upc in ALU_CONST_EM2_SHARED_WORDS:
            return (0, field(x, 'EM2'))
        if em1_busy(x) and not (upc in MCF_EM1_CONST_WORDS and bit(x, 18)
                                and field(x, 'EM1') == 0x01) \
                and upc not in ALU_CONST_EM1_SHARED_WORDS:
            raise Unmodelled(upc, 'ALU constant: EM1 and EM2 both in use (field UNKNOWN)')
        return (0, field(x, 'EM1'))

    def alu_pair(self, upc, x, old):
        """(AS1 input, AS2 input, the result tag is AS1's) by rassy's
        as1f_and_as2f/6 (RULES['alu_sources'], above)."""
        as1, as2 = mekbn.alu_in(x)
        reg = {XR: old[XR], MDR1: old[MDR1], MDR2: old[MDR2], MAR1: old[MAR1],
               MAR2: old[MAR2]}
        if as1 == 2:
            return reg[(MDR1, MDR2, MAR1, MAR2)[as2]], self.alu_const(upc, x), True
        if as1 == 3:
            if as2 == 0:
                return (0, 0), self.alu_const(upc, x), False
            if as2 == 1:
                return old[XR], self.alu_const(upc, x), True
            if not RULES['as1f3_mar_xr']:               # injection: the old UNKNOWN
                self.as1_seen = UNKNOWN
                self.alu_seen = (UNKNOWN, None, UNKNOWN)
                return UNKNOWN, None, None
            return reg[(MAR1, MAR2)[as2 - 2]], old[XR], True
        a = (0, 0) if as1 == 0 else reg[as1]
        b = {0: (0, 0), 1: old['YR'], 2: old[MDR1], 3: old[MDR2]}[as2]
        return a, b, as1 != 0

    def _alu_values(self, upc, x, a, b, tag_a):
        if a is UNKNOWN:
            return UNKNOWN
        as1, as2 = mekbn.alu_in(x)
        if is_poison(a) or is_poison(b):
            raise Unmodelled(upc, 'ALU input from a read of memory never written'
                             ' (AS1F %d, AS2F %d)' % (as1, as2))
        if a is None or b is None:
            raise Unmodelled(upc, 'ALU input never set (AS1F %d, AS2F %d)' % (as1, as2))
        if is_stale(a) or is_stale(b):
            # a value the harness does not know: the result is not known
            # either (STALE); a COND formed from it is STALE too (evaluate)
            self.as1_seen = a
            self.alu_seen = (a, b, STALE)
            return STALE
        self.as1_seen = a
        self.alu_seen = (a, b, None)
        alf = field(x, 'ALF')
        if alf == 2 and not RULES['alf2_as_alf3']:
            return self._alf2(upc, x, a, b, tag_a)
        mrb = RULES['em2_mrb'].get(field(x, 'EM2')) if alf in (2, 3) and RULES['em2_mrb'] else None
        if mrb:
            # MRB off / on (RULES['em2_mrb']): the AS1 input, tag bit 0 set or cleared
            self.alu_seen = (a, b, a[1])
            t = a[0] & ~1 if mrb == 'off' else a[0] | 1
            if field(x, 'TGIF') & 2:
                raise Unmodelled(upc, 'MRB %s with a TGIF stamp' % mrb)
            return (t, a[1] & M32)
        if alf == 0:
            v = a[1] + b[1]
        elif alf == 1:
            v = a[1] - b[1]
        else:
            em2 = field(x, 'EM2')       # ALF 3's table (ALF 2 only by 'alf2_as_alf3')
            if upc in ALU_EM2_MRB_OP_WORDS and em2 & 0xf and em2 >> 4 in (2, 3):
                mrb = 'off' if em2 >> 4 == 2 else 'on'      # inert unless a harness fills it
                em2 &= 0xf
            if RULES['alu_em2_1x'] and 0x11 <= em2 <= 0x1f:
                em2 -= 0x10             # RULES['alu_em2_1x']: rassy's 10-1f clause
            op = mekbn.RASSY_ALU.get(em2, 'em2_%02x' % em2)
            if op == 'pass_as2':
                v = b[1]
            elif op in ('+', '-') and mrb:      # ALU_EM2_MRB_OP_WORDS only
                v = a[1] + b[1] if op == '+' else a[1] - b[1]
            elif op == 'and':
                v = a[1] & b[1]
            elif op == 'or':
                v = a[1] | b[1]
            elif op == 'xor':
                v = a[1] ^ b[1]
            elif op == 'add_with_one' and RULES['alu_with_one']:
                v = a[1] + b[1] + (RULES['alu_with_one'] != 'plain')
            elif op == 'sub_with_one' and upc in SUB_WITH_ONE_WORDS:
                v = a[1] - b[1] - 1         # SUB_WITH_ONE_WORDS (inert unless a harness fills it)
            elif op == 'reverse_sub' and RULES['alu_gset']:
                v = b[1] - a[1] if RULES['alu_gset'] != 'reverse_sub_plain' else a[1] - b[1]
            elif op == 'shift_right_32m' and RULES['alu_gset']:
                n = 32 - (b[1] & 63) if RULES['alu_gset'] != 'shr_by_b' else b[1] & 63
                v = (a[1] & M32) >> n if 0 <= n < 32 else 0
            elif op == 'shift_left_rotate' and RULES['alu_rotate']:
                v = ror32(a[1], 32 - (b[1] & 31))       # RULES['alu_rotate']: rotate left
            elif op == 'shift_left' and RULES['alu_gset'] and upc in GSET_SHIFT_WORDS:
                if upc in SHIFT_AMOUNT_OVERRIDE:        # injections only
                    b = (b[0], SHIFT_AMOUNT_OVERRIDE[upc])
                v = (a[1] << (b[1] & 31)) if b[1] & 63 < 32 or upc in SHIFT_LOW5_WORDS else 0
            elif op == 'shift_right_arithmetic' and RULES['alu_sra'] and upc in SRA_WORDS:
                n = 32 - (b[1] & 63)
                sa = a[1] - (1 << 32) if a[1] & 0x80000000 else a[1]
                v = (sa >> n) & M32 if 0 <= n < 32 else 0
            else:
                raise Unmodelled(upc, 'ALU operation %s' % op)
        self.alu_seen = (a, b, v)
        tag = a[0] if tag_a else b[0]
        if field(x, 'TGIF') & 2:
            tag = self.stamp_tag(x)
        if mrb:                         # ALU_EM2_MRB_OP_WORDS only
            tag = tag & ~1 if mrb == 'off' else tag | 1
        return (tag, v & M32)

    def _alf2(self, upc, x, a, b, tag_a):
        """ALF 2 (RULES['alf2'] 'byte_operation'): the field of the AS1
        input that EM2 names (ALF2_FIELDS); other EM2 values stop."""
        em2 = field(x, 'EM2')
        as1, as2 = mekbn.alu_in(x)
        if not RULES['alf2']:
            raise Unmodelled(upc, 'ALF 2 special operation (EM2 %x): ALF 2 against ALF 3'
                             ' not decided' % em2)
        if as2 != 0 or as1 not in (XR, MDR1, MDR2, MAR1, MAR2):
            raise Unmodelled(upc, 'ALF 2 special operation (EM2 %x) with AS1F %d AS2F %d:'
                             ' not a one-operand byte_operation' % (em2, as1, as2))
        if em2 == 0 and upc in TAG_TO_VALUE_WORDS and RULES['tag_to_value']:
            # rassy's tag_to_value (TAG_TO_VALUE_WORDS): the AS1 input's tag
            v = a[0] & 63
            self.alu_seen = (a, b, v)
            if upc in TTV_STAMP_WORDS and field(x, 'TGIF') & 2:
                return (self.stamp_tag(x), v)
            return (a[0], v)
        if em2 == 0x10 and upc in VALUE_TO_TAG_WORDS and as1 in (XR, MDR1):   # (MDR1: 1ead, F4 twenty-third)
            # rassy's value_to_tag (VALUE_TO_TAG_WORDS): the value's low
            # byte into the tag, the value kept
            v = a[1] & M32
            self.alu_seen = (a, b, v)
            return (v & 0xff, v)
        if em2 == 8 and upc in PRIOR_WORDS:
            # rassy's prior (PRIOR_WORDS): the Am29332's PRIORITIZE, 32 bits
            v = a[1] & M32
            n = 32 - v.bit_length() if v else 0
            if PRIOR_MODE[0] == 'plus1':
                n += 1
            elif PRIOR_MODE[0] == 'index':
                n = v.bit_length() - 1 if v else 0
            self.alu_seen = (a, b, n)
            return (a[0], n)
        if em2 not in ALF2_FIELDS:
            name = {0: 'tag_to_value', 0x10: 'value_to_tag', 8: 'prior'}.get(em2, 'unnamed')
            raise Unmodelled(upc, 'ALF 2 special operation (EM2 %x, rassy %s): not modelled'
                             % (em2, name))
        shift, width, signed = ALF2_FIELDS[em2]
        v = a[1] >> shift & ((1 << width) - 1)
        if signed and v >> (width - 1):
            v -= 1 << width
        self.alu_seen = (a, b, v & M32)
        tag = a[0] if tag_a else b[0]
        if field(x, 'TGIF') & 2:
            tag = self.stamp_tag(x)
        return (tag, v & M32)

    def deref_code(self, upc, x):
        """The dereference multiway code (DEREF_SETUP, thesis p.133) of
        the AS1 input's tag.  Only 'other' is executed; the others raise."""
        if self.as1_seen is None:
            raise Unmodelled(upc, 'dereference set-up with no ALU input')
        if is_stale(self.as1_seen):
            raise Unmodelled(upc, 'dereference set-up on a value the harness does not know')
        t = self.as1_seen[0] & 63
        if DEREF_TGT_COLUMN is not None:       # injection only: a TGT column instead
            return self.tgt[DEREF_TGT_COLUMN][t]
        imm = field(x, 'EM2')
        if t & ~1 == REF:
            kind = 'refo' if t == REF else 'refx'
        elif t & ~1 == imm & ~1:
            kind = 'imm'
        else:
            kind = 'other'
        if kind not in DEREF_RUN and upc not in DEREF_SETUP_WORDS \
                and not (kind == 'imm' and upc in DEREF_IMM_WORDS) and DEREF_CODE == {'imm': 0, 'other': 1, 'refo': 2, 'refx': 3}:
            raise Unmodelled(upc, 'dereference set-up EM1 %02x: tag %02x takes the %s row'
                             ' (read, not run)' % (field(x, 'EM1'), t, kind))
        return DEREF_CODE[kind]

    def _tdar_reaches(self, tdar, cycle):
        """Does the E-stage set-up tdar still stand for a case_branch at
        cycle?  The word just before, or (RULES['tdar_holds']) an earlier
        one with only JMPF 1 words (which form nothing) in between."""
        if tdar[0] == 'S':
            return False
        if tdar[0] == cycle - 1:
            return True
        if not RULES['tdar_holds'] or tdar[0] >= cycle:
            return False
        if RULES['tdar_held'] and self._upc in TDAR_HELD_WORDS:
            return True     # TDAR_HELD_WORDS: the last set-up, whatever came between
        return all(mekbn.jk(w) == 1 for _, w in self.trace[tdar[0] + 1:cycle])

    def step(self, upc):
        """One microcycle: evaluate every operation of the word at upc from
        the OLD state, then commit them together.  Returns the next upc,
        or None at the end of the machine instruction."""
        cyc = self.evaluate(upc)
        self.commit(cyc)
        return cyc['next']

    def evaluate(self, upc):
        """The microcycle's effects, as a record (TRACE FORMAT in README):
        nothing in the machine state changes here.  Any field value the
        simulator does not model raises Unmodelled(upc, field)."""
        _UPC[0] = upc
        if upc >= len(self.img):
            raise Unmodelled(upc, 'micro_pc outside the control store')
        if upc == TRAP_ILLEGAL:
            raise Trap(upc, 'illegal-instruction trap')
        x = self.img[upc]
        if not x:
            if upc in ZERO_NOP_WORDS:
                return {'cycle': len(self.trace), 'micro_pc': upc, 'microword': x,
                        'reg_reads': [], 'wr': {}, 'reg_writes': [], 'mem_reads': [],
                        'mem_writes': [], 'cond': self.cond, 'cond_cycle': self.cond_cycle,
                        'tdar': self.tdar, 'mcf': None, 'flags': {}, 'alf': self.alf,
                        'alf_ovf': self.alf_ovf, 'sregw': [], 'alu_res': (0, 0),
                        'alu_seen': None, 'ir_pull': None, 'push': None, 'pop': False,
                        'next': upc + 1}
            raise Unmodelled(upc, 'zero microinstruction')
        self._upc = upc
        self._lc_dec = bool(bit(x, 18)) and field(x, 'EM1') == 0x10
        self._reads = []
        self._rfar_step = []    # RULES['src_c_rfar']: RFAR after a '++ rfar' read
        old = dict(self.wr)
        new = {}            # phase-2 register -> value
        regw = []           # phase-1 register-file writes ((file, n), value)
        sregw = []          # special-register writes (name, value), SPECIAL_REGS
        memw, memr = [], []
        if bit(x, 63):
            raise Unmodelled(upc, 'DBGF set')
        # phase 1: S1 bus (SC1F -> SD1F), S2 bus (SC2F -> SD2F)
        sc1, sd1 = field(x, 'SC1F'), field(x, 'SD1F')
        self.s1_seen = None
        if sd1:
            pair = RULES['sd1_pairs'].get(sd1) if RULES['sd1_pairs'] else None
            if sd1 not in WNAME and not pair:
                raise Unmodelled(upc, 'SD1F %d' % sd1)
            v = self.s1_seen = self.read_sel(upc, x, sc1)
            if field(x, 'TGIF') & 1 and not is_stale(v) \
                    and not (field(x, 'TGIF') == 3 and upc in TGIF3_S1_PLAIN_WORDS):
                v = (self.stamp_tag(x), v[1])
            for r in pair or (sd1,):
                new[r] = v
        elif (field(x, 'CNDF') in (8, 0xa, 0xc) and cndf_free(x) and RULES['cnd8_s1']) \
                or (field(x, 'CNDF') == 0xe and cndf_free(x) and RULES['cndf_ef_upper']):
            # the S1 bus read for the condition alone ('read X', RULES['cnd8_s1'])
            self.s1_seen = self.read_sel(upc, x, sc1)
        elif field(x, 'CNDF') == 7 and field(x, 'EM1') == 0x28 and cndf_free(x) \
                and RULES['em1_28_s1_read'] and sc1:
            # the same for 'cond tag0' (RULES['em1_28_s1_read'])
            self.s1_seen = self.read_sel(upc, x, sc1)
        sc2, sd2 = field(x, 'SC2F'), field(x, 'SD2F')
        ir_pull = None
        if sc2 == 3 and RULES['sc2_dpt_ir_pull'] and (
                not bit(x, mekbn.WRB_BIT) or upc in PULL_WRBF_WORDS):
            # RULES['sc2_dpt_ir_pull']: the second cell into IR at the commit
            a = (self.pc + 1) & M32 if self.pc is not None else None
            if a is None or a not in self.mem:
                raise Unmodelled(upc, 'SC2F 3 (dpt_ir_pull): no second instruction cell')
            ir_pull = self.mem[a]       # not a bus read: no reg_reads entry
        if sd2:
            if sc2 == 0 and upc in IR_S2_WORDS and (not bit(x, mekbn.WRB_BIT)
                                                  or upc in IR_S2_WRBF_WORDS):
                # IR_S2_WORDS: rassy's 'ir', the whole instruction word
                if self.ir is None:
                    raise Unmodelled(upc, 'S2 ir: no instruction in IR')
                v = self.ir
                self._reads.append(('IR', v))
            elif RULES['sc2_imm'] == 'rassy' and 8 <= sc2 <= 0xc:
                # RULES['sc2_imm']: rassy's assembled, byte-rotated immediate
                v = (0, sc2_imm_rassy(x, sc2))
            elif sc2 in (mekbn.SC2_EM1, mekbn.SC2_EM2, mekbn.SC2_WIDE):
                v = self.imm2(upc, x, sc2)
            elif sc2 == 1 and RULES['sc2f1_ir'] and (RULES['sc2f1_ir'] == 'ext_ir'
                                                or not bit(x, mekbn.WRB_BIT)):
                v = self.ir_s2(upc, x)
            elif sc2 == 2 and not bit(x, mekbn.WRB_BIT) and RULES['sc2_dpt_ir']:
                # RULES['sc2_dpt_ir']: the instruction's second cell
                a = (self.pc + 1) & M32 if self.pc is not None else None
                if a is None or a not in self.mem:
                    raise Unmodelled(upc, 'SC2F 2 (dpt_ir): no second instruction cell')
                v = self.mem[a]
                self._reads.append(('dpt_ir', v))
            elif sc2 == 0xa and not bit(x, mekbn.WRB_BIT) and RULES['sc2_a_imm']:
                # RULES['sc2_a_imm']: the immediate EM2 << 4 | EM1
                v = (0, (field(x, 'EM2') << 4 | field(x, 'EM1')) & M32)
            elif sc2 == 0xe and bit(x, mekbn.WRB_BIT) and RULES['sc2_e_em2']:
                # RULES['sc2_e_em2']: the first-bank register R(10 | EM2)
                if em2_busy(x) or field(x, 'EM2') > 0xf:
                    raise Unmodelled(upc, 'SC2F e with EM2 %02x in use or over f' % field(x, 'EM2'))
                n = 0x10 | field(x, 'EM2')
                if n not in self.r:
                    raise Unmodelled(upc, 'read of R%02x, never set' % n)
                self._reads.append(('R%02x' % n, self.r[n]))
                v = self.r[n]
            elif sc2 == 0xe and not bit(x, mekbn.WRB_BIT) and RULES['sc2_e_w_em2']:
                # RULES['sc2_e_w_em2']: the work register W(EM2), EM2 10-1f
                n = field(x, 'EM2')
                if em2_busy(x) or not 0x10 <= n <= 0x1f:
                    raise Unmodelled(upc, 'SC2F e with EM2 %02x (WRBF clear) in use or under 10'
                                     % n)
                if n not in self.w:
                    raise Unmodelled(upc, 'read of W%02x, never set' % n)
                self._reads.append(('W%02x' % n, self.w[n]))
                v = self.w[n]
            elif 4 <= sc2 <= 7 and not bit(x, mekbn.WRB_BIT) and RULES['sc2_opd_4_7']:
                # RULES['sc2_opd_4_7']: the operand register A[op / x / y / z]
                n = self.ir_field(('op', 'x', 'y', 'z')[sc2 - 4])
                if n not in self.an:
                    raise Unmodelled(upc, 'read of A%02x, never set' % n)
                self._reads.append(('A%02x' % n, self.an[n]))
                v = self.an[n]
            else:
                v = self.read_sel(upc, x, sc2, bus=2)
            d = {1: 'YR', 2: MDR1, 3: MDR2}[sd2]
            if d in new:
                raise Unmodelled(upc, 'SD1F and SD2F load one register')
            new[d] = v
        # phase 2: the ALU, to ADF and DSTF
        dst, d = field(x, 'ADF'), field(x, 'DSTF')
        res = None
        self.as1_seen = None
        self.alu_seen = None
        if dst or d or field(x, 'ALF') or field(x, 'AS1F') or field(x, 'AS2F'):
            res = self.alu(upc, x, old)
            if res is UNKNOWN and (dst or d):
                raise Unmodelled(upc, 'AS1F %d with AS2F %d: the result is written, its'
                                 ' source not decided' % mekbn.alu_in(x))
            if dst == 2 and RULES['adf2'] == 'pair':        # injection only
                new[MDR1] = new[MAR1] = res
            elif dst == 2 and RULES['adf2'] == 'none':     # injection only
                pass
            elif dst == 2 and RULES['adf2'] == 'yr':
                new['YR'] = res     # RULES['adf2']: YR
            elif dst == 3 and upc in ADF3_WORDS and RULES['adf3_pair']:
                new[MDR1] = new[MAR1] = res     # ADF3_WORDS: rassy's (mdr1, mar1)
            elif dst:
                if dst not in WNAME:
                    raise Unmodelled(upc, 'ADF %d' % dst)
                if dst in new:
                    raise Unmodelled(upc, 'ADF and a bus load one register (%s)' % WNAME[dst])
                new[dst] = res
            if d == 0xe and ((not bit(x, mekbn.WRB_BIT) and upc in SPECIAL_DST_WORDS)
                             or upc in SPECIAL_DST_WRBF_WORDS) \
                    and RULES['special_dst']:
                # a special register (SPECIAL_REGS by EM1), SPECIAL_DST_PREV_ALU
                name = SPECIAL_REGS.get(field(x, 'EM1'))
                if name is None:
                    raise Unmodelled(upc, 'DSTF e EM1 %02x: special register not named'
                                     % field(x, 'EM1'))
                v = self.alu_prev if RULES['special_dst'] == 'prev' \
                    and upc not in SPECIAL_DST_SAME_WORDS else res
                if v is None or v is UNKNOWN:
                    # nothing in the PE reads these registers back here; the
                    # harness that reads them (u3_goals.cmp_console) FAILs on STALE
                    v = STALE
                sregw.append((name, v))
            elif d:
                self.write_sel(x, d, res, regw)
        # MCF
        mcf = None
        flagw = {}          # MCF_FLAG_OPS: flag -> value, committed with the word
        alf = self.alf
        alf_ovf = self.alf_ovf
        if bit(x, 18):
            if field(x, 'EM1') in MCF_FLAG_OPS:
                name, val = MCF_FLAG_OPS[field(x, 'EM1')]
                flagw[name] = val
                mcf = field(x, 'EM1')
            elif RULES['susp_flags'] and field(x, 'EM1') in SUSP_FLAG_OPS[RULES['susp_flags']]:
                # the suspension flags (SUSP_FLAG_OPS, U3 third step)
                name, val = SUSP_FLAG_OPS[RULES['susp_flags']][field(x, 'EM1')]
                flagw[name] = val
                mcf = field(x, 'EM1')
            elif field(x, 'EM1') == 0x01 and 0x01 in MCF_NAMED:
                # set_alf: latch this word's ALU flags (ALF_CONDS reads them)
                if self.alu_seen is None:
                    raise Unmodelled(upc, 'MCF set_alf with no ALU operation')
                alf = POISON if self.alu_seen[2] is UNKNOWN else self.alu_seen
                alf_ovf = None
                if field(x, 'ALF') in (0, 1) and alf is not POISON and not is_stale(alf[2]):
                    sa, sb = _signed(alf[0][1] & M32), _signed(alf[1][1] & M32)
                    r = sa + sb if field(x, 'ALF') == 0 else sa - sb
                    alf_ovf = not -(1 << 31) <= r < 1 << 31
                mcf = 0x01
            elif (field(x, 'EM1') == 0x10 or (field(x, 'EM1') == 0x11 and upc in MCF_LC_ALF_WORDS)) \
                    and RULES['lc_ops']:
                lc = self.r.get(3)
                if lc is None or is_stale(lc):
                    raise Unmodelled(upc, 'MCF -- lc with R03 unset or not known')
                regw.append((('R', 3), (lc[0], (lc[1] - 1) & M32)))
                mcf = 0x10
                if field(x, 'EM1') == 0x11:
                    # MCF_LC_ALF_WORDS (F3 family (F)): mc1 '-- lc' and mc2
                    # set_alf in one word, the set_alf arm's latch as above
                    if self.alu_seen is None:
                        raise Unmodelled(upc, 'MCF set_alf with no ALU operation')
                    alf = POISON if self.alu_seen[2] is UNKNOWN else self.alu_seen
                    alf_ovf = None
                    if field(x, 'ALF') in (0, 1) and alf is not POISON and not is_stale(alf[2]):
                        sa, sb = _signed(alf[0][1] & M32), _signed(alf[1][1] & M32)
                        r = sa + sb if field(x, 'ALF') == 0 else sa - sb
                        alf_ovf = not -(1 << 31) <= r < 1 << 31
                    mcf = 0x01
            elif (field(x, 'EM1'), field(x, 'EM2') & 0x1f) in MCF_SUB_FLAGS \
                    and RULES['mcf_sub_flags']:
                name, val = MCF_SUB_FLAGS[(field(x, 'EM1'), field(x, 'EM2') & 0x1f)]
                flagw[name] = val
                mcf = field(x, 'EM1')
            elif (field(x, 'EM1'), field(x, 'EM2') & 0x1f) in MCF_SUB:
                mcf = field(x, 'EM1')       # recorded only (MCF_SUB)
            elif field(x, 'EM1') == 0x20 and RULES['mcf_20_sp']:
                sp = self.r.get(2)
                if sp is None or is_stale(sp):
                    raise Unmodelled(upc, 'MCF 20 with R02 unset or not known')
                regw.append((('R', 2), (sp[0], (sp[1] + 1) & M32)))
            elif field(x, 'EM1') == 0x30 and upc in MCF_30_SR_WORDS:
                # rassy mc1 key 3, '++ sr' (MCF_30_SR_WORDS, INFERENCE)
                sr = self.r.get(1)
                if sr is None or is_stale(sr) or is_poison(sr):
                    raise Unmodelled(upc, 'MCF 30 with R01 unset or not known')
                regw.append((('R', 1), (sr[0], (sr[1] + 1) & M32)))
            elif field(x, 'EM1') in MCF_UNKNOWN or field(x, 'EM1') in MCF_NAMED:
                mcf = field(x, 'EM1')       # recorded only (MCF_UNKNOWN, MCF_NAMED)
            else:
                raise Unmodelled(upc, 'MCF with EM1 %02x' % field(x, 'EM1'))
        # memory (CCF): bit 61 read, 62 write, 60 step; 58 MAR2, 59 MDR2
        rd, wr = bit(x, mekbn.RD_BIT), bit(x, mekbn.MEM_BIT)
        step = bit(x, mekbn.INC_BIT)
        mar = MAR2 if bit(x, mekbn.MAR_SEL_BIT) else MAR1
        mdr = MDR2 if bit(x, mekbn.MDR_SEL_BIT) else MDR1
        if upc in MISC_NOP_WORDS and field(x, 'CCF') in (0x0e, 0x1f):
            rd = wr = step = False      # MISC_NOP_WORDS: the misc unit, no memory operation
        if RULES['ccf_rassy'] and (rd or wr or step):
            op = CCF_RASSY.get(field(x, 'CCF'))
            if field(x, 'CCF') == 0x1b and upc in ECR_WRITE_WORDS:
                op = ('write', MAR2, MDR2, False)       # ECR_WRITE_WORDS
            if op is None:
                raise Unmodelled(upc, 'CCF %02x (rassy %s): not modelled'
                                 % (field(x, 'CCF'), CCF_NAMES.get(field(x, 'CCF'), '?')))
            k, mar, mdr, step = op
            rd, wr = k == 'read', k == 'write'
            if k == 'cancel':
                # what 'cancel' leaves in MAR2 / MDR2 (the bit reading's
                # read ++ mar2 mdr2) is not known: STALE, so a path that
                # depends on it fails loud; but MAR2 kept at
                # CANCEL_KEEP_MAR2_WORDS (U3e eighteenth step, below)
                for r in (MAR2, MDR2):
                    if r not in new and not (r == MAR2 and upc in CANCEL_KEEP_MAR2_WORDS) \
                            and not (r == MDR2 and upc in CANCEL_KEEP_MDR2_WORDS):
                        new[r] = STALE
                if upc in CANCEL_STEP_MAR2_WORDS and MAR2 not in new:
                    new[MAR2] = (old[MAR2][0], (old[MAR2][1] + 1) & M32)   # injection only
        if rd or wr:
            if old[mar] is None:
                raise Unmodelled(upc, 'CCF: %s never set' % WNAME[mar])
            if is_stale(old[mar]):
                raise Unmodelled(upc, 'CCF: %s holds a value the harness does not know (STALE)'
                                 % WNAME[mar])
            addr = old[mar][1]
            if upc in TIMER_HIGH_WORDS and addr == 0x3a and mar == MAR1:
                addr = TIMER_HIGH
            if rd and wr:
                raise Unmodelled(upc, 'CCF %02x: read and write in one word' % field(x, 'CCF'))
            if wr:
                if mdr == MDR2 and not RULES['w59_mdr2']:
                    raise Unmodelled(upc, 'CCF %02x: write data register' % field(x, 'CCF'))
                if mdr == MDR2 and RULES['w59_mdr2'] == 'MDR1':
                    mdr = MDR1          # injection only
                data = old[mdr] if RULES['write_old_mdr'] else {**old, **new}[mdr]
                if data is None:
                    raise Unmodelled(upc, 'CCF: write of %s, never set' % WNAME[mdr])
                if is_poison(data):
                    raise Unmodelled(upc, 'CCF: write of %s, read from memory never written'
                                     % WNAME[mdr])
                if is_stale(data):
                    raise Unmodelled(upc, 'CCF: write of %s, a value the harness does not know'
                                     ' (STALE)' % WNAME[mdr])
                memw.append((addr, data))
            if rd:
                if addr not in self.mem and not RULES['absent_read_poison']:
                    raise Unmodelled(upc, 'CCF: read of memory %x, never written' % addr)
                if mdr in new:
                    raise Unmodelled(upc, 'CCF: read data and a load meet in %s' % WNAME[mdr])
                new[mdr] = self.mem.get(addr, POISON)
                memr.append((addr, new[mdr]))
            if step:
                if mar in new and not RULES['ccf_load_over_step']:
                    raise Unmodelled(upc, 'CCF: step and a load meet in %s' % WNAME[mar])
                if mar not in new or RULES['ccf_load_over_step'] == 'step':
                    new[mar] = (old[mar][0], (addr + 1) & M32)
        elif step:
            raise Unmodelled(upc, 'CCF: bit 60 without a strobe')
        # condition generation (from the old state) and use
        kind, target, falls = flow(upc, x)
        # flow()'s third item is "can fall through": for a jump, end or
        # return that is "conditional"; a call returns, a branch is
        # conditional by kind
        conditional = falls if kind in ('jump', 'end', 'return') else kind == 'branch'
        jf, cnd, em = field(x, 'JMPF'), field(x, 'CNDF'), field(x, 'EM')
        prev_cond = self.cond
        old_r3 = self.r.get(3)
        cond_new, cond_cycle = prev_cond, self.cond_cycle
        tdar = self.tdar
        cycle = len(self.trace)
        em1 = field(x, 'EM1')
        if cnd == 7 and CASE_TAG_SETUP and 0x30 <= em1 <= 0x3f and cndf_free(x):
            # case_tag_setup mdr1 / mdr2 k (CASE_TAG_SETUP): the TGT byte of
            # the named MDR's tag (old value), column 7 - k
            if mekbn.jk(x) == 5 or jf in (9, 0xd):
                raise Unmodelled(upc, 'case_tag_setup in a JMPF %x word (EM1 not free)' % jf)
            src = old[CTS_MDR[em1 & 1]] if CTS_SOURCE == 'mdr' else self.as1_seen
            if src is None or is_poison(src) or is_stale(src) or src is UNKNOWN:
                raise Unmodelled(upc, 'case_tag_setup on %s: %r' % (
                    WNAME[CTS_MDR[em1 & 1]] if CTS_SOURCE == 'mdr' else 'the AS1 input', src))
            tdar = (cycle, self.tgt[CTS_COLUMN((em1 - 0x30) >> 1)][src[0] & 63])
        elif cnd == 7 and cndf_free(x) and em1 in ALF_CONDS:
            # 'cond alf_*' on the set_alf latch (ALF_CONDS, ALF_LATCHED)
            latch = self.alf
            if upc in ALF_PREV_WORDS and RULES['alf_prev'] and self.alu_seen_prev is not None:
                latch = self.alu_seen_prev      # ALF_PREV_WORDS: the previous word's ALU flags
            if latch is None:
                raise Unmodelled(upc, 'CNDF 7 EM1 %02x (%s): no set_alf latch'
                                 % (em1, ALF_CONDS[em1]))
            cond_new, cond_cycle = alf_cond(latch, ALF_CONDS[em1]), cycle
            if em1 == 0x02 and upc in ALF_CARRY_WORDS and not is_poison(latch) \
                    and not any(is_stale(v) for v in latch):
                # ALF_CARRY_WORDS (F3 family (F)): the carry out of the
                # latched add, a + b >= 2^32 unsigned
                a, b, _v = latch
                cond_new = (a[1] & M32) + (b[1] & M32) > M32
            if em1 == 0x03 and upc in ALF_OVF_WORDS and latch is self.alf:
                if self.alf_ovf is None:
                    raise Unmodelled(upc, 'alf_overflow on a latch that is not an add / subtract')
                cond_new = self.alf_ovf and not ALF_OVF_FALSE[0]
            if em1 == 0x05 and upc in ALF_EQUAL_WORDS and not is_poison(latch) \
                    and not any(is_stale(v) for v in latch):
                cond_new = latch[0][1] & M32 == latch[1][1] & M32
            if em1 == 0x08 and upc in ALF_LESS_ZERO_WORDS and latch is self.alf \
                    and not is_poison(latch) and not any(is_stale(v) for v in latch):
                if self.alf_ovf is None:
                    raise Unmodelled(upc, 'alf_less_zero on a latch that is not an add / subtract')
                neg = bool(latch[2] >> 31 & 1)
                cond_new = neg if ALF_LESS_ZERO_MODE[0] == 'sign' else neg != bool(self.alf_ovf)
        elif cnd == 7 and cndf_free(x) and em1 == 0x0d and RULES['lc_ops']:
            cond_new, cond_cycle = lc_cond(self, upc, 0, old_r3), cycle      # lc_zero
        elif cnd == 6 and cndf_free(x) and RULES['lc_ops']:
            cond_new, cond_cycle = lc_cond(self, upc, 1, old_r3), cycle      # lc_one
        elif cnd == 7 and mekbn.jk(x) == 0 and field(x, 'EM1') in TGT_COLUMN:
            # case_tag_setup (thesis p.131): the TGT byte of the tag of
            # the ALU's first input, column by EM1 (only 3a -> 2 VERIFIED)
            if self.as1_seen is None:
                raise Unmodelled(upc, 'case_tag_setup with no ALU input')
            if is_stale(self.as1_seen):
                raise Unmodelled(upc, 'case_tag_setup on a value the harness does not know')
            col = TGT_COLUMN[field(x, 'EM1')]
            tdar = (cycle, self.tgt[col][self.as1_seen[0] & 63])
        elif cnd == 7 and (mekbn.jk(x) == 0 and field(x, 'EM1') in DEREF_SETUP
                           or DEREF_SETUP_WORDS.get(upc) == field(x, 'EM1')):
            tdar = (cycle, self.deref_code(upc, x) << DEREF_SHIFT)
        elif cnd == 7 and cndf_free(x) and field(x, 'EM1') == 0x28 and RULES['em1_28_s1_mrb'] \
                and self.s1_seen is not None and not is_poison(self.s1_seen):
            # RULES['em1_28_s1_mrb'] (U3 third step): the S1 value's tag bit 0
            v = self.s1_seen
            cond_new, cond_cycle = (STALE if is_stale(v) else bool(v[0] & 1)
                                    and RULES['em1_28_s1_mrb'] is True), cycle
        elif cnd == 7 and mekbn.jk(x) == 0 and field(x, 'EM1') in COND_UNKNOWN:
            cond_new, cond_cycle = POISON, cycle
        elif cnd == 7 and cndf_free(x) and field(x, 'EM1') in FLAG_CONDS:
            # a hardware flag (FLAG_CONDS, INFERRED); its value is the harness's
            name = FLAG_CONDS[field(x, 'EM1')]
            if name not in self.flags:
                raise Unmodelled(upc, 'CNDF 7 EM1 %02x: flag %s, value not given'
                                 % (field(x, 'EM1'), name))
            cond_new, cond_cycle = bool(self.flags[name]), cycle
        elif cnd == 7 and mekbn.jk(x) == 0 and field(x, 'EM1') not in (0x09, 0x0a, 0x29):
            raise Unmodelled(upc, 'CNDF 7 EM1 %02x: TGT column or condition UNKNOWN'
                             % field(x, 'EM1'))
        elif cnd and cndf_free(x):
            rule = COND_RULES.get(cnd)
            if rule is None:
                raise Unmodelled(upc, 'CNDF %x (condition not known)' % cnd)
            if self.alu_seen and self.alu_seen[2] is UNKNOWN:
                cond_new, cond_cycle = POISON, cycle    # RULES['as1f3_open_unknown']
            elif is_stale(self.as1_seen) or (self.alu_seen and is_stale(self.alu_seen[2])):
                cond_new, cond_cycle = STALE, cycle     # formed from a value not known
            else:
                cond_new, cond_cycle = rule(self, upc, x, self.as1_seen), cycle
        # sequencing
        if kind == 'jmpf2':
            # case_branch, short base (RULES['jmpf2_case'], INFERRED)
            if not RULES['jmpf2_case']:
                raise Unmodelled(upc, 'JMPF 2 (4-bit; kind not known)')
            d = field(x, 'EM3')
            base = upc + (d - 16 if RULES['jmpf2_case'] == 'signed' and d >= 8 else d)
            if tdar is None or (tdar[0] != 'S' and tdar[0] != cycle - 1):
                raise Unmodelled(upc, 'JMPF 2 case_branch without a set-up (S stage or the'
                                 ' word before)')
            lim = 31 if RULES['jmpf2_tdar5'] else 15
            if base & lim & tdar[1] or tdar[1] > lim:
                raise Unmodelled(upc, 'JMPF 2 case_branch base %04x with TDAR %02x'
                                 % (base, tdar[1]))
            kind, target, falls = 'jump', base | tdar[1], False
            conditional = False
        if jf == 8 and RULES['jmpf8_setup'] and cnd == 7 and field(x, 'EM1') in DEREF_SETUP \
                and upc not in JMPF8_SETUP_GOTO_WORDS:
            pass                        # sequences as JMPF 0 (RULES['jmpf8_setup'])
        elif jf == 8 and RULES['jmpf8_flag'] is True and cnd == 7 and field(x, 'EM1') in FLAG_CONDS:
            pass                        # sequences as JMPF 0 (RULES['jmpf8_flag'], before U3d)
        elif jf == 9 and RULES['jmpf9_call_if']:
            # a conditional call, "if cond" (RULES['jmpf9_call_if']); only
            # the arm not taken is modelled
            if prev_cond is None or is_poison(prev_cond) or is_stale(prev_cond):
                raise Unmodelled(upc, 'JMPF 9 conditional call with no usable condition')
            if bool(prev_cond):
                if not RULES['jmpf9_vlong']:
                    raise Unmodelled(upc, 'JMPF 9 conditional call taken (target reading not'
                                     ' decided)')
                kind, target, conditional = 'call', em, False   # RULES['jmpf9_vlong']
            else:
                kind, conditional = 'next', False
        elif jf == 0xd and RULES['jmpf_d_call_ifnot']:
            # rassy jmpf/9 arm d: 'call', vlong (absolute), 'if not cond'
            if prev_cond is None or is_poison(prev_cond) or is_stale(prev_cond):
                raise Unmodelled(upc, 'JMPF d conditional call with no usable condition')
            if bool(prev_cond):
                kind, conditional = 'next', False
            else:
                kind, target, conditional = 'call', em, False
        elif jf == 0xf and RULES['jmpf_f_call_ifnot']:
            # rassy jmpf/9 arm f: 'call', long (page-relative), 'if not cond'
            if prev_cond is None or is_poison(prev_cond) or is_stale(prev_cond):
                raise Unmodelled(upc, 'JMPF f conditional call with no usable condition')
            if bool(prev_cond):
                kind, conditional = 'next', False
            else:
                kind, target, conditional = 'call', upc & ~0x3ff | em & 0x3ff, False
        elif jf == 8 and RULES['jmpf8_goto_if'] and (
                not cnd or RULES['jmpf8_goto_cndf'] and cnd in JMPF8_GOTO_CNDF
                or upc in JMPF8_CTS_WORDS or upc in JMPF8_FAMA_WORDS or upc in JMPF8_TAG0_WORDS
                or upc in JMPF8_SETUP_GOTO_WORDS
                or RULES['jmpf8_flag'] == 'goto' and cnd == 7 and field(x, 'EM1') in FLAG_CONDS):
            # rassy jmpf/9 arm 8: 'goto' short 'if cond' (RULES['jmpf8_goto_if'])
            if prev_cond is None or is_poison(prev_cond) or is_stale(prev_cond):
                raise Unmodelled(upc, 'JMPF 8 conditional goto with no usable condition')
            if bool(prev_cond) != (JMPF8_FAMA_NOT[0] and upc in JMPF8_FAMA_WORDS
                                   or JMPF8_TAG0_NOT[0] and upc in JMPF8_TAG0_WORDS):
                d = field(x, 'EM3')
                kind, target = 'jump', upc + (d - 16 if mekbn.J4_SIGNED and d >= 8 else d)
            else:
                kind = 'next'
            conditional = False
        elif jf in (8, 9, 0xd, 0xf):
            raise Unmodelled(upc, 'JMPF %x (bit 26 with this kind not decided)' % jf)
        if mekbn.jk(x) == 1 and em == SPECIAL_EM:
            if not (RULES['s9_load_jr'] and upc in S9_LOAD_JR_WORDS):
                raise Unmodelled(upc, 'JMPF 1 EM 7fff (S9, special form UNKNOWN)')
            # rassy's load_jr (S9_LOAD_JR_WORDS): JR := 7ff8 | CNDF & 7, no jump
            sregw.append(('jr', (0, 0x7ff8 | cnd & 7)))
            kind, conditional = 'next', False
        elif mekbn.jk(x) == 1 and upc in LOAD_JR_WORDS and field(x, 'EM3') == 0xf:
            # LOAD_JR_WORDS (F3 family (F)): rassy's load_jr, JR := the target
            sregw.append(('jr', (0, target)))
            kind, conditional = 'next', False
        cj_taken = None
        if kind == 'branch' or (jf & 8 and mekbn.jk(x) in (3, 4, 6)):
            # conditional JMPF a / b / c / e: RULES['cjump_time'] and
            # CJUMP_TAKEN_ON (INFERRED; only b executed)
            if RULES['cjump_time'] is None:
                raise Unmodelled(upc, 'JMPF %x conditional: timing UNKNOWN' % jf)
            if jf not in CJUMP_TAKEN_ON:
                raise Unmodelled(upc, 'JMPF %x conditional: polarity not decided' % jf)
            tested = prev_cond if RULES['cjump_time'] == 'prev' else cond_new
            if tested is None:
                raise Unmodelled(upc, 'JMPF %x conditional with no condition formed' % jf)
            if is_poison(tested):
                raise Unmodelled(upc, 'JMPF %x conditional tests a condition of UNKNOWN'
                                 ' meaning (COND_UNKNOWN)' % jf)
            if is_stale(tested):
                raise Unmodelled(upc, 'JMPF %x conditional tests a condition formed from a'
                                 ' value the harness does not know (STALE)' % jf)
            cj_taken = bool(tested) == CJUMP_TAKEN_ON[jf]
        if jf == 3:
            # S8 case_branch: base | the TGT byte's low 4 bits, set up by
            # the word just before (a CNDF 7, JMPF 0 word)
            btd = tdar          # the TDAR the branch reads
            if upc in CASE_OLD_TDAR_WORDS and RULES['case_old_tdar'] and tdar is not self.tdar:
                btd = self.tdar         # CASE_OLD_TDAR_WORDS: this word's set-up is for later
            if btd is not None and btd[0] == 'S' and RULES['jmpf3_s_tdar']:
                pass                    # the S stage's TDAR (RULES['jmpf3_s_tdar'])
            elif btd is None or not self._tdar_reaches(btd, cycle):
                raise Unmodelled(upc, 'JMPF 3 case_branch without a set-up in the word before')
            if target & (63 if RULES['case_wide'] else 15) & btd[1]:
                raise Unmodelled(upc, 'JMPF 3 case_branch base %04x overlaps TDAR %02x'
                                 % (target, btd[1]))
            if btd[1] > 15 and not RULES['case_wide']:
                raise Unmodelled(upc, 'JMPF 3 TGT byte %02x over 15' % btd[1])
            target |= btd[1] & 15 if RULES['case_wide'] == 'low4' else btd[1]
        if jf == 0xb and RULES['jmpf_b_call'] and kind == 'jump':
            kind = 'call'               # RULES['jmpf_b_call']: taken, it pushes upc + 1
        if mekbn.jk(x) in (3, 4, 6):
            if not RULES['bit26_cond']:
                raise Unmodelled(upc, 'JMPF %x (bit 26 rule off)' % jf)
            if jf & 8 and cj_taken is None:
                raise Unmodelled(upc, 'JMPF %x conditional jump (polarity not decided)' % jf)
            conditional = False
        if kind == 'branch' and cj_taken is not None:
            # JMPF a, a conditional page-relative goto (CJUMP_TAKEN_ON)
            kind, conditional = 'jump', False
        taken = True if cj_taken is None else cj_taken
        if mekbn.jk(x) == 1 and kind in ('jump', 'end', 'return'):
            if kind == 'jump' and upc in JR_PLUS_N_WORDS and field(x, 'EM3') == 0xc:
                # JR_PLUS_N_WORDS (F3 family (F)): rassy's base(goto(N), jr)
                jr = self.sreg.get('jr')
                if jr is None or is_stale(jr) or is_poison(jr):
                    raise Unmodelled(upc, 'JMPF 1 base(goto(N), jr) with no JR value')
                target = (jr[1] + (target >> 4)) & 0x7fff
                em &= ~5        # the key's own EM bits: not a multiway, not a condition
            elif kind == 'jump' and em & 4 and upc in MULTIWAY_JR_WORDS \
                    and RULES['multiway_jr']:
                # rassy's base(goto(jr), base): the low four bits from JR
                # (MULTIWAY_JR_WORDS, INFERENCE)
                jr = self.sreg.get('jr')
                if jr is None or is_stale(jr) or is_poison(jr):
                    raise Unmodelled(upc, 'JMPF 1 goto jr with no JR value')
                target |= (jr[1] + RULES['multiway_jr_add']) & (
                    63 if upc in MULTIWAY_JR6_WORDS else 31 if upc in MULTIWAY_JR5_WORDS else 15)
            elif kind == 'jump' and em & 4:
                # S2b: a multiway, low target bits ORed in at run time
                # from a source not identified (INFERRED, inference doc 2.2)
                raise Unmodelled(upc, 'JMPF 1 EM bit 2: multiway, low-bit source UNKNOWN')
            if conditional:
                if em & 1 and not RULES['j1_bit0_false']:
                    raise Unmodelled(upc, 'JMPF 1 conditional with EM bit 0 set (rule off)')
                if not em & 1 and not RULES['j1_bit0_clear_true']:
                    raise Unmodelled(upc, 'JMPF 1 conditional with EM bit 0 clear')
                if prev_cond is None:
                    raise Unmodelled(upc, 'JMPF 1 %s? with no condition formed' % kind)
                if is_poison(prev_cond):
                    raise Unmodelled(upc, 'JMPF 1 %s? tests a condition of UNKNOWN meaning'
                                     ' (COND_UNKNOWN)' % kind)
                if is_stale(prev_cond):
                    raise Unmodelled(upc, 'JMPF 1 %s? tests a condition formed from a value'
                                     ' the harness does not know (STALE)' % kind)
                if RULES['j1_cond_prev_strict'] and self.cond_cycle != cycle - 1:
                    raise Unmodelled(upc, 'JMPF 1 %s?: COND not formed by the previous word' % kind)
                taken = not prev_cond if em & 1 else bool(prev_cond)
            elif em & 1 and not (em & 4 and upc in MULTIWAY_JR_WORDS and RULES['multiway_jr']):
                # (EM & 7 = 5 at a goto jr is the multiway's own form, as
                # the size dispatches 1c3e / 1c54, docs/pseudo_pimm_microcode.md)
                raise Unmodelled(upc, 'JMPF 1 %s with EM bit 0' % kind)
        elif conditional:
            raise Unmodelled(upc, 'conditional %s (not decided)' % kind)
        push = pop = False
        if not taken:
            nxt = upc + 1               # the other arm is the next word
        elif kind == 'next':
            nxt = upc + 1
        elif kind == 'jump':
            nxt = target
        elif kind == 'call':
            nxt, push = target, True
        elif kind == 'return':
            if not self.mstk:
                raise Unmodelled(upc, 'JMPF 1 return with an empty micro stack')
            nxt, pop = self.mstk[-1], True
        elif kind == 'end':
            nxt = None
        else:
            raise Unmodelled(upc, 'flow kind %s' % kind)
        if upc in MSTK_READ_POP_WORDS:
            # MSTK_READ_POP_WORDS (inert unless a harness fills it): 'mstk' read, popped
            if field(x, 'SC1F') != 0xe or field(x, 'EM1') != 0x13 or field(x, 'SD1F') \
                    or bit(x, mekbn.WRB_BIT) or push or pop or not self.mstk:
                raise Unmodelled(upc, 'mstk read: not the form decided')
            pop = True
        if self._rfar_step:
            if len(self._rfar_step) > 1 or any(n == ('R', 6) for n, _ in regw):
                raise Unmodelled(upc, '++ rfar read twice, or with RFAR written, in one word')
            regw.append((('R', 6), self._rfar_step[0]))
        return {'cycle': len(self.trace), 'micro_pc': upc, 'microword': x,
                'reg_reads': list(self._reads), 'wr': new, 'reg_writes': regw,
                'mem_reads': memr, 'mem_writes': memw,
                'cond': cond_new, 'cond_cycle': cond_cycle, 'tdar': tdar, 'mcf': mcf,
                'flags': flagw, 'alf': alf, 'alf_ovf': alf_ovf, 'sregw': sregw, 'alu_res': res,
                'alu_seen': self.alu_seen, 'ir_pull': ir_pull,
                'push': upc + 1 if push else None, 'pop': pop,
                'next': nxt}

    def commit(self, c):
        """All of a microcycle's state changes at once."""
        self.wr.update(c['wr'])
        if c.get('ir_pull') is not None:
            self.ir = c['ir_pull']      # RULES['sc2_dpt_ir_pull']
        for (f, n), v in c['reg_writes']:
            {'W': self.w, 'A': self.an, 'R': self.r}[f][n] = v
        for a, d in c['mem_writes']:
            self.mem[a] = d
            self.writes.append((c['micro_pc'], a, d))
        self.cond, self.cond_cycle, self.tdar = c['cond'], c['cond_cycle'], c['tdar']
        self.flags.update(c.get('flags') or {})
        if 'alf' in c:
            self.alf = c['alf']
            self.alf_ovf = c.get('alf_ovf')
        if c.get('mcf') is not None:
            self.mcf_log.append((c['micro_pc'], c['mcf']))
        for name, v in c.get('sregw') or ():
            self.sreg_log.append((c['micro_pc'], name, v, self.sreg.get('jr')))
            self.sreg[name] = v
        self.alu_prev = c.get('alu_res')
        self.alu_seen_prev = c.get('alu_seen')
        if c['push'] is not None:
            self.mstk.append(c['push'])
        if c['pop']:
            self.mstk.pop()
        self.trace.append((c['micro_pc'], c['microword']))
        self.cycles.append(c)
        return c['next']

    def call(self, upc, limit=2000):
        """Run a microsubroutine from upc to its return, as a call word
        would (sub-rung "the allocator": 3320)."""
        self.mstk.append(-1)
        n0 = len(self.trace)
        try:
            while upc != -1:
                if upc is None:
                    raise Unmodelled(self.trace[-1][0], 'end inside a microsubroutine')
                if len(self.trace) - n0 >= limit:
                    raise Unmodelled(upc, 'micro step limit')
                upc = self.step(upc)
        except Unmodelled as e:
            e.words = len(self.trace) - n0
            raise
        return len(self.trace) - n0

    def run(self, upc, limit=2000):
        """Run from upc to the end of the machine instruction."""
        n0 = len(self.trace)
        try:
            while upc is not None:
                if len(self.trace) - n0 >= limit:
                    raise Unmodelled(upc, 'micro step limit')
                upc = self.step(upc)
        except Unmodelled as e:
            # held words completed (committed) before the stop
            e.words = len(self.trace) - n0
            raise
        if self.mstk and all(f in END_PENDING_FRAMES for f in self.mstk):
            self.mstk = []              # END_PENDING_FRAMES: 4cc1's frame, dropped at the end
        if self.mstk and self.trace[-1][0] in END_DROPS_MSTK_WORDS:
            self.mstk = []          # END_DROPS_MSTK_WORDS: the end discards the calls
        if self.mstk:
            raise Unmodelled(self.trace[-1][0], 'end with %d return(s) pending' % len(self.mstk))
        return len(self.trace) - n0
