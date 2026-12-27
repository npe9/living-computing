#!/usr/bin/env python3
"""check_manual.py -- `--manual` against the decks of docs/model_vs_manual.md:
every ./run_deck.py command written there, and IBM's random square root test
past pass 5945 (case 13).  Each must PASS with --manual and FAIL without it
(the emulator's default follows the Bluespec model) unless its section is
marked FIXED, when it must pass both ways, so a case that is lost
from --manual, or that leaks into the default, fails here.

Case 16 is judged by what check_uc1a_tape.py reports of IBM's maintenance tape.

OBSERVED 2026-12-24, before cases 2 (its COMPARE half), 12 and 13 were in
--manual: mvm_psh_xfn, fp_arith_f204a1_9 and check_fp_srt_random failed with
--manual too.
"""
import os
import re
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))



def main():
    fails = 0
    with open(os.path.join(HERE, "..", "docs", "model_vs_manual.md")) as fh:
        parts = re.split(r"^(?=## )", fh.read(), flags=re.M)
    # A section whose heading ends in FIXED: the model does it too, so the
    # deck must pass both ways.
    runs = []
    for part in parts:
        fixed = part.split("\n", 1)[0].endswith("-- FIXED")
        for c in map(shlex.split, re.findall(r"^    (\./run_deck\.py .*)$", part, re.M)):
            runs.append((c[1].split("/")[-1], c, c + ["--manual"], fixed))
    srt = ["check_fp_srt_random.py", "5945"]
    runs.append((" ".join(srt), ["./with_emu.sh"] + srt, ["./with_emu.sh", "--manual"] + srt, True))
    if len(runs) < 10:
        print("FAIL the document's commands were not found")
        return 1
    for name, model, manual, fixed in runs:
        a, b = (subprocess.run(c, cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=300).returncode for c in (model, manual))
        ok = a == (0 if fixed else 1) and b == 0
        fails += not ok
        print(("PASS " if ok else "FAIL ") + f"{name}: the page's values with --manual, {'and' if fixed else 'not'} by default (exit {b}, {a})")
    said = [subprocess.run(["./with_emu.sh"] + m + ["check_uc1a_tape.py"], cwd=HERE, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, timeout=300).stdout for m in ([], ["--manual"])]
    ok = "reel does not start at 100" in said[0] and "reel starts at 100, as the page says" in said[1]
    fails += not ok
    print(("PASS " if ok else "FAIL ") + "case 16, a chained load's start: the page's address with --manual, not by default")
    print(f"{fails} checks failed" if fails else "ALL CHECKS PASSED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
