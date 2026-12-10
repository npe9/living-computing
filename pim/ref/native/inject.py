#!/usr/bin/env python3
"""Discriminating checks of the native emulator (OURS, multicore_plan.md
S2 / A1): each fault is planted in a private copy of the crate (never
in ref/native/src), built, and the oracle programs are run on it with
fep_bridge.py; the programs no longer IDENTICAL to the pin are printed
against the set this file records as OBSERVED.

    python3 ref/native/inject.py SNAPDIR WORKDIR [--jobs N] [NAME ...]

WORKDIR gets the copies and their builds (delete it after).  Exit
status 0 if every injection's caught set is its OBSERVED one and none is
empty.
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

KLIC = ['atomfunc', 'deriv', 'fact', 'hanoi', 'iotest', 'kkqueen', 'life', 'mastermind', 'merge',
        'parsetest', 'pascal', 'pp', 'primes', 'primesp', 'prio', 'puzzle', 'qlay', 'qsort', 'turtles',
        'vecstr', 'wave']
ALL = set(KLIC)

# name: (file, old, new, OBSERVED caught set) -- OBSERVED is what the run
# gave, written here after it (AGENTS.md: the observed set, not the
# predicted one)
INJECTIONS = {
    # divide truncating toward minus infinity (Python's //), not toward 0
    'divide_floor': ('src/instr.rs',
                     'let q = a.abs() / b.abs();\n            m.set_reg(z, w(INT, (if (a < 0) != (b < 0) { -q } else { q }) as u32));',
                     'let q = a.div_euclid(b);\n            m.set_reg(z, w(INT, q as u32));',
                     None),
    # one reduction counted twice at every execute
    'execute_counts_two': ('src/instr.rs',
                           'fn execute(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, c16: u32) -> Res {\n    m.reductions += 1;',
                           'fn execute(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, c16: u32) -> Res {\n    m.reductions += 2;',
                           None),
    # a string's words not given to the console (the S lines dropped)
    'console_no_s': ('src/instr.rs',
                     '            m.event(&format!("S {}", c.hex()));',
                     '            let _ = c;',
                     None),
    # the clock 424 instructions a tick, not 423
    'tick_424': ('src/word.rs',
                 'pub const INSTRUCTIONS_PER_TICK: u64 = 423;',
                 'pub const INSTRUCTIONS_PER_TICK: u64 = 424;',
                 None),
    # no collection ever (the request dropped)
    'gc_never': ('src/machine.rs',
                 '            self.gc_request = false;\n            crate::gc::collect(self)?;',
                 '            self.gc_request = false;',
                 None),
    # hash_on_constant matching a value of any tag
    'hash_any_tag': ('src/instr.rs',
                     '        if m.cell(e) == w(v.k(), v.v) {',
                     '        if m.cell(e).v == v.v {',
                     None),
    # a string element read one position on
    'string_element_next': ('src/machine.rs',
                            '        let sh = 32 - size * (i % per + 1);',
                            '        let sh = (32 - size * (i % per + 1) + 32 - size) % 32;',
                            None),
    # a woken goal not counted off the suspended
    'wake_keeps_nsusp': ('src/machine.rs',
                         '                    self.ready(g)?;\n                    self.nsusp -= 1;',
                         '                    self.ready(g)?;',
                         None),
}


def run(snap, work, name, jobs, programs):
    f, old, new, _obs = INJECTIONS[name]
    d = os.path.join(work, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    shutil.copytree(os.path.join(HERE, 'src'), os.path.join(d, 'src'))
    for x in ('Cargo.toml', 'Cargo.lock'):
        shutil.copy(os.path.join(HERE, x), d)
    p = os.path.join(d, f)
    with open(p) as fh:
        text = fh.read()
    if text.count(old) != 1:
        raise SystemExit('inject %s: the text to replace is in %s %d times' % (name, f, text.count(old)))
    with open(p, 'w') as fh:
        fh.write(text.replace(old, new))
    b = subprocess.run(['cargo', 'build', '--release', '--quiet', '--manifest-path', os.path.join(d, 'Cargo.toml'),
                        '--target-dir', os.path.join(work, 'target-' + name)], capture_output=True, text=True)
    if b.returncode:
        raise SystemExit('inject %s: the build failed\n%s' % (name, b.stderr[-2000:]))
    env = dict(os.environ, PIMNATIVE_BIN=os.path.join(work, 'target-' + name, 'release', 'pimnative'))
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'fep_bridge.py'), snap, os.path.join(d, 'out'),
                        '--jobs', str(jobs)] + programs, capture_output=True, text=True, env=env)
    caught = set()
    for line in r.stdout.splitlines():
        m = re.match(r'(\S+)\s+(IDENTICAL\*?|DIFF)\s', line)
        if m and m.group(2) == 'DIFF':
            caught.add(m.group(1))
        elif re.match(r'(\S+)\s+FAILED', line):
            caught.add(line.split()[0])
    shutil.rmtree(os.path.join(work, 'target-' + name))
    return caught


def main(argv):
    snap, work = argv[0], argv[1]
    jobs, names = 4, []
    rest = argv[2:]
    while rest:
        a = rest.pop(0)
        if a == '--jobs':
            jobs = int(rest.pop(0))
        else:
            names.append(a)
    names = names or list(INJECTIONS)
    bad = 0
    for n in names:
        caught = run(snap, work, n, jobs, KLIC)
        obs = INJECTIONS[n][3]
        ok = bool(caught) and (obs is None or caught == set(obs))
        bad += not ok
        print('%-20s caught %2d: %s%s' % (n, len(caught), ' '.join(sorted(caught)) or '-',
                                         '' if ok else '   (OBSERVED %s)' % (sorted(obs) if obs else obs)),
              flush=True)
    print('inject: %d of %d as recorded' % (len(names) - bad, len(names)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
