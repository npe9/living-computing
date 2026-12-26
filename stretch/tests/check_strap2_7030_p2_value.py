#!/usr/bin/env python3
"""check_strap2_7030_p2_value.py -- the 7030 STRAP II's VALUE
(decks/strap2_7030_pass2.strap; C22-6729 pp.54-60, read in the ink 2026-12-24)
against the host's (strap2/value.py), expression by expression.

WHAT RUNS.  The host's Pass 1 reads the statements below and lays its symbol
table at the deck's addresses; check_strap2_7030_p2_lib.py writes its units
in the 7030's form.  A driver calls VALUE for every coded expression in every
unit, in order, and records the return taken, Fig. 9's two words, the dds,
Valinx, the error flags, the null bit and the g.p.s.  Four states:
  0   the table as Pass 1 leaves it, Vcundf off (p.57: nothing entered)
  1   the same, Vcundf on
  2a  the table as the host's Pass 2a leaves it, each expression with its
      unit's location counter: labels and special symbols not yet valued
  2b  the host's finished table
COMPARED, each time: every record with what the host's Value gives for the
same expression in the same order, the message list with its notes (75-78),
and afterwards the symbol table bit for bit, since VALUE enters values,
undefined symbols, reference marks and the contagious flag.

THE HOST IS HELPED once: its symtab.py refuses an ADDORD after a special
symbol has been made, so an undefined symbol first met then stops it
(check_strap2_7030_p2_lib.py's Table; OPEN for the host).

NOT CHECKED: the halts 201-204, 206 and 207.  By the emulator
trace's coverage every other instruction of VALUE is executed here, except
for the null forms after a g.p. and a null's extra ones, which GETFLD does not
write, a SYN carrying dimensions and an SLC's special symbol valued by VALUE
itself (check_strap2_7030_p2_pass2a.py meets both).

MEASURED INJECTIONS, 2026-12-24, on the emulator, each into a copy of the
deck (STRAP2_PASS2 names it); control: every check passes.  The states whose
check failed:
  1 a short name's zero fill left out                   0 1 2a 2b
  2 Vcundf not asked, always entering                   0
  3 .L by 32 bits and not 64                            0 1 2a 2b
  4 message 78 not given                                0 1 2a 2b
  5 ZST17 ignored: a circular chain                     0 1 (the run stops)
  6 the contagious flag not set                         0 1
  7 a segment's end not moved on when two are joined    2a 2b
  8 an index's register number one bit off              0 1 2a 2b
  9 message 76 given, the extra subscripts kept         2a 2b
 10 the outer result not restored after a g.p.          0 1 2a 2b
 11 a special symbol's full-word rounding to a half     2a
 12 a legal multiple's old index dropped                0 1
 13 ZST24 (referenced) not set                          0 1

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.  With an argument, on
the emulator only: ALL, every deck in decks/, or the decks named.
"""
import glob
import os
import re
import sys

import check_strap2_7030_p2_lib as L
from check_strap2_7030_p2_lib import O, T, U, check

MODULE = "StretchStrap2x7030P2ValueTb"
GPS = 4
REC = 9 + GPS
DRIVER = """P2GO    LX, $9, VDP
VD1     LX, $9, VDP
        BXCZ, VD9
        SV, $9, $3
        L(BU,64), 0($9)
        ST(BU,64), VALINX
        L(BU,64), 1.0($9)
        ST(BU,64), VABSC
        L(BU,64), 2.0($9)
        ST(BU,64), VSYMC
        L(BU,1), 0.63($9)
        ST(BU,1), VHAVE
        L(BU,1), 0.62($9)
        ST(BU,1), VCUNDF
        L(BU,64), VZERO
        ST(BU,64), VFLAGS
        LVI, $15, $+1.0
        B, VALUE
        B, VD2
        LI(BU,24), 0
        B, VD3
VD2     LI(BU,24), 1
VD3     M+1(BU,24), UNITC
        LV, $9, VDO
        ST(BU,64), 0($9)
        L(BU,64), SINW1
        ST(BU,64), 1.0($9)
        L(BU,64), SINW2
        ST(BU,64), 2.0($9)
        L(BU,64), VODDS
        ST(BU,64), 3.0($9)
        L(BU,64), VALINX
        ST(BU,64), 4.0($9)
        L(BU,64), VFLAGS
        ST(BU,64), 5.0($9)
        L(BU,64), GPCNT
        ST(BU,64), 6.0($9)
        L(BU,64), VONUL
        ST(BU,64), 7.0($9)
        L(BU,64), VODIM
        ST(BU,64), 8.0($9)
""" + "".join(f"""        L(BU,64), GPTAB+{k}.0
        ST(BU,64), {9 + k}.0($9)
""" for k in range(GPS)) + f"""        V+I, $9, {REC}.0
        SV, $9, VDO
        LX, $9, VDP
        V+IC, $9, 3.0
        SX, $9, VDP
        B, VD1
VD9     BEW, $
        CNOP
VDP     DD(BU,64), 0
VDO     DD(BU,64), 0
"""
CELLS = ("VDP", "VDO")
CODED = ("DR", "DRZ", "SLC", "SLCR", "END", "EXT", "TLB")


def fields(p1, unit):
    """The host addresses of the unit's coded expressions (a P-mode dds, which
    is characters in the 7030's unit, stepped over)."""
    u = p1.units
    e = T.ENTRIES[u.get(unit, U.ZIOPX)]
    p, end = unit + U.FIXED_BITS, unit + U.FIXED_BITS + u.get(unit, U.ZILCFD)
    k = u.get(unit, U.ZIFSFL) + u.get(unit, U.ZIFSBS)
    if e.name in ("DD", "DDI"):
        n = k
    elif e.pseudo and e.name not in CODED:
        return
    else:
        n = 1000
    while p < end and n:
        if not k and u.get(unit, U.ZIFPMN):
            p = L.skip(u.mem, p)
            if p >= end:
                return
        yield p
        p = L.skip(u.mem, p)
        n -= 1
        k -= 1


def low24(n):
    return (n < 0 and -1 or 1) * (abs(n) & 0xFFFFFF)


def want_of(v, val, flags, at):
    """The record the 7030 should make for the host's V."""
    return {"avail": v.avail, "B": low24(v.B) if v.avail else None, "I": low24(v.I) if v.avail else None,
            "x": (v.X if v.xq else None), "dds": v.dds, "sym": v.sym or 0, "next": at,
            "flags": flags, "null": v.nullf, "gps": v.gps[:GPS] if v.avail else None,
            "ngp": len(v.gps), "dims": v.dims is not None}


def got_of(r):
    w1, w2 = r[1], r[2]
    ok = r[0] == 0
    n = r[6] >> 46
    return {"avail": ok, "B": L.signed(w1, 0) if ok else None,
            "I": L.signed(w1, 32) if ok else None,
            "x": O.field(w2, 28, 4) if O.field(w2, 58, 1) else None,
            "dds": r[3] & 0x1FFF if r[3] >> 63 else None, "sym": O.field(w2, 0, 24),
            "next": r[4] >> 40, "flags": r[5] >> 59, "null": bool(r[7] >> 63),
            "gps": [(g >> 40, L.signed(g, 32)) for g in r[9:9 + min(n, GPS)]] if ok else None,
            "ngp": n, "dims": r[8] >> 40 != 0}


def carried(st, dims):
    """The D vle with these dimensions, for a SYN that carries them."""
    for f in st.vles:
        if st.get(f, "ZDIMN") == len(dims) and st.get(f, "ZDIMX"):
            return st.get(f, "ZDIMX")
    raise AssertionError(dims)


def build(cards, asm, state):
    """One deck: (words to load, the host's records, requests, layout, p1)."""
    lay = L.Layout()
    p1 = L.host_pass1(cards, lay, asm.word("AUVTAB"), asm.word("SYMCB"))
    val = p1.val
    locs = {}
    if state not in "01":
        p2 = L.Pass2(p1)
        if state == "2b":
            p2.run()
        else:                   # as Pass 2a leaves it: run()'s first half
            p2._punrel_scan()
            p2.uiter(first=True)
            p2.pass_a()
        for un in p1.units.intin():
            e = T.ENTRIES[p1.units.get(un, U.ZIOPX)]
            if e.name != "SYN":
                locs[un] = (p1.units.get(un, U.ZIADAB), p1.units.get(un, U.ZIADSY))
        # the units as Pass 1 left them are wanted: a second Pass 1
        p1b = L.host_pass1(cards, lay, asm.word("AUVTAB"), asm.word("SYMCB"))
        p1.units = p1b.units
        val.vcundf = True
        val.count_lc = False
    h = L.Handoff(p1, lay, asm)
    for f, (fl, dims) in val.syn_dims.items():  # evaluated: as the 7030 leaves it
        p1.st.put(f, "ZDIMN", len(dims))
        p1.st.put(f, "ZFLM", fl)
        p1.st.put(f, "ZDIMX", carried(p1.st, dims))
    words = h.words()
    req, want, notes = [], [], []
    for un in list(p1.units.intin()):
        fs = list(fields(p1, un))
        for p in fs:
            absc, symc = locs.get(un, (0, 0))
            have = un in locs
            pm = p1.units.get(un, U.ZILPMS) if p1.units.get(un, U.ZIFPMN) else 0
            pm = pm and h.mem.get(h.at[un] + U.ZILPMS[0], 25) - pm   # shorter there
            if T.ENTRIES[p1.units.get(un, U.ZIOPX)].name in ("DR", "DRZ"):
                pm = 6                          # after the count and its indicator
            if p - un - U.FIXED_BITS < h.dds_bits(un):
                pm = 0
            at = h.at[un] + (p - un) + pm
            req.append((at << 40 | (state != "0") << 1 | have, absc << 1, symc))
            val.flags, val.notes = 0, []
            val.vcundf = state != "0"
            val.abs, val.sym, val.have_counters = absc, symc, have
            v = val.read_field(p1.units.mem, p)
            notes += [(len(want), n) for n, _t in val.notes]
            want.append(want_of(v, val, val.flags, h.at[un] + v.next - un + pm))
    base = lay.free
    for k, r in enumerate(req):
        for j in range(3):
            words[base + 3 * k + j] = r[j]
    out = base + 3 * len(req)
    words[asm.word("VDP")] = (base * 64) << 40 | len(req) << 18    # the count field
    words[asm.word("VDO")] = (out * 64) << 40
    return words, want, req, lay, p1, base, out, notes


def compare(cards, state, asm, runner):
    """([differences], the number of expressions, the runner's note)."""
    words, want, req, lay, p1, base, out, notes = build(cards, asm, state)
    if not req:
        return [], 0, ""
    hull = lay.vle, out + REC * len(req) - lay.vle
    mem, note = runner(asm, words, hull)
    if mem is None:
        return [("run", note)], len(req), note
    bad = []
    for k, w in enumerate(want):
        g = got_of([mem.get(out + REC * k + j, 0) for j in range(REC)])
        if g != w:
            bad.append((k, {f: (g[f], w[f]) for f in w if g[f] != w[f]}))
    got_notes = L.message_list(mem, lay)
    if got_notes != notes:
        bad.append(("messages", got_notes[:8], notes[:8]))
    bad += L.table_diffs(p1.st, p1.val, mem, lay)[:3]
    return bad, len(req), note


def emu(asm, words, hull):
    r, mem = L.run_emu(asm, words, [hull])
    errc = mem.get(asm.word("ERRC"), 0) >> 40
    if r.returncode or errc or not mem:
        return None, f"exit {r.returncode} ERRC {errc} {r.stdout[-300:]} {r.stderr[-200:]}"
    return mem, r.stdout.split("MEMDUMP", 1)[0][-200:]


def wide(names):
    """Every deck, on the emulator only."""
    asm = L.Asm(DRIVER, "P2GO")
    n = tot = 0
    for path in names:
        cards = L.deck_cards(open(path).read())
        for state in ("1", "2a", "2b"):
            try:
                bad, k, note = compare(cards, state, asm, emu)
            except Exception as x:              # noqa: BLE001
                bad, k = [(type(x).__name__, str(x)[:200])], 0
            tot += k
            if bad:
                n += 1
                print(os.path.basename(path), state, k, len(bad), str(bad[:3])[:700])
    print(f"INFO {len(names)} decks, {tot} expressions, {n} runs with differences")


def suite(asm, words, hull):
    ok, mem, r = L.run_suite(asm, words, *hull, MODULE, steps=STEPS, cells=CELLS)
    m = re.search(r"cycles = (\d+)|(\d+) instructions", r.stdout + r.stderr)
    if not ok:
        return None, "\n".join([ln for ln in (r.stdout + r.stderr).splitlines()
                                if "MEMDUMP" not in ln][-8:])
    return mem, m.group(0) if m else "?"


STEPS = 200_000_000      # clocks on the model
# every operator, prefix, kind of datum and kind of symbol
SOURCE = """
         SLC,256.0
A        XW,1,2,3
B        L(BU,8),A+4.3,7
C        +(BU,FL,BS),B-A+$($2),2*3+1
FL       SYN,12
BS       SYN,FL/3
D        LX,$3,LATER-3.0
         LV,$4,E(1,2)($5)
         LV,$4,E(1)
         LV,$4,E(1,2,3)
         LV,$4,E(1,2,3,4)
         LV,$4,E($6)
         LV,$4,E(1,1,$7)
         LV,$4,F(1,1)
         L(BU,8),E($6)+E(3,4)
E        DR(BU,24),(3,N4)
N4       SYN,4
F        SYN,E(1,0)
G        SYN(BU,16),E
P        SYN,Q
Q        SYN,P+5
R        SYN,Q*2
         LV,$1,P+Q+R
         L(BU,8),(A+B)*2-(C-A)/3
         L(BU,8),(7.5-3.2)*(A-B),-3
         L(BU,8),A/0+17/5
         L(BU,8),-17/5.0
         L(BU,8),(-17)/(2.0/1.0)
         L(BU,8),7.*2+.5-(3+0)
         L(BU,8),NOWHERE+$X2,1
         L(BU,8),NOWHERE2($4)
         L(BU,8),$+1.0
         L(BU,8),$L+3
         B,LATER+3
         LVS,$1,0,1,2,3
         LX,,A
         B,A(.5)3(.7,8)17
         L(BU,8),ALONGNAME1($3),N4*2
         B,THENAMETHATISLONGERTHANSIXTEEN
SYSYM    SYN,$X3
         LV,$2,1.0($1)
         LV,$2,1.0(SYSYM)
         LX,$1,INDEXED
INDEXED  SYN,A+2.0($9)
         LX,$1,INDEXED(3)
         LX,$1,1+2(3)(4)
Z1       DD(BU,64),1,2,3
Z2       DD(BU,FL),1,2,3
Z3       DD(BU,LATE2),1,2
Z4       XW,Z3,Z2
Z5       DR(BU,LATE2),(LATE2,2)
Z6       B,Z5
LATER    B,LATER
MULT     SYN,5
MULT     SYN,5
MULX     SYN,32.0($2)
MULX     SYN(BU,32),32.0
         B,MULX
         L(BU,8),3*$L+$L*2.5
         LV,$1,A(NOWH3)
         LV,$1,E(1,2,3,$X7)
         LV,$1,E(1,$X7)
         LV,$1,E(1,2,$X7)
W        DR(BU),(2,2)
         L(BU,8),W(1,1)
W2       SYN,W
         L(BU,8),W2(1,1)
         L(BU,8),A(.5)NOWH7
MUL2     B,A
MUL2     B,B
         B,MULT+MUL2
LATE2    SYN,N4+3
         L(BU,8),Z7,ZF
         L(BU,8),ZE,ZC
         L(BU,8),ZH
Z7       DD(BU,LATEF),5,6
Z8       DR(BU,12),(LATEF,2)
Z9       B,Z8
ZA       XW,Z9
ZB       DD(BU,3),7
ZC       L(BU,8),ZB
ZD       DD(BU,3),1
ZE       XW,ZC
ZG       DR(BU,3),(LATEF+5,1)
ZH       XW,ZG
         SLC,LATEX+5.32
ZF       B,ZF
         SLC,1000.0
Y1       B,ZC
Y2       B,ZF
LATEF    SYN,Y2-Y1
LATEX    SYN,Y1-900.0
         END,B
"""

# with an undefined subscript, whose value in the end is a bit address: the
# host stops there on message 71 (not written), the 7030 halts 206; and
# with an undefined field length
UNDEFINED = """W4       DD(BU,NOWH6),5
         L(BU,8),W4
W5       SYN(BU,NOWH6),NOWH6+E
         L(BU,8),W5
W3       DR(BU,8),(NOWH5,2)
         L(BU,8),W3(1,1)
         LV,$1,E(NOWH4,1)
         LV,$1,E(NOWH4,1,$X7)
         LV,$1,E(1,2,NOWH4)
         END,B
"""


def source(state):
    return SOURCE if state == "2b" else SOURCE.replace("         END,B\n", UNDEFINED)


def main():
    asm = L.Asm(DRIVER, "P2GO")
    for state, what in (("0", "Pass 1's table, Vcundf off: nothing entered"), ("1", "Pass 1's table: undefined symbols entered, no label valued"),
                        ("2a", "Pass 2a's table: counters stored, special symbols unvalued"),
                        ("2b", "the finished table, each expression at its unit's location")):
        bad, n, note = compare(L.deck_cards(source(state)), state, asm, suite)
        check(f"{what}: {n} expressions, the results, the table and the messages",
              bad[:6], [])
        print(f"INFO {note}")


if __name__ == "__main__":
    if sys.argv[1:]:
        wide(sorted(glob.glob(os.path.join(L.DECKS, "*.strap"))) if sys.argv[1] == "ALL"
             else [os.path.join(L.DECKS, a) for a in sys.argv[1:]])
    else:
        main()
        L.finish()
