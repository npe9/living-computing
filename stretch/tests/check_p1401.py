#!/usr/bin/env python3
"""check_p1401.py -- the five IBM 1401 support programs of the 7030 system
(strap/p1401/, docs/p1401.md): what C22-6728-1 pp.224-228, 250-259 and
C22-6678-1 pp.11, 39-40 say must be on the tapes, the paper and the cards.

    ./check_p1401.py          the specifications, pure Python, under a second
    ./check_p1401.py --mcp    also THE SYSTEM: cards -> SPI I and SPI II -> a tape
                              that IBM's MCP reads as its system input tape in the
                              off-line overlapped mode -> OUTPT -> SPO

--mcp IS EMULATOR ONLY, and not in run_tests.sh: neither emu/ nor the Bluespec
model ends a READ at a tape mark, so it runs a patched copy of emu/
(strap/p1401/mcp_offline.py).  Not run on the Bluespec model.

The expected values are written from the pages and from the decks, not from a
run.  INJECTIONS, observed 2026-12-25 (failing checks; ./check_p1401.py --inject
plants them in a copy and prints this table):
   1 16 cards to a record                                    10
   2 no mark after a job that filled its last record          6
   3 C put in for a blank mode                                3
   4 the reel's end: one block too few passed back            1
   5 four erasures before ESTOP 5                             2
   6 SPI II stops at the first file of a range                3
   7 SPO takes marks far apart for a double mark              2
   8 the trailer read the other way (C22-6728-1 p.257's way)  2
   9 eleven lines of a print record                           2
  10 a mispunched card into 8/2                               1
  11 a new card keeps its own columns 73, 74                  6
  12 columns 1-73 tested for a deletion                       2
  13 an altered file numbered on from the last one            1 (0 until a check for it was written)
  14 rows 4-9 before rows 12-3                               19
  15 a block not packed from bit 0                            2
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STRAP = os.environ.get("P1401_STRAP") or os.path.join(HERE, "..", "strap")
sys.path.insert(0, STRAP)
from p1401 import bcd, programs, scenarios, tape                          # noqa: E402
from p1401.machine import Machine                                         # noqa: E402
from p1401.tape import MARK                                               # noqa: E402

fails = 0


def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f"\n  got  {got!r}\n  want {want!r}"))


def shape(blocks):
    """| for a tape mark, a label's text, else the number of card images or lines."""
    out = []
    for b in blocks:
        if b is MARK:
            out.append("|")
        elif len(b) == 11 and b.even:
            out.append(bcd.text(b).replace("^", " "))
        else:
            out.append(len(b) // 160)
    return out


def cards(blocks):
    """The card images of a tape's files, as lists of columns."""
    files = [[]]
    for b in blocks:
        if b is MARK:
            files.append([])
        elif not b.even:
            files[-1] += [bcd.columns(b[k:k + 160]) for k in range(0, len(b), 160)]
    return files


def show(cols):
    return re.sub(" +", " ", bcd.text(bcd.hashed(c) for c in cols)).strip()


def lines(r):
    return [x for k, x in r["paper"] if k == "line"]


def formats():
    print("==== formats")
    # C22-6678-1 p.11: H 111000, L 100011, O 100110, C 110011, E 110101; p.39: P 100111,
    # the blank 010000, form controls 000001, 100000-100011
    check("p.11, p.39: the codes the pages print", [format(bcd.CODE[c], "06b") for c in "HLOCEP^1-JKL"],
          ["111000", "100011", "100110", "110011", "110101", "100111", "010000", "000001", "100000", "100001", "100010", "100011"])
    check("every character's punches read back as that character",
          [c for c in range(64) if bcd.hashed(bcd.punches(c)) != c and c != 16], [])
    check("p.39: column 1's rows 12-3, then its rows 4-9", bcd.image([0x801, 0x240]), [32, 1, 9, 0])
    lab = scenarios.label("SCAN1")
    # H is 111000 and O 100110: bits 30-41 of the label word (p.11)
    w = tape.to_words(lab)
    check("p.11: a label is 11 characters, 66 bits, two 7030 words and a tape mark", (len(w), w[2]), (3, 0x0F << 56))
    check("p.11: bits 30-35 the density, 36-41 the mode", (w[0] >> 28 & 63, w[0] >> 22 & 63), (0b111000, 0b100110))
    with tempfile.TemporaryDirectory() as tmp:
        f = os.path.join(tmp, "x")
        blocks = scenarios.outpt(scenarios.PAPER)
        tape.save(f, blocks)
        check("a tape file reads back", tape.load(f) == blocks, True)
        # The words a WRITE of MCP's puts down (listing p.209 l.51, p.210 ll.38, 40): 150, 151, 1.
        at, recs, image = 0, [], []
        for b in blocks:
            w = tape.to_words([b])[:{1600: 150, 1611: 151, 11: 1}.get(len(b or []), 1)]
            recs += [] if b is MARK else [(at, len(w))]
            at += len(w)
            image += w
        with open(f, "wb") as fh:
            fh.write(b"".join(w.to_bytes(8, "big") for w in image))
        back = tape.from_reel(f, recs)
        check("p.39: 150 words are 1,600 characters, 151 are 1,611, and one is 11", [len(b) if b else 0 for b in back],
              [11, 0, 1600, 1611, 0, 1600, 1600, 1611, 0, 0, 11])
        check("... the same characters", [b[:1600] if b and len(b) > 99 else 0 for b in back],
              [b[:1600] if b and len(b) > 99 else 0 for b in blocks])


def label():
    print("==== Tape Labeling, p.250")
    r = scenarios.spec("label: three cards and one that is no label")
    first, second, third = r["removed"] + [r["tapes"][1]]
    check("columns 10-20, H and O put in for blanks", shape(first), ["SCAN1HO    ", "|"])
    check("L and E kept, columns 17-20 recorded", shape(second), ["OUTPTLEWXYZ", "|"])
    check("a short name, C kept", shape(third), ["AB   HC    ", "|"])
    check("even parity (p.250)", [t[0].even for t in (first, second, third)], [True] * 3)
    steps = ["WRITE THE ABOVE INFORMATION ONTO OUTER LABEL OF TAPE ON UNIT 1.", "READY NEW TAPE ON UNIT 1 - HIGH DENSITY.", "PUSH START TO CONTINUE."]
    check("the card with what was put in, then the instructions", lines(r)[:4], ["L        SCAN1HO        FOR THE FIRST TAPE"] + steps)
    check("a stop for each label and the end", r["halts"], ["STOP1"] * 3 + ["STOP2"])
    r = scenarios.spec("label: a reader check and a bad write")
    check("ESTOP, and the label written again after an error", (r["halts"], shape(r["removed"][0])), (["ESTOP", "STOP1", "STOP1", "STOP2"], ["SCAN1HO    ", "|"]))
    check("a last card that is no label ends the run", scenarios.spec("label: the last card is no label")["halts"], ["STOP1", "STOP2"])


GOOD = ["SCAN1HO    ", "|", 17, 4, "|", 17, "|", 1, "|", 2, "|", 1, "|", "|"]


def spi1():
    print("==== System Peripheral Input I, p.251 and Figure 142")
    r = scenarios.spec("spi1: jobs of 21, 17 and 2 cards and commands")
    check("17-card records, a mark before each JOB or COMD card, two at the end", shape(r["tapes"][2]), GOOD)
    check("every card, column by column", [c for f in cards(r["tapes"][2][2:]) for c in f], scenarios.DECK)
    check("... odd parity", {b.even for b in r["tapes"][2][2:] if b}, {False})
    check("STOP 1, the tape unloaded, nothing printed", (r["halts"], r["unloaded"], r["paper"]), (["STOP1"], [2], []))
    run = lambda n: scenarios.spec("spi1: " + n)
    check("34 cards: two records", shape(run("one job of 34 cards")["tapes"][2])[2:], [17, 17, "|", "|"])
    check("a job card that is the last card", shape(run("18 cards, a job card last")["tapes"][2])[2:], [17, "|", 1, "|", "|"])
    r = run("reader checks")
    check("ESTOP 2 and 4", (r["halts"], lines(r)), (["ESTOP2", "ESTOP4", "STOP1"], ["CARD READER ERROR RESTART WITH CD IN NORM STACKR."] * 2))
    check("... and the tape is right", shape(r["tapes"][2]), GOOD)
    r = run("the first card is no job card")
    check("ESTOP 3", (r["halts"], lines(r), shape(r["tapes"][2])), (["ESTOP3", "STOP1"],
          ["THE FIRST CARD IS NOT A B-COMD OR B-JOB CARD, REJECT THIS JOB AND RESTART WITH THE NEXT JOB."], GOOD))
    check("errors that go away leave the same tape", [shape(run(n)["tapes"][2]) for n in ("four write errors", "nine write errors, one erasure")], [GOOD] * 2)
    r = run("fifteen write errors")
    check("ESTOP 5 after the third erasure", (r["halts"], lines(r)), (["ESTOP5"], ["TAPE TROUBLES, RELOAD - RESTART ON NEW TAPE DRIVE."]))
    r = run("fifteen write errors and a new drive")
    check("... and all again on a new tape", (r["halts"], shape(r["tapes"][2])), (["ESTOP5", "STOP1"], ["SCAN3HO    "] + GOOD[1:]))
    r = run("the reel ends in job B")
    check("ESTOP 6 names the job", (r["halts"], lines(r)), (["ESTOP6"],
          ["END OF REEL, LOAD NEW LABELED TAPE ON UNIT 2. RELOAD PROGRAM AND JOBS STARTING WITH JOB B       ."]))
    check("... and the jobs before it end with a double mark (CHOSEN)", shape(r["tapes"][2]), ["SCAN1HO    ", "|", 17, 4, "|", "|"])


def spi2():
    print("==== System Peripheral Input II, pp.254-256 and Figure 143")
    run = lambda n: scenarios.spec("spi2: " + n)
    r = run("a deck, two files as one, a deck")
    check("a label with H and O, a file for each control card, two marks", shape(r["tapes"][3]),
          ["SCAN2HOABCD", "|", 17, 2, "|", 5, "|", 6, "|", 4, "|", "|"])
    f = cards(r["tapes"][3])
    check("files AA through AB, as one", [show(c) for c in f[2]],
          [f"{n} RECORD {k} {n}{k:06d}" for n, m in (("AA", 3), ("AB", 2)) for k in range(1, m + 1)])
    check("one file, columns 14 and 15 blank", (len(f[3]), show(f[3][0])), (6, "EE RECORD 1 EE000001"))
    check("a COMD card ahead of a job card stays in its file (p.255)", [show(c) for c in f[4][:2]], ["B COMD,COMMENT,HO", "B JOB,B"])
    check("the control cards are printed", lines(r), [";L       SCAN2XYABCD  LABEL", ";R                 DECK 1", ";T       AA  AB    TWO FILES", ";T       EE", ";R"])
    check("NOLAB: no label file", shape(run("no label, 17 cards")["tapes"][3]), [17, "|", "|"])
    r = run("past the master's end")
    check("the master unloaded at two marks, and then the hangup of p.255's note",
          (shape(r["tapes"][3]), r["unloaded"], r["halts"]), (["SCAN1HO    ", "|", 6, "|"], [2], ["HANG: tape unit 2 is not ready"]))
    r = run("control cards in error")
    err = "CNTRL CD ERR - CORRECT AND RESTART."
    check("ESTOP 1 and 2", (r["halts"], lines(r)), (["ESTOP1", "ESTOP2", "ESTOP2", "STOP1"],
          [";R", "NO LABEL CARD", ";L       SCAN1", ";X", err, "JUNK", err, ";R"]))
    r = run("reader checks")
    check("ESTOP 4 and 5", (r["halts"], lines(r)[0], shape(r["tapes"][3])[2:]), (["ESTOP4", "ESTOP5", "STOP1"], "READER ERR - START WITH CD IN NR", [4, "|", "|"]))
    check("four errors on the master", shape(run("four master errors")["tapes"][3])[2:], [2, "|", "|"])
    r = run("five master errors")
    check("ESTOP 3, no recovery", (set(r["halts"]), lines(r)[-1]), ({"ESTOP3"}, "STOP - BAD MASTER TAPE - STOP."))
    r = run("the end of the input reel")
    check("ESTOP 6", (r["halts"], lines(r)[-1]), (["ESTOP6"], "END OF REEL"))


def spo():
    print("==== System Peripheral Output, pp.256-257 and Figure 144")
    run = lambda n: scenarios.spec("spo: " + n)
    r = run("two files")
    p = [x.replace("^", " ").rstrip() if k == "line" else "+" + x for k, x in r["paper"]]
    check("form control before the line, single space ignored, seven blank lines, the carriage restored", p[:17],
          ["+1", "HEADING", "LINE 2", "+J", "TWO", "+K", "THREE", "+L", "FOUR"] + [""] * 7 + ["+1"])
    check("twelve lines a record, three records", sum(k == "line" for k, _ in r["paper"]), 37)
    good = [c for c, q in r["punched"] if q == "8/2"]
    check("ten cards a record in 8/2, in order", (len(good), show(good[0]), good[1], show(good[10])), (20, "PUNCHED 1", [0xFFF] * 80, "X"))
    check("one extra card a file, for NP; the last lies in the feed", [q for _, q in r["punched"] if q != "8/2"], ["NP", "feed"])
    check("a separator a file, in 8/2", r["read pockets"], ["8/2"] * 2)
    check("TAPE END on the right of the page", lines(r)[-1], "TAPE END".rjust(132))
    check("... CONT when the trailer's first character is not zero (C22-6678-1 p.40)",
          lines(run("the job goes on"))[-1], "TAPE END - JOB CONT ON NEXT PAGE".rjust(132))
    r = run("four and five read errors")
    check("STOP 2, the bad record passed over", (r["halts"], sum(q == "8/2" for _, q in r["punched"])), (["STOP2", "STOP1"], 10))
    check("...its message", [x.strip() for x in lines(r) if x[:1] == " " and "BAD" in x], ["BAD TAPE RECORD, IF START IS PUSHED, NEXT TAPE RECORD WILL BE READ."])
    r = run("a print check")
    check("STOP 3, the carriage restored, the next line printed", (r["halts"], r["paper"][3][1].strip(), r["paper"][4]),
          (["STOP3", "STOP1"], "PREVIOUS LINE HAD A PRINT CHECK - PUSH START TO PROCESS NEXT LINE.", ("carriage", "1")))
    r = run("punch checks")
    check("STOP 4 after five; the mispunched cards in NP", (r["halts"], [q for _, q in r["punched"][:14]]),
          (["STOP4", "STOP1"], ["8/2"] + ["NP"] * 4 + ["8/2"] * 2 + ["NP"] * 5 + ["8/2"] * 2))


def update():
    print("==== Symbolic Update, pp.224-228")
    run = lambda n: scenarios.spec("update: " + n)
    files = lambda r: [[show(c) for c in f] for f in cards(r["tapes"][2])]
    r = run("p.224 case 1")
    f = files(r)
    check("two replaced, one deleted; SAM is not 57 any more", (len(f[1]), f[1][22], f[1][55]), (59, "JOE LX,$X10,ABLEAB000023".replace("ABLEAB", "ABLE AB"), "SAM SX,$X10,BAKER AB000056"))
    check("... 45, 47, 48 in their new places", f[1][44:47], ["AB RECORD 45 AB000045", "AB RECORD 47 AB000046", "AB RECORD 48 AB000047"])
    check("the files before and after copied; a double mark", (f[0], f[2:]), (["AA RECORD 1 AA000001", "AA RECORD 2 AA000002"], [["AC RECORD 1 AC000001"], [], []]))
    check("the old master unloaded, the control and correction cards printed", (r["unloaded"], len(lines(r))), ([1], 7))
    f = files(run("p.226 case 2, an insertion"))
    check("two cards after DQ000005", f[0][4:8], ["DQ RECORD 5 DQ000005", "JOE LX,$X10,ABLE DQ000006", "SAM SX,$10,BAKER DQ000007", "DQ RECORD 6 DQ000008"])
    r = run("p.226 EE, deletions, one punched")
    f = files(r)
    check("records 10-32 and 43-44 deleted, two put in", f[0][8:10] + f[0][18:22],
          ["EE RECORD 9 EE000009", "EE RECORD 33 EE000010", "EE RECORD 42 EE000019", "JOE LX,$X10,ABLE EE000020", "SAM SX,$X10,BAKER EE000021", "EE RECORD 45 EE000022"])
    check("... the first deletion punched, the second not", [show(c)[-3:] for c, _ in r["punched"]], ["%03d" % k for k in range(10, 33)])
    r = run("p.227 files")
    check("p.227's example", [[c.split()[-1] for c in f] for f in files(r)],
          [["AA000001", "AA000002"], ["BB000001", "BB000002"], ["CD000001"], ["CE000001"], ["DD000001"], [], []])
    check("... file CC punched, the new cards not printed", ([show(c)[-8:] for c, _ in r["punched"]], len(lines(r))), (["CC000001", "CC000002"], 7))
    names = lambda n: [f[0][-8:-6] if f else "" for f in files(run(n))]
    check("file BC after file BB", names("p.226 BC after BB"), ["AA", "BB", "BC", "CC", "", ""])
    check("the rest of the altered file before a new one", [len(f) for f in files(run("p.226 a new file after an ALTER"))], [2, 1, 1, 0, 0])
    r = run("p.227 ENDNEW")
    check("a master made from cards alone", ([len(f) for f in files(r)], r["halts"]), ([2, 1, 0, 0], ["END"]))
    check("ENDPASS alone copies", run("ENDPASS alone")["tapes"][2], scenarios.OLD)
    check("a file with nothing left leaves no mark (CHOSEN)", names("all of a file deleted, the last record"), ["AA", "CC", "EE", "", ""])
    f = files(run("ALTERs in two files"))
    check("each altered file numbered from 1 (p.224)", f[0][1:3] + f[2][2:],
          ["X AA000002", "AA RECORD 2 AA000003", "CC RECORD 3 CC000003", "Y CC000004", "Z CC000005"])
    said = lambda n: lines(run(n))[-1]
    for n, want in (("message 1, p.228", "CORRECTION CARD MISPUNCHED OR OUT OF SEQUENCE."),
                    ("message 1, no such record in a deletion", "CORRECTION CARD MISPUNCHED OR OUT OF SEQUENCE."),
                    ("message 2, p.228", "DOUBLE FILE MARK. CHECK SEQUENCE OF CONTROL CARDS."),
                    ("message 2, a deletion runs off", "DOUBLE FILE MARK. CHECK SEQUENCE OF CONTROL CARDS."),
                    ("message 3, p.228", "CORRECTION CARDS CROSS FILE BOUNDARY."),
                    ("message 4", "FILE CARD HAS NO ID IN COLUMNS 73, 74."),
                    ("message 4, a card after a deletion", "FILE CARD HAS NO ID IN COLUMNS 73, 74."),
                    ("message 5", "FIRST CARD IS NOT A CONTROL CARD."), ("message 6", "ILLEGAL CONTROL CARD."),
                    ("message 7", "LAST CARD IS NOT AN END CARD."),
                    ("ten read errors", "TAPE CHECK: RECORD ON OLD MASTER WAS UNREADABLE AFTER TEN TRIES."),
                    ("the reel ends in a file", "LAST FILE ON NEW MASTER IS INCOMPLETE. CARD PUNCHED."),
                    ("the reel ends at a file mark", "LAST FILE ON NEW MASTER IS COMPLETE. CARD PUNCHED.")):
        check("p.228: " + n, said(n), want)
    check("nine read errors do no harm", run("nine read errors")["tapes"][2], scenarios.OLD)
    r = run("write errors")
    check("message 2 of the tape errors, once, after the third", (lines(r)[2:-1], r["tapes"][2]),
          (["TAPE CHECK: WRITE ERRORS ON NEW MASTER. BAD SPOT WAS ERASED."], scenarios.OLD))
    r = run("a reader check")
    check("the card read again", (r["halts"], lines(r)[2], files(r)[0]),
          (["T3", "END"], "READER CHECK: EMPTY HOPPER AND FIX CARDS FOR RESTART. PUSH START.", ["X XX000001"]))
    r = run("the reel ends in a file")
    check("a card with the file's ID in columns 1 and 2, a double mark", (show(r["punched"][0][0]), shape(r["tapes"][2])[-3:]), ("AB", [1, "|", "|"]))


def system():
    """The acceptance: C22-6678-1 p.33's off-line overlapped mode."""
    from p1401 import mcp_offline as mcp
    print("==== the system: cards, SPI, IBM's MCP on the emulator, SPO")
    jobs = os.path.join(mcp.EMU, "jobs")
    deck = mcp.deck(os.path.join(jobs, "copy.cards"))
    hello = [k for k, c in enumerate(deck) if show(c).startswith("B JOB")][1]
    data = [f"DATA CARD NUMBER {k}" for k in range(1, 26)]
    comment, output = mcp.text_card("B COMD,COMMENT,FROM THE 1401"), mcp.text_card("B COMD,OUTPUT")

    def judge(what, scan):
        r = programs.tape_labeling(Machine([bcd.card("L        OUTPT")], {1: []}))
        console, left, n = mcp.run(scan, [r["tapes"][1]] * 2)
        jobs_ = [c.split()[0] for c in console if re.search(r" \d\d:\d\d:\d\d$", c)]
        check(what + ": MCP runs both jobs from the tape", jobs_, ["COPY", "HELLO"])
        check(what + ": takes the commands on it", [c for c in console if "ACCEPTED" in c],
              ["OFFLINE COMMAND ACCEPTED.", "COMMENT COMMAND ACCEPTED.", "OUTPUT COMMAND ACCEPTED."])
        check(what + ": and at its end asks for the next", console[-1], "REPLACE TAPE ON CHANNEL 34 UNIT 3 WITH  REEL NO. SCAN1      JOB  **MCP**")
        out = left[0]
        check(what + ": OUTPT keeps the 1401's label", bcd.text(out[0]).rstrip("^"), "OUTPTHO")
        kinds = ["|" if b is MARK else (bcd.text(b[:1]), len(b)) for b in out[1:]]
        check(what + ": a file a job, P records of 1,600 and C records of 1,611 characters, two marks, an 11-character trailer",
              [k if k == "|" else k[1] for k in kinds], ["|", 1611, 1611, 1611, 1600, "|", 1611, 1600, "|", "|", 11])
        s = programs.spo(Machine([[0] * 80] * 4, {2: out}))
        paper = [re.sub(r"\^+", " ", x).strip() for x in lines(s)]
        said = [x for x in paper if x and not re.match("TIME ", x) and "COMD" not in x]
        check(what + ": SPO prints what the jobs printed", said,
              ["JOB,COPY", "END OF THE DATA", "JOB,HELLO", "HELLO FROM A JOB UNDER MCP", "SECOND LINE", "TAPE END"])
        cards_ = [show(c) for c, q in s["punched"] if q == "8/2" and any(c)]
        check(what + ": SPO punches what they punched", cards_, ["B JOB,COPY"] + data + ["B JOB,HELLO"])
        print(f"     ({n} instructions of the 7030)")

    r = programs.tape_labeling(Machine([bcd.card("L        SCAN1")], {1: []}))
    one = programs.spi1(Machine([comment] + deck + [output], {2: r["tapes"][1]}))
    check("SPI I: the command in a file of its own (Figure 142)", shape(one["tapes"][2])[2:4], [1, "|"])
    judge("SPI I", one["tapes"][2])
    ctl = lambda s: bcd.card(s)
    two = programs.spi2(Machine([ctl(";L       SCAN1"), ctl(";R")] + [comment] + deck[:hello] + [ctl(";R")] + deck[hello:]
                                + [ctl(";R"), output], {3: []}))
    check("SPI II: the command the first card of the job's file (C22-6678-1 p.40)", shape(two["tapes"][3])[2:4], [17, 16])
    judge("SPI II", two["tapes"][3])


INJECT = [  # file, old, new
    ("programs.py", "CARDS = 17 ", "CARDS = 16 "),
    ("programs.py", "            if buf:\n                write()\n            m.mark(2)", "            if buf:\n                write()\n                m.mark(2)"),
    ("programs.py", 'c[15] = CODE["O"]', 'c[15] = CODE["C"]'),
    ("programs.py", "for _ in range(blocks):", "for _ in range(blocks - 1):"),
    ("programs.py", "if erased == 3:", "if erased == 4:"),
    ("programs.py", "if within and now == two:", "if within and now == one:"),
    ("programs.py", "        after = False\n        if bad:", "        if bad:"),
    ("programs.py", "say(SPO_CONT if r and r[0] else SPO_END)", "say(SPO_END if r and r[0] else SPO_CONT)"),
    ("programs.py", "for k in range(12):", "for k in range(11):"),
    ("programs.py", "                    m.punch_pocket(\"NP\")", "                    m.punch_pocket(\"8/2\")"),
    ("programs.py", "        self.write(rec[:144] + (name or rec[144:148]) + digits)", "        self.write(rec[:148] + digits)"),
    ("programs.py", "            if any(cols[:72]):\n", "            if any(cols[:73]):\n"),
    ("programs.py", "self.file, self.seq = name, 0", "self.file = name"),
    ("bcd.py", "for x in (c >> 6, c & 63)]", "for x in (c & 63, c >> 6)]"),
    ("tape.py", "bits <<= 64 * n - 6 * len(b)", "pass"),
]


def inject():
    only = [int(x) for x in sys.argv[2:]] or range(1, len(INJECT) + 1)
    for k in only:
        name, old, new = INJECT[k - 1]
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(STRAP, "p1401"), os.path.join(tmp, "p1401"), ignore=shutil.ignore_patterns("__pycache__"))
            f = os.path.join(tmp, "p1401", name)
            with open(f) as fh:
                s = fh.read()
            assert s.count(old) == 1, (k, s.count(old))
            with open(f, "w") as fh:
                fh.write(s.replace(old, new))
            r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, P1401_STRAP=tmp), capture_output=True, text=True)
            lost = [l[5:60] for l in r.stdout.split("\n") if l.startswith("FAIL")]
            print(f"  {k:2} {name} {' '.join(new.split())[:58]:58} {len(lost)}: " + ("; ".join(lost[:4]) if not r.stderr else "stops: " + r.stderr.strip().split("\n")[-1][:80]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--inject"]:
        inject()
        sys.exit()
    for part in (formats, label, spi1, spi2, spo, update) + ((system,) if "--mcp" in sys.argv else ()):
        part()
    print("ALL TESTS PASSED" if not fails else f"{fails} TEST(S) FAILED")
    sys.exit(bool(fails))
