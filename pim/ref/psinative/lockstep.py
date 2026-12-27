#!/usr/bin/env python3
"""kl0.py and the native engine in lockstep (OURS; README.md "Lockstep").

    python3 ref/psinative/lockstep.py [--every N] [--max STEPS] PROGRAM [ARG ...]

runs PROGRAM (any Python program using psi/kl0.py: a test file, a
session) twice at once, on kl0.py and on the engine, with a hook before
each KL0 instruction of every machine the program makes, slot
initialisations' sub-machines included, and compares as they go:

- at every instruction: the machine, the class and cell of the pc, the
  steps counted, the heights of the choice-point stack and the trail, the
  cut barrier and the number of variables made so far (so a variable made
  at another moment is caught at the next instruction);
- at every N-th (default 101; 1 is every one): the whole register state,
  every argument register, permanent variable, the structure pointer, the
  sender and the innermost continuations, each term written out to depth 6
  with its variables' names and its objects' creation numbers.

A combined method's own steps (kl0 Syn) have no cell and no hook: what
they did is compared at the next instruction, the steps counted included.
Prints the first difference with both sides, or IDENTICAL and the counts;
then compares what the two runs printed (seconds apart).  --max stops both
after STEPS instructions.  --inject NAME plants a fault in the engine's run
(INJECT below) to show the comparison finds it.
"""
import os
import re
import signal
import struct
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
PSI = os.path.abspath(os.path.join(HERE, '..', '..', 'psi'))
REC = struct.Struct('<IIIQIIIQI')       # machine, code crc, cell, steps, stack, trail, b0, variables, digest
FIELDS = ('machine', 'code', 'cell', 'steps', 'choice points', 'trail', 'b0', 'variables', 'registers')
# faults for --inject, each a wrong value the engine run is given once
INJECT = {
    'var': 'one variable more is made at instruction 5,000',
    'reg': 'A0 is given the integer 77 before instruction 5,000',
    'slot': 'the newest choice point is dropped at the first instruction after 5,000 that has one',
}


def child(argv):
    fd, every, limit, inject = int(argv[0]), int(argv[1]), int(argv[2]), argv[3]
    prog = argv[4:]
    sys.path.insert(0, PSI)
    import kl0 as K
    native = os.environ.get('PSI_ENGINE') == 'native'
    out = os.fdopen(fd, 'wb', 1 << 16)
    crcs, machines, count = {}, [0], [0]
    pack, write = REC.pack, out.write
    if os.environ.get('LOCKSTEP_TEXT'):
        at = int(os.environ['LOCKSTEP_TEXT'])
    else:
        at = -1

    def term(t, d):
        t = K.deref(t)
        if isinstance(t, K.Var):
            return t.name
        if isinstance(t, K.Instance):
            return '<%s %d>' % (t.cid, t.order())
        if isinstance(t, K.Cons):
            if d == 0:
                return '[..]'
            return '[%s|%s]%s' % (term(t.args[0], d - 1), term(t.args[1], d - 1), '*' if getattr(t, 'frozen', 0) else '')
        if isinstance(t, K.Vec):
            if d == 0:
                return '{..%d}' % len(t.args)
            return '{%s}%s%s' % (','.join(term(a, d - 1) for a in t.args), '^' if t.heap else '',
                                 '*' if getattr(t, 'frozen', 0) else '')
        if isinstance(t, K.Str):
            return 's%d%r' % (t.type, t.code_list())
        if isinstance(t, K.Flt):
            return 'f%08x' % t.bits
        if isinstance(t, K.Barrier):
            return '|%d|' % t.b
        return '%s:%s' % (type(t).__name__, t if isinstance(t, (int, K.Atom)) else repr(t))

    def state(m):
        s = ['%d=%s' % (i, term(v, 6)) for i, v in sorted(m.x.items())]
        env = m.env
        if env is not None:
            s += ['y%d=%s' % (i, term(v, 6)) for i, v in enumerate(env.y)]
            s.append('b0 %d' % env.b0)
        S = m.S
        if S is not None:
            s.append('S %d %d %s' % (S[1], len(S), ','.join(term(a, 4) for a in S[0][:40])))
        k, n = m.cont, 0
        while k is not None and k != ('halt',) and n < 4:
            s.append('k %s@%x %d' % (k[0].id, k[1], k[3]))
            k, n = k[2].cont if k[2] is not None else None, n + 1
        s.append('%s %s' % (m.sender, getattr(m.b0, 'depth', 0)))
        return '\n'.join(s)

    def attach(m):
        machines[0] += 1
        me = machines[0]
        e = m._e if native else None
        if native:
            e.raw_trace = True

        def hook(code, cell):
            n = count[0] = count[0] + 1
            if limit and n > limit:
                out.flush()
                sys.stdout.flush()
                os._exit(0)
            if inject and native and n >= 5000:
                fault(m, n)
            if native:
                steps, stack, trail, nv, b0 = e.probe()
            else:
                steps, stack, trail, nv, b0 = m.steps, len(m.stack), len(m.trail), K.Var.n, m.b0
            c = crcs.get(code.id)
            if c is None:
                c = crcs[code.id] = zlib.crc32(code.id.encode())
            if every == 1 or n % every == 0:
                if native:
                    e.flush()
                t = state(m)
                if n == at:
                    sys.stderr.write('%s @%x step %d\n%s\n' % (code.id, cell[0], steps, t))
                d = zlib.crc32(t.encode('utf-8', 'surrogatepass'))
            else:
                d = 0
            write(pack(me, c, cell[0], steps, stack, trail, b0, nv, d))
        m.trace = hook

    done = [False]

    def fault(m, n):
        if done[0]:
            return
        if inject == 'var':
            K.Var()
        elif inject == 'reg':
            m.x[0] = 77
        elif inject == 'slot':
            if not len(m.stack):
                return
            m.stack.pop()
        done[0] = True

    init = K.Machine.__init__

    def __init__(self, *a, **k):
        init(self, *a, **k)
        attach(self)
    K.Machine.__init__ = __init__
    import runpy
    sys.argv = prog
    sys.path.insert(0, os.path.dirname(os.path.abspath(prog[0])))
    try:
        runpy.run_path(prog[0], run_name='__main__')
    finally:
        out.flush()


def start(backend, every, limit, inject, prog, text=None):
    r, w = os.pipe()
    env = dict(os.environ)
    env.pop('PSI_ENGINE', None)
    env['PYTHONHASHSEED'] = '0'
    if backend == 'native':
        env['PSI_ENGINE'] = 'native'
    if text:
        env['LOCKSTEP_TEXT'] = str(text)
    f = tempfile.TemporaryFile('w+')
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--child', str(w), str(every), str(limit),
                          inject] + prog, env=env, pass_fds=(w,), stdout=f, stderr=subprocess.STDOUT)
    os.close(w)
    return p, os.fdopen(r, 'rb', 1 << 20), f


def said(f):
    f.seek(0)
    # not compared: seconds, addresses, and simpos_live's count of screen
    # messages, which it joins by the clock (FLUSH_MS)
    return re.sub(r'\bin [\d.]+ ?s\b|\b[\d.]+ ?s\b|0x[0-9a-f]+|\'[A-Z]\': \d+', '', f.read())


def compare(every, limit, inject, prog):
    """-> (records equal, first difference or None, both outputs)"""
    a, fa, oa = start('kl0', every, limit, '', prog)
    b, fb, ob = start('native', every, limit, inject, prog)
    n, size, diff = 0, REC.size, None
    signal.signal(signal.SIGTERM, lambda *_: (a.kill(), b.kill(), sys.exit('lockstep: stopped')))
    chunk = size * 4096
    while True:
        x, y = fa.read(chunk), fb.read(chunk)
        if x != y:
            k = 0
            while x[k:k + size] == y[k:k + size]:
                k += size
            n += k // size
            diff = [REC.unpack(z[k:k + size]) if len(z) >= k + size else None for z in (x, y)]
            break
        if not x:
            break
        n += len(x) // size
    if diff:
        for p in (a, b):
            p.kill()
    a.wait(), b.wait()
    fa.close(), fb.close()
    return n, diff, (said(oa), said(ob)), (a.returncode, b.returncode)


def main(argv):
    every, limit, inject = 101, 0, ''
    while argv and argv[0].startswith('--'):
        if argv[0] == '--every':
            every = int(argv[1])
        elif argv[0] == '--max':
            limit = int(argv[1])
        elif argv[0] == '--inject':
            inject = argv[1]
            if inject not in INJECT:
                sys.exit('--inject: %s' % '; '.join('%s: %s' % x for x in INJECT.items()))
        else:
            sys.exit(__doc__)
        argv = argv[2:]
    if not argv:
        sys.exit(__doc__)
    n, diff, (ta, tb), rc = compare(every, limit, inject, argv)
    what = ' '.join([os.path.basename(argv[0])] + argv[1:])
    if diff:
        print('%s: DIFFERENT at instruction %d (%d equal before it)' % (what, n + 1, n))
        for name, d in zip(('kl0.py', 'native'), diff):
            print('  %-7s %s' % (name, 'ended' if d is None else ', '.join(
                '%s %s' % (f, hex(v) if f in ('cell', 'code', 'registers') else v) for f, v in zip(FIELDS, d))))
        if diff[0] and diff[1] and not inject:
            # both sides' registers in full at that instruction
            for b in ('kl0', 'native'):
                p, f, o = start(b, 1, n + 1, '', argv, text=n + 1)
                while f.read(1 << 20):
                    pass
                p.wait()
                o.seek(0)
                t = o.read()
                print('--- %s\n%s' % (b, t[-3000:]))
        else:
            print('--- kl0.py printed\n%s\n--- native printed\n%s' % (ta[-1500:], tb[-1500:]))
        return 1
    print('%s: IDENTICAL, %d instructions, the registers compared at %d' % (what, n, n // every))
    if ta != tb or rc[0] != rc[1]:
        print('%s: but the programs PRINTED different things (exit %s, %s)' % (what, *rc))
        import difflib
        for ln in list(difflib.unified_diff(ta.splitlines(), tb.splitlines(), 'kl0.py', 'native', lineterm=''))[:30]:
            print('  ' + ln)
        return 1
    print('%s: the same output (exit %s)' % (what, rc[0]))
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--child']:
        child(sys.argv[2:])
    else:
        sys.exit(main(sys.argv[1:]))
