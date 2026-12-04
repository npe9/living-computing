#!/usr/bin/env python3
"""check_strap2_7030_main5.py -- the 7030 STRAP II's MAIN, step 4d's first
route: SYN (decks/strap2_7030.strap; chart AE p.18, Box 67 p.26, MQS chart
DE p.121 and text p.122 and p.27, MULTI's chart RE p.126 and p.127, read in
the ink 2026-12-03), run on the Bluespec model, its symbol table compared
bit for bit with the host STRAP II's.

WHAT RUNS.  As check_strap2_7030_main4.py (its driver and card blocks):
STINIT, then MAIN once a statement, a record each (MSTAT, Bop, $5, MMSG,
Ibuffw, FIOD, MFIELD, the unit), SYMCB and Auvtab at the end.  A second,
small run gives MULTI two SYN values only VALUE could compare and wants
the halt (ERRC 15).

THE ORACLES.
  table   the host Pass 1 (strap2/pass1.py) on the same cards, its table at
          the deck's addresses: SYMCB's words 2-3, Auvtab and Auvbot, the
          dictionary and the vle table, bit for bit, but for the pinned
          differences below.
  units   main2's Guide and boxes27_39() (since 4d it knows MQS: an unnamed
          SYN is message 43 and the unit as Box 26 left it; a named one has
          its coded expressions erased, ZIFALL off with an address, message
          44 without), Box 41's bits as main4; status, messages, $5, the
          eight words, Ibuffw, the coded bits.  MFIELD on every SYN row
          (Box 11: 1 with an address).  ZIFNME, ZINAME against the host's.
  PINNED, where the two differ (5):
  1 The order of a SYN's coded expressions in its vle.  The deck follows
    chart DE's boxes: the dds's symbolic f.l. and b.s. (Boxes 5-7), then
    the address (Box 12); the host (_form_symbol) puts the address first.
    Neither order is printed.  The test moves the host's pieces into the
    deck's order (and its ZEXPR, ZFLX, ZBSX with them) before the compare,
    after checking that the two orders are as said.  OPEN (the host's
    layout is CHOSEN; it is not changed: the corpus has SYN(BU,n)).
  2 "+(BU,S1),X": MJFLD finds a SYN and stops, status 10 (VALUE, step 5);
    the host evaluates S1 and marks it referenced (ZST24).  The host's bit
    is checked on, the deck's off, and the host's cleared before the
    compare.
  3 T3's "B,1;SYN,2": the SYN is the block's second unit, so Fname is off
    (Box 48) and MQS Box 1 gives message 43; the host's Fname is the
    block's and gives none.  OPEN for the host (p.25: "the DDI and SYN
    instructions, when used, must each have a name").
  4 S5's "SYN" (no address): Box 17 goes to Box 15, so ZIFALL stays on; the
    host turns it off.
  5 p.127's own example (A SYN,32.0 / A SYN(BU,32),32.0($2)): the host's
    VALUE finds the values equal (the legal case); the deck cannot, and
    halts 15 (the second run).

THE CASES.  A SYN with no dds, an evaluated dds, a symbolic f.l., both
symbolic; an instruction field right after a SYN; no address (44); no name
(43); MULTI's legal case (Boxes 12-23, 3-11) for a two-character name, an
eight and an eleven (Boxes 5-6), the old with a dds and the new without
(Box 16) and the reverse (Box 15); the contradictory case for two
integers (Box 13 NO), a SYN after a label (Box 12 NO) and a label after a
SYN (Box 1 NO); a dds naming a SYN; a SYN first in a two-unit block, and
second.

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.

27 records (26 statements in 24 card blocks, and END), 13 symbols, a vle
table of 8,912 bits; 1.44M model steps, about 22 seconds once the model is
built (the two runs side by side).

MEASURED INJECTIONS, 2026-12-03, each into a copy of the deck (the deck
itself untouched; STRAP2_7030_DECK points the test at the copy); control:
every check passes.  "units" is the units check, "host units" the ZIFNME
... check, "table" the table checks (SYMCB, Auvtab, the dictionary, the vle
table), "MULTI" the named MULTI checks.
  1 Box 67 never routes SYN (status 12)    FAIL nearly all: PINNED 5, units,
                                           host units, PINNED 1, 2, 3, 4,
                                           statuses, table, MQS Box 3, MULTI
  2 Box 1: no message 43                   FAIL units, the message-43 check
  3 Box 3: not marked a SYN                FAIL PINNED 5, PINNED 2 (status),
                                           statuses, table (Auvtab, the
                                           dictionary, the vle table), MQS
                                           Box 3, MULTI legal, 16, 5-6
  4 Boxes 4-7: the dds not moved           FAIL units, PINNED 1, table, MULTI
                                           legal, 16, 15, contradictory, 5-6
  5 Box 8: the unit's area not stepped     FAIL units
    back
  6 Box 11: MFIELD not stepped             FAIL units
  7 Box 13: ZIFALL left on                 FAIL units, host units
  8 Box 14: Bcfldx not put back            FAIL units
  9 Box 49: MSYFRM over MQS's Msyte        FAIL PINNED 5, 2, 1, statuses,
                                           table, MQS Box 3, every MULTI check
 10 Box 49: no check digit for a SYN       FAIL the vle table
 11 Box 52: ZEXPR not pointed (stored      FAIL the run (an ERRC halt)
    over MTMP)
 12 Box 17: no absolute 0                  FAIL the vle table
 13 Box 13 always NO (never legal)         FAIL table (Auvtab, dictionary,
                                           vle table), MULTI legal, 16,
                                           contradictory, 5-6
 14 MSVEQ: two integers equal              FAIL PINNED 5, the dictionary,
                                           the vle table, MULTI contradictory
 15 MSVEQ: no halt 15                      FAIL PINNED 5
 16 Box 16: the old dds not taken          FAIL the vle table, MULTI Box 16
 17 Boxes 20-22: no ZOLDF                  FAIL the vle table, MULTI legal
 18 no ZST22                               FAIL the vle table, MULTI legal
 19 Boxes 5-6: no rest of the name         FAIL the vle table, MULTI 5-6
 20 Box 10: the dictionary not repointed   FAIL the dictionary, the vle
                                           table, MULTI legal
 21 MSYFRM: MSYOE not cleared (a label     FAIL the vle table
    after a SYN)
 22 MQS: MFIELD not zeroed on entry        FAIL units
Not covered by any injection: Box 14's Bcfxtx put back (MAIN Box 2 sets it
again before anything reads it) and GFSTE (nothing reads it yet).
"""
import concurrent.futures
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
from strap2 import optable as T                     # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2 import symtab as S                      # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from check_strap2_7030 import BSV, card             # noqa: E402
from check_strap2_7030_main2 import Guide, boxes27_39, unit_field, field_bits  # noqa: E402
from check_strap2_7030_main4 import (cards_of, parse, deck_text, words_bits,  # noqa: E402
                                     HEAD, REC, DWORDS)
import printed_ops                                  # noqa: E402

MODULE = "StretchStrap2x7030Main5Tb" + os.environ.get("STRAP2_7030_TAG", "")
STEPS = 100000000
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


BLOCKS = [
    (["S1"], ["SYN,5"]),                        # no dds
    (["S2"], ["SYN(BU,8),X"]),                  # an evaluated dds
    (["S3"], ["SYN(BU,FL),X+2"]),               # a symbolic f.l. (PINNED 1)
    (["S4"], ["SYN(BU,FL,BS),Y+1"]),            # both (PINNED 1)
    ([""], ["LX,$1,A"]),                        # an instruction field after
    (["S5"], ["SYN"]),                          # no address: 44 (PINNED 4)
    ([""], ["SYN,3"]),                          # no name: 43
    (["S1"], ["SYN,5"]),                        # MULTI legal: equal bits
    (["S2"], ["SYN,X"]),                        # legal; the old's dds holds
    (["S1"], ["SYN(BU,4),5"]),                  # legal; the new's dds (Box 15)
    (["S6"], ["SYN,1"]), (["S6"], ["SYN,2"]),   # contradictory: Box 13 NO
    (["L1"], ["B,1"]), (["L1"], ["SYN,1"]),     # Box 12 NO
    (["S7"], ["SYN,7"]), (["S7"], ["B,7"]),     # Box 1 NO
    (["SYNLONGN", "AME"], ["SYN,", "9"]),       # 11 characters ...
    (["SYNLONGN", "AME"], ["SYN,", "9"]),       # ... legal: Boxes 5-6
    (["EIGHTCHR"], ["SYN,A+1"]), (["EIGHTCHR"], ["SYN,A+1"]),   # legal, 8
    ([""], ["+(BU,S1),X"]),                     # MJFLD finds a SYN: 10 (PINNED 2)
    (["T2"], ["SYN,4;B,1"]),                    # a SYN first in its block
    (["T3"], ["B,1;SYN,2"]),                    # ... and second (PINNED 3)
    (["AAAA"], ["SYN,32.0"]),                   # before everything
]
# p.127's example, the second run: the deck halts 15 at the second A
HALT_BLOCKS = [(["A"], ["SYN,32.0"]), (["A"], ["SYN(BU,32),32.0($2)"])]


def statements(blocks):
    out = []
    for b, (names, stmts) in enumerate(blocks):
        parts = "".join(stmts).split(";")
        if parts[-1] == "":
            parts = parts[:-1]
        for k, p in enumerate(parts):
            out.append((b, k == 0, bool(names[0].strip()), p))
    return out


def run(blocks, module, errc):
    """Assemble the deck with these blocks, run it; (stdout, p2, sym)."""
    cards = [c for names, stmts in blocks for c in cards_of(names, stmts)] + \
        [card(" ", "", "END")]
    n_rec = len(statements(blocks)) + 1
    text = deck_text(cards, n_rec)
    p2 = strap2.compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
    sym = lambda n: p2.val.symbol_value(p2.st.search(n))[0]          # noqa: E731
    word = lambda n: sym(n) // 64                                      # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, module + ".strap")
        with open(path, "w") as fh:
            fh.write(text)
        first = word("OUTN")
        last = word("DICTA") + DWORDS
        args = [os.path.join(HERE, "run_program.sh"), path, module, "ASM=strap2",
                f"DUMP={first},{last - first}",
                f"STEPS={STEPS}", f"CYCLES<={STEPS}",
                f"FASTLOAD={os.path.join(tmp, module + '.hex')}",
                f"ERRC:{word('ERRC')}={errc}"]
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
    for name in os.listdir(BSV):            # by exact name, never a glob
        if name in (module + ".bsv", module + "_sim", module + "_sim.so"):
            os.remove(os.path.join(BSV, name))
    return r, cards, p2, sym


def main():
    tb = O.Tables(printed_ops.optab_names()).layout()
    guide = Guide(tb)
    stmts = statements(BLOCKS) + [(len(BLOCKS), True, False, "END")]
    n_rec = len(stmts)
    with concurrent.futures.ThreadPoolExecutor(2) as ex:
        fm = ex.submit(run, BLOCKS, MODULE, "0x0")
        fh = ex.submit(run, HALT_BLOCKS, MODULE + "H", "0x00000f0000000000")
        (r, cards, p2, sym), (rh, _c, _p, _s) = fm.result(), fh.result()
    word = lambda n: sym(n) // 64                                      # noqa: E731
    out, ua = word("OUTR"), word("UNITA")
    vlea, dicta, snap = sym("VLEA"), sym("DICTA"), word("SNAP")

    # -- the second run: p.127's example halts 15 (PINNED 5) ---------------------
    hp = Pass1(cards_of(*HALT_BLOCKS[0]) + cards_of(*HALT_BLOCKS[1]) + [card(" ", "", "END")])
    hp.run()
    hf = hp.st.dictionary["A"]
    check("PINNED 5: p.127's A SYN,32.0 / A SYN(BU,32),32.0($2): the host's MULTI finds "
          "the values equal (ZST22), the deck halts 15 (VALUE, step 5)",
          (hp.st.get(hf, "ZST22"), bool(re.search(r"^PASS ERRC", rh.stdout, re.M)),
           rh.returncode == 0 and "step cap" not in rh.stdout), (1, True, True))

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
    hmsgs = sorted(m for m, *_ in p1.msg.items)
    check("the host: a unit a statement; messages 43 (the unnamed SYN) and 44 (S5) only",
          (len(hunits), hmsgs), (n_rec, [43, 44]))

    # -- units -------------------------------------------------------------
    bad_g, bad_h, statuses, digit, syn_rows = [], [], {}, 0, []
    for i, (b, first, named, s) in enumerate(stmts):
        r_ = recs[i]
        st_, mmsg = r_[0] >> 40, r_[3]
        msgs = {k for k in range(64) if mmsg >> (63 - k) & 1}
        unit = r_[HEAD:HEAD + 8]
        statuses[st_] = statuses.get(st_, 0) + 1
        if s == "+(BU,S1),X":
            continue                        # PINNED 2, checked below
        op, groups, fields = parse(s)
        g = guide.box26(op, groups)
        g_st, g_msgs, g_loc, g_unit, g_coded = boxes27_39(guide, *g, fields,
                                                          named=first and named,
                                                          ib=(ua + 8) * 64)
        g_unit = list(g_unit)
        if first and named and g_st == 0:
            digit = (digit + 1) % 10
            g_unit[1] |= 1 << 6                     # ZIFNME, bit 57
            g_unit[3] |= digit << 32                # ZINAME, bits 28-31
        got_coded = "".join(bits_of(w, 64) for w in r_[HEAD + 8:])[:len(g_coded)]
        got = (st_, sorted(msgs), r_[2] >> 40, [hex(w) for w in unit], got_coded)
        want = (g_st, sorted(g_msgs), g_loc << 6, [hex(w) for w in g_unit], g_coded)
        if g_st == 0:
            got += (r_[4] >> 40,)
            want += ((ua + 8) * 64 + len(g_coded),)
        if op == "SYN":
            syn_rows.append(s)
            got += (r_[6] >> 40,)
            want += (int(bool(first and named and fields)),)
        if got != want:
            bad_g.append((s, got, want))
        hu = hunits[i]
        fl = ["ZIFNME", "ZINAME"]
        if op == "SYN" and first and named and fields:
            fl += ["ZIFALL", "ZIFP2", "ZIFBO"]
        for f in fl:
            if g_st == 0 and unit_field(unit, getattr(U, f)) != p1.units.get(hu, getattr(U, f)):
                bad_h.append((s, f, unit_field(unit, getattr(U, f)),
                              p1.units.get(hu, getattr(U, f))))
    check(f"units: {n_rec - 1} statements, status, messages, $5, the eight words (Box 41's "
          f"bits), Ibuffw, the coded bits; MFIELD on the {len(syn_rows)} SYN rows",
          bad_g[:3], [])
    check("units: ZIFNME and ZINAME (and a named SYN's ZIFALL, ZIFP2, ZIFBO) equal the "
          "host's", bad_h[:4], [])
    k10 = next(i for i, x in enumerate(stmts) if x[3] == "+(BU,S1),X")
    check("PINNED 2: +(BU,S1),X: MJFLD finds a SYN, status 10", recs[k10][0] >> 40, 10)
    check("statuses: every statement 0 but the PINNED 2 row (10) and END (12)", statuses,
          {0: n_rec - 2, 10: 1, 12: 1})
    k43 = [stmts[i][3] for i in range(n_rec) if recs[i][3] >> (63 - 43) & 1]
    check("p.122 Box 1, message 43: the unnamed SYN, and T3's second unit (PINNED 3: the "
          "host gives none there)", k43, ["SYN,3", "SYN,2"])
    k5 = next(i for i, x in enumerate(stmts) if BLOCKS[x[0]][0] == ["S5"])
    check("PINNED 4: S5's SYN with no address: message 44, ZIFALL on (Box 17 to 15); the "
          "host's off", (bool(recs[k5][3] >> (63 - 44) & 1), unit_field(recs[k5][HEAD:HEAD + 8],
                                                                     U.ZIFALL),
                         p1.units.get(hunits[k5], U.ZIFALL)), (True, 1, 0))

    # -- the table -----------------------------------------------------------
    cb = [mem.get(snap + k, 0) for k in range(4)]
    auv = mem.get(snap + 4, 0)
    hm = st.mem
    f = st.dictionary
    # PINNED 2: the host marked S1 referenced
    # and evaluated it, entering the value (ZST26, ZVALB, ZVALI, ZX, ZXQ) in
    # each of S1's three vles
    s1_h = st.get(f["S1"], "ZST24")
    st.put(f["S1"], "ZST24", 0)
    s1_fs = [fn for fn, nm in st.name_of.items() if nm == "S1"]
    s1_v = []
    for fn in s1_fs:
        s1_v.append((st.get(fn, "ZST26"), st.get(fn, "ZVALB") + st.get(fn, "ZVALI")))
        for k in ("ZST26", "ZVALB", "ZVALI", "ZX", "ZXQ"):
            st.put(fn, k, 0)
    check("PINNED 2: S1's ZST24 (the dictionary's vle) and its value 5 entered in its three "
          "vles (ZST26), the host's (VALUE found and evaluated it); the deck's off",
          (s1_h, s1_v, words_bits(mem, f["S1"] + 24, 1),
           [words_bits(mem, fn + 26, 1) for fn in s1_fs]),
          (1, [(1, 5)] * 3, "0", ["0"] * 3))
    # PINNED 1: S3's and S4's expressions moved into the deck's order
    orders = []
    lfl, lbs = len(field_bits("FL")), len(field_bits("BS"))
    for nm in ("S3", "S4"):
        fn = st.dictionary[nm]
        v = fn - 32
        end = v + hm.get(v + 1, 13)
        e, fx, bx = (st.get(fn, k) for k in ("ZEXPR", "ZFLX", "ZBSX"))
        orders.append((nm, e - fn, fx - fn if fx else 0, bx - fn if bx else 0))
        ebits = hm.get_str(e, (fx or bx or end) - e)
        fbits = hm.get_str(fx, (bx or end) - fx) if fx else ""
        bbits = hm.get_str(bx, end - bx) if bx else ""
        at = fn + S.FUNCTION_BITS
        hm.put_str(at, fbits + bbits + ebits)
        if fx:
            st.put(fn, "ZFLX", at)
        if bx:
            st.put(fn, "ZBSX", at + len(fbits))
        st.put(fn, "ZEXPR", at + len(fbits) + len(bbits))
    check("PINNED 1: the host's vle holds a SYN's address first (ZEXPR at 349), then the "
          "symbolic f.l. and b.s.; the deck's after them",
          [(nm, int(words_bits(mem, st.dictionary[nm] + 194, 25), 2) - st.dictionary[nm])
           for nm, *_ in orders] + orders,
          [("S3", 349 + lfl), ("S4", 349 + lfl + lbs)]
          + [("S3", 349, 349 + len(field_bits("X+2")), 0),
             ("S4", 349, 349 + len(field_bits("Y+1")), 349 + len(field_bits("Y+1")) + lfl)])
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
    dv, hv = words_bits(mem, vlea, top - vlea), hm.get_str(vlea, top - vlea)
    where = []                  # a differing bit: (its vle's name, bit in the vle)
    for k in range(min(len(dv), len(hv))):
        if dv[k] != hv[k] and len(where) < 8:
            v0 = max(v for v, _ in st.walk() if v <= vlea + k)
            fn = v0 + 32 + 8 * hm.get(v0 + 20, 12)
            where.append((st.name_of.get(fn), vlea + k - v0, dv[k]))
    check(f"table: the vle table, {top - vlea} bits, bit for bit (a difference: the "
          "vle's name, the bit in the vle, the deck's bit)", (len(dv), where), (len(hv), []))

    # the named behaviours
    sb = lambda a, k, w=1: int(words_bits(mem, a + k, w), 2)          # noqa: E731
    walk = st.walk()
    vles = {}
    for v, _id in walk:
        fn = v + 32 + 8 * hm.get(v + 20, 12)
        vles.setdefault(st.name_of.get(fn), []).append(fn)
    s1 = vles["S1"]
    check("MQS Box 3: S1 is a SYN (ZKIND 1) and its ZEXPR locates the coded "
          "expression of 5", (sb(s1[0], 41, 2), words_bits(mem, sb(s1[0], 194, 25),
                                                           len(field_bits("5")))),
          (1, field_bits("5")))
    check("MULTI legal (chart RE Boxes 12-23, 9-10): S1's three vles, ZST22 on all, the "
          "dictionary at the last, ZOLDF the one before",
          ([sb(x, 22) for x in s1], f["S1"] == s1[2], sb(s1[2], 324, 25) == s1[1],
           sb(s1[1], 324, 25) == s1[0]), ([1, 1, 1], True, True, True))
    s2 = vles["S2"]
    check("MULTI Box 16: S2's second definition (no dds) takes the old's (BU,8): ZST3, ZDDS",
          (sb(s2[1], 3), sb(s2[1], 43, 13) == sb(s2[0], 43, 13), sb(s2[0], 3)), (1, True, 1))
    check("MULTI Box 15: S1's third definition keeps its own dds (BU,4)",
          (sb(s1[2], 3), sb(s1[2], 43, 13) != 0), (1, True))
    check("MULTI contradictory (Box 2): S6 (Box 13 NO), L1 (Box 12 NO), S7 (Box 1 NO) "
          "marked ZST23 in both vles",
          [[sb(x, 23) for x in vles[nm]] for nm in ("S6", "L1", "S7")],
          [[1, 1], [1, 1], [1, 1]])
    ln = vles["SYNLONGNAME"]
    check("MULTI Boxes 5-6: SYNLONGNAME's new vle holds the name's rest (n 3), and the "
          "dictionary locates it", (sb(ln[1] - 32 - 24, 20, 12), f["SYNLONGNAME"] == ln[1]),
          (3, True))
    print(f"INFO statuses: {statuses}; {len(st.dictionary)} symbols, vle table {top - vlea} bits")
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
