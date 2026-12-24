#!/usr/bin/env python3
"""The scheduler's rules on the reference model (OURS, 2026-12-24): rows
9, 20 and 21 of docs/native_full_support.md, as ref/native/demo.py's
`sched` goals check them on the native System, run on pimm_pe.py.

    M5_CACHE=SLIM pypy3 ref/pimm/sched_pe.py LINK.pkl [--n N ...] [--quota Q]
    M5_CACHE=SLIM python3 ref/native/m_native.py sched_pe LINK.pkl ...   (System.run native)

A LONG RUNNER, NOT in run_tests.sh (opt-in, like s5_far.py): it needs
M5's slim machine (m5_boot.slim; M5_CACHE=SLIM keeps it, e.g.
~/pim-checkpoints/pimos36-slim-c05ec9cb.pkl, so LINK.pkl is never read).

What runs, for each N (default 2 and 4; quota Q, default 1,000,000):
PIMOS booted on N PEs of pimm_pe.System (m5_boot.boot), ref/native/
sched.kl1 served as HOME>sched.kl1, then typed at the prompt: compile
(!package work, sched, !exit), listener, default_package(work)., and the
goals, one a Listener query, as demo.py types them:
  r21     sched:bound(R).   a chain bounded at 1000 units reports
          resource_low while it runs and is aborted (row 21, the slit
          check: without it the chain runs its 100,000 steps first);
  r20     sched:stop(R).    a fan(15) in a shoen below its caller's
          priority is stopped before it terminates (row 20: the
          initial goal queued at creation, the caller's goals first);
  r20far  sched:far(5000000, R).  cnt on node 1 in a foster parent,
          stopped once begun there, statistics read, aborted (row 20
          across PEs: the foster parent's chain ends at its share and
          the %stop is taken);
  r9      sched:pr(X)@priority($,-1).  current_priority's values in
          order inside the Listener's shoen's range (row 9);
  r9low   sched:low(X).     a goal @priority(*,100) runs below its
          parent (row 9).
Checked (FAIL lines, exit 1): each answer as demo.py's sched_check
judges it (r20far: stopped, statistics(0, S) with S < 2 x 5,000,000 and
no terminated); the stop `nothing left to run`; no anomaly; the shoen
accounting clean.  Printed, not pinned: each PE's reductions, messages by kind.

PE_NATIVE_INJECT=no_prio / no_consume turn the rules off (pimm_pe.py
"The scheduler"; read by the native System too under m_native).

OBSERVED 2026-12-24 (pypy3, M5_CACHE=pimos36-slim-c05ec9cb.pkl, about
10 s a boot): PASS on N = 2 and 4: r21 R=[x(B),resource_added,started,
resource_low,aborted]; r20 R=[resource_added,started,stopped,started,
terminated]; r20far R=[x(B),resource_added,started,stopped,
statistics_started,statistics(0,4100),aborted]; X = ok; X = lower.
`m_native.py sched_pe` (the native System, deterministic) prints the same
lines but the seconds.  (N = 1 is not a case: far's @node(1) on one PE
is refused here, and native goes on differently.)
Injections (N = 2), OBSERVED, the same FAIL lines on both emulators:
  no_consume  1: `r21 answer` (R=[x(100000),resource_added,started,
              terminated,aborted]: the chain ran its 100,000 steps)
  no_prio     4: `r20 answer` (R=[resource_added,started,terminated]),
              `r9 answer` and `r9low answer` (none), `stop refused:
              enqueue_goal_with_priority (6, 3846565927), 2 arguments`
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCHED = os.path.join(HERE, '..', 'native', 'sched.kl1')
FAR_K = 5000000
GOALS = [('r21', 'sched:bound(R).'), ('r20', 'sched:stop(R).'), ('r20far', 'sched:far(%d, R).' % FAR_K),
         ('r9', 'sched:pr(X)@priority($,-1).'), ('r9low', 'sched:low(X).')]


def opts(argv, flag, conv, default):
    v = [conv(argv[i + 1]) for i, a in enumerate(argv) if a == flag]
    return v or default


def judge(name, got):
    """demo.py sched_check's rule on one answer (spaces removed)"""
    if name == 'r21':
        return 'resource_low' in got and 'aborted' in got and 'x(100000)' not in got
    if name == 'r20':
        return 'stopped' in got and 'terminated' in got and got.index('stopped') < got.index('terminated')
    if name == 'r20far':
        m = re.search(r'stopped,(?:statistics_started,)?statistics\(0,(\d+)\),aborted', got)
        return bool(m) and int(m.group(1)) < 2 * FAR_K and 'terminated' not in got
    if name == 'r9':
        return 'X=ok' in got
    return 'X=lower' in got


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    ns = opts(argv, '--n', int, [2, 4])
    quota = opts(argv, '--quota', int, [1000000])[-1]
    sys.path.insert(0, HERE)
    import m5_boot as m5
    import longrun_ipl as lr
    import pimm_pe
    blob, loaded, _info = m5.slim(argv[1])
    with open(SCHED, 'rb') as f:
        lr.add_home_file('sched.kl1', f.read())
    bad = []
    lines = m5.compile_and('sched', GOALS[0][1]) + tuple(g for _n, g in GOALS[1:])
    for n in ns:
        t = time.time()
        s, dev, stop = m5.boot(blob, loaded, n, quota, lines)
        win = ''.join(x for _d, x in dev.log)
        # the Listener's answers: query k's after its prompt "[k] "
        parts = re.split(r'\n\[\d+\] ', win[win.index('*** KL1 LISTENER'):])
        answers = [re.sub(r'\s+', '', p) for p in parts[2:2 + len(GOALS)]]
        print('sched N=%d quota=%d: %.0fs, stop %s; reductions %r' % (
            n, quota, time.time() - t, stop, [pe.reductions for pe in s.pes]))
        print('  messages %r' % {pimm_pe.KIND_NAMES.get(x, x): v for x, v in sorted(s.sent.items())})
        for k, (name, goal) in enumerate(GOALS):
            got = answers[k] if k < len(answers) else ''
            ok = judge(name, got)
            print('  %-6s %-30s %s %s' % (name, goal, 'ok ' if ok else 'BAD', got))
            if not ok:
                bad.append('N=%d %s answer: %r' % (n, name, got[-200:]))
        if not stop.startswith('nothing left to run'):
            bad.append('N=%d stop %s' % (n, stop))
        if s.anomalies:
            bad.append('N=%d anomalies %r' % (n, s.anomalies[:3]))
        acc = pimm_pe.shoen_accounting(s)
        if acc:
            bad.append('N=%d shoen accounting %r' % (n, acc[:3]))
    for b in bad:
        print('FAIL', b)
    print('sched pe: %s' % ('FAIL' if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
