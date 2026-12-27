#!/usr/bin/env python3
"""The harness of the linked applications (psi/app_link.py), without an
application: its seed-fill search against the stand-in's own, its gates and
clicks, a deactivated window's kept dots.  About 10 s.

    python3 psi/test_app_link.py

Injections, OBSERVED (2026-12-26, each in a private copy of psi/):

| injection | failed |
|---|---|
| paint_region 8-connected | test_paint_same_region |
| paint_region a run one dot short | test_paint_same_region |
| keep_dots off | test_kept_dots, test_middle_click |
| drawing in a kept window at its old height on the screen | test_middle_click |
| a bound Click takes any button | test_middle_click |
| the click's place on the screen, not in the inside | test_middle_click |
| a replay does not compare | test_a_tape_is_compared |
| italic not slanted | test_italic |
| a dotted line solid; the clear of a canvas left out | test_canvas |
| a transfer on the canvas, or a line leaving it, not cut | test_canvas, test_an_unmet_gate_is_named |
| a copy not cut to the canvas | test_canvas, test_an_unmet_gate_is_named |

Not told apart: paint_region leaving out the last row (the pane's last
row is under no probe region).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import app_link as A  # noqa: E402

# a window with a triangle, a box and a line across, painted in four
# places: a region with holes, one bounded by diagonals, a box, one at the
# window's last row; then a window deactivated, drawn in and shown again
PROBE = '''class probe has
attribute w := 0, back := 0;
:paint_it(C) :-
    :create(#standard_io_window, [size(200, 120), position(10, 10)], W), C!w := W,
    :activate(W),
    :draw_polygon(W, [(20, 100), (60, 20), (100, 100)], 1, solid, set),
    :draw_rectangle(W, 120, 30, 50, 60, 1, solid, set),
    :draw_line(W, 0, 105, 190, 101, 1, solid, set),
    :paint(W, 60, 60, fix, set),
    :paint(W, 1, 1, dotted, set),
    :paint(W, 121, 31, fix, set),
    :draw_line(W, 0, 114, 100, 114, 1, solid, set), :draw_line(W, 100, 114, 100, 119, 1, solid, set),
    :paint(W, 5, 117, fix, set);
:put_away(C) :- :deactivate(C!w), :draw_filled_rectangle(C!w, 130, 40, 30, 40, reset);
:again(C) :- :show(C!w);
:wait_click(C) :- :read_click_with_position(C!w, mouse#m, X, Y), C!back := X * 1000 + Y;
end.
class text has
attribute w := 0, big := 0;
:written(C) :-
    :create(#pmacs_window, [size(300, 120), title("t")], W), C!w := W, :activate(W),
    many(W, 0),
    :create(#pmacs_window, [size(400, 80), title("u")], V), C!big := V, :activate(V),
    :putb(V, "abcdefghijklmnopqrstuvwxyz0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", 62), :putt(V, f(1, "x"));
:edited(C) :- :current_buffer(C!w, B), :move_to(B, 3), :insert_string(B, "in"), :redisplay(B);
local
many(_, 14) :- !;
many(W, N) :- :putb(W, "piece ", 6), :putt(W, [N, a]), :putl(W, ""), many(W, N + 1);
end.
class canvas_window has nature as_output, as_graphics, inferior_window; end.
class canvas has
attribute shown := 0, kept := 0, x := 0, y := 0;
:drawn(C) :-
    :create(#canvas_window, [size(120, 60), position(400, 100)], W), :set_inside_units(W, 1, 1),
    :set_permission(W, out), :activate(W), C!shown := W,
    :inside_rectangle(W, X, Y, _, _), C!x := X, C!y := Y,
    :create(#canvas_window, [size(100, 40), position(10, 10)], K), :set_inside_units(K, 1, 1), C!kept := K,
    :copy(W, K, 0, 0, 0, 0, 100, 40, copy),
    :draw_line(K, 10, 30, 50, -10, 1, solid, set),
    :draw_line(K, 90, 0, 90, 30, 1, dotted, set),
    :transfer(K, 0, 0, -5, 0, 100, 40, copy),
    :copy(W, K, 0, 0, 0, 0, 100, 41, copy);
:cleared(C) :- :clear(C!kept), :copy(C!shown, C!kept, 0, 0, 0, 0, 100, 40, copy);
end.'''


class Probe(A.App):
    name = 'probe'

    def esp_sources(self):
        return {'probe.esp': PROBE}

    def actions(self):
        return [(A.DEBUGGER, None, 'debugger', '')] + [
            (['type', 900, 150, ':%s(#probe).' % g], None, g, '')
            for g in ('paint_it', 'put_away', 'again', 'wait_click')] + [
            (['click', 'l', 60, 60], None, 'left', ''), (['click', 'm', 50, 70], None, 'middle', ''),
            (['type', 900, 150, ':drawn(#canvas).'], None, 'drawn', ''),
            (['type', 900, 150, ':cleared(#canvas).'], None, 'cleared', ''),
            (['type', 900, 150, ':written(#text).'], None, 'written', ''),
            (['type', 900, 150, ':edited(#text).'], None, 'edited', ''),
            (['check'], lambda psi: False, 'never', '')]


def run(fast=True):
    saved = A.fast_paint
    if not fast:
        A.fast_paint = lambda *_: ([], {})
    try:
        psi = A.PsiSide(Probe())
        psi.ask = lambda from_psi, typed=(), listener=False: ([], '')
        return psi.run(), psi, dict(psi.shots)
    finally:
        A.fast_paint = saved


SLOW = []


def slow():
    """the shots of a run on the stand-ins unchanged, made once"""
    if not SLOW:
        SLOW.append(run(fast=False)[2])
    return SLOW[0]


class Harness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.shots = run()

    def test_paint_same_region(self):
        """paint/5's region found on the host is the stand-in's: the same
        frame after four paints"""
        self.assertEqual(self.shots['put_away'], slow()['put_away'])

    def test_text_same(self):
        """text put by the host's loops: two windows written in pieces past
        their last row and column, then one edited near its start, the
        same frame as the stand-ins' own"""
        self.assertNotEqual(self.shots['written'], self.shots['edited'])
        self.assertNotEqual(self.shots['edited'], self.shots['end'])
        for label in ('edited', 'end'):
            self.assertEqual(self.shots[label], slow()[label], label)

    def test_kept_dots(self):
        """deactivated: off the screen; drawn in meanwhile; shown: its dots
        and the new ones back"""
        import windev
        import winfb
        rows = windev.png_rows(self.shots['wait_click'])
        gone = self.shots['again']
        self.assertNotEqual(gone, self.shots['put_away'])
        # the inside's origin is (13, 30): the box's border, its painted
        # inside, the rectangle cleared while the window was away
        self.assertEqual([rows[30 + y] >> (winfb.W - 14 - x) & 1 for x, y in ((120, 30), (125, 35), (135, 50))],
                         [1, 1, 0])

    def test_middle_click(self):
        """a bound Click passes over the left click; the place is the
        inside's"""
        self.assertEqual(self.psi.slot('user##probe', 'back'), (50 - 13) * 1000 + 70 - 30)

    def test_canvas(self):
        """a window copied from while never shown (as_graphics.esp
        keep_canvas): a slanted line cut at its edge, a dotted one, both
        moved left past the edge by a transfer, the copy cut to the
        smaller window; then cleared"""
        import windev
        import winfb
        x0, y0 = (self.psi.slot('user##canvas', s) for s in 'xy')

        def ink(label):
            fr = windev.png_rows(self.shots[label])
            return {(x, y) for x in range(100) for y in range(41)
                    if fr[y0 + y] >> (winfb.W - 1 - x0 - x) & 1}
        want = {(10 + i - 5, 30 - i) for i in range(31)} | {(85, y) for y in range(0, 31, 2)}
        self.assertEqual(ink('cleared'), want)
        self.assertEqual(ink('written'), set())

    def test_an_unmet_gate_is_named(self):
        self.assertEqual(self.res['left'], ['never'])

    def test_a_tape_is_compared(self):
        """a replay whose PSI side leaves the tape stops loudly, or, lenient,
        names the exchange"""
        import json
        import tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
            json.dump(dict(exchanges=[dict(from_psi=[], to_psi=[], typed=['x'], shown='')]), f)
        try:
            with self.assertRaises(AssertionError):
                Probe().replay(f.name)
            _res, psi, left, _t = Probe().replay(f.name, lenient=True)
            self.assertEqual((psi.diverged, len(left)), (0, 1))
        finally:
            os.unlink(f.name)

    def test_italic(self):
        """italic.font: test_11's codes and cell, every glyph with ink kept
        ink"""
        import font_files
        import simpos_fs as FS
        got = {}
        saved, A.place_file = A.place_file, lambda m, path, data: got.update({path: data})
        try:
            A.install_italic(None)
        finally:
            A.place_file = saved
        (path, data), = got.items()
        self.assertEqual(path, '>sys>font>italic.font')
        a, b = font_files.decode_f822(FS.raw_of('>sys>font>test_11.font')), font_files.decode_f822(data)
        self.assertEqual(a.codes(), b.codes())
        self.assertTrue(all((g.w, g.h, any(g.rows)) == (b.glyphs[c].w, b.glyphs[c].h, any(b.glyphs[c].rows))
                            for c, g in a.glyphs.items()))
        self.assertNotEqual(a.glyphs[0x236c].rows, b.glyphs[0x236c].rows)


if __name__ == '__main__':
    unittest.main()
