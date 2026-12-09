"""pimf: get_value / get_bound_value, the body unifier (0802-09d1) and
the merger's unify-time half (3c42-3e..).  See pimf.py for the labels."""
import pimf
from pimf import routine, Unreached, fmt, REF, REFx, UNDF, MGHOK, LIST, HOOK
from state import HOOKx
from guards import sderef, free_refo


def chain_end(m, w):
    """-> (kind, word): 'var' and the REF word to the unbound cell, 'merger'
    and the last REF word before a {MGHOK, ..} cell, or 'value' and the
    value; plus the REF words followed"""
    refs = []
    while w[0] & ~1 == REF:
        c = m.M(w[1])
        refs.append(w)
        if c[0] == UNDF:
            return 'var', w, refs
        if c[0] == MGHOK:
            return 'merger', w, refs
        if c[0] in (HOOK, HOOK | 1):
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
    if m.name == 'get_value' and any(r[0] == REFx for r in refs) and value[0] & ~1 != REF:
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
    if len(refs) != 2 or refs[0][0] != REF:
        raise Unreached('get_value: a chain %s to a merger input not run' % [fmt(r) for r in refs])
    free_refo(m, refs[0], VECT1o)


def unify(m, a, b):
    ka, wa, ra = chain_end(m, a)
    kb, wb, rb = chain_end(m, b)
    for k, r in ((ka, ra), (kb, rb)):
        if k == 'merger' and not any(x[0] == REFx for x in r):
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
        for k, w, r, ko, tag in ((ka, wa, ra, kb, None), (kb, wb, rb, ka, VECT1o)):
            if k == 'value' and ko == 'var' and len(r) == 1 and r[0][0] == REF \
                    and w[0] < 0x20 and not w[0] & 1:
                free_refo(m, r[0], tag)
    if ka == 'var' and kb == 'value':
        bind(m, wa, ra, wb)
    elif kb == 'var' and ka == 'value':
        bind(m, wb, rb, wa)
    elif ka == 'var' and kb == 'merger':
        if any(r[0] == REFx for r in ra):
            raise Unreached('unify: a shared variable to a merger')
        m.setM(wa[1], wb)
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
            bind_hook(m, wb, rb, wa)
    else:
        raise Unreached('unify %s (%s) with %s (%s): not run' % (fmt(a), ka, fmt(b), kb))


def bind_hook(m, var, refs, value):
    """get_bound_value binding a variable with one goal hooked on it (F4
    second milestone, boot0 instruction 126; HELD, 40 words: 0c84 binds,
    0b20-0b23 take the goal off the hook, its link := nil, 4d1a-4d3e
    run (their reading not decoded) and the goal goes on R14 as wake
    does).  Run: a single REFo, {HOOKo, g}, g's link nil (one goal), g's
    cell 13 = R12; other shapes raise.  VPIM's / PDSS's wake-up of the hooked
    goals (resume): the goals go back on the ready queue; the order
    within the queue is the held words'."""
    multi = 'hook_chain_off' not in pimf.INJECTED
    # (a chain of two, REFo -> REFx -> the hook: OBSERVED MODEL-STARTED 920,
    # nothing freed; f4_arms gbv_wake_chain2)
    if not (len(refs) == 1 or multi and len(refs) == 2 and 'hook_chain2_off' not in pimf.INJECTED) \
            or refs[0][0] != REF and not (multi and refs[0][0] == REFx):
        raise Unreached('get_bound_value: a hooked variable through %s, not run'
                        % [fmt(r) for r in refs])
    h = m.M(var[1])
    if h[0] != HOOK and not (multi and h[0] == HOOKx):
        raise Unreached('get_bound_value: the hook %s, not run' % fmt(h))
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
    for g in gs:
        if m.M(g + 13) != m.R(0x12):
            raise Unreached('get_bound_value: the woken goal\'s priority %s, the current %s: not run'
                            % (fmt(m.M(g + 13)), fmt(m.R(0x12))))
    shared = any(r[0] == REFx for r in refs) or h[0] == HOOKx
    m.setM(var[1], (value[0] | 1, value[1]) if shared and value[0] < 0x20 and value[0] != UNDF
           and 'hook_chain_mark_off' not in pimf.INJECTED else value)
    for g in (gs[::-1] if 'hook_chain_reverse' in pimf.INJECTED else gs):
        wake(m, g)


def mark(w):
    """a word with its MRB on (pointers and atoms; tags under 20)"""
    if w[0] < 0x20 and w[0] not in (UNDF, 0):
        return (w[0] | 1, w[1])
    return w


def merger_bind(m, strm_mrb, c, v):
    """the merger input cell c ({MGHOK, rec}) unified with the bound value
    v: the get_value's 0842 dispatch to the merger's 3c42-3dxx (u3e
    twelfth step; pimm.Machine.merger_bind, written from u3e_merger.py's
    probes on the held words; HELD 339, 484, 501)"""
    rec = m.M(c)[1]
    if m.M(rec + 2) != m.R(0x13):
        raise Unreached('merger: another foster parent (3de7)')
    if strm_mrb:
        # 'strmx' (3e35-3e40): the old input cell := the value MRB on, a
        # new input cell off R19 (HELD 484)
        v = mark(v)
        m.setM(c, v)
        c = m.pop1()
        m.setM(c, (MGHOK, rec))
    while True:
        if v[0] & ~1 != LIST:
            raise Unreached('merger input bound to %s: not run' % fmt(v))
        v = merger_message(m, c, rec, v)
        if v is None:
            return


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
        if kind != 'var' or cdr[0] != REF:
            raise Unreached('merger reuse arm: the tail %s (%s) not run' % (fmt(cdr), kind))
        var = m.pop1()
        m.setM(var, (UNDF, var))
        m.setM(cons + 1, (REF, var))
        old = m.M(rec)
        m.setM(rec, (REF, var))
        merger_output(m, old, (LIST, cons))
        m.setM(t[1], (REF, c))
        return None
    car = mark(m.M(cons))
    if car != m.M(cons):
        m.setM(cons, car)
    if mark(cdr) != cdr:
        m.setM(cons + 1, mark(cdr))
    new = m.pop2()
    var = m.pop1()
    m.setM(var, (UNDF, var))
    m.setM(new, car)
    m.setM(new + 1, (REF, var))
    old = m.M(rec)
    m.setM(rec, (REF, var))
    merger_output(m, old, (LIST, new))
    kind, t, refs = chain_end(m, mark(cdr))
    if kind != 'var':
        raise Unreached('merger: the input\'s tail %s (%s) not run' % (fmt(t), kind))
    m.setM(t[1], (REFx, c))
    return None


def merger_output(m, out, w):
    """the merger's old output bound to w: an unbound variable written; one
    goals wait on ({HOOKo, goal}) written and the goal woken onto R14
    (HELD 484)"""
    kind, o, refs = chain_end(m, out)
    if kind == 'var':
        m.setM(o[1], w)
        return
    g = m.M(o[1])
    if kind != 'hook' or g[0] != HOOK or o[0] != REF:
        raise Unreached('merger output %s (%s) not run' % (fmt(o), kind))
    m.setM(o[1], w)
    wake(m, g[1])


def wake(m, g):
    """the goal record g, suspended, goes back on R14 (its link := R14,
    R14 := {HOOKo, g}; HELD 484)"""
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
    if kind != 'var' or len(refs) != 1 or refs[0][0] != REF or 'get_nil_off' in pimf.INJECTED:
        raise Unreached('get_nil: %s (%s) through %s, not run' % (fmt(w), kind, [fmt(r) for r in refs]))
    m.setM(w[1], pimf.NIL)
