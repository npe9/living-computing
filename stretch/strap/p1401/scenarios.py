"""scenarios.py -- runs of the five programs, each with its cards, tapes,
faults and operator, for the specifications (tests/check_p1401.py pins what the
pages say must come out) and for the 1401 programs (tests/check_p1401_machine.py
compares the two record for record).  The decks are OURS except where a line
names a page.
"""
from . import bcd, programs
from .bcd import card, codes, image
from .machine import Machine
from .tape import MARK, Block

BLANK = [0] * 80


def label(name="SCAN1", more="HO"):
    return [Block([c or 16 for c in codes((name + more).ljust(11))], even=True), MARK]


def job(name, n, comd=None):
    """n cards, the first a job card; the last a binary card, every row punched in column 2."""
    out = [card("B        COMD," + comd)] if comd else []
    out += [card("B        JOB," + name)] + [card("%s CARD %d" % (name, k)) for k in range(2, n)]
    return out + [[0xE07, 0xFFF] + [k for k in range(78)]]


def rec(text, ident):
    return Block(image(card(text.ljust(72) + ident)))


def master(*files):
    """An old master: (ID, records) for each file, sequenced from 000001."""
    out = []
    for name, n in files:
        out += [rec("%s RECORD %d" % (name, k), "%s%06d" % (name, k)) for k in range(1, n + 1)] + [MARK]
    return out + [MARK]


def outpt(files, trailer=0):
    """An output tape in C22-6678-1 pp.39-40's format: each file is a list of
    ("P", lines with their form control) and ("C", cards)."""
    out = label("OUTPT")
    for f in files:
        for kind, what in f:
            if kind == "P":
                r = codes("P" + "".join(l.ljust(133) for l in what + ["-"] * (12 - len(what))))
                r = [c or 16 for c in r] + [16] * 3
            else:
                r = codes("C") + [x for c in what + [BLANK] * (10 - len(what)) for x in image(c)] + [0] * 10
            out.append(Block(r))
        out.append(MARK)
    return out + [MARK, Block([trailer] + [0] * 10)]


DECK = job("A", 21) + job("B", 17) + job("C", 2, "COMMENT,HI") + [card("B        COMD,OUTPUT")]
OLD = master(("AA", 3), ("AB", 2), ("CC", 4), ("EE", 6))
PAPER = [[("P", ["1HEADING", "-LINE 2", "JTWO", "KTHREE", "LFOUR"]), ("C", [card("PUNCHED 1"), [0xFFF] * 80])],
         [("P", ["1JOB TWO"] + ["-L%d" % k for k in range(11)]), ("P", ["-MORE"]), ("C", [card("X")] * 10)]]
SEP = [card("SEPARATOR")] * 6
C = card


def many(what, first, n):
    return [what + (k,) for k in range(first, first + n)]


def new(ctl, name=""):
    return card(ctl.ljust(72) + name)


# name: (program, cards, {unit: blocks}, faults, operator)
ALL = {
    "label: three cards and one that is no label": ("label", [C("L        SCAN1          FOR THE FIRST TAPE"), C("X NOT A LABEL"),
        C("L        OUTPTLEWXYZ"), C("L        AB   HC")], {1: []}, [], ["mount 1;start", "mount 1;start", "start"]),
    "label: a reader check and a bad write": ("label", [C("L        SCAN1"), C("L        SCAN2")], {1: []},
        [("reader", 1), ("write", 1, 1)], ["back 1;start", "mount 1;start", "start"]),
    "label: the last card is no label": ("label", [C("L        SCAN1"), C("END")], {1: []}, [], ["start"]),
    "spi1: jobs of 21, 17 and 2 cards and commands": ("spi1", DECK, {2: label()}, [], []),
    "spi1: one job of 34 cards": ("spi1", job("D", 34), {2: label()}, [], []),
    "spi1: 18 cards, a job card last": ("spi1", job("D", 17) + job("E", 2)[:1], {2: label()}, [], []),
    "spi1: reader checks": ("spi1", DECK, {2: label()}, [("reader", 1), ("reader", 9)], ["back 1;start", "back 1;start"]),
    "spi1: the first card is no job card": ("spi1", [C("NO JOB")] + DECK, {2: label()}, [], ["start"]),
    "spi1: four write errors": ("spi1", DECK, {2: label()}, many(("write", 2), 2, 4), []),
    "spi1: nine write errors, one erasure": ("spi1", DECK, {2: label()}, many(("write", 2), 1, 9), []),
    "spi1: fifteen write errors": ("spi1", DECK, {2: label()}, many(("write", 2), 1, 15), []),
    "spi1: fifteen write errors and a new drive": ("spi1", DECK, {2: label()}, many(("write", 2), 2, 15),
        [[("back", "22"), ("mount", "2", label("SCAN3")), ("start",)]]),
    "spi1: the reel ends in job B": ("spi1", DECK, {2: label()}, [("spot", 2, 4)], []),
    "spi2: a deck, two files as one, a deck": ("spi2", [C(";L       SCAN2XYABCD  LABEL"), C(";R                 DECK 1")] + job("A", 19)
        + [C(";T       AA  AB    TWO FILES")] + [C(";T       EE")] + [C(";R")] + job("B", 3, "COMMENT,HO"),
        {2: OLD, 3: []}, [], []),
    "spi2: no label, 17 cards": ("spi2", [C(";L       NOLAB"), C(";R")] + job("A", 17), {2: OLD, 3: []}, [], []),
    "spi2: past the master's end": ("spi2", [C(";L       SCAN1"), C(";T       EE  ZZ"), C(";T       AA")], {2: OLD, 3: []}, [], []),
    "spi2: control cards in error": ("spi2", [C(";R"), C(";L       SCAN1"), C(";X"), C("JUNK"), C(";R")] + job("A", 2),
        {2: OLD, 3: []}, [], ["start", "start", "start"]),
    "spi2: reader checks": ("spi2", [C(";L       SCAN1"), C(";R")] + job("A", 4), {2: OLD, 3: []}, [("reader", 1), ("reader", 5)],
        ["back 1;start", "back 1;start"]),
    "spi2: four master errors": ("spi2", [C(";L       SCAN1"), C(";T       AB")], {2: OLD, 3: []}, many(("readtape", 2), 2, 4), []),
    "spi2: five master errors": ("spi2", [C(";L       SCAN1"), C(";T       AB")], {2: OLD, 3: []}, many(("readtape", 2), 2, 5), ["start"]),
    "spi2: write errors": ("spi2", [C(";L       SCAN1"), C(";T       AB")], {2: OLD, 3: []}, many(("write", 3), 1, 7), []),
    "spi2: the end of the input reel": ("spi2", [C(";L       SCAN1"), C(";R")] + job("A", 20), {2: OLD, 3: []}, [("spot", 3, 2)], []),
    "spo: two files": ("spo", SEP, {2: outpt(PAPER)}, [], []),
    "spo: the job goes on": ("spo", SEP, {2: outpt(PAPER[:1], 1)}, [], []),
    "spo: four and five read errors": ("spo", SEP, {2: outpt(PAPER)}, many(("readtape", 2), 2, 4) + many(("readtape", 2), 7, 5), ["start"]),
    "spo: a print check": ("spo", SEP, {2: outpt(PAPER)}, [("print", 2)], ["start"]),
    "spo: punch checks": ("spo", SEP, {2: outpt(PAPER)}, many(("punch",), 2, 4) + many(("punch",), 8, 5), ["start"]),
    # C22-6728-1 pp.224-227, the printed examples on masters of ours
    "update: p.224 case 1": ("update", [new(";ALTER"), new("  JOE     LX,$X10,ABLE", "AB000023"), new("", "AB000046"),
        new("  SAM     SX,$X10,BAKER", "AB000057"), C(";ENDPASS")], {1: master(("AA", 2), ("AB", 60), ("AC", 1)), 2: []}, [], []),
    "update: p.226 case 2, an insertion": ("update", [C(";ALTER   DQ000005"), new("  JOE     LX,$X10,ABLE", "IGNORED"),
        C("  SAM     SX,$10,BAKER"), C(";ENDPASS")], {1: master(("DQ", 9)), 2: []}, [], []),
    "update: p.226 EE, deletions, one punched": ("update", [C(";ALTER   EE000010  EE000032  PUNCH"), C(";ALTER   EE000043  EE000044"),
        C("  JOE     LX,$X10,ABLE"), C("  SAM     SX,$X10,BAKER"), C(";ENDPASS")], {1: master(("EE", 50), ("FF", 2)), 2: []}, [], []),
    "update: p.227 files": ("update", [new(";FILE", "AA"), C("NEW AA 1"), C("NEW AA 2"), C(";FILE    AA        AD"),
        new(";FILE    CC        CC        PUNCH", "CD"), C("NEW CD 1"), new(";FILE", "CE"), C("NEW CE 1"), C(";ENDPASS")],
        {1: master(("AA", 2), ("AC", 1), ("AD", 3), ("BB", 2), ("CC", 2), ("DD", 1)), 2: []}, [], []),
    "update: p.226 BC after BB": ("update", [new(";FILE    BB", "BC"), C("NEW BC 1"), C(";ENDPASS")],
        {1: master(("AA", 2), ("BB", 3), ("CC", 1)), 2: []}, [], []),
    "update: p.226 a new file after an ALTER": ("update", [C(";ALTER   AA000001  AA000001"), new(";FILE", "AB"), C("NEW 1"), C(";ENDPASS")],
        {1: master(("AA", 3), ("BB", 1)), 2: []}, [], []),
    "update: p.227 ENDNEW": ("update", [new(";FILE", "AA"), C("1"), C("2"), new(";FILE", "BB"), C("3"), C(";ENDNEW")], {2: []}, [], []),
    "update: ENDPASS alone": ("update", [C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: all of a file deleted, the last record": ("update", [C(";ALTER   AB000001  AB000002"), C(";ALTER   EE000006  EE000006"), C(";ENDPASS")],
        {1: OLD, 2: []}, [], []),
    "update: ALTERs in two files": ("update", [C(";ALTER   AA000001"), C("X"), C(";ALTER   CC000004  CC000004"), C("Y"), C("Z"), C(";ENDPASS")],
        {1: OLD, 2: []}, [], []),
    "update: message 1, p.228": ("update", [C(";ALTER   AA000002"), C(";ALTER   AA000001"), C(";ENDPASS")], {1: OLD, 2: []}, [], ["start"]),
    "update: message 1, no such record in a deletion": ("update", [C(";ALTER   AA000002  AB000001"), C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: message 2, p.228": ("update", [new(";FILE    AB", "AC"), C("X"), C(";ALTER   AA000001"), C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: message 2, a deletion runs off": ("update", [C(";FILE    CC        ZZ"), C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: message 3, p.228": ("update", [C(";ALTER"), new("  JOE", "AA000002"), new("  SAM", "AB000001"), C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: message 4": ("update", [C(";FILE    AA"), C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: message 4, a card after a deletion": ("update", [C(";FILE    AA        AA"), C("X"), C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: message 5": ("update", [C("X"), C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: message 6": ("update", [C(";ALTOR"), C(";ENDPASS")], {1: OLD, 2: []}, [], []),
    "update: message 7": ("update", [new(";FILE", "XX"), C("X")], {1: OLD, 2: []}, [], []),
    "update: nine read errors": ("update", [C(";ENDPASS")], {1: OLD, 2: []}, many(("readtape", 1), 2, 9), []),
    "update: ten read errors": ("update", [C(";ENDPASS")], {1: OLD, 2: []}, many(("readtape", 1), 2, 10), []),
    "update: write errors": ("update", [C(";ENDPASS")], {1: OLD, 2: []}, many(("write", 2), 1, 2) + many(("write", 2), 4, 3), []),
    "update: a reader check": ("update", [new(";FILE", "XX"), C("X"), C(";ENDNEW")], {2: []}, [("reader", 2)], ["back 1;start"]),
    "update: the reel ends in a file": ("update", [C(";ENDPASS")], {1: OLD, 2: []}, [("spot", 2, 5)], []),
    "update: the reel ends at a file mark": ("update", [C(";ENDPASS")], {1: OLD, 2: []}, [("spot", 2, 6)], []),
}


def spec(name):
    program, cards, tapes, faults, operator = ALL[name]
    return programs.PROGRAMS[program](Machine(cards, tapes, faults, operator))
