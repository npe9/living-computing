#!/usr/bin/env python3
"""Discriminating checks of the native N-PE System (OURS, multicore_plan.md
S3): each fault is planted natively, the rungs M1-M4 (ref/pimm/m1_gc.py,
m2_read.py, m3_gc.py, m4_shoen.py, unchanged) are run on it with
m_native.py, and the rungs whose stdout is no longer byte-identical to
pimm_pe.py's are printed against the set this file records as OBSERVED.

    python3 ref/native/pe_inject.py BASEDIR WORKDIR [--jobs N] [NAME ...]

BASEDIR holds each rung's stdout on pimm_pe.py (NAME.out; made there if
missing).  WORKDIR gets the crate copies, their builds and the outputs
(delete it after).  A fault is either a run-time flag of the native
System (PE_NATIVE_INJECT, src/pe.rs INJ_*: the same faults as
m6_mgtpn.py's M6_INJECT and two more), or a text patch in a private copy
of the crate (as ref/native/inject.py; never in ref/native/src).  A rung
"catches" when its stdout is not byte-identical or it exits non-zero
(how: its FAIL lines, the error that ended it, or a timeout); its stderr
is kept beside its stdout.  The control `none` (no fault) must be caught
by none.  Exit status 0 if every injection's caught set is its OBSERVED
one and none but the control is empty.
"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PIMM = os.path.join(HERE, '..', 'pimm')
RUNGS = ['m1_gc', 'm2_read', 'm3_gc', 'm4_shoen']

# name: (flag, None, None, OBSERVED) or (file, old, new, OBSERVED) --
# OBSERVED is what the run gave, written here after it (AGENTS.md: the
# observed set, not the predicted one)
INJECTIONS = {
    # the control: no fault, the same harness; must be caught by none
    'none': ('flag', None, None, []),
    # every Goal@node(K) made on this PE (M6_INJECT local)
    'local': ('flag', None, None, ['m1_gc', 'm2_read', 'm3_gc', 'm4_shoen']),
    # each pair's channel LIFO, not FIFO (M6_INJECT lifo)
    'lifo': ('flag', None, None, ['m4_shoen']),
    # an exported variable bound without waking its goals (M6_INJECT nowake)
    'nowake': ('flag', None, None, ['m2_read', 'm3_gc', 'm4_shoen']),
    # a unification of an external cell sends nothing
    'no_unify': ('flag', None, None, ['m1_gc', 'm2_read', 'm3_gc', 'm4_shoen']),
    # current_node's number 0 on every PE
    'node0': ('flag', None, None, ['m1_gc', 'm4_shoen']),
    # a black ID passed on with all but one of its WEC, not half
    'wec_not_halved': ('src/pe.rs',
                       '            let half = wec >> 1;\n            self.imp_mut(cell.v)?.wec = Some(wec - half);',
                       '            let half = wec - 1;\n            self.imp_mut(cell.v)?.wec = Some(wec - half);',
                       ['m3_gc']),
}

# Faults M1-M4 do not show (run 2026-12-10): kept so that no one reads
# them as covered.  `pe_inject.py --not-reached` runs them as the others.
# - oldwait and dict_update_moves: pe_tracediff.py --check m3_gc and
#   m4_shoen under them are IDENTICAL, every line: the rungs never wait
#   on one external cell with itself, and no dict whose order a rung's
#   output or a message follows has a key updated (`sent` is printed
#   sorted).  M6's N>1 setups would reach oldwait, but on master they
#   stop at the merger refusal first.
# - deliver_high_first: it changes the run (pe_tracediff.py --check
#   m3_gc: first difference at line 8,245; m4_shoen: at 11,142), but no
#   printed field: the rungs' checks hold under either delivery order.
NOT_REACHED = {
    # X = Y on one external cell refused, as before M6 (M6_INJECT oldwait)
    'oldwait': ('flag', None, None, None),
    # the messages for a PE delivered from the higher-numbered sender first
    'deliver_high_first': ('src/pe.rs',
                           '        let n = self.n();\n        for s_ in 0..n {\n            if s_ == k {',
                           '        let n = self.n();\n        for s_ in (0..n).rev() {\n            if s_ == k {',
                           None),
    # a Python dict's updated key moved to the end (insertion order lost)
    'dict_update_moves': ('src/pyd.rs',
                          '        if let Some(&i) = self.idx.get(&k) {\n            self.slots[i].as_mut().unwrap().1 = v;\n            return;\n        }',
                          '        if self.idx.contains_key(&k) {\n            self.remove(&k);\n        }',
                          None),
}


TIMEOUT = 1800      # seconds a rung may take (pimm_pe.py's slowest, M4, takes about 200)


def sh(cmd, out, env=None, cwd=None):
    """cmd's stdout to out, its stderr to out + '.err'; its exit status
    (None: killed at TIMEOUT)"""
    with open(out, 'w') as f, open(out + '.err', 'w') as e:
        try:
            return subprocess.run(cmd, stdout=f, stderr=e, env=env, cwd=cwd, timeout=TIMEOUT).returncode
        except subprocess.TimeoutExpired:
            return None


def baseline(base, rung):
    p = os.path.join(base, rung + '.out')
    if not os.path.exists(p):
        sh([sys.executable, os.path.join(PIMM, rung + '.py')], p)
    with open(p) as f:
        return f.read()


def build(work, name):
    f, old, new, _obs = INJECTIONS[name]
    if f == 'flag':
        return os.path.join(HERE, 'target', 'release', 'pimnative'), '' if name == 'none' else name
    d = os.path.join(work, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    shutil.copytree(os.path.join(HERE, 'src'), os.path.join(d, 'src'))
    for x in ('Cargo.toml', 'Cargo.lock'):
        if os.path.exists(os.path.join(HERE, x)):
            shutil.copy(os.path.join(HERE, x), d)
    p = os.path.join(d, f)
    with open(p) as fh:
        text = fh.read()
    if text.count(old) != 1:
        raise SystemExit('pe_inject %s: the text to replace is in %s %d times' % (name, f, text.count(old)))
    with open(p, 'w') as fh:
        fh.write(text.replace(old, new))
    tgt = os.path.join(work, 'target-' + name)
    b = subprocess.run(['cargo', 'build', '--release', '--quiet', '--manifest-path', os.path.join(d, 'Cargo.toml'),
                        '--target-dir', tgt], capture_output=True, text=True)
    if b.returncode:
        raise SystemExit('pe_inject %s: the build failed\n%s' % (name, b.stderr[-2000:]))
    return os.path.join(tgt, 'release', 'pimnative'), ''


def one(base, work, name, rung, binary, flag):
    """rung run on the fault: (rung, differs from pimm_pe.py, how)"""
    env = dict(os.environ, PIMNATIVE_BIN=binary, PE_NATIVE_INJECT=flag,
               PE_NATIVE_TMP=os.path.join(work, 'tmp'))
    os.makedirs(env['PE_NATIVE_TMP'], exist_ok=True)
    out = os.path.join(work, '%s.%s.out' % (name, rung))
    code = sh([sys.executable, os.path.join(HERE, 'm_native.py'), rung], out, env=env)
    with open(out) as f:
        got = f.read()
    with open(out + '.err') as f:
        err = [x for x in f.read().split('\n') if x.strip() and not x.startswith('m_native:')]
    fails = sum(1 for x in got.split('\n') if x.startswith('FAIL'))
    if code is None:
        how = 'TIMEOUT'
    elif code != 0 and err:
        how = 'exit %d, %s' % (code, err[-1][:100])
    elif fails:
        how = '%d FAIL lines' % fails
    else:
        how = 'exit %s, output differs' % code
    return rung, got != baseline(base, rung) or code != 0, how


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    base, work = argv[1], argv[2]
    jobs = int(argv[argv.index('--jobs') + 1]) if '--jobs' in argv else 4
    if '--not-reached' in argv:
        INJECTIONS.update({k: v[:3] + ([],) for k, v in NOT_REACHED.items()})
    names = [a for a in argv[3:] if a in INJECTIONS] or list(INJECTIONS)
    os.makedirs(base, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    with ThreadPoolExecutor(len(RUNGS)) as ex:
        list(ex.map(lambda r: baseline(base, r), RUNGS))
    built = {}
    with ThreadPoolExecutor(jobs) as ex:
        for name, b in zip(names, ex.map(lambda n: build(work, n), names)):
            built[name] = b
    jobs_ = [(n, r) for n in names for r in RUNGS]
    with ThreadPoolExecutor(jobs) as ex:
        res = list(ex.map(lambda nr: (nr[0],) + one(base, work, nr[0], nr[1], *built[nr[0]]), jobs_))
    ok = True
    for name in names:
        caught = [r for n, r, differs, _h in res if n == name and differs]
        hows = {r: h for n, r, _d, h in res if n == name}
        obs = INJECTIONS[name][3]
        mark = 'as recorded' if obs == caught else 'OBSERVED %r' % (obs,)
        if obs != caught or (not caught and name != 'none'):
            ok = False
        print('pe_inject %s: caught by %s %s%s' % (
            name, ', '.join(caught) or 'NONE', mark,
            ''.join('\n    %s: %s' % (r, hows[r]) for r in caught)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
