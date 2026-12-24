#!/usr/bin/env python3
"""sweep.py -- run every `run "NAME" ./run_program.sh DECK MODULE ARGS` section
of tests/run_tests.sh on the functional emulator and count the results.

The expected values are the ones pinned in run_tests.sh; nothing here changes
one, and no deck is treated specially.  The sections are found by letting
bash itself parse each `run` statement, with `run` replaced by a function
that prints its arguments.  The only other lines executed are the
NAME_CHECKS=$(python3 ...) assignments that compute some of the arguments.

Outcomes, one per section:
  PASS         every check the emulator can make passed
  PASS-PARTIAL the same, but some argument was SKIPPED (cycles, reads, ECC)
  FAIL         a check failed, or the program did not halt
  UNSUPPORTED  the run needs something the emulator does not have
  NO-ASSEMBLE  gen_tb.py refused the deck

Usage: ./sweep.sh [-v] [--manual] [TEXT ...]    only sections whose name, deck or module
contains one of the TEXTs; -v prints each section's failing lines.
"""
import collections
import os
import re
import shlex
import subprocess
import sys
import time

import run_deck

TESTS = run_deck.TESTS


def statements(text, everything=False):
    """The shell statements that begin with `run ` in the left column and
    mention run_program.sh (or all of them), and the NAME_CHECKS=$(python3
    ...) assignments whose values some of them use."""
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        if not re.match(r"run |[A-Z_0-9]+_CHECKS=", lines[i]):
            i += 1
            continue
        stmt = lines[i]
        while True:
            if stmt.endswith("\\"):
                more = True
            else:
                try:
                    shlex.split(stmt, comments=True)
                    more = False
                except ValueError:
                    more = True
            if not more:
                break
            i += 1
            stmt += "\n" + lines[i]
        i += 1
        if everything or "run_program.sh" in stmt or not stmt.startswith("run "):
            yield stmt


def expand(stmts, unset="-eu"):
    """(name, argv) of each `run` statement, as bash expands it."""
    prog = ['run() { printf "%s\\0" "$@"; printf "\\1\\0"; }',
            f"TESTS_DIR={shlex.quote(os.path.abspath(TESTS))}",
            'PYTHONPATH="$TESTS_DIR/../strap:$TESTS_DIR"; export PYTHONPATH', f"set {unset}"]
    r = subprocess.run(["bash"], input="\n".join(prog + stmts) + "\n", capture_output=True, text=True, cwd=TESTS)
    if r.returncode or r.stderr:
        raise SystemExit("sweep.py: could not expand the sections: " + r.stderr)
    out = [s.strip("\0").split("\0") for s in r.stdout.split("\1\0") if s]
    assert len(out) == sum(s.startswith("run ") for s in stmts), len(out)
    return [(a[0], a[1:]) for a in out]


def sections():
    with open(os.path.join(TESTS, "run_tests.sh")) as fh:
        text = fh.read()
    for name, a in expand(list(statements(text))):
        k = [j for j, x in enumerate(a) if x.endswith("run_program.sh")][0]
        yield name, a[:k], a[k + 1:]


def main():
    args = sys.argv[1:]
    verbose = "-v" in args
    manual = "--manual" in args
    want = [a for a in args if a not in ("-v", "--manual")]
    os.chdir(TESTS)
    count = collections.Counter()
    why = collections.Counter()
    spent = []
    differ = []
    for name, env, argv in sections():
        if want and not any(w in " ".join([name] + argv[:2]) for w in want):
            continue
        t0 = time.time()
        if env:
            code, out = 3, f"UNSUPPORTED environment {' '.join(env)}\n"
        else:
            code, out, _ = run_deck.run(argv, manual=manual)
        spent.append(time.time() - t0)
        lines = out.split("\n")
        skipped = [l for l in lines if l.startswith("SKIPPED")]
        kind = {0: "PASS-PARTIAL" if skipped else "PASS", 1: "FAIL", 2: "NO-ASSEMBLE",
                3: "UNSUPPORTED"}.get(code, "CRASH")
        count[kind] += 1
        if any(l.startswith("NOTE MANUAL AND MODEL DIFFER") for l in lines):
            differ.append(argv[1])
        reason = ""
        if kind == "UNSUPPORTED":
            reason = " -- " + [l for l in lines if l.startswith("UNSUPPORTED")][0][12:]
            why[reason[4:].split(", at half-word")[0]] += 1
        print(f"{kind:12} {os.path.basename(argv[0])} {argv[1]}{reason}", flush=True)
        if kind not in ("PASS", "PASS-PARTIAL", "UNSUPPORTED"):
            for l in lines if verbose else [l for l in lines if l.startswith(("FAIL", "NOTE", "error"))][:6]:
                print("      " + l)
    n = sum(count.values())
    print(f"\n{n} sections: " + ", ".join(f"{k} {v}" for k, v in sorted(count.items())))
    if differ:
        print(f"  {len(differ)} sections meet a case where the manual and the model differ: " + " ".join(differ))
    for k, v in why.most_common():
        print(f"  UNSUPPORTED {v}: {k}")
    if spent:
        spent.sort()
        print(f"time per section (assembly included): median {spent[n // 2] * 1000:.0f} ms, "
              f"max {spent[-1] * 1000:.0f} ms, total {sum(spent):.1f} s")


if __name__ == "__main__":
    main()
