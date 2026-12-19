#!/usr/bin/env python3
"""F3 family (E) of docs/pu_fast_plan.md: the code and module built-ins run
on the held words from SYNTHETIC pre-states (ref/pu/readme/family_e.md).

    python3 ref/pu/synth_code.py [KIND ...] [-v]   the cases, one line per kind
    python3 ref/pu/synth_code.py --suite           pins and injections (run_tests.sh)
    python3 ref/pu/synth_code.py --inject NAME [KIND ...]
    python3 ref/pu/synth_code.py --observe         print what the pins should be

The method is ref/pu/synth_check.py's (family (A)) and synth_scsi.py's
(family (D)): each case takes the model's (ref/pimf) state at a u3e
boundary (synth_check.BASES: 'body' k 455, 'guard' k 67) and replaces
  - the instruction cell at the next pc: the kind's opcode (decode table
    tag 22 / 23, the opcode byte) and the case's x, y, z (or its low 24
    bits, hash_on_constant's register and mask);
  - the argument registers the case names, and the cells it plants: at
    an absolute address (e04001xx), or relative to the instruction when
    the address is below 100h (hash_on_constant's else cell and table).
Nothing else is touched.  The held words run through routine_check.held_run
(a fresh PU, the dead parts poisoned, the S stage from setup.FORMS plus
FAME_FORMS here), pimf (ref/pimf/code.py, written from PIMOS's compiler
and loader (new_instruction), VPIM's klb_hash_on_atom / _integer and
PIMOS's kbn table layout (hash_on_constant), the PIMOS manual (atom), NOT
from the held words) steps the same state, and routine_check.compare
compares R, A, all memory, W1f, istr, the flags and the next pc, no field
masked.  pimf raises Unreached naming the class for an exception or a
suspension (as scsi.py); the held class is read from the trace
(held_class: the exception routine 1920 entered, code W10; the
suspension code 4d70-4d8f entered).

DECISIONS (word-scoped, applied by apply_fame() in main() only: pu.py, the
pinned runs and the lockstep sweep do not see them; plan F5 moves them):
  FAME_FORMS            new_instruction (None, None): new_atom's and
                        new_vector's nano-code (DFF 2, EMO2 7, all else 0
                        but MAF); hash_on_constant ('x_tdar', None):
                        switch_on_constant's (ACF 5, ODPF 2, OS1F 4, ODSF
                        2) but EMO2 / MAF; atom ('s_tag', 'x'): integer's
                        (ODPF 6, OS1F 4) but EMO2 (the tag immediate 02).
                        INFERENCE by identical nano-code, as family (A).
  VALUE_TO_TAG_WORDS    {1ead}: ALF 2 EM2 10, rassy's value_to_tag
                        (HELD-SOURCE name, pu._alf2 raises it): the
                        result's tag := the AS1 input's value & ff.  The
                        width is INFERENCE (state.py's tag byte), supported
                        by the firmware's own range check (1eae / 1eaf:
                        Tag 100 or more is code 8, whatever this word
                        does).  The result's VALUE half is NOT
                        discriminated: 1eaf writes A[z] from MDR2's tag
                        and YR's value (YR := Value at 1eac's ADF 2).

LABELS.  Every result here is SYNTHETIC and MODEL-STARTED.  No kind is done
until it is re-run at a shape the boot reaches (new_instruction first at
boot instruction 523,134; hash_on_constant 2,445; atom 730,529).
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
import state as ST  # noqa: E402

assert 'new_instruction' in pimf.ROUTINES, 'ref/pimf/code.py not loaded (a library `code` first?)'

INT, ATOM, REF, UNDF = ST.INT, ST.ATOM, ST.REF, ST.UNDF


def I(n):
    return (INT, n & 0xffffffff)


def C(kind, an=None, regs=(7, 8, 9), base='body', mem=(), low=None, r=None):
    """a case: the kind, A[n] := w for n, w in an, the register fields,
    the base, the cells planted, the instruction's low 24 bits (in place
    of regs), R[n] := w for n, w in r"""
    return (kind, tuple(sorted((an or {}).items())), regs, base, tuple(mem), low,
            tuple(sorted((r or {}).items())))


# -- the decisions (word-scoped; see the header) ---------------------------
FAME_FORMS = {'new_instruction': (None, None), 'hash_on_constant': ('x_tdar', None),
              'atom': ('s_tag', 'x'), 'predicate_to_code': (None, None)}
FAME_SHIFT_WORDS = {0x1aeb}     # predicate_to_code's key: Arity shift_left 24
VALUE_TO_TAG_WORDS = {0x1ead}
V2T_MASK = [0xff]           # injection 'synth_code_v2t_tag6': 3f
_ALF2 = []                  # the _alf2 apply_fame() wraps (synth_check's, if applied)


def _alf2_v2t(self, upc, x, a, b, tag_a):
    if upc in VALUE_TO_TAG_WORDS and PU.field(x, 'EM2') == 0x10:
        if PU.mekbn.alu_in(x) != (PU.MDR1, 0):
            raise PU.Unmodelled(upc, 'value_to_tag: not the one-operand form of 1ead')
        # the result's value half: AS1's (NOT discriminated, see the header)
        self.alu_seen = (a, b, a[1])
        return (a[1] & V2T_MASK[0], a[1])
    return _ALF2[0](self, upc, x, a, b, tag_a)


def apply_fame():
    if not _ALF2:
        _ALF2.append(PU.PU._alf2)
        PU.PU._alf2 = _alf2_v2t
    SU.FORMS.update(FAME_FORMS)
    # F4 thirty-third milestone (OBSERVED ipl:boot/0 199977653): a key
    # through a REF is dereferenced by the S stage (f4_count 'hoc_deref')
    SU.X_TDAR_DEREF.add('hash_on_constant')
    PU.GSET_SHIFT_WORDS.update(FAME_SHIFT_WORDS)


# -- the cases ---------------------------------------------------------------
CELL, CELL2, UV = 0xe0400100, 0xe0400108, 0xe0400210
REFC = ((CELL, I(2)),)                      # a cell holding INT 2
UVM = ((UV, (UNDF, UV)),)                   # an unbound variable
NI = 'new_instruction'
NEWINST = ([C(NI, {7: I(t), 8: I(5)}) for t in (0, 1, 2, 3, 4, 6, 0x10, 0x1f, 0x20, 0x22, 0x26,
                                                0x3f, 0x40, 0x7f, 0x80, 0xfe, 0xff)] +
           [C(NI, {7: I(2), 8: I(v)}) for v in (0, 0xffffffff, 0x80000000, 0x12345678)] +
           [C(NI, {7: (ST.INTx, 0x22), 8: I(5)}), C(NI, {7: I(0x22), 8: (ST.INTx, 5)}),
            C(NI, {7: (REF, CELL), 8: I(5)}, mem=REFC), C(NI, {7: I(0x26), 8: (REF, CELL)}, mem=((CELL, I(9)),)),
            C(NI, {7: (ST.REFx, CELL), 8: I(5)}, mem=REFC),
            C(NI, {7: I(0x26), 8: I(5)}, regs=(7, 8, 7)), C(NI, {7: I(0x26), 8: I(5)}, regs=(7, 8, 8)),
            C(NI, {7: I(0x26)}, regs=(7, 7, 9)), C(NI, {0: I(0x26), 1: I(5)}, regs=(0, 1, 2)),
            # the exceptions and the suspensions (classed)
            C(NI, {7: I(0x100), 8: I(5)}), C(NI, {7: I(0xffffffff), 8: I(5)}), C(NI, {7: I(0x12345), 8: I(5)}),
            C(NI, {7: (ATOM, 2), 8: I(5)}), C(NI, {7: I(2), 8: (ATOM, 5)}),
            C(NI, {7: I(2), 8: (0x22, 0x12345678)}), C(NI, {7: (ATOM, 2), 8: (ATOM, 5)}),
            C(NI, {7: I(0x100), 8: (ATOM, 5)}),
            C(NI, {7: (REF, UV), 8: I(5)}, mem=UVM), C(NI, {7: I(2), 8: (REF, UV)}, mem=UVM)])


def table(keys, mask, else_off=0x20, offs=None):
    """hash_on_constant's cells after the instruction (relative): the else
    cell, mask + 1 slots, the pairs; keys a list of key words, each slot's
    pairs in that order; the pair i's offset 10h * (i + 1) unless offs"""
    slots = {}
    for i, k in enumerate(keys):
        slots.setdefault(k[1] & mask, []).append(i)
    mem = [(1, I(else_off))]
    p = 2 + mask + 1
    for s in range(mask + 1):
        if s in slots:
            mem.append((2 + s, I(len(slots[s]) << 16 | (p - (2 + s)))))
            for i in slots[s]:
                mem.append((p, keys[i]))
                mem.append((p + 1, I((offs[i] if offs else 0x10 * (i + 1)) & 0xffff)))
                p += 2
        else:
            mem.append((2 + s, (ATOM, 0)))
    return tuple(mem)


HOC = 'hash_on_constant'
T3 = table([(ATOM, 5), (ATOM, 9), I(3)], 3)


def H(w, mem=T3, low=0x070003, extra=(), r=None):
    return C(HOC, {low >> 16: w}, base='guard', mem=mem + extra, low=low, r=r)


R55 = {3: I(0x55)}      # R03 not 0 before: the loop count's exits told apart


HASH = ([H(w) for w in ((ATOM, 5), (ATOM, 9), I(3), (ATOM, 1), I(7), (ATOM, 0xd), (ATOM, 0), I(4),
                        I(5), (ATOM, 3), I(0xfffffffd))] +
        [H((ATOM, 0x123456), table([(ATOM, 0x123456)], 0)),
         H((ATOM, 0x41), table([(ATOM, 0x41), (ATOM, 0x31), (ATOM, 0x21), (ATOM, 0x11)], 0xf)),
         H((ATOM, 0x22), table([(ATOM, 0x2), (ATOM, 0x12), (ATOM, 0x22)], 0xf, 0x7ff0,
                               offs=[0x10, 0x20, 0xfff0])),
         H((ATOM, 0x33), table([(ATOM, 0x2)], 0xf, 0xfff8)),
         H((ATOM, 9), low=0x0b0003), H(I(3), low=0x000003),
         H((ATOM, 5), r=R55), H((ATOM, 9), r=R55), H(I(3), r=R55), H((ATOM, 1), r=R55),
         H((ATOM, 0xd), r=R55), H((ATOM, 2), r=R55), H(I(7), r=R55),
         H((ATOM, 0x51), table([(ATOM, 0x41), (ATOM, 0x31), (ATOM, 0x21), (ATOM, 0x11)], 0xf), r=R55),
         H((ATOM, 0x31), table([(ATOM, 0x41), (ATOM, 0x31), (ATOM, 0x21), (ATOM, 0x11)], 0xf), r=R55)] +
        # MRB on: the FINDING (2430 writes A[x] back with the MRB off)
        [H((ST.ATOMx, 5)), H((ST.INTx, 3)), H((ST.ATOMx, 1))] +
        # outside VPIM's precondition (pimf: not modelled; held: OBSERVED)
        [H((REF, CELL), extra=((CELL, (ATOM, 5)),)), H((ST.REFx, CELL), extra=((CELL, (ATOM, 5)),)),
         H((REF, CELL2), extra=((CELL, (ATOM, 5)), (CELL2, (REF, CELL)))),
         H((REF, UV), extra=UVM), H((ST.LIST, CELL)), H((ST.VECT, CELL))])

ATOMG = ([C('atom', {7: w}, base='guard') for w in ((ATOM, 5), (ATOM, 0), (ATOM, 0xffffff), I(5), I(2),
                                                     (ST.LIST, CELL), (ST.VECT, CELL), (ST.STRG, CELL),
                                                     (ST.COD, CELL))] +
         [C('atom', {0: (ATOM, 5)}, regs=(0, 8, 9), base='guard'),
          C('atom', {0: I(5)}, regs=(0, 8, 9), base='guard'),
          # not modelled (the S stage's rows at 3abe not decided): OBSERVED
          C('atom', {7: (ST.ATOMx, 5)}, base='guard'), C('atom', {7: (ST.INTx, 5)}, base='guard'),
          C('atom', {7: (REF, CELL)}, base='guard', mem=((CELL, (ATOM, 5)),)),
          C('atom', {7: (REF, UV)}, base='guard', mem=UVM)])

P2C = 'predicate_to_code'
M1, M2, M3 = (ST.MOD, 0xe00007a6), (ST.MOD, 0xe0000001), (ST.MOD, 0xe0000e4d)   # the boot's modules


def P(mod, name, ar, w4=0x0a, mem=()):
    return C(P2C, {7: mod, 8: name, 9: ar}, mem=((1, (0, w4 << 24)),) + tuple(mem))


PRED = ([P(M1, (ATOM, a), I(n)) for a, n in ((0x3e, 2), (0x3d, 6), (0x3a, 2), (0x3b, 2), (0x3a, 4), (0x3b, 3),
                                             (0x3c, 2))] +
        [P(M2, (ATOM, 2), I(8)), P(M3, (ATOM, 0xab), I(4)),
         P(M1, (ATOM, 0x3e), I(2), w4=7), P(M1, (ATOM, 0x3e), I(2), w4=0), P(M1, (ATOM, 0x3e), I(2), w4=0x1f),
         # no such predicate: the 3-vector
         P(M1, (ATOM, 0x3e), I(3)), P(M1, (ATOM, 0x3f), I(2)), P(M1, (ATOM, 0x123456), I(0)),
         P(M2, (ATOM, 2), I(7)), P(M1, (ATOM, 0x3e), I(0xff)), P(M1, (ATOM, 0x3e), I(0x100)),
         P(M1, (ATOM, 0x3e), I(0x7fffffff)), P(M1, (ATOM, 0x3e), I(3), w4=7),
         # through references
         P((REF, CELL), (ATOM, 0x3e), I(2), mem=((CELL, M1),)),
         P(M1, (ST.REFx, CELL), I(2), mem=((CELL, (ATOM, 0x3e)),)),
         P(M1, (ATOM, 0x3e), (REF, CELL), mem=((CELL, I(2)),)),
         # the exceptions and the suspensions (classed)
         P((ATOM, 5), (ATOM, 0x3e), I(2)), P((ST.COD, 0xe000099d), (ATOM, 0x3e), I(2)),
         P(M1, I(0x3e), I(2)), P(M1, (ATOM, 0x3e), (ATOM, 2)), P(M1, I(0x3e), (ATOM, 2)),
         P(M1, (ATOM, 0x3e), I(0xffffffff)), P(M1, (ATOM, 0x3e), I(0xffffff00)),
         P((REF, UV), (ATOM, 0x3e), I(2), mem=UVM), P(M1, (REF, UV), I(2), mem=UVM),
         P(M1, (ATOM, 0x3e), (REF, UV), mem=UVM)])

CASES = {NI: NEWINST, HOC: HASH, 'atom': ATOMG, P2C: PRED}

# -- running a case -----------------------------------------------------------
EXCEPTION_ENTRY = 0x1920        # 1f2e's jump; family (D)'s 1924 is past it
EXCEPTION_CODES = {1: 'illegal', 2: 'illegal', 3: 'illegal', 8: 'range'}
_PRE = {}


def base_pre(which):
    if which not in _PRE:
        _PRE[which] = SC.base_pre(which)[0]
    return _PRE[which]


def make(case):
    kind, an, regs, base, mem, low, rr = case
    pre = base_pre(base)
    st = pre.copy()
    st.npc = pre.npc
    tag, op = SC.opcode(kind)
    x, y, z = regs
    st.mem[pre.npc] = (tag, op << 24 | (low if low is not None else x << 16 | y << 8 | z))
    for k, w in an:
        st.an[k] = w
    for k, w in rr:
        st.r[k] = w
    for a, w in mem:
        st.mem[a + pre.npc if a < 0x100 else a] = w
    return st


def held_class(p, stop):
    """the held exit as pimf's classes name it: 'exception illegal' /
    'exception range' (1920 entered, the code W10), 'suspend' (4d70-4d8f
    entered), else the STOP or 'end'"""
    words = [u for u, _ in p.trace]
    if EXCEPTION_ENTRY in words:
        code = RC.plain(p.w.get(0x10))
        return 'exception %s' % EXCEPTION_CODES.get(code[1] if isinstance(code, tuple) else None,
                                                    'code %s' % (code,))
    if any(0x4d70 <= u <= 0x4d8f for u in words):
        return 'suspend'
    return stop or 'end'


def pimf_class(msg):
    body = msg.split(': ', 1)[-1].replace(' (not modelled)', '')
    return ' '.join(w for w in body.split() if not w.isdigit())


def held_observed(st, p, pc, stop):
    """an UNREACHED case's held exit, held only: the next pc relative to
    the instruction, and every A / R register and cell that changed"""
    cls = held_class(p, stop)
    if cls.startswith(('exception', 'suspend')):
        return 'held %s' % cls
    hn = RC.held_npc(p, pc)
    out = ['npc %s' % ('pc%+d' % (hn - pc) if isinstance(hn, int) else ST.fmt(RC.plain(hn)))]
    for part, a, b in (('A', st.an, p.an), ('R', st.r, p.r)):
        for k in sorted(set(a) | set(b)):
            if k != ST.R_PC and a.get(k) != RC.plain(b.get(k)):
                out.append('%s%x %s' % (part, k, ST.fmt(RC.plain(b.get(k)))))
    for k in sorted(set(st.mem) | set(p.mem)):
        if st.mem.get(k) != RC.plain(p.mem.get(k)):
            out.append('[%08x] %s' % (k, ST.fmt(RC.plain(p.mem.get(k)))))
    if stop:
        out.append(stop.split(':')[0])
    return '; '.join(out)


def run_case(case):
    """-> (result, words, detail, observed)"""
    st = make(case)
    kind = case[0]
    p, pc, n, stop = RC.held_run(st, kind)
    if stop and stop.startswith('ref/pu STOP ') and stop[12:].isdigit():
        raise RuntimeError('%s: a cell the case did not plant was read (%s)' % (fmt_case(case), stop))
    words = {u for u, _ in p.trace}
    obs = held_class(p, stop)
    post = st.copy()
    post.npc = st.npc
    try:
        pimf.Machine(post, st.npc).step()
    except pimf.Unreached as e:
        msg = str(e)
        if obs.startswith('ref/pu STOP'):
            return 'STOP', words, '%s (pimf %s)' % (stop, pimf_class(msg) if '(not modelled)' in msg
                                                    else msg), held_observed(st, p, pc, stop)
        if msg.startswith(kind + ': ') and '(not modelled)' in msg and \
                (msg.split(': ', 1)[1].startswith(('exception', 'suspend'))):
            want = pimf_class(msg)
            return ('class-equal' if want == obs else 'class-unequal'), words, \
                'pimf %s, held %s' % (want, obs), obs
        return 'UNREACHED', words, 'pimf: %s' % msg, held_observed(st, p, pc, stop)
    if stop:
        return 'STOP', words, stop, held_observed(st, p, pc, stop)
    if obs != 'end':
        # pimf ran the instruction; the held words left by an exception or
        # a suspension
        return 'class-unequal', words, 'pimf end, held %s' % obs, obs
    d = RC.compare(post, p, pc)
    return ('equal' if not d else 'unequal'), words, '; '.join(d[:3]), obs


def fmt_case(c):
    kind, an, regs, base, mem, low, rr = c
    s = ' '.join('A%x=%s' % (k, ST.fmt(w)) for k, w in an)
    if low is not None:
        s += ' low %06x' % low
    if rr:
        s += ' ' + ' '.join('R%02x=%s' % (k, ST.fmt(w)) for k, w in rr)
    elif regs != (7, 8, 9):
        s += ' x,y,z %s' % ','.join('%x' % r for r in regs)
    if kind == HOC and mem[:len(T3)] != T3:
        s += ' (own table)'
    return '%s %s' % (kind, s)


def run_kind(kind, verbose=False, quiet=False):
    res, words = [], set()
    for c in CASES[kind]:
        r, w, det, obs = run_case(c)
        words |= w
        res.append((c, r, det, obs))
        if verbose or (r != 'equal' and not quiet):
            print('   %-48s %s%s' % (fmt_case(c), r, ': ' + det if det and r != 'equal' else ''))
    count = {r: sum(1 for x in res if x[1] == r) for r in ('equal', 'class-equal')}
    return len(res), count['equal'], count['class-equal'], len(words), res


def report(kinds, verbose=False, quiet=False):
    out = {}
    for k in kinds:
        n, eq, ceq, nw, _ = run_kind(k, verbose, quiet)
        out[k] = (n, eq, ceq, nw)
        if not quiet:
            print('%-17s %2d SYNTHETIC cases, %2d equal, %2d class-equal, %3d held words'
                  % (k, n, eq, ceq, nw))
    return out


def all_cases():
    out = {}
    for k in CASES:
        for i, c in enumerate(CASES[k]):
            r, _, det, obs = run_case(c)
            out[(k, i)] = (r, det, str(obs))
    return out


def outcome_sets(base):
    """-> (unequal / class-unequal cases {kind: [(i, detail)]}, UNREACHED
    cases {kind: [(i, held observation)]})"""
    bad, unr = {}, {}
    for (k, i), (r, det, obs) in sorted(base.items()):
        if r in ('unequal', 'class-unequal'):
            bad.setdefault(k, []).append((i, '%s: %s' % (r, det)))
        elif r in ('UNREACHED', 'STOP'):
            unr.setdefault(k, []).append((i, '%s: %s' % (r, obs)))
    return bad, unr


def held_words():
    w = set()
    for k in CASES:
        for c in CASES[k]:
            w |= run_case(c)[1]
    return w


# -- pins (OBSERVED; --observe prints them) -----------------------------------
# kind -> (cases, equal, class-equal, distinct held words run); OBSERVED 2026-12-06
# F4 twenty-third milestone: new_instruction 39 (operand 2 a REFo to an
# unbound variable) left class-equal: pimf now takes decision 25's suspension
# (code.py 'ni_unbound_off', OBSERVED ipl:boot/0 568909), which reads the
# builtin cell 32d5 this SYNTHETIC state does not lay (was 10 class-equal;
# model_newinst_swap 30 -> 32)
# F4 thirty-third milestone: hash_on_constant 30 and 32 (a key through a REF)
# now equal, the S stage's dereference applied ('hoc_deref') and pimf's arm
# 'hoc_ref_off'; 29 frees the REFo's cell in both, R19 STALE here (F4's
# reading of 2470 is not applied in this suite; equal on ipl:boot/0
# 199977653); 31 (a REFo to an MRB-on value) not modelled, as before.
# predicate_to_code 30 and 31 (an unbound operand) left class-equal as
# new_instruction 39 did: pimf takes decision 25's suspension, whose cell
# 32f3 this state does not lay (was hash_on_constant 26 equal, 32 words;
# predicate_to_code 7 class-equal; 136 words)
PIN = {'new_instruction': (40, 28, 9, 50),
 'hash_on_constant': (35, 28, 0, 40),
 'atom': (15, 11, 0, 4),
 'predicate_to_code': (33, 22, 5, 88)}
# the cases where the held words and the contract differ (family_e.md FINDINGs)
FINDINGS = {'hash_on_constant': [(26, 'unequal: an 7 pimf 03:00000005, held 02:00000005'),
                      (27, 'unequal: an 7 pimf 01:00000003, held 00:00000003'),
                      (28, 'unequal: an 7 pimf 03:00000001, held 02:00000001'),
                      (29, 'unequal: r 19 pimf 06:e0400100, held STALE')],
 'predicate_to_code': [(28, 'class-unequal: pimf exception range, held end'),
                       (29, 'class-unequal: pimf exception range, held end')]}
# the cases pimf does not model or the held words STOP on: their held exits (held only)
OBSERVED = {'atom': [(11, 'UNREACHED: npc pc+6'),
          (12, 'UNREACHED: npc pc+6'),
          (13, 'UNREACHED: npc pc+6'),
          (14, 'UNREACHED: npc pc+6')],
 'hash_on_constant': [(31, 'UNREACHED: npc pc+24; A7 02:00000005; R19 STALE; [e0400100] 11:f2000006'),
                      (33, 'UNREACHED: npc pc+35'),
                      (34, 'UNREACHED: npc pc+35')],
 'new_instruction': [(21, 'UNREACHED: held exception illegal'),
                     (22, 'UNREACHED: held exception illegal'),
                     (39, 'UNREACHED: held suspend')],
 'predicate_to_code': [(20, 'STOP: npc pc+1; R3 00:00000001; ref/pu STOP 0dc3'),
                       (30, 'UNREACHED: held suspend'),
                       (31, 'UNREACHED: held suspend'),
                       (32, 'STOP: npc pc+1; R3 00:00000002; Re 00:00000000; ref/pu STOP 0de2')]}
WORDS = 144
# injection -> (cases changed in result, detail or held observation, the kinds)
INJECT = {'synth_code_forms_off': (123,
                          ['atom', 'hash_on_constant', 'new_instruction', 'predicate_to_code']),
 'synth_code_v2t_off': (38, ['new_instruction']),
 'synth_code_v2t_tag6': (5, ['new_instruction']),
 'model_newinst_swap': (32, ['new_instruction']),
 'model_newinst_tag6': (5, ['new_instruction']),
 'model_hash_compare_tag': (4, ['hash_on_constant']),
 'model_hash_miss_pc2': (14, ['hash_on_constant']),
 'model_atom_fail_plus1': (7, ['atom']),
 'model_r03_pos_off': (28, ['new_instruction']),
 'model_hash_r03_off': (13, ['hash_on_constant']),
 'synth_code_p2c_shl_off': (24, ['predicate_to_code']),
 'model_p2c_key_no_plus': (16, ['predicate_to_code']),
 'model_p2c_no_sign_check': (2, ['predicate_to_code']),
 'model_p2c_r03_entry': (2, ['predicate_to_code'])}


# -- injections ------------------------------------------------------------------
def _inj_model(name):
    return lambda: pimf.INJECTED.add(name)


INJECTIONS = {
    'synth_code_forms_off': lambda: [SU.FORMS.pop(k, None) for k in FAME_FORMS],
    # (and pu.py's set: f4_count's apply_f4 puts 1ead there too, F4 twenty-third)
    'synth_code_v2t_off': lambda: (VALUE_TO_TAG_WORDS.discard(0x1ead), PU.VALUE_TO_TAG_WORDS.discard(0x1ead)),
    'synth_code_v2t_tag6': lambda: V2T_MASK.__setitem__(0, 0x3f),
    'model_newinst_swap': _inj_model('newinst_swap'),
    'model_newinst_tag6': _inj_model('newinst_tag6'),
    'model_hash_compare_tag': _inj_model('hash_compare_tag'),
    'model_hash_miss_pc2': _inj_model('hash_miss_pc2'),
    'model_atom_fail_plus1': _inj_model('atom_fail_plus1'),
    'model_r03_pos_off': _inj_model('r03_pos_off'),
    'model_hash_r03_off': _inj_model('hash_r03_off'),
    'synth_code_p2c_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(FAME_SHIFT_WORDS),
    'model_p2c_key_no_plus': _inj_model('p2c_key_no_plus'),
    'model_p2c_no_sign_check': _inj_model('p2c_no_sign_check'),
    'model_p2c_r03_entry': _inj_model('p2c_r03_entry'),
}
_SAVE = {}


def save():
    _SAVE['forms'] = dict(SU.FORMS)
    _SAVE['v2t'] = set(VALUE_TO_TAG_WORDS)
    _SAVE['gset'] = set(PU.GSET_SHIFT_WORDS)


def clear_injections():
    SU.FORMS.clear()
    SU.FORMS.update(_SAVE['forms'])
    VALUE_TO_TAG_WORDS.clear()
    VALUE_TO_TAG_WORDS.update(_SAVE['v2t'])
    V2T_MASK[0] = 0xff
    PU.GSET_SHIFT_WORDS.clear()
    PU.GSET_SHIFT_WORDS.update(_SAVE['gset'])
    pimf.INJECTED.clear()


def suite():
    t0 = time.time()
    good = True
    out = report(list(CASES), quiet=True)
    ok = out == PIN
    good &= ok
    print('%-4s synth_code: %d kinds, %d SYNTHETIC cases, %d equal, %d class-equal (MODEL-STARTED)%s'
          % ('ok' if ok else 'FAIL', len(out), sum(v[0] for v in out.values()),
             sum(v[1] for v in out.values()), sum(v[2] for v in out.values()),
             '' if ok else '; got %s' % out))
    base = all_cases()
    bad, unr = outcome_sets(base)
    ok = bad == FINDINGS
    good &= ok
    print('%-4s synth_code: %d cases where the held words and the contract differ (FINDINGs, OBSERVED)%s'
          % ('ok' if ok else 'FAIL', sum(len(v) for v in bad.values()), '' if ok else '; got %s' % bad))
    ok = unr == OBSERVED
    good &= ok
    print('%-4s synth_code: %d cases pimf does not model, the held exits pinned (OBSERVED, held only)%s'
          % ('ok' if ok else 'FAIL', sum(len(v) for v in unr.values()), '' if ok else '; got %s' % unr))
    got = len(held_words())
    ok = got == WORDS
    good &= ok
    print('%-4s synth_code: %d distinct held words run%s' % ('ok' if ok else 'FAIL', got,
                                                              '' if ok else ' (pinned %s)' % WORDS))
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
        ok = INJECT is not None and INJECT.get(name) == res and res[0] > 0
        good &= ok
        print('%-4s injection %-26s %d cases changed, kinds %s%s'
              % ('ok' if ok else 'FAIL', name, len(new), ' '.join(kinds) or 'none',
                 '' if ok else ' (pinned %s)' % (INJECT.get(name) if INJECT else None,)))
    print('synth_code suite: %s (%.1f s)' % ('PASS' if good else 'FAIL', time.time() - t0))
    return 0 if good else 1


def observe():
    out = report(list(CASES), quiet=True)
    print('PIN = %r' % out)
    base = all_cases()
    bad, unr = outcome_sets(base)
    print('FINDINGS = %r' % bad)
    print('OBSERVED = %r' % unr)
    print('WORDS = %d' % len(held_words()))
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
    print('INJECT = %r' % inj)


def main(argv):
    apply_fame()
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
    print('synth_code: %d kinds, %d SYNTHETIC cases, %d equal, %d class-equal (%.1f s)'
          % (len(out), sum(v[0] for v in out.values()), sum(v[1] for v in out.values()),
             sum(v[2] for v in out.values()), time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
