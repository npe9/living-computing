#!/usr/bin/env python3
"""The FEP's network without PIMOS (docs/network.md): fep_net.py's sockets on
real ones of the host, and fep_remote.py's login service against its own
terminal and against raw bytes.  127.0.0.1 only; free ports; seconds.

    python3 ref/pimm/test_fep_net.py

With PIMOS: ref/native/shell_check.py cases sockets, telnet, rlogin; with
SIMPOS's held ends: psi/test_tcplogin.py.

INJECTIONS (tools/injections/fep_net.json)
"""
import os
import socket
import struct
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', '..', 'asm'))
import fep  # noqa: E402
import fep_multi  # noqa: E402
import fep_net  # noqa: E402
import fep_remote as R  # noqa: E402
import fep_socket as FS  # noqa: E402
import tcpnet  # noqa: E402

ANY = (0, 0, 0, 0)


class NetFep(fep_net.NetFep, fep.Fep):
    pass


class NetNode(fep_net.NetFep, fep_multi.Node):
    """demo.py's FEP with --net and --node both"""


class Base(unittest.TestCase):
    def fep(self, ports=None, directory=None, make=NetFep):
        f = make(lambda p: None)
        f.script = []
        f.net = fep_net.HostNet(ports or {23: 0, 24: 0})
        self.addCleanup(f.net.close)
        self.addCleanup(lambda: [s.peer.close() for s in f.socks().values() if s.peer])
        if directory:
            f.logins = R.Logins(f, directory)
            self.addCleanup(f.logins.close)
        return f

    def put(self, f, dev, *msg):
        f.packet(R.packet(dev, *msg))

    def take(self, f, seconds=5):
        """the next reply, what is outside served meanwhile; None: none came"""
        end = time.monotonic() + seconds
        while not f.replies:
            left = end - time.monotonic()
            if left <= 0:
                return None
            f.wait(min(left, 0.05))
            f.idle()
        raw = f.replies.pop(0)
        return [struct.unpack('>i', raw[:4])[0]] + fep.unpack_message(raw[8:])

    def ask(self, f, dev, *msg):
        self.put(f, dev, *msg)
        return self.take(f)


class Sockets(Base):
    def listener(self, f, port=23, dev=5):
        for m in ([801, b'', b'', b''], [802, FS.address(ANY, port)], [803, 5]):
            self.assertEqual(self.ask(f, dev, *m), [dev, 1])

    def caller(self, f, port=23):
        c = socket.create_connection(('127.0.0.1', f.net.at(port)), 5)
        self.addCleanup(c.close)
        return c

    def connected(self, f):
        self.listener(f)
        self.put(f, 5, 804, 9)
        c = self.caller(f)
        self.take(f)
        self.assertEqual(self.ask(f, 9, 801, b'', b'', b''), [9, 1])
        return c

    def test_loopback_only(self):
        f = self.fep()
        self.listener(f)
        self.assertEqual(f.net.bound[23].getsockname()[0], '127.0.0.1')
        self.ask(f, 6, 801, b'', b'', b'')
        self.assertEqual(self.ask(f, 6, 802, FS.address((10, 0, 0, 1), 24)), [6, 5])
        self.assertEqual(self.ask(f, 6, 805, FS.address((10, 0, 0, 1), 80)), [6, 5])
        self.assertEqual(self.ask(f, 6, 812, 80, fep.jis('example')), [6, 5])

    def test_accept(self):
        f = self.fep()
        self.listener(f)
        self.put(f, 5, 804, 9)
        self.assertIsNone(self.take(f, 0.1))
        c = self.caller(f)
        self.assertEqual(self.take(f), [5, 1, FS.address((127, 0, 0, 1), c.getsockname()[1])])

    def test_bytes(self):
        f = self.fep()
        c = self.connected(f)
        self.put(f, 9, 210, 4)
        self.assertIsNone(self.take(f, 0.1))
        c.sendall(b'hello')
        self.assertEqual(self.take(f), [9, 1, b'hell', 4])
        self.assertEqual(self.ask(f, 9, 210, 1024), [9, 1, b'o\0', 1])
        self.assertEqual(self.ask(f, 9, 111, b'abc\0', 3), [9, 1])
        self.assertEqual(c.recv(99), b'abc')

    def test_closed_by_caller(self):
        f = self.fep()
        c = self.connected(f)
        c.sendall(b'ab')
        c.shutdown(socket.SHUT_WR)
        self.assertEqual(self.ask(f, 9, 210, 1024), [9, 1, b'ab', 2])
        self.assertEqual(self.ask(f, 9, 210, 1024), [9, 10])
        # half closed: it still hears PIMOS
        self.assertEqual(self.ask(f, 9, 111, b'yes\0', 3), [9, 1])
        self.assertEqual(c.recv(99), b'yes')

    def test_closed_by_pimos(self):
        f = self.fep()
        c = self.connected(f)
        self.ask(f, 9, 111, b'bye\0', 3)
        self.assertEqual(self.ask(f, 9, 60), [9, 1])
        self.assertEqual((c.recv(99), c.recv(99)), (b'bye', b''))

    def test_slow_caller(self):
        """more than the host takes at once: kept, in order, all of it"""
        f = self.fep()
        c = self.connected(f)
        chunk = bytes(range(256)) * 60
        for k in range(300):
            self.assertEqual(self.ask(f, 9, 111, bytes([k & 255]) + chunk[1:], len(chunk)), [9, 1])
        self.assertTrue(f.socks()[9].peer.out)
        got, end = b'', time.monotonic() + 20
        c.settimeout(0.01)
        while len(got) < 300 * len(chunk) and time.monotonic() < end:
            f.idle()
            try:
                got += c.recv(1 << 20)
            except socket.timeout:
                pass
        self.assertEqual([got[k * len(chunk)] for k in range(300)], [k & 255 for k in range(300)])

    def test_port_in_use(self):
        f = self.fep()
        self.listener(f)
        self.ask(f, 6, 801, b'', b'', b'')
        self.assertEqual(self.ask(f, 6, 802, FS.address(ANY, 23)), [6, 5])
        g = self.fep({23: f.net.at(23)})        # another program of the host has it
        self.ask(g, 5, 801, b'', b'', b'')
        self.assertEqual(self.ask(g, 5, 802, FS.address(ANY, 23)), [5, 5])
        self.assertEqual(self.ask(f, 5, 60), [5, 1])
        self.assertEqual(self.ask(f, 6, 802, FS.address(ANY, 23)), [6, 1])

    def test_connect(self):
        s = socket.create_server(('127.0.0.1', 0))
        self.addCleanup(s.close)
        f = self.fep({80: s.getsockname()[1]})
        for dev, msg in ((6, [805, FS.address((127, 0, 0, 1), 80)]), (7, [812, 80, fep.jis('localhost')])):
            self.ask(f, dev, 801, b'', b'', b'')
            self.assertEqual(self.ask(f, dev, *msg), [dev, 1])
            c, _ = s.accept()
            self.ask(f, dev, 111, b'hi', 2)
            self.assertEqual(c.recv(9), b'hi')
            c.close()
        # another machine's address is refused though this host has the port
        self.ask(f, 9, 801, b'', b'', b'')
        for msg in ([805, FS.address((10, 0, 0, 1), 80)], [812, 80, fep.jis('example')]):
            self.assertEqual(self.ask(f, 9, *msg), [9, 5])
        s.close()
        self.ask(f, 8, 801, b'', b'', b'')
        self.assertEqual(self.ask(f, 8, 805, FS.address((127, 0, 0, 1), 80)), [8, 5])

    def test_time_out(self):
        f = self.fep()
        self.listener(f)
        self.ask(f, 5, 811, 1)
        t = time.monotonic()
        self.assertEqual(self.ask(f, 5, 804, 9), [5, 5])
        self.assertGreater(time.monotonic() - t, 0.9)
        self.ask(f, 5, 811, 0)
        self.put(f, 5, 804, 9)
        self.assertIsNone(self.take(f, 1.2))

    def test_quiet(self):
        """TELNET's caller is heard a tenth of a second after PIMOS last spoke"""
        f = self.fep({5023: 0})
        self.listener(f, 5023)
        self.put(f, 5, 804, 9)
        c = self.caller(f, 5023)
        self.take(f)
        self.ask(f, 9, 801, b'', b'', b'')
        time.sleep(0.15)
        self.ask(f, 9, 111, b'login: \0', 7)
        t = time.monotonic()
        c.sendall(b'pimos')
        self.assertEqual(self.ask(f, 9, 210, 1024), [9, 1, b'pimos\0', 5])
        self.assertGreater(time.monotonic() - t, 0.08)
        t = time.monotonic()
        c.sendall(b'x')
        self.ask(f, 9, 210, 1024)
        self.assertLess(time.monotonic() - t, 0.08)

    def test_receive_while_busy(self):
        """PIMOS at work, its RECEIVE polled: what has come is given"""
        f = self.fep()
        c = self.connected(f)
        self.put(f, 9, 210, 1024)
        c.sendall(b'x')
        time.sleep(0.05)
        cdb = bytes([fep.RECEIVE, 1 << 5, 0, 1, 0])
        self.assertIsNotNone(f.command(7, 1, cdb, 256, 2, b''))

    def test_files(self):
        """pimos.conf with ICOT's own telnet line in force, one line moved"""
        import longrun_ipl as L
        served = fep_net.files(L.kernel_file)
        conf = fep.jis('pimos:pimos.conf')
        old, new = (fep.unjis(g(conf)).split('\n') for g in (L.kernel_file, served))
        changed = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(len(old), len(new))
        self.assertEqual([b for _, b in changed], [changed[0][0][1:], '%' + changed[1][0]])
        self.assertEqual([x for x in new if x.startswith('system(')],
                         ['system(0,0,"login",login:go([{0,local,0},{0,tcpip,0},{0,telnet(5023),0}],[],off)).'])
        self.assertIn('user("pimos",[ionode({127,0,0,1},0,"pmpsi",', fep.unjis(served(fep.jis('pimos:pimos.telnet'))))
        self.assertIsNone(served(fep.jis('pimos:autoload.tbl')))


class Logins(Base):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def service(self, make=NetFep):
        """a FEP whose PIMOS has asked for the tcpip service and waits"""
        f = self.fep(directory=self.dir, make=make)
        for dev, name in ((23, fep.REPLIER), (24, fep.SERVER)):
            self.assertEqual(self.ask(f, dev, 601, b'', b'', b'', fep.jis(name)), [dev, 1])
        self.ask(f, 23, 620, 0, b'')
        self.assertEqual(self.ask(f, 24, 620, 0, fep.jis('tcpip')), [24, 1, b''])
        self.put(f, 24, 620, 1, fep.jis('  '))
        return f

    def terminal(self, node=R.USER_NODE):
        shown = []
        t = R.Terminal(self.dir, node, shown.append)
        self.addCleanup(t.close)
        return t, shown

    def until(self, f, t, cond):
        end = time.monotonic() + 5
        while not cond():
            self.assertLess(time.monotonic(), end, 'nothing came')
            f.wait(0.01)
            f.idle()
            t.turn()

    def test_refused_without(self):
        f = self.fep()
        self.ask(f, 24, 601, b'', b'', b'', fep.jis(fep.SERVER))
        self.assertEqual(self.ask(f, 24, 620, 0, fep.jis('tcpip')), [24, 5])

    def test_port_taken(self):
        self.service()
        g = self.fep(directory=self.dir)
        self.ask(g, 24, 601, b'', b'', b'', fep.jis(fep.SERVER))
        self.assertEqual(self.ask(g, 24, 620, 0, fep.jis('tcpip')), [24, 5])

    def test_record(self):
        """the request's bytes as the held requester sends them (HELD-CAPTURED:
        psi/tcplogin.py --wire), and PIMOS's record from them"""
        frame = R.login_frame(*map(fep.jis, ('pmpsi', 'pmpsi', 'pimos', '')))
        self.assertEqual(frame[:64].hex(), '23502369236d236f2373234c236f23672369236e' '0000000f' '0005000500050000'
                         '2370236d237023732369' '2370236d237023732369' '23702369236d236f2373' '0000')
        self.assertEqual(len(frame), 1024)
        f = self.service()
        t, shown = self.terminal()
        t.request('pimos', simpos_password='pmpsi')
        self.until(f, t, lambda: f.replies and shown)
        self.assertEqual(shown, ['Your request is accepted.\n'])
        dev, st, ni = self.take(f)
        n = struct.unpack('>6H', ni[:12])
        self.assertEqual((dev, st, n), (24, 1, (1, 8, 5, 5, 5, 0)))
        self.assertEqual(fep.unjis(ni[12:]), 'icpsi123pmpsipmpsipimos')

    def test_replier(self):
        f = self.service()
        (a, sa), (b, sb) = self.terminal(), self.terminal('icpsi248')
        a.request('pimos')
        self.until(f, a, lambda: f.replies)
        self.take(f)
        self.put(f, 24, 620, 1, fep.jis(' '))
        b.request('me')
        self.until(f, b, lambda: f.replies)
        self.assertEqual(self.take(f)[2][:2], b'\0\2')
        text = fep.jis('Login procedure starts.')
        self.assertEqual(self.ask(f, 23, 620, 1, b'\0\2' + text), [23, 1, b'\0\0'])
        self.until(f, b, lambda: len(sb) == 2)
        a.turn()
        self.assertEqual((sa[1:], sb[1]), ([], 'Login procedure starts.\n'))
        self.assertEqual(self.ask(f, 23, 620, 2, b'\0\2'), [23, 1, b''])
        self.until(f, b, lambda: b.login is None)
        self.assertIsNotNone(a.login)
        # the FEP's own user's, ID 0, is fep.py's as before
        self.assertEqual(self.ask(f, 23, 620, 1, b'\0\0' + text), [23, 1, b'\0\0'])
        self.assertEqual(f.log[-1], (23, 'Login procedure starts.'))

    def test_not_a_login(self):
        f = self.service()
        n = tcpnet.Net(self.dir, R.HOSTS['icpsi248'])
        self.addCleanup(n.close)
        for b in (b'GET / HTTP/1.0\r\n\r\n'.ljust(1024), R.login_frame(fep.jis('x' * 9))[:20] + b'\xff' * 1004, b'x'):
            line = R.dial(n, R.HOSTS['icpsi108'], 2010)
            line.raw(b)
            if len(b) < 1024:
                line.sock.shutdown(socket.SHUT_WR)
            end = time.monotonic() + 5
            while not line.over and time.monotonic() < end:
                f.wait(0.01)
                f.idle()
                line.read()
            self.assertTrue(line.over)
        self.assertEqual((f.replies, f.logins.waiting), ([], R.collections.deque()))

    def window(self, f, t, dev=31):
        node = fep.jis(t.node)
        self.put(f, dev, 104, node, b'', b'')
        self.until(f, t, lambda: f.replies)
        self.assertEqual(self.take(f), [dev, 1])

    def request(self, f, t, dev, *msg):
        self.put(f, dev, *msg)
        self.until(f, t, lambda: f.replies)
        return self.take(f)

    def test_other_feps(self):
        """with the FEPs of --node too (cloud/integrate-4): their nodes and the
        FEP's own name are fep_multi.py's, a user's node is the login's"""
        def far():
            return fep_multi.RemoteFep(lambda p: b'far', name='FAR', script_login=False)
        f = self.service(lambda files: NetNode(files, name='PSI', nodes={'FAR': far}))
        t, _shown = self.terminal()
        t.request('pimos')
        self.until(f, t, lambda: f.replies)
        self.take(f)
        self.window(f, t)
        for dev, node, want in ((40, 'FAR', 'FAR'), (41, 'PSI', 'PSI')):
            self.assertEqual(fep.unjis(self.ask(f, dev, 240, fep.jis(node))[4]), want)
        self.assertEqual(self.ask(f, 42, 201, fep.jis('FAR'), 0, 0, fep.jis('x.txt')), [42, 1])
        self.assertEqual(self.ask(f, 42, 210, 99), [42, 1, b'far'])
        self.assertEqual(self.ask(f, 42, 60), [42, 1])
        self.assertEqual(self.ask(f, 43, 201, fep.jis('NOWHERE'), 0, 0, fep.jis('x.txt')), [43, 5])
        self.assertEqual(sorted(f.logins.nodes), [R.USER_NODE])

    def test_devices(self):
        """a window on the user's node, its text and its line; the FEP's own
        devices stay"""
        f = self.service()
        t, shown = self.terminal()
        self.window(f, t)
        self.assertEqual(self.request(f, t, 31, 111, fep.jis('Shell>> ')), [31, 1])
        self.assertEqual((shown, f.log), (['Shell>> '], []))
        self.put(f, 31, 110)
        self.until(f, t, t.asks)
        t.line('cn')
        self.until(f, t, lambda: f.replies)
        self.assertEqual(self.take(f), [31, 1, fep.jis('cn')])
        self.assertEqual(self.ask(f, 32, 104, b'', b'', b''), [32, 1])
        self.ask(f, 32, 111, fep.jis('here'))
        self.assertEqual(f.log, [(32, 'here')])
        # an aborted getl: one answer, [6]
        self.put(f, 31, 110)
        self.put(f, 31, 70)
        self.until(f, t, lambda: f.replies)
        self.assertEqual(self.take(f), [31, 6])
        # closed: the 903 is kept from PIMOS, the lines end with the last device
        self.assertEqual(self.request(f, t, 31, 60), [31, 1])
        self.until(f, t, lambda: not f.logins.nodes and not t.fronts)
        self.assertEqual((f.replies, f.logins.owner), ([], {}))
        self.window(f, t)                       # and the node is called anew

    def test_first_packet(self):
        """{0,902} goes to a node before the first request (HELD-CAPTURED)"""
        f = self.service()
        t, _ = self.terminal()
        seen, front = [], t.front
        t.front = lambda x: (x[0].read(), seen.append(x[0].got[:20]), front(x))
        self.window(f, t)
        self.assertEqual(next(b for b in seen if b).hex(), '00000010' '00000000' '00000000' '00000386' '00000000')

    def test_refused_creation(self):
        f = self.service()
        t, _ = self.terminal()
        self.assertEqual(self.request(f, t, 40, 201, fep.jis(t.node), b'', b'', fep.jis('me:pimos.init')), [40, 5])
        self.assertEqual(f.logins.owner, {})
        # so on an id used before, too: it is the FEP's own to give then
        self.window(f, t, 41)
        self.request(f, t, 41, 60)
        self.assertEqual(self.request(f, t, 41, 201, fep.jis(t.node), b'', b'', fep.jis('me:pimos.init')), [41, 5])
        self.assertEqual(f.logins.owner, {})
        self.assertEqual(self.ask(f, 41, 104, b'', b'', b''), [41, 1])

    def test_node_off(self):
        f = self.service()
        self.assertEqual(self.ask(f, 31, 104, fep.jis('icpsi248'), b'', b''), [31, 5])
        self.assertEqual(self.ask(f, 31, 104, fep.jis('nowhere'), b'', b''), [31, 5])

    def test_node_lost(self):
        """the user's machine goes: {Id, 10} to the getl held there"""
        f = self.service()
        t, _ = self.terminal()
        self.window(f, t)
        self.put(f, 31, 110)
        self.until(f, t, t.asks)
        t.close()
        self.assertEqual(self.take(f), [31, 10])
        self.assertEqual(self.ask(f, 31, 111, fep.jis('x')), [31, 10])
        self.assertEqual(self.ask(f, 31, 60), [31, 1])
        self.assertEqual(f.logins.owner, {})


if __name__ == '__main__':
    unittest.main()
