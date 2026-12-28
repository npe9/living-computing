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

- after every command drawn on any frame (psi/winfb.py): the command, its
  operands, its status, the CRC of the frame's rows it may touch and four
  on each side, and of the area drawn on or saved; at every 50th command of
  all the frame, at every 200th of the whole save memory;
- every class loaded (psi/librarian.py add): its whole template, each cell;
  and when the program ends every class of every library built, its order,
  its combined methods, its slots and their hash tables.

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
# records of other things: the machine's number is one of these, or the frame's or library's number
DRAWN, LOADED, BUILT, ENDED = 0xd0000000, 0xc0000000, 0xb0000000, 0xa0000000
# faults for --inject, each a wrong value the engine run is given once
INJECT = {
    'var': 'one variable more is made at instruction 5,000',
    'reg': 'A0 is given the integer 77 before instruction 5,000',
    'slot': 'the newest choice point is dropped at the first instruction after 5,000 that has one',
    'dot': 'one dot of the frame is turned over after the 100th command drawn',
    'word': 'one word of the save memory is changed after the 100th command drawn',
    'cell': 'one cell of the 20th class loaded has its last bit turned over',
    'method': 'one class has two primary methods of a selector in the other order',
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

    watch(K, native, inject, lambda *r: write(pack(*r)), out.flush)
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


def plain(x):
    """X, a loaded thing, as text: its class and every attribute"""
    if isinstance(x, dict):
        return '{%s}' % ','.join('%s:%s' % (plain(k), plain(v)) for k, v in x.items())
    if isinstance(x, (list, tuple)):
        return '%s(%s)' % ('l' if isinstance(x, list) else 't', ','.join(map(plain, x)))
    if isinstance(x, (set, frozenset)):
        return 's(%s)' % ','.join(sorted(map(plain, x)))
    if x is None or isinstance(x, (int, str, bytes, float)):
        return repr(x)
    d = getattr(x, '__dict__', None)
    if d is None:
        return re.sub(r' at 0x[0-9a-f]+', '', repr(x))
    return '%s<%s>' % (type(x).__name__, ','.join('%s=%s' % (k, plain(d[k])) for k in sorted(d)))


def crc(x):
    return zlib.crc32(plain(x).encode('utf-8', 'surrogatepass'))


def tables(co):
    """a class object as built: predicates by where they are"""
    def pred(p):
        return p[0], p[1].name, p[1].arity, p[1].kind, p[1].offset
    out = [co.id, co.order, co.opaque, co.complete]
    for ms, mt, ss, st in ((co.class_methods, co.class_method_table, co.class_slots, co.class_slot_table),
                           (co.instance_methods, co.instance_method_table, co.instance_slots,
                            co.instance_slot_table)):
        out.append([(k, c.selector, c.section, *([pred(p) for p in ps] for ps in (c.before, c.primaries, c.after)))
                    for k, c in ms.items()])
        out += [mt.bits, mt.mask, mt.index, [(k, c.selector) for k, c in mt.contents]]
        out.append([(e.number, e.slot.name, e.slot.flag, e.owner) for e in ss])
        out += [st.bits, st.mask, st.index, st.contents]
    return out


def watch(K, native, inject, put, flush):
    """a record for each command drawn and each class loaded"""
    import atexit
    import winfb
    frames, n = {}, [0]

    def rows(fr, op, a):
        """the bytes of the frame's rows the command may have touched"""
        prim = op >> 4
        if n[0] % 50 == 0 or prim not in (winfb.FILL, winfb.LINE, winfb.GLYPH, winfb.COPY):
            y0, y1 = 0, winfb.H
        else:
            y0, h = {winfb.FILL: (1, a[3]), winfb.GLYPH: (3, 64), winfb.COPY: (5, a[3]),
                     winfb.LINE: (1, 0)}[prim]
            y0 = a[y0]
            y1 = y0 + h
            if prim == winfb.LINE:
                y0, y1 = min(a[1], a[3]), max(a[1], a[3]) + a[4]
            y0, y1 = max(0, min(y0, winfb.H) - 4), min(winfb.H, y1 + 4)
        if native:
            return fr.pbm()[-160 * winfb.H:][160 * y0:160 * y1]
        return b''.join(r.to_bytes(160, 'big') for r in fr.rows[y0:y1])

    def drawn(fr, op, a, st):
        a = [int(v) for v in (list(a) + [0] * 6)[:6]]
        me = frames.setdefault(id(fr), (len(frames) + 1, fr))[0]       # kept, so that no id is used twice
        n[0] += 1
        if inject and native and n[0] == 100:
            if inject == 'dot':
                fr.set_row(500, fr.row(500) ^ 1 << 640)
            elif inject == 'word':
                fr.save[4321] ^= 4
        area = None
        if op >> 4 == winfb.SAVE and st == 0:
            x, y, w, h, base = fr.slots[a[0] & 0xff]
            area = base, (w + 15) // 16 * h
        elif fr.dst is not None:
            area = fr.dst[0], fr.dst[1] * fr.dst[3]
        words = 0 if area is None else zlib.crc32(fr.save[area[0]:area[0] + area[1]])
        if n[0] % 200 == 0:
            words = zlib.crc32(fr.save, words)
        put(DRAWN | me, op, zlib.crc32(repr(a).encode()), st, words, 0, 0, 0, zlib.crc32(rows(fr, op, a)))
    if native:
        import draw
        import psinative
        draw.trace(psinative.N, drawn)
    else:
        command = winfb.Frame.command

        def traced(self, op, a):
            st = command(self, op, a)
            drawn(self, op, a, 255 if st is None else st)
            return st
        winfb.Frame.command = traced
    LB = K.LB
    libs, loaded = {}, [0]
    add = LB.Librarian.add

    def adds(self, t):
        me = libs.setdefault(id(self), (len(libs) + 1, self))[0]
        loaded[0] += 1
        if inject == 'cell' and native and loaded[0] == 20:
            c = t.preds()[0].cells
            c[1] = c[1][:-1] + (c[1][-1] ^ 1,)
        got = add(self, t)
        put(LOADED | me, zlib.crc32(t.id.encode()), len(self.atoms), loaded[0], 0, 0, 0, 0, crc(t))
        return got
    LB.Librarian.add = adds

    def built():
        LB.Librarian.add = add
        tabled = 0
        bad = inject == 'method' and native
        for me, lib in libs.values():
            for cid in lib.templates:
                tabled += 1
                try:
                    co = lib.build(cid)
                except LB.LoadError as e:
                    put(BUILT | me, zlib.crc32(cid.encode()), 0, 0, 0, 0, 0, 0, zlib.crc32(str(e).encode()))
                    continue
                for c in co.instance_methods.values() if bad else ():
                    if len(c.primaries) > 1:
                        c.primaries.reverse()
                        bad = False
                        break
                put(BUILT | me, zlib.crc32(cid.encode()), 0, 0, 0, 0, 0, 0, crc(tables(co)))
        put(ENDED, n[0], loaded[0], tabled, 0, 0, 0, 0, 0)
        flush()
    atexit.register(built)


def start(backend, every, limit, inject, prog, text=None):
    r, w = os.pipe()
    env = dict(os.environ)
    env.pop('PSI_ENGINE', None)
    env['PYTHONHASHSEED'] = '0'
    env['PSI_GC'] = 'off'       # kl0's collector shortens the trail; the engine has none (psi/psigc.py)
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
    """-> (records equal, of them (commands drawn, classes loaded, classes
    built), first difference or None, both outputs)"""
    a, fa, oa = start('kl0', every, limit, '', prog)
    b, fb, ob = start('native', every, limit, inject, prog)
    n, size, diff, last = 0, REC.size, None, b''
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
        last = x[-size:]
    other = (0, 0, 0)
    if not diff and last and REC.unpack(last)[0] == ENDED:
        other = REC.unpack(last)[1:4]
        n -= sum(other) + 1
    if diff:
        for p in (a, b):
            p.kill()
    a.wait(), b.wait()
    fa.close(), fb.close()
    return n, other, diff, (said(oa), said(ob)), (a.returncode, b.returncode)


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
    n, other, diff, (ta, tb), rc = compare(every, limit, inject, argv)
    what = ' '.join([os.path.basename(argv[0])] + argv[1:])
    if diff:
        kind = {0xd: 'a command drawn (its number is the operation, cell its operands, steps its status)',
                0xc: 'a class loaded', 0xb: 'a class built'}.get((diff[0] or diff[1])[0] >> 28)
        print('%s: DIFFERENT at instruction %d (%d equal before it)%s' % (what, n + 1, n,
                                                                          ': ' + kind if kind else ''))
        for name, d in zip(('kl0.py', 'native'), diff):
            print('  %-7s %s' % (name, 'ended' if d is None else ', '.join(
                '%s %s' % (f, hex(v) if f in ('cell', 'code', 'registers') else v) for f, v in zip(FIELDS, d))))
        if diff[0] and diff[1] and not inject and not kind:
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
    print('%s: IDENTICAL, %d instructions, the registers compared at %d; %d commands drawn, %d classes loaded, '
          '%d built' % (what, n, n // every, *other))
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
