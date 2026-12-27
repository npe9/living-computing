#!/usr/bin/env python3
"""A merger's input unified with a variable goals wait on, and with
another merger's input, given as such or as the tail of a list
(2026-12-26, met by the IFS applications dulcinea and colodex;
psi/readme/dulcinea.md, colodex.md), on bare machines of pimm.py and
pimm_pe.py:

    python3 ref/pimm/ref_merger_wait.py       ends `ref merger wait: PASS ...`

The rules are VPIM's (HELD-SOURCE f_reduce_merger_unify.psl.c 632-1009);
that the PIM/m firmware does the same is INFERENCE. Checked: after the
unification nothing is merged; the variable (or either input) then bound
to [1, 2] makes the output of every merger concerned begin [1, 2] (it
has another input, left open), and every other reader's list is still
[1, 2] (the merger copies the conses, it does not take them); no goal is
left waiting; each order of the arguments and each marking of the paths;
an input with itself, nothing; an output already
bound unified with what the inputs give; two inputs, every path unmarked,
refused (a perpetual suspension; under a shoen that takes the exception,
deadlock detection reports it before).  An input and a variable goals wait
on, both unmarked, is taken since the merge with quixote-helic2 (2026-12-27):
the model's HOOK cell has no MRB of its own, so VPIM's perpetual suspension
is left to the collector (pimm.py merger_wait; ref_merger_inputs.py).

Injections, OBSERVED (tools/injections/pimos_esp.json, the merger rows).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pimm  # noqa: E402
from ref_ifs_stops import I, go, pe  # noqa: E402

REF, NIL = pimm.REF, pimm.NIL


def merger(m):
    """a merger as i_merge makes it, with one more input that stays open, so
    the output ends unclosed: (the input cell's address, the output)"""
    out, rec, c = m.new_var(), m.alloc(pimm.MERGER_SIZE), m.alloc(1)
    for k, w in enumerate((out, (pimm.GOAL, 2), (pimm.FPREC, m.shoen), (pimm.MOD, 0), I(0))):
        m.mem[rec + k] = w
    m.mem[c] = (pimm.MGHOK, rec)
    m.counted()
    return c, out


def one_two(m):
    w = NIL
    for v in (2, 1):
        a = m.alloc(2)
        m.mem[a], m.mem[a + 1] = I(v), w
        w = (pimm.LIST, a)
    return w


def items(m, w):
    """a list's integers; the last item None when it is not closed"""
    out = []
    while True:
        w = m.deref(w)
        if w[0] & ~1 == pimm.LIST:
            out.append(m.deref(m.mem[w[1]])[1])
            w = m.mem[w[1] + 1]
        else:
            return out + ([] if (w[0] & ~1, w[1]) == NIL else [None])


def attempt(m, a, b):
    try:
        m.unify(a, b)
    except pimm.Unimplemented as e:
        return 'refused: %s' % e
    except pimm.Fail:
        return 'failed'
    return None


def hooked(name, make, mark_in, mark_var, swap):
    m = make()
    c, out = merger(m)
    x, y = m.new_var(), m.new_var()
    # a goal waiting on x: y = x when x is bound
    g = m.record(pimm.SUSPENDED, m.stubs['$merger_unify']['addr'], [(REF | 1, x[1]), y])
    m.nsusp += 1
    m.hook(g, x[1])
    a, b = (REF | mark_in, c), (REF | mark_var, x[1])
    got = attempt(m, *((b, a) if swap else (a, b)))
    before = items(m, out), m.nsusp
    m.unify((REF | 1, c if mark_in else x[1]), one_two(m))      # through either path
    end = go(m, None, [])
    return ((got, before, end, items(m, out), items(m, y), items(m, x), m.nsusp),
            (None, ([None], 2), None, [1, 2, None], [1, 2], [1, 2], 0))


def two(name, make, mark1, mark2, swap):
    m = make()
    (c1, o1), (c2, o2) = merger(m), merger(m)
    a, b = (REF | mark1, c1), (REF | mark2, c2)
    got = attempt(m, *((b, a) if swap else (a, b)))
    if not mark1 and not mark2:
        return (got or '')[:8], 'refused:'
    before = items(m, o1), items(m, o2), m.nsusp
    c = c1 if mark1 else c2
    m.unify((REF | 1, c), one_two(m))
    end = go(m, None, [])
    other = items(m, (REF | 1, c2)) if mark1 and mark2 else [1, 2]     # the second input's readers
    return ((got, before, end, items(m, o1), items(m, o2), items(m, (REF | 1, c)), other, m.nsusp),
            (None, ([None], [None], 2), None, [1, 2, None], [1, 2, None], [1, 2], [1, 2], 0))


def tail(name, make, kind, mark):
    """[3 | T] on an input, T waited on (0) or another merger's input (1)"""
    m = make()
    c, out = merger(m)
    y = m.new_var()
    if kind:
        t, y = merger(m)
    else:
        t = m.new_var()[1]
        g = m.record(pimm.SUSPENDED, m.stubs['$merger_unify']['addr'], [(REF | 1, t), y])
        m.nsusp += 1
        m.hook(g, t)
    a = m.alloc(2)
    m.mem[a], m.mem[a + 1] = I(3), (REF | mark, t)
    got = attempt(m, (REF, c), (pimm.LIST, a))
    if kind and not mark:
        return (got or '')[:8], 'refused:'
    before = items(m, out), m.nsusp
    m.unify((REF | 1, t), one_two(m))
    end = go(m, None, [])
    return ((got, before, end, items(m, out), items(m, y), items(m, (REF | 1, t)), m.nsusp),
            (None, ([3, None], 2), None, [3, 1, 2, None], [1, 2] + [None] * kind, [1, 2], 0))


def bound_output(name, make, value, last):
    """the output already bound (to [] or [1, 2]) when the inputs give [] or
    [1, 2]: the two are unified, by a goal"""
    m = make()
    c, out = merger(m)
    m.mem[m.mem[c][1] + 1] = (pimm.GOAL, 1)         # no other input
    m.unify(out, one_two(m) if value else NIL)
    got = attempt(m, (REF, c), one_two(m) if last else NIL)
    end = go(m, None, [])
    # a PE unifies the two at once (IFS 94, alignga), one machine by a goal
    return got or (end or 'done')[:6], 'done' if value == last else 'failed'


def itself(name, make):
    m = make()
    c, out = merger(m)
    got = attempt(m, (REF | 1, c), (REF | 1, c))
    return (got, m.mem[c][0], m.nsusp), (None, pimm.MGHOK, 0)


def main():
    bad, n = [], 0
    for name, make in (('pimm', pimm.Machine), ('pimm_pe', pe)):
        for k in range(8):
            for f in (hooked, two):
                got, want = f(name, make, k & 1, k >> 1 & 1, k >> 2)
                n += 1
                if got != want:
                    bad.append((name, f.__name__, k, got, want))
        for k in range(4):
            got, want = tail(name, make, k & 1, k >> 1)
            n += 1
            if got != want:
                bad.append((name, 'tail', k, got, want))
        for k in range(4):
            got, want = bound_output(name, make, k & 1, k >> 1)
            n += 1
            if got != want:
                bad.append((name, 'bound_output', k, got, want))
        got, want = itself(name, make)
        n += 1
        if got != want:
            bad.append((name, 'itself', got, want))
    if bad:
        print('ref merger wait: FAIL %d of %d:\n%s' % (len(bad), n, '\n'.join(map(repr, bad))))
        return 1
    print('ref merger wait: PASS (%d cases: an input with a variable goals wait on, with another '
          'input, with itself, a list ending in either, an output already bound; pimm.py and pimm_pe.py)' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
