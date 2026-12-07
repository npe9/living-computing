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

FAMILY (B), SECOND MILESTONE (2026-12-06): string_element, b_string_element
(FAMB2_*) and set_string_element (FAMB3_*, apply_famb3()); ref/pu/readme/
family_b.md "second milestone".  Its word readings are applied by
apply_famb2() in main() only: pu.py, the pinned
runs and the lockstep sweep do not see them (plan F5 moves them).

FAMILY (B), THIRD MILESTONE (2026-12-06): new_string (FAMB4_*: 1f0d decoded
as rassy's base(goto(jr), 1E30), jr from 1f0c), set_string_element's copy
of an MRB-on string (5076's jr), 509a's YR discriminated by the copy, and
vector / b_vector (FAMB5_*: the 'x_tdar0' form, a wrapper round
setup.setup; FINDING: b_vector passes an MRB-on vector through, VPIM
copies it); ref/pu/readme/family_b.md "third milestone".

FAMILY (A), LEFTOVERS (2026-12-06): the bodies' exception arms (compared
at 1927, the first word of the exception routine 1924 that these
pre-states cannot carry: 'exc-equal', W10's code against VPIM's class)
and the bodies' y as a REFx (FAMA3_*, apply_fama3()); ref/pu/readme/
family_a.md "leftovers".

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
    'b_shift_left': (15, 9, 43, 6),
    'b_shift_right': (15, 9, 43, 6),
    'b_add': (18, 11, 38, 4),
    'b_subtract': (16, 11, 38, 3),
    'b_and': (14, 10, 37, 4),
    'b_or': (14, 10, 37, 4),
    'b_exclusive_or': (14, 10, 37, 4),
    'multiply': (28, 26, 58),
    'divide': (27, 27, 59),
    'modulo': (27, 27, 56),
    'b_multiply': (26, 20, 93, 2),
    'b_divide': (29, 23, 95, 6),
    'b_modulo': (29, 23, 92, 6),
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
        if hasattr(e, 'cls'):       # arith.BodyException (F3 family (A) leftovers)
            return exc_compare(post, p, pc, stop, words, e)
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
    """{kind: (cases, equal, held words)}, plus the exc-equal count as a
    fourth field for a kind that has exception cases (F3 family (A)
    leftovers)"""
    out = {}
    for k in kinds:
        n, eq, nw, res = run_kind(k, verbose and not quiet)
        exc = sum(1 for r in res if r[3].startswith('exc-'))
        exq = sum(1 for r in res if r[3] == 'exc-equal')
        out[k] = (n, eq, nw) if not exc else (n, eq, nw, exq)
        if not quiet:
            print('%-14s %2d SYNTHETIC cases, %2d equal, %3d held words%s'
                  % (k, n, eq, nw, '' if not exc else ', %d exception cases, %d exc-equal' % (exc, exq)))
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
    'synth_body_form_y': (36, ['b_and', 'b_exclusive_or', 'b_or']),
    'synth_xy_tested_x': (9, ['add', 'divide', 'modulo', 'multiply', 'not_equal', 'not_less_than', 'shift_left', 'shift_right', 'subtract']),
    'synth_j1_29b9_off': (15, ['b_and', 'b_exclusive_or', 'b_or', 'b_shift_left', 'b_shift_right']),
    'synth_j1_2933_off': (6, ['b_add', 'b_subtract']),
    'synth_j1_29bc_off': (2, ['b_shift_right']),
    'synth_jmpf8_not': (36, ['and', 'exclusive_or', 'new_string', 'or', 'shift_left', 'shift_right']),
    'synth_jmpf8_off': (41, ['and', 'exclusive_or', 'new_string', 'or', 'shift_left', 'shift_right']),
    'synth_shl_3af2_off': (8, ['shift_left']),
    'synth_cnd1_off': (37, ['b_shift_left', 'b_shift_right', 'shift_left', 'shift_right']),
    'synth_cnd1_borrow': (33, ['b_shift_left', 'b_shift_right', 'shift_left', 'shift_right']),
    'synth_odpf2_refx_off': (18, ['b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract']),
    'model_guard_deref_frees': (54, ['add', 'and', 'divide', 'equal', 'exclusive_or', 'less_than', 'modulo', 'multiply', 'not_equal', 'not_less_than', 'or', 'shift_left', 'shift_right', 'subtract']),
    'model_y_free_own_tag': (12, ['add_extended', 'b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract', 'subtract_extended']),
    'model_y_no_r03': (23, ['add_extended', 'b_add', 'b_and', 'b_exclusive_or', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract', 'subtract_extended']),
    'synth_exsw00_off': (153, ['b_divide', 'b_modulo', 'b_multiply', 'divide', 'modulo', 'multiply']),
    'synth_exsw00_reversed': (23, ['b_divide', 'b_modulo', 'divide', 'modulo', 'multiply']),
    'synth_mul_jr_off': (34, ['b_multiply', 'multiply']),
    'synth_mul_shl_off': (46, ['b_multiply', 'multiply']),
    'synth_mul_cnd1_off': (46, ['b_multiply', 'multiply']),
    'synth_mul_cnd1_borrow': (25, ['b_multiply', 'multiply']),
    'synth_prior_plus1': (48, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_prior_index': (48, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_prior_off': (60, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_alf_ovf_off': (84, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_alf_ovf_false': (8, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_div_const_off': (76, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_j1_252e_off': (66, ['b_divide', 'b_modulo', 'divide', 'modulo']),
    'synth_end_mstk_off': (8, ['divide', 'modulo']),
    'synth_muldiv_form_y': (63, ['b_divide', 'b_modulo', 'b_multiply']),
    'model_mul_lc_off': (31, ['b_multiply', 'multiply']),
    'model_div_lc_off': (56, ['b_divide', 'b_modulo', 'divide', 'modulo']),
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
FAMB_INJECT = {     # OBSERVED 2026-12-06 (re-measured with the second milestone's cases:
                   # cancel, adf3, refx_no_mrb, r03_pos, w4_second_byte also change
                   # b_string_element's, the shared 0d87 / 0d88)
    'synth_vect_form_off': (25, ['b_vector_element', 'vector_element']),
    'synth_bstr_form_off': (6, ['b_string']),
    'synth_famb_cnd1_off': (16, ['b_vector_element', 'vector_element']),
    'synth_famb_cnd1_borrow': (16, ['b_vector_element', 'vector_element']),
    'synth_famb_cancel_off': (6, ['b_string', 'b_string_element', 'b_vector', 'b_vector_element', 'set_string_element']),
    'synth_famb_adf3_off': (30, ['add_extended', 'b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_string_element', 'b_subtract', 'b_vector', 'b_vector_element', 'new_string', 'set_string_element', 'subtract_extended']),
    'synth_famb_pull_off': (6, ['b_string']),
    'synth_ttv_501a_off': (25, ['b_vector_element', 'vector_element']),
    'model_vect_r03_off': (23, ['b_vector_element', 'vector_element']),
    'model_vect_no_mrb_or': (2, ['vector_element']),
    'model_vect_no_mrb_on': (3, ['b_vector_element']),
    'model_refx_no_mrb': (3, ['b_string_element', 'b_vector_element', 'set_string_element']),
    'model_r03_pos_off': (41, ['b_string', 'b_string_element', 'b_vector', 'set_string_element']),
    'model_w4_second_byte': (61, ['b_string', 'b_string_element', 'b_vector_element', 'set_string_element']),
    'synth_pv56_form_off': (4, ['put_vector_N[05]', 'put_vector_N[06]']),
    'model_famb_put_vector_off': (8, ['put_vector_N[01]', 'put_vector_N[02]', 'put_vector_N[05]', 'put_vector_N[06]']),
    'model_pv1_r1a': (2, ['put_vector_N[01]']),
    'model_pv56_head8': (4, ['put_vector_N[05]', 'put_vector_N[06]']),
}

# -- F3 family (B), second milestone (2026-12-06): string_element (guard,
# 5058) and b_string_element (body, 505c), both through the subroutine
# 5098-50c1.  ref/pu/readme/family_b.md "second milestone".  The word
# readings below are SYNTHETIC and live HERE, not in pu.py: apply_famb2()
# adds them to pu.py's sets for this harness's runs only (main(), before
# save()), so no pinned run and no lockstep sweep word moves; moving them
# into pu.py (and PimKl1Pu.bsv) is plan F5's batched catch-up.  Each
# INFERENCE unless marked, word-scoped, each with an injection.
#  - 509a S2 select d, WRBF set = the immediate EM3 (S2_IMM_WRBF_WORDS;
#    HELD-SOURCE: rassy's sc2f/8 arm d prints hex(EM3), as 4c5f): YR := 1.
#    Every path overwrites YR before reading it (50a0 / 50b0 / 50b6 YR :=
#    the pad; the 32-bit path reads no YR): value NOT discriminated.
#  - 509b DSTF e, EM1 10 = jr := the previous word's ALU result (509a's
#    'MDR2 and 7', the descriptor's type: SPECIAL_DST_WORDS, as 0f21 and
#    1da2's SPECIAL_DST_PREV_ALU) and 509c rassy's base(goto(jr)) = 50a8 |
#    jr & f (MULTIWAY_JR_WORDS, as 1da3): type 0 (1-bit) 50a8, 3 (8-bit)
#    50ab, 4 (16-bit) 50ac, 5 (32-bit) 50ad; 1, 2, 6, 7 -> 6c21 (the trap).
#  - 50bb (the bound, MAR2 - XR: the index against the length, called for
#    1-, 8- and 16-bit) and 50ad (the 32-bit one, the same subtract)
#    CNDF 1 = carry (CND1_WORDS, as 5020 / 502c): COND = index >= length
#    unsigned (a negative index is outside).
#  - two JMPF 1 returns' own CNDF forms COND (J1_CNDF_WORDS, as 297a), the
#    COND 5059's 'end if not COND' tests (false: the end, success; true:
#    the guard's fail 505a / 505b, or the body's 505f branch to the
#    exception 50c2): 509e (XR := 2, the index not an integer) CNDF 2 on no
#    ALU = zero (cnd_noalu 'zero'): true; 50ba (the 16-bit even element,
#    the top half) CNDF 3 = the element's sign: false.  The other exits'
#    CNDF are NOT decided and not needed: 509d (XR := 1, not a string) and
#    50b5 (XR := 9, out of range) find COND true already (5098's CNDF d,
#    50bb's carry), 50b4 / 50a4 (8-bit, 1-bit) find it false (50bb's).
#  - 50be SC1F e EM1 13 with no destination = a read of 'mstk' (rassy's
#    special-register name, HELD-SOURCE) that pops the micro return stack
#    (pu.MSTK_READ_POP_WORDS): the out-of-range exit from 50bb's level (a
#    call from 50a1 / 50b1 / 50b7) drops that frame, so 50b5's return goes
#    to 5059, not into the element read.
#  - shift_left at 50a8 (XR := words << 5, the 1-bit length), 50ab (<< 2,
#    the 8-bit one), 50b2 (YR := index << 3, the byte's bit offset), 50b3
#    (XR := the word << YR), 50a3 (MDR2 := the word << (index & 1f))
#    (GSET_SHIFT_WORDS, rassy's 'shift_left', as 3af2); at 50b3 the
#    amount's low five bits (pu.SHIFT_LOW5_WORDS): 50b2 does not mask the
#    index, so the 8-bit element 4 (offset 32) is read only so; 50a2's
#    'and 1f' before 50a3 is counter-evidence (a mask a 5-bit shifter would
#    not need), kept.
#  - 5060 (b_string_element's last data word: MDR1 := W11, R04 := R04 +
#    1, SC2F 3 with WRBF set) pulls the second cell into IR (PULL_WRBF_WORDS,
#    as 3ae9 / 500b), so 5061's opd8 is w4; without it A[the first cell's
#    op field] (A0d) is written.
#  - 0db0, 0d87's REFx row for a string (the same word as 0dab, the short
#    vector's): ADF 3 = (mdr1, mar1) := the value reached, em2_30 its MRB
#    on (ADF3_WORDS, rassy's pair, HELD-SOURCE name, as 0dab).
#  - FORMS string_element = vector_element's (nano-code DFF 2, EMO2 14 /
#    14: ACF 0, ODPF 0, OS1F 0, ODSF 0): no set-up, 5058 loads MAR1 :=
#    A[x], MDR2 := A[y] itself; b_string_element = b_vector_element's (DFF
#    3): no set-up, 505c / 505d call 0d87 / 0d88.
FAMB2_S2_IMM_WORDS = {0x509a}
FAMB2_JR_WORDS = {0x509b}
FAMB2_MULTIWAY_WORDS = {0x509c}
FAMB2_CND1_WORDS = {0x50bb, 0x50ad}
FAMB2_J1_WORDS = {0x509e, 0x50ba}
FAMB2_MSTK_POP_WORDS = {0x50be}
FAMB2_SHIFT_WORDS = {0x50a8, 0x50ab, 0x50b2, 0x50b3, 0x50a3}
FAMB2_LOW5_WORDS = {0x50b3}
FAMB2_PULL_WORDS = {0x5060}
FAMB2_ADF3_WORDS = {0x0db0}
FAMB2_FORMS = {'string_element': (None, None), 'b_string_element': (None, None)}


# tag_to_value at 501a (the short vector's size, first milestone: presence
# only): a WRONG VALUE there, an injection only (TTV_501A_MODE): 'plus2'
# (the tag + 2: n + 1) and 'value' (the word's value field, not its tag).
# 6-bit vs 8-bit (a[0] & 3f vs & ff) stays NOT told apart: every vector
# tag is under 40; and the MRB bit is dropped by 501b's 'and f' / '>> 1'.
TTV_501A_MODE = [None]
_ALF2 = PU.PU._alf2


def _alf2_501a(self, upc, x, a, b, tag_a):
    r = _ALF2(self, upc, x, a, b, tag_a)
    if upc != 0x501a or TTV_501A_MODE[0] is None:
        return r
    v = r[1] + 2 if TTV_501A_MODE[0] == 'plus2' else a[1] & ST.M32
    self.alu_seen = (a, b, v)
    return (r[0], v)


def apply_famb2():
    PU.PU._alf2 = _alf2_501a
    PU.S2_IMM_WRBF_WORDS.update(FAMB2_S2_IMM_WORDS)
    PU.SPECIAL_DST_WORDS.update(FAMB2_JR_WORDS)
    PU.MULTIWAY_JR_WORDS.update(FAMB2_MULTIWAY_WORDS)
    PU.CND1_WORDS.update(FAMB2_CND1_WORDS)
    PU.J1_CNDF_WORDS.update(FAMB2_J1_WORDS)
    PU.MSTK_READ_POP_WORDS.update(FAMB2_MSTK_POP_WORDS)
    PU.GSET_SHIFT_WORDS.update(FAMB2_SHIFT_WORDS)
    PU.SHIFT_LOW5_WORDS.update(FAMB2_LOW5_WORDS)
    PU.PULL_WRBF_WORDS.update(FAMB2_PULL_WORDS)
    PU.ADF3_WORDS.update(FAMB2_ADF3_WORDS)
    SU.FORMS.update(FAMB2_FORMS)
    apply_famb3()
    apply_famb4()
    apply_famb5()
    apply_famb6()


# a 1-bit string of 40 (two words, pad 24): the index past 32
S1L = 0xe0400350
S1Lo = (ST.STRG, S1L)
FAMB2_SMEM = FAMB_SMEM + ((S1L, (ST.CDESC, 0xc0000002)), (S1L + 1, (INT, 0xa5a5a5a5)),
                          (S1L + 2, (INT, 0x3c000000)))
EXT_SEG = (('mem', FAMB2_SMEM), ('regs', (2, 1, 0)))
EXT_SEB = (('cell2', 0x03000000), ('mem', FAMB_MEM + FAMB2_SMEM), ('regs', (2, 1, 0)))
SE_GUARD = famb('guard', EXT_SEG, [(S16o, I(0)), (S16o, I(1)), (S16o, I(2)), (S16o, I(3)),
                                   (S16o, I(4)), (S16o, I(-1)), (S16x, I(1)),
                                   (S8o, I(0)), (S8o, I(3)), (S8o, I(4)), (S8o, I(5)),
                                   (S32o, I(0)), (S32o, I(1)), (S32o, I(2)),
                                   (S1o, I(0)), (S1o, I(1)), (S1o, I(26)), (S1o, I(27)),
                                   (S1Lo, I(31)), (S1Lo, I(32)), (S1Lo, I(34)), (S1Lo, I(39)),
                                   (S1Lo, I(40)), (I(5), I(1)), (S16o, AT)])
SE_BODY = famb('body', EXT_SEB, [(S16o, I(0)), (S16o, I(1)), (S16o, I(3)), (S8o, I(0)),
                                 (S8o, I(4)), (S32o, I(1)), (S1o, I(26)), (S1Lo, I(34)),
                                 (S16x, I(1)), ((ST.REF, SR), I(1)), ((ST.REFx, SR), I(2)),
                                 (S8o, R_I1), (S8o, X_I1)])
FAMB2_CASES = {'string_element': SE_GUARD, 'b_string_element': SE_BODY}
# OBSERVED 2026-12-06: kind -> (cases, equal, distinct held words run)
FAMB2_PIN = {'string_element': (25, 25, 38), 'b_string_element': (13, 13, 49)}
FAMB2_UNEQUAL = set()


def _inj_famb2_off(name, sub):
    def f():
        getattr(PU, name).difference_update(sub)
    return f


def _inj_famb2_jr_same():
    PU.SPECIAL_DST_SAME_WORDS.update(FAMB2_JR_WORDS)


FAMB2_INJECTIONS = {
    'synth_se_form_off': _inj_forms_off('string_element', 'b_string_element'),
    'synth_se_s2imm_off': _inj_famb2_off('S2_IMM_WRBF_WORDS', FAMB2_S2_IMM_WORDS),
    'synth_se_jr_off': _inj_famb2_off('SPECIAL_DST_WORDS', FAMB2_JR_WORDS),
    'synth_se_jr_same_alu': _inj_famb2_jr_same,
    'synth_se_multiway_off': _inj_famb2_off('MULTIWAY_JR_WORDS', FAMB2_MULTIWAY_WORDS),
    'synth_se_cnd1_off': _inj_famb2_off('CND1_WORDS', FAMB2_CND1_WORDS),
    'synth_se_cnd1_borrow': lambda: PU.CND1_MODE.update({u: 'borrow' for u in FAMB2_CND1_WORDS}),
    'synth_se_j1_509e_off': _inj_famb2_off('J1_CNDF_WORDS', {0x509e}),
    'synth_se_j1_50ba_off': _inj_famb2_off('J1_CNDF_WORDS', {0x50ba}),
    'synth_se_mstk_pop_off': _inj_famb2_off('MSTK_READ_POP_WORDS', FAMB2_MSTK_POP_WORDS),
    'synth_se_shl_off': _inj_famb2_off('GSET_SHIFT_WORDS', FAMB2_SHIFT_WORDS),
    'synth_se_low5_off': _inj_famb2_off('SHIFT_LOW5_WORDS', FAMB2_LOW5_WORDS),
    'synth_se_pull_off': _inj_famb2_off('PULL_WRBF_WORDS', FAMB2_PULL_WORDS),
    'synth_se_adf3_off': _inj_famb2_off('ADF3_WORDS', FAMB2_ADF3_WORDS),
    'synth_ttv_501a_plus2': lambda: TTV_501A_MODE.__setitem__(0, 'plus2'),
    'synth_ttv_501a_value': lambda: TTV_501A_MODE.__setitem__(0, 'value'),
    'model_str_elem_low_first': lambda: pimf.INJECTED.add('str_elem_low_first'),
}
FAMB2_INJECT = {    # OBSERVED 2026-12-06
    'synth_se_form_off': (38, ['b_string_element', 'string_element']),
    'synth_se_s2imm_off': (8, ['set_string_element']),  # third milestone: the copy's 509c W1c := words + YR
                                                        # (0 before: YR overwritten on the other paths)
    'synth_se_jr_off': (64, ['b_string_element', 'set_string_element', 'string_element']),
    'synth_se_jr_same_alu': (64, ['b_string_element', 'set_string_element', 'string_element']),
    'synth_se_multiway_off': (64, ['b_string_element', 'set_string_element', 'string_element']),
    'synth_se_cnd1_off': (64, ['b_string_element', 'set_string_element', 'string_element']),
    'synth_se_cnd1_borrow': (64, ['b_string_element', 'set_string_element', 'string_element']),
    'synth_se_j1_509e_off': (1, ['string_element']),
    'synth_se_j1_50ba_off': (5, ['b_string_element', 'set_string_element', 'string_element']),
    'synth_se_mstk_pop_off': (2, ['string_element']),
    'synth_se_shl_off': (33, ['b_string_element', 'set_string_element', 'string_element']),
    'synth_se_low5_off': (2, ['b_string_element', 'string_element']),
    'synth_se_pull_off': (13, ['b_string_element']),
    'synth_se_adf3_off': (2, ['b_string_element', 'set_string_element']),
    'synth_ttv_501a_plus2': (15, ['b_vector_element', 'vector_element']),
    'synth_ttv_501a_value': (16, ['b_vector_element', 'vector_element']),
    'model_str_elem_low_first': (21, ['b_string_element', 'string_element']),
}

# -- the same milestone: set_string_element (body, 5062).  It dereferences
# x, y, z (0d87 / 0d88 / 0d89), calls 5098 (string_element's subroutine:
# the old element read, the type's jr at 509b), and writes the element
# into the word in place (an MRB-off string); an MRB-on string goes to the
# copy (5068 -> 506c call 1ee7, the allocation: STOP 1f0d, not run).  The
# readings (SYNTHETIC, INFERENCE unless marked, word-scoped):
#  - 5069 rassy's base(goto(jr)) = 5078 | jr (MULTIWAY_JR_WORDS, as 509c),
#    jr still 509b's (the type): 5078 1-bit, 507b 8-bit, 507c 16-bit,
#    507d 32-bit; 5079 / 507a / 507e / 507f -> 6c21.
#  - shift_left at 5082 (XR := the element << 16, the high half), 5092
#    (MDR2 := 1 << ~index, the bit to set), 5096 (MDR1 << 1, the rotated
#    word's top bit out) (GSET_SHIFT_WORDS, rassy's name HELD-SOURCE); at
#    5092 the amount's low five bits (pu.SHIFT_LOW5_WORDS, as 50b3: the
#    amount is ~index, unmasked).
#  - 508e / 5094 ALU 7, rassy's 'sub_with_one' (HELD-SOURCE name) = a - b
#    - 1 (pu.SUB_WITH_ONE_WORDS): YR / MDR2 := 0 - index - 1 = ~index,
#    the bit's distance from the bottom, 31 - index mod 32.
#  - 5096's ALU constant is EM1 (1) although SC2F 8's S2 immediate takes
#    EM1 too (pu.ALU_CONST_EM1_SHARED_WORDS, one field feeding both, as
#    MCF_EM1_CONST_WORDS): the clear of a 1-bit element is rotate left by
#    the index (5095), shift left 1 (5096), rotate left by ~index (5097).
#  - FORMS set_string_element = string_element's nano-code (DFF 2, EMO2
#    14, ACF 0, ODPF 0, OS1F 0, ODSF 0): no set-up; 5062-5064 call 0d87 /
#    0d88 / 0d89 before anything reads the S stage's registers.
FAMB3_MULTIWAY_WORDS = {0x5069}
FAMB3_SHIFT_WORDS = {0x5082, 0x5092, 0x5096}
FAMB3_LOW5_WORDS = {0x5092}
FAMB3_SUB1_WORDS = {0x508e, 0x5094}
FAMB3_CONST_WORDS = {0x5096}
FAMB3_FORMS = {'set_string_element': (None, None)}


# A WRONG VALUE for sub_with_one (injection only, SUB1_AS_SUB): read as
# a - b (no -1) at FAMB3_SUB1_WORDS; the 'off' injection only STOPs.
SUB1_AS_SUB = [False]
_ALU_VALUES = PU.PU._alu_values


def _alu_values_sub1(self, upc, x, a, b, tag_a):
    r = _ALU_VALUES(self, upc, x, a, b, tag_a)
    if not SUB1_AS_SUB[0] or upc not in FAMB3_SUB1_WORDS or not isinstance(r, tuple):
        return r
    return (r[0], (r[1] + 1) & ST.M32)


def apply_famb3():
    PU.PU._alu_values = _alu_values_sub1
    PU.MULTIWAY_JR_WORDS.update(FAMB3_MULTIWAY_WORDS)
    PU.GSET_SHIFT_WORDS.update(FAMB3_SHIFT_WORDS)
    PU.SHIFT_LOW5_WORDS.update(FAMB3_LOW5_WORDS)
    PU.SUB_WITH_ONE_WORDS.update(FAMB3_SUB1_WORDS)
    PU.ALU_CONST_EM1_SHARED_WORDS.update(FAMB3_CONST_WORDS)
    SU.FORMS.update(FAMB3_FORMS)


EXT_SSE = (('cell2', 0x03000000), ('mem', FAMB_MEM + FAMB2_SMEM), ('regs', (2, 1, 0)))


def sse(s, i, e):
    return ('body', s, i, EXT_SSE + (('z', e),))


SSE_BODY = [sse(S16o, I(0), I(0x41)), sse(S16o, I(1), I(0x41)), sse(S16o, I(3), I(0xffff)),
            sse(S8o, I(1), I(0x7e)), sse(S8o, I(3), I(0x7e)), sse(S8o, I(4), I(0x7e)),
            sse(S32o, I(0), I(0x41)), sse(S32o, I(1), I(-1)),
            sse(S1o, I(1), I(1)), sse(S1o, I(0), I(0)), sse(S1o, I(26), I(0)), sse(S1o, I(2), I(1)),
            sse(S1Lo, I(32), I(1)), sse(S1Lo, I(34), I(0)), sse(S1Lo, I(39), I(1)),
            sse((ST.REF, SR), I(1), I(0x41)), sse(S16o, R_I1, I(0x41)), sse(S16o, X_I1, I(0x41)),
            sse(S16o, I(1), R_I1), sse(S16o, I(1), X_I1)]
FAMB3_CASES = {'set_string_element': SSE_BODY}
FAMB3_PIN = {'set_string_element': (28, 28, 107)}    # OBSERVED 2026-12-06; (20, 20, 76)
                                                    # before the third milestone's 8 copy cases
FAMB3_INJECTIONS = {
    'synth_sse_form_off': _inj_forms_off('set_string_element'),
    'synth_sse_multiway_off': _inj_famb2_off('MULTIWAY_JR_WORDS', FAMB3_MULTIWAY_WORDS),
    'synth_sse_shl_off': _inj_famb2_off('GSET_SHIFT_WORDS', FAMB3_SHIFT_WORDS),
    'synth_sse_low5_off': _inj_famb2_off('SHIFT_LOW5_WORDS', FAMB3_LOW5_WORDS),
    'synth_sse_sub1_off': _inj_famb2_off('SUB_WITH_ONE_WORDS', FAMB3_SUB1_WORDS),
    'synth_sse_const_off': _inj_famb2_off('ALU_CONST_EM1_SHARED_WORDS', FAMB3_CONST_WORDS),
    'synth_sse_sub1_as_sub': lambda: SUB1_AS_SUB.__setitem__(0, True),
    'model_set_str_low_first': lambda: pimf.INJECTED.add('set_str_low_first'),
}
FAMB3_INJECT = {    # OBSERVED 2026-12-06
    'synth_sse_form_off': (28, ['set_string_element']),
    'synth_sse_multiway_off': (28, ['set_string_element']),
    'synth_sse_shl_off': (21, ['set_string_element']),
    'synth_sse_low5_off': (2, ['set_string_element']),
    'synth_sse_sub1_off': (10, ['set_string_element']),
    'synth_sse_const_off': (5, ['set_string_element']),
    'synth_sse_sub1_as_sub': (10, ['set_string_element']),
    'model_set_str_low_first': (25, ['set_string_element']),
}

# -- F3 family (B), third milestone (2026-12-06): new_string (body, 1e8a).
# ref/pu/readme/family_b.md "third milestone".  1e8a / 1e8b call 0d87 /
# 0d88 (x Length, y ElementSize, into W11 / W12); 1e8c-1e94 test the tags
# and the size; 1e95-1ea2 form the descriptor's top bits and the word
# count and check it against the limit cell (10 : 2a) (value OURS); 1ea3
# calls 1ee8, the allocation shared with new_vector (u3e's ninth step),
# with MDR1 = words + 1 cells; 1ea4 calls 1f0e, the zero fill; 1ea5-1ea7
# write the descriptor and A[z] := {STRGo, it}.  A one-cell record (Length
# 0) goes 1e96 -> 1ea8 -> 3326 (R19) with no fill.  The readings
# (SYNTHETIC, INFERENCE unless marked, word-scoped, each with an injection):
#  - 1f0d, the brief's blocker, DECODED: rassy's special_jump/8 (@30ec, the
#    JMPF 1 kind keyed on EM3) key d (@31a1) prints 'base' with the pool
#    constant 'goto jr' (its pmi 49 operand resolved to that slot) and the
#    long address: base(goto(jr), 1E30) (HELD-SOURCE).  1f0d is one of the
#    70 image-2 JMPF 1 words with EM3 = d (ref/pu/readme/rassy.md's count
#    of base(goto(jr), N)), with 1da3, 509c, 5069 already so read.  The
#    jump register is written by 1f0c: DSTF e, EM1 10, WRBF clear = 'jr'
#    (rassy special_registers/3, HELD-SOURCE name, as 509b), taking the
#    previous word's ALU result (SPECIAL_DST_PREV_ALU, INFERENCE): 1f0b's
#    MAR1 := MDR1 + 0, the record's cell count.  So 1f0d = 1e30 | n
#    (MULTIWAY_JR_WORDS, INFERENCE as 1da3): 1e31 R19 (1 cell), 1e32 R1a
#    (2), 1e33-1e37 the sized allocators 3 .. 7 (1e30 {VECT0o, 0}: 0 cells).
#  - The endless fill loop the second milestone saw was NOT 1f0d: with the
#    goto jr read it still looped, because 1f0f's own CNDF 3 (the sign of
#    n - 4) formed no COND, so 1f10's branch to the short tail was not
#    taken and 1f11 set lc := n - 4 = -1.  1f0f and 1f15 are JMPF 1
#    conditional returns whose CNDF forms COND (J1_CNDF_WORDS, as 297a /
#    509e: a return has no target nibble for the CNDF to select):
#    1f0f CNDF 3 = sign (n < 4: the tail 1f15-1f17), 1f15 CNDF 6 = lc_one
#    (lc before the word, RULES['lc_ops'] 'old'), which 1f16's 'return ?'
#    tests: without it a two-cell record gets a third zero, written into
#    the next free record's first cell.
#  - 1e8d JMPF 8 = 'goto if cond' on 1e8c's CNDF 8 (Length's tag INTo),
#    as JMPF8_FAMA_WORDS (rassy arm 8, kind HELD-SOURCE; timing 'prev').
#  - 1ea0 shift_left (GSET_SHIFT_WORDS, rassy's name HELD-SOURCE): the pad
#    into the descriptor's top bits.  1ea1 CNDF 1 = carry (CND1_WORDS, as
#    5020): the word count against the limit (10 : 2a), whose value is
#    OURS: the boundary NOT discriminated.
#  - FORMS new_string = (None, None): no set-up, 1e8a / 1e8b call 0d87 /
#    0d88 first (as b_string_element).
FAMB4_JMPF8_WORDS = {0x1e8d}
FAMB4_SHIFT_WORDS = {0x1ea0}
FAMB4_CND1_WORDS = {0x1ea1}
FAMB4_JR_WORDS = {0x1f0c}
FAMB4_MULTIWAY_WORDS = {0x1f0d}
FAMB4_J1_WORDS = {0x1f0f, 0x1f15}
FAMB4_FORMS = {'new_string': (None, None)}
NS_JR_PLUS1 = [False]       # injection: jr one more at 1f0c (a wrong value)
SE_YR_PLUS1 = [False]       # injection: 509a's YR one more (a wrong value)
_COMMIT = PU.PU.commit


def _commit_ns(self, c):
    if SE_YR_PLUS1[0] and c['micro_pc'] == 0x509a and isinstance(c['wr'].get('YR'), tuple):
        y = c['wr']['YR']
        c['wr']['YR'] = (y[0], y[1] + 1)
    if NS_JR_PLUS1[0] and c['micro_pc'] == 0x1f0c:
        c['sregw'] = [(n, (v[0], v[1] + 1) if n == 'jr' and isinstance(v, tuple) else v)
                      for n, v in c['sregw']]
    return _COMMIT(self, c)


def apply_famb4():
    PU.PU.commit = _commit_ns
    PU.JMPF8_FAMA_WORDS.update(FAMB4_JMPF8_WORDS)
    PU.GSET_SHIFT_WORDS.update(FAMB4_SHIFT_WORDS)
    PU.CND1_WORDS.update(FAMB4_CND1_WORDS)
    PU.SPECIAL_DST_WORDS.update(FAMB4_JR_WORDS)
    PU.MULTIWAY_JR_WORDS.update(FAMB4_MULTIWAY_WORDS)
    PU.J1_CNDF_WORDS.update(FAMB4_J1_WORDS)
    PU.SPECIAL_DST_WORDS.update(FAMB4_SSE_JR_WORDS)
    SU.FORMS.update(FAMB4_FORMS)


EXT_NS = (('mem', FAMB_MEM), ('regs', (2, 1, 0)))
# cells = words + 1: 1 (Length 0), 2, 3, 4 (1f11's lc 0), 5, 6, 7; each
# element size; Length and ElementSize through a REFo and a REFx
NS_BODY = famb('body', EXT_NS, [(I(0), I(8)), (I(0), I(1)),
                                (I(1), I(32)), (I(4), I(8)), (I(2), I(16)), (I(32), I(1)),
                                (I(3), I(16)), (I(2), I(32)), (I(33), I(1)), (I(5), I(8)),
                                (I(3), I(32)), (I(9), I(8)),
                                (I(4), I(32)), (I(7), I(16)),
                                (I(5), I(32)), (I(20), I(8)),
                                (I(6), I(32)), (I(12), I(16)), (I(192), I(1)),
                                (R_I6, I(32)), (R_I1, I(16)), (X_I1, I(8)), (I(40), X_I1)])
FAMB4_CASES = {'new_string': NS_BODY}
FAMB4_PIN = {'new_string': (23, 23, 82)}      # OBSERVED 2026-12-06
FAMB4_INJECTIONS = {
    'synth_ns_form_off': _inj_forms_off('new_string'),
    'synth_ns_jmpf8_off': _inj_famb2_off('JMPF8_FAMA_WORDS', FAMB4_JMPF8_WORDS),
    'synth_ns_shl_off': _inj_famb2_off('GSET_SHIFT_WORDS', FAMB4_SHIFT_WORDS),
    'synth_ns_cnd1_off': _inj_famb2_off('CND1_WORDS', FAMB4_CND1_WORDS),
    'synth_ns_cnd1_borrow': lambda: PU.CND1_MODE.update({u: 'borrow' for u in FAMB4_CND1_WORDS}),
    'synth_ns_jr_off': _inj_famb2_off('SPECIAL_DST_WORDS', FAMB4_JR_WORDS),
    'synth_ns_jr_same_alu': lambda: PU.SPECIAL_DST_SAME_WORDS.update(FAMB4_JR_WORDS),
    'synth_ns_jr_plus1': lambda: NS_JR_PLUS1.__setitem__(0, True),
    'synth_ns_multiway_off': _inj_famb2_off('MULTIWAY_JR_WORDS', FAMB4_MULTIWAY_WORDS),
    'synth_ns_j1_1f0f_off': _inj_famb2_off('J1_CNDF_WORDS', {0x1f0f}),
    'synth_ns_j1_1f15_off': _inj_famb2_off('J1_CNDF_WORDS', {0x1f15}),
    'model_new_string_pow2': lambda: pimf.INJECTED.add('new_string_pow2'),
    'model_new_string_r03_off': lambda: pimf.INJECTED.add('new_string_r03_off'),
    'model_new_string_fill_off': lambda: pimf.INJECTED.add('new_string_fill_off'),
}
FAMB4_INJECT = {    # OBSERVED 2026-12-06
    'synth_ns_form_off': (23, ['new_string']),
    'synth_ns_jmpf8_off': (23, ['new_string']),
    'synth_ns_shl_off': (21, ['new_string']),
    'synth_ns_cnd1_off': (21, ['new_string']),
    'synth_ns_cnd1_borrow': (21, ['new_string']),
    'synth_ns_jr_off': (29, ['new_string', 'set_string_element']),
    'synth_ns_jr_same_alu': (29, ['new_string', 'set_string_element']),
    'synth_ns_jr_plus1': (12, ['new_string', 'set_string_element']),
    'synth_ns_multiway_off': (29, ['new_string', 'set_string_element']),
    'synth_ns_j1_1f0f_off': (11, ['new_string']),
    'synth_ns_j1_1f15_off': (6, ['new_string']),
    'model_new_string_pow2': (19, ['new_string', 'set_string_element']),
    'model_new_string_r03_off': (23, ['new_string']),
    'model_new_string_fill_off': (21, ['new_string']),
    'synth_sse_copy_jr_off': (8, ['set_string_element']),
    'synth_se_s2imm_plus1': (8, ['set_string_element']),
    'model_set_str_copy_off': (8, ['set_string_element']),
    'model_set_str_copy_r03_off': (8, ['set_string_element']),
}

# -- the same milestone: set_string_element's copy (an MRB-on S, the second
# milestone's STOP 1f0d).  5067 / 5068 -> 506c calls 1ee7 (new_string's
# allocation, words + 1 cells, the readings above); 506d-5071 copy the
# descriptor and the words (the loop counted on the descriptor word);
# 5072-5075 re-read the copy's descriptor type (5074 MDR1 >> 24, 5075 'and'
# with EM2's 7), and 5076, DSTF e EM1 10 WRBF clear, writes jr := 5075's
# ALU result (SPECIAL_DST_WORDS, as 1f0c / 509b: rassy's 'jr', HELD-SOURCE
# name; previous word's ALU INFERENCE), and returns to 5069, whose goto jr
# picks the type's arm.  Without 5076 jr is still 1f0c's cell count, and
# the element is written by the wrong size's arm (a 16-bit string through
# 507b, the 8-bit one).  The copy is then updated in place, A[w4] :=
# {STRGo, the copy}; the original is not written (VPIM f_CopyStringMRB).
FAMB4_SSE_JR_WORDS = {0x5076}
SSE_COPY = [sse(S16x, I(1), I(0x41)), sse(S16x, I(3), I(0xffff)),
            sse((ST.STRGx, S8), I(4), I(0x7e)), sse((ST.STRGx, S32), I(0), I(5)),
            sse((ST.STRGx, S1), I(0), I(0)), sse((ST.STRGx, S1), I(1), I(1)),
            sse((ST.STRGx, S1L), I(34), I(0)), sse((ST.REFx, SR), I(1), I(0x41))]
FAMB4_INJECTIONS.update({
    'synth_sse_copy_jr_off': _inj_famb2_off('SPECIAL_DST_WORDS', FAMB4_SSE_JR_WORDS),
    'synth_se_s2imm_plus1': lambda: SE_YR_PLUS1.__setitem__(0, True),
    'model_set_str_copy_off': lambda: pimf.INJECTED.add('set_str_copy_off'),
    'model_set_str_copy_r03_off': lambda: pimf.INJECTED.add('set_str_copy_r03_off'),
})

# -- the same milestone: vector (guard, 3ad0) and b_vector (body, 3ad1).
# Nano-code ACF 4, DFF 2 / 3, ODPF 0, OS1F 0, ODSF 0, TDPF 4, no tag
# immediate.  Both entries are a JMPF 3 case_branch (3aa0 / 3aa1 | TDAR),
# the rows one per tag class: the guard's even, the body's odd.  The form
# 'x_tdar0' (INFERENCE, word-scoped to these two kinds; it lives here, a
# wrapper round setup.setup, not in setup.py): switch_on_non_vector's
# 'x_tdar' set-up (MDR1 := A[x], TDAR := the TGT byte of its tag, column
# 7 - TDPF = 3: HELD table, S_TDAR's reading) but on ODPF 0, as the ODPF 0
# entries put_marked_value / write_marked_value load MDR1 := the operand
# for their other row.  Column 3 maps VECT0 .. VECT6 to 6, 8, .. 12 and
# VECT to 14 (MRB-blind), REF 0, INT 2, LIST 4, STRG 16, UNDF 1a: a row
# per vector size.  Injection 'synth_vec_form_off' (no form: STOP),
# 'synth_vec_tdar_col5' (column 5, the other S_TDAR column).
FAMB5_FORMS = {'vector': ('x_tdar0', None), 'b_vector': ('x_tdar0', None)}
VEC_TDAR_COL = [None]       # injection: the column, not 7 - TDPF
_SETUP = SU.setup


def _setup_x_tdar0(pu, name):
    form = SU.FORMS.get(SU.base(name))
    if form is None or form[0] != 'x_tdar0':
        return _SETUP(pu, name)
    pu.tdar = None
    for k in ('MRP', 'COL'):
        pu.flags.pop(k, None)
    idx, start, imm = pu.fw.kl1_entries()[name]
    nc = SU.nano(pu.fw, idx)
    pu.ir_c8 = SU.base(name) in SU.IR_C8
    if nc['ODPF'] != 0 or imm is not None:
        raise SU.SStageUnknown('x_tdar0 start for %s: ODPF %d, immediate %s'
                               % (name, nc['ODPF'], imm))
    own = pu.an[pu.ir_field('x')]
    if PU.is_stale(own):
        raise SU.SStageUnknown('x_tdar0 start for %s on a value the harness does not know' % name)
    pu.wr[SU.mekbn.MDR1] = own
    pu.wr[SU.mekbn.MAR1] = PU.STALE
    col = SU.TDAR_COLUMN(nc['TDPF']) if VEC_TDAR_COL[0] is None else VEC_TDAR_COL[0]
    pu.tdar = ('S', pu.tgt[col][own[0] & 63])
    return start


def apply_famb5():
    SU.setup = _setup_x_tdar0
    SU.FORMS.update(FAMB5_FORMS)


V0o = (0x10, 0)
VEC_GUARD = famb('guard', EXT_G, [(V0o, KEEP), (V1o, KEEP), (V2u, KEEP), (V3o, KEEP), (V3x, KEEP),
                                  (VLo, KEEP), (VLx, KEEP), (S16o, KEEP), (I(3), KEEP),
                                  ((ATOM, 0x22), KEEP), ((ST.LIST, 0xe0400200), KEEP)])
VEC_BODY = famb('body', EXT_NS, [(V0o, KEEP), (V1o, KEEP), (V2u, KEEP), (V3o, KEEP), (VLo, KEEP),
                                (R_V3, KEEP), (R_VL, KEEP), (V3x, KEEP), (X_V3, KEEP)])
FAMB5_CASES = {'vector': VEC_GUARD, 'b_vector': VEC_BODY}
# FIRMWARE DIFFERS FROM THE CONTRACT (OBSERVED 2026-12-06): b_vector on an
# MRB-on short vector (held directly, or reached through a REFx) passes
# the vector through as it is (3ad1 -> 3aad: A[z] := MDR1, no memory
# written); VPIM kblt_b_vector_size copies it (f_CopyShortVectorMRB, 'A3
# := a copy of A1').  pimm.py gives X itself (OURS).
FAMB5_UNEQUAL = {('b_vector', 'body', V3x, KEEP, EXT_NS), ('b_vector', 'body', X_V3, KEEP, EXT_NS)}
FAMB5_PIN = {'vector': (11, 11, 14), 'b_vector': (9, 7, 22)}     # OBSERVED 2026-12-06
FAMB5_INJECT = {    # OBSERVED 2026-12-06
    'synth_vec_form_off': (20, ['b_vector', 'vector']),
    'synth_vec_tdar_col5': (14, ['b_vector', 'vector']),
    'model_b_vector_no_copy': (2, ['b_vector']),
}
FAMB5_INJECTIONS = {
    'synth_vec_form_off': _inj_forms_off('vector', 'b_vector'),
    'synth_vec_tdar_col5': lambda: VEC_TDAR_COL.__setitem__(0, 5),
    'model_b_vector_no_copy': lambda: pimf.INJECTED.add('b_vector_no_copy'),
}


# -- F3 family (A), leftovers (2026-12-06; ref/pu/readme/family_a.md
# "leftovers"): the bodies' exception arms, the bodies' y as a REFx.
# SYNTHETIC and MODEL-STARTED, the first milestone's bases.
#
# THE EXCEPTION ARMS.  Every body's exit to the exception routine 1924
# loads W10 := YR, the code (2976 / 2978 for add / subtract, 29be-29c5
# for the and / or / shift family, 2549-254c for the multiply / divide),
# then 1924 / 1926 load XR := R04, MDR1 := 1, YR := a constant, and 1927
# (CNDF 1) STOPs: the routine needs R1c, which these pre-states do not
# give (admitted as carry for a probe it ran to 1984: 'read of R1c, never
# set'), so it is NOT run.  The compare is made at 1927, the routine's
# first undecided word: R, A, all memory, W1f, istr and the flags (none
# of 1924-1926 writes them), the next pc excepted (1924 leaves R04, so
# R04 itself is still compared), and W10 against the class pimf raises
# (arith.BodyException: VPIM's class and D_WorkExcepArgPos).  The codes,
# as family (D)'s (synth_scsi.EXCEPTION_CODES), read against VPIM's
# classes (INFERENCE, checked case by case; FAMA3_EXC_CODES):
#   1  _ILLEGAL_INPUT_EXCP, position 0 (x)   2975 / 29be
#   2  _ILLEGAL_INPUT_EXCP, position 1 (y)   2974 / 29c1
#   8  _RANGE_OVERFLOW_EXCP, position 1      29c4 (the shift count)
#   10 _INTEGER_OVERFLOW_EXCP                2976, 253e
#   11 _INTEGER_ZERO_DIVISION_EXCP           2541
# Result 'exc-equal' (counted apart from 'equal'); 'exc-unequal' when the
# state or the class differs.
#
# THE ENTRY'S OTHER ROW for a non-integer x held directly (FAMA3_ODPF2_ROW,
# INFERENCE, scoped to FAMA3_BODIES): an ODPF 2 entry with a tag immediate
# starts at entry | 4 for a bound operand that is neither the immediate's
# tag nor a REF (S_OTHER_ROW's 'entry | 4 | chain', chain 0 for an
# operand held directly, in rows of one word: every body entry here has
# the same 8 words, entry | 4 = call 0d87 (MDR1 := A[x], R03 := 1), then
# a branch back to entry + 1 on an integer, else entry | 7 = the jump to
# the illegal-x exit).  entry | 7 itself gives the same W10 and leaves
# R03: told apart by R03 (injection 'synth_odpf2_row7').
FAMA3_BODIES = ('b_add', 'b_subtract', 'b_multiply', 'b_divide', 'b_modulo', 'b_and', 'b_or',
                'b_exclusive_or', 'b_shift_left', 'b_shift_right')
FAMA3_ODPF2_ROW = [4]
FAMA3_EXC_CODES = {1: ('illegal_input', 0), 2: ('illegal_input', 1), 8: ('range_overflow', 1),
                   10: ('integer_overflow', None), 11: ('zero_division', None)}
_FAMA3_EXC_CODES = dict(FAMA3_EXC_CODES)
FAMA3_EXC_ENTRIES = {0x1924, 0x1925}
FAMA3_EXC_STOP = 'STOP 1927'
FAMA3_UNBOUND = (ST.UNDF, ST.HOOK, ST.HOOKx, 0x0c, ST.MGHOK)
_SETUP_FAMA3 = [None]


def _setup_fama3(pu, name):
    form = SU.FORMS.get(SU.base(name))
    if form is not None and form[0] == 's_odpf3_dff3':
        return _setup_odpf3_dff3(pu, name)
    try:
        return _SETUP_FAMA3[0](pu, name)
    except SU.SStageUnknown as e:
        own = pu.an.get(pu.ir_field('x'))
        if FAMA3_ODPF2_ROW[0] is None or SU.base(name) not in FAMA3_BODIES \
                or 'ODPF 2 start' not in str(e) or own is None or PU.is_stale(own) \
                or own[0] & ~1 in (INT, ST.REF) or own[0] in FAMA3_UNBOUND:
            raise
        idx, start, imm = pu.fw.kl1_entries()[name]
        return start | FAMA3_ODPF2_ROW[0]


def _setup_odpf3_dff3(pu, name):
    """'s_odpf3_dff3' (FAMA4_FORMS, the *_extended): 's_odpf3_xy' without
    the S stage's dereference: MDR1 := A[x], MDR2 := A[y] as held, both
    tags tested against the immediate, entry | 4 when either is not it"""
    pu.tdar = None
    for k in ('MRP', 'COL'):
        pu.flags.pop(k, None)
    idx, start, imm = pu.fw.kl1_entries()[name]
    nc = SU.nano(pu.fw, idx)
    pu.ir_c8 = SU.base(name) in SU.IR_C8
    if nc['ODPF'] != 3 or imm is None:
        raise SU.SStageUnknown('s_odpf3_dff3 start for %s: ODPF %d, immediate %s'
                               % (name, nc['ODPF'], imm))
    d1, d2 = pu.an[pu.ir_field('x')], pu.an[pu.ir_field('y')]
    if PU.is_stale(d1) or PU.is_stale(d2):
        raise SU.SStageUnknown('s_odpf3_dff3 start for %s on a value the harness does not know' % name)
    if FAMA4_EXT_DEREF[0]:          # injection: the guards' S-stage dereference
        d1, _ = SU.deref(pu, d1)
        d2, _ = SU.deref(pu, d2)
    pu.wr[SU.mekbn.MDR1], pu.wr[SU.mekbn.MDR2] = d1, d2
    ok = all(d[0] & ~1 == imm & ~1 for d in (d1, d2))
    if SU.ODPF3_XY_COND is not None:
        pu.cond, pu.cond_cycle = ok if SU.ODPF3_XY_COND else not ok, 'S'
    return start | (0 if ok else 1) << SU.ODPF3_SHIFT


FAMA4_EXT_DEREF = [False]


def apply_fama3():
    _SETUP_FAMA3[0] = SU.setup
    SU.setup = _setup_fama3
    SU.FORMS.update(FAMA4_FORMS)
    PU.CND1_WORDS.update(FAMA4_CND1_WORDS)


def exc_compare(post, p, pc, stop, words, e):
    """pimf raised the exception e; the held words must have entered 1924
    and STOPped at 1927: compare the state there, and W10's class"""
    if not (words & FAMA3_EXC_ENTRIES) or not stop or FAMA3_EXC_STOP not in stop:
        return 'exc-unequal', words, 'pimf %s; held %s' % (e, stop or 'no exception')
    d = [x for x in RC.compare(post, p, pc) if not x.startswith('next pc')]
    code = RC.plain(p.w.get(0x10))
    held = FAMA3_EXC_CODES.get(code[1] if isinstance(code, tuple) else None)
    if held != (e.cls, e.pos):
        d.insert(0, 'W10 %s = %s, pimf %s %s' % (ST.fmt(code), held, e.cls, e.pos))
    return ('exc-equal' if not d else 'exc-unequal'), words, '; '.join(d[:3])


LISTO = (ST.LIST, 0xe0400200)
EXC_ADD = [('body', MAX, ONE), ('body', MIN, MONE), ('body', AT, P), ('body', LISTO, P),
           ('body', P, AT), ('ref', KEEP, AT), ('ref', XREFX, I(0x7fffffff))]
EXC_SUB = [('body', MIN, ONE), ('body', MAX, MONE), ('body', AT, P), ('body', P, AT), ('ref', KEEP, AT)]
EXC_BITS = [('body', AT, P), ('body', LISTO, P), ('body', P, AT), ('ref', KEEP, AT)]
EXC_SHIFT = [('body', P, I(32)), ('body', P, MONE), ('body', P, MIN), ('body', AT, ONE), ('body', P, AT),
             ('ref', KEEP, I(32))]
EXC_MUL = [('body', I(0x10000), I(0x8000)), ('body', MIN, MONE), ('body', I(46341), I(46341)),
           ('body', MIN, I(2)), ('body', AT, P), ('body', P, AT), ('ref', KEEP, I(0x7fffffff))]
EXC_DIV = [('body', P, ZERO), ('body', ZERO, ZERO), ('body', MIN, MONE), ('body', AT, P), ('body', P, AT),
           ('ref', KEEP, ZERO)]
# the bodies' y as a REFx (0d88 -> 0da2, family (B)'s ADF 3 reading)
Y_REFX = [('ref', P, XREFX), ('ref', XREFX, XREFX)]
# x, y, z three different registers (the bases' own are x 7, y 0, z 0, so
# a write to A[y] would hide A[z]'s): x 2, y 1, z 0 at 'body', x 7 (the
# REFo to an INTo), y 1, z 0 at 'ref'
FAMA3_REGS = {'body': (('regs', (2, 1, 0)),), 'ref': (('regs', (7, 1, 0)),)}


def fama3_regs(cases):
    return [c + (FAMA3_REGS[c[0]],) for c in cases]


FAMA3_CASES = {k: fama3_regs(v) for k, v in {
    'b_add': EXC_ADD + Y_REFX, 'b_subtract': EXC_SUB + Y_REFX,
    'b_and': EXC_BITS + Y_REFX, 'b_or': EXC_BITS + Y_REFX, 'b_exclusive_or': EXC_BITS + Y_REFX,
    'b_shift_left': EXC_SHIFT + [('ref', P, XREFX)], 'b_shift_right': EXC_SHIFT + [('ref', P, XREFX)],
    'b_multiply': EXC_MUL + Y_REFX, 'b_divide': EXC_DIV + Y_REFX, 'b_modulo': EXC_DIV + Y_REFX,
}.items()}
# FIRMWARE DIFFERS FROM THE CONTRACT (OBSERVED 2026-12-06), two ways:
#  - A[z] at an overflow (b_add, b_subtract, b_multiply: 9 cases).  VPIM
#    writes A3 := the result's low 32 bits BEFORE its overflow test
#    (b_AddWithTag / b_SubtractWithTag / b_MultiplyWithTag, bsc_reg_ope.psl.c
#    474-517), so its exception sees that value; the held words restore
#    A[z] (292a XR := A[z], 292b A[z] := XR; the multiply 24ef MAR1 :=
#    A[z], 24f7 A[z] := MAR1), except 2^31 x -1, where 24e3 writes A[z] :=
#    0 (as the guard's KNOWN_UNEQUAL).  arith.overflow_dst keeps VPIM's.
#  - A[y] at a body multiply's overflow (4 of those 9).  The exit 253e ->
#    2549-254b writes A[x] := W11 (x, saved at 2949) and A[y] := W12 (254a:
#    select d, WRBF clear, W(EM1 12)), but the multiply never writes W12
#    (24d2-24f7, 2948-2952: no W12 write; the divide's 250b and the
#    modulo's 24f9 save y there).  So the exception sees A[y] = whatever
#    W12 held (STALE here).  VPIM leaves A2 = the dereferenced y
#    (f_ActiveDeref in place), and arith.py keeps VPIM's.
_EB, _ER = FAMA3_REGS['body'], FAMA3_REGS['ref']
FAMA3_UNEQUAL = {('b_add', 'body', MAX, ONE, _EB), ('b_add', 'body', MIN, MONE, _EB),
                 ('b_add', 'ref', XREFX, I(0x7fffffff), _ER),
                 ('b_subtract', 'body', MIN, ONE, _EB), ('b_subtract', 'body', MAX, MONE, _EB),
                 ('b_multiply', 'body', I(0x10000), I(0x8000), _EB), ('b_multiply', 'body', MIN, MONE, _EB),
                 ('b_multiply', 'body', I(46341), I(46341), _EB), ('b_multiply', 'body', MIN, I(2), _EB)}
FAMA3_PIN = None


def _inj_fama3_row(row):
    return lambda: FAMA3_ODPF2_ROW.__setitem__(0, row)


def _inj_exc_codes_swap(a, b):
    def f():
        FAMA3_EXC_CODES[a], FAMA3_EXC_CODES[b] = FAMA3_EXC_CODES[b], FAMA3_EXC_CODES[a]
    return f


FAMA3_INJECTIONS = {
    'synth_odpf2_row7': _inj_fama3_row(7),
    'synth_odpf2_row_off': _inj_fama3_row(None),
    'synth_exc_codes_1_2': _inj_exc_codes_swap(1, 2),
    'synth_exc_codes_10_11': _inj_exc_codes_swap(10, 11),
    'model_exc_no_args': _inj_model('exc_no_args'),
    'model_exc_x_no_r03': _inj_model('exc_x_no_r03'),
    'model_exc_dst_kept': _inj_model('exc_dst_kept'),
    'model_y_refx_frees': _inj_model('y_refx_frees'),
}
FAMA3_INJECT = {     # OBSERVED 2026-12-06 (the leftovers' injections, FAMA4's too)
    'model_exc_dst_kept': (5, ['b_add', 'b_subtract']),
    'model_ext_no_carry': (4, ['add_extended']),
    'model_complement_neg': (6, ['complement']),
    'synth_ext_s_deref': (10, ['add_extended', 'subtract_extended']),
    'synth_ext_cnd1_borrow': (12, ['subtract_extended']),
    'synth_ext_cnd1_off': (28, ['add_extended', 'subtract_extended']),
    'synth_ext_form_x': (32, ['add_extended', 'subtract_extended']),
    'synth_comp_form_y': (8, ['complement']),
    'model_y_refx_frees': (20, ['add_extended', 'b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract', 'subtract_extended']),
    'model_exc_x_no_r03': (14, ['b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract']),
    'model_exc_no_args': (11, ['add_extended', 'b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract', 'subtract_extended']),
    'synth_exc_codes_10_11': (8, ['b_divide', 'b_modulo']),
    'synth_exc_codes_1_2': (37, ['add_extended', 'b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract', 'subtract_extended']),
    'synth_odpf2_row_off': (14, ['b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract']),
    'synth_odpf2_row7': (14, ['b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_subtract']),
}


# -- F3 family (A), leftovers continued: complement (3b20) and add_extended
# / subtract_extended (29c8 / 29d8), against ref/pimf/arith.py (the PIMOS
# manual for complement; the manual, VPIM's kblt_b_*_extended and pimm.py
# for the extended).  SYNTHETIC and MODEL-STARTED.
#   - FORMS complement ('x', None) (INFERENCE, OURS with support: 3b20's
#     ALU and 3b22's xor read MDR1, no word loads it; no run kind has its
#     nano-code ACF 4 DFF 2 ODPF 0 EMO2 14).  A REF x NOT run (whether the
#     S stage dereferences here is not decided).  Injection
#     'synth_comp_form_y' (MDR1 := A[y]).
#   - FORMS add_extended / subtract_extended 's_odpf3_dff3' (INFERENCE):
#     ODPF 3 with the immediate INTo, the guards' both-tested form, but
#     with no S-stage dereference (the nano-code's DFF 3, where the guards
#     have DFF 2): both operands as held, entry | 4 when either is not an
#     INTo.  Support, static: the guards' entry | 4 is the fail exit (3a6c:
#     their S stage has dereferenced), the extended's entry | 4 calls the
#     dereference subroutine 0d87 (29cc / 29dc / 29ec / 29fc), useful only
#     if a REF arrives there.  Injections 'synth_ext_form_x' ('x': MDR2
#     not loaded, STOP) and 'synth_ext_s_deref' (the guards' dereference:
#     a REF operand's cell kept, R03 left).
#   - CNDF 1 carry at 29c8 / 29d0 (add: the sum's carry out, 29d1's JMPF 8
#     takes 29d3, Zh := 1) and 29d8 / 29e0 (subtract: 'carry' = X >= Y
#     unsigned, 29e1's JMPF c takes 29e3, Borrow := 1, when it is false):
#     rassy's 'cond carry' (HELD-SOURCE name) word-scoped, as 2981.
#     Injections 'synth_ext_cnd1_off' (STOP), 'synth_ext_cnd1_borrow'.
#   multiply_extended (29e8 -> 254d-2575) and divide_extended (29f8 ->
#   2576-25xx) NOT run: their routines need prior at 2559, rotates and
#   more (STOP 2559 / 25a2), a milestone of their own.
FAMA4_FORMS = {'complement': ('x', None), 'add_extended': ('s_odpf3_dff3', None),
               'subtract_extended': ('s_odpf3_dff3', None)}
FAMA4_CND1_WORDS = {0x29c8, 0x29d0, 0x29d8, 0x29e0}
EXT_X = (('cell2', 0x03000000), ('regs', (2, 1, 0)))
EXT_XR = (('cell2', 0x03000000), ('regs', (7, 1, 0)))      # at 'ref': A[7] a REFo to an INTo
U32 = I(0xffffffff)
COMP_GUARD = [('guard', KEEP, KEEP), ('guard', P, KEEP), ('guard', N, KEEP), ('guard', ZERO, KEEP),
              ('guard', MONE, KEEP), ('guard', MIN, KEEP), ('guard', AT, KEEP), ('guard', LISTO, KEEP)]


def ext(which, e, pairs):
    return [(which, x, y, e) for x, y in pairs]


EXT_PAIRS = [(P, Q), (Q, P), (U32, I(2)), (U32, U32), (ZERO, ZERO), (MIN, MIN), (I(1), I(2)), (AT, P),
             (LISTO, P), (P, AT)]
EXT_CASES = ext('body', EXT_X, EXT_PAIRS) + ext('ref', EXT_XR, [(KEEP, P), (KEEP, U32), (P, XREF),
                                                                (XREFX, P), (P, XREFX), (KEEP, AT)])
FAMA4_CASES = {'complement': COMP_GUARD, 'add_extended': EXT_CASES, 'subtract_extended': EXT_CASES}
FAMA4_PIN = {'complement': (8, 8, 6), 'add_extended': (16, 12, 28, 4),     # OBSERVED 2026-12-06
             'subtract_extended': (16, 12, 28, 4)}


def _inj_fama4_forms(**forms):
    return lambda: SU.FORMS.update(forms)


def _inj_fama4_cnd1_borrow():
    PU.CND1_MODE.update({u: 'borrow' for u in FAMA4_CND1_WORDS})


FAMA4_INJECTIONS = {
    'synth_comp_form_y': _inj_fama4_forms(complement=('y', None)),
    'synth_ext_form_x': _inj_fama4_forms(add_extended=('x', None), subtract_extended=('x', None)),
    'synth_ext_cnd1_off': lambda: PU.CND1_WORDS.difference_update(FAMA4_CND1_WORDS),
    'synth_ext_cnd1_borrow': _inj_fama4_cnd1_borrow,
    'synth_ext_s_deref': lambda: FAMA4_EXT_DEREF.__setitem__(0, True),
    'model_complement_neg': _inj_model('complement_neg'),
    'model_ext_no_carry': _inj_model('ext_no_carry'),
}
FAMA4_INJECT = None


# -- F3 family (B), FOURTH MILESTONE (2026-12-06): string_less_than /
# string_not_less_than (guards, 56cb / 56d2) and change_element_size (body,
# 56f1); ref/pu/readme/family_b.md "fourth milestone".  Both call 5712-571d,
# the descriptor's type (5713, & 7) and length (571b: the word count
# shift_left 5 - type, less 571c's pad).  The readings (INFERENCE unless
# marked, word-scoped, each with an injection), applied by apply_famb6():
#  - shift_left (GSET_SHIFT_WORDS, rassy's name HELD-SOURCE, as 3af2): 571b
#    (the length), 56e2 (the shorter length's bits: n << type), and
#    change_element_size's 56ff, 5702, 5703, 570b, 570d.
#  - J1 CNDF (J1_CNDF_WORDS, as 297a / 509e: the return word's own CNDF
#    forms the COND the caller tests): 56e1 sign (type1 - type2), 56f0 sign
#    (n1 - n2), 56ea / 56ef alf_carry (the word compare's latch).
#  - MCF EM1 11 at 56e8 = '-- lc' and set_alf together (rassy's mc1 key 1
#    '-- lc', mc2 key 1 set_alf, HELD-SOURCE table; EM1 = mc1 << 4 | mc2 as
#    pu.MCF_NAMED reads 01 / 10).  A wrapper round PU.evaluate (no pu.py
#    edit): the word evaluated as set_alf, R03 - 1 added.
#  - cond alf_carry on a subtract's latch = a >= b unsigned (no borrow; as
#    CNDF 1 carry, CND1_WORDS) at 56ea / 56ef: S2's word - S1's word, so
#    COND = S1's word <= S2's.  A wrapper round PU.alf_cond.
#  - FORMS (None, None) for the three kinds: each entry dereferences or
#    loads its own operands (56cb @(r1), 56f1 calls 0d87).
FAMB6_SHIFT_WORDS = {0x571b, 0x56e2, 0x56ff, 0x5702, 0x5703, 0x570b, 0x570d}
FAMB6_J1_WORDS = {0x56e1, 0x56f0, 0x56ea, 0x56ef}
FAMB6_MCF11_WORDS = {0x56e8}
FAMB6_CARRY_WORDS = {0x56ea, 0x56ef}
FAMB6_FORMS = {'string_less_than': (None, None), 'string_not_less_than': (None, None),
               'change_element_size': (None, None)}
FAMB6_SETS = {'mcf11': set(FAMB6_MCF11_WORDS), 'carry': set(FAMB6_CARRY_WORDS)}
FAMB6_FLAGS = set()     # injections: 'carry_borrow', 'mcf11_no_lc'
_EVALUATE = PU.PU.evaluate
_ALF_COND = PU.alf_cond


def _evaluate_famb6(self, upc):
    if upc not in FAMB6_SETS['mcf11']:
        return _EVALUATE(self, upc)
    x = self.img[upc]
    lc = self.r.get(3)
    self.img[upc] = x & ~(0x3f << 10) | 0x01 << 10      # MCF EM1 01, set_alf
    try:
        c = _EVALUATE(self, upc)
    finally:
        self.img[upc] = x
    if 'mcf11_no_lc' in FAMB6_FLAGS:
        return c
    if lc is None or PU.is_stale(lc):
        raise PU.Unmodelled(upc, 'MCF 11 -- lc with R03 unset or not known')
    c['reg_writes'] = list(c['reg_writes']) + [(('R', 3), (lc[0], (lc[1] - 1) & PU.M32))]
    return c


def _alf_cond_famb6(latch, name):
    if name != 'alf_carry' or PU._UPC[0] not in FAMB6_SETS['carry']:
        return _ALF_COND(latch, name)
    if latch is PU.POISON or PU.is_poison(latch):
        return PU.POISON
    a, b, v = latch
    if PU.is_stale(v) or PU.is_stale(a) or PU.is_stale(b):
        return PU.STALE
    ge = a[1] & PU.M32 >= b[1] & PU.M32
    return (not ge) if 'carry_borrow' in FAMB6_FLAGS else ge


def apply_famb6():
    PU.PU.evaluate = _evaluate_famb6
    PU.alf_cond = _alf_cond_famb6
    PU.GSET_SHIFT_WORDS.update(FAMB6_SHIFT_WORDS)
    PU.J1_CNDF_WORDS.update(FAMB6_J1_WORDS)
    SU.FORMS.update(FAMB6_FORMS)
    apply_famb6_sch()


def clear_famb6():
    FAMB6_FLAGS.clear()
    FAMB6_SETS['mcf11'] = set(FAMB6_MCF11_WORDS)
    FAMB6_SETS['carry'] = set(FAMB6_CARRY_WORDS)
    FAMB6_SETS['const_em2'] = {0x559b}
    PU.LONG_EM1_FREE_W_WORDS.update(FAMB6_SCH['LONG_EM1_FREE_W_WORDS'])


# strings for the compare (8-bit unless said): 'ABCD', 'ABCE', 'ABCDEF',
# 'ABCDE' + a zero element (6, the same words as S8's 5), '\xc1BCD' (a word
# with its top bit set: unsigned vs signed), 32-bit {-1, 0}, the empty
# string, a copy of S8, a 1-bit 40 differing from S1L in its last word,
# 32-bit {1, 2, 3}, {1, 5, 3}, {0, 2, 3} (a word before the last differs);
# for change_element_size, S8's and S1's elements with a pad that is NOT
# zero (outside pimm.py's / VPIM's representation, which pads with zero):
# only such a pad shows 5709-570c's clear of the bits past the end
SA4, SB4, SF6, SZ6, SHI, SM1, SE0, S8C, S1M, T3, T3B, T3C, SG8, SG1 = (
    0xe0400400 + 16 * k for k in range(14))
FAMB6_SMEM = ((SA4, (ST.CDESC, 0x03000001)), (SA4 + 1, (INT, 0x41424344)),
              (SB4, (ST.CDESC, 0x03000001)), (SB4 + 1, (INT, 0x41424345)),
              (SF6, (ST.CDESC, 0x13000002)), (SF6 + 1, (INT, 0x41424344)), (SF6 + 2, (INT, 0x45460000)),
              (SZ6, (ST.CDESC, 0x13000002)), (SZ6 + 1, (INT, 0x41424344)), (SZ6 + 2, (INT, 0x45000000)),
              (SHI, (ST.CDESC, 0x03000001)), (SHI + 1, (INT, 0xc1424344)),
              (SM1, (ST.CDESC, 0x05000002)), (SM1 + 1, (INT, 0xffffffff)), (SM1 + 2, (INT, 0)),
              (SE0, (ST.CDESC, 0x03000000)),
              (S8C, (ST.CDESC, 0x1b000002)), (S8C + 1, (INT, 0x41424344)), (S8C + 2, (INT, 0x45000000)),
              (S1M, (ST.CDESC, 0xc0000002)), (S1M + 1, (INT, 0xa5a5a5a5)), (S1M + 2, (INT, 0x3d000000)),
              (T3, (ST.CDESC, 0x05000003)), (T3 + 1, (INT, 1)), (T3 + 2, (INT, 2)), (T3 + 3, (INT, 3)),
              (T3B, (ST.CDESC, 0x05000003)), (T3B + 1, (INT, 1)), (T3B + 2, (INT, 5)), (T3B + 3, (INT, 3)),
              (T3C, (ST.CDESC, 0x05000003)), (T3C + 1, (INT, 0)), (T3C + 2, (INT, 2)), (T3C + 3, (INT, 3)),
              (SG8, (ST.CDESC, 0x1b000002)), (SG8 + 1, (INT, 0x41424344)), (SG8 + 2, (INT, 0x45ffffff)),
              (SG1, (ST.CDESC, 0x28000001)), (SG1 + 1, (INT, 0xa5a5a5bf)))


def _s(a):
    return (ST.STRG, a)


EXT_SC = (('mem', FAMB_MEM + FAMB2_SMEM + FAMB6_SMEM), ('regs', (2, 1, 0)))
SC_PAIRS = [(S8o, S16o), (S16o, S8o), (S1o, S32o), (S32o, S1o),
            (_s(SA4), _s(SB4)), (_s(SB4), _s(SA4)), (S8o, _s(SF6)), (_s(SF6), S8o),
            (S8o, _s(SZ6)), (_s(SZ6), S8o), (_s(SA4), _s(SHI)), (_s(SHI), _s(SA4)),
            (_s(SM1), S32o), (S32o, _s(SM1)), (_s(SE0), _s(SA4)), (_s(SA4), _s(SE0)),
            (_s(SE0), _s(SE0)), (S16o, S16o), (S8o, _s(S8C)), (S1Lo, _s(S1M)), (_s(S1M), S1Lo),
            (_s(T3), _s(T3B)), (_s(T3B), _s(T3)), (_s(T3), _s(T3C)), (_s(T3C), _s(T3)),
            (S16x, S8o),
            (I(3), S8o), (S8o, (ATOM, 0x22))]
SC_GUARD = famb('guard', EXT_SC, SC_PAIRS)
EXT_CES = (('mem', FAMB_MEM + FAMB2_SMEM + FAMB6_SMEM), ('regs', (2, 1, 0)))
CES_BODY = famb('body', EXT_CES, [(S8o, I(16)), (S8o, I(32)), (S8o, I(1)), (S8o, I(8)),
                                  (S16o, I(8)), (S16o, I(1)), (S16o, I(32)),
                                  (S32o, I(8)), (S32o, I(1)), (S32o, I(16)),
                                  (S1o, I(8)), (S1o, I(16)), (S1o, I(32)),
                                  (S1Lo, I(32)), (S1Lo, I(8)), (_s(SE0), I(16)), (_s(SF6), I(32)),
                                  (S16x, I(8)), ((ST.STRGx, S8), I(32)), ((ST.REFx, SR), I(32)),
                                  ((ST.REF, SR), I(32)), (S16o, R_I1), (S16o, X_I1),
                                  (_s(SG8), I(16)), (_s(SG8), I(32)), (_s(SG8), I(1)), (_s(SG1), I(8)),
                                  ((ST.STRGx, SG8), I(32))])
FAMB6_CASES = {'string_less_than': SC_GUARD, 'string_not_less_than': SC_GUARD,
               'change_element_size': CES_BODY}
FAMB6_PIN = {'string_less_than': (28, 28, 45), 'string_not_less_than': (28, 28, 45),
             'change_element_size': (28, 28, 82)}      # OBSERVED 2026-12-06
FAMB6_UNEQUAL = set()
FAMB6_INJECTIONS = {
    'synth_sc_form_off': _inj_forms_off('string_less_than', 'string_not_less_than',
                                        'change_element_size'),
    'synth_sc_shl_off': _inj_famb2_off('GSET_SHIFT_WORDS', {0x571b, 0x56e2}),
    'synth_ces_shl_off': _inj_famb2_off('GSET_SHIFT_WORDS', {0x56ff, 0x5702, 0x5703, 0x570b, 0x570d}),
    'synth_sc_j1_56e1_off': _inj_famb2_off('J1_CNDF_WORDS', {0x56e1}),
    'synth_sc_j1_56f0_off': _inj_famb2_off('J1_CNDF_WORDS', {0x56f0}),
    'synth_sc_j1_56ea_off': _inj_famb2_off('J1_CNDF_WORDS', {0x56ea}),
    'synth_sc_j1_56ef_off': _inj_famb2_off('J1_CNDF_WORDS', {0x56ef}),
    'synth_sc_mcf11_off': lambda: FAMB6_SETS['mcf11'].clear(),
    'synth_sc_mcf11_no_lc': lambda: FAMB6_FLAGS.add('mcf11_no_lc'),
    'synth_sc_carry_off': lambda: FAMB6_SETS['carry'].clear(),
    'synth_sc_carry_borrow': lambda: FAMB6_FLAGS.add('carry_borrow'),
    'model_strcmp_signed': lambda: pimf.INJECTED.add('strcmp_signed'),
    'model_strcmp_r03_off': lambda: pimf.INJECTED.add('strcmp_r03_off'),
    'model_ces_copy_always': lambda: pimf.INJECTED.add('ces_copy_always'),
    'model_ces_tail_off': lambda: pimf.INJECTED.add('ces_tail_off'),
}

# -- the same milestone: search_character (body, 5570; r6, two cells).  The
# second cell's layout is HELD-SOURCE (PIMOS library/assembler/klb_opr.kl1
# p(r6): Reg4 << 24 | Reg5 << 16 | Reg6 << 8; inst_tab.kl1 321 'r6'): A[w4]
# the code, A[w5] ^Position, A[w6] ^NewString.  0d8a (@(r4): opd8, R03 :=
# 4) reads byte 0 once 5579 has pulled the second cell into IR.  The
# readings (INFERENCE unless marked, word-scoped, each with an injection):
#  - 5579 pulls the second cell (PULL_WRBF_WORDS: SC2F 3 with WRBF set,
#    rassy's dpt_ir_pull, HELD-SOURCE name; as 5060 / 3ae9 / 500b).
#  - 55ac / 55c4 shift_left (GSET_SHIFT_WORDS): (Start & 3) << 1, the byte
#    in the word, forward and from the rear.
#  - 55ad / 55c5 write jr := the previous word's ALU result (DSTF e, EM1
#    10, WRBF clear: rassy's 'jr', HELD-SOURCE name; SPECIAL_DST_WORDS, as
#    1f0c / 5076), and 55ae / 55c6 (JMPF 1, EM3 d: rassy's
#    base(goto(jr), N), HELD-SOURCE form) go to N | jr (MULTIWAY_JR_WORDS):
#    55b0 / 55b2 / 55b4 / 55b6, the byte to start at (55c8-55ce from the rear).
#  - JMPF 8 with CNDF 7 (lc_zero) is 'goto if cond' on the previous word's
#    COND (JMPF8_FAMA_WORDS, rassy arm 8, as 3b0d): the unrolled byte /
#    half-word loops 55b9-55bf, 55d4-55d8, 55e8 / 55ea, 55f9, 560a.
#  - 560f (JMPF 6, select d with WRBF clear, EM1 11): W(EM1) = W11, the
#    string (LONG_EM1_FREE_W_WORDS, as 3da2 / 3452).
#  - 559b: the ALU constant is EM2 (1), which also feeds the S1 immediate
#    (FAMB6_CONST_EM2_WORDS, a wrapper round PU.alu_const): 558f, the same
#    step forward, has its constant in EM2 = 1 with EM2 otherwise free.
FAMB6_SCH = {
    'PULL_WRBF_WORDS': {0x5579},
    'GSET_SHIFT_WORDS': {0x55ac, 0x55c4},
    'SPECIAL_DST_WORDS': {0x55ad, 0x55c5},
    'MULTIWAY_JR_WORDS': {0x55ae, 0x55c6},
    'JMPF8_FAMA_WORDS': {0x55b9, 0x55bb, 0x55bd, 0x55bf, 0x55d4, 0x55d6, 0x55d8, 0x55e8,
                         0x55ea, 0x55f9, 0x560a},
    'LONG_EM1_FREE_W_WORDS': {0x560f},
}
FAMB6_SETS['const_em2'] = {0x559b}
_ALU_CONST = PU.PU.alu_const


def _alu_const_famb6(self, upc, x):
    if upc in FAMB6_SETS['const_em2']:
        return (0, PU.field(x, 'EM1' if 'const_em1' in FAMB6_FLAGS else 'EM2'))
    return _ALU_CONST(self, upc, x)


def apply_famb6_sch():
    PU.PU.alu_const = _alu_const_famb6
    for n, ws in FAMB6_SCH.items():
        getattr(PU, n).update(ws)
    SU.FORMS['search_character'] = (None, None)


# make() with ('an', ((n, word), ..)): A[n] set (the operands past z)
_MAKE = make


def _make_famb6(kind, which, ox, oy, ext=()):
    st = _MAKE(kind, which, ox, oy, ext)
    for n, w in dict(ext).get('an', ()):
        st.an[n] = w
    return st


make = _make_famb6


def sch(s, a, b, code):
    """search_character(s, a, b, code): x 2, y 1, z 0, w4 3, w5 4, w6 5"""
    return ('body', s, a, (('cell2', 0x03040500), ('regs', (2, 1, 0)), ('z', b),
                           ('an', ((3, code),)), ('mem', FAMB_MEM + FAMB2_SMEM + FAMB6_SMEM)))


# a cell planted past S16 and S32 (the loops read one word ahead): INT 1 /
# INT 5, each equal to a code searched for and not found
FAMB6_SMEM = FAMB6_SMEM + ((S16 + 3, (INT, 1)), (S32 + 3, (INT, 5)))
SCH_BODY = [sch(S8o, I(0), I(4), I(0x43)), sch(S8o, I(4), I(0), I(0x43)),
            sch(S8o, I(1), I(4), I(0x47)), sch(S8o, I(4), I(1), I(0x47)),
            sch(S8o, I(2), I(2), I(0x43)), sch(S8o, I(0), I(4), I(0x45)),
            sch(S16o, I(0), I(3), I(0x2150)), sch(S16o, I(3), I(0), I(0x214e)),
            sch(S16o, I(0), I(3), I(1)),
            sch(S32o, I(0), I(1), I(0x9abcdef0)), sch(S32o, I(1), I(0), I(0x12345678)),
            sch(S32o, I(0), I(1), I(5)),
            sch(S1o, I(0), I(26), I(0)), sch(S1o, I(26), I(0), I(1)), sch(S1o, I(3), I(20), I(1)),
            sch(S1Lo, I(30), I(39), I(1)), sch(S1Lo, I(39), I(0), I(0)),
            sch((ST.REF, SR), I(0), I(3), I(0x2151)), sch((ST.REFx, SR + 1), I(4), I(0), I(0x41)),
            sch(S8o, R_I1, I(4), I(0x44)), sch(S8o, I(0), I(4), X_I1)]
FAMB6_CASES['search_character'] = SCH_BODY
FAMB6_PIN['search_character'] = (21, 21, 166)       # OBSERVED 2026-12-06
FAMB6_INJECTIONS.update({
    'synth_sch_form_off': _inj_forms_off('search_character'),
    'synth_sch_pull_off': _inj_famb2_off('PULL_WRBF_WORDS', FAMB6_SCH['PULL_WRBF_WORDS']),
    'synth_sch_shl_off': _inj_famb2_off('GSET_SHIFT_WORDS', FAMB6_SCH['GSET_SHIFT_WORDS']),
    'synth_sch_jr_off': _inj_famb2_off('SPECIAL_DST_WORDS', FAMB6_SCH['SPECIAL_DST_WORDS']),
    'synth_sch_jr_same_alu': lambda: PU.SPECIAL_DST_SAME_WORDS.update(FAMB6_SCH['SPECIAL_DST_WORDS']),
    'synth_sch_multiway_off': _inj_famb2_off('MULTIWAY_JR_WORDS', FAMB6_SCH['MULTIWAY_JR_WORDS']),
    'synth_sch_jmpf8_off': _inj_famb2_off('JMPF8_FAMA_WORDS', FAMB6_SCH['JMPF8_FAMA_WORDS']),
    'synth_sch_longw_off': _inj_famb2_off('LONG_EM1_FREE_W_WORDS',
                                          FAMB6_SCH['LONG_EM1_FREE_W_WORDS']),
    'synth_sch_const_off': lambda: FAMB6_SETS['const_em2'].clear(),
    'synth_sch_const_em1': lambda: FAMB6_FLAGS.add('const_em1'),
    'model_second_cell_swap': lambda: pimf.INJECTED.add('second_cell_swap'),
    'model_search_r03_off': lambda: pimf.INJECTED.add('search_r03_off'),
    'model_search_first_last': lambda: pimf.INJECTED.add('search_first_last'),
})
# OBSERVED 2026-12-06.  The first eleven re-pin earlier injections that now
# also change change_element_size or search_character (which runs the
# shared 0d87-0d8b, string_elem's byte order, 5712-571d's length, and the
# JMPF 8 reading) (the shared 0d87 / 0d88, and the copy of
# an MRB-on string through 1ee7 / 506d-5071's copy_string).
FAMB6_INJECT = {
    'synth_famb_cancel_off': (8, ['b_string', 'b_string_element', 'b_vector', 'b_vector_element', 'change_element_size', 'search_character', 'set_string_element']),
    'synth_famb_adf3_off': (32, ['add_extended', 'b_add', 'b_and', 'b_divide', 'b_exclusive_or', 'b_modulo', 'b_multiply', 'b_or', 'b_shift_left', 'b_shift_right', 'b_string_element', 'b_subtract', 'b_vector', 'b_vector_element', 'change_element_size', 'new_string', 'search_character', 'set_string_element', 'subtract_extended']),
    'model_refx_no_mrb': (5, ['b_string_element', 'b_vector_element', 'change_element_size', 'search_character', 'set_string_element']),
    'model_r03_pos_off': (65, ['b_string', 'b_string_element', 'b_vector', 'change_element_size', 'set_string_element']),
    'synth_se_adf3_off': (4, ['b_string_element', 'change_element_size', 'search_character', 'set_string_element']),
    'synth_ns_jr_off': (33, ['change_element_size', 'new_string', 'set_string_element']),
    'synth_ns_jr_same_alu': (33, ['change_element_size', 'new_string', 'set_string_element']),
    'synth_ns_multiway_off': (33, ['change_element_size', 'new_string', 'set_string_element']),
    'model_new_string_pow2': (23, ['change_element_size', 'new_string', 'set_string_element']),
    'model_set_str_copy_off': (12, ['change_element_size', 'set_string_element']),
    'model_set_str_copy_r03_off': (12, ['change_element_size', 'set_string_element']),
    'synth_sc_form_off': (84, ['change_element_size', 'string_less_than', 'string_not_less_than']),
    'synth_sc_shl_off': (101, ['change_element_size', 'search_character', 'string_less_than', 'string_not_less_than']),
    'synth_ces_shl_off': (28, ['change_element_size']),
    'synth_sc_j1_56e1_off': (10, ['string_less_than', 'string_not_less_than']),
    'synth_sc_j1_56f0_off': (12, ['string_less_than', 'string_not_less_than']),
    'synth_sc_j1_56ea_off': (6, ['string_less_than', 'string_not_less_than']),
    'synth_sc_j1_56ef_off': (6, ['string_less_than', 'string_not_less_than']),
    'synth_sc_mcf11_off': (36, ['string_less_than', 'string_not_less_than']),
    'synth_sc_mcf11_no_lc': (36, ['string_less_than', 'string_not_less_than']),
    'synth_sc_carry_off': (24, ['string_less_than', 'string_not_less_than']),
    'synth_sc_carry_borrow': (24, ['string_less_than', 'string_not_less_than']),
    'model_strcmp_signed': (8, ['string_less_than', 'string_not_less_than']),
    'model_strcmp_r03_off': (28, ['string_less_than', 'string_not_less_than']),
    'model_ces_copy_always': (24, ['change_element_size']),
    'model_ces_tail_off': (5, ['change_element_size']),
    'synth_jmpf8_not': (50, ['and', 'exclusive_or', 'new_string', 'or', 'search_character', 'shift_left', 'shift_right']),
    'synth_jmpf8_off': (55, ['and', 'exclusive_or', 'new_string', 'or', 'search_character', 'shift_left', 'shift_right']),
    'model_str_elem_low_first': (31, ['b_string_element', 'search_character', 'string_element']),
    'synth_sch_form_off': (21, ['search_character']),
    'synth_sch_pull_off': (21, ['search_character']),
    'synth_sch_shl_off': (9, ['search_character']),
    'synth_sch_jr_off': (9, ['search_character']),
    'synth_sch_jr_same_alu': (7, ['search_character']),
    'synth_sch_multiway_off': (9, ['search_character']),
    'synth_sch_jmpf8_off': (14, ['search_character']),
    'synth_sch_longw_off': (6, ['search_character']),
    'synth_sch_const_off': (2, ['search_character']),
    'synth_sch_const_em1': (1, ['search_character']),
    'model_second_cell_swap': (21, ['search_character']),
    'model_search_r03_off': (21, ['search_character']),
    'model_search_first_last': (5, ['search_character']),
}


_SAVE = {}
SAVED_SETS = ('MULTIWAY_JR_WORDS', 'PRIOR_WORDS', 'ALF_OVF_WORDS', 'MCF_EM1_CONST_WORDS',
              'END_DROPS_MSTK_WORDS', 'SPECIAL_DST_WRBF_WORDS',
              'ADF3_WORDS', 'CANCEL_KEEP_MAR2_WORDS', 'PULL_WRBF_WORDS', 'TAG_TO_VALUE_WORDS',
              'S2_IMM_WRBF_WORDS', 'SPECIAL_DST_WORDS', 'SPECIAL_DST_SAME_WORDS',
              'MSTK_READ_POP_WORDS', 'SHIFT_LOW5_WORDS', 'SUB_WITH_ONE_WORDS',
              'ALU_CONST_EM1_SHARED_WORDS')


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
    TTV_501A_MODE[0] = None
    SUB1_AS_SUB[0] = False
    NS_JR_PLUS1[0] = False
    SE_YR_PLUS1[0] = False
    VEC_TDAR_COL[0] = None
    FAMA3_ODPF2_ROW[0] = 4
    FAMA4_EXT_DEREF[0] = False
    FAMA3_EXC_CODES.clear()
    FAMA3_EXC_CODES.update(_FAMA3_EXC_CODES)
    clear_famb6()
    pimf.INJECTED.clear()


CASES.update(FAMB_CASES)
if FAMB_PIN is not None:
    PIN.update(FAMB_PIN)
KNOWN_UNEQUAL |= FAMB_UNEQUAL
INJECTIONS.update(FAMB_INJECTIONS)
INJECT.update(FAMB_INJECT)
CASES.update(FAMB2_CASES)
if FAMB2_PIN is not None:
    PIN.update(FAMB2_PIN)
KNOWN_UNEQUAL |= FAMB2_UNEQUAL
INJECTIONS.update(FAMB2_INJECTIONS)
if FAMB2_INJECT is not None:
    INJECT.update(FAMB2_INJECT)
CASES.update(FAMB3_CASES)
if FAMB3_PIN is not None:
    PIN.update(FAMB3_PIN)
INJECTIONS.update(FAMB3_INJECTIONS)
if FAMB3_INJECT is not None:
    INJECT.update(FAMB3_INJECT)
CASES.update(FAMB4_CASES)
CASES['set_string_element'] = SSE_BODY + SSE_COPY
CASES.update(FAMB5_CASES)
KNOWN_UNEQUAL |= FAMB5_UNEQUAL
PIN.update(FAMB5_PIN)
INJECTIONS.update(FAMB5_INJECTIONS)
INJECT.update(FAMB5_INJECT)
if FAMB4_PIN is not None:
    PIN.update(FAMB4_PIN)
INJECTIONS.update(FAMB4_INJECTIONS)
if FAMB4_INJECT is not None:
    INJECT.update(FAMB4_INJECT)
for _k, _v in FAMA3_CASES.items():
    CASES[_k] = CASES[_k] + _v
CASES.update(FAMA4_CASES)
if FAMA4_PIN is not None:
    PIN.update(FAMA4_PIN)
INJECTIONS.update(FAMA4_INJECTIONS)
if FAMA4_INJECT is not None:
    INJECT.update(FAMA4_INJECT)
if FAMA3_PIN is not None:
    PIN.update(FAMA3_PIN)
KNOWN_UNEQUAL |= FAMA3_UNEQUAL
INJECTIONS.update(FAMA3_INJECTIONS)
if FAMA3_INJECT is not None:
    INJECT.update(FAMA3_INJECT)
CASES.update(FAMB6_CASES)
if FAMB6_PIN is not None:
    PIN.update(FAMB6_PIN)
KNOWN_UNEQUAL |= FAMB6_UNEQUAL
INJECTIONS.update(FAMB6_INJECTIONS)
if FAMB6_INJECT is not None:
    INJECT.update(FAMB6_INJECT)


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
    bad = {(k,) + tuple(CASES[k][i]) for (k, i), r in base.items() if r not in ('equal', 'exc-equal')}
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
    apply_famb2()
    apply_fama3()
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
