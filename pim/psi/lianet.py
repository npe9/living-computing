#!/usr/bin/env python3
"""SIMPOS instances on a LIA net (docs/lia_net.md, 2026-12-27).  OURS: the
driver.  Each PSI is a kl0 machine with the stand-ins of psi/standin/ (the
NCP in ESP: network_*.esp, lia_command.esp, lib_handler.esp) and its LIB
board joined to the simulated medium of psi/lia.py over TCP on 127.0.0.1.

    python3 -I psi/lianet.py talk [--png DIR] [--log]
        the Talk demo: two PSIs, i3psi7 (reiko) and i3psi009 (hiroyuki)
    python3 -I psi/lianet.py login SLIM [--png DIR] [--record TAPE] [--log]
        a user at icpsi123 logs in by lia to PIMOS, which runs on ref/native
        (SLIM: MULTICORE.md "Quick path") behind the PSI icpsi108
    python3 -I psi/lianet.py replay TAPE [--png DIR] [--log]
        the same without PIMOS: its packets from TAPE, each exchange checked
    python3 -I psi/lianet.py host i3psi7|i3psi009 --port P [--png DIR]
        one PSI of the Talk demo in a process of its own, on a medium
        started with `python3 -I psi/lia.py --hosts 2 --port P`
"""
import json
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


def pimos(slim, n=1, open_file=lia_conf):
    """the held PIMOS on ref/native, booted from the slim image with the files
    OPEN_FILE gives (pimos.conf's lia service), its devices the PSI's (fep_bridge.BridgeFep).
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
            dev.bridged, dev.to_psi, dev.script, dev.open_file = set(), [], [], open_file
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


# -- the demos ----------------------------------------------------------------

TAPE = os.path.join(HERE, 'lianet_tapes', 'login.json')
TALK_NODES = {'i3psi7': (0x33, 0x07, 0x01), 'i3psi009': (0x33, 0x09, 0x01)}     # names IPSJ 36239 p7; numbers OURS
LOGIN_NODES = {'icpsi108': (0x89, 0x7C, 0x01), 'icpsi123': (0x89, 0x7D, 0x01)}  # 108 HELD (e-network.tex); 123 OURS
# HELD: the line the manual has the user add
MYLIA = '@process\n    icpsi108::pimos_remote_login_server,89,7C,01,40;\n'
PARTNER, ACCEPT, REFUSE = (762, 500), (812, 515), (812, 531)
BYE, MODE = (140, 326), (220, 326)


def click(xy):
    return ['mouse', 'l'] + list(xy)


def shot(name):
    """a batch that only keeps the screen, as NAME"""
    def take(psi):
        import windev
        psi.shots[name] = windev.png_bytes(psi.frame())
        return []
    return take


def talk_script(answer=ACCEPT, talk=True):
    """{node: batches}: the request with its comment, the answer, a line
    each way, MODE, BYE"""
    a = [(1, shot('talk_1_partners')), (2, [click(PARTNER)]), (3, FB.key_script('about the demo')),
         (4, shot('talk_2_calling'))]
    b = [(5, shot('talk_3_request')), (6, [click(answer)])]
    if talk:
        a += [(7, FB.key_script('hello, is the PIM/m free')), (9, [click(MODE)]), (10, FB.key_script('thank you')),
              (11, shot('talk_4_caller')), (13, [click(BYE)]), (14, shot('talk_6_caller_after_bye'))]
        b += [(8, FB.key_script('yes, log in by lia')), (12, shot('talk_5_partner')),
              (15, shot('talk_7_partner_after_bye'))]
    else:
        a += [(7, shot('talk_8_refused'))]
    return {'i3psi7': a, 'i3psi009': b}


def talk_psi(node, script=None):
    return Psi(node, TALK_NODES, user={'i3psi7': 'reiko', 'i3psi009': 'hiroyuki'}[node],
               program='talk' if node == 'i3psi7' else None, batches=(script or talk_script())[node])


def login_psis(answer):
    """[the FEP's PSI, the user's]"""
    user = [(1, FB.login_script(('icpsi108', 'pimos', ''))), (2, shot('login_1_shell')),
            (3, FB.shell_script(['cn'])), (4, shot('login_2_cn'))]
    return [Psi('icpsi108', LOGIN_NODES, mine=MYLIA, answer=answer),
            Psi('icpsi123', LOGIN_NODES, mine=MYLIA, batches=user)]


def from_tape(exchanges):
    """PIMOS's side from a tape; the FEP's packets must be the recorded ones"""
    left = list(exchanges)

    def answer(out):
        if not left:
            raise AssertionError('the FEP asks for an exchange the tape does not have: %r' % [FB.show(r) for r in out])
        e, got = left.pop(0), [r.hex() for r in out]
        if got != e['from_psi']:
            raise AssertionError('exchange %d: the FEP sent %r, the recorded run %r' % (
                len(exchanges) - len(left), [FB.show(r) for r in out],
                [FB.show(bytes.fromhex(r)) for r in e['from_psi']]))
        return [bytes.fromhex(r) for r in e['to_psi']]
    answer.left = left
    return answer


def main(argv):
    def opt(name):
        return argv[argv.index(name) + 1] if name in argv else None
    what, log = argv[1] if len(argv) > 1 else '', None
    if what == 'talk':
        psis = [talk_psi(n) for n in TALK_NODES]
        log = run(psis)
    elif what == 'host':
        psis = [talk_psi(argv[2])]
        psis[0].run_on(int(opt('--port')))
    elif what == 'login':
        for d in ('pimm',):
            sys.path.insert(0, os.path.join(HERE, '..', 'ref', d))
        tape = []
        pim = pimos(argv[2])
        psis = login_psis(answering(pim, tape))
        log = run(psis)
        print(repr(pim.window()))
        pim.finish()
        if opt('--record'):
            os.makedirs(os.path.dirname(os.path.abspath(opt('--record'))), exist_ok=True)
            with open(opt('--record'), 'w') as f:
                json.dump(dict(exchanges=tape), f, indent=0)
                f.write('\n')
    elif what == 'replay':
        with open(argv[2]) as f:
            answer = from_tape(json.load(f)['exchanges'])
        psis = login_psis(answer)
        log = run(psis)
        print('exchanges left: %d' % len(answer.left))
    else:
        print(__doc__)
        return 2
    for p in psis:
        for name, png in p.shots.items():
            if opt('--png'):
                path = os.path.join(opt('--png'), 'lianet_%s.png' % name)
                with open(path, 'wb') as f:
                    f.write(png)
                print(path)
    if log and '--log' in argv:
        for e in log:
            print(lia.log_line(e))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
