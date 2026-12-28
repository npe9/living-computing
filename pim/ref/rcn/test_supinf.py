#!/usr/bin/env python3
"""The parallel SUP-INF solver (RCN-supinf, TM-882) on PDSS, against an
exact Fourier-Motzkin elimination (supinf.py, DERIVED), and its PIMOS run
as pinned in pins/supinf.json.  About a second (12 s more when PDSS has to
be built first).

    python3 ref/rcn/test_supinf.py --pin SNAP     run PIMOS and pin it

SNAP is ref/native/export_image.py's output from PROMPT.pkl.

Discriminating: tools/injections/supinf.json; OBSERVED sets are its
`expect` lists.  test_pin_is_current is left out there: it fails on any edit
of a source and so shows nothing.
"""
import json
import os
import random
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl1host                                                  # noqa: E402
import supinf as S                                              # noqa: E402

PIN = os.path.join(HERE, 'pins', 'supinf.json')
EX = S.examples()
GOALS = [(n, sw) for n in sorted(EX) for sw in ('off', 'on')]


def goal(n, sw):
    return 'supgo:supgo(%d,8,ex%d_%s,%s)' % (n, n, sw, sw)


def random_systems(n, seed=882):
    rnd, out = random.Random(seed), []
    for i in range(n):
        vs = 'wxyz'[:rnd.choice([2, 3, 3])] if i % 4 else 'wxyz'
        es = []
        for _ in range(rnd.choice([4, 5, 6]) if len(vs) < 4 else 5):
            t = ' + '.join('%d.0*%s' % (rnd.choice([1, 2, 3, -1, -2, -3]), v)
                           for v in rnd.sample(vs, min(len(vs), rnd.choice([1, 2, 2, 3]))))
            es.append('%s %s %d.0' % (t.replace('+ -', '- '),
                                      rnd.choice(['=<', '=<', '>=']),
                                      rnd.randint(-8, 8)))
        out.append((es, list(vs)))
    return out


def module(systems):
    """a module whose go(N,Sw) appends system N's result to the file out"""
    t = (':- module sitest.\n:- public go/2.\n'
         'go(N,Sw) :- true | ex(N,E,V), supinf:supinf(E,V,0,8,Sw,R,D),'
         ' out(N,R,D).\n'
         'out(N,R,D) :- wait(R) | file:create(S,"out",a), S=[putb("@"),'
         'putt(N),putb(" Result: "),puttq(R),nl,putb("Dic: "),puttq(D),nl].\n')
    for i, (es, vs) in enumerate(systems):
        t += 'ex(%d,E,V) :- true | E=[%s], V=[%s].\n' % (
            i, ', '.join(es), ','.join(vs))
    return t


class SupInf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run1 = kl1host.pdss(
            S.files('pdss'), ['stat(%s)' % goal(*g) for g in GOALS])

    def agree(self, text, exps, variables):
        result, got = S.bounds(text)
        ok, want = S.fourier_motzkin(exps, variables)
        self.assertEqual(result, 'success' if ok else 'fail', exps)
        # t(Left,Node,Right) is printed left to right: the names in order
        self.assertEqual(list(got), sorted(got))
        if not ok:
            return False
        for v in variables:
            for g, w in zip(got[v], want[v]):
                self.assertEqual(g is None, w is None, (exps, v, got, want))
                if g is not None:
                    self.assertAlmostEqual(g, float(w), delta=1e-3 * max(
                        1, abs(g)), msg=str((exps, v)))
        return True

    def test_example_21(self):
        """TM-882 p. 2's example and call: supgo(21,8,result_file,off)"""
        self.assertEqual(S.bounds(self.run1.files['ex21_off']), (
            'success', {'x': (-5.0, 6.0), 'y': (-8.0, 5.0), 'z': (None, None)}))

    def test_dictionary_layout(self):
        """p. 2's t(Left,[Var,Value,Upper,Lower,UpperForms,LowerForms],Right)"""
        t = ''.join(self.run1.files['ex2_off'].split())
        self.assertEqual(
            t, 'Result:successDic:t(nil,[x,2.5,2.5,2.5,'
            '[lin(4.0,[t(-1.0,y)]),lin(1.0,[t(1.0,y)])],'
            '[lin(4.0,[t(-1.0,y)]),lin(1.0,[t(1.0,y)])]],'
            't(nil,[y,1.5,1.5,1.5,'
            '[lin(4.0,[t(-1.0,x)]),lin(-1.0,[t(1.0,x)])],'
            '[lin(4.0,[t(-1.0,x)]),lin(-1.0,[t(1.0,x)])]],nil))/2')

    def test_examples_exact(self):
        for n, sw in GOALS:
            with self.subTest(example=n, sw=sw):
                self.agree(self.run1.files['ex%d_%s' % (n, sw)], *EX[n])

    def test_partial_results_shared(self):
        """RegSw on: the same answer from fewer reductions (example 1)"""
        got = [int(x) for x in re.findall(r'Total of (\d+) reductions',
                                          self.run1.window)]
        self.assertEqual(len(got), len(GOALS))
        cost = dict(zip(GOALS, got))
        self.assertLess(cost[1, 'on'], 0.9 * cost[1, 'off'])

    def test_random_systems(self):
        systems = random_systems(80)
        for sw in ('off', 'on'):
            r = kl1host.pdss(S.files('pdss') + [('sitest', module(systems))],
                             ['sitest:go(%d,%s)' % (i, sw)
                              for i in range(len(systems))],
                             args=('-h4000000',))
            out = r.files.get('out', '').split('@')[1:]
            self.assertEqual(len(out), len(systems), r.window[-500:])
            good = 0
            for t in out:
                i, t = t.split(None, 1)
                good += self.agree(t, *systems[int(i)])
            self.assertTrue(20 < good < 75, good)   # both verdicts met

    def test_pimos_pin(self):
        with open(PIN) as f:
            pin = json.load(f)
        self.assertEqual(sorted(pin['files']),
                         sorted('ex%d_%s' % g for g in GOALS))
        for n, sw in GOALS:
            with self.subTest(example=n, sw=sw):
                self.agree(pin['files']['ex%d_%s' % (n, sw)], *EX[n])

    def test_pin_is_current(self):
        with open(PIN) as f:
            self.assertEqual(json.load(f)['sources'], S.digest('pimos'),
                             'a source changed: run --pin again')


def pin(snap):
    r = kl1host.pimos(snap, S.files('pimos'), [goal(*g) for g in GOALS])
    print(r.window[r.window.find('*** KL1 LISTENER'):])
    os.makedirs(os.path.dirname(PIN), exist_ok=True)
    with open(PIN, 'w') as f:
        json.dump({'about': 'supgo/4 on PIMOS (ref/native, PROMPT.pkl): what '
                            'each goal wrote; test_supinf.py --pin',
                   'goals': [goal(*g) for g in GOALS],
                   'sources': S.digest('pimos'), 'files': r.files},
                  f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--pin']:
        pin(sys.argv[2])
    else:
        unittest.main()
