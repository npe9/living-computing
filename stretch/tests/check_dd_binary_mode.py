#!/usr/bin/env python3
"""A numeric DD in use mode B has a sign byte; in BU it has none.

THE RULE.  C28-6129 printed p.15 (PDF 19), p.27 (PDF 31, OCR text) and
p.29 (PDF 33); pp.15 and 29 read in the ink 2026-12-23.  Mode B: "The
sign byte is the low order byte of the converted number, equal in size to
the byte size specified in the dds"; high-order bits that do not fit are
discarded; FL is 64 and BS 1 when omitted; minus is S1, S2, S4, S10
(octal) for BS 1, 2, 3, 4; an Sn suffix is ORed into the sign byte.  The
formats are "(R) +-xx..xx Sn", the sign AFTER the radix.  Mode BU: "no
sign byte is formed", and "Any sign or sign byte (with S) written with
mode BU is ignored".  strap_asm wrote B and BU alike as a two's
complement integer until 2026-12-23.

CHECKS, each row under strap_asm and under the host STRAP II
(strap/strap2), against the value worked from the rule, then:
  sweep     every FL x BS x entry of SWEEP: wherever both assemblers
            accept, they give the same words (SWEEP_BOTH pins how many)
  refuse_*  strap_asm only: a byte size of 9 or 0, a field shorter than
            its sign byte, a decimal fraction with no (Fn) (p.29), a
            digit outside the radix, E under a radix entry mode (p.29,
            "must be written without the aid of E")

The host is not a witness for BS 0 or for FL < BS: it gives no sign byte
or raises a bare ValueError ("negative shift count"; found here, open).

MEASURED 2026-12-23, after the fix: 45 of 45.

INJECTIONS (2026-12-23, each applied to strap_asm.py, run, and the file
restored from its saved copy and cmp'd).  `sweep` FAILS in all eight; the
other rows that FAIL:
  1. _dd_binary_mode bypassed (the state before the fix): all strap_asm
     value rows but bu_control, and refuse_bs9, _bs0, _short_field.
  2. The minus always the low bit: strap_asm_ neg_bs4, neg_bs2, neg_bs3,
     neg_bs8_zone, discard_high, p29_b_field2, S_or_minus,
     op_radix_minus.
  3. The minus at the sign byte's top bit above BS 4: neg_bs8_zone,
     p29_b_field2.
  4. BS 8 when omitted: neg_ and pos_bs1_default, p29_d_fl64, _S1, _E.
  5. S replacing the minus, not ORed: S_or_minus.
  6. BU keeping its minus: bu_minus_ignored.
  7. The operation's radix not given to a signed field: op_radix_minus.
  8. No refusal of a field shorter than its sign byte:
     refuse_short_field.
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
]
REFUSE = [
    ('refuse_bs9', 'DD(B,16,9),5'),
    ('refuse_bs0', 'DD(B,16,0),5'),
    ('refuse_short_field', 'DD(B,4,8),5'),
    ('refuse_fraction', 'DD(B,16,4),1.5'),
    ('refuse_digit', 'DD(B,16,4),(8)19'),
    ('refuse_radix_E', '(8)DD(B,16,4),12E1'),
]
SWEEP = [
    '%sDD(%s,%s,%s),%s' % (r, m, fl, bs, e)
    for r in ('', '(8)') for m in ('B', 'BU')
    for fl in ('', '16', '24', '64')
    for bs in ('', '1', '2', '3', '4', '5', '8')
    for e in ('5', '-5', '+5', '0', '-0', '4096', '-4096', '432E1', '-12E2',
              '5S7', '-5S7', '5S377', '5 S 1 0', '(8)17', '(8)-17',
              '(8)+17S1', '(2)101S3', '(10) -972', '5,-6,7S1', '')]
SWEEP_BOTH = 2016     # 2,240 less the (8) rows of 4096 (a 9; both refuse) and
                      # of E (strap_asm refuses): 4 entries x 56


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
    for asm_name, asm in (('strap_asm', assemble), ('strap2', strap2)):
        for name, stmt, bits, want in ROWS:
            want_word = want << (64 - bits)
            try:
                got = words(asm, stmt)[0]
                check('%s_%s' % (asm_name, name), got == want_word,
                      '%s: got %016x want %016x' % (stmt, got, want_word))
            except AssemblerError as e:
                check('%s_%s' % (asm_name, name), False, '%s: %s' % (stmt, e))

    for name, stmt in REFUSE:
        try:
            check(name, False, '%s gave %016x' % (stmt, words(assemble, stmt)[0]))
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
