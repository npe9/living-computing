#!/usr/bin/env python3
"""The system tracer, SIMPOS's KL0 tracer (REC-S15): psi/kl0_tracer.py,
psi/standin/system_tracer.esp, psi/readme/system_tracer.md.

The source is TM-078 PDF p46-47 (TM-078-23, "The system tracer of SIMPOS",
1984): the trace is of head unifications and built-ins, not the box model; the
modes; the line of Fig. 1.  The oracles: that printed line; a small Prolog
interpreter written here that logs every head unification of the same program;
the clause counts of ICOT's compiled classes against their source; and the run
itself: what a traced program does is what it does untraced.

    python3 -I psi/test_system_tracer.py [--png DIR]

Injections, OBSERVED: tools/injections/system_tracer.json
(tools/inject_run.py).
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K               # noqa: E402
import kl0_tracer as T        # noqa: E402

_RUN = {}


def go(plan, stages=None):
    import drawing as D
    full = [('open', D.menu_item(9) + D.menu_item(8))] + plan
    sess, stop, frames = T.run(full, stages)
    return sess.m, T.transcript(sess.m), str(stop), frames


def traced(*acts):
    """tracer_demo's process chosen, then ACTS"""
    return go([('chosen', T.command('process') + T.choose(T.DEMO_ROW)), ('acts', sum(acts, []))])


LINE = re.compile(r'<(\d+)> \((\d+)\) \((SUCCESS|FAIL)\) \((\d+|builtin)\) (.*)')


def events(said, name=''):
    """[(level, success, clause, goal)] of a transcript's trace lines, of NAME's goals"""
    ms = [m.groups() for m in map(LINE.fullmatch, said) if m]
    return [(int(l), s == 'SUCCESS', int(c) if c.isdigit() else c, g) for _p, l, s, c, g in ms
            if g.lstrip(':').startswith(name + '(' if name else '')]


def setUpModule():
    if os.environ.get('PSI_ENGINE') == 'native':
        raise unittest.SkipTest('the tracer runs on kl0.py only (psi/readme/system_tracer.md "Limits")')
    import winfb
    winfb.MISSING_DRAWS.clear()
    sess, stop, frames = T.run()
    _RUN.update(m=sess.m, said=T.transcript(sess.m), stop=str(stop), frames=frames, missing=len(winfb.MISSING_DRAWS))


# ------------------------------------------- a Prolog that prints its ports
# terms: a variable is a one-element list [value or None], a list cell a
# tuple (head, tail), [] the string '[]'

def walk(t):
    while isinstance(t, list) and t[0] is not None:
        t = t[0]
    return t


def show(t):
    t = walk(t)
    if isinstance(t, list):
        return '_'
    if not isinstance(t, tuple):
        return t
    xs = []
    while isinstance(t, tuple):
        xs.append(show(t[0]))
        t = walk(t[1])
    return '[%s%s]' % (', '.join(xs), '' if t == '[]' else '|' + show(t))


def unify(a, b, trail):
    a, b = walk(a), walk(b)
    if a is b or not isinstance(a, (list, tuple)) and a == b:
        return True
    if isinstance(a, list) or isinstance(b, list):
        v, o = (a, b) if isinstance(a, list) else (b, a)
        v[0] = o
        trail.append(v)
        return True
    return isinstance(a, tuple) and isinstance(b, tuple) and unify(a[0], b[0], trail) and unify(a[1], b[1], trail)


def undo(trail):
    while trail:
        trail.pop()[0] = None


def app(x, y, z, out, level):
    """append/3's solutions, its head unifications put in OUT"""
    def head(k, *pairs):
        # on a failure the trace shows what was bound before it
        ok = all(unify(p, q, trail) for p, q in pairs)
        out.append((level, ok, k, 'app(%s, %s, %s)' % (show(x), show(y), show(z))))
        return ok
    trail = []
    if head(1, (x, '[]'), (y, z)):
        yield
    undo(trail)
    h, l, r = [None], [None], [None]
    if head(2, (x, (h, l)), (z, (h, r))):
        yield from app(l, y, r, out, level + 1)
    undo(trail)


def all_heads(level, enough):
    out, x = [], [None]
    for _ in app(x, [None], ('a', ('b', '[]')), out, level):
        if enough(show(x)):
            break
    return out


class Trace(unittest.TestCase):
    def test_the_printed_line(self):
        """TM-078 PDF p46 Fig. 1: <5> (20) (SUCCESS) (2) test(atom, 1, {0, 0, 0})"""
        old, T.DEMO = T.DEMO, T.DEMO.replace('passed(D) :- :splits(D, C), !;', """passed(D) :- test(atom, 1, {0, 0, 0}), !;
test(mota, _, _); test(atom, X, {_, _, _}) :- X == 1;""")
        try:
            _m, said, _s, _f = traced(T.command('clause'), T.RUN_IT, T.command('go') * 16)
        finally:
            T.DEMO = old
        got = [s for s in said if ' test(' in s]
        self.assertEqual([re.sub(r'^<\d+> \(\d+\)', '<5> (20)', s) for s in got],
                         ['<5> (20) (FAIL) (1) test(atom, 1, {0, 0, 0})', '<5> (20) (SUCCESS) (2) test(atom, 1, {0, 0, 0})'])
        # the process number is its own: the one the tracer's pop-up lists
        self.assertEqual({LINE.fullmatch(s).group(1) for s in got}, {'6'})

    def test_head_unifications(self):
        """clause mode, splits/2's goals until its list has two elements"""
        _m, said, _s, _f = traced(T.command('clause'), T.RUN_IT, T.command('go') * 20)
        got = events(said, 'app')
        self.assertEqual(got, all_heads(got[0][0], lambda x: x == '[a, b]'))
        self.assertEqual([(s, k) for _l, s, k, _g in got], [(True, 1), (True, 2)] * 2 + [(True, 1)])
        self.assertNotIn('builtin', [e[2] for e in events(said)])

    FAILING = ('X = [A, C | _], !, :keep(D, C);', 'X == Y, :keep(D, C);')

    def failing(self, mode, n):
        """every solution of app/3 refused, so its last goal's second clause fails"""
        old, T.DEMO = T.DEMO, T.DEMO.replace(*self.FAILING)
        try:
            _m, said, _s, _f = traced(T.command(mode), T.RUN_IT, T.command('go') * n)
        finally:
            T.DEMO = old
        got = events(said, 'app')
        return got, all_heads(got[0][0], lambda x: False), said

    def test_a_failed_head(self):
        got, heads, _said = self.failing('clause', 24)
        self.assertEqual(got, heads)
        self.assertEqual(got[-1][1:3], (False, 2))

    def test_procedure(self):
        """a success, or the end of the last clause's: a first clause's failure is not shown"""
        old = T.DEMO
        T.DEMO = old.replace('app(X, Y, [a, b])', 'app([a | L], Y, [a, b]), X = [a | L]').replace(
            'app([X | L], Y, [X | Z]) :- app(L, Y, Z);', 'app([X | L], Y, [X | Z]) :- app(L, Y, Z); app(z, _, _);').replace(
            *self.FAILING)
        try:
            seen = {}
            for mode in ('clause', 'procedure'):
                _m, said, _s, _f = traced(T.command(mode), T.RUN_IT, T.command('go') * 30)
                seen[mode] = [e[1:3] for e in events(said, 'app')]
        finally:
            T.DEMO = old
        self.assertIn((False, 2), seen['clause'])
        self.assertIn((False, 3), seen['clause'])
        self.assertEqual(seen['procedure'], [(s, k) for s, k in seen['clause'] if s or k == 3])

    def test_step(self):
        """step adds the built-ins, each at its end, with its results"""
        said = _RUN['said']
        got = events(said)[:12]
        self.assertEqual([(e[2], e[3].split('(')[0]) for e in got[:4]],
                         [('builtin', 'slot_get'), (1, ':remove_object'), (1, 'front'), ('builtin', 'slot_get')])
        self.assertEqual(got[0][3], 'slot_get($stream, post_queue, $post_queue)')
        self.assertEqual({e[1] for e in got}, {True})

    def test_a_failed_built_in(self):
        _g, _h, said = self.failing('step', 40)
        self.assertIn((False, 'builtin', 'identical([], [a, b])'), [e[1:] for e in events(said)])

    def test_levels(self):
        """a callee is one deeper; the goal after it is back at its caller's"""
        ev = events(_RUN['said'])
        lev = {g: l for l, _s, _k, g in reversed(ev)}         # the first run's
        base = lev['passed($tracer_demo)']
        self.assertEqual([lev[g] - base for g in (':splits($tracer_demo, _)', 'app([a|_], _, [a, b])',
                                                  'app([b|_], _, [b])', ':keep($tracer_demo, b)')], [1, 2, 3, 2])

    def test_spy(self):
        """only the spied predicates, several, each taken back when given again"""
        _m, said, _s, _f = traced(T.command('spy point', 'keep') + T.command('spy point', 'splits') + T.command('spy'),
                                  T.RUN_IT, T.command('go') * 2)
        self.assertEqual([e[3] for e in events(said)], [':splits($tracer_demo, _)', ':keep($tracer_demo, b)'])
        _m, said, _s, _f = traced(T.command('spy point', 'keep') * 2 + T.command('spy point', 'splits') + T.command('spy'),
                                  T.RUN_IT, T.command('go') * 2)
        self.assertEqual([e[3] for e in events(said)], [':splits($tracer_demo, _)'])

    def test_run_and_stop(self):
        """run: every line without a stop, the lines of go; stop: it stops at the next"""
        _m, said, _s, _f = traced(T.command('clause') + T.command('run'), T.RUN_IT)
        _m, stepped, _s, _f = traced(T.command('clause'), T.RUN_IT, T.command('go') * 30)
        n = len(events(stepped))
        self.assertGreater(len(events(said)), 20)
        self.assertEqual(events(said)[:n], events(stepped)[:len(events(said))])
        _m, said, _s, _f = traced(T.command('clause') + T.command('run') + T.command('stop'), T.RUN_IT)
        self.assertEqual(len(events(said)), 1)


class Clauses(unittest.TestCase):
    SOURCE = """class cs has instance
:a(X, 1); :a(X, 2) :- !; :a(X, 3) :- :b(X);
:b(_);
:t(_, X) :- integer(X), !; :t(_, X) :- atom(X), !; :t(_, _);
local
k(a); k(b); k(c); k(d); k(e);
m([], X, X); m([a | T], X, Y) :- !, m(T, X, Y); m([b | T], X, Y) :- m(T, X, Y); m({}, _, _);
u(X) :- X == 1, !, k(X); u(X) :- X < 3, !; u(_);
end."""

    def test_ours(self):
        import drawing as D
        t = D.compile_text(self.SOURCE, 'simpos')[0]
        c = K.Code(None, t)
        self.assertEqual({p.name: len(T.clause_starts(_RUN['m'], c, p)) for p in c.preds.values()},
                         {'a': 3, 'b': 1, 't': 3, 'k': 5, 'm': 4, 'u': 3})

    def test_held(self):
        """ICOT's compiled classes against the clauses of their source
        (paragraph.ptf, src_util/paragraph): p_wshell.esp del_head/3 has three,
        g_dev.esp select_class/4 twenty, h.esp set_x_unit0/2 nineteen (inlined tests), bar_v.esp set_pattern1/4 two; count/3's
        first clause is the later in the code (the table of tries has it first)"""
        import librarian
        lib = librarian.Librarian()
        lib.load_held(pkgs=['paragraph'])
        got = {}
        for cid, name, arity in (('what_manipulator_shell', 'del_head', 3), ('g_dev', 'select_class', 4),
                                 ('bar_v', 'set_pattern1', 4), ('bar2_h', 'count', 3), ('h', 'set_x_unit0', 2)):
            c = K.Code(lib, lib.templates['paragraph##' + cid])
            got[name] = [T.clause_starts(_RUN['m'], c, p) for p in c.preds.values() if (p.name, p.arity) == (name, arity)][0]
        self.assertEqual({k: len(v) for k, v in got.items()},
                         {'del_head': 3, 'select_class': 20, 'set_pattern1': 2, 'count': 2, 'set_x_unit0': 19})
        self.assertGreater(got['count'][0], got['count'][1])


class Display(unittest.TestCase):
    """TM-078 PDF p47 §5"""

    def test_registers(self):
        said = _RUN['said']
        i = [k for k, s in enumerate(said) if s.startswith('IBR = ')][0]
        self.assertRegex(said[i], r'^IBR = simpos##post_queue @[0-9a-f]+$')
        self.assertEqual(said[i + 1], 'A0 = $post_queue')

    def test_memory(self):
        said = _RUN['said']
        i = said.index('app/3')
        self.assertRegex(said[i + 1], r'^  simpos##tracer_demo @[0-9a-f]+  try_me_else 3,0,1$')
        self.assertRegex(said[i + 12], r'^  simpos##tracer_demo @[0-9a-f]+  execute_local app/3$')

    def test_symbol(self):
        """an atom's number, and that number's atom"""
        n = [s for s in _RUN['said'] if s.startswith('keep = ')][0].split(' = ')[1]
        _m, said, _s, _f = traced(T.command('symbol', 'keep') + T.command('symbol', '1') + T.command('symbol', 'zork_zork'))
        self.assertIn('1 = []', said)
        self.assertIn('zork_zork = no atom', said)
        k = [s for s in said if s.startswith('keep = ')][0].split(' = ')[1]
        self.assertTrue(n.isdigit() and k.isdigit())
        self.assertEqual({a: i for a, i in K.Atom.numbers.items()}['keep'], int(k))

    def test_slots(self):
        """an object's slots, all or the one named"""
        self.assertIn('last = $tracer_demo', _RUN['said'])
        _m, said, _s, _f = traced(T.command('spy point', 'keep') + T.command('spy'), T.RUN_IT,
                                  T.command('slots', '1'), T.command('slots', '1 got'), T.command('slots', '2'))
        i = said.index('slots > 1')
        self.assertEqual(said[i:], ['slots > 1', 'got = 0', 'menu = $librarian_command_menu', 'slots > 1 got', 'got = 0',
                                    'slots > 2', 'no object 2'])


class TheProcess(unittest.TestCase):
    @staticmethod
    def got(m):
        d = K.deref(m.get_slot(K.ClassRef('simpos##tracer_demo'), 'last'))
        v = K.deref(m.get_slot(d, 'got'))
        return v.name if isinstance(v, K.Atom) else v

    def test_traced_as_untraced(self):
        """the program ends its turn with the same result, traced or not"""
        plain, _said, stop0, _f = go([('run', T.RUN_IT)])
        m, _said, stop1, _f = traced(T.RUN_IT, T.command('go') * 9, T.command('off'))
        r, said, stop2, _f = traced(T.command('run'), T.RUN_IT, T.command('off') * 2)
        self.assertEqual([self.got(x) for x in (plain, m, r)], ['b', 'b', 'b'])
        self.assertEqual((stop0, stop0), (stop1, stop2))
        self.assertGreater(len(events(said)), 50)

    def test_off(self):
        """after `off` the machine is kl0's own again"""
        m, said, _s, _f = traced(T.RUN_IT, T.command('go'), T.command('off'))
        self.assertIs(type(m), K.Machine)
        self.assertIsNone(m.trace)
        self.assertEqual(said[-1], 'off')
        self.assertIs(type(_RUN['m']), K.Machine)

    def test_the_coordinator_is_not_offered(self):
        """nor is the tracer itself: either would stop all input"""
        import windev
        import winfb
        fr = winfb.Frame()
        fr.rows = list(_RUN['frames']['2_processes'])
        seen = {windev.read_cells(fr, x, y, 28, 1)[0] for x in range(836, 848) for y in range(440, 540)}
        for name, there in (('pimos_scsi_front_end', True), ('fep_scsi_output', True), ('tracer_demo', True), ('coordinator', False),
                            ('system_tracer', False)):
            self.assertEqual(any(name in s for s in seen), there, name)
        _m, said, _s, _f = go([('one', T.command('process') + T.choose(0) + T.command('go'))])
        self.assertEqual(said, ['traced', 'the process is not stopped'])

    def test_a_process_that_ends(self):
        _m, said, _s, _f = traced(T.command('spy point', 'no_such') + T.command('spy'), T.END, T.command('go') * 2)
        self.assertIn('the process has ended', said)
        self.assertEqual(said[-1], 'the process is not stopped')

    def test_the_drive(self):
        self.assertIn('has ended', _RUN['stop'])
        self.assertEqual(_RUN['missing'], 0)
        self.assertEqual(_RUN['said'][-1], 'off')


if __name__ == '__main__':
    if '--png' in sys.argv:
        sys.exit(T.main(['run'] + sys.argv[1:]))
    unittest.main()
