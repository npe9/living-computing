#!/usr/bin/env python3
"""check_no_host.py [small] [errors] [chitran] [kolmogorov] [bichi] -- a FORTRAN source
deck in, TYPE,COMPILGO,FORTRAN, answers out, WITH NO HOST STEP: run_job.py --no-host.

Every program of the job's path is a 7030 program on the emulated machine: IBM's MCP,
and the RECONSTRUCTIONS: the LPC, the five FORTRAN phases with SMAC in the last,
STRAP II, BSS, the library.  (The host still assembles the system tape those
come from, punches the deck and reads the output reel.)  The printed lines are
compared as check_fortran_jobs.py does.  Emulator only, NOT YET RUN ON THE BLUESPEC
MODEL.

  small, chitran, kolmogorov, bichi   the lines of check_fortran_jobs.py
  errors   a source error the phases find, and a STRAP II error in a STRAP
           subdeck: said, the job not run, the next one is

SKIPPED, exit 0, when the tree has not got the processors.
GREEN 2026-12-25 in a scratch tree of this branch, stretch-fortran-7030 (e1f4b607) and
stretch-strap2-pass2's working files with one line changed (docs/lpc.md section 5).

INJECTIONS, OBSERVED (--sub, into decks/lpc_7030.strap):
  STRAP's binary looked for, or put, where its listing is: small 1 FAIL each.
  every column converted to a blank: small 1 FAIL (code 45, no END).
  bits 7.40-7.42 not made the job's error: errors 2 FAILs.
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_fortran_jobs as F                                   # noqa: E402
import check_lpc as L                                            # noqa: E402

check, job = F.check, F.job


def no_host(*args):
    code, out = job("--no-host", "--cap", "3000000000", *args)
    return 0 if code == 0 and "no part of the job's translation is done on the host" in out and "STUB" not in \
        out.replace("STUBS for SMAC", "") and "HOST     " not in out else code or 1, out


def ran(name, code, out):
    n = re.search(r"\((\d+) instructions", out)
    check(code == 0, "%s: no host step, no stub; MCP takes the deck%s" % (name, ", %s instructions" % n[1] if n else ""))


def errors(d):
    deck = L.small_deck()
    for what, old, new, says in (
            ("a FORTRAN error", "      SUM=0.\n", "      SUM=(0.\n", r"FORTRAN IV ERROR \d+ AT CARD"),
            ("a STRAP II error", "T        SUBTYPE,DATA", "T        SUBTYPE,STRAP\n         PUNREL\n         B, NOWHERE\n"
             "         END\nT        SUBTYPE,DATA", r"UNDEFINED|NOWHERE")):
        path = os.path.join(d, "x.cards")
        with open(path, "w") as fh:
            fh.write(deck.replace(old, new) + L.LAST)
        code, out = no_host(path)
        lines = "\n".join(L.after(out, "SMALL"))
        check(code == 0 and re.search(says, lines) and "JOB NOT RUN" in lines and "THE SUM   " not in lines,
              what + ": said, and the job not run")
        check(all(h in L.after(out, "HELLO") for h in L.HELLO), what + ": the next job runs")


def main():
    import lpc_system
    try:
        lpc_system.real_areas()
    except ImportError as e:
        print("SKIPPED a processor is not in this tree: %s" % e)
        return 0
    only = sys.argv[1:]
    if "--sub" in only:
        i = only.index("--sub")
        F.SUB.extend(only[i + 1:i + 3])
        del only[i:i + 3]
    F.job = no_host                 # check_fortran_jobs.py's cases, on this path
    F.ran = ran
    with tempfile.TemporaryDirectory() as d:
        for name in ("small", "chitran", "kolmogorov", "bichi"):
            if not only or name in only:
                F.CASES[name](d)
        if not only or "errors" in only:
            errors(d)
    print("%d checks failed" % len(F.fails) if F.fails else "ALL CHECKS PASSED")
    return 1 if F.fails else 0


if __name__ == "__main__":
    sys.exit(main())
