"""pimf: built-ins and collects (b_*, integer, and, hash, new_atom,
display_console, collect_*, put_variable,
put_constant).  See pimf.py for the labels."""
import pimf
from pimf import routine, Unreached, fmt, M32, INT, ATOM, LIST, REF, REFx, UNDF, STRG, CDESC, VECT0, COD, VECT, VDESC
from guards import FREE_STAMP, sderef, free_refo, fail_alt
from state import MHOOK
VECT1 = 0x12       # VECT1o, R19's free-cell stamp (0dc2)


def int_operand(m, n):
    """a body's first operand: an INT held directly, or through one REFo
    (dereferenced by 0ce0, the REFo's cell freed onto R19 with the REFo's
    own tag; b_add 2928, 12 words, HELD 636) or one REFx (0ce0, nothing
    freed: the MRB on, a shared reference; SYNTHETIC, setup
    ODPF2_OTHER_TAGS, F3 family (A))"""
    w = m.A(n)
    if w[0] == INT:
        return w
    ba = n == m.x and any(k == m.name and o == w[0] for k, o, _e in BA_UNBOUND)
    hooked = {e for k, o, e in BA_UNBOUND if k == m.name and o == w[0] and e != UNDF} \
        if ba and 'ba_hooked_off' not in pimf.INJECTED else ()
    v, refs = sderef(m, w, hooked=hooked)
    if v is None and ba and len(refs) == 1 \
            and (m.name, w[0], m.M(refs[0][1])[0]) in BA_UNBOUND \
            and 'ba_unbound_off' not in pimf.INJECTED \
            and BA_UNBOUND_INJ.get((m.name, w[0], m.M(refs[0][1])[0])) not in pimf.INJECTED:
        # F4 twenty-first milestone, owner decision 31: x through one REF
        # to an unbound variable: the entry's unbound row (setup
        # ODPF2_UNBOUND_ROW, entry | 4 = 'call 0d87') -> 0dd9 -> 4d80, the
        # shared suspension (decision 25).  OBSERVED once per triple
        # (BA_UNBOUND).  Injections 'ba_unbound_off' (the old raise),
        # 'ba_hooked_off' (the HOOKx end raises again)
        body_builtin_suspend(m, w, refs, 1)
    if v is not None and v[0] == INT | 1 and len(refs) == 1 and refs[0][0] == REFx \
            and 'refx_intx_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 5206, the woken
        # b_add: x a REFx to the INTx its variable was bound to): the entry
        # as for a REFx to an INTo (0ce1 returns, 2929 adds the value),
        # nothing freed.  Injection 'refx_intx_off' (the old raise)
        return (INT, v[1])
    if v is None or v[0] != INT or len(refs) != 1 or refs[0][0] not in (REF, REFx):
        raise Unreached('%s: operand %s' % (m.name, fmt(w)))
    if refs[0][0] == REF:
        free_refo(m, refs[0])
    return v


# decision 31's (kind, x as held, the end's tag) run on ipl:boot/0, as
# setup.ODPF2_UNBOUND (f4_count F4_SETUP): 5131, 5138, 5140
BA_UNBOUND = {('b_add', REFx, UNDF), ('b_multiply', REFx, 0x0b), ('b_add', REF, UNDF),
              ('b_multiply', REFx, UNDF),     # F4 twenty-second: 72596
              ('b_and', REF, UNDF),           # F4 twenty-third: 556199
              ('b_or', REF, UNDF),            # F4 twenty-third: 556206
              ('b_and', REFx, UNDF),          # F4 twenty-third: 556208
              ('b_multiply', REF, UNDF),      # F4 twenty-third: 562452
              # F4 twenty-fifth: 760052 (x a REFx to UNDF)
              ('b_shift_left', REFx, UNDF),
              ('b_shift_right', REF, UNDF),   # F4 twenty-fifth: 760056
              ('b_shift_left', REFx, 0x0b),   # F4 twenty-fifth: 760078 (hooked by 760052's goal)
              ('b_subtract', REFx, 0x0b),     # F4 twenty-eighth: 15191589
              ('b_subtract', REFx, UNDF),     # F4 thirty-third: 199418388
              ('b_modulo', REF, UNDF)}        # F4 thirty-third: 199481998
# the twenty-fifth milestone's arms, each with its own injection (the old raise)
BA_UNBOUND_INJ = {('b_shift_left', REFx, UNDF): 'bshl_unbound_off',
                  ('b_shift_right', REF, UNDF): 'bshr_unbound_off',
                  ('b_shift_left', REFx, 0x0b): 'bshl_hookx_off',
                  ('b_subtract', REFx, UNDF): 'bsub_unbound_x_off',
                  ('b_modulo', REF, UNDF): 'bmod_unbound_off',
                  ('b_subtract', REFx, 0x0b): 'bsub_hookx_off'}
# collect_value's string records run (the words L after the record word; F4
# twenty-first milestone, ipl:boot/0 5232 and 7296; 1987: twenty-second, 67547)
CVAL_STRG_RUN = {2, 423, 420, 1987, 1984,
                 8}           # F4 twenty-third: 248288


def strg_record_free(m, rec, first=None):
    """collect_value's string record onto its size class (10 : k) (3076
    30b7-30bb / 30c0-30c4 30a0 30a7 3097 3098; collect_value_3000's note):
    L = the record word's low 24 bits, k = L + 1 under 8, else 4 + the bit
    length of L.  first: what runs before (the REFo's free)"""
    ln = m.M(rec)[1] & 0xffffff
    if ln == 0 and 'cval_strg0_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 64951, HELD 7
        # words 3010 3036 3076 30b7 30b8 30b5 3077): the empty string's
        # one-cell record onto R19 ([rec] := R19's word, R19 := {VECT0x,
        # rec}).  Injection 'cval_strg0_off'
        if first is not None:
            first()
        m.setM(rec, m.R(0x19))
        m.setR(0x19, (VECT0 | 1, rec))
        return
    if ln == 1 and 'cval_strg1_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199482043, HELD 8
        # words 3010 3036 3076 30b7-30b9 30b6 3077): a two-cell record onto
        # R1a.  Injection 'cval_strg1_off'
        if first is not None:
            first()
        old = m.R(0x1a)
        m.setM(rec, (VECT0 | 1, old[1]))
        m.setR(0x1a, (VECT0 | 1, rec))
        return
    k = ln + 1 if ln < 8 else 5 + ln.bit_length()
    if ln >= 8 and 'cval_strg_class_minus1' in pimf.INJECTED:
        k -= 1                  # the old reading, 4 + the bit length of L
    # F4 twenty-sixth milestone (OBSERVED ipl:boot/0 13183658, L 940,
    # HELD 18 words): a length not run by itself takes the class formula
    # above.  INFERENCE for each length first met by the rule (listed in
    # f4.md).  Injection 'cval_strg_rule_off' (only CVAL_STRG_RUN)
    if ln not in CVAL_STRG_RUN and 'cval_strg_rule_off' in pimf.INJECTED:
        raise Unreached('collect_value of a string record of %d words, not run' % ln)
    # F4 thirtieth milestone (owner decision 2026-12-16, "do recommended";
    # OBSERVED ipl:boot/0 7296, L 423, HELD 11 words 3018 3036 3037 3076
    # 30b7-30ba 30c0 30c1 3077): a record of 256 words or more goes on no
    # free list.  30c0 forms CNDF 2 on L >> 8 (f4_count cv_page_cnd,
    # INFERENCE, word-scoped) and 30c1's 'return?' is taken when L >> 8 is
    # not zero, back to 3076's call, 3077 end: only the REFo's cell is
    # freed.  Such strings come off the heap top R1f (vector.py NS_TOP_RUN,
    # n > 256), never off a class list; VPIM's s_ReclaimString reclaims
    # them by pages (HELD-SOURCE for the algorithm, not the microcode).
    # The earlier reading classed them (10 : d) (5 + the bit length,
    # capped at d; the cap, cval_strg_cap_off, only ever applied here), and
    # the twenty-ninth's 30c1 / 30c2 low-byte reading is only reached for
    # L < 256, where it equals the bit-length class.
    # Injection 'cval_strg_big_off' (the old rule: onto (10 : d))
    if ln >= 256:
        if 'cval_strg_big_off' not in pimf.INJECTED:
            if first is not None:
                first()
            return
        k = 13
    if first is not None:
        first()
    if k == 9 and 'cval_strg_r1b_off' not in pimf.INJECTED:
        # F4 twenty-third milestone (OBSERVED ipl:boot/0 248288, L 8, HELD
        # 14 words .. 30b7-30b9 30c0-30c4 30a4): row 4 of the multiway
        # 30c4 'jump 30a0 | jr' is 30a4 'R1b <- {VECT0x, MAR1}; [MAR1] <-
        # MDR2', MDR2 = 30c2's {VECT0x, R1b}: a record of 9 to 16 cells
        # goes on R1b (the list new_string takes 9-13 cells from,
        # NS_R1B_RUN), so the rows 30a0-30a4 are the classes d, c, b, a and
        # R1b (9), and k = 5 + the bit length of L (L 8: 9 cells, the
        # 16-cell class).  The earlier 4 + bit length gave the same class
        # for every L run before (420-1987, capped at d); the rival is
        # caught here (injection 'cval_strg_class_minus1': (10 : 8)).
        # Injection 'cval_strg_r1b_off' ((10 : 9) as the other classes)
        old = m.R(0x1b)
        m.setM(rec, (VECT0 | 1, old[1]))
        m.setR(0x1b, (VECT0 | 1, rec))
        return
    head = 0xa0000000 + k
    old = m.M(head)
    m.setM(head, (VECT0 | 1, rec))
    m.setM(rec, old)


# arith (b_add, b_subtract): arith.py (F3 family (A))


# b_shift_left: arith.py (F3 family (A))


# and: arith.py (F3 family (A))


@routine('integer')
def integer_3ac1(m):
    """A[x] an INT: on (HELD 424); the fail arm NOT run"""
    if m.A(m.x)[0] != INT:
        raise Unreached('integer: the fail arm')


# integer_to_floating_point (23:FC, the string arm HELD 390 / 571 / 965):
# float.py (F3 family (F))


@routine('hash')
def hash_26e1(m):
    """A[y] := the hash of A[x], A[z] := A[x]: a string's descriptor word
    count plus the mix of its first and last words (the firmware's 26e9-
    26f6 = pimm.Machine.i_hash, ref/pu/check_hash.py; HELD 417)"""
    w = m.A(m.x)
    if w[0] in (INT, ATOM) and 'hash_atomic_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199291437, HELD 5
        # words 26e1-26e4 26c2, atoms): the value itself.  Injection
        # 'hash_atomic_off' (the old raise)
        m.setA(m.y, (INT, w[1]))
        m.setA(m.z, w)
        return
    if w[0] & ~1 != STRG:
        raise Unreached('hash of %s' % fmt(w))
    d = m.M(w[1])
    if d[0] != CDESC:
        raise Unreached('hash: no descriptor')
    h = d[1] & 0xffffff
    if h:
        a, b = m.M(w[1] + 1)[1], m.M(w[1] + h)[1]
        h += a + (a >> 16) + (a >> 24) + (b << 1) + (b >> 15) + (b >> 23)
    m.setA(m.y, (INT, h & M32))
    m.setA(m.z, w)


@routine('new_atom')
def new_atom_1e40(m):
    """A[x] := the next atom, (10 : 68); (10 : 68) + 1, (10 : 69) - 1, the
    supply's count (1e40-1e47; u3e ATOM_SUPPLY, meaning INFERENCE; HELD
    475); the empty supply (supply_atom_number) NOT run.  F4 tenth
    milestone: 1e44 tests (10 : 68)'s tag ATOM (CNDF 9) and 1e45's JMPF e
    takes 1e54 -> 4e4f, the slow arm (the builtin table 32d2, the goal
    deferred), when it is not one: START 20b4 leaves {INT, 0} there on the
    firmware-order route (boot0's 896).  That arm is NOT run here"""
    a, n = m.M(0xa0000068), m.M(0xa0000069)
    if 'new_atom_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: 1e43 'W10 <- MAR1 - YR' (mekbn rtl):
        # the supply's cell less one, {INT, a0000067}; OBSERVED on 309
        # new_atoms.  INFERENCE, word-scoped.  Injection 'new_atom_w10_off'
        m.w10 = (INT, ATOM_WAITERS)
    if (a is None or a[0] & ~1 != ATOM) and 'new_atom_slow_off' not in pimf.INJECTED:
        if 'new_atom_defer_off' in pimf.INJECTED:
            raise Unreached('new_atom: (10 : 68) %s is not an atom: the slow arm 1e54 (the deferred'
                            ' goal, the builtin table), not run' % (fmt(a) if a else 'unwritten'))
        return new_atom_defer(m)
    if n[1] <= 1:
        raise Unreached('new_atom: the supply runs out')
    m.setA(m.x, a)
    m.setM(0xa0000068, (a[0], a[1] + 1))
    m.setM(0xa0000069, (n[0], n[1] - 1))


BLT_TABLE, DCODE_TABLE, ATOM_WAITERS = 0x3200, 0x300, 0xa0000067
GOAL_TAG, HOOK_TAG, FPREC_TAG, MOD_TAG, VECT3o = 0x3c, 0x0a, 0x39, 0x27, 0x16


def new_atom_defer(m):
    """F4 eleventh milestone: new_atom's slow arm (1e54 -> 4e4f-4ede ->
    1e55-1e5b; HELD 100 words at boot0's 896, ipl_loader:set_ipl_atoms/3,
    with decision 8's BLT_RULES and BLT_OURS applied; the same writes as
    u3e_blttbl's NA_PINNED probe at u3e 475).  The builtin goes on as a
    deferred goal, OBSERVED at this one entry:
      the builtin table's word [3200 + opcode] (4e84-4e85, opcode = the
        IR's top byte) gives MRB << 24 | inputs << 20 | outputs << 16
        (decision 8's rule); only MRB 0, inputs 0, outputs 1 run;
      R10's record a: cell 0 := {GOAL, inputs + outputs} (4e98);
      a fresh variable v off R19, [v] := {UNDF, v} (4ecc-4ed1: its own
        address, not set_variable's 0), R17 := A[x] := cell 1 := {REFo, v};
      cell 12 := the D-code [300 + opcode] (4eec-4ef4, a COD word: decision
        8's 3d2 {COD, 2d2}, OURS);
      cell 14 := {VECT3o, b}, b a 3-cell record off (10 : 3) holding R13,
        {MOD, m}, {INT, pc - m} (4e8b -> 3331-3346, 4ed7-4ede: the
        merger record's parent info, heap.merge's form; R13, not the old
        cell 14: told apart by a poked R13);
      cell 15 := (10 : 67) as it was, (10 : 67) := {HOOKo, a}: the atom
        supply's waiters (supply_atom_number wakes them, u3e_atom.py);
      R10 := R1b's word (its tag too), R1b := its link (3349); crr - 1,
        R16 + 1;
      R03 := {INT, -1} (the output loop's lc).
    The instruction ends there; the clause goes on with A[x] unbound.
    Injections 'new_atom_defer_off' (the old raise), 'new_atom_r13_cell14'
    (b's cell 0 := the record's old cell 14), 'new_atom_var_zero' ([v] :=
    {UNDF, 0})"""
    op = m.cell[1] >> 24 & 255
    w = m.M(BLT_TABLE + op)
    mrb, n_in, n_out = w[1] >> 24 & 1, w[1] >> 20 & 15, w[1] >> 16 & 15
    if (mrb, n_in, n_out) != (0, 0, 1):
        raise Unreached('new_atom: the builtin table word %s (MRB %d, %d in, %d out), not run'
                        % (fmt(w), mrb, n_in, n_out))
    code = m.M(DCODE_TABLE + op)
    if code[0] != COD:
        raise Unreached('new_atom: the D-code %s is not a COD word (4ef5), not run' % fmt(code))
    nxt = m.R(0x1b)
    link = m.M(nxt[1])
    refill = link == pimf.NIL and 'new_atom_refill_off' not in pimf.INJECTED
    if link[0] == ATOM and not refill:
        raise Unreached('new_atom: the R1b refill (3349) not run')
    g = m.R(0x10)
    a = g[1]
    from heap import code_module
    mod = code_module(m, m.pc)
    b = m.popn(3)
    old14 = m.M(a + 14)
    m.setM(b, old14 if 'new_atom_r13_cell14' in pimf.INJECTED else m.R(0x13))
    m.setM(b + 1, (MOD_TAG, mod))
    m.setM(b + 2, (INT, m.pc - mod))
    m.setM(a, (GOAL_TAG, n_in + n_out))
    v = m.pop1()
    m.setM(v, (UNDF, 0 if 'new_atom_var_zero' in pimf.INJECTED else v))
    m.setR(0x17, (REF, v))
    m.setA(m.x, (REF, v))
    m.setM(a + 1, (REF, v))
    m.setM(a + 12, code)
    if 'new_atom_cell13_off' not in pimf.INJECTED:
        # F4 fourteenth milestone (OBSERVED, boot/0 1057: a fresh refill
        # record, cell 13 {INT, 0} before): 4ed8 / 4ed9 [a + 13] := R12.
        # Every record before was a reused goal's, whose cell 13 already
        # held R12.  Injection 'new_atom_cell13_off'
        m.setM(a + 13, m.R(0x12))
    m.setM(a + 14, (VECT3o, b))
    m.setM(a + 15, m.M(ATOM_WAITERS))
    m.setM(ATOM_WAITERS, (HOOK_TAG, a))
    m.setR(0x10, nxt)       # R1b's word whole, its tag too (boot0 913: {VECT0x, ..})
    if refill:
        # F4 fourteenth milestone (OBSERVED, ipl:boot/0 1057, 231 held
        # words): R1b's last record taken, its link nil: the refill
        # (3350 -> 336b-3375, pimf.refill_records), as create_shoen's.
        # Injection 'new_atom_refill_off' (the old raise)
        pimf.refill_records(m)
    else:
        m.setR(0x1b, link)
    crr = m.R(0x15)
    m.setR(0x15, (crr[0], (crr[1] - 1) & M32))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    m.setR(3, (INT, M32))


def body_builtin_suspend(m, w, refs, pos, prior=()):
    """the operand subroutine 0d87's suspension (0dd9 -> 4d80): a body
    built-in's first operand A[x] unbound through one REFo.  A[x] := the
    REF the dereference stopped at (0dd9), then bb_suspend.  OBSERVED once
    (ipl:boot/0 3827, new_string on an unbound Length, 125 held words).
    NOT run (raised): the operand at another position (0d88), a chain of
    more than one REF.  Injection 'bb_suspend_off' (the old raise)"""
    if 'bb_suspend_off' in pimf.INJECTED:
        raise Unreached('%s: operand %s (unbound, or a chain)' % (m.name, fmt(w)))
    chain2 = pos == 1 and len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
        and 'bb_suspend_chain2_off' not in pimf.INJECTED
    if chain2:
        # F4 twenty-seventh milestone (owner decision 35, OBSERVED ipl:boot/0
        # 13474512, set_vector_element's V: 0d8e 0d8f 0d90 0dc0 0d93 0d94
        # 0dd2 0de0 0dd9): a chain of two REFo to an unbound variable.  0d93
        # frees the middle cell (the first REFo's) onto R19 ('[MAR1] <-
        # MDR1', MDR1 := R19 at 0dc0), the tag VECT1o as 0dc2's; the
        # suspension then runs on the second REFo as for one.  INFERENCE
        # (the held words, one case).  Injection 'bb_suspend_chain2_off'
        free_refo(m, refs[0], VECT1)
        refs = refs[1:]
    if pos not in (1, 2, 3) or len(refs) != 1 or refs[0][0] not in (REF, REFx) \
            or pos == 3 and 'bb_suspend_pos3_off' in pimf.INJECTED \
            or pos == 2 and 'bb_suspend_pos2_off' in pimf.INJECTED \
            or len(prior) < pos - 1:
        # (a caller that does not give the operands before: that body's
        # suspension on this operand is not run)
        raise Unreached('%s: a suspension on operand %d through %d REFs, not run'
                        % (m.name, pos, len(refs)))
    if pos == 3 and 'bb_suspend_prior_off' not in pimf.INJECTED:
        # F4 twenty-third milestone (OBSERVED, ipl:boot/0 247030 / 247070,
        # set_string_element's E unbound): the exit 0dd2 -> 0de0-0de2 ->
        # 0ddb -> 0de4 -> 0de5 writes the operands before it back as the
        # routine loaded them: 0ddb opd9 := XR (0de0's R11, operand 1's
        # value), XR := R12 (select d = W(EM1 12), operand 2's), 0de4
        # opda := XR, then 0de5 opdb := MAR1 (the REF).  Injection
        # 'bb_suspend_prior_off' (A[x], A[y] left as held)
        m.setA(m.x, prior[0])
        m.setA(m.y, prior[1])
    if pos == 2 and 'bb_suspend_prior_off' not in pimf.INJECTED:
        # (F4 twenty-third milestone, OBSERVED ipl:boot/0 556211,
        # new_instruction's Value: 0dda 'opd9 <- XR', operand 1's value)
        m.setA(m.x, prior[0])
    m.setA((m.x, m.y, m.z)[pos - 1], refs[-1])
    bb_suspend(m, refs[-1], None)


# the (MRB, inputs, outputs) shapes of the builtin table word run on the
# held words (OBSERVED): new_string (2, 1), string_operation (2, 2),
# b_string (1, 3)
BB_SHAPES = {(0, 2, 1), (0, 2, 2), (0, 1, 3), (0, 1, 1),     # + new_vector (F4 twentieth)
             (0, 3, 2),                                    # + set_vector_element (F4 twenty-first)
             (0, 5, 2),                                    # + create_shoen (F4 thirty-third)
             (0, 3, 1)}                                    # + set_string_element (F4 twenty-third)


def bb_suspend(m, var_ref, ops):
    """F4 eighteenth milestone, owner decision 25: the shared suspension
    code 4d80-4dbc of a body built-in that met an unbound input (OBSERVED
    on the held words, with decision 25's cells laid and 4d82's constant
    EM2 1: ipl:boot/0 3827 new_string (2 in, 1 out, from 0d87), 3853
    string_operation (2 in, 2 out, a vector element, from 572f), 4118
    b_string (1 in, 3 out, from 0d87; outputs through opda, opdb, opd8)).  The
    goal is made as new_atom's deferred goal (4e9c -> 4e84-4ef4, the same
    words) and hooked on the variable:
      R16 + 1, crr - 1 (4d80-4d82: the constant EM2 1, NOT discriminated);
      the builtin table's [3200 + opcode] gives MRB 0, inputs n, outputs k
        (decision 25's 32xx); R10's record a: cell 0 := {GOAL, n + k};
      cell 14 := {VECT3o, b}, b a 3-cell record holding R13, {MOD, m},
        {INT, pc - m}; cell 13 := R12 (only for code at c0000000 or above:
        4e8a; a D-code at a low cell skips them); cell 12 := [300 +
        opcode] (3xx);
      cells 1..n := the input operands' registers A[ops[0..n-1]] as the
        routine left them (4e9f-4ea1, opd9 / opda, not dereferenced);
      each output j (operand ops[n + j]): a fresh variable v off R19, [v]
        := {UNDF, v}, cell n + 1 + j := R17 := A[ops[n + j]] := {REFo, v}
        (4ecc-4ec6, the second through opd8 at 4eb9-4eba);
      R10 := {HOOKo, R1b's cell}, R1b := its link (4d84-4d86, 3349);
      the variable (var_ref's cell, a REFo): {UNDF, any} -> cell 15 := []
        and [var] := {HOOKo, a} (4d88-4dbc, the UNDF row 4d90);
      R03 := -1 (the output loop's lc); R04 := {COD, pc + the instruction's
        cells} (4ec7-4ec8 and 4d87: pc + 1, pc + 2 for a two-cell one).
    The instruction ends (4dbc, the built-in's own call frame dropped:
    f4_count 'bb_susp_frame_*').  NOT run (raised): a variable already
    hooked, MRB 1, input / output counts other than BB_SHAPES'.
    R1b's refill when its link is nil (pimf.refill_records).  Injections 'bb_susp_hook_old' (cell 15 := the
    variable's old word), 'bb_susp_r04_one' (R04 := pc + 1 always)"""
    op = m.cell[1] >> 24 & 255
    var = var_ref[1]
    old = m.M(var)
    hooked = var_ref[0] == REFx and old[0] == HOOK_TAG | 1 \
        and 'bb_susp_hooked_off' not in pimf.INJECTED
    if var_ref[0] not in (REF, REFx) or old[0] != UNDF and not hooked:
        raise Unreached('%s: the suspension on %s holding %s, not run'
                        % (m.name, fmt(var_ref), fmt(old)))
    ent = m.M(BLT_TABLE + op)
    mrb, n_in, n_out = ent[1] >> 24 & 1, ent[1] >> 20 & 15, ent[1] >> 16 & 15
    if ops is None:
        # the operands in the instruction's order: x, y, z and, for four,
        # the second cell's top byte (b_string 4118: opd8 at 4eba)
        from vector import second_w4
        ops = (m.x, m.y, m.z) + ((second_w4(m),) if n_in + n_out == 4 else ())
        if n_in + n_out == 5:
            # set_vector_element (F4 twenty-first milestone, ipl:boot/0
            # 5134): w4, w5 the second cell's two top bytes (structs'
            # set_vector_element_5007's layout)
            w45 = m.M(m.pc + 1)[1]
            ops = (m.x, m.y, m.z, w45 >> 24, w45 >> 16 & 0xff)
        if n_in + n_out == 7:
            # create_shoen: the second cell's four bytes
            r7 = m.M(m.pc + 1)[1]
            ops = (m.x, m.y, m.z) + tuple(r7 >> k & 255 for k in (24, 16, 8, 0))
        ops = ops[:max(2, n_in + n_out)]      # new_vector (1 in, 1 out): x, y
    if (mrb, n_in, n_out) not in BB_SHAPES or n_in + n_out != len(ops):
        raise Unreached('%s: the builtin table word %s (MRB %d, %d in, %d out), not run'
                        % (m.name, fmt(ent), mrb, n_in, n_out))
    code = m.M(DCODE_TABLE + op)
    if code[0] != COD:
        raise Unreached('%s: the D-code %s is not a COD word (4ef5), not run' % (m.name, fmt(code)))
    nxt = m.R(0x1b)
    link = m.M(nxt[1])
    refill = link == pimf.NIL and 'bb_susp_refill_off' not in pimf.INJECTED
    if link[0] == ATOM and not refill:
        raise Unreached("%s: the suspension with R1b's refill (3349), not run" % m.name)
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    crr = m.R(0x15)
    m.setR(0x15, (crr[0], (crr[1] - 1) & M32))
    a = m.R(0x10)[1]
    if m.pc >= 0xc0000000 or 'bb_susp_dcode_parent' in pimf.INJECTED:
        # 4e8a: R04 - c0000000, carry (CND1_WORDS): code in the heap, a
        # module's: the parent record b and cells 13 / 14 (4e8b-4ede).  A
        # D-code (pc a low cell, OBSERVED ipl:boot/0 4218: string_operation
        # at 240 suspending again) skips to 4e8f: cells 13 / 14 keep what
        # the record held.  Injection 'bb_susp_dcode_parent' (made anyway)
        from heap import code_module
        mod = code_module(m, m.pc)
        b = m.popn(3)
        m.setM(b, m.R(0x13))
        m.setM(b + 1, (MOD_TAG, mod))
        m.setM(b + 2, (INT, m.pc - mod))
        m.setM(a + 13, m.R(0x12))
        m.setM(a + 14, (VECT3o, b))
    m.setM(a, (GOAL_TAG, n_in + n_out))
    for k in range(n_in):
        m.setM(a + 1 + k, m.A(ops[k]))
    m.setM(a + 12, code)
    for j in range(n_out):
        v = m.pop1()
        m.setM(v, (UNDF, v))
        m.setM(a + 1 + n_in + j, (REF, v))
        m.setR(0x17, (REF, v))
        m.setA(ops[n_in + j], (REF, v))
    m.setR(0x10, (HOOK_TAG, nxt[1]))      # 4d85: {HOOKo, R1b's cell} (OBSERVED)
    if refill:
        # R1b's last record taken, its link nil (OBSERVED, ipl:boot/0 4013,
        # string_operation's second suspension, 194 more held words): the
        # refill 3350 -> 336b-3375 (pimf.refill_records), as new_atom's /
        # create_shoen's.  Injection 'bb_susp_refill_off' (the raise)
        pimf.refill_records(m)
    else:
        m.setR(0x1b, link)
    m.setM(a + 15, old if hooked or 'bb_susp_hook_old' in pimf.INJECTED else pimf.NIL)
    # through a REFx (F4 twenty-first milestone, decision 31, OBSERVED
    # ipl:boot/0 5131): the hook keeps the path's MRB, {HOOKx, a} (PDSS's
    # MRBON on a shared path).  Injection 'bb_susp_hookx_off' ({HOOKo, a})
    shared = var_ref[0] == REFx and 'bb_susp_hookx_off' not in pimf.INJECTED
    m.setM(var, (HOOK_TAG | 1 if shared else HOOK_TAG, a))
    m.setR(3, (INT, M32))
    ncells = 2 if len(ops) > 3 and 'bb_susp_r04_one' not in pimf.INJECTED else 1
    if ncells == 1 and 'bb_susp_dcode_next' not in pimf.INJECTED:
        # the next instruction as the A stage left it in R04: for a D-code
        # cell (pc 2c0, b_add's second suspension, OBSERVED ipl:boot/0
        # 199293807, F4 thirty-third milestone) decision 25's continuation,
        # not pc + 1.  Injection 'bb_susp_dcode_next' (pc + 1)
        m.jump(pimf.a_stage_r04(m.pc)[1])
    else:
        m.jump(m.pc + ncells)
    raise pimf.InstrEnd()


@routine('supply_atom_number')
def supply_atom_number_1e5c(m):
    """supply_atom_number(X, Y, ^Done) (22:B9 x y z; F4 fourteenth
    milestone, OBSERVED at ipl:boot0 1733, top:go1/4's (512, 15872), 98
    held words, the same writes as u3e_atom.py's supply_1 probe): the
    empty-supply arm (1e64 on (10 : 68)'s tag, START's {INT, 0}):
      (10 : 68) := {ATOM, X} (the next atom), (10 : 69) := {INT, Y} (the
        count) (1e6d-1e6f);
      the waiters at (10 : 67) (new_atom's deferred goals, chained through
        cell 15) each pushed by its priority (1e70-1e76 -> 4d1a, as
        shoen._push_prio; their entry already holding goals here);
      (10 : 67) := [], A[z] := {INT, 0} (Done bound at once: 1e77 / 1e78).
    The full-supply arm 1e65 (a second block held, Done a fresh variable
    hooked at (10 : 67), u3e_atom's supply_2) and X / Y not integers are
    NOT run.  Contract: pimm.py i_supply_atom_number; the PIMOS sources'
    atom_number_server.  Injection 'supply_atom_off', 'supply_wake_off'"""
    if 'supply_atom_off' in pimf.INJECTED:
        raise Unreached('supply_atom_number: not modelled (injection)')
    x, y = m.A(m.x), m.A(m.y)
    if x[0] != INT or y[0] != INT:
        raise Unreached('supply_atom_number: X %s, Y %s not integers, not run' % (fmt(x), fmt(y)))
    cur = m.M(0xa0000068)
    if cur[0] & ~1 == ATOM and m.M(ATOM_WAITERS) == pimf.NIL and 'supply_full_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 2053 with the node
        # count 1, HELD 45 words 1e5c .. 1e64-1e69 3d6a-3d78 1e6a-1e6c): a
        # block held already: the second one goes to (10 : 6a) / (10 : 6b);
        # Done is bound later: two new variables, a {COD, 210} goal on them
        # (3d6a, as merger_goal's, not pushed), the first hooked to the goal
        # and left at (10 : 67) as {REFo, it} (new_atom binds it), A[z] :=
        # {REFo, the second}.  Injection 'supply_full_off' (the old raise)
        import unify
        m.setM(ATOM_WAITERS + 3, (ATOM, x[1]))
        m.setM(ATOM_WAITERS + 4, (INT, y[1]))
        v1, v2 = m.pop1(), m.pop1()
        a = m.R(0x1b)[1]
        link = m.M(a)
        if link == pimf.NIL:
            pimf.refill_records(m)
        elif link[0] == pimf.ATOM:
            raise Unreached('supply_atom_number: an R1b link %s not run' % fmt(link))
        else:
            m.setR(0x1b, link)
        m.setM(a, (pimf.GOAL, 2))
        m.setM(a + 1, (REF, v1))
        m.setM(a + 2, (REF, v2))
        m.setM(a + 12, (pimf.COD, unify.MERGER_CODE))
        m.setM(a + 13, (INT, unify.MERGER_PRIO))
        m.setM(a + 14, m.R(0x13))
        m.setM(a + 15, pimf.NIL)
        crr = m.R(0x15)
        m.setR(0x15, (crr[0], (crr[1] - 1) & pimf.M32))
        m.setR(0x16, (INT, m.R(0x16)[1] + 1))
        m.setM(v1, (HOOK_TAG, a))
        m.setM(ATOM_WAITERS, (REF, v1))
        m.setA(m.z, (REF, v2))
        m.setR(3, (INT, 0xd))
        m.w10 = (INT, ATOM_WAITERS)
        return
    if cur[0] & ~1 == ATOM:
        raise Unreached('supply_atom_number: (10 : 68) %s, the full-supply arm 1e65 not run'
                        % fmt(cur))
    m.setM(0xa0000068, (ATOM, x[1]))
    m.setM(0xa0000069, (INT, y[1]))
    import shoen
    w = m.M(ATOM_WAITERS)
    while w != pimf.NIL:
        if w[0] != HOOK_TAG:
            raise Unreached('supply_atom_number: a waiter %s, not run' % fmt(w))
        g = w[1]
        w = m.M(g + 15)
        if 'supply_wake_off' not in pimf.INJECTED:
            shoen._push_prio(m, g)
    m.setM(ATOM_WAITERS, pimf.NIL)
    if 'supply_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: 1e6f 'MAR1, W10 <- as1_2 - MDR1'
        # (mekbn rtl), the waiters' cell {INT, a0000067}; OBSERVED at
        # ipl:boot/0 1931.  INFERENCE, word-scoped.  Injection
        # 'supply_w10_off'
        m.w10 = (INT, ATOM_WAITERS)
    m.setA(m.z, (INT, 0))
    m.setR(3, (INT, 2))         # 0d88's R03 := 2 (the second operand's loader), left


@routine('display_console')
def display_console_0e97(m):
    """the console request (0e97-0f33: wcs0 the string's length, wcs1-2 0,
    mcr 100, read by the CSP's register_halt): kept as the console line
    (HELD 56; u3_goals.cmp_console)"""
    w = m.A(m.x)
    if w[0] == INT and 'console_int_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199789144, the login
        # server's number after its line, HELD 28 words 0e97-0ea0 0f1f ..
        # 0f2f): an INTo: the request, no word of main memory or register
        # moved.  The line kept as the decimal, as pimm.py's.  Injection
        # 'console_int_off'
        m.console.append('%d' % (w[1] - (w[1] >> 31 << 32)))
        return
    if w[0] & ~1 != STRG:
        raise Unreached('display_console of %s' % fmt(w))
    d = m.M(w[1])
    n = d[1] >> 24 & 0xff
    data = b''.join(m.M(w[1] + 1 + i)[1].to_bytes(4, 'big') for i in range(d[1] & 0xffffff))
    m.console.append(data[:n].decode('latin-1'))
    if 'console_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: 0ec4 W10 := MAR1, the string's first
        # word's address, {INT, descriptor + 1} (the tag as held); OBSERVED
        # once (ipl:boot/0 13645736).  INFERENCE, word-scoped.  Injection
        # 'console_w10_off'
        m.w10 = (INT, (w[1] + 1) & pimf.M32)


@routine('collect_value')
def collect_value_3000(m):
    """A[x] atomic or with its MRB on: nothing to collect (3000 / 3014,
    1 word; HELD 57, 416).
    F4 fourth milestone (OBSERVED MODEL-STARTED, the distinct sweep):
      a LISTo held directly: back on R1a as collect_list does (200655680,
        27 segments: 3010 -> 3024 -> 3075);
      a VECT1o held directly: back on R19 ({R19's tag, v}, v := the old
        head; 193117215: 3028 -> 3074); a VECT6o: on the size-6 list (10 :
        6) as collect_vector's sizes 3 / 4 (200781347: 3032 -> 3078-307c);
      a REFo to an unbound variable or to a value with its MRB on:
        nothing (200881550, 191875483: 303a -> 30c5-30c9 -> 303b; 242023:
        3014).
    NOT run: a REFo to an MRB-off value (the held words free with R19 :=
    MAR2, unset by the s_tag form: 200656452, 200770775), a hooked
    variable (ref/pu stops at 1a2a), other sizes."""
    w = m.A(m.x)
    if w[0] & 1 or w[0] in (INT, ATOM):
        return
    if w[0] == pimf.COD and 'cval_code_off' not in pimf.INJECTED:
        return      # a code word: nothing (F4 thirty-third, 199333923, HELD 3010 303c; injection 'cval_code_off')
    if 'collect_value_off' in pimf.INJECTED:
        raise Unreached('collect_value of %s' % fmt(w))
    if 'cval_seventh_off' not in pimf.INJECTED:
        # F4 seventh milestone (the distinct sweep's collect_value GAPs):
        # the empty vector VECT0o: nothing (f4_arms cval_vect0o, HELD 2
        # words 3010 3026); a REFo to an MHOOKed variable: nothing, as to an
        # unbound one (cval_refo_mhook, HELD 8 words 3010 303a 30c5-30c9 303b)
        if w[0] == VECT0:
            return
        if w[0] == REF and m.M(w[1])[0] == MHOOK:
            return
    if w[0] == LIST:
        h = m.R(0x1a)
        m.setM(w[1], h)
        m.setR(0x1a, (h[0], w[1]))
        return
    if w[0] == VECT0 + 4 and 'cval_v2_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 21248, HELD 3 words
        # 3010 302a 3075): a VECT2o held directly back on R1a: its cell 0
        # := R1a's word, R1a := {VECT0x, it}.  Injection 'cval_v2_off'
        h = m.R(0x1a)
        m.setM(w[1], h)
        m.setR(0x1a, (VECT0 | 1, w[1]))
        return
    if w[0] == STRG and 'cval_strg_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 19411, HELD 17
        # words 3010 3036 3076 30b7-30c4 30a0 30a7 3097 3098 3077): an
        # MRB-off string held directly: its record onto its size class, as
        # through a REFo (strg_record_free).  Injection 'cval_strg_off'
        strg_record_free(m, w[1])
        return
    if w[0] == VECT and 'cval_long_off' not in pimf.INJECTED:
        # F4 twenty-third milestone (OBSERVED ipl:boot/0 560902, a VECTo of
        # 16 held directly, HELD 19 words): as collect_vector's long arm
        # (collect_long_vector): the header onto (10 : 3), the body by its
        # size class.  Injection 'cval_long_off' (the old raise)
        collect_long_vector(m, w)
        return
    if w[0] == VECT0 + 2:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199289569, HELD 3010
        # 3028 3074, R19 a REFo after the refill): both words stamped
        # VECT0x, not R19's own tag (193117215's was VECT0x already).
        # Injection 'cval_v1_stamp_off' (R19's tag kept)
        h = m.R(0x19)
        t = h[0] if 'cval_v1_stamp_off' in pimf.INJECTED else VECT0 | 1
        m.setM(w[1], (t, h[1]))
        m.setR(0x19, (t, w[1]))
        return
    if w[0] == VECT0 + 10 and 'cval_v5_off' not in pimf.INJECTED or w[0] == VECT0 + 12 or w[0] == VECT0 + 8 and 'cval_v4_off' not in pimf.INJECTED \
            or w[0] == VECT0 + 6 and 'cval_v3_off' not in pimf.INJECTED:
        # (a VECT3o: F4 twenty-first milestone, OBSERVED ipl:boot/0 5839,
        # HELD 7 words 3010 302c 3078-307c: onto (10 : 3); injection
        # 'cval_v3_off')
        # (a VECT4o: F4 nineteenth milestone, OBSERVED ipl:boot/0 4604, HELD
        # 7 words 3010 302e 3078-307c: onto (10 : 4) the same; injection
        # 'cval_v4_off')
        # (a VECT5o: F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199289652, HELD 7 words 3010 3030 3078-307c: onto (10 : 5) the
        # same; injection 'cval_v5_off')
        head = 0xa0000000 + (w[0] - VECT0) // 2
        old = m.M(head)
        m.setM(head, (VECT0 | 1, w[1]))
        m.setM(w[1], old)
        return
    if w[0] == REF:
        c = m.M(w[1])
        if c[0] == UNDF or c[0] < 0x20 and c[0] & 1 and c[0] & ~1 not in (REF, 0x0a):
            return
        if c[0] in (INT, ATOM) and 'cval_refo_atomic_off' not in pimf.INJECTED:
            # F4 fifth milestone (OBSERVED MODEL-STARTED 3334: 3000-3001;
            # f4_arms cval_refo_int / _atom): a REFo to an MRB-off atomic
            # value: the cell freed, R19 := {R19's tag, MAR2} with MAR2 the
            # REFo as held (setup.S_TAG_MAR2), [MAR2] := the old head,
            # re-stamped VECT0x (3000; F4 twenty-first milestone: R19 a
            # REFo after the refill, ipl:boot/0 5230; injection
            # 'cval_head_stamp_off')
            free_refo(m, w, FREE_STAMP, head_tag=FREE_STAMP)
            return
        if c[0] == STRG and 'cval_refo_strg_off' not in pimf.INJECTED:
            # F4 twenty-first milestone (OBSERVED ipl:boot/0 5232, HELD 12
            # words 3018 3036 3037 3076 30b7-30bb 3097 3098 3077): a REFo to
            # an MRB-off string: the REFo's cell onto R19 ({VECT0x, R19}
            # into it, R19 := {VECT0x, cell}: 3036 / 3037), then the
            # string's record onto its size class (10 : k): (10 : k) :=
            # {VECT0x, rec}, [rec] := the old head (30bb / 30a7, 3097,
            # 3098).  L = the record word's low 24 bits (30b7 '(MDR1) / 24',
            # the record's words after it, L + 1 cells): L under 8 (30b8):
            # k = L + 1 (30ba add_with_one; L 2 run, 5232); 8 and up: the
            # size-class twins 30c0-30c4 -> 30a0 (shift, prior, jr; as
            # collect_vector's cv_*): k = 5 + the bit length of L (see
            # strg_record_free; since the thirtieth milestone L >= 256, as
            # L 423 at 7296, leaves at 30c1 and goes on no list).
            # The R19 / R1a classes (30b5 / 30b6) NOT run.  Injection
            # 'cval_refo_strg_off'
            strg_record_free(m, c[1], lambda: free_refo(m, w, FREE_STAMP, head_tag=FREE_STAMP))
            return
        if c[0] == VECT and 'cval_refo_long_off' not in pimf.INJECTED:
            # F4 twenty-sixth milestone (OBSERVED ipl:boot/0 13370040, HELD
            # 23 words 3018 3034 3035 303d 303e 30bd 33a1 .. 3097 3098 303f):
            # a REFo to an MRB-off long vector: the REFo's cell freed onto
            # R19 (3034 'MDR2 <- W0d', the old head as it stands, NOT
            # re-stamped as the string's 3036; 3035 R19 := {VECT0x, cell}),
            # then the vector as held directly (collect_long_vector, 303d
            # on).  Injections 'cval_refo_long_off' (the old raise),
            # 'cval_refo_long_stamp' (the head re-stamped VECT0x)
            free_refo(m, w, FREE_STAMP, head_tag=FREE_STAMP if 'cval_refo_long_stamp'
                      in pimf.INJECTED else None)
            collect_long_vector(m, c)
            return
        if c[0] == VECT0 + 8 and 'cval_refo_v4_off' not in pimf.INJECTED \
                or c[0] == VECT0 + 6 and 'cval_refo_v3_off' not in pimf.INJECTED \
                or c[0] == VECT0 + 12 and 'cval_refo_v6_off' not in pimf.INJECTED:
            # (a VECT6o: 199331042, HELD 3018 3032 3033 3078-307c; injection
            # 'cval_refo_v6_off')
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 191746440, HELD
            # 8 words 3018 302e 302f 3078-307c): a REFo to a VECT4o: the
            # REFo's cell onto R19 (302f, the old head as it stands; R19 :=
            # {VECT0x, cell}), the vector onto (10 : 4) as held directly.
            # (a VECT3o the same onto (10 : 3), 302c 302d: OBSERVED
            # 199286425.)  Other sizes NOT run.  Injections
            # 'cval_refo_v4_off', 'cval_refo_v3_off'
            free_refo(m, w, FREE_STAMP)
            head = 0xa0000000 + (c[0] - VECT0) // 2
            old = m.M(head)
            m.setM(head, (VECT0 | 1, c[1]))
            m.setM(c[1], old)
            return
        if c[0] == REF and m.M(c[1])[0] in (UNDF, 0x0a, 0x0b, 0x0c, 0x28) and 'cval_chain2_var_off' not in pimf.INJECTED:
            return      # (two REFo to a variable: nothing; 199960117, HELD 3018 303a 30c5-30c9 303b)
        if c[0] == VECT0 and 'cval_refo_v0_off' not in pimf.INJECTED:
            # ({} through one REFo: its cell freed, 3026 3027; 199517631.
            # Injection 'cval_refo_v0_off')
            free_refo(m, w, FREE_STAMP, head_tag=FREE_STAMP)
            return
        if c[0] == VECT0 + 2 and 'cval_refo_v1_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 199465872): a
            # VECT1o through one REFo: its body cell := {VECT0x, R19}, R19 :=
            # {VECT0x, the REFo's cell}; that cell keeps its VECT1o word,
            # which is the link to the body (3029 alone writes).  Injection
            # 'cval_refo_v1_off' (the old raise)
            m.setM(c[1], (FREE_STAMP, m.R(0x19)[1]))
            m.setR(0x19, (FREE_STAMP, w[1]))
            return
        if c[0] == VECT0 + 4 and 'cval_refo_v2_off' not in pimf.INJECTED:
            # (a VECT1o: 199465872, HELD 3018 3028 3029, below)
            # (a VECT2o onto R1a: 199357890, HELD 3018 302a 302b 3075;
            # injection 'cval_refo_v2_off')
            free_refo(m, w, FREE_STAMP)
            h = m.R(0x1a)
            m.setM(c[1], h)
            m.setR(0x1a, (VECT0 | 1, c[1]))
            return
        if c[0] == LIST and 'cval_refo_atomic_off' not in pimf.INJECTED:
            # a REFo to an MRB-off LIST (f4_arms cval_refo_listo: 3018 3024
            # 3025 3075): the REFo's cell onto R19, the cons onto R1a
            free_refo(m, w, FREE_STAMP)
            h = m.R(0x1a)
            m.setM(c[1], h)
            m.setR(0x1a, (h[0], c[1]))
            return
    raise Unreached('collect_value of %s' % fmt(w))


# collect_vector's long vectors whose body goes on R1b (F4 twenty-third
# milestone, ipl:boot/0 555035: size 10; collect_value's 560902: 16)
CV_LONG_R1B_RUN = {(INT, 10), (INT, 16)}
CV_LONG_R1B_RUN.add((INT, 9))       # the D-code enqueue's Argv (F4 thirty-third, 199286749)


def collect_long_vector(m, w):
    """a long vector's header onto (10 : 3), its body onto its size
    class (collect_vector's long arm, F4 seventeenth milestone, below)"""
    h = m.M(w[1])
    n = m.M(w[1] + 1)
    r1b = n in CV_LONG_R1B_RUN and 'cv_long_r1b_off' not in pimf.INJECTED
    # (64: F4 twenty-third milestone, OBSERVED ipl:boot/0 647732, HELD 22
    # words: the body onto (10 : b), as 7's onto (10 : 7); injection
    # 'cv_long_b_off')
    cls_b = n == (INT, 64) and 'cv_long_b_off' not in pimf.INJECTED
    # (128: F4 twenty-fourth milestone, OBSERVED ipl:boot/0 693590, HELD 22
    # words 3010 3034 303d 303e 30bd 33a1 33af 33b6-33b8 30be-30c4 30a1
    # 30a7 3097 3098 303f: the body onto (10 : c), f128p, the class after
    # (10 : b)'s f64p; injection 'cv_long_c_off')
    cls_c = n == (INT, 128) and 'cv_long_c_off' not in pimf.INJECTED
    # (32: F4 twenty-fourth milestone, OBSERVED ipl:boot/0 708046: onto
    # (10 : a), f32p; injection 'cv_long_a_off')
    cls_a = n == (INT, 32) and 'cv_long_a_off' not in pimf.INJECTED
    # (8: F4 twenty-fifth milestone, OBSERVED ipl:boot/0 1118521, HELD 22
    # words 3010 3034 303d 303e 30bd 33a1 33af 33b6-33b8 30be-30c4 30a5 30a7
    # 3097 3098 303f: the body onto (10 : 8), the class new_vector's 8 pops
    # (30a0 | jr row 5); injection 'cv_long_8_off')
    cls_8 = n == (INT, 8) and 'cv_long_8_off' not in pimf.INJECTED
    # (400: F4 twenty-sixth milestone, OBSERVED ipl:boot/0 13370040, HELD 23
    # words .. 30be-30c4 30a0 30a7 3097 3098: the body onto (10 : d), the
    # last row of 30a0 | jr.  Since the thirtieth milestone 400 leaves at
    # 30c1 instead (cv_long_page_off below), as the strings of 256 or more.
    # Past 128 cells the class is d (INFERENCE from the table's extent;
    # only 400 run).  Injection 'cv_long_d_off'.  Since the thirtieth
    # milestone 256 cells and up take the page arm below (cv_long_page_off),
    # so d is 129-255 only, NOT run)
    cls_d = n[0] == INT and n[1] > 128 and 'cv_long_d_off' not in pimf.INJECTED
    if h[0] != VDESC or n != (INT, 7) and not r1b and not cls_b and not cls_c and not cls_a \
            and not cls_8 and not cls_d:
        raise Unreached('%s of a long vector %s (header %s, size %s), not run'
                        % (m.name, fmt(w), fmt(h), fmt(n)))
    old = m.M(0xa0000003)
    m.setM(0xa0000003, (VECT0 | 1, w[1]))
    m.setM(w[1], old)
    # F4 thirty-second milestone (OBSERVED ipl:boot/0 97614712, HELD 22
    # words 3010 3034 303d 303e 30bd 33a1 33af 33b6-33b8 30be 30bf 30c0-30c4
    # 30a0 30a7 3097 3098 303f: a long vector's body pushed onto (10 : d)
    # where the page arm left it): 30c0's page test shifts XR, which 30be
    # 'XR <- as1_2 - MDR2' forms as the size less one (303d YR := 1), the
    # twin of the strings' 30ba 'XR <- W1c' (L, the cells after the record
    # word).  So the edge is n - 1 >= 256: a body of 256 cells is classed
    # d (5 + the bit length of 255), 400 still leaves at 30c1.  INFERENCE
    # (mekbn rtl; the size at 97614712 not printed, only n >= 256 by
    # pimf's page arm, so 256 by the edge).  Injection 'cv_long_page_edge_off'
    # (the old edge n >= 256)
    if n[0] == INT and (n[1] >= 257 or n[1] == 256 and 'cv_long_page_edge_off' in pimf.INJECTED) \
            and 'cv_long_page_off' not in pimf.INJECTED:
        # F4 thirtieth milestone (OBSERVED ipl:boot/0 13370040, 400: the
        # held words leave (10 : d) as it was): a body of 256 cells or more
        # leaves at 30c1's conditional return (cv_page_cnd, as the strings'
        # page arm, strg_record_free), on no free list; the header still
        # onto (10 : 3).  The edge 256 vs 255 / 257 NOT discriminated (only
        # 400 run).  Injection 'cv_long_page_off' (the body onto (10 : d))
        return
    if r1b:
        # F4 twenty-third milestone (OBSERVED ipl:boot/0 555035, a long
        # vector of 10, HELD 17 words; 16 at 560902): the body by the
        # size-class twins to row 4 of 30a0 | jr, 30a4 (as collect_value's
        # string of 9-16 cells, strg_record_free): R1b := {VECT0x, body},
        # [body] := {VECT0x, R1b's old value}.  Only 10 and 16 run
        # (CV_LONG_R1B_RUN).  Injection 'cv_long_r1b_off' (raised)
        old = m.R(0x1b)
        m.setM(h[1], (VECT0 | 1, old[1]))
        m.setR(0x1b, (VECT0 | 1, h[1]))
        return
    head = 0xa000000b if cls_b else 0xa000000c if cls_c else 0xa000000a if cls_a \
        else 0xa0000008 if cls_8 else 0xa000000d if cls_d else 0xa0000007
    old = m.M(head)
    m.setM(head, (VECT0 | 1, h[1]))
    m.setM(h[1], old)


@routine('collect_vector')
def collect_vector_3016(m):
    """A[x] a vector with its MRB on: nothing (3016, the copying arm's
    trajectory before F1's close); a VECT4o held directly, the one
    reference: row 4 (3012 -> 306c, 3078-307c) pushes it on the size-4
    list: (10 : 4) := {VECT0x, v}, [v] := the old head (MAR1 the vector,
    setup.S_MAR1_ODSF1, INFERENCE; HELD 358).  Sizes 1 / 2 (3069 / 306a,
    R19 / R1a) and 3, 5, 6 (306b-306e) read, NOT run"""
    w = m.A(m.x)
    if w[0] & 1 and VECT0 <= w[0] <= VECT0 + 15:
        return
    if w[0] == VECT0 and 'collect_v0_off' not in pimf.INJECTED:
        # the empty vector: nothing (F4 thirty-third milestone, OBSERVED
        # ipl:boot/0 199282853, HELD 3012 3062).  Injection 'collect_v0_off'
        return
    if w[0] == VECT0 + 4 and 'collect_v2_off' not in pimf.INJECTED:
        # F4 second milestone (boot0 instruction 155, HELD: 3012 -> 306a):
        # a VECT2o, the one reference, back on R1a (the two-cell list, as
        # collect_list): its cell 0 := R1a's word, R1a := {R1a's tag, it}
        # (F4 twenty-second milestone, OBSERVED ipl:boot/0 83203 with R1a a
        # REFo: 306a stamps R1a := {VECT0x, MAR1} (TGIF, EM 4400), not R1a's
        # own tag; injection 'cv2_r1a_tag_keep')
        h = m.R(0x1a)
        m.setM(w[1], h)
        m.setR(0x1a, (h[0] if 'cv2_r1a_tag_keep' in pimf.INJECTED else VECT0 | 1, w[1]))
        return
    if w[0] == VECT0 + 2 and 'collect_v1_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199273195, HELD
        # 3012 3069): a VECT1o onto R19, the cell list: its cell := R19's
        # word, R19 := {VECT0x, it}.  Injection 'collect_v1_off'
        m.setM(w[1], m.R(0x19))
        m.setR(0x19, (VECT0 | 1, w[1]))
        return
    if w[0] == VECT0 + 6 and 'collect_v3_off' not in pimf.INJECTED:
        # F4 second milestone (boot0 instruction 190, HELD: 3012 -> 306b ->
        # 3078-307c): a VECT3o onto the size-3 list (10 : 3), as size 4's
        head = 0xa0000003
        old = m.M(head)
        m.setM(head, (VECT0 | 1, w[1]))
        m.setM(w[1], old)
        return
    if w[0] == VECT0 + 12 and 'collect_v6_off' not in pimf.INJECTED:
        # F4 seventh milestone (boot0 instruction 376, HELD 7 words: 3012
        # -> 306e -> 3078-307c): a VECT6o onto the size-6 list (10 : 6), as
        # sizes 3 / 4 (and collect_value's VECT6o)
        head = 0xa0000006
        old = m.M(head)
        m.setM(head, (VECT0 | 1, w[1]))
        m.setM(w[1], old)
        return
    if w[0] == VECT0 + 10 and 'collect_v5_off' not in pimf.INJECTED:
        # F4 sixteenth milestone (ipl:boot/0 2762, HELD 7 words: 3012 ->
        # 306d -> 3078-307c): a VECT5o onto the size-5 list (10 : 5), as
        # sizes 3 / 4 / 6.  Injection 'collect_v5_off'
        head = 0xa0000005
        old = m.M(head)
        m.setM(head, (VECT0 | 1, w[1]))
        m.setM(w[1], old)
        return
    if w[0] == VECT and 'collect_long_off' not in pimf.INJECTED:
        # F4 seventeenth milestone (ipl:boot/0 3179, HELD 20 words: 3002 ->
        # 30bc-30bd, 33a1-33b8, 30be-30c4, 30a5 30a7 3097-3098 3003): a
        # long vector (VECTo, the one reference, held directly; MAR1 the
        # header, setup.S_MAR1_ODSF1): its 3-cell header onto the size-3
        # list (10 : 3) (33b7 / 33b8), then its body onto the list of its
        # size class (30c1-30c4, the size-class twins, INFERENCE: f4_count
        # cv_*) (3097 / 3098), each as sizes 3-6: (10 : k) := {VECT0x,
        # cell}, [cell] := the old head.  The elements are not collected.
        # Only size 7 run ((10 : 7)); others raise.  Injection
        # 'collect_long_off' (raised again)
        collect_long_vector(m, w)
        return
    if w[0] != VECT0 + 8:
        raise Unreached('collect_vector of %s' % fmt(w))
    head = 0xa0000004
    old = m.M(head)
    m.setM(head, (VECT0 | 1, w[1]))
    m.setM(w[1], old)


@routine('collect_list')
def collect_list_30a8(m):
    """A[x] a LISTo: its two-cell record back on R1a: cell 0 := R1a's
    word, R1a := {R1a's tag, it} (ODSF 2 = MDR2, INFERENCE; HELD 357)"""
    w = m.A(m.x)
    if w[0] == LIST | 1 and 'collect_listx_off' not in pimf.INJECTED:
        # F4 fourth milestone (13 segments, MODEL-STARTED; setup
        # COLLECT_OTHER_ROW, INFERENCE): a LISTx, shared: nothing (30ac)
        return
    if w[0] != LIST:
        raise Unreached('collect_list of %s' % fmt(w))
    h = m.R(0x1a)
    m.setM(w[1], h)
    # F4 twenty-first milestone (OBSERVED ipl:boot/0 66066, HELD 30a8 'R1a
    # <- {VECT0x, MAR1}', R1a a REFo after pop2's refill): the head stamped
    # VECT0x, not R1a's tag (equal before while R1a held VECT0x).
    # Injection 'clist_stamp_off' (R1a's own tag)
    m.setR(0x1a, (h[0] if 'clist_stamp_off' in pimf.INJECTED else VECT0 | 1, w[1]))


@routine('put_variable', 'put_marked_variable')
def put_variable_31d4(m):
    """a fresh variable off R19 in A[x] and A[y] (HELD 166).
    put_marked_variable (31d5, F4 twentieth milestone, OBSERVED ipl:boot/0
    5129, 4 held words): the same words from 31d6 on, its own first word
    stamping {REFx, cell} (as pimm.py / PDSS KL1B_PUT_MARKED_VARIABLE:
    both references MRB on).  Injection 'pmvar_refo' (REFo)"""
    c = m.pop1()
    tag = REFx if m.name == 'put_marked_variable' and 'pmvar_refo' not in pimf.INJECTED else REF
    m.setA(m.x, (tag, c))
    m.setA(m.y, (tag, c))


@routine('put_constant')
def put_constant_31ca(m):
    """two cells: A[x] := the next cell; R04 := pc + 3 (the END_WORD_R04
    form, next + 1; HELD 389)"""
    m.setA(m.x, m.M(m.pc + 1))
    m.setR(4, (COD, m.pc + 3))
    m.npc = m.pc + 2
