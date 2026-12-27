#!/usr/bin/env python3
"""Tests of the PIMOS performance meter's PSI half (psi/pmeter.py): the
HELD paragraph##performance_meter and runtime_monitor (paragraph.ptf;
source pimos.tar.Z src_util/pmeter/rmonitor.esp, rmon.esp), reached by a
601 and 620s through the HELD pimfep front end, drawing on the stand-in
window system.  The properties are the manual's (pimosman.tar.Z
Eman/e-tuning.tex §"Performance Meter"), checked on the screen's dots
against rmon.esp's own geometry (the figures rmonitor.ps and amonitor.ps
are not held):

  - route: the 601 naming paragraph##performance_meter answered 1, every
    620 answered [1, ""] (rmonitor.esp execute/4), as fep.py's own
    stand-in answers, so PIMOS's r_monitor:p_meter1/7 goes on (its
    normal("") clause, rmonitor.kl1 43-46);
  - mono: Color 1 asked, the display mono on the 1-plane screen
    (e-tuning.tex:68 "For monochrome displays, the display will be in
    monochrome mode regardless of the value of the environmental
    variable"; rmonitor.esp execute/4's get_plane_count test);
  - axes: "The axis of abscissas is the cycle number ... the axis of the
    ordinates is the node number.  The operating ratio each node is
    indicated by the gradation" (e-tuning.tex:34): the cell of sample c,
    node k, at (48 + 16c, 20 + 15k) of the window's inside, is the
    legend's box for the decile of k's ratio (rmon.esp make_com/11,
    performance_draw/9: a transfer from the legend);
  - fill: "displayed from the left side" (e-tuning.tex:38): after n
    samples the columns 0..n-1 hold them and column n is still empty;
  - GC: "If GC occurs, a triangle mark is displayed on the graph
    corresponding to the node with GC" (e-tuning.tex:34): the cell of a
    GC sample carries the triangle (rmon.esp draw_gc/7: its inside
    cleared, its outline set), the corners still the legend's;
  - scroll: "the screen is automatically scrolled when the full display
    is on the screen" (e-tuning.tex:38): with cycle 30 and scroll 2
    (rmonitor.esp init/4), the 31st sample moves the last 15 columns to
    the left (rmon.esp scroll/1, do_scroll/6) and is drawn at column 15;
  - title: rmonitor.esp make_title/2 for pmeter:item 111 and 100;
  - images: the words save_full_color_image/6 gives rmon.esp put_pool/1
    before the window is shown are the legend's dots as later shown (1 =
    white), box by box; restore_full_color_image/6, whose only held caller
    (over 64 PEs) is behind blt 57, is sent directly.

The samples are psi/pmeter.py's OURS TEST PATTERN (not a measurement).

Injections, OBSERVED (2026-12-18, tools/injections/pmeter.json, each
planted by tools/inject_run.py and restored by reversing the patch; the
file run: psi/test_pmeter.py):
  P1 as_graphics.esp command/4 transfer, source and destination swapped
     -> test_axes_and_deciles, test_fill_left_to_right, test_scroll
  P2 as_graphics.esp fpoly_row/5 fills nothing -> test_gc_triangle
  P3 as_graphics.esp command/4 draw_polygon does nothing -> test_gc_triangle
  P4 bitmap.esp get_plane_count answers 6 (a colour screen: rmonitor.esp
     takes color, whose palette and full-colour paths the stand-in does
     not have) -> every test: test_axes_and_deciles, test_fill_left_to_
     right, test_gc_triangle, test_mono, test_pool_is_the_legend,
     test_restore_image, test_route, test_scroll, test_title
  P5 pmeter.py sample/1 packs run before idle -> test_axes_and_deciles,
     test_fill_left_to_right, test_gc_triangle, test_scroll
  P6 as_graphics.esp transfer/8 drops a transfer wider than one cell (the
     scroll's) -> test_scroll
  P7 as_graphics.esp save_full_color_image/6 of a window not shown reads
     one row lower -> test_pool_is_the_legend
  P8 as_graphics.esp restore_full_color_image/6 ignores the label height
     -> test_restore_image
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402
import pmeter as P  # noqa: E402

SW, SH = 16, 15                 # rmon.esp set_rec_size/6 for <= 32 PEs on a tall screen
GX, GY = 48, 20                 # rmon.esp make_com/11's first cell, inside dots
_RUNS = {}


def runs(key):
    if key not in _RUNS:
        if key == 'four':
            # 2 x 2 PEs, 8 samples of the test pattern; frames after each
            # sample (reply 3 + n)
            _RUNS[key] = P.run('rmonitor', (2, 2), samples='test', count=8,
                               marks=tuple(range(3, 12)))
        elif key == 'scroll':
            _RUNS[key] = P.run('rmonitor', (1, 2), samples='test', count=31,
                               marks=(3 + 30, 3 + 31))
        elif key == 'item100':
            _RUNS[key] = P.run('rmonitor', (1, 2), item=100, samples='idle', count=1)
    return _RUNS[key]


def monitor(r):
    return K.deref(r.m.get_slot(K.ClassRef('paragraph##runtime_monitor'), 'm'))


class Meter(unittest.TestCase):

    def geometry(self, r):
        mon = monitor(r)
        self.assertIsInstance(mon, K.Instance, 'no runtime_monitor was made')
        win = K.deref(r.m.get_slot(mon, 'window'))
        ox, oy = P.inside_origin(r.m, win)
        sx, sy = (K.resolve(r.m.get_slot(mon, s)) for s in ('sx', 'sy'))
        return mon, ox, oy, sx, sy

    def cell(self, rows, ox, oy, c, k):
        return P.block(rows, ox + GX + c * SW, oy + GY + k * SH, SW, SH)

    def legend(self, rows, ox, oy, sx, sy, decile):
        # performance_draw/9: SY = Y + (9 - N0) * H
        return P.block(rows, ox + sx, oy + sy + (9 - decile) * SH, SW, SH)

    def test_route(self):
        r = runs('four')
        whats = [w for w, _ in r.replies]
        self.assertEqual(whats, ['create', 'type', 'init'] + ['sample'] * 8)
        self.assertEqual(r.replies[0][1], [1])
        for w, rep in r.replies[1:]:
            self.assertEqual(rep, [1, b''], w)

    def test_mono(self):
        r = runs('four')
        self.assertEqual(K.resolve(r.m.get_slot(monitor(r), 'display')), K.Atom('mono'))

    def test_title(self):
        win = lambda r: K.deref(r.m.get_slot(monitor(r), 'window'))
        r = runs('four')
        self.assertEqual(K.deref(r.m.get_slot(win(r), 'title')).text, ' ParaGraph Runtime Monitor (C+R+S)')
        r = runs('item100')
        self.assertEqual(K.deref(r.m.get_slot(win(r), 'title')).text, ' ParaGraph Runtime Monitor (C)')

    def test_axes_and_deciles(self):
        r = runs('four')
        _, ox, oy, sx, sy = self.geometry(r)
        rows = r.frames[11]
        boxes = {d: self.legend(rows, ox, oy, sx, sy, d) for d in range(10)}
        # FINDING (2026-12-18): deciles 3 and 4 look the same here: rmon.esp
        # make_pattern/2 gives decile 3 the named pattern `dotted` and decile
        # 4 the held words 0000/AAAA, and the stand-in's `dotted`
        # (window_pane.esp named/3, its look OURS) is those same rows.  The
        # other eight boxes are distinct; decile 0 is white (make_pattern 1,
        # 16#"0000")
        self.assertEqual(boxes[3], boxes[4])
        self.assertEqual(len(set(boxes.values())), 9, 'the legend\'s boxes are not distinct')
        # its outline is set since 2026-12-27: rmon.esp draws the boxes with
        # draw_filled_rectangle/8's Line 1, an outline on the PSI's own
        # screens (as_graphics.esp, STRTGYSH)
        self.assertEqual({v for r in boxes[0][1:-1] for v in r[1:-1]}, {0})
        edge = boxes[0][0] + boxes[0][-1] + tuple(v for r in boxes[0] for v in (r[0], r[-1]))
        self.assertEqual(set(edge), {1})
        for c in range(8):
            for k in range(4):
                if k == 0 and c % 4 == 3:
                    continue            # a GC cell (test_gc_triangle)
                self.assertEqual(self.cell(rows, ox, oy, c, k), boxes[P.test_ratio(c, k) // 10],
                                 'cycle %d node %d' % (c, k))

    def test_fill_left_to_right(self):
        r = runs('four')
        _, ox, oy, sx, sy = self.geometry(r)
        blank = self.cell(r.frames[3], ox, oy, 0, 0)
        self.assertEqual(set(sum(blank, ())), {0}, 'the graph is not empty before a sample')
        for n in range(1, 9):
            rows = r.frames[3 + n]
            for k in range(4):
                if P.test_ratio(n - 1, k) >= 10:        # decile 0 is white
                    self.assertNotEqual(self.cell(rows, ox, oy, n - 1, k), blank, (n, k))
                self.assertEqual(self.cell(rows, ox, oy, n, k), blank, (n, k))

    def test_gc_triangle(self):
        r = runs('four')
        _, ox, oy, sx, sy = self.geometry(r)
        rows = r.frames[11]
        for c in (3, 7):
            got = self.cell(rows, ox, oy, c, 0)
            want = self.legend(rows, ox, oy, sx, sy, P.test_ratio(c, 0) // 10)
            self.assertNotEqual(got, want, c)
            # draw_gc/7: apex (W/2, H/8), base y H - H/8, from W/8 to W - W/8
            self.assertEqual(got[SH // 8][SW // 2], 1, 'apex dot not set')
            base = SH - SH // 8
            self.assertEqual(got[base][SW // 8 + 1:SW - SW // 8], (1,) * (SW - 2 * (SW // 8) - 1))
            self.assertEqual(got[base - 2][SW // 2], 0, 'the inside is not cleared')
            for (y, x) in ((0, 0), (0, SW - 1), (SH - 1, 0), (SH - 1, SW - 1)):
                self.assertEqual(got[y][x], want[y][x], (c, x, y))

    def test_scroll(self):
        r = runs('scroll')
        _, ox, oy, sx, sy = self.geometry(r)
        full, after = r.frames[33], r.frames[34]
        blank = (tuple([0] * SW),) * SH
        for k in range(2):
            for j in range(15):
                self.assertEqual(self.cell(after, ox, oy, j, k), self.cell(full, ox, oy, j + 15, k),
                                 (j, k))
            for j in range(16, 30):
                self.assertEqual(self.cell(after, ox, oy, j, k), blank, (j, k))
        boxes = {d: self.legend(after, ox, oy, sx, sy, d) for d in range(10)}
        for k in range(2):
            self.assertEqual(self.cell(after, ox, oy, 15, k), boxes[P.test_ratio(30, k) // 10], k)
        self.assertNotEqual(self.cell(after, ox, oy, 15, 1), blank)

    def test_pool_is_the_legend(self):
        # set_lookup_flag/5: 16 x 4 dots from (SX + 2, SY + 1) of each box;
        # put_pool/1: pool element d is decile d's
        r = runs('four')
        mon, ox, oy, sx, sy = self.geometry(r)
        pool = K.resolve(r.m.get_slot(mon, 'pool'))
        self.assertEqual(len(pool.args), 10)
        for d in range(10):
            dots = P.block(r.frames[3], ox + sx + 2, oy + sy + (9 - d) * SH + 1, 16, 4)
            want = [int(''.join(str(1 - b) for b in row), 2) for row in dots]
            self.assertEqual([w & 0xffff for w in pool.args[d].args], want, d)

    def test_restore_image(self):
        # a run of its own: it draws on the meter's window
        r = P.run('rmonitor', (1, 2), samples='idle', count=0)
        m = r.m
        mon, ox, oy, _, _ = self.geometry(r)
        win = K.deref(m.get_slot(mon, 'window'))
        m.reset()
        h = K.Var()
        for _ in m.solve_send(win, 'get_label_height', [h, win]):
            label = K.resolve(h)
            break
        words = [0xF00F, 0x1234, 0x8001, 0xFFFF, 0x0000]
        image = K.Str('')
        image.set_codes(words)
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(
            win, 'restore_full_color_image', [image, 100, 120 + label, 16, 5, win])))
        dots = P.block(list(r.dev.frame.rows), ox + 100, oy + 120, 16, 5)
        self.assertEqual([int(''.join(str(1 - b) for b in row), 2) for row in dots], words)


if __name__ == '__main__':
    unittest.main()
