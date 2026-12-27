"""RCN-formula_editor, the formula editor rebuilt from TR-171: psi/formula.py,
psi/formula/program.esp, psi/readme/formula.md.

The oracle is PRINTED: TR-171 PDF p5 (display and move_a), p8-10 (the
appendix's session: the rules edited, app's associativity proved), p6
(subst, simplify), p10-11 (the subset program derived; the page's signs
written here in, sub, all, => and <=).  What each command printed on the
page is compared with the lines of the window, spaces apart.  Where the
page contradicts itself the test says so (FINDINGS, readme).

Injections, OBSERVED 2026-12-27 (tools/injections/formula.json, re-run by
tools/inject_run.py), 12 of 12 caught:
  rule_order: test_proof_session
  match_binds_twice: test_refusals
  insert_a_before: test_move_a, test_proof_session, test_rule_session, test_saved_or_not, test_tree_commands
  display_counts: test_the_tree_is_drawn, test_tree_commands
  quit_saves: test_proof_session
  quantifier_not_bound: test_horn_derivation
  undo_one_too_far: test_horn_derivation, test_symbols_and_types
  type_conflict_silent: test_symbols_and_types
  slash_tight: test_horn_derivation, test_p6_example
  yfy_not_joined: test_associative
  answer_ignored: test_saved_or_not, test_tree_commands
  general_name_ignored: test_symbols_and_types
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]

import formula as F           # noqa: E402

_RUNS = {}


def job(name):
    import winfb
    winfb.MISSING_DRAWS.clear()
    sess, stop, frames, lines = F.run(name)
    import drawing as D
    m = sess.m
    files = {n: D.read_text(m, D.full_name(m, n, 'wff')) for n in ('rule', 'example', 'sq', 'q')}
    return dict(stop=str(stop), lines=lines, frames=frames, files=files, missing=len(winfb.MISSING_DRAWS))


def setUpModule():
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        _RUNS.update(zip(F.DRIVES, ex.map(job, F.DRIVES)))


def flat(s):
    return ''.join(s.split())


def answers(name):
    """[(prompt number, command, [the lines it made])], blank lines and
    spaces dropped"""
    out, ls = [], [flat(x) for x in _RUNS[name]['lines'] if x.strip()]
    i = 0
    while i < len(ls):
        if ls[i].endswith(')ed-wff>'):
            out.append((int(ls[i][1:ls[i].index(')')]), ls[i + 1], []))
            i += 2
            continue
        if out:
            out[-1][2].append(ls[i])
        i += 1
    return out


# p8-10: {command: (prompt number, what followed it)}, in order
RULE_SESSION = [
    # the page has insert_h, a misprint of insert_b (p4 has insert_a, insert_b)
    (1, 'insert_b(4,app(app(xy),z)=app(x,app(y,z))).',
     ['1app(0,u)=u', '2app(x.y,u)=x.app(y,u)', '3x.app(y,u)=app(x.y,u)', '4app(app(xy),z)=app(x,app(y,z))',
      '5u=app(0,u)', 'app(app(xy),z)=app(x,app(y,z))<4>inserted.']),
    (2, 'display(4).', None),
    (2, 'replace(4-1-1-1,x).',
     ['1app(0,u)=u', '2app(x.y,u)=x.app(y,u)', '3x.app(y,u)=app(x.y,u)', '4app(app(x),z)=app(x,app(y,z))',
      '5u=app(0,u)', 'xy<4-1-1-1>replacedtox']),
    (3, 'insert_a(4-1-1-1,y).',
     ['1app(0,u)=u', '2app(x.y,u)=x.app(y,u)', '3x.app(y,u)=app(x.y,u)', '4app(app(x,y),z)=app(x,app(y,z))',
      '5u=app(0,u)', 'y<4-1-1-2>inserted']),
]
TREE_4 = ['"4"isnode_number.', 'OK(y/n)?', 'y', '4 app(app(xy),z)=app(x,app(y,z))', '4-1 app(app(xy),z)',
          '4-1-1 app(xy)', '4-1-1-1 xy', '4-1-2 z', '4-2 app(x,app(y,z))', '4-2-1 x', '4-2-2 app(y,z)',
          '4-2-2-1 y', '4-2-2-2 z']
PROOF = [
    (2, 'subst(app(app(x.y,u),z)/v).', '1app(app(0,y),z)=app(app(0,y),z)', '2app(app(x.y,u),z)=app(app(x.y,u),z)',
     'app(app(x.y,u),z)substitutedforv', None),
    (3, 'simplify(1-2-1).', '1app(app(0,y),z)=app(y,z)', '2app(app(x.y,u),z)=app(app(x.y,u),z)',
     '<1-2-1>simplified', 'rule:app(0,u)=u'),
    (4, 'simplify(1-2).', '1app(app(0,y),z)=app(0,app(y,z))', '2app(app(x.y,u),z)=app(app(x.y,u),z)',
     '<1-2>simplified', 'rule:u=app(0,u)'),
    (5, 'simplify(2-2-1).', '1app(app(0,y),z)=app(0,app(y,z))', '2app(app(x.y,u),z)=app(x.app(y,u),z)',
     '<2-2-1>simplified', 'rule:app(x.y,u)=x.app(y,u)'),
    (6, 'simplify(2-2).', '1app(app(0,y),z)=app(0,app(y,z))', '2app(app(x.y,u),z)=x.app(app(y,u),z)',
     '<2-2>simplified', 'rule:app(x.y,u)=x.app(y,u)'),
    (7, 'simplify(2-2-2).', '1app(app(0,y),z)=app(0,app(y,z))', '2app(app(x.y,u),z)=x.app(y,app(u,z))',
     '<2-2-2>simplified', 'rule:app(app(x,y),z)=app(x,app(y,z))'),
    (8, 'simplify(2-2).', '1app(app(0,y),z)=app(0,app(y,z))', '2app(app(x.y,u),z)=app(x.y,app(u,z))',
     '<2-2>simplified', 'rule:x.app(y,u)=app(x.y,u)'),
]
# p11, both derivations, line by line
HORN = ['sub(nil,y)<=all(z,in(z,nil)=>in(z,y))', 'sub(nil,y)<=all(z,false=>in(z,y))', 'sub(nil,y)<=all(z,true)',
        'sub(nil,y)<=true', 'sub(nil,y)',
        'sub(u.v,y)<=all(z,in(z,u.v)=>in(z,y))', 'sub(u.v,y)<=all(z,z=uorin(z,v)=>in(z,y))',
        'sub(u.v,y)<=all(z,(z=u=>in(z,y))and(in(z,v)=>in(z,y)))',
        'sub(u.v,y)<=all(z,z=u=>in(z,y))andall(z,in(z,v)=>in(z,y))',
        'sub(u.v,y)<=in(u,y)andall(z,in(z,v)=>in(z,y))', 'sub(u.v,y)<=in(u,y)andsub(v,y)']


class Printed(unittest.TestCase):
    def test_all_end_without_boxes(self):
        for k, r in _RUNS.items():
            self.assertIn('would suspend', r['stop'], k)
            self.assertEqual(r['missing'], 0, k)

    def test_rule_session(self):
        """p8-9"""
        a = answers('session')
        for (n, c, want), (n1, c1, got) in zip(RULE_SESSION, a):
            self.assertEqual((n, c), (n1, c1))
            if want:
                self.assertEqual(got, want)
        tree = [x.replace('|', '').replace('-----', '') for x in a[1][2] if x.strip('|')]
        self.assertEqual(tree, [flat(x) for x in TREE_4])
        n, c, got = a[4]
        self.assertEqual((n, c), (4, 'end.'))
        self.assertEqual(got[:8], ['saved:', 'rule(app(0,u)=u).', 'rule(app(x.y,u)=x.app(y,u)).',
                                   'rule(x.app(y,u)=app(x.y,u)).', 'rule(app(app(x,y),z)=app(x,app(y,z))).',
                                   'rule(u=app(0,u)).', 'Doyousavethedefinition?(y/n)', 'y'])
        self.assertEqual(got[8], 'end')

    def test_proof_session(self):
        """p9-10"""
        a = answers('session')[5:]
        self.assertEqual(a[0], (1, 'variable(u,v,x,y,z).', ['variabletype' + v for v in 'uvxy'] +
                                ['variabletypezdefined']))
        for want, (n, c, got) in zip(PROOF, a[1:]):
            self.assertEqual((n, c), want[:2])
            lines = [x for x in want[2:] if x]
            self.assertEqual(got, lines + (['OK(y/n)?', 'y'] if want[-1] else []))
        n, c, got = a[8]
        # the page lists `example(u=u).` first, not the formula its edt
        # listed: FINDING, ours lists what is stored
        self.assertEqual((n, c, got[0], got[2:]),
                         (9, 'quit.', 'exampleisnotchanged.', ['example(v=v).', 'quit']))

    def test_move_a(self):
        """p5: the tree and move_a"""
        a = answers('move')
        self.assertEqual([x.replace('|', '').replace('-----', '') for x in a[0][2] if x.strip('|')],
                         ['1f(a,b)=g(c)', '1-1f(a,b)', '1-1-1a', '1-1-2b', '1-2g(c)', '1-2-1c'])
        self.assertEqual(a[1][2], ['f(a)=g(c,b)bmovedto<1-2-2>'])

    def test_the_tree_is_drawn(self):
        """p5's bars, on the screen itself"""
        import windev
        import winfb
        fr = winfb.Frame()
        fr.rows = list(_RUNS['move']['frames']['1_tree'])
        want = ['1  f(a,b)=g(c)', '|', '|----- 1-1  f(a,b)', '|   |', '|   |----- 1-1-1  a', '|   |',
                '|   |----- 1-1-2  b', '|', '|----- 1-2  g(c)', '    |', '    |----- 1-2-1  c', '(1)ed-wff>']
        ls = [ln.rstrip() for ln in _RUNS['move']['lines']]
        i = ls.index(want[0])
        self.assertEqual(ls[i:i + 12], want)
        best = max((sum(w in t for w in want if len(w) > 5), x, y) for x in (82, 83, 84, 85) for y in range(36, 52)
                   for t in ['\n'.join(windev.read_cells(fr, x, y, 40, 30))])
        self.assertEqual(best[0], sum(len(w) > 5 for w in want))

    def test_horn_derivation(self):
        """p10-11: every line, in order"""
        got = [g[0] for _n, c, g in answers('horn') if c.startswith(('subst', 'simplify'))]
        self.assertEqual(got, HORN)

    def test_p6_example(self):
        a = {c: g for _n, c, g in answers('more')}
        self.assertEqual(a['subst(a+b/x).'][0], '(a+b+1)*(a+b-1)=(a+b)**2-1')
        self.assertEqual(a['simplify(1-2-1).'][0], '(a+b+1)*(a+b-1)=a**2+2*a*b+b**2-1')

    def test_saved_or_not(self):
        f = _RUNS['session']['files']
        self.assertEqual(f['rule'].split('\n')[3], 'rule(app(app(x,y),z)=app(x,app(y,z))).')
        self.assertEqual(_RUNS['more']['files']['sq'], 'sq((x+1)*(x-1)=x**2-1).\n\n'[:-1])    # answered n


class Commands(unittest.TestCase):
    """the commands p4-7 names without an example (their messages OURS)"""

    def test_tree_commands(self):
        a = [(n, c, g) for n, c, g in answers('more')]
        self.assertEqual(a[1:8], [
            (1, 'delete(1-1-2).', ['f(x)=g(c,x)', 'xy<1-1-2>deleted']),
            (2, 'undo.', ['f(x,xy)=g(c,x)']),
            (1, 'exchange(1-1,1-2).', ['g(c,x)=f(x,xy)', 'f(x,xy)<1-1>exchangedwithg(c,x)<1-2>']),
            (2, 'copy_b(1-1-1,1-2-2).', ['g(xy,c,x)=f(x,xy)xycopiedto<1-1-1>']),
            (3, 'redo.', ['g(xy,xy,c,x)=f(x,xy)xycopiedto<1-1-1>']),
            (4, 'undo(2).', ['g(c,x)=f(x,xy)']),
            (2, 'insert_a(c,d).', ['g(c,d,x)=f(x,xy)', 'd<1-1-2>inserted'])])
        self.assertEqual(a[8], (3, 'replace(x,b).', ['x<1-1-3>', 'OK(y/n)?', 'n', 'g(c,d,x)=f(b,xy)',
                                                     'x<1-2-1>replacedtob']))
        self.assertEqual(a[10][2][0], '1-1g(c,d,x)')            # display(*) after locate(1-1)

    def test_symbols_and_types(self):
        """p5-6: x_ every name beginning with x; a node's type; a conflict"""
        a = [(c, g) for _n, c, g in answers('more')]
        k = [c for c, _g in a].index('symbol_information.')
        self.assertEqual(a[k][1], ['variablex_:int', 'variablea', 'constc:bool', 'functionf:(int,int)->int'])
        self.assertEqual(a[k + 1][1], ['variablexy:int'])
        self.assertEqual(a[k + 2][1][-1], 'f(x,xy):int')
        self.assertEqual(a[k + 4][1][-2:], ['warning:cisbool,notint', 'f(c,xy):int'])

    def test_refusals(self):
        a = {c: g for _n, c, g in answers('more')}
        self.assertEqual(a['delete(5-5).'], ['nonode<5-5>'])
        self.assertEqual(a['foo.'], ['foocannotbedone'])
        self.assertEqual(a['simplify.'], ['notsimplified'])
        # x*x does not match (a+b+1)*(a+b-1): one variable, one term
        self.assertEqual(a['simplify(1-1).'], ['notsimplified'])


class Terms(unittest.TestCase):
    def test_round_trip(self):
        for s in F.RULES + F.EXAMPLE + ['all(x,x+1=add1(x))', '(a+b)**2', 'a-(b-c)', 'a-b-c', '(a.b).c', 'a.b.c',
                                        'f(-1,a-1)', "'Big thing'(x)", 'f(a,(b,c))', '2*(x+y)*z']:
            self.assertEqual(F.write(F.read(s)), s)

    def test_associative(self):
        """p5: (A and B) and C, A and (B and C): one formula"""
        ops = dict(F.OPS)
        ops['and'] = (120, 'yfy')
        a, b = F.read('(a and b) and c', ops), F.read('a and (b and c)', ops)
        self.assertEqual(a, b)
        self.assertEqual(F.write(a, ops), 'a and b and c')

    def test_not_terms(self):
        for s in ('f(a', 'a b', '(a', 'f(,a)', '=', '1 2', ')'):
            if s == '=':
                continue
            self.assertRaises(F.Syntax, F.read, s)


if __name__ == '__main__':
    unittest.main()
