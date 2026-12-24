"""asm_cache.py -- remember what strap_asm.assemble() made of a source.

Assembling MCP's 300 pages in Python takes some 15 seconds and running its
IPL takes a tenth of one, so with_emu.sh and run_job.py keep the assembler's
result: the pickled AssembledProgram, in target/asm-cache/, under a hash of
the source text, the arguments, every strap/*.py and the Python version.  A
changed assembler, page or card therefore never finds an old result.  Only
results that took half a second or more are kept; an error never is.
STRETCH_ASM_CACHE=0 turns it off.
"""
import glob
import hashlib
import os
import pickle
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "target", "asm-cache")
LIMIT = 400 << 20       # bytes; the oldest go first


def remember(assemble, strap):
    h = hashlib.sha256(sys.version.encode())
    for p in sorted(glob.glob(os.path.join(strap, "*.py"))):
        with open(p, "rb") as fh:
            h.update(os.path.basename(p).encode() + b"\0" + fh.read())
    base = h.digest()

    def cached(source, *a, **k):
        key = hashlib.sha256(base + repr((source, a, sorted(k.items()))).encode()).hexdigest()
        path = os.path.join(DIR, key[:40])
        try:
            with open(path, "rb") as fh:
                got = pickle.load(fh)
            os.utime(path)
            return got
        except (OSError, EOFError, pickle.UnpicklingError):
            pass
        t0 = time.time()
        prog = assemble(source, *a, **k)
        if time.time() - t0 >= 0.5:
            os.makedirs(DIR, exist_ok=True)
            tmp = "%s.%d" % (path, os.getpid())
            with open(tmp, "wb") as fh:
                pickle.dump(prog, fh, pickle.HIGHEST_PROTOCOL)
            os.replace(tmp, path)
            prune()
        return prog
    return cached


def prune():
    files = []
    for n in os.listdir(DIR):
        try:
            s = os.stat(os.path.join(DIR, n))
        except OSError:
            continue
        files.append((s.st_mtime, s.st_size, n))
    total = sum(f[1] for f in files)
    for _t, size, n in sorted(files):
        if total <= LIMIT:
            break
        total -= size
        try:
            os.remove(os.path.join(DIR, n))
        except OSError:
            pass


def install(strap):
    """Import the real strap_asm from `strap` with its assemble() remembered."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("strap_asm", os.path.join(strap, "strap_asm.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules["strap_asm"] = m
    spec.loader.exec_module(m)
    if os.environ.get("STRETCH_ASM_CACHE") != "0":
        m.assemble = remember(m.assemble, strap)
    return m
