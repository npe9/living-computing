"""errtab7030.py -- Errtab (C22-6729 p.38, pp.176-179) for the 7030 STRAP II: the
texts of errtab.py's guide list as A8 characters.  Run, it rewrites the block
between its markers in decks/strap2_7030_pass2.strap.

    ERTX    an index word a message number: the text's first bit, its length in
            characters (count field); none for a SPARE one
    ERTP    the characters, one text after another
CHOSEN: the layout.  IBM's Errtab was a table of control words (p.38)."""
import os

from .a8 import a8
from .errtab import GUIDE

BEGIN = "! >>> ERRTAB: generated, do not edit (strap/strap2/errtab7030.py) <<<"
END = "! <<< ERRTAB end >>>"


def block():
    pool, rows = "", []
    for n in range(0, 151):
        t = GUIDE.get(n, "SPARE")
        if t == "SPARE":
            rows.append((n, 0, 5))
            continue
        rows.append((n, None, len(t)))
        rows[-1] = (n, len(pool), len(t))
        pool += t
    pool = "SPARE" + pool
    rows = [(n, 0 if GUIDE.get(n, "SPARE") == "SPARE" else at + 5, k) for n, at, k in rows]
    out = [BEGIN, "        CNOP"]
    for n, at, k in rows:
        out.append(f"{'ERTX' if not n else '':<8}XW, ERTP+{at // 8}.{8 * (at % 8)}, {k}, 0   ! {n}")
    pool = pool.ljust((len(pool) + 7) // 8 * 8)
    for i in range(0, len(pool), 8):
        w = "".join(f"{a8(c):02X}" for c in pool[i:i + 8])
        out.append(f"{'ERTP' if not i else '':<8}DD(BU,64), (16){w}")
    return "\n".join(out + [END]) + "\n"


if __name__ == "__main__":
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "decks",
                     "strap2_7030_pass2.strap")
    with open(p) as fh:
        s = fh.read()
    i, j = s.index(BEGIN), s.index(END) + len(END) + 1
    with open(p, "w") as fh:
        fh.write(s[:i] + block() + s[j:])
