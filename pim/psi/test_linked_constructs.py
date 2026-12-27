#!/usr/bin/env python3
"""The constructs that seqanal (IFS No.68), sme (No.32) and celplace (No.57)
added to the ESP compiler, kl0 and the stand-ins, each alone.  About 15 s;
nothing held is needed but the six archives kl0 loads.

    python3 psi/test_linked_constructs.py

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| not_equal/2 as blt 65 | test_not_equal |
| add_extended drops the carry | test_extended_arithmetic |
| a word with bit 31 set stays positive | test_extended_arithmetic |
| the computed level's cut left out | test_relative_cut_of_a_computed_level |
| slot/2 always succeeds | test_slot_2 |
| priorities the other way (priority_post_queue) | test_priorities |
| sorted_sequence the larger first | test_collections |
| two_three_tree put_contents/4 keeps the first of a key | test_collections |
| unquote_atom/1 ignored | test_buffer_text |
| read_one without the system operators | test_buffer_text |
| get_floating_number_string's digits as places | test_symbolizer |
| the PSI's rows one off (espc.jis_code) | test_psi_rows_in_euc |
| a NUL not the end of a clause | test_nature_star_first_and_nul_padding |
| `nature *` the operator | test_nature_star_first_and_nul_padding |
| decode_f32 one dot off | test_decode_f32 |
| uncovered/2 loses the right strip | test_uncovered |

Not told apart here: exp/3's precision; a slot set to its own object compiled
before only in part (espc raised a KeyError).
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'asm', 'simpos_census')]
import esp_reader  # noqa: E402
import espc  # noqa: E402
import esplex  # noqa: E402
import font_files  # noqa: E402
import kl0 as K  # noqa: E402
import linked_simpos  # noqa: E402
import pimos_esp_simpos as CD  # noqa: E402
import two_three_tree  # noqa: E402

PROBE = r'''class probe has
attribute s := 0;
:differ(C, X, Y) :- not_equal(X, Y);
:sum(C, X, Y, {H, L}) :- add_extended(X, Y, H, L);
:product(C, X, Y, {H, L}) :- multiply_extended(X, Y, H, L);
:empty_wide(C, N) :- string(double_bytes#{}, N, W);
:self_slot(C, same) :- C!s := C, C!s == C;
:cut_level(C, R) :- level(G), chosen(G, R);
:cut_level(C, after);
:has_slot(C, N) :- :slot(C, N);
:rounded(C, X, Y) :- floating_point_to_integer(X, Y);
:sorted(C, L, N) :- :create(#sorted_sequence, S), :put_contents(S, [3, 1, 2]), :get_contents(S, L), :count(S, N);
:indexed(C, Ks, V) :- :create(#hash_index, H, 7), :put_contents_with_key(H, [{1, a}, {2, b}]),
    :add_contents_with_key(H, [{3, c}]), :get_keys(H, Ks), :get_at(H, V, c);
:cascaded(C, Ks) :- :create(#cascade_index, I, 7), :add_at(I, 1, a), :add_at(I, 2, b), :add_at(I, 3, a),
    :get_keys(I, Ks);
:queued(C, [X, Y, Z]) :- :create(#priority_post_queue, Q, 0, 2),
    :add_object(Q, low1, 0), :add_object(Q, high, 2), :add_object(Q, low2, 0),
    :remove_object(Q, X), :remove_object(Q, Y), :remove_object(Q, Z);
:outside(C) :- :create(#priority_post_queue, Q, 0, 2), :add_object(Q, x, 3);
:sent(C, [X, Y]) :- :create(#priority_channel, H, 0, 1),
    :send_with_priority(H, first, 0), :send_with_priority(H, urgent, 1), :receive(H, X), :receive(H, Y);
:told(C, X) :- :create(#priority_port, A, 0, 1), :create(#priority_port, B, 0, 1), :connect(B, A),
    :create(#priority_message, M, hello, A), :send_with_priority(A, M, 0), :receive(B, M1), :get_content(M1, X);
:tree(C, V, L) :- :put_contents(#two_three_tree, [], [{b, 2}, {a, 1}, {b, 3}], T),
    :get_at(#two_three_tree, T, V, b), :get_contents(#two_three_tree, T, L);
:in_text(C, T1, T2) :- :create(#standard_io_buffer, B), :putf(B, "\6.2f|\i|\f", [1.23456, 7, 2.5]), :text_string(B, T1),
    :create(#standard_io_buffer, "abc", B2), :putf(B2, "def"), :text_string(B2, T2);
:bare(C, T) :- :create(#standard_io_buffer, B), :unquote_atom(B), :putt(B, 'A b'), :text_string(B, T);
:operators(C, T) :- :create(#standard_io_buffer, "(10-40,570).", B), :gett(B, T);
:digits(C, T) :- :get_floating_number_string(#symbolizer, 1077.8, 5, T);
:codes(C, L, N) :- :get_atom_token(#symbolizer, ab, L), :get_number_token(#symbolizer, 42, N);
:exponent(C, L, H) :- :exp(#mathematical_functions, 1.0, E), H = E;
local
chosen(G, one) :- picked(G);
chosen(_, two);
picked(G) :- level(M), relative_cut_and_fail(M - G);
picked(_);
end.'''


def machine():
    lib = K.load_six()
    for t in espc.standins():
        lib.add(t)
    ts, failed = espc.compile_text(PROBE, 'user')
    assert not failed and not any(t.refusals for t in ts), (failed, [t.refusals for t in ts])
    for t in ts:
        lib.add(t)
    m = K.Machine(lib)
    m.models = dict(m.models)
    m.models.update(linked_simpos.linked_models(K))
    two_three_tree.install(m)
    return m


class Constructs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = machine()

    def all(self, name, *given, out=1):
        """every answer of `:name(#probe, given.., Out..)`, its Outs"""
        m = self.m
        m.reset()
        recv = K.ClassRef('user##probe')
        regs = list(given) + [K.Var() for _ in range(out)] + [recv]
        return [tuple(str(K.resolve(r)) for r in regs[len(given):-1]) for _ in m.solve_send(recv, name, regs)]

    def first(self, name, *given, out=1):
        """the first answer's Outs (one: itself)"""
        m = self.m
        m.reset()
        recv = K.ClassRef('user##probe')
        regs = list(given) + [K.Var() for _ in range(out)] + [recv]
        got = next(([str(K.resolve(r)) for r in regs[len(given):-1]] for _ in m.solve_send(recv, name, regs)), None)
        return got[0] if got and out == 1 else got

    def test_not_equal(self):
        """not_equal/2 is blt 63, held in kappa2's code; numbers compared"""
        self.assertEqual([len(self.all('differ', a, b, out=0)) for a, b in ((1, 2), (2, 2))], [1, 0])
        ts, _ = espc.compile_text('class q has :p(C, X, Y) :- not_equal(X, Y); end.', 'user')
        self.assertIn(0x63, [c[3] >> 24 for p in ts[0].preds() if p for c in p.cells if c[1] in (0x20, 0x21)])

    def test_extended_arithmetic(self):
        """64-bit results of unsigned words, high and low"""
        self.assertEqual([self.first('sum', *a) for a in ((5, 6), (-1, 1))], ['{0,11}', '{1,0}'])
        self.assertEqual([self.first('product', *a) for a in ((70000, 70000), (-1, 2))], ['{1,605032704}', '{1,-2}'])

    def test_empty_double_bytes(self):
        self.assertEqual(self.first('empty_wide'), '0')

    def test_a_slot_set_to_its_object(self):
        """`C!s := C`: one variable in both operands"""
        self.assertEqual(self.first('self_slot'), 'same')

    def test_relative_cut_of_a_computed_level(self):
        """level(M), relative_cut_and_fail(M - G) cuts up to where level(G)
        was taken: none of the clauses between answers"""
        self.assertEqual(self.all('cut_level'), [])

    def test_slot_2(self):
        self.assertEqual([len(self.all('has_slot', K.Atom(n), out=0)) for n in 'st'], [1, 0])

    def test_floating_point_to_integer_of_an_integer(self):
        self.assertEqual([self.first('rounded', x) for x in (7, K.Flt.of(2.75))], ['7', '2'])

    def test_collections(self):
        self.assertEqual(self.first('sorted', out=2), ['[1,2,3]', '3'])
        self.assertEqual(self.first('indexed', out=2), ['[a,b,c]', '3'])
        self.assertEqual(self.first('cascaded'), '[a,b]')
        self.assertEqual(self.first('tree', out=2), ['3', '[{a,1},{b,3}]'])

    def test_priorities(self):
        """the higher number first, then in order of sending; a priority
        outside the queue's fails; two ports connected"""
        self.assertEqual(self.first('queued'), '[high,low1,low2]')
        self.assertEqual(self.all('outside', out=0), [])
        self.assertEqual(self.first('sent'), '[urgent,first]')
        self.assertEqual(self.first('told'), 'hello')

    def test_buffer_text(self):
        """putf's `\\N.Mf`, `\\i` and `\\f`; a buffer made with its text;
        putt/2 after unquote_atom/1; a pin's place read with operators"""
        self.assertEqual(self.first('in_text', out=2), ["string#'    1.|7|2.5'", "string#'abcdef'"])
        self.assertEqual(self.first('bare'), "string#'A b'")
        self.assertEqual(self.first('operators'), '{,,{-,10,40},570}')

    def test_symbolizer(self):
        self.assertEqual(self.first('digits'), "string#'1077.8'")
        self.assertEqual(self.first('codes', out=2), ['[9057,9058]', '[9012,9010]'])

    def test_exp(self):
        self.assertEqual(self.first('exponent', out=2)[1], '2.718282')


class Text(unittest.TestCase):
    """what is read of a held file, no machine"""

    def test_float_with_signed_exponent(self):
        """PIMOS's puttq writes `5.666400E+0`, sm_topmenu.esp reads it back"""
        self.assertAlmostEqual(esp_reader.read_terms(K, "f(5.666400E+0).")[0].args[1].value, 5.6664, 5)

    def test_psi_rows_in_euc(self):
        """JIS row 0x2b (an arrow of the PSI's fonts) in an EUC file keeps
        its code; a byte pair in no row still refuses"""
        c = esplex.euc_rows(b'a\xab\xa3b')
        self.assertEqual((len(c), espc.jis_code(c[1])), (3, 0x2b23))
        self.assertRaises(UnicodeDecodeError, esplex.euc_rows, b'\xff\xff')

    def test_nature_star_first_and_nul_padding(self):
        ts, failed = espc.compile_text('class w has nature *, q; end.' + '\0' * 5, 'user')
        self.assertEqual((len(ts), failed), (1, {}))

    def test_decode_f32(self):
        """a font of one 3 x 2 glyph in celplace's form"""
        strip = [0b101 << 13, 0b010 << 13]
        data = struct.pack('>16I', 4, 3, 1, 3, 2, *[0] * 11) + struct.pack('>8I', 0x2341, 0, 0, 3, 2, 1, 0, 0) \
            + struct.pack('>2H', *strip)
        g = font_files.decode_f32(data).glyphs[0x2341]
        self.assertEqual((g.w, g.h, g.bias, g.rows), (3, 2, 1, [5, 2]))
        self.assertRaises(ValueError, font_files.decode_f32, data + b'\0' * 8)

    def test_uncovered(self):
        """seqanal: the parts of a drawing no window in front covers"""
        def dots(ps):
            return sorted((x, y) for a, b, c, d in ps for x in range(a, c) for y in range(b, d))
        whole = dots([(0, 0, 6, 5)])
        for c in ((2, 1, 4, 3), (-1, -1, 3, 9), (6, 0, 9, 9), (0, 0, 6, 5)):
            self.assertEqual(dots(CD.uncovered((0, 0, 6, 5), c)),
                             [p for p in whole if not (c[0] <= p[0] < c[2] and c[1] <= p[1] < c[3])])


if __name__ == '__main__':
    unittest.main()
