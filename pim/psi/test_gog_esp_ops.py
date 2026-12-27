"""GOG (psi/gog_esp.py, psi/readme/gog_esp.md): the OPERATION.e routes of
2026-12-26, kept apart from psi/test_gog_esp.py so that file's injection
table (tools/injections/gog_esp.json, 33 entries observed against it)
stays as observed.

--route operation (OPERATION.e 6.2 undo, then 7's [exit]) and --route
setup (OPERATION.e 4's setup sheet, then 5's [start]) pin the FINDING
that under owner decision 8 (TM-388 p.43's OR) the main process reads
DISPB1's hidden board after a backtrack; --route operation_commit and
setup_commit run under kl0.COMMIT_PRIMARIES (OURS, opt-in, owner
question 8b) and reach [QUIT] and a game against GOG.

Injections, OBSERVED 2026-12-26 on cf0ccf34 (tools/inject_run.py
tools/injections/gog_esp.json --only ..., the entries with "tests":
["psi/test_gog_esp_ops.py"]; 3 of 3 caught as documented):
  undo_row_missed               test_operation_commit_route, test_operation_route
  commit_keeps_alternatives     test_commit_primaries, test_operation_commit_route, test_setup_commit_route
  close_board_resign_held_only  test_operation_commit_route
The 33 older entries run against psi/test_gog_esp.py, which these routes
left unchanged.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_gog_esp import compiled, session  # noqa: E402


class Routes(unittest.TestCase):
    def test_operation_route(self):
        stop, rep = session('operation')
        # OPERATION.e 6.2 (HELD): [etc] opens the menu (analyze, analyze2,
        # undo, small); [undo] takes back white's stone ("2nd move white"
        # again), and white plays the same point again.  Then 6.3/6.4's
        # pass, [end], [yes]: the game starts again (decision 8, as
        # test_route).  A second [end] and [yes] bring back the setup Menu
        # (start, restart, setup, exit), but the main process now reads
        # DISPB1's hidden standard board (select_input/2's second
        # primary, DISPB1.ESP:114-120, entered on backtracking under
        # TM-388 p.43's OR), so 7's [exit] goes to a stream no one reads
        # and nothing changes (FINDING, psi/readme/gog_esp.md "OPERATION.e
        # 4, 7 and 8 under decision 8")
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'cgs', 'demo', 'start', 'move', 'white', 'etc',
                                         'undo', 'white_again', 'pass', 'end', 'yes', 'end2',
                                         'yes2', 'exit'])
        self.assertIn(['cgs##display_board1 @30c', 'cgs##display_board1 @16a',
                       'cgs##demo_taikyoku:select_input/2 @8'], rep['waits'])
        # (2026-12-27: output at the cursor, init_info's one empty line
        # after the next line written; test_gog_esp.py test_route)
        self.assertEqual(rep['info'], '1st move black \n2nd move white \n3rd move black \n'
                         '2nd move white \n3rd move black pass \n4th move white \n'
                         '1st move black \n\n')
        # OBSERVED 2026-12-26 (gog_esp_11..14): the etc menu, the undone
        # board, the setup Menu after yes2; exit leaves the screen as demo
        self.assertEqual({k: rep['dots'][k] for k in ('etc', 'undo', 'white_again', 'yes2',
                                                      'exit')},
                         {'etc': 177393, 'undo': 176251, 'white_again': 173715,
                          'yes2': 160694, 'exit': 157998})

    def test_setup_route(self):
        stop, rep = session('setup')
        # OPERATION.e 4 (HELD): [setup] opens the setup sheet (black, white,
        # handicap, boardsize, sound, status, remote node, do_it / abort);
        # white: GOG, [do_it]: System Setup shows "white: GOG".  The
        # sheet's choice window was read on DISPB1's hidden board's side:
        # after do_it the process waits again in initiate_play's
        # read_set_up (set_up/2's `repeat`, INITIATE_P.ESP:29-36), so 5's
        # [start] is not taken (FINDING, the same cause as
        # test_operation_route)
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'cgs', 'demo', 'setup', 'white_gog', 'do_it',
                                         'start'])
        self.assertIn(['cgs##initiate_play @2a', 'cgs##main_of_play @a9',
                       'cgs##main_of_play @63'], rep['waits'])
        self.assertEqual({k: rep['dots'][k] for k in ('setup', 'white_gog', 'do_it', 'start')},
                         # 400 more each since the sheet's title is drawn
                         # (standard_choice_window title_option, 2026-12-27)
                         {'setup': 162398, 'white_gog': 162374, 'do_it': 160608,
                          'start': 159986})

    def test_operation_commit_route(self):
        stop, rep = session('operation_commit')
        # kl0.COMMIT_PRIMARIES (OURS, opt-in, an owner question): a
        # combined method's primary that answers is not backtracked into.
        # Then [yes] brings back the setup Menu at once (no new game),
        # [exit] closes the board (DISPB1 close_board's resign/1 and kill/2
        # stood in as success, OURS) and back at the GOG menu [QUIT] ends
        # the program: OPERATION.e 6.2 to 8 in order (RUNS-NO-ORACLE)
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(rep['stages'], ['menu', 'cgs', 'demo', 'start', 'move', 'white', 'etc',
                                         'undo', 'white_again', 'pass', 'end', 'yes', 'exit',
                                         'quit'])
        self.assertEqual(rep['where'], ['<simpos##process> ends @0'])
        # exit: the GOG menu alone (= cgs); quit: the empty desk
        self.assertEqual({k: rep['dots'][k] for k in ('yes', 'exit', 'quit')},
                         {'yes': 160694, 'exit': 121721, 'quit': 118174})

    def test_setup_commit_route(self):
        stop, rep = session('setup_commit')
        # the same flag: after setup (white: GOG) and do_it, [start] begins
        # the game; GOG (white) computes its move as the clock starts, and
        # black's click on the centre is taken ("3rd move black" next);
        # the demo then waits for the next click on the big board
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'cgs', 'demo', 'setup', 'white_gog', 'do_it',
                                         'start', 'move'])
        self.assertEqual(rep['where'][3:6], ['cgs##display_big @580', 'cgs##display_big @143',
                                             'cgs##demo_taikyoku:select_input/2 @4'])
        self.assertEqual(rep['info'], '1st move black \n2nd move white \n  computing \n'
                         '3rd move black \n')
        self.assertEqual({k: rep['dots'][k] for k in ('do_it', 'start', 'move')},
                         {'do_it': 158010, 'start': 172877, 'move': 173755})


class Units(unittest.TestCase):
    def test_commit_primaries(self):
        # kl0.COMMIT_PRIMARIES on a two-class combined method: off, the
        # primaries are ORed (TM-388 p.43) and backtracking reaches the
        # second; on, the first that answers is the only answer
        import kl0 as K
        ts, m = compiled('''class a has
instance
:p(O, X) :- X = 1;
end.
class b has
instance
:p(O, X) :- X = 2;
end.
class c has
nature a, b;
:t(C, L) :- :new(C, O), collect(O, L);
local
collect(O, L) :- :p(O, X), X == 2, !, L = found;
collect(_, L) :- L = none;
end.
''')
        out = {}
        for flag in (False, True):
            K.COMMIT_PRIMARIES[0] = flag
            try:
                out[flag] = K.call_class_method(m, 'user##c', 't', [K.Var()])
            finally:
                K.COMMIT_PRIMARIES[0] = False
        out = {k: [[str(a) for a in sol] for sol in v] for k, v in out.items()}
        self.assertEqual(out[False], [['found']])
        self.assertEqual(out[True], [['none']])


if __name__ == '__main__':
    unittest.main()
