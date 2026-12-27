#!/usr/bin/env python3
"""ref/psinative's own checks (OURS), under a minute, no checkpoint:

    python3 ref/psinative/test_psinative.py

The engine against kl0.py on programs made to reach every native
instruction arm that psi/test_kl0.py's do not count, in lockstep
(lockstep.py, the registers compared at every instruction), the planted
faults found, and the seams with kl0.py: what a session puts in place of
Machine.fail, Machine.dispatch and new_instance is called.

Injections (lockstep.py --inject, run by Lockstep.test_faults_found):
OBSERVED 2026-12-27, `var` DIFFERENT at instruction 5,000 (variables), `reg`
at 5,050 (registers), `slot` (choice points)."""
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
PROGRAM = os.path.join(HERE, 'tests', 'program.py')


def lockstep(*args):
    p = subprocess.run([sys.executable, os.path.join(HERE, 'lockstep.py'), *args], cwd=PIM,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.returncode, p.stdout


class Lockstep(unittest.TestCase):
    def test_program(self):
        rc, out = lockstep('--every', '1', PROGRAM)
        self.assertEqual(rc, 0, out[-3000:])
        n = int(re.search(r'IDENTICAL, (\d+) instructions', out).group(1))
        self.assertGreater(n, 8000)

    def test_faults_found(self):
        for name, field in (('var', 'variables'), ('reg', 'registers'), ('slot', 'choice points')):
            rc, out = lockstep('--every', '50', '--inject', name, PROGRAM)
            self.assertEqual(rc, 1, name)
            m = re.search(r'DIFFERENT at instruction (\d+)', out)
            self.assertTrue(m and 5000 <= int(m.group(1)) < 5200, (name, out[:400]))
            a, b = [dict(x.rsplit(' ', 1) for x in ln.strip().split(None, 1)[1].split(', '))
                    for ln in out.splitlines()[1:3]]
            self.assertNotEqual(a[field], b[field], (name, out[:400]))


class Seams(unittest.TestCase):
    """what other files put in kl0's place is seen by the engine"""
    CODE = r'''
import sys
sys.path.insert(0, %(psi)r)
import kl0 as K, espc, psinative
T = """class t has
:make(C, O) :- :new(C, O);
:pick(C, X) :- one(X), X >= 2;
instance
attribute a := 1, b := "xy", c := nil;
local
one(1); one(2);
end."""
(t,), _f = espc.compile_text(T, 'user')
m, c = K.Machine(espc.library([t])), K.ClassRef('user##t')
def call(name, m=m):
    v = K.Var()
    n = sum(1 for _ in m.solve_send(c, name, [v, c]))
    return n, K.resolve(v)
assert call('make')[0] == 1
native, fell, _s, _m = psinative.stats(m)
assert native > 0 and not fell, fell
seen = []
orig = K.new_instance
K.new_instance = lambda lib, cid, mm=None: seen.append(cid) or orig(lib, cid, mm)
call('make')
K.new_instance = orig
assert seen == ['user##t'], seen
fails = []
m2 = K.Machine(m.lib)
plain = m2.fail
m2.fail = lambda: (fails.append(1), plain())
call('pick', m2)
assert len(fails) == 2, fails      # 1 >= 2 fails; then the end's
sends = []
d = K.Machine.dispatch
K.Machine.dispatch = lambda mm, r, n, a, *x: sends.append((n, a)) or d(mm, r, n, a, *x)
call('make', K.Machine(m.lib))
K.Machine.dispatch = d
assert sends == [('make', 2), ('new', 2)], sends
# a string constant is a new one at each load; an object's string slot too
a, b = call('make'), call('make')
print('SEAMS OK')
'''

    def test_seams(self):
        p = subprocess.run([sys.executable, '-c', self.CODE % dict(psi=os.path.join(PIM, 'psi'))],
                           env=dict(os.environ, PSI_ENGINE='native'), capture_output=True, text=True)
        self.assertIn('SEAMS OK', p.stdout, p.stderr[-2000:])


if __name__ == '__main__':
    unittest.main()
