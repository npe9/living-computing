#!/usr/bin/env python3
"""check_fortran_jobs.py [small] [chitran] [kolmogorov] [bichi] [refused] --
FORTRAN source decks run as jobs under MCP from cards (run_job.py,
fortran_job.py), and what MCP's output reel then holds.

The FORTRAN is compiled ON THE HOST; from the TYPE card on everything is the
emulated machine: MCP (IBM's code), the RECONSTRUCTED BSS and library, tape,
disk and reader through MCP's own $SCR, $SPR, $CHEX, $LOC, $RD, $W, $REW.
Nothing is planted in storage.  Emulator only, NOT YET RUN ON THE BLUESPEC
MODEL.

  small       jobs/small.cards, OURS: its lines worked by hand; $READER as a
              unit, a disk file written and read back by arcs of 512 words,
              named and blank common, the job after it run
  chitran     the report's 350 lines, as tests/check_fortran4_chitran.py
  kolmogorov, bichi   as tests/check_fortran4_reports.py, its allowances and all
  refused     decks fortran_job.py must not take, and a disk file too small,
              which must end in the library's bad stop with MCP's dump
The carriage character: MCP's output tape has '-' for a single space and J for
a double one (C22-6728-1 p.210's record; the codes as measured), put back to
FORTRAN's blank and 0 here.  Blank lines at the reel's end are the unused end
of MCP's buffer.

INJECTIONS, OBSERVED (--sub OLD NEW, in this run's copy of the library's and BSS's text):
  iocs_mcp.strap
    $CHEX given before every disk operation, not once: NOT CAUGHT; it is
        harmless.
    the arc not made relative to its file: small passes (one file); chitran
        4 FAILs.
    every disk file as reference number 1: the same.
    the tables not copied in: small 3 FAILs.
    a WRITE done as a read: small 1 FAIL.
    the status after $WAIT not looked at: NOT CAUGHT; iocs_bin.strap refuses
        an arc past the file before MCP does, and the disk has no errors.
  bss_7030.strap
    33 cards an arc on TWS: small 3 FAILs (MCP's loader, "ILLEGAL TYPE").
    an IOD card's 19 table words not reserved: small passes; chitran 5 FAILs.
    the IOD cards not put on TWS: small 1 FAIL, chitran 4.
    the other B cards put on TWS too: NOT CAUGHT, here or by check_jobs.py's
        deck with one: the job runs the same.
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_job                                                   # noqa: E402
run_job.setup()
import check_fortran4_chitran as chitran                         # noqa: E402
import check_fortran4_reports as reports                         # noqa: E402

DECKS = os.path.join(run_job.STRETCH, "decks", "fortran")
SMALL = ["0CARD  1      2.2500     14.0000     16.0000   4.00000",
         "0CARD  2      6.2500     24.0000      6.2500   2.50000",
         " THE SUM       22.2500", "0 EOF ON $READER"]
SUB = []
fails = []
INJECT = """
import sys
here, old, new = sys.argv[1:4]
sys.path.insert(0, here)
import run_job
run_job.setup()
import fortran_job, fortran_system
seen = []
def changed(path, real=fortran_job.frag):
    s = real(path)
    seen.extend([path] * s.count(old))
    return s.replace(old, new)
fortran_job.frag = fortran_system.text = changed
sys.argv = [here + "/run_job.py"] + sys.argv[4:]
try:
    code = run_job.main()
finally:
    print("INJECTED", len(seen))
sys.exit(code)
"""


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what, flush=True)
    if not ok:
        fails.append(what)


def job(*args):
    cmd = [os.path.join(HERE, "run_job.py")] + list(args)
    if SUB:                     # an injection, in the child's copy of the texts only
        cmd = ["-c", INJECT, HERE] + SUB + list(args)
    r = subprocess.run([sys.executable] + cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=600)
    if SUB and "INJECTED 0\n" in r.stdout:
        raise SystemExit("--sub: the text is not there")
    return r.returncode, r.stdout


def printed(out, name):
    """The lines a job printed, after BSS's map and before the next job's."""
    m = re.search(r"^PRINTER  1 +JOB,%s$(.*?)(?=^PRINTER  1 +JOB,|^MCP |\Z)" % name, out, re.M | re.S)
    lines = [l[9:] for l in (m[1] if m else "").split("\n") if l.startswith("PRINTER  ")]
    top = [k for k, l in enumerate(lines) if re.search(r" (YES|NO) +\*\*", l)]
    lines = [{"-": " ", "J": "0"}.get(l[:1], l[:1]) + l[1:] for l in lines[top[-1] + 1 if top else 0:]]
    end = [k for k, l in enumerate(lines) if re.match(r"1JOB +\S+ +USED THE FOLLOWING TAPE REELS", l)]
    lines = [l.rstrip() for l in lines[:end[0] if end else None]]       # MCP's own report
    while lines and not lines[-1]:
        lines.pop()
    return lines


def ran(name, code, out):
    check(code == 0 and "compiled ON THE HOST, not on the 7030" in out
          and "TYPE,GO,FORTRAN" in out, name + ": MCP took the job to its end; the output says the host compiled it")


def small(_d):
    code, out = job(os.path.join(HERE, "jobs", "small.cards"))
    ran("small", code, out)
    got = printed(out, "SMALL")
    check(got == SMALL, "small: the lines worked by hand" + ("" if got == SMALL else ": %r" % got[:6]))
    check("HELLO FROM A JOB UNDER MCP" in out, "small: the next job runs")


def chitran_job(_d):
    code, out = job("--reel", "PUL=PUL04156", "--tape-text", "04156=" + os.path.join(DECKS, "ad0646577_chitran.tape4156"),
                    os.path.join(HERE, "jobs", "chitran.cards"))
    ran("chitran", code, out)
    chitran.compare(check, printed(out, "CHITRAN") or [""])


def report(name):
    def run(_d):
        code, out = job(os.path.join(HERE, "jobs", name + ".cards"))
        ran(name, code, out)
        got = printed(out, name.upper())

        class Ran:              # the job tests/check_fortran4_reports.py compares
            def __init__(self, *_a, **_k):
                self.halted, self.steps = True, "under MCP"
                self.stop = "no more cards" if got[-1:] == ["0 EOF ON $READER"] else "a bad stop"

            def run(self, *_a):
                pass

            def lines(self):
                return got
        real, argv, reports.J.Job, sys.argv = reports.J.Job, sys.argv, Ran, ["", name]
        try:
            check(reports.main() == 0, name + ": the report's lines, with that check's allowances")
        finally:
            reports.J.Job, sys.argv = real, argv
    return run


def refused(d):
    with open(os.path.join(HERE, "jobs", "small.cards")) as fh:
        deck = fh.read().split("B JOB,HELLO2")[0]
    for what, old, new, says in (
            ("SMAC", "T        SUBTYPE,FORTRAN", "T        SUBTYPE,A1", "SUBTYPE,A1 is not done here"),
            ("a binary tape", "B  11B   IOD,DISK,,,6", "B  11B   IOD,TAPE", "no routine for a FORTRAN unit"),
            ("COMPILE", "COMPILGO", "COMPILE", "only COMPILGO and GO are done here"),
            ("a FORTRAN error", "      SUM=0.\n", "      SUM=(0.\n", "subprogram deck 2: card")):
        assert old in deck
        path = os.path.join(d, "bad.cards")
        with open(path, "w") as fh:
            fh.write(deck.replace(old, new))
        code, out = job(path)
        check(code == 2 and says in out, "%s: refused, and why is said" % what)
    path = os.path.join(d, "short.cards")
    with open(path, "w") as fh:
        fh.write(deck.replace("DISK,,,6", "DISK,,,3"))
    code, out = job(path)
    got = printed(out, "SMALL")
    check(code == 0 and "0CARD  1" not in "\n".join(got) and any(l.startswith(" LC 0") for l in got[:3]),
          "a disk file of 3 arcs for 6: the bad stop, MCP's dump (C22-6751 pp.23, 26)")


CASES = {"small": small, "chitran": chitran_job, "kolmogorov": report("kolmogorov"),
         "bichi": report("bichi"), "refused": refused}


def main():
    args = sys.argv[1:]
    with tempfile.TemporaryDirectory() as d:
        if "--sub" in args:
            i = args.index("--sub")
            SUB.extend(args[i + 1:i + 3])
            del args[i:i + 3]
        for name, f in CASES.items():
            if not args or name in args:
                f(d)
    print("%d checks failed" % len(fails) if fails else "ALL CHECKS PASSED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
