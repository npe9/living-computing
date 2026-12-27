#!/usr/bin/env python3
"""check_lpc.py [CASE ...] [--sub OLD NEW] -- the reconstructed LPC
(decks/lpc_7030.strap, docs/lpc.md) in MCP's own chain: run_job.py --chain.

The job deck goes in as punched; MCP's job control fetches the chain (PCFORTRA:
LPC, STRAP, LPC, BSS), and the LPC has it call the processors.  THE PROCESSORS ARE
STUBS (lpc_stub.strap): a phase copies its input, and STRAP gives the cards the
host made of a source it recognizes by the sum of its IQS words.  So what is
checked is the LPC's work: reading and cutting up the deck, the conversion to
IQS, the processors called and their order, the region's words, the files on
TWS, the processed IOD cards and the IOD deck's source, the compiled program on
the disk, and the end of the chain.  Emulator only, NOT YET RUN ON THE BLUESPEC
MODEL.

  small     jobs/small.cards with one NOLIST: the order of the processors as
            listed, and the program's lines
  mixed     the same with FILL as a STRAP subdeck and as a BIN subdeck
  chitran   16 programs, tape, disks; the report's lines
            (check_fortran_jobs.py's comparison)
  compile   TYPE,COMPILE: everything but BSS and the run
  smac      TYPE,COMPILGO,SMAC: chain LPC, STRAP, LPC, an absolute program
  errors    region bit 7.40 from a phase, 7.42 from STRAP, an unknown SUBTYPE, a
            binary tape IOD: the others are still processed, the job is not
            run, the next one is

INJECTIONS, OBSERVED (--sub, in this run's copy of the LPC's and BSS's text):
  decks/lpc_7030.strap
    BSS's name not put in word 2: small 2 FAILs.
    COMPILE goes on to BSS: compile 1 FAIL.
    bit 7.25 not set: errors 4 FAILs (the job after it).
    a card given back is not (JUNG): small 4 FAILs.
    the reference number not stepped: small 2 FAILs, chitran 4.
    a file's last arc not marked: small 6 FAILs.
    bits 7.40-7.43 not cleared before a program: errors 3 FAILs.
    NOLIST not heeded: small 1 FAIL.
    NOT CAUGHT: 50 cards an arc for 51 (every arc says its own number); the phases'
        output laid over their input (a stub that copies does not mind); an
        IOD card's exit field kept (no deck here has one).
  decks/bss_7030.strap
    BSS reads system input though it is not the only link: small 2 FAILs.
    NOT CAUGHT: no message when TWS has no branch card; the LPC always puts one.
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_fortran_jobs as F                                   # noqa: E402
import run_job                                                   # noqa: E402

check, JOBS = F.check, os.path.join(HERE, "jobs")
FTN = ["FTNPH3", "FTNPH21", "FTNPH22", "FTNPH23", "FTNPH1", "STRAP"]
LAST = "B JOB,HELLO\n*%s\n" % os.path.join(JOBS, "hello.strap")
HELLO = ["-HELLO FROM A JOB UNDER MCP", "-SECOND LINE"]


def run(d, text, *args):
    path = os.path.join(d, "x.cards")
    with open(path, "w") as fh:
        fh.write(text)
    return F.job("--chain", "--cap", "120000000", *args, path)


def after(out, name):
    """Every line a job printed, its carriage character kept."""
    m = re.search(r"^PRINTER  1 +JOB,%s$(.*?)(?=^PRINTER  1 +JOB,|^MCP |\Z)" % name, out, re.M | re.S)
    return [l[9:].rstrip() for l in (m[1] if m else "").split("\n") if l.startswith("PRINTER  ")]


def called(lines):
    """The processors that listed something, in order."""
    out = []
    for l in lines:
        m = re.match(r"- STUB PROCESSOR *(\S+)", l)
        out += [m[1]] if m else ["STRAP"] if l.startswith("-STUB STRAP II - THE CARDS") \
            else ["STRAP?"] if l.startswith("-STUB STRAP II - THIS SOURCE") else []
    return out


def small_deck():
    with open(os.path.join(JOBS, "small.cards")) as fh:
        return fh.read().split("B JOB,HELLO2")[0]


def small(d):
    deck = small_deck()
    code, out = run(d, deck + LAST)
    check(code == 0 and "COMPILED ON THE HOST" in out, "small: MCP takes the deck; the output says whose translation it is")
    lines = after(out, "SMALL")
    check(called(lines) == FTN * 2, "small: six processors for each of two programs, in order: %s" % " ".join(called(lines)))
    check(sum(l.startswith("-STUB STRAP II - SECOND") for l in lines) == 2, "small: both arcs of STRAP's listings")
    check(F.printed(out, "SMALL") == F.SMALL, "small: the program's lines")
    check(all(h in after(out, "HELLO") for h in HELLO), "small: the next job runs")
    code, out = run(d, deck.replace("T        SUBTYPE,FORTRAN", "T        SUBTYPE,FORTRAN,NOLIST") + LAST)
    check(called(after(out, "SMALL")) == [] and F.printed(out, "SMALL") == F.SMALL, "small, NOLIST: no listing, the same lines")


def mixed(d):
    import fortran_job
    from fortran4 import deck as f4deck
    from strap2.cards import deck_cards
    deck = small_deck()
    i, j = deck.index("      SUBROUTINE FILL"), deck.index("T        SUBTYPE,DATA")
    strap = f4deck.compile_cards(deck[i:j].split("\n")[:-1])[0].strap
    cards = "\n".join(deck_cards(strap))         # column 1 and all; no comments
    code, out = run(d, deck[:i] + "T        SUBTYPE,STRAP\n" + cards + "\n" + deck[j:] + LAST)
    check(called(after(out, "SMALL")) == FTN + ["STRAP"] and F.printed(out, "SMALL") == F.SMALL,
          "mixed: a STRAP subdeck goes to STRAP alone, and the job runs")
    with open(os.path.join(d, "fill.bin"), "wb") as fh:
        fh.write(b"".join(w.to_bytes(8, "big") for c in fortran_job.punch(strap) for w in c))
    code, out = run(d, deck[:i] + "T        SUBTYPE,BIN\n*fill.bin\n" + deck[j:] + LAST)
    check(called(after(out, "SMALL")) == FTN and F.printed(out, "SMALL") == F.SMALL,
          "mixed: a BIN subdeck goes to no processor, and the job runs")


def chitran(_d):
    code, out = F.job("--chain", "--reel", "PUL=PUL04156", "--tape-text",
                      "04156=" + os.path.join(F.DECKS, "ad0646577_chitran.tape4156"), os.path.join(JOBS, "chitran.cards"))
    check(code == 0 and called(after(out, "CHITRAN")) == FTN * 16, "chitran: six processors for each of 16 programs")
    F.chitran.compare(check, F.printed(out, "CHITRAN") or [""])


def compile_only(d):
    code, out = run(d, small_deck().replace("COMPILGO", "COMPILE") + LAST)
    lines = after(out, "SMALL")
    check(code == 0 and called(lines) == FTN * 2 and not any("SUBPROGRAMS" in l or "THE SUM" in l for l in lines),
          "compile: both programs processed, no BSS, no run")
    check(all(h in after(out, "HELLO") for h in HELLO), "compile: the next job runs")


def smac(d):
    with open(os.path.join(JOBS, "hello.strap")) as fh:
        text = "".join(" " + l for l in fh)     # column 1
    code, out = run(d, "B JOB,SMACJOB\nB TYPE,COMPILGO,SMAC\nT        SUBTYPE,A1\n" + text + LAST)
    lines = after(out, "SMACJOB")
    check(code == 0 and called(lines) == ["SMAC", "STRAP"] and [l for l in lines if l in HELLO] == HELLO,
          "smac: SMAC, STRAP, and MCP loads and runs the absolute program")


def errors(d):
    deck = small_deck()
    tail = "JOB NOT RUN - ERRORS IN ITS SUBPROGRAMS"
    for what, old, new, procs, says in (
            ("a phase's bit 7.40", "C     OURS, NOT IBM'S.", "CSTUBERR", FTN[:1] + FTN, tail),
            ("STRAP's bit 7.42", "      SUM=0.\n", "      SUM=(0.\n", FTN[:5] + ["STRAP?"] + FTN, tail),
            ("an unknown SUBTYPE", "T        SUBTYPE,DATA", "T        SUBTYPE,COBOL\n JUNK\nT        SUBTYPE,DATA", FTN * 2,
             "UNKNOWN DECK DESCRIPTION"),
            ("a binary tape IOD", "B  11B   IOD,DISK,,,6", "B  11B   IOD,TAPE", FTN * 2, "AN IOD CARD THE FORTRAN SYSTEM")):
        assert old in deck
        code, out = run(d, deck.replace(old, new) + LAST)
        lines = after(out, "SMALL")
        check(called(lines) == procs and any(says in l for l in lines) and any(tail in l for l in lines)
              and not any("THE SUM" in l or "SUBPROGRAMS**" in l for l in lines),
              "%s: said, the rest processed, the job not run" % what)
        check(all(h in after(out, "HELLO") for h in HELLO), "%s: the next job runs" % what)


CASES = {"small": small, "mixed": mixed, "chitran": chitran, "compile": compile_only, "smac": smac, "errors": errors}


def main():
    args = sys.argv[1:]
    if "--sub" in args:
        i = args.index("--sub")
        F.SUB.extend(args[i + 1:i + 3])
        del args[i:i + 3]
    with tempfile.TemporaryDirectory() as d:
        for name, f in CASES.items():
            if not args or name in args:
                f(d)
    print("%d checks failed" % len(F.fails) if F.fails else "ALL CHECKS PASSED")
    return 1 if F.fails else 0


if __name__ == "__main__":
    sys.exit(main())
