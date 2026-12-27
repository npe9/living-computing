#!/usr/bin/env python3
"""seqanal (IFS No.68; psi/seqanal.py): its windows run on kl0, and the
packets of the live run (psi/app_tapes/seqanal.json, PIMOS on ref/native, 4
PEs) replayed: a click that answered another button leaves the tape.  About
100 s; no checkpoint needed.

    python3 psi/test_seqanal.py

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| a covered window drawn over those in front (in_front/2) | test_screens |
| a covered window retitled left on top (redraw/1) | test_screens |
| the switch `font_options` off | test_screens |
| the process that ends in die/1 kept running | test_session_to_its_end, test_screens |
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fep_bridge as FB  # noqa: E402
import seqanal  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'seqanal.json')


def reports(tape):
    """{node: [(generation, the best description length x 10)]}, the KL1
    half's 32-word reports to the display (words 0, 1 and 3)"""
    out = {}
    for e in tape['exchanges']:
        for raw in e['to_psi']:
            p = FB.show(bytes.fromhex(raw))
            if len(p) > 4 and p[2] == 620 and isinstance(p[4], bytes) and len(p[4]) >= 32:
                w = [int.from_bytes(p[4][i:i + 2], 'big') for i in range(0, 8, 2)]
                out.setdefault(w[0], []).append((w[1], w[3]))
    return out


class Seqanal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = seqanal.APP.replay(TAPE)

    def test_compiled_whole(self):
        _ts, rep = seqanal.APP.compile_esp()
        self.assertEqual(rep, dict(dropped=[], failed={}, refused=[]))

    def test_session_to_its_end(self):
        """OPERATE's menus to exit: every packet as recorded, the Listener
        back at its prompt"""
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertTrue(self.psi.pimos_window().rstrip().endswith('[4]'))

    def test_the_search(self):
        """nodes 1 to 3 (the PE of the parameter sheet) search, one report a
        generation; each starts above 680 and comes to the same shortest
        description, 416.0 (OURS: no document prints it)"""
        got = reports(self.tape)
        self.assertEqual({n: [g for g, _d in r] for n, r in got.items()}, {n: list(range(85)) for n in (1, 2, 3)})
        self.assertTrue(all(r[0][1] > 6800 for r in got.values()))
        self.assertEqual({n: min(d for _g, d in r) for n, r in got.items()}, {1: 4160, 2: 4160, 3: 4160})

    def test_screens(self):
        """the parameters, the search (rule, graph and structure in colour,
        covered windows covered), the structure's operations, the stop"""
        self.assertEqual(seqanal.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
