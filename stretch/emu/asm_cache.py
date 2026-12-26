"""asm_cache.py -- remember what the assembler made of MCP's pages.

Assembling and merging MCP's 440 pages in Python takes some 20 seconds of
processor time and running its IPL takes a tenth of one.  So with_emu.sh and
run_job.py keep two things in target/asm-cache.sqlite: the pickled result of
strap_asm.assemble() when it took a tenth of a second or more, and
mcp_image.py's list of a page's symbols (_classify).  The key is a hash of the
source text, the arguments, every strap/*.py and the Python version, so a
changed assembler, page or card never finds an old result.  An error is never
kept.  STRETCH_ASM_CACHE=0 turns all of it off.
"""
import atexit
import glob
import hashlib
import os
import pickle
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "target", "asm-cache.sqlite")
LIMIT = 200 << 20       # bytes kept; what was used longest ago goes first


class Store:
    """A dictionary on disk.  Any trouble with the file only means that the
    work is done again."""

    def __init__(self, strap):
        h = hashlib.sha256(sys.version.encode())
        for p in sorted(glob.glob(os.path.join(strap, "*.py"))):
            with open(p, "rb") as fh:
                h.update(os.path.basename(p).encode() + b"\0" + fh.read())
        self.base, self.new, self.used, self.db = h.digest(), {}, set(), None
        try:
            os.makedirs(os.path.dirname(FILE), exist_ok=True)
            self.db = sqlite3.connect(FILE, timeout=20)
            self.db.execute("pragma synchronous=off")
            self.db.execute("create table if not exists kept (key text primary key, used real, size int, value blob)")
        except sqlite3.Error:
            self.db = None
        atexit.register(self.flush)

    def key(self, *what):
        return hashlib.sha256(self.base + repr(what).encode()).hexdigest()

    def get(self, key):
        if key in self.new:
            return pickle.loads(self.new[key])
        try:
            row = self.db and self.db.execute("select value from kept where key=?", (key,)).fetchone()
            if row:
                self.used.add(key)
                return pickle.loads(row[0])
        except (sqlite3.Error, pickle.UnpicklingError, EOFError):
            pass
        return None

    def put(self, key, value):
        self.new[key] = pickle.dumps(value, pickle.HIGHEST_PROTOCOL)

    def flush(self):
        if self.db is None or not (self.new or self.used):
            return
        now = time.time()
        try:
            with self.db:
                self.db.executemany("insert or replace into kept values (?,?,?,?)",
                                    [(k, now, len(v), v) for k, v in self.new.items()])
                self.db.executemany("update kept set used=? where key=?", [(now, k) for k in self.used])
                total = self.db.execute("select total(size) from kept").fetchone()[0]
                if self.new and total > LIMIT:
                    for k, size in self.db.execute("select key, size from kept order by used").fetchall():
                        self.db.execute("delete from kept where key=?", (k,))
                        total -= size
                        if total <= LIMIT * 3 // 4:
                            break
        except sqlite3.Error:
            pass
        self.new, self.used = {}, set()


STORE = None


def _real(name, strap):
    """The real module `name` of `strap`, in place of whatever has its name."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(strap, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def install(name, strap):
    """Import the real strap_asm or mcp_image from `strap`, its results
    remembered.  One at a time: each may be the first a program imports."""
    global STORE
    m = _real(name, strap)
    if os.environ.get("STRETCH_ASM_CACHE") == "0":
        return m
    if STORE is None:
        STORE = Store(strap)
    store = STORE
    if name == "strap_asm":
        real = m.assemble

        def assemble(source, *a, **k):
            if len(source) <= 4000:
                return real(source, *a, **k)
            key = store.key("assemble", source, a, sorted(k.items()))
            got = store.get(key)
            if got is None:
                t0 = time.process_time()
                got = real(source, *a, **k)
                if time.process_time() - t0 >= 0.1:
                    store.put(key, got)
            return got
        m.assemble = assemble
        return m
    classify = m._classify
    here = {}

    def remembered(path):
        with open(path) as fh:
            key = store.key("classify", fh.read())
        if key not in here:
            here[key] = store.get(key)
            if here[key] is None:
                here[key] = classify(path)
                store.put(key, here[key])
        return here[key]
    m._classify = remembered
    return m
