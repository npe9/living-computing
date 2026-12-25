#!/usr/bin/env python3
"""check_dcp_start.py -- the start-up of IBM's Diagnostic Control Program, KA UA1
(../decks/dcp_start.strap), run from EDCP1 (4000.0) to "read in diagnostic program".

The deck is a part of the DCP (docs/diagnostic_system.md section 4): what is run here
is IBM's code from its first instruction to F1B1 (5302.40), where the card loader, not
transcribed, begins.

  halt     no C cards: the DCP must stop at its first control halt.  That is the loop
           at 4177.4-4200.4, with the halt's number, 1, in G2D1.
  start    three C cards bypass the control halts (listing PDF p.24; the write-up's
           example, by hand on PDF p.16, in 4160-4162: 064200.00 064200.00 002000.00 =
           K1, surveillance, single step from cards, operator's console).  Checked:
           the control registers ECTL1-4 against the bit names on PDF pp.19-21, the
           equipment table against the K1 table (PDF p.35), the end of storage it finds,
           storage above 20000 cleared and the word before left alone, the console's
           channel put in the I/O instructions, the reserved light, one display, and
           the switches it reads there, in ESSS.
  machines the AEC, Harvest, K1, K2 and K3 tables, maintenance console (012000.00).
  probe    the second card asks for channels 32-35 to be tried.  F1A4 issues RELEASE,
           LOCATE, READ, GONG and CARD RUN OUT and learns from the program checks what
           each is: reader, printer, tape with eight units, console.  They are added
           to K1's table, each channel deleted from the lists it does not belong to.

STAND-INS, in the running copies only:
  channel  start: the console is 35, not 39, in K1's table and in three LVIs; bit 18
           set in the two console control words (docs/model_vs_manual.md case 14).
  case 9   IBM finds the end of storage with LR, whose address check the model lacks.
           The two LRs (4763.4, 4765.4) are L(N) here, which has it.
  case 18  probe: the DCP runs disabled and tests EPGK with BEPGKZ; the page says the
           indicator cannot come on then.  Four of the tests go to a patch at 15000
           that reads the status bit with COPY CONTROL WORD, as the page advises.
OURS: 4160-4162 are set by the bench as C cards would leave them; words 0-15 are zero.

The two FINDING lines are the code without the stand-ins for cases 9 and 18.
INJECTIONS (observed): at the end of this file.
Passes on the functional emulator (../emu/with_emu.sh check_dcp_start.py); not yet
run on the Bluespec model.
"""
import re
import sys

import check_ul1_tape as ul1
import diag_image as di
from strap_asm import assemble

F1B1 = 0o5302 * 2 + 1
READY = 1 << 45
KEYS = 0x1234567800000010                           # the console's switches, any value
PLANT = (0o17776, 0o20000, 0o100000, 98303)
card = lambda octal: octal << 46                    # 064200.00 is word 064200 in bits 0-17

# PDF pp.35-36, the printed codes, typed apart from the deck.
TABLES = {
    1: ("0440002140000000000000", "0460000000000000000000", "0470000000000000000000", "0450000000000000000000",
        "0007777777777777777777", "0403602057010474000000", "0"),
    2: ("0550000000000000000000", "0540000000000000000000", "0530000000000000000000", "0520000000000000000000",
        "1777777777777777777777", "0403002054010460043300", "0443002254011460047300"),
    3: ("0440000000000000000000", "0460000000000000000000", "0470000000000000000000", "0450000000000000000000",
        "0003777777777777777777", "0403002054010660042300", "0"),
    4: ("0440000000000000000000", "0460000000000000000000", "0470000000000000000000", "0450000000000000000000",
        "0000000040000400003000", "0403002054010660042300", "0"),
}
TABLES[5] = TABLES[4]
SITES = [("4633.40", "4655.0", "4634.0"), ("4661.0", "4662.0", "4661.40"),
         ("4667.40", "4672.40", "4670.0"), ("4676.40", "4701.40", "4677.0")]


def put(words, hw, v):
    sh = 0 if hw & 1 else 32
    words[hw // 2] = words.get(hw // 2, 0) & ~(0xFFFFFFFF << sh) | v << sh


def patch_probe(words):
    src = "F1AX1   SYN, (8)4742.0\n"
    for k, (at, yes, no) in enumerate(SITES):
        p = f"(8){15000 + 10 * k}.0"
        src += (f"        SLC, (8){at}\n        B, {p}\n        SLC, {p}\nQ{k}      CCW, 0($X1), F1AX1\n"
                f"        BB, F1AX1+.24, Q{k}\n        BB, F1AX1+.19, (8){yes}\n        B, (8){no}\n")
    half = dict(di.halves(assemble(src + "        END, Q0\n")))
    keep = {int(at.split(".")[0], 8) * 2 + at.endswith(".40") for at, _y, _n in SITES}
    for hw, v in half.items():
        if hw in keep or hw >= 0o15000 * 2:
            put(words, hw, v)


def program(cards, console=39, size=True, probe=False):
    prog = di.load("dcp_start")
    w = prog.words
    if size:
        lr = assemble("        SLC, 64.0\n        L(N), 0.0($X1)\n        END, 64.0\n").words[64] >> 32
        for word in (0o4763, 0o4765):
            put(w, 2 * word + 1, lr)
    if console != 39:
        for hw in (0o5005 * 2 + 1, 0o10302 * 2 + 1, 0o10441 * 2):
            assert w[hw // 2] >> (0 if hw & 1 else 32) & 0xFFFFFFFF == 0x04E301, oct(hw)   # LVI,$X1,19.32
            put(w, hw, 0x04E301 ^ (39 ^ console) << 13)
        w[0o5146] = console << 57
        w[prog.symtab["G2D6"] // 64] |= READY
        w[prog.symtab["G1J2"] // 64] |= READY
    if probe:
        patch_probe(w)
    for a, v in cards.items():
        w[a] = v
    for a in range(16):
        w.setdefault(a, 0)
    for a in PLANT:
        w[a] = 0x5A5A5A5A5A5A5A5A
    return prog


def cards(machine=3, channels=None, third=0o002000):
    first = card(0o064200) & ~(0x1F << 59) | machine << 59
    return {0o4160: first, 0o4161: first if channels is None else channels, 0o4162: card(third)}


def main():
    fails = 0

    def expect(what, ok, detail=""):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}" + (f": {detail}" if detail else ""))

    def run(prog, words, stop=F1B1, cap=200_000, **kw):
        """{address: value} of `words` at the stop, whether it stopped, the log."""
        log = ul1.bench(prog, [(f"w{a}", str(a), 0) for a in words], pc_check=None, step_cap=cap,
                        stop_at_pc=stop, console_switches=[KEYS], **kw)
        got = {int(a): int(h, 16) for a, h in re.findall(r"^(?:PASS|FAIL) w(\d+) = \d+ \(0x([0-9a-f]+)\)", log, re.M)}
        return got, "STOPPED DELIBERATELY" in log, log

    def compare(name, got, want):
        for a, (what, v) in want.items():
            g = got.get(a)
            expect(f"{name}: {what}, {a:o}", g == v, "" if g == v else f"{g if g is None else format(g, '016x')} not {v:016x}")

    bits = lambda *bs: sum(1 << 63 - b for b in bs)
    chan = lambda c, at=0: c << 57 - at

    got, stopped, _ = run(program({}), [0o10513, 0o4007], stop=0o4200 * 2 + 1)
    expect("halt: waiting in the display loop, 4200.4", stopped)
    compare("halt", got, {0o10513: ("first control halt's number", 1 << 46),
                          0o4007: ("control from the maintenance console", bits(62))})

    # K1; the master, scratch and output tape's channel.drive are FECTL2's (PDF p.31):
    # 32.0 33.1 33.0 at bits 12, 28 and 44.
    table = {0o4012 + i: (f"K1 equipment word {i + 1}", int(t, 8)) for i, t in enumerate(TABLES[3])}
    table[0o4014] = ("console, relocated to 35", chan(35))
    tapes = 32 << 45 | 33 << 29 | 1 << 26 | 33 << 13
    want = {0o4006: ("surveillance, DCP", bits(2, 3)),
            0o4007: ("K1, surveillance, single step from cards; tapes", 3 << 59 | bits(6, 10) | tapes),
            0o4010: ("single step selection; end of file spaced over", bits(4, 11)),
            0o4011: ("machine K1", bits(3)),
            0o4025: ("last word of storage, 98,303", 98303 << 46),
            0o4062: ("switches 32-63, ESSS", KEYS & 0xFFFFFFFF),
            0o10351: ("the console's switches, G1J6", KEYS),
            0o10513: ("fourth halt, bypassed", 4 << 46),
            0o17776: ("not cleared", 0x5A5A5A5A5A5A5A5A),
            0o20000: ("cleared", 0), 0o100000: ("cleared", 0), 98303: ("cleared", 0), **table}
    got, stopped, log = run(program(cards(), console=35), list(want), lamp_checks=[("LIGHT", "reserved", 0)])
    expect("start: reached the card loader, F1B1", stopped)
    compare("start", got, want)
    # 5006.0 branches on the bit just stored, 1 for the maintenance console, so the light
    # is turned ON for that console and OFF for the operator's.  IBM's comments on
    # 5006.0-5010.0 say the opposite; the code is what is checked.
    expect("start: the reserved light is off, operator's console", bool(re.search("^PASS LIGHT ", log, re.M)))
    typed = re.findall(r"^CONSOLE_TYPED (\w+)", log, re.M)
    expect("start: one display of three words, blank numbers", typed == ["0" * 16, "f" * 10 + "0" * 6, "0" * 16],
           repr(typed))
    print("start: " + (re.search(r"after (\d+) steps", log) or [None, "?"])[1] + " instructions")

    for m, rows in TABLES.items():
        want = {0o4012 + i: (f"word {i + 1}", int(t, 8)) for i, t in enumerate(rows)}
        want[0o4011] = ("machine bit", bits(m))
        got, stopped, _ = run(program(cards(m, third=0o012000)), list(want) + [0o4007])
        expect(f"machine {m}: reached F1B1, control from the maintenance console", stopped and got[0o4007] >> 1 & 1 == 1)
        compare(f"machine {m}", got, want)

    _, _, log = run(program(cards(third=0o012000), console=35), [], lamp_checks=[("LIGHT", "reserved", 1)])
    expect("machine 3: the reserved light is on, maintenance console", bool(re.search("^PASS LIGHT ", log, re.M)))

    # The tape list: 32, 33 and 35 are deleted, 34 gets a unit bit for each of eight drives,
    # and IBM's shift (4746-4761) moves its seven channel bits to the first place, but
    # neither moves the unit bits nor clears the place it came from.
    want = {0o4012: ("readers 36, 32", chan(36) | chan(32, 16)), 0o4013: ("punch 38", chan(38)),
            0o4014: ("consoles 39, 35", chan(39) | chan(35, 16)), 0o4015: ("printers 37, 33", chan(37) | chan(33, 16)),
            0o4017: ("tape 34, eight drives", 0x44C000C000C044FF)}
    channels = 0xF << 28                            # bits 32-35
    got, stopped, _ = run(program(cards(channels=channels), probe=True), list(want))
    expect("probe: reached F1B1", stopped)
    compare("probe", got, want)

    _, stopped, _ = run(program(cards(), size=False), [], cap=100_000)
    print("FINDING case 9 (not checked): IBM's own search for the end of storage "
          + ("ends" if stopped else "never ends"))
    got, stopped, _ = run(program(cards(channels=channels)), [0o4012, 0o4014, 0o4015, 0o4017], cap=100_000)
    print("FINDING case 18 (not checked): with the program checks looked for in the indicators, the lists are "
          + " ".join(f"{got[a]:016x}" for a in (0o4012, 0o4014, 0o4015, 0o4017)))
    if fails:
        print(f"{fails} TEST(S) FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# INJECTIONS into decks/dcp_start.strap, OBSERVED on the emulator 2026-12-25 (failing
# lines).  verify_dcp_start_listing.py catches each as one row.
#   4411.4 LX,$X1,G2D+1.0 -> +2.0           halt: the halt's number
#   4645.4 KF(BU,7,7),...,9 -> 8            probe: tape 34 is entered twice
#   4726.4 EQPTR1 -> EQTYP1                 probe: console 35 deleted from its own list
#   4764.4 V-I,$X1,1.0 -> 2.0               start: last word of storage; it is not cleared
#   5260.4 14000 -> 14001                   start: two of the cleared words
#   5006.4 CTL 17 -> 16                     machine 3: the reserved light
#   5151.0 a digit of K1's tape adapters    start and machine 3: word 6
# NOT EXERCISED: high-speed channels (4556-4606), output media and mode conflicts and
# every other message (they need H1, the print routines), the F1A7 program table,
# storage size other than 98,304 words, autotest, tape and schedule selection.
