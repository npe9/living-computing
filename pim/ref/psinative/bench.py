#!/usr/bin/env python3
"""The engine's speed against kl0.py's (OURS; README.md "Speed").

    python3 ref/psinative/bench.py [--reps N] [--pypy PYPY3] [NAME ...]

Each workload in a process of its own, N times (default 3), one at a time;
the least seconds: the whole process, and inside kl0's run loop
(instructions a second from it; the SIMPOS models' Python is in it, for
both).  --pypy: kl0.py under that PyPy too."""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
WORK = {
    'nrev': None,
    'chal': ['psi/chal.py', 'run'],
    'pmacs_edit': ['SESSION', 'pmacs_edit'],
    'tutorial': ['psi/tutorial.py'],
    'knov': ['psi/knov.py', 'run'],
    'cal_esp': ['psi/cal_esp.py', 'run'],
}
NREV = """class bench has
:go(_, N, R) :- list(N, L), loop(20, L, R);
local
loop(0, _, R) :- !, R = done;
loop(K, L, R) :- nrev(L, _), !, K1 = K - 1, loop(K1, L, R);
list(0, []) :- !;
list(N, [N | T]) :- N1 = N - 1, list(N1, T);
nrev([], []) :- !;
nrev([H | T], R) :- nrev(T, S), append(S, [H], R);
append([], L, L) :- !;
append([H | T], L, [H | R]) :- append(T, L, R);
end.
"""


def child(argv):
    """argv: the program; seconds and steps in kl0's loop to a file"""
    sys.path.insert(0, os.path.join(PIM, 'psi'))
    import kl0 as K
    if os.environ.get('PSI_ENGINE') == 'native':
        import psinative
        go, inside = psinative.go, [0.0, 0]

        def timed(m):
            if inside[1]:
                return go(m)
            inside[1] = 1
            t = time.perf_counter()
            try:
                return go(m)
            finally:
                inside[1] = 0
                inside[0] += time.perf_counter() - t
        psinative.go = timed
    else:
        inside = [0.0, 0]
        for name in ('solve', 'solve_send'):
            def wrap(f):
                def g(*a, **k):
                    it = f(*a, **k)
                    while True:
                        outer, inside[1] = inside[1], 1
                        t = time.perf_counter()
                        try:
                            x = next(it)
                        except StopIteration:
                            return
                        finally:
                            inside[1] = outer
                            if not outer:
                                inside[0] += time.perf_counter() - t
                        yield x
                return g
            setattr(K.Machine, name, wrap(getattr(K.Machine, name)))
    steps, init, made = [0], K.Machine.__init__, []

    def __init__(self, *a, **k):
        init(self, *a, **k)
        made.append(self)
    K.Machine.__init__ = __init__
    reset = K.Machine.reset

    def counted(self):
        steps[0] += getattr(self, 'steps', 0) or 0
        reset(self)
    K.Machine.reset = counted
    try:
        if argv[0] == 'nrev':
            import espc
            (t,), _f = espc.compile_text(NREV, 'user')
            m = K.Machine(espc.library([t]), max_steps=10 ** 9)
            c, r = K.ClassRef('user##bench'), K.Var()
            for _ in m.solve_send(c, 'go', [120, r, c]):
                pass
        else:
            import runpy
            sys.argv = argv
            sys.path.insert(0, os.path.join(PIM, os.path.dirname(argv[0])))
            try:
                runpy.run_path(argv[0], run_name='__main__')
            except SystemExit:
                pass
    finally:
        with open(os.environ['BENCH_OUT'], 'w') as f:
            json.dump([inside[0], steps[0] + sum(getattr(m, 'steps', 0) or 0 for m in made)], f)


def once(name, prog, py, engine, d):
    if prog is None:
        prog = [name]
    elif prog[0] == 'SESSION':
        ev = os.path.join(d, prog[1] + '.events')
        if not os.path.exists(ev):
            subprocess.run([sys.executable, 'tools/simpos_live.py', 'compile',
                            'psi/live_sessions/%s.script' % prog[1], ev], cwd=PIM, check=True, capture_output=True)
        prog = ['tools/simpos_live.py', 'replay', ev, os.devnull]
    out = os.path.join(d, 'out')
    t = time.perf_counter()
    subprocess.run([py, os.path.abspath(__file__), '--child'] + prog, cwd=PIM, check=True, capture_output=True,
                   env=dict(os.environ, PSI_ENGINE=engine, BENCH_OUT=out))
    wall = time.perf_counter() - t
    with open(out) as f:
        inside, steps = json.load(f)
    return wall, inside, steps


def main(argv):
    reps, names = 3, []
    sides = [('kl0.py', sys.executable, ''), ('native', sys.executable, 'native')]
    it = iter(argv)
    for a in it:
        if a == '--reps':
            reps = int(next(it))
        elif a == '--pypy':
            sides.insert(1, ('kl0/pypy', next(it), ''))
        else:
            names.append(a)
    with tempfile.TemporaryDirectory() as d:
        for name in names or WORK:
            base = None
            for side, py, engine in sides:
                rs = [once(name, WORK[name], py, engine, d) for _ in range(reps)]
                wall, inside, steps = min(r[0] for r in rs), min(r[1] for r in rs), rs[0][2]
                base = base or (wall, inside)
                print('%-11s %-9s %11d steps  loop %7.2f s %7.2f M/s %6.1fx   process %7.2f s %5.1fx' % (
                    name, side, steps, inside, steps / inside / 1e6, base[1] / inside, wall, base[0] / wall),
                    flush=True)
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--child']:
        child(sys.argv[2:])
    else:
        sys.exit(main(sys.argv[1:]))
