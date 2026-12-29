#!/usr/bin/env python3
"""The FEP's socket service (docs/fep_services.md section 2.7: commands
801-806 and 810-812, with 210, 111, 112, 70 and 110's close on a socket), for
an application of PIMOS that talks TCP/IP.  OURS, a stand-in for the held
PSI class pimfep##pimos_tcpip_socket (section 6.2) and for SIMPOS's TCP/IP.

NO REAL NETWORK here.  The other ends are `Peer` objects of this process: a
Loopback holds, for each port, the peers that will call it, and a peer that
PIMOS may call.  Nothing here opens a host socket: fep_net.py does, whose
HostNet takes the Loopback's place.

`SocketService` is a mix-in to put before fep.Fep or a subclass of it:

    class MyFep(SocketService, fep.Fep): pass
    dev.net = Loopback(); dev.net.call(5678, peer)

What is HELD and what is ours:
  - the messages and their replies: HELD (bios/fep_module/soc_dvc.kl1; the
    reply values server/fep/socket/soc_dvc.kl1 send_message/8 names);
  - the address: HELD (soc_dvc.kl1 socket_address_vector_to_string/2), 16
    bytes: 2, 0, the port low byte first, the four address bytes last first;
  - after an accept is answered PIMOS sends 801 with the id it gave the new
    socket, and only then uses it: HELD (bios/fep_module/soc_dvc.kl1
    wait_accept/10; the service answers {Id, 1});
  - a getb or accept with nothing for it is held, and answered {Id, 6} when
    PIMOS aborts it: HELD-SOURCE (section 6.7);
  - a getb gives what has arrived, at most what was asked: INFERENCE (a
    stream socket; the caller's own loop, qifServer.kl1 readline_sub/4,
    reads until a chunk ends in a newline, so it expects parts);
  - a string of odd length goes with a zero byte more, its size not counting
    it: READ (pimfep##pimos_tcpip_socket reply_message/3 @53e, add_a_byte/4
    @5c9; PIMOS makes 16-bit elements of it);
  - after the peer has closed and all is read, {Id, 10} fep#disconnected, and
    a putb to it the same: INFERENCE (pimos.vmac names no other status for it);
  - a refused connect is {Id, 5}, a second listener on a port {Id, 5}:
    INFERENCE;
  - options and time-outs are kept and have no effect (nothing times out):
    OURS."""
import struct

import fep

CREATE_SOCKET, BIND, LISTEN, ACCEPT, CONNECT = 801, 802, 803, 804, 805
SET_SOCKET_OPTION, SEND_TIMEOUT, RECEIVE_TIMEOUT, CONNECT_HOSTNAME = 806, 810, 811, 812
OPTIONS = (807, 808, 809)               # fep#so_debug, so_reuseaddr, so_keepalive
DISCONNECTED = 10                       # fep#disconnected (pimos.vmac:144)
LOCAL_HOST = (127, 0, 0, 1)


def address(host, port):
    """the 16 bytes PIMOS makes of {{A,B,C,D},Port} (soc_dvc.kl1)"""
    return bytes([2, 0, port & 255, port >> 8]) + bytes(reversed(host)) + bytes(8)


def parse_address(b):
    """-> ((A, B, C, D), Port), soc_dvc.kl1 socket_address_string_to_vector/2"""
    if len(b) != 16 or b[:2] != b'\2\0':
        raise fep.FepError('socket address %s' % b.hex())
    return tuple(reversed(b[4:8])), b[3] << 8 | b[2]


class Peer:
    """The other end of one connection; a subclass is a client or a server.
    opened(), received(data) and idle() return the bytes to send to PIMOS
    (b'' for none); idle() is asked when PIMOS has nothing left to do, None:
    nothing more to say now.  closed is set when PIMOS closes; the peer sets
    hung_up to close its own end."""
    host, port = LOCAL_HOST, 1024
    closed = hung_up = False

    def opened(self):
        return b''

    def received(self, data):
        return b''

    def idle(self):
        return None

    @property
    def refuses(self):
        """a putb to it is answered fep#disconnected"""
        return self.hung_up

    def close(self):
        """PIMOS has closed the socket"""
        self.closed = True


class Loopback:
    """the network of this process: {port: [peers that will call PIMOS]} and
    {port: function -> the Peer PIMOS reaches by calling out}"""

    def __init__(self):
        self.callers, self.services = {}, {}

    def call(self, port, peer):
        self.callers.setdefault(port, []).append(peer)

    # what the service asks of its network (fep_net.HostNet: real sockets)
    def bind(self, host, port):
        """False: the address is taken"""
        return True

    def listen(self, port, backlog):
        return True

    def unbind(self, port):
        pass

    def caller(self, port):
        """the next Peer that has called the port, or None"""
        calls = self.callers.get(port)
        return calls.pop(0) if calls else None

    def reach(self, host, port):
        """the Peer at an address (four numbers, or a name's JIS bytes), or
        None: refused"""
        make = self.services.get(port)
        return make and make()


class Socket:
    def __init__(self):
        self.address, self.backlog, self.peer, self.inbox = None, None, None, b''
        self.waiting = None             # ('getb', size) or ('accept', new id): a held request
        self.settings = {}
        self.since = 0                  # when the held request came (clock())
        self.claimed = True             # False: accepted, 801 on its id not yet come


class SocketService:
    """fep.Fep's requests on a socket device"""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.net = Loopback()

    def socks(self):
        return self.__dict__.setdefault('sockets', {})  # device id -> Socket

    def known(self, dev):
        return dev in self.socks() or super().known(dev)

    def request(self, dev, msg):
        s = self.socks().get(dev)
        if s is not None:
            return self.socket_request(dev, s, msg)
        if msg[0] != CREATE_SOCKET:
            return super().request(dev, msg)
        if len(msg) != 4 or self.known(dev):
            raise fep.FepError('device %d: create_socket %r' % (dev, msg))
        self.socks()[dev] = Socket()
        return [fep.NORMAL]

    def socket_request(self, dev, s, msg):
        cmd, n = msg[0], len(msg)
        if cmd == CREATE_SOCKET and n == 4 and not s.claimed:
            s.claimed = True            # wait_accept/10: the accepted one's own create
            return [fep.NORMAL]
        if cmd == fep.ABORT and n == 1:
            # no reply to the 70 itself (section 6.7)
            if s.waiting is None:
                return None
            s.waiting = None
            return [fep.ABORTED]
        if s.waiting is not None and cmd != fep.CLOSE:
            raise fep.FepError('socket %d: %r while %r is held' % (dev, msg, s.waiting))
        if cmd == fep.CLOSE and n == 1:
            del self.socks()[dev]
            if s.peer is not None:
                s.peer.close()
            elif s.address is not None:
                self.net.unbind(s.address[1])
            return [fep.NORMAL]
        if cmd == BIND and n == 2:
            at = parse_address(msg[1])
            if any(o.address and o.address[1] == at[1] and o.backlog is not None
                   for o in self.socks().values()) or not self.net.bind(*at):
                return [fep.ABNORMAL]
            s.address = at
            return [fep.NORMAL]
        if cmd == LISTEN and n == 2 and s.address:
            if not self.net.listen(s.address[1], msg[1]):
                return [fep.ABNORMAL]
            s.backlog = msg[1]
            return [fep.NORMAL]
        if cmd == SET_SOCKET_OPTION and 2 <= n <= 4 and all(o in OPTIONS for o in msg[1:]):
            s.settings.update((o, 1) for o in msg[1:])
            return [fep.NORMAL]
        if cmd in (SEND_TIMEOUT, RECEIVE_TIMEOUT) and n == 2:
            s.settings[cmd] = msg[1]
            return [fep.NORMAL]
        if cmd == ACCEPT and n == 2 and s.backlog is not None:
            s.waiting, s.since = ('accept', msg[1]), self.clock()
            return None                 # a caller is let in by idle()
        if cmd == CONNECT and n == 2 and s.peer is None:
            return self.connect(s, *parse_address(msg[1]))
        if cmd == CONNECT_HOSTNAME and n == 3 and s.peer is None:
            return self.connect(s, msg[2], msg[1])
        if cmd == fep.FLUSH and n == 1:
            return [fep.NORMAL]
        if s.peer is not None and cmd == fep.PUTB and n == 3:
            if s.peer.refuses:
                return [DISCONNECTED]
            s.inbox += s.peer.received(msg[1][:msg[2]])
            return [fep.NORMAL]
        if s.peer is not None and cmd == fep.GETB and n == 2 and msg[1] > 0:
            got = self.read(s, msg[1])
            if got is None:
                s.waiting, s.since = ('getb', msg[1]), self.clock()
            return got
        raise fep.FepError('socket %d: request %r' % (dev, msg))

    def clock(self):
        """seconds, for the time-outs; 0 here: nothing times out"""
        return 0

    def connect(self, s, host, port):
        s.peer = self.net.reach(host, port)
        if s.peer is None:
            return [fep.ABNORMAL]
        s.inbox = s.peer.opened()
        return [fep.NORMAL]

    def read(self, s, size):
        """getb's reply, or None: nothing has arrived"""
        if s.inbox:
            got, s.inbox = s.inbox[:size], s.inbox[size:]
            return [fep.NORMAL, got + bytes(len(got) % 2), len(got)]
        return [DISCONNECTED] if s.peer.hung_up else None

    def socket_event(self):
        """one thing the other ends do, when PIMOS waits for one: a caller
        let in, or a peer's next words; True if a reply was queued"""
        for dev, s in sorted(self.socks().items()):
            if s.waiting is None:
                continue
            what, arg = s.waiting
            if what == 'accept':
                peer = self.net.caller(s.address[1])
                if peer is None:
                    continue
                s.waiting, new = None, Socket()
                new.peer, new.claimed = peer, False
                self.socks()[arg] = new
                new.inbox = new.peer.opened()
                self.answer(dev, [fep.NORMAL, address(new.peer.host, new.peer.port)])
                return True
            got = self.read(s, arg)
            if got is None:
                s.inbox += s.peer.idle() or b''
                got = self.read(s, arg)
            if got is not None:
                s.waiting = None
                self.answer(dev, got)
                return True
        return False

    def idle(self):
        return self.socket_event() or super().idle()


class ScriptedSockets(SocketService):
    """The far side from Fep.script, for the tapes (record_fep.py) and the
    Bluespec emulator (bsv/PimmFepEmu.bsv), OURS.  An event waits, as a
    `getl` does, until a socket holds the request it answers, the lowest
    device first:
        ('call', ((A,B,C,D), Port))   a caller, for an accept
        ('data', bytes)               what comes, for a getb: all of it, so
                                      not more than was asked for (FepError)
        ('gone', None)                the other end closed, for a getb"""
    KINDS = {'call': 'accept', 'data': 'getb', 'gone': 'getb'}

    def idle(self):
        kind, what = self.script[0] if self.script else (None, None)
        if kind not in self.KINDS:
            return super().idle()
        for dev, s in sorted(self.socks().items()):
            if s.waiting is None or s.waiting[0] != self.KINDS[kind]:
                continue
            if kind == 'call':
                peer = Peer()
                peer.host, peer.port = what
                self.net.call(s.address[1], peer)
            elif kind == 'data':
                if len(what) > s.waiting[1]:
                    raise fep.FepError('socket %d: %d bytes for a getb of %d' % (dev, len(what), s.waiting[1]))
                s.inbox += what
            else:
                s.peer.hung_up = True
            self.script.pop(0)
            return self.socket_event()
        return False


def self_test():
    """the service against the messages PIMOS's soc_dvc.kl1 sends"""
    class Echo(Peer):
        def __init__(self):
            self.todo, self.heard = [b'hello\n'], b''

        def received(self, data):
            self.heard += data
            return data.upper()

        def idle(self):
            return self.todo.pop(0) if self.todo else None

    class F(SocketService, fep.Fep):
        pass
    f = F(lambda p: None)
    f.script = []
    done = []

    def ask(dev, msg):
        f.packet(struct.pack('>ii', dev, 0) + fep.pack_message(msg))
        return take()

    def take():
        if not f.replies:
            return None
        p = f.replies.pop(0)
        return [struct.unpack('>i', p[:4])[0]] + fep.unpack_message(p[8:])

    def check(what, got, want):
        done.append((what, got == want))
        if got != want:
            print('%s: %r, expected %r' % (what, got, want))
    nil = b''
    check('create', ask(5, [801, nil, nil, nil]), [5, 1])
    check('address', address((10, 1, 2, 3), 5678).hex(), '02002e160302010a' + '00' * 8)
    check('address back', parse_address(address((10, 1, 2, 3), 5678)), ((10, 1, 2, 3), 5678))
    check('bind', ask(5, [802, address((0, 0, 0, 0), 5678)]), [5, 1])
    check('listen', ask(5, [803, 5]), [5, 1])
    check('option', ask(5, [806, 808]), [5, 1])
    check('timeout', ask(5, [811, 0]), [5, 1])
    ask(6, [801, nil, nil, nil])
    check('bind to a port in use', ask(6, [802, address((0, 0, 0, 0), 5678)]), [6, 5])
    check('accept waits', ask(5, [804, 9]), None)
    check('no caller', f.idle(), False)
    e = Echo()
    f.net.call(5678, e)
    check('a caller', (f.idle(), take()), (True, [5, 1, address(LOCAL_HOST, 1024)]))
    check('the new socket claimed', ask(9, [801, nil, nil, nil]), [9, 1])
    check('getb waits', ask(9, [210, 4]), None)
    check('the first part', (f.idle(), take()), (True, [9, 1, b'hell', 4]))
    check('the rest at once', ask(9, [210, 1460]), [9, 1, b'o\n', 2])
    check('putb', ask(9, [111, b'abc\0', 3]), [9, 1])
    check('what the peer heard', e.heard, b'abc')
    check('its answer', ask(9, [210, 1460]), [9, 1, b'ABC\0', 3])
    check('getb waits again', ask(9, [210, 1460]), None)
    check('aborted', ask(9, [70]), [9, 6])
    check('an abort of nothing', ask(9, [70]), None)
    e.hung_up = True
    check('the peer gone', ask(9, [210, 1460]), [9, 10])
    check('putb to it', ask(9, [111, b'x\0\0\0', 1]), [9, 10])
    check('close', (ask(9, [fep.CLOSE]), e.closed), ([9, 1], True))
    check('connect refused', ask(6, [805, address((1, 2, 3, 4), 7)]), [6, 5])
    f.net.services[7] = Echo
    check('connect', ask(6, [812, 7, fep.jis('host')]), [6, 1])

    class G(ScriptedSockets, fep.Fep):
        pass
    f = G(lambda p: None)
    f.script = [('call', ((127, 0, 0, 1), 1025)), ('data', b'ab'), ('data', b'c'), ('gone', None)]
    check('nothing holds an accept', f.idle(), False)
    for m in ([801, nil, nil, nil], [802, address((0, 0, 0, 0), 23)], [803, 5], [804, 8]):
        ask(7, m)
    check('a scripted caller', (f.idle(), take()), (True, [7, 1, address((127, 0, 0, 1), 1025)]))
    check('its data waits for a getb', f.idle(), False)
    ask(8, [801, nil, nil, nil])
    got = []
    for _ in range(3):
        ask(8, [210, 1024])
        got.append((f.idle(), take()))
    check('scripted data', got, [(True, [8, 1, b'ab', 2]), (True, [8, 1, b'c\0', 1]), (True, [8, 10])])
    bad = [w for w, ok in done if not ok]
    print('fep_socket: %d checks, %d fail%s' % (len(done), len(bad), ': ' + ', '.join(bad) if bad else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    import sys
    sys.exit(self_test())
