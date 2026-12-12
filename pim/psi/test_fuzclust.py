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
gets the problem through the loopback and opens its window; its title
window, drawn before it is shown, is given a superior and drawn again in
its inferior form (open decision 2 option (b), OURS); the knowledge tree
opens, "rice" is typed in the input window and drawn as the tree's node;
the stop is every process waiting for input (readme "Past the title
window").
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
  surface_drawings_dropped        R
  surface_superior_refused        R
  entry_vector_shares_variable    R
  labeled_superior_no_mouse_input R
  bare_font_name_not_in_font_dir  R
  process_wait_missing            R
  process_post_missing            test_post_counted
  window_without_label_missing    R
  read_with_click_missing         R
  search_table_get_table_missing  R
  string_search_point_kept        test_string_search
  string_search_missing           test_string_search, R
  float_slot_refused              test_compile, test_float_slot, R
  putc_output_end_not_kept        R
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
        # three slots whose initial value is no constant (sketch_graph's
        # #sketch_graph!search and two more), each refused and left 0; the
        # six float slots (tool.graph:74 `level := 0.0`, ...) are
        # constants since 2026-12-10 (espc, a template float)
        self.assertEqual(len(rep['refused']), 3)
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
        # 2026-12-12 (the font sweep, tools/font_sweep.py): re-pinned for the
        # default font's partner (kanji_11 / held b_8_14) and the band's
        # kanji_16 glyphs where boxes were; the routes' PNGs re-run differ
        # from the committed ones only in those cells and the band
        self.assertEqual(rep['dots'], {'menu': 124460, 'grape': 117845, 'me': 114020,
                                       'new': 124663, 'problem': 118277, 'single': 118174})


    def test_self_route(self):
        # 複数, this node's own item, 実行: the party ["psi"]; the
        # coordinator starts the participant on this PSI (ctl.grape:82-90)
        # and both talk through the OURS loopback: the participant's
        # receiver and sender ports open, it is told the party and the
        # problem and get_object.  It opens its main window (the title
        # window drawn on before it had a superior, then put in it: open
        # decision 2 option (b), 2026-12-10), the knowledge tree window
        # (tree_window, its menu process waiting on wait/1 until posted)
        # and the input window's question; an object typed ("rice", OURS
        # text) is drawn as a node of the tree.  Then the input the held
        # screens name (MENDELS scripted input's rule): `end` (the message
        # window's dispmsg.grape:21), `yes` to 以上でよろしいですか?
        # (get_obj.grape:62-65), the confirm menu's next state
        # クラスタリング, the clustering menu's 類以度クラスタリング and the
        # range menu's いいえ (cliant.grape:219-266): the participant
        # reports fuzzy_clustering(20) to the coordinator's syncronizer,
        # which stopped at get_atom_string/3 on it until owner decision 4
        # (2026-12-10, "do recommended": kl0.py's get_atom_string/3 fails
        # on a structure, INFERENCE from syncer.grape:103-107, whose first
        # clause has no cut and whose send/4 cut_and_fail backtracks into
        # the second).  Now the loop goes on and the data manager is asked
        # for the average tree: datamng.grape:508 make_average_tree/1
        # sends create_average_tree/3 to #average_tree, a class no held
        # GRAPE member defines (only senders: datamng.grape:181 (comment),
        # :508; tool.graph's average_tree_message/2), so it resolves to
        # SIMPOS and stops there.  Screens unchanged (the dots below)
        stop, rep = session('self')
        self.assertEqual(stop, 'simpos: send simpos##average_tree:create_average_tree/3 (class class not loaded)')
        self.assertEqual(rep['where'][:3], ['user##data_mnger @90c', 'user##data_mnger @934',
                                            'user##data_mnger @be'])
        self.assertEqual(rep['ports'], ['psi::ctlsender', 'psi::ctlrcver', 'psi::sender',
                                        'psi::rcver'])
        self.assertEqual(rep['stages'], ['menu', 'grape', 'me', 'new', 'problem', 'multi', 'own',
                                         'do_it', 'object', 'end', 'yes', 'cluster', 'fuzzy',
                                         'range'])
        # OBSERVED 2026-12-10 (docs/simpos/screens/fuzclust_7-15): the
        # participant menu (with "psi :"), the item on (reversed), the
        # main window, knowledge tree and input window, "rice" in the
        # tree, "以上でよろしいですか? (yes/no)", the confirm menu, the
        # clustering menu, the range menu, the range menu closed
        # 2026-12-12 (the font sweep, tools/font_sweep.py): re-pinned for the
        # default font's partner (kanji_11 / held b_8_14) and the band's
        # kanji_16 glyphs where boxes were; the routes' PNGs re-run differ
        # from the committed ones only in those cells and the band
        self.assertEqual({k: rep['dots'][k] for k in ('multi', 'own', 'do_it', 'object', 'end',
                                                      'yes', 'cluster', 'fuzzy', 'range')},
                         {'multi': 122350, 'own': 127570, 'do_it': 97899, 'object': 101967,
                          'end': 102806, 'yes': 135270, 'cluster': 135308, 'fuzzy': 135074,
                          'range': 132777})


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

    def test_float_slot(self):
        # a float slot value is the template's constant (espc, 2026-12-10):
        # tree_window's `level := 0.0` (tool.graph:74)
        ts, _rep = fuzclust.compile_package()
        t = [x for x in ts if x.id == 'user##tree_window'][0]
        s = [x for x in t.instance_slots if x.name.endswith('level')][0]
        self.assertEqual(s.init, ('const', 0))
        import kl0 as K
        v = K.slot_value(s)
        self.assertIsInstance(v, K.Flt)

    def test_string_search(self):
        # editor_text_buffer string_search/3 (get_obj.grape:138-147): the
        # codes searched for from the point; found, the point just after
        # them; not found, it fails and the point stays (OURS)
        import kl0 as K
        m = live()
        cls = K.ClassRef('simpos##editor_text_buffer')
        b = K.Var()
        self.assertEqual(len(list(m.solve_send(cls, 'create', [b, 256, cls]))), 1)
        b = K.deref(b)

        def one(name, args):
            return len(list(m.solve_send(b, name, args + [b])))

        self.assertEqual(one('insert_string', [K.Str('rice<000a>lunch<000a>lunch<000a>')]), 1)
        self.assertEqual(one('move_to_first', []), 1)

        def codes(t):
            # the string's codes as GRAPE gets them (symbolizer
            # string_to_list/3, get_obj.grape:109)
            sym, out = K.ClassRef('simpos##symbolizer'), K.Var()
            self.assertEqual(len(list(m.solve_send(sym, 'string_to_list', [out, K.Str(t), sym]))), 1)
            return K.deref(out)

        self.assertEqual(one('string_search', [0, codes('lunch')]), 1)
        self.assertEqual(m.get_slot(b, 'point'), 10)
        self.assertEqual(one('string_search', [0, codes('lunch')]), 1)
        self.assertEqual(m.get_slot(b, 'point'), 16)
        self.assertEqual(one('string_search', [0, codes('rice')]), 0)
        self.assertEqual(m.get_slot(b, 'point'), 16)

    def test_post_counted(self):
        # process post/1 to a process not suspended is kept; its next
        # wait/1 takes it and does not suspend (standin/process.esp,
        # INFERENCE: tool.graph:713-719 posts before the menu process
        # waits)
        import kl0 as K
        m = live()
        p = K.make_instance(m, 'simpos##process')
        m.set_slot(p, 'status', K.Atom('active'))

        def one(name):
            return len(list(m.solve_send(p, name, [p])))

        self.assertEqual(one('post'), 1)
        self.assertEqual(m.get_slot(p, 'posts'), 1)
        self.assertEqual(one('wait'), 1)
        self.assertEqual(m.get_slot(p, 'posts'), 0)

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
