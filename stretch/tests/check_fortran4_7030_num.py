#!/usr/bin/env python3
"""check_fortran4_7030_num.py -- constants to machine words on the 7030
(decks/fortran4_7030_num.smac) against strap/fortran4/common.py, whose conversion is
exact (Python's Fraction): fixed point words (C22-6751 p.24), floating point words, the
nearest 48-bit fraction (CHOSEN; p.23 gives the form), and texts in A8 (p.20).

DRIVER, a phase of its own, reads the constants as a text between phases and leaves
their words at OUTFIL.  The floating point ones are edge cases and 300 random texts of up
to 19 digits, E-60 to E+59.

INJECTIONS, OBSERVED 2026-12-25 (--sub, 1 check):
  a tie always rounded up ("BZB, BF+.63, REA8" out): FAIL, 2 constants.
  what lies below the top four limbs forgotten ("+(BU,8), BSTK" out): FAIL, 1 constant.
GREEN on the emulator; NOT YET RUN ON THE BLUESPEC MODEL (it runs the emulator's binary).
"""
import random
import sys

import check_fortran4_7030_lib as L
from fortran4.common import int_word, real_word, text_words

DRIVER = '''PHASE   MPROC
        LVI, $12, TEXTB+1.0
NUM1    MCALL, RDREC
        MIE, $3, 0, NUM9
        LV, $7, $X3
        MCE, E0($7), KI, NUM2
        LV, $1, E0($7)
        KV, $1, KH
        BXE, NUM3
        MCALL, REALW, E1($7)
        B, NUM4
NUM2    MCALL, INTW, E1($7)
NUM4    L(BU,64), NUMW
        ST(BU,64)(V+I), 1.0($12)
        B, NUM1
NUM3    MCALL, TEXTW, E1($7), $X12
        LV, $12, $X4
        B, NUM1
NUM9    MRET
        CNOP
HROOM   SYN, 0
ATOMB   SYN, $
KI      MATOM, I
KR      MATOM, R
KH      MATOM, H
ATOME   SYN, $
PHTOP   SYN, $
        END, START
'''

EDGES = ['281474976710657.00000000000000001', '0.', '.0', '1.', '.1', '-.1', '3.14159265358979',
         '1.E0', '9.99999999E99', '1.E-100', '2.E300', '281474976710655.', '281474976710656.',
         '281474976710657.', '281474976710658.5', '562949953421313.', '562949953421315.',
         '562949953421311.', '.5', '1.E-300', '1.0E+10', '-123.456E-7', '8.9E307',
         '.00000000000000000001', '4.4501477170144023E-300']


def constants():
    random.seed(5)
    out = [('I', str(random.randrange(10 ** random.randrange(1, 12)))) for _ in range(40)]
    out += [('I', '-5'), ('I', '0'), ('I', '-0')] + [('R', x) for x in EDGES]
    for _ in range(300):
        d = ''.join(random.choice('0123456789') for _ in range(random.randrange(1, 20)))
        k = random.randrange(0, len(d) + 1)
        power = 'E%d' % random.randrange(-60, 60) if random.random() < .6 else ''
        out.append(('R', d[:k] + '.' + d[k:] + power))
    return out + [('H', 'A' * n) for n in range(1, 18)] + [
        ('H', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-*/=(),. $')]


def main():
    p = L.Program(L.substitution(sys.argv)(L.deck('lib') + L.deck('alone') + L.deck('num') + DRIVER))
    cs, want, at = constants(), [], {}
    for t, v in cs:
        at[len(want)] = (t, v)
        want += [int_word(int(v))] if t == 'I' else [real_word(v)] if t == 'R' else text_words(v)
    text = ['(%s %s)' % (t, '"%s"' % v if set(v) & set(' ()') else v) for t, v in cs]
    a, b = p.word('TEXTA'), p.word('TEXTB') + 1
    r = L.run(p, {a + k: w for k, w in enumerate(L.record_words(text))}, [(b, len(want))])
    bad = [(at.get(k), '%016x' % r.mem.get(b + k, 0), '%016x' % w) for k, w in enumerate(want)
           if r.mem.get(b + k) != w]
    L.result(r.done and not bad, '%d constants, %d words, %d instructions%s'
             % (len(cs), len(want), r.steps, '' if not bad else ': code %d, %d differ, %s' % (r.err, len(bad), bad[:4])))
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
