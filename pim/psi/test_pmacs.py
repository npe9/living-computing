#!/usr/bin/env python3
"""Pmacs's documented features on the stand-ins (2026-12-11).  OURS.

    python3 -I psi/test_pmacs.py       (about 3 minutes; each case boots
                                        the PSI side and logs in, as the
                                        window M10 tests do)

The feature table is docs/simpos/subsystems/pmacs.md §9: every
capability the held documents give Pmacs (IPSJ 114007, the CIL manual's
PMACS command list cil man/editor.tex:60-127, chal INSTALL, the KWIC
manuals, the held call sites), each with its source, its label and the
test here that drives it.  Each case runs a Pmacs window from the system
menu, as test_espc.py's Window M10 tests do (their harness, pmacs_run),
and types its keys; the window is either the held exshow's (a file
visited, for the file commands) or `feat`, an OURS harness: a
pmacs_window whose editor is m10_feat_editor, a pmacs_standard_editor
heir that adds one command, IPSJ 114007 §5's keyboard-macro example as a
PROGRAM MACRO (Fig. 3: the user's editor object with an added command),
on a buffer `feat` holding FEAT_TEXT, and a second buffer `other`.

Injections, OBSERVED 2026-12-11 (pim-inject-run,
tools/injections/pmacs_features.json): see that file and pmacs.md §9.4;
each planted bug fails the case named for it and no other case here.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import test_espc  # noqa: E402

FEAT_TEXT = ['foo bar (baz [qux] {x}) end.  % c',
             'Hello world. Second one? Third!',
             '',
             'para two',
             'last line']

FEAT_HARNESS = """class m10_feat_editor has
nature pmacs_standard_editor;
instance
% IPSJ 114007 §5's keyboard-macro example (the line's end, `.`, the next
% line) as a program macro: a command of the user's own editor (Fig. 3)
:command(Editor, pf#1, dot_line);
:dot_line(Editor) :- :end_of_line(Editor), :insert(Editor, #"."), :next_line(Editor);
end.
class m10_feat has
nature as_program;
instance
:goal(P) :-
    :create(#pmacs_window, [editor(#m10_feat_editor), title("feat"),
                            size(500, 250), position(100, 100)], W),
    :create(#editor_text_buffer, B2, "other", 0),
    :insert_string(B2, "other text"),
    :create(#editor_text_buffer, B, "feat", 0),
@LINES@,
    :move_to_first(B),
    :set_input_buffer(W, B), :activate(W),
    :get_interpreter(W, I), :command_interpret(I);
end.""".replace('@LINES@', ',\n'.join(
    ('    :insert_string(B, "%s"), :insert_code(B, key#lf)' % line if i < len(FEAT_TEXT) - 1
     else '    :insert_string(B, "%s")' % line)
    for i, line in enumerate(FEAT_TEXT)))

ESC, C_AT, C_A, C_E, C_F, C_G, C_N, C_Q, C_R, C_S, C_U, C_V, C_X, C_Y, C_B, C_L, C_Z = (
    27, 0, 1, 5, 6, 7, 14, 17, 18, 19, 21, 22, 24, 25, 2, 12, 26)
RET, DEL = 13, 127
PF1, PF2 = 0x8101, 0x8102


def load_tests(loader, tests, pattern):
    # only the cases defined here, not the Window cases this class inherits
    return unittest.TestSuite(PmacsFeatures(n) for n in sorted(PmacsFeatures.__dict__)
                              if n.startswith('test_'))


class PmacsFeatures(test_espc.Window):
    M10_HARNESS = dict(test_espc.Window.M10_HARNESS, feat=('exshow', FEAT_HARNESS))
    TEXT = '\n'.join(FEAT_TEXT)

    # -- helpers ---------------------------------------------------------
    def k(self, *xs):
        # keys: integers are key codes, strings are typed character by character
        out = []
        for x in xs:
            if isinstance(x, str):
                out += self.m10_keys(x)
            else:
                out.append(self.m10_key(x))
        return out

    def feat(self, *xs):
        m, fr, stop = self.pmacs_run('feat', self.k(*xs))
        return m, fr

    def mx(self, name, *answers):
        # M-x NAME RET, then each answer RET
        keys = [ESC, 'x', name, RET]
        for a in answers:
            keys += [a, RET]
        return keys

    def editor(self, m):
        return K.deref(m.get_slot(self.m10_window(m), 'editor'))

    def buffer(self, m):
        return m.get_slot(m.get_slot(self.m10_window(m), 'interpreter'), 'buffer')

    def mode_line(self, m, fr):
        # the rows: the text, the mode line, the two-row echo area (P2)
        rows, _rev = self.m10_rows(m, fr)
        return rows[-3]

    @staticmethod
    def pos(line, col=0):
        # the position of column COL of FEAT_TEXT's line LINE
        return sum(len(x) + 1 for x in FEAT_TEXT[:line]) + col

    # -- §9 row W: words, sentences, paragraphs --------------------------
    def test_word_moves(self):
        # ESC f twice: past `foo`, past `bar`; ESC b: back to `bar`'s start
        m, fr = self.feat(ESC, 'f', ESC, 'f')
        self.assertEqual(self.pm_state(m)[1], 7)
        m, fr = self.feat(ESC, 'f', ESC, 'f', ESC, 'b')
        self.assertEqual(self.pm_state(m)[1], 4)

    def test_word_kills(self):
        # ESC d kills `foo` into the yank buffer (C-y puts it back); ESC DEL
        # after `bar` kills `bar`
        m, fr = self.feat(ESC, 'd')
        text, point, _ = self.pm_state(m)
        self.assertEqual((text.split('\n')[0], point), (FEAT_TEXT[0][3:], 0))
        m, fr = self.feat(ESC, 'd', C_Y)
        self.assertEqual(self.pm_state(m)[:2], (self.TEXT, 3))
        m, fr = self.feat(ESC, 'f', ESC, 'f', ESC, DEL)
        text, point, _ = self.pm_state(m)
        self.assertEqual((text.split('\n')[0], point), ('foo ' + FEAT_TEXT[0][7:], 4))

    def test_sentences(self):
        # on line 1: ESC e past `world.`, again past `one?`; ESC a back to
        # `Second`
        m, fr = self.feat(C_N, ESC, 'e')
        self.assertEqual(self.pm_state(m)[1], self.pos(1, 12))
        m, fr = self.feat(C_N, ESC, 'e', ESC, 'e', ESC, 'a')
        self.assertEqual(self.pm_state(m)[1], self.pos(1, 13))
        # a `.` not followed by layout ends no sentence: `v1.2 ok. ` typed
        # at the start of line 4, then C-a, ESC e: past `ok.`
        m, fr = self.feat(*([C_N] * 4 + ['v1.2 ok. ', C_A, ESC, 'e']))
        self.assertEqual(self.pm_state(m)[1], self.pos(4, 8))

    def test_paragraphs(self):
        # ESC ]: the empty line 2; again: the text's end; ESC [: line 2
        m, fr = self.feat(ESC, ']')
        self.assertEqual(self.pm_state(m)[1], self.pos(2))
        m, fr = self.feat(ESC, ']', ESC, ']')
        self.assertEqual(self.pm_state(m)[1], len(self.TEXT))
        m, fr = self.feat(ESC, ']', ESC, ']', ESC, '[')
        self.assertEqual(self.pm_state(m)[1], self.pos(2))

    def test_buffer_start_and_end(self):
        # ESC > and ESC < (CIL man/editor.tex:75-76, m-> and m-<)
        m, fr = self.feat(ESC, '>')
        self.assertEqual(self.pm_state(m)[1], len(self.TEXT))
        m, fr = self.feat(ESC, '>', ESC, '<')
        self.assertEqual(self.pm_state(m)[1], 0)

    # -- §9 row C: case -------------------------------------------------
    def test_case_words(self):
        m, fr = self.feat(ESC, 'u', ESC, 'c')
        text, point, _ = self.pm_state(m)
        self.assertEqual((text.split('\n')[0][:7], point), ('FOO Bar', 7))
        m, fr = self.feat(C_N, ESC, 'l')
        text, point, _ = self.pm_state(m)
        self.assertEqual((text.split('\n')[1][:6], point), ('hello ', self.pos(1, 5)))

    def test_case_region(self):
        # C-@, two words, C-x C-u: `FOO BAR`, the point and mark kept;
        # then C-x C-l lowers them again
        m, fr = self.feat(C_AT, ESC, 'f', ESC, 'f', C_X, C_U)
        text, point, mark = self.pm_state(m)
        self.assertEqual((text.split('\n')[0][:8], point, mark), ('FOO BAR ', 7, 0))
        m, fr = self.feat(C_AT, ESC, 'f', ESC, 'f', C_X, C_U, C_X, C_L)
        self.assertEqual(self.pm_state(m)[0], self.TEXT)

    # -- §9 row M: comments ---------------------------------------------
    def test_comment(self):
        # line 0 has `% c`: ESC ; leaves the point after `% `; line 1 has
        # none: `% ` is added after one blank (the line is 31 long, the
        # column 32)
        m, fr = self.feat(ESC, ';')
        self.assertEqual(self.pm_state(m)[1], 32)
        m, fr = self.feat(C_N, ESC, ';')
        text, point, _ = self.pm_state(m)
        self.assertEqual(text.split('\n')[1], FEAT_TEXT[1] + ' % ')
        self.assertEqual(point, self.pos(1, len(FEAT_TEXT[1]) + 3))

    # -- §9 row P: paren matching ---------------------------------------
    def test_parens(self):
        # at `(` (8): ESC C-f past its `)` (23), over [..] and {..} inside;
        # ESC C-b back to it
        m, fr = self.feat(*([C_F] * 8 + [ESC, C_F]))
        self.assertEqual(self.pm_state(m)[1], 23)
        m, fr = self.feat(*([C_F] * 8 + [ESC, C_F, ESC, C_B]))
        self.assertEqual(self.pm_state(m)[1], 8)
        # at `[` (13): to after `]` (18)
        m, fr = self.feat(*([C_F] * 13 + [ESC, C_F]))
        self.assertEqual(self.pm_state(m)[1], 18)
        # a closer of another kind does not match: `(a]b)` typed at the
        # start, C-a, ESC C-f stays at 0
        m, fr = self.feat('(a]b)', C_A, ESC, C_F)
        self.assertEqual(self.pm_state(m)[1], 0)

    # -- §9 row S: search (CIL man/editor.tex:104-117) --------------------
    def test_search_forward_and_esc(self):
        # c-s `bar`: the cursor to the string's right; esc keeps it there
        m, fr = self.feat(C_S, 'bar', ESC)
        self.assertEqual((self.pm_state(m)[1], self.pm_echo(m, fr)), (7, ''))

    def test_search_quit(self):
        # c-g: back where the search started
        m, fr = self.feat(C_S, 'bar', C_G)
        self.assertEqual(self.pm_state(m)[1], 0)

    def test_search_again_and_delete(self):
        # `o`: the first o (point 2); c-s: the next (3); delete: back to 2
        m, fr = self.feat(C_S, 'o', C_S)
        self.assertEqual(self.pm_state(m)[1], 3)
        self.assertEqual(self.pm_echo(m, fr), 'I-search: o')
        m, fr = self.feat(C_S, 'o', C_S, DEL, ESC)
        self.assertEqual(self.pm_state(m)[1], 2)

    def test_search_backward(self):
        # c-r from the end: the cursor at the last `o`'s start (in `two`)
        m, fr = self.feat(ESC, '>', C_R, 'o')
        self.assertEqual(self.pm_state(m)[1], self.pos(3, 7))
        self.assertEqual(self.pm_echo(m, fr), 'I-search backward: o')
        # c-r again: the `o` before it (`one`), the cursor at its start
        m, fr = self.feat(ESC, '>', C_R, 'o', C_R)
        self.assertEqual(self.pm_state(m)[1], self.pos(1, 20))

    def test_search_failing(self):
        # `z` is found (in `baz`, the point after it), `zq` is not: the
        # point stays after the last string found (Emacs's)
        m, fr = self.feat(C_S, 'zq')
        self.assertEqual((self.pm_state(m)[1], self.pm_echo(m, fr)), (12, 'Failing I-search: zq'))

    def test_search_other_key_ends(self):
        # a key that is not the search's own ends it and runs: C-e after
        # finding `bar` goes to the line's end
        m, fr = self.feat(C_S, 'bar', C_E)
        self.assertEqual((self.pm_state(m)[1], self.pm_echo(m, fr)), (len(FEAT_TEXT[0]), ''))

    def test_search_case(self):
        # `hello` finds `Hello` (case not distinguished), but not with the
        # state variable distinguish_case 1 (IPSJ 114007 §5's example)
        m, fr = self.feat(C_S, 'hello', ESC)
        self.assertEqual(self.pm_state(m)[1], self.pos(1, 5))
        # (`h` is then found only in `Third`, and `he` nowhere)
        m, fr = self.feat(*(self.mx('set_variable', 'distinguish_case', '1') + [C_S, 'hello']))
        self.assertEqual((self.pm_state(m)[1], self.pm_echo(m, fr)),
                         (self.pos(1, 27), 'Failing I-search: hello'))

    # -- §9 row N: narrowing ------------------------------------------------
    def test_narrowing(self):
        # `bar` made the region, C-x n: only it is shown (`Narrow` in the
        # mode line), ESC < goes to its start; X typed; C-x w: the whole
        # text with the X in, the point after it, no `Narrow`
        narrow = [C_F] * 4 + [C_AT] + [C_F] * 3 + [C_X, 'n']
        m, fr = self.feat(*narrow)
        B = self.buffer(m)
        rows, _rev = self.m10_rows(m, fr)
        self.assertEqual((m.get_slot(B, 'length'), rows[0], rows[1]), (3, 'bar', ''))
        self.assertIn('PMACS(fundamental Narrow)', self.mode_line(m, fr))
        # a narrowed buffer's contents (what a save writes) are its whole text
        v = K.Var()
        self.assertTrue(self.send(m, B, 'contents', v))
        import simpos_fs
        self.assertEqual(simpos_fs.text_of(K.resolve(v).codes()), self.TEXT)
        m, fr = self.feat(*(narrow + [ESC, '<', 'X', C_X, 'w']))
        text, point, _ = self.pm_state(m)
        self.assertEqual((text.split('\n')[0][:9], point), ('foo Xbar ', 5))
        self.assertTrue(self.mode_line(m, fr).startswith('PMACS(fundamental)['))

    # -- §9 row K: keyboard macros (IPSJ 114007 §5's example) --------------
    def test_keyboard_macro(self):
        # C-x ( C-e . C-n C-x ): line 0 ends in `.`; C-x e twice: lines 1
        # and 2 too
        define = [C_X, '(', C_E, '.', C_N, C_X, ')']
        m, fr = self.feat(*define)
        self.assertEqual(self.pm_echo(m, fr), 'Keyboard macro defined')
        m, fr = self.feat(*(define + [C_X, 'e', C_X, 'e']))
        lines = self.pm_state(m)[0].split('\n')
        self.assertEqual(lines[:4], [FEAT_TEXT[0] + '.', FEAT_TEXT[1] + '.', '.', FEAT_TEXT[3]])

    def test_keyboard_macro_on_a_key(self):
        # the macro assigned to PF2 (M-x bind_keyboard_macro), then PF2 twice
        define = [C_X, '(', C_E, '.', C_N, C_X, ')']
        m, fr = self.feat(*(define + [ESC, 'x', 'bind_keyboard_macro', RET, PF2, PF2, PF2]))
        lines = self.pm_state(m)[0].split('\n')
        self.assertEqual(lines[:4], [FEAT_TEXT[0] + '.', FEAT_TEXT[1] + '.', '.', FEAT_TEXT[3]])

    # -- §9 row Q: program macros (IPSJ 114007 §5, Fig. 3) -----------------
    def test_program_macro(self):
        # the harness editor's own command dot_line, by its key and by name
        m, fr = self.feat(PF1, PF1)
        lines = self.pm_state(m)[0].split('\n')
        self.assertEqual(lines[:2], [FEAT_TEXT[0] + '.', FEAT_TEXT[1] + '.'])
        m, fr = self.feat(*self.mx('dot_line'))
        self.assertEqual(self.pm_state(m)[0].split('\n')[0], FEAT_TEXT[0] + '.')

    # -- §9 row X: M-x and execute_command/2 --------------------------------
    def test_mx_unknown(self):
        m, fr = self.feat(*self.mx('no_such_command'))
        self.assertEqual(self.pm_echo(m, fr), 'Undefined command')

    def test_execute_command_forms(self):
        # the held forms: a name string (kappa2 typewin.esp:303 "exit"), a
        # key list, a meta code (cil es_trc.esp:765-775)
        m, fr = self.feat()
        E, B = self.editor(m), self.buffer(m)
        self.assertTrue(self.send(m, E, 'execute_command', 0x8300 + ord('>')))
        self.assertEqual(K.deref(m.get_slot(B, 'point')), len(self.TEXT))
        self.assertTrue(self.send(m, E, 'execute_command', self.jstr('goto_beginning')))
        self.assertEqual(K.deref(m.get_slot(B, 'point')), 0)
        # meta-f, which only the escape table binds (ESC f): past `foo`
        self.assertTrue(self.send(m, E, 'execute_command', 0x8300 + ord('f')))
        self.assertEqual(K.deref(m.get_slot(B, 'point')), 3)
        self.assertTrue(self.send(m, E, 'execute_command', self.jstr('goto_beginning')))
        I = m.get_slot(self.m10_window(m), 'interpreter')
        self.assertTrue(self.send(m, E, 'execute_command', self.jstr('exit')))
        self.assertEqual(K.deref(m.get_slot(I, 'done')), 1)
        m.set_slot(I, 'done', 0)
        lst = K.Cons(C_X, K.Cons(C_Z, K.NIL))
        self.assertTrue(self.send(m, E, 'execute_command', lst))

    def test_set_package(self):
        # chal INSTALL:7-8: M-x set_package asks `Package Name(user):`
        m, fr = self.feat(ESC, 'x', 'set_package', RET)
        self.assertEqual(self.pm_echo(m, fr), 'Package Name(user):')
        m, fr = self.feat(*self.mx('set_package', 'chal'))
        self.assertEqual(K.resolve(m.get_slot(self.editor(m), 'package')).text, 'chal')
        # RETURN alone: the default, user
        m, fr = self.feat(*self.mx('set_package', ''))
        self.assertEqual(K.resolve(m.get_slot(self.editor(m), 'package')).text, 'user')

    def test_catalogue_and_save(self):
        # chal INSTALL:10-11 "Type M-x catalogue_and_save.  System outputs
        # some messages of cataloguing" (§9.2 row X): a one-class file
        # visited as a new file (C-x C-f), typed, then M-x
        # catalogue_and_save: the buffer saved, the file catalogued by the
        # held library_utility's catalogue/4 with option save, in the
        # package M-x set_package chose (the process's package for the call)
        cnt = [C_X, C_F, 'me:cnt.esp', RET, 'class cnt has', RET, 'instance', RET,
               ':go(C);', RET, 'end.']
        m, fr = self.feat(*(cnt + self.mx('catalogue_and_save')))
        self.assertEqual(self.pm_echo(m, fr), 'Catalogued >sys>user>pmpsi>cnt.esp.1')
        L = K.ClassRef('simpos##library')      # :catalogued(#library, cnt)
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(L, 'catalogued', [K.Atom('cnt'), L])))
        self.assertTrue(m.catalogue['user##cnt'].get('saved'))     # option save
        before = repr(K.resolve(m.get_slot(m.running_process(), 'package')))
        # INSTALL's order: M-x set_package first; the class goes there
        m, fr = self.feat(*(cnt + self.mx('set_package', 'paragraph') + self.mx('catalogue_and_save')))
        self.assertEqual(self.pm_echo(m, fr), 'Catalogued >sys>user>pmpsi>cnt.esp.1')
        self.assertEqual(sorted(c for c in m.catalogue if c.endswith('##cnt')), ['paragraph##cnt'])
        # the process's own package put back after the call
        self.assertEqual(repr(K.resolve(m.get_slot(m.running_process(), 'package'))), before)
        # a package the library does not know: the held copy fails
        m, fr = self.feat(*(cnt + self.mx('set_package', 'nosuch') + self.mx('catalogue_and_save')))
        self.assertEqual(self.pm_echo(m, fr), 'Not catalogued')

    # -- §9 row V: state variables -------------------------------------------
    def test_overwrite_mode(self):
        m, fr = self.feat(*(self.mx('set_variable', 'overwrite_mode', '1') + ['XY']))
        self.assertEqual(self.pm_state(m)[0].split('\n')[0][:7], 'XYo bar')

    def test_next_new_line(self):
        m, fr = self.feat(*(self.mx('set_variable', 'next_new_line', '1') + [ESC, '>', C_N]))
        text, point, _ = self.pm_state(m)
        self.assertEqual((text, point), (self.TEXT + '\n', len(self.TEXT) + 1))
        m, fr = self.feat(ESC, '>', C_N)          # 0, the default: C-n stops
        self.assertEqual(self.pm_state(m)[:2], (self.TEXT, len(self.TEXT)))

    # -- §9 row A: auto-save --------------------------------------------------
    def test_auto_save(self):
        # exshow's buffer visits boot.init: every 3 codes typed it is written
        # as a new version
        keys = self.k(*(self.mx('set_variable', 'auto_save_interval', '3') + ['abc']))
        m, fr, stop = self.pmacs_run('exshow', keys)
        versions = self.m10_versions(m)
        self.assertEqual(sorted(versions), [1, 2])
        self.assertEqual(versions[2][1], 'abc' + versions[1][1])
        self.assertEqual(self.pm_echo(m, fr), 'Auto saving...done')

    # -- §9 row F: files (CIL man/editor.tex:119-125) --------------------------
    def test_visit_file(self):
        m, fr, stop = self.pmacs_run('exshow', self.k(C_X, C_V))
        self.assertEqual(self.pm_echo(m, fr), 'Visit File(boot.init):')
        m, fr, stop = self.pmacs_run('exshow', self.k(C_X, C_V, 'me:usercom.init', RET))
        B = self.buffer(m)
        self.assertEqual(K.resolve(m.get_slot(B, 'name')).text, 'boot')
        F = self.m10_entry(m, self.m10_node(m, '>sys>user>pmpsi'), 'usercom.init')
        import simpos_fs
        self.assertEqual(self.m10_text(m, B), simpos_fs.text_of(m.get_slot(F, 'contents').codes()))
        self.assertEqual(self.pm_echo(m, fr), 'Read: >sys>user>pmpsi>usercom.init.1')
        # RETURN alone: the buffer's own file read again, the typed Z gone
        m, fr, stop = self.pmacs_run('exshow', self.k('Z', C_X, C_V, RET))
        B = self.buffer(m)
        F = self.m10_entry(m, self.m10_node(m, '>sys>user>pmpsi'), 'boot.init')
        self.assertEqual(self.m10_text(m, B), simpos_fs.text_of(m.get_slot(F, 'contents').codes()))

    def test_save_c_x_s(self):
        m, fr, stop = self.pmacs_run('exshow', self.k('Z', C_X, 's'))
        self.assertEqual(self.pm_echo(m, fr), 'Written! >sys>user>pmpsi>boot.init.2')

    # -- §9 row O: C-x o with one window (CIL man/editor.tex:98-100) ----------
    def test_other_window_one_view(self):
        # C-x 2, C-x o (the lower view), C-x b (another buffer there), C-x 1
        # (that view kept): C-x o shows the hidden `feat`; again, the other
        base = [C_X, '2', C_X, 'o', C_X, 'b', RET, C_X, '1']
        m, fr = self.feat(*base)
        name = K.resolve(m.get_slot(self.buffer(m), 'name')).text
        self.assertNotEqual(name, 'feat')
        m, fr = self.feat(*(base + [C_X, 'o']))
        self.assertEqual(K.resolve(m.get_slot(self.buffer(m), 'name')).text, 'feat')
        m, fr = self.feat(*(base + [C_X, 'o', C_X, 'o']))
        self.assertEqual(K.resolve(m.get_slot(self.buffer(m), 'name')).text, name)

    # -- §9 row G: the held selectors ------------------------------------------
    def test_region_selectors(self):
        # mark_whole_buffer/1 then see_region/2: the whole text (kappa2
        # inwin.esp:356-357); mark_position/2; replace_region/3 (cal-esp
        # dedit.esp:420)
        m, fr = self.feat()
        E = self.editor(m)
        self.assertTrue(self.send(m, E, 'mark_whole_buffer'))
        v = K.Var()
        self.assertTrue(self.send(m, E, 'see_region', v))
        import simpos_fs
        self.assertEqual(simpos_fs.text_of(K.resolve(v).codes()), self.TEXT)
        v = K.Var()
        self.assertTrue(self.send(m, E, 'mark_position', v))
        self.assertEqual(K.resolve(v), len(self.TEXT))
        old = K.Var()
        self.assertTrue(self.send(m, E, 'replace_region', self.jstr('new'), old))
        self.assertEqual(simpos_fs.text_of(K.resolve(old).codes()), self.TEXT)
        self.assertEqual(self.m10_text(m, self.buffer(m)), 'new')

    def test_read_only(self):
        # read_only_buffer/1 (euod db3.esp:675) by name: a typed Q is
        # refused; C-x C-q makes it writable again
        m, fr = self.feat(*(self.mx('read_only_buffer') + ['Q']))
        self.assertEqual((self.pm_state(m)[0], self.pm_echo(m, fr)), (self.TEXT, 'Buffer is read-only'))
        m, fr = self.feat(*(self.mx('read_only_buffer') + [C_X, C_Q, 'Q']))
        self.assertEqual(self.pm_state(m)[0], 'Q' + self.TEXT)

    def test_view_two_windows(self):
        m, fr = self.feat(*self.mx('view_two_windows'))
        self.assertEqual(K.deref(m.get_slot(self.m10_window(m), 'views')), 2)

    def test_modes(self):
        # romaji_mode/1, word_processor_mode/1 (kwic windows.esp:614-628's
        # after-demons prove the primaries): each switches its mode
        m, fr = self.feat()
        E = self.editor(m)
        self.assertTrue(self.send(m, E, 'romaji_mode'))
        self.assertEqual(K.deref(m.get_slot(E, 'romaji')), 1)
        self.assertTrue(self.send(m, E, 'romaji_mode'))
        self.assertEqual(K.deref(m.get_slot(E, 'romaji')), 0)
        self.assertTrue(self.send(m, E, 'word_processor_mode'))
        self.assertEqual(K.deref(m.get_slot(E, 'wp_mode')), 0)

    # -- §9 row E: the EDITOR MENU's items --------------------------------------
    def test_menu_set_window_size(self):
        # Set Window Size (its item's atom, given by name): 60 x 10 cells
        m, fr = self.feat(*self.mx('set_window_size', '60', '10'))
        w = self.m10_window(m)
        self.assertEqual((m.get_slot(w, 'columns'), m.get_slot(w, 'rows')), (60, 10))

    def test_menu_whiteboard(self):
        # To Whiteboard with `foo` the region; From Whiteboard at the end
        m, fr = self.feat(*([C_AT, ESC, 'f'] + self.mx('to_whiteboard') + [ESC, '>']
                            + self.mx('from_whiteboard')))
        self.assertEqual(self.pm_state(m)[0], self.TEXT + 'foo')

    def test_menu_set_font(self):
        m, fr = self.feat(*self.mx('set_font', 'font:test_11.font'))
        f = m.get_slot(self.m10_window(m), 'font')
        self.assertEqual(K.resolve(m.get_slot(f, 'name')).text, 'font:test_11.font')


if __name__ == '__main__':
    unittest.main()
