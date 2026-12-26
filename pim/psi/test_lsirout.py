#!/usr/bin/env python3
"""lsirout (IFS No.58) on PIMOS and SIMPOS together (psi/lsirout.py,
psi/readme/lsirout.md): INSTALL 2(4)'s session to its end.

Injections: see the end of this header (OBSERVED).
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lsirout  # noqa: E402
import pimos_esp as P  # noqa: E402
import pimos_esp_check as C  # noqa: E402


class Lsirout(C.Session):
    APP = lsirout.APP
    CLASSES = ['haisen##block_f_conv', 'haisen##block_f_reader', 'haisen##canvas']
    LABELS = ['listener_place', 'router', 'do_it', 'select_1', 'start_routing', 'select_2',
              'end_routing']
    SHOTS = {'do_it': 'lsirout_1_data_pathname.png', 'select_1': 'lsirout_2_set_up.png',
             'select_2': 'lsirout_3_routed.png', 'end_routing': 'lsirout_4_route.png',
             'stop': 'lsirout_5_end.png'}
    PINS = dict(exchanges=28, instructions=8337379)

    def test_block_bin(self):
        """INSTALL 2(3): block.bin, five words a block of the held blocklist"""
        import kl0 as K
        import mendels as M
        d = self.psi.m.get_slot(K.ClassRef('simpos##directory'), 'root')
        for part in ('sys', 'user', 'haisen', 'DATA'):
            d = dict(M._entries(self.psi.m, d))[part]
        f = dict(M._entries(self.psi.m, d))['block.bin']
        got = K.deref(self.psi.m.get_slot(f, 'contents')).codes()
        self.assertEqual(got[:10], [0, 1, 1, 4, 1, 0, 1, 2, 1, 4])
        self.assertEqual(len(got), 8 * 5)

    def test_route(self):
        """the lines PIMOS sent (io 1 horizontal, 2 vertical: x0 y0 x1 y1)
        join the net's two terminals (2,2) and (0,4), end to end, cross no
        cell of the blocks and bend at neither point of pointlist"""
        lines = {k: [tuple(c[i:i + 4]) for i in range(0, len(c), 4)]
                 for k, c in self.strings() if k in (1, 2)}
        self.assertEqual(lines[1], [(5, 3, 2, 3), (0, 0, 5, 0)])
        self.assertEqual(lines[2], [(2, 3, 2, 2), (5, 0, 5, 3), (0, 4, 0, 0)])
        blocks = {(x, y) for a, b in (((1, 1), (4, 1)), ((1, 2), (1, 4)), ((2, 4), (6, 4)),
                                      ((6, 1), (6, 3)))
                  for x in range(a[0], b[0] + 1) for y in range(a[1], b[1] + 1)}
        cells, ends = set(), {}
        for x0, y0, x1, y1 in lines[1] + lines[2]:
            for x in range(min(x0, x1), max(x0, x1) + 1):
                for y in range(min(y0, y1), max(y0, y1) + 1):
                    cells.add((x, y))
            for e in ((x0, y0), (x1, y1)):
                ends[e] = ends.get(e, 0) + 1
        self.assertFalse(cells & blocks)
        self.assertEqual(sorted(e for e, n in ends.items() if n == 1), [(0, 4), (2, 2)])
        self.assertFalse({e for e, n in ends.items() if n == 2} & {(6, 0), (5, 2)})

    def test_bag(self):
        """the bag the routed lines are kept in for a redraw (the session
        makes none): frozen lists added, given back oldest first"""
        import espc
        import kl0 as K
        ts, failed = espc.compile_text("""class bag_probe has
:go(_, R) :- :create(#bag, B, []), freeze([1, 2], F), :add(B, F), freeze([3], G), :add(B, G),
        :get_contents(B, L), melted(L, R);
local
melted([], []) :- !;
melted([X | R], [Y | S]) :- melt(X, Y), melted(R, S);
end.
""", 'user')
        self.assertFalse(failed)
        lib = self.psi.m.lib
        lib.add(ts[0])
        (got,) = K.call_class_method(self.psi.m, 'user##bag_probe', 'go', [K.Var()])
        self.assertEqual(str(K.resolve(got[0])).replace(' ', ''), '[[1,2],[3]]')

    def test_result(self):
        """the Listener's answer: time, 1 net routed, 0 not, 100.0 %"""
        self.assertIn('A ={1.606250E-2,1,0,1000}', self.console('KL1 Listener'))


class InPlace(unittest.TestCase):
    def test_set_element(self):
        """pimos_esp.set_element_in_place: a string reached with its MRB off is
        written where it is, one reached with it on is copied; the elements
        are pimm.py's either way, the pad and the neighbours untouched"""
        import pimm
        for size in (1, 8, 16, 32):
            for mrb in (0, 1):
                m, ref = pimm.Machine(), pimm.Machine()
                P.set_element_in_place(m)
                elems = [k & 1 if size == 1 else k + 1 for k in range(7)]
                s, r = m.make_string(size, elems), ref.make_string(size, elems)
                for i, e in ((0, 0), (3, 1), (6, 0), (5, 0x1ff)):
                    t = m.set_element((s[0] | mrb, s[1]), i, e)
                    r = ref.set_element(r, i, e)
                    self.assertEqual(m.string(t), ref.string(r))
                    # a new string has its MRB on (pimm.py make_string)
                    self.assertEqual(t[1] == s[1], not mrb and i != 0)
                    self.assertEqual(t[0], pimm.STRG)
                    s = t
                self.assertEqual(m.in_place, 0 if mrb else 3)
                self.assertRaises(pimm.Unimplemented, m.set_element, s, 7, 0)


if __name__ == '__main__':
    unittest.main()
