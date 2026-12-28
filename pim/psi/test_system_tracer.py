#!/usr/bin/env python3
"""The system tracer, SIMPOS's KL0 tracer (REC-S15): psi/kl0_tracer.py,
psi/standin/system_tracer.esp, psi/readme/system_tracer.md.

No screen or manual of it is held, so the oracles are the box model the
manuals state (TR-057 PDF p8, TR-087 PDF p10), as a small Prolog interpreter
written here that prints the four ports of the same program, and the run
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


def ports(said):
    """[(port, goal)] of a transcript's port lines"""
    return [m.groups() for m in (re.match(r'[ +]\(\d+\)\d+ (\w+)> (.*)', s) for s in said) if m]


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
    return '[%s%s]' % (','.join(xs), '' if t == '[]' else '|' + show(t))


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


def app(x, y, z, out):
    """append/3's solutions, its ports put in OUT"""
    def goal():
        return 'app(%s,%s,%s)' % (show(x), show(y), show(z))

    def exits():
        out.append(('EXIT', goal()))
        g = out[-1][1]
        yield
        out.append(('REDO', g))
    out.append(('CALL', goal()))
    trail = []
    if unify(x, '[]', trail) and unify(y, z, trail):
        yield from exits()
    undo(trail)
    h, l, r = [None], [None], [None]
    if unify(x, (h, l), trail) and unify(z, (h, r), trail):
        for _ in app(l, y, r, out):
            yield from exits()
    undo(trail)
    out.append(('FAIL', goal()))


class Ports(unittest.TestCase):
    def test_box_model(self):
        """splits/2's goals, until its list has two elements"""
        out, x = [], [None]
        for _ in app(x, [None], ('a', ('b', '[]')), out):
            if show(x) == '[a,b]':
                break
        _m, said, _s, _f = traced(T.RUN_IT, T.command('step') * 24)
        got = [p for p in ports(said) if p[1].startswith('app(')]
        self.assertEqual(got, out)
        self.assertEqual([p for p, _g in out].count('REDO'), 3)

    def test_all_solutions_fail(self):
        """a goal that must fail: every box ends in FAIL, in the model's order"""
        out = []
        for _ in app([None], [None], ('a', ('b', '[]')), out):
            pass
        old, T.DEMO = T.DEMO, T.DEMO.replace('X = [A, C | _], !, :keep(D, C);', 'X == Y, :keep(D, C);')
        try:
            _m, said, _s, _f = traced(T.RUN_IT, T.command('step') * 32)
        finally:
            T.DEMO = old
        ps = ports(said)
        self.assertEqual([p for p in ps if p[1].startswith('app(')], out)
        i = max(k for k, p in enumerate(ps) if p[1].startswith('app('))
        self.assertEqual(ps[i + 1:i + 3], [('FAIL', ':splits($tracer_demo,_)'), ('EXIT', 'passed($tracer_demo)')])

    def test_numbers_and_depths(self):
        """a box keeps its number and depth; a callee is one deeper"""
        said = _RUN['said']
        # one more since F6-45 (2026-12-20): post_queue's given/3 is a box
        self.assertIn(' (8)3 CALL> app(_,_,[a,b])', said)
        self.assertIn(' (9)4 CALL> app(_,_,[b])', said)
        self.assertIn(' (9)4 REDO> app([],[b],[b])', said)
        self.assertIn(' (10)5 CALL> app(_,_,[])', said)


class Commands(unittest.TestCase):
    def test_instructions(self):
        """KL0's instructions, each before it runs, in the mnemonic form"""
        i = [s.strip() for s in _RUN['said'] if ' @' in s and ' at ' not in s]
        self.assertEqual(i[:7], ['simpos##tracer_demo @1a  put_value_p 0,1,0', 'simpos##tracer_demo @1b  put_atom X1,run',
                                 'simpos##tracer_demo @1c  identical 0,1,0', 'simpos##tracer_demo @1d  cut_env_d3 2,0,0',
                                 'simpos##tracer_demo @1e  put_value_p 0,0,0',
                                 'simpos##tracer_demo @1f  call_local passed/1',
                                 'simpos##tracer_demo @49  try_me_else 1,0,4'])

    def test_registers(self):
        said = _RUN['said']
        # @8b before process.esp gained parent/2 and get_program_name/2 (integrate-1)
        i = said.index('      at simpos##process @8c')
        self.assertEqual(said[i + 1:i + 4], ['      A0 = #process', '      Y0 = $tracer_demo', '      Y1 = run'])
        self.assertRegex(said[i + 4], r'^      choice points : \d+   trail : \d+   depth : 1$')

    def test_skip(self):
        """from CALL to the same box's EXIT, nothing in between"""
        _m, said, _s, _f = traced(T.RUN_IT, T.command('skip'), T.command('step') * 3, T.command('skip'))
        ps = ports(said)
        self.assertEqual([p for p, _g in ps], ['CALL', 'EXIT', 'CALL', 'EXIT', 'CALL', 'EXIT'])
        self.assertEqual([g.split('(')[0] for _p, g in ps[::2]], [':remove_object', ':allow_interrupt', 'passed'])

    def test_leap_and_spy(self):
        """only the spied goal stops, marked +"""
        _m, said, _s, _f = traced(T.command('spy', 'keep'), T.RUN_IT, T.command('leap'))
        spied = [s for s in said if s.startswith('+')]
        self.assertEqual([re.sub(r'\d+', 'N', s) for s in spied], ['+(N)N CALL> :keep($tracer_demo,b)'])
        self.assertEqual(said[-1], spied[0])
        _m, said, _s, _f = traced(T.command('spy', 'keep'), T.command('spy', 'keep'), T.RUN_IT, T.command('leap'))
        self.assertEqual(said[-1][:7], ' (1)1 C')          # the spy point taken back

    def test_fail(self):
        """the goal called is made to fail: slot `got` is not set"""
        m, said, _s, _f = traced(T.command('spy', 'keep'), T.RUN_IT, T.command('leap'), T.command('fail'),
                                 T.command('no trace'))
        self.assertIn(('FAIL', ':keep($tracer_demo,_)'), ports(said))
        self.assertEqual(self.got(m), 0)

    @staticmethod
    def got(m):
        d = K.deref(m.get_slot(K.ClassRef('simpos##tracer_demo'), 'last'))
        v = K.deref(m.get_slot(d, 'got'))
        return v.name if isinstance(v, K.Atom) else v


class TheProcess(unittest.TestCase):
    def test_traced_as_untraced(self):
        """the program ends its turn with the same result, stepped or not"""
        plain, _said, stop0, _f = go([('run', T.RUN_IT)])
        m, _said, stop1, _f = traced(T.RUN_IT, T.command('instructions'), T.command('step') * 9, T.command('no trace'))
        self.assertEqual((Commands.got(plain), Commands.got(m)), ('b', 'b'))
        self.assertEqual(stop0, stop1)

    def test_off(self):
        """after `no trace` the machine is kl0's own again"""
        m, said, _s, _f = traced(T.RUN_IT, T.command('step'), T.command('no trace'))
        self.assertIs(type(m), K.Machine)
        self.assertIsNone(m.trace)
        self.assertEqual(said[-1], 'no trace')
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
        _m, said, _s, _f = go([('one', T.command('process') + T.choose(0) + T.command('step'))])
        self.assertEqual(said, ['traced', 'the process is not stopped'])

    def test_a_process_that_ends(self):
        _m, said, _s, _f = traced(T.command('spy', 'no_such'), T.END, T.command('leap'), T.command('step'))
        self.assertIn('      the process has ended', said)
        self.assertEqual(said[-1], 'the process is not stopped')

    def test_the_drive(self):
        self.assertIn('has ended', _RUN['stop'])
        self.assertEqual(_RUN['missing'], 0)
        self.assertEqual(_RUN['said'][-1], 'no trace')


if __name__ == '__main__':
    if '--png' in sys.argv:
        sys.exit(T.main(['run'] + sys.argv[1:]))
    unittest.main()
