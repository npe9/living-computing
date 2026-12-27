"""The PSI's RS-232C line: psi/standin/rs232c.esp, psi/serial_line.py,
psi/readme/rs232c.md.

The held cgs_rs232c (gog-esp RS232C.ESP) at both ends of a host
pseudo-terminal, a process each; the messages one by one on a pair in
memory; and GOG's whole game against the line's player (route line).
About 50 s.

Injections, OBSERVED 2026-12-27 (tools/injections/rs232c.json, run by
tools/inject_run.py in a private copy; all 10 caught):
  eighth_bit_sent: test_characters
  eighth_bit_kept: test_characters
  mode_not_kept: test_a_game_on_the_line, test_mode_and_open,
    test_the_held_class_talks_to_itself
  send_when_closed: test_characters
  get_data_never_waits: test_an_empty_line_waits
  close_does_nothing: test_mode_and_open
  any_mode_taken: test_a_mode_no_line_has
  far_end_no_echo: test_a_game_on_the_line
  older_bytes_refused: test_a_game_on_the_line
  line_not_modelled: test_a_game_on_the_line, test_a_mode_no_line_has,
    test_an_empty_line_waits, test_characters, test_mode_and_open,
    test_the_held_class_talks_to_itself
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import kl0 as K  # noqa: E402
import serial_line  # noqa: E402

MODE = (2400, 7, 'on', 'even', 1)


def machine(line):
    """A machine with the held cgs_rs232c on LINE.  -> (m, its instance)"""
    import espc
    import gog_esp
    m = K.fep_machine(max_steps=2000000)
    ts, failed = espc.compile_text(gog_esp.text('RS232C.ESP'), 'cgs')
    assert not failed and not any(t.refusals for t in ts), failed
    for t in ts:
        m.lib.add(t)
    m.serial = line
    return m, K.make_instance(m, 'cgs##cgs_rs232c')


def send(m, recv, name, *args):
    """-> the resolved arguments, None when it fails"""
    for _ in m.solve_send(recv, name, list(args) + [recv]):
        return [K.resolve(a) for a in args]
    return None


def move(x, y):
    return K.Vec([K.Atom('move'), x, y])


def far_end(path):
    """the child: the held class at the far end of PATH: a move received,
    one sent, a pass received"""
    m, g = machine(serial_line.Tty(path))
    send(m, g, 'open_rs232c')
    a = send(m, g, 'receive_rs232c', K.Var())
    send(m, g, 'send_rs232c', move(3, 17))
    b = send(m, g, 'receive_rs232c', K.Var())
    print(json.dumps([repr(a), repr(b), send(m, g, 'close_rs232c') is not None]))


class TheMessages(unittest.TestCase):
    def setUp(self):
        self.near, self.far = serial_line.pair()
        self.m, self.g = machine(self.near)
        self.r = send(self.m, K.ClassRef('simpos##rs232c'), 'create', K.Var())[0]

    def test_mode_and_open(self):
        send(self.m, self.r, 'set_mode', *(K.Atom(v) if isinstance(v, str) else v for v in MODE))
        self.assertFalse(self.near.is_open)
        send(self.m, self.r, 'open')
        self.assertEqual((self.near.is_open, self.near.mode), (True, MODE))
        send(self.m, self.r, 'close')
        self.assertFalse(self.near.is_open)

    def test_characters(self):
        self.assertIsNone(send(self.m, self.r, 'send', 65))         # not open
        send(self.m, self.r, 'open')
        send(self.m, self.r, 'send', 65)
        send(self.m, self.r, 'send', 0xc2)                          # 7 data bits
        self.assertEqual(list(self.far.came), [65, 0x42])
        for b in (49, 0xb2):
            self.far.send(b)
        got = [send(self.m, self.r, 'get_data', K.Var())[0] for _ in range(2)]
        self.assertEqual(got, [49, 50])

    def test_an_empty_line_waits(self):
        send(self.m, self.r, 'open')
        looks = []

        def get():                  # nothing three times, then a character
            looks.append(1)
            return 49 if len(looks) == 4 else None
        self.near.get = get
        self.assertEqual(send(self.m, self.r, 'get_data', K.Var()), [49])
        self.assertEqual(len(looks), 4)

    def test_a_mode_no_line_has(self):
        send(self.m, self.r, 'open')
        with self.assertRaises(K.Refusal):
            send(self.m, self.r, 'set_mode', 2400, 6, K.Atom('on'), K.Atom('even'), 1)


class TwoEnds(unittest.TestCase):
    def test_the_held_class_talks_to_itself(self):
        line = serial_line.Tty()
        line.open(MODE)
        self.addCleanup(line.hang_up)
        path = os.ttyname(line.slave)
        p = subprocess.Popen([sys.executable, '-I', os.path.abspath(__file__), 'far', path],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(p.kill)
        m, g = machine(line)
        send(m, g, 'open_rs232c')
        send(m, g, 'send_rs232c', move(16, 4))
        got = send(m, g, 'receive_rs232c', K.Var())
        send(m, g, 'send_rs232c', K.Atom('pass'))
        out, err = p.communicate(timeout=60)
        self.assertEqual(p.returncode, 0, err[-800:])
        self.assertEqual(repr(got), repr([move(3, 17)]))
        self.assertEqual(json.loads(out), [repr([move(16, 4)]), repr([K.Atom('pass')]), True])
        import termios
        self.assertEqual(termios.tcgetattr(line.slave)[4], termios.B2400)


class Gog(unittest.TestCase):
    def test_a_game_on_the_line(self):
        """white: IGO3 (`r`); black's moves go out, white's come in"""
        env = {k: v for k, v in os.environ.items() if k != 'SIMPOS_RS232C'}
        p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'gog_esp.py'), 'run', '--report',
                            '--route', 'line'], capture_output=True, text=True, timeout=400, env=env)
        lines = p.stdout.splitlines()
        self.assertIn('stop: would suspend: no process is ready: <simpos##process> is suspended', lines, p.stderr[-800:])
        rep = json.loads([x for x in lines if x.startswith('report: ')][0][8:])
        self.assertEqual(rep['line']['got'], [[10, 10], [4, 16]])
        self.assertEqual(rep['line']['bad'], [])
        self.assertEqual((tuple(rep['line']['mode']), rep['line']['open']), (MODE, True))
        self.assertEqual(bytes(rep['line']['sent']), b'10 10\r16 04\r04 16\r00 00\r')
        self.assertEqual(rep['info'].split('\n')[:5], [
            '1st move black ', '2nd move white ', '3rd move black ', '4th move white pass ', '5th move black '])
        self.assertEqual(len(rep['sounds']), 3)     # a stone each, none for the pass


if __name__ == '__main__':
    if sys.argv[1:2] == ['far']:
        far_end(sys.argv[2])
    else:
        unittest.main()
