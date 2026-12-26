#!/usr/bin/env python3
"""check_uc1a_tape.py -- IBM's TP LD1 (JA UD1A) makes a maintenance tape of two
programs, and IBM's control routine (JA UC1A) at the head of each record loads and
runs them (../decks/uc1a.strap, both programs in one listing).

THE TWO PROGRAMS, as IBM's own write-ups say they go on the tape:
  0  SSIP, control word at 1300.0 as in its listing, exit branch in 1310.0 ("Maintenance
     Tape Control Card", ja_ua1_ssip PDF p.6), which is SEN: SSIP started with nothing
     to do takes the branch for a test's return address and goes there
  1  JB AF1C's first words (PDF p.7: BD, Z,3.0, Z,0.0 at 10000.0) and routines F200-F202
     with their constants.  IBM's exits are at 32133.4 and 32134.0, past what is
     transcribed; here (OURS) the exit is where the transcription stops, 12001.4.

  make   TP LD1 is in storage as its own load would leave it (OURS: the model's IPL
         reads only its tape).  Cards: L card, SSIP, L card, JB AF1C, E card.
         Checked: the messages ("PROGRAM SEQUENCE", "NO. IDENTITY", "00. SSIP",
         "01. SMFF1C", "END": listing PDF p.17); the reel, word by word, against the
         records worked out from the listing's control words.
  run    a new machine reads that reel.  No selection switch is on, so the control
         routine runs every program and starts again; sense switch 36 asks SSIP for the
         section identities.  Checked: "00. SSIP", "01. SMFF1C", F200-F202, then the
         last record's rewind and "00. SSIP", "01. SMFF1C" again.
  select maintenance switch 1 alone: program 0 is passed over, program 1 runs, and the
         control routine waits for switch 63 (WAIT63, 164.4).  Without SSIP in storage
         F200 has nothing to go to, so the run stops at F200's start.

STAND-INS, in the running copies only:
  channels  TC1 32 -> 34 in TP LD1, the reader 36 -> 32, the console 39 -> 35.  The control
            routine finds its own tape channel, by the refill address 765432 left in
            the exchange, and is not changed.
  case 14   (docs/model_vs_manual.md) bit 18 set in the console's control words; the two
            tests of the reader's (242.4, 331.0) made NOPs; and at 437.4, where a READ is continued with the control word just
            copied from the exchange, a patch (541.0-543.0) clears its bits 19-23 first
            (bits 19-23 are the page's rule too: with EE and CS left on, TP LD1 would
            read again with a count of zero)
  case 16   the first record is read by a four-instruction starter with IBM's "SIMULATE
            IPL" control word (757.0), not by the IPL key: the model's IPL starts a
            chained record at the wrong word
  case 17   the control routine's message has count zero and ends by its END code; the
            running copy has the count 5
  operator  readies the output tape at MDYW and signals the end of the rewind; refills the
            reader, 32 words at a time, when TP LD1 waits for it (RDWT1)
IBM's CHANGES OF SEPTEMBER 7, 1961 (PDF p.10, by hand) are not made: on a write error
look for the last record by sequence number, not control word (210.4-214.4, 543.4-546.0),
and on an empty reader release it and take the program as read (334.0, 541.0-542.0).

INJECTIONS (observed): at the end of this file.
Passes on the functional emulator (../emu/with_emu.sh check_uc1a_tape.py)
and, 2026-12-26, on the Bluespec model.
"""
import os
import re
import sys
import tempfile

import diag_image as di
import check_ul1_tape as ul1
from check_ssip_run import DECKS, IDENTS, SW
import cards as hollerith
from strap_asm import assemble

NOP = 0x00001800
READY = 1 << 45
ROOM = 32                                           # the model's reader, words
PATCH = """
        SLC, (8)242.40
        NOP
        NOP
        SLC, (8)331.0
        NOP
        NOP
        SLC, (8)437.40
        B, (8)541.0
        NOP
        SLC, (8)541.0
        CM0000(BU,5), (8)443.23
        RD(SEOP), 16.0, (8)443.0
        B, (8)440.40
        END, (8)541.0
"""
STARTER = """
        SLC, (8)40.0
START   RD(SEOP), 17.0, CW
WAIT    CCW, 17.0, CWT
        BB, CWT+.24, WAIT
        BD, (8)100.0
        CNOP
CW      CW(CCR), CW, 1, CW                  ! 757.0's, "SIMULATE IPL"
CWT     DD(BU,64), 0
        END, START
"""


def overlay(words, source, sites):
    """Put the assembled half-words at `sites` over `words`."""
    half = dict(di.halves(assemble(source)))
    for site in sites:
        hw = int(site.split(".")[0], 8) * 2 + (site.endswith(".4"))
        sh = 0 if hw & 1 else 32
        words[hw // 2] = words.get(hw // 2, 0) & ~(0xFFFFFFFF << sh) | half[hw] << sh


def control_card(ident, exit_at):
    """1.4.2: L in column 1, a location xxxxxx.x in 12-19, the identity from 73."""
    text = "L" + " " * 10 + exit_at + " " * (72 - 19) + ident
    return card(text)


def card(text):
    bits = 0
    for ch in text.ljust(80):
        bits = bits << 12 | hollerith.column_bits(ch)
    return [bits >> 64 * (14 - i) & (1 << 64) - 1 for i in range(15)]


def cw(addr, count, flags=0):
    return addr << 46 | flags << 36 | count << 18


def programs():
    """[(identity, exit, deck words)]: the control word and what it loads."""
    prog = di.load("ssip")
    ssip = dict(prog.words)
    di.relocate(ssip)
    di.control_word_ready(ssip, prog)
    head = ssip[0o1300]
    count = head >> 18 & 0x3FFFF
    one = [head] + [ssip.get(a, 0) for a in range(0o1301, 0o1301 + count)]
    words, _start, stop = di.join(DECKS)
    first = assemble("        SLC, (8)10000.0\nSMFF1   BD, $+.32\n        Z, 3.0\n        Z, 0.0\n        END, SMFF1\n")
    for hw, v in di.halves(first):
        words[hw // 2] = words.get(hw // 2, 0) | v << (0 if hw & 1 else 32)
    words.update({a: di.ident(t) for a, t in IDENTS.items()})
    lo, hi = 0o10000, max(words)
    two = [cw(lo, hi - lo + 1, 2)] + [words.get(a, 0) for a in range(lo, hi + 1)]
    at = f"{stop // 2:06o}.{4 * (stop & 1)}"
    return [("SSIP", "001310.0", one), ("SMFF1C", at, two)], stop


def tape_loader():
    prog = di.load("uc1a")
    w = {a: prog.words.get(a, 0) for a in range(0o77, 0o763)}
    if di.relocate(w, 32, 34) == 0 or di.relocate(w, 36, 32) == 0 or di.relocate(w, 39, 35) == 0:
        raise SystemExit("FAIL an I/O instruction is missing")
    for name in ("CNSCW", "TY"):
        w[prog.symtab[name] // 64] |= READY
    w[prog.symtab["TY"] // 64] |= 5 << 18
    return prog, w


def main():
    fails = 0

    def expect(what, ok, detail=""):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}" + (f": {detail}" if detail else ""))

    progs, stop = programs()
    prog, w = tape_loader()
    sym = lambda n: prog.symtab[n] // 32
    record_head = {a: w[a] for a in range(0o577, 0o761)}
    overlay(w, PATCH, ["242.4", "243.0", "331.0", "331.4", "437.4", "440.0", "541.0", "541.4", "542.0",
                       "542.4", "543.0"])
    prog.words = w
    w[0], w[4] = 0, 0
    prog.end_pc = sym("START")
    stream = []
    for ident, at, words in progs:
        stream += control_card(ident, at) + words
    stream += card("E")
    refills = [(sym("RDWT1"), k, ROOM * k, len(stream[ROOM * k:ROOM * k + ROOM]), "empty")
               for k in range(1, (len(stream) + ROOM - 1) // ROOM)]
    print(f"the reader's hopper: {len(stream)} words, refilled {len(refills)} times")

    # ---- what the records must be, from the listing's control words --------------
    bd = (0o144 << 6 | 0o44) << 8                   # 374.4 prints 144.44 00, BD,RETRN-CW1+64.0
    want = []
    for k, (ident, at, words) in enumerate(progs):
        head = dict(record_head)
        head[0o760] = words[0] & ~(1 << 37) & ~0x3FFFF | 0o765432     # CMF, STID
        head[0o750] = k << 40                       # ID, bit 23
        text = bytes([0xFD] + [di.charsets.IQS[c] for c in f"{k:02d}.  " + ident.ljust(8)] + [0xFE, 0])
        head[0o755] = int.from_bytes(text[:8], "big")
        head[0o756] = int.from_bytes(text[8:], "big") << 0
        head[0o642] |= 0x1000 << 32                 # BNOP: no "M" in column 2, so B becomes NOP
        body = list(words[1:])
        a, half = int(at[:6], 8), int(at[7])
        i = a - (words[0] >> 46)
        body[i] = body[i] & (0xFFFFFFFF << (32 if half else 0)) | bd << (0 if half else 32)
        want += [head[x] for x in range(0o577, 0o761)] + body
    want += [w[x] for x in range(0o547, 0o572)][:prog.words[0o452] >> 18 & 0x3FFFF]

    with tempfile.TemporaryDirectory() as tmp:
        blank = os.path.join(tmp, "blank.tape")
        with open(blank, "wb") as fh:
            fh.write(bytes(8 * 32768))
        log = ul1.bench(prog, [], reader_deck=(os.path.join(tmp, "deck.hex"), stream, ROOM, refills),
                        pc_check=None, step_cap=20_000_000, stop_at_pc=sym("FNSHD"),
                        operator_signal=(sym("MDYW"), 34),
                        env={"STRETCH_TAPE": blank, "STRETCH_TAPE_TRACE": "1"})
        got = [re.sub(r"\s+", " ", m).strip() for m in di.messages(log)]
        expect("make: the messages", got == ["PROGRAM SEQUENCE NO. IDENTITY", "00. SSIP", "01. SMFF1C", "END"],
               repr(got))
        expect("make: TP LD1 reached its end, FNSHD", "STOPPED DELIBERATELY" in log)
        reel = [int(v, 16) for v in re.findall(r"^TAPE_WRITE \d+ ([0-9a-f]+)$", log, re.M)]
        diff = [k for k in range(len(want)) if k >= len(reel) or reel[k] != want[k]]
        expect("make: the reel is two records and the end record", not diff and len(reel) == len(want) + 1,
               f"{len(want) - len(diff)} of {len(want)} words, and a tape mark"
               + "".join(f"; {k}: {reel[k] if k < len(reel) else 0:016x} not {want[k]:016x}" for k in diff[:4]))
        path = os.path.join(tmp, "maint.tape")
        with open(path, "wb") as fh:
            for v in reel + [0] * 256:
                fh.write(v.to_bytes(8, "big"))
        starter = assemble(STARTER)
        for a in (0, 1, 2, 3):
            starter.words[a] = 0
        starter.words[4] = SW[36]
        # The end record waits for the rewind's channel signal at 114.0; the control
        # routine has another instruction there, passed once a record.
        log = ul1.bench(starter, [], pc_check=None, step_cap=20_000_000, stop_at_pc=0o10000 * 2,
                        stop_at_pc_hits=2, operator_signal=(0o114 * 2, 34, 0, 3), env={"STRETCH_TAPE": path})
        got = [re.sub(r"\s+", " ", m).strip() for m in di.messages(log)]
        expect("run: every program, and round again",
               got == ["00. SSIP", "01. SMFF1C", "F200", "F201", "F202", "00. SSIP", "01. SMFF1C"], repr(got))
        starter.words[4] = SW[36] | 1 << 62
        log = ul1.bench(starter, [("program_0_not_started", "0", 0)], pc_check=0o10000 * 2,
                        step_cap=20_000_000, stop_at_pc=0o10000 * 2, env={"STRETCH_TAPE": path})
        got = [re.sub(r"\s+", " ", m).strip() for m in di.messages(log)]
        expect("select: switch 1 passes over program 0", got == ["01. SMFF1C"], repr(got))
        log = ul1.bench(starter, [], ipl=True, pc_check=None, step_cap=2_000, stop_at_pc=0o100 * 2,
                        env={"STRETCH_TAPE": path})
        print("FINDING case 16 (not checked): INITIAL PROGRAM LOAD of the reel "
              + ("starts at 100, as the page says" if "STOPPED DELIBERATELY" in log else "does not start at 100"))
    if fails:
        print(f"{fails} TEST(S) FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# INJECTIONS into decks/uc1a.strap, OBSERVED on the emulator 2026-12-25 (failing lines).
# verify_uc1a_listing.py catches each as one row.
#   347.0's identity 765432 -> 765431       the reel (2 words); run and select: the
#       control routine does not find its channel
#   CMF's CM0000 -> CM1111 (multiple flag)  the reel only (2 words): the model has no
#       record gaps, so the flag changes nothing there
#   274.0's offset 43 -> 44 (Hollerith)     the messages of make, run and select; the reel
#   374.4's BD,RETRN one word further       the reel only (2 words)
#   621.4's BB,$MB($X3) -> BZB              select only
# NOT EXERCISED: BKSPC (a program behind the tape's position: the model's BACKSPACE
# BLOCK goes back one word, not one record), the error paths, pass counts, "M" in
# column 2, updating a tape.
