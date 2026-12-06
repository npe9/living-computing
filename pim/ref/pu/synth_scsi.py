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
PIN = {
    'scsi_init': (15, 14, 42),
    'scsi_where': (15, 5, 66),
    'scsi_command': (32, 0, 28, 240),
    'scsi_abort': (5, 2, 3, 53),
    'scsi_reset': (6, 2, 4, 42),
    'scsi_bus_reset': (4, 1, 2, 42),
}
# OBSERVED (2026-12-06), held only, no contract: the list the held words
# give where pimf does not model the mesh (case index -> the 4-vectors, or
# the STOP)
# (the first milestone's 1 x 8 and 16 x 16 STOPs at 61e0 / 61ce, ALU operation
# shift_left, run on since the second milestone's FAMD2_WHERE_SHIFT_WORDS:
# 1 x 8 gives a list, 16 x 16 STOPs at 3347, the refill's select d)
S3347 = ('ref/pu STOP 3347: select d (WRBF clear) with EM1 1d: not decided (EM1 under 10 or over 1f, '
         'or used by another field)')
S3345 = 'ref/pu STOP 3345: ALU input from a read of memory never written (AS1F 4, AS2F 0)'
ONE = [(0, 0, 0, 6)]
OBSERVED_WHERE = {5: ONE, 6: ONE, 7: ONE, 8: [(0, 0, 0, 6), (2, 0, 0, 6)],
                  9: [(0, 0, 0, 6), (2, 0, 0, 6), (4, 0, 0, 6), (6, 0, 0, 6)], 10: ONE,
                  11: [(4, 0, 0, 6), (0, 0, 0, 6)], 12: S3347, 13: ONE, 14: S3345}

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


def cmd(elems=None, obj=None, vec=None, cdb=None, cell2=0x0a0b0c0d):
    """a scsi_command case: x 7, y 8, z 9, the second cell's a b c d"""
    e = E0 if elems is None else elems
    mem = CMD_MEM + ((VL, (ST.VDESC, VL + 3)), (VL + 1, I(len(e))), (VL + 2, I(len(e)))) + \
        tuple((VL + 3 + i, w) for i, w in enumerate(e))
    if cdb is not None:
        mem += ((CDB, (ST.CDESC, cdb)),)
    return C('scsi_command', tweak={'pool': True, 'cell2': cell2, 'mem': mem,
                                    'an': {7: obj or I(0), 8: vec or (ST.VECT, VL)}})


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


def make(case):
    kind, (x, y, z), peno, pecx, pecy, pmpf, tweak = case
    ext = tweak if isinstance(tweak, dict) else {}
    pre = pool_pre() if ext.get('pool') else base_pre()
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
RECORD = ('ref/pu STOP 60c7', (
    ('a0000003', '11:e0400100'), ('a0000007', '11:e0400103'), ('a0015c00', '02:00000000'),
    ('a0015c01', '02:00000000'), ('a0015c02', '00:00000005'), ('a0015c03', '39:e0004780'),
    ('a0015c04', '0a:e0004f58'), ('a0015c05', '0a:e0004f68'), ('a0015c06', '0a:e0004f78'),
    ('a0015c07', '0e:e0400180'), ('a0015c08', '00:00000000'), ('a0015c09', '00:00000001'),
    ('a0015c0a', '00:00000000'), ('a0015c0b', '00:00000000'), ('a0015c0c', '00:00000006'),
    ('a0015c0d', '00:00000000'), ('a0015c0e', '00:00000000'), ('a0015c0f', '00:00000000'),
    ('a0015c10', '00:00000000'), ('a0015c11', '00:00000000'), ('a0015c12', '00:00000000'),
    ('a0015c13', '00:00000002'), ('a0015c14', '00:0000000c'), ('a0015c15', '00:00000000'),
    ('a0015c17', '00:12000000'), ('a0015c18', '00:24000000')))
INJECT = {      # OBSERVED 2026-12-06: (cases changed in result, detail or held list, the kinds);
    # the first milestone's seven re-pinned on the second's cases and finer compare
    'synth_scsi_shl_off': (15, ['scsi_init']),
    'synth_scsi_3346_stamped': (27, ['scsi_init', 'scsi_where']),
    'synth_scsi_form_off': (30, ['scsi_init', 'scsi_where']),
    'model_scsi_obj_shift8': (10, ['scsi_init']),
    'model_scsi_info_vpim': (14, ['scsi_init']),
    'model_scsi_mailbox_swap': (14, ['scsi_init']),
    'model_scsi_where_unit0': (5, ['scsi_where']),
    'synth_scsi_d2_cnd1_off': (34, ['scsi_bus_reset', 'scsi_command', 'scsi_reset']),
    'synth_scsi_d2_cdb_shl_off': (23, ['scsi_command']),
    'synth_scsi_d2_mrb_op_off': (20, ['scsi_command']),
    'synth_scsi_d2_jr_off': (12, ['scsi_command']),
    'synth_scsi_d2_multiway_off': (12, ['scsi_command']),
    'synth_scsi_d2_pull_off': (2, ['scsi_reset']),
    'synth_scsi_where_shl_off': (2, ['scsi_where']),
    'synth_scsi_d2_form_off': (47, ['scsi_abort', 'scsi_bus_reset', 'scsi_command', 'scsi_reset']),
    'synth_scsi_pool_empty': (12, ['scsi_command']),
    'model_scsi_obj_int_tag': (2, ['scsi_init']),
    'model_scsi_cmd_no_cdb_check': (2, ['scsi_command']),
    'model_scsi_no_r03': (4, ['scsi_abort', 'scsi_reset']),
    'model_scsi_reset_w4_low': (2, ['scsi_reset']),
}

_SAVE = {}


SAVED_SETS = ('GSET_SHIFT_WORDS', 'TGIF3_S1_PLAIN_WORDS', 'CND1_WORDS', 'ALU_EM2_MRB_OP_WORDS',
              'SPECIAL_DST_WORDS', 'MULTIWAY_JR_WORDS', 'PULL_WRBF_WORDS')


def save():
    _SAVE['forms'] = dict(SU.FORMS)
    for name in SAVED_SETS:
        _SAVE[name] = set(getattr(PU, name))


def clear_injections():
    SU.FORMS.clear()
    SU.FORMS.update(_SAVE['forms'])
    for name in SAVED_SETS:
        getattr(PU, name).clear()
        getattr(PU, name).update(_SAVE[name])
    POOL_EMPTY[0] = False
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
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
