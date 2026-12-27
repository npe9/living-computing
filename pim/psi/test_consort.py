#!/usr/bin/env python3
"""CONSORT (IFS No.63; psi/consort.py): its questions read from a file on
kl0, and the packets of the live run (psi/app_tapes/consort.json, the solver
on ref/native) replayed.  About 15 s; no checkpoint needed.

    python3 psi/test_consort.py

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| gett/2 without the system operators | setUpClass (the tape is left) |
| the return key to no window | setUpClass (the tape is left) |
| one question changed | setUpClass (the tape is left) |
| text wrapped one column late (app_link put_cells) | test_screens |
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import consort  # noqa: E402
import desq  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'consort.json')


class Consort(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = consort.APP.replay(TAPE)
        cls.talk = desq.talk(cls.tape)

    def test_the_same_files(self):
        """consort.tar.Z's KL1 half is desq.tar.Z's, byte for byte"""
        def kl1(app, prefix):
            return {n[len(prefix):]: raw for n, raw in app.members().items() if n.startswith(prefix + 'kl1_source/')}
        mine = kl1(consort.APP, 'consort/src/')
        self.assertEqual(len(mine), 76)
        self.assertEqual(mine, kl1(desq.APP, 'desq/src/'))

    def test_session_to_its_end(self):
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.tape['result']['pimos'], 'nothing left to run, 931 goals waiting')
        self.assertEqual(self.psi.pimos_window().split()[-4:], ['T', '=', '0', '[9]'])

    def test_answers(self):
        """each relation taken; the ranges narrow, and never lose the exact
        ones (x, y in [3, 7], p in [21, 25]); the three answers to
        evaluate: true of every value, of none, of some"""
        answers = [a for _q, a in self.talk]
        self.assertEqual(answers[:3], ['answer(ok)', 'answer([(new_env,key(1)),(old_env,key(0))])', 'answer(set)'])
        self.assertEqual([a for q, a in self.talk if q.startswith('enter_relation')], ['answer(success)'] * 4)
        first, second = desq.results(self.tape)
        for v, (lo, hi) in dict(x=(3, 7), y=(3, 7), p=(21, 25)).items():
            for table in (first, second):
                a, b = table[v]
                self.assertTrue((a is None or a <= lo) and (b is None or b >= hi), (v, table[v]))
            self.assertNotEqual(first[v], second[v])
        self.assertEqual(second['x'], (2.333333, 7.9))
        self.assertEqual(answers[-3:], ['answer(success)', 'answer(fail)', 'answer(suspend)'])

    def test_screens(self):
        self.assertEqual(consort.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
