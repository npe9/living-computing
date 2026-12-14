#!/usr/bin/env python3
"""Tests of the TM-134 tutorial step (recreation plan TA, L1-L3,
2026-12-02; P1 and T5, 2026-12-03): the transcriptions, the class
reader, the Librarian program, the Pmacs program and the scripted session
(psi/tutorial.py).  OURS.

    python3 -I psi/test_tutorial.py           (about 60 s: the drive types
                                               the three files key by key,
                                               then T7's second session)

1. TA: each runnable file psi/tutorial/<class>.esp differs from its
   PRINTED transcription (docs/simpos/printed/listings/tm0134_p*.esp) only
   on lines marked `% CORRECTED`; the transcriptions' headers cite their
   page.
2. The reader (psi/esp_reader.py class_segments, read_terms): a class
   definition is read as {class, {has, Name, Text}} (ds_bep.esp:2838-2843),
   a `class` inside a comment or a string is not one, and a text with no
   class reads as before.
3. The drive, run once from login (TM-134 §6.5 (3)-(5)): P1, the system
   menu's `pmacs`, a window swept by the mouse, its EDITOR MENU, the three
   files typed key by key and saved (C-x C-w / C-x C-f, C-x C-s); then the
   system menu's `librarian`, Catalogue and Compile for the three classes
   in TM-134's order; then T5, the debugger: `:new(#hypocycloid_drawer,
   Object1).`, `:initiate(Object1).`, the ratio 3 typed in the object's
   window.  Pinned: each saved file equal to the text it was typed from;
   the Pmacs window's place and size; its echo `... > write end` (Fig.
   6-4); its buffers; the `<< Librarian Text >>` pane's lines (Fig. 6-4's
   prefixes `Input Class Name.`, `@ hypocycloid_drawer`, `Regist`,
   `Compil`), the held library_utility's own transcript (`Catalogging
   "..."...` and each class name, ds_bep.esp), the library's entries
   (object made, compiled, nothing refused); the Hypocycloid window's
   lines and the curve's three cusps (Fig. 6-3); each stage's frame; and
   the compiled trigonometric_function run: :sin(R) with R = 0.785398
   gives 0.707105 (TM-134 PDF p54, folio 50, PRINTED) to 1e-5, and fails
   for an integer (folio 50 (a): floating_point(R) fails otherwise).

4. Fig. 6-3 as printed (2026-12-03): `:initiate(Object1,351).` and
   the ratio 3, then Object2 at the default radius and the ratio 4; both
   windows at the top-left corner (folio 64's caption); their lines,
   places, curves, and the save memory used (within 65,536 words: the
   1985 window's and Pmacs's panes save only the hidden part).  The gap
   buffer of editor_text_buffer against a list model (test_gap_buffer).
5. T7 (TestT7): TM-134 §6.6 and Fig. 6-4 in a second session: the
   Librarian's Print (`Printed.`), the process form edited in Pmacs and
   saved as version 2, catalogued and compiled again (the text pane ends
   as Fig. 6-4's 21 lines), the debugger's three goals, the six-cusped
   curve and `Any key(End=^Z)?`, control-Z killing the window.
6. TestHiddenPart: the hidden-part pane's raise (lay/1) and MOVE
   (moved/3), which no drive takes, against whole-rectangle saves.

Discriminating (2026-12-02, psi/tools injections via the pim-inject-run
skill; OBSERVED): see the tables at the end of
psi/readme/librarian_program.md (`Injections`) and
psi/readme/pmacs_program.md (`Injections`, P1 and T5, 2026-12-03; Fig.
6-3, T7, the gap buffer and Print: tools/injections/tutorial_t7.json).
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import esp_reader  # noqa: E402
import tutorial as T  # noqa: E402

LISTINGS = os.path.join(HERE, '..', 'docs', 'simpos', 'printed', 'listings')
PRINTED = {'trigonometric_function': 'tm0134_p54.esp',
           'with_user_window': 'tm0134_p62.esp',
           'hypocycloid_drawer': 'tm0134_p64-65.esp'}
FOLIOS = {'tm0134_p53.esp': 'PDF page 53, printed folio 49',
          'tm0134_p54.esp': 'PDF page 54, printed folio 50',
          'tm0134_p62.esp': 'PDF page 62, printed folio 58',
          'tm0134_p64-65.esp': 'PDF pages 64-65, printed folios',
          'tm0134_p70.esp': 'PDF page 70, printed folio 66'}


def code_lines(text):
    """The code lines of a file from its `class` line on: comments after
    `%` (outside strings) and blank lines left out, white space and «?»
    marks dropped, each with whether it is marked CORRECTED."""
    lines = text.split('\n')
    i = next(k for k, ln in enumerate(lines) if ln.startswith('class '))
    out = []
    for ln in lines[i:]:
        corrected = '% CORRECTED' in ln
        code, q = [], None
        for c in ln:
            if q:
                code.append(c)
                if c == q:
                    q = None
            elif c in '"\'':
                q = c
                code.append(c)
            elif c == '%':
                break
            else:
                code.append(c)
        s = re.sub(r'\s+', '', ''.join(code).replace('«?»', ''))
        if s:
            out.append((s, corrected))
    return out


class TestTranscription(unittest.TestCase):

    def test_headers_cite_the_page(self):
        for f, where in FOLIOS.items():
            with open(os.path.join(LISTINGS, f), encoding='utf-8') as fh:
                head = fh.read(400)
            self.assertIn('TM-134', head, f)
            self.assertIn(where, head, f)
            self.assertIn('PRINTED', head, f)

    def test_runnable_differs_only_where_corrected(self):
        for name, f in PRINTED.items():
            with open(os.path.join(LISTINGS, f), encoding='utf-8') as fh:
                printed = [s for s, _c in code_lines(fh.read())]
            with open(os.path.join(T.TUTORIAL, name + '.esp'), encoding='utf-8') as fh:
                ours = code_lines(fh.read())
            # each uncorrected line is the printed one, in order
            k = 0
            for s, corrected in ours:
                if corrected:
                    continue
                while k < len(printed) and printed[k] != s:
                    k += 1
                self.assertLess(k, len(printed), '%s: %r is not printed (nor marked CORRECTED)' % (name, s))
                k += 1
            self.assertEqual(len([1 for s, _c in ours]), len(printed), name)

    def test_process_form_differs_only_where_corrected(self):
        # T7: the process form (folio 66 prints only what changes) is
        # tm0134_p70.esp's lines, then folios 60-61's locals from
        # get_ratio/3 on (tm0134_p64-65.esp); each uncorrected line of
        # psi/tutorial/hypocycloid_drawer_process.esp is one of them, in
        # order, and the counts agree
        def lines(f):
            with open(os.path.join(LISTINGS, f), encoding='utf-8') as fh:
                return [s for s, _c in code_lines(fh.read())]
        p70, sub = lines('tm0134_p70.esp'), lines('tm0134_p64-65.esp')
        i = next(k for k, ln in enumerate(sub) if ln.startswith('get_ratio(Obj,W,Ratio):-'))
        printed = p70[:-1] + sub[i:]
        with open(os.path.join(T.TUTORIAL, T.PROCESS + '.esp'), encoding='utf-8') as fh:
            ours = code_lines(fh.read())
        k = 0
        for s, corrected in ours:
            if corrected:
                continue
            while k < len(printed) and printed[k] != s:
                k += 1
            self.assertLess(k, len(printed), '%r is not printed (nor marked CORRECTED)' % s)
            k += 1
        self.assertEqual(len(ours), len(printed))

    def test_drive_files_are_ascii(self):
        for name in T.CLASSES + (T.PROCESS,):
            self.assertTrue(all(ord(c) < 128 for c in T.file_text(name)), name)


class TestReader(unittest.TestCase):

    def test_segments(self):
        text = ('% a comment. class a has x end.\n'
                'x("class b has").\n'
                'class c has\n:m(C) :- true;\nlocal\nend_of(X) :- X = \'end.\';\nend.\n'
                'y(1).\n')
        segs = esp_reader.class_segments(text)
        self.assertEqual([s[0] for s in segs], ['text', 'class', 'text'])
        self.assertEqual(segs[1][1], 'c')
        self.assertTrue(segs[1][2].startswith('class c has') and segs[1][2].endswith('end.'))
        terms = esp_reader.read_terms(K, text)
        self.assertEqual(len(terms), 3)
        t = terms[1]
        self.assertEqual(K.deref(t.args[0]), K.Atom('class'))
        has = K.deref(t.args[1])
        self.assertEqual(K.deref(has.args[0]), K.Atom('has'))
        self.assertEqual(K.deref(has.args[1]), K.Atom('c'))
        self.assertEqual(K.deref(has.args[2]).codes()[:5], K.Str('class').codes())

    def test_no_class_reads_as_before(self):
        self.assertEqual(len(esp_reader.read_terms(K, 'a(1).\nb :- c.\n')), 2)


class TestDrive(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # the whole drive, typed in Pmacs (P1), once for every test here
        cls.sess, cls.stop, cls.frames = T.run()
        cls.m = cls.sess.m

    def test_stop(self):
        # the session waits for more input after the last stage
        self.assertEqual(self.stop.cause, 'would suspend')

    # ---- P1, the Pmacs program (2026-12-03)

    def test_typed_equals_placed(self):
        # each file typed in Pmacs and saved is version 1 of me:<class>.esp,
        # code for code the text of psi/tutorial/<class>.esp from its class
        # line on (what place() wrote before P1): leading blanks, `#"0"`,
        # `^`, `%` and the rest typed as they are
        for c in T.CLASSES:
            self.assertEqual(T.saved_files(self.m, c + '.esp'),
                             [(1, T.file_codes(T.file_text(c)))], c)

    def test_pmacs_window(self):
        # the window at the swept rectangle (TM-134 §6.5 (3)): its title,
        # place (both swept corners inside: x2 - x1 + 1 dots), text size
        # (the swept size in whole cells, pmacs_window text_fits/3; MEASURED
        # 52 x 31), its editor's class, the program's count
        w = self.m.get_slot(K.ClassRef('simpos##pmacs'), 'last')
        (x1, y1), (x2, y2) = T.SWEEP
        got = (K.deref(self.m.get_slot(w, 'title')).text,
               self.m.get_slot(w, 'x'), self.m.get_slot(w, 'y'),
               self.m.get_slot(w, 'width'), self.m.get_slot(w, 'height'),
               self.m.get_slot(w, 'columns'), self.m.get_slot(w, 'rows'),
               K.deref(self.m.get_slot(w, 'editor')).cid,
               self.m.get_slot(K.ClassRef('simpos##pmacs'), 'count'))
        self.assertEqual(got, ('pmacs_1', x1, y1, x2 - x1 + 1, y2 - y1 + 1, 52, 31,
                               'simpos##pmacs_program_editor', 1))

    def test_pmacs_echo(self):
        # the last save's echo line, TM-134 Fig. 6-4's `... > write end`
        self.assertEqual(T.pmacs_echo(self.m), 'hypocycloid_drawer.esp > write end')

    def test_pmacs_buffers(self):
        # the first buffer `main` holds trigonometric_function (written by
        # C-x C-w); C-x C-f made one buffer for each of the other two; all
        # three in the Pmacs program's own pool (its editor's, live fault
        # (g) 2026-12-14); the system's pool (editor_text_buffer's) stays
        # empty
        self.assertEqual(str(self.m.get_slot(K.ClassRef('simpos##editor_text_buffer'), 'pool')), '[]')
        w = K.deref(self.m.get_slot(K.ClassRef('simpos##pmacs'), 'last'))
        pool = _walk(self.m.get_slot(K.deref(self.m.get_slot(w, 'editor')), 'pool'))
        names = [K.deref(self.m.get_slot(b, 'name')).text for b in pool]
        self.assertEqual(sorted(names), ['hypocycloid_drawer', 'main', 'with_user_window'])

    def test_text_pane(self):
        want = []
        for c in T.CLASSES:
            want += ['Input Class Name.', '@ ' + c, 'Input File Name.', '@ %s.esp' % c,
                     'Registering %s ...' % c, 'Registered %s.' % c,
                     'Input Class Name.', '@ ' + c, 'Compiling %s ...' % c, 'Compiled %s.' % c]
        self.assertEqual(T.history(self.m, 'text'), want)

    def test_held_transcript(self):
        want = []
        for c in T.CLASSES:
            want += ['Catalogging ">sys>user>pmpsi>%s.esp.1"...' % c, '   ' + c]
        self.assertEqual(T.history(self.m, 'sink'), want)

    def test_catalogue(self):
        cat = self.m.catalogue
        self.assertEqual(sorted(cat), sorted('user##' + c for c in T.CLASSES))
        for cid, e in cat.items():
            self.assertTrue(e['object'] and e.get('compiled'), cid)
        # nothing refused since T5 (2026-12-03): with_user_window's
        # Ch-#"0" (an arithmetic immediate over 255 before, the register
        # form now) and hypocycloid_drawer's set_substring/4 (blt 35 now)
        refused = {cid: sorted((k[0], k[1]) for _i, k, _w in e['refused']) for cid, e in cat.items()}
        self.assertEqual(refused, {'user##' + c: [] for c in T.CLASSES})

    def test_frames(self):
        got = {k: T.frame_sha(v)[:16] for k, v in self.frames.items()}
        self.assertEqual(got, FRAMES)

    # ---- T5, the debugger (2026-12-03)

    def _hypocycloid_windows(self):
        # the two 1985 windows (standin/window.esp) on the coordinator's
        # stack, oldest first
        C = K.ClassRef('simpos##coordinator')
        ws = [w for w in _walk(self.m.get_slot(C, 'windows')) if w.cid == 'simpos##window']
        return list(reversed(ws))

    def test_t5_window(self):
        # Fig. 6-3's two windows' lines, oldest first: the prompt with the
        # radius less one (folio 60; `Ratio(2,3,..<350)= ` for 351, `<199`
        # for the default 200, as Fig. 6-3 prints them), the digit written
        # back by keyin/6, the line ended by key#lf
        got = []
        for w in self._hypocycloid_windows():
            h = _walk(self.m.get_slot(w, 'history'))
            got.append([x.text if isinstance(x, K.Str) else x for x in reversed(h)])
        self.assertEqual(got, T5_LINES)

    def test_t5_top_left(self):
        # both windows made at the screen's top-left corner, TM-134 folio
        # 64's caption (PRINTED): pane (x, y, w, h), 2*(R+20) + 3 dots
        # across and that + 54 + 10 down (the stand-in's frame).  Since
        # 2026-12-14 the drive ends with the caption's move: the second
        # window's top-left at (344, 7), MEASURED on Fig. 6-3 (tutorial.py
        # FIG63_PLACE); it was made at (0, 0), as t5_ratio2's frame and
        # test_t5_curve show
        got = []
        for w in self._hypocycloid_windows():
            p = self.m.get_slot(w, 'pane')
            got.append(tuple(self.m.get_slot(p, a) for a in ('x', 'y', 'w', 'h')))
        self.assertEqual(got, [(0, 0, 743, 807), (344, 7, 446, 513)])

    def test_t5_moved(self):
        # Fig. 6-3 after the move (folio 64): the first window's prompt
        # line `Ratio(2,3,..<350)= 3` and its left cusp, which the second
        # window covered at (0, 0), are drawn again; the second window's
        # prompt is at its new place
        # window is at its new place, dot for dot as it was at (0, 0)
        first, before, after = (self.frames[k] for k in ('t5_ratio', 't5_ratio2', 't5_moved'))
        # the first window left of the second's new place, as it was before
        # the second window was made, but for rows 34-47: t5_ratio's block
        # cursor at the start of the line after `3` (the window then had
        # the keyboard; MEASURED, an 11-dot cell at x 3)
        def left(rows):
            b = _block(rows, 0, 0, 344, 807)
            return b[:34] + b[48:]
        self.assertEqual(left(after), left(first))
        self.assertNotEqual(left(before), left(first))
        # the second window (446 x 513), moved whole by (344, 7)
        self.assertEqual(_block(after, 344, 7, 446, 513), _block(before, 0, 0, 446, 513))

    def test_t5_save_memory(self):
        # Fig. 6-3 within the board's 65,536 words (winfb.BOARD_SAVE_WORDS;
        # the software model's memory is 1,310,720 since 2026-12-13, so
        # this checks the tutorial still fits the board): the
        # areas in use at the end, [Id, Base, Size] by base (save_memory
        # `used`), MEASURED 2026-12-03: the Librarian's and the debugger's
        # whole-rectangle saves (since the window clean-up milestone,
        # 2026-12-13, only their parts over other windows: create/7 and
        # lay/1 by save_under's rule; RE-MEASURED), Object1's window's hidden part (its box
        # over Pmacs, the Librarian and the debugger, 703 x 477 dots) and
        # Object2's (all of it lies on Object1's window, 446 x 513)
        used = [[K.deref(x) for x in _walk(a)] for a in _walk(self.m.get_slot(
            K.ClassRef('simpos##save_memory'), 'used'))]
        self.assertEqual(used, T5_USED)
        self.assertLessEqual(max(b + n for _i, b, n in used), 65536)

    def test_t5_curve(self):
        # the drawn curves in the last frame (Fig. 6-3): ink at the four
        # cusps of Object2's ratio-4 curve (on its outer circle, 90 degrees
        # apart) and at its four points nearest the centre (R/2 from it,
        # between the cusps: only the curve passes there), none about its
        # centre; ink at the cusps and inner points (R/3 from the centre)
        # of Object1's ratio-3 curve that Object2's window leaves visible,
        # none at those it covers, none about Object1's centre
        rows = self.frames['t5_ratio2']
        paper = _pixel(rows, 1250, 700)

        def ink_near(x, y, r=3):
            return any(_pixel(rows, x + i, y + j) != paper
                       for i in range(-r, r + 1) for j in range(-r, r + 1))
        got = [[ink_near(x, y) for x, y in pts] for pts in T5_POINTS]
        self.assertEqual(got, T5_INK)
        self.assertEqual([ink_near(x, y, r=6) for x, y in T5_CENTRES], [False, False])

    def test_t5_first_curve(self):
        # Object1's curve before Object2's window covers it: the three
        # cusps and the three inner points all inked, the centre clear
        rows = self.frames['t5_ratio']
        paper = _pixel(rows, 1250, 700)

        def ink_near(x, y, r=3):
            return any(_pixel(rows, x + i, y + j) != paper
                       for i in range(-r, r + 1) for j in range(-r, r + 1))
        self.assertEqual([ink_near(x, y) for x, y in T5_OBJECT1], [True] * 6)
        self.assertFalse(ink_near(*T5_CENTRES[0], r=6))

    def test_gap_buffer(self):
        # editor_text_buffer's gap buffer (2026-12-03, OURS) answers as the
        # list did: 300 random inserts (a code or a string, at a random
        # point) and deletes, each followed by the whole text (text/2), a
        # piece (see_position/4), the point's column and line count,
        # compared with a Python list doing the same
        import random
        rnd = random.Random(1203)
        ((b, _n),) = K.call_class_method(self.m, 'simpos##editor_text_buffer', 'create',
                                         [K.Var(), K.Var()])
        b = K.deref(b)
        model = []

        def send(name, *args):
            self.assertTrue(next(self.m.solve_send(b, name, list(args) + [b]), False), name)

        for step in range(300):
            op = rnd.random()
            if op < 0.45 or not model:
                p = rnd.randrange(len(model) + 1)
                send('move_to', p)
                if rnd.random() < 0.5:
                    c = rnd.choice([10, 65, 66, 0x2173])
                    send('insert_code', c)
                    model[p:p] = [c]
                else:
                    cs = [rnd.choice([10, 97, 98, 99]) for _ in range(rnd.randrange(1, 90))]
                    s = K.Str('')
                    s.set_codes(cs)
                    send('insert_string', s)
                    model[p:p] = cs
            else:
                a = rnd.randrange(len(model) + 1)
                e = rnd.randrange(a, min(len(model), a + 40) + 1)
                send('delete', a, e)
                del model[a:e]
            T_ = K.Var()
            send('text', T_)
            self.assertEqual([K.deref(x) for x in _walk(T_)], model, step)
            if model:
                a = rnd.randrange(len(model))
                n = rnd.randrange(len(model) - a + 1)
                S = K.Var()
                send('see_position', a, n, S)
                self.assertEqual(K.deref(S).codes(), model[a:a + n], step)
            p = rnd.randrange(len(model) + 1)
            send('move_to', p)
            C, N = K.Var(), K.Var()
            send('column', C)
            send('line_count', N)
            start = max([i + 1 for i in range(p) if model[i] == 10] + [0])
            self.assertEqual((K.deref(C), K.deref(N)), (p - start, model.count(10) + 1), step)

    def test_sin_runs(self):
        c = K.ClassRef('user##trigonometric_function')
        X = K.Var()
        self.assertTrue(next(self.m.solve_send(c, 'sin', [K.Flt.of(0.785398), X, c]), False))
        self.assertAlmostEqual(K.deref(X).value, 0.707105, delta=1e-5)
        self.assertFalse(next(self.m.solve_send(c, 'sin', [1, K.Var(), c]), False))

    def test_floating_point(self):
        # blt 02 (kl0_opcodes.tsv): floating_point/1 of a float, an
        # integer, an atom
        import espc
        ts, failed = espc.compile_text('class fp_probe has\n:fp(C, X) :- floating_point(X);\nend.\n', 'user')
        self.assertEqual((failed, ts[0].refusals), ({}, []))
        self.m.lib.add(ts[0])
        c = K.ClassRef('user##fp_probe')
        got = [bool(next(self.m.solve_send(c, 'fp', [x, c]), False)) for x in (K.Flt.of(1.5), 1, K.Atom('a'))]
        self.assertEqual(got, [True, False, False])

    def _probe(self, name, text):
        import espc
        ts, failed = espc.compile_text(text, 'user')
        self.assertEqual((failed, ts[0].refusals), ({}, []))
        self.m.lib.add(ts[0])
        return K.ClassRef('user##' + name)

    def test_set_substring(self):
        # T5: set_substring(Dst, Pos, Len, Src) as blt 35
        # copy_string_elements(Dst, Pos, Len, Src, 0) (espc.py BUILTINS;
        # INFERENCE): Src's first Len codes put at Dst's Pos
        c = self._probe('ss_probe', 'class ss_probe has\n'
                        ':s(C, S) :- new_string(S, 4, 16), new_string(T, 2, 16),\n'
                        '    set_string_element(T, 0, 65), set_string_element(T, 1, 66),\n'
                        '    set_substring(S, 1, 2, T);\nend.\n')
        S = K.Var()
        self.assertTrue(next(self.m.solve_send(c, 's', [S, c]), False))
        self.assertEqual(K.deref(S).codes(), [0, 65, 66, 0])

    def test_unify_two_new(self):
        # T5's espc fix: `L = T1` with both new, L permanent (used after
        # the call) and T1 a temporary used by the call (paragraph p_imag
        # go5/1's shape): T1's occurrence was counted twice, its register
        # lost (KeyError T1)
        c = self._probe('un_probe', 'class un_probe has\n'
                        ':t(C, Y) :- L = T1, k(T1, T2), m(L, T2, Y);\n'
                        'local\nk(a, b);\nm(a, b, ok);\nend.\n')
        Y = K.Var()
        self.assertTrue(next(self.m.solve_send(c, 't', [Y, c]), False))
        self.assertEqual(K.deref(Y), K.Atom('ok'))

    def test_unify_two_new_temporary(self):
        # the same fix where both stay in registers (no call between):
        # `L = T1, string(S, _, _), p(L, T1, R)` did not compile (KeyError
        # T1); L and T1 are one variable
        c = self._probe('ut_probe', 'class ut_probe has\n'
                        ':u(C, S, R) :- L = T1, string(S, _, _), p(L, T1, R);\n'
                        'local\np(A, B, same) :- A == B, !;\np(_, _, diff);\nend.\n')
        R = K.Var()
        self.assertTrue(next(self.m.solve_send(c, 'u', [K.Str('ab'), R, c]), False))
        self.assertEqual(K.deref(R), K.Atom('same'))

    def test_post_queue_order(self):
        # P1's two-list post_queue: first in, first out, also when adds
        # and removes interleave
        q = K.ClassRef('simpos##post_queue')
        Q = K.Var()
        self.assertTrue(next(self.m.solve_send(q, 'create', [Q, q]), False))
        Q = K.deref(Q)
        got = []

        def add(x):
            self.assertTrue(next(self.m.solve_send(Q, 'add_object', [x, Q]), False))

        def remove():
            X = K.Var()
            self.assertTrue(next(self.m.solve_send(Q, 'remove_object', [X, Q]), False))
            got.append(K.deref(X))
        add(1), add(2), remove(), add(3), remove(), remove()
        self.assertEqual(got, [1, 2, 3])


class TestT7(unittest.TestCase):
    """T7, TM-134 §6.6 (2)-(3) and Fig. 6-4 (folios 66-67): a second
    session (psi/tutorial.py t7_script)."""

    @classmethod
    def setUpClass(cls):
        cls.sess, cls.stop, cls.frames = T.run(t7=True)
        cls.m = cls.sess.m

    def test_t7_stop(self):
        # the Hypocycloid's process ended at control-Z; the debugger waits
        self.assertEqual((self.stop.cause, self.stop.detail),
                         ('would suspend', 'no process is ready: <simpos##process> has ended'))

    def test_t7_saved(self):
        # hypocycloid_drawer.esp: version 1 the subroutine form (placed),
        # version 2 what Pmacs saved after edit_keys: the process form,
        # code for code psi/tutorial/hypocycloid_drawer_process.esp
        self.assertEqual(T.saved_files(self.m, 'hypocycloid_drawer.esp'),
                         [(1, T.file_codes(T.file_text('hypocycloid_drawer'))),
                          (2, T.file_codes(T.file_text(T.PROCESS)))])
        self.assertEqual(T.pmacs_echo(self.m), '>sys>user>pmpsi>hypocycloid_drawer.esp.2 > write end')

    def test_t7_text_pane(self):
        # the Librarian's text pane ends with Fig. 6-4's 21 lines: each
        # starts with what the figure shows of it (a debugger window hides
        # the rest from the fourth line on)
        got = T.history(self.m, 'text')[-21:]
        self.assertEqual(len(got), 21)
        self.assertEqual([g[:len(f)] for g, f in zip(got, FIG64_TEXT)], FIG64_TEXT)
        self.assertEqual(got[:3], ['Printed.', 'Input Class Name.', '@ hypocycloid_drawer'])

    def test_t7_catalogued_twice(self):
        # the held library_utility read version 1, then version 2
        sink = T.history(self.m, 'sink')
        self.assertEqual(sink[-4:], ['Catalogging ">sys>user>pmpsi>hypocycloid_drawer.esp.1"...',
                                     '   hypocycloid_drawer',
                                     'Catalogging ">sys>user>pmpsi>hypocycloid_drawer.esp.2"...',
                                     '   hypocycloid_drawer'])

    def test_t7_printed(self):
        # Print with_user_window: its catalogued source text, the one
        # thing printed
        import simpos_fs as FS
        got = [FS.text_of(K.deref(t).codes()) for t in
               _walk(self.m.get_slot(K.ClassRef('simpos##librarian'), 'printed'))]
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0].startswith('class with_user_window has\n'), got[0][:40])
        self.assertTrue(T.file_text('with_user_window').startswith(got[0].rstrip('\n')))

    def test_t7_window(self):
        # the process's window: the prompt for radius 300 (`<299`), the
        # ratio 6, the line end, then `Any key(End=^Z)?` (Fig. 6-4)
        w = self.m.get_slot(K.ClassRef('simpos##window'), 'last')
        h = _walk(self.m.get_slot(w, 'history'))
        self.assertEqual([x.text if isinstance(x, K.Str) else x for x in reversed(h)],
                         ['Ratio(2,3,..<299)= ', '6', '', 'Any key(End=^Z)?'])

    def test_t7_variables(self):
        # the debugger's Variable Window: Fig. 6-4's `Cyc = $hypocycloid_drawer,
        # Proc = $process;` (two lines here)
        C = K.ClassRef('simpos##coordinator')
        (v,) = [w for w in _walk(self.m.get_slot(C, 'windows'))
                if isinstance(K.deref(self.m.get_slot(w, 'title')), K.Str)
                and K.deref(self.m.get_slot(w, 'title')).text == 'Variable Window']
        self.assertEqual([t.text for t in reversed(_walk(self.m.get_slot(v, 'transcript')))],
                         ['Cyc = $hypocycloid_drawer,', 'Proc = $process;'])

    def test_t7_curve(self):
        # Fig. 6-4's six-cusped curve, the centre clear
        rows = self.frames['t7_ratio']
        got = [_ink_near(rows, x, y) for x, y in T7_CUSPS + T7_INNER]
        self.assertEqual(got, [True] * 12)
        self.assertFalse(_ink_near(rows, *T7_CENTRE, r=6))

    def test_t7_killed(self):
        # control-Z: :kill(W) (operate/2, folio 66) took the window off;
        # what it covered is drawn back
        C = K.ClassRef('simpos##coordinator')
        self.assertEqual([w for w in _walk(self.m.get_slot(C, 'windows'))
                          if w.cid == 'simpos##window'], [])
        rows = self.frames['t7_end']
        self.assertEqual([_ink_near(rows, x, y) for x, y in T7_CUSPS + T7_INNER], T7_END_INK)
        self.assertEqual(rows[600:944], self.frames['t7_debugger'][600:944])

    def test_t7_frames(self):
        got = {k: T.frame_sha(v)[:16] for k, v in self.frames.items()}
        self.assertEqual(got, FRAMES7)


class TestHiddenPart(unittest.TestCase):
    """window_pane.esp's hidden-part pane (create_hidden_part/7, 2026-12-03,
    OURS) where no tutorial drive takes it: raised from under another
    window (lifted whole, then laid back: lay/1's hidden-part clause) and
    moved by the manipulator's MOVE (moved/3's hidden-part clause).  Three
    standard_io_windows (the middle one hidden-part, `{under,
    hidden_part}`) are made, raised, moved and killed in a bare PSI side;
    each screen equals the same run's with the middle window saving its
    whole rectangle (the oracle), the end equals the start, and the
    hidden-part pane's under keeps the cut form (only the box over the
    window below it, MEASURED 2026-12-03) where a whole save takes the
    pane's whole rectangle."""

    @staticmethod
    def scenario(hidden):
        import fep_bridge as FB
        import windev
        m = FB.PsiSide().m
        A = K.Atom
        # the empty screen first, as the coordinator's :goal draws it (its
        # stipple, save_memory.esp clear/5, interface_evidence.md F4): a
        # whole save then holds the stipple a cut restore draws
        m.reset()
        assert list(K.call_class_method(m, 'simpos##save_memory', 'clear', [0, 0, 1280, 944]))

        def send(obj, name, *args):
            m.reset()
            return len(list(m.solve_send(obj, name, list(args) + [obj])))

        def make(x, y, w, h, hid=False):
            m.reset()
            opts = K.Cons(K.Vec([A('size'), w, h]), K.Cons(K.Vec([A('position'), x, y]), K.NIL))
            if hid:
                opts = K.Cons(K.Vec([A('under'), A('hidden_part')]), opts)
            ((_o, win),) = K.call_class_method(m, 'simpos##standard_io_window', 'create',
                                               [opts, K.Var()])
            assert send(win, 'activate') == 1
            return win
        C = K.ClassRef('simpos##coordinator')
        fr = windev.device(m).frame
        shots, unders = [], []
        low = make(200, 200, 300, 120)
        send(low, 'write_line', K.Str('the window below'))
        shots.append(list(fr.rows[:944]))
        a = make(300, 250, 240, 100, hid=hidden)
        send(a, 'write_line', K.Str('the hidden-part one'))
        pa = K.deref(m.get_slot(a, 'pane'))
        top = make(350, 280, 100, 40)
        send(top, 'write_line', K.Str('on top'))
        shots.append(list(fr.rows[:944]))
        oks = [send(C, 'select_window', a)]
        shots.append(list(fr.rows[:944]))
        unders.append(str(K.resolve(m.get_slot(pa, 'under'))))
        oks.append(send(pa, 'move_to', 330, 280))
        shots.append(list(fr.rows[:944]))
        unders.append(str(K.resolve(m.get_slot(pa, 'under'))))
        # a move whose new rectangle does not meet the old one, over the
        # window below (Fig. 6-3's frame-to-frame move, 2026-12-14): the
        # device commands it sends are kept
        dev = windev.device(m)
        n0 = len(dev.log)
        oks.append(send(pa, 'move_to', 60, 150))
        moved_log = dev.log[n0:]
        shots.append(list(fr.rows[:944]))
        unders.append(str(K.resolve(m.get_slot(pa, 'under'))))
        # and back (frame to frame too), so the raise of `top` below lifts
        # it over the part `top` covers (lift_over/2: kept_below, show_part)
        oks.append(send(pa, 'move_to', 330, 280))
        shots.append(list(fr.rows[:944]))
        unders.append(str(K.resolve(m.get_slot(pa, 'under'))))
        oks.append(send(C, 'select_window', top))
        shots.append(list(fr.rows[:944]))
        oks += [send(top, 'kill'), send(a, 'kill')]
        shots.append(list(fr.rows[:944]))
        return oks, shots, unders, moved_log

    @classmethod
    def setUpClass(cls):
        cls.hidden = cls.scenario(True)
        cls.whole = cls.scenario(False)

    def test_runs(self):
        self.assertEqual(self.hidden[0], [1] * 7)

    def test_screens_as_whole_saves(self):
        self.assertEqual([h == w for h, w in zip(self.hidden[1], self.whole[1])], [True] * 8)
        self.assertEqual(self.hidden[1][-1], self.hidden[1][0])

    def test_disjoint_move_frame_to_frame(self):
        # window_pane.esp moved/3's frame-to-frame clause (2026-12-14):
        # the pane's 237 x 121 dots are copied in the frame (one frame copy
        # of that size, from the old place to the new) and never saved;
        # the whole-save pane (moved/3's last clause) saves them
        import winfb

        def ops(log):
            return [(op >> 4, a) for op, a in log]
        hid = ops(self.hidden[3])
        self.assertIn((winfb.COPY, [330, 280, 237, 121, 60, 150]), hid)
        self.assertEqual([a for p, a in hid if p == winfb.SAVE and a[3:5] == [237, 121]], [])
        whole = ops(self.whole[3])
        self.assertTrue([a for p, a in whole if p == winfb.SAVE and a[3:5] == [237, 121]])

    def test_unders_cut(self):
        # after the raise (lay/1's hidden-part clause: save_under_below/7)
        # and after the move (moved/3's: save_under/6): the cut form, its
        # box the window below's part under the pane; after the disjoint
        # move (moved/3's frame-to-frame clause, 2026-12-14: save_under/6
        # too) the box is the window below's part under the new place, and
        # after the move back the one it had there
        self.assertEqual(self.hidden[2], [
            '[cut,300,250,237,121,[2,357,1105],[300,250,503,335]]',
            '[cut,330,280,237,121,[2,357,605],[330,280,503,335]]',
            '[cut,60,150,237,121,[1,962,497],[200,200,297,271]]',
            '[cut,330,280,237,121,[2,357,605],[330,280,503,335]]'])
        # without the hidden part: the raise's lay/1 also saves only what
        # covers the window below (save_under_laid/7, the window clean-up
        # milestone, 2026-12-13; was whole, [3,2922,1815]); the moves save
        # whole (moved/3 without the hidden part)
        self.assertEqual(self.whole[2], [
            '[cut,300,250,237,121,[2,357,1105],[300,250,503,335]]', '[3,3277,1815]',
            '[2,5092,1815]', '[3,2172,1815]'])


# Fig. 6-4's Librarian Text, what is legible of each line
# (docs/simpos/printed/listings/tm0134_p68_p71_figs.txt)
FIG64_TEXT = ['Printed.', 'Input Class Name.', '@ hypocycloid_drawer',
              'Input', '@ hypo', 'Regist', 'Regist', 'Input', '@ hypo', 'Compil', 'Compil',
              'Input', '@ hypo', 'Input', '@ hypo', 'Regist', 'Regist', 'Input', '@ hypo',
              'Compil', 'Compil']


def _ink_near(rows, x, y, r=3):
    # the empty screen's stipple dots (save_memory.esp clear/5: rows 8
    # apart, a dot every 8, odd rows offset 4; interface_evidence.md F4)
    # are not ink: their places are left out
    paper = _pixel(rows, 1250, 701)
    return any(_pixel(rows, x + i, y + j) != paper
               for i in range(-r, r + 1) for j in range(-r, r + 1)
               if not _stipple(x + i, y + j))


def _stipple(x, y):
    return y % 8 == 0 and x % 8 == (0 if y % 16 == 0 else 4)


def _pixel(rows, x, y):
    return rows[y] >> (1279 - x) & 1


def _block(rows, x, y, w, h):
    # the W x H dots at (X, Y), a row an integer
    return [rows[y + j] >> (1280 - x - w) & ((1 << w) - 1) for j in range(h)]


def _walk(t):
    out, t = [], K.deref(t)
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


# T5: the Hypocycloid windows' lines, oldest first (test_t5_window)
T5_LINES = [['Ratio(2,3,..<350)= ', '3', ''], ['Ratio(2,3,..<199)= ', '4', '']]
# the save areas in use after Fig. 6-3 (test_t5_save_memory), MEASURED
T5_USED = [[0, 0, 1944], [1, 1944, 3804], [2, 5748, 520], [4, 7380, 20988],
           [3, 35157, 1752], [5, 36909, 14364]]
# the curves' points on the screen, MEASURED 2026-12-03 on the frames:
# Object2's outer circle centred at (217, 244), radius 200 (its window's
# inside at (3, 20), centre_x/y = R+14, R+24); Object1's at (368, 395),
# radius 351
T5_CENTRES = [(368, 395), (217, 244)]
T5_POINTS = [[(217, 444), (417, 244), (17, 244), (217, 44)],          # Object2's cusps
             [(288, 315), (146, 315), (146, 173), (288, 173)],        # its inner points
             [(368, 746), (672, 219), (64, 219)],                     # Object1's cusps
             [(469, 454), (368, 278), (267, 454)]]                    # its inner points
T5_INK = [[True] * 4, [True] * 4, [True, True, False], [True, False, False]]
T5_OBJECT1 = T5_POINTS[2] + T5_POINTS[3]

# each stage's frame (sha256 of the 1280x1024 rows, first 16 hex digits),
# MEASURED 2026-12-03 (P1, T5); docs/simpos/screens/tutorial_*.png are
# these frames
FRAMES = {
    'pmacs_menu': '8d571de430dbcb24',
    'pmacs_sweep': '475d85409be27750',
    'pmacs_window': '9404da5f565302e5',
    'pmacs_editor_menu': '0933bab3670b8a7b',
    'pmacs_list_buffers': 'ae275619b08afc40',
    'pmacs_typed_trigonometric_function': '2f4042cf0428d29d',
    'pmacs_write_prompt_trigonometric_function': '479bd336e7596488',
    'pmacs_saved_trigonometric_function': 'fb8f2d91a4c9f744',
    'pmacs_find_prompt_with_user_window': 'ba50a4336108093c',
    'pmacs_typed_with_user_window': '24b8d84840bde28f',
    'pmacs_saved_with_user_window': 'a045705acfa882f7',
    'pmacs_find_prompt_hypocycloid_drawer': '9a581be97a90ded5',
    'pmacs_typed_hypocycloid_drawer': '813839cf8a82eaeb',
    'pmacs_saved_hypocycloid_drawer': 'd72395cad9083fdf',
    'system_menu': '23e00f58413bad98',
    'librarian': '59c874cc38f2b1aa',
    'catalogue_trigonometric_function': '8a60eb0f9e486b18',
    'compile_trigonometric_function': '863d4805de6675ff',
    'catalogue_with_user_window': 'd3afdacfa6f9f23a',
    'compile_with_user_window': '1979c4d0452780ee',
    'catalogue_hypocycloid_drawer': '2e5b609dbb8333b0',
    'compile_hypocycloid_drawer': '04cd376852554413',
    't5_debugger': 'e8152043b308a68a',
    't5_new': 'd89815f8ea31d138',
    't5_initiate': 'c31f46867e70d352',
    't5_ratio': '686be123ad16efc1',
    't5_new2': '42b2ca3ddf9ba0ce',
    't5_initiate2': 'f3d10d715e0181f0',
    't5_ratio2': '1629a77562726a17',
    # Fig. 6-3's move (2026-12-14): the manipulator, MOVE's outline at
    # (344, 7), the second window moved there (tutorial_t5_moved.png)
    't5_manipulator': '16a291cf1eb9d56d',
    't5_move': '07591cb16e0040ca',
    't5_moved': '4791ec347585aa22',
}

# T7 (2026-12-03): each stage's frame, MEASURED as FRAMES
FRAMES7 = {
    't7_system_menu': '8d571de430dbcb24',
    't7_librarian': 'bff669614f566064',
    'catalogue_trigonometric_function_t7': '1aaa155054660ab8',
    'compile_trigonometric_function_t7': '39d5c5a415cf435c',
    'catalogue_with_user_window_t7': '0dcd004921e70aea',
    'compile_with_user_window_t7': '5207494d91cdf1c9',
    't7_print': 'e0754225265dc16f',
    'catalogue_hypocycloid_drawer_t7': '23b8157d6246e99d',
    'compile_hypocycloid_drawer_t7': '934da9656f7afaef',
    't7_pmacs': 'b4fa2b6f43435a51',
    't7_find': 'c63c4ba1ad5a30a1',
    't7_edited': '06945d3df8e51c16',
    't7_saved': '7225790174bf4b41',
    'catalogue_hypocycloid_drawer_t7_process': '2c9454f3fc196009',
    'compile_hypocycloid_drawer_t7_process': '23db49132f7af96d',
    't7_debugger': 'e12e817ddbede5f6',
    't7_create': '96565ee44aa6b874',
    't7_process': 'e42a75ea233dbb12',
    't7_activate': 'fa631083a6c0f00a',
    't7_ratio': 'ad91e893e172a544',
    't7_end': '72d688964d3e32b7',
}

# T7's curve, ratio 6, radius 300: the outer circle centred at (317, 344)
# (MEASURED as T5's); its six cusps (every 60 degrees from the bottom)
# and six inner points (2R/3 from the centre, between the cusps)
T7_CUSPS = [(317, 644), (57, 494), (57, 194), (317, 44), (577, 194), (577, 494)]
T7_INNER = [(217, 517), (117, 344), (217, 171), (417, 171), (517, 344), (417, 517)]
T7_CENTRE = (317, 344)
# after control-Z (t7_end): the window gone, those points show what lies
# under it (the Librarian's text pane at (577, 194) and (517, 344)); since
# 2026-12-11 (Pmacs P2, a two-row echo area: one text row fewer, so the
# text scrolls one row further) the Pmacs window's line
# `get_ratio(Obj,W,Ratio):- get_ratio(Ob...` lies at (317, 644), re-observed
T7_END_INK = [True, False, False, False, True, False] + [False, False, False, False, True, False]


if __name__ == '__main__':
    unittest.main()
