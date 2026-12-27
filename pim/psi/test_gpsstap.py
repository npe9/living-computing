#!/usr/bin/env python3
"""gpsstap (IFS No.60; psi/gpsstap.py): its ESP half replayed against the
packets of the two live runs (psi/app_tapes/gpsstap_*.json, PIMOS on
ref/native), 15 trucks, ITM-A and ITM-S.  About 75 s; no checkpoint needed.

    python3 psi/test_gpsstap.py

The archive prints no result, so the answer is checked against the example's
own files (ex15/agentN.plan0): the lateness each truck starts with, and that
the plans written at the end are what the moves announced on the way make of
the plans at the start, no delivery lost or made twice.
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gpsstap as G  # noqa: E402

TAPES = os.path.join(HERE, 'app_tapes')
MOVE = re.compile(r'\{\d+,\d+,(\d+|\[\d+,\d+\]),\{?(\d+),(\d+),(-?\d+),(-?\d+)\}')


class Drive:
    """the checks both algorithms share"""
    drive = None

    @classmethod
    def setUpClass(cls):
        cls.app = G.DRIVES[cls.drive]
        cls.res, cls.psi, cls.left, cls.tape = cls.app.replay(os.path.join(TAPES, 'gpsstap_%s.json' % cls.drive))
        cls.sent = [t for c, t in cls.psi.sent if c == 3]
        cls.first = {}
        for n, raw in cls.app.members().items():
            m = re.match(r'gpsstap/ex15/agent(\d+)\.plan0$', n)
            if m:
                cls.first[int(m.group(1))] = G.summary(raw.decode('latin-1'))

    def moves(self):
        """(tasks given, tasks taken, from, to, how much less late each is)"""
        for t in self.sent:
            m = MOVE.match(t)
            if m:
                tasks = [int(x) for x in re.findall(r'\d+', m.group(1))]
                a, b, da, db = map(int, m.groups()[1:])
                yield tasks[:1], tasks[1:], a, b, da, db

    def test_session_to_its_end(self):
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.res['screen'], self.tape['result']['screen'])
        self.assertEqual(self.tape['result']['not_typed'], [])
        self.assertEqual(self.app.screens_differ(self.psi), [])

    def test_the_start(self):
        """fifteen trucks, each as late as its file says"""
        got = dict(map(int, m.groups()) for m in (re.match(r'\{\d+,0,0,(\d+),(\d+)\}', t) for t in self.sent) if m)
        self.assertEqual(got, {n: late for n, (late, _t) in self.first.items()})
        self.assertEqual((len(got), sum(got.values())), (15, 1642))

    def test_the_plans(self):
        """the written plans: every move applied to the first ones gives
        each truck's deliveries, every change of lateness its lateness"""
        late = {n: x for n, (x, _t) in self.first.items()}
        tasks = {n: set(t) for n, (_x, t) in self.first.items()}
        for given, taken, a, b, da, db in self.moves():
            if a == b:
                continue
            late[a], late[b] = late[a] - da, late[b] - db
            tasks[a], tasks[b] = tasks[a] - set(given) | set(taken), tasks[b] - set(taken) | set(given)
        plans = {int(n): p for n, p in self.tape['result']['plans'].items()}
        self.assertEqual({n: p[0] for n, p in plans.items()}, late)
        self.assertEqual({n: sorted(p[1]) for n, p in plans.items()}, {n: sorted(t) for n, t in tasks.items()})
        self.assertEqual(sum(len(p[1]) for p in plans.values()), len({t for _x, p in self.first.values() for t in p}))
        self.assertEqual(sum(late.values()), self.total)


class Async(Drive, unittest.TestCase):
    drive, total = 'async', 881

    def test_compiled_whole(self):
        ts, rep = self.app.compile_esp()
        self.assertEqual((len(ts), rep), (11, dict(dropped=[], failed={}, refused=[])))

    def test_arrow_head(self):
        """pAgentEW.esp drawArc/3's arrow, drawn and taken away within one
        turn, so no shot shows it: asin/3 in radians, and draw_fan/9 the arc
        with its two radii"""
        import math
        import kl0 as K
        import windev
        m = self.psi.m
        for x in (-1.0, -0.5, 0.0, 0.3, 1.0):
            (r,) = K.call_class_method(m, 'simpos##mathematical_functions', 'asin', [K.Flt.of(x), K.Var()])
            self.assertAlmostEqual(K.deref(r[1]).value, math.asin(x), places=5)
        w = K.Var()
        opts = K.NIL
        for name, a, b in (('position', 900, 10), ('size', 200, 200)):
            opts = K.Cons(K.Vec([K.Atom(name), a, b]), opts)
        (r,) = K.call_class_method(m, 'simpos##essential_window', 'create', [opts, w])
        w = K.deref(r[1])
        list(m.solve_send(w, 'activate', [w]))
        frame = windev.device(m).frame

        def ink():
            rows = frame.get_rect(None, 0, 0, 1280, 300)
            return {(x, y) for y in range(300) for x in range(880, 1110) if rows[y] >> (1279 - x) & 1}
        before = ink()
        list(m.solve_send(w, 'draw_fan', [100, 100, 40, 0, 90, 1, K.Atom('solid'), K.Atom('exclusive_or'), w]))
        got = before ^ ink()
        x0, y1 = min(x for x, _y in got), max(y for _x, y in got)
        # a quarter circle of radius 40: its two radii, straight, and its arc
        self.assertEqual({(x0, y1 - k) for k in range(1, 39)} - got, set())
        self.assertEqual({(x0 + k, y1) for k in range(1, 39)} - got, set())
        self.assertTrue(any((x0 + 28 + d, y1 - 28) in got for d in (-1, 0, 1)))
        self.assertNotIn((x0 + 14, y1 - 14), got)


class Sync(Drive, unittest.TestCase):
    drive, total = 'sync', 479


if __name__ == '__main__':
    unittest.main(verbosity=2)
