"""bcd.py -- the 1401's characters: six-bit codes (B A 8 4 2 1), card punches
and the ASCII used for them here.

A24-1403-5, Figure 267, p.170 (read as text through a web fetch, not as a page
image), and C22-6678-1 pp.11, 39 for the codes MCP's side states.  Columns are
twelve bits, row 12 the highest (strap/cards.py).

CHOSEN: the ASCII letters for the graphics ASCII lacks; and what the binary
READ leaves in 001-080 for a column that is no character's punches.  A24-3071
p.1-5 says only that such columns are "hash"; here it is the OR of the codes
of the rows.  No program below depends on the hash, but a test for a B in
column 1 can be passed by a column that is not a B.
"""
ASCII = (" 1234567890#@:>~" "^/STUVWXYZ|,%=\\\"" "-JKLMNOPQR!$*];_" "&ABCDEFGHI?.)[<}")
assert len(set(ASCII)) == 64
CODE = {c: i for i, c in enumerate(ASCII)}
BLANK, GROUP_MARK, TAPE_MARK, SUBSTITUTE = 0, 63, 15, 16
ROWS = (12, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9)


def text(codes):
    return "".join(ASCII[c] for c in codes)


def codes(s):
    return [CODE[c] for c in s]


def punches(code):
    """The twelve-bit column of a character (blank 0, 0 punched in row 0)."""
    if code == 0:
        return 0
    zone, digit = code >> 4, code & 15
    rows = {0: [], 1: [0], 2: [11], 3: [12]}[zone]
    if code == CODE["0"]:
        rows = [0]
    elif digit == 10:                       # 11-0 and 12-0
        rows = rows + [0] if zone != 1 else [0, 2, 8]
    elif digit > 10:
        rows = rows + [digit - 8, 8]
    elif digit:
        rows = rows + [digit]
    return sum(1 << 11 - ROWS.index(r) for r in rows)


def hashed(col):
    """The BCD image of a column in 001-080."""
    if col == 0x200:                        # row 0 alone is the digit 0
        return CODE["0"]
    if col & 0xE00 in (0xA00, 0x600) and not col & 0x1FF:
        return (0x30 if col & 0x800 else 0x20) | 10     # 12-0, 11-0
    code = (48 if col & 0x800 else 0) | (32 if col & 0x400 else 0) | (16 if col & 0x200 else 0)
    for d in range(1, 10):
        if col >> 9 - d & 1:
            code |= d
    return code


def card(s):
    """A card of text in the 1401's punches: 80 columns."""
    if len(s) > 80:
        raise ValueError("a card of %d columns" % len(s))
    return [punches(CODE[c]) for c in s.ljust(80)]


def image(cols):
    """The 160 characters of a column-binary card on tape: rows 12-3, then
    rows 4-9, of column 1, column 2 ... (C22-6678-1 p.39)."""
    return [x for c in cols for x in (c >> 6, c & 63)]


def columns(chars):
    return [chars[i] << 6 | chars[i + 1] for i in range(0, len(chars), 2)]
