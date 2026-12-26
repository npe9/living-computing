#!/usr/bin/env python3
"""check_fp_srt_random.py -- IBM's random square root test, jb_af1c PDF
pp.281-282 (../decks/fp_srt_random.strap): the FP box's SRT against a root the
program takes itself with VFL subtraction, on pseudo-random radicands.

Usage: check_fp_srt_random.py [PASSES | ALL]       (default 40; ALL is 64,000)

The deck is the listing with one word changed, TRS1's count, so that a
Bluesim run is short.  Checked: it leaves by SSW, not SERS, and the last
radicand and the SRT root are what this file computes from Reference Manual
printed p.95 with Python integers, a third root that owes nothing to either.
(The programmed root is compared with SRT's, all 60 bits, by the program.)

WHAT 40 PASSES DO NOT REACH.  At pass 5945 the radicand's exponent is MINUS
ZERO, and there the model fails: IBM's program wants the root's exponent to be
minus zero too, and the model gives plus zero (docs/model_vs_manual.md 13).  So
ALL fails today and more than 5944 cannot be registered until that is fixed.
With the one-line fix in a copy of the emulator all 64,000 agree (32,311,014
instructions, observed 2026-12-24).

INJECTIONS into a copy of the emulator, 40 passes, observed 2026-12-24; each
ends at SERS and fails SEN, RADICAND, SRT and PC:
  the exponent is not halved                    pass 1
  an odd exponent does not shift the fraction   pass 2
  the root's last bit is lost                   pass 4
  the radicand's 49th bit is lost               pass 7
Run on the functional emulator only as of 2026-12-24.
"""
import math
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
from strap_asm import assemble                       # noqa: E402

DECK = os.path.join(HERE, "..", "decks", "fp_srt_random.strap")
BSV = os.path.join(HERE, "..", "bsv")
MODULE = "StretchFpSrtRandomTb"
COUNT = "TRS1    XW, .1, 64000"
M48, M60 = (1 << 48) - 1, (1 << 60) - 1


def next_radicand(w):
    """L(BU,60),RRND / *(BU,48),RRND / ST(BU,60),RRND,50.  Printed p.68: a
    product stands at offset 20, and of an operand longer than 48 bits only
    the 48 low-order ones are used."""
    p = (w >> 4 & M48) * (w >> 16)
    return (p >> 50 - 20 & M60) << 4 | w & 15


def root(w):
    """SRT(U), p.95.  An exponent of minus zero stays so: IBM's program."""
    ef, em, es = w >> 63, w >> 53 & 1023, w >> 52 & 1
    f = (w >> 4 & M48) << 48
    if em & 1:
        f >>= 1
    if not ef:
        e = -em if es else em
        e = (e + (e & 1)) // 2
        if em:
            es = int(e < 0)
        em = abs(e)
    return ef << 63 | em << 53 | es << 52 | math.isqrt(f) << 4


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "40"
    passes = 64000 if arg == "ALL" else int(arg)
    with open(DECK) as fh:
        text = fh.read()
    assert text.count(COUNT) == 1
    text = text.replace(COUNT, f"TRS1    XW, .1, {passes}")
    sym = {k: v // 64 for k, v in assemble(text).symtab.items()}
    w = 0o1617437607747577141610
    for _ in range(passes):
        w = next_radicand(w)
    want = root(w)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "fp_srt_random.strap")
        with open(path, "w") as fh:
            fh.write(text)
        r = subprocess.run(
            [os.path.join(HERE, "run_program.sh"), path, MODULE,
             f"PC={sym['PASS'] * 2}", f"SEN:{sym['SEN']}=0x0",
             f"RADICAND:{sym['RRND']}=0x{w:x}", f"SRT:{sym['RRND'] + 1}=0x{want:x}",
             f"STEPS={passes * 60000 + 100000}"],
            capture_output=True, text=True, cwd=HERE)
    for name in (MODULE + ".bsv", MODULE + "_sim", MODULE + "_sim.so"):
        if os.path.exists(os.path.join(BSV, name)):
            os.remove(os.path.join(BSV, name))
    # By name, not by count: the model's bench adds two ECC lines of its own.
    good = all(re.search(rf"^PASS {re.escape(n)} ", r.stdout, re.M) for n in ("PC", "SEN", "RADICAND", "SRT"))
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("PASS ", "FAIL "))))
    if r.returncode or not good or re.search(r"^FAIL ", r.stdout, re.M):
        print((r.stdout + r.stderr)[-600:])
        print(f"FAILED: {passes} passes")
        sys.exit(1)
    print(f"ALL TESTS PASSED ({passes} random square roots)")


if __name__ == "__main__":
    main()
