#!/usr/bin/env python3
"""SME (IFS; psi/sme.py): its editors and viewers run on kl0, and the packets
of the live run (psi/app_tapes/sme.json, PIMOS on ref/native) replayed: a
click that answered another button leaves the tape.  About 40 s; no
checkpoint needed.

    python3 psi/test_sme.py

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| the switch `leaving` off | all (the replay leaves the tape) |
| the switch `inferior_forms` off | test_session_to_its_end, test_the_trees_saved, test_screens |
| the switch `early_text` off | test_screens |
| the switch `font_options` off | test_screens |
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import saved_files  # noqa: E402
import sme  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'sme.json')


def answer(tape):
    """the KL1 half's result, its 16-bit rows read as JIS X 0208 ASCII"""
    out = []
    for e in tape['exchanges']:
        for raw in e['to_psi']:
            b = bytes.fromhex(raw)
            at = b.find('ｒｏｏｔ'.encode('iso2022_jp')[3:-3])
            if at >= 0:
                out.append(b[at % 2:].decode('utf-16-be', 'replace').translate(
                    {0x2300 + c: c for c in range(0x30, 0x7b)}).translate(
                    {0x214a: '(', 0x214b: ')', 0x2124: ',', 0x214e: '[', 0x214f: ']', 0x2150: '{', 0x2151: '}'}))
    return '\n'.join(out)


class Sme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = sme.APP.replay(TAPE)

    def test_compiled_whole(self):
        _ts, rep = sme.APP.compile_esp()
        self.assertEqual(rep, dict(dropped=[], failed={}, refused=[]))

    def test_session_to_its_end(self):
        """Edit, SME, Browser, EXIT: every packet as recorded, the Listener
        back at its prompt"""
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertTrue(self.psi.pimos_window().rstrip().endswith('[2]'))

    def test_the_trees_saved(self):
        """what was entered in the two tree editors, as the file has it"""
        text = saved_files.text(self.psi.m, '>sys>user>pmpsi>sme.file>flow.sme')
        self.assertIn('base(cause4,cause(greater3,flow0))', text)
        self.assertIn('target(greater3,greater(temperature2,temperature1))', text)

    def test_the_analogy(self):
        """one Gmap: beaker is coffee, vial ice, water heat, pipe bar, and
        the inference is that the temperatures cause the flow of heat (the
        published answer: Falkenhainer, Forbus and Gentner, AIJ 41, 1989;
        sme.doc itself prints no result)"""
        got = answer(self.tape)
        for pair in ('beaker,coffee', 'vial,ice', 'water,heat', 'pipe,bar'):
            self.assertIn('arg(%s)' % pair, got)
        self.assertIn('cause(greater(temperature2,temperature1),flow(coffee,ice,heat,bar))', got)

    def test_screens(self):
        """the target's editor, the two trees with the Gmap count, the
        Gmap collections' menu"""
        self.assertEqual(sme.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
