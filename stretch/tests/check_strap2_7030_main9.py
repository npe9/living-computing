#!/usr/bin/env python3
"""check_strap2_7030_main9.py -- the 7030 STRAP II's MAIN, step 4d-ii item 1:
MQDNUM's levels, operators and system symbols in a numeric DD
(decks/strap2_7030.strap; MQDNUM charts CF-CH pp.104-106, text p.107;
MQDDPA pp.111-113; the messages pp.176-178; C28-6129 printed pp.27-28, PDF
31-32; read in the ink 2026-12-03), run on the Bluespec model, its units
compared with the guide worked here and with the host STRAP II's.

WHAT RUNS.  check_strap2_7030_main7.py's run (main6's driver and record),
under its own module name.

THE ORACLES.
  guide   main7's unit checks (status, messages, $5, the eight words,
          Ibuffw, MFIELD) and each field's Fig. 26 entry worked here from
          the text: the field evaluated exactly (Fraction) by p.107's orders
          and C28-6129 p.28 ("Multiplications are performed first,
          proceeding from left to right, and then the additions and
          subtractions"): ** and */ (chart CF Boxes 24-29: the power with
          the exponent negated) bind closest, then * and /, then + and -,
          each order left to right, parentheses a level; a sign before an
          operand is its sign (CHOSEN, the deck's MQDNUM header); each datum
          as main8's; $PI, $E, $M (log10 e), $N (loge 2) worked to 400 bits
          here.  Truncated to 96 bits; the deck's fraction less that
          truncation is PINNED per field (EXACT): each MQ1, MQ2, MQLL4 and
          MQDDPP step truncates (check_strap2_7030_mqddpa.py measures them
          alone).  b (CHOSEN, the host's): an operand's, a constant, a
          quotient not whole, a negative exponent.  The error cases' value
          and messages are written in BLOCKS from the chart: Box 38 (66;
          56 for a symbol Box 13 does not find) and Box 41's zero; Box 40
          (66) and Box 42's result; MQDDPP's 112.
  table   MQCTAB's words in the deck equal the 400-bit values' 96-bit
          truncations, as the high word and SLO(U)'s low word.
  host    main7's host fields, and its Fig. 26 entries translated (main7's
          PINNED 1) bit for bit but the fraction, whose difference from the
          deck's is PINNED per field (HOST): dnum.py's mul, div and power
          are exact products and quotients truncated (OPEN for the host, as
          check_strap2_7030_mqddpa.py's PINNED 1).
  PINNED as well (OPEN for the host):
  2 the host raises (fatal, the statement lost) where the deck gives the
    chart's message and goes on: 2*/3 (66: the host has no */, chart CF
    Boxes 27-29 have it), $FOO (56), 5+ (66), 1*(2+3 (66), 2) (67: the
    deck gives Box 40's 66, Box 42's 2, then MQDD Box 31's 67), 0**2
    (112).
  3 the host's reading differs from the chart's (its value pinned, HOSTV;
    the fraction and b not compared):
    - a sign before an operand.  Chart CF Box 15 takes every sign as a
      first order operator (Box 6 cannot: "5-3" would be DNUM's -3), so
      "-2**2" is -4 (FORTRAN's, C28-6129 p.27), and after * / or ** a
      sign combines the 0th level the last datum left: "3**-2" is 3**3 - 2
      = 25, "2*-3" is 2*2 - 3 = 1.  The host reads the operand's sign: 4,
      1/9, -6.  No printed example has a sign after an operator; the
      chart's negative power is */.
    - "(8)7E1+17": DNUM Box 28 sets Drad to 10 for the rest of the field
      (C28-6129 p.27: "The presence of E automatically implies that the
      entry is written in the decimal radix"), so 17 is decimal, 87; the
      host keeps octal, 85.
  CHOSEN in the deck and the guide: Box 2 zeros the 0th level, as Box 1
  does, so "2*(-3)" is -6 (as drawn it is -2: injection 12).

NOT IN THE RUN (each halts 17, which ends a run): a ninth level; ($INF, a
'(' after a datum and a divisor of zero are main11's, step 4d-ii items 2-5);
"2*(.5+1)" (Box 5 takes "(." for a g.p.: CG.21, Box 33, Box 38's 66 and
zero; then MQDD Box 27 halts 17 on the point).  A field starting with '('
is MQDD Box 7's radix, Fn or g.p. (MQDEMB), never a level.

MEASURED 2026-12-03: 40 records (39 statements, 40 fields, and END),
2,179,981 model steps.  35 of the 40 fields are the exact value's 96-bit
truncation, 1/3, 4+3*7/5*6, 27.9/31.4/12/14E5, the constants, 2**3**2,
2*/3 and 1/3+1/7*0.1**(1+1) among them.  EXACT: 4-7*5/21S4 and
2*(3+4*(5-1/3)) +1 ulp (5/3 truncated, subtracted); .12+1/144 and
4*$PI*1E-7 -1; 1.5*2E1 -2 (1.5 is 1.4999..., main8).  HOST (the host's
exact products and quotients): 5 fields, -1 to +2 ulp.

MEASURED INJECTIONS, 2026-12-03, each into a copy of the deck (the deck
itself untouched, SHA-256 before and after; STRAP2_7030_DECK points the
test at the copy, STRAP2_7030_TAG its module); control: all checks pass.
"guide" is the units check, "exact", "host" the pinned fraction checks,
"hostbits" the host's other bits; the statement named is the first the
guide check lists.
  1 Box 44: the first order's minus      FAIL guide, exact, hostbits, host
    ignored                              (4-7*5/21S4)
  2 Box 46: MQ1's low word not saved     FAIL guide, exact, host (1/3)
  3 Box 50: MQ2's low word not saved     FAIL guide, exact, host
                                         (4+3*7/5*6)
  4 Box 51: MQLL4 the third over the     FAIL guide, exact, hostbits, host
    second                               (1/3)
  5 Box 52: the second order's switch    FAIL guide, exact, host
    not reset                            (1/7-3/11+1.4321E-2)
  6 Box 56: MQDDPP's low word not saved  FAIL guide, exact, host
                                         (1/3+1/7*0.1**(1+1))
  7 Box 57: */ as ** (not negated)       FAIL guide, exact (2*/3)
  8 Box 58: the third order's switch     FAIL guide, exact (3**-2)
    not reset
  9 Box 2: the second order's low word   FAIL guide, exact, host
    not pushed                           (1/3+1/7*0.1**(1+1))
 10 Box 2: the third order's low word    FAIL guide, exact, host
    not pushed                           (1/3+1/7*0.1**(1+1))
 11 Box 37: the level's low word not     FAIL guide, exact, host
    to the 0th                           (2*(3+4*(5-1/3)))
 12 Box 2 (CHOSEN): the 0th level not    FAIL guide, exact, host (2*(-3))
    zeroed, the chart as drawn
 13 Box 13/38: no message 56             FAIL guide ($FOO)
 14 Box 39: a level still open taken as  FAIL guide (1*(2+3)
    a proper ending
 15 Box 40: no message 66                FAIL guide (2))
 16 MQNWH: b never set for a quotient    FAIL guide, hostbits (1/3)
 17 MQNSY: the constant's low word not   FAIL guide, exact, host
    taken                                (4*$PI*1E-7)
 18 Box 33: a hex character not taken    FAIL guide, exact, host
                                         ((16)A*B)
 19 Box 47: MQDNC2 without MQDNC3 first  FAIL the run (ERRC 17<<40 at
                                         119,715 steps: 1/3's divisor, the
                                         third order, is zero, MQLL4's halt)
 20 Box 55: b for a negative exponent    FAIL guide (2*/3)
    not set
20 of 20 caught.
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
from strap2 import a8                               # noqa: E402
from strap2 import dnum as D                        # noqa: E402
from strap2.bits import field as bits_of            # noqa: E402
from strap2.getfld import FieldError                # noqa: E402
from strap2.dnum import DnumError                   # noqa: E402
from strap2.pass1 import Pass1                      # noqa: E402
from check_strap2_7030 import card                  # noqa: E402
from check_strap2_7030_main2 import Guide, unit_field, exp12  # noqa: E402
from check_strap2_7030_main4 import cards_of, HEAD, UNITW  # noqa: E402
from check_strap2_7030_mqddpa import dbl, words      # noqa: E402
import printed_ops                                  # noqa: E402

M7.MODULE = "StretchStrap2x7030Main9Tb" + os.environ.get("STRAP2_7030_TAG", "")
REC = HEAD + UNITW + 1
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


# ---- the constants, to 400 bits ---------------------------------------------
_S = 1 << 400


def _atan_inv(x):
    s, t, k, sg = 0, _S // x, 1, 1
    while t:
        s += sg * (t // k)
        t //= x * x
        k += 2
        sg = -sg
    return s


def _atanh_inv(x):
    s, t, k = 0, _S // x, 1
    while t:
        s += t // k
        t //= x * x
        k += 2
    return s


def _e():
    s, t, k = _S, _S, 1
    while t:
        t //= k
        s += t
        k += 1
    return F(s, _S)


_LN2 = F(2 * _atanh_inv(3), _S)
CONST = {"PI": F(16 * _atan_inv(5) - 4 * _atan_inv(239), _S), "E": _e(),
         "M": 1 / (3 * _LN2 + F(2 * _atanh_inv(9), _S)), "N": _LN2}

# (statement, the host's raise or None)
BLOCKS = [
    ("DD(N),1/3", None),                        # C28-6129 p.28 e
    ("DD(N),472*351", None),
    ("DD(N),4-7*5/21S4", None),
    ("DD(N),27.9/31.4/12/14E5", None),          # p.28 f
    ("DD(N),4+3*7/5*6", None),
    ("DD(N),1/7-3/11+1.4321E-2", None),         # p.28 g
    ("DD(N),.12+1/144", None),
    ("DD(N),4*$PI*1E-7", None),                 # p.28's example
    ("DD(N),$E", None),
    ("DD(N),$M", None),
    ("DD(N),$N", None),
    ("DD(N),-$PI", None),
    ("DD(N),-17", None),                        # Box 15 at the start: 0 - 17
    ("DD(N),2**10", None),
    ("DD(N),2**3**2", None),                    # left to right: 64
    ("DD(N),2*/3", 66),                         # Boxes 27-29, 57 (PINNED 2)
    ("DD(N),3**-2", None),                      # PINNED 3: Box 15 as drawn
    ("DD(N),2*-3", None),                       # PINNED 3
    ("DD(N),-2**2", None),                      # PINNED 3
    ("DD(N),1*(2+3)*4", None),
    ("DD(N),2*(3-(4+5))", None),
    ("DD(N),-(2+3)", None),
    ("DD(N),2*(-3)", None),
    ("DD(N),1/3+1/7*0.1**(1+1)", None),         # three orders pending at a '('
    ("DD(N),2*(3+4*(5-1/3))", None),
    ("DD(N),6/3", None),                        # b 0
    ("DD(N),7/2", None),                        # b 1
    ("DD(N),10-10", None),
    ("DD(N),(8)17+1", None),
    ("DD(N),(8)7E1+17", None),                  # PINNED 3: Drad 10 after E
    ("DD(N),(16)A*B", None),                    # Box 33's hex operand
    ("DD(N),1.5*2E1", None),
    ("DD(N),5*$M", None),
    ("DD(N),1+1,2*3", None),
    ("DD(N),$FOO", 56),                         # Box 13 NO, 38, 41
    ("DD(N),5+", 66),                           # Box 32 NO, 33, 38, 41
    ("DD(N),1*(2+3", 66),                       # Box 39: a level open
    ("DD(N),2)", 67),                           # Box 40, 42; MQDD Box 31
    ("DD(N),0**2", 112),                        # MQDDPP Box 1
]

# PINNED: the deck's fraction less the exact value's truncation (EXACT) and
# less the host's (HOST), in units of the 96th bit, by (statement, field);
# all others 0.
EXACT = {("DD(N),4-7*5/21S4", 0): 1, ("DD(N),.12+1/144", 0): -1,
         ("DD(N),4*$PI*1E-7", 0): -1, ("DD(N),2*(3+4*(5-1/3))", 0): 1,
         ("DD(N),1.5*2E1", 0): -2}
HOST = {("DD(N),4-7*5/21S4", 0): 1, ("DD(N),27.9/31.4/12/14E5", 0): 2,
        ("DD(N),1/7-3/11+1.4321E-2", 0): 2, ("DD(N),4*$PI*1E-7", 0): -1,
        ("DD(N),2*(3+4*(5-1/3))", 0): 1}
# PINNED 3: the host's value, where its reading of the field is not the
# chart's (its fraction and b then not compared): a sign before an operand
# (the host: the operand's sign; chart CF Box 15: a first order operator,
# 3**-2 = 3**3 - 2), an E's radix (the host: the field's; DNUM Box 28: 10
# thereafter).
HOSTV = {("DD(N),3**-2", 0): dbl(F(1, 9)).exact(), ("DD(N),2*-3", 0): F(-6),
         ("DD(N),-2**2", 0): F(4), ("DD(N),(8)7E1+17", 0): F(85)}

DIG = "0123456789ABCDEF"


class NotWritten(Exception):
    pass


def _trunc(q):
    return int(q)                   # toward zero, as MQDDPP Box 3's +(U)


class Chart:
    """The guide: charts CF-CH (pp.104-106) and p.107 followed box by box over
    the field's characters, in exact arithmetic (Fraction); DNUM (charts
    CD-CE, p.110) for each datum, its radix Drad, which an E sets to 10 for
    the rest of the field (Box 28; C28-6129 p.27: "The presence of E
    automatically implies that the entry is written in the decimal
    radix").  Returns at the exit with (value, b, messages) and the index of
    the character in $3."""

    def __init__(self, text, radix):
        self.t, self.i, self.drad = text, 0, radix
        self.b, self.msgs, self.gb = False, set(), False

    def ch(self):
        return self.t[self.i] if self.i < len(self.t) else ";"

    def run(self):
        self.stack, self.datum, self.zero = [], False, F(0)
        self.lv = self.level()
        while True:
            r = self.step()
            if r is not None:
                return r

    def step(self):
        """From connector 11 (Box 3) to the next return to it (None) or the
        exit (the value)."""
        if True:
            c = self.ch()
            if c == "(":                                    # Boxes 3-5
                self.i += 1
                if self.ch() == ".":
                    if not self.datum:
                        return self.box32()
                    self.gb = True
                    return self.box32()
                if self.datum:
                    raise NotWritten("'(' after a datum, not a g.p.")
                self.stack.append(self.lv)                  # Box 2
                self.lv = self.level()
                self.zero = F(0)                            # CHOSEN, the deck's
                return None
            if c.isdigit() or c == ".":                     # Boxes 6-9
                self.datum = True
                self.zero = self.dnum()
                return None
            if c == "$":                                    # Boxes 10-14
                self.datum = True
                m = re.match(r"\$([A-Z0-9]*)", self.t[self.i:])
                self.i += m.end()
                if m.group(1) not in CONST:                 # CG.22: 38, 41
                    self.msgs.add(56)
                    return F(0)
                self.zero = CONST[m.group(1)]
                self.b = True
                return None
            if c in "+-":                                   # Boxes 15-18
                self.c1()
                self.lv["op1"] = c
                self.datum = False
                self.i += 1
                return None
            if c in "*/":                                   # Boxes 19-31
                self.datum = False
                self.i += 1
                if c == "/":
                    self.c2()
                    self.lv["sw2"] = 2
                    return None
                c2 = self.ch()
                if c2 in "*/":
                    self.i += 1
                    self.c3()
                    self.lv["sw3"] = 1 if c2 == "*" else 2
                    return None
                self.c2()
                self.lv["sw2"] = 1
                return None
            return self.box32()

    def box32(self):
        if not self.datum:                                  # Box 33
            if self.ch() in "ABCDEF":
                self.datum = True
                self.zero = self.dnum()
                return None
            self.msgs.add(66)                               # Box 38, 41
            return F(0)
        self.c1()                                           # Box 34
        if self.ch() == ")":                                # Boxes 35-37
            if not self.stack:
                self.msgs.add(66)                           # Box 40, 42
                return self.lv["l1"]
            self.zero = self.lv["l1"]
            self.lv = self.stack.pop()
            self.datum = True
            self.i += 1
            return None
        if not self.stack and (self.gb or self.ch() in ",;'SX"):   # Box 39
            return self.lv["l1"]
        self.msgs.add(66)
        return F(0)

    @staticmethod
    def level():
        return {"l1": F(0), "l2": F(0), "l3": F(0), "op1": "+", "sw2": 3, "sw3": 3}

    def c3(self):
        lv = self.lv
        if lv["sw3"] == 3:
            lv["l3"] = self.zero
            return
        e = self.zero if lv["sw3"] == 1 else -self.zero
        if e < 0:
            self.b = True
        if lv["l3"] == 0:
            self.msgs.add(112)
            lv["l3"] = F(0)
        else:
            lv["l3"] = lv["l3"] ** _trunc(e)
        lv["sw3"] = 3

    def c2(self):
        self.c3()
        lv = self.lv
        if lv["sw2"] == 1:
            lv["l2"] = lv["l2"] * lv["l3"]
        elif lv["sw2"] == 2:
            lv["l2"] = lv["l2"] / lv["l3"]
            if lv["l2"].denominator != 1:
                self.b = True
        else:
            lv["l2"] = lv["l3"]
        lv["sw2"] = 3

    def c1(self):
        self.c2()
        lv = self.lv
        lv["l1"] = lv["l1"] + lv["l2"] if lv["op1"] == "+" else lv["l1"] - lv["l2"]

    def dnum(self):
        """DNUM from Box 6 or 33: digits in Drad (A-F over 10), a point, E."""
        radix = self.drad
        digs = DIG[:radix] if radix > 10 else "0123456789"
        m = re.match(rf"([{digs}.]*)", self.t[self.i:])
        mant = m.group(1)
        self.i += m.end()
        e = None
        if radix <= 10:
            m2 = re.match(r"E([+-]?\d+)", self.t[self.i:])
            if m2:
                e = int(m2.group(1))
                self.i += m2.end()
                self.drad = 10
        head, _, tail = mant.partition(".")
        v = F(0)
        for c in head + tail:
            v = v * radix + DIG.index(c)
        v /= F(radix) ** len(tail)
        if e is not None:
            v *= F(10) ** e
        point = "." in mant
        if (point and tail) or (e is not None and (point or e < 0)):
            self.b = True
        return v


def field9(text):
    """(fn, value, S, X, b, messages) of a field without a g.p.: MQDD Box 7's
    radix, MQDNUM (Chart), then MQDD Boxes 25-26 (S, X) and 29-31 (67)."""
    radix, i = 10, 0
    m = re.match(r"\((\d+)\)", text)
    if m:
        radix, i = int(m.group(1)), m.end()
    ch = Chart(text[i:], radix)
    v = ch.run()
    i += ch.i
    msgs = set(ch.msgs)
    s = x = None
    while i < len(text) and text[i] in "SX":
        m = re.match(r"[SX]([+-]?\d*)", text[i:])
        if text[i] == "S":
            s = (s or 0) | int(m.group(1) or "0", 8)
        else:
            x = int(m.group(1))
        i += m.end()
    if i < len(text):
        msgs.add(67)
    return None, v, s or 0, x, ch.b, msgs


def entry9(fn, v, s, x, b, more, ulp=0):
    """The entry; the fraction the exact value's truncation, plus ulp units of
    its 96th bit in magnitude."""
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


ELEN = 1 + 12 + 96 + 8 + 1 + 1 + 1 + 1      # an entry with no Fn, X or g.p.


def val(bits, off):
    e = int(bits[off - 11:off - 1], 2) * (-1 if bits[off - 1] == "1" else 1)
    return F(int(bits[off:off + 96], 2)) * F(2) ** (e - 96)


def frac_diff(a, b, off, v):
    d = (val(a, off) - val(b, off)) * F(2) ** (96 - dbl(v).exp)
    return int(d) if d.denominator == 1 else d


def table_check():
    """MQCTAB's words against the constants' 96-bit truncations."""
    src = open(M7.DECK).read()
    i = src.index("\nMQCTAB  ")
    rows = re.findall(r"DD\(BU,64\), (?:\(16\)([0-9A-F]{16})|0)", src[i:i + 2000])[:16]
    got = [int(r, 16) if r else 0 for r in rows]
    want = []
    for n in ("PI", "E", "M", "N"):
        want.append(int("".join(format(a8.a8(c), "02X") for c in n.ljust(8)), 16))
        want += list(words(dbl(CONST[n])))
    # $INF: MQINF's high word, low word zero (step 4d-ii item 5, main11)
    want += [int("".join(format(a8.a8(c), "02X") for c in "INF".ljust(8)), 16),
             0x8008000000000000, 0, 0]
    check("MQCTAB: $PI, $E, $M, $N as their 96-bit truncations (400-bit values), $INF "
          "MQINF, then the end", [hex(w) for w in got], [hex(w) for w in want])
    check("MQCTAB: the host's dnum.system_constant (other series, 140 bits) gives the "
          "same four", [tuple(words(D.system_constant(n))) for n in ("PI", "E", "M", "N")],
          [tuple(words(dbl(CONST[n]))) for n in ("PI", "E", "M", "N")])


def main():
    table_check()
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
    check("PINNED 2: the host raises where the deck gives the chart's message and goes on",
          raised, [h for _s, h in BLOCKS if h is not None])

    bad_g, bad_h, bad_t, statuses = [], [], [], {}
    got_x, got_hx, got_hv = {}, {}, {}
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
        flds = M7.split_fields(m.group(3))
        got_all = "".join(bits_of(w, 64) for w in r_[HEAD + 8:HEAD + UNITW])[len(g_coded):]
        hu = hunits[hmap[i]] if i in hmap else None
        hbits = M7.host_entries(p1, hu)[0] if hu is not None else None
        want_bits, pos, hpos = "", 0, 0
        for k, f in enumerate(flds):
            more = k < len(flds) - 1
            fn, v, sb, x, b, fm = field9(f)
            msgs_w |= fm
            off = pos + 1 + 12
            exact_bits = entry9(fn, v, sb, x, b, more)
            gb = got_all[pos:pos + len(exact_bits)]
            if v:
                u = frac_diff(gb, exact_bits, off - pos, v)
                if u:
                    got_x[(s, k)] = u
            want_bits += entry9(fn, v, sb, x, b, more, EXACT.get((s, k), 0))
            if hbits is not None and (s, k) in HOSTV:
                hb_ = hbits[pos:pos + len(exact_bits)]
                hv = val(hb_, off - pos)
                got_hv[(s, k)] = -hv if hb_[off - pos + 96 + 4] == "1" else hv
            elif hbits is not None:
                hb_ = hbits[pos:pos + len(exact_bits)]
                if v:
                    hu_ = frac_diff(gb, hb_, off - pos, v)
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
    check(f"units: the {len(BLOCKS)} numeric DDs against the guide: status 0, messages, "
          "$5, the eight words, the Fig. 26 entries bit for bit (the fraction through "
          "EXACT), Ibuffw, MFIELD", bad_g[:3], [])
    check("the deck's fractions less the exact values' truncation (EXACT)", got_x, EXACT)
    check("units: ZIFP2, ZIFBO, ZIFDD, ZIFALL, ZIFDSF, ZIDDS, ZINFLD, ZIOTPT.25 equal "
          "the host's", bad_h[:4], [])
    check("units: the host's Fig. 26 entries, translated, equal the deck's bit for bit "
          "but the fraction", bad_t[:3], [])
    check("the deck's fractions less the host's (HOST)", got_hx, HOST)
    check("PINNED 3: the host's values where its reading is not the chart's", got_hv,
          HOSTV)
    check("statuses: every DD 0", statuses, {0: len(BLOCKS)})
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
