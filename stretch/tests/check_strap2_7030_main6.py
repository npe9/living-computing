#!/usr/bin/env python3
"""check_strap2_7030_main6.py -- the 7030 STRAP II's MAIN, step 4d's second
route, first part: the alphabetic DD (decks/strap2_7030.strap; MAIN Box 11
chart AA p.14 and p.21, chart AE Boxes 63-64 p.18 and p.26, MQDD chart CJ
p.98 Boxes 1-5 and text p.100, MQDALF chart CC p.101 and text pp.102-103,
the messages pp.176-178, C28-6129 p.16 (PDF 20); read in the ink
2026-12-03), run on the Bluespec model, its units compared with the guide
worked here and with the host STRAP II's.

WHAT RUNS.  As check_strap2_7030_main4.py's driver, with MMSG2 (messages
64-127) added to each record: STINIT, then MAIN once a statement, a record
each (MSTAT, Bop, $5, MMSG, Ibuffw, FIOD, MFIELD, the unit and 40 words
after its fixed format, MMSG2), SYMCB and Auvtab at the end.

THE ORACLES.
  units   the guide: main2's Guide.box26 for the op's dds (Boxes 25-26),
          then MQDD and MQDALF as the pages give them: ZIFP2, ZIFBO, ZIFDD
          on and ZIFALL off (Box 1, the host's indicators); with no dds,
          ZIDDS BU,8,8 and ZIFDSF (Box 17); ZIOTPT.32 the D field's first
          bit (Box 3); each character of the D field converted (A: its A8
          code, the 48 set; IQS: strap/charsets.py IQS; CC: strap/cards.py
          column_bits, the codes pass2.py's OUTPUT deposits) and stored in
          the absolute byte size's bits (CC: 12; symbolic: 8, CC 12);
          ZINFLD the count; ZIOTPT bits 0-23 the count of bits (absolute,
          bit 24 on) or characters (symbolic, bit 27 on), bit 26 for CC;
          Ibuffw past the characters; status, messages, $5, all eight
          words, MFIELD 0.  The characters of the D field are the host's
          (its unit's ASCII text), so a continuation card's blanks to column
          72 (Gcaz) are compared too.
  host    the host Pass 1 (strap2/pass1.py) on the same cards: ZIFP2, ZIFBO,
          ZIFDD, ZIFALL, ZIFDSF, ZIDDS, ZINFLD, ZIFNME, ZINAME and the D field's place
          relative to the unit, field by field; and the symbol table
          (SYMCB's words 2-3, Auvtab, the dictionary, the vle table) bit
          for bit, but for the pinned differences below.
  tables  the deck's A8IQS and A8CC rows against the tables regenerated
          from strap/charsets.py and strap/cards.py.
  PINNED, where the two differ (7):
  1 A DD with no dds: Box 17's BU,8,8 (chart CJ p.98); the host's BU,64,8
    (pass1.py _mqdd, dds13("BU", 0, 8)), in the unit and in a named DD's
    ZDDS.  OPEN for the host.
  2 ZIOTPT: the deck's p.102 layout (bits 0-23, 24, 26, 27); the host keeps
    the count in ZILPMS and the mode in ZIOTPT's last two bits, and its
    characters in ASCII, converted in Pass 2.  The host's layout is checked
    as said; not compared.
  3 (CC*)DD(BU,24,8): the deck's message 84 (p.177, MQDALF's); the host
    gives it in Pass 2.
  4 (A*)DD,NOEND (no terminator): the deck's message 125 (p.178, MQDALF's),
    the block's characters stored; the host raises FieldError 85 (p.177's
    85 is "BS NOT 8").  OPEN for the host.
  5 (A*)DD with no D field: the deck's message 125, no characters; the host
    raises FieldError 84 (p.177's 84 is "CC ENTRY MODE WITHOUT BS 12").
    OPEN for the host.
  6 (A*)B,1: the deck's message 3 (p.176, "ENTRY MODE WITH NON DD OPER.",
    serious: status 7); the host gives none.  OPEN for the host.
  7 (settled 2026-12-24, for the host) (CC*)DD(BU,,12) had Box 26's message
    37; C28-6129 p.30 makes 12 legal for CC, and now it has none.
    OPEN for the deck's Box 26.

THE CASES.  No dds; b.s. 6 with an embedded blank; IQS; CC with b.s. 12
and with 8 (84); p.16's own example "(AQ)DD(BU,60,6), DONT PANIC Q" (a
blank after the comma converted); a symbolic b.s.; no terminator (125); a
D field across a continuation card; a statement with blanks after the
no-terminator block (Gcaz off again); DDI; two named DDs (the symbol table);
a statement after the DD in its block; an entry mode on B (3); an
operation's Fn (status 0 since 4d-ii's Box 11 item, 2026-12-04, its unit
checked by check_strap2_7030_main10.py; status 3 before); a numeric DD (status 0 since step
4d-ii's numeric part, its unit checked by check_strap2_7030_main7.py); no
D field (125).

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.

20 records (19 statements in 18 card blocks, and END), 2 symbols, a vle
table of 762 bits; 1.05M model steps (1,049,497 since Box 11 reads (F7) as a numeric mode, 2026-12-04).

MEASURED INJECTIONS, 2026-12-03, each into a copy of the deck (the deck
itself untouched, checked with cmp; STRAP2_7030_DECK points the test at the
copy); control: all 16 checks pass.  "units" is the guide's units check,
"host units" the field-by-field host check, "table" the table checks.
  1 Box 10: ( still status 3 (Box 11      FAIL units, host units, PINNED 1,
    never taken)                          3, 7, statuses, table (SYMCB,
                                          Auvtab)
  2 Box 11: the terminator not stored     FAIL the run (19 records of 20: a
                                          D field runs to its block's end)
  3 Box 2: Bem not zeroed                 FAIL statuses (B,1 after a DD: 3)
  4 Box 11: IQS not recognised            FAIL units, host units, statuses,
                                          table (SYMCB, Auvtab)
  5 Box 63: DDI not routed (status 12)    FAIL units, host units, PINNED 1,
                                          statuses
  6 Box 64: no type test (a numeric DD    FAIL statuses (measured before
    to MQDD)                              step 4d-ii's numeric part, which
                                          routes every DD to MQDD; the type
                                          test is MQDD Box 5's now, main7)
  7 Box 1: ZIFDD not set                  FAIL units, host units
  8 Box 17: BU,64,8 (the host's)          FAIL units, PINNED 1, the vle table
  9 Box 3: ZIOTPT.32 not stored           FAIL units
 10 Box 4: no message 84                  FAIL units, PINNED 3
 11 Box 4: CC not forced to 12 (8)        FAIL units
 12 Box 4: a symbolic b.s. 6, not 8       FAIL units
 13 Box 1A: Gcaz not turned on            FAIL units, host units
 14 GETCHA: Gcaz not tested               FAIL units, host units
 15 Box 17: Gcaz never turned off (the    FAIL the run (ERRC: "B, 1" after
    125 path)                             NOEND reads blanks)
 16 Box 7: IQS not converted (A8 kept)    FAIL units
 17 Box 6: CC not converted (A8 kept)     FAIL units
 18 Box 11: Bcfldx not advanced           FAIL units
 19 Boxes 3, 16: no message 125           FAIL units
 20 Box 17: bit 24 not set                FAIL units
 21 Box 17: bit 26 (CC) not set           FAIL units
 22 Box 17: bit 27 not set                FAIL units
 23 Box 17: ZINFLD not set                FAIL units, host units
 24 Box 27: no message 3                  FAIL units
 25 Box 17: no GETCHA after the           NOT CAUGHT: Box 38 collects the
    terminator                            rest to the semicolon either way,
                                          and nothing reads $3 before it
 26 Box 15: the terminator not tested     FAIL the run (19 records of 20)
    after Box 14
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
import cards as hollerith                           # noqa: E402
from charsets import IQS                            # noqa: E402
from strap2 import optab7030 as O                   # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2 import symtab as S                      # noqa: E402
from strap2.a8 import A8, a8                        # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from strap2.getfld import FieldError                # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from check_strap2_7030 import BSV, card             # noqa: E402
from check_strap2_7030_main2 import Guide, unit_field  # noqa: E402
from check_strap2_7030_main4 import (cards_of, words_bits, HEAD, UNITW, DRIVER,  # noqa: E402
                                     VWORDS, DWORDS, iqs_words, DECK)
import printed_ops                                  # noqa: E402

MODULE = "StretchStrap2x7030Main6Tb" + os.environ.get("STRAP2_7030_TAG", "")
STEPS = 100000000
REC = HEAD + UNITW + 1          # main4's record and MMSG2
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


# (names, statement cards, the host's view: None = in the one host run,
#  else the FieldError number the host raises on the block alone)
BLOCKS = [
    ([""], ["(A*)DD,HELLO*"], None),                 # no dds (PINNED 1)
    ([""], ["(A*)DD(BU,30,6),AB C*"], None),         # A6, a blank
    ([""], ["(IQS*)DD(BU,64,8),XY.1*"], None),       # IQS
    ([""], ["(CC*)DD(BU,,12),A1*"], None),           # CC, 12 (PINNED 7)
    ([""], ["(CC*)DD(BU,24,8),AB*"], None),          # CC, 8: 84 (PINNED 3)
    ([""], ["(AQ)DD(BU,60,6), DONT PANIC Q"], None),  # C28-6129 p.16
    ([""], ["(A*)DD(BU,8,BS),XYZ*"], None),          # symbolic b.s.
    ([""], ["(A*)DD,NOEND"], 85),                    # 125 (PINNED 4)
    ([""], ["B, 1"], None),                          # Gcaz off again after 125
    (["", ""], ["(A*)DD,ABCDEFG", "HIJ*"], None),    # continued, Gcaz
    ([""], ["(A*)DDI,Q1*"], None),                   # DDI
    (["MSG"], ["(A*)DD,NAMED*"], None),              # named, no dds (PINNED 1)
    (["MSG2"], ["(IQS*)DD(BU,16,8),OK*"], None),     # named, a dds
    ([""], ["(A*)DD,X*;B,1"], None),                 # a statement after
    ([""], ["(A*)B,1"], None),                       # 3 (PINNED 6)
    ([""], ["(F7)DD,1"], None),                      # Fn: status 0 (main10)
    ([""], ["DD(BU,8),5"], None),                    # numeric: MQDD Box 6 (main7)
    ([""], ["(A*)DD"], 84),                          # no D field: 125 (PINNED 5)
]


def statements(blocks):
    out = []
    for b, (names, stmts, _h) in enumerate(blocks):
        parts = "".join(stmts).split(";")
        if parts[-1] == "":
            parts = parts[:-1]
        for k, p in enumerate(parts):
            out.append((b, k == 0, bool(names[0].strip()), p))
    return out


def deck_text(cards, n_rec):
    src = open(DECK).read()
    rows = []
    for c in cards:
        rows += [f"        DD(BU,64), (16){w:016X}" for w in iqs_words(c)]
    src = src.replace("INX     XW, INB, 0, 0\n", f"INX     XW, INB, {len(cards)}, 0\n", 1)
    assert src.endswith("        END\n")
    drv = DRIVER.replace("""        V+I, $9, {rec}.0
""", f"""        L(BU,64), MMSG2
        ST(BU,64), {REC - 1}.0($9)
        V+I, $9, {{rec}}.0
""", 1)
    return (src[:-len("        END\n")] + "\n".join(rows) + "\n" +
            drv.format(n=REC * (n_rec + 2), rec=REC, unitw=UNITW, vwords=VWORDS,
                       dwords=DWORDS) + "        END, START\n")


def run(cards, n_rec):
    text = deck_text(cards, n_rec)
    p2 = strap2.compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
    sym = lambda n: p2.val.symbol_value(p2.st.search(n))[0]          # noqa: E731
    word = lambda n: sym(n) // 64                                      # noqa: E731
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
    return r, sym, text


def deck_rows(text, label, count):
    at = text.index(f"\n{label} ")
    rows = text[at:].split("\n")[2:2 + count]
    return [int(r.split("(16)")[1], 16) for r in rows]


def tables_want():
    inv = {v: c for c, v in A8.items()}
    iq, cc = [], []
    for code in range(64):
        c = inv.get(code)
        iq.append(IQS.get(c, 0) if c else 0)
        try:
            cc.append(hollerith.column_bits(c) if c else 0)
        except ValueError:
            cc.append(0)
    w_iq = [int("".join(f"{v:02X}" for v in iq[8 * k:8 * k + 8]), 16) for k in range(8)]
    w_cc = [int("".join(f"{v:04X}" for v in cc[4 * k:4 * k + 4]), 16) for k in range(16)]
    return w_iq, w_cc


def code_of(mode, ch):
    if mode == "A":
        return a8(ch)
    if mode == "IQS":
        return IQS[ch]
    return hollerith.column_bits(ch)


def parse_dd(s):
    """'(A*)DD(BU,8),D...' -> (mode, terminator, op, [groups], has_comma)."""
    m = re.match(r"\((A|CC|IQS)(.)\)(DDI?|B)((?:\([^)]*\))*)(,?)", s)
    if not m:
        return None
    groups = re.findall(r"\(([^)]*)\)", m.group(4))
    return m.group(1), m.group(2), m.group(3), groups, bool(m.group(5))


def main():
    tb = O.Tables(printed_ops.optab_names()).layout()
    guide = Guide(tb)
    cards = [c for names, stmts, _h in BLOCKS for c in cards_of(names, stmts)] + \
        [card(" ", "", "END")]
    stmts = statements(BLOCKS) + [(len(BLOCKS), True, False, "END")]
    n_rec = len(stmts)
    r, sym, text = run(cards, n_rec)
    word = lambda n: sym(n) // 64                                      # noqa: E731

    w_iq, w_cc = tables_want()
    check("tables: the deck's A8IQS (8 words) and A8CC (16 words) as regenerated from "
          "charsets.py IQS and cards.py column_bits",
          (deck_rows(text, "A8IQS", 8), deck_rows(text, "A8CC", 16)), (w_iq, w_cc))

    o = r.stdout
    if r.returncode or "step cap" in o or not re.search(r"^PASS ERRC", o, re.M):
        tail = [ln for ln in (o + r.stderr).splitlines()
                if re.search(r"ERRC|FAIL|cap|cycles|rror|HALT", ln) and "Warning" not in ln]
        check("the run: ERRC 0, within the step cap", tail[-12:], "ok")
        return
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", o)}
    out, ua = word("OUTR"), word("UNITA")
    vlea, dicta, snap = sym("VLEA"), sym("DICTA"), word("SNAP")
    n_out = mem.get(word("OUTN"), 0) >> 40
    check(f"the run: a record a statement ({n_rec})", n_out, n_rec)
    if n_out != n_rec:
        return
    recs = [[mem.get(out + REC * k + j, 0) for j in range(REC)] for k in range(n_out)]

    # -- the host: one run over the blocks it accepts, the others alone ----------
    hblocks = [b for b in BLOCKS if b[2] is None]
    hcards = [c for names, stmts, _h in hblocks for c in cards_of(names, stmts)] + \
        [card(" ", "", "END")]
    st = S.SymbolTable(bottom=vlea, ucb=sym("AUVTAB"), cb=sym("SYMCB"), fw=dicta, limit=dicta)
    p1 = Pass1(hcards, symtab=st)
    p1.run()
    hunits = list(p1.units.intin())
    hmap, k = {}, 0
    for i, (b, *_r) in enumerate(stmts):
        if b == len(BLOCKS) or BLOCKS[b][2] is None:
            hmap[i] = k
            k += 1
    check("the host: a unit a statement it accepts; its messages 42 (the numeric DD's "
          "dds) only", (len(hunits), sorted(m for m, *_ in p1.msg.items)), (k, [42]))
    raised = []
    for names, stmts_, h in BLOCKS:
        if h is None:
            continue
        try:
            Pass1(cards_of(names, stmts_) + [card(" ", "", "END")]).run()
            raised.append(None)
        except FieldError as e:
            raised.append(e.number)
    check("PINNED 4, 5: the host raises FieldError 85 on (A*)DD,NOEND and 84 on (A*)DD "
          "(the deck: message 125 on both)", raised, [85, 84])

    # -- units -------------------------------------------------------------
    bad_g, bad_h, statuses, pins, digit = [], [], {}, {}, 0
    hostf = ["ZIFP2", "ZIFBO", "ZIFDD", "ZIFALL", "ZIFDSF", "ZIDDS", "ZINFLD", "ZIFNME",
             "ZINAME"]
    unit0 = ua * 64
    for i, (b, first, named, s) in enumerate(stmts):
        r_ = recs[i]
        st_, mmsg, mmsg2 = r_[0] >> 40, r_[3], r_[REC - 1]
        msgs = {k for k in range(64) if mmsg >> (63 - k) & 1} | \
            {64 + k for k in range(64) if mmsg2 >> (63 - k) & 1}
        unit = r_[HEAD:HEAD + 8]
        statuses[st_] = statuses.get(st_, 0) + 1
        pd = parse_dd(s)
        if pd is None:
            continue
        mode, term, op, groups, comma = pd
        g_st, g_msgs, g_loc, g_unit, g_coded = guide.box26(op, groups)
        g_unit, g_msgs = list(g_unit), set(g_msgs)
        if op == "B":
            got = (st_, sorted(msgs))
            want = (7, sorted(g_msgs | {3}))
            pins["6"] = (got, want)
            if got != want:
                bad_g.append((s, got, want))
            continue
        start = unit0 + 512 + len(g_coded)
        # the D field's characters: the host's (its ASCII text)
        hu = hunits[hmap[i]] if i in hmap else None
        if hu is not None:
            loc = p1.units.get(hu, U.DD_LOC)
            chars = "".join(chr(p1.mem.get(loc + 8 * j, 8))
                            for j in range(p1.units.get(hu, U.ZILPMS)))
        elif s == "(A*)DD,NOEND":
            chars = s.ljust(63)[len("(A*)DD,"):]    # to column 72: Gcaz keeps the blanks
        else:
            chars = ""
        symbolic = bool(g_unit[2] >> (63 - 30) & 1)
        dsf = bool(g_unit[2] >> (63 - 31) & 1)
        msgs_w = set(g_msgs)
        if mode == "CC":
            n = 12
            msgs_w.discard(37)              # C28-6129 p.30: 12 is legal for CC
            if not symbolic and (g_unit[3] >> 1) & 15 != 12:
                msgs_w.add(84)
        elif symbolic:
            n = 8
        else:
            n = ((g_unit[3] >> 1) & 15) if dsf else 8
        if hu is None:
            msgs_w.add(125)
        g_unit[1] |= (1 << 5) | (1 << 4) | (1 << 3)        # ZIFP2, ZIFBO, ZIFDD
        if first and named:                                 # Box 41, as main4
            digit = (digit + 1) % 10
            g_unit[1] |= 1 << 6                             # ZIFNME, bit 57
            g_unit[3] |= digit << 32                        # ZINAME, bits 28-31
        g_unit[3] &= ~(1 << 38)                             # ZIFALL off
        if not dsf:
            g_unit[3] |= 0o12210 << 1                       # ZIDDS BU,8,8
            g_unit[2] |= 1 << (63 - 31)                     # ZIFDSF
        g_unit[3] = (g_unit[3] & ~(((1 << 18) - 1) << 14)) | (len(chars) << 14)
        w6 = g_unit[6] & ~(((1 << 25) - 1) << 7)
        w6 |= start << 7
        w6 |= (len(chars) if symbolic else len(chars) * n) << 40
        w6 |= (0 if symbolic else 1) << (63 - 24)
        w6 |= (1 if mode == "CC" else 0) << (63 - 26)
        w6 |= (1 if symbolic else 0) << (63 - 27)
        w6 |= (1 if op == "DDI" else 0) << (63 - 28)         # CHOSEN (MQDD): a DDI
        g_unit[6] = w6
        data = "".join(bits_of(code_of(mode, c), n) for c in chars)
        want_bits = g_coded + data
        got_bits = "".join(bits_of(w, 64) for w in r_[HEAD + 8:HEAD + UNITW])[:len(want_bits)]
        got = (st_, sorted(msgs), r_[2] >> 40, [hex(w) for w in unit], got_bits,
               r_[4] >> 40, r_[6] >> 40)
        want = (0, sorted(msgs_w), g_loc << 6, [hex(w) for w in g_unit], want_bits,
                start + len(data), 0)
        if got != want:
            bad_g.append((s, got, want))
        if hu is None:
            continue
        for f in hostf:
            dv, hv = unit_field(unit, getattr(U, f)), p1.units.get(hu, getattr(U, f))
            if f == "ZIDDS" and not dsf:
                pins.setdefault("1", []).append((dv, hv))
                continue
            if dv != hv:
                bad_h.append((s, f, dv, hv))
        hloc = p1.units.get(hu, U.DD_LOC) - hu - U.FIXED_BITS
        if hloc != start - unit0 - 512:
            bad_h.append((s, "DD_LOC", start - unit0 - 512, hloc))
        tag = {"A": 0, "IQS": 1, "CC": 2}[mode]
        pins.setdefault("2", []).append(
            (p1.units.get(hu, U.ZIOTPT) & 3 == tag, p1.units.get(hu, U.ZILPMS) == len(chars),
             unit_field(unit, U.ZILPMS) == 0))
        if s.startswith("(CC*)DD(BU,24"):
            pins["3"] = (84 in msgs, 84 in {m for m, *_ in p1.msg.items})
        if s.startswith("(CC*)DD(BU,,12"):
            pins["7"] = (37 in msgs, 37 in {m for m, *_ in p1.msg.items})
    ndd = sum(1 for s in stmts if parse_dd(s[3]) and parse_dd(s[3])[2] != "B")
    check(f"units: the {ndd} alphabetic DD and DDI statements against the guide: status 0, "
          "messages, $5, the eight words, the D field's bits, Ibuffw, MFIELD; (A*)B,1 "
          "status 7 with message 3 (PINNED 6)", bad_g[:3], [])
    check("units: ZIFP2, ZIFBO, ZIFDD, ZIFALL, ZIFDSF, ZIDDS, ZINFLD, ZIFNME, ZINAME, the D field's "
          "place equal the host's", bad_h[:4], [])
    check("PINNED 1: a DD with no dds: the deck's ZIDDS BU,8,8 (0o12210), the host's "
          "BU,64,8 (0o12010)", sorted(set(pins.get("1", []))), [(0o12210, 0o12010)])
    check("PINNED 2: the host's ZIOTPT ends in the mode's tag and its ZILPMS counts the "
          "characters; the deck's ZILPMS 0", all(all(t) for t in pins.get("2", [])), True)
    check("PINNED 3: (CC*)DD(BU,24,8): message 84 on the deck, none in the host's Pass 1",
          pins.get("3"), (True, False))
    check("C28-6129 p.30: (CC*)DD(BU,,12) is no message 37, on the deck (Box 26, since "
          "2026-12-24; PINNED 7 before) or in the host", pins.get("7"), (False, False))
    want_st = {0: ndd + 5, 7: 1}
    check("statuses: the DDs, B,1, B, 1, (F7)DD,1, the numeric DD and END 0, (A*)B,1 7",
          statuses, want_st)

    # -- the table -----------------------------------------------------------
    f = st.dictionary
    hz = st.get(f["MSG"], "ZDDS")
    st.put(f["MSG"], "ZDDS", 0o12210)
    check("PINNED 1: MSG's ZDDS, the host's BU,64,8 (taken as the deck's BU,8,8 for the "
          "compare)", hz, 0o12010)
    cb = [mem.get(snap + k, 0) for k in range(4)]
    auv = mem.get(snap + 4, 0)
    hm = st.mem
    hcb = [hm.get(sym("SYMCB") + 64 * k, 64) for k in range(4)]
    check("table: SYMCB's words 2-3", [hex(cb[2]), hex(cb[3])], [hex(hcb[2]), hex(hcb[3])])
    m24 = 0xFFFFFF00FFFFFF00
    check("table: Auvtab and Auvbot", hex(auv & m24), hex(hm.get(sym("AUVTAB"), 64) & m24))
    fw, lw = cb[2] >> 40, (cb[2] >> 8) & 0xFFFFFF
    el = cb[3] >> 48
    nn = lw + el - fw
    check(f"table: the dictionary, {nn // el} entries, bit for bit",
          words_bits(mem, fw, nn), hm.get_str(fw, nn))
    top = auv >> 40
    check(f"table: the vle table, {top - vlea} bits, bit for bit",
          words_bits(mem, vlea, top - vlea), hm.get_str(vlea, top - vlea))
    print(f"INFO statuses: {statuses}; {len(st.dictionary)} symbols, vle table {top - vlea} bits")
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
