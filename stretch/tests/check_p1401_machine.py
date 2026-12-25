#!/usr/bin/env python3
"""check_p1401_machine.py -- the 1401 programs of decks/p1401, run on the 1401
emulator (emu1401/), against their specifications (strap/p1401/programs.py),
record for record: the paper, the punched cards and their pockets, the reader's
pockets, the stops, every tape (docs/p1401.md).

    ./check_p1401_machine.py          a few seconds; needs cargo the first time
    ./check_p1401_machine.py --mcp    also the system with the 1401 programs in it:
                                      the emulated 1401, IBM's MCP on the emulated
                                      7030, the emulated 1401 (functional emulators
                                      only, as in check_p1401.py)

The specifications are checked against the manual by check_p1401.py; this check
says that the two agree, and that the programs keep to C22-6678-1 p.6's machine:
the emulator stops at an address over 3,999 or an operation of a feature the
machine does not have.  Both are ours, by the same reader of the same pages, so
their agreement is no evidence about IBM's programs.

INJECTIONS, observed 2026-12-25 (./check_p1401_machine.py --inject; the checks
that fail, of the first two sections):
   1 spi1   16 cards fill the buffer                                11
   2 spi1   the word mark after a record left in the buffer          1 (random decks only)
   3 spi1   four erasures before ESTOP 5                             2
   4 spi1   a job's blocks not counted                               2
   5 spi2   half the label's program left in the buffer              1 (random decks only)
   6 spi2   the first record of a deck written in even parity        8
   7 spi2   a word mark left in the card's punches                   2
   8 spo    punched cards not sent to 8/2                            6
   9 spo    the form control's zone not moved                        6
  10 spo    punch errors counted from one card to the next           1
  11 update the third digit of a number put wrong                   16
  12 update the digit 5's punches given to 4                         6
  13 update nine tries of a read, not ten                            1
  14 label  no second try at a label                                 2
  15 1401   ADD without the thousands' zones of an address          66
  16 1401   COMPARE of a longer B-field equal                        0: no program compares so
  17 1401   an even-parity blank not turned into a blank             0: labels are only passed over
  18 1401   MOVE AND BINARY CODE one column off                      9
The random decks found a real error when they were first given cards with a
group mark (six punches, rows 12-3) in column 1: a word mark that three of the
programs kept at the front of a record then ended its WRITE or READ at once.
"""
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STRETCH, "strap"))
from p1401 import asm1401, bcd, programs, run1401, scenarios             # noqa: E402
from p1401.machine import Machine                                         # noqa: E402
from p1401.tape import MARK                                               # noqa: E402

if os.environ.get("P1401_DECKS"):
    run1401.DECKS = os.environ["P1401_DECKS"]
fails = 0


def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f"\n  got  {str(got)[:300]}\n  want {str(want)[:300]}"))


def differ(program, cards, tapes, faults, operator):
    """What of the record is not the same, and the first place."""
    want = programs.PROGRAMS[program](Machine(cards, tapes, faults, operator))
    got = run1401.run(program, cards, tapes, faults, operator)
    out = []
    for k in want:
        if got[k] != want[k]:
            out.append(f"{k}: {str(got[k])[:80]} for {str(want[k])[:80]}")
    return out, got["steps"]


def machine():
    print("==== the machine and the decks")
    for name in programs.PROGRAMS:
        p = run1401.program(name)
        print(f"     {name}: {len(p.mem)} positions from {min(p.mem)} to {max(p.mem)}, {len(p.deck())} cards")
        check(f"{name}: a check while the deck is read stops it before it does anything",
              [run1401.run(name, [bcd.card("X")], {1: [], 2: []}, [("load", 20)])[k] for k in ("halts", "punched")],
              [[{"spi1": "ESTOP1", "update": "T3S"}.get(name, "ESTOPL")], []])
    r = run1401.run("update", [bcd.card("X")], {}, [("load", 20)])
    check("update: message 3 is then the only line printed (C22-6728-1 p.228)", r["paper"], [("line", programs.UPDATE["T3"])])
    # Operations and indicators of special features stop the emulator
    head = "         ORG  600\n         %s\n         H\n         DCW  @ @\n         END  600\n"
    with tempfile.TemporaryDirectory() as tmp:
        def stops(k, body, raw=None):
            f = os.path.join(tmp, f"t{k}.s1401")
            with open(f, "w") as fh:
                fh.write(head % body)
            p = asm1401.Program(f)
            if raw:
                p.mem[600] = (bcd.CODE[raw], True)
            run1401._programs[f] = p
            return run1401.run(f, [])["halts"][0].split(":")[0]
        check("features the machine lacks stop the run: MOVE RECORD, STORE B, MODIFY ADDRESS, MULTIPLY, COMPRESS, an equal branch",
              [stops(k, "C    100,200", c) for k, c in enumerate("PH#@Z")] + [stops(9, "BIN  600,S")], ["UNSUPPORTED"] * 6)
        check("... and an index tag; an address of 4,000 is past the end of storage",
              [stops(20, "DCW  @,7S0@"), stops(21, "DCW  @,70S@")], ["UNSUPPORTED", "CHECK"])


def scenario():
    print("==== the runs of strap/p1401/scenarios.py")
    for name, run in scenarios.ALL.items():
        out, _ = differ(*run)
        check(name, out, [])


def fuzz():
    print("==== random decks, tapes and faults")
    rng = random.Random(1401)
    column = lambda: rng.choice([0, 0xFFF, 0x03F, 0xFC0, rng.randrange(4096), rng.randrange(4096)])
    binary = lambda: [rng.choice([0xE07, 0x201, 0xFFF, 0xFC0])] + [column() for _ in range(79)]
    total = {}

    def many(program, count, make):
        bad, steps, stops = [], 0, set()
        for k in range(count):
            run = make()
            out, n = differ(program, *run)
            steps += n
            if out:
                bad.append((k, out))
        check(f"{program}: {count} runs, {steps} instructions of the 1401", bad[:2], [])
        total[program] = steps

    def faults(*kinds):
        return [k + (rng.randrange(1, 12),) for k in kinds for _ in range(rng.choice([0, 0, 1, 6]))]

    def jobs():
        out = []
        for _ in range(rng.randrange(1, 5)):
            out.append(bcd.card(rng.choice(["B        JOB,", "B        COMD,", "B        JOB "]) + "J%d" % rng.randrange(99)))
            out += [rng.choice([binary(), bcd.card("B IOD"), bcd.card("B        TYPE,GO")]) for _ in range(rng.choice([0, 1, 15, 16, 17, 18, 33, 34, 40]))]
        return out

    ops = lambda: [rng.choice(["back 1;start", "start"]) for _ in range(8)]
    many("spi1", 60, lambda: (jobs(), {2: scenarios.label()}, faults(("write", 2), ("reader",)) +
                              ([("spot", 2, rng.randrange(3, 9))] if rng.random() < .2 else []), ops()))

    def master():
        return scenarios.master(*[(n, rng.randrange(1, 40)) for n in ("AA", "BB", "CC", "DD")[:rng.randrange(1, 5)]])

    def two():
        deck = [bcd.card(";L       " + rng.choice(["SCAN1", "NOLAB"]))]
        for _ in range(rng.randrange(1, 4)):
            if rng.random() < .5:
                deck += [bcd.card(";R")] + jobs()
            else:
                a, b = sorted(rng.choices(["AA", "BB", "CC", "DD"], k=2))
                deck.append(bcd.card(f";T       {a}  {b if rng.random() < .6 else ''}"))
        return deck, {2: master(), 3: []}, faults(("write", 3), ("reader",), ("readtape", 2)), ops()
    many("spi2", 60, two)

    def paper():
        f = []
        for _ in range(rng.randrange(1, 4)):
            f.append([("P", [rng.choice("1-JKL") + "LINE %d" % rng.randrange(999) + " " * rng.randrange(99) + "." for _ in range(rng.randrange(1, 13))])
                      if rng.random() < .5 else ("C", [binary() for _ in range(rng.randrange(1, 11))]) for _ in range(rng.randrange(1, 4))])
        return [bcd.card("")] * 9, {2: scenarios.outpt(f, rng.randrange(2))}, faults(("readtape", 2), ("punch",)), ops()
    many("spo", 60, paper)

    def change():
        size = {n: rng.randrange(1, 30) for n in ("AA", "BB", "CC", "DD")}
        deck = []
        for n, m in size.items():
            what = rng.random()
            at = lambda k: f"{n}{k:06d}"
            if what < .25:
                deck.append(bcd.card(";ALTER"))
                deck += [bcd.card(rng.choice(["", " NEW"]).ljust(72) + at(k)) for k in sorted(rng.sample(range(1, m + 1), min(m, 3)))]
            elif what < .6:
                k = 0
                while k < m:
                    a = rng.randrange(k + 1, m + 1)
                    b = rng.randrange(a, m + 1)
                    k = b
                    deck.append(bcd.card(f";ALTER   {at(a)}" + (f"  {at(b)}  {rng.choice(['', 'PUNCH'])}" if rng.random() < .7 else "")))
                    k = b if deck[-1][19] else a
                    deck += [binary() for _ in range(rng.randrange(3))]
            elif what < .8:
                deck.append(bcd.card(f";FILE    {n}{rng.choice(['', '        ' + n + rng.choice(['', '        PUNCH'])])}".ljust(72) + "X" + n[0]))
                deck += [binary() for _ in range(rng.randrange(3))]
        if rng.random() < .15:
            rng.shuffle(deck)
        tapes = {1: scenarios.master(*size.items()), 2: []}
        return deck + [bcd.card(";ENDPASS")], tapes, faults(("write", 2), ("readtape", 1), ("reader",)), ops()
    many("update", 120, change)
    many("label", 30, lambda: ([bcd.card(rng.choice("LLLX") + " " * 8 + "".join(rng.choice("AB1 HLOEC") for _ in range(30))) for _ in range(4)],
                               {1: []}, faults(("write", 1), ("reader",)), [rng.choice(["back 1;start", "mount 1;start"]) for _ in range(9)]))


def system():
    from p1401 import mcp_offline as mcp
    print("==== the system with the 1401 programs in it")
    make = lambda n: run1401.run("label", [bcd.card("L        " + n)], {1: []})["tapes"][1]
    deck = mcp.deck(os.path.join(mcp.EMU, "jobs", "copy.cards")) + [mcp.text_card("B COMD,OUTPUT")]
    one = run1401.run("spi1", deck, {2: make("SCAN1")})
    check("SPI I, the 1401 program", (one["halts"], [len(b) // 160 if b else "|" for b in one["tapes"][2]]), (["STOP1"], [0, "|", 17, 15, "|", 8, "|", 1, "|", "|"]))
    console, left, n = mcp.run(one["tapes"][2], [make("OUTPT")] * 2)
    check("MCP runs the two jobs from the tape", [c.split()[0] for c in console if re.search(r" \d\d:\d\d:\d\d$", c)], ["COPY", "HELLO"])
    s = run1401.run("spo", [bcd.card("")] * 4, {2: left[0]})
    said = [re.sub(r"\^+", " ", x).strip() for k, x in s["paper"] if k == "line"]
    check("SPO, the 1401 program, prints what they printed", [x for x in said if x and not x.startswith("TIME")],
          ["JOB,COPY", "END OF THE DATA", "JOB,HELLO", "HELLO FROM A JOB UNDER MCP", "SECOND LINE", "TAPE END"])
    cards = [bcd.text(bcd.hashed(c) for c in k).strip() for k, q in s["punched"] if q == "8/2" and any(k)]
    check("... and punches the cards", cards, ["B        JOB,COPY"] + [f"DATA CARD NUMBER {k}" for k in range(1, 26)] + ["B        JOB,HELLO"])
    print(f"     ({one['steps']} + {s['steps']} instructions of the 1401, {n} of the 7030)")
    # All five: Symbolic Update makes a master of the two jobs, SPI II takes them from it.
    new = lambda n: bcd.card(";FILE".ljust(72) + n)
    old = run1401.run("update", [new("CP")] + deck[:32] + [new("HE")] + deck[32:-1] + [bcd.card(";ENDNEW")], {2: []})
    two = run1401.run("spi2", [bcd.card(x) for x in (";L       SCAN1", ";T       CP", ";T       HE", ";R")] + deck[-1:], {2: old["tapes"][2], 3: []})
    check("Symbolic Update and SPI II: two files of a master are two jobs", ((old["halts"], two["halts"]), [len(b) // 160 if b else "|" for b in two["tapes"][3]]),
          ((["END"], ["STOP1"]), [0, "|", 17, 15, "|", 8, "|", 1, "|", "|"]))
    console, left, n = mcp.run(two["tapes"][3], [make("OUTPT")] * 2)
    s = run1401.run("spo", [bcd.card("")] * 4, {2: left[0]})
    cards = [bcd.text(bcd.hashed(c) for c in k) for k, q in s["punched"] if q == "8/2" and any(k)]
    check("... MCP runs them, and the data cards COPY punches carry the master's numbers", [x[:20].rstrip() + x[72:] for x in cards[1:26]],
          [f"DATA CARD NUMBER {k}CP{k + 7:06d}" for k in range(1, 26)])


INJECT = [  # file, old, new
    ("spi1.s1401", "FULL     EQU  BUF+2719", "FULL     EQU  BUF+2559"),
    ("spi1.s1401", "WRITEC   CW   0   ", "WRITEC   SW   0   "),
    ("spi1.s1401", "BCE  E5,ERS,3", "BCE  E5,ERS,4"),
    ("spi1.s1401", "         A    K1,RECS\n         BEF", "         BEF"),
    ("spi2.s1401", "CLEAR    CS   1499\n         CS\n", "CLEAR    CS   1499\n"),
    ("spi2.s1401", "         MCW  KB,WRITET+2\n", ""),
    ("spi2.s1401", "         CW   410\n", ""),
    ("spo.s1401", "         SS   8\n", ""),
    ("spo.s1401", "         MZ   200,SPACE+1\n", ""),
    ("spo.s1401", "LASTC    MCW  K0,ERR\n         C    PA", "LASTC    C    PA"),
    ("update.s1401", "SEQ4+2\n", "SEQ4+3\n"),
    ("update.s1401", "         MZ   KSLASH,DIGITS+51 ", "         MZ   KSLASH,DIGITS+41 "),
    ("update.s1401", "         BCE  T1E,TRIES,0", "         BCE  T1E,TRIES,9"),
    ("label.s1401", "         BER  AGAIN\n", ""),
    ("main.rs", "if high && !first { ((x >> 4 & 3) * more as u8 + (y >> 4 & 3) + carry) & 3 }", "if high && !first { y >> 4 & 3 }"),
    ("main.rs", "if x & WM != 0 { self.unequal = true; break; }", "if x & WM != 0 { break; }"),
    ("main.rs", "if even && c == 0o20 { 0 } else { c }", "c"),
    ("main.rs", "let hi = self.b.wrapping_sub(100);", "let hi = self.b.wrapping_sub(99);"),
]


def inject():
    only = [int(x) for x in sys.argv[2:]] or range(1, len(INJECT) + 1)
    for k in only:
        name, old, new = INJECT[k - 1]
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ)
            if name == "main.rs":
                os.makedirs(os.path.join(tmp, "src"))
                shutil.copy(os.path.join(run1401.CRATE, "Cargo.toml"), tmp)
                src, f = os.path.join(run1401.CRATE, "src", name), os.path.join(tmp, "src", name)
                env["EMU1401"] = os.path.join(tmp, "target", "release", "emu1401")
            else:
                shutil.copytree(run1401.DECKS, os.path.join(tmp, "d"))
                src = f = os.path.join(tmp, "d", name)
                env["P1401_DECKS"] = os.path.join(tmp, "d")
            with open(src) as fh:
                s = fh.read()
            assert s.count(old) == 1, (k, s.count(old))
            with open(f, "w") as fh:
                fh.write(s.replace(old, new))
            if name == "main.rs":
                subprocess.run(["cargo", "build", "--release", "--quiet"], cwd=tmp, check=True)
            r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=env, capture_output=True, text=True)
            lost = [l[5:70] for l in r.stdout.split("\n") if l.startswith("FAIL")]
            print(f"  {k:2} {name:13} {len(lost)}: " + ("; ".join(lost[:3]) if lost or not r.stderr else "STOPS " + r.stderr.strip().split("\n")[-1][:90]), flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--inject"]:
        inject()
        sys.exit()
    for part in (machine, scenario, fuzz) + ((system,) if "--mcp" in sys.argv else ()):
        part()
    print("ALL TESTS PASSED" if not fails else f"{fails} TEST(S) FAILED")
    sys.exit(bool(fails))
