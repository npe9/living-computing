#!/usr/bin/env python3
"""The merger inputs QUIXOTE (IFS No.11) met that the model refused, and an
apply of many arguments: pimm.py's merger_wait, merger_merger, hook on an
input, merger_output on a bound output, mark_bound, i_apply (2026-12-27).
HELD-SOURCE for the merger cases: VPIM, named in each method.  2 s, no
checkpoint.  ref/native has the same cases; the live QUIXOTE run is theirs.

    python3 ref/pimm/ref_merger_inputs.py

r(X, R) :- X = [_|_] | R = X is the goal that waits for a stream; S is a
merger's input, O its output.
1. S = V with r(V, R) waiting on V, then V = [7]: R and O are [7], in both
   MRB cases of the path to S.
2. r(S, R) waits on the input itself, then S = [7]: the same.
3. Two mergers' inputs unified, then one given [7]: both outputs are [7].
4. An output already [] is closed; one bound to another value is unified by a
    goal, which fails (ref_merger_wait.py; refused until 2026-12-27).
5. mark_bound: a variable reached MRB on, bound to an MRB-off one, keeps the
   MRB in its cell; without the switch the cell is as before.
7. The heap limit (OURS): an allocation larger than its margin that crosses it
   asks for the collection and does not end the run; the next small one past
   it neither; one more than the limit in small ones does (HELIC-II, IFS
   No.54, copies strings of 65,535 characters).
6. apply(p/20, {1, .., 20}, ): the last argument arrives; 32 are refused.

Injections: tools/injections/quixote.json."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'asm')]
import pimm  # noqa: E402
from ref_ifs_stops import I, go, klb, place, place_module, term, vector  # noqa: E402

RCODE = [klb(0x68, c16=2),                  # try_me_else
         klb(0xa6, 0),                      # wait_list r0
         klb(0xbc, 1, 0),                   # get_value r1, r0
         klb(0x60),                         # proceed
         klb(0x69, 2, c16=-6)]              # suspend 2, the entry
RNAMES = ['try_me_else', 'wait_list', 'get_value', 'proceed', 'suspend']


def merger(m):
    """(the input's cell, the output) of a new merger of the root"""
    out = m.new_var()
    rec = m.alloc(pimm.MERGER_SIZE)
    for i, x in enumerate((out, (pimm.GOAL, 1), (pimm.FPREC, m.shoen), I(0), I(0))):
        m.mem[rec + i] = x
    c = m.alloc(1)
    m.mem[c] = (pimm.MGHOK, rec)
    return c, out


def seven(m):
    """[7]"""
    a = m.alloc(2)
    m.mem[a], m.mem[a + 1] = I(7), pimm.NIL
    return (pimm.LIST, a)


def head(m, w):
    """what a stream carries: its elements, or None at an unbound end"""
    out, w = [], m.deref(w)
    while not m.unbound(w):
        if w[0] & ~1 != pimm.LIST:
            return out if (w[0] & ~1, w[1]) == pimm.NIL else [w]
        out.append(term(m, m.mem[w[1]]))
        w = m.deref(m.mem[w[1] + 1])
    return out or None


def check():
    bad = []

    def want(label, got, exp):
        if got != exp:
            bad.append((label, got, exp))
    waits = lambda out: (out or '').startswith('Suspend')       # noqa: E731
    for mrb in (0, 1):
        m = pimm.Machine()
        r = place(m, RCODE, RNAMES)
        v, got = m.new_var(), m.new_var()
        want('1 waits', waits(go(m, r, [v, got])), True)
        s, o = merger(m)
        m.unify((pimm.REF | mrb, s), v)
        m.unify(v, seven(m))
        go(m, None, [])
        want('1 V = [7], MRB %d' % mrb, (head(m, got), head(m, o)), ([7], [7]))
        if mrb:         # and whoever else holds S reads the stream
            want('1 S after V = [7]', head(m, (pimm.REF, s)), [7])
    m = pimm.Machine()
    r = place(m, RCODE, RNAMES)
    s, o = merger(m)
    got = m.new_var()
    want('2 waits', waits(go(m, r, [(pimm.REF | 1, s), got])), True)
    m.unify((pimm.REF | 1, s), seven(m))
    go(m, None, [])
    want('2 S = [7]', (head(m, got), head(m, o)), ([7], [7]))
    for a, b in ((1, 1), (1, 0), (0, 1)):
        m = pimm.Machine()
        (s1, o1), (s2, o2) = merger(m), merger(m)
        m.unify((pimm.REF | a, s1), (pimm.REF | b, s2))
        shared = s2 if b and not a else s1
        m.unify((pimm.REF | 1, shared), seven(m))
        go(m, None, [])
        want('3 S1 = S2 = [7], MRB %d %d' % (a, b), (head(m, o1), head(m, o2)), ([7], [7]))
    m = pimm.Machine()
    (s1, _), (s2, _) = merger(m), merger(m)
    try:
        m.unify((pimm.REF, s1), (pimm.REF, s2))
        want('3 both MRB off', 'taken', 'refused')
    except pimm.Unimplemented:
        pass
    for x, exp in ((pimm.NIL, 'closed'), (I(5), 'failed')):
        m = pimm.Machine()
        s, o = merger(m)
        m.unify(o, x)
        try:
            m.unify((pimm.REF, s), pimm.NIL)
            got = 'failed' if 'fail' in (go(m, None, []) or '') else 'closed'
        except pimm.Unimplemented:
            got = 'refused'
        want('4 O = %r' % (x,), got, exp)
    for on, exp in ((True, pimm.REF | 1), (False, pimm.REF)):
        m = pimm.Machine()
        m.mark_bound = on
        a, b = m.new_var(), m.new_var()
        m.bind((pimm.REF | 1, a[1]), (pimm.REF, b[1]))
        want('5 mark_bound %s' % on, m.mem[a[1]], (exp, b[1]))
    for n in (20, 32):
        m = pimm.Machine()
        # p(X1, .., Xn) :- true | X1 = 'the last'
        pc, _md = place_module(m, [klb(0xbc, 0, n - 1), klb(0x60)], ['get_value', 'proceed'])
        m.mem[m.load + pc - 2] = (pimm.PREDH, n << 24 | 4)
        at = place(m, [(0x22, 0xf1 << 24 | 0 << 16 | 1 << 8), klb(0x60)], ['apply', 'proceed'])
        x = m.new_var()
        out = go(m, at, [(pimm.COD, m.load + pc), vector(m, [x] + [I(k) for k in range(2, n + 1)])])
        if n == 20:
            want('6 apply of 20', (out, term(m, x)), (None, 20))
        else:
            want('6 apply of 32', 'built-in exception: apply' in (out or ''), True)
    m = pimm.Machine()
    m.heap_lo, m.heap_limit, m.gc_request = m.hp, 100_000, False
    for _ in range(25):
        m.alloc(3_800)
    want('7 below the margin', m.gc_request, False)
    try:
        for n in (32_768, 10, 32_768, 10):
            m.alloc(n)
        want('7 large ones cross it', m.gc_request, True)
        m.alloc(4_000)
        m.alloc(2_000)
        want('7 small ones past it', 'taken', 'refused')
    except RuntimeError as e:
        want('7 the end', (str(e), m.hp - m.heap_lo), ('heap full: past the heap limit', 95_000 + 2 * 32_778 + 4_000))
    return bad


def main():
    bad = check()
    if bad:
        print('ref merger inputs: FAIL %d: %r' % (len(bad), bad))
        return 1
    print('ref merger inputs: PASS (a merger input met with a variable goals wait on, with a waiting goal '
          'and with another input; an output already []; mark_bound; apply of 20; the heap limit and large copies)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
