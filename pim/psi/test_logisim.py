#!/usr/bin/env python3
"""LOGISIM (IFS No.59; psi/logisim.py): its display run on kl0, and the
packets of the live run (psi/app_tapes/logisim.json, PIMOS on ref/native)
replayed: a click that answered another button leaves the tape.  About
35 s; no checkpoint needed.

    python3 psi/test_logisim.py

Injections, OBSERVED (2026-12-26, each in a private copy of psi/):

| injection | failed |
|---|---|
| a dotted line solid | test_screens |
| no canvas (App.canvas off) | test_screens |
| a copy not cut to what is in sight | test_screens, test_session_to_its_end |
| font 0 the frame's label font | test_screens |
| move_cursor/3 in cells (App.dot_cursor off) | test_screens |
| the packets' high halves shifted 15 | test_figures |

Caught by test_app_link.py's test_canvas, not here: a transfer or a line
past the canvas's edge, a canvas cleared.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import logisim  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'logisim.json')


class Logisim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = logisim.APP.replay(TAPE)

    def test_compiled_whole(self):
        ts, rep = logisim.APP.compile_esp()
        self.assertEqual((len(ts), rep), (9, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """every packet as recorded, the display's windows killed, PIMOS's
        Listener back at its prompt"""
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.tape['result']['pimos'], 'nothing left to run, 931 goals waiting')
        window = self.psi.pimos_window()
        self.assertTrue(window.rstrip().endswith('[4]'), window[-80:])
        self.assertNotIn('!ERROR!', window)

    def test_figures(self):
        """the DIAGNOSTIC DATA: every message is a true one, rolled back or
        killed (result_out's own Rlbk := All - True - Kill), none rolled
        back on one PE, and Prfm is true messages a second"""
        every, true, back, kill, msec, perf, count = logisim.figures(self.tape)
        self.assertEqual((every, true, back, kill, count), (97335, 97333, 0, 2, 0))
        self.assertEqual(perf, true * 1000 // msec)

    def test_outputs(self):
        """the three output gates' values from time 0"""
        self.assertEqual(logisim.outputs(self.tape), {
            0: [(0, 'x')],
            1: [(0, 'x'), (184, '0'), (263, '1')],
            2: [(0, 'x'), (24, '0'), (103, '1')]})

    def test_screens(self):
        """the display at its start, with the results, and the AMTC trace
        scrolled left (redrawn from the cache's dots)"""
        self.assertEqual(logisim.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
