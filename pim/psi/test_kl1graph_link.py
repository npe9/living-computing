#!/usr/bin/env python3
"""kl1graph stepped to a program's termination (psi/kl1graph_link.py): its
ESP half, the executor among it, replayed against the live run's packets
(psi/app_tapes/kl1graph_append.json).  About 6 s; no checkpoint needed.

    python3 psi/test_kl1graph_link.py

What each press of the step button must give is worked out here from the
two clauses of append (append([H|T],B) to append(T,B); append([],B) to
nothing) and the drawing rules of the manual's icons; the end is
ppuserman.tex §7.4's.
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl1graph_link as L  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'kl1graph_append.json')


def drawn(text):
    """a redraw's icons: (atoms, lists, goals, in-arguments, linklines)"""
    icons = re.findall(r'draw\(body\((\w+),(\w+)\),\(\d+,\d+\),(.*?)\)(?=,draw|\])', text)
    return (sorted(v for k, t, v in icons if (k, t) == ('data', 'atomic')),
            sum((k, t) == ('data', 'list') for k, t, v in icons), [v for k, t, v in icons if k == 'goal'],
            sum((k, t) == ('arg', 'in') for k, t, v in icons), text.count('draw(none(link_line'))


def queue(goal, first):
    """what drawn/1 must give for append(LIST,100,:,C)"""
    name = 'first(append)' if first else 'append'
    if goal is None:
        return [], 0, ['first(end)'], 0, 0
    if goal:
        n = len(goal)
        return sorted(map(str, goal + [100])), 1, [name], n + 2, n + 2
    return ['100', '[]'], 0, [name], 2, 2


class Append(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = L.APP.replay(TAPE)

    def test_session_to_its_end(self):
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.res['screen'], self.tape['result']['screen'])
        self.assertEqual(self.tape['result']['not_typed'], [])
        self.assertEqual(L.APP.screens_differ(self.psi), [])

    def test_each_reduction(self):
        """the queue after each of the five steps, the last the end"""
        got = [drawn(t) for c, t in self.psi.sent if c == 3 and t.startswith('msg_lists(1,[clear')]
        self.assertEqual(got, [queue(g, True) for g in ([2, 3, 4], [3, 4], [4], [], None)])

    def test_the_figures_goal(self):
        """what was drawn by hand reaches the executor as Figure 7.1-1 has
        it, the goal named append"""
        first = [t for c, t in self.psi.sent if c == 1 and 'append' in t][0]
        self.assertEqual(re.findall(r'value\(\[(\w+),\[\],\[\]\]\)', first), ['1', '2', '3', '4', '100'])
        self.assertEqual(re.sub(r'value\(\[(\w+),\[\],\[\]\]\)', r'\1', first).split('undef')[0],
                         '[[no_name,[],[]],[],[[append,[value([list,[1,2,3,4],[]]),100],[')

    def test_halt(self):
        """`halt` ends PP as the held source does it: screen.esp sends
        shell(halt(on)), pp.kl1 has a clause for shell(halt,_,_) alone"""
        self.assertIn('pp:pp([shell(halt(on))|', self.psi.pimos_window())
        self.assertTrue(self.psi.pimos_window().endswith('Shell>> '))


if __name__ == '__main__':
    unittest.main(verbosity=2)
