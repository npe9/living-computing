#!/usr/bin/env python3
"""check_strap2_7030_mqddpa.py -- the 7030 STRAP II's MQDDPA subroutines
(decks/strap2_7030.strap: MQ1, MQ2, MQLL4, MQ3, MQDDPP; C22-6729 p.112's
linkage, chart CI p.111, text pp.112-113, messages p.178; the Reference
Manual printed p.101 Figure 31, PDF 104, the double precision divide; read
in the ink 2026-12-03), called directly on the Bluespec model, step 4d-ii
item 3.

WHAT RUNS.  A driver generated here (NOT part of the reconstruction) makes
each call with p.112's calling sequence: A's address in $7's value field
and B's in $8's (MQ3: A in $8), SIC,<link>; B,<routine>; then stores the
accumulator (ST(U), SLO(U)) and MMSG2 (messages 64-127) after it.  The
operands are double precision words, the high word then the low word as
SLO(U) stores it (exponent 48 lower, unnormalized).

THE ORACLES.
  exact   each operand is a 96-bit truncation of a rational; the operation
          is worked exactly (Fraction) on those operands and truncated to 96
          bits.  The deck's result is compared in units of the 96th bit
          (ulp) of that truncation; each case's difference is PINNED below
          (EXACT), every one bounded by 2 ulp a step, a step an MQ2 or MQLL4
          call (a bound fitted to the measurements, OBSERVED, not printed;
          Figure 31 says only "may be accurate to 95 bits only").
  host    strap2/dnum.py's add, mul, div, power on the same operands; the
          deck's result less the host's, in ulp, PINNED per case (HOST).
  messages 112 "0 BASE IN DD" and 113 "EXP. NOT IN RANGE" (p.178, MQDDPP's),
          and p.113's results: a floating zero, and the bound 2**18 - 1 with
          B's sign used.
  PINNED, where the deck and the host differ (OPEN for the host):
  1 low-order bits: the host's mul is the exact product truncated, where MQ2
    (p.112; RefMan p.101) leaves a2*b2 out and truncates its partial
    products; the host's div is the exact quotient truncated (CHOSEN in
    dnum.py) where MQLL4 is Figure 31's q1 + (r - q1 b2)/b1; the host's
    power multiplies the same entries in the same order, so it differs only
    through mul and div.  The print supports the deck's.
  2 p.113 gives message 112 and a zero for a zero base, message 113 and the
    bound for an exponent out of range; the host raises DnumError (fatal).

WHAT THE PINS SAY (measured 2026-12-03, 50 calls, 167,518 model steps):
  - MQ2 on two full 96-bit operands is 1 ulp below the exact product's
    truncation (in magnitude: 1/3*1/3, 1/3*1/7, 10**30*10**22,
    10**-16*-10**-16).  An EXPERIMENT, MQ2 with a2*b2 computed and added
    first (in a deck copy, not kept), leaves those four unchanged, so the
    difference is not the dropped term; by elimination it is the partial
    products' bits below the 96 (not traced instruction by instruction).
    The dropped term moves only 10**100 (-2 to -1 ulp) here.
  - MQLL4 (Figure 31) equals the exact quotient's truncation, and so the
    host's, on 15 of its 16 quotients (MQLL4's ten, MQ3's 1/3, 1/10,
    1/10**16, -3, 2**40/7).  MQ3 of 10**32 (b2 not zero: the D*N path) is
    1 ulp over; Figure 31 truncates q1*b2 before subtracting it.
    CORRECTED 2026-12-03: the first version loaded the remainder with L(N)
    on the b2-zero path.  LOAD leaves accumulator bits 60-107 (RefMan
    printed p.96: LOAD DOUBLE "is the same as LOAD except that the
    accumulator bits 60-107 are set to zero"), and D/ had left its 49th
    quotient bit there (a debug run of 1/3 showed it: q1 .aaaaaaaaaaaa, the
    low half 2**-49, $RM 2**-48), so that bit joined the second dividend
    and nine quotients came out 1 ulp over.  DL(N) is right; the +1s went.
  - MQDDPP: exact while every entry and product fits 96 bits (10**k to
    k = 32, 10**-1, 10**-5, 3**40, 8**-3, 16**-5, (-2)**9); 10**100 -2,
    10**255 -7, 10**-32 +1, 10**-100 +4, (1/3)**7 -8 ulp; the host, which
    multiplies the same entries in the same order with exact-product
    truncation, differs from the deck by -1, -4, +1, +2, -7 there.
  - MQ1: exact here (10**30 - 1/3 keeps 10**30, as the host: the operand
    lies past the 96 bits).
  Which is right: the print gives the deck's arithmetic (MQ2's partial
  products, p.112 and RefMan p.101; Figure 31 for MQLL4).  dnum.py's
  CHOSEN exact product, and its exact quotient where b2 is not zero, are
  OPEN for the host; it is not changed here.

MEASURED INJECTIONS, 2026-12-03, each into a copy of the deck (the deck
itself untouched, SHA-256 before and after; STRAP2_7030_DECK points the
test at the copy, tools pinject.py); control: all checks pass.  "bound",
"exact", "host" are the three value checks above, "msgs" the messages.
  1 MQ2: a1 x b2 left out               FAIL bound, exact, host (cases 7, 8,
                                        10, 11 first; main7's injection 26,
                                        NOT CAUGHT there, is caught here)
  2 MQLL4: the D*N never taken          FAIL bound, exact, host (1/3 / 1/7,
                                        MQ3 of 10**32 first)
  3 MQLL4: q1 alone, no second D/       FAIL bound, exact, host
  4 MQLL4: D* for D*N                   FAIL bound, exact, host
  5 MQLL4: A's low word not loaded      FAIL bound, exact, host
  6 MQ3: 2.0 for 1.0 (MQONE)            FAIL bound, exact, host
  7 MQDDPP Box 1: no message 112        FAIL msgs
  8 MQDDPP Box 3: the bound 2**18-2     FAIL bound, exact ((-1)**-(2**20)
                                        is +1)
  9 MQDDPP Box 12: no inversion         FAIL bound, exact, host
 10 MQDDPP Box 9: an entry's high word  FAIL the run (ERRC 17<<40: MQLL4's
    not saved                           zero divisor, halt 17)
 11 MQDDPP Box 9: an entry's low word   FAIL bound, exact, host
    not saved
 12 MQDDPP Box 11: the first entry      FAIL bound, exact, host
    skipped
 13 MQ1: B's low word not added         FAIL bound, exact, host
 14 MQ1: A zero gives zero              FAIL bound, exact, host
 15 MQ1: A's low word not added         FAIL bound, exact, host
 16 MQDDPP Box 5: the sign not saved    FAIL bound, exact, host
16 of 16 caught.  All 16 re-run after the DL(N) correction (on the
corrected deck): the same FAIL sets.
"""
import os
import re
import subprocess
import sys
import tempfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
sys.path.insert(0, HERE)
import strap_asm                                    # noqa: E402
import strap2                                       # noqa: E402
from strap2 import dnum as D                        # noqa: E402
from strap2.cards import deck_cards                 # noqa: E402
from check_strap2_7030 import BSV                   # noqa: E402

DECK = os.environ.get("STRAP2_7030_DECK",
                      os.path.join(HERE, "..", "decks", "strap2_7030.strap"))
MODULE = "StretchStrap2x7030MqddpaTb" + os.environ.get("STRAP2_7030_TAG", "")
STEPS = 20000000
fails = 0
F = Fraction


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


def dbl(q):
    """A rational's 96-bit truncation, as the host's Dbl."""
    if q == 0:
        return D.Dbl()
    neg, q = q < 0, abs(q)
    e = q.numerator.bit_length() - q.denominator.bit_length()
    while F(2) ** e <= q:
        e += 1
    while F(2) ** (e - 1) > q:
        e -= 1
    f = int(q * F(2) ** (96 - e))
    return D.Dbl(neg, e, f)


def word(e, f48, neg):
    return ((abs(e) << 53) | ((1 if e < 0 else 0) << 52) | (f48 << 4)
            | (8 if neg else 0))


def words(d):
    """The high word and the low word as SLO(U) stores it."""
    if d.is_zero():
        return 0, 0
    return (word(d.exp, d.frac >> 48, d.neg),
            word(d.exp - 48, d.frac & ((1 << 48) - 1), d.neg))


def unword(w):
    m = (w >> 53) & 1023
    e = -m if (w >> 52) & 1 else m
    return e, (w >> 4) & ((1 << 48) - 1), bool(w & 8)


def value(hi, lo):
    """The exact value of the two words the deck stored."""
    e1, f1, n1 = unword(hi)
    e2, f2, _ = unword(lo)
    v = F(f1) * F(2) ** (e1 - 48) + F(f2) * F(2) ** (e2 - 48)
    return -v if n1 else v


# (routine, A, B); B an integer for MQDDPP.  The values are exact rationals,
# truncated to 96 bits as operands.
P10 = [10 ** k for k in (1, 2, 5, 16, 22, 32)]
CASES = [
    ("MQ1", F(1, 3), F(1, 7)),
    ("MQ1", F(1, 3), F(-1, 7)),
    ("MQ1", F(1), F(1, 2 ** 100)),
    ("MQ1", F(0), F(5, 7)),
    ("MQ1", F(5, 7), F(0)),
    ("MQ1", F(10 ** 30), F(-1, 3)),
    ("MQ2", F(10), F(10)),
    ("MQ2", F(1, 3), F(1, 3)),
    ("MQ2", F(1, 3), F(1, 7)),
    ("MQ2", F(-2 ** 96 + 1), F(10)),
    ("MQ2", F(10 ** 30), F(10 ** 22)),
    ("MQ2", F(1, 10 ** 16), F(-1, 10 ** 16)),
    ("MQLL4", F(1), F(3)),
    ("MQLL4", F(2), F(3)),
    ("MQLL4", F(1), F(10)),
    ("MQLL4", F(-5), F(7)),
    ("MQLL4", F(10 ** 30), F(7)),
    ("MQLL4", F(1, 3), F(1, 7)),
    ("MQLL4", F(1), F(10 ** 20)),
    ("MQLL4", F(2 ** 96 - 1), F(3)),
    ("MQLL4", F(0), F(3)),
    ("MQLL4", F(355), F(113)),
    ("MQ3", None, F(3)),
    ("MQ3", None, F(10)),
    ("MQ3", None, F(10 ** 16)),
    ("MQ3", None, F(10 ** 32)),
    ("MQ3", None, F(-1, 3)),
    ("MQ3", None, F(7, 2 ** 40)),
] + [("MQDDPP", F(10), k) for k in (1, 2, 3, 5, 16, 22, 32, 100, 255, -1, -5, -32,
                                     -100, 0)] + [
    ("MQDDPP", F(8), -3),
    ("MQDDPP", F(16), -5),
    ("MQDDPP", F(3), 40),
    ("MQDDPP", F(1, 3), 7),
    ("MQDDPP", F(-2), 9),
    ("MQDDPP", F(0), 5),                    # 112, zero
    ("MQDDPP", F(1), 2 ** 20),              # 113, the bound
    ("MQDDPP", F(-1), -(2 ** 20)),          # 113, -(2**18 - 1): odd, -1
]
LINK = {"MQ1": "MQ1Z", "MQ2": "MQ2Z", "MQLL4": "MQLL4Z", "MQ3": "MQ3Z",
        "MQDDPP": "MQDDPW"}
CW = 7          # a case's words: A (2), B (2), the result (2), MMSG2


def operands(r, a, b):
    if r == "MQ3":
        return D.Dbl(), dbl(b)
    if r == "MQDDPP":
        return dbl(a), dbl(F(b))
    return dbl(a), dbl(b)


def driver():
    L = ["START   LI(BU,64), 0", "        ST(BU,64), MMSG2"]
    data = []
    for k, (r, a, b) in enumerate(CASES):
        da, db = operands(r, a, b)
        base = CW * k
        if r == "MQ3":
            L.append(f"        LVI, $8, CASES+{base + 2}.0")
        else:
            L.append(f"        LVI, $7, CASES+{base}.0")
            L.append(f"        LVI, $8, CASES+{base + 2}.0")
        L += [f"        SIC, {LINK[r]}", f"        B, {r}",
              f"        ST(U), CASES+{base + 4}.0",
              f"        SLO(U), CASES+{base + 5}.0",
              "        L(BU,64), MMSG2",
              f"        ST(BU,64), CASES+{base + 6}.0",
              "        LI(BU,64), 0",
              "        ST(BU,64), MMSG2"]
        for w in words(da) + words(db) + (0, 0, 0):
            data.append(f"        DD(BU,64), (16){w:016X}")
    L += ["        BEW, $", "        CNOP"]
    data[0] = "CASES" + data[0][5:]
    return "\n".join(L + data) + "\n"


def run():
    src = open(DECK).read()
    assert src.endswith("        END\n")
    text = src[:-len("        END\n")] + driver() + "        END, START\n"
    p2 = strap2.compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
    sym = lambda n: p2.val.symbol_value(p2.st.search(n))[0]          # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, MODULE + ".strap")
        with open(path, "w") as fh:
            fh.write(text)
        first = sym("CASES") // 64
        args = [os.path.join(HERE, "run_program.sh"), path, MODULE, "ASM=strap2",
                f"DUMP={first},{CW * len(CASES)}",
                f"STEPS={STEPS}", f"CYCLES<={STEPS}",
                f"FASTLOAD={os.path.join(tmp, MODULE + '.hex')}",
                f"ERRC:{sym('ERRC') // 64}=0x0"]
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
    for name in os.listdir(BSV):            # by exact name, never a glob
        if name in (MODULE + ".bsv", MODULE + "_sim", MODULE + "_sim.so"):
            os.remove(os.path.join(BSV, name))
    return r, first


def exact(r, da, db, b):
    A, B = da.exact(), db.exact()
    if r == "MQ1":
        return A + B
    if r == "MQ2":
        return A * B
    if r == "MQLL4":
        return A / B
    if r == "MQ3":
        return 1 / B
    if A == 0:
        return F(0)
    n = max(-(2 ** 18 - 1), min(2 ** 18 - 1, b))
    return A ** n


def host(r, da, db, b):
    try:
        if r == "MQ1":
            return D.add(da, db)
        if r == "MQ2":
            return D.mul(da, db)
        if r == "MQLL4":
            return D.div(da, db)
        if r == "MQ3":
            return D.div(D.ONE, db)
        return D.power(da, b)
    except D.DnumError as e:
        return e.number


def ulps(v, t):
    """v - t in units of t's 96th bit (t nonzero), or v itself when t is 0."""
    if t.is_zero():
        return v
    d = (v - t.exact()) * F(2) ** (96 - t.exp)
    return int(d) if d.denominator == 1 else d


# PINNED 1: the deck's result less the exact result's 96-bit truncation, and
# less the host's, in ulp, case by case (index into CASES); all others 0.
EXACT = {5: 1, 7: -1, 8: -1, 10: -1, 11: 1, 25: 1, 35: -2, 36: -7, 39: 1, 40: 4, 45: -8}
HOST = {7: -1, 8: -1, 10: -1, 11: 1, 25: 1, 35: -1, 36: -4, 39: 1, 40: 2, 45: -7,
        47: "DnumError 112", 48: "DnumError 113", 49: "DnumError 113"}


def steps(r, b):
    """The MQ2, MQLL4 calls a result passes through: 2 ulp allowed each."""
    if r != "MQDDPP":
        return 1
    n = min(abs(b), 2 ** 18 - 1)
    return max(1, n.bit_length() - 1 + bin(n).count("1") + (b < 0))
MSGS = {CASES.index(("MQDDPP", F(0), 5)): [112],
        CASES.index(("MQDDPP", F(1), 2 ** 20)): [113],
        CASES.index(("MQDDPP", F(-1), -(2 ** 20))): [113]}


def main():
    r, first = run()
    o = r.stdout
    if r.returncode or "step cap" in o or not re.search(r"^PASS ERRC", o, re.M):
        tail = [ln for ln in (o + r.stderr).splitlines()
                if re.search(r"ERRC|FAIL|cap|cycles|rror|HALT", ln) and "Warning" not in ln]
        check("the run: ERRC 0, within the step cap", tail[-12:], "ok")
        return
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", o)}
    got_x, got_h, got_m, bound = {}, {}, {}, []
    for k, (r_, a, b) in enumerate(CASES):
        base = first + CW * k
        hi, lo, mm = mem.get(base + 4, 0), mem.get(base + 5, 0), mem.get(base + 6, 0)
        v = value(hi, lo)
        da, db = operands(r_, a, b)
        t = dbl(exact(r_, da, db, b))
        u = ulps(v, t)
        if u:
            got_x[k] = u
        if not (u == 0 or (not t.is_zero() and abs(u) <= 2 * steps(r_, b))):
            bound.append((k, r_, u))
        h = host(r_, da, db, b)
        if isinstance(h, int):
            got_h[k] = f"DnumError {h}"
        else:
            hu = ulps(v, h)
            if hu:
                got_h[k] = hu
        msgs = [64 + j for j in range(64) if mm >> (63 - j) & 1]
        if msgs:
            got_m[k] = msgs
        print(f"INFO {k:2d} {r_:6s} {str(a):>12.12s} {str(b):>12.12s} exact {u} host "
              f"{got_h.get(k, 0)} msgs {msgs}")
    check(f"the {len(CASES)} calls: every result within 2 ulp a step (MQ2, MQLL4) of the "
          "exact one", bound, [])
    check("the deck's results less the exact ones' truncation, in ulp (PINNED 1)",
          got_x, EXACT)
    check("the deck's results less the host's dnum.py, in ulp (PINNED 1, 2)", got_h, HOST)
    check("messages 112, 113 (p.113, p.178), and only there", got_m, MSGS)
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {len(CASES)} calls")


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
