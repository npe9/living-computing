#!/usr/bin/env python3
"""check_tape_reels.py -- each tape unit's own reel and position
(decks/host_tape/io_tape_reels.strap), on a host-tape build.

THE OWNER DECISION.  2026-12-04: per-unit reels, so MCP's OUTPT tape and
CHITRAN's tape 4156 are two reels (docs/reading_notes/fortran_bss_plan.md,
R3d item 4 step 2).  bsv/host_tape.c mounts unit u's own reel from
$STRETCH_TAPE_<u>; a unit without one uses the common reel, $STRETCH_TAPE,
and units on the common reel share its position (StretchIO "THE REELS").

THE SOURCE.  Reference Manual printed p.120 (PDF 123, read in the ink),
LOCATE: "Once a device is so selected, all operations giving this channel
address refer to the same device until a LOCATE is given to select another
device on that control unit."  Printed p.133: up to eight tape units on one
tape control.

ONE BUILD (-D HOST_TAPE, bsv/build-tapereels), TWO RUNS:
  own     $STRETCH_TAPE (common), $STRETCH_TAPE_1 and $STRETCH_TAPE_2: the
          deck header's values.  And the reels as written
          (STRETCH_TAPE_TRACE): D1 on unit 2's reel at word 1 and nothing
          else there, nothing on unit 1's, D2 on the common reel at word 2.
  common  $STRETCH_TAPE only, as every bench before this deck: one reel,
          one position.  The expected values are a one-reel walk of the
          deck (below), i.e. the model as it was.
Expected values were derived before the first run.

INJECTIONS (OBSERVED 2026-12-04; each a bsv/ edit reverted by its exact
inverse edit; control run: all 32 pass):
  datanounit  StretchIO `tape = reels[0]` (the data ignores the unit, the
              positions still per reel): 11 FAIL -- own.R1-R6, R8, R9, R11,
              R13, own.writes (D1 and D2 both on the common reel).  The
              common run passes.
  posshared   StretchIO `tapePosReg = reelPos[0]` (one position for every
              reel): 10 FAIL -- own.R3, R4, R5, R7, R8, R9, R10, R11, R14,
              own.writes (D1 at unit 2's word 3).
  creadreel0  host_tape.c host_tape_read_word reads reel 0 whatever the reel:
              9 FAIL -- own.R1-R9.
  cwritereel0 host_tape.c host_tape_write_word writes reel 0: 4 FAIL --
              own.R7, R11, R13, own.writes.
  nocommon    host_tape.c host_tape_unit_reel gives every unit its own reel
              (no common reel; an unset one is absent): 21 FAIL -- own.R10-R14,
              own.writes and every common.R and common.writes (all read 0:
              no media).  PC passes in every case.
"""
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(HERE)
BSV = os.path.join(STRETCH, "bsv")
# Not in decks/*.strap: it runs only on a host-tape build, and the STRAP II
# corpus checks (check_strap2_punch.py, check_strap2_vletable.py) pin the
# count of decks/*.strap.
DECK = os.path.join(STRETCH, "decks", "host_tape", "io_tape_reels.strap")
BSC_DIR = "/opt/homebrew/Cellar/bsc/2026.01"
MODULE = "StretchTapeReelsTb"
sys.path[:0] = [os.path.join(STRETCH, "strap"), HERE]
from strap_asm import assemble   # noqa: E402

COMMON = [0xC00 + i for i in range(8)]
UNIT1 = [0xA10 + i for i in range(8)]
UNIT2 = [0xB20 + i for i in range(8)]
D1, D2 = 3333, 4444
LABELS = ["R%d" % i for i in range(1, 15)]

# The deck, as (unit, op, arg): RD n words into the next R's, W one word,
# REWIND.  walk() runs it over a reel map to give the expected values.
DECK_OPS = [(1, "RD", 2), (2, "RD", 1), (2, "W", D1), (1, "RD", 1),
            (1, "REW", 0), (2, "RD", 1), (2, "REW", 0), (2, "RD", 2),
            (1, "RD", 2), (0, "RD", 1), (3, "RD", 1), (3, "W", D2),
            (0, "REW", 0), (0, "RD", 3)]


def walk(reel_of):
    """reel_of: unit -> reel name (else the common reel).  Returns the R
    values read and each reel's writes, [(word, value)], in order."""
    imgs = {"common": list(COMMON), "u1": list(UNIT1), "u2": list(UNIT2)}
    pos = {k: 0 for k in imgs}
    got, writes = [], {}
    for unit, op, arg in DECK_OPS:
        r = reel_of.get(unit, "common")
        if op == "RD":
            for _ in range(arg):
                got.append(imgs[r][pos[r]])
                pos[r] += 1
        elif op == "W":
            imgs[r][pos[r]] = arg
            writes.setdefault(r, []).append((pos[r], arg))
            pos[r] += 1
        else:
            pos[r] = 0
    return got, writes


def write_reel(path, words):
    with open(path, "wb") as fh:
        for w in words:
            fh.write(w.to_bytes(8, "big"))


def main():
    prog = assemble(open(DECK).read())
    sym = {k: v >> 6 for k, v in prog.symtab.items()}
    want_own, wr_own = walk({1: "u1", 2: "u2"})
    want_common, wr_common = walk({})
    checks = ["%s:%d=%d" % (lab, sym[lab], v) for lab, v in zip(LABELS, want_own)]
    checks.append("PC=%d" % (sym["PASS"] * 2))
    env = dict(os.environ, BLUESPECDIR=BSC_DIR + "/libexec/lib",
               PATH=BSC_DIR + "/bin:" + os.environ.get("PATH", ""),
               PYTHONPATH=os.path.join(STRETCH, "strap") + ":" + HERE)
    for k in list(env):
        if k.startswith("STRETCH_TAPE"):
            del env[k]
    src = subprocess.run([sys.executable, os.path.join(HERE, "gen_tb.py"), DECK, MODULE]
                         + checks, env=env, capture_output=True, text=True, check=True).stdout
    with open(os.path.join(BSV, MODULE + ".bsv"), "w") as fh:
        fh.write(src)
    bd, sd = "build-tapereels", "simbuild-tapereels"
    fails = []
    try:
        for sub in (bd, sd):
            os.makedirs(os.path.join(BSV, sub), exist_ok=True)
        for args in (["-g", "mk" + MODULE, "-u", MODULE + ".bsv"],
                     ["-e", "mk" + MODULE, "-o", MODULE + "_sim", "host_tape.c"]):
            r = subprocess.run([BSC_DIR + "/bin/bsc", "-sim", "-D", "HOST_TAPE",
                                "-simdir", sd, "-bdir", bd, "-info-dir", bd] + args
                               + ["+RTS", "-K512m", "-RTS"],
                               cwd=BSV, env=env, capture_output=True, text=True)
            if r.returncode:
                print(r.stdout + r.stderr)
                print("FAIL build")
                return 1
        with tempfile.TemporaryDirectory() as tmp:
            paths = {}
            for name, words in (("common", COMMON), ("u1", UNIT1), ("u2", UNIT2)):
                paths[name] = os.path.join(tmp, name + ".tape")
            for case, want, wr, extra in (
                    ("own", want_own, wr_own, {"STRETCH_TAPE_1": "u1", "STRETCH_TAPE_2": "u2"}),
                    ("common", want_common, wr_common, {})):
                # fresh images for each run (writes stay in memory, but be sure)
                for name, words in (("common", COMMON), ("u1", UNIT1), ("u2", UNIT2)):
                    write_reel(paths[name], words)
                renv = dict(env, STRETCH_TAPE=paths["common"], STRETCH_TAPE_TRACE="1")
                for var, name in extra.items():
                    renv[var] = paths[name]
                r = subprocess.run(["./" + MODULE + "_sim"], cwd=BSV, env=renv,
                                   capture_output=True, text=True)
                out = r.stdout + r.stderr
                for line in out.splitlines():
                    if line.startswith("HALTREPORT"):
                        print(line)
                for lab, w in zip(LABELS, want):
                    m = re.search(r"^(?:PASS|FAIL) %s = (\d+) " % lab, out, re.M)
                    got = int(m.group(1)) if m else None
                    ok = got == w
                    print("%s %s.%s = %s (want %#x)" % ("PASS" if ok else "FAIL", case, lab,
                          "None" if got is None else "%#x" % got, w))
                    if not ok:
                        fails.append(case + "." + lab)
                m = re.search(r"^(PASS|FAIL) (?:PC|pc)\b.*$", out, re.M)
                pc_ok = bool(m) and m.group(1) == "PASS"
                print("%s %s.PC (%s)" % ("PASS" if pc_ok else "FAIL", case,
                                         m.group(0) if m else "no PC line"))
                if not pc_ok:
                    fails.append(case + ".PC")
                # The reels as written, from host_tape.c's trace.
                tw = re.findall(r"^TAPE_WRITE (\d+) ([0-9a-f]+)$", out, re.M)
                tw_u = re.findall(r"^TAPE_WRITE_U(\d) (\d+) ([0-9a-f]+)$", out, re.M)
                want_tw = wr.get("common", [])
                want_tw_u = [(int(n[1]), a, v) for n in ("u1", "u2") for a, v in wr.get(n, [])]
                got_tw = [(int(a), int(v, 16)) for a, v in tw]
                got_tw_u = [(int(u), int(a), int(v, 16)) for u, a, v in tw_u]
                ok = got_tw == want_tw and got_tw_u == want_tw_u
                print("%s %s.writes common=%s own=%s" % ("PASS" if ok else "FAIL", case,
                                                         got_tw, got_tw_u))
                if not ok:
                    fails.append(case + ".writes")
    finally:
        for name in (MODULE + ".bsv", MODULE + "_sim", MODULE + "_sim.so"):
            p = os.path.join(BSV, name)
            if os.path.exists(p):
                os.remove(p)
    if fails:
        print("FAIL: %d: %s" % (len(fails), " ".join(fails)))
        return 1
    print("PASS: per-unit reels (%d checks in two runs)" % (2 * (len(LABELS) + 2)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
