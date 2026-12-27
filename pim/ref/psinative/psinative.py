"""The Python side of ref/psinative (OURS; README.md): puts the native
engine (src/, built as target/release/libpsinative) under psi/kl0.py's
Machine.

    PSI_ENGINE=native python3 psi/test_kl0.py     (any program using kl0)

With PSI_ENGINE=native kl0.py calls install(kl0) once its classes are
defined, before the SIMPOS models are added.  install() replaces, in
kl0's module: Var, Frame and Choice, deref(), and the Machine methods that
run instructions; Machine's registers (pc, x, env, cont, b0, stack, trail,
S, sender, wake) become views of the engine's.  Everything else of kl0.py
(the terms, the op_ handlers, the SIMPOS models, the dispatcher) is kl0.py's
own code, called by the engine for what it does not run itself.

The functions named _x below are called by the engine (src/*.rs,
`helper`); each says what of kl0.py it reads.
"""
import importlib.machinery
import importlib.util
import operator
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
K = None            # the kl0 module
N = None            # the engine's module
ORIG = {}           # Machine's own methods, by name
NEW_INSTANCE = None # kl0.new_instance


def library():
    """the built engine's path, or None"""
    d = os.environ.get('PSINATIVE_LIB')
    if d:
        return d
    for n in ('libpsinative.so', 'libpsinative.dylib'):
        p = os.path.join(HERE, 'target', 'release', n)
        if os.path.exists(p):
            return p
    return None


def load():
    if sys.implementation.name != 'cpython' or sys.version_info < (3, 12):
        raise ImportError('ref/psinative needs CPython 3.12 or later (this is %s %d.%d)' % (
            sys.implementation.name, *sys.version_info[:2]))
    p = library()
    if p is None:
        raise ImportError('ref/psinative is not built: cd pim/ref/psinative && cargo build --release')
    ld = importlib.machinery.ExtensionFileLoader('_psinative', p)
    spec = importlib.util.spec_from_file_location('_psinative', p, loader=ld)
    m = importlib.util.module_from_spec(spec)
    ld.exec_module(m)
    # the objects' layout is one Python version's
    if m.PYTHON != '%d.%d' % sys.version_info[:2]:
        raise ImportError('ref/psinative was built for Python %s and this is %d.%d: rebuild it with '
                          'PYO3_PYTHON=%s cargo build --release' % (m.PYTHON, *sys.version_info[:2], sys.executable))
    return m


# ------------------------------------------------------- called by the engine
_KEY = {0x200: ('atom', 'get'), 0x201: ('atom', 'unify'), 0x202: ('atom', 'put')}


def _key(op):
    return _KEY.get(op) or ('pmi' if op < 0x100 else 'blt', '%02x' % (op & 255))


def _has(m, op):
    """a table row with a witness (Machine.handlers)"""
    return _key(op) in m.handlers


def _func(m, op):
    f = m.handlers[_key(op)]
    return getattr(f, '__func__', None) or (lambda _m, *a: f(*a))


def _level(b, depth, native):
    x = int.__new__(K.Level, b)
    x.up, x.depth, x._p = None, depth, native
    return x


def _cells(o):
    if isinstance(o, K.Syn):
        return 1, o.ops
    if isinstance(o, K.Code):
        return 0, [(off, c[1], c[2], 0 if c[1] == 0xa0 else c[3]) for off, c in o.cells.items()]
    return None


def _arity(code, off):
    p = code.preds.get(off)
    return -1 if p is None else p.arity


def _key_at(m, code, at):
    return m.key_cell(code, code.cells[at])


def _const_at(m, code, at):
    return m.const_cell(code, code.cells[at])


def _atom(code, n):
    return K.Atom(code.sym(n))


def _table(m, code, off):
    c = code.cells[off]
    if ('table', '%04x' % c[2]) not in m.handlers:
        return None
    try:
        reg = m.switch_reg(code, off, c)
    except K.Refusal:
        return None
    _mask, miss, ents = c[3]
    return reg, miss, [t for _k, _i, t in ents]


def _table_key(m, code, off, k):
    return m.key_cell(code, (0,) + tuple(code.cells[off][3][2][k][0]))


def _constant(code, cell):
    return code.pool_term(cell)


def _functor(atom, n):
    return K.Functor(atom.name, n)


# a combined method's steps (kl0 Machine.syn) the engine runs: src/code.rs
_SYN = {'save': 0x300, 'restore': 0x301, 'call': 0x302, 'try': 0x303, 'retry': 0x304, 'trust': 0x305,
        'jump': 0x306, 'return': 0x307, 'fail': 0x308, 'halt': 0x309, 'new': 0x30a}


def _synop(code, off):
    op = code.ops[off]
    k = _SYN.get(op[0])
    if k is None or op[0] == 'new' and K.KERNEL_NEW[0]:
        return None
    if op[0] == 'call':
        return k, op[2], (op[1], op[2])
    if op[0] == 'new':
        return k, 0, op[1]
    return k, op[1] if len(op) > 1 and op[1] is not None else 0, None


def _target(m, at):
    c = m.code(at[0])
    return c, c.preds[at[1]].arity


def _exec(m, code, off):
    """kl0 exec1 on the cell at OFF, the trace hook called already"""
    if isinstance(code, K.Syn):
        return ORIG['syn'](m, code, off)
    P = K.P
    c = code.cells.get(off)
    if c is None:
        raise K.Refusal('code', '%s: no cell at @%x' % (code.id, off))
    tag = c[1]
    if tag in (0x20, 0x21):
        key = ('pmi' if tag == 0x20 else 'blt', '%02x' % (c[3] >> 24))
        fn = m.handlers.get(key)
        if fn is None:
            raise K.Refusal('opcode', '%s %s (%s @%x)' % (key[0], key[1], code.id, off))
        v = c[3]
        return fn(code, off, (v >> 16) & 255, (v >> 8) & 255, v & 255, v)
    if tag == 0x60:
        lo = c[2]
        key = ('atom', 'put' if lo & 0x80 else 'unify' if lo == 0x4c else 'get')
        fn = m.handlers.get(key)
        if fn is None:
            raise K.Refusal('opcode', 'atom cell %s (%s @%x)' % (key[1], code.id, off))
        return fn(code, off, lo, K.Atom(code.sym(c[3])))
    if tag == 0xa0:
        fn = m.handlers.get(('table', '%04x' % c[2]))
        if fn is None:
            raise K.Refusal('opcode', 'hash table %04x (%s @%x)' % (c[2], code.id, off))
        return fn(code, off, c)
    raise K.Refusal('code', '%s @%x: execution reached a data cell (%s)' % (
        code.id, off, P.show(dict(syms=code.t.symbols), c)))


def _trace(m, code, off):
    c = code.cells.get(off)
    if c is not None:
        m._e.trace(code, c)


def _no_elem(m):
    raise K.Refusal('code', 'unify instruction with no structure element left')


def _hook_bound(m, v, t):
    m.hook_bound(v, t)


def _wake_hooks(m):
    return m.wake_hooks()


class _Cap:
    """run_combined's machine, to take the Syn it makes"""

    def __init__(self, m):
        self.lib, self.pc = m.lib, None

    def with_refused(self, co, mm):
        return ORIG['with_refused'](self, co, mm)

    def with_refused_demons(self, co, mm, which):
        return ORIG['with_refused_demons'](self, co, mm, which)


_SLOW = (0, None)


def _classify(m, cid, inst, name, arity):
    """What kl0 Machine.dispatch does with NAME/ARITY sent to a class
    object or an instance of CID, when it depends on nothing but the
    loaded classes and the models: (1, Code, offset, arity) one primary;
    (2, Syn) a combined method; (3, function) a SIMPOS model; (0, None)
    anything else, left to dispatch itself each time."""
    lib, section = m.lib, 'instance' if inst else 'class'
    if cid == 'simpos##undefined_method' and name == 'raise' and arity == 2:
        return _SLOW
    known = cid in lib.templates
    if K.KERNEL_ROUTE[0] and inst and (name, arity) == ('suspend', 2) and known and \
            K.PROCESS in lib.build(cid).order:
        return _SLOW
    model = m.models.get((cid, section, name, arity))
    if model is None and known:
        for anc in lib.build(cid).order:
            model = m.models.get((anc, section, name, arity))
            if model is not None:
                break
            t = lib.templates.get(anc)
            if t is not None and any((p.name, p.arity) == (name, arity) for p in
                                     (t.class_preds if section == 'class' else t.instance_preds)):
                break
    if model is not None:
        return 3, model
    if not known:
        return _SLOW
    co = lib.build(cid)
    mm = lib.send(co, section, name, arity)
    prim = None
    if mm is None or not mm.primaries:
        if not (section == 'class' and (name, arity) == ('new', 2)):
            return _SLOW
        prim = ('new',)
    cap = _Cap(m)
    if prim is None and not cap.with_refused_demons(co, mm, 'before') and \
            not cap.with_refused_demons(co, mm, 'after'):
        ps = cap.with_refused(co, mm)
        if len(ps) == 1 and ps[0][0] != 'refused':
            c = m.code(ps[0][0])
            return 1, c, ps[0][1].offset, ps[0][1].arity
    ORIG['run_combined'](cap, co, mm, prim)
    return 2, cap.pc[0]


def _dispatch(m, recv, name, arity):
    if m._e.dispatch_hook is not None:
        return m.dispatch(recv, name, arity)
    return ORIG['dispatch'](m, recv, name, arity)


def _new_values(m, cid):
    """class CID's instance slots' initial values when all are constants
    (kl0 slot_values), else None"""
    co = m.lib.build(cid)
    if K.KERNEL_NEW[0] or any(e.slot.init[0] != 'const' for e in co.instance_slots):
        return None
    try:
        return [K.slot_value(e.slot) for e in co.instance_slots]
    except K.Refusal:
        return None


def _slot_k(m, o, name):
    try:
        return m.slot_index(o, name.name)[2]
    except K.Refusal:
        return None


# ------------------------------------------------------ the registers' views
class ChoiceView:
    """a choice point (kl0.Choice)"""
    __slots__ = ('s', 'i')

    def __init__(self, s, i):
        self.s, self.i = s, i

    alt = property(lambda c: c.s.choice(c.i)[0], lambda c, v: c.s.set_alt(v))
    env = property(lambda c: c.s.choice(c.i)[1])
    cont = property(lambda c: c.s.choice(c.i)[2])
    b0 = property(lambda c: c.s.choice(c.i)[3])
    trail = property(lambda c: c.s.choice(c.i)[4])
    x = property(lambda c: c.s.choice_x(c.i))
    cur = None


class Choice:
    """kl0.Choice(alt, m), to be appended to m.stack"""
    __slots__ = ('alt',)

    def __init__(self, alt, m):
        self.alt = alt


class StackView:
    """the choice points, oldest first (kl0's list `stack`)"""
    __slots__ = ('s',)

    def __init__(self, s):
        self.s = s

    def __len__(self):
        return self.s.stack_len()

    def __getitem__(self, i):
        n = self.s.stack_len()
        if isinstance(i, slice):
            return [ChoiceView(self.s, k) for k in range(*i.indices(n))]
        i += n if i < 0 else 0
        if not 0 <= i < n:
            raise IndexError('list index out of range')
        return ChoiceView(self.s, i)

    def append(self, ch):
        self.s.push_choice(ch.alt)

    def pop(self):
        n = self.s.stack_len()
        if not n:
            raise IndexError('pop from empty list')
        self.s.cut(n - 1)

    def __eq__(self, o):
        return isinstance(o, list) and not o and not len(self)


class TrailView:
    """the trail (kl0's list `trail`)"""
    __slots__ = ('s',)

    def __init__(self, s):
        self.s = s

    def __len__(self):
        return self.s.trail_len()

    def __getitem__(self, i):
        n = self.s.trail_len()
        if isinstance(i, slice):
            return [self.s.trail_get(k) for k in range(*i.indices(n))]
        return self.s.trail_get(i + n if i < 0 else i)

    def append(self, v):
        self.s.trail_push(v)

    def pop(self):
        return self.s.trail_pop()

    def __eq__(self, o):
        return isinstance(o, list) and self[:] == o


class Registers:
    """what kl0 Machine.registers() gives, for set_registers()"""
    __slots__ = ('s',)

    def __init__(self, s):
        self.s = s

    def __len__(self):
        return 10

    def __getitem__(self, i):
        s = self.s
        if isinstance(i, slice):
            return tuple(self[k] for k in range(*i.indices(10)))
        if i == 5:
            return StackView(s)
        if i == 6:
            return TrailView(s)
        if not 0 <= i < 10:
            raise IndexError(i)
        return getattr(s, ('pc', 'x', 'env', 'cont', 'b0', '', '', 'S', 'sender', 'wake')[i])


class _Dec:
    """kl0's decoded cells: how many, and none for kl0's own loops to run"""

    def __init__(self, n):
        self.n = n

    def __len__(self):
        return self.n

    def get(self, _pc, d=None):
        return d


def _empty(v, what):
    if len(v):
        raise ValueError('ref/psinative: %s can only be set to an empty list' % what)


def _set_stack(m, v):
    _empty(v, 'stack')
    m._e.wcur.cut(0)


def _set_trail(m, v):
    _empty(v, 'trail')
    m._e.wcur.trail_clear()


# ------------------------------------------------------- Machine's methods
def new(cls, *_a, **_k):
    m = object.__new__(cls)
    m._e = N.Engine(m)
    return m


def _hooks(m):
    """what a program has put in place of kl0's own: Machine.fail on this
    machine, Machine.dispatch on the class, new_instance in the module"""
    e = m._e
    e.fail_hook = m.__dict__.get('fail')
    e.dispatch_hook = None if K.Machine.dispatch is dispatch else True
    # a session that lists the objects a program makes wraps
    # kl0.new_instance (psi/simpos_shell.py, cil.py, knov.py, ...)
    e.new_hook = None if K.new_instance is NEW_INSTANCE else True


def go(m):
    """run to ('halt',) -> True, or to no pc -> False"""
    e = m._e
    _hooks(m)
    try:
        return e.run() == 1
    finally:
        # not kept: it refers to the machine, and the engine is not
        # looked through by Python's collector
        e.fail_hook = None


def solutions(m):
    """kl0's solve loop from the registers as they are"""
    while go(m):
        yield True
        m.fail()


def solve(self, start, args, limit=None):
    self.reset()
    x = self.x
    for i, a in enumerate(args):
        x[i] = a
    self.pc = (start, 0) if isinstance(start, K.Syn) else start
    self.cont = ('halt',)
    self.b0 = 0
    yield from solutions(self)


def solve_send(self, recv, name, regs):
    self.reset()
    x = self.x
    for i, a in enumerate(regs):
        x[i] = a
    self.cont = ('halt',)
    self.b0 = 0
    self.pc = None
    self.dispatch(recv, name, len(regs))
    yield from solutions(self)


def exec1(self):
    _hooks(self)
    self._e.exec1()


def dispatch(self, recv, name, arity, named=None):
    if named is not None:
        return ORIG['dispatch'](self, recv, name, arity, named)
    self._e.dispatch(recv, name, arity)


def registers(self):
    return Registers(self._e.cur)


def set_registers(self, r):
    self._e.cur = r.s


FLAGS = dict(WRITE=True, SWT_INT_AS_ATOM=True, WRITE_DEREF=True, NAMED_SEND=True, SWV_N_KEY=True,
             STRCT_STRING=True, LIST_CAR_DEREF=True, NTOSFL_FLOAT_SELF=True, POOL_STR_PER_CELL=False)


def install(k):
    """Put the engine under the kl0 module K (called at the end of kl0's
    class definitions when PSI_ENGINE=native)"""
    global K, N, NEW_INSTANCE
    if N is not None:
        if K is not k:
            raise ImportError('ref/psinative: kl0 is loaded twice')
        return
    bad = [n for n, v in FLAGS.items() if getattr(k, n) != v]
    if bad:
        # kl0's switches for its injections: the engine has the defaults
        raise ImportError('ref/psinative: kl0 %s is not at its default' % ' '.join(bad))
    K, NEW_INSTANCE = k, k.new_instance
    N = load()
    M, old = K.Machine, K.Var
    var, frame = N.init(K, sys.modules[__name__])
    ORIG.update(M.__dict__)
    K.Var, K.Frame, K.Choice, K.deref = var, frame, Choice, N.deref
    M._RANK = tuple((var if c is old else c, r) for c, r in M._RANK)
    M.__new__ = staticmethod(new)
    for n in ('pc', 'x', 'env', 'cont', 'b0', 'S', 'sender', 'wake', 'steps', 'max_steps', 'trace', 'hooked',
              'stop_before', 'codes', 'models', 'lib', 'class_slots'):
        setattr(M, n, property(operator.attrgetter('_e.' + n), _setter(n)))
    M.stack = property(lambda m: StackView(m._e.cur), _set_stack)
    M.trail = property(lambda m: TrailView(m._e.cur), _set_trail)
    M.dec = property(lambda m: _Dec(m._e.decoded), lambda m, v: None)
    M.solve, M.solve_send, M.exec1, M.dispatch = solve, solve_send, exec1, dispatch
    M.registers, M.set_registers = registers, set_registers
    M.solutions = solutions
    M.reset = lambda m: m._e.reset()
    M.fail = lambda m: m._e.fail()
    M.proceed = lambda m: m._e.proceed()
    M.unify = lambda m, a, b: m._e.unify(a, b)
    M.bind = lambda m, v, t: m._e.bind(v, t)
    M.cut_to = lambda m, b: m._e.cur.cut(b)
    M.enter_pred = lambda m, p: m._e.enter_pred(p.arity)
    for n in ('hooked', 'wake'):
        ORIG.pop(n, None)
    K.P.ch = _Letters(K.P.ch).__getitem__
    K.P.parse_bytes = _parsed(K.P.parse_bytes)
    K._record = _record
    import winfb
    import windev
    import draw
    draw.install(N, winfb)
    draw.install_device(N, winfb, windev)
    if os.environ.get('PSINATIVE_CACHE'):
        _quick_start(os.environ['PSINATIVE_CACHE'])


# -- the held packages (OURS, speed: the same values).  A held class's
# constants are read from its package's file at their first use (kl0
# _record), a second or two of a session's first keys
def _parsed(parse, seen={}):
    """ptfdump.parse_bytes, each package file parsed once: it computes from
    its bytes alone"""
    def parse_bytes(data, *a, **k):
        if a or k or not isinstance(data, bytes):
            return parse(data, *a, **k)
        if data not in seen:
            seen[data] = parse(data)
        name, attrs, recs = seen[data]
        return name, dict(attrs), list(recs)
    return parse_bytes


class _Letters(dict):
    """ptfdump.ch, each code's letter kept"""

    def __init__(self, ch):
        dict.__init__(self)
        self.ch = ch

    def __missing__(self, x):
        self[x] = c = self.ch(x)
        return c


def _record(t):
    """kl0._record, the packages of another name passed by without being
    parsed: a .ptf file begins 0001, the name's length, the name
    (ptfdump.parse_bytes)"""
    if t.id not in K._RECORDS:
        import held
        want = t.package
        for label in held.PTF:
            d = held.ptf_bytes(label)
            n = int.from_bytes(d[2:4], 'big')
            if ''.join(K.P.ch(int.from_bytes(d[i:i + 2], 'big')) for i in range(4, 4 + 2 * n, 2)) != want:
                continue
            for r in K.P.parse_bytes(d)[2]:
                K._RECORDS[r['id']] = r
    return K._RECORDS[t.id]


# -- a quick start (OURS; only with PSINATIVE_CACHE=DIR, which the launchers
# set): the six held packages loaded and the stand-ins compiled, kept as
# pickles in DIR under the SHA-256 of everything they are made from
def _sources():
    """the files the loader's and the compiler's results depend on"""
    pim = os.path.join(HERE, '..', '..')
    out = [os.path.join(pim, 'psi', n) for n in ('espc.py', 'espscan.py', 'librarian.py', 'held.py')]
    out += [os.path.join(pim, 'asm', n) for n in ('ptfdump.py', 'held.py')]
    for d, end in ((os.path.join(pim, 'asm', 'simpos_census'), '.py'), (os.path.join(pim, 'psi', 'standin'), '.esp')):
        out += [os.path.join(d, n) for n in sorted(os.listdir(d)) if n.endswith(end)]
    return [p for p in out if os.path.exists(p)]


def _kept(cache, what, make, extra=b''):
    import hashlib
    import pickle
    import tempfile
    h = hashlib.sha256(repr((what, sys.version)).encode() + extra)
    for p in _sources():
        with open(p, 'rb') as f:
            h.update(os.path.basename(p).encode() + hashlib.sha256(f.read()).digest())
    path = os.path.join(cache, '%s-%s.pkl' % (what, h.hexdigest()[:32]))
    try:
        with open(path, 'rb') as f:
            return pickle.load(f)
    except (OSError, EOFError, pickle.UnpicklingError, AttributeError, ImportError):
        pass
    got = make()
    try:
        os.makedirs(cache, mode=0o700, exist_ok=True)
        for old in os.listdir(cache):
            if old.startswith(what + '-'):
                os.unlink(os.path.join(cache, old))
        fd, tmp = tempfile.mkstemp(dir=cache)
        with os.fdopen(fd, 'wb') as f:
            pickle.dump(got, f, 5)
        os.replace(tmp, path)
    except OSError:
        pass                            # no cache, the same result
    return got


def _quick_start(cache):
    six = K.load_six

    def load_six():
        import espc
        if espc.standins.__name__ != 'kept_standins':
            plain = espc.standins

            def kept_standins(names=None):
                fs = sys.modules.get('simpos_fs')
                if names is not None or fs is not None and fs.DISK is not None and _standins_edited():
                    return plain(names)
                return _kept(cache, 'standins', plain)
            espc.standins = kept_standins
        import held
        return _kept(cache, 'packages', six, repr(sorted(
            (k, os.stat(os.path.join(held.NONLOCAL, v[0])).st_size) for k, v in held.PTF.items()
            if os.path.exists(os.path.join(held.NONLOCAL, v[0])))).encode())
    K.load_six = load_six


def _standins_edited():
    """a stand-in the user has edited in SIMPOS (espc._edited_standin)"""
    import simpos_disk
    return bool(simpos_disk.edits_key('standin'))


def _setter(n):
    def f(m, v):
        setattr(m._e, n, v)
    return f


def stats(m):
    """(native steps, [(times, opcode, mnemonic) kl0.py's handler ran],
    sends resolved in Python, models called) of machine M"""
    n, fell, slow, model = m._e.stats()
    names = {(r['class'], r['opcode']): r['mnemonic'] for r in m.rows}
    out = []
    for op, c in sorted(fell.items(), key=lambda x: -x[1]):
        k = _key(op) if op < 0x203 else ('step', '%x' % op)
        out.append((c, ' '.join(k), names.get(k, '')))
    return n, out, slow, model
