#!/usr/bin/env python3
"""check_strap2_7030_main11.py -- the 7030 STRAP II's MAIN, step 4d-ii's
"left" list items 2-5: the numeric DD's edges (decks/strap2_7030.strap;
MQDD charts CJ p.98 and CK p.99, text p.100; MQDNUM chart CF p.104; the
messages pp.176-178; C28-6129 printed pp.27-30, PDF 31-34; read in the ink
2026-12-04), run on the Bluespec model, its units compared with the guide
worked here and with the host STRAP II's.

WHAT RUNS.  check_strap2_7030_main7.py's run (main6's driver and record),
under its own module name.

THE ITEMS.
  A '(' after a datum, and Box 27's point (items 2 and 5).
    Chart CJ Box 24 is "G.P./RADIX BIT ON (TURN OFF)", and chart CK Boxes
    27 (a point), 28 (a '(') and CK.22 (Box 24's YES) all enter Box 33
    MQDEMA, "PROCESS G.P. OR RADIX"; Box 36 sends a g.p. to Box 23 (GETFLD,
    CJ.13), a radix to Box 37's error (p.177's 65 "MORE THAN 1 RADIX OR
    PAREN. ENTRY", MQDD's; p.100: "another radix at this point would be an
    error, and is error flagged").  CHOSEN: MQDNUM's Box 5 after a datum
    takes any '(' (the bit is G.P./RADIX), where chart CF draws Box 5 NO to
    Box 2, a new level that would drop the datum.  Box 27's point is the
    one MQDNUM leaves when Box 32 evaluated X and met "(." ("5X3(.6)1");
    CHOSEN: a radix there ("5X3(8)", the bit still on, since Box 32 returns
    to Box 25, not past Box 24) is Box 27 YES too, and a bare point after S
    is read as the chart draws it, as "(.": "4S2.6)1" is 4S2 with the g.p.
    (.6)1.
  A second E, and a specified exponent of 2**24 or more (item 3).  Message
    50 "MORE THAN ONE E IN NUM. DD" (p.177, DNUM's) has no box: CHOSEN, as
    Box 20's 48 for a second point, the E is passed over and the digits
    after it join the specified exponent ("5E2E3" is 5E23).  The exponent,
    specified less running, goes to DNADJ whole, and MQDDPP's Boxes 3, 15-16
    (chart CI p.111) give 113 and the bound 2**18 - 1 for one of 2**18 or
    more; the rows here are zero data, whose bounded power (it overflows
    the 7030's exponent) is multiplied away.
  The exponent range (item 4; RefMan printed pp.78-79, 83, 85-86, PDF
    81-82, 86, 88-89; Buchholz pp.109-110; C28-6129 printed pp.27, 54).  A
    result past +-1023 has the exponent flag; the machine turns on XPO or
    XPU when it generates one.  CHOSEN: Box 16 turns both off before
    MQDNUM, and MQDST gives 45 "UNATTAINABLE VALUE" (p.176) when the result
    is flagged and either came on; it stores XFP as MQINF (the exponent
    field 1,0,0, the fraction one half, the sign kept) and XFN as zero.
    MQFLG, at MQ1's, MQ2's and MQLL4's exits, turns a flagged zero
    fraction (the machine's indeterminate result, Figure 23) into MQINF or
    MQEPS, so DNUM's Box 35 does not read an overflowed power as the
    number zero.  X (Box 32) over 1023, or of 2**24 and more, is 113 and
    the bound 1023 with its sign (was halt 17).  The guide (ranged()):
    binary exponent >= 1024 is MQINF and 45, <= -1024 zero and 45.
    FINDING (RANGE_FINDING): 1E-308 is in range, but DNADJ raises 10 to 308
    (XFP) before MQ3 inverts it: 45 and zero.
  $INF and a zero divisor (item 5).  $INF (N28-1081 p.20) is MQINF's word in
    MQCTAB (CHOSEN; was halt 17); its flag is propagated, so no 45 ($INF,
    -$INF, 2*$INF; the $INF row follows 0.0E262144, whose unflagged
    overflow leaves XPO on).  A zero divisor (chart CI has no box; RefMan
    printed p.93, PDF 96: the divide is suppressed, the accumulator
    unchanged): CHOSEN, 78 "DIVISION BY ZERO, DIVISOR IGNORED" (p.177,
    VALUE's) and the dividend (was halt 17).

THE ORACLES.
  guide   main10's unit checks (status, messages, $5, the eight words,
          Ibuffw, MFIELD, each field's Fig. 26 entry worked exactly by
          main9's chart walk, truncated to 96 bits, the deck's fraction less
          the truncation PINNED per field, EXACT), with the parenthesis
          after the datum or the tail read as above: a g.p. is d = 1 and its
          n and coded expression (the chain), which is the host's for the
          same g.p. written alone (CHAIN_SRC: "DD(N),(.6)1" for "(.6)1",
          the chain GETFLD makes not depending on what came before it); a
          radix or an Fn is 65 and d = 0, the rest of the field Box 31's 67.
  host    main7's host fields and its Fig. 26 entries translated, bit for
          bit but the fraction (HOST), for the statements the host takes.
  PINNED (OPEN for the host):
  2 the host raises 65 (fatal, the statement lost) on a radix or Fn after
    a datum or after X: 17(8), 17(8),2, 17(F3), 5X3(8); the deck gives 65
    and goes on.  It raises 67 on 4S2.6)1, which the deck reads as the g.p.
    (.6)1 (Box 27 as drawn).  It raises 50 on a second E and 113 on an
    exponent of 2**18 or more (dnum.py), where the deck goes on.
  4 the host raises 56 "NO FLOATING CONSTANT $INF" on $INF and 112
    "DIVISION BY ZERO IN A DD" on a zero divisor (p.178's 112 is MQDDPP's
    "0 BASE IN DD"); the deck gives MQINF, and 78 with the dividend.
  3 the host takes every item-4 row in Pass 1 with no message (its range
    check, 113, is Pass 2's: dnum.py _floating_word), and raises 113 on
    0E-16777216 (its exponent 2**18 or more).  The flagged rows' entries
    are therefore checked against the guide only.

MEASURED 2026-12-04: 42 records (41 statements and END), 2,630,508
model steps.  EXACT: 8E307, 1E-307 and 1.5/0*2; HOST: 8E307 and 1E-307
(pinned).

MEASURED INJECTIONS, 2026-12-04, each into a copy of the deck (the deck
itself untouched, SHA-256 before and after; STRAP2_7030_DECK points the
test at the copy, STRAP2_7030_TAG its module); control: all checks pass.
  1 MQDNUM Box 5 after a datum: only a    FAIL the run (halt 17 on 5X3(8))
    point (else halt 17, as before)
  2 Box 27: a point halts 17 (as before)  FAIL the run
  3 Box 27: the g.p./radix bit not tested FAIL units (5X3(8): 67, not 65)
  4 Box 24: no Box 36 (every '(' after a  FAIL the run (the radix read as a
    datum a g.p., as before)              g.p.'s value)
  5 Box 37: no message 65                 FAIL units
5 of 5 caught (measured with the 9 statements of items 2 and 5).
Item 3, 2026-12-04, with the 19 statements (20 records, 1,308,912 model
steps):
  6 a second E halts 17 (as before)       FAIL the run
  7 a second E: no message 50             FAIL units
  8 a second E as Box 28 draws it (P.R.   FAIL units, EXACT (5E2E3 is 2E3)
    saved again)
  9 the specified exponent tested in 24   FAIL units (0E16777216: no 113,
    bits (bits 36-59)                     DNADJ skipped)
 10 2**24 or more halts 17 (as before)    FAIL the run
5 of 5 caught.
Item 4, 2026-12-04, with the 34 statements (35 records, 2,291,313 model
steps; EXACT and HOST pin 8E307's -13/-8 and 1E-307's large truncation,
DNADJ's 1/10**307 by MQ3):
 11 MQDST: no message 45                  FAIL units
 12 MQDST: an XFP result stored as zero   FAIL units
 13 MQFLG never taken (a flagged zero     FAIL units (1E400 stored as zero,
    fraction read as zero)                no 45: the first measured state)
 14 MQ3: a flagged A divided by MQLL4     FAIL nothing: MQ3's own branch for
                                          a flagged A was then removed
                                          (MQFLG makes A MQINF or MQEPS, and
                                          the divide gives the same word)
 15 X over 1023 halts 17 (as before)      FAIL the run
 16 X over 1023: no message 113           FAIL units
 17 Box 16: XPO and XPU not turned off    FAIL nothing with item 4's rows
                                          (MQDST's BBZ turns them off on
                                          every flagged result); see item 5
5 of 7 caught; 14's code removed, 17 re-measured with item 5's $INF row.
Item 5, 2026-12-04, with the 41 statements (42 records, 2,630,508 model
steps; EXACT pins 1.5/0*2's -1, DNUM's 15/10):
 17 Box 16: XPO and XPU not turned off    FAIL units ($INF gets 45)
 18 $INF halts 17 (as before)             FAIL nothing: the old halt tests
                                          for a zero word, and the word is
                                          MQINF now; 19 is the real check
 19 $INF's word zero (MQCTAB)             FAIL units
 20 a zero divisor: no message 78         FAIL units
 21 a zero divisor: the divide taken      FAIL units, EXACT
    (MQLB2 bit 1 not tested)
 22 a zero divisor halts 17 (as before)   FAIL the run
5 of 6 caught (18 inert by construction).
"""
import os
import re
import sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
sys.path.insert(0, HERE)
import check_strap2_7030_main7 as M7                 # noqa: E402
import check_strap2_7030_main9 as M9                 # noqa: E402
from strap2 import optab7030 as O                   # noqa: E402
from strap2 import unit as U                        # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from check_strap2_7030 import card                  # noqa: E402
from check_strap2_7030_main2 import Guide, unit_field, exp12  # noqa: E402
from check_strap2_7030_mqddpa import dbl            # noqa: E402
from check_strap2_7030_main4 import cards_of, HEAD, UNITW  # noqa: E402
import printed_ops                                  # noqa: E402

TAG = os.environ.get("STRAP2_7030_TAG", "")
M7.MODULE = "StretchStrap2x7030Main11Tb" + TAG
REC = HEAD + UNITW + 1
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


# (statement, host): "dd" the host takes it in the one host run; ("raise", n)
# the host raises n alone.
BLOCKS = [
    ("DD(N),5X3(.6)1", "dd"),                       # Box 27's point (CK.21 path)
    ("DD(N),5X3(8)", ("raise", 65)),                # Box 27 with the bit: 65
    ("DD(N),17(8)", ("raise", 65)),                 # Box 24 a radix: Box 37's 65
    ("DD(N),17(8),2", ("raise", 65)),               # and on to the next field
    ("DD(N),17(F3)", ("raise", 65)),                # an Fn: 65
    ("DD(N),5(8,.10)17", "dd"),                     # (r,.n) after a datum (C28 p.30 c)
    ("DD(N),347.89E12(.63,2)1011", "dd"),           # C28-6129 p.30 a, the second case
    ("DD(N),4S2.6)1", ("raise", 67)),               # a bare point after S, as drawn
    ("DD(N),3(.6,8)17", "dd"),
    ("DD(N),5E2E3", ("raise", 50)),                 # a second E: 50, 5E23
    ("DD(N),1.5E1E2", ("raise", 50)),               # 1.5E12
    ("DD(N),2E-1E1", ("raise", 50)),                # 2E-11
    ("DD(N),7E3E", ("raise", 50)),                  # 7E3
    ("DD(N),0E16777216", ("raise", 113)),           # 2**24: MQDDPP's 113
    ("DD(N),0E281474976710656", ("raise", 113)),    # 2**48
    ("DD(N),0E99999999999999999999", ("raise", 113)),
    ("DD(N),0E262144", ("raise", 113)),             # 2**18
    ("DD(N),0E262143", "dd"),                       # 2**18 - 1: no message
    ("DD(N),0.0E262144", "dd"),                     # less the running one: in range
    ("DD(N),$INF", ("raise", 56)),                  # item 5: MQINF, no 45 (XPO left on above)
    ("DD(N),1E400", ("p1", None)),                  # XPO: 45, MQINF
    ("DD(N),-1E400", ("p1", None)),                 # 45, MQINF negative
    ("DD(N),1E-400", ("p1", None)),                 # 45, zero (XFN)
    ("DD(N),8E307", "dd"),                          # in range
    ("DD(N),9E307", ("p1", None)),                  # 2**1023.002: 45
    ("DD(N),1E-307", "dd"),                         # in range
    ("DD(N),1E-308", ("p1", None)),                 # FINDING: 45, zero
    ("DD(N),1E200*1E200", ("p1", None)),            # MQ2's XPO: 45
    ("DD(N),1E-200*1E-200", ("p1", None)),          # MQ2's XPU: 45, zero
    ("DD(N),1E2000", ("p1", None)),                 # squared XFP's (MQ2): 45
    ("DD(N),0E-16777216", ("raise", 113)),          # MQ3 of the overflowed power
    ("DD(N),5X1023", "dd"),
    ("DD(N),5X1024", ("p1", None)),                 # X: 113 and 1023
    ("DD(N),5X-1024", ("p1", None)),
    ("DD(N),5X16777216", ("p1", None)),
    ("DD(N),-$INF", ("raise", 56)),                 # item 5: MQINF negative
    ("DD(N),2*$INF", ("raise", 56)),                # a propagated flag: no 45
    ("DD(N),5/0", ("raise", 112)),                  # 78 and 5
    ("DD(N),5/0+1", ("raise", 112)),                # 78 and 6
    ("DD(N),0/0", ("raise", 112)),                  # 78 and 0
    ("DD(N),1.5/0*2", ("raise", 112)),              # 78 and 3
]
# The g.p. written alone, for the guide's chain (the host's GETFLD).
CHAIN_SRC = {"(.6)1": "DD(N),(.6)1", "(8,.10)17": "DD(N),(8,.10)17",
             "(.63,2)1011": "DD(N),(.63,2)1011", ".6)1": "DD(N),(.6)1",
             "(.6,8)17": "DD(N),(.6,8)17"}

# PINNED: the deck's fraction less the exact value's truncation (EXACT) and
# less the host's (HOST), in units of the 96th bit, by (statement, field).
EXACT = {("DD(N),8E307", 0): -13, ("DD(N),1E-307", 0): -118384965695188,
         ("DD(N),1.5/0*2", 0): -1}
HOST = {("DD(N),8E307", 0): -8, ("DD(N),1E-307", 0): -118384965695192}

_chains = {}


def chain_of(gp):
    """The g.p.'s coded expression as the host's GETFLD writes it, in the
    deck's layout: d, n, the chain (main7's host_entries)."""
    if gp not in _chains:
        p1 = Pass1(cards_of([""], [CHAIN_SRC[gp]]) + [card(" ", "", "END")])
        p1.run()
        _chains[gp] = M7.host_entries(p1, list(p1.units.intin())[0])[1][0]
    return _chains[gp]


class Chart11(M9.Chart):
    """main9's chart walk, with Box 5 after a datum taking any '(' (CHOSEN,
    the deck's): the bit on, the '(' read, Box 32."""

    infp = False

    def step(self):
        if self.ch() == "(" and self.datum:
            self.i += 1
            self.gb = True
            return self.box32()
        if re.match(r"\$INF(?![A-Z0-9])", self.t[self.i:]):    # item 5: MQINF
            self.i += 4
            self.datum = True
            self.zero = INFV
            self.b = True
            self.infp = True
            return None
        return super().step()

    def c2(self):
        """A zero divisor (item 5, CHOSEN): message 78 and the dividend."""
        if self.lv["sw2"] == 2:
            self.c3()
            if self.lv["l3"] == 0:
                self.msgs.add(78)
                self.lv["sw2"] = 3
                return
        super().c2()

    def dnum(self):
        """main9's DNUM, with a second E (message 50, CHOSEN: passed over,
        its digits joining the specified exponent's) and MQDDPP's range on
        the exponent, specified less running (113 and the bound 2**18 - 1,
        its sign kept)."""
        radix = self.drad
        digs = M9.DIG[:radix] if radix > 10 else "0123456789"
        m = re.match(rf"([{digs}.]*)", self.t[self.i:])
        mant = m.group(1)
        self.i += m.end()
        e = None
        if radix <= 10:
            m2 = re.match(r"E([+-]?)(\d*)", self.t[self.i:])
            if m2:
                sign, d = m2.group(1), m2.group(2)
                self.i += m2.end()
                self.drad = 10
                while self.ch() == "E":
                    self.msgs.add(50)
                    self.i += 1
                    m3 = re.match(r"\d*", self.t[self.i:])
                    d += m3.group(0)
                    self.i += m3.end()
                e = int(sign + (d or "0"))
        head, _, tail = mant.partition(".")
        n = 0
        for c in head + tail:
            n = n * radix + M9.DIG.index(c)
        point = "." in mant
        if e is None:
            v = F(n, radix ** len(tail))
        else:
            x = e - len(tail)
            if abs(x) >= 1 << 18:
                self.msgs.add(113)
                x = (1 if x > 0 else -1) * ((1 << 18) - 1)
            v = n * F(10) ** x
        if (point and tail) or (e is not None and (point or e < 0)):
            self.b = True
        return v


def field11(text, fn, radix):
    """(fn, value, S, X, b, chain, messages): MQDD Box 7's own (r) or (Fn),
    MQDNUM (Chart11), Box 24, Boxes 25-28, 33, 36-37, 29-31."""
    i = 0
    m = re.match(r"\((F?)(\d+)\)", text)
    if m:
        if m.group(1):
            fn, radix = int(m.group(2)), 10
        else:
            fn, radix = None, int(m.group(2))
        i = m.end()
    ch = Chart11(text[i:], radix)
    v = ch.run()
    i += ch.i
    msgs = set(ch.msgs)
    s = x = None
    paren = None
    if ch.gb:                                       # Box 24: '(' read
        paren = "("
    else:
        while i < len(text) and text[i] in "SX":    # Boxes 25-26
            m = re.match(r"[SX]([+-]?\d*)", text[i:])
            if text[i] == "S":
                s = (s or 0) | int(m.group(1) or "0", 8)
            else:
                x = int(m.group(1))
                if abs(x) > 1023:                   # 113 and the bound
                    msgs.add(113)
                    x = 1023 if x > 0 else -1023
            i += m.end()
        if text[i:i + 1] == "(":                    # Box 28 (or 27 with the bit)
            paren, i = "(", i + 1
        elif text[i:i + 1] == ".":                  # Box 27, as drawn
            paren = "."
    chain = "0"
    if paren:
        j = text.index(")", i)
        inside = text[i:j]
        if re.fullmatch(r"\.\d+(,\d+)?|\d+,\.\d+", inside):      # Box 36 YES
            gp = ("(" if paren == "(" else "") + text[i:]
            chain = chain_of(gp)
            i = len(text)                            # GETFLD takes the rest
        elif re.fullmatch(r"F?\d+", inside):        # Box 37
            msgs.add(65)
            i = j + 1
        else:
            raise ValueError(f"MQDEMA's unwritten form {inside!r}")
    if i < len(text):
        msgs.add(67)
    v = ranged(text, v, msgs, ch.infp)
    return fn, v, s or 0, x, ch.b, chain, msgs


class Inf:
    """MQINF's value, the sign kept."""

    def __init__(self, neg):
        self.neg = neg

    def __eq__(self, o):
        return isinstance(o, Inf) and o.neg == self.neg

    def __repr__(self):
        return "-INF" if self.neg else "INF"


# FINDING: in range, but DNADJ raises 10 to 308 (binary exponent 1024, XFP)
# before MQ3 inverts it (chart CI Boxes 12-13): an XFN result, 45.
RANGE_FINDING = {"1E-308": F(0)}


# $INF in the guide's arithmetic: a value past the range, whose flag is
# propagated (no 45).
INFV = F(2) ** 1100


def ranged(text, v, msgs, infp=False):
    """The exponent range (item 4): a value whose binary exponent passes
    +1023 is MQINF with 45, one under -1023 zero with 45 (RefMan printed
    pp.78-79: the 7030's exponent is ten bits and a sign)."""
    if text in RANGE_FINDING:
        msgs.add(45)
        return RANGE_FINDING[text]
    if not v:
        return v
    e = dbl(v).exp
    if e >= 1024:
        if not infp:
            msgs.add(45)
        return Inf(v < 0)
    if e <= -1024:
        msgs.add(45)
        return F(0)
    return v


def entry11(fn, v, s, x, b, chain, more, ulp=0):
    if isinstance(v, Inf):
        out = "1" + bits_of(fn, 11) if fn is not None else "0"
        out += "100000000000" + "1" + "0" * 95
        out += bits_of(s | (8 if v.neg else 0), 8) + ("1" if b else "0")
        out += "1" + exp12(x) if x is not None else "0"
        return out + chain + ("1" if more else "0")
    return M9.entry9(fn, v, s, x, b, more, ulp)[:-2] + chain + ("1" if more else "0")


def main():
    tb = O.Tables(printed_ops.optab_names()).layout()
    guide = Guide(tb)
    cards = [c for s, _k in BLOCKS for c in cards_of([""], [s])] + [card(" ", "", "END")]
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

    # -- the host ----------------------------------------------------------------
    hblocks = [s for s, k in BLOCKS if k == "dd"]
    p1 = Pass1([c for s in hblocks for c in cards_of([""], [s])] + [card(" ", "", "END")])
    p1.run()
    hunits = list(p1.units.intin())
    hmap = {}
    for i, (s, k) in enumerate(BLOCKS):
        if k == "dd":
            hmap[i] = len(hmap)
    check("the host: a unit a DD it takes, no messages but 42's",
          (len(hunits), sorted(m for m, *_ in p1.msg.items if m != 42)), (len(hmap) + 1, []))
    raised = []
    for s, k in BLOCKS:
        if k == "dd":
            continue
        try:
            Pass1(cards_of([""], [s]) + [card(" ", "", "END")]).run()
            raised.append((s, None))
        except Exception as e:                      # noqa: BLE001
            raised.append((s, getattr(e, "number", type(e).__name__)))
    check("PINNED 2, 3, 4: the host raises where the deck gives the message and goes on; "
          "it takes in Pass 1 what the deck flags 45 or 113 (its 113 is Pass 2's)",
          raised, [(s, k[1]) for s, k in BLOCKS if k != "dd"])

    # -- the units ---------------------------------------------------------------
    bad_g, bad_h, bad_t, statuses = [], [], [], {}
    got_x, got_hx = {}, {}
    hostf = ["ZIFP2", "ZIFBO", "ZIFDD", "ZIFALL", "ZIFDSF", "ZIDDS", "ZINFLD"]
    unit0 = ua * 64
    for i, (s, kind) in enumerate(BLOCKS):
        r_ = recs[i]
        st_, mmsg, mmsg2 = r_[0] >> 40, r_[3], r_[REC - 1]
        msgs = {k for k in range(64) if mmsg >> (63 - k) & 1} | \
            {64 + k for k in range(64) if mmsg2 >> (63 - k) & 1}
        statuses[st_] = statuses.get(st_, 0) + 1
        unit = r_[HEAD:HEAD + 8]
        m = re.match(r"(DDI?)((?:\([^)]*\))*),(.*)", s)
        op, groups = m.group(1), re.findall(r"\(([^)]*)\)", m.group(2))
        g_st, g_msgs, g_loc, g_unit, g_coded = guide.box26(op, groups)
        g_unit, msgs_w = list(g_unit), set(g_msgs)
        start = unit0 + 512 + len(g_coded)
        flds = M7.split_fields(m.group(3))
        got_all = "".join(bits_of(w, 64) for w in r_[HEAD + 8:HEAD + UNITW])[len(g_coded):]
        hu = hunits[hmap[i]] if i in hmap else None
        hbits = M7.host_entries(p1, hu)[0] if hu is not None else None
        want_bits, pos = "", 0
        for k, f in enumerate(flds):
            more = k < len(flds) - 1
            fn, v, sb, x, b, chain, fm = field11(f, None, 10)
            msgs_w |= fm
            off = pos + (12 if fn is not None else 1) + 12
            exact_bits = entry11(fn, v, sb, x, b, chain, more)
            gb = got_all[pos:pos + len(exact_bits)]
            if v and not isinstance(v, Inf):
                u = M9.frac_diff(gb, exact_bits, off - pos, v)
                if u:
                    got_x[(s, k)] = u
            want_bits += entry11(fn, v, sb, x, b, chain, more, EXACT.get((s, k), 0))
            if hbits is not None:
                hb_ = hbits[pos:pos + len(exact_bits)]
                if v and not isinstance(v, Inf):
                    hu_ = M9.frac_diff(gb, hb_, off - pos, v)
                    if hu_:
                        got_hx[(s, k)] = hu_
                o2 = off - pos
                hb2 = hb_[:o2 - 12] + gb[o2 - 12:o2 + 96] + hb_[o2 + 96:]
                if hb2 != gb:
                    bad_t.append((s, k, gb, hb_))
            pos += len(exact_bits)
        got_bits = got_all[:len(want_bits)]
        g_unit[1] |= (1 << 5) | (1 << 4) | (1 << 3)
        g_unit[3] &= ~(1 << 38)
        g_unit[3] = (g_unit[3] & ~(((1 << 18) - 1) << 14)) | (len(flds) << 14)
        g_unit[6] = (g_unit[6] & ~(((1 << 25) - 1) << 7)) | (start << 7) | (1 << 38)
        got = (st_, sorted(msgs), r_[2] >> 40, [hex(w) for w in unit], got_bits,
               r_[4] >> 40, r_[6] >> 40)
        want = (0, sorted(msgs_w), g_loc << 6, [hex(w) for w in g_unit], want_bits,
                start + len(want_bits), 0)
        if got != want:
            bad_g.append((s, got, want))
        if hu is None:
            continue
        for f in hostf:
            dv, hv = unit_field(unit, getattr(U, f)), p1.units.get(hu, getattr(U, f))
            if dv != hv:
                bad_h.append((s, f, dv, hv))
        if p1.units.get(hu, U.DD_NUMERIC) != unit_field(unit, U.DD_NUMERIC):
            bad_h.append((s, "ZIOTPT.25"))
    check(f"units: the {len(BLOCKS)} statements against the guide: status, messages "
          "(65, 67), $5, the eight words, the Fig. 26 entries bit for bit (d, n and "
          "the g.p.'s chain; the fraction through EXACT), Ibuffw, MFIELD",
          bad_g[:3], [])
    check("the deck's fractions less the exact values' truncation (EXACT)", got_x, EXACT)
    check("units: ZIFP2, ZIFBO, ZIFDD, ZIFALL, ZIFDSF, ZIDDS, ZINFLD, ZIOTPT.25 equal "
          "the host's", bad_h[:4], [])
    check("units: the host's Fig. 26 entries, translated, equal the deck's bit for bit "
          "but the fraction", bad_t[:3], [])
    check("the deck's fractions less the host's (HOST)", got_hx, HOST)
    check("statuses", statuses, {0: len(BLOCKS)})
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
