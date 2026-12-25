"""machine.py -- the peripheral side of a 1401 system for the executable
specifications of programs.py: 1402 reader and punch, 1403, 729 tapes, the
console's halts, and the operator.  No storage and no instructions; those are
emu1401/, which reports the same record of a run in the same words.

FAULTS are planned by count, so a run is repeatable: ("reader", n) the n-th
card read by the program checks; ("punch", n), ("print", n) likewise;
("write", unit, n) and ("readtape", unit, n) the n-th WRITE or READ of data on
that unit; ("spot", unit, n): the reflective spot is after the first n blocks.

THE OPERATOR is a list of answers, one for each halt: "start"; "back N; start"
puts the last N cards from the stacker back on top of the hopper; "drop N"
takes N cards from the hopper; "mount U FILE" (or a list of blocks).  When the
answers are used up the run ends at that halt.
"""
from .bcd import SUBSTITUTE, hashed, text
from .tape import MARK, Block


class Stop(Exception):
    """The run is over: a halt nobody answers, or the machine hangs."""


class Unit:
    def __init__(self, blocks=()):
        self.blocks, self.at, self.ready = list(blocks), 0, True


class Machine:
    def __init__(self, cards, tapes=(), faults=(), operator=(), switch_a=True):
        self.hopper, self.pos = [list(c) for c in cards], 0
        self.units = {u: Unit(b) for u, b in dict(tapes).items()}
        self.faults, self.count = set(faults), {}
        self.operator, self.switch_a = list(operator), switch_a
        self.paper, self.punched, self.read_pockets, self.halts, self.removed = [], [], [], [], []

    def _fault(self, *what):
        n = self.count[what] = self.count.get(what, 0) + 1
        return what + (n,) in self.faults

    # -- 1402 ---------------------------------------------------------------
    def last_card(self):
        return self.switch_a and self.pos >= len(self.hopper)

    def read_card(self):
        """(columns, BCD image, reader check)."""
        if self.pos >= len(self.hopper):
            self.hang("the reader is empty")
        c = self.hopper[self.pos]
        self.pos += 1
        self.read_pockets.append("NR")
        return c, [hashed(x) for x in c], self._fault("reader")

    def read_pocket(self, name):
        self.read_pockets[-1] = name

    def punch(self, cols):
        """Punch a card; it lies in the feed, for pocket NP unless one is
        selected, until the next card is fed (its pocket is "feed" till then)."""
        if self.punched and self.punched[-1][1] == "feed":
            self.punched[-1][1] = "NP"
        self.punched.append([list(cols), "feed"])
        return self._fault("punch")

    def punch_pocket(self, name):
        self.punched[-1][1] = name

    # -- 1403 ---------------------------------------------------------------
    def print_line(self, codes):
        self.paper.append(("line", text(codes).rstrip()))
        return self._fault("print")

    def say(self, message, right=False):
        self.paper.append(("line", (message.rjust(132) if right else message).rstrip()))

    def carriage(self, d):
        self.paper.append(("carriage", d))

    # -- 729 ----------------------------------------------------------------
    def unit(self, u):
        t = self.units.get(u)
        if t is None or not t.ready:
            self.hang("tape unit %d is not ready" % u)
        return t

    def write(self, u, chars, even=False):
        """(tape error, end of reel)."""
        t = self.unit(u)
        bad = self._fault("write", u)
        if even:
            chars = [c or SUBSTITUTE for c in chars]
        t.blocks[t.at:] = [Block(chars, even, bad)]
        t.at += 1
        return bad, self._spot(u, t)

    def mark(self, u):
        t = self.unit(u)
        t.blocks[t.at:] = [MARK]
        t.at += 1
        return self._spot(u, t)

    def _spot(self, u, t):
        return any(f[:2] == ("spot", u) and t.at > f[2] for f in self.faults)

    def read_tape(self, u, even=False):
        """(characters or None at a tape mark, tape error)."""
        t = self.unit(u)
        if t.at >= len(t.blocks):
            self.hang("tape unit %d runs past the last block" % u)
        b = t.blocks[t.at]
        t.at += 1
        if b is MARK:
            return None, False
        bad = self._fault("readtape", u) or b.bad or b.even != even
        return [0 if even and c == SUBSTITUTE else c for c in b], bad

    def backspace(self, u):
        t = self.unit(u)
        t.at = max(0, t.at - 1)

    def erase(self, u):
        self.unit(u)

    def rewind(self, u, unload=False):
        t = self.unit(u)
        t.at, t.ready = 0, not unload

    # -- the console --------------------------------------------------------
    def halt(self, name):
        self.halts.append(name)
        if not self.operator:
            raise Stop(name)
        for a in self.operator.pop(0).split(";") if isinstance(self.operator[0], str) else self.operator.pop(0):
            w = a.split() if isinstance(a, str) else a
            if w[0] == "back":
                self.pos -= int(w[1])
            elif w[0] == "drop":
                self.pos += int(w[1])
            elif w[0] == "mount":
                u = int(w[1])
                if u in self.units:
                    self.removed.append(self.units[u].blocks)
                self.units[u] = Unit(w[2] if len(w) > 2 else ())
            elif w[0] != "start":
                raise ValueError(a)

    def hang(self, why):
        self.halts.append("HANG: " + why)
        raise Stop(why)

    def record(self):
        """What a run leaves, for a comparison."""
        return {"paper": self.paper, "punched": [(c, p) for c, p in self.punched], "read pockets": self.read_pockets,
                "halts": self.halts, "removed": self.removed, "tapes": {u: t.blocks for u, t in self.units.items()},
                "unloaded": sorted(u for u, t in self.units.items() if not t.ready)}
