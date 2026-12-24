#!/usr/bin/env python3
"""inject.py -- is the sweep discriminating?  Plant one bug at a time in a
COPY of the emulator's source, build the copy, sweep, and print which
sections stop passing.  The work tree and its build are never touched.

Usage: ./inject.py [NUMBER ...]     (all of them by default)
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
]


def sweep(binary=None):
    env = dict(os.environ)
    if binary:
        env["STRETCH_EMU"] = binary
    out = subprocess.run([sys.executable, os.path.join(HERE, "sweep.py")], env=env,
                         capture_output=True, text=True).stdout
    return {m[2]: m[1] for m in re.finditer(r"^(PASS|PASS-PARTIAL|FAIL|UNSUPPORTED|NO-ASSEMBLE|CRASH) +\S+ (\S+)", out, re.M)}


def main():
    want = [int(a) for a in sys.argv[1:]] or range(1, len(BUGS) + 1)
    base = sweep()
    with tempfile.TemporaryDirectory() as tmp:
        for d in ("Cargo.toml", "Cargo.lock"):
            shutil.copy(os.path.join(HERE, d), tmp)
        for k in want:
            what, name, old, new = BUGS[k - 1]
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
            got = sweep(os.path.join(tmp, "target", "release", "stretch-emu"))
            lost = [m for m in base if base[m].startswith("PASS") and not got.get(m, "").startswith("PASS")]
            print(f"{k}. {what}: {len(lost)} lost: {' '.join(lost)}", flush=True)


if __name__ == "__main__":
    main()
