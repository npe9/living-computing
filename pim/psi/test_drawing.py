"""RCN-graphics_tool, the PSI graphics tool and its drawing-class generator
rebuilt from TM-785: psi/drawing.py, psi/drawing/*.esp, psi/draw_raster.py,
psi/drawing_text.py, psi/readme/drawing.md.

The oracles:
  - PRINTED: p40's data/2 (docs/simpos/printed/listings/TM-785_p40.esp, read
    from the page before this work) through the figure file and out of the
    generator again; the generated program compiled by psi/espc.py and run
    from the system menu, its window compared dot by dot with the tool's
    canvas (two codes: window_pane.esp in kl0, draw_raster.py);
  - RECONSTRUCTED-FROM-MANUAL: the drives (drawing.py FIGURE_TRIP, EDIT_TRIP,
    IMAGE_TRIP, GEN_TRIP), their dialogues, figures and files; the menus'
    texts of Fig. 2-1, 2-2, 2-7, 2-13, 2-14 read back from the screen.

Injections, OBSERVED 2026-12-27 (tools/injections/drawing.json, re-run by
tools/inject_run.py), 15 of 15 caught:
  cut_order_refusal: setUpModule
  frame_ignored: test_program_as_printed_loses_three, test_program_draws_the_canvas
  base_y_dropped: test_program_as_printed_loses_three, test_program_draws_the_canvas
  repair_missing: test_printed_and_repaired, test_program_draws_the_canvas
  arc_clockwise: test_bounds_hold_the_dots, test_program_as_printed_loses_three, test_program_draws_the_canvas
  lower_half_is_upper: test_every_figure
  middle_does_not_take_back: test_every_figure
  grid_rounds_up: test_figure_file
  undo_keeps_figures: test_edit_steps, test_figure_file, test_image_trip
  image_white_black: test_image_file
  held_file_written: test_held_files_are_safe
  middle_to_manipulator: setUpModule
  moves_not_sent: test_the_mouse_is_followed
  fill_leaks: test_image_file, test_region_against_a_plain_search
  font_under_two_names: test_every_file_is_its_own
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'asm')]

import draw_raster as R       # noqa: E402
import drawing as D           # noqa: E402
import drawing_text as DT     # noqa: E402

_RUNS = {}


def job(which):
    """a drive in a process of its own: what the tests need of it"""
    import winfb
    winfb.MISSING_DRAWS.clear()
    if which.startswith('program'):
        printed = which == 'program_printed'
        sess, stop, rows, _w = D.run_generated(generated_figures(), printed=printed)
        return dict(stop=str(stop), rows=rows, missing=len(winfb.MISSING_DRAWS))
    gen = which == 'generator'
    sess, stop, frames = D.run(D.TRIPS[which], prepare=D.gen_install if gen else D.install)
    m = sess.m
    files = {}
    for n in ('graph.draw', 'graph.esp', 'part.image', 'whole.image'):
        w = D.read_words(m, D.home(m) + '>' + n)
        if w:
            files[n] = w
    import simpos_disk
    tree, _dirs = simpos_disk.Disk.walk(None, m)
    t = m.drawing.get(1)
    out = dict(tree=[(p + '>' + n, id(f)) for p, n, f in tree], stop=str(stop), frames=frames, files=files, missing=len(winfb.MISSING_DRAWS),
               trace=D.trace(m, 'drawing_class_generator' if gen else 'psi_drawing_tool'))
    if t:
        out.update(figs=t.figs, rows=t.cv.rows, size=(t.cv.w, t.cv.h), colours=dict(t.colours))
    if gen:
        import kl0 as K
        b = K.Var()
        K.call_class_method(m, 'simpos##editor_text_buffer', 'get_buffer_instance', [D_str('drawing'), b])
        out['buffer'] = buffer_text(m, b)
    return out


def D_str(s):
    import kl0 as K
    r = K.Str('')
    r.set_codes(D.codes(s))
    return r


def buffer_text(m, b):
    import kl0 as K
    b = K.deref(b)
    return K.deref(m.get_slot(b, 'length'))


def setUpModule():
    """the drives, at once in processes of their own (each about 12 s)"""
    from concurrent.futures import ProcessPoolExecutor
    names = ['figure', 'edit', 'image', 'generator', 'program', 'program_printed']
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        _RUNS.update(zip(names, ex.map(job, names)))


def generated_figures():
    """p40's figures; its draw_filled_ellipse vector is one element short, so
    a whole one stands for it (OURS), and a filled polygon is added"""
    figs = [f for f in D.p40_figures() if f[0] != 'draw_filled_ellipse']
    return figs + [('draw_filled_ellipse', [700, 500, 100, 60, 1, 'dotted', 'set']),
                   ('draw_filled_polygon', [[(600, 100), (700, 200), (500, 300)], 1, 'mesh', 2])]


TEXTS = ''.join(s for _c, s in D.COMMANDS + D.IMAGE_MENU) + '塗り潰し文字取消'
LEFT, TOP = 3, 21                       # the made window's inside (MEASURED: found, then checked)


def cut(rows, x, y, w, h):
    import winfb
    return [r >> (winfb.W - x - w) & ((1 << w) - 1) for r in rows[y:y + h]]


def canvas(figs, base):
    c = R.Canvas(1200, 900)
    for f in figs:
        R.draw(c, R.moved(f, *base), D.glyph)
    return c.rows


def cells(rows, x, y, n):
    """N cells of kanji_16 text at (X, Y)"""
    f = D.load_font('font:kanji_16')
    back = {tuple(D.glyph('font:kanji_16', c)[2]): ch for ch in TEXTS for c in D.codes(ch) if c in f.records}
    return ''.join(back.get(tuple(cut(rows, x + 16 * i, y, 16, 16)), '?') for i in range(n))


class Printed(unittest.TestCase):
    def test_p40_round_trip(self):
        """p40's data/2 read and written again, letter for letter"""
        import re
        with open(D.P40, encoding='utf-8') as fh:
            t = fh.read()
        page = re.sub(r'\s+', '', t[t.index('data(draw_line'):t.index('end.')])
        self.assertEqual(re.sub(r'\s+', '', DT.data(D.p40_figures())), page)

    def test_generated_program(self):
        """the generated file is p28-40's program for Fig. 3-2's settings:
        its class, slots, pairs (p31) and data"""
        t = D.text_of(_RUNS['generator']['files']['graph.esp'])
        self.assertEqual(t, DT.text('graph_drawing', (20, 30), (1280, 944), D.p40_figures(), D.P31_PAIRS))
        for ln in ('class graph_drawing has', '    base_x := 20, ', '    base_y := 30, ',
                   '     [{0,0},{2,{{30720,5376,18944},{32543,65535,0}}}]', '            size(1280,944)',
                   ':draw(Object,Window) :-'):
            self.assertIn('\n' + ln, '\n' + t)

    def test_printed_and_repaired(self):
        """the two forms differ only in the three clauses drawing_text.py
        names"""
        a, b = (DT.text('c', (1, 2), (9, 9), [], printed=p) for p in (True, False))
        names = []
        for x in b.split('modify('):
            if 'modify(' + x not in a and x not in a:
                names.append(x.split(',')[0])
        self.assertEqual(names, ['draw_filled_polygon', 'draw_filled_fan', 'draw_characters'])

    def test_class_method_form_compiles(self):
        for method in ('class', 'instance'):
            D.compile_text(DT.text('a_class', (0, 0), (10, 10), D.p40_figures(), method=method, name='show'), 'x')

    def test_program_draws_the_canvas(self):
        r = _RUNS['program']
        want = canvas(generated_figures(), (20, 30))
        self.assertEqual(cut(r['rows'], LEFT, TOP, 1200, 900), want)
        self.assertGreater(sum(bin(v).count('1') for v in want), 20000)

    def test_program_as_printed_loses_three(self):
        """the printed modify/6 with a base other than 0: the filled fan,
        the characters and the filled polygon are not drawn"""
        r = _RUNS['program_printed']
        lost = ('draw_filled_fan', 'draw_characters', 'draw_filled_polygon')
        want = canvas([f for f in generated_figures() if f[0] not in lost], (20, 30))
        self.assertEqual(cut(r['rows'], LEFT, TOP, 1200, 900), want)


class Raster(unittest.TestCase):
    def test_bounds_hold_the_dots(self):
        for f in generated_figures() + [('draw_elliptical_arc', D.arc_in(k, 60, 70, 90, 40) + [1, 'solid', 'set'])
                                        for k in ('upper', 'lower', 'left', 'right', 'upper_left', 'upper_right',
                                                  'lower_left', 'lower_right')]:
            f = R.moved(f, 200, 200)
            c = R.Canvas(900, 900)
            R.draw(c, f, D.glyph)
            x, y, w, h = R.bounds(f)
            pad = f[1][-3] if f[0] != 'draw_characters' else 0
            out = R.Canvas(900, 900)
            out.fill(x - 1, y - 1, w + 2 + pad, h + 2 + pad, 'set')
            self.assertFalse(any(a & ~b for a, b in zip(c.rows, out.rows)), f)
            self.assertTrue(any(c.rows), f)

    def test_region_against_a_plain_search(self):
        c = R.Canvas(64, 40)
        R.draw(c, ('draw_circle', [30, 20, 15, 1, 'solid', 'set']), None)
        R.draw(c, ('draw_line', [10, 5, 50, 35, 1, 'solid', 'set']), None)
        for seed in ((30, 12), (0, 0), (30, 20)):
            v, todo, seen = c.dot(*seed), [seed], {seed}
            while todo:
                x, y = todo.pop()
                for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= q[0] < 64 and 0 <= q[1] < 40 and q not in seen and c.dot(*q) == v:
                        seen.add(q)
                        todo.append(q)
            got = {(x, y) for y, m in c.region(*seed).items() for x in range(64) if m >> (63 - x) & 1}
            self.assertEqual(got, seen)

    def test_turned(self):
        rows = [0b1000, 0b1000, 0b1110]                         # an L, 4 x 3
        x, y, w, out = R.turned(rows, 4, 3, 90)
        self.assertEqual((w, len(out)), (3, 4))
        self.assertEqual(out, [0b000, 0b001, 0b001, 0b111])
        self.assertEqual(R.turned(rows, 4, 3, 0), (0, -2, 4, rows))

    def test_rects_make_the_rows(self):
        c = R.Canvas(200, 120)
        for f in D.p40_figures()[:4]:
            R.draw(c, f, D.glyph)
        e = R.Canvas(200, 120)
        for b in R.rects(c.rows, 200):
            e.fill(*b, 'exclusive_or')
        self.assertEqual(e.rows, c.rows)


class Files(unittest.TestCase):
    def test_figure_file(self):
        r = _RUNS['edit']
        size, pairs, figs = D.parse_figures(D.text_of(r['files']['graph.draw']))
        self.assertEqual((size, pairs), ((1280, 944), [(0, 0)]))
        self.assertEqual([f[0] for f in figs],
                         ['draw_line', 'draw_circle', 'draw_circle', 'draw_characters', 'draw_characters',
                          'draw_rectangle'])
        self.assertEqual(figs, r['figs'])               # saved, cleared, loaded
        # p10 (3): the points go to the grid's (40 dots), up and left
        self.assertEqual(figs[-1], ('draw_rectangle', [400, 280, 81, 81, 4, 'dash_dotted', 'set']))

    def test_not_a_figure_file(self):
        for t in ('', 'data(draw_line, {1,2}) ;', 'size(3000,10) ;', 'size(10,10) ; data(halt, {}) ;',
                  'size(10,10'):
            self.assertRaises(ValueError, D.parse_figures, t)

    def test_image_file(self):
        r = _RUNS['image']
        w, h, part = D.parse_image(r['files']['part.image'])
        self.assertEqual((w, h), (130, 140))            # Fig. 2-16's sheet
        W, H, whole = D.parse_image(r['files']['whole.image'])
        self.assertEqual((W, H), (1280, 944))
        self.assertEqual(part, [v >> (1280 - 440 - 130) & (1 << 130) - 1 for v in whole[90:230]])
        self.assertEqual((r['size'], r['rows']), ((130, 140), part))    # loaded: the file's size
        self.assertRaises(ValueError, D.parse_image, r['files']['part.image'][:-1])
        # a 1 is a white dot (window_pane.esp image_in/6): the corner is white
        self.assertEqual((r['files']['whole.image'][2], whole[0]), (0xffff, 0))

    def test_image_part_by_mouse(self):
        w, h, rows = D.parse_image(_RUNS['edit']['files']['part.image'])
        self.assertEqual((w, h), (130, 160))
        self.assertTrue(any(rows))

    def test_names(self):
        class M:
            drawing_home = '>h'
        self.assertEqual(D.full_name(M, 'a', 'draw'), '>h>a.draw')          # p22: added when none
        self.assertEqual(D.full_name(M, 'a.draw', 'draw'), '>h>a.draw')
        self.assertEqual(D.full_name(M, '>sys>b.image', 'image'), '>sys>b.image')
        self.assertEqual(D.full_name(M, 'me:c', 'esp'), '>h>c.esp')
        self.assertIsNone(D.full_name(M, 'a b', 'draw'))


class Drives(unittest.TestCase):
    def test_all_end(self):
        for k, r in _RUNS.items():
            self.assertIn('would suspend', r['stop'], k)
            self.assertEqual(r['missing'], 0, k)            # no glyph box

    def test_every_figure(self):
        """p13-16 2.6: the clicks of each figure and the figure they make"""
        figs = _RUNS['figure']['figs']
        self.assertEqual(figs, [
            ('draw_circle', [120, 120, 60, 2, 'solid', 'set']),
            ('draw_rectangle', [240, 60, 120, 100, 2, 'solid', 'set']),
            ('draw_fan', [500, 160, 85, 135, 180, 2, 'solid', 'set']),
            ('draw_ellipse', [630, 110, 70, 40, 2, 'solid', 'set']),
            ('draw_line', [740, 60, 860, 160, 1, 'dashed', 'set']),
            ('draw_arc', [950, 140, 60, 0, 180, 1, 'dotted', 'set']),
            ('draw_graph', [[(60, 260), (120, 220), (160, 280), (220, 230)], 0, 0, 1280, 944, 3, 'solid', 'set']),
            ('draw_elliptical_arc', [330, 220, 70, 70, 180, 360, 3, 'solid', 'set']),
            ('draw_elliptical_arc', [530, 220, 100, 70, 180, 270, 3, 'solid', 'set']),
            ('draw_polygon', [[(580, 220), (680, 220), (710, 255), (580, 290)], 0, 0, 1280, 944, 3, 'solid', 'set']),
            ('draw_filled_circle', [100, 400, 50, 0, 'mesh', 'set']),
            ('draw_filled_rectangle', [200, 350, 121, 101, 1, 'left_hatch', 'set']),
            ('draw_filled_fan', [440, 450, 106, 41, 127, 1, 'small_mesh', 'set']),
            ('draw_filled_ellipse', [630, 400, 70, 50, 1, 'dotted', 'set']),
            ('draw_filled_polygon', [[(760, 350), (880, 400), (790, 450)], 1, 'fix', 'set'])])

    def test_the_screen_shows_the_canvas(self):
        r = _RUNS['figure']
        got = cut(r['frames']['10_filled'], 120, 38, 1156, 830)
        off = [(x, y) for x in range(0, 3) for y in range(0, 3)
               if got == [v >> (1280 - x - 1156) & (1 << 1156) - 1 for v in r['rows'][y:y + 830]]]
        self.assertEqual(len(off), 1)

    def test_the_mouse_is_followed(self):
        """the figure under way follows the mouse; p21: the curve goes where
        the mouse went, not straight to the last click"""
        f = _RUNS['figure']['frames']
        self.assertGreater(sum(bin(v).count('1') for v in cut(f['3_hover'], 120, 38, 1150, 820)), 300)
        v = cut(_RUNS['image']['frames']['11_curve'], 120 + 460, 38 + 340, 1, 1)
        self.assertEqual(v, [1])

    def test_edit_dialogue(self):
        t = _RUNS['edit']['trace']
        self.assertEqual([x for x in t if not x.startswith(('{shape', '{comm', '{attr'))], EDIT_TRACE)

    def test_edit_steps(self):
        f = _RUNS['edit']['frames']
        self.assertEqual(f['7_erase'] == f['6_change'], False)
        self.assertEqual(cut(f['8_undo'], 120, 38, 1150, 820), cut(f['6_change'], 120, 38, 1150, 820))
        self.assertEqual(cut(f['14_right_stops'], 120, 38, 1150, 820), cut(f['13_vertical'], 120, 38, 1150, 820))
        self.assertEqual(f['26_loaded'], f['20_shown'])
        self.assertFalse(any(cut(f['24_clear'], 120, 38, 1150, 820)))
        self.assertEqual(f['34_open'][:940], f['32_colour_exit'][:940])
        self.assertEqual(_RUNS['edit']['colours'], {0: None, 1: None, 2: (30720, 5376, 18944)})

    def test_image_trip(self):
        t = [x for x in _RUNS['image']['trace'] if not x.startswith(('{shape', '{attr', '{comm', '{sheet'))]
        self.assertEqual(t, IMAGE_TRACE)
        f = _RUNS['image']['frames']
        self.assertEqual(cut(f['14_undo'], 120, 38, 1150, 820), cut(f['11_curve'], 120, 38, 1150, 820))
        self.assertEqual(cut(f['15_redo'], 120, 38, 1150, 820), cut(f['13_eraser'], 120, 38, 1150, 820))

    def test_generator_trip(self):
        r = _RUNS['generator']
        self.assertEqual(r['trace'], ['no_file', 'ok', 'ok', 'buffer_exists', 'abort'])
        n = len(D.codes(DT.text('drawing_class', (0, 0), (1280, 944), D.p40_figures(), D.P31_PAIRS)))
        self.assertEqual(r['buffer'], n)

    def test_the_figures_texts(self):
        """Fig. 2-2's command menu and panels, Fig. 2-13's menu"""
        f = _RUNS['figure']['frames']['2_window']
        for c, x, _y, w, _h in D.command_cells():
            s = dict(D.COMMANDS)[c]
            self.assertIn(s, [cells(f, 118 + a + x, b, len(s)) for a in range(1, 4) for b in range(10, 18)], c)
        for s, x, y in (('塗り潰し', 26, 556), ('文字', 42, 850), ('取り消し', 26, 899)):
            self.assertIn(s, [cells(f, x + a, y + b, len(s)) for a in range(-2, 4) for b in range(-3, 14)], s)
        f = _RUNS['image']['frames']['2_menu']
        for i, (_c, s) in enumerate(D.IMAGE_MENU):
            x = 718 + (158 - 16 * len(s)) // 2
            self.assertIn(s, [cells(f, x + a, 336 + 26 * i + 5 + b, len(s)) for a in range(0, 4)
                              for b in range(0, 9)], s)

    def test_login_com_items(self):
        t = D.login_com_text('items_list([[{"a",b},\n {"c",d}],[]])', D.ITEMS)
        self.assertEqual(t.count('drawing##'), 2)
        self.assertLess(t.index('drawing_class_generator'), t.index('],['))

    def test_every_file_is_its_own(self):
        """one file object under two names is a renamed file to the live
        session's disk, which then drops the held one (found by test_live)"""
        tree = _RUNS['figure']['tree']
        self.assertEqual(len({i for _p, i in tree}), len(tree))
        names = [p for p, _i in tree]
        self.assertIn('>sys>font>test_11.font', names)
        self.assertIn('>sys>font>font_13.font', names)

    def test_held_files_are_safe(self):
        import simpos_fs as FS
        FS.population()
        held = next(p for p in sorted(FS._RAW) if p.endswith('.font'))

        class M:
            drawing = {1: D.Tool('drawing')}
        import kl0 as K
        fn = D.models(K)[('drawing##draw_store', 'class', 'save_file', 5)]

        class X:
            drawing = {1: D.Tool('drawing')}
            x = [1, K.Atom('draw'), K.Str(''), K.Var()]

            def unify(self, a, b):
                self.got = b
                return True

            def proceed(self):
                return True
        m = X()
        m.x[2].set_codes(D.codes(held))
        fn(m)
        self.assertEqual(m.got.name, 'bad_name')


TEXT = '{sheet, "文字列描画属性", [{font, "font:kanji_16"}, {by, %s}, {form, %s}, {width, "32"}, {height, "48"}, {max, "%s"}]}'
EDIT_TRACE = [
    'drawn', 'drawn', '{chosen, move}', 'moved', '{chosen, copy}', 'copied', '{chosen, change}',
    '{chosen, erase}', TEXT % ('size', 'horizontal', '3'), '{asked, "文字列 ? ", "PSIDRAW"}',
    TEXT % ('area', 'vertical', '*'), '{asked, "文字列 ? ", "ESP"}',
    '{sheet, "grid", [{grid, on}, {unit, grid}, {size, "40"}]}', 'drawn',
    '{sheet, "grid", [{grid, off}, {unit, dot}, {size, "40"}]}', '{chosen, draw}',
    '{asked, "File name ? ", "graph"}', '{saved, draw, ok}', '{chosen, image}',
    '{sheet, "SAVE", [{size, part}, {appoint, mouse}]}', 'area', '{asked, "File name ? ", "part"}',
    '{saved, image, ok}', '{asked, "File name ? ", "none"}', '{loaded, draw, no_file}',
    '{asked, "No such file. File name ? ", "graph.draw"}', '{loaded, draw, ok}',
    '{sheet, "SIZE", [{width, "600"}, {height, "500"}]}', 'placed', '{colour_window, add}',
    '{sheet, "COLOR BOARD", [{red, "30720"}, {green, "5376"}, {blue, "18944"}]}', '{colour_window, 2}',
    '{colour_window, exit}']
IMAGE_TRACE = [
    '{asked, "文字列 ? ", "PSI"}', 'drawn', '{image_menu, copy, mouse#l}', 'copied',
    '{image_menu, move, mouse#ll}', '{chosen, reverse}', 'moved', '{image_menu, magnify, mouse#l}', 'magnified',
    '{image_menu, rotate, mouse#l}', 'rotated', '{image_menu, fill, mouse#l}', 'filled',
    '{image_menu, fill, mouse#ll}', 'filled', '{image_menu, erase, mouse#l}', 'erased',
    '{image_menu, curve, mouse#l}', '{image_menu, eraser, mouse#ll}', '{chosen, 8}',
    '{image_menu, eraser, mouse#l}', '{asked, "File name ? ", "whole"}', '{saved, image, ok}',
    '{asked, "File name ? ", "part"}', '{saved, image, ok}', '{chosen, image}',
    '{asked, "File name ? ", "part"}', '{loaded, image, ok}']

if __name__ == '__main__':
    unittest.main()
