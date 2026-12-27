#!/usr/bin/env python3
"""SAM (IFS No.27), RECONSTRUCTED (psi/sam_esp/*.esp, psi/sam.py,
psi/readme/sam.md), on kl0.

  Printed     every worked result printed in the reports held in git:
              TM-698 f2, f3 (f1, f4 with SAM_LONG=1, about 2 min), Fig. 4,
              Fig. 5; TR-463 p. 5 (RUNS-MATCHES)
  Theorems    TR-329 theorem 2, algorithms 1/2, 3, 5, 8; TR-194 theorem 3.1,
              lemma 4.9's cases, the GCD of known degree: checked by numbers
  Random      the ESP arithmetic against Python's
  Language    the interpreter, values, integrals (INFERENCE / OURS)
  Session     SAM from the system menu on SIMPOS, typed (psi/sam.py run)

Injections, OBSERVED: see tools/injections/sam.json (python3
tools/inject_run.py tools/injections/sam.json); each `expect' there is the
failed set seen.
"""
import itertools
import math
import os
import random
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import sam  # noqa: E402
import kl0 as K  # noqa: E402

LONG = os.environ.get('SAM_LONG') == '1'
LIMIT = 240                       # s; the session takes about 15 s
_M = []


def machine():
    if not _M:
        _M.append(sam.machine(3 * 10 ** 8))
    return _M[0]


def do(*cmds):
    return sam.commands(machine(), list(cmds))


def enc(x):
    """a Python value as sam_integer / sam_polynomial hold it"""
    if isinstance(x, int):
        if abs(x) < 10 ** 8:
            return x
        s, x, limbs = (1 if x > 0 else -1), abs(x), []
        while x:
            limbs.append(x % 10000)
            x //= 10000
        return K.Vec([K.Atom('big'), s, enc(limbs)])
    if isinstance(x, list):
        r = K.NIL
        for e in reversed(x):
            r = K.Cons(enc(e), r)
        return r
    if isinstance(x, tuple):
        return K.Vec([enc(e) for e in x])
    return K.Atom(x) if isinstance(x, str) else x


def dec(t):
    t = K.deref(t)
    if t is K.NIL:
        return []
    if isinstance(t, K.Cons):
        r = []
        while isinstance(t, K.Cons):
            r.append(dec(t.args[0]))
            t = K.deref(t.args[1])
        return r
    if isinstance(t, K.Vec):
        a = [dec(e) for e in t.args]
        if a and a[0] == 'big':
            return a[1] * sum(d * 10000 ** i for i, d in enumerate(a[2]))
        return tuple(a)
    return t.name if isinstance(t, K.Atom) else t


def call(cls, meth, *args):
    """the outputs ('_' arguments) of the first solution, or None"""
    m = machine()
    m.steps = 0
    out = [isinstance(a, str) and a == '_' for a in args]
    vs = [K.Var() if o else enc(a) for a, o in zip(args, out)]
    g = K.call_class_method(m, 'sam##' + cls, meth, vs)
    if not g:
        return None
    r = [dec(v) for v, o in zip(g[0], out) if o]
    return r[0] if len(r) == 1 else tuple(r)


def mul(a, b, p=0):
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            r[i + j] += x * y
    return [c % p for c in r] if p else r


def product(fs, p=0):
    r = [1]
    for f in fs:
        r = mul(r, f, p)
    return r


def poly(cs, v=100):
    return ('p', v, [(len(cs) - 1 - i, c) for i, c in enumerate(cs) if c])


def python(s):
    """an answer of SAM's as a Python expression"""
    return s.replace('^', '**')


class Package(unittest.TestCase):
    def test_compiles_whole(self):
        ts, rep = sam.compile_package()
        self.assertEqual(len(ts), 16)
        self.assertEqual((rep['dropped'], rep['failed'], rep['refused']), ([], {}, []))

    def test_every_class_is_labelled(self):
        for f in os.listdir(sam.SOURCES):
            if f.endswith('.esp'):
                self.assertIn('LABEL:', sam.text(f), f)


class Printed(unittest.TestCase):
    """RUNS-MATCHES against the reports' printed results"""

    def factors(self, name, *more):
        """the example's factors as {coefficients: exponent}"""
        ans = do(*(list(more) + [sam.example(name), 'factor(%s).' % name]))[-1]
        got = {}
        for f, e in re.findall(r'\[((?:[^\[\],])+), (\d+)\]', ans):
            got[f] = int(e)
        return got

    def same(self, got, want):
        """GOT (printed polynomials) is WANT ([(coefficients, exponent)]) by
        value at more points than the degree"""
        val = lambda s, x: eval(python(s), {'x': x})
        hor = lambda cs, x: sum(c * x ** (len(cs) - 1 - i) for i, c in enumerate(cs))
        pts = range(-40, 41)
        a = sorted(([val(f, x) for x in pts], e) for f, e in got.items())
        b = sorted(([hor(cs, x) for x in pts], e) for cs, e in want)
        self.assertEqual(a, b)

    def test_tm698_f2(self):
        self.same(self.factors('F2'), [
            ([123456789, 9876543, 5], 2), ([100000000001, -89, 234565431], 1), ([256, 5, 0, 798000], 1),
            ([3125, 0, -1, -125], 1), ([256, 0, 0, 1, -2000, -3125, -8625], 1)])

    def test_tm698_f3(self):
        # printed 2 (234x^5 + ...)(...)(...): 234x^5+98x^4-1234x+8 has the
        # content 2, which SAM takes out into the number: 4 (117x^5 + ...)
        self.same(self.factors('F3'), [
            ([4], 1), ([117, 49, 0, 0, -617, 4], 1), ([192837, 0, -1, 1287, 0, -1], 1), ([999, 765, -1, -1], 1)])

    @unittest.skipUnless(LONG, 'SAM_LONG=1: about 40 s')
    def test_tm698_f1(self):
        self.same(self.factors('F1'), [
            ([4096, 8192, -3008, -30848, 21056, 146496, -221360, 1232, 144464, -78488, 11993], 1),
            ([4096, 8192, 1600, -20608, 20032, 87360, -105904, 18544, 11888, -3416, 41], 1),
            ([8192, 12288, 66560, -22528, -138240, 572928, -90496, -356032, 113032, 23420, -8179], 1),
            ([8192, 20480, 58368, -161792, 198656, 199680, -414848, -4160, 171816, -48556, 469], 1)])

    @unittest.skipUnless(LONG, 'SAM_LONG=1: about 90 s')
    def test_tm698_f4(self):
        # f4's factors are not printed.  Its roots are a + 2b over the roots
        # a, b of f: eight irreducible factors of degree 8, one for each
        # choice of |e + 2d| in {1, 3} for the three square roots (DERIVED)
        got = self.factors('F4', sam.example('F'))
        self.assertEqual(len(got), 8)
        for ks in itertools.product((1, 3), repeat=3):
            r = sum(k * math.sqrt(q) for k, q in zip(ks, (2, 3, 5)))
            vals = sorted(abs(eval(python(f), {'x': r})) / r ** 8 for f in got)
            self.assertLess(vals[0], 1e-6)
            self.assertGreater(vals[1], 1e-6)

    def test_fig4_screen(self):
        # every run of text the photographed screen shows (TM-698 p. 8; the
        # window beside it covers the ends of the lines)
        g, h = do(sam.example('G'), 'G.', sam.example('H'), 'H.')
        self.assertTrue(g.startswith('((2)*y)*x^5+(((2)*u)*y^2+(-3))*x^4+(((-3)*u+(-2))*y+((-1)*u'))
        self.assertTrue(g.endswith('y^2+((-1)*u^2)*y+(3))*x^2+(((3)*u)*y+(u))*x+((u^2)*y)'))
        self.assertTrue(h.startswith('((z^2+((-2)*u)*z+(u^2))*y)*x^4+((((2)*u)*z^2+((-4)*u^2)*z+('))
        self.assertIn('2+((-2)*u)*z+(u^2))*y)*x^3+(((u^2)*z^2+((-2)*u^3)*z+(u^4))*', h)
        self.assertIn('((-4)*u^2)*z+((2)*u^3))*y^2)*x^2+(((u^2)*z^2+((-2)*u^3)*z+(', h)

    def test_fig5_degrees(self):
        # n of n(m): the first (unlucky) and the last evaluation, each row
        cmds = [sam.example(n) for n in ('G', 'H', 'at', 'test')]
        rows = [('G', 1, 0), ('H', 2, 1), ('G^2', 6, 5), ('H^2', 6, 5), ('G+H', 1, 0), ('G^2+H', 2, 1)]
        got = do(*(cmds + ['test(%s).' % f for f, _, _ in rows]))
        self.assertEqual(got, [x for _, a, b in rows for x in (str(a), str(b), ' yes')])

    def test_tr463_closure(self):
        # x^5 - y^5 = (x-y)(x-yw)(x-yw^2)(x-yw^3)(x-yw^4); x^5 - y^4 irreducible
        ans = do('factor_c(x^5-y^5).')[0]
        self.assertIn('[a1, w^4+w^3+w^2+w+(1)]', ans)
        fs = re.findall(r'\[(x\+[^\[\]]*), 1\]', ans)
        self.assertEqual(len(fs), 5)
        w = complex(math.cos(2 * math.pi / 5), math.sin(2 * math.pi / 5))
        roots = [-eval(python(f), {'x': 0, 'y': 1, 'a1': w}) for f in fs]
        for k in range(5):
            self.assertEqual(sum(abs(r - w ** k) < 1e-9 for r in roots), 1)
        self.assertEqual(do('factor_c(x^5-y^4).'), ['[[x^5+((-1)*y^4), 1]]'])


class Theorems(unittest.TestCase):
    def test_tr329_theorem2(self):
        # L(t), the discriminant of H(t, x): degree N(N - N/M), 0 a root of
        # multiplicity N(m - 1); lc(L) with N(N/M - 1) where the Remark of
        # p. 8 prints N(m - 1) (FINDING: equal in the first case only)
        for h, n, m, da, db in (('y^2-2,(x-y)^2-3*t^2', 2, 2, 8, 12),
                                ('y^3-2,(x-y)^2+t*(x-y)+t^2', 3, 2, -108, -3)):
            N = n * m
            M = m
            got = do('H := resultant(%s,y).' % h, 'L := discriminant(H,x).', 'degree(L,t).',
                     'coefficient(L,t,degree(L,t)).', 'coefficient(L,t,%d).' % (N * (m - 1) - 1),
                     'coefficient(L,t,%d) \\== 0.' % (N * (m - 1)))
            lc = db ** (N * (N - N // M) // (M * (M - 1))) * da ** (N * (N // M - 1) // (n * (n - 1)))
            self.assertEqual(got, [str(N * (N - N // M)), str(lc), '0', ' yes'])

    def test_tr329_primitive(self):
        # algorithm 1 (resultants) and 2, 3 (linear equations) agree, and 5
        # gives a and b in c = a + T b
        for a, b in (([1, 0, -2], [1, 0, -3]), ([1, 0, 0, -2], [1, 1, 1])):
            t, mp, (ra, da), (rb, db) = call('sam_algebraic', 'primitive', (9, poly(a, 9)), (8, poly(b, 8)), 7, '_', '_', '_', '_')
            self.assertEqual(call('sam_algebraic', 'trial', (9, poly(a, 9)), (8, poly(b, 8)), 7, '_', '_'), (t, mp))
            val = lambda p, x: sum(c * x ** e for e, c in p[2])
            ra0 = 2 ** 0.5 if len(a) == 3 else 2 ** (1 / 3)
            rb0 = 3 ** 0.5 if len(a) == 3 else complex(-0.5, 3 ** 0.5 / 2)
            c = ra0 + t * rb0
            self.assertAlmostEqual(abs(val(mp, c)), 0, places=6)
            self.assertAlmostEqual(abs(val(ra, c) / da - ra0), 0, places=6)
            self.assertAlmostEqual(abs(val(rb, c) / db - rb0), 0, places=6)

    def test_tr329_splitting(self):
        # algorithm 8: x^3 - 2 splits in degree 6, by c = a1 + r a2
        r, g = call('sam_algebraic', 'splitting', 100, 9, poly([1, 0, 0, -2]), '_', '_')
        self.assertEqual(g[2][0], (6, 1))
        w = complex(-0.5, 3 ** 0.5 / 2)
        c = 2 ** (1 / 3) * (1 + r * w)
        self.assertLess(abs(sum(k * c ** e for e, k in g[2])) / abs(c) ** 6, 1e-9)

    def test_tr194_degrees(self):
        # theorem 3.1: the Frobenius map's characteristic polynomial is the
        # product of x^(n_i) - 1.  Over GF(2) the factors of degree 1, 2, 2,
        # 4... : t(m) >= p
        fs = [[1, 0], [1, 1], [1, 1, 1], [1, 1, 0, 0, 1], [1, 0, 0, 1, 1], [1, 0, 1, 1], [1, 1, 1, 1, 1]]
        f = product(fs, 2)
        chi, ts = call('sam_galois', 'degrees', 2, f, '_', '_')
        self.assertEqual(chi, product([[1] + [0] * (len(h) - 2) + [1] for h in fs], 2))
        self.assertEqual(ts, [(1, 1 + 1 + 2 + 4 * 3), (3, 1)])
        self.assertEqual(sorted(call('sam_galois', 'factor', 2, f, '_', '_')[1]), sorted((h, 1) for h in fs))
        f = product([[1, 0, 1, 1], [1, 1, 0, 1], [1, 1, 0, 1, 1, 0, 1]], 2)      # m = 3: degrees 3, 3, 6
        c, hs = call('sam_galois', 'factor', 2, f, '_', '_')
        self.assertEqual(sorted(len(h) - 1 for h, _ in hs), [3, 3, 6])
        self.assertEqual(product([h for h, _ in hs], 2), f)
        # step 2 of p. 11 itself, corrected: with the formula as printed the
        # numbers are wrong (injection printed_distinct_degrees), though the
        # factorisation still comes out, as split/6 does not rest on them
        self.assertEqual(call('sam_galois', 'distinct_degrees', 2, f, 3, '_'), [(3, 2), (6, 1)])

    def test_tr365_lattice(self):
        R = random.Random(7)
        for _ in range(25):
            k = R.choice([1, 2, 12, 10 ** 5])
            a, b = R.randrange(1, 10 ** 9) * k, -R.randrange(1, 10 ** 9) * k
            self.assertEqual(call('sam_lattice', 'gcd', a, b, '_'), math.gcd(a, b))
        for fs in ([[1, 1, 3], [1, -2, 5]], [[2, 1], [3, -1, 1]], [[1, 0, -10, 0, 1]]):
            self.assertEqual(sorted(call('sam_lattice', 'factor', product(fs), '_')), sorted(fs))


class Random(unittest.TestCase):
    def test_integers(self):
        R = random.Random(1)
        num = lambda: R.choice([1, -1]) * R.choice([
            R.randrange(10 ** R.choice([1, 4, 8, 9, 20, 40])), 10 ** R.choice([4, 8, 12]), 10 ** 8 - 1])
        for i in range(400):
            a, b = num(), num() or 7
            if i % 4 == 0:
                b = a + R.choice([-1, 0, 1, 10 ** 4]) or 7
            q = abs(a) // abs(b) * (1 if a * b >= 0 else -1)
            I = lambda f, *x: call('sam_integer', f, *x)
            self.assertEqual(I('add', a, b, '_'), a + b)
            self.assertEqual(I('multiply', a, b, '_'), a * b)
            self.assertEqual(I('divide', a, b, '_', '_'), (q, a - q * b))
            self.assertEqual(I('modulo', a, abs(b), '_'), a % abs(b))
            self.assertEqual(I('gcd', a, b, '_'), math.gcd(a, b))
            for s in (-1, 0, 1):
                self.assertEqual(I('compare', a, b, s) is not None, s == (a > b) - (a < b))
            self.assertEqual(I('square_root', abs(a), '_'), math.isqrt(abs(a)))

    def test_galois(self):
        R = random.Random(2)
        for _ in range(60):
            p = R.choice([2, 3, 5, 13, 101, 32749])
            fs = [[1] + [R.randrange(p) for _ in range(R.randrange(1, 5))] for _ in range(R.randrange(1, 4))]
            f = product(fs + R.choice([[], fs[:1]]) + [[R.randrange(1, p)]], p)
            c, hs = call('sam_galois', 'factor', p, f, '_', '_')
            self.assertEqual(product([[c]] + [h for h, e in hs for _ in range(e)], p), f)
            if p <= 5:
                for h, _ in hs:
                    for d in range(1, (len(h) - 1) // 2 + 1):
                        for t in itertools.product(range(p), repeat=d):
                            self.assertNotEqual(call('sam_galois', 'divide', p, h, [1] + list(t), '_', '_')[1], [])

    def test_known_degree_gcd(self):
        R = random.Random(3)
        for _ in range(30):
            p = R.choice([5, 13, 101])
            a, b, c = ([1] + [R.randrange(p) for _ in range(R.randrange(1, 5))] for _ in range(3))
            g, h = mul(a, b, p), mul(a, c, p)
            d = call('sam_galois', 'gcd', p, g, h, '_')
            if len(d) < min(len(g), len(h)):
                self.assertEqual(call('sam_galois', 'gcd_with_degree', p, g, h, len(d) - 1, '_'), d)

    def test_polynomials(self):
        # in x, y, z through the language: values at integer points
        R = random.Random(4)

        def rnd():
            return '+'.join('(%d)*x^%d*y^%d*z^%d' % (R.randrange(-9, 10) or 1, R.randrange(3), R.randrange(3), R.randrange(2))
                            for _ in range(R.randrange(1, 4)))
        for _ in range(12):
            a, b, g = rnd(), rnd(), rnd()
            got = do('A := %s.' % a, 'B := %s.' % b, 'G := %s.' % g, 'A*B-G.', 'D := gcd(A*G,B*G).', 'D.',
                     'denominator(D/G).', 'denominator(A*G/D).', 'denominator(B*G/D).', 'A*G/D.', 'B*G/D.')
            for pt in ((2, 3, 5), (-4, 7, 1)):
                e = dict(zip('xyz', pt))
                v = lambda s: eval(python(s), dict(e))
                self.assertEqual(v(got[0]), v(a) * v(b) - v(g))
            self.assertRegex(got[2] + got[3] + got[4], r'^-?\d+$')
            self.assertEqual(do('gcd(%s,%s).' % (python(got[5]).replace('**', '^'), python(got[6]).replace('**', '^'))), ['1'])

    def test_gcd_false_candidate(self):
        # the first value tried for y is 31 here, where x+y is x+31: the
        # candidate read back must be refused by trial division (TM-418 p. 1)
        self.assertEqual(do('gcd(x+y,x+31).'), ['1'])

    def test_resultant(self):
        # by the roots: the first polynomial a product of linear factors, the
        # variable eliminated not the main one
        R = random.Random(5)
        for _ in range(8):
            rs = [R.randrange(-5, 6) for _ in range(3)]
            b = [R.randrange(1, 5)] + [R.randrange(-5, 6) for _ in range(2)]
            got = do('resultant(%s,%d*y^2+(%d)*x*y+(%d),y).' % ('*'.join('(y-(%d)*x)' % r for r in rs), *b))[0]
            for x in (2, -3):
                want = math.prod(b[0] * (r * x) ** 2 + b[1] * x * (r * x) + b[2] for r in rs)
                self.assertEqual(eval(python(got), {'x': x}), want)
        # two odd degrees: Res(f, g) = - Res(g, f)
        self.assertEqual(do('resultant((y-x)*(y-2)*(y+1),y-5,y).', 'resultant(y-5,(y-x)*(y-2)*(y+1),y).'),
                         ['(18)*x+(-90)', '(-18)*x+(90)'])


class Language(unittest.TestCase):
    def test_programs(self):
        self.assertEqual(do('fact(0,1) :- true.', 'fact(N,F) :- N > 0, G := fact(N-1), F := N*G.', 'fact(20).', 'fact(5,X).', 'X.'),
                         ['2432902008176640000', 'X = 120', ' yes', '120'])

    def test_control(self):
        self.assertEqual(do('m(X,[X|_]) :- true.', 'm(X,[_|L]) :- m(X,L).', 'm(A,[1,2,3]), A > 1.',
                            't(X) :- m(Z,[1,2,3]), Z > 1, !, X > 2.', 't(3).',
                            'c(X) :- m(X,[1,2]), !, fail.', 'c(X) :- true.', 'c(1).', 'not c(1).',
                            '(1 = 2 ; 3 = 3).', 'p(X) :- (X > 0 -> write("pos") ; write("neg")).', 'p(-3).'),
                         ['A = 2', ' yes', ' yes', ' no', ' yes', ' yes', 'neg', ' yes'])

    def test_messages(self):
        self.assertEqual(do('(x.', 'nothing(1).', 'Q.', 'halt.', '1.'),
                         ['?? syntax error', '?? cannot compute: nothing', ' no', '?? a variable without a value', ' no'])

    def test_data(self):
        self.assertEqual(do('(3*x+5) mod 7 * 4.', '1/(3 mod 7).', '1/(1+sqrt(2)).', 'sqrt(12).', 'S := sqrt(2)*sqrt(3).', 'S-sqrt(6).',
                            'factor(x^4-10*x^2+1,[sqrt(2)]).', 'M := [[1,2],[3,x]].', 'determinant(M).', 'M*inverse(M).',
                            'inverse([[1,2],[2,4]]).', 'A := put(array(3),1,x^2).', 'element(A,1).', 'factor(360*x).'),
                         ['((5)*x+(6)) mod 7', '5 mod 7', 'sqrt(2)+(-1)', '(2)*sqrt(3)', '0',
                          '[[x^2+((2)*sqrt(2))*x+(-1), 1], [x^2+((-2)*sqrt(2))*x+(-1), 1]]',
                          'x+(-6)', '[[1, 0], [0, 1]]', '?? cannot compute: inverse', ' no', 'x^2', '[[360, 1], [x, 1]]'])

    def test_integrals(self):
        # the derivative of the integral is the integrand
        fs = ['x^2+1/x', '1/(x^2-1)', '(3*x^2+1)/(x^3+x)^2', '(x^5+2)/((x-1)^3*(x+2)^2)', 'a*x+b/x', 'log(x)', 'x*exp(x)',
              '1/(x*log(x))', '1/(1+exp(x))', 'log(x)^2', 'x*exp(x^2)', 'log(x)/x', 'exp(x)/(exp(x)+1)^2']
        for f in fs:
            self.assertEqual(do('diff(integral(%s,x),x) == %s.' % (f, f)), [' yes'], f)
        self.assertEqual(do('integral(1/(x^2+1),x).'), ['rootsum((4)*alpha^2+(1), alpha*log(x+((2)*alpha)))'])
        self.assertEqual(do('integral(exp(x^2),x).'), ['?? cannot compute: integral', ' no'])


class Session(unittest.TestCase):
    def test_on_simpos(self):
        try:
            p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'sam.py'), 'run'],
                               capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            self.fail('timeout after %d s' % LIMIT)
        self.assertEqual(p.returncode, 0, p.stderr[-500:])
        stop, _, text = p.stdout.partition('\n')
        self.assertIn('has ended', stop)
        self.assertTrue(text.startswith('SAM (reconstructed)\nSAM> load("tm698.sam").\n yes\nSAM> G.\n((2)*y)*x^5+'))
        self.assertIn('SAM> test(G+H).\n1\n0\n yes\n', text)
        self.assertIn('SAM> factor(G).\n[[x+(-1), 1], [x+((u)*y), 1], [x+(1), 1], [((2)*y)*x^2+(-3)*x+((-1)*u), 1]]\n', text)
        self.assertIn('\n[1, x^4+(-10)*x^2+(1), (1/2)*x^3+(-9/2)*x, (-1/2)*x^3+(11/2)*x]\n', text)
        self.assertTrue(text.rstrip().endswith('SAM> halt.'))


if __name__ == '__main__':
    unittest.main()
