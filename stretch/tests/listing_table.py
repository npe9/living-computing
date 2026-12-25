"""listing_table.py -- a page's printed rows as a table, for the verify_*_listing.py
of the diagnostics' system (KA UL1, JA UC1A, KA UA1).

    P 7                                       a new PDF page
    100.40 4.40 80 000110.74 02 ; BB,$MB+...  location, machine code, statement
    212.14 1000 ; (8)DD(BU,12,8),1000         a DD of bare octal digits
    153.00 =1.00 ; DR(BU),(1)                 "=": a DR's length, or an END, checked
                                              by length() or not at all

A row "=" that begins with a name, "5663.00 = ; F1BI1: (IQSZ)DD...", has its location
checked against the symbol table: a text prints no code.

A DD's width is taken from its digits, three bits each, which is exact for these
programs' 6-, 12-, 24- and 48-bit fields.  32 and 64 bits print as 11 and 22
digits (listing_oracle.py).  A row may give another width: "0123:10".
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
from strap_asm import assemble                                  # noqa: E402
from listing_oracle import check_rows, finish, loc_bits, norm, render   # noqa: E402,F401


def parse(text):
    """[(location, printed, note[, width])], and the "=" rows apart."""
    rows, lengths, page = [], [], ""
    for ln in text.strip().split("\n"):
        if ln.startswith("P "):
            page = "PDF p." + ln[2:]
            continue
        left, note = ln.split(" ; ", 1)
        loc, code = left.split(" ", 1)
        w, b = loc.split(".")
        loc, note = f"{int(w, 8):06o}.{b}", f"{page} {note}"
        if code.startswith("="):
            lengths.append((loc, code[1:], note))
        elif ":" in code:
            code, width = code.split(":")
            rows.append((loc, code, note, int(width)))
        elif set(code) <= set("01234567") and len(code) not in (11, 22):
            rows.append((loc, code, note, 3 * len(code)))
        else:
            rows.append((loc, code, note))
    return rows, lengths


def check(deck, text, count, lengths=0):
    """Assemble decks/<deck>.strap and compare every row.  A DR's printed length
    is compared with the location of the next row that is not a filler."""
    with open(os.path.join(HERE, "..", "decks", deck + ".strap")) as fh:
        prog = assemble(fh.read())
    rows, eq = parse(text)
    fails = check_rows(prog, rows)
    named = 0
    for loc, code, note in eq:
        m = re.match(r"PDF p\.\d+ (\w+): ", note)
        if m:
            at = prog.symtab.get(m[1])
            fails += at != loc_bits(loc)
            if at != loc_bits(loc):
                print(f"FAIL {loc} {note}: {m[1]} is at {at and f'{at // 64:06o}.{at % 64:02o}'}")
        if " DR(" not in note and " DRZ(" not in note:
            continue
        end = loc_bits(loc) + loc_bits(code)
        after = sorted(loc_bits(r[0]) for r in rows + eq if loc_bits(r[0]) > loc_bits(loc))
        ok = bool(after) and end <= after[0] < end + 64
        named += 1
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {loc} {note}: {code} long, and the next row is there")
    if len(rows) != count or named != lengths:
        print(f"FAIL {len(rows)} rows and {named} lengths, expected {count} and {lengths}")
        fails += 1
    return prog, fails
