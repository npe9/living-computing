"""GRAPE's clustering against the printed examples (ICOT TR-795, Ueda and
Kunifuji 1992, and TM-860, Kunifuji et al. 1990; page images read
2026-12-28; psi/readme/fuzclust.md "The printed examples").

test_figure_1: TR-795 Fig. 1 (PDF p.10, folio 9), a 5 x 5 similarity
matrix and its tree: fuzzy/4 (psi/fuzclust.py, RECONSTRUCTED) gives the
printed levels 0.2, 0.6, 0.8, 1.0.  1 and 3 are 1.0 alike, "equivalent"
(p.8), and stay one leaf.
test_figure_4: TR-795 Fig. 4 (PDF p.13, folio 12), a screen: the matrix of
Machintosh, SUN, IBM-PC, PSI and the trees GRAPE drew for it (the user's
own, the other participant's `fspsi298`, `average`).  The HELD tree.tree,
sh_tree.clu, sketch.graph and draw.graph on our fuzzy/4 draw them: the
objects left to right, the forks' levels, the level marks at the left.
The matrix of fspsi298 is not printed: only which pair was given is read
off its tree.
test_merge: TM-860 Appendix B (PDF p.11, folio 10), "merging two similarity
matrices", written here step by step, against the HELD matrix.tree
average_matrix/2 and create_total_matrix/4 on 40 random pairs; Theorems 1
and 2 of Appendix A (p.10-11, folios 9-10) on the result.
test_ahp, test_help_mark: TM-997 (January 1991) Figs. 12 and 13, two
comparison tables with their weights and consistency, against the HELD
matrix.comp; and the mark in the tree windows' menus.

Injections, OBSERVED 2026-12-28 (tools/injections/grape_printed.json):
  equivalents_parted       test_figure_1, test_fuzzy_clustering, test_merge
  clusters_from_the_left   test_figure_1, test_figure_4, test_fuzzy_clustering
  no_root_level            test_figure_4, test_fuzzy_clustering, test_merge
  last_level_missing       test_figure_4, test_fuzzy_clustering, test_merge
  help_mark_a_brace        test_help_mark
  power_method_stops_early test_ahp
"""
import itertools
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fuzclust  # noqa: E402
import test_grape as TG  # noqa: E402

FIG1 = [[1, .2, 1, .6, .2], [.2, 1, .2, .2, .8], [1, .2, 1, .6, .2], [.6, .2, .6, 1, .2],
        [.2, .8, .2, .2, 1]]
# top to bottom as printed, a level a column
FIG1_TREE = [['12345'], ['134', '25'], ['13', '4', '25'], ['13', '4', '2', '5']]
FIG4 = ['Machintosh', 'SUN', 'IBM-PC', 'PSI']


def lst(xs):
    import kl0 as K
    t = K.NIL
    for x in reversed(xs):
        t = K.Cons(x, t)
    return t


def rows(m):
    import kl0 as K
    return lst([lst([K.Flt.of(float(x)) for x in r]) for r in m])


def merge(a, b):
    """TM-860 Appendix B, Steps 1 to 5"""
    n = len(a)
    c = [[(a[i][j] + b[i][j]) / 2 for j in range(n)] for i in range(n)]     # Step 2
    d = [[None] * n for _ in range(n)]

    def put(i, j, v):
        """d_ij given: every k with d_ik known gives d_jk (Step 4.2)"""
        d[i][j] = d[j][i] = v
        for i, j in ((i, j), (j, i)):
            for k in range(n):
                if d[i][k] is not None and d[j][k] is None:
                    put(j, k, min(d[i][j], d[i][k]))
    for z in sorted({v for r in c for v in r}, reverse=True):               # Steps 3, 4
        for i, j in itertools.product(range(n), repeat=2):                  # Step 4.1
            if c[i][j] == z and d[i][j] is None:
                put(i, j, z)
    return d


class Printed(TG.Unit):
    def setUp(self):
        self.m = TG.live()

    def fuzzy(self, m, names):
        import kl0 as K
        f = self.new('user##fuzzy_clustering', 'new')
        return TG.py(self.ask(f, 'fuzzy', rows(m), lst([K.Str(n) for n in names])))

    def tree(self, m, names, title):
        """the held tree.tree's tree of the matrix, made and drawn as in
        the figure's small windows (display_window/1)"""
        import kl0 as K
        t = self.ask(K.ClassRef('user##tree'), 'create_tree', K.Str(title))
        self.assertEqual(self.send(t, 'init_matrix', len(names)), 1)
        self.assertEqual(self.send(t, 'set_matrix', rows(m)), 1)
        self.assertTrue(self.once(t, 'make_tree', lst([K.Str(n) for n in names]), K.Str('Groupware')))
        self.assertTrue(self.once(t, 'display_window'))
        return t

    def shape(self, t):
        """(the leaves left to right, {the leaves under a fork: its level})"""
        import kl0 as K

        def all_of(slot):
            ix, out = self.m.get_slot(t, slot), []
            while True:
                v = K.Var()
                if not list(self.m.solve_send(ix, 'get_at', [v, len(out), ix])):
                    return out
                out.append(TG.py(next(K.deref(v) for _ in self.m.solve_send(ix, 'get_at',
                                                                            [v, len(out), ix]))))
        nodes, arcs = all_of('node'), all_of('arc')

        def under(i):
            ko = [b for a, b, _ in arcs if a == i]
            return [i] if not ko else [x for k in ko for x in under(k)]
        name = {i: n[0] for i, n in enumerate(nodes)}
        x = {i: n[2] for i, n in enumerate(nodes)}
        leaves = sorted((i for i, n in name.items() if n), key=lambda i: x[i])
        forks = {' '.join(name[k] for k in sorted(under(i), key=lambda k: x[k])): nodes[i][3]
                 for i in name if sum(a == i for a, _, _ in arcs) > 1}
        return [name[i] for i in leaves], forks

    def marks(self):
        """the level marks down the left edge of the one tree window drawn
        (300 x 200 at 488, 362, MEASURED; the marks in its columns 491 to 505)"""
        import windev
        import winfb
        fr = windev.device(self.m).frame.rows
        col = [fr[y] >> (winfb.W - 1 - 505) & 0x7fff != 0 for y in range(384, 577)]
        return sum(1 for a, b in zip([0] + col, col) if b and not a)

    def test_figure_1(self):
        got = self.fuzzy(FIG1, '12345')
        # sketch_graph draws a level's list from the right (the bottom, as
        # the figure lies), so the list is the figure's upside down
        self.assertEqual([[''.join(sorted(c)) for c in lv][::-1] for lv in got], FIG1_TREE)
        # "the matrix is equivalent to the tree structure and these can be
        # transformed each other" (p.8): the levels give the matrix back
        back = [[max(a for a, lv in zip((.2, .6, .8, 1), got) if any(i in c and j in c for c in lv))
                 for j in '12345'] for i in '12345']
        self.assertEqual(back, FIG1)
        # the held fuzzy_tree and sketch_graph on it: four leaves, 3 with 1
        t = self.tree(FIG1, '12345', 'figure 1')
        self.assertEqual(self.shape(t), (['1', '4', '2', '5'], {'1 4 2 5': 1, '1 4': 2, '2 5': 3}))

    def test_figure_4(self):
        own = [[1, 0, .8, 0], [0, 1, 0, .55], [.8, 0, 1, 0], [0, .55, 0, 1]]
        other = [[1, 0, .8, 0], [0, 1, 0, 0], [.8, 0, 1, 0], [0, 0, 0, 1]]
        row = ['Machintosh', 'IBM-PC', 'SUN', 'PSI']
        every, pc, ws = 'Machintosh IBM-PC SUN PSI', 'Machintosh IBM-PC', 'SUN PSI'
        # the user's own tree and `average`: SUN and PSI part one level
        # above Machintosh and IBM-PC; five marks
        for m in (own, merge(own, other)):
            t = self.tree(m, FIG4, 'average')
            self.assertEqual(self.shape(t), (row, {every: 1, ws: 2, pc: 3}))
            self.assertEqual(self.marks(), 5)
            self.m = TG.live()          # one window on the screen
        # fspsi298: SUN and PSI hang from the root; four marks
        t = self.tree(other, FIG4, 'fspsi298')
        self.assertEqual(self.shape(t), (row, {every: 1, pc: 2}))
        self.assertEqual(self.marks(), 4)

    def test_merge(self):
        rnd = random.Random(860)
        import kl0 as K
        t = self.ask(K.ClassRef('user##average_tree'), 'create_average_tree', K.Str('average'))
        for _ in range(40):
            n = rnd.randint(2, 6)
            ab = []
            for _k in range(2):
                m = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
                for i, j in itertools.combinations(range(n), 2):
                    m[i][j] = m[j][i] = rnd.choice((0, 0, .25, .5, .75, 1))
                ab.append(merge(m, m))          # a similarity matrix each
            want = merge(*ab)
            self.assertEqual(self.send(t, 'init_matrix', n), 1)
            av = self.ask(t, 'average_matrix', lst([rows(m) for m in ab]))
            got = TG.py(self.ask(t, 'create_total_matrix', av, n))
            self.assertEqual(got, want, ab)
            # Theorem 1: at most n values; Theorem 2: of a_ij, a_jk, a_ki the
            # two smallest are equal
            self.assertLessEqual(len({v for r in got for v in r}), n)
            for i, j, k in itertools.product(range(n), repeat=3):
                a = sorted((got[i][j], got[j][k], got[k][i]))
                self.assertEqual(a[0], a[1])
            # so fuzzy/4 has at most n levels, the last its 1.0 cut
            lv = self.fuzzy(got, 'abcdef'[:n])
            self.assertEqual(len(lv), len({v for r in got for v in r}))

    def ahp(self, m):
        """(the weights, 整合値) of a comparison matrix: the held matrix.comp
        get_priority/4, and hikaku.comp get_seigousei/5's (max - n)/(n - 1)
        (:896-908, local), cut to three places as the tables show them"""
        import kl0 as K
        t = self.new('user##ahp_matrix', 'new')
        top, w = K.Var(), K.Var()
        self.assertTrue(self.once(t, 'get_priority', rows(m), top, w))
        cons = (K.deref(top).value - len(m)) / (len(m) - 1)
        out, w = [], K.deref(w)
        while isinstance(w, K.Cons):
            out.append(K.deref(w.args[0]).value)
            w = K.deref(w.args[1])
        return out, cons

    def test_ahp(self):
        # TM-997 Fig. 13 (PDF p.20, folio 19), a screen: 1 3 2, 1/3 1 1/3,
        # 1/2 3 1: weights 0.527 0.139 0.332, 整合値 0.026
        w, cons = self.ahp([[1, 3, 2], [1 / 3, 1, 1 / 3], [1 / 2, 3, 1]])
        self.assertEqual([int(x * 1000) / 1000 for x in w], [.527, .139, .332])
        self.assertEqual(int(cons * 1000) / 1000, .026)
        # Fig. 12 (PDF p.19, folio 18): one pair not compared, filled by
        # Harker's method: the unknown 0, the diagonal one more (harker.comp
        # uncomplite_mat/3, written out here); weights 0.109 0.763 0.127,
        # 整合値 0.000, the pair shown as *0.85 and *1.16
        w, cons = self.ahp([[2, 1 / 7, 0], [7, 1, 6], [0, 1 / 6, 2]])
        self.assertEqual([int(x * 1000) / 1000 for x in w], [.109, .763, .127])
        self.assertLess(cons, .001)
        self.assertEqual([int(w[0] / w[2] * 100) / 100, int(w[2] / w[0] * 100) / 100], [.85, 1.16])

    def test_help_mark(self):
        # TM-997 Figs. 12 to 14: the last item of the tree windows' menus is
        # the GRAPE mark; grape_16 holds it at 0x237b, 13 x 16
        import kl0 as K
        import winfb
        for member in ('menu.graph', 'ahp_menu.comp'):
            t = fuzclust.text('fuzclust/src/' + member)
            self.assertEqual(t.count('<237b>'), 3, member)
            self.assertNotIn('"{"', t)
        self.assertEqual(list(K.Str('<237b>').codes()), [0x237b])
        f = winfb.Font(fuzclust.f822_of(fuzclust.archive()['fuzclust/install/grape_16.font']))
        self.assertEqual(list(f.records[0x237b][2:4]), [13, 16])
        self.assertTrue(winfb.jis_indexable(0x237b))


# TG's own cases are test_grape.py's to run
del TG.Session, TG.Tree, TG.Ism, TG.Pools, TG.Windows, TG.Ours

if __name__ == '__main__':
    unittest.main()
