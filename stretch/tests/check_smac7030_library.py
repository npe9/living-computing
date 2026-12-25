#!/usr/bin/env python3
"""check_smac7030_library.py -- the 7030 SMAC taking its generators from a
library's two type areas, TSMACONE and LSMACONE (C22-6728-1 pp.240-242), in
place of the table and the images that check_smac7030.py puts in its core.

>>> RECONSTRUCTIONS on both sides: strap/genlib.py writes the areas and
>>> decks/smac7030_shell.strap reads them.  $FETCH is a stand-in, a copy from
>>> core (docs/smac_7030.md). <<<

  A. C22-6678-1 p.47 through the whole MCP library: 78 generators in 3,181
     words, two of p.249's 2,045-word blocks with a record across the boundary,
     looked for in p.47's order and so backwards too.  Against smac.py.
  B. J28-6128's examples: four operations that share a generator, by SMYNONYM.
  C. The edge cases.  MLONGNAME has nine characters, which J28-6128 p.1 allows
     and a table entry's one word of IQS does not (C22-6728-1 pp.241, 249), so
     that statement goes to STRAP as it stands, though MLONGNAM is there.
  D. STRAP in logic: QGUB is right on a generator's second execution, so a
     generator is taken only once.
  E. The library after an update that renames, deletes, re-sorts and arranges:
     MRD is gone, MWAIT has a new name, and the records have moved.
  F. An entry whose record number is not in the library: code 24.

PROVEN DISCRIMINATING: the injections and their observed failure sets are in
tests/run_tests.sh beside this test's entry.
"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
import check_smac7030 as c                                   # noqa: E402
import genlib                                                # noqa: E402
import smac                                                  # noqa: E402


def without(lib, *ops):
    out = smac.Library()
    out.gens.update({op: g for op, g in lib.gens.items() if op not in ops})
    return out


def areas(lib, *more):
    a = genlib.Update({}).run(genlib.smac_change_deck(lib))
    if more:
        a = genlib.Update(a).run([genlib.hed_lib("LSMACONE")] + [genlib.control(m) for m in more])
    return a["TSMACONE"], a["LSMACONE"]


def main():
    edge = smac.Library()
    for op in ("MRD", "MEOJ", "MSCR", "MFETCH", "MABEX", "MEND", "MEDGE", "MLOOP", "MIN1",
               "MIN2", "MOUTER") + c.NEW_EDGE:
        edge.gens[op] = c.EDGE_LIB.gens[op]
    # an operation that is MLONGNAME's first eight letters
    edge.gens["MLONGNAM"] = c.EDGE_LIB.gens["MIN2"]
    whole = areas(c.MCP)
    crossing = 0
    at = 0
    for rec in genlib.read_library(whole[1]):
        crossing += at // 2045 != (at + len(rec)) // 2045
        at += 1 + len(rec)
    c.result(len(whole[1]) > 2045 and crossing == 1,
             f"A: the library is {len(whole[1])} words, with a record across the block boundary")

    after = without(c.MCP, "MRD", "MWAIT")
    after.gens["MHOLDON"] = c.MCP.gens["MWAIT"]
    moved = areas(c.MCP, "SMDELETE,MRD", "SMRENAME,MWAIT,MHOLDON", "SMUPDATE,MEND,1",
                  "SMUPDATE,MEOJ,2", "SMARANGE")
    e_in = ["         MRD,A", "         MWAIT,B", "         MHOLDON,C", "         MEOJ",
            "         MBSP,D", "         MEND,E"]
    broken = genlib.read_table(whole[0])
    # and once more with the library filled to a whole block, where only $FETCH's
    # END return can say so
    fill = -(len(whole[1]) + 1) % 2045
    for e in broken:
        if e.name == "MRD":
            e.record = 80
    full = genlib.write_table(broken), whole[1] + [fill] + [0] * fill
    for e in broken:
        if e.name == "MRD":
            e.record = 79
    broken = genlib.write_table(broken), whole[1]

    b_in, d_in = c.BUL_IN, c.F_IN
    want = {
        "A": smac.expand(c.MCP, "\n".join(c.P47)), "B": c.BUL_WANT,
        "C": smac.expand(edge, "\n".join(c.EDGE_IN)), "D": c.F_WANT,
        "E": ["         MRD,A", "         MWAIT,B", "         B,$MCP", "         ,$WAIT",
              "         ,C", "         B,$MCP", "         ,$EOJ", "         B,$MCP",
              "         ,$BSP", "         ,D", "         END,E"],
    }
    jobs = {"A": (c.P47, whole), "B": (b_in, areas(c.BUL)), "C": (c.EDGE_IN, areas(edge)),
            "D": (d_in, areas(c.F_LIB)), "E": (e_in, moved)}
    what = {"A": "C22-6678-1 p.47", "B": "J28-6128's examples, hand-written cards",
            "C": "the edge cases against smac.py", "D": "STRAP in logic, hand-written cards",
            "E": "an updated library, hand-written cards"}
    none = smac.Library()
    c.result(smac.expand(after, "\n".join(e_in)) == want["E"], "E: smac.py gives the same cards")
    with tempfile.TemporaryDirectory() as tmp:
        def go(k):
            cards, a = jobs[k]
            return c.run_7030(f"StretchSmacLib{k}Tb", none, cards, len(want[k]) + 5, tmp, None, a)
        first = go("A")                 # it may have to recompile mkStretchCore
        with ThreadPoolExecutor(2) as ex:
            res = dict(zip("BCDE", ex.map(go, "BCDE")))
        res["A"] = first
        for k in "ABCDE":
            h, qe, got, note = res[k]
            c.result(h == "HALT" and qe == 0, f"{k}: {what[k]} ends with QERR {qe} ({h})")
            c.compare(f"{k}: {what[k]}, from TSMACONE and LSMACONE", got, want[k], note)
        for k, a in (("F", broken), ("F2", full)):
            h, qe, got, note = c.run_7030(f"StretchSmacLib{k}Tb", none, ["         MRD,A"], 5,
                                          tmp, None, a)
            c.result(h == "HALT" and qe == 24,
                     f"{k}: a record past the library halts with 24 (got {qe}, {h})")
    print("ALL CHECKS PASSED" if not c.fails else f"{c.fails} CHECK(S) FAILED")
    return 1 if c.fails else 0


sys.exit(main())
