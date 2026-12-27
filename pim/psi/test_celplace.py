#!/usr/bin/env python3
"""celplace (IFS No.57; psi/celplace.py): its displays run on kl0, and the
packets of the live run (psi/app_tapes/celplace.json, PIMOS on ref/native, 2
PEs) replayed: a click that answered another button leaves the tape.  About
90 s; no checkpoint needed.

    python3 psi/test_celplace.py

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| no poll_once (kl0's process_give_way) | test_session_to_its_end, test_the_placement_found, test_wire_length, test_screens |
| add_extended subtracts | test_session_to_its_end, test_the_placement_found, test_wire_length, test_screens |
| temporary_menu without read_with_click/3 | test_session_to_its_end, test_the_placement_found, test_wire_length, test_screens |
| font get_size/5 one field off | test_session_to_its_end, test_the_placement_found, test_wire_length, test_screens |
| colour 1 clears instead of setting (as_graphics) | test_screens |
| the line style `broken` solid | test_screens |
| multiply_extended adds | all (the replay leaves the tape) |
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import celplace  # noqa: E402
import saved_files  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'celplace.json')
SAVED = '>sys>user>pmpsi>std_cell_save.data'


def term(text):
    """a saved ESP term as Python: {..} a tuple, f(..) a tuple begun by its
    name, [..] a list, an atom a string"""
    def name(t):
        return repr(t.group().strip('"')) if not t.group(1) else "(%r, " % t.group(1)
    text = re.sub(r'"[^"]*"|([a-z]\w*)\(|[a-z]\w*', name, text.replace('{', '\x01').replace('}', '\x02'))
    return eval(text.replace('\x01\x02', '()').replace('\x01', '(').replace('\x02', ',)'), {'__builtins__': {}})


# manipulator.esp get_pin_pos2/8: a pin's offset turned as the cell is (32768
# added: turned over)
TURNED = {0: lambda x, y: (x, y), 90: lambda x, y: (-y, x), 180: lambda x, y: (-x, -y), 270: lambda x, y: (y, -x),
          32768: lambda x, y: (-x, y), 32858: lambda x, y: (-y, -x), 32948: lambda x, y: (x, -y),
          33038: lambda x, y: (y, x)}


def saved(m):
    return {k: term(v) for k, v in re.findall(r'(?m)^(instance_DB|net_DB)\((.*)\)\.\r?$', saved_files.text(m, SAVED))}


class Celplace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = celplace.APP.replay(TAPE)

    def test_compiled_whole(self):
        ts, rep = celplace.APP.compile_esp()
        self.assertEqual((len(ts), rep), (19, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """READ, INITIAL PLACE, ANNEALING, DISPLAY, SAVE, EXIT: every packet as recorded"""
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertIn('execution time', self.psi.pimos_window())

    def test_the_placement_found(self):
        """GRID36io's 36 cells are named in the order of a 6 x 6 grid, each
        joined to its neighbours: the annealing, from a random placement,
        puts every one in its place (OURS: no document prints it)"""
        cells = saved(self.psi.m)['instance_DB'][:36]
        self.assertEqual([(c[0], c[1], c[8]) for c in cells],
                         [(150 + 400 * (i % 6), 100 + 500 * (i // 6), 'INS%02d' % i) for i in range(36)])

    def test_wire_length(self):
        """the display's E_length, 26188, is the half perimeter of every net
        in the saved file, its pins at the cells' positions"""
        db = saved(self.psi.m)
        total = 0
        for net, (_name, cells) in enumerate(db['net_DB']):
            pins = []
            for c in cells:
                x, y, turn, _o, _w, _h, offsets, nets = db['instance_DB'][c][:8]
                dx, dy = TURNED[turn](*offsets[nets.index(net)])
                pins.append((x + dx, y + dy))
            xs, ys = zip(*pins)
            total += max(xs) - min(xs) + max(ys) - min(ys)
        self.assertEqual(total, 26188)

    def test_screens(self):
        """the energies of 15 temperatures, the placement with the archive's
        font (FGCS '92 ICOT), its overlap removed, the save dialogue"""
        self.assertEqual(celplace.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
