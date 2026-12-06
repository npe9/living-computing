#!/usr/bin/env python3
"""F3 family (A) of docs/pu_fast_plan.md: the integer arithmetic and bit
built-ins run on the held words from SYNTHETIC pre-states.

    python3 ref/pu/synth_check.py [KIND ...] [-v]   the cases, one line per kind
    python3 ref/pu/synth_check.py --suite           pins and injections (run_tests.sh)
    python3 ref/pu/synth_check.py --inject NAME [KIND ...]

WHY SYNTHETIC.  The u3e run stops at k 1150 (execute 4cc5, the slit event
F3 (C) raised), and every family (A) kind is first met after it in the
boot census (add 1649, equal 1650, b_and 1459, ...), so routine_check.py
cannot sample them.  Here each case takes the model's (ref/pimf) state
at a boundary it DOES reach, before 1142 (so pstr and slit_check are as
the boot leaves them), and replaces two things:
  - the instruction cell at the next pc: the family (A) kind's opcode
    (the decode table's tag 22 / 23 and opcode byte), the base
    instruction's x, y, z fields kept;
  - A[x] and A[y]: the case's operands (or the base's own, 'keep').
Nothing else is touched.  The held words run from that state through
routine_check.held_run (a fresh PU, the dead parts poisoned, the S stage
from setup.FORMS), pimf (ref/pimf/arith.py, the built-in's contract from
VPIM, NOT from the held words) steps the same state, and
routine_check.compare compares R, A, all memory, W1f, istr, the flags
and the next pc, no field masked.

LABELS.  Every result here is SYNTHETIC and MODEL-STARTED.  No kind is
counted as done until it is re-run at a shape the boot reaches
(routine_check.py, once the run passes 1150).  The operand shapes are
the census's for the sibling kinds (INTo,INTo: less_than 67, b_add 455;
REFo,INTo: b_add 636); the family's own census shapes are in
tools/boot_census/form_shapes.tsv's (later) rows.

THE SECOND MILESTONE (2026-12-05): multiply / divide / modulo and their
bodies (the shared routines 24d2-24f7, 2521-2537, the exits 253e / 2541),
ref/pu/readme/family_a.md "F3 family (A), second milestone".  The cases
whose held result differs from the contract are pinned in KNOWN_UNEQUAL
(--suite asserts exactly that set).

FAMILY (B), FIRST MILESTONE (2026-12-06): vector_element, b_vector_element,
string, b_string, put_vector_N[01] / [02] / [05] / [06] against
ref/pimf/vector.py (VPIM's struct built-ins, PIMOS manual, pimm.py), the
cases planting their own vectors and strings at e0400000 and setting the
register fields (make()'s ext: 'regs', 'z', 'cell2', 'mem');
ref/pu/readme/family_b.md.  FAMB_UNEQUAL joins KNOWN_UNEQUAL, FAMB_PIN
PIN, FAMB_INJECT INJECT.

THE BASES (u3e's step k; the model's pre-state there):
  guard  67  less_than (x 2, y 1, z 0; R11 the alternative)
  body  455  b_add, INTo,INTo
  ref   636  b_add, A[x] a REFo to an INTo (b_add's dereference arm, HELD)
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import routine_check as RC  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import pimf  # noqa: E402
import state as ST  # noqa: E402

INT, ATOM = ST.INT, ST.ATOM
BASES = {'guard': 67, 'body': 455, 'ref': 636}

# operands: (tag, value) words, 'keep' the base's own
P, Q = (INT, 0x0f0f1234), (INT, 0x00ff00f0)         # positive, different bits
N = (INT, (-5) & 0xffffffff)
MAX, MIN = (INT, 0x7fffffff), (INT, 0x80000000)
ONE, MONE, ZERO = (INT, 1), (INT, 0xffffffff), (INT, 0)
AT = (ATOM, 0x123)                                  # bound, not an integer
AT3 = (ATOM, 3)                                     # ... with a value a shift count could be
KEEP = 'keep'
XREF = 'xref'           # the base's A[x] (at 'ref': a REFo to an INTo), as this operand
XREFX = 'xrefx'         # the same pointer with the MRB on: a REFx to the INTo

COMPARE = [('guard', KEEP, KEEP), ('guard', P, Q), ('guard', Q, P), ('guard', P, P),
           ('guard', N, P), ('guard', P, N), ('guard', AT, P), ('guard', P, AT), ('ref', KEEP, KEEP),
           ('ref', P, XREF), ('ref', XREFX, P), ('ref', P, XREFX)]
GUARD_ARITH = [('guard', KEEP, KEEP), ('guard', P, Q), ('guard', Q, P), ('guard', N, Q),
               ('guard', MAX, ONE), ('guard', MIN, MONE), ('guard', MIN, ONE), ('guard', MAX, MONE),
               ('guard', ZERO, MIN), ('guard', AT, P), ('guard', P, AT), ('ref', KEEP, KEEP),
               ('ref', P, XREF), ('ref', XREFX, P), ('ref', P, XREFX)]
BODY_BITS = [('body', KEEP, KEEP), ('body', P, Q), ('body', N, Q), ('body', MIN, MONE),
             ('ref', KEEP, KEEP), ('ref', KEEP, P), ('ref', P, XREF), ('ref', XREFX, P)]
BODY_ARITH = BODY_BITS[:3] + [('body', MAX, ZERO), ('body', MIN, ZERO)] + BODY_BITS[4:]
C = [(INT, n) for n in (0, 1, 4, 31, 32, 0xffffffff)]
SHIFT_GUARD = [('guard', P, c) for c in C] + [('guard', N, C[2]), ('guard', AT, C[1]), ('guard', P, AT),
                                              ('guard', P, AT3), ('ref', KEEP, C[2]), ('ref', XREFX, C[2]),
                                              ('ref', P, XREF)]
SHIFT_BODY = [('body', P, c) for c in C[:4]] + [('body', N, C[2]), ('ref', KEEP, C[2]), ('ref', P, XREF),
                                               ('ref', XREFX, C[2])]
# multiply / divide / modulo (the second milestone): signs, the overflow of
# each sign, 2^31 in either place, zero, and a non-integer
def I(n):
    return (INT, n & 0xffffffff)


MUL_PAIRS = [(I(7), I(3)), (I(-7), I(3)), (I(3), I(-7)), (I(-3), I(-7)), (I(0), I(7)), (I(7), I(0)),
             (I(0x10000), I(0x8000)), (I(-0x10000), I(0x8000)), (I(0x8000), I(-0x10000)),
             (I(46340), I(46340)), (I(46341), I(46341)), (I(0x12345), I(-0x678)),
             (I(0x7fffffff), ONE), (MIN, ONE), (ONE, MIN), (MIN, MONE), (MIN, MIN), (MIN, I(2)),
             (I(0x10), I(0x8000000)), (I(0xfff), I(0xfff))]
MUL_GUARD = [('guard', KEEP, KEEP), ('guard', P, Q)] + [('guard', a, b) for a, b in MUL_PAIRS] + [
    ('guard', AT, P), ('guard', P, AT), ('ref', KEEP, KEEP), ('ref', P, XREF), ('ref', XREFX, P),
    ('ref', P, XREFX)]
MUL_BODY = [('body', KEEP, KEEP)] + [('body', a, b) for a, b in MUL_PAIRS
                                    if b != MIN and (a, b) not in ((I(0x10000), I(0x8000)), (I(0x8000), I(-0x10000)), (I(46341), I(46341)),
                                                                   (MIN, MONE), (MIN, I(2)), (I(0x10), I(0x8000000)))] + [
    ('ref', KEEP, KEEP), ('ref', KEEP, I(3)), ('ref', P, XREF), ('ref', XREFX, I(3))]
DIV_PAIRS = [(I(100), I(7)), (I(-100), I(7)), (I(100), I(-7)), (I(-100), I(-7)), (I(7), I(100)),
             (I(0), I(5)), (MIN, ONE), (MIN, I(7)), (MIN, I(-2)), (MIN, MIN), (I(7), MIN),
             (MAX, ONE), (ONE, ONE), (MIN, I(0x40000000)), (P, Q), (I(0x7ffffffe), MAX)]
DIV_GUARD = [('guard', KEEP, KEEP)] + [('guard', a, b) for a, b in DIV_PAIRS] + [
    ('guard', I(5), ZERO), ('guard', I(-5), ZERO), ('guard', ZERO, ZERO), ('guard', MIN, MONE),
    ('guard', AT, P), ('guard', P, AT), ('ref', KEEP, KEEP), ('ref', P, XREF), ('ref', XREFX, P),
    ('ref', P, XREFX)]
DIV_BODY = [('body', KEEP, KEEP)] + [('body', a, b) for a, b in DIV_PAIRS] + [
    ('ref', KEEP, KEEP), ('ref', KEEP, I(3)), ('ref', P, XREF), ('ref', XREFX, I(3))]
# FIRMWARE DIFFERS FROM THE CONTRACT (OBSERVED 2026-12-05): a guard
# multiply whose larger magnitude is 2^31 with a positive product not 0:
# the held 24e3 writes A[z] := 0 before the fail exit, VPIM fails before
# any write (ref/pimf/arith.py).  These cases are pinned unequal.
KNOWN_UNEQUAL = {('multiply', 'guard', MIN, MONE), ('multiply', 'guard', MIN, MIN)}

CASES = {
    'less_than': COMPARE, 'not_less_than': COMPARE, 'equal': COMPARE, 'not_equal': COMPARE,
    'add': GUARD_ARITH, 'subtract': GUARD_ARITH, 'and': GUARD_ARITH, 'or': GUARD_ARITH,
    'exclusive_or': GUARD_ARITH,
    'shift_left': SHIFT_GUARD, 'shift_right': SHIFT_GUARD,
    'b_shift_left': SHIFT_BODY, 'b_shift_right': SHIFT_BODY,
    'b_add': BODY_ARITH, 'b_subtract': BODY_ARITH,
    'b_and': BODY_BITS, 'b_or': BODY_BITS, 'b_exclusive_or': BODY_BITS,
    'multiply': MUL_GUARD, 'divide': DIV_GUARD, 'modulo': DIV_GUARD,
    'b_multiply': MUL_BODY, 'b_divide': DIV_BODY, 'b_modulo': DIV_BODY,
}

# OBSERVED (2026-12-05): kind -> (cases, equal, distinct held words run)
PIN = {
    'less_than': (12, 12, 7),
    'not_less_than': (12, 12, 7),
    'equal': (12, 12, 7),
    'not_equal': (12, 12, 7),
    'add': (15, 15, 6),
    'subtract': (15, 15, 6),
    'and': (15, 15, 10),
    'or': (15, 15, 10),
    'exclusive_or': (15, 15, 10),
    'shift_left': (13, 13, 10),
    'shift_right': (13, 13, 12),
    'b_shift_left': (8, 8, 24),
    'b_shift_right': (8, 8, 24),
    'b_add': (9, 9, 22),
    'b_subtract': (9, 9, 22),
    'b_and': (8, 8, 21),
    'b_or': (8, 8, 21),
    'b_exclusive_or': (8, 8, 21),
    'multiply': (28, 26, 58),
    'divide': (27, 27, 59),
    'modulo': (27, 27, 56),
    'b_multiply': (17, 17, 65),
    'b_divide': (21, 21, 70),
    'b_modulo': (21, 21, 67),
}

_PRE = {}


def base_pre(which):
    if which not in _PRE:
        _PRE[which] = RC.pre_state_at(BASES[which])
    return _PRE[which]


def opcode(kind):
    idx = RC.FW_entries()[kind][0]
    return {2: 0x22, 3: 0x23}[idx >> 8], idx & 255


def make(kind, which, ox, oy, ext=()):
    """the case's pre-state; ext (family (B)): ('regs', (x, y, z)) the
    instruction's register fields, ('z', word) A[z], ('cell2', v) the
    second cell {00, v}, ('mem', ((address, word), ..)) cells planted"""
    pre, _ = base_pre(which)
    ext = dict(ext)
    st = pre.copy()
    st.npc = pre.npc
    v = pre.mem[pre.npc][1]
    if 'regs' in ext:
        rx, ry, rz = ext['regs']
        v = (v & 0xff000000) | rx << 16 | ry << 8 | rz
    x, y, z = v >> 16 & 255, v >> 8 & 255, v & 255
    tag, op = opcode(kind)
    st.mem[pre.npc] = (tag, op << 24 | (v & 0xffffff))
    bx = pre.an.get(x)
    sub = {XREF: bx, XREFX: (ST.REFx, bx[1]) if bx else None}
    if ox != KEEP:
        st.an[x] = sub.get(ox, ox) if isinstance(ox, str) else ox
    if oy != KEEP:
        st.an[y] = sub.get(oy, oy) if isinstance(oy, str) else oy
    if 'z' in ext:
        st.an[z] = ext['z']
    if 'cell2' in ext:
        st.mem[pre.npc + 1] = (0x00, ext['cell2'])
    for a, w in ext.get('mem', ()):
        st.mem[a] = w
    return st


def fmt_op(o):
    return o if isinstance(o, str) else ST.fmt(o)


def fmt_ext(rest):
    if not rest:
        return ''
    e = dict(rest[0])
    out = ['%s=%s' % (k, ST.fmt(e[k]) if k == 'z' else e[k]) for k in ('regs', 'z') if k in e]
    if 'cell2' in e:
        out.append('w4=%x' % (e['cell2'] >> 24))
    return '[%s] ' % ' '.join(out)


def run_case(kind, which, ox, oy, ext=()):
    """-> (result, words, detail): result 'equal', 'unequal', 'STOP' (ref/pu)
    or 'UNREACHED' (pimf)"""
    st = make(kind, which, ox, oy, ext)
    p, pc, n, stop = RC.held_run(st, kind)
    words = {u for u, _ in p.trace}
    post = st.copy()
    post.npc = st.npc
    try:
        pimf.Machine(post, st.npc).step()
    except pimf.Unreached as e:
        return 'UNREACHED', words, 'pimf: %s%s' % (e, '; ' + stop if stop else '')
    if stop:
        return 'STOP', words, stop
    d = RC.compare(post, p, pc)
    return ('equal' if not d else 'unequal'), words, '; '.join(d[:3])


def run_kind(kind, verbose=False):
    res = []
    words = set()
    for case in CASES[kind]:
        which, ox, oy = case[:3]
        r, w, det = run_case(kind, *case)
        words |= w
        res.append((which, ox, oy, r, det))
        if verbose or r != 'equal':
            print('   %-14s %-5s %-12s %-12s %s%s%s' % (kind, which, fmt_op(ox), fmt_op(oy),
                                                      fmt_ext(case[3:]), r, ': ' + det if det else ''))
    eq = sum(1 for r in res if r[3] == 'equal')
    return len(res), eq, len(words), res


def report(kinds, verbose=False, quiet=False):
    out = {}
    for k in kinds:
        n, eq, nw, res = run_kind(k, verbose and not quiet)
        out[k] = (n, eq, nw)
        if not quiet:
            print('%-14s %2d SYNTHETIC cases, %2d equal, %3d held words' % (k, n, eq, nw))
    return out


# -- injections (each a decision of this step; OBSERVED in INJECT) -----------
def _inj_body_form_y():
    for k in ('b_and', 'b_or', 'b_exclusive_or'):
        SU.FORMS[k] = ('y', None)


def _inj_xy_tested_x():
    SU.ODPF3_XY_TESTED = 1


def _inj_j1_29b9_off():
    PU.J1_CNDF_WORDS.discard(0x29b9)


def _inj_jmpf8_cndd_not():
    PU.JMPF8_FAMA_NOT[0] = True


def _inj_jmpf8_cndd_off():
    PU.JMPF8_FAMA_WORDS.clear()


def _inj_j1_29bc_off():
    PU.J1_CNDF_WORDS.discard(0x29bc)


def _inj_j1_2933_off():
    PU.J1_CNDF_WORDS.difference_update({0x2933, 0x2943})


def _inj_shl_off():
    PU.GSET_SHIFT_WORDS.difference_update(PU.FAMA_SHIFT_WORDS)


def _inj_cnd1_off():
    PU.CND1_WORDS.difference_update(PU.FAMA_CND1_WORDS)


def _inj_cnd1_borrow():
    PU.CND1_MODE.update({u: 'borrow' for u in PU.FAMA_CND1_WORDS})


def _inj_odpf2_refx_off():
    SU.ODPF2_OTHER_TAGS.discard(0x07)


def _inj_exsw00_off():
    for k in PU.EXSW00_OPS:
        PU.MCF_SUB_FLAGS.pop(k, None)


def _inj_exsw00_reversed():
    for k, (name, val) in PU.EXSW00_OPS.items():
        PU.MCF_SUB_FLAGS[k] = (name, not val)


def _inj_mul_jr_off():
    PU.MULTIWAY_JR_WORDS.discard(0x24e8)


def _inj_mul_shl_off():
    PU.GSET_SHIFT_WORDS.difference_update(PU.MUL2_SHIFT_WORDS)


def _inj_mul_cnd1_off():
    PU.CND1_WORDS.difference_update(PU.MUL2_CND1_WORDS)


def _inj_mul_cnd1_borrow():
    PU.CND1_MODE.update({u: 'borrow' for u in PU.MUL2_CND1_WORDS})


def _inj_prior(mode):
    def f():
        PU.PRIOR_MODE[0] = mode
    return f


def _inj_prior_off():
    PU.PRIOR_WORDS.clear()


def _inj_alf_ovf_off():
    PU.ALF_OVF_WORDS.clear()


def _inj_alf_ovf_false():
    PU.ALF_OVF_FALSE[0] = True


def _inj_div_const_off():
    PU.MCF_EM1_CONST_WORDS.clear()


def _inj_j1_252e_off():
    PU.J1_CNDF_WORDS.difference_update(PU.DIV_J1_CNDF_WORDS)


def _inj_end_mstk_off():
    PU.END_DROPS_MSTK_WORDS.clear()


def _inj_muldiv_form_y():
    for k in ('b_multiply', 'b_divide', 'b_modulo'):
        SU.FORMS[k] = ('y', None)


def _inj_model(name):
    return lambda: pimf.INJECTED.add(name)


INJECTIONS = {
    'synth_body_form_y': _inj_body_form_y,
    'synth_xy_tested_x': _inj_xy_tested_x,
    'synth_j1_29b9_off': _inj_j1_29b9_off,
    'synth_j1_2933_off': _inj_j1_2933_off,
    'synth_j1_29bc_off': _inj_j1_29bc_off,
    'synth_jmpf8_not': _inj_jmpf8_cndd_not,
    'synth_jmpf8_off': _inj_jmpf8_cndd_off,
    'synth_shl_3af2_off': _inj_shl_off,
    'synth_cnd1_off': _inj_cnd1_off,
    'synth_cnd1_borrow': _inj_cnd1_borrow,
    'synth_odpf2_refx_off': _inj_odpf2_refx_off,
    'model_guard_deref_frees': _inj_model('guard_deref_frees'),
    'model_y_free_own_tag': _inj_model('y_free_own_tag'),
    'model_y_no_r03': _inj_model('y_no_r03'),
    'synth_exsw00_off': _inj_exsw00_off,
    'synth_exsw00_reversed': _inj_exsw00_reversed,
    'synth_mul_jr_off': _inj_mul_jr_off,
    'synth_mul_shl_off': _inj_mul_shl_off,
    'synth_mul_cnd1_off': _inj_mul_cnd1_off,
    'synth_mul_cnd1_borrow': _inj_mul_cnd1_borrow,
    'synth_prior_plus1': _inj_prior('plus1'),
    'synth_prior_index': _inj_prior('index'),
    'synth_prior_off': _inj_prior_off,
    'synth_alf_ovf_off': _inj_alf_ovf_off,
    'synth_alf_ovf_false': _inj_alf_ovf_false,
    'synth_div_const_off': _inj_div_const_off,
    'synth_j1_252e_off': _inj_j1_252e_off,
    'synth_end_mstk_off': _inj_end_mstk_off,
    'synth_muldiv_form_y': _inj_muldiv_form_y,
    'model_mul_lc_off': _inj_model('mul_lc_off'),
    'model_div_lc_off': _inj_model('div_lc_off'),
}
INJECT = {      # OBSERVED 2026-12-05: (cases whose result changed, the kinds)
    'synth_body_form_y': (21, ['b_and', 'b_exclusive_or', 'b_or']),
    'synth_xy_tested_x': (9, ['add', 'divide', 'modulo', 'multiply', 'not_equal', 'not_less_than', 'shift_left', 'shift_right', 'subtract']),
    'synth_j1_29b9_off': (13, ['b_and', 'b_exclusive_or', 'b_or', 'b_shift_left', 'b_shift_right']),
    'synth_j1_2933_off': (2, ['b_add', 'b_subtract']),
    'synth_j1_29bc_off': (1, ['b_shift_right']),
    'synth_jmpf8_not': (13, ['and', 'exclusive_or', 'or', 'shift_left', 'shift_right']),
    'synth_jmpf8_off': (18, ['and', 'exclusive_or', 'or', 'shift_left', 'shift_right']),
    'synth_shl_3af2_off': (8, ['shift_left']),
    'synth_cnd1_off': (31, ['b_shift_left', 'b_shift_right', 'shift_left', 'shift_right']),
    'synth_cnd1_borrow': (27, ['b_shift_left', 'b_shift_right', 'shift_left', 'shift_right']),
    'synth_odpf2_refx_off': (10, ['b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract']),
    'model_guard_deref_frees': (54, ['add', 'and', 'divide', 'equal', 'exclusive_or', 'less_than', 'modulo', 'multiply', 'not_equal', 'not_less_than', 'or', 'shift_left', 'shift_right', 'subtract']),
    'model_y_free_own_tag': (10, ['b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract']),
    'model_y_no_r03': (7, ['b_add', 'b_and', 'b_exclusive_or', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract']),
    'synth_exsw00_off': (135, ['b_divide', 'b_modulo', 'b_multiply', 'divide', 'modulo', 'multiply']),
    'synth_exsw00_reversed': (15, ['divide', 'modulo', 'multiply']),
    'synth_mul_jr_off': (31, ['b_multiply', 'multiply']),
    'synth_mul_shl_off': (43, ['b_multiply', 'multiply']),
    'synth_mul_cnd1_off': (43, ['b_multiply', 'multiply']),
    'synth_mul_cnd1_borrow': (23, ['b_multiply', 'multiply']),
    'synth_prior_plus1': (45, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_prior_index': (45, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_prior_off': (56, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_alf_ovf_off': (78, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_alf_ovf_false': (6, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_div_const_off': (72, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_j1_252e_off': (62, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_end_mstk_off': (8, ['divide', 'modulo']),
    'synth_muldiv_form_y': (48, ['b_divide', 'b_modulo', 'b_multiply']),
    'model_mul_lc_off': (29, ['b_multiply', 'multiply']),
    'model_div_lc_off': (50, ['b_divide', 'b_modulo', 'divide', 'modulo']),
}

# -- F3 family (B): vectors and strings (2026-12-06; ref/pu/readme/family_b.md)
# The cases plant their own structures (FAMB_MEM, at e0400000, above every
# cell the bases hold) and set the register fields (x 2, y 1, z 0; a body's
# second cell w4 3), so one base serves each: guard 67, body 455.
V3, V1, V2U, VL, VR = 0xe0400000, 0xe0400010, 0xe0400030, 0xe0400100, 0xe0400040
V3o, V3x, V1o, V2u = (0x16, V3), (0x17, V3), (0x12, V1), (0x14, V2U)
VLo, VLx = (ST.VECT, VL), (ST.VECT | 1, VL)
FAMB_MEM = ((V3, (INT, 0x11)), (V3 + 1, (ATOM, 0x22)), (V3 + 2, (ST.LIST, 0xe0400200)),
            (V1, (ST.LISTx, 0xe0400220)),
            (V2U, (INT, 1)), (V2U + 1, (ST.UNDF, V2U + 1)),
            (VL, (ST.VDESC, VL + 3)), (VL + 1, (INT, 7)), (VL + 2, (INT, 7)),
            (VL + 3, (INT, 0x55)), (VL + 4, (ST.LIST, 0xe0400200)), (VL + 5, (0x12, V1)),
            (VL + 6, (INT, 0)), (VL + 7, (INT, 1)), (VL + 8, (INT, 2)),
            (VL + 9, (ST.LISTx, 0xe0400210)),
            (VR, V3o), (VR + 1, I(1)), (VR + 2, VLo), (VR + 3, I(6)))
R_V3, R_I1, R_VL, R_I6 = (ST.REF, VR), (ST.REF, VR + 1), (ST.REF, VR + 2), (ST.REF, VR + 3)
X_V3, X_I1 = (ST.REFx, VR), (ST.REFx, VR + 1)
EXT_G = (('mem', FAMB_MEM), ('regs', (2, 1, 0)))
EXT_B = (('cell2', 0x03000000), ('mem', FAMB_MEM), ('regs', (2, 1, 0)))


def famb(which, ext, pairs):
    return [(which, a, b, ext) for a, b in pairs]


VE_GUARD = famb('guard', EXT_G, [(V3o, I(0)), (V3o, I(1)), (V3o, I(2)), (V3x, I(0)), (V3x, I(2)),
                                 (V1o, I(0)), (V2u, I(1)), (VLo, I(0)), (VLo, I(1)), (VLo, I(6)),
                                 (VLx, I(1))])
VE_BODY = famb('body', EXT_B, [(V3o, I(0)), (V3o, I(1)), (V3o, I(2)), (V3x, I(1)), (V1o, I(0)),
                               (VLo, I(0)), (VLo, I(1)), (VLo, I(6)), (VLx, I(2)),
                               (R_V3, I(1)), (X_V3, I(1)), (V3o, R_I1), (V3o, X_I1),
                               (R_VL, R_I6)])
EXT_S = (('cell2', 0x03040000), ('mem', FAMB_MEM), ('regs', (2, 1, 0)), ('z', I(0x99)))
SVE_BODY = famb('body', EXT_S, [(V3o, I(0)), (V3o, I(1)), (V3o, I(2)), (V1o, I(0)), (V2u, I(0)),
                                (VLo, I(0)), (VLo, I(1)), (VLo, I(6)), (R_V3, I(1)), (R_VL, I(5)),
                                (V3o, R_I1), (R_VL, R_I6)])
# strings {STRG, a} -> {CDESC, pad << 27 | type << 24 | words}, the words
# (pimm.py string(); the descriptor's form PRINTED in kbnheap.kl1 as
# pimm.py cites): 16-bit x 4, 8-bit x 5 (pad 3), 32-bit x 2, 1-bit x 27 (pad 5)
S16, S8, S32, S1, SR = 0xe0400300, 0xe0400310, 0xe0400320, 0xe0400330, 0xe0400340
S16o, S16x, S8o, S32o, S1o = (ST.STRG, S16), (ST.STRGx, S16), (ST.STRG, S8), (ST.STRG, S32), (ST.STRG, S1)
FAMB_SMEM = ((S16, (ST.CDESC, 0x04000002)), (S16 + 1, (INT, 0x214e214f)), (S16 + 2, (INT, 0x21502151)),
             (S8, (ST.CDESC, 0x1b000002)), (S8 + 1, (INT, 0x41424344)), (S8 + 2, (INT, 0x45000000)),
             (S32, (ST.CDESC, 0x05000002)), (S32 + 1, (INT, 0x12345678)), (S32 + 2, (INT, 0x9abcdef0)),
             (S1, (ST.CDESC, 0x28000001)), (S1 + 1, (INT, 0xa5a5a5a0)),
             (SR, S16o), (SR + 1, S8o))
EXT_SG = (('mem', FAMB_SMEM), ('regs', (2, 1, 0)))
EXT_SB = (('cell2', 0x03000000), ('mem', FAMB_SMEM), ('regs', (2, 1, 0)))
STR_GUARD = famb('guard', EXT_SG, [(S16o, KEEP), (S16x, KEEP), (S8o, KEEP), (S32o, KEEP), (S1o, KEEP)])
STR_BODY = famb('body', EXT_SB, [(S16o, KEEP), (S8o, KEEP), (S32o, KEEP), (S1o, KEEP),
                                 ((ST.REF, SR), KEEP), ((ST.REF, SR + 1), KEEP)])
# put_vector_N[n] x for the sizes the boot's run did not take: A[x] (and its
# old value) as the base has it; both bases, x 2
PV = [('guard', KEEP, KEEP, (('regs', (2, 1, 0)),)), ('body', KEEP, KEEP, (('regs', (2, 1, 0)),))]
FAMB_CASES = {'vector_element': VE_GUARD, 'b_vector_element': VE_BODY,
              'string': STR_GUARD, 'b_string': STR_BODY,
              'put_vector_N[01]': PV, 'put_vector_N[02]': PV, 'put_vector_N[05]': PV,
              'put_vector_N[06]': PV}
# OBSERVED 2026-12-06: kind -> (cases, equal, distinct held words run)
FAMB_PIN = {
    'vector_element': (11, 9, 28),
    'b_vector_element': (14, 14, 47),
    'string': (5, 5, 10),
    'b_string': (6, 6, 21),
    'put_vector_N[01]': (2, 2, 3),
    'put_vector_N[02]': (2, 2, 3),
    'put_vector_N[05]': (2, 2, 10),
    'put_vector_N[06]': (2, 2, 10),
}
# FIRMWARE DIFFERS FROM THE CONTRACT (OBSERVED 2026-12-06): the guard
# vector_element on a vector held with its MRB on (VECT3x, the long VECTx)
# whose element is a pointer (a LISTo): the held 502e / 5012 / 5013 copy
# the element as it is, VPIM's s_GetVectElementPosReg ORs the vector's
# MRB into it (str_vector.psl.c 599, 641; ref/pimf/vector.py read_or).
FAMB_UNEQUAL = {('vector_element', 'guard', V3x, I(2), EXT_G),
                ('vector_element', 'guard', VLx, I(1), EXT_G)}


def _inj_forms_off(*kinds):
    def f():
        for k in kinds:
            SU.FORMS.pop(k, None)
    return f


def _inj_set_off(name, sub):
    def f():
        getattr(PU, name).difference_update(getattr(PU, sub))
    return f


def _inj_famb_cnd1_borrow():
    PU.CND1_MODE.update({u: 'borrow' for u in PU.FAMB_CND1_WORDS})


FAMB_INJECTIONS = {
    'synth_vect_form_off': _inj_forms_off('vector_element', 'b_vector_element'),
    'synth_bstr_form_off': _inj_forms_off('b_string'),
    'synth_famb_cnd1_off': _inj_set_off('CND1_WORDS', 'FAMB_CND1_WORDS'),
    'synth_famb_cnd1_borrow': _inj_famb_cnd1_borrow,
    'synth_famb_cancel_off': _inj_set_off('CANCEL_KEEP_MAR2_WORDS', 'FAMB_CANCEL_WORDS'),
    'synth_famb_adf3_off': _inj_set_off('ADF3_WORDS', 'FAMB_ADF3_WORDS'),
    'synth_famb_pull_off': _inj_set_off('PULL_WRBF_WORDS', 'FAMB_PULL_WORDS'),
    'synth_ttv_501a_off': lambda: PU.TAG_TO_VALUE_WORDS.discard(0x501a),
    'model_vect_r03_off': lambda: pimf.INJECTED.add('vect_r03_off'),
    'model_vect_no_mrb_or': lambda: pimf.INJECTED.add('vect_no_mrb_or'),
    'model_vect_no_mrb_on': lambda: pimf.INJECTED.add('vect_no_mrb_on'),
    'model_refx_no_mrb': lambda: pimf.INJECTED.add('refx_no_mrb'),
    'model_r03_pos_off': lambda: pimf.INJECTED.add('r03_pos_off'),
    'model_w4_second_byte': lambda: pimf.INJECTED.add('w4_second_byte'),
    'synth_pv56_form_off': _inj_forms_off('put_vector_5', 'put_vector_6'),
    'model_famb_put_vector_off': lambda: pimf.INJECTED.add('famb_put_vector_off'),
    'model_pv1_r1a': lambda: pimf.INJECTED.add('pv1_r1a'),
    'model_pv56_head8': lambda: pimf.INJECTED.add('pv56_head8'),
}
FAMB_INJECT = {     # OBSERVED 2026-12-06
    'synth_vect_form_off': (25, ['b_vector_element', 'vector_element']),
    'synth_bstr_form_off': (6, ['b_string']),
    'synth_famb_cnd1_off': (16, ['b_vector_element', 'vector_element']),
    'synth_famb_cnd1_borrow': (16, ['b_vector_element', 'vector_element']),
    'synth_famb_cancel_off': (3, ['b_string', 'b_vector_element']),
    'synth_famb_adf3_off': (2, ['b_vector_element']),
    'synth_famb_pull_off': (6, ['b_string']),
    'synth_ttv_501a_off': (25, ['b_vector_element', 'vector_element']),
    'model_vect_r03_off': (23, ['b_vector_element', 'vector_element']),
    'model_vect_no_mrb_or': (2, ['vector_element']),
    'model_vect_no_mrb_on': (3, ['b_vector_element']),
    'model_refx_no_mrb': (1, ['b_vector_element']),
    'model_r03_pos_off': (6, ['b_string']),
    'model_w4_second_byte': (20, ['b_string', 'b_vector_element']),
    'synth_pv56_form_off': (4, ['put_vector_N[05]', 'put_vector_N[06]']),
    'model_famb_put_vector_off': (8, ['put_vector_N[01]', 'put_vector_N[02]', 'put_vector_N[05]', 'put_vector_N[06]']),
    'model_pv1_r1a': (2, ['put_vector_N[01]']),
    'model_pv56_head8': (4, ['put_vector_N[05]', 'put_vector_N[06]']),
}

_SAVE = {}
SAVED_SETS = ('MULTIWAY_JR_WORDS', 'PRIOR_WORDS', 'ALF_OVF_WORDS', 'MCF_EM1_CONST_WORDS',
              'END_DROPS_MSTK_WORDS', 'SPECIAL_DST_WRBF_WORDS',
              'ADF3_WORDS', 'CANCEL_KEEP_MAR2_WORDS', 'PULL_WRBF_WORDS', 'TAG_TO_VALUE_WORDS')


def save():
    _SAVE['forms'] = dict(SU.FORMS)
    _SAVE['tested'] = SU.ODPF3_XY_TESTED
    _SAVE['j1'] = set(PU.J1_CNDF_WORDS)
    _SAVE['cndd'] = set(PU.JMPF8_FAMA_WORDS)
    _SAVE['gset'] = set(PU.GSET_SHIFT_WORDS)
    _SAVE['odpf2'] = set(SU.ODPF2_OTHER_TAGS)
    _SAVE['cnd1'] = set(PU.CND1_WORDS)
    _SAVE['cnd1_mode'] = dict(PU.CND1_MODE)
    _SAVE['mcf_sub'] = dict(PU.MCF_SUB_FLAGS)
    _SAVE['sets'] = {n: set(getattr(PU, n)) for n in SAVED_SETS}


def clear_injections():
    SU.FORMS.clear()
    SU.FORMS.update(_SAVE['forms'])
    SU.ODPF3_XY_TESTED = _SAVE['tested']
    PU.J1_CNDF_WORDS.clear()
    PU.J1_CNDF_WORDS.update(_SAVE['j1'])
    PU.JMPF8_FAMA_WORDS.clear()
    PU.JMPF8_FAMA_WORDS.update(_SAVE['cndd'])
    PU.JMPF8_FAMA_NOT[0] = False
    for name in ('gset', 'cnd1'):
        tgt = {'gset': PU.GSET_SHIFT_WORDS, 'cnd1': PU.CND1_WORDS}[name]
        tgt.clear()
        tgt.update(_SAVE[name])
    SU.ODPF2_OTHER_TAGS.clear()
    SU.ODPF2_OTHER_TAGS.update(_SAVE['odpf2'])
    PU.CND1_MODE.clear()
    PU.CND1_MODE.update(_SAVE['cnd1_mode'])
    PU.MCF_SUB_FLAGS.clear()
    PU.MCF_SUB_FLAGS.update(_SAVE['mcf_sub'])
    for n, v in _SAVE['sets'].items():
        getattr(PU, n).clear()
        getattr(PU, n).update(v)
    PU.PRIOR_MODE[0] = 'clz'
    PU.ALF_OVF_FALSE[0] = False
    pimf.INJECTED.clear()


CASES.update(FAMB_CASES)
if FAMB_PIN is not None:
    PIN.update(FAMB_PIN)
KNOWN_UNEQUAL |= FAMB_UNEQUAL
INJECTIONS.update(FAMB_INJECTIONS)
INJECT.update(FAMB_INJECT)


def all_cases():
    """{(kind, i): result} for every case"""
    out = {}
    for k in CASES:
        for i, case in enumerate(CASES[k]):
            out[(k, i)] = run_case(k, *case)[0]
    return out


def suite():
    t0 = time.time()
    good = True
    out = report(list(CASES), quiet=True)
    ok = PIN is not None and out == PIN
    good &= ok
    print('%-4s synth_check: %d kinds, %d SYNTHETIC cases, %d equal (MODEL-STARTED)%s'
          % ('ok' if ok else 'FAIL', len(out), sum(v[0] for v in out.values()),
             sum(v[1] for v in out.values()), '' if ok else '; got %s' % out))
    base = all_cases()
    bad = {(k,) + tuple(CASES[k][i]) for (k, i), r in base.items() if r != 'equal'}
    ok = bad == KNOWN_UNEQUAL
    good &= ok
    print('%-4s synth_check: the cases not equal are exactly KNOWN_UNEQUAL (%d, firmware differs'
          ' from the contract)%s' % ('ok' if ok else 'FAIL', len(KNOWN_UNEQUAL),
                                     '' if ok else '; got %s' % sorted(map(str, bad))))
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
        print('%-4s injection %-24s %d cases changed, kinds %s%s'
              % ('ok' if ok else 'FAIL', name, len(new), ' '.join(kinds) or 'none',
                 '' if ok else ' (pinned %s)' % (INJECT.get(name),)))
    print('synth_check suite: %s (%.1f s)' % ('PASS' if good else 'FAIL', time.time() - t0))
    return 0 if good else 1


def main(argv):
    save()
    if '--suite' in argv:
        return suite()
    verbose = '-v' in argv
    args = [a for a in argv[1:] if not a.startswith('-')]
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        args.remove(name)
        INJECTIONS[name]()
    kinds = args or list(CASES)
    t0 = time.time()
    out = report(kinds, verbose)
    print('synth_check: %d kinds, %d SYNTHETIC cases, %d equal (%.1f s)'
          % (len(out), sum(v[0] for v in out.values()), sum(v[1] for v in out.values()),
             time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
