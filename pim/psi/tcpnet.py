#!/usr/bin/env python3
"""The transport under SIMPOS's TCP/IP tools (docs/simpos/tcpip.md,
2026-12-27).  OURS: real host TCP and UDP sockets, bound to 127.0.0.1 only.

A PSI has an IP address and port numbers of its own (>sys>tcpip>host.dat and
net_config.dat).  Several PSIs share one host here, so a PSI's address and
port are not the host's: each bound port gets a free host port, published as
a small file in the net's directory, where the others look it up:

    DIR/tcp.IP.PORT, DIR/udp.IP.PORT    the host port of a PSI's port
    DIR/from.tcp.HOSTPORT               the PSI address that connects from it

A machine on the Ethernet that is not a PSI is a service of this host, given
with expose().  Nothing else is ever connected to: a name with no file is
refused (`econnrefused`), but the host itself, 127.0.0.1, which a program of
the host names itself by.

    python3 -I psi/tcpnet.py DIR            the ports published in DIR
    python3 -I psi/tcpnet.py DIR expose IP PORT HOSTPORT
"""
import errno
import os
import select
import socket
import sys
import time

LOOPBACK = '127.0.0.1'
FAMILY = b'\x02\x00'            # HELD: pimfep##net_spawn_user's "@0200..."


def address(ip, port):
    """An address as SIMPOS's programs write one, 16 bytes: the family, the
    port, low byte first (HELD: xrmonitor.esp make_client_socket, elements 2
    and 3), the IP address, its last number first (HELD: what
    pimfep##net_spawn_user server_name/3 makes of 192.0.2.108 is
    "@0200D0076C0200C0...", psi/test_tcpip.py)."""
    return FAMILY + bytes((port & 255, port >> 8)) + bytes(int(x) for x in reversed(ip.split('.'))) + bytes(8)


def ip_port(a):
    return '.'.join(str(x) for x in reversed(a[4:8])), a[2] | a[3] << 8


class Net:
    """One PSI's sockets.  An operation gives (status, value); the statuses
    are `normal`, `would_block` (the caller waits, see wait()) and the
    system's own error names in small letters (INFERENCE: `so_reuseaddr`,
    HELD, is one of the same C names)."""

    def __init__(self, directory, ip):
        self.dir, self.ip = directory, ip
        os.makedirs(directory, exist_ok=True)
        self.socks, self.bound, self.waits, self.files = {}, {}, [], []
        self.last, self.log, self.pending = 0, [], {}

    # -- the published ports
    def path(self, *parts):
        return os.path.join(self.dir, '.'.join(str(p) for p in parts))

    def publish(self, path, text):
        tmp = '%s.new%d' % (path, id(self))
        with open(tmp, 'w') as f:
            f.write(text)
        os.replace(tmp, path)
        self.files.append(path)

    def lookup(self, kind, ip, port):
        if ip == LOOPBACK:
            return ip, port
        try:
            with open(self.path(kind, ip, port)) as f:
                return LOOPBACK, int(f.read())
        except FileNotFoundError:
            return None

    def peer(self, kind, hostport):
        """the PSI address of a caller; a host program has none"""
        try:
            with open(self.path('from', kind, hostport)) as f:
                ip, port = f.read().split()
            return address(ip, int(port))
        except FileNotFoundError:
            return address(LOOPBACK, hostport)

    # -- the operations
    def new(self, s, kind):
        s.setblocking(False)
        self.last += 1
        self.socks[self.last] = (s, kind)
        return self.last

    def run(self, op, *a):
        try:
            got = getattr(self, 'op_' + op)(*a)
        except (BlockingIOError, InterruptedError):
            return 'would_block', None
        except KeyError:
            return 'enotsock', None
        except OSError as e:
            got = errno.errorcode.get(e.errno, 'EIO').lower(), None
        self.log.append((op, got[0]) + tuple(x for x in a if isinstance(x, int)))
        return got

    def op_socket(self, kind):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM if kind == 'tcp' else socket.SOCK_DGRAM)
        return 'normal', self.new(s, kind)

    def op_bind(self, n, a):
        s, kind = self.socks[n]
        ip, port = ip_port(a)
        if ip == '0.0.0.0':
            ip = self.ip
        if ip != self.ip:
            return 'eaddrnotavail', None
        if port == 0:                   # any free port
            self.last += 1
            port = 40000 + self.last
        old = self.lookup(kind, ip, port)
        if old and not self.stale(kind, old):
            return 'eaddrinuse', None
        s.bind((LOOPBACK, 0))
        hostport = s.getsockname()[1]
        if kind == 'udp':
            self.publish(self.path('udp', ip, port), str(hostport))
            self.publish(self.path('from', 'udp', hostport), '%s %d' % (ip, port))
        self.bound[n] = (ip, port)
        return 'normal', address(ip, port)

    def op_socket_name(self, n):
        return 'normal', address(*self.bound[n])

    @staticmethod
    def stale(kind, at):
        """a file left by a PSI that has gone"""
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM if kind == 'tcp' else socket.SOCK_DGRAM)
        try:
            s.bind(at)
            return True
        except OSError:
            return False
        finally:
            s.close()

    def op_listen(self, n, backlog):
        s, _ = self.socks[n]
        s.listen(max(1, backlog))
        self.publish(self.path('tcp', *self.bound[n]), str(s.getsockname()[1]))
        return 'normal', None

    def op_connect(self, n, a):
        s, kind = self.socks[n]
        at = self.lookup(kind, *ip_port(a))
        if at is None:
            return 'econnrefused', None
        if n not in self.bound:
            self.op_bind(n, address(self.ip, 0))
        me = self.path('from', kind, s.getsockname()[1])
        self.publish(me, '%s %d' % self.bound[n])
        s.settimeout(10)
        try:
            s.connect(at)
        except TimeoutError:
            return 'etimedout', None
        finally:
            s.setblocking(False)
        return 'normal', None

    def op_accept(self, n):
        s, at = self.socks[n][0].accept()
        return 'normal', (self.new(s, 'tcp'), self.peer('tcp', at[1]))

    def op_send(self, n, data):
        return 'normal', self.socks[n][0].send(data)

    def op_receive(self, n, size):
        """no bytes at the end of the data, as C's"""
        if self.pending.get(n):
            data = bytes(self.pending[n][:size])
            del self.pending[n][:size]
            return 'normal', data
        return 'normal', self.socks[n][0].recv(size)

    def more(self, n):
        """what has come, kept; False at the end of the data"""
        data = self.socks[n][0].recv(65536)
        self.pending.setdefault(n, bytearray()).extend(data)
        return bool(data)

    def op_receive_line(self, n):
        """the next line, without its CR LF; `closed` at the end"""
        while b'\n' not in self.pending.get(n, b''):
            if not self.more(n):
                return 'closed', None
        line, _, rest = bytes(self.pending[n]).partition(b'\n')
        self.pending[n] = bytearray(rest)
        return 'normal', line.rstrip(b'\r')

    def op_receive_all(self, n):
        while self.more(n):
            pass
        return 'normal', bytes(self.pending.pop(n))

    def op_receive_record(self, n):
        """a record of Sun RPC on TCP (RFC 1057 10): fragments, each after four
        bytes, its length with the top bit set on the last"""
        while True:
            data, i, out = bytes(self.pending.get(n, b'')), 0, b''
            while len(data) >= i + 4:
                size = int.from_bytes(data[i:i + 4], 'big')
                end = i + 4 + (size & 0x7fffffff)
                if len(data) < end:
                    break
                out, i = out + data[i + 4:end], end
                if size >> 31:
                    self.pending[n] = bytearray(data[i:])
                    return 'normal', out
            if not self.more(n):
                return 'closed', None

    def op_outside(self, n, caller):
        """port N as the other end of CALLER is told it (RFC 959's
        h1,h2,h3,h4,p1,p2): a PSI's own address, or, to a program of the
        host, the host's"""
        ip, port = ip_port(self.peer('tcp', self.socks[caller][0].getpeername()[1]))
        ip, port = self.socks[n][0].getsockname() if ip == LOOPBACK else self.bound[n]
        return 'normal', ','.join(ip.split('.') + [str(port >> 8), str(port & 255)])

    def op_send_to(self, n, data, a):
        at = self.lookup('udp', *ip_port(a))
        if at is None:
            return 'econnrefused', None
        return 'normal', self.socks[n][0].sendto(data, at)

    def op_receive_from(self, n):
        data, at = self.socks[n][0].recvfrom(65536)
        return 'normal', (data, self.peer('udp', at[1]))

    def op_shut_down(self, n):
        self.socks[n][0].shutdown(socket.SHUT_WR)
        return 'normal', None

    def op_close(self, n):
        s, kind = self.socks.pop(n)
        self.pending.pop(n, None)
        at = self.bound.pop(n, None)
        if at:
            self.forget(kind, at, s)
        s.close()
        self.waits = [w for w in self.waits if w[0] != n]
        return 'normal', None

    def forget(self, kind, at, s):
        p, port = self.path(kind, *at), str(s.getsockname()[1])
        if self.lookup(kind, *at) == (LOOPBACK, int(port)):
            os.remove(p)

    def close(self):
        for n in list(self.socks):
            self.run('close', n)
        for p in self.files:
            if os.path.basename(p).startswith('from.') and os.path.exists(p):
                os.remove(p)

    # -- waiting: kl0's idle hook asks what has become ready
    def wait(self, n, way, seconds, stream, event='ready'):
        """STREAM gets EVENT when socket N can be read (WAY `read`) or
        written, `time_out` after SECONDS (0: no limit).  N 0: the time only"""
        self.waits.append((n, way, time.monotonic() + seconds if seconds else None, stream, event))

    def ready(self, seconds):
        """[(stream, its event or 'time_out')], after at most SECONDS"""
        now = time.monotonic()
        ends = [w[2] for w in self.waits if w[2]]
        if ends:
            seconds = max(0, min([seconds] + [e - now for e in ends]))
        r, s = ([self.socks[w[0]][0] for w in self.waits if w[1] == way] for way in ('read', 'write'))
        if not self.waits:
            time.sleep(seconds)
            return []
        r, s, _ = select.select(r, s, [], seconds)
        out, left, now = [], [], time.monotonic()
        for w in self.waits:
            k = w[0] and self.socks[w[0]][0]
            if k and k in (r if w[1] == 'read' else s):
                out.append((w[3], w[4]))
            elif w[2] and now >= w[2]:
                out.append((w[3], 'time_out'))
            else:
                left.append(w)
        self.waits = left
        return out


def expose(directory, ip, port, hostport):
    """a service of this host as PORT of the machine IP"""
    n = Net(directory, ip)
    n.publish(n.path('tcp', ip, port), str(hostport))


def main(argv):
    if len(argv) == 6 and argv[2] == 'expose':
        expose(argv[1], argv[3], int(argv[4]), int(argv[5]))
    elif len(argv) == 2:
        for f in sorted(os.listdir(argv[1])):
            with open(os.path.join(argv[1], f)) as h:
                print(f, h.read())
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
