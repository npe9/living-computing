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

ROUTES = ('start', 'p107', 'print', 'intu_type', 'hoare', 'hoare_printed', 'dynamic', 'keyboard', 'calculator')
LIMIT = 300      # s for a route (about 20 s alone, 2026-12-27; five times that on a busy machine)
START = []         # when the routes started: one limit for all, so a hang in each costs LIMIT once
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
    after LIMIT s (psi/test_papyrus.py's form); the first call starts the
    routes, side by side"""
    if not _CHILD:
        START.append(time.monotonic())
        for r in ROUTES:
            _CHILD[r] = subprocess.Popen([sys.executable, '-I', os.path.join(HERE, 'euod.py'), 'run',
                                          '--route', r, '--report'], stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, text=True)
    if route not in _RUN:
        try:
            text = _CHILD[route].communicate(timeout=max(1, START[0] + LIMIT - time.monotonic()))[0]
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
        # the sheet's editor process waits on its port set.  Until the merge
        # with F6's kernel suspend (2026-12-27) the first frame was the Syn
        # 'simpos##process:suspend/2 + dispatcher @4', as test_papyrus's
        self.assertEqual(rep['where'][0].split(' @')[0], 'simpos##process')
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
        self.assertEqual(rep['dots'], {'menu': 124390, 'euod': 118688, 'new': 121138,
                                       'name': 124084, 'syntax': 129810, 'type_syntax': 138426,
                                       'save': 139551, 'make': 139876, 'test': 128416,
                                       'expression': 128424, 'all_syntax': 130076,
                                       'test_exit': 142627, 'inference_rule': 139377,
                                       'rule_new': 148613, 'rule_name': 152290,
                                       'premise1': 152349, 'premise2': 152522,
                                       'conclusion': 152578, 'rule_save': 148725,
                                       'sheet': 152002, 'sheet_new': 151472, 'assume_a': 155589,
                                       'assume_ab': 155818, 'forward': 163074,
                                       'apply_rule': 156138})

    def test_sheet_of_thought(self):
        # OBSERVED 2026-12-26 (docs/simpos/screens/euod_22-25): the dots in
        # the sheet's proof rows (euod.py SHEET_PROOF): [A] numbered 1;
        # [A>B] numbered 2 beside it; forward: the rule menu over the lower
        # rows; apply_rule: B under the premises with (>E{1,2})
        _stop, rep = session()
        self.assertEqual(rep['sheet'], {'sheet_new': 44, 'assume_a': 181, 'assume_ab': 411,
                                        'forward': 1923, 'apply_rule': 661})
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
            'make': 141597,
            'rule_r2': 150324,
            'back_menu': 164309,
            'backward': 157893,
            'inter_ask': 161588,
            'inter_back': 157923,
            'inter_ask2': 161394,
            'interpolated': 157893,
            'join_right': 158942,
            'join_marks': 158185,
            'joined': 154809,
            'separate_marks': 158118,
            'separated': 154877,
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
            self.assertAlmostEqual((at[k][0] - 30) / x, 0.98, delta=0.03, msg=k)
        self.assertEqual([at[k][1] for k in ('arith', 'conseq_y', 'comp_body', 'repeti', 'dn', 'comp_all',
                                             'hoare_proof')], [703 + 28 * i for i in range(7)])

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
