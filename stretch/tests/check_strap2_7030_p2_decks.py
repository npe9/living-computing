#!/usr/bin/env python3
"""check_strap2_7030_p2_decks.py -- whole decks through the host's Pass 1 and
the 7030's Pass 2 (decks/strap2_7030_pass2.strap; step 6's acceptance).

  1. C22-6678-1 printed p.48, "PROGRAMMING EXAMPLE 2: CARD-TO-TAPE ROUTINE"
     (decks/mcpref_example2.strap), against THE MACHINE CODE STRAP II PRINTED
     beside it (version 03/15/64): verify_mcpref_example2_listing.py's own rows,
     60 of them, and its nine symbols.  An oracle that is IBM's, not the
     host's.  Its line 5 (LVE,,CW+1.0) is the one that test pins: the page
     prints 80 where every other print of an LVE gives B0.
  2. The same deck, and those of DECKS, against the host's Pass 2:
     check_strap2_7030_p2_passes.py's comparison.

With the argument ALL, on the emulator only: every deck in decks/ after Pass
2b, the count of differences by kind.

MEASURED INJECTIONS: check_strap2_7030_p2_passes.py's header.
"""
import contextlib
import glob
import io
import os
import sys

import check_strap2_7030_p2_lib as L
import check_strap2_7030_p2_passes as P
from check_strap2_7030_p2_lib import check

DECKS = ["mcpref_example2.strap", "problem_2_12.strap", "mcp_bootstrap_p268.strap"]


class Prog:
    """The stream as listing_oracle.py reads an assembled program."""

    def __init__(self, recs, st, mem):
        self.words, self.written = {}, {}
        for rs in recs.values():
            for kind, at, n, bits in rs:
                if bits is None:
                    continue
                for k in range(n):
                    a = at + k
                    bit = bits >> (n - 1 - k) & 1
                    self.words[a >> 6] = self.words.get(a >> 6, 0) | bit << (63 - (a & 63))
        self.symtab = {}
        for name, f in st.dictionary.items():
            if not name.startswith("\xff"):
                self.symtab[name] = (L.fget(mem, f, "ZVALB") + L.fget(mem, f, "ZVALI"))
        self.end_pc = None


def printed(asm, runner):
    """p.48's rows against the 7030's words and symbols."""
    lay = L.Layout(**P.SMALL)
    cards = L.deck_cards(open(os.path.join(L.DECKS, DECKS[0])).read())
    p1 = L.host_pass1(cards, lay, asm.word("AUVTAB"), asm.word("SYMCB"))
    mem, note = runner(asm, L.Handoff(p1, lay, asm).words(), (lay.vle, lay.free - lay.vle))
    if mem is None:
        return None, note
    bm = L.BitMem()
    bm.words = dict(mem)
    prog = Prog(P.stream(mem, lay), p1.st, bm)
    with contextlib.redirect_stdout(io.StringIO()):
        import verify_mcpref_example2_listing as V
        from listing_oracle import check_rows, render
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        n = check_rows(prog, V.ROWS, V.SYMBOLS, label="p.48 ")
    bad = [ln for ln in out.getvalue().splitlines() if not ln.startswith("PASS")]
    return (n, bad[:4], len(V.ROWS), render(prog, "000042.00", "000055.01 80")), note


def main():
    asm = P.asm_for("2b")
    got, note = printed(asm, P.suite)
    if got is None:
        check("p.48: the run", note, "ok")
    else:
        check(f"C22-6678-1 p.48: IBM's {got[2]} printed rows of machine code and nine symbols",
              got[:2], (0, []))
        check("p.48 line 5, LVE,,CW+1.0: B0, where the page prints 80 (pinned)", got[3],
              "000055.01 B0")
    for d in DECKS:
        cards = L.deck_cards(open(os.path.join(L.DECKS, d)).read())
        bad, h, note = P.compare(cards, "2b", asm, P.suite, L.Layout(**P.SMALL))
        check(f"{d}: {len(h.at)} units after Pass 2b, the host's table, counters, binary and "
              "messages", bad, [])
        print(f"INFO {note}")


if __name__ == "__main__":
    if sys.argv[1:] == ["ALL"]:
        P.wide(sorted(glob.glob(os.path.join(L.DECKS, "*.strap"))), ["2b"])
    else:
        main()
        L.finish()
