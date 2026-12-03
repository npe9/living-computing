#!/usr/bin/env python3
"""check_strap2_dd_paren.py -- the host's numeric DD reads its parentheses as
MQDD's chart does, one character at a time, never past the one in $3.

Source, read in the ink 2026-12-03: C22-6729 chart CJ p.98 and CK p.99 (MQDD
Boxes 6-37), its text p.100, p.21 (Bem's Fn and radix codes), MQDNUM's chart
CF p.104 (Boxes 3-5, 10, 15), DNUM's chart CD p.108 (Box 7), p.177 (message
65); C28-6129 printed pp.27-30 (PDF 31-34).

Before this, pass1.py's _field_entry read the card past the '(' to its ')'
(only to column 72), and getfld.py's _peek_gp read past blanks and digits for
a '.', to decide a field's entry mode, radix or g.p.; a 7030 GETCHA gives one
character in $3 and keeps no pushback.  Now:
  Box 7 '(' at the field's start: Box 14 MQDEMB, p.100: "If there was a left
    parenthesis, it is followed by either a radix or GP.  This number is
    evaluated by Mqdemb, using CPLTNM".  pass1.py _mqdemb reads '(' then
    '.' (a g.p., (.n) or (.n,r)), 'F' (Fn, p.21's Bemv; C28-6129 p.28 b's
    "(F20) 767.52"), or digits, then ')' (a radix) or ',.' ((r,.n), C28-6129
    p.30).  Anything else is message 65.  So an arithmetic parenthesis at a
    field's start, which the old host evaluated, is refused (CHOSEN, as the
    chart: no deck writes one; 69,065 of the corpus's 131,074 numeric fields
    begin with '(', and every one is a radix).
  Box 9 "IS NEXT CHARACTER A DECIMAL POINT, HEX OR NUM CHAR": CHOSEN, a
    digit, A-F, a point, + - (MQDNUM Box 15, DNUM Box 7) or $ (MQDNUM Box
    10, CPLTSY; C28-6129 p.28's "$PI").  Otherwise no datum: zero, and the
    field goes on at Box 25 (S) or 26 (X).  The old host refused S10 alone (66).
  Boxes 27-28, 33, 36-37: '(' after the datum, S and X is a g.p., or message
    65 ("another radix at this point would be an error", p.100).
  A field's (Fn) or (r) overrules the operation's whole (C28-6129 p.29 a).

The change keeps every deck: all 907 decks under decks/ give the same Pass 1
memory (the units, numeric DD entries among them), image, messages, punch
deck, listing and symbol-table bits before and after (a digest of each, each
deck in its own process, 2026-12-03).  So the checks below are the inputs
where the two rules differ, and controls.

MEASURED INJECTIONS, 2026-12-03, pass1.py, each reverted by the inverse patch
and compared byte for byte, PYTHONDONTWRITEBYTECODE=1; control: all 13 checks
pass.  OBSERVED:
  HEAD's pass1.py and getfld.py          FAIL the split (1 / 6) (66), the
    (_field_entry, _peek_gp; run in a    split (F2 / 1) (the Fn read as F2),
    copy of the tree)                    S10 alone (66), (8)(1+2) (3),
                                         (1+2)*3 (9); the split g.p. passes
                                         (_peek_gp needed only the point)
  a field's radix keeps the op's Fn      FAIL (F7) then (8)17 only (and
                                         check_strap2_dd.py's p.29 a, p.30 a)
  $ not a number's start (Box 9)         FAIL $PI/4 only
  a radix after the datum taken for a    FAIL 17(8) only (66, not 65)
    g.p. (only (Fn) is 65)
  - not a number's start (Box 9)         FAIL -17 only (67)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
import strap2                   # noqa: E402

fails = 0
ORG = 0o100


def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}: got {got!r}" + ("" if ok else f", want {want!r}"))


def words(*cards, n=1):
    """The DD's first n words, or the first fatal message (strap2.assemble's
    rule).  The cards are given as card images, a continuation as
    check_strap2_getfld_paren.py writes it."""
    try:
        p2 = strap2.compile_cards(["         SLC,(8)100.0"] + list(cards) +
                                  ["         END,(8)100.0"])
    except Exception as x:          # noqa: BLE001  StrapError
        return "refused: " + str(x).split(":")[0].replace("message ", "")
    for number, _text, _unit, fatal in p2.msg.items:
        if fatal:
            return f"refused: {number}"
    return [oct(p2.image.words.get(ORG + k, 0)) for k in range(n)]


def stmt(s):
    return "         " + s


def cont(s):
    return "*        " + s


check("control: DD(BU),(16)FF", words(stmt("DD(BU),(16)FF")), [oct(255)])
check("a radix split across a continuation card, (1 / 6)FF",
      words(stmt("DD(BU),(1").ljust(72), cont("6)FF")), words(stmt("DD(BU),(16)FF")))
check("an Fn split across a continuation card, (F2 / 1)-343.7",
      words(stmt("DD(U),(F2").ljust(72), cont("1)-343.7")),
      words(stmt("DD(U),(F21)-343.7")))
check("a g.p. split across a continuation card, 572(.5 / 9)1",
      words(stmt("DD(N),572(.5").ljust(72), cont("9)1")), words(stmt("DD(N),572(.59)1")))
check("a field's (8) overrules the operation's (F7) whole: (F7)DD(B,,4),(8)17",
      words(stmt("(F7)DD(B,,4),(8)17")), words(stmt("DD(B,,4),(8)17")))
check("control: a field's (F7) under an operation's radix-free DD",
      words(stmt("DD(B,,4),(F7)1.5")), words(stmt("(F7)DD(B,,4),1.5")))
check("Box 9: S10 alone is no datum, zero with its sign byte (the old host: 66)",
      words(stmt("DD(N),S10")), words(stmt("DD(N),0S10")))
check("Box 9: a sign begins a number, -17 (as 17S10, C28-6129 p.29's BS = 4)",
      words(stmt("DD(B,,4),-17")), words(stmt("DD(B,,4),17S10")))
check("Box 9: $ begins a number, $PI/4 (C28-6129 p.28), the word 0.C90FDAA22168... "
      "exponent 0", (words(stmt("DD(N),$PI/4"))[0][:13]), oct(0xC90FDAA22168 << 4)[:13])
check("Boxes 28, 33, 37: a radix after the datum is message 65, 17(8)",
      words(stmt("DD(BU),17(8)")), "refused: 65")
check("Boxes 9, 28, 33, 37: (8)(1+2), a second parenthesis that is not a g.p., 65 "
      "(the old host: 3)", words(stmt("DD(BU),(8)(1+2)")), "refused: 65")
check("Box 14: (1+2)*3, a field's first parenthesis is a radix, Fn or g.p. "
      "(p.100), 65 (the old host: 9)", words(stmt("DD(BU),(1+2)*3")), "refused: 65")
check("control: (8)(.5)1, a g.p. after a field's radix, as (.5)1 under (8)DD",
      words(stmt("DD(BU),(8)(.5)1")), words(stmt("DD(BU),(.5)1")))

print("ALL CHECKS PASSED" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
