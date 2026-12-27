#!/usr/bin/env python3
"""Pmacs's further commands (2026-12-26): psi/standin/as_pmacs_commands.esp,
docs/simpos/subsystems/pmacs.md §9.7.  OURS.

    python3 -I psi/test_pmacs_commands.py [-k NAME]

Each case types the keys in the `feat` window of psi/test_pmacs.py (its
text FEAT_TEXT, its second buffer `other`) and reads the text, the point,
the mark or the echo line.  The commands are Emacs's, INFERENCE.

Injections: tools/injections/pmacs_commands.json (observed sets there and
in pmacs.md §9.7).
"""
import fnmatch
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import test_pmacs as TP  # noqa: E402
from test_pmacs import (FEAT_TEXT, ESC, C_AT, C_A, C_E, C_F, C_G, C_N, C_Q, C_U, C_V, C_X,  # noqa: E402
                        C_Y, C_B, RET, DEL)

C_D, C_H, C_J, C_K, C_O, C_R, C_T, C_W, TAB = 4, 8, 10, 11, 15, 18, 20, 23, 9


def load_tests(loader, tests, pattern):
    pats = loader.testNamePatterns
    return unittest.TestSuite(
        PmacsCommands(n) for n in sorted(PmacsCommands.__dict__) if n.startswith('test_')
        and (not pats or any(fnmatch.fnmatchcase(__name__ + '.PmacsCommands.' + n, p) for p in pats)))


class PmacsCommands(TP.PmacsFeatures):

    def after(self, *keys):
        """(text, point, mark, echo line) after KEYS"""
        m, fr = self.feat(*keys)
        self.m = m
        return self.pm_state(m) + (self.pm_echo(m, fr),)

    def lines(self, *keys):
        return self.after(*keys)[0].split('\n')

    # by character
    def test_open_line(self):
        t, p, _, _ = self.after(C_F, C_O)
        self.assertEqual((t[:5], p), ('f\noo ', 1))

    def test_newline_and_indent(self):
        t, p, _, _ = self.after('  ', C_J, 'X')
        self.assertEqual((t[:9], p), ('  \n  Xfoo', 6))

    def test_tab(self):
        t, p, _, _ = self.after(C_F, TAB, 'X')
        self.assertEqual((t[:11], p), ('f       Xoo', 9))

    def test_transpose_characters(self):
        t, p, _, _ = self.after(*[C_F] * 4 + [C_T])
        self.assertEqual((t[:7], p), ('foob ar', 5))
        # at a line's end, the two before the point
        t, p, _, _ = self.after(C_E, C_T)
        self.assertEqual((t.split('\n')[0][-3:], p), ('%c ', len(FEAT_TEXT[0])))
        # at the text's start there is no pair
        self.assertEqual(self.after(C_T)[:2], (self.TEXT, 0))

    def test_quoted_insert(self):
        t, p, _, _ = self.after(C_Q, 'x', C_Q, C_J)
        self.assertEqual((t[:5], p), ('x\nfoo', 2))
        # a control code (no glyph) is refused
        self.assertEqual(self.after(C_Q, C_A)[0], self.TEXT)

    def test_insert_parentheses(self):
        self.assertEqual(self.after(ESC, '(', 'a')[0][:6], '(a)foo')

    # blanks and lines
    def test_just_one_space(self):
        t, p, _, _ = self.after(*[C_F] * 29 + [ESC, ' '])
        self.assertEqual((t.split('\n')[0], p), (FEAT_TEXT[0].replace('  ', ' '), 29))
        t, p, _, _ = self.after(*[C_F] * 29 + self.mx('delete_horizontal_space'))
        self.assertEqual((t.split('\n')[0], p), (FEAT_TEXT[0].replace('  ', ''), 28))

    def test_back_to_indentation(self):
        self.assertEqual(self.after('   ', C_E, ESC, 'm')[1], 3)

    def test_delete_indentation(self):
        t, p, _, _ = self.after(C_N, '  ', ESC, '^')
        self.assertEqual((t.split('\n')[0], p), (FEAT_TEXT[0] + ' ' + FEAT_TEXT[1], len(FEAT_TEXT[0])))

    def test_delete_blank_lines(self):
        # alone: taken out; three: one left; from a line of text: all
        self.assertEqual(self.lines(C_N, C_N, C_X, C_O), FEAT_TEXT[:2] + FEAT_TEXT[3:])
        self.assertEqual(self.lines(C_N, C_N, C_O, C_O, C_N, C_X, C_O), FEAT_TEXT)
        self.assertEqual(self.lines(C_N, C_X, C_O), FEAT_TEXT[:2] + FEAT_TEXT[3:])

    def test_transpose_lines(self):
        t, p, _, _ = self.after(C_N, C_F, C_X, C_T)
        self.assertEqual((t.split('\n')[:3], p), ([FEAT_TEXT[1], FEAT_TEXT[0], ''], self.pos(2)))

    def test_goto_line(self):
        self.assertEqual(self.after(C_F, ESC, 'g', '4', RET)[1], self.pos(3))
        self.assertEqual(self.after(ESC, 'g', '99', RET)[1], self.pos(4))

    # words, sentences, brackets, terms
    def test_transpose_words(self):
        t, p, _, _ = self.after(*[C_F] * 3 + [ESC, 't'])
        self.assertEqual((t[:8], p), ('bar foo ', 7))
        # no word before: nothing changes, the point stays
        self.assertEqual(self.after(ESC, 't')[:2], (self.TEXT, 0))

    def test_transpose_sexps(self):
        t, p, _, _ = self.after(*[C_F] * 7 + [ESC, C_T])
        self.assertEqual((t[:24], p), ('foo (baz [qux] {x}) bar ', 23))

    def test_kill_sentence(self):
        t, p, _, _ = self.after(C_N, ESC, 'k')
        self.assertEqual((t.split('\n')[1], p), (FEAT_TEXT[1][12:], self.pos(1)))
        t, p, _, _ = self.after(C_N, C_E, C_X, DEL)
        self.assertEqual(t.split('\n')[1], 'Hello world. Second one? ')

    def test_kill_sexp_and_paragraph(self):
        t = self.after(*[C_F] * 8 + [ESC, C_K])[0]
        self.assertEqual(t[:12], 'foo bar  end')
        self.assertEqual(self.after(*self.mx('kill_paragraph'))[0], '\n'.join(FEAT_TEXT[2:]))

    def test_zap_to_char(self):
        self.assertEqual(self.after(ESC, 'z', 'b')[0][:3], 'ar ')

    def test_append_next_kill(self):
        # `foo` and ` bar` killed apart, the second appended: one yank
        t = self.after(ESC, 'd', ESC, C_W, ESC, 'd', C_E, C_Y)[0]
        self.assertEqual(t.split('\n')[0], FEAT_TEXT[0][7:] + 'foo bar')
        # without it the yank is the last alone; and the flag is used once
        t = self.after(ESC, 'd', ESC, 'd', C_E, C_Y)[0]
        self.assertEqual(t.split('\n')[0], FEAT_TEXT[0][7:] + ' bar')
        t = self.after(ESC, 'd', ESC, C_W, ESC, 'd', ESC, 'd', C_E, C_Y)[0]
        self.assertTrue(t.split('\n')[0].endswith('% c (baz'), t)

    def test_yank_pop(self):
        t, p, _, _ = self.after(ESC, 'd', ESC, 'd', C_E, C_Y, ESC, 'y')
        self.assertEqual(t.split('\n')[0], FEAT_TEXT[0][7:] + 'foo')
        t = self.after(ESC, 'd', ESC, 'd', C_E, C_Y, ESC, 'y', ESC, 'y')[0]
        self.assertEqual(t.split('\n')[0], FEAT_TEXT[0][7:] + ' bar')
        # not after a yank: nothing
        t = self.after(ESC, 'd', ESC, 'd', ESC, 'y')[0]
        self.assertEqual(t, self.TEXT[7:])

    def test_marks(self):
        self.assertEqual(self.after(ESC, '@')[1:3], (0, 3))
        self.assertEqual(self.after(*[C_F] * 8 + [ESC, C_AT])[1:3], (8, 23))
        self.assertEqual(self.after(ESC, '>', ESC, 'h')[1:3], (self.pos(2), len(self.TEXT)))

    TERMS = ['a :- b.', RET, 'c :- d,', RET, 'e.', RET, 'f.', RET]

    def test_terms(self):
        # typed at the start, the point on `f.`'s next line
        self.assertEqual(self.after(*self.TERMS + [ESC, C_A])[1], 19)
        self.assertEqual(self.after(*self.TERMS + [ESC, C_A, ESC, C_A])[1], 8)
        self.assertEqual(self.after(*self.TERMS + [ESC, C_A, ESC, C_A, ESC, C_A])[1], 0)
        self.assertEqual(self.after(*self.TERMS + [ESC, '<', ESC, C_E])[1], 7)
        self.assertEqual(self.after(*self.TERMS + [ESC, '<', ESC, C_E, ESC, C_E])[1], 18)
        # two terms on a line, a comment line after: the later term's start
        self.assertEqual(self.after('a. b.', RET, '% c % d', RET, ESC, C_A)[1], 3)
        _, p, k, _ = self.after(*self.TERMS + [ESC, '<', C_N, C_N, ESC, C_H])
        self.assertEqual(p, 8)
        self.assertGreaterEqual(k, 18)

    def test_lists(self):
        self.assertEqual(self.after(*[C_F] * 15 + [ESC, C_U])[1], 13)
        self.assertEqual(self.after(*[C_F] * 19 + [ESC, C_U])[1], 8)
        self.assertEqual(self.after(ESC, C_D)[1], 9)

    # replacing
    def test_replace_string(self):
        t, _, _, e = self.after(*self.mx('replace_string', 'o', 'QQ'))
        self.assertEqual((t, e), (self.TEXT.replace('o', 'QQ'), 'Replaced 7 occurrences'))
        # from the point on; an empty new string takes the old out
        t = self.after(C_N, *self.mx('replace_string', 'o', ''))[0]
        self.assertEqual(t, FEAT_TEXT[0] + '\n' + '\n'.join(FEAT_TEXT[1:]).replace('o', ''))

    def test_query_replace(self):
        # yes, no, then all the rest
        t, _, _, e = self.after(ESC, '%', 'o', RET, 'Q', RET, 'y', 'n', '!')
        want = self.TEXT.replace('o', 'Q')
        self.assertEqual((t, e), ('fQo' + want[3:], 'Replaced 6 occurrences'))
        # `.` replaces one and ends; q ends
        self.assertEqual(self.after(ESC, '%', 'o', RET, 'Q', RET, '.')[0], 'fQo' + self.TEXT[3:])
        self.assertEqual(self.after(ESC, '%', 'o', RET, 'Q', RET, 'q')[0], self.TEXT)
        self.assertEqual(self.after(ESC, '%', 'o', RET, 'Q', RET)[3], 'Query replacing o with Q:')

    # buffers and files
    def names(self, m):
        pool = K.resolve(m.get_slot(K.ClassRef('simpos##editor_text_buffer'), 'pool'))
        return pool

    def buffer_name(self):
        return K.resolve(self.m.get_slot(self.buffer(self.m), 'name')).text

    def test_switch_and_kill_buffer(self):
        t = self.after(*self.mx('switch_to_buffer', 'other'))[0]
        self.assertEqual((t, self.buffer_name()), ('other text', 'other'))
        t = self.after(*self.mx('switch_to_buffer', 'fresh') + ['abc'])[0]
        self.assertEqual((t, self.buffer_name()), ('abc', 'fresh'))
        # C-x b: the name asked for, the next buffer its default
        t, _, _, e = self.after(C_X, 'b')
        self.assertRegex(e, r'^Switch to buffer\(\w+\):$')
        self.assertEqual(self.after(C_X, 'b', 'other', RET)[0], 'other text')
        d = e[len('Switch to buffer('):-2]
        self.after(C_X, 'b', RET)
        self.assertEqual(self.buffer_name(), d)
        # the one shown killed: another shown, and its name is free
        self.after(C_X, 'k', RET)
        self.assertNotEqual(self.buffer_name(), 'feat')
        t = self.after(C_X, 'k', RET, *self.mx('switch_to_buffer', 'feat'))[0]
        self.assertEqual(t, '')
        # another named: this one stays shown
        t = self.after(C_X, 'k', 'other', RET, *self.mx('insert_buffer', 'other'))[0]
        self.assertEqual((t, self.buffer_name()), (self.TEXT, 'feat'))

    def test_insert_and_rename_buffer(self):
        t, p, k, _ = self.after(*self.mx('insert_buffer', 'other'))
        self.assertEqual((t, p, k), ('other text' + self.TEXT, 0, 10))
        self.after(*self.mx('rename_buffer', 'mine'))
        self.assertEqual(self.buffer_name(), 'mine')
        self.after(*self.mx('rename_buffer', 'other'))
        self.assertEqual(self.buffer_name(), 'feat')

    FILE = 'me:boot.init'

    def file_text(self):
        import simpos_fs as FS
        f = self.m10_node(self.m, FS.ME + '>boot.init')
        return FS.text_of(K.deref(self.m.get_slot(f, 'contents')).codes())

    def test_insert_file(self):
        t, p, k, _ = self.after(C_X, 'i', self.FILE, RET)
        inside = self.file_text()
        self.assertTrue(inside)
        self.assertEqual((t, p, k), (inside + self.TEXT, 0, len(inside)))

    def test_find_file_read_only(self):
        t, _, _, e = self.after(C_X, C_R, self.FILE, RET, 'x', C_O)
        self.assertEqual((t, e), (self.file_text(), 'Buffer is read-only'))

    def test_revert_buffer(self):
        keys = [C_X, C_F, self.FILE, RET, 'xyz'] + self.mx('revert_buffer')
        t = self.after(*keys + ['yes', RET])[0]
        self.assertEqual(t, self.file_text())
        t = self.after(*keys + ['no', RET])[0]
        self.assertEqual(t, 'xyz' + self.file_text())

    def test_write_region(self):
        import simpos_fs as FS
        self.after(ESC, '@', *self.mx('write_region', 'me:reg.txt'))
        f = self.m10_node(self.m, FS.ME + '>reg.txt')
        self.assertEqual(FS.text_of(K.deref(self.m.get_slot(f, 'contents')).codes()), 'foo')
        self.assertEqual(self.buffer_name(), 'feat')

    def test_print_buffer(self):
        # the text spooled as a job named after the buffer, and printed when
        # nothing else happens (psi/readme/spooler.md; it stayed in the queue
        # until 2026-12-27)
        import simpos_fs as FS
        self.assertEqual(self.after(*self.mx('print_buffer'))[3], 'Printed')
        got = {FS.text_of(K.deref(K.deref(e).args[0]).codes()):
               FS.text_of(K.deref(self.m.get_slot(K.deref(K.deref(e).args[1]), 'contents')).codes())
               for d in ('>sys>spool', '>sys>printer')
               for e in self._walk(self.m.get_slot(self.m10_node(self.m, d), 'entries'))}
        self.assertEqual({k: v.rstrip('\n') for k, v in got.items()},
                         {'feat': self.TEXT, 'management.file': 'mode spool'})

    def test_not_modified(self):
        self.after('x')
        self.assertEqual(self.m.get_slot(self.buffer(self.m), 'modified'), 1)
        self.after('x', ESC, '~')
        self.assertEqual(self.m.get_slot(self.buffer(self.m), 'modified'), 0)

    # views
    def test_delete_window(self):
        # the lower view shows `other`; C-x 0 in it leaves the upper one
        keys = [C_X, '2', C_X, 'o'] + self.mx('switch_to_buffer', 'other')
        self.after(*keys)
        self.assertEqual((self.m.get_slot(self.m10_window(self.m), 'views'), self.buffer_name()), (2, 'other'))
        self.after(*keys + [C_X, '0'])
        self.assertEqual((self.m.get_slot(self.m10_window(self.m), 'views'), self.buffer_name()), (1, 'feat'))

    def test_scroll_other_window(self):
        # the lower view on `other` with thirty lines typed, its point at
        # the start; from the upper view it goes a page on, and the upper
        # view stays the active one
        keys = ([C_X, '2', C_X, 'o'] + self.mx('switch_to_buffer', 'other')
                + [RET] * 30 + [ESC, '<', C_X, 'o', ESC, C_V])
        self.after(*keys)
        self.assertEqual(self.buffer_name(), 'feat')
        o = self.m.get_slot(self.m10_window(self.m), 'other')
        self.assertGreater(self.m.get_slot(o, 'point'), 0)

    def test_move_to_window_line(self):
        t, p, _, _ = self.after(*[RET] * 30 + [ESC, '<', ESC, 'r'])
        self.assertTrue(3 <= p <= 15, p)

    # the echo line
    def test_told(self):
        self.assertEqual(self.after(C_N, C_F, C_F, C_X, '=')[3],
                         'point=%d of %d line 2 column 2' % (self.pos(1, 2), len(self.TEXT)))
        self.assertEqual(self.after(C_N, C_N, *self.mx('what_line'))[3], 'Line 3')
        self.assertEqual(self.after(C_AT, C_N, C_N, ESC, '=')[3],
                         'Region has 2 lines, %d characters' % self.pos(2))
        self.assertEqual(self.after(C_G)[3], 'Quit')

    def test_describe_key(self):
        self.assertEqual(self.after(*self.mx('describe_key') + [C_K])[3], 'runs the command kill_line')
        self.assertEqual(self.after(*self.mx('describe_key') + [C_X, 'k'])[3], 'runs the command kill_buffer')
        self.assertEqual(self.after(*self.mx('describe_key') + ['a'])[3], 'runs the command self_insert')

    # arguments
    def test_universal_argument(self):
        self.assertEqual(self.after(C_U, C_F)[1], 4)
        self.assertEqual(self.after(C_U, C_U, C_F)[1], 16)
        self.assertEqual(self.after(C_U, '12', C_F)[1], 12)
        self.assertEqual(self.after(ESC, '1', '2', C_F)[1], 12)
        self.assertEqual(self.after(ESC, '3', 'z')[0][:4], 'zzzf')
        self.assertEqual(self.after(C_U, '2', ESC, 'd')[0], self.TEXT[7:])
        self.assertEqual(self.after(C_U, '3', C_U, '1')[0][:4], '111f')

    def test_set_comment_column(self):
        # C-x ; at column 40 of a longer line; ESC ; then goes there
        t = self.after(' ' * 40, C_X, ';', C_N, ESC, ';')[0]
        self.assertEqual(t.split('\n')[1], FEAT_TEXT[1].ljust(40) + '% ')

    def test_read_only_kept(self):
        # C-x C-q: the text is not changed by these commands
        self.assertEqual(self.after(C_X, C_Q, C_T, C_O, TAB, ESC, 't')[0], self.TEXT)


if __name__ == '__main__':
    unittest.main()
