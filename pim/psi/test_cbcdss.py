#!/usr/bin/env python3
"""cbcdss (IFS No.69, ICOT 1992, "An Experimental Circuit Design Support
System") on PIMOS and SIMPOS together (psi/cbcdss.py, 2026-12-27;
psi/readme/cbcdss.md).

Constructs: one test per espc / esplex / writer construct cbcdss needed.
Standins: the SIMPOS classes written for it.  Package: the whole archive.
Sessions: the PSI side fed PIMOS's packets from psi/cbcdss_tapes/ (recorded
by `cbcdss.py live PROMPT.pkl --session NAME --record TAPE`; each packet the
PSI sends is checked against the live run's).  Session analyze has an
oracle: the problem file the analyzer writes from the held Aircon6.a_save
equals the authors' own Aircon6.anal, byte for byte; so do edit's save
(Aircon6.a_save) and build's merge (REF10.case).

CBCDSS_SLOW=1 also replays the session translate, 15 minutes (passed
2026-12-27: Ran 2 tests in 940 s, with test_combine).
CBCDSS_LIVE=PROMPT.pkl (and CBCDSS_SNAP=DIR, the native snapshot) runs the
start session live, PIMOS compiling the 60 .kl1 first (about 1 min).

Injections, OBSERVED (2026-12-27, each planted alone in a private worktree,
put back after; Constructs, Standins and Package run each time, a session
where named; "+ whole" is test_compiles_whole failing too):
  espc.py: the slot object read after the value    test_slot_write_reads_value_first + whole
    a computed cut level ignored                   test_computed_relative_cut
    twice-tested never-bound variables not split   test_never_bound_twice + whole
    split though bound elsewhere                   test_never_bound_elsewhere_kept, _twice
    double_bytes#{} not taken                      test_double_bytes_empty + whole
    row 0x2B's arrows sent as row 0x2A             test_shift_jis_row_2b; test_graphic
  simpos_files.py: kanji inside a name quoted      test_writer_rules, test_analyze
    the functor [] written as a vector             test_writer_rules
    purge/2 takes every name                       test_directory_purge_and_remove
    remove/3 removes nothing                       test_directory_purge_and_remove
  cbcdss.py: the damaged name not repaired         test_files + whole
  cbcdss_simpos.py: a model not installed          test_models_labelled
  hash_set remove/2 keeps the element              test_pools
  double_key_index looks at one key                test_pools
  as_menu: column and position swapped             test_columns (NONE until the
                                                   test added column 0 first)
    item_string(S) ignored                         test_change_item_attributes
    delete_item/2 not looking in columns           test_delete_item_in_column
  basic_window: the right button dropped           test_right_click_read, test_refer
  temporary_menu: the title row not counted        test_temporary_menu_size
  font: a second object for a font made            test_font_once
  window_pane: a view one dot off                  test_canvas_copied, _shrunk
    a shrunk row's last dots win                   test_canvas_shrunk
  as_graphics: a dash 10 dots long                 test_broken_polygon
  standard_io_window: the dotted box's top solid   test_canvas_copied
  esp_reader: class names in ASCII only            test_class_named_in_kanji, test_edit
  librarian_simpos: a kanji class kept under its characters  test_edit
  librarian: an inherited component not found      test_inherited_component_slot, test_edit
    the first of two taken                         test_inherited_component_slot
  as_menu: item_status not kept in the item        test_status_in_item
    an item vector not replaced in a column        test_change_item_vector_in_column
  temporary_menu, labeled_sash: no title given as 0  test_titles_read_back, test_edit
    clear_buffer/1 keeps the answer                test_pop_up_buffer_cleared
  standard_superior_window: read_with_click's two swapped  test_read_with_click
  window_pane: small_check's second row like the third  test_small_check
  basic_window: the superior's buffer not shared   test_inferior_reads_shared_buffer
    a slot named font                              test_font_slot_free
  inferior_io_form: clear/1 forgets the black      test_background_of_an_inferior
  as_standard_io_window: unquote_atom/1 a no-op    test_unquoted_atom_putt
  kl0.py: slot/2 always succeeds                   test_has_slot
  cbcdss.py: the rule network not placed            test_combine
    the diagram files not placed                   test_refer
  ref/native sched.rs: one entry for all priorities
                                    tests/tiny.rs priorities_on_one_pe
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
import cbcdss as C  # noqa: E402
import espc  # noqa: E402
import kl0 as K  # noqa: E402

TAPES = os.path.join(HERE, 'cbcdss_tapes')


def solve(src, method, args, cid='t##t', machine=None):
    """SRC compiled into package t with nothing dropped, failed or refused;
    -> ARGS after METHOD's first solution, or None"""
    defs, nerr = espc.parse_text(src, 'x')
    assert not nerr and not espc.source_refusals(defs, 'x'), espc.source_refusals(defs, 'x')
    ts, failed = espc.compile_classes(defs, 't')
    refused = [r for t in ts for r in t.refusals]
    assert not failed and not refused, (failed, refused)
    lib = K.load_six()
    for t in espc.standins() + C.local_standins() + ts:
        lib.add(t)
    m = K.Machine(lib, max_steps=2000000)
    m.reset()
    if machine is not None:
        machine.append(m)
    for _ in m.solve_send(K.ClassRef(cid), method, list(args) + [K.ClassRef(cid)]):
        return [K.resolve(a) for a in args]
    return None


class Constructs(unittest.TestCase):

    def test_slot_write_reads_value_first(self):
        # ioDevice.esp car_init/1 `(Obj!analyzer)!parent := Obj`
        src = '''class t has
:go(C, X) :- :new(C, O), :new(C, P), O!p := P, h(O, P, X);
local
h(O, P, X) :- (O!p)!q := O, V = P!q, ( V == O, !, X = same ; X = other );
instance attribute p, q;
end.
'''
        src = src.replace('local\n', 'instance attribute p, q;\nlocal\n').replace(
            'instance attribute p, q;\nend', 'end')
        self.assertEqual(solve(src, 'go', [K.Var()]), [K.Atom('same')])

    def test_computed_relative_cut(self):
        # b_w_man.esp home/1 `Home=Obj!home,level(Level),relative_cut_and_fail(
        # Level-Home)`: with Home the level of b, b's alternatives are cut and
        # a's kept; with Home a's own, a's too
        src = '''class t has
:go(C, D, R) :- :new(C, O), a(O, D, R);
instance attribute lev := 0;
local
a(O, D, R) :- level(L), O!lev := L + D, b(O, R);
a(_, _, after_a);
b(O, R) :- c(O, R);
b(_, after_b);
c(O, _) :- H = O!lev, level(L), relative_cut_and_fail(L - H);
c(_, after_c);
end.
'''
        self.assertEqual(solve(src, 'go', [1, K.Var()])[1], K.Atom('after_a'))
        self.assertIsNone(solve(src, 'go', [0, K.Var()]))

    def test_never_bound_twice(self):
        # k_repair.esp one_term_input_/4 `Name \\== [], Name \\== {}` in two
        # alternatives, Name written nowhere else: each test succeeds
        src = '''class t has
:go(C, X, R) :- ( X == 1, Name \\== [], Name \\== {}, !, R = one
                ; X == 2, Name \\== [], Name == a, !, R = two
                ; R = other );
end.
'''
        self.assertEqual([solve(src, 'go', [n, K.Var()])[1].name for n in (1, 2, 3)],
                         ['one', 'other', 'other'])

    def test_never_bound_elsewhere_kept(self):
        # a variable bound later in the clause still refuses
        src = '''class t has
:go(C, R) :- Name \\== [], Name \\== {}, R = Name, Name = a;
end.
'''
        with self.assertRaises(AssertionError):
            solve(src, 'go', [K.Var()])

    def test_double_bytes_empty(self):
        src = 'class t has\n:go(C, S, N) :- S = double_bytes#{}, string(S, N, _);\nend.\n'
        s, n = solve(src, 'go', [K.Var(), K.Var()])
        self.assertEqual((s.codes(), n), ([], 0))

    def test_nature_star_first(self):
        # b_tree.esp:2120 `nature *, sax_tb_as_node_register, ...`
        defs, nerr = espc.parse_text('class t has\nnature\n  *,\n  a,\n  b;\nend.\n', 'x')
        self.assertEqual((nerr, defs[0]['natures']), (0, [('', '*'), ('', 'a'), ('', 'b')]))

    def test_operator_name_as_argument(self):
        # analyzer.esp:63 `:add_operator(OPP,::,xfx,900)`
        src = 'class t has\n:go(C, X) :- X = f(::, -1);\nend.\n'
        x = K.deref(solve(src, 'go', [K.Var()])[0])
        self.assertEqual([K.deref(a) for a in x.args], [K.Atom('f'), K.Atom('::'), -1])

    def test_shift_jis_row_2b(self):
        # b_w_man.esp:499: 0x8640-0x8643 are the PSI's arrows, 0x2b21-24
        raw = b'"\x86\x42", "\x89\xf1\x98\x48"'
        t, enc = espc.esplex.decode(raw)
        self.assertEqual(enc, 'shift_jis+2b')
        self.assertEqual(espc.jis_code(t[1]), 0x2b23)
        self.assertEqual(t[6:8], '回路')
        # an undefined pair of another row is not taken for Shift-JIS
        self.assertEqual(espc.esplex.decode(b'\x85\x9f\xff')[1], 'latin-1')
        import kanji_font
        for c in range(0x2b21, 0x2b25):
            self.assertIn(c, kanji_font.font().records)

    def test_writer_rules(self):
        # KNOWN-PLAINTEXT, the held Aircon6.anal
        import simpos_files as F
        A = K.Atom
        kanji = espc.atom_text('印字信号')
        self.assertEqual(F.unparse(K, A('f11' + kanji)), 'f11' + kanji)
        self.assertEqual(F.unparse(K, K.Vec([A(kanji), A('nil')])), kanji + '(nil)')
        self.assertEqual(F.unparse(K, A(kanji + '=' + kanji)), "'%s=%s'" % (kanji, kanji))
        self.assertEqual(F.unparse(K, K.Vec([K.NIL, K.NIL, K.NIL])), "'[]'([],[])")


class Standins(unittest.TestCase):

    def test_pools(self):
        src = '''class t has
:set(C, L, In, Out, R) :- :create(#hash_set, S, 100), :add(S, a), :add(S, b),
        :add(S, a), :add(S, c), :remove(S, b), :get_contents(S, L),
        :select_member(S, [c, x, a], In), :select_not_member(S, [c, x, a], Out),
        ( :remove(S, b), !, R = yes ; R = no );
:index(C, X, Y, L, R) :- :create(#double_key_index, I, 100),
        :put_at(I, one, 1, 2), :put_at(I, two, 2, 1), :put_at(I, uno, 1, 2),
        :get_at(I, X, 1, 2), :get_at(I, Y, 2, 1), :get_contents(I, L),
        ( :get_at(I, _, 1, 1), !, R = yes ; R = no );
end.
'''
        a = [K.Var() for _ in range(4)]
        self.assertEqual([repr(x) for x in solve(src, 'set', a)], ['[a,c]', '[c,a]', '[x]', 'no'])
        a = [K.Var() for _ in range(4)]
        self.assertEqual([repr(x) for x in solve(src, 'index', a)], ['uno', 'two', '[two,uno]', 'no'])

    def test_font_13_is_the_default(self):
        src = '''class t has
:go(C, A, B, W, H, X, Y, Z) :- F = #font_13, A = F!id, W = F!width, H = F!height,
        :default_font(#bitmap_display, X, Y, Z), B = 0;
end.
'''
        a = [K.Var() for _ in range(7)]
        i, _b, w, h, x, y, z = solve(src, 'go', a)
        self.assertEqual((i, w, h), (x, y, z))

    def test_columns(self):
        # b_ot_win.esp:78 add_item/4, contex.esp:68 retrieve_all_strings/2,
        # data_f_s.esp:89 delete_items/2
        src = '''class t has
:go(C, L, M) :- :create(#standard_popup_multi_column_menu, [items_list([[], []])], W),
        :clear_items(W), :add_items(W, [{"a", common, a, _}, {"c", common, c, _}], 0, 0),
        :add_item(W, {"b", common, b, _}, 1, 0),
        :retrieve_all_strings(W, L), :delete_items(W, [b]), :retrieve_all_strings(W, M);
end.
'''
        l, m = solve(src, 'go', [K.Var(), K.Var()])
        self.assertEqual([[x.text for x in C.items_of(y)] for y in (l, m)], [['a', 'c', 'b'], ['a', 'c']])

    def test_change_item_attributes(self):
        # advise_t.esp:40 and data_flow.esp:1470-1497 `[item_string(S),
        # item_type(T),item_status(on),documentation(D)]`, in a column
        src = '''class t has
:go(C, L, S, T, U) :- :create(#standard_popup_multi_column_menu,
                [items_list([[{"a", common, a, _}], [{"b", common, b, "doc"}]])], W),
        :change_item(W, b, [item_string("new"), item_status(on)]),
        :retrieve_all_strings(W, L), :get_item_status(W, b, S), :retrieve_item(W, b, I),
        vector_element(I, 1, T),
        ( :change_item(W, z, [item_string("no")]), !, U = yes ; U = no );
end.
'''
        l, s, t, u = solve(src, 'go', [K.Var() for _ in range(4)])
        self.assertEqual([x.text for x in C.items_of(l)], ['a', 'new'])
        self.assertEqual((repr(s), repr(t), repr(u)), ('on', 'common', 'no'))

    def test_delete_item_in_column(self):
        # circuit_c.esp:126 `:delete_item(CommandMenu2,modify)`, one item a
        # column: the item gone, its column kept for the others' numbers
        src = '''class t has
:go(C, L, N) :- :create(#standard_popup_multi_column_menu,
                [items_list([[{"a", common, a, _}], [{"b", common, b, _}], [{"c", common, c, _}]])], W),
        :delete_item(W, b), :retrieve_all_strings(W, L), :retrieve_all_items(W, Is), len(Is, N);
local
len([], 0) :- !;
len([_ | R], N) :- len(R, M), N is M + 1;
end.
'''
        strings, n = solve(src, 'go', [K.Var(), K.Var()])
        self.assertEqual(([x.text for x in C.items_of(strings)], n), (['a', 'c'], 3))

    def test_right_click_read(self):
        # circuit.esp:644 reads mouse#r of its view window from the superior
        # window; the dot is the one get_mouse_dot_position/3 then gives
        src = '''class t has
:go(C, D, Same) :- :create(#standard_superior_window, [size(300, 200), %s], S),
        :create(#standard_io_window, [size(100, 100), superior(S), label_flag(off), margin_flag(off),
             border_flag(off), position(50, 60), nature([with_superior_input_buffer])], V),
        :activate(S), :activate(V), :right_click(S, 70, 90), :read(S, W, D),
        ( W == V, !, Same = yes ; Same = no );
end.
''' % self.WINDOW
        self.assertEqual([repr(x) for x in solve(src, 'go', [K.Var(), K.Var()])], ['mouse#r', 'yes'])

    def test_status_in_item(self):
        # data_flow.esp:1429-1450: change_item's item_status read back from
        # the item with retrieve_item/3
        src = '''class t has
:go(C, S, S2) :- :create(#standard_popup_multi_column_menu,
                [items_list([[{"a", common, a, _, off}], [{"b", common, b, _, off}]])], W),
        :change_item(W, b, [item_string("B"), item_status(on)]),
        :retrieve_item(W, b, {_, _, _, _, S}), :retrieve_item(W, a, {_, _, _, _, S2}), :beep(W);
end.
'''
        self.assertEqual([repr(x) for x in solve(src, 'go', [K.Var(), K.Var()])], ['on', 'off'])

    def test_titles_read_back(self):
        # constraint.esp:386 label_check/2 on a pop-up and on a scrolling
        # menu made without a title, then with one
        src = '''class t has
:go(C, A, B, D, E) :- :create(#standard_temporary_menu, [items_list([])], M), :get_title(M, A),
        :set_title(M, "new"), :get_title(M, B),
        :create(#standard_scrolling_menu, [items_list([]), size(100, 100)], N), :get_title(N, D),
        :set_title(N, "sash"), :get_title(N, E);
end.
'''
        self.assertEqual([x.text for x in solve(src, 'go', [K.Var() for _ in range(4)])],
                         ['', 'new', '', 'sash'])

    def test_read_with_click(self):
        # data_flow.esp:1867 reads a menu's item and the button from the
        # superior window
        src = '''class t has
:go(C, D, Code, Same) :- :create(#standard_superior_window, [size(300, 200), %s], S),
        :create(#standard_menu, [size(100, 100), superior(S), label_flag(off), margin_flag(off),
             border_flag(off), position(50, 60), nature([with_superior_input_buffer]),
             items_list([{"one", common, one, _}])], V),
        :activate(S), :activate(V), :left_click(S, 60, 65), :read_with_click(S, W, D, Code),
        ( W == V, !, Same = yes ; Same = no );
end.
''' % self.WINDOW
        self.assertEqual([repr(x) for x in solve(src, 'go', [K.Var() for _ in range(3)])],
                         ['one', 'mouse#l', 'yes'])

    def test_inferior_reads_shared_buffer(self):
        # data_flow.esp:1983 reads the command menu itself, whose nature is
        # with_superior_input_buffer; read_with_click above, the superior
        src = '''class t has
:go(C, D) :- :create(#standard_superior_window, [size(300, 200), %s], S),
        :create(#standard_menu, [size(100, 100), superior(S), label_flag(off), margin_flag(off),
             border_flag(off), position(50, 60), nature([with_superior_input_buffer]),
             items_list([{"one", common, one, _}])], V),
        :activate(S), :activate(V), :left_click(S, 60, 65), :read(V, D);
end.
''' % self.WINDOW
        self.assertEqual([repr(x) for x in solve(src, 'go', [K.Var()])], ['one'])

    def test_font_slot_free(self):
        # b_tree.esp:1597-1674 sax_tb_world: a window class whose own `font`
        # is a name; get_font_name/2 must give it
        src = '''class t has
nature inferior_window, drawer;
:go(C, F, W2) :- :create(#standard_superior_window, [size(300, 200)], S),
        :create(C, [size(100, 100), superior(S), {font, #font_13}], W), F = W!font, W2 = W!width;
end.
class drawer has
instance
attribute font := kanji_16;
end.
'''
        self.assertEqual([repr(x) for x in solve(src, 'go', [K.Var(), K.Var()])], ['kanji_16', '0 (a slot constant)'])

    def test_change_item_vector_in_column(self):
        # br_win.esp:17 `:change_item(Menu,others,{"...",common,exit,_,off})`
        src = '''class t has
:go(C, L) :- :create(#standard_popup_multi_column_menu,
                [items_list([[{"a", common, a, _}], [{"b", common, b, _}]])], W),
        :change_item(W, b, {"new", common, exit, _, off}), :retrieve_all_strings(W, L),
        :retrieve_item(W, exit, _);
end.
'''
        l, = solve(src, 'go', [K.Var()])
        self.assertEqual([x.text for x in C.items_of(l)], ['a', 'new'])

    def test_background_of_an_inferior(self):
        # b_tree.esp:1257 `:background(TitleW, black)`, its inside inverted, a
        # clear/1 after it included
        got = self.drawn(''':create(#standard_superior_window, [size(200, 200), %s], S),
          :create(#standard_io_window, [size(50, 40), superior(S), label_flag(off),
             margin_flag(off), border_flag(off), position(0, 0)], V),
          :activate(S), :activate(V), :background(V, black), :clear(V)''' % self.WINDOW, 0, 0, 60, 50)
        self.assertEqual(sum(r.count('#') for r in got), 50 * 40)

    def test_unquoted_atom_putt(self):
        # data_flow.esp warning/2: `:unquote_atom(MessW), :putt(MessW,'***
        # WARNING ***')` on a window with as_standard_io_window: the same
        # dots as putf/2's of the characters
        def text(body):
            return self.drawn(''':create(#t_window, [size(300, 60), %s], V), :activate(V), %s;
end.
class t_window has nature as_standard_io_window, as_output, basic_window'''
                              % (self.WINDOW, body), 0, 0, 300, 30)
        plain = text(':putf(V, "*** W ***")')
        self.assertEqual(text(":unquote_atom(V), :putt(V, '*** W ***')"), plain)
        self.assertNotEqual(text(":putt(V, '*** W ***')"), plain)

    def test_has_slot(self):
        # b_tree.esp:1706, :2803 `:slot(Font, max_width)`: a font object has
        # it, the class #font_13 has not
        src = '''class t has
instance
attribute a := 0;
end.
class u has
:go(C, A, B, D) :- :new(#t, O), ( :slot(O, a), !, A = yes ; A = no ), ( :slot(O, b), !, B = yes ; B = no ),
        ( :slot(#font_13, max_width), !, D = yes ; D = no );
end.
'''
        self.assertEqual([repr(x) for x in solve(src, 'go', [K.Var() for _ in range(3)], cid='t##u')],
                         ['yes', 'no', 'no'])

    def test_pop_up_buffer_cleared(self):
        # br_win.esp:171-174: an answer left unread is dropped
        src = '''class t has
:go(C, X) :- :create(#standard_temporary_menu, [items_list([{"a", common, a, _}])], M),
        :chosen(M, a), :chosen(M, b), :clear_buffer(M), :chosen(M, c), :read(M, X);
end.
'''
        self.assertEqual([repr(x) for x in solve(src, 'go', [K.Var()])], ['c'])

    def test_small_check(self):
        # data_flow.esp:1861 gakubuchi(FW,17,small_check)
        got = self.drawn(''':create(#standard_io_window, [size(100, 60), %s], V), :activate(V),
          :draw_filled_rectangle(V, 0, 0, 8, 8, 0, small_check, set)''' % self.WINDOW, 0, 0, 100, 60)
        rows = [r for r in got if '##..##' in r or '..##..' in r]
        self.assertEqual(len(rows), 8)
        self.assertEqual([r[3:11] for r in rows], (['##..##..'] * 2 + ['..##..##'] * 2) * 2)

    def test_inherited_component_slot(self):
        # draw_tree.esp:46 `:set_slot(Obj,x_,V)` on its own component, the
        # object function.esp's, which inherits it; of two inherited classes
        # with the name, refused
        src = '''class t has
nature base;
:go(C, X) :- :new(C, O), :put(O, 7), :got(O, X);
end.
class base has
instance
component v;
:put(O, X) :- :set_slot(O, v, X);
:got(O, X) :- :get_slot(O, v, Y), X is Y + O!v;
end.
class two has
nature base, other;
:go(C, X) :- :new(C, O), :put(O, 7), :got(O, X);
end.
class other has
instance
component v;
end.
'''
        self.assertEqual(solve(src, 'go', [K.Var()]), [14])
        with self.assertRaises(K.Refusal):
            solve(src, 'go', [K.Var()], cid='t##two')

    def test_class_named_in_kanji(self):
        # function.esp creClass/3 writes a class named by a function into a
        # buffer and catalogues it: read as one term (made and called in the
        # session edit)
        import mendels_simpos as MS
        name = espc.atom_text('時刻を計る')
        text = 'class %s has\n:a(C);\nend.\nrest.' % name
        t, after = MS.read_one(K, text)
        self.assertEqual((K.resolve(t.args[1]).args[1].name, after), (name, '\nrest.'))

    def test_temporary_menu_size(self):
        # adviser.esp set_size/5 reads and sets a pop-up's size before its items
        src = '''class t has
:go(C, W, H, W2, H2) :- :create(#standard_temporary_menu,
                [title("ab"), items_list([{"abcd", common, a, _}])], M),
        :get_size(M, W, H), :set_size(M, ch(10), 50), :get_size(M, W2, H2);
end.
'''
        self.assertEqual(solve(src, 'go', [K.Var() for _ in range(4)]), [66, 32, 110, 50])

    def drawn(self, body, x, y, w, h):
        """the frame's W x H dots at (X, Y) after BODY (one clause of go/1),
        a list of row strings"""
        import windev
        ms = []
        self.assertIsNotNone(solve('class t has\n:go(C) :- %s;\nend.\n' % body, 'go', [], machine=ms))
        f = windev.device(ms[0]).frame
        return [''.join('#' if f.dot(x + i, y + j) else '.' for i in range(w)) for j in range(h)]

    WINDOW = '''label_flag(off), margin_flag(off), border_flag(off), position(0, 0)'''

    def test_canvas_copied(self):
        # cir_w_man.esp's never-shown 2000 x 2000 window, drawn on (a dotted
        # box, circuit.esp's bp2) and a block of it copied onto an inferior
        # window, circuit.esp copy_draw_data/4 and cir_scroll.esp
        got = self.drawn(''':create(#standard_superior_window, [size(200, 200), %s], S),
          :create(#standard_io_window, [size(100, 100), superior(S), label_flag(off),
             margin_flag(off), border_flag(off), position(0, 0)], V), :set_margin_flag(V, off),
          :create(#standard_io_window, [label_flag(off), margin_flag(off), size(2000, 2000)], W),
          :activate(S), :activate(V),
          :draw_line(W, 1005, 1004, 1300, 1004, 1, solid, set),
          :draw_rectangle(W, 1010, 1010, 40, 30, 2, dotted, set),
          :copy(V, W, 1000, 1000, 0, 0, 100, 100, copy)''' % self.WINDOW, 0, 0, 100, 60)
        self.assertEqual(got[4], '.' * 5 + '#' * 95)
        self.assertEqual(got[10], '.' * 10 + '#.' * 20 + '.' * 50)
        self.assertEqual((got[11], got[20]), ('.' * 100, '.' * 10 + '#' + '.' * 37 + '#' + '.' * 51))
        self.assertEqual(sum(r.count('#') for r in got), 95 + 20 + 20 + 2 * 13)

    def test_canvas_shrunk(self):
        # circuit.esp show_circuit/2: the canvas copied to a second one,
        # made a quarter as wide and half as high by expand/9, and shown
        got = self.drawn(''':create(#standard_io_window, [size(400, 100), %s], W),
          :create(#standard_io_window, [size(400, 100), %s], K),
          :create(#standard_io_window, [size(200, 60), %s], V), :activate(V),
          :draw_line(W, 101, 0, 101, 99, 1, solid, set),
          :draw_line(W, 0, 51, 399, 51, 1, solid, set),
          :copy(K, W, 0, 0, 0, 0, 400, 100, copy),
          :expand(K, 0, 0, 0, 0, 400, 100, 0.25, 0.5),
          :copy(V, K, 0, 0, 0, 0, 150, 60, copy)'''
                         % (self.WINDOW, self.WINDOW, self.WINDOW), 0, 0, 210, 90)
        # the inside begins at (3, 20): the lines at 101 / 4 and 51 / 2
        self.assertEqual([r[3 + 25] for r in got[20:75]], ['#'] * 50 + ['.'] * 5)
        self.assertEqual(got[20 + 25][3:210].count('#'), 100 + 2)
        self.assertEqual(sum(r[3:200].count('#') for r in got[20:75]), 100 + 49)

    def test_broken_polygon(self):
        # advise_t.esp get_type_line/3: a result's box is broken, 4 dots wide
        body = (''':create(#t_window, [size(100, 60), %s], V), :activate(V),
          :draw_polygon(V, [(10, 10), (60, 10), (60, 40), (10, 40), (10, 10)], 1, broken, set)'''
                % self.WINDOW)
        got = self.drawn(body + ''';
end.
class t_window has nature as_graphics, basic_window''', 0, 0, 80, 50)
        # three pieces of the upper side, then the right side's first dot
        self.assertEqual(got[10], '.' * 10 + ('#' * 12 + '.' * 6) * 2 + '#' * 12 + '..#' + '.' * 19)
        self.assertEqual([r[60] for r in got], ['.'] * 10 + ['#'] * 12 + ['.'] * 6 + ['#'] * 12 +
                         ['.'] * 6 + ['.'] * 4)

    def test_font_once(self):
        # circuit.esp get_oneLineSize/6 tells a font by unification: one
        # object a file, whatever its spelling
        import simpos_fs as FS
        lib = K.load_six()
        for t in espc.standins():
            lib.add(t)
        m = K.Machine(lib, max_steps=2000000)
        FS.mount(m)
        import mendels as M
        M.install_fonts(m)
        fs = [K.call_class_method(m, 'simpos##font', 'create', [K.Str(n), K.Var()])[0][1]
              for n in ('font:kanji_16', '>sys>font>kanji_16.font', 'font:test_11')]
        self.assertIs(K.deref(fs[0]), K.deref(fs[1]))
        self.assertIsNot(K.deref(fs[0]), K.deref(fs[2]))

    def test_directory_purge_and_remove(self):
        # analyzer.esp:745-748 :purge(Dir, Name); PIMOS writing a file again
        # (pimos_file remove/2): :remove(Dir, Pathname, _)
        import mendels as M
        import simpos_fs as FS
        import txtstrct
        lib = K.load_six()
        for t in espc.standins():
            lib.add(t)
        m = K.Machine(lib, max_steps=2000000)
        FS.mount(m)
        home = '>sys>user>pmpsi'
        M.install_row_files(m, [('%s>%s' % (home, n), [1]) for n in ('a.dat', 'b.dat', 'a.dat')])
        d = txtstrct.directory(m, home)
        m.set_slot(K.deref(C.items_of(m.get_slot(d, 'entries'))[0].args[1]), 'version', 2)

        def files():
            return sorted((K.deref(e.args[0]).text, m.get_slot(K.deref(e.args[1]), 'version'))
                          for e in C.items_of(m.get_slot(d, 'entries')))
        before = [f for f in files() if f[0] in ('a.dat', 'b.dat')]
        self.assertEqual(before, [('a.dat', 1), ('a.dat', 2), ('b.dat', 1)])
        next(iter(m.solve_send(d, 'purge', [K.Str('b.dat'), d])))
        self.assertEqual([f for f in files() if f in before], before)
        next(iter(m.solve_send(d, 'purge', [K.Str('a.dat'), d])))
        self.assertEqual([f for f in files() if f in before], [('a.dat', 2), ('b.dat', 1)])
        next(iter(m.solve_send(d, 'remove', [K.Str(home + '>a.dat'), K.Var(), d])))
        self.assertEqual([f for f in files() if f in before], [('b.dat', 1)])
        self.assertEqual(list(m.solve_send(d, 'remove', [K.Str(home + '>a.dat'), K.Var(), d])), [])

    def test_models_labelled(self):
        import cbcdss_simpos as S
        mine = {}
        S.install(mine, K)
        self.assertEqual(set(mine), set(S.LABELS))
        for k, v in S.LABELS.items():
            self.assertTrue(v.startswith('INFERENCE'), k)


class Package(unittest.TestCase):

    def test_compiles_whole(self):
        ts, rep = C.compile_esp()
        self.assertEqual(rep['packages'], {'car': 82, 'psc': 4, 'retriever': 7, 'sax': 21})
        self.assertEqual((len(ts), rep['dropped'], rep['failed'], rep['refused'], rep['twice']),
                         (114, [], {}, [], []))

    def test_files(self):
        self.assertEqual(len(C.kl1_files()), 60)
        at = {(d, n) for d, n, _w in C.data_files()}
        self.assertEqual(len(at), 15)
        self.assertIn(('application', 'REF10.case'), at)
        self.assertIn(('system', 'circuit.rule'), at)

    def test_rules_are_the_object_s(self):
        # failN.exe is cut short in the archive; its rules, by failN.exeF's
        # list, begin with circuit.rule's 163, in order: `translation` of
        # circuit.rule is what makes it (psi/readme/cbcdss.md)
        import re
        r = [x.strip() for x in re.findall(r'^\s*rule\(([^,()]+)', C.text('circuit.rule'), re.M)]
        n = [a.strip() for a in re.findall(r'\{rule\(([^)]*)\),node\d+\}', C.text('failN.exeF'))]
        self.assertEqual((len(r), len(n), n[:163] == r), (163, 166, True))


def solutions(tape):
    """the numbers N of the coordinator's lines ＊＊＊　解（N）　＊＊＊ sent to
    the PSI, in their order"""
    out = []
    for e in tape['exchanges']:
        for x in e['to_psi']:
            for n in re.findall(rb'!s!s!s!!2r!J((?:#[0-9])+)!K!!!s', bytes.fromhex(x)):
                out.append(int(n.replace(b'#', b'')))
    return out


def replayed(name):
    stop, psi, left = C.replay(os.path.join(TAPES, name + '.json.gz'))
    return stop, psi, left


class Sessions(unittest.TestCase):

    def ends(self, name):
        """the session replayed to its end: every pick given, no exchange
        left, every process waiting, no glyph missing (agent_rules
        "Fonts")"""
        import winfb
        winfb.MISSING_DRAWS.clear()
        stop, psi, left = replayed(name)
        self.assertEqual(winfb.MISSING_DRAWS, {})
        self.assertIsNone(psi.ended)
        self.assertEqual((psi.actions, left, stop.cause), ([], [], 'would suspend'))
        tape = C.load_tape(os.path.join(TAPES, name + '.json.gz'))
        self.assertEqual(tape['result']['compiled'], 60)
        self.assertEqual([w for _n, w in psi.given], [w for _n, w in tape['result']['given']])
        return psi, tape

    def test_initialize(self):
        # car.doc 3.1, then EXIT: PIMOS back at its prompt
        psi, tape = self.ends('initialize')
        self.assertTrue(tape['result']['window'].endswith('Shell>> '))

    def test_analyze(self):
        # car.doc 3.2: load Aircon6.a_save, create; the ORACLE
        psi, _tape = self.ends('analyze')
        got = C.written_words(psi.m, 'output', 'ours.anal')
        held = {n: w for d, n, w in C.data_files() if d == 'output'}['Aircon6.anal']
        self.assertEqual(len(got), 48912)
        self.assertEqual(got, held)

    def test_retrieve(self):
        # car.doc 3.3: case_mapping done
        _psi, tape = self.ends('retrieve')
        sent = [bytes.fromhex(x) for e in tape['exchanges'] for x in e['to_psi']]
        self.assertTrue(any('remember used time' in C.packet_text(x) for x in sent))

    def test_build(self):
        # car.doc 3.6.3.10 merge_case of the held REF10.case alone: every
        # term read and written again; the ORACLE is the held file itself
        psi, _tape = self.ends('build')
        held = {n: w for d, n, w in C.data_files() if d == 'application'}['REF10.case']
        got = C.written_words(psi.m, 'application', 'ALL.case')
        self.assertEqual(len(got), 109726)
        self.assertEqual(got, held)

    def test_graphic(self):
        # car.doc 3.5: the block diagram data of case REF10's circuit made
        # (create), drawn (monitor, load) and scrolled, a block registered
        # as faulty, the adviser's cause and result entered and saved
        psi, tape = self.ends('graphic')
        self.assertTrue(tape['result']['window'].endswith('Shell>> '))
        (_v, drawn), = C.written(psi.m, 'graphic', 'REF10a.dat')
        self.assertEqual([sum(ln.startswith(k) for ln in drawn.splitlines())
                          for k in ('size(1087,555).', 'block1(', 'block2(', 'line(')], [1, 18, 6, 20])
        (_v, saved), = C.written(psi.m, 'system', 'smeant.dat')
        self.assertIn('delay', saved)

    def test_edit(self):
        # car.doc 3.2.3, each command of the analyzer: `save` right after
        # `load` writes the authors' Aircon6.a_save again (the ORACLE);
        # the function tree's class is made at run time
        # (test_class_named_in_kanji); no change is kept
        psi, tape = self.ends('edit')
        self.assertTrue(tape['result']['window'].endswith('Shell>> '))
        held = {n: w for d, n, w in C.data_files() if d == 'save'}['Aircon6.a_save']
        got = C.written_words(psi.m, 'save', 'saved.a_save')
        self.assertEqual(len(got), 104994)
        self.assertEqual(got, held)

    def test_flow(self):
        # car.doc 3.2.3.3 [2] (2)-(9): the data flow analysed again to its
        # end, five rounds of shared components, a target structure browsed
        psi, tape = self.ends('flow')
        self.assertTrue(tape['result']['window'].endswith('Shell>> '))
        given = [w for _n, w in psi.given]
        self.assertEqual(given.count('pick DO IT'), 5)
        shots = dict(psi.shots)
        self.assertNotEqual(shots['pick_browse'], shots['pick_スクロール'])

    def test_refer(self):
        # car.doc 3.5.3.2 and 3.5.3.4: solution 1's diagram shown, the source
        # case of its block 時計回路 beside it, the reduced view shown
        psi, tape = self.ends('refer')
        self.assertTrue(tape['result']['window'].endswith('Shell>> '))
        shots = dict(psi.shots)
        self.assertIn('pick_hide', shots)
        self.assertNotEqual(shots['pick_hide'], shots['pick_show'])

    def test_named_tape(self):
        # the session `named` recorded live (its replay takes a quarter of an
        # hour): 22 solutions offered, solution 1's diagram file taken
        tape = C.load_tape(os.path.join(TAPES, 'named.json.gz'))
        self.assertEqual((tape['result']['compiled'], tape['result']['ended'], tape['result']['left']),
                         (60, None, 0))
        self.assertTrue(tape['result']['window'].endswith('Shell>> '))
        self.assertEqual(solutions(tape), list(range(1, 23)))

    @unittest.skipUnless(os.environ.get('CBCDSS_SLOW'), 'CBCDSS_SLOW=1: 15 minutes')
    def test_translate(self):
        # car.doc 3.4.3.4 and 3.4.3.7: circuit.rule's 163 rules made KL1
        # modules, compiled by PIMOS and unloaded.  The tape is a second live
        # run; its network equals the kept one, word for word
        psi, tape = self.ends('translate')
        self.assertTrue(tape['result']['window'].endswith('Unload Succeeded\nShell>> '))
        made = [n for n in C.names_in(psi.m, 'system') if n.startswith('circuitnode')]
        self.assertEqual(len(made), 164)
        for _d, n, words in C.network_files():
            self.assertEqual(C.written_words(psi.m, 'system', n), words)

    def test_combine(self):
        # car.doc 3.4: the coordinator on circuit.exe, candidate 1.  Flow 6
        # has no fix in the case base as released, so the program says
        # 解なし, "no solution" (readme "The coordinator")
        psi, tape = self.ends('combine')
        self.assertTrue(tape['result']['window'].endswith('Shell>> '))
        jis = {k.encode('iso2022_jp')[3:-3]: k for k in ('修正知識なし', '解なし')}
        sent = [bytes.fromhex(x) for e in tape['exchanges'] for x in e['to_psi']]
        seen = [jis[k] for x in sent for k in re.findall(b'|'.join(map(re.escape, jis)), x)]
        self.assertIn('修正知識なし', seen)
        self.assertEqual(seen[-1], '解なし')


@unittest.skipUnless(os.environ.get('CBCDSS_LIVE'), 'CBCDSS_LIVE=PROMPT.pkl to run it live')
class Live(unittest.TestCase):

    def test_start(self):
        pkl = os.environ['CBCDSS_LIVE']
        snap = os.environ.get('CBCDSS_SNAP') or os.path.join(os.path.dirname(pkl), 'native-prompt')
        r, psi, pim = C.live(pkl, snap, 'start')
        self.assertEqual(pim.compiled, (60, []))
        self.assertEqual((r['ended'], r['left']), (None, 0))
        self.assertTrue(r['window'].endswith('Shell>> '))


if __name__ == '__main__':
    unittest.main()
