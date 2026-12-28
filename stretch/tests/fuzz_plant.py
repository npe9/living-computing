#!/usr/bin/env python3
"""fuzz_plant.py -- is the random tester discriminating?  Plant one fault at a
time in a scratch COPY and count the programs until fuzz_cpu.py sees it.

    python3 tests/fuzz_plant.py --work DIR --build          # the copies, both machines
    python3 tests/fuzz_plant.py --work DIR [--limit 20000] [M3 E7 ...]

The work tree is only read.  The M faults are in the Bluespec model: ONE scratch
build holds them all, each behind `fzF(n)`, a C function that returns FZ_FAULT
from the environment, so one is on at a time and none by default.  The E
faults are in the emulator, each its own build of a few seconds.

A program counts as catching a fault when it differs with the fault and does not
without it.  Programs are taken from all stages in turn, seed "plant".
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuzz_cpu as F                                    # noqa: E402
import fuzz_gen as G                                    # noqa: E402

# (name, what, file of bsv/, old, new)
MODEL = [
    ("M1", "FP: a noisy normalizing shift leaves the first vacated place zero", "StretchFP.bsv",
     "if (noisy) w = w | ((96'b1 << nz) - 1);", "if (noisy) w = w | (((96'b1 << nz) - 1) >> (fzF(1) ? 1 : 0));"),
    ("M2", "FP: XPL misses exponents 64 to 127", "StretchFP.bsv",
     "else if (res.em[8:6] != 0) return 5'b00010;", "else if (res.em[8:6] != 0 && !(fzF(2) && res.em[8:7] == 0)) return 5'b00010;"),
    ("M3", "VFL compare: minus zero is below plus zero", "StretchALU.bsv",
     "Bit#(1) as = (a.mag == 0) ? 0 : a.sign;", "Bit#(1) as = (a.mag == 0 && !fzF(3)) ? 0 : a.sign;"),
    ("M4", "connectives: the left-zeros count of a zero result is 0", "StretchALU.bsv",
     "return truncate((hi == 0) ? width : (width - hi));", "return truncate((hi == 0) ? (fzF(4) ? 0 : width) : (width - hi));"),
    ("M5", "decimal: a digit sum of ten makes no carry", "StretchSAU.bsv",
     "if (s > 9) return tuple2(truncate(s - 10), 1);", "if (s > (fzF(5) ? 10 : 9)) return tuple2(truncate(s - 10), 1);"),
    ("M6", "VFL: the data flags of a 3-bit sign byte are one place off", "StretchALU.bsv",
     "3: return {raw[1:0], 1'b0};", "3: return fzF(6) ? {1'b0, raw[1:0]} : {raw[1:0], 1'b0};"),
    ("M7", "VFL: a minus second index is added", "StretchExecute.bsv",
     "Bit#(16) r = (x.sign == 1) ? (f - d) : (f + d);", "Bit#(16) r = (x.sign == 1 && !fzF(7)) ? (f - d) : (f + d);"),
    ("M8", "addresses: a difference below zero is not recomplemented", "StretchExecute.bsv",
     "return SignedEA { sign: 1, mag: x.addr - raw };", "return SignedEA { sign: 1, mag: fzF(8) ? raw - x.addr : x.addr - raw };"),
    ("M9", "protection: the upper boundary is inside the area", "StretchExecute.bsv",
     "Bool inArea = (a >= lower) && (a < upper);", "Bool inArea = (a >= lower) && (a < upper || (fzF(9) && a == upper));"),
    ("M10", "progressive indexing: V-ICR and V+ICR do not refill at count zero", "StretchExecute.bsv",
     "return tuple2(px, progressive && (low == 3 && px.count == 0));", "return tuple2(px, progressive && !fzF(10) && (low == 3 && px.count == 0));"),
    ("M11", "recovery: a word changed twice ahead gets back its second-to-last contents", "StretchRecovery.bsv",
     "if (in[k] &&& e[k].a matches tagged Valid {.ja, .va} &&& ja == fromInteger(j)) w = tagged Valid va;",
     "if (in[k] &&& e[k].a matches tagged Valid {.ja, .va} &&& (ja == fromInteger(j) && !(fzF(11) && isValid(w)))) w = tagged Valid va;"),
    ("M12", "index indicators: minus zero is XVLZ", "StretchExecute.bsv",
     "Word64 i3 = setBit(i2,  ind_XVLZ, pack(x.sign == 1 && !z));", "Word64 i3 = setBit(i2,  ind_XVLZ, pack(x.sign == 1 && (!z || fzF(12))));"),
    ("M13", "decimal store: PF does not see the first digit past the field", "StretchALU.bsv",
     "if (at >= unpack(zeroExtend(len_)) && digit != 0) pf = True;",
     "if (at >= unpack(zeroExtend(len_)) && digit != 0 && !(fzF(13) && at == unpack(zeroExtend(len_)))) pf = True;"),
    ("M14", "TRANSMIT: a protected SWAP source is not seen", "StretchExecute.bsv",
     "else if (swap && (s || d)) return", "else if (swap && ((s && !fzF(14)) || d)) return"),
    ("M15", "storage: a read goes ahead of the store made in the same clock", "StretchStorage.bsv",
     "&& !isValid(newStore) && !isValid(storeTailW.wget)) begin", "&& (fzF(15) || !isValid(newStore)) && !isValid(storeTailW.wget)) begin"),
    ("M16", "instruction fetch: a store into a prefetched word is not noticed", "StretchIBox.bsv",
     "&& (ny[k].valid || ny[k].pending)) begin", "&& (ny[k].valid || ny[k].pending) && !fzF(16)) begin"),
]

# (name, what, file of emu/src/, old, new)
EMU = [
    ("E1", "FP add: PSH at 48 or more, not more than 48", "exec.rs",
     "(a48.exp() - op.exp()).abs() > 48;", "(a48.exp() - op.exp()).abs() >= 48;"),
    ("E2", "FP: SRD's rounding one is a place too low", "exec.rs", "let s = a96.frac + (1 << 47);", "let s = a96.frac + (1 << 46);"),
    ("E3", "FP: SLO's exponent is 47 less", "exec.rs", "res.gen = bump(&mut n, -48);", "res.gen = bump(&mut n, -47);"),
    ("E4", "FP: SHF right by 96 or more leaves the fraction", "exec.rs", "if sh == 96 { 0 } else { n.frac >> sh }", "if sh == 96 { n.frac } else { n.frac >> sh }"),
    ("E5", "KR sets AE when AH is off", "exec.rs", "0b10101 => if ind.get(AH) && c < 0", "0b10101 => if c < 0"),
    ("E6", "VFL *: the product stands at offset 19", "exec.rs", "(sm.mag & vfl::mask(48)) << 20 };", "(sm.mag & vfl::mask(48)) << 19 };"),
    ("E7", "VFL /: the remainder's sign is plus", "exec.rs", "((x % y) as u64) << 4 | (acc.sign as u64) << 3", "((x % y) as u64) << 4"),
    ("E8", "VFL ST binary: no PF", "exec.rs", "ind.on(PF, above0 != 0);", "ind.on(PF, false);"),
    ("E9", "VFL: a crossing field's second word is not stored", "exec.rs", "if cross { self.wr.push((w1, new as u64)); }", ""),
    ("E10", "LCV: PF one digit late", "exec.rs", "nd * 4 + off > 128 }", "nd * 4 + off > 132 }"),
    ("E11", "connective: a partial high byte takes part whole", "vfl.rs", "let bm: u128 = if w == b { 0xff }", "let bm: u128 = if w <= b { 0xff }"),
    ("E12", "V+CR: indicators after the refill, not before", "exec.rs",
     "                    d.ind = index_ind(d.ind, &n);\n                    d.ix = Some((j, Ix::unpack(self.read(n.refill))));\n                    return;\n                }\n            }\n            8..=11",
     "                    let q = Ix::unpack(self.read(n.refill));\n                    d.ind = index_ind(d.ind, &q);\n                    d.ix = Some((j, q));\n                    return;\n                }\n            }\n            8..=11"),
    ("E13", "SVA into a half-word instruction keeps one address bit", "exec.rs", "_ => x.val >> 5 << 13 | h & 0x1fff,", "_ => x.val >> 6 << 14 | h & 0x3fff,"),
    ("E14", "RNX does not name the new word in $X0", "exec.rs", "let x0 = Ix { refill: new, ..self.ix(0) };", "let x0 = self.ix(0);"),
    ("E15", "CB: V+1/2 adds a whole word", "exec.rs", "1 => x.add(32, false)", "1 => x.add(64, false)"),
    ("E16", "BB: the bit is set although the branch address is invalid", "exec.rs", "if m != 0 && !if_supp && !exe && !ad {", "if m != 0 && !if_supp && !exe {"),
    ("E17", "SIC stores the address of itself, not of the next", "exec.rs", "int_ic.unwrap_or(fall) << 13", "int_ic.unwrap_or(pc) << 13"),
    ("E18", "a backward TRANSMIT goes forward", "machine.rs", "let d = if x.back { A18 } else { 1 };", "let d = 1;"),
    ("E19", "SWAP writes one side only", "machine.rs", "self.write(x.dst, v); self.write(x.src, o); }", "self.write(x.dst, v); let _ = o; }"),
    ("E20", "EXIC: the counter is stepped by a full word always", "exec.rs", "let step = 1 + is_full(self.half(sa)) as u32;", "let step = 2;"),
    ("E21", "EX: a branch does not set EXE", "exec.rs", "ind.put(EXE, true);\n        if Self", "if Self"),
    ("E22", "an uninstalled FP operand is not AD", "exec.rs", "if ea >= WORDS && !imm { ind.put(AD, true); return; }", "if ea >= WORDS && !imm { return; }"),
    ("E23", "a second interruption indicator is lost with the first", "machine.rs", "i.put(n, false);\n", "i.put(n, false); i.0 &= !due;\n"),
    ("E24", "an EX in the disabled state permits no interruption at its end", "machine.rs", "let due = if self.enabled || ended {", "let _ = ended; let due = if self.enabled {"),
]


def plant(path, old, new):
    s = open(path).read()
    n = s.count(old)
    if n != 1:
        raise SystemExit("fuzz_plant: %d places for %r in %s" % (n, old, path))
    open(path, "w").write(s.replace(old, new))


def tree(work, name):
    """A copy of what the two machines are built from."""
    t = os.path.join(work, name)
    shutil.rmtree(t, ignore_errors=True)
    skip = shutil.ignore_patterns("build*", "simbuild*", "target", "__pycache__", "*_sim*")
    os.makedirs(t + "/tests")
    for d in ("bsv", "emu", "tests/fuzz"):
        shutil.copytree(os.path.join(F.STRETCH, d), os.path.join(t, d), ignore=skip)
    return t


def model_copy(work):
    t = tree(work, "model")
    for _, _, f, old, new in MODEL:
        plant(os.path.join(t, "bsv", f), old, new)
    with open(os.path.join(t, "bsv", "FzFault.bsv"), "w") as f:
        f.write('package FzFault;\nimport "BDPI" function Bit#(8) fz_fault();\n'
                "function Bool fzF(Integer n) = (fz_fault() == fromInteger(n));\nendpackage\n")
    for f in {x[2] for x in MODEL}:
        p = os.path.join(t, "bsv", f)
        s = open(p).read()
        at = re.search(r"^package \w+;", s, re.M).end()
        open(p, "w").write(s[:at] + " import FzFault::*;" + s[at:])
    with open(os.path.join(t, "tests", "fuzz", "fuzz_model.cpp"), "a") as f:
        f.write('\nextern "C" unsigned char fz_fault() {\n'
                '  static int n = [] { const char *e = getenv("FZ_FAULT"); return e ? atoi(e) : 0; }();\n  return n;\n}\n')
    return F.Machines(t, os.path.join(work, "out-model"))


def programs(limit, batch=320):
    per = batch // len(G.STAGES)
    n = 0
    while n * len(G.STAGES) < limit:
        yield [G.program("plant", s, k) for k in range(n, n + per) for s in G.STAGES]
        n += per


BASE = {}        # batch number -> (programs, images, records without a fault, which agree)


def baseline(base, n, ps, jobs):
    if n not in BASE:
        im = [p.image() for p in ps]
        m, e, k = base.run(im, jobs)
        BASE[n] = ps, im, m, e, [F.verdict(*z) == "" for z in zip(m, e, k)]
    return BASE[n]


def first_catch(base, bad, in_model, limit, jobs):
    """How many programs until one differs with the fault only; its name and
    how many of that batch did."""
    seen = 0
    for n, ps in enumerate(programs(limit)):
        ps, im, m0, e0, ok = baseline(base, n, ps, jobs)
        m1, e1, _ = bad.run(im, jobs, emu_only=not in_model)
        m1, e1 = (m1, e0) if in_model else (m0, e1)
        hit = [i for i in range(len(ps)) if ok[i] and not F.same(m1[i], e1[i])]
        if hit:
            return seen + hit[0] + 1, ps[hit[0]].name, len(hit)
        seen += len(ps)
    return None, None, 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True)
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--limit", type=int, default=32000)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("faults", nargs="*")
    a = ap.parse_args()
    base = F.Machines()
    if a.build:
        m = model_copy(a.work)
        m.build_model()

        return 0
    caught = total = 0
    for name, what, f, old, new in MODEL + EMU:
        if a.faults and name not in a.faults:
            continue
        if name[0] == "M":
            mach = F.Machines(os.path.join(a.work, "model"), os.path.join(a.work, "out-model"))
            os.environ["FZ_FAULT"] = name[1:]
        else:
            os.environ.pop("FZ_FAULT", None)
            t = tree(a.work, "emu-" + name)
            plant(os.path.join(t, "emu", "src", f), old, new)
            mach = F.Machines(t, os.path.join(a.work, "out-" + name))
            mach.cargo(t, "emu")
            mach.known = base.known
            mach.model = base.model
        n, prog, k = first_catch(base, mach, name[0] == "M", a.limit, a.jobs)
        total += 1
        caught += n is not None
        print("| %s | %s | %s |" % (name, what, "%d (`%s`; %d of its batch of 320)" % (n, prog, k) if n else "NOT CAUGHT in %d" % a.limit), flush=True)
        if name[0] == "E":
            shutil.rmtree(os.path.join(a.work, "emu-" + name), ignore_errors=True)
            shutil.rmtree(os.path.join(a.work, "out-" + name), ignore_errors=True)
    print("caught %d of %d" % (caught, total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
