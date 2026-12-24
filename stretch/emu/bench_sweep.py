#!/usr/bin/env python3
"""bench_sweep.py -- the sections of tests/run_tests.sh that simulate but do
not call run_program.sh themselves (MCP's boots, the loaders, the input-output
benches, the checkers), each run through with_emu.sh.  sweep.py has the rest.

A section belongs here when the script it runs builds a bench with bsc or
calls run_program.sh, itself or through another runner.  Nothing is listed by
name and no expected value is changed.

Outcomes: PASS; PASS-PARTIAL (the same, but something was SKIPPED: a clock
bound, a count); FAIL; UNSUPPORTED (a hand-written Bluespec testbench, or a
model feature the emulator has not); TIMEOUT.

Usage: ./bench_sweep.py [-v] [-l] [--timeout=SECONDS] [--not=TEXT] [TEXT ...]
Only sections whose name or command contains one of the TEXTs; --not= leaves
sections out; -l lists them;
-v prints the whole output of each.
"""
import collections
import os
import re
import shlex
import subprocess
import sys
import time

import sweep

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = sweep.TESTS


def simulating():
    """The scripts of tests/ that end up running the model."""
    text = {}
    for n in os.listdir(TESTS):
        if n.endswith((".sh", ".py")) and n != "run_tests.sh":
            with open(os.path.join(TESTS, n), errors="replace") as fh:
                text[n] = "\n".join(l for l in fh.read().split("\n") if not l.startswith("#"))
    sim = {n for n, t in text.items() if "Cellar/bsc/" in t or "run_program.sh" in t}
    while True:
        more = {n for n, t in text.items() if n not in sim and
                (any("/" + s in t for s in sim) if n.endswith(".sh") else
                 any(m + ".py" in sim for m in re.findall(r"^\s*(?:import|from) (\w+)", t, re.M)))}
        if not more:
            return sim
        sim |= more


def sections():
    """(name, environment, script, arguments)"""
    with open(os.path.join(TESTS, "run_tests.sh")) as fh:
        text = fh.read()
    stmts = list(sweep.statements(text, everything=True))
    sim = simulating()
    for name, argv in sweep.expand(stmts, "-e"):   # as run_tests.sh: a name may hold a $
        env, k = {}, 0
        if argv[0] == "env":
            k = 1
        while k < len(argv) and re.match(r"\w+=", argv[k]):
            a, v = argv[k].split("=", 1)
            env[a] = v
            k += 1
        argv = argv[k:]
        if argv and argv[0] in ("python3", "sh", "bash"):
            argv = argv[1:]
        if argv and argv[0] != "-c" and not argv[0].endswith("run_program.sh") \
                and os.path.basename(argv[0]) in sim:
            yield name, env, os.path.basename(argv[0]), argv[1:]


def main():
    verbose = "-v" in sys.argv
    limit = 1800
    want, unwanted = [], []
    for a in sys.argv[1:]:
        if a.startswith("--timeout="):
            limit = float(a[10:])
        elif a.startswith("--not="):
            unwanted.append(a[6:])
        elif a not in ("-v", "-l"):
            want.append(a)
    count = collections.Counter()
    for name, env, prog, args in sections():
        cmd = " ".join([prog] + [shlex.quote(a) for a in args])
        if want and not any(w in name + " " + cmd for w in want):
            continue
        if any(w in name + " " + cmd for w in unwanted):
            continue
        if "-l" in sys.argv:
            print(f"{cmd}    {name}")
            continue
        t0 = time.time()
        try:
            r = subprocess.run([os.path.join(HERE, "with_emu.sh"), prog] + args,
                               env=dict(os.environ, **env), stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, errors="replace", timeout=limit)
            out, code = r.stdout, r.returncode
        except subprocess.TimeoutExpired as e:
            out, code = (e.stdout or b"").decode(errors="replace"), "TIMEOUT"
        spent = time.time() - t0
        lines = out.split("\n")
        npass = sum(l.startswith("PASS") for l in lines)
        kind = {0: "PASS-PARTIAL" if any(l.startswith("SKIPPED") for l in lines) else "PASS",
                3: "UNSUPPORTED", "TIMEOUT": "TIMEOUT"}.get(code, "FAIL")
        count[kind] += 1
        why = [l for l in lines if l.startswith("UNSUPPORTED")][:1] if kind == "UNSUPPORTED" else []
        print(f"{kind:12} {spent:6.1f} s  {npass:4} PASS lines  {cmd}" + "".join("  -- " + w[12:] for w in why), flush=True)
        if verbose:
            print(out)
        elif kind == "FAIL":
            for l in ([l for l in lines if l.startswith("FAIL")] or lines[-6:])[:8]:
                print("      " + l[:300])
    if count:
        print(f"\n{sum(count.values())} sections: " + ", ".join(f"{k} {v}" for k, v in sorted(count.items())))


if __name__ == "__main__":
    main()
