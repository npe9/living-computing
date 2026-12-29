#!/usr/bin/env python3
"""The held PIMOS load balancer on its manual's printed programs (mllb.py):
TR-796 PDF p13-14, p25-27.

    python3 -I ref/pdss/test_mllb.py          (about 10 s; skipped without a C compiler)

Discriminating: the last test plants four bugs in the balancer's text (in memory)
and pins what each does, OBSERVED 2026-12-28: no answer (the goals wait for ever).
Before the thrown goals waited for their processor all four gave the right counts.
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mllb as B            # noqa: E402

COUNTS = {4: 2, 5: 10, 6: 4, 8: 92}         # N-queens' solutions


class Queens(unittest.TestCase):
    def test_all_agree(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(B.run(d, tuple(COUNTS)), [(n,) * 4 for n in COUNTS.values()])

    def test_as_printed(self):
        """without mllb.py's waiting/1.  Weak: PDSS runs a goal thrown to an
        unknown processor at once, so a dead balancer gives these counts too"""
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(B.run(d, tuple(COUNTS), wait=False), [(n,) * 4 for n in COUNTS.values()])

    def planted(self, old, new):
        self.assertEqual(B.balancer().decode('latin1').count(old), 1, old)
        with tempfile.TemporaryDirectory() as d:
            return B.run(d, (6,), lambda s: s.replace(old, new))[0]

    def test_planted_bugs(self):
        for name, old, new, want in PLANTED:
            with self.subTest(name):
                self.assertEqual(self.planted(old, new), want)


PLANTED = [
    ('an idle processor never tells', 'himada(Hima,S,PE):-wait(Hima) | S=[PE].', 'himada(Hima,S,PE):-wait(Hima) | S=[].', None),
    ('a request is not answered', '        Pe=H, hima_pes(Req,Hima,Rest).', '        hima_pes(Req,Hima,Rest).', None),
    ("a group's processors not given", '        Pe=H, Pes=[Pe|NPes],', '        Pe=H, Pes=NPes,', None),
    ('a processor not taken back', '        himada(DemIn0)@node(PeNo),\n        sync(PeNo,Sync),', '        DemIn0=[],\n        sync(PeNo,Sync),', None),
]

if __name__ == '__main__':
    unittest.main()
