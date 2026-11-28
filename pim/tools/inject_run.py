#!/usr/bin/env python3
"""Plant a bug, run the named tests, restore, and print one line per
injection: the PSI-side injection procedure (psi/test_*.py headers'
"Injections, OBSERVED" tables), done by one command.

    python3 tools/inject_run.py SPEC.json [--only NAME ...] [--timeout SEC]
    python3 tools/inject_run.py --file F --old TEXT --new TEXT --test T [--test T ...]
                                [--name NAME] [--expect test_a,test_b] [--timeout SEC]

SPEC.json (see tools/injections/):
    {"tests": ["psi/test_mendels.py", ...],          default tests
     "injections": [{"name": ..., "file": "psi/mendels.py",
                     "old": ..., "new": ...,          or "patches": [{file, old, new}, ...]
                     "tests": [...],                  optional, replaces the default
                     "expect": ["test_x", ...]}]}     optional: the documented failed set
A test is a path relative to pim/, optionally FILE::K1,K2 to pass each K
to unittest as `-k K`.  Each file runs as `python3 FILE -v` from pim/, the
test files of one injection in parallel, each in its own process group
(a timeout kills that group only).

The procedure, for each injection:
  1. The tests run once on the clean tree (the baseline); any failure there
     stops the run before anything is planted.
  2. Each OLD must occur exactly once in its file.  The file is backed up
     outside the tree (refused if a backup is left over from a run that
     did not finish), and OLD replaced by NEW.
  3. The tests run.  Failed = the FAIL:/ERROR: tests, plus TIMEOUT or
     CRASH (non-zero exit with no failed test named).
  4. Restore by reversing the exact patch (NEW at the recorded offset back
     to OLD; the file must still hold exactly the injected bytes, else the
     run stops and keeps the backup), then the bytes are compared with the
     backup and the file's original mtime is put back.  Never git checkout.
  5. One line: NAME caught / NOT caught, the failed tests, and against
     EXPECT: match or MISMATCH.
Exit 0 when every injection is caught and every EXPECT matches.
"""
import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

PIM = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
BACKUPS = os.path.join(tempfile.gettempdir(), 'pim_inject_run')
FAILED_RE = re.compile(r'^(FAIL|ERROR): (\w+) \(')
LIVE = set()          # the test processes this run started (their groups are killed on exit)


class Stop(Exception):
    pass


def split_test(t):
    f, _, ks = t.partition('::')
    return f, [k for k in ks.split(',') if k]


def run_test(t, timeout):
    """-> (label, failed set) for one test file"""
    f, ks = split_test(t)
    cmd = [sys.executable, f, '-v'] + [a for k in ks for a in ('-k', k)]
    p = subprocess.Popen(cmd, cwd=PIM, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, start_new_session=True)
    LIVE.add(p)
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)     # this test's own group only
        p.communicate()
        return {'TIMEOUT %s' % os.path.basename(f)}
    finally:
        LIVE.discard(p)
    failed = {m.group(2) for m in map(FAILED_RE.match, out.splitlines()) if m}
    if p.returncode != 0 and not failed:
        failed = {'CRASH %s rc=%d' % (os.path.basename(f), p.returncode)}
    return failed


def run_tests(tests, timeout):
    with ThreadPoolExecutor(max_workers=len(tests)) as ex:
        sets = list(ex.map(lambda t: run_test(t, timeout), tests))
    return set().union(*sets)


def backup_path(path):
    return os.path.join(BACKUPS, hashlib.sha1(path.encode()).hexdigest()[:16] + '.bak')


class Planted:
    """the patches of one injection, planted on enter and reversed on exit"""

    def __init__(self, patches):
        self.patches = patches
        self.done = []

    def __enter__(self):
        os.makedirs(BACKUPS, exist_ok=True)
        try:
            for pt in self.patches:
                self.plant(pt)
        except BaseException:
            self.__exit__()
            raise
        return self

    def plant(self, pt):
        path = os.path.join(PIM, pt['file'])
        old, new = pt['old'].encode(), pt['new'].encode()
        bak = backup_path(path)
        if os.path.exists(bak):
            raise Stop('a backup is left over from an unfinished run: %s (for %s); restore'
                       ' or remove it by hand' % (bak, pt['file']))
        orig = open(path, 'rb').read()
        if orig.count(old) != 1:
            raise Stop('%s: OLD occurs %d times (must be exactly once): %r'
                       % (pt['file'], orig.count(old), pt['old'][:80]))
        st = os.stat(path)
        with open(bak, 'wb') as f:
            f.write(orig)
        i = orig.index(old)
        injected = orig[:i] + new + orig[i + len(old):]
        with open(path, 'wb') as f:
            f.write(injected)
        self.done.append((path, i, old, new, injected, (st.st_atime_ns, st.st_mtime_ns), bak))

    def __exit__(self, *exc):
        errors = []
        while self.done:
            path, i, old, new, injected, times, bak = self.done.pop()
            cur = open(path, 'rb').read()
            if cur != injected:
                errors.append('%s changed while injected; backup kept at %s' % (path, bak))
                continue
            restored = cur[:i] + old + cur[i + len(new):]
            orig = open(bak, 'rb').read()
            if restored != orig:
                errors.append('%s: the reversed patch is not the backup; backup kept at %s'
                              % (path, bak))
                continue
            with open(path, 'wb') as f:
                f.write(restored)
            os.utime(path, ns=times)
            if open(path, 'rb').read() != orig:
                errors.append('%s: restore did not compare equal; backup kept at %s' % (path, bak))
                continue
            os.remove(bak)
        if errors:
            raise Stop('; '.join(errors))
        return False


def patches_of(inj):
    if 'patches' in inj:
        return inj['patches']
    return [dict(file=inj['file'], old=inj['old'], new=inj['new'])]


def main(argv):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('spec', nargs='?')
    ap.add_argument('--only', action='append', default=[])
    ap.add_argument('--timeout', type=float, default=900)
    ap.add_argument('--file')
    ap.add_argument('--old')
    ap.add_argument('--new')
    ap.add_argument('--test', action='append', default=[])
    ap.add_argument('--name', default='injection')
    ap.add_argument('--expect')
    a = ap.parse_args(argv[1:])
    if a.spec:
        with open(a.spec) as f:
            spec = json.load(f)
    elif a.file and a.old is not None and a.new is not None and a.test:
        inj = dict(name=a.name, file=a.file, old=a.old, new=a.new)
        if a.expect is not None:
            inj['expect'] = [e for e in a.expect.split(',') if e]
        spec = dict(tests=a.test, injections=[inj])
    else:
        ap.print_help()
        return 2
    injs = [i for i in spec['injections'] if not a.only or i['name'] in a.only]
    if not injs:
        print('inject_run: no injection selected')
        return 2

    def handler(signum, _frame):
        raise KeyboardInterrupt('signal %d' % signum)
    signal.signal(signal.SIGTERM, handler)
    for inj in injs:                     # every OLD exactly once, before any run
        for pt in patches_of(inj):
            k = open(os.path.join(PIM, pt['file']), 'rb').read().count(pt['old'].encode())
            if k != 1:
                print('inject_run: %s: %s: OLD occurs %d times (must be exactly once): %r'
                      % (inj['name'], pt['file'], k, pt['old'][:80]))
                return 1
    test_sets = {tuple(i.get('tests') or spec['tests']) for i in injs}
    alltests = sorted({t for ts in test_sets for t in ts})
    base = run_tests(alltests, a.timeout)
    if base:
        print('inject_run: baseline FAILS before anything is planted: %s' % ', '.join(sorted(base)))
        return 1
    print('baseline: %s pass' % ', '.join(alltests))
    width = max(len(i['name']) for i in injs)
    bad = 0
    try:
        for inj in injs:
            tests = inj.get('tests') or spec['tests']
            with Planted(patches_of(inj)):
                failed = run_tests(tests, a.timeout)
            exp = ''
            if 'expect' in inj:
                ok = failed == set(inj['expect'])
                exp = '  expect: %s' % ('match' if ok else 'MISMATCH (documented %s)'
                                        % (', '.join(sorted(inj['expect'])) or 'none'))
                bad += not ok
            bad += not failed
            print('%-*s  %-10s  failed: %s%s' % (width, inj['name'],
                                                 'caught' if failed else 'NOT caught',
                                                 ', '.join(sorted(failed)) or '-', exp))
    except Stop as e:
        print('inject_run: STOPPED: %s' % e)
        return 1
    finally:
        for p in list(LIVE):             # an interrupt: our own test groups only
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    print('inject_run: %d injections, %s' % (len(injs), 'all caught, as documented' if not bad
                                             else '%d not caught or not as documented' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
