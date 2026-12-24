#!/usr/bin/env python3
"""run_deck.py -- assemble a STRAP deck and run it on the functional
emulator (stretch/emu), with run_program.sh's own arguments:

    ./run_deck.py ../decks/problem_2_1.strap StretchProblem21Tb \\
        "DOG_rotated:32=0x91a2b3c4d5e6f780"

A DEVELOPMENT AID, NOT A VERDICT.  The Bluespec suite is the oracle; this
emulator models no time.  See README.md.

The assembling and the argument parsing ARE tests/gen_tb.py's: its own
command-line block is run here with generate() replaced by a function that
keeps the arguments instead of writing a testbench, so an argument cannot
mean one thing there and another here.

An argument the emulator has no counterpart for is printed as SKIPPED and is
never counted as a pass (cycle counts, storage-read counts, ECC counts), or,
when the program's own run depends on it (planted ECC errors, the operator at
the console), stops the run as UNSUPPORTED.

Extra arguments: --trace (every instruction, on stderr); --cap=N (instruction
cap; STEPS= counts clocks and is not used); --manual (where a Reference Manual
page and the Bluespec model differ, follow the page; the default follows the
model, and either way a program that meets such a case gets a NOTE).
Exit: 0 pass, 1 fail, 2 does not assemble or bad input, 3 UNSUPPORTED.
"""
import ast
import contextlib
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE, "..", "tests")
# STRETCH_EMU: another build (inject.py's), so an injection never touches this one.
BINARY = os.environ.get("STRETCH_EMU") or os.path.join(HERE, "target", "release", "stretch-emu")
CAP = 20_000_000


class Unsupported(Exception):
    pass


def parse(argv):
    """gen_tb.py's own __main__ block over `argv`; returns generate()'s
    positional and keyword arguments."""
    for p in (TESTS, os.path.join(HERE, "..", "strap")):
        if p not in sys.path:
            sys.path.insert(0, p)
    path = os.path.join(TESTS, "gen_tb.py")
    with open(path) as fh:
        tree = ast.parse(fh.read(), path)
    is_main = lambda n: isinstance(n, ast.If) and ast.unparse(n.test) == "__name__ == '__main__'"
    main = [n for n in tree.body if is_main(n)]
    assert len(main) == 1, "gen_tb.py no longer has one __main__ block"
    got = []
    ns = {"__name__": "gen_tb", "__file__": path}
    defs = ast.Module([n for n in tree.body if not is_main(n)], [])
    exec(compile(defs, path, "exec"), ns)
    import inspect
    sig = inspect.signature(ns["generate"])

    def keep(*a, **k):
        b = sig.bind(*a, **k)
        b.apply_defaults()
        got.append(b.arguments)
        return ""
    ns["generate"] = keep
    old = sys.argv
    sys.argv = ["gen_tb.py"] + argv
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(ast.Module(main[0].body, []), path, "exec"), ns)
    finally:
        sys.argv = old
    return got[0]


def address_names():
    """The names a check's address may use: StretchTypes.bsv's WordAddr
    constants, read from it, and addrIndex(j)."""
    import re
    with open(os.path.join(HERE, "..", "bsv", "StretchTypes.bsv")) as fh:
        names = {n: int(v) for n, v in re.findall(r"^WordAddr (\w+)\s*=\s*(\d+);", fh.read(), re.M)}
    names["addrIndex"] = lambda j: names["addrIndexBase"] + j
    names["__builtins__"] = {}
    return names


def script(g, argv, cap, trace, manual):
    """The emulator's input, and the SKIPPED lines."""
    skipped, out = [], []
    given = lambda k: any(a.startswith(k) for a in argv)
    for key, why in (("ecc_flips", "planted ECC errors (ECCFLIP=)"),
                     ("console_actions", "the operator's console keys and typing (CON=)"),
                     ("console_neutral", "console keys in the neutral position (CNEUTRAL=)"),
                     ("reader_deck", "a reader deck with refills")):
        if g[key]:
            raise Unsupported(why)
    if g["cycle_bound"] is not None or g["cycle_window"] is not None:
        skipped += [a for a in argv if a.startswith("CYCLES")]
    skipped += [a for a in argv if a.startswith(("MEMREADS=", "ECCCOR=", "ECCUNC=", "CL:"))]
    prog = g["prog"]
    h = lambda v: format(v & (2 ** 64 - 1), "x")
    for a, v in sorted(prog.words.items()):
        out.append(f"word {a} {h(v)}")
    out.append(f"start {prog.end_pc}")
    out.append(f"cap {cap}")
    if trace:
        out.append("trace")
    if manual:
        out.append("manual")
    if g["wait_for_io"]:
        out.append("waitio")
    if g["stop_at_pc"] is not None:
        out.append(f"stopat {g['stop_at_pc']} {g['stop_at_pc_hits']}")
    sig = g["operator_signal"]
    for s in ([sig] if isinstance(sig, tuple) else sig or []):
        if len(s) > 3:
            raise Unsupported("an operator action with an arrival count")
        out.append("opsig " + " ".join(map(str, s)))
    if g["tape_ready"] is not None:
        out.append(f"tapeready {g['tape_ready']}")
    for key, what in (("reader_image", "reader"), ("tape_image", "tape"), ("console_switches", "switch")):
        for i, v in enumerate(g[key] or []):
            out.append(f"{what} {i} {h(v)}")
    names = address_names()
    for label, expr, want in g["checks"]:
        # gen_tb.py pastes the expression into the testbench; the suite's are
        # integers, sums and the names above, which Python reads alike.
        out.append(f"check {eval(expr, names)} {h(want)} {label}")
    for what, key in (("pcheck", "printer_checks"), ("tcheck", "tape_checks")):
        for label, i, want in g[key] or []:
            out.append(f"{what} {i} {h(want)} {label}")
    if g["mem_dump"]:
        out.append("dump %d %d" % g["mem_dump"])
    if g["pc_check"] is not None:
        out.append(f"pc {g['pc_check']}")
    return "\n".join(out) + "\n", skipped


def run(argv, cap=CAP, trace=False, manual=False):
    """(exit code, stdout text, stderr text)."""
    if not os.path.exists(BINARY):
        raise SystemExit("build it first: cd stretch/emu && cargo build --release")
    try:
        with contextlib.redirect_stderr(io.StringIO()) as err:
            g = parse(argv)
    except SystemExit as e:
        return 2, err.getvalue() + (f"error: {e}\n" if str(e) != "1" else ""), ""
    try:
        text, skipped = script(g, argv[2:], cap, trace, manual)
    except Unsupported as e:
        return 3, f"UNSUPPORTED {e}\n", ""
    head = "".join(f"SKIPPED {s} (not modelled; not checked)\n" for s in skipped)
    r = subprocess.run([BINARY], input=text, capture_output=True, text=True)
    return r.returncode, head + r.stdout, r.stderr


def main():
    trace, manual, cap, argv = False, False, CAP, []
    for a in sys.argv[1:]:
        if a == "--trace":
            trace = True
        elif a == "--manual":
            manual = True
        elif a.startswith("--cap="):
            cap = int(a[6:], 0)
        else:
            argv.append(a)
    if len(argv) < 2:
        raise SystemExit(__doc__)
    code, out, err = run(argv, cap, trace, manual)
    sys.stderr.write(err)
    sys.stdout.write(out)
    sys.exit(code)


if __name__ == "__main__":
    main()
