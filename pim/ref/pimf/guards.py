"""pimf: the guard routines (switch_on_*, wait*, the compares, string,
otherwise).  See pimf.py for the labels."""
import pimf
from pimf import (routine, Unreached, sx16, fmt, M32, INT, ATOM, LIST, REF, UNDF, STRG,
                  CDESC, VECT0, VECT, NIL)


def sderef(m, w):
    """the S stage's dereference of an operand (setup.deref): -> (value,
    refs) with refs the REF words followed; value None when the chain
    ends at an unbound cell (UNDF), refs[-1] then the variable"""
    refs = []
    while w[0] & ~1 == REF:
        c = m.M(w[1])
        refs.append(w)
        if c[0] == UNDF:
            return None, refs
        if c[0] in (0x0a, 0x0b, 0x28):
            # a hooked variable or a merger's input cell: no arm of the
            # S stage's dereference for it was run (u3e)
            raise Unreached('%s: deref reaches %s, not run' % (m.name, fmt(c)))
        if len(refs) > 64:
            raise Unreached('deref: a cycle')
        w = c
    return w, refs


def note_suspension(m, var):
    """a guard met an unbound variable (the 3310-row path, 3a33-3a3f;
    u3_goals: R17 'ssp' := [b4] - 1, the stack empty; R18 'sst' := the
    variable; SUSPF set; HELD 176) and goes to the alternative: R04 :=
    R11 as it is (HELD 176: {REFo, alt}).  A second noting before the
    suspend (the held twovar run) is NOT modelled: raised"""
    if m.s.flags.get('SUSPF'):
        raise Unreached('%s: a second noting (SUSPF set), not modelled' % m.name)
    m.setR(0x17, (INT, (m.M(0xb4)[1] - 1) & M32))
    m.setR(0x18, var)
    m.s.flags['SUSPF'] = True
    alt = m.R(0x11)
    m.jump(alt[1], alt[0])


def fail_alt_plus1(m):
    """a guard's fail exit 3986-3987: R04 := R11 + 1 (the END_WORD_R04
    form: the alternative itself is next; HELD 44)"""
    alt = m.R(0x11)
    m.setR(4, (alt[0], alt[1] + 1))
    m.npc = alt[1]


def fail_alt(m):
    """a guard's fail exit to R11 as it is (HELD 157: less_than)"""
    alt = m.R(0x11)
    m.jump(alt[1], alt[0])


def free_refo(m, ref, tag=None):
    """the single-reference collection: the cell a REFo pointed at goes on
    R19: the cell := R19's word, R19 := {tag, cell} (tag the REFo's own
    in the switch rows, R19's own in wait's; HELD 347, 163)"""
    if 'single_ref' in pimf.INJECTED:
        return
    c = ref[1]
    m.setM(c, m.R(0x19))
    m.setR(0x19, (ref[0] if tag is None else tag, c))


REFx = REF | 1


def refx_value(v):
    """the value an S-stage dereference reads through one REFx (MRB on):
    a pointer (LIST, VECT, ...) with its MRB set, an atomic value (INT,
    ATOM) with its MRB off, as read_variable's (HELD 186).  F4 third
    milestone: HELD from MODEL-STARTED segments (f4_segments): LIST at
    switch_on_non_list (233,586 and 48 sweep segments), INT at
    switch_on_non_integer (32 segments, 193.6M on), INT / ATOM / STRGx at wait;
    other tags NOT run (they still raise)"""
    if 'refx_mrb_keep' in pimf.INJECTED:
        return v
    if v[0] & ~1 in (INT, ATOM):
        return (v[0] & ~1, v[1])
    return (v[0] | 1, v[1])


@routine('switch_on_non_list')
def switch_on_non_list_3300(m):
    """3300 LISTo (or a REFo to one: A[x] := the list, the REFo's cell
    freed), 3304 LISTx (or a REFx to one: A[x] := it): R02 := the list,
    on; 3310 unbound: noted; 3310 / 3314 anything else: to the label
    (a REF's value left in A[x], u3e fifth step DEREF_REG_STORED).
    HELD 347, 649, 472, 1116, 176, 523, 39, 51"""
    w = m.A(m.x)
    v, refs = sderef(m, w)
    if v is None:
        note_suspension(m, refs[-1])
        return
    if v[0] & ~1 == LIST:
        if refs:
            if len(refs) != 1:
                raise Unreached('switch_on_non_list: a chain of %d' % len(refs))
            if refs[0][0] == REFx and v[0] == LIST and 'refx_mrb_off' not in pimf.INJECTED:
                v = refx_value(v)
            m.setA(m.x, v)
            if refs[0][0] == REF and v[0] == LIST:
                free_refo(m, refs[0])
            elif refs[0][0] == REF:
                raise Unreached('switch_on_non_list: REFo to a LISTx')
        m.setR(2, v)
        return
    if refs:
        if len(refs) != 1:
            raise Unreached('switch_on_non_list: a chain of %d to a non-list' % len(refs))
        m.setA(m.x, v)
    m.jump(m.label())


@routine('switch_on_non_atom')
def switch_on_non_atom_32f6(m):
    """not an atom: to the label (HELD 40); the atom / REF / unbound
    arms not run"""
    w = m.A(m.x)
    if w[0] & ~1 in (ATOM, REF):
        raise Unreached('switch_on_non_atom on %s' % fmt(w))
    m.jump(m.label())


@routine('switch_on_non_integer')
def switch_on_non_integer_32e0(m):
    """an INT: on (32e0, 1 word, HELD 65); a REFo to an INT: A[x] := it,
    the cell freed (32e0 2 words, HELD 422); anything else bound: to the
    label (32f4, HELD 386)"""
    w = m.A(m.x)
    v, refs = sderef(m, w)
    if v is None:
        raise Unreached('switch_on_non_integer on an unbound variable')
    if refs:
        if len(refs) == 1 and refs[0][0] == REFx and v[0] & ~1 == INT \
                and 'refx_mrb_off' not in pimf.INJECTED:
            m.setA(m.x, refx_value(v))
            return
        if len(refs) != 1 or refs[0][0] != REF or v[0] != INT:
            raise Unreached('switch_on_non_integer: chain %s to %s' % (refs, fmt(v)))
        m.setA(m.x, v)
        free_refo(m, refs[0])
        return
    if v[0] & ~1 == INT:
        return
    m.jump(m.label())


@routine('wait')
def wait_38c0(m):
    """bound: on (38d4, HELD 41); a REFo to a value: A[x] := it, the cell
    freed with R19's own tag (38c0, HELD 163)"""
    w = m.A(m.x)
    v, refs = sderef(m, w)
    if v is None:
        if 'wait_unbound_off' in pimf.INJECTED:
            raise Unreached('wait on an unbound variable')
        # F4 second milestone (ipl:boot/0 instruction 19, HELD 38d0 38fe
        # 38ff 38f0 -> 3a33-3a40): noted, to the alternative, as wait_atom
        note_suspension(m, refs[-1])
        return
    if refs:
        if len(refs) == 1 and refs[0][0] == REFx and v[0] & ~1 in (INT, ATOM, STRG) \
                and 'refx_mrb_off' not in pimf.INJECTED:
            m.setA(m.x, refx_value(v))      # other tags through a REFx NOT run
            return
        if len(refs) != 1 or refs[0][0] != REF:
            raise Unreached('wait: chain %s to %s' % (refs, fmt(v)))
        m.setA(m.x, v)
        free_refo(m, refs[0], m.R(0x19)[0])


@routine('wait_integer')
def wait_integer_39a0(m):
    """A[x] = {INT, c16}: on; otherwise the fail exit (HELD 44, 47)"""
    if m.c16 & 0x8000:
        raise Unreached('wait_integer: a negative constant')
    w = m.A(m.x)
    if w[0] & ~1 == REF:
        raise Unreached('wait_integer on a REF')
    if w != (INT, m.c16):
        fail_alt_plus1(m)


@routine('wait_nil')
def wait_nil_3980(m):
    w = m.A(m.x)
    if w != NIL:
        raise Unreached('wait_nil: fail arm not run (%s)' % fmt(w))


@routine('wait_atom')
def wait_atom_3960(m):
    """A[x] the atom: on; unbound (a REF to UNDF): noted, to the
    alternative (HELD 1150.3, 12 words: the higher goal after the slit
    switch); every other arm raises.  The register is the opcode's low
    bits and the atom the low 24 bits (setup.FORMS 'wait_atom' ('s_tag',
    'op'), as get_atom's; F4 second milestone: boot0 instruction 114,
    wait_atom[06] on A6, where the earlier runs had register 0)"""
    reg = m.x if 'wait_atom_reg_x' in pimf.INJECTED else m.cell[1] >> 24 & 31
    w = m.A(reg)
    if w[0] & ~1 == REF:
        v, refs = sderef(m, w)
        if v is None:
            note_suspension(m, refs[-1])
            return
        raise Unreached('wait_atom: through a REF to %s, not run' % fmt(v))
    if w != (ATOM, m.c24):
        raise Unreached('wait_atom: fail arm not run (%s)' % fmt(w))


# less_than, not_less_than: arith.py (F3 family (A))


@routine('string')
def string_3ad7(m):
    """A[y] := the length, A[z] := the element size, from the descriptor
    {CDESC, ..} (as pimm.Machine.string_length; HELD 43)"""
    w = m.A(m.x)
    if w[0] & ~1 != STRG:
        raise Unreached('string on %s' % fmt(w))
    t, v = m.M(w[1])
    if t != CDESC:
        raise Unreached('string: no descriptor')
    typ, words = (v >> 24) & 7, v & 0xffffff
    pad = (v >> 27) & (31 if typ == 0 else 3)
    if typ not in (0, 3, 4, 5):
        raise Unreached('string element type %d' % typ)
    size = 1 << typ if typ else 1
    n = words * (32 // size)
    m.setA(m.y, (INT, n - pad))
    m.setA(m.z, (INT, size))


@routine('switch_on_constant')
def switch_on_constant_2425(m):
    """a table of z pairs {constant, {INT, fail << 16 | off}} after the
    instruction; A[x] (an INT or ATOM held directly) found: R04 := the
    pair's second cell + off + 2; R03 := lc, the count left (z - 2 - i,
    0 at the last; 2420-246e, HELD 351, 356, 942)"""
    w = m.A(m.x)
    if w[0] & ~1 not in (INT, ATOM):
        raise Unreached('switch_on_constant on %s' % fmt(w))
    n = m.z
    for i in range(n):
        p = m.pc + 1 + 2 * i
        if m.M(p) == w:
            q = m.M(p + 1)
            m.setR(3, (INT, max(n - 2 - i, 0)))
            m.jump(p + 1 + sx16(q[1]) + 2)
            return
    raise Unreached('switch_on_constant: no match (the fail arm not run)')


@routine('switch_on_non_vector')
def switch_on_non_vector_2401(m):
    """two cells: a vector VECTn: A[y] := n, R02 := it, on to pc + 2;
    anything else held directly: to pc + 2 + the second cell; a REF to an
    unbound variable: noted
    (HELD 350, 413, 442, 1152)"""
    w = m.A(m.x)
    if w[0] & ~1 == REF:
        # F3 (C) continued (setup.X_TDAR_DEREF): the S stage's dereference;
        # unbound: 241a -> 24b1 A[x] := the last pointer, 3a34-3a40 noted
        # (HELD 1152); a REF to a bound word is not run
        v, refs = sderef(m, w)
        if v is None and 'sonv_ref_label' in pimf.INJECTED:
            m.jump(m.pc + 2 + sx16(m.M(m.pc + 1)[1]))   # injection: pimm.py's branch, no noting
            return
        if v is None:
            m.setA(m.x, refs[-1])
            note_suspension(m, refs[-1])
            return
        if not (len(refs) == 1 and refs[0][0] == REF and VECT0 + 2 <= v[0] <= VECT0 + 13) \
                or 'sonv_bound_ref_off' in pimf.INJECTED:
            raise Unreached('switch_on_non_vector through a REF to %s, not run' % fmt(v))
        # F4 second milestone (boot0 instruction 110): a single REFo to a
        # short vector: 2497-24a2 free the REFo's cell onto R19 (R19 :=
        # {REFo, cell}, the cell := the old head; pu.CANCEL_KEEP_MDR2_WORDS
        # 24a1, INFERENCE) and A[x] := the vector, then the vector arm (HELD)
        free_refo(m, refs[0])
        m.setA(m.x, v)
        w = v
    if VECT0 + 2 <= w[0] <= VECT0 + 13:
        m.setA(m.y, (INT, (w[0] - VECT0) >> 1))
        m.setR(2, w)
        m.jump(m.pc + 2)
        return
    if w[0] in (VECT0, VECT, VECT | 1):
        raise Unreached('switch_on_non_vector on %s' % fmt(w))
    m.jump(m.pc + 2 + sx16(m.M(m.pc + 1)[1]))
