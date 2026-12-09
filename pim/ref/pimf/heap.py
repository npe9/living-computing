"""pimf: the marked moves, new_vector, merge and suspend.  See pimf.py
for the labels."""
import pimf
from pimf import (routine, Unreached, fmt, dispatch, argv_write, sp_write, INT, ATOM, REF, REFx,
                  HOOK, VDESC, VECT, MOD, CDESC, PREDH, MGHOK, NIL, COD, GOAL)
from guards import sderef, free_refo


def marked(m, n):
    """A[n] dereferenced for a marked move: held directly (INT / ATOM), a
    REFo to one (its cell freed, R19's own tag: 3278-327a, HELD 557,
    946), or a REFx to one (the value's MRB dropped, nothing freed:
    32a1 / 32a5, HELD 1135).  -> the value, written back to A[n]"""
    w = m.A(n)
    v, refs = sderef(m, w)
    if v is None or v[0] & ~1 not in (INT, ATOM) or len(refs) > 1:
        raise Unreached('%s of %s' % (m.name, fmt(w)))
    if refs and refs[0][0] == REF:
        free_refo(m, refs[0], m.R(0x19)[0])
    v = (v[0] & ~1, v[1])
    return v


@routine('put_marked_value')
def put_marked_value_3278(m):
    """A[x] := A[y] marked (327c held directly, HELD 164; 3278 the REFo
    row, HELD 557)"""
    v = marked(m, m.y)
    if v != m.A(m.y):
        m.setA(m.y, v)
    m.setA(m.x, v)


@routine('set_marked_value')
def set_marked_value_32b8(m):
    """argv[x] := A[y] marked, A[y] := the value (32b8; HELD 946, 1035,
    1135)"""
    v = marked(m, m.y)
    if v != m.A(m.y):
        m.setA(m.y, v)
    argv_write(m, m.x, v)


@routine('write_marked_value')
def write_marked_value_323c(m):
    """the value at sp, R02 + 1 (A[x] held directly with its MRB on, HELD
    1121); the other rows NOT run"""
    w = m.A(m.x)
    if w[0] == INT and 'wmv_int_off' not in pimf.INJECTED:
        # F4 second milestone (boot0 instruction 159, HELD: 323c -> 3242):
        # an integer held directly (MRB off) is written as it is
        sp_write(m, w)
        return
    if not w[0] & 1 or w[0] & ~1 == REF:
        raise Unreached('write_marked_value of %s' % fmt(w))
    sp_write(m, w)


VECTOR_LIMIT_CELL = 0xa000002a      # (10 : 42), decimal 42, u3e_ipl.VECTOR_LIMIT (meaning INFERENCE, value OURS)


@routine('new_vector')
def new_vector_1e7a(m):
    """new_vector(Size, ^V): a header of three cells off f3p, {VDESC,
    body}, {INT, n}, {INT, n}; the body n cells {INT, 0} at R1f, R1f + n,
    the cell past the body {ATOMo, n} (nv_top, its reader undecided);
    A[y] := {VECT, header} (1e7a-1f1x; u3e ninth step; HELD 165, 336).
    Run only for n a multiple of 400 below (10 : 42)."""
    w = m.A(m.x)
    if w[0] != INT:
        raise Unreached('new_vector of %s' % fmt(w))
    n = w[1]
    lim = m.M(VECTOR_LIMIT_CELL)
    if not 0x400 <= n < lim[1] or n % 0x400:
        raise Unreached('new_vector size %x: the arm not run' % n)
    h = m.popn(3)
    hp = m.R(0x1f)
    body = hp[1]
    m.setM(h, (VDESC, body))
    m.setM(h + 1, (INT, n))
    m.setM(h + 2, (INT, n))
    for i in range(n):
        m.setM(body + i, (INT, 0))
    m.setM(body + n, (ATOM, n))
    m.setR(0x1f, (hp[0], body + n))
    m.setA(m.y, (VECT, h))


def code_module(m, a):
    """the module of the code at a: back to the predicate head {PREDH,
    arity << 24 | offset}, the module's {CDESC, ..} that offset before
    (3e59's walk back; as pimm.Machine.code_module)"""
    h = a
    while m.s.mem.get(h, (0, 0))[0] != PREDH:
        h -= 1
        if h < a - 0x100000:
            raise Unreached('code_module: no predicate head')
    mod = h - (m.M(h)[1] & 0xffffff)
    if m.M(mod)[0] != CDESC:
        raise Unreached('code_module: no module descriptor')
    return mod


@routine('merge')
def merge_3e54(m):
    """merge(Out, ^In): a 5-cell record off f5p {Out, {GOAL, 1}, R13,
    {MOD, m}, {INT, pc - m}} and the input cell off R19 (3325, R03 := d)
    {MGHOK, record}; A[y] := {REFo, input}; R16 + 1 (3e54-3e64; u3e tenth
    step: layout as Multi-PSI TR-466 Fig. 2, role INFERENCE; HELD 167)"""
    out = m.A(m.x)
    if out[0] != REF:
        raise Unreached('merge: output %s' % fmt(out))
    mod = code_module(m, m.pc)
    rec = m.popn(5)
    c = m.pop1()
    m.setR(3, (INT, 0xd))
    m.setM(c, (MGHOK, rec))
    m.setM(rec, out)
    if 'merger_layout' in pimf.INJECTED:
        m.setM(rec + 1, m.R(0x13))
        m.setM(rec + 2, (GOAL, 1))
    else:
        m.setM(rec + 1, (GOAL, 1))
        m.setM(rec + 2, m.R(0x13))
    m.setM(rec + 3, (MOD, mod))
    m.setM(rec + 4, (INT, m.pc - mod))
    m.setA(m.y, (REF, c))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))


def suspend(m, arity, label):
    """the goal suspends on the noted variable (1c08-1c2c; u3_goals
    cmp_suspend; HELD 178): R10's record takes {GOAL, arity}, A0.. in
    cells 1.., {COD, label} in 12, nil in 15; the variable's cell :=
    {HOOKo, record}; SUSPF reset; R1b retagged HOOKo; then the next goal
    off R14 as proceed takes it"""
    if not m.s.flags.get('SUSPF') and not isinstance(m.R(0x18), tuple):
        # F4 fourth milestone: reached with nothing noted (switch_on_constant's
        # else label on a REF, 2700): not run
        raise Unreached('suspend with no variable noted (SUSPF clear, R18 %s), not run'
                        % fmt(m.R(0x18)))
    g = m.R(0x10)
    a = g[1]
    m.setM(a, (GOAL, arity))
    for i in range(arity):
        m.setM(a + 1 + i, m.A(i))
    m.setM(a + 12, (COD, label))
    if 'suspend_13_14_off' not in pimf.INJECTED:
        # 1c0d / 1c0e: cell 13 := R12 (the goal's priority), cell 14 := R13
        # (HELD, F4 second milestone, boot0 instruction 102: a record fresh
        # off R1b's refill holds {INT, 0} there; u3e's records already held
        # them)
        m.setM(a + 13, m.R(0x12))
        m.setM(a + 14, m.R(0x13))
    m.setM(a + 15, NIL)
    var = m.R(0x18)
    if var[0] & ~1 != REF or m.M(var[1])[0] != 8:
        raise Unreached('suspend: the noted variable %s' % fmt(var))
    if var[0] != REF and 'suspend_refx_off' in pimf.INJECTED:
        raise Unreached('suspend on a REFx variable')
    # F4 fourth milestone (OBSERVED MODEL-STARTED: 65967, 200657491, 6
    # segments; 1c2c-1c2f write {HOOKo, record} then {HOOKx, record}): noted
    # through a REFx, the shared variable's hook takes the MRB on
    m.setM(var[1], (HOOK | (var[0] & 1 if 'suspend_refx_hooko' not in pimf.INJECTED else 0), a))
    m.s.flags['SUSPF'] = False
    head = m.R(0x1b)[1]
    if 'suspend_link_off' not in pimf.INJECTED:
        # 1c1d's pop (3349) and proceed's 2209 -> 339f / 33a0 push the same
        # record back: [head] := {VECT0x, its link} (HELD, F4 second
        # milestone, boot0 instruction 102: a later refill record's link
        # is a REFo; u3e's first record's already was VECT0x)
        m.setM(head, (pimf.VECT0x, m.M(head)[1]))
    m.setR(0x1b, (HOOK, head))
    top = m.R(0x14)
    if top[0] == ATOM:
        return pimf.empty_arm(m)        # F3 (C) continued: the lower entry (HELD 1150.4)
    m.setR(0x10, top)
    dispatch(m, top[1])


@routine('suspend')
def suspend_1c08(m):
    suspend(m, m.x, m.label())


@routine('otherwise')
def otherwise_1c00(m):
    """SUSPF clear: on (1c00-1c01, HELD 391); set: the goal suspends, as
    suspend with the instruction's own operands (1c02 -> 1c08, HELD 931)"""
    if not m.s.flags.get('SUSPF'):
        return
    suspend(m, m.x, m.label())
