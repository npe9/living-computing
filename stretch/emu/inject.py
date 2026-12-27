#!/usr/bin/env python3
"""inject.py -- is the sweep discriminating?  Plant one bug at a time in a
COPY of the emulator's source, build the copy, sweep, and print which
sections stop passing.  The work tree and its build are never touched.

Usage: ./inject.py [NUMBER ...]     (all of them by default; the second
group, 15-24, is judged by the MCP and tape checks, not by the sweep)
Results as observed are recorded in README.md.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# (what, file, the text, what it becomes); each text occurs exactly once.
BUGS = [
    ("LVNI loads a plus sign", "exec.rs", "n.val = v24; n.neg = code >> 3 == 1; }", "n.val = v24; n.neg = false; }"),
    ("CBR never refills", "exec.rs", "if refill && x.count == 0 {", "if refill && x.count == 0 && false {"),
    ("VFL: the second I field is ignored", "exec.rs", "if a.i2 != 0 {", "if a.i2 != 0 && false {"),
    ("a crossing field's second word is not stored", "exec.rs",
     "if cross { self.wr.push((w1, new as u64)); }", "if cross && false { self.wr.push((w1, new as u64)); }"),
    ("a decimal carry is lost", "vfl.rs", "{ c = 1; s - 10 }", "{ c = 0; s - 10 }"),
    ("connective 0100 and 0010 exchanged", "vfl.rs", "if c & 4 != 0 { r |= !m & a; }\n    if c & 2 != 0 { r |= m & !a; }",
     "if c & 2 != 0 { r |= !m & a; }\n    if c & 4 != 0 { r |= m & !a; }"),
    ("FP: PSH at 48 or more, not more than 48", "fp.rs", "r.psh = ad > 48;", "r.psh = ad >= 48;"),
    ("FP: noisy mode shifts zeros in when normalizing", "fp.rs", "if noisy { w |=", "if noisy && false { w |="),
    ("D/: the 49th quotient bit is always 0", "fp.rs", "r.q49 = if ovf { q & 1 == 1 } else { rem * 2 >= vf };", "r.q49 = false;"),
    ("the interrupting indicator is not turned off", "machine.rs", "i.put(n, false);", "i.put(n, true);"),
    ("the upper boundary is inside the protected area", "machine.rs", "a >= lower && a < upper", "a >= lower && a <= upper"),
    ("a program store into word 4 keeps its data", "machine.rs", "4 => self.r[4] = 0,", "4 => self.r[4] = v,"),
    ("the left-zeros count is one too many", "exec.rs", "(width - (128 - val.leading_zeros())) as u8", "(width + 1 - (128 - val.leading_zeros())) as u8"),
    ("BEW never waits for an interruption", "machine.rs", "if halted && !(self.wait_io", "if halted && !(false && self.wait_io"),
]
# The same for the machine MCP needs: each of these is judged by CHECKS, not
# by the sweep.
MCP_BUGS = [
    ("the oscillator never pulses", "machine.rs", "                self.pulse();", "                self.osc_next += self.osc;"),
    ("the oscillator is eight times as fast", "machine.rs", "self.osc_next += self.osc;", "self.osc_next += self.osc / 8;"),
    ("a chained control word is not fetched", "io.rs", "} else if cw.get(CHAIN) && !(x.dev == TAPE && x.fill) {", "} else if false && cw.get(CHAIN) {"),
    ("IPL's word 4 is stored as a program stores it", "io.rs", "if x.ipl.is_some() { self.load(x.mem, v) }", "if x.ipl.is_some() && x.mem != 4 { self.load(x.mem, v) }"),
    ("every unit uses the common reel", "io.rs", "&mut self.reels[self.unit_reel[self.tape_unit as usize]]", "&mut self.reels[0]"),
    ("a WRITE ends one word further, not two", "io.rs", "if x.write && !x.fill { cw.set_addr(cw.addr() + 2); }", "if x.write && !x.fill { cw.set_addr(cw.addr() + 1); }"),
    ("the end of the medium is not reported", "io.rs", "cw.put(CW_EE, true);\n                if !x.seop", "if !x.seop"),
    ("the operator's channel signal is lost", "io.rs", "{ self.cw[k].put(CW_CS, true); }", "{ self.cw[k].put(CW_CS, false); }"),
    ("a rewound unit never signals", "io.rs", "self.operator_signal(CHANNELS[TAPE], Some(u));", "let _ = u;"),
    ("a card is read twice", "io.rs", "self.io.reader_pos = x.at + 1;", "self.io.reader_pos = x.at / 30 * 30;"),
]
# Reference Manual pp.50-53, 118, 121 (fidelity_plan.md A13): judged by the sweep.
A13_BUGS = [
    ("LOCATE is not rejected by a busy channel", "io.rs", "if base < 4 &&", "if base < 3 &&"),
    ("RELEASE SEOP leaves a waiting EOP", "io.rs", "cw.put(CW_EOP, !seop);", "if !seop { cw.put(CW_EOP, true); }"),
    ("no interruption after an EX while disabled", "machine.rs", "if self.enabled || ended {", "if self.enabled || ended && false {"),
    ("no monitoring in an EX while disabled", "machine.rs", "self.enabled || self.in_exec_op)", "self.enabled)"),
    ("the first level's counter is monitored too", "exec.rs", "if self.violates(pw) {", "if self.in_area(pw) {"),
    ("EX runs a protected subject, IF masked on", "exec.rs", "|| prot && on && !exic", "|| false"),
    ("EXIC runs a protected subject, IF masked on", "exec.rs", "if self.in_area(sa >> 1) && self.masked_on(IF) {", "if false {"),
    ("EXE hides the branch address's AD and IF", "exec.rs", "ind.put(EXE, true);\n        if ", "ind.put(EXE, true);\n        if true {} else if "),
    ("EXE hides the refill address's DF", "exec.rs", "                    o.alarm = o.ind;\n", ""),
    ("AD beside IF whatever IF's mask bit", "exec.rs", "w >= WORDS && !(prot && on)", "w >= WORDS"),
    ("no channel busy reject", "io.rs", "if base < 4 && cw.0 & STATUS != 0 {", "if false && base < 4 {"),
    ("an EX chain has no time limit but 100,000 links", "exec.rs", "if links > 1000 { d.ind.put(USA, true); return Ok(d); }", "if links > 100000 { return Ok(d); }"),
]
CHECKS = [["with_emu.sh", "run_ipl_test.sh"], ["with_emu.sh", "check_tape_reels.py"],
          ["with_emu.sh", "run_tape_test.sh"], ["with_emu.sh", "run_mcp_start_test.sh"], ["check_jobs.py"],
          ["check_fortran_jobs.py", "chitran"]]


def sweep(binary=None):
    env = dict(os.environ)
    if binary:
        env["STRETCH_EMU"] = binary
    out = subprocess.run([sys.executable, os.path.join(HERE, "sweep.py")], env=env,
                         capture_output=True, text=True).stdout
    return {m[2]: m[1] for m in re.finditer(r"^(PASS|PASS-PARTIAL|FAIL|UNSUPPORTED|NO-ASSEMBLE|CRASH) +\S+ (\S+)", out, re.M)}


def checks(binary=None):
    """What the checks say: {check: 'N FAIL' or 'PASS'}."""
    env = dict(os.environ)
    if binary:
        env["STRETCH_EMU"] = binary
    out = {}
    for c in CHECKS:
        r = subprocess.run([os.path.join(HERE, c[0])] + c[1:], env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, errors="replace")
        n = sum(l.startswith("FAIL") for l in r.stdout.split("\n"))
        out[c[-1]] = f"{n} FAIL" if n else "PASS" if r.returncode == 0 else f"exit {r.returncode}"
    return out


def main():
    ALL = BUGS + MCP_BUGS + A13_BUGS
    by_checks = range(len(BUGS) + 1, len(BUGS + MCP_BUGS) + 1)
    want = [int(a) for a in sys.argv[1:]] or range(1, len(ALL) + 1)
    base = sweep() if any(k not in by_checks for k in want) else {}
    if any(k in by_checks for k in want):
        good = checks()
        print("control: " + ", ".join(f"{k} {v}" for k, v in good.items()), flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        for d in ("Cargo.toml", "Cargo.lock"):
            shutil.copy(os.path.join(HERE, d), tmp)
        for k in want:
            what, name, old, new = ALL[k - 1]
            shutil.rmtree(os.path.join(tmp, "src"), ignore_errors=True)
            shutil.copytree(os.path.join(HERE, "src"), os.path.join(tmp, "src"))
            path = os.path.join(tmp, "src", name)
            with open(path) as fh:
                text = fh.read()
            assert text.count(old) == 1, (what, text.count(old))
            with open(path, "w") as fh:
                fh.write(text.replace(old, new))
            env = dict(os.environ, CARGO_TARGET_DIR=os.path.join(tmp, "target"))
            r = subprocess.run(["cargo", "build", "-q", "-j1", "--release"], cwd=tmp, env=env, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"{what}: does not build\n{r.stderr}")
            binary = os.path.join(tmp, "target", "release", "stretch-emu")
            if k in by_checks:
                got = checks(binary)
                print(f"{k}. {what}: " + (", ".join(f"{c} {v}" for c, v in got.items() if v != good[c]) or "NOT CAUGHT"), flush=True)
                continue
            got = sweep(binary)
            lost = [m for m in base if base[m].startswith("PASS") and not got.get(m, "").startswith("PASS")]
            print(f"{k}. {what}: {len(lost)} lost: {' '.join(lost)}", flush=True)


if __name__ == "__main__":
    main()
