"""pimf: family (G) of docs/pu_fast_plan.md F3, data, unify and wait:
the kinds with no family before (ref/pu/readme/family_g.md).  See pimf.py
for the labels.

Written from the instructions' contracts, NOT from the held words (so the
compare with ref/pu is not circular).  VPIM's KL1-B is not PIM/m's: its
instruction set reads structures by offset (klb_read*, klb_test_*), so
only some PIM/m kinds have a VPIM routine of the same name; the others'
contract is pimm.py's reading (with the PIMOS compiler and PDSS lines it
cites), and the VPIM routine of the same job, each mapping INFERENCE.

FIRST MILESTONE (2026-12-06): tag_and_value, get_integer, read_atom,
mark_element.
  tag_and_value  (23:76 function 4, f_r_r_r; the decode table's name
                 register_tag_and_value, the opcode of export_entry ..
                 word, kl1_encoding.md): HELD-SOURCE VPIM klb_pimos.psl.c
                 kblt_tag_and_value 52-71: R1 copied (NOT dereferenced),
                 R2 := {INT, its tag}, R3 := {INT, its value}, both MRB
                 off, R2 written before R3.  R1 = y, R2 = z, R3 = the
                 second cell's top byte (pimm.py i_tag_and_value, the
                 assembler's f_r_r_r).  The tag is the 6-bit tag with
                 its MRB bit (p_MoveTagToValue moves the tag field).
  get_integer    (23:B9 r_c16): HELD-SOURCE VPIM klb_unify_bound.psl.c
                 klb_unify_integer 96-114 -> i_KlbUnifyBound 192-216:
                 the register dereferenced; unbound: the variable := {INT,
                 sx16(c16)} with the MRB OFF (s_TurnMRBoffIfAtomic: PDSS
                 emulate.c 1538-1553 keeps the register's MRB instead);
                 an equal integer: nothing; anything else: the active
                 unification's failure (NOT modelled: raised); a hooked
                 variable or a merger's input: NOT modelled.
  read_atom      (23:B3 atom_no_length): pimm.py i_read_atom (OURS, the
                 compiler's guard read of an atom element, INFERENCE as
                 VPIM klb_read_wait + klb_test_atom): the element at the
                 structure pointer R02, dereferenced; the atom in the
                 instruction's low 24 bits (MRB ignored): on, R02 + 1;
                 unbound: noted, to the alternative (as wait_atom);
                 another value: the guard fails (fail_alt_plus1).
  mark_element   (23:1C r_r): PDSS emulate.c KL1B_MARK_ELEMENT 2629-2635
                 (the element of vector A[x] at A[y]: its MRB on); VPIM
                 deleted klb_mark_element (klb_mark.psl.c, 90.02.14).  A
                 list's two cells as a vector of two (pimm.py
                 i_mark_element, INFERENCE from PIMOS's compiler
                 body.kl1 437-460).  A[x] / A[y] not dereferenced (PDSS:
                 GetRi, the registers as they stand).
"""
import pimf
from pimf import routine, Unreached, sx16, fmt, M32, INT, ATOM, LIST, REF, REFx, UNDF, VDESC, VECT, VECT0, COD
from guards import FREE_STAMP, sderef, note_suspension, fail_alt, fail_alt_plus1, free_refo
from unify import chain_end


def mrb_on(w):
    """the word with its MRB on (bit 0 of the 6-bit tag); UNDF and the
    tags from 20h up have none (unify.mark's reading, OURS)"""
    if w[0] < 0x20 and w[0] != UNDF:
        return (w[0] | 1, w[1])
    return w


# ---------------------------------------------------------------- milestone 1
@routine('register_tag_and_value')
def register_tag_and_value_1870(m):
    if m.x != 4:
        raise Unreached('register function %d: not tag_and_value, not modelled' % m.x)
    w = m.A(m.y)
    w4 = m.M(m.pc + 1)[1] >> 24 & 255
    if 'tav_deref' in pimf.INJECTED:            # injection: pimm.py dereferences
        v, refs = sderef(m, w)
        w = v if v is not None else refs[-1]
    tag = w[0] & ~1 if 'tav_tag_mrb_off' in pimf.INJECTED else w[0]
    m.setA(m.z, (INT, tag))
    m.setA(w4, (INT, w[1]))
    m.jump(m.pc + 2)


@routine('get_integer')
def get_integer_3840(m):
    k = (INT, sx16(m.c16) & M32)
    kind, w, refs = chain_end(m, m.A(m.x))
    if kind == 'var':
        if ('gi_mrb_reg' in pimf.INJECTED or 'gi_mrb_reg' in pimf.FOLLOW_WORDS) \
                and any(r[0] == REFx for r in refs):
            k = (INT | 1, k[1])                 # injection: PDSS's register MRB
        m.setM(w[1], k)
        return
    if kind == 'hook' and 'gi_hook_off' not in pimf.INJECTED:
        # F4 fourteenth milestone (OBSERVED, ipl:boot0 1766, 40 held words):
        # a hooked variable through one REFo, bound and its goal woken as
        # get_atom's / get_bound_value's (unify.bind_hook).  Injection
        # 'gi_hook_off'
        import unify
        unify.bind_hook(m, w, refs, k)
        if len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
                and 'gi_chain2_free_off' not in pimf.INJECTED:
            # F4 twenty-first milestone (OBSERVED f4_segments 1282 +2603 /
            # 2000 +1863): a REFo to a REFo to the hooked variable: bound
            # and woken as above, and the first REFo's cell onto R19 with
            # its tag (as get_bound_value's chain of two, 0cf9).
            # Injection 'gi_chain2_free_off'
            free_refo(m, refs[0])
        return
    if kind == 'value' and w[0] & ~1 == INT and w[1] == k[1]:
        # PIM/m's single-reference collection (OBSERVED, held only: VPIM
        # has no MRB collection): one REFo to the integer, MRB off, its
        # cell freed onto R19 with the REFo's tag, as switch_on_non_integer
        if len(refs) == 1 and refs[0][0] == REF and not w[0] & 1 and 'gi_no_free' not in pimf.INJECTED:
            free_refo(m, refs[0])
        return
    raise Unreached('get_integer: %s (%s) against %s: not modelled' % (fmt(w), kind, fmt(k)))


@routine('get_atom')
def get_atom_3800(m):
    """the register the opcode names (c0 | r) unified with the atom c24
    (F4 fifth milestone; OBSERVED MODEL-STARTED 2678 (3814 3815 0cd4 ..
    0c26 09fa-09fd: a hooked variable through a REFx, bound {ATOMx, c},
    the goal woken), 13495100 (3810 3811 0cd8 0d32 3812 .. 0a05: through
    a REFo, {ATOMo, c}, woken); f4_arms gat_*): as get_integer, the
    hooked arm as get_bound_value's wake (unify.bind_hook).  Other shapes
    raise"""
    if 'get_atom_off' in pimf.INJECTED:
        raise Unreached('%s: no routine' % m.name)
    import unify
    reg = m.cell[1] >> 24 & 31
    k = (ATOM, m.cell[1] & 0xffffff)
    kind, w, refs = chain_end(m, m.A(reg))
    if kind == 'hook':
        unify.bind_hook(m, w, refs, k)
        return
    if kind == 'var':
        # through a REFx too the atom goes in with its MRB off (f4_arms
        # gat_refx_unbound; get_integer's 3844-3845 row 1 writes INTx)
        m.setM(w[1], k)
        return
    if kind == 'value' and (w[0] & ~1, w[1]) == k:
        if len(refs) == 1 and refs[0][0] == REF and not w[0] & 1:
            free_refo(m, refs[0])
        return
    raise Unreached('get_atom: %s (%s) against %s: not modelled' % (fmt(w), kind, fmt(k)))


@routine('read_atom')
def read_atom_3434(m):
    """the contract (pimm.py i_read_atom) and PIM/m's single-reference
    collection (OBSERVED, held only, as read_variable's READ_DEREF): an
    element reached through one REFo with the MRB off: the REFo's cell
    freed onto R19 (R19's own tag) and the element cell := the value (the
    instruction's atom, ATOMo, where it matched); through a REFo to an
    MRB-on value: nothing freed, the cell := the atom, ATOMo.  R02 + 1 on
    every exit, the fail and the suspension too (OBSERVED: the fail rows
    3492 / 3496 read [MAR2++])."""
    a = m.cell[1] & 0xffffff
    sp = m.R(2)
    c = m.M(sp[1])
    v, refs = sderef(m, c)
    adv = 'ra_sp_fail_kept' not in pimf.INJECTED
    if v is None:
        note_suspension(m, refs[-1])
        if adv:
            m.setR(2, (sp[0], sp[1] + 1))
        return
    ok = (v[0] & ~1, v[1]) == (ATOM, a)
    if refs and 'ra_no_collect' not in pimf.INJECTED:
        if len(refs) != 1 or refs[0][0] != REF:
            raise Unreached('read_atom: a chain %s' % [fmt(r) for r in refs])
        m.setM(sp[1], (ATOM, a) if ok else v)
        if not v[0] & 1:
            free_refo(m, refs[0], FREE_STAMP)
    if not ok:
        fail_alt_plus1(m)
        if adv:
            m.setR(2, (sp[0], sp[1] + 1))
        return
    m.setR(2, (sp[0], sp[1] + 1))


def element_cell(m, v, i):
    """the address of element i of the vector / list word v"""
    if v[0] & ~1 == LIST:
        if not 0 <= i < 2:
            raise Unreached('mark_element: position %d of a list' % i)
        return v[1] + i
    if VECT0 + 2 <= v[0] & ~1 <= VECT0 + 12:
        n = (v[0] - VECT0) >> 1
        base = v[1]
    elif v[0] & ~1 == VECT:
        h = m.M(v[1])
        if h[0] != VDESC:
            raise Unreached('mark_element: vector header %s' % fmt(h))
        base, n = h[1], m.M(v[1] + 1)[1]
    else:
        raise Unreached('mark_element of %s' % fmt(v))
    if not 0 <= i < n:
        raise Unreached('mark_element: position %d of %d' % (i, n))
    return base + i


@routine('mark_element')
def mark_element_30a9(m):
    v, i = m.A(m.x), m.A(m.y)
    if i[0] & ~1 != INT:
        raise Unreached('mark_element: position %s' % fmt(i))
    c = element_cell(m, v, i[1])
    w = m.M(c)
    # F4 seventeenth milestone (ipl:boot/0 3230, HELD the same 6 words 30ad
    # 3052 3df6-3df7 3e02 3053): an INTo element too (ME_F names every
    # atomic element); injection 'me_int_off' (the atom alone, the
    # sixteenth's arm)
    if (w[0] == pimf.ATOM or w[0] == INT and 'me_int_off' not in pimf.INJECTED) \
            and 'me_atom' in pimf.FOLLOW_WORDS and 'me_atom_off' not in pimf.INJECTED:
        # F4 sixteenth milestone (OBSERVED, ipl:boot/0 past 202, decision
        # 21's uni_v body, element 0 'normal'; HELD 6 words 30ad 304a
        # 3df6-3df7 3e02 304b): an atom held MRB off is written back as it
        # is, its MRB NOT set: family (G)'s FINDING ME_F (synth_data), which
        # the counted run follows (f4_count F4_FOLLOW 'me_atom'; the family
        # runners clear FOLLOW_WORDS and keep comparing with the contract).
        # INTo and the MRB-on atom NOT run.  Injections 'me_atom_off',
        # f4_count 'off_me_atom'
        m.setM(c, w)
        return
    if w == (pimf.VECT0, 0) and 'me_empty_off' not in pimf.INJECTED:
        return      # (the empty vector as it is: 199342649, HELD .. 3e02 30ab; injection 'me_empty_off')
    if 'me_off' not in pimf.INJECTED:
        m.setM(c, mrb_on(w))


# ---------------------------------------------------------------- milestone 2
# (2026-12-06) the waits and the short ones: wait_list, wait_vector_0,
# wait_vector, wait_constant, get_constant, jump, diff.  Contracts:
#   wait_list x        pimm.py i_wait_list (A[x] dereferenced; a list: R02 :=
#                      it; unbound: noted; otherwise the guard fails), as
#                      VPIM klb_load_wait + klb_is_list (INFERENCE)
#   wait_vector_0 x    pimm.py i_wait_vector_0 / wait_vector(0, x): the
#                      empty vector {} (VECT0o, held directly)
#   wait_vector x, n   pimm.py i_wait_vector: a long vector of n elements
#                      (n >= 7, the low 16 bits; assembler klb_opr.kl1
#                      p(r_vector)); R02 := the body (VPIM klb_is_vector +
#                      klb_test_vect_size)
#   wait_constant x, C pimm.py i_wait_constant: A[x] (dereferenced) the
#                      atomic constant C, the whole second cell, MRB ignored
#   get_constant x, C  pimm.py i_get_constant (unify r[x] with C) and VPIM
#                      i_KlbUnifyBound (the MRB off, s_TurnMRBoffIfAtomic)
#   jump L             VPIM klb_control.psl.c klb_jump 680, PDSS KL1B_JUMP:
#                      to pc + 2 + c16, nothing else
#   diff x, y          the PIMOS manual (e-builtin.tex 114-143): an unbound
#                      operand suspends; both atomic and equal: fail; one not
#                      atomic: on (KLIC gblt_diff, PDSS KL1B_G_DIFF); pimm.py
def guard_operand(m, r, keep_list_ref=False):
    """A[r] dereferenced for a guard: -> the value, or None after noting
    the variable (the guard then goes to the alternative).  A REFo to a
    list (wait_list): A[r] := the list, the REFo's cell freed with R19's
    tag (OBSERVED, held only: as wait's 38c0, HELD 163)"""
    v, refs = sderef(m, m.A(r))
    if v is None:
        note_suspension(m, refs[-1])
        return None
    if refs:
        if keep_list_ref and len(refs) == 1 and refs[0][0] == REF and v[0] == LIST \
                and 'wl_no_collect' not in pimf.INJECTED:
            m.setA(r, v)
            free_refo(m, refs[0], FREE_STAMP)
            return v
        if keep_list_ref and len(refs) == 1 and refs[0][0] == REF and v[0] == pimf.ATOM \
                and 'wl_refo_atom_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 190458965, HELD
            # 3 words 39f8 39f9 3940): wait_list through one REFo to an
            # ATOMo ([]): the same collection, then the fail.  Other values
            # NOT run.  Injection 'wl_refo_atom_off' (the old raise)
            m.setA(r, v)
            free_refo(m, refs[0], FREE_STAMP)
            m.refo_fail = True          # 3940's own end word: R04 := R11, not + 1
            return v
        if m.name == 'wait_vector_0' and len(refs) == 1 and refs[0][0] == REF and v[0] == VECT0 \
                and 'wv0_refo_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 199289993, HELD
            # 2 words 39e2 39e3): {} through one REFo: the same collection.
            # Injection 'wv0_refo_off' (the old raise)
            m.setA(r, v)
            free_refo(m, refs[0], FREE_STAMP)
            return v
        raise Unreached('%s through %s, not run' % (m.name, fmt(refs[0])))
    return v


def end_word(m, a):
    """the next instruction a, by an end word that writes R04 (u3e's
    END_WORD_R04: R04 := a + 1, INFERENCE; OBSERVED here at wait_constant's
    and get_constant's pass and jump's 24bd)"""
    if 'end_word_r04_off' in pimf.INJECTED:
        m.jump(a)
        return
    m.setR(4, (COD, a + 1))
    m.npc = a


@routine('wait_list')
def wait_list_39e0(m):
    m.refo_fail = False
    v = guard_operand(m, m.x, keep_list_ref=True)
    if v is None:
        return
    if v[0] & ~1 != LIST:
        (fail_alt if m.refo_fail else fail_alt_plus1)(m)
        return
    m.setR(2, v)


@routine('wait_vector_0')
def wait_vector_0_39e2(m):
    """... and an MRB-on {} held directly is re-stamped VECT0o in A[x]
    (OBSERVED, held only: S_MATCH_DIRECT_MRB's row)"""
    v = guard_operand(m, m.x)
    if v is None:
        return
    if v[0] & ~1 != VECT0:
        fail_alt_plus1(m)
        return
    if v[0] & 1 and 'wv0_keep_mrb' not in pimf.INJECTED:
        m.setA(m.x, (VECT0, v[1]))


@routine('wait_vector')
def wait_vector_3a00(m):
    """... R02 := the body as soon as the header is read, the fail on the
    size too (OBSERVED, held only: 3a16 writes R02, then 3a17 fails)"""
    n = m.c16
    w = m.A(m.x)
    if w[0] == REF and m.M(w[1])[0] == VECT and 'wvect_refo_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199342697, HELD 9
        # words 3a00-3a02 0b43 0b44 0b65 3a03 3a07 3a16): through one REFo
        # to an MRB-off long vector: A[x] := it, the cell freed onto R19
        # (VECT0x), then the same test.  Injection 'wvect_refo_off'
        v = m.M(w[1])
        m.setA(m.x, v)
        free_refo(m, w, VECT0 | 1)
    elif w[0] == REF and m.M(w[1])[0] == VECT | 1 and 'wvect_refo_x_off' not in pimf.INJECTED:
        # (an MRB-on one: the cell kept, 3a06; 200180729.  Injection
        # 'wvect_refo_x_off')
        v = m.M(w[1])
        m.setA(m.x, v)
    elif w[0] == REF | 1 and m.M(w[1])[0] == VECT and 'wvect_refx_o_off' not in pimf.INJECTED:
        # MC-F4 (2026-12-30; MODEL-STARTED, the sweep's census 201066767):
        # through one REFx to an MRB-off long vector, HELD 8 words 3a04
        # 3a05 0b43 0b44 0b65 3a06 3a07 3a16: A[x] := it with its MRB on,
        # nothing freed (the REFx's path is shared), then the same test.
        # INFERENCE.  Injection 'wvect_refx_o_off'
        v = (VECT | 1, m.M(w[1])[1])
        m.setA(m.x, v)
    else:
        v = guard_operand(m, m.x)
    if v is None:
        return
    if v[0] & ~1 != VECT:
        fail_alt_plus1(m)
        return
    h = m.M(v[1])
    if h[0] != VDESC:
        raise Unreached('wait_vector: header %s' % fmt(h))
    ok = m.M(v[1] + 1)[1] == n
    if ok or 'wv_sp_on_fail_off' not in pimf.INJECTED:
        m.setR(2, (v[0], h[1]))
    if not ok:
        fail_alt_plus1(m)


def atomic(w):
    return w[0] & ~1 in (INT, ATOM)


@routine('wait_constant')
def wait_constant_39d0(m):
    """... on: A[x] held with its MRB on is re-stamped MRB off and the
    pass ends without the end word's R04 + 1 when its tag is not the
    immediate's INTo (OBSERVED, held only: S_DIRECT_MRB_ROW's row 5 against
    S_MATCH_DIRECT_MRB's row 1, as wait_vector_0)"""
    k = m.M(m.pc + 1)
    w = m.A(m.x)
    v, refs = sderef(m, w) if w[0] == REF else (None, ())
    if v is not None and len(refs) == 1 and v[0] == INT \
            and 'wc_refo_off' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 67961, HELD 4
        # words 39c0-39c3): through one REFo to an MRB-off atomic value:
        # A[x] := the value (39c0), the REFo's cell freed onto R19 (39c2:
        # [MAR1] := R19's word, R19 := MAR1, whose tag is the S-stage
        # stand-in's 00, OURS: setup's last-pointer MAR1), then the compare
        # as held directly.  Only an INTo (the immediate's tag) was run: an
        # ATOMo (synth_data wait_constant 5) ends without the end word's R04
        # + 1 on the held words, NOT modelled.  Other chains and values
        # raise.  Injection
        # 'wc_refo_off' (the old raise)
        m.setA(m.x, v)
        free_refo(m, refs[0], 0)
    else:
        v = guard_operand(m, m.x)
    if v is None:
        return
    if not atomic(k):
        raise Unreached('wait_constant on %s' % fmt(k))
    if (v[0] & ~1, v[1]) != (k[0] & ~1, k[1]):
        fail_alt_plus1(m)
        return
    if v[0] & 1 and 'wc_keep_mrb' not in pimf.INJECTED:
        m.setA(m.x, (v[0] & ~1, v[1]))
        if v[0] & ~1 != INT:        # another tag than the immediate INTo: row 5
            m.jump(m.pc + 2)
            return
    end_word(m, m.pc + 2)


@routine('get_constant')
def get_constant_3860(m):
    """VPIM's unify: an unbound variable := C, MRB off; C itself: on"""
    k = m.M(m.pc + 1)
    kind, w, refs = chain_end(m, m.A(m.x))
    if not atomic(k):
        raise Unreached('get_constant of %s' % fmt(k))
    if kind == 'var':
        m.setM(w[1], (k[0] & ~1, k[1]))
        end_word(m, m.pc + 2)
        return
    if kind == 'hook' and 'gc_hook_off' not in pimf.INJECTED:
        # (a hooked variable: bound and woken as get_integer's; F4
        # thirty-third milestone, OBSERVED ipl:boot/0 199340031, HELD 40
        # words 3870-3872 0c06 0c07 0c46 0c54 0c55 09fc .. 0b24 0a30 0a31
        # 0a22.  Injection 'gc_hook_off')
        import unify
        unify.bind_hook(m, w, refs, (k[0] & ~1, k[1]))
        m.jump(m.pc + 2)
        return
    if kind == 'value' and not refs and (w[0] & ~1, w[1]) == (k[0] & ~1, k[1]):
        m.jump(m.pc + 2)            # C held directly: no end word (OBSERVED)
        return
    raise Unreached('get_constant: %s (%s) against %s: not modelled' % (fmt(w), kind, fmt(k)))


@routine('jump')
def jump_24bd(m):
    """to the label; R04 := the label + 1 with the tag 00 (OBSERVED: 24bd
    R04 := MDR2 + 1, MDR2 the label as the S-stage form gives it, tag 00:
    the tag NOT decided)"""
    a = m.label()
    m.setR(4, (0, a + 1))
    m.npc = a


@routine('diff')
def diff_3477(m):
    a = guard_operand(m, m.x)
    if a is None:
        return
    b = guard_operand(m, m.y)
    if b is None:
        return
    if not atomic(a) and not atomic(b):
        raise Unreached('diff on two terms not atomic (the CSP\'s "Illegal DIFF")')
    if atomic(a) and atomic(b) and (a[0] & ~1, a[1]) == (b[0] & ~1, b[1]):
        fail_alt_plus1(m)
