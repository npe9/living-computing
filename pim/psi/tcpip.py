#!/usr/bin/env python3
"""SIMPOS's TCP/IP system on kl0 (docs/simpos/tcpip.md, 2026-12-27).  OURS:
the installation, the driver's model and the runs.  The classes are ESP
stand-ins of their own directory, psi/standin_tcpip/, added only to a PSI
that has TCP/IP (install below); every other PSI is as before, its
`:is_installed(#tcpip_network_subsystem)` failing.  The sockets are the
host's, on 127.0.0.1 (psi/tcpnet.py).

    python3 -I psi/tcpip.py DEMO [--png DIR]
        the demos of DEMOS below (no name: their list)

The PSI's files: >sys>tcpip>net_config.dat, the HELD file of GRAPE's
install/ directory (IFS No. 29, read from the archive, never copied here),
and >sys>tcpip>host.dat (its form OURS).
"""
import os
import re
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import espc  # noqa: E402
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402
import simpos_tools  # noqa: E402
import tcpnet  # noqa: E402

STANDIN = os.path.join(HERE, 'standin_tcpip')
DIR = '>sys>tcpip'                              # HELD: net_config.dat:4, e-network.tex
DRIVER = 'simpos##tcpip_driver'
# names HELD (e-network.tex, net_config.dat's icpsi123); numbers OURS (RFC
# 5737's, no real machine's)
HOSTS = {'icpsi108': '192.0.2.108', 'icpsi123': '192.0.2.123', 'icpsi248': '192.0.2.248', 'vax': '192.0.2.1'}

MAIL_TIME = None        # a test's clock, seconds
NEWLINE = 0x0a          # the file system's (psi/tutorial.py file_codes)

_COMPILED = {}


def standins():
    """the classes of psi/standin/, compiled once a process"""
    if 'base' not in _COMPILED:
        _COMPILED['base'] = espc.standins()
    return _COMPILED['base']


def classes():
    """the classes of psi/standin_tcpip/"""
    if 'tcpip' not in _COMPILED:
        out = []
        for f in sorted(os.listdir(STANDIN)):
            if f.endswith('.esp'):
                with open(os.path.join(STANDIN, f), encoding='utf-8') as h:
                    ts, failed = espc.compile_text(h.read(), 'simpos', path=f)
                if failed:
                    raise espc.CompileRefusal('stand-in', '%s: %s' % (f, failed))
                espc.check_standin_refusals(ts, f)
                for t in ts:
                    t.standin = True
                out += ts
        _COMPILED['tcpip'] = out
    return _COMPILED['tcpip']


def held_config():
    """net_config.dat as GRAPE carries it (HELD-SOURCE)"""
    import fuzclust
    return fuzclust.text('fuzclust/install/net_config.dat')


def config(*lines):
    """the held file with LINES more in `@@process` (as e-network.tex has the
    user add one)"""
    text, at = held_config(), '        2000,spawn;\n'
    if text.count(at) != 1:
        raise RuntimeError('net_config.dat has no one %r' % at)
    return text.replace(at, at + ''.join('        %s\n' % x for x in lines))


def host_dat(hosts):
    return '@host\n    @@address\n' + ''.join('        %s,%s;\n' % h for h in sorted(hosts.items()))


# -- the driver's model -------------------------------------------------------

def octets(s, start=0, end=None):
    """a string's elements as bytes: 8-bit ones one each, 16-bit ones two.  A
    held 8-bit constant is kept by kl0 as its text, whose codes are JIS's"""
    if s.type == 8:
        return bytes(c if c < 256 else ord(K._encode([c])) for c in s.codes()[start:end])
    codes = s.codes()[start:end]
    return b''.join((c & 0xffff).to_bytes(2, 'big') for c in codes)


def string8(b):
    s = K.Str('', 8)
    s.set_codes(list(b))
    return s


def text8(s):
    """a 16-bit string in the bytes of the net: ASCII, and JIS's two-byte
    characters between its escapes (INFERENCE: ISO-2022-JP, what the held
    files' own archives use)"""
    out, lines = [], [[]]
    for c in s.codes():
        lines.append([]) if c == NEWLINE else lines[-1].append(c)
    for codes in lines:
        t = K.Str('')
        t.set_codes(codes)
        out.append(t.text.encode('iso2022_jp', 'replace'))
    return b'\n'.join(out)


def text16(b):
    codes = []
    for i, line in enumerate(bytes(b).split(b'\n')):
        codes += ([NEWLINE] if i else []) + K._decode(line.decode('iso2022_jp', 'replace'))
    s = K.Str('')
    s.set_codes(codes)
    return s


def texts():
    """the operations on text, which need no socket: {name: function of the
    request's arguments}"""
    def reply(line):
        t = line.text
        n = int(t[:3]) if t[:3].isdigit() else 0
        return K.Vec([n, K.Atom('yes' if n and t[3:4] != '-' else 'no')])

    def command(line):
        c, _, rest = line.text.partition(' ')
        return K.Vec([K.Atom(c.upper()), K.Str(rest.strip())])

    def encode(s, type_):
        if type_.name == 'image':
            return string8(octets(s))
        return string8(text8(s).replace(b'\n', b'\r\n'))

    def decode(b, type_):
        raw = octets(b)
        if type_.name == 'image':
            s = K.Str('')
            s.set_codes([int.from_bytes(raw[i:i + 2].ljust(2, b'\0'), 'big') for i in range(0, len(raw), 2)])
            return s
        return text16(raw.replace(b'\r\n', b'\n'))

    def port(s):
        n = [int(x) for x in s.text.split(',')]
        return string8(tcpnet.address('.'.join(map(str, n[:4])), n[4] << 8 | n[5]))

    # Sun RPC (RFC 1057) and its XDR (RFC 1014)
    def word(raw, p):
        if len(raw) < p + 4:
            raise ValueError
        return int.from_bytes(raw[p:p + 4], 'big')

    def xdr_int(b, p):
        n = word(octets(b), p)
        return K.Vec([n - (1 << 32) if n >> 31 else n, p + 4])

    def xdr_string(b, p):
        raw = octets(b)
        n = word(raw, p)
        if len(raw) < p + 4 + n:
            raise ValueError
        return K.Vec([text16(raw[p + 4:p + 4 + n]), p + 4 + (n + 3) // 4 * 4])

    def to_xdr_string(s):
        raw = text8(s)
        return string8(len(raw).to_bytes(4, 'big') + raw.ljust((len(raw) + 3) // 4 * 4, b'\0'))

    def rpc_call(b):
        """{Xid, RPC version, program, version, procedure, where its arguments start}"""
        raw = octets(b)
        if word(raw, 4) != 0:                       # a reply
            raise ValueError
        p = 24
        for _ in range(2):                          # the caller's credentials, and their proof
            p += 8 + (word(raw, p + 4) + 3) // 4 * 4
        return K.Vec([w - (1 << 32) if w >> 31 else w for w in (word(raw, i) for i in (0, 8, 12, 16, 20))] + [p])

    def words(*ns):
        return b''.join((n & 0xffffffff).to_bytes(4, 'big') for n in ns)

    def record(raw):
        return string8(words(1 << 31 | len(raw)) + raw)

    def rpc_datagram(xid, status, body):
        return string8(words(xid, 1, 0, 0, 0, status) + octets(body))

    # mail (RFC 821, RFC 822)
    def lines_of(s):
        out = [[]]
        for c in s.codes():
            out.append([]) if c == NEWLINE else out[-1].append(c)
        if not out[-1]:
            out.pop()
        return [of(c) for c in out]

    def of(codes):
        s = K.Str('')
        s.set_codes(codes)
        return s

    def join_lines(ls):
        return of([c for x in ls for c in K.deref(x).codes() + [NEWLINE]])

    def mail(sender, to, subject, ls):
        names = [K.deref(x).text for x in FB.walk(to)]
        head = ['Date: ' + time.strftime('%d %b %y %H:%M:%S GMT', time.gmtime(MAIL_TIME or time.time())),
                'From: ' + sender.text, 'To: ' + ', '.join(n for n in names if n), 'Subject: ' + subject.text, '']
        return join_lines([K.Str(h) for h in head] + FB.walk(ls))

    def opened(e):
        ls = lines_of(e)
        user, _, node = ls[1].text.partition('@')
        return K.Vec([ls[0], K.Str(user), K.Str(node), join_lines(ls[2:])])

    def mail_head(s):
        h = {}
        for x in lines_of(s):
            k, colon, v = x.text.partition(':')
            if not colon:
                break
            h.setdefault(k.lower(), v.strip())
        return K.Vec([K.Str(h.get('from', '')), K.Str(h.get('subject', ''))])

    def mail_data(s):
        raw = b''.join((b'.' if x[:1] == b'.' else b'') + x + b'\r\n' for x in map(text8, lines_of(s)))
        return string8(raw + b'.\r\n')

    def path_of(word, a):
        """RFC 821's `FROM:<...>`, a source route's machines left out"""
        got = re.fullmatch(word.text + r':\s*<(?:[^>:]*:)?([^<>\s]*)>.*', a.text, re.I)
        if not got:
            raise ValueError
        return K.Str(got[1])

    def numbers(letter, names):
        got = [re.fullmatch(re.escape(letter.text) + r'(\d+)', K.deref(n).text) for n in FB.walk(names)]
        return listed([K.Str(str(n)) for n in sorted(int(g[1]) for g in got if g)])

    def telnet(rest, b, n):
        """RFC 854: the data, a line's CR LF as CR (HELD: remote_pimfep_
        executor $or$14/6 @465 looks for 0d alone), the option commands, and
        what is cut short"""
        held, raw = octets(rest), octets(b)[:n]
        if held == b'\r':                           # its CR was given: the LF or NUL after it
            held, raw = b'', raw[1:] if raw[:1] in (b'\n', b'\0') else raw
        raw, data, cmds, i = held + raw, bytearray(), [], 0
        while i < len(raw):
            c = raw[i:i + 3]
            if c[0] != 255:
                data.append(c[0])
                i += 1
            elif len(c) < 2 or c[1] in VERBS and len(c) < 3:
                break
            elif c[1] in VERBS:
                cmds.append(K.Vec([K.Atom(VERBS[c[1]]), c[2]]))
                i += 3
            elif c[1] == 250:                       # a subnegotiation: none was agreed
                end = raw.find(b'\xff\xf0', i)
                if end < 0:
                    break
                i = end + 2
            else:
                if c[1] == 255:
                    data.append(255)
                i += 2
        rest = raw[i:] or (b'\r' if data[-1:] == b'\r' else b'')
        data = data.replace(b'\r\n', b'\r').replace(b'\r\0', b'\r')
        return K.Vec([string8(data), listed(cmds), string8(rest)])

    def telnet_data(b):
        raw = octets(b).replace(b'\xff', b'\xff\xff')
        return string8(re.sub(b'\r(?!\n)', b'\r\n', raw))

    def terminal(b):
        """what a plain terminal shows of it, line by line; the last is still open"""
        raw = octets(b).replace(b'\r', b'\n')
        return listed([text16(x) for x in bytes(c for c in raw if c >= 32 or c in b'\n\x1b').split(b'\n')])
    return dict(
        xdr_int=xdr_int, to_xdr_int=lambda n: string8(words(n)), xdr_string=xdr_string, to_xdr_string=to_xdr_string,
        rpc_call=rpc_call, rpc_datagram=rpc_datagram,
        rpc_reply=lambda *a: record(octets(rpc_datagram(*a))),
        rpc_denied=lambda xid: record(words(xid, 1, 1, 0, 2, 2)),
        split_lines=lambda s: listed(lines_of(s)), join_lines=lambda t: join_lines(FB.walk(t)), mail=mail,
        envelope=lambda f, t, s: join_lines([f, t] + lines_of(s)), opened=opened, mail_head=mail_head,
        mail_data=mail_data, address=path_of, numbers=numbers,
        after_last=lambda t: K.Str(str(max([int(K.deref(n).text) for n in FB.walk(t)] + [0]) + 1)),
        telnet=telnet, terminal=terminal, telnet_data=telnet_data,
        line=lambda s: string8(text8(s) + b'\r\n'), to_ascii=lambda s: string8(text8(s)),
        from_ascii=lambda b: text16(octets(b)), reply=reply, command=command, encode=encode, decode=decode,
        lines=lambda b: listed([text16(x) for x in octets(b).splitlines()]), port=port,
        unlines=lambda t: string8(b''.join(text8(K.deref(s)) + b'\r\n' for s in FB.walk(t))),
        quoted=lambda s: K.Str('"%s"' % s.text.replace('"', '""')))


def listed(xs):
    t = K.NIL
    for x in reversed(xs):
        t = K.Cons(x, t)
    return t


VERBS = {251: 'will', 252: 'wont', 253: 'do', 254: 'dont'}       # RFC 854
TEXTS = texts()


def driver(m):
    """:do(#tcpip_driver, Request, Reply): Reply {Status, Value}"""
    net = m.tcpnet
    q = K.deref(m.x[0])
    a = [K.deref(x) for x in q.args]
    op, a = a[0].name, a[1:]
    nil = K.Atom('nil')
    if op in TEXTS:
        try:
            got = 'normal', TEXTS[op](*a)
        except (ValueError, IndexError):
            got = 'invalid', nil
    elif op == 'named':
        got = ('normal', K.ClassRef(a[0].text)) if a[0].text in m.lib.templates else ('unknown', nil)
    elif op == 'initiable':
        got = 'normal' if m.lib.send(m.lib.build(a[0].cid), 'class', 'initiate', 1) else 'unknown', nil
    elif op == 'join':
        data, s, w = octets(a[0]), a[1], a[2] // 8
        new = [int.from_bytes(data[i:i + w], 'big') for i in range(0, len(data), w)]
        old = s.codes()
        s.set_codes((new + old[len(new):])[:len(old)])
        got = 'normal', nil
    elif op == 'wait':
        net.wait(a[0], a[1].name, a[2], a[3], *[K.resolve(x) for x in a[4:]])
        got = 'normal', nil
    elif op == 'send':
        # SIZE elements in all, FROM the first; the answer in elements
        w = 1 if a[1].type == 8 else 2
        st, n = net.run('send', a[0], octets(a[1], a[2], a[3]))
        while st == 'normal' and n % w:         # half an element: the rest of it now
            st2, more = net.run('send', a[0], octets(a[1], a[2], a[3])[n:n + 1])
            st, n = (st, n + more) if st2 == 'normal' else (st if st2 == 'would_block' else st2, n)
        got = st, n // w if st == 'normal' else nil
    elif op == 'receive':
        s = a[1]
        w = 1 if s.type == 8 else 2
        st, data = net.run('receive', a[0], len(s.codes()) * w)
        if st == 'normal':
            while len(data) % w:                # the second half of an element is on its way
                st2, more = net.run('receive', a[0], 1)
                data += more or b''
                if st2 == 'normal' and not more:
                    data += b'\0'
            new = list(data) if w == 1 else [int.from_bytes(data[i:i + 2], 'big') for i in range(0, len(data), 2)]
            s.set_codes(new + s.codes()[len(new):])
            got = st, len(new)
        else:
            got = st, nil
    elif op == 'alarm':
        net.wait(0, 'time', a[0], a[1])
        got = 'normal', nil
    elif op == 'receive_datagram':
        st, v = net.run('receive_from', a[0])
        got = st, K.Vec([string8(v[1]), string8(v[0])]) if st == 'normal' else nil
    elif op == 'send_datagram':
        got = net.run('send_to', a[0], octets(a[2]), octets(a[1]))[0], nil
    elif op == 'send_to':
        name = a[1].text.encode()
        st, _ = net.run('send_to', a[0], bytes([len(name)]) + name + octets(a[2]), octets(a[3]))
        got = st, nil
    elif op == 'receive_from':
        st, v = net.run('receive_from', a[0])
        if st == 'normal':
            data, n = v[0], v[0][0]
            got = st, K.Vec([K.Str(data[1:n + 1].decode()), string8(data[n + 1:]), len(data) - n - 1])
        else:
            got = st, nil
    else:
        st, v = net.run(op, *[x.name if isinstance(x, K.Atom) else octets(x) if isinstance(x, K.Str) else x for x in a])
        if isinstance(v, tuple):
            v = K.Vec([v[0], string8(v[1])])
        elif isinstance(v, bytes):
            v = string8(v)
        elif isinstance(v, str):
            v = K.Str(v)
        got = st, nil if v is None else v
    return m.proceed() if m.unify(m.x[1], K.Vec([K.Atom(got[0]), got[1]])) else m.fail()


def install(m, node, net_dir, hosts=None, conf=None, user=''):
    """TCP/IP on machine M, which is NODE of HOSTS {name: IP address}"""
    hosts = dict(hosts or HOSTS)
    for t in classes():
        if m.lib.templates.pop(t.id, None):
            m.lib.packages[t.package]['classes'].remove(t.id)
        m.lib.add(t)
    m.models = dict(m.models)
    m.models[(DRIVER, 'class', 'do', 3)] = driver
    import cil
    m.models.setdefault(('simpos##directory', 'class', 'make', 4), cil.directory_make4)
    # INFERENCE (its name, and get_atom_string/3 its converse): the atom of a
    # string; HELD-CALLER pimfep##remote_pimfep_executor @26b `status`
    m.models[('simpos##symbolizer', 'class', 'get_atom', 3)] = K.Machine.symbolizer_enter_atom
    for key in [k for k in m.models if k[0] in {t.id for t in classes()} - {DRIVER}]:
        del m.models[key]
    m.lib.str8 = True
    m.tcpnet = tcpnet.Net(net_dir, hosts[node])
    simpos_tools.place(m, DIR, 'net_config.dat', conf or config())
    simpos_tools.place(m, DIR, 'host.dat', host_dat(hosts))
    m.set_slot(K.ClassRef('simpos##network_node_name'), 'my_node', K.Str(node))
    m.set_slot(K.ClassRef('simpos##login_user_server'), 'console', K.Str(user))
    return m.tcpnet


# -- a PSI --------------------------------------------------------------------

BOOT = '''class tcpip_boot has
nature as_boot_program;
instance
:goal(Prog) :-
    :create(#boot_process, B), :activate(B, Prog),
    :create(#pimfep##simpos_user, "%(user)s", "%(user)s", SU),
    :self(#process, P), :setup_process(SU, P),
    :initiate(#tcpip_network_subsystem),
    %(coordinator)s
    %(programs)s
    :create(#stream, Idle), :get(Idle, _);
end.'''
PROGRAM = ':create(#%s, X%d), :create(#process, P%d), :activate(P%d, X%d),'


class Psi:
    """One PSI on the net of directory NET_DIR.  TEXTS: ESP sources, in
    package PACKAGE; COMPILED: classes already compiled; PROGRAMS: classes started at the boot; SETUP(machine)
    before it; BATCHES: [(when, events)], the user's: given at an idle moment
    when WHEN(psi) is true, or, WHEN a number, when nothing has come for that
    many seconds; events a list, or a function of the psi that may give one.
    It ends when UNTIL(psi) is true at an idle moment with no batch left."""

    def __init__(self, node, net_dir, user='pmpsi', texts=(), programs=(), batches=(), until=None, setup=None,
                 hosts=None, conf=None, package='simpos', compiled=(), max_steps=60000000, limit=60, coordinator=True):
        progs = ''.join(PROGRAM % (p, i, i, i, i) for i, p in enumerate(programs))
        boot = BOOT % dict(user=user, programs=progs, coordinator=':start(#coordinator),' if coordinator else '')
        lib = K.load_six()
        for t in standins():
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        FS.mount(m, homes=(FS.ME,) if user == FS.USER else (FS.ME, '>sys>user>' + user))
        self.net = install(m, node, net_dir, hosts, conf, user)
        for t in compiled:
            m.lib.add(t)
        for text, pkg in [(t, package) for t in texts] + [(boot, 'simpos')]:
            ts, failed = espc.compile_text(text, pkg)
            bad = [(k[0], k[1], why, str(d)) for t in ts for k, why, d in t.refusals]
            if failed or bad:
                raise RuntimeError('tcpip: a program does not compile: %r %r' % (failed, bad))
            for t in ts:
                m.lib.add(t)
        if user != FS.USER:
            U = K.ClassRef('simpos##user')
            m.reset()
            next(iter(m.solve_send(U, 'register', [K.Str(user), K.Str(user), K.Atom('general'), U])))
        if setup:
            setup(m)
        (self.prog,) = K.call_class_method(m, 'simpos##tcpip_boot', 'create', [K.Var()])[0]
        self.m, self.node, self.batches, self.until, self.limit = m, node, list(batches), until, limit
        self.stop, self.ended, self.shots, self.others = None, False, {}, []

    def idle(self, _m):
        """kl0's idle hook: every process waits"""
        since, end = time.monotonic(), time.monotonic() + self.limit
        while True:
            got = self.net.ready(0.005)
            if got:
                return [(s, K.Atom(e) if isinstance(e, str) else e) for s, e in got]
            now = time.monotonic()
            if self.batches:
                when = self.batches[0][0]
                if when(self) if callable(when) else now - since >= when:
                    events = self.batches.pop(0)[1]
                    if callable(events):
                        events = events(self)
                    if events:
                        s = self.m.get_slot(K.ClassRef('simpos##coordinator'), 'events')
                        return [(s, e if not isinstance(e, list) else FB.event(e)) for e in events]
                    since = now
            elif self.until is None or self.until(self):
                self.ended = True
                return None
            if now > end:
                self.late = True
                return None

    def run(self):
        """boot and run to the end"""
        m = self.m
        m.idle_hook = self.idle
        m.reset()
        try:
            any(True for _ in m.solve_send(self.prog, 'invoke', [self.prog]))
        except (K.Refusal, K.Raised) as e:
            self.stop = e
        finally:
            self.net.close()
        if not self.ended:
            raise RuntimeError('%s stopped by itself%s: %s at %s' % (
                self.node, ' (nothing came for %d s)' % self.limit if getattr(self, 'late', False) else '',
                self.stop and '%s: %s' % (getattr(self.stop, 'cause', type(self.stop).__name__),
                                          getattr(self.stop, 'detail', self.stop)),
                FB.PsiSide.where(self)))
        return self

    def frame(self):
        import windev
        return windev.device(self.m).frame


def shot(name):
    """a batch that only keeps the screen, as NAME"""
    def take(psi):
        import windev
        psi.shots[name] = windev.png_bytes(psi.frame())
        return []
    return take


def run(*psis):
    """the PSIS together, a thread each; the first error of any is raised"""
    errors = []

    def one(p):
        try:
            p.run()
        except BaseException as e:
            errors.append(e)
            for q in psis:
                q.limit = 0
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
        raise errors[0]
    return psis


def held_classes(text, package, name):
    """a held file's classes, an item that is not ESP dropped, as every
    application's harness here does (psi/gog_esp.py) -> (templates, dropped)"""
    defs, _ = espc.parse_text(text, name)
    ts, failed = espc.compile_classes(defs, package)
    if failed:
        raise RuntimeError('tcpip: %s: %r' % (name, failed))
    return ts, espc.source_refusals(defs, name)


def value(x):
    x = K.deref(x)
    return x.text if isinstance(x, K.Str) else x.name if isinstance(x, K.Atom) else x


def slot(psi, cls, name):
    return value(psi.m.get_slot(K.ClassRef(cls), name))
