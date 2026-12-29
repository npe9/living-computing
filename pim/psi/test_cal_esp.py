"""CAL in ESP, the constraint logic programming language CAL version 2.12
(IFS No.19, kbms-clp/simpos/cal-esp.tar.Z, ICOT 1992) on kl0 with the
SIMPOS stand-ins: psi/cal_esp.py, docs/apps_plan.md §4,
psi/readme/cal_esp.md.

The route (cal_man/users_manual.tex ch. 3 and ch. 7 "Examples", HELD): the
system menu, CAL (the CAL window "CAL ver2.12 (solver: alg)" with `?-`,
manual Fig. 2; the context tree and current context windows), a click in
the CAL window (OURS), Fig. 1's goal `alg:x^2+y^2 = 2.` (answered
`y^2 = -x^2 + 2`; Fig. 1 prints `x^2 = 2-y^2`: the order of the two
variables, from kl0's atom order, differs), `solver(smplx).`, then the
manual's linear-solver session without its `smplx:clear` (not a method of
the held smplx212.slv: FINDING): max = 7 at x = 3, y = 2; max = +inf;
min = -inf; max = 5 (the printed `y = 5-x, -3+x >= 0` as the slack form
x = 1/2*'$VAR'(2)+3, y = -1/2*'$VAR'(2)+2); `halt.` (Fig. 3), every CAL
window gone.  The run ends there: the CAL process exterminates itself
(control.esp goal/1).

--route contexts (F6 eleventh milestone, class Contexts): users_manual.tex
4.4.1's commands past Fig. 1: a second alg goal, retrieve (` no` on the
held code, decision F6-18), context(no1), save, all_clear, load (decision
F6-19), context(no2), halt.

--route debugger (2026-12-13, class Debugger): INSTALL 4, 12 and 15's
second item (HELD): deb2.12 compiled into contrainte, `CAL debugger` on
the system menu; chosen, cal_debugger's goal runs to `:create(#interpreter,
...)` (deb.esp:212) and stops there: the class interpreter is a gaps
RECONSTRUCT row (CLS-interpreter, REC-S6).  DebuggerUnits: the seven
debugger stand-ins (standin/debugger_gate.esp, debugger_recorder.esp,
debugger_stop_watch.esp, debugger_error*.esp, as_debugger_*.esp) and
process catch_for_specified_throw/6, on a live machine, in the call forms
of their deb2.12 call sites.

Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).  The archive is read in memory; without it the session
tests are skipped.

Injections, OBSERVED 2026-12-11 (tools/injections/cal_esp.json, all
10 caught as documented; the last three re-targeted at psi/kl0.py and
re-observed 2026-12-12, when decisions F6-7..F6-9 replaced the driver's
workarounds):
  pixel_size_missing: test_context_tree_drawings, test_fig_1_goal, test_halt, test_inside_pixel_size, test_linear_session, test_route, test_solver_smplx
  tree_clear_keeps_drawings: test_context_tree_drawings
  io_position_manipulator_refused: test_context_tree_drawings, test_fig_1_goal, test_halt, test_io_window_position, test_linear_session, test_route, test_solver_smplx
  context_pool_missing: test_context_tree_drawings, test_fig_1_goal, test_halt, test_linear_session, test_route, test_solver_smplx
  input_position_missing: test_route
  pmacs_read_missing: test_route
  input_data_keeps_var: test_context_tree_drawings, test_halt, test_linear_session, test_route, test_solver_smplx
  manipulator_size_full: test_context_tree_drawings, test_fig_1_goal, test_halt, test_linear_session, test_manipulator_options, test_route, test_solver_smplx
  atom_token_not_modelled: test_context_tree_drawings, test_get_atom_token, test_halt, test_linear_session, test_route
  named_send_refused: test_context_tree_drawings, test_fig_1_goal, test_halt, test_linear_session, test_route, test_solver_smplx
F6 eleventh milestone (tools/injections/kl0_f6_eleventh.json, OBSERVED
2026-12-12, this file's rows):
  symbolizer_unbound_refuses: Contexts test_commands, test_retrieve_answers_no, test_route, test_tree_drawings
  input_system_ops_off: Contexts test_commands, test_route, test_tree_drawings
Added 2026-12-13 (the CAL debugger, classes Debugger and DebuggerUnits),
OBSERVED, 7 of 7 caught:
  gate_get_swaps: test_gate_levels
  gate_set_any_slot: test_gate_unknown_slot_fails
  recorder_restores_nothing: test_recorder_round_trip
  stop_watch_no_lap: test_stop_watch_laps
  catch_specified_missing: test_catch_for_specified_throw_runs_goal, test_stop_at_interpreter
  debugger_item_left_out: test_menu_item, test_stop_at_interpreter
  debugger_not_compiled: test_stop_at_interpreter
debugger_error and debugger_error_with_retry open the error window and
wait for a choice; no route reaches them yet, so they have no test.

Re-pinned 2026-12-28: putl/2 writes its newline first (docs/simpos/
putl_order.md), so each answer starts one line lower and ` 0msec` and
` yes` are on lines of their own, as users_manual.tex ch. 7 prints them.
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

LIMIT = 180      # s for the whole session (about 8 s measured, 2026-12-10)
_RUN = {}


def have_archive():
    try:
        import cal_esp
        cal_esp.archive()
        return True
    except Exception:
        return False


def session(route='start'):
    """(stop, report) of the session on ROUTE, run once in a child process
    killed after LIMIT s (psi/test_papyrus.py's form)"""
    if route not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'cal_esp.py'), 'run', '--report',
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


def answer(text, goal):
    """the text the CAL window shows after GOAL's input line, up to the
    next prompt"""
    i = text.index(goal + '\n')
    j = text.find('?- ', i)
    return text[i + len(goal) + 1:j if j >= 0 else None]


@unittest.skipUnless(have_archive(), 'the CAL archive is not on disk')
class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(rep['stages'], ['menu', 'cal', 'select', 'fig1', 'solver', 'smplx_constr',
                                         'smplx_max1', 'smplx_max2', 'smplx_min', 'smplx_max3',
                                         'halt'])
        # the CAL process ends itself after halt. (control.esp goal/1)
        self.assertEqual(rep['where'][:2], ['simpos##process:exterminate/1 + dispatcher @4',
                                            'contrainte##cal @51'])
        # OBSERVED 2026-12-10 (docs/simpos/screens/cal_esp_1-11): the system
        # menu with CAL; the CAL window with ?- and the context tree and
        # current context windows; the goals and their answers; halt.
        # Re-pinned 2026-12-11 for the new screen look (docs/simpos/
        # interface_evidence.md: the dot stipple, the band's `spool` box and
        # its row-2 box at x 296, the menu title at the left), not a CAL
        # change. Checked stage by stage against the 2026-12-10 screens:
        # every differing dot above the band is a stipple dot (15,044 per
        # stage; 17,824 / 18,880 for menu / halt, fewer windows), except the
        # menu stage's 917 dots of the SYSTEM MENU title (centred -> left);
        # the band differs only in the spool box and the row-2 box; the
        # texts tests (Fig. 1, Fig. 2, the simplex answers) are unchanged.
        # 2026-12-12 (the font sweep): cal 128927 -> 128943, as_menu's 4
        # kanji boxes drawn by the default font's partner, nothing else
        self.assertEqual(rep['dots'], {'menu': 124133, 'cal': 128943, 'select': 115021,
                                       'fig1': 116134, 'solver': 116448,
                                       'smplx_constr': 119844, 'smplx_max1': 120614,
                                       'smplx_max2': 120601, 'smplx_min': 120635,
                                       'smplx_max3': 121497, 'halt': 118174})

    def test_fig_2_prompt(self):
        _stop, rep = session()
        self.assertEqual(rep['texts']['cal']['cal'], '?- ')

    def test_fig_1_goal(self):
        _stop, rep = session()
        t = rep['texts']['fig1']['cal']
        self.assertEqual(answer(t, 'alg:x^2+y^2 = 2.'), '\n\n    y^2 = -x^2 + 2\n\n? \n 0msec\n yes\n\n')

    def test_solver_smplx(self):
        _stop, rep = session()
        self.assertEqual(answer(rep['texts']['solver']['cal'], 'solver(smplx).'), '\n\nyes\n\n')

    def test_linear_session(self):
        # ch. 7 "Examples": the printed answers (the values; the line forms
        # and the slack variables of the held 2.12 code differ)
        _stop, rep = session()
        t = rep['texts']['smplx_max3']['cal']
        a = answer(t, 'smplx:max(x+2*y).')
        self.assertTrue(a.startswith('\n\nmax = 7\n\n x = 3\n y = 2\n'), a)
        self.assertIn('max = +inf', answer(t, 'smplx:max(2*x+y).'))
        self.assertIn('min = -inf', answer(t, 'smplx:min(x+y).'))
        a = answer(t, 'smplx:max(x+y).')
        self.assertTrue(a.startswith("\n\nmax = 5\n\n x = 1/2*'$VAR'(2)+3\n y = -1/2*'$VAR'(2)+2\n"), a)

    def test_context_tree_drawings(self):
        # the context tree's drawings, one goal's node more each time;
        # solver(smplx). clears the tree to its root (tree_menu clear/1,
        # the driver's model): 7 -> 3 (OBSERVED 2026-12-10)
        _stop, rep = session()
        self.assertEqual([rep['texts'][k].get('tree_drawings') for k in rep['stages']],
                         [None, 3, 3, 7, 3, 11, 15, 19, 23, 27, None])

    def test_halt(self):
        # Fig. 3: "all windows created by CAL system are varnished"
        _stop, rep = session()
        self.assertEqual(rep['texts']['halt'], {})  # no CAL window, no tree


@unittest.skipUnless(have_archive(), 'the CAL archive is not on disk')
class Contexts(unittest.TestCase):
    """--route contexts (F6 eleventh milestone): users_manual.tex 4.4.1's
    commands through the CAL window (cal_esp.CONTEXTS)"""

    def test_route(self):
        stop, rep = session('contexts')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(rep['stages'], ['menu', 'cal', 'select', 'fig1', 'alg2', 'retrieve', 'context',
                                         'save', 'all_clear', 'load', 'context2', 'halt'])
        self.assertEqual(rep['texts']['halt'], {})

    def test_alg2(self):
        _stop, rep = session('contexts')
        a = answer(rep['texts']['alg2']['cal'], 'alg:x+y=3.')
        self.assertEqual(a, '\n\n    x^2 = 3*x - 7/2\n    y = -x + 3\n\n? \n 0msec\n yes\n\n')

    def test_retrieve_answers_no(self):
        # control.esp:324-328: the held clause asks the string of an
        # unbound variable first; it fails (decision F6-18), so CAL
        # answers " no" (get_term/3) and goes on
        _stop, rep = session('contexts')
        self.assertEqual(answer(rep['texts']['retrieve']['cal'], 'retrieve.'), '\n\n no\n\n')

    def test_commands(self):
        _stop, rep = session('contexts')
        t = rep['texts']
        self.assertEqual(answer(t['context']['cal'], 'context(no1).'), '\n\ntrue\n')
        self.assertEqual(answer(t['save']['cal'], 'save("ctx").'), '\n\n')
        self.assertEqual(answer(t['all_clear']['cal'], 'all_clear.'), '\n\ntrue\n')
        # load/1 reads the saved tree back with gett/2 (decision F6-19:
        # the system operators, for x^2) and answers yes
        self.assertEqual(answer(t['load']['cal'], 'load("ctx").'), '\n\nyes\n\n')
        self.assertEqual(answer(t['context2']['cal'], 'context(no2).'), '\n\ntrue\n')

    def test_tree_drawings(self):
        # all_clear leaves the root (3 drawings); load draws the saved
        # tree again, the 11 drawings there were before the save (12 until
        # 2026-12-27, when a cut in a primary was its own and a second one
        # drew once more, kl0.METHOD_CUT)
        _stop, rep = session('contexts')
        self.assertEqual([rep['texts'][k].get('tree_drawings') for k in rep['stages']],
                         [None, 3, 3, 7, 11, 11, 11, 11, 3, 11, 11, None])


@unittest.skipUnless(have_archive(), 'the CAL archive is not on disk')
class Fgcs88(unittest.TestCase):
    """--route fgcs88: FGCS'88 demonstration 5B's four sessions of CAL 0.1
    (88jDEMO05b.pdf, folios 5B-2 to 5B-4, PRINTED there), the page's programs
    in 2.12's language (cal_esp.fgcs88_program)"""

    def lines(self, i):
        import cal_esp
        name, _solver, goal, want = (cal_esp.FGCS88_GOALS + [
            ('countp.cal', None, cal_esp.FGCS88_GOALS[3][2].replace('count:', 'countp:'), None)])[i]
        stop, rep = session('fgcs88')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        t = rep['texts']['goal_%d_%s' % (i + 1, name[:-4])]['cal']
        self.assertIn('"me:cal>cal_src>%s" is generated.\n\n yes\n' % name, t)
        a = answer(t, goal)
        self.assertTrue(a.endswith('\n\n? \n 0msec\n yes\n\n'), a)
        return [x.strip() for x in a.split('\n?')[0].split('\n') if x.strip()], want

    def test_answers(self):
        # RUNS-MATCHES, line for line and in the page's order: horse and
        # man (m = 3, h = 1), the extremum (y = x = 1/2*a), the ones-counter
        # on 1,0,1,1,0 (0, 1, 1) and backwards from 1,0,1 (all ones)
        for i in (0, 1, 3, 4):
            got, want = self.lines(i)
            self.assertEqual(got, want)

    def test_cross(self):
        # `y = a`, `x = b` is printed; 2.12's bool answers with one new
        # variable for y and a and another for x and b: the same equations
        got, want = self.lines(2)
        value = dict(x.split(' = ') for x in got)
        self.assertEqual(sorted(value), ['a', 'b', 'x', 'y'])
        for eq in want:
            left, right = eq.split(' = ')
            self.assertEqual(value[left], value[right])
        self.assertNotEqual(value['a'], value['b'])

    def test_printed_misprint(self):
        # FINDING: 5B-4's listing as printed (I27=I26\\/I23\\/I2) contradicts
        # the page's own answer: y2 = 0, not 1
        got, _none = self.lines(5)
        self.assertEqual(got, ['y1 = 0', 'y2 = 0', 'y3 = 1'])


@unittest.skipUnless(have_archive(), 'the CAL archive is not on disk')
class Install(unittest.TestCase):
    def test_compile(self):
        import cal_esp
        ts, rep = cal_esp.compile_package()
        self.assertEqual(len(cal_esp.sources()), 40)
        # 2 refused before the F6 tenth milestone (2026-12-12): contrainte##
        # graph make_database/1 and its $or$ clause, `built-in new_atom/1`;
        # espc now has new_atom/1 (blt 18, INFERENCE, KWIC's question 4)
        self.assertEqual((len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused'])),
                         (45, 0, 0, 0))

    def test_named_call_as_held(self):
        # decision F6-7: compiled as held (a send naming the class), no rewrite
        import cal_esp
        t = cal_esp.held_text('cal2.12/ccmenu.esp')
        self.assertEqual(t.count(cal_esp.NAMED_CALL), 1)

    def test_login_com(self):
        import cal_esp
        held = ('package :- user .\n'
                '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}')
        out = cal_esp.login_com_text(held)
        self.assertIn('package :- contrainte .', out)
        self.assertIn('{"CAL", contrainte##cal}', out)


class Units(unittest.TestCase):
    """the stand-ins and models CAL needed, on a live machine"""

    @classmethod
    def setUpClass(cls):
        cls.m = live()

    def run_goal(self, text):
        """solve the ESP body TEXT in a class compiled for the test; True
        when it succeeds (the bindings checked in the body itself)"""
        import espc
        import kl0 as K
        Units.n = getattr(Units, 'n', 0) + 1
        name = 'cal_esp_unit%d' % Units.n
        src = 'class %s has\n:go(_) :- %s;\nend.\n' % (name, text)
        ts, failed = espc.compile_text(src, 'user')
        self.assertFalse(failed, failed)
        for t in ts:
            self.m.lib.add(t)
        self.m.reset()
        return len(K.call_class_method(self.m, 'user##' + name, 'go', [], limit=1)) > 0

    def test_get_atom_token(self):
        # decision F6-9: kl0's own (the atom's interning number)
        import kl0 as K
        self.assertTrue(self.run_goal(
            ':get_atom_token(#symbolizer, x, T), integer(T), '
            ':get_atom_token(#symbolizer, x, T2), T == T2'))
        n = 1 + list(K.Atom.table).index('x')
        self.assertTrue(self.run_goal(':get_atom_token(#symbolizer, x, %d)' % n))

    def test_manipulator_options(self):
        # position(manipulator): ignored (the default place); size(manipulator):
        # 0 x 0 (no sweep), so a program's own minimum applies
        self.assertTrue(self.run_goal(
            ':create(#essential_window, [size(manipulator), position(manipulator)], W), '
            ':get_size(W, 0, 0)'))

    def test_inside_pixel_size(self):
        self.assertTrue(self.run_goal(
            ':create(#essential_window, [size(200, 100)], W), '
            ':get_inside_pixel_size(W, X, Y), :get_inside_size(W, X, Y), X > 0, Y > 0'))

    def test_graphics_copy_and_clear(self):
        self.assertTrue(self.run_goal(
            ':create(#essential_window, [size(200, 100)], S), '
            ':create(#essential_window, [size(200, 100)], V), '
            ':draw_line(S, 0, 0, 10, 10), '
            ':copy(V, S, 0, 0, 0, 0, 50, 50, copy), '
            # the block is cleared first when it is smaller than the inside
            # (as_graphics.esp around/7, cbcdss, 2026-12-27)
            'melt(V!drawings, Ds), Ds = [[line, 0, 0, 10, 10 | _], [fill, 0, 0, 50, 50, reset]], '
            ':clear(V), V!drawings == []'))

    def test_io_window_position(self):
        self.assertTrue(self.run_goal(
            ':create(#standard_io_window, [size(400, 300), position(manipulator)], W), '
            ':get_position(W, X, Y), integer(X), integer(Y), '
            ':get_position(W, X, Y)'))

    def test_io_window_placed_position(self):
        self.assertTrue(self.run_goal(
            ':create(#standard_io_window, [position(30, 40)], W), :get_position(W, 30, 40)'))

    def test_catch_5(self):
        self.assertTrue(self.run_goal(
            ':self(#process, P), :catch(P, "top", #list, create, {L}), L \\== 0'))

    def test_input_data_copied(self):
        # a binding undone after the put does not reach the entry read
        self.assertTrue(self.run_goal(
            ':create(#standard_superior_window, [], W), '
            '( X = 7, :input_data(W, W, X, c, 0, 0), fail ; true ), '
            ':read(W, S, D, C, _, _), S == W, D == 7, C == c'))


@unittest.skipUnless(have_archive(), 'the CAL archive is not on disk')
class Debugger(unittest.TestCase):
    """--route debugger: the CAL debugger from the system menu"""

    def test_menu_item(self):
        # INSTALL 15: both items after the second column's last
        import cal_esp
        held = ('package :- user .\n  {"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}]')
        text = cal_esp.login_com_text(held, True)
        self.assertIn('{"CAL", contrainte##cal},\n           '
                      '{"CAL debugger", contrainte##cal_debugger}', text)
        self.assertNotIn('CAL debugger', cal_esp.login_com_text(held))
        stop, rep = session('debugger')
        self.assertEqual(rep['stages'], ['menu', 'cal_debugger'])

    def test_stop_at_interpreter(self):
        stop, rep = session('debugger')
        # since S6 (2026-12-27) create/3 runs (standin/interpreter.esp) and
        # the debugger's initialisation (init.esp:687) asks for its next
        # missing class, dummy_debugger
        self.assertEqual(stop, 'simpos: send simpos##dummy_debugger:new/2 (class class not loaded)')
        self.assertEqual(rep['where'][0], 'contrainte##as_cal_debugger_initiation @382')

    def test_compiles_whole(self):
        import cal_esp
        ts, rep = cal_esp.compile_debugger()
        self.assertEqual((len(ts), len(rep['dropped']), len(rep['failed'])), (33, 0, 0))


class DebuggerUnits(unittest.TestCase):
    """the CAL debugger's stand-ins in their deb2.12 call forms"""

    @classmethod
    def setUpClass(cls):
        cls.m = live()

    def run_goal(self, text):
        import espc
        import kl0 as K
        DebuggerUnits.n = getattr(DebuggerUnits, 'n', 0) + 1
        name = 'deb_unit%d' % DebuggerUnits.n
        src = ('class %s has\n:go(_) :- %s;\nend.\n'
               'class deb_unit_d%d has\ninstance\nattribute debug_mode := 0;\n'
               ':ok(_);\nend.\n') % (name, text, DebuggerUnits.n)
        ts, failed = espc.compile_text(src, 'user')
        self.assertFalse(failed, failed)
        for t in ts:
            self.m.lib.add(t)
        self.m.reset()
        return len(K.call_class_method(self.m, 'user##' + name, 'go', [], limit=1)) > 0

    def test_gate_levels(self):
        # init.esp:693-714: new, set target and gate, read back by get_gate/3
        self.assertTrue(self.run_goal(
            ':new(#debugger_gate, G), :set(G, target, {off,on,on}), '
            ':set(G, gate, {leash,trace,trace,leash}), '
            ':get(G, target, T), :get(G, gate, Gt), '
            'T = {off,on,on}, Gt = {leash,trace,trace,leash}'))

    def test_gate_unknown_slot_fails(self):
        self.assertFalse(self.run_goal(':new(#debugger_gate, G), :set(G, colour, red)'))

    def test_recorder_round_trip(self):
        # break.esp:108-123: save before a break level, restore after
        n = getattr(DebuggerUnits, 'n', 0) + 1
        self.assertTrue(self.run_goal(
            ':new(#deb_unit_d%d, D), D!debug_mode := trace, '
            ':save(#debugger_recorder, D, R), D!debug_mode := step, '
            ':restore(R, D), D!debug_mode == trace' % n))

    def test_stop_watch_laps(self):
        # cm.esp:1185-1255: create, start, stop with the phase, start_stop
        self.assertTrue(self.run_goal(
            ':create(#debugger_stop_watch, W), :start(W, T), :stop(W, T, input), '
            ':start_stop(W, T, expand), '
            'melt(W!laps, Ls), Ls = [{expand, _, _}, {input, O, S}], O >= 0, S >= 0'))

    def test_catch_for_specified_throw_runs_goal(self):
        # deb.esp:148's form
        n = getattr(DebuggerUnits, 'n', 0) + 1
        self.assertTrue(self.run_goal(
            ':self(#process, P), :new(#deb_unit_d%d, D), '
            ':catch_for_specified_throw(P, nil, D, ok, {}, abort)' % n))


if __name__ == '__main__':
    unittest.main()
