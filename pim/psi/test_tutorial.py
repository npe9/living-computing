#!/usr/bin/env python3
"""Tests of the TM-134 tutorial step (recreation plan TA, L1-L3,
2026-12-02; P1 and T5, 2026-12-03): the transcriptions, the class
reader, the Librarian program, the Pmacs program and the scripted session
(psi/tutorial.py).  OURS.

    python3 -I psi/test_tutorial.py           (about 95 s: the drive types
                                               the three files key by key)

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

Discriminating (2026-12-02, psi/tools injections via the pim-inject-run
skill; OBSERVED): see the tables at the end of
psi/readme/librarian_program.md (`Injections`) and
psi/readme/pmacs_program.md (`Injections`, P1 and T5, 2026-12-03).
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

    def test_drive_files_are_ascii(self):
        for name in T.CLASSES:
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
        # C-x C-w); C-x C-f made one buffer for each of the other two
        pool = _walk(self.m.get_slot(K.ClassRef('simpos##editor_text_buffer'), 'pool'))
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

    def test_t5_window(self):
        # the object's window (standin/window.esp, the newest made): its
        # lines, oldest first: the prompt with the radius less one (folio
        # 60; Fig. 6-3 prints `Ratio(2,3,..<350)= ` for 351, here the
        # default 200), the digit written back by keyin/6, the line ended
        # by key#lf
        w = self.m.get_slot(K.ClassRef('simpos##window'), 'last')
        h = _walk(self.m.get_slot(w, 'history'))
        lines = [x.text if isinstance(x, K.Str) else x for x in reversed(h)]
        self.assertEqual(lines, T5_LINES)

    def test_t5_curve(self):
        # the drawn curve in the last frame: ink at the three cusps of
        # the ratio-3 hypocycloid (on the outer circle, 120 degrees apart,
        # one at its bottom, Fig. 6-3) and at its three points nearest
        # the centre (R/3 from it, opposite the cusps: only the curve
        # passes there, not the outer or the rolling circle), none about
        # the centre
        rows = self.frames['t5_ratio']
        paper = _pixel(rows, 100, 700)

        def ink_near(x, y, r=3):
            return any(_pixel(rows, x + i, y + j) != paper
                       for i in range(-r, r + 1) for j in range(-r, r + 1))
        got = ([ink_near(x, y) for x, y in T5_CUSPS + T5_INNER]
               + [ink_near(*T5_CENTRE, r=6)])
        self.assertEqual(got, [True] * 6 + [False])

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


def _pixel(rows, x, y):
    return rows[y] >> (1279 - x) & 1


def _walk(t):
    out, t = [], K.deref(t)
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


# T5: the Hypocycloid window's lines, oldest first (test_t5_window)
T5_LINES = ['Ratio(2,3,..<199)= ', '3', '']
# the cusps and the centre on the screen, MEASURED 2026-12-03 on the
# t5_ratio frame (the outer circle's centre (724, 576), radius 200)
T5_CUSPS = [(724, 776), (551, 476), (897, 476)]
T5_INNER = [(724, 510), (781, 609), (667, 609)]   # 66 dots out at 270, 30, 150 degrees
T5_CENTRE = (724, 576)

# each stage's frame (sha256 of the 1280x1024 rows, first 16 hex digits),
# MEASURED 2026-12-03 (P1, T5); docs/simpos/screens/tutorial_*.png are
# these frames
FRAMES = {
    'pmacs_menu': '35e37428977867be',
    'pmacs_sweep': '60f5ffc4edd87fbf',
    'pmacs_window': '056eaa33bcc0ab07',
    'pmacs_editor_menu': '5046e2ea5b5cb719',
    'pmacs_list_buffers': 'a0a6be13a2c1e8b8',
    'pmacs_typed_trigonometric_function': '31ecac5651d7791b',
    'pmacs_write_prompt_trigonometric_function': 'afe5452cb090e0d0',
    'pmacs_saved_trigonometric_function': '76e94cbd1cfcdd63',
    'pmacs_find_prompt_with_user_window': 'eed2632b84966450',
    'pmacs_typed_with_user_window': 'c4f92c79e9cffeaa',
    'pmacs_saved_with_user_window': '3b201fda89d5a994',
    'pmacs_find_prompt_hypocycloid_drawer': '4e55dd4715d85d57',
    'pmacs_typed_hypocycloid_drawer': '94e54282cf57ead6',
    'pmacs_saved_hypocycloid_drawer': 'a9677db9c859266b',
    'system_menu': '059a0327e7abcce3',
    'librarian': '9343be8ce32879e3',
    'catalogue_trigonometric_function': 'c4d6727f53e526e1',
    'compile_trigonometric_function': 'e41c832867cc4d0e',
    'catalogue_with_user_window': 'fd2a0441c4e5771a',
    'compile_with_user_window': '16827ae63470528b',
    'catalogue_hypocycloid_drawer': '569be93ca742f8a3',
    'compile_hypocycloid_drawer': '194ed23c592b16f3',
    't5_debugger': '4de00519abeb3cf8',
    't5_new': '484896c3d363cf7d',
    't5_initiate': 'e7c5761e159de115',
    't5_ratio': 'd7e376651cf6e9c5',
}


if __name__ == '__main__':
    unittest.main()
