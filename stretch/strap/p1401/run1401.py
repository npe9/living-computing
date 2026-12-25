#!/usr/bin/env python3
"""run1401.py -- a program of decks/p1401 on the 1401 emulator (emu1401/), with
the cards, tapes, faults and operator of machine.py's Machine, and the same
record of the run (Machine.record()), so that the two can be compared.

    ./run1401.py PROGRAM CARDS... [-t UNIT=IN.tap] [-o UNIT=OUT.tap]
        PROGRAM: label spi1 spi2 spo update.  CARDS: job files as
        emu/run_job.py takes them, or "=TEXT" for one card in the 1401's
        punches.  Prints the paper, the punched cards and the stops.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE)]
from p1401 import asm1401, bcd, tape                                      # noqa: E402
from p1401.tape import MARK, Block                                        # noqa: E402

CRATE = os.path.join(STRETCH, "emu1401")
BINARY = os.path.join(CRATE, "target", "release", "emu1401")
DECKS = os.path.join(STRETCH, "decks", "p1401")
_programs = {}


def binary():
    """Built if a source is newer."""
    src = os.path.join(CRATE, "src", "main.rs")
    if os.environ.get("EMU1401"):
        return os.environ["EMU1401"]
    if not os.path.exists(BINARY) or os.path.getmtime(BINARY) < os.path.getmtime(src):
        subprocess.run(["cargo", "build", "--release", "--quiet"], cwd=CRATE, check=True)
    return BINARY


def program(name):
    path = name if name.endswith(".s1401") else os.path.join(DECKS, name + ".s1401")
    if path not in _programs:
        _programs[path] = asm1401.Program(path)
    return _programs[path]


def _oct(chars):
    return "".join("%02o" % c for c in chars)


def _blocks(blocks, prefix=""):
    return [prefix + "mark" if b is MARK else f"{prefix}rec {'e' if b.even else 'o'} {_oct(b)}" for b in blocks]


def run(name, cards, tapes=(), faults=(), operator=(), switch_a=True, extra=()):
    p = program(name)
    deck = p.deck()
    lines = ["cap 1000000", f"object {len(deck)}", f"switcha {int(switch_a)}"] + list(extra)
    lines += ["card " + "".join("%04o" % c for c in k) for k in deck + [list(c) for c in cards]]
    for u, blocks in dict(tapes).items():
        lines += [f"tape {u}"] + _blocks(blocks)
    lines += ["fault " + " ".join(str(x) for x in f) for f in faults]
    for todo in operator:
        todo = [a.split() for a in todo.split(";")] if isinstance(todo, str) else todo
        lines.append("operator " + ";".join(" ".join(str(x) for x in a[:2]) for a in todo))
        for a in todo:
            if a[0] == "mount" and len(a) > 2:
                lines += _blocks(a[2], "m")
    r = subprocess.run([binary()], input="\n".join(lines) + "\n", capture_output=True, text=True)
    if r.returncode == 2 or not r.stdout:
        raise RuntimeError(r.stderr)
    return parse(p, r.stdout, r.stderr)


def parse(p, out, err=""):
    names = {v: k for k, v in p.sym.items() if re.fullmatch(r"E?STOP\w*|[PTE]\d|T3S|END", k)}
    rec = {"paper": [], "punched": [], "read pockets": [], "halts": [], "removed": [], "tapes": {}, "unloaded": [],
           "steps": 0, "err": err}
    now = None
    for l in out.split("\n"):
        w = l.split(" ")
        codes = lambda s: [int(s[i:i + 2], 8) for i in range(0, len(s), 2)]
        if w[0] == "LINE":
            rec["paper"].append(("line", bcd.text(codes(w[1]))))
        elif w[0] == "CARRIAGE":
            rec["paper"].append(("carriage", bcd.ASCII[int(w[1], 8)]))
        elif w[0] == "PUNCH":
            rec["punched"].append(([int(w[2][i:i + 4], 8) for i in range(0, 320, 4)], w[1]))
        elif w[0] == "READ":
            rec["read pockets"].append(w[1])
        elif w[0] == "HALT":
            rec["halts"].append(names.get(int(w[1]), "halt at " + w[1]))
        elif w[0] in ("HANG", "CHECK", "UNSUPPORTED", "CAP"):
            rec["halts"].append(w[0] + ": " + l[len(w[0]) + 1:])
        elif w[0] == "STEPS":
            rec["steps"] = int(w[1])
        elif w[0] in ("TAPE", "REMOVED"):
            now = []
            if w[0] == "TAPE":
                rec["tapes"][int(w[1])] = now
                if w[2] == "unloaded":
                    rec["unloaded"].append(int(w[1]))
            else:
                rec["removed"].append(now)
        elif w[0] == "mark":
            now.append(MARK)
        elif w[0] in ("rec", "bad"):
            now.append(Block(codes(w[2]), even=w[1] == "e", bad=w[0] == "bad"))
        elif l and now is not None:
            rec["dump"] = l
    return rec


def main():
    args, cards, tapes, outs = sys.argv[2:], [], {}, {}
    while args:
        a = args.pop(0)
        if a in ("-t", "-o"):
            u, f = args.pop(0).split("=", 1)
            if a == "-t":
                tapes[int(u)] = tape.load(f) if f else []
            else:
                outs[int(u)] = f
        elif a[0] == "=":
            cards.append(bcd.card(a[1:]))
        else:
            from p1401 import mcp_offline
            cards += mcp_offline.deck(a)
    for u in outs:
        tapes.setdefault(u, [])
    r = run(sys.argv[1], cards, tapes)
    for k, x in r["paper"]:
        print(f"{'LINE     ' if k == 'line' else 'CARRIAGE '}{x.replace('^', ' ')}".rstrip())
    for c, q in r["punched"]:
        print(f"PUNCH {q:4} " + bcd.text(bcd.hashed(x) for x in c).rstrip())
    print("STOPS", " ".join(r["halts"]), f"({r['steps']} instructions of the 1401)")
    for u, f in outs.items():
        tape.save(f, r["tapes"][u])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main()
