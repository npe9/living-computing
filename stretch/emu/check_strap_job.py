#!/usr/bin/env python3
"""check_strap_job.py -- STRAP II source decks as jobs under MCP, assembled by the
7030 STRAP II, loaded by MCP and run (strap_job.py; docs/strap2_7030_pass2.md, "Under
MCP").  Nothing is assembled on the host but STRAP II itself.

    ./check_strap_job.py          the jobs below, one MCP run each
    ./check_strap_job.py SELF     STRAP II assembles its own source under MCP, and the
                                  words on its cards are the core image that made them
                                  (some 0.5G instructions)

EMULATOR ONLY, as check_jobs.py: not in tests/run_tests.sh, not yet run on the
Bluespec model.

  1. jobs/hello.strap and jobs/copy.strap, TYPE,COMPILGO,STRAP: the programs' own
     lines and punched data cards.  copy.strap's data follow the source, so STRAP II
     must stop reading at END (C22-6728-1 p.208).
  2. A deck with an IOD,DISK: written, read back and printed, so MCP took the IOD
     card with its number and exit from TWS.
  3. The punched deck of 1, entered as the TYPE,GO job it is, does the same.
  4. TYPE,COMPILE: a listing and a deck, and no GO.  NOLIST and NOPUNCH.
  5. A deck with an undefined symbol, one with an illegal op, and a multiply defined
     name: the GO is not executed (C22-6729 p.8), and the next job runs.
  6. The listing off MCP's printer is the host's (strap2/listing.py), line for line,
     and the punched cards the host's, column for column.
  8. C22-6678-1 printed p.48's program, a COMPILE job: the 67 rows IBM PRINTED of it,
     location, binary and name, off MCP's printer.
  7. A halt of STRAP II's (a symbol table full) ends the job, not the machine.

MEASURED INJECTIONS, on the emulator (STRAP2_MCP, STRAP2_PASS1 and STRAP2_PASS2 name a
changed copy); the numbers are those of the checks that then fail:
  1 MREAD: the END card not seen                        1
  2 the control cards' commas left 4-8                  1 2 3 4 5 6 7
  3 a B card's 0-3-8 an apostrophe                      2 6
  4 region 7.41 not set                                 5 (UNDEF, TWICE)
  5 region 7.42 not set                                 5 (BADOP)
  6 the reject bit not set                              5
  7 NOLIST not heeded                                   4
  8 NOPUNCH not heeded                                  4
  9 one arc of the listing printed                      1 2 4 5 6 7
 10 $STRG left out                                      5 7
 11 the listing on the binary's arcs                    1 2 4 5 6 7
 12 MDISK: no $LOC                                      1 2 6, and it stops
 13 LNUD: the multiply defined not told                 5
 14 ERROR: the machine halts                            7, and it stops
Not caught: region word 7 without its arcs (the program is loaded before it could
write over itself); $CHEX left out (the IOD card names the same table); any card
that begins with E, N, D taken for the last (no operation begins so).
"""
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "strap"), os.path.join(HERE, "..", "tests")]
import run_job                                       # noqa: E402
import strap_job                                     # noqa: E402

fails = 0
PER = 44


def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f": got {str(got)[:700]}, want {str(want)[:700]}"),
          flush=True)


class Run:
    def __init__(self, areas, lines, d, cap=200_000_000):
        path, punch = os.path.join(d, "x.cards"), os.path.join(d, "x.bin")
        with open(path, "w") as fh:
            fh.write("\n".join(lines) + "\n")
        if os.path.exists(punch):
            os.remove(punch)
        r = subprocess.run([sys.executable, os.path.join(HERE, "run_job.py"), "--areas", areas, "--punch", punch,
                            "--cap", str(cap), path], capture_output=True, text=True)
        out = r.stdout.split("OPERATOR (ours)", 1)[-1]
        self.code, self.end = r.returncode, (r.stdout + r.stderr).strip().split("\n")[-1]
        self.printer = [m.rstrip() for m in re.findall(r"^PRINTER +(.*)$", out, re.M)]
        self.console = re.findall(r"^CONSOLE +(.*)$", out, re.M)
        self.cards = run_job.read_cards(punch) if os.path.exists(punch) else []
        self.text = [run_job.punched(run_job.unpack(c)) for c in self.cards]

    def jobs(self):
        """{name: (its printed lines, its cards)}, MCP's own headings left out."""
        out, name = {}, None
        for ln in self.printer:
            m = re.match(r"1 +JOB,(\S+)", ln)
            if m:
                name = m[1]
                out[name] = ([], [])
            elif name and ln.strip("-") and not re.search(r"VERSION +03/15/63$", ln):
                out[name][0].append(ln)
        name = None
        for c, t in zip(self.cards, self.text):
            m = re.match(r"B +JOB,(\S+)", t or "")
            if m:
                name = m[1]
                out.setdefault(name, ([], []))
            else:
                out[name][1].append(c)
        return out


def source(name):
    return os.path.join(HERE, "jobs", name + ".strap")


def text_file(d, name, text):
    path = os.path.join(d, name + ".strap")
    with open(path, "w") as fh:
        fh.write(text)
    return path


RETS = "        B,$MCP\n        ,$RET\n" * 4
IODISK = """FILE    IOD,DISK,EX,,8
        SLC,(8)200000.0
START   B,$MCP
        ,$LOCS
        ,FILE
        ,3.0
        B,$MCP
        ,$W
        ,FILE
        ,CWA
        B,$MCP
        ,$WAIT
        ,FILE
        B,$MCP
        ,$LOCS
        ,FILE
        ,3.0
        B,$MCP
        ,$RD
        ,FILE
        ,CWB
        B,$MCP
        ,$WAIT
        ,FILE
        B,$MCP
        ,$SPR
        ,BACK
        ,1.0
        B,$MCP
        ,$EOJ
        CNOP
EX      DR(BU,64),2
""" + RETS + """CWA     CW,LINE,512
CWB     CW,BACK,512
LINE    (A*)DD(BU,64,8),-THROUGH*
        (A*)DD(BU,64,8), THE DIS*
        (A*)DD(BU,64,8),K       *
""" + "        (A*)DD(BU,64,8),        *\n" * 14 + """        DRZ(BU,64),495
BACK    DR(BU,64),512
        END,START
"""
WRONG = """        SLC,(8)200000.0
START   B,$MCP
        ,$SPR
        ,LINE
        ,1.0
        B,$MCP
        ,$EOJ
%s        CNOP
LINE    (A*)DD(BU,64,8),-IT RAN *
""" + "        (A*)DD(BU,64,8),        *\n" * 16 + "        END,START\n"


def host(path):
    """The host STRAP II's listing and deck of the same source."""
    import cards as hollerith
    import check_strap2_7030_join as T
    import check_strap2_7030_p2_passes as P
    import iocd
    from strap2.cards import deck_cards
    from strap2.listing import listing_of
    with open(path) as fh:
        cards = T.pad(deck_cards(fh.read()))
    p1 = T.L.host_pass1(cards, T.L.Layout(units=1 << 20, names=6000, vle=60000), 100, 200)
    p2 = P.Host(p1).upto("2b")
    p2.lists = p2.nundsy()
    text = listing_of(p2, p1.print_names, mark="*", star="punch", lines_per_page=PER).text()
    deck = []
    for (how, c), cols in zip(p2.punch.deck(), p2.punch.deck_images()):
        # the host's text cards, with the comma MCP reads on a B card (strap/iocd.py)
        deck.append(list(hollerith.card_words(c.rstrip().replace(",", iocd.IOD_SUBFIELD_SEPARATOR).ljust(80)))
                    if how == "text" else run_job.pack(cols))
    return [w.rstrip() for w in text.split("\n") if w.strip()], deck


def listing(lines):
    """STRAP II's lines among a job's: from its heading to its last line."""
    out, on = [], False
    for ln in lines:
        on = on or ln[1:].strip().startswith("TIME CLOCK")
        if on:
            out.append(ln[1:])
        if ln[1:].strip().startswith("THIS ASSEMBLY REQUIRED"):
            return out, lines[lines.index(ln) + 1:]
    return out, []


def main():
    with tempfile.TemporaryDirectory() as d:
        areas = os.path.join(d, "areas.json")
        strap_job.main(["--areas-to", areas])
        data = os.path.join(d, "data")
        with open(data, "w") as fh:
            fh.write("DATA CARD NUMBER 1\nEND OF THE DATA, NOT OF THE SOURCE\nDATA CARD NUMBER 3\n")
        iod = text_file(d, "iodisk", IODISK)
        decks = {"HELLO": source("hello"), "COPY": source("copy"), "IODISK": iod}
        # 1, 2
        # its IOD card with the commas MCP reads, 0-3-8 (an apostrophe in run_job.py's text)
        mcp_commas = ["B" + ln[1:].replace(",", "'") if ln[1:5] == "FILE" else ln for ln in strap_job.job(iod)]
        check("2. the deck has that card", sum("IOD'DISK'EX''8" in ln for ln in mcp_commas), 1)
        r = Run(areas, strap_job.job(decks["COPY"], data=data) + mcp_commas + strap_job.job(decks["HELLO"]), d)
        check("1. MCP takes three STRAP jobs and asks for the next", (r.code, r.end), (0, r.end))
        got = r.jobs()
        want = {"HELLO": ["-HELLO FROM A JOB UNDER MCP", "-SECOND LINE"], "COPY": ["-END OF THE DATA"],
                "IODISK": ["-THROUGH THE DISK"]}
        for n, w in want.items():
            lst, own = listing(got.get(n, ([], []))[0])
            check(f"{2 if n == 'IODISK' else 1}. {n}: assembled, loaded and run: what it prints", own, w)
            hl, hd = host(decks[n])
            check(f"6. {n}: STRAP II's {len(lst)} printed lines, the host's", lst, hl)
            deck = got.get(n, ([], []))[1]
            check(f"6. {n}: {len(hd)} cards punched, every column", deck[:len(hd)], hd)
            text = [run_job.punched(run_job.unpack(c)) for c in deck[len(hd):]]
            check(f"1. {n}: the cards the program punched", text, open(data).read().split("\n")[:-1] if n == "COPY" else [])
        # 3
        binary = os.path.join(d, "deck.bin")
        with open(binary, "wb") as fh:
            fh.write(b"".join(v.to_bytes(8, "big") for c in got["HELLO"][1] for v in c))
        r = Run(areas, ["B JOB,AGAIN", "*deck.bin"], d)
        check("3. the punched deck, entered as a GO job, runs", (r.code, r.jobs()["AGAIN"][0]), (0, want["HELLO"]))
        # 4, 5
        wrong = {"UNDEF": "        B,NOWHERE\n", "BADOP": "        XYZ,3\n", "TWICE": "START   B,0\n        LVI,$1,START\n"}
        lines = strap_job.job(decks["HELLO"], compile_only=True)
        lines += [ln.replace("JOB,HELLO", "JOB,NOLIST") for ln in strap_job.job(decks["HELLO"], options=",NOLIST")]
        lines += [ln.replace("JOB,HELLO", "JOB,NEITHER") for ln in strap_job.job(decks["HELLO"], options=",NOLIST,NOPUNCH")]
        for n, x in wrong.items():
            lines += strap_job.job(text_file(d, n.lower(), WRONG % x))
        lines += [ln.replace("JOB,HELLO", "JOB,LAST") for ln in strap_job.job(decks["HELLO"])]
        r = Run(areas, lines, d)
        got = r.jobs()
        lst, own = listing(got["HELLO"][0])
        check("4. COMPILE: the listing, the cards, and no GO", (len(lst) > 40, len(got["HELLO"][1]) > 5, own), (True, True, []))
        check("4. NOLIST: the GO's lines alone, and the cards", (got["NOLIST"][0], got["NOLIST"][1] == got["HELLO"][1]),
              (want["HELLO"], True))
        check("4. NOLIST,NOPUNCH: the GO's lines alone, no cards", got.get("NEITHER"), (want["HELLO"], []))
        for n in wrong:
            lst, own = listing(got[n][0])
            check(f"5. {n}: listed, punched and not run", (len(lst) > 20, len(got[n][1]) > 3, own), (True, True, []))
        check("5. the job after them runs", listing(got["LAST"][0])[1], want["HELLO"])
        check("4, 5. MCP takes the whole deck", (r.code, r.end), (0, r.end))
        # 7: more names than the dictionary holds
        big = text_file(d, "big", "".join(f"N{k:<7d}DD(BU,1),0\n" for k in range(3000)) + "        END,0\n")
        r = Run(areas, strap_job.job(big) + strap_job.job(decks["HELLO"]), d, cap=500_000_000)
        got = r.jobs()
        check("7. a symbol table full: the line, no GO, and the next job runs",
              (r.code, got["BIG"], listing(got["HELLO"][0])[1]), (0, (["-STRAP II STOPPED, CODE   13"], []), want["HELLO"]))
        # 8
        import check_strap2_7030_listing as C
        r = Run(areas, ["B JOB,P48", "B TYPE,COMPILE,STRAP"] + [c.rstrip() for c in C.p48()], d)
        rows = [f[1:4] for f in C.fields(listing(r.jobs()["P48"][0])[0])[2:]]
        check(f"8. C22-6678-1 p.48: IBM's {len(C.IBM.P48)} printed rows",
              ([(g, w) for g, w in zip(rows, C.IBM.P48) if g != w][:4], len(rows)), ([], len(C.IBM.P48)))
    print("strap jobs: FAILED" if fails else "strap jobs: all passed")


def self_hosting():
    from strap2 import join7030
    from check_strap2_punch import decode_and_load
    with tempfile.TemporaryDirectory() as d:
        areas = os.path.join(d, "areas.json")
        strap_job.main(["--areas-to", areas])
        with open(strap_job.MCP_SIDE) as fh:
            path = text_file(d, "self", join7030.joined(fh.read(), end="MCPGO"))
        lines = strap_job.job(path, compile_only=True, options=",NOLIST")
        r = Run(areas, lines, d, cap=5_000_000_000)
        check(f"SELF: {len(lines) - 2} source cards, a COMPILE job", (r.code, r.end), (0, r.end))
        print("INFO " + r.end)
        deck = [run_job.unpack(c) for c, t in zip(r.cards, r.text) if t is None]
        bits, start, bad = decode_and_load(deck)
        got = {}
        for a, b in bits.items():
            got[a >> 6] = got.get(a >> 6, 0) | b << (63 - (a & 63))
        words, n, syms = strap_job.program()
        want = {**{strap_job.ORIGIN + k: w for k, w in enumerate(words[:n])},
                **{strap_job.TABLES + k: w for k, w in enumerate(words[n:])}}
        check(f"SELF: {len(deck)} binary cards: the {len(want)} words of SCSTRAP1 that made them",
              ([a for a in {*got, *want} if got.get(a, 0) != want.get(a, 0)][:5], bad, start), ([], [], syms["MCPGO"]))
    print("strap jobs: FAILED" if fails else "strap jobs: all passed")


if __name__ == "__main__":
    run_job.setup()
    self_hosting() if sys.argv[1:] == ["SELF"] else main()
    sys.exit(1 if fails else 0)
