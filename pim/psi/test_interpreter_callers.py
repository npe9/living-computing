#!/usr/bin/env python3
"""The held programs that send :interpret(#interpreter, Goal) (S6,
2026-12-27): CAL (IFS No.19), KWIC on ESP (IFS No.47), CIL (IFS No.40).

    python3 -I psi/test_interpreter_callers.py

CAL: the session `cal_esp.py run --route esp`, from the system menu: ESP
goals typed to the CAL window (users_manual.tex ch. 7's <ESP Goal>; the goals
OURS), run by the held exe_goal/6.  KWIC: the held dbReportingTool comm/4's
last clause (dbUtil.esp:1373, a command that is none of its own), entered
as doLoop/4 does.  CIL: the held kl0##builtin's control built-ins, which it
hands back to #interpreter (cil_kl0.esp:314, :396).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in ('.', '../tools', '../ref/pimm', '../asm'):
    sys.path.insert(0, os.path.join(HERE, _d))
import test_cal_esp as TC  # noqa: E402
import test_interpreter as TI  # noqa: E402
import kl0 as K  # noqa: E402


def local(m, cid, name, args):
    """the solutions of the local predicate NAME of the held class CID"""
    c = m.code(cid)
    p = [q for q in m.lib.templates[cid].locals if (q.name, q.arity) == (name, len(args))][0]
    v = K.Vec(args)
    K_ = K.Syn('local', [('isend', K.ClassRef(TI.I), 'apply', [K.CodeRef(c, p.offset), v]), ('halt',)])
    for _ in m.solve(K_, []):
        yield [K.resolve(a) for a in args]


def have(test, program):
    try:
        program.archive()
    except OSError as e:
        test.skipTest('archive not on disk: %s' % e)


@unittest.skipUnless(TC.have_archive(), 'the CAL archive is not on disk')
class Cal(unittest.TestCase):
    def test_esp_goals(self):
        stop, rep = TC.session('esp')
        self.assertEqual(rep['stages'], ['menu', 'cal', 'select', 'esp_add', 'esp_either', 'esp_send',
                                         'esp_then_cal', 'halt'])
        t = rep['texts']['esp_then_cal']['cal']
        for goal, lines in (('{add(3,4,X)}.', ['X= 7.']),
                            ('{(X=1;X=2),X>1}.', ['X= 2.']),
                            ('{:create(#list,L),:add_last(L,cal)},:get_last(L,X).', ['L= $list.', 'X= cal.']),
                            ('{multiply(2,3,N)},alg:x=N+1.', ['N= 6.', 'x = 7'])):
            with self.subTest(goal):
                a = TC.answer(t, goal)
                got = [x.strip() for x in a.splitlines() if '=' in x]
                self.assertEqual(got, lines)
                self.assertIn('yes', a)


class Kwic(unittest.TestCase):
    def setUp(self):
        import kwic_esp
        have(self, kwic_esp)
        ts, _rep = kwic_esp.compile_package()
        self.m = TI.machine()
        for t in ts:
            self.m.lib.add(t)

    def test_command_not_its_own(self):
        x, vo = K.Var(), K.Var()
        vi = K.Vec([K.Atom('vi')])
        goal = K.Vec([K.Atom('add'), 3, 4, x])
        got = list(local(self.m, 'yourei_v2##dbReportingTool', 'comm', [goal, K.Vec([]), vi, vo]))
        self.assertEqual([repr(g[0]) for g in got], ['{add,3,4,7}'])
        self.assertEqual(repr(got[0][3]), '{vi}')

    def test_failing_command(self):
        goal = K.Vec([K.Atom('less_than'), 4, 3])
        self.assertEqual(list(local(self.m, 'yourei_v2##dbReportingTool', 'comm',
                                    [goal, K.Vec([]), K.NIL, K.Var()])), [])


class Cil(unittest.TestCase):
    CID = 'kl0##builtin'

    def setUp(self):
        import cil
        have(self, cil)
        ts, _rep = cil.compile_package()
        self.m = TI.machine()
        for t in ts:
            self.m.lib.add(t)
        self.b = K.new_instance(self.m.lib, self.CID, self.m)

    def send(self, name, *args):
        return [[K.resolve(a) for a in args] for _ in self.m.solve_send(self.b, name, list(args) + [self.b])]

    def test_not(self):
        lt = lambda a, b: K.Vec([K.Atom('less_than'), a, b])
        self.assertEqual(len(self.send('not', lt(4, 3))), 1)
        self.assertEqual(len(self.send('not', lt(3, 4))), 0)

    def test_bind_hook(self):
        x, y = K.Var(), K.Var()
        got = self.send('bind_hook', x, K.Vec([K.Atom('add'), 1, 2, y]))
        self.assertIsInstance(got[0][1].args[3], K.Var)
        got = self.send('bind_hook', 5, K.Vec([K.Atom('add'), 1, 2, y]))
        self.assertEqual(repr(got[0][1]), '{add,1,2,3}')

    def test_own_table(self):
        # what the held table does itself: no interpreter
        x = K.Var()
        self.assertEqual(repr(self.send('add', 3, 4, x)[0][2]), '7')


if __name__ == '__main__':
    unittest.main()
