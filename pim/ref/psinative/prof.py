#!/usr/bin/env python3
"""What the engine runs itself and what it leaves to kl0.py (OURS).

    python3 ref/psinative/prof.py PROGRAM [ARG ...]

runs PROGRAM on the engine and prints, over every machine it made: the
instructions, the seconds inside the engine and in the SIMPOS models'
Python, the opcodes kl0.py's own handlers ran, the sends resolved in Python
and the models by time."""
import collections
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ['PSI_ENGINE'] = 'native'
sys.path.insert(0, os.path.join(HERE, '..', '..', 'psi'))
import kl0 as K  # noqa: E402
import psinative  # noqa: E402

made, names = [], collections.Counter()
init, start = K.Machine.__init__, time.perf_counter()


def __init__(self, *a, **k):
    init(self, *a, **k)
    made.append(self)


K.Machine.__init__ = __init__
fell, sends = collections.Counter(), collections.Counter()
ex, dp, inside, mods = psinative._exec, psinative._dispatch, [0.0, 0], collections.defaultdict(lambda: [0, 0.0])


def _dispatch(m, recv, name, arity):
    sends['%s/%d' % (name, arity)] += 1
    return dp(m, recv, name, arity)


psinative._dispatch = _dispatch
classify = psinative._classify


def _classify(m, cid, inst, name, arity):
    t = classify(m, cid, inst, name, arity)
    if t[0] != 3:
        return t
    f, r = t[1], mods['%s:%s/%d' % (cid, name, arity)]

    def model(mm):
        a = time.perf_counter()
        try:
            return f(mm)
        finally:
            r[0] += 1
            r[1] += time.perf_counter() - a
    return 3, model


psinative._classify = _classify
go = psinative.go


def timed(m):
    if inside[1]:
        return go(m)
    inside[1] = 1
    a = time.perf_counter()
    try:
        return go(m)
    finally:
        inside[1] = 0
        inside[0] += time.perf_counter() - a


psinative.go = timed


def report():
    total, slow, models = 0, 0, 0
    for m in made:
        n, f, s, c = psinative.stats(m)
        total, slow, models = total + n, slow + s, models + c
        for k, op, name in f:
            fell['%s %s' % (op, name)] += k
    w = sys.stderr.write
    w('\n%d instructions, %d machines; %.2f s in all, %.2f s running\n' % (
        total, len(made), time.perf_counter() - start, inside[0]))
    w('left to kl0.py: %d (%.2f%%): %s\n' % (sum(fell.values()), 100.0 * sum(fell.values()) / max(total, 1),
                                             ', '.join('%s %d' % x for x in fell.most_common(14))))
    w('sends in Python: %d: %s\n' % (slow, ', '.join('%s %d' % x for x in sends.most_common(12))))
    w('models: %d calls, %.2f s\n' % (models, sum(x[1] for x in mods.values())))
    for k, (n, t) in sorted(mods.items(), key=lambda x: -x[1][1])[:12]:
        w('  %8d %8.3f s  %s\n' % (n, t, k))


if __name__ == '__main__':
    import atexit
    import runpy
    atexit.register(report)
    sys.argv = sys.argv[1:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
    runpy.run_path(sys.argv[0], run_name='__main__')
