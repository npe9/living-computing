#!/usr/bin/env python3
"""ParaGraph (psi/paragraph.py): the held viewer on the PSI replayed against
the packets of two live runs (psi/app_tapes/paragraph_*.json, PIMOS on PE
threads of ref/native), every packet it sends compared; and the held meters
given the samples PIMOS measured beside nq13 on 16 PEs (pmeter_load16.json).
About 60 s; no checkpoint needed.  The screens' figures are the tapes': what
a live run measures differs from run to run.

    python3 psi/test_paragraph.py

Injections, OBSERVED (2026-12-27; tools/injections/paragraph.json, each in a
private copy; Drive is Node and All, test_screens the drives'):

| injection | failed |
|---|---|
| PG1 the label 18 dots high to the image methods | test_screens, test_session_to_its_end |
| PG2 a process's end leaves its windows | test_exit_deletes_the_windows, test_session_to_its_end |
| PG3 set_title/2 sends the held redraw/1 | test_screens, test_session_to_its_end |
| PG4 read/6's X and Y exchanged | setUpClass (the tape is left) |
| PG5 has_been_selected/1 sent for a window's own activation | every test of Node and All |
| PG6 an image's rows under the label not cut | test_screens, test_session_to_its_end |
"""
import json
import os
import re
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paragraph as PG  # noqa: E402


def committed(name):
    with open(os.path.join(PG.A.SCREENS, name), 'rb') as f:
        return f.read()


class Drive:
    """what the two drives share; NAME the drive"""

    @classmethod
    def setUpClass(cls):
        import fep_bridge as FB
        cls.res, cls.psi, cls.left = PG.run(cls.NAME)
        with open(PG.DRIVES[cls.NAME][1]) as f:
            cls.tape = json.load(f)
        cls.seen = cls.psi.seen
        cls.sent = [FB.show(bytes.fromhex(r)) for e in cls.tape['exchanges'] for r in e['from_psi']]
        cls.asked = [t[4:-1] for c, t in cls.psi.sent if c == 0 and t.startswith('out(')]

    def commands(self):
        """what the user's clicks made the viewer answer read_code with"""
        import fep as fepm
        out = [fepm.unjis(p[-1]) for p in self.sent if isinstance(p[-1], bytes)]
        return [t for t in out if t.startswith('code(')]

    def test_session_to_its_end(self):
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.res['screen'], self.tape['result']['screen'])
        self.assertEqual({p[2] for p in self.sent}, {1})      # fep#normal, every one
        self.assertIn('73712', ''.join(e['shown'] for e in self.tape['exchanges']))

    def test_screens(self):
        shots = dict(self.psi.shots)
        self.assertEqual([n for k, n in PG.DRIVES[self.NAME][2].items() if shots[k] != committed(n)], [])


class Node(Drive, unittest.TestCase):
    NAME = 'node'

    def test_views(self):
        """e-tuning.tex: the item chosen and do_it display the information in
        that format; the window's label names it, with the proportions"""
        self.assertEqual(self.commands(), ['code(do_it,plot(what_when,r,1,4,1,1))', 'code(do_it,plot(overall_what_when,r,4,1,1))',
                                           'code(do_it,plot(what_where,r,1,4,1,1))',
                                           'code(do_it,plot(overall_what_where,r,4,1,1))',
                                           'code(do_it,plot(when_where,r,1,1))', 'code(do_it,predicate(1))'])
        labels = ['choose_overall_what_when', 'choose_what_where', 'choose_overall_what_where', 'choose_when_where',
                  'choose_predicate', 'last_view']
        views = ['What x When', 'Overall What x When', 'What x Where', 'Overall What x Where', 'When x Where', 'Result']
        for label, v in zip(labels, views):
            title = next(t for t in self.seen[label] if t.startswith('[1]'))
            self.assertRegex(title, r'^\[1\] main: main +%s +Comp:' % v)

    def test_load_is_real(self):
        """profile_node's proportions over 16 PEs (set_what_items) are
        neither 0 nor 100, and the label repeats them"""
        items = next(t for t in self.asked if t.startswith('set_what_items('))
        what = {k.strip("'"): int(v) for k, v in re.findall(r"('?\w+'?)\((\d+),", items.split('[', 1)[1])}
        self.assertEqual(set(what), {'GC', 'receive', 'send', 'compute'})
        self.assertTrue(20 < what['compute'] < 100 and 0 < what['GC'] < 50, what)
        title = next(t for t in self.seen['last_view'] if t.startswith('[1]'))
        self.assertEqual([int(x) for x in re.findall(r'(\d+)%', title)][::2], [what['compute'], what['GC']])


class All(Drive, unittest.TestCase):
    NAME = 'all'

    def test_switch_to_suspensions(self):
        self.assertIn('What x Where   Suspension', self.seen['what'][0])

    def test_what_manipulator(self):
        """reset*, one item, set: only that item is displayed from then on"""
        self.assertEqual(self.seen['reset_all'][0], 'What manipulator')
        chosen = [c for c in self.commands() if 'what(predicate' in c]
        items = [t for t in self.asked if t.startswith('set_what_items(')][0]
        # an item is Package(Module, Name, Arity, Reductions, Suspensions, Id);
        # the first was picked
        first = re.search(r'\[work\(main,c1,7,\d+,\d+,(\d+)\)', items).group(1)
        self.assertEqual(chosen, ['code(do_it,what(predicate,[%s]))' % first])

    def test_history_manipulator(self):
        """the three profiles, the message one chosen and displayed"""
        self.assertEqual(self.seen['pick_messages'][0], 'History manipulator')
        self.assertIn('code(do_it,history(2))', self.commands())
        items = next(t for t in self.asked if t.startswith('add_history_items('))
        self.assertEqual(re.findall(r'"main: main",(\w+),', items), ['goal', 'msg', 'pe'])
        self.assertIn('Received & Sent Message', next(t for t in self.seen['exit'] if t.startswith('[1]')))

    def test_exit_deletes_the_windows(self):
        """e-tuning.tex "Termination of Paragraph" """
        self.assertEqual(self.commands()[-1], 'code(exit,nil)')
        self.assertTrue(self.seen['exit'])
        self.assertEqual(self.seen['end'], [])
        self.assertIn('X = after', self.psi.pimos_window())


class Meters(unittest.TestCase):
    def test_samples_are_real(self):
        """16 PEs idle, then loaded by nq13: run + idle about the interval"""
        with open(PG.LOAD) as f:
            t = json.load(f)['rmonitor']
        rows = [[(s[i] << 16 | s[i + 1], s[i + 2] << 16 | s[i + 3], s[i + 4]) for i in range(0, 80, 5)] for s in t['samples']]
        self.assertEqual(t['setup'][:3], [4, 4, 200])
        for k in range(16):
            pe = [r[k] for r in rows]
            self.assertGreater(min(i for i, _r, _g in pe[:5]), 100)
            self.assertGreater(sum(r > 100 for _i, r, _g in pe), 10)
        self.assertTrue(any(g for r in rows for _i, _r, g in r))

    def test_screens(self):
        self.assertEqual([k for k, (_n, name) in PG.METERS.items() if PG.meter_png(k) != committed(name)], [])


if __name__ == '__main__':
    unittest.main()
