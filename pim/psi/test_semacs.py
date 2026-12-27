#!/usr/bin/env python3
"""SEMACS (RCN-semacs), rebuilt from TM-784 and TM-639: psi/semacs/*.esp,
driven by psi/semacs.py on the Pmacs stand-in.

Oracles.  PRINTED: the figures and worked examples of TM-784 (page numbers
printed ones) and TM-639, read on the page images.  A layout of p16, p23,
p28 and p31 is compared without its blanks inside a line, where the
printed copies differ among themselves; the screens' (Figs. 4-2, 4-8, 5-1)
exactly.  DERIVED: random programs parsed, laid out and parsed again.

    python3 -I psi/test_semacs.py        (about 25 s)

Injections, OBSERVED: tools/injections/semacs.json.
"""
import os
import random
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import semacs as S  # noqa: E402

# Fig. 4-5 (p23)
FIG45 = 'read B;if A>B then C:=A else (C:=B;write B);$statement'
FIG42 = ('a \n   (b \n       (c \n           (d \n               (e \n'
         '               ) \n           ) \n       ) \n   )').replace(' \n', '\n')


def flat(t):
    """without blanks, line ends one blank"""
    return ' '.join(''.join(ln.split()) for ln in t.split('\n')) if t is not None else None


def tight(t):
    return ''.join(t.split())


class Base(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.a = S.Alone()
        for g in S.GRAMMARS:
            cls.a.generate(g)


class Grammar(Base):
    def test_compiles(self):
        self.assertEqual(self.a.failed, {})
        self.assertEqual(self.a.refusals, [])

    def test_made_files(self):
        """p18: Grammar.ldt and Grammar.gid are made"""
        self.assertEqual(self.a.generate('test'), 'test.ldt and test.gid made')
        self.assertEqual(self.a.generate('none'), 'No grammar file: %s>none.grm' % S.GRM)

    def rules(self, txt):
        import kl0 as K
        r = self.a.call('parser_generator', 'rules', S.term(S.codes(txt)), K.Var(), K.Var())
        m = K.deref(r[2])
        import simpos_fs as FS
        return S.value(r[1]), m.name if isinstance(m, K.Atom) else FS.text_of(m.codes())

    def test_notation(self):
        """p13, p15: what a definition says, and the mistakes named there"""
        good = 'top_category::=function.\nfunction::=functor,[\'(\',l,\')\'].\nfunctor::=t(name).\nl::=list(function,\',\').'
        rules, m = self.rules(good)
        self.assertEqual(m, 'ok')
        self.assertEqual(rules[1], ('function', [[('c', 'functor'), ('o', [('s', '('), ('c', 'l'), ('s', ')')])]]))
        self.assertEqual(rules[3], ('l', [('list', ('c', 'function'), ('s', ','))]))
        # Fig. 3-3: a list beside other elements
        self.assertEqual(self.rules(good.replace("'(',l,", "'(',list(function,','),"))[1], 'Illegal definition: function')
        self.assertEqual(self.rules(good.replace('functor::=t(name).', ''))[1], 'Undefined category: functor')
        self.assertEqual(self.rules(good.replace('top_category', 'top'))[1], 'No top_category')

    def test_tree(self):
        """Fig. 3-2 (p14): `if x=0 then y:=0 else y:=1`"""
        def up(kind, v, *cats):
            n = ('t', kind, v)
            for c in cats:
                n = ('n', c, [n], 'off')
            return n
        x = ('expr0', 'expr1', 'expr')

        def put(v):
            return ('n', 'statement', [('t', 'name', 'y'), ('k', ':='), up('integer', v, *x)], 'off')
        want = ('n', 'statement', [
            ('k', 'if'), ('n', 'test', [up('name', 'x', *x), ('n', 'c_op', [('k', '=')], 'off'), up('integer', '0', *x)], 'off'),
            ('k', 'then'), put('0'), ('n', 'optional', [('k', 'else'), put('1')], 'off')], 'off')
        self.assertEqual(self.a.parse('example', ('c', 'statement'), 'if x=0 then y:=0 else y:=1'), want)

    def test_refused(self):
        for s, t in (('statement', 'if x then y:=0'), ('statement', 'read then'), ('statement', 'iff x=0 then y:=0'), ('statement', 'readx'),
                     ('statement', 'y:=0 y'), ('expr', '1+'), ('expr', '')):
            self.assertIsNone(self.a.parse('example', ('c', s), t), t)

    def test_nearest_if(self):
        n = self.a.parse('example', ('c', 'statement'), 'if a>1 then if b>2 then read c else read d')
        self.assertEqual(len(n[2]), 4)
        self.assertEqual(n[2][3][2][4][1], 'optional')

    def test_left_recursion(self):
        n = self.a.parse('example', ('c', 'expr'), '1-2-3')
        self.assertEqual((len(n[2][0][2]), n[2][2]), (3, ('n', 'expr1', [('n', 'expr0', [('t', 'integer', '3')], 'off')], 'off')))


class Layout(Base):
    def shown(self, g, cat, txt):
        return self.a.show(g, self.a.parse(g, ('c', cat), txt))[0]

    def test_figure_4_2(self):
        self.assertEqual(self.shown('test', 'function', 'a(b(c(d(e))))'), FIG42)
        self.assertEqual(self.shown('test', 'function', 'a(a1,a2,a3,a4)'), 'a\n   (a1 ,a2 ,a3 ,a4\n   )')      # Fig. 4-9

    def test_page_16(self):
        """the layout the printed .ppi is for: lines and indents"""
        want = 'read B;\nif A>B\n  then C:=A\n  else C:=B'
        got = self.shown('example', 'program', 'read B;if A>B then C:=A else C:=B')
        self.assertEqual([len(x) - len(x.lstrip()) for x in got.split('\n')], [0, 0, 2, 2])
        self.assertEqual(flat(got), flat(want))

    def test_keywords(self):
        """Table 3-1 (p17), on a grammar of its own"""
        import espc
        import txtstrct
        k = 0
        for info, want in (('{l, list1}', 'a x b+\na y b'), ('{l, list3}', 'a x b\n+a y b'), ('{l, dum}', 'a x b +a y b')):
            for tab, gap in (('dum', ' '), ('tab(3)', '   '), ('nltab(2)', '\n  ')):
                k += 1
                g = 'tab%d' % k
                txtstrct.put_file(self.a.m, S.GRM, g + '.grm', "top_category::=l.\nl::=list(e,'+').\ne::='a',t(name),'b'.\n")
                self.assertIn('made', self.a.generate(g))
                d, bad = espc.parse_text('class pp_information_for_%s has\n:pp_info(_, C, I) :- i(C, I);\nlocal\n'
                                         'i(top_category, [%s]);\ni(e, [{s(a), dum}, {t(name), %s}]);\nend.\n' % (g, info, tab), g)
                self.assertFalse(bad)
                for t in espc.compile_classes(d, S.PACKAGE)[0]:
                    self.a.m.lib.add(t)
                r = self.shown(g, 'l', 'a x b+a y b')
                if gap[0] != '\n':
                    self.assertEqual(r, re.sub(r'a (?=[xy])', 'a' + gap, want), (info, tab))
                else:
                    # two in from where the category began
                    y = {'{l, list1}': 'b+\na\n  y b', '{l, list3}': 'b\n+a\n   y b', '{l, dum}': 'b +a\n         y b'}[info]
                    self.assertEqual(r, 'a\n  x ' + y)

    def test_round_trip(self):
        r = random.Random(784)

        def expr(d):
            k = r.randrange(6) if d else r.randrange(2)
            if k < 2:
                return r.choice(['a', 'B', '10', 'n1'])
            return '(%s)' % expr(d - 1) if k == 2 else expr(d - 1) + r.choice('+-*/') + expr(d - 1)

        def st(d):
            k = r.randrange(7) if d else r.randrange(3)
            if k < 3:
                return r.choice(['read x', 'write y', 'z:=' + expr(2)])
            t = expr(1) + r.choice('=><') + expr(1)
            return ('if %s then %s' % (t, st(d - 1)) if k == 3 else 'if %s then %s else %s' % (t, '(%s)' % st(d - 1), st(d - 1))
                    if k == 4 else 'while %s do %s' % (t, st(d - 1)) if k == 5 else '(%s;%s)' % (st(d - 1), st(d - 1)))
        for _ in range(25):
            txt = ';'.join(st(2) for _ in range(r.randrange(1, 4)))
            n = self.a.parse('example', ('c', 'program'), txt)
            self.assertIsNotNone(n, txt)
            got = self.a.show('example', n)[0]
            self.assertEqual(tight(got), tight(txt))
            self.assertEqual(self.a.parse('example', ('c', 'program'), got), n)


class Editing(unittest.TestCase):
    maxDiff = None

    def start(self, txt=FIG45, grammar='example', top=''):
        e = S.Editor()
        e.type(txt)
        mode = e.do('C-x C-p', '%s\r%s\r' % (grammar, top))[0]
        self.assertEqual(mode, 'structure')
        return e

    def area(self, e, *keys):
        """to the area `C :=A` of Fig. 4-5, then KEYS -> the area"""
        for k in ('C-a', 'C-n', 'C-f', '4') + keys:
            r = e.do(k)
        return r

    def test_moves(self):
        """p23-24, the table (a)-(i)"""
        e = self.start()
        whole = 'if A > B then C :=A else (C :=B; write B)'
        for k, want in (('C-a', 'read B;' + whole + ';$statement'), ('C-p', whole), ('C-n', 'C'), ('M-n', 'A'),
                        ('C-b', 'then'), ('C-f', 'else (C :=B; write B)'), ('M-b', 'if'),
                        ('M-f', 'else (C :=B; write B)'), ('1', 'C'), ('2', ':='), ('3', 'A')):
            self.assertEqual(tight(self.area(e, k)[2]), tight(want), k)
        self.assertEqual(self.area(e, '1', 'C-n')[2], 'C')              # no way: the area stays (p23)
        self.assertEqual(self.area(e, '1', 'C-b')[2], 'C')
        self.assertEqual(self.area(e, '5')[2], 'C :=A')

    def test_kill_and_yank(self):
        """p26: where a killed `A` can go"""
        e = self.start()
        self.assertEqual(self.area(e, 'C-w')[1:3], ('read B;\nif A >B\n  then $statement\n  else (C :=B ;write B );\n$statement',
                                                     '$statement'))
        self.assertEqual(self.area(e, 'C-y')[2], 'C :=A')
        self.area(e, '3', 'M-w')                                        # the tree expr, expr1, expr0, t(A)
        for keys, ok in ((('C-p', '1'), False), (('C-p', '2'), False), (('C-p', '5', '2'), False),
                         (('C-p', '2', '3'), True), (('C-p', '2', '1'), True), (('1',), False)):
            before = self.area(e, *keys)[1]
            after = self.area(e, *keys, 'C-y')[1]
            want = before.replace('A >B', 'A >A') if keys[-1] == '3' else before
            self.assertEqual(after, want if ok else before, keys)
            if ok:
                self.area(e, *keys)
                self.assertEqual(e.do('C-d')[2], '$expr')
                self.assertEqual(e.do('C-y')[2], 'A')

    def test_optional_goes(self):
        """p26: a killed optional part leaves nothing and is not kept"""
        e = self.start()
        r = self.area(e, 'C-f', 'C-w')
        self.assertEqual(tight(r[1]), 'readB;ifA>BthenC:=A;$statement')
        self.assertEqual(tight(r[2]), 'ifA>BthenC:=A')
        self.assertEqual(e.do('C-y')[1], r[1])

    def test_yank_in_a_list(self):
        """p26: beside an element of a list, as its elder brother; and
        meta-yank-area (p27)"""
        e = self.start('read a;read b;read c')
        e.do('C-n')
        e.do('M-w')
        e.do('C-f')
        e.do('M-w')
        r = e.do('C-f')
        self.assertEqual(e.do('M-y')[1], r[1])                          # not after a yank
        r = e.do('C-y')
        self.assertEqual((tight(r[1]), r[2]), ('reada;readb;readb;readc', 'read b'))
        r = e.do('M-y')
        self.assertEqual((tight(r[1]), r[2]), ('reada;readb;reada;readc', 'read a'))
        self.assertEqual(tight(e.do('M-y')[1]), 'reada;readb;reada;readc')
        e.do('C-y')
        r = e.do('C-f')
        self.assertEqual(e.do('M-y')[1], r[1])                          # nor after a move

    def test_lists(self):
        """p30, both examples, and delete-area-element"""
        e = self.start()
        self.assertEqual(tight(self.area(e, 'C-f', '2', '2')[2]), 'C:=B;writeB')
        r = e.do('C-x f')
        self.assertEqual((r[2], tight(r[1])), ('$statement', 'readB;ifA>BthenC:=Aelse(C:=B;writeB;$statement);$statement'))
        self.assertEqual(tight(e.do('C-x C-d')[1]), tight(FIG45))
        self.area(e, 'C-f', '2', '2')
        r = e.do('C-x b')
        self.assertEqual((r[2], tight(r[1])), ('$statement', 'readB;ifA>BthenC:=Aelse($statement;C:=B;writeB);$statement'))
        for _ in range(2):
            r = e.do('C-x C-d')
        self.assertIn('(write B )', r[1])

    def test_replace(self):
        """p28 (a)-(f), printed, and the way back; TM-639 Fig. 2.2-3"""
        e = self.start()
        e.do('M-n')
        for want in ('write B', 'C := B', '(C := B ; write B)', 'C := A', 'if A > B then C :=A else ( C :=B ; write B )', 'read B'):
            self.assertEqual(tight(e.do('/')[2]), tight(want))
        self.assertEqual(e.do('C-x r')[2], '$statement')
        for want in ('read B', 'if A > B then C :=A else ( C :=B ; write B )', 'C := A'):       # from the beginning (p29)
            self.assertEqual(tight(e.do('M-/')[2]), tight(want))
        e = self.start('if n>10 then n:=n+1 else $statement')
        e.do('M-n')
        e.do('M-n')
        self.assertEqual(tight(e.do('/')[2]), 'n:=n+1')
        self.assertEqual(tight(e.do('/')[2]), 'ifn>10thenn:=n+1elsen:=n+1')

    def test_holophrast(self):
        """p31 (a)-(c)"""
        e = self.start()
        self.area(e, 'C-p')
        self.assertEqual(e.do('C-h')[2], '$$statement')
        self.assertEqual(' '.join(e.do('C-e')[2].split()), 'if $$test then $$statement $$optional')
        self.assertEqual(tight(e.do('C-x C-u')[2]), 'ifA>BthenC:=Aelse(C:=B;writeB)')
        r = e.do('C-x C-h', '1\r')
        self.assertEqual(' '.join(r[2].split()), 'if $$test then $$statement $$optional')
        self.assertEqual(tight(e.do('C-x C-t')[1]), tight(FIG45))       # string mode shows it all

    def test_search(self):
        """p28-29"""
        e = self.start()
        e.do('C-a')
        self.assertEqual(e.do('s', 'expr\r')[2:], ('A', 'category>expr'))
        self.assertEqual([e.do('s')[2] for _ in range(3)], ['B', 'A', 'B'])     # the same category, no prompt
        self.assertEqual(e.do('r')[2], 'A')
        self.assertEqual(e.do('M-s', 'optional\r')[2], 'else (C :=B ;write B )')
        self.assertEqual(tight(e.do('M-r')[2]), tight(FIG45))
        self.assertEqual(e.do('s', '\r')[2], 'else (C :=B ;write B )')          # RETURN: the latest one
        e.do('C-a')
        e.do('C-n')
        self.assertEqual(e.do('C-s', ['w', 'r', 'i', 'ESC'])[2:], ('write', 'I-search:wri'))
        self.assertEqual(e.do('C-r', [':', '=', 'C-r', 'ESC'])[2:], (':=', 'Reverse I-search::='))
        self.assertEqual(e.do('C-p')[2], 'C :=A')

    def test_modes(self):
        """p20-21; TM-639 Fig. 2.2-1: only the box goes back to the tree"""
        e = self.start('if n>10 then n:=m')
        e.do('C-n')
        r = e.do('C-f')
        self.assertEqual(r[2], 'n >10')
        r = e.do('C-x C-t')
        self.assertEqual((r[0], r[2]), ('string', 'n >10'))
        e.type('n>1000 ')
        for _ in range(5):
            e.do('C-d')
        e.do('C-e')
        e.do('C-n')
        e.type(';read z')                                              # outside the box: lost (p21)
        r = e.do('C-x C-p')
        self.assertEqual((r[0], tight(r[1]), r[2]), ('structure', 'ifn>1000thenn:=m', 'n >1000'))
        r = e.do('t')                                                  # the area emptied
        self.assertEqual((r[0], tight(r[1]), r[2]), ('string', 'ifthenn:=m', ''))
        self.assertEqual(e.do('C-x C-s')[2], 'n >1000')                # without a parse: as it was
        e.do('t')
        e.type('n>>')
        r = e.do('C-x C-p')
        self.assertEqual((r[0], r[3]), ('string', 'Syntax error'))

    def test_first_text_is_cleared(self):
        """p21: C-x C-s on a new text loses it"""
        e = S.Editor(('test',))
        e.type('a(b)')
        self.assertEqual(e.do('C-x C-s', 'test\r\r')[:3], ('structure', '$function', '$function'))

    def test_box_reset(self):
        """p22: the box set again from the mark to the cursor"""
        e = self.start('a(b(c(d(e))))', 'test')
        e.do('C-x C-t')
        for k in ('C-n', 'C-a', 'C-f', 'C-f', 'C-f', 'C-@'):
            e.do(k)
        for _ in range(7):
            e.do('C-n')
        e.do('C-e')
        r = e.do('ESC C-b')
        self.assertTrue(r[2].startswith('(b') and r[2].endswith(')'), r[2])
        self.assertLess(len(r[2]), len(r[1]))

    def test_no_pmacs_in_structure_mode(self):
        """p46: only the listed commands"""
        e = self.start()
        for k in ('q', 'C-k', 'C-x h'):
            self.assertEqual(e.do(k)[3], 'Undefined key', k)
        self.assertEqual(e.do('M-x', 'upcase_region\r')[3], 'Undefined command')
        self.assertEqual(tight(e.state()[1]), tight(FIG45))

    def test_structure_file(self):
        """p36: a structure saved and read again, its mode and area with it;
        a string file opens in string mode"""
        e = self.start('a(a1,a2)', 'test')
        e.do('C-n')
        e.do('C-x C-w', '%s>one\r' % S.HOME)
        e.do('C-x C-t')
        e.do('C-x C-w', '%s>two\r' % S.HOME)
        self.assertEqual(e.do('C-x C-v', '%s>one\r' % S.HOME)[:3], ('structure', 'a\n   (a1 ,a2\n   )', 'a'))
        self.assertEqual(e.do('C-x C-v', '%s>two\r' % S.HOME)[:3], ('string', 'a\n   (a1 ,a2\n   )', None))


class Drive(unittest.TestCase):
    """the program from the Librarian to the tree window (semacs.py plan)"""

    @classmethod
    def setUpClass(cls):
        plan = S.plan()
        cls.sess, cls.stop, cls.frames = S.run(stages=plan)
        cls.half, _stop, _frames = S.run('12_tree_expanded')
        cls.first, _stop, _frames = S.run('10_tree')

    def last(self, sess):
        import kl0 as K
        w = K.deref(sess.m.get_slot(K.ClassRef(S.PACKAGE + '##semacs'), 'last'))
        return w

    def boxes(self, sess):
        import kl0 as K
        ed = K.deref(sess.m.get_slot(self.last(sess), 'editor'))
        t = K.deref(sess.m.get_slot(ed, 'tree_window'))
        v = K.Var()
        sess.m.reset()
        assert next(iter(sess.m.solve_send(t, 'boxes', [v, t])), None)
        out = []
        for _p, (name, depth), _c, _r in S.value(v):
            s = S.text(name)
            out.append((depth, s if len(s) <= 5 else s[:4] + '*'))
        self.rows = [r for _p, _n, _c, r in S.value(v)]                 # half rows
        return out

    def test_ran(self):
        self.assertIn('no process is ready', str(self.stop))
        self.assertEqual(len(self.frames), len(S.plan()))

    def test_figure_5_1(self):
        """Fig. 5-1 (a2 as Fig. 5-7 has it), box by box, by depth"""
        self.assertEqual(self.boxes(self.first), [
            (0, 'func*'), (1, 'func*'), (2, 't(na*'), (3, 'a'), (1, 'opti*'), (2, "'('"), (2, 'argu*'),
            (3, 'func*'), (4, 'func*'), (5, 't(na*'), (6, 'a1'), (3, 'func*'), (4, 'func*'), (5, 't(na*'), (6, 'a2'), (2, "')'")])
        # a box halfway between its first and its last
        self.assertEqual(self.rows, [2, 0, 0, 0, 5, 2, 5, 4, 4, 4, 4, 6, 6, 6, 6, 8])

    def test_figure_5_7(self):
        """(iii), the node expanded; a part not expanded has a `$` (TM-639
        p3), which the figure leaves out"""
        got = [(d, s.replace('$fun*', 'func*')) for d, s in self.boxes(self.half)]
        self.assertEqual(got[7:12], [(3, 'func*'), (4, 'func*'), (4, 'opti*'), (5, "'('"), (5, '$arg*')])
        self.assertEqual(got[12:], [(5, "')'"), (3, 'func*'), (4, 'func*'), (5, 't(na*'), (6, 'a2'), (2, "')'")])

    def test_guided(self):
        """TM-639 Fig. 2.2-2 through the menu of Fig. 4-6; saved, visited in
        another buffer, in structure mode (p36)"""
        import kl0 as K
        m, w = self.sess.m, self.last(self.sess)
        i = K.deref(m.get_slot(w, 'interpreter'))
        b = K.deref(m.get_slot(i, 'buffer'))
        v = K.Var()
        m.reset()
        next(iter(m.solve_send(b, 'text', [v, b])))
        self.assertEqual(S.text(S.value(v)), 'if n >1\n  then while $test do $statement')
        self.assertEqual(S.value(m.get_slot(b, 'kind')), 'structure')

    def test_guide_menu(self):
        import kl0 as K
        a = S.Alone()
        a.generate('example')
        g = a.grammar('example')
        r = a.call('semacs_grammar', 'rule', g, K.Atom('statement'), K.Var())
        import simpos_fs as FS
        got = []
        for alt in S.value(r[2]):
            t = a.call('semacs_guide', 'item_text', S.term(alt), K.Var())
            got.append(FS.text_of(K.deref(t[1]).codes()))
        # Fig. 4-6 prints the first five; '(' program ')' it leaves out
        self.assertEqual(got, ['t(name) s(:=) expr', 's(if) test s(then) statement [s(else) statement]',
                               's(while) test s(do) statement', 's(read) t(name)', 's(write) t(name)', 's(() program s())'])


if __name__ == '__main__':
    unittest.main()
