"""pimf: the guard routines (switch_on_*, wait*, the compares, string,
otherwise).  See pimf.py for the labels."""
import pimf
from state import FLT  # noqa: E402  (F4 thirty-first milestone)
from pimf import (routine, Unreached, sx16, fmt, M32, INT, ATOM, LIST, REF, UNDF, STRG,
                  CDESC, VECT0, VECT, NIL, COD, VDESC, HOOK)


def sderef(m, w, mhook=False, hooked=()):
    """the S stage's dereference of an operand (setup.deref): -> (value,
    refs) with refs the REF words followed; value None when the chain
    ends at an unbound cell (UNDF), refs[-1] then the variable.  mhook:
    a variable with an MHOOK chain counts as unbound (F4 sixth milestone,
    SYNTHETIC on the held words at boot0 71, f4_arms *_mh_*: wait,
    wait_integer, switch_on_non_atom / _list / _integer through a REFo or
    a REFx, and wait_atom, note it, R18 := the REF as held, R17 := [b4] - 1, to the
    alternative; injection 'mhook_guard_off').  Other routines raise on it"""
    refs = []
    while w[0] & ~1 == REF:
        c = m.M(w[1])
        refs.append(w)
        if c[0] == UNDF or mhook and c[0] == 0x0c and 'mhook_guard_off' not in pimf.INJECTED:
            return None, refs
        if c[0] in hooked:
            # hooked: the hook tags (a variable other goals wait on) that
            # count as unbound (F4 twenty-first milestone, decision 31's
            # body built-ins: bodies.int_operand; HOOKx only run)
            return None, refs
        if c[0] in (0x0a, 0x0b, 0x0c, 0x28):     # (0x0c MHOOK: sixth milestone)
            # a hooked variable or a merger's input cell: no arm of the
            # S stage's dereference for it was run (u3e)
            raise Unreached('%s: deref reaches %s, not run' % (m.name, fmt(c)))
        # F4 thirty-second milestone (OBSERVED ipl:boot/0 90803978, a
        # b_vector_element's element a REFo then 135 REFx to an ATOMx, HELD
        # 443 words .. 0e01, 0e35 0e36 0e21 x135, 0e35 0e36 0e25 502f ..
        # 3e02 5004-5006): the held walk has no bound, so the S stage's
        # dereference follows the chain to its end as pimf.deref does
        # (pimf.DEREF_PLAIN_MAX, OURS bound: a real cycle loops on the
        # held words too).  Injection 'sderef_64' (the old 64)
        if len(refs) > 64 and ('sderef_64' in pimf.INJECTED or len(refs) > pimf.DEREF_PLAIN_MAX):
            raise Unreached('deref: a cycle')
        w = c
    return w, refs


def chain_end_tag(m, w):
    """the tag a chain of REFs from w ends at (a plain read, for the W10
    rules; nothing written)"""
    while isinstance(w, tuple) and w[0] & ~1 == REF:
        w = m.M(w[1])
    return w[0] if isinstance(w, tuple) else -1


def note_suspension(m, var):
    """a guard met an unbound variable (the 3310-row path, 3a33-3a3f;
    u3_goals: R17 'ssp' := [b4] - 1, the stack empty; R18 'sst' := the
    variable; SUSPF set; HELD 176) and goes to the alternative: R04 :=
    R11 as it is (HELD 176: {REFo, alt}).  A second noting before the
    suspend (the held twovar run) is NOT modelled: raised"""
    if m.s.flags.get('SUSPF'):
        if 'second_noting_off' in pimf.INJECTED:
            raise Unreached('%s: a second noting (SUSPF set), not modelled' % m.name)
        # F4 fifth milestone (OBSERVED MODEL-STARTED 200651947: 38d4 38f1
        # 3a35 3a33 3a3c 3a41-3a43; 200695670: .. 3a3c 3a41; f4_arms
        # wait_second_*): 3a3c compares the noted variable R18 with the
        # new one: the same cell: nothing more; another: the old R18
        # pushed on the suspension stack, R17 'ssp' + 1, [R17] := it,
        # R18 := the new one; to the alternative as the first noting
        old = m.R(0x18)
        if old[1] != var[1]:
            ssp = (m.R(0x17)[1] + 1) & M32
            m.setM(ssp, old)
            m.setR(0x17, (INT, ssp))
            m.setR(0x18, var)
        alt = m.R(0x11)
        m.jump(alt[1], alt[0])
        return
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
    if 'xr_otherwise_off' not in pimf.INJECTED:
        m.xr = alt          # (3971 / 3986 'XR <- R11', mekbn)


def fail_alt(m):
    """a guard's fail exit to R11 as it is (HELD 157: less_than)"""
    alt = m.R(0x11)
    m.jump(alt[1], alt[0])


# F4 fifth milestone: the frees that stamp the R19 head (38c1, 38e0, 38ec,
# 3940, 3942, 3962, 39a2: TGIF 3 with EM2 11; 3001, 3025: TGIF 2 EM1 11)
# give it VECT0x, whatever tag R19 held: after a switch row's unstamped
# free (2445, 248c: R19 := the REFo as held) the two differ (segment 2980
# +77).  Before, "R19's own tag" (equal while R19 held VECT0x).
# Injection 'free_stamp_r19' (the old reading).
FREE_STAMP = 0x11


def free_refo(m, ref, tag=None, head_tag=None):
    """the single-reference collection: the cell a REFo pointed at goes on
    R19: the cell := R19's word, R19 := {tag, cell} (tag the REFo's own
    in the switch rows, R19's own in wait's; HELD 347, 163).  head_tag:
    the old head re-stamped as it goes into the cell (collect_value's
    3000 'MDR2 <- {VECT0x, R19}'; F4 twenty-first milestone, OBSERVED
    ipl:boot/0 5230 with R19 a REFo after the cells' refill)"""
    if 'single_ref' in pimf.INJECTED:
        return
    c = ref[1]
    if tag == FREE_STAMP and 'free_stamp_r19' in pimf.INJECTED:
        tag = m.R(0x19)[0]
    h = m.R(0x19)
    m.setM(c, h if head_tag is None or 'cval_head_stamp_off' in pimf.INJECTED else (head_tag, h[1]))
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


def kept(v):
    """a value the single-reference collection leaves in place when it is
    reached through one REFo: its MRB on (a tag under 20, odd) or a COD
    (F4 fourth milestone, OBSERVED on MODEL-STARTED segments: wait's 64
    DIFF rows REFo -> STRGx / VECTnx / COD, switch_on_non_vector 104,
    switch_on_non_atom, wait_vector_N; the held words read the value and
    write nothing)"""
    if 'kept_free' in pimf.INJECTED:
        return False
    return v[0] == COD or v[0] < 0x20 and v[0] & 1


def wait_ref(m, r, refs, v, refx_free=False):
    """the 39xx guards' S stage through one REF (F4 fourth milestone,
    OBSERVED MODEL-STARTED: wait_atom 4525, wait_integer 967 / 3243 /
    3334, wait_vector_N[04] 200689947 / 200717667): A[r] := the value
    (a REFx to an MRB-on value too, nothing freed: wait_vector_N
    200814437, 200930247);
    a REFo to a value with its MRB off: its cell freed onto R19 with
    R19's own tag (as wait's 38c0, HELD 163); MRB on: nothing freed.  A
    REFx (wait_integer only, refx_free): the value as read, its cell
    freed when the value's MRB is off (3334: REFx -> INTo, 39a2 frees
    MAR1: the S stage's MRB test reads the value's MRB, not the REF's).
    Chains of two and other REFx arms raise"""
    if len(refs) != 1 or 'wait_ref_off' in pimf.INJECTED:
        raise Unreached('%s: a chain %s to %s, not run' % (m.name, [fmt(x) for x in refs], fmt(v)))
    ref = refs[0]
    if ref[0] == REFx and not kept(v) and m.name.split('[')[0] in ('wait_integer', 'wait_atom') \
            and 'wait_refx_keep_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (setup.S_CHAIN_MATCH_ODPF4: 3964 3965 /
        # 39a4 39a5): through a REFx the cell is shared: kept.  Injection
        # 'wait_refx_keep_off' (wait_integer's free, wait_atom's raise)
        m.setA(r, v)
        return
    if ref[0] == REFx and not refx_free and not kept(v):
        raise Unreached('%s through a REFx to %s, not run' % (m.name, fmt(v)))
    if v[0] >= 0x20 and v[0] != COD:
        raise Unreached('%s through a REF to %s, not run' % (m.name, fmt(v)))
    m.setA(r, v)
    if not kept(v) and 'wait_ref_keep' not in pimf.INJECTED:
        free_refo(m, ref, FREE_STAMP)


SONL_W10_TAGS = (0x22, 0x23, 0x24, 0x26)     # the 244c row's tags run


@routine('switch_on_non_list')
def switch_on_non_list_3300(m):
    """3300 LISTo (or a REFo to one: A[x] := the list, the REFo's cell
    freed), 3304 LISTx (or a REFx to one: A[x] := it): R02 := the list,
    on; 3310 unbound: noted; 3310 / 3314 anything else: to the label
    (a REF's value left in A[x], u3e fifth step DEREF_REG_STORED).
    HELD 347, 649, 472, 1116, 176, 523, 39, 51"""
    w = m.A(m.x)
    v, refs = sderef(m, w, mhook=True,
                     hooked=(0x0b,) if 'sonl_refx_hookx_off' not in pimf.INJECTED else ())
    if v is not None and v[0] in SONL_W10_TAGS and 'sonl_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: the code / record tags' row 244c 'W10 <-
        # MAR2' .. 248d 'MDR2, W10 <- MAR2' (mekbn rtl; HELD 8 words 3310
        # 3311 2447 244c 24ae 24b0 248d 2496 at ipl:boot/0 146276190): W10
        # := A[x] as it stood before the step (a REFo to a 23: the REFo).
        # No other row writes W10 but 24b3's (the chain of two to a
        # variable, below).  OBSERVED on the held words over 1.0M-1.9M,
        # 13.0M-13.9M, 35.0M-35.9M, about 7600 steps, tags 22, 23, 24
        # only.  INFERENCE, word-scoped.  Injection 'sonl_w10_off'
        m.w10 = w
    if v is None and m.M(refs[-1][1])[0] == 0x0b and not (len(refs) == 1 and refs[0][0] == REFx):
        raise Unreached('switch_on_non_list: %s to a HOOKx, not run' % fmt(w))
    # F4 twenty-seventh milestone (OBSERVED ipl:boot/0 13475181, HELD 14
    # words 3314 3315 2447 2446 24b1 24b8 24b2 3a34 3a33 3a3c-3a40): a REFx
    # to a HOOKx (a hooked variable, shared) is noted as an unbound one
    # (R18 := the REFx, A[x] kept).  Injection 'sonl_refx_hookx_off'
    if v is None:
        if len(refs) > 2 and all(r[0] == REF for r in refs) and m.M(refs[-1][1])[0] == UNDF \
                and 'sonl_chain_unbound_off' not in pimf.INJECTED:
            # (longer, 24b3-24b5 once per REFo: the cells but the last on R19
            # at once, linked through their own REFo; F4 thirty-third
            # milestone, OBSERVED ipl:boot/0 199933393, four REFo, HELD 23
            # words.  Injection 'sonl_chain_unbound_off')
            m.setM(refs[-2][1], m.R(0x19))
            m.setR(0x19, refs[0])
            m.setA(m.x, refs[-1])
            m.w10 = refs[-1]
        elif len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
                and m.M(refs[1][1])[0] == UNDF and 'sonl_chain2_unbound_off' not in pimf.INJECTED:
            # F4 twenty-seventh milestone (OBSERVED ipl:boot/0 13474931, a
            # chain of two REFo to an unbound variable, HELD 21 words 3318
            # 3319 2447 2444 24b1-24b5 24b3-24b7 3a34 3a33 3a3c-3a40): 24b7
            # frees the first REFo's cell onto R19 (R19 := that REFo, its
            # own tag), A[x] := the second REFo, then noted as for one.
            # INFERENCE (one case).  Injection 'sonl_chain2_unbound_off'
            free_refo(m, refs[0])
            m.setA(m.x, refs[1])
            if 'sonl_w10_off' not in pimf.INJECTED:
                # 24b3 'W10 <- MAR2', the second REFo (F4 thirty-third
                # milestone; OBSERVED 13474931 and two more)
                m.w10 = refs[1]
        elif len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REFx \
                and 'sonl_refo_refx_unbound_off' not in pimf.INJECTED:
            # (a REFo to a REFx to the variable: nothing freed, A[x] := the
            # REFx; F4 thirty-third milestone, OBSERVED ipl:boot/0
            # 199350816, HELD 14 words 3314 3315 2447 2446 24b1 24b8 24b2
            # 3a34 ..  Injection 'sonl_refo_refx_unbound_off')
            m.setA(m.x, refs[1])
        note_suspension(m, refs[-1])
        return
    if v[0] & ~1 == LIST:
        # (longer, 3305 once per REFo: 200159131, five; injection
        # 'sonl_chain_n_list_off')
        if len(refs) > 1 and all(r[0] == REF for r in refs) and v[0] == LIST \
                and (len(refs) == 2 or 'sonl_chain_n_list_off' not in pimf.INJECTED) \
                and 'sonl_chain2_list_off' not in pimf.INJECTED:
            # (a LISTo two REFo away: both cells freed at once, as 2445's
            # below; F4 thirty-third milestone, OBSERVED ipl:boot/0
            # 199344697, HELD 3 words 3300 3305 3309.  Injection
            # 'sonl_chain2_list_off' (the old raise))
            m.setA(m.x, v)
            m.setM(refs[-1][1], m.R(0x19))
            m.setR(0x19, refs[0])
        elif len(refs) == 2 and refs[0][0] == REFx and refs[1][0] == REF and v[0] == LIST \
                and 'sonl_refx_refo_off' not in pimf.INJECTED:
            # MC-F4 (2026-12-30; MODEL-STARTED, census 201307747): a REFx then
            # a REFo to a LISTo, HELD 2 words 3304 3301 (the LISTx row): A[x]
            # and R02 := the list with its MRB on, nothing freed (shared).
            # INFERENCE.  Injection 'sonl_refx_refo_off'
            v = (LIST | 1, v[1])
            m.setA(m.x, v)
        elif refs:
            if len(refs) != 1:
                raise Unreached('switch_on_non_list: a chain of %d' % len(refs))
            if refs[0][0] == REFx and v[0] == LIST and 'refx_mrb_off' not in pimf.INJECTED:
                v = refx_value(v)
            m.setA(m.x, v)
            if refs[0][0] == REF and v[0] == LIST:
                free_refo(m, refs[0])
            elif refs[0][0] == REF and 'sonl_refo_listx_off' in pimf.INJECTED:
                raise Unreached('switch_on_non_list: REFo to a LISTx')
            # F4 seventh milestone (f4_arms sonl_refo_listx; HELD 2 words,
            # 3304 3301, as a REFx's): a REFo to a LISTx: A[x] := the LISTx,
            # nothing freed (the list is shared), R02 := it, on
        m.setR(2, v)
        return
    if refs and len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF and v[0] < 0x20 \
            and not kept(v) and 'sonl_chain2_free_off' not in pimf.INJECTED:
        # F4 twenty-fifth milestone (OBSERVED ipl:boot/0 1029509, HELD 6
        # words 3318 3319 2447 2440 2441 2445: a chain of two REFo to an
        # ATOMo): the shared rows' 2445 R19 := MAR2 (A[x] as held, the
        # first REFo) and [MAR1] := the old head, MAR1 the LAST pointer
        # (the second cell): both cells go onto R19 at once, linked through
        # the first cell's REFo, which is left as it stands.  A[x] := the
        # value, to the label.  Injection 'sonl_chain2_free_off' (the old
        # raise)
        m.setA(m.x, v)
        m.setM(refs[1][1], m.R(0x19))
        m.setR(0x19, refs[0])
        m.jump(m.label())
        return
    if refs and len(refs) == 2 and refs[0][0] == REFx and refs[1][0] == REF and v[0] < 0x20 \
            and 'sonl_refx_refo_off' not in pimf.INJECTED:
        # MC-F4 (2026-12-30; MODEL-STARTED): a REFx then a REFo to a
        # non-list, HELD 6 words 3314 3315 2447 2440 2461 241d (an ATOMo,
        # census 200816241) / 8 words .. 2442 2460 24bc 2461 241d (a VECT4o,
        # 201181108): A[x] := the value, an atomic one MRB off, a pointer
        # MRB on, nothing freed, to the label.  INFERENCE.  Injection
        # 'sonl_refx_refo_off'
        m.setA(m.x, (v[0] & ~1, v[1]) if v[0] & ~1 in (INT, ATOM) else (v[0] | 1, v[1]))
        m.jump(m.label())
        return
    if refs:
        if len(refs) != 1:
            raise Unreached('switch_on_non_list: a chain of %d to a non-list' % len(refs))
        # (a REFo the same, nothing freed: F4 thirty-third milestone, OBSERVED
        # ipl:boot/0 199330591, HELD the same 6 words; injection
        # 'sonl_refo_atomx_off')
        # (an INTx the same: 199332130; injection 'sonl_intx_off')
        if (v[0] == ATOM | 1 or v[0] == INT | 1 and 'sonl_intx_off' not in pimf.INJECTED) \
                       and (refs[0][0] == REFx and 'sonl_refx_atomx_off' not in pimf.INJECTED
                                 or refs[0][0] == REF and 'sonl_refo_atomx_off' not in pimf.INJECTED):
            # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 13476460, HELD
            # 6 words 3314 3315 2447 2440 2461 241d): a REFx to an ATOMx
            # (MRB on in its cell): A[x] := the atom MRB off (refx_value,
            # as read_variable's and switch_on_non_atom's), to the label.
            # INFERENCE (one case; a REFx to an INTx NOT run).  Injection
            # 'sonl_refx_atomx_off'
            v = refx_value(v)
            m.setA(m.x, v)
            m.jump(m.label())
            return
        m.setA(m.x, v)
        if refs[0][0] == REF and v[0] < 0x20 and not kept(v) and 'mar2_free_off' not in pimf.INJECTED:
            # F4 fifth milestone: a REFo to an MRB-off non-list: the shared
            # rows' 2441 / 2443 -> 2445 R19 := MAR2 (the REFo as held,
            # setup.S_TAG_MAR2), [MAR1] := the old head: the cell freed
            free_refo(m, refs[0])
    m.jump(m.label())


@routine('switch_on_non_atom')
def switch_on_non_atom_32f6(m):
    """an atom held directly: on (32e2, 1 word); not an atom: to the label
    (HELD 40).  Through one REF (F4 fourth milestone, OBSERVED on
    MODEL-STARTED segments, the S stage's chain rows): unbound: noted
    (2579, 2819: 2447 -> 24b1 -> 3a34-3a40, A[x] kept); a REFo to an
    ATOMo: A[x] := it, the cell freed with the REFo's tag, on (455,
    200731065: 32e2-32e3, R19 := MDR2 = A[x] as held); a REFo to a value
    with its MRB on (VECTnx): A[x] := it, nothing freed, to the label
    (2678, 2918, 5571: 32f6 -> 2447 -> 2442 -> 2460 -> 241d); a REFx to an
    ATOM: A[x] := it MRB off, on (200707084: 32e6, 1 word); a REFx to an
    INT or a VECTnx: A[x] := the value (refx_value), to the label
    (200930236, 200770361).  NOT run: a REFo to a non-atom with its MRB off
    (2441 / 2443 -> 2445 R19 := MAR2, which the s_tag form leaves unset in
    ref/pu: 200774025 R19 := a000001f, 200774087 STALE), chains of two"""
    w = m.A(m.x)
    if w[0] & ~1 not in (ATOM, REF):
        m.jump(m.label())
        return
    if w[0] & ~1 == ATOM:
        if w[0] != ATOM:
            raise Unreached('switch_on_non_atom on %s' % fmt(w))
        return
    if 'sona_ref_off' in pimf.INJECTED:
        raise Unreached('switch_on_non_atom on %s' % fmt(w))
    v, refs = sderef(m, w, mhook=True)
    if len(refs) != 1:
        raise Unreached('switch_on_non_atom: a chain of %d' % len(refs))
    ref = refs[0]
    if v is None:
        note_suspension(m, ref)     # a REFx: as switch_on_non_integer's 24b8 (shared rows)
        return
    if ref[0] == REF:
        if v[0] == ATOM:
            m.setA(m.x, v)
            free_refo(m, ref)
            return
        if v[0] == INT | 1 and 'sona_refo_intx_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 2049 with the
            # node count 1, HELD 6 words 32f6 32f7 2447 2440 2461 241d): an
            # INT with its MRB on is taken MRB off (2440 opd9 <- MDR2),
            # nothing freed.  Injection 'sona_refo_intx_off' (as the vectors)
            m.setA(m.x, (INT, v[1]))
            m.jump(m.label())
            return
        if v[0] < 0x20 and v[0] & 1 and v[0] & ~1 != ATOM:
            m.setA(m.x, v)
            m.jump(m.label())
            return
        if v[0] < 0x20 and not kept(v) and 'mar2_free_off' not in pimf.INJECTED:
            # F4 fifth milestone: a REFo to an MRB-off non-atom: 2441 /
            # 2443 -> 2445 R19 := MAR2 (the REFo as held, setup.S_TAG_MAR2),
            # [MAR1] := the old head; A[x] := the value, to the label
            m.setA(m.x, v)
            free_refo(m, ref)
            m.jump(m.label())
            return
        raise Unreached('switch_on_non_atom: a REFo to %s, not run' % fmt(v))
    if v[0] & ~1 == ATOM:
        m.setA(m.x, refx_value(v))
        return
    if v[0] & ~1 == INT or VECT0 + 2 <= v[0] <= VECT0 + 13 \
            and (v[0] & 1 or 'sona_refx_vecto_off' not in pimf.INJECTED):
        # (an MRB-off vector too: 199505738; injection 'sona_refx_vecto_off')
        m.setA(m.x, refx_value(v))
        m.jump(m.label())
        return
    raise Unreached('switch_on_non_atom: a REFx to %s, not run' % fmt(v))


@routine('switch_on_non_integer')
def switch_on_non_integer_32e0(m):
    """an INT: on (32e0, 1 word, HELD 65); a REFo to an INT: A[x] := it, the
    cell freed (32e0 2 words, HELD 422); anything else bound: to the
    label (32f4, HELD 386).
    F4 fourth milestone (OBSERVED MODEL-STARTED, the distinct sweep; the
    rows past 2447 are switch_on_non_atom's and switch_on_non_list's):
    unbound through one REFo or REFx: noted (66984: 32f0 -> 2447 -> 2444 ->
    24b1 -> 3a34-3a40; 200703116 a REFx: 24b8, R18 := the REFx); through one
    REF to a value with its MRB on (VECTnx, VECTx): A[x] := it, to the
    label, nothing freed (193116565, 193116849, 200715241, 193116429: 2447
    -> 2442 -> 2460 -> 241d).  NOT run: a REFo to an MRB-off non-integer
    (2441 / 2443 -> 2445 R19 := MAR2, unset by the s_tag form: 201195993),
    a second noting, chains of two."""
    w = m.A(m.x)
    if w[0] == REF | 1 and m.M(w[1])[0] & ~1 == 0x0a and 'soni_hooked_refx_off' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 72606, HELD 14
        # words 32f4 32f5 2447 2446 24b1 24b8 24b2 3a34 3a33 3a3c-3a40): a
        # REFx to a hooked variable (HOOKx): noted as an unbound one, R18
        # := the REFx as held, to the alternative.  A REFo to one NOT run.
        # Injection 'soni_hooked_refx_off'
        note_suspension(m, w)
        return
    v, refs = sderef(m, w, mhook=True)
    if v is None:
        if len(refs) == 1 and 'sonx_ref_off' not in pimf.INJECTED:
            note_suspension(m, refs[0])
            return
        raise Unreached('switch_on_non_integer on an unbound variable')
    if refs:
        if len(refs) == 1 and refs[0][0] == REFx and v[0] & ~1 == INT \
                and 'refx_mrb_off' not in pimf.INJECTED:
            m.setA(m.x, refx_value(v))
            return
        if len(refs) == 1 and refs[0][0] == REF and v[0] == INT | 1 \
                and 'soni_refo_intx_off' not in pimf.INJECTED:
            # F4 twenty-third milestone (OBSERVED MODEL-STARTED f4_segments
            # 67565 / 69924, a REFo to an INTx): A[x] := {INTo, n}, on,
            # nothing freed (as wait_integer's).  Injection
            # 'soni_refo_intx_off'
            m.setA(m.x, (INT, v[1]))
            return
        if len(refs) == 1 and refs[0][0] == REFx and v[0] < 0x20 and v[0] & ~1 not in (INT, REF) \
                and not v[0] & 1 and 'soni_refx_ptr_off' not in pimf.INJECTED:
            # F4 twenty-third milestone (OBSERVED MODEL-STARTED f4_segments
            # 942, a REFx to an MRB-off pointer): A[x] := it with its MRB
            # on (shared through the REFx), to the label, nothing freed.
            # Injection 'soni_refx_ptr_off'
            m.setA(m.x, (v[0] | 1, v[1]))
            m.jump(m.label())
            return
        if len(refs) == 1 and v[0] < 0x20 and v[0] & 1 and v[0] & ~1 not in (INT, REF) \
                and 'sonx_ref_off' not in pimf.INJECTED:
            m.setA(m.x, v)
            m.jump(m.label())
            return
        if len(refs) == 1 and refs[0][0] == REF and v[0] != INT and v[0] < 0x20 and not kept(v) \
                and 'mar2_free_off' not in pimf.INJECTED:
            # F4 fifth milestone: a REFo to an MRB-off non-integer: 2445
            # (as switch_on_non_atom's)
            m.setA(m.x, v)
            free_refo(m, refs[0])
            if m.name == 'switch_on_non_integer' and 'xr_soni_off' not in pimf.INJECTED:
                # 32f8 32f9 'XR <- R04 + the displacement' (mekbn), read at
                # 199462591 by wait_value 3547: {COD, label - 1}.  INFERENCE.
                # Injection 'xr_soni_off'
                m.xr = (pimf.COD, (m.label() - 1) & M32)
            m.jump(m.label())
            return
        if len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF and v[0] == INT \
                and 'soni_chain2_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 199279771, HELD
            # 32e0 32e1): two REFo to an INTo: the last cell := R19's word,
            # R19 := A[x]'s REFo as held, so both cells go on the list (the
            # first one's REFo is the link).  Injection 'soni_chain2_off'
            m.setA(m.x, v)
            m.setM(refs[1][1], m.R(0x19))
            m.setR(0x19, refs[0])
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
    # (a REFx to a HOOKx the same: F4 twenty-eighth milestone, OBSERVED
    # ipl:boot/0 13483373, HELD the same 10 words 38d4 38f5 3a30 3a32 3a33
    # 3a3c-3a40; injection 'wait_refx_hookx_off')
    if w[0] == REFx and (m.M(w[1])[0] == HOOK or m.M(w[1])[0] == HOOK | 1
                         and 'wait_refx_hookx_off' not in pimf.INJECTED) \
            and 'wait_hooked_off' not in pimf.INJECTED:
        # F4 fourth milestone (OBSERVED MODEL-STARTED: 200653757 and 10
        # more, a REFx to {HOOKo, goal}: 38d4 -> 38f5 -> 3a30-3a40): a
        # variable some goal already waits on is unbound here: noted
        note_suspension(m, w)
        return
    if w[0] == REF and m.M(w[1])[0] == HOOK | 1 and 'wait_refo_hookx_off' not in pimf.INJECTED:
        # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 14386325, a REFo
        # to a HOOKx, HELD the same 10 words 38d4 38f5 3a30 3a32 3a33
        # 3a3c-3a40, A[x] written {REFx, cell}): the REF made MRB on (the
        # variable is shared), then noted as the REFx arm above.
        # INFERENCE (one case).  Injection 'wait_refo_hookx_off'
        w = (REFx, w[1])
        m.setA(m.x, w)
        note_suspension(m, w)
        return
    v, refs = sderef(m, w, mhook=True, hooked=() if w[0] != REFx or 'wait_refx_chain2_hook_off' in pimf.INJECTED
                     or 'wait_hooked_off' in pimf.INJECTED
                     else (0x0a, 0x0b))     # (199886009: two REFx to a HOOKx; injection 'wait_refx_chain2_hook_off')
    if v is None:
        if 'wait_unbound_off' in pimf.INJECTED:
            raise Unreached('wait on an unbound variable')
        # F4 second milestone (ipl:boot/0 instruction 19, HELD 38d0 38fe
        # 38ff 38f0 -> 3a33-3a40): noted, to the alternative, as wait_atom
        if len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
                and 'wait_chain2_off' not in pimf.INJECTED:
            # F4 nineteenth milestone (OBSERVED, ipl:boot/0 4674, HELD 9
            # words 38d8 38f0 3a35 3a33 3a3c-3a40): a chain of two REFo:
            # A[x] := the last REF (the S stage's dereference), nothing
            # freed, then noted.  Injection 'wait_chain2_off'
            m.setA(m.x, refs[-1])
        elif len(refs) == 2 and refs[0][0] == REFx and 'wait_refx_chain2_off' not in pimf.INJECTED:
            # (the first a REFx: A[x] := {REFx, the variable}; F4 thirty-third
            # milestone, OBSERVED ipl:boot/0 199295020, HELD 9 words 38d4 38f1
            # 3a35 3a33 3a3c-3a40.  Injection 'wait_refx_chain2_off')
            m.setA(m.x, (REFx, refs[-1][1]))
        note_suspension(m, refs[-1])
        return
    if refs:
        if len(refs) == 1 and refs[0][0] == REFx and v[0] == pimf.COD and 'wait_refx_code_off' not in pimf.INJECTED:
            # (a code word through a REFx: as it stands; F4 thirty-third
            # milestone, OBSERVED ipl:boot/0 199319266, HELD 38d4 38fd.
            # Injection 'wait_refx_code_off')
            m.setA(m.x, v)
            return
        if len(refs) == 1 and refs[0][0] == REFx and v[0] & ~1 in (INT, ATOM, STRG) \
                and 'refx_mrb_off' not in pimf.INJECTED:
            m.setA(m.x, refx_value(v))      # other tags through a REFx NOT run
            return
        if len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF and v[0] == STRG \
                and 'wait_chain2_strg_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 191743676, HELD
            # 2 words 38d8 38ec): a chain of two REFo to an MRB-off string:
            # A[x] := the string; 38ec writes R19's word into the last
            # reference's cell and points R19 at the first one's, which
            # still holds {REFo, the last}: both cells freed by one write.
            # Other values at the end NOT run.  INFERENCE (one case).
            # Injection 'wait_chain2_strg_off' (the old raise)
            m.setA(m.x, v)
            m.setM(refs[1][1], m.R(0x19))
            m.setR(0x19, (FREE_STAMP, refs[0][1]))
            return
        if len(refs) != 1 or refs[0][0] != REF:
            raise Unreached('wait: chain %s to %s' % (refs, fmt(v)))
        m.setA(m.x, v)
        # (an ATOMx the same: F4 twenty-eighth milestone, OBSERVED
        # ipl:boot/0 14435004, HELD 2 words 38d4 38e1, A[x] := {ATOMo, ..};
        # injection 'wait_ref_atomx_off')
        if (v[0] == INT | 1 or v[0] == ATOM | 1 and 'wait_ref_atomx_off' not in pimf.INJECTED) \
                and 'wait_ref_intx_off' not in pimf.INJECTED:
            # F4 nineteenth milestone (ipl:boot/0 4594, HELD 1 word 38c4): a
            # REFo to an MRB-on INT (a variable get_integer bound at 4587,
            # before any reply): A[x] := the value with its MRB off, as
            # through a REFx (refx_value), the cell kept.  ATOMx NOT run.
            # Injection 'wait_ref_intx_off'
            m.setA(m.x, refx_value(v))
            return
        if kept(v) and 'wait_ref_keep' not in pimf.INJECTED:
            # F4 fourth milestone (the DIFF rows, 64 of the distinct sweep,
            # OBSERVED MODEL-STARTED: REFo -> STRGx / VECTnx / COD): the
            # value read, nothing freed
            return
        if v[0] in (ATOM, STRG) and 'mar2_free_off' in pimf.INJECTED:
            raise Unreached('wait: a REFo to %s (R19 := MAR2), not run' % fmt(v))
        # F4 fifth milestone: an ATOMo or a STRGo through a REFo too (2980:
        # 38d8 -> 38ec R19 := {R19's tag, MAR2}, [MAR1] := the old R19),
        # with MAR2 the operand as held (setup.S_TAG_MAR2, INFERENCE;
        # before it ref/pu's MAR2 was the previous instruction's: 12 DIFF
        # rows R19 := a000001f)
        free_refo(m, refs[0], FREE_STAMP)
    elif v[0] in (INT | 1, ATOM | 1) and 'wait_intx_off' not in pimf.INJECTED:
        # (an INTx held directly: its MRB off, 38c4 as through a REFo: F4
        # thirty-third milestone, OBSERVED ipl:boot/0 200233472; an ATOMx the
        # same, INFERENCE.  Injection 'wait_intx_off')
        m.setA(m.x, refx_value(v))


@routine('wait_integer')
def wait_integer_39a0(m):
    """A[x] = {INT, c16}: on; otherwise the fail exit (HELD 44, 47).
    Through one REF (F4 fourth milestone, OBSERVED MODEL-STARTED, wait_ref):
    A[x] := the INT (967, 3243, 3334), then the same test; unbound: noted
    (3582: 39b0 -> 3950 -> 3a38-3a40).  A negative constant against a
    value equal to neither its 16-bit nor its sign-extended form: the
    fail exit (5243: ffff against 068e); equal to one of them NOT run"""
    w = m.A(m.x)
    # (a REFx the same: F4 twenty-first milestone, OBSERVED ipl:boot/0
    # 66755, HELD 12 words 39b4 39b5 3955 3a2c 3a30 3a32 3a33 3a3c-3a40;
    # injection 'wint_hooked_refx_off')
    if (w[0] == REF or w[0] == REFx and 'wint_hooked_refx_off' not in pimf.INJECTED) \
            and m.M(w[1])[0] & ~1 == HOOK and 'wint_hooked_off' not in pimf.INJECTED:
        # F4 nineteenth milestone (ipl:boot/0 4584, HELD 12 words 39b0-39b2
        # 3954 3a38 3a3a 3a33 3a3c-3a40): a REFo to a variable a goal
        # already waits on ({HOOKo, goal}; which goal hooked it was not
        # traced): noted, R18 :=
        # the REFo as held, to the alternative (wait's 38d4 -> 38f5 arm on a
        # REFo).  Injection 'wint_hooked_off'
        note_suspension(m, w)
        return
    v, refs = sderef(m, w, mhook=True)
    if v is None:
        if len(refs) == 2 and refs[0][0] == REFx and 'wint_refx_chain2_off' not in pimf.INJECTED:
            # (as wait's wait_refx_chain2: A[x] := {REFx, the variable};
            # 199330053, HELD 12 words 39b4 39b5 3951 3a2c ..; injection
            # 'wint_refx_chain2_off')
            m.setA(m.x, (REFx, refs[-1][1]))
            refs = refs[1:]
        if len(refs) != 1 or 'wait_ref_off' in pimf.INJECTED:
            raise Unreached('wait_integer on an unbound variable through %d' % len(refs))
        note_suspension(m, refs[-1])
        return
    if len(refs) == 1 and (refs[0][0] == REFx or refs[0][0] == REF
                           and 'wint_refo_intx_off' not in pimf.INJECTED) and v[0] == INT | 1 \
            and 'wint_refx_intx_off' not in pimf.INJECTED:
        # (a REFo the same, nothing freed: F4 twenty-third milestone,
        # OBSERVED MODEL-STARTED f4_segments 942 at +25, a REFo to an INTx;
        # injection 'wint_refo_intx_off')
        # F4 twenty-first milestone (ipl:boot/0 5229, HELD 39a0 row 1 39a4 /
        # 39a5: setup S_MATCH_MRB_ODPF4, INFERENCE): a REFx to an INTx: A[x]
        # := {INTo, n} (the MRB dropped), nothing freed, then the same
        # test.  Injection 'wint_refx_intx_off' (wait_ref's INTx: the fail)
        v = (INT, v[1])
        m.setA(m.x, v)
    elif refs:
        wait_ref(m, m.x, refs, v, refx_free=True)
        if LIST <= v[0] < 0x20 and v[0] & ~1 not in (REF, UNDF) and 'wint_ref_pointer_plus1' not in pimf.INJECTED:
            # (a pointer through a REF: the rows 39b4 / 39b8 end with R04 :=
            # R11 as it is; F4 thirty-third milestone, OBSERVED ipl:boot/0
            # 199397208, 199411260.  Injection 'wint_ref_pointer_plus1')
            fail_alt(m)
            return
    elif v[0] & 1 and LIST <= v[0] < 0x20 and 'wint_direct_mrb_plus1' not in pimf.INJECTED:
        # (a pointer held directly with its MRB on: the same row 39b4;
        # 199411270.  Injection 'wint_direct_mrb_plus1')
        fail_alt(m)
        return
    if m.c16 & 0x8000 and v == (INT, sx16(m.c16) & M32) and 'wint_neg_equal_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 191745414, HELD 3
        # words 39a0 39a1 3985): the constant -1 against ffffffff: equal,
        # the 16-bit constant sign-extended.  Injection 'wint_neg_equal_off'
        return
    if m.c16 & 0x8000:
        if v[0] == INT and v[1] in (m.c16, sx16(m.c16) & M32) or 'wait_int_neg_off' in pimf.INJECTED:
            raise Unreached('wait_integer: a negative constant')
        fail_alt_plus1(m)
        return
    if v != (INT, m.c16):
        fail_alt_plus1(m)
    elif not refs and 'xr_carry_wint_off' not in pimf.INJECTED:
        # F4 twenty-eighth milestone (decision 34's shadow carried; read at
        # ipl:boot/0 13478076): an INT held directly and equal, HELD 39a0
        # 39a1 3985, none of which writes XR: XR as the previous
        # instruction left it.  INFERENCE (mekbn).  Injection
        # 'xr_carry_wint_off'
        m.xr = m.xr_prev


@routine('wait_nil')
def wait_nil_3980(m):
    w = m.A(m.x)
    # F4 seventeenth milestone (ipl:boot/0 3073, HELD the same 9 words): the
    # unbound cell {UNDF, itself} (the merger's new output variable, 3d04)
    # as well as {UNDF, 0}; injection 'wait_nil_undf_self_off' ((UNDF, 0)
    # only, the sixteenth's test)
    if w[0] == REF and (m.M(w[1]) == (UNDF, 0) or m.M(w[1])[0] == UNDF
                        and 'wait_nil_undf_self_off' not in pimf.INJECTED) \
            and 'wait_nil_unbound_off' not in pimf.INJECTED:
        # F4 sixteenth milestone (OBSERVED, ipl:boot/0 past 202, HELD 9
        # words 3990-3992 3950 3a38 3a3a 3a33 3a3c 3a41, SUSPF already set
        # on the same variable): one REFo to an unbound variable: noted, to
        # the alternative, as wait_atom's unbound arm.  A REFx, a hooked
        # variable, longer chains NOT run.  Injection 'wait_nil_unbound_off'
        note_suspension(m, w)
        return
    if w[0] == REF and m.M(w[1]) == NIL and 'wait_nil_refo_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 62842, HELD 2
        # words 3980 3981): a REFo to nil: A[x] := nil, the REFo's cell onto
        # R19 (the cell := R19's word, R19 := {VECT0x, cell}).  Injection
        # 'wait_nil_refo_off'
        m.setA(m.x, NIL)
        free_refo(m, w, pimf.VECT0x)
        return
    if w[0] == REF and m.M(w[1])[0] == pimf.LIST and 'wait_nil_refo_fail_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 65821, HELD 3
        # words 3998 3999 3942): a REFo to a list: A[x] := the list, the
        # REFo's cell onto R19 (FREE_STAMP, 3942), the guard fails to the
        # alternative, R04 := R11 as it is (3999; fail_alt).  Injection
        # 'wait_nil_refo_fail_off'
        m.setA(m.x, m.M(w[1]))
        free_refo(m, w, FREE_STAMP)
        fail_alt(m)
        return
    if w[0] == pimf.LIST and 'wait_nil_list_fail_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 66650, HELD 3
        # words 3990 3991 398b): a list held directly fails to the
        # alternative, R04 := R11 + 1.  Injection 'wait_nil_list_fail_off'
        fail_alt_plus1(m)
        return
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
    refs_ = w[0] & ~1 == REF
    if w[0] == REFx and m.M(w[1])[0] & ~1 == HOOK and 'watom_hooked_off' not in pimf.INJECTED:
        # F4 fifth milestone (OBSERVED MODEL-STARTED: 200655614, 3974 3975
        # 3955 3a2c-3a40): a REFx to a variable goals already wait on:
        # noted (R18 := the REFx), as wait's 38d4 -> 38f5 arm
        note_suspension(m, w)
        return
    if w[0] & ~1 == REF:
        v, refs = sderef(m, w, mhook=True)
        if v is None:
            if len(refs) > 1 and 'watom_chain_note_off' not in pimf.INJECTED:
                # (A[x] := the last REF, 24b1's twin 3a38: 199590912;
                # injection 'watom_chain_note_off')
                m.setA(reg, refs[-1])
            note_suspension(m, refs[-1])
            return
        # F4 fourth milestone (4525, OBSERVED MODEL-STARTED: 3960-3962,
        # R19 := {11, cell}): wait_ref; the fail arm through a REF NOT run
        wait_ref(m, reg, refs, v)
        # (another ATOMo the same: 199329987, HELD 3960-3963 3967; injection
        # 'watom_refo_atom_off')
        if refs[0][0] == REF and v[0] == ATOM and v[1] != m.c24 and 'watom_refo_atom_off' not in pimf.INJECTED:
            fail_alt_plus1(m)
            return
        # (a vector, the row 3948, the same as the list's 3942: 199341711;
        # injection 'watom_refo_vect_off')
        if refs[0][0] == REF and (v[0] == pimf.LIST and 'watom_refo_list_off' not in pimf.INJECTED
                                  or 0x10 <= v[0] < 0x20 and not v[0] & 1
                                  and 'watom_refo_vect_off' not in pimf.INJECTED):
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 199283692, HELD
            # 3978 3979 3942): a REFo to a list: the alternative, R04 := R11
            # as it is, as wait_nil's.  Injection 'watom_refo_list_off'
            fail_alt(m)
            return
        if v[0] & 1 and pimf.LIST <= v[0] < 0x20 and 'watom_ref_mrb_off' not in pimf.INJECTED:
            # (an MRB-on pointer through a REF: 199590547, HELD 3974 3975
            # 3945 3905 3907-3909; injection 'watom_ref_mrb_off')
            fail_alt(m)
            return
        if refs[0][0] == REFx and (v[0] == ATOM | 1 or v[0] == ATOM and 'watom_refx_atomo_fail_off' not in pimf.INJECTED) \
                and v[1] != m.c24 and 'watom_refx_fail_off' not in pimf.INJECTED:
            # (an ATOMo the same: MC-F4 2026-12-30, MODEL-STARTED census
            # 201239832, HELD 3964-3967.  INFERENCE.  Injection
            # 'watom_refx_atomo_fail_off')
            # (another ATOMx through a REFx: A[x] := the atom, MRB off, the
            # fail exit R11 + 1; F4 thirty-third milestone, OBSERVED
            # ipl:boot/0 199879941, 199882100, HELD 3964-3967.  Injection
            # 'watom_refx_fail_off')
            m.setA(reg, (ATOM, v[1]))
            fail_alt_plus1(m)
            return
        if v[0] == pimf.COD and 'watom_ref_code_off' not in pimf.INJECTED:
            # (a code word through a REFo: A[x] := it, its cell kept, the
            # alternative; 200190716, HELD 3978 3979 395c.  Injection
            # 'watom_ref_code_off')
            fail_alt(m)
            return
        if (refs[0][0] == REFx or refs[0][0] == REF and 'watom_refo_atomx_off' not in pimf.INJECTED) \
                and v == (ATOM | 1, m.c24) and 'watom_refx_atomx_off' not in pimf.INJECTED:
            # (a REFo the same: MC-F4 2026-12-30, MODEL-STARTED census
            # 200864083, HELD 3964 3965, A[x] := the atom MRB off, the cell
            # kept.  INFERENCE.  Injection 'watom_refo_atomx_off')
            # (the atom itself, ATOMx through a REFx: A[x] := it, MRB off, on;
            # 200156840, HELD 3964 3965.  Injection 'watom_refx_atomx_off')
            v = (ATOM, v[1])
            m.setA(reg, v)
        w = v
    if (w[0] == ATOM and w[1] != m.c24
            # (an INTo the same, 3970 3971 3973: 199943895; 'watom_int_fail_off')
            or w[0] == INT and 'watom_int_fail_off' not in pimf.INJECTED) and not refs_ and 'watom_fail_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199274025, another
        # ATOMo held directly, HELD 3960 3961 3985-3987): the fail exit
        # R11 + 1.  Injection 'watom_fail_off'
        fail_alt_plus1(m)
        return
    if (w[0] == pimf.LIST or VECT0 <= w[0] <= VECT and not w[0] & 1
            and 'watom_vect_fail_off' not in pimf.INJECTED) and not refs_ \
            and 'watom_list_fail_off' not in pimf.INJECTED:
        # (a LISTo held directly: F4 thirty-third milestone, OBSERVED
        # ipl:boot/0 199294950; injection 'watom_list_fail_off')
        # (a vector: 199415932, HELD 3970 3971 3973; 'watom_vect_fail_off')
        fail_alt_plus1(m)
        return
    if w[0] & 1 and pimf.LIST <= w[0] < 0x20 and not refs_ \
            and 'watom_direct_mrb_off' not in pimf.INJECTED:
        # (a pointer held directly with its MRB on, as wait_integer's: F4
        # thirty-third milestone, OBSERVED ipl:boot/0 199501798.  Injection
        # 'watom_direct_mrb_off')
        fail_alt(m)
        return
    if w != (ATOM, m.c24):
        raise Unreached('wait_atom: fail arm not run (%s)' % fmt(w))


# less_than, not_less_than: arith.py (F3 family (A))


@routine('string')
def string_3ad7(m):
    """A[y] := the length, A[z] := the element size, from the descriptor
    {CDESC, ..} (as pimm.Machine.string_length; HELD 43)"""
    w = m.A(m.x)
    if (w[0] == INT and 'string_fail_int_off' not in pimf.INJECTED
            # F4 twenty-third milestone (OBSERVED ipl:boot/0 555626, HELD the
            # same 4 words): an ATOMo held directly, the same arm.
            # Injection 'string_fail_atom_off'
            or w[0] == pimf.ATOM and 'string_fail_atom_off' not in pimf.INJECTED
            # F4 thirty-first milestone (OBSERVED ipl:boot/0 46034215, HELD
            # the same 4 words): a FLT {30, bf800000} held directly, the
            # same arm.  Injection 'string_fail_flt_off'
            or w[0] == FLT and 'string_fail_flt_off' not in pimf.INJECTED
            # (a LISTx: F4 thirty-third milestone, OBSERVED ipl:boot/0
            # 199294645; injection 'string_fail_listx_off')
            or w[0] == pimf.LIST | 1 and 'string_fail_listx_off' not in pimf.INJECTED
            # (a LISTo: 199302534; injection 'string_fail_list_off')
            or w[0] == pimf.LIST and 'string_fail_list_off' not in pimf.INJECTED
            # (a vector: 199344150, 199344158, VECT5o; injection
            # 'string_fail_vect_off')
            or VECT0 <= w[0] <= VECT | 1 and 'string_fail_vect_off' not in pimf.INJECTED):
        # F4 seventeenth milestone (ipl:boot/0 3383, HELD 4 words 3ad7-3ada:
        # 3ad7's CNDF d tag test not STRG, no branch to 3ae1; 3ad9 XR :=
        # R11, 3ada R04 := XR + 1, end): an INTo held directly is not a
        # string: the guard fails to the alternative.  Other tags, a REF
        # operand NOT run.  Injection 'string_fail_int_off' (raised again)
        fail_alt_plus1(m)
        return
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


def else_label(m):
    """switch_on_constant's else label: the first pair's second cell's
    high half, from that cell + 2 (2481 -> 2496; F4 fourth milestone,
    OBSERVED MODEL-STARTED: 2700, 3053, 70114, 21088, the cells read)"""
    q = m.M(m.pc + 2)
    return (m.pc + 2 + sx16(q[1] >> 16) + 2) & M32


@routine('switch_on_constant')
def switch_on_constant_2425(m):
    """a table of z pairs {constant, {INT, fail << 16 | off}} after the
    instruction; A[x] (an INT or ATOM held directly) found: R04 := the
    pair's second cell + off + 2; R03 := lc, the count left (z - 2 - i,
    0 at the last; 2420-246e, HELD 351, 356, 942).
    F4 fourth milestone (OBSERVED MODEL-STARTED, the distinct sweep):
      not found: R03 := {INT, 0}, to the else label (21088, 193106324,
        201226145: 246b-2470 -> 2481 -> 2496);
      a VECTnx held directly: to the else label (201225693, 2422 -> 24bc);
      a REF, under setup's x_tdar form with the dereference
        (X_TDAR_DEREF, INFERENCE: without it the held words took the
        else label on every REF and 50 segments reached suspend with
        nothing noted): one hop to an unbound variable: noted (R18 := the
        REF); a REFx to an atomic value: A[x] := it MRB off, then the
        table (pimm.py's g_word); a REFo to an atomic value: its cell is
        freed with R19 := MAR2, not set up (the open MAR2 item): NOT run.
    Other tags (an MRB-on constant held directly, a VECTno, a REF to a
    structure, a chain) NOT run."""
    w = m.A(m.x)
    # F4 thirty-second milestone (OBSERVED ipl:boot/0 133417615: the
    # run-out's send wrote (10 : 2e) := {INT, 1}, the W10 switch_on_constant
    # left at 133417610): the entry word 2425 'YR <- W01; W10 <- MAR2'
    # (mekbn rtl), MAR2 the S stage's A[x] (X_TDAR_MAR2), so W10 := A[x] as
    # it stood before the step, as the thirty-first milestone's scratch
    # check found on about 244k switch_on_constant steps (f4.md, thirty-
    # first, section 2).  INFERENCE, word-scoped.  Injection 'soc_w10_off'
    if 'soc_w10_off' not in pimf.INJECTED:
        m.w10 = w
    if w[0] & ~1 == REF and 'soc_no_deref' not in pimf.INJECTED:
        v = m.M(w[1])
        if v[0] == UNDF:
            note_suspension(m, w)
            return
        if w[0] == REFx and v[0] in (INT, ATOM) \
                or w[0] == REFx and v[0] in (INT | 1, ATOM | 1) \
                and 'soc_refx_mrb_off' not in pimf.INJECTED \
                or w[0] == REF and v[0] in (INT | 1, ATOM | 1) \
                and 'soc_refo_mrb_off' not in pimf.INJECTED:
            # (a REFx to an MRB-on one the same: F4 thirty-third milestone,
            # OBSERVED ipl:boot/0 199290636, HELD 12 words; injection
            # 'soc_refx_mrb_off')
            # (a REFo to an MRB-on atomic value the same, nothing freed:
            # F4 twenty-first milestone, OBSERVED ipl:boot/0 21278, HELD 14
            # words 2425 2420 2421 246b-2470 2481-2483 248b; injection
            # 'soc_refo_mrb_off')
            w = refx_value(v)
            m.setA(m.x, w)
        elif w[0] == REF and v[0] in (INT, ATOM) and 'soc_refo_off' not in pimf.INJECTED:
            # F4 fifth milestone (OBSERVED MODEL-STARTED: 2980 +74, 2425 ->
            # 2420 .. 2470 -> 2481 -> 248b -> 248c): A[x] := the value, the
            # table searched; the REFo's cell freed, R19 := the REFo as held
            # (2470 MAR2 := W10, X_TDAR_MAR2; 248b's cancel keeps MDR2)
            ref, w = w, v
            m.setA(m.x, w)
            free_refo(m, ref)
        elif w[0] == REF and v[0] == REF and m.M(v[1])[0] in (INT, ATOM) \
                and 'soc_chain2_off' not in pimf.INJECTED:
            # (two REFo to an MRB-off atomic value: both cells on R19, the
            # first one's REFo the link, as switch_on_non_integer's: F4
            # thirty-third milestone, OBSERVED ipl:boot/0 199591286, HELD 18
            # words .. 2484 2485 2488 248a 2489.  Injection 'soc_chain2_off')
            ref, c, w = w, v[1], m.M(v[1])
            m.setA(m.x, w)
            m.setM(c, m.R(0x19))
            m.setR(0x19, ref)
        else:
            raise Unreached('switch_on_constant through %s to %s, not run' % (fmt(w), fmt(v)))
    if w[0] & ~1 not in (INT, ATOM):
        if 'soc_else_off' not in pimf.INJECTED and (
                w[0] & ~1 == REF or VECT0 + 2 <= w[0] <= VECT0 + 13
                # (MRB off too: 199462661, a VECT2o; injection 'soc_vecto_off')
                and (w[0] & 1 or 'soc_vecto_off' not in pimf.INJECTED)):
            m.jump(else_label(m))
            return
        raise Unreached('switch_on_constant on %s' % fmt(w))
    n = m.z
    for i in range(n):
        p = m.pc + 1 + 2 * i
        if m.M(p) == w:
            q = m.M(p + 1)
            m.setR(3, (INT, max(n - 2 - i, 0)))
            m.jump(p + 1 + sx16(q[1]) + 2)
            return
    if w[0] & 1 or 'soc_else_off' in pimf.INJECTED:
        raise Unreached('switch_on_constant: no match (the fail arm not run)')
    m.setR(3, (INT, 0))
    m.jump(else_label(m))


def switch_on_non_vector_2401(m):
    """two cells: a vector VECTn: A[y] := n, R02 := it, on to pc + 2;
    anything else held directly: to pc + 2 + the second cell; a REF to an
    unbound variable: noted
    (HELD 350, 413, 442, 1152).
    F4 fourth milestone (OBSERVED MODEL-STARTED, the distinct sweep):
      {} (VECT0o) held directly or through a REF: A[y] := {INT, 0}, R02
        kept, on (200816845, 201290280: 2406-2407 -> 241b -> 2497 ->
        2496); through a REFo: A[x] := it and the cell freed with the
        REFo's tag (3130, 201060901, 200666640: 2497-24a2); through a
        REFx: A[x] := it as read, nothing freed (193112984);
      a short vector through a REFo with its MRB on: A[x] := it, nothing
        freed (the DIFF rows 104, 111: the held words keep the cell);
        through a REFx: A[x] and R02 := it MRB on (refx_value), nothing
        freed (1053, 200719751 VECT4o -> VECT4x, 200731079, 201324844:
        2408-2415 -> 2407 -> 241b -> 2497 -> 2496);
      a long vector (VECTo / VECTx, {VDESC, body} at its address) held
        directly or through a REFo: A[x] := it (nothing freed), R02 :=
        {its tag, body}, A[y] := its cell 1 (1282, 523251, 513839,
        829339, 201087205: 2414 -> 2463 -> 0b43-0b65 -> 2464-2469; cell 1
        vs cell 2, both n, NOT discriminated, as wait_vector's)."""
    w = m.A(m.x)
    direct = w[0] & ~1 != REF
    if w[0] & ~1 == REF:
        # F3 (C) continued (setup.X_TDAR_DEREF): the S stage's dereference;
        # unbound: 241a -> 24b1 A[x] := the last pointer, 3a34-3a40 noted
        # (HELD 1152); a REF to a bound word is not run
        # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 13480291, HELD 12
        # words 2401 241a 24b1 24b8 24b2 3a34 3a33 3a3c-3a40): a REFx to a
        # HOOKx (a hooked variable, shared) is noted as an unbound one, as
        # switch_on_non_list's (sonl_refx_hookx).  INFERENCE (one case: one
        # REFx).  Injection 'sonv_refx_hookx_off'
        if w[0] == REF and m.M(w[1])[0] == HOOK | 1 and 'sonv_refo_hookx_off' not in pimf.INJECTED:
            # (a REFo to a HOOKx: the same 12 words, A[x] := {REFx, cell},
            # as wait's; OBSERVED ipl:boot/0 15140930; injection
            # 'sonv_refo_hookx_off')
            w = (REF | 1, w[1])
            m.setA(m.x, w)
        hk = (0x0b,) if w[0] == REF | 1 and 'sonv_refx_hookx_off' not in pimf.INJECTED else ()
        v, refs = sderef(m, w, hooked=hk)
        if v is None and hk and len(refs) != 1:
            raise Unreached('switch_on_non_vector: %s, a chain to a HOOKx, not run' % fmt(w))
        if v is None and 'sonv_ref_label' in pimf.INJECTED:
            m.jump(m.pc + 2 + sx16(m.M(m.pc + 1)[1]))   # injection: pimm.py's branch, no noting
            return
        if v is None:
            m.setA(m.x, refs[-1])
            note_suspension(m, refs[-1])
            return
        if len(refs) != 1 or 'sonv_bound_ref_off' in pimf.INJECTED:
            raise Unreached('switch_on_non_vector through a REF to %s, not run' % fmt(v))
        ref = refs[0]
        short = VECT0 + 2 <= v[0] <= VECT0 + 13
        if ref[0] == REF and (short or v[0] == VECT0) and not (v[0] & 1 and 'sonv_ref_keep_off'
                                                                not in pimf.INJECTED):
            # F4 second milestone (boot0 instruction 110): a single REFo to a
            # short vector: 2497-24a2 free the REFo's cell onto R19 (R19 :=
            # {REFo, cell}, the cell := the old head; pu.CANCEL_KEEP_MDR2_WORDS
            # 24a1, INFERENCE) and A[x] := the vector, then the vector arm (HELD)
            free_refo(m, refs[0])
            m.setA(m.x, v)
        elif ref[0] == REF and (short or v[0] in (VECT, VECT | 1)):
            m.setA(m.x, v)
        elif ref[0] == REF and v[0] in (INT, ATOM) and 'sonv_refo_atomic_off' not in pimf.INJECTED:
            # F4 twenty-second milestone (OBSERVED ipl:boot/0 69736, HELD 10
            # words 2401 2402 24b9-24bb 2481-2483 248b 248c): a REFo to an
            # MRB-off atomic value: A[x] := it, the cell freed (R19 :=
            # {REFo, cell}, the cell := the old head as it stands), then the
            # non-vector's label.  Injection 'sonv_refo_atomic_off'
            free_refo(m, ref)
            m.setA(m.x, v)
        elif ref[0] == REFx and v[0] == VECT0:
            m.setA(m.x, v)
        elif ref[0] == REFx and short:
            v = refx_value(v)
            m.setA(m.x, v)
        else:
            raise Unreached('switch_on_non_vector through %s to %s, not run' % (fmt(ref), fmt(v)))
        w = v
    if VECT0 + 2 <= w[0] <= VECT0 + 13:
        if direct and 'xr_sonv_off' not in pimf.INJECTED:
            # F4 twenty-eighth milestone (decision 34's shadow; read at
            # ipl:boot/0 13478076, wait_value 3547): a short vector held
            # directly, HELD 2401 'XR <- W04' (R04 = {COD, pc + 1}, the A
            # stage) and no later XR write on 240c 240d 2407 241b 2497
            # 2496: XR := {COD, pc + 1}.  INFERENCE (mekbn), compared at
            # every boundary of this arm.  Injection 'xr_sonv_off'
            m.xr = (pimf.COD, (m.pc + 1) & pimf.M32)
        m.setA(m.y, (INT, (w[0] - VECT0) >> 1))
        m.setR(2, w)
        m.jump(m.pc + 2)
        return
    if w[0] == VECT0 and 'sonv_vect0_off' not in pimf.INJECTED:
        m.setA(m.y, (INT, 0))
        m.jump(m.pc + 2)
        return
    if w[0] in (VECT, VECT | 1) and 'sonv_long_off' not in pimf.INJECTED:
        h = m.M(w[1])
        if h[0] & ~1 == VECT and 'sonv_reroot_off' not in pimf.INJECTED:
            reroot(m, w[1])
            # (the header changed: A[x] and R02 MRB on, 0b45)
            w, h = (VECT | 1, w[1]), m.M(w[1])
            m.setA(m.x, w)
        if h[0] != VDESC:
            raise Unreached('switch_on_non_vector: a long vector\'s header %s' % fmt(h))
        m.setR(2, (w[0], h[1]))
        m.setA(m.y, (INT, m.M(w[1] + 1)[1]))
        m.jump(m.pc + 2)
        return
    if w[0] in (VECT0, VECT0 | 1, VECT, VECT | 1):
        raise Unreached('switch_on_non_vector on %s' % fmt(w))
    m.jump(m.pc + 2 + sx16(m.M(m.pc + 1)[1]))


def reroot(m, top):
    """0b43-0b56 (F4 thirty-third milestone, OBSERVED ipl:boot/0 199510739, a
    chain of nine differences, HELD 108 words): the long vector whose header
    top is a difference made the one that holds the body: from the header
    {VDESC, ..} back up, each difference (index, element) is exchanged with
    the body's element and the pointers turned round ({VECTx, the header
    above}), and top := {VDESC, body}, n, n.  R03 := {VECTx, the old
    header}.  Injection 'sonv_reroot_off' (the old raise)"""
    chain, h = [(VECT | 1, top)], top       # (each pointer keeps its tag: 0b46 0b47)
    while m.M(h)[0] & ~1 == VECT:
        chain.append(m.M(h))
        h = m.M(h)[1]
        if len(chain) > 1 << 16:
            raise Unreached('switch_on_non_vector: a cycle of differences')
    if m.M(h)[0] != VDESC:
        raise Unreached('switch_on_non_vector: a difference chain to %s' % fmt(m.M(h)))
    vd, n, n2 = m.M(h), m.M(h + 1), m.M(h + 2)
    m.setR(3, (VECT | 1, h))
    low = h
    for ptr in reversed(chain[:-1]):
        c = ptr[1]
        i, e = m.M(c + 1), m.M(c + 2)
        b = vd[1] + i[1]
        old = m.M(b)
        m.setM(b, e)
        for k, w in enumerate((ptr, i, old)):
            m.setM(low + k, w)
        low = c
    for k, w in enumerate((vd, n, n2)):
        m.setM(top + k, w)


@routine('switch_on_non_vector')
def switch_on_non_vector_w10(m):
    """switch_on_non_vector, and W10 := A[x] after it (F4 twelfth milestone:
    OBSERVED at ipl:boot/0 121, read by add_shoen_resource's send 46bc,
    the next instruction; as hash_on_constant's, Machine.w10)"""
    # F4 thirty-third milestone: the held word is 2497 / 2481 / 248d 'MDR2,
    # W10 <- MAR2' (mekbn rtl), MAR2 the S stage's A[x] as it stood BEFORE
    # the step (a REFo to a vector or an atomic value: the REFo, not the
    # value the old reading took), and no word writes W10 on an unbound
    # variable (noted) or a long vector (VECT / VECTx).  OBSERVED on the held
    # words over 1.0M-1.9M, 13.0M-13.9M, 35.0M-35.9M, every step by operand
    # shape (about 48k steps).  INFERENCE, word-scoped.  Injection
    # 'sonv_w10_after' (the old reading, A[x] after, on every arm)
    w, end = m.A(m.x), None
    if 'sonv_w10_after' not in pimf.INJECTED:
        end = chain_end_tag(m, w)
    try:
        switch_on_non_vector_2401(m)
    finally:
        if end is None:
            m.w10 = m.A(m.x)
        elif end not in (UNDF, 0x0a, 0x0b, 0x0c, 0x28, VECT, VECT | 1):
            m.w10 = w
