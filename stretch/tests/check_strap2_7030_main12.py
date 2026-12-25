#!/usr/bin/env python3
"""check_strap2_7030_main12.py -- the 7030 STRAP II's Pass 1 as a whole over
80 card blocks: the rest of chart AE's routes (step 4d), MAIN's Boxes 7-9 and
19-22, the error message routine (step 4b-iv) and PASS1 with INTOUT and END
(step 4e), in decks/strap2_7030.strap.

WHAT RUNS.  PASS1 once over all the cards, by check_strap2_7030_pass1.py's
driver (suite_run).  Written and run on the emulator (stretch/emu/with_emu.sh
check_strap2_7030_main12.py), 2026-12-24; NOT YET RUN ON THE BLUESPEC MODEL.

THE ORACLE.  Not the host, which has no counterpart of much of this: each block
below has the units it should make, worked by hand from the pages (C22-6729's
charts CA, CB, DA, DB, DD, DF-DG, DI, BE-BF and their text, and pp.21-27, 32;
docs/strap2_7030.md has every CHOSEN reading).  Only the coded expression of a
plain address field is the host's GETFLD's (field_bits), and the op tables
are optab7030.py's.
  tables    BITCB's block and the words precoded in the deck, made again
  units     the unit file from its first control word: all eight words, the
            coded area and the print image of each, bit for bit
  D vles    Fig. 27's entries of the named DRs; ZDIMX: their ZDIMN and ZDIMX
  last word INTOUT's end of file
  list      ERR's list (Figs. 3, 5): Unit, Field, number, in order
  names     the dictionary, tails and $00 among them; kinds, IODs: the
            entries' ZKIND, dds and values; $00: Box 61's entry

THE HOST DIFFERS, and is not asked (measured 2026-12-24).  It gives no message
for DR(N),2,3 (52), DR,5 (46), EXT(1) and EXT(1,2,3,4) (107), SLCR,5,6 (40),
UNTAIL,(4) with no tail (58), PUNSYM,9X (64), SEM,3,ZZ (111) or a name on SLC
(41); 1 for $$B,2 (30) and )B,1 (29); 59 for TAIL,+ (62).  It raises where the
deck gives the message and goes on: DR(N),(2,3 (54), GETFLD's errors, and 61
for TAIL,(Q)G and TAIL,(2G (60).  All OPEN for the host.

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.

MEASURED 2026-12-24, on the emulator: 94 units, 40 messages, 14 names; 0.32M
instructions.  Injections, each into a copy of the deck (STRAP2_7030_DECK),
run on the emulator's binary with this file's main() and with
check_strap2_7030_pass1.py's compare() over eight whole decks (mcp_bootstrap
p2, p43, p98, p269; mcpref_example2; ssip_sip17_reset; add_family_signs;
ja_bm6a_unique_adr).  Control: every check passes, 8 of 8 decks match.  For
each: the checks here that FAIL; how many of the eight decks differ.  All 43 are
caught, 42 of them here (22 by the whole decks); 43 is caught by the whole
decks alone.  39 was not caught until the continuation cards here got IDs of
their own.
  1 Box 19: MIBA never (every BI illegal)              units, list; 6
  2 MIBA Box 14: BIZ bit 29 alone, as the chart        units; 2
  3 MIBA Box 15C: six characters passed over, as drawn units, list; 0
  4 MIBA Box 15A NO to Box 17, as drawn                units, list, kinds; 0
  5 MBSPEC: no 129                                     list; 0
  6 MQL: ZIFP2 left off                                units; 8
  7 MQL: a g.p. allowed                                units, list; 0
  8 MQR: no 46                                         list; 0
  9 MQR Box 6: ZIOTPT not set                          units; 2
 10 MQR Box 4: a named DR in the unit                  units, D vles, ZDIMX; 2
 11 MDIMRF Box 15: no padding                          units; 0
 12 MDIMRF Box 16: the count one short                 units, D vles, ZDIMX; 2
 13 MDIMRT Box 24: ID S for D                          D vles; 2
 14 Box 49: ZDIMX at the count                         ZDIMX; 2
 15 MX Box 13: nothing for N                           units; 1
 16 MX Box 11: the second unit not marked              units; 1
 17 MA9H: an EXT's end of card forgets it              units; 1
 18 MPUNID: Gcaz left off                              units; 0
 19 MQP Box 5: no length                               units; 0
 20 MQM: bit n-1                                       units; 1
 21 MIOD: the type field kept                          units, list; 0
 22 Box 32: Fiod never on                              list; 0
 23 MQTAIL: always level 1                             units, list, names; 0
 24 TLGET: a tail there already gets a new number      units; 1
 25 CPLTSY Box 24: a null tail does not zero its level units; 1
 26 MSADD: a name without its tails                    names; 1
 27 Boxes 31-33: the levels never fall                 list, names; 0
 28 MSYFRM: a pseudo-op's entry with a dds, no 41      list, kinds; 1
 29 MDUP: the card read ahead not stacked              units, list; 0
 30 XINS: the copies keep the name                     units; 0
 31 ERR: Field always 0                                list; 0
 32 Box 2: MFIELD not zeroed                           list; 0
 33 GFERR: the expression so far kept, no null         units; 0
 34 MA7S: $ not kept                                   units, list; 1
 35 MA7: a named comment is a comment unit             D vles; 0
 36 Box 42: the semicolon kept in the image            units; 0
 37 GETCHA: no mark at a continuation card             units; 0
 38 Box 44: ZILCFD after the rounding                  units; 8
 39 the card ID of the card the statement ends on      units; 0
 40 INTOUT: the count one short                        units; 8
 41 Box 60: no last control word                       last word; 8
 42 Box 61: $00's vle keeps the ID S                   $00; 8
 43 MJ8: 12 over 8 for CC too                          NOTHING; 1
Not covered: messages 10 (Bsyst full), 83 (a symbol too long for its tail) and
146 (a DUPLI within the repeat); the halts 18 to 21.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
sys.path.insert(0, HERE)
import check_strap2_7030_pass1 as PA                # noqa: E402  (first: its A8 names)
from strap2 import optab7030 as O                   # noqa: E402
from strap2 import optable as T                     # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2.a8 import A8                            # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from check_strap2_7030 import card                  # noqa: E402
from check_strap2_7030_main2 import field_bits, exp12    # noqa: E402
import strap_asm                                    # noqa: E402

MODULE = "StretchStrap2x7030Main12Tb" + os.environ.get("STRAP2_7030_TAG", "")
TB = PA.TB
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:600]}")


def a8s(text):
    return "".join(bits_of(A8[c], 8) for c in text)


def sym(text):
    """A symbol alone as a field; a tail's bytes written <n>."""
    codes = []
    for part in re.findall(r"<\d+>|.", text):
        codes.append(int(part[1:-1]) if part[0] == "<" else A8[part])
    return "1000100" + bits_of(len(codes), 7) + "".join(bits_of(c, 8) for c in codes) + "0000"


F = field_bits
NULL = "111100"
PADDED = "1111" + "1" * 18 + "00"                   # Box 15: 24 bits


def dims(n, *exprs):
    return bits_of(n, 5) + "0" + "".join(exprs)


ILL = "illegal"                                     # p.22's SIC,$15; BE,0
# (the block's name, its statement fields, the units, each:
#  (op, fields of Fig. 20 that are not as the op's own, the coded bits,
#   the messages as (number, Field), the print image))
# ZIFALL is on, ZIFP2, ZIFBO off, everything else 0 unless said.
ON = {"ZIFP2": 1, "ZIFBO": 1, "ZIFALL": 0}          # an instruction, MQR, MX
P2 = {"ZIFP2": 1, "ZIFALL": 0}                      # MQL (p.27)
N64 = {"ZIDDS": 0o6004, "ZIFDSF": 1}
N64X = {"ZIDDS": 0o6004, "ZIFDSF": 1, "ZIFDDS": 1}
BU8 = {"ZIDDS": 0o12210, "ZIFDSF": 1, "ZIFDDS": 1, "ZIFFLF": 1}


def ins(op, n, coded, image, msgs=(), **f):
    """An instruction with n fields."""
    return (op, dict(ON, ZINFLD=n, ZILBO=T.lookup(op).length, **f), coded, msgs, image)


BLOCKS = [
    # -- MIOD (chart CB): legal first, the reference numbers 1, 2, 3
    ("RON", ["IOD,TAPE,EXIT"], [("IOD", {"ZINFLD": 1, "ZILPMS": 1}, F("EXIT"), [],
                                 "IOD,TAPE,EXIT")]),
    ("", ["IOD,TAPE"], [("IOD", {"ZILPMS": 2}, "", [(103, 0), (104, 1)], "IOD,TAPE")]),
    ("NULLX", ["IOD,TAPE,"], [("IOD", {"ZILPMS": 3}, "", [(143, 2)], "IOD,TAPE,")]),
    ("", ["REEL,A"], [("REEL", {}, "", [], "REEL,A")]),
    ("RL", ["REEL,A"], [("REEL", {}, "", [(105, 0)], "REEL,A")]),
    # -- MQL
    ("", ["SLC,100.0"], [("SLC", dict(P2, ZINFLD=1), F("100.0"), [], "SLC,100.0")]),
    ("", ["REEL,B"], [("REEL", {}, "", [(102, 0)], "REEL,B")]),      # FIOD on now
    ("", ["SLC"], [("SLC", P2, "", [], "SLC")]),
    ("", ["SLCR,5,6"], [("SLCR", dict(P2, ZINFLD=1), F("5"), [(40, 2)], "SLCR,5,6")]),
    ("", ["PUNFPC,1.0,2.0"], [("PUNFPC", dict(P2, ZINFLD=2), F("1.0") + F("2.0"), [],
                               "PUNFPC,1.0,2.0")]),
    ("PSEUD", ["SLC,A"], [("SLC", dict(P2, ZINFLD=1), F("A"), [(41, 1)], "SLC,A")]),
    ("", ["SLC,5(.3)1"], [("SLC", dict(P2, ZINFLD=1), F("5"), [(108, 1)], "SLC,5(.3)1")]),
    # -- MQR and MDIMRF: unnamed, in the unit; named (D2), in the vle table
    ("", ["DR(N),(2,3)"], [("DR", dict(ON, ZINFLD=1, VF=0, **N64X), dims(2, F("2"), F("3")), [],
                            "DR(N),(2,3)")]),
    ("", ["DRZ(BU,8),A+1"], [("DRZ", dict(ON, ZINFLD=1, VF=0, **BU8), dims(1, F("A+1")), [],
                              "DRZ(BU,8),A+1")]),
    ("", ["DR(BU,L),4"], [("DR", dict(ON, ZINFLD=1, VF=len(F("L")), ZIDDS=0o12010, ZIFDSF=1,
                                      ZIFDDS=1, ZIFSFL=1), F("L") + dims(1, F("4")), [],
                           "DR(BU,L),4")]),
    ("", ["DR,5"], [("DR", dict(ON, ZINFLD=1, VF=0, **N64), dims(1, F("5")), [(46, 0)], "DR,5")]),
    ("", ["DR(N)"], [("DR", dict(N64X, ZIFBO=1), "", [], "DR(N)")]),
    ("", ["DR(N),(2,,3)"], [("DR", dict(ON, ZINFLD=1, VF=0, **N64X),
                             dims(3, F("2"), PADDED, F("3")), [], "DR(N),(2,,3)")]),
    ("", ["DR(N),2,3"], [("DR", dict(ON, ZINFLD=1, VF=0, **N64X), dims(2, F("2"), F("3")),
                          [(52, 1)], "DR(N),2,3")]),
    ("", ["DR(N),(2,3"], [("DR", dict(ON, ZINFLD=1, VF=0, **N64X), dims(2, F("2"), F("3")),
                           [(54, 1)], "DR(N),(2,3")]),
    ("D2", ["DR(N),(7,K2)"], [("DR", dict(ON, ZINFLD=1, VF="D2", **N64X), "", [],
                               "DR(N),(7,K2)")]),
    # -- Boxes 7-9: comments, empty statements, the made-up DRZ(N),1
    ("", ["'A COMMENT, B;"], [("PRNOR", {}, "", [], "'A COMMENT, B")]),
    ("NC", ["'X"], [("DRZ", dict(ON, ZINFLD=1, VF="NC", **N64X), "", [], "'X")]),
    ("", [""], [("PRNOR", {}, "", [], "")]),
    ("NB", [""], [("DRZ", dict(ON, ZINFLD=1, VF="NB", **N64X), "", [], "")]),
    ("", ["B,1;;B,2"], [ins("B", 1, F("1"), "B,1"),
                        ("DRZ", dict(ON, ZINFLD=1, VF=0, **N64X), dims(1, F("1")), [], ""),
                        ins("B", 1, F("2"), "B,2")]),
    # -- MX: written both ways; N not written; one missing, one too many; the
    # second unit marked, on the card and on the next
    ("", ["EXT(1,2,3)B,9"], [("EXT", dict(ON, ZINFLD=3), F("1") + F("2") + F("3"), [],
                              "EXT(1,2,3)"), ins("B", 1, F("9"), "B,9", ZIEXT2=1)]),
    ("", ["EXT,(0,18)"], [("EXT", dict(ON, ZINFLD=2), F("0") + F("18") + NULL, [],
                           "EXT,(0,18)")]),
    ("", ["B,8"], [ins("B", 1, F("8"), "B,8", ZIEXT2=1)]),
    ("", ["EXT(1);B,3"], [(ILL, {}, "", [(107, 1)], "EXT(1)"), ins("B", 1, F("3"), "B,3")]),
    ("", ["EXT(1,2,3,4)"], [(ILL, {}, "", [(107, 3)], "EXT(1,2,3,4)")]),
    # -- MPUNID, MQP, MQM, MQLINK
    ("", ["PUNID,A B  CDEFG"], [("PUNID", dict(VF=0), a8s("A B  CDE"), [], "PUNID,A B  CDEFG")]),
    ("", ["PUNID,Q"], [("PUNID", dict(VF=0), a8s("Q".ljust(8)), [], "PUNID,Q")]),
    ("", ["PUNID"], [("PUNID", {}, "", [(55, 0)], "PUNID")]),
    ("", ["PUNSYM,A,BB1,,9X,C2"], [("PUNSYM", {"ZINFLD": 3},
                                    bits_of(1, 8) + a8s("A") + bits_of(3, 8) + a8s("BB1") +
                                    bits_of(2, 8) + a8s("C2"), [(64, 2)], "PUNSYM,A,BB1,,9X,C2")]),
    ("", ["PUNSYM,A+B"], [("PUNSYM", {"ZINFLD": 1}, bits_of(1, 8) + a8s("A"), [(64, 1)],
                           "PUNSYM,A+B")]),
    ("", ["SEM,3,130,ZZ"], [("SEM", dict(ZINFLD=3, VF=0),
                             bits_of(1 << (255 - 3) | 1 << (255 - 130), 256), [(111, 3)],
                             "SEM,3,130,ZZ")]),
    ("", ["REM"], [("REM", dict(VF=0), "1" * 256, [], "REM")]),
    ("LK", ["LINK"], [("LVI", dict(ON, ZINFLD=2, ZILBO=32), F("15") + F("$+2"), [], "LINK")]),
    # -- the ops only collected
    ("", ["PRNID,X, Y"], [("PRNID", {}, "", [], "PRNID,X, Y")]),
    # -- MIBA and MBSPEC: the four forms, a six-character BZI; 129 for an op,
    # for a branch on indicator and for a secondary; an op past help
    ("", ["BAE,1;BAEZ,1"], [ins("BAE", 1, F("1"), "BAE,1"), ins("BAEZ", 1, F("1"), "BAEZ,1")]),
    ("", ["BZXVLZ,1;BZAEZ,1"], [ins("BZXVLZ", 1, F("1"), "BZXVLZ,1"),
                                ins("BZAEZ", 1, F("1"), "BZAEZ,1")]),
    ("", ["5X,1,2;8X,1"], [ins("SX", 2, F("1") + F("2"), "5X,1,2", [(129, 0)]),
                           (ILL, {}, "", [(1, 0)], "8X,1")]),
    ("", ["B2AE,1"], [ins("BZAE", 1, F("1"), "B2AE,1", [(129, 0)])]),
    ("IL", ["BXAEZ,1"], [(ILL, {}, "", [(1, 0)], "BXAEZ,1")]),
    # -- the first character: $, $$, a character no statement starts with
    ("", ["$B,1;$$B,2"], [ins("B", 1, F("1"), "$B,1", ZISUPP=1),
                          ins("B", 1, F("2"), "$$B,2", [(30, 0)], ZISUPP=1)]),
    ("", [")B,1"], [(ILL, {}, "", [(29, 0)], ")B,1")]),
    # -- 4b-iv: GETFLD's errors leave a null expression and the rest unread
    ("", ["B,A+/C;B,2"], [ins("B", 1, NULL, "B,A+/C", [(66, 1)]), ins("B", 1, F("2"), "B,2")]),
    ("", ["LX,$QQQQ,5"], [ins("LX", 1, NULL, "LX,$QQQQ,5", [(56, 1)])]),
    ("", ["LX,7,1.2.3"], [ins("LX", 2, F("7") + NULL, "LX,7,1.2.3", [(67, 2)])]),
    ("", ["B,16777216"], [ins("B", 1, NULL, "B,16777216", [(68, 1)])]),
    # -- TAILOR.  Tail numbers: G 1, X 2, LONGTAIL 3
    ("", ["TAIL,(2)G"], [("TAIL", {}, "", [], "TAIL,(2)G")]),
    ("AT", ["B,Q"], [ins("B", 1, sym("Q*<0><1>"), "B,Q")]),
    ("", ["B,Q$X;B,Q$$"], [ins("B", 1, sym("Q*<2><1>"), "B,Q$X"),
                           ins("B", 1, sym("Q"), "B,Q$$", [(59, 1), (59, 1)])]),
    ("", ["TAIL,LONGTAIL"], [("TAIL", {}, "", [], "TAIL,LONGTAIL")]),
    ("B2", ["B,Q$X"], [ins("B", 1, sym("Q*<2><1>"), "B,Q$X")]),
    ("", ["UNTAIL,(2)"], [("UNTAIL", {}, "", [], "UNTAIL,(2)")]),
    ("", ["B,Q"], [ins("B", 1, sym("Q*<3>"), "B,Q")]),
    ("", ["TAIL,(3)G"], [("TAIL", {}, "", [], "TAIL,(3)G")]),       # present: 1 again
    ("", ["TAIL,(10)X"], [("TAIL", {}, "", [], "TAIL,(10)X")]),
    ("", ["B,Q"], [ins("B", 1, sym("Q*<3><0><1>" + "<0>" * 6 + "<2>"), "B,Q")]),
    ("", ["UNTAIL,9"], [("UNTAIL", {}, "", [], "UNTAIL,9")]),
    ("", ["B,Q"], [ins("B", 1, sym("Q*" + "<0>" * 9 + "<2>"), "B,Q")]),
    ("", ["UNTAIL,(10)"], [("UNTAIL", {}, "", [], "UNTAIL,(10)")]),
    ("", ["B,Q"], [ins("B", 1, sym("Q"), "B,Q")]),
    ("", ["UNTAIL,(4)"], [("UNTAIL", {}, "", [(58, 0)], "UNTAIL,(4)")]),
    ("", ["TAIL"], [("TAIL", {}, "", [(59, 0), (58, 0)], "TAIL")]),
    ("", ["TAIL,(2G"], [("TAIL", {}, "", [(60, 0)], "TAIL,(2G")]),
    ("", ["TAIL,(Q)G"], [("TAIL", {}, "", [(61, 0)], "TAIL,(Q)G")]),
    ("", ["TAIL,+"], [("TAIL", {}, "", [(62, 0)], "TAIL,+")]),
    ("", ["B,Q"], [ins("B", 1, sym("Q"), "B,Q")]),
    # -- MDUP: two cards, three times each; the copies without the name; a
    # DUPLI within the repeat, and three that are ignored
    ("", ["DUPLI,2,2"], [("DUPLI", {}, "", [], "DUPLI,2,2")]),
    ("DU", ["B,1"], [ins("B", 1, F("1"), "B,1")]),
    ("", ["LX,1,2"], [ins("LX", 2, F("1") + F("2"), "LX,1,2")] +
     [ins("B", 1, F("1"), "B,1"), ins("LX", 2, F("1") + F("2"), "LX,1,2")] * 2),
    ("", ["DUPLI"], [("DUPLI", {}, "", [(96, 0)], "DUPLI")]),
    ("", ["DUPLI,2"], [("DUPLI", {}, "", [(106, 0)], "DUPLI,2")]),
    ("", ["DUPLI,2,0"], [("DUPLI", {}, "", [(145, 0)], "DUPLI,2,0")]),
    ("", ["DUPLI,51,1"], [("DUPLI", {}, "", [(147, 0)], "DUPLI,51,1")]),
    # -- the print image over a continuation card; END with a name
    ("CC", ["LX,5,".ljust(63), "ALPHA"], [ins("LX", 2, F("5") + F("ALPHA"),
                                              "LX,5,".ljust(63) + "\n" + "ALPHA")]),
    ("LAST", ["END,D2"], [("END", dict(P2, ZINFLD=1), F("D2"), [(41, 1)], "END,D2")]),
]


NAMES = [n for n, *_ in BLOCKS if n]
# the names under a TAIL: B2's with LONGTAIL at level 1, AT's with G at 2
TAILED = {"AT": "AT*<0><1>", "B2": "B2*<3><1>"}


def codes(text):
    return [int(p[1:-1]) if p[0] == "<" else A8[p] for p in re.findall(r"<\d+>|.", text)]


def loc_of(img, op):
    """(the op index's word address, ZIOTPT before a route changes it)."""
    if op == ILL:
        return img.word("MILIX"), 0x0007C08000000000
    if op in TB.entries:
        w2 = TB.primary_word2(op)
        return w2 >> O.LOC_SHIFT, w2 & (1 << O.LOC_SHIFT) - 1
    assert strap_asm.classify_branch_indicator(op), op
    return img.word("MIBIX"), T.lookup(op).skeleton


def dimension_vles(img, mem, rd):
    """The D vles in order: (address of the information, its bits)."""
    top = mem.get(img.sym["AUVTAB"], 24)
    return [(p + 20, rd.str(p + 20, n - 20)) for p, i, n in PA.vles(rd, img.at.vlea, top)
            if i == 0o64]


def deck_values(label, n):
    """The n hex words of the DD rows from `label` on, off the deck's text."""
    rows = open(PA.DECK).read().split("\n")
    k = next(i for i, ln in enumerate(rows) if ln.startswith(label.ljust(8)))
    hexes = [re.search(r"DD\(BU,64\), (?:\(16\)([0-9A-F]{16})|0$)", ln) for ln in rows[k:k + n]]
    return [int(m.group(1) or "0", 16) for m in hexes]


def constants():
    """The words worked by hand or generated into the deck, made again here."""
    ind = strap_asm.INDICATOR_BITS
    rows = sorted((O.name_word(n) >> 32, v) for n, v in ind.items())
    base = 0o77570 + 8
    want = {"BITAB": [a << 30 | v << 24 for a, v in rows],
            "BITCB": [0, 0, base << 46 | (base + len(rows) - 1) << 14,
                      64 << 48 | 32 << 32 | 6 << 16 | len(rows)]}
    chain = next(TB.chain_at[c] + len(c) - 1 for c in TB.chains if c[-1] == ("S19KF", 1))
    want["MIBIX"] = [TB.index_word((O.question_bits(T.lookup("BAE")), 0, ())) | chain << 46]

    def packed(bits, n):
        return [int(bits.ljust(64 * n, "0")[64 * k:64 * k + 64], 2) for k in range(n)]
    want["MLNKC"] = packed(F("15") + F("$+2"), 3)
    want["MDONE"], want["MIOEX"] = packed(F("1"), 1), packed(F("0."), 1)
    want["P1DOL"] = packed(F("$").replace(bits_of(A8["$"], 8) + "0" * 16, "0" * 24, 1), 2)
    p = strap_asm.assemble("        SLC, 64.0\n        SIC, $15; BE, 0\n        END\n")
    want["MILWD"] = [p.words[64]]
    want["MILIX"] = [O.put(47, 7, 64) | O.put(54, 7, 32)]
    return {k: deck_values(k, len(v)) for k, v in want.items()}, want


def main():
    got, want = constants()
    check(f"tables: BITCB's {len(want['BITAB'])} indicators and the precoded words "
          f"({', '.join(k for k in want if k != 'BITAB')}) as made from the host's",
          [k for k in want if got[k] != want[k]], [])
    cards = []
    for k, (name, stmts, _u) in enumerate(BLOCKS):
        for j, st in enumerate(stmts):
            cards.append(card(" " if j == 0 else "*", name if j == 0 else "", st,
                              f"{'CO' if j else 'ID'}{k:06d}"))
    units = [(k, i, u) for k, (_n, _s, us) in enumerate(BLOCKS) for i, u in enumerate(us)]
    img, mem, r = PA.suite_run(cards, MODULE, uw=2000, vw=600, dw=80)
    o = r.stdout
    if r.returncode or "step cap" in o or not re.search(r"^PASS ERRC", o, re.M) or \
            not mem.get(img.sym["DONE"], 24):
        check("the run: ERRC 0, PASS1 returned", [ln for ln in (o + r.stderr).splitlines()
                                                  if "MEMDUMP" not in ln][-8:], "ok")
        print(f"INFO units made: {mem.get(img.sym['UNITC'], 24)}")
        return
    rd = PA.Reader(mem)
    n = mem.get(img.sym["UNITC"], 24)
    check(f"the run: {len(units)} units from {len(BLOCKS)} card blocks", n, len(units))
    dv = dimension_vles(img, mem, rd)
    named_dims = {"D2": dims(2, F("7"), F("K2")), "NC": dims(1, F("1")), "NB": dims(1, F("1"))}
    check("MDIMRT, Fig. 27: the D vles of D2, NC and NB, each its count, 0 and expressions",
          [b for _a, b in dv], list(named_dims.values()))
    if len(dv) != len(named_dims):
        return
    dim_at = dict(zip(named_dims, [a for a, _b in dv]))

    bad, at, digit, msgs_w, seen = [], img.at.unita, 0, [], set()
    dup = [k for k, b in enumerate(BLOCKS) if b[1] == ["DUPLI,2,2"]][0]
    for u, (k, i, (op, f, coded, msgs, image)) in enumerate(units[:n]):
        name = BLOCKS[k][0]
        loc, w6 = loc_of(img, op)
        w = [0] * 8
        w[5], w[6] = loc << O.LOC_SHIFT, w6
        fl = dict(ZIFALL=1)
        if op == ILL:
            fl.update(ZILBO=64, ZIFBO=1)
        fl.update(f)
        vf = fl.pop("VF", None)
        for key, v in fl.items():
            PA.put(w, getattr(U, key), v)
        if vf is not None:
            w[6] |= (dim_at[vf] if isinstance(vf, str) else at + 512 + vf) << 40
        if i == 0 and name:
            digit = (digit + 1) % 10
            PA.put(w, U.ZIFNME, 1)
            PA.put(w, U.ZINAME, digit)
        # the ID of the card it started on: the copies of a DUPLI's cards theirs
        src = dup + 1 + (i - 1) % 2 if k == dup + 2 and i else k
        w[4] = int("".join(bits_of(c, 8) for c in codes(f"ID{src:06d}")), 2)
        PA.put(w, U.ZILCFD, len(coded))
        img8 = "".join(bits_of(0o77 if c == "\n" else A8[c], 8) for c in image)
        PA.put(w, U.ZILSST, len(image))
        full = lambda s: s.ljust((len(s) + 63) // 64 * 64, "0")       # noqa: E731
        body = full(coded) + full(img8)
        size = 8 + len(body) // 64
        w[0] = (at // 64 + 1) << 46 | size << 18 | at // 64 + size
        got = [hex(mem.get(at + 64 * j, 64)) for j in range(8)], rd.str(at + 512, len(body))
        want = [hex(x) for x in w], body
        if got != want:
            bad.append((u, op, image, [j for j in range(8) if got[0][j] != want[0][j]],
                        got[0], want[0], got[1] == want[1], got[1], want[1]))
        msgs_w += [(u, fd, m) for m, fd in msgs]
        at = mem.get(at + 46, 18) * 64
    check("units: every one of the eight words, the coded area and the print image, bit for bit",
          bad[:2], [])
    check("INTOUT (Box 60): the word after the last unit is a control word with bit 26 alone",
          hex(mem.get(at, 64)), hex(1 << 37))
    e0, efw = img.sym["ERRL"], mem.get(img.sym["ERRFWA"], 24)
    check(f"4b-iv, ERR (Figs. 3, 5): the list, {len(msgs_w)} entries (Unit, Field, number) in "
          "order, none that did not fit",
          ([(mem.get(a, 20), mem.get(a + 20, 4), mem.get(a + 24, 8))
            for a in range(e0 + 32, efw, 32)], mem.get(e0, 24)), (msgs_w, 0))

    # -- the symbol table: the dictionary's names, and each one's kind, dds, dims
    cb = img.sym["SYMCB"]
    fw, lw, el = mem.get(cb + 128, 24), mem.get(cb + 160, 24), mem.get(cb + 192, 16)
    got_n, fns = [], {}
    for e in range(fw, lw + 1, el):
        arg = mem.get(e + 2, 64)
        v = mem.get(e + 66, 25)
        rest = mem.get(v + 20, 12)
        got_n.append(bits_of(arg, 64) + rd.str(v + 32, 8 * rest))
        fns[got_n[-1]] = (v, v + 32 + 8 * rest)
    arg_of = lambda nm: "".join(bits_of(c, 8) for c in codes(TAILED.get(nm, nm))).ljust(64, "0")  # noqa: E731
    dollar = "1" * 8 + "0" * 56
    check("table: the names, AT and B2 with their tails (p.25), in order, and $00 last (Box 61)",
          got_n, sorted(arg_of(nm) for nm in NAMES) + [dollar])
    if fails and set(got_n) != {arg_of(nm) for nm in NAMES} | {dollar}:
        return
    sfn = lambda nm, k: mem.get(fns[arg_of(nm)][1] + PA.S.FUNCTION[k][0], PA.S.FUNCTION[k][1])  # noqa: E731
    kinds = {nm: (sfn(nm, "ZKIND"), sfn(nm, "ZST3"), sfn(nm, "ZDDS")) for nm in NAMES}
    bu = lambda nb: (0, 1, (5 << 10) | (nb & 63) << 4 | 8)            # noqa: E731
    want_k = {nm: bu(32) for nm in NAMES}
    want_k.update({"RON": (1, 0, 0), "NULLX": (1, 0, 0), "RL": (0, 0, 0), "PSEUD": (0, 0, 0),
                   "LAST": (0, 0, 0), "IL": bu(64), "D2": (0, 1, 0o6004), "NC": (0, 1, 0o6004),
                   "NB": (0, 1, 0o6004)})
    check("table: ZKIND, ZST3 and ZDDS: the IODs' SYN-like, the phoney ones' no dds (p.204)",
          kinds, want_k)
    check("table: the IODs' values, 1.0 and 3.0 (Box 13)",
          [rd.str(sfn(nm, "ZEXPR"), len(F(v))) for nm, v in (("RON", "1."), ("NULLX", "3."))],
          [F("1."), F("3.")])
    check("table: ZDIMN and ZDIMX of the named DRs, the first expression 6 bits into the D vle",
          {nm: (sfn(nm, "ZDIMN"), sfn(nm, "ZDIMX")) for nm in named_dims},
          {nm: (int(b[:5], 2), dim_at[nm] + 6) for nm, b in named_dims.items()})
    v, f = fns[dollar]
    got_d = (mem.get(v + 14, 6), mem.get(f + PA.S.FUNCTION["ZKIND"][0], 2),
             rd.str(mem.get(f + PA.S.FUNCTION["ZEXPR"][0], 25), 88))
    check("Box 61: $00's vle: ID Y, ZKIND 3, the expression of $ with both data zero (p.24)",
          got_d, (0o30, 3, F("$").replace(bits_of(A8["$"], 8) + "0" * 16, "0" * 24, 1)))
    t = img.sym["TAILCB"]
    print(f"INFO {len(units)} units, {len(msgs_w)} messages, {len(NAMES)} names; TAILCB at {t // 64}")
    m = re.search(r"cycles = (\d+)", o) or re.search(r"(\d+) instructions", r.stderr)
    print(f"INFO model steps or instructions: {m.group(1) if m else '?'}")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
