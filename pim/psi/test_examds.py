#!/usr/bin/env python3
"""examds (IFS No.67, "DILEX2", ICOT 1992) on PIMOS and SIMPOS together
(psi/examds.py, psi/readme/examds.md).

The tapes, examds_tapes/: packet.json and simulator.json, `examds.py live SNAP
--session NAME --record`; learn.json, `examds.py learn SNAP --record` and
`learn-pes`.  Opt-in: EXAMDS_SNAP=SNAP the learning live (16 s), EXAMDS_FULL=1
both sessions replayed whole (use pypy3).

Injections, OBSERVED 2026-12-27 in a private copy, each alone, the failed
tests of all classes but Replay (which needs minutes) unless said:
  nul_end        esplex: NUL after `end.` not layout -> test_nul_after_end, test_esp_compiled
  quoted_cut     esplex: `! not read as the cut -> test_quoted_cut, test_esp_compiled
  symbol_run     esplex: `-:` before `)` split -> test_colon_operator_atoms
  quoted_goal    espc: goals not unquoted -> test_quoted_goal, test_quoted_cut,
                 test_when_with_a_body, test_esp_compiled
  when_body      espc: the `when` goal dropped -> test_when_with_a_body
  opaque         espc: an unmodelled argument refused -> test_esp_compiled
  opaque_seen    espc: a body may read one -> test_opaque_argument_looked_into
  class_id       kl0: the name without its package -> test_class_id
  exponent       esp_reader: no E exponent -> test_exponent_float
  ntoint         kl0: an integer fails -> test_integer_to_integer
  list_kept      list_index: only the list frozen, not the mark
                 (the bug met) -> test_list_kept_by_an_index
  hash_empty     hash_index empty/1 always true -> test_hash_index
  five_fields    as_menu: four fields answered -> test_menu_items
  column         as_menu: no empty columns before -> test_menu_items
  item_attr      as_menu: item_type not changed -> test_menu_items
  dashes         as_graphics: no gap -> test_dotted_line
  leaves         as_graphics: the left edge not seen -> test_line_leaving_the_pane
  lift_once      coordinator: never uncovered -> test_switches
  hide_active    basic_window: hidden not noted -> test_switches
  region         region() downwards only -> test_against_a_plain_fill, test_switches
  sheet_order    standard_choice_window: added after -> test_items_added
  sheet_title    its title not kept -> test_items_added
  kl1_name       examds: diag_control not renamed -> test_kl1_served
  mdl_banner     examds: the data served with its banner -> test_live (EXAMDS_SNAP)
  slot_names     examds: the two attributes not renamed -> test_esp_compiled
"""
import hashlib
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import espc  # noqa: E402
import esp_reader  # noqa: E402
import examds as E  # noqa: E402
import examds_simpos  # noqa: E402
import kl0 as K  # noqa: E402
import mendels as M  # noqa: E402


def run(text, *calls):
    """TEXT compiled into `user`; each call (selector, term text or value,
    ...) of its class t with one more output; -> the outputs' reprs"""
    ts, failed = espc.compile_text(text, 'user')
    assert failed == {}, failed
    assert [t.refusals for t in ts if t.refusals] == [], [t.refusals for t in ts]
    m = K.Machine(espc.library(ts))
    out = []
    for sel, *args in calls:
        sols = K.call_class_method(m, 'user##t', sel, list(args) + [K.Var()])
        out.append(repr(sols[0][-1]) if sols else None)
    return out


class Constructs(unittest.TestCase):
    """the constructs of examds's sources that espc.py, esplex.py, kl0.py and
    esp_reader.py did not take"""

    def test_nul_after_end(self):
        # main/exit_check.esp: NUL padding right after the last `end.`
        defs, nerr = espc.parse_text('class t has\n:a(C, 1);\nend.\0\0\0', 't.esp')
        self.assertEqual((len(defs), nerr), (1, 0))

    def test_quoted_cut(self):
        # diag2/know_win.esp:89 `` `! `` is the cut
        self.assertEqual(run('class t has\n:a(C, X) :- p(X),`!;\nlocal\np(1);\np(2);\nend.',
                             ('a',)), ['1'])
        ts, _f = espc.compile_text('class t has\n:a(C, X) :- p(X),`!;\nlocal\np(1);\np(2);\nend.', 'user')
        self.assertEqual(len(K.call_class_method(K.Machine(espc.library(ts)), 'user##t', 'a', [K.Var()])), 1)

    def test_quoted_goal(self):
        # wb_lib/Univ.esp's expansion ``(:univ(#univ, X, Y))
        self.assertEqual(run('class t has\n:a(C, X) :- ``(:b(C, X));\n:b(C, 7);\nend.', ('a',)), ['7'])

    def test_colon_operator_atoms(self):
        # load_data.esp:207-209 `:add_operator(Op,(-:),xfx,1100)`
        self.assertEqual(run('class t has\n:a(C, X) :- X = {(-:),(-::),(-:::)};\nend.', ('a',)), ['{-:,-::,-:::}'])

    def test_when_with_a_body(self):
        # Univ.esp univ_macro: P => E when G :- Body, its arguments holding
        # variables of the clause
        T = '''macro_bank mb has
twice(X, Y) => (Y == Y) when G :- g(X, Y, G);
local
g(X, Y, G) :- G = ``(:two(#user##t, X, Y));
end.
class t with_macro mb has
:two(C, X, {X, X});
:a(C, Y) :- X = 3, twice(X, Y);
end.'''
        self.assertEqual(run(T, ('a',)), ['{3,3}'])

    def test_opaque_argument_looked_into(self):
        # an argument the evaluator does not model is carried, never read:
        # a rule that looks into it refuses the predicate
        T = '''macro_bank mb has
twice(X) => R :- g(X, R);
local
g(f(A), R) :- R = A;
end.
class t with_macro mb has
:a(C, X, Y) :- Y = twice(X);
end.'''
        ts, failed = espc.compile_text(T, 'user')
        self.assertEqual(failed, {})
        self.assertEqual([r[0][:2] for t in ts for r in t.refusals], [('a', 3)])

    def test_class_id(self):
        # wb_lib/astret.esp:10 `:class_id(Class, Class_id)`
        self.assertEqual(run('class t has\n:a(C, X) :- :class_id(C, X);\nend.', ('a',)), ['user##t'])

    def test_integer_to_integer(self):
        # blt 6d (NtoINT) on an integer count (diag2/know_win.esp draw_bar/5)
        self.assertEqual(run('class t has\n:a(C, {X, Y}) :- floating_point_to_integer(8, X), '
                             'floating_point_to_integer(8.75, Y);\nend.', ('a',)), ['{8,8}'])

    def test_exponent_float(self):
        # mdl_data/packet.mdl `parts([..],5.833333E+1).`
        for text, v in (('5.833333E+1', 58.33333), ('8.333333E+0', 8.333333), ('2.5E-1', 0.25)):
            (t,) = esp_reader.read_terms(K, text + '.')
            self.assertAlmostEqual(t.value() if callable(getattr(t, 'value', None)) else float(repr(t)), v, 4)


class Standins(unittest.TestCase):
    """the changes to the shared stand-ins"""
    T = '''class t has
:list(C, {X, N, Ks}) :- :create(#simpos##list_index, I),
        :add_at(I, [p, q], k), :add_at(I, 3, [m]),
        :get_at(I, X, k), :get_at(I, N, [m]), :get_keys(I, Ks);
:lasting(C, X) :- :create(#simpos##list_index, I),
        ( freeze([p, q], F), :add_at(I, F, k), fail ; :get_at(I, X, k) );
:tap(C, {E, X, N}) :- :create(#simpos##hash_index, I, 1000), empty(I, E),
        :add_at(I, a, 5), :add_at(I, b, 1005), :stick_tap(I, _), :get_at(I, X, 1005), empty(I, N);
:menu(C, {A, B, Is}) :-
        :create(#simpos##standard_menu, [items_list([[{"a", common, x, _}], [{"b", common, y, _, on}]])], M),
        :retrieve_item(M, x, A), :retrieve_item(M, y, B),
        :clear_items(M), :add_item(M, {"q", common, q, _}, 1, 0), :add_item(M, {"p", common, p, _}, 1, 0),
        :retrieve_all_items(M, Is);
:attrs(C, I) :- :create(#simpos##standard_menu, [items_list([{"a", common, x, _}])], M),
        :change_item(M, x, [{item_type, no_select}, {item_status, on}]), :retrieve_item(M, x, I);
:line(C, W, X1, Y1, X2, Y2, N, S) :-
        :create(#simpos##standard_window, [size(300, 200), position(100, 100)], W),
        :activate(W), :draw_line(W, X1, Y1, X2, Y2, N, S, set);
:drawn(C, A) :-
        :create(#simpos##standard_window, [size(300, 200), position(100, 100)], W),
        :create(#simpos##standard_window, [size(90, 90), position(150, 150)], V),
        :activate(W), :activate(V),
        :draw_rectangle(W, 10, 10, 200, 120, 2, solid, set), :draw_line(W, 10, 60, 100, 100, 1, solid, set),
        :paint(W, 20, 20, rough_dotted, set), :paint(W, 150, 110, light_paint, set),
        :hide(V), :get_activity(V, A);
local
empty(I, yes) :- :empty(I), !;
empty(_, no);
end.'''

    @classmethod
    def setUpClass(cls):
        ts, failed = espc.compile_text(cls.T, 'user')
        assert failed == {}, failed
        assert [t.refusals for t in ts if t.refusals] == [], [t.refusals for t in ts]
        cls.lib = espc.library(espc.standins() + ts)

    def ask(self, sel, m=None):
        sols = K.call_class_method(m or K.Machine(self.lib), 'user##t', sel, [K.Var()])
        return [s[-1] for s in sols]

    def test_list_kept_by_an_index(self):
        # load_data.esp keeps lists in a list_index: F6-22, frozen in the
        # element, given back as the list
        self.assertEqual(repr(self.ask('list')), '[{[p,q],3,[k,[m]]}]')
        # kept when the add is backtracked over
        self.assertEqual(repr(self.ask('lasting')), '[[p,q]]')

    def test_hash_index(self):
        # stick_tap/2 and empty/1; keys N apart in an index of N are not in
        # one bucket (edit_window's 200 x 200 grid)
        self.assertEqual(repr(self.ask('tap')), '[{yes,b,no}]')

    def test_menu_items(self):
        # retrieve_item/3 of a four-field item answers five, its status;
        # add_item/4 in the column asked for
        (r,) = self.ask('menu')
        a, b, its = (K.deref(x) for x in r.args)
        self.assertEqual([len(x.args) for x in (a, b)], [5, 5])
        self.assertEqual(repr(K.deref(b.args[4])), 'on')
        cols = [[K.deref(i.args[0]).text for i in E.items(c)] for c in E.items(its)]
        self.assertEqual(cols, [[], ['p', 'q']])
        # change_item/3 by attributes (simulator2/k_sim_mnu0.esp)
        (i,) = self.ask('attrs')
        self.assertEqual([repr(K.deref(x)) for x in (i.args[1], i.args[2], i.args[4])], ['no_select', 'x', 'on'])

    def dots(self, *line):
        """the dots the line adds to the empty window, in its inside"""
        import windev
        rows = []
        for ends in ([0, 0, 0, 0, 1, K.Atom('solid')], line):
            m = K.Machine(self.lib)
            (sol,) = K.call_class_method(m, 'user##t', 'line', [K.Var()] + list(ends))
            p = K.deref(m.get_slot(sol[0], 'pane'))
            rows.append([r for r in windev.device(m).frame.rows])
        x0, y0 = (K.deref(m.get_slot(p, s)) for s in ('left', 'top'))
        return sorted((x - x0, y - y0) for y in range(1024) for x in range(1280)
                      if (rows[0][y] ^ rows[1][y]) >> (1279 - x) & 1 and (x, y) != (x0, y0))

    def test_dotted_line(self):
        # Width dots on, Width off (editor2/pwin.esp draw_l/7)
        self.assertEqual(self.dots(10, 5, 21, 5, 2, K.Atom('dotted')),
                         [(x, y) for x in (10, 11, 14, 15, 18, 19) for y in (4, 5)])  # where the solid line lies (as_graphics.esp bits/9, MENDELS's); y 5, 6 before the merge with it, 2026-12-27

    def test_line_leaving_the_pane(self):
        # a slanted line with an end outside: the dots inside only (pwin.esp
        # 437-470); before, refused
        got = self.dots(-10, 0, 10, 10, 1, K.Atom('solid'))
        self.assertEqual(got[0], (0, 5))
        self.assertEqual(got[-1], (10, 10))
        self.assertEqual(len(got), 11)

    def test_switches(self):
        # examds's machine alone turns them on.  host_flood and lift_once
        # change the work, not one dot; hide_keeps_active only what
        # get_activity/2 says of a hidden window
        import windev
        got = []
        for on in (False, True):
            m = K.Machine(self.lib, max_steps=50_000_000)
            examds_simpos.install(m)
            for c, slot in E.SWITCHES if on else ():
                m.set_slot(K.ClassRef('simpos##' + c), slot, K.Atom('on'))
            self.assertEqual(self.ask('drawn', m), [1 if on else 0])
            got.append((list(windev.device(m).frame.rows), m.steps))
        self.assertEqual(got[0][0], got[1][0])
        self.assertGreater(got[0][1], 10 * got[1][1])


class Sheet(unittest.TestCase):
    """standard_choice_window filled after it is made (diag_kl1/diag_demo.esp
    set_window_item/4: tpg_result_window)"""

    def machine(self):
        ts, failed = espc.compile_text('''class t has
:a(C, W) :- :create(#simpos##standard_choice_window, [choice_list([]), title("T")], W),
        :add_item(W, {"Obs", string, no_select, obs, 20, "none", _}, 0),
        :add_item(W, {"Mode", choose, trace, [{":", tr}, {":", ntr}], ntr, _}, 0);
:b(C, W, R) :- :clear_items(W), :add_item(W, {"On", choose, on, [{"y", yes}], yes, _}, 0),
        :set_position(W, 5, 6), :get_position(W, X, Y), melt(W!values, V), R = {X, Y, V};
end.''', 'user')
        assert failed == {}, failed
        return K.Machine(espc.library(espc.standins() + ts))

    def test_items_added(self):
        m = self.machine()
        ((w,),) = [s[-1:] for s in K.call_class_method(m, 'user##t', 'a', [K.Var()])]
        labels = [K.deref(i.args[0]).text for i in E.items(m.get_slot(w, 'items'))]
        self.assertEqual(labels, ['Mode', 'Obs'])       # each at 0: the last first
        # a no_select line with a key has a value (voronoi, IFS No.20: set_item_value/3 of its `filename`
        # line), which read/2 leaves out (the packet drive below)
        self.assertEqual(repr(m.get_slot(w, 'values')), "[[trace,ntr],[obs,string#'none']]")
        self.assertEqual((m.get_slot(w, 'rows'), m.get_slot(w, 'title').text), (3, 'T'))
        self.assertEqual(repr(K.call_class_method(m, 'user##t', 'b', [w, K.Var()])[0][-1]), '{5,6,[[on,yes]]}')


class Region(unittest.TestCase):
    def test_against_a_plain_fill(self):
        # examds_simpos.region (host_flood) against a dot by dot fill
        import random
        rnd = random.Random(67)
        for _ in range(60):
            w, h = rnd.randint(1, 40), rnd.randint(1, 14)
            rows = [rnd.getrandbits(w) & rnd.getrandbits(w) if _ % 2 else rnd.getrandbits(w) for _r in range(h)]
            x, y = rnd.randrange(w), rnd.randrange(h)

            def dot(a, b):
                return rows[b] >> (w - 1 - a) & 1
            seen, todo = {(x, y)}, [(x, y)]
            while todo:
                a, b = todo.pop()
                for c, d in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)):
                    if 0 <= c < w and 0 <= d < h and (c, d) not in seen and dot(c, d) == dot(x, y):
                        seen.add((c, d))
                        todo.append((c, d))
            got = [(a, r) for r, spans in examds_simpos.region(rows, w, h, x, y).items()
                   for lo, hi in spans for a in range(lo, hi + 1)]
            self.assertEqual(len(got), len(set(got)))
            self.assertEqual(set(got), seen)


class Halves(unittest.TestCase):
    def test_esp_compiled(self):
        ts, rep = E.compile_esp()
        self.assertEqual((len(ts), rep['failed'], rep['dropped'], rep['refused']), (272, {}, [], []))
        # no attribute shares a name with a private slot of basic_window.esp
        # (examds.SLOT_NAMES)
        slots = {n for t in ts for s in t.class_slots + t.instance_slots
                 for n in re.findall(r'^<attribute (\S+)', repr(s))}
        self.assertFalse(slots & {'buffer', 'number'})
        self.assertTrue({'examds_buffer', 'examds_number'} <= slots)

    def test_labels(self):
        class M:
            models = {}
        m = M()
        examds_simpos.install(m)
        self.assertEqual(set(m.models), set(examds_simpos.LABELS))

    def test_kl1_served(self):
        # comp0.com's 38 names, each found in the archive
        self.assertEqual(len(E.serve_kl1()), 38)


class Learning(unittest.TestCase):
    """the learning module (KL1 alone), examds_tapes/learn.json: what
    `examds.py learn SNAP` answered"""

    def test_pinned(self):
        with open(os.path.join(HERE, 'examds_tapes', 'learn.json')) as f:
            r = json.load(f)
        self.assertEqual((r['succeeded'], r['errors']), (23, 0))
        # the archive's own results (HELD-SOURCE mdl_DB/mdl_tree3, mdl_tree4)
        files = E.members()
        for n in ('mdl_tree3', 'mdl_tree4'):
            want = files['mdl_DB/' + n].decode('latin-1').rstrip('\0\n')
            self.assertEqual(r['written'][n], hashlib.sha256(want.encode()).hexdigest(), n)
        # ReadMe.doc's command on four PEs: obs_DB.dat's 800 observations
        self.assertIn('Trace =[init_tree([800,100,', r['readme_4_pes']['answer'])
        # m_dmain5_g.kl1:33-41, the printed answer: the attributes, the 32
        # observations, init_tree([32,16,..]); the two sums, printed
        # 1.320849E+2 and 7.175531E+1, differ in the seventh digit
        src = files['mdl_demo/m_dmain5_g.kl1'].decode('latin-1')
        for want in ('A = [type([a,b,c,d,e,f,g,h],8),age([new,old],2)]', 'To = 32'):
            self.assertIn('%' + want, src)
            self.assertIn(want.replace(' = ', ' =').replace('To =', 'To = '), r['answer'])
        self.assertIn('init_tree([32,16,', src)
        self.assertIn('init_tree([32,16,', r['answer'])
        self.assertIn('%TT = [1.320849E+2,7.175531E+1]', src)
        self.assertIn('Tot =[1.320850E+2,7.175532E+1]', r['answer'])

    @unittest.skipUnless(os.environ.get('EXAMDS_SNAP'), 'EXAMDS_SNAP=export_image.py\'s directory of PROMPT.pkl: 16 s')
    def test_live(self):
        r = E.learn(os.environ['EXAMDS_SNAP'], E.LEARN_GOALS)
        self.assertEqual((r['succeeded'], r['errors']), (23, 0))
        self.assertEqual(E.learned(r), [('mdl_tree3', True), ('mdl_tree4', True)])


def tape(name):
    with open(os.path.join(HERE, 'examds_tapes', name + '.json')) as f:
        return json.load(f)


class Diagnosis(unittest.TestCase):
    """the diagnosis of the packet switch, both machines: examds_tapes/
    packet.json, recorded by `examds.py live SNAP --record`"""

    def test_recorded_outputs(self):
        # the outputs the switch gave, test by test, are the sequence the
        # authors recorded in the program (editor_kl1/super.esp get_output3,
        # `hyoka`); the part named is the part broken
        plain, learned = E.diagnoses(os.path.join(HERE, 'examds_tapes', 'packet.json'))
        self.assertEqual(plain, (E.recorded_outputs('get_output3'), 'llc(2,0)'))
        # with the learning's result used, one test less.  The authors'
        # recording with experience (get_output4, `keiken`) has not its test
        # at port 1: no oracle for the sequence
        self.assertEqual(learned[1], 'llc(2,0)')
        self.assertEqual(len(learned[0]), 6)
        self.assertEqual(learned[0][:1] + learned[0][2:], E.recorded_outputs('get_output4'))

    def test_session_ends(self):
        t = tape('packet')
        self.assertEqual([w for _n, w in t['result']['given'] if w != 'test_pattern'],
                         [a[2] for a in E.PACKET])
        # the goals the first diagnosis leaves for ever, found by a
        # collection and continued at the listener's prompt
        self.assertEqual(t['result']['continued'], 7)
        # kl1_main's last message, io(2, "start"): the supervisor has no
        # clause for it (abnormal, not looked at), and the device is closed
        io = M.strings_io(t)
        self.assertEqual([e for e in io if e[0] == '>'][-1][2:], (2, 'start'))
        self.assertEqual(io[-1][0], 'close')


class Simulator(unittest.TestCase):
    """シミュレーター of the main menu, both machines: examds_tapes/simulator.json"""

    def test_output(self):
        # [dsp,cps,pn(30)] in at port 0, no part broken: the CCP of telephone
        # 30 answers with its name and its state (HELD-SOURCE sj_xpksw.kl1
        # ccp_function/5 `dsp(cps)`, ncp_to_pt/3); then the listener's answer
        t = tape('simulator')
        out = [e for e in M.strings_io(t) if e[0] == '>' and e[2] == 306]
        self.assertEqual([e[3] for e in out], ['[val(packet,ptN_out(0),[ccp(3,0),act],100)]'])
        self.assertEqual([w for _n, w in t['result']['given']], [a[2] for a in E.SIMULATOR])
        self.assertTrue(t['result']['window'].endswith('io(1,"start",normal("exit")),io(2,"start",abnormal)]\n\n[2] '))


class Replay(unittest.TestCase):
    """the PSI side alone, fed a tape's packets: each packet it sends and each
    screen as in the live run"""

    def replayed(self, name, exchanges=None, shots=None):
        _stop, psi, left = E.replay(os.path.join(HERE, 'examds_tapes', name + '.json'),
                                    E.SESSIONS[name], exchanges=exchanges)
        self.assertEqual(left, [])
        self.assertEqual(E.shot_pins(psi)[:shots], tape(name)['result']['shots'][:shots])

    def test_first_screens(self):
        # to the diagnosis menu's first pick (the whole ESP half made)
        self.replayed('packet', 4, 2)

    @unittest.skipUnless(os.environ.get('EXAMDS_FULL'), 'EXAMDS_FULL=1: both sessions whole (pypy3: 6 min)')
    def test_whole_sessions(self):
        for name in ('simulator', 'packet'):
            with self.subTest(name):
                self.replayed(name)


if __name__ == '__main__':
    unittest.main()
