#!/usr/bin/env python3
"""alignsa (IFS No.56) on PIMOS and SIMPOS together (psi/alignsa.py,
psi/readme/alignsa.md): DEMO's session to the interruption DEMO ends it
with, and the same program run to its own end with short loops.

Injections: tools/injections/pimos_esp.json."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alignsa  # noqa: E402
import pimos_esp_check as C  # noqa: E402

CLASSES = ['user##color_palette_window', 'user##dna_display', 'user##dna_page_window']


def held_input():
    """input3.kl1's names and its uncommented State (seven aligned rows)"""
    import ifs_sweep as X
    text = X.jis_to_euc(alignsa.APP.members()['alignsa/input3.kl1']).decode('euc_jp')
    return re.findall(r'^    "([a-z-]{60,})"', text, re.M)


class Shown:
    """what the display was given: io(2)'s rows"""

    def shown(self):
        out = []
        for k, c in self.strings():
            if k == 2:
                rows, i = [], 0
                while i < len(c):
                    self.assertEqual(c[i], 0)
                    n = c[i + 1]
                    rows.append(''.join('-' if v == 27 else chr(96 + v) for v in c[i + 2:i + 2 + n]))
                    i += 2 + n
                out.append(rows)
        return out

    def test_moves(self):
        """the first alignment shown is the held State; every later one is the
        same seven sequences with their gaps moved, and one differs"""
        state, got = held_input(), self.shown()
        self.assertEqual(len(state), 7)
        self.assertEqual(got[0], state)
        self.assertGreater(len(got), 1)
        for rows in got:
            self.assertEqual([r.replace('-', '') for r in rows], [r.replace('-', '') for r in state])
        self.assertTrue(any(rows != state for rows in got))


class Alignsa(Shown, C.Session):
    APP = alignsa.APP
    CLASSES = CLASSES
    LABELS = ['listener_place', 'setup', 'sa', 'start', 'interrupt', 'abort']
    SHOTS = {'start': 'alignsa_1_start.png', 'abort': 'alignsa_2_interruption.png',
             'stop': 'alignsa_3_aborted.png'}
    PINS = dict(exchanges=55, instructions=109957409)

    def test_interruption(self):
        w = self.console('KL1 Listener')
        self.assertIn('Interruption', w)


class Short(Shown, C.Session):
    APP = alignsa.SHORT
    CLASSES = CLASSES
    LABELS = ['listener_place', 'setup', 'sa_param', 'start', 'monitor_quit', 'exit', 'result_exit']
    SHOTS = {'result_exit': 'alignsa_4_short_result.png', 'stop': 'alignsa_5_short_end.png'}
    PINS = dict(exchanges=76, instructions=253089841)

    def test_energy(self):
        """the starting energy and the energies shown never rise"""
        w = self.console('ENERGY')
        e = [int(x) for x in re.findall(r'(?:^|>) +(\d+)$', w, re.M)]
        self.assertEqual(int(re.search(r'START\[(\d+)\]>', w).group(1)), e[0])
        self.assertEqual(e, sorted(e, reverse=True))
        self.assertLess(e[-1], e[0])


if __name__ == '__main__':
    unittest.main()
