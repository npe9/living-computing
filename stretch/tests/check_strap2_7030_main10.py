#!/usr/bin/env python3
"""check_strap2_7030_main10.py -- the 7030 STRAP II's MAIN, step 4d-ii item 1
of the "left" list: Box 11's numeric entry modes before the operation, Fn,
(r) and (.n), and messages 31 and 32 (decks/strap2_7030.strap; MAIN Box 11
chart AA p.14 and p.21's Bem table; MQDD chart CJ p.98, text p.100; MQDALF
chart CC p.101; the messages p.176; C28-6129 printed pp.16, 28-30, PDF 20,
32-34; read in the ink 2026-12-04), run on the Bluespec model, its units
compared with the guide worked here and with the host STRAP II's.

WHAT RUNS.  check_strap2_7030_main7.py's run (main6's driver and record),
under its own module name, twice in parallel: the statements below, and a
second deck whose one statement, "(.5)DD(N),1", must halt 17.

THE ORACLES.
  guide   main9's unit checks (status, messages, $5, the eight words,
          Ibuffw, MFIELD, each field's Fig. 26 entry worked exactly by
          main9's chart walk, truncated to 96 bits), with the operation's
          mode put in as p.21 and p.100 give it: an Fn is every field's a = 1
          and n (MQDD Boxes 8, 15), an (r) every field's radix (Box 16);
          MQDD Box 6 starts each field from Bem's second word, so a field's
          own (r) or (Fn) (MQDEMB) holds for that field only (C28-6129
          p.29: "(F7) still applies to 777"; p.29 c: "(F15) still applies
          to 398").  The deck's fraction less the exact value's truncation
          is PINNED per field (EXACT), as main8's and main9's: DNUM's
          stepwise MQ2 and DNADJ truncate.
          Message 31 (CHOSEN recovery: the mode dropped, the statement goes
          on as one with no entry mode): none, more than eight characters,
          F or a point with no digit, a non-digit after the first
          character, a mode that is none of these and not A, CC or IQS
          with its terminator -- P among them (CHOSEN: p.21's table has no
          code for P and chart CC Box 5 branches only to CC, IQS and A,
          Boxes 6, 7, 9; C28-6129 p.16 lists P, the 120 set, whose grid is
          not transcribed).  Message 32: the card block ends before the ),
          status 3; the next block is read as usual.  Message 3 (status 7)
          for a numeric mode on an op not DD or DDI, as for an alphabetic
          one.
  host    main7's host fields and its Fig. 26 entries translated, bit for
          bit but the fraction (HOST, as main9), for the statements the
          host takes.
  PINNED (OPEN for the host):
  2 the host raises where the deck gives message 31 and goes on: FieldError
    45 (p.176 gives 45 to MQDD, "UNATTAINABLE VALUE") for (XY), (F), (),
    (F1X), (ABCDEFGHI); 85 for (P*) (the host takes P as alphabetic and
    finds no terminator); none for "()", whose _entry_mode reads on past
    the ")" (it stops only at a ")" after a character).  It takes (123456789) and
    (12345678) as radices, and (F12345678) as an Fn (the deck: 31, more than eight characters, more
    than seven digits; CHOSEN, Memv's 24 bits).  It raises 45 on "( 1 0 )" as well, keeping the
    blanks the deck's GETCHA skips (Gcaz off): the deck reads radix 10.
  3 message 3 on (F7)B,1 and (8)LX,$1,5: the host gives none.
  4 (F15 with the card block ending: the deck 32 and status 3, then the
    next block's DD; the host reads on into the next card block (its
    _entry_mode stops only at a ')') and makes one unit of the two.
  5 (.5)DD(N),1: the deck halts 17 (MQDD has no box for an operation's
    (.n)); the host raises 45.

MEASURED 2026-12-04: 25 records (24 statements and END), 1,509,306 model
steps.  EXACT: 143.2 (under (F7)) and -72.1E-4 (under (F12)) -1 ulp, DNUM's
stepwise decimal fractions, as main8's.  HOST: none.

MEASURED INJECTIONS, 2026-12-04 (the deck with the seven-digit rule), each into a copy of the deck (the deck
itself untouched, SHA-256 before and after; STRAP2_7030_DECK points the
test at the copy, STRAP2_7030_TAG its module); control: all checks pass.
"units" is the guide's check, "exact", "host" the pinned fraction checks,
"hostbits" the host's other bits.
  1 Box 11: Fn stored as the radix type   FAIL units, exact, hostbits, host
                                          ((F15)DD(U),...)
  2 Box 11: n not stored in Bem+1.36      FAIL units, exact, hostbits, host
  3 MQDD Box 6: Bem's second word not     FAIL units, exact, hostbits, host
    copied for each field (the op's mode
    never reaches a field)
  4 no message 31                         FAIL units
  5 no message 32                         FAIL units
  6 Box 27: message 3 on Bemt only (as    FAIL units, statuses (the B and
    before)                               LX rows status 0)
  7 MQDD Box 6: an operation's (.n) not   FAIL PINNED 5 (no halt 17)
    halted (dropped silently)
  8 P taken, as A (Box 11's A test made   FAIL units, exact ((P*)DD(N),5
    P's)                                  read as an alphabetic DD)
  9 Box 11: digits times 8, not 10        FAIL units, exact, hostbits, host
 10 Box 11: a non-digit after the first   FAIL units, exact ((F1X) taken as
    character not flagged                 (F1))
 11 Box 11: F or a point with no digit    FAIL units, exact ((F) taken as
    taken                                 (F0))
 12 Box 11: more than eight characters    FAIL units, exact ((F12345678)
    not 31                                taken as an Fn)
 13 Box 11: more than seven digits not 31 FAIL units, exact ((12345678) taken
                                          as a radix)
13 of 13 caught.  1-11 were measured with the 23 statements before
(F12345678) was added (for 12, which (123456789) alone did not catch: it
has more than seven digits too); 12-13 with all 24.
"""
import concurrent.futures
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
from check_strap2_7030_main2 import Guide, unit_field  # noqa: E402
from check_strap2_7030_main4 import cards_of, HEAD, UNITW  # noqa: E402
import printed_ops                                  # noqa: E402

TAG = os.environ.get("STRAP2_7030_TAG", "")
M7.MODULE = "StretchStrap2x7030Main10Tb" + TAG
REC = HEAD + UNITW + 1
fails = 0


def check(label, got, want):
    global fails
    if got == want:
        print(f"PASS {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {str(got)[:900]}, want {str(want)[:400]}")


# (statement, kind): "dd" a numeric DD the host takes as well; ("raise", n)
# a DD the host raises n on; ("st", status, messages) a statement checked by
# its status and messages only.
BLOCKS = [
    ("(F15)DD(U),767.52,767.52X-12S11", "dd"),                  # C28 p.28 b
    ("(F15)DD(U),767.52,(F20)767.52S11X-12,398", "dd"),         # p.29 c
    ("(F7)DD(B,,4),.005E3S13,-17,143.2S11,(8)77760,777", "dd"),  # p.29 a
    ("(2)DD(B,16,8),110101S377,(10)-972,11101110S201", "dd"),   # p.29 b (its comma after the dds supplied)
    ("(F12)DD(B,24),1.324E3,-72.1E-4,3.4E-4S1", "dd"),          # p.29 c
    ("(F13)DD(BU,30),17.2,183,(8)70707", "dd"),                 # p.30 a
    ("(2)DD(D,20),111010001101S7", "dd"),                       # p.30 b
    ("(8)DD(N),17+1,(F3)5,7", "dd"),                            # the field's own
    ("(16)DD(N),FF", "dd"),
    ("( 1 0 )DD(N),99", ("raise", 45)),                         # blanks skipped
    ("(F1234)DD(N),5", "dd"),                                   # four digits
    ("(XY)DD(N),5", ("raise", 45)),                             # 31
    ("(F)DD(N),5", ("raise", 45)),                              # 31
    ("()DD(N),5", ("raise", None)),                             # 31 (PINNED 2)
    ("(F1X)DD(N),5", ("raise", 45)),                            # 31
    ("(ABCDEFGHI)DD(N),5", ("raise", 45)),                      # 31: nine
    ("(123456789)DD(N),10", ("raise", None)),                   # 31: nine (PINNED 2)
    ("(12345678)DD(N),10", ("raise", None)),                    # 31: eight digits
    ("(F12345678)DD(N),5", ("raise", None)),                    # 31: nine (PINNED 2)
    ("(P*)DD(N),5", ("raise", 85)),                             # 31 (CHOSEN)
    ("(F7)B,1", ("st", 7, {3})),                                # PINNED 3
    ("(8)LX,$1,5", ("st", 7, {3})),                             # PINNED 3
    ("(F15", ("st", 3, {32})),                                  # PINNED 4
    ("DD(N),5", "dd"),                                          # read on after 32
]
HALT_BLOCKS = [("(.5)DD(N),1", None)]

# PINNED: the deck's fraction less the exact value's truncation (EXACT) and
# less the host's (HOST), in units of the 96th bit, by (statement, field).
EXACT = {("(F7)DD(B,,4),.005E3S13,-17,143.2S11,(8)77760,777", 2): -1,
         ("(F12)DD(B,24),1.324E3,-72.1E-4,3.4E-4S1", 1): -1}
HOST = {}


def op_mode(s):
    """The operation's entry mode: (fn, radix, the statement without it,
    messages)."""
    m = re.match(r"\(([^)]*)\)(.*)", s)
    if not m:
        return None, 10, s, set()
    mode, rest = m.group(1).replace(" ", ""), m.group(2)
    if len(mode) > 8:
        return None, 10, rest, {31}
    if re.fullmatch(r"F\d{1,7}", mode):
        return int(mode[1:]), 10, rest, set()
    if re.fullmatch(r"\d{1,7}", mode):
        return None, int(mode), rest, set()
    if re.fullmatch(r"(A|CC|IQS).", mode):
        raise ValueError("an alphabetic mode is main6's")
    return None, 10, rest, {31}


def field10(text, fn, radix):
    """main9's field9 with the operation's Fn and radix, which a field's own
    (r) or (Fn) replaces for that field (MQDEMB, MQDD Box 6)."""
    i = 0
    m = re.match(r"\((F?)(\d+)\)", text)
    if m:
        if m.group(1):
            fn, radix = int(m.group(2)), 10
        else:
            fn, radix = None, int(m.group(2))
        i = m.end()
    ch = M9.Chart(text[i:], radix)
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
    return fn, v, s or 0, x, ch.b, msgs


def main():
    tb = O.Tables(printed_ops.optab_names()).layout()
    guide = Guide(tb)
    cards = [c for s, _k in BLOCKS for c in cards_of([""], [s])] + [card(" ", "", "END")]
    hcards = [c for s, _k in HALT_BLOCKS for c in cards_of([""], [s])] + [card(" ", "", "END")]
    n_rec = len(BLOCKS) + 1
    with concurrent.futures.ThreadPoolExecutor(2) as ex:
        fm = ex.submit(M7.run, cards, n_rec)
        fh = ex.submit(run_halt, hcards)
        (r, sym), rh = fm.result(), fh.result()
    word = lambda n: sym(n) // 64                                      # noqa: E731

    check("PINNED 5: (.5)DD(N),1 halts 17 (MQDD has no box for an operation's (.n))",
          (bool(re.search(r"^PASS ERRC", rh.stdout, re.M)),
           rh.returncode == 0 and "step cap" not in rh.stdout), (True, True))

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
        if k == "dd" or (k[0] == "st" and k[1] == 7):
            continue
        try:
            Pass1(cards_of([""], [s]) + [card(" ", "", "END")]).run()
            raised.append((s, None))
        except Exception as e:                      # noqa: BLE001
            raised.append((s, getattr(e, "number", type(e).__name__)))
    check("PINNED 2, 4: the host raises where the deck gives message 31 or 32 and goes on",
          raised, [(s, k[1]) for s, k in BLOCKS if k != "dd" and k[0] == "raise"] +
          [("(F15", None)])
    h4 = Pass1(cards_of([""], ["(F15"]) + cards_of([""], ["DD(N),5"]) + [card(" ", "", "END")])
    h4.run()
    check("PINNED 4: the host makes one unit of '(F15' and the next block (and END's): "
          "the deck two, 32 then the DD", len(list(h4.units.intin())), 2)
    hp3 = Pass1([c for s, k in BLOCKS if k != "dd" and k[0] == "st" and k[1] == 7
                 for c in cards_of([""], [s])] + [card(" ", "", "END")])
    hp3.run()
    check("PINNED 3: the host gives no message 3 for a numeric mode on B and LX",
          sorted(m for m, *_ in hp3.msg.items), [])
    hh = Pass1(hcards)
    try:
        hh.run()
        hraise = None
    except Exception as e:                          # noqa: BLE001
        hraise = getattr(e, "number", type(e).__name__)
    check("PINNED 5: the host raises 45 on (.5)DD(N),1", hraise, 45)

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
        if kind != "dd" and kind[0] == "st":
            if (st_, msgs) != (kind[1], kind[2]):
                bad_g.append((s, (st_, sorted(msgs)), (kind[1], sorted(kind[2]))))
            continue
        unit = r_[HEAD:HEAD + 8]
        fn0, radix0, rest, msgs_w = op_mode(s)
        m = re.match(r"(DDI?)((?:\([^)]*\))*),(.*)", rest)
        op, groups = m.group(1), re.findall(r"\(([^)]*)\)", m.group(2))
        g_st, g_msgs, g_loc, g_unit, g_coded = guide.box26(op, groups)
        g_unit, msgs_w = list(g_unit), set(g_msgs) | msgs_w
        start = unit0 + 512 + len(g_coded)
        flds = M7.split_fields(m.group(3))
        got_all = "".join(bits_of(w, 64) for w in r_[HEAD + 8:HEAD + UNITW])[len(g_coded):]
        hu = hunits[hmap[i]] if i in hmap else None
        hbits = M7.host_entries(p1, hu)[0] if hu is not None else None
        want_bits, pos = "", 0
        for k, f in enumerate(flds):
            more = k < len(flds) - 1
            fn, v, sb, x, b, fm = field10(f, fn0, radix0)
            msgs_w |= fm
            off = pos + (12 if fn is not None else 1) + 12
            exact_bits = M9.entry9(fn, v, sb, x, b, more)
            gb = got_all[pos:pos + len(exact_bits)]
            if v:
                u = M9.frac_diff(gb, exact_bits, off - pos, v)
                if u:
                    got_x[(s, k)] = u
            want_bits += M9.entry9(fn, v, sb, x, b, more, EXACT.get((s, k), 0))
            if hbits is not None:
                hb_ = hbits[pos:pos + len(exact_bits)]
                if v:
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
          "(31, 32, 3), and for a DD $5, the eight words, the Fig. 26 entries bit for "
          "bit (a and n from the operation's or the field's Fn, the radix; the fraction "
          "through EXACT), Ibuffw, MFIELD", bad_g[:3], [])
    check("the deck's fractions less the exact values' truncation (EXACT)", got_x, EXACT)
    check("units: ZIFP2, ZIFBO, ZIFDD, ZIFALL, ZIFDSF, ZIDDS, ZINFLD, ZIOTPT.25 equal "
          "the host's", bad_h[:4], [])
    check("units: the host's Fig. 26 entries, translated, equal the deck's bit for bit "
          "but the fraction", bad_t[:3], [])
    check("the deck's fractions less the host's (HOST)", got_hx, HOST)
    want_st = {}
    for _s, k in BLOCKS:
        st = 0 if k == "dd" or k[0] == "raise" else k[1]
        want_st[st] = want_st.get(st, 0) + 1
    check("statuses", statuses, want_st)
    m = re.search(r"cycles = (\d+)", o)
    print(f"INFO model steps: {m.group(1) if m else '?'} for {n_rec} statements")


def run_halt(cards):
    """The second deck: must stop with ERRC 17."""
    saved = M7.MODULE
    import subprocess
    import tempfile
    import strap_asm
    import strap2
    from strap2.cards import deck_cards
    from check_strap2_7030 import BSV
    module = saved + "H"
    text = M7.deck_text(cards, 2)
    p2 = strap2.compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
    word = lambda n: p2.val.symbol_value(p2.st.search(n))[0] // 64     # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, module + ".strap")
        with open(path, "w") as fh:
            fh.write(text)
        args = [os.path.join(HERE, "run_program.sh"), path, module, "ASM=strap2",
                f"DUMP={word('OUTN')},1", f"STEPS={M7.STEPS}", f"CYCLES<={M7.STEPS}",
                f"FASTLOAD={os.path.join(tmp, module + '.hex')}",
                f"ERRC:{word('ERRC')}=0x0000110000000000"]
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
    for name in os.listdir(BSV):            # by exact name, never a glob
        if name in (module + ".bsv", module + "_sim", module + "_sim.so"):
            os.remove(os.path.join(BSV, name))
    return r


if __name__ == "__main__":
    main()
    if fails:
        print(f"*** {fails} CHECK(S) FAILED ***")
        sys.exit(1)
    print("ALL CHECKS PASSED")
