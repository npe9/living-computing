#!/usr/bin/env python3
"""SIMPOS's system tracer, the KL0 tracer (REC-S15): the machine side of
psi/standin/system_tracer.esp.  A stand-in, NOT SIMPOS; what is printed and what
is ours: psi/readme/system_tracer.md.

    python3 -I psi/kl0_tracer.py run [--png DIR]     the drive

THE SOURCE, since 2026-12-28: Sato, Watanabe, Hori, Ueda and Chikayama, "The
system tracer of SIMPOS", IPSJ 29th convention (1984), in TM-078 PDF
p46-47 (TM-078-23), the paper TR-087 cites.  PRINTED there:
  - it is NOT the box model: "based on head unification, therefore different
    from DEC-10 Prolog's box model trace, which is based on goal calls",
    because it uses the firmware's trace traps, the KL0 step trap (at the end of
    a user predicate's head unification and at the end of a built-in) and the
    KL0 clause trap (at the end of a given clause's head unification);
  - five modes, set per process: step, clause, procedure, spy, off (MODES);
  - the line, Fig. 1: `<5> (20) (SUCCESS) (2) test(atom, 1, {0, 0, 0})`: the
    process number, the level, success or failure, which clause it is or that it
    is a built-in, the predicate name and the arguments' values;
  - several spy points; memory and register display (memory can be changed); an
    atom's number and a number's atom; an object's slots, all or one named; a
    start by the terminal interrupt.
Until then this file drew CALL, EXIT, REDO and FAIL boxes, by INFERENCE from
the ESP debugger (TM-181 PDF p4), which the paper contradicts.

THE MECHANISM (OURS): while a process is traced the machine's class is Traced
below, a subclass of kl0.Machine, so kl0.py is not edited and an untraced run is
not slowed.  At a trap the process stops before its next instruction, its
status is `traced`, and the word `stopped` is put in the tracer's menu, which
wakes the tracer's process (Fig. 2: the trap starts the tracer).

THE COMPILED CLAUSE (OURS): the paper's PSI interpreted clauses; kl0 runs the
PSI-II's compiled code.  A head's unification ends before the first instruction
that is not a get, a unify, an index or a clause's choice point (HEAD); the
clauses are the parts of the predicate those choice points and the inlined tests
divide (clause_starts).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ST = 'simpos##system_tracer'
MODES = ('step', 'clause', 'procedure', 'spy')      # and off: detach
# the pmi instructions a head may hold (OURS): those that end none
CHOICE = {'try_me_else': 3, 'retry_me_else': 2, 'trust_me': None}
INDEX = {'try', 'retry', 'trust', 'switch_on_vector_else', 'switch_on_list', 'switch_on_constant', 'if_constant',
         'if_not_constant', 'switch_on_term', 'switch_on_vector', 'jump', 'jump_external', 'allocate'}


def term(K, t, depth=0):
    """a term in a line: objects `$class`, classes `#class`, a string its
    first characters (the debugger's forms, TM-181 PDF p4)"""
    import simpos_fs as FS
    t = K.deref(t)
    if depth > 3:
        return '...'
    if isinstance(t, K.Instance):
        return '$' + t.cid.split('##', 1)[-1]
    if isinstance(t, K.ClassRef):
        return '#' + t.cid.split('##', 1)[-1]
    if isinstance(t, K.Var):
        return '_'
    if isinstance(t, K.Str):
        s = FS.text_of(t.codes()[:21])
        return '"%s"' % (s if len(s) <= 20 else s[:20] + ' ...')
    if isinstance(t, int):
        return '%d' % t         # a slot constant too
    if isinstance(t, K.Atom):
        return '[]' if t == K.NIL else t.name
    if isinstance(t, K.Vec):
        xs = [term(K, a, depth + 1) for a in t.args[:5]]
        return '{%s}' % ', '.join(xs + ['...'] * (len(t.args) > 5))
    if isinstance(t, K.Cons):
        xs = []
        while isinstance(t, K.Cons) and len(xs) < 5:
            xs.append(term(K, t.args[0], depth + 1))
            t = K.deref(t.args[1])
        end = '' if t == K.NIL else '|...' if isinstance(t, K.Cons) else '|' + term(K, t, depth + 1)
        return '[%s%s]' % (', '.join(xs), end)
    return str(t)


def mnemonic(m, c):
    """(class, mnemonic) of cell C"""
    if c is None:
        return '?', '?'
    if c[1] == 0x60:
        return 'pmi', 'put_atom' if c[2] & 0x80 else 'unify_atom' if c[2] == 0x4c else 'get_atom'
    if c[1] == 0xa0:
        return 'pmi', 'switch_on_term'      # an index's hash table
    if c[1] not in (0x20, 0x21):
        return '?', '?'
    fn = m.handlers.get(('pmi' if c[1] == 0x20 else 'blt', '%02x' % (c[3] >> 24)))
    return 'pmi' if c[1] == 0x20 else 'blt', fn.__name__[3:] if fn else '?'


def in_head(kind, name):
    return kind == 'pmi' and (name in CHOICE or name in INDEX or name.startswith(('get_', 'unify_')))


def else_of(name, off, c):
    """where the inlined test NAME goes when it fails (kl0_opcodes.tsv)"""
    v = c[3]
    if name in ('if_unbound', 'if_bound'):
        n = v & 0xffff
        return off + 2 + (n - 0x10000 if n & 0x8000 else n)
    return off + 2 + (v & 255)


def clause_starts(m, code, p):
    """the offsets at which predicate P's clauses begin, in their order.  They
    begin after a try_me_else, retry_me_else or trust_me, at the target of a
    try, retry or trust, and where an inlined test goes when it fails; a table
    of tries has the clauses in the program's order, else the code has"""
    offs = sorted(c[0] for c in p.cells)
    if not offs:
        return [p.offset]
    end, marks, tables, table, me = offs[-1], [], [], [], set()
    for off in offs:
        c = code.cells[off]
        kind, name = mnemonic(m, c)
        if kind == 'pmi' and name in CHOICE:
            marks.append(off + 1)
            me.add(off + 1)
        elif name == 'if_not_constant':
            n = c[3] & 0xffff
            marks.append(off + 3 + (n - 0x10000 if n & 0x8000 else n))
        elif kind == 'blt' and name.startswith('if_'):
            marks.append(else_of(name, off, c))
        elif kind == 'pmi' and name in ('try', 'retry', 'trust'):
            n = c[3] & 0xffff
            table.append(off + 2 + (n - 0x10000 if n & 0x8000 else n))
            if name == 'trust':
                marks += table
                tables.append(table)
                table = []

    def begins(off):        # past a choice point or an index at OFF
        while True:
            kind, name = mnemonic(m, code.cells.get(off))
            if name in ('if_constant', 'if_not_constant', 'switch_on_vector_else', 'switch_on_constant',
                        'switch_on_list', 'switch_on_vector'):
                off += 2
            elif name == 'switch_on_term':
                off += 3 if code.cells[off][1] == 0x20 else 1
            elif kind == 'pmi' and name in CHOICE:
                off += 1
            elif name == 'jump':
                n = code.cells[off][3] & 0xffff
                off += 2 + (n - 0x10000 if n & 0x8000 else n)
            elif kind == 'pmi' and name in ('try', 'retry', 'trust'):
                return None
            else:
                # the index comes in past the constant it has matched
                return None if not p.offset <= off <= end else off - 1 if off - 1 in me and off not in me else off
    out = {b for b in map(begins, marks) if b is not None}
    out.add(begins(p.offset))
    if any(mnemonic(m, code.cells[off])[1].startswith('switch_on') for off in offs) and len(out) > 1:
        # an index that finds no clause goes to a `fail`, which is none
        out = {b for b in out if b is not None and mnemonic(m, code.cells.get(b))[1] != 'fail'} or {p.offset}
    out.discard(None)
    out = sorted(out)
    for table in tables:
        bs = [b for b in map(begins, table) if b in out]
        at = sorted(out.index(b) for b in set(bs))
        for i, b in zip(at, dict.fromkeys(bs)):
            out[i] = b
    return out or [p.offset]


class Box:
    """a predicate called; `level` is how many calls it is in"""
    __slots__ = ('level', 'up', 'p', 'args', 'cont')

    def __init__(self, up, p, args, cont):
        self.up, self.p, self.args, self.cont = up, p, args, cont
        self.level = up.level + 1 if up else 0


def goal(K, name, args, method):
    """`name(A, B)`; a method's receiver first, as ESP writes it"""
    xs = args[-1:] + args[:-1] if method else args
    return ('%s%s(%s)' % (':' * method, name, ', '.join(term(K, a) for a in xs))) if xs else name


class Trace:
    """what the tracer knows of the process it traces"""

    def __init__(self, K, process, number, buffer):
        self.K, self.process, self.number, self.buffer = K, process, number, buffer
        self.on = False             # the traced process is running
        self.stopped = self.ended = False
        self.mode = 'step'
        self.flow = False           # shown without stopping
        self.was = None             # the status the trap interrupted
        self.leaving = False        # `off` while stopped: ends when the process runs again
        self.spies = []
        self.lines, self.want = [], False
        self.root = self.cur = Box(None, None, [], None)
        self.head = None            # the box whose head is being unified
        self.at = None              # the instruction now run
        self.made = {}              # id(choice point) -> (it, the box that made it)
        self.starts = {}
        self.failed = self.entered = False

    def note(self, m):
        """the choice points made since: the box now open made them"""
        for ch in reversed(m.stack):
            e = self.made.get(id(ch))
            if e is not None and e[0] is ch:
                break
            self.made[id(ch)] = (ch, self.cur)
        if len(self.made) > 2 * len(m.stack) + 1000:
            keep = {id(ch) for ch in m.stack}
            self.made = {k: e for k, e in self.made.items() if k in keep}

    def enter(self, m, p):
        self.head = self.cur = Box(self.cur, p, [m.x[i] for i in range(p.arity)], m.cont)
        self.entered = True

    def left(self, k):
        """the machine returns to the continuation K"""
        while self.cur.up is not None and self.cur.cont is k:
            self.cur = self.cur.up

    def backed(self, ch):
        """back to the choice point CH: the box that made it tries its next clause"""
        e = self.made.get(id(ch))
        self.cur = e[1] if e is not None and e[0] is ch else self.root
        code, off = ch.alt
        p = self.cur.p
        self.head = self.cur if p is not None and not isinstance(code, self.K.Syn) and \
            any(c[0] == off for c in p.cells) else None

    def clause(self, m, b):
        """(which clause of box B is being tried, how many it has)"""
        code, off = self.at
        if isinstance(code, self.K.Syn):        # a dynamic predicate: two pseudo-instructions a clause
            return off // 2 + 1, (len(code.ops) + 1) // 2
        key = (code.id, b.p.offset)
        if key not in self.starts:
            self.starts[key] = clause_starts(m, code, b.p)
        ss = self.starts[key]
        before = [s for s in ss if s <= off]
        # none: the index let no clause be tried, so the last
        return ss.index(max(before)) + 1 if before else len(ss), len(ss)

    def unified(self, m, success):
        """the end of a head unification (TM-078 PDF p46 §2)"""
        b, self.head = self.head, None
        k, n = self.clause(m, b)
        spied = b.p.name in self.spies
        if self.mode in ('step', 'clause') or self.mode == 'spy' and spied or \
                self.mode == 'procedure' and (success or k == n):
            self.show(b.level, success, k, goal(self.K, b.p.name, b.args, b.p.section != 'local'))

    def built_in(self, level, success, text):
        if self.mode == 'step':
            self.show(level, success, 'builtin', text)

    def show(self, level, success, which, text):
        self.lines.append('<%d> (%d) (%s) (%s) %s' % (self.number, level, 'SUCCESS' if success else 'FAIL', which, text))
        self.want = True


def instruction(K, m, code, off):
    """an instruction in the mnemonic form: the class, the cell, the mnemonic
    of kl0_opcodes.tsv (its labels there), its operands"""
    c = code.cells.get(off)
    at = '  %s @%x  ' % (code.id, off)
    if c is None:
        return at + '?'
    tag, lo, v = c[1], c[2], c[3]
    if tag in (0x20, 0x21):
        a, b, d = (v >> 16) & 255, (v >> 8) & 255, v & 255
        fn = m.handlers.get(('pmi' if tag == 0x20 else 'blt', '%02x' % (v >> 24)))
        name = fn.__name__[3:] if fn else '%s %02x' % ('pmi' if tag == 0x20 else 'blt', v >> 24)
        if 'method' in name:
            s = code.cells.get(off + 1)
            return at + '%s X%d,%s' % (name, a, ':%s/%d' % (code.sym(s[3]), s[2]) if s and s[1] == 1 else '?')
        if name.endswith('_local'):
            p = code.preds.get(off + 2 + K.s16(v))
            return at + '%s %s' % (name, '%s/%d' % (p.name, p.arity) if p else '?')
        if name in ('proceed', 'fail'):
            return at + name
        return at + '%s %d,%d,%d' % (name, a, b, d)
    if tag == 0x60:
        sym = code.sym(v)
        if lo & 0x80:
            return at + 'put_atom X%d,%s' % (lo & 0x7f, sym)
        return at + ('unify_atom %s' % sym if lo == 0x4c else 'get_atom X%d,%s' % (lo, sym))
    if tag == 0xa0:
        return at + 'hash_table %04x' % lo
    return at + '?'


def make_traced(K):
    M = K.Machine

    class Traced(M):
        """a machine one of whose processes is traced"""

        def exec1(self):
            t = self.tracing
            if not t.on:
                return M.exec1(self)
            code, off = self.pc
            syn = isinstance(code, K.Syn)
            c = None if syn else code.cells.get(off)
            kind, name = mnemonic(self, c)
            t.at = (code, off)
            if t.head is not None and not syn and not in_head(kind, name):
                t.unified(self, True)
            if t.want:
                return self.stop_traced()
            t.failed = False
            regs = self.operands(code, off, c, name) if kind == 'blt' else None
            # what a failure shows: the arguments before backtracking undoes them
            text = t.mode == 'step' and regs is not None and goal(K, name, [K.Var() if r is not None else v
                                                                            for r, v in regs], False)
            level = t.cur.level + 1
            M.exec1(self)
            if regs is not None:
                missed = name.startswith('if_') and self.pc == (code, else_of(name, off, c))
                # a result is there at the built-in's end, not before it
                if not t.failed:
                    text = t.mode == 'step' and goal(K, name, [v if r is None else self.x[r] for r, v in regs], False)
                t.built_in(level, not (t.failed or missed), text)
                if missed and t.cur.p is not None:
                    t.head = t.cur              # the next clause's head
            if t.on and self.pc is not None:
                t.note(self)

        def operands(self, code, off, c, name):
            """a built-in's arguments, by the table's operand column: (None,
            the value) of an input, (the register, None) of a result"""
            v, out = c[3], []
            regs = [(v >> 16) & 255, (v >> 8) & 255, v & 255]
            if name.startswith('if_'):
                regs = regs[:1 if name in ('if_unbound', 'if_bound') else 2]
            for o, r in zip(OPERANDS.get('%02x' % (v >> 24), ()), regs):
                if o == 'imm8':
                    out.append((None, r))
                elif o.startswith('^'):
                    out.append((r, None))
                elif o != '0':
                    out.append((None, self.x[r]))
            return out

        def stop_traced(self):
            t = self.tracing
            t.want, t.stopped = False, True
            t.was = self.get_slot(t.process, 'status')
            self.set_slot(t.process, 'status', K.Atom('traced'))
            self.saved[id(t.process)] = (t.process, self.registers())
            self.tell_tracer('stopped')

        def tell_tracer(self, word):
            t = self.tracing
            self.interrupt([(t.buffer, K.Vec([K.NIL, K.Atom(word), K.NIL, 0, 0]))])

        def dispatch(self, recv, name, arity, named=None):
            t = self.tracing
            if not t.on:
                return M.dispatch(self, recv, name, arity, named)
            if t.head is not None:              # an asserted rule's body
                t.unified(self, True)
            args, level = [self.x[i] for i in range(arity)], t.cur.level + 1
            text = t.mode == 'step' and goal(K, name, args, True)
            t.entered = t.failed = False
            M.dispatch(self, recv, name, arity, named)
            # a method kl0 runs itself has no clause to show (OURS)
            if t.on and not t.entered and (self.pc is None or not isinstance(self.pc[0], K.Syn)):
                t.built_in(level, not t.failed, text if t.failed else t.mode == 'step' and goal(K, name, args, True))
                t.entered = True

        def enter_pred(self, p):
            if self.tracing.on:
                self.tracing.enter(self, p)
            M.enter_pred(self, p)

        def proceed(self):
            t = self.tracing
            if t.on:
                if t.head is not None:          # an asserted fact
                    t.unified(self, True)
                t.note(self)
                t.left(self.cont)
            M.proceed(self)

        def fail(self):
            t = self.tracing
            t.failed = True
            if not t.on:
                return M.fail(self)
            if t.head is not None:
                t.unified(self, False)
            t.note(self)
            ch = self.stack[-1] if self.stack else None
            M.fail(self)
            if ch is not None:
                t.backed(ch)

        def ready_processes(self):
            # stopped between leaving the ready queue and giving the processor
            # up (suspend/2), it is in no queue and still has to run on
            ps, t = M.ready_processes(self), self.tracing
            if t.was is not None and not t.stopped and not any(p is t.process for p in ps):
                ps = list(ps) + [t.process]
            return ps

        def switch_to(self, nxt):
            t = self.tracing
            t.on = nxt is t.process
            if t.on and t.was is not None:
                # the status it had: a trap inside suspend/2, after it has set
                # `suspended`, must not lose that
                was, t.was = t.was, None
                M.switch_to(self, nxt)
                self.set_slot(nxt, 'status', was)
                if t.leaving:
                    untrace(self, K)
                return
            M.switch_to(self, nxt)

        def interrupt(self, puts):
            self.tracing.on = False
            M.interrupt(self, puts)

        def yield_processor(self, leaving, ended):
            t = self.tracing
            if ended and leaving is t.process and not t.ended:
                t.ended, t.on = True, False
                t.lines.append('the process has ended')
                self.saved.pop(id(leaving), None)
                return self.tell_tracer('stopped')
            M.yield_processor(self, leaving, ended)
    return Traced


def operand_columns():
    """opcode -> the registers a built-in's instruction names, from the table"""
    out = {}
    with open(os.path.join(HERE, 'kl0_opcodes.tsv'), encoding='utf-8') as f:
        for line in f:
            c = line.split('\t')
            if c[0] == 'blt':
                xs = [x.strip() for x in c[3].split(';')[0].split('(')[0].split(',')]
                out[c[1]] = [x for x in xs if x and x != '-' and '=' not in x]
    return out


OPERANDS = operand_columns()
_TRACED = {}


def number(m, K, p):
    """a process's number, its context's"""
    ctx = K.deref(m.get_slot(p, 'context'))
    n = K.deref(m.get_slot(ctx, 'number')) if isinstance(ctx, K.Instance) else None
    return n if isinstance(n, int) else 99


def attach(m, K, process, buffer):
    if K not in _TRACED:
        _TRACED[K] = make_traced(K)
    m.tracing = Trace(K, process, number(m, K, process), buffer)
    m.__class__ = _TRACED[K]
    m.trace = lambda code, c: None      # kl0's loop goes through exec1


def resumed(m, K, t):
    """the stopped process may run again; woken by another meanwhile, its own
    status no longer counts"""
    t.stopped = False
    if K.deref(m.get_slot(t.process, 'status')) != K.Atom('traced'):
        t.was = None
    m.set_slot(t.process, 'status', K.ATOM_READY)


def untrace(m, K):
    m.__class__ = K.Machine
    m.trace = None
    m.tracing = None


def traced(m):
    t = getattr(m, 'tracing', None)
    return None if t is None or t.leaving else t


def detach(m, K):
    t = traced(m)
    if t is None:
        return
    if t.stopped and not t.ended:
        resumed(m, K, t)
        if t.was is not None:
            t.leaving = True
            t.want, t.mode = False, 'off'
            return
    untrace(m, K)


# ------------------------------------------------------------------ the models

LABELS = {(ST, 'class', n, a): lab for n, a, lab in [
    ('processes', 2, 'OURS (the processes that can be traced: all but the tracer and the coordinator, which '
                     'gives every window its input)'),
    ('attach', 3, 'RECONSTRUCTED-FROM-MANUAL (TR-087 PDF p11: it traces the execution of other processes); the '
                  'mechanism OURS'),
    ('detach', 1, 'OURS'),
    ('tracing', 1, 'OURS (a process is being traced)'),
    ('go', 2, 'OURS (go: on to the next trap; run: the lines are shown and it goes on; stop: it stops at the next). '
              'TM-078 PDF p17, of the KL0 break trap: "trace the flow of predicate calls, or stop and check"'),
    ('set_mode', 2, 'RECONSTRUCTED-FROM-MANUAL (TM-078 PDF p46: step, clause, procedure, spy)'),
    ('spy', 2, 'RECONSTRUCTED-FROM-MANUAL (TM-078 PDF p46-47: spy points by predicate, several)'),
    ('lines', 2, 'RECONSTRUCTED-FROM-MANUAL (the line PRINTED, TM-078 PDF p46 Fig. 1; the words FAIL and builtin OURS)'),
    ('registers', 2, 'RECONSTRUCTED-FROM-MANUAL (TM-078 PDF p47 §5: registers shown; IBR its §3); the form OURS'),
    ('memory', 3, 'RECONSTRUCTED-FROM-MANUAL (TM-078 PDF p47 §5: memory shown, its address may be a predicate '
                  'name); the form OURS'),
    ('symbol', 3, 'RECONSTRUCTED-FROM-MANUAL (TM-078 PDF p47 §5: an atom\'s number, a number\'s atom); the '
                  'numbers are kl0\'s (F6-9)'),
    ('slots', 3, 'RECONSTRUCTED-FROM-MANUAL (TM-078 PDF p47 §5: an object\'s slots, or the one named); how the '
                 'object is named OURS'),
]}


def install(models, K):
    import simpos_disk as SD
    import simpos_fs as FS

    def strings(xs):
        out = K.NIL
        for x in reversed(xs):
            if isinstance(x, str):
                v = K.Str('')
                v.set_codes(SD.codes_from_text(x))
                x = v
            out = K.Cons(x, out)
        return out

    def program(m, p):
        ctx = K.deref(m.get_slot(p, 'context'))
        e = K.deref(m.get_slot(ctx, 'entry')) if isinstance(ctx, K.Instance) else None
        return K.deref(e.args[0]) if isinstance(e, K.Vec) else None

    def model(name, arity):
        def deco(f):
            models[(ST, 'class', name, arity)] = f
            return f
        return deco

    @model('processes', 2)
    def processes(m):
        """:processes(#system_tracer, ^Items) -- LABELS"""
        run, out = K.deref(m.running_process()), []
        coordinator = K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'process'))
        # those that wait have registers kept, those not yet run are ready
        # (process's instance_array lacks what create/3 made)
        known = {id(p): p for p in [p for p, _r in m.saved.values()] + m.ready_processes()}
        for p in sorted((p for p in known.values() if isinstance(p, K.Instance)), key=lambda p: number(m, K, p)):
            st, g = K.deref(m.get_slot(p, 'status')), program(m, p)
            if st not in (K.ATOM_READY, K.ATOM_SUSPENDED) or not isinstance(g, K.Instance) or \
                    p in (run, coordinator) or g.cid == ST:
                continue
            i = number(m, K, p)
            s = K.Str('')
            s.set_codes(SD.codes_from_text('%2d  %-24s %s' % (i, g.cid.split('##', 1)[-1], st.name)))
            out.append(K.Vec([s, K.Atom('string'), p, K.Str('')]))
        return m.proceed() if m.unify(m.x[0], strings(out)) else m.fail()

    @model('attach', 3)
    def attach_(m):
        """:attach(#system_tracer, Process, Menu) -- LABELS"""
        p, w = K.deref(m.x[0]), K.deref(m.x[1])
        if os.environ.get('PSI_ENGINE') == 'native':
            return m.fail()     # ref/psinative runs its cells itself: Traced's methods are not called
        if getattr(m, 'tracing', None) is not None or not isinstance(p, K.Instance) or \
                K.deref(m.get_slot(p, 'status')) not in (K.ATOM_READY, K.ATOM_SUSPENDED):
            return m.fail()
        attach(m, K, p, K.deref(m.get_slot(w, 'buffer')))
        return m.proceed()

    @model('detach', 1)
    def detach_(m):
        """:detach(#system_tracer) -- LABELS"""
        detach(m, K)
        return m.proceed()

    @model('tracing', 1)
    def tracing(m):
        """:tracing(#system_tracer) -- LABELS"""
        return m.proceed() if traced(m) is not None else m.fail()

    def asked(m):
        return FS.text_of(K.deref(m.x[0]).codes()).strip()

    @model('go', 2)
    def go(m):
        """:go(#system_tracer, go / run / stop / flow) -- LABELS: fails when
        there is nothing stopped; `flow` goes on only after `run`"""
        t, how = traced(m), K.deref(m.x[0]).name
        if t is None:
            return m.fail()
        if how != 'flow':
            t.flow = how == 'run'
        if not t.stopped or t.ended or how == 'stop' or how == 'flow' and not t.flow:
            return m.proceed() if how == 'stop' else m.fail()
        resumed(m, K, t)
        return m.proceed()

    @model('set_mode', 2)
    def set_mode(m):
        """:set_mode(#system_tracer, step / clause / procedure / spy) -- LABELS"""
        t = traced(m)
        if t is None:
            return m.fail()
        t.mode = K.deref(m.x[0]).name
        return m.proceed()

    @model('spy', 2)
    def spy(m):
        """:spy(#system_tracer, Name) -- LABELS: set, or reset if set"""
        t, n = traced(m), asked(m).lstrip(':')
        if t is None or not n:
            return m.fail()
        if n in t.spies:
            t.spies.remove(n)
            t.lines.append('no spy point on %s' % n)
        else:
            t.spies.append(n)
            t.lines.append('spy point on %s' % n)
        return m.proceed()

    @model('memory', 3)
    def memory(m):
        """:memory(#system_tracer, Predicate, ^Lines) -- LABELS: the code of
        `name` or `name/arity` of the class running, or of `class:name`"""
        t, a = traced(m), asked(m)
        cls, _c, a = a.rpartition(':')
        name, _s, n = a.partition('/')
        if cls:
            cid = cls if '##' in cls else 'simpos##' + cls
            code = m.code(cid) if cid in m.lib.templates else None
        else:
            code = m.saved[id(t.process)][1][0][0] if t is not None and t.stopped and not t.ended else None
        out = []
        for p in (code.preds.values() if code is not None and not isinstance(code, K.Syn) else ()):
            if p.name == name and n in ('', str(p.arity)):
                out.append('%s/%d' % (p.name, p.arity))
                out += [instruction(K, m, code, c[0]) for c in sorted(p.cells) if c[1] in (0x20, 0x21, 0x60, 0xa0)]
        return m.proceed() if m.unify(m.x[1], strings(out or ['no predicate %s' % a])) else m.fail()

    @model('symbol', 3)
    def symbol(m):
        """:symbol(#system_tracer, Text, ^Lines) -- LABELS"""
        a = asked(m)
        if a.isdigit():
            got = [n for n, i in K.Atom.numbers.items() if i == int(a)]
        else:
            if a in m.lib.atoms:        # a name only the class library has so far
                K.Atom(a)
            got = ['%d' % K.Atom.numbers[a]] if a in K.Atom.numbers else []
        return m.proceed() if m.unify(m.x[1], strings(['%s = %s' % (a, got[0] if got else 'no atom')])) else m.fail()

    @model('slots', 3)
    def slots(m):
        """:slots(#system_tracer, Text, ^Lines) -- LABELS: `N` the N-th
        argument of the goal shown (a method's receiver is 1), or `#class`; a
        slot's name may follow"""
        t = traced(m)
        who, _s, slot = asked(m).partition(' ')
        obj, slot = None, slot.strip()
        if who.startswith('#'):
            cid = who[1:] if '##' in who else 'simpos##' + who[1:]
            obj = K.ClassRef(cid) if cid in m.lib.templates else None
        elif who.isdigit() and t is not None and t.stopped and t.cur.p is not None:
            xs = t.cur.args[-1:] + t.cur.args[:-1] if t.cur.p.section != 'local' else t.cur.args
            obj = K.deref(xs[int(who) - 1]) if 1 <= int(who) <= len(xs) else None
        if not isinstance(obj, (K.Instance, K.ClassRef)):
            out = ['no object %s' % who]
        else:
            co = m.lib.build(obj.cid)
            es = co.instance_slots if isinstance(obj, K.Instance) else co.class_slots
            store = m.slot_store(obj, co, 'instance' if isinstance(obj, K.Instance) else 'class')
            out = ['%s = %s' % (e.slot.short, term(K, v) if v is not None else 'code')
                   for e, v in zip(es, store) if slot in ('', e.slot.short)] or ['no slot %s' % slot]
        return m.proceed() if m.unify(m.x[1], strings(out)) else m.fail()

    @model('lines', 2)
    def lines(m):
        """:lines(#system_tracer, ^Lines) -- LABELS"""
        t = traced(m)
        got = t.lines if t else []
        if t:
            t.lines = []
        return m.proceed() if m.unify(m.x[0], strings(got)) else m.fail()

    @model('registers', 2)
    def registers(m):
        """:registers(#system_tracer, ^Lines) -- LABELS"""
        t = traced(m)
        if t is None or not t.stopped or t.ended:
            return m.fail()
        pc, x, env, _cont, _b0, stack, trail = m.saved[id(t.process)][1][:7]
        code = pc[0]
        out = ['IBR = %s @%x' % (code.id, pc[1])]
        n = len(t.cur.args) or 8
        for i in sorted(k for k in x if isinstance(k, int) and k < n):
            if not isinstance(K.deref(x[i]), K.Barrier):
                out.append('A%d = %s' % (i, term(K, x[i])))
        for i, v in enumerate(env.y if env is not None else []):
            if not isinstance(K.deref(v), K.Barrier):
                out.append('Y%d = %s' % (i, term(K, v)))
        out.append('choice points : %d   trail : %d' % (len(stack), len(trail)))
        return m.proceed() if m.unify(m.x[0], strings(out)) else m.fail()

    for k in LABELS:
        assert k in models, k


# ------------------------------------------------------------------- the drive

ITEM = '{"system tracer",  simpos##system_tracer}'
COMMANDS = ['process', 'step', 'clause', 'procedure', 'spy', 'off', 'go', 'run', 'stop', 'spy point', 'registers',
            'memory', 'symbol', 'slots', 'exit']
MENU_AT = (1060, 420)           # system_tracer.esp


def command(name, *answers):
    out = ['click l %d %d' % (MENU_AT[0] + 60, MENU_AT[1] + 27 + 16 * COMMANDS.index(name)), 'quiet']
    for a in answers:
        out += [('text', a), 'key enter', 'quiet']
    return out


# the program traced (OURS): append/3 leaves a choice point, so its second
# clause is tried after its first
DEMO = """
class tracer_demo has
nature as_program;
attribute last := 0;
instance
attribute menu := 0, got := 0;
:goal(D) :- :read(D!menu, C), C == run, !, passed(D), :goal(D);
:goal(D) :- :kill(D!menu);
:splits(D, C) :- app(X, Y, [a, b]), X = [A, C | _], !, :keep(D, C);
:keep(D, B) :- D!got := B;
local
passed(D) :- :splits(D, C), !;
passed(_);
app([], Y, Y);
app([X | L], Y, [X | Z]) :- app(L, Y, Z);
end.
class tracer_demo_start has
nature as_program;
instance
:goal(_) :- :create(#librarian_command_menu, [{position, 60, 60}, {items_list, [[
                {"run it", string, run, ""}, {"end", string, end, ""}]]}], M),
        :set_title(M, "demo"), :activate(M),
        :new(#tracer_demo, D), D!menu := M, #tracer_demo!last := D, :create(#process, P), :activate(P, D);
end.
"""
DEMO_ITEM = '{"tracer demo",    simpos##tracer_demo_start}'
END = ['click l 120 103', 'quiet'] * 2
DEMO_ROW = 2                    # tracer_demo's row among the processes
RUN_IT = ['click l 120 87', 'quiet'] * 2        # the first click selects its window


def prepare(m):
    import drawing as D
    for t in D.compile_text(DEMO, 'simpos'):
        m.lib.add(t)
    D.add_items(m, [ITEM, DEMO_ITEM])


def install_item(m):
    """the tracer in the system menu (after what is there)"""
    import drawing as D
    D.add_items(m, [ITEM])


def choose(n):
    """the Nth process of the pop-up, which opens at the click on `process`"""
    return ['click l 900 %d' % (MENU_AT[1] + 27 + 28 + 16 * n), 'quiet']


def trip():
    import drawing as D
    return [
        ('1_menu', D.menu_item(9) + D.menu_item(8)),
        ('2_processes', command('process')),
        ('3_attached', choose(DEMO_ROW)),
        ('4_step', RUN_IT + command('go') * 12),
        ('5_registers', command('registers')),
        ('6_clause', command('clause') + command('go') * 12),
        ('7_slots', command('slots', '#tracer_demo') + command('symbol', 'keep') + command('memory', 'tracer_demo:app/3')),
        ('8_spy', command('spy point', 'keep') + command('spy') + command('go') + RUN_IT),
        ('9_run', command('procedure') + command('run') + RUN_IT),
        ('11_off', command('off') * 2),         # the demo's menu is selected: the first click selects this one
        ('12_exit', command('exit') + END),
    ]


def run(plan=None, stages=None):
    import simpos_tools as TT
    return TT.run(plan or trip(), prepare, stages)


def transcript(m):
    import kl0 as K
    import simpos_tools as TT
    P = m.get_slot(K.ClassRef(ST), 'last')
    return TT.pane_history(m, m.get_slot(P, 'text'))


def main(argv):
    if argv[:1] != ['run']:
        print(__doc__)
        return 2
    import tutorial
    sess, stop, frames = run()
    print('\n'.join('| ' + s for s in transcript(sess.m)))
    print('stop:', stop)
    if '--png' in argv:
        out = argv[argv.index('--png') + 1]
        os.makedirs(out, exist_ok=True)
        for k, rows in frames.items():
            tutorial.png(rows, os.path.join(out, 'system_tracer_%s.png' % k))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
