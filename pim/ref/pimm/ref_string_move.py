#!/usr/bin/env python3
"""Three pieces of pimm.py the IFS applications alignsa and aligndp met
(2026-12-26, psi/readme/alignsa.md, aligndp.md), on bare machines of
pimm.py and pimm_pe.py:

    python3 ref/pimm/ref_string_move.py       ends `ref string move: PASS ...`

1. move_string_elements(S, Position, Length, ShiftCount, ^S1), 22:D8 r5
   (PIMOS manual e-builtin.tex 1193-1211; pimos.vmac:281-282): right,
   left, runs that overlap, 8- and 16-bit elements, nothing moved; S
   itself unchanged; a run past either end refused; an unbound input
   waited for on the built-in's stub.
2. copy_string_elements(S1, P1, Length, S2, P2, ^New1, ^New2), 22:D7 r7
   (e-builtin.tex 1131-1147): the same, and New2 is S2.
3. enqueue_goal_with_priority whose priority is not bound yet (VPIM
   klb_fork.psl.c 919-993 i_Enqueue_Sub suspends on a pragma): the goal
   waits, and runs once when the priority is; not an integer refused;
   the multi-PE model's own wait (pimm_pe.py PRIO_VAR) the same.

Injections, OBSERVED (tools/injections/pimos_esp.json, the pimm rows).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pimm  # noqa: E402
from ref_ifs_stops import I, go, klb, pe, place, term  # noqa: E402

BLT = 0x22
# m(S, P, L, D, R): move_string_elements r0, r1, r2, r3, r5; get_value r5, r4
MOVE = [(BLT, 0xd8 << 24 | 0 << 16 | 1 << 8 | 2), I(3 << 24 | 5 << 16), klb(0xbc, 5, 4), klb(0x60)]
MNAMES = ['move_string_elements', None, 'get_value', 'proceed']
# c(S1, P1, L, S2, P2, R1, R2): copy_string_elements r0..r4, r8, r9; ...
COPY = [(BLT, 0xd7 << 24 | 0 << 16 | 1 << 8 | 2), I(3 << 24 | 4 << 16 | 8 << 8 | 9),
        klb(0xbc, 8, 5), klb(0xbc, 9, 6), klb(0x60)]
CNAMES = ['copy_string_elements', None, 'get_value', 'get_value', 'proceed']
# q(P, R): t(7, R)@priority(P); t(A, R): A = 7, R = 1
PRIO = [klb(0x11, 1, c16=7), klb(0x14, 2, 1), klb(0x64, 0, c16=1), I(2 << 24), klb(0x60),
        klb(0xb9, 0, c16=7), klb(0xb9, 1, c16=1), klb(0x60)]
PNAMES = ['set_integer', 'set_value', 'enqueue_goal_with_priority', None, 'proceed',
          'get_integer', 'get_integer', 'proceed']


def text(m, w):
    w = m.deref(w)
    return None if m.unbound(w) else ''.join(map(chr, m.string(w)[1]))


def string(m, s, size=16):
    return m.make_string(size, [ord(c) for c in s])


def check_strings(name, make):
    bad = []

    def expect(what, got, want):
        if got != want:
            bad.append((name, what, got, want))
    for size in (8, 16):
        for p, n, d, want in ((1, 3, 2, 'abcbcdgh'), (3, 3, -2, 'adefefgh'), (0, 8, 0, 'abcdefgh'),
                              (2, 0, 1, 'abcdefgh'), (0, 7, 1, 'aabcdefg'), (1, 7, -1, 'bcdefghh')):
            m = make()
            s, r = string(m, 'abcdefgh', size), m.new_var()
            out = go(m, place(m, MOVE, MNAMES), [s, I(p), I(n), I(d), r])
            expect('move %d %d %d %d' % (size, p, n, d), (out, text(m, r), text(m, s)),
                   (None, want, 'abcdefgh'))
    for p, n, d in ((6, 2, 1), (0, 2, -1), (7, 2, 0), (-1, 1, 1), (0, -1, 0)):
        m = make()
        out = go(m, place(m, MOVE, MNAMES), [string(m, 'abcdefgh'), I(p), I(n), I(d), m.new_var()])
        expect('move %d %d %d refused' % (p, n, d), (out or '')[:27], 'refused: built-in exception')
    m = make()
    x, r = m.new_var(), m.new_var()
    out = go(m, place(m, MOVE, MNAMES), [string(m, 'abcdefgh'), x, I(3), I(2), r])
    expect('move, Position unbound', ((out or '')[:7], text(m, r)), ('Suspend', None))
    m.unify(x, I(1))
    expect('move, Position = 1', (go(m, None, []), text(m, r)), (None, 'abcbcdgh'))
    for p1, n, p2, want in ((1, 3, 0, 'aXYZefgh'), (5, 3, 1, 'abcdeYZW'), (8, 0, 4, 'abcdefgh')):
        m = make()
        s1, s2, r1, r2 = string(m, 'abcdefgh'), string(m, 'XYZW'), m.new_var(), m.new_var()
        out = go(m, place(m, COPY, CNAMES), [s1, I(p1), I(n), s2, I(p2), r1, r2])
        expect('copy %d %d %d' % (p1, n, p2), (out, text(m, r1), text(m, r2), text(m, s1)),
               (None, want, 'XYZW', 'abcdefgh'))
    for p1, n, p2, size in ((6, 3, 0, 16), (0, 2, 3, 16), (0, 1, 0, 8)):
        m = make()
        out = go(m, place(m, COPY, CNAMES), [string(m, 'abcdefgh'), I(p1), I(n),
                                             string(m, 'XYZW', size), I(p2), m.new_var(), m.new_var()])
        expect('copy %d %d %d refused' % (p1, n, p2), (out or '')[:27], 'refused: built-in exception')
    m = make()
    x, r1 = m.new_var(), m.new_var()
    out = go(m, place(m, COPY, CNAMES), [string(m, 'abcd'), I(0), I(2), x, I(0), r1, m.new_var()])
    expect('copy, String2 unbound', ((out or '')[:7], text(m, r1)), ('Suspend', None))
    m.unify(x, string(m, 'XY'))
    expect('copy, String2 = XY', (go(m, None, []), text(m, r1)), (None, 'XYcd'))
    return bad


def check_priority(name, make):
    bad = []
    m = make()
    x, r = m.new_var(), m.new_var()
    out = go(m, place(m, PRIO, PNAMES), [x, r])
    if (out or '')[:7] != 'Suspend' or term(m, r) is not None:
        bad.append((name, 'unbound priority', out, term(m, r)))
    m.unify(x, I(4000))
    out = go(m, None, [])
    if out is not None or term(m, r) != 1:
        bad.append((name, 'priority = 4000', out, term(m, r)))
    m = make()
    x, r = m.new_var(), m.new_var()
    m.unify(x, I(5))
    out = go(m, place(m, PRIO, PNAMES), [x, r])
    if out is not None or term(m, r) != 1:
        bad.append((name, 'a bound variable', out, term(m, r)))
    m = make()
    out = go(m, place(m, PRIO, PNAMES), [(pimm.ATOM, 0x55), m.new_var()])
    if not (out or '').startswith('refused: enqueue_goal_with_priority'):
        bad.append((name, 'an atom', out))
    return bad


def main():
    bad = sum((check_strings(n, k) + check_priority(n, k)
               for n, k in (('pimm', pimm.Machine), ('pimm_pe', pe))), [])
    if bad:
        print('ref string move: FAIL %d: %r' % (len(bad), bad))
        return 1
    print('ref string move: PASS (move_string_elements and copy_string_elements, overlapping, '
          'refused past an end, waiting on an unbound input, a goal '
          'at an unbound priority waiting for it, on pimm.py and pimm_pe.py)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
