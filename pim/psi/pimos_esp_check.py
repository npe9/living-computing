"""The checks the kind (a) applications' tests share (test_aligndp.py,
test_alignsa.py, test_colodex.py, test_dulcinea.py, test_lsirout.py):
the ESP half compiles with nothing dropped, the session's tape replays
on the PSI to its end with every action given, and the screens are the
committed PNGs dot for dot.  OURS.

SCREENS_WRITE=1 writes the PNGs instead of comparing them.  The live run
is opt-in: PIMOS_ESP_LIVE=PROMPT.pkl and PIMOS_ESP_EXE=DIR (the installs'
APP.json); its exchanges must be the tape's."""
import json
import os
import struct
import unittest
import zlib

import pimos_esp as P

HERE = os.path.dirname(os.path.abspath(__file__))
TAPES = os.path.join(HERE, 'pimos_esp_tapes')
SCREENS = os.path.join(HERE, '..', 'docs', 'simpos', 'screens')


def dots(png):
    """a PNG's header fields and its unpacked rows (zlib's output may
    differ from build to build; the dots may not)"""
    at, data = 8, b''
    while at < len(png):
        n, kind = struct.unpack('>I4s', png[at:at + 8])
        if kind == b'IDAT':
            data += png[at + 8:at + 8 + n]
        elif kind == b'IHDR':
            head = png[at + 8:at + 8 + n]
        at += 12 + n
    return head, zlib.decompress(data)


class Session(unittest.TestCase):
    """APP, CLASSES (compiled), REFUSED (predicates), LABELS (the actions
    given, in order), SHOTS {label: PNG name}, PINS {tape result field:
    value}; the subclass sets them"""
    APP = None
    REFUSED = []

    @classmethod
    def setUpClass(cls):
        if cls.APP is None:
            raise unittest.SkipTest('the base')
        cls.path = os.path.join(TAPES, cls.APP.name + '.json')
        with open(cls.path) as f:
            cls.tape = json.load(f)
        cls.stop, cls.psi, cls.left = P.replay(cls.APP, cls.path)

    def test_compiled(self):
        ts, rep = self.psi.esp, self.psi.report
        self.assertEqual((sorted(t.id for t in ts), rep['dropped'], rep['failed']),
                         (sorted(self.CLASSES), [], {}))
        self.assertEqual([(r[0], r[1]) for r in rep['refused']], self.REFUSED)

    def test_tape(self):
        r = self.tape['result']
        for k, v in self.PINS.items():
            self.assertEqual(r[k], v, k)
        self.assertEqual(r['left'], [])

    def test_replay(self):
        """each packet the PSI sends is the live run's (mendels.tape_
        exchange), to the tape's end; every action given at its exchange"""
        self.assertEqual(len(self.left), 0)
        self.assertEqual(self.stop.cause, 'would suspend')
        self.assertEqual([w for _e, w in self.psi.given], self.LABELS)
        self.assertEqual(self.psi.given, self.tape['result']['given'])

    def test_screens(self):
        shots = dict(self.psi.shots)
        for label, name in self.SHOTS.items():
            path = os.path.join(SCREENS, name)
            if os.environ.get('SCREENS_WRITE'):
                with open(path, 'wb') as f:
                    f.write(shots[label])
            with open(path, 'rb') as f:
                self.assertTrue(dots(f.read()) == dots(shots[label]), '%s: %s' % (label, name))

    def strings(self):
        """the string I/O PIMOS sent: [(io code, [16-bit codes])]"""
        import fep_bridge as FB
        out = []
        for e in self.tape['exchanges']:
            for h in e['to_psi']:
                p = FB.show(bytes.fromhex(h))
                if p[2] == 620:
                    out.append((p[3], [p[4][i] << 8 | p[4][i + 1] for i in range(0, len(p[4]), 2)]))
        return out

    def console(self, title):
        """what PIMOS wrote (putb, 111) in its windows titled TITLE"""
        import fep_bridge as FB
        w, out = P.Windows(), []
        for e in self.tape['exchanges']:
            for h in e['to_psi']:
                p = FB.show(bytes.fromhex(h))
                w.to_psi(p)
                if p[2] == 111 and title in w.title.get(p[0], ''):
                    out.append(FB.fepm.unjis(p[3]))
        return ''.join(out)

    @unittest.skipUnless(os.environ.get('PIMOS_ESP_LIVE'), 'PIMOS_ESP_LIVE=PROMPT.pkl')
    def test_live(self):
        exe = os.path.join(os.environ['PIMOS_ESP_EXE'], self.APP.name + '.json')
        rec = os.path.join(os.environ['PIMOS_ESP_EXE'], self.APP.name + '.tape')
        P.live(self.APP, os.environ['PIMOS_ESP_LIVE'], exe, record=rec, budget=20_000_000_000)
        with open(rec) as f:
            got = json.load(f)
        self.assertEqual(got['exchanges'], self.tape['exchanges'])
