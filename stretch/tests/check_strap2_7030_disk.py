#!/usr/bin/env python3
"""check_strap2_7030_disk.py -- the 7030 STRAP II with its files on the disk, and
its self-hosting (docs/strap2_7030_pass2.md, "The disk"; docs/strap2_7030.md,
the order of work, item 7).

THE SUITE'S RUN.  One made-up deck (WRAP), long enough that the unit file goes
through the three buffers more than once at three arcs a buffer: units that lie
across two buffers, DDs, DRs and PUNIDs (whose units hold addresses into
themselves), and symbols defined later, so that Pass 2a's changes to the units
must come back from the second intermediate file.  The input is read from the
disk and the cards are written there.  Against the host's cards, every column, and
the messages; and the arcs' index words (C22-6729 p.10).  It is a -D HOST_TAPE
build (bsv/host_tape.c's disk, docs/disk_subsystem.md 9c), as check_bss_mcp_go.py
has: by stretch/emu/with_emu.sh on the emulator.

SELF, on the emulator's binary only (some 0.6G instructions).
  1. The 7030 STRAP II, assembled by the HOST (strap/strap_asm.py), assembles
     its own joined source.  Its cards against those the host STRAP II punches.
  2. Those cards, read back as a loader reads them, against the words of the
     program that made them.
  3. The program loaded from its own cards assembles the decks of SAMPLE: the
     host's cards again, p.48's against IBM's printed code; then
  4. its own source again: the same cards as in 1.

MEASURED INJECTIONS, 2026-12-24, on the emulator (join7030.py's STRAP2_PASS1 and
STRAP2_PASS2 name a changed copy).  R: the run does not end (a halt with an
ERRC, or an endless loop); C: the cards differ or the card file is not whole.
  1 INTOUT: bit 25 not set                              R
  2 INTOUT: the refill not A's when C is full           R
  3 INTOUT: a full A or B not written                   R
  4 PASS1: the last buffer not written                  R
  5 INTOUT: the arc not stepped                         R
  6 INTIN: the changed buffer not written back          R
  7 INTIN: Pass 2a's last buffer not written back       R
  8 ININIT: Pass 2b reads the first file                C
  9 INTIN: no buffer read after the first three         R
 10 INSTP: after C not A                                R
 11 XINPUT: the dummy word read as a card's             R
 12 XINPUT: the last arc's bit not heeded               R
 13 CNXD: the 35th card's count wrong                   R
 14 CDEND: bit 25 not set                               C
 15 CDEND: the last arc not written                     C
 16 DSKIO: the arc not located                          R

MEASURED 2026-12-24, on the emulator (not yet run on the Bluespec model): the
suite's run 3.9M instructions.  SELF, 2026-12-25: 16,951 cards of source, 16,947
units, 421,619,554 instructions, 1,147 cards out (GO and LIM among them), each time.
"""
import os
import re
import subprocess
import sys
import tempfile
import time

import check_strap2_7030_join as T
import check_strap2_7030_p2_lib as L
from check_bss_mcp_go import BSC_DIR
from check_strap2_7030_p2_lib import check, deck_cards
from check_strap2_punch import decode_and_load
from gen_tb import generate

MODULE = "StretchStrap2x7030DiskTb"
SNAPS = 34200                   # as check_strap2_7030_join.py's driver has it
AT = dict(VLEA=34300, DICTA=40000, DICTL=40500, UNITA=40500, UNITL=45108, PUNCH=1, PUNCHL=1)
CELLS = [(c, j) for c, n in (("DONE", 1), ("ERRC", 1), ("CDST", 1), ("CDP", 1), ("P2UN", 1),
                             ("UNITC", 1), ("ERRFWA", 1), ("IBNB", 1), ("DKN", 1), ("ERRL", 60))
         for j in range(n)]


def wrap_deck(n=46):
    """n groups of ten statements."""
    out = ["         SLC,256.0"]
    for k in range(n):
        out += [f"A{k:<8d}LX,$1,A{(k + 7) % n}+1.0($2)",
                f"         L(BU,24),D{(k * 5 + 1) % n}.3,{k}",
                f"D{k:<8d}DD(BU,64),{k},{k * 1000 + 1},77,(8)7654321,{k + 3}",
                f"         (AQ)DD(BU),THE TEXT OF GROUP {k}Q",
                f"R{k:<8d}DR(BU,12),({k % 5 + 1},N{k})",
                f"         LV,$3,R{k}(1,1)",
                f"N{k:<8d}SYN,{k % 7 + 2}",
                f"         +(BU,N{(k + 3) % n}),D{k}+N{k}",
                f"         B,A{(k * 3) % n}",
                f"         DR(N),N{(k + 1) % n}"]
        if k % 9 == 4:
            out.append(f"         PUNID,JOB{k}")
    return T.pad(deck_cards("\n".join(out + ["         END,A0"]) + "\n"))


def build_and_run(img, cards):
    """A HOST_TAPE bench of gen_tb.py's: (memory, output, the disk after it)."""
    prog = type("Prog", (), {})()
    prog.words, prog.end_pc, prog.symtab = img.words, img.start, img.syms
    env = dict(os.environ, BLUESPECDIR=BSC_DIR + "/libexec/lib",
               PATH=BSC_DIR + "/bin:" + os.environ.get("PATH", ""))
    env.pop("STRETCH_TAPE", None)
    names = [MODULE + ".bsv", MODULE + "_sim", MODULE + "_sim.so"]
    with tempfile.TemporaryDirectory() as tmp:
        src = generate(MODULE, prog, [], step_cap=200_000_000,   # clocks on the model
                       fast_load=os.path.join(tmp, MODULE + ".hex"),
                       mem_dump=(SNAPS, len(CELLS)))
        with open(os.path.join(L.BSV, MODULE + ".bsv"), "w") as fh:
            fh.write(src)
        env["STRETCH_DISK"] = os.path.join(tmp, "in.disk")
        env["STRETCH_DISK_SAVE"] = os.path.join(tmp, "out.disk")
        with open(env["STRETCH_DISK"], "wb") as fh:
            fh.write(T.input_disk(cards))
        bd, sd = "build-hosttape", "simbuild-hosttape"
        for d in (bd, sd):
            os.makedirs(os.path.join(L.BSV, d), exist_ok=True)
        try:
            for args in (["-g", "mk" + MODULE, "-u", MODULE + ".bsv"],
                         ["-e", "mk" + MODULE, "-o", MODULE + "_sim", "host_tape.c"]):
                r = subprocess.run([BSC_DIR + "/bin/bsc", "-sim", "-D", "HOST_TAPE", "-simdir", sd,
                                    "-bdir", bd, "-info-dir", bd] + args +
                                   ["+RTS", "-K512m", "-RTS"], cwd=L.BSV, env=env,
                                   capture_output=True, text=True)
                if r.returncode:
                    return {}, r.stdout + r.stderr, None
            r = subprocess.run(["./" + MODULE + "_sim"], cwd=L.BSV, env=env, capture_output=True,
                               text=True)
        finally:
            for n in names:                 # by exact name, never a glob
                if os.path.exists(os.path.join(L.BSV, n)):
                    os.remove(os.path.join(L.BSV, n))
        disk = None
        if os.path.exists(env["STRETCH_DISK_SAVE"]):
            with open(env["STRETCH_DISK_SAVE"], "rb") as fh:
                disk = T.disk_reader(fh.read())
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", r.stdout)}
    for k, (c, j) in enumerate(CELLS):
        if SNAPS + k in mem:
            mem[img.word(c) + j] = mem[SNAPS + k]
    return mem, r.stdout + r.stderr, disk


def main():
    cards = wrap_deck()
    img = T.comrec(T.Image(T.disk_text(3, AT, CELLS)))
    mem, out, disk = build_and_run(img, cards)
    if not mem or disk is None or "step cap" in out:
        check("the run", out[-600:], "ok")
        return
    w = lambda n: mem.get(img.word(n), 0) >> 40                        # noqa: E731
    if w("DONE") != 1:
        check("the run ends (DONE; the cells are copied at the end only)", hex(w("DONE")), "0x1")
        return
    check("the unit file goes round the three buffers", w("IBNB") > 3, True)
    try:
        bad = T.differences(img, mem, cards, disk)
        n = len(T.cards_on_disk(disk))
    except (AssertionError, IndexError) as x:
        bad, n = [("the card file", str(x))], 0
    check(f"{len(cards)} cards in, {w('UNITC')} units in {w('IBNB')} buffers of three arcs, {n} "
          "binary cards out: every column, and the messages, the host's", bad, [])
    if n:
        check("the card file fills more than one arc", n > 34, True)
    # the unit files: a unit after a unit, from the first arc toward arc zero
    heads = [disk(T.FILE1 - 3 * k)[0] for k in range(w("IBNB"))]
    check("p.11 Fig. 2: the first intermediate file goes toward arc zero: its first buffer "
          "opens with a control word", heads[0] >> 46, AT["UNITA"] + 1)
    m = re.search(r"cycles = (\d+)|(\d+) instructions", out)
    print(f"INFO {m.group(0) if m else '?'}, {w('DKN')} disk operations")


# ---- self-hosting ----------------------------------------------------------------
SAMPLE = ["mcpref_example2", "problem_2_12", "mcp_bootstrap_p268", "smac7030_shell", "bss_7030"]


def words_of_cards(cards):
    bits, start, bad = decode_and_load(cards)
    w = {}
    for a, b in bits.items():
        w[a >> 6] = w.get(a >> 6, 0) | b << (63 - (a & 63))
    return w, start // 32, bad          # the emulator's start is a half-word address


def assemble(img, name, cards):
    t = time.time()
    mem, n, line, disk = T.on_disk(img, cards, cap=40_000_000_000, timeout=1800)
    if mem.get(img.word("DONE"), 0) >> 40 != 1:
        check(f"{name}: the run", (hex(mem.get(img.word("ERRC"), 0) >> 40), line), "ok")
        return None, mem, disk
    print(f"INFO {name}: {len(cards)} cards, {mem[img.word('UNITC')] >> 40} units, {n} "
          f"instructions, {time.time() - t:.0f} s", flush=True)
    return T.cards_on_disk(disk), mem, disk


def self_hosting():
    text = T.disk_text(6, T.DISK)
    source = T.pad(deck_cards(text))
    first = T.comrec(T.Image(text))
    made, _mem, _d = assemble(first, "its own source", source)
    if made is None:
        return
    p2, want = T.host(source)
    exp = p2.punch.deck_images()
    check(f"1. {len(source)} cards of its own source: {len(made)} binary cards, every column the "
          f"host STRAP II's (messages {want})", (len(made), made == exp), (len(exp), True))
    words, start, bad = words_of_cards(made)
    clean = T.Image(text)
    check("2. the cards' check sums and sequence, and the branch card's address",
          (bad, start), ([], clean.start))
    check(f"2. the {len(words)} words on its cards are the program's own that made them",
          [a for a in set(words) | set(clean.words)
           if words.get(a, 0) != clean.words.get(a, 0)][:5], [])
    second = T.Image.__new__(T.Image)
    second.words, second.start, second.syms = words, start, first.syms
    T.comrec(second)
    for name in SAMPLE:
        with open(os.path.join(L.DECKS, name + ".strap")) as fh:
            cards = T.pad(deck_cards(fh.read()))
        got, mem, disk = assemble(second, name, cards)
        if got is None:
            continue
        check(f"3. loaded from its own cards it assembles {name}: {len(got)} cards, the host's",
              T.differences(second, mem, cards, disk), [])
        if name == SAMPLE[0]:
            T.printed(second, mem, got)
    again, _mem, _d = assemble(second, "its own source again", source)
    check("4. loaded from its own cards it assembles its own source: the same cards",
          again == made, True)


if __name__ == "__main__":
    self_hosting() if sys.argv[1:] == ["SELF"] else main()
    L.finish()
