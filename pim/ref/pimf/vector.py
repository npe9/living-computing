"""pimf: family (B) of docs/pu_fast_plan.md F3, the vector and string
built-ins.  See pimf.py for the labels.  First milestone (2026-12-06):
vector_element (the guard, 23:EE) and b_vector_element (the body, 22:CC).

Written from the built-ins' contracts, NOT from the held words (so the
compare with ref/pu is not circular):
  HELD-SOURCE  VPIM src/interpreter/klb_body_blt_struct.psl.c
               kblt_b_vector_element (308-486: A2 dereferenced, an integer
               >= 0, else the exception or the D-code suspension; A1
               dereferenced, a short or long vector, A2 below its size,
               else the exception; A3 := the element read by
               s_GetVectElementPosReg, its MRB put on (s_MRBonReg) and
               written back into the vector (s_PutVectElementPosReg); A4
               := A1), and src/structures/str_vector.psl.c 591-643
               (s_GetVectElementPosReg reads the element cell with
               s_ReadWithMRBor: "the MRB of vect_ptr_reg is added into
               dst_reg", line 599).  VPIM's guard file has no
               vector_element ("kblt_vector_element: deleted
               (1990.02.14)", klb_guard_blt_struct.psl.c 17): its guard
               built-ins take operands the instructions before have
               dereferenced and type-checked ("A1 is dereferenced and
               type-checked", the <PreCondition> of each), so the guard's
               contract here is the same read on a vector held directly
               and an integer index inside it.
  pimm.py      i_vector_element (a guard: taken() of the cell) and
               i_b_vector_element (taken(mark=True), r[w4] := the vector)
  HELD         every arm here is SYNTHETIC (ref/pu/synth_check.py, family
               (B); ref/pu/readme/family_b.md) and MODEL-STARTED: none
               counts as done until it is run at a shape the boot reaches.

Arms not run raise Unreached: an operand outside the precondition (the
held words go to the exception 1924 through 504e-5053: not run), an
unbound operand (the suspension), an element that is itself a reference
or an unbound variable in the body (below), a reference chain of two.

R03 (HELD-derived, labelled): the held 502e writes R03 := the vector's
size as 501a-5026 found it: for a short vector the word MDR2 holds
after 501c, the vector word's own tag with the value n (tag_to_value of
the vector, 'and f', '>> 1': INFERENCE that the tag is kept, as ALF 2
keeps it elsewhere); for a long vector the size cell {INT, n} itself.
Injection 'vect_r03_off'.
"""
import pimf
from pimf import routine, Unreached, fmt, INT, REF, UNDF, VDESC, VECT, VECT0, STRG, CDESC
from guards import sderef, free_refo

VECT1 = 0x12


def vector_parts(m, v):
    """(the first element's address, n) of a vector word, None if it is
    not a non-empty vector: a short vector {VECTn, body} (n 1..6, the
    tag VECT0 + 2n, MRB in bit 0), a long one {VECT, header} -> {VDESC,
    body}, {INT, n}, {INT, n} (pimm.py vsize / vbase; kbnheap.kl1)"""
    t = v[0] & ~1
    if t == VECT:
        h = m.M(v[1])
        if h[0] != VDESC:
            raise Unreached('%s: a long vector without its header (%s)' % (m.name, fmt(h)))
        n = m.M(v[1] + 1)
        if n[0] != INT:
            raise Unreached('%s: a long vector\'s size %s' % (m.name, fmt(n)))
        return h[1], n[1]
    if VECT0 + 2 <= t <= VECT0 + 12:
        return v[1], (t - VECT0) >> 1
    return None


def size_r03(m, v, n):
    """R03 after 502e (HELD-derived, see the header)"""
    if 'vect_r03_off' in pimf.INJECTED:
        return
    m.setR(3, (INT, n) if v[0] & ~1 == VECT else (v[0], n))


def mrb_on(w):
    """the word with its MRB on, for a pointer (LIST .. VECT, STRG,
    REF): integers and atoms are left as they are (pimm.py marked(),
    'nothing reads their bit'; VPIM's s_MRBonReg sets it on any word:
    the constants' bit is NOT compared here, their MRB-on cases are not
    run)"""
    return (w[0] | 1, w[1]) if 4 <= w[0] < 0x20 and w[0] & ~1 not in (UNDF, 0x0a) else w


def read_or(m, v, a):
    """s_GetVectElementPosReg: the element cell's word, the vector word's
    MRB ORed into its tag (str_vector.psl.c 599, 641; for a pointer, as
    mrb_on)"""
    e = m.M(a)
    if 'vect_no_mrb_or' in pimf.INJECTED or not v[0] & 1:
        return e
    return mrb_on(e)


@routine('vector_element')
def vector_element_5011(m):
    """guard vector_element(V = A[x], I = A[y], ^E = A[z]): V a vector held
    directly, I an integer inside it: A[z] := the element (read with V's
    MRB ORed in, nothing written), the next instruction.  SYNTHETIC."""
    v, i = m.A(m.x), m.A(m.y)
    parts = vector_parts(m, v)
    if parts is None or i[0] != INT:
        raise Unreached('vector_element(%s, %s): outside the precondition (the exception)'
                        % (fmt(v), fmt(i)))
    base, n = parts
    if not i[1] < n:
        raise Unreached('vector_element: index %d of %d (the exception)' % (i[1], n))
    size_r03(m, v, n)
    m.setA(m.z, read_or(m, v, base + i[1]))


def second_w4(m):
    """the second cell's first byte, the fourth register (VPIM's layout:
    "A3 | A4 | don't care", klb_body_blt_struct.psl.c 263-268; pimm.py
    i_b_vector_element's w4).  Injection 'w4_second_byte'."""
    v = m.M(m.pc + 1)[1]
    return v >> 16 & 255 if 'w4_second_byte' in pimf.INJECTED else v >> 24


def body_operand(m, n, pos):
    """a body's operand dereferenced by the @(rN) subroutine 0d87 / 0d88,
    which load R03 := the operand's position (EM2 1 / 2) at their first
    word whatever the operand (HELD-derived: 0d87 / 0d88; VPIM's
    D_WorkExcepArgPos, as arith.int_operand_y; injection 'r03_pos_off'):
    held directly, or through one REFo (its cell onto R19 with VECT1o,
    R03 := the position; as set_vector_element HELD 429 / 610 and family
    (A)'s int_operand_y), or through one REFx (nothing freed)"""
    w = m.A(n)
    if 'r03_pos_off' not in pimf.INJECTED:
        m.setR(3, (INT, pos))
    if w[0] & ~1 not in (REF, UNDF):
        return w
    v, refs = sderef(m, w)
    if v is None or len(refs) != 1:
        raise Unreached('%s: operand %s (unbound, or a chain)' % (m.name, fmt(w)))
    if refs[0][0] == REF:
        free_refo(m, refs[0], VECT1)
        return v
    # through a REFx the value is shared: its MRB on (PDSS
    # emulator/deref.c SetAll(reg, .., MRBON), pimm.py deref)
    return v if 'refx_no_mrb' in pimf.INJECTED else mrb_on(v)


@routine('b_vector_element')
def b_vector_element_5000(m):
    """two cells (w4 in the second): b_vector_element(V = A[x], I = A[y],
    ^E = A[z], ^V1 = A[w4]): V and I dereferenced (x first); I an integer
    in 0 .. n-1: the element read with V's MRB ORed, its MRB put on,
    written back into the cell; A[z] := it, A[w4] := V.  SYNTHETIC."""
    w4 = second_w4(m)
    v = body_operand(m, m.x, 1)
    i = body_operand(m, m.y, 2)
    parts = vector_parts(m, v)
    if parts is None or i[0] != INT:
        raise Unreached('b_vector_element(%s, %s): the exception' % (fmt(v), fmt(i)))
    base, n = parts
    if not i[1] < n:
        raise Unreached('b_vector_element: index %d of %d (the exception)' % (i[1], n))
    e = read_or(m, v, base + i[1])
    if e[0] & ~1 in (REF, UNDF) or e[0] in (0x0a, 0x0b, 0x28):
        raise Unreached('b_vector_element: the element %s, not run' % fmt(e))
    if 'vect_no_mrb_on' not in pimf.INJECTED:
        e = mrb_on(e)
        m.setM(base + i[1], e)
    size_r03(m, v, n)
    m.setA(m.z, e)
    m.setA(w4, v)
    end_two_cells(m)


def end_two_cells(m):
    """a two-cell body's end: the end word writes R04 := the next + 1
    (5006 / 3aeb, the END_WORD_R04 form, as guards.fail_alt_plus1)"""
    m.setR(4, (pimf.COD, m.pc + 3))
    m.npc = m.pc + 2


def string_parts(m, w):
    """(element size in bits, n) of a string word, from its descriptor
    {CDESC, pad << 27 | type << 24 | words} (pimm.py string_length; the
    same reading as guards.string_3ad7, HELD 43)"""
    t, v = m.M(w[1])
    if t != CDESC:
        raise Unreached('%s: a string without its descriptor' % m.name)
    typ, words = (v >> 24) & 7, v & 0xffffff
    pad = (v >> 27) & (31 if typ == 0 else 3)
    if typ not in (0, 3, 4, 5):
        raise Unreached('%s: string element type %d' % (m.name, typ))
    size = 1 << typ if typ else 1
    return size, words * (32 // size) - pad


@routine('b_string')
def b_string_3adb(m):
    """two cells (w4 in the second): body string(S = A[x], ^Length = A[y],
    ^ElementSize = A[z], ^NewString = A[w4]) (PIMOS manual e-builtin.tex
    844; VPIM kblt_b_string_length_element_size, klb_body_blt_struct.psl.c
    696-760): S dereferenced, a string: A[y] := its length, A[z] := its
    element size, A[w4] := S.  VPIM's f_CopyStringMRB (a string with its
    MRB on) is NOT run here: Unreached.  SYNTHETIC."""
    w4 = second_w4(m)
    s = body_operand(m, m.x, 1)
    if s[0] & ~1 != STRG:
        raise Unreached('b_string of %s: the exception' % fmt(s))
    if s[0] & 1:
        raise Unreached('b_string: a string with its MRB on (f_CopyStringMRB) not run')
    size, n = string_parts(m, s)
    m.setA(m.y, (INT, n))
    m.setA(m.z, (INT, size))
    m.setA(w4, s)
    # 3ae9 writes R04 := the next instruction (R04 + 1), a word before
    # the end: the plain next pc (not the END_WORD_R04 form)
    m.jump(m.pc + 2)


# -- put_vector_N, the sizes the boot's run did not take (1, 2, 5, 6) --------
# VPIM's allocation by size (src/structures/str_vector.psl.c 243-275,
# s_AllocVect1 .. 6: VECT1 b_Alloc1, VECT2 b_Alloc2, VECT3 / 4 b_Alloc4,
# VECT5 / 6 b_Alloc8; HELD-SOURCE): a one-cell record off the one-cell free
# list (R19, fvp), a two-cell one off the two-cell list (R1a, as put_list),
# the others off the sized lists.  PIM/m keeps a head per size at (10 : n)
# (pimf.popn, HELD for 3 and 4 at u3e 1, 449); 5 and 6 off their own heads
# (10 : 5) / (10 : 6) is INFERENCE from 3 / 4.  The cells are not written
# (the write_* instructions after fill them).  SYNTHETIC: every arm here.
_PUT_VECTOR_N = pimf.ROUTINES['put_vector_N']


def _pop_list(m, reg):
    h = m.R(reg)
    c = h[1]
    nxt = m.M(c)
    if nxt[0] == pimf.ATOM:
        raise Unreached('put_vector_N[%02x]: R%02x empty, the refill not modelled' % (m.fam, reg))
    m.setR(reg, nxt)
    return c


@routine('put_vector_N')
def put_vector_N_famb(m):
    """put_vector_N[n] x for n 1, 2, 5, 6 (the rest: pimf.put_vector_N):
    A[x] and R02 := {VECTn, the record}"""
    n = m.fam
    if n not in (1, 2, 5, 6) or 'famb_put_vector_off' in pimf.INJECTED:
        return _PUT_VECTOR_N(m)
    if n == 1:
        # injection 'pv1_r1a': the one-cell record off the two-cell list
        c = _pop_list(m, 0x1a if 'pv1_r1a' in pimf.INJECTED else 0x19)
    elif n == 2:
        c = _pop_list(m, 0x1a)
    else:
        # injection 'pv56_head8': VPIM's sharing, 5 / 6 off the eight-cell head
        c = m.popn(8 if 'pv56_head8' in pimf.INJECTED else n)
    w = (VECT0 + 2 * n, c)
    m.setA(m.x, w)
    m.setR(2, w)
