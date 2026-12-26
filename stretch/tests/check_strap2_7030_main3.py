#!/usr/bin/env python3
"""check_strap2_7030_main3.py -- the 7030 STRAP II's MAIN, Boxes 27-39
(decks/strap2_7030.strap, step 4b-iii; Charts AB p.15, AC p.16, text
pp.23-25 and the message list p.176, read in the ink 2026-12-02), run on
the Bluespec model over statements with address fields.

WHAT IS COMPARED.  After each statement the driver records MSTAT, Bop, $5,
MMSG (a bit a message number), Ibuffw, FIOD, MFIELD, and the unit: its
eight fixed-format words and the coded expressions after them.

THE ORACLES.
  guide   Boxes 2-26 as check_strap2_7030_main2.py's Guide works them, then
          its boxes27_39(): Box 30A's MCP test (status 11, MIOD not
          written), Box 32's Fiod, Box 33's pseudo-op test (status 12,
          chart AE is step 4d; since step 4d-ii a DD goes to MQDD, status
          0 with message 42, its unit check_strap2_7030_main7.py's, the
          host's messages compared), Box 34's ZILBO, ZIFP2 and ZIFBO, and Boxes
          35-37's loop: each field's coded expression (the host's GETFLD
          and encode() on the field alone, which check_strap2_7030_getfld.py
          proves equal to the deck's GETFLD) packed from the first bit after
          the fixed format or after Box 26's kept dds expression; ZINFLD;
          ZIFALL; p.24's ambiguous op made VFL by a second field; message 40
          past the fill limit; Box 39's Ibuffw.  All eight words bit for
          bit, $5, the messages, the status, Ibuffw, MFIELD, the coded bits.
  host    the host Pass 1 (strap2/pass1.py) on the same statement where the
          7030 status is 0: ZILBO, ZIFBO, ZIFP2, ZINFLD, ZIFALL, ZIOTPT but
          its mode bits, the op index (the index key of the host's entry),
          and the coded bits, ZILCFD of them, against the 7030 unit's from
          its ninth word to Ibuffw.  Message 40: the host raises FieldError
          40 where the 7030 notes it; the number is compared.
          WHERE THEY DIFFER, by the guide's reading (each pinned below):
            an op still ambiguous after one field (+,A): ZILBO 0 on the
              7030 (p.23 Box 34: "a non-ambiguous binary producing
              instruction"), the host's 64; and its op index, which the host
              keeps on its VFL entry
            no address field (LX): ZIFALL stays on on the 7030 (CHOSEN, p.24
              turns it off in the field loop); the host turns it off
            P-mode's dds coded expression (main2's difference): the coded
              bits are compared after it

THE BIT-OFFSET CHECK.  GETFLD was proved at fresh words only
(check_strap2_7030_getfld.py).  Here every field of that test the host
encodes without a message is encoded as INDMK's fields, packed bit after
bit, several to a statement, so each one starts where the one before
ended.

FIOD.  The first statements are the MCP ops IOD and REEL (FIOD stays
off), then DD, a pseudo-op, which passes Box 32 before Box 33 (on), and LX.

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.

61 statements (47 cases, 14 INDMK statements of 84 GETFLD fields), 62
records with the second statement of "LX,$1,A;B,C"; 4.2M model steps, about
20 seconds once the model is built.

MEASURED INJECTIONS, 2026-12-02, each into a copy of the deck (the deck
itself untouched; the test pointed at the copy); control: every check
passes.  "guide" is the guide oracle's check, "host" the host rows,
"pinned" the check that the host differences are just the pinned ones.
  1 Box 33 not tested (pseudo-ops      FAIL guide, host, the 30A/33 check
    run Boxes 34-37)                   (DD status 0, message 40)
  2 pseudo-op tested before MCP        FAIL guide, the Fiod check, the
                                       30A/33 check (IOD, REEL status 12)
  3 Box 34 gives an ambiguous op its   FAIL guide, pinned, the Box 34 +,A
    length                             check (ZILBO 64)
  4 the limit the first chain word's   FAIL guide, host, the message-40
    count only (not summed)            check, the +,A,B check, the +(BU,A)
                                       offset check
  5 a second field leaves an           FAIL guide, the +,A,B check
    ambiguous op ambiguous
  6 ZIFALL not turned off              FAIL guide, host, pinned
  7 Box 39 not done (Ibuffw stays)     FAIL guide, host, pinned, the
                                       +(BU,A) offset check
  8 no limit (the BAH removed)         FAIL guide, host, the message-40
                                       check, the +(N),A,B check
  9 Fiod set for an MCP op too         FAIL the Fiod check only
 10 ZINFLD not stored                  FAIL guide, host, pinned, the
                                       message-40 check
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
from strap2 import optab7030 as O, optable as T     # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from strap2.getfld import FieldError                # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from check_strap2_7030 import BSV, card, iqs_words  # noqa: E402
from check_strap2_7030_main2 import (Guide, boxes27_39, unit_field,  # noqa: E402
                                     MODEBITS, field_bits, fill_limit)
import printed_ops                                  # noqa: E402

DECK = os.path.join(HERE, "..", "decks", "strap2_7030.strap")
MODULE = "StretchStrap2x7030Main3Tb"
STEPS = 100000000
UNITW = 8 + 40              # the fixed format and 40 words of coded expressions
HEAD = 7                    # status, Bop, $5, MMSG, Ibuffw, FIOD, MFIELD
REC = HEAD + UNITW
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


DRIVER = """START   SIC, XINLK
        B, XINPUT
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
DONE    BEW, $
        CNOP
MDP     DD(BU,64), 0
ULIM    XW, UNITA+{unitw}.0, 0, 0
UNITA   DRZ(BU,64), {unitw}
OUTN    DD(BU,64), 0
OUTR    DRZ(BU,64), {n}
"""


def deck_text(cards, n_stmts):
    src = open(DECK).read()
    rows = []
    for c in cards:
        rows += [f"        DD(BU,64), (16){w:016X}" for w in iqs_words(c)]
    src = src.replace("INX     XW, INB, 0, 0\n", f"INX     XW, INB, {len(cards)}, 0\n", 1)
    assert src.endswith("        END\n")
    return (src[:-len("        END\n")] + "\n".join(rows) + "\n" +
            DRIVER.format(n=REC * (n_stmts + 4), rec=REC, unitw=UNITW) + "        END, START\n")


def split_top(text):
    """A card's statement field cut at its top-level commas."""
    out, depth, cur = [], 0, ""
    for ch in text:
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        depth += (ch == "(") - (ch == ")")
        cur += ch
    return out + [cur]


def cards_of(text):
    """One statement a card block: the statement field 63 columns a card,
    cut after a comma, the rest on continuation cards (p.79)."""
    out = []
    while len(text) > 63:
        k = text.rfind(",", 0, 63) + 1
        assert k > 0, text
        out.append(text[:k])
        text = text[k:]
    out.append(text)
    return [card(" " if i == 0 else "*", "", t) for i, t in enumerate(out)]


def text_of(name, groups, fields, tail=""):
    return (name + "".join(f"({g})" for g in groups) +
            "".join("," + f for f in fields) + tail)


def host_unit(stmt):
    """The host Pass 1 on one statement: (messages or ('raise', n), the
    fields, ZIOTPT, its op entry, the coded bits ZILCFD long)."""
    p1 = Pass1(cards_of(stmt) + ["         END"])
    try:
        p1.run()
    except FieldError as x:
        return ("raise", x.number), None, None, None, None
    except Exception as x:              # noqa: BLE001
        return ("raise", str(x)[:40]), None, None, None, None
    u = p1.units
    un = u.first
    f = {k: u.get(un, getattr(U, k)) for k in ("ZILBO", "ZIFBO", "ZIFP2", "ZINFLD", "ZIFALL")}
    n = u.get(un, U.ZILCFD)
    bits = "".join(bits_of(p1.mem.get(un + U.FIXED_BITS + k, min(64, n - k)), min(64, n - k))
                   for k in range(0, n, 64))
    return ([m for m, *_ in p1.msg.items], f, u.get(un, U.ZIOTPT),
            T.ENTRIES[u.get(un, U.ZIOPX)], bits)


# name, Box 26's groups, the address fields, a tail after them
CASES = [
    # FIOD: the MCP ops first leave it off; a pseudo-op turns it on (Box
    # 32 comes before Box 33)
    ("IOD", [], ["1"], ""), ("REEL", [], ["A"], ""), ("DD", [], ["1"], ""),
    ("LX", [], ["$1", "A"], ""),
    # no field, one, the limit, one past it (message 40)
    ("LX", [], [], ""), ("B", [], [], ""), ("B", [], ["A"], ""), ("B", [], ["A", "B"], ""),
    ("LX", [], ["$1"], ""), ("LX", [], ["$1", "A", "B"], ""),
    ("XW", [], ["A", "1", "2", "3"], ""), ("XW", [], ["A", "1", "2", "3", "4"], ""),
    ("LVS", [], ["$1"] + [str(k) for k in range(16)], ""),
    ("LVS", [], ["$1"] + [str(k) for k in range(17)], ""),
    ("CW", [], ["A", "1", "2"], ""), ("CW", [], ["A", "1", "2", "3"], ""),
    ("+I", [], ["A", "5"], ""), ("+I", [], ["A", "5", "6"], ""),
    ("C0001", [], ["A", "B"], ""), ("C0001", [], ["A", "B", "C"], ""),
    ("E+", [], ["A"], ""), ("E+", [], ["A", "B"], ""),
    ("RD", [], ["5", "A"], ""), ("RD", [], ["5", "A", "B"], ""),
    ("", [], ["A"], ""), ("", [], ["A", "B"], ""),
    # null fields
    ("LX", [], ["", ""], ""), ("B", [], [""], ""), ("XW", [], ["A", "", "", "3"], ""),
    # an ambiguous op: one field keeps it, two make it VFL (p.24), settled
    # first by Box 26 (a floating dds: limit 1)
    ("+", [], ["A"], ""), ("+", [], ["A", "B"], ""), ("+", [], ["A", "B", "C"], ""),
    ("L", [], ["X"], ""), ("ST", [], ["X", "8"], ""), ("*", [], [], ""),
    ("+", ["N"], ["A"], ""), ("+", ["N"], ["A", "B"], ""), ("+", ["BU,8"], ["A", "B"], ""),
    ("+", ["V+I"], ["A", "B"], ""), ("+", ["V+I"], ["A", "B", "C"], ""),
    # after a kept dds expression: the fields start past it
    ("+", ["BU,A"], ["X", "Y"], ""), ("+", ["BU,8,BS"], ["X", "Y+1"], ""),
    ("+", ["P,Q"], ["X", "Y"], ""), ("L", ["BU,FL,BS"], ["T(2,1)", "$X2"], ""),
    # a comment after the fields, and two statements on a card
    ("LX", [], ["$1", "A"], "'COMMENT"), ("B", [], ["A"], "'COMMENT, NOT A FIELD"),
    ("LX", [], ["$1", "A"], ";B,C"),
]


def getfld_fields():
    """Every field of check_strap2_7030_getfld.py's CARDS the host encodes
    with no note, change or message, and no blank (a blank in the middle of
    a symbol is p.79's GETCHA's; it stays in the getfld test)."""
    import check_strap2_7030_getfld as G
    out = []
    for c in G.CARDS:
        if c[0] != " ":
            continue
        for f in split_top(c[9:72].rstrip()):
            if not f or " " in f or f.lower() != f.upper() and f != f.upper():
                continue
            try:
                field_bits(f)
            except Exception:           # noqa: BLE001
                continue
            if f not in out:
                out.append(f)
    return out


def main():
    tb = O.Tables(printed_ops.optab_names()).layout()
    guide = Guide(tb)
    gf = getfld_fields()
    items = list(CASES)
    for k in range(0, len(gf), 6):              # INDMK: 64 fields (SINDMK)
        items.append(("INDMK", [], gf[k:k + 6], ""))
    stmts = [text_of(*it) for it in items]
    cards = [c for s in stmts for c in cards_of(s)]
    n_rec = len(stmts) + 1                      # ";B,C" is a second statement
    text = deck_text(cards, n_rec)
    p2 = strap2.compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
    word = lambda n: p2.val.symbol_value(p2.st.search(n))[0] // 64      # noqa: E731
    out, ua = word("OUTR"), word("UNITA")
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, MODULE + ".strap")
        with open(path, "w") as fh:
            fh.write(text)
        args = [os.path.join(HERE, "run_program.sh"), path, MODULE, "ASM=strap2",
                f"DUMP={out - 1},{1 + REC * (n_rec + 2)}",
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
    recs = [[mem.get(out + REC * k + j, 0) for j in range(REC)] for k in range(n_out)]
    if n_out != n_rec:
        return
    second = recs.pop(len(CASES))           # B,C after LX,$1,A;
    bad_g, bad_h, known, nh, statuses = [], [], [], 0, {}
    for i, (n, groups, fields, tail) in enumerate(items):
        s = stmts[i]
        r = recs[i]
        st, bop, r5, mmsg, ibuffw, fiod, mfield = (r[0] >> 40, r[1], r[2] >> 40, r[3],
                                                   r[4] >> 40, r[5] >> 63, r[6] >> 40)
        unit = r[HEAD:HEAD + 8]
        codew = r[HEAD + 8:]
        msgs = {b for b in range(64) if mmsg >> (63 - b) & 1}
        statuses[st] = statuses.get(st, 0) + 1
        g = guide.box26(n, groups)
        g_st, g_msgs, g_loc, g_unit, g_coded = boxes27_39(guide, *g, fields, ib=(ua + 8) * 64)
        g_msgs = {k for k in g_msgs if k < 64}      # MMSG's word
        if n == "IOD":                              # MIOD Boxes 10, 15: the first
            g_unit[3] |= 1 << 39
        got_coded = "".join(bits_of(w, 64) for w in codew)
        want_ib = (ua + 8) * 64 + len(g_coded)
        got = (st, sorted(msgs), bop, r5, [hex(w) for w in unit], ibuffw,
               got_coded[:len(g_coded)])
        want = (g_st, sorted(g_msgs), O.name_word(n), g_loc << 6, [hex(w) for w in g_unit],
                want_ib, g_coded)
        if g_st == 0:
            nf = min(len(fields), fill_limit(tb, g_loc))
            got += (mfield,)
            # a DD (MQDD Box 1 zeroes MFIELD, step 4d-ii) counts none
            want += (0 if n in ("DD", "DDI", "REEL") else 1 if n == "IOD" else nf + (len(fields) > nf),)
        if got != want:
            bad_g.append((s, got, want))
        if st != 0 or n in ("IOD", "REEL"):
            continue
        # the host
        hm, hf, hz, he, hbits = host_unit(s)
        if isinstance(hm, tuple):
            if 40 in msgs and hm == ("raise", 40):
                nh += 1
            else:
                bad_h.append((s, "the host", hm))
            continue
        if n in ("DD", "DDI"):            # a numeric DD's unit: check_strap2_7030_main7.py
            if sorted(hm) != sorted(msgs):
                bad_h.append((s, "the host's messages", hm))
            continue
        if set(hm) - {36, 37, 129}:       # 129: MBSPEC's note ($XO -> $X0), p.178
            bad_h.append((s, "the host's messages", hm))
            continue
        nh += 1
        diff = []
        amb = O.field(guide.index(r5 >> 6), 38, 1)
        for f in ("ZILBO", "ZIFBO", "ZIFP2", "ZINFLD", "ZIFALL"):
            got_f = unit_field(unit, getattr(U, f))
            if got_f != hf[f]:
                diff.append((f, got_f, hf[f]))
        m = ~MODEBITS & ((0xFFFFFFFF if amb else ~0) & (1 << 64) - 1)
        if unit[6] & m != hz & m:
            diff.append(("ZIOTPT", hex(unit[6]), hex(hz)))
        if not amb:
            loc = unit[5] >> O.LOC_SHIFT
            key = tb.indexes[loc - tb.idx]
            if he.ambiguous:
                he = T.lookup(n, "BU")
            hkey = (O.question_bits(he), 0 if he.kind == "fp" and T.lookup(n).ambiguous
                    else O.secondary_code(n), tuple(he.fills))
            if key != hkey:
                diff.append(("op index", key, hkey))
        got_bits = got_coded[:ibuffw - (ua + 8) * 64]
        pm = unit_field(unit, U.ZILPMS) if unit_field(unit, U.ZIFPMN) else 0
        hpm = len(hbits) - (len(got_bits) - pm) if pm else 0
        if got_bits[pm:] != hbits[hpm:]:
            diff.append(("coded", got_bits[pm:][:120], hbits[hpm:][:120]))
        if diff:
            kinds = {d[0] for d in diff}
            if amb and kinds <= {"ZILBO"}:
                known.append((s, "ambiguous: ZILBO"))
            elif not fields and kinds == {"ZIFALL"}:
                known.append((s, "no field: ZIFALL"))
            elif amb and not fields and kinds == {"ZILBO", "ZIFALL"}:
                known.append((s, "ambiguous, no field: ZILBO, ZIFALL"))
            else:
                bad_h.append((s, diff))
    check(f"guide: {len(items)} statements ({len(CASES)} cases, {len(items) - len(CASES)} "
          f"INDMK statements of {len(gf)} GETFLD fields), status, messages, Bop, $5, the "
          "eight words, Ibuffw, MFIELD, the coded bits", bad_g[:4], [])
    check(f"host: {nh} statements of status 0, ZILBO ZIFBO ZIFP2 ZINFLD ZIFALL ZIOTPT, the "
          "op index and the coded bits (message 40: the host's FieldError 40)", bad_h[:4], [])
    check("host: the differences are just the pinned ones",
          sorted(set(k for _s, k in known)),
          ["ambiguous, no field: ZILBO, ZIFALL", "ambiguous: ZILBO", "no field: ZIFALL"])
    # the named behaviours
    by = {stmts[i]: recs[i] for i in range(len(items))}

    def stat(s):
        r = by[s]
        return (r[0] >> 40, sorted(b for b in range(64) if r[3] >> (63 - b) & 1))
    fiods = [by[stmts[k]][5] >> 63 for k in range(4)]
    check("p.23 Box 32: Fiod off after the MCP ops IOD and REEL, on after DD (a pseudo-op "
          "passes Box 32 before Box 33) and LX", fiods, [0, 0, 1, 1])
    # since step 4d-ii's numeric DD, Box 33 routes DD to MQDD: status 0, and
    # message 42 for its missing dds (MQDD Box 11, p.176)
    check("p.23 Boxes 30A, 33: IOD and REEL to MIOD (MCP first; its messages are over 64), DD to MQDD (42)",
          (stat("IOD,1"), stat("REEL,A"), stat("DD,1")), ((0, []), (0, []), (0, [42])))
    check("p.176: LX with three fields is message 40, the unit standing with two",
          (stat("LX,$1,A,B"), unit_field(by["LX,$1,A,B"][HEAD:HEAD + 8], U.ZINFLD)),
          ((0, [40]), 2))
    u2 = by["+,A,B"][HEAD:HEAD + 8]
    check("p.24: +,A,B is the VFL unit: OPIVFL in ZIOPX and $5, ZILBO 64",
          (u2[5] >> O.LOC_SHIFT, by["+,A,B"][2] >> 46, unit_field(u2, U.ZILBO)),
          (guide.opivfl, guide.opivfl, 64))
    u1 = by["+,A"][HEAD:HEAD + 8]
    check("p.23 Box 34: +,A stays ambiguous, ZILBO 0, ZIFBO and ZIFP2 on",
          (O.field(guide.index(u1[5] >> O.LOC_SHIFT), 38, 1), unit_field(u1, U.ZILBO),
           unit_field(u1, U.ZIFBO), unit_field(u1, U.ZIFP2)), (1, 0, 1, 1))
    check("p.24: +(N),A,B is message 40 (settled floating, one field)",
          stat("+(N),A,B"), (0, [40]))
    ux = by["+(BU,A),X,Y"]
    check("+(BU,A),X,Y: the fields start 26 bits in, after the dds expression",
          (ux[4] >> 40) - (ua + 8) * 64, 26 + len(field_bits("X")) + len(field_bits("Y")))
    check("Box 38: LX,$1,A;B,C gives two statements, the second B",
          (second[0] >> 40, second[1]), (0, O.name_word("B")))
    print(f"INFO statuses: {dict(sorted(statuses.items()))}")
    print(f"INFO host differences pinned: {len(known)} {known[:6]}")
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
