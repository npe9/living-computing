#!/usr/bin/env python3
"""check_ul1_tape.py -- IBM's KA UL1 (../decks/ul1.strap) loads a punched deck, writes
it as an IPL tape, and the tape is IPLed.

THE DECK it loads is one program made of IBM's SSIP and floating-point routines
F200-F202 (diag_image.py), assembled again by the project's STRAP II and punched
by its absolute punch: origin, flow and branch cards.  So UL1 also checks that
punch: it is a second IBM program, besides MCP's loader, that reads its cards.

  THE FIRST CARD here is an origin card with no data (OURS).  UL1 takes the lowest
  location from its counter AFTER each card (UPDMIC, 420.0), so the words of the
  first card are lost from the tape unless some card leaves the counter at the
  program's first word.  DERIVED from the listing and seen in the run (the FINDING
  line); whether IBM's punch put such a card out for the first SLC is not known.
  load    UL1 is in storage as its own IPL would leave it (the model's IPL reads
          only its tape channel; OURS) and starts at LDR.  Keys: 32 (do not clear
          storage), 37 (write the tape), channel 34 in 12-17, drive 1 in 21-23.
          Switch 32 is needed here: UL1's clearing loop stores into word 4 and
          reads the switches from it afterwards, and the model's word 4 is zero
          after a program store, where the machine's is the panel's keys.
          Checked: every word of storage the deck defines; the reel's words, which
          must be the control word and the branch UL1 computes and the program;
          that the program then runs (SSIP types "F200") to its last halt.
  ipl     a new machine, INITIAL PROGRAM LOAD from the reel just written.  The
          program must run again to the same halt.  Word 4 now holds the tape's
          first word, whose count SSIP reads as sense switches: 36 is on in it, so
          F200, F201 and F202 are typed.
          The control word asks for one word more than follows it on the tape (it
          is the WRITE's count, and its own word is gone), with the multiple
          flag on.  A machine would go on into the next block for it; the reel
          here has one zero word after the record.  How IBM's IPL ended is OPEN.
  refused a card of the deck spoiled (OURS): the check sum error, 103(8) in the
          lower boundary register, UL1 hanging at HGUP1 or HGUP2.

The reader is on channel 36 in UL1 ($RDR) and on 32 in the model; diag_image's
relocate() changes the two instructions.  SSIP's console, and bit 18 of its control
words, as in check_ssip_run.py.  THE OPERATOR (OURS) refills the reader after
every second card (at LDR2+2.0, the READ over), since the model's reader holds 32 words;
no channel signal, as the real hopper would not have run out (gen_tb.py, `refills`).

INJECTIONS (observed): at the end of this file.
Passes on the functional emulator (../emu/with_emu.sh check_ul1_tape.py)
and, 2026-12-26, on the Bluespec model.
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
import diag_image as di                             # noqa: E402
from gen_tb import generate                         # noqa: E402
from check_ssip_run import DECKS, IDENTS            # noqa: E402
from strap2 import compile_cards                    # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from strap2.punch import Card                       # noqa: E402

BSC_DIR = "/opt/homebrew/Cellar/bsc/2026.01"
BSV = os.path.join(HERE, "..", "bsv")
MODULE = "StretchUl1TapeTb"
CHANNEL, DRIVE = 34, 1
KEYS = 1 << 31 | 1 << 26 | CHANNEL << (63 - 17) | DRIVE << (63 - 23)


def program():
    """(words, start, last halt) of SSIP and F200-F202."""
    words, start, stop = di.join(DECKS)
    prog = di.load("ssip")
    ssip = dict(prog.words)
    di.relocate(ssip)
    di.control_word_ready(ssip, prog)
    words.update(ssip)
    words.update({a: di.ident(t) for a, t in IDENTS.items()})
    return words, start, stop


def punched(words, start, lead=True):
    """The deck's binary cards, 15 words each.  `lead`: an origin card with no data
    first (OURS; see the header)."""
    p2 = compile_cards(deck_cards(di.strap(words, start)))
    if p2.msg.items or p2.punch.unwritten:
        raise SystemExit(f"FAIL the punch: {p2.punch.unwritten or p2.msg.items[:3]}")
    if lead:
        p2.punch.cards.insert(0, Card("origin", origin=64 * min(words)))
    for k, c in enumerate(p2.punch.cards):
        c.seq = k + 1
    cards = []
    for cols in p2.punch.images():
        bits = 0
        for c in cols:
            bits = bits << 12 | c
        cards.append([bits >> 64 * (14 - i) & (1 << 64) - 1 for i in range(15)])
    return cards


def bench(prog, checks, **kw):
    """Generate, build, run; returns the log."""
    env = dict(os.environ, BLUESPECDIR=BSC_DIR + "/libexec/lib",
               PATH=BSC_DIR + "/bin:" + os.environ.get("PATH", ""))
    env = {k: v for k, v in env.items() if not k.startswith("STRETCH_TAPE")}
    env.update(kw.pop("env", {}))
    if not kw.get("ipl"):       # an image in a `case` takes bsc many minutes (gen_tb.py, FASTLOAD)
        kw.setdefault("fast_load", os.path.join(BSV, MODULE + ".hex"))
    with open(os.path.join(BSV, MODULE + ".bsv"), "w") as fh:
        fh.write(generate(MODULE, prog, checks, **kw))
    bd, sd = "build-hosttape", "simbuild-hosttape"
    try:
        for sub in (bd, sd):
            os.makedirs(os.path.join(BSV, sub), exist_ok=True)
        for args in (["-g", "mk" + MODULE, "-u", MODULE + ".bsv"],
                     ["-e", "mk" + MODULE, "-o", MODULE + "_sim", "host_tape.c"]):
            r = subprocess.run([BSC_DIR + "/bin/bsc", "-sim", "-D", "HOST_TAPE", "-simdir", sd,
                                "-bdir", bd, "-info-dir", bd] + args + ["+RTS", "-K512m", "-RTS"],
                               cwd=BSV, env=env, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(r.stdout + r.stderr + "FAIL build")
        r = subprocess.run(["./" + MODULE + "_sim"], cwd=BSV, env=env, capture_output=True, text=True)
        return r.stdout + r.stderr
    finally:
        for name in (MODULE + ".bsv", MODULE + ".hex", MODULE + "_sim", MODULE + "_sim.so"):
            p = os.path.join(BSV, name)
            if os.path.exists(p):
                os.remove(p)


def typed(log):
    return [m.strip() for m in di.messages(log)]


def load_run(tmp, cards, checks, ul1, pc, **kw):
    deck = [w for c in cards for w in c]
    read = ul1.symtab["LDR2"] // 32 + 4              # L(BU,12,8),CARD: the card is in
    refills = [(read, k, 15 * k, len(deck[15 * k:15 * k + 30]), False) for k in range(2, len(cards), 2)]
    with open(os.path.join(tmp, "blank.tape"), "wb") as fh:
        fh.write(bytes(8 * 32768))
    image = os.path.join(tmp, "ul1.hex")
    reel = os.path.join(tmp, "blank.tape")
    return bench(ul1, checks, reader_deck=(image, deck, 30, refills), pc_check=pc,
                 step_cap=20_000_000,
                 env={"STRETCH_TAPE": reel, f"STRETCH_TAPE_{DRIVE}": reel, "STRETCH_TAPE_TRACE": "1"}, **kw)


def main():
    fails = 0

    def expect(what, ok, detail=""):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}" + (f": {detail}" if detail else ""))

    words, start, stop = program()
    cards = punched(words, start)
    ul1 = di.load("ul1")
    n = di.relocate(ul1.words, 36, 32)
    expect("UL1 has two reader instructions", n == 2, str(n))
    ul1.words[4] = KEYS
    ul1.words[0] = 0
    ul1.end_pc = ul1.symtab["LDR"] // 32
    low, high = min(words), max(words)
    print(f"the deck: {len(cards)} cards, words {low:o}-{high:o}")
    with tempfile.TemporaryDirectory() as tmp:
        # What the program changes while it runs is not compared.
        prog = di.load("ssip")
        same = [a for a in sorted(words) if not low <= a <= max(prog.words)]
        log = load_run(tmp, cards, [(f"w{a:o}", str(a), words[a]) for a in same], ul1, stop)
        good = len(re.findall(r"^PASS w[0-7]+ ", log, re.M))
        expect("load: the words of F200-F202 and their constants", good == len(same), f"{good} of {len(same)}")
        expect("load: the program ran to its last halt", "PASS PC " in log or "PASS pc" in log)
        got = [m.strip() for m in di.messages(log)]
        expect("load: SSIP typed", got == ["F200"], repr(got))
        wr = re.findall(rf"^TAPE_WRITE_U{DRIVE} (\d+) ([0-9a-f]+)$", log, re.M)
        reel = [int(v, 16) for _a, v in wr]
        expect("tape: written in order from the load point", [int(a) for a, _ in wr] == list(range(len(wr))),
               f"{len(wr)} words")
        # CALCULATE CONTROL WORD, 551.0-560.0: to LIC-1, MIC-LIC+10 words, bit 26 on.
        cw = low - 1 << 46 | 1 << 37 | high + 1 - low + 10 << 18
        want = [cw, (start << 13 | 0x400) << 32] + [words.get(a) for a in range(low, high + 1)]
        bad = [k for k in range(len(want)) if k >= len(reel) or want[k] is not None and reel[k] != want[k]]
        expect("tape: the control word, the branch and the program", not bad,
               f"{len(want) - len(bad)} of {len(want)}; first {[hex(x) for x in reel[:2]]}")
        path = os.path.join(tmp, "diag.tape")
        with open(path, "wb") as fh:
            for w in reel + [0]:
                fh.write(w.to_bytes(8, "big"))
        log = bench(ul1, [], ipl=True, pc_check=stop, step_cap=20_000_000, env={"STRETCH_TAPE": path})
        expect("ipl: the tape ran to the program's last halt", "PASS PC " in log or "PASS pc" in log)
        got = [m.strip() for m in di.messages(log)]
        expect("ipl: SSIP typed", got == ["F200", "F201", "F202"], repr(got))
        log = load_run(tmp, punched(words, start, lead=False), [], ul1, stop)
        first = re.search(rf"^TAPE_WRITE_U{DRIVE} 0 ([0-9a-f]+)$", log, re.M)
        print("FINDING (not checked): without the leading origin card the tape's first program word is "
              + (f"{(int(first.group(1), 16) >> 46) + 1:o}, not {low:o}" if first else "missing"))
        spoiled = [list(c) for c in cards]
        spoiled[3][8] ^= 1
        log = load_run(tmp, spoiled, [("lower_boundary_103", "3", 0o103 << 14)], ul1, None,
                       stop_at_pc=(ul1.symtab["HGUP1"] // 32, ul1.symtab["HGUP2"] // 32))
        expect("refused: a spoiled card hangs with 103 in the lower boundary",
               "PASS lower_boundary_103" in log, "".join(re.findall(r"lower_boundary_103 = \S+ \S+", log)))
    if fails:
        print(f"{fails} TEST(S) FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# INJECTIONS into decks/ul1.strap, OBSERVED on the emulator 2026-12-25 (failing lines).
# verify_ul1_listing.py catches each as one row.
#   +I(BU,18),10,18 -> 1 (the tape's count)       tape only: its first word and the last
#       nine; the program still runs, since they are beyond its end
#   OR3's BZBZ,$R+.51 -> .50 (end-around carry)   every check from "load" on
#   CARD+1.52 -> 1.51 (an origin card's data)     every check from "load" on
#   V+I,$X6,1.0 -> .63 (the store address)        every check from "load" on
