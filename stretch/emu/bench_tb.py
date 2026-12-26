"""bench_tb.py -- tests/gen_tb.py for a bench that runs on the emulator.

with_emu.sh puts a two-line gen_tb.py in front of the real one that execs this
file.  Everything in it IS the real module (so its argument checks, its
FASTLOAD and reader-deck files and its command line are the suite's own); only
the text generate() returns is replaced: the emulator's input instead of a
Bluespec testbench.  "Compiling" that text is fake_bsc.sh's business.

No bench is known here by name.  What the emulator cannot do becomes an
UNSUPPORTED bench, which exits 3 when it is run.
"""
import inspect
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REAL = os.path.join(_HERE, "..", "tests", "gen_tb.py")


def install(ns):
    """Run the real gen_tb.py in `ns` (the shim's globals)."""
    sys.path.append(_HERE)
    import run_deck
    with open(_REAL) as fh:
        text = fh.read()
    # The command-line block must see the replaced generate(), so the real
    # file runs as a module first and as the main program after.
    name = ns["__name__"]
    ns["__name__"] = "gen_tb"
    exec(compile(text, _REAL, "exec"), ns)
    real = ns["generate"]
    sig = inspect.signature(real)

    def generate(*a, **k):
        b = sig.bind(*a, **k)
        b.apply_defaults()
        g = b.arguments
        # generate() consumes some lists; keep our own.
        for key in ("operator_signal", "console_actions"):
            if isinstance(g[key], list):
                g[key] = list(g[key])
        real(*a, **k)
        try:
            out, skipped = run_deck.script(g, [], g["step_cap"], False, False, bench=True)
        except run_deck.Unsupported as e:
            return f"unsupported {e}\n"
        head = "".join(f"skipped {s} (a clock or a count of the model's; not checked)\n" for s in skipped)
        return "log\n" + head + out
    ns["generate"] = generate
    ns["__name__"] = name
    if name == "__main__":
        import ast
        tree = ast.parse(text, _REAL)
        main = [n for n in tree.body if isinstance(n, ast.If)
                and ast.unparse(n.test) == "__name__ == '__main__'"]
        assert len(main) == 1, "gen_tb.py no longer has one __main__ block"
        exec(compile(ast.Module(main[0].body, []), _REAL, "exec"), ns)


install(NS)      # noqa: F821 -- with_emu.sh's shim passes its globals
