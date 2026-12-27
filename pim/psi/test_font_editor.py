"""REC-S19, the PSI font editor rebuilt from TM-112 (user's guide) and
TM-115 (screens and dialogues): psi/font_editor.py,
psi/font_editor/{windows,program}.esp, psi/font_files.py,
psi/readme/font_editor.md.

The route is font_editor.TRIP: TM-112 ch. 3 "a first trip" (PDF p9-13)
from the system menu's font_editor item through the pattern mode's
commands, CREATE's two prompts (TM-115 p107), FLOPPY and ROTATE's
not-implemented messages, DISC save and load, the scroll menus, SET
SAMPLE and SCALE, then test_11's `A` (0x2341) edited, stored and saved
under >sys>user>font, and EXIT.  The screens are read back as text cells
and compared with TM-112 PDF p25's two screenshots (character mode,
pattern mode); the saved `A` is read back through SIMPOS's own font
loader (:create(#font, Path, F), standin/font.esp) and must equal the
held glyph plus the two painted dots.

Injections, OBSERVED 2026-12-27 (tools/injections/font_editor.json, re-run by
tools/inject_run.py), 14 of 14 caught:
  f822_y_not_zero: test_held_fonts_byte_equal, test_read_back_equal
  names_length_excludes_word0: test_bad_grid_kept, test_dialogues, test_names_file, test_saved_files
  menu_item_missing: test_bad_grid_kept, test_box_and_draw, test_char_mode_screen, test_dialogues, test_login_com_item, test_pair_read_back_equal, test_pattern_mode_screen, test_read_back_equal, test_route_ends_at_exit, test_saved_files, test_scroll
  white_brush_paints: test_pair_read_back_equal, test_read_back_equal
  record_ignores_box: test_pair_read_back_equal, test_read_back_equal
  params_not_followed: test_pattern_mode_screen
  name_not_registered: test_bad_grid_kept, test_dialogues, test_saved_files
  create_name_unchecked: test_bad_grid_kept, test_dialogues
  scroll_wrong_step: test_pair_read_back_equal, test_pattern_mode_screen, test_read_back_equal, test_scroll
  floppy_silent: test_dialogues
  guard_open: test_refuses_held_and_outside
  guard_held_open: test_refuses_held_and_outside
  draw_paints_at_quit: test_box_and_draw
  middle_not_taken: test_box_and_draw
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'asm')]

import font_editor as FE    # noqa: E402
import font_files as FF     # noqa: E402
import kl0 as K             # noqa: E402

_RUN = {}


def trip():
    if not _RUN:
        import winfb
        winfb.MISSING_DRAWS.clear()
        sess, stop, frames = FE.run()
        _RUN.update(sess=sess, stop=stop, frames=dict(frames),
                    missing=dict(winfb.MISSING_DRAWS))
    return _RUN


def line(rows, x, y, cols, span=12):
    """one line of text cells at row Y, test_11's 11 x 14 cell, read
    from the x in [X, X + SPAN) that reads the most characters (menu
    items are centred, so a column's items start at different dots)"""
    import windev
    import winfb
    fr = winfb.Frame()
    fr.rows = list(rows)
    best = ''
    for xx in range(x, x + span):
        t = windev.read_cells(fr, xx, y, cols, 1)[0].strip()
        if sum(c not in ' ?' for c in t) > sum(c not in ' ?' for c in best):
            best = t
    return best


def menu(rows, x, y, n, cols=12, pitch=16, span=12):
    """N menu items read at the stand-in menu's 16-dot pitch"""
    return [line(rows, x, y + pitch * i, cols, span) for i in range(n)]


def params(rows):
    """the parameters menu's two columns (labels, values)"""
    return menu(rows, 3, 512, 3, cols=6) + menu(rows, 80, 512, 3, cols=3, span=50)


def text(s):
    import simpos_fs as FS
    s = K.resolve(s)
    return FS.text_of(s.codes()) if isinstance(s, K.Str) else s


def held_raw(name):
    import simpos_fs as FS
    FS.population()
    return FS.raw_of('%s>%s.font' % (FS.FONT, name))


class Codec(unittest.TestCase):
    """psi/font_files.py: f822 (the held fonts) and TM-115's 1985 pair"""

    def test_held_fonts_byte_equal(self):
        import simpos_fs as FS
        FS.population()
        names = sorted(n for n in FS._RAW if n.startswith(FS.FONT + '>') and n.endswith('.font'))
        self.assertEqual(len(names), 6)
        for n in names:
            raw = FS.raw_of(n)
            self.assertEqual(FF.encode_f822(FF.decode_f822(raw)), raw, n)

    def test_pair_lossless(self):
        for n in ('test_11', 'tiny_7'):
            f = FF.decode_f822(held_raw(n))
            head, pat = FF.encode_pair(f)
            self.assertEqual(head[2], len(f.glyphs))           # TM-115 p13 number_of_char
            g = FF.decode_pair(head, pat, n)
            self.assertEqual(g.codes(), f.codes())
            for c in f.codes():
                a, b = f.glyphs[c], g.glyphs[c]
                self.assertEqual((a.w, a.h, a.bias, a.rows), (b.w, b.h, b.bias, b.rows), hex(c))

    def test_names_file(self):
        w = FF.encode_names(['font_test', 'test_11'])
        self.assertEqual(w[0], len(w))                          # TM-115 p95 word 0, the file length
        self.assertEqual(FF.decode_names(w), ['font_test', 'test_11'])


class Guard(unittest.TestCase):
    """the brief: never overwrite a held font file"""

    def test_refuses_held_and_outside(self):
        import simpos_fs as FS
        FS.population()
        for p in (FS.FONT + '>test_11.font', '>sys>user>x.font', FE.FONT_DIR + 'x>a.font'):
            with self.assertRaises(ValueError, msg=p):
                FE.guard(p)
        FE.guard(FE.FONT_DIR + '>test_11.font')
        # a held file inside >sys>user>font (none is held today: planted
        # for the test, then removed) is refused too
        held = FE.FONT_DIR + '>planted.font'
        FS._RAW[held] = b'\0\0'
        try:
            with self.assertRaises(ValueError):
                FE.guard(held)
        finally:
            del FS._RAW[held]


class MenuItem(unittest.TestCase):

    def test_login_com_item(self):
        held = 'x ' + FE.MENU_ANCHOR + ' y'
        self.assertEqual(FE.login_com_text(held),
                         'x ' + FE.MENU_ANCHOR + ',\n           ' + FE.MENU_ITEM + ' y')


class PatternEditor(unittest.TestCase):
    def test_pattern_editor_item(self):
        # the held login.com's `pattern editor`, on a machine without the
        # font editor's own item, opens the font editor (owner decision
        # 2026-12-26, psi/standin/pattern_editor.esp): the same screen
        import simpos_tools as ST
        _s, _stop, a = ST.run([('open', ST.menu('pattern editor'))])
        _s, _stop, b = FE.run(FE.TRIP[:1])
        self.assertEqual(a['open'], b[FE.TRIP[0][0]])


class Trip(unittest.TestCase):
    """the drive (font_editor.TRIP)"""

    @classmethod
    def setUpClass(cls):
        cls.r = trip()
        cls.f = cls.r['frames']
        cls.t = [K.resolve(x) for x in FE.trace(cls.r['sess'].m)]

    def test_route_ends_at_exit(self):
        self.assertIn('has ended', str(self.r['stop']))
        self.assertEqual(list(self.f), [s for s, _ in FE.TRIP])
        self.assertEqual(FE.executive(self.r['sess'].m) is not None, True)

    def test_char_mode_screen(self):
        # TM-112 PDF p25, the upper screenshot: `^ v`, the column codes
        # 0..C, the row codes 0..14, `< >`, EXIT CREATE DISC FLOPPY EDIT
        rows = self.f['1_char_mode']
        self.assertEqual(line(rows, 3, 4, 8, span=1), '^  v')
        self.assertEqual(line(rows, 1146, 4, 8, span=1), '<  >')
        self.assertEqual(menu(rows, 1146, 67, 5, cols=8), ['EXIT', 'CREATE', 'DISC', 'FLOPPY', 'EDIT'])
        cols = [line(rows, 112 + 78 * c, 26, 4) for c in range(13)]
        self.assertEqual(cols, ['%X' % c for c in range(13)])
        rws = [line(rows, 10, 87 + 41 * r, 5) for r in range(21)]
        self.assertEqual(rws, ['%X' % r for r in range(21)])
        self.assertIn('font_editor', line(rows, 296, 974, 20))

    def test_pattern_mode_screen(self):
        # TM-112 PDF p25, the lower screenshot: the brush menu, CHAR MODE
        # HELP, the global, black and grey menus, Width 13 Height 19 Bias 3
        rows = self.f['2_pattern_mode']
        self.assertEqual(menu(rows, 3, 4, 3, cols=8), ['black', 'white', 'inverse'])
        self.assertEqual(menu(rows, 100, 4, 3, cols=8, span=40), ['dot', 'square', 'line'])
        self.assertEqual(line(rows, 3, 88, 20), 'CHAR MODE  HELP')
        self.assertEqual(menu(rows, 3, 132, 5), ['CLEAR', 'MOVE', 'SET SAMPLE', 'REAL SIZE', 'SCALE'])
        self.assertEqual(menu(rows, 3, 268, 7), ['CLEAR BLACK', 'MOVE BLACK', 'ROTATE', 'REFLECT',
                                                 'CUT', 'DRAW LINE', 'DRAW'])
        self.assertEqual(menu(rows, 3, 452, 2, cols=10), ['CLEAR GREY', 'MOVE GREY'])
        self.assertEqual(menu(rows, 140, 452, 2, cols=6, span=40), ['ADD', 'SWAP'])
        self.assertEqual(params(rows), ['Width', 'Height', 'Bias', '13', '19', '3'])
        # the box taking the black record's size (Edit.put, INFERENCE):
        # test_11's `A` is 11 x 14, bias 3
        self.assertEqual(params(self.f['23_edit_a'])[3:], ['11', '14', '3'])

    def test_dialogues(self):
        # TM-115 p107 font_executive (create, the name already used),
        # p96 save, p97 load; TM-112 PDF p21-22 B.2.3 FLOPPY; B.3.4 ROTATE
        d = [x for x in self.t if isinstance(x, K.Vec) and str(x.args[0]) in ('asked', 'confirmed', 'told')]
        got = [(str(x.args[0]), text(x.args[1])) for x in d]
        self.assertEqual(got, [
            ('told', 'No font is being edited.'),
            ('told', 'ROTATE is not implemented yet.'),
            ('asked', 'Font name ? '),
            ('confirmed', 'Save font_test ?'),
            ('asked', 'Font name ? '),
            ('asked', 'Already used. Another font name ? '),
            ('told', 'FLOPPY is not yet implemented.'),
            ('asked', 'Font name ? '),
            ('asked', 'No such font. Font name ? '),
            ('asked', 'Codes ? '),
            ('asked', 'Grid size (5-25) ? '),
            ('asked', 'Grid size (5-25) ? '),
            ('confirmed', 'Save test_11 ?'),
            ('confirmed', 'Save test_11 ?')])
        # the n answer saves nothing: one `saved` after each yes and at EXIT
        n = [i for i, x in enumerate(self.t) if isinstance(x, K.Vec) and str(x.args[0]) == 'confirmed']
        self.assertEqual([str(self.t[i].args[2]) for i in n[-2:]], ['no', 'yes'])
        self.assertNotEqual(str(self.t[n[-2] + 1]), 'saved')
        self.assertEqual(str(self.t[n[-1] + 1]), 'saved')
        self.assertEqual(line(self.f['21_unknown'], 423, 420, 40, span=1), 'No such font. Font name ? #')

    def test_bad_grid_kept(self):
        # TM-115 p104 check_grid_size: `x` is refused, the grid stays 10
        fe = FE.executive(self.r['sess'].m)
        self.assertEqual(K.deref(self.r['sess'].m.get_slot(fe, 'grid')), 10)
        self.assertEqual(line(self.f['20b_used'], 423, 420, 40, span=1), 'Already used. Another font name ? #')

    def test_scroll(self):
        # B.2.1: `v` moves the page down 21 rows; `^ > <` back
        self.assertEqual(line(self.f['21_load_name'], 10, 87, 5), '15')
        self.assertEqual(line(self.f['21_load_name'], 112, 26, 4), '41')
        self.assertEqual(line(self.f['21b_down'], 10, 87, 5), '2A')
        self.assertEqual(line(self.f['21c_back'], 10, 87, 5), '15')

    def test_saved_files(self):
        m = self.r['sess'].m
        import simpos_tools as ST
        self.assertEqual(FE.font_names(m), ['font_test', 'test_11'])
        d = ST.directory(m, FE.FONT_DIR, False)
        for n in ('font_testhd.bin', 'font_testpat.bin', 'font_test.font',
                  'test_11hd.bin', 'test_11pat.bin', 'test_11.font'):
            self.assertIn(n, [e for e, _ in FE.entries(m, d)], n)

    def test_read_back_equal(self):
        # the edit read back through SIMPOS's font loader, equal to the
        # held `A` plus the two dots painted
        e = FE.expected_a()
        self.assertNotEqual(e.rows, FF.decode_f822(held_raw('test_11')).glyphs[FE.A_CODE].rows)
        self.assertEqual(FE.read_back(self.r['sess'].m, 'test_11', FE.A_CODE),
                         (e.w, e.h, e.bias, e.rows))

    def test_pair_read_back_equal(self):
        m = self.r['sess'].m
        f = FF.decode_pair(FE.read_words(m, 'test_11hd.bin'), FE.read_words(m, 'test_11pat.bin'))
        e = FE.expected_a()
        g = f.glyphs[FE.A_CODE]
        self.assertEqual((g.w, g.h, g.bias, g.rows), (e.w, e.h, e.bias, e.rows))
        self.assertEqual(len(f.glyphs), len(FF.decode_f822(held_raw('test_11')).glyphs))

    def test_held_font_untouched(self):
        import simpos_fs as FS
        self.assertNotIn(FS.FONT + '>test_11.font', FS.PLACED)
        h = FF.decode_f822(held_raw('test_11')).glyphs[FE.A_CODE]
        e = FE.expected_a()
        self.assertNotEqual(h.rows, e.rows)

    def test_no_glyph_boxes(self):
        self.assertEqual(self.r['missing'], {})


class BoxAndDraw(unittest.TestCase):
    """TM-112 PDF p18-19: DRAW follows the mouse and a left click quits; a
    middle click moves the box's nearest line, a double middle click the
    box (font_editor.BOX_TRIP, 2026-12-27)"""

    def test_box_and_draw(self):
        sess, stop, frames = FE.run(FE.BOX_TRIP)
        e = FE.state(sess.m).edits[1]
        first = FE.Edit()
        first.extent(e.cols, e.rows)
        x, y, w, h, b = first.box
        fx, fy = 20.5, 20.5                             # the click at 3_reshape
        side = min((abs(fx - x), 0), (abs(fx - x - w), 1), (abs(fy - y), 2), (abs(fy - y - h), 3),
                   (abs(fy - first.baseline()), 4))[1]
        self.assertEqual(side, 0)
        self.assertEqual(e.box, [x + 1 + 1, y, w - 1, h, b])            # its left line, then the box right
        self.assertEqual(e.black, {(3, 5), (4, 6), (5, 7), (6, 8)})     # not the click's square, nor after
        self.assertEqual([str(t) for t in FE.trace(sess.m)][-2:], ['draw_quit', 'stopped'])


if __name__ == '__main__':
    unittest.main()
