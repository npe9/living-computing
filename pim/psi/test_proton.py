#!/usr/bin/env python3
"""PROTON (RCN-proton), the expert-system tool rebuilt from TR-226, TR-281,
TR-227 and TM-189: psi/proton.py, psi/proton/*.esp, psi/proton/kb/*.kb,
psi/readme/proton.md.  OURS.

    python3 -I psi/test_proton.py        (about 30 s)

1. Printed: the ESP our translator writes for the printed frames and rule
   equals the printed ESP token for token (TR-281 PDF p10-p12: mark_car,
   prototype-of's request_subst, rule r1's rule_bc); every line of the
   printed knowledge source (TR-226 PDF p20 Fig. 6) loads as it is printed.
2. Runs: the farmer program's answer is a shortest one by a breadth-first
   search done here in Python, and its lines are the printed rules' words;
   the frames, relations, attached procedures, interprets, backward, mixed
   and meta sources do what the pages say.
3. Screen: the session from the system menu; TM-189 PDF p9 Fig. 1's menus
   line for line, TR-281 Fig. 6's commands and Fig. 2's query.

Injections: tools/injections/proton.json (re-run by tools/inject_run.py).
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import proton as P  # noqa: E402

_TOOLS = {}


def tool(kb, answers=()):
    """KB loaded and run (one machine each, kept)"""
    key = kb, tuple(answers)
    if key not in _TOOLS:
        t = P.Tool()
        t.names = t.load(P.kb_text(kb + '.kb'))
        t.ok = t.names is not None and t.infer(answers)
        _TOOLS[key] = t
    return _TOOLS[key]


def squeezed(s):
    return re.sub(r'\s+', '', s)


# TR-281 PDF p11, PRINTED (`attribute id, owner:="Mark", color;`)
MARK_CAR = '''class mark_car has
 nature car, te;
 instance
   attribute id, owner:="Mark", color;

   :modify_after_set(Obj, color)
        :- :display(#window, Obj!id, Obj!color);
end.'''
# TR-281 PDF p10, PRINTED; ESP needs the quotes, the page has none
PROTOTYPE_OF = '''class prototype-of has
 nature tr;

 :request_subst(Class, [X,Y])
    :- :refind_rel_first(#wmms,has-prototype,_,[Y,X],_);
end.'''
# TR-281 PDF p12, PRINTED
RULE_BC = ''':rule_bc(Bc_ks_class, r1, [te,goal,_,[[attr,normal]]]) :-
   :fetch_bc(#top_bc, [te,sub_goal_1,[[attr,normal]]]),
   :generate_elm(#wmms,goal,[[attr,normal]]);'''


class Printed(unittest.TestCase):
    def test_mark_car(self):
        self.assertIn(squeezed(MARK_CAR), squeezed(tool('cars').esp()))

    def test_prototype_of(self):
        self.assertIn(squeezed(PROTOTYPE_OF), squeezed(tool('academia').esp()).replace("'", ''))

    def test_rule_bc(self):
        self.assertIn(squeezed(RULE_BC), squeezed(tool('diagnosis', ['100', 'no']).esp()))

    def test_figure_6_loads(self):
        t = tool('farmer_printed')
        self.assertEqual(t.names, ['dilemma_of_farmer'])
        esp = squeezed(t.esp())
        # the pattern after three missing commas, read whole
        self.assertIn("[[level,0],[parent,self],[number,_],[farmer,'bank-1'],[fox,'bank-1'],[goat,'bank-1'],"
                      "[cabbage,'bank-1']]", esp)
        self.assertEqual(t.py(t.call('wmms', 'template', K.Atom('ks'), K.Atom('dilemma_of_farmer'), K.Var(),
                                     K.Var())[0][3])[:2], ('crs', 'fc'))


def shortest():
    """the crossings by breadth-first search: every shortest answer"""
    start, goal = (0, 0, 0, 0), (1, 1, 1, 1)
    paths = [[start]]
    while True:
        done = [p for p in paths if p[-1] == goal]
        if done:
            return done
        new = []
        for p in paths:
            f = p[-1][0]
            for i in range(4):
                if p[-1][i] != f:
                    continue
                s = list(p[-1])
                s[0] = 1 - f
                s[i] = 1 - f
                s = tuple(s)
                if (s[1] == s[2] != s[0]) or (s[2] == s[3] != s[0]) or s in p:
                    continue
                new.append(p + [s])
        paths = new


class Farmer(unittest.TestCase):
    def test_solution(self):
        t = tool('farmer')
        self.assertTrue(t.ok)
        line = t.output()[-1]
        self.assertTrue(line.startswith('Solution / '), line)
        got = [(0, 0, 0, 0)] + [tuple(int(b[-1]) - 1 for b in s.split()) for s in line.split(' / ')[1:]]
        self.assertIn(got, shortest())

    def test_printed_words(self):
        # Fig. 6's strings; "Farmer crosses to " + the bank + "with Fox"
        # (the blank before `with` is ours)
        out = tool('farmer').output()
        self.assertIn('Farmer only crosses to another bank', out)
        self.assertIn('Farmer crosses to bank-2 with Fox', out)

    def test_checks_come_first(self):
        # recency: safe-check and repeat-check are younger than the
        # opposite-sides, so an unsafe hypothesis goes before it is crossed from
        out = tool('farmer').output()
        i = out.index('Farmer crosses to bank-2 with Fox')
        self.assertEqual(out[i + 1], '  not safe: Goat eats Cabbage')

    def test_single_and_counts(self):
        counts = {r: (g, f) for _k, r, g, f in tool('farmer').slot('top_level', 'counts')}
        self.assertEqual(counts['preparation'], (1, 1))
        self.assertEqual(counts['way'][1], 7)
        g, f = counts['farmer-and-cabbage-to-another-bank']
        self.assertGreater(g, f)


class Frames(unittest.TestCase):
    def test_inheritance_default_part_demon(self):
        self.assertEqual(tool('cars').output(),
                         ['7 red', '7 blue', 'Mark owns mark_car_1 with engine_1, cylinders 4'])

    def test_relations(self):
        self.assertEqual(tool('academia').output(), [
            'prototype-of professors_1 professor_1', 'element-of professors_1 jones_1',
            'Dan descends from Cho', 'Dan descends from Ann', 'Cho descends from Ann', 'Ben descends from Ann'])

    def test_infinite_search_is_cut(self):
        # TR-227 PDF p4: two relations each the other's substitution
        t = P.Tool()
        t.load('''te a end. tr p substitution p(X,Y) -- q(Y,X) end. tr q substitution q(X,Y) -- p(Y,X) end.
make(te:a:_#()). ks:k, strategy:do1, type:fc.
loop:: te:a:A#(), tr:p(A, A) ==> {nl, write("found")}.
none:: hit:single, te:a:A#(), not tr:p(A, A) ==> {nl, write("none")}. end.''')
        self.assertTrue(t.infer())
        self.assertEqual(t.output(), ['none'])
        self.assertEqual(t.slot('wmms', 'searches'), [])

    def test_attached_procedures_and_interpret(self):
        # TR-226 Fig. 4: weight = 5 * 2 * 3 * 4 when gotten; the plate
        # lifted by 10 lifts the block on it and the block on that; the
        # substitutions; the restriction refuses the low block
        self.assertEqual(tool('blocks').output(), [
            'steel-block-with-bar_1 weighs 120, its bar steel',
            'block_2 at 0', 'block_1 at 19', 'steel-block-with-bar_1 at 13',
            'block_2 is on plate_1', 'steel-block-with-bar_1 is on plate_1'])

    def test_time_tags(self):
        # TR-226 PDF p6: a modified element's tag is the latest
        t = tool('cars')
        self.assertEqual([c[:2] for c in t.slot('wmms', 'changes')], [(3, 'modify'), (2, 'make'), (2, 'make')])


class Sources(unittest.TestCase):
    def test_backward_with_query(self):
        t = tool('diagnosis', ['100', 'no'])
        self.assertEqual(t.output(), ['the fault: bulb', 'lamp_1 is dark, fault bulb'])
        self.assertEqual(tool('diagnosis', ['50']).output(), ['the fault: supply', 'lamp_1 is dark, fault supply'])

    def test_curtailed(self):
        # TR-281 PDF p9: a backward KS that proves nothing ends the RHS
        self.assertNotIn('not curtailed', tool('diagnosis', ['100', 'no']).output())

    def test_and_tree(self):
        how = tool('diagnosis', ['100', 'no']).report('how')
        i = how.index('te:lamp(state^dark,fault^bulb)  : bad-bulb')
        self.assertEqual(how[i + 1:i + 3], ['   te:goal(attr^normal)  : wm', '   te:bulb(glows^no)  : wm'])
        self.assertEqual(how[-2:], ['te:goal(attr^normal)  : r1', '   te:sub_goal_1(attr^normal)  : wm'])

    def test_meta_order(self):
        h = [n for k, n in reversed(tool('diagnosis', ['100', 'no']).slot('top_level', 'history')) if k == 'ks']
        self.assertEqual(h, ['meta_control', 'proof', 'proof', 'proof', 'report_result'])

    def test_mixed(self):
        t = tool('mixed')
        self.assertEqual(t.output(), ['perhaps a tiger'])
        self.assertEqual(len(t.slot('wmms', 'elements')), 3)

    def test_priority_and_specificity(self):
        # TR-281 PDF p8 Table 2: recency, severity of the LHS, priority
        kb = '''te a attribute x y end. make(te:a:_#(x^1, y^2)).
ks:k, strategy:crs, type:fc.
low:: hit:single, te:a:A#(x^1) ==> {nl, write("low")}.
high:: hit:single, priority:5, te:a:A#(x^1) ==> {nl, write("high")}.
severe:: hit:single, te:a:A#(x^1, y^2) ==> {nl, write("severe")}.
exact:: hit:single, te:a:A#(x^1) ==> {nl, write("last")}. end.'''
        t = P.Tool()
        t.load(kb)
        t.infer()
        self.assertEqual(t.output(), ['severe', 'high', 'low', 'last'])

    def test_exit_and_syntax_error(self):
        t = P.Tool()
        t.load('''te a attribute x end. make(te:a:_#(x^0)).
ks:k, strategy:do1, type:fc, exit:te:a:_#(x^3).
up:: te:a:A#(x^N) ==> {M is N + 1}, modify(te:a:A#(x^M)). end.''')
        t.infer()
        self.assertEqual(len(t.slot('wmms', 'changes')), 4)
        self.assertIsNone(t.load('te a attribute x end. ks:k. r:: te:a A#(x^1) ==> halt. end.'))
        self.assertIn('syntax error near  te : a A', t.message())


# TM-189 PDF p9 Fig. 1, PRINTED: each menu's lines.  The two menus of the
# elements and of hori show three rows of a longer list; the first shows
# `queen: 3`, which the names in the figure itself contradict (kb/chess.kb)
FIG_1 = [
    (['te: 3', 'king: 6'], ['tr: 4', 'hori: 15', 'ver: 21']),
    (['te:king:6', 'king_1[t=9]', 'king_2[t=10]', 'king_3[t=11]'], []),
    (['', 'slot_value', 'relation'], []),
    (['relation: 2', 'hori: 3', 'ver: 10', 'te:king:king_2'], None),
    (['tr:hori: 3', 'hori(king_2,queen_3)[t=33]', 'hori(king_2,queen_5)[t=55]', 'hori(king_2,queen_8)[t=62]',
      'te:king:king_2'], None),
    (['', 'hori(king^[x:5,y:7,value:0],', 'queen^[x:6,y:3,value:11])'], None),
    (['slot_value: 3', 'x=5', 'y=7', 'value=0', 'te:king:king_2'], None),
    (['tr:hori:15', 'hori(king_1,queen_2)[t=13]', 'hori(king_1,queen_5)[t=25]', 'hori(king_2,queen_3)[t=33]'], []),
    (['', 'hori(king^[x:8,y:7,value:0],', 'queen^[x:2,y:7,value:7])'], None),
]
# TR-281 PDF p14 Fig. 6, PRINTED
FIG_6 = ['Next rule', 'Next ks', 'Next goal', 'Next any', 'Skip', 'Terminate', 'No interrupt']
_RUN = {}


def session():
    if not _RUN:
        import winfb
        winfb.MISSING_DRAWS.clear()
        sess, stop, frames = P.run()
        t = P.Tool.__new__(P.Tool)
        t.K, t.m = K, sess.m
        _RUN.update(sess=sess, stop=stop, frames=frames, t=t, missing=dict(winfb.MISSING_DRAWS))
    return _RUN


def screen(stage, x, y, cols, rows):
    """text cells of the frame at STAGE, from the place within 6 dots of
    (X, Y) that reads the most characters"""
    import windev
    import winfb
    fr = winfb.Frame()
    fr.rows = list(session()['frames'][stage])
    reads = [windev.read_cells(fr, xx, yy, cols, rows) for xx in range(x, x + 6) for yy in range(y, y + 6)]
    best = max(reads, key=lambda r: sum(c not in ' ?' for ln in r for c in ln))
    return [ln.rstrip() for ln in best]


class Screen(unittest.TestCase):
    def test_probe_menus_as_printed(self):
        panels = list(reversed(session()['t'].slot('wm_probe', 'panels')))
        for whole, more in FIG_1:
            if more is None:
                self.assertIn(whole, panels)
            else:
                got = [p for p in panels if p[:len(whole)] == whole]
                self.assertTrue(got, whole)
                for ln in more:
                    self.assertIn(ln, got[0])

    def test_inference_window(self):
        text = screen('3_next_rule', 32, 58, 60, 6)
        self.assertEqual([ln.strip() for ln in text][:5], [
            'crs', 'INT>dilemma_of_farmer', 'INT>preparation', 'INT>farmer-and-fox-to-another-bank',
            'INT>goat-eats-cabbage'])

    def test_printed_commands(self):
        self.assertEqual(P.ORDERS[:7], FIG_6)
        with open(os.path.join(P.SRC, 'interface.esp')) as fh:
            src = fh.read()
        at = [src.index('{"%s", string' % c) for c in FIG_6]
        self.assertEqual(at, sorted(at))

    def test_query_window(self):
        # TR-281 PDF p7 Fig. 2: template, `attribute`, `>>` at the slot,
        # its value; the restriction's three lines
        (left, right) = session()['t'].slot('proton_user', 'queries')[1]
        self.assertEqual(left, ['supply', '  attribute', '  >>volts', '        null'])
        self.assertEqual(right, ['volts', '>>', 'restriction', 'type', 'integer', 'cardinal_num', 'single',
                                 'range', '0 .. 240'])

    def test_answers_typed(self):
        out = session()['t'].output()
        self.assertEqual(out[-2:], ['the fault: bulb', 'lamp_1 is dark, fault bulb'])
        self.assertIn('look at king_1', out)

    def test_ends(self):
        r = session()
        self.assertEqual(r['missing'], {})
        self.assertIn('has ended', str(r['stop']))
        self.assertEqual(r['t'].slot('inference_window', 'last'), 0)


if __name__ == '__main__':
    unittest.main()
