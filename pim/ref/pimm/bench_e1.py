#!/usr/bin/env python3
"""E1's benchmark (docs/speed_e1.md): the rate of pimm.py on fixed
workloads, from the PIMOS shell-prompt checkpoint.

    python3 -I ref/pimm/bench_e1.py PROMPT.pkl [--reps 3] [--budget N] [--hash]
                                    [--profile FILE] [ROW ...]
    pypy3 -I ref/pimm/bench_e1.py PROMPT.pkl ...

PROMPT.pkl (about 1.1 GB, not in git) is the one ifs_sweep.py --run and
tools/mendels_retape.py read.  It is loaded once (the load is timed and
reported apart); then each repetition of each ROW (default: laputa
mgtp_n) runs in a forked child from the same loaded machine, as
ifs_sweep.py --run does, with the row's lines typed and a budget of N
instructions (default 5,000,000), and prints one line:

    bench ROW rep K: INSTR instr in S s = R instr/s  fp=FP

FP is a fingerprint of the run's outcome: the instructions counted, the
trace lines counted (every register and memory write, every event), the
machine's steps and reductions, hp, the stop and the window's text.  It
must be the same before and after an optimization and under any Python.
With --hash the trace's text itself goes into FP (sha256 of every line,
in order: every instruction, register write and memory write the run
made); slower, so not timed against the others.  The summary line per
row is the median of the repetitions' rates, with and without the time
spent in collections (pimm_gc.collect; a row's first collection is
made at once, as the prompt's heap is past ifs_sweep's limit, so it is
a fixed start-up cost of every row).

OURS: a measuring tool, not a model.  Budgets are instructions, so the
outcome does not depend on the host's load; the rate does (report
medians, and the load average printed at the start).
"""
import hashlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ifs_sweep  # noqa: E402
import lockstep_shell as ls  # noqa: E402

PROFILE = None      # --profile FILE: the child's cProfile stats, top 25 to stderr


_Capped = ifs_sweep.Capped


class HashCapped(_Capped):
    """Capped, with every trace line hashed in order."""

    def __init__(self, cap):
        _Capped.__init__(self, cap)
        self.h = hashlib.sha256()

    def append(self, line):
        self.h.update(line.encode())
        self.h.update(b'\n')
        _Capped.append(self, line)


def child(m, loaded, kind, name, budget, use_hash, wfd):
    row = dict(ifs_sweep.ROWS[name], budget=budget)
    if use_hash:
        orig = ifs_sweep.Capped
        ifs_sweep.Capped = HashCapped
    sinks = []
    real_play = ls.play

    def play(m_, loaded_, kind_, typed, sink, stats=None):
        sinks.append(sink)
        return real_play(m_, loaded_, kind_, typed, sink, stats)
    ls.play = play
    import pimm_gc
    gc_time = [0.0, 0]
    real_collect = pimm_gc.collect

    def collect(m_):
        t = time.perf_counter()
        try:
            return real_collect(m_)
        finally:
            gc_time[0] += time.perf_counter() - t
            gc_time[1] += 1
    pimm_gc.collect = collect
    t0 = time.perf_counter()
    if PROFILE:
        import cProfile
        import pstats
        pr = cProfile.Profile()
        res = pr.runcall(ifs_sweep.run_row, m, loaded, kind, row)
        dt = time.perf_counter() - t0
        pr.dump_stats(PROFILE)
        pstats.Stats(PROFILE, stream=sys.stderr).sort_stats('tottime').print_stats(25)
    else:
        res = ifs_sweep.run_row(m, loaded, kind, row)
        dt = time.perf_counter() - t0
    if use_hash:
        ifs_sweep.Capped = orig
    sink = sinks[0]
    h = hashlib.sha256()
    for part in (res['instructions'], sink.lines, m.steps, m.reductions, m.hp,
                 res['stop'], res['window']):
        h.update(repr(part).encode())
        h.update(b'\0')
    if use_hash:
        h.update(sink.h.digest())
    os.write(wfd, ('%d %.3f %.3f %d %s %s\n' % (
        res['instructions'], dt, gc_time[0], gc_time[1], h.hexdigest()[:16],
        res['stop'][:60].replace('\n', ' '))).encode())


def main(argv):
    if not argv or argv[0].startswith('-'):
        print(__doc__)
        return 2
    pkl, rest = argv[0], argv[1:]
    reps, budget, use_hash, names = 3, 5_000_000, False, []
    while rest:
        a = rest.pop(0)
        if a == '--reps':
            reps = int(rest.pop(0))
        elif a == '--budget':
            budget = int(rest.pop(0))
        elif a == '--hash':
            use_hash = True
        elif a == '--profile':
            global PROFILE
            PROFILE = rest.pop(0)
        else:
            names.append(a)
    names = names or ['laputa', 'mgtp_n']
    impl = '%s %s' % (sys.implementation.name, sys.version.split()[0])
    print('bench: %s, load average %.1f, budget %d, reps %d%s' % (
        impl, os.getloadavg()[0], budget, reps, ', hashed trace' if use_hash else ''), flush=True)
    t0 = time.perf_counter()
    m, loaded, _info, kind = ls.load(pkl)
    assert kind == 'prompt'
    m.ahead = False
    print('bench: load %.1f s' % (time.perf_counter() - t0), flush=True)
    status = 0
    for name in names:
        rates, xrates, fps = [], [], set()
        for k in range(reps):
            r, w = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(r)
                code = 1
                try:
                    child(m, loaded, kind, name, budget, use_hash, w)
                    code = 0
                except BaseException:
                    import traceback
                    traceback.print_exc()
                finally:
                    sys.stdout.flush()
                    sys.stderr.flush()
                    os._exit(code)
            os.close(w)
            out = b''
            while True:
                b = os.read(r, 4096)
                if not b:
                    break
                out += b
            os.close(r)
            _p, st = os.waitpid(pid, 0)
            if st or not out:
                print('bench %s rep %d: FAILED (status %d)' % (name, k + 1, st), flush=True)
                status = 1
                continue
            n, dt, gct, gcn, fp, stop = out.decode().split(' ', 5)
            n, dt, gct = int(n), float(dt), float(gct)
            rates.append(n / dt)
            xrates.append(n / (dt - gct))
            fps.add(fp)
            print('bench %s rep %d: %d instr in %.1f s = %.0f instr/s (%d gc in %.1f s; '
                  '%.0f instr/s without)  fp=%s  stop=%s' % (
                      name, k + 1, n, dt, n / dt, int(gcn), gct, n / (dt - gct), fp,
                      stop.strip()), flush=True)
        if rates:
            rates.sort()
            xrates.sort()
            print('bench %s: median %.0f instr/s, %.0f without gc (%s), fp %s' % (
                name, rates[len(rates) // 2], xrates[len(xrates) // 2], impl,
                ','.join(sorted(fps))), flush=True)
            if len(fps) != 1:
                status = 1
    return status


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
