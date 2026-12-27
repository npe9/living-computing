#!/usr/bin/env python3
"""SIMPOS's "Login PIMOS" over TCP/IP (psi/tcplogin.py, docs/network.md):
PIMOS's side from the tape, so no checkpoint is needed.  Some 10 s.

    python3 -I psi/test_tcplogin.py

  replay   both PSIs run the held code; every packet the front end sends is
           the recorded one, every exchange is used
  user     the user's PSI alone against ref/pimm/fep_remote.py's service, a
           small PIMOS of the test's own behind it

INJECTIONS (tools/injections/fep_net.json)
"""
import json
import os
import struct
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tcplogin as L  # noqa: E402  (puts ref/pimm and asm on the path)
import fep  # noqa: E402
import fep_net  # noqa: E402
import fep_remote as R  # noqa: E402
import tcpip as T  # noqa: E402


class NetFep(fep_net.NetFep, fep.Fep):
    pass


class Pimos(threading.Thread):
    """login.kl1's part of a login (992-1090) and a shell that knows `cn`,
    played to the FEP stand-in"""

    def __init__(self, directory):
        super().__init__(daemon=True)
        self.f = f = NetFep(lambda p: None)
        f.script, f.net = [], fep_net.HostNet()
        f.logins = R.Logins(f, directory)
        self.over, self.record, self.typed, self.error = False, None, None, None

    def ask(self, dev, *msg):
        self.f.packet(R.packet(dev, *msg))
        while not self.f.replies and not self.over:
            self.f.wait(0.05)
            self.f.idle()
        if self.over:
            raise EOFError
        raw = self.f.replies.pop(0)
        return fep.unpack_message(raw[8:])

    def run(self):
        try:
            self.session()
        except EOFError:
            pass
        except Exception as e:
            self.error = e

    def session(self):
        ask, jis = self.ask, fep.jis
        for dev, name in ((23, fep.REPLIER), (24, fep.SERVER)):
            ask(dev, 601, b'', b'', b'', jis(name))
        ask(24, 620, 0, jis('tcpip'))
        ni = ask(24, 620, 1, jis('  '))[1]
        ident, n = ni[:2], struct.unpack('>5H', ni[2:12])
        self.record = fep.unjis(ni[12:])
        node = ni[12:12 + 2 * n[0]]
        ask(23, 620, 1, ident + jis('Login procedure starts.'))
        self.home = [
            ask(30, 601, node, jis('pmpsi'), jis('pmpsi'), jis(fep.USER_DEVICE)),
            ask(30, 620, 0, R.word(5) + R.word(5) + jis('pmpsipmpsi')), ask(30, 60)]
        self.attributes = ask(31, 240, node)
        ask(32, 104, node, jis('pmpsi'), jis('pmpsi'))
        ask(32, 127, 200, 200, 47, 14)
        ask(32, 130, jis('PIMOS CONSOLE'))
        ask(32, 132, jis('font:test_11.font'))
        ask(32, 143)
        ask(23, 620, 1, ident + jis('Good luck!\n'))
        ask(23, 620, 2, ident)
        while True:
            ask(32, 111, jis('Shell>> '))
            got = ask(32, 110)
            if got == [R.DISCONNECTED]:
                return                  # the user's PSI has ended
            self.typed = fep.unjis(got[1])
            ask(32, 111, jis('Number of node = 1\n'))


class Login(unittest.TestCase):
    def test_replay(self):
        with open(L.TAPE) as f:
            answer = L.from_tape(json.load(f)['exchanges'])
        fe, user = T.run(*L.login(answer))
        self.assertEqual(answer.left, [])
        self.assertIn('Your request is accepted.', user.wrote)
        self.assertIn('OK. Your initial program starts.', user.wrote)
        self.assertEqual(user.shots['login_2_cn'][:4], b'\x89PNG')

    def test_user(self):
        net = tempfile.mkdtemp()
        pimos = Pimos(net)
        pimos.start()
        end = time.monotonic() + 5
        while pimos.f.logins.n is None and time.monotonic() < end:
            time.sleep(0.01)
        try:
            self.assertIsNotNone(pimos.f.logins.n, 'no login service')
            user, = T.run(L.user_psi(net))
            end = time.monotonic() + 5
            while pimos.typed is None and time.monotonic() < end:
                time.sleep(0.05)
        finally:
            pimos.over = True
            pimos.join(10)
            pimos.f.logins.close()
        self.assertIsNone(pimos.error)
        self.assertEqual(pimos.record, 'icpsi123' 'pmpsi' 'pmpsi' 'pimos')
        self.assertEqual(pimos.typed, 'cn')
        self.assertEqual(pimos.home[2], [1])
        # the held front end's own answer to 240, its version's among them
        self.assertEqual([fep.unjis(x) if isinstance(x, bytes) else x for x in pimos.attributes[2:7]],
                         ['SIMPOS V7', 'icpsi123', 'V0.45', '>', '.'])
        self.assertIn('Good luck!', user.wrote)


if __name__ == '__main__':
    unittest.main()
