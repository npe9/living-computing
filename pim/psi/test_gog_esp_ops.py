"""GOG (psi/gog_esp.py, psi/readme/gog_esp.md): OPERATION.e's other
routes, kept apart from psi/test_gog_esp.py so that file's injection
table (tools/injections/gog_esp.json, 33 entries observed against it)
stays as observed.

--route operation runs OPERATION.e 3, 5, 6.1, 6.2 (undo), 6.3, 6.4, 7
([exit]) and 8 ([QUIT]); --route setup its 4 (white: GOG) and a game
against GOG.  Both on the default route since 2026-12-27 (gap G1): a cut
in a primary goes back to the send (kl0.METHOD_CUT; the readme's "The cut
of a primary").  Before, they stopped at DISPB1's hidden board, and ran on
only under the opt-in kl0.COMMIT_PRIMARIES (OURS), now removed.

Injections, OBSERVED 2026-12-27 (tools/inject_run.py
tools/injections/gog_esp.json, the entries naming this file; 3 of 3 caught):
  undo_row_missed                 test_operation_route
  primary_cut_its_own             test_operation_route, test_setup_route (and
                                  test_gog_esp's test_route, test_score_route,
                                  test_kl0's test_primary, test_held_avoid_reg)
  standard_buffer_resign_missing  test_operation_route
The 33 older entries run against psi/test_gog_esp.py.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_gog_esp import session  # noqa: E402


class Routes(unittest.TestCase):
    def test_operation_route(self):
        stop, rep = session('operation')
        # OPERATION.e 6.2 (HELD): [etc] opens the menu (analyze, analyze2,
        # undo, small); [undo] takes back white's stone ("2nd move white"
        # again), and white plays the same point again.  Then 6.3/6.4's
        # pass, [end], [yes], which brings back the setup Menu; 7's [exit]
        # closes the board (DISPB1.ESP:69-75), and 8's [QUIT] ends the
        # program from the GOG menu (RUNS-NO-ORACLE)
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(rep['stages'], ['menu', 'cgs', 'demo', 'start', 'move', 'white', 'etc',
                                         'undo', 'white_again', 'pass', 'end', 'yes', 'exit',
                                         'quit'])
        self.assertEqual(rep['where'], ['<simpos##process> ends @0'])
        # exit: the GOG menu alone (= cgs); quit: the empty desk; yes: the
        # board as demo drew it, with the clocks and the last line left
        self.assertEqual({k: rep['dots'][k] for k in ('etc', 'undo', 'white_again', 'yes',
                                                      'exit', 'quit')},
                         {'etc': 172032, 'undo': 170919, 'white_again': 168357,
                          'yes': 155362, 'exit': 121721, 'quit': 118174})

    def test_setup_route(self):
        stop, rep = session('setup')
        # OPERATION.e 4 (HELD): [setup] opens the setup sheet (black, white,
        # handicap, boardsize, sound, status, remote node, do_it / abort);
        # white: GOG, [do_it]: System Setup shows "white: GOG".  5's
        # [start] begins the game; GOG (white) computes its move, and
        # black's click on the centre is taken; the demo then waits for the
        # next click on the big board
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'cgs', 'demo', 'setup', 'white_gog', 'do_it',
                                         'start', 'move'])
        self.assertEqual(rep['where'][3:6], ['cgs##display_big @580', 'cgs##display_big @143',
                                             'cgs##demo_taikyoku:select_input/2 @4'])
        self.assertEqual(rep['info'], '1st move black \n2nd move white \n  computing \n'
                         '3rd move black \n')
        self.assertEqual({k: rep['dots'][k] for k in ('setup', 'white_gog', 'do_it', 'start',
                                                      'move')},
                         {'setup': 157069, 'white_gog': 157045, 'do_it': 152681,
                          'start': 167548, 'move': 168426})


if __name__ == '__main__':
    unittest.main()
