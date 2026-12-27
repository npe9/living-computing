#!/usr/bin/env python3
"""check_strap2_7030_listing.py -- OUTPUT's listing (OEDIT, NAMEIN, OPLIST, GNLOAD,
NUNDSY, ERRPRT: C22-6729 pp.88, 162-172) made on the 7030, IQS cards in and print
lines out (docs/strap2_7030_pass2.md, "The listing").

  1. C22-6678-1 printed p.48, its own IOD and PRNS cards and 44 lines a page: the
     location, the binary and the name of every row IBM PRINTED (P48 of
     check_strap2_listing.py, read in the ink), and the lines it stars.
  2. C28-6129 printed p.19's Fig. 3: IBM's 24 lines, every field.
  3. N28-1081 App. E: IBM's 25 lines, every field, and the four it stars.  The
     deck prints the 1961 form, so App. E's 1963 heading, its lower bound and its
     NULL are not there to compare.
  4. MCP printed p.265, lines 7-8 (docs/MCP_Mar63_250-445.pdf PDF p.16): an EXT
     prints no location, the statement after it 230747.55 and 0461724.
  5. ROUTES, the statements in error and the routes that halted until 2026-12-25:
     every line of the listing the host's (strap2/listing.py), and every column
     of every card, the flags and the messages.  This is a check of the two
     against each other: the CHOSEN rules are in the document.

MEASURED INJECTIONS, on the emulator (join7030.py's STRAP2_PASS1 and STRAP2_PASS2
name a changed copy), and the checks that then fail:
  P p.48's checks, F Fig. 3, A App. E, M p.265, E EXT, N NEGATIVE, D DDI, C COMMON, O NOTREL
  1 LNEW: no new page                                       P
  2 LUN8: no second '*'                                     P A E N D C O
  3 LSB2: the lower bound the first word used               P F N D
  4 ERRPRT: the messages not in order                       E N D C O
  5 LUNX: an EXT's piece not printed                        M E
  6 LUF1: the error flags not printed                       E
  7 LFLF: every flag bit of a floating number printed       F A C O
  8 VSP1: ZFLM's sign not taken                             E
  9 NAEX1: J - I without the 1                              E
 10 NBEXT: message 99 only for the last bit                 E
 11 NEXTP: a negative count moves the counter               E
 12 NBSLC: no message 90                                    N
 13 NADDI: the sign lost                                    D
 14 NADDI: an alphabetic datum's first 24 bits              D
 15 NADDI: a dds not known passed over                      D
 16 PUSCC: no message 142                                   C
 17 PUCOM: no message 141                                   C
 18 NAFPC: a FORTRAN job not seen                           C
 19 VSP1: a negative dimension not a magnitude              N
Not caught: NAMEIN keeping a name's trailing blanks, and GNLOAD not filling a name out
to eight (they print the same); NDR4 keeping a dimension's sign (the product is stored
without one).

RUN by run_program.sh (stretch/emu/with_emu.sh check_strap2_7030_listing.py for the
emulator).  On the Bluespec model since 2026-12-26.  With ALL, every deck's listing on
the disk against the host's, on the emulator's binary itself; N=n every nth.
"""
import difflib
import glob
import os
import re
import sys

import check_strap2_7030_join as T
import check_strap2_listing as IBM              # IBM's printed lines
from check_strap2_7030_p2_lib import check, deck_cards
from strap2.a8 import A8
from strap2.listing import BIN, LOC, NAME, STMT, listing_of

L = T.L
MODULE = "StretchStrap2x7030ListTb"
LETTER = {v: k for k, v in A8.items() if len(k) == 1 and ord(k) < 128}
PER = 44                                        # lines a page (C22-6678-1 p.48)
# the listing in core: LSST up to LSLIM, inside the one dump
AT, LIMIT = 37500, 41400
T.SMALL.update(UNITA=41500)


def card(name, stmt):
    return " " + name.ljust(8) + stmt


def cards_of(text):
    """`name statement` lines; a leading blank for no name."""
    return T.pad([card(*(ln.split(None, 1) if ln[0] != " " else ("", ln.strip())))
                  for ln in text.strip("\n").split("\n")])


ROUTES = {}
# an EXT's parameters: known, unknown in Pass 2a (Box 14J), one missing (106),
# negative (98), over 64 (99); all three given
ROUTES["EXT"] = """
 SLC,100.
A EXT(1,3,N3)
 L,$1,B
B EXT(,J1,N3)
 L,$1,B
 EXT(I1,J1)
 L,$1,B
C EXT(I1,J1,9)
 DD(BU,64),7,8
D L,$1,C
 SLC,A+100.
E EXT(,3,)
 L,$1,B
 EXT(-2,5)
 L,$1,B
 EXT(6,2)
 L,$1,B
F EXT(1,,70)
 L,$1,B
 EXT(M2,M9)
 L,$1,B
 EXT(3,V3)
 L,$1,B
K1 DD(BU,3),5
 EXT(3,,V3)
 L,$1,B
K2 DD(BU,3),5
 EXT(ZZ,,4)
 L,$1,B
G L,$2,A
N3 SYN,7
I1 SYN,4
J1 SYN,20
M2 SYN,-2
M9 SYN,9
H L(BU,8),C
H2 L(BU,8),K2
V3 SYN,H2-H
 END,A
"""
# negative dimensions and SLC's (90)
ROUTES["NEGATIVE"] = """
 SLC,100.
A DR(N),(-3,2)
B DR(BU,8),(-K,2)
C DRZ(N),-2
D L,$1,C
 SLC,-K.
E L,$1,D
G DR(BU,8),(-K2)
G1 DD(BU,3),5
 SLC,-90.
F L,$1,D
F2 L,$1,D
K SYN,3
K2 SYN,F2-F
 END,F
"""
# DDI's: negative, floating (132), alphabetic, a dds known later (132) and known
ROUTES["DDI"] = """
 SLC,100.
A DDI(BU,8),12
B DDI(B,8),-12
C DDI(N),1.5
D (A*)DDI(BU,8,8),ABCDE*
D1 (A*)DDI(BU,8,8),Z*
D2 (IQS*)DDI(BU,8,6),ABC*
D3 (A*)DDI(BU,8,N),AB*
E DDI(BU,N),7
E1 DDI(BU,M),7
F DDI(BU,24),-0
G LI,A
 LI,B
 LI,D
 LI,D1
 LI,D2
H1 L,$1,B
N SYN,8
M SYN,H1-G
 END,G
"""
# TYPE,GO,FORTRAN; a COMBLOCK without a name (141); SLCRCOM of no common (142)
ROUTES["COMMON"] = """
 PUNREL
 PUNFPC,5,6
AA ENTER,A
 PUNCDC
C1 COMBLOCK,10
 COMBLOCK,7
A L,X
 SLCRCOM,C1
X DD,1,2
 SLCRCOM,A
Y DD,3
 SLCRCOM,9
Z DR(N),2
 SLC,20.
 L,Y
 L,X
 FEND,A
"""
ROUTES["NOTREL"] = """
 SLC,41.
C1 COMBLOCK,10
 SLCRCOM,A
A L,X
X DD,1,2
 END,A
"""
P265 = """
 SLC,(8)230747.55
 EXT(0,18)
 B,YC11ST
YC11ST SYN,(8)230752.0
 END,0
"""


def p48():
    with open(os.path.join(L.DECKS, "mcpref_example2.strap")) as fh:
        kept = [s for s in fh.read().splitlines()
                if not s.startswith("        SLC, (8)41.0") and not s.startswith("RON     SYN")]
    return T.pad(["BRON      IOD,TAPE,EXIT,,,ODD,HD,CSAVE", card("", "PRNS")]
                 + deck_cards("\n".join(kept)))


def lines_of(words, n):
    out = []
    for k in range(n):
        b = b"".join(x.to_bytes(8, "big") for x in words[17 * k:17 * k + 17])
        out.append("".join(LETTER.get(x, "?") for x in b[1:133]).rstrip())
    return out


def run(cards, module):
    """The suite's run with a listing in core: (image, memory, its lines)."""
    joined = T.J.joined

    def with_listing(*a, **kw):
        text = joined(*a, **kw)
        for cell, v in (("LSST", AT), ("LSLIM", LIMIT)):
            text, n = re.subn(rf"^{cell} +XW, 0, 0, 0$", f"{cell:<8s}XW, {v}.0, 0, 0", text,
                              flags=re.M)
            assert n == 1, cell
        rows = text.split("\n")                         # COMREC word 9: the lines a page
        i = next(k for k, r in enumerate(rows) if r.startswith("COMREC ")) + 9
        assert rows[i] == "        DRZ(BU,64), 16", rows[i]
        rows[i] = f"        DD(BU,64), {PER << 24}\n        DRZ(BU,64), 15"
        return "\n".join(rows)
    T.J.joined = with_listing
    try:
        img, mem, r = T.suite_run(cards, module)
    finally:
        T.J.joined = joined
    if r.returncode or not mem:
        return img, mem, [(r.stdout + r.stderr)[-500:]]
    words = [mem.get(a, 0) for a in range(AT, LIMIT)]
    n = next((k for k in range(len(words) // 17) if not any(words[17 * k:17 * k + 17])
              or words[17 * k] == 0xAAAAAAAAAAAAAAAA), 0)
    return img, mem, lines_of(words, n)


def host_lines(cards):
    p2, _msgs = T.host(cards)
    p2.lists = p2.nundsy()
    text = listing_of(p2, p2.p1.print_names, mark="*", star="punch", lines_per_page=PER).text()
    return [w.rstrip() for w in text.split("\n") if w.strip()]


ROW = re.compile(r"^[ \d]\d\*")


def fields(lines):
    """[(number, location, binary, name, statement, starred)] of the numbered lines."""
    out = []
    for s in lines:
        if not ROW.match(s):
            continue
        s = s.ljust(133)
        where, name, stmt = s[LOC:BIN], s[NAME:STMT], s[STMT:]
        if name.strip() and s[STMT - 1] != " ":        # a long one has the line to itself
            name, stmt = s[NAME:], ""
        out.append((int(s[:2]), where.replace("*", "").strip(), s[BIN:NAME].strip(), name.strip(),
                    IBM.squeeze(stmt.strip().replace("'", "-")), "*" in where))
    return out


def against_ibm(label, rows, want, stars=None):
    check(f"{label}: IBM's {len(want)} printed lines, every field",
          [(g[:5], w) for g, w in zip(rows, want) if g[:5] != w][:4] + [len(rows)], [len(want)])
    if stars is not None:
        check(f"{label}: the lines with the second '*'", [r[0] for r in rows if r[5]], stars)


def main():
    img, mem, lines = run(p48(), MODULE + "0")
    rows = fields(lines)
    bad = [(g[1:4], w) for g, w in zip(rows[2:], IBM.P48) if g[1:4] != w]
    check(f"C22-6678-1 p.48: IBM's {len(IBM.P48)} rows, location, binary and name (line 5's LVE as "
          "check_strap2_listing.py pins it)", (len(rows) - 2, bad[:4]), (len(IBM.P48), []))
    check("p.48's first two lines", [r[3:5] for r in rows[:2]],
          [("RON", "IOD,TAPE,EXIT,,,ODD,HD,CSAVE"), ("", "PRNS")])
    check("p.48: the lines with the second '*'", [r[1] for r in rows if r[5]],
          ["000054.00", "000056.00", "000131.00", "000142.00", "000145.00"])
    check("p.48: a new page after line 44", [r[0] for r in rows], [*range(1, 45), *range(1, 26)])
    check("p.48: the host's listing, every line", list(difflib.unified_diff(
        host_lines(p48()), [s for s in lines if s], lineterm="", n=0))[:8], [])
    _i, _m, lines = run(T.pad(IBM.FIG3_CARDS), MODULE + "1")
    against_ibm("C28-6129 p.19 Fig. 3", fields(lines), IBM.FIG3)
    check("Fig. 3's bounds", [s for s in lines if "MEMORY BOUND" in s],
          ["000077.00 LOWER MEMORY BOUND", "000115.00 UPPER MEMORY BOUND"])
    _i, _m, lines = run(T.pad(IBM.APPE_CARDS), MODULE + "2")
    against_ibm("N28-1081 App. E", fields(lines), IBM.APPE, [17, 19, 23, 25])
    _i, _m, lines = run(cards_of(P265), MODULE + "3")
    check("MCP p.265, lines 7-8: EXT(0,18) and B,YC11ST", [r[1:5] for r in fields(lines)[1:3]],
          [("", "", "", "EXT(0,18)"), ("230747.55", "0461724", "", "B,YC11ST")])
    for k, (name, text) in enumerate(ROUTES.items()):
        cards = cards_of(text)
        img, mem, lines = run(cards, f"{MODULE}{k + 4}")
        if len(lines) < 5:
            check(f"{name}: the run", lines, "ok")
            continue
        got = [s for s in lines if s]
        check(f"{name}: {len(got)} lines, the host's", list(difflib.unified_diff(
            host_lines(cards), got, lineterm="", n=0))[:12], [])
        check(f"{name}: every column of every card, the flags and the messages",
              T.differences(img, mem, cards), [])
        text = {v: c for c, v in T.CARD.items()}
        first = ["".join(text.get(v, "?") for v in c).rstrip() for c in T.cards_out(img, mem)[:2]]
        if name == "COMMON":
            check("a FORTRAN job's first card, and no LIM card", (first[0], first[1][:12]),
                  ("B        TYPE,GO,FORTRAN", first[1][:12] if "LIM" not in first[1] else "no LIM"))


def arcs_lines(disk, arc):
    out = []
    while True:
        w = disk(arc)
        out += lines_of(w[2:], w[0] >> 18 & 0o777777)
        if w[0] >> 38 & 1:
            return out
        arc = w[0] >> 46


def corpus(step):
    """Every deck on the disk: the listing's arcs from 1200, the name file's from
    1100 toward zero (COMREC words 9 and 13)."""
    T.DISK.update(PUNCH=1, PUNCHL=1)
    img = T.disk_image(6)
    c = img.word("COMREC")
    img.words[c + 9] = 1200 << 46 | 3 << 36 | 11 << 32 | PER << 24
    img.words[c + 13] = 1100 << 46
    equal, other, steps = 0, [], 0
    for path in sorted(glob.glob(os.path.join(L.DECKS, "*.strap")))[::step]:
        name = os.path.basename(path)[:-6]
        if name.startswith("strap2_7030"):
            continue
        with open(path) as fh:
            cards = T.pad(deck_cards(fh.read()))
        _mem, n, line, disk = T.on_disk(img, cards)
        steps += n
        diff = [s for s in difflib.unified_diff(
            host_lines(cards), [s for s in arcs_lines(disk, 1200) if s], lineterm="", n=0)
            if s[0] in "+-" and s[:3] not in ("+++", "---")]
        pinned = re.compile(r"\+PAGE .* (%s)$" % "|".join(map(str, sorted(T.PINNED))))
        diff = [s for s in diff if not pinned.match(s)]     # messages the host does not give
        if diff:
            other.append(name)
            print("DIFF", name, line, diff[:6], flush=True)
        else:
            equal += 1
    print(f"INFO {equal} listings the host's, but for messages {sorted(T.PINNED)}; {len(other)} not: "
          f"{other}; {steps} instructions")


if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[-1] == "ALL":
        corpus(int(sys.argv[1][2:]) if sys.argv[1].startswith("N=") else 1)
    else:
        main()
        L.finish()
