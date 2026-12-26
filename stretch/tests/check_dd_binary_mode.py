#!/usr/bin/env python3
"""A numeric DD in use mode B has a sign byte; in BU it has none.

THE RULE.  C28-6129 printed p.15 (PDF 19), p.27 (PDF 31) and
p.29 (PDF 33), read in the ink 2026-12-23.  Mode B: "The
sign byte is the low order byte of the converted number, equal in size to
the byte size specified in the dds"; high-order bits that do not fit are
discarded; FL is 64 and BS 1 when omitted; minus is S1, S2, S4, S10
(octal) for BS 1, 2, 3, 4; an Sn suffix is ORed into the sign byte.  The
formats are "(R) +-xx..xx Sn", the sign AFTER the radix.  Mode BU: "no
sign byte is formed", and "Any sign or sign byte (with S) written with
mode BU is ignored".  strap_asm wrote B and BU alike as a two's
complement integer until 2026-12-23.

A FIELD SHORTER THAN THE BYTE SIZE (2026-12-23).  DERIVED from the same
p.15 paragraph: what is placed is the converted number with the sign byte
as its low-order byte, "the unit position aligned with the rightmost bit",
and the high-order bits are discarded.  So DD(B,4,8),-5 is 1000.
strap_asm refused it, and the host raised a bare ValueError.

CHECKS, each row under strap_asm and under the host STRAP II
(strap/strap2), against the value worked from the rule, then:
  host_radix_E  the host takes E under a radix, though p.29 forbids it to
            the programmer: STRAP II's own chart does (C22-6729 p.109,
            read in the ink 2026-12-23: Box 24 sets C off, Box 27 asks for
            an E whatever the radix was, Box 28 sets the radix to 10 for
            the exponent).  12 octal times ten
  host_bs0_*    a WRITTEN byte size 0: the host writes no deck and numbers
            no message.  OPEN: no page read gives its sign byte (p.16's
            "modulo 8" is of a 7030 statement) or a message
  sweep     every FL x BS x entry of SWEEP: wherever both assemblers
            accept, they give the same words (SWEEP_BOTH pins how many)
  refuse_*  strap_asm only: a byte size of 9 or 0, a decimal fraction with
            no (Fn) (p.29), a digit outside the radix, E under a radix
            entry mode (p.29, "must be written without the aid of E")

MEASURED 2026-12-23: 55 of 55.  (45 of 45 before the short field and the
host_ rows; that version refused the short field.)

INJECTIONS (2026-12-23, each applied to a copy of the file named, run, and
reversed; the rows that FAIL, 1-9 in strap_asm.py with the strap_asm_
prefix dropped).  `sweep` FAILS too in 1 to 11 and in no other:
  1. _dd_binary_mode bypassed (the state before 3b554384): all value rows
     but bu_control, and refuse_bs9, _bs0.
  2. The minus always the low bit: neg_bs4, neg_bs2, neg_bs3,
     neg_bs8_zone, discard_high, p29_b_field2, S_or_minus,
     op_radix_minus, short_minus.
  3. The minus at the sign byte's top bit above BS 4: neg_bs8_zone,
     p29_b_field2, short_minus.
  4. BS 8 when omitted: neg_ and pos_bs1_default, p29_d_fl64, _S1, _E.
  5. S replacing the minus, not ORed: S_or_minus.
  6. BU keeping its minus: bu_minus_ignored.
  7. The operation's radix not given to a signed field: op_radix_minus.
  8. A field shorter than the byte size refused (as before): short_minus,
     _plus, _S, _sign_lost.
  9. A short field keeping the high bits: short_minus, _S, _sign_lost.
  10. dnum.py as before (the data's width fl - bs): strap2_short_minus,
     _plus, _S, _sign_lost, each the ValueError.
  11. dnum.py's short field keeping the high bits: strap2_short_minus,
     _S, _sign_lost.
  12. dnum.py not stopping at byte size 0: both host_bs0_ rows.
  13. pass2.py not passing that stop to the punch: both host_bs0_ rows.
  14. dnum.py refusing E under a radix: host_radix_E alone.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)

from strap_asm import assemble, AssemblerError   # noqa: E402
import gen_tb                                    # noqa: E402

# (name, statement, bits, the value right-justified in those bits)
ROWS = [
    ('neg_bs4', 'DD(B,16,4),-5', 16, 0x0058),
    ('pos_bs4', 'DD(B,16,4),5', 16, 0x0050),
    ('neg_bs1_default', 'DD(B,16),-5', 16, 5 << 1 | 1),
    ('pos_bs1_default', 'DD(B,16),5', 16, 5 << 1),
    ('neg_bs2', 'DD(B,16,2),-5', 16, 5 << 2 | 0o2),
    ('neg_bs3', 'DD(B,16,3),-5', 16, 5 << 3 | 0o4),
    ('neg_bs8_zone', 'DD(B,16,8),-5', 16, 0x0508),
    ('discard_high', 'DD(B,16,4),-4097', 16, 0x0018),
    ('p29_b_field1', '(2)DD(B,16,8), 110101S377', 16, 0b110101 << 8 | 0o377),
    ('p29_b_field2', '(2)DD(B,16,8), (10) -972', 16, (972 & 0xFF) << 8 | 0o10),
    ('p29_b_field3', '(2)DD(B,16,8), 11101110S201', 16, 0b11101110 << 8 | 0o201),
    ('p29_d_fl64', 'DD(B), -1272', 64, 1272 << 1 | 1),
    ('p29_d_S1', 'DD(B), 13948S1', 64, 13948 << 1 | 1),
    ('p29_d_E', 'DD(B), 12E5', 64, 1200000 << 1),
    ('S_or_minus', 'DD(B,16,4),-5S7', 16, 0x005F),
    ('op_radix_minus', '(8)DD(B,16,4),-17', 16, 0o17 << 4 | 8),
    ('bu_minus_ignored', 'DD(BU,16,4),-5', 16, 0x0005),
    ('bu_S_ignored', 'DD(BU,16,4),5S7', 16, 0x0005),
    ('bu_control', 'DD(BU,16,4),5', 16, 0x0005),
    # A field shorter than the byte size: the low bits of the sign byte.
    ('short_minus', 'DD(B,4,8),-5', 4, 0b1000),
    ('short_plus', 'DD(B,4,8),5', 4, 0),
    ('short_S', 'DD(B,4,8),5S372', 4, 0b1010),
    ('short_sign_lost', 'DD(B,2,4),-5S1', 2, 0b01),
]
HOST_ROWS = [('host_radix_E', '(8)DD(B,16,4),12E1', 16, 0o12 * 10 << 4)]
HOST_UNPRINTED = [('host_bs0_minus', 'DD(B,16,0),-5'), ('host_bs0_plus', 'DD(B,16,0),5')]
REFUSE = [
    ('refuse_bs9', 'DD(B,16,9),5'),
    ('refuse_bs0', 'DD(B,16,0),5'),
    ('refuse_fraction', 'DD(B,16,4),1.5'),
    ('refuse_digit', 'DD(B,16,4),(8)19'),
    ('refuse_radix_E', '(8)DD(B,16,4),12E1'),
]
SWEEP = [
    '%sDD(%s,%s,%s),%s' % (r, m, fl, bs, e)
    for r in ('', '(8)') for m in ('B', 'BU')
    for fl in ('', '2', '4', '16', '24', '64')
    for bs in ('', '1', '2', '3', '4', '5', '8')
    for e in ('5', '-5', '+5', '0', '-0', '4096', '-4096', '432E1', '-12E2',
              '5S7', '-5S7', '5S377', '5 S 1 0', '(8)17', '(8)-17',
              '(8)+17S1', '(2)101S3', '(10) -972', '5,-6,7S1', '')]
SWEEP_BOTH = 3024     # 3,360 less the (8) rows of 4096 (a 9; both refuse) and
                      # of E (strap_asm refuses): 4 entries x 84


def words(asm, stmt):
    prog = asm('        SLC, 1000.0\nS       BEW, $\n        SLC, 1001.0\n'
               '        %s\n        END, S\n' % stmt)
    return [prog.words.get(1001 + i, 0) for i in range(4)]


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
                              ('strap2_', strap2, ROWS), ('', strap2, HOST_ROWS)):
        for name, stmt, bits, want in rows:
            want_word = want << (64 - bits)
            try:
                got = words(asm, stmt)[0]
                check(prefix + name, got == want_word,
                      '%s: got %016x want %016x' % (stmt, got, want_word))
            except (AssemblerError, ValueError) as e:
                check(prefix + name, False, '%s: %s' % (stmt, e))

    for name, stmt in HOST_UNPRINTED:
        try:
            check(name, False, '%s gave %016x' % (stmt, words(strap2, stmt)[0]))
        except AssemblerError as e:
            check(name, 'byte size 0' in str(e), str(e)[:90])
        except ValueError as e:
            check(name, False, 'a bare ValueError: %s' % e)

    for name, stmt in REFUSE:
        try:
            check(name, False, '%s gave %016x' % (stmt, words(assemble, stmt)[0]))
        except AssemblerError as e:
            check(name, True, str(e)[:90])

    both, differ = 0, []
    for stmt in SWEEP:
        try:
            a, b = words(assemble, stmt), words(strap2, stmt)
        except (AssemblerError, ValueError):
            continue
        both += 1
        if a != b:
            differ.append(stmt)
    check('sweep', not differ and both == SWEEP_BOTH,
          '%d taken by both (pin %d), %d differ %s'
          % (both, SWEEP_BOTH, len(differ), differ[:3]))

    print('%d of %d' % (total - failed, total))
    if failed:
        print('%d TEST(S) FAILED' % failed)
        return 1
    print('ALL TESTS PASSED')
    return 0


if __name__ == '__main__':
    sys.exit(main())
