"""GOG, the Go playing game system (sequential version; IFS No.52,
exper-apps/simpos/gog-esp.tar.Z, ICOT 1992-93) on kl0 with the SIMPOS
stand-ins: psi/gog_esp.py, docs/apps_plan.md §4, psi/readme/gog_esp.md.

The route (OPERATION.e 3, 5, 6.1, 6.3, 6.4, HELD): the system menu, CGS,
DEMO, start, black on the centre, white on the upper right star point,
black's pass, [end], [yes]; the setup Menu comes back and every process
waits (until 2026-12-27 a new game started: a cut in a primary was its
own then, kl0.METHOD_CUT, readme "The cut of a primary").  `--route score`: both players
pass; the analysis runs (owner decision 9, F6-12) and the stop is the
putf/3 stand-in's `\\s` of an integer in the judgement display.

Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).

Injections, OBSERVED 2026-12-12 (tools/injections/kl0_f6_eleventh.json,
putf's `~` modifier and `\\N.Md`, the F6 eleventh milestone):
  putf_tilde_not_a_modifier: test_score_route
  putf_nmd_removed: test_score_route
(gog_esp.json's putf_3_missing, putf_s_past_args_refused and
putf_s_width_precision_refused re-run after that change, as documented.)
Injections, OBSERVED 2026-12-10, re-observed 2026-12-12 after F6-12
(tools/injections/gog_esp.json, all 33
caught as documented):
  bit_operators_structures: test_bit_operators, test_route, test_score_route
  when_macro_plain: test_compile, test_route, test_score_route, test_when_macro
  by_macro_not_evaluated: test_by_macro_counter, test_route, test_score_route
  xor_string_elements_not_lowered: test_compile, test_route, test_score_route, test_xor_string_elements
  time_plus_minus: test_route, test_score_route, test_time_plus
  check_class_id_always_0: test_check_class_id
  get_a_code_fails: test_route, test_score_route
  expand_goals_refuses_all: test_route, test_score_route
  add_icon_same_file_fails: test_route, test_score_route
  draw_line_5_missing: test_route, test_score_route
  draw_line_style_0_refused: test_route, test_score_route
  draw_rectangle_5_missing: test_route, test_score_route
  putf_3_missing: test_route, test_score_route
  putf_s_past_args_refused: test_route, test_score_route
  putf_s_width_precision_refused: test_route, test_score_route
  read_with_click_4_missing: test_route, test_score_route
  see_buffer_missing: test_route, test_score_route
  multi_column_menu_read_missing: test_route, test_score_route
  get_inside_units_not_delegated: test_route, test_score_route
  suuji2_font_not_placed: test_route, test_score_route
  clock_wait_never_yields: test_route, test_score_route
  clock_tick_not_put: test_route, test_score_route
  clock_time_not_advanced: test_route, test_score_route
  get_text_window_missing: test_route, test_score_route
  get_cursor_position_missing: test_route, test_score_route
  execute_command_missing: test_route, test_score_route (score since F6-12)
  next_line_adds_no_line: test_route
  control_l_unbound: test_route, test_score_route (score since F6-12)
  terminate_suspended_missing: test_route, test_terminate_release
  release_missing: test_route, test_terminate_release
  backslash_escapes_in_strings: test_backslash_string, test_compile
  fe_code_not_read: test_compile, test_fe_code
  fe_code_not_mapped: test_compile, test_fe_code
(re-run 2026-12-27, gap G1: 33 of 33 caught; the score route in time_plus_minus,
get_a_code_fails, clock_tick_not_put and clock_time_not_advanced is new to the
list, and the same on the tree before, since the route goes on past the putf)
Not proven: the clock's guard on a suspended waiter (readme).
Not proven: mendels_simpos keeping m.loaded_ids (readme).
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import gog_esp  # noqa: E402

LIMIT = 900      # s for a whole session (12 s measured, 2026-12-10; the 2026-12-26 routes 60-150 s; the four fgcs88 ones side by side more)
_RUN, _CHILD = {}, {}
FGCS88 = ('shicho', 'hokaku', 'links', 'values')


def session(route='end'):
    """(stop, report) of the whole session ROUTE, run once in a child
    process killed after LIMIT s (psi/test_fuzclust.py's form)"""
    if route not in _RUN:
        for r in FGCS88 if route in FGCS88 else (route,):       # the four side by side
            if r not in _CHILD:
                _CHILD[r] = subprocess.Popen([sys.executable, '-I', os.path.join(HERE, 'gog_esp.py'), 'run',
                                              '--report', '--route', r], stdout=subprocess.PIPE,
                                             stderr=subprocess.DEVNULL, text=True)
        try:
            text = _CHILD[route].communicate(timeout=LIMIT)[0]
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


def compiled(text):
    import espc
    import kl0 as K
    ts, failed = espc.compile_text(text, 'user')
    assert not failed, failed
    return ts, K.Machine(espc.library(ts))


class Compile(unittest.TestCase):
    def test_compile(self):
        ts, rep = gog_esp.compile_package()
        # cgscmp.com's list (HELD): 230 sources, 227 classes, every item
        # read (2026-12-10: LOGOUT.ESP and MONDAIZU.ESP by the one-backslash
        # string, DISPPBMS.esp by the 0xFE code; 3 dropped before), heap_time
        # compiled twice (the later kept); 17 refused (24 before: the
        # three files' predicates, convert_teban/2 among them, compile)
        self.assertEqual(len(ts), 227)
        self.assertEqual(len(rep['dropped']), 0)
        self.assertEqual((rep['failed'], len(rep['replaced'])), ({}, 1))
        # EUODHILOS (2026-12-10): keypad#"c" a constant (espc,
        # psi/readme/euod.md): constant macro keypad# 1 -> 0 and the locals
        # calling it, calls a refused local 12 -> 7: 11 refused (bytes# 3,
        # divide/3 1, the 7 locals; docs/esp_census.md's gog_esp row).
        # CIL (2026-12-15): espc's divide/3 row (blt 43, psi/readme/cil.md)
        # compiles gakushu_set get_center/8 and the 3 locals calling it:
        # 7 refused (MEASURED against espc.py before that row)
        # Kappa-II (2026-12-26): bytes# a constant (psi/readme/kappa2.md):
        # the 3 constant macros and the locals calling them, 7 -> 0
        self.assertEqual(len(rep['refused']), 0)


# OBSERVED 2026-12-27 (screens gog_esp_24 to _29): GOG 8.1's own values and
# the links it draws in the other line
VALUES = dict(B11=4, B12=5, B19=4, B5=10, C14=4, C19=2, D11=130, D18=120, D9=4, E14=2, E19=10, E6=16, E7=1, F7=1,
              G16=6, G17=2, H14=2, J11=5, J16=2, K12=0, K13=6, L12=114, L14=15, L3=21, P4=19, Q13=19, Q14=19, Q15=25,
              Q5=19, R10=21, R12=19, R13=23, R14=19, R17=10)
DIFFERENT_LINKS = '''A10-D10 A15-C15 A16-C16 D17-D19 D17-F15 F14-G15 F15-F17 K15-K17 L14-M17 O18-O19 P18-P19 R10-T10
                     S16-T16 S4-T4'''.split()


class Fgcs88(unittest.TestCase):
    """FGCS'88 demonstration 18 (88jDEMO18.pdf, folios 18-2 to 18-4, PRINTED
    there): the held analysis mode (ANALYSIS_M.ESP, GOG 8.1) on the printed
    positions of the 1988 one (3.0); psi/readme/gog_esp.md"""

    WAITS = 'would suspend: no process is ready: <simpos##process> is suspended'

    def test_ladder(self):
        # 18-3 (1), RUNS-MATCHES: black O14 against P14 is read 40 moves deep
        # and every printed number is on its point; the page's unnumbered
        # black M18 is move 13, and 23 and 29 lie under 26 and 32
        stop, rep = session('shicho')
        self.assertEqual(stop, self.WAITS)
        line = gog_esp.deepest_read(rep)
        self.assertEqual([n for n, _p, _c in line], list(range(1, 41)))
        self.assertEqual({c for n, _p, c in line if n % 2}, {'black'})
        last = {p: n for n, p, _c in line}
        self.assertEqual({p: n for p, n in last.items() if p != 'M18'}, gog_esp.FGCS88_LADDER)
        self.assertEqual((last['M18'], line[22][1], line[28][1]), (13, 'P19', 'T18'))

    def test_captures(self):
        # 18-3 (2), RUNS-MATCHES: the next move of each of the four captures
        stop, rep = session('hokaku')
        self.assertEqual(stop, self.WAITS)
        got = {t: gog_esp.drawn_reads(rep, str(i))[-1]
               for i, t in enumerate(gog_esp.FGCS88_CAPTURES, 1)}
        self.assertEqual(got, {t: (1, p, 'black') for t, p in gog_esp.FGCS88_CAPTURES.items()})

    def test_links(self):
        # 18-2: 89 links printed, 89 drawn, 85 the same two points, 71 of
        # them in the same line; FINDING: 14 differ in strength (nine
        # links to an edge are full in 8.1 and dashed in 3.0, five between
        # stones the other way round)
        stop, rep = session('links')
        self.assertEqual(stop, self.WAITS)
        got, want = gog_esp.drawn_links(rep), gog_esp.printed_links()
        name = lambda s: sorted('-'.join(sorted(x)) for x in s)
        self.assertEqual((len(want), len(got)), (89, 89))
        self.assertEqual(name(set(want) - set(got)), ['B5-C5', 'C16-F15', 'P13-P16', 'R3-R4'])
        self.assertEqual(name(set(got) - set(want)), ['Q18-T18', 'Q3-S3', 'S1-S3', 'S16-S19'])
        self.assertEqual(name(x for x in want if got.get(x, want[x]) != want[x]), DIFFERENT_LINKS)

    def test_values(self):
        # 18-4: every candidate with its value.  FINDING: 8.1 values the
        # position otherwise than 3.0 (19 of the 30 printed points are
        # candidates too, J11's value alone the same)
        stop, rep = session('values')
        self.assertEqual(stop, self.WAITS)
        got, want = gog_esp.drawn_values(rep), gog_esp.FGCS88_VALUES
        self.assertEqual((len(want), got), (30, VALUES))
        self.assertEqual(sum(p in got for p in want), 19)
        self.assertEqual([p for p in want if got.get(p) == want[p]], ['J11'])


class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        # OPERATION.e 3, 5, 6.1, 6.3, 6.4: DEMO, start, black on the centre,
        # white on the upper right star point, black passes, end, yes.
        # After yes the board is cleared and the setup Menu (start,
        # restart, setup, exit) is back: select(start)'s `fail`
        # (MAIN_O_P.ESP:47) goes back to its `repeat`, the cut of
        # get_items_list/3's first primary having dropped the second.
        # Every process then waits: the main one for a click (the clock's
        # process waits too, `waits`)
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['where'][3:7], ['cgs##display_big @580', 'cgs##display_big @143',
                                             'cgs##demo_taikyoku:select_input/2 @4',
                                             'cgs##main_of_play @60'])
        self.assertEqual(rep['stages'], ['menu', 'cgs', 'demo', 'start', 'move', 'white', 'pass',
                                         'end', 'yes'])
        # OBSERVED 2026-12-10 (docs/simpos/screens/gog_esp_1-9): the
        # system menu, the GOG menu, the demo's board and windows, the
        # clocks and "1st move black", the black stone, the white stone,
        # black's pass, "Really?", the cleared board
        # 2026-12-12 (the font sweep): cgs 121936 -> 121721, the band's
        # 碁世代 in kanji_16 for three boxes, nothing else moved
        # 2026-12-27: the standard board's window, which showed behind the
        # big one from demo on (demo 157998), is not shown any more: it is
        # activated only when `:get_big_d_flag(Obj,no)` (DISPB1.ESP:60-61,
        # "is the normal board shown?"), and DISPBIG.ESP:34's clause, cut,
        # answers yes
        self.assertEqual(rep['dots'], {'menu': 124141, 'cgs': 121721, 'demo': 152669,
                                       'start': 167536, 'move': 168190, 'white': 168375,
                                       'pass': 168863, 'end': 169902, 'yes': 155362})
        # the virtual clock: one tick (1000 ms) per input batch after the
        # clock started (owner decision 1, 2026-12-10)
        self.assertEqual((rep['ticks'], rep['clock']), (5, 5000))
        # the move list (the information window's text buffer, through
        # get_text_window/2 and the editor's C-n / DEL / C-p of init_info)
        # 2026-12-27: output goes in at the cursor (pmacs_window.esp WHERE
        # OUTPUT GOES, OURS), so the second game's first line is above the
        # one empty line init_info leaves, where its C-p put the cursor
        # (DISPB3.ESP:56-59, commented there: make empty lines, delete them
        # but one, move the cursor up one); before, it was below it
        self.assertEqual(rep['info'], '1st move black \n2nd move white \n3rd move black pass \n'
                         '4th move white \n\n')

    def test_score_route(self):
        stop, rep = session('score')
        # OPERATION.e 6.3: both players pass, "the game is over": GOG's
        # life-and-death analysis sorts candidate points, and two `ten`
        # objects reach `>=` (SHIKATSU.ESP:1004-1008, sort_fcd2/5's tie
        # break).  kl0 refused a comparison of two objects (the printed
        # order, TM-388 p.67-68, lists none) until owner decision 9
        # (2026-12-10, "do recommended"): two objects compare by creation
        # order (INFERENCE).  The analysis now goes on to KYOUDO
        # (kyoudo_attribute @823), where integer_to_floating_point/2 is
        # given a number that is already a float (kl0 prints 16.0 as 16;
        # _int refuses a float), until decision F6-12 (F6 tenth milestone,
        # 2026-12-12: blt 6c on a float gives the float, syspsi NtoSFL's
        # float arm).  The analysis then ended and the judgement display's
        # putf/3 stopped in the shared stand-in: `\s` given the integer
        # 180, as READTERM.ESP:53's `\3.3~d` was not read as a directive,
        # until the F6 eleventh milestone (2026-12-12): `~` is a modifier
        # with no effect and `\N.Md` cuts to M and pads to N (kwic's held
        # fncSPutf.esp modifier/1, put_number/6; INFERENCE).  Now GOG
        # displays which player has won, as OPERATION.e 6.3 prints
        # (RUNS-MATCHES the text): the territory, komi and total table and
        # "white 5.5 ahead"; then "5th move black", and the demo waits for
        # a click on the board (RUNS-NO-ORACLE: the text says the game is
        # over)
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        # (the same instructions: offsets moved 2026-12-19 by the LOCelm after
        # each class constant, espc.CLASS_LOC; with it off the old ones hold)
        self.assertEqual(rep['where'][3:7], ['cgs##display_big @580', 'cgs##display_big @143',
                                             'cgs##demo_taikyoku:select_input/2 @4',
                                             'cgs##read_move @3a4'])
        self.assertEqual(rep['stages'], ['menu', 'cgs', 'demo', 'start', 'move', 'white', 'pass',
                                         'pass2'])
        self.assertIn('\n            black   white \nterritory   180.5   180.5\n'
                      'komi                  5.5\n--------------------------\n'
                      'total       180.5   186  \nwhite 5.5 ahead\n5th move black ', rep['info'])
        self.assertEqual(rep['dots'], {'menu': 124141, 'cgs': 121721, 'demo': 152669,
                                       'start': 167536, 'move': 168190, 'white': 168375,
                                       'pass': 168863, 'pass2': 170819})

class Units(unittest.TestCase):
    def test_when_macro(self):
        # TM-388 p.74 (PRINTED): `ve(X,N) => E when vector_element(X,N,E)`;
        # in a body the `when` goal goes before the goal holding the
        # pattern, in a head after the body
        import kl0 as K
        ts, m = compiled("""macro_bank mb has
ve(X, N) => E when vector_element(X, N, E);
end.
class t with_macro mb has
:b(C, V, E) :- E = ve(V, 1);
:h(C, V, ve(V, 2));
end.""")
        v = K.Vec([K.Atom('a'), K.Atom('b'), K.Atom('c')])
        self.assertEqual(repr(K.call_class_method(m, 'user##t', 'b', [v, K.Var()])[0][1]), 'b')
        self.assertEqual(repr(K.call_class_method(m, 'user##t', 'h', [v, K.Var()])[0][1]), 'c')

    def test_by_macro_counter(self):
        # GOG location.macro's form (HELD; TM-388 p.73-74 PRINTED: `Pat =>
        # Exp by Bank :- Body`, the body run at expansion on the bank's
        # slots): loc(init(N)) sets the counter, loc(K) takes K places
        import kl0 as K
        ts, m = compiled("""macro_bank lc has
attribute counter := 0;
loc(Num) => Location by Macro :- !, location(Num, Macro, Location);
local
location(init(Num), Macro, 0) :- !, integer(Num), Macro!counter := Num;
location(Num, Macro, Location) :- integer(Num), !,
    Location = Macro!counter, Macro!counter := Location + Num;
end.
class t with_macro lc has
:a(C, L) :- L = [loc(init(10)), loc(2), loc(3), loc(1)];
end.""")
        self.assertEqual(repr(K.call_class_method(m, 'user##t', 'a', [K.Var()])[0][0]),
                         '[0,10,12,15]')

    def test_bit_operators(self):
        # program-e.tex:7197-7201 (PRINTED): \/ or, xor, << shift_left;
        # GOG LATEN.ESP:302, 370's forms
        import kl0 as K
        ts, m = compiled("""class t has
:a(C, Kd, S, Z) :- Mk = 3 << S, Z = (Kd \\/ Mk) xor Mk;
:k(C, Z) :- Z = (5 \\/ 2) xor (1 << 3);
end.""")
        self.assertEqual(K.call_class_method(m, 'user##t', 'a', [0x1f0, 8, K.Var()])[0][2],
                         0x0f0)
        self.assertEqual(K.call_class_method(m, 'user##t', 'k', [K.Var()])[0][0], 15)

    def test_float_reader(self):
        # the data reader (gett/2; the joseki files): program-e.tex:256-258
        # (PRINTED) D.D and D.D^Exp
        import esp_reader
        import kl0 as K
        (t,) = esp_reader.read_terms(K, '[a, 0.2, 1.5^2, -2.1, 51.2^-1].')
        self.assertEqual(repr(t), '[a,0.2,150,-2.1,5.12]')
        kinds = []
        while isinstance(t, K.Cons):
            kinds.append(type(K.deref(t.args[0])).__name__)
            t = K.deref(t.args[1])
        self.assertEqual(kinds, ['Atom'] + ['Flt'] * 4)

    def test_xor_string_elements(self):
        # the lowered local (OURS loop over string_element, xor/3,
        # set_string_element): the path mark cleared by xoring a string
        # with itself (LATEN.ESP:47)
        import kl0 as K
        ts, m = compiled("""class t has
:a(C, S) :- xor_string_elements(S, 0, 3, S, 0);
end.""")
        s = K.Str('abc')
        K.call_class_method(m, 'user##t', 'a', [s])
        self.assertEqual(list(s.codes()), [0, 0, 0])

    def test_time_plus(self):
        import kl0 as K
        m = live()
        a, b = K.make_instance(m, 'simpos##time'), K.make_instance(m, 'simpos##time')
        m.set_slot(a, 'count', 1500)
        m.set_slot(b, 'count', 250)
        out = K.Var()
        self.assertEqual(len(list(m.solve_send(a, 'plus', [b, out, a]))), 1)
        self.assertEqual(m.get_slot(K.deref(out), 'count'), 1750)

    def test_check_class_id(self):
        # Info 8 only for a class load/2 loaded in this session
        import kl0 as K
        m = live()
        lib = K.ClassRef('simpos##library')
        info = K.Var()
        m.loaded_ids = {'cgs##cgs_main'}
        list(m.solve_send(lib, 'check_class_id', [K.Atom('cgs##cgs_main'), info, lib]))
        self.assertEqual(K.deref(info), 8)
        info = K.Var()
        list(m.solve_send(lib, 'check_class_id', [K.Atom('cgs##other'), info, lib]))
        self.assertEqual(K.deref(info), 0)

    def test_backslash_string(self):
        # a backslash in a string is a character (PRINTED: a quote in a
        # string is doubled, program-e.tex:6762; HELD: LOGOUT.ESP:115
        # `Sc2="\";`, MONDAIZU.ESP:122 `#"\"`)
        from espc import esplex
        toks = [t[:2] for t in esplex.tokenize('a("\\", #"\\", "x""y").')]
        self.assertIn(('str', '\\'), toks)
        self.assertIn(('str', 'x"y'), toks)
        self.assertEqual(sum(1 for t in toks if t[0] == 'str'), 3)

    def test_fe_code(self):
        # 0xFE and a printing byte outside ESC $ is one character, code
        # 0x7Exx (INFERENCE, DISPPBMS.esp:80-90)
        from espc import esplex
        import espc
        text, bad = esplex.jis_decode(b'#"\xfe"",#"\xfe!".')
        self.assertEqual(bad, 0)
        toks = [t[:2] for t in esplex.tokenize(text)]
        strs = [v for k, v in toks if k == 'str']
        self.assertEqual([espc.jis_code(v) for v in strs], [0x7e22, 0x7e21])

    def test_terminate_release(self):
        # process terminate/1 and release/1 (CH_CLOCK.ESP:52-54): a
        # suspended process becomes dormant, then on_release
        import kl0 as K
        m = live()
        p = K.make_instance(m, 'simpos##process')
        m.set_slot(p, 'status', K.Atom('suspended'))
        self.assertEqual(len(list(m.solve_send(p, 'terminate', [p]))), 1)
        self.assertEqual(K.deref(m.get_slot(p, 'status')), K.Atom('dormant'))
        m.set_slot(p, 'context', K.Atom('nil'))
        self.assertEqual(len(list(m.solve_send(p, 'release', [p]))), 1)
        self.assertEqual(K.deref(m.get_slot(p, 'status')), K.Atom('on_release'))


if __name__ == '__main__':
    unittest.main()
