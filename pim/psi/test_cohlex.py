#!/usr/bin/env python3
"""Co-HLEX (IFS No.65; psi/cohlex.py): its ESP half on kl0, and the packets
of the live run (psi/app_tapes/cohlex.json, PIMOS on ref/native) replayed;
the drawings against the archive's own circuit, Obj1.data to Obj4.data.
About 20 s; no checkpoint needed.

    python3 psi/test_cohlex.py

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| a drawing op given by number refused (as_graphics) | setUpClass (the packets leave the tape) |
| execute_graphics_command/2 without draw_line (as_graphics) | setUpClass |
| warp_mouse/3 of a menu left out (menu) | setUpClass |
| the margins set_margins/5 gives not kept (essential_window) | test_screens |
| the hatched fills drawn as mesh (as_graphics) | test_screens |
| one device's box 60 to the right, in the tape | test_no_two_overlap |
| one device's name another, in the tape | test_the_circuit_is_placed |
| one wire off the chip, in the tape | test_the_layout |

NOT CAUGHT: warp_mouse/3 doing nothing; the mouse is moved before each
click anyway.
"""
import os
import re
import sys
import unicodedata
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cohlex  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'cohlex.json')
# problem.kl1 solve_a_layoutproblem1/5 and place_and_route/8, in the order of
# their end marks
PHASES = ['generate_pools', 'create_process_net', 'place_by_qtree', 'prepare_route', 'resource_by_qtree1',
          'resource_by_qtree2', 'route_powerlines1', 'route_powerlines2', 'route_by_qtree', 'neighbour_obs_rb',
          'route_leafcells_rb', 'neighbour_obs_lu', 'route_leafcells_lu', 'neighbour_obs_ft', 'route_leafcells_ft',
          'init_file_load', 'prepare_placement']


def names(drawing):
    """the strings of a drawing (io 3: window, x, y, colour, length, type,
    then two-byte JIS characters)"""
    return [unicodedata.normalize('NFKC', b''.join(bytes([c >> 8 | 0x80, c & 255 | 0x80]) for c in e[6:6 + e[4]])
                                  .decode('euc_jp')) for k, e in drawing if k == 3]


def boxes(drawing):
    """[(x, y, width, height, kind)], io 5"""
    return [tuple(e[1:6]) for k, e in drawing if k == 5]


def overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


class Cohlex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = cohlex.APP.replay(TAPE)
        cls.tree, cls.placement, cls.layout = cohlex.drawings(cls.psi.got)
        cls.window = cls.psi.pimos_window()

    def test_compiled_whole(self):
        ts, rep = cohlex.APP.compile_esp()
        self.assertEqual((len(ts), rep), (9, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """README 3: the dialog three times, grey and do_it each time, the
        program's own last line, the listener asking again"""
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertIn('"finished co-HLEX"', self.window)
        self.assertEqual(sorted(re.findall(r'finished_(\w+)\(', self.window)), sorted(PHASES))

    def test_the_circuit_is_placed(self):
        """every resistor, transistor and capacitor of the archive's data,
        and nothing else; a resistor in pieces, `{r714/ 0,1}`, is one"""
        want = set()
        for i in '1234':
            text = cohlex.APP.members()['cohlex/Obj%s.data' % i].decode('latin-1')
            want |= set(re.findall(r'object\(name\((\w+/ ?\d),void\)', text))
        got = names(self.placement)
        self.assertEqual(len(want), 144)
        self.assertEqual({re.sub(r'^\{(.*),\d+\}$', r'\1', n) for n in got}, want)
        # each piece once, and each a leaf of the tree drawn first
        self.assertEqual((len(got), len(set(got))), (196, 196))
        self.assertLessEqual(set(got), set(names(self.tree)))

    def test_no_two_overlap(self):
        r = boxes(self.placement)
        self.assertEqual(len(r), 196)
        self.assertEqual([(a, b) for i, a in enumerate(r) for b in r[:i] if overlap(a, b)], [])

    def test_the_layout(self):
        """the chip's outline first, everything inside it; the wires are the
        hatched boxes, contacts the filled ones.  The program's own count of
        its nets, and as many names in its two lists"""
        chip, rest = boxes(self.layout)[0], boxes(self.layout)[1:]
        self.assertEqual(chip, (0, 0, 1024, 656, 0))
        self.assertEqual([b for b in rest if b[0] + b[2] > 1024 or b[1] + b[3] > 656], [])
        self.assertGreater(sum(1 for b in rest if b[4] == 3), 1000)
        self.assertEqual(cohlex.wires(self.window), (133, 100, 33))

    def test_screens(self):
        self.assertEqual(cohlex.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
