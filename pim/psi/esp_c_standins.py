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
ASIO_PUTT = [("        :create(#standard_io_buffer, B),\n        :putt(B, T),",
              "        :create(#standard_io_buffer, B), pool_given(W, B),\n        :putt(B, T),"),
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
