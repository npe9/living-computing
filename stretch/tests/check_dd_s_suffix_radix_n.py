#!/usr/bin/env python3
"""The S suffix on a D or DU entry, and a radix entry mode on DD(N).

THE RULES, C28-6129, pages read in the ink 2026-12-23.
S.  Printed p.30 (PDF 34), "Decimal Signed VFL": every format ends "Sn"
and two examples write it, "DD(D), ... 18E10S13" and "(2)DD(D, 20),
111010001101S7 ... Binary-to-decimal conversion".  Printed p.27 (PDF 31):
the integer after S is octal and is ORed into the sign byte, STUV at the
right of a byte of 4 to 8 bits, zone bits to the left; the byte is made
negative by a minus "written with the numeric entry" or by S.  The second
D format is "+-(R) xx..xx Sn", the sign BEFORE the radix.  DERIVED: DU
ignores an S (p.30, "just as in decimal signed mode except for the
omission of the sign byte"; p.29 says so outright of BU).
R ON N.  Printed p.30's table gives R the use modes "B, BU, D, DU, N, U"
and its note says "Use mode N should have no entry mode": legal, advised
against (CHOSEN reading).  STRAP II's MQDD and DNUM charts (C22-6729
pp.98, 108-109) read the radix without asking the use mode, a point in it
included (Boxes 24-26).  E is refused under a radix (p.29, "must be
written without the aid of E").  A radix is 2 through 16 (p.25).
strap_asm refused all of this until 2026-12-23, but for one thing it took
and got wrong: "(2)DD(N),.1" dropped the radix and compiled decimal .1.

CHECKS, each row under strap_asm and under the host STRAP II
(strap/strap2), against the value worked from the rule, then:
  asm_*     strap_asm only: the sign before the radix, which the host
            refuses with message 67 (docs/NEXT.md, open)
  refuse_*  strap_asm only
  sweep     wherever both assemblers take a SWEEP statement they give the
            same words (SWEEP_BOTH pins how many)

MEASURED 2026-12-23, after the change: 58 of 58.  Before it (3b554384's
strap_asm) see injections 1 and 14.

INJECTIONS (2026-12-23, each applied to a copy of strap_asm.py, run, and
reversed; the rows that FAIL, strap_asm_ prefixes dropped):
  1. S not split off a D/DU entry (the state before): p30_a_S13,
     p30_b_S7, every S_ row, S7, S10_is_minus, DU_S_ignored,
     asm_sign_before_radix_S, sweep.
  2. S replacing the minus, not ORed: S_or_minus, S_field_radix,
     asm_sign_before_radix_S, sweep.
  3. S read in decimal: p30_a_S13, S10_is_minus, S_zone_bits,
     S_over_byte, S_blanks, sweep; and check_dd_binary_mode.py's
     p29_b_field1, _field3 and sweep.
  4. The sign before the radix not taken: both asm_ rows, nothing else.
  5. D's minus by value, not as written: minus_zero, sweep.
  6. S bits above the byte size kept: S_over_byte, sweep.
  7. No A-F before the S: S_hex_digit alone.
  8. N's digits taken in decimal: every N_ row but N_field_over_op and
     N_control, and sweep.
  9. A point in radix R adjusted by powers of ten: N_radix_point,
     N_leading_point, sweep.
  10. The operation's radix not given to a field that opens with its
     point: N_leading_point, sweep.
  11. N's digits not checked against the radix: the script dies on a bare
     ValueError at refuse_N_radix_E.
  12. The radix's range not checked: refuse_N_radix17, refuse_B_radix36.
  13. DU keeping its S: DU_S_ignored, sweep.
  14. A radix on N refused (the state before): every N_ row but
     N_control, and sweep.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)

from strap_asm import assemble, AssemblerError   # noqa: E402
import gen_tb                                    # noqa: E402


def fword(num, den=1, sbyte=0, xexp=None):
    """num/den, a dyadic rational, as a normalized floating word: exponent
    11 bits with its sign at bit 11, fraction bits 12-59, sign byte 60-63
    (Reference Manual printed pp.78-79)."""
    exp = 0
    while num >= den:
        den, exp = den * 2, exp + 1
    while 2 * num < den:
        num, exp = num * 2, exp - 1
    assert (num << 48) % den == 0
    if xexp is not None:
        exp = xexp
    return abs(exp) << 53 | (exp < 0) << 52 | ((num << 48) // den) << 4 | sbyte


# (name, statement, bits, the value right-justified in those bits)
ROWS = [
    ('p30_a_S13', 'DD(D), 18E10S13', 64, 0x18 << 44 | 0o13),
    ('p30_b_S7', '(2)DD(D, 20), 111010001101S7', 20, 0x37257),
    ('S7', 'DD(D,16,4),5S7', 16, 0x0057),
    ('S10_is_minus', 'DD(D,16,4),5S10', 16, 0x0058),
    ('S_or_minus', 'DD(D,16,4),-5S7', 16, 0x005F),
    ('S_zone_bits', 'DD(D,16,8),5S377', 16, 0x05FF),
    ('S_over_byte', 'DD(D,16,4),5S47', 16, 0x0057),
    ('S_blanks', 'DD(D,16,4),5 S 1 0', 16, 0x0058),
    ('S_field_radix', 'DD(D,16,4),(8)-17S1', 16, 0x0159),
    ('S_hex_digit', 'DD(D,16,4),(16)1ES7', 16, 0x0307),
    ('minus_zero', 'DD(D,16,4),-0', 16, 0x0008),
    ('DU_S_ignored', 'DD(DU,16,4),5S7', 16, 0x0005),
    ('D_control', 'DD(D,16,4),-5', 16, 0x0058),
    ('N_op_radix', '(8)DD(N),17', 64, fword(15)),
    ('N_field_radix', 'DD(N),(8)17', 64, fword(15)),
    ('N_field_over_op', '(8)DD(N),(10)17', 64, fword(17)),
    ('N_radix_minus', '(8)DD(N),-17', 64, fword(15, sbyte=8)),
    ('N_radix_S', '(8)DD(N),-17S7', 64, fword(15, sbyte=0o17)),
    ('N_radix_X', '(8)DD(N),17X12S1', 64, fword(15, sbyte=1, xexp=12)),
    ('N_radix_point', '(8)DD(N),17.4', 64, fword(31, 2)),
    ('N_leading_point', '(2)DD(N),.1', 64, fword(1, 2)),
    ('N_radix_16', '(16)DD(N),1F', 64, fword(31)),
    ('N_control', 'DD(N),17', 64, fword(17)),
]
ASM_ROWS = [
    ('asm_sign_before_radix', 'DD(D,16,4),-(8)17', 16, 0x0158),
    ('asm_sign_before_radix_S', 'DD(D,16,4),-(8)17S7', 16, 0x015F),
]
REFUSE = [
    ('refuse_D_S8', 'DD(D,16,4),5S8'),
    ('refuse_D_X', 'DD(D,16,4),5X3'),
    ('refuse_D_overflow_S', 'DD(D,8,4),12S7'),
    ('refuse_N_radix_E', '(8)DD(N),12E1'),
    ('refuse_N_radix10_E', '(10)DD(N),12E1'),
    ('refuse_N_digit', '(8)DD(N),19'),
    ('refuse_N_no_digits', '(8)DD(N),.'),
    ('refuse_N_radix17', '(17)DD(N),1'),
    ('refuse_B_radix36', 'DD(B,16,4),(36)1Z'),
]
SWEEP = [
    '%sDD(%s,%s,%s),%s%s%s' % (r, m, fl, bs, sign, e, s)
    for r in ('', '(8)', '(2)') for m in ('D', 'DU')
    for fl in ('', '20', '24') for bs in ('', '4', '5', '8')
    for sign in ('', '-') for e in ('101', '0', '1E2')
    for s in ('', 'S7', 'S10', 'S 1 2', 'S377')
] + [
    '%sDD(N),%s%s%s' % (r, sign, e, s)
    for r in ('', '(2)', '(3)', '(7)', '(8)', '(10)', '(12)', '(16)')
    for sign in ('', '-')
    for e in ('1', '101', '10110111011101111', '1.1', '.1', '.0101', '10.',
              '7', '7654321.1234567', '9.9', '1AB.C', '1 0', '1.E3')
    for s in ('', 'S7', 'X-12S11', 'S5X9')]
SWEEP_BOTH = 2258    # 2,992 less 460 of E under a radix, which the host takes
                     # (DNUM Box 28), and 274 that both refuse


def words(asm, stmt):
    prog = asm('        SLC, 1000.0\nS       BEW, $\n        SLC, 1001.0\n'
               '        %s\n        END, S\n' % stmt)
    return prog.words.get(1001, 0)


def main():
    failed = total = 0

    def check(name, ok, detail=''):
        nonlocal failed, total
        print('%s %s%s' % ('PASS' if ok else 'FAIL', name,
                           (' -- ' + detail) if detail else ''))
        total += 1
        failed += 0 if ok else 1

    strap2 = gen_tb.strap2_program
    for prefix, asm, rows in (('strap_asm_', assemble, ROWS),
                              ('strap2_', strap2, ROWS),
                              ('', assemble, ASM_ROWS)):
        for name, stmt, bits, want in rows:
            want_word = want << (64 - bits)
            try:
                got = words(asm, stmt)
                check(prefix + name, got == want_word,
                      '%s: got %016x want %016x' % (stmt, got, want_word))
            except AssemblerError as e:
                check(prefix + name, False, '%s: %s' % (stmt, e))

    for name, stmt in REFUSE:
        try:
            check(name, False, '%s gave %016x' % (stmt, words(assemble, stmt)))
        except AssemblerError as e:
            check(name, True, str(e)[:90])

    both, differ = 0, []
    for stmt in SWEEP:
        try:
            a, b = words(assemble, stmt), words(strap2, stmt)
        except AssemblerError:
            continue
        both += 1
        if a != b:
            differ.append(stmt)
    check('sweep', not differ and both == SWEEP_BOTH,
          '%d taken by both (pin %d) of %d, %d differ %s'
          % (both, SWEEP_BOTH, len(SWEEP), len(differ), differ[:3]))

    print('%d of %d' % (total - failed, total))
    if failed:
        print('%d TEST(S) FAILED' % failed)
        return 1
    print('ALL TESTS PASSED')
    return 0


if __name__ == '__main__':
    sys.exit(main())
