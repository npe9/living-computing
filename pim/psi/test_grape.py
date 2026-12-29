"""GRAPE (IFS No.29, fuzclust) past the clustering: the whole session to
the objective decision tree and its end (psi/fuzclust.py run --route whole;
owner decision 11 (a), 2026-12-26; psi/readme/fuzclust.md "The later
phases").  psi/test_fuzclust.py has the routes before it.

test_whole_route: the similar attributes, attributes, Extended ISM and AHP
phases driven as their held windows ask (texts, values and clicks OURS),
then 終了.  RUNS-NO-ORACLE for these texts and clicks (the printed
screens of another session: test_grape_printed.py); the
pinned dots are OBSERVED, and the decision tree's numbers are checked
against the arithmetic of the values entered.  The rest are units: the
GRAPE-local average_tree's messages (INTERPOLATED), the held Extended ISM
on the chained pool stand-ins, and each stand-in rule the phases needed.
Only ASCII fragments and counts are pinned.

Injections, OBSERVED 2026-12-26, 42, each caught (python3
tools/inject_run.py tools/injections/grape.json; W = test_whole_route;
put_line_moves_on was first NOT caught, so test_put_line reads the cursor
since):
  oyako_repeated_kept        test_index_contents, test_node_tree, test_oyako_relation, W,
                             test_write_priority
  oyako_bound_pattern        test_node_tree, test_oyako_relation, W, test_write_priority
  ko_index_missing           test_node_tree, W, test_write_priority
  oya_not_set                test_node_tree
  object_not_named           test_node_tree, W
  name_tree_levels_flat      test_name_tree, W
  same_att_contents_empty    test_index_contents, W
  att_contents_empty         test_index_contents, W
  forks_first_first          test_index_contents, W
  forks_without_sub_tree     test_index_contents
  priority_not_composed      W, test_write_priority
  priority_not_rounded       W, test_write_priority
  init_priority_missing      W, test_write_priority
  ahp_end_not_sent           W
  ahp_phase_end_not_sent     W
  ahp_resolves_to_simpos     test_bindings, W
  pools_not_bound            test_bindings, test_cell_units, test_extended_ism,
                             test_point_and_opaque_text, W
  cell_units_not_bound       test_cell_units, test_point_and_opaque_text, W
  font_refit_switch_off      W
  right_button_switch_off    W
  buffer_keeps_pane          test_closed_pmacs_window, W
  font_refit_ignored         test_font_refit, W
  contents_at_bound_list     test_index, W
  remove_at_first_only       test_index, W
  index_tap_key_ignored      test_extended_ism, test_index, W
  hash_put_contents_missing  test_index, W
  monogyny_put_twice         test_index
  set_remove_missing         test_extended_ism, W
  add_before_at_front        test_chained_list, test_chained_set_and_sequence
  chain_last_not_kept        test_chained_list
  remove_same_first_only     test_chained_list
  sequence_unsorted          test_chained_set_and_sequence
  set_keeps_twice            test_chained_set_and_sequence
  dashes_refused             test_dashes, W
  dashes_solid               test_dashes, W
  point_value_inverted       test_point_and_opaque_text
  mouse_r_dropped            test_right_button, W
  put_line_moves_on          test_put_line
  line_feed_to_column_0      test_put_line, W
  text_under_drawings        test_point_and_opaque_text, W
  ln_wrong_scale             test_ln_exp
  exp_no_reduction_square    test_ln_exp, W
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import fuzclust  # noqa: E402

LIMIT = 300      # s for the whole session (15 s, 2026-12-26)

# same_yes re-pinned 2026-12-29 (integration round 5: 148355 -> 149666, +1311,
# the same move as master's 148299 -> 149610): putl/2 writes its newline first
# (docs/simpos/putl_order.md; get_obj.grape:122 putl(Message) then putc(#">"));
# every other count is cloud/trtm-read's, unchanged by the merge
DOTS = {'same_1': 149860, 'same_1_next': 151772, 'same_2': 152843, 'same_2_next': 147322,
        'same_yes': 149666, 'att': 154980, 'att_1': 155810, 'att_1_next': 155728, 'att_2': 158251,
        'att_3': 159904, 'att_4': 160413, 'att_2_next': 151631, 'att_yes': 141628, 'ism': 148880,
        'ism_1a': 146673, 'ism_1b': 147837, 'ism_drop': 152656, 'ism_drop_do': 148584,
        'ism_2a': 149971, 'ism_dep': 154702, 'ism_dep_do': 149839, 'ism_2b': 134902,
        'ahp': 160321, 'pair_1': 160990, 'name_1': 159049, 'table_1': 161603, 'bar_1': 180059,
        'value_1': 181928, 'weights_1': 165699, 'close_1': 160798, 'all_weights': 160865,
        'ahp_1_end': 161694, 'pair_2': 161644, 'table_2': 162569, 'bar_2': 175806,
        'value_2': 177675, 'weights_2': 166014, 'close_2': 161045, 'decision': 147879,
        'end_all': 147680}


def live(grape=True):
    import simpos_live as SL
    sess = SL.Session(SL.Screen(None))
    sess.m.reset()
    if grape:
        fuzclust.install(sess.m)
    return sess.m


def term(s):
    import esp_reader
    import kl0 as K
    return esp_reader.Reader(K, esp_reader.tokens(s)).term(1200)


def py(t):
    import kl0 as K
    t = K.deref(t)
    if isinstance(t, K.Cons):
        out = []
        while isinstance(t, K.Cons):
            out.append(py(t.args[0]))
            t = K.deref(t.args[1])
        return out
    if t == K.NIL:
        return []
    if isinstance(t, K.Vec):
        v = tuple(py(a) for a in t.args)
        return v[1:] if len(v) == 3 and v[0] == ',' else v
    if isinstance(t, K.Str):
        return t.text
    if isinstance(t, K.Flt):
        return round(t.value, 4)
    if isinstance(t, K.Atom):
        return t.name
    return t


class Unit(unittest.TestCase):
    def send(self, o, name, *args):
        """the number of solutions (kept to those a caller can see)"""
        return len(list(self.m.solve_send(o, name, list(args) + [o])))

    def once(self, o, name, *args):
        """whether it holds, its first solution kept (the held methods
        leave choices behind; a caller cuts them)"""
        return next((True for _ in self.m.solve_send(o, name, list(args) + [o])), False)

    def ask(self, o, name, *args, last=False):
        """the one answer in the out argument (after ARGS, or before them
        with last)"""
        import kl0 as K
        v = K.Var()
        a = [v] + list(args) if last else list(args) + [v]
        for _ in self.m.solve_send(o, name, a + [o]):
            return K.deref(v)
        self.fail('%s fails' % name)

    def new(self, cid, name='create', *args):
        import kl0 as K
        return self.ask(K.ClassRef(cid), name, *args, last=True)

    def dots(self):
        import windev
        return sum(bin(v).count('1') for v in windev.device(self.m).frame.rows)

    def window(self, cid, *opts):
        import kl0 as K
        t = K.NIL
        for o in reversed(opts):
            t = K.Cons(term(o) if isinstance(o, str) else o, t)
        ((_o, w),) = K.call_class_method(self.m, cid, 'create', [t, K.Var()])
        return w


class Session(unittest.TestCase):
    def test_whole_route(self):
        p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'fuzclust.py'), 'run',
                            '--report', '--route', 'whole'],
                           capture_output=True, text=True, timeout=LIMIT)
        lines = dict(x.split(': ', 1) for x in p.stdout.splitlines() if ': ' in x)
        # 終了: every GRAPE process has ended, none waits for input
        self.assertEqual(lines.get('stop'), 'would suspend: no process is ready: '
                                            '<simpos##process> has ended', p.stderr[-500:])
        rep = json.loads(lines['report'])
        self.assertEqual(rep['where'], ['<simpos##process> ends @0'])
        own = [n for n, _ in fuzclust.WHOLE[len(fuzclust.SELF):]]
        self.assertEqual(rep['stages'][-len(own):], own)
        self.assertEqual({k: rep['dots'][k] for k in own}, DOTS)
        # the forks' children, and the group's weight of each child in its
        # fork: 4 to 1 for noodles over rice, 4 to 1 for the fork above
        # those two over bread (the values entered on the bar; the first
        # object is the tree's rightmost since 2026-12-28)
        self.assertEqual(rep['decision'], {'0': [[3, 0.2], [2, 0.8]], '2': [[4, 0.8], [5, 0.2]]})


class Tree(Unit):
    # a-b 0.8, c with both 0.3, d 0.0: the cluster of c and of d repeated
    # at every level down to the objects
    ROWS = [[1, .8, .3, 0], [.8, 1, .3, 0], [.3, .3, 1, 0], [0, 0, 0, 1]]
    # (since 2026-12-28 a level's clusters come from the right, as TR-795
    # Fig. 4 and 6 show; test_grape_printed.py)
    LEVELS = [[['d', 'c', 'b', 'a']], [['d'], ['c', 'b', 'a']], [['d'], ['c'], ['b', 'a']],
              [['d'], ['c'], ['b'], ['a']]]

    def setUp(self):
        import kl0 as K
        self.m = live()
        cls = K.ClassRef('user##average_tree')
        v = K.Var()
        self.assertEqual(len(list(self.m.solve_send(cls, 'create_average_tree',
                                                    [K.Str('average'), v, cls]))), 1)
        t = K.deref(v)
        self.assertEqual(self.send(t, 'init_matrix', 4), 1)
        rows = K.NIL
        for r in reversed(self.ROWS):
            row = K.NIL
            for x in reversed(r):
                row = K.Cons(K.Flt.of(x), row)
            rows = K.Cons(row, rows)
        self.assertEqual(self.send(t, 'set_matrix', rows), 1)
        self.assertTrue(self.once(t, 'make_tree', term('["a","b","c","d"]'), K.Str('p')))
        self.t = t

    def made(self):
        rel = self.ask(self.t, 'make_oyako_relation')
        self.assertEqual(self.send(self.t, 'make_node_tree', rel), 1)
        return py(rel)

    def node(self, i):
        import kl0 as K
        v = K.Var()
        got = [K.deref(v) for _ in self.m.solve_send(self.t, 'get_window_node', [v, i, self.t])]
        return got[0] if got else None

    def test_oyako_relation(self):
        # nodes: 0 the root; 1 d, 2 abc; 3 d, 4 c, 5 ab; 6-9 d, c, b, a.
        # 1, 3 and 4 have one child, so 6 and 7 stand for them
        self.assertEqual(self.made(), [(0, [6, 2]), (2, [7, 5]), (5, [8, 9]),
                                       (6, []), (7, []), (8, []), (9, [])])

    def test_node_tree(self):
        self.made()
        n = {i: self.node(i) for i in range(10)}
        self.assertEqual([i for i in n if n[i] is None], [1, 3, 4])
        self.assertEqual({n[i].cid for i in (0, 2, 5, 6)}, {'user##node'})
        self.assertEqual([self.m.get_slot(n[i], 'id') for i in (0, 5, 9)], [0, 5, 9])
        self.assertIs(self.m.get_slot(n[5], 'oya'), n[2])
        ko = self.m.get_slot(self.t, 'ko_index')
        import kl0 as K
        v = K.Var()
        got = [py(v) for _ in self.m.solve_send(ko, 'get_contents_at', [v, 2, ko])]
        self.assertEqual(got, [[7, 5]])
        # the held node.tree get_child_name_list/2: an object has its name
        self.assertEqual(py(self.ask(n[7], 'get_daitaian_name')), 'c')
        self.assertEqual(py(self.ask(n[5], 'get_child_name_list')), [(8, 'b'), (9, 'a')])

    def test_name_tree(self):
        # the levels in fuzzy/4's form, which get_rui.att change_data/3
        # numbers; the names of a cluster in the tree's order
        self.assertEqual(py(self.ask(self.t, 'get_name_tree')), self.LEVELS)

    def test_index_contents(self):
        import kl0 as K
        self.made()
        for i, att in ((2, 'warm'), (2, 'soft'), (5, 'sweet')):
            self.assertTrue(self.once(self.node(i), 'set_same_attribute', K.Str(att), K.Str('psi')))
        self.assertTrue(self.once(self.node(5), 'set_attribute', K.Str('price'), K.Str('low'),
                                  K.Str('high'), K.Str('psi')))
        self.assertEqual(py(self.ask(self.t, 'get_same_att_index_contents')),
                         [('sweet', 5), ('warm', 2), ('soft', 2)])
        self.assertEqual(py(self.ask(self.t, 'get_att_index_contents')), [('price', 5)])
        # only a fork with a sub tree is compared (get_ahp(N) needs one)
        self.assertEqual(py(self.ask(self.t, 'get_fork_node_id')), [])
        for i in (5, 0):
            self.m.set_slot(self.node(i), 'sub_tree', K.Atom('made'))
        self.assertEqual(py(self.ask(self.t, 'get_fork_node_id')), [5, 0])

    def test_write_priority(self):
        import kl0 as K
        self.made()
        self.assertEqual(self.send(self.t, 'init_priority'), 1)
        index = self.m.get_slot(self.t, 'id_priority_list')
        for i, kos in ((0, ((2, .25), (6, .75))), (2, ((5, .5), (7, .5)))):
            li = self.new('simpos##list_index')
            for k, w in kos:
                self.assertEqual(self.send(li, 'add_at', K.Flt.of(w), k), 1)
            self.assertEqual(self.send(index, 'add_at', li, i), 1)
        s = self.new('simpos##stream')
        port = self.ask(K.ClassRef('user##msgport'), 'create_msg_port', s)
        self.assertEqual(self.send(self.t, 'write_priority', port), 1)
        got = []
        while True:
            v = K.Var()
            if not list(self.m.solve_send(s, 'try_to_get', [v, s])):
                break
            got.append(py(v))
        # composed from the root; fork 5 has no list, so its objects none
        self.assertEqual([str(g) for g in got], [
            "('dmng', ('write_priority', %d, '%s'))" % x for x in
            ((0, '100'), (6, '75'), (2, '25'), (7, '13'), (5, '13'))])


class Ism(Unit):
    def tree(self, rules, bottoms='["x"]'):
        import kl0 as K
        cls = K.ClassRef('user##cyclic')
        c = K.Var()
        self.assertEqual(len(list(self.m.solve_send(cls, 'create', [c, term(rules), cls]))), 1)
        c = K.deref(c)
        self.assertEqual(self.send(c, 'go'), 1)
        n, a = K.Var(), K.Var()
        self.assertEqual(self.send(c, 'make_tree', K.Str('top'), term(bottoms), n, a), 1)
        nodes = [(v[0], v[3], v[4]) for v, _k in
                 sorted(py(self.ask(K.deref(n), 'get_contents_with_key')), key=lambda x: x[1])]
        return nodes, [v[:2] for v, _k in py(self.ask(K.deref(a), 'get_contents_with_key'))]

    def test_extended_ism(self):
        # the held Extended ISM (cyclic, trans, froms, uniq_list) on the
        # chained pools: (name, level, kind) and the arcs
        self.m = live()
        self.assertEqual(self.tree('[price]', '["rice","noodles"]'),
                         ([('top', 1, 1), ('price', 2, 1), ('rice', 3, 1), ('noodles', 3, 1)],
                          [(0, 1)]))
        # a dependency: quickness under health, brought to the bottom level
        self.assertEqual(self.tree('[health,quickness,(health:-quickness)]'),
                         ([('top', 1, 1), ('health', 2, 1), ('quickness', 3, 'd'),
                           ('quickness', 4, 1), ('x', 5, 1)], [(0, 1), (1, 2), (2, 3)]))
        # a cycle (a duplicate: eism1's two rules) is one concept
        self.assertEqual(self.tree('[a,b,(a:-b),(b:-a)]'),
                         ([('top', 1, 1), ('a', 2, 1), ('x', 3, 1)], [(0, 1)]))


class Pools(Unit):
    def setUp(self):
        self.m = live(False)

    def contents(self, p):
        return py(self.ask(p, 'get_contents'))

    def test_chained_list(self):
        import kl0 as K
        cls = K.ClassRef('simpos##chained_list')
        v = K.Var()
        self.assertEqual(len(list(self.m.solve_send(cls, 'create', [v, term('[a,b,d]'), cls]))), 1)
        p = K.deref(v)
        # a tap stands at a cell: an insertion before it does not move it
        # (froms.eism add_at_1/6, remove_jouchou/4)
        t = self.ask(p, 'stick_tap')
        self.assertEqual(py(self.ask(t, 'get')), 'a')
        self.assertEqual(self.send(p, 'add_before', K.Atom('n'), 1), 1)
        self.assertEqual(self.contents(p), ['a', 'n', 'b', 'd'])
        self.assertEqual(py(self.ask(t, 'see')), 'b')
        self.assertEqual(self.send(t, 'update', K.Atom('n')), 1)
        self.assertEqual(self.send(p, 'remove_same', K.Atom('n')), 1)
        self.assertEqual(self.contents(p), ['a', 'd'])
        self.assertEqual(py(self.ask(p, 'remove_last')), 'd')
        self.assertEqual(self.send(p, 'add_last', K.Atom('e')), 1)
        self.assertEqual(self.contents(p), ['a', 'e'])
        self.assertEqual(self.send(p, 'remove', K.Atom('z')), 0)
        # the two ends copied are the contents (trans.eism:121-122)
        q = self.new('simpos##chained_list')
        for s in ('first', 'last'):
            self.m.set_slot(q, s, self.m.get_slot(p, s))
        self.assertEqual(self.send(q, 'add', K.Atom('f')), 1)
        self.assertEqual(self.contents(q), ['a', 'e', 'f'])

    def test_chained_set_and_sequence(self):
        for cid, want in (('chained_set', ['c', 'a', 'b']), ('chained_sequence', ['a', 'b', 'c'])):
            p = self.new('simpos##' + cid)
            self.assertEqual(self.send(p, 'add_contents', term('[c,a,b]')), 1)
            self.assertEqual(self.contents(p), want)
        s = self.new('simpos##chained_set')
        self.assertEqual(self.send(s, 'add_contents', term('[c,a,c]')), 1)
        self.assertEqual(self.contents(s), ['c', 'a'])

    def test_index(self):
        import kl0 as K
        for cid in ('hash_index', 'monogyny_hash_index'):
            cls = K.ClassRef('simpos##' + cid)
            v = K.Var()
            list(self.m.solve_send(cls, 'create', [v, 8, cls]))
            h = K.deref(v)
            # one way only, whether the class has its own or hash_index's
            self.assertEqual(self.send(h, 'put_contents_with_key', term('[{a,1},{b,1},{c,2}]')), 1)
            self.assertEqual(py(self.ask(h, 'get_contents_at', 1, last=True)),
                             ['a', 'b'] if cid == 'hash_index' else ['b'])
        cls = K.ClassRef('simpos##hash_index')
        v = K.Var()
        list(self.m.solve_send(cls, 'create', [v, 8, cls]))
        h = K.deref(v)
        self.assertEqual(self.send(h, 'put_contents_with_key', term('[{a,1},{b,1},{c,2}]')), 1)
        # [] asks whether there is none (subtree.tree:189)
        self.assertEqual(self.send(h, 'get_contents_at', K.NIL, 1), 0)
        self.assertEqual(self.send(h, 'get_contents_at', K.NIL, 7), 1)
        # a bound object names the entry (struct.eism:196)
        self.assertEqual(self.send(h, 'remove_at', K.Atom('b'), 1), 1)
        self.assertEqual(self.send(h, 'remove_at', K.Atom('b'), 1), 0)
        self.assertEqual(py(self.ask(h, 'get_contents_at', 1, last=True)), ['a'])
        # the index tap kept to one key (cyclic.eism:509-530)
        li = self.new('simpos##list_index')
        self.assertEqual(self.send(li, 'put_contents_with_key', term('[{p,1},{q,2},{r,1}]')), 1)
        t = self.ask(li, 'stick_index_tap')
        self.assertEqual(self.send(t, 'set_key', 1), 1)
        self.assertEqual([py(self.ask(t, 'get')) for _ in 'pr'], ['p', 'r'])
        self.assertEqual((self.send(t, 'at_end'), py(self.ask(t, 'see_key'))), (1, 1))

    def test_ln_exp(self):
        import math
        import kl0 as K
        c = K.ClassRef('simpos##mathematical_functions')
        for x in (0.25, 1.0, 2.5, 9.0, 81.0):
            r = self.ask(c, 'ln', K.Flt.of(x)).value
            self.assertAlmostEqual(r, math.log(x), 4)
            self.assertAlmostEqual(self.ask(c, 'exp', K.Flt.of(r)).value / x, 1, 4)
        self.assertEqual(self.send(c, 'ln', K.Flt.of(0.0), K.Var()), 0)


class Windows(Unit):
    def font(self, m):
        import kl0 as K
        c = K.ClassRef('simpos##font')
        v = K.Var()
        list(m.solve_send(c, 'create', [K.Str('font:kanji_16.font'), v, c]))
        return K.deref(v)

    def test_closed_pmacs_window(self):
        # tool.graph:421-431: the attribute window taken off, then its
        # buffer reset; the tree under it stays
        import kl0 as K
        self.m = live()
        bg = self.window('simpos##essential_window', '{position,300,100}', '{size,600,500}',
                         '{label_flag,off}')
        self.assertEqual(self.send(bg, 'activate'), 1)
        for y in range(10, 480, 20):
            self.send(bg, 'draw_line', 5, y, 580, y, 1, K.Atom('solid'), K.Atom('set'))
        d0 = self.dots()
        w = self.window('simpos##pmacs_window', '{size,300,200}', '{label_flag,off}')
        for y in (200, 300):
            self.assertEqual(self.send(w, 'set_position', 400, y), 1)
            self.assertEqual(self.send(w, 'activate'), 1)
            self.assertNotEqual(self.dots(), d0)
            self.send(w, 'putf', K.Str('grain'))
            b = self.ask(w, 'current_buffer')
            self.assertEqual(self.send(w, 'deactivate'), 1)
            self.assertEqual(self.send(b, 'reset'), 1)
            self.assertEqual(self.send(w, 'flash'), 1)
            self.assertEqual(self.dots(), d0)

    def test_font_refit(self):
        # window.net:42, 130: 700 x 349 at (0, 595) ends above the status
        # band (y 944) in grape_16 too; without GRAPE's switch it grows
        import kl0 as K
        got = {}
        for sw in ('on', 'off'):
            self.m = live()
            self.m.set_slot(K.ClassRef('simpos##pmacs_window'), 'font_refit', K.Atom(sw))
            w = self.window('simpos##pmacs_window', '{size,700,349}', '{position,0,595}')
            self.send(w, 'set_font', self.font(self.m))
            self.send(w, 'activate')
            p = self.m.get_slot(w, 'pane')
            got[sw] = (self.m.get_slot(p, 'w') <= 700, 595 + self.m.get_slot(p, 'h') <= 944)
        self.assertEqual(got, {'on': (True, True), 'off': (False, False)})

    def table(self):
        import kl0 as K
        w = self.window('user##comp_window', '{size,400,200}', '{position,300,300}')
        self.m.set_slot(w, 'window_font', self.font(self.m))
        self.assertEqual(self.send(w, 'activate'), 1)
        self.set = K.Atom('set')
        return w

    def test_cell_units(self):
        # comp_window's units are its font's cell (hikaku.comp:389); a
        # window without the mixin keeps dots
        import kl0 as K
        self.m = live()
        for w, want in ((self.table(), (16, 16)),
                        (self.window('simpos##essential_window', '{size,100,100}'), (1, 1))):
            x, y = K.Var(), K.Var()
            got = [(K.deref(x), K.deref(y)) for _ in
                   self.m.solve_send(w, 'get_inside_units', [x, y, w])]
            self.assertEqual(got, [want])

    def test_put_line(self):
        # mat_table.comp:236-252: the names two rows apart in column 1
        import kl0 as K
        self.m = live()
        w = self.table()
        self.send(w, 'move_cursor', 1, 3)
        for s in ('rice', 'bread'):
            self.assertEqual(self.send(w, 'put_line', K.Str(s)), 1)
            self.assertEqual(self.m.get_slot(w, 'col'), 1)
            self.send(w, 'write', 10)
            self.send(w, 'write', 10)
        rows = py(self.m.get_slot(w, 'text_rows'))
        # (a letter's JIS code 0x23xx as its ASCII one; the padding the JIS
        # space since 2026-12-26)
        self.assertEqual(sorted((r, bytes(0x20 if x == 0x2121 else x & 0x7f for x in c).decode()) for r, c in rows),
                         [(3, ' rice'), (5, ' bread')])

    def test_point_and_opaque_text(self):
        # get_point_value/4: 1 a dot set (hikaku.comp:146-159); text over a
        # reversed cell replaces it (mat_table.comp:61-64, then dt_write)
        import kl0 as K
        self.m = live()
        w = self.table()
        point = lambda: py(self.ask(w, 'get_point_value', 17, 17))
        self.assertEqual(point(), 0)
        self.send(w, 'draw_filled_rectangle', 16, 16, 80, 16, K.Atom('exclusive_or'))
        self.assertEqual(point(), 1)
        self.send(w, 'move_cursor', 1, 1)
        self.assertEqual(self.send(w, 'write_lines', K.Str('     ')), 1)
        self.assertEqual(point(), 0)

    def test_dashes(self):
        # pieces of the solid line (the lengths OURS); an unknown style
        # is refused still
        import kl0 as K
        self.m = live()
        w = self.table()
        got = {}
        for st in ('solid', 'dotted', 'broken', 'alternate'):
            d = self.dots()
            self.assertEqual(self.send(w, 'draw_line', 10, 60, 10, 119, 1, K.Atom(st), self.set), 1)
            got[st] = self.dots() - d
            self.send(w, 'draw_filled_rectangle', 5, 55, 10, 70, K.Atom('reset'))
            d = self.dots()
            self.send(w, 'draw_rectangle', 20, 60, 60, 60, 1, K.Atom(st), self.set)
            got[st] = (got[st], self.dots() - d)
            self.send(w, 'draw_filled_rectangle', 15, 55, 80, 80, K.Atom('reset'))
        self.assertEqual(got, {'solid': (60, 236), 'dotted': (30, 120), 'broken': (40, 160),
                               'alternate': (44, 168)})
        # a line 2 dots wide: GRAPE's own pieces for broken and alternate
        # (as_graphics.esp: at width 1 celplace's come first)
        got = {}
        for st in ('solid', 'broken', 'alternate'):
            d = self.dots()
            self.assertEqual(self.send(w, 'draw_line', 10, 60, 10, 119, 2, K.Atom(st), self.set), 1)
            got[st] = self.dots() - d
            self.send(w, 'draw_filled_rectangle', 5, 55, 10, 70, K.Atom('reset'))
        self.assertEqual(got, {'solid': 120, 'broken': 80, 'alternate': 84})
        with self.assertRaises(Exception) as e:
            self.send(w, 'draw_line', 10, 60, 10, 119, 1, K.Atom('wavy'), self.set)
        self.assertIn('graphics_refused', str(e.exception))

    def test_right_button(self):
        # draw.graph:531-541: any button but the left takes a node: the
        # right one is a window's input (in every run since cbcdss,
        # 2026-12-27), and under GRAPE's switch the keys go to the window too
        import kl0 as K
        got, keys = {}, {}
        for sw in ('on', 'off'):
            self.m = live()
            self.m.set_slot(K.ClassRef('simpos##basic_window'), 'right_button', K.Atom(sw))
            w = self.window('simpos##essential_window', '{size,100,100}', '{position,300,300}')
            self.send(w, 'activate')
            self.m.set_slot(w, 'key_sticky', 5)
            self.assertEqual(self.send(w, 'right_click', 350, 350), 1)
            v = K.Var()
            b = self.m.get_slot(w, 'buffer')
            got[sw] = [py(v)[2] for _ in self.m.solve_send(b, 'try_to_get', [v, b])]
            keys[sw] = self.m.get_slot(w, 'key_sticky')
        self.assertEqual(got, {'on': ['mouse#r'], 'off': ['mouse#r']})
        self.assertEqual(keys, {'on': 0, 'off': 5})


class Ours(unittest.TestCase):
    def test_bindings(self):
        # the held classes with a stand-in put for a nature they name, and
        # #ahp (cliant.grape:199), which no held member defines
        ts = {t.id: t for t in fuzclust.compile_package()[0]}
        self.assertNotIn('user##ahp', ts)
        self.assertIn('user##ahp', {t.id for t in fuzclust.ours_classes()})
        self.assertEqual(fuzclust.OURS_KNOWN['ahp'], 'user##ahp')
        for c, pairs in fuzclust.POOL_NATURES.items():
            for old, new in pairs.items():
                ids = [str(n) for n in ts['user##' + c].natures]
                self.assertTrue(any(new in n for n in ids), ids)
                self.assertFalse(any(n.endswith('##' + old) for n in ids), ids)


if __name__ == '__main__':
    unittest.main()
