"""tape.py -- a seven-track tape as the 1401 sees it, and the 7030's reel image.

A tape is a list of blocks, each a list of six-bit characters and the parity it
was written in, or a tape mark.  On disk: SIMH's .tap framing (a little-endian
32-bit length before and after each block, the block padded to an even length,
0 for a tape mark), a byte a character with the check bit as 0100.  A format of
convenience, OURS; nothing of IBM's.

Even parity: a blank (no bits) is written as the A bit alone, and the A bit
alone is read as a blank (A24-1403-5 pp.53-54).  Odd parity: as in storage.

THE 7030 SIDE.  The emulator's and the model's reel image is 64-bit words with
no gaps (bsv/host_tape.c), a tape mark being the word 0F00...  The converter's
characters are packed from bit 0 (Reference Manual p.130), so a block of n
characters is ceil(6n/64) words, and w words are ceil(64w/6) characters
(C22-6678-1 p.39: 150 words are 1,600 characters, 151 are 1,611).  A label is
11 characters, two words, of which MCP reads the first (listing p.184 l.36).
Back again the block boundaries come from the emulator's TAPE_RECORD lines.
"""
import struct

MARK = None
MARK_WORD = 0x0F << 56


class Block(list):
    def __init__(self, chars, even=False, bad=False):
        super().__init__(chars)
        self.even, self.bad = even, bad

    def __eq__(self, other):
        return other is not None and list(self) == list(other) and (self.even, self.bad) == (other.even, other.bad)

    __hash__ = None


def save(path, blocks):
    with open(path, "wb") as fh:
        for b in blocks:
            if b is MARK:
                fh.write(bytes(4))
                continue
            data = bytes(c | (0x40 if (bin(c).count("1") & 1) != (not b.even) else 0) for c in b)
            n = struct.pack("<I", len(data))
            fh.write(n + data + bytes(len(data) & 1) + n)


def load(path):
    with open(path, "rb") as fh:
        d = fh.read()
    out, i = [], 0
    while i + 4 <= len(d):
        n = struct.unpack_from("<I", d, i)[0]
        i += 4
        if n == 0:
            out.append(MARK)
            continue
        data = d[i:i + n]
        i += n + (n & 1) + 4
        out.append(Block([c & 63 for c in data], even=bin(data[0]).count("1") % 2 == 0))
    return out


def to_words(blocks):
    """The 7030's reel image, a list of words."""
    out = []
    for b in blocks:
        if b is MARK:
            out.append(MARK_WORD)
            continue
        n = -(-6 * len(b) // 64)
        bits = 0
        for c in b:
            bits = bits << 6 | c
        bits <<= 64 * n - 6 * len(b)
        words = [bits >> 64 * (n - 1 - k) & (1 << 64) - 1 for k in range(n)]
        if MARK_WORD in words:
            raise ValueError("a data word that the reel image takes for a tape mark")
        out += words
    return out


def write_reel(path, blocks):
    with open(path, "wb") as fh:
        fh.write(b"".join(struct.pack(">Q", w) for w in to_words(blocks)))


def from_reel(path, records):
    """The tape a 7030 program wrote: `records` are (first word, words) of its
    WRITEs in the order given.  A WRITE at a place already written replaces
    what was there and after it.  The first block is the label: even parity
    (C22-6678-1 p.12, "Label -- High density, even parity")."""
    with open(path, "rb") as fh:
        d = fh.read()
    word = lambda i: int.from_bytes(d[8 * i:8 * i + 8], "big")
    keep = {}
    for first, n in records:
        keep = {f: k for f, k in keep.items() if f < first}
        keep[first] = n
    out, at = [], 0
    end = len(d) // 8
    while at < end:
        if at in keep:
            n = keep[at]
            bits = int.from_bytes(d[8 * at:8 * (at + n)], "big")
            m = -(-64 * n // 6)
            bits <<= 6 * m - 64 * n
            out.append(Block([bits >> 6 * (m - 1 - k) & 63 for k in range(m)], even=not out))
            at += n
        elif word(at) == MARK_WORD:
            out.append(MARK)
            at += 1
        else:
            break
    return out
