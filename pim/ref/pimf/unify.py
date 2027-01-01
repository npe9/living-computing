"""pimf: get_value / get_bound_value, the body unifier (0802-09d1) and
the merger's unify-time half (3c42-3e..).  See pimf.py for the labels."""
import pimf
from pimf import routine, Unreached, fmt, REF, REFx, UNDF, MGHOK, LIST, HOOK
from state import HOOKx, MHOOK, DREF
from guards import sderef, free_refo


# F4 thirty-third milestone: an exported variable (raise's NewCode / NewArgv,
# pimf.raises), hooked or not, binds and wakes as a plain one (OBSERVED
# ipl:boot/0 191749967, 191749968: 085c .. 09fc .. 0b20-0b24, 0848 0849 08d0
# 09d0).  Injection 'exported_var_off'
EHOOK, EUNDF = 0x2c, 0x2a


def chain_end(m, w):
    """-> (kind, word): 'var' and the REF word to the unbound cell, 'merger'
    and the last REF word before a {MGHOK, ..} cell, or 'value' and the
    value; plus the REF words followed"""
    refs = []
    while w[0] & ~1 == REF:
        c = m.M(w[1])
        refs.append(w)
        if c[0] == UNDF or c[0] == EUNDF and 'exported_var_off' not in pimf.INJECTED:
            return 'var', w, refs
        if c[0] == EHOOK and 'exported_var_off' not in pimf.INJECTED:
            return 'hook', w, refs
        if c[0] == MGHOK:
            return 'merger', w, refs
        if c[0] in (HOOK, HOOK | 1) or c[0] == MHOOK and 'mhook_wake_off' not in pimf.INJECTED:
            return 'hook', w, refs
        if len(refs) > 64:
            raise Unreached('deref: a cycle')
        w = c
    return 'value', w, refs


def bind(m, var, refs, value):
    """the variable's cell := the value; in get_value, a variable reached
    through a REFx gets the value with its MRB on (sw01: 0864 / 09d0-09d1,
    HELD 1014: {ATOMx, ..}); get_bound_value (3880) writes it as it is
    (HELD 1126: {LISTo, ..} through a REFx)"""
    if m.name == 'get_value' and any(r[0] == REFx for r in refs) and value[0] & ~1 != REF \
            and (value[0] != pimf.COD or 'bind_code_mark' in pimf.INJECTED):
        # (a COD as it stands: F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199301614, HELD 0801 095c.  Injection 'bind_code_mark')
        value = (value[0] | 1, value[1])
    m.setM(var[1], value)


VECT1o = 0x12


def free_merger_refs(m, refs):
    """a merger's input reached through a cell, the one reference: that
    cell goes back on R19 ({VECT1o, cell}, the cell := R19's word; 0d52 ->
    0cf8, as the guards' col_free; HELD 525, and 484 where the reuse arm's
    3d02 pops it again as its new variable).  Longer chains NOT run."""
    if len(refs) == 1:
        return
    if len(refs) > 2 and all(r[0] == REF for r in refs) and 'merger_chain3_off' not in pimf.INJECTED:
        # three REFo (0cf6-0cf9 as bind_hook's chain of three: the cells go
        # on R19 at once, linked through their own REFo): F4 thirty-third
        # milestone, OBSERVED ipl:boot/0 199518986, get_bound_value.
        # Injection 'merger_chain3_off' (the old raise)
        m.setM(refs[-2][1], m.R(0x19))
        m.setR(0x19, refs[0])
        return
    if len(refs) != 2 or refs[0][0] != REF:
        raise Unreached('get_value: a chain %s to a merger input not run' % [fmt(r) for r in refs])
    free_refo(m, refs[0], VECT1o)


def unify(m, a, b):
    ka, wa, ra = chain_end(m, a)
    kb, wb, rb = chain_end(m, b)
    # F4 twenty-seventh milestone: the merger reuse arm's refusal (a
    # message list whose tail is not a REFo to a variable) is raised before
    # the input's reference is freed, so the stop leaves memory as the held
    # words found it (boot/0 13476457: end_diff 0)
    for k, r, v in ((ka, ra, wb), (kb, rb, wa)):
        if k == 'merger' and v[0] == LIST and not any(x[0] == REFx for x in r):
            reuse_list_check(m, v)
    if m.name == 'get_value' and ka == 'value' and kb == 'merger' and len(rb) > 1 and len(ra) == 1 \
            and ra[0][0] == REF and (wa[0] == LIST or wa[0] in (0x14, 0x16)) \
            and not any(x[0] == REFx for x in rb) and 'gv_merger_value_free_off' not in pimf.INJECTED \
            and 'gv_merger_value_first_off' not in pimf.INJECTED:
        # (with A[y] two REFo away, A[x]'s cell (its S-stage row 0d48) goes
        # before A[y]'s first (0e3d), which is then the next variable:
        # 200300104.  Injection 'gv_merger_value_first_off')
        free_refo(m, ra[0], None)
        ra = []
    for k, r, o, w in ((ka, ra, kb, wb), (kb, rb, ka, wa)):
        if k == 'merger' and r is rb and o == 'value' and w == pimf.NIL and m.name == 'get_value':
            continue        # (the [] arm below frees A[x]'s cell first)
        if k == 'merger' and not any(x[0] == REFx for x in r):
            # (A[x]'s side is freed by its S-stage row, 0cf9, R19 := {REFo,
            # cell}; seen where no pop follows: F4 thirty-third milestone,
            # OBSERVED ipl:boot/0 199298597.  Injection 'gv_merger_x_stamp')
            if r is ra and len(r) == 2 and r[0][0] == REF and 'gv_merger_x_stamp' not in pimf.INJECTED:
                free_refo(m, r[0], REF)
                continue
            free_merger_refs(m, r)
    if m.name == 'get_value' and 'gv_refx_value_off' not in pimf.INJECTED:
        # F4 fourth milestone (OBSERVED MODEL-STARTED 200855151; SYNTHETIC
        # f4_arms gv_var_refx_list, gv_var_refx_int): a LIST read through a
        # REFx is bound with its MRB on (refx_value); an INT as read
        if ka == 'var' and kb == 'value' and wb[0] == LIST and any(r[0] == REFx for r in rb):
            wb = (wb[0] | 1, wb[1])
        elif kb == 'var' and ka == 'value' and wa[0] == LIST and any(r[0] == REFx for r in ra):
            wa = (wa[0] | 1, wa[1])
    if m.name == 'get_value' and 'gv_free_off' not in pimf.INJECTED:
        # F4 fifth milestone (SYNTHETIC on the held words, f4_arms
        # gv_refo_*_refo_var, gv_refo_var_refo_int; OBSERVED MODEL-STARTED
        # 516267 +79): a value read through one REFo, MRB off, bound to a
        # variable: the REFo's cell is freed first.  A[x]'s side at the
        # dereference rows 0d42-0d4f (R19 := MAR2, the REFo as held, no
        # stamp); A[y]'s at 0e76 (R19 := {VECT1o, cell}).  An MRB-on value
        # (LISTx) is kept.  get_bound_value frees at 0d42 too but ref/pu
        # stops at 1946 after it: NOT modelled there
        # F4 seventh milestone (f4_arms gv_refo_listo_mh / gv_mh_refo_listo;
        # the distinct sweep's get_value 'r 19' DIFF, 27 segments): the same
        # free when the other side is a hooked variable (the wake), with
        # the same stamps.  Injection 'gv_free_hook_off'
        others = ('var',) if 'gv_free_hook_off' in pimf.INJECTED else ('var', 'hook')
        if ka == 'hook' and kb == 'value' and len(ra) == 2 and ra[0][0] == REF and ra[1][0] == REF \
                and len(rb) == 1 and rb[0][0] == REF and wb[0] < 0x20 and not wb[0] & 1 \
                and (m.M(wa[1])[0] & ~1 == HOOK
                     # (an MHOOK ring the same: 200086308; 'gv_mhook_chain2_order_off')
                     or m.M(wa[1])[0] == MHOOK and 'gv_mhook_chain2_order_off' not in pimf.INJECTED) \
                and 'gv_hook_chain2_order_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 191743408, HELD
            # 56 words 38b8 .. 0cf8 0cf9 38b9 38ba 0c0c 0c15 0e38 0e75 0e62
            # 0e76 ..): A[x] two REFo from its hooked variable and A[y] one
            # REFo to its value: A[x]'s S-stage walk (0cf9, R19 := {REFo,
            # cell}) frees its first cell before A[y]'s (0e76), then the
            # bind through the second.  Injection 'gv_hook_chain2_order_off'
            # (bind_hook's free, after A[y]'s)
            free_refo(m, ra[0], REF)
            ra = ra[1:]
        if ka == 'hook' and len(ra) > 2 and all(r[0] == REF for r in ra) \
                and 'gv_hook_chain3_x_off' not in pimf.INJECTED:
            # (longer: every cell but the last at once, as bind_hook's chain
            # of three, before A[y]'s: 199913727)
            m.setM(ra[-2][1], m.R(0x19))
            m.setR(0x19, ra[0])
            ra = ra[-1:]
        if ka == 'value' and kb == 'merger' and len(ra) == 1 and ra[0][0] == REF \
                and (wa[0] == LIST or wa[0] in (0x14, 0x16)) and 'gv_merger_value_free_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 191746448, HELD
            # 74 words 38b8 0cda 0cdb 0d48 38b9 ..): a LISTo through one
            # REFo onto a merger input: A[x]'s cell freed by its S-stage row
            # (0d48), so it is the merger arm's next variable (3d01's pop).
            # (A VECT2o / 3o the same, 0d4a; 191747941.)
            # Injection 'gv_merger_value_free_off' (the cell kept)
            free_refo(m, ra[0], None)
        if kb == 'value' and ka == 'merger' and len(rb) == 1 and rb[0][0] == REF \
                and (wb[0] == LIST or VECT1o <= wb[0] <= VECT1o + 10 and not wb[0] & 1) \
                and 'gv_merger_yvalue_free_off' not in pimf.INJECTED:
            # (A[y]'s side the same, 0e76, {VECT1o, cell}: OBSERVED
            # 199430209, a VECT2o.  Injection 'gv_merger_yvalue_free_off')
            free_refo(m, rb[0], VECT1o)
        for k, w, r, ko, tag in ((ka, wa, ra, kb, None), (kb, wb, rb, ka, VECT1o)):
            if k == 'value' and ko in others and len(r) == 1 and r[0][0] == REF \
                    and w[0] < 0x20 and not w[0] & 1:
                free_refo(m, r[0], tag)
        # F4 sixteenth milestone (OBSERVED, ipl:boot/0 past 202, the TUR
        # reply's code-210 goal: get_value 0, 1 at 210, A0 {INTo, 0}, A1
        # REFo -> a cell holding REFo -> a hooked variable; HELD 31 words
        # 38b0 0c0c .. 0e38 0e75 0e60 0e3d-0e40 0e72 .. 0a5c .. 0b20-0b23
        # 4d1a): A[y]'s first cell of the two-REFo chain is freed (R19 :=
        # {VECT1o, cell}, 0e76's stamp), then the wake.  A[x]'s side and
        # longer chains NOT run.  Injection 'gv_hook_chain_free_off'
        if kb == 'hook' and ka == 'value' and len(rb) == 2 and rb[0][0] == REF \
                and rb[1][0] == REF and 'gv_hook_chain_free_off' not in pimf.INJECTED:
            free_refo(m, rb[0], VECT1o)
        # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 15141632, A[y] a
        # chain of three REFo to a hooked variable, HELD 56 words 38b0-38b3
        # 0c0c 0c15 0e38 0e75, 0e60 0e3d-0e40 twice, 0e72 .. 0a59 .. 0b24):
        # each cell but the last freed in chain order (0e3d, R19 :=
        # {VECT1o, cell}), then the wake through the last as through one.
        # INFERENCE (one case).  Injection 'gv_hook_chain3_free_off'
        elif kb == 'hook' and ka == 'value' and len(rb) >= 3 and all(r[0] == REF for r in rb) \
                and 'gv_hook_chain3_free_off' not in pimf.INJECTED:
            for r in rb[:-1]:
                free_refo(m, r, VECT1o)
            rb = rb[-1:]
        # F4 eighteenth milestone (OBSERVED, ipl:boot/0 4094, decision 25's
        # OURS get_value 4, 2 at 242 after the D-code string_operation: A4
        # a STRGo held directly, A2 REFo -> a cell holding REFo -> {UNDF,
        # 0}; HELD 38b0 0c0c 0c15 0e38 0e75 0e60 0e3d-0e40 0e72 .. 0802 084c
        # 0910): the same free of A[y]'s first cell (0e3d-0e3e, R19 :=
        # {VECT1o, cell}), then the bind.  Injection 'gv_var_chain_free_off'
        # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 16574145, A[x] one
        # REFo to an unbound variable, A[y] two REFo to an ATOMo, HELD 19
        # words .. 0e38 0e75 0e60 0e3d-0e40 0e62 0e76 .. 0800 0940 09d0):
        # both of A[y]'s cells freed in chain order (0e3d, 0e76; R19 :=
        # {VECT1o, cell} each), then the bind.  INFERENCE (one case).
        # Injection 'gv_value_ychain2_free_off'.  (Three REFo the same,
        # 0e3d twice then 0e76: OBSERVED ipl:boot/0 16574904, HELD 24
        # words; injection 'gv_value_ychain3_free_off')
        # (A[x]'s variable hooked the same, then the wake: OBSERVED
        # ipl:boot/0 16581866, HELD 55 words; injection
        # 'gv_hook_value_ychain2_free_off')
        if (ka == 'var' or ka == 'hook' and 'gv_hook_value_ychain2_free_off' not in pimf.INJECTED) \
                and kb == 'value' and len(rb) >= 2 and all(r[0] == REF for r in rb) \
                and wb[0] < 0x20 and not wb[0] & 1 and 'gv_value_ychain2_free_off' not in pimf.INJECTED \
                and not (len(rb) > 2 and 'gv_value_ychain3_free_off' in pimf.INJECTED):
            for r in rb:
                free_refo(m, r, VECT1o)
        if kb == 'var' and ka == 'value' and len(rb) == 2 and rb[0][0] == REF \
                and rb[1][0] == REF and 'gv_var_chain_free_off' not in pimf.INJECTED:
            free_refo(m, rb[0], VECT1o)
        # F4 thirty-second milestone (OBSERVED ipl:boot/0 79008909, the
        # suspended set_vector_element's get_value at 254: A[x] a value
        # held directly, A[y] three REFo to an unbound variable, HELD 26
        # words 38b0-38b3 0c0c 0c15 0e38 0e75, 0e60 0e3d-0e40 twice, 0e72
        # 0c0d 0c0e 0802 0848 0849 08d0 09d0): every cell but the last
        # freed in chain order (0e3d, R19 := {VECT1o, cell}), as
        # gv_vv_chain3's, then the bind.  INFERENCE (one case).  Injection
        # 'gv_var_chain3_free_off'
        elif kb == 'var' and ka == 'value' and len(rb) >= 3 and all(r[0] == REF for r in rb) \
                and 'gv_var_chain3_free_off' not in pimf.INJECTED:
            for r in rb[:-1]:
                free_refo(m, r, VECT1o)
    if m.name == 'get_value' and 'gv_refx_atomicx_off' not in pimf.INJECTED:
        # (an INTx or ATOMx through a REF, its cell kept above: bound with
        # its MRB off, 0940; F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199398409 (REFx), 199418157 (REFo).  Injection
        # 'gv_refx_atomicx_off')
        if ka == 'var' and kb == 'value' and wb[0] in (pimf.INT | 1, pimf.ATOM | 1) and rb:
            wb = (wb[0] & ~1, wb[1])
        elif kb == 'var' and ka == 'value' and wa[0] in (pimf.INT | 1, pimf.ATOM | 1) and ra:
            wa = (wa[0] & ~1, wa[1])
    if ka == 'var' and kb == 'value':
        bind(m, wa, ra, wb)
    elif kb == 'var' and ka == 'value':
        bind(m, wb, rb, wa)
    elif ka == 'var' and kb == 'merger':
        if any(r[0] == REFx for r in ra):
            raise Unreached('unify: a shared variable to a merger')
        m.setM(wa[1], wb)
    elif ka == 'merger' and kb == 'var' and m.name == 'get_value' and len(rb) == 1 \
            and (len(ra) == 1 or len(ra) == 2 and ra[1][0] == REF
                 # (the input two REFo away, its first cell freed above
                 # (0cf9): 199298597; injection 'gv_merger_chain2_var_off')
                 and 'gv_merger_chain2_var_off' not in pimf.INJECTED) \
            and ra[0][0] == REF and rb[0][0] == REF and 'gv_merger_var_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199282958, HELD 31
        # words .. 3c10 3ccb 3cca): the mirror of the arm above: [A[y]'s
        # variable] := A[x]'s REFo to the merger input.  Injection
        # 'gv_merger_var_off' (the old raise)
        m.setM(wb[1], wa)
    elif m.name == 'get_value' and ka == 'value' and kb == 'merger' and wa == pimf.NIL \
            and (len(ra) == 1 and ra[0][0] == REF
                 # ([] held directly, the input two REFo away: 199464753;
                 # injection 'gv_merger_nil_direct2_off')
                 or not ra and len(rb) == 2 and 'gv_merger_nil_direct2_off' not in pimf.INJECTED) \
            and rb[0][0] == REF \
            and (len(rb) == 1 or len(rb) == 2 and rb[1][0] == REF
                 and 'gv_merger_nil_chain2_off' not in pimf.INJECTED) \
            and 'gv_merger_nil_off' not in pimf.INJECTED:
        # F4 nineteenth milestone (OBSERVED, ipl:boot/0 4597, HELD 38b8 0cda
        # 0cdb 0d42 .. 0802 0840 0841 086a 09ce 3c42-3c51 3c00 3c6f 3e53 ..):
        # [] through one REFo onto a merger input through one REFo: A[x]'s
        # cell freed first (0d42, the REFo as held, as gv_free's), then the
        # input closed (merger_close).  Injection 'gv_merger_nil_off'
        if ra:
            free_refo(m, ra[0], None)
        if len(rb) == 2:
            # (the input two REFo away: F4 thirty-third milestone, OBSERVED
            # ipl:boot/0 199279743: its first cell freed (0e3d, {VECT1o,
            # cell}) before the close.  Injection 'gv_merger_nil_chain2_off')
            free_refo(m, rb[0], VECT1o)
        merger_close(m, rb[-1])
    elif ka == 'merger' and kb == 'value':
        merger_bind(m, any(r[0] == REFx for r in ra), wa[1], wb)
    elif kb == 'merger' and ka == 'value':
        merger_bind(m, any(r[0] == REFx for r in rb), wb[1], wa)
    elif ka == 'hook' and kb == 'value' and m.name == 'get_bound_value' \
            and 'bind_hook_off' not in pimf.INJECTED:
        bind_hook(m, wa, ra, wb)
    elif m.name == 'get_value' and 'gv_wake_off' not in pimf.INJECTED and (
            ka == 'hook' and kb == 'value' or kb == 'hook' and ka == 'value'):
        # F4 fourth milestone (OBSERVED MODEL-STARTED: 69924 A[x] the
        # hooked variable, 66802 / 66807 A[y]; 24 segments of the distinct
        # sweep, INTo and STRGx values): get_value's wake is
        # get_bound_value's (38b0 -> 0c0c -> 0802 -> 0854 .., 45-47
        # words): the cell := the value as it stands, the goal woken
        if ka == 'hook':
            bind_hook(m, wa, ra, wb)
        else:
            # F4 twenty-third milestone (OBSERVED ipl:boot/0 556233, decision
            # 25's OURS get_value 3, 2 at 25f after the woken b_or: A[y] a
            # REFo to a {HOOKx, ..} variable, A[x] an INTo): the cell :=
            # the value as it stands (INTo), not marked as A[x]'s side
            # through a HOOKx is (f4_arms gv_wake3_refo, SYNTHETIC).  Only
            # this shape run on A[y]'s side.  Injection 'gv_y_hookx_mark'
            # (marked as A[x]'s)
            bind_hook(m, wb, rb, wa, hookx_marks='gv_y_hookx_mark' in pimf.INJECTED, y_side=True)
    elif ka == 'var' and kb == 'var' and m.name == 'get_value' and len(ra) == 1 \
            and (len(rb) == 2 or len(rb) > 2 and 'gv_vv_chain3_off' not in pimf.INJECTED) \
            and ra[0][0] == REF and all(r[0] == REF for r in rb) \
            and wa[1] != wb[1] and 'gv_vv_chain2_off' not in pimf.INJECTED:
        # (three REFo: F4 twenty-eighth milestone, OBSERVED ipl:boot/0
        # 16574934, HELD 26 words, 0e3d twice: every cell but the last
        # freed in chain order; injection 'gv_vv_chain3_off')
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 71779, HELD 21
        # words 38a0 38a1 38ae 0c0f 0c15 0e38 0e75 0e60 0e3d-0e40 0e72 0c10
        # 0c11 0800 0950 0951 2e0f 2e00 2e6f): A[y] two REFo away from its
        # variable: the first cell freed (0e3d / 0e3e, R19 := {VECT1o,
        # cell}), then [A[x]'s cell] := {REFo, A[y]'s cell} as the one-REFo
        # arm below.  Injection 'gv_vv_chain2_off'
        for r in rb[:-1]:
            free_refo(m, r, VECT1o)
        m.setM(wa[1], (REF, wb[1]))
    elif ka == 'var' and (kb == 'var' or kb == 'hook' and m.M(wb[1])[0] == HOOK
                          and 'gv_vh_xchain2_off' not in pimf.INJECTED) \
            and m.name == 'get_value' and len(ra) == 2 \
            and (len(rb) == 1 or len(rb) == 2 and rb[1][0] == REF and kb == 'var'
                 and 'gv_vv_xychain2_off' not in pimf.INJECTED) \
            and ra[0][0] == REF and ra[1][0] == REF and rb[0][0] == REF \
            and wa[1] != wb[1] and 'gv_vv_xchain2_off' not in pimf.INJECTED:
        # (both two REFo away: OBSERVED ipl:boot/0 15191833, HELD 21 words
        # .. 0e38 0e75 0e60 0e3d-0e40 0e72 .. 2e6f: A[y]'s first cell freed
        # at 0e3d (R19 := {VECT1o, cell}, as gv_vv_chain2's), A[x]'s
        # chain kept, then the same bind.  Injection 'gv_vv_xychain2_off')
        if len(rb) == 2:
            free_refo(m, rb[0], VECT1o)
        # (A[y]'s variable hooked, {HOOKo, goal}: the same 16 words with
        # 0954 0955 for 0950 0951, the hook stays, as the one-REFo var-hook
        # arm below; OBSERVED ipl:boot/0 13479147.  Injection
        # 'gv_vh_xchain2_off')
        # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 13479079, HELD 16
        # words 38a0 38a1 38ae 0c0f 0c15 0e38 0e75 0e72 0c10 0c11 0800 0950
        # 0951 2e0f 2e00 2e6f): A[x] two REFo away from its variable, A[y]
        # one: nothing freed (0e38 0e75 0e72 is A[y]'s walk; A[x]'s chain
        # is followed by no word that frees, unlike A[y]'s 0e3d / 0e3e
        # above), then [A[x]'s variable] :=
        # {REFo, A[y]'s cell} as the one-REFo arm below.  INFERENCE (one
        # case).  Injection 'gv_vv_xchain2_off' (the old raise)
        m.setM(wa[1], (REF, wb[1]))
    elif ka == 'var' and kb == 'var' and m.name == 'get_value' and len(ra) == 1 \
            and len(rb) == 1 and (ra[0][0] == REF or ra[0][0] == REFx and rb[0][0] == REF
                                  and 'gv_vv_xrefx_off' not in pimf.INJECTED
                                  # F4 twenty-sixth milestone (OBSERVED ipl:boot/0
                                  # 13394176, HELD 19 words .. 0950 0951 2e0f 2e00
                                  # 2e6f 2e70): both one REFx away: {REFx, A[y]'s
                                  # cell} into A[x]'s as the REFx / REFo arm.
                                  # Injection 'gv_vv_xx_off' (the old raise)
                                  or ra[0][0] == REFx and rb[0][0] == REFx
                                  and 'gv_vv_xx_off' not in pimf.INJECTED) \
            and (rb[0][0] == REF or rb[0][0] == REFx and 'gv_vv_refx_off' not in pimf.INJECTED) \
            and 'gv_var_var_off' not in pimf.INJECTED:
        # F4 tenth milestone (OBSERVED, boot0 instruction 378, 16 words):
        # two unbound variables, each one REFo away.  0c10's set-up (mdr2,
        # column 6) cases A[y]'s cell: UNDF row 0950 'end if' 0800's CNDF
        # 2 (MAR1 - YR zero: the same variable, nothing to do), and its
        # set-up (CNDF 7 EM1 3a: mdr1, column 2) cases A[x]'s cell at 2e0f:
        # UNDF row 2e00 -> 2e6f, [A[x]'s cell] := {REFo, A[y]'s cell}.  No
        # age compare: A[x] -> A[y] (pimm.py's unify binds the same way).
        # Other kinds (hooks, the REFx / longer chains): NOT run
        # (injection 'gv_var_var_swap': the other direction, A[y] -> A[x])
        if wa[1] == wb[1]:
            # the same variable: 0950's 'end if' (SYNTHETIC f4_arms gv_vv_same)
            if 'gv_vv_same_off' in pimf.INJECTED:
                raise Unreached('get_value: the same variable %s both sides (0950\'s end), not run'
                                % fmt(wa))
            return
        # F4 eleventh milestone (OBSERVED, boot0 instruction 1433, 17 words,
        # 0e78 / 0e79 / 0e92 the REFx row): A[y] one REFx away: [A[x]'s
        # cell] := {REFx, A[y]'s cell}, the pointer as held, its MRB kept
        # (injections 'gv_vv_refx_off', 'gv_vv_refx_plain': {REFo, ..})
        tag = rb[0][0] if 'gv_vv_refx_plain' not in pimf.INJECTED else REF
        # (A[x] one REFx away, A[y] one REFo: {REFx, A[y]'s cell} into
        # A[x]'s, the REFx's MRB; F4 twenty-third milestone, OBSERVED
        # MODEL-STARTED f4_segments 1282 / 2023; injection 'gv_vv_xrefx_off')
        if ra[0][0] == REFx:
            tag = REFx
        if 'gv_var_var_swap' in pimf.INJECTED:
            m.setM(wb[1], (REF, wa[1]))
        else:
            m.setM(wa[1], (tag, wb[1]))
    elif ka == 'var' and kb == 'hook' and m.name == 'get_value' \
            and (len(ra) == 1 or len(ra) == 2 and ra[1][0] == REF
                 # F4 thirtieth milestone (OBSERVED ipl:boot/0 26644008,
                 # get_value 2, 4: A[x] two REFo from its unbound variable,
                 # the same 21 held words as 69732: A[x]'s chain is walked in
                 # the S stage (38a0 38a1 38ae) and nothing of it freed;
                 # [the variable] := {REFo, A[y]'s hooked cell}).  INFERENCE
                 # (one case).  Injection 'gv_xchain2_var_hook2_off'
                 and 'gv_xchain2_var_hook2_off' not in pimf.INJECTED) \
            and (len(rb) == 2 or len(rb) > 2 and 'gv_var_hook3_off' not in pimf.INJECTED) \
            and ra[0][0] == REF and all(r[0] == REF for r in rb) \
            and (m.M(wb[1])[0] & ~1 == HOOK
                 # (an MHOOK ring the same: 199456670; injection 'gv_var_mhook2_off')
                 or m.M(wb[1])[0] == MHOOK and 'gv_var_mhook2_off' not in pimf.INJECTED) \
            and 'gv_var_hook2_off' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 69732, HELD 21
        # words 38a0 38a1 38ae 0c0f 0c15 0e38 0e75 0e60 0e3d-0e40 0e72 0c10
        # 0c11 0800 0954 0955 2e0f 2e00 2e6f): A[y] through two REFo to a
        # hooked variable: its first cell freed (0e3d / 0e3e, R19 :=
        # {VECT1o, cell}, as gv_var_chain_free), then the var-hook arm
        # below.  Injection 'gv_var_hook2_off'
        # (three REFo: every cell but the last, 0e3d twice: 199554604;
        # injection 'gv_var_hook3_off')
        for r in rb[:-1]:
            free_refo(m, r, VECT1o)
        m.setM(wa[1], (REF, wb[1]))
    elif ka == 'var' and kb == 'hook' and m.name == 'get_value' and len(ra) == 1 \
            and len(rb) == 1 and rb[0][0] == REF \
            and (ra[0][0] == REF or ra[0][0] == REFx and 'gv_xrefx_var_hook_off' not in pimf.INJECTED) \
            and (m.M(wb[1])[0] & ~1 == HOOK
                 # F4 twenty-first milestone (OBSERVED ipl:boot/0 5561, HELD
                 # 16 words 38a0 38a1 38ae 0c0f 0c15 0e38 0e75 0e72 0c10 0c11
                 # 0800 0954 0955 2e0f 2e00 2e6f): an MHOOKed A[y] the same;
                 # injection 'gv_var_mhook_off'
                 or m.M(wb[1])[0] == MHOOK and 'gv_var_mhook_off' not in pimf.INJECTED) \
            and 'gv_var_hook_off' not in pimf.INJECTED:
        # F4 tenth milestone (SYNTHETIC on the held words, f4_arms
        # gv_var_hook): A[x] unbound, A[y]'s variable hooked: [A[x]'s cell]
        # := {REFo, A[y]'s cell}, as the var-var arm (the hook stays)
        # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 15191641, A[x]
        # one REFx away, A[y]'s variable HOOKx, HELD 18 words 38a4-38a6
        # 38af 0c12 0c15 0e38 0e75 0e72 0c13 0c14 0801 0954 0955 2e0f 2e00
        # 2e6f 2e70): {REFx, A[y]'s cell}, the REFx's MRB (2e70), as the
        # var-var arm's xrefx.  Injection 'gv_xrefx_var_hook_off'
        m.setM(wa[1], (ra[0][0], wb[1]))
    elif ka == 'var' and kb == 'hook' and m.name == 'get_value' and len(ra) == 1 \
            and (ra[0][0] == REFx or ra[0][0] == REF and m.M(wb[1])[0] & ~1 == HOOK
                 and 'gv_var_xhook_off' not in pimf.INJECTED) and len(rb) == 1 and rb[0][0] == REFx \
            and m.M(wb[1])[0] in (HOOK, HOOK | 1, MHOOK) and 'gv_xx_var_hook_off' not in pimf.INJECTED:
        # (A[x] one REFo from its unbound variable, A[y] one REFx from a
        # hooked one: the same, [A[x]'s cell] := {REFx, A[y]'s cell}, nothing
        # freed.  MC-F4 2027-01-01, MODEL-STARTED census 200816158 and 34
        # more segments, HELD 17 words 38a0 38a1 38ae 0c0f 0c15 0e3b 0e78
        # 0e79 0e92 0c10 0c11 0800 0954 0955 2e0f 2e00 2e6f.  INFERENCE.
        # Injection 'gv_var_xhook_off')
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199295673, HELD 19
        # words 38a4-38a6 38af 0c12 0c15 0e3b 0e78 0e79 0e92 0c13 0c14 0801
        # 0954 0955 2e0f 2e00 2e6f 2e70): both one REFx away, A[y]'s variable
        # hooked: {REFx, A[y]'s cell}, the hook stays.  Injection
        # 'gv_xx_var_hook_off' (the old raise)
        m.setM(wa[1], (REFx, wb[1]))
    elif ka == 'var' and kb == 'hook' and m.name == 'get_value' and len(ra) == 1 \
            and ra[0][0] == REFx and len(rb) == 2 and rb[0][0] == REF and rb[1][0] == REFx \
            and m.M(wb[1])[0] & ~1 == HOOK and 'gv_xrefx_hook_yrefx_off' not in pimf.INJECTED:
        # F4 twenty-ninth milestone (OBSERVED ipl:boot/0 21258464, HELD 22
        # words 38a4-38a6 38af 0c12 0c15 0e38 0e75 0e61 0e77-0e79 0e92 0c13
        # 0c14 0801 0954 0955 2e0f 2e00 2e6f 2e70): A[x] one REFx away from
        # its variable, A[y] a REFo to a REFx to a hooked variable.  A[y]'s
        # walk takes the REFx row (0e61 0e77-0e79 0e92) and frees nothing
        # (no 0e3d / 0e3e: a REFx cell is shared); [A[x]'s cell] := {REFx,
        # the hooked variable's cell} (2e6f, 2e70 the MRB), the hook stays.
        # HELD for this shape (REFx written: both sides' REFx agree, which
        # one decides it is not separated, INFERENCE).  Injection
        # 'gv_xrefx_hook_yrefx_off' (the old raise)
        m.setM(wa[1], (REFx, wb[1]))
    elif ka == 'var' and kb == 'var' and m.name == 'get_value' and len(ra) == 1 \
            and (ra[0][0] == REFx or ra[0][0] == REF and 'gv_var_yrefo_refx_off' not in pimf.INJECTED) \
            and len(rb) == 2 and rb[0][0] == REF and rb[1][0] == REFx \
            and wa[1] != wb[1] and 'gv_xrefx_var_yrefx_off' not in pimf.INJECTED:
        # (A[x] one REFo from its variable, the same: [A[x]'s cell] :=
        # {REFx, A[y]'s variable}, nothing freed.  MC-F4 2027-01-01,
        # MODEL-STARTED census 201055101 and 28 more segments, HELD 20 words
        # 38a0 38a1 38ae 0c0f 0c15 0e38 0e75 0e61 0e77 0e78 0e79 0e92 0c10
        # 0c11 0800 0950 0951 2e0f 2e00 2e6f.  INFERENCE.  Injection
        # 'gv_var_yrefo_refx_off')
        # F4 thirty-second milestone (OBSERVED ipl:boot/0 68447926, HELD 22
        # words 38a4-38a6 38af 0c12 0c15 0e38 0e75 0e61 0e77-0e79 0e92 0c13
        # 0c14 0801 0950 0951 2e0f 2e00 2e6f 2e70): A[x] one REFx away from
        # its variable, A[y] a REFo to a REFx to an unbound one: the same
        # words as gv_xrefx_hook_yrefx above with 0950 / 0951 (the UNDF
        # row) for 0954 / 0955.  A[y]'s walk takes the REFx row and frees
        # nothing; [A[x]'s cell] := {REFx, A[y]'s variable's cell} (2e6f,
        # 2e70 the MRB).  INFERENCE (one case).  Injection
        # 'gv_xrefx_var_yrefx_off' (the old raise)
        m.setM(wa[1], (REFx, wb[1]))
    elif ka == 'hook' and kb == 'var' and m.name == 'get_value' and len(ra) == 2 \
            and ra[0][0] == REF and ra[1][0] == REF and len(rb) == 1 and rb[0][0] == REF \
            and (m.M(wa[1])[0] == HOOK
                 # (an MHOOK ring the same, 2e06 2e15 2db0 for 2e03 2e12
                 # 2e60: 200086399; injection 'gv_mhook_xchain2_var_off')
                 or m.M(wa[1])[0] == MHOOK and 'gv_mhook_xchain2_var_off' not in pimf.INJECTED) \
            and 'gv_hook_xchain2_var_off' not in pimf.INJECTED:
        # F4 twenty-ninth milestone (OBSERVED ipl:boot/0 21258487, HELD 31
        # words 38b8 0cda 0cdb 0d52 0cf1-0cf5 0cf8 0cf9 38b9 38ba 0c0c 0c15
        # 0e38 0e75 0e72 0c0d 0c0e 0802 0854 0855 0990 0991 2e0f 2e03 2e12
        # 2e60 2e79 2e7a): A[x] two REFo away from its hooked variable
        # ({HOOKo, goal}), A[y] one REFo away from an unbound one.  A[x]'s
        # first cell is freed in the S-stage walk (0cf8 / 0cf9: the cell :=
        # R19's word, R19 := {REFo, cell}, as gat_hook_chain2_free), then
        # the hook-var arm below: [A[y]'s cell] := {REFo, A[x]'s cell}, the
        # hook stays.  Injection 'gv_hook_xchain2_var_off' (the old raise)
        free_refo(m, ra[0], REF)
        m.setM(wb[1], (REF, wa[1]))
    elif ka == 'hook' and kb == 'var' and m.name == 'get_value' and len(ra) == 1 \
            and ra[0][0] == REF and len(rb) > 1 and all(r[0] == REF for r in rb) \
            and m.M(wa[1])[0] & ~1 == HOOK and 'gv_hook_var_ychain_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 184888989, HELD 35
        # words 38b0 38b1 0cd8 0cd9 0d32 38b2 38b3 0c0c 0c15 0e38 0e75 (0e60
        # 0e3d-0e40) x2 0e72 .. 2e7a): A[x] one REFo from its hooked
        # variable, A[y] three REFo from an unbound one: each of A[y]'s
        # cells but the last freed in chain order (0e3d, R19 := {VECT1o,
        # cell}), then the hook-var arm below.  INFERENCE (one case, n 3; n
        # 2 is the same loop run once).  Injection 'gv_hook_var_ychain_off'
        for r in rb[:-1]:
            free_refo(m, r, VECT1o)
        m.setM(wb[1], (REF, wa[1]))
    elif ka == 'hook' and kb == 'var' and m.name == 'get_value' and len(ra) > 1 \
            and all(r[0] == REFx for r in ra) and len(rb) == 1 \
            and m.M(wa[1])[0] in (HOOK, HOOK | 1, MHOOK) and 'gv_xx2_hook_var_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199890156, HELD 27
        # words 38b4 0cd4 0cd5 0cd7 0d72 38b5 38b6 .. 2e0f 2e06 2e15 2db0
        # 2e79-2e7b): A[x] two REFx from its hooked variable: as one REFx
        # away, [A[y]'s cell] := {REFx, the variable's cell}.  Injection
        # 'gv_xx2_hook_var_off' (the old raise)
        m.setM(wb[1], (REFx, wa[1]))
    elif ka == 'hook' and kb == 'var' and m.name == 'get_value' and len(ra) == 1 \
            and len(rb) == 1 and (rb[0][0] == REF
                                  # F4 twenty-ninth milestone (OBSERVED ipl:boot/0
                                  # 21350445, HELD 27 words 38b4 0cd4 0cd5 0cd7 0d72
                                  # 38b5 38b6 0c0c 0c15 0e3b 0e78 0e79 0e92 0c0d 0c0e
                                  # 0802 0854 0855 0990 0991 2e0f 2e03 2e12 2e60 2e79
                                  # 2e7a 2e7b): both one REFx away (A[x]'s variable
                                  # hooked): [A[y]'s cell] := {REFx, A[x]'s cell}, the
                                  # MRB kept (2e7b), as the REFx / REFo arm.  Injection
                                  # 'gv_xx_hook_var_off' (the old raise)
                                  or rb[0][0] == REFx and ra[0][0] == REFx
                                  and 'gv_xx_hook_var_off' not in pimf.INJECTED) \
            and (ra[0][0] == REF or ra[0][0] == REFx and 'gv_xrefx_hook_var_off' not in pimf.INJECTED) \
            and (m.M(wa[1])[0] & ~1 == HOOK
                 # (an MHOOK ring the same, rows 2e06 2e15 2db0 2e79: F4
                 # thirty-third milestone, OBSERVED ipl:boot/0 199344405
                 # (REFx), 199344573 (REFo); injection 'gv_mhook_var_off')
                 or m.M(wa[1])[0] == MHOOK and 'gv_mhook_var_off' not in pimf.INJECTED) and 'gv_hook_var_off' not in pimf.INJECTED:
        # F4 tenth milestone (OBSERVED, boot0 instruction 381, 25 words):
        # A[x]'s variable hooked ({HOOKo, goal}), A[y]'s unbound.  0854's
        # set-up (column 6) cases A[y]'s cell: UNDF row 0990, whose set-up
        # (EM1 3a, column 2) cases A[x]'s cell at 2e0f: HOOKo row 2e03 ->
        # 2e12 -> 2e60 -> 2e79 -> 2e7a, [A[y]'s cell] := {REFo, A[x]'s
        # cell}: the plain variable points at the hooked one, the hook stays
        # (no wake).  MHOOK / RHOOK rows, the other order: NOT run.
        # (injection 'gv_hook_var_swap': the hooked variable pointed at the
        # plain one instead, the hook lost)
        if 'gv_hook_var_swap' in pimf.INJECTED:
            m.setM(wa[1], (REF, wb[1]))
        else:
            # (A[x] one REFx away: {REFx, A[x]'s cell}; F4 twenty-third
            # milestone, OBSERVED MODEL-STARTED f4_segments 1282 / 2023;
            # injection 'gv_xrefx_hook_var_off')
            # (a HOOKx's the same through a REFo: F4 thirty-third milestone,
            # OBSERVED ipl:boot/0 199945073; injection 'gv_hookx_var_ref_off')
            m.setM(wb[1], (REFx if m.M(wa[1])[0] == HOOKx and 'gv_hookx_var_ref_off' not in pimf.INJECTED
                           else ra[0][0], wa[1]))
    elif ka == 'value' and kb == 'value' and m.name == 'get_value' and not ra and not rb \
            and (wa[0] == wb[0] == pimf.ATOM
                 # F4 twenty-first milestone (OBSERVED ipl:boot/0 5475, the
                 # same 11 held words on two equal INTo, uni_v's elements):
                 # injection 'gv_ints_equal_off'
                 or wa[0] == wb[0] == pimf.INT and 'gv_ints_equal_off' not in pimf.INJECTED) \
            and wa[1] == wb[1] and 'gv_atoms_equal_off' not in pimf.INJECTED:
        # F4 sixteenth milestone (OBSERVED, ipl:boot/0 2746, decision 21's
        # uni_v body: get_value 3, 4 on 'normal' and 'normal' held directly;
        # HELD 11 words 38b0-38b3 0c0c-0c0e 0802 0840-0841 0860, with the
        # readings S_MAR1_ODSF2_ENTRIES and 0841 alf_equal, INFERENCE): two
        # equal atoms: nothing written, the next instruction.  Unequal atoms
        # (the fail), INTo, MRB on NOT run.  Injection 'gv_atoms_equal_off'
        return
    elif ka == 'value' and kb == 'value' and (
                m.name == 'get_bound_value' and 'gbv_vect_dcode_off' not in pimf.INJECTED
                # F4 twenty-first milestone (OBSERVED ipl:boot/0 5445,
                # get_value 0, 1 on two VECT2o held directly, HELD 41 words
                # 38b0-38b3 0c0c-0c0e 0802 0848 0849 08c8 0811-081e
                # 080a-080f: the same arm).  Injection 'gv_vect_dcode_off'
                or m.name == 'get_value' and not ra and not rb
                and 'gv_vect_dcode_off' not in pimf.INJECTED) \
            and short_vect_size(wa) and short_vect_size(wa) == short_vect_size(wb) \
            or ka == 'value' and kb == 'value' and m.name == 'get_bound_value' and not ra and not rb \
            and wa[0] & 1 and short_vect_size((wa[0] & ~1, 0)) \
            and short_vect_size((wa[0] & ~1, 0)) == short_vect_size(wb) \
            and 'gbv_vect_mrb_off' not in pimf.INJECTED \
            or ka == 'value' and kb == 'value' and m.name == 'get_bound_value' and not ra and not rb \
            and wa[0] == wb[0] == pimf.VECT and m.M(wa[1] + 1) == m.M(wb[1] + 1) \
            and 'gbv_long_dcode_off' not in pimf.INJECTED:
        # (two long vectors of one size, {INT, n} of the headers: F4
        # thirty-third milestone, OBSERVED ipl:boot/0 199342508, HELD 36
        # words .. 0b66 0b68-0b6a ..: the same goal.  Injection
        # 'gbv_long_dcode_off')
        # (A[x] held with its MRB on, a constant vector: F4 thirty-third
        # milestone, OBSERVED ipl:boot/0 199293709, HELD 44 words 3894 3895
        # 0cd4 0cd5 0cd7 0d63 3896 0c0a .. 0810-081e: the same goal, the
        # vector word as held.  Injection 'gbv_vect_mrb_off')
        vect_dcode_goal(m, wa, wb, short_vect_size((wa[0] & ~1, 0)) or m.M(wa[1] + 1)[1])
    elif ka == 'value' and kb == 'value' and (m.name == 'get_bound_value'
            # (get_value's, both held directly: 199980356, HELD 23 words 38b0-38b3 0c0c-0c0e 0802
            # 0842 0843 0882 0804-080f; injection 'gv_list_dcode_off')
            or m.name == 'get_value' and not ra and 'gv_list_dcode_off' not in pimf.INJECTED) and not rb \
            and (not ra or len(ra) == 1 and ra[0][0] == REF and 'gbv_list_dcode_ref_off' not in pimf.INJECTED) \
            and wa[0] == wb[0] == LIST and wa != wb and 'gbv_list_dcode_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199462710, HELD 20
        # words 3890-3892 0c0a 0c0b 0c62 0c8d 0803-080f): two LISTo held
        # directly: the list unifier's goal, {GOAL, 2}, A[x], A[y] at {COD,
        # 212} (0804's immediate), queued as the vector unifier's.  VPIM
        # _Dcode_list_unifier's uni_l(L1, L2) (HELD-SOURCE for the
        # arguments).  Injection 'gbv_list_dcode_off' (the old raise)
        # (A[x] through one REFo: its cell freed first, 0d48, R19 := the REFo;
        # 199895940; injection 'gbv_list_dcode_ref_off')
        if ra:
            free_refo(m, ra[0], REF)
        vect_dcode_goal(m, wa, wb, None)
    elif ka == 'var' and (kb == 'var' or kb == 'hook' and m.M(wb[1])[0] & ~1 == HOOK) \
            and m.name == 'get_value' and wa[1] != wb[1] \
            and tuple(r[0] for r in ra) in ((REF,), (REF, REF)) \
            and tuple(r[0] for r in rb) in ((REFx,), (REF, REFx), (REFx, REF)) \
            and 'gv_var_yshared_off' not in pimf.INJECTED:
        # MC-F4 (2027-01-01; MODEL-STARTED, the rows' residue after the two
        # arms above): A[x] one or two REFo from its unbound variable, A[y]'s
        # chain to a variable or a hooked one holding a REFx: [A[x]'s
        # variable] := {REFx, A[y]'s}, nothing freed on either side.  HELD
        # 17-20 words 38a0 38a1 38ae 0c0f 0c15 0e3b / 0e38 .. 2e0f 2e00 2e6f
        # (census 201190179: x REFo-REFo, y REFx; 201224612: y REFx-REFo;
        # 193109597, 193109708: y REFo-REFx to a hook).  INFERENCE.
        # Injection 'gv_var_yshared_off'
        m.setM(wa[1], (REFx, wb[1]))
    else:
        raise Unreached('unify %s (%s) with %s (%s): not run' % (fmt(a), ka, fmt(b), kb))


LIST_DCODE = 0x212      # the list unifier's (HELD, the 080a write)
VECT_DCODE = 0x21d      # 081d's S2 immediate: the vector unifier's D-code cell (HELD)


def short_vect_size(w):
    """n of a short vector held directly with MRB off (VECT1o .. VECT6o,
    tags 12 .. 1c even: 0b6c-0b6e, tag_to_value >> 1 & 7), else None"""
    t = w[0]
    if 0x12 <= t <= 0x1c and not t & 1:
        return (t >> 1) & 7
    return None


def vect_dcode_goal(m, va, vb, n):
    """F4 sixteenth milestone (OBSERVED, ipl:boot/0 past 202, scsi_fep_
    module:create5/4's get_bound_value 3, 0 on two VECT2o held directly;
    HELD 38 words 3890-3892 0c0a-0c0b 0c68 0c89 0810-081e 080a-080f, with
    the S stage at ODPF 4 taking row 4 by S_OTHER_ROW's rule, owner
    decision 21's twin, INFERENCE): the general unify's vector arm.  The
    sizes (0b66-0b6e, from the tags) compared (081a; unequal -> 081f, NOT
    run); a goal off R1b: {GOAL, 3}, {INTo, n}, A[x]'s vector, A[y]'s,
    {COD, 21d}, R12, R13, the old R14 (0810-081e, 080a-080d); R14 :=
    {HOOKo, it}; R16 + 1 (080e).  VPIM _Dcode_vect_unifier's uni_v(N, V1,
    V2) (HELD-SOURCE for the arguments).  Long vectors, MRB on, the R1b
    refill NOT run.  Injection 'gbv_vect_dcode_off'"""
    g = m.R(0x1b)
    a = g[1]
    link = m.M(a)
    if link[0] & ~1 == pimf.ATOM:
        raise Unreached('get_bound_value: the vector goal with R1b\'s link %s (the refill), not run'
                        % fmt(link))
    if n is None:       # (the list unifier: 0805 0806 0808 080a)
        m.setM(a + 1, va)
        m.setM(a + 2, vb)
        m.setM(a, (pimf.GOAL, 2))
        m.setM(a + 12, (pimf.COD, LIST_DCODE))
    else:
        m.setM(a + 2, va)
        m.setM(a + 3, vb)
        m.setM(a, (pimf.GOAL, 3))
        m.setM(a + 1, (pimf.INT, n))
        m.setM(a + 12, (pimf.COD, VECT_DCODE))
    m.setM(a + 13, m.R(0x12))
    m.setM(a + 14, m.R(0x13))
    m.setM(a + 15, m.R(0x14))
    m.setR(0x14, (HOOK, a))
    m.setR(0x1b, link)
    m.setR(0x16, (pimf.INT, m.R(0x16)[1] + 1))


def bind_hook(m, var, refs, value, hookx_marks=True, y_side=False):
    """get_bound_value binding a variable with one goal hooked on it (F4
    second milestone, boot0 instruction 126; HELD, 40 words: 0c84 binds,
    0b20-0b23 take the goal off the hook, its link := nil, 4d1a-4d3e
    run (their reading not decoded) and the goal goes on R14 as wake
    does).  Run: a single REFo, {HOOKo, g}, g's link nil (one goal), g's
    cell 13 = R12; other shapes raise.  VPIM's / PDSS's wake-up of the hooked
    goals (resume): the goals go back on the ready queue; the order
    within the queue is the held words'."""
    multi = 'hook_chain_off' not in pimf.INJECTED
    if len(refs) > 2 and all(r[0] == REF for r in refs) and m.name == 'get_bound_value' \
            and 'gbv_hook_chain3_off' not in pimf.INJECTED:
        # three REFo: 0cf6-0cf9 put every cell but the last on R19 at once,
        # linked through their REFo (the last freed one := R19's word, R19
        # := the first REFo).  F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199434827, 199434882.  Injection 'gbv_hook_chain3_off' (the raise)
        m.setM(refs[-2][1], m.R(0x19))
        m.setR(0x19, refs[0])
        refs = refs[-1:]
    # (a chain of two, REFo -> REFx -> the hook: OBSERVED MODEL-STARTED 920,
    # nothing freed; f4_arms gbv_wake_chain2)
    if not (len(refs) == 1 or multi and len(refs) == 2 and 'hook_chain2_off' not in pimf.INJECTED) \
            or refs[0][0] != REF and not (multi and refs[0][0] == REFx):
        raise Unreached('get_bound_value: a hooked variable through %s, not run'
                        % [fmt(r) for r in refs])
    h = m.M(var[1])
    mh = 'mhook_wake_off' not in pimf.INJECTED
    if h[0] not in (HOOK, EHOOK) and not (multi and h[0] == HOOKx) and not (mh and h[0] == MHOOK):
        raise Unreached('get_bound_value: the hook %s, not run' % fmt(h))
    if mh and (h[0] == MHOOK or 'mhook_any' in chain_kinds(m, h)):
        if len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
                and m.name == 'get_bound_value' and 'gbv_chain2_free_off' not in pimf.INJECTED:
            # F4 twenty-first milestone (OBSERVED ipl:boot/0 61311, HELD
            # 0cda 0cdb 0d52 0cf1-0cf9): a REFo to a REFo to the MHOOKed
            # variable: the first REFo's cell onto R19 (0cf9: {VECT0x, R19}
            # into it, R19 := {REFo, cell}), the second kept.  Injection
            # 'gbv_chain2_free_off'
            from guards import free_refo
            # The link is R19's word as it stands (F4 thirty-third milestone,
            # OBSERVED ipl:boot/0 13395190, R19 a VECT1o: 0cf9 writes it
            # unstamped; 61311's was VECT0x already).  Injection
            # 'gbv_chain2_head_stamp' (the old VECT0x)
            if 'gbv_chain2_head_stamp' in pimf.INJECTED:
                free_refo(m, refs[0], REF, head_tag=pimf.VECT0x)
            else:
                free_refo(m, refs[0], REF)
        return bind_mhook(m, var, refs, value, h)
    # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 13479029, get_value,
    # HELD 51 words 38b8 0cda 0cdb 0d52 0cf1-0cf5 0cf8 0cf9 38b9 .. 0a08 ..
    # 0b20-0b24): get_value runs the same S-stage walk (0cf8 / 0cf9), the
    # first cell freed as get_bound_value's, when the chain is A[x]'s
    # (A[y]'s is freed by unify's gv_hook_chain_free, 0e3d / 0e3e, before
    # this: y_side).  Injection
    # 'gv_hook_chain2_free_off' (get_bound_value only, as before)
    if len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
            and (m.name == 'get_bound_value' or m.name == 'get_value' and not y_side
                 and 'gv_hook_chain2_free_off' not in pimf.INJECTED
                 # (get_atom the same: OBSERVED ipl:boot/0 13479159, HELD
                 # 47 words 3818 3819 0cda 0cdb 0d52 0cf1-0cf5 0cf8 0cf9 381a
                 # 0c00 0c01 0c26 09fa .. 0b24; injection
                 # 'gat_hook_chain2_free_off')
                 or m.name.startswith('get_atom') and 'gat_hook_chain2_free_off' not in pimf.INJECTED) \
            and 'gbv_hook_chain2_free_off' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 72072): a REFo to
        # a REFo to a HOOKed variable: the first cell freed (0cf8 / 0cf9:
        # the cell := R19's word as it stands, 12:.. at 72594, so not
        # stamped; R19 := {REFo, cell}).  Injection 'gbv_hook_chain2_free_off'
        from guards import free_refo
        free_refo(m, refs[0], REF)
    # F4 fifth milestone (SYNTHETIC probes on the held words, boot0 71:
    # get_value / get_bound_value on a variable with 2 and 3 goals hooked,
    # through a REFo and a REFx; f4_arms gv_wake2_*): the goals hooked are
    # a chain through cell 15 ({HOOKx, the next older}, the oldest's nil,
    # as suspend's 1c73-1c86 lays it), woken newest first (0b20-0b23,
    # 4d1a-4d1e per goal: cell 15 := R14, R14 := {HOOKo, g}), so the
    # oldest ends on top of R14 (pimm.py's order too); the cell := the
    # value with its MRB on when the chain has an MRB on (a REFx or a
    # HOOKx: 09fc / 0c84 write INTx), as it stands otherwise (HELD 126)
    gs = []
    g = h[1]
    while True:
        gs.append(g)
        nxt = m.M(g + 15)
        if nxt == pimf.NIL:
            break
        if not multi or nxt[0] & ~1 != HOOK or len(gs) > 4096:
            raise Unreached('get_bound_value: more than one goal hooked (link %s), not run'
                            % fmt(nxt))
        g = nxt[1]
    mixed = mixed_entries_ok(m, gs)
    for g in gs:
        if not same_entry(m, m.M(g + 13), m.R(0x12)) and not mixed \
                and not other_entry_ok(m, g, len(gs), gs):
            raise Unreached('get_bound_value: the woken goal\'s priority %s, the current %s: not run'
                            % (fmt(m.M(g + 13)), fmt(m.R(0x12))))
    shared = any(r[0] == REFx for r in refs) or h[0] == HOOKx and hookx_marks
    m.setM(var[1], (value[0] | 1, value[1]) if shared and value[0] < 0x20 and value[0] != UNDF
           and 'hook_chain_mark_off' not in pimf.INJECTED else value)
    for g in (gs[::-1] if 'hook_chain_reverse' in pimf.INJECTED else gs):
        wake(m, g)


def same_entry(m, p, c):
    """the woken goal's priority p takes the current goal's stack entry
    (4d1a-4d1e: 4d1c compares the two entries, gseb + (prio >> gsesh) * 4,
    not the priorities; F4 twenty-second milestone, OBSERVED ipl:boot/0
    68255, fffff000 against ffffffff: 4d1d / 4d1e onto R14, as an equal
    priority).  Injection 'wake_same_entry_off' (the old equality)"""
    if p == c:
        return True
    if 'wake_same_entry_off' in pimf.INJECTED or p[0] != c[0]:
        return False
    return pimf.prio_entry(m, p[1]) == pimf.prio_entry(m, c[1])


def chain_kinds(m, h):
    """the set {'mhook_any'} when the hook chain from h holds an MHOOK
    block anywhere (a record's cell 15 {MHOOK, b}), else empty"""
    w = h
    n = 0
    while w[0] & ~1 == HOOK and n < 4096:
        w = m.M(w[1] + 15)
        n += 1
    return {'mhook_any'} if w[0] == MHOOK else set()


def bind_mhook(m, var, refs, value, h):
    """F4 sixth milestone: the wake of a chain holding MHOOK blocks (the
    two-noting suspend's form, heap.suspend_multi; SYNTHETIC probes on the
    held words at boot0 71, f4_arms gv_mh*: 0a03 / 09fc bind, then 0a28 ->
    0aa9-0b1f per block, 0a24 -> 0b20-0b24 per record).  The chain is
    walked from the head: a record {HOOKo/x, g} as the one-noting chain
    (next: its cell 15); a block {MHOOK, b} (next: its cell 1): every
    other block of b's ring, in ring order from b's cell 3, is taken off
    its own variable, which gets that block's older chain as stored (nil:
    {UNDF, 0}, 0af7 / 0af8; a hook or an MHOOK: the word, 0ae4 / 0aef,
    and an MHOOK's block's cell 0 := {DREF, the variable}, 0b0f) and the
    block freed onto (10 : 4) ([10 : 4] := {VECT0x, block}, the block's
    cell 0 := the old head word; 33a4-33b8); then b freed; R17 := b's
    cell 2 (0ac1); then b's goal woken (4d1a-4d1e).  A ring block not at
    its variable's head (cell 0 {MHOOK, newer}) stops ref/pu (0ab8 select
    d): raised.  The value's MRB as the one-noting chain's.  Injections
    'mhook_wake_off', 'mhook_unlink_off', 'mhook_free_off'"""
    items = []
    w = h
    while w != pimf.NIL:
        if w[0] & ~1 == HOOK:
            items.append(('rec', w[1], w[1]))
            w = m.M(w[1] + 15)
        elif w[0] == MHOOK:
            g = m.M(w[1] + 2)
            if g[0] != HOOK:
                raise Unreached('get_bound_value: an MHOOK block\'s goal %s, not run' % fmt(g))
            items.append(('blk', w[1], g[1]))
            w = m.M(w[1] + 1)
        else:
            raise Unreached('get_bound_value: a hook chain link %s, not run' % fmt(w))
        if len(items) > 4096:
            raise Unreached('get_bound_value: a hook chain past 4096')
    gs = list(dict.fromkeys(x[2] for x in items))
    lone = 'mhook_other_entry_off' not in pimf.INJECTED
    for _k, _b, g in items:
        # (a goal of another stack entry, as the one-noting chain's: F4
        # thirty-third milestone, OBSERVED ipl:boot/0 199332660; injection
        # 'mhook_other_entry_off')
        if not same_entry(m, m.M(g + 13), m.R(0x12)) and not (
                lone and (other_entry_ok(m, g, len(gs), gs) or mixed_entries_ok(m, gs))):
            raise Unreached('get_bound_value: the woken goal\'s priority %s, the current %s: not run'
                            % (fmt(m.M(g + 13)), fmt(m.R(0x12))))
    shared = any(r[0] == REFx for r in refs) or h[0] == HOOKx
    m.setM(var[1], (value[0] | 1, value[1]) if shared and value[0] < 0x20 and value[0] != UNDF
           and 'hook_chain_mark_off' not in pimf.INJECTED else value)
    # (the chain re-read after each block's ring is unlinked: F4 thirty-third
    # milestone, OBSERVED ipl:boot/0 199296340, a goal that noted the same
    # variable twice: its second block goes with the ring (0ab8 0ab9) and the
    # chain ends there.  Injection 'mhook_static_walk')
    static = 'mhook_static_walk' in pimf.INJECTED
    w = h
    for k in range(len(items)):
        if static:
            kind, b, g = items[k]
        elif w == pimf.NIL:
            break
        elif w[0] == MHOOK:
            kind, b, g = 'blk', w[1], m.M(w[1] + 2)[1]
        else:
            kind, b, g = 'rec', w[1], w[1]
            w = m.M(w[1] + 15)
        if kind == 'blk':
            ring = []
            o = m.M(b + 3)
            while o != (MHOOK, b):
                if o[0] != MHOOK or len(ring) > 64:
                    raise Unreached('get_bound_value: an MHOOK ring link %s, not run' % fmt(o))
                ring.append(o[1])
                o = m.M(o[1] + 3)
            for ob in ring:
                back = m.M(ob)
                if m.M(ob + 2) != m.M(b + 2):
                    raise Unreached('get_bound_value: a ring of two goals, not run')
                older = m.M(ob + 1)
                # (its older chain a goal record: 199416644, HELD 0ab4 0ab5
                # 0b04; injection 'mhook_mid_record_hook_off')
                if back[0] & ~1 == HOOK and (older == pimf.NIL or older[0] == MHOOK
                                             or older[0] & ~1 == HOOK
                                             and 'mhook_mid_record_hook_off' not in pimf.INJECTED) \
                        and 'mhook_mid_record_off' not in pimf.INJECTED:
                    # (the newer one a one-noting goal's record: its link,
                    # cell 15, := this block's older chain (0ab4 / 0ab5, the
                    # immediate 15 where 0ab8's is 1); F4 thirty-third
                    # milestone, OBSERVED ipl:boot/0 199334592.  Injection
                    # 'mhook_mid_record_off')
                    m.setM(back[1] + 15, older)
                    if older[0] == MHOOK:
                        m.setM(older[1], back)
                    free4(m, ob)
                    continue
                if back[0] == MHOOK and older[0] == MHOOK and 'mhook_mid_older_off' not in pimf.INJECTED:
                    # (a block between two: the newer one's older chain := the
                    # older block (0ab9), its cell 0 := {MHOOK, the newer}
                    # (0b0f); F4 thirty-third milestone, OBSERVED ipl:boot/0
                    # 199304198.  Injection 'mhook_mid_older_off')
                    m.setM(back[1] + 1, older)
                    m.setM(older[1], back)
                    free4(m, ob)
                    continue
                # (the older chain a goal record, {HOOKx, g}, the same: 199355756,
                # HELD 0ab8 0ab9 0b04; injection 'mhook_mid_hook_off')
                if back[0] == MHOOK and (older == pimf.NIL or older[0] & ~1 == HOOK
                                         and 'mhook_mid_hook_off' not in pimf.INJECTED) \
                        and 'mhook_mid_unlink_off' not in pimf.INJECTED:
                    # F4 seventh milestone (f4_arms gv_mh_mid; HELD 0ab0's
                    # case row 0ab8 / 0ab9, ref/pu S2_IMM_WRBF at 0ab8): a
                    # ring block not at its variable's head (cell 0 {MHOOK,
                    # newer}) is unlinked from the middle: the newer block's
                    # older chain (cell 1) := this block's (nil); the
                    # variable is left as it is.  An older chain that is a
                    # hook or a block takes the other rows (0ab4 / 0ab6 /
                    # 0aba / 0abc): NOT run
                    m.setM(back[1] + 1, older)
                    free4(m, ob)
                    continue
                if back[0] != DREF:
                    raise Unreached('get_bound_value: a ring block not at its variable\'s head '
                                    '(%s, older chain %s; ref/pu 0ab0\'s other rows), not run'
                                    % (fmt(back), fmt(older)))
                if 'mhook_unlink_off' not in pimf.INJECTED:
                    if older == pimf.NIL:
                        m.setM(back[1], (UNDF, 0))
                    elif older[0] & ~1 == HOOK:
                        m.setM(back[1], older)
                    elif older[0] == MHOOK:
                        m.setM(back[1], older)
                        m.setM(older[1], back)
                    else:
                        raise Unreached('get_bound_value: an older chain %s, not run' % fmt(older))
                free4(m, ob)
            w = m.M(b + 1)
            free4(m, b)
            m.setR(0x17, m.M(b + 2))
        wake(m, g)


VECT0x = 0x11


def free4(m, b):
    """a 4-cell block onto the sized list (10 : 4): the block's cell 0 :=
    the head word as it stood, the head := {VECT0x, block} (33a4-33b8)"""
    if 'mhook_free_off' in pimf.INJECTED:
        return
    head = 0xa0000004
    m.setM(b, m.M(head))
    m.setM(head, (VECT0x, b))


def mark(w):
    """a word with its MRB on (pointers and atoms; tags under 20)"""
    if w[0] < 0x20 and w[0] not in (UNDF, 0):
        return (w[0] | 1, w[1])
    return w


def merger_fp_ok(m, rec):
    """the merger's foster parent C (its record's cell 2) is the goal's, or
    another one that runs.  F4 thirty-third milestone (OBSERVED ipl:boot/0
    191749975, HELD 140 words .. 3d00 3de7-3ded 3d01 .., 3c54 3de8-3ded ..):
    3de8-3ded test C + 1's low 16 bits and go on.  Injection
    'merger_other_fp_off' (the old raise)"""
    c = m.M(rec + 2)
    if c == m.R(0x13):
        return True
    st = m.M(c[1] + 1) if c[0] == pimf.FPREC else None
    return st is not None and st[0] == pimf.INT and not st[1] & 0xffff \
        and 'merger_other_fp_off' not in pimf.INJECTED


def merger_bind(m, strm_mrb, c, v):
    """the merger input cell c ({MGHOK, rec}) unified with the bound value
    v: the get_value's 0842 dispatch to the merger's 3c42-3dxx (u3e
    twelfth step; pimm.Machine.merger_bind, written from u3e_merger.py's
    probes on the held words; HELD 339, 484, 501)"""
    rec = m.M(c)[1]
    if not merger_fp_ok(m, rec):
        raise Unreached('merger: another foster parent (3de7)')
    if strm_mrb:
        # 'strmx' (3e35-3e40): the old input cell := the value MRB on, a
        # new input cell off R19 (HELD 484)
        v = mark(v)
        m.setM(c, v)
        c = m.pop1()
        m.setM(c, (MGHOK, rec))
    if v[0] & ~1 != LIST and 'merger_vect_off' not in pimf.INJECTED:
        import vector
        parts = vector.vector_parts(m, v)
        while parts is not None:
            v = merger_vector(m, c, rec, v, parts)
            if v is None:
                return
            parts = vector.vector_parts(m, v)
    while True:
        if v[0] & ~1 != LIST and 'merger_tail_vect_off' not in pimf.INJECTED:
            # a message list whose tail is a vector (F4 thirty-third
            # milestone, OBSERVED ipl:boot/0 199294484, HELD 342 words ..
            # 3d59 .. 3da3-3db4 ..): the vector arm, as on an input bound to
            # one.  Injection 'merger_tail_vect_off' (the old raise)
            import vector
            parts = vector.vector_parts(m, v)
            if parts is not None:
                v = merger_vector(m, c, rec, v, parts)
                if v is None:
                    return
        if (v[0] & ~1, v[1]) == pimf.NIL and 'merger_vect_first_nil_off' not in pimf.INJECTED:
            # (a vector's first element []: the input closed, 3c00 3c6f ..)
            merger_close(m, (REF, c))
            return
        if v[0] & ~1 != LIST:
            raise Unreached('merger input bound to %s: not run' % fmt(v))
        v = merger_message(m, c, rec, v)
        if v is None:
            return


MERGER_CODE = 0x210         # 3d6d's immediate: the goal's {COD, 210} (decision 11)
MERGER_PRIO = 0xffffffff    # the goal's priority word (4d1a; u3e_merger 'vect2')


def merger_goal(m, a1, a2, fp=None):
    """3d6a-3d78, 4d1a: a goal off R1b {GOAL, 2}, a1, a2, {COD, 210},
    priority ffffffff, R13, pushed on that priority's goal-stack entry
    (merger_vector's docstring)"""
    import shoen
    e, cur = pimf.prio_entry(m, MERGER_PRIO), pimf.prio_entry(m, m.R(0x12)[1])
    other = e == cur and 'merger_vect_push_off' not in pimf.INJECTED
    # (the entry holding goals already: F4 thirty-third milestone, OBSERVED
    # ipl:boot/0 199292852, HELD 150 words .. 4d1a-4d21 3d53 ..: _push_prio's
    # arm, the event bits left.  Injection 'merger_push_nonempty_off')
    if not other and m.M(e) != pimf.NIL and 'merger_push_nonempty_off' not in pimf.INJECTED:
        other = True
    if not other and (m.s.flags.get('slit_check') or m.s.w1f[1] & pimf.PSTR_HIGH_PRIO
                      or e == cur or m.M(e) != pimf.NIL):
        raise Unreached('merger vector: the goal stack not in the run arm (4d1a-4d2c)')
    a = m.R(0x1b)[1]
    link = m.M(a)
    if link[0] == pimf.ATOM and link != pimf.NIL:
        raise Unreached('merger vector: an R1b link %s not run' % fmt(link))
    if link == pimf.NIL:
        pimf.refill_records(m)           # 3350, as elsewhere (INFERENCE here until a run takes it)
    else:
        m.setR(0x1b, link)
    m.setM(a, (pimf.GOAL, 2))
    m.setM(a + 1, a1)
    m.setM(a + 2, a2)
    m.setM(a + 12, (pimf.COD, MERGER_CODE))
    m.setM(a + 13, (pimf.INT, MERGER_PRIO))
    # 3d75-3d78 / 3d79-3d7f: under the merger's foster parent C; another one
    # than R13 is charged instead of R15 / R16 (C + 3 + 1, C + 6 - 1; F4
    # thirty-third milestone, OBSERVED ipl:boot/0 199308483.  Injection
    # 'merger_goal_fp_off')
    own = fp is None or fp == m.R(0x13) or 'merger_goal_fp_off' in pimf.INJECTED
    m.setM(a + 14, m.R(0x13) if own else fp)
    if other:
        shoen._push_prio(m, a)
    else:
        m.setM(a + 15, m.M(e))
        m.setM(e, (HOOK, a))
        pimf.link_entry(m, e, cur)
    if not own:
        for k, d in ((3, 1), (6, -1)):
            t, v = m.M(fp[1] + k)
            m.setM(fp[1] + k, (t, (v + d) & pimf.M32))
        return
    crr = m.R(0x15)
    m.setR(0x15, (crr[0], (crr[1] - 1) & pimf.M32))
    m.setR(0x16, (pimf.INT, m.R(0x16)[1] + 1))


def merger_vector(m, c, rec, v, parts):
    """F4 sixth milestone, decision 11 (OBSERVED on the held words at boot0's
    instruction 257, f4_count, 136 words: 3c42 .. 3c08 -> 3da3-3db1,
    3d66-3d78, 4d1a-4d2c, 3d53 .. 3d09 -> 3c43 .. 3cca): the input c bound
    to a vector of n (MRB off).  From the last element down to the second:
    a new input cell off R19 {MGHOK, rec} and a goal off R1b
    {GOAL, 2}, a1 the element's word (a REFo), a2 {REFo, the new input},
    {COD, 210}, priority ffffffff, R13, pushed on that priority's goal-stack
    entry as enqueue_goal_with_priority's run arm does (hpr, the entry
    links, pstr bit 16, slit_check; crr - 1, R16 + 1); the record's count
    + n - 1; then the first element goes to the input c itself (the
    variable arm: an unbound variable := {REFo, c}); R03 := {the vector's
    tag, 0}.  Only n = 2 with REFo elements and an unbound first one is
    run; the rest raise.  Injection 'merger_vect_off' (the old raise)."""
    base, n = parts
    # (n 3: F4 thirty-third milestone, OBSERVED ipl:boot/0 191745124, HELD
    # 160 words, the element loop 3dac-3db4 run twice; injection
    # 'merger_vect3_off')
    # (n 6, MRB off: 199298875, HELD 352 words; injection 'merger_vect_n_off')
    if v[0] & 1 or n != 2 and (n != 3 or 'merger_vect3_off' in pimf.INJECTED) \
            and (not 4 <= n <= 7 or 'merger_vect_n_off' in pimf.INJECTED):
        raise Unreached('merger input bound to %s (n %d): only a VECT2o run' % (fmt(v), n))
    for i in range(n - 1, 0, -1):
        e = m.M(base + i)
        # (a value held directly the same: 200190758, a VECT2o; injection
        # 'merger_vect_elem_value_off')
        if e[0] != REF and (e[0] & 1 or not LIST <= e[0] < 0x20 or e[0] == UNDF
                            or 'merger_vect_elem_value_off' in pimf.INJECTED):
            raise Unreached('merger vector: element %s not a REFo, not run' % fmt(e))
    e0 = m.M(base)
    kind, t, refs = chain_end(m, e0)
    # (a REFo to a LISTo: F4 thirty-third milestone, OBSERVED ipl:boot/0
    # 191747941, HELD 190 words .. 3dbc 3dbd 3d87 .. 0dfb 3d88 3d89 3dbe
    # 3d09 3c43 ..: after the loop the first element's cell is freed
    # ({VECT1o, cell}) and its list goes on as the input's next value;
    # injection 'merger_vect_first_list_off')
    first_list = kind == 'value' and e0[0] == REF and len(refs) == 1 and t[0] == LIST \
        and 'merger_vect_first_list_off' not in pimf.INJECTED
    if e0[0] == REF and len(refs) == 1 and t == pimf.NIL and 'merger_vect_first_nil_off' not in pimf.INJECTED:
        # (a REFo to []: its cell freed, then the input closed; F4
        # thirty-third milestone, OBSERVED ipl:boot/0 199341645, HELD 150
        # words .. 0df6 0e02 0dfb .. 3c6f 3e53 3c70-3c72 ..  Injection
        # 'merger_vect_first_nil_off')
        first_list = True
    elif kind == 'value' and e0[0] == REF and len(refs) == 1 and VECT1o <= t[0] <= VECT1o + 10 \
            and not t[0] & 1 and 'merger_vect_first_vect_off' not in pimf.INJECTED:
        # (a REFo to a short vector: its cell freed, the vector the input's
        # next value; 199506242, HELD 209 words.  Injection
        # 'merger_vect_first_vect_off')
        first_list = True
    elif e0[0] == LIST and 'merger_vect_first_direct_off' not in pimf.INJECTED:
        # (a LISTo held directly: the input's next value, nothing freed;
        # 199331908.  Injection 'merger_vect_first_direct_off')
        first_list, t = True, e0
    if first_list:
        if t[0] == LIST:
            reuse_list_check(m, t)
    elif e0[0] != REF or kind != 'var' or m.M(t[1])[0] != UNDF:
        raise Unreached('merger vector: the first element %s (%s) not run' % (fmt(e0), kind))
    e, cur = pimf.prio_entry(m, MERGER_PRIO), pimf.prio_entry(m, m.R(0x12)[1])
    # F4 fourteenth milestone (OBSERVED, ipl:boot/0 385, 108 held words):
    # priority ffffffff is the current one (R12): 4d1c's compare equal,
    # the goal pushed on R14 (shoen._push_prio's same-entry arm).  Only
    # that arm and the run arm are admitted.  Injection
    # 'merger_vect_push_off' (the old raise)
    other = e == cur and 'merger_vect_push_off' not in pimf.INJECTED
    # (the entry holding goals already: F4 thirty-third milestone, OBSERVED
    # ipl:boot/0 199292852, HELD 150 words .. 4d1a-4d21 3d53 ..: _push_prio's
    # arm, the event bits left.  Injection 'merger_push_nonempty_off')
    if not other and m.M(e) != pimf.NIL and 'merger_push_nonempty_off' not in pimf.INJECTED:
        other = True
    if not other and (m.s.flags.get('slit_check') or m.s.w1f[1] & pimf.PSTR_HIGH_PRIO
                      or e == cur or m.M(e) != pimf.NIL):
        raise Unreached('merger vector: the goal stack not in the run arm (4d1a-4d2c)')
    for i in range(n - 1, 0, -1):
        c2 = m.pop1()
        m.setM(c2, (MGHOK, rec))
        merger_goal(m, m.M(base + i), (REF, c2), m.M(rec + 2))
    k = m.M(rec + 1)
    m.setM(rec + 1, (k[0], k[1] + n - 1))
    if first_list:
        if e0[0] == REF:
            free_refo(m, e0, VECT1o)
        m.setR(3, (v[0], 0))
        return t
    m.setM(t[1], (REF, c))
    m.setR(3, (v[0], 0))
    return None


def reuse_tail_bound(cdr, kind, t, refs):
    """the reuse arm's tail followed (F4 twenty-eighth milestone): one REFo
    to a bound LISTo (MRB off), the next message.  Other bound tails (a
    longer chain, a LISTx, a vector) are NOT run.  A LISTo held in the cons
    itself (F4 thirty-third milestone, OBSERVED ipl:boot/0 191143233, HELD
    134 words: 3d00-3d0d .. 3d65 3d09 twice, nothing freed between): the
    next message too; injection 'merger_tail_list_off'"""
    if not refs and cdr[0] == LIST and 'merger_tail_list_off' not in pimf.INJECTED:
        return True
    if not refs and VECT1o <= cdr[0] <= VECT1o + 10 and not cdr[0] & 1 \
            and 'merger_tail_vect_off' not in pimf.INJECTED:
        return True             # (a short vector there: merger_bind)
    if kind == 'value' and cdr[0] == REF and len(refs) == 1 and VECT1o <= t[0] <= VECT1o + 10 \
            and not t[0] & 1 and 'merger_tail_refvect_off' not in pimf.INJECTED:
        return True             # (through one REFo: OBSERVED 199348835, HELD 353 words .. 0e0a 0dfb ..)
    return (kind == 'value' and cdr[0] == REF and len(refs) == 1 and t[0] == LIST
            and 'merger_reuse_loop_off' not in pimf.INJECTED)


def reuse_tail_nil(cdr):
    """the reuse arm's tail [] held in the cons itself: the message is the
    last one (F4 thirty-third milestone, OBSERVED ipl:boot/0 190459021,
    191040858, HELD 98 / 128 words: 3d00-3d0d, 3d63-3d65 the message as any
    other, then 3c43-3c51, 3c00, 3c6f 3e53 3c70-3c82 3c94: merger_close's
    words on the input).  Injection 'merger_tail_nil_off' (the old raise)"""
    return cdr == pimf.NIL and 'merger_tail_nil_off' not in pimf.INJECTED


def reuse_tail_ref_nil(m, cdr):
    """the same [] through one REFo (OBSERVED ipl:boot/0 199279855, HELD 147
    words .. 3d87 3d8a 3cf8 0df6 0e02 0dfb 3d88 3d89 ..): the REFo's cell
    freed ({VECT1o, cell}), as the loop's, before the close.  Injection
    'merger_tail_ref_nil_off' (the old raise)"""
    return cdr[0] == REF and m.M(cdr[1]) == pimf.NIL and 'merger_tail_ref_nil_off' not in pimf.INJECTED


def reuse_list_check(m, v):
    """the reuse arm's refusal, raised before anything is written (F4
    twenty-seventh milestone): walk the message list as merger_message
    will; a tail it does not run raises here, so the stop leaves memory as
    the held words found it"""
    seen = 0
    while True:
        cdr = m.M(v[1] + 1)
        kind, t, refs = chain_end(m, cdr)
        if kind == 'var' and cdr[0] == REF or reuse_tail_nil(cdr) or reuse_tail_ref_nil(m, cdr):
            return
        if not reuse_tail_bound(cdr, kind, t, refs):
            raise Unreached('merger reuse arm: the tail %s (%s) not run' % (fmt(cdr), kind))
        v = t
        if v[0] & ~1 != LIST:
            return
        seen += 1
        if seen > 1 << 20:
            raise Unreached('merger reuse arm: a cycle')


def merger_message(m, c, rec, v):
    """one message, the list v on the input c: the 'listx' arm (3c04 ->
    3d8b-3d97): the car and the cdr cell marked in place, a new cons off
    R1a {car, {REFo, var}} with a new variable off R19 (UNDF, its own
    address), the record's output := {REFo, var}, the old output bound to
    the new cons; the input's tail variable := {REFx, c} (HELD 339, 484).
    The 'reuse' arm (a LISTo, 3d01-3d0c): the cons itself is the output's
    new cons, its cdr := {REFo, var}, the tail variable := {REFo, c}
    (HELD 339, 484, 501, ...: u3e's trajectory since F1's close; its new
    variable the cell free_merger_refs gave back when the input was
    reached through one, else R19's head)."""
    cons = v[1]
    cdr = m.M(cons + 1)
    if not (v[0] & 1):
        kind, t, refs = chain_end(m, cdr)
        loop = reuse_tail_bound(cdr, kind, t, refs)
        ref_nil = reuse_tail_ref_nil(m, cdr)
        last = reuse_tail_nil(cdr) or ref_nil
        if not last and not loop and (kind != 'var' or cdr[0] != REF):
            raise Unreached('merger reuse arm: the tail %s (%s) not run' % (fmt(cdr), kind))
        var = m.pop1()
        m.setM(var, (UNDF, var))
        m.setM(cons + 1, (REF, var))
        old = m.M(rec)
        m.setM(rec, (REF, var))
        merger_output(m, old, (LIST, cons), rec)
        if last:
            if ref_nil:
                free_refo(m, cdr, VECT1o)
            merger_close(m, (REF, c))
            return None
        if loop:
            # F4 twenty-eighth milestone (OBSERVED, ipl:boot/0 13476457,
            # get_bound_value, HELD 159 words: 3d01-3d0c, 3d0e-3d64, then
            # 3d87 -> 0df6 0e08 0dfb, 3d88 3d89 3d65 3d09 -> 3c43 again):
            # the old cdr is one REFo to a bound LISTo, the next message.
            # Its cell is freed onto R19 ({VECT1o, cell}, the cell := R19's
            # word, 0dfb; the single-reference collection), and the loop
            # takes the next cons through the same arm, so that cell is the
            # next pass's new variable (3d01's pop).  Injections
            # 'merger_reuse_loop_off' (the old raise),
            # 'merger_reuse_loop_keep' (the cell not freed)
            if refs and 'merger_reuse_loop_keep' not in pimf.INJECTED:
                free_refo(m, cdr, VECT1o)
            return t
        m.setM(t[1], (REF, c))
        return None
    car = mark(m.M(cons))
    if car != m.M(cons):
        m.setM(cons, car)
    if mark(cdr) != cdr and cdr != pimf.NIL:        # ([] as it is, 3e02: 199944893)
        m.setM(cons + 1, mark(cdr))
    new = m.pop2()
    var = m.pop1()
    m.setM(var, (UNDF, var))
    m.setM(new, car)
    m.setM(new + 1, (REF, var))
    old = m.M(rec)
    m.setM(rec, (REF, var))
    merger_output(m, old, (LIST, new), rec)
    kind, t, refs = chain_end(m, mark(cdr))
    if cdr[0] & ~1 == LIST and 'merger_x_tail_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199944893, HELD 305
        # words .. 3d98 3df6 3df7 3e08 3d99 3d9a 3c43 ..): the next message
        # in the cons itself, marked too.  Injection 'merger_x_tail_off'
        return mark(cdr)
    if cdr == pimf.NIL and 'merger_x_tail_off' not in pimf.INJECTED:
        # (3d98 .. 3e02: the end: the input closed)
        merger_close(m, (REF, c))
        return None
    if kind != 'var':
        raise Unreached('merger: the input\'s tail %s (%s) not run' % (fmt(t), kind))
    m.setM(t[1], (REFx, c))
    return None


MERGER_FREE5 = 0xa0000005     # (10 : 5): the list the closed record goes on (OBSERVED, 33a6-33b8 at boot0 1753; the address field not decoded)


def merger_close(m, ref):
    """F4 fourteenth milestone (OBSERVED, ipl:boot0 1753, get_nil on a
    merger input through one REFo, 119 held words: 3830-3832 -> 0c02 ..
    3c42-3c51, 3c00, 3c6f -> 3e53, 3c70-3c82, 33a6-33b8, 3d80 -> 0df6 ->
    0e12, 3c96 -> 09fa .. 0a33): the input closed with [] (VPIM
    f_MergerInputClose / PDSS merger close: the input count - 1, the
    output closed with [] when it reaches 0):
      the input cell goes back on R19 (3e53: the cell := R19's word, R19
        := {VECT1o, cell}, as free_merger_refs);
      the record's count (cell 1, {GOAL, k}) - 1 (3c72-3c76);
      at 0: R16 - 1 (3c79-3c7a, MERGERS_IN_R16's other half), the record's
        cell 1 := its cell 0 (the output) and the record freed onto
        (10 : 5) (3c7b-3c7d, 33a6-33b8: cell 0 := the head word, the head
        := {VECT0x, rec}); the output bound to [] (3c80 -> 3d80 -> 3c96 ->
        09fa), its hooked goals woken as get_bound_value's (bind_hook /
        bind_mhook: OBSERVED here an MHOOK ring, 0aa9-0b1f).
    The output arm for an unbound variable (the output := [] directly) is
    NOT observed (1753's output was hooked).
    Only the count reaching 0 is run; another foster parent (3c4d's
    compare with R13), a count above 1, the slit / istr arm: raise.
    Injection 'merger_close_off' (the old raise), 'merger_close_r16_off'"""
    c = ref[1]
    rec = m.M(c)[1]
    if not merger_fp_ok(m, rec):
        raise Unreached('merger close: another foster parent (3de7)')
    k = m.M(rec + 1)
    if k[1] > 1 and 'merger_close_k_off' not in pimf.INJECTED:
        # F4 nineteenth milestone (OBSERVED, ipl:boot/0 4597, get_value 0, 1
        # at 210 with A0 a REFo to [] and A1 a REFo to a merger input, HELD
        # 37 words .. 3c6f 3e53 3c70-3c72 3c75 3c76 3c8b): a count above 1:
        # the input cell freed (3e53, {VECT1o, cell}), the count - 1 (3c76),
        # and nothing more: the record and the output stay.  Injection
        # 'merger_close_k_off' (raised again)
        free_refo(m, ref, VECT1o)
        m.setM(rec + 1, (k[0], k[1] - 1))
        return
    if k[1] != 1:
        raise Unreached('merger close: the count %s (above 1: the record kept), not run' % fmt(k))
    free_refo(m, ref, VECT1o)
    m.setM(rec + 1, (k[0], 0))
    if 'merger_close_r16_off' not in pimf.INJECTED:
        m.setR(0x16, (pimf.INT, (m.R(0x16)[1] - 1) & pimf.M32))
    out = m.M(rec)
    m.setM(rec + 1, out)
    head = m.M(MERGER_FREE5)
    m.setM(rec, head)
    m.setM(MERGER_FREE5, (VECT0x, rec))
    kind, o, refs = chain_end(m, out)
    if kind == 'var':
        m.setM(o[1], pimf.NIL)
    elif kind == 'hook':
        if len(refs) > 1 and all(r[0] == REF for r in refs) and 'merger_close_chain3_off' not in pimf.INJECTED:
            # (every cell but the last freed in order, 0df7: 199517841,
            # twice, 199715280, once; injection 'merger_close_chain3_off')
            for r in refs[:-1]:
                free_refo(m, r, VECT1o)
            refs = refs[-1:]
        bind_hook(m, o, refs, pimf.NIL)
    elif kind == 'merger' and all(r[0] == REF for r in refs) and 'merger_close_merger_off' not in pimf.INJECTED:
        # (the output another merger's input: that one closed in turn, the
        # REFo cells before it freed, 0df7; F4 thirty-third milestone,
        # OBSERVED ipl:boot/0 199389921, HELD 139 words, two mergers deep.
        # Injection 'merger_close_merger_off')
        for r in refs[:-1]:
            free_refo(m, r, VECT1o)
        merger_close(m, o)
    else:
        raise Unreached('merger close: the output %s (%s), not run' % (fmt(o), kind))


def merger_output(m, out, w, rec=None):
    """the merger's old output bound to w: an unbound variable written; one
    goals wait on ({HOOKo, goal}) written and the goal woken onto R14
    (HELD 484)"""
    kind, o, refs = chain_end(m, out)
    if kind in ('var', 'hook') and len(refs) > 1 and all(r[0] == REF for r in refs) \
            and 'merger_out_chain_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199460935, the old
        # output two REFo from its hooked variable, HELD 107 words .. 0df6
        # 0e00 0df7-0dfa 0e12 ..; 199465890, three): every cell of the chain
        # but the last freed in order ({VECT1o, cell}).  An unbound variable
        # at the end the same (the walk is before the case).  Injection
        # 'merger_out_chain_off'
        for r in refs[:-1]:
            free_refo(m, r, VECT1o)
        refs = refs[-1:]
    if kind == 'var':
        m.setM(o[1], w)
        return
    g = m.M(o[1])
    if kind == 'hook' and g[0] == MHOOK and o[0] == REF and len(refs) == 1 \
            and 'merger_out_mhook_off' not in pimf.INJECTED:
        # F4 seventeenth milestone (ipl:boot/0 3004, get_bound_value on a
        # merger input, HELD 138 words: 3d35-3d59 bind the old output,
        # 0a57-0b1f the MHOOK ring's wake, as get_bound_value's
        # bind_mhook): an output variable with goals hooked through an
        # MHOOK ring, reached through one REFo, takes the new list and its
        # goals are woken as bind_mhook wakes them.  Injection
        # 'merger_out_mhook_off' (raised again)
        bind_hook(m, o, refs, w)
        return
    # (a HOOKx too: F4 twenty-third milestone, OBSERVED MODEL-STARTED
    # f4_segments 1282 / 2023; injection 'merger_out_hookx_off')
    if kind == 'merger' and len(refs) == 1 and o[0] == REF \
            and 'merger_out_merger1_off' not in pimf.INJECTED:
        # (reached through one REFo: nothing freed; OBSERVED ipl:boot/0
        # 199346343, HELD 131 words.  Injection 'merger_out_merger1_off')
        merger_goal(m, w, o, rec and m.M(rec + 2))
        return
    if kind == 'merger' and len(refs) == 2 and refs[0][0] == REF and o[0] == REF \
            and 'merger_out_merger_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 191746458, HELD 336
        # words: 3d38 3d39 3d46-3d4e, 3d6a-3d78, 4d1a): the output is itself
        # a merger's input: a goal at {COD, 210} is made as merger_vector's,
        # a1 the new cons, a2 the input, so the unify happens later; the
        # first reference's cell is freed (0df7, {VECT1o, cell}).  INFERENCE
        # (one case).  Injection 'merger_out_merger_off' (the old raise)
        free_refo(m, refs[0], VECT1o)
        merger_goal(m, w, o, rec and m.M(rec + 2))
        return
    if kind == 'hook' and o[0] == REFx and len(refs) == 1 and g[0] & ~1 == HOOK \
            and 'merger_out_refx_off' not in pimf.INJECTED:
        # MC-F4 (2027-01-01; MODEL-STARTED, census 201050380, 57 segments,
        # HELD 105 words .. 3d34 3d35 3d42 3d43 3d59 0a57 0a58 0a44 0a56
        # 0b20-0b23 4d1a ..): the old output reached through one REFx to a
        # hooked variable: the variable := the new list with its MRB on
        # (05:..), its goals woken as get_bound_value's (bind_hook, the
        # shared form).  INFERENCE.  Injection 'merger_out_refx_off'
        bind_hook(m, o, refs, w)
        return
    if kind != 'hook' or o[0] != REF or not (g[0] == HOOK or g[0] == HOOK | 1
                                             and 'merger_out_hookx_off' not in pimf.INJECTED):
        raise Unreached('merger output %s (%s) not run' % (fmt(o), kind))
    m.setM(o[1], w)
    wake(m, g[1])


def other_entry_ok(m, g, n, gs=None):
    """F4 twenty-second milestone: a single woken goal whose priority takes
    another stack entry than the current goal's, that entry empty and no
    higher entry pending (pstr bit 16 clear): wake() pushes it there.
    F4 twenty-eighth milestone (OBSERVED ipl:boot/0 13477443,
    get_value, HELD 112 words: 0a24 0a2f 0b20-0b23 4d1a .. 4d1f-4d2c
    for the first goal, 4d1f-4d21 for the next two): several goals hooked
    (the one-noting chain), all of one priority whose entry E is another
    than the current one: the first takes E empty (the event arm), the
    rest are pushed on it (4d21 returns).  Goals of different entries NOT
    run.  Injection 'wake_many_other_off' (the old raise)"""
    if 'wake_other_entry_off' in pimf.INJECTED:
        return False
    if n != 1:
        if not gs or 'wake_many_other_off' in pimf.INJECTED:
            return False
        es = {pimf.prio_entry(m, m.M(x + 13)[1]) for x in gs}
        if len(es) != 1:
            return False
    e = pimf.prio_entry(m, m.M(g + 13)[1])
    if m.M(e)[0] == HOOK and 'wake_nonempty_off' not in pimf.INJECTED:
        return True         # a non-empty entry: wake() pushes onto it (4d20 / 4d21)
    return m.M(e) == pimf.NIL and pimf.entry_links_ok(m, e, pimf.prio_entry(m, m.R(0x12)[1]))


def mixed_entries_ok(m, gs):
    """F4 twenty-ninth milestone (OBSERVED ipl:boot/0 19303640, get_value,
    HELD 110 words: 0a24 0a2f 0b20-0b23 4d1a .. 4d1c 4d1d 4d1e 0b24 for the
    first goal, 4d1c 4d1d 4d1f-4d22 4d24 4d25 4d2a-4d2c for the second,
    4d1c 4d1d 4d1f-4d21 for the third): a hook chain whose goals take
    different stack entries.  Each goal takes 4d1c's compare on its own
    (the current entry C against its own), in chain order: a goal of C
    goes onto R14 (4d1e); a goal of another entry E is pushed on E's stack
    (4d1f-4d21), and the first onto an empty E with no higher entry pending
    (pstr bit 16 clear) takes the event arm (4d22-4d2c), which sets bit 16
    (wake()).  The chain met: C, E, E (E empty).  HELD for that shape;
    INFERENCE for other orders of the same three cases, since each goal's
    path depends only on the entries as the goals before it left them.  A
    second empty entry after the event arm (bit 16 set) is NOT run (no
    held words on it): False, and the run raises as before.  -> True when
    the chain holds goals of at least two entries (C among them, or two
    others) and every goal's wake is one of those three cases.  Injection
    'wake_mixed_off' (the old raise)"""
    c = m.R(0x12)
    if len(gs) < 2:
        return False
    ce = pimf.prio_entry(m, c[1])
    es = [None if same_entry(m, m.M(g + 13), c) else pimf.prio_entry(m, m.M(g + 13)[1]) for g in gs]
    if len(set(es)) < 2 or ce in es:
        return False
    filled = set()
    high = m.s.w1f[1] & pimf.PSTR_HIGH_PRIO
    for e in es:
        if e is None:
            continue
        if e in filled or m.M(e)[0] == HOOK:
            filled.add(e)
            continue
        below = e < ce and 'entry_below_event' not in pimf.INJECTED
        if m.M(e) != pimf.NIL or high and not below:
            return False
        filled.add(e)
        high = high or not below
    return 'wake_mixed_off' not in pimf.INJECTED


def wake(m, g):
    """the goal record g, suspended, goes back on R14 (its link := R14,
    R14 := {HOOKo, g}; HELD 484).  F4 twenty-second milestone (OBSERVED
    ipl:boot/0 68380, get_bound_value, HELD 48 words .. 0b20-0b23 4d1a
    4d38-4d3e 4d1b 4d3a-4d3e 4d1c 4d1d 4d1f-4d22 4d24 4d25 4d2a-4d2c 0b24):
    a priority of another entry E (gseb + (prio >> gsesh) * 4) than the
    current goal's C: onto E's stack as enqueue_goal_with_priority's run
    arm (4d1f-4d21 [E] := {HOOKo, g}, cell 15 := E's old top, nil; then
    pimf.link_entry).  An E above C only with no higher entry pending
    (other_entry_ok).  Injection
    'wake_other_entry_off' (the old raise)"""
    p, c = m.M(g + 13), m.R(0x12)
    if not same_entry(m, p, c):
        e, ce = pimf.prio_entry(m, p[1]), pimf.prio_entry(m, c[1])
        old = m.M(e)
        m.setM(g + 15, old)
        m.setM(e, (HOOK, g))
        if old != pimf.NIL:
            # (OBSERVED ipl:boot/0 68503, HELD 4d1f-4d21: E's stack not
            # empty: pushed, 4d21 returns; no event, no links.  Injection
            # 'wake_nonempty_off')
            return
        pimf.link_entry(m, e, ce)
        return
    m.setM(g + 15, m.R(0x14))
    m.setR(0x14, (HOOK, g))


@routine('get_value', 'get_bound_value')
def get_value_38a0(m):
    """unify A[x] with A[y]: an unbound variable takes the other side's
    value (HELD 48, 160, 430, 448), or the last REF before a merger's
    input cell (HELD 168, 525)"""
    unify(m, m.A(m.x), m.A(m.y))


@routine('get_nil')
def get_nil_3820(m):
    """A[x] one REFo to an unbound variable: the variable := nil, MRB off
    (3820-3821, 2 words; F4 fourth milestone, OBSERVED MODEL-STARTED:
    193113382, 200690702 and 2 more; PDSS emulate.c KL1B_GET_NIL's UNDEF
    arm, SetAll(var, ATOM, NIL, Mrbof(reg)), the register's MRB off here:
    the same).  Nil itself, another value (the fail), a hooked variable, a
    merger, a REFx: NOT run"""
    kind, w, refs = chain_end(m, m.A(m.x))
    if kind == 'merger' and len(refs) == 1 and refs[0][0] == REF \
            and 'merger_close_off' not in pimf.INJECTED:
        return merger_close(m, w)
    if kind == 'merger' and len(refs) == 1 and refs[0][0] == REFx \
            and 'get_nil_merger_refx_off' not in pimf.INJECTED:
        # (through a REFx: the old input cell := [] MRB on, a new input
        # closed, 3e35-3e40; F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199394764, HELD 44 words.  Injection 'get_nil_merger_refx_off')
        return merger_bind(m, True, w[1], pimf.NIL)
    if kind == 'merger' and len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REFx \
            and 'get_nil_merger_refo_refx_off' not in pimf.INJECTED:
        # (a REFo then a REFx: MC-F4 2027-01-01, MODEL-STARTED census
        # 201090176 and 40 more segments, HELD 99 words 3834 0cd4 0cd5 0cd7
        # 0d72 3835 0c02 .. 3e35-3e40 ..: the first cell kept, then as
        # through the REFx alone.  INFERENCE.  Injection
        # 'get_nil_merger_refo_refx_off')
        return merger_bind(m, True, w[1], pimf.NIL)
    if kind == 'merger' and len(refs) == 2 and refs[0][0] == REFx and refs[1][0] == REF \
            and 'get_nil_merger_refx_refo_off' not in pimf.INJECTED:
        # (a REFx then a REFo: the same, nothing freed; census 200726965,
        # 193109474, HELD 44 words 3834 0cd4 0cd5 0cd7 0d72 .. 3e35-3e40 ..
        # 3c70.  INFERENCE.  Injection 'get_nil_merger_refx_refo_off')
        return merger_bind(m, True, w[1], pimf.NIL)
    if kind == 'value' and (w[0] & ~1, w[1]) == pimf.NIL and (not refs or refs[0][0] == REFx and len(refs) == 1) \
            and 'get_nil_nil_off' not in pimf.INJECTED:
        # ([] already: nothing; 199394770, a REFx to it, HELD 10 words 3834
        # 0cd4 0cd5 0cd7 0d65 3835 0c02 0c03 0c20 0c16.  Injection
        # 'get_nil_nil_off')
        return
    if kind == 'merger' and len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
            and 'get_nil_merger2_off' not in pimf.INJECTED:
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 66762, 35 held
        # words 3838 0cda 0cdb 0d52 0cf1-0cf5 0cf8 0cf9 3839 0c02 .. 3e53
        # 3c70-3c76 3c8b): a merger input through two REFo.  The first cell
        # goes on R19 under the REFo's own tag (0cf8 / 0cf9, as the guards'
        # col_free), then the input is closed through the second as through
        # one (merger_close; here a count above 1).  Injection
        # 'get_nil_merger2_off'
        free_refo(m, refs[0])
        return merger_close(m, w)
    if kind == 'hook' and len(refs) == 1 and refs[0][0] == REF \
            and 'get_nil_hook_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 21290, 40 held
        # words): a hooked variable through one REFo, bound to nil and its
        # goal woken, as get_integer's (bind_hook).  Injection
        # 'get_nil_hook_off'
        return bind_hook(m, w, refs, pimf.NIL)
    if kind == 'hook' and len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
            and 'get_nil_hook2_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 191040846, HELD 46
        # words 3838 0cda 0cdb 0d52 0cf1-0cf5 0cf8 0cf9 3839 0c02 0c03 0c26
        # 09fa ..): a hooked variable through two REFo: the first cell on
        # R19 under the REFo's own tag (as the merger's above), then the
        # bind and the wake as through one.  Injection 'get_nil_hook2_off'
        free_refo(m, refs[0])
        return bind_hook(m, w, refs[1:], pimf.NIL)
    if kind == 'var' and len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
            and 'get_nil_chain2_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 191175548, HELD 2
        # words 3820 3821): an unbound variable through two REFo: the bind
        # as through one, nothing freed.  Injection 'get_nil_chain2_off'
        refs = refs[1:]
    if kind == 'var' and tuple(r[0] for r in refs) in ((REFx,), (REF, REFx)) \
            and 'get_nil_refx_var_off' not in pimf.INJECTED:
        # MC-F4 (2027-01-01; MODEL-STARTED, 72 segments: census 201181108
        # through one REFx, 201067144 through a REFo then a REFx; HELD 2
        # words 3824 3825, the REFx row): the variable := [] with its MRB
        # on, nothing freed.  INFERENCE.  Injection 'get_nil_refx_var_off'
        m.setM(w[1], (pimf.NIL[0] | 1, pimf.NIL[1]))
        return
    if kind != 'var' or len(refs) != 1 or refs[0][0] != REF or 'get_nil_off' in pimf.INJECTED:
        raise Unreached('get_nil: %s (%s) through %s, not run' % (fmt(w), kind, [fmt(r) for r in refs]))
    m.setM(w[1], pimf.NIL)
