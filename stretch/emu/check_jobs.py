#!/usr/bin/env python3
"""check_jobs.py -- the job decks of emu/jobs/ under MCP, by run_job.py.

EMULATOR ONLY: not in tests/run_tests.sh and not yet run on the Bluespec
model.  What is checked is what a user sees: the console, the printer lines
and the punched cards.  The decks' own lines and data cards are the expected
values; MCP's job heading and its "VERSION 03/15/63" are IBM's code printing
(measured, 2026-12-24).  The job's time of day depends on the emulator's
instruction-count clock and is not checked.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0


def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f": got {got!r}, want {want!r}"))


def job(*args):
    r = subprocess.run([sys.executable, os.path.join(HERE, "run_job.py")] + list(args),
                       capture_output=True, text=True)
    out = r.stdout.split("OPERATOR (ours)", 1)[-1]        # after the boot
    get = lambda k: [m.rstrip() for m in re.findall(rf"^{k} +(.*)$", out, re.M)]
    return r.returncode, get("CONSOLE"), get("PRINTER"), get("PUNCH")


def judge(label, res, names, bodies, punched):
    code, console, printer, punch = res
    check(f"{label}: MCP takes the whole deck and asks for the next job", code, 0)
    check(f"{label}: the console names each job", [c.split()[0] for c in console if re.search(r"\d\d:\d\d:\d\d$", c)], names)
    check(f"{label}: nothing else is typed but the reader's message",
          [c for c in console if not re.search(r"\d\d:\d\d:\d\d$", c)], ["SERVICE THE CARD READER"])
    lines = [p for p in printer if p.strip("-")]
    want = []
    for n, b in zip(names, bodies):
        want += ["1       JOB," + n, None] + b
    check(f"{label}: the printed lines", [None if w is None else l for l, w in zip(lines, want)] + lines[len(want):], want)
    check(f"{label}: every heading has MCP's version", [bool(re.search(r"VERSION +03/15/63$", l)) for l, w in zip(lines, want) if w is None],
          [True] * len(names))
    check(f"{label}: the punched cards", punch, punched)


HELLO = ["-HELLO FROM A JOB UNDER MCP", "-SECOND LINE"]
J = "B        JOB,"


def main():
    d = os.path.join(HERE, "jobs")
    judge("hello", job("--job", "HELLO", os.path.join(d, "hello.strap")), ["HELLO"], [HELLO], [J + "HELLO"])
    judge("two jobs", job(os.path.join(d, "two.cards")), ["FIRST", "SECOND"], [HELLO, HELLO],
          [J + "FIRST", J + "SECOND"])
    judge("copy", job(os.path.join(d, "copy.cards")), ["COPY", "HELLO"], [["-END OF THE DATA"], HELLO],
          [J + "COPY"] + [f"DATA CARD NUMBER {k}" for k in range(1, 26)] + [J + "HELLO"])
    code, console, _p, _q = job("--job", "NODECK", "/dev/null")
    check("a job with no TYPE card is not taken for a finished one", (code, console[-1:]), (1, ["SERVICE THE CARD READER"]))
    print("ALL CHECKS PASSED" if not fails else f"{fails} FAILED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
