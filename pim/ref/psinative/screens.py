#!/usr/bin/env python3
"""Every screen the sessions draw, on the engine and on psi/kl0.py, and the
committed screens they are (OURS; README.md "The screens").

    python3 ref/psinative/screens.py [-j N] [--engine-only] [NAME ...]

Runs each session below with its own `--png`, on both, and compares the PNG
files byte for byte.  Then each committed screen, docs/simpos/screens/*.png,
is looked for among the engine's frames, dot for dot.  Prints a line a
session, the committed screens found, and those no session here draws (a
photograph of the viewer, a live PIMOS, an older milestone's state).  Exit 0
when every pair is equal.  Nothing in the tree is written."""
import concurrent.futures
import glob
import hashlib
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
SCREENS = os.path.join(PIM, 'docs', 'simpos', 'screens')


def app(name, *a):
    return ['psi/%s.py' % name, 'run', *a, '--png', '@']


def shots(module):
    """a test module's own `--shots`, but not into the tree"""
    return ['-c', 'import sys; sys.path[:0] = ["psi", "tools"]; import %s as T; T.SCREENS = sys.argv[1]; T.shots()'
            % module, '@']


RUNS = {
    'chal': app('chal'), 'disc': app('disc'), 'euod': app('euod'), 'gog': app('gog_esp'), 'icotext': app('icotext'),
    'knov': app('knov'), 'font_editor': app('font_editor'), 'txtstrct': app('txtstrct'),
    'pmeter': ['psi/pmeter.py', 'screens', '@'],
    'simpos_disk': ['psi/simpos_disk.py', 'demo', '--png', '@'],
    'files': ['psi/simpos_tools.py', 'files', '--png', '@'],
    'librarian': ['psi/simpos_tools.py', 'librarian', '--png', '@'],
    'boot_route': ['psi/test_boot_route.py', '--png', '@'],
    'whiteboard': ['psi/test_whiteboard.py', '--png', '@'],
    'tutorial': ['psi/tutorial.py', '--png', '@'],
    'tutorial:me': ['psi/tutorial.py', '--me', '--png', '@'],
    'windows': ['psi/winshot.py', '@'],
    'pmacs_kanji': shots('test_pmacs_kanji'),
    'pmacs_followups': shots('test_pmacs_followups'),
    'kl1dev': ['psi/kl1dev.py', 'replay', 'psi/kl1dev_tapes/primer.json', '--png', '@'],
    'kl1graph': ['psi/kl1graph.py', 'replay', 'psi/kl1graph_tapes/clause.json', '--shots', '@/kl1graph'],
}
for _app, _routes in (('cal_esp', ('start', 'contexts', 'debugger')), ('fuzclust', ('single', 'self')),
                      ('kwic_esp', ('start', 'dtc', 'dbm', 'sheet', 'sheet_exit')), ('papyrus', ('start', 'manual')),
                      ('utter', ('held', 'repair', 'control'))):
    for _r in _routes:
        RUNS['%s:%s' % (_app, _r)] = app(_app, '--route', _r)
for _r in ('shell', 'debugger', 'menus'):
    RUNS['simpos_shell:' + _r] = app('simpos_shell', _r)
for _r in ('extract', 'analyse', 'show', 'edit', 'wkm'):
    RUNS['sum:' + _r] = app('sum', '--session', _r)
for _r in ('doc', 'tsl', 'tsl_save', 'port', 'execute'):
    RUNS['mendels:' + _r] = ['psi/mendels.py', 'replay', 'psi/mendels_tapes/%s.json' % _r, '--lenient', '--png',
                             '@/end.png']
RUNS['cil'] = app('cil', '--route', 'start')
# minutes on the engine, most of an hour on kl0.py, where lockstep_all.py's
# `cil:session` compares every command drawn
ENGINE = {'cil:' + r: app('cil', '--route', r) for r in ('session', 'graphic_inspector', 'tools')}


def one(job):
    name, engine, d = job
    out = os.path.join(d, name.replace(':', '_') + ('_engine' if engine else '_kl0'))
    os.makedirs(out)
    env = dict(os.environ, PSI_ENGINE='native' if engine else '')
    t = time.time()
    p = subprocess.run([sys.executable] + [a.replace('@', out) for a in {**RUNS, **ENGINE}[name]], cwd=PIM, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    files = {}
    for f in sorted(glob.glob(os.path.join(out, '**', '*.png'), recursive=True)):
        with open(f, 'rb') as fh:
            files[os.path.relpath(f, out)] = fh.read()
    return name, engine, files, p.returncode, p.stdout, time.time() - t


def main(argv):
    sys.path.insert(0, os.path.join(PIM, 'psi'))
    import windev
    jobs, names, only = max(1, os.cpu_count() - 1), [], False
    it = iter(argv)
    for a in it:
        if a == '-j':
            jobs = int(next(it))
        elif a == '--engine-only':
            only = True
        else:
            names.append(a)
    names = names or list(RUNS) + list(ENGINE)

    def dots(png):
        return hashlib.sha256(b''.join(r.to_bytes(160, 'big') for r in windev.png_rows(png))).digest()
    got, bad, pairs, drawn = {}, [], 0, set()
    with tempfile.TemporaryDirectory() as d, concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        work = [(n, e, d) for n in names for e in ((True,) if only or n in ENGINE else (True, False))]
        for f in concurrent.futures.as_completed([ex.submit(one, j) for j in work]):
            name, engine, files, rc, out, dt = f.result()
            got[name, engine] = files, rc, out
            if engine:
                drawn |= {dots(v) for v in files.values()}
            if not (name, True) in got or not (name, False) in got and not only and name not in ENGINE:
                continue
            (a, ra, oa), k = got[name, True], got.get((name, False))
            same = bool(a) if k is None else bool(a) and a == k[0] and ra == k[1]
            pairs += 0 if k is None else sum(k[0].get(f) == v for f, v in a.items())
            print('%-22s %3d screens  %s' % (name, len(a), 'drawn (the engine only)' if k is None and same else
                                             'the same on both' if same else 'DIFFERENT'), flush=True)
            if not same:
                bad.append(name)
                if k is not None:
                    print('    differ: %s; exit %s %s' % (sorted(f for f in set(a) | set(k[0]) if a.get(f) != k[0].get(f)),
                                                          ra, k[1]))
                print('    ' + oa[-600:].replace('\n', '\n    '))
    found, not_ = [], []
    for f in sorted(glob.glob(os.path.join(SCREENS, '*.png'))):
        with open(f, 'rb') as fh:
            data = fh.read()
        try:
            (found if dots(data) in drawn else not_).append(os.path.basename(f)[:-4])
        except (AssertionError, OverflowError, IndexError):
            not_.append(os.path.basename(f)[:-4] + ' (no 1-bit frame)')
    print('%d screens equal on both; %d of the %d committed screens are among the engine\'s, dot for dot'
          % (pairs, len(found), len(found) + len(not_)))
    if len(names) == len(RUNS) + len(ENGINE):
        print('not drawn by these sessions: ' + ', '.join(not_))
    print('%d of %d sessions DIFFERENT: %s' % (len(bad), len(names), ' '.join(bad)) if bad else
          'all %d sessions the same' % len(names))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
