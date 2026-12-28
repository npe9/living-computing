#!/usr/bin/env python3
"""The PIMOS file system's disk read without its KL1 code (OURS): the
layout of README.md, written a second time from FGCS'92 4.4-4.5 and
TM-1254 4.2, 4.7.

    python3 ref/pimosfs/pfs_check.py IMAGE [BLOCK] [--failed]
        check a volume, list it (--failed: it went through a failure once)
    python3 ref/pimosfs/pfs_check.py --crash JOURNAL [BLOCK]
        a stop after every write of the journal (demo.py --disk
        IMG,journal=FILE): each time the volume recovered and checked
    python3 ref/pimosfs/pfs_check.py --cut JOURNAL N[.K] IMAGE
        IMAGE as it is when only the first N writes were made, and of
        the next one K blocks

Checked: every file record and directory block well formed (tables 1 to
3); every name leads to a file and every file has as many names as its
link count says; the directories are one tree, "." and ".." right; no
block in two places; no block in use that the disk's free block map
gives as free; on a volume dismounted in order, no block missing from
both either, and nothing left in the logs.  --crash stops also inside
every write to a log area, and checks that an update is there whole or
not at all: only a whole write to a log changes what the volume holds.
Prints what is wrong; ends `pfs_check: PASS` or `pfs_check: FAIL`."""
import collections
import struct
import sys

PB = 512
HALF = 1 << 23


class Bad(Exception):
    pass


def newer(a, b):
    """a's block generation is no older than b's (24 bits, cyclic)"""
    return (a - b) % (1 << 24) < HALF


class Volume:
    def __init__(self, data, base=0, failed=False):
        """failed: the volume went through a failure once: blocks its
        maps had set aside may stay used, and the blocks of the torn
        update lie in the log till the next one"""
        self.d, self.base, self.wrong, self.failed = data, base, [], failed
        s = self.block(0)
        if s[:2] != b'PF':
            raise Bad('no PIMOS file system at block %d' % base)
        self.groups, self.size, self.logs, self.files, self.clean, self.root = struct.unpack('>6I', s[8:32])
        self.recover()
        self.records = {f: self.record(f) for f in range(self.groups * self.files)}
        self.walk()

    def block(self, n, count=1):
        a = (self.base + n) * PB
        return bytes(self.d[a:a + count * PB]).ljust(count * PB, b"\0")

    def bad(self, text):
        self.wrong.append(text)

    def start(self, g):
        return (4 + g * self.size) * 2

    def home(self, f):
        g, i = divmod(f, self.files)
        n = self.start(g) + self.logs + 2 + i // 4
        return self.block(n)[i % 4 * 128:][:128]

    # ---- the logs (FGCS'92 4.4.3)
    def recover(self):
        self.log, self.in_logs, self.incomplete = {}, 0, 0
        for g in range(self.groups):
            area = [self.block(self.start(g) + i) for i in range(self.logs)]
            gen = [a[0] & 63 for a in area]
            follows = {i: i % 63 + 1 for i in range(64)}
            down = [i + 1 for i in range(self.logs - 1) if gen[i] and gen[i] != gen[i + 1]
                    and (gen[i + 1] == 0 or follows[gen[i + 1]] == gen[i])]
            tail = down[0] if down else self.logs
            cut = set()
            i = (tail - 1) % self.logs
            while len(cut) < self.logs and gen[i] and not area[i][0] & 128:
                cut.add(i)
                i = (i - 1) % self.logs
            self.incomplete += len(cut)
            for i, a in enumerate(area):
                if gen[i] and i not in cut:
                    f, q = struct.unpack('>II', a[4:12])
                    key = (f, q) if a[0] & 64 else (f,)
                    b = int.from_bytes(a[1:4], 'big')
                    # (an equal number: the same contents)
                    if key not in self.log or newer(b, self.log[key][0]):
                        self.log[key] = b, a

    def newest(self, key, home):
        """the log's block if it is no older than the block in its place"""
        if key not in self.log:
            return home
        b, a = self.log[key]
        same = home[4:8] == a[4:8] and (len(key) == 1 or home[8:12] == a[8:12])
        if same and not newer(b, int.from_bytes(home[1:4], 'big')):
            return home
        if not same or home[4:] != a[4:len(home)]:
            self.in_logs += 1
        return a[:len(home)]

    def record(self, f):
        r = self.newest((f,), self.home(f))
        kp, links, uid, gid = struct.unpack('>4H', r[8:16])
        R = collections.namedtuple('R', 'kind perm links uid gid date ms length blocks map maps')
        date, ms = struct.unpack('>II', r[16:24])
        hi, lo, n = struct.unpack('>III', r[40:52])
        if kp >> 12 and struct.unpack('>I', r[4:8])[0] != f:
            self.bad('file %d: its record says %d' % (f, struct.unpack('>I', r[4:8])[0]))
        return R(kp >> 12, kp & 511, links, uid, gid, date, ms, hi << 32 | lo, n,
                 struct.unpack('>16I', r[52:116]), struct.unpack('>3I', r[116:128]))

    # ---- blocks, in smallest ones
    def take(self, b, n, what):
        g = (b - 4) // self.size
        off = b - 4 - g * self.size
        if not 0 <= g < self.groups or off < self.data_start():
            self.bad('%s: block %d is no data block' % (what, b))
            return
        for x in range(b, b + n):
            if x in self.used:
                self.bad('%s: block %d is also %s' % (what, x, self.used[x]))
            self.used[x] = what

    def data_start(self):
        return ((self.logs + 2 + self.files // 4) // 2 + 3) // 4 * 4

    def extents(self, f, r):
        """[(block number in the file, smallest block, size)]"""
        what = 'file %d' % f
        if r.blocks == 0:
            return []
        if r.blocks == 1:
            self.take(r.map[0], 1, what)
            return [(0, r.map[0], 1)]
        out = []

        def down(b, level, first):
            if not b:
                return
            self.take(b, 4, what)
            if level == 0:
                out.append((first, b, 4))
                return
            for i, x in enumerate(struct.unpack('>1024I', self.block(b * 2, 8))):
                down(x, level - 1, first + i * 1024 ** (level - 1))
        for i, b in enumerate(r.map):
            down(b, 0, i)
        for level, b, first in zip((1, 2, 3), r.maps, (16, 1040, 1049616)):
            down(b, level, first)
        return sorted(out)

    def contents(self, f):
        r = self.records[f]
        out = bytearray(r.length)
        for n, b, z in self.ext[f]:
            x = self.block(b * 2, z * 2)[:max(0, r.length - n * 4096)]
            out[n * 4096:n * 4096 + len(x)] = x
        return bytes(out)

    # ---- the directories
    def members(self, f, r):
        out = []
        for q in range(r.length // PB):
            b = r.map[q // 8]
            s = self.newest((f, q), self.block(b * 2 + q % 8))
            f0, q0, free = struct.unpack('>3I', s[4:16])
            if (f0, q0) != (f, q) or free > PB - 16:
                self.bad('directory %d: block %d is not its own (%d, %d)' % (f, q, f0, q0))
                continue
            at = 16
            if free == PB - 16:
                self.bad('directory %d: block %d is empty' % (f, q))
            while at < PB - free:
                n, x = struct.unpack('>II', s[at:at + 8])
                name = s[at + 8:at + 8 + n]
                if not 0 < n <= PB - 28 or at + 8 + (n + 3) // 4 * 4 > PB - free:
                    self.bad('directory %d: block %d: a record of length %d' % (f, q, n))
                    break
                out.append((name, x))
                at += 8 + (n + 3) // 4 * 4
        return out

    def walk(self):
        self.used, self.ext, self.dirs = {}, {}, {}
        names = collections.Counter()
        for f, r in self.records.items():
            if r.kind:
                self.ext[f] = self.extents(f, r)
                have = sum(z for _n, _b, z in self.ext[f])
                if r.kind == 1 and r.length > (1024 if r.blocks == 1 else have * 1024):
                    self.bad('file %d: %d bytes in %d blocks' % (f, r.length, r.blocks))
        dot, dots = b'\x21\x25', b'\x21\x25\x21\x25'
        self.paths = {}
        todo = [(self.root, self.root, '')]
        while todo:
            f, up, path = todo.pop()
            if f in self.dirs:
                self.bad('directory %d is in the tree twice' % f)
                continue
            r = self.records.get(f)
            if r is None or r.kind != 2:
                self.bad('%s: %d is no directory' % (path or '>', f))
                continue
            ms = self.members(f, r)
            self.dirs[f] = ms
            if [x for n, x in ms if n == dot] != [f] or [x for n, x in ms if n == dots] != [up]:
                self.bad('%s: "." or ".." is wrong: %r' % (path or '>', ms[:3]))
            if len(set(n for n, _x in ms)) != len(ms):
                self.bad('%s: a name twice' % (path or '>'))
            subs = 0
            for n, x in ms:
                if n in (dot, dots):
                    continue
                p = path + '>' + ''.join(chr(c) for c in n[1::2])
                k = self.records[x].kind if x in self.records else 0
                if k == 0:
                    self.bad('%s leads to no file (%d)' % (p, x))
                elif k == 2:
                    subs += 1
                    todo.append((x, f, p))
                else:
                    names[x] += 1
                self.paths[p] = x
            if r.links != 2 + subs:
                self.bad('%s: %d links, not %d' % (path or '>', r.links, 2 + subs))
        self.orphans = []
        for f, r in self.records.items():
            if r.kind == 2 and f not in self.dirs:
                self.bad('directory %d is in no directory' % f)
            if r.kind == 1 and r.links != names[f]:
                # (a file made by its number alone has no name: version 0.5)
                if not (names[f] == 0 and r.links == 1):
                    self.bad('file %d: %d links, %d names' % (f, r.links, names[f]))
            if r.kind == 1 and r.links == 0:
                self.orphans.append(f)
        self.maps()

    def maps(self):
        self.lost = 0
        for g in range(self.groups):
            fine, coarse = self.block(self.start(g) + self.logs), self.block(self.start(g) + self.logs + 1)
            for i in range(self.data_start(), self.size):
                b = 4 + g * self.size + i
                bit = fine[i // 8] >> (7 - i % 8) & 1 if self.clean else \
                    coarse[i // 32] >> (7 - i // 4 % 8) & 1
                if bit and b in self.used:
                    self.bad('block %d is free on the map and in %s' % (b, self.used[b]))
                if not bit and b not in self.used:
                    self.lost += 1
        if self.clean and self.lost and not self.failed:
            self.bad('%d blocks neither free nor used' % self.lost)
        if self.clean and (self.in_logs or self.incomplete and not self.failed or self.orphans):
            self.bad('dismounted with %d blocks in the logs, %d incomplete, files %r without a name'
                     % (self.in_logs, self.incomplete, self.orphans))

    def state(self):
        """the names and what they lead to: kind, links, length"""
        return tuple(sorted((p, x) + self.records[x][:3] + (self.records[x].length,)
                            for p, x in self.paths.items()))


def writes(path):
    with open(path, 'rb') as f:
        while True:
            head = f.read(8)
            if len(head) < 8:
                return
            at, n = struct.unpack('>II', head)
            yield at, f.read(n * PB)


def crash(path, base):
    """a stop after each write, and inside each write to a log area:
    (stops, volumes, states, wrong)"""
    image, last, wrong, stops, vols, states = bytearray(), None, [], 0, 0, 0
    for at, data in writes(path):
        end = max((base + 4) * PB, at * PB + len(data))
        if len(image) < end:
            image.extend(bytes(end - len(image)))
        n = len(data) // PB
        in_log = last is not None and last[1](at)
        for k in range(1 if in_log else n, n + 1):
            image[at * PB:at * PB + k * PB] = data[:k * PB]
            stops += 1
            # (the superblock is the last thing `format` writes; what was
            # there before counts for nothing)
            if at == base and data[:2] == b'PF' and data[24:28] == b'\0\0\0\1' and \
                    last is not None and last[0] is None:
                last = None
            if last is None and not (at == base and data[:2] == b'PF'):
                continue
            v = Volume(image, base)
            vols += 1
            here = 'after write %d (block %d, %d of %d)' % (stops, at, k, n)
            if v.wrong:
                wrong.append('%s: %s' % (here, '; '.join(v.wrong[:3])))
            s = v.state()
            if last is not None and s != last[0]:
                states += 1
                if not in_log:
                    wrong.append('%s: a write outside the logs changed what the volume holds' % here)
                elif k < n:
                    wrong.append('%s: half an update is there' % here)
            last = s, lambda x, v=v: (x - base - 8) // (v.size * 2) in range(v.groups) and \
                (x - base - 8) % (v.size * 2) < v.logs
    return stops, vols, states, wrong


def main(argv):
    if argv[:1] == ['--crash']:
        stops, vols, seen, wrong = crash(argv[1], int(argv[2]) if len(argv) > 2 else 0)
        for w in wrong[:10]:
            print(w)
        print('%d stops, %d volumes recovered, %d updates, %d wrong' % (stops, vols, seen, len(wrong)))
    elif argv[:1] == ['--cut']:
        image = bytearray(open(argv[3], 'rb').read())
        image[:] = bytes(len(image))
        n, _, part = argv[2].partition('.')
        for k, (at, data) in enumerate(writes(argv[1])):
            if k == int(n):
                data = data[:int(part or 0) * PB]
            if k <= int(n):
                image[at * PB:at * PB + len(data)] = data
        open(argv[3], 'wb').write(image)
        return 0
    else:
        rest = [a for a in argv if a != '--failed']
        v = Volume(open(rest[0], 'rb').read(), int(rest[1]) if len(rest) > 1 else 0, '--failed' in argv)
        wrong = v.wrong
        for p, x in sorted(v.paths.items()):
            r = v.records[x]
            print('%-20s %d %s %o %d links %d bytes' % (p, x, ' -d'[r.kind], r.perm, r.links, r.length))
        for w in wrong:
            print(w)
        print('%s, %d blocks in use, %d in the logs, %d incomplete' % (
            'dismounted' if v.clean else 'not dismounted', len(v.used), v.in_logs, v.incomplete))
    print('pfs_check: %s' % ('FAIL' if wrong else 'PASS'))
    return 1 if wrong else 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except Bad as e:
        sys.exit('pfs_check: FAIL: %s' % e)
