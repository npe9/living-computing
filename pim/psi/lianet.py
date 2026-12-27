#!/usr/bin/env python3
"""SIMPOS instances on a LIA net (docs/lia_net.md, 2026-12-27).  OURS: the
driver.  Each PSI is a kl0 machine with the stand-ins of psi/standin/ (the
NCP in ESP: network_*.esp, lia_command.esp, lib_handler.esp) and its LIB
board joined to the simulated medium of psi/lia.py over TCP on 127.0.0.1.

    python3 -I psi/lianet.py talk [--png DIR] [--log]
        the Talk demo: two PSIs, i3psi7 (reiko) and i3psi009 (hiroyuki)
    python3 -I psi/lianet.py host NODE --port P [--png FILE]
        one PSI of that demo in a process of its own, on a medium started
        with `python3 -I psi/lia.py --hosts 2 --port P`
"""
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import espc  # noqa: E402
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import lia  # noqa: E402
import simpos_fs as FS  # noqa: E402
import simpos_tools  # noqa: E402

NET = '>sys>net>process'        # HELD: pimosman Eman/e-network.tex

# The boot program (OURS), as fep_bridge.BOOT: the user logged in, the NCP
# and the spawn server started; %(fe)s the FEP's front end, %(program)s one
# more program in a process of its own
BOOT = '''class lianet_boot has
nature as_boot_program;
instance
attribute fe_in := 0, fe_out := 0, fe := 0;
:goal(Prog) :-
    :create(#boot_process, B), :activate(B, Prog),
    :create(#pimfep##simpos_user, "%(user)s", "%(user)s", SU),
    :self(#process, P), :setup_process(SU, P),
    :initiate(#network_subsystem),
    :start(#network_spawn_server),
    %(fe)s
    :start(#coordinator),
    %(program)s
    :create(#stream, Idle), :get(Idle, _);
end.'''
FRONT_END = ''':create(#pimfep##pimos_scsi_front_end, pimscsi, "%s", Prog!fe_in, Prog!fe_out, FE),
    Prog!fe := FE, :create(#process, P2), :activate(P2, FE),'''
PROGRAM = ''':create(#%s, X), :create(#process, P4), :activate(P4, X),'''

_STANDINS = []


def standins():
    """compiled once a process: a template is not changed by a machine"""
    if not _STANDINS:
        _STANDINS.extend(espc.standins())
    return _STANDINS


def table(nodes, extra=()):
    """nclia.dat for NODES {name: (net, lia, terminal)}: the two spawn
    processes of each, as the manual's example prints them (HELD form)"""
    out = ['@process']
    for n, p in sorted(nodes.items()):
        out += ['   %s::spawn0,%02X,%02X,%02X,00;' % ((n,) + tuple(p)),
                '   %s::spawn ,%02X,%02X,%02X,01;' % ((n,) + tuple(p))]
    return '\n'.join(out + ['   %s,%02X,%02X,%02X,%02X;' % e for e in extra]) + '\n'


def key_events(*lines):
    return FB.key_script(*lines)


class Psi(FB.PsiSide):
    """One PSI.  NODES: the net's table; MINE: the text of mylia.dat, or
    None; TEXTS: ESP sources of its programs; PROGRAM: a class of them
    started at the boot; BATCHES: [(order, events or function of the
    machine)], the user's; ANSWER: PIMOS's side of an FEP (raws -> raws),
    which makes this PSI a front end."""

    def __init__(self, node, nodes, user='pmpsi', mine=None, texts=(), program=None, batches=(), answer=None,
                 extra=(), max_steps=60000000, setup=None):
        boot = BOOT % dict(user=user, fe=FRONT_END % node if answer else '', program=PROGRAM % program
                           if program else '')
        lib = K.load_six()
        for t in standins():
            lib.add(t)
        for text in list(texts) + [boot]:
            ts, failed = espc.compile_text(text, 'simpos')
            if failed:
                raise SystemExit('lianet: a program does not compile: %r' % (failed,))
            for t in ts:
                lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        FS.mount(m, homes=(FS.ME,) if user == FS.USER else (FS.ME, '>sys>user>' + user))
        if user != FS.USER:
            U = K.ClassRef('simpos##user')
            m.reset()
            next(iter(m.solve_send(U, 'register', [K.Str(user), K.Str(user), K.Atom('general'), U])))
        m.set_slot(K.ClassRef('simpos##network_node_name'), 'my_node', K.Str(node))
        simpos_tools.place(m, NET, 'nclia.dat', table(nodes, extra))
        if mine is not None:
            simpos_tools.place(m, NET, 'mylia.dat', mine)
        (prog,) = K.call_class_method(m, 'simpos##lianet_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        self.fe_in, self.fe_out = fi[0], fo[0]
        m.set_slot(prog, 'fe_in', self.fe_in)
        m.set_slot(prog, 'fe_out', self.fe_out)
        if setup:
            setup(m)
        self.m, self.prog, self.node, self.place = m, prog, node, tuple(nodes[node])
        self.batches, self.answer, self.frames, self.stop = list(batches), answer, [], None
        self.exchanges, self.shots = [], {}

    def emptied(self, stream):
        """what a stream holds, taken (fep_bridge.PsiSide.take_output)"""
        m, out = self.m, []
        q = m.get_slot(stream, 'post_queue')
        cell = m.get_slot(q, 'root')
        while isinstance(cell, K.Vec):
            out.append(K.deref(cell.args[0]))
            cell = K.deref(cell.args[1])
        m.set_slot(q, 'root', K.Atom('nil'))
        m.set_slot(q, 'tail', K.Atom('nil'))
        return out

    def board(self):
        """the frames the LIB handler has put out, as bytes"""
        s = self.m.get_slot(K.ClassRef('simpos##lib_handler'), 'board')
        if not isinstance(s, K.Instance):
            return []
        return [b''.join(c.to_bytes(2, 'big') for c in f.codes()) for f in self.emptied(s)]

    def fep_exchange(self):
        """PIMOS's side, when this PSI is an FEP: the packets for it"""
        if self.answer is None:
            return []
        out = self.take_output()
        got = self.answer(out)
        self.exchanges.append((out, got))
        return [(self.fe_in, FB.to_str32(raw)) for raw in got]

    def quiet(self, _m):
        """kl0's idle hook: every process waits.  -> what to put on which
        streams, None to end"""
        self.frames += self.board()
        puts = self.fep_exchange()
        if puts:
            return puts
        nxt = self.m.get_slot(K.ClassRef('simpos##network_timer'), 'next')
        self.line.put(frames=[f.hex() for f in self.frames], next=nxt if isinstance(nxt, int) else 0,
                      user=self.batches[0][0] if self.batches else None)
        self.frames = []
        while True:
            got = self.line.get()
            if 'end' in got:
                self.ended = True
                return None
            if 'frames' in got:
                s = self.m.get_slot(K.ClassRef('simpos##lib_handler'), 'stream')
                return [(s, self.words(bytes.fromhex(h))) for h in got['frames']]
            if 'tick' in got:
                return [(self.m.get_slot(K.ClassRef('simpos##network_timer'), 'stream'), self.tick(got['tick']))]
            events = self.batches.pop(0)[1]
            if callable(events):
                events = events(self)
            s = self.m.get_slot(K.ClassRef('simpos##coordinator'), 'events')
            if events:
                return [(s, e if not isinstance(e, list) else FB.event(e)) for e in events]
            self.line.put(frames=[], next=nxt if isinstance(nxt, int) else 0,
                          user=self.batches[0][0] if self.batches else None)

    @staticmethod
    def words(raw):
        s = K.Str('')
        s.set_codes([int.from_bytes(raw[i:i + 2], 'big') for i in range(0, len(raw), 2)])
        return s

    def tick(self, n):
        """the clock's message to the network timer"""
        # no machine given: its registers are the idle process's
        t = K.new_instance(self.m.lib, 'simpos##network_message')
        self.m.set_slot(t, 'kind', K.Atom('tick'))
        self.m.set_slot(t, 'ticks', n)
        return t

    def run_on(self, port):
        """boot and run on the medium at PORT, to its end"""
        import socket
        self.ended = False
        self.line = lia.Line(socket.create_connection((lia.LOOPBACK, port)))
        self.line.put(hello=self.node, place=list(self.place))
        m = self.m
        m.idle_hook = self.quiet
        m.reset()
        try:
            any(True for _ in m.solve_send(self.prog, 'invoke', [self.prog]))
        except K.Refusal as e:
            self.stop = e
        finally:
            self.line.close()
        if not self.ended:
            raise RuntimeError('%s stopped by itself: %s at %s' % (
                self.node, self.stop and '%s: %s' % (self.stop.cause, self.stop.detail), self.where()))
        return self

    def frame(self):
        import windev
        return windev.device(self.m).frame


# -- PIMOS on the FEP's PSI ---------------------------------------------------

CONF = ('{0,tcpip,0}],', '{0,lia,0}],')     # pimos.conf's second login service (OURS edit)


def lia_conf(path):
    """the held files, pimos.conf asking for a lia service in place of the
    tcpip one (login.kl1 957-993 takes either; the held file asks for
    `local` and `tcpip`)"""
    import longrun_ipl as L
    raw = L.kernel_file(path)
    if L.text_of([path[i] << 8 | path[i + 1] for i in range(0, len(path), 2)]) != 'pimos:pimos.conf':
        return raw
    old, new = (b''.join(c.to_bytes(2, 'big') for c in K.Str(x).codes()) for x in CONF)
    if raw.count(old) != 1:
        raise RuntimeError('lianet: pimos.conf has no one %s' % CONF[0])
    return raw.replace(old, new)


def pimos(slim, n=1):
    """the held PIMOS on ref/native, booted from the slim image with
    pimos.conf's lia service, its devices the PSI's (fep_bridge.BridgeFep).
    -> psi/native_pim.py's interface"""
    import native_pim as N

    class Pim(N.NativePimN):
        def __init__(self):
            native = os.path.join(HERE, '..', 'ref', 'native')
            if native not in sys.path:
                sys.path.insert(0, native)
            os.environ.pop('PE_NATIVE_THREADS', None)
            os.environ['M5_CACHE'] = slim
            import demo
            import m5_boot
            import pe_native
            pe_native.install()
            blob, loaded, _info = m5_boot.slim(slim)
            self.demo = d = demo.Demo(blob, loaded, n, self.QUOTA, 24 * 2 ** 20)
            dev = self.dev = d.dev
            dev.__class__ = FB.BridgeFep
            dev.bridged, dev.to_psi, dev.script, dev.open_file = set(), [], [], lia_conf
            self.log0, self.proc = 0, d.srv.proc
            self.asked_idle = self.asked_poll = False
            self.done = None
            self.answer('GO %s %s %d %d poll=50' % (d.sid, d.srv.dir, self.QUOTA, 10 ** 12))
    return Pim()


def answering(pim, tape=None):
    """PIM's side of Psi's fep_exchange; TAPE, a list, gets each exchange"""
    def answer(out):
        for raw in out:
            pim.dev.from_psi(raw)
        got = pim.run()
        if tape is not None:
            tape.append(dict(from_psi=[r.hex() for r in out], to_psi=[r.hex() for r in got]))
        return got
    return answer


def run(psis, **kw):
    """PSIS on one medium, each in a thread (one runs at a time: the
    medium's turns).  -> the medium's log"""
    medium = lia.Medium(len(psis), **kw).start()
    errors = []

    def one(p):
        try:
            p.run_on(medium.port)
        except BaseException as e:
            errors.append(e)
    old = threading.stack_size(512 * 1024 * 1024)
    try:
        ts = [threading.Thread(target=one, args=(p,), daemon=True) for p in psis]
        for t in ts:
            t.start()
    finally:
        threading.stack_size(old)
    for t in ts:
        t.join()
    if errors:
        raise [e for e in errors if not isinstance(e, lia.LiaError)][0] if any(
            not isinstance(e, lia.LiaError) for e in errors) else (medium.error or errors[0])
    return medium.finish()
