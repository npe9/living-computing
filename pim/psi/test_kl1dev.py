#!/usr/bin/env python3
"""KL1 development inside SIMPOS (psi/kl1dev.py, 2026-12-14): the PIMOS 2.5
primer's session on the PSI's screen.

    python3 -I psi/test_kl1dev.py             (about 10 s; no checkpoint)
    KL1DEV_LIVE=LINK.pkl python3 -I psi/test_kl1dev.py
        also the live leg: PIMOS from the link checkpoint (~/pim-checkpoints/
        LINK.pkl), the drive re-run, every exchange the tape's (about 85 s,
        16 GB resident)

The tape psi/kl1dev_tapes/primer.json was recorded by `kl1dev.py drive
LINK.pkl --record` (2026-12-14, LINK.pkl 0f15d680..): the user's events
(kl1dev.script(), the primer's session typed hand-like, then an edit and
a recompile) and the (223 since the development loop was added).  The replay runs the PSI side alone, PIMOS's packets from the
tape, each of the PSI's checked against the live run's.

Injections, OBSERVED (2026-12-14; tools/injections/kl1dev.json, run by
tools/inject_run.py: each planted in the source, this file run, restored
by reversing the patch; 5 of 5 caught):
  - path_rule_off (Kl1DevFep sends pimos: files to the PSI too): Rule
    test_path_rule (a replay plays PIMOS from the tape, so only the live
    leg would meet it at PIMOS's boot);
  - sweep_ignored (pmacs_window reshape/5 `manipulator` clause removed):
    Replay setUpClass (the PSI's packets leave the tape's: AssertionError
    at the Listener's window);
  - sweep_one_corner (coordinator: the first corner ends the window
    sweep, a fixed size): Replay setUpClass (likewise);
  - pmacs_no_newline (the drive types no RETURN after each line):
    test_events (the drive is no longer the tape's);
  - prompt_pickle_accepted (PimSide takes a PROMPT.pkl): Rule
    test_prompt_checkpoint_refused.
"""
import hashlib
import os
import pickle
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl1dev as D  # noqa: E402
import kl0 as K  # noqa: E402

# the replay's final frame (sha256 of the PBM, set dots)
FINAL_PIN = ('97e88201f59e5b1e073bbd37b309a80657640566c4ade4a1d787711919ef5f60', 154182)


def frame_pin(fr):
    import windev
    return windev.pbm_sha256(fr), fr.count()


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import winfb
        cls.missing0 = sum(winfb.MISSING_DRAWS.values())
        cls.t, cls.evs, cls.marks = D.load_tape()
        cls.sess, cls.stop, cls.frames = D.run(tape=cls.t['exchanges'], evs=cls.evs,
                                               marks=cls.marks)
        cls.missing = sum(winfb.MISSING_DRAWS.values()) - cls.missing0

    def test_events(self):
        # the tape's events are the drive's (kl1dev.script, unchanged)
        import simpos_live as SL
        evs, marks = D.events()
        self.assertEqual([SL.fmt(e) for e in evs], self.t['events'])
        self.assertEqual([list(x) for x in marks], self.t['marks'])

    def test_run(self):
        # every exchange used, the PSI's packets the live run's; the run ends
        # with every process waiting (the Listener's next getl)
        self.assertEqual(len(self.sess.exchanges), len(self.t['exchanges']))
        self.assertEqual(len(self.sess.left), 0)
        self.assertEqual(self.stop.cause, 'would suspend')
        self.assertEqual(len(self.sess.batches), 92)

    def test_saved_file(self):
        # Pmacs saved sample1.kl1 (version 1) in >sys>user>pmpsi: the
        # primer's text, code for code what longrun_ipl serves as the home
        # file (the R7 runs' sample1.kl1)
        import longrun_ipl as L
        d = bytes(L.home_file('sample1.kl1'))
        v1 = list(struct.unpack('>%dH' % (len(d) // 2), d))
        # version 2 (C-x C-s after the edit): the two guards' 0 made a 1
        text = D.primer_text().split('\n')
        for n in (8, 12):
            ln = text[n - 1]
            self.assertEqual(ln[D.EDIT_COL], '0')
            text[n - 1] = ln[:D.EDIT_COL] + '1' + ln[D.EDIT_COL + 1:]
        import tutorial
        v2 = tutorial.file_codes('\n'.join(text))
        self.assertEqual(D.saved_codes(self.sess.m), [(1, v1), (2, v2)])

    def stage(self, name):
        import winfb
        fr = winfb.Frame()
        fr.rows = list(self.frames[name])
        return fr

    def test_console(self):
        # the primer's compile (after `!exit`), then the loop's recompile
        got = D.window_text(self.sess.m, self.stage('compiler_exit'), 'PIMOS CONSOLE')
        for want in ('COMPILE> sample1', 'Compile File : >sys>user>pmpsi>sample1.kl1.1',
                     '[sample1.kl1@0] Compile Module : sample1',
                     'Compile Succeeded : sample1', '"work:: sample1" Loaded',
                     'COMPILE> !exit'):
            self.assertIn(want, got)
        got = D.window_text(self.sess.m, self.sess.dev.frame, 'PIMOS CONSOLE')
        for want in (' The value of task: package is work .',
                     'Shell>> compile(["sample1"])',
                     'Compile File : >sys>user>pmpsi>sample1.kl1.2',
                     'Compile Succeeded : sample1', '"work:: sample1" Updated'):
            self.assertIn(want, got)

    def test_compile_read_the_psi_file(self):
        # the compiler's 201 on the home file went to the PSI and was
        # answered from its tree (the tape: device opened, 222's attributes
        # of the 1,098-byte file Pmacs saved)
        import fep_bridge as FB
        sizes = []
        for e in self.t['exchanges']:
            for r in e['from_psi']:
                raw = bytes.fromhex(r)
                msg = FB.fepm.unpack_message(raw[8:])
                if len(msg) == 2 and isinstance(msg[1], bytes) and b'\x00\x0a' in msg[1] \
                        and len(msg[1]) > 40:
                    sizes.append(msg[1])
        self.assertTrue(sizes)
        self.assertIn('1098', D.path_text(sizes[0]))

    def test_listener(self):
        # the Listener's window where the sweep put it (LISTENER_SWEEP's
        # corners), the primer's goal answered
        m = self.sess.m
        ws = dict(D.windows(m))
        p = ws[' KL1 Listener']
        (x1, y1), (x2, y2) = D.LISTENER_SWEEP
        g = [K.deref(m.get_slot(p, k)) for k in ('x', 'y', 'w', 'h')]
        # the height is whole text lines (pmacs_window text_fits/3): 359 of 361
        self.assertEqual(g, [x1, y1, x2 - x1 + 1, 359])
        got = D.window_text(m, self.sess.dev.frame, 'KL1 Listener')
        self.assertEqual([ln for ln in got if ln.strip()][:10], [
            '*** KL1 LISTENER (V 3.600 20-May-93) ***',
            'DEFAULT PACKAGE   : pimos',
            'CURRENT DIRECTORY : >sys>user>pmpsi',
            '[1] default_package(work).',
            '[2] sample1:sieve([1,2,3],E,O).',
            ' E =[2]',
            ' O =[1,3]',
            # after the edit and the recompile, in the same Listener
            '[3] sample1:sieve([1,2,3],E,O).',
            ' E =[1,3]',
            ' O =[2]'])

    def test_screen(self):
        # no glyph box drawn; the final frame pinned
        self.assertEqual(self.missing, 0)
        got = frame_pin(self.sess.dev.frame)
        self.assertEqual(got, FINAL_PIN)
        self.assertEqual(sorted(self.frames), sorted(n for _i, n in self.marks))


class Rule(unittest.TestCase):
    def fep(self):
        f = D.Kl1DevFep(lambda p: None, getb_unit=2, lines=())
        f.paths = []
        return f

    def path(self, text):
        import fep
        return fep.jis(text)

    def test_path_rule(self):
        f = self.fep()
        self.assertFalse(f.to_the_psi(40, [201, b'', b'', b'', self.path('pimos:pimos.conf')]))
        self.assertTrue(f.to_the_psi(41, [201, b'', b'', b'', self.path('me:pimos.init')]))
        self.assertTrue(f.to_the_psi(42, [201, b'', b'', b'', self.path('>sys>user>pmpsi>a.kl1')]))
        self.assertTrue(f.to_the_psi(43, [204, b'', b'', b'', self.path('>sys>user>pmpsi')]))
        self.assertTrue(f.to_the_psi(44, [104, b'', b'', b'']))
        self.assertFalse(f.to_the_psi(45, [310, b'', b'', b'']))

    def test_prompt_checkpoint_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'p.pkl')
            with open(p, 'wb') as f:
                pickle.dump((None, None, {'prompt': {}}), f)
            with self.assertRaises(SystemExit):
                D.PimSide(p)


@unittest.skipUnless(os.environ.get('KL1DEV_LIVE'), 'KL1DEV_LIVE=LINK.pkl runs PIMOS (~85 s)')
class Live(unittest.TestCase):
    def test_live_equals_tape(self):
        t, evs, marks = D.load_tape()
        sess, stop, _f = D.run(pimos=os.environ['KL1DEV_LIVE'], evs=evs, marks=marks)
        self.assertEqual(sess.exchanges, t['exchanges'])
        self.assertEqual(sess.pim.m.tr.instructions, t['result']['instructions'])


if __name__ == '__main__':
    unittest.main()
