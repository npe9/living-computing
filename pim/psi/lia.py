#!/usr/bin/env python3
"""The simulated LIA medium of docs/lia_net.md §7.2 (2026-12-27).  OURS: a
stand-in for the coaxial cables, transceivers, LIAs and bridges of PSI-net,
which are hardware (TM-401 PDF p3-5) and of which no interface document is
held.

    python3 -I psi/lia.py --hosts N [--port P] [--bridge 89:8A] [--log FILE]
        a medium for N hosts on 127.0.0.1; prints its port and, at the end,
        its log (the NCLIA's role in 4D-8: configuration and logs)

A host (psi/lianet.py) connects by TCP to 127.0.0.1 and tells its place, the
three numbers of nclia.dat (Net_No, LIA_No, Terminal_No).  Each message is
one line of JSON.  The medium looks at a frame's first four words only, the
two addresses (standin/lia_command.esp has the frame), and carries it to the
host of that place: within one network, or over the bridges given.  It does
not make delivery sure: that is the NCP's work (TM-401 PDF p5), and FAULT
drops, repeats or changes frames to test it.

The order is deterministic.  A host runs until all its processes wait, sends
what its LIB handler put out and says so.  The medium then lets ONE host go
on: the first with frames; or, with no frame anywhere, the one whose user
acts next (by the script's order); or, with no user either, the clock goes
on to the nearest time limit of any host's network timer.  With none of
these the run ends."""
import json
import socket
import struct
import sys
import threading

LOOPBACK = '127.0.0.1'
MAX_DATA = 1400                 # bytes in a packet (IPSJ 33rd 4D-8)
HEADER = 22                     # OURS (standin/lia_command.esp)
KINDS = ('', 'call', 'accepted', 'refused', 'call waits', 'data', 'prepare', 'datagram', 'ack',
         'disconnect', 'commit', 'abort')
PATIENCE = 3600                 # ticks the clock goes on with nothing else happening


class LiaError(Exception):
    pass


def decode(raw):
    """a frame's fields, for the log and the tests"""
    to, frm, kind, flags, tc, fc, seq, received, size = struct.unpack('>IIHHHHHHH', raw[:HEADER])
    return dict(to=to, frm=frm, kind=KINDS[kind], flags=flags, to_circuit=tc, from_circuit=fc, seq=seq,
                received=received, size=size, data=raw[HEADER:HEADER + size])


def place(address):
    """(Net_No, LIA_No, Terminal_No) of a process address"""
    return address >> 24, address >> 16 & 255, address >> 8 & 255


class Line:
    """one JSON object a line, over a socket"""

    def __init__(self, sock):
        self.sock, self.file = sock, sock.makefile('rw', encoding='ascii', newline='\n')

    def put(self, **kw):
        self.file.write(json.dumps(kw) + '\n')
        self.file.flush()

    def get(self):
        line = self.file.readline()
        if not line:
            raise LiaError('the other end has gone')
        return json.loads(line)

    def close(self):
        for x in (self.file, self.sock):
            try:
                x.close()
            except OSError:
                pass


class Medium:
    """HOSTS: how many connect before the run starts.  BRIDGES: pairs of
    Net_No a BRG joins.  FAULT(n, raw) -> the frames to carry in place of
    frame number n (from 0), [] to lose it."""

    def __init__(self, hosts, bridges=(), fault=None, port=0):
        self.n, self.bridges, self.fault = hosts, [tuple(b) for b in bridges], fault
        self.log, self.clock, self.error = [], 0, None
        self.server = socket.create_server((LOOPBACK, port))
        self.port = self.server.getsockname()[1]
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()
        return self

    def joined(self, a, b):
        seen, todo = {a}, [a]
        while todo:
            x = todo.pop()
            for p in self.bridges:
                for u, v in (p, p[::-1]):
                    if u == x and v not in seen:
                        seen.add(v)
                        todo.append(v)
        return b in seen

    def serve(self):
        lines = []
        try:
            for _ in range(self.n):
                s, _peer = self.server.accept()
                ln = Line(s)
                lines.append((ln.get(), ln))
            self.run(sorted(lines, key=lambda x: x[0]['hello']))
        except Exception as e:      # told to whoever waits in finish()
            self.error = e
        finally:
            for _h, ln in lines:
                ln.close()
            self.server.close()

    def run(self, lines):
        hosts = [dict(name=h['hello'], place=tuple(h['place']), line=ln, inbox=[]) for h, ln in lines]
        at = {h['place']: h for h in hosts}
        if len(at) != len(hosts):
            raise LiaError('two hosts at one place: %r' % sorted(h['place'] for h in hosts))
        for h in hosts:
            self.idle(h, at)
        quiet = 0
        while True:
            h = next((h for h in hosts if h['inbox']), None)
            if h:
                frames, h['inbox'] = h['inbox'], []
                h['line'].put(frames=[f.hex() for f in frames])
                self.idle(h, at)
                quiet = 0
                continue
            users = [h for h in hosts if h['user'] is not None]
            if users:
                h = min(users, key=lambda h: h['user'])
                h['line'].put(user=True)
                self.idle(h, at)
                quiet = 0
                continue
            limits = [h['next'] for h in hosts if h['next']]
            if not limits or quiet >= PATIENCE:
                break
            n = min(limits)
            self.clock, quiet = self.clock + n, quiet + n
            for h in [h for h in hosts if h['next']]:
                h['line'].put(tick=n)
                self.idle(h, at)
        for h in hosts:
            h['line'].put(end=True)

    def idle(self, h, at):
        """H's next `idle`: its frames, carried; its user and its limit"""
        got = h['line'].get()
        h['user'], h['next'] = got['user'], got['next']
        for hexa in got['frames']:
            raw = bytes.fromhex(hexa)
            f = decode(raw)
            if f['size'] > MAX_DATA or len(raw) != HEADER + (f['size'] + 1) // 2 * 2:
                raise LiaError('a frame of %d bytes that says %d' % (len(raw), f['size']))
            n = len(self.log)
            out = [raw] if self.fault is None else list(self.fault(n, raw))
            to = place(f['to'])
            there = at.get(to)
            if there is None or not self.joined(place(f['frm'])[0], to[0]):
                out, there = [], None
            self.log.append(dict(f, n=n, clock=self.clock, host=h['name'], raw=raw, carried=len(out),
                                 there=there and there['name']))
            for r in out:
                there['inbox'].append(r)

    def finish(self, timeout=None):
        if self.thread:
            self.thread.join(timeout)
        if self.error:
            raise self.error
        return self.log


def log_line(e):
    return '%4d %5ds %-10s %-10s > %-10s %d>%d seq %d, %d bytes%s' % (
        e['n'], e['clock'], e['kind'], e['host'], e['there'] or 'nobody', e['from_circuit'], e['to_circuit'],
        e['seq'], e['size'], '' if e['carried'] == 1 else ' (carried %d times)' % e['carried'])


def main(argv):
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    if '--hosts' not in argv:
        print(__doc__)
        return 2
    bridges = [tuple(int(x, 16) for x in argv[i + 1].split(':')) for i, a in enumerate(argv) if a == '--bridge']
    m = Medium(int(opt('--hosts')), bridges, port=int(opt('--port', 0)))
    print('LIA medium on %s port %d' % (LOOPBACK, m.port), flush=True)
    m.serve()
    text = '\n'.join(log_line(e) for e in m.log)
    if opt('--log'):
        with open(opt('--log'), 'w') as f:
            f.write(text + '\n')
    else:
        print(text)
    if m.error:
        raise m.error
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
