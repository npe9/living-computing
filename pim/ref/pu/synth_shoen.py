#!/usr/bin/env python3
"""F3 family (H) of docs/pu_fast_plan.md: the shoen, processor and timer
built-ins run on the held words from SYNTHETIC pre-states
(ref/pu/readme/family_h.md).

    python3 ref/pu/synth_shoen.py [KIND ...] [-v]   the cases, one line per kind
    python3 ref/pu/synth_shoen.py --suite           pins and injections (run_tests.sh)
    python3 ref/pu/synth_shoen.py --inject NAME [KIND ...]
    python3 ref/pu/synth_shoen.py --observe         print what the pins hold

The method is ref/pu/synth_check.py's (family (A)) and synth_scsi.py's
(family (D)): each case takes the model's (ref/pimf) state at u3e's step
455 (b_add; a boundary it reaches, so the free lists, R12 / R13 and the
foster parent's record are as the boot leaves them) and replaces
  - the instruction cell at the next pc: the kind's opcode and the case's
    x, y, z (c16 = y << 8 | z);
  - the registers the case names (A[n], R12 the current priority);
  - the cells the case names: the save area, (10 : 0) peno, the plain
    cells a4 pecx / a5 pecy, the foster parent's (R13) cells 9 / 10 / 15.
    The values are OURS (each case's own); the cells' meanings are cited
    in ref/pimf/shoen.py.
Nothing else is touched.  The held words run through routine_check.held_run
(a fresh PU, the dead parts poisoned, the S stage from setup.FORMS plus
FAMH_FORMS below), pimf (ref/pimf/shoen.py, written from VPIM and PIMOS,
NOT from the held words) steps the same state, and routine_check.compare
compares R, A, all memory, W1f, istr, the flags and the next pc, no field
masked.  An exception is compared at 1927 (1924's first undecided word,
family (A)'s 'exc-equal'), the class from W10 (EXC_CODES).

DECISIONS (FAMH_*, apply_famh): every reading this family needs is set
here at run time, word- or kind-scoped; pu.py, setup.py and PimKl1Pu.bsv
are untouched, so no pinned run moves.

LABELS.  Every result here is SYNTHETIC and MODEL-STARTED.  No kind is done
until it is re-run at a shape the boot reaches (the first save is boot
instruction 195,130,542, past u3e).  Where pimf does not model a case the
held words' own result is pinned as OBSERVED (held only).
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
import shoen  # noqa: E402
import state as ST  # noqa: E402

INT = ST.INT
BASE = 'body'           # u3e k 455, b_add (synth_check.BASES)

# -- the S-stage forms (each with its label; injections *_form_off) --------
# save / restore: OS1F 1 (wait_integer's, setup.py: S_CONST c16), OS2F 4,
# ODSF 2, EMO1 1, EMO2 12; DFF 0 / 2.  MDR1 := c16, the offset: INFERENCE
# by wait_integer's OS1F 1 = c16.  c16 against z (the low byte) is NOT
# discriminated: VPIM's offset is under 256 (_MAX_SAVE_AREA_OFFSET 255),
# and every case's y is 0 but the one pinned UNREACHED.
# current_processor / current_node: nano-code all zero but DFF and EMO2
# (current_processor's is suspend's and otherwise's, which have a label
# form; current_node's DFF 3): no S-stage operand, (None, None), OURS as
# scsi_init's; NOT discriminated (both write MAR1 before reading it).
# calculate_priority_from_current: the nano-code of
# calculate_priority_from_minimum exactly (ACF 5, DFF 2, EMO2 7):
# ('x', None), MDR1 := A[x], INFERENCE by identical nano-code.
FAMH_FORMS = {'save': ('c16', None), 'restore': ('c16', None),
              'current_processor': (None, None), 'current_node': (None, None),
              'calculate_priority_from_current': ('x', None), 'system_timer': (None, None)}
# system_timer: nano-code zero but DFF 3 and EMO2 8, (None, None) as
# current_node's (OURS, NOT discriminated: 2152 / 2153 load MAR1 / MAR2).
# 2156 'alu <- as1_2 shift_left YR' (AS1F 2, ALF 3, CNDF 3 the sign; rassy's
# 'xr shift_left N' form, as 4d3d): INFERENCE, word-scoped.  Its result
# moves nothing in the cases run (cell 10, which it shifts, changes no
# register: NOT discriminated); without it the held words STOP at 2156.
FAMH_SHIFT_WORDS = {0x2156}
# the exception codes (W10 at 1924; synth_check FAMA3_EXC_CODES' classes,
# VPIM _ILLEGAL_INPUT_EXCP / _RANGE_OVERFLOW_EXCP; INFERENCE)
EXC_CODES = {1: 'illegal_input', 2: 'illegal_input', 3: 'illegal_input', 8: 'range_overflow'}


def apply_famh():
    SC.apply_fama3()
    SU.FORMS.update(FAMH_FORMS)
    PU.GSET_SHIFT_WORDS.update(FAMH_SHIFT_WORDS)
    PU.ADF3_WORDS.update(FAMH_ADF3_WORDS)
    # F4 thirty-third milestone: 2156 reads main memory's cell 3a (the timer's
    # upper half), not the register (f4_count 'timer_high')
    PU.TIMER_HIGH_WORDS.add(0x2156)


def I(n):
    return (INT, n & 0xffffffff)


def C(kind, xyz=(7, 0, 0), an=None, mem=None, r=None):
    return (kind, xyz, tuple(sorted((an or {}).items())), tuple(sorted((mem or {}).items())),
            tuple(sorted((r or {}).items())))


_PRE = {}


def base_pre():
    if 'pre' not in _PRE:
        _PRE['pre'] = SC.base_pre(BASE)[0]
    return _PRE['pre']


FP = 0xe0004780                 # R13 at the base (the boot's foster parent record)
SA = shoen.SAVE_AREA
CELL = 0xe0400300               # a free cell above the bases' heap (synth_check's area)
ATOMX = (ST.ATOMx, 5)
REFC = (ST.REF, CELL)
SAVE = [C('save', (7, 0, 0), {7: I(0x1234)}), C('save', (7, 0, 5), {7: REFC}),
        C('save', (2, 0, 0xff), {2: (ST.REFx, CELL)}), C('save', (0, 0, 0x80), {0: ATOMX}),
        C('save', (0x1f, 0, 3), {0x1f: (ST.LIST, CELL)}),
        C('save', (7, 1, 0), {7: I(9)})]                 # c16 100h: past VPIM's area
RESTORE = [C('restore', (7, 0, 0), mem={SA: I(0x1234)}), C('restore', (7, 0, 5), mem={SA + 5: REFC}),
           C('restore', (2, 0, 0xff), mem={SA + 0xff: (ST.LISTx, CELL)}),
           C('restore', (0, 0, 0x80), mem={SA + 0x80: ATOMX}),
           C('restore', (7, 0, 9))]                    # a slot never written
PRC = [C('current_processor', (7, 8, 9), mem={shoen.PENO: I(0), shoen.PECX: I(1), shoen.PECY: I(1)}),
       C('current_processor', (7, 8, 9), mem={shoen.PENO: I(5), shoen.PECX: I(4), shoen.PECY: I(2)}),
       C('current_processor', (0, 1, 2), mem={shoen.PENO: I(3), shoen.PECX: I(8), shoen.PECY: I(1)}),
       C('current_processor', (7, 7, 7), mem={shoen.PENO: I(3), shoen.PECX: I(4), shoen.PECY: I(2)}),
       C('current_processor', (7, 8, 7), mem={shoen.PENO: I(3), shoen.PECX: I(4), shoen.PECY: I(2)}),
       C('current_processor', (7, 8, 9), mem={shoen.PENO: (ST.ATOM, 3), shoen.PECX: I(4),
                                              shoen.PECY: I(2)})]
NODE = [C('current_node', (7, 8, 0), mem={shoen.PENO: I(0)}),       # cell 15 as the boot leaves it
        C('current_node', (7, 8, 0), mem={shoen.PENO: I(0), FP + 15: I(1)}),
        C('current_node', (7, 8, 0), mem={shoen.PENO: I(3), FP + 15: I(0x00020005)}),
        C('current_node', (7, 8, 0), mem={shoen.PENO: I(1), FP + 15: I(0x00030004)}),
        C('current_node', (2, 1, 0), mem={shoen.PENO: I(0x12), FP + 15: I(0x00100040)}),
        C('current_node', (7, 7, 0), mem={shoen.PENO: I(3), FP + 15: I(0x00020005)}),
        C('current_node', (7, 8, 0), mem={shoen.PENO: (ST.ATOM, 3), FP + 15: I(0x00020005)})]


def cpc(x, cur=0, high=0xffffffff, low=0, an=None, mem=None):
    a = {7: x}
    a.update(an or {})
    m = {FP + 9: I(high), FP + 10: I(low)}
    m.update(mem or {})
    return C('calculate_priority_from_current', (7, 8, 0), a, m, {0x12: I(cur)})


CPC = [cpc(I(0)), cpc(I(100)), cpc(I(4096)), cpc(I(1)), cpc(I(7), cur=0x1000, high=0x6000),
       cpc(I(1000), cur=0x40000000, high=0xc0000000), cpc(I(4096), cur=0x5000, high=0x5000),
       cpc(I(-1), cur=0x80000000, low=0x10000000), cpc(I(-4096), cur=0x80000000, low=0),
       cpc(I(-100), cur=0x3000, low=0x1000), cpc(I(-7), cur=0x5000, low=0x5000),
       cpc(I(0x123), cur=0x10, high=0x12345678),
       cpc(REFC, mem={CELL: I(50)}), cpc((ST.REFx, CELL), mem={CELL: I(50)}),
       cpc(I(4097)), cpc(I(-4097)), cpc(I(0x7fffffff)), cpc((ST.ATOM, 3)), cpc((ST.LIST, CELL)),
       cpc(REFC, mem={CELL: (ST.ATOM, 1)}),
       cpc(REFC, mem={CELL: (ST.UNDF, CELL)})]
# system_timer: the timer cells 10 / 3a hold OURS values (no held source)
TIMER = [C('system_timer', (7, 8, 0), mem={PU.TIMER_HIGH: I(0x77), 0x10: I(0x12345678), 0x3a: I(0x9abc)}),
         C('system_timer', (7, 8, 0), mem={PU.TIMER_HIGH: I(0x77), 0x10: I(0), 0x3a: I(1)}),
         C('system_timer', (7, 8, 0), mem={PU.TIMER_HIGH: I(0x77), 0x10: I(0x80000000), 0x3a: I(0)}),
         C('system_timer', (7, 7, 0), mem={PU.TIMER_HIGH: I(0x77), 0x10: I(0), 0x3a: I(0x1234)})]
CASES = {'save': SAVE, 'restore': RESTORE, 'current_processor': PRC, 'current_node': NODE,
         'calculate_priority_from_current': CPC, 'system_timer': TIMER}

# -- the second milestone: the shoen built-ins and raise, classified ------
# (pimf's class from VPIM's checks against the held words' exit: family
# (D)'s class-equal).  A shoen handle {SHREC, a record}: the record's cells
# are NOT planted (no held source gives PIM/m's shoen record), so an
# accepted case runs until its first read of the record and STOPs there:
# that STOP is pinned (OBSERVED, held only).
CLASSED = ('start_shoen', 'allow_shoen_resource_report', 'add_shoen_resource', 'raise')
REC = 0xe0400400
SH = (shoen.SHREC, REC)
UV = (ST.REF, CELL)                         # a REFo to an unbound cell
UVMEM = {CELL: (ST.UNDF, CELL)}
REF2 = 0xe0400310                           # a REFo to a bound value
AT = (ST.ATOM, 3)
SHOEN_OPS = [(SH, {}), (AT, {}), (I(3), {}), (UV, UVMEM), ((ST.REF, REF2), {REF2: SH}),
             ((ST.LIST, CELL), {}), ((0x39, FP), {})]
# start_shoen / allow_shoen_resource_report: nano-code ACF 5, DFF 2 (as
# calculate_priority_from_*), EMO2 5 / 4: ('x', None) INFERENCE (EMO2
# differs); NOT discriminated: both entries call 0d87, which reads A[x].
# add_shoen_resource the same (EMO2 4), raise (None, None) (nano-code zero
# but EMO2 6; 1adc calls 0d87 itself): OURS, NOT discriminated.
# 0dd3 (0d87's row for a REF to a bound value other than INT, reached by
# the REF-to-SHREC cases) is the same microword as 0da2 (3c00000f80800004):
# ADF 3 = rassy's (mdr1, mar1), family (B)'s reading there.  INFERENCE,
# word-scoped (pu.ADF3_WORDS at run time).
FAMH_ADF3_WORDS = {0x0dd3}
FAMH_FORMS.update({'start_shoen': ('x', None), 'remove_shoen': ('x', None), 'allow_shoen_resource_report': ('x', None),
                   'add_shoen_resource': ('x', None), 'raise': (None, None)})


def one(kind, op, mem):
    return C(kind, (7, 8, 0), {7: op}, mem)


def asr(s, h, low, mem=None):
    m = {pre_npc1(): (0, 0x0a000000)}
    m.update(mem or {})
    return C('add_shoen_resource', (7, 8, 9), {7: s, 8: h, 9: low}, m)


def pre_npc1():
    return 0xe000349a           # the base's next pc + 1: the second cell (w4 = a)


def rz(t, info=I(1), data=I(2), mem=None):
    return C('raise', (7, 8, 9), {7: t, 8: info, 9: data}, mem)


CASES.update({
    'start_shoen': [one('start_shoen', o, mm) for o, mm in SHOEN_OPS],
    'allow_shoen_resource_report': [one('allow_shoen_resource_report', o, mm) for o, mm in SHOEN_OPS],
    'add_shoen_resource': [asr(SH, I(0), I(100)), asr(AT, I(0), I(1)), asr(SH, AT, I(1)),
                           asr(SH, I(0), AT), asr(SH, UV, I(1), UVMEM), asr(SH, I(0), UV, UVMEM),
                           asr(UV, AT, I(1), UVMEM), asr(SH, AT, UV, UVMEM), asr(SH, UV, AT, UVMEM),
                           asr((ST.REF, REF2), I(0), I(1), {REF2: SH}), asr(I(1), I(0), I(1)),
                           asr(SH, (ST.LIST, CELL), I(1))],
    'raise': [rz(I(5)), rz(AT), rz(UV, mem=UVMEM), rz(I(5), UV, mem=UVMEM), rz(I(5), I(1), UV, mem=UVMEM),
              rz((ST.REF, REF2), mem={REF2: I(5)}), rz((ST.LIST, CELL)), rz(I(5), AT, AT)],
})
SUSPEND_WORDS = range(0x4d70, 0x4d90)       # synth_scsi.held_class's
EXC_WORDS = {0x1920, 0x1924}


# the first word past each routine's operand checks (read off the held
# traces: the accepted and the exception paths part there)
ACCEPT_WORDS = {'start_shoen': 0x1403, 'allow_shoen_resource_report': 0x1341,
                'add_shoen_resource': 0x1325, 'raise': 0x1ae1}
# W10 at the exception entry: VPIM's illegal input at argument W10 - 1
# (1 / 2 / 3 at the first / second / third operand; family (D)'s 1 / 2 and
# add_shoen_resource's 3; INFERENCE)
ILLEGAL_AT = {1: 0, 2: 1, 3: 2}


def held_class(p, stop, kind):
    """the held exit: 'exception illegal_input <W10 - 1>' (1924 or 1920
    entered), 'suspend' (4d70-4d8f entered), 'accepted' (the routine's
    ACCEPT_WORDS word run; with the STOP if one), else the STOP"""
    words = [u for u, _ in p.trace]
    if EXC_WORDS & set(words):
        code = RC.plain(p.w.get(0x10))
        c = code[1] if isinstance(code, tuple) else None
        return 'exception illegal_input %d' % ILLEGAL_AT[c] if c in ILLEGAL_AT else \
            'exception W10 %s' % ST.fmt(code)
    if any(u in SUSPEND_WORDS for u in words):
        return 'suspend'
    if ACCEPT_WORDS[kind] in words:
        return 'accepted' + (' (%s)' % stop if stop else '')
    return stop or 'end'


def pimf_class(msg):
    """'start_shoen: exception illegal_input 0 (not modelled)' -> 'exception
    illegal_input 0'"""
    return msg.split(': ', 1)[-1].split(' (not modelled)')[0]


def make(case):
    kind, (x, y, z), an, mem, r = case
    pre = base_pre()
    st = pre.copy()
    st.npc = pre.npc
    tag, op = SC.opcode(kind)
    st.mem[pre.npc] = (tag, op << 24 | x << 16 | y << 8 | z)
    for k, w in an:
        st.an[k] = w
    for a, w in mem:
        st.mem[a] = w
    for k, w in r:
        st.r[k] = w
    return st


def held_obs(p, kind, case, stop):
    """what the held words leave where pimf does not decide: the STOP, or
    the registers / cells the kind writes"""
    if stop:
        return stop
    x, y, z = case[1]
    if kind == 'save':
        return ST.fmt(RC.plain(p.mem.get(SA + (y << 8 | z))))
    return ' '.join('A%x=%s' % (n, ST.fmt(RC.plain(p.an.get(n)))) for n in sorted({x, y, z}))


def exc_compare(post, p, pc, stop, words, e):
    """pimf raised the exception e: the held words must have entered 1924
    and STOPped at 1927; the state there compared (no next pc), and W10's
    class"""
    if not (words & SC.FAMA3_EXC_ENTRIES) or not stop or SC.FAMA3_EXC_STOP not in stop:
        return 'exc-unequal', 'pimf %s; held %s' % (e, stop or 'no exception')
    d = [x for x in RC.compare(post, p, pc) if not x.startswith('next pc')]
    code = RC.plain(p.w.get(0x10))
    held = EXC_CODES.get(code[1] if isinstance(code, tuple) else None)
    if held != e.cls:
        d.insert(0, 'W10 %s = %s, pimf %s' % (ST.fmt(code), held, e.cls))
    return ('exc-equal' if not d else 'exc-unequal'), '; '.join(d[:3])


def run_case(case):
    """-> (result, words, detail, held observation)"""
    st = make(case)
    kind = case[0]
    p, pc, n, stop = RC.held_run(st, kind)
    words = {u for u, _ in p.trace}
    obs = held_class(p, stop, kind) if kind in CLASSED else held_obs(p, kind, case, stop)
    post = st.copy()
    post.npc = st.npc
    try:
        pimf.Machine(post, st.npc).step()
    except pimf.Unreached as e:
        if kind in CLASSED and str(e).startswith(kind + ': ') and '(not modelled)' in str(e):
            want = pimf_class(str(e))
            got = obs.split(' (')[0]
            return ('class-equal' if want == got else 'class-unequal'), words, \
                'pimf %s, held %s' % (want, obs), obs
        if hasattr(e, 'cls'):
            r, det = exc_compare(post, p, pc, stop, words, e)
            return r, words, det, obs
        return 'UNREACHED', words, 'pimf: %s%s' % (e, '; ' + stop if stop else ''), obs
    if stop:
        return 'STOP', words, stop, obs
    d = RC.compare(post, p, pc)
    return ('equal' if not d else 'unequal'), words, '; '.join(d[:3]), obs


def fmt_case(c):
    kind, xyz, an, mem, r = c
    out = ['%s x,y,z %s' % (kind, ','.join('%x' % v for v in xyz))]
    out += ['A%x %s' % (k, ST.fmt(w)) for k, w in an]
    out += ['R%x %s' % (k, ST.fmt(w)) for k, w in r]
    out += ['[%x] %s' % (a, ST.fmt(w)) for a, w in mem]
    return ' '.join(out)


RESULTS = ('equal', 'exc-equal', 'class-equal', 'unequal', 'exc-unequal', 'class-unequal', 'UNREACHED',
           'STOP')
AGREE = ('equal', 'exc-equal', 'class-equal')


def run_kind(kind, verbose=False, quiet=False):
    res, words = [], set()
    for c in CASES[kind]:
        r, w, det, obs = run_case(c)
        words |= w
        res.append((c, r, det, obs))
        if verbose or (r not in AGREE and not quiet):
            print('   %-60s %s%s%s' % (fmt_case(c), r, ': ' + det if det else '',
                                      '  held %s' % (obs,) if r not in AGREE else ''))
    counts = tuple(sum(1 for x in res if x[1] == k) for k in RESULTS)
    return (len(res),) + counts + (len(words),), res


def report(kinds, verbose=False, quiet=False):
    out = {}
    for k in kinds:
        out[k], _ = run_kind(k, verbose and not quiet, quiet)
        if not quiet:
            n, eq, xeq, ceq, ue, xue, cue, un, stp, nw = out[k]
            print('%-28s %2d cases, %2d equal, %2d exc-equal, %2d class-equal, %d unequal, %d exc-unequal, '
                  '%d class-unequal, %d UNREACHED, %d STOP, %3d held words'
                  % (k, n, eq, xeq, ceq, ue, xue, cue, un, stp, nw))
    return out


def findings():
    """the cases pimf (the contract) and the held words decide apart, and
    the UNREACHED ones with the held words' own result, and the accepted
    class-equal ones with the held words' STOP: kind -> [(case index,
    result, the held observation)]"""
    out = {}
    for k in CASES:
        for i, c in enumerate(CASES[k]):
            r, _, det, obs = run_case(c)
            if r not in AGREE or (r == 'class-equal' and obs.startswith('accepted')):
                out.setdefault(k, []).append((i, r, obs))
    return out


def held_words():
    w = set()
    for k in CASES:
        for c in CASES[k]:
            w |= run_case(c)[1]
    return w


# -- the pins (OBSERVED 2026-12-06) -----------------------------------------
# kind -> (cases, equal, exc-equal, class-equal, unequal, exc-unequal, class-unequal,
#          UNREACHED, STOP, held words)
PIN = {   'add_shoen_resource': (12, 0, 0, 11, 0, 0, 1, 0, 0, 38),
    'allow_shoen_resource_report': (7, 0, 0, 7, 0, 0, 0, 0, 0, 36),
    'calculate_priority_from_current': (21, 14, 6, 0, 0, 0, 0, 1, 0, 76),
    'current_node': (7, 6, 0, 0, 1, 0, 0, 0, 0, 7),
    'current_processor': (6, 5, 0, 0, 1, 0, 0, 0, 0, 7),
    # F4 thirty-third milestone: raise 3 (Info unbound) class-equal (was the
    # one class-unequal); system_timer modelled, its upper half laid (was 4
    # UNREACHED)
    'raise': (8, 0, 0, 8, 0, 0, 0, 0, 0, 52),
    'restore': (5, 4, 0, 0, 0, 0, 0, 1, 0, 6),
    'save': (6, 5, 0, 0, 0, 0, 0, 1, 0, 4),
    'start_shoen': (7, 0, 0, 7, 0, 0, 0, 0, 0, 36),
    'system_timer': (4, 4, 0, 0, 0, 0, 0, 0, 0, 12)}
# kind -> [(case, result, the held words' observation)]: each unequal case a
# FINDING against the contract, each UNREACHED pinned as held only
FINDINGS = {   'add_shoen_resource': [   (   0, 'class-equal',
                                  'accepted (ref/pu STOP 15d3: ALU input from a read of memory '
                                  'never written (AS1F 4, AS2F 1))'),
                              (   5, 'class-unequal',
                                  'ref/pu STOP 0de2: JMPF 1 EM bit 2: multiway, low-bit source '
                                  'UNKNOWN'),
                              (   9, 'class-equal',
                                  'accepted (ref/pu STOP 15d3: ALU input from a read of memory '
                                  'never written (AS1F 4, AS2F 1))')],
    'allow_shoen_resource_report': [   (   0, 'class-equal',
                                           'accepted (ref/pu STOP 157f: ALU input from a read of '
                                           'memory never written (AS1F 4, AS2F 0))'),
                                       (   4, 'class-equal',
                                           'accepted (ref/pu STOP 157f: ALU input from a read of '
                                           'memory never written (AS1F 4, AS2F 0))')],
    'calculate_priority_from_current': [   (   20, 'UNREACHED',
                                               'ref/pu STOP 4d82: ALU constant: EM1 and EM2 both '
                                               'in use (field UNKNOWN)')],
    'current_node': [(6, 'unequal', 'A0=00:00000001 A7=02:00000001 A8=00:00000005')],
    'current_processor': [(5, 'unequal', 'A7=02:00000003 A8=00:00000004 A9=00:00000002')],
    'raise': [   (   0, 'class-equal',
                     'accepted (ref/pu STOP 195d: CCF: write of MDR1, read from memory never '
                     'written)'),
                 (   4, 'class-equal',
                     'accepted (ref/pu STOP 195d: CCF: write of MDR1, read from memory never '
                     'written)'),
                 (   5, 'class-equal',
                     'accepted (ref/pu STOP 195d: CCF: write of MDR1, read from memory never '
                     'written)'),
                 (   7, 'class-equal',
                     'accepted (ref/pu STOP 195d: CCF: write of MDR1, read from memory never '
                     'written)')],
    'restore': [   (   4, 'UNREACHED',
                       'ref/pu STOP 3219: ALU input from a read of memory never written (AS1F 4, '
                       'AS2F 0)')],
    'save': [(5, 'UNREACHED', '00:00000009')],
    'start_shoen': [   (   0, 'class-equal',
                           'accepted (ref/pu STOP 157f: ALU input from a read of memory never '
                           'written (AS1F 4, AS2F 0))'),
                       (   4, 'class-equal',
                           'accepted (ref/pu STOP 157f: ALU input from a read of memory never '
                           'written (AS1F 4, AS2F 0))')]}


def _inj_forms_off(*kinds):
    return lambda: [SU.FORMS.pop(k, None) for k in kinds]


def _inj_model(name):
    return lambda: pimf.INJECTED.add(name)


INJECTIONS = {
    'synth_h_saverestore_form_off': _inj_forms_off('save', 'restore'),
    'synth_h_proc_node_form_off': _inj_forms_off('current_processor', 'current_node'),
    'synth_h_cpc_form_off': _inj_forms_off('calculate_priority_from_current'),
    'synth_h_timer_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(FAMH_SHIFT_WORDS),
    'synth_h_adf3_0dd3_off': lambda: PU.ADF3_WORDS.difference_update(FAMH_ADF3_WORDS),
    'synth_h_shoen_forms_off': _inj_forms_off('start_shoen', 'allow_shoen_resource_report',
                                              'add_shoen_resource', 'raise'),
    'model_h_shrec_any_record': _inj_model('shrec_any_record'),
    'model_h_asr_low_first': _inj_model('asr_low_first'),
    'model_h_save_offset_z': _inj_model('save_offset_z'),
    'model_h_prc_keep_tag': _inj_model('prc_keep_tag'),
    'model_h_prc_xy_swap': _inj_model('prc_xy_swap'),
    'model_h_node_halves_swap': _inj_model('node_halves_swap'),
    'model_h_cpc_limit_4097': _inj_model('cpc_limit_4097'),
    'model_h_cpc_low_is_high': _inj_model('cpc_low_is_high'),
}
# OBSERVED: name -> (cases changed in result, detail or held observation, the kinds)
INJECT = {   'model_h_asr_low_first': (2, ['add_shoen_resource']),
    'model_h_cpc_limit_4097': (2, ['calculate_priority_from_current']),
    'model_h_cpc_low_is_high': (3, ['calculate_priority_from_current']),
    'model_h_node_halves_swap': (7, ['current_node']),     # F4 33rd: 6 until [a0] := 1 (case 0's Total)
    'model_h_prc_keep_tag': (2, ['current_node', 'current_processor']),
    'model_h_prc_xy_swap': (5, ['current_processor']),
    'model_h_save_offset_z': (0, []),
    'model_h_shrec_any_record': (2, ['allow_shoen_resource_report', 'start_shoen']),
    'synth_h_adf3_0dd3_off': (   3,
                                 [   'add_shoen_resource', 'allow_shoen_resource_report',
                                     'start_shoen']),
    'synth_h_cpc_form_off': (21, ['calculate_priority_from_current']),
    'synth_h_proc_node_form_off': (13, ['current_node', 'current_processor']),
    'synth_h_saverestore_form_off': (11, ['restore', 'save']),
    'synth_h_shoen_forms_off': (   34,
                                   [   'add_shoen_resource', 'allow_shoen_resource_report', 'raise',
                                       'start_shoen']),
    'synth_h_timer_shl_off': (4, ['system_timer'])}

_SAVE = {}


SAVED_SETS = ('GSET_SHIFT_WORDS', 'ADF3_WORDS')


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
    pimf.INJECTED.clear()


def all_cases():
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
    print('%-4s synth_shoen: %d kinds, %d SYNTHETIC cases, %d equal, %d exc-equal, %d class-equal '
          '(MODEL-STARTED)%s'
          % ('ok' if ok else 'FAIL', len(out), sum(v[0] for v in out.values()),
             sum(v[1] for v in out.values()), sum(v[2] for v in out.values()),
             sum(v[3] for v in out.values()),
             '' if ok else '; got %s' % out))
    got = findings()
    ok = got == FINDINGS
    good &= ok
    print('%-4s synth_shoen: %d FINDINGs and held-only results (OBSERVED)%s'
          % ('ok' if ok else 'FAIL', sum(len(v) for v in got.values()), '' if ok else '; got %s' % got))
    base = all_cases()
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
        print('%-4s injection %-30s %d cases changed, kinds %s%s'
              % ('ok' if ok else 'FAIL', name, len(new), ' '.join(kinds) or 'none',
                 '' if ok else ' (pinned %s)' % (INJECT.get(name) if INJECT else None,)))
    print('synth_shoen suite: %s (%.1f s)' % ('PASS' if good else 'FAIL', time.time() - t0))
    return 0 if good else 1


def observe():
    base = all_cases()
    inj = {}
    for name in INJECTIONS:
        clear_injections()
        INJECTIONS[name]()
        try:
            got = all_cases()
        finally:
            clear_injections()
        new = sorted(kc for kc in got if got[kc] != base[kc])
        inj[name] = (len(new), sorted({k for k, _ in new}))
    print('PIN =', report(list(CASES), quiet=True))
    print('FINDINGS =', findings())
    print('INJECT =', inj)


def main(argv):
    apply_famh()
    save()
    if '--suite' in argv:
        return suite()
    if '--observe' in argv:
        observe()
        return 0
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
    print('synth_shoen: %d kinds, %d SYNTHETIC cases, %d equal, %d exc-equal, %d class-equal (%.1f s)'
          % (len(out), sum(v[0] for v in out.values()), sum(v[1] for v in out.values()),
             sum(v[2] for v in out.values()), sum(v[3] for v in out.values()), time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
