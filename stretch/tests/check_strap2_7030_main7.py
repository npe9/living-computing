#!/usr/bin/env python3
"""check_strap2_7030_main7.py -- the 7030 STRAP II's MAIN, step 4d-ii's
numeric part: MQDD's Boxes 6-37 for a numeric DD (decks/strap2_7030.strap;
MQDD charts CJ p.98 and CK p.99, text p.100; p.21 Bem; Fig. 26 p.193;
MQDNUM chart CF p.104 Boxes 3-6; DNUM charts CD-CE pp.108-109, text p.110;
MQ2 p.112; the messages pp.176-177; C28-6129 printed pp.27-30, PDF 31-34;
the Reference Manual printed pp.39-40, 96, 101; read in the ink
2026-12-03), run on the Bluespec model, its units compared with the guide
worked here and with the host STRAP II's.

WHAT RUNS.  check_strap2_7030_main6.py's driver and record (main4's and
MMSG2): STINIT, MAIN once a statement, a record each, SYMCB and Auvtab at
the end.

THE ORACLES.
  units   the guide: main2's Guide.box26 for the op's dds, then MQDD: ZIFP2,
          ZIFBO, ZIFDD on, ZIFALL off (Box 1); with no dds ZIDDS N,64,4
          (0o6004), ZIFDSF and message 42 (Box 11); ZIOTPT.32 the first
          entry's bit (Box 3) and ZIOTPT.25 (p.158: "Numeric DD's are
          identified by the bit Ziotpt.25 being on ... turned on by the MQDD
          subroutine"); ZINFLD the fields; Ibuffw past the entries; MFIELD 0;
          and each field's Fig. 26 entry worked from the field's text here
          (fields() below): a and Fn, the integer's exponent (the
          accumulator's bits 0-11: flag 0, ten bits, sign; RefMan p.39) and
          its 96-bit fraction, normalized, zero all zeros; the sign byte
          (the S entry, octal, ORed; the number's sign at bit 4, RefMan
          p.40); b 0; c and X (12 bits, laid as the exponent); the g.p.
          chain (d, n and the coded expression: from the host, translated,
          the guide does not encode expressions); e.  Message 47 for a digit
          over the radix (the digit used), 65 for a second radix, 67 for a
          character Box 29 cannot take.
  host    the host Pass 1 (strap2/pass1.py) on the same cards: ZIFP2, ZIFBO,
          ZIFDD, ZIFALL, ZIFDSF, ZIDDS, ZINFLD, ZIOTPT.25 and the D field's
          place relative to the unit; and its Fig. 26 entries (dnum.py
          store_entry) translated into the deck's layout by the pinned
          differences, bit for bit against the deck's.
  PINNED, where the two differ:
  1 Fig. 26's layout: the host writes its exponent sign-magnitude (sign at
    the first bit, 11 bits) where the deck stores the accumulator's
    (flag, ten bits, sign), and one bit `m`, the number's sign, after the
    sign byte, where the deck has the sign in the sign byte's bit 4 (the
    accumulator's sign byte register).  The special exponent likewise.
    Compared through the translation; the translation is checked to move
    every bit (the host's entries are one bit longer each).
  2 Three messages the host raises (fatal, the statement lost) where the
    deck reports and goes on (p.110 Box 17: the digit is used; p.100 Box
    37 and Box 31 go on to Box 29): (8)19, DnumError 47; 17S1(8),
    FieldError 65; 5Q, FieldError 67.  OPEN for the host.  Since step
    4d-ii item 1 (MQDNUM's operators, check_strap2_7030_main9.py) the
    deck's 5Q is MQDNUM Box 39's improper ending: Box 38's message (66,
    CHOSEN) and Box 41's zero datum, then MQDD Box 31's 67.
  3 Not a host difference, a FINDING about the guide: an integer of 2**96
    or more cannot be held in 96 bits, and the deck's fraction is not the
    exact integer truncated.  DNUM Box 13 (p.110, "PREVIOUS RESULTS (P.R.)
    TIMES RADIX+NO. BECOMES NEW P.R.") works a digit at a time in double
    precision, each step truncated, and so does the host's dnum.py: the
    deck's entries equal the host's bit for bit, and both are 1 unit in the
    96th bit below the exact value on 12345678901234567890123456789012345
    and 2 below on -98765432109876543210987654321098765 (STEPWISE below).
    2**96+1 and a 112-bit (16) field come out exactly truncated.  The print
    supports the stepwise result (the deck's and the host's); the guide
    takes the exact value and pins the difference.
  4 A P-mode dds, DD(P,Q9),5: as check_strap2_7030_main2.py's pmode, the
    host keeps a coded expression and a made-up dds where p.23 keeps the
    symbol's characters, so ZIDDS, ZIFDSF and the D field's place (after
    those characters) are not compared with the host; the guide checks
    them, and that MQDD Box 2 takes the P-mode dds as given (no 42).

THE CASES.  Integers: 5, -17, +9, 0; no dds (42); a P-mode dds (PINNED
4); 2**96-1 (MQ2's double precision products exercised; RefMan p.101) and
four of 97 bits or more (PINNED 3); several fields (ZINFLD, e); a field's
own radix (8), (16), (2) and its Fn (F7), each lasting the field (the next
field decimal again, C28-6129 p.29 a); a digit over its radix (47); S
alone (no datum, Box 9 NO), 17S10, an S with two digits, a negative number
with S; X, a negative X, S and X together; g.p.s: (.5)1 with no datum (Box
22), 572(.59)1 (MQDNUM Box 5, MQDD Box 24), (8)4762(.10)707 (the g.p. in
the field's radix, C28-6129 p.30 c), (8,.3)5, (.3,8)5, S then a g.p.; a
second radix after S (65); a character Box 29 cannot take (67, and since
step 4d-ii item 1 MQDNUM's 66 and a zero datum before it).

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.

33 records (32 statements and END), 1.67M model steps.  NOT IN THE RUN:
the forms that halt 17, since a halt ends the run (operators, levels and
system symbols are check_strap2_7030_main9.py's since step 4d-ii item 1:
this run passes with them written, 1,786,966 model steps); main6's
(F7)DD,1 (status 3) stands for an operation's entry mode.  A point and E (DNUM, step 4d-ii item 2) are
check_strap2_7030_main8.py's; this run passes unchanged with them written
(1,700,694 model steps).

MEASURED INJECTIONS, 2026-12-03, each into a copy of the deck (the deck
itself untouched, checked by its SHA-256 before and after; STRAP2_7030_DECK
points the test at the copy); control: all checks pass.  "guide" is the
units check against the guide, "host" the host fields, "entries" the host's
translated entries.  Injections 1-25 were run on the 27 statements
before the four long integers and the P-mode case were added (26 and a
rerun of 6 on 31, 27 on all 32): 26 of 27 caught.  The "FAIL" sets are observed; where a statement is
named, it is the first the check lists.
  1 Box 6: ZIOTPT.25 not set              FAIL guide, host
  2 Box 11: no message 42                 FAIL guide
  3 Box 6: Bem's op word not copied (a    FAIL guide, entries
    field's radix lasts to the next)
  4 Box 7: '(' not tested                 FAIL guide, entries
  5 DNUM Box 13: P.R. not times the radix FAIL guide, entries
  6 MQ2: a2 x b1 left out                 FAIL guide, entries (2**96-1
                                          first); rerun on the 31: the
                                          same
  7 DNUM Box 9: a minus not subtract      FAIL guide, entries
  8 DNUM Box 6: D (radix over 10) never   FAIL guide, entries
    on
  9 DNUM Box 17: no message 47            FAIL guide
 10 Box 31: no message 67                 FAIL guide
 11 Box 37: no message 65                 FAIL guide
 12 Box 21: S stored, not ORed            FAIL guide, entries
 13 Box 21: S read in base 7, not 8       FAIL guide, entries
 14 Box 32: X's sign lost                 FAIL guide, entries
 15 Box 32: c not set                     FAIL guide, entries
 16 Box 29: e not set                     FAIL guide, entries
 17 Box 34: ZINFLD not set                FAIL guide, host
 18 Box 24: the g.p./radix bit not tested FAIL the run (ERRC 17<<40, halt
                                          17: Box 27's point, 572(.59)1)
 19 Box 36: a g.p. at Box 28 taken for a  FAIL guide, entries
    radix
 20 Box 23: the g.p.'s radix not the      FAIL guide, entries
    field's
 21 GETFGP: GFGPR not set                 FAIL guide, entries
 22 Box 15: Fn's n not stored             FAIL guide, entries
 23 Box 20: the number's sign not in the  FAIL guide, entries
    sign byte
 24 MQDNUM: the result not kept over its  FAIL guide, entries
    tests (a VFL load replaces it)
 25 Box 19: a field-start g.p. not tested FAIL guide, entries
    (Box 22 not taken)
 26 MQ2: a1 x b2 left out                 NOT CAUGHT: DNUM's radix word has
                                          a zero low half, so b2 is always
                                          0 and MQ2B skips the product; the
                                          branch waits for MQDDPA's
                                          operands (step 4d-ii item 3);
                                          caught since by
                                          check_strap2_7030_mqddpa.py's
                                          injection 1
 27 Box 2: a P-mode dds not taken as a    FAIL guide (DD(P,Q9),5, message
    dds given (Box 11's 42 and N,64,4)    42).  Before the case was added:
                                          NOT CAUGHT here, and main2's
                                          DD(P,Q9),0 cannot catch it in a
                                          deck copy (its DECK is fixed)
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
from strap2.bits import field as bits_of            # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from strap2.getfld import FieldError                # noqa: E402
from strap2.dnum import DnumError                   # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from check_strap2_7030 import BSV, card             # noqa: E402
from check_strap2_7030_main2 import Guide, unit_field, exp12  # noqa: E402
from check_strap2_7030_main4 import (cards_of, HEAD, UNITW, DRIVER,  # noqa: E402
                                     VWORDS, DWORDS, iqs_words, DECK)
import printed_ops                                  # noqa: E402

MODULE = "StretchStrap2x7030Main7Tb" + os.environ.get("STRAP2_7030_TAG", "")
STEPS = 100000000
REC = HEAD + UNITW + 1
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


# (statement, None: in the one host run, else the FieldError the host raises)
BLOCKS = [
    ("DD(N),5", None),
    ("DD(N),-17", None),
    ("DD(N),+9", None),
    ("DD(N),0", None),
    ("DD,123", None),                               # no dds: 42
    ("DD(P,Q9),5", None),                           # a P-mode dds: no 42 (PINNED 4)
    ("DD(N),79228162514264337593543950335", None),  # 2**96 - 1
    ("DD(N),79228162514264337593543950337", None),  # 2**96 + 1: truncated
    ("DD(N),12345678901234567890123456789012345", None),  # PINNED 3
    ("DD(N),-98765432109876543210987654321098765", None),
    ("DD(N),(16)FFFFFFFFFFFFFFFFFFFFFFFFFFFF", None),  # 112 bits
    ("DD(N),1,2,3", None),                          # ZINFLD 3
    ("DD(N),(8)777,10", None),                      # the radix lasts the field
    ("DD(N),(16)FF", None),
    ("DD(N),(2)101", None),
    ("DD(N),(F7)12,3", None),                       # Fn, a = 1
    ("DD(N),(8)19", 47),                            # 47, the 9 used (PINNED 2)
    ("DD(N),S10", None),                            # Box 9 NO
    ("DD(N),17S10", None),
    ("DD(N),3S177", None),
    ("DD(N),-3S1", None),                           # the sign and S ORed
    ("DD(N),5X3", None),
    ("DD(N),5X-3", None),
    ("DD(N),2S1X12", None),
    ("DD(N),(.5)1", None),                          # Box 22, 23
    ("DD(N),572(.59)1", None),                      # MQDNUM Box 5, Box 24
    ("DD(N),(8)4762(.10)707", None),                # C28-6129 p.30 c: 707 octal
    ("DD(N),(8,.3)5", None),
    ("DD(N),(.3,8)5", None),
    ("DD(N),4S2(.6)3", None),                       # Box 28, 33, 36
    ("DD(N),17S1(8)", 65),                          # Box 37: 65 (PINNED 2)
    ("DD(N),5Q", 67),                               # Box 31: 67 (PINNED 2)
]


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
    return r, sym


# ---- the guide ---------------------------------------------------------------
DIG = "0123456789ABCDEF"


def split_fields(d):
    """The D field's fields at the commas outside parentheses."""
    out, depth, cur = [], 0, ""
    for c in d:
        if c == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        depth += (c == "(") - (c == ")")
        cur += c
    return out + [cur]


def field(text):
    """One field: (fn, value, S, X, has a g.p., messages), worked from C28-6129
    pp.27-30 and MQDD's boxes."""
    msgs, fn, radix, gp, i = set(), None, 10, False, 0
    m = re.match(r"\((F(\d+)|(\d+)|\.\d+(,\d+)?|\d+,\.\d+)\)", text)
    if m:
        i = m.end()
        if m.group(2):
            fn = int(m.group(2))
        elif m.group(3):
            radix = int(m.group(3))
        else:
            return fn, 0, 0, None, True, msgs     # Box 22: no datum, the rest the g.p.'s
    m = re.match(r"[+-]?[0-9A-F]*", text[i:])
    num = m.group(0)
    i += m.end()
    v = 0
    for c in num.lstrip("+-"):
        if DIG.index(c) >= radix:
            msgs.add(47)
        v = v * radix + DIG.index(c)
    if num.startswith("-"):
        v = -v
    if num and i < len(text) and text[i] not in "SX(":
        # MQDNUM Box 39 "PROPER ENDING HERE" NO: Box 38's message (66,
        # CHOSEN) and Box 41's zero result (step 4d-ii item 1); then MQDD.
        msgs.add(66)
        v = 0
    s = x = None
    while i < len(text) and text[i] in "SX":
        m = re.match(r"[SX]([+-]?\d*)", text[i:])
        if text[i] == "S":
            s = (s or 0) | int(m.group(1) or "0", 8)
        else:
            x = int(m.group(1))
        i += m.end()
    if text[i:i + 2] == "(.":
        return fn, v, s or 0, x, True, msgs     # the rest is the g.p.'s value
    elif text[i:i + 1] == "(":
        msgs.add(65)
        i = text.index(")", i) + 1
    if text[i:]:
        msgs.add(67)
    return fn, v, s or 0, x, gp, msgs


# PINNED 3: a field whose 96-bit fraction is not the exact integer's,
# truncated: DNUM Box 13 (p.110) takes P.R. x radix + digit a digit at a
# time in double precision, each step truncated to 96 bits; the units in
# the last place by which the deck's (and the host's) fraction differs.
STEPWISE = {"DD(N),12345678901234567890123456789012345": -1,
            "DD(N),-98765432109876543210987654321098765": -2}


def entry(fn, v, s, x, chain, more, ulp=0):
    out = "1" + bits_of(fn, 11) if fn is not None else "0"
    n = abs(v)
    if n:
        e = n.bit_length()
        out += exp12(e) + bits_of((n << (96 - e) if e <= 96 else n >> (e - 96)) + ulp, 96)
    else:
        out += "0" * 108
    out += bits_of(s | (8 if v < 0 else 0), 8) + "0"
    out += "1" + exp12(x) if x is not None else "0"
    return out + chain + ("1" if more else "0")


# ---- the host's entries in the deck's layout (PINNED 1) ------------------------
def host_entries(p1, unit):
    """The host's Fig. 26 entries of UNIT, translated: (the deck-layout bits, a
    list of each field's chain bits, the host's length in bits)."""
    mem = p1.mem
    p0 = p = p1.units.get(unit, U.DD_LOC)
    out, chains = "", []

    def sm(e):                      # the host's sign-magnitude 12 bits
        return -(e & 2047) if e >> 11 else e & 2047
    while True:
        a = mem.get(p, 1)
        out += str(a)
        p += 1
        if a:
            out += bits_of(mem.get(p, 11), 11)
            p += 11
        e = sm(mem.get(p, 12))
        frac = mem.get_str(p + 12, 96)
        p += 108
        sb = mem.get(p, 8)
        neg = mem.get(p + 8, 1)
        b, c = mem.get(p + 9, 1), mem.get(p + 10, 1)
        p += 11
        out += (exp12(e) if "1" in frac else "0" * 12) + frac + bits_of(sb | (8 * neg), 8)
        out += f"{b}{c}"
        if c:
            out += exp12(sm(mem.get(p, 12)))
            p += 12
        _gps, q = p1.val.read_chain(mem, p)
        ch = mem.get_str(p, q - p)
        chains.append(ch)
        out += ch
        p = q
        more = mem.get(p, 1)
        out += str(more)
        p += 1
        if not more:
            return out, chains, p - p0


def main():
    tb = O.Tables(printed_ops.optab_names()).layout()
    guide = Guide(tb)
    cards = [c for s, _h in BLOCKS for c in cards_of([""], [s])] + [card(" ", "", "END")]
    n_rec = len(BLOCKS) + 1
    r, sym = run(cards, n_rec)
    word = lambda n: sym(n) // 64                                      # noqa: E731
    o = r.stdout
    if r.returncode or "step cap" in o or not re.search(r"^PASS ERRC", o, re.M):
        tail = [ln for ln in (o + r.stderr).splitlines()
                if re.search(r"ERRC|FAIL|cap|cycles|rror|HALT", ln) and "Warning" not in ln]
        check("the run: ERRC 0, within the step cap", tail[-12:], "ok")
        return
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", o)}
    out, ua = word("OUTR"), word("UNITA")
    n_out = mem.get(word("OUTN"), 0) >> 40
    check(f"the run: a record a statement ({n_rec})", n_out, n_rec)
    if n_out != n_rec:
        return
    recs = [[mem.get(out + REC * k + j, 0) for j in range(REC)] for k in range(n_out)]

    # -- the host: one run over the blocks it accepts, the others alone ----------
    hcards = [c for s, h in BLOCKS if h is None for c in cards_of([""], [s])] + \
        [card(" ", "", "END")]
    p1 = Pass1(hcards)
    p1.run()
    hunits = list(p1.units.intin())
    hmap = {}
    for i, (s, h) in enumerate(BLOCKS):
        if h is None:
            hmap[i] = len(hmap)
    check("the host: a unit a statement it accepts; its message 42 (DD,123) only",
          (len(hunits), sorted(m for m, *_ in p1.msg.items)), (len(hmap) + 1, [42]))
    raised = []
    for s, h in BLOCKS:
        if h is None:
            continue
        try:
            Pass1(cards_of([""], [s]) + [card(" ", "", "END")]).run()
            raised.append(None)
        except (FieldError, DnumError) as e:
            raised.append(e.number)
    check("PINNED 2: the host raises 47 on (8)19, 65 on 17S1(8), 67 on 5Q (the deck: the "
          "message, and on)", raised, [h for _s, h in BLOCKS if h is not None])

    # -- units -------------------------------------------------------------
    bad_g, bad_h, bad_t, statuses, pins = [], [], [], {}, []
    hostf = ["ZIFP2", "ZIFBO", "ZIFDD", "ZIFALL", "ZIFDSF", "ZIDDS", "ZINFLD"]
    unit0 = ua * 64
    for i, (s, h) in enumerate(BLOCKS):
        r_ = recs[i]
        st_, mmsg, mmsg2 = r_[0] >> 40, r_[3], r_[REC - 1]
        msgs = {k for k in range(64) if mmsg >> (63 - k) & 1} | \
            {64 + k for k in range(64) if mmsg2 >> (63 - k) & 1}
        unit = r_[HEAD:HEAD + 8]
        statuses[st_] = statuses.get(st_, 0) + 1
        m = re.match(r"(DDI?)((?:\([^)]*\))*),(.*)", s)
        op, groups = m.group(1), re.findall(r"\(([^)]*)\)", m.group(2))
        g_st, g_msgs, g_loc, g_unit, g_coded = guide.box26(op, groups)
        g_unit, msgs_w = list(g_unit), set(g_msgs)
        start = unit0 + 512 + len(g_coded)
        flds = split_fields(m.group(3))
        hu = hunits[hmap[i]] if i in hmap else None
        hbits, hchains, hlen = host_entries(p1, hu) if hu is not None else (None, [], 0)
        want_bits = ""
        for k, f in enumerate(flds):
            fn, v, sb, x, gp, fm = field(f)
            msgs_w |= fm
            chain = hchains[k] if gp and k < len(hchains) else ("?" if gp else "0")
            want_bits += entry(fn, v, sb, x, chain, k < len(flds) - 1, STEPWISE.get(s, 0))
        g_unit[1] |= (1 << 5) | (1 << 4) | (1 << 3)        # ZIFP2, ZIFBO, ZIFDD
        g_unit[3] &= ~(1 << 38)                             # ZIFALL off
        if not g_unit[2] >> (63 - 31) & 1 and not g_unit[2] >> (63 - 26) & 1:  # Box 11
            g_unit[3] |= 0o6004 << 1
            g_unit[2] |= 1 << (63 - 31)
            msgs_w.add(42)
        g_unit[3] = (g_unit[3] & ~(((1 << 18) - 1) << 14)) | (len(flds) << 14)
        g_unit[6] = (g_unit[6] & ~(((1 << 25) - 1) << 7)) | (start << 7) | (1 << 38)
        got_bits = "".join(bits_of(w, 64) for w in r_[HEAD + 8:HEAD + UNITW])
        got_bits = got_bits[len(g_coded):len(g_coded) + len(want_bits)]
        got = (st_, sorted(msgs), r_[2] >> 40, [hex(w) for w in unit], got_bits,
               r_[4] >> 40, r_[6] >> 40)
        want = (0, sorted(msgs_w), g_loc << 6, [hex(w) for w in g_unit], want_bits,
                start + len(want_bits), 0)
        if got != want:
            bad_g.append((s, got, want))
        if hu is None:
            continue
        pmode = unit_field(unit, U.ZIFPMN)
        for f in hostf:
            if pmode and f in ("ZIDDS", "ZIFDSF"):          # PINNED 4
                continue
            dv, hv = unit_field(unit, getattr(U, f)), p1.units.get(hu, getattr(U, f))
            if dv != hv:
                bad_h.append((s, f, dv, hv))
        if p1.units.get(hu, U.DD_NUMERIC) != unit_field(unit, U.DD_NUMERIC):
            bad_h.append((s, "ZIOTPT.25"))
        hloc = p1.units.get(hu, U.DD_LOC) - hu - U.FIXED_BITS
        if hloc != start - unit0 - 512 and not pmode:
            bad_h.append((s, "DD_LOC", start - unit0 - 512, hloc))
        if hbits != got_bits:
            bad_t.append((s, got_bits, hbits))
        pins.append(hlen - len(hbits) == len(flds))
    check(f"units: the {len(BLOCKS)} numeric DDs against the guide: status 0, messages, "
          "$5, the eight words, the Fig. 26 entries bit for bit, Ibuffw, MFIELD",
          bad_g[:3], [])
    check("units: ZIFP2, ZIFBO, ZIFDD, ZIFALL, ZIFDSF, ZIDDS, ZINFLD, ZIOTPT.25, the D "
          "field's place equal the host's", bad_h[:4], [])
    check("units: the host's Fig. 26 entries, translated (PINNED 1), equal the deck's bit "
          "for bit", bad_t[:3], [])
    check("PINNED 1: the host's entries are one bit (m) longer a field, every one",
          (len(pins), all(pins)), (len(hmap), True))
    check("statuses: every DD 0", statuses, {0: len(BLOCKS)})
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
