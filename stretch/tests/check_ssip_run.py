#!/usr/bin/env python3
"""check_ssip_run.py [--long] -- IBM's floating-point routines F200, F201 and
F202A-F (JB AF1C) run under IBM's own supervisor, SSIP (JA UA1), in place of the
stand-ins each deck carries, and SSIP's typewriter messages compared with the
formats its write-up prints (docs/ja_ua1_ssip.pdf PDF pp.3-5, printed pp.3-6).

HOW IT IS PUT TOGETHER: diag_image.py's header, with the two changes it makes to
the RUNNING copy of SSIP (the console's channel; bit 18 of four control words).

THE IDENT WORDS.  F200's, F201's and F202's are on jb_af1c PDF p.175, most of
which is black in the scan.  Read at 400 dpi: F209-F212's rows are
"%IQSZ@DD%BU,64,8@,F210    Z"; of the first four rows only "...U,64,8@,F2..." shows.  So the
form is read and the numbers 200-202 are DERIVED from the row order and names.

EXPECTED STRINGS are built from the write-up's rules (section identity, a blank,
the stored instruction counter as six octal digits, a point, 0 or 4), with
addresses read in the block's listing; none is copied from a run except where a
line below says OBSERVED.

  quiet    no sense switch: the first identity is typed, nothing else.  SSIP is
           assembled with switch 36 on (DSIP14, "SW.4 SET ON") and reads the real
           switches only at the first SSW.
  ident    sense switch 36: the identity of every section
  error    constant FPK0 is given one wrong bit (OURS: a planted fault, bit 48):
           "F200 010021.0", one line an error, and the tests go on
  suppress the same with switch 32: no error line
  monitor  the branch at 2543.0 made a NOP (PDF p.2): a routine that branches
           back to the wrong place is reported "IN SEQ AT", "OUT OF SEQ AT".
           Here a sound run: no line (the write-up: out-of-sequence only)
  wander   the same with F201's SECOND instruction made a branch to F200 (OURS);
           a branch in its first would be followed, not reported ("7. THE SECOND
           ADDRESS IS USED IN A BRANCH TO A BRANCH", PDF p.45)
  interrupt  switch 38 (start each test enabled) and F201's first instruction made
           a branch to location 0 (OURS): "1200  005317.4 IJ" in the write-up,
           the section, the address after the interrupting instruction and the
           indicator's name.  That instruction was F201's BD, so F201 then runs
           enabled and its exponent-flag tests interrupt as well.  Their name is
           typed "XPF": SSIP stores three characters of it (LV,DINT2.32 at
           2474.40 takes 24 bits) though its table has XPFP.
  hundred  (--long, 0.6 M instructions) switches 32 and 34: the error COUNT.
           OBSERVED 0101 for one error a pass, 0202, 0404: SSIP runs a failing
           test 101 times, not the write-up's 100, by its own code (SIP32 sets
           the pass count to 0 in the first pass, after its error has been met;
           SIP25 stops at 100).
  stop     switch 33, "stop on error".  A FINDING, reported and not checked:
           docs/model_vs_manual.md case 15.
  unready  "ident" again without bit 18 in the control words: the model types the
           first message only.  A FINDING, case 14; reported, not checked.

INJECTIONS (observed): at the end of this file.
Passes on the functional emulator (../emu/with_emu.sh check_ssip_run.py)
and, 2026-12-26, on the Bluespec model.
"""
import os
import subprocess
import sys
import tempfile

import diag_image as di

HERE = os.path.dirname(os.path.abspath(__file__))
DECKS = ["fp_load_f200", "fp_add_f201a_b", "fp_add_f201c_e", "fp_compare_f202a_f"]
IDENTS = {0o21747: "F200", 0o21750: "F201", 0o21751: "F202"}
FPK0 = 0o22005
MONITOR = 0o2543
NOP = 0x00001800
B = 0x00000800                      # the unconditional branch, address zero
GAP = 0o10326                       # F201's first half-word is 10326.40
FL1 = 0o10001 * 2 + 1               # F200's first, 10001.40
SW = {n: 1 << (63 - n) for n in range(32, 40)}


def run(name, keys=0, plant=None, ready=True, cap=200_000, stopat=None):
    words, start, stop = di.join(DECKS)
    prog = di.load("ssip")
    ssip = dict(prog.words)
    n = di.relocate(ssip)
    if n != 16:
        raise SystemExit(f"FAIL {name}: {n} console instructions in SSIP, not 16")
    if ready:
        di.control_word_ready(ssip, prog)
    words.update(ssip)
    words.update({a: di.ident(t) for a, t in IDENTS.items()})
    words[0], words[4] = 0, keys
    for a, v in (plant or {}).items():
        words[a] = v(words[a]) if callable(v) else v
    with tempfile.TemporaryDirectory() as d:
        deck = os.path.join(d, "ssip_run.strap")
        with open(deck, "w") as fh:
            fh.write(di.strap(words, start))
        r = subprocess.run(["./run_program.sh", deck, "StretchSsipRunTb", f"PC={stop}", "FASTLOAD=" + deck + ".hex",
                            f"STEPS={cap * 40}"]
                           + ([f"STOPAT={stopat[0]},{stopat[1]}"] if stopat else []), cwd=HERE, capture_output=True, text=True)
    log = r.stdout + r.stderr
    return di.messages(log), "PASS PC (half-word" in log and "FAIL" not in log, log


def text(msgs):
    return [m.strip() for m in msgs]


def main(argv):
    fails = 0

    def expect(what, got, want):
        nonlocal fails
        ok = got == want
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}: {got!r}" + ("" if ok else f", expected {want!r}"))

    def case(name, want, **kw):
        msgs, halted, log = run(name, **kw)
        expect(name + " messages", text(msgs), want)
        expect(name + " halts at the last PASS", halted, True)
        if not halted:
            print(log[-600:])
        return msgs

    bad = {FPK0: lambda v: v | 0x8000}
    errors = ["F200 010021.0", "F200 010222.0", "F200 010224.0",
              "F201 011054.0", "F201 011055.0", "F201 011064.4", "F201 011067.4"]
    case("quiet", ["F200"])
    case("ident", ["F200", "F201", "F202"], keys=SW[36])
    case("error", ["F200"] + errors, plant=bad)
    case("suppress", ["F200"], plant=bad, keys=SW[32])
    case("monitor", ["F200"], plant={MONITOR: lambda v: v & 0xFFFFFFFF | NOP << 32})
    msgs, halted, _ = run("interrupt", keys=SW[38], plant={GAP: lambda v: v >> 32 << 32 | B})
    got = text(msgs)
    expect("interrupt first messages", got[:2], ["F200", "F200 010327.0   AD"])
    expect("interrupt later names", sorted({(m[:4], m[13:].strip()) for m in got[2:]}), [("F201", "XPF")])
    expect("interrupt halts at the last PASS", halted, True)
    msgs, _, _ = run("monitor, out of sequence", stopat=(FL1, 3), plant={
        MONITOR: lambda v: v & 0xFFFFFFFF | NOP << 32,
        GAP + 1: (FL1 << 13 | B) << 32 | NOP})
    expect("out-of-sequence messages", text(msgs)[1:5],
           ["IN SEQ AT", "F200 010326.4", "OUT OF SEQ AT", "010001.4"])
    if "--long" in argv:
        case("hundred", ["F200", "F200 010021.0 0101", "F200 010224.0 0202", "F201 011067.4 0404"],
             plant=bad, keys=SW[32] | SW[34], cap=2_000_000)
    msgs, halted, _ = run("stop", plant=bad, keys=SW[33])
    print(f"FINDING case 15 (not checked): switch 33, stop on error: "
          f"{len(msgs) - 1} errors typed, {'ran on to the end' if halted else 'stopped'}")
    msgs, halted, _ = run("unready", keys=SW[36], ready=False)
    print(f"FINDING case 14 (not checked): without bit 18 in the control words "
          f"{len(msgs)} of 3 messages typed: {text(msgs)!r}")
    if fails:
        print(f"{fails} TEST(S) FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# INJECTIONS into decks/ssip.strap, OBSERVED on the emulator 2026-12-25 with --long
# (failing "messages" lines; "halts" never failed).  verify_ssip_listing.py
# catches each as one row.
#   DPET1+.32's digit zone 1100 -> 1000     error, wander, hundred ("F200 k100m1.0")
#   DSIP14 -2.0 -> 2.0 (switch 36 starts off)  every run that types: the first identity
#   DSIP7 20000 -> 10000 (decodes switch 36's neighbour)   interrupt, twice
#   DSIP32 -144 -> -143                     hundred (0100, 0200, 0400)
#   V+,$X12,DSIP30 -> NOP (BD becomes BE on return)  NOT CAUGHT here: every
#       routine starts with its own BD.  Only the listing check sees it.
