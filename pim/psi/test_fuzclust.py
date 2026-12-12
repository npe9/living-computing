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
opens, "rice", "noodles", "bread" are typed and drawn as nodes; end,
yes and the clustering menus; the average tree (GRAPE-local class
average_tree, INTERPOLATED, 2026-12-12); the similarity matrix, a value
entered with its meter (0.5) and sent; the stop is new/2 to
#fuzzy_clustering, held nowhere (readme "Past the average tree").  The
GRAPE mark and the message windows' grape_16 text (owner rule "Fonts").
Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).

Injections, OBSERVED 2026-12-10, re-run 2026-12-12 with the last ten
(python3 tools/inject_run.py tools/injections/fuzclust.json; S =
test_route, R = test_self_route):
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
  entry_vector_shares_variable    none since before 2026-12-12 (NOT
                                  caught on master aa5a06dd too; was R)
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
  average_tree_resolves_to_simpos R
  average_tree_missing            test_average_tree, R
  grape_mark_not_aliased          test_grape_mark, R
  font_options_off                S, R
  font_option_dropped             test_io_window_font_option, S, R
  superior_window_no_mouse_input  R
  popup_window_no_mouse_input     R
  float_number_string_missing     test_float_number_string, R
  float_number_string_truncated   test_float_number_string
  putt_float_refused              R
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
        # (2026-12-12: me and new drawn again, the message window's text
        # in grape_16 from its create option font(F), standard_io_window
        # font_option/2; until then 117323 and 126004, the default font)
        # 2026-12-12 (the font sweep, after GRAPE round two merged): re-pinned
        # for the band's kanji_16 label and the default font's partner where
        # test_11 boxes were; the re-rendered PNGs differ from GRAPE's only in
        # those cells and the band (tools/font_sweep.py scan: 0 boxes)
        self.assertEqual(rep['dots'], {'menu': 124460, 'grape': 117845, 'me': 114461,
                                       'new': 125662, 'problem': 118277, 'single': 118174})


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
        # SIMPOS and stopped there until 2026-12-12.  Now (owner decision,
        # "do recommended") the GRAPE-local class average_tree,
        # INTERPOLATED (fuzclust.AVERAGE_TREE: nature tree, create_
        # average_tree/3 is create_tree/3), takes it.  More objects are
        # typed first ("noodles", "bread": the held flow reads one a line
        # until end; OURS texts), so the similarity matrix is 3 x 3
        # (matrix.clu:57-66).  Its window is read with read_click_with_
        # position/4 on the my_superior_window (superior_window with
        # as_mouse_input, INFERENCE); the cell of rice and noodles opens
        # the meter (input_mat.clu, a standard_popup_window, INFERENCE);
        # a click half way gives 0.5 (get_number_string/3 of a float,
        # INFERENCE form "0.5"); do_it draws it in both cells and the
        # sender writes it with putt/2 (the ESP manual's float notation,
        # PRINTED) to the data manager, whose make_tree/4 (tree.tree:65-72)
        # sends new/2 to #fuzzy_clustering: the fuzzy clustering itself,
        # a class no held member defines (FINDING; readme "Past the
        # average tree").  The GRAPE mark (A0 A0, code 0x2020, drawn as
        # grape_28's 0x2121, the same dots) and the message window's help
        # lines in grape_16 (font_option/2) since 2026-12-12: the dots
        # from do_it on moved with them
        stop, rep = session('self')
        self.assertEqual(stop, 'simpos: send simpos##fuzzy_clustering:new/2 (class class not loaded)')
        self.assertEqual(rep['where'][:3], ['user##tree @74', 'user##tree @4f',
                                            'user##data_mnger @78d'])
        self.assertEqual(rep['ports'], ['psi::ctlsender', 'psi::ctlrcver', 'psi::sender',
                                        'psi::rcver'])
        self.assertEqual(rep['stages'], ['menu', 'grape', 'me', 'new', 'problem', 'multi', 'own',
                                         'do_it', 'object', 'object2', 'object3', 'end', 'yes',
                                         'cluster', 'fuzzy', 'range', 'cell', 'similarity',
                                         'meter_do_it'])
        # OBSERVED 2026-12-12 (docs/simpos/screens/fuzclust_7-19): the
        # participant menu (with "psi :"), the item on (reversed), the
        # main window, knowledge tree and input window, "rice",
        # "noodles", "bread" in the tree, "以上でよろしいですか? (yes/no)",
        # the confirm menu, the clustering menu, the range menu, the
        # similarity matrix, the meter, its bar at 0.5, 0.5 in two cells
        # 2026-12-12 (the font sweep, after GRAPE round two merged): re-pinned
        # for the band's kanji_16 label and the default font's partner where
        # test_11 boxes were; the re-rendered PNGs differ from GRAPE's only in
        # those cells and the band (tools/font_sweep.py scan: 0 boxes)
        self.assertEqual({k: rep['dots'][k] for k in rep['stages'][5:]},
                         {'multi': 123331, 'own': 128551, 'do_it': 98383, 'object': 102451,
                          'object2': 103253, 'object3': 103843, 'end': 104682, 'yes': 136572,
                          'cluster': 136610, 'fuzzy': 136376, 'range': 138032, 'cell': 141751,
                          'similarity': 144751, 'meter_do_it': 141128})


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

    def test_average_tree(self):
        # the GRAPE-local class average_tree (INTERPOLATED, fuzclust.
        # AVERAGE_TREE), compiled apart from the held 79: its nature is
        # GRAPE's tree, and datamng.grape:508's #average_tree names it,
        # not SIMPOS's
        import kl0 as K
        ts, _rep = fuzclust.compile_package()
        self.assertEqual(len(ts), 79)
        self.assertNotIn('user##average_tree', {t.id for t in ts})
        self.assertEqual([t.id for t in fuzclust.ours_classes()], ['user##average_tree'])
        m = live()
        fuzclust.install(m)
        cls = K.ClassRef('user##average_tree')
        v = K.Var()
        got = [K.deref(v) for _ in m.solve_send(cls, 'create_average_tree',
                                                [K.Str('average'), v, cls])]
        self.assertEqual(len(got), 1)
        t = got[0]
        self.assertEqual(t.cid, 'user##average_tree')
        self.assertEqual(K.deref(m.get_slot(t, 'psinode')).text, 'average')
        # tree's nature matrix: init_matrix/2 (datamng.grape:509)
        self.assertEqual(len(list(m.solve_send(t, 'init_matrix', [3, t]))), 1)
        self.assertEqual(m.get_slot(t, 'matrix_size'), 3)

    def test_grape_mark(self):
        # A0 A0 (window.net:104 and three more) is one character, read as
        # 0x2121 (ESC $ B ! !); grape_28 holds the GRAPE mark at 0x2020
        # and 0x2121 (and 0, 1, 0x100, 0x101) dot for dot
        import winfb
        self.assertEqual(sum(fuzclust.archive()[n].count(fuzclust.MARK_RAW)
                             for n in fuzclust.sources()), 4)
        line = fuzclust.text('fuzclust/src/window.net').split('\n')[103]
        self.assertIn('"　",#grape_font!font2', line)
        f = winfb.Font(fuzclust.f822_of(fuzclust.archive()['fuzclust/install/grape_28.font']))

        def dots(code):
            x, y, gw, gh, _b = f.records[code]
            return [f.bits(x, y, gw, r) for r in range(gh)]

        mark = dots(0x2020)
        self.assertTrue(any(mark))
        for c in (0x2121, 0, 1, 0x100, 0x101):
            self.assertEqual(dots(c), mark, hex(c))
        self.assertNotEqual(dots(0xffff), mark)
        self.assertTrue(winfb.jis_indexable(0x2121))
        self.assertFalse(winfb.jis_indexable(0x2020))

    def test_float_number_string(self):
        # symbolizer get_number_string/3 of a float (INFERENCE form) and
        # putt/2's float in the ESP manual's notation, read back
        import kl0 as K
        import esp_reader
        import simpos_files
        m = live()
        sy = K.ClassRef('simpos##symbolizer')
        for v, want in ((0.5, '0.5'), (1.0, '1.0'), (0.05, '0.05'), (12.25, '12.25'),
                        (0.7, '0.7'), (0.1234567, '0.123457'), (-2.5, '-2.5'), (0.0, '0.0')):
            out = K.Var()
            got = [K.deref(out).text for _ in m.solve_send(sy, 'get_number_string',
                                                           [K.Flt.of(v), out, sy])]
            self.assertEqual(got, [want], v)
        for v, want in ((0.5, '0.5'), (0.1, '0.1'), (1e-7, '1.0^-7'), (3e9, '3.0^9')):
            t = K.Flt.of(v)
            txt = simpos_files.float_text(K, t)
            self.assertEqual(txt, want)
            back = esp_reader.Reader(K, esp_reader.tokens(txt)).term(1200)
            self.assertEqual(K.deref(back).bits, t.bits)

    def test_io_window_font_option(self):
        # standard_io_window's create option font(F) is its font (TM-125
        # Table 1; g_menu_pro.ctl:17-25) when the switch fuzclust.install
        # sets is on, and not otherwise (the other runs as they were)
        import kl0 as K
        m = live()
        cls = K.ClassRef('simpos##standard_io_window')

        def font_of():
            w = K.Var()
            opts = K.Cons(K.Vec([K.Atom('font'), 7]),
                          K.Cons(K.Vec([K.Atom('label_flag'), K.Atom('off')]), K.NIL))
            got = [m.get_slot(K.deref(w), 'font') for _ in m.solve_send(cls, 'create',
                                                                         [opts, w, cls])]
            self.assertEqual(len(got), 1)
            return got[0]

        self.assertEqual(font_of(), 0)
        m.set_slot(cls, 'font_options', K.Atom('on'))
        self.assertEqual(font_of(), 7)


if __name__ == '__main__':
    unittest.main()
