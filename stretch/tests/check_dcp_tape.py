#!/usr/bin/env python3
"""check_dcp_tape.py -- IBM's Diagnostic Control Program (KA UA1, ../decks/dcp.strap)
writes its own master tape, and INITIAL PROGRAM LOAD of that tape brings it up again.

  make    the utility section (listing PDF pp.131-154).  Sense switch 48 sends the DCP to it
          and it halts; switch 33 is "GO TO LOAD TAPE", J2G, and switch 63 lets it go on.  It
          writes the DCP CALLER (PDF p.139), the DCP and a tape mark; reads two programs of
          ours from cards, each to 20000 and up, gives each a check sum and writes it as one
          record; at the TERM card writes a mark, goes back, writes the DCP again, now with
          the programs' names in its table; then reads the whole tape and compares.
          Checked: what it types; the reel, word by word: the caller is the listing's, a
          record's first word is the sum of the rest (worked out here), the programs are the
          cards', the table names them, the marks are where they belong.
  ipl     a new machine, storage empty, loads that reel.  The caller finds its channel by
          the refill 765431 of its own control word, reads the DCP, sums it and enters F1A.
          The setup the utility left in 4160-4162 is automatic, sequential: it reads each
          program, runs it, prints, and at the end of the table goes round again.
          Checked: the printer's lines for two rounds, and that nothing is typed.

IBM'S HAND CORRECTION of 15400.40 (PDF p.139: "1" made 1.0, the code 0.01 made 1.00, "C
CARD") IS MADE HERE.  It is necessary: the FINDING line is the caller as it was assembled,
which adds up overlapping fields one bit apart and halts at J3AB4 with a good tape.

STAND-INS, in the running copies only, beside check_dcp_run.py's (channels, case 14, the tap):
  no record gaps  (docs/model_vs_manual.md case 19)  the model's READ runs on past the end of
            a record and SPACE BLOCK does not exist.  So the counts of four READs, which IBM
            makes larger than any record, are the records' own; both programs are of one
            length; "SPACE OVER CALLER" (15065.40) is a READ of 43 words with the skip flag;
            ERASE GAP (14776.40) writes two words, in which the second, longer copy of the
            DCP finds room; and before each program the READ at 15121.40 looks at one word
            first: a tape mark is reported as end of file, EE and EOP, otherwise BACKSPACE
            and IBM's READ.  All of that is in OURS at 17000-17077, inside the DCP's record.
  channels  the master tape is 34.0 (IBM: 32.0), scratch 34.2 and output 34.1, in FECTL2 and by the
            first C card; the utility's own reader channel (15014.4) 36 -> 32.
NOT EXERCISED: updating and duplicating a tape (J2A, J2X), a failing check sum, repositioning,
single step and schedule from tape, the programs UA2 and BA2, output on tape.

INJECTIONS (observed): at the end of this file.
Passes on the functional emulator (../emu/with_emu.sh check_dcp_tape.py)
and, 2026-12-26, on the Bluespec model.
"""
import os
import re
import sys
import tempfile

import charsets
import check_dcp_run as run
import check_dcp_start as start
import check_ul1_tape as ul1
import diag_image as di
from strap_asm import assemble

MARK = 0x0F00000000000000
CALLER, DCP = 43, 5954                              # words; the first copy of the DCP is two less
A18, M64 = (1 << 18) - 1, (1 << 64) - 1
SITES = {0o14776 * 2 + 1: 2, 0o15065 * 2 + 1: 2, 0o15121 * 2 + 1: 2, 0o15175 * 2: 2}
PATCH = f"""
        SLC, (8)14776.40
        W(SEOP), 0($X1), GAP
        SLC, (8)15065.40
        RD(SEOP), 0($X1), PAST
        SLC, (8)15121.40
        B, NEXT
        NOP
        SLC, (8)15175.0
        RD(SEOP), 0($X1), WHOLE
        SLC, (8)17000.0
NEXT    RD(SEOP), 0($X1), ONE
NEXT1   CCW, 0($X1), (8)15237.0         ! J2AB1
        BB, (8)15237.0+.24, NEXT1
        L(BU,63), WORD
        KF(BU,63), TM+.01
        BAE, FILE
        CTL(SEOP), 0($X1), (8)176.
NEXT2   CCW, 0($X1), (8)15237.0
        BB, (8)15237.0+.24, NEXT2
        RD(SEOP), 0($X1), (8)15242.0    ! J2AB7
        B, (8)15122.40
FILE    CM1111(BU,2,8), (8)15237.0+.21
        B, (8)15123.40
        CNOP
GAP     CW, ZEROS, 2, 0
ZEROS   DD(BU,64), 0
        DD(BU,64), 0
PAST    DD(BU,64), {0o20000 << 46 | 1 << 36 | CALLER << 18}
ONE     CW, WORD, 1, 0
WORD    DD(BU,64), 0
TM      DD(BU,64), {MARK >> 1}
WHOLE   CW, (8)20000.0, {DCP}, 0
        END, NEXT
"""
TAP = run.TAP.replace("(8)40.0", "(8)17100.0").replace("(8)13463.0", "(8)13410.0")     # and H1AH, the control word
PROGRAMS = [("P01", "PROGRAM ONE"), ("P02", "PROGRAM TWO")]
TYPED = ["    UTILITY CONTROL HALT",
         "    THE FOLLOWING PROGRAMS ARE ON THE MASTER TAPE FILE WITH DCP.",
         "     P01 P02"]
END = ("    END OF SEQUENTIAL RUN OF PROGRAMS ON MASTER TAPE. RESTARTING SEQUENTIAL RUN IF CHANGE OF "
       "CONTROL NOT SELECTED.")
PRINTED = [x for _i, title in PROGRAMS
           for x in (title, " K1 MACHINE  DCP1 MOD 0  AUT  SEQ  MC", run.DONE)] + [END]


def program(ident, title):
    """The program of check_dcp_run.py, its identity in bits 40-63 of the second word."""
    code = int.from_bytes(bytes(charsets.IQS[c] for c in ident), "big")
    four = "        DRZ(BU,64), (4)\n"
    assert four in run.HEAD
    src = run.HEAD.replace(four, f"        DD(BU,64), 0\n        DD(BU,64), {code}\n        DRZ(BU,64), (2)\n")
    return assemble(src.replace("TEST OF OURS", title).format(one="", two="", data="", passes=1))


def term_card():
    """A branch card (6, 7, 9 in column 1) with TERM in columns 41-44 (J2AC2, 15243.0)."""
    columns = [0] * 80
    columns[0], columns[40:44] = 0o15, (0o1100, 0o4020, 0o2001, 0o2040)
    bits = 0
    for c in columns:
        bits = bits << 12 | c
    return [bits >> 64 * (14 - i) & M64 for i in range(15)]


def total(words):
    s = sum(words)
    while s >> 64:
        s = (s >> 64) + (s & M64)
    return s


def dcp(length, corrected=True):
    prog, _ = run.build()
    w, raw = prog.words, di.load("dcp").words
    for a in range(0o40, 0o60):                     # the tap goes into the DCP's record
        w[a] = 0
    w[0o13241] = raw[0o13241]
    for hw, v in di.halves(assemble(TAP)):
        if hw == 0o13241 * 2 or hw >= 0o17100 * 2:
            start.put(w, hw, v)
    for hw, v in di.halves(assemble(PATCH)):
        if hw >= 0o17000 * 2 or any(s <= hw < s + n for s, n in SITES.items()):
            start.put(w, hw, v)
    count = lambda name, n: w.update({prog.symtab[name] // 64: w[prog.symtab[name] // 64] & ~(A18 << 18) | n << 18})
    count("J2AB7", length)
    count("F1BH1", length)
    count("J3AA2", DCP)
    f = prog.symtab["FECTL2"] // 64
    assert w[f] == 32 << 45 | 33 << 29 | 1 << 26 | 33 << 13, hex(w[f])
    w[f] = 34 << 45 | 34 << 29 | 2 << 26 | 34 << 13 | 1 << 10
    w[0o4160] |= 34 << 45
    assert "13410" in TAP and w[0o15014] & 0xFFFFFFFF == 0x04E301 ^ (39 ^ 36) << 13     # LVI,$X1,18.0
    start.put(w, 0o15014 * 2 + 1, 0x04E301 ^ (39 ^ 32) << 13)
    assert w[0o15400] & 0xFFFFFFFF == 0x182                          # +(BU),1($X2)
    if corrected:
        start.put(w, 0o15400 * 2 + 1, 1 << 14 | 0x82)
    return prog


def values(log, letter):
    return [int(h, 16) for h in re.findall(rf"^(?:PASS|FAIL) {letter}\d+ = \d+ \(0x([0-9a-f]+)\)", log, re.M)]


def typed(log):
    words, out, k = [int(h, 16) for h in re.findall(r"^CONSOLE_TYPED ([0-9a-f]{16})", log, re.M)], [], 0
    while k < len(words):
        if words[k] == 0 and words[k + 2:k + 3] == [0]:              # a display, with or without a line
            out.append(b"")
            k += 3
        else:
            out[-1] += words[k].to_bytes(8, "big")
            k += 1
    return ["".join("" if c == 0xFD else di.CHARS.get(c, "?") for c in m[:m.index(0xFE)]).rstrip() for m in out if m]


def make(prog, programs):
    """(stopped at the end, what was typed, the reel, the log)."""
    s = lambda name: prog.symtab[name] // 32
    cards = [c for p in programs for c in ul1.punched(dict(p.words), p.end_pc, lead=False)] + [term_card()]
    deck = [x for c in cards for x in c]
    read = 0o15027 * 2 + 1                          # SIC,31.0 after the READ and the wait for it
    refills = [(read, k, 15 * k, len(deck[15 * k:15 * k + 30]), False) for k in range(2, len(cards), 2)]
    keys = 1 << 63 - 48 | 1 << 63 - 33
    with tempfile.TemporaryDirectory() as tmp:
        reel = os.path.join(tmp, "blank.tape")
        with open(reel, "wb") as fh:
            fh.write(bytes(8 * 32768))
        log = ul1.bench(prog, [], pc_check=None, step_cap=40_000_000, stop_at_pc=s("J1A1"),
                        reader_deck=(os.path.join(tmp, "deck.hex"), deck, 30, refills), console_switches=[keys],
                        console_actions=[(s("G2A2"), 1, ("sw", 0, keys | 1))],
                        env={"STRETCH_TAPE": reel, "STRETCH_TAPE_TRACE": "1"})
    image = {int(a): int(v, 16) for a, v in re.findall(r"^TAPE_WRITE (\d+) ([0-9a-f]+)$", log, re.M)}
    return "STOPPED DELIBERATELY" in log, typed(log), [image.get(a, 0) for a in range(max(image, default=-1) + 1)], log


def ipl(prog, reel, rounds, cap=8_000_000):
    """(stopped, printed lines, typed lines, the log)."""
    ptr, skip = assemble(TAP).symtab["PTR"] // 64, prog.symtab["F1CH"] // 64
    names = [(f"w{ptr}", str(ptr), 0)] + [(f"t{a}", str(a), 0) for a in range(run.LOG, run.LOG + run.WORDS * run.LINES)]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "master.tape")
        with open(path, "wb") as fh:
            fh.write(b"".join(v.to_bytes(8, "big") for v in reel) + bytes(8 * 256))
        log = ul1.bench(assemble("        SLC, (8)40.0\nX       NOP\n        END, X\n"), names, ipl=True, pc_check=None,
                        step_cap=cap, stop_at_pc=prog.symtab["F1B2B"] // 32, stop_at_pc_hits=rounds,
                        env={"STRETCH_TAPE": path, "STRETCH_TAPE_0": path})
    if "STOPPED DELIBERATELY" not in log:
        return False, [], typed(log), log
    n, t, lines = ((values(log, "w")[0] >> 46) - run.LOG) // run.WORDS, values(log, "t"), []
    for k in range(n):
        row = t[run.WORDS * k:run.WORDS * (k + 1)]
        if row[16] >> 46 != skip:                   # the WRITE's control word: not a page skip
            b = b"".join(v.to_bytes(8, "big") for v in row)
            lines.append("".join(run.BCD.get(c, "?") for c in b[2:b.index(0xFE)]).rstrip())
    return True, lines, typed(log), log


def main():
    fails = 0

    def expect(what, ok, detail=""):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}" + (f": {detail}" if detail else ""))

    steps = lambda log: (re.search(r"after (\d+) steps", log) or [None, "?"])[1] + " instructions"
    programs = [program(*p) for p in PROGRAMS]
    low, high = min(programs[0].words), max(programs[0].words)
    expect("the two programs start at 20000 and are of one length",
           all((min(p.words), max(p.words)) == (0o20000, high) for p in programs), f"{high - low + 1} words")
    # The utility writes one word more than the program has: F1BD+.32 is the next free word.
    size = high - low + 2
    prog = dcp(size)
    stopped, lines, reel, log = make(prog, programs)
    expect("make: the utility came back to its control, J1A1", stopped, steps(log))
    expect("make: the typewriter", lines == TYPED, repr(lines))
    first = [CALLER + DCP + 1 + size * k for k in range(len(programs) + 1)]
    marks = [a for a, v in enumerate(reel) if v == MARK]
    expect("make: a tape mark after the DCP and one after the programs", marks == [first[0] - 1, first[-1]],
           f"{marks}; {len(reel)} words")
    base = prog.symtab["J3A"] // 64 - 1
    expect("make: the caller is the listing's, PDF p.139", reel[:CALLER] == [prog.words[base + k] for k in range(CALLER)],
           "with the one count and the hand correction of the header")
    record = lambda at, n: reel[at:at + n]
    good = lambda r, at: len(r) == r[2] >> 18 & A18 and r[2] >> 46 == at and r[0] == total(r[1:])
    d = record(CALLER, DCP)
    expect("make: the DCP's record: sum, start and count", len(d) == DCP and good(d, 0o4000))
    names = b"".join(v.to_bytes(8, "big") for v in d[prog.symtab["ESEQTB"] // 64 - 0o4000:][:2])
    want = b"".join(bytes([0]) + bytes(charsets.IQS[c] for c in i) for i, _t in PROGRAMS)
    expect("make: the DCP on the tape has the programs' names in ESEQTB", names[:9] == want + b"\0", names.hex())
    for (name, _t), p, at in zip(PROGRAMS, programs, first):
        r = record(at, size)
        same = len(r) == size and all(r[a - low] == v for a, v in p.words.items() if a - low not in (0, 2))
        expect(f"make: {name}: sum, start and count, and the cards' words", same and good(r, 0o20000))
    # Storage is cleared before each program, 90,111 words, some 1.3M clocks of the model.
    ok, printed, on_console, log = ipl(prog, reel, 2, cap=40_000_000)
    expect("ipl: the DCP came up from the tape and ran the table twice", ok, steps(log))
    expect("ipl: the printer", printed == PRINTED + PRINTED[:-1],
           f"{len(printed)} lines" if printed == PRINTED + PRINTED[:-1] else repr(printed))
    expect("ipl: nothing on the typewriter", on_console == [], repr(on_console))
    ok, _p, _t, log = ipl(prog, make(dcp(size, corrected=False), programs)[2], 1)
    at = re.search(r"at half-word (\d+)\)", log)
    where = f"{int(at[1]) // 2 + base + 1 - 0o100:o}.{int(at[1]) % 2 * 4}" if at else "?"
    print("FINDING (not checked): with 15400.40 as printed the caller " + ("starts the DCP" if ok else
          f"does not start the DCP; it loops at {where}, its halt on two errors"))
    if fails:
        print(f"{fails} TEST(S) FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# INJECTIONS into decks/dcp.strap, OBSERVED on the emulator 2026-12-25 (what fails).
# verify_dcp_listing.py catches each as one row.  "ipl": both ipl lines, came up and printer.
#   15101.4 C+I,$X8,2. -> 1. (the DCP's count)        "UA1 FAILED TO CHECKSUM PROPERLY."; its record; ipl
#   15134.4 $X9+.03 -> .02 (length of the name list)  typewriter: P01 only
#   15243.4 TERM 2040 -> 2020                         no end of the make; typewriter, reel, ipl
#   16240.0 +(BU),0($X4) -> 1.0 (the check sum)       all three records, typewriter, ipl
#   J2H3+3 ESEQTB+.08($X3) -> .16 (name into table)   "FAILED TO CHECK WITH ID STORED"; table; ipl
#   J2H3+7 BBZ,J2AD1+.03 -> .04 (DCP2 the last?)      asks for the memory program; make, reel, ipl
#   15364.0 LI,(8)765431 -> 765430 (the caller)       ipl
#   F1BH1 20000 -> 20001 (where a program is read)    ipl
#   6376.4 BAE -> BZAE (a program's check sum)        ipl
#   6146.4 V+I,$X1,.32 -> 1.0 (next in the table)     ipl, printer: P02 left out
#   F1B2B's Z,F1SQPO -> Z,F1SCPO (start again)        ipl, printer: no second round
#   ESSSXA 105 -> 005 (no typewriter)                 ipl, printer and typewriter
# NOT CAUGHT: J3A2A1+1 ETAPCM -> ETAPCO (the channel the caller found): the channel the DCP
# takes when none is stored is the same one here.
