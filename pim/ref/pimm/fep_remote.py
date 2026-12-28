#!/usr/bin/env python3
"""The FEP's tcpip login service, and the user's end of it (stage N3 of
docs/gaps_plan_2026-12-27.md, "Networking"; docs/network.md).  OURS: a
stand-in for the held classes of pimfep; the protocol is theirs.

    python3 ref/pimm/fep_remote.py DIR [--user NAME] [--password P] [--node N]
        a terminal: logs in to the PIMOS whose network directory is DIR
        (demo.py --shell --net prints it) and types what you type

HELD, as pimfep's compiled classes speak it (the bytes: psi/tcplogin.py
--wire; docs/fep_services.md 6.5, 6.6):
  - the login, on port 2010 (e-network.tex): "PimosLogin", H, L, then for a
    request n1..n4 and the SIMPOS user, its password, the PIMOS user, its
    password; for an answer the text.  Every message is a buffer of 512
    elements of 16 bits, 1024 bytes, the rest zeros
    (as_pimos_login_requester send_message/4 @360);
  - a request of PIMOS for a device on the user's node goes there: this FEP
    listens at an address of its own, starts pimfep##remote_pimfep_invoker on
    the node through its spawn server (port 2000), giving that address as
    `@` and 32 hexadecimal digits; the invoker calls it back.  Out on the
    first line and in on the second go PIMOS's own packets, as they are;
    {0,902} first, echoed; {Id,903} after a device's close, {0,901} when the
    node has no device left;
  - the server's "Your request is accepted.", and the ID, the smallest number
    not in use.
OURS (psi/standin_tcpip/): nline's frame, a message's length in four bytes
before it; the two spawn packets' layouts.  The transport is psi/tcpnet.py:
real sockets on 127.0.0.1, a node's ports found in the net's directory.
Passwords are never logged or printed."""
import collections
import os
import select
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', '..', 'psi'))
import fep  # noqa: E402
import tcpnet  # noqa: E402
from fep import jis  # noqa: E402

LOGIN_PORT, SPAWN_PORT = 2010, 2000                     # HELD (e-network.tex 46-47)
# psi/tcpip.py HOSTS: names HELD, numbers OURS (RFC 5737's)
HOSTS = {'icpsi108': '192.0.2.108', 'icpsi123': '192.0.2.123', 'icpsi248': '192.0.2.248'}
FEP_NODE, USER_NODE = 'icpsi108', 'icpsi123'
MARK, FRAME = fep.jis('PimosLogin'), 1024
ACCEPTED = 'Your request is accepted.'                  # HELD (pimos_remote_login_server)
INVOKER = 'pimfep##remote_pimfep_invoker'
CREATION_FAIL, ALL_DEVICE_END, ECHO_CHECK, DEVICE_END = 900, 901, 902, 903
# the requests that name a node: fep_device_class/2's, and 103, 240
AT_NODE = (104, 102, 201, 202, 203, 204, 205, 310, 601, 801, 103, 240)
NO_DEVICE = (103, 240)
DISCONNECTED = 10


def word(n):
    return struct.pack('>H', n)


def login_frame(*parts):
    """the message of a login: one part, an answer's text; four, a request"""
    n = sum(len(p) for p in parts) // 2
    if n > 0xffff or len(MARK) + 12 + 2 * n > FRAME:
        raise ValueError('a login message of %d characters' % n)
    lens = b''.join(word(len(p) // 2) for p in parts) if len(parts) > 1 else b''
    return (MARK + word(n // 256) + word(n % 256) + lens + b''.join(parts)).ljust(FRAME, b'\0')


def login_parts(b, k):
    """the K parts of a message (1: an answer), None if it is no such one"""
    if len(b) != FRAME or not b.startswith(MARK):
        return None
    h, low = struct.unpack('>HH', b[20:24])
    n, at = h * 256 + low, 24 + (2 * k if k > 1 else 0)
    lens = struct.unpack('>%dH' % k, b[24:at]) if k > 1 else (n,)
    if sum(lens) != n or at + 2 * n > len(b):
        return None
    out = []
    for m in lens:
        out.append(b[at:at + 2 * m])
        at += 2 * m
    return out


def spawn_request(node, user, name, message):
    ss = [jis(node), jis(user), jis(name), jis(message)]
    return b''.join(map(word, [1, 1, 0, 1, 1] + [len(s) // 2 for s in ss])) + b''.join(ss)


def strings(b, at, k):
    """K strings, their lengths from byte AT on"""
    lens, at, out = struct.unpack('>%dH' % k, b[at:at + 2 * k]), at + 2 * k, []
    for n in lens:
        out.append(b[at:at + 2 * n])
        at += 2 * n
    return out


def packet(dev, *msg):
    return struct.pack('>ii', dev, 0) + fep.pack_message(list(msg))


def at_name(address):
    """an address as net_spawn_user's server_name/3 writes it (HELD)"""
    return '@' + address.hex().upper()


class Line:
    """nline's frames on socket N of a tcpnet.Net"""

    def __init__(self, net, n):
        self.net, self.n, self.sock, self.got, self.out, self.over = net, n, net.socks[n][0], b'', b'', False

    def send(self, b):
        self.raw(struct.pack('>I', len(b)) + b)

    def raw(self, b):
        self.out += b
        self.push()

    def push(self):
        while self.out and not self.over:
            try:
                self.out = self.out[self.sock.send(self.out):]
            except (BlockingIOError, InterruptedError):
                return
            except OSError:
                self.over = True

    def read(self):
        """what has come, into `got`"""
        while not self.over:
            try:
                b = self.sock.recv(65536)
            except (BlockingIOError, InterruptedError):
                return
            except OSError:
                b = b''
            self.over, self.got = not b, self.got + b

    def frames(self):
        self.read()
        while len(self.got) >= 4:
            n = struct.unpack('>I', self.got[:4])[0]
            if n >= 1 << 24:                    # no message (psi/standin_tcpip/nline.esp)
                self.over, self.got = True, b''
            if len(self.got) < 4 + n:
                return
            b, self.got = self.got[4:4 + n], self.got[4 + n:]
            yield b

    def close(self):
        if self.out and not self.over:
            self.sock.settimeout(1)
            try:
                self.sock.sendall(self.out)
            except OSError:
                pass
        self.over = True
        self.net.run('close', self.n)


def listener(net, port):
    """a listening socket's number"""
    _, n = net.run('socket', 'tcp')
    st = net.run('bind', n, tcpnet.address(net.ip, port))[0]
    if st == 'normal':
        st = net.run('listen', n, 5)[0]
    if st != 'normal':
        net.run('close', n)
        raise OSError('port %d of %s: %s' % (port, net.ip, st))
    return n


def dial(net, ip, port):
    _, n = net.run('socket', 'tcp')
    st = net.run('connect', n, tcpnet.address(ip, port))[0]
    if st != 'normal':
        net.run('close', n)
        raise OSError('%s port %d: %s' % (ip, port, st))
    return Line(net, n)


class Node:
    """The remote front end on a user's node: PIMOS's packets there and back"""

    def __init__(self, service, name, ip):
        self.service, self.name, net = service, name, service.net
        self.here = listener(net, 0)
        self.back, self.queue = None, []
        try:
            self.line = dial(net, ip, SPAWN_PORT)
        except OSError:
            net.run('close', self.here)
            raise
        self.line.send(spawn_request(service.node, 'pmpsi', INVOKER, at_name(net.run('socket_name', self.here)[1])))
        self.asked = False              # the spawn server has answered
        # devices being made, to be closed, and in the middle of a cut packet
        self.making, self.ending, self.part = set(), set(), set()

    def lost(self):
        return self.line.over or (self.back is not None and self.back.over)

    def send(self, raw):
        if self.asked:
            self.line.send(raw)
        else:
            self.queue.append(raw)

    def turn(self):
        """-> the packets that have come"""
        out = []
        self.line.push()
        if not self.asked:
            for b in self.line.frames():
                if struct.unpack('>H', b[:2])[0] != 6 or fep.unjis(strings(b, 4, 2)[0]) != 'success':
                    self.line.over = True
                    return out
                self.asked = True
                for raw in [packet(0, ECHO_CHECK)] + self.queue:
                    self.line.send(raw)
                self.queue = []
        else:
            self.line.read()
        if self.back is None:
            st, v = self.service.net.run('accept', self.here)
            if st != 'normal':
                return out
            self.back = Line(self.service.net, v[0])
            self.service.net.run('close', self.here)
            self.here = None
        out += self.back.frames()
        return out

    def socks(self):
        r = [self.back.sock if self.back else self.service.net.socks[self.here][0]]
        return r + [self.line.sock], [self.line.sock] if self.line.out else []

    def close(self):
        self.line.close()
        if self.back is not None:
            self.back.close()
        if self.here is not None:
            self.service.net.run('close', self.here)


class Logins:
    """The service: fep_net.NetFep's `logins`.  DEV is the FEP it answers
    through (answer/2, replies, messages)."""

    def __init__(self, dev, directory, node=FEP_NODE, hosts=None):
        self.dev, self.node, self.hosts = dev, node, dict(hosts or HOSTS)
        self.net = tcpnet.Net(directory, self.hosts[node])
        self.n, self.coming, self.waiting = None, [], collections.deque()
        self.users, self.nodes, self.owner, self.owed = {}, {}, {}, collections.Counter()

    # -- pimos_remote_login_server and its replier (601 devices of PIMOS)
    def start(self):
        """io(0, "tcpip"): False when the port is taken"""
        try:
            self.n = listener(self.net, LOGIN_PORT)
        except OSError:
            return False
        return True

    def text(self, ident, text):
        """the replier's io(1): [0] sent, [1] not (HELD, 6.4); None, no login of ours"""
        line = self.users.get(ident)
        if line is None:
            return None
        line.raw(login_frame(text))
        return word(1 if line.over else 0)

    def done(self, ident):
        """its io(2): the requester's socket closed"""
        line = self.users.pop(ident, None)
        if line is not None:
            line.close()
        return line is not None

    def requests(self):
        """callers taken, their requests read"""
        while self.n is not None:
            st, v = self.net.run('accept', self.n)
            if st != 'normal':
                break
            host = tcpnet.ip_port(v[1])[0]
            name = [k for k, ip in self.hosts.items() if ip == host]
            self.coming.append((Line(self.net, v[0]), name[0] if name else host))
        for c in list(self.coming):
            line, name = c
            line.read()
            if len(line.got) < FRAME and not line.over:
                continue
            self.coming.remove(c)
            parts = login_parts(line.got[:FRAME], 4)
            if parts is None:
                line.close()
                continue
            line.got = b''
            line.raw(login_frame(jis(ACCEPTED)))
            ident = 1                   # 0 is the FEP's own user's (fep.LOGIN)
            while ident in self.users:
                ident += 1
            self.users[ident] = line
            node = jis(name)
            self.waiting.append(b''.join(map(word, [ident] + [len(x) // 2 for x in [node] + parts]))
                                + node + b''.join(parts))

    # -- PIMOS's devices on the users' nodes
    def reached(self, name):
        """a FEP of demo.py's --node, or this one by its name there: fep_multi.py's"""
        return name == getattr(self.dev, 'name', None) or name in getattr(self.dev, 'nodes', ())

    def takes(self, dev, msg):
        """a request that is a remote node's: passed on, True"""
        if dev in self.owner:
            name = self.owner[dev]
        elif msg[0] in AT_NODE and len(msg) > 1 and isinstance(msg[1], bytes) and msg[1] \
                and not self.dev.known(dev):
            name = fep.unjis(msg[1])
            if name == self.node or self.reached(name):
                return False
            if name not in self.nodes:
                try:
                    self.nodes[name] = Node(self, name, self.hosts.get(name, name))
                except (OSError, ValueError):
                    self.dev.answer(dev, [fep.ABNORMAL])
                    return True
            self.owner[dev] = name
        else:
            return False
        if name is None:                # its node is gone
            if msg[0] == fep.CLOSE:
                del self.owner[dev]
            if msg[0] != fep.ABORT:
                self.dev.answer(dev, [fep.NORMAL if msg[0] == fep.CLOSE else DISCONNECTED])
            return True
        if msg[0] != fep.ABORT:
            self.owed[dev] += 1
        node = self.nodes[name]
        node.send(packet(dev, *msg))
        if msg[0] == fep.CLOSE or msg[0] in NO_DEVICE:
            node.ending.add(dev)
        elif msg[0] in AT_NODE:
            node.making.add(dev)
        return True

    def turn(self):
        """what has come from outside, given on.  True: PIMOS has a packet"""
        self.requests()
        given = False
        for name, node in list(self.nodes.items()):
            for raw in node.turn():
                given |= self.from_node(node, raw)
            if node.lost():
                given |= self.drop(name)
            elif not any(v == name for v in self.owner.values()):
                node.send(packet(0, ALL_DEVICE_END))
                node.close()
                del self.nodes[name]
        return given

    def from_node(self, node, raw):
        dev, flag = struct.unpack('>ii', raw[:8])
        first = dev not in node.part
        (node.part.add if flag == 1 else node.part.discard)(dev)
        status = struct.unpack('>i', raw[8:12])[0] if first else None
        if status in (CREATION_FAIL, ALL_DEVICE_END, ECHO_CHECK, DEVICE_END):
            return False                        # FEP to FEP (6.6)
        if self.owner.get(dev) != node.name:
            return False
        self.dev.messages.append(('<', dev, ['remote', len(raw)] if flag or not first else fep.unpack_message(raw[8:])))
        self.dev.replies.append(raw)
        if first and dev in node.making:
            node.making.discard(dev)
            if status != fep.NORMAL:
                node.ending.add(dev)            # not made: there is no device
        if flag == 0 and status != fep.CONTROL_C:
            self.owed[dev] -= 1
            if self.owed[dev] <= 0:
                del self.owed[dev]
                if dev in node.ending:
                    node.ending.discard(dev)
                    del self.owner[dev]
        return True

    def drop(self, name):
        """a node that is gone: {Id, 10} to what is owed (pimos.vmac: the
        device's line is gone, fep_rcvr.kl1 81-84)"""
        self.nodes.pop(name).close()
        given = False
        for dev in [d for d, v in self.owner.items() if v == name]:
            self.owner[dev] = None
            for _ in range(self.owed.pop(dev, 0)):
                self.dev.answer(dev, [DISCONNECTED])
                given = True
        return given

    def socks(self):
        r = [self.net.socks[self.n][0]] if self.n is not None else []
        r += [line.sock for line, _ in self.coming]
        w = [x.sock for x in self.users.values() if x.out and not x.over]
        for node in list(self.nodes.values()):
            a, b = node.socks()
            r, w = r + a, w + b
        return r, w

    def close(self):
        for node in self.nodes.values():
            node.close()
        self.net.close()


# -- the user's end ------------------------------------------------------------

class Terminal:
    """The user's node: the requester, the spawn server and a front end with
    one user, OURS (the held ones: psi/tcplogin.py).  The front end is fep.Fep:
    its windows' text goes to SHOW, its getl's lines come by line()."""

    def __init__(self, directory, node=USER_NODE, show=None, home=None, hosts=None):
        self.net, self.node = tcpnet.Net(directory, dict(hosts or HOSTS)[node]), node
        self.hosts, self.show = dict(hosts or HOSTS), show or (lambda t: None)
        fs = None
        if home:
            import fep_fs
            fs = fep_fs.FepFs(home, '>sys>user>pmpsi', lambda n: None, lambda: [])
        self.fep = fep.Fep(lambda p: None, getb_unit=2, fs=fs)
        self.fep.script, self.seen = [], 0
        self.spawn, self.asking, self.fronts, self.login = listener(self.net, SPAWN_PORT), [], [], None
        self.texts, self.refused, self.where = [], False, {}   # where: a device's line back

    def request(self, user, password='', at=FEP_NODE, simpos_user='pmpsi', simpos_password=''):
        self.login = dial(self.net, self.hosts[at], LOGIN_PORT)
        self.login.raw(login_frame(*map(jis, (simpos_user, simpos_password, user, password))))

    def line(self, text):
        self.fep.script.append(('getl', text))
        self.turn()

    def asks(self):
        """PIMOS waits for a line"""
        return any(k == 'getl' for k in self.fep.held.values()) and not self.fep.script

    def turn(self):
        if self.login is not None:
            self.login.read()
            while len(self.login.got) >= FRAME:
                b, self.login.got = self.login.got[:FRAME], self.login.got[FRAME:]
                t = fep.unjis(login_parts(b, 1)[0])
                self.texts.append(t)
                self.refused |= t == 'Login incorrect'          # HELD, login.kl1 1088
                self.show(t if t.endswith('\n') else t + '\n')
            if self.login.over:
                self.login.close()
                self.login = None
        while True:
            st, v = self.net.run('accept', self.spawn)
            if st != 'normal':
                break
            self.asking.append(Line(self.net, v[0]))
        for line in list(self.asking):
            for b in line.frames():
                self.asking.remove(line)
                name, message = [fep.unjis(x) for x in strings(b, 10, 4)[2:]]
                ok = name == INVOKER and len(message) == 33
                t = jis('success' if ok else 'invalid_process')
                line.send(word(6) + word(1) + word(len(t) // 2) + word(0) + t)
                if ok:
                    ip, port = tcpnet.ip_port(bytes.fromhex(message[1:]))
                    self.fronts.append((line, dial(self.net, ip, port)))
                else:
                    line.close()
                break
        for f in list(self.fronts):
            self.front(f)
        self.fep.idle()
        self.give()
        text = ''.join(t for _d, t in self.fep.log[self.seen:])
        self.seen = len(self.fep.log)
        if text:
            self.show(text)

    def front(self, f):
        into, back = f
        for raw in into.frames():
            dev, _ = struct.unpack('>ii', raw[:8])
            cmd = struct.unpack('>i', raw[8:12])[0]
            if cmd == ECHO_CHECK:
                back.send(raw)
                continue
            if cmd == ALL_DEVICE_END:
                into.over = True
                break
            self.where[dev] = back
            # the node named is this one: fep.py's own
            self.fep.packet(raw)
            self.give()
            if cmd == fep.CLOSE:
                back.send(packet(dev, DEVICE_END))
        if into.over or back.over:
            into.close()
            back.close()
            self.fronts.remove(f)

    def give(self):
        while self.fep.replies:
            raw = self.fep.replies.pop(0)
            self.where[struct.unpack('>i', raw[:4])[0]].send(raw)

    def wait(self, seconds, *others):
        r = [self.net.socks[self.spawn][0]] + [x.sock for x in self.asking] + [a.sock for a, _ in self.fronts]
        if self.login is not None:
            r.append(self.login.sock)
        got = select.select(r + list(others), [], [], seconds)[0]
        return [x for x in others if x in got]

    def close(self):
        for a, b in self.fronts:
            a.close()
            b.close()
        if self.login is not None:
            self.login.close()
        self.net.close()


def main(argv):
    def opt(flag, default):
        return argv[argv.index(flag) + 1] if flag in argv else default
    if len(argv) < 2:
        print(__doc__)
        return 2

    def show(t):
        sys.stdout.write(t)
        sys.stdout.flush()
    t = Terminal(argv[1], opt('--node', USER_NODE), show, opt('--home', None))
    typed = True
    try:
        t.request(opt('--user', 'pimos'), opt('--password', ''))
        started = False
        while not t.refused:
            for _ in t.wait(0.5, *([sys.stdin] if typed and t.asks() else [])):
                line = sys.stdin.readline()
                if not line:
                    return 0
                t.line(line.rstrip('\n'))
            t.turn()
            started |= bool(t.fep.windows)
            if started and not t.fep.windows and not t.fronts:
                return 0                # PIMOS closed the last window: logged out
        return 2
    except KeyboardInterrupt:
        return 130
    finally:
        t.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv))
