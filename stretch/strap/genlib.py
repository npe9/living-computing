#!/usr/bin/env python3
"""genlib.py -- the generator libraries on PROSA, and UPDATE-30's generator
librarian, host-side.

>>> A RECONSTRUCTION.  UPDATE-30 was a 7030 program and its listing is not
>>> held.  This file does what C22-6728-1 pp.229-231 and 240-250 say its
>>> librarian does.  All those pages were read in the image, 2026-12-24.  Where
>>> they are silent the choice is marked CHOSEN; where a statement is put
>>> together from more than one of them, DERIVED. <<<

WHAT THE PAGES FIX (C22-6728-1, printed = PDF page)
  p.229, p.240  four libraries, LFORTRAN LPASSONE LPASSTWO LSMACONE, and their
       tables of contents, TFORTRAN TPASSONE TPASSTWO TSMACONE, "each occupy a
       type area on disk".  Each generator is a record, "variable length
       blocked records", in memory image form.
  p.241, Fig. 135 (p.242)  TOFC: one word, TCTLD, then three-word entries.
       Word 1 the name in IQS, left adjusted.  Word 2 the record number (bits
       0-17), the sort field (28-45), the control bits (46-63).  Word 3 the
       memory address and the size in words, or, for a synonym, the parent's
       name.  TCTLD's fields are headed V C R: the table's address, the number
       of entries, its own address.  p.249: the count is at TCTLD+.28, so V C R
       are an index word's fields, and Fig. 135 draws word 3's three columns
       under TCTLD's: address 0-17, size 28-45, unused 46-63 (DERIVED).
  p.242  the control bits 1.47-1.55.  1.52 and 1.53 are permanent.
  p.229, pp.241-250  the seven commands, their errors, and the order of a new
       library: added and replaced generators first, then the old ones.
  p.241, p.249  JLOAD: a generator deck is origin, flow, C and transfer cards
       only, from 1000(10), within 1000-3045.  2045 is ZPUT's block, in words,
       so 1000 is a word address (DERIVED).

WHERE THE PAGES DISAGREE
  * Entries per library: 200 in p.231's message, 300 on pp.241 and 249.  300
    is used, and the message is printed as p.231 has it.
  * SMYNONYM: p.229 gives it SMUPDATE's description; pp.241, 242 and 244 have
    both commands, and are followed.  SMUPDATE,A,X is DERIVED from them.
  * The sort field's limit: 1000 on pp.229 and 241; Fig. 137 (p.245) tests for
    "more than 300".  1000 is used.
  * ALPH "turns off table of contents bit 1.52" (p.244), which p.242 calls
    permanent.  Here it goes off when the last synonym is deleted.

CHOSEN
  G1 A library file is the records end to end, each behind a word that counts
     its words, as IOWRD holds one (p.244: "The first word contains the length
     of the record, exclusive of the first word").  p.249: ZPUT writes a block
     "when records fill a buffer, 2045 words", so a record may cross from one
     block to the next.  No block has a header: none is described.
  G2 The length is the whole word's value.
  G3 On the disk TCTLD holds V = 1, the table's place in its own type area, and
     R = 0.  In core both are addresses, which STARTA sets (p.249).
  G4 Alphabetical order is the order of the IQS codes.
  G5 "Parameter error" is a bad name or number; "logical error", a good one that
     may not be used.  p.231 has both messages and does not divide them.
  G6 A synonym's parent may not be a synonym (p.244 says so; p.241 has no error
     for it): a logical error.
  G7 JLOAD tests a card in the order p.241 lists the errors.  The sequence is
     the MCP loader's (docs/bss_loader_spec.md 5.3): the first card sets it.
     A blank half-word on a C card loads nothing.  What a card skips is zero.
  G8 The wording and layout of the lists of changes and of the review.
  G9 A new name that is deleted in the same update is listed as deleted: its
     renamed bit goes off.  p.244's DELETE does not test it.  (Until 2026-12-25
     such an update stopped in Python: tests/check_update30_lib.py C.)
NOT WRITTEN: the rest of UPDATE-30 (HED DEL, REP and ADD, the master tape), and
the C card's "ignore" punches.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import charsets                                     # noqa: E402
from strap2.punch import checksum                   # noqa: E402

TABLES = {"LFORTRAN": "TFORTRAN", "LPASSONE": "TPASSONE",
          "LPASSTWO": "TPASSTWO", "LSMACONE": "TSMACONE"}
MAX_ENTRIES = 300                       # pp.241, 249
ORIGIN, LIMIT, BLOCK = 1000, 3045, 2045  # words, decimal: pp.241, 249
# the control bits, as word 2's bit numbers (p.242)
DELETED, ADDED, REPLACED, NEWSYN, RENAMED = 47, 48, 49, 50, 51
HASSYN, SYNONYM, ARRANGED, MERGED = 52, 53, 54, 55
TEMPORARY = (DELETED, ADDED, REPLACED, NEWSYN, RENAMED, ARRANGED, MERGED)
UNIQS = {v: k for k, v in charsets.IQS.items()}


class LibraryError(Exception):
    """An error that ends the update.  `message` is the printed one (p.231)."""
    def __init__(self, message, why=""):
        super().__init__(f"{message}  [{why}]" if why else message)
        self.message, self.why = message, why


def iqs_word(name):
    if len(name) > 8:
        raise ValueError(f"{name!r} is longer than a word of IQS")
    w = 0
    for ch in name.ljust(8):
        w = (w << 8) | charsets.IQS[ch]
    return w


def iqs_name(word):
    return "".join(UNIQS[(word >> (56 - 8 * k)) & 255] for k in range(8)).rstrip()


def vcr(v, c, r):
    """An index word's value (its word address), count and refill fields."""
    assert 0 <= v < 1 << 18 and 0 <= c < 1 << 18 and 0 <= r < 1 << 18
    return (v << 46) | (c << 18) | r


class Entry:
    def __init__(self, name, record=0, sort=0, bits=(), size=0, parent=None):
        self.name, self.record, self.sort = name, record, sort
        self.bits, self.size, self.parent = set(bits), size, parent

    def words(self):
        ctl = sum(1 << (63 - b) for b in self.bits)
        third = iqs_word(self.parent) if self.parent is not None else vcr(0, self.size, 0)
        return [iqs_word(self.name), vcr(self.record, self.sort, 0) | ctl, third]

    @classmethod
    def read(cls, w):
        bits = {b for b in range(46, 64) if (w[1] >> (63 - b)) & 1}
        e = cls(iqs_name(w[0]), w[1] >> 46, (w[1] >> 18) & 0x3FFFF, bits)
        if SYNONYM in bits:
            e.parent = iqs_name(w[2])
        else:
            e.size = (w[2] >> 18) & 0x3FFFF
        return e


def write_table(entries):
    """The table of contents as its type area holds it."""
    out = [vcr(1, len(entries), 0)]                                  # G3
    for e in entries:
        out += e.words()
    return out


def read_table(words):
    n = (words[0] >> 18) & 0x3FFFF                                   # TCTLD+.28
    at = words[0] >> 46
    return [Entry.read(words[at + 3 * k:at + 3 * k + 3]) for k in range(n)]


def write_library(records):
    out = []
    for r in records:
        out += [len(r)] + list(r)                                    # G1, G2
    return out


def read_library(words):
    records, at = [], 0
    while at < len(words):
        n = words[at]
        if not n or at + 1 + n > len(words):
            raise ValueError(f"no record at word {at} of the library")
        records.append(words[at + 1:at + 1 + n])
        at += 1 + n
    return records


# ---- the generator loader, JLOAD (p.249) ------------------------------
def _field(cols, at, n):
    """n bits of a card from bit `at`, the MCP loader's numbering."""
    v = 0
    for k in range(at, at + n):
        v = (v << 1) | ((cols[k // 12] >> (11 - k % 12)) & 1)
    return v


def kind(card):
    """What a card is to the librarian.  A Hollerith card is a string; a binary
    card is 80 twelve-bit columns, its class punched in column 1."""
    if isinstance(card, str):
        return "C" if card[:1] == "C" else "text"
    return {0b111: "origin", 0b101: "flow", 0b1101: "transfer"}.get(card[0], "other")


def load_deck(cards):
    """(the generator's words, how many cards were used).  Stops at the transfer
    card.  Raises LibraryError with p.231's reason."""
    size = (LIMIT - ORIGIN) * 64
    mem = bytearray(size)
    at, high, last, seen, first = None, 0, 0, None, True

    def bad(reason):
        raise LibraryError(f"ERROR IN BINARY {reason}",
                           f"LAST CORRECT SEQUENCE NUMBER WAS {last:o}")

    def store(where, bits, reason):
        nonlocal high
        a = where - ORIGIN * 64
        if a < 0 or a + len(bits) > size:
            bad(reason)
        mem[a:a + len(bits)] = bits
        high = max(high, a + len(bits))

    for i, card in enumerate(cards):
        what = kind(card)
        if what == "C":
            at_c, halves = c_card(card, bad)
            if at_c is None:
                if at is None:
                    bad("C CARD OUT OF RANGE.")
                at_c = at
            for h in halves:
                if h is not None:
                    store(at_c, [(h >> (31 - k)) & 1 for k in range(32)], "C CARD OUT OF RANGE.")
                at_c += 32
            at = at_c
            continue
        if what == "text" and card[:1] == "B":
            bad("NO TRANSFER CARD.")            # the deck ran out: HEDBT is on
        if what in ("text", "other"):
            bad("UNIDENTIFIABLE CARD.")
        seq = card[2]
        if seen is not None and seq != (seen + 1) & 0xFFF:
            bad("A CARD IS OUT OF SEQUENCE.")
        if card[3] and card[3] != checksum(card):
            bad("CHECKSUM ERROR.")
        if what == "transfer":
            if not high:                            # no reason printed fits better
                bad("ORIGIN IS OUT OF RANGE.")
            words = []
            for w in range(-(-high // 64)):
                words.append(int("".join(map(str, mem[64 * w:64 * w + 64])), 2))
            return words, i + 1
        if what == "origin":
            n, origin, skip = _field(card, 50, 10), _field(card, 60, 24), _field(card, 84, 24)
            if n > 23 * 32:
                bad("BITS TO LOAD GREATER THAN 23 HALF WORDS.")
            if (first and origin != ORIGIN * 64) or not ORIGIN * 64 <= origin < LIMIT * 64:
                bad("ORIGIN IS OUT OF RANGE.")
            first = False
            zero, after = _field(card, 48, 1), _field(card, 49, 1)
            why = "(ORIGIN PLUS MODIFIERS) IS OUT OF RANGE."
            at = origin
            if skip and not after:
                store(at, bytes(skip) if zero else b"", why)
                at += skip
            store(at, [_field(card, 116 + k, 1) for k in range(n)], why)
            at += n
            if skip and after:
                if zero:
                    store(at, bytes(skip), why)
                at += skip
            if at > LIMIT * 64:
                bad(why)
        else:
            if at is None:
                bad("FLOW CARD IS OUT OF RANGE.")
            store(at, [_field(card, 52 + k, 1) for k in range(800)], "FLOW CARD IS OUT OF RANGE.")
            at += 800
        last = seen = seq
    bad("NO TRANSFER CARD.")


def c_card(card, bad):
    """C28-6379 p.21's C card: an octal origin in 2-9 (blank: a continuation) and
    four half-words, xxxxxx.xx HH, from columns 12, 28, 44 and 60."""
    card = card.ljust(80)
    try:
        o = card[1:9]
        at = None if not o.strip() else int(o[:6], 8) * 64 + int(o[7], 8) * 8
        halves = []
        for c in (11, 27, 43, 59):
            f = card[c:c + 12]
            halves.append(None if not f.strip() else
                          (int(f[:6], 8) << 14) | (int(f[7:9], 8) << 8) | int(f[10:12], 16))
    except ValueError:
        bad("UNIDENTIFIABLE CARD.")
    return at, halves


# ---- the librarian (pp.240-250) ---------------------------------------
PARAMETER = "PARAMETER ERROR. NOT EXECUTABLE."
LOGICAL = "LOGICAL ERROR. NOT EXECUTABLE."


class Update:
    """One UPDATE-30 run's librarian requests.  `areas` maps type area names to
    their words, and is replaced only when a library's update succeeds."""

    def __init__(self, areas):
        self.areas, self.done, self.printed = areas, set(), []

    def run(self, deck):
        """A change deck's HED,LIB sections.  A card is a string, or 80 columns."""
        i = 0
        while i < len(deck):
            f = self.hed(deck[i])
            if not f or len(f) < 3 or f[1] != "LIB":
                raise ValueError(f"card {i} is not a HED,LIB card, all that is done here")
            j = i + 1
            while j < len(deck) and not self.hed(deck[j]):
                j += 1
            self.library(f[2], deck[i + 1:j])
            i = j
        return self.areas

    @staticmethod
    def hed(card):
        """p.229: B in column 1, HED from column 10."""
        if isinstance(card, str) and card[:1] == "B" and card[9:13] == "HED,":
            return [x.strip() for x in card[9:72].split(",")]
        return None

    # STARTA
    def library(self, name, cards):
        if name not in TABLES:
            raise LibraryError("ILLEGAL CONDITION, LIBRARY DOES NOT EXIST.", name)
        if name in self.done:
            raise LibraryError("ILLEGAL CONDITION, LIBRARY HAS ALREADY BEEN UPDATED.", name)
        self.done.add(name)
        self.new_library = name not in self.areas                    # PG20
        old = [] if self.new_library else read_library(self.areas[name])
        self.table = [] if self.new_library else read_table(self.areas[TABLES[name]])
        self.fresh, self.pg1, self.arrange = [], False, False
        self.name, self.dropped = name, []
        if cards:
            i = 0
            while i < len(cards):                                    # RETURN
                i += self.command(cards[i], cards[i + 1:])
        self.leave(old, bool(cards))

    def command(self, card, rest):
        """One control card.  Returns the cards it used, with its deck."""
        text = card[9:72] if isinstance(card, str) else ""
        op = text.split(",")[0].split(" ")[0]
        arg = text[len(op) + 1:] if text[len(op):len(op) + 1] == "," else ""

        def wrong(message, why):
            raise LibraryError(message, f"{text.rstrip()}: {why}")

        def name(s, end):
            """ONFDR's (a comma ends it) and NNFDR's (a blank does), p.249."""
            i = s.find(end)
            n = s if i < 0 else s[:i]
            if not n.strip() or n[0] == " " or len(n) > 8:
                wrong(PARAMETER, "name too long or blank")
            return n, "" if i < 0 else s[i + 1:]

        def find(n):                                                 # FDTNM
            return next((e for e in self.table if e.name == n and DELETED not in e.bits), None)

        def need(n):
            return find(n) or wrong(LOGICAL, "name not in the table of contents")

        def add(e):                                                  # ADNTY
            if len(self.table) >= MAX_ENTRIES:
                raise LibraryError("TABLE OVERFLOW. LIMIT IS 200 ENTRIES PER LIBRARY.",
                                   self.name)
            self.table.append(e)

        if op == "SMADDMAC":
            n, _ = name(arg, " ")
            if find(n):
                wrong(LOGICAL, "name duplicated")
            words, used = load_deck(rest)
            add(Entry(n, self.putt(words), 0, {ADDED}, len(words)))
            self.pg1 = True
            self.no_arrange()
            return 1 + used
        if op == "SMREPLAC":
            n, _ = name(arg, " ")
            if self.new_library:
                wrong(LOGICAL, "new library being generated")
            e = need(n)
            if e.bits & {ADDED, REPLACED, SYNONYM}:
                wrong(LOGICAL, "a new or a replaced generator, or a synonym")
            words, used = load_deck(rest)
            e.record, e.size = self.putt(words), len(words)
            e.bits.add(REPLACED)
            self.pg1 = True
            self.no_arrange()
            return 1 + used
        if op == "SMDELETE":
            n, _ = name(arg, " ")
            e = need(n)
            if e.bits & {ADDED, REPLACED, NEWSYN}:
                wrong(LOGICAL, "a new or replaced generator, or a new synonym")
            e.bits.add(DELETED)
            e.bits.discard(RENAMED)                                  # G9
            for s in self.table:                                     # DEL4
                if s.parent == n and DELETED not in s.bits:
                    s.bits.add(DELETED)
                    s.bits.discard(RENAMED)
            return 1
        if op == "SMYNONYM":
            a, more = name(arg, ",")
            p = need(a)
            b, _ = name(more, " ")
            if find(b):
                wrong(LOGICAL, "synonym already in the table of contents")
            if SYNONYM in p.bits:
                wrong(LOGICAL, "the parent is a synonym")            # G6
            p.bits.add(HASSYN)
            add(Entry(b, 0, 0, {NEWSYN, SYNONYM}, parent=a))
            return 1
        if op == "SMUPDATE":
            a, more = name(arg, ",")
            e = need(a)
            if SYNONYM in e.bits:
                wrong(LOGICAL, "updating a synonym")
            x = more.split(" ")[0]
            if not x.isdigit() or len(x) > 4 or not 1 <= int(x) <= 1000:
                wrong(PARAMETER, "sort field zero or greater than 1000")
            e.sort = int(x)
            return 1
        if op == "SMRENAME":
            a, more = name(arg, ",")
            e = need(a)
            b, _ = name(more, " ")
            if find(b):
                wrong(LOGICAL, "new name already in the table of contents")
            if e.bits & {ADDED, REPLACED, NEWSYN, RENAMED}:
                wrong(LOGICAL, "a new, replaced, new synonym or already renamed name")
            # Fig. 138: the renamed bit, then words 2 and 3 into a new entry.
            new = Entry(b, e.record, e.sort, e.bits | {RENAMED}, e.size, e.parent)
            add(new)
            e.bits |= {DELETED, RENAMED}
            e.renamed_to = b
            for s in self.table:
                if s.parent == a:
                    s.parent = b
            return 1
        if op == "SMARANGE":
            self.arrange = True
            self.no_arrange()
            return 1
        wrong(PARAMETER, "not a librarian command")

    def no_arrange(self):
        """p.229: SMARANGE "may not be used during an update in which SMADDMAC or
        SMREPLAC have also been used", in either order; nor with PG20 (p.245)."""
        if self.arrange and (self.pg1 or self.new_library):
            raise LibraryError("SMARANGE MAY NOT BE REQUESTED WITH SMADDMAC OR SMREPLAC.",
                               self.name)

    def putt(self, words):
        self.fresh.append(words)
        return len(self.fresh)                                       # PUTER

    # EXIT, ALPH, TAPMRG or ARNG, RAPUP
    def leave(self, old, changed):
        t = self.table
        say = self.printed.append

        def heading(text, es):
            if es:
                say(text)
                for e in es:
                    say("  " + e)

        heading("RENAMED", [f"{e.name:<8} {e.renamed_to}" for e in t
                            if {DELETED, RENAMED} <= e.bits])
        heading("DELETED", [e.name for e in t if DELETED in e.bits and RENAMED not in e.bits])
        t = sorted((e for e in t if DELETED not in e.bits), key=lambda e: iqs_word(e.name))
        if not t:
            raise LibraryError("ILLEGAL SITUATION -- LIBRARY IS EMPTY.", self.name)
        parents = {e.parent for e in t if e.parent is not None}
        for e in t:
            if e.name not in parents:
                e.bits.discard(HASSYN)
        heading("REPLACED", [e.name for e in t if REPLACED in e.bits])
        heading("ADDED", [e.name for e in t if ADDED in e.bits])
        heading("SYNONYMS", [f"{e.name:<8} {e.parent}" for e in t if NEWSYN in e.bits])
        records = list(self.fresh)
        real = [e for e in t if SYNONYM not in e.bits]
        olds = [e for e in real if not e.bits & {ADDED, REPLACED}]
        if self.arrange:
            order = sorted(olds, key=lambda e: e.sort)               # t is alphabetical
        else:
            order = sorted(olds, key=lambda e: e.record)
        for e in order:
            records.append(old[e.record - 1])
            e.record = len(records)
        for e in t:
            e.bits -= set(TEMPORARY)
        say(f"{self.name} CONTENTS")                                 # REVUE
        for e in t:
            say(f"  {e.name:<8} " + (f"SYNONYM OF {e.parent}" if e.parent is not None else
                                     f"RECORD {e.record}  SORT {e.sort}  SIZE {e.size}"))
        if changed:
            self.areas = dict(self.areas)
            self.areas[self.name] = write_library(records)
            self.areas[TABLES[self.name]] = write_table(t)
            say(f"{self.name} LIBRARY UPDATE WAS SUCCESSFUL")


# ---- SMAC I's library ---------------------------------------------------
def control(text):
    """A library control card: punched starting in column 10 (p.229)."""
    return " " * 9 + text


def hed_lib(name):
    return "B        HED,LIB," + name


def generator_deck(text):
    """A compiled generator's STRAP text -> its binary deck, by the host STRAP II:
    the binary cards alone, since JLOAD knows no B card (p.241 (7))."""
    from strap2 import compile_cards
    from strap2.cards import deck_cards
    p2 = compile_cards(deck_cards(text))
    bad = [m for m in p2.msg.items if m[3]]
    if bad or 41 in p2.comrec_errors():
        raise ValueError(f"the generator does not assemble: {bad[:3]}")
    return p2.punch.images()


def smac_change_deck(library, name="LSMACONE"):
    """The deck that builds a library type area from a smac.Library: SMADDMAC and
    a deck for each generator, SMYNONYM for each further operation that calls
    it (J28-6128 p.2's N to 1).  A name has eight characters at most (p.249),
    where J28-6128 p.1 allows an operation nine: such a one is refused."""
    import smac7030_build as build
    q = build.shell_symbols()
    deck, first = [hed_lib(name)], {}
    for op, g in library.gens.items():
        if len(op) > 8:
            raise ValueError(f"{op}: a library name has at most eight characters (p.249)")
        if id(g) in first:
            deck.append(control(f"SMYNONYM,{first[id(g)]},{op}"))
            continue
        first[id(g)] = op
        deck.append(control(f"SMADDMAC,{op}"))
        deck += generator_deck(build.compile_generator(g, q, library))
    return deck


def prosa_extra(areas, path):
    """The type areas as strap/prosa_dict.py's PROSA_EXTRA reads them, so that a
    PROSA tape carries them (set PROSA_EXTRA=path)."""
    import json
    with open(path, "w") as fh:
        json.dump({"areas": [[n, [f"{w:x}" for w in ws]] for n, ws in areas.items()]}, fh)
