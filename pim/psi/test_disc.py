#!/usr/bin/env python3
"""DISC, the experimental system analysing the discourse structure of
Japanese text (IFS No.50, natural-lang/simpos/disc.tar.Z, ICOT 1992) on
kl0 with the SIMPOS stand-ins: psi/disc.py, docs/apps_plan.md §4,
psi/readme/disc.md.

The archive compiles whole (90 classes in four packages; two classes
defined twice, the later kept).  The session (psi/disc.py run): INSTALL
3's second route, bun_cut from the system menu, "file -> pool", exit,
then through.  The held through runs bun_cut .. struct, struct_io's view,
wadai, preio_for_display out and convert; the three files it writes again
(display1.data, display2.data, bunmyaku.view) are the archive's copies
of the 1992 run's, text for text (RUNS-MATCHES on them).  Then preio_for_display in opens a second input
file with an unbound name (demo_disp.esp:164): the stand-in's create/3
binds a scratch file and keeps the bound Obj (the owner's decision
2026-12-09, OURS), so the held route goes on to context_disp's display.
INSTALL 3 (3)'s chapter 1 and paragraph 1 are typed; the candidate menus
fill with items cut to the menu's inside width in characters (the
owner's decision 2026-12-09: INFERENCE from the held callers, no printed
source).  The session ends with the display waiting for input.
Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).

Injections, OBSERVED 2026-12-27 (gap G2; python3 tools/inject_run.py
tools/injections/disc.json; 17 of 17 caught, each failed set as listed
there; R = test_route, D = test_display, S = test_repair_route, C =
test_getl_through_held_copy, E = test_chapter_end_is_three_empty_lines):
  unquote_atom_ignored          test_unquote_atom
  title_not_put                 R, D, test_pool_route_parsed
  load_id_term_refused          R, D, S
  superior_window_not_superior  R, D, S
  typed_not_to_superior         R, D, S
  choice_window_at_origin       test_choice_window_position, R, D, S
  menu_clear_missing            R, D, S
  less_than_not_builtin         test_compile, R, D, S, C, E, test_held_stop, test_pool_route_parsed
  create_unbound_name_fails     test_create_unbound_pathname, R, D, S
  menu_inside_in_dots           test_menu_inside_in_characters, R, D, S
  get_font_missing              R, S
  eq_not_builtin                test_builtin, S
  test_doc_not_repaired         test_repaired_test_doc, S
  exception_not_the_stop        test_held_stop
  getl_pair_of_empty_lines_as_three  test_held_stop, C, E, S (a reader
                                "fixed" to give the held route its third
                                empty line)
  getl_empty_lines_skipped      test_held_stop, C, E, S
  unbound_operand_is_zero       test_held_stop, E
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import disc  # noqa: E402

LIMIT = 1200     # s for a whole session (about 5 s, 2026-12-09; syntax_repair 125 to 570 s by the machine, 2026-12-27)
_RUN = {}


def session(route='pool'):
    """(stop, report) of a whole session on ROUTE, run once in a child
    process killed after LIMIT s (psi/test_utter.py's form; route
    syntax_repair about 125 s, 2026-12-26)"""
    if route not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'disc.py'), 'run', '--report',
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


class Compile(unittest.TestCase):
    def test_compile(self):
        ts, rep = disc.compile_packages()
        self.assertEqual(len(ts), 90)
        self.assertEqual((rep['dropped'], rep['failed'], rep['refused']), ([], {}, []))
        self.assertEqual(sorted(rep['replaced']), ['tjbunmyaku##bounded_sorted_set',
                                                    'unilingua##bobj_TOSSFTB50'])
        pk = sorted({t.id.split('##')[0] for t in ts})
        self.assertEqual(pk, ['jo_exk', 'jo_v10', 'tjbunmyaku', 'unilingua'])


class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        # INSTALL 3's steps all taken: the session ends with the display
        # waiting for its next input (context_disp select_disp/1's read/3)
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        # (the same instructions: offsets moved 2026-12-19 by the LOCelm after
        # each class constant, espc.CLASS_LOC; with it off the old ones hold;
        # 2026-12-26 one place further in: as_superior read/3 has a frame of
        # its own while it waits, matching the input after it is taken)
        self.assertEqual(rep['where'][3], 'simpos##as_superior @d0')
        self.assertEqual(rep['where'][4:7], ['tjbunmyaku##context_disp @175',
                                             'tjbunmyaku##context_disp @41',
                                             'tjbunmyaku##demo_through_tmp @de'])
        self.assertEqual(rep['stages'], ['menu', 'bun_cut', 'to_pool', 'bun_cut_exit',
                                         'through_menu', 'through', 'chapter', 'paragraph'])
        through = rep['transcripts'][-1]
        self.assertEqual(len(through), 11)
        self.assertEqual((through[0], through[-1]), ('bun_cut executing...', 'struct executing...'))
        # the three files the 1992 run wrote, written again: the same text
        # (until 2026-12-27 "but for the held copy's final newline": that
        # newline was the stand-in's, txtstrct.file_codes)
        self.assertEqual(rep['files'], {
            'display1.data': {'held': 2113, 'ours': 2113, 'same': True},
            'display2.data': {'held': 6225, 'ours': 6225, 'same': True},
            'bunmyaku.view': {'held': 3545, 'ours': 3545, 'same': True}})
        # so the archive keeps a PSI file's empty lines and line ends as
        # they were: the view, written by the held code, has five pairs of
        # empty lines, and no newline at its end
        view = disc.text('bunmyaku.view')
        self.assertEqual((view.count('\n\n\n'), view.endswith('\n')), (5, False))

    def test_display(self):
        # past preio_for_display in (create/3 on an unbound name, OURS) to
        # the display; chapter 1 fills the inter-paragraph candidate menu:
        # items_entry/4's item is the number, the head, Ucnt - Length + 1
        # blanks and the score, Ucnt + 4 characters: Ucnt = 12, the menu's
        # inside 19 characters (306 dots, kanji_16's 16-dot cell) less 7
        stop, rep = session()
        self.assertEqual(rep['menus'][0], [' 1[1]          0'])
        # paragraph 1 fills the intra-paragraph menu (two items not ASCII:
        # their lengths); the source text menu stays empty
        self.assertEqual(rep['menus'][1:], [[16, 17], []])


class SyntaxRoute(unittest.TestCase):
    """INSTALL 3's first route ("In case of execution from syntactic
    anlysis", 2026-12-26): ex_bunkaiseki from the system menu (the held
    login.com's item jo_exk##exec_bunkaiseki) reads Data:test.doc into the
    data pool (sentence.esp) and parses each title and sentence with the
    grammar object unilingua##bobj_TOSSFTB50 (analy.esp; its cond/2 ends
    in the builtin class, disc.install_builtin, INFERENCE); then through
    and INSTALL 3 (3) as on the second route."""

    def test_held_stop(self):
        # the held test.doc has two empty lines before each title; the
        # held sen_set/10 leaves Para and BN unbound after the second (state
        # para2), and the title line's last clause gives Para to
        # new_data_pool's list_index as a key, then adds 1 to BN: the
        # firmware's illegal-input exception (kl0.Trapped; nothing
        # catches it, no SIMPOS handler modelled).  A FINDING in held code
        # and held data, as Utter's held route (OBSERVED 2026-12-26: at the
        # add, sentence @e0; since F6-47, 2026-12-27, one goal earlier, at
        # sentence @df: the unbound key stored in list_index's entry, the
        # same exception)
        stop, rep = session('syntax')
        self.assertTrue(stop.startswith("exception: ('illegal_input', 'an unbound variable stored in a "), stop)
        at = rep['where'].index('tjbunmyaku##new_data_pool @18f')
        self.assertEqual({w.split()[0] for w in rep['where'][:at]}, {'simpos##list_index'})
        self.assertEqual(rep['where'][at + 1:at + 6], ['tjbunmyaku##sentence @df', 'tjbunmyaku##sentence @90',
                                            'tjbunmyaku##sentence @63', 'tjbunmyaku##sentence @2d',
                                            'tjbunmyaku##exec_bunkaiseki_tmp @40'])
        self.assertEqual(rep['transcripts'][0], ['SENTENCE START'])
        # gap G2 (2026-12-27): what sentence.esp was given is the printed
        # text line for line (lengths), the last one the second title
        held = [len(x) for x in disc.text('DATA/test.doc').split('\n')]
        self.assertEqual(held[7:10], [0, 0, 12])
        self.assertEqual(rep['lines'], held[:10])

    def test_repair_route(self):
        # route syntax_repair (OURS): test.doc with a third empty line
        # before each title (disc.repaired_test_doc).  The 12 sentences
        # of its three chapters are read and every one parses (a Result
        # other than []); through runs its eleven steps and writes the
        # three files (new versions, no held copy for test.doc: the held
        # ones are analysis.data's); the display takes chapter 1 and
        # paragraph 1 and waits (RUNS-NO-ORACLE; OBSERVED 2026-12-26)
        stop, rep = session('syntax_repair')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'ex_bunkaiseki', 'through_menu', 'through',
                                         'chapter', 'paragraph'])
        self.assertEqual(rep['where'][4:7], ['tjbunmyaku##context_disp @175',
                                             'tjbunmyaku##context_disp @41',
                                             'tjbunmyaku##demo_through_tmp @de'])
        self.assertEqual(rep['transcripts'][0], ['SENTENCE START', ' --> sentence end.', '',
                                                 'ANALYZE START', ' --> analyze end.', ''])
        through = rep['transcripts'][-1]
        self.assertEqual((len(through), through[-1]), (11, 'struct executing...'))
        self.assertEqual(rep['parsed'], [12, 12])
        self.assertEqual({k: v['ours'] for k, v in rep['files'].items()},
                         {'display1.data': 3617, 'display2.data': 9061, 'bunmyaku.view': 4779})
        self.assertEqual(rep['menus'][0], [' 1[1]          0'])

    def test_pool_route_parsed(self):
        # the second route's pool comes from analysis.data, whose 18
        # entries all hold a parse
        stop, rep = session()
        self.assertEqual(rep['parsed'], [18, 18])


class Reader(unittest.TestCase):
    """Gap G2 (docs/gaps_plan_2026-12-27.md): is the first route's stop our
    text reader's?  No: held code run on the reader says each line is
    given once, and the held sentence.esp ends a chapter on three empty
    lines only."""

    @staticmethod
    def machine():
        import simpos_live as SL
        m = SL.Session(SL.Screen(None)).m
        disc.install(m)
        m.reset()
        return m

    def test_getl_through_held_copy(self):
        # KWIC's held copy/3 (kwic-esp src/functions.esp:132-137: getl then
        # putl to the end) copies the three held texts code for code: no
        # line dropped, doubled or joined.  putl's layout is KNOWN-PLAINTEXT
        # (simpos_files.output_line), so getl's is what is tested
        import re
        import espc
        import ifs_sweep as X
        import kl0 as K
        import txtstrct
        src = espc.esplex.decode(
            X.archive('natural-lang/simpos/kwic-esp.tar.Z')['src/functions.esp'])[0]
        body = re.search(r'^:copy\(_,Sobj,Dobj\):-.*?fail\),!;\n', src, re.M | re.S).group()
        ts, failed = espc.compile_text('class g2_copy has\n' + body + 'end.\n', 'simpos')
        self.assertEqual(failed, {})
        m = self.machine()
        for t in ts:
            m.lib.add(t)

        def create(cls, path):
            c, v = K.ClassRef('simpos##' + cls), K.Var()
            self.assertTrue(any(True for _ in m.solve_send(c, 'create', [v, K.Str(path), c])))
            return K.deref(v)
        c = K.ClassRef('simpos##g2_copy')
        for name in ('test.doc', 'test1.doc', 'test2.doc'):
            m.reset()
            i = create('standard_input_file', disc.HOME + '>DATA>' + name)
            o = create('standard_output_file', disc.HOME + '>' + name + '_copy')
            self.assertTrue(any(True for _ in m.solve_send(c, 'copy', [i, o, c])))
            self.assertTrue(K.deref(m.get_slot(o, 'text')).codes()
                            == txtstrct.file_codes(disc.text('DATA/' + name))[:-1], name)

    def test_chapter_end_is_three_empty_lines(self):
        # the held sentence.esp on two short chapters (text OURS) with N
        # empty lines between them: 0 or 1, one chapter (the second title
        # read as a sentence); 2, the held test.doc's, the stop; 3, two
        # chapters; 4, the empty title line's string_element refused
        import kl0 as K
        import txtstrct
        m = self.machine()
        c = K.ClassRef('tjbunmyaku##sentence')
        got = []
        for n in range(5):
            txtstrct.put_file(m, disc.HOME, 'g2_%d.txt' % n,
                              '\u25cfab\ncd\nef' + '\n' * (n + 1) + '\u25cfgh\nij')
            m.reset()
            try:
                ok = any(True for _ in m.solve_send(
                    c, 'execute', [K.Str(disc.HOME + '>g2_%d.txt' % n), c]))
            except (K.Raised, K.Refusal) as e:
                got.append(getattr(e, 'kind', type(e).__name__))
                continue
            self.assertTrue(ok)
            m.reset()
            v = K.Var()
            for _ in K.call_class_method(m, 'tjbunmyaku##new_data_pool', 'get_chap_num', [v]):
                got.append(K.resolve(v))
                break
        self.assertEqual((got[:4], len(got)), ([1, 1, 'illegal_input', 2], 5))
        self.assertNotIsInstance(got[4], int)


class Units(unittest.TestCase):
    def test_repaired_test_doc(self):
        t = 'a\n\n\n\u25cfb\nc\n\n\n\u25cfd'
        self.assertEqual(disc.repaired_test_doc(t), 'a\n\n\n\n\u25cfb\nc\n\n\n\n\u25cfd')
        held = disc.text('DATA/test.doc')
        self.assertEqual(held.count('\n\n\n\u25cf'), 2)
        self.assertEqual(disc.repaired_test_doc(held).count('\n\n\n\n\u25cf'), 2)

    def test_builtin(self):
        import kl0 as K

        class M:
            def __init__(self, x):
                self.x, self.out = [x], None

            def proceed(self):
                self.out = 'proceed'

            def fail(self):
                self.out = 'fail'

            def unify(self, a, b):
                return K.Machine.unify(self, a, b)

            def bind(self, v, t):
                v.ref = t
        v = K.Var()
        eq = K.Vec([K.Atom('='), v, K.Atom('a')])
        for f, x, want in ((disc.builtin_is_builtin, eq, 'proceed'),
                           (disc.builtin_is_builtin, K.Vec([K.Atom('unify'), v, 1]), 'proceed'),
                           (disc.builtin_is_builtin, K.Vec([K.Atom('foo'), 1]), 'fail')):
            m = M(x)
            f(m)
            self.assertEqual(m.out, want)
        m = M(eq)
        disc.builtin_execute_builtin(m)
        self.assertEqual((m.out, K.deref(v)), ('proceed', K.Atom('a')))
        with self.assertRaises(K.Refusal):
            disc.builtin_execute_builtin(M(K.Vec([K.Atom('<'), 1, 2])))

    def test_login_com(self):
        held = ('"pimos" := [ ">sys>csp>PIMOS.DIR"]\n'
                '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}')
        t = disc.login_com_text(held)
        self.assertIn('"me" := [ "user:bunmyaku" ]', t)
        self.assertIn('tjbunmyaku##demo_through_tmp', t)
        self.assertIn('jo_exk##exec_bunkaiseki', t)

    def test_create_unbound_pathname(self):
        # standard_input_file create/3 with an unbound pathname (the
        # owner's decision 2026-12-09, OURS): the name bound to a scratch
        # file; an unbound In made on it, a bound In kept as it is
        import kl0 as K
        import simpos_live as SL
        sess = SL.Session(SL.Screen(None))
        m = sess.m
        m.reset()
        cls = K.ClassRef('simpos##standard_input_file')
        name, first = K.Var(), K.Var()
        self.assertEqual(len(list(m.solve_send(cls, 'create', [first, name, cls]))), 1)
        f = K.deref(name)
        self.assertIsInstance(f, K.Instance)
        self.assertIs(K.deref(m.get_slot(K.deref(first), 'file')), f)
        held = K.deref(first)
        self.assertEqual(len(list(m.solve_send(cls, 'create', [held, K.Var(), cls]))), 1)
        self.assertIs(K.deref(m.get_slot(held, 'file')), f)

    def test_menu_inside_in_characters(self):
        # a scrolling menu's get_inside_size/3 in characters of its font's
        # cell, get_inside_units/3 that cell (INFERENCE from the held
        # callers), one answer only (the inherited dots no alternative)
        import kl0 as K
        import simpos_live as SL
        sess = SL.Session(SL.Screen(None))
        m = sess.m
        m.reset()
        cid = 'simpos##essential_scrolling_menu_with_superior_input_buffer'
        w = K.Var()
        opts = K.Cons(K.Vec([K.Atom('size'), 200, 100]), K.NIL)
        for _ in m.solve_send(K.ClassRef(cid), 'create', [opts, w, K.ClassRef(cid)]):
            break
        menu = K.deref(w)

        def answers(sel):
            a, b, out = K.Var(), K.Var(), []
            for _ in m.solve_send(menu, sel, [a, b, menu]):
                out.append((K.resolve(a), K.resolve(b)))
                if len(out) > 2:
                    break
            return out
        (dw, dh), = answers('get_inside_dots')
        (uw, uh), = answers('get_inside_units')
        self.assertGreater(uw, 1)
        self.assertEqual(answers('get_inside_size'), [(dw // uw, dh // uh)])

    def test_choice_window_position(self):
        # the menu window is put right of the execute menu (position(We,0),
        # We = 200): its stand-in's create/3 keeps the position given
        import kl0 as K
        import simpos_live as SL
        sess = SL.Session(SL.Screen(None))
        m = sess.m
        m.reset()
        w = K.Var()
        opts = K.Cons(K.Vec([K.Atom('position'), 200, 0]), K.NIL)
        # the first solution: this class's create/3 (the inherited one is
        # the combination's alternative, TM-388 §3.4)
        for _ in m.solve_send(K.ClassRef('simpos##choice_window_with_no_execute'), 'create',
                              [opts, w, K.ClassRef('simpos##choice_window_with_no_execute')]):
            at = K.resolve(m.get_slot(K.deref(w), 'at'))
            break
        self.assertEqual(repr(at), '[200,0]')

    def test_unquote_atom(self):
        # standard_output_file unquote_atom/1 (structio.esp's view file):
        # putt/2 writes an atom quoted before it, bare after
        import kl0 as K
        import simpos_fs
        import simpos_live as SL
        sess = SL.Session(SL.Screen(None))
        m = sess.m
        m.reset()
        out, p = K.Var(), K.Str('')
        p.text = '>sys>user>unq.txt'
        cls = K.ClassRef('simpos##standard_output_file')
        self.assertEqual(len(list(m.solve_send(cls, 'create', [out, p, cls]))), 1)
        o = K.deref(out)
        list(m.solve_send(o, 'putt', [K.Atom('Ab c'), o]))
        list(m.solve_send(o, 'unquote_atom', [o]))
        list(m.solve_send(o, 'putt', [K.Atom('Ab c'), o]))
        self.assertEqual(simpos_fs.text_of(K.deref(m.get_slot(o, 'text')).codes()), "'Ab c'Ab c")


if __name__ == '__main__':
    unittest.main()
