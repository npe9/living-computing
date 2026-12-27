#!/usr/bin/env python3
"""The Coordinator of TR-061 (RCN-coordinator): psi/coordinator.py,
psi/coordinator/*.esp, the hooks in standin/coordinator.esp;
psi/readme/coordinator.md.  OURS.

    python3 -I psi/test_coordinator.py      (about 6 s)

The printed table (TR-061 PDF p13 Fig. 2) against docs' transcription and,
asked key by key, against the page; the classes of Fig. 1 and their
natures; the drive coordinator.session(): the page's own example (an object
from the interpreter to the whiteboard, edited, executed), then the eleven
meta-commands, their effects read from the windows and the processes.

Injections: tools/injections/coordinator.json (re-run by
tools/inject_run.py).
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import coordinator as C  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402

# TR-061 PDF p13 Fig. 2: key, command, meaning, in the page's order
FIG_2 = [('control#"k"', 'kill', 'kill'), ('control#"l"', 'lull', 'lull'), ('control#"a"', 'arouse', 'arouse'),
         ('control#"s"', 'status', 'status'), ('mouse#l', 'visit', 'visit'), ('control#"m"', 'memorize', 'memorize'),
         ('control#"b"', 'broadcast', 'broadcast'), ('control#"v"', 'remember', 'remember'),
         ('control#"s"', 'invoke_system_menu', 'invoke system menu'),
         ('mouse#rr', 'invoke_system_menu', 'invoke system menu'), ('control#"r"', 'read', 'read whiteboard'),
         ('control#"w"', 'write', 'write whiteboard')]
# Fig. 1: a class and what it is-a
FIG_1 = {'coordinator': None, 'e_process': ['simpos##process'], 'e_program': ['with_goal_demon', 'e_program_core'],
         'e_program_core': ['simpos##as_program'], 'e_port': ['inter_process_port'],
         'inter_process_port': ['simpos##port'], 'e_window': ['simpos##debugger_window'],
         'translation_table': ['default_translation_table'], 'help_info_dictionary': ['simpos##list_index'],
         'e_process_pool': ['simpos##list_index']}

_RUN = {}


def text(t):
    t = K.deref(t)
    return FS.text_of(t.codes()) if isinstance(t, K.Str) else t


def items(t):
    out, t = [], K.deref(t)
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


def history(m, w):
    """a window's text: its history, a line at each putl or RETURN"""
    out, cur = [], ''
    for x in reversed(items(m.get_slot(w, 'history'))):
        cur += text(x) if isinstance(x, K.Str) else ''
        out.append(cur)
        cur = ''
    return out


def session():
    if not _RUN:
        import winfb
        winfb.MISSING_DRAWS.clear()
        sess, stop, frames = C.run()
        m = sess.m
        pool = K.deref(m.get_slot(K.ClassRef(C.PACKAGE + '##e_process_pool'), 'pool'))
        _RUN.update(m=m, stop=stop, frames=frames, pool=pool, missing=dict(winfb.MISSING_DRAWS),
                    said=history(m, m.get_slot(pool, 'window')))
    return _RUN


def screen(stage, x, y, cols, rows):
    """text cells of the frame at STAGE, from the place within 6 dots of
    (X, Y) that reads the most characters"""
    import windev
    import winfb
    fr = winfb.Frame()
    fr.rows = list(session()['frames'][stage])
    reads = [windev.read_cells(fr, xx, yy, cols, rows) for xx in range(x, x + 6) for yy in range(y, y + 6)]
    best = max(reads, key=lambda r: sum(c not in ' ?' for ln in r for c in ln))
    return [ln.rstrip(' ?') for ln in best]


class Printed(unittest.TestCase):
    def source(self):
        with open(os.path.join(C.SRC, 'experts.esp')) as fh:
            s = fh.read()
        return s[s.index('class default_translation_table'):s.index('% Fig. 1: translation_table')]

    def test_table_rows(self):
        got = re.findall(r':look_up\(Table, Window, ([^,]+), #coordinator,\s*\{(\w+), [^}]*\}, "([^"]+)"\)',
                         self.source())
        self.assertEqual(got, FIG_2)
        self.assertIn(':look_up(Table, Window, X, Port, X, "send character as it is") :- !;', self.source())

    def look_up(self, cls, code):
        m = session()['m']
        m.reset()
        t = K.make_instance(m, C.PACKAGE + '##' + cls)
        w = K.deref(m.get_slot(items(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))[0], 'number'))
        self.assertIsNotNone(w)
        port, con, mean = K.Var(), K.Var(), K.Var()
        # a window with an expert: the pool's own maker is not needed, any
        # e_window answers get_e_process/2
        win = K.make_instance(m, C.PACKAGE + '##e_window')
        for _ in m.solve_send(t, 'look_up', [win, code, port, con, mean, t]):
            c = K.deref(con)
            return (K.deref(c.args[0]).name if isinstance(c, K.Vec) else c), text(mean)

    def test_table_answers(self):
        def ctl(c):
            return ord(c.upper()) & 0x1f
        for key, command, meaning in FIG_2:
            if command == 'invoke_system_menu' and key.startswith('control'):
                continue            # shadowed by status on the page itself
            code = K.Atom(key) if key.startswith('mouse') else ctl(key[9])
            self.assertEqual(self.look_up('default_translation_table', code), (command, meaning), key)
        self.assertEqual(self.look_up('default_translation_table', ctl('s'))[0], 'status')
        self.assertEqual(self.look_up('default_translation_table', 0x2341), (0x2341, 'send character as it is'))
        # ours: RETURN, which has C-m's code here, stays a character
        self.assertEqual(self.look_up('translation_table', 13), (13, 'send character as it is'))
        self.assertEqual(self.look_up('translation_table', ctl('n')), ('memorize', 'memorize'))
        self.assertEqual(self.look_up('translation_table', ctl('k')), ('kill', 'kill'))

    def test_figure_1(self):
        with open(os.path.join(C.SRC, 'experts.esp')) as fh:
            s = fh.read()
        for c, natures in FIG_1.items():
            if natures is None:
                continue
            m = re.search(r'^class %s has\s+nature ([^;]+);' % c, s, re.M)
            self.assertTrue(m, c)
            self.assertEqual([x.strip() for x in m.group(1).split(',')], natures, c)


class Session(unittest.TestCase):
    def test_whiteboard_example(self):
        # PDF p7: interpreter -> whiteboard -> editor -> interpreter
        one = screen('4_executed', 42, 78, 40, 10)
        self.assertIn('= 42', one)
        self.assertIn('= 52', one)
        self.assertLess(one.index('?- program: 12+40'), one.index('= 52'))

    def test_said(self):
        said = session()['said']
        self.assertEqual(said[:10], [
            'interpreter_1 lulled', 'interpreter_1 : lulled', 'broadcast to 1 interpreter: wake',
            'interpreter_1 is lulled: arouse it first',
            'editor_2 : waiting for input', 'interpreter_1 aroused', 'interpreter_1 : waiting for input',
            'interpreter_1 memorized', 'editor_2 memorized', 'broadcast to 2 editor: second'])

    def test_lulled_does_not_run_then_does(self):
        before = screen('5_lulled', 42, 78, 40, 10)
        self.assertNotIn('?- message: wake', before)
        after = screen('6_aroused', 42, 78, 40, 10)
        self.assertIn('?- message: wake', after)
        self.assertIn('= 2', after)

    def test_remember_goes_back(self):
        # C-v from editor_2 visits interpreter_1 (5-7 is typed there), C-v
        # again editor_2
        self.assertIn('= -2', screen('7_remember', 42, 78, 40, 10))
        self.assertIn('edit> #', screen('7_remember', 642, 78, 40, 10))       # the cursor

    def test_broadcast(self):
        self.assertIn('edit> found: second', screen('8_broadcast', 642, 78, 40, 10))
        self.assertIn('edit> not found: second', screen('8_broadcast', 42, 268, 40, 10))
        self.assertNotIn('message: second', ' '.join(screen('8_broadcast', 42, 78, 40, 10)))

    def test_help(self):
        said = session()['said']
        i = said.index('editor_3 keys:')
        keys = said[i + 1:i + 12]
        self.assertEqual(keys, ['   C-A  arouse', '   C-B  broadcast', '   C-K  kill', '   C-L  lull',
                                '   C-N  memorize', '   C-O  help', '   C-R  read whiteboard', '   C-S  status',
                                '   C-V  remember', '   C-W  write whiteboard', '   exit  end this expert'])

    def test_kill_and_end(self):
        # C-k ended editor_3; `exit` ended editor_2 by its goal's demon;
        # interpreter_1 is left, and its process
        r = session()
        m = r['m']
        m.reset()
        v = K.Var()
        for _ in m.solve_send(r['pool'], 'experts', [v, r['pool']]):
            left = items(v)
            break
        self.assertEqual([text(m.get_slot(e, 'e_name')) for e in left], ['interpreter_1'])
        self.assertEqual(r['said'][-1], 'editor_3 killed')
        names = [text(m.get_slot(w, 'title')) for w in
                 items(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))]
        self.assertEqual(sorted(names), ['coordinator', 'interpreter_1'])

    def test_change_table(self):
        # PDF p9: the key-command table changed during execution
        m = session()['m']
        m.reset()
        w = K.make_instance(m, C.PACKAGE + '##e_window')
        t = K.make_instance(m, C.PACKAGE + '##default_translation_table')
        for _ in m.solve_send(w, 'change_key_command_table', [t, w]):
            break
        self.assertIs(K.deref(m.get_slot(w, 'table')), t)

    def test_no_missing_glyph(self):
        self.assertEqual(session()['missing'], {})


if __name__ == '__main__':
    unittest.main()
