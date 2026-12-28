#!/usr/bin/env python3
"""The Voronoi program (IFS No.20; psi/voronoi.py): its ESP half on kl0,
and the packets of the live run (psi/app_tapes/voronoi.json, PIMOS and GDCC
on ref/native) replayed, against the manual's figure (man/Voro-E.eps) and
the vertices computed here.  About 10 s; no checkpoint needed.

    python3 psi/test_voronoi.py

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| `no_select` fields without a value (standard_choice_window) | all but test_compiled_whole |
| show/1 of a window on the screen does nothing | setUpClass (the packets leave the tape) |
| a right click not delivered | setUpClass |
| directory/6 with the file's own name for its directory | setUpClass |
| `broken` lines solid | test_screens |
| one vertex 3 dots off, in the tape | test_vertices |
"""
import itertools
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import voronoi  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'voronoi.json')

# Voro-E.eps's lines (tgif's numbers) that end at two of its marked
# vertices; its other lines run out to the frame, (8, 8) to (400, 288)
INNER = [((100, 152), (111, 206)), ((139, 120), (100, 152)), ((220, 134), (139, 120)), ((162, 228), (111, 206)),
         ((221, 134), (162, 228)), ((240, 128), (220, 134)), ((247, 119), (240, 128)), ((244, 106), (247, 119)),
         ((361, 105), (247, 119))]
OUTER = [((100, 152), (12, 129)), ((362, 105), (396, 86)), ((111, 206), (20, 286)), ((104, 14), (138, 120)),
         ((274, 14), (244, 107)), ((162, 228), (188, 286)), ((162, 14), (245, 107))]


def there(p):
    """a point of the figure in the program's dots"""
    return 3 * (p[0] - 8), 3 * (p[1] - 8)


def centre(a, b, c):
    """the point as far from A as from B and C; None on one line"""
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if not d:
        return None
    f, g, h = (p[0] ** 2 + p[1] ** 2 for p in (a, b, c))
    return ((f * (b[1] - c[1]) + g * (c[1] - a[1]) + h * (a[1] - b[1])) / d,
            (f * (c[0] - b[0]) + g * (a[0] - c[0]) + h * (b[0] - a[0])) / d)


class Voronoi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = voronoi.APP.replay(TAPE)
        cls.polygons = voronoi.polygons(cls.psi.got)
        cls.inside = [v for v in {v for q in cls.polygons.values() for s in q for v in s}
                      if 0 < v[0] < 1220 and 0 < v[1] < 886]

    def test_compiled_whole(self):
        ts, rep = voronoi.APP.compile_esp()
        self.assertEqual((len(ts), rep), (9, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """every item of the Menu, its `end`, the windows gone, GDCC's
        window back at its prompt"""
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        window = self.psi.pimos_window()
        self.assertIn('demo3: go .', window)
        self.assertTrue(window.rstrip().endswith('[16]'), window[-80:])

    def test_vertices(self):
        """each of the ten points has its polygon, and the vertices inside
        the window are the ones there are (the centres of the circles
        through three points with no other inside), cut to whole dots"""
        pts = voronoi.POINTS
        self.assertEqual(set(self.polygons), set(pts))
        real = []
        for t in itertools.combinations(pts, 3):
            o = centre(*t)
            if o and 0 < o[0] < 1220 and 0 < o[1] < 886 and \
                    all(math.dist(o, p) >= math.dist(o, t[0]) - 1e-6 for p in pts):
                real.append((int(o[0]), int(o[1])))
        self.assertEqual(sorted(self.inside), sorted(real))
        self.assertEqual(len(real), 10)

    def nearest(self, p):
        """the vertex the figure's P stands for: within 20 dots, 7 of the
        drawing's units (measured: 0 to 6)"""
        v = min(self.inside, key=lambda w: math.dist(w, there(p)))
        self.assertLess(math.dist(v, there(p)), 20, p)
        return v

    def test_the_printed_figure(self):
        """every line of the manual's figure is a line here: the same two
        vertices, or the same vertex and out to the frame the same way"""
        lines = {frozenset(s) for q in self.polygons.values() for s in q}
        for a, b in INNER:
            self.assertIn(frozenset((self.nearest(a), self.nearest(b))), lines)
        for a, b in OUTER:
            v, end = sorted((a, b), key=lambda p: min(math.dist(w, there(p)) for w in self.inside))
            v, g = self.nearest(v), there(end)
            ends = [w for s in lines if v in s for w in s if w != v and w not in self.inside]
            # how far G is from the line v-w, on w's side of v
            off = [abs((w[0] - v[0]) * (g[1] - v[1]) - (w[1] - v[1]) * (g[0] - v[0])) / math.dist(v, w)
                   for w in ends if (w[0] - v[0]) * (g[0] - v[0]) + (w[1] - v[1]) * (g[1] - v[1]) > 0]
            self.assertTrue(off and min(off) < 20, (a, b, ends, off))

    def test_search(self):
        """a click at (597, 449) of the drawing is in the polygon of (435,
        501), the nearest point; PIMOS answers with that one's"""
        import fep
        import fep_bridge as FB
        flushes = [fep.unjis(p[4]) for p in map(FB.show, self.psi.got) if len(p) > 4 and isinstance(p[4], bytes)]
        flushes = [t for t in flushes if t.startswith('flush(')]
        near = min(voronoi.POINTS, key=lambda p: math.dist(p, (597, 449)))
        self.assertEqual(near, (435, 501))
        self.assertEqual(len(flushes), 1)
        self.assertRegex(flushes[0], r'^flush\(\{\d+,435,501,')

    def test_screens(self):
        self.assertEqual(voronoi.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
