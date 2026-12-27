#!/usr/bin/env python3
"""The system menu's `user process list`, `process manipulator` and
`whiteboard` (2026-12-27): psi/standin/as_process_manipulator.esp,
user_process_list.esp, process_manipulator.esp, whiteboard_window.esp,
coordinator.esp; psi/readme/simpos_tools.md "The process tools".

    python3 -I psi/test_procman.py [--png DIR]

Every session starts at the login prompt, `me` / `me` typed: the system
items are in a typed login's menu.  About 40 s.

Injections, OBSERVED 2026-12-27 (tools/injections/procman.json, run by
tools/inject_run.py in a private copy; all 10 caught):
  suspend_does_nothing: test_suspend_and_resume
  resume_does_nothing: test_suspend_and_resume
  terminate_keeps_the_windows: test_terminate
  system_process_like_any: test_a_system_process_stays
  parent_stays: test_parent_shows_all
  no_children_shown: test_parent_shows_all
  dead_listed: test_terminate
  many_of_each: test_only_one_of_each
  whiteboard_not_cleared: test_shown_and_cleared
  whiteboard_lines_not_broken: test_shown_and_cleared
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402
import simpos_tools as S  # noqa: E402

ITEMS = ['Pseudo Multi-PSI', 'Login PIMOS', '(Pseudo)Multi-PSI Installer', 'user process list',
         'process manipulator', 'whiteboard', 'garbage collection', 'shut down']
MENU = ['click r %d %d' % S.SYSTEM_MENU, 'click r %d %d' % S.SYSTEM_MENU, 'quiet']
AT = (200, 120)                     # the tools' windows
DEBUGGER = (900, 200)               # inside debugger_1, clear of them
COMMANDS = {'user_process_list': ['redisplay', 'EXIT'],
            'process_manipulator': ['parent', 'redisplay', 'EXIT'],
            'whiteboard_window': ['clear', 'redisplay', 'EXIT']}


class Plan:
    """the script of a session, stage by stage"""

    def __init__(self):
        import tutorial
        self.plan, self.at = list(tutorial.login_script()), (0, 0)

    def add(self, stage, lines):
        self.plan.append((stage, lines))
        return self

    def program(self, name):
        return self.add(name, S.menu(name))

    def item(self, name, stage=None):
        return self.add(stage or name, MENU + ['click l 978 %d' % (588 + 16 * ITEMS.index(name)), 'quiet'])

    def click(self, stage, x, y):
        self.at = (x, y)
        return self.add(stage, ['click l %d %d' % (x, y), 'quiet'])

    def command(self, tool, name, stage=None):
        return self.click(stage or name, AT[0] + 75, AT[1] + 43 + 16 * COMMANDS[tool].index(name))

    def row(self, k, stage):
        return self.click(stage, AT[0] + 330, AT[1] + 43 + 16 * k)

    def op(self, i, stage):             # the pop-up opens at the mouse
        x, y = self.at
        return self.click(stage, x + 40, y + 28 + 16 * i)

    def goal(self, text, stage):
        return self.add(stage, ['click l %d %d' % DEBUGGER, 'quiet', ('text', text), 'key enter', 'quiet'])


class Run:
    def __init__(self, plan, prepare=None):
        sess, stop, self.frames = S.run(plan.plan, prepare, typed_login=True)
        self.m, self.stop = sess.m, str(stop)

    def columns(self, tool):
        """the texts of the last TOOL's two columns, stripped"""
        w = self.m.get_slot(K.ClassRef('simpos##' + tool), 'last')
        t, out = K.resolve(self.m.get_slot(w, 'columns')), []
        while isinstance(t, K.Cons):
            c, col = K.deref(t.args[0]), []
            while isinstance(c, K.Cons):
                col.append(FS.text_of(K.deref(K.deref(c.args[0]).args[0]).codes()).rstrip())
                c = K.deref(c.args[1])
            out.append(col)
            t = K.deref(t.args[1])
        return out

    def programs(self):
        """[(name, status)] of the programs started from the menu, newest first"""
        t, out = K.resolve(self.m.get_slot(K.ClassRef('simpos##coordinator'), 'programs')), []
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            p = K.deref(K.deref(e.args[1]).args[0])
            out.append((repr(K.deref(e.args[0])).split('##')[-1], repr(self.m.get_slot(p, 'status'))))
            t = K.deref(t.args[1])
        return out


WAITS = 'would suspend: no process is ready: <simpos##process> is suspended'


def dots(rows, x, y, w, h):
    """the dots of a rectangle of a frame"""
    mask = ((1 << w) - 1) << (1280 - x - w)
    return [r & mask for r in rows[y:y + h]]


class ProcessTools(unittest.TestCase):
    def test_user_process_list(self):
        r = Run(Plan().program('debugger').program('spooler').item('user process list'))
        self.assertEqual(r.stop, WAITS)
        self.assertEqual(r.columns('user_process_list'), [
            ['Command', '  redisplay', '  EXIT'],
            ['Process', ' 8 running   user_process_list', ' 7 waiting   spooler_manipulator',
             ' 6 waiting   debugger']])

    def test_parent_shows_all(self):
        # fuzclust README 5: `click 'parent' to show all process`
        p = Plan().program('debugger').item('process manipulator')
        first = Run(p)
        self.assertEqual(first.columns('process_manipulator'), [
            ['Command', '  parent', '  redisplay', '  EXIT'],
            ['Process', ' 7 running   process_manipulator']])
        for k in range(4):                              # past the top: it stays
            p.command('process_manipulator', 'parent', 'parent%d' % k)
        self.assertEqual(Run(p).columns('process_manipulator')[1], [
            'Process', ' 0 waiting   b3n_boot', '   1 waiting   pimos_scsi_front_end',
            '     4 waiting   fep_scsi_output', '   2 waiting   coordinator_program',
            '     6 waiting   debugger', '     7 running   process_manipulator'])

    def test_suspend_and_resume(self):
        # TM-181 p3: suspended and resumed by the mouse alone; TM-100 Fig.
        # 3.1: what is typed meanwhile is kept, and read after the resume
        p = Plan().program('debugger').item('user process list')
        p.row(1, 'chosen').op(1, 'suspended').goal(':create(#process,P).', 'typed')
        r = Run(p)
        self.assertEqual(r.columns('user_process_list')[1][2], ' 6 suspended debugger')
        self.assertEqual(r.programs()[1][1], 'suspended')
        # nothing is printed under the goal's line, where the answer goes
        box = (722, 74, 480, 44)
        self.assertEqual(dots(r.frames['typed'], *box), dots(r.frames['suspended'], *box))
        p.click('front', AT[0] + 400, AT[1] + 8)
        p.row(1, 'chosen2').op(1, 'resumed')
        r = Run(p)
        self.assertEqual(r.columns('user_process_list')[1][2], ' 6 ready     debugger')
        self.assertNotEqual(dots(r.frames['resumed'], *box), dots(r.frames['chosen2'], *box))

    def test_terminate(self):
        p = Plan().add('before', ['quiet']).program('debugger').item('user process list')
        p.row(1, 'chosen').op(0, 'terminated')
        r = Run(p)
        self.assertEqual(r.columns('user_process_list')[1], ['Process', ' 7 running   user_process_list'])
        self.assertEqual([s for _n, s in r.programs()], ['suspended', 'nil'])
        # its windows are gone: the screen right of the list as before it
        box = (860, 40, 380, 330)
        self.assertEqual(dots(r.frames['terminated'], *box), dots(r.frames['before'], *box))
        self.assertNotEqual(dots(r.frames['chosen'], *box), dots(r.frames['before'], *box))

    def test_a_system_process_stays(self):
        # fuzclust README 5: `cannot be terminated because they are system
        # spawned processes`; the pop-up has no terminate, its row 0 no choice
        p = Plan().program('debugger').item('process manipulator')
        for k in range(2):
            p.command('process_manipulator', 'parent', 'parent%d' % k)
        p.row(3, 'chosen').op(0, 'nothing').op(1, 'exit').program('spooler')
        r = Run(p)
        self.assertEqual(r.stop, WAITS)
        self.assertEqual([s for _n, s in r.programs()], ['suspended'] * 3)

    def test_only_one_of_each(self):
        # TM-181 p3: only one each of the MEDIA SYSTEMs can be made
        p = Plan().item('user process list').item('whiteboard').item('user process list', 'again')
        # where a create/kill pop-up would have its `create`, then a sweep
        p.click('no_popup', 978 + 105, 588 + 16 * ITEMS.index('user process list') + 28)
        p.click('corner1', 300, 400).click('corner2', 700, 700)
        r = Run(p)
        self.assertEqual(len(r.programs()), 2)
        self.assertNotEqual(r.frames['again'], r.frames['whiteboard'])      # it is in front

    def test_exit(self):
        p = Plan().add('before', ['quiet'])
        for tool, item in (('user_process_list', 'user process list'),
                           ('process_manipulator', 'process manipulator'), ('whiteboard_window', 'whiteboard')):
            p.item(item).command(tool, 'EXIT', 'exit_' + tool)
        r = Run(p)
        self.assertEqual([s for _n, s in r.programs()], ['nil'] * 3)
        for tool in COMMANDS:
            self.assertEqual(r.frames['exit_' + tool], r.frames['before'])


class TheWhiteboard(unittest.TestCase):
    @staticmethod
    def write(text):
        def prepare(m):
            wb = K.call_class_method(m, 'simpos##coordinator', 'whiteboard', [K.Var()])[0][0]
            s = K.Str('')
            s.set_codes([10 if c == '\n' else K.Str(c).codes()[0] for c in text])
            m.reset()
            assert any(True for _ in m.solve_send(wb, 'write', [s, wb]))
        return prepare

    def test_shown_and_cleared(self):
        p = Plan().item('whiteboard')
        self.assertEqual(Run(p).columns('whiteboard_window'), [
            ['Command', '  clear', '  redisplay', '  EXIT'], ['Whiteboard', '(nothing)']])
        text = 'one\n\n' + 'x' * 70
        self.assertEqual(Run(p, self.write(text)).columns('whiteboard_window')[1],
                         ['Whiteboard', 'one', '', 'x' * 60, 'x' * 10])
        p.command('whiteboard_window', 'clear')
        self.assertEqual(Run(p, self.write(text)).columns('whiteboard_window')[1], ['Whiteboard', '(nothing)'])


class Live(unittest.TestCase):
    def test_login_flag(self):
        # tools/simpos.sh --login: the session starts at the login prompt
        import simpos_live as SL
        import tutorial
        import test_tutorial_me
        self.addCleanup(SL.TYPED_LOGIN.__setitem__, 0, False)
        got = []
        for on in (False, True):
            SL.TYPED_LOGIN[0] = on
            s = SL.make_session(SL.Screen(None))
            s.run(lambda: None)
            got.append(tutorial.frame_sha(s.dev.frame.rows)[:16])
        self.assertEqual(got[1], test_tutorial_me.FRAMES_ME['login_prompt'])
        self.assertNotEqual(got[0], got[1])


def pngs(out):
    import tutorial
    p = Plan().add('menu', MENU).program('debugger').program('spooler').item('user process list', 'list')
    p.row(2, 'debugger_chosen').op(1, 'suspended').item('process manipulator', 'manipulator')
    for k in range(3):
        p.command('process_manipulator', 'parent', 'parent')
    p.item('whiteboard')
    r = Run(p, TheWhiteboard.write('foldr(F, [X | Xs], Z)\nfrom To Whiteboard'))
    os.makedirs(out, exist_ok=True)
    for i, k in enumerate(('menu', 'list', 'debugger_chosen', 'suspended', 'parent', 'whiteboard')):
        tutorial.png(r.frames[k], os.path.join(out, 'simpos_process_tools_%d_%s.png' % (i + 1, k)))


if __name__ == '__main__':
    if sys.argv[1:2] == ['--png']:
        pngs(sys.argv[2])
    else:
        unittest.main()
