#!/usr/bin/env python3
"""check_strap2_7030_p2_passes.py -- the 7030 STRAP II's UITER, Pass 2a and
Pass 2b (decks/strap2_7030_pass2.strap; C22-6729 pp.28-36, 135-144) against the
host's (strap2/pass2.py), phase by phase and unit by unit.

WHAT RUNS.  The host's Pass 1 reads the statements below, and
check_strap2_7030_p2_lib.py writes its symbol table and units as the 7030's
Pass 2 is to find them.  The deck is entered at UITER and stopped at the end
of a phase: the first UITER (at NPS2), Pass 2a (at INTIN's end of file), the
second UITER (at NPS3), Pass 2b (its own halt).  The host is run to the same
place.

COMPARED:
  the symbol table, bit for bit: the vle table (values, undefined and special
      symbols, dimension and high-low entries, in the order made) and the
      dictionary
  after 2a and 2b, each unit's location counter fields and error flags
  after 2b, what each unit put out, from the deck's binary stream: the
      location, the length and the bits, the gaps filled before it, a DR's
      size, an SLC's, END's and TLB's address
  after 2b, the punched cards, column by column (the cases are
      check_strap2_7030_p2_punch.py's)
  after 2b, the messages given, by unit and number (earlier, that the
      host's are among the deck's: the deck gives a unit's messages in Pass 2a
      when it is complete there)

WHERE THE HOST IS HELPED (the Host class; each is recorded in
docs/strap2_7030_pass2.md):
  the high-low candidates, which it keeps in a list, go in its table as H vles
  a bare immediate op, LI,5, is (BU,24,8) as p.140 says; the host stops on it
  an undefined symbol after a special symbol (the library's Table)
  an EXT of a DD: dd_b notes the DD as printed at location 0, where it is
      compiled, and _punch_unit then punches everything from 0 to the counter

MEASURED INJECTIONS, 2026-12-24, on the emulator, each into a copy of the
deck; control: all four checks pass.  The checks that failed (U UITER 1, 2a, I
Pass 2b on INSTR, D Pass 2b on DATA):
  1 undefined symbols a half word apart                  I
  2 UHL looks at no H entry                              I
  3 UITER passes special symbols by                      D
  4 a floating DR not rounded                            2a D
  5 an EXT's second unit moves the counter               2a D
  6 a half-word special symbol taken for a full          2a D
  7 an SLCR makes a high-low entry                       2a D
  8 message 91 not given                                 I
  9 an ambiguous op on a floating symbol made VFL        I
 10 the two's complement one too high                    I D
 11 a transmit's integer counts bits                     I
 12 LX's integer counts half words                       I
 13 a signed immediate's sign bit, byte sizes over 4     I
 14 a g.p. replaces the word                             I
 15 a gap filled with zeros, not NOPs                    D
 16 a DD(U) integer kept normalized                      I D
 17 a DD(B)'s sign always the byte's 8 bit               D
 18 a decimal digit stored in 4 bits whatever the byte   D
 19 the field length's g.p. on the first field only      D
 20 a lost fraction without (Fn) passes                  D
 21 an EXT's bits from I + 1                             D
 22 the flags on a defining statement left out           I
 23 a DDI's datum cut to its own field length            I
 24 a DDI's null field length left null                  I (the run stops)
None is caught by U alone: the first UITER has only SYNs to value, which
check_strap2_7030_p2_value.py covers.

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.  With arguments, on the
emulator only: PHASES DECKS, the phases a comma list or `all`, the decks named,
or ALL, or EVERY=n k (every nth deck from the kth).
"""
import glob
import os
import re
import sys

import check_strap2_7030_p2_lib as L
from check_strap2_7030_p2_lib import O, T, U, check

MODULE = "StretchStrap2x7030P2PassesTb"
STEPS = 20_000_000
DRIVER = "P2GO    SIC, S2LK\n        B, UITER\n        BEW, $\n"
# where a phase ends, and the routine the deck is stopped at
PHASES = {"uiter1": ("NPS2    LI(BU,1), 1\n", "NPS2    BEW, $\n        LI(BU,1), 1\n"),
          "2a": ("NGEOF   BZB, NP2IND, NPS2B\n",
                 "NGEOF   BZB, NP2IND, NPS2B\n        B, NGSTP\n"),
          "uiter2": ("NPS3    LI(BU,1), 0\n", "NPS3    BEW, $\n        LI(BU,1), 0\n"),
          "2b": None}
STOP2A = """NGSTP   SIC, NHLK
        B, NHILO
        BEW, $
"""


def asm_for(phase):
    edit = PHASES[phase]
    return L.Asm(DRIVER + (STOP2A if phase == "2a" else ""), "P2GO", [edit] if edit else [])


# ---- the host, with a hook --------------------------------------------------
class HiLo(list):
    """The host keeps the high-low candidates in a list; the 7030 in vles of ID
    H (p.13, Fig. 22), so each one is put in the host's table too."""

    def __init__(self, st):
        super().__init__()
        self.st = st

    def append(self, pair):
        absc, symc = pair
        t, m = self.st.t, self.st.mem
        v = t.auvtab
        m.put(v, 14, 70)
        m.put(v + 14, 6, 0o70)
        m.put(v + 20, 25, absc)
        m.put(v + 45, 25, symc)
        t.auvtab = v + 70
        super().append(pair)


class Host(L.Pass2):
    def __init__(self, p1):
        super().__init__(p1)
        self.hilo = HiLo(p1.st)
        self.out = {}

    def _establish(self, unit, e, dds, fields, explicit, final=True):
        """p.140 Box 5 rule 3: "If op is clearly variable field length and an
        immediate, it is compiled as (BU, 24, 8)."  The host gives 64 (OPEN for
        the host: it stops on LI,5)."""
        out, got = super()._establish(unit, e, dds, fields, explicit, final)
        if dds is None and out.immediate and got == ("BU", 0, 8) and \
                not (fields and fields[0].dds is not None):
            got = ("BU", 24, 8)
        return out, got

    def _punch_unit(self, unit, before):
        """What this unit put out: its printed record, and the bits from where
        the counter was to where it is."""
        pr = self.printed.get(unit)
        kind = pr[0] if pr else None
        name = self._entry(unit).name
        if name == "DDI":           # "it compiles no ... binary output"
            pr = kind = None
        if self.units.get(unit, U.ZIEXT2):
            kind = "EXT"            # compiled at 0, and a piece put out where
            lo = before             # the counter is
            self.printed.pop(unit, None)
        else:
            lo = min(before, pr[1]) if kind in ("INSTR", "NUM", "ALPHA") else before
        n = self.running - lo
        has = kind in ("INSTR", "NUM", "ALPHA", "EXT") or name == "CNOP"
        self.out[unit] = (pr, lo, self._image_bits(lo, n) if has and n > 0 else None,
                          n if has and n > 0 else 0)
        super()._punch_unit(unit, before)

    def upto(self, phase):
        self._punrel_scan()
        self.uiter(first=True)
        if phase == "uiter1":
            return self
        self.pass_a()
        self.punch.ncommon = len(self.comblocks)
        if phase == "2a":
            return self
        self.uiter(first=False)
        if phase == "uiter2":
            return self
        self.pass_b()
        return self


CODE = {1: "INSTR", 2: "GAP", 3: "NUM", 4: "ALPHA", 5: "DR", 6: "DRZ", 7: "SLC", 8: "END",
        9: "TLB", 10: "EXT"}


def cards_of(mem, lay):
    """The punched cards, 80 columns each, to the first blank or unwritten
    one (a card's column 1 is never blank, but a full card's may be: the words
    past CDP are cleared one card ahead and unwritten after that)."""
    out = []
    for a in range(lay.cards, lay.free - 14, 15):
        ws = [mem.get(a + k, 0) for k in range(15)]
        if ws[-1] == 0xAAAAAAAAAAAAAAAA and ws[0] == ws[-1]:
            break
        v = 0
        for w in ws:
            v = v << 64 | w
        out.append([v >> (12 * (79 - k)) & 0xFFF for k in range(80)])
    return out[:-1]             # the next one, cleared


def compare_cards(p2, mem, lay):
    if p2.punch.unwritten:
        return []
    want, got = p2.punch.images(), cards_of(mem, lay)
    for k, (g, w) in enumerate(zip(got, want)):
        if g != w:
            c = [i + 1 for i in range(80) if g[i] != w[i]]
            return [("card", k + 1, p2.punch.cards[k], "columns", c[:12],
                     [f"{g[i - 1]:03x}/{w[i - 1]:03x}" for i in c[:4]])]
    if len(got) != len(want):
        return [("cards", len(got), len(want))]
    return []


def stream(mem, lay):
    """The binary stream: {unit address: [(kind, location, length, bits)]}, to
    the first word that is no record's (zeros, or storage never written)."""
    out, a = {}, lay.stream
    while a < lay.stream_end and mem.get(a, 0) >> 32 & 255 in CODE:
        w, un = mem.get(a, 0), mem.get(a + 1, 0) >> 40
        at, kind, n = w >> 40, w >> 32 & 255, w & 0xFFFFFFFF
        a += 2
        bits = None
        if kind in (1, 2, 3, 4, 10):
            k = (n + 63) // 64
            bits = 0
            for j in range(k):
                bits = bits << 64 | mem.get(a + j, 0)
            bits >>= 64 * k - n
            a += k
        out.setdefault(un, []).append((CODE.get(kind, kind), at, n, bits))
    return out


def unit_out(recs):
    """The deck's records of a unit as the host's `out` has it."""
    kinds = [r for r in recs if r[0] != "GAP"]
    data = [r for r in recs if r[3] is not None and r[2]]
    return kinds, data


def compare_out(p2, h, mem, lay):
    bad = []
    got = stream(mem, lay)
    ext = None                      # an EXT: the host prints it for the first unit
    for hu, at in h.at.items():
        pr, lo, bits, n = p2.out[hu]
        if p2.units.get(hu, U.ZIEXT2):
            pr = p2.printed.get(ext)
        ext = hu
        recs = got.pop(at, [])
        kinds, data = unit_out(recs)
        kind = pr[0] if pr else None
        name = T.ENTRIES[p2.units.get(hu, U.ZIOPX)].name
        if kind in ("INSTR", "NUM", "ALPHA", "EXT") or (name == "CNOP" and n):
            g = 0
            for _k, a, m, b in data:            # the gap and the unit, in place
                sh = lo + n - a - m
                g |= b << sh if sh >= 0 else b >> -sh
            want = (kind, pr[1] if pr else None)
            have = (kinds[0][0], kinds[0][1]) if kinds else (None, None)
            if (g, want) != (bits or 0, have):
                bad.append((name, hex(at), want, have, hex(g), hex(bits or 0), n))
        elif kind == "DR":
            if [(k[1], k[2]) for k in kinds] != [(pr[1], pr[2])] or \
                    kinds[0][0] != name:
                bad.append((name, pr, kinds))
        elif kind in ("SLC",):
            if [(k[0], k[1]) for k in kinds] != [("SLC", pr[1])]:
                bad.append((name, pr, kinds))
        elif kind in ("END", "TLB"):
            w = (kind, pr[2] or 0, int(pr[2] is not None))
            if [k[:3] for k in kinds] != [w]:
                bad.append((name, pr, kinds))
        elif recs:
            bad.append((name, pr, recs))
    if got:
        bad.append(("records of no unit", list(got.items())[:2]))
    return bad


def compare_units(p2, h, mem, phase):
    """The units' location counters and error flags."""
    bad = []
    for hu, at in h.at.items():
        a = at // 64
        w1, w5 = mem.get(a + 1, 0), mem.get(a + 5, 0)
        u = p2.units
        name = T.ENTRIES[u.get(hu, U.ZIOPX)].name
        g = (O.field(w5, 25, 5),)
        w = (u.get(hu, U.ZIFLAGS),)
        if name != "SYN" and phase == "2a":
            g += (O.field(w1, 0, 25), O.field(w1, 32, 25))
            w += (u.get(hu, U.ZIADAB), u.get(hu, U.ZIADSY))
        elif name not in ("SYN", "DDI"):
            g += (O.field(w1, 0, 25),)
            w += (p2.location_2a(hu)[0],)
        if g != w:
            bad.append(("unit", name, hex(at), g, w))
    return bad


def messages(p2, h, n0):
    order = {u: k for k, u in enumerate(h.at)}
    return sorted((order.get(un, len(order)), n) for n, _t, un, _f in p2.msg.items[n0:])


def compare(cards, phase, asm, runner, lay=None):
    lay = lay or L.Layout()
    p1 = L.host_pass1(cards, lay, asm.word("AUVTAB"), asm.word("SYMCB"))
    h = L.Handoff(p1, lay, asm)
    words = h.words()
    n0 = len(p1.msg.items)
    p2 = Host(p1).upto(phase)
    hull = min(lay.vle, L.BUFFERS), lay.free - min(lay.vle, L.BUFFERS)
    mem, note = runner(asm, words, hull)
    if mem is None:
        return [("run", note)], h, note
    bad = L.table_diffs(p1.st, p1.val, mem, lay)[:4]
    if phase in ("2a", "2b"):
        bad += compare_units(p2, h, mem, phase)[:4]
    if phase == "2b":
        bad += compare_out(p2, h, mem, lay)[:6]
        bad += compare_cards(p2, mem, lay)
    got = sorted(L.message_list(mem, lay))
    want = messages(p2, h, n0)
    if phase == "2b" and got != want or phase != "2b" and not set(want) <= set(got):
        bad.append(("messages", got[:8], want[:8]))
    return bad, h, note


def emu(asm, words, hull):
    r, mem = L.run_emu(asm, words, [hull])
    errc = mem.get(asm.word("ERRC"), 0) >> 40
    if r.returncode or errc or not mem:
        return None, f"exit {r.returncode} ERRC {errc} " + \
            " ".join(ln for ln in r.stdout.splitlines() if "MEMDUMP" not in ln)[-200:] + \
            r.stderr[-120:]
    return mem, r.stderr.strip()[-60:]


def wide(names, phases):
    asms = {ph: asm_for(ph) for ph in phases}
    count = {}
    for path in names:
        cards = L.deck_cards(open(path).read())
        for ph in phases:
            try:
                try:
                    bad, h, _note = compare(cards, ph, asms[ph], emu)
                except (L.SymbolError, OverflowError):      # a longer deck
                    bad, h, _note = compare(cards, ph, asms[ph], emu, L.LongLayout())
                n = len(h.at)
            except Exception as x:              # noqa: BLE001
                import traceback
                tb = traceback.extract_tb(x.__traceback__)[-1]
                bad, n = [("host or harness", type(x).__name__, str(x)[:160], tb.name,
                           tb.lineno)], 0
            c = count.setdefault(ph, [0, 0, 0])
            c[0] += 1
            c[1] += n
            if bad:
                c[2] += 1
                print(os.path.basename(path), ph, n, len(bad), str(bad[:3])[:900], flush=True)
    for ph, (d, n, b) in count.items():
        print(f"INFO phase {ph}: {d} decks, {n} units, {b} decks with differences")


# ---- the suite's own statements ----------------------------------------------
# every INSERT routine, every dds and mode, the pseudo-ops of chart FD
INSTR = """
IODA     IOD,CARD,TOE
         SLC,256.0
START    LX,$1,X1+2
         SX,$2,X1($3)
         LV,$3,X1+1($4)
         LVI,$3,X1+1
         LCI,$4,-3
         V+IC,$5,3
         LVS,$1,0,1,15,$X7
         CB,$6,START
         CBR+,$6,START($1)
         BZAE,START($1)
         BB,X1+.7,START($1)
         BB,$L.3($2),-5
         B,START-1
         BE,$
         BEW,$
         SIC,X1
         R,X1($2)
         RCZ,5
         ,X1($3)
         T,$2,X1+10,X2+10($5)
         TI,7,X1+10,X2+10
         SWAP,4,X1,X2($1)
         RD,CHN,X2+1
         W,5($1),X2($2)
         CTL,CHN,3
         REL,CHN
         REW,CHN($3)
         LOC,CHN,X2
X1       XW,-X2-.3,3,X2,5
X2       XW,1024.0+1,-1,-2,7
         CW,X1,8,X2
         CW(CDSC),X1+.32,8,X2
         VF,-5
         VF,X1+.7
         CF,X1+1
         RF,5
IM       INDMK,$AE,$RZ,5,63,$XPO
IM2      INDMK,5,5
CHN      SYN,33
         E+I,5
         E+I,-1030
         SHF,X1+2.0
         E+(N),X1
         E+,X1($2)
         +(U),X1
         +,FLT
         +,FLU
         *(N),X1+1($3)
         SRT,X1
FLT      DD(N),1.5
BIN      DD(BU,64),1
DEC      DD(D,40,4),5
FLU      DD(U),3
         L,X1
         L,BIN,-3
         L,DEC,3($7)
         L,X1,2
         +(BU,12,3),X1+3,X1+127
         M-(D,16,4)(V+I),.16($2),64
         K(B,7),BIN(.5)3,(.8)-1
         LI,5
         LI(BU,12),-5
         LI(B,12,1),-5
         LI(B,12,3),-5($1)
         LI(D,8,4),-4
         LI(D,12),7
         LI(BU,24),X1
         LI(BU,40),131072
         +I(BU,8),X1+3
         KI(B,24,8),-9
         C0110,X1
         C0110,FLT
         C1001(BU,5,1),X1,60($3)
         CT0011I(BU,8),7
         L(P,DEC),X1
         L(P,FLT),X1
         L(BU,FL,BS),X1
         ST(BU,FL2),X1
FL       SYN,12
BS       SYN,FL/3
FL2      SYN,72
         L(BU,8,NINE),X1
NINE     SYN,9
         LI(D,8,4),-IDATA
IDATA    DDI(D,8,4),4
         LI,IDATA
IDB      DDI(BU),(16)13F
         +I,IDB
IDC      DDI(B,12,1),(8)77777
         LI,IDC,3
         B,START(.40)1
         LTRS,FLT
         ,NOWHERE
         LV,$1,NOWHERE+5($2)
         LV,$1,ELSE
A        SYN,C
C        SYN,A+5
D        SYN,C
         LV,$1,A+D
M1       LV,$1,M1
M1       LV,$2,M1
M2       SYN,7
M2       SYN,7
         LV,$1,M2
         LINK
         END,START
"""
DATA = """
         SLC,256.0
BIN      DD(BU,64),1,2,3
B1       DD(B,24,1),5,-5
B2       DD(B,24,4),-5S1,5S10
B3       DD(B,3,8),-5
B4       DD(BU,12,8),(F4)3.75,(F4)-1.0625,4095,4097
DEC      DD(D,40,4),-1234,99,0
DU       DD(DU,24,6),1234
D12      DD(D,64,4),123456789012
B60      DD(BU,64),1152921504606846977
DB       DD(D,8,4),12345
D45      DD(BU,12),3.5
N1       DD(N),1.5,-2.25E3,0,1E-20,7X12,5S3,-1S4
U1       DD(U),3,-3,(F21)1.5,1.5,1E20,3X7,(F9)1.5X2
GP       DD(BU,24),1(.5)3,2(.7)1(.23)-1
G2       DD(BU,12(.2)7),1,2
G3       DD(BU,24,8(.3)1),1
         DD(N),1.0
HALF     DD(BU,3),1
         CNOP
HALF2    DD(BU,3),1
         B,HALF
HALF3    DD(BU,35),1
XW1      XW,HALF
         DD(BU,1),1
VF1      VF,1
         CNOP
AL       (AQ)DD(BU),ABC 123Q
A2       (IQS*)DD(BU,8,8),ABC,DEF*
A3       (CC/)DD(BU,12,12),B 9$/
A4       (AQ)DD(BU,,6),ABCQ
A5       (AQ)DD(BU,,BSS),ABCDQ
A6       (AQ)DD(BU,,BSL),ABCQ
BSS      SYN,6
RES      DR(N),3
RES2     DR(BU,12),(3,RD2)
RES3     DRZ(BU,8),7
RES6     DR(BU),2
A7       (CC/)DD(BU,12,TWLV),AB/
TWLV     SYN,12
RES4     DR(BU,RD2),(RD2,2)
RD2      SYN,5
RES0     DR(N),0
EMPTY    B,RES0
         EXT(28,31)
         XW,5,9,3,1
E1       EXT(0,,18)
         B,EMPTY
         EXT,(,17,6)
         DD(BU,24),(8)12345670
         EXT(0,3)
         PRNS
         EXT(2,40)
         (AQ)DD(BU),ABCDEFQ
EE       DD(BU,8),1
LAT      DD(BU,LLEN),1,2
L2       B,LAT
L3       XW,L2
L4       (AQ)DD(BU,,LBS),ABCQ
L5       DR(BU,3),(LLEN,3)
L6       XW,L5,L4
LD       L(BU,LLEN,LBS),L6
         SLC,LOWER
LOWX     B,LAT
         TLB,LOWX
         TLB
         SLCR,3000.0
RELX     B,RELX
         SLC,2000.0
Y1       B,L3
Y2       B,L6
Y3       L(BU,8),SZ(1,1),3
LLEN     SYN,(Y3-Y2)/.4
LBS      SYN,LLEN-2
BSL      SYN,LBS
LOWER    SYN,Y1-1000.0
SZ       DR(BU,8),(4,LLEN)
TOP      SYN,SZ(3,6)
         LV,$1,TOP(1,1)
         LV,$1,TOP
         SPNUS
         PRNTALL
         PRNID,HELLO
         END
"""


def suite(asm, words, hull):
    ok, mem, r = L.run_suite(asm, words, *hull, MODULE, steps=STEPS)
    m = re.search(r"cycles = (\d+)|(\d+) instructions", r.stdout + r.stderr)
    if not ok:
        return None, "\n".join([ln for ln in (r.stdout + r.stderr).splitlines()
                                if "MEMDUMP" not in ln][-8:])
    return mem, m.group(0) if m else "?"


SMALL = dict(vle=1800, names=250, units=5000, stack=600, msgs=60, stream=1500, cards=90)
RUNS = [("uiter1", "DATA"), ("2a", "DATA"), ("2b", "INSTR"), ("2b", "DATA")]


def main():
    what = {"uiter1": "UITER after Pass 1", "2a": "Pass 2a", "2b": "Pass 2b"}
    for ph, name in RUNS:
        bad, h, note = compare(L.deck_cards(globals()[name]), ph, asm_for(ph), suite,
                               L.Layout(**SMALL))
        check(f"{what[ph]}, the {name} statements ({len(h.at)} units): the symbol table"
              + {"uiter1": "", "2a": ", the units' counters and flags"}.get(
                  ph, ", the units' counters and flags, the binary and the messages"), bad, [])
        print(f"INFO {note}")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        ph = list(PHASES) if sys.argv[1] == "all" else sys.argv[1].split(",")
        ns = sys.argv[2:]
        if ns[0] == "ALL":
            ns = sorted(glob.glob(os.path.join(L.DECKS, "*.strap")))
        elif ns[0].startswith("EVERY="):
            ns = sorted(glob.glob(os.path.join(L.DECKS, "*.strap")))[int(ns[1]):
                                                                    :int(ns[0][6:])]
        else:
            ns = [os.path.join(L.DECKS, a) for a in ns]
        wide(ns, ph)
    else:
        main()
        L.finish()
