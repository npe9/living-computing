"""EUODHILOS, a general reasoning system for a variety of logics (IFS
No.28, solver-prover/simpos/euod.tar.Z, IIAS/ICOT) on kl0 with the
SIMPOS stand-ins: psi/euod.py, docs/apps_plan.md §4, psi/readme/euod.md.

No EUODHILOS manual is held; the route follows T. Minami's 1989 slides
(89jSLD11.pdf p103-p109, PRINTED): the system menu, EUODHILOS, the LOGIC
menu (RECONSTRUCTED: the top-level class is lost), ** new ** and the
name `pred`, the function menu, SYNTAX, the p105 syntax typed, save,
make (the held generator writes the parser, unparser and fb classes; the
held Librarian copy catalogues them: " Generated "), test with the p105
string (`formula, formula1, formula2 ... success.`), INFERENCE_RULE, its
name menu, ** new **: the INFERENCE_RULE:pred window with the held icon
font.  The stop: the rule window's read loop sends
labeled_superior_window read_with_code/4, stood in 2026-12-27 (cbcdss): it
now waits there for the user.

Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).  The archive is read in memory; without it the session
and install tests are skipped.

Injections, OBSERVED: see tools/injections/euod.json and the table in
psi/readme/euod.md.
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

LIMIT = 120      # s for the whole session (about 2.5 s measured, 2026-12-10)
_RUN = {}


def have_archive():
    try:
        import euod
        euod.archive()
        return True
    except Exception:
        return False


def session(route='start'):
    """(stop, report) of the session, run once in a child process killed
    after LIMIT s (psi/test_papyrus.py's form)"""
    if route not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'euod.py'), 'run', '--report', '--route', route]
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


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        # until 2026-12-27 the stop was labeled_superior_window's missing
        # read_with_code/4; cbcdss (IFS No.69) stood it in on as_superior,
        # and the rule window now waits for a click
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'euod', 'new', 'name', 'syntax', 'type_syntax',
                                         'save', 'make', 'test', 'expression', 'all_syntax',
                                         'test_exit', 'inference_rule', 'rule_new'])
        self.assertIn('euodhilos##ras_inference_rule_window:goal/1 @b', rep['where'])
        # OBSERVED 2026-12-10 (docs/simpos/screens/euod_1-14): the system
        # menu with EUODHILOS; the LOGIC menu (** new **, ** end **); the
        # name window; the function menu `pred`; SYNTAX : pred with save
        # make test structure print reshape exit; " saved "; " Generated ";
        # Syntax_Test : pred, A&(A>B), "formula, formula1, formula2 ...
        # success."; the INFERENCE name menu; INFERENCE_RULE:pred with the
        # held icons
        # 2026-12-12 (the font sweep): rule_new 139172 -> 139600, the held
        # ifr_icon.font icons 0x0105/0x0205 now drawn (a host font indexes
        # any code), nothing else moved
        # 2026-12-14 (the Pmacs follow-ups, pmacs.md §9.6 (d)): the SYNTAX
        # pane shows the syntax typed (pmacs_window refresh/1 redisplays
        # the buffer the editor visits, not the window's first one), so
        # type_syntax, save, make, test_exit, inference_rule and rule_new
        # gain the text's 8,616 dots (7,450 from test_exit on); before,
        # the pane stayed blank (psi/readme/euod.md "Also noted")
        self.assertEqual(rep['dots'], {'menu': 124390, 'euod': 118688, 'new': 121138,
                                       'name': 124084, 'syntax': 129810, 'type_syntax': 138426,
                                       'save': 139551, 'make': 139876, 'test': 128416,
                                       'expression': 128424, 'all_syntax': 130076,
                                       'test_exit': 142627, 'inference_rule': 139377,
                                       'rule_new': 147050})

    def test_theory_files(self):
        # save wrote the syntax, make wrote it again (generate_parser/1
        # saves first, DEF/def.esp:710-715) and the three generated classes
        _stop, rep = session()
        self.assertEqual(rep['theory'], [
            ['fb.esp', 1, "class 'pred_fb' has"],
            ['unparser.esp', 1, "class 'pred_unparser' has"],
            ['parser.esp', 1, "class 'pred_parser' has"],
            ['syntax', 2, 'formula --> formula, ">", formula1;'],
            ['syntax', 1, 'formula --> formula, ">", formula1;']])


def twice_as_large(lines, w, h):
    """the W x H picture of LINES in the window's font, each dot 2 x 2: what
    the held print_out/1 makes of its window (DEF/def.esp:906-915)"""
    import espc
    import winfb
    frame = winfb.Frame(winfb.test_11())
    for y, ln in enumerate(lines):
        for x, c in enumerate(ln):
            if c != ' ':
                frame.glyph(0, espc.jis_code(c), 11 * x, 14 * y, 0)
    rows = [format(r, '0%db' % winfb.W)[:w // 2] for r in frame.rows[:h // 2]]
    return ['%x' % int(''.join(2 * c for c in r), 2) for r in rows for _ in (0, 1)]


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Print(unittest.TestCase):
    """2026-12-27: the held print commands, through the printer's spooler"""

    def test_syntax_printed(self):
        # `print` in SYNTAX's menu: current_buffer, then saved_syntax; a
        # page each, the window's dots twice as large
        import euod
        _stop, rep = session('print')
        self.assertEqual([n for n, _ in rep['printed']], ['hardcopy.1', 'hardcopy.2', 'printer.1'])
        want = [1280, 944, twice_as_large(euod.SYNTAX, 1280, 944)]
        self.assertEqual([p for _, ps in rep['printed'][:2] for p in ps], [want, want])

    def test_file_listed(self):
        # kk_print (WFFED/wffed2.esp:1046-1125) on the saved syntax: the
        # date, the time, the name and the page, a blank line, the text
        import euod
        _stop, rep = session('print')
        (page,) = rep['printed'][2][1]
        self.assertEqual(page[0].split(), ['1993.5.20', '0:0:0', '>sys>user>pmpsi>euod>THEORY>pred>syntax',
                                           'page', '1'])
        self.assertEqual(page[1:], euod.SYNTAX)


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Install(unittest.TestCase):
    def test_login_com(self):
        import euod
        held = ('define :- "pimos" := [ ">sys>csp>PIMOS.DIR"] .\npackage :- user .\n'
                '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}')
        out = euod.login_com_text(held)
        self.assertIn('"ras"   := [ "me:euod" ]', out)
        self.assertIn('package :- euodhilos .', out)
        self.assertIn('{"EUODHILOS", euodhilos}', out)

    def test_compile(self):
        # INSTALL 3's seven directories and the reconstructed classes
        # (MEASURED 2026-12-10).  CIL (2026-12-15): espc's set_slot/3 row
        # (blt 2f, psi/readme/cil.md) compiles kk_delete delete/2 and the 5
        # locals calling it: 42 -> 36 refused; DESQ (merged 2026-12-27, a
        # variable bound after the call that names it): 36 -> 10 (MEASURED against espc.py
        # before that row)
        # Kappa-II (2026-12-26): espc's rows for its built-ins and bytes#
        # (psi/readme/kappa2.md): 36 -> 10 refused, none newly refused
        import euod
        ts, rep = euod.compile_package()
        self.assertEqual((len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
                          rep['replaced']), (162, 1, 0, 10, ['euodhilos##kk_gc']))
        self.assertEqual(rep['dropped'], ['WFFED/wffed1.esp: 3 items not parsed'])

    def test_fonts(self):
        # the PSI-II fonts converted to f822 (euod.f822_of): the f822
        # bytes' lengths, MEASURED 2026-12-10
        import euod
        a = euod.archive()
        n = {f: len(euod.f822_of(a['Font/' + f])) for f in euod.FONTS}
        self.assertEqual(n, {'font.font': 5830, 'icon.font': 6812, 'ifr_icon.font': 3602,
                             'key_font.font': 37226})


class Units(unittest.TestCase):
    """the stand-ins and models EUODHILOS needed, on a live machine"""

    @classmethod
    def setUpClass(cls):
        cls.m = live()

    def run_goal(self, text):
        """solve the ESP body TEXT in a class compiled for the test; True
        when it succeeds (the bindings checked in the body itself)"""
        import espc
        import kl0 as K
        Units.n = getattr(Units, 'n', 0) + 1
        name = 'euod_unit%d' % Units.n
        src = 'class %s has\n:go(_) :- %s;\nend.\n' % (name, text)
        ts, failed = espc.compile_text(src, 'user')
        self.assertFalse(failed, failed)
        for t in ts:
            self.m.lib.add(t)
        self.m.reset()
        return len(K.call_class_method(self.m, 'user##' + name, 'go', [], limit=1)) > 0

    def test_set_put_contents_in(self):
        self.assertTrue(self.run_goal(
            ':create(#set, S), :add(S, z), :put_contents(S, [a, b, a]), '
            ':get_contents(S, [a, b]), :in(S, b), \\+ :in(S, z)'))

    def test_operator_pool_remove_operator_3(self):
        self.assertTrue(self.run_goal(
            ':create(#esp_operator_pool, P), :add_operator(P, (=>), xfx, 700), '
            ':remove_operator(P, (=>), xfx), \\+ :operator(P, (=>), xfx, 700)'))

    def test_hash_put_contents_with_key(self):
        self.assertTrue(self.run_goal(
            ':create(#monogyny_hash_index, H, 12), :put_at(H, old, k0), '
            ':put_contents_with_key(H, [{x, k1}, {y, k2}]), '
            ':get_at(H, x, k1), :get_at(H, y, k2), \\+ :get_at(H, _, k0)'))

    def test_as_message_create(self):
        self.assertTrue(self.run_goal(
            ':create(#message, M), :set_sender(M, s), :get_sender(M, s)'))

    def test_standard_window_markers(self):
        self.assertTrue(self.run_goal(
            ':create(#standard_window, [size(100,60), position(0,0)], W), '
            ':create_marker(W, Mk), :set_marker_type(W, Mk, reverse), '
            ':set_marker_type(W, Mk, box), \\+ :set_marker_type(W, Mk, circle)'))

    def test_messenger_show(self):
        self.assertTrue(self.run_goal(
            ':show(#messenger, " saved "), :show(#messenger, " Generated ")'))

    def test_espc_meta_key_and_newline(self):
        import espc
        self.assertEqual(espc.key_constant('meta', ('str', '<')), ('int', 0x8300 + ord('<')))
        self.assertEqual(espc.key_constant('keypad', ('str', '1')), ('int', 0x8200 + ord('1')))
        self.assertEqual(espc.jis_code('\n'), 10)

    def test_reader_quoted_class_head(self):
        import esp_reader as R
        segs = R.class_segments("class 'pred_parser' has\n:a(_);\nend.\n")
        self.assertEqual([s[:2] for s in segs], [('class', 'pred_parser')])

    def test_putt_postfix(self):
        import kl0 as K
        import simpos_files as SF
        t = K.Vec([K.Atom(';'), K.Vec([K.Atom(':-'), K.Atom('a'), K.Atom('b')])])
        self.assertEqual(SF.unparse(K, t), 'a:-b;')


if __name__ == '__main__':
    unittest.main()
