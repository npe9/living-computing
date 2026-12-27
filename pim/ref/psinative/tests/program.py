"""The program test_psinative.py runs in lockstep (OURS): each method
reaches a family of instructions, with failure and backtracking through it."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'psi'))
import espc  # noqa: E402
import kl0 as K  # noqa: E402

T = """class t has
attribute count := 0, names;
:lists(C, R) :- upto(25, L), rev(L, [], M), split(L, A, B), join(A, B, J), !, R = {M, J};
:perms(C, R) :- perm([1,2,3,4,5], P), ok(P), !, R = P;
:vectors(C, R) :- new_stack_vector(V, 4), vector_element(V, 0, a), first(V, X), vector_element(V, 1, Y), Y = [X | T],
    T = [], subvector(V, 1, 2, S), new_heap_vector(H, 3), set_vector_element(H, 0, X), set_vector_element(H, 1, 7),
    vector_to_list(V, [], L), list_to_vector(L, W, Tail), R = {V, S, H, W, Tail};
:strings(C, R) :- new_string(S, 6, 16), fill(S, 0), substring(S, 1, 3, U), set_string_element(U, 0, 99),
    string_element(S, 1, E), string(S, N, Z), search_character(S, 0, 5, 4, P), string_tail(S, 2, Q),
    equal_string(Q, Q), R = {E, N, Z, P, Q};
:arith(C, R) :- A = 7 * 6 - 5, B = A / 4, shift_left(B, 3, D), shift_right(D, 1, F), and(D, 12, G), or(G, 3, I),
    xor(I, 5, J), J2 = - J, X = 1.5 * 4.0, Y = X / 3.0, integer_to_floating_point(A, Q), Q > Y, B < A,
    mod4(A, M), R = {A, B, D, F, G, I, J2, X, Y, Q, M};
:slots(C, R) :- C!count := C!count + 1, :new(C, O), O!a := 5, O!b := "new", freeze([1, X, {X}], Z), O!c := Z,
    melt(O!c, W), N = C!count, K = O!a, R = {N, K, W};
:kinds(C, R) :- map([a, 1, 2.5, "s", [x], {f, 1}, {g, 2, 3}, {}, _, #t], R);
:sends(C, R) :- :new(C, O), :twice(O, 3, A), :twice(O, 4, B), :alt(O, D), D > 1, !, R = {A, B, D};
:many(C, R) :- between(1, 40, X), work(X, Y), Y > 1500, !, R = Y;
:write(C, R) :- X = {f, [A, B | T], {A, g(B)}}, A = 1, T = [B], B = "b", R = X;
instance
attribute a := 1, b := "xy", c := nil;
before:twice(Obj, X, Y) :- Obj!a := X;
:twice(Obj, X, Y) :- Y = Obj!a * 2;
after:twice(Obj, X, Y) :- Obj!a := Y;
:alt(Obj, 1);
:alt(Obj, 2);
local
upto(0, []) :- !;
upto(N, [N | T]) :- M = N - 1, upto(M, T);
rev([], L, L);
rev([H | T], A, L) :- rev(T, [H | A], L);
split([], [], []);
split([X | L], [X | A], B) :- X > 12, split(L, A, B);
split([X | L], A, [X | B]) :- X =< 12, split(L, A, B);
join([], L, L);
join([H | T], L, [H | R]) :- join(T, L, R);
perm([], []);
perm(L, [H | T]) :- del(H, L, M), perm(M, T);
del(H, [H | T], T);
del(H, [X | T], [X | R]) :- del(H, T, R);
ok([A, B | _]) :- A > 3, B > A;
fill(S, 6) :- !;
fill(S, N) :- M = N + 1, set_string_element(S, N, M), fill(S, M);
mod4(A, M) :- divide_with_remainder(A, 4, _, M);
map([], []) :- !;
map([H | T], [K | L]) :- kind(H, K), map(T, L);
kind(X, var) :- unbound(X), !;
kind({f, X}, {ef, X}) :- !;
kind({g, X, Y}, {gee, Y, X}) :- !;
kind(a, atom_a) :- !;
kind(X, int) :- integer(X), !;
kind(X, float) :- floating_point(X), !;
kind([X | _], {list, X}) :- !;
kind(X, vec) :- stack_vector(X, _), !;
kind(X, str) :- string(X, _, _), !;
kind(_, other);
between(L, H, L) :- L =< H;
between(L, H, X) :- L < H, M = L + 1, between(M, H, X);
work(X, Y) :- (X < 10, !, Y = 0 ; X < 20, Y = X * X ; Y = X * X);
end."""


def main():
    ts, failed = espc.compile_text(T, 'user')
    assert not failed, failed
    assert not ts[0].refusals, ts[0].refusals
    m = K.Machine(espc.library(ts), max_steps=10 ** 7)
    c = K.ClassRef('user##t')
    for name in ('lists', 'perms', 'vectors', 'strings', 'arith', 'slots', 'slots', 'kinds', 'sends', 'many', 'write'):
        for _turn in (1, 2):
            v, out = K.Var(), []
            try:
                for _ in m.solve_send(c, name, [v, c]):
                    out.append(repr(K.resolve(v)))
                    if len(out) == 3:
                        break
            except (K.Refusal, K.Raised) as e:
                out.append('%s: %s' % (type(e).__name__, e))
            print(name, m.steps, len(m.trail), ' ; '.join(out))


if __name__ == '__main__':
    main()
