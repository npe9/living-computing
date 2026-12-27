#!/usr/bin/env python3
"""The answers of the rebuilt FGCS'92 benchmarks, computed another way
(OURS): pentomino.kl1's counts by a bit-mask search, bp.kl1's least costs
by Dijkstra's algorithm on the same random edge costs.

    python3 -I ref/native/fgcs92/fgcs92_oracle.py [--long]

Prints each value and exits non-zero if one differs from WANT, the values
ref/pimm/ifs_rows_uncovered.py compares the runs with.  --long adds the
10 x 6 box (about a minute).
"""
import heapq
import sys

WANT = {'8x5': 3106, '10x6': 9356, (2, 2, 3): (36, 4827, 293), (8, 8, 20): (25600, 98776845, 6997),
        (15, 15, 20): (90000, 795015713, 16849)}

FOUR = ['XXXX', 'XX XX', 'XXX .X.', 'XX. .XX', 'XXX X..']
FIVE = ['.XX XX. .X.', 'XXXXX', 'X. X. X. XX', '.X .X XX X.', 'XX XX X.', 'XXX .X. .X.', 'X.X XXX', 'X.. X.. XXX',
        'X.. XX. .XX', '.X. XXX .X.', '.X XX .X .X', 'XX. .X. .XX']


def ways(shape):
    cells = [(i, j) for i, row in enumerate(shape.split()) for j, c in enumerate(row) if c == 'X']
    out = set()
    for _flip in range(2):
        for _turn in range(4):
            cells = sorted((y, -x) for x, y in cells)
            out.add(tuple((x - cells[0][0], y - cells[0][1]) for x, y in cells))
        cells = [(x, -y) for x, y in cells]
    return out


def packings(rows, width, shapes, each):
    """the ways to fill the box, a piece always put on the first empty square"""
    size = rows * width
    table = []                          # square -> piece -> masks
    for p in range(size):
        x, y = divmod(p, width)
        table.append([[sum(1 << ((x + a) * width + y + b) for a, b in w) for w in ways(s)
                       if all(0 <= x + a < rows and 0 <= y + b < width for a, b in w)] for s in shapes])
    left = [each] * len(shapes)

    def fill(board):
        if board == (1 << size) - 1:
            return 1
        n, first = 0, (~board & (board + 1)).bit_length() - 1
        for k, masks in enumerate(table[first]):
            if left[k]:
                left[k] -= 1
                n += sum(fill(board | m) for m in masks if not m & board)
                left[k] += 1
        return n
    return fill(0)


def least_costs(ux, uy, u, start=1, a=13, b=13, c=13, most=100):
    """(vertices reached, the sum of their least costs, the greatest);
    the costs are bp.kl1 edge/11's"""
    w, h = ux * u, uy * u

    def cost(v, direction):
        r = (a * v + b * direction + c) & 65535
        for _ in range(2):
            r = (r * 1309 + 13849) & 65535
        return r % most
    dist, heap, done = {start: 0}, [(0, start)], set()
    while heap:
        d, v = heapq.heappop(heap)
        if v in done:
            continue
        done.add(v)
        x, y = (v - 1) % w, (v - 1) // w
        for there, to, k in ((y > 0, v - w, 0), (x > 0, v - 1, 1), (x < w - 1, v + 1, 2), (y < h - 1, v + w, 3)):
            if there and d + cost(v, k) < dist.get(to, 1 << 60):
                dist[to] = d + cost(v, k)
                heapq.heappush(heap, (dist[to], to))
    return len(dist), sum(dist.values()), max(dist.values())


def main(argv):
    got = {'8x5': packings(8, 5, FOUR, 2)}
    if '--long' in argv:
        got['10x6'] = packings(10, 6, FIVE, 1)
    for k in WANT:
        if isinstance(k, tuple):
            got[k] = least_costs(*k)
    bad = [k for k in got if got[k] != WANT[k]]
    for k, v in got.items():
        print('%-12s %s%s' % (k, v, '' if k not in bad else '   not ' + str(WANT[k])))
    print('fgcs92_oracle: %s' % ('FAIL' if bad else 'PASS (%d values)' % len(got)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
