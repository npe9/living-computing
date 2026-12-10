#!/usr/bin/env python3
"""Lockstep of the native emulator against pimm.py: the first line where
their traces differ (OURS, multicore_plan.md S2 / A1).

    pypy3 ref/native/tracediff.py SNAPDIR PROMPT.pkl NAME OUTDIR [--context N] [--keep]

runs oracle program NAME twice from the same checkpoint: on pimm.py
(oracle_suite.run_one, its Console sink swapped for one that writes the
whole trace, docs/pimm_semantics.md "Trace": I R A V M W G Q E C S B K
lines) and on the binary (ref/native/fep_bridge.py, `--trace`).  Both
traces go to OUTDIR (py.trace, rs.trace); the first differing line is
printed with N lines of context and the instruction count it falls at.
Every line is compared, so a divergence is found at the instruction that
makes it, not where it later shows (a write, a register, a GC checksum).
The traces are large (some 75 bytes an instruction: 630 MB for prio's
8.3M); identical ones are deleted unless --keep, a differing pair is
kept for reading (delete OUTDIR after).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fep_bridge as FB  # noqa: E402  (puts ref/pimm and asm on the path)
import oracle_suite as OS  # noqa: E402


class FullSink:
    """oracle_suite.Console's counting and keeping, every line written"""

    def __init__(self, f, cap):
        self.f, self.cap = f, cap
        self.lines = self.instructions = 0
        self.csp, self.dl = [], []

    def append(self, line):
        import ifs_sweep as sw
        self.f.write(line)
        self.f.write('\n')
        self.lines += 1
        c = line[0]
        if c == 'I':
            self.instructions += 1
            if self.instructions > self.cap:
                raise sw.Budget('budget of %d instructions spent' % self.cap)
        elif c == 'C' or c == 'S':
            self.csp.append([self.instructions, line])
        elif c == 'E' and line.startswith('E deadlock'):
            self.dl.append([self.instructions, line])

    def many(self, letter, n):
        raise AssertionError('a full sink is not terse')


def run_py(pkl, name, path):
    import lockstep_shell as ls
    m, loaded, _info, kind = ls.load(pkl)
    m.ahead = False
    with open(path, 'w', buffering=1 << 22) as f:
        OS.Console = lambda cap: FullSink(f, cap)
        res = OS.run_one(m, loaded, kind, OS.PROGRAMS[name])
    return res


def fork(fn, *a):
    pid = os.fork()
    if pid == 0:
        code = 1
        try:
            fn(*a)
            code = 0
        finally:
            os._exit(code)
    return pid


def first_difference(a, b, context):
    with open(a) as fa, open(b) as fb:
        before, n, instr = [], 0, 0
        while True:
            la, lb = fa.readline(), fb.readline()
            if la != lb:
                after_a = [la] + [fa.readline() for _ in range(context)]
                after_b = [lb] + [fb.readline() for _ in range(context)]
                return n, instr, before, after_a, after_b
            if not la:
                return None
            n += 1
            if la[0] == 'I':
                instr += 1
            before.append(la)
            if len(before) > context:
                before.pop(0)


def main(argv):
    snap, pkl, name, out = argv[:4]
    context = int(argv[argv.index('--context') + 1]) if '--context' in argv else 12
    os.makedirs(out, exist_ok=True)
    py, rs = os.path.join(out, 'py.trace'), os.path.join(out, 'rs.trace')
    t0 = time.time()
    pids = [fork(run_py, pkl, name, py), fork(FB.run_one, snap, name, None, rs)]
    for p in pids:
        _pid, st = os.waitpid(p, 0)
        if st:
            print('tracediff: a run failed (status %d)' % st)
    print('tracediff: both runs in %.0f s; comparing' % (time.time() - t0), flush=True)
    d = first_difference(py, rs, context)
    if d is None:
        print('tracediff: %s IDENTICAL traces (%d bytes)' % (name, os.path.getsize(py)))
        if '--keep' not in argv:
            os.remove(py)
            os.remove(rs)
        return 0
    n, instr, before, a, b = d
    print('tracediff: %s first difference at trace line %d, after %d instructions' % (name, n + 1, instr))
    for x in before:
        print('    ' + x, end='')
    print('  pimm.py:')
    for x in a:
        print('  < ' + x, end='')
    print('  native:')
    for x in b:
        print('  > ' + x, end='')
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
