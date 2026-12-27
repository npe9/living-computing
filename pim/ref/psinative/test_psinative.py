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


class Screen(unittest.TestCase):
    """screen.py's operations against psi/winfb.py's own"""

    def test_same_as_winfb(self):
        import importlib.util
        import random
        sys.path.insert(0, HERE)
        import screen
        mods = []
        for _ in range(2):
            spec = importlib.util.spec_from_file_location('winfb_%d' % len(mods), os.path.join(PIM, 'psi', 'winfb.py'))
            mods.append(importlib.util.module_from_spec(spec))
            spec.loader.exec_module(mods[-1])
        ref, new = mods
        screen.install(new)
        rnd = random.Random(20261227)
        a, b = ref.Frame(), new.Frame()
        done = {}
        for i in range(6000):
            if i % 3 == 0:
                # draw on the frame or on an area of the save memory
                pitch = rnd.randrange(1, 9)
                a.dst = b.dst = rnd.choice([None, None, (rnd.randrange(60000), pitch, 16 * pitch - rnd.randrange(16),
                                                         rnd.randrange(1, 60))])
            sw, sh = a.dims(a.dst)
            x, y = rnd.randrange(sw + 40), rnd.randrange(sh + 40)
            r = rnd.randrange(5)
            op = rnd.choice(['line', 'line', 'line', 'line', 'save_area', 'restore', 'fill', 'copy'])
            if op == 'line':
                n, k = rnd.choice([0, 1, 15, 16, 17, 40, 300]), rnd.randrange(4)
                x2, y2 = max(0, x + (0, n, -n, n)[k]), max(0, y + (n, 0, 0, 7)[k])
                if rnd.random() < .3 and not k:
                    y, y2 = y2, y
                args = (x, y, x2, y2, rnd.randrange(4), rnd.choice([0xffff, 0xf0f0, 0x8001, 0x1234, 0]), r)
            elif op == 'save_area':
                args = (rnd.randrange(9), x, y, rnd.randrange(200), rnd.randrange(60), rnd.randrange(60000))
            elif op == 'restore':
                args = (rnd.randrange(9), r)
            elif op == 'fill':
                args = (x, y, rnd.randrange(200), rnd.randrange(60), r)
            else:
                args = (x, y, rnd.randrange(200), rnd.randrange(60), rnd.randrange(sw), rnd.randrange(sh), r)
            sa, sb = getattr(a, op)(*args), getattr(b, op)(*args)
            done[op, sa] = done.get((op, sa), 0) + 1
            self.assertEqual(sa, sb, (op, args))
            self.assertEqual(a.rows, b.rows, (op, args, a.dst))
            if i % 50 == 0 or op == 'save_area':
                self.assertEqual(a.save, b.save, (op, args, a.dst))
        self.assertEqual(a.save, b.save)
        self.assertGreater(done['line', ref.OK], 2000)
        self.assertGreater(done['restore', ref.OK], 300)


class QuickStart(unittest.TestCase):
    """PSINATIVE_CACHE (the launchers'): the same session from the cache"""

    def test_same_session(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            ev, cache = os.path.join(d, 'ev'), os.path.join(d, 'cache')
            live = [sys.executable, 'tools/simpos_live.py']
            subprocess.run(live + ['compile', 'psi/live_sessions/debugger_dialogue.script', ev], cwd=PIM, check=True,
                           capture_output=True)
            outs = []
            for c in (None, cache, cache):
                env = dict(os.environ, PSI_ENGINE='native')
                env.pop('PSINATIVE_CACHE', None)
                if c:
                    env['PSINATIVE_CACHE'] = c
                p = subprocess.run(live + ['replay', ev, os.path.join(d, 'pbm')], cwd=PIM, env=env,
                                   capture_output=True, text=True)
                outs.append(re.search(r'sha256 (\w+), (\d+) dots', p.stdout).groups())
                self.assertEqual(p.returncode, 0, p.stderr[-800:])
            self.assertEqual(len(os.listdir(cache)), 2)
            self.assertEqual(outs[0], outs[1])
            self.assertEqual(outs[0], outs[2])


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
