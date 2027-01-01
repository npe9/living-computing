"""pimf: reading and reusing structures (read_variable,
put_reused_structure), set_vector_element, wait_value, wait_vector_N,
calculate_priority_from_minimum.  See pimf.py for the labels."""
import pimf
from pimf import routine, Unreached, fmt, M32, INT, ATOM, LIST, REF, REFx, UNDF, VDESC, VECT, VECT0, COD, STRG, CDESC
import guards
from guards import FREE_STAMP, sderef, free_refo, fail_alt_plus1

VECT0x = 0x11
VECT1 = 0x12


def retag_r19(m):
    """R19 := {VECT0x, R19} (read_variable's 4-word path, HELD 348)"""
    h = m.R(0x19)
    if h[0] != VECT0x:
        m.setR(0x19, (VECT0x, h[1]))


# the end tags read_variable's shared walk met (F4 twenty-third milestone,
# OBSERVED, the held words equal: ipl:boot/0 to 660895 and the 21
# --segments-check segments): INT, ATOM (either MRB); UNDF and HOOK / HOOKx through
# a REF; the pointers 04/05, 0e/0f, 14-18, 1d, 1e.  Through at most two
# REFs (REFo or REFx).  Any other end raises
RV_SHARED_RUN = {0x00, 0x02, 0x03, 0x04, 0x05, 0x08, 0x0a, 0x0b, 0x0e, 0x0f, 0x14, 0x15, 0x16, 0x17, 0x1c,
                 0x18, 0x1d, 0x1e}
# F4 thirty-second milestone (OBSERVED ipl:boot/0 87178206, an MRB-on R02,
# the cell a REF to a VECT5o, HELD 8 words 34a0 34a1 349c 349d 3460 349c
# 349d 346d): row 346d, A[x] and the cell := {VECT5x, ..}, the pointer
# with its MRB on as the other pointer rows.  INFERENCE (one case).
# Injection 'rv_shared_1a_off'
RV_SHARED_RUN.add(0x1a)
# (an INTx the same as an INTo: F4 thirty-third milestone, OBSERVED ipl:boot/0
# 199283842, two REFx to it, HELD 34a0 34a1 349c 349d 3461 349c 349d 3464
# 3459.  Injection 'rv_shared_01_off')
RV_SHARED_RUN.add(0x01)
# MC-F4 (2026-12-30; MODEL-STARTED, the sweep's read_variable row, 227
# segments): the ends the segments' held effects show, each the row's
# result into A[x] and the cell: VECT4x 19 (census 200767957, HELD 34a0
# 34a1 349c 349d 3463; 111 segments), VECT5x 1b (200518678), VECTx 1f (376;
# and through a REFo, 201055279), MRB-on pointers as they stand; a code 26
# / 27 as it stands, not MRB-stamped (200865974, through a REFo, HELD ..
# 3460 349c 349d 3473; 192399690 a 27); an MHOOKed variable through a REFx
# as an unbound one, {REFx, the variable} (200881519, .. 3461 349c 349d 3472
# 3473).  INFERENCE (word paths).  Injection 'rv_shared_mcf4_off'
RV_SHARED_MCF4 = {0x19, 0x1b, 0x1f, 0x26, 0x27, 0x0c}
RV_SHARED_RUN |= RV_SHARED_MCF4


def rv_shared(m, sp, c):
    """read_variable's shared walk (349c-349d, the 3460 table): REFs
    followed without freeing (3460 / 3461); an unbound end (UNDF, HOOK):
    {REFx, the variable} (3472); an INT or ATOM with its MRB off (3462 /
    3463); a pointer with its MRB on (349c's em2_30, the 3468-3471 rows);
    the result into A[x] and back into the cell"""
    w, n, last = c, 0, None
    while w[0] & ~1 == REF:
        last = w
        w = m.M(w[1])
        n += 1
        if n > 64:
            raise Unreached('read_variable (shared): a cycle')
    # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 14350830, a REFo then
    # two REFx to an ATOMx, HELD 15 words 34a0 34a1, 349c 349d 3460 / 3461
    # per REF, 3465 3459): a longer chain to an atomic value is walked the
    # same way (A[x] and the cell := the value, MRB off).  Longer chains to
    # other ends NOT run.  Injection 'rv_shared_chain3_off'
    if n > 2 and (w[0] & ~1 not in (INT, ATOM) or 'rv_shared_chain3_off' in pimf.INJECTED):
        raise Unreached('read_variable (shared): a chain of %d REFs, not run' % n)
    if w[0] not in RV_SHARED_RUN or 'rv_shared_rows_off' in pimf.INJECTED and w[0] not in (0, 2, 3) \
            or w[0] == 0x1c and 'rv_shared_1c_off' in pimf.INJECTED \
            or w[0] == 0x01 and 'rv_shared_01_off' in pimf.INJECTED \
            or w[0] == 0x1a and 'rv_shared_1a_off' in pimf.INJECTED \
            or w[0] in RV_SHARED_MCF4 and 'rv_shared_mcf4_off' in pimf.INJECTED:   # (1c: f4_segments 1282 / 2023, F4 twenty-third)
        raise Unreached('read_variable (shared, 349c): the end %s, that row not run' % fmt(w))
    if w[0] in (UNDF, 0x0a, 0x0b, 0x0c):
        if last is None:
            raise Unreached('read_variable (shared): a variable in the cell itself')
        v = (REFx, last[1])
    elif w[0] in (0x26, 0x27) and 'rv_shared_code_stamp' not in pimf.INJECTED:
        v = w                       # a code as it stands (MC-F4, above; rival injection 'rv_shared_code_stamp')
    elif w[0] & ~1 in (INT, ATOM):
        v = (w[0] & ~1, w[1])
    else:
        v = (w[0] | 1, w[1])
    m.setA(m.x, v)
    m.setM(sp[1], v)


def rv_refx_atomic_end(m, c):
    """the INT / ATOM (MRB off) a chain of REFs from the REFx c ends at,
    else None (rv_refx2_atomic)"""
    w, n = c, 0
    while w[0] & ~1 == REF:
        w = m.M(w[1])
        n += 1
        if n > 64:
            return None
    return (w[0] & ~1, w[1]) if w[0] & ~1 in (INT, ATOM) else None


def _xr_carry_refx(m):
    """F4 thirtieth milestone (decision 34's shadow carried; read at
    ipl:boot/0 32387648, a REFx to an INTx, HELD 34a0-34a2 349c 349d 3465
    3459, the held XR unchanged): read_variable's REFx arms (34a2 -> 349c /
    349d, 3461, 3463 / 3464 / 3465, 3459, 3472 / 3473) write no XR (mekbn),
    so XR is as the previous instruction left it.  INFERENCE (mekbn);
    the REFx-to-atomic arm checked against the held XR at the boundary,
    the others NOT run with a known shadow.  Injection
    'xr_carry_rv_refx_off'"""
    if 'xr_carry_rv_refx_off' not in pimf.INJECTED:
        m.xr = m.xr_prev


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
    if sp[0] & 1 and 'rv_shared_off' not in pimf.INJECTED:
        # F4 twenty-third milestone: R02 with its MRB on (the structure read
        # is shared): 34a0's CNDF 7 EM1 28 takes 34a1's JMPF 8 to 349c
        # (f4_count 'rv_shared_jmpf8', INFERENCE): the REFx walk 349c /
        # 349d -> the 3460 table, nothing freed, R19 not retagged (34a2 not
        # run); the rows run: an INT or ATOM in the cell (rv_shared).
        # OBSERVED from ipl:boot/0 1055.  Injection 'rv_shared_off' (the
        # unshared arms)
        rv_shared(m, sp, c)
        m.setR(2, (sp[0], sp[1] + 1))
        return
    if c[0] & ~1 != REF:
        if c[0] in (UNDF, 0x0a, 0x0b, 0x0c):
            raise Unreached('read_variable: a variable in the cell itself')
        m.setA(m.x, c)
        retag_r19(m)
        if 'xr_carry_rv_off' not in pimf.INJECTED:
            # F4 twenty-eighth milestone (decision 34's shadow carried; read
            # at ipl:boot/0 13478076): a value held in the cell, HELD 34a0
            # 34a1 34a2 3490 | tag, none of which writes XR (3494 for an
            # INT): XR as the previous instruction left it.  INFERENCE
            # (mekbn; the other tags' rows of 3490 NOT read).  Injection
            # 'xr_carry_rv_off'
            m.xr = m.xr_prev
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
            _xr_carry_refx(m)
        elif t[0] & ~1 == STRG and 'read_refx_strg_off' not in pimf.INJECTED \
                or VECT0 + 2 <= t[0] <= VECT | 1 and 'read_refx_vect_off' not in pimf.INJECTED \
                or t[0] == 0x27 and 'read_refx_mod_off' not in pimf.INJECTED:
            # (a vector the same, 346c: F4 thirty-third milestone, OBSERVED
            # ipl:boot/0 199382289; injection 'read_refx_vect_off')
            # (0x27 MOD: F4 twenty-fifth milestone, OBSERVED ipl:boot/0
            # 826552, a REFx to the module new_module made, HELD the same 6
            # words 34a0-34a2 349c 349d 3463: column 5's byte 03 row, which
            # holds STRGx and MOD alike (the rvwd table below).  Injection
            # 'read_refx_mod_off'; R19's retag NOT discriminated: VECT0x)
            # F4 eighteenth milestone (OBSERVED MODEL-STARTED, f4_segments
            # start 2000 +61, a list's car a REFx to a STRGx, HELD 6 words
            # 34a0-34a2 349c 349d 3463): 349c 'MDR2 <- MDR1 em2_30' (rassy
            # [mrb_on, op]) and 3463: A[x] and the cell := the string with
            # its MRB on, nothing freed, R19 retagged (34a2).  Other
            # structures through a REFx: NOT run.  Injection
            # 'read_refx_strg_off'
            v = (t[0] | 1, t[1])
            m.setA(m.x, v)
            m.setM(sp[1], v)
            retag_r19(m)
            _xr_carry_refx(m)
        else:
            v = m.M(t[1]) if t[0] == REF else None
            if v is not None and v[0] in (INT, ATOM) and 'read_refx_refo_off' not in pimf.INJECTED:
                # F4 twenty-first milestone (OBSERVED f4_segments 516267
                # +821): a REFx to a REFo to an MRB-off atomic value: A[x]
                # and the cell := the value, nothing freed (the REFx arm's;
                # R19's retag as there, NOT discriminated: R19 held VECT0x).
                # Injection 'read_refx_refo_off'
                m.setA(m.x, v)
                m.setM(sp[1], v)
                retag_r19(m)
            elif t[0] == REFx and refx_chain_end(m, c) is not None \
                    and 'rv_refx_chain_off' not in pimf.INJECTED:
                # F4 twenty-seventh milestone (OBSERVED ipl:boot/0 13475753,
                # a REFx then five more to a HOOKx, HELD 22 words 34a0-34a2,
                # 349c 349d 3461 x5, 349c 349d 3472 3473): the walk 349c /
                # 3461 follows the REFx chain to the variable; A[x] and the
                # cell := {REFx, the variable}, nothing freed, R19 retagged
                # as the REFx arms' (34a2; NOT discriminated: R19 held
                # VECT0x).  INFERENCE (one case).
                # Injection 'rv_refx_chain_off' (A[x] := the first REFx)
                v = (REFx, refx_chain_end(m, c))
                m.setA(m.x, v)
                m.setM(sp[1], v)
                retag_r19(m)
                _xr_carry_refx(m)
            elif t[0] & ~1 == REF and rv_refx_atomic_end(m, c) is not None \
                    and 'rv_refx2_atomic_off' not in pimf.INJECTED:
                # F4 twenty-ninth milestone (OBSERVED ipl:boot/0 23304225, a
                # REFx to a REFx to an ATOMx, HELD 10 words 34a0-34a2 349c
                # 349d 3461 349c 349d 3465 3459): the walk 349c / 3461 follows
                # the chain to the atomic value; A[x] and the cell := the
                # value with its MRB off (3465 / 3459, as the REFx-to-atomic
                # arm above), nothing freed, R19 retagged (34a2; NOT
                # discriminated).  Chains of two REFs met; longer ones the
                # same walk (INFERENCE).  Injection 'rv_refx2_atomic_off'
                # (A[x] := the REFx, the old arm)
                v = rv_refx_atomic_end(m, c)
                m.setA(m.x, v)
                m.setM(sp[1], v)
                retag_r19(m)
                _xr_carry_refx(m)
            else:
                m.setA(m.x, c)
    else:
        t = m.M(c[1])
        # F4 twenty-sixth milestone (decision 34, the XR shadow): every
        # REFo arm runs 34a2 -> 3498 'XR <- {.., R19}; R19 <- {.., MAR1}'
        # (the push of the REFo's cell) and no word after it writes XR
        # (an OURS probe over boot/0's 2730960: 74096 read_variables, the
        # last XR writer 3498 in each that runs it).  XR := {VECT0x, R19's
        # word} (ref/pu's tag; mekbn prints the field EXVALo), R19 as it
        # stood before the push: the word on entry for one push; for the
        # chains of two the second push's R19 = {.., the first REFo's
        # cell} (c's word).  Checked against the held XR at every
        # boundary by f4_count.  Injections 'xr_rv_off' (no shadow),
        # 'xr_rv_tag' (R19's own tag kept), 'xr_rv_chain2_first' (the
        # first push's R19 for a chain too)
        if 'xr_rv_off' not in pimf.INJECTED:
            r19 = m.R(0x19)
            m.xr = (r19[0] if 'xr_rv_tag' in pimf.INJECTED else VECT0x, r19[1])
            if t[0] == REF and 'xr_rv_chain2_first' not in pimf.INJECTED:
                m.xr = (VECT0x, c[1])
        if t[0] == UNDF:
            m.setA(m.x, c)
            # F4 twenty-first milestone (OBSERVED ipl:boot/0 64890, HELD 7
            # words 34a0-34a2 3498 3499 3452 3458, R19 a REFo before): the
            # hooked arm's words, so 34a2 retags R19 VECT0x here too (equal
            # before while R19 held VECT0x).  Injection 'rv_unbound_retag_off'
            if 'rv_unbound_retag_off' not in pimf.INJECTED:
                retag_r19(m)
        elif (t[0] == 0x0a or t[0] == 0x0c and 'rv_mhook_off' not in pimf.INJECTED
              or t[0] == 0x0b and 'rv_hookx_off' not in pimf.INJECTED) \
                and 'read_hooked_off' not in pimf.INJECTED:
            # (0x0c MHOOK: F4 sixth milestone, f4_arms rv_mh_o, the same 3499 /
            # 3452 / 3458 words; injection 'rv_mhook_off')
            # (0x0b HOOKx: F4 twenty-fifth milestone, OBSERVED ipl:boot/0
            # 760688, HELD 7 words 34a0-34a2 3498 3499 3452 3458, the
            # variable b_shift_left's suspended goal hooked; injection
            # 'rv_hookx_off')
            # F4 second milestone (boot0 instruction 113): a REFo to a
            # hooked variable ({HOOKo, goal}): 34a2 -> 3498 / 3499 -> 3452 /
            # 3458 put the cells back as they were (the REFo's cell briefly
            # on R19, then restored); A[x] := the REFo, R19 retagged as
            # 34a2 does (HELD)
            m.setA(m.x, c)
            retag_r19(m)
        elif t[0] == REF and (m.M(t[1])[0] == INT or m.M(t[1])[0] == STRG
                              and 'rv_chain2_strg_off' not in pimf.INJECTED) \
                and 'rv_chain2_off' not in pimf.INJECTED:
            # (STRGo at the end: F4 twenty-fifth milestone, OBSERVED
            # ipl:boot/0 1029916, HELD 9 words 34a0-34a2 3498 3499 3440 3498
            # 3499 3450: the same frees, the end row 3450, the string as
            # held.  Injection 'rv_chain2_strg_off')
            # F4 nineteenth milestone (OBSERVED, ipl:boot/0 4695, HELD 9
            # words 34a0-34a2 3498 3499 3440 3498 3499 3442): a chain of
            # two REFo to an MRB-off INT: both cells freed in chain order
            # (3499 twice, R19's own tag), A[x] and the cell := the value.
            # Other values at the chain's end NOT run.  Injection
            # 'rv_chain2_off'
            v = m.M(t[1])
            m.setA(m.x, v)
            m.setM(sp[1], v)
            retag_r19(m)
            free_refo(m, c, FREE_STAMP)
            free_refo(m, t, FREE_STAMP)
        elif t[0] == REF and m.M(t[1])[0] in (INT | 1, ATOM | 1) \
                and 'rv_chain2_atomicx_off' not in pimf.INJECTED:
            # F4 twenty-fifth milestone (OBSERVED ipl:boot/0 2310957, HELD
            # 11 words 34a0-34a2 3498 3499 3440 3498 3499 3445 3454 3455: a
            # chain of two REFo to an ATOMx): both REF cells pushed (3499
            # twice), then the MRB-on row 3445 / 3455 undoes the second push
            # (R19 back, the shared cell's value restored): only the first
            # cell freed; A[x] and the cell := the value with its MRB off.
            # Injection 'rv_chain2_atomicx_off'
            u = m.M(t[1])
            v = (u[0] & ~1, u[1])
            m.setA(m.x, v)
            m.setM(sp[1], v)
            retag_r19(m)
            free_refo(m, c, FREE_STAMP)
        elif t[0] == REF | 1 and refx_chain_end(m, t) is not None \
                and 'rv_refo_refx_unbound_off' not in pimf.INJECTED:
            # F4 twenty-seventh milestone (OBSERVED ipl:boot/0 13474825, a
            # list element a REFo to a REFx to a REFx to an unbound
            # variable, HELD 13 words 34a0-34a2 3498 3499 3441 3456 3457
            # 3461 349c 349d 3472 3473): 3499 pushes the REFo's cell, 3456
            # puts its word back, 3457 (select d = W1c, f4_count
            # 'rv_refo_refx_w1c') R19 := XR undoes the push: nothing freed;
            # A[x] and the cell := {REFx, the variable} (the last
            # reference, shared).  INFERENCE (one case).  And a REFo to a
            # REFx to a HOOKx (ipl:boot/0 13475072, HELD 10 words, the same
            # less 3461 349c 349d): the same.  Injection
            # 'rv_refo_refx_unbound_off' (the old raise)
            v = (REF | 1, refx_chain_end(m, t))
            m.setA(m.x, v)
            m.setM(sp[1], v)
            retag_r19(m)
        elif t[0] == REF | 1 and refx_chain_atomic(m, t) is not None \
                and 'rv_refo_refx_atomic_off' not in pimf.INJECTED:
            # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 13482764, a
            # REFo to a chain of four REFx to an ATOMx, HELD 19 words
            # 34a0-34a2 3498 3499 3441 3456 3457, 3461 349c 349d x3, 3465
            # 3459): the push undone as rv_refo_refx_unbound's (3456 puts
            # the REFo's cell's word back, 3457 R19 := XR: nothing freed),
            # the REFx walk to the value; A[x] and the cell := the atomic
            # value with its MRB off (3459, as read_refx_atomic's 3464 /
            # 3459).  INFERENCE (one case, an ATOMx).  Injection
            # 'rv_refo_refx_atomic_off' (the old raise)
            v = refx_chain_atomic(m, t)
            m.setA(m.x, v)
            m.setM(sp[1], v)
            retag_r19(m)
        elif t[0] == REF and m.M(t[1])[0] == REF | 1 and refx_chain_atomic(m, m.M(t[1])) is not None \
                and 'rv_chain2_refx_atomic_off' not in pimf.INJECTED:
            # F4 thirty-second milestone (OBSERVED ipl:boot/0 87173880, a
            # REFo to a REFo to a chain of three REFx to an atomic value,
            # HELD 22 words 34a0-34a2 3498 3499 3440 3498 3499 3441 3456
            # 3457, 3461 349c 349d x3, 3465 3459): both REFo cells pushed
            # (3499 twice), then 3456 / 3457 put the second cell's REFx
            # back and undo its push (as rv_refo_refx_atomic's): only the
            # first cell freed (as rv_chain2_atomicx's); the REFx walk to
            # the value; A[x] and the cell := it with its MRB off (3459).
            # INFERENCE (one case).  Injection 'rv_chain2_refx_atomic_off'
            # (the old raise)
            v = refx_chain_atomic(m, m.M(t[1]))
            m.setA(m.x, v)
            m.setM(sp[1], v)
            retag_r19(m)
            free_refo(m, c, FREE_STAMP)
        elif t[0] == REF and (m.M(t[1])[0] == UNDF
                              # (a merger input {MGHOK, rec}: the same 10
                              # words, OBSERVED ipl:boot/0 191143102;
                              # injection 'rv_chain2_mghok_off')
                              or m.M(t[1])[0] == 0x28 and 'rv_chain2_mghok_off' not in pimf.INJECTED) \
                and 'rv_chain2_unbound_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 146682101, a
            # REFo to a REFo to an unbound variable, HELD 10 words 34a0-34a2
            # 3498 3499 3440 3498 3499 3452 3458): both cells pushed (3498 /
            # 3499 twice), then the UNDF row undoes the second push: 3452
            # 'R19 <- XR; [MAR2] <- MDR2' (mekbn rtl) R19 := the first
            # REFo's cell again and the structure's cell := the second REFo,
            # 3458 '[MAR1] <- MDR1' the variable's cell as it was.  So only
            # the first REFo's cell is freed, A[x] and the cell := the
            # second REFo, XR the second push's (the shadow above).
            # INFERENCE; a hooked end NOT run.  Injection
            # 'rv_chain2_unbound_off' (the old raise)
            m.setA(m.x, t)
            m.setM(sp[1], t)
            m.setM(t[1], m.M(t[1]))
            retag_r19(m)
            free_refo(m, c, FREE_STAMP)
        elif t[0] == REF and m.M(t[1])[0] == REF | 1 and refx_chain_end(m, m.M(t[1])) is not None \
                and 'rv_chain2_refx_hook_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 184881040, a
            # REFo to a REFo to a REFx to a hooked variable, HELD 13 words
            # 34a0-34a2 3498 3499 3440 3498 3499 3441 3456 3457 3472 3473):
            # both cells pushed, 3456 / 3457 undo the second push (as
            # rv_chain2_refx_atomic's): the first cell freed; A[x] and the
            # cell := {REFx, the variable} (as rv_refo_refx_unbound's).
            # INFERENCE (one case).  Injection 'rv_chain2_refx_hook_off'
            v = (REF | 1, refx_chain_end(m, m.M(t[1])))
            m.setA(m.x, v)
            m.setM(sp[1], v)
            retag_r19(m)
            free_refo(m, c, FREE_STAMP)
        elif t[0] & ~1 == REF or t[0] in (0x0a, 0x0b, 0x0c, 0x28):
            # (0x0c MHOOK only under 'rv_mhook_off' / 'read_hooked_off':
            # the arm above)
            raise Unreached('read_variable: a REFo to %s' % fmt(t))
        elif t[0] & 1:
            if t[0] & ~1 in (INT, ATOM) and 'rv_refo_atomicx_off' not in pimf.INJECTED:
                # F4 twenty-third milestone (OBSERVED ipl:boot/0 555025, a
                # REFo to an ATOMx): the value with its MRB off, nothing
                # freed, as the REFx arm's (VPIM s_TurnMRBoffIfAtomic).
                # Injection 'rv_refo_atomicx_off' (the value as held)
                t = (t[0] & ~1, t[1])
            m.setA(m.x, t)
            m.setM(sp[1], t)
            retag_r19(m)
        else:
            m.setA(m.x, t)
            m.setM(sp[1], t)
            # F4 seventeenth milestone (ipl:boot/0 3711, HELD 6 words 34a0
            # 34a1 34a2 3498 3499 3450): 34a2 retags R19 VECT0x (TGIF 2) on
            # this row too, before 3498 / 3499 free the cell, so the freed
            # cell gets the retagged word (equal before while R19 held
            # VECT0x; here R19 held a REFo).  Injection 'rv_free_retag_off'
            if 'rv_free_retag_off' not in pimf.INJECTED:
                retag_r19(m)
            free_refo(m, c, FREE_STAMP)
    m.setR(2, (sp[0], sp[1] + 1))


# F4 tenth milestone: read_variable_without_deref's shared arm by the held
# table, not case by case.  345b's set-up (CNDF 7 EM1 34: case_tag_setup
# mdr1 2, column 5 of sysinit's KL1 tag table 5300) and 35b4's case_branch
# (base 35c0) on the element's tag; the rows (HELD words, image 2):
#   35c0 (byte 00: REFo)           {REFx, v}, written back (-> 35b5)
#   35c1 / 35c2 / 35c3 / 35d3      as it stands, no write (01 REFx; 02 INTo,
#        (bytes 01, 02, 03, 13)    ATOMo, VECT0o, FLTo; 03 LISTx, STRGx,
#                                  VECT1x-6x, VECTx, MOD, 3f; 13 VDESC, the
#                                  code / record tags 20-27, 38-3d, 09)
#   35c4 / 35c5 / 35c6 / 35d2      the trap 6c21 (04 INTx, 05 ATOMx, 06 FLTx;
#                                  12 UNDF, the hooks, MGHOK, EXREF..)
#   35c7 (byte 07: VECT0x)         A[x] := {VECT0o, v} (TGIF 3, EM2 10 as
#                                  pu.py reads TGIF 3: INFERENCE), no write
#   35c8-35d1 (08 LISTo, 09-0e     the MRB-on twin written back (LISTx,
#        VECT1o-6o, 0f VECTo, 10   VECT1x-6x, VECTx, STRGx, 3f)
#        STRGo, 11 3e)
# The bytes are column 5's (ref/pu: PU().tgt[5]); the rows OBSERVED on the
# held words by f4_arms' rvwd_* cases (the earlier milestones' and the
# tenth's), the rest read from the words, not run.
_RVWD_AS_IS = 'as is'
_RVWD_TRAP = 'trap'


def _rvwd_row(t):
    if t == REF:
        return (REF | 1, True)
    if t in (LIST, STRG, 0x3e) or VECT0 + 2 <= t <= VECT0 + 15 and not t & 1:
        return (t | 1, True)
    if t == VECT0 | 1:
        return (VECT0, False)
    if t in (INT | 1, ATOM | 1, 0x31) or t in (UNDF, 0x0a, 0x0b, 0x0c, 0x28, 0x29) \
            or 0x2a <= t <= 0x2f or 0x32 <= t <= 0x37:
        return _RVWD_TRAP
    return _RVWD_AS_IS


def rvwd_marked(m, c):
    """read_variable_without_deref's element under a shared structure (R02
    MRB on), by the column-5 table above.  -> (the value, written back?),
    or (None, False): the trap rows (not run)"""
    if 'rvwd_more_off' in pimf.INJECTED and c[0] not in (REF, LIST, REF | 1, LIST | 1) \
            and not (VECT0 + 3 <= c[0] <= VECT0 + 13 and c[0] & 1):
        return None, False
    if 'rvwd_vect_off' in pimf.INJECTED and VECT0 + 2 <= c[0] <= VECT0 + 15 and not c[0] & 1:
        return None, False
    if 'rvwd_table_off' in pimf.INJECTED and not (
            c[0] in (REF, LIST, REF | 1, LIST | 1, INT, ATOM)
            or VECT0 + 2 <= c[0] <= VECT0 + 15 and not c[0] & 1
            or VECT0 + 3 <= c[0] <= VECT0 + 13):
        return None, False      # injection: only the arms before the tenth milestone
    row = _rvwd_row(c[0])
    if row == _RVWD_TRAP:
        return None, False
    if row == _RVWD_AS_IS:
        return c, False
    tag, write = row
    return (tag, c[1]), write


@routine('read_variable_without_deref')
def read_variable_without_deref_345a(m):
    """A[x] := the element at sp, not dereferenced; sp + 1 (345a-345c, 3
    words; F4 fourth milestone, OBSERVED MODEL-STARTED, 60 segments of the
    distinct sweep).  The contract (pimm.py, the compiler's
    regass.kl1 convertIfNotCollected) is read_variable's data movement;
    the held words differ in not dereferencing and in the shared case:
      R02 with its MRB off: A[x] := the cell as it stands (193106692 ..);
      R02 with its MRB on (a shared structure): A[x] := the element
        marked; an MRB-off REF / LIST element written back marked
        (193108863, 193124381: 35b4 -> 35c0; 193119930, 193121456: 35c8),
        an MRB-on pointer left (200669092: 35c3, 4 words).
    A variable in the cell itself (UNDF, a hook), an atomic element under
    a shared structure, other tags: NOT run."""
    sp = m.R(2)
    c = m.M(sp[1])
    shared = sp[0] & 1 and 'rvwd_marked_off' not in pimf.INJECTED
    if (c[0] in (UNDF, 0x0a, 0x0b, 0x0c) or c[0] >= 0x20 and c[0] != COD
            and (c[0] != pimf.MOD or 'rvwd_mod_off' in pimf.INJECTED)) and not shared:
        # (a MOD: F4 thirty-third milestone, ipl:boot/0 199146436)
        raise Unreached('read_variable_without_deref: the element %s, not run' % fmt(c))
    if shared:
        v, write = rvwd_marked(m, c)
        if v is None:
            raise Unreached('read_variable_without_deref: %s under a shared structure, not run'
                            % fmt(c))
        if write and 'rvwd_no_writeback' not in pimf.INJECTED:
            m.setM(sp[1], v)
        c = v
    elif 'rvwd_deref' in pimf.INJECTED and c[0] & ~1 == REF:
        t = m.M(c[1])                   # injection: read_variable's dereference (pimm.py)
        if t[0] != UNDF:
            c = t
    if not shared:
        pimf.xr_carry(m)
    m.setA(m.x, c)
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
        if 'prs_copy_r03_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 191750180): the
            # pop's R03 (332f), not read while it was 5 before.  Injection
            # 'prs_copy_r03_off'
            m.setR(3, (INT, 0xffffffff if m.last_pop2_refilled else 5))
        return
    if v[0] == VECT and 'prs_long_raise_off' not in pimf.INJECTED:
        # F4 seventeenth milestone (owner decision 23; ipl:boot/0 2986): a
        # long vector (VECTo, MRB off) held directly is reused in place.
        # The S stage gives MAR1 := h (setup.S_MAR1_ODPF3_ENTRIES,
        # INFERENCE); the held words 31e8 read [h], 31e9 test it for VDESC
        # (CNDF 9 EM1 0d) and R02 := it, 31f3 end: A[x] := the vector,
        # R02 := {VDESC, body}, the next write_* fill the old body (3
        # words, HELD 2986).  Not run, so raised: a header that is not a
        # VDESC (the allocating arm 31f4-31f7, whose MAR2 / MAR1 pairing
        # is UNDECIDED, f4.md "seventeenth milestone"), a size other than
        # the header's.  Injection 'prs_long_raise_off': the old two-word
        # arm (R02 := the vector), caught as a DIFF.
        d = m.M(v[1])
        if d[0] != VDESC:
            raise Unreached('put_reused_structure: a long vector %s whose header %s is not a'
                            ' VDESC (the allocating arm), not run' % (fmt(v), fmt(d)))
        if m.M(v[1] + 1) != (INT, m.z):
            raise Unreached('put_reused_structure: a long vector %s of size %s reused as %d,'
                            ' not run' % (fmt(v), fmt(m.M(v[1] + 1)), m.z))
        if m.x != m.y:
            m.setA(m.x, v)
        m.setR(2, d)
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


def refx_chain_end(m, t):
    """t a REFx: the cell its chain of REFx ends at when that cell is
    unbound (UNDF) or a hooked variable with its MRB on (HOOKx, 0b);
    else None (F4 twenty-seventh milestone, read_variable)"""
    while t[0] == REF | 1:
        c = m.M(t[1])
        if c[0] == UNDF or c[0] == 0x0b and 'rv_refx_hookx_off' not in pimf.INJECTED:
            return t[1]
        t = c
    return None


def refx_chain_atomic(m, t):
    """t a REFx: the value its chain of REFx ends at, MRB off, when that
    is an INT or an ATOM; else None (F4 twenty-eighth milestone,
    read_variable)"""
    n = 0
    while t[0] == REF | 1 and n < 64:
        t = m.M(t[1])
        n += 1
    if t[0] & ~1 in (INT, ATOM):
        return (t[0] & ~1, t[1])
    return None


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
    chain2 = len(refs) == 2 and refs[1][0] == REF and 'sve_chain2_off' not in pimf.INJECTED
    if v is None and (len(refs) == 1 or chain2) and refs[0][0] == REF \
            and 'sve_unbound_off' not in pimf.INJECTED:
        # F4 twenty-seventh milestone (owner decision 35): V unbound two
        # REFo away (ipl:boot/0 13474512): the walk 0d8e-0d94 (0d94's case
        # on 0dc0's held set-up) frees the middle cell at 0d93 onto R19,
        # then 0dd2 -> 0de0 -> 0dd9 -> 4d80 as for one REFo
        # (bodies.body_builtin_suspend).  Injection 'sve_chain2_off'
        # F4 twenty-first milestone: V unbound through one REFo (ipl:boot/0
        # 5134, new_vector's deferred output): 5007 'call 0d87' -> 0dd9 ->
        # 4d80, the shared suspension (owner decision 25;
        # bodies.body_builtin_suspend; OBSERVED once).  Injection
        # 'sve_unbound_off' (the old raise)
        from vector import body_operand
        body_operand(m, m.x, 1)
    # F4 seventh milestone, NOT TAKEN (opt-in 'sve_mrb_on'): on the SYNTHETIC
    # state (f4_arms sve_vect1x .. sve_vectx; HELD 30 / 31 words 5007 ..
    # 5033 500e) the held words write an MRB-on vector in place, but on 4
    # MODEL-STARTED segments (200704519, 200704524: VECTx 1f; 200714992,
    # 200714997: VECT5x 1b; the seventh sweep with the arm on) they COPY it
    # into a sized head (R03 {INT, 5} / {tag, 0}); the condition that picks
    # the copy is not read, so pimf refuses
    # (a GAP, not a wrong DIFF; f4.md seventh milestone)
    mrb_ok = (VECT0 + 2 <= v[0] <= VECT0 + 13 or v[0] == VECT | 1) and not refs \
        and 'sve_mrb_on' in pimf.INJECTED if v is not None else False
    # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 13477253, HELD 35
    # words 5007 0d87 0d8e 0d8f 0d90 0dc0 0d93 0d94 0dcf 0d95 5008 ..
    # 500e): V bound two REFo away (a long VECTo): the walk frees both
    # cells onto R19, the first at 0d93 (the cell := R19's word, R19 :=
    # {VECT1o, cell}: decision 35's stamp on the ALU value), the second at
    # 0d95 (the same), then the element written as for one REFo.
    # INFERENCE (one case: a long vector, MRB off).  Injection
    # 'sve_chain2_bound_off' (the old raise)
    bound2 = v is not None and len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
        and not v[0] & 1 and 'sve_chain2_bound_off' not in pimf.INJECTED
    # (reached through one REF, nothing freed: F4 thirty-third milestone,
    # OBSERVED ipl:boot/0 199382162 (REFo), 199410320 (REFx); injection
    # 'sve_copy_ref_off')
    if v is not None and (not refs or len(refs) == 1 and 'sve_copy_ref_off' not in pimf.INJECTED) \
            and VECT0 + 2 <= v[0] <= VECT0 + 13 and v[0] & 1 \
            and not mrb_ok and 'sve_copy_off' not in pimf.INJECTED \
            or v is not None and len(refs) == 1 and refs[0][0] == REFx \
            and VECT0 + 2 <= v[0] <= VECT0 + 13 and 'sve_copy_ref_off' not in pimf.INJECTED:
        v = (v[0] | 1, v[1])    # (0dac: marked through a REFx)
        return sve_copy(m, v, w4, w5)
    if v is not None and not refs and v[0] == VECT and m.M(v[1])[0] & ~1 == VECT \
            and 'sve_diff_off' not in pimf.INJECTED:
        return sve_difference(m, v, m.A(m.y), w4, w5)
    if v is not None and not refs and v[0] == VECT | 1 and not mrb_ok and 'sve_version_off' not in pimf.INJECTED:
        return sve_version(m, v, w4, w5)
    if v is None or len(refs) > 1 and not bound2 or (refs and refs[0][0] != REF) \
            or (v[0] & 1 and not mrb_ok):
        raise Unreached('set_vector_element on %s' % fmt(m.A(m.x)))
    i = m.A(m.y)
    if i[0] & ~1 == REF and not bound2 and 'sve_index_ref_off' not in pimf.INJECTED:
        # the index through a REF (5008 -> 0d88, after V's own walk): a
        # value, or unbound: the shared suspension on operand 2 (4d80, the
        # frame 5009 left).  F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199430182.  Injection 'sve_index_ref_off'
        from vector import body_operand
        if refs:
            free_refo(m, refs[0], VECT1)
            refs = []
        i = body_operand(m, m.y, 2, (v,))
    if i[0] != INT:
        raise Unreached('set_vector_element index %s' % fmt(i))
    base, n = vector_cells(m, v)
    if not 0 <= i[1] < n:
        raise Unreached('set_vector_element: out of bounds')
    if bound2:
        free_refo(m, refs[0], VECT1)
        free_refo(m, refs[1], VECT1)
    elif refs:
        free_refo(m, refs[0], VECT1)
    new = m.A(m.z)
    old = m.M(base + i[1])
    # (hooked the same, through one REFo: F4 thirty-third milestone, OBSERVED
    # ipl:boot/0 199287311, HELD 33 words .. 4d73 4d78 0df0 0df6 0e12 502f
    # ..: the REFo handed back.  Injection 'sve_old_hook_off')
    # (a merger's input MGHOK two REFo away, 199290965 HELD 41 words: the
    # first cell freed (0df7-0dfa), the second REFo handed back; an MHOOK one
    # REFo away, 199293249.  Injections 'sve_old_chain2_off', 'sve_old_mhook_off')
    ov, orefs = sderef(m, old, hooked=() if 'sve_old_hook_off' in pimf.INJECTED else (0x0a, 0x0b)
                       + (() if 'sve_old_mhook_off' in pimf.INJECTED else (0x0c, 0x28)))
    if ov is None and len(orefs) == 2 and orefs[0][0] == REF and orefs[1][0] == REF \
            and 'sve_old_chain2_off' not in pimf.INJECTED:
        free_refo(m, orefs[0], VECT1)
        old, orefs = orefs[1], orefs[1:]
    if ov is None and len(orefs) > 2 and all(r[0] == REF for r in orefs) \
            and 'sve_old_chain_n_off' not in pimf.INJECTED:
        # (longer, every cell but the last the same, 0df7 in order:
        # 199719342, six REFo; injection 'sve_old_chain_n_off')
        for r in orefs[:-1]:
            free_refo(m, r, VECT1)
        old, orefs = orefs[-1], orefs[-1:]
    if ov is None and orefs[0][0] == REFx and 'sve_old_refx_unbound_off' not in pimf.INJECTED:
        # (a REFx, one or more, to an unbound or hooked variable: {REFx, the
        # variable} handed back, nothing freed; F4 thirty-third milestone,
        # OBSERVED ipl:boot/0 199295672, HELD 37 words .. 4d7b 0df3 (0e35
        # 0e36 0e21) 0e35 0e36 0e32 502f ..)
        # Injection 'sve_old_refx_unbound_off' (the old raise)
        old, orefs = (REFx, orefs[-1][1]), [(REF, 0)]
    unbound = ov is None and len(orefs) == 1 and (old[0] == REF or orefs[0] == (REF, 0)) \
        and 'sve_old_unbound_off' not in pimf.INJECTED
    if (ov is None and not unbound) or len(orefs) > 1:
        raise Unreached('set_vector_element: old element %s' % fmt(old))
    m.setM(base + i[1], new)
    if unbound:
        # F4 seventeenth milestone (ipl:boot/0 2996, HELD 34 words: 502e
        # reads the element, 4d70-4d78 read its cell, UNDF, 0df0-0e12 no
        # write, 500d A[w4] := the element as held): an old element that
        # is a REFo to an unbound variable is handed back as that REFo,
        # the variable kept, nothing freed.  A REFx to one, a chain of two
        # NOT run.  Injection 'sve_old_unbound_off' (raised again)
        m.setA(w4, old)
        m.setA(w5, v)
        short = VECT0 + 2 <= v[0] <= VECT0 + 13 and 'sve_r03_int' not in pimf.INJECTED
        m.setR(3, (v[0] if short else INT, n))
        m.jump(m.pc + 2)
        return
    if orefs:
        if orefs[0][0] != REF:
            if 'sve_old_refx_off' in pimf.INJECTED:
                raise Unreached('set_vector_element: old element through a REFx')
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 191746682,
            # 191746764, HELD 34 words 5007 .. 502e 4d70-4d73 4d7b 0df3 0e35
            # 0e36 0e24 502f ..): the old element one REFx from its value:
            # nothing freed, A[w4] := the value (refx_value: an INT's MRB
            # dropped).  Injection
            # 'sve_old_refx_off' (the old raise)
            from guards import refx_value
            ov = refx_value(ov)
        elif ov[0] < 0x20 and ov[0] & 1 and 'sve_old_refo_mrb_off' not in pimf.INJECTED:
            # (a REFo to an MRB-on value: its cell kept, A[w4] := the value;
            # F4 thirty-third milestone, OBSERVED ipl:boot/0 199294088, HELD
            # 33 words .. 0df0 0df6 0e03 502f ..; injection 'sve_old_refo_mrb_off'.
            # An INTx / ATOMx with its MRB off: 199884645, .. 0e04 502f ..;
            # injection 'sve_old_refo_atomicx_off')
            if ov[0] in (INT | 1, ATOM | 1) and 'sve_old_refo_atomicx_off' not in pimf.INJECTED:
                ov = (ov[0] & ~1, ov[1])
        else:
            free_refo(m, orefs[0], VECT1)
    m.setA(w4, ov)
    m.setA(w5, v)
    # R03 := n with the vector word's tag for a short vector (F4 seventh
    # milestone, f4_arms sve_vect3o / _vect3x: held {VECT3o, 3}; the
    # distinct sweep's 'r 3' DIFFs), {INT, n} for a long one (HELD 429,
    # 610, 999).  Injection 'sve_r03_int'
    short = VECT0 + 2 <= v[0] <= VECT0 + 13 and 'sve_r03_int' not in pimf.INJECTED
    m.setR(3, (v[0] if short else INT, n))
    m.jump(m.pc + 2)


def sve_copy_element(m, e):
    """an element of a shared vector as the copy reads it (4d70-4d7b, 0df0 /
    0df3, 3df7): through REFs to its value, the cells of REFo to an MRB-off
    value freed ({VECT1o, cell}), an INT or ATOM with its MRB off, a pointer
    with its MRB on; None: another shape, kept as it stands"""
    refs, w = [], e
    while w[0] & ~1 == REF and len(refs) < 64:
        refs.append(w)
        w = m.M(w[1])
    if w[0] in (UNDF, pimf.MGHOK) and refs and 'sve_copy_undf_off' not in pimf.INJECTED:
        # MC-F4 (2027-01-01; MODEL-STARTED census 201330578 and 37 more
        # segments, HELD 122 words .. 503a 4d70-4d73 4d78 0df0 0df6 0e00
        # 0df7-0dfa 0e12 503b ..): an unbound variable through two REFo:
        # the first cell freed ({VECT1o, cell}), the element := {REFx, the
        # variable}, as _version_old's; through one REFx (the element the
        # first walk wrote, 4d7b 0df3 0e35 0e36 0e32): kept; through one
        # REFo (4d78 0df0 0df6 0e12, census 200655713, 20 segments): {REFx,
        # the variable}, nothing freed.  A merger input cell ({MGHOK, rec})
        # the same as a variable (REFo-REFo, census 201349940, 14 segments).
        # INFERENCE.  Injection 'sve_copy_undf_off'
        if len(refs) == 1 and refs[0][0] == REF:
            return (REFx, refs[0][1])
        if len(refs) == 2 and all(r[0] == REF for r in refs):
            free_refo(m, refs[0], VECT1)
            return (REFx, refs[1][1])
        if len(refs) == 1 and refs[0][0] == REFx:
            return refs[0]
        if len(refs) == 2 and refs[0][0] == REFx and refs[1][0] == REF and w[0] == pimf.MGHOK:
            # a REFx then a REFo to a merger input cell: {REFx, that cell},
            # nothing freed (census 201183456, one segment)
            return (REFx, refs[1][1])
        return None
    if w[0] >= 0x20 or w[0] & ~1 in (REF, UNDF, 0x0a, 0x0c):
        return None
    if refs and all(r[0] == REF for r in refs) and not w[0] & 1:
        for r in refs:
            free_refo(m, r, VECT1)
    return (w[0] & ~1, w[1]) if w[0] & ~1 in (INT, ATOM) else (w[0] | 1, w[1])


def sve_copy(m, v, w4, w5):
    """set_vector_element on a short vector held with its MRB on (F4
    thirty-third milestone, OBSERVED ipl:boot/0 199291403, VECT3x, HELD 86
    words .. 500a 500f 3df6 3df7 3e02 5010 .. 5032 5034 5035 1f04-1f0d 1e33
    3332 3333 3343-3346 5036-503f 500e; this is the copy arm the seventh
    milestone's MODEL-STARTED segments took): the old one is kept; a new
    vector off the sized list takes its elements (each read through 4d70 and
    written back, 503e), then the new element (503f): A[w5] := it, A[w4] :=
    the old element.  Run: atomic elements only (a pointer is marked by
    3df7's multiway, not run).  Injection 'sve_copy_off' (the old raise)"""
    base, n = vector_cells(m, v)
    i = m.A(m.y)
    if i[0] != INT or not 0 <= i[1] < n:
        raise Unreached('set_vector_element index %s' % fmt(i))
    els = [m.M(base + k) for k in range(n)]
    if 'sve_copy_walk_off' not in pimf.INJECTED:
        # each element dereferenced and marked, the one replaced first
        # (500f), then all in order (503a-503e): F4 thirty-third milestone,
        # OBSERVED ipl:boot/0 199397278, 199397284, 199410320.  Injection
        # 'sve_copy_walk_off' (the elements as they stand)
        for k in [i[1]] + [k for k in range(n) if k != i[1]]:
            w = sve_copy_element(m, els[k])
            if w is not None and w != els[k]:
                m.setM(base + k, w)
                els[k] = w
    # (an element with its MRB on already, 199294670: copied as it is)
    if any(e[0] not in (INT, ATOM) and not (e[0] & 1 and e[0] < 0x20) for e in els):
        raise Unreached('set_vector_element: the copy of %s with elements %s, not run'
                        % (fmt(v), [fmt(e) for e in els]))
    new = m.A(m.z)
    # (2 cells off R1a, 1f0d's row 1e32: OBSERVED ipl:boot/0 199344890;
    # injection 'sve_copy2_off')
    c = m.pop2() if n == 2 and 'sve_copy2_off' not in pimf.INJECTED else m.popn(n)
    for k, e in enumerate(els):
        m.setM(c + k, e)
    m.setM(c + i[1], new)
    m.setA(w4, els[i[1]])
    m.setA(w5, (v[0] & ~1, c))
    m.setR(3, (v[0], 0))        # the loop's count run out (5039)
    m.jump(m.pc + 2)


def sve_version(m, v, w4, w5):
    """set_vector_element on a long vector held with its MRB on (F4
    thirty-third milestone, OBSERVED ipl:boot/0 199341275 and six more, HELD
    52 / 53 words .. 500a 500f 3df6 3df7 3e02 / 3e03 / 3e0a 5010 .. 5032
    5034 5040 5041 3331-3346 5042-5048 500e): the body is updated in place
    under a new header off f3p and the old header is made a difference:
    {VECTx, the new header}, {INT, i}, the old element (its MRB on); A[w4]
    := the old element, A[w5] := {VECTx, the new header}.  Run: an old
    element held directly, the header a {VDESC, ..} one (a reader that
    meets a difference, 5024's other row, raises in vector_cells).
    Injection 'sve_version_off' (the old raise)"""
    from vector import mrb_on
    i = m.A(m.y)
    if m.M(v[1])[0] & ~1 == VECT and 'sve_diff_off' not in pimf.INJECTED:
        return sve_difference(m, v, i, w4, w5)
    base, n = vector_cells(m, v)
    if i[0] != INT or not 0 <= i[1] < n:
        raise Unreached('set_vector_element index %s' % fmt(i))
    old = m.M(base + i[1])
    old = _version_old(m, old)
    new = m.A(m.z)
    m.setM(base + i[1], new)
    h = m.popn(3)
    for k, w in enumerate(((VDESC, base), (INT, n), (INT, n))):
        m.setM(h + k, w)
    for k, w in enumerate(((VECT | 1, h), (INT, i[1]), old)):
        m.setM(v[1] + k, w)
    m.setA(w4, old)
    m.setA(w5, (VECT | 1, h))
    # (R03 the sized pop's: 5, or -1 from its refill, 199511230)
    m.jump(m.pc + 2)


def _version_old(m, old):
    """4d70-4d78, 0df0-0dfb: the old element of a version array through its
    REFs, with its MRB on: one REFo to an MRB-off value (OBSERVED ipl:boot/0
    199877728, a STRGo): the cell freed ({VECT1o, cell}); two REFo to an
    unbound variable (199878304, HELD .. 0e00 0df7-0dfa 0e12 ..): the first
    cell freed, {REFx, the variable}.  Injection 'sve_old_version_ref_off'"""
    from vector import mrb_on
    if old[0] == REFx and 'sve_old_version_refx_off' not in pimf.INJECTED:
        # MC-F4 (2027-01-01; MODEL-STARTED, 32 segments): one REFx, nothing
        # freed: to an unbound variable the REFx as it stands (HELD 58 words
        # .. 4d73 4d7b 0df3 0e35 0e36 0e32 .., 25 segments, census
        # 201222934), to a value (a STRGo / STRGx, 0e23, 7 segments) the
        # value with its MRB on.  INFERENCE.  Injection
        # 'sve_old_version_refx_off'
        w1 = m.M(old[1])
        if w1[0] == UNDF:
            return old
        if w1[0] & ~1 == STRG:
            # (the value tags run: a STRG only; others raise below)
            return mrb_on(w1)
    if old[0] == REF and 'sve_old_version_ref_off' not in pimf.INJECTED:
        w1 = m.M(old[1])
        if w1[0] == REF and m.M(w1[1])[0] in (UNDF, 0x0a, 0x0b, 0x0c, 0x28):
            free_refo(m, old, VECT1)
            return (REF | 1, w1[1])
        v, refs = sderef(m, old)
        if v is not None and len(refs) == 1 and v[0] < 0x20 and not v[0] & 1:
            free_refo(m, refs[0], VECT1)
            return mrb_on(v)
    if old[0] & ~1 == REF or old[0] >= 0x20 and old[0] != 0x26 or old[0] in (0x0a, 0x0b, 0x0c, UNDF):
        raise Unreached('set_vector_element: a difference of %s, not run' % fmt(old))
    return mrb_on(old)


def version_cell(m, v, i):
    """5022-502c: the cell that holds element i of the long vector v whose
    header is a difference ({VECTx, the next header}, {INT, index}, the
    element): the first difference for i on the way, else the body's"""
    h = v[1]
    for _ in range(1 << 16):
        w = m.M(h)
        if w[0] == VDESC:
            return w[1] + i, m.M(h + 1)[1]
        if w[0] & ~1 != VECT:
            break
        if m.M(h + 1)[1] == i:
            return h + 2, None
        h = w[1]
    raise Unreached('vector header %s' % fmt(m.M(h)))


def sve_difference(m, v, i, w4, w5):
    """set_vector_element on a long vector whose header is itself a
    difference (F4 thirty-third milestone; 5022 5023 (5031) 5024 5026-502b).
    Shared, that is v's MRB on (5031 sets sw01) or the cell found past the
    first difference (5028 sets it; OBSERVED ipl:boot/0 199510674, HELD 65
    words, 199510691, 58, .. 5032 5034 5040 5049 3331-3346 504a-504d):
    nothing of the old version changes; a new three-cell record off f3p {v
    as held}, {INT, i}, the new element, and A[w5] := {VECTo, it}; A[w4] and
    the cell found := the old element, MRB on (500f 5010).  Else (5033, as
    set_vector_element's own arm, NOT run) the cell := the new element in
    place, A[w5] := v.  An element found in the body itself NOT run.
    Injection 'sve_diff_off' (the old raise)"""
    from vector import mrb_on
    if i[0] != INT:
        raise Unreached('set_vector_element index %s' % fmt(i))
    c, n = version_cell(m, v, i[1])
    # (an element still in the body: the same, 199818913; injection
    # 'sve_diff_body_off')
    if n is not None and 'sve_diff_body_off' in pimf.INJECTED:
        raise Unreached('set_vector_element: a difference, element %d in the body, not run' % i[1])
    old, new = m.M(c), m.A(m.z)
    if not v[0] & 1 and c == v[1] + 2:
        if old[0] & ~1 == REF or old[0] >= 0x20 or old[0] in (0x0a, 0x0b, 0x0c, UNDF):
            raise Unreached('set_vector_element: a difference of %s, not run' % fmt(old))
        m.setM(c, new)
        m.setA(w4, old)
        m.setA(w5, v)
        m.setR(3, (INT, 2))     # 5008's position, no size read (502e not run)
        m.jump(m.pc + 2)
        return
    old = _version_old(m, old)
    m.setM(c, old)
    h = m.popn(3)
    for k, w in enumerate((v, (INT, i[1]), new)):
        m.setM(h + k, w)
    m.setA(w4, old)
    m.setA(w5, (VECT, h))
    # (R03 the sized pop's: 5, or -1 from its refill, 199511230)
    m.jump(m.pc + 2)


def same_string(m, a, b):
    da, db = m.M(a[1]), m.M(b[1])
    if da[0] != CDESC or db[0] != CDESC:
        raise Unreached('wait_value: string without a descriptor')
    if da != db:
        return False
    return all(m.M(a[1] + 1 + i) == m.M(b[1] + 1 + i) for i in range(da[1] & 0xffffff))


def wv_fail(m):
    """wait_value's fail exits: R04 := R11 + 1 (fail_alt_plus1).  F4
    twenty-sixth milestone (decision 34, the XR shadow): each exit's last
    XR write is 'XR <- R11' (3543, 3545; 3919 for two INTo), R11 as it
    stands (the OURS probe over boot/0: 924 such exits, XR = R11 in
    each).  Checked against the held XR by f4_count at every boundary.
    Injection 'xr_wv_fail_r19' (XR := R19, the on arms' value)"""
    fail_alt_plus1(m)
    m.xr = m.R(0x19 if 'xr_wv_fail_r19' in pimf.INJECTED else 0x11)


def wv_vectors(m, a, v, refs):
    """two short vectors of one size whose elements are equal integers (F4
    thirty-third milestone, OBSERVED ipl:boot/0 199284081, 199284359,
    VECT3o, HELD 77 / 104 words 3548-354a 352c 352d 3561 3565-357b ..
    35aa): A[y]'s REFo freed (34d5: {VECT0x, cell}); per element x's then
    y's: held directly (3568), or through a REFo to an INTx, whose cell is
    kept and the element := {INTo, n} (34db, 3575 / 3579), or to an INTo,
    whose cell is freed (199287136, two VECT3x held directly).  Any other
    element, unequal ones (35b1) NOT run: raised before anything is
    written.  Injection 'wv_vectors_off' (the old raise)"""
    n = (v[0] - VECT0) >> 1
    plan, left = [], -1
    for i in range(n):
        vals = []
        for base in (a[1], v[1]):
            e = m.M(base + i)
            t = m.M(e[1]) if e[0] == REF else e
            # (atoms the same: 199330244, HELD 92 words; injection
            # 'wv_vectors_atom_off')
            k = t[0] & ~1
            if k not in ((INT,) if 'wv_vectors_atom_off' in pimf.INJECTED else (INT, ATOM)) \
                    or e[0] != REF and t[0] & 1:
                return False
            vals.append((k, t[1]))
            if e[0] == REF:
                plan.append((base + i, (k, t[1]), None if t[0] & 1 else e))
        if vals[0] != vals[1]:
            # (element i differs, both atomic: the elements so far as
            # below, then the fail exit 357c-357e 3580 3584 3587-358a, R03
            # the elements left; OBSERVED ipl:boot/0 199349513, HELD 59
            # words.  INFERENCE (one case).  Injection
            # 'wv_vectors_fail_off')
            if 'wv_vectors_fail_off' in pimf.INJECTED:
                return False
            left = n - 1 - i
            break
    if len(refs) > 1 or refs and (refs[0][0] != REF or v[0] & 1):
        return False
    if refs:
        m.setA(m.y, v)
        free_refo(m, refs[0], VECT0x, head_tag=VECT0x)
    for c, w, e in plan:
        if e is None:
            retag_r19(m)
        else:
            free_refo(m, e, VECT0x, head_tag=VECT0x)
        m.setM(c, w)
    m.setR(3, (INT, max(left, 0)))  # (0: the element count run out)
    if left >= 0:
        wv_fail(m)
    return True


@routine('wait_value')
def wait_value_38d6(m):
    """wait_value x y: A[y] dereferenced (a REFo to a value with its MRB
    on: nothing freed), the same as A[x] (two strings of the same
    content, 390a-354d): on; R03 := R19's word (HELD 1012).  Other kinds
    and the fail arm NOT run."""
    a0, b0 = m.A(m.x), m.A(m.y)
    if a0[0] == REFx and b0[0] & ~1 == INT and m.M(a0[1])[0] == INT | 1 and 'wv_xrefx_intx_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 200233226, HELD 5
        # words 38c6 391b 3918-391a): A[x] a REFx to an INTx: A[x] := it as
        # it stands, nothing freed, then as held directly.  Injection
        # 'wv_xrefx_intx_off'
        a0 = m.M(a0[1])
        m.setA(m.x, a0)
    elif a0[0] == REF and b0[0] & ~1 == STRG and m.M(a0[1])[0] == STRG | 1 and 'wv_xref_strgx_off' not in pimf.INJECTED:
        # (a REFo to an STRGx the same: 200233744; injection
        # 'wv_xref_strgx_off')
        a0 = m.M(a0[1])
        m.setA(m.x, a0)
    elif a0[0] == REF and b0[0] == REF and m.M(b0[1])[0] == STRG | 1 and m.M(a0[1])[0] == REF \
            and m.M(m.M(a0[1])[1])[0] == STRG and 'wv_xchain2_strg_off' not in pimf.INJECTED:
        # (A[x] two REFo from an STRGo, A[y] one from an STRGx: 200233894,
        # HELD 34 words 38da 392c 390a 390b 34be ..: A[x] := the string, its
        # cells freed at once (392c: the last := R19's word, R19 := the
        # first REFo), then A[y]'s walk stamps R19's word (34d5, 34db).
        # Injection 'wv_xchain2_strg_off')
        last = m.M(a0[1])[1]
        m.setA(m.x, m.M(last))
        m.setM(last, m.R(0x19))
        m.setR(0x19, a0)
        a0 = m.A(m.x)
        retag_r19(m)
    if a0[0] == REF and b0[0] == REF and 'wait_value_refo_int_off' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 67963, HELD 12
        # words 38c2 38c3 391b 391c 34be-34c0 34d4 34d5 34c2 391d 391e, with
        # f4_count's wv_deref_j1 / wv_deref_cnd1 reading of 34c2): both
        # through one REFo to an INTo, the values equal: A[x] := x's value,
        # its cell freed (38c3: the cell := R19's word); A[y] := y's value,
        # its cell freed by 34be's walk (34d4 / 34d5: the cell := R19's
        # word stamped VECT0x, R19 := {VECT0x, cell}); on (391e).  Unequal
        # values (391f, the fail exit), other values and chains NOT run.
        # Injection 'wait_value_refo_int_off' (the old raise)
        va, ra = sderef(m, a0)
        vb, rb = sderef(m, b0)
        if va is not None and vb is not None and len(ra) == 1 and len(rb) == 1 \
                and va[0] == INT and vb[0] == INT and va == vb:
            m.setA(m.x, va)
            free_refo(m, ra[0])
            m.setA(m.y, vb)
            free_refo(m, rb[0], VECT0 | 1, head_tag=VECT0 | 1)
            return
        if va is not None and vb is not None and len(ra) == 1 and len(rb) == 1 \
                and va[0] == INT and vb[0] == INT and 'wv_refo_int_fail_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 170389109, HELD
            # 14 words 38c2 38c3 391b 391c 34be-34c0 34d4 34d5 34c2 391d 391e
            # 391f 391a): the same with unequal values: both registers and
            # both frees as above, then the fail exit (391f 'XR <- R11', 391a
            # R04 := XR + 1, mekbn rtl).  INFERENCE (one case).  Injection
            # 'wv_refo_int_fail_off' (the old raise)
            m.setA(m.x, va)
            free_refo(m, ra[0])
            m.setA(m.y, vb)
            free_refo(m, rb[0], VECT0 | 1, head_tag=VECT0 | 1)
            wv_fail(m)
            return
    if a0[0] == REF and b0[0] == INT and m.M(a0[1]) == b0 and 'wv_refo_int_direct_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 170389111, HELD 4
        # words 38c2 38c3 391b 3918): A[x] through one REFo to an INTo, A[y]
        # an INTo held directly, equal: A[x] := the value, its cell freed
        # (38c3 R19 := MAR2, the cell := R19's word), on.  Unequal values NOT
        # run.  INFERENCE (one case).  Injection 'wv_refo_int_direct_off'
        m.setA(m.x, b0)
        free_refo(m, a0)
        return
    # (an INTx too, the values alone compared: 200233240, 200247642;
    # injection 'wv_intx_off')
    if a0[0] & ~1 == INT and b0[0] & ~1 == INT and 'wait_value_int_off' not in pimf.INJECTED \
            and (a0[0] == b0[0] == INT or 'wv_intx_off' not in pimf.INJECTED):
        # F4 fourth milestone (OBSERVED MODEL-STARTED: 193118385 equal,
        # 193118352 not: 38c2 -> 391b -> 3918 (-391a)): two INTo held
        # directly: equal on, else the fail exit (R04 := R11 + 1)
        if a0[1] != b0[1]:
            wv_fail(m)
        return
    if a0[0] == ATOM and b0 == a0 and 'wv_atoms_same_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 175039998,
        # 175125775, HELD 9 words 38d2 3900 390a 390f 3910 3548-354a 3522):
        # the same ATOMo held directly twice: on, nothing written.
        # Injection 'wv_atoms_same_off' (the old raise)
        return
    if a0[0] == ATOM and b0[0] == ATOM and a0 != b0 and 'wait_value_atoms_fail_off' not in pimf.INJECTED:
        # F4 twenty-ninth milestone (OBSERVED ipl:boot/0 21850822, HELD 11
        # words 38d2 3900 390a 390f 3910 3548-354a 3522 3523 3521, with
        # f4_count's wv_odsf2_mar1 entry rule): two unequal ATOMo held
        # directly: the fail exit, R04 := R11 + 1 (3521), XR := R11
        # (3523), as wv_fail.  Equal atoms: above.  Injection
        # 'wait_value_atoms_fail_off' (the old raise)
        wv_fail(m)
        return
    if a0[0] & ~1 == REF and b0[0] & ~1 not in (REF, UNDF) and 'wv_x_ref_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: A[x] through one REFo, A[y] held
        # directly.  Unbound (OBSERVED ipl:boot/0 199794661, against a
        # STRGo, HELD 11 words 38d2 3900 3901 3930 3a35 3a33 3a3c-3a40):
        # noted.  A STRGo against a STRG (199794791, HELD 20 words 38da
        # 392c 390a ..): A[x] := it, its cell freed with the REFo's tag,
        # then as two held directly.  Injection 'wv_x_ref_off'
        va, ra = sderef(m, a0)
        if va is None and len(ra) == 1 and a0[0] == REF:
            guards.note_suspension(m, ra[0])
            return
        if va is not None and len(ra) == 1 and a0[0] == REF and va[0] == STRG and b0[0] & ~1 == STRG:
            m.setA(m.x, va)
            free_refo(m, a0)
        else:
            raise Unreached('wait_value: A[x] %s to %s, not run' % (fmt(a0), fmt(va) if va else 'unbound'))
    v, refs = sderef(m, m.A(m.y))
    a = m.A(m.x)
    if a[0] < 0x20 and b0[0] < 0x20 and not refs and v is not None and a[0] & ~1 != v[0] & ~1 \
            and 'wv_tags_differ_off' not in pimf.INJECTED:
        # (two values held directly of different kinds: the fail exit;
        # OBSERVED 199398987, a VECT2o against an INT, HELD 13 words 38d2
        # 3900 390a 390f 3910 3548-354a 352a 352b 3561-3563.  Injection
        # 'wv_tags_differ_off')
        if VECT0 + 2 <= a[0] <= VECT0 + 13:
            m.setR(3, (INT, (a[0] - VECT0) >> 1))   # (the element count, loaded for the loop)
        wv_fail(m)
        return
    # (an INT against one the same: 199382259, HELD 13 words 38c2 391b 391c
    # 34be .. 391d-391f 391a; injection 'wv_int_other_off')
    if v is not None and (a[0] == ATOM or a[0] == INT and 'wv_int_other_off' not in pimf.INJECTED) \
            and len(refs) == 1 and refs[0][0] == REF and v[0] < 0x20 \
            and not v[0] & 1 and v[0] != a[0] and 'wv_atom_other_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199332190, an ATOMo
        # against a REFo to a VECT2o, HELD 19 words 38d2 3900 390a 390b
        # 34be-34c0 34d4 34d5 34ca 390c-390e 3548-354a 3522 3523 3521): A[y]
        # := the value, its cell freed ({VECT0x, cell}), the fail exit.
        # Injection 'wv_atom_other_off'
        m.setA(m.y, v)
        free_refo(m, refs[0], VECT0 | 1, head_tag=VECT0 | 1)
        wv_fail(m)
        return
    if v is not None and VECT0 + 2 <= v[0] <= VECT0 + 13 and a[0] & ~1 == v[0] & ~1 \
            and 'wv_vectors_off' not in pimf.INJECTED and wv_vectors(m, a, v, refs):
        return
    if v is not None and len(refs) == 1 and refs[0][0] == REF and v[0] == STRG and a[0] & ~1 == STRG \
            and a[1] != v[1] and same_string(m, a, v) and 'wv_ref_strg_free_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199940705, HELD 28
        # words 38d6 392f 390a 390b 34be-34c0 34d4 34d5 34d0 390c-390e 3548
        # .. 3544 354d): an equal STRGo one REFo away: R03 := R19's word
        # (34be's XR), A[y] := the string, the cell freed ({VECT0x, cell}).
        # Injection 'wv_ref_strg_free_off' (the old raise)
        m.setR(3, m.R(0x19))
        m.setA(m.y, v)
        free_refo(m, refs[0], VECT0 | 1)
        return
    if v is None or len(refs) > 1 or (refs and not v[0] & 1):
        raise Unreached('wait_value on %s' % fmt(m.A(m.y)))
    if a[0] & ~1 == STRG and v[0] & ~1 == STRG and (
            not refs or len(refs) == 1 and refs[0][0] == REF and v[0] & 1
            # (F4 twenty-second milestone, OBSERVED ipl:boot/0 76998, HELD
            # 24 words: A[y] a REFo to an STRGx, kept (34d5 / 34db write
            # the cell back), A[y] := it; injection 'wait_value_ref_fail_off')
            and 'wait_value_ref_fail_off' not in pimf.INJECTED) \
            and m.M(a[1]) != m.M(v[1]) and 'wait_value_str_fail_off' not in pimf.INJECTED:
        if refs:
            m.setA(m.y, v)
        # F4 seventeenth milestone (ipl:boot/0 3667, HELD 14 words 38d6 392f
        # 390a 390f 3910 3548-354a 3536 354b 354c 353f 3543 3546): two
        # strings held directly whose descriptors differ: the fail exit,
        # R04 := R11 + 1 (3543 / 3546; 354c's frame dropped, f4_count
        # wv_str_frame).  Equal descriptors with other words, a REF
        # operand NOT run.  353f R03 := MDR2 / 24, A[y]'s descriptor's
        # low 24 bits under its tag (OBSERVED {CDESC, 8}: A[x]'s is 0, so
        # A[y]'s, not discriminated further).  Injection
        # 'wait_value_str_fail_off'
        d = m.M(v[1])
        m.setR(3, (d[0], d[1] & 0xffffff))
        wv_fail(m)
        return
    if a[0] & ~1 == STRG and v[0] & ~1 == STRG and m.M(a[1]) == m.M(v[1]) \
            and m.M(a[1])[0] == CDESC and not same_string(m, a, v) \
            and (not refs or len(refs) == 1 and refs[0][0] == REF and v[0] & 1) \
            and 'wait_value_content_fail_off' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 144749, HELD 29
        # words .. 353f 3540-3542 3541 3542 3543 3546): equal descriptors,
        # the words differ first at index i (1 here): the fail exit, R04 :=
        # R11 + 1; R03 := the descriptor's n under its tag (353f), less one
        # per '-- lc' (MCF EM1 10 at 3540 and at each 3542: i + 2).  Only i
        # = 1 run.  Injection 'wait_value_content_fail_off' (the old raise)
        d = m.M(v[1])
        n = d[1] & 0xffffff
        i = next(k for k in range(n) if m.M(a[1] + 1 + k) != m.M(v[1] + 1 + k))
        if refs:
            m.setA(m.y, v)
        if i == n - 1 and 'wv_content_last_r03' not in pimf.INJECTED:
            # F4 twenty-fifth milestone (OBSERVED ipl:boot/0 1581469, n 4,
            # i 3, HELD 33 words .. 353f 3540-3542 3541 3542 3541 3542 3541
            # 3544-3546): the last words differ: the loop's last compare
            # leaves by 3541 -> 3544, 'W03 <- XR' (mekbn), not 3543's
            # count.  XR is 34be's 'XR <- R19' when A[y] came through a REF
            # (the walk 34be-34db, R19 back as it was): R19's word.  Held
            # directly (no walk), XR is what an earlier instruction left
            # (ipl:boot/0 2730960: not R19), which pimf does not carry:
            # raised.  Injection 'wv_content_last_r03' (the count, the i =
            # 1 reading)
            # F4 twenty-sixth milestone (decision 34, the XR shadow; OBSERVED
            # ipl:boot/0 2730960, HELD 17 words 38d6 392f 390a 390f 3910
            # 3548-354a 3536 354b 354c 353f 3540 3541 3544-3546): held
            # directly, 3544 reads XR as the previous instruction left it
            # (pimf.Machine.xr_in: loud when the shadow is unknown).
            # Injection 'wv_last_xr_r19' (R19, the through-a-REF value)
            if refs or 'wv_last_xr_r19' in pimf.INJECTED:
                m.setR(3, m.R(0x19))
            else:
                m.setR(3, m.xr_in('wait_value 3544'))
        else:
            m.setR(3, (d[0], (n - (i + 2)) & 0xffffff))
        wv_fail(m)
        return
    if a[0] & ~1 != STRG or v[0] & ~1 != STRG or not same_string(m, a, v):
        raise Unreached('wait_value: %s vs %s not run' % (fmt(a), fmt(v)))
    if refs:
        m.setA(m.y, v)
    if a[1] == v[1] and 'wait_value_same_r03' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 72505, HELD 20
        # words .. 390e 3548-354a 3536 3537): the same string both sides
        # (354a's address compare): on at 3537 before the content loop,
        # R03 untouched.  Injection 'wait_value_same_r03' (R03 := R19's
        # word, the content loop's)
        return
    # equal strings at two addresses: the loop runs out at 3540 -> 3547 (or
    # 3541 -> 3544 -> 354d), 'W03 <- XR'.  Through a REF, 34be left XR :=
    # R19 (HELD 72405, 1559, 1648); held directly XR is the previous
    # instruction's (F4 twenty-sixth milestone, decision 34: the shadow,
    # loud when unknown; NOT run on boot/0 to its twenty-sixth stop)
    m.setR(3, m.R(0x19) if refs else m.xr_in('wait_value 3547'))


@routine('wait_vector_N')
def wait_vector_N_39f0(m):
    """A[x] a vector of the family's size: on; otherwise the fail exit
    3986-3987 (HELD 898: a VECT4o against 3).
    F4 fourth milestone (OBSERVED MODEL-STARTED, the distinct sweep,
    families 01-05): a VECTnx of the size held directly passes as a VECTno
    does, R02 := it (3660, 1123, 520542: 39e4 -> 39e1); through one REF
    (guards.wait_ref) to a vector of the size: A[x] and R02 := it (REFo
    to VECTnx: nothing freed, 193109159, 193106748, 200689947; REFo to
    VECTno: freed with R19's tag, 200717667, 201288402: 39e0 -> 39e5 ->
    39e1; REFx to VECTnx: 200814437, 200930247); unbound through a REFo or
    a REFx: noted (65961, 193105105: 39f0 -> 3a1f -> 3950 -> 3a38-3a40;
    200698803: 39f4 -> 3951 -> 3a2c-3a40).  NOT run: a REFx to a VECTno, a
    REF to another size or tag (a REFo to an ATOMo: 39f8 -> 3940 frees
    with R19 := MAR2, which the s_tag form leaves unset in ref/pu,
    200731060), chains of two."""
    w = m.A(m.x)
    if w[0] & ~1 == REF:
        if 'wait_ref_off' in pimf.INJECTED:
            raise Unreached('wait_vector_N on a REF')
        v, refs = sderef(m, w)
        if v is None:
            if len(refs) != 1:
                raise Unreached('wait_vector_N: an unbound variable through %d' % len(refs))
            guards.note_suspension(m, refs[-1])
            return
        if len(refs) == 1 and refs[0][0] == REF and not v[0] & 1 and (
                v[0] < VECT0 or VECT0 <= v[0] <= VECT0 + 13 and (v[0] - VECT0) >> 1 != m.fam
                # (a vector of another size, 3948 for 3940: 199843487;
                # injection 'wvn_refo_size_off')
                and 'wvn_refo_size_off' not in pimf.INJECTED) \
                and 'wvn_refo_fail_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 199148191, a
            # REFo to an INTo, HELD 39f8 39f9 3940): wait_ref's free, then
            # the alternative, R04 := R11 as it is.  INFERENCE for the other
            # plain tags.  Injection 'wvn_refo_fail_off'
            guards.wait_ref(m, m.x, refs, v)
            guards.fail_alt(m)
            return
        if len(refs) == 1 and (refs[0][0] == REFx or v[0] & 1) \
                and (v[0] & ~1 in (INT, ATOM)
                     or VECT0 <= v[0] <= VECT0 + 13 and (v[0] - VECT0) >> 1 != m.fam) \
                and 'wvn_ref_mismatch_off' not in pimf.INJECTED:
            # MC-F4 (2027-01-01; MODEL-STARTED, 26 segments): through one
            # REFx (or a REFo to an MRB-on value) to another value than a
            # vector of the size: A[x] := the value, an atomic one MRB off,
            # a pointer MRB on, nothing freed, the alternative (R04 := R11).
            # HELD 39f4 39f5 3941 (a REFx to an INTo, census 201241842; a
            # REFo to an ATOMx, 200731065), 39f4 39f5 394b / 3949 3905 3906
            # 3908 3909 (a REFx to a VECT2x, 201190261; to a VECT4o,
            # 201307473).  INFERENCE, scoped to the tags run (INT, ATOM, a
            # vector of another size).  Injection 'wvn_ref_mismatch_off'
            m.setA(m.x, (v[0] & ~1, v[1]) if v[0] & ~1 in (INT, ATOM) else (v[0] | 1, v[1]))
            guards.fail_alt(m)
            return
        if len(refs) == 1 and refs[0][0] == REFx and not v[0] & 1 \
                and VECT0 <= v[0] <= VECT0 + 13 and (v[0] - VECT0) >> 1 == m.fam \
                and 'wvn_refx_o_off' not in pimf.INJECTED:
            # MC-F4 (2026-12-30; MODEL-STARTED, the sweep's census
            # 200930247, 20 segments): a REFx to a VECTno of the size, HELD
            # 2 words 39e4 39e1 (the VECTnx row): A[x] and R02 := it with
            # its MRB on, nothing freed.  INFERENCE.  Injection 'wvn_refx_o_off'
            v = (v[0] | 1, v[1])
            m.setA(m.x, v)
        elif not (VECT0 <= v[0] <= VECT0 + 13 and (v[0] - VECT0) >> 1 == m.fam) \
                or refs[0][0] == REFx and not v[0] & 1:
            raise Unreached('wait_vector_N through %s to %s, not run' % (fmt(refs[0]), fmt(v)))
        else:
            guards.wait_ref(m, m.x, refs, v)
        w = v
    if VECT0 <= w[0] <= VECT0 + 13 and (w[0] - VECT0) >> 1 == m.fam:
        # F4 second milestone (boot0 instruction 144, a VECT4o against 4;
        # HELD, 39e0-39e1): R02 := the vector, on
        if 'wait_vect_pass_off' in pimf.INJECTED:
            raise Unreached('wait_vector_N: the pass arm on %s not run' % fmt(w))
        m.setR(2, w)
        if m.A(m.x) == w and not w[0] & 1:
            pimf.xr_carry(m)
        return
    if VECT0 + 2 <= w[0] <= VECT0 + 13 and w[0] & 1 and 'wvn_mrb_alt_off' not in pimf.INJECTED:
        # F4 fourth milestone (OBSERVED MODEL-STARTED 193108069, 200850391,
        # 201224122: a VECT3x against 4 and 2; SYNTHETIC f4_arms
        # wvn_vect3x_mismatch, while a VECT3o goes to R11 + 1): a vector
        # of another size with its MRB on leaves to R11 as it is
        guards.fail_alt(m)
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
    if 'cpfm_r03_three' in pimf.INJECTED:
        m.setR(3, (INT, 3))
    else:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 67985, HELD 43
        # words, R03 2 where 1131 / 61247 left 3): 1d9a 'R03 <- MAR1' with
        # MAR1 := 1d94's EM2 constant 6, then one count down per pass of
        # the digit loop 1d9f-1da3 (4 bits a pass): R03 := 6 - the hex
        # digits of the smaller factor (3800 at 61247: 3 passes; 4096 at
        # 67985: 4).  Only 3 and 4 digits run; a zero factor and 1d99's arm
        # NOT run.  Injection 'cpfm_r03_three' (the old constant)
        d = (high - low) >> 12 & M32
        f = min(x[1], d)
        if f == 0:
            raise Unreached('calculate_priority_from_minimum: a zero factor, not run')
        m.setR(3, (INT, 6 - len('%x' % f)))
