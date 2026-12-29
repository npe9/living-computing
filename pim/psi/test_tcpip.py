#!/usr/bin/env python3
"""SIMPOS's TCP/IP (docs/simpos/tcpip.md, 2026-12-27): the stand-ins of
psi/standin_tcpip/ on kl0, two PSIs over real sockets on 127.0.0.1, and
programs of the host as the other end.

    python3 -I psi/test_tcpip.py           (~80 s)

What is checked:
  Net      ports bound to 127.0.0.1 only; an unknown machine refused; a port
           left by a PSI that has gone
  Tables   net_config.dat (HELD) read; addresses as pimfep's held code
           writes them; without TCP/IP `is_installed` fails, as before
  Spawn    pimfep's held net_spawn_user: a program by name and by number, its
           message, its answer; a request in pieces; no such program; a machine that is off; hello
  Datagram GRAPE's port names over UDP
  Ftp      a server of the host for ftp_user; Python's ftplib on the server, both ways of transfer, both types;
           gog's held installer by FTP, and by NODE:: without it; the window
  Talk     GRAPE's held talk (start.talk, input.talk, output.talk)
  Telnet   the window on pimfep's held control server; commands cut anywhere
  Mail     Python's smtplib on the receiver; two users; a returned mail; one
           kept while the other machine is off; the bulletin board
  Rpc      Kappa-II's held kvif server and an RFC 1057 client
  Roam     TR-283's example class, a nested call, pimmutil##rpc and
           kappaRITR (held); files by NODE::; the remote printer; the users
  Labels   every method of the stand-ins has its LABEL

Injections, OBSERVED 2026-12-27 (tools/injections/tcpip.json; the tests that failed,
without their `test_`):
  address_high_byte_first     address, connect, files, ftplib, held_installer, host_server, kvif,
                              loopback_only, objects, pending, port_taken, spawn, talk, telnet,
                              two_users, window
  bound_everywhere            held_installer, loopback_only, window
  stale_port_kept             port_taken
  line_length_low_byte_first  files, held_installer, objects, raw_line, spawn, talk
  part_of_a_message_taken     raw_line
  any_length_taken            raw_line
  number_not_looked_up        files, spawn
  comment_read                config, datagram, files, ftplib, held_installer, host_server, kvif,
                              objects, pending, raw_line, smtplib, spawn, talk, telnet, two_users,
                              window
  ftp_no_login_needed         ftplib
  ftp_image_as_text           files, ftplib, held_installer
  ftp_multi_line_reply        host_server
  telnet_command_not_kept     telnet_commands
  telnet_by_characters        telnet
  8_bit_constants_as_16       telnet
  mail_dot_not_doubled        two_users
  mail_dot_kept               smtplib, two_users
  mail_lost_when_off          pending
  mail_for_anyone             smtplib, two_users
  rpc_fragments               kvif
  rpc_padding                 kvif
  rpc_failure_unanswered      kvif
  roam_every_object_new       objects
  roam_nested_call_dropped    objects
  roam_failure_succeeds       objects
  roam_line_each_call         objects
  file_first_part_only        files
  job_not_done                files
  datagram_sender             datagram
"""
import ftplib
import io
import os
import re
import smtplib
import socket
import struct
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for _d in ('ref/pimm', 'asm', 'tools'):
    sys.path.append(os.path.join(HERE, '..', _d))
import espc  # noqa: E402
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_tools  # noqa: E402
import tcpip as T  # noqa: E402
import tcpip_demos as D  # noqa: E402
import tcpnet  # noqa: E402

A, B = D.A, D.B
STEPS = 8000000
TWO = {n: T.HOSTS[n] for n in (A, B, 'vax')}      # vax is off

# a test program: what it sees goes to `log`, `end` the last
PROBE = '''class probe has nature as_program; attribute log := [];
:note(C, X) :- melt(C!log, L), freeze([X | L], F), C!log := F;
instance
:goal(_) :- run, n(end);
local
n(X) :- :note(#probe, X);
%s
end.'''


def call(m, cls, name, *args):
    """the first solution's arguments, or None"""
    got = K.call_class_method(m, 'simpos##' + cls, name, list(args), limit=1)
    return got[0] if got else None


def log(psi):
    t = psi.m.get_slot(K.ClassRef('simpos##probe'), 'log')
    return [int(x) if isinstance(x, int) else x for x in map(T.value, FB.walk(t))][::-1]


def ended(psi):
    return log(psi)[-1:] == ['end']


def probe(goal, texts=(), net=None, server=None, done=lambda p: True, **kw):
    """GOAL on A while B runs -> (A's log, A, B)"""
    net = net or tempfile.mkdtemp()
    common = dict(hosts=TWO, max_steps=STEPS, coordinator=False, limit=8)
    b = T.Psi(B, net, texts=texts, **common, **(server or {}))
    a = T.Psi(A, net, texts=list(texts) + [PROBE % goal], programs=['probe'], until=lambda p: ended(p) and done(p),
              **common, **kw)
    pair = D.Pair(a, b)
    # B's spawn server first: the goal runs in A's boot
    old = b.idle
    up = threading.Event()

    def idle(m):
        up.set()
        return old(m)
    b.idle = idle
    run_a = a.run

    def late():
        up.wait(20)
        return run_a()
    a.run = late
    pair.run()
    return log(a), a, b


def wait_for(cond, *psis):
    end = time.monotonic() + 20
    while not cond():
        if time.monotonic() > end:
            raise AssertionError('nothing came')
        time.sleep(0.01)


def with_host(psi, client):
    """PSI while CLIENT(host's Net), a program of the host, runs"""
    n = tcpnet.Net(psi.net.dir, T.HOSTS['vax'])
    over, got = threading.Event(), []

    def one():
        try:
            got.append(client(n))
        except BaseException as e:
            got.append(e)
        finally:
            over.set()
    psi.until = lambda p: over.is_set()
    t = threading.Thread(target=one, daemon=True)
    t.start()
    T.run(psi)
    t.join(5)
    if isinstance(got[0], BaseException):
        raise got[0]
    return got[0]


def host_port(net, node, port, kind='tcp'):
    wait_for(lambda: net.lookup(kind, T.HOSTS[node], port))
    return net.lookup(kind, T.HOSTS[node], port)


class Net(unittest.TestCase):
    def pair(self):
        d = tempfile.mkdtemp()
        a, b = tcpnet.Net(d, '192.0.2.1'), tcpnet.Net(d, '192.0.2.2')
        self.addCleanup(a.close)
        self.addCleanup(b.close)
        return a, b

    def listener(self, net, port):
        _, n = net.run('socket', 'tcp')
        self.assertEqual(net.run('bind', n, tcpnet.address(net.ip, port))[0], 'normal')
        self.assertEqual(net.run('listen', n, 5)[0], 'normal')
        return n

    def test_loopback_only(self):
        a, b = self.pair()
        n = self.listener(b, 21)
        _, u = b.run('socket', 'udp')
        b.run('bind', u, tcpnet.address(b.ip, 3000))
        self.assertEqual({b.socks[x][0].getsockname()[0] for x in (n, u)}, {'127.0.0.1'})

    def test_connect(self):
        a, b = self.pair()
        n = self.listener(b, 21)
        _, c = a.run('socket', 'tcp')
        self.assertEqual(b.run('accept', n)[0], 'would_block')
        self.assertEqual(a.run('connect', c, tcpnet.address(b.ip, 21))[0], 'normal')
        # the connection is queued on the listener asynchronously: under load
        # an immediate accept can still answer would_block (quick_checks
        # 2026-12-29, load ~100), so wait until the listener is readable
        b.wait(n, 'read', 5, 'l')
        self.assertEqual(b.ready(5), [('l', 'ready')])
        st, (k, at) = b.run('accept', n)
        self.assertEqual((st, tcpnet.ip_port(at)[0]), ('normal', a.ip))
        a.run('send', c, b'one\r\ntw')
        b.wait(k, 'read', 5, 's')
        self.assertEqual(b.ready(5), [('s', 'ready')])
        self.assertEqual(b.run('receive_line', k), ('normal', b'one'))
        self.assertEqual(b.run('receive_line', k)[0], 'would_block')
        a.run('close', c)
        b.wait(k, 'read', 5, 's')
        b.ready(5)
        self.assertEqual(b.run('receive_line', k)[0], 'closed')

    def test_refused(self):
        a, _b = self.pair()
        _, c = a.run('socket', 'tcp')
        self.assertEqual(a.run('connect', c, tcpnet.address('192.0.2.9', 80))[0], 'econnrefused')
        self.assertEqual(a.run('connect', c, tcpnet.address('8.8.8.8', 53))[0], 'econnrefused')

    def test_port_taken(self):
        a, b = self.pair()
        self.listener(b, 21)
        again = tcpnet.Net(b.dir, b.ip)
        _, n = again.run('socket', 'tcp')
        self.assertEqual(again.run('bind', n, tcpnet.address(b.ip, 21))[0], 'eaddrinuse')
        # one a PSI that has gone left behind is taken over
        s = socket.create_server(('127.0.0.1', 0))
        free = s.getsockname()[1]
        s.close()
        b.publish(b.path('tcp', b.ip, 25), str(free))
        self.assertEqual(again.run('bind', n, tcpnet.address(b.ip, 25))[0], 'normal')
        again.close()

    def test_time_out(self):
        a, _b = self.pair()
        _, c = a.run('socket', 'udp')
        a.run('bind', c, tcpnet.address(a.ip, 3000))
        a.wait(c, 'read', 0.05, 's')
        self.assertEqual(a.ready(5), [('s', 'time_out')])


class Tables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = T.Psi(A, tempfile.mkdtemp(), max_steps=STEPS)
        cls.p.net.close()

    def ask(self, *a):
        self.p.m.reset()
        return call(self.p.m, *a)

    def test_config(self):
        got = self.ask('tcpip_network_configuration', 'get_parm', K.Str('spawn'), K.Str('process'), K.Var())[2]
        got = [[x.text for x in FB.walk(e)] for e in FB.walk(got)]
        self.assertEqual(got[:6], [['5', 'simpos##talk_input'], ['6', 'simpos##talk_output'], ['8', 'simpos##x_server'],
                                   ['9', 'simpos##remote_printer'], ['2000', 'spawn'], ['2001', 'sline']])
        self.assertEqual(got[-1], ['3003', 'ctlrcver'])         # after the comment line `% for grape`
        got = self.ask('tcpip_network_configuration', 'get_parm', K.Str('boot'), K.Str('server'), K.Var())[2]
        self.assertEqual([FB.walk(e)[0].text for e in FB.walk(got)],
                         ['simpos##ftp_spawn_server', 'simpos##tcpip_mail_receiver', 'simpos##tcpip_mail_awaker',
                          'simpos##tcpip_spawn'])
        for name, n in (('spawn', 2000), ('talk_input', 5), ('simpos##talk_input', 5), ('ctlrcver', 3003)):
            self.assertEqual(self.ask('tcpip_network_configuration', 'service', K.Str(name), K.Var())[1], n)
        self.assertIsNone(self.ask('tcpip_network_configuration', 'service', K.Str('nobody'), K.Var()))

    def test_address(self):
        # what pimfep's held server_name/3 makes of an IP address
        name = self.ask('net_spawn_user', 'server_name', K.Str('192.0.2.108'), K.Var())[1].text
        self.assertEqual(name, '@0200D0076C0200C00000000000000000')
        self.assertEqual(bytes.fromhex(name[1:]), tcpnet.address('192.0.2.108', 2000))
        a = self.ask('network_node_name', 'to_tcpip_address', K.Str('icpsi108::spawn'), K.Var())[1]
        self.assertEqual(T.octets(a), tcpnet.address('192.0.2.108', 2000))
        self.assertEqual(self.ask('tcpip_host_table', 'get_name', a, K.Var())[1].text, 'icpsi108')
        b = T.string8(tcpnet.address('192.0.2.7', 1))
        self.assertEqual(self.ask('tcpip_host_table', 'get_name', b, K.Var())[1].text, '192.0.2.7')
        self.assertIsNone(self.ask('network_node_name', 'to_tcpip_address', K.Str('icpsi999::spawn'), K.Var()))

    def test_without(self):
        self.assertIsNotNone(self.ask('tcpip_network_subsystem', 'is_installed'))
        lib = K.load_six()
        for t in T.standins():
            lib.add(t)
        self.assertIsNone(call(K.Machine(lib), 'tcpip_network_subsystem', 'is_installed'))

    def test_text(self):
        for codes in ([0x2341, 0x2121, 0x2472, 0x3441], [0x3441, 10, 0x2341], [10]):
            s = K.Str('')
            s.set_codes(codes)
            self.assertEqual(T.text16(T.text8(s)).codes(), codes)
        s = K.Str('')
        s.set_codes([0x2341, 0x3441, 0x2342])
        self.assertEqual(T.text8(s), b'A\x1b$B4A\x1b(BB')

    def test_telnet_commands(self):
        """commands and line ends cut at every place"""
        raw = b'ab\xff\xfb\x01c\xff\xff\r\nd\r\0e\xff\xfa\x18\x01\xff\xf0f\xff\xfd\x18g'
        for i in range(len(raw) + 1):
            rest, data, cmds = T.string8(b''), b'', []
            for part in (raw[:i], raw[i:]):
                v = T.TEXTS['telnet'](rest, T.string8(part), len(part))
                d, c, rest = v.args
                data += bytes(d.codes())
                cmds += [(x.args[0].name, x.args[1]) for x in FB.walk(c)]
            self.assertEqual((data, cmds), (b'abc\xff\rd\ref' + b'g', [('will', 1), ('do', 24)]), i)


ECHO = '''class echo has nature as_server_program;
instance
:goal(P) :- :convert_con_req(P, N, T, U, _, M), text(M, S), :append(#string, [N, " ", U, " ", S], W),
    :give_answer(P, success, W), :get_line(P, L), again(L), :free(L);
local
text(nil, "nil") :- !;
text(M, M);
again(L) :- :create(#network_listener_buffer, B, 50, 16), :receive(L, B), :convert(B, _, N, _, _, _, _),
    :set_send_data_size(B, N), :send(L, B), !, again(L);
again(_);
end.
class refuses has nature as_server_program;
instance
:goal(P) :- :give_answer(P, invalid_user, nil), :get_line(P, L), :free(L);
end.'''
SAY = '''say(L, T, R) :- string(T, N, _), :create(#network_listener_buffer, B, 50, 16), :data_buffer(B, D),
    set_substring(D, 0, N, T), :set_send_data_size(B, N * 2), :send(L, B),
    :create(#network_listener_buffer, C, 50, 16), :receive(L, C), :convert(C, S, M, _, _, _, _), substring(S, 0, M / 2, R);
'''


class Spawn(unittest.TestCase):
    def test_spawn(self):
        conf = T.config('2020,simpos##echo;')
        got, _a, _b = probe(SAY + '''run :- one, by_number, bad;
one :- :spawn(#net_spawn_user, "icpsi248", "simpos##echo", L, "hello", M, S), n(S), n(M), say(L, "abc", R), n(R),
    say(L, "de", Q), n(Q), :free(L), (say(L, "x", _), !, n(odd) ; n(line_free));
by_number :- :spawn(#net_spawn_user, "192.0.2.248", 2020, L, nil, M, S), n(S), n(M), :free(L);
bad :- :spawn(#net_spawn_user, "icpsi248", "nobody", _, nil, _, S), n(S),
    :spawn(#net_spawn_user, "icpsi248", "refuses", _, nil, _, R), n(R),
    :spawn(#net_spawn_user, "vax", "echo", _, nil, _, Q), n(Q), :spawn(#net_spawn_user, "vax99", "echo", _, nil, _, U), n(U),
    :hello(#net_spawn_user, ["vax", "icpsi248", "icpsi123"], [X, Y], 5), n(X), n(Y);''',
                            [ECHO], conf=conf, server=dict(conf=conf))
        self.assertEqual(got, ['success', 'icpsi123 pmpsi hello', 'abc', 'de', 'line_free', 'success',
                               'icpsi123 pmpsi nil', 'invalid_process', 'invalid_user', 'connection_error', 'spawn_server_is_dead',
                               'icpsi248', 'icpsi123', 'end'])

    def test_raw_line(self):
        """a request from a program of the host, cut in pieces; a length that is
        no message's lets that caller go and no other"""
        texts = ['vax', 'ueda', 'simpos##echo', 'hi']
        words = [1, 1, 0, 1, 1] + [len(x) for x in texts] + [c for x in texts for c in K._decode(x)]
        body = struct.pack('>%dH' % len(words), *words)

        def client(net):
            at = host_port(net, B, 2000)
            bad = socket.create_connection(at, 8)
            bad.sendall(b'\x01\0\0\4')
            closed = bad.recv(10)
            s = socket.create_connection(at, 8)
            for part in (struct.pack('>I', len(body))[:2], struct.pack('>I', len(body))[2:] + body[:7], body[7:50], body[50:]):
                s.sendall(part)
                time.sleep(0.1)
            f = s.makefile('rb')
            got = f.read(struct.unpack('>I', f.read(4))[0])
            s.close()
            return closed, got
        psi = T.Psi(B, tempfile.mkdtemp(), texts=[ECHO], max_steps=STEPS, coordinator=False)
        closed, got = with_host(psi, client)
        self.assertEqual((closed, got[:2]), (b'', b'\0\6'))
        want = K.Str('successvax ueda hi')
        self.assertTrue(got.endswith(struct.pack('>%dH' % len(want.codes()), *want.codes())))

    def test_datagram(self):
        """GRAPE's calls (ctl.grape, rcver.grape), its port names (HELD)"""
        echo = '''class rcv has nature as_program; instance
:goal(_) :- :get_dgm_port(#ndatagram, P, "icpsi248::rcver"), :create(#network_listener_buffer, B, 1024, 16),
    :receive_dgm(P, B, S, _), :convert(B, _, N, _, _, _, _), :set_send_data_size(B, N), :send_dgm(P, B, S), :free(P);
end.'''
        got, _a, b = probe('''run :- :get_dgm_port(#ndatagram, P, "icpsi123::ctlsender"),
    :create(#network_listener_buffer, B, 1024, 16), :data_buffer(B, D), set_substring(D, 0, 5, "hello"),
    :set_send_data_size(B, 10), :send_dgm(P, B, "vax::rcver"), :send_dgm(P, B, "icpsi248::rcver"),
    :create(#network_listener_buffer, C, 1024, 16), :receive_dgm(P, C, S, _), n(S), :convert(C, X, N, _, _, _, _),
    substring(X, 0, N / 2, Y), n(Y), :free(P);''', server=dict(programs=['simpos##rcv']), texts=[echo])
        self.assertEqual(got, ['icpsi248::rcver', 'hello', 'end'])


class Ftp(unittest.TestCase):
    def test_ftplib(self):
        def client(net):
            f = ftplib.FTP()
            f.connect(*host_port(net, B, 21), timeout=8)
            out = []
            with self.assertRaisesRegex(ftplib.error_perm, '530'):
                f.nlst()
            with self.assertRaisesRegex(ftplib.error_perm, '530'):
                f.login('me', 'wrong')
            f.login('me', 'me')
            f.cwd('>sys>tcpip')
            for passive in (True, False):
                f.set_pasv(passive)
                f.storlines('STOR new.txt', io.BytesIO(b'one\r\nkanji \x1b$B4A;z\x1b(B\r\n'))
                got = []
                f.retrlines('RETR new.txt', got.append)
                raw = io.BytesIO()
                f.retrbinary('RETR new.txt', raw.write)
                out.append((got, raw.getvalue()[:8], f.nlst()))
                f.delete('new.txt')
            f.mkd('sub')
            f.cwd('sub')
            out.append(f.pwd())
            f.cwd('..')
            f.storbinary('STOR a.dat', io.BytesIO(bytes(range(256)) * 40))
            f.rename('a.dat', 'b.dat')
            raw = io.BytesIO()
            f.retrbinary('RETR b.dat', raw.write)
            out.append(raw.getvalue() == bytes(range(256)) * 40)
            for bad in ('RETR none', 'STOR >none>x', 'CWD none', 'WHAT'):
                with self.assertRaises((ftplib.error_perm, ftplib.error_proto)):
                    f.retrlines(bad) if bad[:4] == 'RETR' else f.storlines(bad, io.BytesIO(b'x')) \
                        if bad[:4] == 'STOR' else f.voidcmd(bad)
            f.quit()
            return out
        # the passwords of T1 (me/me) are SIMPOS's own
        psi = T.Psi(B, tempfile.mkdtemp(), max_steps=STEPS, coordinator=False)
        out = with_host(psi, client)
        listed = ['host.dat', 'net_config.dat', 'new.txt']
        text = (['one', 'kanji <3441><3b7a>'], b'#o#n#e\0\n', listed)
        for got in out[:2]:
            self.assertEqual((len(got[0]), got[1], got[2]), (2, text[1], text[2]))
            self.assertEqual(got[0][0], 'one')
            self.assertIn('4A;z', got[0][1])
        self.assertEqual(out[2:], ['>sys>tcpip>sub', True])

    def test_host_server(self):
        """ftp_user with a server of the host: replies of several lines, a
        transfer to the port it gives"""
        net = tempfile.mkdtemp()
        door = socket.create_server(('127.0.0.1', 0))
        door.settimeout(20)
        tcpnet.expose(net, T.HOSTS['vax'], 21, door.getsockname()[1])
        heard = []

        def serve():
            s = door.accept()[0]
            f = s.makefile('rwb', 0)
            f.write(b'220-VAX\r\n 331 not this\r\n220 ready\r\n')
            data = None
            for line in f:
                heard.append(line.decode().strip())
                c, _, a = heard[-1].partition(' ')
                if c == 'PORT':
                    n = [int(x) for x in a.split(',')]
                    data = '.'.join(map(str, n[:4])), n[4] << 8 | n[5]
                    heard[-1] = 'PORT'
                elif c == 'RETR':
                    f.write(b'150 coming\r\n')
                    with socket.create_connection(data, 8) as d:
                        d.sendall(b'one\r\ntwo\r\n')
                f.write({'USER': b'331-your\r\n331 password\r\n', 'PASS': b'230-in\r\nwell\r\n230 in\r\n',
                         'RETR': b'226 done\r\n', 'QUIT': b'221 bye\r\n'}.get(c, b'200 ok\r\n'))
                if c == 'QUIT':
                    break
            f.close()
            s.close()
        t = threading.Thread(target=serve, daemon=True)
        t.start()
        got, a, _b = probe('''run :- :create(#ftp_user, F), :connect_command(F, "vax"), :user_command(F, "me", S), n(S),
    :pass_command(F, "me", R), n(R), :lcwd_command(F, ">sys>tcpip"), :get_command(F, "far.txt", "near.txt"), :quit(F);''',
                           net=net)
        t.join(5)
        door.close()
        self.assertEqual(got, ['user', 'active', 'end'])
        self.assertEqual(heard, ['USER me', 'PASS me', 'PORT', 'RETR far.txt', 'QUIT'])
        self.assertEqual(D.file_text(a, '>sys>tcpip>near.txt'), 'one\ntwo\n')

    def test_held_installer(self):
        for by in ('cgs', 'cgsnet'):
            with self.subTest(by=by):
                p = D.DEMOS[by]().run()
                for name in ('read.me', 'board.dat', 'install.init'):
                    self.assertEqual(D.file_text(p.a, D.CGS + '>' + name), D.file_text(p.b, D.CGS + '>' + name))
                self.assertEqual(p.a.wrote.count('Done!!'), p.a.wrote.count(' ... '))
                self.assertIn('>sys>user>cgs を作ります。', p.a.wrote)
                self.assertNotIn('失敗', p.a.wrote)
                ftp = sum(e[0] == 'receive_line' for e in p.a.net.log)
                self.assertEqual(ftp > 0, by == 'cgs')

    def test_window(self):
        p = D.menu().run()
        w = p.a.wrote
        for x in ('220 icpsi248 SIMPOS FTP server ready.', '230 User me logged in.', 'read.me\nthere\n',
                  '550 Not done.', '250 Deleted.'):
            self.assertIn(x, w)
        self.assertEqual(D.names(p.a, '>sys>tcpip'), ['host.dat', 'net_config.dat', 'read.me'])
        self.assertEqual(D.names(p.b, D.CGS), ['read.me'])


class Windows(unittest.TestCase):
    def test_talk(self):
        p = D.talk().run()
        self.assertEqual((p.a.wrote.count('this is 248\n'), p.b.wrote.count('hello from 123\n')), (1, 1))
        self.assertIn('exit\n', p.b.wrote)

    def test_telnet(self):
        w = D.telnet().run().a.wrote
        self.assertIn('''900: Welcome to PIMFEP(icpsi248)
start, stop, status: Manage PIMFEP
disconnet, exit, bye, quit: Disconnect line
kill: Kill PIMFEP executor
000: PIMFEP is running!!/V0.45/14-Jan-94/mkdir/rmdir, all_device_end
800: Bye!
''', w)


class Mail(unittest.TestCase):
    def test_two_users(self):
        p = D.mail().run()
        text = D.file_text(p.b, '>sys>tcpip>mail>bboard>m1')
        self.assertRegex(text, r'\ADate: .* GMT\nFrom: hiroyuki@icpsi123\nTo: reiko@icpsi248, bboard@icpsi248, '
                               r'tanaka@icpsi248\nSubject: the demo\n\nCan we show talk\n\.at three\n\Z')
        self.assertEqual(D.names(p.b, '>sys>tcpip>mail>reiko'), [])         # deleted by its reader
        self.assertIn('New mail from hiroyuki@icpsi123', p.b.wrote)
        self.assertIn('1  hiroyuki@icpsi123  the demo\n', p.b.wrote)
        self.assertIn('Subject: Mail returned\n\ntanaka@icpsi248 does not take it.\n',
                      D.file_text(p.a, '>sys>tcpip>mail>hiroyuki>m1'))
        self.assertEqual(D.names(p.a, '>sys>tcpip>mail_queue'), [])

    def test_smtplib(self):
        def client(net):
            c = smtplib.SMTP(*host_port(net, B, 25), local_hostname='vax', timeout=8)
            got = [c.sendmail('ueda@vax', ['reiko@icpsi248'], 'Subject: x\r\n\r\n.one\r\n..two\r\nthree')]
            with self.assertRaises(smtplib.SMTPRecipientsRefused) as e:
                c.sendmail('ueda@vax', ['nobody@icpsi248'], 'x')
            got.append(e.exception.recipients['nobody@icpsi248'][0])
            with self.assertRaises(smtplib.SMTPRecipientsRefused):
                c.sendmail('ueda@vax', ['x@nowhere'], 'x')
            c.quit()
            return got
        psi = T.Psi(B, tempfile.mkdtemp(), user='reiko', max_steps=STEPS)
        self.assertEqual(with_host(psi, client), [{}, 550])
        self.assertEqual(D.file_text(psi, '>sys>tcpip>mail>reiko>m1'), 'Subject: x\n\n.one\n..two\nthree\n')
        self.assertEqual(D.names(psi, '>sys>tcpip>mail>reiko'), ['m1'])

    def test_pending(self):
        """kept while the other machine is off, sent when it is there"""
        net = tempfile.mkdtemp()

        def soon(m):
            m.set_slot(K.ClassRef('simpos##tcpip_mail_awaker'), 'interval', 1)
        a = T.Psi(A, net, user='hiroyuki', texts=[PROBE % '''run :-
    :mail(#mail_queue, "hiroyuki", "icpsi123", ["reiko@icpsi248"], "late", ["text"]);'''], programs=['probe'], setup=soon,
                  until=lambda p: D.names(p, '>sys>tcpip>mail_queue') == [], max_steps=STEPS)
        seen = []
        old = a.idle

        def idle(m):
            seen.append(D.names(a, '>sys>tcpip>mail_queue'))
            return old(m)
        a.idle = idle
        b = T.Psi(B, net, user='reiko', max_steps=STEPS)
        run_b = b.run

        def late():
            wait_for(lambda: ['q1'] in seen)
            time.sleep(0.2)
            return run_b()
        b.run = late
        D.Pair(a, b).run()
        self.assertIn(['q1'], seen)
        self.assertIn('Subject: late', D.file_text(b, '>sys>tcpip>mail>reiko>m1'))


# OURS: a data base in Kappa-P's place (kap_servP.esp's calls, two records)
KAPPA_P = '''class kappaP has
attribute asked := 0;
:create(Class, _, K) :- :new(Class, K);
instance
attribute n := 0;
:open(_, []); :close(_); :begin_transaction(_, [{pir, read}]); :end_transaction(_);
:search_index(K, pir, C, set, 2) :- #kappaP!asked := C, K!n := 0;
:create_tap(_, ss(set), _, tap); :delete_tap(_, tap); :delete_set(_, set);
:read_record(K, tap, _, R) :- K!n == 0, !, K!n := 1, R = {'A001', 12};
:read_record(K, tap, _, R) :- K!n == 1, !, K!n := 2, R = {'A002', 30};
:read_record(_, _, _, end);
end.'''
KVIF = 0x30000010               # HELD: kappa_rpc1.h KAP_RPC_PROGNUM


class Rpc(unittest.TestCase):
    @staticmethod
    def words(*n):
        return b''.join(struct.pack('>I', x & 0xffffffff) for x in n)

    def test_kvif(self):
        import kappa2
        w = self.words

        def string(b):
            return w(len(b)) + b + bytes(-len(b) % 4)
        ts, dropped = T.held_classes(kappa2.text('kvif/esp/kap_servP.esp'), 'user', 'kap_servP.esp')
        self.assertEqual((dropped, [t.refusals for t in ts]), ([], [[], [], []]))

        def data_base(m):
            got, failed = espc.compile_text(KAPPA_P, 'kappaP')
            assert not failed, failed
            for t in got:
                T.add_class(m, t)

        def client(net):
            u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            u.settimeout(8)
            ports = []
            for prog in (KVIF, 77):
                u.sendto(w(7, 0, 2, 100000, 2, 3, 0, 0, 0, 0, prog, 1, 6, 0), host_port(net, A, 111, 'udp'))
                r = u.recv(100)
                self.assertEqual(r[:24], w(7, 1, 0, 0, 0, 0))
                ports.append(struct.unpack('>I', r[24:])[0])
            u.close()
            self.assertEqual(ports[1], 0)
            s = socket.create_connection(host_port(net, A, ports[0]), 8)
            f = s.makefile('rb')

            def ask(proc, args=b'', prog=KVIF, vers=1, cut=0):
                m = w(9, 0, 2, prog, vers, proc, 1, 8, 5, 5, 0, 0) + args        # with a caller's credentials
                if cut:                                                         # in two fragments
                    s.sendall(w(cut) + m[:cut])
                    time.sleep(0.05)
                    m = m[cut:]
                s.sendall(w(1 << 31 | len(m)) + m)
                r = f.read(struct.unpack('>I', f.read(4))[0] & 0x7fffffff)
                self.assertEqual(r[:20], w(9, 1, 0, 0, 0))
                return r[20:]
            out = [ask(0), ask(1), ask(10, string(b'pir'), cut=20), ask(99),
                   ask(21, string(b'id_code = "A*".') + string(b'_.') + string(b'') * 2), ask(30, string(b'_.')),
                   ask(31), ask(40), ask(6), ask(10), ask(0, vers=3), ask(0, prog=5)]
            s.close()
            return out
        psi = T.Psi(A, tempfile.mkdtemp(), setup=data_base, compiled=ts, programs=['user##kap_rpc_server_deamon'],
                    max_steps=STEPS)
        out = with_host(psi, client)
        ok = w(0)
        self.assertEqual(out[:5], [ok, ok + w(0), ok + w(0), w(3), ok + w(2)])
        self.assertIn(b'A001', out[5])
        self.assertIn(b'A002', out[6])
        self.assertEqual([x[-4:] for x in out[5:7]], [w(0)] * 2)                 # its error_ret
        self.assertEqual(out[7:], [ok + w(0), ok + w(0), w(5), w(2, 1, 1), w(1)])
        self.assertEqual(repr(K.resolve(psi.m.get_slot(K.ClassRef('kappaP##kappaP'), 'asked'))), "{=,id_code,string#'A*'}")


# TR-283 App. 1's class (PRINTED), with the body of do/2 it leaves out, and
# methods with a state (OURS)
TEST = '''class test has nature remote_object;
:make(Class, Instance, Node) :- :g_call(Class, make, {Instance}, Node);
:do(Class, Node) :- :g_call(Class, do, {}, Node);
:l_call(Class, do, {}) :- !;
:l_call(Class, make, {Instance}) :- !, :new(Class, Instance);
instance
attribute count := 0;
:do(I) :- :g_call(I, do, {});
:add(I, X, Y) :- :g_call(I, add, {X, Y});
:back(I, J, N) :- :g_call(I, back, {J, N});
:same(I, J) :- :g_call(I, same, {J});
:fill(I, S) :- :g_call(I, fill, {S});
:l_call(I, do, {}) :- !;
:l_call(I, add, {X, Y}) :- !, X > 0, Y = I!count + X, I!count := Y;
:l_call(I, same, {J}) :- !, J = I;
:l_call(I, fill, {S}) :- !, set_string_element(S, 1, #"x");
:l_call(I, back, {J, N}) :- :add(J, 5, N);
end.'''
KAPPA = '''class kappa has
:create(Class, off, K) :- :new(Class, K);
instance
:check_table(_, tab); :get_status(_, 1, 2, 3, four);
end.'''


def ritr():
    """kappa2's kappaRITR_application_interface (HELD SOURCE), its user of ROAM"""
    import kappa2
    import plaintext
    held = kappa2.archive()
    names = [n for n in held if n.endswith(('RITRMACRO.ESP', 'RITRAPP.ESP'))]
    by = dict(plaintext.parse_program('kappa2', {n: held[n] for n in names})[0])
    ts, failed = espc.compile_classes([d for n in names for d in espc.class_defs(by.get(n, []), n)], 'kappa',
                                      {'kappa': 'kappa##kappa'})
    assert not failed, failed
    return ts


class Roam(unittest.TestCase):
    def test_objects(self):
        def data_base(m):
            ts, failed = espc.compile_text(KAPPA, 'kappa')
            assert not failed, failed
            for t in ts:
                T.add_class(m, t)
        held = ritr()
        got, a, b = probe('''run :- a, b, c;
a :- :do(#test, "icpsi248"), :make(#test, I, "icpsi248"), n(I!object_category), n(I!goid), :add(I, 3, X), n(X), :add(I, 4, Y),
    n(Y), n(I!count), (:add(I, 0, _), !, n(odd) ; n(#roam!status)), :do(I), :same(I, S), (S == I, !, n(same) ; n(other)),
    T = "abc", new_string(R, 3, 16), set_substring(R, 0, 3, T), :fill(I, R), n(R),
    :make(#test, J, "icpsi123"), n(J!object_category), :back(I, J, N), n(N), n(J!count);
b :- :create(#kappa##kappaRITR_application_interface, "icpsi248", on, K), n(K!object_category), n(K!window_flag),
    :check_table(K, tab), (:check_table(K, other), !, n(odd) ; n(no_table)), :get_status(K, _, _, _, D), n(D),
    (:is_remote(K), !, n(remote) ; n(local));
c :- :test(#pimmutil##rpc, "msg", O, "icpsi248"), n(O!object_category), (:do(#test, "vax"), !, n(odd) ; n(#roam!status));''',
                          [TEST], compiled=held, server=dict(compiled=held, setup=data_base))
        self.assertEqual(got, ['proxy', 'Nicpsi248T1P0', 3, 7, 0, 'failure', 'same', 'axc', 'original', 5, 5,
                               'proxy', 'on', 'no_table', 'four', 'remote', 'proxy', 'no_server', 'end'])
        self.assertEqual(len(b.m.roam.exports), 3)
        # one line, one server process, for all of the client process's calls
        self.assertEqual(sum(e[:2] == ('connect', 'normal') for e in a.net.log), 1)

    def test_message(self):
        """TR-283 App. 2's fields and tags (PRINTED), of a request"""
        class Machine:
            lib = type('L', (), dict(templates={'simpos##test': 0}))
        r = T.Roam(Machine, 'N')
        term = K.Vec([K.Var(), 5, K.Cons(K.Atom('a'), K.NIL)])
        got = r.op('roam_request', [K.Str('N1T2P3'), K.ClassRef('simpos##test'), K.Atom('make'), term])
        raw = T.octets(got)

        def s(t):
            return '0f04%08x' % len(t) + b''.join(c.to_bytes(2, 'big') for c in K._decode(t)).hex()
        self.assertEqual(raw.hex(), '0010' + s('N1T2P3') + 'ff10' + s('simpos##test') + '0030' + s('make')
                         + '001000000003' + 'ffff' + '001000000005' + '0070' + '0030' + s('a') + '0030' + s('[]'))
        back = r.op('roam_message', [got])
        self.assertEqual((back.args[0], back.args[3], back.args[4].args[1]), (K.Atom('request'), K.Atom('make'), 5))
        for bad in (raw[:-1], raw + b'\0', b'\0\x30' + raw[2:]):
            with self.assertRaises((ValueError, KeyError)):
                r.op('roam_message', [T.string8(bad)])

    def test_files(self):
        def files(m):
            simpos_tools.place(m, D.CGS, 'read.me', 'from 248\nsecond\n')
            simpos_tools.place(m, D.CGS, 'long', 'x' * 2500 + '\n')
        got, a, b = probe('''run :- a, b, c, d;
a :- P = "icpsi248::>sys>user>cgs>read.me", :retrieve(#directory, F, P), :not_directory(F), :size(F, N), n(N),
    :create(#standard_input_file, I, P), :getl(I, _), :getl(I, L), n(L), :close_input(I);
b :- :copy(#file_utility, ["icpsi248::>sys>user>cgs>long"], [">sys>tcpip>here"]),
    :copy(#file_utility, ">sys>tcpip>here", "icpsi248::>sys>user>cgs>there"),
    :retrieve_with_wildcard(#directory, L, "icpsi248::>sys>user>cgs>*", _), names(L),
    :make(#directory, _, "icpsi248::>sys>user>cgs>sub", _), :delete(#directory, _, "icpsi248::>sys>user>cgs>long", _);
c :- no("icpsi248::>sys>none"), no("icpsi248::>sys>user>cgs>long"), no("icpsi999::>sys"), :retrieve(#directory, D, "icpsi248::>sys"),
    :is_directory(D), :retrieve(#directory, _, "icpsi123::>sys>tcpip"), n(own),
    (:copy(#file_utility, ">sys>tcpip>here", "icpsi248::>none>x"), !, n(odd) ; n(no_copy));
d :- :create(#virtual_printer, "a list", "icpsi248", P), :putl(P, "printed far away"), :close(P),
    :login_user_list(#network_login_user, [{N, U}], nil), n(N), n(U);
no(P) :- :retrieve(#directory, _, P), !, n(odd);
no(_) :- n(none);
names([]) :- !;
names([{N, _} | L]) :- n(N), names(L);''', server=dict(user='reiko', setup=files),
                          done=lambda p: D.names(p, '>sys>spool') == ['net_print.file'])
        self.assertEqual(got, [2 * len('from 248\nsecond\n\n'), 'second', 'long', 'read.me', 'there', 'none', 'none', 'none',
                               'own', 'no_copy', 'icpsi248', 'reiko', 'end'])
        self.assertEqual(D.file_text(b, D.CGS + '>there'), 'x' * 2500 + '\n\n')
        self.assertEqual(D.names(b, D.CGS), ['read.me', 'sub', 'there'])
        self.assertEqual(D.file_text(b, '>sys>spool>job_0.spool').strip(), 'printed far away')
        self.assertEqual(D.names(a, '>sys>spool'), ['net_print.file'])      # sent: no job left


class Labels(unittest.TestCase):
    def test_labels(self):
        for f in sorted(os.listdir(T.STANDIN)):
            with open(os.path.join(T.STANDIN, f), encoding='utf-8') as h:
                lines = h.read().split('\n')
            seen, label = set(), False
            for i, x in enumerate(lines):
                if x.startswith('class '):
                    seen = set()
                if x.startswith('% LABEL: '):
                    self.assertRegex(x, r'LABEL: (OURS|INFERENCE|RECONSTRUCTED-FROM-MANUAL|UNKNOWN)', '%s:%d' % (f, i + 1))
                    label = True
                elif re.match(r':\w+\(', x):
                    name = re.match(r':(\w+)', x)[1]
                    self.assertTrue(label or name in seen, '%s:%d %s has no LABEL' % (f, i + 1, name))
                    seen.add(name)
                    label = False


if __name__ == '__main__':
    unittest.main()
