"""ASTRON (RCN-astron), rebuilt from TM-587: psi/astron.py, psi/astron/*.esp,
psi/readme/astron.md.

Oracles.  PRINTED: Fig. 9 (p39), Fig. 10 (p40) and Fig. 11 (p42), the
nodes with their numbers, facts and (Fig. 10) in/out, and the
justifications with theirs; p33's labels for justify_choose.  The figures
draw no node10 and no Just5 in Fig. 11 (they are what modus tollens gives,
not(data(a)) from not(data(b)) and implies(data(a),data(b))).  DERIVED:
the labels of random networks against LABELS, a brute-force reading of
p6 (5) (every subset of the assumptions closed under the justifications).

Injections, OBSERVED 2026-12-27: 12 of 12 caught, the failed tests of each
in tools/injections/astron.json.
"""
import os
import random
import sys
import unittest
from itertools import combinations

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'asm'),
                os.path.join(HERE, '..', 'ref', 'pimm')]

import astron as A  # noqa: E402

_ALONE = []


def alone():
    if not _ALONE:
        _ALONE.append(A.Alone())
    return _ALONE[0]


def ran(name):
    a = alone()
    a.start()
    assert a.consult(name) is not None
    return a


def names(cell):
    return [x for x in cell.strip('{}').split(',') if x]


def table(a, what):
    return {r[0]: r[1:] for r in a.listing(what)}


def justs(a):
    """{just: (set of antecedents, consequent)}"""
    return {k: (set(names(v[0])), v[2]) for k, v in table(a, 'justifications').items()}


# Fig. 10 (p40): number: (fact, in/out)
FIG10 = {1: ('contradiction', 'out'), 2: ('day(today,weekday)', 'in'), 3: ('see(fin,movie)', 'in'),
         4: ('not(wicked,tom)', 'in'), 5: ('temporary(not(close,school))', 'out'),
         6: ('not(close,school)', 'out'), 7: ('go_slow(fin,school)', 'out'),
         8: ('wicked(fin)', 'out'), 9: ('familiar(tom,fin)', 'in'), 10: ('not(wicked,fin)', 'in')}
# its <Just n>; Just5, whose label is not drawn, is the join of 4 and 9
JUST10 = {1: ('ass1', 5), 2: ((2, 5), 6), 3: ((6, 3), 7), 4: ((7,), 8), 5: ((4, 9), 10),
          6: ((10, 8), 1)}
# Fig. 11 (p42); the printed `dataa(c)` read as data(c)
FIG11 = {2: 'data(a)', 3: 'implies(data(a),data(b))', 4: 'data(b)', 5: 'or(data(c),data(d))',
         6: 'and(implies(data(c),not(data(b))),implies(data(d),not(data(b))))',
         7: 'implies(data(c),not(data(b)))', 8: 'implies(data(d),not(data(b)))',
         9: 'not(data(b))', 11: 'iff(data(d),data(e))', 12: 'not(data(e))',
         13: 'implies(data(d),data(e))', 14: 'implies(data(e),data(d))', 15: 'not(data(d))',
         16: 'data(c)'}
JUST11 = {1: ('ass1', 2), 2: ((2, 3), 4), 3: ((5, 7, 8), 9), 4: ((4, 9), 1), 6: ((11,), 13),
          7: ((11,), 14), 8: ((12, 13), 15), 10: ((5, 15), 16)}


def figure(js):
    return {'just%d' % k: ({a} if isinstance(a, str) else {'node%d' % i for i in a}, 'node%d' % n)
            for k, (a, n) in js.items()}


class Figures(unittest.TestCase):
    def test_compiles_whole(self):
        a = alone()
        self.assertEqual((a.failed, a.refusals), ({}, []))

    def test_fig9_tweety(self):
        a = ran('atre_test1')
        got = {v[0]: v[1] for v in table(a, 'nodes').values()}
        self.assertEqual(got, {
            'contradiction': 'out', 'bird(name(tweety))': 'in', 'penguin(name(tweety))': 'in',
            'temporary(fly(name(tweety)))': 'out', 'fly(name(tweety))': 'out',
            'not(fly(name(tweety)))': 'in'})

    def test_fig9_before_the_penguin(self):
        """A.1's story (p39): it was thought to fly until it was a penguin"""
        a = alone()
        a.text('bird_only', A.example('atre_test1').split('assertion(penguin')[0])
        got = {v[0]: v[1] for v in table(a, 'nodes').values()}
        self.assertEqual(got['fly(name(tweety))'], 'in')

    def test_fig10_finn(self):
        a = ran('atre_test2')
        nodes = table(a, 'nodes')
        self.assertEqual({int(k[4:]): (v[0], v[1]) for k, v in nodes.items()}, FIG10)
        self.assertEqual(justs(a), figure(JUST10))
        self.assertEqual(table(a, 'environments')['env2'][:1], ['{ass1}'])

    def test_fig11_logic(self):
        a = ran('atre_test3')
        nodes = {int(k[4:]): v[0] for k, v in table(a, 'nodes').items()}
        self.assertEqual({k: nodes.get(k) for k in FIG11}, FIG11)
        self.assertEqual(sorted(nodes), list(range(1, 17)))
        got = justs(a)
        self.assertEqual({k: got.get(k) for k in figure(JUST11)}, figure(JUST11))
        self.assertEqual(len(got), 10)
        self.assertEqual(nodes[10], 'not(data(a))')       # not drawn: DERIVED

    def test_justify_choose_labels(self):
        """p33: ci {{A,Ci}}, or(c1..cn) {{A}}; choose p32"""
        a = ran('atre_test4')
        by = {v[0]: v for v in table(a, 'nodes').values()}
        env = {k: v[0] for k, v in table(a, 'environments').items()}

        def label(f):
            return {env[e] for e in names(by[f][2])}
        self.assertEqual(label('at(fin,home)'), {'{ass1,ass4}'})
        self.assertEqual(label('or(at(fin,home),at(fin,office),at(fin,school))'), {'{ass1}'})
        self.assertEqual(label('wet'), {'{ass2}', '{ass3}'})
        self.assertEqual(label('at(fin,office)'), set())

    def test_constraints(self):
        """p21 (A'), (B') with a = 2, b = 3, c dropped: the value computed"""
        a = ran('atre_test5')
        facts = {v[0] for v in table(a, 'nodes').values()}
        self.assertIn('equal(y,%d)' % (2 * 3 * 3 + 3 * 5 + 1), facts)
        self.assertIn('more_than(w,15)', facts)

    def test_inequality_switch(self):
        """p22 (iv): less_than(x,5) meets the condition less_than(x,10)
        only with the planned matching on"""
        text = 'r: if [less_than(x,10)] then justify(small).\nassertion(less_than(x,5)).\nrun.\n'
        import kl0 as K
        a = alone()
        for switch, want in (('off', False), ('on', True)):
            a.call('inference', 'inequality', K.Atom(switch))
            a.text('ineq', text)
            self.assertEqual('small' in {v[0] for v in table(a, 'nodes').values()}, want)
        a.call('inference', 'inequality', K.Atom('off'))

    def test_variable_condition_skipped(self):
        """premise_search2 (p29): no copy of [not(X),X] is keyed by X, so
        X arriving after not(X) does not fire it"""
        a = alone()
        rule = 'r: if [not(X),X] then contradiction.\n'
        a.text('late', rule + 'assertion(not(p)).\nrun.\nassertion(p).\nrun.\n')
        self.assertEqual(table(a, 'justifications'), {})
        a.text('early', rule + 'assertion(p).\nrun.\nassertion(not(p)).\nrun.\n')
        self.assertEqual(len(table(a, 'justifications')), 1)


def brute(n, js, bad):
    """{datum: set of minimal consistent assumption sets it holds in}:
    p6 (5) read directly.  JS [(antecedents, consequent)], BAD [data]"""
    def closed(s):
        s = set(s)
        while True:
            new = {c for a, c in js if set(a) <= s} - s
            if not new:
                return s
            s |= new
    worlds = []
    for k in range(n + 1):
        for c in combinations(range(n), k):
            w = closed('a%d' % i for i in c)
            if not any(set(b) <= w for b in bad):
                worlds.append((frozenset(c), w))
    out = {}
    for d in {x for a, c in js for x in list(a) + [c]} | {'a%d' % i for i in range(n)}:
        envs = [c for c, w in worlds if d in w]
        out[d] = {c for c in envs if not any(e < c for e in envs)}
    return out


class Labels(unittest.TestCase):
    def test_random_networks(self):
        a, rnd = alone(), random.Random(587)
        checked = nonempty = several = 0
        for t in range(12):
            n = 5
            data = ['a%d' % i for i in range(n)] + ['d%d' % i for i in range(7)]
            js = [(rnd.sample(data, rnd.choice((1, 2, 2, 3))), rnd.choice(data[n:]))
                  for _ in range(14)]
            js = [(x, c) for x, c in js if c not in x]
            bad = [rnd.sample(data, 2) for _ in range(2)]
            lines = ['assume(%s).' % d for d in data[:n]]
            rest = (['justify(%s,[%s]).' % (c, ','.join(x)) for x, c in js]
                    + ['nogood([%s]).' % ','.join(b) for b in bad])
            rnd.shuffle(rest)
            a.text('random', '\n'.join(lines + rest) + '\n')
            env = {k: frozenset(int(x[3:]) - 1 for x in names(v[0]))
                   for k, v in table(a, 'environments').items()}
            want = brute(n, js, bad)
            for v in table(a, 'nodes').values():
                if v[0] == 'contradiction' or v[0] not in want:
                    continue
                got = {env[e] for e in names(v[2])}
                self.assertEqual(got, want[v[0]], (t, v[0]))
                self.assertEqual(v[1], 'in' if got else 'out')
                checked += 1
                nonempty += bool(got)
                several += len(got) > 1
        self.assertGreater(min(checked - nonempty, several), 5, 'the networks say too little')

    def test_solver(self):
        """solver.esp (INFERENCE): test1's {a,c} nogood, so the maximal
        consistent environments are {a,b} and {b,c} (Fig. 4, p15)"""
        import kl0 as K
        a = ran('test1')
        r = a.call('solver', 'interpretations', K.Var())
        out, t = [], K.deref(r[-1])
        while isinstance(t, K.Cons):
            out.append(K.deref(a.m.get_slot(K.deref(t.args[0]), 'name')).name)
            t = K.deref(t.args[1])
        env = {k: v[0] for k, v in table(a, 'environments').items()}
        self.assertEqual({env[e] for e in out}, {'{ass1,ass2}', '{ass2,ass3}'})


class Route(unittest.TestCase):
    """§8.2 and §8.3 typed on the screen"""
    def test_route(self):
        sess, stop, frames = A.run('9_direct')
        self.assertTrue(str(stop).startswith('would suspend'), str(stop))
        import simpos_tools as ST
        lib = ST.librarian_history(sess.m)
        for n in ('   node', '   inference', '   interface_atre'):
            self.assertIn(n, lib)
        lines = A.window_lines(sess.m)
        self.assertIn('node6  not(close,school)  out  {}  {just2}', lines)
        self.assertIn('assertion7  node9  familiar(tom,fin)  in', lines)
        self.assertIn('just6  {node10,node8}  ->  node1  rule1', lines)
        # rule5 on a fact typed in the debugger
        self.assertEqual(lines[-1], 'assertion10  node12  not(wicked,becky)  in')

    def test_pmac(self):
        """§8.3 (3) p36: the window made a pmacs one, listed into"""
        sess, _stop, _frames = A.run()
        lines = A.window_lines(sess.m)
        self.assertEqual(lines[0], 'assertion1  node2  data(a)  out')
        self.assertEqual(len(lines), 15)


if __name__ == '__main__':
    unittest.main()
