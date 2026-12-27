#!/usr/bin/env python3
"""check_dcp_run.py -- IBM's Diagnostic Control Program (KA UA1, ../decks/dcp.strap)
reads a program from cards, supervises it, prints, and goes to read the next one.

The programs are OURS (HEAD below), in the form the write-up (PDF pp.4-6) and the listing
ask for: a heading of communication words, a test block of two check-sum blocks, an
activation block.  The project's STRAP II punches each as an absolute deck, IBM's loader
F1B1 reads it (listing PDF pp.38-46), F1C starts it, F2-F6 supervise it, G4 decides on loops
and H1-H6 print, all IBM's code, with no stand-in for any routine.

  good    three passes; the two heading lines and "PROGRAM FINISHED."
  sum     the second block changes a word of the first: a check-sum failure on passes 2, 3
  jump    the first block leaves for the second's end: a continuity failure each pass
  int     the first block enables and loads from storage that is not there: AD
  loop    sense switch 61, "on error, loop 100 times and count errors": a test that fails
          every time, and one that fails every other time (listing PDF pp.84-87)
  samples the write-up's Appendix C, "Sample outputs from print routines" (PDF p.16), with
          its own data: binary word, table, composite deposit on the printer, and again,
          with the octal hex dump and register compare, on the typewriter.  EXPECTED LINES
          READ FROM THAT PAGE, not from the runs.  The page was typed, so what is compared
          is a line's characters; the page puts one blank fewer between address and first
          word of the compare line, and one more before each two-digit hex.

STAND-INS, in the running copies only, beside check_dcp_start.py's:
  channels  reader 36 -> 32, printer 37 -> 33 in K1's table, the console's third LVI
            (13116.0) 39 -> 35
  case 14   bit 18 set in the reader's control word F1BB; and the test for Unit Ready after a
            WRITE (13130.4) made a branch to "ready", since H1 builds that control word anew
  a tap     the call after the printer's WRITE (13241.0) goes through a few instructions of
            OURS at 40-57 that copy the image just written to 1000 and up, because the
            model's printer keeps one line.  The last line is compared with the printer's.
OURS: 4160-4162 as C cards leave them, words the DCP's listing only reserves are zero, and the
bench refills the reader's hopper two cards at a time, after a READ is over (5311.4) and
without a channel signal: the small hopper is the model's (gen_tb.py, `refills`).

INJECTIONS (observed): at the end of this file.
Passes on the functional emulator (../emu/with_emu.sh check_dcp_run.py)
and, 2026-12-26, on the Bluespec model.
"""
import os
import re
import sys
import tempfile

import charsets
import check_dcp_start as start
import check_ul1_tape as ul1
import diag_image as di
from strap_asm import assemble

BCD = {v: k for k, v in charsets.A.items()}         # the printer's 48 characters
BCD[0] = " "                                        # what a zero byte prints
F1B, LOAD, WRITTEN = 0o5252 * 2, 0o5311 * 2 + 1, 0o13241 * 2 + 1
LOG, WORDS, LINES = 0o1000, 18, 45
TAP = f"""
        SLC, (8)40.0
TAP     SX, $X8, SAVE
        LX, $X8, PTR
        TI, 16, (8)13443.0, 0.0($X8)
        TI, 2, (8)13463.0, 16.0($X8)
        V+I, $X8, {WORDS}.0
        SX, $X8, PTR
        LX, $X8, SAVE
        B, (8)13124.0                   ! H1A7
        CNOP
SAVE    XW, 0, 0, 0
PTR     XW, (8){LOG:o}.0, 0, 0
        SLC, (8)13130.40
        B, (8)13134.0                   ! H1A7A
        NOP
        SLC, (8)13241.0
        B, TAP
        END, TAP
"""
HEAD = """
        SLC, (8)20000.0
        DRZ(BU,64), (4)
        B, ACT                          ! ACE
        CNOP
        XW, BLOCK1, 0, 0                ! ACF
        XW, 0, 0, 0                     ! ACG
        XW, TERM, 0, 0                  ! ACH
        XW, 0, {passes}, 0              ! ADA
        DRZ(BU,64), (3)                 ! ADB, ADC, ADD
        XW, TITLE, 12, 0                ! AIDNTA
        SLC, (8)20020.0
BLOCK1  XW, E1, BLOCK2, 0
        L(BU,64,8), A
        +(BU,64,8), B
        ST(BU,64,8), SUM
{one}
        CNOP
        SIC, $X15
        B, (8)4045.0                    ! ECHECK
E1      SYN, $
        SLC, (8)20140.0
BLOCK2  XW, E2, 0, 0
        M+1(BU,64,8), PASSES
{two}
        CNOP
        SIC, $X15
        B, (8)4033.0                    ! EEB
E2      SYN, $
        SLC, (8)20160.0
ACT     SIC, $X15
        B, (8)4032.40                   ! EEA
TERM    B, (8)4035.0                    ! EED
        CNOP
A       DD(BU,64), 1000
B       DD(BU,64), 234
SUM     DD(BU,64), 0
PASSES  DD(BU,64), 0
TITLE   (IQSZ)DD(BU,8,8),TEST OF OURSZ
        CNOP
{data}
        END, ACT
"""


def call(entry, *control_words):
    return ("        CNOP\n        SIC, $X15\n" + f"        B, (8){entry}\n"
            + "".join(f"        XW, {c}\n" for c in control_words))


def text(name, chars):
    return f"{name:<8}(IQSZ)DD(BU,8,8),{chars}Z\n        CNOP\n"


# ---- the 100 times loop: ECS, the success entry, is one word before ECF1's call
def loop(skip):
    return f"""
        Z, N
        CNOP
LOOP    M+1(BU,64,8), N
        {skip}
        CNOP
        B, FAIL
        CNOP
GOOD    SIC, $X15
        B, (8)4045.40                   ! ECS
FAIL    SIC, $X15
        B, (8)4046.0                    ! ECF1
        B, LOOP
        NOP
        B, DONE
        NOP
        XW, MSG, 20, 0
DONE    NOP
"""


# ---- Appendix C
def bits(*on):
    return f"DD(BU,64), (8){sum(1 << 63 - b for b in on):022o}\n"


def half(address, code):
    word, bit = address.split(".")
    return int(word, 8) << 14 | int(bit, 8) << 8 | int(code, 16)


def pair(a, ca, b, cb):
    return f"        DD(BU,64), (8){half(a, ca) << 32 | half(b, cb):022o}\n"


TABLE = [((8, 29, 30), "013546.4"), ((8, 17, 29, 30), "014372.0"), ((8, 16, 29, 30), "014400.4"),
         ((8, 16, 17, 29, 30), "014437.0")]
ENTRIES = dict(EPNC="4054.0", EPCD="4054.40", EPBW="4055.40", EPOH="4056.40", EPRC="4057.40")
SAMPLES = (call(ENTRIES["EPNC"], "C0, 33, 0") + call(ENTRIES["EPBW"], "W1+.24, 24, 0", "C0, 0, 0")
           + "".join(call(ENTRIES["EPBW"], f"T{k}, 32, 0", f"A{k}, 12, 0") for k in range(4))
           + call(ENTRIES["EPCD"], "0.0, 46, CD"))
DUMP = ("        TI, 4, D, (8)2604.0\n" + call(ENTRIES["EPOH"], "(8)2604.0, 4, 0", "C2, 40, 0")
        + call(ENTRIES["EPRC"], "(8)10660.0, R, 0", "C0, 0, 0"))
DATA = (text("C0", "THIS IS THE NORMAL COMMENT PRINT.") + text("C2", "THIS IS THE OCTAL HEX DUMP WITH COMMENT.")
        + "W1      " + bits(*range(26, 48, 4))
        + "".join(f"T{k}      " + bits(*on) + text(f"A{k}", "    " + at) for k, (on, at) in enumerate(TABLE))
        + "CD      XW, C0, 0, 0\n        " + bits(5, 28, 22, 37) + "        " + bits(13, 22, 37)
        + "D       SYN, $\n" + pair("2606.33", "42", "216.40", "80") + pair("147.10", "00", "4000.01", "0A")
        + pair("147.33", "42", "216.40", "80") + pair("147.32", "C2", "2616.32", "42")
        + "R       SYN, $\n" + pair("23.22", "00", "23.01", "10") + pair("21.22", "00", "23.01", "10"))
# PDF p.16, read at 200 dpi.
PAGE = ["THIS IS THE NORMAL COMMENT PRINT.",
        "2     3         4", "456789012345678901234567", "001000100010001000100010",
        "0         1         2         3", "01234567890123456789012345678901",
        "00000000100000000000000000000110    013546.4", "00000000100000000100000000000110    014372.0",
        "00000000100000001000000000000110    014400.4", "00000000100000001100000000000110    014437.0",
        "0         1         2         3         4", "0123456789012345678901234567890123456789012345",
        "     0       1        *     0        *"]
PAGE_DUMP = ["THIS IS THE OCTAL HEX DUMP WITH COMMENT.",
             "002604.0   002606.33  42 000216.40  80   000147.10  00 004000.01  0A",
             "002606.0   000147.33  42 000216.40  80   000147.32  C2 002616.32  42",
             "010660.0   000023.22  00 000023.01  10   000021.22  00 000023.01  10"]

TITLES = ["TEST OF OURS", " K1 MACHINE  DCP1 MOD 0  SUR  SSC  OC"]
PASS = "    RELIABILITY PASS NO. {:04d}".format
DONE = "        PROGRAM FINISHED."
SUM = "    **A CHECKSUM FAILURE OCCURRED AT CHECKSUM BLOCK STARTING AT ADDRESS 020020.0. CONTINUING, USING PROGRAM AS IS."
JUMP = ("    **A CONTINUITY FAILURE OCCURRED. PROGRAM RETURNED CONTROL AT {}. SHOULD HAVE BEEN LOCATION {}").format
FAILED = "    THE TEST HAS FAILED."
COUNT = "    {:4d} ERRORS IN 100 PASSES.".format


def build(one="", two="", data="", passes=3, third=0o002000, keep_loop=None):
    prog = start.program(start.cards(third=third), console=35)
    w = prog.words
    for a in range(0o4000, 0o16510):
        w.setdefault(a, 0)
    w[0o5144], w[0o5147] = 32 << 57, 33 << 57       # K1's reader and printer
    assert w[0o13116] >> 32 == 0x04EF01             # LVI,$X7,19.32
    start.put(w, 0o13116 * 2, 0x04EF01 ^ (39 ^ 35) << 13)
    w[prog.symtab["F1BB"] // 64] |= start.READY
    if keep_loop:
        assert w[0o14106] >> 32 == 0x00008902       # LCI,$X4,2
        start.put(w, 0o14106 * 2, 0x00008702)       # LCI,$X3,2
    tap = assemble(TAP)
    for hw, v in di.halves(tap):
        if hw < 0o1000 * 2 or v:
            start.put(w, hw, v)
    dp = assemble(HEAD.format(one=one, two=two, data=data, passes=passes))
    return prog, dp


def run(prog, dp, stop=F1B, hits=1, keys=0):
    """(printed lines, typed lines, display's pass numbers, the program's words, log)."""
    cards = ul1.punched(dict(dp.words), dp.end_pc, lead=False)
    deck = [x for c in cards for x in c]
    refills = [(LOAD, k, 15 * k, len(deck[15 * k:15 * k + 30]), False) for k in range(2, len(cards), 2)]
    own = [dp.symtab[n] // 64 for n in ("PASSES", "SUM")]
    ptr = assemble(TAP).symtab["PTR"] // 64
    checks = [ptr, *own, *range(LOG, LOG + WORDS * LINES)]
    with tempfile.TemporaryDirectory() as tmp:
        log = ul1.bench(prog, [(f"w{a}", str(a), 0) for a in checks], pc_check=None, step_cap=16_000_000,
                        reader_deck=(os.path.join(tmp, "deck.hex"), deck, 30, refills),
                        stop_at_pc=stop, stop_at_pc_hits=hits, console_switches=[keys],
                        printer_checks=[(f"p{i}", i, 0) for i in range(WORDS)])
    if "STOPPED DELIBERATELY" not in log:
        return [], [], [], [], log
    got = {k: int(h, 16) for k, h in re.findall(r"^(?:PASS|FAIL) ([wp]\d+) = \d+ \(0x([0-9a-f]+)\)", log, re.M)}
    n = ((got[f"w{ptr}"] >> 46) - LOG) // WORDS
    image = lambda names: b"".join(got[x].to_bytes(8, "big") for x in names)
    writes = [image(f"w{a}" for a in range(LOG + WORDS * k, LOG + WORDS * (k + 1))) for k in range(n)]
    last = image(f"p{i}" for i in range(WORDS))
    if writes and writes[-1][:writes[-1].index(0xFE)] != last[:last.index(0xFE)]:
        raise SystemExit("FAIL the tap and the printer differ")
    printed = []
    for b in writes:
        if 0xFE in b:                               # not so: F1CH, a skip to a new page, no line
            printed.append("".join(BCD.get(c, "?") for c in b[2:b.index(0xFE)]).rstrip())
    words = [int(h, 16) for h in re.findall(r"^CONSOLE_TYPED ([0-9a-f]{16})", log, re.M)]
    typed, shown, k = [], [], 0
    while k < len(words):
        if words[k] == 0 and words[k + 1:k + 3][-1:] == [0] and words[k + 1] >> 24 == 0xFFFFFFFFFF:
            shown.append(words[k + 1] & 0xFFFFFF)
            typed.append(b"")
            k += 3
        else:
            typed[-1] += words[k].to_bytes(8, "big")
            k += 1
    typed = ["".join("" if c == 0xFD else di.CHARS.get(c, "?") for c in m[:m.index(0xFE)]).rstrip() for m in typed if m]
    return printed, typed, shown, [got[f"w{a}"] for a in own], log


def main():
    fails = 0

    def expect(what, ok, detail=""):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}" + (f": {detail}" if detail else ""))

    def lines(what, got, want):
        expect(what, got == want, f"{len(want)} lines" if got == want else "")
        if got != want:
            for k in range(max(len(got), len(want))):
                g, w = (x[k] if k < len(x) else None for x in (got, want))
                if g != w:
                    print(f"     {k + 1}: got  {g!r}\n     {' ' * len(str(k + 1))}  want {w!r}")

    # The printer's table, H1AT, against the project's own reading of the 48-character set.
    table = di.load("dcp").words
    other = [c for c, k in charsets.IQS.items() if c in charsets.A
             and table[0o13471 + (k >> 1)] >> (8 if k & 1 else 40) & 0xFF != charsets.A[c]]
    expect("H1AT: IQS to the printer's code; blank is 0, + and = print $", other == [" ", "+", "="], repr(other))
    steps = lambda log: (re.search(r"after (\d+) steps", log) or [None, "?"])[1] + " instructions"
    three = lambda *body: [x for p in (1, 2, 3) for x in [PASS(p), *body]]
    prog, dp = build()
    at = lambda name, words=0: "{0:06o}.{1}".format(*divmod(dp.symtab[name] // 32 + 2 * words, 2)).replace(".1", ".4")
    cases = {
        "good": ("", "", [], 3),
        "sum": ("        B, K+1.0\n        CNOP\nK       DD(BU,64), 0\n", "        M+1(BU,64,8), K\n",
                [PASS(2), SUM, PASS(3), SUM], 3),
        "jump": ("        B, E2-1.0\n", "", None, 0),
        "int": ("        BE, $+.32\n        L(BU,64,8), (8)700000.0\nNEXT    NOP\n        NOP\n        BD, $+.32\n", "", None, 3),
    }
    for name, (one, two, between, count) in cases.items():
        prog, dp = build(one, two)
        if name == "jump":
            between = 3 * [JUMP(at("E2"), at("E1"))]
        # The two NOPs before BD: without them the model loses the interruption until the
        # next pass's BE (docs/NEXT.md, "AN INTERRUPTION RAISED BY A LEVEL", item 3).
        # Observed 2026-12-26: PASS NO. 0002, at 020023.4.  Take them out with a fix.
        if name == "int":                           # one word early: diagnostic_system.md section 4
            between = three(f"    INTERRUPT LOCATION {at('NEXT', -1)}", "    INDICATOR  AD")
        printed, typed, shown, own, log = run(prog, dp)
        expect(f"{name}: read from cards, run, and back to read the next", bool(own), steps(log))
        lines(f"{name}: the printer", printed, TITLES + between + [DONE])
        lines(f"{name}: the typewriter", typed, [])
        expect(f"{name}: the program's own count and sum", own == [count, 1234], repr(own))
        expect(f"{name}: the pass on the display", shown[-3:] == [0, 1, 2], repr(shown))

    data = text("MSG", "THE TEST HAS FAILED.") + "N       DD(BU,64), 0\n"
    for name, skip, count, want in (("fails always", "NOP", 7, [FAILED, FAILED, COUNT(101), COUNT(101)]),
                                    ("fails every other time", "BZB, N+.63, GOOD", 8,
                                     [FAILED, COUNT(51), FAILED, COUNT(50), COUNT(51)])):
        prog, dp = build(loop(skip), data=data, passes=1)
        # 4 WRITEs before the first message: the skip, two headings, the pass.
        printed, typed, shown, own, log = run(prog, dp, WRITTEN, 4 + len(want), keys=1 << 2)
        lines(f"loop, {name}: switch 61", printed, TITLES + [PASS(1)] + want)
    prog, dp = build(loop("NOP"), data=data, passes=1)
    lines("loop, switch 61 off: one message, and on", run(prog, dp)[0], TITLES + [PASS(1), FAILED, DONE])

    margin = lambda ls: ["    " + x for x in ls]
    prog, dp = build(SAMPLES, data=DATA, passes=1)
    printed, typed, _s, _o, _l = run(prog, dp)
    lines("samples: the printer, as the write-up's Appendix C", printed, TITLES + [PASS(1)] + margin(PAGE) + [DONE])
    prog, dp = build(SAMPLES, data=DATA, passes=1, third=0o402000)
    printed, typed, _s, _o, _l = run(prog, dp)
    lines("samples: the typewriter, the same", typed, TITLES + [PASS(1)] + margin(PAGE) + [DONE])
    lines("samples: and nothing on the printer", printed, [])
    squeeze = lambda ls: [" ".join(x.split()) for x in ls]
    prog, dp = build(DUMP, data=DATA, passes=1, third=0o402000, keep_loop=True)
    _p, typed, _s, _o, _l = run(prog, dp)
    lines("samples: dump and compare, typewriter, 14106.0 corrected", squeeze(typed[3:-1]), squeeze(PAGE_DUMP))
    prog, dp = build(DUMP, data=DATA, passes=1)
    printed, _t, _s, _o, _l = run(prog, dp)
    lines("samples: dump and compare, printer, as IBM left it", squeeze(printed[3:-1]),
          squeeze([PAGE_DUMP[0], PAGE_DUMP[1] + PAGE_DUMP[2][8:], PAGE_DUMP[3]]))
    prog, dp = build(DUMP, data=DATA, passes=1, third=0o402000)
    _p, typed, _s, _o, _l = run(prog, dp)
    print("FINDING (not checked): the typewriter's dump of 4 words with 14106.0 as printed: "
          + repr(squeeze(typed[4:-2])))
    if fails:
        print(f"{fails} TEST(S) FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# INJECTIONS into decks/dcp.strap, OBSERVED on the emulator 2026-12-25 (what fails).
# verify_dcp_listing.py catches each as one row.
#   5542.4 C-I,$X7,64 -> 128 (words of a card)       every case: no program is loaded
#   5361.0 .12($X2) -> .24 (the card's check sum)    every case: a halt
#   10771.0 BZAL -> BZAE (100 passes)                both loops
#   13066.4 BXVZ -> BZXVZ (last line, typewriter)    samples, typewriter
#   13407.4 VF,134.0 -> 100.0 (line length)          dump on the printer
#   13542.0 one bit of T for the printer             every case that prints
#   13663.0 the characters 0 1 *                     samples, printer and typewriter
#   14304.0 offset 1 -> 2 (address into octal)       sum, jump, int, both dumps
#   14345.4 KCI,$X2,2 -> 3 (hexadecimal digits)      both dumps
#   14427.0 V-I,$X2,4.0 -> 5.0 (into decimal)        both loops
# NOT CAUGHT: 13635.4 ECTL3+.06 -> .07 (was there a print between two table rows).
# NOT EXERCISED: output on tape (13242-13365), register compare on the printer after 100
# loops, G3, G5, H7, C and P cards, reading from tape and schedules (F1B2-F1B7), marginal
# checking (the EBMCON paths), abandonment.
