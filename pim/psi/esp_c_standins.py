"""Methods the ESP halves of psi/exreps.py (and its neighbours) send to
SIMPOS classes whose stand-ins lack them: ESP text put into this
application's copy of the stand-in (app_link.App.standin_adds), so no
other run changes.  Stand-ins, NOT SIMPOS; each is labelled."""

# standard_io_window: the pool of gett/2 and of putt/2, as pmacs_window.esp's
# (window.md §2.4 "operator pool"; USAGE exreps ntdp92.esp:36-37).
SIO_OPERATORS = """
attribute operators := 0;
% LABEL: INTERPOLATED (selector USAGE exreps ntdp92.esp:36; body OURS, pmacs_window.esp's)
:get_parsing_operator(W, P) :- W!operators \\== 0, !, P = W!operators;
:get_parsing_operator(W, P) :- :create(#operator_pool, P), W!operators := P;
% putt/2, "write a term in ESP syntax" (window.md §2.4; USAGE exreps
% cwio.esp io(2, ..)): the term's text at the cursor, as
% as_standard_io_window.esp's putt/2
% LABEL: INTERPOLATED (selector USAGE; body OURS)
:putt(W, T) :- :create(#standard_io_buffer, B), :putt(B, T), :text_string(B, S), :write_lines(W, S);
% putc/2, "write one character" (Giho 8609 p20, PRINTED; USAGE exreps
% cswio.esp ghc_output/2): the one code written, key#lf a new line
% LABEL: INTERPOLATED (selector PRINTED; body OURS)
:putc(W, C) :- new_string(S, 1, 16), set_string_element(S, 0, C), :write_lines(W, S);
% gett/2, "read a term, terminated by full stop and return" (Giho 8609 p20,
% PRINTED; USAGE exreps cswio.esp io(2, ..)): a line typed, read as
% pmacs_window.esp's gett/2 reads one
% LABEL: RECONSTRUCTED-FROM-MANUAL (Giho 8609 p20; the one line OURS)
:gett(W, T) :- inner(W, I), !, inner_line(I, [], Cs), count(Cs, 0, N), new_string(L, N, 16), fill(Cs, L, 0),
        :create(#standard_io_buffer, B), :putl(B, L), :reread(B), :gett(B, T);
:gett(W, T) :- :getl(W, L), :create(#standard_io_buffer, B), :putl(B, L), :reread(B), :gett(B, T);
"""
# a line typed in a window inside a superior (its form reads and echoes it), OURS
SIO_LINE = [("\nlocal\n", """
local
inner_line(I, Acc, Cs) :- :read(I, C), inner_line(I, C, Acc, Cs);
inner_line(I, 13, Acc, Cs) :- !, :write(I, 10), inner_reversed(Acc, [], Cs);
inner_line(I, C, Acc, Cs) :- integer(C), !, :write(I, C), inner_line(I, [C | Acc], Cs);
inner_line(I, _, Acc, Cs) :- inner_line(I, Acc, Cs);
inner_reversed([], R, R);
inner_reversed([X | Xs], R0, R) :- inner_reversed(Xs, [X | R0], R);
""")]

# standard_io_buffer putf/2: putf/3 with no arguments, as pmacs_window.esp's
# putf/2 (USAGE exreps ntdp92.esp:62 `:putf(B,FromKL1)`, then gett/2: the
# string PIMOS sent, read as a term).
SIOB_PUTF = """
% LABEL: INFERENCE (USAGE exreps ntdp92.esp:62; putf/3 with no arguments, OURS)
:putf(B, F) :- :putf(B, F, []);
"""

# as_standard_io_window: the pool of putt/2 (USAGE exreps pe_wind92.esp:34-37:
# `@` and `\\` added to it).  putt/2 of the stand-in writes with it once asked for.
ASIO_OPERATORS = """
attribute unparsing_operators := 0;
% LABEL: INTERPOLATED (selector USAGE exreps pe_wind92.esp:34; body OURS, pmacs_window.esp's)
:get_unparsing_operator(W, P) :- W!unparsing_operators \\== 0, !, P = W!unparsing_operators;
:get_unparsing_operator(W, P) :- :create(#operator_pool, P), W!unparsing_operators := P;
% background/2 (window.md §2 "background/2": white on black; USAGE exreps
% pe_wind92.esp:41, ntdp92.esp back_ground/2: a PE black while idle)
attribute background := white;
% LABEL: INFERENCE (as as_graphics.esp's background/2, the inside inverted; body OURS)
:background(W, C) :- W!background == C, !;
:background(W, C) :- W!background := C, :redraw(W);
% INTERPOLATED (selector as_output.esp's; body OURS)
% LABEL: OURS
after:draw_text(W) :- W!background == black, !,
        :inside_rectangle(W, X, Y, _, _), :clip_inside(W, _, _, X1, Y1),
        X < X1, Y < Y1, :fill(#bitmap_display, X, Y, X1 - X, Y1 - Y, exclusive_or);
after:draw_text(_);
"""
ASIO_PUTT = [("        :create(#standard_io_buffer, B),\n        ( W!quote_atom",
              "        :create(#standard_io_buffer, B), pool_given(W, B),\n        ( W!quote_atom"),
             ("\nlocal\n", "\nlocal\npool_given(W, B) :- P = W!unparsing_operators, P \\== 0, !, "
              ":set_unparsing_operator(B, P);\npool_given(_, _);\n")]


def class_objects_read(m, package):
    """standard_io_buffer gett/2 reading `#name` as the class object of
    PACKAGE's class `name`, where there is one, in M's own model table.
    exreps sends PIMOS's `#rnd` back in a term (ntt92.kl1 put_pe_window1/5)
    and its ESP half sends a method to what gett/2 read
    (ntdp92.esp:91-104 putpe2/4, `rnd:put_pe2(A,B,C,W_obj)`).
    INFERENCE (HELD-SOURCE use; ESP's own notation for a class object)"""
    import kl0 as K
    key = ('simpos##standard_io_buffer', 'instance', 'gett', 2)
    gett = m.models[key]
    # a buffer with no pool of its own is read by the reader that knows the
    # system operators too (esp_reader.py with a pool, []): PIMOS's text has
    # `!` as an atom (ps.kl1 output_message/2 `tab(1),!,!]`), which the plain
    # reader refuses.  OURS
    pool = m.input_pool
    m.input_pool = lambda b: pool(b) or []

    def read(t):
        t = K.deref(t)
        if isinstance(t, K.Vec):
            a = [K.deref(x) for x in t.args]
            if len(a) == 2 and isinstance(a[0], K.Atom) and a[0].name == '#' and isinstance(a[1], K.Atom):
                cid = '%s##%s' % (package, a[1].name)
                if cid in m.lib.templates:
                    return K.ClassRef(cid)
            return K.Vec([read(x) for x in t.args])
        if isinstance(t, K.Cons):
            return K.Cons(read(t.args[0]), read(t.args[1]))
        return t

    def model(mm):
        out, mm.x[0] = mm.x[0], K.Var()
        got = mm.x[0]
        r = gett(mm)
        if isinstance(K.deref(got), K.Var):
            return r
        return r if mm.unify(out, read(got)) else mm.fail()
    m.models[key] = model

# standard_io_window create/2, no options (USAGE pmonitor scrollpm.esp:9,
# chart.esp:9, whose after-demons then set the position and the size)
SIO_CREATE = [("\n:create(Class, Options, W) :-\n", """
% LABEL: INFERENCE (USAGE pmonitor; create/3 with no options, OURS)
:create(Class, W) :- :create(Class, [], W);
:create(Class, Options, W) :-
""")]

# standard_io_window draw_elliptical_arc/10 with a negative angle: the same
# direction as the angle plus 360 (USAGE pmonitor scroll_bar.esp draw_box:
# the box's right end is the arc -90..90; as_graphics.esp degrees/2 has the
# same reading for MENDELS)
SIO_ARC = [("\n:draw_elliptical_arc(W, CX, CY, RX, RY, A1, A2, Wd, St, Op) :- angles(", """
% LABEL: INFERENCE (USAGE pmonitor; body OURS)
:draw_elliptical_arc(W, CX, CY, RX, RY, A1, A2, Wd, St, Op) :- integer(A1), A1 < 0, A1 >= -360, !,
        :draw_elliptical_arc(W, CX, CY, RX, RY, A1 + 180 + 180, A2, Wd, St, Op);
:draw_elliptical_arc(W, CX, CY, RX, RY, A1, A2, Wd, St, Op) :- angles(""")]

# as_menu: a menu longer than its window scrolled.  That scrolling menus
# hold more items than they show is PROSE (window.md 2.9, IPSJ 36239 p4)
# and USAGE (pmonitor's Method window, ten items in six lines, Doc/
# PM_init.ps); no held page says what the user does to scroll one.  OURS:
# the right button shows the next page of items, after the last page the
# first again (TM-125 p12 names with_mouse_scroll "by the click of mouse
# buttons").
MENU_SCROLL = [("attribute menu := yes, item_status := [];",
                "attribute menu := yes, item_status := [], first_item := 0;"),
               ("""        layout(Cs, Cw, Iw, Ws),
        one(Cs, One),
        :clip_inside(W, _, _, R, B),
        drawn_columns(W, Cs, Ws,""", """        layout(Cs, Cw, Iw, Ws),
        one(Cs, One),
        :clip_inside(W, _, _, R, B),
        scrolled(W, Cs, Ds),
        drawn_columns(W, Ds, Ws,"""),
               ("nth(Cs, C, Column), nth(Column, R, Item);\n", """nth(Cs, C, Column), nth(Column, R + W!first_item, Item);

% LABEL: OURS (the gesture and the page; see esp_c_standins.py MENU_SCROLL)
:right_click(W, _, _) :-
        :inside_rectangle(W, _, _, _, Ih), cell(W, _, _, Ch),
        quotient(Ih, Ch + 2, 0, Rows), Rows > 0,
        melt(W!items, Items), columns(Items, Cs), most(Cs, 0, N),
        next_page(W!first_item + Rows, N, F), W!first_item := F,
        :redraw(W);
"""), (":clear_items(W) :- W!items := [],", ":clear_items(W) :- W!first_item := 0, W!items := [],"),
               ("\none([_], yes) :- !;\n", """
next_page(F, N, 0) :- F >= N, !;
next_page(F, _, F);

scrolled(W, [C], [D]) :- W!first_item > 0, !, dropped(W!first_item, C, D);
scrolled(_, Cs, Cs);

dropped(0, C, C) :- !;
dropped(N, [_ | C], D) :- dropped(N - 1, C, D);

one([_], yes) :- !;
""")]

# standard_io_window read_sense/6 and get_mouse_dot_position/3 (USAGE
# pmonitor scroll_bar.esp sense_scroll_bar/2, move_of_sense1/2)
SIO_SENSE = """
% LABEL: INFERENCE (as_superior.esp read_sense/6, read here from the
% window's own clicks, read_click_with_position/4's; body OURS)
:read_sense(W, Source, Data, Code, X, Y) :-
        clicks_read(W), :try_to_get(W!clicks, {C, X0, Y0}), !,
        Source = W, Data = C, Code = C, X = X0, Y = Y0;
:read_sense(_, '$$nil', '$$nil', '$$nil', nil, nil) :- :give_way(#process);
"""


def wrong_type_fails(m):
    """symbolizer get_atom_token/3, get_number_token/3 and get_atom_string/3
    in M: a bound argument of another type fails, where the shared models
    refuse.  INFERENCE (USAGE pmonitor color.esp cut_off_name/3, to_string/2
    and data.esp: one clause for an atom, the next for a number, nothing
    between them that tells them apart)"""
    import kl0 as K

    def typed(old, atom):
        def model(mm):
            a = K.deref(mm.x[0])
            if not isinstance(a, K.Var) and isinstance(a, K.Atom) != atom:
                return mm.fail()
            return old(mm)
        return model
    for name, atom in (('get_atom_token', True), ('get_number_token', False), ('get_atom_string', True)):
        key = ('simpos##symbolizer', 'class', name, 3)
        m.models[key] = typed(m.models[key], atom)


# standard_io_window transfer/8 with six numbers for its operation, and
# get_font/2 (USAGE pmonitor color.esp my_transfer/8, the column labels).
# The six numbers {A, B, C, D, E, F} are read as x' = A x + B y + C,
# y' = D x + E y + F from the block's corner to the given one: with
# {0, -1, 0, 1, 0, 0} the text drawn along the axis turns a quarter
# clockwise and ends at the axis, as Doc/graph.ps shows it, where nothing
# is left of the text itself, which would lie across the next columns.
# Only that quarter turn is drawn; any other matrix refuses.
SIO_FONT = """
% LABEL: INFERENCE (set_font/2's converse, 0 the default font; body OURS)
:get_font(W, F) :- F = W!font;
"""
# (not its clause for an inferior form, seqanal's, before it)
SIO_TURN = [("\n:transfer(W, SX, SY, DX, DY, Wd, Ht, Op) :-\n        pane_of(", """
% LABEL: INFERENCE (the figure and the caller's numbers; body OURS)
:transfer(W, SX, SY, DX, DY, Wd, Ht, {0, -1, 0, 1, 0, 0}) :- !,
        pane_of(W, P), :turned_in(P, SX, SY, DX, DY, Wd, Ht);
:transfer(W, SX, SY, DX, DY, Wd, Ht, Op) :-
        pane_of(""")]
PANE_TURN = [("\n:transfer_in(Pane, SX, SY, DX, DY, W, H, Op) :-\n        inside(", """
% LABEL: OURS (SIO_TURN's drawing)
:turned_in(Pane, SX, SY, DX, DY, W, H) :-
        inside(Pane, SX, SY, W, H), inside(Pane, DX - H + 1, DY, H, W), !,
        :uncover(#coordinator, Pane, Lifted),
        cursor_off(Pane),
        :quarter_turn(#bitmap_display, Pane!left + SX, Pane!top + SY,
              Pane!left + DX, Pane!top + DY, W, H),
        cursor_on(Pane),
        :unpeel(#coordinator, Lifted);
:turned_in(Pane, _, _, _, _, _, _) :- :graphics_refused(Pane, turned);
:transfer_in(Pane, SX, SY, DX, DY, W, H, Op) :-
        inside(""")]


def quarter_turn(m):
    """bitmap_display quarter_turn(SX, SY, DX, DY, W, H), OURS: the block's
    dots set at (DX - y, DY + x), and the block itself reset"""
    import kl0 as K
    import windev
    import winfb
    sx, sy, dx, dy, w, h = [K.deref(m.x[i]) for i in range(6)]
    dev = windev.device(m)
    fr = dev.frame
    rows = list(fr.get_rect(fr.src, sx, sy, w, h))
    fills = [('reset', [sx, sy, w, h])]
    fills += [('set', [dx - y, dy + x, 1, 1]) for y in range(h) for x in range(w)
              if rows[y] >> (w - 1 - x) & 1]
    for op, at in fills:
        st = dev.run(winfb.FILL, windev.OPS[op], at)
        if st != winfb.OK:
            raise K.Refusal('simpos', 'bitmap_display quarter_turn/7: winfb status %d' % st)
    return m.proceed()


QUARTER_TURN = {('simpos##bitmap_display', 'class', 'quarter_turn', 7): quarter_turn}

# standard_io_window get_inside_units/3 of a window that set none: the
# default font's cell, where the shared stand-in answers 1, 1 (OURS there).
# pmonitor's chart puts its axis 5 + 16 units from the left (color.esp
# scale_width/3) and Doc/graph.ps shows 16 characters' width there.
SIO_UNITS = [("\n:get_inside_units(_, 1, 1);", """
% LABEL: INFERENCE (the figure and the caller; body OURS)
:get_inside_units(W, Cw, Ch) :- :cell_of(#window_pane, W!font, Cw, Ch);""")]


# standard_io_window's slot maximum_width (USAGE gpsstap pTotalEW.esp
# :205-206: set to 4000 before set_size/3 of 4000 on a window made 2000
# wide, and read back at :475, :501)
SIO_MAXIMUM = """
% LABEL: INFERENCE (USAGE gpsstap: the slot of the largest size set_size/3
% may give; kept and not enforced, OURS)
attribute maximum_width := 2000, maximum_height := 2000;
"""

# labeled_sash get_label_font/2 (USAGE gpsstap pAgentEW.esp: the font its
# menus are then given)
SASH_LABEL_FONT = """
% LABEL: INFERENCE (set_label_font/2's converse, 0 the default font; OURS)
:get_label_font(W, F) :- F = W!label_font;
"""

# window_without_label set_margin_flag/2, set_border_flag/2 (USAGE gpsstap
# pPersonal.esp:14-16): labeled_sash.esp's; the class's stand-in lists no
# sash, and adds that find no `local` go before `end`
FLAGS = """
instance
% LABEL: INFERENCE (USAGE; bodies labeled_sash.esp's, OURS)
:set_margin_flag(W, F) :- W!margin_flag := F, :redraw(W);
:set_border_flag(W, F) :- W!border_flag := F, :redraw(W);
"""

# standard_choice_window made with one list and given others before each
# use (USAGE gpsstap pTop.esp readChoice/4, readMenu/3)
CHOICE_ITEMS = """
% LABEL: INFERENCE (as_menu.esp's selectors, USAGE on a choice window; the
% fields' values are their defaults again; bodies OURS)
:clear_items(W) :- W!items := [], W!values := [], W!editing := 0;
:add_items(W, New, 0) :-
        melt(W!items, Old), joined(New, Old, Items),
        to_slot(Items, ItemsF), W!items := ItemsF,
        defaults(Items, Vs), to_slot(Vs, ValuesF), W!values := ValuesF,
        rows(Items, 0, R), value(R + 1, Rows), W!rows := Rows,
        widest(Items, 14, C), value(C + 1, Cols), W!cols := Cols,
        redrawn(W);
% LABEL: INFERENCE (TM-125 p15 set_title/2; the body OURS)
:set_title(W, T) :- W!title := T, titled_again(W);
% LABEL: INFERENCE (from the name: the mouse put on the sheet's middle; the
% body OURS)
:center_mouse(W) :- :get_size(W, Wd, Ht), P = W!pane, P \\== 0, !, C = #coordinator,
        C!mouse_x := P!x + Wd / 2, C!mouse_y := P!y + Ht / 2;
:center_mouse(_);
% LABEL: OURS (no sound)
:beep(_);
"""
CHOICE_JOIN = [("\ntitled(_);\n", """
titled(_);

titled_again(W) :- W!pane \\== 0, !, titled(W);
titled_again(_);

joined([], L, L);
joined([X | R], L, [X | S]) :- joined(R, L, S);
""")]

# basic_window select/1 (USAGE gpsstap pTop2.esp:89 on its essential_window
# before it reads clicks there, pTotalEW.esp:141-144 on a superior window and
# its menus): the top window the coordinator's selected one
BASIC_SELECT = """
% LABEL: INFERENCE (TM-125 p15 select/1; the body OURS, a superior chain's
% top window; a window not shown is shown first)
:select(W) :- S = W!superior, S \\== 0, !, :activate(W), :select(S);
:select(W) :- :activate(W), :select_window(#coordinator, W);
"""

# as_graphics copy/9 from a standard_io_window that is never shown (USAGE
# gpsstap pTotalEW.esp: its graph is drawn 4000 dots wide on one and copied
# part by part): the source's own surface pane is the canvas.  OURS
SIO_CANVAS = """
% LABEL: OURS (see as_graphics.esp canvas/2)
attribute canvas := pane;
"""
GRAPHICS_CANVAS = [("\ncanvas(W, C) :- C = W!canvas, C \\== 0, !;\n", """
canvas(W, C) :- W!canvas == pane, !, C = W!pane;
canvas(W, C) :- C = W!canvas, C \\== 0, !;
""")]

# mathematical_functions asin/3 (USAGE gpsstap pAgentEW.esp:331; its answer
# turned into degrees there by 180.0 / 3.141592, so radians: HELD-SOURCE)
MATH_ASIN = """
% LABEL: HELD-SOURCE (radians); the body OURS
:asin(_Class, X, R) :- float(X, F), Q = 1.0 - F * F, sqrt_of(Q, C), atan2(F, C, R);
"""

# as_graphics draw_fan/9 (USAGE gpsstap pAgentEW.esp:334, its arrow heads):
# the arc and the two radii, as standard_io_window.esp's (window_pane.esp
# fan_in/8)
GRAPHICS_FAN = """
% LABEL: INFERENCE (selector and arguments PRINTED-INTERFACE window.md
% section 2.5; the drawing OURS)
:draw_fan(W, CX, CY, R, A1, A2, Wd, solid, Op) :- angles(A1, A2, B1, B2), drawing(Wd, Op), !,
        kept(W, [ofan, CX, CY, R, B1, B2, Wd, Op]);
:draw_fan(W, _, _, _, _, _, _, St, _) :- :graphics_refused(W, St);
"""
GRAPHICS_FAN_SHAPE = [("\nshape(P, DX, DY, [fan, CX,", """
shape(P, DX, DY, [ofan, CX, CY, R, A1, A2, Wd, Op]) :- !,
        :fan_in(P, CX + DX, CY + DY, R, A1, A2, Wd, Op);
shape(P, DX, DY, [fan, CX,""")]

# as_graphics draw_graph/6 (USAGE gpsstap pAgentEG.esp:117-144, the points
# then the place and the size of the part of the window it is drawing in):
# standard_io_window.esp draw_graph/9 has the same four numbers after its
# points, not acted on there either
GRAPHICS_GRAPH = """
% LABEL: INFERENCE (USAGE; the line 1 dot, solid, exclusive_or as
% draw_graph/2's; the four numbers not acted on, OURS)
:draw_graph(W, Ps, X, Y, Wd, Ht) :- integer(X), integer(Y), integer(Wd), integer(Ht),
        kept(W, [graph, Ps, 1, exclusive_or]);
"""
# as_graphics draw_string/4 in a window given a font by set_font/2 (USAGE
# gpsstap pTotalEW.esp: set_font(Draw, Tiny_7), then the scale of its graph
# at x = 10, six letters wide, its axis at x = 59): the window's font
GRAPHICS_STRING = [("\n:draw_string(W, X, Y, S) :-", """
% LABEL: INFERENCE (the caller's places; body OURS)
:draw_string(W, X, Y, S) :- :get_font(W, F), F \\== 0, W!label_font == 0, !, :draw_string(W, X, Y, S, F);
:draw_string(W, X, Y, S) :-""")]

# as_menu change_item/3 of a menu of columns (USAGE gpsstap pTotalEW.esp
# :48, :56, its multi_column_menu_with_superior_input_buffer): the item
# looked for in each column
MENU_COLUMNS = [("\nreplaced([I | R], Id, New, [New | R]) :-", """
% LABEL: INFERENCE (USAGE; the body OURS)
replaced([C | R], Id, New, [D | R]) :- list(C), replaced(C, Id, New, D), !;
replaced([C | R], Id, New, [C | R2]) :- list(C), !, replaced(R, Id, New, R2);
replaced([I | R], Id, New, [New | R]) :-""")]

# basic_window center_mouse/1 (USAGE gpsstap pTop.esp readMenu/3, on a menu)
BASIC_CENTER = """
% LABEL: INFERENCE (from the name: the mouse put on the window's middle; the
% body OURS)
:center_mouse(W) :- on_screen(W), !, outer_origin(W, X, Y), C = #coordinator,
        C!mouse_x := X + W!w / 2, C!mouse_y := Y + W!h / 2;
:center_mouse(_);
"""
