#!/usr/bin/env python3
"""show.py -- watch a program being compiled and assembled, step by step.

usage, from the emulator's emu folder (docs/tutorial.md):
    show.py PROGRAM.strap       the assembler's listing
    show.py JOB.cards           each FORTRAN program after every compiler
                                phase, then the assembler's listing

It runs our reconstructed compiler (strap/fortran4) and assembler
(strap/strap2) on this computer, the same ones run_job.py uses.
"""
import os
import sys

for up in ("../strap", "strap"):
    if os.path.isdir(os.path.join(up, "fortran4")):
        sys.path.insert(0, os.path.abspath(up))
        break
else:
    sys.exit("show.py: run this from the emulator's emu folder")

from fortran4 import deck                               # noqa: E402
from fortran4.common import CompileError                # noqa: E402
from strap2 import StrapError, compile_cards            # noqa: E402
from strap2.cards import deck_cards                     # noqa: E402
from strap2.listing import listing_of                   # noqa: E402

PHASES = [
    ("ph3", "PHASE 3, SYNTAX: each statement taken apart"),
    ("ph21", "PHASE 2-1, DATA GLEAN: names, types and storage"),
    ("ph22", "PHASE 2-2, EXPANSION: small steps for one accumulator"),
    ("ph23", "PHASE 2-3, INDEXING: every operand gets an address"),
    ("strap", "PHASE 1: assembly language"),
]


def title(text):
    print("\n=== %s ===" % text)


def listing(source):
    title("STRAP II: location, machine code, statement")
    p2 = compile_cards(deck_cards(source))
    print("\n".join(l.rstrip() for l in listing_of(p2, p2.p1.print_names).text().splitlines()))
    for number, text, *_ in p2.msg.items:
        print("MESSAGE %s: %s" % (number, text))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    source = open(path).read()
    if path.endswith(".strap"):
        listing(source)
        return
    # run_job.py takes "B JOB,NAME"; a real card has JOB in column 10.
    cards = ["B" + " " * 8 + l[1:].strip() if l[:2] == "B " else l
             for l in source.splitlines()]
    units = [(first, cs) for control, first, cs in deck.split_deck(cards)
             if control and "SUBTYPE,FORTRAN" in control]
    if not units:
        sys.exit("show.py: no T SUBTYPE,FORTRAN card in " + path)
    for first, cs in units:
        for unit in deck.compile_cards(cs, first):
            title("THE FORTRAN CARDS")
            print("\n".join(c.rstrip() for c in unit.cards))
            for name, text in PHASES:
                title(text)
                out = getattr(unit, name)
                print(out.rstrip() if isinstance(out, str) else "\n".join(map(str, out)))
            listing(unit.strap)


try:
    main()
except (CompileError, StrapError, OSError) as e:
    sys.exit("show.py: %s" % e)
