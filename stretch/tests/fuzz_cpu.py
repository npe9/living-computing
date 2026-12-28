#!/usr/bin/env python3
"""fuzz_cpu.py -- the random differential tester (docs/random_testing.md;
net 2 of phase 2 in docs/completion_plan.md).

Random CPU-only programs (fuzz_gen.py) run on the Bluespec model and on the
emulator following the manual, and at the halt all of storage, words 0-31, the
instruction counter and the enabled state are compared.

    python3 tests/fuzz_cpu.py --build                    # once, and after a change of bsv/ or emu/
    python3 tests/fuzz_cpu.py --seed 1 --count 1000      # 1000 programs of every stage
    python3 tests/fuzz_cpu.py --seed 1 --stage fp --count 20000
    python3 tests/fuzz_cpu.py --show 1:fp:123            # one program: listing, both results
    python3 tests/fuzz_cpu.py --reduce 1:fp:123 --deck out.strap

It is NOT registered in run_tests.sh.  Exit status: 0 no unexplained
difference, 1 some, 2 the harness is broken.

ONE BUILD.  fuzz/StretchFuzzTb.bsv is compiled once, outside bsv/, into
tests/build-fuzz/ (gitignored); fuzz/fuzz_model.cpp forks the simulator, once
reset, for every program, so none inherits a state.  fuzz/emu/ is the
emulator's own source driven in one process.

WHAT IS NOT COMPARED: the time clock (word 1, right half), and all of word 1
after 3,200 clocks, when the oscillator steps the interval timer.
"""
import argparse
import collections
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuzz_gen as G                                    # noqa: E402

STRETCH = os.path.dirname(HERE)
BSC = "/opt/homebrew/Cellar/bsc/2026.01"                # as run_program.sh pins it
HEAD = struct.Struct("<6I32Q")
STATUS = {0: "halt", 1: "WATCHDOG", 2: "CRASH", 3: "WAITING", 9: "no result"}
EMU_CAP = 3000                                          # instructions
OSC = 3200                                              # clocks before the first pulse


# What the model itself reported (fuzz_model.cpp's REPORTS), and the KNOWN
# emulator's one remark, in the flags of a record.
NOT_RECOVERED_STORE, NOT_RECOVERED_FOREIGN, LOST, NOT_HELD, ECC = 1, 2, 4, 8, 16
NOT_A_DIGIT, LONG_TRANSMIT, FETCH_11, READS_TIMER, T_31_32 = 1, 2, 4, 8, 16
ONE_LEVEL = 7 << 28               # in a cap: three of the four look-ahead levels disabled

# THE KNOWN FAULTS OF THE MODEL, each as a change to a COPY of the emulator that makes
# it do what the model does: a difference which that copy does not have is
# explained.  Every entry is in docs/random_testing.md with its page.  An entry goes
# when the model is fixed; a program where the model agrees with the manual and
# not with this copy is counted as "known fault not seen".
KNOWN = [
    # R and RCZ do not set the index indicators (docs/update30.md; p.23).
    ("exec.rs", "            d.ind = index_ind(d.ind, &x);\n            let v = self.read(x.refill);\n            if (16..32)",
     "            let v = self.read(x.refill);\n            if (16..32)"),
    ("exec.rs", "        } else { d.ind = index_ind(d.ind, &x); }\n", "        }\n"),
    # A decimal M+1 to a field with no numeric digit: the one is not dropped,
    # so LC and RN may come on.  The page does not decide.
    ("exec.rs", "sign: inv ^ (acc.sign && !one && !mg), mag: full & m };",
     "sign: inv ^ (acc.sign && !one && !mg), mag: if one && dec { full } else { full & m } };"),
    # THE EMULATOR'S FAULTS, put right.  A decimal M+, M+MG, M+1 at byte size 1 loses
    # the digits past the accumulator's 32 (p.62).
    ("exec.rs", "                    vfl::spread(r.mag, b, |i, _| old >> i & 1 == 1) as u128",
     "                    (if b == 1 { r.mag as u64; vfl::spread(r.mag, b, |_, _| false) | old >> 32 << 32 }\n"
     "                     else { vfl::spread(r.mag, b, |i, _| old >> i & 1 == 1) }) as u128"),
    # An interruption instruction in uninstalled storage is executed as BE,0 (a word
    # of zeros), not as NO OPERATION with AD (p.45 item 16).
    ("machine.rs", "        if int_ic.is_none() {\n",
     "        if int_ic.is_some() && at >> 1 >= WORDS { ind.on(AD, true); self.commit(at, ind); return Ok(false); }\n"
     "        if int_ic.is_none() {\n"),
    # Not a fault: a decimal operation met a digit above nine.
    ("exec.rs", "        let ind = &mut d.ind;\n        if !store && !none { put_flags(ind, fl); }\n",
     """        if dec {
            let f = if none { 0 } else { vfl::compact(sm.mag as u64, b).0 };
            let one_sided = matches!(code, 0b000101 | 0b100101 | 0b101011 | 0b111101 | 0b001011 | 0b000011 | 0b100011 | 0b011001 | 0b111001 | 0b011101);
            let bad = |x: u128| (0..32).any(|k| x >> (4 * k) & 15 > 9);
            if bad(f) || !one_sided && bad(self.acc().mag) { self.note("NOT A DIGIT".into()); }
        }
        let ind = &mut d.ind;
        if !store && !none { put_flags(ind, fl); }
"""),
    # For the verdict INDICATORS: an E-box operation fetched word 11.
    ("exec.rs", "        let ad = !imm && uses_storage && ea >> 6 >= WORDS;",
     "        if fetch && !imm && (ea >> 6 == 11 || ea >> 6 == 10 && (ea & 63) + len > 64) { self.note(\"FETCH 11\".into()); }\n"
     "        let ad = !imm && uses_storage && ea >> 6 >= WORDS;"),
    ("exec.rs", "        let norm = !unnorm;\n",
     "        if !imm && ea == 11 { self.notes.push(\"FETCH 11\".into()); }\n        let norm = !unnorm;\n"),
    # Not a fault either: hundreds of thousands of clocks in one instruction.
    ("machine.rs", "        let mut first = true;\n        while x.n > 0 {",
     "        if x.n > 1000 { self.note(\"LONG TRANSMIT\".into()); }\n"
     "        if x.src == 31 && x.dst == 32 && x.n > 1 && !x.back && !x.swap && self.enabled { self.note(\"T 31 32\".into()); }\n"
     "        if (0..x.n).any(|i| (x.src as u64 + d as u64 * i as u64) as u32 & A18 == 1 || x.swap && (x.dst as u64 + d as u64 * i as u64) as u32 & A18 == 1) { self.note(\"READS 1\".into()); }\n"
     "        let mut first = true;\n        while x.n > 0 {"),
]


class Rec:
    __slots__ = ("status", "pc", "irq", "flags", "count", "regs", "mem", "body")

    def __init__(self, h, mem):
        self.status, self.pc, self.irq, self.flags, self.count = h[1], h[2], h[3] & 1, h[3] >> 8, h[4]
        self.regs, self.mem = h[6:], mem


class Machines:
    """The two programs built from a tree (default: this one)."""

    def __init__(self, tree=STRETCH, out=None):
        self.tree = tree
        self.out = out or os.path.join(HERE, "build-fuzz")
        self.model = os.path.join(self.out, "fuzz_model")
        self.emu = os.path.join(self.out, "emu", "release", "fuzz_emu")
        self.known = os.path.join(self.out, "emu-known", "release", "fuzz_emu")

    def build_emu(self):
        """The emulator as it is, and the copy with the model's KNOWN faults."""
        self.cargo(self.tree, "emu")
        copy = os.path.join(self.out, "known")
        shutil.rmtree(copy, ignore_errors=True)
        for d in ("emu/src", "tests/fuzz/emu"):
            shutil.copytree(os.path.join(self.tree, d), os.path.join(copy, d))
        for f, old, new in KNOWN:
            p = os.path.join(copy, "emu", "src", f)
            with open(p) as fh:
                s = fh.read()
            if s.count(old) != 1:
                raise SystemExit("fuzz_cpu: KNOWN: %d places for %r in emu/src/%s" % (s.count(old), old[:80], f))
            with open(p, "w") as fh:
                fh.write(s.replace(old, new))
        self.cargo(copy, "emu-known")

    def cargo(self, tree, out):
        r = subprocess.run(["cargo", "build", "--release", "--quiet"], capture_output=True, text=True,
                           cwd=os.path.join(tree, "tests", "fuzz", "emu"),
                           env=dict(os.environ, CARGO_TARGET_DIR=os.path.join(self.out, out)))
        if r.returncode:
            raise SystemExit("fuzz_cpu: cargo failed\n" + r.stderr[-3000:])

    def build_model(self):
        """bsc, then our own link: about ten minutes.  One at a time."""
        lib = [d for d in (BSC + "/libexec/lib", BSC + "/lib") if os.path.isdir(d)][0]
        env = dict(os.environ, BLUESPECDIR=lib)
        for d in ("b", "s"):
            os.makedirs(os.path.join(self.out, d), exist_ok=True)
        fuzz = os.path.join(self.tree, "tests", "fuzz")
        path = "b:%s:%%/Libraries" % os.path.join(self.tree, "bsv")
        rts = ["+RTS", "-K512m", "-RTS"]
        cxx = os.path.join(self.out, "no-cxx")
        with open(cxx, "w") as f:
            f.write("#!/bin/sh\n# bsc writes the C++; link() below compiles it, once.  bsc strips its library.\n"
                    'while [ $# -gt 1 ]; do [ "$1" = -o ] && case "$2" in *.so) cp /bin/true "$2";; esac; shift; done\n')
        os.chmod(cxx, 0o755)
        for c in (["-info-dir", "b", "-g", "mkStretchFuzzTb", "-u", os.path.join(fuzz, "StretchFuzzTb.bsv")],
                  ["-e", "mkStretchFuzzTb", "-o", "fuzz_sim"]):
            r = subprocess.run([BSC + "/bin/bsc", "-sim", "-simdir", "s", "-bdir", "b", "-p", path] + c + rts,
                               cwd=self.out, env=dict(env, CXX=cxx), capture_output=True, text=True)
            if r.returncode:
                raise SystemExit("fuzz_cpu: bsc failed\n" + (r.stdout + r.stderr)[-4000:])
        self.link(lib)

    def link(self, lib=None):
        """The simulator as an ordinary program with fuzz_model.cpp's main()
        (bsc's own is a library that only bluetcl can start).  A file is
        compiled again when its text has changed (bsc's date line apart)."""
        lib = lib or [d for d in (BSC + "/libexec/lib", BSC + "/lib") if os.path.isdir(d)][0]
        fuzz = os.path.join(self.tree, "tests", "fuzz")
        s = os.path.join(self.out, "s")
        hdr = b"".join(open(os.path.join(s, f), "rb").read() for f in sorted(os.listdir(s)) if f.endswith(".h"))
        jobs, objs = [], []
        for f in [os.path.join(fuzz, "fuzz_model.cpp")] + [os.path.join(s, f) for f in sorted(os.listdir(s)) if f.endswith(".cxx")]:
            o = os.path.join(self.out, os.path.basename(f).rsplit(".", 1)[0] + ".o")
            objs.append(o)
            h = hashlib.sha256(re.sub(rb"\n \* On .*", b"", hdr + open(f, "rb").read())).hexdigest()
            stamp = o + ".sum"
            if os.path.exists(o) and os.path.exists(stamp) and open(stamp).read() == h:
                continue
            jobs.append((subprocess.Popen(["g++", "-O2", "-w", "-I", lib + "/Bluesim", "-I", s, "-c", "-o", o, f],
                                          stderr=subprocess.PIPE, text=True), stamp, h))
        for j, stamp, h in jobs:
            err = j.communicate()[1]
            if j.returncode:
                raise SystemExit("fuzz_cpu: g++ failed\n" + err[-4000:])
            with open(stamp, "w") as fh:
                fh.write(h)
        r = subprocess.run(["g++", "-o", self.model] + objs + ["-L", lib + "/Bluesim", "-lbskernel", "-lbsprim", "-lpthread"],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("fuzz_cpu: the link failed\n" + r.stderr[-4000:])

    # -- a batch ---------------------------------------------------------
    def run(self, images, jobs=4, emu_only=False, lookahead=0):
        """[(start half-word, [(address, word)...])] -> three lists of Rec:
        the model, the emulator following the manual, and the emulator
        with the model's known faults (KNOWN, and what it does without
        --manual)."""
        with tempfile.TemporaryDirectory(prefix="fuzz-") as td:
            b, o = os.path.join(td, "b"), os.path.join(td, "o")
            _write(b, images, [8000] * len(images))
            res = []
            for exe, how in ((self.emu, []), (self.known, ["model"])):
                r = subprocess.run([exe, b, o] + how, capture_output=True, text=True)
                if r.returncode:
                    raise SystemExit("fuzz_cpu: the emulator's driver failed\n" + r.stderr[-2000:])
                res.append(_read(o, len(images)))
            if emu_only:
                return None, res[0], res[1]
            # A TRANSMIT of 2^18 words is half a million clocks and more: not run
            # here (docs/random_testing.md, "Not covered").
            caps = [100 if k.flags & LONG_TRANSMIT else (30000 + 400 * e.count if e.status == 0 else 20000) | lookahead
                    for e, k in zip(res[0], res[1])]
            _write(b, images, caps)
            r = subprocess.run([self.model, b, o, str(jobs)], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit("fuzz_cpu: the model's driver failed\n" + r.stderr[-2000:])
            ms = _read(o, len(images))
            return ms, res[0], res[1]


def _write(path, images, caps):
    out = []
    for n, ((start, words), cap) in enumerate(zip(images, caps)):
        out.append(struct.pack("<5I", n, len(words), start, cap, EMU_CAP))
        out.append(b"".join(struct.pack("<IQ", a, v) for a, v in words))
    with open(path, "wb") as f:
        f.write(b"".join(out))


def _read(path, n):
    with open(path, "rb") as f:
        d = f.read()
    res, p = [None] * n, 0
    while p < len(d):
        h = HEAD.unpack_from(d, p)
        p += HEAD.size
        res[h[0]] = Rec(h, d[p:p + 12 * h[5]])
        p += 12 * h[5]
    for k in range(n):
        if res[k] is None:
            res[k] = Rec((k, 9, 0, 0, 0, 0) + (0,) * 32, b"")
    return res


def same(a, b):
    if (a.status, a.pc, a.irq) != (b.status, b.pc, b.irq) and not a.status == b.status == 1:
        return False
    if a.status == b.status == 1:
        return True                     # neither ended: no two states to compare
    if a.regs != b.regs:
        long = max(a.count, b.count) > OSC
        if not long or a.regs[0] != b.regs[0] or a.regs[2:] != b.regs[2:]:
            return False
    return a.mem == b.mem


def without_minus_zero(r):
    """The record's words with a minus zero exponent (EF and EXP zero, ES one)
    made plus: the model drops that sign where nothing on the page does."""
    def f(v):
        return v & ~(1 << 52) if v >> 53 == 0 else v
    return [f(v) for v in r.regs[2:]], {a: f(v) for a, v in words(r.mem).items()}


def verdict(m, e, k):
    """"" (the same), or why the difference is no news, or "NEW"."""
    if k.flags & LONG_TRANSMIT:
        return "skipped: a TRANSMIT of more than 1000 words"
    if same(m, e):
        return "" if same(e, k) else "known fault not seen"
    if same(m, k):
        return "known"
    if k.flags & NOT_A_DIGIT:
        return "not a decimal digit"
    if (m.status, m.pc, m.irq) == (k.status, k.pc, k.irq) and without_minus_zero(m) == without_minus_zero(k):
        return "minus zero exponent"
    if m.status == 1 and k.status == 0 and k.flags & T_31_32:
        return "HANGS in a TRANSMIT from 31 to 32"
    if m.count > OSC and k.flags & READS_TIMER:
        return "the time was read"
    return "NEW"


def loops(e):
    """The emulator stopped at a BRANCH ON INDICATOR to itself.  The machine
    would stay there; the model does or calls it a halt, by the path the branch
    took.  Neither is a result."""
    w = words(e.mem).get(e.pc >> 1, 0)
    h = w & 0xffffffff if e.pc & 1 else w >> 32
    if h >> 4 & 15 == 8 and not e.pc & 1:
        h = w & 0xffffffff
    return h >> 3 & 15 == 8


def verdicts(mach, ps, ms, es, ks, jobs=4):
    """verdict() of each program.  A NEW one is run again with one look-ahead
    level instead of four (the maintenance console's keys F52-F54): if the
    difference goes, no instruction is wrong by itself but what ran ahead
    was not kept apart."""
    vs = [verdict(*z) for z in zip(ms, es, ks)]
    for i, v in enumerate(vs):
        if v == "NEW" and ms[i].status == 1 and es[i].status == 0 and loops(es[i]):
            vs[i] = "ends in a conditional branch to itself"
    new = [i for i, v in enumerate(vs) if v == "NEW"]
    if new:
        m1, _, _ = mach.run([ps[i].image() for i in new], jobs, lookahead=ONE_LEVEL)
        for i, m in zip(new, m1):
            if verdict(m, es[i], ks[i]) in ("", "known"):
                ex = any(t.startswith("EX") for t in kinds(ps[i]))
                if not (ps[i].enable or ex):
                    alerts = {"AD", "DS", "DF", "IF", "OP", "AD+DS", "AD+DF"}
                    vs[i] = (INDICATORS if ks[i].flags & FETCH_11 else
                             WRONG_PATH if [(d[0], d[1] in alerts, d[2]) for d in diffs(ms[i], ks[i])] == [("IND", True, "-")]
                             else "NEW, only with look-ahead")
                elif ms[i].flags & NOT_RECOVERED_STORE:
                    vs[i] = "late interruption, a store ran ahead"
                elif ms[i].flags & NOT_RECOVERED_FOREIGN:
                    vs[i] = "late interruption, an indicator rose ahead (reported)"
                else:
                    vs[i] = "late interruption"
    return vs


WRONG_PATH = "an alert kept from the wrong side of a guessed branch"
INDICATORS = "word 11 fetched after a later instruction's index indicators"
LATE = ("late interruption", "late interruption, a store ran ahead",
        "late interruption, an indicator rose ahead (reported)")


def words(mem):
    return dict(struct.iter_unpack("<IQ", mem))


REGNAME = ["zero", "timer", "IA", "BOUND", "maint", "channel", "cpus", "counts", "accL", "accR",
           "signbyte", "IND", "MASK", "RM", "FT", "TR"] + ["X%d" % k for k in range(16)]


def diffs(m, e):
    """What differs, for a person and for sorting: [(where, model, emulator)]."""
    d = []
    if m.status != e.status:
        d.append(("end", STATUS[m.status], STATUS[e.status]))
    if m.pc != e.pc:
        d.append(("counter", "%d.%d" % (m.pc >> 1, 32 * (m.pc & 1)), "%d.%d" % (e.pc >> 1, 32 * (e.pc & 1))))
    if m.irq != e.irq:
        d.append(("enabled", str(m.irq), str(e.irq)))
    for k in range(32):
        a, b = m.regs[k], e.regs[k]
        if a != b:
            if k == 11:
                on = [G.IND.get(i, str(i)) for i in range(64) if (a & ~b) >> 63 - i & 1]
                off = [G.IND.get(i, str(i)) for i in range(64) if (b & ~a) >> 63 - i & 1]
                d.append(("IND", "+".join(on) or "-", "+".join(off) or "-"))
            else:
                d.append((REGNAME[k], "%016x" % a, "%016x" % b))
    if m.mem != e.mem:
        a, b = words(m.mem), words(e.mem)
        for w in sorted(set(a) | set(b)):
            if a.get(w) != b.get(w):
                d.append(("word %d" % w, "%016x" % a.get(w, 0xaaaaaaaaaaaaaaaa), "%016x" % b.get(w, 0xaaaaaaaaaaaaaaaa)))
    return d


# -- the reducer -------------------------------------------------------------
def kinds(p):
    """The instructions' names alone, without their operands."""
    out = []
    for hws in [i.hws for i in p.items] + [s[1] for s in p.subj]:
        t = G.dis(hws)
        out.append(t.split(",")[0].split("(")[0].split(" ")[0] if not t.startswith("SIC") else "SIC+" + t.split("; ")[1].split(",")[0])
    return out


def reduce(mach, p, jobs=4):
    """Make the program small while its verdict stays what it is."""
        # A program in which the model hangs stays one, and no other becomes one.
    r = mach.run([p.image()])
    hangs, was = r[0][0].status == 1, verdicts(mach, [p], *r)[0]

    def trial(cands):
        m, e, k = mach.run([c.image() for c in cands], jobs)
        v = verdicts(mach, cands, m, e, k, jobs)
        return [i for i in range(len(cands)) if (m[i].status == 1) == hangs and v[i] == was]

    def shrink(make):
        """make(p) -> candidates, each a smaller program; take one that
        still differs until none does."""
        nonlocal p
        while True:
            c = make(p)
            if not c:
                return
            ok = trial(c)
            if not ok:
                return
            p = c[ok[0]]

    def without_items(q):
        out = []
        n = len(q.items)
        for size in (n // 2, n // 4, 1):
            if size < 1:
                continue
            for a in range(0, n, size):
                c = q.copy()
                del c.items[a:a + size]
                out.append(c)
        return out

    def dropped(field_, value=None):
        def f(q):
            d = getattr(q, field_)
            ks = [k for k in d if d[k] not in (0, value)] if field_ == "mem" else [k for k in d if d[k]]
            out = []
            for size in {max(1, len(ks) // 2), max(1, len(ks) // 4), 1}:
                for a in range(0, len(ks), size):
                    c = q.copy()
                    t = getattr(c, field_)
                    for k in ks[a:a + size]:
                        t[k] = 0
                    out.append(c)
            return sorted(out, key=lambda c: -sum(v == 0 for v in getattr(c, field_).values()))
        return f

    def bits(q):
        """Clear one group of bits of one word."""
        out = []
        for name in ("mem", "regs"):
            for k, v in getattr(q, name).items():
                if v and not (name == "mem" and G.TABLE <= k < G.SUBJ):
                    for sh, w in ((32, 32), (0, 32), (0, 8), (8, 24), (32, 8), (40, 24), (52, 12), (4, 24), (28, 24), (18, 18), (0, 18), (0, 4)):
                        m = ((1 << w) - 1) << sh
                        if v & m and v & ~m:
                            c = q.copy()
                            getattr(c, name)[k] = v & ~m
                            out.append(c)
        return out

    def noenable(q):
        c = q.copy()
        c.enable = False
        return [c] if q.enable else []

    def subjects(q):
        # An EX addresses its subject, so the others keep their places.
        out = []
        for k in range(len(q.subj)):
            c = q.copy()
            del c.subj[k]
            out.append(c)
        return out
    for _ in range(3):
        before = (len(p.items), sum(v != 0 for v in p.mem.values()), sum(v != 0 for v in p.regs.values()))
        shrink(without_items)
        shrink(subjects)
        shrink(noenable)
        shrink(dropped("mem"))
        shrink(dropped("regs"))
        shrink(bits)
        if before == (len(p.items), sum(v != 0 for v in p.mem.values()), sum(v != 0 for v in p.regs.values())):
            break
    # Words that are zero and could as well not be loaded.
    c = p.copy()
    c.mem = {k: v for k, v in c.mem.items() if v}
    c.regs = {k: v for k, v in c.regs.items() if v}
    if trial([c]):
        p = c
    return p


def listing(p):
    where, end = p.layout()
    out = []

    def loc(h):
        return "%d.%-2d" % (h >> 1, 32 * (h & 1))
    start, img = p.image()
    mem = dict(img)

    def hw(h):
        w = mem[h >> 1]
        return w & 0xffffffff if h & 1 else w >> 32
    for k in sorted(p.regs):
        if p.regs[k]:
            t = ""
            if k >= 16:
                v = p.regs[k]
                t = "  value %s%d.%d count %d refill %d%s" % ("-" if v >> 39 & 1 else "", v >> 46, v >> 40 & 63,
                                                              v >> 18 & G.A18, v & G.A18, " flag" if v >> 38 & 1 else "")
            elif k == 11:
                t = "  " + "+".join(G.IND.get(i, str(i)) for i in range(64) if p.regs[k] >> 63 - i & 1)
            out.append("  %-9s %016x%s" % (REGNAME[k], p.regs[k], t))
    for k in sorted(p.mem):
        if p.mem[k] and not G.TABLE <= k < G.SUBJ:
            out.append("  word %-5d %016x" % (k, p.mem[k]))
    if p.enable:
        t = [k for k in sorted(p.mem) if G.TABLE <= k < G.HANDLER and p.mem[k]]
        out.append("  interruption table at %d: %s" % (G.TABLE, ", ".join(
            "%d %s" % (k - G.TABLE, G.dis([p.mem[k] >> 32, p.mem[k] & 0xffffffff])) for k in t[:6]) + (" ..." if len(t) > 6 else "")))
        out.append("%s BE, the next half-word" % loc(start))
    for i in p.items:
        at = where[i.uid]
        h = [hw(at + k) for k in range(len(i.hws))]
        out.append("%s %-17s %s" % (loc(at), " ".join("%08x" % x for x in h), G.dis(h)))
    for a, hws, _ in p.subj:
        h = [hw(a * 2 + k) for k in range(len(hws))]
        out.append("%s %-17s %s   (a subject)" % (loc(a * 2), " ".join("%08x" % x for x in h), G.dis(h)))
    out.append("%s BD, $" % loc(end))
    return out


def deck(p, notes):
    """The program as a STRAP deck: tests/run_program.sh and emu/run_deck.py
    run it.  Words below 32 are loaded, not stored."""
    start, img = p.image()
    s = ["! " + n for n in notes]
    first, last = True, None
    for a, v in img:
        if a != last:
            s.append("        SLC, %d.0" % a)
        lab = "START   " if a * 2 == start else "        "
        s.append("%sDD(BU,64), (16)%016X" % (lab, v))
        last = a + 1
    s.append("        END, START")
    return "\n".join(s) + "\n"


def signature(p, m, e):
    """What a reduced difference is called: the instructions, and what
    differs."""
    d = []
    for w, a, b in diffs(m, e):
        if w == "IND":
            d.append("IND(model %s, emulator %s)" % (a, b))
        elif w.startswith("word"):
            d.append("storage")
        else:
            d.append(w if not w.startswith("X") else "index")
    return " ".join(kinds(p)) + " => " + ",".join(dict.fromkeys(d))


def parse(name):
    s, stage, n = name.split(":")
    return G.program(s, stage, int(n))


def show(mach, p):
    m, e, k = [x[0] for x in mach.run([p.image()])]
    print("\n".join(listing(p)))
    print("model: %s in %d clocks; emulator: %s in %d instructions" % (STATUS[m.status], m.count, STATUS[e.status], e.count))
    print("VERDICT: %s" % (verdicts(mach, [p], [m], [e], [k])[0] or "the same"))
    if m.flags:
        print("the model reported: %s" % ", ".join(
            n for i, n in enumerate(("a store ran ahead", "an indicator rose ahead", "a write LOST", "a store NOT held", "ECC")) if m.flags >> i & 1))
    if not same(m, e):
        print("%-12s %-20s %s" % ("DIFFERS", "model", "emulator"))
        for w, a, b in diffs(m, e):
            print("%-12s %-20s %s" % (w, a, b))
    return m, e, k


def hunt(mach, seed, stage, first, count, jobs, batch=400, on=None, want=("NEW", "NEW, only with look-ahead")):
    """Run programs first..first+count-1 of a stage.  Returns the counts and
    the list of differing programs."""
    c = collections.Counter()
    bad = []
    for a in range(first, first + count, batch):
        ps = [G.program(seed, stage, n) for n in range(a, min(a + batch, first + count))]
        ms, es, ks = mach.run([p.image() for p in ps], jobs)
        for p, m, e, k, v in zip(ps, ms, es, ks, verdicts(mach, ps, ms, es, ks, jobs)):
            c["programs"] += 1
            c["clocks"] += m.count
            c["instructions"] += e.count
            if m.status == 1 and e.status == 1:
                c["neither ended"] += 1
            if v:
                c[v] += 1
            if v in want:
                bad.append((p, m, e, k))
            if on:
                on(p, m, e)
    return c, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--build-emu", action="store_true")
    ap.add_argument("--seed", default="1")
    ap.add_argument("--stage", action="append", choices=G.STAGES)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=200, help="programs of each stage")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--reductions", type=int, default=12, help="differing programs of a stage to reduce")
    ap.add_argument("--show")
    ap.add_argument("--reduce")
    ap.add_argument("--deck", help="with --reduce: write the reduced program as a STRAP deck")
    ap.add_argument("--late", action="store_true", help="reduce the late interruptions too")
    ap.add_argument("--save", help="directory for the reduced decks")
    a = ap.parse_args()
    mach = Machines()
    if a.build or a.build_emu:
        t = time.time()
        mach.build_emu()
        if a.build:
            mach.build_model()
        print("built in %.0f s" % (time.time() - t))
        return 0
    for f in (mach.model, mach.emu):
        if not os.path.exists(f):
            print("fuzz_cpu: %s is not built; run --build" % f, file=sys.stderr)
            return 2
    if a.show:
        show(mach, parse(a.show))
        return 0
    if a.reduce:
        p = parse(a.reduce)
        p = reduce(mach, p, a.jobs)
        m, e, k = show(mach, p)
        if a.deck:
            with open(a.deck, "w") as f:
                f.write(deck(p, ["Reduced from %s by tests/fuzz_cpu.py." % a.reduce] + listing(p)
                             + ["DIFFERS: %s: model %s, emulator %s" % d for d in diffs(m, e)]))
        return 0
    fail = 0
    for stage in a.stage or G.STAGES:
        t = time.time()
        c, bad = hunt(mach, a.seed, stage, a.first, a.count, a.jobs,
                      want=("NEW", "NEW, only with look-ahead") + LATE * a.late)
        dt = time.time() - t
        print("%-7s seed %s %d-%d: %s; %.0f programs/s" % (stage, a.seed, a.first, a.first + a.count - 1,
              ", ".join("%s %d" % x for x in c.items()), c["programs"] / dt), flush=True)
        sigs = collections.defaultdict(list)
        for p, m, e, k in bad[:a.reductions]:
            q = reduce(mach, p, a.jobs)
            m, e, k = [x[0] for x in mach.run([q.image()])]
            sigs[signature(q, m, e)].append(q)
        for s, qs in sorted(sigs.items(), key=lambda x: -len(x[1])):
            print("   %3d  %s   [%s]" % (len(qs), s, qs[0].name), flush=True)
            if a.save:
                q = qs[0]
                m, e, k = [x[0] for x in mach.run([q.image()])]
                with open(os.path.join(a.save, q.name.replace(":", "_") + ".strap"), "w") as f:
                    f.write(deck(q, ["Reduced from %s by tests/fuzz_cpu.py." % q.name] + listing(q)
                                 + ["DIFFERS: %s: model %s, emulator %s" % d for d in diffs(m, e)]))
        fail |= bool(bad)
    return int(fail)


if __name__ == "__main__":
    sys.exit(main())
