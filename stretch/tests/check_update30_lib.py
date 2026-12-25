#!/usr/bin/env python3
"""check_update30_lib.py -- the generator librarian of decks/update30.strap (C22-6728-1
pp.240-250) as a job under MCP, against strap/genlib.py, command by command.

EMULATOR ONLY (stretch/emu, by emu/run_job.py); not yet run on the Bluespec model.
genlib.py is this project's reading of the pages, so agreement says that the two
programs read them alike, not that IBM's did.  Its own check, check_genlib.py, holds
the printed anchors; its change decks and its error list are used here.

  A. SMAC I's MCP library, 78 generators of STRAP II's cards, built on PROSA by one
     run: both type areas word for word, the lists and the review line for line.
  B. A three-generator library is built, put on a tape, and MCP started from it; then
     that library is changed on it by each of the seven commands, alone and together,
     each result equal to genlib's.
  C. p.241's errors, every deck of check_genlib.py's list: the same message, printed
     and typed, with the command (p.231), and no new tape is finished.
  D. Two libraries in one run, beside other HED cards; a library longer than the
     buffer (23,040 words), read back in blocks of 2045 words and rearranged.

INJECTIONS, tests/check_update30_inject.py check_update30_lib.py, one bug at a time in a
copy of the deck.  OBSERVED 2026-12-25, the parts with a FAIL and how many:
   1 the count is not reset for a second library       D4
   2 a delete leaves the synonyms                      B4 C1
   3 a rename leaves the synonyms                      B6
   4 a merged record keeps its old number              B10 D4
   5 a merged record is looked at again                B10 D3
   6 1.52 stays when the last synonym goes             B2
   7 the temporary bits stay                           A1 B22 C5 D6
   8 the table is not alphabetized                     A2 B6
   9 SMARANGE stops at 999                             B3
  10 SMARANGE after SMADDMAC is taken                  C2
  11 SMADDMAC after SMARANGE is taken                  C1
  12 a name of nine characters is cut                  C5
  13 sort field 1001 is taken                          C1
  14 a limit of 301 entries                            C1
  15 the buffer's end is not looked at in ZPUT         NOTHING FAILED
  16 the block of the old library is 2044 words        B13 C1 D2
  17 JLOAD takes any first origin                      C1
  18 JLOAD does not test origin plus modifiers         C1
  19 the last correct number counts the bad card       C6
  20 a deleted new name is still renamed (G9)          B1
9 failed nothing at first; B's sort field 1000 was put in for it, and it was then run
on part B alone.  15 IS NOT CAUGHT: the buffer is the program's last storage, and what
runs past it falls in storage that nothing uses.

usage: check_update30_lib.py [LETTERS]
"""
import contextlib
import io
import os
import random
import re
import sys

import update30_host as h
from update30_host import control, date

fails = 0


def check(label, ok, got=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else f": {got}"), flush=True)


def host():
    """check_genlib.py's names; its own output is dropped."""
    import runpy
    out = io.StringIO()
    argv, sys.argv = sys.argv, ["check_genlib.py"]
    names = {}
    real_exit = sys.exit

    def stop(*_a):
        names.update(sys._getframe(1).f_globals)
        raise SystemExit(*_a)
    try:
        sys.exit = stop
        with contextlib.redirect_stdout(out):
            try:
                names.update(runpy.run_path(os.path.join(h.HERE, "check_genlib.py")))
            except SystemExit:
                pass
    finally:
        sys.exit, sys.argv = real_exit, argv
    assert "FAIL" not in out.getvalue(), "check_genlib.py fails: look there first"
    return names


def deck(cards):
    """genlib's cards, strings or 80 columns, as 15 words each."""
    out = []
    for c in cards:
        if not isinstance(c, str):
            out.append(h.run_job.pack(c))
        elif c[:1] in "CPT":
            out.append(list(h.cards.card_words(c.ljust(80))))
        else:
            out.append(list(h.cards.card_words(c.replace(",", h.iocd.IOD_SUBFIELD_SEPARATOR).ljust(80))))
    return out


def judge(label, r, u, others=None):
    """The run against genlib's Update after the same cards."""
    ok = "UPDATE COMPLETED." in r.console and r.new is not None
    check(f"{label}: the update is completed", ok, (r.why, r.console[4:]))
    if not ok:
        return None
    prosa = h.arcs(r.new[1])
    for n, want in u.areas.items():
        got = h.area_words(prosa, n)
        d = [k for k, (a, b) in enumerate(zip(got or [], want)) if a != b]
        check(f"{label}: {n}, {len(want)} words", got == want, (got and len(got), d[:5], ["%016x" % x for x in (got or [])[:8]]))
    at = next((k for k, l in enumerate(r.print) if "HED,LIB" in l), 0)
    lines = [l[1:] for l in r.print[at + 1:] if "HED," not in l][:len(u.printed)]
    d = [(a, b) for a, b in zip(lines, u.printed) if a.rstrip() != b.rstrip()]
    check(f"{label}: the {len(u.printed)} printed lines", len(lines) == len(u.printed) and not d, d[:4])
    return r


def genlib_run(G, areas, cards):
    u = G["genlib"].Update(areas)
    u.run(cards)
    return u


def part_a(G, S):
    cards = G["genlib"].smac_change_deck(G["mcp"])
    u = genlib_run(G, {}, cards)
    judge("A SMAC I's library", h.update(*S, [date("01/01")] + deck(cards)), u)


def commands(G):
    C, gen = G["CARD"], G["gen"]
    names = [
        ("a review alone", []),
        ("SMADDMAC", [C("SMADDMAC,MD"), *gen(0xD1), C("SMADDMAC,M1"), *gen(*range(1, 8))]),
        ("SMREPLAC", [C("SMREPLAC,MC"), *gen(0xCC)]),
        ("SMDELETE", [C("SMDELETE,MC")]),
        ("SMDELETE of a synonym", [C("SMDELETE,MCSYN")]),
        ("SMYNONYM", [C("SMYNONYM,MA,M2"), C("SMYNONYM,MA,MABCDEFG")]),
        ("SMUPDATE", [C("SMUPDATE,MA,7"), C("SMUPDATE,MB,1000"), C("SMUPDATE,MC,0123")]),
        ("SMRENAME", [C("SMRENAME,MC,MZ")]),
        ("SMRENAME of a synonym", [C("SMRENAME,MCSYN,M9")]),
        ("SMARANGE", [C("SMUPDATE,MA,3"), C("SMUPDATE,MB,3"), C("SMUPDATE,MC,1"), C("SMARANGE")]),
        ("SMARANGE with sort field 1000, the highest", [C("SMUPDATE,MA,1000"), C("SMUPDATE,MB,999"), C("SMUPDATE,MC,1"), C("SMARANGE")]),
        ("a new name deleted (G9)", [C("SMRENAME,MC,MZ"), C("SMDELETE,MZ")]),
        ("a deleted name used again", [C("SMDELETE,MCSYN"), C("SMDELETE,MA"), C("SMADDMAC,MA"), *gen(0xA9)]),
        ("all of them", [C("SMRENAME,MC,MZ"), C("SMADDMAC,MC"), *gen(0xC9), C("SMDELETE,MA"), C("SMYNONYM,MZ,M3"),
                         C("SMUPDATE,MZ,5"), C("SMREPLAC,MB"), *gen(0xB8, 0xB9), C("SMYNONYM,MB,MA")]),
        ("JLOAD: flow, skips, zeros, a C card", [C("SMADDMAC,MJ"),
         G["origin"](7, [1, 2, 3]), G["flow"](8, 5), G["origin"](9, [9], at=1020 * 64, skip=64),
         G["origin"](10, [4], at=1001 * 64, skip=64, after=1, zero=1),
         "C001750.0  000001.00 80    000002.40 7F", G["transfer"](11)]),
    ]
    return [(w, [G["genlib"].hed_lib("LSMACONE")] + cs) for w, cs in names]


def based(G, S):
    """MCP started from a tape with check_genlib.py's three-generator library."""
    C, gen = G["CARD"], G["gen"]
    cards = [G["genlib"].hed_lib("LSMACONE"), C("SMADDMAC,MB"), *gen(0xB1, 0xB2), C("SMADDMAC,MA"), *gen(0xA1),
             C("SMADDMAC,MC"), *gen(0xC1, 0xC2, 0xC3), C("SMYNONYM,MC,MCSYN"), C("SMUPDATE,MC,1000")]
    r = judge("B the first library", h.update(*S, [date("01/02")] + deck(cards)), genlib_run(G, {}, cards))
    state, log = h.boot(h.tape(r.new)) if r else (None, "")
    check("B the tape with it starts MCP", state is not None, h.run_job.console(log))
    return state, log


def part_b(G, S):
    T = based(G, S)
    if T[0] is None:
        return
    for what, cards in commands(G):
        judge("B " + what, h.update(*T, [date("01/03")] + deck(cards)), genlib_run(G, G["base"], cards))
    os.remove(T[0])


def part_c(G, S):
    T = based(G, S)
    if T[0] is None:
        return
    lib = G["genlib"].hed_lib
    ok = G["ok"]
    cases = []
    for what, want, cards in G["ERRORS"]:
        cases.append((what, [lib("LSMACONE")] + ([G["CARD"]("SMADDMAC,MX")] if want.startswith(G["BIN"]) else []) + cards))
    cases += [
        ("p.231's second line", [lib("LSMACONE"), G["CARD"]("SMADDMAC,MX"), G["origin"](5, [1]), G["flow"](6), G["flow"](8)]),
        ("8b an unknown library", [lib("LSMACTWO")]),
        ("8c the library a second time", [lib("LSMACONE"), G["CARD"]("SMUPDATE,MA,1"), lib("LSMACONE"), G["CARD"]("SMUPDATE,MA,2")]),
        ("2c replacing in a new library", [lib("LPASSONE"), G["CARD"]("SMADDMAC,MA"), *ok, G["CARD"]("SMREPLAC,MA"), *ok]),
        ("p.245 arranging a new library", [lib("LPASSONE"), G["CARD"]("SMADDMAC,MA"), *ok, G["CARD"]("SMARANGE")]),
        ("a review of a library that is not there", [lib("LPASSTWO")]),
    ]
    for what, cards in cases:
        got, why, _u = G["attempt"](G["base"], [c.ljust(80) if isinstance(c, str) else c for c in cards])
        r = h.update(*T, [date("01/04")] + deck(cards))
        good = [l for l in r.console if l.startswith(got)] and [l for l in r.print if l[1:].startswith(got)]
        if got.startswith(G["BIN"]):
            good = good and why in r.console and " " + why in r.print
        elif "EXECUTABLE" in got:
            text = [c for c in cards if isinstance(c, str) and c[:1] == " "][-1].strip()
            good = good and any(l.strip() == text for l in r.console)
        elif "LIBRARY" in got and "LIMIT" not in got:
            good = good and any(cards[0].split(",")[2] in l for l in r.console if l.startswith(got))
        check(f"C {what}: {got} {why if got.startswith(G['BIN']) else ''}", bool(good) and "UPDATE COMPLETED." not in r.console
              and r.console[-1] == "SERVICE THE CARD READER", r.console[4:])
    os.remove(T[0])


def part_d(G, S):
    random.seed(7)
    C, lib = G["CARD"], G["genlib"].hed_lib

    def big(words):
        return [h.run_job.unpack(c) for c in h.binary(words, 1000)]
    gens = {"G%02d" % k: [random.getrandbits(64) for _ in range(random.choice([1, 700, 2044, 2045]))] for k in range(18)}
    a = [lib("LPASSONE")]
    for n, w in gens.items():
        a += [C("SMADDMAC," + n)] + big(w)
    b = [lib("LFORTRAN"), C("SMADDMAC,ONE"), *G["gen"](1, 2), C("SMYNONYM,ONE,UNO")]
    want = genlib_run(G, {}, a + b)
    size = len(want.areas["LPASSONE"])
    r = h.update(*S, [date("01/05"), control("HED,ADD,99CARDS"), [7] * 15] + deck(a) + deck(b))
    r = judge(f"D two libraries, one of {size} words", r, want)
    if not r:
        return
    prosa = h.arcs(r.new[1])
    check("D and the type area beside them", size > 23040 and h.area_words(prosa, "99CARDS ") == [7] * 15, size)
    state, log = h.boot(h.tape(r.new))
    check("D the tape starts MCP", state is not None, h.run_job.console(log))
    if state is None:
        return
    c = [lib("LPASSONE"), C("SMDELETE,G03"), C("SMREPLAC,G10")] + big(gens["G00"][:5] + [1]) + [C("SMADDMAC,G99")] + big([5] * 2045)
    judge("D old and new records merged", h.update(state, log, [date("01/06")] + deck(c)), genlib_run(G, want.areas, c))
    c = [lib("LPASSONE")] + [C("SMUPDATE,G%02d,%d" % (k, 900 - 7 * k)) for k in range(0, 18, 2)] + [C("SMARANGE")]
    judge("D the long library arranged", h.update(state, log, [date("01/07")] + deck(c)), genlib_run(G, want.areas, c))
    os.remove(state)


if __name__ == "__main__":
    if not os.path.exists(h.run_job.BINARY):
        sys.exit("build the emulator first: cd stretch/emu && cargo build --release")
    G, S = host(), h.old_system()
    for x in sys.argv[1] if len(sys.argv) > 1 else "ABCD":
        globals()["part_" + x.lower()](G, S)
    print("ALL CHECKS PASSED" if not fails else f"{fails} TEST(S) FAILED")
    sys.exit(1 if fails else 0)
