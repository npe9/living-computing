#!/usr/bin/env python3
"""check_dcp_run.py -- IBM's Diagnostic Control Program (KA UA1, ../decks/
dcp_start.strap) starts a program in storage, supervises three passes of it, and ends
it: F1C, F2, F3, F4, F5, F6, G1 and G2 of the listing, PDF pp.58-82.

THE PROGRAM IT RUNS IS OURS (DP below), a stand-in for a diagnostic, in the form these
pages ask for, with the compool's names (PDF pp.129-130) for the words of its heading:
    +4 ACE   its first instruction            +10 ADA  count field: passes wanted
    +5 ACF   its first check-sum block        +13 ADD  what goes in the mask register
    +7 ACH   where to go after the last pass  +14 AIDNTA  control word of its title
A check-sum block's first word has in its value the address at which the block must
return to the DCP, in its count the next block (F2B1-F2B2, F3D5).  Two blocks: one adds
1000 and 234 and returns by ECHECK, one counts and returns by EEB.

  good   the headings, passes 0, 1, 2 on the console's display, "PROGRAM FINISHED"
  sum    the second block changes a word of the first: a check-sum failure on the
         second and third pass, with the block's address
  jump   the first block leaves for the second's end: a continuity failure on every
         pass, with both addresses
  int    the first block enables and loads from storage that is not there: the
         interruption, its location and its name, AD, on every pass
After each the DCP must come to F1B, "read in diagnostic program".

STAND-INS, in the running copies only, beside check_dcp_start.py's:
  H1A, H1A1A, H1A1A2, G4B (12747, 12767.4, 12754, 11065; printing) are not transcribed.
           Here each notes the control word that follows its call and goes back.  The
           lines compared are what those control words and their refills point at when
           the program ends, NOT what a printer would have shown.
  H6B      (14300.4, an address into characters) notes the address, and the line has
           "ADDRESS." for it.
OURS: the program is put in storage and EDPLOC (4010.40) set by the bench; the bit "bypass
clear and read" (4031.30), which IBM's entry EDCP1+.32 sets, is set; the third C card is
602000 (no printer, no typewriter, operator's console); words of the DCP that its
listing only reserves are zero.

INJECTIONS (observed): at the end of this file.
Passes on the functional emulator (../emu/with_emu.sh check_dcp_run.py); not yet run on
the Bluespec model.
"""
import re
import sys

import check_dcp_start as start
import check_ul1_tape as ul1
import diag_image as di
from strap_asm import assemble

NOTES = """
        SLC, (8)17000.0
SAVE    DD(BU,64), 0
PTR     XW, LOG, 0, 0
APTR    XW, ALOG, 0, 0
LOG1    SX, $X14, SAVE                  ! the control word after the call
        LX, $X14, PTR
        TI, 1, 0.0($X15), 0.0($X14)
        V+I, $X14, 1.0
        SX, $X14, PTR
        LX, $X14, SAVE
        B, 1.0($X15)
        CNOP
LOG2    SX, $X14, SAVE                  ! G4B: after two exits; the first is taken
        LX, $X14, PTR
        TI, 1, 2.0($X15), 0.0($X14)
        V+I, $X14, 1.0
        SX, $X14, PTR
        LX, $X14, SAVE
        B, 0.0($X15)
        CNOP
LOG3    SX, $X14, SAVE                  ! H6B: H6B2
        LX, $X14, APTR
        TI, 1, (8)14320.0, 0.0($X14)
        V+I, $X14, 1.0
        SX, $X14, APTR
        LX, $X14, SAVE
        B, (8)14311.40
        SLC, (8)17100.0
LOG     DRZ(BU,64), (32)
ALOG    DRZ(BU,64), (32)
        SLC, (8)12747.0
        B, LOG1                         ! H1A
        SLC, (8)12754.0
        B, LOG1                         ! H1A1A2
        SLC, (8)12767.40
        B, LOG1                         ! H1A1A
        SLC, (8)11065.0
        B, LOG2                         ! G4B
        SLC, (8)14300.40
        B, LOG3                         ! H6B
        SLC, (8)14311.40
        B, 0.0                          ! H6B1, its exit
        SLC, (8)14321.0
        (IQSZ)DD(BU,8,8),ADDRESS.Z
        END, LOG1
"""
DP = """
        SLC, (8)20000.0
        DRZ(BU,64), (4)
        B, ACT                          ! ACE
        CNOP
        XW, BLOCK1, 0, 0                ! ACF
        XW, 0, 0, 0                     ! ACG
        XW, TERM, 0, 0                  ! ACH
        XW, 0, 3, 0                     ! ADA
        DRZ(BU,64), (3)                 ! ADB, ADC, ADD
        XW, TITLE, 12, 0                ! AIDNTA
        SLC, (8)20020.0
BLOCK1  XW, E1, (8)20040, 0
        L(BU,64,8), A
        +(BU,64,8), B
        ST(BU,64,8), SUM
{one}
        CNOP
        SIC, $X15
        B, (8)4045.0                    ! ECHECK
E1      SYN, $
        SLC, (8)20040.0
BLOCK2  XW, E2, 0, 0
        M+1(BU,64,8), PASSES
{two}
        CNOP
        SIC, $X15
        B, (8)4033.0                    ! EEB
E2      SYN, $
        SLC, (8)20060.0
ACT     SIC, $X15
        B, (8)4032.40                   ! EEA
TERM    B, (8)4035.0                    ! EED
        CNOP
A       DD(BU,64), 1000
B       DD(BU,64), 234
SUM     DD(BU,64), 0
PASSES  DD(BU,64), 0
TITLE   (IQSZ)DD(BU,8,8),TEST OF OURSZ
        END, ACT
"""
HEAD = ["TEST OF OURS", " K1 MACHINE  DCP1 MOD 0  SUR  SSC  OC"]
TAIL = ["    PROGRAM FINISHED."]
CASES = {
    "good": ("", "", []),
    "sum": ("        B, K+1.0\n        CNOP\nK       DD(BU,64), 0\n", "        M+1(BU,64,8), K\n",
            2 * ["**A CHECKSUM FAILURE OCCURRED AT CHECKSUM BLOCK STARTING AT ADDRESS ADDRESS."
                 ". CONTINUING, USING PROGRAM AS IS."]),
    "jump": ("        B, E2-1.0\n", "",
             3 * ["**A CONTINUITY FAILURE OCCURRED. PROGRAM RETURNED CONTROL AT ADDRESS."
                  ". SHOULD HAVE BEEN LOCATION ADDRESS."]),
    "int": ("        BE, $+.32\n        L(BU,64,8), (8)700000.0\nNEXT    BD, $+.32\n", "",
            # F6CT2 is "INDICATOR" and five blanks; 10064.0 puts four characters of the
            # table F6CTB, " AD ", at its eleventh.
            3 * ["INTERRUPT LOCATION ADDRESS.INDICATOR  AD "]),
}
WORDS = [*range(0o5176, 0o5250), *range(0o6715, 0o6776), *range(0o7565, 0o7641), *range(0o7743, 0o7761),
         *range(0o10175, 0o10240), *range(0o14320, 0o14323), *range(0o17100, 0o17200), *range(0o20060, 0o20100),
         0o4064]
THIRD = 0o602000


def build(one, two):
    prog = start.program(start.cards(third=THIRD), console=35)
    w = prog.words
    for a in range(0o4000, 0o16500):
        w.setdefault(a, 0)
    notes, dp = assemble(NOTES), assemble(DP.format(one=one, two=two))
    for p in (notes, dp):
        for hw, v in di.halves(p):
            start.put(w, hw, v)
    w[0o4031] |= 1 << 63 - 30
    w[0o4010] |= 0o20000 << 14
    return prog, dp.symtab


def line(got, cw):
    """The characters a control word and its refills reach.  The refill is followed when
    it is not zero: at 10101.0 IBM has one without the chain flag."""
    out = ""
    for _ in range(9):
        bit, count, refill = cw >> 40, cw >> 18 & 0x3FFFF, cw & 0x3FFFF
        for b in range(bit, bit + 8 * count, 8):
            assert b % 8 == 0, hex(cw)
            out += di.CHARS.get(got[b // 64] >> 56 - b % 64 & 255, "?")
        if not refill:
            return out
        cw = got[refill]
    return out + "..."


def main():
    fails = 0

    def expect(what, ok, detail=""):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}" + (f": {detail}" if detail else ""))

    for name, (one, two, between) in CASES.items():
        prog, sym = build(one, two)
        log = ul1.bench(prog, [(f"w{a}", str(a), 0) for a in WORDS], pc_check=None, step_cap=100_000,
                        stop_at_pc=0o5252 * 2, console_switches=[0])
        got = {int(a): int(h, 16) for a, h in re.findall(r"^(?:PASS|FAIL) w(\d+) = \d+ \(0x([0-9a-f]+)\)", log, re.M)}
        expect(f"{name}: the DCP came to F1B, to read the next program", "STOPPED DELIBERATELY" in log,
               (re.search(r"after (\d+) steps", log) or [None, "?"])[1] + " instructions")
        cws = [got[a] for a in range(0o17100, 0o17140) if got[a]]
        lines = [line(got, cw) for cw in cws]
        expect(f"{name}: the lines", lines == HEAD + between + TAIL, repr(lines))
        at = [got[a] >> 45 for a in range(0o17140, 0o17200) if got[a]]
        half = lambda s, d=0: sym[s] // 32 + d
        # int: one word before the next instruction.  10056.4-10060.4 take 1.0 off "IF INRT
        # IND 6,7,8", but compare 6.0 and 8.0 with an index that steps half a word an
        # indicator, so it is done for indicators 12-16.  AD is 16.
        want = {"good": [], "sum": 2 * [half("BLOCK1")], "jump": 3 * [half("E2"), half("E1")],
                "int": 3 * [half("NEXT", -2)] if name == "int" else []}[name]
        expect(f"{name}: the addresses", at == want, " ".join(f"{h // 2:o}.{4 * (h & 1)}" for h in at))
        passes, total = (got[sym[s] // 64] for s in ("PASSES", "SUM"))
        expect(f"{name}: the program's own count and sum", (passes, total) == (0 if name == "jump" else 3, 1234),
               f"{passes} {total}")
        shown = [int(v, 16) & 0xFFFFFF for v in re.findall(r"^CONSOLE_TYPED (\w+)", log, re.M)[1::3]]
        expect(f"{name}: the pass on the display", shown[-3:] == [0, 1, 2], repr(shown))
    if fails:
        print(f"{fails} TEST(S) FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# INJECTIONS into decks/dcp_start.strap, OBSERVED on the emulator 2026-12-25 (which of the
# four cases fail).  verify_dcp_start_listing.py catches each as one row.
#   7654.0 BAH -> BAE (more passes)              all four: one pass
#   7171.0 V+I,$X2,1.0 -> .32 (return address)   all four: lines and addresses
#   7064.4 BXE -> BXL (continuity)               good, sum, int
#   7013.4 BXVZ -> BZXVZ (last block)            good, sum, int
#   6637.4 ECTL2+.07 -> +.06 (heading)           all four: "SCH" for "SSC"
#   10061.4 offset 103 -> 104 (indicator's name) int
#   10057.4 KVI,$X2,8.0 -> 7.0                   int: the location
# NOT CAUGHT: 7654.0 F3A6-1.0 -> F3A6, which loses "print new pass ID", a bit that only
# the print routines use; 10056.4 6.0 -> 8.0, no difference for AD.  A letter of a text is
# caught here only: verify_dcp_start_listing.py sees a text's length, not its letters.
# NOT EXERCISED: marginal checking (the EBMCON paths), manual intervention (G3), the loop
# and halt switches G1A-G1H other than off, F1E and F5C (abandonment).
