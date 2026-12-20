#!/usr/bin/env python3
"""F3 family (D) of docs/pu_fast_plan.md: the SCSI built-ins run on the held
words from SYNTHETIC pre-states (ref/pu/readme/family_d.md).

    python3 ref/pu/synth_scsi.py [KIND ...] [-v]   the cases, one line per kind
    python3 ref/pu/synth_scsi.py --suite           pins and injections (run_tests.sh)
    python3 ref/pu/synth_scsi.py --inject NAME [KIND ...]

The method is ref/pu/synth_check.py's (family (A)): each case takes the
model's (ref/pimf) state at u3e's step 455 (b_add, INTo,INTo; a boundary it
reaches, so the free lists, R19, R1a and R1f are as the boot leaves them)
and replaces
  - the instruction cell at the next pc: the kind's opcode (decode table
    tag 22, the opcode byte) and the case's x, y, z;
  - the parameter cells the routine reads: (10 : 0) peno, the plain cells
    a4 pecx and a5 pecy (OURS values: the CSP puts them from its own
    parameters, csp_sys_init @139-150 / @3ae-3bd; the tag INTo is OURS,
    as u3_goals' PARAMS);
  - the flag PMPF where the case says so.
Nothing else is touched.  The held words run through routine_check.held_run
(a fresh PU, the dead parts poisoned, the S stage from setup.FORMS), pimf
(ref/pimf/scsi.py, written from VPIM's kblt_b_simple_scsi_init /
kblt_b_scsi_init and PIMOS's scsi_conf.kl1, NOT from the held words) steps
the same state, and routine_check.compare compares R, A, all memory, W1f,
istr, the flags and the next pc, no field masked.

THE BOARD BOUNDARY.  Neither routine touches a device: scsi_init reads
(10 : 0) and writes the two globals VPIM keeps the report and interrupt
variables in, at (10 : 63) / (10 : 61) (INFERENCE, scsi.py); scsi_where
reads pecx / pecy.  The device side of the plan's "1a0 mailbox" is these
cells' values (OURS here); 1a0 was the 6-bit reading of the SC2F b
immediate a0000000 (ref/pu/readme/rassy.md).

SECOND MILESTONE (2026-12-06).  scsi_command / scsi_abort / scsi_reset /
scsi_bus_reset run from pool_pre(): the base plus the held pool init 6342
(the cmdrecn records at screcb, d4 / d5 OURS), with the case's argument
registers and memory (the 7-element vector, the CDB and data strings)
planted.  pimf classifies them by VPIM's exception checks; the held class
is read from the trace (held_class), and a case is class-equal when the
two agree.  6c06 (reached from 6129 and the jump table's unhandled rows)
is cancel + the class-2 micro-trap to the console processor (6c34 / 6c35).
The decisions these kinds need are word-scoped (FAMD2_*, apply_famd2) and
inert in pu.py until this harness fills them.  Pins: PIN, POOL_PIN,
FINDINGS (the class-unequal cases, against VPIM), RECORD, INJECT.

THIRD MILESTONE (2026-12-06).  scsi_command runs past 60c7, the CNDF 7
EM1 1c test: rassy's condition 28, GMI (HELD-SOURCE name; set_GMI 05c5 /
reset_GMI 0700 in the GC driver 05a0, so "GC in progress" is INFERENCE;
its value per case is OURS, GMI_DEFAULT clear).  GMI clear: 6380 fills the
record's three goals (dc_unify, {COD, 210}) and 4d1a queues them, 630b
returns the record to (10 : 5d).  GMI set: 62a9 parks it on (10 : 5a) /
(10 : 5b), goals held; the GC exit 05b6 -> 60d8 drains it (DRAIN_PIN).
outputs_compare checks the five outputs against scsi.simple_outputs
(VPIM's PIM/s kblt_b_simple_scsi_command); OUTPUTS pins them, with the
differences.  Unit 7 (VPIM's FEP unit) enters the FEP packet builder 468d
from 6671 and STOPs at 4690 (HANDOFF): the hand-off the held words make.
busy cases run after a first command left pending (busy_pre); f4p_last
runs the refill 3347 (rassy wr1d).  Decisions FAMD3_* (apply_famd3).

LABELS.  Every result here is SYNTHETIC and MODEL-STARTED.  No kind is done
until it is re-run at a shape the boot reaches (the first scsi_where is
boot instruction 195,117,227).  Cases pimf does not model (a mesh of more
than one PE with PMPF clear) are pinned as UNREACHED, with the held words'
own list pinned in OBSERVED_WHERE (held only: no contract).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import routine_check as RC  # noqa: E402
import synth_check as SC  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import pimf  # noqa: E402
import scsi  # noqa: E402
import state as ST  # noqa: E402

INT = ST.INT
BASE = 'body'           # u3e k 455, b_add (synth_check.BASES)


def I(n):
    return (INT, n & 0xffffffff)


def C(kind, xyz=(7, 8, 9), peno=0, pecx=1, pecy=1, pmpf=False, tweak=None):
    return (kind, xyz, peno, pecx, pecy, pmpf, tweak)


INIT = [C('scsi_init'), C('scsi_init', peno=1), C('scsi_init', peno=5), C('scsi_init', peno=0x7f),
        C('scsi_init', peno=0x12345), C('scsi_init', peno=5, pmpf=True),
        C('scsi_init', (7, 7, 7), peno=3), C('scsi_init', (0xb, 0xc, 0xc), peno=3),
        C('scsi_init', (0xb, 0xc, 0xb), peno=3), C('scsi_init', (2, 2, 9), peno=3),
        C('scsi_init', (0, 1, 2), peno=0x40), C('scsi_init', peno=2, tweak='r19_last'),
        C('scsi_init', peno=2, tweak='f4p_empty')]
WHERE = [C('scsi_where'), C('scsi_where', (0xb, 0, 0)), C('scsi_where', pmpf=True),
         C('scsi_where', pecx=4, pecy=4, pmpf=True), C('scsi_where', pecx=16, pecy=16, pmpf=True),
         C('scsi_where', pecx=2, pecy=1), C('scsi_where', pecx=1, pecy=2),
         C('scsi_where', pecx=2, pecy=2), C('scsi_where', pecx=4, pecy=2),
         C('scsi_where', pecx=8, pecy=1), C('scsi_where', pecx=1, pecy=4),
         C('scsi_where', pecx=1, pecy=8), C('scsi_where', pecx=16, pecy=16),
         C('scsi_where', tweak='r1a_last'), C('scsi_where', tweak='f4p_empty')]
CASES = {'scsi_init': INIT, 'scsi_where': WHERE}

# OBSERVED (2026-12-06): kind -> (cases, equal, distinct held words run)
# the four second-milestone kinds: (cases, equal, class-equal, held words)
PIN = {'scsi_abort': (6, 3, 3, 53),
       'scsi_bus_reset': (5, 2, 2, 43),        # F4 33rd: one more held word run (was 42)
       'scsi_command': (41, 0, 37, 373),
       'scsi_init': (16, 15, 44),      # F4 16th: + the f4p refill case (pimf sized refill at size 4; was 14)
       'scsi_reset': (7, 3, 4, 42),
       'scsi_where': (16, 7, 81)}      # F4 21st: + case 13 (R1a empty: pimf.pop2's refill, r1a_refill_off; was 6); F4 16th: + case 15 'f4p_last', the same (was 5)
# OBSERVED (2026-12-06), held only, no contract: the list the held words
# give where pimf does not model the mesh (case index -> the 4-vectors, or
# the STOP)
# (the first milestone's 1 x 8 and 16 x 16 STOPs at 61e0 / 61ce, ALU operation
# shift_left, run on since the second milestone's FAMD2_WHERE_SHIFT_WORDS:
# 1 x 8 gives a list, 16 x 16 STOPs at 3347, the refill's select d; since
# the third milestone's FAMD3_W1D_WORDS 16 x 16 runs through the refill
# 3347 -> 3366 to a list of 32; 15 is f4p_last, the refill's own case)
OBSERVED_WHERE = {5: [(0, 0, 0, 6)],
                  6: [(0, 0, 0, 6)],
                  7: [(0, 0, 0, 6)],
                  8: [(0, 0, 0, 6), (2, 0, 0, 6)],
                  9: [(0, 0, 0, 6), (2, 0, 0, 6), (4, 0, 0, 6), (6, 0, 0, 6)],
                  10: [(0, 0, 0, 6)],
                  11: [(4, 0, 0, 6), (0, 0, 0, 6)],
                  12: [(241, 0, 0, 6), (243, 0, 0, 6), (245, 0, 0, 6), (247, 0, 0, 6), (249, 0, 0, 6),
                       (251, 0, 0, 6), (253, 0, 0, 6), (255, 0, 0, 6), (177, 0, 0, 6), (179, 0, 0, 6),
                       (181, 0, 0, 6), (183, 0, 0, 6), (185, 0, 0, 6), (187, 0, 0, 6), (189, 0, 0, 6),
                       (191, 0, 0, 6), (64, 0, 0, 6), (66, 0, 0, 6), (68, 0, 0, 6), (70, 0, 0, 6), (72, 0, 0, 6),
                       (74, 0, 0, 6), (76, 0, 0, 6), (78, 0, 0, 6), (0, 0, 0, 6), (2, 0, 0, 6), (4, 0, 0, 6),
                       (6, 0, 0, 6), (8, 0, 0, 6), (10, 0, 0, 6), (12, 0, 0, 6), (14, 0, 0, 6)],
                  14: 'ref/pu STOP 3345: ALU input from a read of memory never written (AS1F 4, AS2F 0)'}
# F4 sixteenth milestone: case 15 ('f4p_last') left this list, pimf now
# models it (the sized refill at size 4, pimf SIZED_REFILL_RUN; it was
# [(0, 0, 0, 6)]).  F4 twenty-first milestone: case 13 left it too, pimf
# now models R1a's refill (pimf.pop2, sized_refill_r; it was [(0, 0, 0, 6)])

_PRE = {}


def base_pre():
    if 'pre' not in _PRE:
        _PRE['pre'] = SC.base_pre(BASE)[0]
    return _PRE['pre']


# -- the second milestone (2026-12-06): scsi_command, scsi_abort, scsi_reset,
# scsi_bus_reset; ref/pu/readme/family_d.md "second milestone" -------------
# THE POOL.  scsi_command takes its command record off the list at (10 : 5d)
# (61f4-6201: MAR1 := a0000000 + 5d, the head popped).  The list is made by
# the held routine 6342 (6323 -> 632b / 6337; reached from start's 2062,
# which the boot harness does not run): 6343-6349 read the plain cells d2,
# d3, d4, d5 into W17, W14, W15, W16; 633c first clears (10 : 50) .. (10 :
# 63) to {ATOM, 0}; then 6355-6360 make three lists from the base W14 on:
# (10 : 5e) W15 records of 8 words, (10 : 5f) W16 of 430h, (10 : 5d) W17 of
# 1030h (the strides 6357 / 635b / 634d-634e).  The CSP's table
# (csp_system_address_table mreg/2, HELD-SOURCE) names d0 slrecn, d1
# trnrecn, d2 cmdrecn, d3 screcb, and PIMM.PARAM gives cmdrecn 16'5 and
# screcb (10 : 16'15C00) (PRINTED; u3_goals.PARAMS).  So the five command
# records are at screcb, 1030h apart: the link from scsi_command to
# PIMM.PARAM's SCSI lines, run on the held words.  d4 and d5 are named by
# neither the CSP's table nor PIMM.PARAM: {INT, 0} here (OURS), the two
# other lists empty.  pool_pre() runs 6342 so on synth_check's base.
POOL_INIT = 0x6342
POOL_D4_D5 = (INT, 0)                   # OURS
CMD_LIST, LIST_8, LIST_430 = 0xa000005d, 0xa000005e, 0xa000005f
# OBSERVED 2026-12-06: (held words, (10 : 5d), records, stride, (10 : 5e), (10 : 5f))
POOL_PIN = (220, '1e:a0015c00', 5, 0x1030, '02:00000000', '02:00000000')
FAMD2_CND1_WORDS = {0x603b, 0x6040, 0x6057, 0x6071, 0x6147, 0x614c, 0x617c, 0x618f}
FAMD2_SHIFT_WORDS = {0x60fb, 0x6101}
FAMD2_MRB_OP_WORDS = {0x6051}
FAMD2_JR_WORDS = {0x65ff, 0x6601, 0x6604, 0x660b, 0x660d, 0x6610}
FAMD2_MULTIWAY_WORDS = {0x60b7, 0x60b9, 0x60bb, 0x60bd, 0x60bf}
FAMD2_PULL_WORDS = {0x614f}
FAMD2_WHERE_SHIFT_WORDS = {0x61ce, 0x61d6, 0x61d7, 0x61e0}
# scsi_command / scsi_reset / scsi_bus_reset have scsi_init's nano-code,
# scsi_abort scsi_where's (setup.py's note): (None, None), OURS as theirs
FAMD2_FORMS = {'scsi_command': (None, None), 'scsi_abort': (None, None),
               'scsi_reset': (None, None), 'scsi_bus_reset': (None, None)}
# the firmware's exception codes (W10 := YR at 6125 / 61b1): 1 at 611c / 61a9
# (the first operand), 2 at 611d / 611e / 61aa (the second), 8 at 611f /
# 6120 / 61ac (a value out of range).  Read as VPIM's _ILLEGAL_INPUT_EXCP
# (1, 2) and _RANGE_OVERFLOW_EXCP (8): INFERENCE, checked case by case
# against VPIM's classification (class-equal).
EXCEPTION_CODES = {1: 'illegal', 2: 'illegal', 8: 'range'}
CLASSED = ('scsi_command', 'scsi_abort', 'scsi_reset', 'scsi_bus_reset')


def apply_famd2():
    PU.CND1_WORDS.update(FAMD2_CND1_WORDS)
    PU.GSET_SHIFT_WORDS.update(FAMD2_SHIFT_WORDS | FAMD2_WHERE_SHIFT_WORDS)
    PU.ALU_EM2_MRB_OP_WORDS.update(FAMD2_MRB_OP_WORDS)
    PU.SPECIAL_DST_WORDS.update(FAMD2_JR_WORDS)
    PU.MULTIWAY_JR_WORDS.update(FAMD2_MULTIWAY_WORDS)
    PU.PULL_WRBF_WORDS.update(FAMD2_PULL_WORDS)
    SU.FORMS.update(FAMD2_FORMS)


# -- the third milestone (2026-12-06): scsi_command past 60c7 ----------------
# GMI.  60c7 is 'cond GMI' (CNDF 7 EM1 1c: position 28 of rassy's condition
# list, HELD-SOURCE name), the ONLY CNDF 7 EM1 1c word of image 2; 60c8
# jumps on it to 60d6.  The flag's only writers are rassy's set_GMI at 05c5
# and reset_GMI at 0700 (MCF sub-keys 0a/1c and 02/1c, HELD-SOURCE names),
# both in 05a0, which collect_garbage calls (02da, 02fb): 05c2-05c5 load
# imskr := MDR1 + 3F then set GMI (the other arm, 05c3, loads + 1F and
# leaves it), 06ff-0700 load imskr := MDR1 and reset it unless 06ff's COND.
# So GMI follows the interrupt mask imskr (INFERENCE); its meaning is not
# printed anywhere held.  Its value at a boot shape is OURS: each accepted
# case runs with GMI clear (the default here, OURS) and some with GMI set.
#   - GMI clear: 6380 completes the record AT ONCE: three {COD, 210} goals
#     (the record's goal cells c04-c06, made at 6092-609e; {COD, 210} is
#     the dc_unify goal, u3e.md) unify NewData with the data string,
#     TransferredLength with 0 and Result with c13 << 16 | c14 << 8 | c12,
#     and 4d1a enqueues each; 630b returns the record to (10 : 5d) and 6311
#     looks at the (10 : 54 / 56 / 58) queues.
#   - GMI set: 62a9 puts the record on (10 : 5b) (with (10 : 5a)) and the
#     goals stay unqueued in the record; 60d8-60e2 later drain (10 : 5a)
#     through the same 6380 / 630b / 6311.
# No word on either arm reads or writes a device (no misc command): the
# hand-off is the record and these queues (family_d.md "third milestone").
FAMD3_GMI_EM1 = 0x1c
DRAIN = 0x60d8                          # 05b6's goto: the drain loop of (10 : 5a)
GMI_DEFAULT = [False]                   # OURS: the flag's value at a boot shape
# 6099 is 'dpt_ir_pull' (SC2F 3) with WRBF set, as 614f: the second cell
# into IR before 609a / 609e / 609f / 60a0 write @(r0) / @(r2) / @(r3) /
# @(r1) (rassy), the four registers of the second cell.  Without it the
# outputs go to the first cell's registers and A1b (the opcode byte's low
# five bits).  INFERENCE, word-scoped.
FAMD3_PULL_WORDS = {0x6099}
# 638d / 638e: rassy 'shift_left' 10 / 8 (the Result's c13 << 16, c14 << 8)
FAMD3_SHIFT_WORDS = {0x638d, 0x638e}
# 666d: 'cond carry' (CNDF 1) on the record's cell a (the LUN) - C0, the
# FEP unit's arm (65f5: unit 7) on its way to the packet builder 468d; the
# previous word's COND, as FAMD2_CND1_WORDS.  INFERENCE, word-scoped;
# discriminated only by the STOP (666d without it, 4690 with it).
FAMD3_CND1_WORDS = {0x666d}
# 3347: the sized allocator's refill, rassy [.., wr1d, hp, ..]: S1 = W1d,
# select d with WRBF clear and EM1 1d, as 3452 / 0e0b (pu
# LONG_EM1_FREE_W_WORDS).  Name HELD-SOURCE, INFERENCE as 3452's.
FAMD3_W1D_WORDS = {0x3347}


def apply_famd3():
    PU.FLAG_CONDS[FAMD3_GMI_EM1] = 'GMI'
    PU.PULL_WRBF_WORDS.update(FAMD3_PULL_WORDS)
    PU.GSET_SHIFT_WORDS.update(FAMD3_SHIFT_WORDS)
    PU.CND1_WORDS.update(FAMD3_CND1_WORDS)
    PU.LONG_EM1_FREE_W_WORDS.update(FAMD3_W1D_WORDS)


POOL_EMPTY = [False]                    # injection 'synth_scsi_pool_empty': cmdrecn 0


def pool_run(d2=None):
    """the held pool init 6342 on the base: -> (p, words)"""
    st = base_pre()
    p = RC.held_pu(st, st.npc)
    p.mem[0xd4] = p.mem[0xd5] = POOL_D4_D5
    if d2 is not None:
        p.mem[0xd2] = d2
    n = p.call(POOL_INIT, limit=4000)
    return p, n


def pool_pre():
    key = ('pool', POOL_EMPTY[0])
    if key not in _PRE:
        p, _ = pool_run(I(0) if POOL_EMPTY[0] else None)
        st = base_pre().copy()
        st.npc = base_pre().npc
        for a, w in p.mem.items():
            st.mem[a] = RC.plain(w)
        _PRE[key] = st
    return _PRE[key]


def pool_observed():
    p, n = pool_run()
    head = RC.plain(p.mem[CMD_LIST])
    recs, a = [], head
    while a[0] == 0x1e and len(recs) < 64:
        recs.append(a[1])
        a = RC.plain(p.mem[a[1]])
    stride = recs[1] - recs[0] if len(recs) > 1 else None
    return (n, ST.fmt(head), len(recs), stride, ST.fmt(RC.plain(p.mem[LIST_8])),
            ST.fmt(RC.plain(p.mem[LIST_430])))


VL, CDB, BUF, BUF2, V4, UV = 0xe0400100, 0xe0400140, 0xe0400180, 0xe04001c0, 0xe0400200, 0xe0400210
CMD_MEM = ((CDB, (ST.CDESC, 0x1b000002)), (CDB + 1, (INT, 0x12000000)), (CDB + 2, (INT, 0x24000000)),
           (CDB + 3, (INT, 0)),
           (BUF, (ST.CDESC, 0x03000004)), (BUF + 1, (INT, 0)), (BUF + 2, (INT, 0)),
           (BUF + 3, (INT, 0)), (BUF + 4, (INT, 0)),
           (BUF2, (ST.CDESC, 0x0400000a)),                      # a 16-bit string
           (UV, (ST.UNDF, UV)))


def cmd(elems=None, obj=None, vec=None, cdb=None, cell2=0x0a0b0c0d, gmi=None, mem=()):
    """a scsi_command case: x 7, y 8, z 9, the second cell's a b c d; gmi
    the flag GMI (third milestone; default GMI_DEFAULT[0]), mem more cells"""
    e = E0 if elems is None else elems
    m = CMD_MEM + ((VL, (ST.VDESC, VL + 3)), (VL + 1, I(len(e))), (VL + 2, I(len(e)))) + \
        tuple((VL + 3 + i, w) for i, w in enumerate(e))
    if cdb is not None:
        m += ((CDB, (ST.CDESC, cdb)),)
    t = {'pool': True, 'cell2': cell2, 'mem': m + tuple(mem),
         'an': {7: obj or I(0), 8: vec or (ST.VECT, VL)}}
    if gmi is not None:
        t['gmi'] = gmi
    return C('scsi_command', tweak=t)


def el(i, w, e=None):
    e = list(E0 if e is None else e)
    e[i] = w
    return e


def two(kind, an, cell2=None, mem=()):
    ext = {'pool': True, 'an': an, 'mem': mem + ((UV, (ST.UNDF, UV)),)}
    if cell2 is not None:
        ext['cell2'] = cell2
    return C(kind, tweak=ext)


E0 = [I(1), I(0), (ST.STRG, CDB), I(0), I(0), (ST.STRG, BUF), I(0)]
COMMAND = [cmd(), cmd(el(1, I(0x7ff))), cmd(el(4, I(2))), cmd(el(6, I(1))), cmd(el(3, I(16))),
           cmd(el(4, I(1), el(3, I(16)))), cmd(el(4, I(2), el(6, I(4)))),
           cmd(obj=(ST.ATOM, 5)), cmd(obj=(ST.REF, UV)), cmd(vec=I(3)),
           cmd(el(0, I(8))), cmd(el(0, I(0xffffffff))), cmd(el(0, (ST.ATOM, 1))),
           cmd(el(0, (ST.REF, UV))), cmd(el(1, I(0x800))), cmd(el(2, I(0))),
           cmd(el(2, (ST.STRG, BUF2))), cmd(cdb=0x13000002), cmd(cdb=0x03000003),
           cmd(cdb=0x0b000003), cmd(el(3, I(0x4001))), cmd(el(3, I(0xffffffff))),
           cmd(el(3, I(17))), cmd(el(4, I(3))), cmd(el(5, I(0))), cmd(el(6, I(17))),
           cmd(el(6, I(0xffffffff))), cmd(el(4, I(2), el(3, I(16), el(6, I(4))))),
           cmd(el(4, I(2), el(6, I(17)))), cmd(el(6, I(16))), cmd(el(6, I(15))),
           cmd(el(3, I(16), el(6, I(4))))]
ABORT = [two('scsi_abort', {7: I(0), 8: I(3)}), two('scsi_abort', {7: I(0x10000), 8: I(0)}),
         two('scsi_abort', {7: (ST.ATOM, 0), 8: I(3)}), two('scsi_abort', {7: I(0), 8: (ST.ATOM, 3)}),
         two('scsi_abort', {7: (ST.REF, UV), 8: I(3)})]
RESET = [two('scsi_reset', {7: I(0), 8: I(1), 9: I(0)}, 0x0a000000),
         two('scsi_reset', {7: I(0x10000), 8: I(7), 9: I(0x7ff)}, 0x0b000000),
         two('scsi_reset', {7: I(0), 8: I(8), 9: I(0)}, 0x0a000000),
         two('scsi_reset', {7: I(0), 8: I(1), 9: I(0x800)}, 0x0a000000),
         two('scsi_reset', {7: (ST.ATOM, 0), 8: I(1), 9: I(0)}, 0x0a000000),
         two('scsi_reset', {7: I(0), 8: (ST.ATOM, 1), 9: I(0)}, 0x0a000000)]
VM = ((V4, I(0)), (V4 + 1, I(0)), (V4 + 2, I(0)), (V4 + 3, I(6)))
BUS = [two('scsi_bus_reset', {7: (scsi.VECT4, V4)}, mem=VM),
       two('scsi_bus_reset', {7: I(0)}, mem=VM),
       two('scsi_bus_reset', {7: (scsi.VECT4, V4)}, mem=VM[:3] + ((V4 + 3, I(8)),)),
       two('scsi_bus_reset', {7: (scsi.VECT4, V4)}, mem=((V4, I(1)),) + VM[1:])]
CASES.update({'scsi_command': COMMAND, 'scsi_abort': ABORT, 'scsi_reset': RESET,
              'scsi_bus_reset': BUS})
# brief item 4: scsi_init's Obj takes (10 : 0)'s tag (615b-615d on the held
# words); peno tagged other than INTo discriminates it
INIT.extend([C('scsi_init', peno=3, tweak={'peno_word': (ST.ATOM, 3)}),
             C('scsi_init', peno=1, tweak={'peno_word': (ST.INTx, 1)})])

# -- the third milestone's cases (2026-12-06) --------------------------------
# scsi_command past 60c7: case 0 with GMI set; the FEP's unit 7 (INQUIRY,
# both GMI values: the unit test 65f5 comes first); TEST UNIT READY (CDB
# bytes 0); Direction 1 with a CDB that is neither (28h); SCSI = INT 5 (the
# NewSCSI output); and on 'busy' pre-states, after case 0 ran with GMI set
# (its record pending on (10 : 5a) / (10 : 5b)): case 0 with GMI clear and
# set, scsi_abort / scsi_reset / scsi_bus_reset's case 0.  The refill: f4p's
# last cell taken (f4p_last) for scsi_init and scsi_where.
TUR_MEM = ((CDB + 1, I(0)), (CDB + 2, I(0)))
RD_MEM = ((CDB + 1, I(0x28000000)),)
D3_COMMAND = 32                         # the first third-milestone command case
COMMAND.extend([cmd(gmi=True), cmd(el(0, I(7))), cmd(el(0, I(7)), gmi=True), cmd(mem=TUR_MEM),
                cmd(el(4, I(1)), mem=RD_MEM), cmd(el(4, I(1), el(3, I(16))), mem=RD_MEM),
                cmd(obj=I(5))])


def _busy(case, gmi=None):
    t = dict(case[6], busy=True)
    if gmi is not None:
        t['gmi'] = gmi
    return case[:6] + (t,)


COMMAND.extend([_busy(cmd()), _busy(cmd(gmi=True))])
ABORT.append(_busy(ABORT[0]))
RESET.append(_busy(RESET[0]))
BUS.append(_busy(BUS[0]))
INIT.append(C('scsi_init', peno=2, tweak='f4p_last'))
WHERE.append(C('scsi_where', tweak='f4p_last'))


def _decisions_key():
    """the decision sets busy_pre's first run depends on (an injection
    that changes them gives another busy state)"""
    return (tuple(sorted(PU.FLAG_CONDS)),) + tuple(frozenset(getattr(PU, n)) for n in SAVED_SETS) + \
        (tuple(sorted(SU.FORMS)), GMI_DEFAULT[0], tuple(sorted(pimf.INJECTED)))


def busy_pre(gmi):
    """the third milestone's 'commands pending' pre-state: pool_pre after
    the held words ran scsi_command's case 0 with GMI = gmi (memory and the
    R registers carried; the A registers and the instruction cells are the
    next case's).  GMI set leaves the record on (10 : 5a) / (10 : 5b)."""
    key = ('busy', gmi, POOL_EMPTY[0], _decisions_key())
    if key not in _PRE:
        first = cmd(gmi=gmi)
        st0 = make(first)
        # (under an injection that STOPs the first command, the state it
        # reached is carried: the busy cases then move, which counts)
        p, _, _, stop = RC.held_run(st0, 'scsi_command')
        pre = pool_pre()
        st = pre.copy()
        st.npc = pre.npc
        for a, w in p.mem.items():
            # the first command's 7-vector, freed onto f3p / f7p, is the
            # next case's planted vector: those two lists keep pool_pre's
            if a not in (0xa0000003, 0xa0000007):
                st.mem[a] = RC.plain(w)
        for k, w in p.r.items():
            if k != 4:                  # the pc: the next case's instruction
                st.r[k] = RC.plain(w)
        _PRE[key] = st
    return _PRE[key]


def make(case):
    kind, (x, y, z), peno, pecx, pecy, pmpf, tweak = case
    ext = tweak if isinstance(tweak, dict) else {}
    pre = busy_pre(ext['busy']) if 'busy' in ext else pool_pre() if ext.get('pool') else base_pre()
    st = pre.copy()
    st.npc = pre.npc
    tag, op = SC.opcode(kind)
    st.mem[pre.npc] = (tag, op << 24 | x << 16 | y << 8 | z)
    if 'cell2' in ext:                  # a two-cell instruction's second cell
        st.mem[pre.npc + 1] = (0, ext['cell2'])
    st.mem[scsi.PENO] = ext.get('peno_word', I(peno))
    st.mem[scsi.PECX] = I(pecx)
    st.mem[scsi.PECY] = I(pecy)
    st.flags['PMPF'] = pmpf
    if ext.get('pool'):
        st.flags['GMI'] = ext.get('gmi', GMI_DEFAULT[0])
    for k, w in ext.get('an', {}).items():
        st.an[k] = w
    for a, w in ext.get('mem', ()):
        st.mem[a] = w
    if tweak == 'r19_last':         # R19's list ends at its head: the cell holds nil
        st.mem[st.r[0x19][1]] = ST.NIL
    elif tweak == 'r1a_last':       # R1a's two-cell list ends at its head
        st.mem[st.r[0x1a][1]] = ST.NIL
    elif tweak == 'f4p_empty':      # the 4-cell free list (10 : 4) empty
        st.mem[0xa0000004] = ST.NIL
    elif tweak == 'f4p_last':
        # third milestone: (10 : 4)'s list ends at its head (the head's
        # link nil), as r19_last: 3343-3346 pop the head and test the
        # LINK read at 3344, so the refill 3347 -> 3366 runs when the
        # last cell is taken; the list is never empty on the held words
        # (f4p_empty is outside that invariant: STOP 3345, a read of the
        # cell at nil's value)
        st.mem[st.mem[0xa0000004][1]] = ST.NIL
    return st


def held_list(p, w):
    """the held words' scsi_where result read off p's memory"""
    out = []
    for _ in range(64):
        if w[0] != ST.LIST:
            return out if w == ST.NIL else out + ['tail %s' % ST.fmt(w)]
        car = RC.plain(p.mem.get(w[1]))
        if car is None or car[0] != scsi.VECT4:
            out.append('car %s' % ST.fmt(car))
        else:
            out.append(tuple(RC.plain(p.mem.get(car[1] + i))[1] for i in range(4)))
        w = RC.plain(p.mem.get(w[1] + 1))
    return out + ['...']


def held_class(p, stop):
    """the held words' exit, as command_class names it: 'exception
    illegal' / 'exception range' (the exception routine 1924 entered, the
    code W10 by EXCEPTION_CODES), 'suspend' (4d70 entered), 'accepted'
    (scsi_command's record made: 6073 run), else the STOP"""
    words = [u for u, _ in p.trace]
    if 0x1924 in words:
        code = RC.plain(p.w.get(0x10))
        return 'exception %s' % EXCEPTION_CODES.get(code[1] if code else None, 'code %s' % (code,))
    if any(0x4d70 <= u <= 0x4d8f for u in words):
        return 'suspend'
    if 0x6073 in words:
        return 'accepted'
    return stop or 'end'


OUT_NAMES = ('NewData', 'TransferredLength', 'ID', 'Result', 'NewSCSI')


def held_outputs(p, case):
    """scsi_command's five outputs on the held words (third milestone): the
    registers z and the second cell's four, in VPIM's order (OUT_NAMES).
    An output holding {REFo, v} with a {COD, 210} goal in the record's goal
    cells (c04-c06) whose second argument is that variable is given as
    ('goal', its first argument, 'queued' when the goal's link cell is no
    longer {ATOM, 0} (4d1a ran) else 'held'); else the word itself.  Also
    where the record ends: '(10 : 5d)' (back on the free list), '(10 : 5b)'
    (the GMI-set queue) or the cell."""
    _, (x, y, z), _, _, _, _, ext = case
    c2 = ext['cell2']
    regs = (z, c2 >> 24 & 255, c2 >> 16 & 255, c2 >> 8 & 255, c2 & 255)
    rec = (RC.plain(p.an.get(regs[2])) or (0, 0))[1]     # ID: the record's address
    goals = {}
    for i in range(4, 7):
        g = RC.plain(p.mem.get(rec + i))
        if not g or g[0] != 0x0a:
            continue
        hd = RC.plain(p.mem.get(g[1]))
        if not hd or hd[0] != 0x3c or RC.plain(p.mem.get(g[1] + 12)) != (0x26, 0x210):
            continue
        arg2 = RC.plain(p.mem.get(g[1] + 2))
        link = RC.plain(p.mem.get(g[1] + 15))
        goals[arg2] = (ST.fmt(RC.plain(p.mem.get(g[1] + 1))),
                       'held' if link == (ST.ATOM, 0) else 'queued')
    out = []
    for r in regs:
        w = RC.plain(p.an.get(r))
        out.append(('goal',) + goals[w] if w in goals else ST.fmt(w) if w else None)
    where = ('(10 : 5d)' if RC.plain(p.mem.get(CMD_LIST, (0, 0)))[1] == rec
             else '(10 : 5b)' if RC.plain(p.mem.get(0xa000005b, (0, 0)))[1] == rec else '?')
    return tuple(out), where


def pimf_simple(st):
    """pimf's (VPIM PIM/s) outputs for the case's pre-state (scsi.simple_outputs)"""
    m = pimf.Machine(st.copy(), st.npc)
    v = st.mem[st.npc][1]
    m.x, m.y, m.z = v >> 16 & 255, v >> 8 & 255, v & 255
    return scsi.simple_outputs(m)


def outputs_compare(case):
    """an accepted scsi_command case that ends: (held outputs, where the
    record ends, the outputs that differ from VPIM's PIM/s values as
    'Name held / vpim').  A goal's value counts as the output's value when
    the goal is queued; a goal still held in the record (GMI set) is
    'pending' and not compared; VPIM's 'deferred' is not compared; 'data'
    is the Data element's word ('data+inquiry' too: the bytes VPIM writes
    in are not compared)."""
    st = make(case)
    p, pc, n, stop = RC.held_run(st, 'scsi_command')
    if stop or held_class(p, stop) != 'accepted':
        return None
    outs, where = held_outputs(p, case)
    want = pimf_simple(st)
    data = ST.fmt(RC.plain(st.mem[RC.plain(st.an[case[1][1]])[1] + 3 + 5]))
    diffs = []
    for name, h in zip(OUT_NAMES, outs):
        w = want[name]
        if isinstance(h, tuple):
            if h[2] != 'queued':
                continue
            h = h[1]
        if w == 'deferred':
            continue
        w = data if w in ('data', 'data+inquiry') else ST.fmt(w)
        if h != w:
            diffs.append('%s %s / %s' % (name, h, w))
    return outs, where, tuple(diffs)


def pimf_class(msg):
    """pimf's Unreached message -> the class ('scsi_command: exception
    range 1 (not modelled)' -> 'exception range')"""
    body = msg.split(': ', 1)[-1].replace(' (not modelled)', '')
    return ' '.join(w for w in body.split() if not w.isdigit())


def run_case(case):
    """-> (result, words, detail, observed)"""
    st = make(case)
    kind = case[0]
    p, pc, n, stop = RC.held_run(st, kind)
    words = {u for u, _ in p.trace}
    if kind in CLASSED:
        obs = held_class(p, stop)
    else:
        obs = stop or (held_list(p, RC.plain(p.an.get(case[1][0]))) if kind == 'scsi_where' else None)
    post = st.copy()
    post.npc = st.npc
    try:
        pimf.Machine(post, st.npc).step()
    except pimf.Unreached as e:
        if kind in CLASSED and str(e).startswith(kind + ': ') and '(not modelled)' in str(e):
            want = pimf_class(str(e))
            return ('class-equal' if want == obs else 'class-unequal'), words, \
                'pimf %s, held %s%s' % (want, obs, '; ' + stop if stop else ''), obs
        return 'UNREACHED', words, 'pimf: %s%s' % (e, '; ' + stop if stop else ''), obs
    if stop:
        return 'STOP', words, stop, obs
    d = RC.compare(post, p, pc)
    return ('equal' if not d else 'unequal'), words, '; '.join(d[:3]), obs


def fmt_case(c):
    kind, xyz, peno, pecx, pecy, pmpf, tweak = c
    if isinstance(tweak, dict):
        if 'peno_word' in tweak:
            return '%s peno %s' % (kind, ST.fmt(tweak['peno_word']))
        mem = dict(tweak.get('mem', ()))
        an = ' '.join('A%x %s' % (k, ST.fmt(w)) for k, w in sorted(tweak['an'].items()))
        if kind == 'scsi_command':
            n = mem[VL + 1][1]
            return '%s %s [%s] cdb %s' % (kind, an, ', '.join(ST.fmt(mem[VL + 3 + i]) for i in range(n)),
                                          ST.fmt(mem[CDB]))
        if kind == 'scsi_bus_reset':
            return '%s %s [%s]' % (kind, an, ', '.join(ST.fmt(mem[V4 + i]) for i in range(4)))
        return '%s %s' % (kind, an)
    return '%s x,y,z %s peno %x pecx %d pecy %d%s%s' % (kind, ','.join('%x' % v for v in xyz), peno,
                                                         pecx, pecy, ' PMPF' if pmpf else '',
                                                         ' ' + tweak if tweak else '')


def run_kind(kind, verbose=False, quiet=False):
    res, words = [], set()
    for c in CASES[kind]:
        r, w, det, obs = run_case(c)
        words |= w
        res.append((c, r, det, obs))
        if verbose or (r != 'equal' and not quiet):
            print('   %-50s %s%s%s' % (fmt_case(c), r, ': ' + det if det else '',
                                      '  held %s' % (obs,) if r != 'equal' and obs else ''))
    eq = sum(1 for x in res if x[1] == 'equal')
    ceq = sum(1 for x in res if x[1] == 'class-equal')
    return len(res), eq, ceq, len(words), res


def report(kinds, verbose=False, quiet=False):
    out = {}
    for k in kinds:
        n, eq, ceq, nw, _ = run_kind(k, verbose and not quiet, quiet)
        out[k] = (n, eq, ceq, nw) if k in CLASSED else (n, eq, nw)
        if not quiet:
            print('%-14s %2d SYNTHETIC cases, %2d equal,%s %3d held words'
                  % (k, n, eq, ' %2d class-equal,' % ceq if k in CLASSED else '', nw))
    return out


def findings():
    """the cases whose class differs between pimf (VPIM) and the held
    words: kind -> [(case index, 'pimf <class> / held <class>')]"""
    out = {}
    for k in CLASSED:
        for i, c in enumerate(CASES[k]):
            r, _, det, obs = run_case(c)
            if r == 'class-unequal':
                out.setdefault(k, []).append((i, det.split(';')[0]))
    return out


def record_observed():
    """scsi_command's accepted case 0 on the held words: the cells of the
    record (a0015c00 + i) that differ from the pool, and the free-list
    cells, as (offset or address, value)"""
    st = make(COMMAND[0])
    p, pc, n, stop = RC.held_run(st, 'scsi_command')
    out = []
    for a in sorted(p.mem):
        w = RC.plain(p.mem[a])
        if st.mem.get(a) != w and (0xa0015c00 <= a < 0xa0015c30 or a < 0xa0000010):
            out.append(('%x' % a, ST.fmt(w)))
    return stop.split(':')[0] if stop else None, tuple(out)


def outputs_all():
    """case index -> outputs_compare for every accepted command case that ends"""
    out = {}
    for i, c in enumerate(COMMAND):
        r = outputs_compare(c)
        if r is not None:
            out[i] = r
    return out


def drain_observed():
    """the GC's exit 05b6 -> 60d8 (the drain of (10 : 5a)) on busy_pre(True),
    GMI clear: (the STOP, the pending record's three goals (first
    argument, queued / held), (10 : 5a), (10 : 5d))"""
    st = busy_pre(True)
    p = RC.held_pu(st, st.npc)
    p.flags['GMI'] = False
    stop = None
    try:
        p.call(DRAIN, limit=4000)
    except PU.Unmodelled as e:
        stop = str(e).split(':')[0]
    rec = 0xa0015c00
    goals = []
    for i in range(4, 7):
        g = RC.plain(p.mem[rec + i])[1]
        goals.append((ST.fmt(RC.plain(p.mem[g + 1])),
                      'held' if RC.plain(p.mem[g + 15]) == (ST.ATOM, 0) else 'queued'))
    return (stop, tuple(goals), ST.fmt(RC.plain(p.mem[0xa000005a])), ST.fmt(RC.plain(p.mem[CMD_LIST])))


def handoff_observed():
    """the FEP's unit 7 (COMMAND[D3_COMMAND + 1]): (the STOP, whether the
    held words entered the packet builder 468d from 6671, and 65f5's unit
    test word 6662 run)"""
    c = COMMAND[D3_COMMAND + 1]
    st = make(c)
    p, _, _, stop = RC.held_run(st, 'scsi_command')
    tr = [u for u, _ in p.trace]
    entered = any(a == 0x6671 and b == 0x468d for a, b in zip(tr, tr[1:]))
    return (stop.split(':')[0] if stop else None, entered, 0x6662 in tr)


def held_words():
    w = set()
    for k in CASES:
        for c in CASES[k]:
            w |= run_case(c)[1]
    return w


# -- injections (each a decision of this step; OBSERVED in INJECT) -----------
def _inj_shl_off():
    PU.GSET_SHIFT_WORDS.difference_update(PU.SCSI_SHIFT_WORDS)


def _inj_3346_stamped():
    PU.TGIF3_S1_PLAIN_WORDS.clear()


def _inj_form_off():
    for k in ('scsi_init', 'scsi_where'):
        SU.FORMS.pop(k, None)


def _inj_model(name):
    return lambda: pimf.INJECTED.add(name)


INJECTIONS = {
    'synth_scsi_shl_off': _inj_shl_off,
    'synth_scsi_3346_stamped': _inj_3346_stamped,
    'synth_scsi_form_off': _inj_form_off,
    'model_scsi_obj_shift8': _inj_model('scsi_obj_shift8'),
    'model_scsi_info_vpim': _inj_model('scsi_info_vpim'),
    'model_scsi_mailbox_swap': _inj_model('scsi_mailbox_swap'),
    'model_scsi_where_unit0': _inj_model('scsi_where_unit0'),
    # the second milestone
    'synth_scsi_d2_cnd1_off': lambda: PU.CND1_WORDS.difference_update(FAMD2_CND1_WORDS),
    'synth_scsi_d2_cdb_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(FAMD2_SHIFT_WORDS),
    'synth_scsi_d2_mrb_op_off': lambda: PU.ALU_EM2_MRB_OP_WORDS.difference_update(FAMD2_MRB_OP_WORDS),
    'synth_scsi_d2_jr_off': lambda: PU.SPECIAL_DST_WORDS.difference_update(FAMD2_JR_WORDS),
    'synth_scsi_d2_multiway_off': lambda: PU.MULTIWAY_JR_WORDS.difference_update(FAMD2_MULTIWAY_WORDS),
    'synth_scsi_d2_pull_off': lambda: PU.PULL_WRBF_WORDS.difference_update(FAMD2_PULL_WORDS),
    'synth_scsi_where_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(FAMD2_WHERE_SHIFT_WORDS),
    'synth_scsi_d2_form_off': lambda: [SU.FORMS.pop(k, None) for k in FAMD2_FORMS],
    'synth_scsi_pool_empty': lambda: POOL_EMPTY.__setitem__(0, True),
    'model_scsi_obj_int_tag': _inj_model('scsi_obj_int_tag'),
    'model_scsi_cmd_no_cdb_check': _inj_model('scsi_cmd_no_cdb_check'),
    'model_scsi_no_r03': _inj_model('scsi_no_r03'),
    'model_scsi_reset_w4_low': _inj_model('scsi_reset_w4_low'),
    # the third milestone
    'synth_scsi_d3_gmi_off': lambda: PU.FLAG_CONDS.pop(FAMD3_GMI_EM1, None),
    'synth_scsi_d3_gmi_set': lambda: GMI_DEFAULT.__setitem__(0, True),
    'synth_scsi_d3_pull_off': lambda: PU.PULL_WRBF_WORDS.difference_update(FAMD3_PULL_WORDS),
    'synth_scsi_d3_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(FAMD3_SHIFT_WORDS),
    'synth_scsi_d3_cnd1_off': lambda: PU.CND1_WORDS.difference_update(FAMD3_CND1_WORDS),
    'synth_scsi_d3_w1d_off': lambda: PU.LONG_EM1_FREE_W_WORDS.difference_update(FAMD3_W1D_WORDS),
    'model_scsi_simple_time_out_0c': _inj_model('scsi_simple_time_out_0c'),
}
# OBSERVED 2026-12-06: the class-unequal cases, each a FINDING against VPIM
# (ref/pu/readme/family_d.md "second milestone"): the firmware checks
# Length + DataPos against the data string's length for every Direction
# (VPIM skips it for Direction 0, its 91.6.24 revision) and never DataPos
# alone (VPIM: DataPos >= the length, DataPos not 0, is range overflow);
# scsi_bus_reset's Node other than this PE's (10 : 0) is code 8 (VPIM:
# illegal input).
FINDINGS = {'scsi_command': [(25, 'pimf exception range, held accepted'),
                             (28, 'pimf exception range, held accepted'),
                             (29, 'pimf exception range, held accepted'),
                             (31, 'pimf accepted, held exception range')],
            'scsi_bus_reset': [(3, 'pimf exception illegal, held exception range')]}
# OBSERVED 2026-12-06, held only: scsi_command's case 0 up to the STOP at 60c7
# (CNDF 7 EM1 1c, GMI: not modelled): the record taken from (10 : 5d) at
# screcb, and the 7-element vector freed (f3p / f7p)
RECORD = (None,
          (('a0000003', '11:e0400100'), ('a0000007', '11:e0400103'), ('a0015c01', '02:00000000'),
           ('a0015c02', '00:00000005'), ('a0015c03', '39:e0004780'), ('a0015c04', '0a:e0004f58'),
           ('a0015c05', '0a:e0004f68'), ('a0015c06', '0a:e0004f78'), ('a0015c07', '0e:e0400180'),
           ('a0015c08', '00:00000000'), ('a0015c09', '00:00000001'), ('a0015c0a', '00:00000000'),
           ('a0015c0b', '00:00000000'), ('a0015c0c', '00:00000006'), ('a0015c0d', '00:00000000'),
           ('a0015c0e', '00:00000000'), ('a0015c0f', '00:00000000'), ('a0015c10', '00:00000000'),
           ('a0015c11', '00:00000000'), ('a0015c12', '00:00000000'), ('a0015c13', '00:00000002'),
           ('a0015c14', '00:0000000c'), ('a0015c15', '00:00000000'), ('a0015c17', '00:12000000'),
           ('a0015c18', '00:24000000')))
# OBSERVED 2026-12-06 (third milestone): scsi_command's accepted cases that end:
# case -> (the five outputs NewData, TransferredLength, ID, Result, NewSCSI;
# where the record ends; the outputs unlike VPIM's PIM/s values, held / vpim)
OUTPUTS = {0: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                ('goal', '00:00020c00', 'queued'), '00:00000000'),
               '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           1: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                ('goal', '00:00020c00', 'queued'), '00:00000000'),
               '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           3: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                ('goal', '00:00020c00', 'queued'), '00:00000000'),
               '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           4: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                ('goal', '00:00020c00', 'queued'), '00:00000000'),
               '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           5: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                ('goal', '00:00020c00', 'queued'), '00:00000000'),
               '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           19: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                 ('goal', '00:00020c00', 'queued'), '00:00000000'),
                '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           25: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                 ('goal', '00:00020c00', 'queued'), '00:00000000'),
                '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           29: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                 ('goal', '00:00020c00', 'queued'), '00:00000000'),
                '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           30: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                 ('goal', '00:00020c00', 'queued'), '00:00000000'),
                '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           32: ((('goal', '02:00000000', 'held'), ('goal', '02:00000000', 'held'), '00:a0015c00',
                 ('goal', '02:00000000', 'held'), '00:00000000'),
                '(10 : 5b)', ('ID 00:a0015c00 / 00:00000000',)),
           35: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                 ('goal', '00:00020c00', 'queued'), '00:00000000'),
                '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           36: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                 ('goal', '00:00020c00', 'queued'), '00:00000000'),
                '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00000000')),
           37: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                 ('goal', '00:00020c00', 'queued'), '00:00000000'),
                '(10 : 5d)',
                ('TransferredLength 00:00000000 / 00:00000010', 'ID 00:a0015c00 / 00:00000000',
                 'Result 00:00020c00 / 00:00000000')),
           38: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0015c00',
                 ('goal', '00:00020c00', 'queued'), '00:00000005'),
                '(10 : 5d)', ('ID 00:a0015c00 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           39: ((('goal', '0e:e0400180', 'queued'), ('goal', '00:00000000', 'queued'), '00:a0016c30',
                 ('goal', '00:00020c00', 'queued'), '00:00000000'),
                '(10 : 5d)', ('ID 00:a0016c30 / 00:00000000', 'Result 00:00020c00 / 00:00020d00')),
           40: ((('goal', '02:00000000', 'held'), ('goal', '02:00000000', 'held'), '00:a0016c30',
                 ('goal', '02:00000000', 'held'), '00:00000000'),
                '(10 : 5b)', ('ID 00:a0016c30 / 00:00000000',))}
# OBSERVED: the drain 60d8 on the busy state (outputs_compare's case 0, pending)
DRAIN_PIN = ('6c81', (('0e:e0400180', 'queued'), ('00:00000000', 'queued'), ('00:00020c00', 'queued')),
             '02:00000000', '00:a0015c00')
# OBSERVED: unit 7 (the FEP): (the STOP, 6671 -> 468d entered, 6662 run)
HANDOFF = ('ref/pu STOP 4690', True, True)
INJECT = {      # OBSERVED 2026-12-06: (cases changed in result, detail, held list or (third
    # milestone) outputs, the kinds); re-pinned on the third milestone's cases
    'synth_scsi_shl_off': (16, ['scsi_init']),
    'synth_scsi_3346_stamped': (28, ['scsi_init', 'scsi_where']),
    'synth_scsi_form_off': (32, ['scsi_init', 'scsi_where']),
    'model_scsi_obj_shift8': (11, ['scsi_init']),   # F4 16th: + the f4p refill case now equal (was 10)
    'model_scsi_info_vpim': (15, ['scsi_init']),   # F4 16th: the same (was 14)
    'model_scsi_mailbox_swap': (15, ['scsi_init']),   # F4 16th: the same (was 14)
    'model_scsi_where_unit0': (7, ['scsi_where']),   # F4 21st: + case 13 (was 6); F4 16th: + case 15 (was 5)
    'synth_scsi_d2_cnd1_off': (45, ['scsi_bus_reset', 'scsi_command', 'scsi_reset']),
    'synth_scsi_d2_cdb_shl_off': (32, ['scsi_command']),
    'synth_scsi_d2_mrb_op_off': (29, ['scsi_command']),
    'synth_scsi_d2_jr_off': (19, ['scsi_command']),
    'synth_scsi_d2_multiway_off': (19, ['scsi_command']),
    'synth_scsi_d2_pull_off': (3, ['scsi_reset']),
    'synth_scsi_where_shl_off': (2, ['scsi_where']),
    'synth_scsi_d2_form_off': (59, ['scsi_abort', 'scsi_bus_reset', 'scsi_command', 'scsi_reset']),
    'synth_scsi_pool_empty': (21, ['scsi_command']),
    'model_scsi_obj_int_tag': (2, ['scsi_init']),
    'model_scsi_cmd_no_cdb_check': (2, ['scsi_command']),
    'model_scsi_no_r03': (6, ['scsi_abort', 'scsi_reset']),
    'model_scsi_reset_w4_low': (3, ['scsi_reset']),
    'synth_scsi_d3_gmi_off': (19, ['scsi_command']),
    'synth_scsi_d3_gmi_set': (17, ['scsi_command']),
    'synth_scsi_d3_pull_off': (16, ['scsi_command']),
    'synth_scsi_d3_shl_off': (14, ['scsi_command']),
    'synth_scsi_d3_cnd1_off': (2, ['scsi_command']),
    'synth_scsi_d3_w1d_off': (3, ['scsi_init', 'scsi_where']),
    'model_scsi_simple_time_out_0c': (12, ['scsi_command']),
}

_SAVE = {}


SAVED_SETS = ('GSET_SHIFT_WORDS', 'TGIF3_S1_PLAIN_WORDS', 'CND1_WORDS', 'ALU_EM2_MRB_OP_WORDS',
              'SPECIAL_DST_WORDS', 'MULTIWAY_JR_WORDS', 'PULL_WRBF_WORDS', 'LONG_EM1_FREE_W_WORDS')


def save():
    _SAVE['forms'] = dict(SU.FORMS)
    _SAVE['flag_conds'] = dict(PU.FLAG_CONDS)
    for name in SAVED_SETS:
        _SAVE[name] = set(getattr(PU, name))


def clear_injections():
    SU.FORMS.clear()
    SU.FORMS.update(_SAVE['forms'])
    PU.FLAG_CONDS.clear()
    PU.FLAG_CONDS.update(_SAVE['flag_conds'])
    for name in SAVED_SETS:
        getattr(PU, name).clear()
        getattr(PU, name).update(_SAVE[name])
    POOL_EMPTY[0] = False
    GMI_DEFAULT[0] = False
    pimf.INJECTED.clear()


def all_cases():
    """case -> (result, detail, held observation): an injection counts a
    case as changed when any of the three changes (the second milestone,
    2026-12-06: the result alone missed the held words' STOP and lists)"""
    out = {}
    for k in CASES:
        for i, c in enumerate(CASES[k]):
            r, _, det, obs = run_case(c)
            out[(k, i)] = (r, det, str(obs))
            if k == 'scsi_command' and obs == 'accepted':
                # third milestone: the outputs and their compare with VPIM's
                out[(k, i)] += (str(outputs_compare(c)),)
    return out


def suite():
    t0 = time.time()
    good = True
    out = report(list(CASES), quiet=True)
    ok = out == PIN
    good &= ok
    print('%-4s synth_scsi: %d kinds, %d SYNTHETIC cases, %d equal, %d class-equal (MODEL-STARTED)%s'
          % ('ok' if ok else 'FAIL', len(out), sum(v[0] for v in out.values()),
             sum(v[1] for v in out.values()), sum(v[2] for k, v in out.items() if k in CLASSED),
             '' if ok else '; got %s' % out))
    base = all_cases()
    obs = {i: run_case(c)[3] for i, c in enumerate(WHERE) if base[('scsi_where', i)][0] == 'UNREACHED'}
    ok = obs == OBSERVED_WHERE
    good &= ok
    print('%-4s synth_scsi: the held scsi_where lists pimf does not model (%d, OBSERVED, held only)%s'
          % ('ok' if ok else 'FAIL', len(obs), '' if ok else '; got %s' % obs))
    got = pool_observed()
    ok = got == POOL_PIN
    good &= ok
    print('%-4s synth_scsi: the held pool init 6342 (%d words, (10 : 5d) %s, %d records %xh apart, '
          'OBSERVED)%s' % ('ok' if ok else 'FAIL', got[0], got[1], got[2], got[3] or 0,
                           '' if ok else '; got %s' % (got,)))
    got = findings()
    ok = got == FINDINGS
    good &= ok
    print('%-4s synth_scsi: %d cases where the held words and VPIM differ (FINDINGs, OBSERVED)%s'
          % ('ok' if ok else 'FAIL', sum(len(v) for v in got.values()), '' if ok else '; got %s' % got))
    got = record_observed()
    ok = got == RECORD
    good &= ok
    print('%-4s synth_scsi: scsi_command\'s accepted record at screcb (%d cells, STOP %s, OBSERVED, '
          'held only)%s' % ('ok' if ok else 'FAIL', len(got[1]), got[0], '' if ok else '; got %s' % (got,)))
    got = outputs_all()
    ok = got == OUTPUTS
    good &= ok
    print('%-4s synth_scsi: scsi_command\'s outputs on %d accepted cases that end, %d with outputs '
          'unlike VPIM\'s PIM/s (OBSERVED)%s' % ('ok' if ok else 'FAIL', len(got),
                                                 sum(1 for v in got.values() if v[2]),
                                                 '' if ok else '; got %s' % (got,)))
    got = drain_observed()
    ok = got == DRAIN_PIN
    good &= ok
    print('%-4s synth_scsi: the GC exit\'s drain 60d8 of a pending command (STOP %s, goals %s, '
          'OBSERVED)%s' % ('ok' if ok else 'FAIL', got[0], ' '.join('%s %s' % g for g in got[1]),
                           '' if ok else '; got %s' % (got,)))
    got = handoff_observed()
    ok = got == HANDOFF
    good &= ok
    print('%-4s synth_scsi: unit 7 (the FEP) hands off into the packet builder 468d (STOP %s, '
          'OBSERVED)%s' % ('ok' if ok else 'FAIL', got[0], '' if ok else '; got %s' % (got,)))
    for name in INJECTIONS:
        clear_injections()
        INJECTIONS[name]()
        try:
            got = all_cases()
        finally:
            clear_injections()
        new = sorted(kc for kc in got if got[kc] != base[kc])
        kinds = sorted({k for k, _ in new})
        res = (len(new), kinds)
        ok = INJECT is not None and INJECT.get(name) == res
        good &= ok
        print('%-4s injection %-26s %d cases changed, kinds %s%s'
              % ('ok' if ok else 'FAIL', name, len(new), ' '.join(kinds) or 'none',
                 '' if ok else ' (pinned %s)' % (INJECT.get(name) if INJECT else None,)))
    print('synth_scsi suite: %s (%.1f s)' % ('PASS' if good else 'FAIL', time.time() - t0))
    return 0 if good else 1


def main(argv):
    apply_famd2()
    apply_famd3()
    save()
    if '--suite' in argv:
        return suite()
    verbose = '-v' in argv
    args = [a for a in argv[1:] if not a.startswith('-')]
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        args.remove(name)
        INJECTIONS[name]()
    if '--words' in argv:
        print(' '.join('%04x' % u for u in sorted(held_words())))
        return 0
    kinds = args or list(CASES)
    t0 = time.time()
    out = report(kinds, verbose)
    print('synth_scsi: %d kinds, %d SYNTHETIC cases, %d equal (%.1f s)'
          % (len(out), sum(v[0] for v in out.values()), sum(v[1] for v in out.values()),
             time.time() - t0))
    if '--observe' in argv:
        print('PIN', out)
        print('POOL_PIN', pool_observed())
        print('FINDINGS', findings())
        print('RECORD', record_observed())
        print('OUTPUTS', outputs_all())
        print('DRAIN_PIN', drain_observed())
        print('HANDOFF', handoff_observed())
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
