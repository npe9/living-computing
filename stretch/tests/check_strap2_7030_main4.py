#!/usr/bin/env python3
"""check_strap2_7030_main4.py -- the 7030 STRAP II's MAIN, Boxes 40-53, the
symbol entry (decks/strap2_7030.strap, step 4c; Charts AC p.16, AD p.17,
text p.25, MULTI's chart RE p.126 and p.127, read in the ink 2026-12-02),
run on the Bluespec model, its symbol table compared bit for bit with the
host STRAP II's.

WHAT RUNS.  The driver (NOT part of the reconstruction) gives STRAP II a
symbol table area (ISYMBA, ISYMLM, IVLEA; STINIT), then calls MAIN once a
statement over named and unnamed card blocks, and records after each: MSTAT,
Bop, $5, MMSG, Ibuffw, FIOD, MFIELD and the unit (its eight words and the
coded expressions).  At the end it copies SYMCB and the universal block.

THE ORACLES.
  table   the host Pass 1 (strap2/pass1.py) on the same cards, its symbol
          table (symtab.py, TABMAN's layout) laid at the deck's addresses
          (SymbolTable's bottom, ucb, cb, fw, limit): the control block's
          FW, ID, LW, TO, TM, TEC, EL, AL, ADDL and N; Auvtab and Auvbot;
          the dictionary from FW to LW + EL; the vle table from Auvbot to
          Auvtab.  All bit for bit.  FX and DX are not compared: they hold
          the last call's answer, and the host enters each symbol at the
          first unit of its block where the deck (Box 52A) enters it at the
          last.
  units   Boxes 2-39 as check_strap2_7030_main2.py's Guide and boxes27_39()
          work them, with Box 41's ZIFNME and ZINAME on the first unit of a
          named block: all eight words, status, messages, $5, Ibuffw and the
          coded bits.  And ZIFNME, ZINAME against the host's units.
  PINNED, where the two differ (2):
  The host's DRZ(N),1 unit after SEMI's "B,A;": the host never turns
  Fblena off, so the false semicolon after a real one takes its "on, on"
  row (docs/strap2/pass1.md, Boxes 9H-9G) and makes a unit; the deck takes
  the "on, off" row: no unit, the entry made.  OPEN for the host.
  SELF's block
  "+,1;+(BU,SELF),2".  The host enters SELF at the block's first unit, so
  the second statement's dds finds it and VALUE marks it referenced (ZST24,
  p.33); the deck enters it at the block's end (Box 52A, p.25: "only at the
  end of a card block can MAIN be sure that the entire name has been
  collected"), so the dds does not find it.  The host's bit is checked on,
  the deck's off, and the host's is cleared before the table compare.

THE CASES.  Inserts before, between and after; names of 8 characters and
over 8 (p.44's third form), a name that begins a longer one, in both orders;
a name continued on a continuation card and one with blanks in it (p.205);
the fields carried over (p.25): an evaluated dds, symbolic field length and
byte size (ZFLX, ZBSX in the vle), the length of binary output, MFDTAB's
fixed data; MULTI's contradictory case (two labels, chart RE Boxes 1-11)
for an 8-character name and an 11-character one (Boxes 4-6: no rest in its
vle); a block of two statements (the entry from the first unit, entered at
the second's false semicolon); a block ended by a real semicolon (Boxes
9H-9G: the false one makes the entry and no unit); MJFLD's look-up of a dds
symbol: undefined, a label defined earlier (ZST24), one defined later.

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.

30 statements in 28 card blocks, 24 symbols, a vle table of 10,122 bits;
1.78M model steps, about 22 seconds once the model is built.

MEASURED INJECTIONS, 2026-12-02, each into a copy of the deck (the deck
itself untouched; STRAP2_7030_DECK points the test at the copy); control:
every check passes.  "units" the units checks, "table" the table checks.
  1 Box 41: ZINAME not stored          FAIL units (both)
  2 MSKEY: a bare length, no 64        FAIL table: SYMCB (N 23: LONGNAME
    minimum                            found as LONGNAMEXY's prefix), the
                                       dictionary, the vle table
  3 MSADD: blanks kept in the name     FAIL table: Auvtab, the dictionary,
                                       the vle table; the MULTI check
  4 MULTI: the old entry not marked    FAIL the vle table, the MULTI check
  5 ZFLX not pointed                   FAIL the vle table
  6 MJFLD: no ZST24 on a found label   FAIL the vle table, the p.33 check
  7 Box 50 ignores Fblend (ADDORD at   FAIL the run (halt 13)
    every unit)
  8 Boxes 9H-9G not written            FAIL the run (31 records: the false
                                       semicolon's status 4)
  9 Box 48 leaves Fname on             FAIL units (both), the vle table
 10 MULTI's vle given a rest (n 2)     FAIL the vle table
 11 no dds from ZILBO                  FAIL the vle table
 12 MFDTAB: VF's dds as CF's           FAIL the vle table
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
import strap2                                       # noqa: E402
from strap2 import optab7030 as O                   # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2 import symtab as S                      # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from check_strap2_7030 import BSV, card, iqs_words  # noqa: E402
from check_strap2_7030_main2 import Guide, boxes27_39, unit_field  # noqa: E402
from check_strap2_7030_main3 import split_top       # noqa: E402
import printed_ops                                  # noqa: E402

DECK = os.environ.get("STRAP2_7030_DECK",
                      os.path.join(HERE, "..", "decks", "strap2_7030.strap"))
MODULE = "StretchStrap2x7030Main4Tb" + os.environ.get("STRAP2_7030_TAG", "")
STEPS = 100000000
UNITW = 8 + 40
HEAD = 7
REC = HEAD + UNITW
VWORDS = 160                # the vle table's area
DWORDS = 80                 # the dictionary's area
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


# A card block: (the name fields of its cards, the statement fields of its
# cards).  One card unless a name or statement goes on.
BLOCKS = [
    (["MIDDLE"], ["LX,$1,A"]),
    (["ALPHA"], ["B,A"]),                       # before
    (["ZETA"], ["+,A"]),                        # after; still ambiguous
    ([""], ["LX,$1,A"]),                        # unnamed between
    (["BETA"], ["L(BU,8),X"]),                  # an evaluated dds
    (["GAMMA"], ["+(BU,FL,BS),X"]),             # ZFLX and ZBSX
    (["DELTA"], ["+(BU,ALPHA),X"]),             # ALPHA found: ZST24
    (["EPS"], ["+(BU,OMEGA),X"]),               # OMEGA not yet: not found
    (["OMEGA"], ["B,0"]),
    (["LONGNAME", "XY"], ["B,", "0"]),          # 10 characters, continued
    (["LONGNAME"], ["B,1"]),                    # 8, a prefix of the one before
    (["ABCDEFGH"], ["B,2"]),                    # 8 first ...
    (["ABCDEFGH", "IJ"], ["B,", "3"]),          # ... then the longer one
    (["A B C"], ["B,4"]),                       # blanks: ABC
    (["XWN"], ["XW,A"]), (["VFN"], ["VF,A"]), (["CFN"], ["CF,A"]),
    (["RFN"], ["RF,A"]), (["CWN"], ["CW,A"]), (["INDN"], ["INDMK,A"]),
    (["FLOAT"], ["+(N),A"]),                    # settled by its dds
    (["ALPHA"], ["B,5"]),                       # MULTI: contradictory
    (["LONGNAME", "XY"], ["B,", "6"]),          # MULTI, 10 characters
    (["TWO"], ["LX,$1,X;B,Y"]),                 # two units: the first's fields
    (["SEMI"], ["B,A;"]),                       # a real semicolon ends it
    (["SELF"], ["+,1;+(BU,SELF),2"]),           # PINNED (header)
    (["AAAA"], ["B,7"]),                        # before everything
]


def cards_of(names, stmts):
    return [card(" " if i == 0 else "*", n, t) for i, (n, t) in enumerate(zip(names, stmts))]


def statements():
    """(block number, first in block, named, statement text) for each record
    the deck makes, in order: a block's text cut at its semicolons; a real
    semicolon at the end makes no statement (Boxes 9H-9G)."""
    out = []
    for b, (names, stmts) in enumerate(BLOCKS):
        text = "".join(stmts)
        parts = text.split(";")
        if parts[-1] == "":
            parts = parts[:-1]
        for k, p in enumerate(parts):
            out.append((b, k == 0, bool(names[0].strip()), p))
    return out


def parse(stmt):
    """'OP(g1)(g2),f1,f2' -> (OP, [g1, g2], [f1, f2])."""
    pieces = split_top(stmt)
    head, fields = pieces[0], pieces[1:]
    op = head.split("(", 1)[0]
    groups, rest, depth, cur = [], head[len(op):], 0, ""
    for ch in rest:
        if ch == "(" and depth == 0:
            depth, cur = 1, ""
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                groups.append(cur)
                continue
        cur += ch
    return op, groups, fields


DRIVER = """START   SIC, XINLK
        B, XINPUT
        L(BU,24), KDICT
        ST(BU,24), ISYMBA
        L(BU,24), KDLIM
        ST(BU,24), ISYMLM
        L(BU,24), KVLE
        ST(BU,24), IVLEA
        SIC, STLK
        B, STINIT
        LVI, $9, OUTR
MD1     SV, $9, MDP
        LVI, $9, UNITA
        SV, $9, IBUFFW
        L(BU,24), ULIM
        ST(BU,24), IBUFLM
        L(BU,64), MZERO
""" + "".join(f"""        ST(BU,64), UNITA+{k}.0
""" for k in range(8, UNITW)) + """        SIC, MAINLK
        B, MAIN
        LV, $9, MDP
        L(BU,24), MSTAT
        KI(BU,24), 1
        BAE, DONE
        ST(BU,24), 0.0($9)
        L(BU,64), BOP
        ST(BU,64), 1.0($9)
        SV, $5, 2.0($9)
        L(BU,64), MMSG
        ST(BU,64), 3.0($9)
        L(BU,64), IBUFFW
        ST(BU,64), 4.0($9)
        L(BU,64), FIOD
        ST(BU,64), 5.0($9)
        L(BU,64), MFIELD
        ST(BU,64), 6.0($9)
""" + "".join(f"""        L(BU,64), UNITA+{k}.0
        ST(BU,64), {HEAD + k}.0($9)
""" for k in range(UNITW)) + """        V+I, $9, {rec}.0
        M+1(BU,24), OUTN
        B, MD1
DONE    L(BU,64), SYMCB
        ST(BU,64), SNAP
        L(BU,64), SYMCB+1.0
        ST(BU,64), SNAP+1.0
        L(BU,64), SYMCB+2.0
        ST(BU,64), SNAP+2.0
        L(BU,64), SYMCB+3.0
        ST(BU,64), SNAP+3.0
        L(BU,64), AUVTAB
        ST(BU,64), SNAP+4.0
        BEW, $
        CNOP
MDP     DD(BU,64), 0
ULIM    XW, UNITA+{unitw}.0, 0, 0
KDICT   XW, DICTA, 0, 0
KDLIM   XW, DICTA+{dwords}.0, 0, 0
KVLE    XW, VLEA, 0, 0
UNITA   DRZ(BU,64), {unitw}
OUTN    DD(BU,64), 0
SNAP    DRZ(BU,64), 5
OUTR    DRZ(BU,64), {n}
VLEA    DRZ(BU,64), {vwords}
DICTA   DRZ(BU,64), {dwords}
"""


def deck_text(cards, n_rec):
    src = open(DECK).read()
    rows = []
    for c in cards:
        rows += [f"        DD(BU,64), (16){w:016X}" for w in iqs_words(c)]
    src = src.replace("INX     XW, INB, 0, 0\n", f"INX     XW, INB, {len(cards)}, 0\n", 1)
    assert src.endswith("        END\n")
    return (src[:-len("        END\n")] + "\n".join(rows) + "\n" +
            DRIVER.format(n=REC * (n_rec + 2), rec=REC, unitw=UNITW, vwords=VWORDS,
                          dwords=DWORDS) + "        END, START\n")


def words_bits(mem, at, n):
    """n bits from bit address `at` of a {word: value} memory, as a string."""
    out = []
    for k in range(at, at + n, 64):
        take = min(64, at + n - k)
        w0, b0 = divmod(k, 64)
        v = (mem.get(w0, 0) << 64 | mem.get(w0 + 1, 0)) >> (128 - b0 - take)
        out.append(bits_of(v & ((1 << take) - 1), take))
    return "".join(out)


def main():
    tb = O.Tables(printed_ops.optab_names()).layout()
    guide = Guide(tb)
    cards = [c for names, stmts in BLOCKS for c in cards_of(names, stmts)] + \
        [card(" ", "", "END")]
    stmts = statements() + [(len(BLOCKS), True, False, "END")]
    n_rec = len(stmts)
    text = deck_text(cards, n_rec)
    p2 = strap2.compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
    sym = lambda n: p2.val.symbol_value(p2.st.search(n))[0]          # noqa: E731
    word = lambda n: sym(n) // 64                                      # noqa: E731
    out, ua = word("OUTR"), word("UNITA")
    vlea, dicta, snap = sym("VLEA"), sym("DICTA"), word("SNAP")
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, MODULE + ".strap")
        with open(path, "w") as fh:
            fh.write(text)
        first = word("OUTN")
        last = word("DICTA") + DWORDS
        args = [os.path.join(HERE, "run_program.sh"), path, MODULE, "ASM=strap2",
                f"DUMP={first},{last - first}",
                f"STEPS={STEPS}", f"CYCLES<={STEPS}",
                f"FASTLOAD={os.path.join(tmp, MODULE + '.hex')}",
                f"ERRC:{word('ERRC')}=0x0"]
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
    for name in os.listdir(BSV):            # by exact name, never a glob
        if name in (MODULE + ".bsv", MODULE + "_sim", MODULE + "_sim.so"):
            os.remove(os.path.join(BSV, name))
    o = r.stdout
    if r.returncode or "step cap" in o or not re.search(r"^PASS ERRC", o, re.M):
        tail = [ln for ln in (o + r.stderr).splitlines()
                if re.search(r"ERRC|FAIL|cap|cycles|rror|HALT", ln) and "Warning" not in ln]
        check("the run: ERRC 0, within the step cap", tail[-12:], "ok")
        return
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", o)}
    n_out = mem.get(word("OUTN"), 0) >> 40
    check(f"the run: a record a statement ({n_rec})", n_out, n_rec)
    if n_out != n_rec:
        return
    recs = [[mem.get(out + REC * k + j, 0) for j in range(REC)] for k in range(n_out)]

    # -- the host, its table at the deck's addresses ------------------------
    st = S.SymbolTable(bottom=vlea, ucb=sym("AUVTAB"), cb=sym("SYMCB"), fw=dicta, limit=dicta)
    p1 = Pass1(cards, symtab=st)
    p1.run()
    hunits = list(p1.units.intin())
    # PINNED: the host keeps Fblena on (it has no reset, docs/strap2/pass1.md
    # section 8 item 9), so SEMI's false semicolon is its "on, on" row and
    # makes a DRZ(N),1 unit; the deck makes none (the "on, off" row).
    k = next(i for i, x in enumerate(stmts) if BLOCKS[x[0]][0] == ["SEMI"]) + 1
    from strap2 import optable as T
    extra = T.ENTRIES[p1.units.get(hunits[k], U.ZIOPX)].name
    del hunits[k]
    check("the host: a unit a statement and no message, but for one DRZ unit after "
          "SEMI's real semicolon (PINNED)",
          (len(hunits), [m for m, *_ in p1.msg.items], extra), (n_rec, [], "DRZ"))

    # -- units -------------------------------------------------------------
    bad_g, bad_h, statuses, digit = [], [], {}, 0
    for i, (b, first, named, s) in enumerate(stmts):
        r = recs[i]
        st_, mmsg = r[0] >> 40, r[3]
        msgs = {k for k in range(64) if mmsg >> (63 - k) & 1}
        unit = r[HEAD:HEAD + 8]
        statuses[st_] = statuses.get(st_, 0) + 1
        op, groups, fields = parse(s)
        g = guide.box26(op, groups)
        g_st, g_msgs, g_loc, g_unit, g_coded = boxes27_39(guide, *g, fields, ib=(ua + 8) * 64)
        g_unit = list(g_unit)
        if first and named and g_st == 0:
            digit = (digit + 1) % 10
            g_unit[1] |= 1 << 6                     # ZIFNME, bit 57
            g_unit[3] |= digit << 32                # ZINAME, bits 28-31
        got_coded = "".join(bits_of(w, 64) for w in r[HEAD + 8:])[:len(g_coded)]
        got = (st_, sorted(msgs), r[2] >> 40, [hex(w) for w in unit], got_coded)
        want = (g_st, sorted(g_msgs), g_loc << 6, [hex(w) for w in g_unit], g_coded)
        if g_st == 0:
            got += (r[4] >> 40,)
            want += ((ua + 8) * 64 + len(g_coded),)
        if got != want:
            bad_g.append((s, got, want))
        hu = hunits[i]
        for f in ("ZIFNME", "ZINAME"):
            if g_st == 0 and unit_field(unit, getattr(U, f)) != p1.units.get(hu, getattr(U, f)):
                bad_h.append((s, f, unit_field(unit, getattr(U, f)),
                              p1.units.get(hu, getattr(U, f))))
    check(f"units: {n_rec} statements, status, messages, $5, the eight words (Box 41's "
          "ZIFNME and ZINAME on a named block's first unit), Ibuffw, the coded bits",
          bad_g[:3], [])
    check("units: ZIFNME and ZINAME equal the host's", bad_h[:4], [])
    check("statuses: every statement 0 but END (12)", statuses, {0: n_rec - 1, 12: 1})

    # -- the table -----------------------------------------------------------
    cb = [mem.get(snap + k, 0) for k in range(4)]
    auv = mem.get(snap + 4, 0)
    hm = st.mem
    selff = st.dictionary.get("SELF")
    pinned = (st.get(selff, "ZST24") if selff else None)
    if selff:
        st.put(selff, "ZST24", 0)
    hcb = [hm.get(sym("SYMCB") + 64 * k, 64) for k in range(4)]
    check("table: SYMCB's FW, ID, LW, TO, TM, TEC (word 2) and EL, AL, ADDL, N (word 3)",
          [hex(cb[2]), hex(cb[3])], [hex(hcb[2]), hex(hcb[3])])
    m24 = 0xFFFFFF00FFFFFF00
    check("table: Auvtab and Auvbot", hex(auv & m24), hex(hm.get(sym("AUVTAB"), 64) & m24))
    fw, lw = cb[2] >> 40, (cb[2] >> 8) & 0xFFFFFF
    el = cb[3] >> 48
    n = lw + el - fw
    check(f"table: the dictionary, {n // el} entries, bit for bit",
          words_bits(mem, fw, n), hm.get_str(fw, n))
    top = auv >> 40
    check(f"table: the vle table, {top - vlea} bits, bit for bit",
          words_bits(mem, vlea, top - vlea), hm.get_str(vlea, top - vlea))
    names = [nm for nm, _ in st.dictionary.items()]
    check("PINNED: SELF's ZST24, the host's on (found at the block's second unit), the "
          "deck's off (entered at the block's end)",
          (pinned, (words_bits(mem, st.dictionary["SELF"] + 24, 1)
                    if selff else None)), (1, "0"))
    # the named behaviours
    f = st.dictionary
    sb = lambda nm, k, w=1: int(words_bits(mem, f[nm] + k, w), 2)         # noqa: E731
    check("p.33: ALPHA, found by DELTA's dds, is marked referenced (ZST24); OMEGA, "
          "entered after EPS's dds, is not", (sb("ALPHA", 24), sb("OMEGA", 24)), (1, 0))
    check("MULTI (chart RE Box 2): ALPHA and LONGNAMEXY marked contradictory (ZST23) "
          "in the dictionary's vle", (sb("ALPHA", 23), sb("LONGNAMEXY", 23)), (1, 1))
    gz = st.get(f["GAMMA"], "ZFLX"), st.get(f["GAMMA"], "ZBSX")
    check("p.25: GAMMA's ZFLX and ZBSX locate its symbolic dds expressions just after its "
          "349-bit function", (gz[0] - f["GAMMA"], gz[1] > gz[0]), (349, True))
    print(f"INFO statuses: {statuses}; {len(names)} symbols, vle table {top - vlea} bits")
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
