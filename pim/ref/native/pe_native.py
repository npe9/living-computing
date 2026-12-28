#!/usr/bin/env python3
"""pimm_pe.py's System run by the native emulator (OURS, multicore_plan.md
S3).  ref/pimm is not changed: this module patches, in its own process,

  - pimm_pe.System.__init__: each new System's PEs are tracked (their
    memory's writes, the collections made on the Python side), and the
    loaded machine they copy is exported once as a base;
  - pimm_pe.System.run: the System's state goes to `pimnative serve`
    (src/serve.rs), the native System runs it, and its state comes back
    into the same Python objects, so that a bench reads and pokes them
    between runs as it does with pimm_pe.py;
  - pimm_gc.collect: a collection made on the Python side (a bench's
    PE.collect) is noted, so the next put sends the moved heap.

    import pe_native; pe_native.install()     then run a pimm_pe bench

The Python objects stay the authority between runs.  Between runs only
what changed goes across: the memory cells a bench wrote, the heap a
Python-side collection moved; every other field (registers, counters,
the PE tables, the network) is sent whole each way (small).  A forked
child starts its own server and sends its Systems whole.  drive() is
m5_boot.boot's loop (m6_mgtpn.drive) run natively, the FEP on PE 0
served from here (fep_bridge's requests).

Env: PIMNATIVE_BIN (the binary), PE_NATIVE_TMP (the work directory's
parent; default the system's), PE_NATIVE_SEED (a randomized schedule,
native only: src/pe.rs System::run), PE_NATIVE_INJECT (the native
injections, pe_inject.py), PE_NATIVE_THREADS=1 (S4: one OS thread a PE,
src/threads.rs; checked by answers, pe_threads.py), PE_NATIVE_JITTER
(with threads: a seeded yield at sends and before idling).
"""
import array
import ast
import atexit
import builtins
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import weakref
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
PIMM = os.path.join(HERE, '..', 'pimm')
sys.path.insert(0, PIMM)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402
import pimm_gc  # noqa: E402
import pimm_pe  # noqa: E402
import fep as fepm  # noqa: E402

BINARY = os.environ.get('PIMNATIVE_BIN') or os.path.join(HERE, 'target', 'release', 'pimnative')
PRESENT = 1 << 63
M32 = 0xffffffff
ABSENT = 0xff
INJECT = {'local': 1, 'lifo': 2, 'nowake': 4, 'oldwait': 8, 'no_unify': 16, 'node0': 64,
          # S4 (src/quiet.rs), threads only
          'lost_wake': 1 << 8, 'racy_count': 1 << 9, 'no_quiet_wait': 1 << 10,
          # src/sched.rs: row 21 (the slit check's resource count), row 20
          # (an inbox bell ends a chain), row 9 (the priority goal stack)
          'no_consume': 1 << 12, 'no_bell': 1 << 13, 'no_prio': 1 << 14,
          # a collection asked for ends a chain (gog's unload, 2026-12-27)
          'no_gc_slit': 1 << 15}

STATS = {'runs': 0, 'native_s': 0.0, 'put_cells': 0, 'get_cells': 0, 'puts': 0}


def cell(w):
    t, v = w
    if not (0 <= t < 256 and 0 <= v <= M32):
        raise RuntimeError('pe_native: a word outside (u8, u32): %r' % (w,))
    return PRESENT | t << 32 | v


def word(c):
    return ((c >> 32) & 0xff, c & M32)


def ow(w):
    return None if w is None else [w[0], w[1]]


def tw(j):
    return None if j is None else (j[0], j[1])


# ---- the server ------------------------------------------------------------
class Server:
    def __init__(self):
        self.pid = os.getpid()
        root = os.environ.get('PE_NATIVE_TMP') or None
        self.dir = tempfile.mkdtemp(prefix='pe_native_', dir=root)
        env, pre = None, None
        self.attn = None
        if os.environ.get('PE_NATIVE_ATTENTION'):
            # demo.py --shell (row 3, OURS): the console's Control-C is
            # the parent's to handle, so the server ignores SIGINT, and
            # the parent makes this file to give PIMOS the attention key
            # while a goal runs (src/threads.rs attention_check)
            self.attn = os.path.join(self.dir, 'ATTENTION')
            env = dict(os.environ, PIMNATIVE_ATTN=self.attn)

            def pre():
                signal.signal(signal.SIGINT, signal.SIG_IGN)
            os.mkdir(os.path.join(self.dir, 'bg'))
        self.pump = None                # the background GO's thread
        self.pumped = None              # what its last GO gave (go.json)
        self.pump_error = None
        self.proc = subprocess.Popen([BINARY, 'serve'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     text=True, bufsize=1, env=env, preexec_fn=pre)
        self.bases = set()
        self.ids = 0

    def ask(self, line, fep=None, tape=None):
        if self.attn is None:
            return self._ask(line, fep, tape)
        self.pump_stop()
        go = line.startswith('GO ')
        if go and self.pumped is not None and self.pumped['exc'] is not None:
            # the job's run stopped on an error: that is this GO's answer
            old, self.pumped = self.pumped, None
            with open(os.path.join(line.split(' ')[2], 'go.json'), 'w') as h:
                json.dump(old, h)
            return 'RAN'
        if go:
            line += ' console'
        a = self._ask(line, fep, tape)
        if go:
            self.go_done(line.split(' '), fep, tape)
        return a

    # ---- a job in the background (row 3 of docs/native_full_support.md,
    # OURS): under demo.py --shell a GO ends when PIMOS waits for the next
    # line, though a job (`&`, `back`) still runs (src/threads.rs Leave).
    # While the person types nothing, `pump` goes on with the run in a
    # second GO on a thread of its own, the FEP served from there (so what
    # the job prints shows as it comes); the next request stops it first
    LEFT_OFF = 'goals still run in the background'

    def go_done(self, f, fep, tape):
        """a GO's go.json: the pump's console lines put before its own;
        the pump started when the run left off with goals to run"""
        path = os.path.join(f[2], 'go.json')
        with open(path) as h:
            r = json.load(h)
        old, self.pumped = self.pumped, None
        if old is not None:
            r['console'] = [a + b for a, b in zip(old['console'], r['console'])]
            with open(path, 'w') as h:
                json.dump(r, h)
        if r['exc'] is None and self.LEFT_OFF in (r['stop'] or ''):
            f = ['GO', f[1], os.path.join(self.dir, 'bg'), f[3], f[4], 'bg']
            self.pump = threading.Thread(target=self.pump_run, args=(' '.join(f), fep, tape), daemon=True)
            self.pump.start()

    def pump_run(self, line, fep, tape):
        try:
            self._ask(line, fep, tape)
            path = os.path.join(self.dir, 'bg', 'go.json')
            with open(path) as h:
                self.pumped = json.load(h)
            os.unlink(path)
        except BaseException as e:      # raised again by pump_stop
            self.pump_error = e

    def pump_stop(self):
        if self.pump is None:
            return
        stop = self.attn + '.stop'
        open(stop, 'w').close()
        self.pump.join()
        self.pump = None
        os.unlink(stop)
        if self.pump_error is not None:
            e, self.pump_error = self.pump_error, None
            raise e

    def _ask(self, line, fep=None, tape=None):
        p = self.proc
        p.stdin.write(line + '\n')
        p.stdin.flush()
        while True:
            a = p.stdout.readline()
            if not a:
                raise RuntimeError('pe_native: the server ended (status %s) on %r' % (p.wait(), line))
            a = a.rstrip('\n')
            if a in ('OK', 'RAN'):
                return a
            r = fep_answer(a, fep, tape)
            if self.attn and a.startswith('CMD '):
                r += console_state(fep)
            p.stdin.write(r + '\n')
            p.stdin.flush()

    def close(self):
        if self.pump is not None:
            open(self.attn + '.stop', 'w').close()
            self.pump.join(timeout=3)
            if self.pump.is_alive():
                self.proc.kill()
            self.pump = None            # close comes twice (demo.py, atexit)
        try:
            self.proc.stdin.close()
            if self.attn:
                # an interactive server may be busy in a goal, never
                # reading its stdin: wait a little, then kill it
                try:
                    self.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
            else:
                self.proc.wait()
        except Exception:
            pass
        shutil.rmtree(self.dir, ignore_errors=True)


def console_state(dev):
    """put after the answer to a FEP command under demo.py --shell
    (src/device.rs CONSOLE): ' WAITS', PIMOS has a getl held (a console
    wants its next line) and none is typed; ' TYPED', the next scripted
    event is a line for it; '' otherwise.  The console is the window
    typed into when demo.py names it (dev.typed_into, windows.py's
    choice): a getl held in another window, such as a program's or the
    inspector's while the Listener's goal still runs, does not end the
    GO, which runs on to quiet as before row 3 (b), so that window
    becomes the one typed into only when nothing else is going on
    (shell_check.py case windows)"""
    into = getattr(dev, 'typed_into', None)
    w = into() if into is not None else None
    if w is not None and w in dev.windows:
        if dev.held.get(w) != 'getl':
            return ''
    elif 'getl' not in dev.held.values():
        return ''
    if not dev.script:
        return ' WAITS'
    return ' TYPED' if dev.script[0][0] == 'getl' else ''


def fep_answer(line, dev, tape):
    """fep_bridge.serve's answer to one request, the device tape kept as
    pimm.py keeps it (scsi_tape)"""
    f = line.split(' ')
    try:
        if f[0] == 'MAXBUF':
            if tape is not None:
                tape.append(('init', dev.MAX_BUFFER))
            return str(dev.MAX_BUFFER)
        if f[0] == 'IDLE':
            return '1' if dev.idle() else '0'
        if f[0] == 'CMD':
            unit, lun, length, d, ticks = int(f[1]), int(f[2]), int(f[4]), int(f[5]), int(f[6])
            cdb = bytes.fromhex(f[3])
            data = b'' if f[7] == '-' else bytes.fromhex(f[7])
            dev.ticks = ticks
            got = dev.command(unit, lun, cdb, length, d, data)
            if tape is not None:
                tape.append(got)
            if got is None:
                return 'NONE'
            return 'OK %d %s' % (got[0], got[1].hex() if got[1] else '-')
        raise RuntimeError('pe_native: request %r' % line[:80])
    except fepm.FepError as e:
        return 'FEPERROR %s' % str(e).replace('\n', ' ')
    except RuntimeError:
        raise
    except Exception as e:
        return 'EXC %s: %s' % (e.__class__.__name__, str(e).replace('\n', ' '))


_server = [None]


def server():
    s = _server[0]
    if s is None or s.pid != os.getpid():
        s = _server[0] = Server()
    return s


@atexit.register
def _close():
    s = _server[0]
    if s is not None and s.pid == os.getpid():
        s.close()


# ---- tracking a PE's memory between runs -------------------------------------
class TrackMem(pimm._Mem):
    """pimm._Mem, the addresses written noted (the next put's points)"""

    def __setitem__(self, a, w):
        pimm._Mem.__setitem__(self, a, w)
        self._dirty.add(a)

    def block(self, a, ws):
        pimm._Mem.block(self, a, ws)
        self._dirty.update(range(a, a + len(ws)))


def _untracked(d, machine):
    x = pimm._Mem()
    dict.update(x, d)
    x.machine = machine
    return x


# a pickled TrackMem comes back a plain pimm._Mem (longrun_ipl's
# pickler copies this table): the next put then sends that PE whole
import copyreg  # noqa: E402
copyreg.pickle(TrackMem, lambda o: (_untracked, (dict.copy(o), o.machine)))


def track(pe):
    if pe.mem.__class__ is not TrackMem:
        pe.mem.__class__ = TrackMem
    pe.mem._dirty = set()


_collect0 = pimm_gc.collect


def collect(m):
    """pimm_gc.collect, the moved heap noted for the next put"""
    nat = m.__dict__.get('_nat')
    lo = getattr(m, 'heap_lo', None) or m.load + pimm.HEAP
    hp = m.hp
    try:
        return _collect0(m)
    finally:
        if nat is not None:
            nat['ops'].append(('clear', lo, hp))
            nat['ops'].append(('cells', m.heap_lo, m.hp))


_init0 = pimm_pe.System.__init__
_bases = {}            # key -> (hp, directory of base.json and base.bin)
_bdir = [None, None]     # (directory, the pid that made it)


def base_dir():
    if _bdir[0] is None or _bdir[1] != os.getpid():
        # a forked child makes its own (its parent's stays the parent's)
        _bdir[0] = tempfile.mkdtemp(prefix='pe_native_bases_', dir=os.environ.get('PE_NATIVE_TMP') or None)
        _bdir[1] = os.getpid()
        atexit.register(_close_bases)
    return _bdir[0]


def _close_bases():
    if _bdir[0] is not None and _bdir[1] == os.getpid():
        shutil.rmtree(_bdir[0], ignore_errors=True)
        _bdir[0] = None
        for k in [k for k, v in _bases.items() if v[2] == os.getpid()]:
            del _bases[k]


# The temp-directory leak (S5): s0_nq.py, m6_mgtpn.py and pe_threads.py
# end a forked run with os._exit, which runs no atexit, so each fork's
# server directory and base (about 600 MB) stayed in $TMPDIR (an earlier
# s0 run left 27 GB).  install() wraps os._exit so that a process
# removes what it made itself (by pid) before it exits.
_exit0 = os._exit


def _exit(code):
    try:
        _close()
        _close_bases()
    finally:
        _exit0(code)


def export_base(key, m):
    """m's memory (load to hp) and its code area's tables, as a base"""
    import export_image as EI
    d = os.path.join(base_dir(), key)
    os.makedirs(d, exist_ok=True)
    load, hp = m.load, m.hp
    buf = array.array('Q', bytes(8 * (hp - load)))
    for a, w in m.mem.items():
        if load <= a < hp:
            buf[a - load] = cell(w)
    with open(os.path.join(d, 'base.bin'), 'wb') as f:
        buf.tofile(f)
    st = dict(load=load, size=m.size, hp=hp, image_cells=len(m.im.cells), code_cells=len(m.cells),
              stubs={k: dict(addr=v['addr'], dirs=v['dirs'], words=v['words'], fn=v.get('fn'))
                     for k, v in m.stubs.items()},
              names=EI.name_tables(m))
    with open(os.path.join(d, 'base.json'), 'w') as f:
        json.dump(st, f)
    _bases[key] = (hp, d, os.getpid())


def init(self, machine, n):
    blob = machine if isinstance(machine, bytes) else pimm_pe.dumps(machine)
    _init0(self, blob, n)
    key = hashlib.sha1(blob).hexdigest()[:16]
    if key not in _bases:
        export_base(key, self.pes[0])
    self._nat = {'base': key, 'pid': None, 'id': None}
    for pe in self.pes:
        track(pe)
        pe._nat = {'ops': [], 'base': True}


# ---- put -------------------------------------------------------------------
def encode(mem, addrs):
    """the cells at addrs as put.bin and get.bin carry them: a tag byte
    each (0xff: no cell), then a u32 value each"""
    tags = bytearray()
    vals = array.array('I')
    get = dict.get
    for a in addrs:
        w = get(mem, a)
        if w is None:
            tags.append(ABSENT)
            vals.append(0)
        else:
            t_, v = w
            if not (0 <= t_ < ABSENT and 0 <= v <= M32):
                raise RuntimeError('pe_native: a word outside (u8 < 0xff, u32) at %d: %r' % (a, w))
            tags.append(t_)
            vals.append(v)
    return bytes(tags) + vals.tobytes()


def decode(mem, addrs, blob, at):
    """encode's inverse into mem; the offset after"""
    n = len(addrs)
    tags = blob[at:at + n]
    vals = array.array('I')
    vals.frombytes(blob[at + n:at + 5 * n])
    put_, pop = dict.__setitem__, dict.pop
    for a, t_, v in zip(addrs, tags, vals):
        if t_ == ABSENT:
            pop(mem, a, None)
        else:
            put_(mem, a, (t_, v))
    return at + 5 * n


def mem_ops(pe, full, base_hp, out, data):
    """the memory operations of a put for pe (offsets from the load
    address), their data appended to `data`"""
    load = pe.load
    nat = pe.__dict__.get('_nat') or {'ops': []}
    if full:
        ops = [('clear', load, max(base_hp, nat.get('hp', 0), pe.hp)), ('cells', load, pe.hp)]
        dirty = ()
    else:
        ops = nat['ops']
        dirty = getattr(pe.mem, '_dirty', ())
    mem = pe.mem
    for op, lo, hi in ops:
        if op == 'clear':
            out.append(['clear', lo - load, hi - load])
        else:
            out.append(['cells', lo - load, hi - load])
            data.append(encode(mem, range(lo, hi)))
            STATS['put_cells'] += hi - lo
    if dirty:
        addrs = sorted(dirty)
        out.append(['points', len(addrs)])
        data.append(array.array('I', [a - load for a in addrs]).tobytes() + encode(mem, addrs))
        STATS['put_cells'] += len(addrs)


def pv(x):
    """a Python value as the native log's JSON (src/pyd.rs PV)"""
    if isinstance(x, tuple):
        return {'t': [pv(y) for y in x]}
    if isinstance(x, list):
        return [pv(y) for y in x]
    if isinstance(x, dict):
        return {'d': [[pv(k), pv(v)] for k, v in x.items()]}
    return x


def unpv(j):
    if isinstance(j, list):
        return [unpv(y) for y in j]
    if isinstance(j, dict):
        if 't' in j:
            return tuple(unpv(y) for y in j['t'])
        return {unpv(k): unpv(v) for k, v in j['d']}
    return j


def dl_put(pe):
    d = pe.__dict__
    cur = d.get('_dl_void')
    nat = pe._nat
    snap = nat.get('dl_void')
    nat['dl_void'] = None if cur is None else set(cur)
    if cur is None:
        return None
    if snap is None:
        return {'full': sorted(cur)}
    add, rm = cur - snap, snap - cur
    if not add and not rm:
        return {'same': 1}
    return {'add': sorted(add), 'rm': sorted(rm)}


def pe_put(pe, full, base_hp, data):
    d = pe.__dict__
    ops = []
    mem_ops(pe, full, base_hp, ops, data)
    alone = d.get('_dl_alone')
    j = dict(
        mem=ops, fep=getattr(pe, 'fep', None) is not None,
        reg=[list(w) for w in pe.reg], argv=[list(w) for w in pe.argv],
        wk=[list(w) for w in d['wk']] if 'wk' in d else None,
        hp=pe.hp, heap_lo=getattr(pe, 'heap_lo', None), rq=pe.rq, mq=pe.mq, mwh=pe.mwh, mwt=pe.mwt,
        shoen=pe.shoen, chain=pe.chain, next_atom=pe.next_atom, sp=pe.sp, sp_single=pe.sp_single,
        nsusp=pe.nsusp, steps=pe.steps, reductions=pe.reductions, builtin_waits=pe.builtin_waits,
        goal_waits=pe.goal_waits, scsi_commands=pe.scsi_commands, scsi_deferred=pe.scsi_deferred,
        alarm_time=pe.alarm_time, alarm_var=ow(pe.alarm_var), tick_skip=pe.tick_skip,
        heap_limit=pe.heap_limit, heap_insurance=getattr(pe, 'heap_insurance', None), gc_request=pe.gc_request, gc_count=getattr(pe, 'gc_count', 0),
        heap_alert_var=ow(pe.heap_alert_var), heap_alert_size=pe.heap_alert_size,
        profile_record=None if getattr(pe, 'profile_record', None) is None else [list(w) for w in pe.profile_record],
        deadlocks=bool(pe.deadlocks), dl_off=list(pe.dl_off), ahead=bool(pe.ahead),
        alt=getattr(pe, 'alt', None), waiting=list(getattr(pe, 'waiting', [])), pc=d.get('pc'),
        supplied=[[a, b, list(v)] for a, b, v in pe.supplied],
        scsi_waiting=[dict(unit=c['unit'], lun=c['lun'], cdb=list(c['cdb']), length=c['length'], dir=c['dir'],
                           buf=list(c['buf']), word=list(c['word']), cdbw=list(c['cdbw']),
                           outs=[list(o) for o in c['outs']]) for c in pe.scsi_waiting],
        dl_void=dl_put(pe), dl_alone=None if alone is None else [[g, v] for g, v in alone.items()],
        exports=[[e, list(w)] for e, w in pe.exports.items()], next_export=pe.next_export,
        wec=[[e, v] for e, v in pe.wec.items()], black=[[list(k), e] for k, e in pe.black.items()],
        imports=[[e, dict(id=x['id'], cell=x['cell'], read=x['read'], tag=x['tag'], black=bool(x['black']),
                          wec=x['wec'], multi=bool(x['multi']))] for e, x in pe.imports.items()],
        bimports=[[i, bimport_entry(pe, i)] for i in pe.bimports], next_import=pe.next_import,
        roots=[[pv(k), list(w)] for k, w in pe.roots.items()],
        reading=[[e, x] for e, x in pe.reading.items()], collections=pe.collections,
        mods=list(pe.mods), mod_gid=[[a, g] for a, g in pe.mod_gid.items()],
        heap_log=[list(x) for x in pe.heap_log], paths=[[k, v] for k, v in pe.paths.items()],
        homes=[[sh, dict(e=h['e'], fps=[[k, v] for k, v in h['fps'].items()], adv=h['adv'], stat=list(h['stat']),
                         req=list(h['req']))] for sh, h in pe.homes.items()],
        fps=[[s, f] for s, f in pe.fps.items()],
        fpi=[[fp, dict(sid=i['sid'], wtc=i['wtc'], given=i['given'], reported=i['reported'],
                       wait_wtc=bool(i['wait_wtc']), req=bool(i['req']),
                       queued=[[k, c, [list(a) for a in args]] for k, c, args in i['queued']])]
             for fp, i in pe.fpi.items()])
    return j


def bimport_entry(pe, ident):
    ent = pe.bimports[ident]
    for e, x in pe.imports.items():
        if x is ent:
            return e
    raise RuntimeError('pe_native: a black import not in the import table')


def put(s):
    srv = server()
    nat = s.__dict__.setdefault('_nat', {'base': None, 'pid': None, 'id': None})
    new = None
    fresh = nat['pid'] != srv.pid
    if fresh:
        srv.ids += 1
        nat['id'] = 's%d' % srv.ids
        nat['pid'] = srv.pid
        key = nat['base']
        if key is None or key not in _bases:
            # a System that came from a pickle: PE 0's memory now is the base
            key = nat['base'] = 'p%d_%d' % (os.getpid(), id(s))
            export_base(key, s.pes[0])
            for pe in s.pes:
                pe._nat = {'ops': [], 'base': pe is s.pes[0]}
                track(pe)
        if key not in srv.bases:
            srv.ask('BASE %s %s' % (key, _bases[key][1]))
            srv.bases.add(key)
        new = dict(base=key, n=s.n, mods=list(s.mods))
        sid = nat['id']
        weakref.finalize(s, _free, srv, sid)
    base_hp = _bases[nat['base']][0]
    data = []
    pes = []
    for pe in s.pes:
        pn = pe.__dict__.get('_nat')
        if pn is None:
            pn = pe._nat = {'ops': [], 'base': False}
        full = fresh and not pn.get('base') or pe.mem.__class__ is not TrackMem
        if fresh:
            pn.pop('dl_void', None)
        pes.append(pe_put(pe, full, base_hp, data))
        pn['ops'] = []
        pn['base'] = False
        pn['hp'] = pe.hp
        track(pe)
    seed = os.environ.get('PE_NATIVE_SEED')
    inj = 0
    for k in os.environ.get('PE_NATIVE_INJECT', '').split(','):
        if k:
            inj |= INJECT[k]
    j = dict(new=new, pes=pes, sys=dict(
        queues=[[a, b, [[list(w) for w in pk] for pk in q]] for (a, b), q in s.queues.items() if q],
        sent=[[k, v] for k, v in s.sent.items()], mod_home=list(s.mod_home), inject=inj,
        seed=int(seed) if seed else None,
        threads=os.environ.get('PE_NATIVE_THREADS', '') not in ('', '0'),
        jitter=int(os.environ['PE_NATIVE_JITTER']) if os.environ.get('PE_NATIVE_JITTER') else None))
    d = srv.dir
    with open(os.path.join(d, 'put.json'), 'w') as f:
        json.dump(j, f)
    with open(os.path.join(d, 'put.bin'), 'wb') as f:
        for buf in data:
            f.write(buf)
    srv.ask('PUT %s %s' % (nat['id'], d))
    STATS['puts'] += 1
    return srv, nat['id']


def _free(srv, sid):
    if srv.pid == os.getpid() and srv.proc.poll() is None:
        try:
            srv.ask('FREE %s' % sid)
        except Exception:
            pass


# ---- get -------------------------------------------------------------------
def get(s, srv):
    d = srv.dir
    with open(os.path.join(d, 'get.json')) as f:
        j = json.load(f)
    with open(os.path.join(d, 'get.bin'), 'rb') as f:
        blob = f.read()
    at = 0
    for pe, pj in zip(s.pes, j['pes']):
        mem, load = pe.mem, pe.load
        for op in pj['mem']:
            if op[0] == 'clear':
                pop = dict.pop
                for a in range(load + op[1], load + op[2]):
                    pop(mem, a, None)
            elif op[0] == 'cells':
                at = decode(mem, range(load + op[1], load + op[2]), blob, at)
                STATS['get_cells'] += op[2] - op[1]
            else:
                n = op[1]
                offs = array.array('I')
                offs.frombytes(blob[at:at + 4 * n])
                at = decode(mem, [load + o for o in offs], blob, at + 4 * n)
                STATS['get_cells'] += n
        pe_get(pe, pj)
        track(pe)
        pe._nat['hp'] = pe.hp
    sj = j['sys']
    for q in s.queues.values():
        q.clear()
    for a, b, pks in sj['queues']:
        s.queues[(a, b)] = deque([[tuple(w) for w in pk] for pk in pks])
    s.sent.clear()
    for k, v in sj['sent']:
        s.sent[k] = v
    s.mod_home[:] = sj['mod_home']
    s.log.extend(unpv(x) for x in sj['log_new'])
    s.anomalies.extend(unpv(x) for x in sj['anomalies_new'])
    s.placed.extend(tuple(x) for x in sj['placed_new'])
    if sj['prog_new']:
        for f in PROG_HOOKS:
            f(sj['prog_new'])
    return j['result'], sj


_missing = object()
PROG_HOOKS = []     # called with the nodes of the run's program placements (SysCtx.prog)


def setattr_if(o, k, v):
    """o.k = v, unless o has no k of its own and its class's is v"""
    if k in o.__dict__ or getattr(type(o), k, _missing) != v:
        setattr(o, k, v)


def pe_get(pe, pj):
    d = pe.__dict__
    list.__setitem__(pe.reg, slice(None), [tuple(w) for w in pj['reg']])
    list.__setitem__(pe.argv, slice(None), [tuple(w) for w in pj['argv']])
    if pj['wk'] is not None:
        wk = pe.work()
        list.__setitem__(wk, slice(None), [tuple(w) for w in pj['wk']])
    for k in ('hp', 'rq', 'mq', 'mwh', 'mwt', 'shoen', 'chain', 'next_atom', 'nsusp', 'steps', 'reductions',
              'builtin_waits', 'goal_waits', 'scsi_commands', 'scsi_deferred', 'tick_skip', 'gc_request',
              'alarm_time', 'heap_alert_size'):
        setattr_if(pe, k, pj[k])
    if pj['heap_lo'] is not None or getattr(pe, 'heap_lo', None) is not None:
        pe.heap_lo = pj['heap_lo']
    if pj['gc_count'] or 'gc_count' in d:
        pe.gc_count = pj['gc_count']
    pe._sp = pj['sp']
    pe.sp_single = pj['sp_single']
    setattr_if(pe, 'alarm_var', tw(pj['alarm_var']))
    setattr_if(pe, 'heap_alert_var', tw(pj['heap_alert_var']))
    pr = pj['profile_record']
    if pr is not None or getattr(pe, 'profile_record', None) is not None:
        pe.profile_record = None if pr is None else tuple(tuple(w) for w in pr)
    if pj['alt'] is not None or 'alt' in d:
        pe.alt = pj['alt']
    pe.waiting = list(pj['waiting'])
    if pj['pc'] is not None or 'pc' in d:
        pe.pc = pj['pc']
    pe.supplied.extend((a, b, tuple(v)) for a, b, v in pj['supplied_new'])
    old = {id(c): c for c in pe.scsi_waiting}
    sw = []
    for c in pj['scsi_waiting']:
        sw.append(dict(unit=c['unit'], lun=c['lun'], cdb=list(c['cdb']), length=c['length'], dir=c['dir'],
                       buf=list(c['buf']), word=tuple(c['word']), cdbw=tuple(c['cdbw']),
                       outs=[tuple(o) for o in c['outs']]))
    del old
    pe.scsi_waiting = sw
    dv = pj['dl_void']
    if dv is None:
        d.pop('_dl_void', None)
    elif 'full' in dv:
        d['_dl_void'] = set(dv['full'])
    elif 'same' not in dv:
        v = d.setdefault('_dl_void', set())
        v.update(dv['add'])
        v.difference_update(dv['rm'])
    if '_dl_void' in d:
        pe._nat['dl_void'] = set(d['_dl_void'])
    else:
        pe._nat['dl_void'] = None
    da = pj['dl_alone']
    if da is None:
        d.pop('_dl_alone', None)
    else:
        a = d.get('_dl_alone')
        if a is None:
            a = d['_dl_alone'] = {}
        a.clear()
        a.update((g, v) for g, v in da)
    # the PE's tables
    pe.exports = {e: tuple(w) for e, w in pj['exports']}
    pe.next_export = pj['next_export']
    pe.wec = {e: v for e, v in pj['wec']}
    pe.black = {tuple(k): e for k, e in pj['black']}
    pe.imports = {e: dict(id=x['id'], cell=x['cell'], read=x['read'], tag=x['tag'], black=x['black'],
                          wec=x['wec'], multi=x['multi']) for e, x in pj['imports']}
    pe.bimports = {i: pe.imports[e] for i, e in pj['bimports']}
    pe.next_import = pj['next_import']
    pe.roots = {unpv(k): tuple(w) for k, w in pj['roots']}
    pe.reading = {e: x for e, x in pj['reading']}
    pe.collections = pj['collections']
    pe.mods = list(pj['mods'])
    pe.mod_gid = {a: g for a, g in pj['mod_gid']}
    pe.heap_log.extend(tuple(x) for x in pj['heap_log_new'])
    pe.paths = {k: v for k, v in pj['paths']}
    pe.homes = {sh: dict(e=h['e'], fps={k: v for k, v in h['fps']}, adv=h['adv'], stat=list(h['stat']),
                         req=list(h['req'])) for sh, h in pj['homes']}
    pe.fps = {s: f for s, f in pj['fps']}
    pe.fpi = {fp: dict(sid=i['sid'], wtc=i['wtc'], given=i['given'], reported=i['reported'],
                       wait_wtc=i['wait_wtc'], queued=[(k, c, [tuple(a) for a in args]) for k, c, args in i['queued']],
                       req=i['req']) for fp, i in pj['fpi']}
    if pj['tally']:
        m4 = sys.modules.get('m4_shoen') or sys.modules.get('__main__')
        tally = getattr(m4, 'TALLY', None)
        if tally is not None and pimm_pe.PE.end_reduction is not pimm.Machine.end_reduction:
            tally[pe.pe] = tally.get(pe.pe, 0) + pj['tally']
    tr = pe.tr
    if tr is not None:
        if hasattr(tr, 'native'):
            tr.native(pj)
        elif isinstance(tr, list) and hasattr(tr, 'instructions'):     # longrun_ipl.GoTrace, s0_nq's Terse
            tr.instructions += pj['instructions']
            for line in pj['csp_new']:
                list.append(tr, line)


# ---- the exceptions ------------------------------------------------------------
def exception(exc):
    cls, msg = exc
    if cls == 'Unimplemented':
        return pimm.Unimplemented(msg)
    if cls == 'Fail':
        return pimm.Fail(msg)
    if cls == 'RuntimeError':
        return RuntimeError(msg)
    if cls == 'Suspend':
        return pimm.Suspend(msg)
    if cls == 'FepError':
        return fepm.FepError(msg)
    name, _, rest = msg.partition(': ')
    k = getattr(builtins, name, None)
    if isinstance(k, type) and issubclass(k, Exception):
        if k is KeyError:
            try:
                return KeyError(ast.literal_eval(rest))
            except Exception:
                return KeyError(rest)
        return k(rest)
    return RuntimeError(msg)


# ---- System.run and the drive loop ------------------------------------------------
def native_run(self, quota=1, limit=10 ** 8, rounds=None):
    for f in BEFORE_RUN:
        f()
    srv, sid = put(self)
    fep = self.pes[0].fep if getattr(self.pes[0], 'fep', None) is not None else None
    srv.ask('RUN %s %s %d %d %s' % (sid, srv.dir, quota, limit, '-' if rounds is None else rounds),
            fep=fep, tape=self.pes[0].scsi_tape)
    res, sj = get(self, srv)
    STATS['runs'] += 1
    STATS['native_s'] += res['secs']
    self._nat['multi'] = self._nat.get('multi', 0) + sj['multi']
    self._nat['lifo_fired'] = sj['lifo_fired']
    if 'exc' in res:
        raise exception(res['exc'])
    return res['switches']


def drive(s, dev, quota, limit=10 ** 12):
    """m6_mgtpn.drive (m5_boot.boot's loop), natively; the stop as the
    Python loop words it"""
    for f in BEFORE_RUN:
        f()
    srv, sid = put(s)
    srv.ask('DRIVE %s %s %d %d' % (sid, srv.dir, quota, limit), fep=dev, tape=s.pes[0].scsi_tape)
    res, sj = get(s, srv)
    STATS['runs'] += 1
    STATS['native_s'] += res['secs']
    s._nat['multi'] = s._nat.get('multi', 0) + sj['multi']
    s._nat['lifo_fired'] = sj['lifo_fired']
    s._nat['quiescences'] = sj.get('quiescences', 0)
    s._nat['wec_checks'] = sj.get('wec_checks', 0)
    s._nat['drive_secs'] = res['secs']
    if 'exc' not in res:
        return res['stop']
    e = exception(res['exc'])
    if isinstance(e, pimm.Unimplemented):
        return 'refused: %s' % e
    if isinstance(e, pimm.Fail):
        return 'Fail %s' % e
    if isinstance(e, fepm.FepError):
        return 'FepError: %s' % e
    return 'raised %s: %s' % (type(e).__name__, e)


def trace(s, path, prefix=''):
    """every PE's whole trace appended to path from the next run on,
    each line after PREFIX + 'k ' (None: off).  A Python sink writing
    the same file is flushed before each run (BEFORE_RUN)"""
    srv, sid = put(s)
    srv.ask('TRACE %s %s %s' % (sid, path or '-', prefix) if prefix else 'TRACE %s %s' % (sid, path or '-'))


BEFORE_RUN = []     # called before each native run (pe_tracediff: its file flushed)


_installed = [False]


def install():
    if _installed[0]:
        return
    _installed[0] = True
    os._exit = _exit
    pimm_pe.System.__init__ = init
    pimm_pe.System.run = native_run
    pimm_gc.collect = collect


# ---- the PIMOS rungs: m5_boot.boot's and m6_mgtpn.drive's loop native ------------
def patch_m5(m5):
    """m5_boot.boot with its loop run natively (drive)"""
    import longrun_ipl as lr

    def boot(blob, loaded, n, quota, lines):
        s = pimm_pe.System(blob, n)
        for pe in s.pes:
            pe.ahead = True
            pe.tr = lr.GoTrace()
        b = s.pes[m5.BOOT]
        im = b.im
        boot_info = b.new_var()
        b.argv[1], b.argv[2] = pimm.marked(loaded), pimm.marked(boot_info)
        b.record(pimm.READY, pimm.predicate(im, 'top', 'go_pimos1/2'), b.argv[1:3])
        b.spawn(pimm.predicate(im, 'ipl', 'make_boot_info/1'), [boot_info])
        dev = b.fep = fepm.Fep(lr.kernel_file, getb_unit=2, lines=list(lines), list_dir=lr.home_listing)
        return s, dev, drive(s, dev, quota)
    m5.boot = boot


M6_KINDS = {'local': 'local', 'lifo': 'lifo', 'nowake': 'nowake', 'oldwait': 'oldwait'}


def patch_m6(m6):
    """m6_mgtpn.drive native; query's two measurements (deliveries with
    2+ waiting, LIFO firings) from the native System; M6_INJECT as the
    native injection of the same name"""
    m6.drive = drive
    query0 = m6.query

    def query(s, dev, goal, c, t, quota):
        kind = os.environ.pop('M6_INJECT', '')
        if kind:
            if kind not in M6_KINDS:
                raise SystemExit('M6_INJECT: local, lifo, nowake or oldwait')
            os.environ['PE_NATIVE_INJECT'] = M6_KINDS[kind]
        nat = s.__dict__.setdefault('_nat', {'base': None, 'pid': None, 'id': None})
        multi0 = nat.get('multi', 0)
        r = query0(s, dev, goal, c, t, quota)
        r['multi'] = s._nat.get('multi', 0) - multi0
        r['lifo_fired'] = s._nat.get('lifo_fired', 0)
        return r
    m6.query = query


def patch_s0(s0):
    """s0_nq.py's runs on the native System: its drive loop (m6's) native,
    and the program placements its hook on enqueue_goal_to_processor
    counts (a list in one_run's closure) given from SysCtx.prog"""
    import m6_mgtpn as m6
    patch_m6(m6)

    def prog_list():
        f = pimm_pe.PE.i_enqueue_goal_to_processor
        code = getattr(f, '__code__', None)
        if code is None or 'prog' not in code.co_freevars:
            raise RuntimeError('pe_native: s0_nq.one_run\'s placement hook not installed')
        return f.__closure__[code.co_freevars.index('prog')].cell_contents
    PROG_HOOKS.append(lambda ks: prog_list().extend(ks))
