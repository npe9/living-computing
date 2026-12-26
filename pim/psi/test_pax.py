#!/usr/bin/env python3
"""PAX (IFS No.39; psi/pax.py): its ESP translator run on kl0, and the
packets of the live run (psi/app_tapes/pax.json, PIMOS on ref/native)
replayed: PIMOS reads the KL1 the translator writes, so a file that differs
in one character leaves the tape.  About 25 s; no checkpoint needed.

    python3 psi/test_pax.py

Injections, OBSERVED (2026-12-26, each in a private copy of psi/):

| injection | failed |
|---|---|
| get_atom_token/3 the interning number (the shared model) | test_parses_as_printed, test_screens, test_session_to_its_end, test_translated |
| directory pathname/2 the last name only | setUpClass (the tape is left) |
| one word of the grammar changed | setUpClass (the tape is left) |
| a printed parse count changed | test_parses_as_printed, test_table_is_the_archives |
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pax  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'pax.json')


class Pax(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = pax.APP.replay(TAPE)
        cls.window = cls.psi.pimos_window()

    def test_compiled_whole(self):
        ts, rep = pax.APP.compile_esp()
        self.assertEqual((len(ts), rep), (8, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.tape['result']['pimos'], 'nothing left to run, 931 goals waiting')

    def test_translated(self):
        """the ten files, each a module PIMOS's compiler takes with no error"""
        for n in pax.MADE:
            self.assertIn(':- module %s.\n' % n, self.psi.file_text(pax.DIR + n + '.kl1'))
            self.assertIn('Compile Succeeded : %s\n' % n, self.window)
        self.assertNotIn('!ERROR!', self.window)

    def test_parses_as_printed(self):
        """doc.tex's table: the words and the parses of the 11 sentences"""
        self.assertEqual([len(pax.words(i)) for i in range(11)], pax.WORDS)
        self.assertEqual(pax.counts(self.window), dict(enumerate(pax.PARSES, 1)))

    def test_table_is_the_archives(self):
        """WORDS and PARSES are the archive's own rows"""
        import re
        from espc import esplex
        text = esplex.decode(pax.APP.members()['doc.tex'])[0]
        rows = [[int(x) for x in re.findall(r'(?<![\\\w])\d+', text[text.index(h):].split('\\\\')[0])]
                for h in ('\n単語数 &', '\n解個数 &')]
        self.assertEqual(rows, [pax.WORDS, pax.PARSES])

    def test_screens(self):
        self.assertEqual(pax.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
