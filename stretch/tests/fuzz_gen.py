#!/usr/bin/env python3
"""fuzz_gen.py -- random CPU-only programs for fuzz_cpu.py.

program(seed, stage, n) is a pure function: the same three values give the same
program.  A Program is a list of items (one instruction each) with the storage
and registers it starts from; image() lays it out.  An item is removed, and
the branches relinked, by taking it out of the list (the reducer does this).

A program ends at END, `BD,$`.  Branches go forward, except a COUNT AND BRANCH
with a small count, so nearly every program ends; one that does not is stopped by
the drivers' caps, and that is reported.

Encodings are the fields of bsv/StretchTypes.bsv, as emu/src/decode.rs has them.
No input-output instruction is generated.
"""
import random

TABLE, HANDLER, SUBJ, CODE = 512, 576, 640, 768      # word addresses
DATA, NDATA = 1024, 32
WORDS = 98304
A18, A19, A24, M64 = (1 << 18) - 1, (1 << 19) - 1, (1 << 24) - 1, (1 << 64) - 1

FP = {n: c for c, n in (
    (0b0000010, "+"), (0b0000110, "L"), (0b0001010, "M+"), (0b0001110, "ST"),
    (0b0010010, "K"), (0b0010110, "KR"), (0b0011010, "*"), (0b0011110, "/"),
    (0b0100010, "+MG"), (0b0100110, "LWF"), (0b0101010, "M+MG"), (0b0101110, "SRD"),
    (0b0110010, "KMG"), (0b0110110, "KMGR"), (0b0111010, "*+"), (0b0111110, "R/"),
    (0b1000010, "D+"), (0b1000110, "DL"), (0b1001010, "LFT"), (0b1001110, "SLO"),
    (0b1010010, "F+"), (0b1010110, "E+"), (0b1011010, "D*"), (0b1011110, "D/"),
    (0b1100010, "D+MG"), (0b1100110, "DLWF"), (0b1101110, "SRT"), (0b1110010, "SHF"),
    (0b1110110, "E+I"))}
VFL = {n: c for c, n in (
    (0b000001, "+"), (0b100001, "+MG"), (0b000101, "L"), (0b100101, "LWF"),
    (0b001001, "M+"), (0b101001, "M+MG"), (0b101011, "M+1"), (0b001101, "ST"),
    (0b101101, "SRD"), (0b010001, "K"), (0b110001, "KF"), (0b010011, "KE"),
    (0b110011, "KFE"), (0b010101, "KR"), (0b110101, "KFR"), (0b111101, "LTRS"),
    (0b011001, "*"), (0b001011, "LFT"), (0b111001, "*+"), (0b011101, "/"),
    (0b000011, "LCV"), (0b100011, "LTRCV"), (0b011011, "CV"), (0b111011, "DCV"))}
VSTORE = {"M+", "M+MG", "M+1", "ST", "SRD"}
DIX = ["LX", "LV", "LC", "LR", "KV", "V+", "V+C", "V+CR",
       "SX", "SV", "SC", "SR", "KC", "LVE", "SVA", "RNX"]
IMM = ["C+I", "LVI", "LCI", "LRI", "KVI", "V+I", "V+IC", "V+ICR",
       "C-I", "LVNI", "KCI", "LVS", "KVNI", "V-I", "V-IC", "V-ICR"]
IND = {0: "MK", 1: "IK", 2: "IJ", 3: "EK", 4: "TS", 5: "CPUS", 6: "EKJ", 7: "UNRJ", 8: "CBJ",
       9: "EPGK", 10: "UK", 11: "EE", 12: "EOP", 13: "CS", 15: "OP", 16: "AD", 17: "USA",
       18: "EXE", 19: "DS", 20: "DF", 21: "IF", 22: "LC", 23: "PF", 24: "ZD", 25: "IR",
       26: "LS", 27: "PSH", 28: "XPFP", 29: "XPO", 30: "XPH", 31: "XPL", 32: "XPU",
       33: "ZM", 34: "RU", 35: "TF", 36: "UF", 37: "VF", 38: "XF", 39: "BTR", 40: "DTR",
       48: "XCZ", 49: "XVLZ", 50: "XVZ", 51: "XVGZ", 52: "XL", 53: "XE", 54: "XH",
       55: "MOP", 56: "RLZ", 57: "RZ", 58: "RGZ", 59: "RN", 60: "AL", 61: "AE",
       62: "AH", 63: "NM"}
BD_SELF = 1 << 10
NOP = 6 << 10

STAGES = ["fp", "vfl", "dec", "conn", "index", "prog", "branch", "xmit", "ex", "sic",
          "addr", "prot", "intr", "mix", "hazard", "recov"]
# hazard: every kind of instruction on three words and three index registers, so
#         that each meets what the ones just before it have not finished.
# recov:  an operation that raises a masked-on indicator, then index
#         instructions on those registers, which the machine runs ahead and must
#         give back.


class Item:
    """One instruction.  `hws` are its half-words; `rel` is None or
    (which half, label, index value or None, relative): the 19-bit address in
    that half's bits 31-13 is linked to the item labelled `label`."""
    __slots__ = ("hws", "rel", "uid", "sub")

    def __init__(self, hws, rel=None, uid=None):
        self.hws, self.rel, self.uid = hws, rel, uid


class Program:
    def __init__(self):
        self.items, self.mem, self.regs, self.name = [], {}, {}, ""
        self.subj = []            # EX subjects: (word address, half-words, rel)
        self.enable = False

    def copy(self):
        p = Program()
        p.items, p.mem, p.regs = list(self.items), dict(self.mem), dict(self.regs)
        p.name, p.subj, p.enable = self.name, list(self.subj), self.enable
        return p

    def layout(self):
        """uid -> half-word address, and the end's address."""
        at, where = CODE * 2, {}
        if self.enable:
            at += 1
        for i in self.items:
            where[i.uid] = at
            at += len(i.hws)
        return where, at

    def image(self):
        where, end = self.layout()
        uids = sorted(where)
        hw = {}

        def link(t):
            """The first item left at or after the target: a target that was
            removed is the next one."""
            if t in where:
                return where[t]
            for u in uids:
                if u >= t:
                    return where[u]
            return end

        def put(at, hws, rel):
            hws = list(hws)
            if rel:
                k, lab, ix, relat = rel
                t = link(lab)
                if relat:
                    t = t - (at + len(hws)) & A19
                hws[k] = hws[k] & 0x1fff | field(t, ix, 5) << 13
            for k, h in enumerate(hws):
                hw[at + k] = h
        if self.enable:
            hw[CODE * 2] = (CODE * 2 + 1) << 13          # BE to the next half-word
        for i in self.items:
            put(where[i.uid], i.hws, i.rel)
        hw[end] = end << 13 | BD_SELF
        for a, hws, rel in self.subj:
            put(a * 2, hws, rel)
        img = dict(self.mem)
        for h, v in hw.items():
            w = img.get(h >> 1, 0)
            img[h >> 1] = w & 0xffffffff | v << 32 if h & 1 == 0 else w >> 32 << 32 | v
        img.update(self.regs)
        return CODE * 2, sorted(img.items())


def field(t, ix, s):
    """The address field whose effective address is t: s is 0, 5 or 6 for a
    24-, 19- or 18-bit address; ix is None or (value, minus)."""
    if ix is None:
        return t
    v, neg = ix
    if neg:
        return (t + (v + (1 << s) - 1 >> s)) & (A24 >> s)
    return (t - (v >> s)) & (A24 >> s)


def xw(val, neg, flag, count, refill):
    return val << 40 | neg << 39 | flag << 38 | count << 18 | refill


class Gen:
    def __init__(self, seed, stage, n):
        self.r = random.Random("%s/%s/%d" % (seed, stage, n))
        self.stage = stage
        self.p = Program()
        self.p.name = "%s:%s:%d" % (seed, stage, n)
        self.x = {}                       # index registers as they start
        self.few = stage in ("hazard", "recov")
        self.near = [DATA + self.r.randrange(NDATA) for _ in range(3)]
        self.xs = [self.r.randrange(1, 16) for _ in range(3)] if self.few else range(16)
        self.prot = None

    # -- data ------------------------------------------------------------
    def fpword(self):
        r = self.r
        k = r.random()
        if k < .55:
            e = r.choice([0, 1, 2, 3, 5, 10, 47, 48, 49, 50, 95, 96, 97]) if r.random() < .6 else r.randrange(120)
            es = r.getrandbits(1)
        elif k < .8:
            e = 1023 - r.choice([0, 1, 2, 47, 48, 49, 96, r.randrange(100)])
            es = r.getrandbits(1)
        else:
            e, es = r.getrandbits(10), r.getrandbits(1)
        ef = r.random() < .12
        k = r.random()
        if k < .08:
            f = 0
        elif k < .5:
            f = r.getrandbits(48) | 1 << 47
        elif k < .6:
            f = (1 << 48) - 1 - (r.getrandbits(3) if r.random() < .5 else 0)
        elif k < .7:
            f = 1 << r.randrange(48)
        else:
            f = r.getrandbits(48) >> r.randrange(48)
        return ef << 63 | e << 53 | es << 52 | f << 4 | r.getrandbits(1) << 3 | (r.getrandbits(3) if r.random() < .2 else 0)

    def bcd(self, b=4):
        v = 0
        for k in range(0, 64, b):
            z = self.r.getrandbits(b) & ~15 if b > 4 else 0
            v |= (z | self.r.randrange(10)) << k
        return v & M64

    def ixword(self):
        r = self.r
        k = r.random()
        if k < .3:
            val = r.randrange(0, 200)
        elif k < .7:
            val = (DATA + r.randrange(NDATA)) << 6 | (r.getrandbits(6) if r.random() < .5 else 0)
        elif k < .8:
            val = 0
        else:
            val = r.getrandbits(24)
        c = r.choice([0, 1, 1, 2, 3, 5]) if r.random() < .85 else r.getrandbits(18)
        ref = DATA + r.randrange(NDATA) if r.random() < .9 else r.choice([0, 17, 20, 31])
        return xw(val, r.random() < .25, r.random() < .3, c, ref)

    def word(self, kind):
        r = self.r
        k = r.random()
        if kind == "fp" and k < .9:
            return self.fpword()
        if kind == "dec" and k < .8:
            return self.bcd(r.choice([4, 4, 5, 6, 8, 8]))
        if kind == "ix" and k < .6:
            return self.ixword()
        if kind == "ix" and k < .75:
            # Two half-words that are LVEs or other instructions with an address:
            # chains for LVE, and formats for SVA to store into.
            def h():
                return (self.dirx("LVE") if r.random() < .6 else self.dirx() if r.random() < .5 else self.fp())[0]
            return h() << 32 | h()
        if k < .3:
            return r.getrandbits(64)
        if k < .4:
            return 0
        if k < .5:
            return M64
        if k < .7:
            return r.getrandbits(64) & r.getrandbits(64) & r.getrandbits(64)
        return self.fpword()

    def setup(self, kinds):
        r, p = self.r, self.p
        for j in range(16):
            w = self.ixword()
            p.regs[16 + j] = w
            self.x[j] = (w >> 40, w >> 39 & 1)
        for a in range(DATA, DATA + NDATA):
            p.mem[a] = self.word(r.choice(kinds))
        k = r.choice(kinds)
        p.regs[8], p.regs[9] = self.word(k), self.word(k)
        if k != "fp" and r.random() < .5:
            p.regs[8] = 0
        p.regs[10] = r.getrandbits(8) << 56
        if r.random() < .5:
            p.regs[14] = self.fpword()
        if r.random() < .5:
            p.regs[13] = r.getrandbits(64)
            p.regs[15] = r.getrandbits(64)
        # Bits 20-63 only; NM (63) sometimes.  The result indicators may start
        # in any state, also one that no operation leaves.
        i = r.getrandbits(44) & r.getrandbits(44) if r.random() < .5 else 0
        p.regs[11] = i & ~1 | (r.random() < .2)
        p.regs[7] = r.getrandbits(64) & (0x7f << 40 | 0x7f << 13)

    # -- addresses -------------------------------------------------------
    def target(self):
        """A word address."""
        r, s = self.r, self.stage
        k = r.random()
        if self.few and k < .85:
            return r.choice(self.near) if k < .7 else 16 + r.choice(self.xs)
        if s == "addr" and k < .4 or s == "mix" and k < .02:
            return r.choice([WORDS, WORDS - 1, WORDS + 1, A18, r.randrange(WORDS, A18), WORDS - 1])
        if k > .985:
            # The far units, or the program itself: a store into an instruction
            # just ahead, which may be in the prefetch buffers already.
            return r.choice([65535, 65536, 97000, CODE + r.randrange(10), CODE + r.randrange(6), CODE + r.randrange(6)])
        if k > (.75 if s == "addr" else .93):
            return r.choice([0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15] + [16 + r.randrange(16)] * 8 + [8, 9, 13, 14, 15])
        return DATA + r.randrange(NDATA)

    def index(self, p=.3, among=range(1, 16)):
        """An index register for an address, and its value: (I, ix)."""
        if self.r.random() >= p:
            return 0, None
        j = self.r.choice(among)
        return j, self.x[j]

    # -- instructions ----------------------------------------------------
    def fp(self, op=None):
        r = self.r
        op = op or r.choice(list(FP))
        c = FP[op]
        i, ix = self.index()
        a = self.target()
        if op in ("SHF", "E+I"):
            e = r.choice([0, 1, 2, 47, 48, 49, 95, 96, 97, 1023, r.getrandbits(10), r.randrange(100)])
            a = (op == "E+I" and r.random() < .1) << 17 | e << 7 | r.getrandbits(1) << 6 | (r.getrandbits(6) if r.random() < .1 else 0)
        return [field(a, ix, 6) << 14 | (r.random() < .4) << 13 | (r.random() < .2) << 12
                | (r.random() < .25) << 11 | c << 4 | i]

    def vfladdr(self, imm_ok, prog=False):
        r = self.r
        w = self.target()
        if imm_ok and not prog and r.random() < .1:
            i, ix = self.index(.2)
            return field(r.getrandbits(24), ix, 0), i, 4
        bit = r.choice([0, 0, 60, 56, 32, r.getrandbits(6), r.getrandbits(6)])
        if prog:
            # The operand is where the index value says; the address field is
            # what the value is stepped by.
            j = r.choice([j for j in range(1, 16) if DATA <= self.x[j][0] >> 6 < DATA + NDATA] or [1])
            return r.choice([0, 1, 8, 64, 60, r.randrange(4096), r.getrandbits(24)]), j if r.random() < .97 else 0, r.choice([1, 2, 3, 5, 6, 7])
        i, ix = self.index()
        return field(w << 6 | bit, ix, 0), i, 0

    def vflfull(self, addr, i1, p, length, bs, off, op9, i2):
        w = addr << 40 | 8 << 36 | i1 << 32 | p << 29 | (length & 63) << 23 | (bs & 7) << 20 | off << 13 | op9 << 4 | i2
        return [w >> 32, w & 0xffffffff]

    def shape(self, dec, uns):
        r = self.r
        k = r.random()
        if dec:
            bs = r.choice([4, 4, 5, 6, 8, 8]) if k < .92 else r.randrange(1, 9)
            nb = r.randrange(1, 64 // bs + 1) * bs
            length = nb if k < .85 else r.randrange(1, 65)
            off = 4 * r.randrange(32) if k < .85 else r.getrandbits(7)
            if r.random() < .3:
                off = 0
        else:
            bs = r.randrange(1, 9)
            length = r.choice([64, 48, 32, 24, 8]) if k < .25 else r.randrange(1, 65)
            off = r.choice([0, 0, 0, 20, 60, 64, 68, 100, 127]) if r.random() < .6 else r.getrandbits(7)
        return length, bs, off

    def second(self, i2ok):
        # The second I field modifies length, byte size and offset (p.21).
        return self.r.randrange(1, 16) if i2ok and self.r.random() < .06 else 0

    def vfl(self, op=None, dec=False, prog=False):
        r = self.r
        op = op or r.choice(list(VFL))
        uns = r.random() < .4
        a, i1, p = self.vfladdr(op not in VSTORE, prog)
        length, bs, off = self.shape(dec, uns)
        op9 = uns << 8 | (r.random() < .25) << 7 | dec << 6 | VFL[op]
        return self.vflfull(a, i1, p, length, bs, off, op9, self.second(True))

    def conn(self, prog=False):
        r = self.r
        k = r.choice([0b00111, 0b01111, 0b10111])
        a, i1, p = self.vfladdr(k != 0b01111, prog)
        length = r.choice([64, 8, 32]) if r.random() < .3 else r.randrange(1, 65)
        off = r.choice([0, 0, 8, 64]) if r.random() < .5 else r.getrandbits(7)
        return self.vflfull(a, i1, p, length, r.randrange(1, 9), off, r.getrandbits(4) << 5 | k, self.second(True))

    def halfaddr(self):
        return self.target() << 1 | self.r.getrandbits(1)

    def dirx(self, op=None):
        r = self.r
        c = DIX.index(op) if op else r.randrange(16)
        j = r.choice(self.xs)
        i, ix = self.index()
        h = self.halfaddr()
        if DIX[c] == "RNX" and r.random() < .9:
            h = (DATA + r.randrange(NDATA)) << 1
        return [field(h & A19, ix, 5) << 13 | j << 9 | (c << 1 | 1) << 4 | i]

    def immx(self):
        r = self.r
        c = r.randrange(16)
        j = r.choice(self.xs)
        v = r.choice([0, 1, 2, 3, r.getrandbits(19), r.getrandbits(6), DATA << 1])
        if IMM[c] in ("LCI", "KCI", "C+I", "C-I"):
            v = r.choice([0, 1, 2, 3, 4]) << 1 | r.getrandbits(1)
        if IMM[c] == "LRI":
            v = (DATA + r.randrange(NDATA)) << 1
        return [(v & A19) << 13 | j << 9 | 0b10000 << 4 | c]

    def refill(self):
        i, ix = self.index()
        return [field(self.target() << 1, ix, 5) << 13 | self.r.choice([0, 1, 1]) << 10 | 0b100000 << 4 | i]

    def zero(self):
        i, ix = self.index()
        return [field(self.target() << 1, ix, 5) << 13 | 4 << 10 | 0b100000 << 4 | i]

    def xmit(self):
        r = self.r
        swap, imm, back = r.random() < .35, r.random() < .85, r.random() < .3
        n = r.randrange(16) if r.random() < .4 else r.randrange(1, 5)
        j = n
        if not imm:
            good = [k for k in range(16) if 1 <= self.p.regs[16 + k] >> 18 & A18 <= 20]
            if not good:
                imm = True
            else:
                j = r.choice(good)

        def a():
            k = r.random()
            if self.stage in ("addr", "mix") and k < .15:
                return WORDS - r.randrange(4)
            if k < .3:
                return 16 + r.randrange(16)
            if k < .36:
                return r.randrange(32)
            return DATA + r.randrange(NDATA)
        i1, x1 = self.index(.2)
        i2, x2 = self.index(.2)
        s, t = a(), a()
        if r.random() < .2:
            t = s + r.choice([-2, -1, 0, 1, 2]) & A18
        w = (field(s << 6, x1, 0) << 40 | 8 << 36 | i1 << 32 | field(t << 1, x2, 5) << 13
             | j << 9 | back << 8 | imm << 7 | swap << 6 | 0b10 << 4 | i2)
        return [w >> 32, w & 0xffffffff]

    def half_branch(self, k):
        """A half-word branch, its address field left 0: (half, relative)."""
        r = self.r
        if k == "cb":
            return r.choice(self.xs) << 9 | r.randrange(4) << 7 | 0b1001 << 3 | (r.random() < .3) << 2 | r.getrandbits(1) << 1, False
        if k == "bi":
            n = r.choice(list(range(20, 64)) + [15, 16, 19] + [48, 49, 50, 51, 56, 57, 58, 59, 60, 61, 62])
            return n << 7 | 0b1000 << 3 | (r.random() < .3) << 2 | r.getrandbits(1) << 1, False
        # BE is generated only where a table is set up; BEW would wait.
        c = r.choice([2, 2, 3, 6, 1] + ([0] if self.p.regs.get(2) else []))
        return c << 10, c == 3

    def branch(self, k=None, i=0, n=0):
        """A branch; now and then to an address that is not there, is below
        32 or is protected (with IF masked on, or it would run the data)."""
        hws, (h, t, x, relat) = self.branch_ahead(k, i, n)
        r = self.r
        if r.random() < (.3 if self.stage == "addr" else .04):
            bad = [r.randrange(32), r.randrange(WORDS, A18), WORDS, 31]
            b = self.p.regs.get(3)
            if b and not b >> 6 & 1 and self.p.regs.get(12, 0) >> 42 & 1:
                bad += [b >> 14 & A18] * 6
            hws = list(hws)
            hws[h] = hws[h] & 0x1fff | field(r.choice(bad) << 1 | r.getrandbits(1), x, 5) << 13
            return hws, None
        return hws, (h, t, x, relat)

    def branch_ahead(self, k=None, i=0, n=0):
        """Items i+1..n are ahead; n is the end."""
        r = self.r
        k = k or r.choice(["cb", "bi", "b", "cb", "bi", "bb", "sic", "sic"])
        t = r.randrange(i + 1, min(n, i + 5) + 1) if i < n else n
        if k in ("cb", "bi", "b"):
            h, relat = self.half_branch(k)
            x = None
            if k == "cb" and r.random() < .1 and i:
                t = r.randrange(max(0, i - 3), i + 1)
                h &= ~2                      # a loop, while the count is not zero
            if r.random() < .15 and not relat:
                x = self.x[1]
                h |= 1
            return [h], (0, t, x, relat)
        if k == "bb":
            i1, ix = self.index()
            a = self.target() << 6 | r.getrandbits(6)
            w = field(a, ix, 0) << 40 | 8 << 36 | i1 << 32 | 0b111000000 << 4 | r.getrandbits(3) << 1
            return [w >> 32, w & 0xffffffff], (1, t, None, False)
        h, relat = self.half_branch(r.choice(["cb", "bi", "b"]))
        i1, ix = self.index(.2)
        a = (self.target() << 1 | r.getrandbits(1)) << 5 | r.getrandbits(5) * (r.random() < .1)
        return [field(a & A24, ix, 0) << 8 | 8 << 4 | i1, h], (1, t, None, relat)

    def execute(self, i, n, sub):
        """EX or EXIC of a subject put aside in SUBJ."""
        r = self.r
        at = SUBJ + 2 * len(self.p.subj)
        hws, rel = sub
        self.p.subj.append((at, hws, rel))
        if r.random() < .5:
            i1, ix = self.index(.2)
            return [field(at << 1, ix, 5) << 13 | 2 << 10 | 0b100000 << 4 | i1]
        pw = DATA + r.randrange(NDATA)
        self.p.mem[pw] = at << 46 | r.getrandbits(45)
        return [pw << 14 | 3 << 10 | 0b100000 << 4]

    # -- a program ------------------------------------------------------
    def one(self, s, i, n):
        r = self.r
        if s == "fp":
            return self.fp(), None
        if s == "vfl":
            return self.vfl(), None
        if s == "dec":
            return self.vfl(dec=True), None
        if s == "conn":
            return self.conn(), None
        if s == "index":
            k = r.random()
            return (self.dirx() if k < .6 else self.immx() if k < .9 else self.refill() if k < .97 else self.zero()), None
        if s == "prog":
            k = r.random()
            return (self.vfl(prog=True) if k < .5 else self.vfl(dec=True, prog=True) if k < .65 else self.conn(prog=True)), None
        if s == "branch":
            return self.branch(None, i, n)
        if s == "sic":
            return self.branch("sic", i, n)
        if s == "xmit":
            return self.xmit(), None
        if s == "ex":
            sub = self.one(r.choice(["fp", "vfl", "conn", "index", "prog", "branch", "xmit"]), i, n)
            if r.random() < .08:
                sub = self.execute(i, n, sub), None
            return self.execute(i, n, sub), None
        raise AssertionError(s)

    ALL = ["fp", "vfl", "dec", "conn", "index", "prog", "branch", "xmit", "ex"]

    def make(self):
        r, p, s = self.r, self.p, self.stage
        self.setup({"fp": ["fp"], "vfl": ["bin"], "dec": ["dec"], "conn": ["bin"], "index": ["ix", "ix", "bin"],
                    "prog": ["bin", "ix"], "xmit": ["bin"], "recov": ["fp", "fp", "ix"]}.get(s, ["fp", "bin", "dec", "ix"]))
        wide = s in ("addr", "prot", "intr", "mix", "hazard")
        if wide or s == "ex":
            # An EX or EXIC may be interrupted at its end even while the system
            # is disabled (p.50), so a table is needed there too.
            self.interrupts(s != "ex" and (s not in ("addr", "hazard") or r.random() < .4))
        if s == "recov":
            self.interrupts(True)
            p.regs[12] = ((1 << 28) - 1 ^ 1 << 9 * (r.random() < .7)) << 16     # often all but XF
        if s == "prot" or s == "mix" and r.random() < .3:
            lo = DATA + r.randrange(NDATA)
            hi = min(lo + r.randrange(1, 9), DATA + NDATA)
            out = r.random() < .1
            if out:                       # everything outside is protected: the code must be in
                lo, hi = TABLE, DATA + r.randrange(NDATA)
            p.regs[3] = hi << 46 | lo << 14 | out << 6
        n = r.choice([1, 2, 3, 3, 4, 5, 6, 8, 10, 14])
        for i in range(n):
            # Some of the others' work in each stage: the machine overlaps
            # instructions, and its units meet at each other's results.
            k = r.choice(self.ALL) if wide else s
            if s == "recov":
                k = r.choice(["fp", "fp", "vfl", "dec", "conn"]) if r.random() < .3 else r.choice(["index", "index", "index", "branch"])
            if not wide and r.random() < .15:
                k = r.choice(["fp", "vfl", "index", "conn"])
            hws, rel = self.one(k, i, n)
            p.items.append(Item(hws, rel, i))
        return p

    def interrupts(self, enable):
        """A table of 48 words, and the mask."""
        r, p = self.r, self.p
        p.enable = enable
        # The handler steps $X15; with its flag on that is XF, and with XF
        # masked on the interruption would never end.
        p.regs[31] &= ~(1 << 38)
        p.regs[2] = TABLE << 46
        k = r.random()
        m = r.getrandbits(28) if k < .6 else (1 << 28) - 1 if k < .8 else r.getrandbits(28) & r.getrandbits(28)
        p.regs[12] = m << 16
        # HANDLER: count in word DATA+NDATA by VFL M+1 or in $X15 by V+IC, return.
        ret = (HANDLER * 2 + 4)
        body = r.choice([[NOP], [1 << 13 | 15 << 9 | 0b10000 << 4 | 5],
                         self.vflfull((DATA + NDATA) << 6, 0, 0, 64, 8, 0, 1 << 8 | VFL["M+1"], 0)])
        p.mem[DATA + NDATA] = 0
        h = {HANDLER * 2 + k: NOP for k in range(ret - HANDLER * 2)}
        for k, v in enumerate(body):
            h[HANDLER * 2 + k] = v
        h[ret] = 0                                     # BE, 0: the address is stored by SIC
        for n in range(48):
            a, k = (TABLE + n) * 2, r.random()
            if k < .5:                                 # M+1 of this indicator's own word, and resume
                h[a], h[a + 1] = self.vflfull((DATA + NDATA + 1 + n) << 6, 0, 0, 64, 8, 0, 1 << 8 | VFL["M+1"], 0)
                p.mem[DATA + NDATA + 1 + n] = 0
            elif k < .8:                               # SIC, ret; BD, HANDLER
                h[a], h[a + 1] = ret << 13 | 8 << 4, HANDLER * 2 << 13 | BD_SELF
            elif k < .9:                               # one half-word instruction, and resume
                h[a], h[a + 1] = r.choice([NOP, 1 << 13 | 15 << 9 | 0b10000 << 4 | 5]), NOP
            else:                                      # leave: BD, itself
                h[a], h[a + 1] = a << 13 | BD_SELF, 0
        for a in range(min(h) >> 1, (max(h) >> 1) + 1):
            if a * 2 in h or a * 2 + 1 in h:
                p.mem[a] = h.get(a * 2, 0) << 32 | h.get(a * 2 + 1, 0)


def program(seed, stage, n):
    return Gen(seed, stage, n).make()


def coverage(seed, stages, count):
    """What the generator makes: how often each operation, and for the variable
    field length operations each byte size, length and offset, stands in the
    programs 0..count-1 of the stages (the EX subjects included)."""
    import collections
    ops, shape = collections.Counter(), collections.Counter()
    for s in stages:
        for n in range(count):
            p = program(seed, s, n)
            for hws in [i.hws for i in p.items] + [x[1] for x in p.subj]:
                t = dis(hws)
                name = t.split(",")[0].split(" ")[0]
                cls = "half" if len(hws) == 1 else "full"
                if t.startswith("SIC"):
                    name = "SIC;" + t.split("; ")[1].split(",")[0].split(" ")[0]
                if cls == "full" and "(" in name and "offset" in t:
                    op, rest = name.split("(", 1)
                    k = "conn" if op[-4:].strip("01") == "" and op[0] == "C" and op not in ("CV",) else "D" if rest[0] == "D" else "B"
                    w = hws[0] << 32 | hws[1]
                    shape[k, "byte size", w >> 20 & 7 or 8] += 1
                    shape[k, "length", w >> 23 & 63 or 64] += 1
                    shape[k, "offset", w >> 13 & 127] += 1
                    p3 = w >> 29 & 7
                    name = (op.rstrip("01") + "cccc" if k == "conn" else op + ("(D)" if k == "D" else "(B)")) + (
                        "" if not p3 else " immediate" if p3 == 4 else " progressive")
                ops[name] += 1
    return ops, shape


# -- a disassembly, for people ----------------------------------------------
def dis(hws):
    """One line for an instruction's half-words; not an assembler's input."""
    h = hws[0]

    def ix(i):
        return "($X%d)" % i if i else ""

    def ha(a):
        return "%d.%s" % (a >> 1, "32" if a & 1 else "0")
    if h >> 4 & 15 == 8:
        lo = hws[1] if len(hws) > 1 else 0
        w = h << 32 | lo
        op9, a24, i1, i2 = w >> 4 & 0x1ff, w >> 40, w >> 32 & 15, w & 15
        ba = "%d.%d%s" % (a24 >> 6, a24 & 63, ix(i1))
        if op9 == 0b111000000:
            m = w >> 2 & 3
            return "BB%s%s, %s, %s%s" % ("1" if w >> 1 & 1 else "0", ("", "Z", "N", "1")[m], ba, ha(lo >> 13), ix(w & 1))
        if w >> 4 & 31 == 16:
            return "INPUT-OUTPUT %016x" % w
        if w >> 4 & 3 == 2 and w >> 4 & 7 in (2, 6):
            return "%s%s%s, J=%d, %s, %d.0%s" % ("SWAP" if w >> 6 & 1 else "T", "I" if w >> 7 & 1 else "", "B" if w >> 8 & 1 else "",
                                                w >> 9 & 15, ba, lo >> 14, ix(i2))
        if (lo >> 10 & 7 in (0, 1, 2, 3, 4, 6) and lo >> 4 & 63 == 0) or lo >> 3 & 15 in (8, 9):
            return "SIC, %s; %s" % (ba, dis([lo]))
        p = ("", "V+I", "V+IC", "V+ICR", "IMM", "V-I", "V-IC", "V-ICR")[w >> 29 & 7]
        k = {0b00111: "C", 0b01111: "CM", 0b10111: "CT"}.get(op9 & 31)
        shape = "%d,%d" % (w >> 23 & 63 or 64, w >> 20 & 7 or 8)
        if k:
            n = "%s%s(BU,%s)" % (k, format(op9 >> 5, "04b"), shape)
        else:
            op = {v: a for a, v in VFL.items()}.get(op9 & 63)
            if op is None:
                return "INVALID %016x" % w
            n = "%s%s(%s%s,%s)" % (op, " invert-sign" if op9 >> 7 & 1 else "", "D" if op9 >> 6 & 1 else "B", "U" if op9 >> 8 & 1 else "", shape)
        if p == "IMM":
            ba = "address field %06x%s" % (a24, ix(i1))
        return "%s%s, %s, offset %d%s" % (n, "(%s)" % p if p else "", ba, w >> 13 & 127, ix(i2))
    a19, j, i = h >> 13, h >> 9 & 15, h & 15
    if h >> 4 & 1:
        return "%s, $X%d, %s%s" % (DIX[h >> 5 & 15], j, ha(a19), ix(i))
    if h >> 4 & 31 == 16:
        return "%s, $X%d, %s" % (IMM[i], j, ha(a19))
    if h >> 3 & 15 == 9:
        return "CB%s%s%s, $X%d, %s%s" % ("R" if h >> 2 & 1 else "", ("", "+", "V+1", "V-1")[h >> 7 & 3], "Z" if h >> 1 & 1 else "", j, ha(a19), ix(h & 1))
    if h >> 3 & 15 == 8:
        return "B%s%s%s, %s%s" % ("" if h >> 1 & 1 else "Z", IND.get(h >> 7 & 63, "?"), "Z" if h >> 2 & 1 else "", ha(a19), ix(h & 1))
    if h >> 4 & 63 == 0 and h >> 10 & 7 in (0, 1, 2, 3, 4, 6):
        return "%s, %s%s" % (("BE", "BD", "B", "BR", "BEW", "?", "NOP", "?")[h >> 10 & 7], ha(a19), ix(i))
    if h >> 4 & 63 == 32 and h >> 10 & 7 < 5:
        return "%s, %s%s" % (("R", "RCZ", "EX", "EXIC", "Z")[h >> 10 & 7], ha(a19), ix(i))
    op = {v: a for a, v in FP.items()}.get(h >> 4 & 127)
    if op is None:
        return "INVALID %08x" % h
    return "%s(%s)%s%s, %d.0%s" % (op, "U" if h >> 13 & 1 else "N", " absolute" if h >> 12 & 1 else "", " negative" if h >> 11 & 1 else "", h >> 14, ix(i))
