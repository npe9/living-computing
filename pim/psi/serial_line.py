#!/usr/bin/env python3
"""The PSI's RS-232C line for psi/standin/rs232c.esp (2026-12-27, OURS;
psi/readme/rs232c.md).

    python3 -I psi/serial_line.py far [PATH]     the far end of GOG's line, at
        the terminal: PATH the pseudo-terminal a session printed.  Type
        `X Y` or `pass`; the moves GOG sends are printed.

The class rs232c is lost and no document found describes it; its messages
are taken from the one held caller (rs232c.esp's header).  What carries the
characters is OURS.  $SIMPOS_RS232C (or Machine.serial, set by a caller)
chooses it:
    pty          a new host pseudo-terminal; its far end's path is printed
                 on stderr at the open
    pty:LINK     the same, with a symbolic link LINK to the far end
    /dev/...     that host device or pseudo-terminal, opened as it is
    (nothing)    a pair in memory nobody is at the other end of: what is
                 sent is kept, nothing ever comes
The mode set_mode/6 gives is put on the device with termios (speed, 7 or 8
data bits, parity, stop bits; a Linux pseudo-terminal keeps the speed
alone); on a pair only the data bits count.  With 7
data bits a character's eighth bit is not sent, as on a real line.
"""
import collections
import os
import select
import sys
import time

WAIT_S = 0.2        # OURS: a look at a host device waits so long for a character


class End:
    """One end of a pair in memory.  FAR(byte) is called for each byte that
    arrives, when given: a far end played by a program."""

    def __init__(self, far=None):
        self.came = collections.deque()
        self.other = None
        self.far = far
        self.mode = None
        self.is_open = False
        self.log = []           # every byte sent from this end

    def open(self, mode):
        self.mode, self.is_open = mode, True

    def close(self):
        self.is_open = False

    def send(self, b):
        self.log.append(b)
        self.other.came.append(b)
        if self.other.far is not None:
            self.other.far(self.other.came.popleft())

    def get(self):
        return self.came.popleft() if self.came else None


def pair(far=None):
    """Two ends joined; FAR plays the second one, byte by byte."""
    a, b = End(), End(far)
    a.other, b.other = b, a
    return a, b


class Tty:
    """A host terminal device, or (PATH None) a new pseudo-terminal."""

    def __init__(self, path=None, link=None):
        self.path, self.link = path, link
        self.fd = self.slave = None
        self.mode = None
        self.is_open = False
        self.log = []

    def open(self, mode):
        if self.fd is None:
            if self.path is None:
                import pty
                self.fd, self.slave = pty.openpty()
                name = os.ttyname(self.slave)
                if self.link:
                    if os.path.islink(self.link):
                        os.unlink(self.link)
                    os.symlink(name, self.link)
                sys.stderr.write('[rs232c: the far end of the line is %s]\n' % (self.link or name))
            else:
                self.fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY)
        set_termios(self.slave if self.slave is not None else self.fd, mode)
        self.mode, self.is_open = mode, True

    def close(self):
        """The line closed; a pseudo-terminal is kept (a second open of the
        same game finds the far end still there)."""
        self.is_open = False

    def hang_up(self):
        for fd in (self.fd, self.slave):
            if fd is not None:
                os.close(fd)
        self.fd = self.slave = None
        if self.link and os.path.islink(self.link):
            os.unlink(self.link)

    def send(self, b):
        self.log.append(b)
        os.write(self.fd, bytes([b]))

    def get(self, wait=WAIT_S):
        if select.select([self.fd], [], [], wait)[0]:
            d = os.read(self.fd, 1)
            return d[0] if d else None
        return None


def set_termios(fd, mode):
    import termios
    speed, bits, parity, kind, stop = mode
    a = termios.tcgetattr(fd)
    a[0] = a[1] = a[3] = 0                          # raw: no echo, no translation
    a[2] = termios.CREAD | termios.CLOCAL | {7: termios.CS7, 8: termios.CS8}[bits]
    if parity == 'on':
        a[2] |= termios.PARENB | (termios.PARODD if kind == 'odd' else 0)
    if stop == 2:
        a[2] |= termios.CSTOPB
    a[4] = a[5] = getattr(termios, 'B%d' % speed)
    a[6][termios.VMIN], a[6][termios.VTIME] = 1, 0
    try:
        termios.tcsetattr(fd, termios.TCSANOW, a)
    except termios.error:
        # Linux: a pseudo-terminal has 8 bits and no parity (EINVAL)
        if not os.ttyname(fd).startswith('/dev/pts/'):
            raise
        a[2] = termios.CREAD | termios.CLOCAL | termios.CS8
        termios.tcsetattr(fd, termios.TCSANOW, a)


SPEEDS = (300, 600, 1200, 2400, 4800, 9600, 19200)     # OURS: what is taken


def line(m):
    """The run's line."""
    ln = getattr(m, 'serial', None)
    if ln is None:
        w = os.environ.get('SIMPOS_RS232C') or ''
        if w == 'pty' or w.startswith('pty:'):
            ln = Tty(link=w[4:] or None)
        else:
            ln = Tty(w) if w else pair()[0]
        m.serial = ln
    return ln


def install(models, kl0):
    """The Machine models of simpos##rs232c's line_* (kl0.py's table)."""
    def value(x):
        x = kl0.deref(x)
        return x.name if isinstance(x, kl0.Atom) else x

    def line_open(m):
        """OURS: the host line opened in the mode given."""
        mode = tuple(value(m.x[i]) for i in range(5))
        speed, bits, parity, kind, stop = mode
        if speed not in SPEEDS or bits not in (7, 8) or parity not in ('on', 'off') \
                or kind not in ('even', 'odd') or stop not in (1, 2):
            raise kl0.Refusal('not stood in', 'rs232c set_mode/6: the mode %r' % (mode,))
        line(m).open(mode)
        m.proceed()

    def line_close(m):
        """OURS: the host line closed."""
        line(m).close()
        m.proceed()

    def line_send(m):
        """OURS: one character onto the host line."""
        code, ln = value(m.x[0]), line(m)
        if not isinstance(code, int) or not 0 <= code <= 255:
            raise kl0.Refusal('not stood in', 'rs232c send/2 of %r (the held caller sends character codes)' % (code,))
        ln.send(code & (0x7f if ln.mode[1] == 7 else 0xff))
        m.proceed()

    def line_get(m):
        """OURS: the next character off the host line; fails when none is there."""
        b = line(m).get()
        if b is None:
            return m.fail()
        if m.unify(m.x[0], b & (0x7f if line(m).mode[1] == 7 else 0xff)):
            return m.proceed()
        return m.fail()
    for name, arity, f in (('line_open', 6, line_open), ('line_close', 1, line_close),
                           ('line_send', 2, line_send), ('line_get', 2, line_get)):
        models[('simpos##rs232c', 'instance', name, arity)] = f


# the far end of GOG's line --------------------------------------------------

class GogFar:
    """The other player on GOG's line, speaking the protocol of the held
    RS232C.ESP from its far side: a move is sent as `X1 X2 space Y1 Y2`
    and CR, "00 00" a pass, and the receiver sends every character back.
    MOVES: its answers, in order, each (x, y) or 'pass'.  For End.far."""

    def __init__(self, moves=()):
        self.end = None
        self.moves = list(moves)
        self.got = []           # the moves received
        self.text = []
        self.out = []           # characters still to send, each after its echo
        self.waiting = None     # the character whose echo is awaited
        self.bad = []           # echoes that differ

    def __call__(self, b):
        if self.waiting is not None:
            if b != self.waiting:
                self.bad.append((self.waiting, b))
            self.waiting = None
            return self.next()
        self.end.send(b)        # "jyushin no kakunin": the echo
        if b != 13:
            self.text.append(b)
            return None
        self.got.append(parse(self.text))
        self.text = []
        if self.moves:
            self.out = move_codes(self.moves.pop(0))
            self.next()

    def next(self):
        if self.out:
            self.waiting = self.out.pop(0)
            self.end.send(self.waiting)


def move_codes(move):
    x, y = (0, 0) if move == 'pass' else move
    return list(('%02d %02d' % (x, y)).encode()) + [13]


def parse(codes):
    x, y = (int(p) for p in bytes(codes).decode('ascii').split(' '))
    return 'pass' if (x, y) == (0, 0) else (x, y)


def gog_line(moves=()):
    """-> (GOG's end, the far player): a pair for Machine.serial."""
    far = GogFar(moves)
    a, b = pair(far)
    far.end = b
    return a, far


def main(argv):
    if argv[:1] != ['far'] or len(argv) != 2:
        print(__doc__)
        return 2
    t = Tty(argv[1])
    t.open((2400, 7, 'on', 'even', 1))

    def one():
        while True:
            b = t.get(1.0)
            if b is not None:
                return b

    text = []
    while True:
        sys.stdout.write('your move (X Y, pass, or empty to wait for theirs): ')
        sys.stdout.flush()
        s = sys.stdin.readline()
        if not s:
            return 0
        s = s.strip()
        if s:
            for c in move_codes('pass' if s == 'pass' else tuple(int(v) for v in s.split())):
                t.send(c)
                if one() != c:
                    print('(the echo differed)')
        text = []
        while True:
            b = one()
            t.send(b)
            if b == 13:
                break
            text.append(b)
        print('they play %s' % (parse(text),))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
