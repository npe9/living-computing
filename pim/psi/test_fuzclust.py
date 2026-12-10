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
on/off menu).  The datagrams go through the OURS loopback (owner,
2026-12-09; psi/standin/sdatagram.esp).  Route 1, 単数 (single) and 実行:
the party is [] and the first send to it is refused (UNKNOWN).  Route 2
(--route self), 複数, this node, 実行: the participant runs on this PSI,
gets the problem through the loopback and opens its window; the stop is a
drawn window given a superior (readme).
Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).

Injections, OBSERVED 2026-12-10 (python3 tools/inject_run.py
tools/injections/fuzclust.json; S = test_route, R = test_self_route):
  login_user_list_missing         test_login_user_list, S, R
  font_not_converted              test_slot_font_on_screen, S, R
  sub_machine_own_device          test_slot_font_on_screen, S, R
  border_width_missing            S, R
  io_putf_missing                 S, R
  scrolling_menu_read_missing     S, R
  word_processor_mode_missing     S, R
  loopback_sender_dropped         test_loopback, S, R
  loopback_any_mailbox            S, R
  loopback_size_not_kept          test_loopback, R
  empty_destination_silent        S
  stream_set_get_missing          R
  multi_select_do_it_empty        R
  size_in_characters_ignored      R
  background_missing              R
  help_font_missing               R
Not proven: waiting_queue remove_frame/2 (stream_set get/2 leaving the
other queues) changes nothing these routes show (planted as a no-op, no
test failed, 2026-12-10).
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


def session(route='single'):
    """(stop, report) of a whole session by ROUTE, run once in a child
    process killed after LIMIT s (psi/test_disc.py's form)"""
    if route not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'fuzclust.py'), 'run', '--report',
                '--route', route]
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN[route] = ('timeout', {})
            return _RUN[route]
        stop, rep = None, {}
        for line in p.stdout.splitlines():
            if line.startswith('stop: '):
                stop = line[6:]
            elif line.startswith('report: '):
                rep = json.loads(line[8:])
        _RUN[route] = (stop, rep)
    return _RUN[route]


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
        # 単数 (single) chosen: the party is [] (decide_par.ctl:35-36), the
        # control ports open through the loopback, and the first send to
        # the party is a send to [], which the loopback refuses (UNKNOWN)
        self.assertEqual(stop, 'simpos: send user##ndatagram_debug:sdatagram_empty_destination_'
                         'unwitnessed/1 (no primary in the held classes; stand-in ancestors '
                         'simpos##sdatagram)')
        self.assertEqual(rep['where'][:3], ['simpos##sdatagram @6b', 'user##grape_system @133',
                                            'user##grape_system @30'])
        self.assertEqual(rep['ports'], ['psi::ctlsender', 'psi::ctlrcver'])
        self.assertEqual(rep['stages'], ['menu', 'grape', 'me', 'new', 'problem', 'single'])
        # each stage's screen, as the dots set (OBSERVED 2026-12-09; the
        # screens docs/simpos/screens/fuzclust_N_*.png): the cordinator
        # menu, the message window and problem menu, the problem window,
        # the participant menu, then the screen cleared
        self.assertEqual(rep['dots'], {'menu': 107866, 'grape': 100487, 'me': 104248,
                                       'new': 110097, 'problem': 99882, 'single': 100517})


    def test_self_route(self):
        # 複数, this node's own item, 実行: the party ["psi"]; the
        # coordinator starts the participant on this PSI (ctl.grape:82-90)
        # and both talk through the OURS loopback: the participant's
        # receiver and sender ports open, it is told the party and the
        # problem and get_object; it opens its window (the wait message
        # drawn) and stops when the title window, drawn on before it has a
        # superior, is given one (standard_io_window set_superior/2 of a
        # drawn window, not stood in)
        stop, rep = session('self')
        self.assertEqual(stop, 'simpos: send simpos##standard_io_window:not_stood_in/2 '
                         '(not in the stand-in)')
        self.assertEqual(rep['where'][:3], ['simpos##standard_io_window @23a', 'user##cliant @496',
                                            'user##cliant @1d7'])
        self.assertEqual(rep['ports'], ['psi::ctlsender', 'psi::ctlrcver', 'psi::sender',
                                        'psi::rcver'])
        self.assertEqual(rep['stages'], ['menu', 'grape', 'me', 'new', 'problem', 'multi', 'own',
                                         'do_it'])
        # OBSERVED 2026-12-10 (docs/simpos/screens/fuzclust_7-9): the
        # participant menu (with "psi :"), the item on (reversed), the
        # wait window
        self.assertEqual({k: rep['dots'][k] for k in ('multi', 'own', 'do_it')},
                         {'multi': 109847, 'own': 115052, 'do_it': 99418})


class Units(unittest.TestCase):
    def test_loopback(self):
        # the OURS loopback: a datagram sent to an address arrives at the
        # port of that address with its elements, its size in bytes and
        # the sender's address
        import kl0 as K
        m = live()
        nd, nlb = K.ClassRef('simpos##ndatagram'), K.ClassRef('simpos##network_listener_buffer')

        def one(recv, name, args):
            sols = list(m.solve_send(recv, name, args + [recv]))
            self.assertEqual(len(sols), 1, name)

        p1, p2, b1, b2 = K.Var(), K.Var(), K.Var(), K.Var()
        one(nd, 'get_dgm_port', [p1, K.Str('psi::a')])
        one(nd, 'get_dgm_port', [p2, K.Str('psi::b')])
        one(nlb, 'create', [b1, 1024, 16])
        one(nlb, 'create', [b2, 1024, 16])
        s = K.Var()
        one(K.deref(b1), 'data_buffer', [s])
        st = K.deref(s)
        self.assertEqual(len(st.codes()), 1024)
        st.text = 'lunch' + st.text[5 * 6:]     # each element still 0 reads <0000>
        one(K.deref(b1), 'set_send_data_size', [10])
        one(K.deref(p1), 'send_dgm', [K.deref(b1), K.Str('psi::b')])
        sender, data, size = K.Var(), K.Var(), K.Var()
        one(K.deref(p2), 'receive_dgm', [K.deref(b2), sender, K.Var()])
        one(K.deref(b2), 'convert', [data, size, K.Var(), K.Var(), K.Var(), K.Var()])
        self.assertEqual(K.deref(size), 10)
        self.assertEqual(K.deref(data).text[:5], 'lunch')
        self.assertEqual(K.deref(sender).text, 'psi::a')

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
