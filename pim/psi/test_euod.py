"""EUODHILOS, a general reasoning system for a variety of logics (IFS
No.28, solver-prover/simpos/euod.tar.Z, IIAS/ICOT) on kl0 with the
SIMPOS stand-ins: psi/euod.py, docs/apps_plan.md §4, psi/readme/euod.md.

Since 2026-12-28 a manual is held, TR-886 "A Beginner's Guide to EUODHILOS"
(1994): the routes guide and mylogic run its worked sessions, types the one of
TR-748 section 4 (1992), tools the calculator, the formula editor and the
soft keyboard.  The older route follows T. Minami's 1989 slides
(89jSLD11.pdf p103-p109, PRINTED): the system menu, EUODHILOS, the LOGIC
menu (RECONSTRUCTED: the top-level class is lost), ** new ** and the
name `pred`, the function menu, SYNTAX, the p105 syntax typed, save,
make (the held generator writes the parser, unparser and fb classes; the
held Librarian copy catalogues them: " Generated "), test with the p105
string (`formula, formula1, formula2 ... success.`), INFERENCE_RULE, its
name menu, ** new **: the INFERENCE_RULE:pred window with the held icon
font; the rule named `>E` with premises A and A>B and conclusion B (p105's
⊃E, ⊃ typed `>` as the p105 syntax has it), saved (the theory file
inference_rule); SHEET_OF_THOUGHT, its PROOF menu, ** new **: the sheet
sheet_1; two assumptions written, [A] and [A>B] (numbered 1 and 2); the
p107 forward derivation: both marked with the right button (from-click),
RETURN, the rule menu (INFERENCE_RULE >E, REWRITING_RULE, DERIVED_RULE,
COMMAND), >E chosen: B drawn under them with (>E{1,2}) (p107 prints
that instance).  The end: every process waits for input.

The route p107 (2026-12-27) runs the rest of p107: the backward
derivation (A&B, &I), the interpolated one from either side (&I found by
the held rule search), and the two proof fragments joined at B and
separated there.  Its proofs are read from the program's own objects
(euod.sheet_trees), not from the screen.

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
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

LIMIT = 300      # s for a route (about 20 s alone, 2026-12-27; five times that on a busy machine)
START = {}         # {route: when its group started}: a limit per group
# four at a time (integration round 5, 2026-12-29: fifteen routes side by side
# would not finish in LIMIT on a busy machine): a route starts with its group
GROUPS = (('start', 'p107', 'guide', 'mylogic'), ('types', 'tools', 'print', 'intu_type'),
          ('hoare', 'hoare_printed', 'dynamic', 'keyboard'), ('calculator',))
_RUN = {}
_CHILD = {}


def have_archive():
    try:
        import euod
        euod.archive()
        return True
    except Exception:
        return False


def session(route='start'):
    """(stop, report) of the session, run once in a child process killed
    after LIMIT s (psi/test_papyrus.py's form); a route is started with its
    group (GROUPS)"""
    group = next((g for g in GROUPS if route in g), (route,))
    for r in group:
        if r not in _CHILD:
            START[r] = time.monotonic()
            _CHILD[r] = subprocess.Popen([sys.executable, '-I', os.path.join(HERE, 'euod.py'), 'run',
                                          '--route', r, '--report'], stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, text=True)
    if route not in _RUN:
        try:
            text = _CHILD[route].communicate(timeout=max(1, START[route] + LIMIT - time.monotonic()))[0]
        except subprocess.TimeoutExpired:
            _CHILD[route].kill()
            _CHILD[route].communicate()
            _RUN[route] = ('timeout', {})
            return _RUN[route]
        stop, rep = None, {}
        for line in text.splitlines():
            if line.startswith('stop: '):
                stop = line[6:]
            elif line.startswith('report: '):
                rep = json.loads(line[8:])
        _RUN[route] = (stop, rep)
    return _RUN[route]


def tearDownModule():
    for p in _CHILD.values():
        if p.poll() is None:
            p.kill()
        p.communicate()


def live():
    import simpos_live as SL
    sess = SL.Session(SL.Screen(None))
    sess.m.reset()
    return sess.m


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'euod', 'new', 'name', 'syntax', 'type_syntax',
                                         'save', 'make', 'test', 'expression', 'all_syntax',
                                         'test_exit', 'inference_rule', 'rule_new', 'rule_name',
                                         'premise1', 'premise2', 'conclusion', 'rule_save',
                                         'sheet', 'sheet_new', 'assume_a', 'assume_ab', 'forward',
                                         'apply_rule'])
        self.assertIn('simpos##process @4c5', rep['where'])     # @4bd before process parent/2 (2026-12-27), @47e before LIA-net; the Syn's @4 until F6 sixteenth (2026-12-26)
        self.assertIn('euodhilos##prf_editor:goal/1 @14', rep['where'])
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
        # 2026-12-26 (the sheet of thought): rule_new 147050 -> 148613, the
        # rule window's panes a font cell high (basic_window.esp
        # font_cell_units, TM-115's font_13 cell unit) where they were 1-2
        # dots; the stages after it new
        # 2026-12-27: forward 162462 -> 163074, the from-click markers lie
        # on [A] and [A>B] (as_markers.esp reshape_marker/7 in the window's
        # units) where they were a few dots at the sheet's top left
        # 2026-12-28 (TR-886): every stage from euod on, the LOGIC and functions
        # menus of its Figures 2 and 5, the window INPUT, the menus' look,
        # margins kept (the icon windows whole), the sheet's name at its foot
        self.assertEqual(rep['dots'], {
            'menu': 124390, 'euod': 119781, 'new': 122746, 'name': 125880, 'syntax': 131606,
            'type_syntax': 140222, 'save': 141347, 'make': 141672, 'test': 130212,
            'expression': 130220, 'all_syntax': 131872, 'test_exit': 144423,
            'inference_rule': 141329, 'rule_new': 150703, 'rule_name': 154380, 'premise1': 154439,
            'premise2': 154612, 'conclusion': 154668, 'rule_save': 150815, 'sheet': 153966,
            'sheet_new': 153294, 'assume_a': 157410, 'assume_ab': 157640, 'forward': 164807,
            'apply_rule': 157960})

    def test_sheet_of_thought(self):
        # OBSERVED 2026-12-26 (docs/simpos/screens/euod_22-25): the dots in
        # the sheet's proof rows (euod.py SHEET_PROOF): [A] numbered 1;
        # [A>B] numbered 2 beside it; forward: the rule menu over the lower
        # rows; apply_rule: B under the premises with (>E{1,2})
        _stop, rep = session()
        self.assertEqual(rep['sheet'], {'sheet_new': 0, 'assume_a': 137, 'assume_ab': 367,
                                        'forward': 1969, 'apply_rule': 617})
        # the program's own proof (forward 1303 before the markers' units)
        self.assertEqual(rep['trees'], {'apply_rule': ['([A]1 [A>B]2) />E{1,2}/ B']})

    def test_theory_files(self):
        # save wrote the syntax, make wrote it again (generate_parser/1
        # saves first, DEF/def.esp:710-715) and the three generated classes
        _stop, rep = session()
        # and the rule >E (RULED: save, " saved ")
        self.assertEqual(rep['theory'], [
            ['inference_rule', 1, '>E'],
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
class P107(unittest.TestCase):
    """the rest of p107 (思考シート上の操作), each figure's right-hand side
    PRINTED there; the numbers and the rule names r1, r2 are the run's"""

    def trees(self):
        stop, rep = session('p107')
        self.assertEqual(stop, STOP)
        return rep['trees']

    def test_backward(self):
        # 後ろ向き(上への)導出: A&B, 規則を指定 (&I) -> A B / A&B
        self.assertEqual(self.trees()['backward'], ['([A]2 [B]3) /&I{2,3}/ A&B'])

    def test_interpolation(self):
        # 補間導出: A, B and A&B, 規則を探索 (&I) -> A B / A&B, the held
        # search asked from the conclusion and from the premises
        t = self.trees()
        self.assertEqual(t['inter_goal'], ['[A&B]4'])
        self.assertEqual(t['inter_back'], ['([A]5 [B]6) /&I{5,6}/ A&B'])
        self.assertEqual(t['inter_premises'], ['[A]7', '[B]8'])
        self.assertEqual(t['interpolated'], ['([A]7 [B]8) /&I{7,8}/ A&B'])

    def test_join_and_separate(self):
        # 証明断片の結合・分離: the two fragments; Bで結合; Bで分離
        t = self.trees()
        self.assertEqual(t['join_right'], ['([A]9 [A>B]10) />E{9,10}/ B',
                                           '(([B]11) /r1{11}/ C [D]12) /r2{11,12}/ E'])
        self.assertEqual(t['joined'],
                         ['((([A]9 [A>B]10) />E{9,10}/ B) /r1{9,10}/ C [D]12) /r2{9,10,12}/ E'])
        self.assertEqual(t['separated'], ['([A]9 [A>B]10) />E{9,10}/ B',
                                          '(([B]13) /r1{13}/ C [D]12) /r2{13,12}/ E'])

    def test_screens(self):
        # OBSERVED 2026-12-27 (docs/simpos/screens/euod_26-35)
        _stop, rep = session('p107')
        want = {
            'make': 143393,
            'rule_r2': 152414,
            'back_menu': 166268,
            'backward': 159716,
            'inter_ask': 163493,
            'inter_back': 159746,
            'inter_ask2': 163201,
            'interpolated': 159719,
            'join_right': 160764,
            'join_marks': 159987,
            'joined': 156616,
            'separate_marks': 159925,
            'separated': 156685,
        }
        self.assertEqual({k: rep['dots'].get(k) for k in want}, want)


WAITS = 'would suspend: no process is ready: <simpos##process> is suspended'


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Guide(unittest.TestCase):
    """TR-886 "A Beginner's Guide to EUODHILOS" (Minami, Sawamura, Ohtani, 1994),
    section 2 and Figures 38-40, 45: the logic `example`, the proof of
    A=>(A=>B)=>(A=>B) and the theorem `contraction`.  PRINTED: the proofs, each
    from the figure named (folio = printed page = PDF page - 2); the held
    program's own objects and its drawn text are compared with them"""

    def rep(self):
        stop, rep = session('guide')
        # ** exit ** of the logic menu: every process has ended (folio 7)
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        return rep

    def test_figures_22_to_31(self):
        t = self.rep()['trees']
        e = '([A=>(A=>B)]1 [A]2) /=>E{1,2}/ A=>B'
        b = '((%s [A]2) /=>E{1,2}/ B)' % ('(' + e + ')')[1:-1]
        self.assertEqual(t['f22'], ['[A=>(A=>B)]1'])
        self.assertEqual(t['f23'], ['[A=>(A=>B)]1', '[A]2'])
        self.assertEqual(t['f26'], [e])
        self.assertEqual(t['f27'], [e, '[A]2'])
        self.assertEqual(t['f28'], [b[1:-1]])
        self.assertEqual(t['f30'], ['%s /=>I{1}/ A=>B' % b])
        self.assertEqual(t['f31'], ['(%s /=>I{1}/ A=>B) /=>I{}/ A=>(A=>B)=>(A=>B)' % b])

    def test_figure_31_drawn(self):
        # folio 22, letter for letter (the bar's length is the program's)
        self.assertEqual(self.rep()['text']['f31'], [
            '          1    2',
            '[A=>(A=>B)]  [A]',
            '------(=>E{1,2})    2',
            '      A=>B        [A]',
            '      -----(=>E{1,2})',
            '             B',
            '           --(=>I{1})',
            '           A=>B',
            '     ---------(=>I{})',
            '     A=>(A=>B)=>(A=>B)'])

    def test_figure_45_test_window(self):
        # folio 31: the prompts, the answer on the prompt's line, the blank
        # lines, `formula, meta_formula ... success.`.  Re-pinned in integration
        # round 5 (2026-12-29): putl/2 writes no newline on an empty window
        # (docs/simpos/putl_order.md), so the first prompt is on the first line,
        # not under a blank one; the region starts a line higher (`>?` the
        # prompt and the cursor)
        self.assertEqual(self.rep()['text']['test_one'], [
            'Input an expression', '>A', '', 'Input its syntax', '>',
            'formula, meta_formula ... success.', '', 'Input an expression', '>A=>B', '',
            'Input its syntax', '>formula', '', 'formula ... success.', '', 'Input an expression', '>?'])

    def test_rules_drawn(self):
        # Figures 15 and 17 (folios 14-15); `?` the bar's end or the dotted
        # line, no letter
        t = self.rep()['text']
        self.assertEqual(t['f15'], ['[A]', ' ?', ' B', '----?', 'A=>B'])
        self.assertEqual(t['f17'], ['', '', 'A A=>B', '------?', '  B'])

    def test_theorem_saved(self):
        # Figure 35 (folio 23): the proof replaced by the theorem, its name over it
        r = self.rep()
        self.assertEqual(r['trees']['f35'], ['[A=>(A=>B)=>(A=>B)]0'])
        self.assertEqual(r['text']['f35'][-2:], ['      contraction', 'A=>(A=>B)=>(A=>B)'])

    def test_logic_copied(self):
        # Figures 39-40 (folio 27): `copy example to>` mylogic, inference_rule
        # taken off, OK: the syntax alone; its parser made when it is activated
        self.assertEqual([[n, v] for n, v, _ in self.rep()['theory']],
                         [['fb.esp', 1], ['unparser.esp', 1], ['parser.esp', 1], ['syntax', 1]])

    def test_screens(self):
        # OBSERVED 2026-12-28 (docs/simpos/screens/euod_guide_*.png)
        want = {
            'euod': 119781, 'name': 125610, 'f8': 145730, 'f10': 149913, 'f11': 145863,
            'f25': 163268, 'f29': 163227, 'f32': 156863, 'f33': 153741, 'close': 154150,
            'theorem': 151217, 'exit': 154147, 'exited': 121429, 'f38': 121969, 'f39': 123737,
            'f40': 129012, 'f40_less': 126138, 'copied': 120294, 'logic_exit': 118174
        }
        self.assertEqual({k: self.rep()['dots'].get(k) for k in want}, want)


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Mylogic(unittest.TestCase):
    """TR-886 section 9 (folios 45-53): forward and backward derivation, the
    discharge, instantiate and delete, in the logic `mylogic`"""

    def rep(self):
        stop, rep = session('mylogic')
        self.assertEqual(stop, WAITS)
        return rep

    def test_figures(self):
        t = self.rep()['trees']
        and_i = '([A]1 [B]2) //\\I{1,2}/ A/\\B'
        self.assertEqual(t['f63'], ['[A]1', '[B]2'])
        self.assertEqual(t['f65'], [and_i])
        # an assumption deleted: the step that used it goes
        self.assertEqual(t['f77'], ['[B]2', '[A/\\B]3'])
        # the assumption marked with the middle button is discharged
        self.assertEqual(t['f67'], ['(([A/\\B]4) //\\E1{4}/ A) /=>I{}/ A/\\B=>A'])
        # not marked: kept, and discharged afterwards
        self.assertEqual(t['f68'], ['(([A/\\B]5) //\\E1{5}/ A) /=>I{5}/ A/\\B=>A'])
        self.assertEqual(t['discharged'], ['(([A/\\B]5) //\\E1{5}/ A) /=>I{}/ A/\\B=>A'])
        # backward
        self.assertEqual(t['f71'], ['([A]7 [B]8) //\\I{7,8}/ A/\\B'])
        # P and Q instantiated
        self.assertEqual(t['f75'], ['([A/\\B]11 [C]12) //\\I{11,12}/ A/\\B/\\C'])

    def test_undischarged_is_starred(self):
        # Figure 68 (folio 48): `*` after a rule whose assumption is not discharged
        t = self.rep()['text']
        self.assertIn('(=>I{5})*', t['f68'][-2])
        self.assertNotIn('*', t['f67'][-2])

    def test_figure_74_input(self):
        self.assertEqual([x.rstrip('?') for x in self.rep()['text']['f74'][2:]],
                         ['substitute for P >A/\\B', '', 'substitute for Q >'])

    def test_expression_edited(self):
        # folio 37: "the input window appears on which the old expression is
        # displayed.  We are supposed to modify the expression": P, one rubout, Q
        r = self.rep()
        self.assertEqual(r['text']['edit'][-1], 'input>P')
        self.assertEqual(r['trees']['edited'], ['[Q]14'])


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Types(unittest.TestCase):
    """TR-748 section 4 (PDF pp.16-22): intuitionistic type theory, f and x the
    terms, and the proof of ~~(p\\/~p); its signs as euod.py SYNTAX_TYPES says"""

    def rep(self):
        stop, rep = session('types')
        self.assertEqual(stop, WAITS)
        return rep

    def test_figure_6_drawn(self):
        # the numbers {1}, {2, 1}, {2}, {2} are the figure's
        self.assertEqual(self.rep()['text']['t6'], [
            '                        1',
            '                    [x:p]',
            '                 2  ------(inl-I{1})',
            '[f:(p\\/(p=>#))=>#]  inl(x):p\\/(p=>#)',
            '-------------------------(=>-E{2,1})',
            '             f*inl(x):#',
            '          -------------(^-I{2})',
            '          ^x.f*inl(x):p=>#',
            '     ---------------------(inr-I{2})',
            '     inr(^x.f*inl(x)):p\\/(p=>#)'])

    def test_proof(self):
        t = self.rep()['trees']
        f = '[f:(p\\/(p=>#))=>#]2'
        t6 = '(((%s ([x:p]1) /inl-I{1}/ inl(x):p\\/(p=>#)) /=>-E{2,1}/ f*inl(x):#) /^-I{2}/ ' \
            '^x.f*inl(x):p=>#) /inr-I{2}/ inr(^x.f*inl(x)):p\\/(p=>#)' % f
        self.assertEqual(t['t6'], [t6])
        self.assertEqual(t['t7'], [t6, f])                                      # Figure 7
        t8 = '(%s %s) /=>-E{2}/ f*inr(^x.f*inl(x)):#' % (t6, f)
        self.assertEqual(t['t8'], [t8])                                         # Figure 8
        # Figure 9.  The held program writes no brackets where => groups to the
        # left (the figure: `(p v (p > F) > F) > F`)
        t9 = '(%s) /^-I{}/ ^f.f*inr(^x.f*inl(x)):p\\/(p=>#)=>#=>#' % t8
        self.assertEqual(t['t9'], [t9])
        # TM-673 Fig. 9 (PDF p.26), its last three lines, each `(def {})`
        d1 = '(%s) /def{}/ ^f.f*inr(^x.f*inl(x)):~(p\\/(p=>#)=>#)' % t9
        d2 = '(%s) /def{}/ ^f.f*inr(^x.f*inl(x)):~(p\\/~p=>#)' % d1
        self.assertEqual(t['def1'], [d1])
        self.assertEqual(t['def2'], [d2])
        self.assertEqual(t['def3'], ['(%s) /def{}/ ^f.f*inr(^x.f*inl(x)):~~(p\\/~p)' % d2])

    def test_rules_drawn(self):
        # Figures 4 and 5
        t = self.rep()['text']
        self.assertEqual([t['lambda_i'][i] for i in (0, 2, 4)], ['   [X:A]', '   F(X):B', '^X.F(X):A=>B'])
        self.assertEqual([t['def'][i] for i in (0, 2)], ['A=>#', ' ~A'])


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Tools(unittest.TestCase):
    def test_calculator(self):
        # the held truth tables: p imp p, p imp q
        stop, rep = session('tools')
        self.assertEqual(stop, WAITS)
        self.assertEqual(rep['text'], {'valid': [' valid'], 'invalid': ['invalid']})

    def test_screens(self):
        # OBSERVED 2026-12-28 (docs/simpos/screens/euod_tools_*.png): the tree of
        # A=>B=>c, the software keyboard, the calculator's icon and window
        _stop, rep = session('tools')
        # its keypad by the characters of the keys (euod.py SUBSTITUTES)
        want = {
            'structure': 143437, 'soft_keyboard': 162943, 'icon': 162980, 'calculator': 168708
        }
        self.assertEqual({k: rep['dots'].get(k) for k in want}, want)


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class IntuType(unittest.TestCase):
    """FGCS'88 demonstration 6A, folio 6A-3 (88jDEMO06a.pdf, PRINTED there):
    intuitionistic type theory, its syntax, rules and constructive proof"""

    def trees(self):
        stop, rep = session('intu_type')
        self.assertEqual(stop, STOP)
        return rep['trees']

    def test_steps(self):
        # each step of the printed proof: the rule's name, the numbers of
        # the assumptions it rests on and the judgement, letter for letter
        import euod
        t = self.trees()
        for stage, (rule, deps, wff) in euod.INTU_TYPE_PROOF.items():
            if stage == 'def3':
                continue
            derived = [x for x in t[stage] if x.startswith('(')]
            self.assertEqual(len(derived), 1, stage)
            self.assertTrue(derived[0].endswith(' /%s{%s}/ %s' % (rule, deps, wff)), (stage, derived))

    def test_last_step(self):
        # FINDING: the page ends in ~(~(P∨~P)); the held (1992) unparser
        # puts no parentheses about a prefix constructor under itself
        # (BUP/bup.esp make_string/7 asks 1 < Pos), so ~~(P∨~P)
        import euod
        rule, deps, wff = euod.INTU_TYPE_PROOF['def3']
        want = wff.replace('~(~(P∨~P))', '~~(P∨~P)')
        self.assertNotEqual(want, wff)
        self.assertTrue(self.trees()['def3'][0].endswith(' /%s{%s}/ %s' % (rule, deps, want)))

    def test_whole(self):
        # the tree's shape and the assumptions' printed numbers: the second
        # [f..], a copy, has the first one's 2
        f = '[f∈(P∨(P⊃⊥))⊃⊥]2'
        t = self.trees()['imp_e2'][0]
        self.assertTrue(t.startswith('((((%s ([x∈P]1) /inlI{1}/ ' % f), t)
        self.assertIn(' %s) /⊃E{2}/ ' % f, t)
        self.assertEqual((t.count(f), t.count('[')), (2, 3))


STOP = 'would suspend: no process is ready: <simpos##process> is suspended'


def leaves(tree):
    """the leaves of a proof of euod.sheet_trees, left to right: `[` opens
    one where a proof or a premise begins, a box formula's own `[` never"""
    out, i = [], 0
    while i < len(tree):
        if tree[i] == '[' and (i == 0 or tree[i - 1] in '( ' and '/ ' != tree[i - 2:i]):
            j, n = i, 0
            while True:
                n += (tree[j] == '[') - (tree[j] == ']')
                if not n:
                    break
                j += 1
            k = j + 1
            while k < len(tree) and tree[k].isdigit():
                k += 1
            out.append((tree[i + 1:j], tree[j + 1:k]))
            i = k
        i += 1
    return out


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class Demo6A(unittest.TestCase):
    """FGCS'88 demonstration 6A (88jDEMO06a.pdf, folios 6A-3 and 6A-4): the
    input tools, Hoare logic and dynamic logic, against the transcription
    psi/fgcs88_demo6a.py"""

    def report(self, route):
        stop, rep = session(route)
        self.assertEqual(stop, STOP)
        return rep

    def steps(self, route, proof):
        t = self.report(route)['trees']
        for stage, (rule, wff) in proof.items():
            wff = wff.replace('~(~y=x)', '~~y=x')       # FINDING, as IntuType.test_last_step
            got = [x for x in t[stage] if x.startswith('(')]
            whole = [x.rsplit('/ ', 1) for x in got]
            self.assertTrue(any(c == wff or route == 'dynamic' and c.startswith(wff) for _, c in whole),
                            (stage, got))
            if rule:
                self.assertTrue(any(h.endswith(' /%s{}' % rule) for h, _ in whole), (stage, got))
        return t

    def test_hoare(self):
        # 6A-4: the proof that the factorial program is partially correct,
        # nine steps from seven axioms' instances
        import fgcs88_demo6a as D
        t = self.steps('hoare', D.HOARE_PROOF)
        self.assertEqual(len(t['hoare_proof']), 1)
        self.assertEqual(leaves(t['hoare_proof'][0]), [(w, '0') for w in D.HOARE_LEAVES])

    def test_hoare_layout(self):
        # every judgement is on the sheet, and where the page has it: the
        # distances from the first leaf in the page's proportion (0.98 of
        # the enlarged image's dots), a line's step 28 dots
        import fgcs88_demo6a as D
        at = self.report('hoare')['screen']
        self.assertTrue(all(at.values()), at)
        for k, x in D.HOARE_X.items():
            # the first leaf at x 32 (30 before integration round 5, 2026-12-29:
            # the window's margins are kept, keep_margins, TR-886 Figure 8)
            self.assertAlmostEqual((at[k][0] - 32) / x, 0.98, delta=0.03, msg=k)
        self.assertEqual([at[k][1] for k in ('arith', 'conseq_y', 'comp_body', 'repeti', 'dn', 'comp_all',
                                             'hoare_proof')], [686 + 28 * i for i in range(7)])
        # 703 before integration round 5 (2026-12-29): the TR-886 top level puts
        # the sheet's name at its foot, so its rows are 17 dots higher

    def test_hoare_schema(self):
        # FINDING: the assignment axiom as the page prints it, P(T){X:=T}P(X),
        # is refused by the held version (the leaf stays an assumption, 2);
        # written P(T/X){X:=T}P(X) it is taken (0)
        leaf = '[z*(y+1)=(y+1)!{y:=y+1}z*y=y!]'
        self.assertIn(leaf + '2', self.report('hoare_printed')['trees']['h2t'])
        self.assertIn(leaf + '0', self.report('hoare')['trees']['h2t'])

    def test_dynamic(self):
        # 6A-4: the right half's five steps, to the window's edge
        import fgcs88_demo6a as D
        t = self.steps('dynamic', D.DYNAMIC_PROOF)
        self.assertEqual(len(t['dynamic_proof']), 1)
        self.assertEqual(leaves(t['dynamic_proof'][0]),
                         [(D.DYNAMIC_LEAF, '0')] + [(D.DYNAMIC_AXIOMS[i], '0') for i in (10, 11, 12, 13)])
        self.assertTrue(all(self.report('dynamic')['screen'].values()))

    def test_calculator(self):
        # 6A-3, logic_desk_calculator: ~~(p∨~p). keyed in is `valid`
        # (PRINTED); ~(p∨~p). is `invalid` (OURS)
        self.assertEqual(self.report('calculator')['screen'],
                         {'calc_printed': [True, ['valid']], 'calc_ours': [True, ['invalid']]})

    def test_keyboard(self):
        # 6A-3, SOFT_KEYBOARD: the ten-key pad's titles where the page has them
        pad = [('⊃', '∃', '∀', '-'), ('∧', '∨', '⊥', ','), ('λ', '□', '◇')]
        want = {c: [x, y] for y, row in enumerate(pad) for x, c in enumerate(row)}
        want.update({'∈': [0, 3], '.': [2, 3]})
        self.assertEqual(self.report('keyboard')['screen'], want)

    def test_tree(self):
        # 6A-3, wff_editor's tree: each label over its letters in the text
        # below; the last P lies past our window's edge
        got = self.report('intu_type')['screen']
        text = 'λf.f@inr((λx.f@inl(x)))∈~~(P∨~P)'
        place = {'0 ∈': 23, '1 λ': 0, '1 ~': 24, '2 f': 1, '2 @': 4, '2 ~': 25, '3 f': 3, '3 inr': 5, '3 ∨': 28,
                 '4 λ': 10, '4 P': 27, '4 ~': 29, '5 x': 11, '5 @': 14, '6 f': 13, '6 inl': 15}
        for k, i in place.items():
            self.assertTrue(text[i:].startswith(k[2:]), k)
        self.assertEqual(got, dict(place, **{'text': True, '5 P': None}))


@unittest.skipUnless(have_archive(), 'the EUODHILOS archive is not on disk')
class HeldKeyTable(unittest.TestCase):
    """The held key-code table against psi/espc.py's (TM-388 App. E,
    PRINTED, adopted 2026-12-30): EUODHILOS DEF/def.esp's code_man
    (v1 86.9.1) holds jacmcm(Key, Code, Control, Meta, ControlMeta), 145
    rows (:2036-2188 in euod.text/1's numbering).  For a character row the
    last three columns are its control#, meta# and control_meta# codes; for
    a pf#, keypad# or key# row the second column is the macro's own code and
    the fourth the key's meta code.  Every column the row gives must be
    espc's value: a HELD witness for this release, beside the print.

    Injections, OBSERVED 2026-12-30 (tools/injections/keys.json): see
    psi/test_espc.py KeyCodes; each of keys_enter_ours, keys_pf_base_ours,
    keys_meta_add, keys_ctlmeta_bit also fails test_jacmcm here."""

    def test_jacmcm(self):
        import re
        import euod
        import espc
        rows = re.findall(r'^jacmcm\((#""""|\w*#"[^"]*"|[^,]+),([^,]+),([^,]+),([^,]+),([^,)]+)\);',
                          euod.text('DEF/def.esp'), re.M)
        self.assertEqual(len(rows), 145)

        def macro(fam, b):
            v = espc.key_constant(fam, b)
            return v[1] if v else None

        def num(x):
            return None if x == '-' else int(x[4:-1], 16)
        bad, n = [], 0
        for key, a, c, m, cm in rows:
            want = []
            if key.startswith('#"'):
                ch = '"' if key == '#""""' else key[2:-1]
                b = ('str', ch)
                want = [('control', c), ('meta', m), ('control_meta', cm)]
            elif re.match(r'(pf|keypad|key)#', key):
                fam, name = key.split('#', 1)
                b = ('num', name) if fam == 'pf' else ('str', name[1:-1]) if fam == 'keypad' else ('atom', name)
                want = [(fam, a)] + ([('meta', m)] if fam == 'key' else [])
            for fam, col in want:
                if num(col) is not None:
                    n += 1
                    if macro(fam, b) != num(col):
                        bad.append((key, fam, col, macro(fam, b)))
        self.assertEqual(bad, [])
        self.assertGreater(n, 250)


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
        # FGCS'88 6A (2026-12-27): 10 -> 0, all ten in CALC/calc.esp
        # (lc_with_key_operation, lc_with_parser): its symbols, a user's
        # own codes 0x01xx, are read (esplex.jis_decode PUA_USER)
        import euod
        ts, rep = euod.compile_package()
        self.assertEqual((len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
                          rep['replaced']), (162, 1, 0, 0, ['euodhilos##kk_gc']))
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
        self.assertEqual(espc.key_constant('meta', ('str', '<')), ('int', 0x80 | ord('<')))
        self.assertEqual(espc.key_constant('keypad', ('str', '1')), ('int', 0xB1))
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
