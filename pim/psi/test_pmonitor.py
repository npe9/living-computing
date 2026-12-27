#!/usr/bin/env python3
"""pmonitor, the KL1 Performance Monitor (psi/pmonitor.py): its ESP half
replayed against the packets of the two live runs (psi/app_tapes/
pmonitor_*.json, PIMOS on ref/native).  About 25 s; no checkpoint needed.

    python3 psi/test_pmonitor.py

THE ORACLES.  Doc/graph.ps, read from the archive at test time: the
manual's printed chart, a 1-bit raster.  And Sim below: the archive's
simulator (sim.kl1, count.kl1, scroll.kl1, color.kl1) and the trace of
primes.kl1 written again in Python from their text, OURS, which says what
every chart must show.
"""
import os
import re
import sys
import unittest
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pmonitor as P  # noqa: E402

TAPES = os.path.join(HERE, 'app_tapes')
KEYS = ['go/0->gen/3', 'gen/3->gen/3', 'gen/3->filter/3', 'gen/3->sift/3', 'filter/3->filter/3',
        'primes/2->gen/3', 'filter/3->sift/3']


# -- the program and the simulator, again -----------------------------------

def trace(n):
    """the goals of primes(n,_): each its place K in the chain of sifts (0:
    the parent's side), the variables it reads in order, those it binds
    and its children (primes.kl1 as trans.kl1 marks it)"""
    count = [0]

    def new():
        count[0] += 1
        return count[0]

    def goal(k, name, reads, binds):
        return dict(k=k, name=name, reads=reads, binds=binds, kids=[])
    limit, first, answer = new(), new(), new()
    go = goal(0, 'go/0', [], [limit])
    primes = goal(0, 'primes/2', [], [first, answer])
    go['kids'] = [primes]
    stream, at, gens = [], first, []
    for v in range(2, n + 1):
        cell, element = new(), new()
        gens.append(goal(0, 'gen/3', [at, limit], [cell, element]))
        stream.append((cell, element, v))
        at = element
    end = new()
    gens.append(goal(0, 'gen/3', [at, limit], [new(), end]))
    for a, b in zip(gens, gens[1:]):
        a['kids'] = [b]
    parent, k, side = primes, 0, [gens[0]]
    while stream:
        cell, prime, p = stream[0]
        sift = goal(k, 'sift/3', [cell], [new(), new()])
        parent['kids'] = side + [sift]
        filters, out = [], []
        for c, e, v in stream[1:]:
            f = goal(k, 'filter/3', [c, e, prime], [])
            if v % p:
                f['binds'] = [new()]
                out.append((f['binds'][0], e, v))
            filters.append(f)
        last = goal(k, 'filter/3', [end], [new()])
        filters.append(last)
        for a, b in zip(filters, filters[1:]):
            a['kids'] = [b]
        parent, k, side, stream, end = sift, k + 1, [filters[0]], out, last['binds'][0]
    parent['kids'] = side + [goal(k, 'sift/3', [end], [new(), new()])]
    return go


def steps(n, nodes):
    """sim.kl1 pim/8: each node takes one goal a step from its stack; ->
    each step's references `reader's binder->reader`"""
    def node(g):
        return 0 if g['k'] == 0 else (g['k'] - 1) % nodes
    stack = [[] for _ in range(nodes)]
    bound = [{} for _ in range(nodes)]
    waiting = [defaultdict(list) for _ in range(nodes)]
    goals, binds, out = [(trace(n), 0)], [], []
    while True:
        next_goals, next_binds, refs, busy = [], [], [], False
        for c in range(nodes):
            for g in goals:
                if node(g[0]) == c:
                    stack[c].insert(0, g)
            for v, name in binds:
                if v not in bound[c]:
                    bound[c][v] = name
                    stack[c][:0] = waiting[c].pop(v, [])
            if not stack[c]:
                continue
            busy = True
            g, i = stack[c].pop(0)
            while i < len(g['reads']) and g['reads'][i] in bound[c]:
                refs.append('%s->%s' % (bound[c][g['reads'][i]], g['name']))
                i += 1
            if i < len(g['reads']):
                waiting[c][g['reads'][i]].append((g, i))
            else:
                next_goals += [(x, 0) for x in g['kids']]
                next_binds += [(v, g['name']) for v in g['binds']]
        out.append(refs)
        goals, binds = next_goals, next_binds
        if not busy:
            return out


def chart(st, left=0, right=400, keys=KEYS):
    """scroll.kl1 (the bar's part LEFT..RIGHT of 400 in 20 columns), then
    color.kl1 (ten levels) -> (axis, legend, rows)"""
    low, high = left * len(st) // 400, right * len(st) // 400
    per = (high - low + 1) // 20
    rows = [[sum(r.count(k) for r in st[low + c * per:low + (c + 1) * per]) for c in range(20)] for k in keys]
    top = max(map(max, rows)) + 1
    return ([low + c * per for c in range(20)], [c * top // 10 for c in range(10)],
            [[v * 10 // top * top // 10 for v in r] for r in rows])


# -- what the runs sent and drew --------------------------------------------

def numbers(text):
    """string.kl1 join([n], ..): a number a character"""
    return [int(a, 16) if a else ord(b) for a, b in re.findall(r'<([0-9a-f]{4})>|(.)', text, re.S)]


def charts(psi):
    """the charts PIMOS sent: (rows' names, axis, legend, rows)"""
    out = []
    for i, (c, t) in enumerate(psi.sent):
        if c == 5:
            last = {k: v for k, v in psi.sent[:i] if v and k in (3, 4)}
            names = [v for k, v in psi.sent[:i] if k == 2 and '->' in v][-1]
            out.append((names.split(':'), numbers(last[3]), numbers(last[4]), [numbers(r) for r in t.split(':')]))
    return out


def figure():
    """Doc/graph.ps, rows of 0/1, 1 black"""
    import ifs_sweep as X
    s = X.archive(P.APP.archive)['pmonitor/Doc/graph.ps'].decode('latin-1')
    w, h = map(int, re.search(r'Title: (\d+) x (\d+)', s).groups())
    per = int(re.search(r'/bufstr (\d+)', s).group(1))
    data = bytes.fromhex(re.match(r'[0-9A-Fa-f\s]*', s[s.index('\nimage') + 6:]).group(0))
    return [[1 - (data[y * per + x // 8] >> (7 - x % 8) & 1) for x in range(w)] for y in range(h)]


def frame(psi):
    import windev
    f = windev.device(psi.m).frame
    return [[r >> (1279 - x) & 1 for x in range(1280)] for r in f.get_rect(None, 0, 0, 1280, 700)]


def box(dots, x0, y0):
    """a chart box at (X0, Y0), 30 x 30: its outline, and the dots inside
    by their place mod 4 (a set of one value each: a pattern 4 x 4), the
    row and the column next to the edge left out, where the axis, 2 dots
    wide, runs"""
    edge = [dots[y0 + i][x0 + j] for i in range(30) for j in range(30) if i in (0, 29) or j in (0, 29)]
    inside = defaultdict(set)
    for y in range(y0 + 2, y0 + 28):
        for x in range(x0 + 2, x0 + 28):
            inside[x % 4, y % 4].add(dots[y][x])
    return edge, frozenset(k for k, v in inside.items() if v == {1}), max(map(len, inside.values()))


def replay(drive):
    app = P.DRIVES[drive]
    res, psi, left, tape = app.replay(os.path.join(TAPES, 'pmonitor_%s.json' % drive))
    return app, res, psi, left, tape


def ended(t, app, res, psi, left, tape):
    t.assertEqual((res['left'], left, res['ended']), ([], [], None))
    t.assertEqual(res['screen'], tape['result']['screen'])
    t.assertEqual(tape['result']['not_typed'], [])
    t.assertEqual(app.screens_differ(psi), [])


class Manual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_ = replay('manual')
        cls.steps = steps(10, 1)

    def test_compiled_whole(self):
        ts, rep = P.APP.compile_esp()
        self.assertEqual((len(ts), rep), (18, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """every action given; after `[quit]` the Listener's next prompt"""
        ended(self, *self.run_)
        self.assertTrue(self.run_[2].pimos_window().endswith('[7] '))

    def test_method_menu(self):
        """pm.tex's table of eight"""
        t = [t for c, t in self.run_[2].sent if c == 2][0]
        self.assertEqual(t.split(':'), ['%s(%s,Time)' % (a, b) for a, b in (
            ('Red', 'Node'), ('Red', 'Goal'), ('Sus', 'Node'), ('Sus', 'Goal'), ('Ref', 'Node'), ('Ref', 'Goal'),
            ('Ref', 'N*N'), ('Ref', 'G*G'))])

    def test_charts(self):
        """the whole, then the half in the middle, on the right, on the
        left and the whole again, as the bar's buttons leave the box
        (scroll_bar.esp one_zoom/3, one_move/3); a clicked item goes first
        (selectpm.esp do/3)"""
        rows = [KEYS[2]] + KEYS[:2] + KEYS[3:]
        got = charts(self.run_[2])
        want = [chart(self.steps, l, r, rows) for l, r in ((0, 400), (100, 300), (200, 400), (100, 300), (0, 400))]
        self.assertEqual([g[1:] for g in got], want)


class Figure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_ = replay('figure')
        cls.fig = figure()

    def test_session_to_its_end(self):
        ended(self, *self.run_)

    def test_chart_is_the_simulators(self):
        """the chart PIMOS sent is the Python simulator's, 16 nodes"""
        (got,) = charts(self.run_[2])
        self.assertEqual(got, (KEYS,) + chart(steps(50, 16)))

    def test_chart_is_the_figure(self):
        """RUNS-MATCHES: each of the 140 boxes and the legend's ten has the
        figure's outline and the figure's pattern, dot for dot but for one
        shift of all patterns (the origin they are counted from)"""
        dots = frame(self.run_[2])
        places = [(221 + 30 * i, 145 + 30 * j, 446 + 30 * i, 227 + 30 * j) for i in range(20) for j in range(7)]
        places += [(841, 145 + 30 * j, 1066, 227 + 30 * j) for j in range(10)]
        shifts, seen = {(dx, dy) for dx in range(4) for dy in range(4)}, set()
        for fx, fy, x, y in places:
            f, g = box(self.fig, fx, fy), box(dots, x, y)
            self.assertEqual((f[0], f[2]), (g[0], g[2]), (fx, fy))
            self.assertEqual(f[2], 1)
            shifts = {s for s in shifts if {((a + s[0]) % 4, (b + s[1]) % 4) for a, b in f[1]} == g[1]}
            seen.add(f[1])
        self.assertEqual(len(shifts), 1)
        self.assertEqual(len(seen), 5)

    def test_figure_names_its_run(self):
        """no other primes(N,_) gives the figure's patterns: N up to 80 on
        1 to 16 nodes"""
        legend = [box(self.fig, 841, 145 + 30 * j)[1] for j in range(10)]
        want = [[legend.index(box(self.fig, 221 + 30 * i, 145 + 30 * j)[1]) // 2 for i in range(20)] for j in range(7)]
        found = []
        for nodes in (1, 2, 4, 8, 13, 14, 16):
            for n in range(20, 81):
                st = steps(n, nodes)
                if (len(st) + 1) // 20 != 10:
                    continue
                _axis, leg, rows = chart(st)
                if [[leg.index(v) // 2 for v in r] for r in rows] == want:
                    found.append((n, nodes, leg))
        self.assertEqual(found, [(50, k, [0, 3, 6, 9, 13, 16, 19, 23, 26, 29]) for k in (14, 16)])


if __name__ == '__main__':
    unittest.main(verbosity=2)
