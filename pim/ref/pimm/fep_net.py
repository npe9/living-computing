#!/usr/bin/env python3
"""The FEP's network on real sockets of the host, 127.0.0.1 only (stages N1
to N3 of docs/gaps_plan_2026-12-27.md, "Networking"; docs/fep_services.md
2.7).  OURS, the bridge; what comes over it is PIMOS's own.

    class MyFep(NetFep, fep.Fep): pass
    dev.net = HostNet({5023: 0})        # PIMOS's port 5023 on a free host port

HostNet takes the place of fep_socket.Loopback: PIMOS's 801-812, 210, 111 and
60 (fep_socket.SocketService, the messages HELD) reach the host's sockets.

  - Only 127.0.0.1 is ever bound or connected to.  Any other address, and any
    name but `localhost`, is refused, {Id, 5} (OURS, on purpose).
  - PIMOS's port P is the host's port P, or what `ports` says: {P: H}, H = 0
    for any free one (`at(P)` tells which; the tests, side by side).
  - send_timeout, receive_timeout: 0 is none (READ, receive_timeout/2 @52f: 0
    is made `nil`), else seconds (INFERENCE, as psi/standin_tcpip).  A getb or
    accept past its time is {Id, 5} (READ for the getb: a status other than
    normal gives `abnormal`, @53e).  A send never waits here: what the host
    does not take at once is kept and sent later.
  - The caller's closed end: {Id, 10} once all is read, as fep_socket.py; a
    putb is still taken after it (TCP's half-closed connection) until the
    host refuses.
"""
import errno
import select
import socket
import time

import fep
import fep_socket

LOOPBACK = '127.0.0.1'
CHUNK = 65536
# PIMOS's TELNET (OURS, seconds): what a caller sends is given to PIMOS no
# sooner than this after PIMOS last sent it something.  The held
# telnet_session (tel_ses.kl1, its telnet_line's clause of 94/1/10) takes a
# line that comes before the login has asked for one as echoed, and is one
# question behind from then on, so that a password shows.  A host's `telnet`
# answers the greeting's options in microseconds; ICOT's callers were a
# network away (docs/network.md "Findings")
QUIET = {5023: 0.1}


class HostPeer(fep_socket.Peer):
    """A TCP connection of the host as fep_socket's other end"""

    def __init__(self, sock, at, quiet=0):
        sock.setblocking(False)
        self.quiet, self.after = quiet, time.monotonic() + quiet
        self.sock, self.out, self.broken = sock, b'', False
        self.host, self.port = tuple(int(x) for x in at[0].split('.')), at[1]

    def fileno(self):
        return self.sock.fileno()

    @property
    def refuses(self):
        return self.broken

    def received(self, data):
        self.out += data
        self.after = time.monotonic() + self.quiet
        self.push()
        return b''

    def early(self):
        """when what comes may be given to PIMOS, or None: now"""
        return self.after if time.monotonic() < self.after else None

    def push(self):
        """what PIMOS sent and the host has not taken yet"""
        while self.out and not self.broken:
            try:
                self.out = self.out[self.sock.send(self.out):]
            except (BlockingIOError, InterruptedError):
                return
            except OSError:
                self.broken, self.out = True, b''

    def idle(self):
        if self.hung_up or self.early():
            return b''
        try:
            got = self.sock.recv(CHUNK)
        except (BlockingIOError, InterruptedError):
            return b''
        except OSError:
            got, self.broken = b'', True
        self.hung_up = not got
        return got

    def close(self):
        self.closed = True
        if self.out and not self.broken:
            # what is left goes out before the end, at most a second (OURS)
            self.sock.settimeout(1)
            try:
                self.sock.sendall(self.out)
            except OSError:
                pass
        self.sock.close()


class HostNet:
    """fep_socket.Loopback's interface over the host's sockets"""

    def __init__(self, ports=None, quiet=QUIET):
        self.ports, self.quiet, self.bound = dict(ports or {}), quiet, {}

    def at(self, port):
        """the host's port PIMOS's port is, or None: nobody bound it"""
        s = self.bound.get(port)
        return s and s.getsockname()[1]

    def bind(self, host, port):
        if port in self.bound or host not in ((0, 0, 0, 0), fep_socket.LOCAL_HOST):
            return False
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((LOOPBACK, self.ports.get(port, port)))
        except (OSError, OverflowError):
            s.close()
            return False
        s.setblocking(False)
        self.bound[port] = s
        return True

    def listen(self, port, backlog):
        try:
            self.bound[port].listen(max(backlog, 1))
        except OSError:
            return False
        return True

    def unbind(self, port):
        s = self.bound.pop(port, None)
        if s is not None:
            s.close()

    def caller(self, port):
        try:
            return HostPeer(*self.bound[port].accept(), self.quiet.get(port, 0))
        except (BlockingIOError, InterruptedError):
            return None
        except OSError as e:
            if e.errno in (errno.ECONNABORTED, errno.EMFILE):
                return None
            raise

    def reach(self, host, port):
        if isinstance(host, bytes):
            host = {'localhost': fep_socket.LOCAL_HOST}.get(fep.unjis(host).lower())
        if host != fep_socket.LOCAL_HOST:
            return None
        at = self.at(port) or self.ports.get(port) or port
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5)
        try:
            s.connect((LOOPBACK, at))
        except (OSError, OverflowError):
            s.close()
            return None
        return HostPeer(s, (LOOPBACK, port))

    def close(self):
        for port in list(self.bound):
            self.unbind(port)


class NetFep(fep_socket.SocketService):
    """fep_socket's service, its other ends real; to put before fep.Fep.
    logins, a fep_remote.Logins: the tcpip login service too (N3); without
    it `tcpip` is refused, as by fep.py"""
    logins = None

    def string_io(self, dev, name, command, data):
        s = self.logins
        if s is not None and name == fep.SERVER:
            if command == 0 and fep.unjis(data) == 'tcpip':
                if not s.start():
                    return [fep.ABNORMAL]
                self.login_dev = dev
                return [fep.NORMAL, b'']
            if command == 1 and dev == getattr(self, 'login_dev', None):
                self.held[dev] = 'tcpip'
                return None             # a login lets it go (remote_event)
        if s is not None and name == fep.REPLIER and command in (1, 2):
            ident = int.from_bytes(data[:2], 'big')
            if command == 1:
                got = s.text(ident, data[2:])
                if got is not None:
                    return [fep.NORMAL, got]
            elif s.done(ident):
                return [fep.NORMAL, b'']
        return super().string_io(dev, name, command, data)

    def request(self, dev, msg):
        if self.logins is not None and self.logins.takes(dev, msg):
            return None                 # the answer comes from the user's node
        return super().request(dev, msg)

    def remote_event(self):
        """the logins' turn; True if PIMOS has a packet"""
        s = self.logins
        if s is None:
            return False
        got = s.turn()
        dev = getattr(self, 'login_dev', None)
        if s.waiting and self.held.get(dev) == 'tcpip':
            del self.held[dev]
            self.answer(dev, [fep.NORMAL, s.waiting.popleft()])
            got = True
        return got

    def clock(self):
        return time.monotonic()

    def timed(self, s):
        """when a held request's time is up, or None"""
        t = s.settings.get(fep_socket.RECEIVE_TIMEOUT, 0)
        return s.since + t if s.waiting is not None and t > 0 else None

    def socket_event(self):
        if self.remote_event():
            return True
        for s in self.socks().values():
            if isinstance(s.peer, HostPeer):
                s.peer.push()
        if super().socket_event():
            return True
        for dev, s in sorted(self.socks().items()):
            t = self.timed(s)
            if t is not None and self.clock() >= t:
                s.waiting = None
                self.answer(dev, [fep.ABNORMAL])
                return True
        return False

    def command(self, unit, lun, cdb, length, direction, data):
        # a RECEIVE while PIMOS is busy: what has come from outside
        if unit == self.UNIT and lun == self.RECEIVE_LUN and cdb[0] == fep.RECEIVE and not self.replies:
            self.socket_event()
        return super().command(unit, lun, cdb, length, direction, data)

    # -- for whoever drives the machine
    def watched(self):
        """(sockets to read, sockets to write, the next time-out or None):
        what the FEP waits for outside"""
        r, w, due = [], [], None
        if self.logins is not None:
            r, w = self.logins.socks()
        for s in list(self.socks().values()):
            if isinstance(s.peer, HostPeer):
                if s.peer.out and not s.peer.broken:
                    w.append(s.peer.sock)
                early = s.peer.early()
                if s.waiting is not None and early:
                    due = early if due is None else min(due, early)
                elif s.waiting is not None and not s.peer.hung_up:
                    r.append(s.peer.sock)
            elif s.waiting is not None and s.address and s.address[1] in self.net.bound:
                r.append(self.net.bound[s.address[1]])
            t = self.timed(s)
            if t is not None:
                due = t if due is None else min(due, t)
        return r, w, due

    def wait(self, seconds=None, *others):
        """sleep until something outside has come for the FEP, one of
        OTHERS can be read, or SECONDS have passed.  -> (the FEP has
        something, the others that can be read)"""
        r, w, due = self.watched()
        if due is not None:
            left = max(due - self.clock(), 0)
            seconds = left if seconds is None else min(left, seconds)
        try:
            a, b, _ = select.select(r + list(others), w, [], seconds)
        except (OSError, ValueError):       # one was closed meanwhile
            return True, []
        mine = [x for x in a if x in others]
        return len(a) > len(mine) or bool(b) or (due is not None and self.clock() >= due), mine


# -- PIMOS's own files for its network -----------------------------------------
# The held pimos.conf has two forms of its login line, one after the other:
# line 44, commented out, with ICOT's telnet(5023), and line 45, in force.
# With the network on line 44 is the one in force (OURS, the `%` moved; the
# text of both lines HELD).
TELNET_PORT, LOGIN_PORT = 5023, 2010        # HELD: pimos.conf 44; e-network.tex 47
# pimos:pimos.telnet, who may come by TELNET, is in no archive.  Its form is
# HELD (server/login/login/tlogin.kl1 io_node_check2/7, io_node_check3/4):
# user(UN, [ionode(IPAddress, IONode, SIMPOS user, Directory)]).  Every user
# of the held pimos.logins from the host itself, the I/O node this FEP (0,
# an integer: tlogin.kl1 292-299), the SIMPOS user pmpsi (fep.LOGIN's): OURS
TELNET_USERS = ('super_pimos', 'shutdown', 'pimos', 'pmpsi', 'me', 'kiyo')
HOME = '>sys>user>pmpsi'


def telnet_file(users=TELNET_USERS):
    return ''.join('user("%s",[ionode({127,0,0,1},0,"pmpsi","%s")]).\n' % (u, HOME) for u in users)


def files(open_file):
    """OPEN_FILE (longrun_ipl.kernel_file) with the two files above"""
    def served(path):
        name = fep.unjis(path)
        if name == 'pimos:pimos.telnet':
            return fep.jis(telnet_file())
        raw = open_file(path)
        if name != 'pimos:pimos.conf':
            return raw
        return b'\x00\x0a'.join(conf_line(fep.unjis(x), x) for x in raw.split(b'\x00\x0a'))
    return served


def conf_line(text, raw):
    if text.startswith('%system(') and 'telnet(%d)' % TELNET_PORT in text:
        return raw[2:]
    if text.startswith('system(') and 'tcpip' in text:
        return fep.jis('%') + raw
    return raw
