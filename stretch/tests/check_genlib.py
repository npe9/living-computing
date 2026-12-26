#!/usr/bin/env python3
"""check_genlib.py -- strap/genlib.py: the generator libraries on PROSA and
UPDATE-30's generator librarian, against C22-6728-1 pp.229-250.  No simulator.

>>> Both are RECONSTRUCTIONS.  The printed anchors are Fig. 135's fields
>>> (part A) and the error lists of p.241 and p.231 (part D), written out
>>> below by hand.  The binary cards of parts A, C and D are built here from
>>> C28-6129 pp.22-23, not by strap/strap2/punch.py. <<<

  A. A table of contents, word for word, from Fig. 135 and p.242's bits.
  B. SMAC I's MCP library through SMADDMAC, and J28-6128's examples with
     SMYNONYM for the operations that share a generator: every record is the
     generator's own image, and a generator assembled by the host STRAP II
     loads as strap_asm assembles it.
  C. The commands: new generators before old ones and the renumbering
     (p.244 TAPMRG), delete with synonyms, rename with synonyms, replace
     keeping the sort field, SMUPDATE and SMARANGE's order.
  D. p.241's error list, item by item, each with p.231's message; and a
     failed update changes nothing.
  E. The type areas on a PROSA record, through prosa_dict.py's PROSA_EXTRA.

PROVEN DISCRIMINATING, on the host, 2026-12-24.  Injections in a copy of
strap/genlib.py, and the checks each one failed:
  the count one bit out of place: A's table
  old records before new: C's five checks of record order
  a delete leaves its synonyms: C's delete, D's empty library
  a rename leaves its synonyms; a replacement loses its sort field; SMARANGE's
    ties by record number; 1.52 never cleared: C, the check named for it, alone
  the temporary bits kept: A's table
  a limit of 301 or of 200 entries: D's 301st entry, or its 300 accepted
  sort field 1001 or 0 taken: D's 4d for it alone
  a renamed name renamed again: D's last 6e alone
  the areas copied before a command fails: C's review, and every D check that
    the areas are untouched (56 in all)
  SMADDMAC after SMARANGE taken: D's third 7 alone
  any first origin in range taken: D's 8e4, 1001, alone
  a later origin unbounded: D's 8e4, 3045, gets (6)'s message
  the flow card's limit, the sequence, the check sum untested: D's 8e5; 8e1 and
    the last sequence number; 8e2
  a skip not zeroed: C's JLOAD
  the table in ASCII order: C's IQS order alone
  a name of nine characters taken: the run stops, a word of IQS cannot hold it
Control: all pass before and after.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
import genlib                                                # noqa: E402
import smac                                                  # noqa: E402
import smac7030_build as build                               # noqa: E402
import smac_mcp                                              # noqa: E402

fails = 0


def result(ok, msg):
    global fails
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {msg}")


# ---- binary cards, from C28-6129 pp.22-23 -----------------------------
def binary(rows, seq, fields, good=True):
    """rows: column 1's punches as the manual's 1.x; fields: (column, row, bits,
    value).  The check sum is the sum of columns 1-3 and 5-71, folded."""
    b = [0] * 960
    for r in rows:
        b[r] = 1
    for col, row, n, v in [(3, 0, 12, seq)] + fields:
        for k in range(n):
            b[12 * (col - 1) + row + k] = (v >> (n - 1 - k)) & 1
    cols = [int("".join(map(str, b[12 * i:12 * i + 12])), 2) for i in range(80)]
    s = sum(cols[:3]) + sum(cols[4:71])
    while s > 4095:
        s = s % 4096 + s // 4096
    cols[3] = s if good else s % 4095 + 1
    return cols


def origin(seq, words, at=1000 * 64, bits=None, skip=0, after=0, zero=0, good=True):
    v = 0
    for w in words:
        v = (v << 64) | w
    n = len(words) * 64 if bits is None else bits
    f = [(5, 0, 1, zero), (5, 1, 1, after), (5, 2, 10, n), (6, 0, 24, at), (8, 0, 24, skip)]
    if words:
        f.append((10, 8, len(words) * 64, v))
    return binary((9, 10, 11), seq, f, good)


def flow(seq, v=0):
    return binary((9, 11), seq, [(5, 4, 800, v)])


def transfer(seq, at=1001 * 64):
    return binary((8, 9, 11), seq, [(6, 0, 24, at)])


def gen(*words):
    """A small generator's deck."""
    return [origin(1, words), transfer(2)]


CARD = genlib.control


def update(areas, *cards, name="LSMACONE"):
    u = genlib.Update(areas)
    u.run([genlib.hed_lib(name), *cards])
    return u


def contents(areas):
    """{name: (record number, its words, sort)} and {synonym: parent}."""
    recs = genlib.read_library(areas["LSMACONE"])
    t = genlib.read_table(areas["TSMACONE"])
    return ({e.name: (e.record, recs[e.record - 1], e.sort) for e in t if e.parent is None},
            {e.name: e.parent for e in t if e.parent is not None})


# A: three generators of 1, 2 and 3 words; MC gets a synonym and a sort field
base = update({}, CARD("SMADDMAC,MB"), *gen(0xB1, 0xB2), CARD("SMADDMAC,MA"), *gen(0xA1),
              CARD("SMADDMAC,MC"), *gen(0xC1, 0xC2, 0xC3),
              CARD("SMYNONYM,MC,MCSYN"), CARD("SMUPDATE,MC,1000")).areas
WANT_T = [
    (1 << 46) | (4 << 18),                                   # V, C at .28, R
    0x452D << 48, 2 << 46, 1 << 18,                          # MA: record 2, size 1
    0x452F << 48, 1 << 46, 2 << 18,                          # MB: record 1, size 2
    0x4531 << 48, (3 << 46) | (1000 << 18) | (1 << (63 - 52)), 3 << 18,     # 1.52
    0x4531515D47 << 24, 1 << (63 - 53), 0x4531 << 48,        # MCSYN: 1.53, the parent
]
result(base["TSMACONE"] == WANT_T, "A: a table of contents, Fig. 135 word for word")
result(base["LSMACONE"] == [2, 0xB1, 0xB2, 1, 0xA1, 3, 0xC1, 0xC2, 0xC3],
       "A: the library, each record behind its length, in the order added")
result(set(base) == {"LSMACONE", "TSMACONE"} and genlib.TABLES ==
       {"LFORTRAN": "TFORTRAN", "LPASSONE": "TPASSONE", "LPASSTWO": "TPASSTWO",
        "LSMACONE": "TSMACONE"}, "A: p.240's type areas")

# ---- B ---------------------------------------------------------------
q = build.shell_symbols()


def image(lib, op):
    return build.link_generator(build.compile_generator(lib.gens[op], q, lib))


mcp = smac_mcp.library()
u = genlib.Update({})
mcp_areas = u.run(genlib.smac_change_deck(mcp))
got, syn = contents(mcp_areas)
result(len(got) == 78 and not syn and all(got[op][1] == image(mcp, op) for op in mcp.gens),
       f"B: the MCP library, {len(got)} generators, each record its generator's image")
result(u.printed[-1] == "LSMACONE LIBRARY UPDATE WAS SUCCESSFUL", "B: p.230's message")
bul = smac.Library()
row = "\n".join([" " * 9 + "MBGEN", " " * 9 + "MOUTF,SK1,3,SK2,0", " " * 9 + "MEXIT",
                 " SK1     MBSKL", " /2/     L,/4/", " SK2     MBSKL", " /2/     B,$SUBRT",
                 " " * 9 + "MEGEN"])
bul.add(["MOP1", "MOP2", "MOP3", "MOP4"], row)
got, syn = contents(genlib.Update({}).run(genlib.smac_change_deck(bul)))
result(list(got) == ["MOP1"] and got["MOP1"][1] == image(bul, "MOP1") and
       syn == {"MOP2": "MOP1", "MOP3": "MOP1", "MOP4": "MOP1"},
       "B: J28-6128 pp.8-9's four operations, one generator and three synonyms")

# ---- C ---------------------------------------------------------------
a = update(base, CARD("SMADDMAC,MD"), *gen(0xD1), CARD("SMADDMAC,ME"), *gen(0xE1)).areas
g, s = contents(a)
result({n: r[0] for n, r in g.items()} == {"MD": 1, "ME": 2, "MB": 3, "MA": 4, "MC": 5} and
       [g[n][1][0] for n in ("MA", "MB", "MC", "MD", "ME")] == [0xA1, 0xB1, 0xC1, 0xD1, 0xE1],
       "C: additions first, the old records after them, renumbered (p.244)")
g, s = contents(update(a, CARD("SMDELETE,MC"), CARD("SMREPLAC,MB"), *gen(0xBB)).areas)
result(({n: r[:2] for n, r in g.items()}, s) ==
       ({"MB": (1, [0xBB]), "MD": (2, [0xD1]), "ME": (3, [0xE1]), "MA": (4, [0xA1])}, {}),
       "C: a delete takes its synonyms, a replacement moves to the front")
g, s = contents(update(base, CARD("SMREPLAC,MC"), *gen(0xCC)).areas)
result(g["MC"] == (1, [0xCC], 1000) and s == {"MCSYN": "MC"},
       "C: a replacement keeps its sort field (p.229) and its synonym")
b = update(base, CARD("SMRENAME,MC,MZ"), CARD("SMADDMAC,MC"), *gen(0xC9))
g, s = contents(b.areas)
result(g["MZ"] == (4, [0xC1, 0xC2, 0xC3], 1000) and s == {"MCSYN": "MZ"} and
       g["MC"][1] == [0xC9] and "  MC       MZ" in b.printed,
       "C: a rename takes its synonyms, and the old name is free")
b = update(a, CARD("SMUPDATE,MA,9"), CARD("SMUPDATE,ME,9"), CARD("SMUPDATE,MD,20"),
           CARD("SMARANGE")).areas
result([r[0] for r in genlib.read_library(b["LSMACONE"])] == [0xB1, 0xA1, 0xE1, 0xD1, 0xC1],
       "C: SMARANGE: zero first, then ascending, equal fields alphabetically (p.244)")
g, s = contents(update(a, CARD("SMDELETE,MCSYN"), CARD("SMDELETE,MA"), CARD("SMADDMAC,MA"),
                       *gen(0xA9)).areas)
result(not s and g["MA"][:2] == (1, [0xA9]), "C: a deleted name may be used again (p.244)")
t = genlib.read_table(update(base, CARD("SMDELETE,MCSYN")).areas["TSMACONE"])
result(all(not e.bits for e in t), "C: with its last synonym gone, 1.52 is off")
t = genlib.read_table(update(base, CARD("SMADDMAC,M1"), *gen(0x11)).areas["TSMACONE"])
result([e.name for e in t] == ["MA", "MB", "MC", "MCSYN", "M1"],
       "C: the table is in IQS order, digits after letters")
r = genlib.Update(base)
r.run([genlib.hed_lib("LSMACONE")])
result(r.areas is base and r.printed == [
    "LSMACONE CONTENTS", "  MA       RECORD 2  SORT 0  SIZE 1", "  MB       RECORD 1  SORT 0  SIZE 2",
    "  MC       RECORD 3  SORT 1000  SIZE 3", "  MCSYN    SYNONYM OF MC"],
    "C: HED,LIB alone only reviews the library (p.229)")
# JLOAD: flow, a second origin card with skips, zeros over old words, a C card
words, used = genlib.load_deck([
    origin(7, [1, 2, 3]), flow(8, 5), origin(9, [9], at=1020 * 64, skip=64),
    origin(10, [4], at=1001 * 64, skip=64, after=1, zero=1),
    "C001750.0  000001.00 80    000002.40 7F", transfer(11), "not read"])
result(used == 6 and len(words) == 22 and words[1:3] == [4, 0] and words[21] == 9 and
       words[20] == 0 and words[0] == (((1 << 14) | 0x80) << 32) | (2 << 14) | (0o40 << 8) | 0x7F and
       words[15] == 5 << 32,
       "C: JLOAD: origin, flow, C and transfer cards, skips and zeros")

# ---- D: p.241's list ---------------------------------------------------
P, L = "PARAMETER ERROR. NOT EXECUTABLE.", "LOGICAL ERROR. NOT EXECUTABLE."
ARR = "SMARANGE MAY NOT BE REQUESTED WITH SMADDMAC OR SMREPLAC."
ok = gen(1)
BIN = "ERROR IN BINARY "
many = [x for i in range(300) for x in [CARD(f"SMYNONYM,MA,S{i}")]]
far = 3045 * 64
ERRORS = [
    ("1a name too long", P, [CARD("SMADDMAC,MNINECHAR"), *ok]),
    ("1a name blank", P, [CARD("SMADDMAC,"), *ok]),
    ("1a no parameter", P, [CARD("SMADDMAC"), *ok]),
    ("1b name duplicated", L, [CARD("SMADDMAC,MA"), *ok]),
    ("1b name duplicates a synonym", L, [CARD("SMADDMAC,MCSYN"), *ok]),
    ("2a name too long", P, [CARD("SMREPLAC,MNINECHAR"), *ok]),
    ("2b name not in table", L, [CARD("SMREPLAC,MX"), *ok]),
    ("2d replacing a new generator", L, [CARD("SMADDMAC,MX"), *ok, CARD("SMREPLAC,MX"), *ok]),
    ("2d replacing a replaced one", L, [CARD("SMREPLAC,MA"), *ok, CARD("SMREPLAC,MA"), *ok]),
    ("2d replacing a synonym", L, [CARD("SMREPLAC,MCSYN"), *ok]),
    ("3a parent name blank", P, [CARD("SMYNONYM,,MX")]),
    ("3a parent name too long", P, [CARD("SMYNONYM,MNINECHAR,MX")]),
    ("3b parent not present", L, [CARD("SMYNONYM,MX,MY")]),
    ("3c synonym blank", P, [CARD("SMYNONYM,MA,")]),
    ("3c synonym too long", P, [CARD("SMYNONYM,MA,MNINECHAR")]),
    ("3d synonym already there", L, [CARD("SMYNONYM,MA,MB")]),
    ("p.244 the parent is a synonym", L, [CARD("SMYNONYM,MCSYN,MX")]),
    ("4a name blank", P, [CARD("SMUPDATE,,5")]),
    ("4b name not there", L, [CARD("SMUPDATE,MX,5")]),
    ("4c updating a synonym", L, [CARD("SMUPDATE,MCSYN,5")]),
    ("4d sort field zero", P, [CARD("SMUPDATE,MA,0")]),
    ("4d sort field 1001", P, [CARD("SMUPDATE,MA,1001")]),
    ("5a name blank", P, [CARD("SMDELETE,")]),
    ("5b name not there", L, [CARD("SMDELETE,MX")]),
    ("5b name already deleted", L, [CARD("SMDELETE,MA"), CARD("SMDELETE,MA")]),
    ("5c deleting a new generator", L, [CARD("SMADDMAC,MX"), *ok, CARD("SMDELETE,MX")]),
    ("5c deleting a replaced one", L, [CARD("SMREPLAC,MA"), *ok, CARD("SMDELETE,MA")]),
    ("5c deleting a new synonym", L, [CARD("SMYNONYM,MA,MX"), CARD("SMDELETE,MX")]),
    ("6a old name too long", P, [CARD("SMRENAME,MNINECHAR,MX")]),
    ("6b old name not there", L, [CARD("SMRENAME,MX,MY")]),
    ("6c new name blank", P, [CARD("SMRENAME,MA,")]),
    ("6d new name there", L, [CARD("SMRENAME,MA,MB")]),
    ("6e renaming a new name", L, [CARD("SMADDMAC,MX"), *ok, CARD("SMRENAME,MX,MY")]),
    ("6e renaming a replaced one", L, [CARD("SMREPLAC,MA"), *ok, CARD("SMRENAME,MA,MY")]),
    ("6e renaming a new synonym", L, [CARD("SMYNONYM,MA,MX"), CARD("SMRENAME,MX,MY")]),
    ("6e renaming a renamed name", L, [CARD("SMRENAME,MA,MX"), CARD("SMRENAME,MX,MY")]),
    ("7 arrange after SMADDMAC", ARR, [CARD("SMADDMAC,MX"), *ok, CARD("SMARANGE")]),
    ("7 arrange after SMREPLAC", ARR, [CARD("SMREPLAC,MA"), *ok, CARD("SMARANGE")]),
    ("7 arrange before SMADDMAC", ARR, [CARD("SMARANGE"), CARD("SMADDMAC,MX"), *ok]),
    ("8a not a command", P, [CARD("SMADDMACS,MX"), *ok]),
    ("8d the 301st entry", "TABLE OVERFLOW. LIMIT IS 200 ENTRIES PER LIBRARY.", many[:297]),
    ("p.231 (6) the library is empty", "ILLEGAL SITUATION -- LIBRARY IS EMPTY.",
     [CARD("SMDELETE,MA"), CARD("SMDELETE,MB"), CARD("SMDELETE,MC")]),
    ("8e1 sequence", BIN + "A CARD IS OUT OF SEQUENCE.", [origin(1, [1]), flow(3), transfer(4)]),
    ("8e2 check sum", BIN + "CHECKSUM ERROR.", [origin(1, [1], good=False), transfer(2)]),
    ("8e3 24 half-words", BIN + "BITS TO LOAD GREATER THAN 23 HALF WORDS.",
     [origin(1, [1], bits=24 * 32), transfer(2)]),
    ("8e4 origin 0", BIN + "ORIGIN IS OUT OF RANGE.", [origin(1, [1], at=0), transfer(2)]),
    ("8e4 origin 1001", BIN + "ORIGIN IS OUT OF RANGE.",
     [origin(1, [1], at=1001 * 64), transfer(2)]),
    ("8e4 a later origin at 3045", BIN + "ORIGIN IS OUT OF RANGE.",
     [origin(1, [1]), origin(2, [1], at=far), transfer(3)]),
    ("8e5 a flow card past 3045", BIN + "FLOW CARD IS OUT OF RANGE.",
     [origin(1, [1]), origin(2, [1] * 11, at=far - 11 * 64), flow(3), transfer(4)]),
    ("8e6 origin plus skip", BIN + "(ORIGIN PLUS MODIFIERS) IS OUT OF RANGE.",
     [origin(1, [1], skip=2045 * 64), transfer(2)]),
    ("8e7 a P card", BIN + "UNIDENTIFIABLE CARD.",
     [origin(1, [1]), "P001750.0  000001.00 80", transfer(2)]),
    ("8e7 a T card", BIN + "UNIDENTIFIABLE CARD.", ["T        DEF", *ok]),
    ("8e7 a relocatable card", BIN + "UNIDENTIFIABLE CARD.",
     [binary((8, 9, 10, 11), 1, []), transfer(2)]),
    ("8e8 a C card below 1000", BIN + "C CARD OUT OF RANGE.",
     [origin(1, [1]), "C001747.0  000001.00 80", transfer(2)]),
    ("8e9 no transfer card", BIN + "NO TRANSFER CARD.", [origin(1, [1])]),
]


def attempt(areas, deck):
    u = genlib.Update(areas)
    try:
        u.run(deck)
        return None, "", u
    except genlib.LibraryError as e:
        return e.message, e.why, u


for what, want, cards in ERRORS:
    if want.startswith(BIN):
        cards = [CARD("SMADDMAC,MX")] + cards
    got, why, u = attempt(base, [genlib.hed_lib("LSMACONE")] + cards)
    result(got == want and u.areas is base, f"D: {what}: {want} (got {got} {why})")
# one more entry is the limit, so 296 synonyms pass where 297 do not
got, why, u = attempt(base, [genlib.hed_lib("LSMACONE")] + many[:296])
result(got is None and u.areas["TSMACONE"][0] >> 18 & 0x3FFFF == 300, "D: 300 entries are accepted")
got, why, u = attempt(base, [genlib.hed_lib("LSMACONE"), CARD("SMADDMAC,MX"),
                             origin(5, [1]), flow(6), flow(8)])
result(why == "LAST CORRECT SEQUENCE NUMBER WAS 6", f"D: p.231's second line ({why})")
got, why, u = attempt(base, [genlib.hed_lib("LSMACTWO")])
result(got == "ILLEGAL CONDITION, LIBRARY DOES NOT EXIST.", f"D: 8b an unknown library ({got})")
got, why, u = attempt(base, [genlib.hed_lib("LSMACONE"), CARD("SMUPDATE,MA,1"),
                             genlib.hed_lib("LSMACONE"), CARD("SMUPDATE,MA,2")])
result(got == "ILLEGAL CONDITION, LIBRARY HAS ALREADY BEEN UPDATED.",
       f"D: 8c the library a second time ({got})")
new = [genlib.hed_lib("LPASSONE"), CARD("SMADDMAC,MA"), *ok]
for what, want, cards in [("2c replacing in a new library", L, [CARD("SMREPLAC,MA"), *ok]),
                          ("p.245 arranging a new library", ARR, [CARD("SMARANGE")])]:
    got, why, u = attempt(base, new + cards)
    result(got == want, f"D: {what}: {want} (got {got} {why})")

# ---- E ---------------------------------------------------------------
import prosa_dict                                            # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "extra.json")
    areas = dict(mcp_areas, **update({}, CARD("SMADDMAC,MA"), *ok, name="LFORTRAN").areas)
    genlib.prosa_extra(areas, path)
    os.environ["PROSA_EXTRA"] = path
    try:
        record, layout = prosa_dict.build(64, 64)
    finally:
        del os.environ["PROSA_EXTRA"]
ok_dict = True
size = layout["11A11DIC"][1]
for n, words in areas.items():
    want = prosa_dict.a6(n) << 16
    at = [k for k in range(0, size, 2) if record[k] == want]
    if len(at) != 1:
        ok_dict = False
        continue
    e = record[at[0] + 1]                     # arc 0-11, word 12-20, size 28-45
    where = (e >> 52) * 512 + ((e >> 43) & 511)
    ok_dict &= record[where:where + ((e >> 18) & 0x3FFFF)] == words
result(ok_dict, f"E: a PROSA record's dictionary finds {', '.join(sorted(areas))}, word for word")

print("ALL CHECKS PASSED" if not fails else f"{fails} CHECK(S) FAILED")
sys.exit(1 if fails else 0)
