#!/usr/bin/env python3
"""DISC's nemuri text against the FGCS'92 booklet (psi/disc_nemuri.py).
Skipped without the archive.  Injections observed 2026-12-27 on private
edits of disc_nemuri.py, each restored:
  the display left on the held display2.data -> test_display only
  paragraph 2's printed tree nested to the left -> test_held_trees,
      test_generated
  the marks dropped from MARKED -> test_marks only
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import disc                      # noqa: E402
import disc_nemuri as N          # noqa: E402

try:
    disc.archive()
    HELD = True
except Exception:
    HELD = False


@unittest.skipUnless(HELD, 'the DISC archive is not on disk')
class Nemuri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = N.machine()

    def test_held_trees(self):
        """nemuri_d.data (HELD) is the booklet's final tree (PRINTED)"""
        self.assertEqual(N.held_trees(), {k: t for k, (_, t) in N.PRINTED.items()})

    def test_generated(self):
        """the held generator gives every printed tree; the held scorer
        puts it first for paragraph 3 only (FINDING, readme/disc.md)"""
        at = {}
        for key, (seq, tree) in N.PRINTED.items():
            c = N.candidates(self.m, seq)
            at[key] = ([t for t, _ in c].index(tree) + 1, len(c), dict(
                (str(t), s) for t, s in c)[str(tree)])
        self.assertEqual(at, {'chapter': (5, 5, -21), '1': (2, 2, -1), '2': (5, 5, -11),
                              '3': (1, 2, 0), '4': (5, 5, -2)})

    def test_marks(self):
        """the printed marks, given to the held generator, leave only the
        printed tree for paragraph 1 and drop two others for paragraph 2"""
        one = N.candidates(self.m, N.MARKED['1'])
        self.assertEqual([t for t, _ in one], [N.PRINTED['1'][1]])
        two = [t for t, _ in N.candidates(self.m, N.MARKED['2'])]
        self.assertEqual(len(two), 3)
        self.assertIn(N.PRINTED['2'][1], two)

    def test_printed_example(self):
        """TM-657 PDF p.9 (folio 7), DISC's authors' worked example, the
        paragraphs 1 <-> 2 -> 3 -> 4 * 5: "14 possible combinations", and,
        the topic showing "a direct relationship between paragraphs (2) and
        (3)", ((((1 <-> (2 -> 3)) -> 4) * 5).  The held generator gives 14;
        of those that join 2 and 3 directly the held scorer (it has no
        topic rule) puts none above the printed one.  * is 指示 (TR-501
        PDF p.7), `siji` here"""
        c = N.candidates(self.m, [1, 'taihi', 2, 'junsetsu', 3, 'junsetsu', 4, 'siji', 5])
        self.assertEqual(len(c), 14)
        direct = {str(t): s for t, s in c if "[2, 'junsetsu', 3]" in str(t)}
        tree = str([[[1, 'taihi', [2, 'junsetsu', 3]], 'junsetsu', 4], 'siji', 5])
        self.assertEqual(direct[tree], max(direct.values()))
        self.assertEqual(sorted(direct.values(), reverse=True)[:3], [-11, -11, -12])

    def test_display(self):
        """the held display draws chapter 2: its one candidate, and a tree
        that is not on the screen before the chapter is given"""
        sess, stop, frames = N.display()
        self.assertIn('would suspend', str(stop))
        self.assertEqual(list(frames), [n for n, _ in N.STAGES])
        self.assertEqual(where(sess), 'tjbunmyaku##context_disp')
        r = disc.report(sess)           # after where(): it runs the machine
        self.assertEqual([len(m) for m in r['menus']], [1, 1, 0])
        self.assertEqual(tree_box(frames['dismissed']), 0)
        self.assertGreater(tree_box(frames['chapter']), 300)


def where(sess):
    return next(w.split(' ')[0] for w in disc.where(sess) if w.startswith('tjbunmyaku'))


def _box(rows, x0=100, y0=300, x1=900, y1=400):
    return [[(rows[y] >> (WIDTH - 1 - x)) & 1 for x in range(x0, x1)] for y in range(y0, y1)]


WIDTH = 1280


def tree_box(rows):
    """ink in the part of the inter-paragraph window the tree is drawn in"""
    return sum(map(sum, _box(rows)))


if __name__ == '__main__':
    unittest.main()
