#!/usr/bin/env python3
"""check_strap2_7030_join.py -- the whole STRAP II on the 7030: IQS cards in,
binary cards out, with no pass of the host's between (docs/strap2_7030.md).

The deck is strap/strap2/join7030.py's joined text: SIC,S2LK; B,STRAP2 runs
Pass 1, UITER, Pass 2a, UITER and Pass 2b on Pass 1's own units and table.

  1. C22-6678-1 printed p.48 (decks/mcpref_example2.strap): the words on the
     binary cards the 7030 punched, read back as a loader reads them
     (check_strap2_punch.py's decode_and_load, C28-6129 pp.22-23), against
     THE MACHINE CODE IBM PRINTED, 60 rows, and its nine symbols in the
     7030's own symbol table.  Its line 5 (LVE,,CW+1.0) is pinned there: the
     page prints 80 where every other print of an LVE gives B0.
  2. That deck and the statements of SUITE: every column of every card the host
     punches from the same source, the units' error flags, and the messages by
     unit and number.

MEASURED INJECTIONS, 2026-12-24, on the emulator (join7030.py's STRAP2_PASS1 and
STRAP2_PASS2 name a changed copy).  P p.48's checks, D its cards against the
host's, V VALUES, I INSTR, A DATA, B BADOP:
  1 MJFLD: a dds's g.p. not seen                          A
  2 MJFLD: bit style not told (message 38)                V
  3 MJFLD: the bits left out of the value                 V
  4 MSVEQ: never equal by value                           V
  5 MSVEQ: always equal                                   V
  6 MSVEQ: SYMCB not put back                             V
  7 MQDD: a DDI not marked (Ziotpt.28)                    V I
  8 the end's control word taken for a unit               P D V I A B
  9 DECODE's Box 1 in Pass 2a too                         V
 10 a DR's if-evaluated bit not passed                    P D V A
 11 UITER does not pass $00 by                            D V I A B
 12 a CC character with a symbolic byte size as 8 bits    A
 13 a P-mode dds not seen                                 I
 14 Pass 2 does not count the units                       I A
 15 MSG1T: a message given again in 2b                    V
 16 P2UN not set                                          P D V I A B
The control cards and Pass 2a's unknown lengths, C CONTROL, L LATER, U PUNSYM:
 17 NLIM: n2 not its own                                  D V I A C
 18 CORIG: the lowest origin not kept                     D V I A C
 19 NMCP: a missing exit punched as zeros                 C
 20 NMCP: the reference number not Zilpms                 I C
 21 NMCP: a REEL numbered                                 C
 22 PTCNV: 71 columns                                     I C
 23 NADR: an unknown field length's expression not kept   L
 24 PUNSYM passed over                                    U
Relocation, X RELOC1, Y RELOC2, T CHITRAN's T1:
 25 PASS1: PUNREL not noticed                             X Y T
 26 VALUE: a SYN of a label not counted                   Y
 27 VALUE: a DDI or a fixed SYN counted                   Y
 28 VALUE: the region of $ not kept                       Y
 29 NSTCT: a label's region not stored                    X Y
 30 NRELF: a refill field taken as an address             X Y
 31 NRELF: a field of two symbols relocated               Y
 32 RICOD: a common's number one bit wide                 Y
 33 PURI4: rounding kept at an instruction card's start   Y
 34 a data card of 736 bits                               Y
 35 no loading base                                       X Y
 36 blank common's data punched                           Y
 37 blank common's DR punched                             X Y
 38 GRADD: a tenth name on a card                         Y
 39 PUSLC: the common not left                            Y
 40 GRFLD: a size not rounded up                          Y
 41 PUEND: a branch card in PUNREL mode                   Y T
Not caught: an instruction card of 756 bits and relocation bits refused (no card
here comes to just that); $10 not kept around VALUE in Pass 1 (nothing of MAIN's is in it
there); an op with no fill chain sent to INSERT (it has no field to insert); the
stream not put back a unit (only a deck of over 1,000 words of binary fills it: ALL
has them).

RUN.  Without arguments, by run_program.sh (stretch/emu/with_emu.sh
check_strap2_7030_join.py for the emulator).  With ALL or deck names, on the
emulator's binary itself: every deck, the counts and the classes of failure;
FORTRAN, the text of every unit the FORTRAN compiler emits (on the disk);
DISK=n before them puts the input, the units and the cards on the disk, with unit
buffers of n arcs (check_strap2_7030_disk.py has the suite's disk run and the
self-hosting).
"""
import collections
import contextlib
import glob
import io
import os
import re
import subprocess
import sys
import tempfile

import check_strap2_7030_p2_lib as L
import check_strap2_7030_p2_passes as P
from check_strap2_7030 import iqs_words
from check_strap2_7030_p2_lib import BitMem, check, deck_cards, strap_asm
from check_strap2_punch import decode_and_load
import cards as hollerith
from strap2 import join7030 as J
from strap2 import unit as U
from strap2.a8 import A8

MODULE = "StretchStrap2x7030JoinTb"
# word addresses: the card file, under the tables; the input, the vle table,
# the dictionary, the units
PUNCH, PUNCHL = 23600, 32600
CARDS, VLEA, DICTA, DICTL, UNITA, UNITL = 34200, 48500, 60000, 62050, 62100, 98300
AREAS = dict(IUFWA="UNITA", IUFLM="UNITL", ISYMBA="DICTA", ISYMLM="DICTL", IVLEA="VLEA",
             CDST="PUNCH", CDLIM="PUNCHL")
# messages of Pass 1 the host does not give (check_strap2_7030_pass1.py's pins)
PINNED = {41, 46, 58, 59, 111}


def driver(at, snap=()):
    """SIC,S2LK; B,STRAP2 on the areas `at`.  `snap`: cells copied to SNAPS at
    the end, so that one short dump of a suite's run holds everything."""
    rows = ["START   SYN, $"]
    for cell in AREAS:
        rows += [f"        LV, $9, K{cell}", f"        SV, $9, {cell}"]
    rows += ["        SIC, S2LK", "        B, STRAP2", "        LI(BU,24), 1",
             "        ST(BU,24), DONE"]
    for k, (c, j) in enumerate(snap):
        rows += [f"        L(BU,64), {c}+{j}.0", f"        ST(BU,64), {SNAPS + k}.0"]
    rows += ["        BEW, $", "        CNOP", "DONE    DD(BU,64), 0"]
    rows += [f"K{c}".ljust(8) + f"XW, {at[a]}, 0, 0" for c, a in AREAS.items()]
    return "\n".join(rows) + "\n"


def pad(cards):
    return [c.upper().ljust(80)[:80] for c in cards]


class Image:
    def __init__(self, text):
        prog = strap_asm.assemble(text, strap_asm.DEFAULT_ORIGIN_BITS)
        self.words, self.syms, self.start = dict(prog.words), prog.symtab, prog.end_pc

    def word(self, n):
        return self.syms[n] // 64


def wide_image():
    at = {n: f"{globals()[n]}.0" for n in ("UNITA", "UNITL", "DICTA", "DICTL", "VLEA", "PUNCH",
                                           "PUNCHL")}
    img = Image(J.joined(driver(at), end="START"))
    top = max(a for a in img.words if a < 0o77570)
    assert top < PUNCH, f"the deck ends at {top}"
    return img


def on_emulator(img, cards, cap=2_000_000_000, timeout=600, dumps=None):
    assert CARDS + 10 * len(cards) <= VLEA, "more cards than the area holds"
    w = dict(img.words)
    for i, c in enumerate(cards):
        for j, v in enumerate(iqs_words(c)):
            w[CARDS + 10 * i + j] = v
    w[img.word("INX")] = CARDS << 46 | len(cards) << 18
    text = [f"word {a} {v & L.M64:x}" for a, v in w.items()]
    text += [f"start {img.start}", f"cap {cap}"]
    text += [f"dump {a} {n}" for a, n in dumps or [(1024, PUNCHL - 1024), (VLEA, UNITL - VLEA)]]
    r = subprocess.run([os.environ.get("STRETCH_EMU") or L.EMU], input="\n".join(text) + "\n",
                       capture_output=True, text=True, timeout=timeout)
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", r.stdout)}
    n = re.search(r"(\d+) instructions", r.stderr)
    return mem, int(n.group(1)) if n else 0, \
        " ".join(ln for ln in r.stdout.splitlines() if "MEMDUMP" not in ln)[-200:]


# ---- the run with its files on the disk ------------------------------------------
# COMREC words 8, 10, 11 and 12 (C22-6729 pp.9-10): the first arcs, and unit 11
ARC = 512
INARC, OUTARC, FILE1, FILE2 = 1, 600, 4000, 2500
# (for buffers of six arcs or fewer)
DISK = dict(VLEA=34000, DICTA=58600, DICTL=62900, UNITA=62900, UNITL=72116, PUNCH=1, PUNCHL=1)


def disk_text(arcs, at, snap=()):
    """The joined deck and a driver for the areas `at`, the unit buffers `arcs`
    arcs each."""
    text = J.joined(driver({k: f"{v}.0" for k, v in at.items()}, snap), end="START")
    return text.replace("IBSAR   XW, 8.0, 0, 0\n", f"IBSAR   XW, {arcs}.0, 0, 0\n", 1)


def comrec(img):
    """COMREC in the image, as the pre-processor leaves it (p.8)."""
    c = img.word("COMREC")
    img.words[c + 8] = INARC << 46 | 5 << 36 | 11 << 32
    img.words[c + 10] = OUTARC << 46 | 6 << 36 | 11 << 32
    img.words[c + 11], img.words[c + 12] = FILE1 << 46, FILE2 << 46
    return img


def disk_image(arcs):
    """For on_disk: the files on the disk, the areas of DISK."""
    img = Image(disk_text(arcs, DISK))
    assert max(a for a in img.words if a < 0o77570) < 0o77570 - 1
    return comrec(img)


def input_arcs(cards):
    """The input file: arcs of 51 IQS cards after an index word and a dummy one."""
    out, blocks = [], [cards[i:i + 51] for i in range(0, len(cards), 51)] or [[]]
    for k, b in enumerate(blocks):
        w = [(INARC + k + 1) << 46 | (k + 1 == len(blocks)) << 38 | 1 << 37 | len(b) << 18, 0]
        w += [v for c in b for v in iqs_words(c)]
        out += w + [0] * (ARC - len(w))
    return out


def input_disk(cards):
    return bytes(8 * ARC * INARC) + b"".join(v.to_bytes(8, "big") for v in input_arcs(cards))


def disk_reader(b):
    """The words of an arc of the saved disk."""
    return lambda arc: [int.from_bytes(b[i:i + 8], "big")
                        for i in range(8 * ARC * arc, 8 * ARC * (arc + 1), 8)]


def on_disk(img, cards, cap=20_000_000_000, timeout=600, dumps=None):
    """(memory, instructions, the emulator's line, the disk after the run)"""
    with tempfile.TemporaryDirectory() as tmp:
        d0, d1 = os.path.join(tmp, "in.disk"), os.path.join(tmp, "out.disk")
        with open(d0, "wb") as fh:
            fh.write(input_disk(cards))
        text = [f"word {a} {v & L.M64:x}" for a, v in img.words.items()]
        text += ["host", f"start {img.start}", f"cap {cap}"]
        text += [f"dump {a} {n}" for a, n in dumps or
                 [(1024, 0o77570 - 1024), (DISK["VLEA"], DISK["UNITA"] - DISK["VLEA"])]]
        env = dict(os.environ, STRETCH_DISK=d0, STRETCH_DISK_SAVE=d1)
        r = subprocess.run([os.environ.get("STRETCH_EMU") or L.EMU], input="\n".join(text) + "\n",
                           capture_output=True, text=True, timeout=timeout, env=env)
        mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", r.stdout)}
        with open(d1, "rb") as fh:
            disk = disk_reader(fh.read())
    n = re.search(r"(\d+) instructions", r.stderr)
    return mem, int(n.group(1)) if n else 0, \
        " ".join(ln for ln in r.stdout.splitlines() if "MEMDUMP" not in ln)[-200:], disk


def cards_on_disk(disk):
    """The binary file by its index words (p.10); each arc's own is checked."""
    out, arc = [], OUTARC
    while True:
        w = disk(arc)
        n = w[0] >> 18 & 0x3FFFF
        # bits 20, "binary code", 24, "binary output", and 25 in the last only
        assert (w[0] >> 36 & 0x3FF) in (0x88, 0x8C) and w[1] == 0 and n <= 34, hex(w[0])
        for k in range(n):
            v = 0
            for x in w[2 + 15 * k:17 + 15 * k]:
                v = v << 64 | x
            out.append([v >> (12 * (79 - c)) & 0xFFF for c in range(80)])
        if w[0] >> 38 & 1:
            return out
        arc = w[0] >> 46


# ---- what a run left ----------------------------------------------------------
def cards_out(img, mem):
    out = []
    a, end = mem[img.word("CDST")] >> 46, mem[img.word("CDP")] >> 46
    while a < end:
        v = 0
        for k in range(15):
            v = v << 64 | mem.get(a + k, 0)
        out.append([v >> (12 * (79 - k)) & 0xFFF for k in range(80)])
        a += 15
    return out


def messages_out(img, mem):
    bm = BitMem()
    bm.words = mem
    p, end = img.syms["ERRL"] + 32, mem[img.word("ERRFWA")] >> 40
    out = []
    while p < end:
        out.append((bm.get(p, 20), bm.get(p + 24, 8)))
        p += 32
    return sorted(out), mem[img.word("ERRL")] >> 40


def flags_out(img, mem):
    """The units' error flags (Fig. 20: ZIFLAGS, UNDEF QUEST MULTI PSEUDO CONTAG),
    a unit after the other from P2UN by the control words."""
    a = mem[img.word("P2UN")] >> 46
    while a in mem and not mem[a] >> 37 & 1:
        yield mem[a + 5] >> 34 & 31
        a = mem[a] & 0x3FFFF


def host(cards):
    """The host's two passes on the same cards; (Pass 2, its messages)."""
    p1 = L.host_pass1(cards, L.Layout(units=1 << 20, names=6000, vle=60000), 100, 200)
    p2 = P.Host(p1).upto("2b")
    order = {u: k for k, u in enumerate(p1.units.intin())}
    return p2, sorted((order.get(u, len(order)), n) for n, _t, u, _f in p2.msg.items)


def differences(img, mem, cards, disk=None):
    """[(class, detail)]; [] when the cards, the units' flags (in core only) and
    the messages are the host's."""
    if not mem:
        return [("the emulator", "no memory")]
    errc = mem.get(img.word("ERRC"), 0) >> 40
    if errc:
        return [(f"halt {errc}", "")]
    if mem.get(img.word("DONE"), 0) >> 40 != 1:
        return [("not finished", "")]
    p2, want = host(cards)
    if p2.punch.unwritten:
        return [("host: " + str(p2.punch.unwritten)[:50], "")]
    bad = []
    got, exp = cards_on_disk(disk) if disk else cards_out(img, mem), p2.punch.deck_images()
    for k, (g, w) in enumerate(zip(got, exp)):
        if g != w:
            c = [i + 1 for i in range(80) if g[i] != w[i]]
            bad.append(("cards differ", (k + 1, len(exp), c[:10])))
            break
    if len(got) != len(exp):
        bad.append(("count of cards", (len(got), len(exp))))
    flags = [] if disk else [(k, g, p2.units.get(u, U.ZIFLAGS)) for k, (u, g) in
             enumerate(zip(p2.units.intin(), flags_out(img, mem)))]
    flags = [f for f in flags if f[1] != f[2]]
    if flags:
        bad.append(("units' flags", (len(flags), flags[:5])))
    ms, lost = messages_out(img, mem)
    drop = [m for m in ms if m[1] not in PINNED]
    if lost or drop != [m for m in want if m[1] not in PINNED]:
        a, b = collections.Counter(drop), collections.Counter(want)
        bad.append(("messages", (lost, list((a - b).items())[:6], list((b - a).items())[:6])))
    return bad


# ---- the suite's runs ----------------------------------------------------------
# one dump: the cells, the cards punched, the vle table, the dictionary, the units
SNAPS = 34200
SMALL = dict(PUNCH=34300, PUNCHL=35200, VLEA=35200, DICTA=37200, DICTL=37500, UNITA=37500,
             UNITL=50000)
SDUMP = 34200, 7300
SCARDS = 50000
CELLS = [("DONE", 1), ("ERRC", 1), ("CDST", 1), ("CDP", 1), ("P2UN", 1), ("UNITC", 1), ("AUVTAB", 1),
         ("SYMCB", 4), ("ERRFWA", 1), ("ERRL", 60)]
CELLS = [(c, j) for c, n in CELLS for j in range(n)]
# what VALUE decides in Pass 1: a dds field from a SYN, one in bit style (38),
# one over 64 (36), one with a g.p.; MULTI Box 13 (p.127) on values written
# differently, equal and not; DR's, a DDI; an op with no address field
VALUES = """
A        SYN,32.0
FL       SYN,48
B        SYN(BU,32),32.0
BF       SYN,.12
Q        SYN,5
A        SYN(BU,32),40.0-8.0
Q        SYN,2+3
Q2       SYN,7
Q2       SYN,3+3
         L(BU,FL,Q),A
         L(BU,BF),A
         L(BU,FL+30),A
         L(BU,FL(.5)1),A
         L(BU),Q2
Q3       SYN,48
Q3       SYN,FL
         L(BU,8)
         ST(BU,FLL),LATE
         SLC,100.0
N        DR(BU,FL),(3,Q)
         DR(N),2
W        L,N(1,1)
         NOP
         B,$+1
D1       DDI(BU),5
L        L(BU,D1),W
LATE     BEW,$
FLL      SYN,72
         END,W
"""
# an illegal op is SIC,$15; BE,0 (C22-6729 p.22: the host leaves it out)
BADOP = """
         SLC,100.0
         BADOP,5
         B,$
         END
"""

# NMCP's cards (C22-6729 pp.147-148): GO and LIM; IODs with an exit, without one
# (columns 67-72 blank), and one after code; a REEL
CONTROL = """
BRON      IOD,TAPE,EXIT,,,ODD,HD,CSAVE
BLONGNAMEIOD,DISK,EXIT
BBZ       IOD,PRINTER
B         REEL,ABC,DEF
          SLC,64.
 EXIT     B,0
          B,Q
BEXITA    IOD,TAPE,EXIT+1.32
          B,EXIT
          END,0
"""
# lengths not known in Pass 2a (p.34), then an undefined symbol (p.48: ADDORD on
# the table ADDUNO left unordered), and a bare immediate op (p.140: BU,24,8)
LATER = """
         SLC,100.0
         B,X1
X1       DR(BU,FL),(3,N)
         B,X2
X2       DR(BU,FL,BS),N
X3       DR(BU,8,BS),3
         B,X3
Y        DR(BU,FL),2
         B,Y
Z        DD(BU,FL),1,2
         B,NOWHERE
IMM      LI,5
FL       SYN,(Q-P)/.4
BS       SYN,(Q-P)/.8
N        SYN,(Q-P)/.32
         SLC,200.0
P        B,$
Q        B,$
         END,P
"""
CONTROLC = ["B        TYPE,GO", "B        LIM,000100,000103",
            "BRON      IOD,TAPE,EXIT,,,ODD,HD,CSAVE".ljust(62) + "0001000100",
            "BLONGNAMEIOD,DISK,EXIT".ljust(62) + "0002000100",
            "BBZ       IOD,PRINTER".ljust(62) + "0003", "B         REEL,ABC,DEF"]
CARD = {c: hollerith.column_bits(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789, "}
# by hand: f.l. 8, b.s. 4, N 1; a B takes 32 bits at a half word
LATERV = {"X1": 6432, "X2": 6496, "X3": 6504, "Y": 6560, "Z": 6624, "IMM": 6688, "P": 12800}


# PUNREL's cards (C22-6729 pp.183-188): p.184's example, its (n)s as DR's; then
# two named commons with data (p.186's example), references to them and to blank
# common from an address, a second address and a refill field; a VF, whose 25
# bits put rounding inside a card; a SYN of a label; two location counter symbols
# in a field (123); an SLC that leaves a common; ORIGIN; more than nine ENTERs
RELOC1 = """
         PUNFPC,LAST,COMLAST
KRUM     ENTER,START
         PUNCDC
BLOCK1   COMBLOCK,100
         PUNREL
         SLC,0.0
         DD(BU),1.0
INPUT    (A*)DD(BU,64,8),INPUT   *
XSAV     DR(BU),(15)
START    TI,15,$X1,XSAV
         SIC,$X15
         B,INPUT
         ,A;,A
         ,B;,B
         LX,$X14,XW1
         SIC,$X15;B,$MCP
         ,$EOJ
A        DR(N),(10)
XW1      XW,A,10,XW1
LAST     SYN,$
         SLCRCOM
B        DR(N),(10)
COMLAST  DR(N),0
         SLCRCOM,BLOCK1
C        DR(N),(100)
         FEND
"""
RELOC2 = """
         PUNFPC,LAST,3.32
""" + "".join(f"E{k:<8d}ENTER,L{k % 3}\n" for k in range(11)) + """         ENTER,5
         PUNCDC
BL1      COMBLOCK,5
BL2      COMBLOCK,25.1
BL3      COMBLOCK,7
         PUNREL
L0       L(BU,8),JOE+1.3($2)
L1       XW,JACK,7,JIM
         XW,JIM,,L0
L2       BB,JOE,L1
         VF,JACK
         LV,$3,L2+$-L0
         LV,$3,LS
         LV,$3,FIXED
         LV,$3,FIVE
         LV,$3,DEF
         LV,$3,MID
         LV,$3,LB
         T,$2,JACK,JOE
         CNOP
         LVI,$2,BL2
         DD(BU,60),1,2,3,4,5,6,7,8,9,10,11,12,13,14,15
""" + "".join(f"         LV,${k % 5 + 1},JOE+{k}.0\n         B,L{k % 3}\n" for k in range(30)) + "         LV,$1,JOE\n" * 40 + "         NOP\n" * 30 + """
         DRZ(N),3
         L(BU),JACK
LS       SYN,L1+1.0
FIXED    SYN,L2-L1
FIVE     SYN,5
DEF      DDI(BU),6
         ORIGIN,64.0
LAST     SYN,$
         SLCRCOM
JIM      DR(BU),32
LB       DD(BU),1
         SLCRCOM,BL1
JOE      DD(N),5,10,15,20,25
MID      SYN,$
         SLCRCOM,BL2
JACK     DRZ(N),4
         DD(BU,8),7
         SLC,300.0
         B,L0
         END
"""


def fortran_units():
    """[(name, cards)]: the STRAP II text the compiler (strap/fortran4) emits for
    every program unit of decks/fortran it compiles."""
    import fortran4
    out = []
    for path in sorted(glob.glob(os.path.join(L.DECKS, "fortran", "*.cards"))):
        with open(path) as fh:
            lines = [ln.rstrip("\n") for ln in fh]
        try:
            units = fortran4.compile_deck(lines)
        except fortran4.common.CompileError as x:
            print(f"INFO {os.path.basename(path)} is not compiled: {x}")
            continue
        out += [(f"{os.path.basename(path)[:-6]} {u.name}", pad(deck_cards(u.strap))) for u in units]
    return out


def source_cards(name):
    if name == "T1":                    # CHITRAN's subprogram T1
        return dict(fortran_units())["ad0646577_chitran T1"]
    if name == "CONTROL":               # cards as punched, column 1 the first
        return pad(CONTROL.strip("\n").split("\n"))
    return pad(deck_cards(source(name)))


def source(name):
    if name in ("INSTR", "DATA"):       # check_strap2_7030_p2_passes.py's, but for a
        text = getattr(P, name)         # byte size over 8, which the host will not punch
        return text.replace("L(BU,8,NINE)", "L(BU,8,BS)")
    if name in globals():
        return globals()[name]
    return open(os.path.join(L.DECKS, name + ".strap")).read()


# a route not written halts with its code: PUNSYM's symbol cards, 227
PUNSYM = """
A        B,$
         PUNSYM,A
         END
"""
SUITE = ["mcpref_example2", "VALUES", "INSTR", "DATA", "CONTROL", "LATER", "RELOC1", "RELOC2", "T1", "BADOP", "PUNSYM"]


def suite_run(cards, module, steps=200_000_000):   # clocks on the model
    text = J.joined(driver({k: f"{v}.0" for k, v in SMALL.items()}, CELLS), end="START")
    text = text.replace("INX     XW, INB, 0, 0\n", f"INX     XW, {SCARDS}.0, {len(cards)}, 0\n", 1)
    img = Image(text)
    head, _sep, end = text.rpartition("\n        END")
    rows = [f"        SLC, {SCARDS}.0"]
    rows += [f"        DD(BU,64), (16){w:016X}" for c in cards for w in iqs_words(c)]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, module + ".strap")
        with open(path, "w") as fh:
            fh.write(head + "\n" + "\n".join(rows) + "\n        END" + end)
        r = subprocess.run([os.path.join(L.HERE, "run_program.sh"), path, module,
                            f"DUMP={SDUMP[0]},{SDUMP[1]}", f"STEPS={steps}", f"CYCLES<={steps}",
                            f"FASTLOAD={os.path.join(tmp, module + '.hex')}",
                            f"ERRC:{img.word('ERRC')}=0x0"],
                           capture_output=True, text=True, cwd=L.HERE)
    for name in (module + ".bsv", module + "_sim", module + "_sim.so"):
        if os.path.exists(os.path.join(L.BSV, name)):
            os.remove(os.path.join(L.BSV, name))
    mem = {int(a): int(v, 16) for a, v in re.findall(r"MEMDUMP (\d+) ([0-9a-f]+)", r.stdout)}
    for k, (c, j) in enumerate(CELLS):
        if SNAPS + k in mem:
            mem[img.word(c) + j] = mem[SNAPS + k]
    return img, mem, r


class Loaded:
    """The words on the cards, as listing_oracle.py reads a program, and the
    7030's own symbol table: a name of the dictionary, its value."""

    def __init__(self, img, mem, cards=None):
        bits, self.branch, self.bad = decode_and_load(cards or cards_out(img, mem))
        self.words, self.symtab, self.end_pc = {}, collections.defaultdict(lambda: -1), None
        for a, b in bits.items():
            self.words[a >> 6] = self.words.get(a >> 6, 0) | b << (63 - (a & 63))
        bm = BitMem()
        bm.words = mem
        cb = img.syms["SYMCB"]
        letter = {v: k for k, v in A8.items()}
        e, last = bm.get(cb + 128, 24), bm.get(cb + 160, 24)
        while e < last:                     # the last is $00
            arg = [bm.get(e + 2 + 8 * k, 8) for k in range(8)]
            v = bm.get(e + 66, 25)
            f = v + 32 + 8 * bm.get(v + 20, 12)
            name = "".join(letter.get(c, "?") for c in arg if c)
            self.symtab[name] = L.fget(bm, f, "ZVALB") + L.fget(bm, f, "ZVALI")
            e += 96


def printed(img, mem, cards=None):
    """p.48's rows and symbols against what the 7030 punched."""
    with contextlib.redirect_stdout(io.StringIO()):
        import verify_mcpref_example2_listing as V
        from listing_oracle import check_rows, render
    prog = Loaded(img, mem, cards)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        n = check_rows(prog, V.ROWS, V.SYMBOLS, label="p.48 ")
    bad = [ln for ln in out.getvalue().splitlines() if not ln.startswith("PASS")]
    check(f"C22-6678-1 p.48: IBM's {len(V.ROWS)} printed rows of machine code, off the cards the "
          "7030 punched, and nine symbols", (n, bad[:4]), (0, []))
    check("p.48 line 5, LVE,,CW+1.0: B0, where the page prints 80 (pinned)",
          render(prog, "000042.00", "000055.01 80"), "000055.01 B0")
    check("p.48: the cards' sequence numbers and check sums", prog.bad, [])
    check("p.48: the branch card goes to START", prog.branch, prog.symtab["START"])


def main():
    for k, name in enumerate(SUITE):
        cards = source_cards(name)
        img, mem, r = suite_run(cards, f"{MODULE}{k}")
        if name == "PUNSYM":
            m = re.search(r"ERRC = \d+ \(0x([0-9a-f]+)\)", r.stdout)
            check("PUNSYM halts 227", int(m.group(1), 16) >> 40 if m else r.stdout[-300:], 227)
            continue
        if r.returncode or "step cap" in r.stdout or not mem:
            check(f"{name}: the run", (r.stdout + r.stderr)[-600:], "ok")
            continue
        if not k:
            printed(img, mem)
        if name == "BADOP":
            got = Loaded(img, mem).words
            want = strap_asm.assemble("        SLC, 100.0\n        SIC, $15\n        BE, 0\n"
                                      "        END\n", strap_asm.DEFAULT_ORIGIN_BITS).words
            check("an illegal op: SIC,$15; BE,0 punched, and message 1",
                  (f"{got.get(100, 0):016X}", messages_out(img, mem)[0]),
                  (f"{want[100]:016X}", [(1, 1)]))
            continue
        if name == "CONTROL":
            text = {v: c for c, v in CARD.items()}
            got = ["".join(text.get(v, "?") for v in c).rstrip() for c in cards_out(img, mem)[:6]]
            check("NMCP: B TYPE,GO; LIM; the IODs with their reference numbers, exits or blanks; "
                  "the REEL", got, CONTROLC)
        if name == "LATER":
            got = Loaded(img, mem)
            check("a DR and a DD of a length not known in Pass 2a: the symbols after them",
                  {k: got.symtab[k] for k in LATERV}, LATERV)
            check("LI,5 is (BU,24,8): field length 24, byte size 0 for 8, address 5 in bits 0-23",
                  tuple((got.words[104] << 64 | got.words[105]) >> 128 - 32 - a - n & (1 << n) - 1
                        for a, n in ((0, 24), (35, 6), (41, 3))), (5, 24, 0))
        check(f"{name}: {len(cards)} cards in, {mem[img.word('UNITC')] >> 40} units, "
              f"{len(cards_out(img, mem))} binary cards out: every column, and the messages, the "
              "host's", differences(img, mem, cards), [])
        m = re.search(r"cycles = (\d+)|(\d+) instructions", r.stdout + r.stderr)
        print(f"INFO {m.group(0) if m else '?'}")


def corpus(names, arcs=0):
    """`arcs`: the files on the disk, the unit buffers of so many arcs."""
    img = disk_image(arcs) if arcs else wide_image()
    classes, ok, steps, most, punched, units = collections.defaultdict(list), 0, 0, (0, ""), 0, 0
    for path in names:
        if isinstance(path, tuple):
            name, cards = path
        else:
            name = os.path.basename(path)
            cards = pad(deck_cards(open(path).read()))
        try:
            if arcs:
                mem, n, line, disk = on_disk(img, cards)
            else:
                (mem, n, line), disk = on_emulator(img, cards), None
            bad = differences(img, mem, cards, disk)
        except AssertionError as x:
            bad, n, mem = [("not run: " + str(x), "")], 0, {}
        except subprocess.TimeoutExpired:
            bad, n, mem = [("the emulator's timeout", "")], 0, {}
        except Exception as x:                  # noqa: BLE001
            bad = [("host: " + type(x).__name__ + " " + str(x)[:60], "")]
        steps, most = steps + n, max(most, (n, name))
        if bad:
            for c in {b[0] for b in bad}:
                classes[c].append(name)
            print("DIFF", name, str(bad)[:500], flush=True)
        else:
            ok += 1
            punched += len(cards_on_disk(disk) if disk else cards_out(img, mem))
            units += mem[img.word("UNITC")] >> 40
    print(f"INFO {len(names)} decks, {ok} equal: {units} units, {punched} cards punched; "
          f"{steps} instructions, the most {most}")
    for c, ds in sorted(classes.items(), key=lambda t: -len(t[1])):
        print(f"INFO class {c!r}: {len(ds)}: {ds[:12]}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        main()
        L.finish()
    else:
        arcs = 0
        if args[0].startswith("DISK="):
            arcs = int(args.pop(0)[5:])
        if args == ["FORTRAN"]:
            corpus(fortran_units(), arcs or 6)
            L.finish()
            sys.exit()
        corpus(sorted(p for p in glob.glob(os.path.join(L.DECKS, "*.strap"))
                      if not p.endswith("strap2_7030_pass2.strap")) if args == ["ALL"] else
               [os.path.join(L.DECKS, a) for a in args], arcs)
