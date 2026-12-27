#!/usr/bin/env python3
"""ExReps (IFS No.6; psi/exreps.py): its ESP half replayed against the
packets of the three live runs (psi/app_tapes/exreps_*.json, PIMOS on
ref/native, 2 PEs): the ring with four queens, the reflective goodpath, the
mesh.  About 20 s; no checkpoint needed.

    python3 psi/test_exreps.py

No printed output of ExReps is held, so its answers are checked against the
problems themselves, worked out here.
"""
import itertools
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exreps  # noqa: E402

TAPES = os.path.join(HERE, 'app_tapes')


def replay(drive):
    app = exreps.DRIVES[drive]
    res, psi, left, tape = app.replay(os.path.join(TAPES, 'exreps_%s.json' % drive))
    return app, res, psi, left, tape


def sent(psi):
    """what PIMOS sent, PIMOS's space before an operator's atom taken out"""
    return [(c, t.replace(' ', '')) for c, t in psi.sent]


def answer(psi, functor):
    """the goal's text in the process window's `success` message"""
    (t,) = [t for c, t in sent(psi) if c == 6 and t.startswith('output([success,nl,goal,=,%s(' % functor)]
    return t[len('output([success,nl,goal,=,'):-2]


def ended(t, app, res, psi, left, tape):
    t.assertEqual((res['left'], left, res['ended']), ([], [], None))
    t.assertEqual(res['screen'], tape['result']['screen'])
    t.assertEqual(tape['result']['not_typed'], [])
    t.assertEqual(app.screens_differ(psi), [])


class Ring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_ = replay('ring')

    def test_compiled_whole(self):
        ts, rep = exreps.APP.compile_esp()
        self.assertEqual((len(ts), rep), (23, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """every action given, PIMOS with nothing left to run: check_halt/3's
        `halt` has ended the ring"""
        ended(self, *self.run_)
        self.assertTrue(self.run_[4]['result']['pimos'].startswith('nothing left to run'))

    def test_four_queens(self):
        """fourQueen/1's answer: every solution of the four queens, once"""
        got = [list(map(int, x.split(','))) for x in re.findall(r'\[(\d[\d,]*)\]', answer(self.run_[2], 'fourQueen'))]
        want = [list(p) for p in itertools.permutations((1, 2, 3, 4))
                if all(abs(p[i] - p[j]) != j - i for i in range(4) for j in range(i + 1, 4))]
        self.assertEqual(sorted(got), sorted(want))
        self.assertEqual(len(want), 2)

    def test_state_menu(self):
        """`state` in the process window shows the goal as it is"""
        self.assertIn((6, 'output([state,=,%s])' % answer(self.run_[2], 'fourQueen')), sent(self.run_[2]))

    def test_thrown_right(self):
        """d4queen's goals go round the ring as ps.kl1:216-222 writes them:
        q@right to PE 2, q@right@right to PE 3, lastQ@right@right@right to
        PE 4 (io 12: what a PE threw or caught; the arity `functor` counts
        has the name in it)"""
        got = [t.split('rnd,')[-1] for c, t in self.run_[2].sent if c == 12][:9]
        self.assertEqual(got[0], '(d4queen,2,[]),catch,1')
        self.assertIn('(lastQ,3,[right,right]),thw(right),1', got)
        self.assertIn('(lastQ,3,[right]),thw(right),2', got)
        self.assertIn('(lastQ,3,[]),thw(right),3', got)
        self.assertEqual([x for x in got if 'catch' in x][1:3], ['(q,3,[]),catch,3', '(lastQ,3,[]),catch,4'])


class Goodpath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_ = replay('goodpath')

    def test_session_to_its_end(self):
        ended(self, *self.run_)
        self.assertEqual({x for _e, x in self.run_[1]['answers']}, {'c'})

    def test_paths(self):
        """goodpath(a,d,X): X's tree read back as paths; the graph is
        ghc_link/7's twelve channels [To,-,From] (ps.kl1:353-370)"""
        text = self.run_[0].members()['exreps/ps.kl1'].decode('latin-1')
        text = text[text.index('clauses((ghc_link,7)'):text.index('clauses((node,6)')]
        edges = {(f, t) for t, f in re.findall(r'\[([a-e]),-,([a-e])\]', text)}
        self.assertEqual(len(edges), 12)

        def paths(at, seen):
            if at == 'a':
                return {'a'}
            return {p + at for f, t in edges if t == at and f not in seen for p in paths(f, seen | {f})}
        want = paths('d', {'d'})
        tree = answer(self.run_[2], 'goodpath')
        self.assertTrue(tree.startswith('goodpath(a,d,'))
        py = re.sub(r'\b(begin|[a-e])\b', r"'\1'", tree[len('goodpath(a,d,'):-1]).replace('bt(', '(')

        def read(t):
            n, below = t
            return {n} if below == 'begin' else {p + n for x in below for p in read(x)}
        self.assertEqual(read(eval(py, {'__builtins__': {}})), want)
        self.assertEqual(want, {'ad', 'abd'})

    def test_five_objects(self):
        made = [t for c, t in self.run_[2].sent if c == 6 and 'created' in t]
        self.assertEqual([re.search(r'\[(\w)_node', t).group(1) for t in made], list('abcde'))


class Mesh(unittest.TestCase):
    def test_mesh(self):
        """dfourQueen on 4 x 4: goals thrown right and forward, a PE of every
        column reached, the screen the live run's"""
        run = replay('mesh')
        ended(self, *run)
        got = [t for c, t in run[2].sent if c == 12]
        self.assertTrue(any('thw(forward)' in t for t in got) and any('thw(right)' in t for t in got))
        caught = {int(t.rsplit(',', 1)[1]) for t in got if ',catch,' in t}
        self.assertEqual(caught, set(range(1, 17)))


if __name__ == '__main__':
    unittest.main()
