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
import tempfile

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


def example4(d):
    """TYPE,GO,FORTRAN from cards: C28-6379-0 p.17's Example 4 (stubs of its
    printed sizes) through the RECONSTRUCTED BSS, which reads it by $SCR, puts
    it on TWS and prints the map; MCP's loader then loads it from TWS, and
    *MAIN*, one $EOJ, ends it.  The upper limit is this system's, so the
    commons are checked by their distances.  Then BSS's messages (C28
    pp.22-23): the job is rejected and the next one runs."""
    sys.path[:0] = [os.path.join(HERE, "..", "tests"), os.path.join(HERE, "..", "strap")]
    import check_bss_example4 as ex4
    code, console, printer, _punch = job("--bss", os.path.join(d, "example4.cards"))
    check("example4: MCP takes the whole deck", code, 0)
    rows = [l[1:] for l in printer if re.match(r"-(\S| {60,}\*\*)", l) and "** " in l + " "]
    rows = [l.ljust(120) for l in rows if not l.strip().startswith("**SUB")]
    subs, coms, _ = ex4.map_rows(["", ""] + rows)
    check("example4: the map's subprograms are p.17's", subs[:10], ex4.MAP_SUB)
    at = lambda t: [(n, int(o, 8) - int(t[0][1], 8), a) for n, o, a in t]
    check("example4: ... and its commons, from blank common's origin down", at(coms[:5]), at(ex4.MAP_COM))
    with open(os.path.join(d, "example4.bin"), "rb") as fh:
        b = fh.read()
    c = [b[i:i + 120] for i in range(0, len(b), 120)]
    first = [i for i, x in enumerate(c) if x[0] << 4 | x[1] >> 4 == 0o35] + [len(c) - 1]
    with tempfile.TemporaryDirectory() as tmp:      # C28 p.9 item 10
        for name, deck in (("a", c[:first[3]]), ("b", c[first[3]:])):
            with open(os.path.join(tmp, name + ".bin"), "wb") as fh:
                fh.write(b"".join(deck))
        with open(os.path.join(tmp, "x.cards"), "w") as fh:
            fh.write("B JOB,EXAMPLE4\nB TYPE,GO,FORTRAN\n*a.bin\nB CHAIN,X\n*b.bin\n")
        code, _console, again, _punch = job("--bss", os.path.join(tmp, "x.cards"))
    check("example4 with a B card that is no IOD or REEL card: the same", (code, again), (0, printer))
    for name, deck, says in (
            ("NOBRANCH", c[:-1], "-JOB TERMINATED - INCORRECT CARD ORDER IN VALUE  SUBPROGRAM"),
            ("NOVALUE", c[:first[5]] + c[first[6]:], "-JOB TERMINATED - T.V. VALUE  INCOMPLETE IN *MAIN* SUBPROGRAM"),
            ("NOMAIN", c[first[1]:], "-NO ENTRY POINT WITH NAME *MAIN* - JOB WILL NOT BE RUN")):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "x.bin"), "wb") as fh:
                fh.write(b"".join(deck))
            with open(os.path.join(tmp, "x.cards"), "w") as fh:
                fh.write(f"B JOB,{name}\nB TYPE,GO,FORTRAN\n*x.bin\nB JOB,NEXT\n*{os.path.join(d, 'hello.strap')}\n")
            code, console, printer, _punch = job("--bss", os.path.join(tmp, "x.cards"))
        lines = [p for p in printer if p.strip("-") and "VERSION" not in p]
        check(f"{name}: BSS's message, the job rejected, the next job run", (code, lines),
              (0, ["1       JOB," + name, says, "1       JOB,NEXT"] + HELLO))
        check(f"{name}: the console line of message 3", "BSS TERMINATED JOB - PROGRAMMER ERROR" in console,
              "TERMINATED" in says)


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
    example4(d)
    print("ALL CHECKS PASSED" if not fails else f"{fails} FAILED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
