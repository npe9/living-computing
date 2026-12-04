#!/usr/bin/env python3
"""check_strap2_7030_main8.py -- the 7030 STRAP II's MAIN, step 4d-ii item 2:
DNUM's point, E and running exponent (DNADJ) in a numeric DD
(decks/strap2_7030.strap; DNUM charts CD-CE pp.108-109, text p.110; MQDDPA
p.111-113; the messages p.177; C28-6129 printed p.29, PDF 33; read in the
ink 2026-12-03), run on the Bluespec model, its units compared with the
guide worked here and with the host STRAP II's.

WHAT RUNS.  check_strap2_7030_main7.py's run (main6's driver and record),
under its own module name.

THE ORACLES.
  guide   main7's unit checks (status, messages, $5, the eight words,
          Ibuffw, MFIELD) and each field's Fig. 26 entry worked here from
          the text: the datum's exact value (its digits in the field's
          radix, times the radix to minus the places after the point, times
          10 to the E's exponent) truncated to 96 bits, its exponent, the
          sign byte, b (CHOSEN, the host's: a digit after a point, or an E
          with a point, or a negative nonzero E; C28-6129 p.29), the S and X
          entries.  The deck's fraction less that truncation is PINNED per
          statement (EXACT): DNUM reaches the value through MQ2 a digit at a
          time and DNADJ's MQDDPP (and MQ3, MQLL4 for a negative exponent),
          each truncating (check_strap2_7030_mqddpa.py measures them alone).
  host    main7's host fields, and its Fig. 26 entries translated (main7's
          PINNED 1) bit for bit but the fraction, whose difference from the
          deck's is PINNED per statement (HOST): dnum.py's mul and div are
          exact products and quotients truncated (OPEN for the host, as
          check_strap2_7030_mqddpa.py's PINNED 1).
  PINNED as well:
  2 "1.2.5": p.108 Box 22 to Box 20, message 48, and on (the digits
    continue: 1.25); the host raises DnumError 48, fatal.  OPEN for the
    host.
  3 FINDING (chart CE Box 28): as drawn, A on after an E sends each of the
    exponent's digits through Box 18, so "17.5E5" would be 1.75E4.  The
    deck saves the running exponent with P.R. (CHOSEN); this test's
    17.5E5, 1.5E1, 6.02E23 and 1.E2 hold it to C28-6129 p.29's reading.

NOT IN THE RUN: a second E (halt 17: message 50 has no box), Box 27's point
after S or X (halt 17), MQDNUM's operators.

29 records (28 statements and END), 1,537,493 model steps.

WHAT THE PINS SAY (measured 2026-12-03, after MQLL4's DL(N) correction,
check_strap2_7030_mqddpa.py).  Eighteen of the 28 data come out as the
exact value's 96-bit truncation, 0.1, 17.5E5, 6.02E23, -1.6E-19, 1E30,
(8)7.4E2 and (16)F.8 among them.  The deck is 1 ulp over it on 1E-30 (MQ3
of 10**30, the D*N path), and under it in magnitude on 1.5, 2.5S1, 1.5X3
and 1.25 (from 1.2.5) (15 x 10**-1: the truncated 1/10 times 15 gives
1.4999...), -0.25 and .5 (half an ulp: 0.25 less 2**-98, 0.5 less
2**-97), 3.14159265358979323846 with and without E2, and
12345678901234567890.123456789 (-2) (MQ2's truncated partial products).
The host (exact product and quotient, truncated) equals the deck on all
but three: 12345678901234567890.123456789 and 3.14159265358979323846E2 (the
deck 1 under) and 1E-30 (the deck 1 over).

MEASURED INJECTIONS, 2026-12-03, each into a copy of the deck (the deck
itself untouched, SHA-256 before and after; STRAP2_7030_DECK points the test
at the copy); control: all checks pass.  "guide", "exact", "host" (the
host's fraction), "hostbits" (the host's other bits) are the checks above;
the statement named is the first the guide check lists.  Injections 1-7 and
9-14 were run on the 27 statements before 3.14159265358979323846E2 was
added; 8 was NOT CAUGHT there and is caught since it was added.
  1 Box 28 as drawn: the running        FAIL guide, exact, host (17E5: as
    exponent not saved (PINNED 3)       drawn, even an integer's E is
                                        reduced by its own digits)
  2 Box 18: the running exponent never  FAIL guide, exact, host (1.5)
    reduced
  3 Box 20: no message 48               FAIL guide (1.2.5)
  4 Box 23: A not turned on             FAIL guide, exact, hostbits, host
  5 Box 24: C never on (no DNADJ in     FAIL guide, exact, host ((8)7.4E2)
    the radix)
  6 Box 26: the running exponent not    FAIL guide, exact, host ((8)7.4)
    zeroed after DNADJ
  7 Box 28: the radix not set to 10     FAIL guide, exact, host ((8)7.4E2)
  8 Box 28: P.R.'s low word not saved   FAIL guide, exact, host
                                        (3.14159265358979323846E2)
  9 b: a digit after the point not      FAIL guide, hostbits (1.5)
    marked
 10 b: a point with an E not marked     FAIL guide, hostbits (1.E2)
 11 b: a negative E not marked          FAIL guide, hostbits (17E-5)
 12 DNADJ Box 38: P.R. not multiplied   FAIL guide, exact, hostbits, host
 13 Box 31: P.R. not returned (its      FAIL guide, exact, hostbits, host
    high word)                          (17E5)
 14 Box 5: P.R. not zeroed (the E's     FAIL the run (ERRC 17<<40, halt 17)
    re-entry and the first)
14 of 14 caught.  All 14 re-run after MQLL4's DL(N) correction, on the
28 statements: the same FAIL sets (8 caught).
"""
import os
import re
import sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
sys.path.insert(0, HERE)
import check_strap2_7030_main7 as M7                 # noqa: E402
from strap2 import optab7030 as O                   # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from strap2.getfld import FieldError                # noqa: E402
from strap2.dnum import DnumError                   # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from check_strap2_7030 import card                  # noqa: E402
from check_strap2_7030_main2 import Guide, unit_field, exp12  # noqa: E402
from check_strap2_7030_main4 import cards_of, HEAD, UNITW  # noqa: E402
from check_strap2_7030_mqddpa import dbl           # noqa: E402
import printed_ops                                  # noqa: E402

M7.MODULE = "StretchStrap2x7030Main8Tb" + os.environ.get("STRAP2_7030_TAG", "")
REC = HEAD + UNITW + 1
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


BLOCKS = [
    ("DD(N),1.5", None),
    ("DD(N),0.1", None),
    ("DD(N),-0.25", None),
    ("DD(N),.5", None),
    ("DD(N),17.", None),                    # b 0: no digit after the point
    ("DD(N),0.0", None),                    # zero, b 1
    ("DD(N),3.14159265358979323846", None),  # P.R. past 48 bits: MQ2's a1*b2
    ("DD(N),12345678901234567890.123456789", None),
    ("DD(N),17E5", None),                   # b 0
    ("DD(N),17E-5", None),                  # b 1
    ("DD(N),17E-0", None),                  # b 0
    ("DD(N),17.5E5", None),                 # PINNED 3
    ("DD(N),1.5E1", None),                  # the exponents cancel: no DNADJ
    ("DD(N),1.E2", None),                   # b 1
    ("DD(N),6.02E23", None),
    ("DD(N),-1.6E-19", None),
    ("DD(N),1E30", None),
    ("DD(N),1E-30", None),
    ("DD(N),2.5E+3", None),
    ("DD(N),3.14159265358979323846E2", None),  # P.R. saved past 48 bits
    ("DD(N),(8)7.4", None),                 # Boxes 24-26: DNADJ in radix 8
    ("DD(N),(8)7.4E2", None),               # then E: radix 10 (Box 28)
    ("DD(N),(8)17E2", None),
    ("DD(N),(16)F.8", None),
    ("DD(N),(2)101.101", None),
    ("DD(N),2.5S1", None),
    ("DD(N),1.5X3", None),
    ("DD(N),1.2.5", 48),                    # PINNED 2
]

# PINNED: the deck's fraction less the exact value's truncation (EXACT) and
# less the host's (HOST), in units of the 96th bit, by statement; others 0.
EXACT = {"DD(N),1.5": -1, "DD(N),-0.25": F(-1, 2), "DD(N),.5": F(-1, 2),
         "DD(N),3.14159265358979323846": -1, "DD(N),12345678901234567890.123456789": -2,
         "DD(N),1E-30": 1, "DD(N),3.14159265358979323846E2": -1, "DD(N),2.5S1": -1,
         "DD(N),1.5X3": -1, "DD(N),1.2.5": -1}
HOST = {"DD(N),12345678901234567890.123456789": -1, "DD(N),1E-30": 1,
        "DD(N),3.14159265358979323846E2": -1}

DIG = "0123456789ABCDEF"


def field8(text):
    """(fn, exact value, S, X, b, messages) of a field without a g.p."""
    msgs, fn, radix, i = set(), None, 10, 0
    m = re.match(r"\((F(\d+)|(\d+))\)", text)
    if m:
        i = m.end()
        if m.group(2):
            fn = int(m.group(2))
        else:
            radix = int(m.group(3))
    m = re.match(r"([+-]?)([0-9A-F.]*)", text[i:])
    sign, body = m.group(1), m.group(2)
    i += m.end()
    if radix > 10:
        mant, e = body, None
    else:
        m2 = re.match(r"([0-9.]*)(E([+-]?\d*))?", text[i - len(body):])
        mant = m2.group(1)
        e = int(m2.group(3)) if m2.group(2) else None
        i = i - len(body) + m2.end()
    if mant.count(".") > 1:
        msgs.add(48)
    head, _, tail = mant.partition(".")
    tail = tail.replace(".", "")
    v = F(0)
    for c in head + tail:
        v = v * radix + DIG.index(c)
    v /= F(radix) ** len(tail)
    if e is not None:
        v *= F(10) ** e
    if sign == "-":
        v = -v
    point = "." in mant
    b = (point and len(tail) > 0) or (e is not None and (point or e < 0))
    s = x = None
    while i < len(text) and text[i] in "SX":
        m = re.match(r"[SX]([+-]?\d*)", text[i:])
        if text[i] == "S":
            s = (s or 0) | int(m.group(1) or "0", 8)
        else:
            x = int(m.group(1))
        i += m.end()
    assert i == len(text), text
    return fn, v, s or 0, x, b, msgs


def entry8(fn, v, s, x, b, more, ulp=0):
    """The entry; the fraction the exact value's truncation, plus ulp units of
    its 96th bit in magnitude (a 96-bit number, normalized afresh)."""
    out = "1" + bits_of(fn, 11) if fn is not None else "0"
    d = dbl(v)
    if ulp and not d.is_zero():
        d = dbl(d.exact() + (-1 if v < 0 else 1) * ulp * F(2) ** (d.exp - 96))
    if not d.is_zero():
        out += exp12(d.exp) + bits_of(d.frac, 96)
    else:
        out += "0" * 108
    out += bits_of(s | (8 if v < 0 else 0), 8) + ("1" if b else "0")
    out += "1" + exp12(x) if x is not None else "0"
    return out + "0" + ("1" if more else "0")


def val(bits, off):
    """The magnitude of the exponent and fraction at bit off (exp12, then 96)."""
    e = int(bits[off - 11:off - 1], 2) * (-1 if bits[off - 1] == "1" else 1)
    return F(int(bits[off:off + 96], 2)) * F(2) ** (e - 96)


def frac_diff(a, b, off, v):
    """a's magnitude less b's, in units of the 96th bit of the exact v."""
    d = (val(a, off) - val(b, off)) * F(2) ** (96 - dbl(v).exp)
    return int(d) if d.denominator == 1 else d


def main():
    tb = O.Tables(printed_ops.optab_names()).layout()
    guide = Guide(tb)
    cards = [c for s, _h in BLOCKS for c in cards_of([""], [s])] + [card(" ", "", "END")]
    n_rec = len(BLOCKS) + 1
    r, sym = M7.run(cards, n_rec)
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

    hcards = [c for s, h in BLOCKS if h is None for c in cards_of([""], [s])] + \
        [card(" ", "", "END")]
    p1 = Pass1(hcards)
    p1.run()
    hunits = list(p1.units.intin())
    hmap = {}
    for i, (s, h) in enumerate(BLOCKS):
        if h is None:
            hmap[i] = len(hmap)
    check("the host: a unit a statement it accepts, no messages",
          (len(hunits), sorted(m for m, *_ in p1.msg.items)), (len(hmap) + 1, []))
    raised = []
    for s, h in BLOCKS:
        if h is None:
            continue
        try:
            Pass1(cards_of([""], [s]) + [card(" ", "", "END")]).run()
            raised.append(None)
        except (FieldError, DnumError) as e:
            raised.append(e.number)
    check("PINNED 2: the host raises 48 on 1.2.5 (the deck: the message, and on)",
          raised, [h for _s, h in BLOCKS if h is not None])

    bad_g, bad_h, bad_t, statuses = [], [], [], {}
    got_x, got_hx = {}, {}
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
        fn, v, sb, x, b, fm = field8(m.group(3))
        msgs_w |= fm
        off = 1 + (11 if fn is not None else 0) + 12
        exact_bits = entry8(fn, v, sb, x, b, False)
        got_bits = "".join(bits_of(w, 64) for w in r_[HEAD + 8:HEAD + UNITW])
        got_bits = got_bits[len(g_coded):len(g_coded) + len(exact_bits)]
        if v:
            u = frac_diff(got_bits, exact_bits, off, v)
            if u:
                got_x[s] = u
        want_bits = entry8(fn, v, sb, x, b, False, EXACT.get(s, 0))
        g_unit[1] |= (1 << 5) | (1 << 4) | (1 << 3)
        g_unit[3] &= ~(1 << 38)
        g_unit[3] = (g_unit[3] & ~(((1 << 18) - 1) << 14)) | (1 << 14)
        g_unit[6] = (g_unit[6] & ~(((1 << 25) - 1) << 7)) | (start << 7) | (1 << 38)
        got = (st_, sorted(msgs), r_[2] >> 40, [hex(w) for w in unit], got_bits,
               r_[4] >> 40, r_[6] >> 40)
        want = (0, sorted(msgs_w), g_loc << 6, [hex(w) for w in g_unit], want_bits,
                start + len(want_bits), 0)
        if got != want:
            bad_g.append((s, got, want))
        hu = hunits[hmap[i]] if i in hmap else None
        if hu is None:
            continue
        for f in hostf:
            dv, hv = unit_field(unit, getattr(U, f)), p1.units.get(hu, getattr(U, f))
            if dv != hv:
                bad_h.append((s, f, dv, hv))
        if p1.units.get(hu, U.DD_NUMERIC) != unit_field(unit, U.DD_NUMERIC):
            bad_h.append((s, "ZIOTPT.25"))
        hbits, _ch, _hl = M7.host_entries(p1, hu)
        if v:
            hu_ = frac_diff(got_bits, hbits, off, v)
            if hu_:
                got_hx[s] = hu_
        # the host's bits with the deck's exponent and fraction: the rest bit for bit
        hb = hbits[:off - 12] + got_bits[off - 12:off + 96] + hbits[off + 96:]
        if hb != got_bits:
            bad_t.append((s, got_bits, hbits))
    check(f"units: the {len(BLOCKS)} numeric DDs against the guide: status 0, messages, "
          "$5, the eight words, the Fig. 26 entry bit for bit (the fraction through "
          "EXACT), Ibuffw, MFIELD", bad_g[:3], [])
    check("the deck's fractions less the exact values' truncation (EXACT)", got_x, EXACT)
    check("units: ZIFP2, ZIFBO, ZIFDD, ZIFALL, ZIFDSF, ZIDDS, ZINFLD, ZIOTPT.25 equal "
          "the host's", bad_h[:4], [])
    check("units: the host's Fig. 26 entries, translated, equal the deck's bit for bit "
          "but the fraction", bad_t[:3], [])
    check("the deck's fractions less the host's (HOST)", got_hx, HOST)
    check("statuses: every DD 0", statuses, {0: len(BLOCKS)})
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
