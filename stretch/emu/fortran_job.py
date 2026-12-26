"""fortran_job.py -- a FORTRAN job deck (B TYPE,COMPILGO,FORTRAN) made into the
GO,FORTRAN deck MCP and BSS take, and the library BSS fetches from.

>>> THE COMPILE STEP RUNS ON THE HOST.  On the machine it was a chain of
>>> processors, LPC, STRAP II, LPC, BSS (C22-6729 p.7).  Of those, only
>>> STRAP II and a reconstructed BSS exist here as 7030 programs; the FORTRAN
>>> phases are strap/fortran4, in Python.  So the job enters MCP at GO, with
>>> the deck a COMPILE run would have punched, and BSS, MCP's loader and the
>>> program run on the emulated machine. <<<

THE DECKS (C22-6751 pp.28-30, Chapter 12, read in the page images).  Source: T
SUBTYPE cards before the FIOD deck (first), each subprogram and the data.  GO,
Example 4: "B IOD" cards, "Binary deck produced by IOD compilation", the binary
subprograms, the FORTRAN branch card, the data.
FROM AN IOD CARD (pp.25-27): the name's digits are u; "an I-O reference number
equal to its relative placement in the IOD-deck excluding pseudo-IOD's"; the
exit field deleted; $READER, $PUNCH, $PRINTER are pseudo-IODs and do not go to
MCP; a name beginning with a letter gets a K before it and is not IOCS's.  A
REEL card gets its IOD's reference number (C22-6678-1 p.10).
CHOSEN: the IOD deck's contents (iocs_mcp.strap); 8 files of a kind; a tape
IOD is a decimal one, because the library has no binary tape; how the library
is cut into decks (LIBRARY).
REFUSED, loudly: SUBTYPE,A1 (SMAC), a non-system PRINTER IOD, a tape IOD named
with a B (binary), anything this file does not know.
"""
import functools
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(HERE)
LIBDIR = os.path.join(STRETCH, "decks", "fortran_lib")
DEVICES = {"$READER": 1, "$PUNCH": 2, "$PRINTER": 3}
MOST = 8                    # files of a kind (iocs_mcp.strap)
ALL_DISK = (1 << 17) - 1    # a DISK IOD with no number: MCP judges its arcs
IOENT = ("IOWS IOWI IOWE IORS IORI IORE IOBWS IOBWI IOBWE IOBRS IOBRI IOBRE IOREW IOEFL IOBSP "
         "FIRET FISTP FLIBER FIOINI").split()
IOCS = ["iocs_fmt", "iocs_out", "iocs_in", "iocs_bin", "iocs_scr", "iocs_tape", "iocs_unit", "stop"]
# (entry points, fragments, STRAP lines before them)
LIBRARY = [
    (IOENT, IOCS, "@iocs_mcp"), (["FISIP"], ["init"], """
FISIP   SX, $15, FISPSV
        CNOP
        LVI, $15, $+1.0
        B, FISIPM                       !the mask (init.strap)
        CNOP
        LVI, $15, $+1.0
        B, FIOINI                       !IOCS's tables
        LV, $15, FISPSV                 !the return; init's refill stays
        B, 0.0($15)
        CNOP
FISPSV  XW, 0, 0, 0
"""),
    (["SIN", "COS"], ["sincos"], ""), (["ALOG"], ["alog"], ""), (["EXP"], ["exp"], ""),
    (["TANH"], ["exp", "tanh"], ""), (["ATAN"], ["atan"], ""), (["FREQ"], ["freq"], ""),
    (["BOOL"], ["bool"], ""), (["XPII", "XPRI", "XPRR"], ["alog", "exp", "power"], ""),
]


class Refused(Exception):
    pass


def subprogram(names, text):
    """STRAP II text of one relocatable library subprogram.  An entry's label
    gets a Q, because the ENTER card's name is a symbol of the assembly too; a
    routine of another deck is reached through the transfer vector."""
    code = "\n".join(l.split("!")[0] for l in text.split("\n"))
    calls = [n for n in ("FLIBER", "FIOD", "FIOINI")
             if n not in names and re.search(r"(?<![A-Z0-9$])%s(?![A-Z0-9])" % n, code)]
    out = []
    for l in text.split("\n"):
        c, _, _note = l.partition("!")
        for n in names:
            c = re.sub(r"(?<![A-Z0-9$])%s(?![A-Z0-9])" % n, n + "Q", c)
        m = re.match(r"([A-Z][A-Z0-9]*)( +)(\S.*)", c)
        out.append("%-8s%s" % (m[1], m[3]) if m else c)     # the name keeps columns 1-8
    src = ["        PUNREL", "        PUNFPC, LASTWRD, 0"]
    src += ["%-8sENTER, %sQ" % (n, n) for n in names]
    src += ["        XW, 0, %d" % len(calls)]
    src += ["%-8s(A=)DD(BU,64,8),%-8s=" % (n, n) for n in calls]
    return "\n".join(src + out + ["        CNOP", "LASTWRD SYN, $", "        END"]) + "\n"


def punch(strap):
    """The binary cards of a relocatable deck, 15 words each."""
    from fortran4 import assembly
    from fortran_system import card_words
    return [card_words(c) for c in assembly.assemble(strap).punch.images(clock=0)]


def iod_deck(*files):
    """The "binary deck produced by IOD compilation"."""
    return punch(iod_source(*files))


def iod_source(disk=(), tape=(), pseudo=()):
    """Its STRAP II source, as decks/lpc_7030.strap writes it too (CHOSEN: iocs_mcp.strap).
    disk: (u, reference number, arcs); tape: (u, reference); pseudo: (u, device)."""
    from fortran4.common import int_word
    xw = lambda n: abs(n) << 46 | (n < 0) << 39         # n.0, an index word's value
    ref, tab, at = [], [xw(len(disk))], 0
    for u, r, n in disk:
        ref += [xw(at + n), xw(-at), xw(r), 0]
        tab += [int_word(u), xw(at), xw(n)] + [0] * 5
        at += n
    rows = ref + [0] * (4 * MOST - len(ref)) + tab + [0] * (1 + 8 * MOST - len(tab))
    for t in (tape, pseudo):
        rows += [xw(len(t))] + [w for u, r in t for w in (int_word(u), xw(r))] + [0] * 2 * (MOST - len(t))
    return "\n".join(
        ["        PUNREL", "        PUNFPC, LASTWRD, 0", "FIOD    ENTER, FIODQ", "        XW, 0, 0",
         "FIODQ   LVI, $1, FIODTB", "        B, 0.0($15)", "        CNOP"]
        + ["%-8sDD(BU,64,8), (8)%022o" % ("" if k else "FIODTB", w) for k, w in enumerate([xw(len(rows))] + rows)]
        + ["        CNOP", "LASTWRD SYN, $", "        END"]) + "\n"


def frag(path):
    with open(path) as fh:
        return fh.read()


@functools.lru_cache(None)
def library():
    """[(entry points, cards)] for fortran_system.areas."""
    out = []
    for names, frags, own in LIBRARY:
        parts = [frag(os.path.join(LIBDIR, f + ".strap")) for f in frags]
        if own.startswith("@"):
            own = frag(os.path.join(HERE, own[1:] + ".strap"))
        if names == ["FISIP"]:
            parts = [re.sub(r"(?m)^FISIP  ", "FISIPM ", p) for p in parts]
        out.append((names, punch(subprogram(names, "\n".join([own] + parts)))))
    return out + [(["FIOD"], iod_deck())]


# ---- the job deck ------------------------------------------------------------
def fields(card):
    """A B or T card's (name field, statement's subfields)."""
    return card[1:9].strip(), [f.strip() for f in re.split(r"[,\\]", card[9:72].strip())]


def fiod(cards, reels, source=False):
    """The FIOD subprogram: (the IOD and REEL cards as text, its binary deck);
    or its STRAP II source alone."""
    import iocd
    out, disk, tape, pseudo, ref, last = [], [], [], [], 0, None
    for c in cards:
        name, f = fields(c)
        if not c.strip() or c[:1] != "B" and f[0] == "END":
            continue
        if f[0] == "REEL" and last == "TAPE":
            out.append(iocd.reel_card_text([reels.get(r, r) for r in f[1:]], ref))
            continue
        if f[0] != "IOD" or len(f) < 2:
            raise Refused("not an IOD or a REEL card in the FIOD deck: %r" % c.rstrip())
        last, kind = f[1], f[1]
        u = re.fullmatch(r"(\d+)([BD]?)", name)
        if kind in DEVICES:
            if not u or u[2] == "B":
                raise Refused("a pseudo-IOD's name is u or uD (C22-6751 p.25): %r" % c.rstrip())
            pseudo.append((int(u[1]), DEVICES[kind]))
            continue
        if kind not in iocd.IOD_TYPES:
            raise Refused("IOD type %s: %r" % (kind, c.rstrip()))
        ref += 1
        if u and kind == "DISK":
            disk.append((int(u[1]), ref, int(f[4]) if len(f) > 4 and f[4] else ALL_DISK))
        elif u and kind == "TAPE" and u[2] != "B":
            tape.append((int(u[1]), ref))
        elif u:
            raise Refused("the library has no routine for a FORTRAN unit like %r" % c.rstrip())
        out.append(iocd.iod_card_text(name if u else "K" + name, kind, "", f[3:], ref_number=ref))
    if max(len(disk), len(tape), len(pseudo)) > MOST:
        raise Refused("more than %d IODs of a kind (CHOSEN limit, iocs_mcp.strap)" % MOST)
    if source:
        return iod_source(disk, tape, pseudo)
    return out, iod_deck(disk, tape, pseudo)


def compile_job(cards, reels=None, say=print):
    """cards: a job's cards after its TYPE card, each a string or (binary) 15
    words.  Returns the GO deck after ITS TYPE card, 15 words a card."""
    from fortran4 import deck as f4deck
    from fortran4.common import CompileError
    from fortran_system import card_words
    import cards as cards_py
    import check_bss_example4 as ex4
    parts, cur = [], None
    for c in cards:
        if isinstance(c, str) and c[:1] == "T" and c[1:9].strip() == "" and c[9:].startswith("SUBTYPE"):
            cur = (fields(c)[1][1:2] or [""])[0]
            parts.append((cur, []))
        elif cur is None:
            raise Refused("a card before the first SUBTYPE card (C22-6751 p.28): %r" % (c,))
        else:
            parts[-1][1].append(c)
    iods, decks, data, names = [], [], None, []
    for k, (kind, cs) in enumerate(parts):
        if data is not None:
            raise Refused("SUBTYPE,%s after SUBTYPE,DATA (C22-6751 p.29)" % kind)
        if kind == "DATA":
            data = cs
            continue
        if kind != "BIN" and not all(isinstance(c, str) for c in cs):
            raise Refused("a binary card in a SUBTYPE,%s deck" % kind)
        if kind == "FIOD":
            if k:
                raise Refused("the IOD subprogram must be the first (C22-6751 p.28)")
            iods, d = fiod(cs, reels or {})
            decks += d
        elif kind == "FORTRAN":
            try:
                units = f4deck.compile_cards(cs)
            except CompileError as e:
                raise Refused("subprogram deck %d: %s" % (k + 1, e))
            names += [u.name for u in units]
            for u in units:
                decks += punch(u.strap)
        elif kind == "STRAP":
            names.append("(STRAP)")
            decks += punch("\n".join(cs) + "\n")
        elif kind == "BIN":
            decks += cs
        else:
            raise Refused("SUBTYPE,%s is not done here" % kind)
    say("HOST     compiled ON THE HOST, not on the 7030 (strap/fortran4, strap/strap2): %s"
        % (", ".join(names) or "nothing"))
    say("HOST     the job enters MCP as TYPE,GO,FORTRAN: %d IOD and REEL cards, %d binary cards, %d data cards"
        % (len(iods), len(decks), len(data or ())))
    punched = lambda c: list(cards_py.card_words(c.rstrip()[:80])) if isinstance(c, str) else c
    branch = [card_words(c) for c in ex4.punch(["        PUNREL", "        FEND"])]
    return [punched(c) for c in iods] + decks + branch + [punched(c) for c in data or []]


def jobs(cards, reels=None, say=print):
    """Every COMPILGO,FORTRAN job of a deck compiled, the rest as it is.
    Returns (cards, how many were compiled).  When the last job is one of them
    a JOB card goes after it: "Job boundaries are determined by a card with a B
    in column 1 and either a COMD or a JOB" (C22-6678-1 p.40), and without one
    a program that reads to the end of its data gets cards left in MCP's
    buffers (measured, 1 to 35 data cards, and after p.38's COMD,EOF too)."""
    out, k, n = [], 0, 0
    typ = lambda c: fields(c)[1] if isinstance(c, str) and re.match(r"B\s+TYPE\b", c) else []
    laid = lambda c: "B" + " " * 8 + c[1:].strip() if isinstance(c, str) and re.match(r"B\s+(TYPE|JOB)\b", c) else c
    cards = [laid(c) for c in cards]
    while k < len(cards):
        t = typ(cards[k])
        if t[2:3] == ["FORTRAN"] and t[1] != "GO":
            if t[1] != "COMPILGO":
                raise Refused("TYPE,%s,FORTRAN: only COMPILGO and GO are done here" % t[1])
            e = k + 1
            while e < len(cards) and not (isinstance(cards[e], str) and re.match(r"B\s+JOB\b", cards[e])):
                e += 1
            out += ["B        " + ",".join(["TYPE", "GO"] + t[2:])] + compile_job(cards[k + 1:e], reels, say)
            k, n = e, n + 1
            if k == len(cards):
                out.append("B        JOB,LASTCARD")
                say("OPERATOR (ours): a JOB card after the last job, which marks the end of its data")
        else:
            out.append(cards[k])
            k += 1
    return out, n
