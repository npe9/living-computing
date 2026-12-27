#!/usr/bin/env python3
"""The PSI tests (psi/test_*.py) on the native engine and on kl0.py, in
parallel, a job a test class (OURS).

    python3 ref/psinative/run_tests.py                  both backends, every PSI test
    python3 ref/psinative/run_tests.py native           the engine only
    python3 ref/psinative/run_tests.py native test_kl0 test_chal
    python3 ref/psinative/run_tests.py -j 3 ...         three jobs at a time (default: the cores)

-v: each class as it ends, on stderr.  Prints a line a file: tests run, skipped, failed, seconds of processor
time; and the failures' names.  Exit 0 when nothing fails."""
import ast
import concurrent.futures
import glob
import os
import re
import resource
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PSI = os.path.join(HERE, '..', '..', 'psi')


def classes(path):
    """the unittest classes of a test file, or [None] to run it whole"""
    with open(path) as f:
        tree = ast.parse(f.read())
    out = [n.name for n in tree.body if isinstance(n, ast.ClassDef)
           and any(isinstance(x, ast.FunctionDef) and x.name.startswith('test') for x in n.body)]
    # a file with load_tests picks its own tests (a class there inherits
    # another file's, which naming the class would run too)
    own = any(isinstance(n, ast.FunctionDef) and n.name == 'load_tests' for n in tree.body)
    return out if 'unittest.main' in ast.unparse(tree) and out and not own else [None]


def one(job):
    backend, name, cls, timeout = job
    env = dict(os.environ)
    env.pop('PSI_ENGINE', None)
    if backend == 'native':
        env['PSI_ENGINE'] = 'native'
    cmd = [sys.executable, os.path.join(PSI, name + '.py')] + ([cls] if cls else [])
    t = time.time()
    try:
        p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           timeout=timeout, errors='replace')
        rc, out = p.returncode, p.stdout
    except subprocess.TimeoutExpired as e:
        rc, out = 'timeout', (e.stdout or b'').decode(errors='replace')
    ran = sum(int(x) for x in re.findall(r'^Ran (\d+) tests?', out, re.M))
    skip = sum(int(x) for x in re.findall(r'skipped=(\d+)', out))
    bad = re.findall(r'^(?:FAIL|ERROR): (.*)$', out, re.M)
    if rc != 0 and not bad:
        bad = ['%s %s: exit %s: %s' % (name, cls or '', rc, out.strip().splitlines()[-1:])]
    return backend, name, cls, ran, skip, bad, time.time() - t, out


def main(argv):
    jobs_n = os.cpu_count()
    timeout = 3000
    args = []
    it = iter(argv)
    for a in it:
        if a == '-j':
            jobs_n = int(next(it))
        elif a == '-t':
            timeout = int(next(it))
        elif a != '-v':
            args.append(a)
    backends = [a for a in args if a in ('native', 'kl0')] or ['native', 'kl0']
    names = [a for a in args if a not in ('native', 'kl0')] or sorted(
        os.path.basename(p)[:-3] for p in glob.glob(os.path.join(PSI, 'test_*.py')))
    jobs = [(b, n, c, timeout) for b in backends for n in names
            for c in classes(os.path.join(PSI, n + '.py'))]
    # the long files first
    size = {n: os.path.getsize(os.path.join(PSI, n + '.py')) for n in names}
    jobs.sort(key=lambda j: -size[j[1]])
    res = {}
    logs = os.environ.get('PSINATIVE_LOGS')
    with concurrent.futures.ThreadPoolExecutor(jobs_n) as ex:
        for f in concurrent.futures.as_completed([ex.submit(one, j) for j in jobs]):
            b, n, c, ran, skip, bad, dt, out = f.result()
            if bad or '-v' in argv:
                print('  %s %s %s: %s, %.0f s' % (b, n, c or '', 'FAILED %s' % bad if bad else 'ok', dt),
                      file=sys.stderr, flush=True)
            r = res.setdefault((n, b), [0, 0, [], 0.0])
            r[0] += ran
            r[1] += skip
            r[2] += bad
            r[3] += dt
            if logs and bad:
                with open(os.path.join(logs, '%s.%s.%s.log' % (b, n, c)), 'w') as f:
                    f.write(out)
    tot = {}
    for n in names:
        line = '%-28s' % n
        for b in backends:
            ran, skip, bad, dt = res[(n, b)]
            line += '  %s: %4d run %3d skipped %3d failed %7.1f s' % (b, ran, skip, len(bad), dt)
            t = tot.setdefault(b, [0, 0, 0, 0.0])
            for i, v in enumerate((ran, skip, len(bad), dt)):
                t[i] += v
        print(line)
    for b in backends:
        print('TOTAL %s: %d run, %d skipped, %d failed, %.0f s (jobs summed)' % ((b,) + tuple(tot[b])))
    fails = [(b, n, x) for (n, b), r in sorted(res.items()) for x in r[2]]
    for f in fails:
        print('FAILED %s %s %s' % f)
    print('children: %.0f s of processor time' % sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2]))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
