"""pimf: reading and reusing structures (read_variable,
put_reused_structure), set_vector_element, wait_value, wait_vector_N,
calculate_priority_from_minimum.  See pimf.py for the labels."""
import pimf
from pimf import routine, Unreached, fmt, M32, INT, ATOM, LIST, REF, REFx, UNDF, VDESC, VECT, VECT0, COD, STRG, CDESC
from guards import sderef, free_refo, fail_alt_plus1

VECT0x = 0x11
VECT1 = 0x12


def retag_r19(m):
    """R19 := {VECT0x, R19} (read_variable's 4-word path, HELD 348)"""
    h = m.R(0x19)
    if h[0] != VECT0x:
        m.setR(0x19, (VECT0x, h[1]))


@routine('read_variable')
def read_variable_34a0(m):
    """A[x] := the cell at sp, sp + 1 (34a0; u3e thirteenth step, the
    DEREF_RUN rows; HELD 348-355, 530, 940, 1009):
      a value held in the cell: A[x] := it, R19 retagged VECT0x;
      a REFo to an unbound cell: A[x] := the REFo;
      a REFo to a value with its MRB off: A[x] and the cell := the
        value, the REFo's cell freed (R19's own tag; READ_DEREF);
      a REFo to a value with its MRB on: A[x] and the cell := the value,
        nothing freed, R19 retagged (READ_DEREF_KEPT);
      a REFx: A[x] := the REFx (not followed)."""
    sp = m.R(2)
    c = m.M(sp[1])
    if c[0] & ~1 != REF:
        if c[0] in (UNDF, 0x0a, 0x0b):
            raise Unreached('read_variable: a variable in the cell itself')
        m.setA(m.x, c)
        retag_r19(m)
    elif c[0] == REFx:
        t = m.M(c[1])
        if t[0] & ~1 in (INT, ATOM) and 'read_refx_atomic_off' not in pimf.INJECTED:
            # F4 second milestone (boot0 instruction 186, HELD: 34a2 ->
            # 349c / 349d -> 3464 / 3459): a REFx to an atomic value: A[x]
            # and the cell := the value with its MRB off, nothing freed
            # (HELD only: read_variable has no VPIM counterpart; f4.md)
            v = (t[0] & ~1, t[1])
            m.setA(m.x, v)
            m.setM(sp[1], v)
            retag_r19(m)
        else:
            m.setA(m.x, c)
    else:
        t = m.M(c[1])
        if t[0] == UNDF:
            m.setA(m.x, c)
        elif t[0] == 0x0a and 'read_hooked_off' not in pimf.INJECTED:
            # F4 second milestone (boot0 instruction 113): a REFo to a
            # hooked variable ({HOOKo, goal}): 34a2 -> 3498 / 3499 -> 3452 /
            # 3458 put the cells back as they were (the REFo's cell briefly
            # on R19, then restored); A[x] := the REFo, R19 retagged as
            # 34a2 does (HELD)
            m.setA(m.x, c)
            retag_r19(m)
        elif t[0] & ~1 == REF or t[0] in (0x0a, 0x0b, 0x28):
            raise Unreached('read_variable: a REFo to %s' % fmt(t))
        elif t[0] & 1:
            m.setA(m.x, t)
            m.setM(sp[1], t)
            retag_r19(m)
        else:
            m.setA(m.x, t)
            m.setM(sp[1], t)
            free_refo(m, c, m.R(0x19)[0])
    m.setR(2, (sp[0], sp[1] + 1))


@routine('put_reused_structure')
def put_reused_structure_31ec(m):
    """put_reused_structure x y z (size z): the structure A[y] reached with
    its MRB off is reused, R02 := it (2 words, HELD 904, 1015); with its
    MRB on a new cons off R1a, A[x] and R02 := {LISTo, it} (12 words,
    HELD 481, 1123); a REF operand followed first"""
    w = m.A(m.y)
    v, refs = sderef(m, w)
    if v is None or len(refs) > 1:
        raise Unreached('put_reused_structure of %s' % fmt(w))
    if refs and (refs[0][0] == REF and not v[0] & 1):
        raise Unreached('put_reused_structure: a REFo to a single structure')
    if refs or v[0] & 1:
        if v[0] & ~1 != LIST or m.z != 2:
            raise Unreached('put_reused_structure: copy of %s, size %d' % (fmt(v), m.z))
        c = m.pop2()
        m.setA(m.x, (LIST, c))
        m.setR(2, (LIST, c))
        return
    if m.x != m.y:
        # F4 second milestone (boot0 instruction 163, HELD: 31ec-31ed):
        # A[x] := the structure reused, as R02
        if 'prs_other_reg_off' in pimf.INJECTED:
            raise Unreached('put_reused_structure: reuse into another register')
        m.setA(m.x, v)
    m.setR(2, v)


def vector_cells(m, v):
    """(the first element's address, n) of a vector word"""
    if v[0] & ~1 == VECT:
        h = m.M(v[1])
        if h[0] != VDESC:
            raise Unreached('vector header %s' % fmt(h))
        return h[1], m.M(v[1] + 1)[1]
    if VECT0 + 2 <= v[0] <= VECT0 + 13:
        return v[1], (v[0] - VECT0) >> 1
    raise Unreached('not a vector: %s' % fmt(v))


@routine('set_vector_element')
def set_vector_element_5007(m):
    """two cells (w4, w5 in the second): set_vector_element(V = A[x], I =
    A[y], New = A[z], ^Old = A[w4], ^V1 = A[w5]), in place (the vector
    reached through REFo pointers only): the element cell := New, Old :=
    the old element (dereferenced), V1 := V; each REFo followed freed
    onto R19 with the tag VECT1o (5007-50..; R03 := n; HELD 429, 610,
    999)"""
    w45 = m.M(m.pc + 1)[1]
    w4, w5 = w45 >> 24, w45 >> 16 & 0xff
    v, refs = sderef(m, m.A(m.x))
    if v is None or len(refs) > 1 or (refs and refs[0][0] != REF) or v[0] & 1:
        raise Unreached('set_vector_element on %s' % fmt(m.A(m.x)))
    i = m.A(m.y)
    if i[0] != INT:
        raise Unreached('set_vector_element index %s' % fmt(i))
    base, n = vector_cells(m, v)
    if not 0 <= i[1] < n:
        raise Unreached('set_vector_element: out of bounds')
    if refs:
        free_refo(m, refs[0], VECT1)
    new = m.A(m.z)
    old = m.M(base + i[1])
    m.setM(base + i[1], new)
    ov, orefs = sderef(m, old)
    if ov is None or len(orefs) > 1:
        raise Unreached('set_vector_element: old element %s' % fmt(old))
    if orefs:
        if orefs[0][0] != REF:
            raise Unreached('set_vector_element: old element through a REFx')
        free_refo(m, orefs[0], VECT1)
    m.setA(w4, ov)
    m.setA(w5, v)
    m.setR(3, (INT, n))
    m.jump(m.pc + 2)


def same_string(m, a, b):
    da, db = m.M(a[1]), m.M(b[1])
    if da[0] != CDESC or db[0] != CDESC:
        raise Unreached('wait_value: string without a descriptor')
    if da != db:
        return False
    return all(m.M(a[1] + 1 + i) == m.M(b[1] + 1 + i) for i in range(da[1] & 0xffffff))


@routine('wait_value')
def wait_value_38d6(m):
    """wait_value x y: A[y] dereferenced (a REFo to a value with its MRB
    on: nothing freed), the same as A[x] (two strings of the same
    content, 390a-354d): on; R03 := R19's word (HELD 1012).  Other kinds
    and the fail arm NOT run."""
    v, refs = sderef(m, m.A(m.y))
    a = m.A(m.x)
    if v is None or len(refs) > 1 or (refs and not v[0] & 1):
        raise Unreached('wait_value on %s' % fmt(m.A(m.y)))
    if a[0] & ~1 != STRG or v[0] & ~1 != STRG or not same_string(m, a, v):
        raise Unreached('wait_value: %s vs %s not run' % (fmt(a), fmt(v)))
    if refs:
        m.setA(m.y, v)
    m.setR(3, m.R(0x19))


@routine('wait_vector_N')
def wait_vector_N_39f0(m):
    """A[x] a vector of the family's size: on; otherwise the fail exit
    3986-3987 (HELD 898: a VECT4o against 3)"""
    w = m.A(m.x)
    if w[0] & ~1 == REF:
        raise Unreached('wait_vector_N on a REF')
    if VECT0 <= w[0] <= VECT0 + 13 and (w[0] - VECT0) >> 1 == m.fam:
        # F4 second milestone (boot0 instruction 144, a VECT4o against 4;
        # HELD, 39e0-39e1): R02 := the vector, on
        if w[0] & 1 or 'wait_vect_pass_off' in pimf.INJECTED:
            raise Unreached('wait_vector_N: the pass arm on %s not run' % fmt(w))
        m.setR(2, w)
        return
    fail_alt_plus1(m)


@routine('calculate_priority_from_minimum')
def calculate_priority_from_minimum_1dda(m):
    """A[y] := low + ((high - low) >> 12) * A[x], high / low the foster
    parent's (R13) cells 9 / 10 (HELD-SOURCE VPIM klb_body_blt_cont.psl.c
    1137-1142, 1191-1201; the held 1dda-1de8 and the multiply 1d92-1da9,
    R03 := 3 after it; HELD 1131).  X outside 0..4096 NOT run."""
    x = m.A(m.x)
    if x[0] != INT or not 0 <= x[1] <= 4096:
        raise Unreached('calculate_priority_from_minimum of %s' % fmt(x))
    fp = m.R(0x13)[1]
    high, low = m.M(fp + 9)[1], m.M(fp + 10)[1]
    m.setA(m.y, (INT, (low + ((high - low) >> 12) * x[1]) & M32))
    m.setR(3, (INT, 3))
