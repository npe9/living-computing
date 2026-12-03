#!/usr/bin/env python3
"""Tests of the TM-134 tutorial step (recreation plan TA, L1-L3,
2026-12-02): the transcriptions, the class reader, the Librarian program
and the scripted session (psi/tutorial.py).  OURS.

    python3 -I psi/test_tutorial.py           (about 10 s)

1. TA: each runnable file psi/tutorial/<class>.esp differs from its
   PRINTED transcription (docs/simpos/printed/listings/tm0134_p*.esp) only
   on lines marked `% CORRECTED`; the transcriptions' headers cite their
   page.
2. The reader (psi/esp_reader.py class_segments, read_terms): a class
   definition is read as {class, {has, Name, Text}} (ds_bep.esp:2838-2843),
   a `class` inside a comment or a string is not one, and a text with no
   class reads as before.
3. The drive, run once from login: the system menu's `librarian`, then
   Catalogue and Compile for the three classes in TM-134's order.  Pinned:
   the `<< Librarian Text >>` pane's lines (Fig. 6-4's prefixes `Input
   Class Name.`, `@ hypocycloid_drawer`, `Regist`, `Compil`), the held
   library_utility's own transcript (`Catalogging "..."...` and each class
   name, ds_bep.esp), the library's entries (object made, compiled, the
   refused predicates), each stage's frame, and the compiled
   trigonometric_function run: :sin(R) with R = 0.785398 gives 0.707105
   (TM-134 PDF p54, folio 50, PRINTED) to 1e-5, and fails for an integer
   (folio 50 (a): floating_point(R) fails otherwise).

Discriminating (2026-12-02, psi/tools injections via the pim-inject-run
skill; OBSERVED): see the table at the end of
psi/readme/librarian_program.md (`Injections`).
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
        cls.sess, cls.stop, cls.frames = T.run()
        cls.m = cls.sess.m

    def test_stop(self):
        # the session waits for more input after the last stage
        self.assertEqual(self.stop.cause, 'would suspend')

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
        refused = {cid: sorted((k[0], k[1]) for _i, k, _w in e['refused']) for cid, e in cat.items()}
        self.assertEqual(refused, {
            'user##trigonometric_function': [],
            # Ch-#"0": an arithmetic immediate over 255 (espc), and the
            # locals that call it
            'user##with_user_window': [('check_character', 6), ('from_keyin', 3),
                                       ('integer_from_keyin', 2), ('keyin', 6)],
            # set_substring/4: no witnessed opcode
            'user##hypocycloid_drawer': [('initiate', 1)]})

    def test_frames(self):
        got = {k: T.frame_sha(v)[:16] for k, v in self.frames.items()}
        self.assertEqual(got, FRAMES)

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


# each stage's frame (sha256 of the 1280x1024 rows, first 16 hex digits),
# MEASURED 2026-12-02; docs/simpos/screens/tutorial_*.png are these frames
FRAMES = {
    'system_menu': '35e37428977867be',
    'librarian': '8025da450021e582',
    'catalogue_trigonometric_function': '442e0f0b038a0966',
    'compile_trigonometric_function': '70e2da93bc6c359a',
    'catalogue_with_user_window': 'ac91494de3a57850',
    'compile_with_user_window': 'b78cc99c13e5b7b4',
    'catalogue_hypocycloid_drawer': '125729104522cccb',
    'compile_hypocycloid_drawer': '7a387efc30d585b9',
}


if __name__ == '__main__':
    unittest.main()
