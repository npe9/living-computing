#!/usr/bin/env python3
"""PAPYRUS's Save, press and Delete (IFS No.23; manual 3.3.5, 3.3.4) on the
proof ICOT saved, cap_proof##imp_test: Load it, change it, Save it, and
compare what is saved with what ICOT saved.  About 45 s.

    python3 psi/test_papyrus_edit.py

The oracle (HELD): the 25 fields of cap_proof##imp_test's data/1 clause, the
proof's text and every goal's and reason's place in it among them.  ICOT
saved it with an older PAPYRUS, whose goal terms have the reason's place
beside the goal's (stack_goal.esp "%%%%old format"); new_format() moves it,
as the held from_stack/4 reads both.

Injections: tools/injections/papyrus_edit.json, the observed sets in it."""
import concurrent.futures
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, '..', 'tools'), HERE):
    sys.path.insert(0, _p)

KEY = ('cap_proof##imp_test', 'data', 1)
WAIT = 'would suspend: no process is ready: <simpos##process> is suspended'
STRING, CURSOR, TREE, CC_TERM, PROGRAM = 17, 18, 19, 22, 23


def plain(t):
    """a term as tuples, lists, strings and numbers"""
    import kl0 as K
    t = K.deref(t)
    if isinstance(t, K.Vec):
        return tuple(plain(x) for x in t.args)
    if isinstance(t, K.Cons):
        out = []
        while isinstance(t, K.Cons):
            out.append(plain(t.args[0]))
            t = K.deref(t.args[1])
        return out
    if isinstance(t, K.Str):
        import simpos_fs as FS
        return FS.text_of(t.codes())
    if isinstance(t, K.Atom):
        return [] if t.name == '[]' else t.name
    return t


def session(route):
    """{stop, held: ICOT's fields, facts, saved: the fields after ROUTE}"""
    import kl0 as K
    import papyrus as P
    got, install = {}, P.install

    def saved(m):
        st = K.dynamic_store(m.lib)[KEY]
        return len(st), plain(K.deref(st[-1][1]).args[1])

    def installed(m, *a, **kw):
        install(m, *a, **kw)
        got['m'], got['held'] = m, saved(m)[1]
    P.install = installed
    try:
        _sess, stop, _frames = P.run(None, route)
    finally:
        P.install = install
    n, fields = saved(got['m'])
    return dict(stop=str(stop), held=got['held'], facts=n, saved=fields)


def new_format(goal):
    """a goal term of the older PAPYRUS as to_stack/3 writes it now"""
    ass, formula, place, reason_place, reason = goal
    if reason != 'nil':
        name, args, subgoals, macro, var = reason
        reason = (name, args, [new_format(g) for g in subgoals], macro, var, reason_place, 'off')
    return ass, formula, place, reason


ROUTES = ('save', 'press_open', 'press_all', 'press', 'delete')
_RESULTS = {}


def result(route):
    if not _RESULTS:
        with concurrent.futures.ProcessPoolExecutor(3) as ex:
            _RESULTS.update(zip(ROUTES, ex.map(session, ROUTES)))
    r = _RESULTS[route]
    assert r['stop'] == WAIT, r['stop']
    return r


# TR-809 (June 1992) Fig. 11, PDF p.19 (folio 18), "The Proof of a=>(a=>b)=>b",
# PRINTED: its lines, their indents left out (the scan does not give them exactly)
FIG_11 = """1. | a=> (a=>b)=>b. | since by imp_intro.
1;1. | assume a; | (a=>b)=>b. | since by imp_intro.
1;1;1. | assume a=>b; | b. | since by imp_elim.
1;1;1;1. | a=>b. | since by assumption. | end_since.
1;1;1;2. | a. | since by assumption. | end_since. | end_since. | end_since. | end_since."""


def lines(text):
    return [ln.strip() for ln in text.split('\n') if ln.strip()]


def goal(tree, *path):
    """the subgoal of TREE at PATH (1 up), (its place, its reason)"""
    for i in path:
        tree = tree[3][2][i - 1]
    return tree[2], tree[3]


class Edit(unittest.TestCase):
    def test_save_is_what_icot_saved(self):
        r = result('save')
        self.assertEqual(r['facts'], 1)
        want = list(r['held'])
        want[TREE] = new_format(want[TREE])
        self.assertEqual(list(r['saved']), want)

    def test_press_and_open_a_subgoal(self):
        # the last goal but one's reason: pressed, then open again; the proof
        # printed again by print_since/5 at the same places, the goal after
        # it too.  The extracted program is given up (reset_down_data/1)
        r = result('press_open')
        want = list(r['held'])
        want[TREE] = new_format(want[TREE])
        want[CC_TERM] = want[PROGRAM] = 'nil'
        got = list(r['saved'])
        del want[CURSOR], got[CURSOR]
        self.assertEqual(got, want)

    def test_press_and_open_the_whole_proof(self):
        # FINDING: ICOT's text has one blank more before a goal that starts
        # with a bracket, `          (a=>b)=>b.` (readme/papyrus.md)
        r = result('press_all')
        self.assertEqual(r['saved'][STRING], r['held'][STRING].replace('          (a=>b)=>b.', '         (a=>b)=>b.'))
        self.assertEqual(goal(r['saved'][TREE], 1)[0], (52, 96))

    def test_press(self):
        # the reason's text gone, `*` before the goal's number and inside its
        # region, the goals around it moved with their text
        r = result('press')
        text, old = r['saved'][STRING], r['held'][STRING]
        at, end = goal(new_format(r['held'][TREE]), 1, 1)[0]
        cut = goal(new_format(r['held'][TREE]), 1, 1)[1][5]
        self.assertEqual(text, old[:at] + '*' + old[at:end] + old[cut[1]:])
        place, reason = goal(r['saved'][TREE], 1, 1)
        self.assertEqual((place, reason[5:]), ((at, end + 1), ('nil', 'on')))
        gone = cut[1] - cut[0] - 1
        for path in ((), (1,)):
            a, b = goal(new_format(r['held'][TREE]), *path)[1][5]
            self.assertEqual(goal(r['saved'][TREE], *path)[1][5], (a, b - gone))

    def test_delete(self):
        r = result('delete')
        old = r['held'][STRING]
        a, b = goal(new_format(r['held'][TREE]), 1, 1)[1][5]
        self.assertEqual(r['saved'][STRING], old[:a] + old[b:])
        self.assertEqual(goal(r['saved'][TREE], 1, 1)[1], 'nil')


class Figure11(unittest.TestCase):
    """manual 3.9's proof, printed in TR-809 (2026-12-28)"""

    WANT = [x.strip() for ln in FIG_11.split('\n') for x in ln.split('|')]

    def test_the_proof_icot_saved(self):
        self.assertEqual(lines(result('save')['held'][STRING]), self.WANT)

    def test_the_proof_made_here(self):
        # manual 3.9 run whole: the held nj prover's proof, pressed as it comes,
        # opened and saved.  The figure's, but for the blank SIMPOS's writer puts
        # before a bracketed operand (FINDING, readme/papyrus.md, decision 8)
        import concurrent.futures as cf
        with cf.ProcessPoolExecutor(1) as ex:
            stop, text = ex.submit(proved).result()
        self.assertEqual(stop, WAIT)
        self.assertEqual(lines(text), [w.replace('=> (', '=>(') for w in self.WANT])


def proved():
    """(stop, the text of the proof saved) of the route `proved`"""
    import kl0 as K
    import papyrus as P
    got, install = {}, P.install

    def installed(m, *a, **kw):
        install(m, *a, **kw)
        got['m'] = m
    P.install = installed
    _sess, stop, _frames = P.run(None, 'proved')
    clause = K.dynamic_store(got['m'].lib)[('cap_proof##implication', 'data', 1)][-1][1]
    return str(stop), plain(K.deref(clause).args[1])[STRING]


class Regions(unittest.TestCase):
    """the text buffer's regions, positions and delete/3 on their own"""

    @classmethod
    def setUpClass(cls):
        import simpos_live as SL
        cls.m = SL.Session(SL.Screen(None)).m

    def goal(self, text):
        import espc
        import kl0 as K
        Regions.n = getattr(Regions, 'n', 0) + 1
        name = 'papyrus_edit_unit%d' % Regions.n
        ts, failed = espc.compile_text('class %s has\n:go(_) :- %s;\nend.\n' % (name, text), 'user')
        self.assertFalse(failed, failed)
        for t in ts:
            self.m.lib.add(t)
        self.m.reset()
        return len(K.call_class_method(self.m, 'user##' + name, 'go', [], limit=1)) > 0

    MADE = (':new_buffer(#editor_text_buffer, "", B), :insert_string(B, "abcdefghij"), '
            ':set_region(B, 0, 3, transparence, X), :set_region(B, 3, 6, transparence, Y), '
            ':set_region(B, 6, 9, transparence, Z), ')

    def test_regions_follow_the_text(self):
        for body in (
                # at a region's start: inside it, and not in the one before
                ':move_to(B, 3), :insert_string(B, "**"), :position(X, 0, 3), :position(Y, 3, 8), :position(Z, 8, 11)',
                # cut across two regions
                ':delete(B, 2, 5), :position(X, 0, 2), :position(Y, 2, 3), :position(Z, 3, 6)',
                # narrowed: put in at the narrowing, the places after it moved
                ':narrow_buffer(B, 5, 5), :insert_string(B, "12"), :set_region(B, 0, 2, transparence, W), '
                ':widen_buffer(B), :position(W, 5, 7), :position(X, 0, 3), :position(Y, 3, 8), :position(Z, 8, 11)',
                # a region's text replaced
                ':replace(Y, ""), :position(Y, 3, 3), :position(Z, 3, 6), :size(B, 7)',
                ':replace(Y, "1234"), :position(X, 0, 3), :position(Y, 3, 7), :size(B, 11)'):
            self.assertTrue(self.goal(self.MADE + body), body)

    def test_delete_after_the_point(self):
        self.assertTrue(self.goal(self.MADE + ':move_to(B, 8), :delete(B, 5, M), M == 2, :size(B, 8)'))


if __name__ == '__main__':
    unittest.main()
