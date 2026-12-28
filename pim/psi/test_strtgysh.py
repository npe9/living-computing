#!/usr/bin/env python3
"""SMS (IFS No.8; psi/strtgysh.py): its panels on kl0, and the packets of
the live run (psi/app_tapes/strtgysh.json, PIMOS on 64 PEs) replayed,
against the PSI's own screens of 6 April 1992 (the archive's doc/images,
printed in doc/usage.tex).  About 15 s; no checkpoint needed.

    python3 psi/test_strtgysh.py

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| draw_filled_rectangle/8 without its outline | test_screens, test_the_printed_maps |
| margin/4's top and right exchanged | test_screens, test_the_printed_maps |
| the create option margin/4 ignored (keep_margins off) | test_screens, test_the_printed_maps |
| a click on the next row's item | setUpClass (the packets leave the tape) |
| the user waiting for an idle PIMOS (App.eager off) | setUpClass |
| one processor of the six tasks' map 2 for 1, in the tape | setUpClass (the session's gate) |

Not caught by a replay, OBSERVED live: without the mend of vtrans.kl1 no
task ends, and the run stops at `100 alarms in a row`.
"""
import hashlib
import os
import shutil
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import strtgysh  # noqa: E402
import windev  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'strtgysh.json')

# The Virtual Machine Map of usage.tex's screens, read off the 1280 x 1024
# dots of doc/images/shotN.ps at (57, 61): the tasks on each of the 8 x 7
# virtual processors, and the sha256 of the 512 x 448 dots themselves, one
# bit a dot (PIL's mode 1)
PRINTED = {
    'three_tasks': ('11111001111110011111211100001110000011100000111011111001',      # shot2
                    'a4fb407dce79f7a0'),
    'one_ended': ('11111001111110011111100100000000000000000000000011111001',        # shot3
                  'ccee0107b6f3c00d'),
    'all_ended': ('0' * 56, '6e4fe7c622ba0853'),                                      # shot4
    'six_tasks': ('11112111111121111111322112111111121111111211111123222112',        # shot10
                  '1d319a35cf53c555'),
    'one_of_six': ('11112111111121111111322111001111110011111100111122112112',       # shot11
                   'd7a5389432d7b90a')}
MAP = (55, 46)          # where the map lies here: 2 dots left and 15 up of the PSI's


def less(a, b):
    return ''.join(str(int(x) - int(y)) for x, y in zip(a, b))


class Strtgysh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = strtgysh.APP.replay(TAPE)
        cls.maps = [''.join(map(str, m)) for m in strtgysh.maps(cls.psi.got)]
        cls.shots = {label: im for label, im in cls.psi.shots}

    def test_compiled_whole(self):
        ts, rep = strtgysh.APP.compile_esp()
        self.assertEqual((len(ts), rep), (7, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """every packet as recorded, every one of usage.tex's screens come to"""
        self.assertEqual((self.res['left'], self.left), ([], []))
        self.assertEqual([what for _n, what in self.res['given']],
                         ['boot', 'start', 'add_queen', 'on', 'three_tasks', 'one_ended', 'all_ended',
                          'add_prime', 'six_tasks', 'one_of_six'])

    def dots(self, label):
        # stdlib only (the Mac's python3 has no PIL): the bytes PIL's mode 1
        # crop gave, a set bit a white dot, MSB first, 64 bytes a row
        data = self.shots[label]
        rows, w = windev.png_rows(data), struct.unpack('>I', data[16:20])[0]    # IHDR's width
        x, y = MAP
        out = b''.join((((1 << w) - 1 ^ r) >> (w - x - 512) & ((1 << 512) - 1)).to_bytes(64, 'big')
                       for r in rows[y:y + 448])
        return hashlib.sha256(out).hexdigest()[:16]

    def test_the_printed_maps(self):
        """the queens' three tasks, all ended, and the six tasks of queens
        and primes, on the virtual processors the PSI's screens show; the
        map's dots the same, every one"""
        for label in ('three_tasks', 'all_ended', 'six_tasks'):
            counts, sha = PRINTED[label]
            self.assertIn(counts, self.maps, label)
            self.assertEqual(self.dots(label), sha, label)

    def test_one_task_ended(self):
        """which task ends first is the machine's timing; what is left is
        the map less one task's twelve processors, as printed: the printed
        task is one of the three here"""
        three, six = PRINTED['three_tasks'][0], PRINTED['six_tasks'][0]
        routes = [less(a, b) for a, b in zip(self.maps, self.maps[1:]) if sum(map(int, a)) > sum(map(int, b))]
        for r in routes:
            self.assertEqual((sorted(set(r)), r.count('1')), (['0', '1'], 12))
        self.assertIn(less(three, PRINTED['one_ended'][0]), routes)
        self.assertEqual(less(six, PRINTED['one_of_six'][0]).count('1'), 12)
        at = self.maps.index(six)
        self.assertEqual(less(six, self.maps[at + 1]).count('1'), 12)

    def test_leading_strategy(self):
        """usage.tex 3: after a job the leading strategy is chosen again;
        the first queens run leads with 7, [queen,q,qfilter], as printed"""
        heads = [strtgysh.leading(r) for r in self.psi.got]
        heads = [h for h in heads if h]
        self.assertEqual(heads[0][1], (7, 'queen,q,qfilter'))
        self.assertEqual(heads[0][0], (0, ''))
        self.assertGreater(len({h[1] for h in heads}), 1)
        for h in heads:
            for (n, names), all_of in zip(h, strtgysh.STRATEGIES):
                self.assertEqual(names, all_of[n])

    def test_screens(self):
        self.assertEqual(strtgysh.APP.screens_differ(self.psi), [])

    @unittest.skipUnless(shutil.which('swipl'), 'no SWI-Prolog (apt install swi-prolog-nox)')
    def test_the_prolog_step(self):
        """INSTALL's preparation stage: the twenty predicates of main.ghc,
        numbered as gcompile.pl numbers them"""
        made = strtgysh.APP.made_files()
        lines = made['clauses.dat'].decode().split()
        self.assertEqual((len(lines), lines[0], lines[-1]),
                         (20, 'clausedb(go,5,0).', 'clausedb(partition,7,19).'))
        self.assertEqual(made['main.kl1'].count(b':-public '), 20)


if __name__ == '__main__':
    unittest.main()
