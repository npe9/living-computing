#!/usr/bin/env python3
"""The SIMPOS interpreter class (S6, 2026-12-27): psi/standin/interpreter.esp,
psi/standin/interpreter_builtin.esp (HELD table, psi/interp_table.py),
psi/interp_simpos.py.

    python3 -I psi/test_interpreter.py

Table: the generated file against the held cil_kl0.esp.  Goals: goals read
from text and interpreted, each answer against the same goal COMPILED by
psi/espc.py (Compiled: the two must agree, solution by solution).  Clauses:
an interpreted class's asserted facts and rules, from interpreted and from
compiled code.  Callers: CIL's own table handing its control goals back.

Injections, OBSERVED (tools/injections/interpreter.json, tools/inject_run.py):
  cut_not_cut              test_as_compiled, test_rule_cut
  disjunction_no_level     test_as_compiled
  not_as_call              test_as_compiled
  slot_macro_unread        test_as_compiled
  frozen_term_copied       test_as_compiled
  builtin_unknown_fails    test_refused_loudly
  rule_body_dropped        test_facts_and_rules, test_rule_cut
  rule_cut_level           test_rule_cut
  code_clause_missing      test_compiled_local
  table_entry_changed      test_as_compiled, test_generated_from_held
  cal_table_a_list         test_esp_goals
  cil_hook_lost            test_bind_hook
  on_backtrack_not_interpreted  test_on_backtrack  (2026-12-29)
  espc_on_backtrack_no_shared   test_on_backtrack  (2026-12-29)
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import espc  # noqa: E402
import kl0 as K  # noqa: E402
import mendels_simpos  # noqa: E402

I = 'simpos##interpreter'
_LIB = []


def machine():
    m = K.Machine(K.LB.Librarian(), max_steps=2000000)
    if not _LIB:
        _LIB.extend(espc.standins(['interpreter', 'interpreter_builtin', 'list', 'memory_manager']))
    for t in _LIB:
        m.lib.add(t)
    return m


def add(m, src, package='user'):
    ts, failed = espc.compile_text(src, package)
    assert not failed, failed
    for t in ts:
        assert not t.refusals, t.refusals
        m.lib.add(t)


def interpret(m, text, names, limit=20):
    """the values of the variables NAMES at each solution of the goal TEXT"""
    vs = {}
    t = mendels_simpos.read_one(K, text + '.', None, vs)[0]
    out = []
    for _ in m.solve_send(K.ClassRef(I), 'interpret', [t, K.ClassRef(I)]):
        out.append(tuple(repr(K.resolve(vs[n])) for n in names))
        if len(out) >= limit:
            break
    return out


def compiled(m, text, names, limit=20):
    """the same for the goal compiled: a class whose method runs it"""
    compiled.n += 1
    cid = 'c%d' % compiled.n
    add(m, 'class %s has\n:go(_%s) :- %s;\nend.\n' % (cid, ''.join(', ' + n for n in names), text))
    vs = [K.Var() for _ in names]
    return [tuple(map(repr, r)) for r in K.call_class_method(m, 'user##' + cid, 'go', vs, limit=limit)]


compiled.n = 0

# one goal, its variables, how many solutions
GOALS = [
    ('X = 1', 'X', 1),
    ('(X = 1 ; X = 2 ; X = 3)', 'X', 3),
    ('(X = 1, ! ; X = 2)', 'X', 1),
    ('((X = 1 ; X = 2), ! ; X = 3)', 'X', 1),
    ('((X = 1, ! ; X = 2) ; X = 3)', 'X', 2),
    ('((X = 1 ; X = 2), (Y = 1 ; Y = 2))', 'XY', 4),
    ('((X = 1 ; X = 2), (Y = 1, ! ; Y = 2))', 'XY', 2),
    ('((X = 1, relative_cut(1) ; X = 2) ; X = 3)', 'X', 1),
    ('((X = 1, relative_cut_and_fail(1) ; X = 2) ; X = 3)', 'X', 0),
    ('((X = 1 ; X = 2), X > 1)', 'X', 1),
    ('(X = 7, not(X = 8))', 'X', 1),
    ('(X = 7, not(X = 7))', 'X', 0),
    ('(X = 3 + 4 * 5, Y = X mod 4)', 'XY', 1),
    ('(add(3, 4, X), multiply(X, 2, Y), Y >= 14)', 'XY', 1),
    ('(X = 12 /\\ 10, Y = 12 \\/ 3)', 'XY', 1),
    ('(new_heap_vector(V, 2), set_first(V, 5), set_second(V, 6), first(V, X), second(V, Y))', 'XY', 1),
    ('(freeze([1, 2], F), frozen(F, _), melt(F, X))', 'X', 1),
    ('(X = 1, fail)', 'X', 0),
    ('(X == a)', 'X', 0),
    ('(:create(#list, L), :add_last(L, a), :add_last(L, b), :get_last(L, X))', 'X', 1),
    ('(:create(#list, L), :add_last(L, 1), Y = L!elements, melt(Y, X))', 'X', 1),
]


class Table(unittest.TestCase):
    def test_generated_from_held(self):
        import interp_table
        text, ok, bad = interp_table.make()
        with open(interp_table.OUT) as f:
            self.assertEqual(f.read(), text)
        # 111 / 76 until 2026-12-31: number_to_integer/2,
        # number_to_single_floating_point/2 and set_pcb/3 joined espc.BUILTINS
        # (the census built-ins, docs/gaps.md)
        # 114 / 73 until the census built-ins' kl0 rows (later on
        # 2026-12-31): 70 more in espc.BUILTINS, LEVEL_CUTS and PMI_CALLS;
        # left: bus_reset/0 (no opcode) and slot/3, set_slot/3 (cil's own)
        self.assertEqual((len(ok), len(bad)), (184, 3))
        # every built-in the table says it runs has its method
        t = [t for t in espc.standins(['interpreter_builtin'])][0]
        self.assertEqual({(p.name, p.arity - 1) for p in t.class_preds} - {('supported', 2), ('unsupported', 2)},
                         {b[:2] for b in ok})
        self.assertEqual([b[:2] for b in bad], [('bus_reset', 0), ('set_slot', 3), ('slot', 3)])


class Goals(unittest.TestCase):
    def test_as_compiled(self):
        m = machine()
        for text, names, n in GOALS:
            with self.subTest(text):
                got = interpret(m, text, names)
                self.assertEqual(len(got), n)
                self.assertEqual(got, compiled(m, text, names))

    def test_cut_stays_inside(self):
        # the caller's alternatives survive the interpreted goal's cut
        m = machine()
        add(m, 'class o has\n:go(_, X, Y) :- p(X), :interpret(#interpreter, ``((q(Y) ; !, Y = 0)));\n'
               'local\np(1); p(2);\nend.\n'.replace('q(Y)', 'fail'))
        self.assertEqual([tuple(map(int, r)) for r in K.call_class_method(m, 'user##o', 'go', [K.Var(), K.Var()])],
                         [(1, 0), (2, 0)])

    def test_level(self):
        # level/1 and absolute_cut/1 on the interpreted call's level
        m = machine()
        self.assertEqual(interpret(m, '(level(L), (X = 1 ; X = 2), absolute_cut(L))', 'X'), [('1',)])

    def test_refused_loudly(self):
        m = machine()
        for g in ('halt(1)', 'no_such_goal(1, 2)', 'X', '(X = 1, bus_reset)', 'cut_back_to(1)'):
            with self.subTest(g), self.assertRaises(K.Refusal):
                interpret(m, g, '')

    def test_on_backtrack(self):
        # TM-090 p.48: execute(on_backtrack(X)) :- !, on_backtrack(interpret(X));
        # TM-354 p.1: on-backtrack(Goals, Id) runs Goals when backtracking
        # passes, a cut does not remove it, reset-on-backtrack(Id) does.
        # The interpreted goal against the same goal compiled (espc blt 89)
        m = machine()
        add(m, 'class ob has\nattribute n := 0;\n:note(C, X) :- C!n := C!n * 10 + X;\n'
               ':n(C, N) :- N = C!n, C!n := 0;\nend.\n', 'simpos')

        def n():
            return int(list(K.call_class_method(m, 'simpos##ob', 'n', [K.Var()]))[0][0])
        # each goal ends in an alternative: kl0 runs the goals before the
        # alternative backtracking reaches (Machine.fail); with none left
        # the run just ends (OURS, the outermost failure of a solve)
        for text, names, sols, after in [
                ('((on_backtrack(:note(#ob, 1), _), fail) ; true)', '', 1, 1),
                ('(((on_backtrack(:note(#ob, 2), _) -> true), fail) ; true)', '', 1, 2),
                ('((on_backtrack(:note(#ob, 3), I), reset_on_backtrack(I), fail) ; true)', '', 1, 0),
                ('(((X = 1 ; X = 2), on_backtrack(:note(#ob, X), _)) ; X = 0)', 'X', 3, 12)]:
            with self.subTest(text):
                self.assertEqual((len(interpret(m, text, names)), n()), (sols, after))
                if '->' not in text:            # espc does not model if-then-else
                    self.assertEqual((len(compiled(m, text, names)), n()), (sols, after))
        # the 1985 form, one argument (TM-090 p.48), interpreted only
        self.assertEqual((interpret(m, '((on_backtrack(:note(#ob, 4)), fail) ; true)', ''), n()), ([()], 4))

    def test_bind_hook(self):
        m = machine()
        self.assertEqual(interpret(m, '(bind_hook(X, (Y = 5)), X = 1)', 'Y'), [('5',)])
        self.assertEqual(interpret(m, '(bind_hook(X, (Y = 5, fail)), X = 1)', 'Y'), [])


class Clauses(unittest.TestCase):
    SRC = ('class d has\n:p(_, X) :- p(X);\n:into(_, G) :- :create(#interpreter, 0, I), '
           ':set_default_class(I, 0, d), :interpret(I, G);\nlocal\n:- dynamic(p/1);\n:- dynamic(q/1);\n'
           'loc(1); loc(2);\nend.\n')

    def setUp(self):
        self.m = machine()
        add(self.m, self.SRC)
        self.m.lib.build('user##d')

    def put(self, text):
        t = mendels_simpos.read_one(K, text + '.')[0]
        K.call_class_method(self.m, 'simpos##library_utility', 'assert', [K.Atom('user##d'), t]) \
            if 'simpos##library_utility' in self.m.lib.templates else self.model(t)

    def model(self, t):
        self.m.reset()
        self.m.cont = ('halt',)
        self.m.x[0], self.m.x[1] = K.Atom('user##d'), t
        self.m.models[('simpos##library_utility', 'class', 'assert', 3)](self.m)

    def compiled_p(self):
        return [repr(r[0]) for r in K.call_class_method(self.m, 'user##d', 'p', [K.Var()])]

    def interpreted(self, text):
        vs = {}
        t = mendels_simpos.read_one(K, text + '.', None, vs)[0]
        x = vs['X']
        r = K.ClassRef('user##d')
        return [repr(K.resolve(x)) for _ in self.m.solve_send(r, 'into', [t, r])]

    def test_facts_and_rules(self):
        self.put('q(3)')
        self.put('q(4)')
        self.put('p(1)')
        self.put('(p(X) :- q(X), X > 3)')
        self.put('p(9)')
        self.assertEqual(self.compiled_p(), ['1', '4', '9'])
        self.assertEqual(self.interpreted('p(X)'), ['1', '4', '9'])

    def test_rule_cut(self):
        # a rule's cut cuts its predicate's other clauses, no more
        self.put('q(3)')
        self.put('q(4)')
        self.put('(p(X) :- q(X), !)')
        self.put('p(9)')
        self.assertEqual(self.compiled_p(), ['3'])
        self.assertEqual(self.interpreted('p(X)'), ['3'])
        self.assertEqual(self.interpreted('((X = 0 ; p(X)) ; X = 8)'), ['0', '3', '8'])

    def test_compiled_local(self):
        self.assertEqual(self.interpreted('loc(X)'), ['1', '2'])


if __name__ == '__main__':
    unittest.main()
