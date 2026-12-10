"""GRAPE, the knowledge acquisition groupware with its fuzzy clustering
tool (IFS No.29, solver-prover/simpos/fuzclust.tar.Z, 1992) on kl0 with
the SIMPOS stand-ins: psi/fuzclust.py, docs/apps_plan.md §4,
psi/readme/fuzclust.md.

The archive compiles whole (79 classes in package user; nine slots whose
initial value is no constant left as 0, each refused).  The session
(psi/fuzclust.py run): "GRAPE system" from the system menu (README 5,
HELD item); the cordinator menu lists "me" alone (no network: the
stand-in network_login_user's empty list); "me" picked, the environment
getter opens the message window and the problem menu; 新規 (new), a
problem typed (OURS text), the participant menu (the held mato
on/off menu): 単数 (single) and 実行.  GRAPE's sender then opens its
datagram port, `simpos##ndatagram get_dgm_port/3`, a network class not
stood in: the stop, an open owner decision (readme).
Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).

Injections, OBSERVED 2026-12-09 (python3 tools/inject_run.py
tools/injections/fuzclust.json; S = test_route):
  login_user_list_missing         test_login_user_list, S
  font_not_converted              test_slot_font_on_screen, S
  sub_machine_own_device          test_slot_font_on_screen, S
  border_width_missing            S
  io_putf_missing                 S
  scrolling_menu_read_missing     S
  word_processor_mode_missing     S
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import fuzclust  # noqa: E402

LIMIT = 300      # s for a whole session (about 10 s, 2026-12-09)
_RUN = {}


def session():
    """(stop, report) of a whole session, run once in a child process
    killed after LIMIT s (psi/test_disc.py's form)"""
    if not _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'fuzclust.py'), 'run', '--report']
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN[0] = ('timeout', {})
            return _RUN[0]
        stop, rep = None, {}
        for line in p.stdout.splitlines():
            if line.startswith('stop: '):
                stop = line[6:]
            elif line.startswith('report: '):
                rep = json.loads(line[8:])
        _RUN[0] = (stop, rep)
    return _RUN[0]


def live():
    import simpos_live as SL
    sess = SL.Session(SL.Screen(None))
    sess.m.reset()
    return sess.m


class Compile(unittest.TestCase):
    def test_compile(self):
        ts, rep = fuzclust.compile_package()
        self.assertEqual(len(ts), 79)
        self.assertEqual((rep['dropped'], rep['failed'], rep['replaced']), ([], {}, []))
        self.assertEqual(len(rep['refused']), 9)
        self.assertEqual({r[2] for r in rep['refused']}, {'slot value'})


class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        # single participant chosen, GRAPE's sender opens its datagram port
        self.assertEqual(stop, 'simpos: send simpos##ndatagram:get_dgm_port/3 (class class not loaded)')
        self.assertEqual(rep['where'][:4], ['user##ndatagram_debug @1c', 'user##grape_port @1f',
                                            'user##ctl_sender @35', 'user##grape_system @66'])
        self.assertEqual(rep['stages'], ['menu', 'grape', 'me', 'new', 'problem', 'single'])
        # each stage's screen, as the dots set (OBSERVED 2026-12-09; the
        # screens docs/simpos/screens/fuzclust_N_*.png): the cordinator
        # menu, the message window and problem menu, the problem window,
        # the participant menu, then the screen cleared
        self.assertEqual(rep['dots'], {'menu': 107866, 'grape': 100487, 'me': 104248,
                                       'new': 110097, 'problem': 99882, 'single': 100517})


class Units(unittest.TestCase):
    def test_login_user_list(self):
        # no network: no other user logged in (OURS)
        import kl0 as K
        m = live()
        cls = K.ClassRef('simpos##network_login_user')
        v = K.Var()
        self.assertEqual(len(list(m.solve_send(cls, 'login_user_list', [v, K.Atom('nil'), cls]))), 1)
        self.assertEqual(K.deref(v), K.NIL)

    def test_f822_of(self):
        # the held 32-bit .font as f822: every record kept, あ's dots the
        # held file's (psi/kanji_font.py grape_glyphs reads the same)
        import kanji_font as KF
        import winfb
        a = fuzclust.archive()
        sizes = {}
        for n in fuzclust.FONTS:
            f = winfb.Font(fuzclust.f822_of(a['fuzclust/install/' + n]))
            sizes[n] = (f.n, f.strip_bits, f.height)
        self.assertEqual(sizes, {'grape.font': (1130, 10928, 64),
                                 'grape_16.font': (7483, 54208, 64),
                                 'grape_28.font': (7, 196, 84)})
        raw = a['fuzclust/install/grape_16.font']
        f = winfb.Font(fuzclust.f822_of(raw))
        g = KF.grape_glyphs(raw)
        for code in (0x2422, 0x3021):
            x, y, gw, gh, _b = f.records[code]
            self.assertEqual([f.bits(x, y, gw, r) << (16 - gw) for r in range(gh)], g[code])

    def test_slot_font_on_screen(self):
        # a slot initialised by code runs on a sub-machine that shares the
        # screen device: grape_font's fonts get ids of this machine's
        # device (kl0 share_device, OURS)
        import kl0 as K
        import windev
        m = live()
        fuzclust.install(m)
        co = m.lib.build('user##grape_font')
        s = m.slot_store(None, co, 'class')
        f = K.deref(s[[e.name for e in co.class_slots].index('font')])
        fid = K.deref(m.get_slot(f, 'id'))
        self.assertGreater(fid, 0)
        self.assertIn(fid, windev.device(m).frame.fonts)


if __name__ == '__main__':
    unittest.main()
