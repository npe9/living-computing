"""The FGHC system v1.33 (RCN-fghc_system), rebuilt from TM-177:
psi/fghc.py, psi/fghc/*.esp, psi/readme/fghc.md.

Oracles.  PRINTED: appendix 3's standard-I/O window (p12; the times are
not compared), its Compiler window's lines and its test2's 13 predicates
in their order, its menu; p2's two programs that never run; the examples
of p5-6 (merge, the two macro forms).  DERIVED: random goals of test2's
programs against Python.

Injections, OBSERVED 2026-12-27, 16 of 16 caught: tools/injections/fghc.json.
"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'asm'),
                os.path.join(HERE, '..', 'ref', 'pimm')]

import fghc as F  # noqa: E402

_HELD = {}


def alone():
    if 'alone' not in _HELD:
        a = _HELD['alone'] = F.Alone()
        _HELD['test2'] = a.load('test2.ghc')
        a.load('guide.ghc')
    return _HELD['alone']


def ask(goal):
    return alone().goal(goal)


def session():
    """the drive F.plan(), run once -> (stop, standard-I/O, Compiler window)"""
    if 'run' not in _HELD:
        sess, stop, _frames = F.run()
        _HELD['run'] = (str(stop), F.lines(sess.m), F.lines(sess.m, 'fghc_compiler'))
    return _HELD['run']


PREDICATES = ('nrev5/0, primes/0, sift/2, filter/3, nrev/2, concat/3, esp/1, io/1, merge1/1, merge2/2, '
              'merge21/3, gen/3, outstream/2, END.')                    # p12


class Language(unittest.TestCase):
    def test_compiles_whole(self):
        a = alone()
        self.assertEqual((a.failed, a.refusals), ({}, []))

    def test_never_run(self):
        """p2 (4): no failure is looked for behind a suspension; (7): two
        variables suspend even when they are one"""
        self.assertEqual(ask('guide@p(X,a).'), ['Deadlock !!!'])
        self.assertEqual(ask('X=Y,guide@q(X,Y).'), ['Deadlock !!!'])
        self.assertEqual(ask('guide@p(true,a).'), ['Fail !!!'])
        self.assertEqual(ask('guide@q(b,b).'), ['%%%  guide@q(b,b)'])

    def test_otherwise(self):
        self.assertEqual(ask('guide@o(5,Y).'), ['%%%  guide@o(5,positive)'])
        self.assertEqual(ask('guide@o(-5,Y).'), ['%%%  guide@o(-5,other)'])
        # the clause above suspends, so otherwise does (p4 (j))
        self.assertEqual(ask('guide@o(X,Y).'), ['Deadlock !!!'])

    def test_merge(self):
        """p5 (q) and the MergedStream form of p6 (4-2)"""
        self.assertEqual(ask('guide@m(X).'), ['%%%  guide@m([1,a,2,z])'])
        self.assertEqual(ask('test2@merge1(X).'), ['%%%  test2@merge1([a,c,b,d])'])

    def test_macros(self):
        """p6 (4-1), (4-2): #pattern; "..." and string#"..." are codes"""
        self.assertEqual(ask('guide@t(X).'), ['%%%  guide@t([1,2,3])'])
        a, b, c = 0x2361, 0x2362, 0x2363                                # JIS X 0208 row 3
        self.assertEqual(ask('guide@u(X).'),
                         ['%%%%%%  guide@u([[%d,%d,%d],%d,[%d,%d]])' % (a, b, c, a, a + 23, a + 24)])

    def test_reduce_call(self):
        """p4 (k), (l)"""
        self.assertEqual(ask('guide@r(X).'), ['%%%  guide@r((t1(1,[2]),t2(9)))'])
        self.assertEqual(ask('guide@c(X).'), ['%%%  guide@c([success,fail])'])
        # Control stops goals that would not end
        self.assertEqual(ask('guide@k(X).'), ['%%%  guide@k(stopped)'])

    def test_modules(self):
        """p10 (6), p7: public; modules, listing"""
        self.assertEqual(ask('guide@t1(1,2).'), ['Not public : guide@t1/2', 'Fail !!!'])
        self.assertEqual(ask('modules.')[:2], ['test2', 'guide'])
        self.assertEqual(ask('listing(test2,sift,2).'),
                         ['sift([P|Xs],Zs) :- true | Zs=[P|Zs1],filter(P,Xs,Ys),sift(Ys,Zs1).',
                          'sift([],Zs) :- true | Zs=[].'])

    def test_builtins(self):
        """appendix 1 (p11), the Act column and guards through a module"""
        for goal, shown in [
                ('X:=7/2*3-1.', '8:=7/2*3-1'), ('X:=17 mod 5.', '2:=17 mod 5'), ('minus(3,X).', 'minus(3,-3)'),
                ('make_symbol("ab",S),symbol_name(S,L).',
                 'make_symbol([9057,9058],ab),symbol_name(ab,[9057,9058])'),
                ('new_structure(S,2),element(S,1,E),E=z.', None),
                ('test2@esp(X).', 'test2@esp(fghc)')]:
            got = ask(goal)
            self.assertEqual(len(got), 1, goal)
            if shown:
                self.assertEqual(got, ['%%%  ' + shown])
        self.assertEqual(ask('element({1,2,3},3,E).'), ['Fail !!!'])

    def test_guards(self):
        a = alone()
        tests = [('wait(X)', '1', 'yes'), ('atom(X)', 'a', 'yes'), ('atom(X)', '1', 'no'),
                 ('atomic(X)', '1', 'yes'), ('integer(X)', 'a', 'no'), ('list(X)', '[1]', 'yes'),
                 ('list(X)', '[]', 'no'), ('structure(X,2)', '{1,2}', 'yes'), ('structure(X,2)', 'f(a)', 'yes'),
                 ('structure(X,3)', '{1,2}', 'no'), ('element(X,0,q)', '{q}', 'yes'), ('X \\= a', 'b', 'yes'),
                 ('X \\= a', 'a', 'no'), ('ground_term(X)', 'f(g)', 'yes'), ('ground_term(X)', 'f(Y)', None),
                 ('member(b,X)', '[a,b]', 'yes'), ('member(c,X)', '[a,b]', 'no'), ('X < 3', '2', 'yes'),
                 ('X >= 3', '2', 'no'), ('X =:= 1+1', '2', 'yes'), ('X =\\= 2', '2', 'no'),
                 ('unbound(X)', 'a', 'no'), ('unbound(X)', '_', 'yes'), ('integer(X)', '_', None)]
        body = ''.join('g%d(X,R) :- %s | R=yes.\ng%d(X,R) :- otherwise | R=no.\n' % (i, g, i)
                       for i, (g, _x, _r) in enumerate(tests))
        a.text('guards.ghc', 'module guards.\n:- public %s.\n%send.\n'
               % (', '.join('g%d/2' % i for i in range(len(tests))), body))
        for i, (g, x, r) in enumerate(tests):
            got = ask('guards@g%d(%s,R).' % (i, x))
            if r is None:
                self.assertEqual(got, ['Deadlock !!!'], (g, x))
            else:
                self.assertTrue(got[0].endswith(',%s)' % r), (g, x, got))

    def test_atom_tailed_list(self):
        """p3, note: a list written [a|b] is the structure b(a), and does not
        unify with the list a program makes"""
        self.assertEqual(ask('X=[a|b],X=b(a).'), ['%%%  b(a)=b(a),b(a)=b(a)'])
        self.assertEqual(ask('Y=b,X=[a|Y],X=[a|b].'), ['Fail !!!'])

    def test_streams(self):
        """p5 (p): a file written, lengthened and read back"""
        f = "file('%s>out1')" % F.HOME
        self.assertEqual(ask('create_io_stream(%s,output,S),S=[open,write(f(a)),put(#"."),close].' % f)[0][:3], '%%%')
        ask('create_io_stream(%s,append,S),S=[nl,write_chars("g."),close].' % f)
        got = ask('create_io_stream(%s,input,S),S=[open,read(X),read(Y),close],Z=got(X,Y).' % f)
        self.assertIn('got(f(a),g)', got[0])

    def test_random_programs(self):
        rnd = random.Random(177)
        for _ in range(6):
            xs = [rnd.randrange(100) for _ in range(rnd.randrange(9))]
            ys = [rnd.randrange(2, 60) for _ in range(9)]

            def text(v):
                return '[%s]' % ','.join(map(str, v))
            self.assertEqual(ask('test2@nrev(%s,Y).' % text(xs)),
                             ['%%%%%%  test2@nrev(%s,%s)' % (text(xs), text(xs[::-1]))])
            left, want = list(ys), []
            while left:
                want.append(left[0])
                left = [y for y in left[1:] if y % left[0]]
            self.assertEqual(ask('test2@sift(%s,Y).' % text(ys)),
                             ['%%%%%%  test2@sift(%s,%s)' % (text(ys), text(want))])

    def test_bound(self):
        """p8 (b): with any Exec bound the answer is the same; a producer that
        never ends does not keep the others from running"""
        import kl0 as K
        a = alone()
        for b in (1, 3, 100):
            a.call('fghc_state', 'set', K.Atom('bound'), b)
            self.assertEqual(ask('test2@nrev([1,2,3,4],Y).'), ['%%%  test2@nrev([1,2,3,4],[4,3,2,1])'])
            self.assertEqual(ask('guide@k(X).'), ['%%%  guide@k(stopped)'])

    def test_backtrace(self):
        """p8 (f)"""
        import kl0 as K
        a = alone()
        a.call('fghc_state', 'set', K.Atom('backtrace'), K.Atom('on'))
        try:
            # each line names its variables from A
            self.assertEqual(ask('test2@nrev([1|X],Y).'), ['Deadlock !!!', '  concat(A,[1],B)', '  nrev(A,B)'])
        finally:
            a.call('fghc_state', 'set', K.Atom('backtrace'), K.Atom('off'))


class Session(unittest.TestCase):
    """from the Librarian and the system menu, typed and clicked"""
    def test_ends(self):
        self.assertTrue(session()[0].startswith('would suspend'), session()[0])

    def test_figure_standard_io(self):
        """p12's standard-I/O window, line for line but for the times"""
        got = [ln if not ln.endswith(' msec') else 'N msec' for ln in session()[1]]
        want = [':- element({1,2,3}, 1, E).', '%%%  element({1,2,3},1,2)', 'N msec', '',
                ':- test2@nrev([1,2,3], X).', '%%%  test2@nrev([1,2,3],[3,2,1])', 'N msec', '',
                ':- test2@nrev(X, Y).', '', 'Deadlock !!!', '', 'N msec', '']
        i = got.index(want[0])
        self.assertEqual(got[i:i + len(want)], want)

    def test_figure_compiler(self):
        """p12's Compiler window (its lines wrap there)"""
        self.assertEqual(session()[2][:10], [
            '<< Consult >>', '  Input File Name : test2', '', 'Loading File : test2.ghc',
            '  Consulting module : test2', PREDICATES, '  Transferring module : test2',
            '  Running ESP compiler : test2', '', 'Next File (Y/N) : n'])

    def test_aldeb(self):
        """p10: suspended(Goal)?"""
        out = session()[1]
        i = out.index(':- @')
        self.assertEqual(out[i + 1:i + 3], ['suspended(nrev(A,B))? n',
                                            'Bug : no clause for the suspended goal nrev(A,B)'])

    def test_trace_and_leash(self):
        """p8 (a), p9 §5-5: trace; the spied concat/3 the next stop"""
        out = session()[1]
        i = out.index(':- test2@nrev([1,2], X).')
        self.assertEqual(out[i + 1:i + 5], ['*99 Call  nrev([1,2],A)', '     Redu(1)  nrev([1,2],A)',
                                            '*98 Call  nrev([2],A)', '     Redu(1)  nrev([2],A)'])
        j = out.index('*99 Call  nrev([1,2],A) ? h')
        self.assertEqual(out[j + 13:j + 16], ['*99 Call  nrev([1,2],A) ? p', '*97 Call  concat([],[2],A) ? n',
                                              '%%%  test2@nrev([1,2],[2,1])'])

    def test_reuse(self):
        """p7 §5-3: ^x ^p ^n ^w, then the last word typed anew"""
        self.assertIn(':- test2@nrev([1,2], Z).', session()[1])

    def test_compiled(self):
        """p7 §5-2: compiled code runs, and is not reduced"""
        out, comp = session()[1], session()[2]
        self.assertIn('  Compiling module : guide', comp)
        self.assertIn('  File not found', comp)
        self.assertIn('%%%  guide@m([1,a,2,z])', out)
        self.assertIn('reduce : compiled code', out)

    def test_style(self):
        self.assertIn('  merge21/3 clause 1 : variable Z', session()[2])


class Aldeb(unittest.TestCase):
    def test_finds_the_clause(self):
        """a bug planted: app/3's second clause leaves its output unbound.
        The answers are what a user who knows the intended meaning gives"""
        a = alone()
        a.text('bug.ghc', 'module bug.\n:- public rev/2.\n'
               'rev([H|T],Y) :- true | rev(T,X), app(X,[H],Y).\nrev([],Y) :- true | Y=[].\n'
               'app([H|X],Y,Z) :- true | Z=[H|Z1], app(X,Y,Z1).\napp([],Y,Z) :- true | true.\nend.\n')
        import kl0 as K
        asked = []

        def getl(m):
            # nothing is echoed here, so the questions stand on one line
            goal = F.lines(m)[-1].split('? ')[-2]
            asked.append(goal)
            wrong = {'open(rev([1,2],A))', 'suspended(app(A,[1],B))', 'open(rev([2],A))', 'rev([2],A)',
                     'app([],[2],A)'}
            v = K.Str('')
            import esp_reader
            v.set_codes(esp_reader.text_codes(K, 'n' if goal in wrong else 'y'))
            return m.proceed() if m.unify(m.x[0], v) else m.fail()
        a.m.models[(F.PACKAGE + '##fghc_sink', 'instance', 'getl', 2)] = getl
        self.assertEqual(ask('bug@rev([1,2],X).'), ['Deadlock !!!'])
        out = ask('@')
        self.assertEqual([ln for ln in out if 'Bug' in ln][0].split('? ')[-1],
                         'Bug : clause 2 of app/3', out)
        self.assertGreater(len(asked), 2)


if __name__ == '__main__':
    unittest.main()
