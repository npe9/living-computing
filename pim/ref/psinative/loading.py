"""psi/librarian.py's loading and method tables on the engine (OURS;
README.md "The boundary").

src/ptf.rs reads a held package's file and src/load.rs makes librarian.py's
own objects of it (Template, Pred, Slot, Combined, ...).  librarian.py,
asm/ptfdump.py and held.py are not changed and stay the reference: a file
that does not parse and a class whose record is irregular in any way are
read by them."""
import functools
import gc
import hashlib
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.join(HERE, '..', '..')
# The references as they were ported: the SHA-256 of each file's text with
# its comments and blank lines taken out (src/lib.rs code_only).  One that
# has changed since is not covered by the engine's copy of it, and runs
# itself, slower, until the change is made here too: test_psinative.py
# Ported says which.  `loading.py pins` prints them.
PORTED = {
    'winfb.py': '14960fdf418cda81a6fb4110f34e239929f963f0293534a0bd3d238fb785aa7d',
    'windev.py': 'c6d9722fd46cea1be65e016e20cdc2d3ecb9b2d0d7a412b33fa408b5892ff2ef',
    'librarian.py': 'd79becd833bed8a3164220361040b56afff11c58d2a5cac22246cbc19b927515',
    'held.py': '8a57f95e7afbc53d003218a657843038b4a8a081bed433a07e08925c028f8b56',
    'ptfdump.py': '09a7969f9d9c79d1007bedb4b55afa74ddf080aa67c265161d2ba08be99d9e8e',
    'espc.py': 'd5c93b2d03c706c3c26730ef574ff95a82d4408a05217266e5bcd8bc4df00573',
    'esplex.py': '9d001c1e1ab0b424e7d9c533c65e806aead29da1865af952b29a0ced1af5de07',
    'espscan.py': '380aef8e6bebe6f1c9082cfa6bdd6f9be81cb3fc8a49557be885e2bbf9e093aa',
}
CENSUS = os.path.join(PIM, 'asm', 'simpos_census')
WHERE = {'esplex.py': CENSUS, 'espscan.py': CENSUS, 'ptfdump.py': os.path.join(PIM, 'asm')}


def pin(N, name):
    with open(os.path.join(WHERE.get(name, os.path.join(PIM, 'psi')), name), 'rb') as f:
        return hashlib.sha256(N.code_only(f.read())).hexdigest()


def ported(N, *names):
    """whether each of these is as it was ported"""
    return all(pin(N, n) == PORTED[n] for n in names)


class quiet:
    """no collection while objects that all stay are made"""

    def __enter__(self):
        self.on = gc.isenabled()
        gc.disable()

    def __exit__(self, *_):
        if self.on:
            gc.enable()


class Unzip:
    """subprocess, for a module that reads its archives with `gzip -dc
    PATH`: that is the engine's to do, each archive once"""

    def __init__(self, N):
        self.N, self.seen = N, {}

    def __getattr__(self, name):
        return getattr(subprocess, name)

    def run(self, cmd, **k):
        if cmd[:2] != ['gzip', '-dc'] or len(cmd) != 3 or k != dict(stdout=subprocess.PIPE, check=True):
            return subprocess.run(cmd, **k)
        st = os.stat(cmd[2])
        key = cmd[2], st.st_mtime_ns, st.st_size
        if key not in self.seen:
            with open(cmd[2], 'rb') as f:
                got = self.N.uncompress(f.read())
            if got is None:
                return subprocess.run(cmd, **k)
            self.seen[key] = got
        return subprocess.CompletedProcess(cmd, 0, self.seen[key])


class After:
    """F(module) once the module NAME is first imported"""

    def __init__(self, name, f):
        self.name, self.f = name, f

    def find_spec(self, name, path=None, target=None):
        if name != self.name:
            return None
        sys.meta_path.remove(self)
        spec = importlib.util.find_spec(name)
        run = spec.loader.exec_module

        def exec_module(m):
            run(m)
            self.f(m)
        spec.loader.exec_module = exec_module
        return spec


def start(N, K):
    """a session's loading (psinative.install)"""
    LB = K.LB
    N.load_init(LB)
    if ported(N, 'librarian.py', 'ptfdump.py', 'held.py'):
        install(N, K, LB)

    def compiler(E):
        if ported(N, 'espc.py', 'esplex.py', 'espscan.py', 'librarian.py', 'ptfdump.py'):
            install_espc(N, LB, E)
    if 'espc' in sys.modules:
        compiler(sys.modules['espc'])
    else:
        sys.meta_path.insert(0, After('espc', compiler))


def install(N, K, LB):
    import held
    import winfb
    L, own_load, own_build = LB.Librarian, LB.Librarian.load_ptf, LB.Librarian.build
    files = {}          # a package file's bytes -> its number, or None
    where = {}          # a held class -> the number of its package's file

    def file_of(data):
        if data not in files:
            files[data] = N.ptf_open(data)
        return files[data]

    def load_ptf(self, data, label=None):
        no = file_of(data) if type(data) is bytes else None
        if no is None:
            return own_load(self, data, label)
        with quiet():
            name, attrs, recs = N.ptf_classes(no)
            info = self.packages.setdefault(name, dict(file=None, attrs={}, classes=[]))
            info['file'], info['attrs'] = label, attrs
            for d in recs:
                if type(d) is tuple:
                    t = LB.template_from_record(name, d[0])
                else:
                    t = object.__new__(LB.Template)
                    t.__dict__ = d
                self.add(t)
        if label in held.PTF and data == held.ptf_bytes(label):
            # its records are the held ones (`holder`)
            for cid in info['classes']:
                where.setdefault(cid, no)
        return name

    def build(self, cid):
        co = self._built.get(cid)
        if co is None:
            t = self.templates[cid]
            co = LB.ClassObject(t)
            co.order, co.opaque = self.linearise(cid)
            co.complete = not co.opaque
            N.tables(co, [c for c in co.order if c in self.templates], self.templates, self.atoms,
                     self.after_order != 'forward')
            self._built[cid] = co
        return co

    L.load_ptf, L.build = load_ptf, build
    # a held class's constants (kl0.read_pool): its record is found as
    # kl0._record finds it, in the packages of its name, the last one
    own_pool, own_record = K.read_pool, K._record

    def holder(t):
        if t.id not in where:
            where[t.id] = None
            for label in held.PTF:
                no = file_of(held.ptf_bytes(label))
                if no is None:
                    return None
                if N.ptf_name(no) == t.package and N.ptf_pool(no, t.id) is not None:
                    where[t.id] = no
        return where[t.id]

    def read_pool(t):
        no = None if t.id in K._RECORDS else holder(t)
        return own_pool(t) if no is None else N.ptf_pool(no, t.id)

    def _record(t):
        if t.id not in K._RECORDS:
            no = holder(t)
            if no is None:
                return own_record(t)
            K._RECORDS[t.id] = N.ptf_record(no, t.id)
        return K._RECORDS[t.id]
    K.read_pool, K._record = read_pool, _record

    held.subprocess = winfb.subprocess = unzip = Unzip(N)
    if 'simpos_fs' in sys.modules:
        sys.modules['simpos_fs'].subprocess = unzip
    else:
        sys.meta_path.insert(0, After('simpos_fs', lambda m: setattr(m, 'subprocess', unzip)))


# ---------------------------------------------------------- the ESP compiler
def install_espc(N, LB, E):
    """psi/espc.py (E)'s parse_text, compile_text and compile_classes on the
    engine (src/esp.rs, src/espc.rs).  E's own do whatever these leave: an
    include file, a macro rule with a body of its own, a source that is to
    be refused, a program that has changed something in E."""
    X, C = E.esplex, E.espscan
    N.esp_init(X.Paren, E.jis_code)
    own_decode = X.jis_decode
    X.jis_decode = lambda raw: N.jis_decode(raw) or own_decode(raw)
    # asked a character at a time of whole files (txtstrct.py); one it
    # refuses is refused anew
    E.jis_code = functools.lru_cache(None)(E.jis_code)
    standins = E.standins

    def kept_standins(names=None):
        with quiet():                   # not between one file and the next
            return standins(names)
    E.standins = kept_standins
    own = {n: getattr(E, n) for n in ('parse_text', 'compile_text', 'compile_classes')}
    kept = [(m, n, v) for m in (E, X, C) for n, v in vars(m).items()
            if n not in own and n not in ('_LOWERED', 'open') and (isinstance(v, (type, bool)) or hasattr(v, '__code__'))]

    def changed():
        return any(getattr(m, n, None) is not v for m, n, v in kept)

    def operators(text):
        """esplex.OPS as espscan.parse_file sets it for TEXT"""
        X.reset_ops()
        if 'add_operator(' in text:
            C.apply_ops([o for o in C.ops_from_text(text) if o[0] == 'add'])
        return X.OPS

    def how(package, known):
        return package, known, E.WITNESSED, E.MacroBank.serial[0], E.ANON[0], E.LOWERED_TEXT, X.BASE_OPS

    def made(got):
        out, failed = [], {}
        got, E.MacroBank.serial[0], E.ANON[0] = got
        for d in got:
            if type(d) is tuple:
                failed[d[0]] = E.CompileRefusal(d[1], d[2])
            else:
                t = object.__new__(LB.Template)
                t.__dict__ = d
                out.append(t)
        return out, failed

    def parse_text(text, path='<source>', files=None):
        got = None if files or changed() else N.esp_parse(text, operators(text), path)
        return own['parse_text'](text, path, files) if got is None else got

    def compile_text(text, package, known=None, path='<source>'):
        if not changed() and not E.swallowed_heads(text):
            with quiet():
                got = N.esp_compile_text(text, operators(text), path, *how(package, known))
                if got is not None:
                    return made(got)
        return own['compile_text'](text, package, known, path)

    def compile_classes(defs, package, known=None):
        got = None
        if type(defs) is list and not changed():
            with quiet():
                got = N.esp_compile(defs, *how(package, known))
                got = got and made(got)
        if got is None:
            return own['compile_classes'](defs, package, known)
        seen = set()
        for d in defs:
            # ClassCompiler.compile renames a dynamic predicate's clauses in
            # the definition itself (a bank's expansion is of a copy)
            if d['kw'] == 'class' and d['name'] not in seen:
                seen.add(d['name'])
                dyn = set(d.get('dynamic', ())) if not d.get('macro_bank') else ()
                for c in d['clauses'] if dyn else ():
                    if c['section'] == 'local' and (c['name'], len(c['head'])) in dyn:
                        c['name'] += E.DYNAMIC_SOURCE
        return got
    E.parse_text, E.compile_text, E.compile_classes = parse_text, compile_text, compile_classes
    return own


if __name__ == '__main__':
    # python3 ref/psinative/loading.py pins
    sys.path.insert(0, HERE)
    import psinative
    for _n in ('winfb.py', 'windev.py', 'librarian.py', 'held.py', 'ptfdump.py', 'espc.py', 'esplex.py', 'espscan.py'):
        print("    %r: %r," % (_n, pin(psinative.load(), _n)))
