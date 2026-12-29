"""GOG's local searches on their printed problems: the HELD SHICHO.ESP and
CAPTURE.ESP (gog_esp, IFS No.52) run on the positions of ICOT TR-720, "The
Specifications of GO Generation" (1991; TR-719 is the Japanese text), page
images read 2026-12-28 (psi/readme/gog_esp.md "The printed problems").

test_shicho: Fig. 5.12 (PDF p.33, folio 32), one board with four ladders,
Black to play, "all answers are Black can capture them"; Dia. 5.14 prints
the moves searched: 30, 12, 28, 66.  The held search gives the same four
numbers and captures.
test_capture: Fig. 5.15 (PDF p.38, folio 37), problems 1 to 3 (crane's
nest, clamp, net); Dia. 5.17 prints 5, 9 and 15 moves: the same.  The
figure does not say where on the board the fragments lie; they are put in
the middle (OURS).  Problem 4 is captured too, but in 215 moves (or 189
with a depth of 200) where the table prints 39: the held release is later
than the report (its readme's limit is 100 moves, the report's 200), so
that number is not pinned.

test_specification_release: Appendices A and D against the two releases'
own tables.

The search board is the program's own la_board (LABRD.ESP), its stones put
with its move2/4; the count is its la_nodesu when the search ends.

Injections, OBSERVED 2026-12-28 (tools/injections/gog_search.json):
  path_marks_not_cleared   test_capture, test_shicho
  or_for_xor               test_capture, test_shicho
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import test_gog_esp as TG  # noqa: E402

# Fig. 5.12, (column, row) from the upper left corner; the rest is empty
LADDERS = """
............W..WW.W
........W....W.....
B.............B...W
W..B......B.......W
...WB..B.......B...
....B..WB.....WB...
........B.....B..W.
"""
# Fig. 5.15's fragments without their empty border
NEST = """
..W..
B...B
BWWWB
.BBB.
"""
CLAMP = """
.BBB.
BW.W.
BW..W
.B...
"""
NET = """
B...
BWW.
.BBB
"""

# Appendix A (PDF p.70-71, folios 69-70): the potential a black stone (100)
# gives the points round it, by the stone's place, A (inside) to E4 (the
# corner); `.` none.  Read off the page image; two 6s of A's left side do
# not show there (the pattern is symmetrical)
POTENTIALS = """
A  .  .  .  .  5  .  .  .  . /  .  .  6  7  7  7  6  .  . /  .  6  7 10 12 10  7  6  .
   .  7 10 19 35 19 10  7  . /  5  7 12 35 100 35 12  7  5 / .  7 10 19 35 19 10  7  .
   .  6  7 10 12 10  7  6  . /  .  .  6  7  7  7  6  .  . /  .  .  .  .  5  .  .  .  .
B  .  7 16 26 42 26 16  7  . /  . 12 14 20 24 20 14 12  . /  .  7 16 26 42 26 16  7  .
   5  7 12 35 100 35 12  7  5 / .  7 10 19 35 19 10  7  . /  .  6  7 10 12 10  7  6  .
   .  .  6  7  7  7  6  .  . /  .  .  .  .  5  .  .  .  .
D1 33 30 45 70 38 20 14  . / 48 31 52 100 45 19 13  5 / 26 20 26 35 19 10  7  .
   16 14 16 12 10  7  6  . /  7 12  7  7  7  6  .  . /  .  .  .  5  .  .  .  .
E2 57 66 100 54 22 14  5 / 29 29 42 19 10  7  . / 17 17 18 10  7  6  .
   13 13  7  7  6  .  . /  .  .  5  .  .  .  .
E4 100 54 22 14  5 / 54 19 10  7  . / 22 10  7  6  . / 14  7  6  .  . /  5  .  .  .  .
"""


def stones(text, x=1, y=1):
    return [(x + i, y + j, {'B': 'black', 'W': 'white'}[c])
            for j, row in enumerate(text.split()) for i, c in enumerate(row) if c != '.']


class Search(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gog_esp
        cls.m = TG.live()
        gog_esp.install(cls.m)
        # la_nodesu at the end of the outermost search: restore_la_joho/2
        # puts the caller's back, the last time for the whole search
        cls.ends = []
        send = cls.m.dispatch

        def dispatch(recv, name, arity, *r, **k):
            if name == 'restore_la_joho':
                import kl0 as K
                cls.ends.append(cls.m.get_slot(K.deref(recv), 'la_nodesu'))
            return send(recv, name, arity, *r, **k)
        cls.m.dispatch = dispatch

    def ask(self, o, name, *args):
        import kl0 as K
        v = K.Var()
        for _ in self.m.solve_send(o, name, list(args) + [v, o]):
            return K.deref(v)
        self.fail('%s fails' % name)

    def board(self, position):
        import kl0 as K
        cls, v = K.ClassRef('cgs##la_board'), K.Var()
        self.assertEqual(len(list(self.m.solve_send(cls, 'new', [v, cls]))), 1)
        b = K.deref(v)
        self.assertTrue(any(True for _ in self.m.solve_send(b, 'create_ten', [19, b])))
        for x, y, c in position:
            self.ask(b, 'move2', self.ask(b, 'get_ten', x, y), K.Atom(c))
        return b

    def result(self, t):
        """((x, y) of the move, the value: 10 success, -10 failure, 0 unknown)"""
        import kl0 as K
        t = K.deref(t)
        m, v = K.deref(t.args[0]), K.deref(K.deref(t.args[1]).args[0])
        return (self.m.get_slot(m, 'position_x'), self.m.get_slot(m, 'position_y')), v

    def test_shicho(self):
        import kl0 as K
        b = self.board(stones(LADDERS))
        cls, got = K.ClassRef('cgs##shicho'), []
        for x, y in ((1, 4), (4, 5), (8, 6), (15, 6)):      # the numbered stones
            r = self.ask(cls, 'shicho', b, 0, K.Atom('black'), self.ask(b, 'get_ten', x, y))
            got.append(self.result(r) + (self.ends[-1],))
        # the moves searched and the captures PRINTED; the first moves OBSERVED
        self.assertEqual(got, [((2, 4), 10, 30), ((3, 5), 10, 12), ((7, 6), 10, 28),
                               ((14, 6), 10, 66)])

    def test_capture(self):
        import kl0 as K
        cls, got = K.ClassRef('cgs##capture'), []
        for text, x, y in ((NEST, 9, 10), (CLAMP, 9, 9), (NET, 9, 9)):
            b = self.board(stones(text, 8, 8))
            target = self.ask(self.ask(b, 'get_ten', x, y), 'get_ren')
            # depth 20 and 200 moves at most (p.33 and 82, folios 33, 82)
            r = self.ask(cls, 'capturel2', b, target, K.Atom('black'), 0, K.Atom('hokaku'), 20, 200)
            (mx, my), v = self.result(r)
            got.append(((mx - 7, my - 7), v, self.ends[-1]))
        # the first moves OBSERVED: they are the known answers (the nest's
        # placement, the clamp, the net at one point's distance)
        self.assertEqual(got, [((3, 2), 10, 5), ((4, 3), 10, 9), ((4, 1), 10, 15)])

    def test_specification_release(self):
        """the parallel GOG's ESP half (IFS No.53) is the program TR-720
        specifies: its potential patterns (POT_P_D.ESP) are Appendix A's,
        its size function and edge base points (PLAYSLOT.ESP) Appendix D's
        (PDF p.82, folio 81).  The sequential release (IFS No.52) is later:
        "Modified by Sei" """
        import re
        import gog_kl1
        import gog_esp
        printed = {}
        for line in POTENTIALS.strip().split('\n'):
            if line[0] != ' ':
                name, line = line.split(None, 1)
                printed[name] = []
            printed[name] += [[int(x) if x != '.' else None for x in r.split()]
                              for r in line.split('/')]

        def patterns(raw):
            out = {}
            for body in re.findall(r'get_pattern\(\d+,\[(.*?)\]\):-', raw, re.S):
                pts = {(int(x), int(y)): int(v)
                       for x, y, v in re.findall(r'\[\s*(-?\d+),(-?\d+),(\d+)\]', body)}
                if pts:
                    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                    out[re.search(r'\((\w+)\)', body)[1]] = [
                        [pts.get((x, y)) for x in range(min(xs), max(xs) + 1)]
                        for y in range(min(ys), max(ys) + 1)]
            return out
        # the archive numbers rows one letter behind the report: its B2 is C,
        # C is C2, D is E, D4 is E4
        name = {'A': 'A', 'B': 'B', 'D1': 'C2', 'E2': 'D2', 'E4': 'D4'}
        kl1 = gog_kl1.archive()['POT_P_D.ESP'].decode('latin1')
        got = patterns(kl1)
        self.assertEqual({k: got[name[k]] for k in printed}, printed)
        slots = gog_kl1.archive()['PLAYSLOT.ESP'].decode('latin1')
        self.assertIn('{2,10,21,33,45,55,63,77,83,90,97,100}', slots)
        self.assertIn('{8.0,12.0,16.0,16.4,16.8,17.1,17.4,17.6,17.8,18.0}', slots)
        esp = {n.split('/')[-1]: b for n, b in gog_esp.archive().items()}
        later = esp['POT_P_D.ESP'].decode('latin1')
        self.assertIn('Modified by Sei', later)
        self.assertNotEqual(patterns(later)['A'], printed['A'])


if __name__ == '__main__':
    unittest.main()
