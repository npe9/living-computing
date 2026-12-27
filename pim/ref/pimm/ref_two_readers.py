#!/usr/bin/env python3
"""A stream read by a goal and by a merger, and three rules between PEs
(ExReps, IFS No.6, 2026-12-26: psi/readme/exreps.md).  OURS; the rules
HELD-SOURCE, cited at each (pimm.py merger_hook, wait_mghok; pimm_pe.py
i_read_eagerly, i_unbound, unsafe_for).

    python3 ref/pimm/ref_two_readers.py            on pimm.py and pimm_pe.py

On one machine (pimm.py, and a pimm_pe.py System of 1):
  1  a goal waits on V, then V is a merger's input
  2  V is a merger's input, then a goal waits on it
  3  as 1, with V bound to [1|T] and a goal waiting on T first
  each: V = [1, 2] at the end, and both the goal and the output have it
On a System of 2:
  4  `alternatively` (read_eagerly): an external list on the suspension
     stack is read once, and is here afterwards
  5  unbound/2 of an external variable whose reference is white and held
     on a marked path: answered {Pe, Address, X}, and {5} once it is 5
  6  A on PE 0 and B on PE 1, each known to the other, A = B asked on both
     at once; unbound/2 of each answered; A = 7 then reaches a goal
     waiting on each

Injections (each in a private copy of ref/pimm), OBSERVED: the table at the
end of psi/readme/exreps.md.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402
import pimm_pe  # noqa: E402
from pimm import ATOM, INT, LIST, MGHOK, GOAL, FPREC, REF  # noqa: E402
from pimm_layout import SUSPENDED  # noqa: E402

NIL = (ATOM, 0)
ROUNDS = 300        # turns of the 2-PE System: a loop between the PEs shows as an answer not there


def reader(m, v):
    """a goal waiting on v; when v has a value, the variable returned is it"""
    w = m.new_var()
    m.argv[1], m.argv[2] = v, w
    g = m.record(SUSPENDED, m.stubs['$merger_unify']['addr'], m.argv[1:3])
    m.nsusp += 1
    m.hook(g, m.deref(v)[1])
    return w


def merger(m, out):
    """i_merge's record and input cell, no module around it"""
    rec = m.alloc(pimm.MERGER_SIZE)
    for i, w in enumerate((out, (GOAL, 1), (FPREC, m.shoen), (INT, 0), (INT, 0))):
        m.mem[rec + i] = w
    c = m.alloc(1)
    m.mem[c] = (MGHOK, rec)
    m.counted()
    return (REF, c)


def cons(m, car, cdr):
    a = m.alloc(2)
    m.mem[a], m.mem[a + 1] = car, cdr
    return (LIST | 1, a)        # a marked path: two hold it


def seq(m, w):
    """a list of integers as Python's, its tail '...' if unbound"""
    out = []
    w = m.deref(w)
    while w[0] & ~1 == LIST:
        out.append(m.deref((REF, w[1]) if m.mem[w[1]][0] in (pimm.UNDF,) else m.mem[w[1]])[1])
        w = m.deref(m.mem[w[1] + 1])
    return out if w == NIL or (w[0] & ~1, w[1]) == NIL else out + ['...']


def one(name, make):
    bad = []

    def case(label, m, w, out, v, rest):
        try:
            m.unify(v, rest)
            m.run(limit=10 ** 6) if isinstance(m, pimm.Machine) and not hasattr(m, 'system') else m.system.run()
            got = seq(m, w), seq(m, out)
        except Exception as e:
            got = '%s: %s' % (type(e).__name__, e)
        if got != ([1, 2], [1, 2]):
            bad.append((name, label, got))
    for label in ('1 waits, then merged', '2 merged, then waits', '3 a tail waited on'):
        m = make()
        v, out = m.new_var(), m.new_var()
        try:
            if label[0] == '1':
                w, inp = reader(m, v), merger(m, out)
                m.unify(v, inp)
                case(label, m, w, out, v, cons(m, (INT, 1), cons(m, (INT, 2), NIL)))
                if seq(m, inp) != [1, 2]:       # whoever held the old input cell
                    bad.append((name, label + ', the input cell', seq(m, inp)))
            elif label[0] == '2':
                inp = merger(m, out)
                m.unify(v, (REF | 1, inp[1]))
                w = reader(m, v)
                case(label, m, w, out, v, cons(m, (INT, 1), cons(m, (INT, 2), NIL)))
            else:
                t = m.new_var()
                whole = cons(m, (INT, 1), t)
                tail, inp = reader(m, t), merger(m, out)
                m.unify(inp, whole)
                case(label, m, cons(m, (INT, 1), tail), out, t, cons(m, (INT, 2), NIL))
        except pimm.Unimplemented as e:
            bad.append((name, label, 'refused: %s' % e))
    return bad


def two():
    bad = []

    def sent(s, src, w, dst):
        """w of PE src as PE dst has it when it comes as an argument"""
        return s.pes[dst].get0(s.pes[src].level0(w, dst), 0)[0]

    def system():
        s = pimm_pe.System(pimm.Machine(), 2)
        return s, s.pes[0], s.pes[1]
    # 4
    s, p0, p1 = system()
    x = sent(s, 0, cons(p0, (INT, 1), NIL), 1)
    for _ in range(2):
        p1.waiting = [p1.deref(x)[1]] if p1.is_ex(p1.deref(x)) else []
        p1.i_read_eagerly(0, 0, 0, 0, 0)
    s.run(rounds=ROUNDS)
    if seq(p1, x) != [1] or s.sent.get(pimm_pe.M_READ) != 1:
        bad.append(('4 eager read', p1.deref(x), s.sent.get(pimm_pe.M_READ)))
    # 5
    s, p0, p1 = system()
    v = p0.new_var()
    x = sent(s, 0, v, 1)
    for value, size in ((None, 3), ((INT, 5), 1)):
        if value:
            p0.unify(v, value)
            s.run(rounds=ROUNDS)        # the value on its way to PE 1
        p1.reg[0] = pimm.marked(p1.deref(x))
        p1.i_unbound(0, 0, 1, 0, 0)
        s.run(rounds=ROUNDS)
        r = p1.deref(p1.reg[1])
        got = p1.vsize(r) if not p1.unbound(r) else 'no answer'
        if got != size or (value and p1.deref(p1.mem[p1.vbase(r)]) != value):
            bad.append(('5 unbound/2', value, got))
    # 6
    s, p0, p1 = system()
    a, b = p0.new_var(), p1.new_var()
    a1, b0 = sent(s, 0, pimm.marked(a), 1), sent(s, 1, pimm.marked(b), 0)
    p0.unify(a, b0)
    p1.unify(b, a1)
    s.run(rounds=ROUNDS)
    # asked whether it is bound, by either: answered, it is not (a cycle
    # between the two PEs would throw the question round for ever)
    asked = []
    for pe, x in ((p0, a), (p1, b)):
        pe.reg[0] = pimm.marked(pe.deref(x))
        pe.i_unbound(0, 0, 1, 0, 0)
        s.run(rounds=ROUNDS)
        r = pe.deref(pe.reg[1])
        asked.append('no answer' if pe.unbound(r) else pe.vsize(r))
    w0, w1 = reader(p0, a), reader(p1, b)
    p0.unify(a, (INT, 7))
    s.run(rounds=ROUNDS)
    if (p0.deref(w0), p1.deref(w1)) != ((INT, 7), (INT, 7)) or asked != [3, 3]:
        bad.append(('6 A = B on both', asked, p0.deref(w0), p1.deref(w1)))
    return bad


def main(_argv=None):
    bad = one('pimm', pimm.Machine) + one('pimm_pe', lambda: pimm_pe.System(pimm.Machine(), 1).pes[0]) + two()
    for x in bad:
        print('FAIL', x)
    print('ref two readers: %s' % ('FAIL %d' % len(bad) if bad else
          'PASS (a stream with a goal and a merger reading it, 3 orders on 2 models; eager read, '
          'unbound/2 and the binding order between 2 PEs)'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
