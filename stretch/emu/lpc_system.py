"""lpc_system.py -- the compiling chain on MCP's system tape, for run_job.py
--chain: a TYPE,COMPILE or COMPILGO,FORTRAN job (and ,SMAC) run by the 7030's
own chain, LPC, processors, STRAP, LPC, BSS (docs/lpc.md).

Real 7030 programs: decks/lpc_7030.strap and decks/bss_7030.strap, both
RECONSTRUCTIONS.  STUBS (lpc_stub.strap), until the 7030's own exist: the
FORTRAN phases and SMAC copy their input; STRAP recognizes a source program by
the sum of its words and gives the cards the HOST compiled and assembled.  So a
job goes through every step, but THE TRANSLATION IS THE HOST'S, and run_job.py
says so.  A real processor takes a stub's place by --areas (its type-area name,
docs/lpc.md section 2).
"""
import functools
import os
import re

import fortran_job
import fortran_system as system

HERE = os.path.dirname(os.path.abspath(__file__))
PHASES = ("FTNPH3", "FTNPH21", "FTNPH22", "FTNPH23", "FTNPH1", "SMAC")
CHAINS = {"PCFORTRA": "LPC,STRAP,LPC,BSS", "PCSMAC  ": "LPC,STRAP,LPC"}     # C22-6729 p.7


@functools.lru_cache(None)
def deck(path, sub=()):
    """(the words of an absolute deck, {symbol: word address})."""
    import strap_asm
    from strap2 import compile_cards
    from strap2.cards import deck_cards
    src = system.text(path)
    for old, new in sub:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    p2 = compile_cards(deck_cards(src), strap_asm.DEFAULT_ORIGIN_BITS)
    assert not p2.msg.items and not p2.punch.unwritten, (p2.msg.items[:3], p2.punch.unwritten)
    return ([w for c in p2.punch.images(clock=0) for w in system.card_words(c)],
            lambda n: p2.val.symbol_value(p2.st.search(n))[0] // 64)


def iqs_sum(lines):
    """The stub STRAP's sum of a source program: its cards' IQS words."""
    import charsets
    total = 0
    for l in lines:
        b = bytes(charsets.IQS[c] for c in l.ljust(80)[:80])
        total += sum(int.from_bytes(b[i:i + 8], "big") for i in range(0, 80, 8))
    return total & (1 << 64) - 1


def programs(cards, reels):
    """[(source lines, binary cards)] of a job's subprograms, by the host."""
    from fortran4 import deck as f4deck
    from fortran4.common import CompileError
    from strap2.cards import deck_cards
    out, kind, cur = [], None, []
    free = lambda cs: "\n".join(c[1:] for c in cs) + "\n"    # without column 1, as .strap files are

    def flush():
        if kind == "FORTRAN":
            for first, cs in f4deck.programs(cur, 1):
                try:
                    out.append((cs, fortran_job.punch(f4deck.Unit(first, cs).strap)))
                except CompileError:
                    pass                # the stub STRAP will not know it
        elif kind == "STRAP" and cur:
            out.append((cur, fortran_job.punch(free(cur))))
        elif kind == "A1":              # an absolute program, as jobs/hello.strap
            import run_job
            # with its TYPE card, which job control passes over (listing p.397
            # l.16, YPPDKS; p.387 l.23) before it looks for LIM
            out.append((cur, run_job.strap_text(free(cur))))
        elif kind == "FIOD":
            try:
                src = fortran_job.fiod(cur, reels, source=True)
            except fortran_job.Refused:
                return                  # the LPC says so itself
            out.append((deck_cards(src), fortran_job.punch(src)))
    for c in cards:
        if isinstance(c, str) and c[:1] == "T" and c[9:].startswith("SUBTYPE"):
            flush()
            kind, cur = (fortran_job.fields(c)[1][1:2] or [""])[0], []
        elif isinstance(c, str) and kind != "DATA":
            cur.append(c.rstrip())
    flush()
    return out


def areas(progs):
    """More type areas for PROSA_EXTRA: the chains, the LPC, the stubs."""
    import cards
    import iocd
    import prosa_dict
    from strap2.a8 import A8
    lpc, sym = deck(os.path.join(system.STRETCH, "decks", "lpc_7030.strap"))
    out = [["LPC     ", lpc]]
    lim = "B        " + iocd.IOD_SUBFIELD_SEPARATOR.join(["LIM", "%06o" % system.LIM[0], "%06o" % system.LIM[1]])
    tws = iocd.iod_card_text(name="TWS", iod_type="TRACK", exit_sym="TOE", subfields=(),
                             ref_number=1, absolute_exit=sym("TOE"))
    for area, names in CHAINS.items():
        chain = " " + names.replace(",", iocd.IOD_SUBFIELD_SEPARATOR)
        out.append([area, [w for t in (chain, lim, tws) for w in cards.card_words(t.ljust(80))]])
    stub = os.path.join(HERE, "lpc_stub.strap")
    on = (("ASTRAP  DD(BU,64), 0 ", "ASTRAP  DD(BU,64), (16)8000000000000000 "),)
    named = lambda n: (("PHNAME  DD(BU,64), (16)1010101010101010", "PHNAME  DD(BU,64), (16)%016X"
                        % int.from_bytes(bytes(A8[c] for c in n.ljust(8)), "big")),)
    out += [[n.ljust(8), deck(stub, named(n))[0]] for n in PHASES] + [["STRAP   ", deck(stub, on)[0]]]
    directory = []
    for k, (lines, binary) in enumerate(progs):
        name = "SB%06d" % k
        out.append([name, [w for c in binary for w in c]])
        directory += [iqs_sum(lines), prosa_dict.a6(name) << 16, len(binary) << 46]
    directory += [0] * 3
    assert len(directory) <= 510
    out.append(["STUBDIR ", directory])
    return [[n, ["%016x" % w for w in ws]] for n, ws in out]


@functools.lru_cache(None)
def real_areas():
    """The 7030's own processors as type areas: the five FORTRAN phases, SMAC
    being in the last (docs/fortran4_7030.md), and STRAP II, whose bootstrap
    (SCSTRAP0) goes by the name the LPC calls (docs/strap2_7030_pass2.md).
    ImportError when this tree has not got them."""
    import check_fortran4_7030_lib as phases
    import strap_job
    out = [[a.ljust(8), ["%016x" % w for c in phases.processor(p).punch.images(clock=0) for w in system.card_words(c)]]
           for p, a in phases.AREAS.items()]
    strap = dict(strap_job.areas()["areas"])
    return out + [["STRAP   ", strap["SCSTRAP0"]], ["SCSTRAP1", strap["SCSTRAP1"]]]


def chain_card(c):
    """A source job's card as it is punched for the 7030: Appendix F, but a
    B or T card's commas 0-3-8, as MCP takes them (strap/iocd.py)."""
    import iocd
    if c[:1] in "BT" and re.match(r"[BT].{8}\S", c.ljust(10)):
        return c.replace(",", iocd.IOD_SUBFIELD_SEPARATOR)
    return c
