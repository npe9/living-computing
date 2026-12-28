#!/usr/bin/env python3
"""SIMPOS's system tracer, the KL0 tracer (REC-S15): the machine side of
psi/standin/system_tracer.esp.  A stand-in, NOT SIMPOS; what is held and what
is ours: psi/readme/system_tracer.md.

    python3 -I psi/kl0_tracer.py run [--png DIR]     the drive

HELD, in prose only: TR-087 PDF p11 §5.4: "a program also written in ESP.  It
runs as a separate process and traces the execution of other processes in the
mnemonic form.  The system tracer was implemented for tracing KL0 level
execution while the runtime support system can only trace ESP-level
execution"; and the ESP manual's kernel table (overview-e.tex 1168-1169).

THE MECHANISM (OURS; the PSI's firmware raised trace exceptions, TR-087 p11):
while a process is traced the machine's class is Traced below, a subclass of
kl0.Machine, so kl0.py is not edited and an untraced run is not slowed.  A
traced process stops before an instruction: its registers are kept as those of
any process that gives up the processor, its status is `traced`, and the word
`stopped` is put in the tracer's menu, as a click would be, which wakes the
tracer's process.

THE BOXES.  Each KL0 predicate entered (a send, or a local call) is a box
with the four ports TR-087 p10's "procedure box control flow model" and TR-057
p8 name: CALL, EXIT, REDO, FAIL.  A box exits when the machine returns to the
continuation it was entered with, so one return may leave several (a last call
gives its caller's continuation on); a failure fails the open boxes up to the
one that made the choice point, and redoes the finished ones on the way
down to it.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ST = 'simpos##system_tracer'
PORTS = ('CALL', 'EXIT', 'REDO', 'FAIL')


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
    if isinstance(t, K.Atom):
        return '[]' if t == K.NIL else t.name
    if isinstance(t, K.Vec):
        xs = [term(K, a, depth + 1) for a in t.args[:5]]
        return '{%s}' % ','.join(xs + ['...'] * (len(t.args) > 5))
    if isinstance(t, K.Cons):
        xs = []
        while isinstance(t, K.Cons) and len(xs) < 5:
            xs.append(term(K, t.args[0], depth + 1))
            t = K.deref(t.args[1])
        end = '' if t == K.NIL else '|...' if isinstance(t, K.Cons) else '|' + term(K, t, depth + 1)
        return '[%s%s]' % (','.join(xs), end)
    return str(t)


class Box:
    __slots__ = ('no', 'depth', 'up', 'name', 'args', 'method', 'cont')

    def __init__(self, no, up, name, args, method, cont):
        self.no, self.up, self.name, self.args = no, up, name, args
        self.depth = up.depth + 1 if up else 0
        self.method, self.cont = method, cont

    def goal(self, K):
        if self.method:                     # the receiver first, as ESP writes it
            xs = self.args[-1:] + self.args[:-1]
        else:
            xs = self.args
        return ('%s%s(%s)' % (':' * self.method, self.name, ','.join(term(K, a) for a in xs))
                if xs else self.name)

    def ups(self):
        b, out = self, []
        while b is not None:
            out.append(b)
            b = b.up
        return out


class Trace:
    """what the tracer knows of the process it traces"""

    def __init__(self, K, process, buffer):
        self.K, self.process, self.buffer = K, process, buffer
        self.on = False             # the traced process is running
        self.stopped = self.ended = False
        self.mode = 'port'          # or 'instruction'
        self.how = 'step'           # or 'skip', 'leap'
        self.skip = None            # the box a skip waits for
        self.spies = []
        self.lines, self.want = [], False
        self.count = 0
        self.root = self.cur = Box(0, None, '-', [], False, None)
        self.last = None            # the box of the last port shown, still open
        self.made = {}              # id(choice point) -> (it, the box that made it)
        self.go = False             # the instruction it stopped before may run
        self.sending = None

    # -- the ports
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

    def enter(self, m, name, arity, method):
        self.count += 1
        self.cur = Box(self.count, self.cur, name, [m.x[i] for i in range(arity)], method, m.cont)
        self.port('CALL', self.cur)

    def left(self, k):
        """the machine returns to the continuation K"""
        while self.cur.up is not None and self.cur.cont is k:
            self.port('EXIT', self.cur)
            self.cur = self.cur.up

    def failed(self, ch):
        e = self.made.get(id(ch))
        to = e[1] if e is not None and e[0] is ch else self.root
        above, below, b = to.ups(), [], self.cur
        while b not in above:
            below.append(b)
            b = b.up
        redone = [(b, b.goal(self.K)) for b in reversed(above[:above.index(b)])]
        yield                       # the bindings are undone here
        for b in below:
            self.port('FAIL', b)
        for b, goal in redone:      # as it was at its EXIT
            self.port('REDO', b, goal)
        self.cur = to

    def port(self, name, b, goal=None):
        spied = b.name in self.spies
        if self.how == 'skip':
            if b is not self.skip or name not in ('EXIT', 'FAIL'):
                return
        elif self.how == 'leap' and not (spied and name in ('CALL', 'REDO')):
            return
        self.how = 'step'
        self.last = b if name in ('CALL', 'REDO') else None
        self.lines.append('%s(%d)%d %s> %s' % ('+' if spied else ' ', b.no, b.depth, name, goal or b.goal(self.K)))
        self.want = True


def instruction(K, m, code, off):
    """an instruction in the mnemonic form: the class, the cell, the mnemonic
    of kl0_opcodes.tsv (its labels there), its operands"""
    c = code.cells.get(off)
    at = '      %s @%x  ' % (code.id, off)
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
            if t.go:
                t.go = False
            else:
                if t.mode == 'instruction' and t.how == 'step' and not isinstance(code, K.Syn):
                    t.lines.append(instruction(K, self, code, off))
                    t.want = True
                if t.want:
                    return self.stop_traced()
            t.sending = None
            M.exec1(self)
            if t.on and self.pc is not None:
                t.note(self)

        def stop_traced(self):
            t = self.tracing
            t.want, t.stopped = False, True
            self.set_slot(t.process, 'status', K.Atom('traced'))
            self.saved[id(t.process)] = (t.process, self.registers())
            self.tell_tracer('stopped')

        def tell_tracer(self, word):
            t = self.tracing
            self.interrupt([(t.buffer, K.Vec([K.NIL, K.Atom(word), K.NIL, 0, 0]))])

        def dispatch(self, recv, name, arity, named=None):
            t = self.tracing
            if t.on:
                t.enter(self, name, arity, True)
                t.sending = t.cur
            M.dispatch(self, recv, name, arity, named)
            t.sending = None

        def enter_pred(self, p):
            t = self.tracing
            # a send's own predicate is the send's box; the parts of a
            # combined method (its primaries and demons) are boxes in it
            if t.on and t.sending is None:
                t.enter(self, p.name, p.arity, False)
            t.sending = None
            M.enter_pred(self, p)

        def proceed(self):
            t = self.tracing
            t.sending = None
            if t.on:
                t.note(self)
                t.left(self.cont)
            M.proceed(self)

        def fail(self):
            t = self.tracing
            t.sending = None
            if not (t.on and self.stack):
                return M.fail(self)
            t.note(self)
            ports = t.failed(self.stack[-1])
            next(ports)
            M.fail(self)
            next(ports, None)

        def switch_to(self, nxt):
            self.tracing.on = nxt is self.tracing.process
            M.switch_to(self, nxt)

        def interrupt(self, puts):
            self.tracing.on = False
            M.interrupt(self, puts)

        def yield_processor(self, leaving, ended):
            t = self.tracing
            if ended and leaving is t.process and not t.ended:
                t.ended, t.on = True, False
                t.lines.append('      the process has ended')
                self.saved.pop(id(leaving), None)
                return self.tell_tracer('stopped')
            M.yield_processor(self, leaving, ended)
    return Traced


_TRACED = {}


def attach(m, K, process, buffer):
    if K not in _TRACED:
        _TRACED[K] = make_traced(K)
    m.tracing = Trace(K, process, buffer)
    m.__class__ = _TRACED[K]
    m.trace = lambda code, c: None      # kl0's loop goes through exec1


def detach(m, K):
    t = getattr(m, 'tracing', None)
    if t is None:
        return
    if t.stopped:
        m.set_slot(t.process, 'status', K.ATOM_READY)
    m.__class__ = K.Machine
    m.trace = None
    m.tracing = None


# ------------------------------------------------------------------ the models

LABELS = {(ST, 'class', n, a): lab for n, a, lab in [
    ('processes', 2, 'OURS (the processes that can be traced: all but the tracer and the coordinator, which '
                     'gives every window its input)'),
    ('attach', 3, 'RECONSTRUCTED-FROM-MANUAL (TR-087 PDF p11: it traces the execution of other processes); the '
                  'mechanism OURS'),
    ('detach', 1, 'OURS'),
    ('tracing', 1, 'OURS (a process is being traced)'),
    ('go', 2, 'RECONSTRUCTED-FROM-MANUAL (TR-087 PDF p10: "interactive control (skip, redo, etc.)", of the runtime '
              'support); step, skip, leap, fail are the debugger\'s words (TM-181 PDF p4), here by INFERENCE'),
    ('set_mode', 2, 'INFERENCE (ports or instructions: "KL0 machine instruction execution level", overview-e.tex '
                    '1168-1169)'),
    ('spy', 2, 'INFERENCE (the debugger\'s spy points, TM-229 PDF p7)'),
    ('lines', 2, 'RECONSTRUCTED-FROM-MANUAL (the port lines after TM-181 PDF p4; the instruction lines "in the '
                 'mnemonic form", TR-087 PDF p11, their form OURS)'),
    ('registers', 2, 'OURS (the argument registers, the environment, the stacks\' heights)'),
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

    def number(m, p):
        ctx = K.deref(m.get_slot(p, 'context'))
        n = K.deref(m.get_slot(ctx, 'number')) if isinstance(ctx, K.Instance) else None
        return n if isinstance(n, int) else 99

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
        for p in sorted((p for p in known.values() if isinstance(p, K.Instance)), key=lambda p: number(m, p)):
            st, g = K.deref(m.get_slot(p, 'status')), program(m, p)
            if st not in (K.ATOM_READY, K.ATOM_SUSPENDED) or not isinstance(g, K.Instance) or \
                    p in (run, coordinator) or g.cid == ST:
                continue
            i = number(m, p)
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
        return m.proceed() if getattr(m, 'tracing', None) is not None else m.fail()

    @model('go', 2)
    def go(m):
        """:go(#system_tracer, How) -- LABELS: the traced process, stopped,
        goes on; fails when it is not stopped"""
        t, how = getattr(m, 'tracing', None), K.deref(m.x[0]).name
        if t is None or not t.stopped or t.ended:
            return m.fail()
        t.how, t.skip = how, None
        if how == 'skip':
            t.skip = t.last
            if t.last is None:              # nothing entered: as step
                t.how = 'step'
        elif how == 'fail':
            t.how = 'step'
            _p, r = m.saved[id(t.process)]
            # the goal just called fails: the process will take the failure
            # when it runs again, with its own registers
            m.saved[id(t.process)] = (_p, ((K.Syn('system tracer', [('fail',)]), 0),) + tuple(r[1:]))
        t.stopped, t.go = False, True
        m.set_slot(t.process, 'status', K.ATOM_READY)
        return m.proceed()

    @model('set_mode', 2)
    def set_mode(m):
        """:set_mode(#system_tracer, port / instruction) -- LABELS"""
        t = getattr(m, 'tracing', None)
        if t is None:
            return m.fail()
        t.mode = K.deref(m.x[0]).name
        return m.proceed()

    @model('spy', 2)
    def spy(m):
        """:spy(#system_tracer, Name) -- LABELS: set, or reset if set"""
        t, n = getattr(m, 'tracing', None), FS.text_of(K.deref(m.x[0]).codes()).strip().lstrip(':')
        if t is None or not n:
            return m.fail()
        if n in t.spies:
            t.spies.remove(n)
            t.lines.append('      no spy point on %s' % n)
        else:
            t.spies.append(n)
            t.lines.append('      spy point on %s' % n)
        return m.proceed()

    @model('lines', 2)
    def lines(m):
        """:lines(#system_tracer, ^Lines) -- LABELS"""
        t = getattr(m, 'tracing', None)
        got = t.lines if t else []
        if t:
            t.lines = []
        return m.proceed() if m.unify(m.x[0], strings(got)) else m.fail()

    @model('registers', 2)
    def registers(m):
        """:registers(#system_tracer, ^Lines) -- LABELS"""
        t = getattr(m, 'tracing', None)
        if t is None or not t.stopped or t.ended:
            return m.fail()
        pc, x, env, _cont, _b0, stack, trail = m.saved[id(t.process)][1][:7]
        code = pc[0]
        out = ['      at %s @%x' % (code.id, pc[1])]
        n = len(t.last.args) if t.last else 8
        for i in sorted(k for k in x if isinstance(k, int) and k < n):
            if not isinstance(K.deref(x[i]), K.Barrier):
                out.append('      A%d = %s' % (i, term(K, x[i])))
        for i, v in enumerate(env.y if env is not None else []):
            if not isinstance(K.deref(v), K.Barrier):
                out.append('      Y%d = %s' % (i, term(K, v)))
        out.append('      choice points : %d   trail : %d   depth : %d' % (len(stack), len(trail), t.cur.depth))
        return m.proceed() if m.unify(m.x[0], strings(out)) else m.fail()

    for k in LABELS:
        assert k in models, k


# ------------------------------------------------------------------- the drive

ITEM = '{"system tracer",  simpos##system_tracer}'
COMMANDS = ['process', 'step', 'skip', 'leap', 'fail', 'registers', 'instructions', 'ports', 'spy', 'no trace', 'exit']
MENU_AT = (1060, 420)           # system_tracer.esp


def command(name, *answers):
    out = ['click l %d %d' % (MENU_AT[0] + 60, MENU_AT[1] + 27 + 16 * COMMANDS.index(name)), 'quiet']
    for a in answers:
        out += [('text', a), 'key enter', 'quiet']
    return out


# the program traced (OURS): append/3 leaves a choice point, so all four
# ports come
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
        # 6: the queue's object is taken out by given/3 (post_queue.esp, F6-45)
        ('4_call', RUN_IT + command('step') * 6),
        ('5_registers', command('registers')),
        ('6_instructions', command('instructions') + command('step') * 8),
        ('7_redo', command('ports') + command('step') * 6),
        ('8_skip', command('step') * 2 + command('skip') + command('step')),
        ('9_leap', command('spy', 'keep') + command('leap') + RUN_IT),
        ('10_fail', command('fail') + command('step')),
        ('11_no_trace', command('no trace')),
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
