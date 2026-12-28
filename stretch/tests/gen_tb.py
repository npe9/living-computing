#!/usr/bin/env python3
"""gen_tb.py -- generate a runnable Bluespec testbench that loads an
assembled STRAP program's memory image into mkStretchCore, runs it
until the "BEW, $" self-branch halt idiom fires (core.halted(); see
StretchCore.bsv's interface comment -- step() advances one clock), and
checks a caller-supplied list of expected final memory words.

This is the loader half of the codesign loop: strap_asm.py's output
feeds a BSV module built entirely from constructs already proven not
to trip the write-conflict issues recorded in bsv/README.md
"Toolchain" (one core.mem.writeWord per phase, an explicit phase
register rather than mkAutoFSM/StmtFSM).
"""

import re
import sys

from strap_asm import assemble, AssemblerError


def strap2_program(src):
    """ASM=strap2: the program as the host STRAP II (strap/strap2) assembles
    it, loaded from its own binary deck by the loader's absolute path
    (check_strap2_punch.decode_and_load, written apart from punch.py).  Any
    message, unwritten path or card complaint refuses: a program loaded this
    way must assemble clean.  Unloaded bits of a word are 0."""
    import types
    import strap_asm
    from strap2 import compile_cards, StrapError
    from strap2.cards import deck_cards
    from check_strap2_punch import decode_and_load
    try:
        p2 = compile_cards(deck_cards(src), strap_asm.DEFAULT_ORIGIN_BITS)
    except (StrapError, AssemblerError) as e:
        raise AssemblerError(f"strap2: {e}")
    if p2.msg.items:
        raise AssemblerError(f"strap2 messages: {[m[:2] for m in p2.msg.items][:5]}")
    if p2.punch.unwritten:
        raise AssemblerError(f"strap2: {p2.punch.unwritten}")
    mem, branch, bad = decode_and_load(p2.punch.images(clock=0))
    if bad:
        raise AssemblerError(f"strap2 deck: {bad[:3]}")
    words = {}
    for k, v in mem.items():
        words[k // 64] = words.get(k // 64, 0) | (v << (63 - k % 64))
    return types.SimpleNamespace(words=words, end_pc=None if branch is None else branch // 32)


def generate(module_name, prog, checks, step_cap=30000, reader_image=None,
             console_switches=None,
             printer_checks=None, tape_image=None, tape_checks=None,
             console_checks=None, console_dump=0, mem_dump=None, fast_load=None,
             pc_check=None, cycle_bound=None, cycle_window=None,
             ipl=False, pc_trail=False,
             pc_trail_check=None, op_trail=False,
             max_steps_check=None, stop_at_pc=None, wait_for_io=False,
             stop_at_pc_hits=1, pc_log=None, mem_reads=None,
             operator_signal=None, ipl_key=None, tape_ready=None,
             ecc_flips=None, ecc_counts=None,
             console_actions=None, console_neutral=None, lamp_checks=None,
             reader_deck=None):
    """console_actions: optional list of (half-word, nth, action) -- THE
    OPERATOR AT THE 7152 (OURS; docs/console.md §1).  At the instruction
    counter's nth ARRIVAL at the half-word the bench does `action`, one of
      ('key', 'ENTER'|'SIGNAL'|'END'|'ERASE')  StretchIO.operatorConsoleKey
      ('type', [codes])   one keystroke per clock from then on
                          (StretchIO.operatorType; the keyboard takes them
                          only while active, Ref. Man. printed p.153)
      ('sw', i, value)    set console switch word i
                          (StretchIO.setConsoleSwitchWord)
    Two actions at the same arrival must not both be keys.

    console_neutral: optional 64-bit mask of key-lights whose keys are in
    the NEUTRAL position (printed p.151), set before the run.

    lamp_checks: optional list of (label, what, expected) checked after the
    run against what the operator would see: what is one of keylights,
    display, binlights, wait, enter, reserved, check, gongs, kbd.

    operator_signal: optional (half-word, channel) -- THE OPERATOR AT
    A UNIT, Reference Manual printed p.116 (PDF 119, read in the ink):
    channel signal "comes on when the SIGNAL key on the unit is
    depressed, and whenever the unit changes from not-ready to ready
    status ... The main purpose of channel signal is to provide a means
    of communication from the operator servicing the external units to
    the computer."  At the instruction counter's FIRST arrival at the
    half-word, the bench calls core.io.operatorSignal(channel) once:
    the operator, having seen what the program is waiting for, readies
    the unit (or presses its SIGNAL key).  The arrival is the bench's
    stand-in for the operator's reaction time; it is labelled OPERATOR
    ACTION wherever it is used.

    ipl_key: optional (half-word, channel) -- the operator presses INITIAL
    PROGRAM LOAD (core.iplKey) when the instruction counter first reaches the
    half-word, and 500 clocks later the unit on that channel gives its
    channel signal (Reference Manual printed pp.125-126).

    operator_signal may also be a LIST of such actions, each taken once at
    its own half-word's first arrival, and an action may be (half-word,
    channel, unit): the operator readies that TAPE unit
    (StretchIO.operatorReadyTape: the unit turns ready and CS comes on).
    (half-word, channel, unit, nth) readies the tape unit at the nth
    arrival instead, so several units can be readied, one at each wait,
    at the same half-word (MCP's KCHOPN waits for each mount).

    ecc_flips: optional {word_addr: [IBM positions 0-71]} -- STORAGE
    WORDS WITH BAD CHECK BITS, a test hook (OURS; fidelity_plan.md A10).
    The word's pre-load goes through core.mem.writeWordFault instead of
    writeWord: its 72 bits (64 data, then C0 C1 C2 C4 C8 C16 C32 CT,
    bsv/StretchEcc.bsv) are stored with these positions inverted.  The
    word must be in the program image, at 32 or above.

    ecc_counts: optional (corrected, uncorrectable) -- check, exactly, the
    single errors the storage check corrected and the uncorrectable
    words it passed on during the RUN (setStart to afterRun; the loader
    makes no reads, the checks' own reads come after).  Either may be
    None to leave it unchecked.

    tape_ready: optional 8-bit mask, the tape control's units that are
    ready at the start (StretchIO.setTapeUnitsReady; bit u = unit u).
    None leaves the power-on state, all eight ready.

    pc_log: optional list of (first, last) half-word ranges; every
    change of the PC into one is displayed as "PCLOG <hw> <step>", for a
    diagnosis of which path a run took (off by default).

    checks: list of (label:str, word_addr_expr:str, expected:int).

    reader_image: optional list of ints -- words to pre-load into the
    simulated card reader (StretchIO.chanReader) before the program
    runs, via core.io.loadReaderWord, one write per phase exactly like
    the program-word loader below (see StretchIO.bsv's file header for
    why this reuses that pattern instead of real file I/O).

    reader_deck: optional (path, words, first_n, refills) -- THE DECK IN
    THE READER'S HOPPER, written to a hex file at `path` and read into a
    RegFile at elaboration (as fast_load reads the image), so programs
    whose decks differ but have the same length share one bench.  The
    first `first_n` words are loaded before the run, as reader_image is
    (not both).  `refills` is a list of (half-word, nth, first, n): THE
    OPERATOR REFILLS THE READER.  At the instruction counter's nth
    arrival at the half-word, words first..first+n-1 of the deck are
    copied into the reader (one a clock, core.io.loadReaderWord), the
    reader's position goes back to 0 (core.io.setReaderPos) and the
    reader is readied: a channel signal on channel 32 (operatorSignal),
    displayed as an OPERATOR ACTION line.  The model's reader holds 32
    words (StretchIO DeviceWords), so a deck longer than that goes in by
    refills.  Unused, the generated text is unchanged.
    A refill may have a fifth element, False: NO CHANNEL SIGNAL.  The small
    reader is the model's; a real hopper would still hold these cards, the
    unit would not have gone out of ready, and nothing would be signalled.
    A program that runs disabled never takes the signal's status bit, and its
    next READ would get a channel busy reject (printed p.118).  With no signal
    to wait for, the program does not stop for the refill: choose a half-word
    that it passes after one card's READ has ended and well before the next
    READ (the copy takes n + 1 clocks).
    A fifth element "empty" signals, and counts an arrival only when every word
    in the reader has been read and no refill is under way: for a half-word in
    the program's own loop that waits for the signal, which the model goes round
    several times during the copy (and the emulator, having no time, once).

    console_checks: optional list of (label:str, device_index:int,
    expected:int) -- the same against core.io.readConsoleReq/Resp, for what
    a program WROTE TO THE OPERATOR'S CONSOLE (StretchIO.chanConsole).

    printer_checks: optional list of (label:str, device_index:int,
    expected:int) -- checked the same way as `checks` but against
    core.io.readPrinterWord(index) instead of core.mem.readWord(addr),
    for verifying what a WRITE instruction actually sent to the
    simulated printer (StretchIO.chanPrinter).

    tape_image: optional list of ints -- words to pre-load into the
    simulated tape (StretchIO.chanTape) before the program runs, via
    core.io.writeTapeWord -- the same method the running program's own
    W instructions use, since the tape is bidirectional (see
    StretchIO.bsv's file header).

    tape_checks: optional list of (label:str, tape_index:int,
    expected:int) -- checked against core.io.readTapeWord(index),
    for verifying tape content a W instruction wrote (as distinct from
    checks against core storage, which verify what an RD read back).
    """
    words = sorted(prog.words.items())
    reader_image = reader_image or []
    # THE OPERATOR SETS THESE BEFORE PRESSING IPL.  Reference Manual
    # printed p.150 gives the console "a word weight of 3" and says a
    # READ returns "the three words scanned from the switches";
    # C22-6678-1 printed p.29 step 2 says what goes in them ("Set up
    # the time in binary keys 0-23, and the date in binary keys
    # 32-55").  Loaded exactly the way reader_image is, one write per
    # phase, so the program starts with the console already set.
    console_switches = console_switches or []
    printer_checks = printer_checks or []
    console_checks = console_checks or []
    tape_image = tape_image or []
    tape_checks = tape_checks or []
    if prog.end_pc is None:
        raise ValueError("program has no END target; cannot set the start PC")

    lines = []
    lines.append(f"// Auto-generated by stretch/tests/gen_tb.py -- do not edit by hand.")
    lines.append(f"package {module_name};")
    lines.append("")
    lines.append("import StretchTypes::*;")
    lines.append("import StretchStorage::*;")
    lines.append("import StretchIO::*;")
    lines.append("import StretchCore::*;")
    if fast_load or reader_deck:
        lines.append("import RegFile::*;")
    if reader_deck and reader_deck[3]:
        lines.append("import ConfigReg::*;")
    # THE DISK IMAGE IS SAVED HERE, AT THE END OF THE RUN, in a host
    # build only (STRETCH_DISK_SAVE, bsv/host_tape.c host_disk_save).
    # Behind `ifdef for the BDPI reason StretchIO.bsv gives: a build
    # without -D HOST_TAPE preprocesses to the text it always had.
    lines.append("`ifdef HOST_TAPE")
    lines.append("import StretchDiskSourceFile::*;")
    lines.append("`endif")
    lines.append("")
    lines.append("(* synthesize *)")
    lines.append(f"module mk{module_name}(Empty);")
    lines.append("  StretchCore core <- mkStretchCore;")
    lines.append("  Reg#(Bit#(32)) phase <- mkReg(0);")
    lines.append("  Reg#(Bit#(32)) stepCount <- mkReg(0);")
    if mem_reads is not None:
        # MEMREADS=N: the storage read requests the RUN made -- the
        # MBCU's count (StretchMemory readCount) at afterRun less its
        # count at setStart, so neither the loader nor the checks'
        # own reads after the run are in it.
        lines.append("  Reg#(Bit#(32)) memReadsAtStart <- mkReg(0);")
        lines.append("  Reg#(Bit#(32)) memReadsRun <- mkReg(0);")
    if ecc_counts is not None:
        lines.append("  Reg#(Bit#(32)) eccCorRun <- mkReg(0);")
        lines.append("  Reg#(Bit#(32)) eccUncRun <- mkReg(0);")
    if stop_at_pc is not None and stop_at_pc_hits != 1:
        lines.append("  Reg#(Bit#(32)) stopHits <- mkReg(0);")
        lines.append("  Reg#(HWordAddr) stopLastPc <- mkReg(0);")
    if stop_at_pc is not None:
        # >>> STOP ON A PROGRAM CONDITION, NOT ON A STEP NUMBER. <<<
        #
        # Some state is zero by design at the end of a run and only
        # exists in the middle of it.  MCP's I/O request table is the
        # case this was built for: MCP-DECODE fills it, ASSIGN fails,
        # and ASSIGN's reject path CLEARS it (docs/boot_plan.md:
        # "clearing the reel slot, the assigned bits and the mount
        # bits"), so every end-of-run check reads zero however well
        # DECODE performed.
        #
        # A low step_cap can stop the run there, and that is how the
        # finding was first made -- but a step number is BRITTLE: the
        # window between the stores and ASSIGN's entry is about four
        # thousand steps wide and a newly transcribed page moves it.
        # An ADDRESS does not move: it is the program's own structure.
        lines.append("  Reg#(Bool) stoppedAtPc <- mkReg(False);")

    if pc_trail:
        # WHERE DID IT GO?  A halt reports the PC it stopped at, and
        # that is enough while the program stops somewhere it meant
        # to.  It stops being enough the moment a program branches
        # into storage that holds zeros: a zero half-word is
        # BRANCH ENABLED to 0.0 (UNCOND_BRANCH_CODES["BE"] is 0b000
        # with a zero address field), so EVERY such run reports PC 0
        # and they all look alike.  The last NON-ZERO pc is the
        # branch's destination, which names it.
        #
        # EARNED ITS KEEP ON ITS FIRST RUN, 2026-10-23: the MCP boot
        # run's "PC 0" turned out to be 002166.00, which printed p.37
        # line 45 calls S PRIME, "LOCATION OF PRIME ROUTINE" -- so
        # MCP had FINISHED initialization and handed off, rather than
        # got lost.  Opt-in, because it costs a $display on every run
        # that asks for it.
        lines.append("  Reg#(HWordAddr) pcTrail0 <- mkReg(0);")
        lines.append("  Reg#(HWordAddr) lastNonZeroPc <- mkReg(0);")
    if op_trail:
        # WHICH INSTRUCTION DID THE MODEL REFUSE?  An unimplemented
        # operation sets the OP indicator and the program carries on
        # into its own error routine, so by the time the checks run
        # the PC is wherever that routine ended and the refusal's
        # address is gone.  This latches it.
        #
        # THE PC IT REPORTS IS THE ONE SAMPLED THE CLOCK BEFORE OP
        # WENT HIGH, which is a LOCATOR AND NOT A PROOF: this model
        # has a look-ahead, so getPC() is the instruction unit's
        # counter and can be running ahead of the operation that set
        # the bit.  Use it to find the row, then read the row.
        lines.append("  Reg#(HWordAddr) opTrailPc <- mkReg(0);")
        lines.append("  Reg#(Bit#(32)) opTrailStep <- mkReg(0);")
        lines.append("  Reg#(Bool) opTrailSeen <- mkReg(False);")
        lines.append("  Reg#(Bool) opTrailWas <- mkReg(False);")
        lines.append("  Reg#(HWordAddr) opTrailLastPc <- mkReg(0);")
        lines.append("  Reg#(Bit#(32)) opTrailCount <- mkReg(0);")
    if pc_log:
        lines.append("  Reg#(HWordAddr) pcLogLast <- mkReg(0);")
    if ipl_key:
        lines.append("  Reg#(Bool) iplKeyDone <- mkReg(False);")
        lines.append("  Reg#(Bit#(32)) iplKeyAt <- mkReg(0);")
        # A rule of its own: in run's it conflicts with a console key's
        # operatorConsoleKey (G0004).
        lines.append("  Reg#(Bool) iplSignalled <- mkReg(False);")
        lines.append("  rule iplSignal (iplKeyDone && !iplSignalled && stepCount == iplKeyAt + 500);")
        lines.append("    iplSignalled <= True;")
        lines.append(f"    core.io.operatorSignal({ipl_key[1]});")
        lines.append(f'    $display("OPERATOR ACTION: channel signal on channel {ipl_key[1]}, step %0d", stepCount);')
        lines.append("  endrule")
    if operator_signal and not isinstance(operator_signal, list):
        operator_signal = [operator_signal]
    # Actions with an arrival count (half-word, channel, unit, nth) are
    # taken apart: grouped by half-word, one arrival counter each.
    op_nth = {}
    for act in operator_signal or []:
        if len(act) > 3:
            op_nth.setdefault(act[0], []).append(act)
    operator_signal = [a for a in operator_signal or [] if len(a) <= 3]
    for k, _a in enumerate(operator_signal or []):
        lines.append(f"  Reg#(Bool) opSigDone{k} <- mkReg(False);")
    if op_nth:
        lines.append("  Reg#(HWordAddr) opNthLastPc <- mkReg(0);")
    for hw in op_nth:
        lines.append(f"  Reg#(Bit#(16)) opNthHits{hw} <- mkReg(0);")
    console_actions = console_actions or []
    lamp_checks = lamp_checks or []
    if console_actions:
        lines.append("  Reg#(HWordAddr) conLastPc <- mkReg(0);")
    for k, _a in enumerate(console_actions):
        lines.append(f"  Reg#(Bit#(16)) conHits{k} <- mkReg(0);")
        if _a[2][0] == 'type':
            lines.append(f"  Reg#(Bool) conTypeGo{k} <- mkReg(False);")
            lines.append(f"  Reg#(Bit#(8)) conTypeIdx{k} <- mkReg(0);")
    lines.append("  Reg#(Bit#(32)) fails <- mkReg(0);")
    if mem_dump:
        lines.append("  Reg#(Bit#(32)) dumpI <- mkReg(0);")
    refills = []
    if reader_deck:
        rd_path, rd_words, rd_first, refills = reader_deck
        refills = [tuple(r) if len(r) == 5 else (*r, True) for r in refills or []]
        assert not reader_image, "reader_deck and reader_image are exclusive"
        assert 0 < rd_first <= 32 and rd_first <= len(rd_words)
        for _hw, _nth, f0, n, _signal in refills:
            assert 0 < n <= 32 and 0 <= f0 and f0 + n <= len(rd_words), (f0, n)
        with open(rd_path, "w") as fh:
            for v in rd_words:
                fh.write(f"{v & ((1 << 64) - 1):016x}\n")
        lines.append(f'  RegFile#(Bit#(16), Bit#(64)) rdeck <- mkRegFileLoad("{rd_path}", 0, {len(rd_words) - 1});')
        if refills:
            lines.append("  Reg#(HWordAddr) rfLastPc <- mkReg(0);")
        for k, _r in enumerate(refills):
            # rfGo is written by `run` and read by the refill's rules: a
            # ConfigReg, so it orders neither
            lines.append(f"  Reg#(Bit#(16)) rfHits{k} <- mkReg(0);")
            lines.append(f"  Reg#(Bool) rfGo{k} <- mkConfigReg(False);")
            lines.append(f"  Reg#(Bool) rfDone{k} <- mkReg(False);")
            lines.append(f"  Reg#(Bit#(6)) rfIdx{k} <- mkReg(0);")
    lines.append("")
    lines.append("  function Action check(String label, Word64 got, Word64 expected) =")
    lines.append("    action")
    lines.append("      if (got == expected)")
    lines.append('        $display("PASS %s = %0d (0x%0x)", label, got, got);')
    lines.append("      else begin")
    lines.append('        $display("FAIL %s = %0d (0x%0x), expected %0d (0x%0x)", label, got, got, expected, expected);')
    lines.append("        fails <= fails + 1;")
    lines.append("      end")
    lines.append("    endaction;")
    lines.append("")
    # A BOUND IS NOT AN EQUALITY, and it needs its own message: "got
    # 6140103, expected 6140103" would have to be edited every time a
    # page lands, which is how a ratchet turns into noise and then gets
    # deleted.  "6140103 <= 10000000" survives an honest change.
    lines.append("  function Action checkAtMost(String label, Bit#(32) got, Bit#(32) bound) =")
    lines.append("    action")
    lines.append("      if (got <= bound)")
    lines.append('        $display("PASS %s = %0d (bound %0d)", label, got, bound);')
    lines.append("      else begin")
    lines.append('        $display("FAIL %s = %0d, which EXCEEDS the bound %0d", label, got, bound);')
    lines.append("        fails <= fails + 1;")
    lines.append("      end")
    lines.append("    endaction;")
    lines.append("")

    # INITIAL PROGRAM LOAD: the tape puts the program in core, so the
    # harness must NOT.  Pre-loading it would make the test pass even
    # if the IPL read moved nothing -- the whole point is that core
    # storage starts empty and the tape fills it.
    words = [] if ipl else words
    ecc_flips = ecc_flips or {}
    if ecc_flips:
        loaded = {a for a, _ in words}
        for a, pos in ecc_flips.items():
            if a < 32 or a not in loaded:
                raise SystemExit(f"ECCFLIP word {a}: must be a pre-loaded word at 32 or above")
            if not pos or any(not (0 <= q <= 71) for q in pos):
                raise SystemExit(f"ECCFLIP word {a}: positions must be 0-71, got {pos}")
        if fast_load:
            raise SystemExit("ECCFLIP is not supported with FASTLOAD")
    n_load = len(words)
    # With ipl=True there is nothing to load, and an empty `case` is a
    # bsc error (P0075, "Case statement with no clauses"), so the rule
    # is omitted rather than emitted empty.
    if n_load and fast_load:
        # FASTLOAD: bsc's time on the `case` below grows steeply with its
        # size (a 2,200-word image was still compiling after ten minutes,
        # 2026-11-08), so a large image is read from a hex file into a
        # RegFile at elaboration instead, and one rule copies it to core.
        with open(fast_load, "w") as img:
            for addr, val in words:
                img.write(f"{(addr << 64) | val:024x}\n")
        lines.append(f'  RegFile#(Bit#(32), Bit#(96)) image <- mkRegFileLoad("{fast_load}", 0, {n_load - 1});')
        lines.append(f"  rule load (phase < {n_load} && core.mem.writeReady());")
        lines.append("    let e = image.sub(phase);")
        # WORD 4 GOES IN BY loadWord4: a program store there leaves 0
        # (Reference Manual printed p.35), and a pre-load is storage
        # contents, not a program store (StretchStorage.bsv, loadWord4).
        lines.append("    if (e[95:64] == 4) core.mem.loadWord4(e[63:0]);")
        lines.append("    else core.mem.writeWord(truncate(e[95:64]), e[63:0]);")
        lines.append("    phase <= phase + 1;")
        lines.append("  endrule")
        lines.append("")
    elif n_load:
        lines.append(f"  rule load (phase < {n_load} && core.mem.writeReady());")
        lines.append("    case (phase)")
        for i, (addr, val) in enumerate(words):
            # Word 4 by loadWord4, as in the FASTLOAD rule above.
            meth = "loadWord4(" if addr == 4 else f"writeWord({addr}, "
            if addr in ecc_flips:
                m = 0
                for q in ecc_flips[addr]:
                    m |= 1 << (71 - q)
                lines.append(f"      {i}: core.mem.writeWordFault({addr}, 64'h{val:016x}, 72'h{m:018x});")
                continue
            lines.append(f"      {i}: core.mem.{meth}64'h{val:016x});")
        lines.append("    endcase")
        lines.append("    phase <= phase + 1;")
        lines.append("  endrule")
        lines.append("")

    n_reader = len(reader_image)
    reader_load_phase = n_load
    if reader_deck:
        n_reader = reader_deck[2]
        lines.append(f"  rule loadReader (phase >= {reader_load_phase} && phase < {reader_load_phase + n_reader});")
        lines.append(f"    Bit#(16) i = truncate(phase - {reader_load_phase});")
        lines.append("    core.io.loadReaderWord(truncate(i), rdeck.sub(i));")
        lines.append("    phase <= phase + 1;")
        lines.append("  endrule")
        lines.append("")
    elif n_reader:
        lines.append(f"  rule loadReader (phase >= {reader_load_phase} && phase < {reader_load_phase + n_reader});")
        lines.append(f"    case (phase - {reader_load_phase})")
        for i, val in enumerate(reader_image):
            lines.append(f"      {i}: core.io.loadReaderWord({i}, 64'h{val & ((1<<64)-1):016x});")
        lines.append("    endcase")
        lines.append("    phase <= phase + 1;")
        lines.append("  endrule")
        lines.append("")

    n_switch = len(console_switches) + (1 if console_neutral is not None else 0)
    switch_load_phase = reader_load_phase + n_reader
    if n_switch:
        lines.append(f"  rule loadSwitches (phase >= {switch_load_phase} && phase < {switch_load_phase + n_switch});")
        lines.append(f"    case (phase - {switch_load_phase})")
        for i, val in enumerate(console_switches):
            lines.append(f"      {i}: core.io.setConsoleSwitchWord({i}, 64'h{val & ((1<<64)-1):016x});")
        if console_neutral is not None:
            lines.append(f"      {len(console_switches)}: core.io.setConsoleKeysNeutral(64'h{console_neutral & ((1<<64)-1):016x});")
        lines.append("    endcase")
        lines.append("    phase <= phase + 1;")
        lines.append("  endrule")
        lines.append("")

    n_tape = len(tape_image)
    tape_load_phase = switch_load_phase + n_switch
    if n_tape:
        lines.append(f"  rule loadTape (phase >= {tape_load_phase} && phase < {tape_load_phase + n_tape});")
        lines.append(f"    case (phase - {tape_load_phase})")
        for i, val in enumerate(tape_image):
            lines.append(f"      {i}: core.io.writeTapeWord({i}, 64'h{val & ((1<<64)-1):016x});")
        lines.append("    endcase")
        lines.append("    phase <= phase + 1;")
        lines.append("  endrule")
        lines.append("")

    run_phase = tape_load_phase + n_tape
    lines.append(f"  rule setStart (phase == {run_phase});")
    if ipl:
        # Reference Manual printed p.126.  No setPC: the entry point
        # comes from the control word the tape's first word becomes,
        # which is the thing under test.
        lines.append("    core.iplStart();")
    else:
        lines.append(f"    core.setPC({prog.end_pc});")
    # >>> RAISE THE RUN LATCH ONCE. <<<  The core used to need a
    # `core.step()` pulse from the `run` rule every clock; it now owns
    # its own run state, so the harness says "go" here and "stop" in
    # afterRun.  `run` still fires once per clock and still counts, so
    # `stepCount` -- which every CYCLES bound and window asserts on --
    # keeps counting core clocks 1:1.
    if tape_ready is not None:
        lines.append(f"    core.io.setTapeUnitsReady({tape_ready & 0xff});")
    lines.append("    core.start();")
    if mem_reads is not None:
        lines.append("    memReadsAtStart <= core.mem.memReads();")
    lines.append(f"    phase <= {run_phase + 1};")
    lines.append("  endrule")
    lines.append("")

    # wait_for_io: stop on core.idle() rather than core.halted(), so a
    # BEW,$ that is waiting for an interruption keeps running until
    # nothing can wake it (StretchCore.bsv idle()).  For harnesses that
    # run an operating system; every other program keeps halted().
    halt_pred = "core.idle()" if wait_for_io else "core.halted()"
    run_phase += 1
    stop_guard = " && !stoppedAtPc" if stop_at_pc is not None else ""
    lines.append(f"  rule run (phase == {run_phase} && !{halt_pred} && stepCount < {step_cap}{stop_guard});")
    if isinstance(stop_at_pc, (tuple, list)):
        # ANY OF SEVERAL half-words (one bench whose runs end in different
        # places); the STOPPED line then names the one reached.
        assert stop_at_pc_hits == 1
        cond = " || ".join(f"core.getPC() == {a}" for a in stop_at_pc)
        lines.append(f"    if ({cond}) stoppedAtPc <= True;")
    elif stop_at_pc is not None and stop_at_pc_hits == 1:
        lines.append(f"    if (core.getPC() == {stop_at_pc}) stoppedAtPc <= True;")
    elif stop_at_pc is not None:
        # The Nth ARRIVAL at the half-word, for a place a polling loop
        # keeps coming back to: the run stops well inside the loop, and
        # having got there N times is itself the evidence of the loop.
        lines.append("    stopLastPc <= core.getPC();")
        lines.append(f"    if (core.getPC() == {stop_at_pc} && stopLastPc != {stop_at_pc}) begin")
        lines.append("      stopHits <= stopHits + 1;")
        lines.append(f"      if (stopHits + 1 == {stop_at_pc_hits}) stoppedAtPc <= True;")
        lines.append("    end")
    if pc_log:
        cond = " || ".join(f"(core.getPC() >= {a} && core.getPC() <= {b})" for a, b in pc_log)
        lines.append("    pcLogLast <= core.getPC();")
        lines.append(f"    if (core.getPC() != pcLogLast && ({cond})) "
                     '$display("PCLOG %0d %0d", core.getPC(), stepCount);')
    if console_actions:
        lines.append("    conLastPc <= core.getPC();")
    for k, (hw, nth, act) in enumerate(console_actions):
        lines.append(f"    if (core.getPC() == {hw} && conLastPc != {hw}) begin")
        # saturating: a 16-bit count that wrapped fired the action again
        # every 65,536 arrivals (seen in a spinning MCP loop, 2026-11-30)
        lines.append(f"      if (conHits{k} != '1) conHits{k} <= conHits{k} + 1;")
        lines.append(f"      if (conHits{k} + 1 == {nth}) begin")
        if act[0] == 'key':
            lines.append(f"        core.io.operatorConsoleKey(ConKey{act[1].capitalize()});")
            what = f"presses {act[1]}"
        elif act[0] == 'type':
            lines.append(f"        conTypeGo{k} <= True;")
            what = f"starts typing {len(act[1])} codes"
        elif act[0] == 'sw':
            lines.append(f"        core.io.setConsoleSwitchWord({act[1]}, 64'h{act[2] & ((1<<64)-1):016x});")
            what = f"sets console switch word {act[1]} to {act[2]:016x}"
        else:
            raise SystemExit(f"unknown console action {act!r}")
        lines.append(f'        $display("OPERATOR ACTION (OURS): console operator {what} at half-word {hw} (arrival {nth}), step %0d", stepCount);')
        lines.append("      end")
        lines.append("    end")
    for k, act in enumerate(operator_signal or []):
        hw, ch = act[0], act[1]
        lines.append(f"    if (!opSigDone{k} && core.getPC() == {hw}) begin")
        if len(act) > 2:
            lines.append(f"      core.io.operatorReadyTape({ch}, {act[2]});")
        else:
            lines.append(f"      core.io.operatorSignal({ch});")
        lines.append(f"      opSigDone{k} <= True;")
        unit = f" (tape unit {act[2]} made ready)" if len(act) > 2 else ""
        lines.append(f'      $display("OPERATOR ACTION: channel signal on channel {ch}{unit} at half-word {hw}, step %0d", stepCount);')
        lines.append("    end")
    if ipl_key:
        hw, ch = ipl_key
        lines.append(f"    if (!iplKeyDone && core.getPC() == {hw}) begin")
        lines.append("      core.iplKey();")
        lines.append("      iplKeyDone <= True;")
        lines.append("      iplKeyAt <= stepCount;")
        lines.append(f'      $display("OPERATOR ACTION: INITIAL PROGRAM LOAD pressed at half-word {hw}, step %0d", stepCount);')
        lines.append("    end")
    if op_nth:
        lines.append("    opNthLastPc <= core.getPC();")
    for hw, acts in op_nth.items():
        lines.append(f"    if (core.getPC() == {hw} && opNthLastPc != {hw}) begin")
        lines.append(f"      if (opNthHits{hw} != '1) opNthHits{hw} <= opNthHits{hw} + 1;")
        lines.append(f"      case (opNthHits{hw} + 1)")
        for _hw, ch, unit, nth in acts:
            lines.append(f"        {nth}: begin")
            lines.append(f"          core.io.operatorReadyTape({ch}, {unit});")
            lines.append(f'          $display("OPERATOR ACTION: channel signal on channel {ch} (tape unit {unit} made ready) at half-word {hw}, step %0d", stepCount);')
            lines.append("        end")
        lines.append("      endcase")
        lines.append("    end")
    if refills:
        lines.append("    rfLastPc <= core.getPC();")
    for k, (hw, nth, f0, n, _signal) in enumerate(refills):
        empty = ""
        if _signal == "empty":
            before = refills[k - 1] if k else None
            empty = f" && core.io.readerPos() >= {before[3] if before else reader_deck[2]}" + (
                f" && rfDone{k - 1}" if before else "")
            nth = 1         # of those counted here; the emulator counts from the start
        lines.append(f"    if (core.getPC() == {hw} && rfLastPc != {hw}{empty}) begin")
        lines.append(f"      if (rfHits{k} != '1) rfHits{k} <= rfHits{k} + 1;")
        lines.append(f"      if (rfHits{k} + 1 == {nth}) rfGo{k} <= True;")
        lines.append("    end")

    if pc_trail:
        lines.append("    pcTrail0 <= core.getPC();")
        lines.append("    if (core.getPC() != 0) lastNonZeroPc <= core.getPC();")
    if op_trail:
        # EVERY 0->1 EDGE, not just the first: MCP's interruption
        # system CLEARS the indicator once it has taken it, so a run
        # can refuse several operations and finish with the bit low.
        #
        # >>> THE COUNT IS A LOWER BOUND AND THE FIRST ADDRESS IS THE
        # FINDING. <<<  Measured 2026-10-23 on the MCP boot: the run
        # reports ONE edge, at half-word 1304, and ends with OP SET,
        # while the control run with printed p.45 taken out of the
        # image reports ONE edge at the SAME address and ends with OP
        # CLEAR.  One edge each does not by itself account for two
        # different endings, so something -- a clear and a re-set
        # between two samples, or a difference between
        # mem.readIndicators() and the word 11 the checks read -- is
        # not being seen here.  That is RECORDED AND NOT GUESSED AT;
        # docs/NEXT.md carries it.  What the trail is trusted for is
        # the ADDRESS of the first raise, which the control run
        # reproduces exactly.
        lines.append("    opTrailWas <= (core.mem.readIndicators()[64 - 1 - 15] == 1);")
        lines.append("    if (!opTrailWas && core.mem.readIndicators()[64 - 1 - 15] == 1) begin")
        lines.append("      opTrailCount <= opTrailCount + 1;")
        lines.append("      opTrailLastPc <= core.getPC();")
        lines.append("      if (!opTrailSeen) begin")
        lines.append("        opTrailSeen <= True;")
        lines.append("        opTrailPc <= core.getPC();")
        lines.append("        opTrailStep <= stepCount;")
        lines.append("      end")
        lines.append("    end")
    lines.append("    stepCount <= stepCount + 1;")
    lines.append("  endrule")
    lines.append("")
    stop_or = " || stoppedAtPc" if stop_at_pc is not None else ""
    for k, (hw, nth, act) in enumerate(console_actions):
        if act[0] != 'type':
            continue
        codes = act[1]
        lines.append(f"  rule conType{k} (phase == {run_phase} && conTypeGo{k} && conTypeIdx{k} < {len(codes)});")
        lines.append(f"    case (conTypeIdx{k})")
        for j, c in enumerate(codes):
            lines.append(f"      {j}: core.io.operatorType(8'h{c:02x});")
        lines.append("    endcase")
        lines.append(f"    conTypeIdx{k} <= conTypeIdx{k} + 1;")
        lines.append("  endrule")
        lines.append("")
    for k, (hw, nth, f0, n, signal) in enumerate(refills):
        # The refill's words, one a clock, then the reader's position back
        # to 0 and its CS.  setReaderPos and operatorSignal conflict with
        # the core methods `run` uses (bsc G0004 inside one rule), so they
        # are rules of their own, MORE URGENT than `run`: `run` (the step
        # count and the PC watches) misses the clocks they fire in, at
        # most n + 1 a refill.
        lines.append(f'  (* descending_urgency = "rfPos{k}, rfCopy{k}, run" *)')
        lines.append(f"  rule rfCopy{k} (phase == {run_phase} && rfGo{k} && rfIdx{k} < {n});")
        lines.append(f"    core.io.loadReaderWord(truncate(rfIdx{k}), rdeck.sub({f0} + zeroExtend(rfIdx{k})));")
        lines.append(f"    rfIdx{k} <= rfIdx{k} + 1;")
        lines.append("  endrule")
        lines.append(f"  rule rfPos{k} (phase == {run_phase} && rfGo{k} && rfIdx{k} == {n} && !rfDone{k});")
        lines.append("    core.io.setReaderPos(0);")
        if signal:
            lines.append("    core.io.operatorSignal(32);")
        lines.append(f"    rfDone{k} <= True;")
        lines.append(f'    $display("OPERATOR ACTION: the reader refilled with deck words {f0}-{f0 + n - 1} (arrival {nth} at half-word {hw}){" and readied" if signal else ""}");')
        if signal:
            lines.append(f'    $display("OPERATOR ACTION: channel signal on channel 32 (reader refill) at half-word {hw}, step %0d", stepCount);')
        lines.append("  endrule")
        lines.append("")
    lines.append(f"  rule afterRun (phase == {run_phase} && ({halt_pred} || stepCount == {step_cap}{stop_or}));")
    if stop_at_pc is not None:
        # A DELIBERATE STOP IS NOT A FAILURE, but it must announce
        # itself: every check below reads MID-EXECUTION state, and a
        # reader who does not know that will misread all of them.
        lines.append("    if (stoppedAtPc)")
        if isinstance(stop_at_pc, (tuple, list)):
            lines.append('      $display("STOPPED DELIBERATELY at half-word %0d after %0d steps -- the checks below read MID-EXECUTION state", core.getPC(), stepCount);')
        else:
            lines.append(f'      $display("STOPPED DELIBERATELY at half-word {stop_at_pc} after %0d steps -- the checks below read MID-EXECUTION state", stepCount);')
        lines.append(f"    else if (!{halt_pred}) begin")
    else:
        lines.append(f"    if (!{halt_pred}) begin")
    lines.append(f"      $display(\"FAIL: step cap ({step_cap}) reached without halting -- checks below run against mid-execution state\");")
    lines.append(f"      fails <= fails + 1;")
    lines.append(f"    end")
    if pc_trail:
        lines.append('    $display("PC TRAIL: last non-zero half-word address %0d, after %0d steps", lastNonZeroPc, stepCount);')
    if op_trail:
        lines.append("    if (opTrailSeen)")
        lines.append('      $display("OP TRAIL: operation invalid raised %0d times; first at half-word address %0d after %0d steps, last at %0d", opTrailCount, opTrailPc, opTrailStep, opTrailLastPc);')
        lines.append("    else")
        lines.append('      $display("OP TRAIL: operation invalid never set");')
    if mem_reads is not None:
        lines.append("    memReadsRun <= core.mem.memReads() - memReadsAtStart;")
    if ecc_counts is not None:
        lines.append("    eccCorRun <= core.mem.eccCorrected();")
        lines.append("    eccUncRun <= core.mem.eccUncorrectable();")
    # STRETCH_HALT_REPORT=1: print every program's halt clock and total
    # read count, pinned or not, so that a behaviour-preserving change can
    # be diffed against a baseline suite log on the clocks NO check pins
    # (added 2026-11-18 for the mkVflBox stage, plan §1c step 5e).  Off
    # by default; it changes no check.
    import os as _os
    if _os.environ.get('STRETCH_HALT_REPORT'):
        lines.append('    $display("HALTREPORT cycles=%0d memreads=%0d", stepCount, core.mem.memReads());')
    lines.append(f"    phase <= {run_phase + 1};")
    lines.append("  endrule")
    lines.append("")

    # >>> DROPPING THE RUN LATCH NEEDS ITS OWN PHASE. <<<  `stop()`
    # writes the latch, and the latch gates the rules that write
    # `haltedReg`, so bsc annotates `core.stop()` and `core.halted()`
    # as conflicting at mkStretchCore's synthesized boundary: a rule may
    # not use both, and `afterRun`'s own GUARD reads `halted()`.  This
    # is the same conflict StretchSmoke's `restartRnx` already records
    # for `setPC` and `mem.readWordResp`, and the same fix -- give it a
    # phase of its own.
    #
    # On the HALT path the core has already stopped itself, because
    # `stepping` includes `!haltedReg`; this is what covers the step-cap
    # path, where the core would otherwise keep running while the check
    # phases below read storage through the interface it is using.
    run_phase += 1
    lines.append(f"  rule stopRun (phase == {run_phase});")
    lines.append("    core.stop();")
    lines.append(f"    phase <= {run_phase + 1};")
    lines.append("  endrule")
    lines.append("")

    # Each check is two phases: issue the read, then collect it once
    # core.mem.responseReady() says the memory units have answered
    # (variable latency -- docs/microarchitecture_plan.md stage 1).
    # The loader likewise waits for writeReady(), since stores queue
    # behind busy memory units.
    check_phase0 = run_phase + 1
    for i, (label, addr_expr, expected) in enumerate(checks):
        # 0o4300, as stretch/emu/run_deck.py takes it, is 'o4300 in BSV.
        addr_expr = re.sub(r"\b0o(?=[0-7])", "'o", addr_expr)
        req_phase = check_phase0 + 2 * i
        resp_phase = req_phase + 1
        lines.append(f"  rule checkReq{i} (phase == {req_phase});")
        lines.append(f"    core.mem.readWordReq({addr_expr});")
        lines.append(f"    phase <= {resp_phase};")
        lines.append("  endrule")
        lines.append("")
        lines.append(f"  rule checkResp{i} (phase == {resp_phase} && core.mem.responseReady());")
        lines.append(f"    let v{i} <- core.mem.readWordResp();")
        lines.append(f'    check("{label}", v{i}, 64\'h{expected & ((1<<64)-1):016x});')
        lines.append(f"    phase <= {resp_phase + 1};")
        lines.append("  endrule")
        lines.append("")

    pcheck_phase0 = check_phase0 + 2 * len(checks)
    for i, (label, dev_idx, expected) in enumerate(printer_checks):
        lines.append(f"  rule pcheck{i} (phase == {pcheck_phase0 + i});")
        lines.append(f'    check("{label}", core.io.readPrinterWord({dev_idx}), 64\'h{expected & ((1<<64)-1):016x});')
        lines.append(f"    phase <= {pcheck_phase0 + i + 1};")
        lines.append("  endrule")
        lines.append("")

    # CONSOLE CHECKS -- what MCP printed.  Same shape as the printer's
    # above, against the console's own paper, because the paper is a
    # device image and not a word of storage.
    #
    # TWO PHASES PER WORD SINCE 2026-11-25: the paper is a BRAM
    # (StretchIO.bsv consoleImg), so readConsoleReq in one phase is
    # answered by readConsoleResp in the next.  These phases run after
    # stopRun, so the extra clocks are the testbench's and no CYCLES
    # pin or step count sees them.
    ccheck_phase0 = pcheck_phase0 + len(printer_checks)
    for i, (label, dev_idx, expected) in enumerate(console_checks):
        rq = ccheck_phase0 + 2 * i
        lines.append(f"  rule ccheckReq{i} (phase == {rq});")
        lines.append(f"    core.io.readConsoleReq({dev_idx});")
        lines.append(f"    phase <= {rq + 1};")
        lines.append("  endrule")
        lines.append(f"  rule ccheck{i} (phase == {rq + 1});")
        lines.append(f'    check("{label}", core.io.readConsoleResp(), 64\'h{expected & ((1<<64)-1):016x});')
        lines.append(f"    phase <= {rq + 2};")
        lines.append("  endrule")
        lines.append("")

    # CONSOLE DUMP -- the first `console_dump` words of the console's
    # paper, DISPLAYED and not checked, as "CONSOLE <i> <hex>" lines.
    # For a run whose console text is checked by a separate reader of
    # the log (tests/check_console_text.py), which can look for a
    # message wherever MCP happened to type it.  Two phases per word,
    # as the checks above.
    cdump_phase0 = ccheck_phase0 + 2 * len(console_checks)
    for i in range(console_dump):
        rq = cdump_phase0 + 2 * i
        lines.append(f"  rule cdumpReq{i} (phase == {rq});")
        lines.append(f"    core.io.readConsoleReq({i});")
        lines.append(f"    phase <= {rq + 1};")
        lines.append("  endrule")
        lines.append(f"  rule cdump{i} (phase == {rq + 1});")
        lines.append(f'    $display("CONSOLE {i} %016h", core.io.readConsoleResp());')
        lines.append(f"    phase <= {rq + 2};")
        lines.append("  endrule")
        lines.append("")

    tcheck_phase0 = cdump_phase0 + 2 * console_dump
    for i, (label, tape_idx, expected) in enumerate(tape_checks):
        lines.append(f"  rule tcheck{i} (phase == {tcheck_phase0 + i});")
        lines.append(f'    check("{label}", core.io.readTapeWord({tape_idx}), 64\'h{expected & ((1<<64)-1):016x});')
        lines.append(f"    phase <= {tcheck_phase0 + i + 1};")
        lines.append("  endrule")
        lines.append("")

    # Final instruction-counter check ("PC=EXPECTED"): where the
    # program halted. A branch to itself halts this model (StretchCore
    # halted() becomes True when next == pc), which is exactly the I-Box
    # diagnostics' own "BD,$" hang-on-failure idiom -- so a verbatim
    # diagnostic block can be run with its own pass/fail mechanism
    # intact: pass = halted at the block's end, fail = halted at the
    # offending hang, distinguishable by PC alone.
    # MEMORY DUMP -- `mem_dump` = (first word, count): every word in the
    # range is DISPLAYED, not checked, as "MEMDUMP <word> <hex>" lines,
    # for a test whose expected memory is too large for one rule per
    # word (the 7030 SMAC's output cards, docs/smac_7030.md).  One
    # request/response pair of rules, looping on a counter.
    # LAMP CHECKS -- what the console operator would see (docs/console.md
    # §1.3, §1.6), read after the run like the tape checks.
    lamp_expr = {
        'keylights': "core.io.consoleKeyLights()",
        'display':   "core.io.consoleNumDisplay()",
        'binlights': "zeroExtend(core.io.consoleBinLights())",
        'wait':      "(core.io.consoleWaitLight() ? 64'd1 : 64'd0)",
        'enter':     "(core.io.consoleEnterLight() ? 64'd1 : 64'd0)",
        'reserved':  "(core.io.consoleReservedLight() ? 64'd1 : 64'd0)",
        'check':     "(core.io.consoleCheckLight() ? 64'd1 : 64'd0)",
        'gongs':     "zeroExtend(core.io.consoleGongs())",
        'kbd':       "(core.io.consoleKbdEnabled() ? 64'd1 : 64'd0)",
    }
    lcheck_phase0 = tcheck_phase0 + len(tape_checks)
    for i, (label, what, expected) in enumerate(lamp_checks):
        lines.append(f"  rule lcheck{i} (phase == {lcheck_phase0 + i});")
        lines.append(f'    check("{label}", {lamp_expr[what]}, 64\'h{expected & ((1<<64)-1):016x});')
        lines.append(f"    phase <= {lcheck_phase0 + i + 1};")
        lines.append("  endrule")
        lines.append("")
    dump_phase = lcheck_phase0 + len(lamp_checks)
    if mem_dump:
        d_start, d_count = mem_dump
        lines.append(f"  rule dumpReq (phase == {dump_phase});")
        lines.append(f"    core.mem.readWordReq(fromInteger({d_start}) + truncate(dumpI));")
        lines.append(f"    phase <= {dump_phase + 1};")
        lines.append("  endrule")
        lines.append("")
        lines.append(f"  rule dumpResp (phase == {dump_phase + 1} && core.mem.responseReady());")
        lines.append("    let dv <- core.mem.readWordResp();")
        lines.append(f'    $display("MEMDUMP %0d %016h", {d_start} + dumpI, dv);')
        lines.append("    dumpI <= dumpI + 1;")
        lines.append(f"    phase <= (dumpI + 1 < {d_count}) ? {dump_phase} : {dump_phase + 2};")
        lines.append("  endrule")
        lines.append("")
        dump_phase += 2
    pccheck_phase = dump_phase
    # Cycle bound ("CYCLES<=N"): the run rule fires once per clock, so
    # stepCount at halt is the program's cycle count on this model
    # (one step() = one clock of the microarchitecture model, docs/
    # microarchitecture_plan.md). A separate check from the architectural ones
    # so a timing regression never masquerades as a wrong result.
    if cycle_bound is not None:
        lines.append(f"  rule cyclecheck (phase == {pccheck_phase});")
        lines.append(f"    if (stepCount <= {cycle_bound})")
        lines.append(f'      $display("PASS cycles = %0d (bound {cycle_bound})", stepCount);')
        lines.append("    else begin")
        lines.append(f'      $display("FAIL cycles = %0d, bound {cycle_bound}", stepCount);')
        lines.append("      fails <= fails + 1;")
        lines.append("    end")
        lines.append(f"    phase <= {pccheck_phase + 1};")
        lines.append("  endrule")
        lines.append("")
        pccheck_phase += 1
    # TWO-SIDED cycle check ("CYCLES=N+-T"), which the one-sided bound
    # above cannot express.  docs/microarchitecture_roadmap.md's M0 asks
    # for it by name, and the reason is that a bound only catches a model
    # that got SLOWER.  Every structural change in M1 and M2 makes the
    # machine FASTER -- overlap is the whole point -- so a bound passes
    # more easily the more overlap is added, and would have passed a
    # look-ahead that retired every instruction in one clock.  A window
    # fails in both directions and names the actual count either way.
    if cycle_window is not None:
        want, tol = cycle_window
        lo, hi = want - tol, want + tol
        lines.append(f"  rule cyclewindow (phase == {pccheck_phase});")
        lines.append(f"    if (stepCount >= {lo} && stepCount <= {hi})")
        lines.append(f'      $display("PASS cycles = %0d (want {want} +- {tol})", stepCount);')
        lines.append("    else begin")
        lines.append(f'      $display("FAIL cycles = %0d, want {want} +- {tol} ({lo}..{hi})", stepCount);')
        lines.append("      fails <= fails + 1;")
        lines.append("    end")
        lines.append(f"    phase <= {pccheck_phase + 1};")
        lines.append("  endrule")
        lines.append("")
        pccheck_phase += 1
    # MEMORY READ COUNT ("MEMREADS=N"), exact.  What it pins is whether
    # an operation fetched its operand at all: a level the I-box loads
    # with no operand address (prepareExec's completesWithoutFetch) makes
    # one read fewer, and when nothing waits on that read no CYCLES pin
    # sees it (docs/NEXT.md, COMPLETES WITHOUT FETCH).  Model behaviour,
    # like every count of this model's own requests: no source prints one.
    if mem_reads is not None:
        lines.append(f"  rule memreadscheck (phase == {pccheck_phase});")
        lines.append(f"    if (memReadsRun == {mem_reads})")
        lines.append(f'      $display("PASS memory reads = %0d (want {mem_reads})", memReadsRun);')
        lines.append("    else begin")
        lines.append(f'      $display("FAIL memory reads = %0d, want {mem_reads}", memReadsRun);')
        lines.append("      fails <= fails + 1;")
        lines.append("    end")
        lines.append(f"    phase <= {pccheck_phase + 1};")
        lines.append("  endrule")
        lines.append("")
        pccheck_phase += 1
    if ecc_counts is not None:
        for nm, reg, want in (("corrected single errors", "eccCorRun", ecc_counts[0]),
                              ("uncorrectable words", "eccUncRun", ecc_counts[1])):
            if want is None:
                continue
            lines.append(f"  rule ecccheck{reg} (phase == {pccheck_phase});")
            lines.append(f"    if ({reg} == {want})")
            lines.append(f'      $display("PASS ECC {nm} = %0d (want {want})", {reg});')
            lines.append("    else begin")
            lines.append(f'      $display("FAIL ECC {nm} = %0d, want {want}", {reg});')
            lines.append("      fails <= fails + 1;")
            lines.append("    end")
            lines.append(f"    phase <= {pccheck_phase + 1};")
            lines.append("  endrule")
            lines.append("")
            pccheck_phase += 1
    if pc_check is not None:
        lines.append(f"  rule pccheck (phase == {pccheck_phase});")
        lines.append(f'    check("PC (half-word address)", zeroExtend(core.getPC()), {pc_check});')
        lines.append(f"    phase <= {pccheck_phase + 1};")
        lines.append("  endrule")
        lines.append("")
        pccheck_phase += 1
    # THE LAST NON-ZERO PC, AS A CHECK AND NOT ONLY A MESSAGE.
    #
    # pc_trail above explains why a run that branches into zeroed
    # storage reports PC 0: a zero half-word is BRANCH ENABLED to 0.0,
    # so the counter sits at zero for the rest of the run and
    # `pc_check` can only assert the value every such run has.  The
    # TRAIL is the datum in that case -- the last address the program
    # reached under its own control -- and a $display is not a check.
    #
    # Requires pc_trail (the register it reads is only declared then).
    if pc_trail_check is not None:
        assert pc_trail, "pc_trail_check needs pc_trail"
        lines.append(f"  rule pctrailcheck (phase == {pccheck_phase});")
        lines.append('    check("last non-zero PC (half-word address)", '
                     f'zeroExtend(lastNonZeroPc), {pc_trail_check});')
        lines.append(f"    phase <= {pccheck_phase + 1};")
        lines.append("  endrule")
        lines.append("")
        pccheck_phase += 1
    # >>> HOW LONG THE RUN TOOK, AS A CHECK AND NOT A $display. <<<
    #
    # THIS IS NOT THE STEP CAP AND MUST NOT BE CONFLATED WITH IT.  The
    # cap is a safety valve: if the machine never halts, stop and say
    # so.  Lowering the cap to bound a run's LENGTH makes the run stop
    # mid-execution, so every later check reads a half-finished machine
    # -- measured 2026-10-29, a cap of 6,000,000 against a 6,140,103-step
    # boot produced THIRTY-FOUR failures with the console words reading
    # zero and the PC at 862, not one of which said "the run got
    # longer".  verify_no_probes.py pins the cap at its canonical value
    # for exactly that reason and it is right to.
    #
    # This fires without truncating anything: the run completes, then
    # the bound is checked like any other datum.
    #
    # WHAT IT GUARDS.  MCP's boot took 22,118,685 steps of which about
    # SIXTEEN MILLION were a stretch where $10 was never written -- the
    # signature of a chained SYN losing its index register.  It was
    # invisible: the run halted in the right place with every check
    # passing, because nothing bounded the length.  Thirteen model-side
    # hypotheses were refuted before the defect was found in the
    # assembler.
    if max_steps_check is not None:
        lines.append(f"  rule maxstepscheck (phase == {pccheck_phase});")
        lines.append('    checkAtMost("steps to completion", stepCount, '
                     f'{max_steps_check});')
        lines.append(f"    phase <= {pccheck_phase + 1};")
        lines.append("  endrule")
        lines.append("")
        pccheck_phase += 1

    finish_phase = pccheck_phase
    lines.append(f"  rule finish (phase == {finish_phase});")
    lines.append("    if (fails == 0)")
    lines.append('      $display("ALL TESTS PASSED");')
    lines.append("    else")
    lines.append('      $display("%0d TEST(S) FAILED", fails);')
    # A no-op unless STRETCH_DISK_SAVE names a file (host_tape.c).
    lines.append("`ifdef HOST_TAPE")
    lines.append("    host_disk_save();")
    lines.append("`endif")
    lines.append("    $finish(0);")
    lines.append("  endrule")
    lines.append("")
    lines.append("endmodule")
    lines.append("")
    lines.append("endpackage")
    return "\n".join(lines) + "\n"


if __name__ == '__main__':
    # Simple CLI: gen_tb.py program.strap ModuleName [ARG ...], where ARG is
    # one of:
    #   LABEL:ADDR=EXPECTED    -- a core-storage check (as before)
    #   P:LABEL:INDEX=EXPECTED -- a simulated-printer-word check (INDEX is a
    #                             plain device index 0..DeviceWords-1, not a
    #                             STRAP expression, since the printer has no
    #                             addressing of its own -- see StretchIO.bsv)
    #   R=W0,W1,W2,...         -- pre-load the simulated card reader's image
    #                             with these words, in order, index 0 first
    #                             (int(x,0), so hex "0x..." or decimal both
    #                             work); at most one R= argument is allowed
    #   T=W0,W1,W2,...         -- pre-load the simulated tape's image, same
    #                             syntax as R=; at most one T= argument
    #   CYCLES<=N              -- check that the run halted within N clock
    #                             cycles (stepCount); the timing oracle,
    #                             kept separate from the result checks
    #   CYCLES=N+-T            -- check that the run halted in N+-T clock
    #                             cycles: TWO-SIDED, so a change that makes
    #                             the model too FAST fails too.  Written
    #                             "CYCLES=120+-3"; the unicode plus-minus is
    #                             accepted as well.  Use this and not the
    #                             bound for anything judging overlap
    #   MEMREADS=N             -- check that the run made exactly N
    #                             storage read requests (the MBCU's
    #                             count, setStart to afterRun): pins
    #                             whether an operation fetched at all
    #   ECCFLIP=WORD:P,P,...   -- pre-load storage word WORD (a plain
    #                             word address) with IBM positions P
    #                             (0-71; 64-71 the check bits) inverted
    #                             after its check bits are generated: a
    #                             TEST HOOK (OURS), fidelity_plan.md A10.
    #                             May be given once per word
    #   ECCCOR=N / ECCUNC=N    -- check that the run's storage reads met
    #                             exactly N corrected single errors / N
    #                             uncorrectable words
    #   WAITIO                 -- stop when the core is IDLE (halted and
    #                             nothing can interrupt it), not merely
    #                             halted: a BEW,$ waiting on I/O runs on
    #   FASTLOAD=PATH          -- write the image to PATH and load it from
    #                             there, for an image too big for a `case`
    #   DUMP=FIRST,COUNT       -- after the run, display COUNT words of
    #                             core from word FIRST as MEMDUMP lines
    #   STOPAT=HW,N            -- stop DELIBERATELY at the Nth arrival of
    #                             the instruction counter at half-word HW
    #                             (generate()'s stop_at_pc/_hits): for a
    #                             program that loops by design or by
    #                             misprint, where there is no halt to pin.
    #                             The checks then read mid-run state, so
    #                             pin only words the loop cannot move
    #   ENTRY=SYMBOL           -- start at SYMBOL (a half-word-aligned
    #                             label of the deck) instead of the END
    #                             target: for a transcribed listing with
    #                             several independent segments, each
    #                             ending in its own exit (jb_ax4b routine
    #                             148's TESTs 1 and 2, one B,SSW per
    #                             segment), so one deck can run each
    #                             segment from its own entry label
    #   PC=EXPECTED            -- check the instruction counter (a 19-bit
    #                             half-word address) where the program
    #                             halted; see the pccheck rule above
    #   TC:LABEL:INDEX=EXPECTED -- a simulated-tape-word check (INDEX is a
    #                             plain tape index 0..TapeWords-1), for
    #                             verifying what a W instruction wrote to
    #                             tape -- see StretchIO.bsv
    if len(sys.argv) < 3:
        print(f"usage: {sys.argv[0]} program.strap ModuleName "
              f"[LABEL:ADDR=EXPECTED | P:LABEL:INDEX=EXPECTED | "
              f"TC:LABEL:INDEX=EXPECTED | R=W0,W1,... | T=W0,W1,... ...]",
              file=sys.stderr)
        sys.exit(1)
    with open(sys.argv[1]) as f:
        src = f.read()
    try:
        prog = strap2_program(src) if "ASM=strap2" in sys.argv[3:] else assemble(src)
    except AssemblerError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    module_name = sys.argv[2]
    checks = []
    printer_checks = []
    tape_checks = []
    reader_image = None
    tape_image = None
    pc_check = None
    cycle_bound = None
    cycle_window = None
    mem_reads = None
    # STEPS=N raises the run rule's step cap.  A deck needs this when
    # it executes instructions the TIMING MODEL charges heavily for:
    # the cap counts core clocks, and an instruction's budget
    # holds the machine for its duration.  Store Root is 108 clocks
    # (Perf. Char. Table 2, printed p.3-5: 2 pre-execution + 106
    # execution), so a deck doing several of them needs a cap sized
    # for that, not for the flat 3 every floating-point instruction
    # used to cost.
    step_cap = 30000
    wait_for_io = False
    mem_dump = None
    fast_load = None
    stop_at_pc = None
    stop_at_pc_hits = 1
    operator_signal = None
    tape_ready = None
    console_switches = []
    console_neutral = None
    console_actions = []
    lamp_checks = []
    ecc_flips = {}
    ecc_cor = ecc_unc = None
    for spec in sys.argv[3:]:
        if spec == 'ASM=strap2':
            continue
        elif spec == 'WAITIO':
            # stop on core.idle(), not core.halted(): see generate()
            wait_for_io = True
        elif spec.startswith('ENTRY='):
            sym = spec[6:]
            if sym not in prog.symtab:
                raise SystemExit(f"ENTRY= names an undefined symbol: {sym!r}")
            if prog.symtab[sym] % 32 != 0:
                raise SystemExit(f"ENTRY={sym} is not half-word aligned")
            prog.end_pc = prog.symtab[sym] // 32
        elif spec.startswith('PC='):
            pc_check = int(spec[3:], 0)
        elif spec.startswith('STOPAT='):
            hw, n = spec[7:].split(',')
            stop_at_pc, stop_at_pc_hits = int(hw, 0), int(n, 0)
        elif spec.startswith('OPSIG='):
            # OPSIG=HW,CH: the operator readies the unit on channel CH
            # at the first arrival at half-word HW (generate()'s
            # operator_signal)
            # OPSIG=HW,CH,UNIT: the operator readies tape unit UNIT
            # (StretchIO.operatorReadyTape)
            operator_signal = tuple(int(x, 0) for x in spec[6:].split(','))
        elif spec.startswith('CSW='):
            # CSW=I,VALUE: console switch word I before the run
            i, v = (int(x, 0) for x in spec[4:].split(','))
            while len(console_switches) <= i:
                console_switches.append(0)
            console_switches[i] = v
        elif spec.startswith('CNEUTRAL='):
            console_neutral = int(spec[9:], 0)
        elif spec.startswith('CON='):
            # CON=HW[@N],ENTER|SIGNAL|END|ERASE
            # CON=HW[@N],TYPE,HEXBYTES    (e.g. TYPE,1c1d1e)
            # CON=HW[@N],SW,I,VALUE
            parts = spec[4:].split(',')
            where = parts[0]
            hw, nth = (where.split('@') + ['1'])[:2]
            hw, nth = int(hw, 0), int(nth, 0)
            if parts[1] in ('ENTER', 'SIGNAL', 'END', 'ERASE'):
                act = ('key', parts[1])
            elif parts[1] == 'TYPE':
                hx = parts[2]
                act = ('type', [int(hx[j:j + 2], 16) for j in range(0, len(hx), 2)])
            elif parts[1] == 'SW':
                act = ('sw', int(parts[2], 0), int(parts[3], 0))
            else:
                raise SystemExit(f"CON= action not understood: {spec!r}")
            console_actions.append((hw, nth, act))
        elif spec.startswith('CL:'):
            label, rest = spec[3:].split(':', 1)
            what, expected = rest.split('=', 1)
            lamp_checks.append((label, what, int(expected, 0)))
        elif spec.startswith('TAPEREADY='):
            # TAPEREADY=MASK: the tape units ready at the start (bit u =
            # unit u; generate()'s tape_ready)
            tape_ready = int(spec[10:], 0)
        elif spec.startswith('STEPS='):
            step_cap = int(spec[6:], 0)
        elif spec.startswith('CYCLES<='):
            cycle_bound = int(spec[8:], 0)
        elif spec.startswith('CYCLES='):
            body = spec[7:].replace('\u00b1', '+-')
            if '+-' not in body:
                raise SystemExit(
                    "CYCLES= needs a tolerance, written N+-T (a bare "
                    "equality would be a bound with extra steps); got "
                    + repr(spec))
            n, t = body.split('+-', 1)
            cycle_window = (int(n, 0), int(t, 0))
        elif spec.startswith('MEMREADS='):
            mem_reads = int(spec[9:], 0)
        elif spec.startswith('ECCFLIP='):
            w, ps = spec[8:].split(':', 1)
            if int(w, 0) in ecc_flips:
                raise SystemExit(f"ECCFLIP given twice for word {w}")
            ecc_flips[int(w, 0)] = [int(x, 0) for x in ps.split(',')]
        elif spec.startswith('ECCCOR='):
            ecc_cor = int(spec[7:], 0)
        elif spec.startswith('ECCUNC='):
            ecc_unc = int(spec[7:], 0)
        elif spec.startswith('FASTLOAD='):
            fast_load = spec[9:]
        elif spec.startswith('DUMP='):
            a0, n0 = spec[5:].split(',')
            mem_dump = (int(a0, 0), int(n0, 0))
        elif spec.startswith('R='):
            reader_image = [int(x, 0) for x in spec[2:].split(',') if x]
        elif spec.startswith('T='):
            tape_image = [int(x, 0) for x in spec[2:].split(',') if x]
        elif spec.startswith('P:'):
            label, rest = spec[2:].split(':', 1)
            idx_expr, expected = rest.split('=', 1)
            printer_checks.append((label, int(idx_expr, 0), int(expected, 0)))
        elif spec.startswith('TC:'):
            label, rest = spec[3:].split(':', 1)
            idx_expr, expected = rest.split('=', 1)
            tape_checks.append((label, int(idx_expr, 0), int(expected, 0)))
        else:
            label, rest = spec.split(':', 1)
            addr_expr, expected = rest.split('=', 1)
            checks.append((label, addr_expr, int(expected, 0)))
    # A RUN WITH NO PLANTED FAULT MUST MEET NONE (fidelity_plan.md A10):
    # without ECCFLIP= the counts default to 0 and 0, so every deck in the
    # suite asserts that the check bits never correct or flag a word it
    # did not plant -- the power-on pattern included (StretchMemory.bsv,
    # eccPowerOnBias).
    if ecc_cor is None and ecc_unc is None:
        ecc_counts = None if ecc_flips else (0, 0)
    else:
        ecc_counts = (ecc_cor, ecc_unc)
    print(generate(module_name, prog, checks, step_cap=step_cap,
                    reader_image=reader_image,
                    printer_checks=printer_checks, tape_image=tape_image,
                    tape_checks=tape_checks, pc_check=pc_check,
                    cycle_bound=cycle_bound,
                    cycle_window=cycle_window, wait_for_io=wait_for_io,
                    mem_dump=mem_dump, fast_load=fast_load,
                    stop_at_pc=stop_at_pc, stop_at_pc_hits=stop_at_pc_hits,
                    mem_reads=mem_reads, operator_signal=operator_signal,
                    tape_ready=tape_ready, ecc_flips=ecc_flips,
                    ecc_counts=ecc_counts,
                    console_switches=console_switches,
                    console_actions=console_actions,
                    console_neutral=console_neutral,
                    lamp_checks=lamp_checks))
