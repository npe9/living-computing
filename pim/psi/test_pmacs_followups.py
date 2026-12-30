#!/usr/bin/env python3
r"""The Pmacs follow-ups (2026-12-14, owner "do recommended" 2026-12-13).
OURS.

    python3 -I psi/test_pmacs_followups.py          (about 2 minutes; each
                                                     case boots the PSI
                                                     side and logs in, as
                                                     test_pmacs.py)
    python3 -I psi/test_pmacs_followups.py --shots  the screens, written to
                                                     docs/simpos/screens/

docs/handoff/pim-2026-12-13.md "Next": four items, each in
docs/simpos/subsystems/pmacs.md §9.2 row J / §9.6.

(a) THE UNDERLINE (editor_text_buffer.esp THE TEXT BEING CONVERTED,
    window_pane.esp set_underlines/2): while a sequential conversion
    chooses, the text being converted is underlined, the text after it
    not (IPSJ 36239 p6, SCREENSHOT); when the conversion ends the line
    goes (simpos.wmv@114, SCREENSHOT; INFERENCE).
(b) THE KEYBOARD HANDLER (kana_kanji_keyboard.esp): PF10 turns the
    handler's conversion on in a window that is not a Pmacs window (the
    `kbd` harness, a standard_io_window reading lines); the letters wait
    in the band (`>jinnkou_`, simpos.wmv@108-113), SPACE converts, the
    options in the band, a digit or RETURN gives the window the text as
    typed keys; PF0-PF6 the seven kinds of conversion of TM-090 PDF p72-73
    (PF0 KANJI and PF1 TANGO PRINTED, the other keys INFERENCE), PF0-PF4 in
    Pmacs too; what was chosen last comes first the next time (PRINTED,
    ibid.; both share the dictionary's memory).
(c) THE LABEL FONT (pmacs_window.esp set_label_font/2): a pmacs_window
    made with superior(S), as Utter's dialogue window (tour WIN.esp:76)
    and ICOTEXT's p_window (select_win.esp:67-74), hands the font to its
    inferior form, whose label strip is then the font's line plus 4.
(d) THE PRESSED BUFFER (pmacs_window.esp refresh/1): a pmacs_window's
    inferior form shows the buffer the editor visits, not the window's
    first buffer, when it is flashed (PAPYRUS's press, my_prover.esp.1:
    183-195, my_press.esp.1:83-86: `*` put before goal 1, then the
    window shown; until 2026-12-14 the pane kept `1.`).

Injections, OBSERVED 2026-12-14 (pim-inject-run,
tools/injections/pmacs_followups.json): see that file and pmacs.md §9.7.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import test_pmacs as T  # noqa: E402
import test_pmacs_kanji as KJ  # noqa: E402
from test_pmacs_kanji import jis, CONV, PF10, RET  # noqa: E402

PF0, PF1, PF2, PF3, PF4, PF5, PF6, PF7 = range(0x8100, 0x8108)
SCREENS = KJ.SCREENS




# (b) a window that is not a Pmacs window: two lines read and kept
KBD_HARNESS = """class m10_kbd has
nature as_program;
attribute lines := [];
:keep(Class, L) :- melt(Class!lines, Ls), freeze([L | Ls], F), Class!lines := F;
instance
:goal(P) :-
    :create(#standard_io_window, [title("kbd"), size(500, 250), position(100, 100)], W),
    :activate(W),
    :getl(W, L1), :keep(#m10_kbd, L1),
    :getl(W, L2), :keep(#m10_kbd, L2),
    :getl(W, _);
end."""

# (c), (d): a pmacs_window inside a superior window (its inferior form),
# made as Utter's dialogue window is (tour WIN.esp:14-20 the superior's
# natures, :84-99 the window: create_with_input/5, label font kanji_16, a
# kanji title) and
# PAPYRUS's main text window (a second buffer visited, `*` put before
# `1.` after it is drawn, then flash/1)
INNER = """class m10_@NAME@_window has
nature with_border, as_superior, as_mouse_input, with_default_mouse, inferior_window;
end.
class m10_@NAME@ has
nature as_program;
instance
:goal(P) :-
    :create(#m10_@NAME@_window, [position(100, 100), size(600, 300)], S),
    :get_inside_size(S, Iw, Ih),
    :create_with_input(#pmacs_window, [size(Iw, Ih), nature([with_superior_input_buffer]), superior(S)], _, S, W),
@FONT@
    :set_title(W, "@TITLE@"),
    :create(#editor_text_buffer, B, "proof", 0),
    :insert_string(B, "@TEXT@"),
    :set_input_buffer(W, B),
    :activate(S), :activate(W),
@PRESS@
    :get_inside_size(S, _, _);
end."""


def inner(name, font=True, text='1.', press=True):
    return INNER.replace('@NAME@', name).replace(
        '@FONT@', '    :create(#font, ">sys>font>kanji_16.font", F),\n    :set_label_font(W, F),'
        if font else '').replace(
        '@TITLE@', '対話ウインドウ').replace('@TEXT@', text).replace(
        '@PRESS@', '    :move_to(B, 0), :insert_string(B, "*"), :flash(W),' if press else '')


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(PmacsFollowups(n) for n in sorted(PmacsFollowups.__dict__)
                              if n.startswith('test_'))


class PmacsFollowups(KJ.PmacsKanji):
    M10_HARNESS = dict(KJ.PmacsKanji.M10_HARNESS,
                       kbd=('exshow', KBD_HARNESS),
                       inner=('exshow', inner('inner')),
                       inner_plain=('exshow', inner('inner_plain', font=False)),
                       )

    def m10_start(self, m, prog, font):
        # the inner harnesses open kanji_16.font, as every IFS application
        # run does (mendels.install_fonts: psi/kanji_font.py's)
        if prog.startswith('inner'):
            import kanji_font
            kanji_font.install(m)
        return super().m10_start(m, prog, font)

    # -- helpers ---------------------------------------------------------
    def underlined(self, m, fr, col, row):
        # the text cell (COL, ROW): its last dot row inverted from the
        # cell's ground: all set on a plain cell, all clear on a reversed
        # one (the mark, the input start point, the block cursor)
        import windev
        import winfb
        P = m.get_slot(self.m10_window(m), 'pane')
        left, top = (m.get_slot(P, k) for k in ('left', 'top'))
        cw, ch = windev.cell_of(winfb.test_11())
        x, y = left + col * cw, top + row * ch
        mask = (1 << cw) - 1

        def bits(j):
            return (fr.rows[y + j] >> (winfb.W - x - cw)) & mask
        if self.cell_inverted(m, fr, col, row):
            return bits(ch - 1) == 0
        return bits(ch - 1) == mask

    def kbd(self, *xs):
        return self.run_keys('kbd', self.k(*xs))

    def kbd_lines(self, m):
        # the lines the kbd window read, oldest first, as JIS codes
        return [K.resolve(s).codes() for s in
                reversed(self._walk(m.get_slot(K.ClassRef('simpos##m10_kbd'), 'lines')))]

    def kbd_mode(self, m):
        return K.deref(m.get_slot(K.ClassRef('simpos##kana_kanji_keyboard'), 'switch'))

    def band_text(self, m, fr, row):
        # the status band's row ROW (0, 1) read back in its font (ASCII only)
        import windev
        import winfb
        class Inverted:
            # the band is white on black: read back from the dots inverted
            rows = [r ^ ((1 << winfb.W) - 1) for r in fr.rows]
        return windev.read_cells(Inverted, 8, (952, 974)[row], 60, 1, winfb.test_11())[0].rstrip()

    def inner_form(self, m):
        # the inferior form of the run's pmacs_window: the first
        # inferior_io_form reached from the coordinator's windows' slots
        seen, todo = set(), list(self._walk(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows')))
        while todo:
            o = todo.pop(0)
            if id(o) in seen:
                continue
            seen.add(id(o))
            if o.cid.endswith('inferior_io_form'):
                return o
            for v in map(K.deref, o.slots or []):
                todo += [x for x in ([v] if isinstance(v, K.Instance) else self._walk(v))
                         if isinstance(x, K.Instance)]
        return None

    # -- (a) the underline ----------------------------------------------------
    def test_underline_while_choosing(self):
        # ESC \ on `jinnkou`: 人工 shown (cells 0-1) underlined while the
        # choice waits; the cursor after it (cell 2) not
        m, fr = self.kana('jinnkou', *CONV)
        self.assertEqual(self.kstate(m)[:2], (jis('人工'), 2))
        self.assertEqual([self.underlined(m, fr, c, 0) for c in range(3)], [True, True, False])
        # SPACE: 人口, still underlined
        m, fr = self.kana('jinnkou', *CONV, ' ')
        self.assertEqual([self.underlined(m, fr, c, 0) for c in range(3)], [True, True, False])

    def test_underline_whole_conversion(self):
        # a region of two pieces, かんじ then ちのう: while the first is
        # chosen, 漢字 and the kana ちのう after it are underlined (the text
        # being converted, 36239 p6's `洗濯する事が`); `xy` after it not
        m, fr = self.plain(C_AT_, 'kanjichinou', 'xy', T.C_B, T.C_B, *CONV)
        self.assertEqual(self.kstate(m)[0], jis('漢字ちのうxy'))
        cursor = self.cursor_cell(m)
        under = [self.underlined(m, fr, c, 0) for c in range(7)]
        self.assertEqual(cursor, (0, 2))
        self.assertEqual(under[:2] + under[3:], [True, True, True, True, False, False])

    def test_underline_gone_after(self):
        # RETURN (the video's 人工) or PF7 ends the conversion: no line;
        # the buffer's converting span cleared
        for keys in ((RET,), (PF7,), ('a',)):
            m, fr = self.kana('jinnkou', *(CONV + list(keys)))
            self.assertEqual([self.underlined(m, fr, c, 0) for c in range(4)], [False] * 4, keys)
            w = self.m10_window(m)
            B = m.get_slot(m.get_slot(w, 'interpreter'), 'buffer')
            self.assertEqual(K.deref(m.get_slot(B, 'converting')), K.Atom('none'))

    # -- (b) MANAGE_KEY in Pmacs -------------------------------------------------
    def test_manage_keys_pmacs(self):
        # PF3: the reading じんこう; PF4: ジンコウ; PF1 (TANGO, TM-090 PDF p73)
        # the words again, from 人口 back to 人工; PF0 (KANJI) its one single
        # kanji, 樒; none for とうきょう: it beeps and the choice goes on
        m, fr = self.kana('jinnkou', *CONV, PF3, RET)
        self.assertEqual(self.kstate(m)[:2], (jis('じんこう'), 4))
        m, fr = self.kana('jinnkou', *CONV, PF4, RET)
        self.assertEqual(self.kstate(m)[:2], (jis('ジンコウ'), 4))
        m, fr = self.kana('jinnkou', *CONV, ' ', PF1, RET)
        self.assertEqual(self.kstate(m)[:2], (jis('人工'), 2))
        m, fr = self.kana('jinnkou', *CONV, PF0, RET, 'toukyou', *CONV, PF0, RET)
        self.assertEqual(self.kstate(m)[:2], (jis('樒東京'), 3))

    def test_learning_pmacs(self):
        # TM-090 PDF p73, last in, first out: 人口 chosen once is the first
        # candidate the next time
        m, fr = self.kana('jinnkou', *CONV, ' ', RET, 'jinnkou', *CONV, RET)
        self.assertEqual(self.kstate(m)[0], jis('人口人口'))

    # -- (b) the keyboard handler -----------------------------------------------
    def test_handler_off_by_default(self):
        # with the handler off, letters reach the window as typed
        m, fr = self.kbd('jinkou', RET)
        self.assertEqual(self.kbd_lines(m), [jis('jinkou')])
        self.assertEqual(self.kbd_mode(m), K.Atom('off'))

    def test_handler_letters_in_band(self):
        # PF10, `jinnkou`: the letters wait in the band, `>jinnkou_` (the
        # video), not in the window's line
        m, fr = self.kbd(PF10, 'jinnkou')
        self.assertEqual(self.kbd_mode(m), K.Atom('on'))
        self.assertEqual(self.band_text(m, fr, 0), '>jinnkou_')
        self.assertEqual(self.band_text(m, fr, 1),
                         '>MENU(PF16) PF10=ON_OFF, PF0-PF6=MANAGE_KEY, PF7=CANCEL.')
        self.assertEqual(self.kbd_lines(m), [])

    def test_handler_converts(self):
        # SPACE converts (人工 first), SPACE again 人口, RETURN gives the
        # window 人口; the window's RETURN ends its line
        m, fr = self.kbd(PF10, 'jinnkou', ' ', ' ', RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('人口')])
        # a digit takes that option: 2 is 沈香 (SKK-JISYO's order)
        m, fr = self.kbd(PF10, 'jinnkou', ' ', '2', 'chinou', ' ', RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('沈香知能')])

    def test_handler_kana_and_cancel(self):
        # PF3 the reading, PF4 katakana; RETURN on letters gives the kana
        # unconverted; PF7 drops the letters; DEL takes one back
        m, fr = self.kbd(PF10, 'jinnkou', ' ', PF4, RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('ジンコウ')])
        m, fr = self.kbd(PF10, 'jinnkou', ' ', PF3, RET, 'kax', 127, RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('じんこうか')])
        m, fr = self.kbd(PF10, 'abc', PF7, 'a', RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('あ')])

    def test_handler_kinds(self):
        # TM-090 PDF p73 §4 and Fig. 2: a function key converts what is
        # buffered.  PF0 KANJI: 山; PF1 TANGO: the first word, 耶麻; とうきょう
        # is no single kanji (it beeps and the letters stay); PF2 a phrase,
        # its particle kept
        m, fr = self.kbd(PF10, 'yama', PF0, RET, 'yama', PF1, RET, 'toukyou', PF0, PF1, RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('山耶麻東京')])
        m, fr = self.kbd(PF10, 'sakurani', PF2, RET, 'sakura', PF4, RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('桜にサクラ')])

    def test_handler_codes(self):
        # by row-cell code (PF5: 亜 is row 16 cell 1) and by JIS code (PF6:
        # 3021), JIS X 0208; the digits are buffered, not given to the window
        m, fr = self.kbd(PF10, '1601', PF5, RET, '3021', PF6, RET, '30', PF5, PF7, RET)
        self.assertEqual(self.kbd_lines(m), [jis('亜亜')])

    def test_handler_learning(self):
        # last in, first out (TM-090 PDF p73): 人口, then 沈香, chosen (the digit
        # takes it, so the RETURN after it ends the window's line): the next
        # time 沈香, 人口, 人工; the reading is never moved up
        m, fr = self.kbd(PF10, 'jinnkou', ' ', ' ', RET, 'jinnkou', ' ', '2', RET,
                         'jinnkou', ' ', RET, 'jinnkou', ' ', ' ', RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('人口沈香'), jis('沈香人口')])
        m, fr = self.kbd(PF10, 'jinnkou', PF3, RET, 'jinnkou', ' ', RET, RET)
        self.assertEqual(self.kbd_lines(m), [jis('じんこう人工')])

    def test_handler_other_key_and_off(self):
        # another key takes the option shown and is then typed (`.`); PF10
        # again turns the handler off: letters go to the window as typed
        m, fr = self.kbd(PF10, 'jinnkou', ' ', '.', RET, PF10, 'ok', RET)
        self.assertEqual(self.kbd_lines(m), [jis('人工.'), jis('ok')])
        self.assertEqual(self.kbd_mode(m), K.Atom('off'))

    def test_handler_leaves_pmacs(self):
        # in a Pmacs window PF10 is Pmacs's own (word-processor mode): the
        # handler stays off and the letters go into the buffer
        m, fr = self.kana('jinnkou')
        self.assertEqual(self.kbd_mode(m), K.Atom('off'))
        self.assertEqual(self.kstate(m)[0], jis('jinnkou'))

    # -- (c) the label font --------------------------------------------------------
    def test_label_font_inner_form(self):
        # set_label_font/2 on a pmacs_window inside a window: its inferior
        # form takes the font, its label strip 16 + 4 dots high
        m, fr, _ = self.pmacs_run('inner')
        I = self.inner_form(m)
        F = K.deref(m.get_slot(I, 'label_font'))
        self.assertIsInstance(F, K.Instance)
        self.assertEqual(K.deref(m.get_slot(F, 'height')), 16)
        m2, fr2, _ = self.pmacs_run('inner_plain')
        self.assertEqual(K.deref(m2.get_slot(self.inner_form(m2), 'label_font')), 0)
        self.assertNotEqual(fr.rows, fr2.rows)

    # -- (d) the pressed buffer --------------------------------------------------
    @staticmethod
    def text_found(fr, text):
        # TEXT read back somewhere in the inner window's first text row
        # (the form's inside starts near (104, 124): searched, not pinned)
        import windev
        return any(windev.read_cells(fr, x, y, len(text), 1)[0] == text
                   for y in range(112, 140) for x in range(100, 112))

    def test_pressed_buffer_shown(self):
        # `*` put before `1.` in the visited buffer (a second buffer, as
        # PAPYRUS's proof buffer), then flash/1: the form shows `*1.`
        # (before 2026-12-14 it drew the window's first buffer, empty)
        m, fr, _ = self.pmacs_run('inner')
        self.assertTrue(self.text_found(fr, '*1.'))


C_AT_ = T.C_AT


def shots():
    """The follow-ups' screens, docs/simpos/screens/pmacs_15..19_*.png."""
    import windev

    class S(PmacsFollowups):
        def runTest(self):
            pass
    t = S()
    steps = [
        ('pmacs_15_underline', lambda: t.plain(C_AT_, 'kanjichinou', 'xy', T.C_B, T.C_B, *CONV)),
        ('pmacs_16_handler_letters', lambda: t.kbd(PF10, 'jinnkou')),
        ('pmacs_17_handler_choice', lambda: t.kbd(PF10, 'jinnkou', ' ', ' ')),
        ('pmacs_18_handler_taken', lambda: t.kbd(PF10, 'jinnkou', ' ', ' ', RET)),
        ('pmacs_19_label_font', lambda: t.pmacs_run('inner')[:2]),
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
