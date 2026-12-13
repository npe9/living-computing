#!/usr/bin/env python3
r"""Pmacs's kana-kanji conversion and its mark display (2026-12-12).  OURS.

    python3 -I psi/test_pmacs_kanji.py          (about 2 minutes; each case
                                                 boots the PSI side and
                                                 logs in, as test_pmacs.py)
    python3 -I psi/test_pmacs_kanji.py --shots  the screens of the drive,
                                                 written to
                                                 docs/simpos/screens/

docs/simpos/subsystems/pmacs.md §9 row J (the last of the 21 documented
features) and §4.2 (the mark, owner decision 2 of 2026-12-12).

THE CONVERSION (standard_editor.esp KANA-KANJI CONVERSION,
RECONSTRUCTED-FROM-MANUAL from IPSJ 114007 §4; the dictionary SKK-JISYO,
OURS-SUBSTITUTE, psi/skk_jisyo/README.md, placed by psi/kana_kanji.py
install).  The `kana` harness is a pmacs_window on an empty buffer.  The
drive does what the museum video shows (simpos.wmv@108-116, notes/
video.md §2) with the keys of IPSJ 36239 p6's screen (notes/ipsj.md):
word-processor mode on (PF10, `PF10=ON_OFF`), romaji on (M-x
romaji_mode), `jinnkou` typed (letters in the buffer, as 36239 p6's
`dekikru`), ESC \ (M-\, 36239 p6's echo line: 人工, the reading and the
candidates numbered in the status band), SPACE (人口), PF16 (the pop-up
KANAKAN, the candidates numbered), its 人工 clicked, then `chinou` ESC \
RETURN: 人工知能.  A region (C-@ ... ESC \) is converted in batch
selection (kanji_selection 1) and in sequential selection with a numbered
pick.

THE MARK (window_pane.esp set_marks/2, pmacs_display.esp THE MARK): the
mark and the input start point are each drawn as the cell of the code at
their position in reverse video; where one shares the cursor's cell only
the block cursor shows; the cell is the position's, so it scrolls with the
text.  The `feat` harness of test_pmacs.py.

Injections, OBSERVED 2026-12-12 (pim-inject-run,
tools/injections/pmacs_kanji.json): see that file and pmacs.md §9.4.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import test_pmacs as T  # noqa: E402

KANA_HARNESS = """class m10_kana has
nature as_program;
instance
:goal(P) :-
    :create(#pmacs_window, [title("kana"), size(500, 250), position(100, 100)], W),
    :create(#editor_text_buffer, B, "kana", 0),
    :set_input_buffer(W, B), :activate(W),
    :get_interpreter(W, I), :command_interpret(I);
end."""

PF10, PF16 = 0x810a, 0x8110
ESC, C_AT, C_F, C_N, C_X, C_G, RET = T.ESC, T.C_AT, T.C_F, T.C_N, T.C_X, T.C_G, T.RET
CONV = [ESC, '\\']                # ESC \ (M-\): convert
SCREENS = os.path.join(HERE, '..', 'docs', 'simpos', 'screens')


def jis(s):
    """The JIS codes of S (kana, kanji: their EUC-JP bytes less 0x80 each;
    ASCII through kl0's own table, as typed keys are)."""
    out = []
    for c in s:
        if ord(c) < 128:
            out += K.Str(c).codes()
        else:
            b = c.encode('euc-jp')
            out.append(((b[0] & 0x7f) << 8) | (b[1] & 0x7f))
    return out


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(PmacsKanji(n) for n in sorted(PmacsKanji.__dict__)
                              if n.startswith('test_'))


class PmacsKanji(T.PmacsFeatures):
    M10_HARNESS = dict(T.PmacsFeatures.M10_HARNESS, kana=('exshow', KANA_HARNESS))
    DICTIONARY = True

    def m10_start(self, m, prog, font):
        if self.DICTIONARY:
            import kana_kanji
            kana_kanji.install(m)
        return super().m10_start(m, prog, font)

    # -- helpers -------------------------------------------------------------
    def run_keys(self, prog, *batches):
        """pmacs_run, a batch either keys or a callable of the machine
        giving the events (the menu click, whose place is read when the
        menu is up)."""
        import espc
        import fep_bridge as FB
        import held
        import windev
        member, harness = self.M10_HARNESS[prog]
        psi = FB.PsiSide()
        m = psi.m
        for src in (held.member_text(member), harness):
            ts, failed = espc.compile_text(src, 'simpos')
            self.assertEqual(failed, {})
            for t in ts:
                m.lib.add(t)
        psi.user = [FB.mouse('rr', *FB.MENU_AT), FB.mouse('l', *FB.LOGIN_ITEM_AT)]
        rest = [lambda mm: self.m10_start(mm, prog, True)]
        rest += [b if callable(b) else list(b) for b in batches]
        if len(rest) > 1:
            rest[1] = [FB.mouse('l', *self.M10_CLICK)] + rest[1]

        def exchange(out):
            if rest and not psi.shell:
                b = rest.pop(0)
                psi.shell, psi.getl = list(b(m) if callable(b) else b), True
            return []
        psi.run(exchange)
        self.assertEqual((rest, psi.shell), ([], []))
        return m, windev.device(m).frame

    def kana(self, *xs, then=()):
        # word-processor mode and romaji on, then XS
        return self.run_keys('kana', self.k(*([PF10] + self.mx('romaji_mode') + list(xs))), *then)

    def plain(self, *xs):
        # romaji on, word-processor mode off
        return self.run_keys('kana', self.k(*(self.mx('romaji_mode') + list(xs))))

    def kstate(self, m):
        # (the buffer's codes, the point, the mark, the input start point)
        w = self.m10_window(m)
        B = m.get_slot(m.get_slot(w, 'interpreter'), 'buffer')
        v = K.Var()
        self.assertTrue(self.send(m, B, 'contents', v))
        return (K.resolve(v).codes(), K.deref(m.get_slot(B, 'point')),
                K.deref(m.get_slot(B, 'mark')), K.deref(m.get_slot(B, 'input_start')))

    @staticmethod
    def click_item(i):
        # a left click on the pop-up's item I (menu_pane.esp cell_at/5)
        def f(m):
            import fep_bridge as FB
            M = m.get_slot(K.ClassRef('simpos##coordinator'), 'menu_pane')
            x, w, top, ch = (K.resolve(m.get_slot(M, k)) for k in ('x', 'w', 'items_top', 'ch'))
            return [FB.mouse('l', x + w // 2, top + i * (ch + 2) + ch // 2)]
        return f

    def menu_labels(self, m):
        M = m.get_slot(K.ClassRef('simpos##coordinator'), 'menu_pane')
        (col,) = self._walk(m.get_slot(M, 'columns'))
        return [K.deref(item.args[0]).codes() for item in self._walk(col)]

    def cell_inverted(self, m, fr, col, row):
        # the text cell (COL, ROW) mostly black: drawn in reverse video (a
        # kana or kanji cell, which read_cells does not read back)
        import windev
        import winfb
        P = m.get_slot(self.m10_window(m), 'pane')
        left, top = (m.get_slot(P, k) for k in ('left', 'top'))
        cw, ch = windev.cell_of(winfb.test_11())
        x, y = left + col * cw, top + row * ch
        dots = sum(bin((fr.rows[y + j] >> (winfb.W - x - cw)) & ((1 << cw) - 1)).count('1')
                   for j in range(ch))
        return 2 * dots > cw * ch

    @staticmethod
    def band(fr):
        # the status band's rows (944 on), as ints
        return fr.rows[944:]

    def cursor_cell(self, m):
        P = m.get_slot(self.m10_window(m), 'pane')
        return (K.deref(m.get_slot(P, 'row')), K.deref(m.get_slot(P, 'col')))

    # -- the dictionary --------------------------------------------------------
    def test_dictionary_numbers(self):
        # psi/skk_jisyo/README.md's numbers and checksums are those of the
        # files committed and of the dictionary file made from them
        import kana_kanji
        self.assertEqual(kana_kanji.main(['check']), 0)
        lines = dict(kana_kanji.lines())
        self.assertEqual(lines[tuple(jis('じんこう'))][:2], [tuple(jis('人工')), tuple(jis('人口'))])

    # -- §9 row J: while typing (word-processor mode) ------------------------
    def test_romaji_typed(self):
        # `jinnkou` stays letters as it is typed; the input start point is
        # at 0, drawn reversed (the `j`), the cursor after the letters
        m, fr = self.kana('jinnkou')
        self.assertEqual(self.kstate(m), (jis('jinnkou'), 7, K.Atom('none'), 0))
        rows, rev = self.m10_rows(m, fr)
        self.assertEqual((rows[0], sorted(rev)), ('jinnkou', [(0, 0), (0, 7)]))

    def test_next_candidate(self):
        # ESC \ converts: 人工 (M's first), the candidates in the band;
        # SPACE: 人口; a digit takes that numbered one (2: 沈香)
        m, fr0 = self.kana('jinnkou')
        m, fr = self.kana('jinnkou', *CONV)
        self.assertEqual(self.kstate(m)[:2], (jis('人工'), 2))
        self.assertNotEqual(self.band(fr), self.band(fr0))
        m, fr = self.kana('jinnkou', *CONV, ' ')
        self.assertEqual(self.kstate(m)[:2], (jis('人口'), 2))
        m, fr = self.kana('jinnkou', *CONV, '2')
        self.assertEqual(self.kstate(m), (jis('沈香'), 2, K.Atom('none'), K.Atom('none')))
        # the band drawn again as before the conversion
        self.assertEqual(self.band(fr), self.band(fr0))

    def test_candidate_menu(self):
        # PF16: every candidate, numbered, in the pop-up KANAKAN (36239 p6),
        # the reading last; the one clicked is taken
        m, fr = self.kana('jinnkou', *CONV, PF16)
        labels = self.menu_labels(m)
        self.assertEqual((labels[0], labels[1], labels[-1]),
                         (jis('0.  人工'), jis('1.  人口'), jis('7.  じんこう')))
        self.assertEqual(len(labels), 8)
        M = m.get_slot(K.ClassRef('simpos##coordinator'), 'menu_pane')
        self.assertEqual(K.resolve(m.get_slot(M, 'title')).codes(), jis('KANAKAN'))
        m, fr = self.kana('jinnkou', *CONV, ' ', PF16, then=[self.click_item(0)])
        self.assertEqual(self.kstate(m)[:2], (jis('人工'), 2))
        m, fr = self.kana('jinnkou', *CONV, PF16, then=[self.click_item(7)])
        self.assertEqual(self.kstate(m)[:2], (jis('じんこう'), 4))

    def test_video_sequence(self):
        # the museum video: 人工, then 人工知能 (simpos.wmv@114-116); no
        # mark is set by a conversion while typing, no input is left pending
        m, fr = self.kana('jinnkou', *CONV, RET, 'chinou', *CONV, RET)
        self.assertEqual(self.kstate(m), (jis('人工知能'), 4, K.Atom('none'), K.Atom('none')))

    def test_quit_and_other_key(self):
        # C-g, or PF7 (`PF7=CANCEL`), puts the kana back; another key takes
        # the candidate shown and is then done (`a`: a new input begins
        # after 人工)
        m, fr = self.kana('jinnkou', *CONV, ' ', C_G)
        self.assertEqual(self.kstate(m)[:2], (jis('じんこう'), 4))
        m, fr = self.kana('jinnkou', *CONV, 0x8107)
        self.assertEqual(self.kstate(m)[:2], (jis('じんこう'), 4))
        m, fr = self.kana('jinnkou', *CONV, 'a')
        self.assertEqual(self.kstate(m), (jis('人工a'), 3, K.Atom('none'), 2))

    # -- §9 row J: a region ----------------------------------------------------
    def test_region_batch(self):
        # batch selection (kanji_selection 1): `abc` then the region
        # `kanjichinou` (the mark after `abc`): only the region is converted,
        # both pieces at once (漢字 知能); the mark at its start, the point
        # at its end
        m, fr = self.plain(*(self.mx('set_variable', 'kanji_selection', '1')
                             + ['abc', C_AT, 'kanjichinouxy', T.C_B, T.C_B] + CONV))
        self.assertEqual(self.kstate(m)[:3], (jis('abc漢字知能xy'), 7, 3))

    def test_region_sequential(self):
        # sequential selection: piece by piece; `2` takes 監事 for かんじ
        # (漢字 幹事 監事 ...), RETURN 知能 for ちのう
        m, fr = self.plain(C_AT, 'kanjichinou', *CONV, '2', RET)
        self.assertEqual(self.kstate(m)[:3], (jis('監事知能'), 4, 0))
        # without romaji the letters are not read: nothing found, unchanged
        m, fr = self.run_keys('kana', self.k(C_AT, 'kanji', *CONV))
        self.assertEqual(self.kstate(m)[0], jis('kanji'))

    def test_no_dictionary(self):
        # with no dictionary file the conversion changes nothing
        self.DICTIONARY = False
        m, fr = self.kana('jinnkou', *CONV)
        self.assertEqual(self.kstate(m)[0], jis('jinnkou'))
        self.assertEqual(self.pm_echo(m, fr), 'No dictionary')

    # -- §4.2: the mark --------------------------------------------------------
    def test_mark_drawn(self):
        # C-@ at `f`, three C-f: the mark's cell (0, 0) reversed, the cursor
        # at (0, 3)
        m, fr = self.feat(C_AT, C_F, C_F, C_F)
        rows, rev = self.m10_rows(m, fr)
        self.assertEqual((sorted(rev), self.cursor_cell(m)), ([(0, 0), (0, 3)], (0, 3)))

    def test_mark_exchange(self):
        # C-x C-x: the point at 0 (the cursor there), the mark at 3
        m, fr = self.feat(C_AT, C_F, C_F, C_F, C_X, C_X)
        rows, rev = self.m10_rows(m, fr)
        self.assertEqual(self.pm_state(m)[1:], (0, 3))
        self.assertEqual((sorted(rev), self.cursor_cell(m)), ([(0, 0), (0, 3)], (0, 0)))

    def test_mark_same_cell(self):
        # the mark at the point: only the block cursor (one reversed cell)
        m, fr = self.feat(C_AT)
        rows, rev = self.m10_rows(m, fr)
        self.assertEqual((sorted(rev), self.cursor_cell(m)), ([(0, 0)], (0, 0)))

    def test_mark_scroll(self):
        # the mark at `para two` (line 3), then the point taken 10 lines
        # below the text's end (line 14 of 13 rows): the text scrolls up and
        # the mark's cell with it, on the row that shows `para two`
        m, fr = self.feat(C_N, C_N, C_N, C_AT, ESC, '>', *([RET] * 10))
        rows, rev = self.m10_rows(m, fr)
        D = m.get_slot(self.m10_window(m), 'display')
        top = K.deref(m.get_slot(D, 'top'))
        self.assertGreater(top, 0)
        self.assertEqual(rows[3 - top], 'para two')
        self.assertEqual(sorted(rev), sorted([(3 - top, 0), self.cursor_cell(m)]))
        # far enough that line 3 is off the screen: no mark cell
        m, fr = self.feat(C_N, C_N, C_N, C_AT, ESC, '>', *([RET] * 30))
        rows, rev = self.m10_rows(m, fr)
        self.assertEqual(sorted(rev), [self.cursor_cell(m)])


def shots():
    """The drive's screens, docs/simpos/screens/pmacs_7..12_*.png."""
    import windev

    class S(PmacsKanji):
        def runTest(self):
            pass
    t = S()
    steps = [
        ('pmacs_7_romaji_typed', lambda: t.kana('jinnkou')),
        ('pmacs_8_first_candidate', lambda: t.kana('jinnkou', *CONV)),
        ('pmacs_9_next_candidate', lambda: t.kana('jinnkou', *CONV, ' ')),
        ('pmacs_10_candidate_menu', lambda: t.kana('jinnkou', *CONV, ' ', PF16)),
        ('pmacs_11_menu_chosen', lambda: t.kana('jinnkou', *CONV, ' ', PF16, then=[t.click_item(0)])),
        ('pmacs_12_jinkou_chinou', lambda: t.kana('jinnkou', *CONV, RET, 'chinou', *CONV, RET)),
        ('pmacs_13_region_batch', lambda: t.plain(*(t.mx('set_variable', 'kanji_selection', '1')
                                                    + ['abc', C_AT, 'kanjichinou'] + CONV))),
        ('pmacs_14_mark', lambda: t.feat(C_AT, C_F, C_F, C_F, C_N)),
    ]
    for name, f in steps:
        m, fr = f()
        path = os.path.join(SCREENS, name + '.png')
        with open(path, 'wb') as out:
            out.write(windev.png_bytes(fr))
        print(path)


if __name__ == '__main__':
    if sys.argv[1:] == ['--shots']:
        shots()
    else:
        unittest.main()
