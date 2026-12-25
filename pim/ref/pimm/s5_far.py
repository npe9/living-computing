#!/usr/bin/env python3
"""S5's re-request on the reference model (OURS, 2026-12-23): a long goal
sent to another PE answers on pimm_pe.py, as ref/native/demo.py's `far`
goal checks it on the native System.

    M5_CACHE=SLIM pypy3 ref/pimm/s5_far.py LINK.pkl [--k K] [--quota Q] [--inject old]

A LONG RUNNER, NOT in run_tests.sh (opt-in, like m5_boot.py): it needs
M5's slim machine (m5_boot.slim; M5_CACHE=SLIM keeps it, e.g.
~/pim-checkpoints/pimos36-slim-c05ec9cb.pkl, so LINK.pkl is never read).

What runs: PIMOS booted on 2 PEs of pimm_pe.System (m5_boot.boot, quota
Q, default 1,000,000), ref/native/far.kl1 served as HOME>far.kl1, then
typed at the prompt: compile (!package work, far, !exit), listener,
default_package(work)., far:count(K, X)@node(1).  (default K = 100000,
demo.py's FAR_K).  far:count/2's c/3 is one goal for its whole loop, so
the foster parent on PE 1 is charged about 2K units at its next goal
switch, past the throw's 4096 plus one supply (65536): the first supply
leaves it short.

Run twice (2026-12-24): with pimm_pe.py's scheduler (rows 9, 20, 21),
and under PE_NATIVE_INJECT=no_consume.  With the slit check the chain on
PE 1 ends at its share of the resource and never overshoots a supply
unit, so the S5 arm is met only without it (ref/native/demo.py's
far_no_consume step is the same guard).  Checked in each (FAIL lines,
prefixed by the mode, exit 1):
  - the window shows the answer `X ={1,K}` (the Listener's text, spaces
    folded);
  - the stop is `nothing left to run`, no anomaly, every shoen's WTC,
    resource and foster parents accounted for (pimm_pe.shoen_accounting);
  - no_consume only: PE 1 ran the path `foster parent asks again, still
    short after the supply` at least once (so the check reaches the S5
    arm).
Printed, not pinned: each PE's reductions (counted from the slim
machine's own count, which every PE copies), goals waiting, messages.

--inject old: pimm_pe.py's S5 arm removed, in a private copy of the file
loaded in this process only (the file is not touched): the old rule.

OBSERVED 2026-12-24, with the scheduler (pypy3, the same slim machine):
  S5 in   PASS: rules: `X ={1,100000}`, PE 1 asks again 0 times
          (request_resource 3, supply_resource 3), PE 1 reduced 100,056;
          no_consume: the same answer, PE 1 asks again 2 times.
  old     2 FAIL lines, both no_consume's: `answer: 'X ={1,100000}' not
          in the window`, `PE 1 never asked again`; the rules run still
          answers (S5 is not needed there).

OBSERVED 2026-12-23, before the scheduler (pypy3, M5_CACHE=pimos36-slim-c05ec9cb.pkl, load ~130,
24-43 s a run):
  S5 in   PASS: `X ={1,100000}`, PE 1 asks again 2 times
          (request_resource 3, supply_resource 3), PE 1 reduced 100,056,
          stop `nothing left to run`, accounting clean.
  old     (--inject old) 2 FAIL lines: `answer: 'X ={1,100000}' not in
          the window` and `PE 1 never asked again (the S5 arm not
          reached)`; PE 1 reduced 100,055 (the loop ran);
          request_resource 1, supply_resource 1,
          no %terminated; the run still ends quiescent (nothing left to
          run, one goal more waiting on PE 1: wait_c parked on the foster
          parent), the shoen accounting clean -- the hang is a silent
          one, which is why the answer is checked.
"""
import atexit
import importlib.util
import os
import re
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FAR = os.path.join(HERE, '..', 'native', 'far.kl1')
PATH = 'foster parent asks again, still short after the supply'
S5_ARM_START = '            elif self.rsc_left(fp) <= 0:\n                # S5 (2026-12-23'
S5_ARM_END = '                self.fp_send(fp, M_REQUEST_RSC, [(INT, self.pe)])\n'


def opt(argv, flag, default, conv=str):
    v = [conv(argv[i + 1]) for i, a in enumerate(argv) if a == flag]
    return v[-1] if v else default


def load_old_rule():
    """pimm_pe.py without the S5 arm, as the module pimm_pe (a private
    copy in a temporary directory)"""
    with open(os.path.join(HERE, 'pimm_pe.py')) as f:
        src = f.read()
    i = src.index(S5_ARM_START)
    j = src.index(S5_ARM_END, i) + len(S5_ARM_END)
    assert src.count(S5_ARM_START) == 1
    d = tempfile.mkdtemp(prefix='s5_far_')
    atexit.register(shutil.rmtree, d, True)
    path = os.path.join(d, 'pimm_pe.py')
    with open(path, 'w') as f:
        f.write(src[:i] + src[j:])
    sys.path.insert(0, HERE)
    sys.path.insert(1, os.path.join(HERE, '..', '..', 'asm'))
    spec = importlib.util.spec_from_file_location('pimm_pe', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['pimm_pe'] = mod
    spec.loader.exec_module(mod)
    return path


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    k = opt(argv, '--k', 100000, int)
    quota = opt(argv, '--quota', 1000000, int)
    inject = opt(argv, '--inject', '')
    if inject not in ('', 'old'):
        raise SystemExit('--inject: old')
    if inject == 'old':
        print('INJECTED: the old rule (pimm_pe.py without S5\'s arm, %s)' % load_old_rule())
    sys.path.insert(0, HERE)
    import m5_boot as m5
    import longrun_ipl as lr
    import pimm_pe
    blob, loaded, _info = m5.slim(argv[1])
    import pickle
    base = pickle.loads(blob).reductions
    with open(FAR, 'rb') as f:
        lr.add_home_file('far.kl1', f.read())
    want = 'X ={1,%d}' % k
    bad = []
    # the scheduler (pimm_pe.py, rows 9, 20, 21): with the slit check a
    # chain ends at its share of the resource, so far's goal no longer
    # overshoots a supply unit and the S5 arm is not met; the arm is
    # reached, and checked, under PE_NATIVE_INJECT=no_consume, as
    # ref/native/demo.py's far_no_consume step does
    for mode in ('rules', 'no_consume'):
        was = os.environ.get('PE_NATIVE_INJECT')
        if mode != 'rules':
            os.environ['PE_NATIVE_INJECT'] = ','.join(x for x in (was, mode) if x)
        try:
            t = time.time()
            s, dev, stop = m5.boot(blob, loaded, 2, quota, m5.compile_and(
                'far', 'far:count(%d, X)@node(1).' % k))
        finally:
            if was is None:
                os.environ.pop('PE_NATIVE_INJECT', None)
            else:
                os.environ['PE_NATIVE_INJECT'] = was
        win = ''.join(x for _d, x in dev.log)
        got = re.sub(r'\s+', ' ', win)
        asks = s.pes[1].paths.get(PATH, 0)
        red = [pe.reductions - base for pe in s.pes]
        print('s5 far (%s): N=2 quota=%d K=%d: %.0fs, stop %s; PE 1 asks again %d; goals waiting %r; reductions %r' % (
            mode, quota, k, time.time() - t, stop, asks, [pe.nsusp for pe in s.pes], red))
        print('  messages %r' % {pimm_pe.KIND_NAMES.get(x, x): v for x, v in sorted(s.sent.items())})
        print('  window tail %r' % got[-160:])
        if want not in got:
            bad.append('%s: answer: %r not in the window' % (mode, want))
        if not stop.startswith('nothing left to run'):
            bad.append('%s: stop %s' % (mode, stop))
        if s.anomalies:
            bad.append('%s: anomalies %r' % (mode, s.anomalies[:3]))
        acc = pimm_pe.shoen_accounting(s)
        if acc:
            bad.append('%s: shoen accounting %r' % (mode, acc[:3]))
        if mode == 'no_consume' and asks < 1:
            bad.append('%s: PE 1 never asked again (the S5 arm not reached)' % mode)
    for b in bad:
        print('FAIL', b)
    print('s5 far: %s' % ('FAIL' if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
