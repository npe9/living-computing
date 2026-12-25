"""fortran_system.py -- the type areas a GO,FORTRAN job needs on MCP's system
tape, for run_job.py (strap/prosa_dict.py's PROSA_EXTRA).

RECONSTRUCTION, every one: no listing of any of them exists.  C22-6728-1
printed p.96 puts the system's type areas on the master tape.
  BSS       decks/bss_7030.strap with its MCP side on (its header, THE MCP SIDE)
  PCBSS     the processor-control area: the link's name; the chain's LIM card
            and TWS's IOD (C22-6728-1 p.208)
  LBxxxxxx  the library's subprograms, one area each, named by the first
            entry point (docs/bss_loader_spec.md G7), and LBDIRECT, their
            directory (bss_7030.strap M5)
  ))))))))  the dictionary's last, dummy entry, "rounded up to the nearest
            track address" past PROSA (C22-6728-1 p.235); TWS begins there.  Its
            size is CHOSEN the largest the field holds.
"""
import functools
import os

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(HERE)
BSS_AT = 0o1000             # CHOSEN: BSS low, so that it is under its table (M1)
LIM = (0o41, 0o214471)      # CHOSEN: to 18 words + 1 under S MCP, 214514: TWS's tables (M7)


def text(path):
    with open(path) as fh:
        return fh.read()


def card_words(cols):
    bits = 0
    for c in cols:
        bits = bits << 12 | c & 0o7777
    return [bits >> 64 * (14 - i) & (1 << 64) - 1 for i in range(15)]


@functools.lru_cache(None)
def bss():
    """(the words of the BSS area, the address of its table of exits)."""
    import strap_asm
    from strap2 import compile_cards
    from strap2.cards import deck_cards
    src = text(os.path.join(STRETCH, "decks", "bss_7030.strap"))
    for old, new in (("BSSORG  SYN, (8)200000.0", "BSSORG  SYN, (8)%o.0" % BSS_AT),
                     ("SPRSW   DD(BU,64), 0\n", "SPRSW   DD(BU,64), (16)8000000000000000\n"),
                     ("MCPSW   DD(BU,64), 0\n", "MCPSW   DD(BU,64), (16)8000000000000000\n")):
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    p2 = compile_cards(deck_cards(src), strap_asm.DEFAULT_ORIGIN_BITS)
    assert not p2.msg.items and not p2.punch.unwritten, (p2.msg.items[:3], p2.punch.unwritten)
    at = p2.val.symbol_value(p2.st.search("TOE"))[0] // 64
    return [w for c in p2.punch.images(clock=0) for w in card_words(c)], at


def pc_area():
    import cards
    import iocd
    lim = "B        " + iocd.IOD_SUBFIELD_SEPARATOR.join(["LIM", "%06o" % LIM[0], "%06o" % LIM[1]])
    tws = iocd.iod_card_text(name="TWS", iod_type="TRACK", exit_sym="TOE", subfields=(),
                             ref_number=1, absolute_exit=bss()[1])
    return [w for t in (" BSS", lim, tws) for w in cards.card_words(t.ljust(80))]


def areas(library):
    """PROSA_EXTRA for `library`: [(entry names, cards as 15 words each)]."""
    import prosa_dict
    import strap2.a8
    out = [("BSS     ", bss()[0]), ("PCBSS   ", pc_area())]
    directory = []
    for k, (names, deck) in enumerate(library, 1):
        area = "LB" + names[0].ljust(6)[:6]
        out.append((area, [w for c in deck for w in c]))
        for n in names:
            a8 = 0
            for ch in n.ljust(6)[:6]:
                a8 = a8 << 8 | strap2.a8.A8[ch]
            directory += [a8 << 16, k << 46 | len(deck) << 18, prosa_dict.a6(area) << 16]
    directory.append(0)
    assert len(directory) <= 510, "LBDIRECT is larger than BSS's buffer"
    out.append(("LBDIRECT", directory))
    return {"areas": [[n, ["%016x" % w for w in ws]] for n, ws in out],
            "beyond": [["))))))))", 0o777777]]}


def example4():
    """C28-6379-0 p.17's Example 4 as tests/check_bss_mcp_go.py has it: stubs
    of its printed sizes.  (the library, the job's cards)."""
    import check_bss_example4 as ex4
    import check_bss_mcp_go as go
    lib = [([e for e, _w in ex4.LIB[n][0]], [card_words(c) for c in ex4.punch(ex4.stub_source(*ex4.LIB[n]))])
           for n in ex4.LIB]
    deck = [card_words(c) for s in go.go_subs() for c in ex4.punch(ex4.stub_source(*s))]
    deck += [card_words(c) for c in ex4.punch(["        PUNREL", "        FEND"])]
    return lib, deck
