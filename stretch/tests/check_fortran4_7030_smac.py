#!/usr/bin/env python3
"""check_fortran4_7030_smac.py -- the 7030 FORTRAN IV compiler's own source through the
7030 SMAC (decks/smac7030_shell.strap) with the compiler's own generators
(decks/fortran4_7030_macros.smac): the same STRAP II cards as strap/smac.py's, which
the other checks assemble.  The whole source, the parts under one phase or another each
once, in runs of as many cards as fit in core.

>>> RECONSTRUCTIONS: the compiler, the macros and both SMACs. <<<

GREEN 2026-12-25 by emu/with_emu.sh: 7,726 cards in, 17,070 out, in five runs.  Too long
for the suite on the Bluespec model, where it has not been run.
"""
import os
import sys
import tempfile

import check_fortran4_7030_lib as L
import check_smac7030 as c
import smac

ROOM = 5200                             # cards in and out that a run's core has room for


def runs(lib, cards):
    """[(cards in, cards out)] cut where a statement begins."""
    out, src, want = [], [], []
    k = 0
    while k < len(cards):
        n = k + 1
        while n < len(cards) and cards[n][:1] == '*':
            n += 1
        w = smac.expand(lib, '\n'.join(cards[k:n]))
        if src and len(src) + len(want) + n - k + len(w) > ROOM:
            out.append((src, want))
            src, want = [], []
        src, want, k = src + cards[k:n], want + w, n
    return out + [(src, want)]


def main():
    lib = L.macros()
    text = ''.join(L.deck(x) for x in ('lib', 'alone', 'link', 'num', 'smacgo') + L.PHASES)
    with tempfile.TemporaryDirectory() as tmp:
        for k, (src, want) in enumerate(runs(lib, L.cards(text)), 1):
            m = 'StretchFortran47030Smac%dTb' % k
            c.STEPS[m] = 400000000
            _, err, got, note = c.run_7030(m, lib, src, len(want) + 20, tmp)
            c.compare('part %d: %d cards of the compiler on the 7030 SMAC (QERR %s)' % (k, len(src), err),
                      got, want, note)
    L.fails = c.fails
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
