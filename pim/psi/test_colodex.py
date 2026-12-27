#!/usr/bin/env python3
"""colodex (IFS No.66), co-LODEX, on PIMOS and SIMPOS together
(psi/colodex.py, psi/readme/colodex.md): a sample's interactive goal to its
quit.  The archive prints no result; what the window shows is checked
against the string the KL1 half sent (test_result).  Injections: tools/injections/pimos_esp.json."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colodex  # noqa: E402
import pimos_esp_check as C  # noqa: E402


class Colodex(C.Session):
    APP = colodex.APP
    CLASSES = ['user##demoMar1991']
    LABELS = ['listener_place', 'go', 'area_max', 'time_max', 'quit']
    SHOTS = {'area_max': 'colodex_1_constraint.png', 'quit': 'colodex_2_result.png',
             'stop': 'colodex_3_end.png'}
    PINS = dict(exchanges=23, instructions=70880401)

    def answer(self):
        """io(2)'s string: what main sent the display"""
        import fep_bridge as FB
        for e in self.tape['exchanges']:
            for h in e['to_psi']:
                p = FB.show(bytes.fromhex(h))
                if p[2:4] == [620, 2]:
                    return FB.fepm.unjis(p[4])

    def test_result(self):
        """{yes(Agents), Results, msec}: the seven agents succeeded, each with
        the design's one area and a delay (1/10000 ns); demo.esp shows the
        area and the largest delay in whole ns (colodex_2_result.png)"""
        t = self.answer()
        self.assertEqual(re.findall(r'\{(\d),success\}', t), list('0123456'))
        got = re.findall(r'\{(\d),\[\{0,(\d+)\},\{\d+,(\d+)\}\]\}', t)
        self.assertEqual([a for a, _b, _c in got], list('0123456'))
        self.assertEqual({b for _a, b, _c in got}, {'1436'})
        self.assertEqual(max(int(c) for _a, _b, c in got), 214690)

    def test_macro(self):
        """demo.esp's fade_edaf(Goal) expanded: 23 uses, none left outside
        the comments"""
        (text,) = colodex.APP.esp_sources().values()
        self.assertFalse([ln for ln in text.split('\n')
                          if 'fade_edaf' in ln and not ln.lstrip().startswith('%')])


if __name__ == '__main__':
    unittest.main()
