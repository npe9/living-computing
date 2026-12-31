"""REC-S20, Edips rebuilt from its design (TR-057 PDF p9, TR-087 PDF p8) and
its screens (TM-143 PDF p3, TM-126 PDF p6, TM-125 PDF p4): psi/edips.py,
psi/edips/program.esp, psi/readme/edips.md.

SCREENSHOT oracles, read back from our screen as text cells: the EDITOR
MENU's two columns of six (TM-143 p3), TM-126 p6's program, its mode line
and its two messages.  RECONSTRUCTED-FROM-MANUAL: the six categories of
token and the levels of operators (TR-087 p8).  The edits of the drive
(edips.TRIP) are checked as text after each step; what meta_ takes is
INFERENCE.  That a part goes with its separator, and that the target then
moves to the neighbour on that side (rightwards `1+2*3` -> `1+3`, target 3;
leftwards `1*3`, target 1), is PRINTED: TM-090 PDF p52 Fig. 1 (D), (E),
re-read on the page image 2026-12-30 (test_the_printed_deletions).

Injections, OBSERVED 2026-12-30 (tools/injections/edips.json, re-run by
tools/inject_run.py), 20 of 20 caught:
  separator_left: test_kill_takes_the_separator, test_the_printed_deletions, test_the_steps, test_the_text_at_the_end, test_undo_of_each_change
  meta_is_plain: test_run_and_undo, test_the_text_at_the_end
  any_gap_is_operator: test_kill_takes_the_separator, test_the_printed_deletions, test_the_text_at_the_end
  unmatched_raises: test_failsoft
  move_one_early: test_move
  grammar_ignored: test_a_user_grammar, test_kill_takes_the_separator, test_move, test_six_categories, test_the_printed_deletions, test_the_steps, test_the_text_at_the_end, test_tokens, test_undo_of_each_change, test_widening
  target_not_reversed: test_the_steps, test_the_target_is_reversed
  menu_columns: test_editor_menu
  old_file_written: test_messages, test_the_text_at_the_end
  yank_the_first: test_the_text_at_the_end
  band_shows_title: test_the_status_band
  macro_steps_apart: test_run_and_undo
  macro_ignored: test_run_and_undo
  undo_keeps_target: test_run_and_undo, test_the_printed_deletions, test_undo_of_each_change
  undo_counts_nothing: test_undo_of_each_change
  any_macro_order: test_reading
  macro_mode_allowed: test_reading
  no_target_after: test_the_printed_deletions, test_the_steps (the target set to None after a kill)
  never_leftwards: test_the_printed_deletions (the DEL key deletes rightwards)
  target_not_shifted: test_the_printed_deletions, test_the_steps, test_undo_of_each_change (the right neighbour's span not moved back by the deleted text)
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]

import edips as E             # noqa: E402

_RUN = {}


def setUpModule():
    import winfb
    winfb.MISSING_DRAWS.clear()
    import drawing as D
    sess, stop, frames = E.run()
    _RUN.update(stop=str(stop), frames=frames, missing=len(winfb.MISSING_DRAWS), text=sess.m.edips[1].text,
                saved=D.read_text(sess.m, D.home(sess.m) + '>denwa2.esp'),
                old=D.read_text(sess.m, D.home(sess.m) + '>denwa.esp'))


def screen(stage, x, y, cols, rows, pitch=16):
    import windev
    import winfb
    fr = winfb.Frame()
    fr.rows = list(_RUN['frames'][stage])
    return [windev.read_cells(fr, x, y + pitch * r, cols, 1)[0].rstrip() for r in range(rows)]


_AT = []


def pane(stage, rows=14):
    """the text pane's lines; a reversed cell reads as `?`; the pane's
    place is found once, where the program's text reads best"""
    if not _AT:
        _AT.append(max(((-sum(ln.count('?') for ln in screen('3_visit', x, y, 30, 4)), x, y)
                        for x in range(22, 34) for y in range(36, 52)))[1:])
    return screen(stage, *_AT[0], 61, rows)


def line(stage, x, y, n):
    return max((t for a in range(-2, 8) for b in range(-2, 8) for t in screen(stage, x + a, y + b, n, 1)),
               key=lambda t: sum(c not in ' ?' for c in t))


class Screens(unittest.TestCase):
    def test_end_without_boxes(self):
        self.assertIn('has ended', _RUN['stop'])
        self.assertEqual(_RUN['missing'], 0)

    def test_editor_menu(self):
        """TM-143 p3: its title and twelve items (visit_file read again at
        x4; `exit` is ours)"""
        self.assertEqual(line('2_menu', 262, 302, 11), 'EDITOR MENU')
        want = [['kill', 'meta_kill'], ['duplicate', 'meta_duplicate'], ['move', 'meta_move'],
                ['visit_file', 'write_file'], ['from_whiteboard', 'to_whiteboard'], ['yank(show_kill)', 'file_name']]
        for r, pair in enumerate(want):
            for c, s in enumerate(pair):
                x0 = (264, 450)[c]
                got = {t for x in range(x0, x0 + 80) for y in range(318 + 16 * r, 324 + 16 * r)
                       for t in screen('2_menu', x, y, len(s), 1)}
                self.assertIn(s, got)

    def test_the_program_on_the_screen(self):
        """TM-126 p6: the text, `EDIPS(string)[61,28] PATH`, `reading...`,
        `PATH >read end`"""
        got = pane('3_visit', 13)
        want = E.DENWA.split('\n')
        self.assertEqual(got[1:len(want)], want[1:])
        self.assertEqual(got[0][1:], want[0][1:])           # the cursor on the first letter
        self.assertEqual(line('3_visit', 26, 498, 48), 'EDIPS(string)[61,28] >sys>user>pmpsi>denwa.esp')
        self.assertEqual(line('3_visit', 26, 520, 10), 'reading...')
        self.assertEqual(line('3_visit', 26, 538, 36), '>sys>user>pmpsi>denwa.esp >read end')

    def test_the_status_band(self):
        """TM-125 p4 Fig. 2: the band's box holds the mode line"""
        self.assertEqual(line('3_visit', 306, 972, 38), 'EDIPS(string)[61,28] >sys>user>pmpsi>d')
        self.assertEqual(line('4_structure', 306, 972, 16), 'EDIPS(structure)')
        self.assertEqual(line('16_written', 306, 972, 13), 'EDIPS(string)')

    def test_the_target_is_reversed(self):
        ls = pane('4_structure', 4)
        self.assertEqual(ls[2][:9], ':??????(O')
        self.assertEqual(pane('5_wider', 4)[2][:20], '?' * 16 + ' :- ')


class Edits(unittest.TestCase):
    def test_the_steps(self):
        self.assertIn('stay(Obj,X,Y),', pane('6_duplicate')[2])
        self.assertEqual(pane('6_duplicate')[3], 'Y,N);')           # the longer line goes on
        # the conjunct after the one killed is the target, reversed (TM-090 p52)
        first, second = ':number(Obj,X,N) :- :stay(Obj,X,Y),', ':denwa(Obj,Y,N)'
        self.assertEqual(first + second + ';', E.DENWA.split('\n')[2])
        self.assertEqual(pane('7_kill')[2][1:], first[1:] + '?' * len(second) + ';')
        self.assertEqual(pane('8_move')[4], ':stay(Obj,X,X);')

    def test_the_text_at_the_end(self):
        want = """class denwa has
instance
:number(Obj,X,N) :- :stay(Obj,X,Y),:denwa(Obj,Y,N);
:stay(Obj,X,Z) :- :visit(Obj,X,Y),:stay(Obj,Y,Z);
:stay(Obj,X,X);
:visit();
:denwa(Obj,taro,taro);
:denwa(Obj,jiro,2222);
:denwa(Obj,saburo,3333);
% edips:stay(Obj,X,Y)

:stay(Obj,jiro,saburo);

end."""
        self.assertEqual(_RUN['text'], want)
        self.assertEqual(_RUN['saved'].rstrip('\n'), want)          # write_file, under the new name
        self.assertEqual(_RUN['old'].rstrip('\n'), E.DENWA)

    def test_messages(self):
        self.assertEqual(line('16_written', 26, 538, 38), '>sys>user>pmpsi>denwa2.esp >write end')
        self.assertEqual(line('17_no_file', 26, 538, 12), 'no such file')


def text(s, point, mode='structure', grammar=None):
    t = E.Text(61, 28, 1)
    t.text, t.mode = s, mode
    if grammar:
        t.grammar = E.Grammar(grammar)
    t.click(s.index(point))
    return t


class Customization(unittest.TestCase):
    """TR-057 p9: "customization with macro definition", "recovery"; their
    form OURS"""
    MACROS = """% my macros
macro(t, [wider, duplicate]).
macro(g, [meta_kill, "true"]).
macro(x, [move]).
macro(y, kill).
macro(w, [mode, "(a,b)", mode]).
"""

    def test_reading(self):
        # w's `mode` is a meta-command, which TM-090 p.53 bars from macros
        self.assertEqual(E.macros(self.MACROS), {20: ['wider', 'duplicate'], 7: ['meta_kill', ('put', 'true')]})

    def test_run_and_undo(self):
        """typed in the editor: a macro as a key, C-u for all of it"""
        import drawing as D
        keys = [('one', ['ctrlkey t', 'quiet']), ('undo', ['ctrlkey u', 'quiet']), ('two', ['ctrlkey g', 'quiet'])]
        old, E.TRIP = E.TRIP, E.TRIP[:4] + [('at', E.click(E.LINE3, 21))] + keys + [
            ('save', E.menu('file_name') + D.typed('m') + E.menu('write_file'))]
        try:
            sess, _s, _f = E.run(files={'denwa.esp': E.DENWA + '\n', 'edips.mac': self.MACROS})
        finally:
            E.TRIP = old
        t = sess.m.edips[1]
        want = E.DENWA.replace(':stay(Obj,X,Y),', ':true,')     # `:` is a level of its own
        self.assertEqual(t.text, want)
        self.assertEqual(len(t.undone), 1)
        t.undo()
        self.assertEqual(t.text, E.DENWA)

    def test_undo_of_each_change(self):
        t = text('f(a,b,c)', 'b')
        t.step(t.order, 'kill')
        t.step(t.key, 0x2378)                   # x typed: string mode, before the target c
        self.assertEqual((t.text, t.mode, t.target), ('f(a,xc)', 'string', None))
        t.step(t.order, 'kill')                 # no target: no change, nothing to take back
        self.assertEqual(len(t.undone), 2)
        t.undo()
        self.assertEqual(t.text, 'f(a,c)')
        t.undo()
        self.assertEqual((t.text, t.text[slice(*t.target)]), ('f(a,b,c)', 'b'))
        t.undo()
        self.assertEqual(t.text, 'f(a,b,c)')


class Transducer(unittest.TestCase):
    def test_six_categories(self):
        g = E.Grammar(E.GRAMMAR.replace('postfix().', 'postfix(!!).'))
        self.assertEqual([g.category(w) for w in ('foo', '#', ',', '!!', '(', '}')],
                         ['atom', 'prefix', 'infix', 'postfix', 'left', 'right'])

    def test_tokens(self):
        g = E.Grammar()
        self.assertEqual([w for _s, _e, w in g.tokens('X:=a%b\n16#"2341"+"a,b":-!,c')],
                         ['X', ':=', 'a', '16#"2341"', '+', '"a,b"', ':-', '!', ',', 'c'])

    def test_widening(self):
        """token, call, conjunct, body, clause: TR-057 p9's levels"""
        s = 'p(X) :- X = a+b*c, q(X); r;'
        t = text(s, 'b*')
        got = [s[slice(*t.target)]]
        for _ in range(6):
            t.click(s.index('b*'))
            got.append(s[slice(*t.target)])
        self.assertEqual(got, ['b', 'a+b*c', 'X = a+b*c', 'X = a+b*c, q(X)', 'p(X) :- X = a+b*c, q(X)', s, s])

    def test_kill_takes_the_separator(self):
        for s, at, want in (('f(a,b,c)', 'b', 'f(a,c)'), ('f(a,b,c)', 'c', 'f(a,b)'), ('f(a)', 'a)', 'f()'),
                            ('p :- a, b;', 'a', 'p :- b;'), ('class x has', 'x', 'class  has')):
            t = text(s, at)
            self.assertEqual((t.order('kill'), t.text), ('done', want))
            self.assertEqual(t.kills, [at[0]])

    def test_the_printed_deletions(self):
        """TM-090 PDF p52 Fig. 1: `1+2*3`, the target 2; deleted rightwards
        `1+3`, the target 3; leftwards `1*3`, the target 1; undone"""
        for delete, want, target in ((lambda t: t.order('kill'), '1+3', '3'), (lambda t: t.key(127), '1*3', '1')):
            t = text('1+2*3', '2')
            self.assertEqual(t.text[slice(*t.target)], '2')
            t.step(delete, t)
            self.assertEqual((t.text, t.text[slice(*t.target)]), (want, target))
            t.undo()
            self.assertEqual((t.text, t.text[slice(*t.target)]), ('1+2*3', '2'))
        t = text('f(a)', 'a)')              # no neighbour: no target
        t.order('kill')
        self.assertEqual((t.text, t.target), ('f()', None))

    def test_string_mode_kills_the_range(self):
        t = text('f(a,b,c)', 'b', 'string')
        self.assertEqual(t.order('kill'), 'none')
        t.target = (3, 5)
        t.order('kill')
        self.assertEqual((t.text, t.kills), ('f(a,c)', [',b']))

    def test_move(self):
        for s, at, to, want in (('f(a,b,c)', 'a', 'c', 'f(b,c,a)'), ('f(a,b,c)', 'c', 'a', 'f(a,c,b)'),
                                ('f(a,b,c)', 'b', 'b', 'f(a,b,c)'), ('f(a,b,c)', 'a', 'b', 'f(b,a,c)'),
                                ('a;\nb;\nc;', 'a', 'b', 'b;\na;\nc;')):
            t = text(s, at)
            self.assertEqual(t.order('move'), 'where')
            t.move_to(s.index(to))
            self.assertEqual(t.text, want)
            if at != to:
                self.assertEqual(t.text[slice(*t.target)], at)

    def test_failsoft(self):
        """unmatched parentheses are atoms, never an error"""
        for s in ('f(a,b', 'a)b', '([)]', '', ':-', ',,', '((((', '"open', "it's"):
            n = E.parse(E.Grammar(), s)
            self.assertEqual((n.s, n.e), (0, len(s)))

    def test_nested_ranges(self):
        """every part lies in its whole, in order (TM-126's program)"""
        def walk(n):
            p = n.s
            for k in n.kids:
                self.assertTrue(p <= k.s < k.e <= n.e)
                p = k.e
                walk(k)
        walk(E.parse(E.Grammar(), E.DENWA))

    def test_a_user_grammar(self):
        """TR-057 p9: other structures, by a grammar the user gives"""
        t = text('begin x ; y end', 'x', grammar='level(;).\nparentheses(begin end).\n')
        t.click(t.text.index('x'))
        self.assertEqual(t.text[slice(*t.target)], 'begin x ; y end')
        self.assertRaises(ValueError, E.Grammar, 'levle(;).')


if __name__ == '__main__':
    unittest.main()
