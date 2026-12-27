#!/usr/bin/env python3
"""Tests of psi/qute.py (Qute version 1.0, REC-A4) against TR-106.

Every expected value below that has a page number is what TR-106 PRINTS
(printed page numbers); spacing is the report's typesetting and is not
compared.  Where the print cannot be what its own program shows, the
difference is asserted, not hidden: see "print" below.

Discriminating: tools/injections/qute.json, run by
    python3 tools/inject_run.py tools/injections/qute.json
OBSERVED 2026-12-27: 12 of 12 caught; each fault's failed tests are its
`expect` list there.
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qute                                                     # noqa: E402

def q(name):
    return os.path.join(HERE, 'qute', name + '.q')


def squeeze(s):
    return [''.join(x.split()) for x in s.splitlines() if x.strip()]


def session(text, files=(), limit=200000):
    return qute.transcript(text, limit, [q(f) for f in files])


def answers(text, files=(), limit=200000):
    """What the system says: the transcript without the typed lines."""
    return [x for x in session(text, files, limit).splitlines()[1:]
            if not x.startswith('> ')]


P24 = """Qute version 1.0
> app(X, Y) <-
>         if #X = * then #Y
>         else X = [X1.X2];
>              [X1.app(X2, Y)].
function <app> is defined
> trace(app).
FUNCTION <app> HAS TRACER
succ: app
> app([1, 2], [3]).
0> app [1, 2], [3]
1> app [2], [3]
2> app *, [3]
2< app *, [3] = [3]
1< app [2], [3] = [2, 3]
0< app [1, 2], [3] = [1, 2, 3]
succ: [1, 2, 3]
> """

CONS = 'cons(x, y) <- [x.y].\n'
CASES = [
    ('p7 [X,Y]=[1,2]', '[X, Y] = [1, 2].', 'succ: [1, 2]'),
    ('p7 X,2,Z = 1,Y', '(X, 2, Z) = (1, Y).', 'succ: 1, 2, Z'),
    ('p7 bound names', '(lambda x. foo x) = lambda y. foo y.', 'fail:'),
    ('p7 free names', '(lambda x. foo #X) = lambda x. foo #Y.',
     'succ: lambda x . foo #Y'),   # "#X or #Y"
    ('p7 free and not', '(lambda x. foo #X) = lambda x. foo [1].',
     'fail:'),
    ('p11 X=1, foo X', 'X = 1, [X].', 'succ: 1, [1]'),
    ('p11 the if part\'s Y is another',
     'X = [Y], Y = 1, if #X = [Y] then Y else 0.', 'succ: [1], 1, 1'),
    ('p11 same function', '(lambda x. lambda y. #x) 1 = '
     '(lambda x. lambda y. #x) 1.', 'succ: lambda y . 1'),
    ('p12 sequential-and', 'Z = [X.Y]; X = 1; Y = 2; Z.', 'succ: [1.2]'),
    ('p12 application', '(lambda x, y. [x.y]) (1, 2).', 'succ: [1.2]'),
    ('p13 if succeeds', 'if [1, 2] = [X.Y] then (X, Y) else fail.',
     'succ: 1, [2]'),
    ('p13 #Z suspends', 'if #Z = [X.Y] then 1 else 2.', 'suspend:'),
    ('p13 #X=#Y suspends', 'if #X = #Y then 1 else 2.', 'suspend:'),
    ('p14 Z later', '(if #Z = [X.Y] then (X, Y) else fail), Z = [1, 2].',
     'succ: (1, [2]), [1, 2]'),
    ('p14 [A,A]', 'Z = [A, A], if #Z = [X, X] then [X] else 0.',
     'succ: [A, A], [A]'),
    ('p14 [A,B]', 'Z = [A, B], if #Z = [X, X] then 1 else 0.',
     'suspend:'),
    ('p14 not: fails', '~(1 = 2).', 'succ: ()'),
    ('p14 not: succeeds', '~(1 = 1).', 'fail:'),
    ('p14 not: suspends', '~(X = 1).', 'suspend:'),
    ('p14 not: decided later', '~(X = 1), X = 2.', 'succ: (), 2'),
    ('p14 not: refuted later', '~(X = 1), X = 1.', 'fail:'),
    ('p15 () and "()"', '() = "()".', 'succ: ()'),
    ('p15 [] and "[]"', '[] = "[]".', 'succ: *'),
    ('p16 cons=x', 'cons = x.', 'succ: cons'),
    ('p16 cons=[x.y]', 'cons = [x.y].', 'fail:'),
    ('p16 cons=cons', 'cons = cons.', 'succ: cons'),
    ('p16 cons=add', 'cons = add.', 'fail:'),
    ('p16 f=cons', 'f = cons, f(1, 2).', 'succ: cons, [1.2]'),
    ('p16 Car suspends', 'Car [1, 2].', 'suspend:'),
    ('p17 Car later', 'Car [1, 2], Car = lambda [x.y]. x.',
     'succ: 1, lambda [x . y] . x'),
    ('p3 fail', 'fail.', 'fail:'),
    ('p3 <a> is a scope', 'X = 1, <X = 2>.', 'succ: 1, 2'),
    ('p24 arithmetic', '[7 + 2 @ 3, 7 - 2, 7 / 2, mod(7, 2), -3].',
     'succ: [13, 5, 3, 1, -3]'),
    ('p47 minus goes right', '7 - 2 - 1.', 'succ: 6'),
    ('p25 gt', 'gt(2, 1).', 'succ: ()'),
    ('p25 gt fails', 'gt(1, 1).', 'fail:'),
    ('p25 ge', 'ge(1, 1).', 'succ: ()'),
    ('p25 not an integer fails', 'lt("a", X).', 'fail:'),
    ('p25 a variable suspends', 'X + 1.', 'suspend:'),
    ('p25 a variable later', 'X + 1, (Y = 2; X = Y).', 'succ: 3, 2'),
    ('p12 a function later', 'F 1, (Y = 2; F = lambda x. x).',
     'succ: 1, lambda x . x')]


class Qute(unittest.TestCase):
    def says(self, text, *want, files=()):
        self.assertEqual(answers(text, files), list(want))

    def test_p24_debugger_session(self):
        typed = '\n'.join(x[2:] for x in P24.splitlines()[1:]
                          if x[:2] == '> ')
        self.assertEqual(squeeze(session(typed)), squeeze(P24)[:-1])

    def test_p20_definition_and_errors(self):
        self.says('cons(X, Y) <- [X.Y].\ncons(1, 2).\n',
                  'function <cons> is defined', 'succ: [1.2]')
        self.says('cons(1, 2.\n', '******SYNTAX ERROR******', 'cons(1, 2',
                  '***here***')
        self.says('append ([1, 2], [3]).\n', '% Unknown procedure:Sappend/5',
                  '% Failing back....', 'Debug mode switched on', 'fail:',
                  'Debug mode switched off')
        self.says('if nosuch(1) then 1 else 2.\n',
                  '% Unknown procedure:Snosuch/5', '% Failing back....',
                  'Debug mode switched on', 'succ: 2',
                  'Debug mode switched off')
        self.says('ff X <- 1.\nff X <- 2.\nff 0.\n',
                  'function <ff> is defined', 'function <ff> is defined',
                  'succ: 2')

    def test_p28_queen(self):
        self.says('queen(8).\n', 'succ: [5, 7, 2, 6, 3, 1, 4, 8]',
                  files=['queen'])

    def test_p30_qsort(self):
        for f in ('qsort1', 'qsort2'):
            self.says('qsort([8, 7, 6, 5, 4, 3, 2, 1]).\n',
                      'succ: [1, 2, 3, 4, 5, 6, 7, 8]', files=[f])

    def test_p32_primes(self):
        want = '2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 53 59 61 67 71'
        self.assertEqual(answers('primes().\n', ['sieve'], 12000)[:20],
                         want.split())

    def test_p34_missionaries(self):
        states = [(3, 3, 1), (3, 1, 0), (3, 2, 1), (3, 0, 0), (3, 1, 1),
                  (1, 1, 0), (2, 2, 1), (0, 2, 0), (0, 3, 1), (0, 1, 0),
                  (0, 2, 1), (0, 0, 0)]
        self.says('m_c().\n', *[
            '[["M".%d], ["C".%d]%s]' % (m, c, ', "Boat"' if b else '')
            for m, c, b in states] + ['succ: ()'], files=['m_c'])

    def test_p37_magic_series(self):
        printed = ('321 964 482 241 724 362 181 544 272 136 68 34 17 52 26 '
                   '13 40 20 10 5 16 8 4 2 1 1').split()
        # print: the row ends "2 1 1"; the program puts [1] last, once
        self.says('magic_series(321).\n', *printed[:-1] + ['succ: ()'],
                  files=['magic'])

    def test_p39_hamming(self):
        printed = ('2 3 4 5 6 8 9 10 12 15 16 18 20 24 25 27 30 32 36 40 45 '
                   '48 45 48 50 54 60 64 72 75 80 81 96').split()
        got = answers('hamming().\n', ['hamming'], 9000)[:33]
        # print: the rows start at 2 (the program's stream is [1 . ST], p.
        # 40), repeat 45 48 over a line break, and leave out 90
        self.assertEqual(got, ['1'] + printed[:22] + printed[24:-1]
                         + ['90', '96'])
        self.assertEqual([int(x) for x in got], sorted(
            2**a * 3**b * 5**c for a in range(8) for b in range(6)
            for c in range(4))[:33])

    def test_p41_expansion(self):
        self.says('consult("%s").\n' % q('expand'),
                  'function <expand> is defined', 'succ: 6', 'succ: 3',
                  'succ: "%s"' % q('expand'))

    def test_part1_examples(self):
        for page, text, want in CASES:
            cons = page[:3] in ('p16', 'p17')
            with self.subTest(page):
                self.says((CONS if cons else '') + text + '\n',
                          *(['function <cons> is defined'] if cons else []),
                          want)

    def test_p17_if_part_evaluated_once(self):
        guard = '(if write #X; #X = 1 then "yes" else "no"), (Y = %d; X = Y).\n'
        self.says(guard % 1, 'Xsucc: "yes", 1')
        self.says(guard % 2, 'Xsucc: "no", 2')

    def test_nested_guards(self):
        self.says('(if (if ##X = [A] then #B = A else fail) then 1 else 2), '
                  'X = [3].\n', 'succ: 1, [3]')

    def test_p22_trace(self):
        ff = 'ff X <- if #X = 0 then fail else X.\n'
        self.says(ff + 'trace([ff]).\nff 0.\nnotrace().\nff 1.\n',
                  'function <ff> is defined', 'FUNCTION <ff> HAS TRACER',
                  'succ: [ff]', '0>  ff  0', '0<  ff  fail:', 'fail:',
                  'FUNCTION <ff> HAS NO TRACER', 'succ: ()', 'succ: 1')
        self.says(ff + 'trace ff.\nff X <- 5.\nff 1.\n',
                  'function <ff> is defined', 'FUNCTION <ff> HAS TRACER',
                  'succ: ff', 'function <ff> is defined', '0>  ff  1',
                  '0<  ff  1    =  5', 'succ: 5')
        self.says('trace(write).\n', 'fail:')

    def test_p26_commands(self):
        self.says('ff X <- X.\nreset().\nff 1.\n',
                  'function <ff> is defined', 'succ: ()',
                  '% Unknown procedure:Sff/5', '% Failing back....',
                  'Debug mode switched on', 'fail:', 'Debug mode switched off')
        self.says('X = read().\n[1, 2].\n', 'succ: [1, 2]')
        got = answers('timer("on").\n1.\ntimer("off").\n1.\n')
        self.assertEqual([x.split(':')[0] for x in got],
                         ['succ', 'time', 'succ', 'time', 'succ', 'succ'])

    def test_p20_consult_compile(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'cons.p')
            with open(p, 'w') as f:
                f.write('cons(X, Y) <- [X.Y].\ncons(3, 4).\n')
            self.says('consult("%s").\n' % p, 'function <cons> is defined',
                      'succ: [3.4]', 'succ: "%s"' % p)
            self.says('compile(["%s"]).\ncons(1, 2).\n' % p,
                      'function <cons> is defined', 'succ: ["%s"]' % p,
                      'succ: [1.2]')

    def test_p21_abort_and_exit(self):
        self.assertEqual(
            session('ff X <- X.\nabort().\nqute.\nff 1.\nexit().\nff 1.\n')
            .splitlines()[3:],
            ['> abort().', '?-qute.', '> ff 1.', 'succ: 1', '> exit().'])

    def test_listing_reads_back(self):
        for f in ('queen', 'qsort1', 'qsort2', 'sieve', 'm_c', 'magic',
                  'hamming', 'expand'):
            text = []
            a, b = qute.Machine(text.append), qute.Machine(text.append)
            with open(q(f), encoding='utf-8') as fh:
                a.load(fh.read(), execute=False)
            text.clear()
            a.b_listing('listing', qute.UNIT, qute.World(None, None, None),
                        lambda v: None)
            b.load(''.join(text), execute=False)
            self.assertEqual(b.funs, a.funs, f)

    def test_command(self):
        p = subprocess.run(
            [sys.executable, '-I', os.path.join(HERE, 'qute.py')],
            input='1.\n', capture_output=True, text=True, timeout=60)
        self.assertEqual(p.stdout, 'Qute version 1.0\n> succ: 1\n> \n')


if __name__ == '__main__':
    unittest.main()
