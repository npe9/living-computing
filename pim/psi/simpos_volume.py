#!/usr/bin/env python3
"""A SIMPOS disk volume in one image file (2026-12-27): the physical layer
under SIMPOS's tree, an option beside the host directory of
psi/simpos_disk.py, which stays the default.

No SIMPOS volume is held and no report prints a byte layout
(docs/simpos/layers/FORMATS.md 6), so an image made here is NOT one a PSI
could read.  Which parts, and what refers to what, follow the reports; every
offset and width is OURS.

STRUCTURE, from the reports (docs/simpos/subsystems/file_system.md 2.1-2.2):
  - pages of 1 KB, allocated in blocks of four (PROSE, TR-524 PDF p9);
  - a boot region (PROSE, TR-059 PDF p32-33), here block 0, empty;
  - the "system core" made when a volume is initialised: the volume label, a
    minimal file file, a free-block map file, a free file-file-record map
    file and a minimal root directory file (PROSE TRANSLATION, IPSJ 7G-2:
    versions 4 and 5 of SIMPOS, 1990);
  - the file file is a file of records, and its first record describes the
    file file itself (PRINTED, TR-059 Fig. 2.2).  A file has at least one
    record: the first half its attributes, the second half the numbers of
    its blocks; more numbers go in `map_record`s, also in the file file
    (7G-2).  The file file's own map is fixed in the system core (7G-2):
    its map records here are records 4 to 15;
  - the two free maps are bit maps (7G-2);
  - a directory is a file of records, an entry's name and attributes with
    the number of its file-file record (7G-2 Fig. 1);
  - a deleted entry can be undeleted until it is expunged (TR-524 Table 3
    names :delete, :undelete, :expunge);
  - blocks and records are looked for first after the file's own (blocks:
    7G-2, "near blocks the file owns");
  - the maps are written at each close, after the data (PROSE, TR-524 PDF
    p9-10, "on-close writing"): Volume.write and the rest end so.
The 1984 design (TR-059's region descriptors and multi-level page tables)
is older and is not followed.

OURS: words are 32 bits, high byte first.  Label (block 1): MAGIC (16
bytes), the volume id (16), then page size, pages a block, blocks, record
size, the block of record 0.  File record (256 bytes): in the first half
type (1 file, 2 directory, 3 system), the size in bytes, the time of
creation and of the last change (seconds, 1970), the next map record; in the
second 32 block numbers.  Map record: type 4, the next, 62 numbers.  Block
number 0 is none.  Directory entry (128 bytes): the record number, flags,
version (0 a directory), the name's length, the name in 16-bit JIS codes,
56 at most.  A held file removed by the user (simpos_disk.py `.removed`) is
an entry with no record (flag REMOVED).
Default size 38 MB, one of the "two 38 MB fixed disks" of a standard PSI
(PROSE TRANSLATION, TM-146 PDF p27).

    python3 -I psi/simpos_volume.py new IMAGE [--mb N] [--id NAME]
    python3 -I psi/simpos_volume.py ls | check | expunge IMAGE
    python3 -I psi/simpos_volume.py get IMAGE '>PATH.N'       its bytes to stdout
    python3 -I psi/simpos_volume.py import IMAGE DIRECTORY    a host-directory disk's files
    tools/simpos_live.py live --disk FILE.img                 SIMPOS on it (made if absent)
"""
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import simpos_disk as D  # noqa: E402

PAGE, PAGES = 1024, 4               # TR-524
BLOCK = PAGE * PAGES
RECORD, ENTRY = 256, 128
MAGIC = b'SIMPOS OURS 1\0\0\0'
DEFAULT_MB = 38                     # TM-146
FILE, DIRECTORY, SYSTEM, MAP = 1, 2, 3, 4
USED, IS_DIR, DELETED, REMOVED = 1, 2, 4, 8
FILE_FILE, BLOCK_MAP, RECORD_MAP, ROOT = 0, 1, 2, 3
FIXED = 16                          # records of the system core: 0-3, 4-15 the file file's map
IN_RECORD, IN_MAP, NAME = 32, 62, 56


class VolumeError(Exception):
    pass


class BitMap:
    """a free map file: one bit a block or record, 1 in use"""

    def __init__(self, data, count):
        self.bits, self.count = bytearray(data), count

    def get(self, n):
        return self.bits[n >> 3] >> (n & 7) & 1

    def set(self, n, v):
        if v:
            self.bits[n >> 3] |= 1 << (n & 7)
        else:
            self.bits[n >> 3] &= ~(1 << (n & 7))

    def find(self, near):
        """a free number, the first from NEAR on, else from the start"""
        for a, b in ((near, self.count), (0, near)):
            n = a
            while n < b:
                if n & 7 == 0 and self.bits[n >> 3] == 255:
                    n += 8
                elif self.get(n):
                    n += 1
                else:
                    return n
        return None

    def used(self):
        return sum(self.get(n) for n in range(self.count))


class Volume:
    @classmethod
    def create(cls, path, mb=DEFAULT_MB, volume_id='DK0'):
        """initialise a volume: the system core in a new image"""
        blocks = mb * 1000000 // BLOCK
        if blocks < 64:
            raise VolumeError('a volume of %d MB is too small' % mb)
        ident = volume_id.encode('ascii')
        if len(ident) > 16:
            raise VolumeError('volume id %r is over 16 characters' % volume_id)
        n_map = -(-blocks // (8 * BLOCK))
        # the most records the file file's fixed map can hold, 16 a block
        records = min((IN_RECORD + (FIXED - 4) * IN_MAP) * (BLOCK // RECORD), blocks)
        n_rec = -(-records // (8 * BLOCK))
        at = 2 + 1 + n_map + n_rec + 1      # boot, label, file file, maps, root
        with open(path, 'xb') as f:
            f.truncate(blocks * BLOCK)
            f.seek(BLOCK)
            f.write(struct.pack('>16s16s5I', MAGIC, ident, PAGE, PAGES, blocks, RECORD, 2))
            now = int(time.time())

            def core(n, kind, size, first, count, link=0):
                f.seek(2 * BLOCK + n * RECORD)
                f.write(struct.pack('>5I', kind, size, now, now, link).ljust(RECORD // 2, b'\0')
                        + b''.join(struct.pack('>I', first + k) for k in range(count)))
            core(FILE_FILE, SYSTEM, BLOCK, 2, 1, 4)
            core(BLOCK_MAP, SYSTEM, -(-blocks // 8), 3, n_map)
            core(RECORD_MAP, SYSTEM, -(-records // 8), 3 + n_map, n_rec)
            core(ROOT, DIRECTORY, 0, at - 1, 1)
            for k in range(4, FIXED):
                f.seek(2 * BLOCK + k * RECORD)
                f.write(struct.pack('>2I', MAP, k + 1 if k + 1 < FIXED else 0))
            for start, count, used in ((3, blocks, at), (3 + n_map, records, FIXED)):
                m = BitMap(bytes(-(-count // 8)), count)
                for k in range(used):
                    m.set(k, 1)
                f.seek(start * BLOCK)
                f.write(m.bits)
        return cls(path)

    def __init__(self, path):
        self.path = path
        self.f = open(path, 'r+b')
        self.f.seek(BLOCK)
        magic, ident, page, pages, self.blocks, record, first = struct.unpack('>16s16s5I', self.f.read(52))
        if magic != MAGIC or (page, pages, record, first) != (PAGE, PAGES, RECORD, 2):
            self.f.close()
            raise VolumeError('%s has no volume label of this format' % path)
        if os.path.getsize(path) != self.blocks * BLOCK:
            self.f.close()
            raise VolumeError('%s: its size is not the label\'s %d blocks' % (path, self.blocks))
        self.id = ident.rstrip(b'\0').decode('ascii')
        # mounting reads the core: the file file's map, then the two maps
        self.file_file = [first]
        self.file_file = self.numbers(FILE_FILE)
        self.block_map = BitMap(self.data(BLOCK_MAP), self.blocks)
        data = self.data(RECORD_MAP)
        self.record_map = BitMap(data, len(data) * 8)

    def close(self):
        self.f.close()

    # -- blocks and file-file records --
    def _get(self, at, n):
        self.f.seek(at)
        got = self.f.read(n)
        if len(got) != n:
            raise VolumeError('byte %d is past the end of the volume' % at)
        return got

    def _put(self, at, data):
        self.f.seek(at)
        self.f.write(data)

    def _at(self, record):
        k = record * RECORD // BLOCK
        if k >= len(self.file_file):
            raise VolumeError('no file-file record %d' % record)
        return self.file_file[k] * BLOCK + record * RECORD % BLOCK

    def head(self, record):
        """(type, size, created, changed, next map record)"""
        return struct.unpack('>5I', self._get(self._at(record), 20))

    def chain(self, record):
        """the map records of a file"""
        out, n = [], self.head(record)[4]
        while n:
            if n in out:
                raise VolumeError('the map records of %d go round' % record)
            out.append(n)
            kind, n = struct.unpack('>2I', self._get(self._at(n), 8))
            if kind != MAP:
                raise VolumeError('record %d is no map record' % out[-1])
        return out

    def numbers(self, record):
        """the blocks of a file, in order"""
        out = list(struct.unpack('>32I', self._get(self._at(record) + RECORD // 2, 4 * IN_RECORD)))
        for m in self.chain(record):
            out += struct.unpack('>62I', self._get(self._at(m) + 8, 4 * IN_MAP))
        while out and not out[-1]:
            out.pop()
        return out

    def data(self, record):
        size = self.head(record)[1]
        nums = self.numbers(record)
        if size > len(nums) * BLOCK:
            raise VolumeError('record %d: %d bytes in %d blocks' % (record, size, len(nums)))
        return b''.join(self._get(b * BLOCK, BLOCK) for b in nums[:-(-size // BLOCK)])[:size]

    def _new_block(self, near):
        n = self.block_map.find(near % self.blocks)
        if n is None:
            raise VolumeError('the volume is full')
        self.block_map.set(n, 1)
        return n

    def _new_record(self, near=FIXED):
        n = self.record_map.find(near)
        if n is None:
            raise VolumeError('the file file is full')
        if n * RECORD // BLOCK == len(self.file_file):
            # the file file grows by a block; its map is in the system core
            k, b = len(self.file_file), self._new_block(self.file_file[-1] + 1)
            self._put(b * BLOCK, bytes(BLOCK))
            at = self._at(FILE_FILE) + RECORD // 2 + 4 * k if k < IN_RECORD else \
                self._at(4 + (k - IN_RECORD) // IN_MAP) + 8 + 4 * ((k - IN_RECORD) % IN_MAP)
            self._put(at, struct.pack('>I', b))
            self.file_file.append(b)
            self._put(self._at(FILE_FILE) + 4, struct.pack('>I', len(self.file_file) * BLOCK))
        self.record_map.set(n, 1)
        return n

    def _store(self, record, kind, data, created=None):
        """DATA as the contents of RECORD, in new blocks; the old ones are
        freed once the record is written"""
        old = (self.numbers(record), self.chain(record)) if created is not None else ([], [])
        nums, maps = [], []
        try:
            for k in range(0, len(data), BLOCK):
                nums.append(self._new_block(nums[-1] + 1 if nums else (old[0] or [0])[0]))
                self._put(nums[-1] * BLOCK, data[k:k + BLOCK].ljust(BLOCK, b'\0'))
            for k in range(IN_RECORD, len(nums), IN_MAP):
                maps.append(self._new_record(record))
        except VolumeError:
            for b in nums:
                self.block_map.set(b, 0)
            for r in maps:
                self.record_map.set(r, 0)
            self._close_maps()
            raise
        for k, r in enumerate(maps):
            part = nums[IN_RECORD + k * IN_MAP:][:IN_MAP]
            link = maps[k + 1] if k + 1 < len(maps) else 0
            self._put(self._at(r), struct.pack('>2I%dI' % len(part), MAP, link, *part).ljust(RECORD, b'\0'))
        now = int(time.time())
        first = nums[:IN_RECORD]
        self._put(self._at(record),
                  struct.pack('>5I', kind, len(data), created or now, now, maps[0] if maps else 0)
                  .ljust(RECORD // 2, b'\0') + struct.pack('>%dI' % len(first), *first).ljust(RECORD // 2, b'\0'))
        for b in old[0]:
            self.block_map.set(b, 0)
        for r in old[1]:
            self.record_map.set(r, 0)

    def _free(self, record):
        for b in self.numbers(record):
            self.block_map.set(b, 0)
        for r in self.chain(record) + [record]:
            self.record_map.set(r, 0)

    def _close_maps(self):
        """on-close writing: the two free maps, last"""
        for n, m in ((BLOCK_MAP, self.block_map), (RECORD_MAP, self.record_map)):
            for k, b in enumerate(self.numbers(n)):
                self._put(b * BLOCK, m.bits[k * BLOCK:(k + 1) * BLOCK])
        self.f.flush()

    # -- directories --
    def entries(self, record):
        """[(slot, name, version, record, flags)] of a directory"""
        data, out = self.data(record), []
        for k in range(0, len(data), ENTRY):
            rec, flags, version, n = struct.unpack('>4I', data[k:k + 16])
            if flags & USED:
                out.append((k // ENTRY, D.text_from_codes(D.from_words(data[k + 16:k + 16 + 2 * n])),
                            version, rec, flags))
        return out

    def _enter(self, directory, name, version, record, flags):
        """an entry in DIRECTORY, in place of the one of that name and version"""
        codes = D.codes_from_text(name)
        if not 0 < len(codes) <= NAME:
            raise VolumeError('the name %r is not 1 to %d characters' % (name, NAME))
        data = bytearray(self.data(directory))
        slot = next((s for s, n, v, _r, _f in self.entries(directory) if (n, v) == (name, version)), None)
        if slot is None:
            free = [k for k in range(len(data) // ENTRY) if not data[k * ENTRY + 7] & USED]
            slot = free[0] if free else len(data) // ENTRY
        data[slot * ENTRY:(slot + 1) * ENTRY] = \
            (struct.pack('>4I', record, flags | USED, version, len(codes)) + D.words(codes)).ljust(ENTRY, b'\0')
        self._store(directory, DIRECTORY, bytes(data), self.head(directory)[2])

    def _leave(self, directory, slots):
        data = bytearray(self.data(directory))
        for s in slots:
            data[s * ENTRY:(s + 1) * ENTRY] = bytes(ENTRY)
        self._store(directory, DIRECTORY, bytes(data), self.head(directory)[2])

    def directory(self, spath, make=False):
        """the record of the directory SPATH ('' the root), or None"""
        at = ROOT
        for name in [x for x in spath.split('>') if x]:
            hit = [r for _s, n, _v, r, f in self.entries(at) if n == name and f & IS_DIR]
            if hit:
                at = hit[0]
            elif not make:
                return None
            else:
                new = self._new_record()
                self._store(new, DIRECTORY, b'')
                self._enter(at, name, 0, new, IS_DIR)
                at = new
        if make:
            self._close_maps()
        return at

    def _find(self, spath, version):
        """(directory record, entry) of a file, or None"""
        up, name = spath.rsplit('>', 1)
        d = self.directory(up)
        for e in self.entries(d) if d is not None else ():
            if e[1:3] == (name, version) and not e[4] & IS_DIR:
                return d, e
        return None

    # -- files --
    def read(self, spath, version):
        """the bytes of a file, or None"""
        hit = self._find(spath, version)
        return self.data(hit[1][3]) if hit and not hit[1][4] & (DELETED | REMOVED) else None

    def write(self, spath, version, data):
        """make the file SPATH.VERSION, or give it new contents"""
        up, name = spath.rsplit('>', 1)
        if not 0 < len(D.codes_from_text(name)) <= NAME:
            raise VolumeError('the name %r is not 1 to %d characters' % (name, NAME))
        d = self.directory(up, make=True)
        hit = self._find(spath, version)
        if hit and hit[1][3]:
            rec = hit[1][3]
            self._store(rec, FILE, data, self.head(rec)[2])
            if hit[1][4] != USED:
                self._enter(d, name, version, rec, 0)
        else:
            rec = self._new_record()
            try:
                self._store(rec, FILE, data)
                self._enter(d, name, version, rec, 0)
            except VolumeError:
                self.record_map.set(rec, 0)
                self._close_maps()
                raise
        self._close_maps()

    def delete(self, spath, version):
        """mark a file deleted (undelete/2 has it back until expunge/0)"""
        hit = self._find(spath, version)
        if not hit or hit[1][4] != USED:
            return False
        self._enter(hit[0], hit[1][1], version, hit[1][3], DELETED)
        self._close_maps()
        return True

    def undelete(self, spath, version):
        hit = self._find(spath, version)
        if not hit or not hit[1][4] & DELETED:
            return False
        self._enter(hit[0], hit[1][1], version, hit[1][3], 0)
        self._close_maps()
        return True

    def remove_held(self, spath, version):
        """note that the held file SPATH.VERSION, not on the volume, is gone"""
        up, name = spath.rsplit('>', 1)
        if self._find(spath, version) is None:
            self._enter(self.directory(up, make=True), name, version, 0, REMOVED)
            self._close_maps()

    def walk(self):
        """every entry: (path, version, record, flags), a directory before
        what it holds"""
        stack = [('', ROOT)]
        while stack:
            up, d = stack.pop()
            for _s, name, version, rec, flags in self.entries(d):
                yield up + '>' + name, version, rec, flags
                if flags & IS_DIR:
                    stack.append((up + '>' + name, rec))

    def expunge(self):
        """free the deleted files; their number"""
        n = 0
        for d in [ROOT] + [r for _p, _v, r, f in self.walk() if f & IS_DIR]:
            gone = [e for e in self.entries(d) if e[4] & DELETED]
            if gone:
                self._leave(d, [e[0] for e in gone])
                for e in gone:
                    self._free(e[3])
                n += len(gone)
        self._close_maps()
        return n

    def check(self):
        """what is wrong with the volume, [] if nothing: every block and
        record in use has one owner, and the free maps say so"""
        bad = []
        blocks = {0: 'the boot region', 1: 'the label'}
        records = {}
        for path, rec, kind in [('the file file', FILE_FILE, SYSTEM), ('the block map', BLOCK_MAP, SYSTEM),
                                ('the record map', RECORD_MAP, SYSTEM), ('the root', ROOT, DIRECTORY)] + \
                [('%s.%d' % (p, v), r, DIRECTORY if f & IS_DIR else FILE) for p, v, r, f in self.walk() if r]:
            if self.head(rec)[0] != kind:
                bad.append('%s: record %d is of type %d' % (path, rec, self.head(rec)[0]))
            for what, owners, nums in (('record', records, [rec] + self.chain(rec)),
                                       ('block', blocks, self.numbers(rec))):
                for n in nums:
                    if n in owners:
                        bad.append('%s %d is both %s and %s' % (what, n, owners[n], path))
                    owners[n] = path
        for what, m, owners in (('block', self.block_map, blocks), ('record', self.record_map, records)):
            for n in range(m.count):
                if m.get(n) != (n in owners):
                    bad.append('%s %d is %s' % (what, n, 'lost' if m.get(n) else 'in use but free on the map'))
        return bad


class ImageDisk(D.Disk):
    """simpos_disk.Disk kept on a Volume in the image file ROOT, made if
    absent.  A file's place (Disk.host) is its SIMPOS PATH.VERSION.  No
    drop-in files: `import` brings a directory's."""

    def _attach(self):
        self.volume = Volume(self.root) if os.path.exists(self.root) else Volume.create(self.root)

    def host(self, spath, version=None):
        return spath + ('' if version is None else '.%d' % version)

    def _scan(self):
        self.removed = set()
        for path, version, _rec, flags in self.volume.walk():
            if flags & IS_DIR:
                self.dirs.add(path)
            elif flags & REMOVED:
                self.removed.add('%s.%d' % (path, version))
            elif not flags & DELETED:
                self.files.setdefault(path, {})[version] = D.from_words(self.volume.read(path, version))
        self.tombstones = set(self.removed)

    def _read(self, path):
        return self.volume.read(*D.split_version(path))

    def _write(self, path, data):
        self.volume.write(*D.split_version(path), data)

    def _mkdir(self, spath):
        self.volume.directory(spath, make=True)

    def _retire(self, path):
        return self.volume.delete(*D.split_version(path))

    def _tombstone(self, line):
        self.volume.remove_held(*D.split_version(line))


def import_directory(vol, root):
    """a host-directory disk's files (simpos_disk.Disk's layout) into VOL"""
    if not os.path.isdir(os.path.expanduser(root)):
        raise VolumeError('%s is no directory' % root)
    d = D.Disk.__new__(D.Disk)
    d.root, d.files, d.dirs, d.dropins = os.path.abspath(os.path.expanduser(root)), {}, set(), []
    d._scan()
    for p in sorted(d.dirs):
        vol.directory(p, make=True)
    n = 0
    for p in sorted(d.files):
        for v, codes in sorted(d.files[p].items()):
            vol.write(p, v, D.words(codes))
            n += 1
    for line in sorted(d.removed):
        vol.remove_held(*D.split_version(line))
    return n


def main(argv):
    if len(argv) < 2 or argv[0] not in ('new', 'ls', 'check', 'expunge', 'get', 'import'):
        print(__doc__[__doc__.index('    python3'):])
        return 2
    cmd, path, rest = argv[0], argv[1], argv[2:]
    if cmd == 'new':
        mb = int(rest[rest.index('--mb') + 1]) if '--mb' in rest else DEFAULT_MB
        vol = Volume.create(path, mb, rest[rest.index('--id') + 1] if '--id' in rest else 'DK0')
    else:
        vol = Volume(path)
    if cmd == 'ls':
        for p, v, rec, flags in sorted(vol.walk()):
            if flags & IS_DIR:
                print('%s>' % p)
            else:
                print('%s.%d  %s' % (p, v, 'removed' if flags & REMOVED else '%d bytes%s' % (
                    vol.head(rec)[1], ', deleted' if flags & DELETED else '')))
    elif cmd == 'check':
        bad = vol.check()
        print('\n'.join(bad) or 'nothing wrong')
        return bool(bad)
    elif cmd == 'expunge':
        print('%d files expunged' % vol.expunge())
    elif cmd == 'get':
        data = vol.read(*D.split_version(rest[0]))
        if data is None:
            raise SystemExit('no %s' % rest[0])
        sys.stdout.buffer.write(data)
    elif cmd == 'import':
        print('%d files' % import_directory(vol, rest[0]))
    if cmd in ('new', 'import', 'expunge'):
        print('volume %s: %d blocks of %d bytes, %d free' % (
            vol.id, vol.blocks, BLOCK, vol.blocks - vol.block_map.used()))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, VolumeError) as e:
        sys.exit('simpos_volume: %s' % e)
