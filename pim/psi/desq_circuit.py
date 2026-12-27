#!/usr/bin/env python3
"""The circuit of DESQ's held example (esp/example/dtl.exm), solved without
DESQ: OURS, the check of psi/desq.py's results.  A diode-transistor NAND
gate: RL = 6000 and RE = 2000 from Vcc = 5 V, a diode Zd1 (0.7 V) from the
input Inp (0 to 10 V), a double diode Zd2 (1.4 V) to the base, RB >= 0 from
the base to ground, a transistor.  Every equation and condition is
dtl.exm's own, written again as a linear system.

For one state of the three devices and one RB the circuit is linear in the
input voltage, so each condition holds on an interval of it; RB's range is
found by bisection.

    python3 psi/desq_circuit.py          # the 12 states: RB and the input
"""
import itertools

NAMES = ['v', 'vb', 'vc', 'iz1', 'iz2', 'ib', 'ic', 'a', 'c']
STATES = list(itertools.product(('on', 'off'), ('on', 'off'), ('sat', 'on', 'off')))
HUGE = 1e12


def solve(rows):
    """Gauss-Jordan on [(coefficients, right side)], None if singular"""
    m = [list(r) + [b] for r, b in rows]
    n = len(m)
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[p][c]) < 1e-18:
            return None
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c and m[r][c]:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return dict(zip(NAMES, (m[i][n] / m[i][i] for i in range(n))))


def currents(state, rb, vin):
    """the node voltages and currents: v the diodes' common node; a, c the
    transistor's in, ii (sat) or its emitter current, 0"""
    zd1, zd2, tr = state
    rows = []

    def eq(rhs, **k):
        rows.append(([k.get(n, 0.0) for n in NAMES], rhs))
    eq(5 / 2000, v=1 / 2000, iz1=1, iz2=1)                      # connect4, RE
    eq(0, vb=1 / rb, ib=1, iz2=-1)                              # connect5, RB
    eq(5, vc=1, ic=6000)                                        # connect6, RL
    if zd1 == 'on':
        eq(vin + 0.7, v=1)
    else:
        eq(-vin / 100000, v=-1 / 100000, iz1=1)
    if zd2 == 'on':
        eq(1.4, v=1, vb=-1)
    else:
        eq(0, v=-1 / 200000, vb=1 / 200000, iz2=1)
    if tr == 'sat':
        eq(0.7, vb=1, ib=-100)
        eq(0.5, vb=1, ib=-100, vc=-1)
        eq(0, ic=1, a=-0.99, c=1)
        eq(0, ib=1, c=-0.1, a=-0.01)
    elif tr == 'on':
        eq(0.7, vb=1, ib=-100)
        eq(0, a=1, ib=-100)
        eq(0, ic=1, a=-0.99)
        eq(0, c=1)
    else:
        eq(0.00001, ic=1)
        eq(0.00001, a=1, ib=-1)
        eq(0, vb=1, ib=-100, a=-100000)
        eq(0, c=1)
    return solve(rows)


def slacks(state, rb, vin):
    """each condition of the state as a quantity that must not be negative
    (dtl.exm's conditions, and its initial relations on the voltages)"""
    x = currents(state, rb, vin)
    if x is None:
        return None
    zd1, zd2, tr = state
    out = [x['iz1'] if zd1 == 'on' else 0.7 - (x['v'] - vin),
           x['iz2'] if zd2 == 'on' else 1.4 - (x['v'] - x['vb']),
           x['vb'], x['v'], 5 - x['v']]
    if tr == 'sat':
        out += [x['vb'] - 0.7, x['vb'] - x['vc'] - 0.5, x['a'], x['c']]
    elif tr == 'on':
        out += [x['vb'] - 0.7, 0.5 - (x['vb'] - x['vc']), x['a']]
    else:
        out += [0.7 - x['vb']]
    return out


def inputs(state, rb):
    """the interval of the input voltage for which the state holds with
    RB, or None"""
    s0, s1 = slacks(state, rb, 0.0), slacks(state, rb, 1.0)
    if s0 is None or s1 is None:
        return None
    lo, hi = 0.0, 10.0
    for a, b in zip(s0, s1):
        k = b - a
        if abs(k) < 1e-15:
            if a < -1e-13:
                return None
        elif k > 0:
            lo = max(lo, -a / k)
        else:
            hi = min(hi, -a / k)
    return (lo, hi) if lo <= hi + 1e-12 else None


def ranges(state):
    """((RB least, RB most), (input least, input most)), None when the state
    holds for no RB; RB most is None when it has no bound (to 10^12)"""
    grid = [10 ** (e / 40) for e in range(-120, 481)]
    good = [r for r in grid if inputs(state, r)]
    if not good:
        return None

    def edge(inside, outside):
        for _ in range(200):
            mid = (inside * outside) ** 0.5
            inside, outside = (mid, outside) if inputs(state, mid) else (inside, mid)
        return inside
    lo = 0.0 if good[0] == grid[0] else edge(good[0], grid[grid.index(good[0]) - 1])
    hi = None if good[-1] == grid[-1] else edge(good[-1], grid[grid.index(good[-1]) + 1])
    at = [inputs(state, r) for r in good + [r for r in (lo, hi) if r]]
    return (lo, hi), (min(a for a, _ in at), max(b for _, b in at))


if __name__ == '__main__':
    for st in STATES:
        r = ranges(st)
        print('%-16s %s' % (' '.join(st), 'no RB' if r is None else 'RB %.6E .. %s   input %.6E .. %.6E' % (
            r[0][0], 'no bound' if r[0][1] is None else '%.6E' % r[0][1], *r[1])))
