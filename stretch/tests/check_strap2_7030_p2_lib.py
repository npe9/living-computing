#!/usr/bin/env python3
"""check_strap2_7030_p2_lib.py -- what the check_strap2_7030_p2_*.py tests
share; run by itself, it checks the join.

THE JOIN.  decks/strap2_7030_pass2.strap is sections A2 and 2 of C22-6729
p.174 and not a whole deck.  joined() puts together
    sections 0 and A0   decks/strap2_7030.strap from its first line to the
                        banner of section A1
    sections A2 and 2   decks/strap2_7030_pass2.strap
    a driver            the test's
    the OPTAB block     decks/strap2_7030.strap between optab7030.py's
                        markers, at its fixed origin
so Pass 2 runs with Pass 1's own TABMAN, ERROR and operation tables, at the
addresses they have in Pass 1's deck (checked below).

THE HAND-OFF.  Pass 1 is the HOST's (strap2/pass1.py), its symbol table laid
at the deck's own addresses.  Its units are written out again in the 7030's
form (Handoff.unit), since the host keeps in some fields its own numbers:
    ZIOPX    the op index's word address, in bits 0-17 (docs/strap2_7030.md
             4b-i), for the host's index in its ENTRIES
    ZIOTPT   the skeleton without the mode bits DECODE puts in (4b-ii); for a
             pseudo-op its number in bits 32-50; an op still ambiguous
             keeps its table entry's second word less the location (Box 23)
    ZILBO    0 for an op still ambiguous (p.23 Box 34)
    the control word (Fig. 20 p.189): bits 25 and 26 on in the last unit
    a P-mode dds: the symbol's A8 characters and their bits in Zilpms (4b-ii),
             for the host's coded expression
    an alphabetic DD: p.102's converted characters and Ziotpt (4d-ii)
    a numeric DD: Fig. 26's entries in Pass 1's own layout, by
             check_strap2_7030_main7.py's host_entries
    a PUNID: its ID in A8 (GETCHA's code), Ziotpt's value field the place of it
             (p.27), the pseudo-op's number left in its other half.  CHOSEN
    a DDI: Ziotpt bit 28 on.  CHOSEN, and WANTED OF PASS 1: MQDD Box 3 writes
             the data's place over the pseudo-op's number, and Zifdd is on
             for both, so nothing in the unit tells a DDI from a DD
Everything else in the eight words, and every coded expression, is copied.
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
sys.path.insert(0, HERE)
import strap_asm                                    # noqa: E402
from strap2 import optab7030 as O, optable as T     # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2.a8 import a8_bits                       # noqa: E402
from strap2.bits import BitMem                      # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from strap2.pass2 import Pass2                      # noqa: E402
from strap2.symtab import SymbolTable, SymbolError, argument, FUNCTION, SIGNED, FUNCTION_BITS  # noqa: E402
from strap2.value import Value                    # noqa: E402
import printed_ops                                  # noqa: E402

DECKS = os.path.join(HERE, "..", "decks")
DECK1 = os.path.join(DECKS, "strap2_7030.strap")
DECK2 = os.environ.get("STRAP2_PASS2") or os.path.join(DECKS, "strap2_7030_pass2.strap")
BSV = os.path.join(HERE, "..", "bsv")
BANNER_A1 = "! ======== SECTION A1:"
BUFFERS = 0o110000              # A3, the buffers' first word (CHOSEN)
MODEBITS = (1 << 12) | (1 << 10) | (1 << 45)    # as check_strap2_7030_main2.py
M64 = (1 << 64) - 1
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:500]}")
    return got == want


def finish():
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")


def joined(driver=""):
    """The deck's text, without its END."""
    one, two = open(DECK1).read(), open(DECK2).read()
    s0 = one[:one.index(BANNER_A1)]
    s0 = s0[:s0.rindex("\n!\n") + 3]
    tab = one[one.index(O.BEGIN):one.index(O.END) + len(O.END) + 1]
    return s0 + two + driver + tab


class Asm:
    """The joined deck with a driver, assembled once: words and symbols."""

    def __init__(self, driver, start, edits=()):
        """`edits`: (old, new) in the joined text, for a driver's stops."""
        self.text = joined(driver) + f"        END, {start}\n"
        for old, new in edits:
            assert self.text.count(old) == 1, old
            self.text = self.text.replace(old, new)
        prog = strap_asm.assemble(self.text, strap_asm.DEFAULT_ORIGIN_BITS)
        self.words = dict(prog.words)
        self.syms = prog.symtab
        self.start = prog.end_pc

    def word(self, name):
        a = self.syms[name]
        assert a % 64 == 0, name
        return a // 64


# ---- the host's Pass 1, its table at the deck's addresses ------------------
class Layout:
    """Where the buffers go, from `base`: the vle table, the dictionary, the
    units, VALUE's push list, the message list, the binary stream, the punched cards (fifteen
    words each), and what is left (free)."""

    images = True

    def __init__(self, base=BUFFERS, vle=6000, names=1200, units=16000, stack=4000,
                 msgs=500, stream=16000, cards=600):
        self.vle = base
        self.fw = self.vle + vle
        self.units = self.fw + (names * 3 + 1) // 2 + 2
        self.stack = self.units + units
        self.stack_end = self.stack + stack
        self.msgs = self.stack_end
        self.stream = self.msgs + msgs
        self.cards = self.stream + stream
        self.free = self.cards + 15 * cards
        self.units_end, self.msgs_end, self.stream_end = self.stack, self.stream, self.cards
        self.limit_names, self.limit_units = names, units


class Table(SymbolTable):
    """The host's table, but for one case it refuses: an undefined symbol first
    met after a special symbol was made.  ADDUNO has then marked the table
    unordered, and symtab.py's addord raises.  C22-6729 p.48: given an
    unordered table ADDORD adds the entry by ADDUNO and takes its error
    exit, which is what the 7030 TABMAN does; the entry is there.  OPEN for
    the host: such a program is legal and it stops on it."""

    def addord(self, name, kind=0):
        if not self.t.get(self.cb, "TO"):
            return super().addord(name, kind)
        f = self.search(name)
        if f is not None:
            return f, True
        arg, al = argument(name)
        v = self.t.auvtab
        self.t.adduno(self.cb, arg, al, 0, FUNCTION_BITS)
        return self._made(self._fx(), name, kind, v), False


def host_pass1(cards, lay, ucb, cb):
    st = Table(bottom=lay.vle * 64, ucb=ucb * 64, cb=cb * 64, fw=lay.fw * 64,
                     limit=lay.fw * 64)
    p1 = Pass1(cards, symtab=st)
    p1.run()
    return p1


_TB = None


def tables():
    global _TB
    if _TB is None:
        _TB = O.Tables(printed_ops.optab_names()).layout()
    return _TB


def index_loc(tb, name, e, opibi=None):
    """The op index's word address and the skeleton the 7030 unit has, for a
    host unit whose entry is e.  An op outside the table (the branches on
    indicator, MIBA's; a CW or VFL form with a secondary) is found by its
    answers."""
    if name not in tb.entries:      # the host's own order: *+N for IBM's *N+
        name = next((n for n in tb.entries
                     if strap_asm.ibm_spelling(n, [])[0] == name), name)
    te = tb.entries.get(name)
    if te is not None and te.pseudo:
        return tb.idx + tb.indexes.index(tb._index_key(name, te)), \
            O.put(32, 19, tb.pseudo_number[name])
    if te is not None and te.ambiguous and e.ambiguous:
        return tb.idx + tb.indexes.index(tb._index_key(name, te)), \
            tb.primary_word2(name) & (M64 >> 18)
    iv, ifp, _hi = tb.resolved()
    if te is not None and te.ambiguous:
        return tb.idx + (ifp if e.kind == "fp" else iv), e.skeleton & ~MODEBITS
    qb = O.question_bits(e)
    abc = O.secondary_code(name) if te is not None else 0
    keys = [k for k in tb.indexes if k[0] == qb and k[2] == tuple(e.fills)]
    best = [k for k in keys if k[1] == abc] or keys
    if not best and e.fills == [("S19KF", 1)]:
        return opibi, e.skeleton
    assert best, (name, e.kind, qb, e.fills)
    sk = e.skeleton & (~MODEBITS if e.kind in ("vfl", "fp") else M64)
    if e.kind == "fp":              # the table's: E and E+I unnormalized (p.140)
        sk = T.lookup(name).skeleton
    return tb.idx + tb.indexes.index(best[0]), sk


def main7():
    import check_strap2_7030_main7
    return check_strap2_7030_main7


class NoSymbols:
    """A symbol table that knows nothing, to step over an expression."""
    def __init__(self, mem):
        self.mem = mem

    def search(self, _name):
        return None


def skip(mem, p):
    """The bit after the coded expression at p."""
    return Value(NoSymbols(mem), None).read_field(mem, p).next


class Handoff:
    """Pass 1's memory as the 7030's Pass 2 is to find it: words, and the
    place of each host unit's 7030 unit."""

    def __init__(self, p1, lay, asm):
        self.p1, self.lay, self.asm = p1, lay, asm
        self.tb = tables()
        self.mem = BitMem()
        self.at = {}
        self.refused = None
        at = lay.units * 64
        host = list(p1.units.intin())
        for k, hu in enumerate(host):
            self.at[hu] = at
            end = self.unit(hu, at)
            end = (end + 63) // 64 * 64
            last = k + 1 == len(host)
            self.mem.put(at, 64, 0)
            self.mem.put(at + U.CW_NEXT[0], 18, at // 64 + 1)
            self.mem.put(at + U.CW_A[0], 1, last)
            self.mem.put(at + U.CW_B[0], 1, last)
            self.mem.put(at + U.CW_COUNT[0], 18, (end - at) // 64)
            self.mem.put(at + U.CW_REFILL[0], 18, end // 64)
            at = end
        if at > lay.units_end * 64:
            raise OverflowError(f"units: {at // 64 - lay.units} words")
        self.host_at = {v: k for k, v in self.at.items()}

    def unit(self, hu, at):
        u, m = self.p1.units, self.mem
        for off in range(64, U.FIXED_BITS, 64):
            m.put(at + off, 64, u.mem.get(hu + off, 64))
        e = T.ENTRIES[u.get(hu, U.ZIOPX)]
        name = e.written_op if not e.pseudo else e.name
        loc, sk = index_loc(self.tb, name, e, self.asm.word("OPIBI"))
        m.put(at + U.ZIOPX[0], 25, loc << 7)
        m.put(at + U.ZIOTPT[0], 64, sk)
        if e.ambiguous:
            m.put(at + U.ZILBO[0], 7, 0)
        src = hu + U.FIXED_BITS
        coded = u.mem.get_str(src, u.get(hu, U.ZILCFD))
        if u.get(hu, U.ZIFPMN):
            coded = self.pmode(hu, at, coded)
        if e.name == "PUNID" and u.get(hu, U.ZIOTPT):
            text = "".join(chr(int(coded[k:k + 8], 2)) for k in range(0, 64, 8))
            coded = a8_bits(text)
            m.put(at + U.ZIOTPT[0], 24, at + U.FIXED_BITS)
        if e.name in ("DD", "DDI"):
            coded = self.data(hu, at, e, coded)
        m.put_str(at + U.FIXED_BITS, coded)
        m.put(at + U.ZILCFD[0], 25, len(coded))
        end = (at + U.FIXED_BITS + len(coded) + 63) // 64 * 64
        hs = (src + u.get(hu, U.ZILCFD) + 63) // 64 * 64
        n = u.get(hu, U.ZILSST) if self.lay.images else 0
        m.put(at + U.ZILSST[0], 25, n)
        m.put_str(end, u.mem.get_str(hs, 8 * n))
        return end + 8 * n

    def dds_bits(self, hu):
        """How many bits the symbolic field length and byte size take."""
        u, p = self.p1.units, hu + U.FIXED_BITS
        for flag in (U.ZIFSFL, U.ZIFSBS):
            if u.get(hu, flag):
                p = skip(u.mem, p)
        return p - hu - U.FIXED_BITS

    def pmode(self, hu, at, coded):
        k = self.dds_bits(hu)
        n = self.p1.units.get(hu, U.ZILPMS)
        expr = coded[k:k + n]           # 1000 100 n(7) the characters 0 0 0 0
        assert expr[:7] == "1000100", expr
        c = 8 * int(expr[7:14], 2)
        self.mem.put(at + U.ZILPMS[0], 25, c)
        return coded[:k] + expr[14:14 + c] + coded[k + n:]

    def data(self, hu, at, e, coded):
        """A DD's coded area: the dds's expressions and the converted data."""
        u, m = self.p1.units, self.mem
        k = self.dds_bits(hu)
        zi = at + U.ZIOTPT[0]
        m.put(zi, 64, 0)
        m.put(zi + 32, 25, at + U.FIXED_BITS + k)
        m.put(zi + 28, 1, e.name == "DDI")
        if u.get(hu, U.DD_NUMERIC):
            m.put(zi + 25, 1, 1)
            return coded[:k] + main7().host_entries(self.p1, hu)[0]
        loc, n = u.get(hu, U.DD_LOC), u.get(hu, U.ZILPMS)
        text = [chr(u.mem.get(loc + 8 * i, 8)) for i in range(n)]
        tag = u.get(hu, U.ZIOTPT) & 3
        bs = u.get(hu, U.ZIDDS) & 15
        if tag == 2:
            import cards as hollerith
            width, codes = 12, [hollerith.column_bits(c) for c in text]
        else:
            from charsets import ENTRY_MODES
            table = ENTRY_MODES[{0: "A", 1: "IQS", 3: "P"}[tag]]
            width = 8 if u.get(hu, U.ZIFSBS) else bs or 8
            codes = [table[c] for c in text]
        symbolic = u.get(hu, U.ZIFSBS) and tag != 2
        m.put(zi, 24, n if symbolic else n * width)
        m.put(zi + 24, 1, not symbolic)
        m.put(zi + 26, 1, tag == 2)
        m.put(zi + 27, 1, bool(symbolic))
        return coded[:k] + "".join(format(c & ((1 << width) - 1), f"0{width}b") for c in codes)

    def words(self):
        """The buffers and A2's hand-off cells, for the deck's image."""
        w = {}
        lay, asm, st = self.lay, self.asm, self.p1.st
        for a, v in st.mem.words.items():
            w[a] = v
        for a, v in self.mem.words.items():
            w[a] = v
        value = lambda a: (a * 64) << 40                    # noqa: E731
        w[asm.word("P2UN")] = value(lay.units)
        w[asm.word("VSTKA")] = value(lay.stack)
        w[asm.word("VSTKLM")] = value(lay.stack_end)
        w[asm.word("MSLA")] = w[asm.word("MSGP")] = value(lay.msgs)
        w[asm.word("MSLLM")] = value(lay.msgs_end)
        w[asm.word("OSTA")] = w[asm.word("OSP")] = value(lay.stream)
        w[asm.word("OSLIM")] = value(lay.stream_end)
        w[asm.word("CDST")] = w[asm.word("CDP")] = value(lay.cards)
        w[asm.word("CDLIM")] = value(lay.free)
        return w


# ---- running ----------------------------------------------------------------
EMU = os.path.join(HERE, "..", "emu", "target", "release", "stretch-emu")


def run_emu(asm, extra, dumps, cap=200_000_000, trace=False, timeout=300):
    """The emulator directly, for the wide runs: ERRC, memory, instructions'
    line.  `dumps`: (first, count) ranges.  One range a run is dumped by
    `dump`, so they are merged to their hull."""
    words = dict(asm.words)
    words.update(extra)
    lines = [f"word {a} {v & M64:x}" for a, v in sorted(words.items())]
    lines += [f"start {asm.start}", f"cap {cap}"] + (["trace"] if trace else [])
    dumps = list(dumps) + [(asm.word("ERRC"), 1)]
    lines += [f"dump {a} {n}" for a, n in dumps]
    r = subprocess.run([os.environ.get("STRETCH_EMU") or EMU], input="\n".join(lines) + "\n",
                       capture_output=True, text=True, timeout=timeout)
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", r.stdout)}
    return r, mem


def run_suite(asm, extra, first, count, module, steps=10_000_000, cells=()):
    """run_program.sh (the emulator under emu/with_emu.sh, the Bluespec model in
    the suite): the deck with `extra` as DDs at the end."""
    rows, at = [], None
    body = asm.text[:asm.text.rindex("        END,")]
    end = asm.text[asm.text.rindex("        END,"):]
    known = dict(asm.words)
    cellnames = ("P2UN", "VSTKA", "VSTKLM", "MSLA", "MSGP", "MSLLM", "SYMCB", "AUVTAB",
                 "OSTA", "OSP", "OSLIM", "CDST", "CDP", "CDLIM") + cells
    cells = {a: v for a, v in extra.items() if a in known}
    for a, v in sorted(extra.items()):
        if a in cells:
            continue
        if a != at:
            rows.append(f"        SLC, (8){a:o}.0")
        rows.append(f"        DD(BU,64), (16){v & M64:016X}")
        at = a + 1
    inv = {asm.syms[n] // 64: n for n in cellnames}
    for a, v in cells.items():      # a cell of the deck: its DD or XW line replaced
        base = max(b for b in inv if b <= a)
        pat = re.compile(r"^(%s\s.*(?:\n        DD.*){%d})$" % (inv[base], a - base), re.M)
        m = pat.search(body)
        assert m, (inv[base], a - base)
        ls = m.group(1).split("\n")
        ls[-1] = (ls[-1][:8] if a == base else " " * 8) + f"DD(BU,64), (16){v & M64:016X}"
        body = body[:m.start()] + "\n".join(ls) + body[m.end():]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, module + ".strap")
        with open(path, "w") as fh:
            fh.write(body + "\n".join(rows) + "\n" + end)
        r = subprocess.run([os.path.join(HERE, "run_program.sh"), path, module,
                            f"DUMP={first},{count}", f"STEPS={steps}", f"CYCLES<={steps}",
                            f"FASTLOAD={os.path.join(tmp, module + '.hex')}",
                            f"ERRC:{asm.word('ERRC')}=0x0"],
                           capture_output=True, text=True, cwd=HERE)
    for name in (module + ".bsv", module + "_sim", module + "_sim.so"):
        if os.path.exists(os.path.join(BSV, name)):
            os.remove(os.path.join(BSV, name))
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", r.stdout)}
    ok = bool(re.search(r"^PASS ERRC", r.stdout, re.M)) and "step cap" not in r.stdout
    return ok, mem, r


def signed(w, first, width=25):
    """A (B,n) field: the magnitude, then the sign bit."""
    v = O.field(w, first, width)
    return -(v >> 1) if v & 1 else v >> 1


def message_words(mem, lay):
    """The message list: every word to the first never written."""
    out = []
    for a in range(lay.msgs, lay.msgs_end):
        w = mem.get(a, 0)
        if w == 0xAAAAAAAAAAAAAAAA or w == 0:
            break
        out.append(w)
    return out


class LongLayout(Layout):
    """For a deck of some thousand units: everything but the units and the
    cards goes below the tables, between the deck's end and word 100000
    octal, and the units, without their print images (images = False: nothing
    in Pass 2 reads them yet), have the rest of the 96K words the model has."""
    images = False
    LOW, HIGH, TOP = 0o15000, 0o100000, 96 * 1024

    def __init__(self, names=1500, cards=700):
        self.vle = self.LOW
        self.msgs = self.HIGH - 300
        self.stack_end = self.msgs
        self.stack = self.stack_end - 1200
        self.fw = self.vle + 6700
        self.stream = self.fw + (names * 3 + 1) // 2 + 2
        self.stream_end = self.stack
        self.units = BUFFERS
        self.cards = self.TOP - 15 * cards
        self.units_end = self.cards
        self.free = self.TOP
        self.msgs_end = self.HIGH


def fget(mem, f, name):
    off, w = FUNCTION[name]
    if name in SIGNED:
        return mem.get_signed(f + off, w)
    return mem.get(f + off, w)


def table_diffs(st, val, mem, lay):
    """The symbol table in `mem` (a dump) against the host's st, bit for bit:
    the vle table from Auvbot to Auvtab and the dictionary's entries, but for
    a SYN that carries dimensions (value.py syn_dims, which the host keeps
    outside the table): its ZDIMN and ZFLM are checked against syn_dims and,
    with ZDIMX, left out.  A list of differences."""
    got, out = BitMem(), []
    got.words = dict(mem)
    want = BitMem()
    want.words = dict(st.mem.words)
    for f, (fl, dims) in val.syn_dims.items():
        g = (fget(got, f, "ZDIMN"), fget(got, f, "ZFLM"))
        if g != (len(dims), fl):
            out.append(("dimensions carried by", st.name_of[f], g, (len(dims), fl)))
        for n in ("ZDIMX", "ZDIMN", "ZFLM"):
            for m in (got, want):
                m.put(f + FUNCTION[n][0], FUNCTION[n][1], 0)
    dw = 96 * (st.mem.get(st.cb + 3 * 64 + 48, 16))
    for what, a, end in (("vle", lay.vle * 64, st.t.auvtab),
                         ("dictionary", lay.fw * 64, lay.fw * 64 + dw)):
        while a < end:
            n = min(64, end - a)
            g, w = got.get(a, n), want.get(a, n)
            if g != w:
                owner = max((f for f in st.vles if f <= a), default=0) if what == "vle" else 0
                out.append((what, a - lay.vle * 64, st.name_of.get(owner), a - owner,
                            hex(g), hex(w)))
            a += n
    return out


# ---- the join ----------------------------------------------------------------
def main():
    one = strap_asm.assemble(open(DECK1).read(), strap_asm.DEFAULT_ORIGIN_BITS)
    asm = Asm("P2GO    BEW, $\n", "P2GO")
    names = re.findall(r"^([A-Z][A-Z0-9]*) ", open(DECK1).read()[:open(DECK1).read()
                                                                .index(BANNER_A1)], re.M)
    check(f"sections 0 and A0: {len(names)} names at Pass 1's addresses",
          [n for n in names if one.symtab[n] != asm.syms[n]], [])
    tb = tables()
    check("the operation tables: every word Pass 1's",
          [a for a in range(tb.origin, tb.end + 1) if one.words.get(a, 0) != asm.words.get(a, 0)],
          [])
    top = max(a for a in asm.words if a < tb.origin)
    check("sections A2 and 2 end below the tables", top < tb.origin, True)
    import strap2
    host = strap2.assemble(asm.text, strap_asm.DEFAULT_ORIGIN_BITS)
    check("the host STRAP II assembles the joined deck to strap_asm's words",
          [a for a in set(asm.words) | set(host.words)
           if asm.words.get(a, 0) != host.words.get(a, 0)][:5], [])
    order = re.findall(r"^(?:ITAB)? +XW, (S\w+), 0, 0$", open(DECK2).read(), re.M)
    check("INSERT's table ITAB is in the order of the tables' routine numbers",
          order, tb.routines)
    nop = T.lookup("NOP").skeleton
    check("NGNOP, the filler of a gap, is the op table's NOP",
          asm.words.get(asm.word("NGNOP")), nop)
    print(f"INFO the deck ends at {top:o} (octal words), the tables run {tb.origin:o}-{tb.end:o}")
    two = open(DECK2).read()
    out = []
    for n in re.findall(r"^([A-Z][A-Z0-9]*) ", two, re.M):
        if n in names:
            out.append(n)
    check("no name of this file is one of section 0's or A0's", out, [])


if __name__ == "__main__":
    main()
    finish()
