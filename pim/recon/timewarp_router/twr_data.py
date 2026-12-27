#!/usr/bin/env python3
"""twr_data.py (OURS): a routing problem for twr.kl1, and the check of its
answer.

    python3 twr_data.py --write     (re)write twr_small.kl1 and twr_data1.kl1

ICOT's industrial data (94jLOGS1 Table 3) are not held.  DATA1 there: 136
nets, 528 obstacles a layer, grid 106 x 262.  Ours keeps the two counts on a
124 x 124 grid (twr.kl1's coordinates are below 128), each net with a path
length limit ("a severe constraint concerning the path length", p. 7);
small: 24 nets, 40 obstacles a layer, 40 x 30, some terminals shut in, so
that some nets have no path (data1's have room round them on both layers).
Fixed seeds.

check(prob, result): the nets taken in order, for each one
 - the wires printed lie in free cells, on their layers, joined by vias and
   ending beside both terminals, and their cost is the printed one;
 - the cost is the least there is: a Dijkstra search over all cells and both
   layers, in Python, knowing nothing of tiles;
 - an unrouted net has no path within its limit.
So 'the routing order is kept and an optimal path is found for each net'
(TR-805 5, TR-830 5) is checked, not taken from the program."""
import heapq
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COST = (1, 1, 3)


def make(seed, gx, gy, nnets, nobs, slack, near, room=False):
    r = random.Random(seed)
    obs = []
    for layer in 'hv':
        lst = []
        while len(lst) < nobs:
            if layer == 'h':
                w, h = r.randint(1, 3), r.randint(1, 5)
            else:
                w, h = r.randint(1, 5), r.randint(1, 3)
            x, y = r.randint(0, gx - w), r.randint(0, gy - h)
            lst.append((x, x + w - 1, y, y + h - 1))
        obs.append(lst)
    taken = {'h': cells(obs[0]), 'v': cells(obs[1])}
    nets = []

    def spot(w, about=None):
        while True:
            lay = r.choice('hv')
            if about:
                x, y = about[0] + r.randint(-near, near), about[1] + r.randint(-near, near)
            else:
                x, y = r.randint(1, gx - w - 1), r.randint(1, gy - w - 1)
            if not (1 <= x < gx - w and 1 <= y < gy - w):
                continue
            sq = [(a, b) for a in range(x - 1, x + w + 1) for b in range(y - 1, y + w + 1)]
            if any(c in taken[lay] or room and c in taken['hv'[lay == 'h']] for c in sq):
                continue
            taken[lay].update((a, b) for a in range(x, x + w) for b in range(y, y + w))
            return lay, x, y
    for n in range(1, nnets + 1):
        w = 1
        s = spot(w)
        t = spot(w, s[1:])
        nets.append((n,) + s + t + (w, abs(s[1] - t[1]) + abs(s[2] - t[2]) + slack))
    return dict(grid=(gx, gy), cost=COST, nets=nets, h=obs[0], v=obs[1])


def cells(rects):
    return {(x, y) for a, b, c, d in rects for x in range(a, b + 1) for y in range(c, d + 1)}


PROBS = {
    'small': dict(seed=1994, gx=40, gy=30, nnets=24, nobs=40, slack=24, near=18),
    'data1': dict(seed=805, gx=124, gy=124, nnets=136, nobs=528, slack=40, near=20, room=True),
}


def prob(name):
    if name == 'fig2':
        return dict(grid=(12, 10), cost=COST, nets=[(1, 'h', 11, 9, 'h', 11, 2, 1, 1000)],
                    h=[(6, 11, 7, 8), (0, 4, 0, 4)], v=[(0, 4, 0, 4), (7, 11, 6, 7)])
    return make(**PROBS[name])


def kl1(name):
    p = prob(name)

    def vec(t):
        return '{%s}' % ','.join(map(str, t))

    def lst(f, rows, k=40):
        # in pieces: PIMOS's compiler compares terms, and a comparison
        # of lists stops at 512 cells (the unify stack, VPIM's bound)
        n = max(1, (len(rows) + k - 1) // k)
        out = '%s(X) :- true | %s.\n' % (f, ', '.join('%s%d(%s, %s)' % (
            f, i, 'X' if i == 0 else 'X%d' % i, '[]' if i == n - 1 else 'X%d' % (i + 1)) for i in range(n)))
        for i in range(n):
            out += '%s%d(X, T) :- true | X = [%s|T].\n' % (f, i, ',\n '.join(map(vec, rows[i * k:i * k + k])))
        return out
    return ('%% twr_%s.kl1: written by twr_data.py --write (OURS data); do not edit.\n'
            ':- module twr_%s.\n:- public prob/1.\n:- with_macro pimos.\n'
            'prob(P) :- true | P = {%s,%s,N,H,V}, n(N), h(H), v(V).\n' % (
                name, name, vec(p['grid']), vec(p['cost']))
            + lst('n', p['nets']) + lst('h', p['h']) + lst('v', p['v']))


def parse(text):
    """twr:show's lines: {net: (f, [(layer, tile, x1, x2, y1, y2)])}, stats"""
    res, st = {}, {}
    for line in text.splitlines():
        m = re.match(r'\{(\d+),unrouted\}', line)
        if m:
            res[int(m.group(1))] = None
        m = re.match(r'\{(\d+),(\d+),\[(.*)\]\}', line)
        if m:
            res[int(m.group(1))] = (int(m.group(2)), [
                (a,) + tuple(map(int, b.split(','))) for a, b in re.findall(r'([hv])\(([\d,]+)\)', m.group(3))])
        m = re.match(r'st\((\d+),\{([\d,]+)\}\)', line)
        if m:
            st[int(m.group(1))] = dict(zip(('search', 'anti', 'rolled', 'sent'), map(int, m.group(2).split(','))))
    return res, st


def check(p, res):
    """a list of what is wrong; the empty list when all is right"""
    bad = []
    gx, gy = p['grid']
    wh, wv, pen = p['cost']
    full = {'h': cells(p['h']), 'v': cells(p['v'])}
    for n, sl, sx, sy, tl, tx, ty, w, mx in p['nets']:
        full[sl] |= cells([(sx, sx + w - 1, sy, sy + w - 1)])
        full[tl] |= cells([(tx, tx + w - 1, ty, ty + w - 1)])
    for net in p['nets']:
        n, sl, sx, sy, tl, tx, ty, w, mx = net

        def free(lay, x, y):
            return 0 <= x <= gx - w and 0 <= y <= gy - w and not any(
                (a, b) in full[lay] for a in range(x, x + w) for b in range(y, y + w))
        best = dijkstra(net, free, p['cost'])
        if best is not None and best > mx:
            best = None
        got = res.get(n, 'missing')
        if got == 'missing' or (got is None) != (best is None):
            bad.append('net %d: %s, the least cost is %s' % (n, got, best))
            if not got or got == 'missing':
                continue
        if got is None:
            continue
        f, path = got
        if best is not None and f != best:
            bad.append('net %d: cost %d, the least is %d' % (n, f, best))
        why = walk(net, path, free, p['cost'], f)
        if why:
            bad.append('net %d: %s' % (n, why))
        for lay, _k, a, b, c, d in path:
            full[lay] |= cells([(a, b, c, d)])
    return bad


def beside(x, y, a, b, w):
    return (abs(x - a), abs(y - b)) in ((w, 0), (0, w))


def dijkstra(net, free, cost):
    n, sl, sx, sy, tl, tx, ty, w, mx = net
    wh, wv, pen = cost
    heap, seen = [], set()
    for x, y, c in ((sx - w, sy, w * wh), (sx + w, sy, w * wh), (sx, sy - w, w * wv), (sx, sy + w, w * wv)):
        if free(sl, x, y):
            heapq.heappush(heap, (c, sl, x, y))
    while heap:
        c, lay, x, y = heapq.heappop(heap)
        if lay == 'end':
            return c
        if (lay, x, y) in seen:
            continue
        seen.add((lay, x, y))
        if lay == tl and beside(x, y, tx, ty, w):
            heapq.heappush(heap, (c + abs(x - tx) * wh + abs(y - ty) * wv, 'end', 0, 0))
        steps = ((x - 1, y, wh), (x + 1, y, wh)) if lay == 'h' else ((x, y - 1, wv), (x, y + 1, wv))
        for a, b, d in steps:
            if free(lay, a, b):
                heapq.heappush(heap, (c + d, lay, a, b))
        o = 'v' if lay == 'h' else 'h'
        if free(o, x, y):
            heapq.heappush(heap, (c + pen, o, x, y))
    return None


def walk(net, path, free, cost, f):
    """the wires in order from the start: valid, and of cost f"""
    n, sl, sx, sy, tl, tx, ty, w, mx = net
    wh, wv, pen = cost
    if not path or path[0][0] != sl or path[-1][0] != tl:
        return 'the path does not begin and end on the terminals\' layers'
    for lay, _k, a, b, c, d in path:
        for x in range(a, b - w + 2):
            for y in range(c, d - w + 2):
                if not free(lay, x, y):
                    return 'wire %s over an obstacle or another wire' % ((lay, a, b, c, d),)
        if (d - c if lay == 'h' else b - a) != w - 1:
            return 'wire %s has not the net\'s width' % ((lay, a, b, c, d),)
    for p, q in zip(path, path[1:]):
        if p[0] == q[0]:
            return 'two wires on one layer in a row'
    # the least cost of a walk that keeps to these wires
    ok = [(lay, a, b - w + 1, c, d - w + 1) for lay, _k, a, b, c, d in path]
    got = dijkstra(net, lambda l, x, y: any(l == q[0] and q[1] <= x <= q[2] and q[3] <= y <= q[4]
                                            for q in ok), cost)
    if got != f:
        return 'the wires cost %s, not the %s printed' % (got, f)


if __name__ == '__main__':
    if sys.argv[1:] != ['--write']:
        sys.exit(__doc__)
    for name in PROBS:
        with open(os.path.join(HERE, 'twr_%s.kl1' % name), 'w') as fh:
            fh.write(kl1(name))
