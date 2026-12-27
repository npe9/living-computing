#!/usr/bin/env python3
"""SIMPOS's floppy disk files (2026-12-27): the classes fdd_volume,
fdd_volume_utility, fdd_binary_file and fdd_binary_file_tap over floppy
image files.  OURS modules; the classes are not held.

    python3 -I psi/floppy.py new IMAGE [ID]     a formatted floppy
    python3 -I psi/floppy.py ls IMAGE
    python3 -I psi/floppy.py get IMAGE NAME     a file's bytes to stdout
    tools/simpos_live.py live --floppy IMAGE    in drive 0 (a second: drive 1)

WHAT IS KNOWN.  TR-059 PDF p32 (PROSE): "Floppy files are defined to have
only a limited part of the facilities of files".  TM-388 PDF p21 Fig. 1-7
(PRINTED): `:create(#fdd_volume, Volume)`, `:retrieve(#directory, Device,
">device>fdd1")`, `:mount(Volume, Device, 0)`, `:link(Volume, ">FD1")`,
`:make(#fdd_binary_file, File, "FD1>MYFILE", 20)`, `:close(File)`.  The
rest is the use held programs make of the classes (HELD-SOURCE): cil
src/ms_ist.esp 1770-1960 and ds_bep.esp 2160-2170; kappa2
utility/bck/BCKFIF.ESP, BCKCMN.ESP, utility/fmp/KFILMP.ESP.  From them:
  - a sector is 256 bytes (cil size_to_sector/2: 128 16-bit characters;
    BCKFIF get_page_size/2), and size/2 and make/4 count sectors;
  - a volume id is 6 characters ("BCK001"; get_fdd_info/3 writes its number
    in the places before the sixth);
  - a file name is at most 17 characters (BCKFIF create_file/4 cuts longer
    ones to 13, "." and the type);
  - a floppy has at most 71 files (cil room_in_fdd/2: `File_count < 71`
    before one more is made);
  - get_sub_info/2 gives {_, Volume_id, File_count, Free_sectors, _};
  - make and make_only without a size: the file may grow until the floppy
    is full, when a tap's write/2 fails (BCKFIF write_file/4 then asks for
    the next floppy); a tap's read/2 fails at the end.

THE FORMAT.  INFERENCE: those four numbers are, together, those of the
double-sided double-density 8-inch floppy of data interchange (IBM's
"diskette 2D"): sectors of 256 bytes, a volume label with a 6-character id,
file labels with a 17-character name, and room on the index cylinder for
19 + 52 = 71 of them.  So a floppy here has that layout: 77 cylinders, 2
sides, 26 sectors a track; cylinder 0 holds the labels (side 0 in 26
sectors of 128 bytes), cylinders 1 to 74 the data (3,848 sectors), a file
one extent.  The label fields (VOL1, HDR1: LABEL below) are given FROM
MEMORY of that layout: the standard (ECMA-58; IBM GA21-9182) could not be
read here (2026-12-27), so they are NOT CHECKED against it, and no PSI
floppy is held.  Letters are ASCII (OURS; IBM's are EBCDIC).
The image (OURS): the sectors in order of cylinder, side and number.

OURS besides: a file made without a size takes the longest free extent and
gives back what it did not use when it is closed (one such file at a time
can grow); sizes are whole sectors, the last one's rest zeros; the two
unknown elements of get_sub_info/2, the unit and 3,848; the drives, two
(PROSE TRANSLATION, TM-146 PDF p27: "two floppy drives").  A write-only
part of the interface that no held program uses is not made: a send of it
refuses.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SECTOR, SECTORS, SIDES, CYLINDERS = 256, 26, 2, 77
DATA_CYLINDERS = 74                 # 1..74; 75 and 76 are the spare ones
DATA_SECTORS = DATA_CYLINDERS * SIDES * SECTORS
INDEX_0 = SECTORS * 128             # cylinder 0 side 0
IMAGE = INDEX_0 + (CYLINDERS * SIDES - 1) * SECTORS * SECTOR
FILES, NAME = 71, 17
# the fields, (first position counted from 1, length), from memory
VOL1 = dict(id=(5, 6), sides=(72, 1), record=(76, 1), version=(80, 1))
HDR1 = dict(name=(6, 17), block=(23, 5), begin=(29, 5), length=(34, 1), end=(35, 5), sequence=(46, 2),
            created=(48, 6), eod=(75, 5))


class FloppyError(Exception):
    pass


def field(label, at):
    return label[at[0] - 1:at[0] - 1 + at[1]].decode('ascii')


def label(kind, fields, **values):
    out = bytearray(kind.ljust(128).encode('ascii'))
    for k, v in values.items():
        at, n = fields[k]
        v = v.encode('ascii')
        if len(v) > n:
            raise FloppyError('%r is over %d characters' % (v.decode(), n))
        out[at - 1:at - 1 + n] = v.ljust(n)
    return bytes(out)


def address(sector):
    """a data sector's number (0..) as cylinder, side, sector"""
    track, r = divmod(sector, SECTORS)
    return '%02d%d%02d' % (1 + track // SIDES, track % SIDES, r + 1)


def number(text):
    if not re.fullmatch('[0-9]{5}', text):
        raise FloppyError('no sector address: %r' % text)
    c, h, r = int(text[:2]), int(text[2]), int(text[3:])
    if not (h < SIDES and 1 <= r <= SECTORS and c >= 1):
        raise FloppyError('no data sector: %r' % text)
    return ((c - 1) * SIDES + h) * SECTORS + r - 1


class File:
    """a file label: its place on the index cylinder, and its extent"""

    def __init__(self, slot, name, begin, end, eod, created):
        self.slot, self.name, self.created = slot, name, created
        self.begin, self.end, self.eod = begin, end, eod    # sectors; end and eod one past the last

    def size(self):
        return self.eod - self.begin


class Floppy:
    @classmethod
    def initialize(cls, path, volume_id=''):
        """format the floppy in PATH: everything on it is lost"""
        vol = label('VOL1', VOL1, id=volume_id, sides='M', record='1', version='W')
        index = bytearray(b' ' * INDEX_0)
        index[4 * 128:4 * 128 + 5] = b'ERMAP'
        index[6 * 128:7 * 128] = vol
        with open(path, 'wb') as f:
            f.write(index)
            f.write(b' ' * (SECTORS * SECTOR))
            f.truncate(IMAGE)
        return cls(path)

    def __init__(self, path):
        self.path = path
        if os.path.getsize(path) != IMAGE:
            raise FloppyError('%s is not a floppy image of %d bytes' % (path, IMAGE))
        self.f = open(path, 'r+b')
        vol = self._get(6 * 128, 128)
        if vol[:4] != b'VOL1':
            self.f.close()
            raise FloppyError('%s has no volume label' % path)
        self.id = field(vol, VOL1['id']).rstrip()
        self.files = {}
        for slot in range(FILES):
            h = self._get(self._slot(slot), 128)
            if h[:4] == b'HDR1':
                name = field(h, HDR1['name']).rstrip()
                self.files[name] = File(slot, name, number(field(h, HDR1['begin'])),
                                        number(field(h, HDR1['end'])) + 1, number(field(h, HDR1['eod'])),
                                        field(h, HDR1['created']))

    def close(self):
        self.f.close()

    def _get(self, at, n):
        self.f.seek(at)
        return self.f.read(n)

    def _slot(self, k):
        """where file label K is: side 0's sectors 8 to 26, then side 1"""
        return (7 + k) * 128

    def _data(self, sector):
        return INDEX_0 + SECTORS * SECTOR + sector * SECTOR

    def _label(self, x):
        self.f.seek(self._slot(x.slot))
        self.f.write(label('HDR1', HDR1, name=x.name, block='00256', begin=address(x.begin), length='1',
                           end=address(x.end - 1), sequence='01', created=x.created, eod=address(x.eod)))
        self.f.flush()

    def free(self):
        """the free extents, (first, one past the last), in order"""
        out, at = [], 0
        for x in sorted(self.files.values(), key=lambda x: x.begin):
            if x.begin > at:
                out.append((at, x.begin))
            at = x.end
        return out + ([(at, DATA_SECTORS)] if at < DATA_SECTORS else [])

    def make(self, name, sectors=None):
        """a new, empty file of SECTORS (None: the longest free extent, cut
        by trim), or None if there is no room.  One of that name is
        replaced (OURS)"""
        if not 0 < len(name) <= NAME or not re.fullmatch('[!-~]+', name):
            return None
        old = self.files.pop(name, None)
        slots = set(range(FILES)) - {x.slot for x in self.files.values()}
        free = self.free()
        if sectors is None:
            fit = max(free, key=lambda e: e[1] - e[0], default=None)
        else:
            fit = next((e for e in free if e[1] - e[0] >= max(sectors, 1)), None)
        if not slots or fit is None:
            if old:
                self.files[name] = old
            return None
        x = File(min(slots) if old is None else old.slot, name, fit[0],
                 fit[1] if sectors is None else fit[0] + max(sectors, 1), fit[0], time.strftime('%y%m%d'))
        self.files[name] = x
        self._label(x)
        return x

    def trim(self, x):
        """give back what a file made without a size did not use"""
        x.end = max(x.eod, x.begin + 1)
        self._label(x)

    def delete(self, name):
        x = self.files.pop(name, None)
        if x is None:
            return False
        self.f.seek(self._slot(x.slot))
        self.f.write(b' ' * 128)
        self.f.flush()
        return True

    def read(self, x, at, n):
        """N bytes from sector AT of the file, short at its end"""
        return self._get(self._data(x.begin + at), min(n, (x.size() - at) * SECTOR))

    def write(self, x, at, data):
        """DATA from sector AT on; False, and nothing written, past the extent"""
        n = -(-len(data) // SECTOR)
        if x.begin + at + n > x.end:
            return False
        self.f.seek(self._data(x.begin + at))
        self.f.write(data.ljust(n * SECTOR, b'\0'))
        if x.begin + at + n > x.eod:
            x.eod = x.begin + at + n
            self._label(x)
        self.f.flush()
        return True


# ------------------------------------------------ the classes, in a session

# Every selector is HELD USAGE or PRINTED (module head); the bodies are
# OURS, those not written here Python models (MODELS).
SRC = """class fdd_volume has
:create(Class, V) :- :new(Class, V);
instance
attribute unit := nil, link := nil;
end.

class fdd_volume_utility has
end.

class fdd_binary_file has
:make(Class, F, Path) :- :make_only(Class, F, Path), :open(F, exclusive, immediate);
:make(Class, F, Path, Sectors) :- :make_only(Class, F, Path, Sectors), :open(F, exclusive, immediate);
:open(Class, F, Path) :- :open(Class, F, Path, exclusive, immediate);
:open(Class, F, Path, Mode, Request) :- :find_file(Class, F, Path), :open(F, Mode, Request);
instance
attribute name := 0, version := 0, full_name := 0, directory := 0, position := 0, opened := 0, buffer := 0;
:close(F) :- :close(F, immediate);
:file_name(F, F!name);
:full_name(F, F!full_name);
:full_pathname(F, F!full_name);
:is_fdd(F);
:is_directory(F) :- fail;
:not_directory(F);
:new_buffer(F, Length, Bits) :- new_string(S, Length, Bits), F!buffer := S;
:get_data(F, F!buffer);
:read(F) :- :read_string(F, F!buffer, F!position, Next), F!position := Next;
:write_data(F, String) :- :write_string(F, String, F!position, Next), F!position := Next;
:read(F, Buffer, Marker) :- :data_buffer(Buffer, S), :position(Marker, P),
        divide_with_remainder(P, 256, At, 0), :read_string(F, S, At, _);
end.

class fdd_binary_file_tap has
:create(Class, T, File) :- :new(Class, T), T!file := File;
instance
attribute file := 0, position := 0;
:read(T, Buffer) :- :data_buffer(Buffer, S), :read_string(T!file, S, T!position, Next),
        T!position := Next;
:write(T, Buffer) :- :get_data(Buffer, S), :write_string(T!file, S, T!position, Next),
        T!position := Next;
:at_end(T) :- :size(T!file, Size), T!position >= Size;
end.
"""
# string_buffer: HELD USAGE beside the taps (BCKCMN.ESP 632, ds_bep.esp
# 2166-2171), made only where a session has none
STRING_BUFFER = """class string_buffer has
:create(Class, B, Length, Bits) :- :new(Class, B), new_string(S, Length, Bits), B!data := S;
instance
attribute data := 0;
:put_data(B, S) :- B!data := S;
:get_data(B, B!data);
:data_buffer(B, B!data);
end.
"""
FILE, VOLUME = 'simpos##fdd_binary_file', 'simpos##fdd_volume'


def bytes_of(s):
    """a KL0 string's elements, 16-bit ones high byte first"""
    return b''.join(c.to_bytes(s.type // 8, 'big') for c in s.codes())


class Drives:
    """the floppy drives of a machine: UNITS the image in each, or None.
    insert() changes a floppy, as a hand would; a mounted one stays in."""

    def __init__(self, units):
        self.units = list(units)
        self.mounted = {}       # unit -> (the volume object, Floppy)
        self.linked = {}        # the serial of a linked directory -> unit

    def insert(self, unit, path):
        if unit in self.mounted:
            raise FloppyError('the floppy in unit %d is mounted' % unit)
        self.units[unit] = path


def install(m, units):
    """the floppy classes into machine M's package simpos, the device
    directory >device>fdd1, and the drives UNITS (image paths or None).
    -> the Drives"""
    import espc
    import kl0 as K
    import simpos_disk as D
    import simpos_fs as FS
    src = SRC + ('' if 'simpos##string_buffer' in m.lib.templates else STRING_BUFFER)
    ts, failed = espc.compile_text(src, 'simpos')
    assert not failed, failed
    for t in ts:
        assert not t.refusals, (t.id, t.refusals)
        if t.id not in m.lib.templates:     # a library kept from an earlier boot has them
            t.standin = True
            m.lib.add(t)
    drives = m.fdd = Drives(units)
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')

    def arg(m, i, kind, what):
        x = K.deref(m.x[i])
        if not isinstance(x, kind):
            raise K.Refusal('unbound argument' if isinstance(x, K.Var) else 'simpos', 'floppy %s of %r' % (what, x))
        return x

    def text(m, i, what):
        return FS.text_of(arg(m, i, K.Str, what).codes())

    def answer(m, i, x):
        return m.proceed() if m.unify(m.x[i], x) else m.fail()

    def make_directory(parent, name):
        d = K.new_instance(m.lib, 'simpos##directory', m)
        up = FS.text_of(K.deref(m.get_slot(parent, 'full_name')).codes()).rstrip('>')
        for k, v in (('name', D._name_str(name)), ('full_name', D._name_str(up + '>' + name)),
                     ('entries', K.NIL), ('parent', parent)):
            m.set_slot(d, k, v)
        m.set_slot(parent, 'entries', K.Cons(K.Vec([D._name_str(name), d]), m.get_slot(parent, 'entries')))
        return d

    def drop_entry(d, gone):
        keep, t = [], K.deref(m.get_slot(d, 'entries'))
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if not gone(K.deref(e.args[0]).text, K.deref(e.args[1])):
                keep.append(e)
            t = K.deref(t.args[1])
        new = K.NIL
        for e in reversed(keep):
            new = K.Cons(e, new)
        m.set_slot(d, 'entries', new)

    device = m.fs_lookup(root, '>device', 0) or make_directory(root, 'device')
    fdd1 = make_directory(device, 'fdd1')

    def on(v, what):
        """(unit, Floppy) of a mounted volume object"""
        for unit, (x, flop) in drives.mounted.items():
            if x is v:
                return unit, flop
        raise K.Refusal('simpos', 'fdd_volume %s: not mounted' % what)

    def of(f, what):
        """(Floppy, File) of a file object, or (Floppy, None) if deleted"""
        d = K.deref(m.get_slot(f, 'directory'))
        unit = drives.linked.get(d.serial) if isinstance(d, K.Instance) else None
        if unit is None:
            raise K.Refusal('simpos', 'fdd_binary_file %s: its volume is dismounted' % what)
        flop = drives.mounted[unit][1]
        return flop, flop.files.get(FS.text_of(K.deref(m.get_slot(f, 'name')).codes()))

    def place(d, name):
        f = K.new_instance(m.lib, FILE, m)
        full = FS.text_of(K.deref(m.get_slot(d, 'full_name')).codes()) + '>' + name
        for k, v in (('name', D._name_str(name)), ('full_name', D._name_str(full)), ('directory', d)):
            m.set_slot(f, k, v)
        m.set_slot(d, 'entries', K.Cons(K.Vec([D._name_str(name), f]), m.get_slot(d, 'entries')))
        return f

    def split(path):
        """(a linked floppy's directory or None, the file's name)"""
        up, _, name = path.rpartition('>')
        d = m.fs_lookup(root, up if up.startswith('>') else '>' + up, 0) if up else None
        return (d if isinstance(d, K.Instance) and d.serial in drives.linked else None), name

    # fdd_volume
    def physical_units(m):
        return answer(m, 0, len(drives.units))

    def mount(m):
        """mount(V, Device, Unit): fails with no floppy in the drive, one
        not initialised, or a drive in use"""
        d, unit, v = K.deref(m.x[0]), arg(m, 1, int, 'mount unit'), K.deref(m.x[2])
        if d is not fdd1 or not 0 <= unit < len(drives.units) or drives.units[unit] is None \
                or unit in drives.mounted or any(x is v for x, _f in drives.mounted.values()):
            return m.fail()
        try:
            drives.mounted[unit] = (v, Floppy(drives.units[unit]))
        except (FloppyError, OSError):
            return m.fail()
        m.set_slot(v, 'unit', unit)
        return m.proceed()

    def link(m):
        """link(V, ">fd0"): the floppy's files under that name"""
        path, v = text(m, 0, 'link path'), K.deref(m.x[1])
        unit, flop = on(v, 'link/2')
        up, _, name = path.rpartition('>')
        parent = m.fs_lookup(root, up, 0) if up else root
        if not name or parent is None or m.fs_lookup(root, path, 0) is not None or unit in drives.linked.values():
            return m.fail()
        d = make_directory(parent, name)
        drives.linked[d.serial] = unit
        m.set_slot(v, 'link', d)
        for x in sorted(flop.files.values(), key=lambda x: -x.slot):
            place(d, x.name)
        return m.proceed()

    def dismount(m):
        v = K.deref(m.x[0])
        unit, flop = on(v, 'dismount/1')
        d = K.deref(m.get_slot(v, 'link'))
        if isinstance(d, K.Instance):
            drop_entry(K.deref(m.get_slot(d, 'parent')), lambda _n, x: x is d)
            del drives.linked[d.serial]
        flop.close()
        del drives.mounted[unit]
        m.set_slot(v, 'unit', K.Atom('nil'))
        m.set_slot(v, 'link', K.Atom('nil'))
        return m.proceed()

    def sub_info(m):
        unit, flop = on(K.deref(m.x[1]), 'get_sub_info/2')
        return answer(m, 0, K.Vec([unit, D._name_str(flop.id), len(flop.files),
                                   sum(b - a for a, b in flop.free()), DATA_SECTORS]))

    def file_names(m):
        _unit, flop = on(K.deref(m.x[1]), 'file_names/2')
        out = K.NIL
        for x in sorted(flop.files.values(), key=lambda x: -x.slot):
            out = K.Cons(D._name_str(x.name), out)
        return answer(m, 0, out)

    def initialize(m):
        """initialize(#fdd_volume_utility, Unit, Volume_id)"""
        unit, ident = arg(m, 0, int, 'initialize unit'), text(m, 1, 'volume id')
        if not 0 <= unit < len(drives.units) or drives.units[unit] is None or unit in drives.mounted:
            return m.fail()
        try:
            Floppy.initialize(drives.units[unit], ident).close()
        except (FloppyError, UnicodeEncodeError):
            return m.fail()
        return m.proceed()

    # fdd_binary_file
    def make_only(sized):
        def f(m):
            d, name = split(text(m, 1, 'make path'))
            sectors = arg(m, 2, int, 'make size') if sized else None
            if d is None:
                return m.fail()
            flop = drives.mounted[drives.linked[d.serial]][1]
            x = flop.make(name, sectors)
            if x is None:
                return m.fail()
            x.grows = not sized
            drop_entry(d, lambda n, _x: n == name)
            return answer(m, 0, place(d, name))
        return f

    def find_file(m):
        node = None
        d, name = split(text(m, 1, 'open path'))
        t = K.deref(m.get_slot(d, 'entries')) if d is not None else K.NIL
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if K.deref(e.args[0]).text == name:
                node = K.deref(e.args[1])
            t = K.deref(t.args[1])
        return m.fail() if node is None else answer(m, 0, node)

    def open_file(m):
        f = K.deref(m.x[2])
        if of(f, 'open/3')[1] is None or K.deref(m.get_slot(f, 'opened')) != 0:
            return m.fail()
        m.set_slot(f, 'opened', arg(m, 0, K.Atom, 'open mode'))
        m.set_slot(f, 'position', 0)
        return m.proceed()

    def close_file(m):
        f = K.deref(m.x[1])
        flop, x = of(f, 'close/2')
        if x is not None and getattr(x, 'grows', False):
            flop.trim(x)
            x.grows = False
        m.set_slot(f, 'opened', 0)
        return m.proceed()

    def is_open(f, what, writing=False):
        """the Floppy and File of an open file.  A write to one open for
        input refuses (INFERENCE, TR-524 PDF p13: input reads only)"""
        flop, x = of(f, what)
        mode = K.deref(m.get_slot(f, 'opened'))
        if x is None or not isinstance(mode, K.Atom) or writing and mode.name == 'input':
            raise K.Refusal('simpos', 'fdd_binary_file %s: %s' % (what, 'open for input' if x and mode != 0 else
                                                                  'not open'))
        return flop, x

    def size(m):
        _flop, x = of(K.deref(m.x[1]), 'size/2')
        return m.fail() if x is None else answer(m, 0, x.size())

    def read_string(m):
        """read_string(F, String, Sector, ^Next): String filled from there,
        its rest zeros; fails at the file's end"""
        s, at, f = arg(m, 0, K.Str, 'read into'), arg(m, 1, int, 'position'), K.deref(m.x[3])
        flop, x = is_open(f, 'read')
        if at >= x.size():
            return m.fail()
        w = s.type // 8
        n = len(s.codes()) * w
        data = flop.read(x, at, n).ljust(n, b'\0')
        s.set_codes([int.from_bytes(data[k:k + w], 'big') for k in range(0, n, w)])
        return answer(m, 2, at + -(-n // SECTOR))

    def write_string(m):
        """write_string(F, String, Sector, ^Next): fails when full"""
        data, at, f = bytes_of(arg(m, 0, K.Str, 'write of')), arg(m, 1, int, 'position'), K.deref(m.x[3])
        flop, x = is_open(f, 'write', writing=True)
        if not flop.write(x, at, data):
            return m.fail()
        return answer(m, 2, at + -(-len(data) // SECTOR))

    def is_fdd(m):
        d = K.deref(m.x[0])
        return m.proceed() if isinstance(d, K.Instance) and d.serial in drives.linked else m.fail()

    def delete3(m):
        """delete(#file_utility, [Path], _) of floppy files (BCKFIF
        delete_file/3); any other path refuses"""
        paths, t = [], K.deref(m.x[0])
        while isinstance(t, K.Cons):
            paths.append(FS.text_of(K.deref(t.args[0]).codes()))
            t = K.deref(t.args[1])
        for p in paths:
            d, name = split(p)
            if d is None:
                raise K.Refusal('simpos', 'file_utility delete/3 of %r: only floppy files are stood in' % p)
            if not drives.mounted[drives.linked[d.serial]][1].delete(name):
                return m.fail()
            drop_entry(d, lambda n, _x: n == name)
        return m.proceed()

    def putb(old):
        """a standard_io_buffer's putb/3 of whole sectors: the zeros after
        the text are no text.  INFERENCE: cil read_information/2 puts
        Sector_size*128 characters in the buffer and gett/2 reads from it
        the term write_information/2 wrote, which ends anywhere in its last
        sector.  (The shared model counts a code with no letter as the six
        characters of its `<0000>'.)"""
        def f(m):
            s, n = K.deref(m.x[0]), K.deref(m.x[1])
            if isinstance(s, K.Str) and isinstance(n, int) and 0 in s.code_list()[:n]:
                codes = s.codes()[:n]
                while codes and codes[-1] == 0:
                    codes.pop()
                t = K.Str('')
                t.set_codes(codes)
                m.x[0], m.x[1] = t, len(t.text)
            return old(m)
        return f

    if m.models is K.SIMPOS_MODELS:
        m.models = dict(m.models)       # this run's own table
    key = ('simpos##standard_io_buffer', 'instance', 'putb', 3)
    m.models[key] = putb(m.models[key])
    U = 'simpos##fdd_volume_utility'
    for key, f in {
            (VOLUME, 'class', 'get_physical_units', 2): physical_units,
            (VOLUME, 'instance', 'mount', 3): mount, (VOLUME, 'instance', 'link', 2): link,
            (VOLUME, 'instance', 'dismount', 1): dismount, (VOLUME, 'instance', 'get_sub_info', 2): sub_info,
            (VOLUME, 'instance', 'file_names', 2): file_names, (U, 'class', 'initialize', 3): initialize,
            (FILE, 'class', 'make_only', 3): make_only(False), (FILE, 'class', 'make_only', 4): make_only(True),
            (FILE, 'class', 'find_file', 3): find_file, (FILE, 'instance', 'open', 3): open_file,
            (FILE, 'instance', 'close', 2): close_file, (FILE, 'instance', 'size', 2): size,
            (FILE, 'instance', 'read_string', 4): read_string,
            (FILE, 'instance', 'write_string', 4): write_string,
            ('simpos##directory', 'instance', 'is_fdd', 1): is_fdd,
            ('simpos##file_utility', 'class', 'delete', 3): delete3}.items():
        m.models[key] = f
    return drives


def main(argv):
    if len(argv) >= 2 and argv[0] == 'new':
        if os.path.exists(argv[1]):
            raise SystemExit('floppy: %s is there already' % argv[1])
        flop = Floppy.initialize(argv[1], argv[2] if len(argv) > 2 else '')
    elif len(argv) == 2 and argv[0] == 'ls' or len(argv) == 3 and argv[0] == 'get':
        flop = Floppy(argv[1])
    else:
        print(__doc__[__doc__.index('    python3'):__doc__.index('WHAT IS')].rstrip())
        return 2
    if argv[0] == 'get':
        if argv[2] not in flop.files:
            raise SystemExit('floppy: no file %s' % argv[2])
        x = flop.files[argv[2]]
        sys.stdout.buffer.write(flop.read(x, 0, x.size() * SECTOR))
        return 0
    for x in sorted(flop.files.values(), key=lambda x: x.slot):
        print('%-17s %5d sectors from %s' % (x.name, x.size(), address(x.begin)))
    print('volume %r: %d files, %d of %d sectors free' % (
        flop.id, len(flop.files), sum(b - a for a, b in flop.free()), DATA_SECTORS))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, FloppyError) as e:
        sys.exit('floppy: %s' % e)
