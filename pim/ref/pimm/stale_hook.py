#!/usr/bin/env python3
"""S4's stale-hook fix in pimm.py (docs/multicore_plan.md section 7
item 7, owner decision 2026-12-10: port it), on a SYNTHETIC case: no
checkpoint, under a few seconds, in run_tests.sh.

    python3 ref/pimm/stale_hook.py [--inject]

The case, built with pimm.Machine's own procedures on one machine with
the IPL image loaded and nothing run (the records are OURS, the steps
are the machine's: hook, bind, taken_check, release):
  1. a shoen record, STARTED, its parked list empty (SH_GOAL 0);
  2. goal g of that shoen, SUSPENDED, hooked on two unbound variables X
     and Y (a goal waiting on several variables: wait_or, a guard on
     two);
  3. X is bound: g is woken (READY, on the ready queue); the hook on Y
     is left behind (pimm.py does not unhook);
  4. the shoen is stopped, and g is taken from the ready queue:
     taken_check parks it (SUSPENDED again, on the shoen's parked list);
  5. Y is bound: the stale hook finds g SUSPENDED.  With the fix it is
     not woken (it is on a parked list of its shoen chain: Machine.parked);
     without it g goes on the ready queue while still parked;
  6. the shoen is started again (Machine.release, start_shoen's path).

Checked: after 5 the ready queue is empty and nsusp is 1 (g parked);
after 6 the ready queue holds g once and ends (no cycle), nsusp 0, and
the trace has exactly two W lines for g (3's and 6's).

Label: the outcome (a goal waiting on several variables is woken once)
is INFERENCE from VPIM (HELD-SOURCE f_reduce_susp_resume.psl.c
f_WakeUpProcess_Sub, about line 1013: the first wake swaps the shared
suspension flag's goal pointer to EOL, every later hook finds EOL); the
parked case and the parked-list lookup are OURS (ref/native
src/machine.rs bind_base, Machine::parked: the same walk).

--inject undoes the fix in this process (Machine.parked always False)
and expects the checks to fail (printed `caught`).  OBSERVED 2026-12-10:
plain PASS; --inject fails exactly `after 5: ready queue empty`, `after 5: nsusp 1`,
`after 6: g once on the ready queue, no cycle`, `after 6: nsusp 0`,
`two W lines for g` (the ready queue after 6 is g -> g -> ..., a
one-goal cycle: the S4 spin).
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402
from pimm_layout import (G_LINK, G_STATUS, SH_SIZE, SH_STATUS, SH_GOAL,  # noqa: E402
                         SH_PARENT, STARTED, STOPPED, SUSPENDED, READY)
from pimm import INT, UNDF  # noqa: E402


def ready_list(m, cap=10):
    out, g = [], m.rq
    while g and len(out) < cap:
        out.append(g)
        g = m.mem[g + G_LINK][1]
    return out


def case(inject=False):
    m = pimm.Machine()
    if inject:
        m.parked = lambda g, st: False
    m.tr = []
    sh = m.alloc(SH_SIZE)
    for i in range(SH_SIZE):
        m.mem[sh + i] = (INT, 0)
    m.mem[sh + SH_STATUS] = (INT, STARTED)
    m.mem[sh + SH_PARENT] = (INT, 0)
    m.mem[sh + SH_GOAL] = (INT, 0)
    x, y = m.new_var(), m.new_var()
    g = m.record(SUSPENDED, 0, [x, y], shoen=sh)
    m.nsusp = getattr(m, 'nsusp', 0) + 1
    m.hook(g, x[1])
    m.hook(g, y[1])
    checks = []
    m.bind(x, (INT, 1))                                  # 3
    checks.append(('after 3: g READY, on the ready queue',
                   m.mem[g + G_STATUS][1] & 3 == READY and ready_list(m) == [g]))
    m.mem[sh + SH_STATUS] = (INT, STOPPED)               # 4
    m.rq = m.mem[g + G_LINK][1]
    m.shoen = sh
    checks.append(('after 4: taken_check parks g', m.taken_check(g) == 'park'
                   and m.mem[sh + SH_GOAL][1] == g))
    m.shoen = 0
    m.bind(y, (INT, 2))                                  # 5
    checks.append(('after 5: ready queue empty', m.rq == 0))
    checks.append(('after 5: nsusp 1', m.nsusp == 1))
    m.mem[sh + SH_STATUS] = (INT, STARTED)               # 6
    m.release(sh)
    rl = ready_list(m)
    checks.append(('after 6: g once on the ready queue, no cycle', rl == [g]))
    checks.append(('after 6: nsusp 0', m.nsusp == 0))
    ws = [ln for ln in m.tr if ln == 'W %d' % (g - m.load)]
    checks.append(('two W lines for g', len(ws) == 2))
    assert m.mem[x[1]][0] != UNDF and m.mem[y[1]][0] != UNDF
    return checks


def main(argv):
    inject = '--inject' in argv
    checks = case(inject)
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        # under --inject a failed check is the injection caught: not
        # spelled FAIL, which tools/suite_verdict.py reads as a failure
        print('  %s %s' % ('ok    ' if ok else ('caught' if inject else 'FAIL  '), n))
    if inject:
        want = {'after 5: ready queue empty', 'after 5: nsusp 1',
                'after 6: g once on the ready queue, no cycle', 'after 6: nsusp 0',
                'two W lines for g'}
        ok = set(bad) == want
        print('pimm stale hook --inject: %s (failed %d, %s)'
              % ('PASS' if ok else 'FAIL', len(bad), 'as documented' if ok else 'NOT as documented'))
        return 0 if ok else 1
    print('pimm stale hook: %s' % ('FAIL' if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
