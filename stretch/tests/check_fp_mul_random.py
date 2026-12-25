#!/usr/bin/env python3
"""check_fp_mul_random.py -- IBM's random multiply test, jb_af1c routine F304,
PDF pp.261-263 (../decks/fp_mul_random.strap): D*(U) against the same product
made by shifting and adding with VFL, on pseudo-random fractions.

Usage: check_fp_mul_random.py [PASSES | ALL]       (default 40; ALL is 64,000)

The deck is the listing with one word changed, DMYP3's count, so that a
Bluesim run is short.  Checked: it leaves by SSW, not SERS, and the last two
operands and both halves of the last product are what Python's integers give,
a third product that owes nothing to either.

ALL agrees on the functional emulator (14,975,337 instructions, observed
2026-12-24).  Not yet run on the Bluespec model.

INJECTIONS into a copy of the emulator, 40 passes, observed 2026-12-24; each
ends at SERS and fails SEN, PC and the operands and products after it:
  the multiplier's top bit ignored     pass 1
  the product's last bit lost          pass 3
  a wrong bit 48 when bits 47, 48 are  pass 3
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
from strap_asm import assemble                       # noqa: E402

DECK = os.path.join(HERE, "..", "decks", "fp_mul_random.strap")
BSV = os.path.join(HERE, "..", "bsv")
MODULE = "StretchFpMulRandomTb"
COUNT = "DMYP3   XW, 0, 64000"
M48 = (1 << 48) - 1


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "40"
    passes = 64000 if arg == "ALL" else int(arg)
    with open(DECK) as fh:
        text = fh.read()
    assert text.count(COUNT) == 1
    text = text.replace(COUNT, f"DMYP3   XW, 0, {passes}")
    bits = assemble(text).symtab
    sym = {k: v // 64 for k, v in bits.items()}
    b = 0o0000137257433562103540 & M48
    for _ in range(passes):
        # A VFL product stands at offset 20 (Reference Manual printed p.68).
        a, b = b, b * b >> 50 - 20 & M48
    want = {"MULTIPLIER": ("RI", 0, a), "MULTIPLICAND": ("RI", 1, b),
            "HIGH": ("PR1", 0, a * b >> 48), "LOW": ("PR2", 0, a * b & M48)}
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "fp_mul_random.strap")
        with open(path, "w") as fh:
            fh.write(text)
        # The words' exponents and sign bytes are never set by the program, so
        # only the 48 fraction bits are compared, here and not by the bench.
        r = subprocess.run(
            [os.path.join(HERE, "run_program.sh"), path, MODULE,
             f"PC={bits['PASS'] // 32}", f"SEN:{sym['SEN']}=0x0",
             *(f"{k}:{sym[s] + i}=0x0" for k, (s, i, _) in want.items()),
             f"STEPS={passes * 30000 + 100000}"],
            capture_output=True, text=True, cwd=HERE)
    for name in (MODULE + ".bsv", MODULE + "_sim", MODULE + "_sim.so"):
        if os.path.exists(os.path.join(BSV, name)):
            os.remove(os.path.join(BSV, name))
    bad = [k for k in ("PC", "SEN") if not re.search(rf"^PASS {k}\b", r.stdout, re.M)]
    for k, (_, _, v) in want.items():
        m = re.search(rf"^(?:PASS|FAIL) {k} = .*?\(0x([0-9a-f]+)\)", r.stdout, re.M)
        got = int(m[1], 16) >> 4 & M48 if m else None
        if got != v:
            bad.append(k)
        print(f"{'PASS' if got == v else 'FAIL'} {k}: "
              f"{'no value' if got is None else f'{got:012x}'}, expected {v:012x}")
    if r.returncode or bad:
        print((r.stdout + r.stderr)[-600:])
        print(f"FAILED: {passes} passes: {' '.join(bad)}")
        sys.exit(1)
    print(f"ALL TESTS PASSED ({passes} random products)")


if __name__ == "__main__":
    main()
