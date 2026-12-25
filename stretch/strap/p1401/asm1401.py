#!/usr/bin/env python3
"""asm1401.py -- a small assembler for the 1401 programs of decks/p1401, and
their self-loading decks.

    ./asm1401.py FILE.s1401 [--deck OUT] [-l]      -l prints the listing

OURS, "Autocoder style": the mnemonics are Autocoder's and A24-3071's; a label
in columns 1-8, the operation in 10-13, operands from 15 to the first blank,
then a comment.  It is not IBM's Autocoder and does not claim its columns.

A label on an instruction is its operation code's address; on a DCW, DC or DSA
its LOW-order (units) position, as a 1401 addresses a field.  Operands: symbols,
numbers, + and -.  Statements:

  ORG a          EQU a (label)        DS n     n positions, nothing loaded
  DCW @text@     a constant with a word mark; #n blanks;  DC the same without
  DSA a          a three-character address constant with a word mark
  CALL S         MCW =the next address,SX+3 and B S: a subroutine S, which ends
                 with SX, a B whose address is filled in.  The 1401 of
                 C22-6678-1 p.6 has no STORE B-ADDRESS REGISTER.  The address
                 constants of the CALLs follow the program's last line
  END a          the program's first instruction
  #S             in an operand: the number of characters in constant S

THE DECK.  Two cards clear storage from 3,999 to 100 and set the loader's word
marks; then a card for at most 39 characters: 1-39 the characters, moved by
LOAD at 040; 047, 054, 061 set (or clear) six more word marks; 068 reads the
next card and branches to 040; 72-80 are the program's name and the card's
number.  The last card clears nothing and branches to the program.  OURS too; the
manual's own scheme is A24-1403-5 pp.164-165.
"""
import os
import re
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from p1401 import bcd                                                     # noqa: E402

SIZE = 4000
# mnemonic: (operation code, d-character or None, operands as address/d/unit/register)
OPS = {
    "SW": (",", None, "ab"), "CW": (")", None, "ab"), "CS": ("/", None, "ab"),
    "MCW": ("M", None, "ab"), "LCA": ("L", None, "ab"), "MN": ("D", None, "ab"), "MZ": ("Y", None, "ab"),
    "A": ("A", None, "ab"), "C": ("C", None, "ab"), "B": ("B", None, "a"), "H": (".", None, "a"), "NOP": ("N", None, "ab"),
    "BU": ("B", "/", "a"), "BLC": ("B", "A", "a"), "BER": ("B", "L", "a"), "BEF": ("B", "K", "a"),
    "BIN": ("B", None, "ad"), "BCE": ("B", None, "abd"),
    "R": ("1", None, "a"), "W": ("2", None, "a"), "RCB": ("1", "C", "a"), "PCB": ("4", "C", "a"),
    "SS": ("K", None, "d"), "CC": ("F", None, "d"),
    "MBD": ("M", "A", "ab"), "MBC": ("M", "B", "ab"),
    "RT": ("M", "R", "Ub"), "WT": ("M", "W", "Ub"), "RTB": ("M", "R", "Bb"), "WTB": ("M", "W", "Bb"),
    "BSP": ("U", "B", "U"), "SKP": ("U", "E", "U"), "WTM": ("U", "M", "U"), "RWD": ("U", "R", "U"), "RWU": ("U", "U", "U"),
}


class AsmError(Exception):
    pass


def address(v):
    """Three characters: thousands in the zone over the hundreds."""
    if not 0 <= v < SIZE:
        raise AsmError(f"address {v} is not in 4,000 positions")
    d = [bcd.CODE[c] for c in "%03d" % (v % 1000)]
    zone = v // 1000
    if zone:
        d[0] = zone << 4 | d[0]
    return d


def split(line):
    """(label, operation, operands, comment)."""
    rest, out, lit = line[14:], "", False
    for c in rest:
        if c == "@":
            lit = not lit
        elif c == " " and not lit:
            break
        out += c
    if lit:
        raise AsmError("a literal without its second @: " + line)
    if line[8:9].strip() or line[13:14].strip():
        raise AsmError("columns 9 and 14 are blank: " + line)
    return line[:8].strip(), line[9:13].strip(), out, rest[len(out):].strip()


class Program:
    def __init__(self, path):
        self.ends = []
        self.path, self.name = path, os.path.basename(path).split(".")[0].upper()
        self.mem, self.sym, self.start, self.listing = {}, {}, None, []
        with open(path) as fh:
            self.lines = [l.rstrip("\n") for l in fh]
        for final in (False, True):
            self.final, self.at, self.calls = final, 0, []
            for no, line in enumerate(self.lines, 1):
                if not line.strip() or line[0] == "*":
                    if final:
                        self.listing.append((None, "", line))
                    continue
                try:
                    label, op, args, _comment = split(line)
                    here, chars = self.statement(label, op, args)
                except (AsmError, KeyError, ValueError) as e:
                    raise AsmError(f"{path}:{no}: {e}: {line.strip()}") from None
                if final:
                    self.listing.append((here, bcd.text(chars), line))
                    if op == "CALL":
                        self.ends.append((no, here + 7, 4, "B"))
                    elif op in OPS:
                        self.ends.append((no, here, len(chars), OPS[op][0]))
        for no, at, n, code in self.ends:       # A24-1403-5 p.15
            c, mark = self.mem.get(at + n, (0, False))
            if not mark and not (code == "B" and n == 4 and c == 0) and not (code in ",/" and n == 7):
                raise AsmError(f"{path}:{no}: no word mark after the instruction")
        if self.start is None:
            raise AsmError(path + ": no END")

    def value(self, s):
        total, sign = 0, 1
        for t in re.findall(r"[+-]|[^+-]+", s):
            if t in "+-":
                sign = 1 if t == "+" else -1
            else:
                if not t.isdigit() and t not in self.sym:
                    if self.final:
                        raise AsmError("no symbol " + t)
                    return 0
                total += sign * (int(t) if t.isdigit() else self.sym[t])
                sign = 1
        return total

    def emit(self, chars, mark):
        here = self.at
        for k, c in enumerate(chars):
            if self.final:
                if self.at + k in self.mem:
                    raise AsmError(f"position {self.at + k} is loaded twice")
                if self.at + k < 81:
                    raise AsmError("001-080 cannot be loaded: the loader reads its cards there")
                self.mem[self.at + k] = (c, mark and k == 0)
        self.at += len(chars)
        return here, chars

    def label(self, name, v):
        if name:
            if not self.final and name in self.sym:
                raise AsmError("defined twice: " + name)
            self.sym[name] = v

    def statement(self, label, op, args):
        m = re.fullmatch(r"(DCW|DC)", op)
        if op in ("ORG", "EQU", "DS", "END"):
            v = self.value(args)
            if op == "ORG":
                self.at = v
            elif op == "EQU":
                if self.final and v < 0:
                    raise AsmError(f"{label} is {v}")
                self.label(label, v)
            elif op == "DS":
                self.label(label, self.at + v - 1)
                self.at += v
            else:
                self.start = v
                for k, back in enumerate(self.calls):
                    self.label(f".{k}", self.at + 2)
                    self.emit(address(back), True)
            return self.at, []
        if m or op == "DSA":
            if op == "DSA":
                chars = address(self.value(args) % SIZE)
            elif args[:1] == "#":
                chars = [0] * int(args[1:])
            else:
                chars = [bcd.CODE[c] for c in args[1:-1]]
            if bcd.SUBSTITUTE in chars:
                raise AsmError("the A bit alone cannot be punched")
            self.label(label, self.at + len(chars) - 1)
            self.label(label and "#" + label, len(chars))
            return self.emit(chars, op != "DC" and not op.startswith("DC") or m and m[1] == "DCW")
        self.label(label, self.at)
        if op == "CALL":
            self.calls.append(self.at + 11)
            here, one = self.emit([bcd.CODE["M"]] + address(self.value(".%d" % (len(self.calls) - 1))) + address(self.value(args + "X+3")), True)
            return here, one + self.emit([bcd.CODE["B"]] + address(self.value(args)), True)[1]
        code, d, form = OPS[op]
        chars, a = [bcd.CODE[code]], [x for x in re.split(r",(?!$)", args) if x] if args else []
        for f in form:
            if f in "UB":
                if op in ("RT", "WT", "RTB", "WTB") or f == "U":
                    chars += [bcd.CODE["%"], bcd.CODE[f], bcd.CODE[a.pop(0)]]
            elif f == "d":
                if len(a) == 1 and re.fullmatch("@.@", a[0]):
                    a[0] = a[0][1]
                if len(a) != 1 or len(a[0]) != 1:
                    raise AsmError("a d-character is needed")
                chars.append(bcd.CODE[a.pop(0)])
            elif a:
                chars += address(self.value(a.pop(0)))
        if a:
            raise AsmError("too many operands")
        if d:
            chars.append(bcd.CODE[d])
        return self.emit(chars, True)

    # -- the deck -----------------------------------------------------------
    def fields(self):
        """The image cut for the cards: (first position, codes, [marks], [no marks])."""
        out, spots = [], sorted(self.mem)
        k = 0
        while k < len(spots):
            j = k
            marks = []
            while j < len(spots) and spots[j] == spots[k] + j - k and j - k < 39:
                if j > k and self.mem[spots[j]][1]:
                    if len(marks) == (6 if self.mem[spots[k]][1] else 4):
                        break
                    marks.append(spots[j])
                j += 1
            wm = self.mem[spots[k]][1]
            out.append((spots[k], [self.mem[x][0] for x in spots[k:j]], marks, [] if wm else [spots[k]]))
            k = j
        return out

    def deck(self):
        A = lambda v: address(v)
        T = lambda s: [bcd.CODE[c] for c in s]
        cards = []

        def put(data, at40, fill=None):
            cards.append(data + [0] * (39 - len(data)) + at40 + [0] * (32 - len(at40)) + T(self.name[:5].ljust(5) + "%04d" % (len(cards) + 1)))

        two = lambda op, a, b: T(op) + A(a) + A(b)
        go = T("1") + A(40)
        # Card 1: 001, 008, 015, 022, 029 set the marks; 036 reads card 2 to 040.
        cards.append(two(",", 8, 15) + two(",", 22, 29) + two(",", 40, 47) + two(",", 54, 61) + two(",", 68, 36) + go + [0] * 32
                     + T(self.name[:5].ljust(5) + "0001"))
        put([], two(",", 72, 72) + two(")", 8, 15) + two(")", 22, 29) + two(")", 36, 36) + go)
        # The clearing loop, run at 100: MCW, CS, A, C, BU, then the next card.
        loop = two("M", 136, 110) + T("/000") + two("A", 139, 136) + two("C", 142, 136) + T("B") + A(100) + T("/") + go
        for at, chars, marks in ((100, loop, [107, 111, 118, 125, 130]), (134, A(3999) + A(3900) + A(199), [137, 140])):
            m = (marks + [marks[-1]] * 6)[:6]
            put(chars, two("L", len(chars), at + len(chars) - 1) + two(",", *m[:2]) + two(",", *m[2:4]) + two(",", *m[4:]) + go)
        # Run it; it comes back by reading the next card to 040.
        put([], T("B") + A(100))
        put([], T("/") + A(47) + A(199) + two(",", 47, 47) + two(",", 47, 47) + two(",", 47, 47) + go)
        for first, chars, marks, clear in self.fields():
            m = (marks + [marks[-1] if marks else first] * 6)[:4 if clear else 6]
            if clear and not marks:
                m = [40] * 4                    # nothing to set: a mark that is there
            at40 = two("L", len(chars), first + len(chars) - 1) + two(",", *m[:2]) + two(",", *m[2:4])
            at40 += two(")", clear[0], clear[0]) if clear else two(",", *m[4:])
            put(chars, at40 + go)
        put([], T("B") + A(self.start))
        return [[bcd.punches(c) for c in k] for k in cards]


def main():
    p = Program(sys.argv[1])
    if "-l" in sys.argv:
        for at, chars, line in p.listing:
            print(f"{'' if at is None or not chars else '%04d' % at:4}  {chars[:16]:16}  {line}")
    if "--deck" in sys.argv:
        with open(sys.argv[sys.argv.index("--deck") + 1], "w") as fh:
            fh.write("".join("".join("%04o" % c for c in k) + "\n" for k in p.deck()))
    print(f"{p.name}: {len(p.mem)} positions loaded, {len(p.deck())} cards", file=sys.stderr)


if __name__ == "__main__":
    main()
