#!/usr/bin/env python3
"""strap_job.py -- a STRAP II source deck as a job under MCP on the emulator, the
assembly done by the 7030 STRAP II and nothing on the host.

    ./strap_job.py DECK.strap [--compile] [--options NOLIST,NOPUNCH] [--data FILE]
                   [run_job.py's other arguments]
    ./strap_job.py --areas-to FILE        the type areas, for run_job.py --areas

A RECONSTRUCTION, 2026-12 (the areas; strap2_mcp.strap and scstrap0.strap say from
which pages).  Not IBM's code; none is known to survive.

The deck goes in as cards, laid out from its lines as in every use of a .strap file
(strap/strap2/cards.py: the name in columns 2-9, the statement from 10): a JOB
card, TYPE,COMPILGO,STRAP (--compile: TYPE,COMPILE,STRAP), the source, the data.
MCP rewrites nothing: it fetches the processor-control area PCSTRAP, loads
SCSTRAP0, and that brings in the assembler (docs/strap2_7030_pass2.md, "Under MCP").

The type areas (C22-6729 printed p.208, "Composition of STRAP II's binary deck"):
  PCSTRAP    the card naming SCSTRAP0; LIM,000042,(upper limit); IOD,TRACK, number 1
  SCSTRAP0   the bootstrap's binary cards
  SCSTRAP1   the core image: decks/strap2_7030.strap, strap2_7030_pass2.strap and
             strap2_mcp.strap, assembled; then the operation tables
  ))))))))   the dictionary's entry for TWS (fortran_system.py)
CHOSEN: no SCSTRAP2 (strap2_mcp.strap's header); the upper limit is BSS's.
"""
import functools
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(STRETCH, "strap")]
import run_job                                       # noqa: E402

MCP_SIDE = os.environ.get("STRAP2_MCP") or os.path.join(HERE, "strap2_mcp.strap")
BOOT = os.path.join(HERE, "scstrap0.strap")
ORIGIN, TABLES = 0o2000, 0o77570        # the program's and the tables' first words


@functools.lru_cache(None)
def program():
    """(words of SCSTRAP1, words of the program in it, the symbols)."""
    run_job.setup()
    import strap_asm
    from strap2 import join7030
    with open(MCP_SIDE) as fh:
        text = join7030.joined(fh.read(), end="MCPGO")
    prog = strap_asm.assemble(text, strap_asm.DEFAULT_ORIGIN_BITS)
    top = max(a for a in prog.words if a < TABLES) + 1
    last = max(prog.words) + 1
    low = prog.symtab["MVLE"] // 64
    assert min(prog.words) == ORIGIN and top <= TABLES and last <= low, (min(prog.words), top, last, low)
    words = [prog.words.get(a, 0) for a in [*range(ORIGIN, top), *range(TABLES, last)]]
    return words, top - ORIGIN, prog.symtab


def areas():
    import cards
    import fortran_system
    import iocd
    from strap2 import compile_cards
    from strap2.cards import deck_cards
    words, n, syms = program()
    with open(BOOT) as fh:
        src = fh.read()
    for name, v in (("SCAT", ORIGIN), ("SCN", n), ("TBAT", TABLES), ("TBN", len(words) - n),
                    ("SCGO", syms["MCPGO"] // 64)):
        assert syms["MCPGO"] % 64 == 0
        old = next(ln for ln in src.split("\n") if ln.startswith(name.ljust(8) + "SYN,"))
        src = src.replace(old, f"{name:<8s}SYN, {v}.0")
    p2 = compile_cards(deck_cards(src))
    assert not p2.msg.items and not p2.punch.unwritten, (p2.msg.items[:3], p2.punch.unwritten)
    boot = [w for c in p2.punch.images(clock=0) for w in fortran_system.card_words(c)]
    lim = "B        " + iocd.IOD_SUBFIELD_SEPARATOR.join(
        ["LIM", "000042", "%06o" % fortran_system.LIM[1]])
    tws = iocd.iod_card_text(name="TWS", iod_type="TRACK", exit_sym="MTOE", subfields=(),
                             ref_number=1, absolute_exit=syms["MTOE"] // 64)
    pc = [w for t in (" SCSTRAP0", lim, tws) for w in cards.card_words(t.ljust(80))]
    out = [("PCSTRAP ", pc), ("SCSTRAP0", boot), ("SCSTRAP1", words)]
    return {"areas": [[k, ["%016x" % w for w in ws]] for k, ws in out],
            "beyond": [["))))))))", 0o777777]]}


def job(path, compile_only=False, options="", data=None):
    """The job's cards as lines of text."""
    run_job.setup()
    from strap2.cards import deck_cards
    with open(path) as fh:
        src = deck_cards(fh.read())
    name = "".join(c for c in os.path.basename(path).rsplit(".", 1)[0].upper() if c.isalnum())[:8]
    out = ["B JOB," + name,
           "B TYPE," + ("COMPILE" if compile_only else "COMPILGO") + ",STRAP" + options]
    out += [c.upper().rstrip() for c in src]
    if data:
        with open(data) as fh:
            out += fh.read().split("\n")[:-1]
    return out


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        raise SystemExit(__doc__)
    if argv[0] == "--areas-to":
        with open(argv[1], "w") as fh:
            json.dump(areas(), fh)
        return 0
    path, rest = argv[0], argv[1:]
    compile_only = "--compile" in rest
    rest = [a for a in rest if a != "--compile"]
    opts = {"--options": "", "--data": None}
    for k in opts:
        if k in rest:
            i = rest.index(k)
            opts[k] = rest[i + 1]
            del rest[i:i + 2]
    with tempfile.TemporaryDirectory() as tmp:
        a, c = os.path.join(tmp, "areas.json"), os.path.join(tmp, "job.cards")
        with open(a, "w") as fh:
            json.dump(areas(), fh)
        with open(c, "w") as fh:
            fh.write("\n".join(job(path, compile_only, opts["--options"] and "," + opts["--options"],
                                   opts["--data"])) + "\n")
        sys.argv = ["run_job.py", "--areas", a] + rest + [c]
        return run_job.main()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
