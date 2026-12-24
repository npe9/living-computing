"""common.py -- what the phases share: the error, the types, the built-in
functions of C22-6751 p.15 Fig. 2, and number conversion."""
from fractions import Fraction


class CompileError(Exception):
    """A source error.  IBM's messages are not held: the texts are ours."""

    def __init__(self, text, card=None):
        self.text, self.card = text, card
        super().__init__(text if card is None else "card %s: %s" % (card, text))


# C22-6751 p.15 Fig. 2: name -> (argument type, result type, least, most args)
BUILTIN = {
    'ABS': ('R', 'R', 1, 1), 'IABS': ('I', 'I', 1, 1),
    'AINT': ('R', 'R', 1, 1), 'INT': ('R', 'I', 1, 1),
    'AMOD': ('R', 'R', 2, 2), 'MOD': ('I', 'I', 2, 2),
    'AMAX0': ('I', 'R', 2, 99), 'AMAX1': ('R', 'R', 2, 99),
    'MAX0': ('I', 'I', 2, 99), 'MAX1': ('R', 'I', 2, 99),
    'AMIN0': ('I', 'R', 2, 99), 'AMIN1': ('R', 'R', 2, 99),
    'MIN0': ('I', 'I', 2, 99), 'MIN1': ('R', 'I', 2, 99),
    'FLOAT': ('I', 'R', 1, 1), 'IFIX': ('R', 'I', 1, 1),
    'SIGN': ('R', 'R', 2, 2), 'ISIGN': ('I', 'I', 2, 2),
    'DIM': ('R', 'R', 2, 2), 'IDIM': ('I', 'I', 2, 2),
    'SQRT': ('R', 'R', 1, 1),
}


def implicit(name):
    """p.5: I to N fixed point, any other letter floating point."""
    return 'I' if 'I' <= name[0] <= 'N' else 'R'


def int_word(n):
    """p.24: unnormalized, exponent +38, the integer in bits 12-49, sign 60."""
    if abs(n) >= 1 << 38:
        raise CompileError('fixed point constant %d is not less than 2**38 (p.5)' % n)
    return (38 << 53) | (abs(n) << 14) | (8 if n < 0 else 0)


def real_word(text):
    """p.23: a normalized floating point word.  CHOSEN: the nearest 48-bit
    fraction (IBM's compile-time conversion is not held; STRAP II's DD(N) is
    not used, see the doc's finding on `1.0`).  Zero is all zeros."""
    v = Fraction(text.replace('E', 'e'))
    return fraction_word(v)


def fraction_word(v):
    if v == 0:
        return 0
    neg, v = v < 0, abs(v)
    e = v.numerator.bit_length() - v.denominator.bit_length()
    if v >= Fraction(2) ** e:
        e += 1                          # now 2**(e-1) <= v < 2**e
    m = v / Fraction(2) ** e * (1 << 48)
    f = int(m)
    r = m - f
    if r > Fraction(1, 2) or (r == Fraction(1, 2) and f & 1):
        f += 1
    if f == 1 << 48:
        f, e = f >> 1, e + 1
    if abs(e) > 1023:
        raise CompileError('floating point constant out of range (p.5)')
    return (abs(e) << 53) | ((1 << 52) if e < 0 else 0) | (f << 4) | (8 if neg else 0)


def text_words(text):
    """p.20: eight characters to a word, left justified, filled with blanks
    (A8, strap/charsets.py)."""
    from charsets import A
    text = text + ' ' * (-len(text) % 8) if text else ' ' * 8
    out = []
    for i in range(0, len(text), 8):
        w = 0
        for c in text[i:i + 8]:
            if c not in A:
                raise CompileError('character %r is not in the 48-character set' % c)
            w = (w << 8) | A[c]
        out.append(w)
    return out
