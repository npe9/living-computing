#!/usr/bin/env python3
"""check_smac7030_strap2.py -- SMAC to STRAP II, end to end: the 7030 SMAC
(decks/smac7030_shell.strap), its generators from a TSMACONE and LSMACONE pair,
expands a program; the host STRAP II (strap/strap2) assembles the cards as they
come out of its core; and the words are compared with the machine code
C22-6678-1 printed p.48 shows (STRAP II, VERSION 03/15/64).

>>> SMAC and STRAP II are RECONSTRUCTIONS.  p.48's codes are IBM's. <<<

  A. C22-6678-1 p.47, IBM's own SMAC program (decks/mcpref_example1.smac).
     Nothing is mended between the two programs: "MESG 1" keeps its blank,
     STRAP II numbers SUEJEAN from the IOD card, and the origin is its own.
     The JOB, TYPE and SUBTYPE cards are dropped, as MCP and the processor read
     them (p.7; C22-6751 p.28).  p.47 prints no code, so its words are compared
     with p.48's for the same pseudo-operations, as in
     check_smac_mcpref_example1.py, whose rows are used.
  B. p.48's own program with its calling sequences written as macros
     (decks/smac_mcpref_example2.smac, not IBM's source): every code p.48 prints,
     and every symbol.  The one row that differs is p.48's LVE, line 5, a
     recorded disagreement of the assembler's (verify_mcpref_example2_listing.py).

PROVEN DISCRIMINATING: the injections and their observed failure sets are in
tests/run_tests.sh beside this test's entry.
"""
import ast
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
import check_smac7030 as c                                   # noqa: E402
import genlib                                                # noqa: E402
import smac                                                  # noqa: E402
import strap_asm                                             # noqa: E402
from listing_oracle import check_rows, render                # noqa: E402
from strap2 import compile_cards                             # noqa: E402


def tables(script):
    """ROWS and SYMBOLS as the page's own checker has them."""
    env = {"MCP": "000040.10 00"}
    for node in ast.parse(open(os.path.join(HERE, script)).read()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("ROWS", "SYMBOLS"):
            env[node.targets[0].id] = eval(compile(ast.Expression(node.value), script, "eval"), env)
    return env["ROWS"], env["SYMBOLS"]


def source(name):
    lines = open(os.path.join(HERE, "..", "decks", name)).read().splitlines()
    return [x.rstrip() for x in lines if not x.startswith("!")]


def assemble(cards):
    """The host STRAP II on card images.  (program, what it complained of)."""
    p2 = compile_cards(cards)
    st, symtab = p2.st, strap_asm.SymTab()
    for name in st.sorted_names():
        f = st.dictionary[name]
        if st.get(f, "ZST26"):
            symtab[name] = st.get(f, "ZVALB") + st.get(f, "ZVALI")
    prog = strap_asm.AssembledProgram(p2.image.words, symtab, p2.end_pc,
                                      p2.image.reservations, p2.image.skips)
    return prog, [m[:2] for m in p2.msg.items] + sorted(p2.comrec_errors())


def main():
    a = genlib.Update({}).run(genlib.smac_change_deck(c.MCP))
    areas = a["TSMACONE"], a["LSMACONE"]
    with tempfile.TemporaryDirectory() as tmp:
        for k, deck, script, n in (
                ("A", "mcpref_example1.smac", "check_smac_mcpref_example1.py", 19),
                ("B", "smac_mcpref_example2.smac", "verify_mcpref_example2_listing.py", 60)):
            cards = source(deck)
            want = smac.expand(c.MCP, "\n".join(cards))
            h, qe, got, note = c.run_7030(f"StretchSmacStrap{k}Tb", smac.Library(), cards,
                                          len(want) + 5, tmp, None, areas)
            c.result(h == "HALT" and qe == 0, f"{k}: the 7030 SMAC ends with QERR {qe} ({h})")
            c.compare(f"{k}: its cards against smac.py", got, want, note)
            if not got:
                continue
            mcps = ("JOB", "TYPE", "SUBTYPE")
            kept = [x for x in got if not (x[0] in "BT" and x[9:].split(",")[0] in mcps)]
            c.result(len(got) - len(kept) == (3 if k == "A" else 0),
                     f"{k}: {len(got) - len(kept)} of MCP's cards dropped")
            prog, said = assemble(kept)
            c.result(not said, f"{k}: STRAP II has nothing to say of them {said}")
            rows, symbols = tables(script)
            c.result(len(rows) == n, f"{k}: {len(rows)} rows of p.48's code")
            c.fails += check_rows(prog, rows, symbols, label=f"{k}: ")
            if k == "B":
                lve = render(prog, "000042.00", "000055.01 80")
                c.result(lve == "000055.01 B0", f"B: line 5, LVE: {lve}, where p.48 prints 80 "
                                                "(recorded, unexplained)")
    print("ALL CHECKS PASSED" if not c.fails else f"{c.fails} CHECK(S) FAILED")
    return 1 if c.fails else 0


sys.exit(main())
