#!/usr/bin/env python3
"""SIMPOS's shell and debugger rebuilt from the held manuals
(psi/simpos_shell.py, psi/standin/shell*.esp, debugger.esp, inspector.esp,
error_window.esp; docs/simpos/subsystems/shell.md §5.3, §5.4, §6.1,
psi/readme/simpos_shell.md).  Both are started from the system menu and
driven by simpos_shell.script(); each test pins the window text against
the printed transcript it reconstructs:

  shell (system menu `shell`, the held login.com's simpos##shell):
    - TM-786 p5 `$ call simshow##simshow`: the prompt `$ ` and `call
      Pkg##Class`, here on the held kappa2 command class kappaLDT_process
      (LDTPR.SHELL), whose held usage line `loading [-t NUM] [-s NUM]
      TableName` (LDTPR.SHELL:35) is its output; and TM-786's own line,
      simshow not held, answered `Class simshow##simshow does not exist.`
      (OURS text);
    - kappa2 login.com:96 `{loading, 'kappa##kappaLDT_process'}` as a
      shell_transient, then `$ loading`;
    - kwic-esp INSTALL:91-92 `$ alias dtc ...` / `$ dtc +s { file.`: an
      alias bound and run with options (`ld -t 16.`), the dtc line with no
      alias made (`Command dtc does not exist.`, OURS text);
    - the arguments and `{ file` as get_arguments/2 delivers them
      (shell.md §3.3) and an error in the command's process: the error
      window (shell.md §6.1), `Kill this process`, the shell going on;
    - `help` and `alias` (lists): OURS commands, pinned as OURS.
  debugger (system menu `debugger`):
    - TM-181 p4-5's dialogue: `:create(#my_window,W).`, then
      `(N)1 CALL> :test($my_window) ? step`, `(N)1 EXIT> ... ? no_trace`
      (the tracer: compiled code a box at depth 1, see debugger.esp);
    - TM-181 p5's error window for `X := W.`, word for word:
      `Error occurred in debugger_1( process 5 )`, `Error found by
      esp_macro_expander:`, a blank line, `illegal slot assignment: A :=
      A`, the rule, `Error handling menu:` with Continue / Cancel this
      input / Kill this process;
    - the inspector (IPSJ 36239 p6, TM-229 p7): `Inspector`, the object,
      its slots, a descent into a slot's object, exit;
    - a spy point (TM-229 p7): the trace starts at the spied send; `leap`;
    - an error the goal meets (no such method): the error window by the
      error hook, `Cancel this input`, the prompt again.
  menus (2026-12-13; the same start, plus the OURS class leash_demo):
    - the Debugger Menu by a double left click (cal-esp deb2.12
      create.esp top_menu1, DERIVED); the state window (create.esp
      state_window): top-level redo, display vars new, heap counter,
      timer, length 3; Mode_Leash tight (EXIT traced, not asked), full,
      half (no method traced); `print` and `retry` at the ports; the spy
      window's set; the inspector chosen from the variables; Abort.
    - (2026-12-14) the whiteboard: To whiteboard (W's value), the
      inspector's from_WB on it (left there), From whiteboard into V,
      `:test(V).` (cal-esp deb2.12 dmenu.esp, DERIVED; IPSJ 36239 p6).

Injections, OBSERVED 2026-12-10 (python3 tools/inject_run.py
tools/injections/simpos_shell.json; 13 of 13 caught, each failed set as
listed there):
  shell_prompt             test_alias, test_call, test_command_error, test_help,
                           test_missing, test_transient
  shell_does_not_wait      test_alias, test_call, test_command_error, test_transient
  options_not_split        test_call_lines, test_command_error, test_kwic_lines
  no_shell_transient       test_command_error, test_transient
  no_arguments             test_command_error
  leap_as_step             test_run_error, test_spy
  exit_port_named_wrong    test_trace
  string_abbreviated_at_6  test_inspector
  macro_error_keeps_names  test_macro_error, test_super_commands
  no_error_hook            test_alias, test_call, test_command_error, test_help,
                           test_macro_error, test_missing, test_run_error, test_spy, test_trace, test_transient
  error_title_spaced       test_command_error, test_macro_error, test_run_error
  inspector_no_descent     test_inspector
  spy_ignored              test_run_error, test_spy
Added 2026-12-13 (the `menus` session: the leash, the Debugger Menu, the
state window; class Menus), OBSERVED, 12 of 12 caught:
  menu_item_manual_spelling  test_debugger_menu
  double_click_ignored       test_debugger_menu, test_inspector_from_menu, test_leash_half_and_abort,
                             test_leash_tight_and_length, test_print_and_retry, test_spy_window,
                             test_state_window
  tight_exit_leashed         test_debugger_menu, test_inspector_from_menu, test_leash_half_and_abort,
                             test_leash_tight_and_length, test_spy_window, test_state_window
  retry_as_step              test_print_and_retry
  print_as_step              test_print_and_retry
  redo_never                 test_state_window
  length_ignored             test_leash_tight_and_length
  display_vars_new_as_all    test_state_window
  half_traces_methods        test_debugger_menu, test_leash_half_and_abort
  spy_window_sets_nothing    test_spy_window
  redo_asked_not_cut         test_state_window
  heap_counter_ignored       test_state_window
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import simpos_shell as S  # noqa: E402

LIMIT = 300
_RUN = {}


def session(which):
    """(stop, report) of the session, run once in a child process"""
    if which not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'simpos_shell.py'), 'run', which, '--report']
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN[which] = ('timeout', {})
            return _RUN[which]
        lines = p.stdout.split('\n')
        if p.returncode != 0 or len(lines) < 2 or not lines[1].startswith('report: '):
            _RUN[which] = ('crashed: %s' % p.stderr[-500:], {})
        else:
            _RUN[which] = (lines[0][len('stop: '):], json.loads(lines[1][len('report: '):]))
    return _RUN[which]


def window(r, cls, title):
    ws = [w for w in r.get('windows', {}).get(cls, []) if w[0] == title]
    return ws[0][1].split('\n') if len(ws) == 1 else []


def in_order(lines, expected):
    """EXPECTED's lines found in LINES in order, consecutive"""
    for i in range(len(lines) - len(expected) + 1):
        if lines[i:i + len(expected)] == expected:
            return True
    return False


class Parse(unittest.TestCase):
    def test_kwic_lines(self):
        # kwic-esp INSTALL:91-99 as get_arguments/2 delivers them (§3.3)
        self.assertEqual(S.parse_command('alias dtc yourei_v2##dbDeclTableCompiler.'),
                         ('alias', 'dtc', 'yourei_v2##dbDeclTableCompiler'))
        self.assertEqual(S.parse_command('dtc +s { ltbroot:source>kwic>standard.decl.'),
                         ('command', 'dtc', ['+', 's'], 'ltbroot:source>kwic>standard.decl'))
        self.assertEqual(S.parse_command('dbm overwrite +s &source ltbroot:source>kwic>*.cil.'),
                         ('command', 'dbm', ['overwrite', '+', 's', '&', 'source', 'ltbroot:source>kwic>*.cil'],
                          None))

    def test_call_lines(self):
        # TM-786 p5 and cil INSTALL:18: no final `.`
        self.assertEqual(S.parse_command('call simshow##simshow'), ('call', 'simshow##simshow', [], None))
        self.assertEqual(S.parse_command('call cil_install'), ('call', 'cil_install', [], None))
        self.assertEqual(S.parse_command('loading -t 16 -s 2 emp.'),
                         ('command', 'loading', ['-', 't', '16', '-', 's', '2', 'emp'], None))

    def test_super_commands(self):
        self.assertEqual(S.super_command('X := W.'),
                         ('macro_error', ['Error found by esp_macro_expander:', '',
                                          'illegal slot assignment: A := A']))
        self.assertEqual(S.super_command('spy(test).'), ('spy', 'test'))
        self.assertEqual(S.super_command('inspect(W).'), ('inspect', 'W'))
        self.assertIsNone(S.super_command(':create(#my_window,W).'))
        self.assertIsNone(S.super_command(':start(#tt_top_level).'))


class Shell(unittest.TestCase):
    def lines(self):
        stop, r = session('shell')
        self.assertTrue(stop.startswith('would suspend'), stop)
        return window(r, 'shell_window', 'shell_1')

    def test_call(self):
        # TM-786 p5's form on the held kappa class; its held usage line
        self.assertTrue(in_order(self.lines(), ['$ call kappa##kappaLDT_process',
                                                'loading [-t NUM] [-s NUM] TableName']))

    def test_transient(self):
        self.assertTrue(in_order(self.lines(), ['$ loading', 'loading [-t NUM] [-s NUM] TableName']))

    def test_alias(self):
        self.assertTrue(in_order(self.lines(), ['$ alias ld kappa##kappaLDT_process.', '$ ld -t 16.',
                                                'loading [-t NUM] [-s NUM] TableName',
                                                '$ alias', 'alias ld kappa##kappaLDT_process',
                                                'transient loading kappa##kappaLDT_process']))

    def test_missing(self):
        self.assertTrue(in_order(self.lines(), ['$ call simshow##simshow', 'Class simshow##simshow does not exist.',
                                                '$ dtc +s { ltbroot:source>kwic>standard.decl.',
                                                'Command dtc does not exist.']))

    def test_help(self):
        # OURS
        self.assertTrue(in_order(self.lines(), ['$ help', 'call Package##Class   start a program']))

    def test_command_error(self):
        # the arguments read (check_args succeeded, as the usage line is
        # not written), the file opened, the held code's next send refused;
        # the error window; Kill; the shell goes on
        stop, r = session('shell')
        ls = self.lines()
        self.assertTrue(in_order(ls, ['$ loading -s 0 -t 8 employee { me:login.com', '$ loading',
                                      'loading [-t NUM] [-s NUM] TableName', '$ ']), ls[-6:])
        ew = r['windows']['error_window']
        self.assertEqual(len(ew), 1)
        self.assertRegex(ew[0][0], r'^Error occurred in kappa##kappaLDT_process\( process \d+ \)$')
        self.assertIn('gip_macro_expander:new/2', ew[0][1].replace('\n', ' '))
        self.assertEqual(r['windows']['standard_popup_menu'], [['Error handling menu:', 'Kill this process']])
        self.assertEqual(r['stages'][-1], 'after')


class Debugger(unittest.TestCase):
    def lines(self):
        stop, r = session('debugger')
        self.assertTrue(stop.startswith('would suspend'), stop)
        return window(r, 'debugger_window', 'debugger_1')

    def test_trace(self):
        # TM-181 p4-5
        self.assertTrue(in_order(self.lines(), [':- :create(#my_window,W).', '> Success !!', '',
                                                ':- trace.', '> Success !!', '', ':- :test(W).',
                                                '(1)1 CALL> :test($my_window) ? step',
                                                '(1)1 EXIT> :test($my_window) ? no_trace',
                                                '> Success !!']))
        stop, r = session('debugger')
        self.assertEqual(window(r, 'standard_io_window', '漢字ウインドウ')[:2],
                         ['Pmacsのカナ漢字変換で入力した。'] * 2)

    def test_macro_error(self):
        # TM-181 p5, word for word
        stop, r = session('debugger')
        ew = r['windows']['error_window'][0]
        self.assertEqual(ew[0], 'Error occurred in debugger_1( process 5 )')
        self.assertEqual(ew[1].split('\n')[:4], ['Error found by esp_macro_expander:', '',
                                                 'illegal slot assignment: A := A',
                                                 '---------------------------------'])
        self.assertEqual(r['windows']['standard_popup_menu'][0],
                         ['Error handling menu:', 'Continue', 'Cancel this input', 'Kill this process'])
        self.assertTrue(in_order(self.lines(), [':- X := W.', '', ':- inspect(W).']))

    def test_inspector(self):
        stop, r = session('debugger')
        ms = r['windows']['standard_popup_menu']
        self.assertEqual(ms[1], ['Inspector', '$my_window', 'window = $standard_io_window', 'exit', 'from_WB'])
        self.assertEqual(ms[2][:2], ['Inspector', '$standard_io_window'])
        self.assertIn('history = ["Pmacs ..."]', ms[2])
        self.assertEqual(ms[2][-2:], ['exit', 'from_WB'])

    def test_spy(self):
        self.assertTrue(in_order(self.lines(), [':- spy(test).', '> Success !!', '', ':- :test(W).',
                                                '(2)1 CALL> :test($my_window) ? leap', '> Success !!']))

    def test_run_error(self):
        stop, r = session('debugger')
        ew = r['windows']['error_window']
        self.assertEqual(len(ew), 2)
        self.assertEqual(ew[1][0], 'Error occurred in debugger_1( process 5 )')
        self.assertIn('no_such_method/1', ew[1][1].replace('\n', ' '))
        self.assertEqual(r['windows']['standard_popup_menu'][3],
                         ['Error handling menu:', 'Continue', 'Cancel this input', 'Kill this process'])
        self.assertTrue(in_order(self.lines(), [':- :no_such_method(W).', '', ':- :test(W).',
                                                '(3)1 CALL> :test($my_window) ? ']))


class Menus(unittest.TestCase):
    """the `menus` session (2026-12-13): the Debugger Menu, the state
    window, the leash, retry, print, the spy window, the inspector"""

    def lines(self):
        stop, r = session('menus')
        self.assertTrue(stop.startswith('would suspend'), stop)
        return window(r, 'debugger_window', 'debugger_1')

    def menus(self):
        return session('menus')[1].get('windows', {}).get('standard_popup_menu', [])

    def test_debugger_menu(self):
        # cal-esp deb2.12 create.esp:1375-1392 top_menu1, opened by a double
        # left click (debug.tex:127-133)
        # + To whiteboard, From whiteboard (2026-12-14, the A00 video's
        # Debugger Menu, simpos.wmv@129-137)
        dm = ['Debugger Menu', 'Mode_Leash', 'State', 'Set Spy', 'Inspector', 'To whiteboard',
              'From whiteboard', 'Re-display', 'Abort', '[EXIT]']
        self.assertEqual([m for m in self.menus() if m[0] == 'Debugger Menu'], [dm] * 10)

    def test_state_window(self):
        # top-level redo on: `;` gives the next solution; heap and time on;
        # display vars new
        self.assertTrue(in_order(self.lines(), [':- :item(#leash_demo,X).', 'X = 1;', ' ? ;', 'X = 2;', ' ? ',
                                                '> heap : 0 objects']))
        self.assertTrue(any(x.startswith('> time : ') and x.endswith(' steps') for x in self.lines()))
        stop, r = session('menus')
        self.assertEqual(window(r, 'debugger_window', 'Variable Window')[:3],
                         ['W = $my_window;', 'X = 2;', 'L = [1,2,3,4,5,6,7,8,9];'])

    def test_leash_tight_and_length(self):
        # tight: EXIT traced, not asked (init.esp:711); length 3 from the
        # state window
        self.assertTrue(in_order(self.lines(), [':- :items(#leash_demo,L).',
                                                '(1)1 CALL> :items(#leash_demo,A) ? step',
                                                '(1)1 EXIT> :items(#leash_demo,[1,2,3|...])',
                                                'L = [1,2,3,4,5,6,7,8,9];']))

    def test_print_and_retry(self):
        self.assertTrue(in_order(self.lines(), [':- :item(#leash_demo,Y).',
                                                '(2)1 CALL> :item(#leash_demo,A) ? print',
                                                ':item(#leash_demo,A)', ' ? step',
                                                '(2)1 EXIT> :item(#leash_demo,1) ? retry',
                                                '(2)1 CALL> :item(#leash_demo,A) ? step',
                                                '(2)1 EXIT> :item(#leash_demo,1) ? no_trace',
                                                'Y = 1;']))

    def test_spy_window(self):
        # the spy set in the spy window: the untraced goal stops at its CALL
        self.assertTrue(in_order(self.lines(), [':- :item(#leash_demo,Z).',
                                                '(3)1 CALL> :item(#leash_demo,A) ? leap', 'Z = 1;']))

    def test_inspector_from_menu(self):
        self.assertIn(['Inspector', 'W', 'X', 'L', 'Y', 'Z', 'exit'], self.menus())
        self.assertIn(['Inspector', '$my_window', 'window = $standard_io_window', 'exit', 'from_WB'], self.menus())

    def test_leash_half_and_abort(self):
        # half: the method target off, so a traced send shows no port
        self.assertTrue(in_order(self.lines(), [':- trace.', '> Success !!', '', ':- :test(W).',
                                                'W = $my_window;']))
        self.assertTrue(in_order(self.lines(), [':- :none(#leash_demo).', '> Fail !!']))


    def test_to_whiteboard_menu(self):
        # 2026-12-14: the variables, name then value from the eighth column,
        # and [EXIT] (cal-esp deb2.12 dmenu.esp:707-740, DERIVED)
        self.assertIn(['To whiteboard', 'W      $my_window', 'X      2', 'L      [1,2,3,4,5,6,7,8,9]',
                       'Y      1', 'Z      1', '[EXIT]'], self.menus())

    def test_inspector_from_wb(self):
        # the inspector on W's window, its from_WB: the whiteboard's object
        # ($my_window, written by To whiteboard) inspected (IPSJ 36239 p6)
        ms = self.menus()
        i = next(k for k, m in enumerate(ms) if m[:2] == ['Inspector', '$standard_io_window'])
        self.assertEqual(ms[i][-2:], ['exit', 'from_WB'])
        self.assertEqual(ms[i + 1], ['Inspector', '$my_window', 'window = $standard_io_window', 'exit', 'from_WB'])

    def test_from_whiteboard(self):
        # W's value, written by To whiteboard, read into the new variable V
        # (dmenu.esp:769-800 from_wb_window: `value : `, `variable name> `),
        # which the next goal uses
        self.assertIn('value : $my_window', self.lines())
        self.assertTrue(in_order(self.lines(), ['variable name> V', ':- :test(V).', 'V = $my_window;']))
        stop, r = session('menus')
        self.assertIn('V = $my_window;', window(r, 'debugger_window', 'Variable Window'))


if __name__ == '__main__':
    unittest.main()
