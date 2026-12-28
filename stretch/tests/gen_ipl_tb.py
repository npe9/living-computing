#!/usr/bin/env python3
"""gen_ipl_tb.py -- the testbench for ../decks/ipl_boot.strap: boot the
model from a tape image, with nothing pre-loaded into core storage.

docs/boot_plan.md M1's exit test.  The harness loads ONLY the tape
device, then calls core.iplStart() -- Reference Manual printed p.126's
INITIAL PROGRAM LOAD key plus the channel signal -- and lets the
machine fetch its own program.

THE TAPE IMAGE IS BUILT THE SAME WAY mktape.py BUILDS A FILE, from the
same function, so this testbench and the on-disk image format cannot
drift apart: one control word, then the program's words, no tape mark
and no label (ka_ul1).

WHY NOTHING IS PRE-LOADED.  gen_tb.generate(ipl=True) suppresses the
program-word load rule entirely.  If it did not, every check below
would pass even with the IPL read moving nothing -- the point is that
core storage starts at zero and the tape fills it.
"""
import sys

from gen_tb import generate
from mktape import pack_control_word
from strap_asm import assemble, AssemblerError

PROGRAM = "../decks/ipl_boot.strap"
CHAINED = "../decks/ipl_chain.strap"
MIDRUN = "../decks/ipl_midrun.strap"
# "LVI, $X1, 1234" as SX stores it: 1234 half-words is 39,488 bits, in the
# index word's value field (w[63:40]).
LVI_1234 = (1234 * 32) << 40


def chained(module_name):
    """ipl_chain.strap: the first control word chains to one it brought in."""
    prog = assemble(open(CHAINED).read())
    at = {k: v // 64 for k, v in prog.symtab.items()}
    lo, cw2, seg2 = at["IPLBS"], at["CW2"], at["SEG2"]
    tape = [pack_control_word(lo, cw2 - lo + 1, refill=cw2) | 1 << 38]
    tape += [prog.words.get(a, 0) for a in range(lo, cw2 + 1)]
    assert at["WRONG"] == seg2 + 3, "CW2's count is SEG2 to WRONG"
    tape += [prog.words.get(a, 0) for a in range(seg2, seg2 + 4)]
    print(generate(module_name, prog, [
        ("ipl_chain_started_at_the_first_word", str(at["RESULT"]), LVI_1234),
        ("ipl_chain_not_at_the_last_control_word", str(at["WRONG"]), 0),
        ("ipl_chain_second_part_loaded", str(seg2), prog.words[seg2]),
        ("ipl_chain_word4", "4", tape[0]),
    ], tape_image=tape, pc_check=prog.symtab["HALT"] // 32,
        cycle_bound=400, step_cap=2000, ipl=True))


def midrun(module_name, channel):
    """ipl_midrun.strap: the key in a program that hangs in a READ, then a load
    from the card reader (32) or from the tape where it stands (34)."""
    prog = assemble(open(MIDRUN).read())
    at = {k: v // 64 for k, v in prog.symtab.items()}
    lo, hi = at["IPLBS"], at["LAST"]
    # The second program is on the medium and not in storage.
    body = [prog.words.pop(a, 0) for a in range(lo, hi + 1)]
    medium = [pack_control_word(lo, len(body), refill=0)] + body
    ready = 1 << 45
    done = (hi + 1) << 46 | ready            # the READ's end: no status, count 0
    print(generate(module_name, prog, [
        ("ipl_midrun_program_ran", str(at["RAN"]), LVI_1234),
        ("ipl_midrun_word4", "4", medium[0]),
        ("ipl_midrun_reader_cw", str(at["RCW"]), done if channel == 32 else ready),
        ("ipl_midrun_printer_cw_reset", str(at["PCW"]), ready),
        ("ipl_midrun_tape_cw_unit_0", str(at["TCW"]), done if channel == 34 else ready),
        ("ipl_midrun_console_read_ended", str(at["KCW"]), ready),
    ], tape_image=[1, 2, 3] + (medium if channel == 34 else [0] * 10), tape_ready=1,
        reader_image=[0xAA, 0xBB, 0xCC] + (medium if channel == 32 else [0] * 10),
        ipl_key=(prog.symtab["HANG"] // 32, channel),
        console_actions=[(prog.symtab["KEYON"] // 32, 1, ("key", "enter"))],
        lamp_checks=[("ipl_midrun_reserved_light_off", "reserved", 0), ("ipl_midrun_check_light_off", "check", 0)],
        pc_check=prog.symtab["HALT"] // 32, step_cap=20000))


def main():
    if len(sys.argv) not in (2, 3, 4):
        print(f"usage: {sys.argv[0]} ModuleName [chain | midrun CHANNEL]", file=sys.stderr)
        sys.exit(1)
    if sys.argv[2:] == ["chain"]:
        return chained(sys.argv[1])
    if sys.argv[2:3] == ["midrun"]:
        return midrun(sys.argv[1], int(sys.argv[3]))
    module_name = sys.argv[1]

    try:
        prog = assemble(open(PROGRAM).read())
    except AssemblerError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)

    lo, hi = min(prog.words), max(prog.words)
    count = hi - lo + 1
    body = [prog.words.get(a, 0) for a in range(lo, hi + 1)]
    # Word 0 of the tape IS a control word: p.126's fixed word reads
    # exactly one word into location 4 and then refills FROM location
    # 4, so the first thing off the tape becomes the control word that
    # loads everything else.
    tape_image = [pack_control_word(lo, count, refill=1)] + body

    assert len(tape_image) <= 16, (
        f"tape image is {len(tape_image)} words; StretchIO's TapeWords "
        f"is 16 (boot_plan.md M0 step 2 widens it)")

    result = prog.symtab["RESULT"] // 64
    entry = prog.symtab["IPLBS"] // 64
    halt_pc = prog.symtab["HALT"] // 32   # half-word address

    # WHAT "LVI, $X1, 1234" ACTUALLY LEAVES IN THE INDEX WORD, because
    # the first draft of this file got it wrong and the test caught it.
    # STRAP's bare operand there is a HALF-WORD ADDRESS, and an index
    # word's value field (IBM bits 0-23, i.e. w[63:40]) holds a BIT
    # address -- so 1234 half-words is 1234 * 32 = 39,488 bits, and SX
    # stores 0x9a400000000000.  Expecting a plain 1234 was a
    # misreading of the assembler's convention, not a model fault:
    # every other check in this file passed on that run, including
    # both loaded-word checks and the halt PC.
    LVI_HALFWORDS = 1234
    expect_result = (LVI_HALFWORDS * 32) << 40

    checks = [
        # The program ran: it put its value where it said it would.
        # This is the end-to-end check -- it can only pass if the tape
        # was read, the chain refilled, the words landed in core, and
        # the CPU started at the right place.
        ("ipl_program_executed", str(result), expect_result),
        # The tape actually wrote core storage, at the address the
        # refilled control word named.  Distinguishes "the program ran
        # from somewhere" from "the program was loaded where p.126
        # says".
        ("ipl_loaded_entry_word", str(entry), prog.words[lo]),
        ("ipl_loaded_second_word", str(entry + 1), prog.words[lo + 1]),
        # WORD 4 STILL HOLDS THE TAPE'S FIRST WORD.  Reference Manual
        # printed p.35 (PDF p.38): "After an initial program load, this
        # location contains the first word read from the input unit.
        # This is the control word for the initial load."  The same page
        # makes any PROGRAM store there leave 0, so the IPL's store must
        # take the exchange's own path (StretchStorage.bsv loadWord4) --
        # routed through writeWord it would be 0, and the chain refill
        # from location 4 would read a zero control word.  The program
        # never stores to word 4.  Added 2026-11-19.  OBSERVED, on a
        # scratch copy with devStore never choosing loadWord4 (the IPL
        # store sent through writeWord): step cap 2000 reached, PC 1,
        # this check 0 and every other check failed -- the refill read
        # a zero control word and nothing loaded.  Reverted; cmp clean.
        ("ipl_word4_control_word", "4", tape_image[0]),
    ]

    print(generate(module_name, prog, checks,
                   tape_image=tape_image,
                   pc_check=halt_pc,
                   # 237 measured: the fixed control word's one-word
                   # read, the refill from location 4, three more
                   # words, and four instructions.
                   cycle_bound=300,
                   step_cap=2000,
                   ipl=True))


if __name__ == "__main__":
    main()
