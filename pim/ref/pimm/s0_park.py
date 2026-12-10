#!/usr/bin/env python3
"""S0's open item (docs/multicore_plan.md 6.1, "One PE: nq13 parked for
ever after 50M reductions"), reached on pimm.py ALONE, by the oracle
suite's route (oracle_suite.run_one: PROMPT.pkl, the klicshim, compile,
listener, statistics, the goal), not by pimm_pe.py.

    pypy3 -I ref/pimm/s0_park.py PROMPT.pkl [--rule] [--json OUT]
        A LONG RUNNER, NOT in run_tests.sh (opt-in: the 1.2 GB checkpoint,
        minutes).  Runs S0's port of KLIC 2.002 disttest/nq13.kl1
        (s0_nq.port_text, header and all; its two OURS edits) on one
        pimm.Machine.  Every allow_shoen_resource_report is watched: a
        WATCH event is one after which the shoen is STARTED, out of
        resource (rsc_left <= 0), has goals parked on it, and has its
        reports allowed, i.e. the case pimm_pe.PE's OURS rule (1)
        reports resource_low for, and pimm.Machine does not.
        --rule applies that rule (pimm_pe.PE.i_allow_shoen_resource_report
        part (1), copied) to pimm.Machine in this process only, to show
        that it is the one missing step.
        Exit 0 when the run is as EXPECTED below for its mode.

EXPECTED (OBSERVED 2026-12-10, PyPy, PROMPT.pkl ae5b1415.., HEAD 4846c62d):
  plain   the run parks: stop `nothing left to run, 976 goals waiting`
          at 839,510,974 instructions, nothing after the goal's prompt
          `[3] ` (outcome STOPS, `listener: (nothing)`), exactly one
          WATCH event, at instruction 839,508,369 (rsc_left -2): the
          Listener's grant of 100M resource (man_env.kl1:78, 50M
          reductions) spent.  The same with heap limit 50M and 20M
          (10 collections at 20M; not counted at 50M): 168-237 s on a
          loaded host.  Exit status checks the outcome, the stop's
          kind and the WATCH count, not these numbers.
  --rule  three WATCH events (839,508,369; 1,671,347,082; 2,500,174,374:
          one a grant), the rule reporting resource_low at each, and the
          query ends: `73712` (disttest/cmpdir/nqueen13.out) with the
          Listener's 153,117,248 reductions, S0's one-PE pin exactly
          (docs/s0_nq_results.json), outcome MATCHES, 2,551,461,384
          instructions, 484 s.  So the rule is the one step pimm.py
          lacks on this route.  The --rule run is also this test's
          injection: pimm.py given the rule makes plain mode fail.

WHY NO HELD-ROUTE RUN MEETS IT (2026-12-10).  The literal grants in the
held PIMOS source (every add_resource in pimos.tar.Z, grepped): 100M
resource, the Listener's (debugger/listener/man_env.kl1:78, 2 a
reduction: 50M reductions) and the profiler's; 1,000,000,000 for a shell
job (shell/main/job.kl1:209, tos.kl1:135); larger ones (2^32-1,
2^62-1, 2^63-1);
add_resource(100000) only in comments (kernel/init/init.kl1:87).  The
rest are amounts a user sets (a job's or the Listener's resource
option).  The largest
Listener query of the 138 oracle-suite programs is mastermind's
1,525,963 reductions (docs/oracle_suite_results.json); the longest run
is s_kl1cmp's 105M instructions (a refusal), and MENDELS's longest tape
stops at 18M PIMOS instructions.  None comes near 50M reductions.
MEASURED for the oracle suite (2026-12-10): all 147 runs (138 programs,
9 port injections) with this file's watch on pimm.Machine: 1,445
allow_shoen_resource_report calls, no WATCH event, and every judged
field but `wall` identical to the unwatched run (the re-pin's).  MENDELS
and the SIMPOS apps: by grant size only, not watched.

OURS, scaffolding for a test: nothing here changes pimm.py.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import oracle_suite as OS  # noqa: E402
import s0_nq  # noqa: E402
import pimm  # noqa: E402
from pimm import INT, SHREC  # noqa: E402
from pimm_layout import (SH_STATUS, SH_GOAL, SH_RSC_FLAGS, RSC_REPORT_DISALLOWED,  # noqa: E402
                         STARTED, REPORT_RESOURCE_LOW)

P = s0_nq.PROGRAMS['nq13']
BUDGET = 6_000_000_000      # nq13 on one PE: 2,539,409,245 instructions (s0_nq pin)
# run_one's heap limit for this run, cells (OURS; S0_PARK_HEAP overrides):
# with ifs_sweep's 50M the --rule run ends `heap full` (the memory's end,
# after 4 collections) at 887,201,489 instructions; with 20M it ends,
# 27 collections.  The instruction counts do not depend on it (the WATCH
# event at the same instruction under both)
HEAP_LIMIT = int(os.environ.get('S0_PARK_HEAP', 20_000_000))


def program():
    """an oracle_suite program for run_one: S0's port as served"""
    return dict(name='nq13', set='klic', port_name=P['port'], files=['klicshim', P['port']],
                goals=[P['goal']], budget=BUDGET, serve_held=False, modules=['main'])


def served(_p, _inject=None):
    with open(OS.SHIM, 'rb') as f:
        shim = f.read()
    return [('klicshim.kl1', shim), (P['port'] + '.kl1', s0_nq.port_text(P).encode('latin-1'))]


def main(argv):
    pkl = argv[0]
    rule = '--rule' in argv
    out = argv[argv.index('--json') + 1] if '--json' in argv else None
    watch = []
    orig = pimm.Machine.i_allow_shoen_resource_report

    def allow(self, pc, x, y, z, c16):
        h = self.deref(self.reg[x])
        nxt = orig(self, pc, x, y, z, c16)
        if h[0] == SHREC:
            sh = h[1]
            if self.mem[sh + SH_STATUS][1] == STARTED and self.rsc_left(sh) <= 0 \
                    and self.mem[sh + SH_GOAL][1] \
                    and not self.mem[sh + SH_RSC_FLAGS][1] & RSC_REPORT_DISALLOWED:
                watch.append(dict(instruction=self.tr.instructions, shoen=sh,
                                  rsc_left=self.rsc_left(sh)))
                if rule:    # pimm_pe.PE.i_allow_shoen_resource_report (1)
                    self.mem[sh + SH_RSC_FLAGS] = (INT, self.mem[sh + SH_RSC_FLAGS][1]
                                                   | RSC_REPORT_DISALLOWED)
                    pimm.Machine.report(self, sh, REPORT_RESOURCE_LOW)
        return nxt
    pimm.Machine.i_allow_shoen_resource_report = allow
    OS.served = served
    import lockstep_shell as ls
    import ifs_sweep as sw
    sw.HEAP_LIMIT = HEAP_LIMIT          # run_one reads it at the call
    m, loaded, _info, kind = ls.load(pkl)
    assert kind == 'prompt'
    m.ahead = False
    t0 = time.time()
    p = program()
    res = OS.run_one(m, loaded, kind, p)
    o, d, f = OS.outcome(res, s0_nq.oracle(P))
    rec = dict(mode='rule' if rule else 'plain', outcome=o, detail=d, stop=res['stop'],
               instructions=res['instructions'], reductions=f.get('reductions'),
               output=f.get('output'), watch=watch, heap_limit=sw.HEAP_LIMIT,
               collections=getattr(m, 'gc_count', 0), hp=m.hp - m.load, memory=m.size,
               wall=round(time.time() - t0, 1))
    print(json.dumps({k: v for k, v in rec.items()}, indent=1))
    if out:
        with open(out, 'w') as fh:
            json.dump(dict(rec, window=res['window'][-4000:]), fh, indent=1)
    if rule:
        ok = o == 'MATCHES' and len(watch) >= 1
    else:
        ok = (o == 'STOPS' and res['stop'].startswith('nothing left to run')
              and len(watch) == 1)
    print('s0_park: %s %s (%d WATCH events)' % (rec['mode'], 'AS EXPECTED' if ok else 'NOT AS EXPECTED',
                                                len(watch)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
