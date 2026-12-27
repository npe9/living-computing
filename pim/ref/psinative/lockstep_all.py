#!/usr/bin/env python3
"""lockstep.py over the boot, the live sessions and the applications
(OURS; README.md "Lockstep").

    python3 ref/psinative/lockstep_all.py [-j N] [--every N] [NAME ...]

NAME: names of WORK below (default: all; `--list` prints them).  N jobs at
a time (default: half the cores; a job is two processes).  Prints each
workload's verdict and the instructions compared in all.  Exit 0 when
every one is IDENTICAL with the same output."""
import concurrent.futures
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
SESSIONS = ('debugger_dialogue', 'debugger_rubout', 'editor_menu', 'manipulator_hide', 'manipulator_reshape',
            'mendels_create', 'mendels_net', 'mendels_top_menu', 'pmacs_edit', 'pmacs_editor', 'system_menu',
            'tour', 'tour_pmacs')
# name -> program and arguments, from pim/; the boot to the command level is
# debugger_dialogue's beginning
WORK = {'session:' + s: ['SESSION', s] for s in SESSIONS}
WORK.update({
    'chal': ['psi/chal.py', 'run'],
    'cal_esp': ['psi/cal_esp.py', 'run'],
    'knov': ['psi/knov.py', 'run'],
    'icotext': ['psi/icotext.py', 'run'],
    'gog': ['psi/gog_esp.py', 'run'],
    'kwic': ['psi/kwic_esp.py', 'run'],
    'papyrus': ['psi/papyrus.py', 'run'],
    'utter': ['psi/utter.py', 'run'],
    'cil': ['psi/cil.py', 'run'],
    'cil:session': ['psi/cil.py', 'run', '--route', 'session', '--report'],     # about 25 minutes
    'tutorial': ['psi/tutorial.py'],
    'mendels:doc': ['psi/mendels.py', 'replay', 'psi/mendels_tapes/doc.json'],
    'kl1dev:primer': ['psi/kl1dev.py', 'replay', 'psi/kl1dev_tapes/primer.json'],
    'test_kl0': ['psi/test_kl0.py'],
    # the cuts of a combined method, heap vectors' parts (integrate-2)
    'kappa2': ['psi/kappa2.py', 'run'],
    'test_helic2': ['psi/test_helic2.py'],
    'gog:setup': ['psi/gog_esp.py', 'run', '--route', 'setup'],
    'gog:sound': ['psi/gog_esp.py', 'run', '--route', 'sound'],
    'sum:edit': ['psi/sum.py', 'run', '--route', 'con', '--session', 'edit'],
    'euod:print': ['psi/euod.py', 'run', '--route', 'print'],
})


def one(name, every, d):
    prog = WORK[name]
    if prog[0] == 'SESSION':
        ev = os.path.join(d, prog[1] + '.events')
        subprocess.run([sys.executable, 'tools/simpos_live.py', 'compile', 'psi/live_sessions/%s.script' % prog[1],
                        ev], cwd=PIM, check=True, capture_output=True)
        prog = ['tools/simpos_live.py', 'replay', ev, os.devnull]
    t = time.time()
    p = subprocess.run([sys.executable, os.path.join(HERE, 'lockstep.py'), '--every', str(every)] + prog, cwd=PIM,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return name, p.returncode, p.stdout, time.time() - t


def main(argv):
    jobs, every, names = max(1, os.cpu_count() // 2), 1009, []
    it = iter(argv)
    for a in it:
        if a == '--list':
            print('\n'.join(WORK))
            return 0
        if a == '-j':
            jobs = int(next(it))
        elif a == '--every':
            every = int(next(it))
        else:
            names.append(a)
    total, deep, bad, other = 0, 0, [], [0, 0, 0]
    with tempfile.TemporaryDirectory() as d, concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for f in concurrent.futures.as_completed([ex.submit(one, n, every, d) for n in names or WORK]):
            name, rc, out, dt = f.result()
            m = re.search(r'IDENTICAL, (\d+) instructions, the registers compared at (\d+); (\d+) commands drawn, '
                          r'(\d+) classes loaded, (\d+) built', out)
            if m:
                total, deep = total + int(m.group(1)), deep + int(m.group(2))
                other = [x + int(y) for x, y in zip(other, m.groups()[2:])]
            ok = rc == 0 and m is not None
            print('%-28s %s %12s instructions %7s drawn %5s loaded %5s built %8.1f s' % (
                name, 'IDENTICAL' if ok else 'DIFFERENT', *(m.group(1, 3, 4, 5) if m else '----'), dt), flush=True)
            if not ok:
                bad.append(name)
                print('\n'.join('    ' + ln[:200] for ln in out.splitlines()[:40]), flush=True)
    print('lockstep: %d instructions identical, the whole registers at %d of them; %d commands drawn, %d classes '
          'loaded, %d built; %s' % (total, deep, *other, 'no difference' if not bad else 'DIFFERENT: ' + ' '.join(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
