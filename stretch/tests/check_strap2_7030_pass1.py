#!/usr/bin/env python3
"""check_strap2_7030_pass1.py -- the acceptance for the 7030 STRAP II's Pass 1
(docs/strap2_7030.md, "Acceptance" item 3): whole decks go through PASS1 in
decks/strap2_7030.strap, and the unit file, the symbol table and the message
list it leaves are compared with the host STRAP II's (strap/strap2/pass1.py),
run on the same cards.

WHAT IS COMPARED, a deck.
  units   how many; each one's control word (Fig. 15); its seven fixed words,
          whole; its coded area and print image, bit for bit; the end-of-file
          control word.  The host's unit is first turned into the one the
          deck should make (class Want): each step of that is a PINNED
          difference, named, and counted in the output.  Nothing else may
          differ.  The mode bits of ZIOTPT (VFL bits 51 and 53, floating bit
          18) are masked on both sides: DECODE's on the 7030 (4b-ii).
  table   the dictionary's entries in order (arguments, and which vle each
          locates); each S vle in order: its name's rest and the 349 bits of
          its function, every pointer replaced by the coded expression, the
          dimensions or the vle it locates; and $00 last, which the host does
          not enter.  "raw": the vle table is also equal as memory, address
          for address, which it is unless the deck has a DR with a name, a
          SYN with a symbolic dds, or a tail of over four characters.
  list    the messages, by unit and number, but the PINNED ones the host
          does not give (41, 46, 58, 59, 111).
The expressions are walked by this file's own reader (expr_end), not VALUE.

NOT compared by it: what the host refuses (it raises on a serious error,
where the deck goes on); check_strap2_7030_main12.py has those.

RUN.  Without arguments, the four decks of SUITE, by tests/run_program.sh
(on the emulator: stretch/emu/with_emu.sh check_strap2_7030_pass1.py).
    check_strap2_7030_pass1.py --all [-v]         every deck in decks/
    check_strap2_7030_pass1.py [-v] DECK.strap... these
run stretch/emu's binary itself (cargo build --release there first), with the
deck assembled once; -v prints each deck that differs.  Run from
stretch/tests with PYTHONDONTWRITEBYTECODE=1.

MEASURED 2026-12-24, on the emulator (NOT YET RUN ON THE BLUESPEC MODEL).  The
suite's four decks: 216 units, 0.93M instructions.  --all, every deck in
decks/ (903: 902 whole, and the 7030 STRAP II's own source in 7 pieces):
  902 whole decks: 894 match, 765 of them with the vle table equal as memory;
    0.26G instructions, the most 5.8M (bss_7030.strap).
  the deck's own source: 7 of 7 pieces match, 8,585 units, 39M instructions.
  7 halt 19, a dds field only VALUE can evaluate (step 5): mcp_bootstrap p45,
    p152, p263, problem_2_1, 2_9, 4_6_method3, 4_6_method3_n5.
  1 differs: op_ad_indicators.strap writes CMI0000, this project's order.  IBM
    prints CM0000I (C28-6129 App. C), and the 7030 table holds only printed
    names, so the deck gives message 1 (docs/strap2_7030.md, 4a-ii).
Its injections are with check_strap2_7030_main12.py's, in that file's header.
"""
import collections
import glob
import hashlib
import os
import pickle
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(STRETCH, "strap"))
sys.path.insert(0, HERE)
import strap_asm                                    # noqa: E402
import strap2                                       # noqa: E402
from strap2 import optab7030 as O                   # noqa: E402
from strap2 import optable as T                     # noqa: E402
from strap2 import pass1 as P                       # noqa: E402
from strap2 import symtab as S                      # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2.a8 import A8                            # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from check_strap2_7030 import BSV, card, iqs_words  # noqa: E402
from check_strap2_7030_main6 import code_of         # noqa: E402
from check_strap2_7030_main7 import host_entries    # noqa: E402
import printed_ops                                  # noqa: E402

DECK = os.environ.get("STRAP2_7030_DECK", os.path.join(STRETCH, "decks", "strap2_7030.strap"))
MODULE = "StretchStrap2x7030Pass1Tb" + os.environ.get("STRAP2_7030_TAG", "")

# The driver, and the areas it gives PASS1 (word addresses): the cards, the
# vle table, the dictionary, the units.  98,304 words are installed.
CARDS, VLEA, DICTA, DICTL, UNITA, UNITL = 34200, 48500, 60000, 62050, 62100, 98300
DRIVER = f"""START   LV, $9, KUNIT
        SV, $9, IUFWA
        LV, $9, KUNLM
        SV, $9, IUFLM
        LV, $9, KDICT
        SV, $9, ISYMBA
        LV, $9, KDLIM
        SV, $9, ISYMLM
        LV, $9, KVLE
        SV, $9, IVLEA
        SIC, P1LK
        B, PASS1
        LI(BU,24), 1
        ST(BU,24), DONE
        BEW, $
        CNOP
DONE    DD(BU,64), 0
KUNIT   XW, {UNITA}.0, 0, 0
KUNLM   XW, {UNITL}.0, 0, 0
KDICT   XW, {DICTA}.0, 0, 0
KDLIM   XW, {DICTL}.0, 0, 0
KVLE    XW, {VLEA}.0, 0, 0
"""
# The suite's run (run_program.sh) has its cards and areas after the driver,
# and the cells a comparison reads copied beside them, so one short dump holds
# everything.
CELLS = [("DONE", 1), ("UNITC", 1), ("AUVTAB", 1), ("SYMCB", 4), ("ERRFWA", 1), ("ERRC", 1),
         ("IBUFFW", 1), ("ERRL", 24)]
SNAPW = sum(n for _c, n in CELLS)
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


# ---- the run ----------------------------------------------------------------
def with_driver():
    src = open(DECK).read()
    end = "        END\n"
    assert src.endswith(end)
    return src[:-len(end)] + DRIVER + "        END, START\n"


class Image:
    """The deck and the driver, assembled once by the host STRAP II (kept in a
    file by the source's digest: the assembly takes seconds, a run none)."""

    def __init__(self):
        self.at = Layout(VLEA, DICTA, UNITA)
        text = with_driver()
        key = hashlib.sha1(text.encode()).hexdigest()
        keep = os.path.join(tempfile.gettempdir(), f"strap2_7030_pass1_{key}.pkl")
        if os.path.exists(keep):
            with open(keep, "rb") as fh:
                self.words, self.start, self.sym = pickle.load(fh)
            return
        p2 = strap2.compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
        self.words, self.start = dict(p2.image.words), p2.end_pc
        self.sym = {n: p2.val.symbol_value(p2.st.search(n))[0] for n in p2.st.sorted_names()}
        with open(keep, "wb") as fh:
            pickle.dump((self.words, self.start, self.sym), fh)

    def word(self, n):
        return self.sym[n] // 64


def pad(cards):
    return [c.upper().ljust(80)[:80] for c in cards]


class Memory:
    def __init__(self, words):
        self.w = words

    def get(self, at, n):
        if not n:
            return 0
        w0, b0 = divmod(at, 64)
        k = (b0 + n + 63) // 64
        v = 0
        for i in range(k):
            v = v << 64 | self.w.get(w0 + i, 0)
        return (v >> (64 * k - b0 - n)) & ((1 << n) - 1)

    def str(self, at, n):
        return bits_of(self.get(at, n), n) if n else ""


class Layout:
    def __init__(self, vlea, dicta, unita):
        self.vlea, self.dicta, self.unita = 64 * vlea, 64 * dicta, 64 * unita


def suite_run(cards, module, uw, vw=600, dw=120, steps=20_000_000):
    """The run as tests/run_program.sh makes it (the Bluespec model, or the
    emulator by stretch/emu/with_emu.sh): the deck, the cards after INB, the
    driver, areas of uw, vw and dw words.  (img, memory, stdout) as compare()
    wants them."""
    src, end = open(DECK).read(), "        END\n"
    assert src.endswith(end)
    src = src.replace("INX     XW, INB, 0, 0\n", f"INX     XW, INB, {len(cards)}, 0\n", 1)
    rows = [f"        DD(BU,64), (16){w:016X}" for c in cards for w in iqs_words(c)]
    drv = DRIVER
    for old, new in ((f"{UNITA}.0", "UNITS"), (f"{UNITL}.0", f"UNITS+{uw}.0"),
                     (f"{DICTA}.0", "DICTS"), (f"{DICTL}.0", f"DICTS+{dw}.0"),
                     (f"{VLEA}.0", "VLES")):
        assert drv.count("XW, " + old) == 1, old
        drv = drv.replace("XW, " + old, "XW, " + new)
    snap, k = [], 0
    for c, n in CELLS:
        for j in range(n):
            snap += [f"        L(BU,64), {c}+{j}.0", f"        ST(BU,64), SNAPS+{k}.0"]
            k += 1
    drv = drv.replace("        BEW, $\n", "\n".join(snap) + "\n        BEW, $\n")
    drv += f"""SNAPS   DRZ(BU,64), {SNAPW}
VLES    DRZ(BU,64), {vw}
DICTS   DRZ(BU,64), {dw}
UNITS   DRZ(BU,64), {uw}
"""
    text = src[:-len(end)] + "\n".join(rows) + "\n" + drv + "        END, START\n"
    p2 = strap2.compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
    img = type("Img", (), {})()
    img.sym = {n: p2.val.symbol_value(p2.st.search(n))[0] for n in p2.st.sorted_names()}
    img.word = lambda n: img.sym[n] // 64
    img.at = Layout(img.word("VLES"), img.word("DICTS"), img.word("UNITS"))
    first = img.word("SNAPS")
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, module + ".strap")
        with open(path, "w") as fh:
            fh.write(text)
        args = [os.path.join(HERE, "run_program.sh"), path, module, "ASM=strap2",
                f"DUMP={first},{SNAPW + vw + dw + uw}", f"STEPS={steps}", f"CYCLES<={steps}",
                f"FASTLOAD={os.path.join(tmp, module + '.hex')}", f"ERRC:{img.word('ERRC')}=0x0"]
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
    for name in os.listdir(BSV):            # by exact name, never a glob
        if name in (module + ".bsv", module + "_sim", module + "_sim.so"):
            os.remove(os.path.join(BSV, name))
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", r.stdout)}
    k = 0
    for c, n in CELLS:
        for j in range(n):
            mem[img.word(c) + j] = mem.get(first + k, 0)
            k += 1
    return img, Memory(mem), r


def dumps():
    """(first, count) of what a comparison reads."""
    return [(1024, CARDS - 1024), (VLEA, UNITL - VLEA)]


def on_emulator(img, cards, cap=2_000_000_000, timeout=600):
    """The run on stretch/emu's binary itself: the image with the cards put
    in.  (memory, instructions, the emulator's own lines)."""
    w = dict(img.words)
    assert CARDS + 10 * len(cards) <= VLEA, "more cards than the area holds"
    for i, c in enumerate(cards):
        for j, v in enumerate(iqs_words(c)):
            w[CARDS + 10 * i + j] = v
    w[img.word("INX")] = CARDS << 46 | len(cards) << 18
    text = [f"word {a} {v & (1 << 64) - 1:x}" for a, v in w.items()]
    text += [f"start {img.start}", f"cap {cap}"] + [f"dump {a} {n}" for a, n in dumps()]
    binary = os.environ.get("STRETCH_EMU") or os.path.join(
        STRETCH, "emu", "target", "release", "stretch-emu")
    r = subprocess.run([binary], input="\n".join(text) + "\n", capture_output=True, text=True,
                       timeout=timeout)
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", r.stdout)}
    n = re.search(r"(\d+) instructions", r.stderr)
    lines = [ln for ln in r.stdout.splitlines() if not ln.startswith("MEMDUMP")]
    return Memory(mem), int(n.group(1)) if n else None, lines


# ---- the host, in the guide's spellings -------------------------------------------
# PINNED: the host writes a tail's number as two digits; p.125 has one 8-bit
# byte.  Here each number gets a character of its own whose A8 code is the
# number, so the host's names and expressions carry the deck's bytes.
# (The real characters stay last, so a code still reads back as itself.)
_real = dict(A8)
A8.clear()
A8.update({chr(0xE000 + _n): _n for _n in range(1, 256)})
A8.update(_real)
P._level_char = lambda n: chr(0xE000 + n)


def host(img, cards):
    st = S.SymbolTable(bottom=img.at.vlea, ucb=img.sym["AUVTAB"], cb=img.sym["SYMCB"],
                       fw=img.at.dicta, limit=img.at.dicta)
    p1 = P.Pass1(cards, symtab=st)
    p1.run()
    return p1


TB = O.Tables(printed_ops.optab_names()).layout()
MODEBITS = (1 << 12) | (1 << 10) | (1 << 45)    # as main2: VFL bits 51, 53; floating 18
MQL_OPS = {"SLC", "SLCR", "TLB", "END", "ORIGIN", "ENTER", "COMBLOCK", "SLCRCOM",
           "PUNFPC"}


def chain_end(mem, p):
    """The bit after a g.p. chain (p.198, items 4A-4C) at p."""
    if mem.get(p, 1):
        return expr_end(mem, p + 7)
    return p + 1


def body_end(mem, p):
    """After the data and the operators (items 2A-3C)."""
    while mem.get(p, 1):
        kind = mem.get(p, 3)
        if kind == 0b100:
            p += 10 + 8 * mem.get(p + 3, 7)
        elif kind == 0b110:
            p += 27
        elif mem.get(p, 5) == 0b11100:
            p += 42
        else:
            raise ValueError(f"no datum at {p}")
        while mem.get(p, 1):                # 2E: a subscript, no 4A of its own
            assert mem.get(p, 4) == 0b1000, p
            p = body_end(mem, p + 4)
        p += 1
    p += 1
    while mem.get(p, 1):
        p += 9
    return p + 1


def expr_end(mem, p):
    """The bit after the coded expression at p (Appendix C, pp.197-198), read
    here and not by the host's VALUE, which looks symbols up as it reads."""
    if mem.get(p, 4) == 0b1111:
        p += 4
        while mem.get(p, 1):
            p += 1
        return chain_end(mem, p + 1)
    if mem.get(p, 4) != 0b1000:
        raise ValueError(f"no expression at {p}")
    return chain_end(mem, body_end(mem, p + 4))


def put(w, f, v):
    off, n = f
    i, sh = off // 64, 64 - off % 64 - n
    w[i] = (w[i] & ~(((1 << n) - 1) << sh)) | (v << sh)


def a8_of(ch):
    return 0o77 if ch == "\n" else A8.get(ch.upper(), 0)


class Want:
    """The unit the deck should have made, from the host's: every difference
    is one of the PINNED ones of the header, counted by name in `pins`."""

    def __init__(self, img, p1, hu, at, pins, named_dr):
        u, mem = p1.units, p1.mem
        g = lambda f: u.get(hu, f)                                    # noqa: E731
        e = T.ENTRIES[g(U.ZIOPX)]
        self.e = e
        w = [mem.get(hu + 64 * k, 64) for k in range(8)]
        w[0] = 0
        n_coded = g(U.ZILCFD)
        coded = mem.get_str(hu + 512, n_coded)
        # the dds expressions, first in the coded area
        q = hu + 512
        for fl in (U.ZIFSFL, U.ZIFSBS):
            if g(fl):
                q = expr_end(mem, q)
        dds = mem.get_str(hu + 512, q - hu - 512)
        self.approx, self.sym_dims = None, False
        put(w, U.ZICDID, int("".join(bits_of(a8_of(chr(mem.get(hu + 256 + 8 * k, 8))), 8)
                                     for k in range(8)), 2))
        name, pseudo = e.name, e.pseudo
        amb = False
        if pseudo:
            pins["ZIOTPT holds a pseudo-op's number (Box 23)"] += 1
            w[6] = TB.pseudo_number[name] << 13
            key = TB._index_key(name, TB.entries[name])
        else:
            bi = strap_asm.classify_branch_indicator(name)
            if name in TB.entries or bi is None:
                n0 = name
                amb = e.ambiguous and not g(U.ZIFDDS) and g(U.ZINFLD) < 2 and \
                    not (w[6] & (7 << 29) and T.lookup(n0, "BU").kind == "vfl"
                         and w[6] & (7 << 29) != T.lookup(n0).skeleton & (7 << 29))
                ent = T.lookup(n0) if amb else (T.lookup(n0, "BU") if e.ambiguous else e)
                key = (O.question_bits(ent),
                       0 if ent.kind == "fp" and T.lookup(n0) is not None
                       and T.lookup(n0).ambiguous else O.secondary_code(n0), tuple(ent.fills))
                if amb:
                    pins["an ambiguous op's skeleton is the floating one (p.22)"] += 1
                    w[6] = T.lookup(n0, "N").skeleton & (0xFFFFFFFF << 32) | w[6] & 0xFFFFFFFF
                    put(w, U.ZILBO, 0)
            else:
                key = None
            w[6] &= ~MODEBITS
        self.key, self.mask6 = key, ~0 if pseudo else ~MODEBITS
        put(w, U.ZIOPX, (TB.idx + TB.indexes.index(key) if key in TB.indexes else
                         img.word("MIBIX")) << 7)
        if not pseudo and g(U.ZINFLD) == 0:
            pins["an instruction with no field keeps ZIFALL on (4b-iii)"] += 1
            put(w, U.ZIFALL, 1)
        base = at + 512
        if name in MQL_OPS:
            pins["MQL turns ZIFP2 on (p.27)"] += 1
            put(w, U.ZIFP2, 1)
        elif name == "SYN":
            coded = ""
        elif name in ("DR", "DRZ"):
            n = g(U.ZINFLD)
            dims = coded[len(dds):]
            self.sym_dims = dims[4:7] == "100" or len(dims) != 35 * n
            if n:
                pins["a DR's dimensions as Fig. 27, in the unit or (named) the vle table"] += 1
                put(w, U.ZINFLD, 1)
                coded = dds if named_dr else dds + bits_of(n, 5) + "0" + dims
                self.dim_at = None if named_dr else base + len(dds)
        elif name in ("DD", "DDI"):
            loc = base + len(dds)
            if g(U.DD_NUMERIC):
                pins["a numeric DD's entries in Fig. 26's layout (4d-ii)"] += 1
                out, _ch, _n = host_entries(p1, hu)
                coded = dds + out
                self.approx = len(dds)
                w[6] = loc << 7 | 1 << 38
            else:
                pins["an alphabetic DD's bytes in its code (p.102)"] += 1
                tag = g(U.ZIOTPT) & 3
                mode = {0: "A", 1: "IQS", 2: "CC"}[tag]
                chars = [chr(mem.get(g(U.DD_LOC) + 8 * j, 8)) for j in range(g(U.ZILPMS))]
                sym = g(U.ZIFSBS)
                if not g(U.ZIFDDS):
                    pins["an alphabetic DD with no dds is BU,8,8 (p.100)"] += 1
                    put(w, U.ZIDDS, 0o12210)
                nb = 12 if mode == "CC" else 8 if sym else g(U.ZIDDS) & 15
                coded = dds + "".join(bits_of(code_of(mode, c) & ((1 << nb) - 1), nb)
                                      for c in chars)
                w[6] = loc << 7
                w[6] |= (len(chars) if sym else nb * len(chars)) << 40
                w[6] |= (0 if sym else 1) << 39 | (mode == "CC") << 37 | (1 if sym else 0) << 36
                put(w, U.ZILPMS, 0)
        elif name == "PUNID":
            pins["PUNID's characters in A8"] += 1
            coded = "".join(bits_of(a8_of(chr(int(coded[8 * k:8 * k + 8], 2))), 8)
                            for k in range(8))
            w[6] |= base << 40
        elif name == "EXT" and g(U.ZINFLD) == 2:
            pins["EXT's unwritten N is a null expression (chart DI Box 13)"] += 1
            coded += "111100"
        elif name == "SEM":
            pins["SEM's mask (p.32)"] += 1
            text = "".join(chr(mem.get(hu + 512 + (n_coded + 63) // 64 * 64 + 8 * k, 8))
                           for k in range(g(U.ZILSST)))
            nums = text.split(",")[1:]
            mask = 0
            for x in nums:
                if x.strip().isdigit():
                    mask |= 1 << (255 - int(x))
            coded = bits_of(mask, 256)
            put(w, U.ZINFLD, len(nums))
            w[6] |= base << 40
        put(w, U.ZILCFD, len(coded))
        # the print image, at the next full word, in A8
        h_at = hu + 512 + (n_coded + 63) // 64 * 64
        self.image = "".join(bits_of(a8_of(chr(mem.get(h_at + 8 * k, 8))), 8)
                             for k in range(g(U.ZILSST)))
        full = lambda s: s.ljust((len(s) + 63) // 64 * 64, "0")       # noqa: E731
        self.coded, self.body = coded, full(coded) + full(self.image)
        self.words, self.n = w, 8 + len(self.body) // 64
        self.name = name


def vles(mem, bottom, top):
    out, p = [], bottom
    while p < top:
        n = mem.get(p + 1, 13)
        if n < 26:
            raise ValueError(f"the vle table does not walk at {p - bottom}: length {n}")
        out.append((p, mem.get(p + 14, 6), n))
        p += n
    return out


# What the host's VALUE writes in a symbol it looks up: ZST24, ZST26, the value
VALUED = {24, 26} | set(range(79, 134))
POINTERS = ("ZEXPR", "ZFLX", "ZBSX", "ZDIMX", "ZOLDF")


def table(mem, bottom, top, cb):
    """The symbol table's meaning: the dictionary in order, and each S vle in
    order: (its name, the rest it holds, the function's bits with every pointer
    out, what each pointer locates)."""
    vl = vles(mem, bottom, top)
    fw, lw = mem.get(cb + 128, 24), mem.get(cb + 160, 24)
    el = mem.get(cb + 192, 16)
    names, order = {}, []
    for e in range(fw, lw + 1, el):
        v = mem.get(e + 66, 25)
        order.append((mem.str(e, 66), v))
        names[v] = mem.str(e + 2, 64)
    serial = {p: i for i, (p, *_r) in enumerate([x for x in vl if x[1] in (0o22, 0o30)])}
    out = []
    for p, ident, n in vl:
        if ident not in (0o22, 0o30):
            continue
        rest = mem.get(p + 20, 12)
        f = p + 32 + 8 * rest
        fn = list(mem.str(f, S.FUNCTION_BITS))
        ptr = {}
        for k in POINTERS:
            off, wd = S.FUNCTION[k]
            a = mem.get(f + off, wd)
            fn[off:off + wd] = "." * wd
            if not a:
                ptr[k] = None
            elif k == "ZOLDF":
                back = [q for q, *_r in vl if q < a and q in serial]
                ptr[k] = serial[max(back)]
            elif k == "ZDIMX":
                cnt = mem.get(f + S.FUNCTION["ZDIMN"][0], 5)
                q = a
                for _ in range(cnt):
                    q = expr_end(mem, q)
                ptr[k] = mem.str(a, q - a)
            else:
                ptr[k] = mem.str(a, expr_end(mem, a) - a)
        out.append((ident, names.get(p), mem.str(p + 32, 8 * rest), "".join(fn), ptr))
    return [(a, serial.get(v)) for a, v in order], out


class Reader:
    """BitMem's face for Memory, so the host's read_field walks the deck's."""

    def __init__(self, m):
        self.m = m

    def get(self, at, n):
        return self.m.get(at, n)

    def get_signed(self, at, n):
        v = self.m.get(at, n)
        return -(v >> 1) if v & 1 else v >> 1

    def get_str(self, at, n):
        return self.m.str(at, n)

    str = get_str


def compare(img, cards, mem):
    """One deck: (what is wrong, the pins used, raw).  The host raising, or
    the deck halting, is `wrong` too, by its class."""
    pins = collections.Counter()
    g = lambda n: mem.get(img.sym[n], 24)                              # noqa: E731
    try:
        p1 = host(img, cards)
    except Exception as ex:                             # noqa: BLE001
        return [("the host raises", f"{type(ex).__name__} {ex}"[:80])], pins, False
    if not g("DONE"):
        return [(f"the deck halts, ERRC {g('ERRC')}", g("UNITC"))], pins, False
    wrong = []
    hus = list(p1.units.intin())
    n = g("UNITC")
    if n != len(hus):
        wrong.append(("the number of units", (n, len(hus))))
    rd = Reader(mem)
    at = img.at.unita
    alpha_no_dds, sym_dims = set(), False
    for i, hu in enumerate(hus[:n]):
        named_dr = bool(p1.units.get(hu, U.ZIFNME))
        w = Want(img, p1, hu, at, pins, named_dr)
        gotw = [mem.get(at + 64 * k, 64) for k in range(8)]
        sym_dims |= w.sym_dims
        nxt = at // 64 + w.n
        ctl = (at // 64 + 1) << 46 | w.n << 18 | nxt
        label = f"unit {i} {w.name}"
        if gotw[0] != ctl:
            wrong.append((f"{w.name}: the control word", (i, hex(gotw[0]), hex(ctl))))
        for k in range(1, 8):
            m = w.mask6 if k == 6 else ~0
            a, b = gotw[k] & m & (1 << 64) - 1, w.words[k] & m & (1 << 64) - 1
            if w.name in ("DR", "DRZ") and k == 6 and p1.units.get(hu, U.ZINFLD):
                loc = a >> 40
                a &= (1 << 40) - 1
                if w.dim_at is None:
                    # the D vle, whose count and expressions the table check reads
                    if not img.at.vlea <= loc < img.at.dicta:
                        wrong.append((f"{w.name}: ZIOTPT's dimension location", (i, loc)))
                elif loc != w.dim_at:
                    wrong.append((f"{w.name}: ZIOTPT's dimension location", (i, loc, w.dim_at)))
            if a != b:
                wrong.append((f"{w.name}: word {k}", (i, hex(a), hex(b))))
        got = rd.str(at + 512, len(w.body))
        if got != w.body:
            if w.approx is not None and got[len(w.coded):] == w.body[len(w.coded):] and \
                    fractions_only(got[:len(w.coded)], w.coded, w.approx, rd, at + 512):
                pins["a numeric DD's fraction, by the last places (4d-ii, OPEN)"] += 1
            else:
                k = next(j for j in range(len(got)) if got[j] != w.body[j])
                where = "the coded area" if k < len(w.coded) else "the print image"
                wrong.append((f"{w.name}: {where}", (i, k, got[k:k + 40], w.body[k:k + 40])))
        if w.name in ("DD", "DDI") and named_dr and not p1.units.get(hu, U.DD_NUMERIC) and \
                not p1.units.get(hu, U.ZIFDDS):
            alpha_no_dds.add(p1.named_of[hu])
        at = mem.get(at + 46, 18) * 64
    if n == len(hus) and mem.get(at, 64) != 1 << 37:
        wrong.append(("the file's last control word", hex(mem.get(at, 64))))
    # the symbol table, $00's entry (Box 61) apart
    cb = img.sym["SYMCB"]
    top = mem.get(img.sym["AUVTAB"], 24)
    st = p1.st
    for f in alpha_no_dds:
        st.put(f, "ZDDS", 0o12210)
    hm = Reader(_HostMem(st.mem))
    try:
        dd, dv = table(rd, img.at.vlea, top, cb)
    except ValueError as ex:
        return wrong + [("the vle table does not walk", str(ex))], pins, False
    hd, hv = table(hm, img.at.vlea, st.t.auvtab, cb)
    dol = ("01" + "1" * 8 + "0" * 56, len(dv) - 1)
    if not dd or dd[-1] != dol or dv[-1][0] != 0o30:
        wrong.append(("$00 is not the last entry", dd[-1:]))
    dd, dv = dd[:-1], dv[:-1]
    if dd != hd:
        k = next((j for j in range(min(len(dd), len(hd))) if dd[j] != hd[j]), None)
        wrong.append(("the dictionary", (len(dd), len(hd), k, dd[k] if k is not None else None,
                                         hd[k] if k is not None else None)))
    for j, (a, b) in enumerate(zip(dv, hv)):
        if a != b and sym_dims and a[:3] == b[:3] and a[4] == b[4] and not any(
                x != y for q, (x, y) in enumerate(zip(a[3], b[3])) if q not in VALUED):
            pins["a symbol in a DR's dimension, evaluated by the host (VDIMEN, step 5)"] += 1
            continue
        if a != b:
            nm = bytes_name(a[1])
            what = [f"bit {q}" for q in range(len(a[3])) if a[3][q] != b[3][q]] + \
                [k for k in POINTERS if a[4][k] != b[4][k]]
            wrong.append(("the vle table", (nm, a[:1] + a[2:3], b[:1] + b[2:3], what[:12])))
            break
    if len(dv) != len(hv):
        wrong.append(("the number of symbol vles", (len(dv), len(hv))))
    # bit for bit as memory, where the layouts are the same (no DR, no SYN with
    # a symbolic dds, no tail table entry)
    end = sum(x[2] for x in vles(rd, img.at.vlea, top)[:-1])
    nn = st.t.auvtab - img.at.vlea
    raw = end == nn and rd.str(img.at.vlea, nn) == hm.str(img.at.vlea, nn)
    # the messages (Fig. 3's list)
    el, efw = img.sym["ERRL"], mem.get(img.sym["ERRFWA"], 24)
    got = collections.Counter((mem.get(a, 20), mem.get(a + 24, 8))
                              for a in range(el + 32, efw, 32))
    un = {hu: i for i, hu in enumerate(hus)}
    want = collections.Counter((un.get(x[2]), x[0]) for x in p1.msg.items)
    for (i, m), k in (got - want).items():
        if m in (41, 46, 58, 59, 111):
            pins[f"message {m} (the host has none)"] += k
        else:
            wrong.append((f"message {m} on the deck alone", i))
    for (i, m), k in (want - got).items():
        wrong.append((f"message {m} on the host alone", i))
    if mem.get(el, 24):
        wrong.append(("errors not listed", mem.get(el, 24)))
    return wrong, pins, raw


class _HostMem:
    def __init__(self, m):
        self.m = m

    def get(self, at, n):
        return self.m.get(at, n)

    def str(self, at, n):
        return self.m.get_str(at, n) if n else ""


def bytes_name(b):
    if b is None:
        return None
    c = {v: k for k, v in A8.items() if ord(k) < 128}
    return "".join(c.get(int(b[i:i + 8], 2), "") for i in range(0, len(b), 8))


def fractions_only(got, want, start, rd, base):
    """Two runs of Fig. 26 entries that differ in fractions only, each by at most
    32 units of the 96th place (4d-ii's measured differences; main8, main9)."""
    p = start
    while p < len(want):
        a = want[p]
        if got[p:p + (12 if a == "1" else 1) + 12] != want[p:p + (12 if a == "1" else 1) + 12]:
            return False
        p += (12 if a == "1" else 1) + 12
        if abs(int(got[p:p + 96], 2) - int(want[p:p + 96], 2)) > 32:
            return False
        p += 96
        q = p + 8 + 1
        c = want[q]
        q += 1 + (12 if c == "1" else 0)
        e = chain_end(rd, base + q) - base + 1
        if got[p:e] != want[p:e]:
            return False
        p = e
    return p == len(want)


def pieces(name, cards, most=(VLEA - CARDS) // 10):
    """A deck of more cards than the driver's area holds (the 7030 STRAP II's own
    source is the only one) as decks of its card blocks, in order: Pass 1 needs
    no symbol to be defined, so each is a deck of its own."""
    if len(cards) <= most:
        return [(name, cards)]
    starts = [i for i, c in enumerate(cards) if c[0] != "*"] + [len(cards)]
    out, a = [], 0
    while a < len(cards):
        b = max(i for i in starts if i <= a + most)
        out.append(cards[a:b])
        a = b
    return [(f"{name}[{k + 1}/{len(out)}]", p) for k, p in enumerate(out)]


def corpus(paths, verbose):
    img = Image()
    classes, pins, raws = collections.defaultdict(list), collections.Counter(), 0
    steps, ok, most, n_units = 0, 0, (0, ""), 0
    decks = [p for path in paths
             for p in pieces(os.path.basename(path), pad(deck_cards(open(path).read())))]
    for name, cards in decks:
        try:
            mem, n, lines = on_emulator(img, cards)
        except (ValueError, subprocess.TimeoutExpired) as ex:
            classes[f"not run: {ex}"[:60]].append(name)
            continue
        steps += n or 0
        n_units += mem.get(img.sym["UNITC"], 24)
        most = max(most, (n or 0, name))
        wrong, p, raw = compare(img, cards, mem)
        for k in p:
            pins[k] += 1
        if wrong:
            for c in sorted({w[0] for w in wrong}):
                classes[c].append(name)
            if verbose:
                print(f"DIFF {name}: {wrong[:3]}")
        else:
            ok += 1
            raws += raw
    print(f"INFO {len(paths)} decks in {len(decks)} runs, {ok} runs match (the vle table bit for "
          f"bit as memory in {raws}); {n_units} units, {steps} instructions, the most {most}")
    for c, ds in sorted(classes.items(), key=lambda t: -len(t[1])):
        print(f"INFO class {c!r}: {len(ds)} runs, {ds[:8]}")
    for k, c in pins.most_common():
        print(f"INFO pinned, {c} runs: {k}")
    return ok, classes


# The suite's decks, a run each: C22-6678-1 p.48's printed example, the CHM page,
# an MCP page with EXT, DR, an alphabetic DD and branches on indicators, a page
# under TAIL, and an SSIP page of B<indicator>Z.
SUITE = [("mcpref_example2", 1400), ("strap2_chm102633945", 900), ("mcp_bootstrap_p269", 1400),
         ("mcp_bootstrap_p98", 1600)]


def main():
    for k, (name, uw) in enumerate(SUITE):
        path = os.path.join(STRETCH, "decks", name + ".strap")
        cards = pad(deck_cards(open(path).read()))
        img, mem, r = suite_run(cards, f"{MODULE}{k}", uw=uw)
        if r.returncode or "step cap" in r.stdout:
            check(f"{name}: the run", (r.stdout + r.stderr)[-600:], "ok")
            continue
        wrong, pins, raw = compare(img, cards, mem)
        n = mem.get(img.sym["UNITC"], 24)
        check(f"{name}: {len(cards)} cards, {n} units and the symbol table equal the host's, "
              f"{len(pins)} kinds of pinned difference apart"
              f"{'; the vle table bit for bit as memory' if raw else ''}", wrong[:4], [])
        for p, c in pins.items():
            print(f"INFO   {c} x {p}")
        m = re.search(r"cycles = (\d+)", r.stdout) or re.search(r"(\d+) instructions", r.stderr)
        print(f"INFO   model steps or instructions: {m.group(1) if m else '?'}")


if __name__ == "__main__":
    if "--all" in sys.argv or any(a.endswith(".strap") for a in sys.argv[1:]):
        paths = [a for a in sys.argv[1:] if not a.startswith("-")] or \
            sorted(glob.glob(os.path.join(STRETCH, "decks", "*.strap")))
        corpus(paths, "-v" in sys.argv)
        sys.exit(0)
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
