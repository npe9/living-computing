"""pimf: family (B) of docs/pu_fast_plan.md F3, the vector and string
built-ins.  See pimf.py for the labels.  First milestone (2026-12-06):
vector_element (the guard, 23:EE) and b_vector_element (the body, 22:CC).
Second milestone (2026-12-06): string_element (the guard) and
b_string_element (the body), from VPIM's s_GetStringElement and pimm.py.
Third milestone (2026-12-06): new_string, set_string_element's copy of an
MRB-on string, vector (the guard) and b_vector (the body).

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
from pimf import routine, Unreached, fmt, INT, REF, REFx, UNDF, VDESC, VECT, VECT0, STRG, CDESC
from guards import sderef, free_refo, fail_alt_plus1
from state import MHOOK, FLT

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
    return (w[0] | 1, w[1]) if 4 <= w[0] < 0x20 and w[0] & ~1 not in (UNDF, 0x0a, 0x0c) else w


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
    e = m.M(base + i[1])
    if not v[0] & 1 and e[0] == REF and 'velem_deref_free_off' not in pimf.INJECTED:
        c = m.M(e[1])
        if c[0] & ~1 not in (REF, UNDF, pimf.HOOK, MHOOK, pimf.MGHOK):
            # F4 sixteenth milestone (OBSERVED, ipl:boot/0 past 202, decision
            # 21's OURS uni_v body at 21d: element 1 of a VECT2o, a REFo to
            # a VECT5o; HELD 15 words 5011 501a-5020 502d-502e 4d70-4d78
            # 0df0 0df6 0e0d 0dfb 502f 5012-5013, 0e0d's W1d the scout's
            # twin, INFERENCE): the element dereferenced in place: the REFo's
            # cell freed (R19 := {VECT1o, cell}), the element cell := the
            # value, A[z] := it.  A chain, an unbound element, an MRB-on
            # vector NOT run.  Injection 'velem_deref_free_off'
            # (a value with its MRB on: the cell kept, rows 0e03; OBSERVED
            # ipl:boot/0 199350068, a STRGx.  Injection 'velem_mrb_kept_off')
            if not (c[0] < 0x20 and c[0] & 1) or 'velem_mrb_kept_off' in pimf.INJECTED:
                free_refo(m, e, 0x12)
            # (an INTx: its MRB dropped, 0e04: 199706992; injection 'velem_intx_off')
            if c[0] in (INT | 1, pimf.ATOM | 1) and 'velem_intx_off' not in pimf.INJECTED:
                c = (c[0] & ~1, c[1])
            m.setM(base + i[1], c)
            m.setA(m.z, c)
            return
        c2 = m.M(c[1]) if c[0] == REF else None
        if c2 is not None and c2[0] & ~1 not in (REF, UNDF, pimf.HOOK, MHOOK, pimf.MGHOK) \
                and not (c2[0] < 0x20 and c2[0] & 1) and 'velem_chain2_value_off' not in pimf.INJECTED:
            # (two REFo to a value: both cells freed in chain order, 0df7
            # then 0dfb, the element and A[z] := the value; F4 thirty-third
            # milestone, OBSERVED ipl:boot/0 199350675, HELD 26 words.
            # Injection 'velem_chain2_value_off')
            free_refo(m, e, 0x12)
            free_refo(m, c, 0x12)
            m.setM(base + i[1], c2)
            m.setA(m.z, c2)
            return
        # (an unbound or hooked end the same: 199356495, 199378510, HELD 25
        # words; injection 'velem_chain2_var_off')
        if c[0] == REF and (m.M(c[1])[0] == pimf.MGHOK
                            or m.M(c[1])[0] & ~1 in (UNDF, pimf.HOOK, MHOOK)
                            and 'velem_chain2_var_off' not in pimf.INJECTED) and 'velem_chain2_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 199282954, two
            # REFo to a merger's input, HELD 25 words .. 0df6 0e00 0df7-0dfa
            # 0e12 ..): the first cell freed ({VECT1o, cell}), the element
            # and A[z] := the second REFo.  Other ends NOT run.  Injection
            # 'velem_chain2_off' (the REFo read as it stands)
            free_refo(m, e, 0x12)
            m.setM(base + i[1], c)
            m.setA(m.z, c)
            return
    if not v[0] & 1 and e[0] == REF | 1 and 'velem_refx_int_off' not in pimf.INJECTED:
        c = m.M(e[1])
        # (an ATOM the same: 199302310; injection 'velem_refx_atom_off')
        if c[0] & ~1 == pimf.ATOM and 'velem_refx_atom_off' not in pimf.INJECTED:
            m.setM(base + i[1], (pimf.ATOM, c[1]))
            m.setA(m.z, (pimf.ATOM, c[1]))
            return
        if c[0] & ~1 == INT:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 199285654, a
            # REFx to an INT, HELD 21 words .. 4d7b 0df3 0e35 0e36 0e24 ..):
            # the element and A[z] := {INTo, n}, nothing freed.  Injection
            # 'velem_refx_int_off' (the REFx read as it stands)
            m.setM(base + i[1], (INT, c[1]))
            m.setA(m.z, (INT, c[1]))
            return
    if 'velem_walk_off' not in pimf.INJECTED and (
            v[0] & 1 and (e[0] & ~1 == REF or pimf.LIST <= e[0] < 0x20)
            or not v[0] & 1 and e[0] == REF | 1):
        # F4 thirty-third milestone: an MRB-on vector's element, read as
        # set_vector_element's copy reads it (4d70-4d7b, 5018 3df6 3df7
        # 5019), and the cell := it, MRB on (OBSERVED ipl:boot/0 199505221 a
        # VECT2o, 199505557 a REFx to one); an MRB-off vector's REFx to a
        # pointer the same without 5018 (199504989).  Injection
        # 'velem_walk_off' (the word as it stands)
        from structs import sve_copy_element
        w = sve_copy_element(m, e)
        if w is not None:
            m.setM(base + i[1], w)
            m.setA(m.z, w)
            return
    if v[0] & 1 and e[0] == REF and m.M(e[1])[0] == UNDF \
            and 'velem_x_unbound_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED on the MODEL-STARTED segment
        # 455 only, boot0's D-code goal 227: a VECT2x's element a REFo to an
        # unbound variable, HELD 25 words .. 0df6 0e12 502f 5012 5018 3df6
        # 3df7 3e00 5019): the pointer marked (3e00 {REFx, ..}) in the cell
        # and in A[z].  Injection 'velem_x_unbound_off'
        m.setM(base + i[1], (REF | 1, e[1]))
        m.setA(m.z, (REF | 1, e[1]))
        return
    m.setA(m.z, read_or(m, v, base + i[1]))


def second_w4(m):
    """the second cell's first byte, the fourth register (VPIM's layout:
    "A3 | A4 | don't care", klb_body_blt_struct.psl.c 263-268; pimm.py
    i_b_vector_element's w4).  Injection 'w4_second_byte'."""
    v = m.M(m.pc + 1)[1]
    return v >> 16 & 255 if 'w4_second_byte' in pimf.INJECTED else v >> 24


def body_operand(m, n, pos, prior=()):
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
    if v is not None and len(refs) == 2 and refs[0][0] == REFx \
            and (refs[1][0] == REF or 'two_refx_off' not in pimf.INJECTED) \
            and 'two_ref_off' not in pimf.INJECTED:
        # F4 second milestone, decision 9 (ipl:boot/0 instruction 3,
        # predicate_to_code's Module: a REFx to a REFo to the module; HELD
        # 0d87 0d8e 0d8f 0d9c 0da0 0d9c 0da3): the chain followed, nothing
        # freed (the path is shared: a REFx first), the value as for one
        # REFx.  (REFx, REFx the same, 0da1 for 0da0: F4 thirty-third
        # milestone, OBSERVED ipl:boot/0 191749951; injection
        # 'two_refx_off'.)  Other two-reference chains NOT run.
        return mrb_on(v)
    if v is not None and len(refs) > 2 and all(r[0] == REFx for r in refs) \
            and 'many_refx_off' not in pimf.INJECTED:
        # (0da1 once per REFx; 199338747, HELD nine; injection 'many_refx_off')
        return mrb_on(v)
    if v is None:
        # owner decision 25 (F4 eighteenth milestone): the shared
        # suspension 0dd9 -> 4d80 (bodies.body_builtin_suspend)
        import bodies
        bodies.body_builtin_suspend(m, w, refs, pos, prior)
    if len(refs) > 1 and all(r[0] == REF for r in refs) and v[0] < 0x20 and not v[0] & 1 \
            and 'bo_chain2_off' not in pimf.INJECTED:
        # (two REFo to an MRB-off value: the cells freed in chain order,
        # 0d93, 0d95; F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 200189690, HELD 0d8f 0d90 0dc0 0d93 0d94 0dd0 0d95.  Injection
        # 'bo_chain2_off')
        for r in refs[:-1]:
            free_refo(m, r, VECT1)
        refs = refs[-1:]
    if len(refs) != 1:
        raise Unreached('%s: operand %s (unbound, or a chain)' % (m.name, fmt(w)))
    if refs[0][0] == REF and v[0] < 0x20 and v[0] & 1 and 'bo_refo_mrb_on_off' not in pimf.INJECTED:
        # F4 twenty-third milestone (OBSERVED MODEL-STARTED f4_segments
        # 67565 / 69924, new_string's operand a REFo to an INTx; 0dc4 read
        # as ADF 3, f4_count 'nstr_adf3_0dc4'): an MRB-on value through one
        # REFo: the value, the cell kept (it is shared).  Injection
        # 'bo_refo_mrb_on_off' (freed as an MRB-off one)
        return v
    if refs[0][0] == REF and v[0] in (0x26, 0x27) and 'bo_refo_code_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: a code or a module address the same (the
        # dereference's rows 13 / 3 of TGT column 5: 0dd3 / 0dc3 return, no
        # R19 write), as guards.kept's COD.  OBSERVED on synth_code's
        # predicate_to_code case 20 (a MOD) only; NOT met on ipl:boot/0.
        # Injection 'bo_refo_code_off' (the cell freed)
        return v
    if refs[0][0] == REF:
        free_refo(m, refs[0], VECT1)
        return v
    # through a REFx the value is shared: its MRB on (PDSS
    # emulator/deref.c SetAll(reg, .., MRBON), pimm.py deref)
    return v if 'refx_no_mrb' in pimf.INJECTED else mrb_on(v)


# b_vector_element's element tags reached through a REFo in an MRB-on
# vector (F4 twenty-third milestone, ipl:boot/0 555246 INTo, 555362 STRGo,
# 555447 LISTo, 555517 VECT2o)
BVE_REFO_RUN = {INT, STRG, pimf.LIST, VECT0 + 4}
# F4 twenty-eighth milestone (OBSERVED ipl:boot/0 14251402, a VECT2x's
# element a REFo to a VECT3o, HELD 36 words .. 0df6 0e0b 0dfb 502f 5003
# 3df6 3df7 3e0b 5004-5006): the same arm, VECT3x into the cell.
# Injection 'bve_refo_vect3_off'
BVE_REFO_VECT3 = VECT0 + 6
# F4 thirty-second milestone (OBSERVED ipl:boot/0 58619151, a VECT2x's
# element a REFo to a VECT4o {18, e01a14cf}, HELD 36 words 5000 0d87 0d8e
# 0d91 0d92 5001 0d88 0d8e 0d91 5002 501a-501f 5020 5021 502d 502e
# 4d70-4d73 4d78 0df0 0df6 0e0c 0dfb 502f 5003 3df6 3df7 3e0c 5004-5006):
# the same arm, 0dfb frees the REFo's cell onto R19, 5004 writes VECT4x
# {19, e01a14cf} into the element cell.  INFERENCE (one case).  Injection
# 'bve_refo_vect4_off'
BVE_REFO_VECT4 = VECT0 + 8
# F4 thirty-second milestone (OBSERVED ipl:boot/0 62663362, a VECT2x's
# element a REFo to the empty vector {VECT0o, 0} (new_vector of size 0),
# HELD 36 words .. 4d78 0df0 0df6 0e02 0dfb 502f 5003 3df6 3df7 3e02
# 5004-5006: the INTo / FLT rows 0e02 / 3e02, not 0e08): the REFo's cell
# freed onto R19, the element := {VECT0o, 0} as it is (MRB off).
# INFERENCE (one case).  Injection 'bve_refo_vect0_off'
BVE_REFO_VECT0 = VECT0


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
    raw = m.M(base + i[1])
    if v[0] & 1 and raw[0] == REF and (m.M(raw[1])[0] in BVE_REFO_RUN or m.M(raw[1])[0] == BVE_REFO_VECT3
                                         and 'bve_refo_vect3_off' not in pimf.INJECTED
                                         # (a VECT1o: F4 twenty-eighth, OBSERVED ipl:boot/0
                                         # 17629360 with f4_count's 0e09 reading
                                         # bve_elem_vect1_w1d; injection 'bve_refo_vect1_off')
                                         or m.M(raw[1])[0] == VECT0 + 2
                                         and 'bve_refo_vect1_off' not in pimf.INJECTED
                                         or m.M(raw[1])[0] == BVE_REFO_VECT4
                                         and 'bve_refo_vect4_off' not in pimf.INJECTED
                                         or m.M(raw[1])[0] == BVE_REFO_VECT0
                                         and 'bve_refo_vect0_off' not in pimf.INJECTED) \
            and 'bve_refo_atomic_off' not in pimf.INJECTED:
        # F4 twenty-third milestone (OBSERVED ipl:boot/0 555246, an MRB-on
        # vector whose element is a REFo to an INTo, HELD 37 words; 555362
        # STRGo, 555447 LISTo): the element cell := the value (a pointer
        # with its MRB on, an INT as it is), the REFo's cell freed onto R19
        # stamped VECT1o (0dd0's 'R19 <- {VECT1o, MAR1}', as
        # body_operand's), A[z] := the same value.  Injection
        # 'bve_refo_atomic_off' (the old raise)
        t = m.M(raw[1])
        if t[0] in (STRG, pimf.LIST, VECT0 + 2, VECT0 + 4, BVE_REFO_VECT3, BVE_REFO_VECT4):
            t = mrb_on(t)
        m.setM(base + i[1], t)
        free_refo(m, raw, VECT1)
        size_r03(m, v, n)
        m.setA(m.z, t)
        m.setA(w4, v)
        end_two_cells(m)
        return
    if v[0] & 1 and raw[0] == REF and m.M(raw[1])[0] in (INT | 1, pimf.ATOM | 1) \
            and 'bve_refo_atomicx_off' not in pimf.INJECTED:
        # F4 twenty-fifth milestone (OBSERVED ipl:boot/0 1030003, an
        # MRB-on VECT2x whose element is a REFo to an ATOMx, HELD 35 words
        # 5000-5002 501a-5021 502d 502e 4d70-4d73 4d78 0df0 0df6 0e05 502f
        # 5003 3df6 3df7 3e02 5004-5006): 0e05 'XR <- MDR1' stamped ATOMo
        # (TGIF 2): the element cell := the value with its MRB off, nothing
        # freed (the value's MRB on: shared), A[z] := it.  Injection
        # 'bve_refo_atomicx_off' (the old raise)
        t = m.M(raw[1])
        t = (t[0] & ~1, t[1])
        m.setM(base + i[1], t)
        size_r03(m, v, n)
        m.setA(m.z, t)
        m.setA(w4, v)
        end_two_cells(m)
        return
    if raw[0] == REF and m.M(raw[1])[0] == REF and (
            m.M(m.M(raw[1])[1])[0] == pimf.ATOM
            # F4 thirty-first milestone (OBSERVED ipl:boot/0 46034198, an
            # MRB-on VECT2x's element a chain of two REFo to a FLT {30,
            # bf800000}, HELD 41 words .. 4d70-4d73 4d78 0df0 0df6 0e00
            # 0df7-0dfa 0e02 0dfb 502f 5003 3df6 3df7 3e02 5004-5006: 0e02
            # the row string_operation's INTo takes): the same as the
            # ATOMo's, both cells freed.  INFERENCE (one case; an INTo by
            # the same row NOT run).  Injection 'bve_refo2_flt_off'
            or m.M(m.M(raw[1])[1])[0] == FLT and 'bve_refo2_flt_off' not in pimf.INJECTED
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 165397555 and
            # 165397682, an MRB-on VECT2x's element a chain of two REFo to a
            # STRGo, HELD 41 words .. 4d70-4d73 4d78 0df0 0df6 0e00 0df7-0dfa
            # 0e10 0dfb 502f 5003 3df6 3df7 3e10 5004-5006): both cells freed
            # as the ATOMo's, the string with its MRB on (3e10 'MDR1, W1d <-
            # {STRGx, MDR1}', mekbn rtl) into the element and A[z].
            # INFERENCE.  Injection 'bve_refo2_strg_off'
            or v[0] & 1 and m.M(m.M(raw[1])[1])[0] == STRG
            and 'bve_refo2_strg_off' not in pimf.INJECTED) \
            and 'bve_refo2_off' not in pimf.INJECTED:
        # F4 twenty-third milestone (OBSERVED ipl:boot/0 556295, an MRB-on
        # VECT2x's element a chain of two REFo to an ATOMo, HELD 41 words):
        # the element cell := the atom, both REFo cells freed in chain
        # order (VECT1o), A[z] := the atom.  Injection 'bve_refo2_off'
        t1 = m.M(raw[1])
        t = m.M(t1[1])
        if t[0] == STRG:
            t = mrb_on(t)
        m.setM(base + i[1], t)
        free_refo(m, raw, VECT1)
        free_refo(m, t1, VECT1)
        size_r03(m, v, n)
        m.setA(m.z, t)
        m.setA(w4, v)
        end_two_cells(m)
        return
    if v[0] & 1 and raw[0] == REFx and m.M(raw[1])[0] in (UNDF, 0x0a, 0x0b, 0x0c, 0x28) \
            and 'bve_refx_var_off' not in pimf.INJECTED:
        # (a REFx to a variable, a merger's input: handed back as it is; F4
        # thirty-third milestone, OBSERVED ipl:boot/0 199896202, HELD 37
        # words .. 4d7b 0df3 0e35 0e36 0e32 502f .. 3e01 5004-5006.
        # Injection 'bve_refx_var_off')
        m.setM(base + i[1], raw)
        size_r03(m, v, n)
        m.setA(m.z, raw)
        m.setA(w4, v)
        end_two_cells(m)
        return
    if v[0] & 1 and raw[0] == REFx and 'bve_refx_atomic_off' not in pimf.INJECTED:
        ev, erefs = sderef(m, raw)
        if ev is not None and all(r[0] == REFx for r in erefs) and ev[0] & ~1 in (INT, pimf.ATOM):
            # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 14421869, an
            # MRB-on VECT2x whose element is a REFx to an ATOMx, HELD 36
            # words .. 4d70-4d73 4d7b 0df3 0e35 0e36 0e25 502f 5003 3df6
            # 3df7 3e02 5004-5006): the element cell := the value with its
            # MRB off, nothing freed, A[z] := the same (as through a REFo
            # then REFx, above).  INFERENCE (one case).  Injection
            # 'bve_refx_atomic_off'
            t = (ev[0] & ~1, ev[1])
            m.setM(base + i[1], t)
            size_r03(m, v, n)
            m.setA(m.z, t)
            m.setA(w4, v)
            end_two_cells(m)
            return
    if v[0] & 1 and raw[0] == REF and 'bve_refo_refx_unbound_off' not in pimf.INJECTED:
        # (a HOOKx at the end as an unbound variable: F4 twenty-eighth
        # milestone, OBSERVED ipl:boot/0 15187893, one REFo to a HOOKx, the
        # same 35 words; injection 'bve_refo_hookx_off')
        ev, erefs = sderef(m, raw, hooked=() if 'bve_refo_hookx_off' in pimf.INJECTED else (0x0b,))
        # (one REFo, the variable its cell: F4 twenty-eighth milestone,
        # OBSERVED ipl:boot/0 15187528, an MRB-on VECT1x, HELD 35 words ..
        # 4d78 0df0 0df6 0e12 502f 5003 3df6 3df7 3e00 5004-5006: the same,
        # {REFx, the variable}; injection 'bve_refo_unbound_off')
        if ev is None and (len(erefs) >= 2 or len(erefs) == 1 and 'bve_refo_unbound_off' not in pimf.INJECTED) \
                and all(r[0] == REFx for r in erefs[1:]):
            # F4 twenty-seventh milestone (OBSERVED ipl:boot/0 13474774, an
            # MRB-on VECT2x whose element is a REFo, then five REFx, to an
            # unbound variable, HELD 54 words 5000-5002 501a-502e 4d70-4d78
            # 0df0 0df6 0e01, the marking dereference 0e35 0e36 0e21 x5,
            # 0e32, 502f 5003 3df6 3df7 3e01 5004-5006): the element cell
            # := {REFx, the variable} (the last reference, MRB on: shared),
            # nothing freed, A[z] := the same.  INFERENCE (one case).
            # Injection 'bve_refo_refx_unbound_off' (the old raise)
            t = (REFx, erefs[-1][1])
            m.setM(base + i[1], t)
            size_r03(m, v, n)
            m.setA(m.z, t)
            m.setA(w4, v)
            end_two_cells(m)
            return
        if ev is not None and len(erefs) >= 2 and all(r[0] == REFx for r in erefs[1:]) \
                and ev[0] & ~1 in (INT, pimf.ATOM) and 'bve_refo_refx_atomic_off' not in pimf.INJECTED:
            # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 14250643, an
            # MRB-on VECT3x whose element is a REFo, then three REFx, to an
            # ATOMx, HELD 47 words 5000-5002 501a-502e 4d70-4d78 0df0 0df6
            # 0e01, 0e35 0e36 0e21 x3, 0e35 0e36 0e25, 502f 5003 3df6 3df7
            # 3e02 5004-5006): the element cell := the value with its MRB
            # off, nothing freed, A[z] := the same (as bve_refo_atomicx's
            # 3e02 and the REFx walk of bve_refo_refx_unbound's).
            # INFERENCE (one case).  Injection 'bve_refo_refx_atomic_off'
            t = (ev[0] & ~1, ev[1])
            m.setM(base + i[1], t)
            size_r03(m, v, n)
            m.setA(m.z, t)
            m.setA(w4, v)
            end_two_cells(m)
            return
        if ev is None and len(erefs) == 2 and erefs[1][0] == REF \
                and 'bve_refo2_unbound_off' not in pimf.INJECTED:
            # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 13478943, an
            # MRB-on VECT2x whose element is a chain of two REFo to an
            # unbound variable, HELD 40 words 5000-5002 501a-5021 502d 502e
            # 4d70-4d73 4d78 0df0 0df6 0e00 0df7-0dfa 0e12 502f 5003 3df6
            # 3df7 3e00 5004-5006): the first REFo's cell freed onto R19
            # (0df7: the cell := R19's word, R19 := {VECT1o, cell}), the
            # element cell := {REFx, the variable} (the last reference, MRB
            # on: shared), A[z] := the same.  INFERENCE (one case).
            # Injection 'bve_refo2_unbound_off' (the old raise)
            free_refo(m, raw, VECT1)
            t = (REFx, erefs[-1][1])
            m.setM(base + i[1], t)
            size_r03(m, v, n)
            m.setA(m.z, t)
            m.setA(w4, v)
            end_two_cells(m)
            return
    if raw[0] & ~1 == REF and 'bve_rows_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199331431 REFx REFx
        # INTx, 199331458 REFo LISTo, 199333257 REFo to a variable, 199334381
        # REFo ATOMo, each on an MRB-off vector; HELD 4d70's walk and 3df7's
        # rows as the arms above on an MRB-on one): each REFo whose next word
        # has its MRB off is freed ({VECT1o, cell}), the walk's REFx free
        # nothing; the element and A[z] := {REFx, the variable}, an atomic
        # value with its MRB off, or a pointer with its MRB on.  INFERENCE
        # for a chain not listed.  Injection 'bve_rows_off' (the old raise)
        ev, erefs = sderef(m, raw, hooked=(0x0a, 0x0b, 0x0c, 0x28))
        if ev is not None and ev[0] == 0x26 and raw[0] == REF and len(erefs) == 1 \
                and 'bve_refo_code_off' not in pimf.INJECTED:
            # (a REFo to a code: 199976394, HELD .. 0e13 502f 5003 3df6 3df7
            # 3e13 ..: the code, nothing freed; injection 'bve_refo_code_off')
            m.setM(base + i[1], ev)
            size_r03(m, v, n)
            m.setA(m.z, ev)
            m.setA(w4, v)
            end_two_cells(m)
            return
        if ev is None or ev[0] < 0x20:
            words = erefs[1:] + [ev if ev is not None else (REFx, 0)]
            for r, nx in zip(erefs, words):
                if r[0] != REF or nx[0] & 1:
                    break
                free_refo(m, r, VECT1)
            t = (REFx, erefs[-1][1]) if ev is None else (ev[0] & ~1, ev[1]) \
                if ev[0] & ~1 in (INT, pimf.ATOM) or ev == (VECT0, 0) and 'bve_refo_empty_off' not in pimf.INJECTED \
                else mrb_on(ev)     # ({} as it is, 3e02: 199976421; 'bve_refo_empty_off')
            m.setM(base + i[1], t)
            size_r03(m, v, n)
            m.setA(m.z, t)
            m.setA(w4, v)
            end_two_cells(m)
            return
    e = read_or(m, v, base + i[1])
    if e[0] & ~1 in (REF, UNDF) or e[0] in (0x0a, 0x0b, 0x0c, 0x28):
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
    if s[0] & 1 and 'b_string_mrb_off' in pimf.INJECTED:
        # (F4 thirty-third milestone, OBSERVED ipl:boot/0 199400217, HELD 18
        # words 3adb 0d87 0d8e 0d91 0d92 3adc 3add 3ae1-3aeb: the same words
        # as with its MRB off, no copy: A[w4] := the string as held, its MRB
        # on.  VPIM's f_CopyStringMRB has no counterpart in the held words.
        # Injection 'b_string_mrb_off' (the old raise))
        raise Unreached('b_string: a string with its MRB on (f_CopyStringMRB) not run')
    size, n = string_parts(m, s)
    m.setA(m.y, (INT, n))
    m.setA(m.z, (INT, size))
    m.setA(w4, s)
    # 3ae9 writes R04 := the next instruction (R04 + 1), a word before
    # the end: the plain next pc (not the END_WORD_R04 form)
    m.jump(m.pc + 2)


# -- string_element / b_string_element (second milestone, 2026-12-06) -------
# The element, from the contract (NOT the held words): VPIM
# src/structures/str_string.psl.c s_GetStringElement 707-748 (the word
# pos / per-word + 1 past the descriptor, shifted right by (per-word - 1 -
# pos mod per-word) x size, masked to the size, INT with the MRB off,
# b_SetImmTypeMRBoff 747), and pimm.py string_element (element 0 the top
# of the first word).  HELD-SOURCE.
def string_elem(m, s, i):
    """the element i of the string word s, None when i is outside it
    (unsigned: a negative index is outside)"""
    size, n = string_parts(m, s)
    if not i < n:
        return None
    if 'str_elem_low_first' in pimf.INJECTED:      # the injection: element 0 at the bottom
        per = 32 // size
        return (m.M(s[1] + 1 + i // per)[1] >> (size * (i % per))) & ((1 << size) - 1)
    per = 32 // size
    w = m.M(s[1] + 1 + i // per)[1]
    return (w >> (32 - size * (i % per + 1))) & ((1 << size) - 1)


@routine('string_element')
def string_element_5058(m):
    """guard string_element(S = A[x], I = A[y], ^E = A[z]): S a string,
    I an integer index inside it: A[z] := {INT, the element}, the next
    instruction; otherwise the guard fails (pimm.py i_string_element:
    'anything but a string and a position inside it fails the guard').
    VPIM's guard (klb_guard_blt_struct.psl.c kblt_string_element 179-210)
    has the same read with the operands dereferenced and type-checked as
    its precondition, so the contract is taken for operands held
    directly; a REF operand is outside it: Unreached.  The fail exit is
    R04 := R11 + 1 (guards.fail_alt_plus1, the END_WORD_R04 form).
    SYNTHETIC."""
    s, i = m.A(m.x), m.A(m.y)
    for w in (s, i):
        if w[0] & ~1 in (REF, UNDF):
            raise Unreached('string_element: operand %s outside the precondition' % fmt(w))
    e = None
    if s[0] & ~1 == STRG and i[0] & ~1 == INT:
        e = string_elem(m, s, i[1])
    if e is None:
        fail_alt_plus1(m)
        return
    m.setA(m.z, (INT, e))


@routine('b_string_element')
def b_string_element_505c(m):
    """two cells (w4 in the second): b_string_element(S = A[x], I = A[y],
    ^E = A[z], ^S1 = A[w4]) (VPIM klb_body_blt_struct.psl.c
    kblt_b_string_element 975-1070; pimm.py i_b_string_element): S and I
    dereferenced (x first, 0d87 / 0d88 as b_vector_element), S a string, I
    an integer 0 .. n-1: A[z] := {INT, the element}, A[w4] := S as
    dereferenced (p_MoveWord).  Out of range, a non-string or a
    non-integer: the exception (not run: Unreached).  SYNTHETIC."""
    w4 = second_w4(m)
    s = body_operand(m, m.x, 1)
    i = body_operand(m, m.y, 2)
    if s[0] & ~1 != STRG or i[0] & ~1 != INT:
        raise Unreached('b_string_element(%s, %s): the exception' % (fmt(s), fmt(i)))
    e = string_elem(m, s, i[1])
    if e is None:
        raise Unreached('b_string_element: index %d outside (the exception)' % i[1])
    m.setA(m.z, (INT, e))
    m.setA(w4, s)
    # 5060 writes R04 := R04 + 1 a word before the end, as b_string's
    # 3ae9: the plain next pc (not the END_WORD_R04 form)
    m.jump(m.pc + 2)


@routine('set_string_element')
def set_string_element_5062(m):
    """two cells (w4 in the second): set_string_element(S = A[x], I = A[y],
    E = A[z], ^S1 = A[w4]) (VPIM klb_body_blt_struct.psl.c
    kblt_b_set_string_element 1141-1300, HELD-SOURCE): S, I and E
    dereferenced in that order (0d87 / 0d88 / 0d89, R03 := 1 / 2 / 3); S a
    string, I in 0 .. n-1, E an integer that fits the element size (any
    integer for 32 bits, else 0 .. 2^size - 1).  S with its MRB off is
    updated in place (VPIM: 'A1 (MRB off), or a copy of A1 (MRB on)'; its
    s_PutStringElement, str_string.psl.c 777-) and A[w4] := S with the MRB
    off.  pimm.py's set_element always copies (its own note: 'the machine
    may update in place when s is singly referenced'): not this contract.
    An MRB-on string (the copy, f_CopyStringMRB) and every exception arm:
    Unreached.  SYNTHETIC."""
    w4 = second_w4(m)
    s = body_operand(m, m.x, 1)
    i = body_operand(m, m.y, 2)
    e = body_operand(m, m.z, 3, (s, i))
    if s[0] & ~1 != STRG or i[0] & ~1 != INT or e[0] & ~1 != INT:
        raise Unreached('set_string_element(%s, %s, %s): the exception' % (fmt(s), fmt(i), fmt(e)))
    size, n = string_parts(m, s)
    if not i[1] < n or (size < 32 and not e[1] < 1 << size):
        raise Unreached('set_string_element: index %d / element %x outside (the exception)'
                        % (i[1], e[1]))
    if s[0] & 1:
        s = copy_string(m, s)
    per = 32 // size
    a = s[1] + 1 + i[1] // per
    shift = 32 - size * (i[1] % per + 1)
    if 'set_str_low_first' in pimf.INJECTED:        # the injection: element 0 at the bottom
        shift = size * (i[1] % per)
    mask = ((1 << size) - 1) << shift
    t, w = m.M(a)
    m.setM(a, (t, (w & ~mask) | (e[1] << shift & mask)))
    m.setA(w4, (STRG, s[1]))
    # 5090 R04 := R04 + 1 a word before the end 5091 (as b_string_element)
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
    if reg == 0x1a and 'pv2_pop2_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 21012, put_vector_N
        # [02] on an empty R1a, HELD 17 words): R1a's pop with its refill
        # (pimf.pop2).  Injection 'pv2_pop2_off' (the old raise)
        return m.pop2()
    h = m.R(reg)
    c = h[1]
    nxt = m.M(c)
    if nxt[0] == pimf.ATOM:
        if reg != 0x19 or 'pv1_refill_off' in pimf.INJECTED:
            raise Unreached('put_vector_N[%02x]: R%02x empty, the refill not modelled' % (m.fam, reg))
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199433025, HELD 25
        # words 31f9-31fc 3378 3379 3365-337a): R19's refill as pop1's (the
        # same words 3378-336a).  Injection 'pv1_refill_off' (the old raise)
        m.refill_cells()
        return c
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


# -- put_vector (F4 seventh milestone, 2026-12-09) ----------------------------
# put_vector x, n (n >= 7, the general form; pimm.py i_put_vector).  The
# set-up form ('c16', None), MDR1 := {INTo, n}: f4_count F4_FORMS,
# INFERENCE from the nano-code, put_integer's but EMO1 (ODPF 4, OS1F 1,
# OS2F 7, ODSF 2, EMO2 0).  The held words (boot0 instruction 335, n 7,
# 22 words; f4_arms pv_*): 320a a three-cell header off f3p (3331), 320b-
# 320d the header cells {.., n, n} and the size class (shift_left,
# prior), 320e jr, 3210 goto 31c0 | jr, the body by the class, 320f the
# header's cell 0 := {tag, body}, R02 := {VDESC, body}.  The classes, as
# the held words took them (f4_arms pv_7 .. pv_100):
#   7         31c5 -> 333d, the size-7 head (10 : 7), cell 0 {VDESC, body}
#   8         31c5 falls to 31c6 -> 3340, (10 : 8), {VDESC, body}
#   9 .. 16   31c4 -> 334d, a 16-cell goal record off R1b, {VDESC, body}
#   17 .. 32  31c3 -> 3356, (10 : a), as new_string's 17-32 class; cell 0
#             and R02 {VDESC, body} (F4 tenth milestone: 3363 leaves the
#             pop's S1 value unstamped, 'pop32_plain', as 3346; the ninth's
#             {REFo, body} was 3363's EM2 stamp, the FINDING it raised is
#             resolved by that reading)
#   33 ..     31c1 / 31c2: NOT run (pv_100: (10 : c) empty, the refill
#             stops ref/pu at 3364)
# Injection 'put_vector_off' (all raise), 'pv_class_7' (every size by the
# size-7 head).


def _pv_body(m, n):
    if 'pv_class_7' in pimf.INJECTED:
        return m.popn(7), VDESC
    if n == 7:
        return m.popn(7), VDESC
    if n == 8:
        return m.popn(8), VDESC
    if 9 <= n <= 16:
        h = m.R(0x1b)
        nxt = m.M(h[1])
        if nxt[0] == pimf.ATOM and (nxt != pimf.NIL or 'pv_r1b_refill_off' in pimf.INJECTED):
            raise Unreached('put_vector of %d: R1b empty, the refill (3350) not run' % n)
        if nxt == pimf.NIL:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 704339, HELD
            # 160 words .. 334f 3350 336b-3375 320f): the last record
            # taken, then the refill, as elsewhere.  Injection
            # 'pv_r1b_refill_off' (the old raise)
            pimf.refill_records(m)
        else:
            m.setR(0x1b, nxt)
        return h[1], VDESC
    if 17 <= n <= 32:
        # F4 tenth milestone: VDESC, as the other classes, since 3363 leaves
        # the pop's S1 value (the caller's MAR1 tag) unstamped (f4_count
        # 'pop32_plain'); injection 'pv_big_ref' (the old REFo)
        return _pop_big(m, 0xa), (REF if 'pv_big_ref' in pimf.INJECTED else VDESC)
    raise Unreached('put_vector of %d: the size class not run' % n)


@routine('put_vector')
def put_vector_320a(m):
    n = m.c16
    if n < 7 or 'put_vector_off' in pimf.INJECTED:
        raise Unreached('put_vector of %d: not run' % n)
    if 'put_vector_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: 320a 'MAR2, W10 <- MDR1' (mekbn rtl),
        # the size {INT, n}; OBSERVED on 43 put_vectors, n 7 and 10.
        # INFERENCE, word-scoped.  Injection 'put_vector_w10_off'
        m.w10 = (INT, n)
    h = m.popn(3)
    body, tag = _pv_body(m, n)
    m.setM(h, (tag, body))
    m.setM(h + 1, (INT, n))
    m.setM(h + 2, (INT, n))
    m.setA(m.x, (VECT, h))
    m.setR(2, (tag, body))


# -- new_string (third milestone, 2026-12-06) ---------------------------------
# The contract: pimm.py i_new_string / new_string / make_string (operands
# x Length, y ElementSize, z ^String, one cell, as asm/bltdir.py 'iio';
# the descriptor {CDESC, pad << 27 | type << 24 | words}, PRINTED in
# kbnheap.kl1 string_cdesc as pimm.py cites; the words zero) and VPIM
# kblt_b_new_string (klb_body_blt_struct.psl.c 803-; HELD-SOURCE: Length
# an integer >= 0, ElementSize 1, 8, 16 or 32, else the exception; the
# string f_AllocString'ed and f_InitializeString'ed word by word,
# f_reduce_string_ope.psl.c 49-100).  VPIM's operand order differs (two
# cells, A1 the output), and so do its size classes
# (s_AllocStrgMRBoffWithDesc_Sub, str_string.psl.c 438-: 1, 2, 4, 8 cells,
# a power of two).  Which free list serves which size here is the PIM/m
# firmware's (HELD-derived, labelled): the record of words + 1 cells off
# R19 (1), R1a (2) or the sized head (10 : n) (3 .. 7), the lists
# put_vector_N takes (pimf.popn: 3 and 4 HELD, 5 and 6 INFERENCE; 7 by the
# same table 1e30-1e37).  Injection 'new_string_pow2' (VPIM's classes).
# the size classes whose refill carves one block (F4 twenty-third
# milestone, ipl:boot/0: (10 : b) at 629570, (10 : c) at 657841)
BIG_REFILL1_RUN = {0xb, 0xc}
# (10 : d): F4 thirtieth milestone (ipl:boot/0 1115801, new_vector; the
# strings of 256 words or more no longer feed (10 : d), cv_page_cnd).
# Injection 'big_refill_d_off' (the old raise)
BIG_REFILL1_RUN.add(0xd)


def _pop_big(m, k):
    """a record off the size-class head (10 : k): HELD on F4's run for 17
    cells only (ref/pu/f4_count.py, instruction 51: 1e3b -> 3356-3363,
    (10 : 0a)); 18 .. 32 cells by the same class is INFERENCE (VPIM's
    power-of-two classes), the class edges NOT run"""
    head = 0xa0000000 + k
    h = m.M(head)
    c = h[1]
    nxt = m.M(c)
    if nxt[0] == pimf.ATOM and k in BIG_REFILL1_RUN and 'big_refill_b_off' not in pimf.INJECTED \
            and not (k == 0xd and 'big_refill_d_off' in pimf.INJECTED):
        # F4 twenty-third milestone (OBSERVED ipl:boot/0 629570, new_vector
        # of 64, HELD 176 words): (10 : b)'s last block popped as it stands,
        # then the same refill carving one 64-cell block from R1f (its link
        # nil, cells 1-63 {INT, 0}; the count is this instance's: (10 :
        # a)'s carves four of 32).  Injection 'big_refill_b_off'
        m.setM(head, nxt)
        hp = m.R(0x1f)
        base = hp[1]
        size, nb = 32 << (k - 0xa), 1
        for j in range(nb):
            a = base + size * j
            m.setM(a, pimf.NIL if j == nb - 1 else (pimf.VECT0x if j == 0 else REF, a + size))
            for i in range(1, size):
                m.setM(a + i, (INT, 0))
        m.setM(head, (REF, base))
        m.setR(0x1f, (REF, base + size * nb))
        m.setR(3, (INT, 0))
        return c
    if nxt[0] == pimf.ATOM:
        if k != 0xa or 'big_refill_off' in pimf.INJECTED:
            raise Unreached('new_string: (10 : %x) empty, the refill not run' % k)
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 24433, HELD 197
        # words 3356-3364 336c-3375): the last block popped as it stands
        # ((10 : a) := its nil link, 3362), then create_shoen's refill of
        # the same list, four 32-cell blocks cleared (shoen._shoen_refill,
        # the same held words 336c-3375), R1f retagged REFo (3363).
        # Injection 'big_refill_off'
        import shoen
        m.setM(head, nxt)
        shoen._shoen_refill(m)
        m.setR(0x1f, (REF, m.R(0x1f)[1]))
        return c
    m.setM(head, nxt)
    # 3363 retags R1f REFo, as the sized pop 3337-3346 does (HELD on F4's run)
    m.setR(0x1f, (REF, m.R(0x1f)[1]))
    return c


# new_string's heap-top sizes run besides 4097 / 4001 (F4 twenty-first
# milestone, ipl:boot/0: the loader's strings after the getb reads, each
# the same arm 1eeb-1ef8 1ea4 1f0e-1f12 on the held words; 33 .. 4096
# otherwise NOT run, the class edge not read)
NS_TOP_RUN = {424, 421, 1988, 1985}  # 1988: F4 twenty-second, boot/0 67216 (after the 7956-byte data_in)


NS_R1B_RUN = {9, 10, 11, 13, 12,     # new_string records off R1b run (9: seventeenth; 11, 10: twenty-second)
              14, 15, 16}           # 14, 15, 16: F4 twenty-third, boot/0 255041, 321517, 323639 (D-code 2d4)


def _new_string_cell(m, n):
    if 'new_string_pow2' in pimf.INJECTED:
        n = 1 << (n - 1).bit_length()
    if n == 1:
        h = m.R(0x19)
        nxt = m.M(h[1])
        if nxt[0] == pimf.ATOM:
            if 'ns_r19_refill_off' in pimf.INJECTED:
                raise Unreached('new_string: R19 empty, the refill not run')
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 191747510, HELD
            # 41 words .. 3326-3329 3365-336a 1ea9 1ea7): the last cell
            # taken, then R19's refill, as pop1's.  Injection
            # 'ns_r19_refill_off' (the old raise)
            m.refill_cells()
            m.last_pop_refilled = True
            return h[1]
        m.last_pop_refilled = False
        m.setR(0x19, nxt)
        return h[1]
    if n == 2:
        return m.pop2()
    if n <= 7:
        return m.popn(n)
    if n == 8 and 'new_string_class8_off' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 87043, HELD 57
        # words .. 1eeb 1f07-1f0a 1e3d 3340-3346 ..; new_vector 8 at 69631
        # the same): 8 cells off the sized list (10 : 8).  Injection
        # 'new_string_class8_off'
        return m.popn(8)
    if 17 <= n <= 32 and 'new_string_big_off' not in pimf.INJECTED:
        return _pop_big(m, 0xa)
    if 33 <= n <= 64 and 'ns_class_b_off' not in pimf.INJECTED:
        # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 15308181, 38
        # cells, HELD 84 words .. 1eeb 1f07-1f0a 1e3a 3359 335a 335f-3363
        # ..): 33-64 cells off (10 : b), as new_vector's 64 (twenty-third).
        # INFERENCE for sizes other than 38.  Injection 'ns_class_b_off'
        return _pop_big(m, 0xb)
    if 65 <= n <= 256 and 'ns_class_cd_off' not in pimf.INJECTED:
        # F4 thirty-first milestone (OBSERVED ipl:boot/0 44437827, 192
        # cells, HELD 498 words .. 1eeb 1f07-1f0a 1e38 335d-3364 336c
        # 3372-3374 ..): (10 : d), empty there, so the one-block refill
        # (BIG_REFILL1_RUN), as new_vector's 93h (twenty-fifth).  The class
        # by new_vector's rule, 32 << (k - a) (65-128 -> c, 129-256 -> d);
        # INFERENCE for every size but 192 (65-128 NOT run for a string).
        # Injection 'ns_class_cd_off' (the old raise)
        k = 0xa
        while n > 32 << (k - 0xa):
            k += 1
        return _pop_big(m, k)
    if n in NS_R1B_RUN and 'new_string_r1b_off' not in pimf.INJECTED \
            and not (n != 9 and 'new_string_r1b11_off' in pimf.INJECTED):
        # (11 and 10: F4 twenty-second milestone, OBSERVED ipl:boot/0 71256 and 74499, HELD
        # 53 words, the same class 1f07-1f0a -> R1b; injection
        # 'new_string_r1b11_off')
        # F4 seventeenth milestone (ipl:boot/0 3646, change_element_size's
        # new string of 9 cells, HELD 81 words: 1eeb, the size class
        # 1f07-1f0a -> 1e3c -> 334d-334e): the record off R1b (the 16-cell
        # goal records), R1b := its link.  Only 9 run (10 .. 16 by the
        # same class INFERENCE, NOT run; 8 not run); a nil or atom link
        # (the refill from 334d) raises.  Injection 'new_string_r1b_off'
        a = m.R(0x1b)
        link = m.M(a[1])
        if link == pimf.NIL and 'ns_r1b_refill_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 200099154, HELD
            # 182 words .. 334d-334f 3350 336b-3375 1ea4 ..): R1b's refill,
            # eight goal records, as elsewhere.  Injection 'ns_r1b_refill_off'
            pimf.refill_records(m)
            return a[1]
        if link == pimf.NIL or link[0] == pimf.ATOM:
            raise Unreached('new_string: R1b\'s link %s (the refill) not run' % fmt(link))
        m.setR(0x1b, link)
        return a[1]
    if (n == 4097 or n == 4001 and 'copy_4001_top_off' not in pimf.INJECTED
            # (NS_TOP_RUN: F4 twenty-first milestone, OBSERVED ipl:boot/0 6965, the
            # loader's string after getb's 1700-byte read, HELD 470 words
            # 1eeb-1ef8 1ea4 1f0e-1f12; injection 'new_string_top424_off')
            or n in NS_TOP_RUN and 'new_string_top424_off' not in pimf.INJECTED
            # F4 twenty-sixth milestone (OBSERVED ipl:boot/0 13183327, 941
            # cells, HELD 987 words 1eeb-1ef8 1ea4 1f0e-1f12 x 938): a size
            # past 256 not run by itself takes the heap-top arm, as
            # new_vector's heap-top rule (twenty-fifth).  INFERENCE for each
            # size first met by the rule (listed in f4.md).  Injection
            # 'ns_top_rule_off' (only the listed sizes)
            or n > 256 and n not in NS_TOP_RUN and n not in (4097, 4001)
            and 'ns_top_rule_off' not in pimf.INJECTED) \
            and 'new_string_top_off' not in pimf.INJECTED:
        # (4001: F4 nineteenth milestone, OBSERVED f4_segments starts 1282
        # and 2000, string_operation's f_CopyStringMRB copy of a 4000-word
        # string, HELD 8228 words 1ee7 ..: R1f e000af58 -> e000bef9, the
        # same touches at rec + 400h k and the last cell, overwritten by
        # the copy; and segment 455's new_string of 4000 bytes, 1eeb ..
        # matched.  Injection 'copy_4001_top_off')
        # F4 sixteenth milestone (OBSERVED, ipl:boot/0 past 202, the SCSI
        # driver's 16'4000-byte buffer: 4097 cells, HELD 4178 words 1eeb ..
        # 1f12): the record off the heap top R1f (R1f + n, its tag kept);
        # the held words touch rec + 400h k (k 0..4) and rec + 1000h first,
        # then the fill overwrites them (the end state is the fill's).
        # Only this size (and 4001, below) run: 33 .. 4096 and the class
        # edges NOT run.
        # Injection 'new_string_top_off'
        hp = m.R(0x1f)
        m.setR(0x1f, (hp[0], (hp[1] + n) & pimf.M32))
        return hp[1]
    raise Unreached('new_string: a record of %d cells (1eeb, STOP 1f07) not run' % n)


@routine('new_string')
def new_string_1e8a(m):
    """new_string(Length = A[x], ElementSize = A[y], ^S = A[z]): both
    dereferenced (0d87 / 0d88, x first); a string of Length zero elements
    of ElementSize bits: its descriptor and its words {INT, 0}; A[z] :=
    {STRGo, it}.  A record of 8 cells or more, a negative or non-integer
    Length, an ElementSize not 1 / 8 / 16 / 32: Unreached (not run).
    SYNTHETIC."""
    ln = body_operand(m, m.x, 1)
    sz = body_operand(m, m.y, 2)
    if ln[0] & ~1 != INT or sz[0] & ~1 != INT or sz[1] not in (1, 8, 16, 32) \
            or ln[1] >= 0x80000000:
        raise Unreached('new_string(%s, %s): the exception' % (fmt(ln), fmt(sz)))
    size, n = sz[1], ln[1]
    typ = {1: 0, 8: 3, 16: 4, 32: 5}[size]
    per = 32 // size
    words = (n + per - 1) // per
    pad = words * per - n
    c = _new_string_cell(m, words + 1)
    m.setM(c, (CDESC, pad << 27 | typ << 24 | words))
    if 'new_string_fill_off' not in pimf.INJECTED:
        for k in range(words):
            m.setM(c + 1 + k, (INT, 0))
    # R03 (HELD-derived, labelled): the fill loop's counter lc as 1f0e-1f17
    # leave it (n - 1 for a record of 2 or 3 cells, -1 from 4), or 3326's
    # 0d for the one-cell record (no fill).  Injection 'new_string_r03_off'.
    if 'new_string_r03_off' not in pimf.INJECTED:
        cells = words + 1
        # (one cell with R19's refill: the refill's lc, -1)
        m.setR(3, (INT, (0xffffffff if m.last_pop_refilled else 0xd) if cells == 1
                   else cells - 1 if cells < 4 else 0xffffffff))
    m.setA(m.z, (STRG, c))


def copy_string(m, s):
    """set_string_element's copy of an MRB-on string (VPIM
    kblt_b_set_string_element: 'a copy of A1 (MRB on)', f_CopyStringMRB,
    f_reduce_string_ope.psl.c 100-: a record allocated as new_string's,
    the descriptor and every word copied): -> {STRGo, the copy}.  The
    original is not written.  R03 (HELD-derived, labelled): the copy loop
    506f-5071 counts on the descriptor word, leaving {CDESC, 0}; set_string
    _element's 0d89 R03 := 3 comes before it.  Injections
    'set_str_copy_off' (in place, as an MRB-off string), 'set_str_copy_r03_off'."""
    if 'set_str_copy_off' in pimf.INJECTED:
        return (STRG, s[1])
    d = m.M(s[1])
    words = d[1] & 0xffffff
    c = _new_string_cell(m, words + 1)
    m.setM(c, d)
    for k in range(words):
        m.setM(c + 1 + k, m.M(s[1] + 1 + k))
    if 'set_str_copy_r03_off' not in pimf.INJECTED:
        m.setR(3, (CDESC, 0))
    return (STRG, c)


# -- vector (guard, 3ad0) and b_vector (body, 3ad1), third milestone ---------
def vector_size(m, v):
    """n of a vector word (0 for VECT0), None if it is not one"""
    if v[0] & ~1 == VECT0:
        return 0
    parts = vector_parts(m, v)
    return None if parts is None else parts[1]


@routine('vector')
def vector_3ad0(m):
    """guard vector(V = A[x], ^Size = A[y]): V a vector held directly:
    A[y] := {INT, n}, the next instruction; anything else held directly
    fails the guard (pimm.py i_vector).  VPIM's guard kblt_vector_size
    (klb_guard_blt_struct.psl.c 30-78) has V 'dereferenced and
    type-checked' as its precondition, so a REF or unbound V is outside
    the contract: Unreached.  The fail exit is fail_alt_plus1.  SYNTHETIC."""
    v = m.A(m.x)
    if v[0] & ~1 in (REF, UNDF):
        raise Unreached('vector: operand %s outside the precondition' % fmt(v))
    n = vector_size(m, v)
    if n is None:
        fail_alt_plus1(m)
        return
    m.setA(m.y, (INT, n))


def copy_short_vector(m, v, n):
    """VPIM f_CopyShortVectorMRB (an MRB-on short vector: a new record,
    the elements copied with their MRB on, s_AllocVectN): the record off
    put_vector_N's lists (INFERENCE, as put_vector_N_famb).  Only to give
    the contract's result: the held words do not copy (FINDING)."""
    if n == 0:
        return (v[0] & ~1, v[1])
    c = _new_string_cell(m, n)
    for k in range(n):
        m.setM(c + k, mrb_on(m.M(v[1] + k)))
    return (v[0] & ~1, c)


@routine('b_vector')
def b_vector_3ad1(m):
    """body vector(V = A[x], ^Size = A[y], ^NewV = A[z]) (VPIM
    kblt_b_vector_size, klb_body_blt_struct.psl.c 80-145, HELD-SOURCE;
    pimm.py i_b_vector; PIMOS manual e-builtin.tex 750-755): V
    dereferenced (0d87, only for a REF: the entry's row 3aa1, R03 := 1
    there), a vector: A[y] := {INT, n}, A[z] := V, or VPIM's copy of V when
    its MRB is on (f_CopyShortVectorMRB / f_CopyLongVectorMRB).  A
    non-vector: the exception (Unreached).  An MRB-on long vector: the copy
    not modelled (Unreached).  Injection 'b_vector_no_copy' (pimm.py's X
    itself).  SYNTHETIC."""
    w = m.A(m.x)
    v = body_operand(m, m.x, 1) if w[0] & ~1 in (REF, UNDF) else w
    n = vector_size(m, v)
    if n is None:
        raise Unreached('b_vector of %s: the exception' % fmt(v))
    out = v
    # F4 thirty-third milestone (OBSERVED ipl:boot/0 200013637, a VECT1x
    # through one REFo, HELD .. 3aa9 3aa6): A[z] := V as it is, no copy (the
    # held words', ref/pu's FINDING of the synthetic family; VPIM copies).
    # Injection 'b_vector_copy' (VPIM's copy)
    if v[0] & 1 and 'b_vector_no_copy' not in pimf.INJECTED and (
            'b_vector_copy' in pimf.INJECTED or v[0] & ~1 == VECT):
        if v[0] & ~1 == VECT:
            raise Unreached('b_vector: an MRB-on long vector (VPIM\'s copy) not modelled')
        out = copy_short_vector(m, v, n)
    m.setA(m.y, (INT, n))
    m.setA(m.z, out)


# -- fourth milestone (2026-12-06): string_less_than / string_not_less_than
# (guards) and change_element_size (body) ------------------------------------
# The order, from the contract (NOT the held words): VPIM
# src/structures/str_string.psl.c s_WhichIsLessString 1797-1990 (HELD-SOURCE;
# called by f_StringLessThan_Sub, functions/f_reduce_string_ope.psl.c
# 236-251): the element sizes first (the smaller size is the smaller
# string), then the words from the first, compared as unsigned (its
# sign-split compare), a string whose words run out first the smaller, and
# two of the same words ordered by their element counts.  pimm.py
# string_order is the same (PIMOS manual e-builtin.tex 813).
def string_order(m, a, b):
    """-1, 0 or 1: the string a against the string b.  Injection
    'strcmp_signed' (the words compared as signed)."""
    sa, na = string_parts(m, a)
    sb, nb = string_parts(m, b)
    if sa != sb:
        return -1 if sa < sb else 1
    wa, wb = m.M(a[1])[1] & 0xffffff, m.M(b[1])[1] & 0xffffff
    for k in range(min(wa, wb)):
        x, y = m.M(a[1] + 1 + k)[1], m.M(b[1] + 1 + k)[1]
        if 'strcmp_signed' in pimf.INJECTED:
            x, y = x ^ 0x80000000, y ^ 0x80000000
        if x != y:
            return -1 if x < y else 1
    if wa != wb:
        return -1 if wa < wb else 1
    return (na > nb) - (na < nb)


def strcmp_r03(m, a, b):
    """R03 after the held compare (HELD-derived, labelled): 56e2-56e4 set
    lc := the shorter string's words less one (min(n1, n2) << type, - 1,
    >> 5), and the loop 56e8-56e9 counts it down once per word compared
    (56e8's MCF 11 '-- lc'): -1 when the words up to the shorter string's
    last were all equal, lc0 - (k + 1) when word k (not the last) differs.
    Two element sizes, or an empty string: R03 is not written.  Injection
    'strcmp_r03_off'."""
    sa, na = string_parts(m, a)
    sb, nb = string_parts(m, b)
    if 'strcmp_r03_off' in pimf.INJECTED or sa != sb or min(na, nb) == 0:
        return
    n = (min(na, nb) * sa + 31) >> 5
    for k in range(n - 1):
        if m.M(a[1] + 1 + k)[1] != m.M(b[1] + 1 + k)[1]:
            m.setR(3, (INT, (n - 2 - k) & 0xffffffff))
            return
    m.setR(3, (INT, 0xffffffff))


def _string_guard(m, want):
    """string_less_than / string_not_less_than(S1 = A[x], S2 = A[y]): both
    strings held directly; want(order) is the guard's test; anything but two
    strings fails the guard (pimm.py i_string_less_than; the manual's 'Fail
    if either is not a string', e-builtin.tex 816-837).  VPIM's guard
    (klb_guard_blt_struct.psl.c kblt_string_less_than 330-386) has A1, A2
    dereferenced and type-checked as its precondition: a REF operand is
    outside it (Unreached).  The fail exit is fail_alt_plus1.  SYNTHETIC."""
    a, b = m.A(m.x), m.A(m.y)
    for w in (a, b):
        if w[0] & ~1 in (REF, UNDF):
            raise Unreached('%s: operand %s outside the precondition' % (m.name, fmt(w)))
    if a[0] & ~1 != STRG or b[0] & ~1 != STRG:
        fail_alt_plus1(m)
        return
    o = string_order(m, a, b)
    strcmp_r03(m, a, b)
    if not want(o):
        fail_alt_plus1(m)


@routine('string_less_than')
def string_less_than_56cb(m):
    _string_guard(m, lambda o: o < 0)


@routine('string_not_less_than')
def string_not_less_than_56d2(m):
    _string_guard(m, lambda o: o >= 0)


# change_element_size: VPIM klb_body_blt_struct.psl.c kblt_b_change_element_size
# 3555-3720 (HELD-SOURCE): A1 a string, A2 an integer 1 / 8 / 16 / 32 (each
# dereferenced; else the exception), f_CopyStringMRB (A1 itself when its MRB
# is off, else a copy: f_reduce_string_ope.psl.c 100-135) and
# f_ChangeElementSize_Sub (1308-1352): only the descriptor is rewritten
# (s_GetConvertedStrDesc, str_string.psl.c 224-246: the bit length kept, the
# element count rounded up to the new size, the words past the old end zero),
# A3 := the string.  pimm.py i_change_element_size gives the same elements
# (as a new string; it refuses a change to 1 bit, which VPIM takes).
def converted_desc(m, s, new):
    size, n = string_parts(m, s)
    count = (n * size + new - 1) // new
    per = 32 // new
    words = (count + per - 1) // per
    typ = {1: 0, 8: 3, 16: 4, 32: 5}[new]
    return (CDESC, (words * per - count) << 27 | typ << 24 | words)


@routine('change_element_size')
def change_element_size_56f1(m):
    """change_element_size(S = A[x], NewSize = A[y], ^NewS = A[z]): S and
    NewSize dereferenced (0d87 / 0d88, R03 := 1 / 2); an MRB-off S has its
    descriptor rewritten in place, an MRB-on S (held so, or reached through
    a REFx) is copied first (copy_string: R03 := {CDESC, 0}) and the copy's
    descriptor rewritten; A[z] := {STRGo, the string}.  A non-string, a
    size not 1 / 8 / 16 / 32: the exception (Unreached).  Injection
    'ces_copy_always' (pimm.py's new string).  SYNTHETIC."""
    s = body_operand(m, m.x, 1)
    new = body_operand(m, m.y, 2)
    if s[0] & ~1 != STRG or new[0] & ~1 != INT or new[1] not in (1, 8, 16, 32):
        raise Unreached('change_element_size(%s, %s): the exception' % (fmt(s), fmt(new)))
    desc = converted_desc(m, s, new[1])
    size, n = string_parts(m, s)
    out = (STRG, s[1])
    if s[0] & 1 or 'ces_copy_always' in pimf.INJECTED:
        out = copy_string(m, s)
    m.setM(out[1], desc)
    # the bits past the old end in the last word are zero afterwards: the
    # manual's 'pads with zero elements' when widening (pimm.py's quotation;
    # VPIM assumes the pad already zero, s_GetConvertedStrDesc's note), and
    # HELD-derived (labelled) when narrowing (5709-570c clear it either
    # way).  Only a pad that is not zero shows it.  Injection 'ces_tail_off'.
    bits = n * size
    if bits % 32 and 'ces_tail_off' not in pimf.INJECTED:
        a = out[1] + 1 + (bits - 1) // 32
        w = m.M(a)
        keep = (0xffffffff << (32 - bits % 32)) & 0xffffffff
        if w[1] & ~keep:
            m.setM(a, (w[0], w[1] & keep))
    m.setA(m.z, out)


def second_cell_regs(m, k):
    """the first k bytes of the second cell, from the top: the operands 4,
    5, 6, 7 of an r5 / r6 / r7 instruction (HELD-SOURCE: PIMOS
    library/assembler/klb_opr.kl1 p(r5) / p(r6) / p(r7): Reg4 << 24, Reg5
    << 16, Reg6 << 8, Reg7).  Injection 'second_cell_swap' (bytes 1 and 2
    swapped)."""
    v = m.M(m.pc + 1)[1]
    regs = [v >> 24 & 255, v >> 16 & 255, v >> 8 & 255, v & 255][:k]
    if 'second_cell_swap' in pimf.INJECTED and k >= 3:
        regs[1], regs[2] = regs[2], regs[1]
    return regs


@routine('search_character')
def search_character_5570(m):
    """two cells, r6: search_character(S = A[x], Start = A[y], End = A[z],
    Code = A[w4], ^Pos = A[w5], ^NewS = A[w6]) (assembler/inst_tab.kl1 321
    'r6'; compiler/blt.kl1 663-665, four in, two out).  The contract: VPIM
    klb_body_blt_struct.psl.c kblt_b_search_character 2728-3088 (HELD-SOURCE)
    and pimm.py i_search_character: S, Start, End and Code dereferenced in
    that order (0d87 / 0d88 / 0d89 / 0d8a); the first element equal to Code
    from Start to End, End included, from the rear when End < Start; -1 if
    none; NewS := S as dereferenced.  Start or End outside the string, a
    non-string, a Code that is not an integer or too wide for the element
    (any integer for 32 bits): the exception (Unreached).  R03
    (HELD-derived, labelled): the search loop's lc, |End - Pos| at a find,
    -1 when none is found.  Injections 'search_r03_off', 'search_first_last'
    (the last match, not the first).  SYNTHETIC."""
    w4, w5, w6 = second_cell_regs(m, 3)
    s = body_operand(m, m.x, 1)
    a = body_operand(m, m.y, 2)
    b = body_operand(m, m.z, 3)
    c = body_operand(m, w4, 4)
    if s[0] & ~1 != STRG or a[0] & ~1 != INT or b[0] & ~1 != INT or c[0] & ~1 != INT:
        raise Unreached('search_character: the exception (an operand of the wrong type)')
    size, n = string_parts(m, s)
    a, b, code = a[1], b[1], c[1]
    if not (a < n and b < n):
        raise Unreached('search_character: Start %d / End %d outside %d (the exception)' % (a, b, n))
    if size != 32 and not code < 1 << size:
        raise Unreached('search_character: code %x too wide (the exception)' % code)
    step = 1 if b >= a else -1
    idx = list(range(a, b + step, step))
    if 'search_first_last' in pimf.INJECTED:
        idx.reverse()
    pos = next((i for i in idx if string_elem(m, s, i) == code), None)
    if 'search_r03_off' not in pimf.INJECTED:
        m.setR(3, (INT, 0xffffffff if pos is None else abs(b - pos)))
    m.setA(w5, (INT, 0xffffffff if pos is None else pos))
    m.setA(w6, s)
    m.jump(m.pc + 2)
