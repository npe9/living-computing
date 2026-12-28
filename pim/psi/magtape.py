#!/usr/bin/env python3
"""SIMPOS's magnetic tape system on a tape image file (REC-S17): the tape,
its labels, and the kl0 models behind the tape classes of psi/standin/
(tape_device.esp lists them) and mt_utility.esp.  Stand-ins, NOT SIMPOS; what
is held and what is ours: psi/readme/magnetic_tape.md.

    python3 -I psi/magtape.py list IMAGE            the labels of a tape image
    python3 -I psi/magtape.py extract IMAGE N       its Nth file, on stdout
    python3 -I psi/magtape.py run [--png DIR]       the manipulator's drive

THE SYSTEM is one paragraph of the ESP manual (overview-e.tex 1264-1268):
"functions for operating magnetic tape files in the ANSI/JIS standard format
and non-standard formats without labels.  Files on disks can be read and
stored on magnetic tape, and data can be exchanged with other models."  Its
classes and selectors are HELD as usage: Kappa-II saves its tables on tape
through them (IFS No.12, kappa2/utility/tgt/TGTSMT.ESP, bck/BCKFIF.ESP
844-1310, luu/LUUFIF.ESP).

THE LABELS are the standard's (ANSI X3.27 = JIS X 0601 = ECMA-13 = ISO 1001,
80-character VOL1, HDR1, HDR2, UHL1, EOF1, EOF2, a tape mark after each group;
INFERENCE: the field places are written from general knowledge of the
standard, no copy of it is held).  Kappa-II's use fits them: a volume identifier
of 6, an owner of 14 (BCKUIF1.ESP 302-303), a file name of 17 at most (BCKFIF.ESP
957), and a block of a variable-length record 4 bytes longer than the record
(TGTSMT.ESP 15-16).  In them, OURS: the system code `SIMPOS`,
the SIMPOS pathname in the user labels UHL1.., and in the 35 characters HDR2
leaves to the operating system the file's code, its length in bytes and
whether its last line ends.

THE IMAGE (OURS: no PSI tape is held) is SIMH's `.tap`: each block between
two 32-bit little-endian lengths, a length 0 for a tape mark, ffffffff for the
end of the medium; so other tools can read it.
"""
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

MT = 'simpos##mt_utility'
SYSTEM = 'SIMPOS'
MARK = None                     # a tape mark, among a tape's blocks
EBCDIC = 'cp037'               # the code page is a choice (OURS)
SMALLEST = 18                   # a block's least length (the standard's)
IMAGE = [None]                  # the tape on the drive when a machine names none (simpos_live --tape)
ATTRIBUTES = {'label': 'standard', 'code': 'jis16', 'block': 2048}


class TapeError(Exception):
    """what the drive or the tape refuses; its text is the message shown"""


# ------------------------------------------------------------------ the image

def read_image(path):
    """[block bytes or MARK, ...]"""
    with open(path, 'rb') as f:
        raw = f.read()
    out, i = [], 0
    while i + 4 <= len(raw):
        (n,) = struct.unpack_from('<I', raw, i)
        i += 4
        if n == 0xffffffff:
            break
        if n == 0:
            out.append(MARK)
            continue
        if n >> 24:
            raise TapeError('the tape cannot be read (block %d)' % len(out))
        end = i + n + (n & 1)
        if raw[end:end + 4] != struct.pack('<I', n):
            raise TapeError('the tape cannot be read (block %d)' % len(out))
        out.append(raw[i:i + n])
        i = end + 4
    return out


def image_bytes(blocks):
    out = bytearray()
    for b in blocks:
        if b is MARK:
            out += struct.pack('<I', 0)
        else:
            n = struct.pack('<I', len(b))
            out += n + b + b'\0' * (len(b) & 1) + n
    return bytes(out)


def writable(path):
    """the write ring: the file's own mode (the superuser may write any)"""
    return bool(os.stat(path).st_mode & 0o222) and os.access(path, os.W_OK)


def write_image(path, blocks):
    if os.path.exists(path) and not writable(path):
        raise TapeError('the tape is write protected')
    tmp = path + '.new'
    try:
        with open(tmp, 'wb') as f:
            f.write(image_bytes(blocks))
        os.replace(tmp, path)
    except OSError as e:
        raise TapeError('the tape cannot be written: %s' % e.strerror)


# ----------------------------------------------------------------- the labels

def a_characters(s, n):
    """S in the standard's character set, N places"""
    return re.sub(r'[^A-Z0-9 !"%&\'()*+,\-./:;<=>?]', '-', s.upper())[:n].ljust(n)


def vol1(volume, owner, protect=False):
    return ('VOL1' + a_characters(volume, 6) + ('P' if protect else ' ') + ' ' * 26 + a_characters(owner, 14) + ' ' * 28 + '3').encode()


def julian(day):
    """a datetime.date as the labels write it: a space, the year, the day"""
    return ' %02d%03d' % (day.year % 100, day.timetuple().tm_yday)


def hdr1(kind, name, volume, seq, generation, day, blocks):
    return ('%s1%s%s0001%04d%04d00%s 00000 %06d%s       ' % (
        kind, a_characters(name, 17), a_characters(volume, 6), seq, generation % 10000, julian(day),
        blocks % 1000000, a_characters(SYSTEM, 13))).encode()


def hdr2(kind, form, block, record, code, size, ended):
    ours = '%-5s%s%010d' % (code.upper(), ' ' if ended else 'N', size)
    return ('%s2%s%05d%05d%s00%s' % (kind, form, block, record, ours.ljust(35), ' ' * 28)).encode()


def user_labels(path):
    """the pathname, 76 bytes a label, in ISO-2022-JP"""
    b = path.encode('iso2022_jp', 'replace')
    return [b'UHL%d' % (i + 1) + b[76 * i:76 * i + 76].ljust(76) for i in range(min(9, (len(b) + 75) // 76))]


def field(label, first, last):
    """characters FIRST to LAST of a label, counted from 1 as the standard does"""
    return label[first - 1:last].decode('latin-1').rstrip()


class TapeFile:
    """a file on a tape: its labels (none on a tape without labels) and data"""

    def __init__(self, number, labels, blocks, trailers=(), ebcdic=False):
        self.number, self.labels, self.blocks, self.trailers = number, labels, blocks, trailers
        self.ebcdic = ebcdic

        def of(k):
            return next((b for b in labels if b[:4] == k), None)
        h1, h2 = of(b'HDR1'), of(b'HDR2')
        self.labelled = h1 is not None
        self.name = field(h1, 5, 21) if h1 else ''
        self.sequence = int(field(h1, 32, 35) or 0) if h1 else number
        self.generation = int(field(h1, 36, 39) or 0) if h1 else 0
        self.date = field(h1, 42, 47).strip() if h1 else ''
        self.system = field(h1, 61, 73) if h1 else ''
        self.form = field(h2, 5, 5) if h2 else 'U'
        self.block = int(field(h2, 6, 10) or 0) if h2 else max([len(b) for b in blocks] or [0])
        self.record = int(field(h2, 11, 15) or 0) if h2 else 0
        self.offset = int(field(h2, 51, 52) or 0) if h2 else 0
        self.ours = self.system == SYSTEM and h2 is not None
        self.code = field(h2, 16, 20).lower() if self.ours else None
        self.ended = not self.ours or field(h2, 21, 21) != 'N'
        self.size = int(field(h2, 22, 31)) if self.ours else None
        p = b''.join(b[4:] for b in labels if b[:3] == b'UHL')
        self.path = p.decode('iso2022_jp', 'replace').rstrip() if self.ours else ''

    def short_date(self):
        """`20-May-93`, as the file manipulator's describe writes it"""
        import datetime
        try:
            y, d = int(self.date[-5:-3]), int(self.date[-3:])
            day = datetime.date(1900 + y, 1, 1) + datetime.timedelta(d - 1)
        except (ValueError, IndexError):
            return '-'
        return '%02d-%s-%02d' % (day.day, 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[day.month - 1], y)

    def checked(self):
        """the trailer's block count against the blocks read"""
        t = next((b for b in self.trailers if b[:4] in (b'EOF1', b'EOV1')), None)
        if t is not None and t[:3] == b'EOV':
            raise TapeError('file %d goes on in another volume' % self.number)
        if self.labelled and (t is None or int(field(t, 55, 60) or 0) != len(self.blocks)):
            raise TapeError('file %d: the block count is wrong' % self.number)

    def data(self):
        """its bytes: the blocks' records together (a text's lines each with
        its newline)"""
        self.checked()
        bs = [b[self.offset:] for b in self.blocks]
        if self.form in 'DV':
            return b''.join(r + b'\n' for r in self.records())
        raw = b''.join(bs)
        if self.ours:
            return raw[:self.size]
        if self.ebcdic:
            raw = raw.decode(EBCDIC).encode('latin-1', 'replace')
        if self.form == 'F' and self.record:
            return b''.join(raw[i:i + self.record].rstrip() + b'\n' for i in range(0, len(raw), self.record))
        return raw


    def records(self):
        """a file's records as they are: the variable-length ones, or the
        blocks cut to the record length"""
        bs = [b[self.offset:] for b in self.blocks]
        if self.form in 'DV':
            text = self.ebcdic and self.code != 'jis16'
            return [r.decode(EBCDIC).encode('latin-1', 'replace') if text else r
                    for b in bs for r in d_records(b, self.ebcdic)]
        raw = b''.join(bs)[:self.size] if self.ours else b''.join(bs)
        return [raw[i:i + self.record] for i in range(0, len(raw), self.record or 1)]


def d_records(block, ebcdic=False):
    """a block's variable-length records: four digits (which count
    themselves), then the record; circumflexes fill the block"""
    i, out = 0, []
    fill = '^'.encode(EBCDIC if ebcdic else 'ascii')
    while i < len(block) and block[i:i + 1] != fill:
        n = block[i:i + 4]
        n = n.decode(EBCDIC).encode('latin-1', 'replace') if ebcdic else n
        if not n.isdigit() or int(n) < 4 or i + int(n) > len(block):
            raise TapeError('a record cannot be read')
        out.append(block[i + 4:i + int(n)])
        i += int(n)
    return out


def d_blocks(records, size, ebcdic=False):
    code = EBCDIC if ebcdic else 'ascii'
    out, b = [], b''
    for r in records:
        if len(r) + 4 > min(size, 9999):
            raise TapeError('a line is longer than a block')
        if len(b) + len(r) + 4 > size:
            out.append(b)
            b = b''
        b += ('%04d' % (len(r) + 4)).encode(code) + r
    return [x.ljust(SMALLEST, '^'.encode(code)) for x in out + ([b] if b else [])]


def f_blocks(raw, size):
    return [raw[i:i + size].ljust(SMALLEST, b'^') for i in range(0, len(raw), size)]


# ------------------------------------------------------------------- the tape

class Tape:
    def __init__(self, path):
        if not path:
            raise TapeError('no tape is mounted')
        self.path = path
        self.blocks = read_image(path) if os.path.exists(path) else []
        b = self.blocks[0] if self.blocks and self.blocks[0] is not MARK else b''
        self.ebcdic = b[:4] == 'VOL1'.encode(EBCDIC)
        self.label = self.plain(b) if len(b) == 80 and self.plain(b)[:4] == b'VOL1' else None
        self.end = 0                # the block after the last file
        self.files = self.found()

    def plain(self, label):
        return label.decode(EBCDIC).encode('latin-1', 'replace') if self.ebcdic else label

    def group(self, i):
        """the blocks from I to the next tape mark, and the place after it"""
        j = i
        while j < len(self.blocks) and self.blocks[j] is not MARK:
            j += 1
        return self.blocks[i:j], j + 1

    def found(self):
        out, i = [], 0
        if self.label is not None:
            i = 1
            while i < len(self.blocks) and self.blocks[i] is not MARK and self.plain(self.blocks[i])[:3] in (b'VOL', b'UVL'):
                i += 1
        self.end = i
        while i < len(self.blocks) and self.blocks[i] is not MARK:
            labels, trailers = [], []
            if self.label is not None:
                labels, i = self.group(i)
                labels = [self.plain(b) for b in labels]
                if labels[0][:4] != b'HDR1':
                    raise TapeError('the file labels cannot be read')
            data, i = self.group(i)
            if self.label is not None:
                trailers, i = self.group(i)
                trailers = [self.plain(b) for b in trailers]
            out.append(TapeFile(len(out) + 1, labels, data, trailers, self.ebcdic))
            self.end = i
        return out

    def initialized(self):
        if not self.blocks:
            raise TapeError('the tape is not initialized')

    @classmethod
    def initialize(cls, path, volume, owner, standard=True, ebcdic=False, protect=False):
        if not path:
            raise TapeError('no tape is mounted')
        if standard and not re.fullmatch(r'[A-Za-z0-9]{1,6}', volume):
            raise TapeError('not a volume name (one to six letters and digits)')
        v = vol1(volume, owner, protect)
        write_image(path, [v.decode().encode(EBCDIC) if ebcdic else v, MARK, MARK] if standard else [MARK, MARK])

    def add_file(self, name, path, version, day, form, block, record, code, bs, size, ended=True):
        """a file of the data blocks BS put after the last one"""
        seq, volume = len(self.files) + 1, field(self.label, 5, 10)

        def two(kind, n):
            return [hdr1(kind, name, volume, seq, version, day, n), hdr2(kind, form, block, record, code, size, ended)]

        def coded(labels):
            return [b.decode().encode(EBCDIC) for b in labels] if self.ebcdic else labels
        self.put_on(coded(two('HDR', 0) + user_labels(path)) + [MARK] + bs + [MARK] +
                    coded(two('EOF', len(bs))) + [MARK, MARK])
        return self.files[-1]

    def put_on(self, new):
        write_image(self.path, self.blocks[:self.end] + new)
        self.__init__(self.path)

    def add(self, name, path, version, day, raw, code='jis16', block=2048):
        """a disk file.  RAW: 16-bit words (jis16), or ISO-2022-JP lines (jis7)"""
        self.initialized()
        ended = code != 'jis7' or raw.endswith(b'\n') or not raw
        if code == 'jis7' and self.label is not None:
            lines = raw.split(b'\n')[:-1] if ended else raw.split(b'\n')
            if self.ebcdic:
                if b'\x1b' in raw:
                    raise TapeError('no kanji on a tape in EBCDIC')
                lines = [ln.decode('latin-1').encode(EBCDIC, 'replace') for ln in lines]
            return self.add_file(name, path, version, day, 'D', block, min(block, 9999), code,
                                 d_blocks(lines, block, self.ebcdic), len(raw), ended)
        if self.label is not None:
            return self.add_file(name, path, version, day, 'F', block, 2 if code == 'jis16' else 1, code,
                                 f_blocks(raw, block), len(raw))
        if not raw:
            raise TapeError('an empty file needs labels')
        self.put_on([raw[i:i + block] for i in range(0, len(raw), block)] + [MARK, MARK])
        return self.files[-1]

    def chosen(self, what):
        """the files WHAT names: a number, a name or a pathname, `*` any
        characters; the newest of one pathname only"""
        what = what.strip()
        if what.isdigit():
            return [f for f in self.files if f.number == int(what)]
        if not what:
            return []
        rx = re.compile('.*'.join(re.escape(p) for p in what.split('*')), re.I)
        hit = {}
        for f in self.files:
            names = {f.name, f.path, base(f.path), base(f.path).rsplit('.', 1)[0]} - {''}
            if any(rx.fullmatch(n) for n in names):
                hit[f.path.rsplit('.', 1)[0] if f.path else f.number] = f
        return sorted(hit.values(), key=lambda f: f.number)


def base(path):
    return path.rsplit('>', 1)[-1]


def tape_name(name):
    """a file name as a tape takes it, 17 characters at most: a longer one
    keeps 13 of the name and its type (HELD usage, BCKFIF.ESP 953-967)"""
    if len(name) <= 17:
        return name
    ident, _, kind = name.rpartition('.')
    return (ident[:13] + '.' + kind if ident else name)[:17]


def volume_lines(t):
    t.initialized()
    n = '%d file%s' % (len(t.files), '' if len(t.files) == 1 else 's')
    if t.label is None:
        return ['no volume label', n]
    return ['Volume  : ' + field(t.label, 5, 10), 'Owner   : ' + field(t.label, 38, 51),
            'Access  : ' + ('protected' if field(t.label, 11, 11) else 'any'), 'Code    : ' + ('EBCDIC' if t.ebcdic else 'ASCII'), n]


HEAD = '%3s %-17s %4s  %-9s %4s %5s %6s %7s' % ('no', 'file identifier', 'gen', 'date', 'form', 'block', 'record', 'blocks')


def file_lines(t):
    t.initialized()
    if not t.files:
        return ['no files']
    out = [HEAD]
    for f in t.files:
        if f.labelled:
            out.append('%3d %-17s %4d  %-9s %4s %5d %6d %7d' % (
                f.number, f.name, f.generation, f.short_date(), f.form, f.block, f.record, len(f.blocks)))
            if f.path:
                out.append('    ' + f.path)
        else:
            out.append('%3d %-34s %4s %5d %6s %7d' % (f.number, '(no label)', f.form, f.block, '-', len(f.blocks)))
    return out


# ------------------------------------------------------------------ the models

DEV, LV, UV, STAT, MULTI = ('simpos##' + n for n in (
    'tape_device', 'labeled_volume', 'unlabeled_volume', 'tape_access_status', 'tape_multi_volume'))
TF, TAP = 'simpos##tape_file', 'simpos##tape_file_tap'
_USE = 'INTERPOLATED (HELD usage, kappa2 '
LABELS = {
    (MT, 'class', 'volume_label', 2): 'RECONSTRUCTED-FROM-MANUAL (IPSJ 36239 p7 `show volume label`); the lines OURS',
    (MT, 'class', 'file_labels', 2): 'RECONSTRUCTED-FROM-MANUAL (IPSJ 36239 p7 `show file label`); the lines OURS',
    (MT, 'class', 'save', 3):
        'RECONSTRUCTED-FROM-MANUAL (overview-e.tex 1437-1440 "saves disk files on magnetic tape"; IPSJ 36239 p7 '
        '`save to MT`); that a save goes after the last file INFERENCE (Kappa-II mounts to `append`); messages OURS',
    (MT, 'class', 'restore', 4):
        'RECONSTRUCTED-FROM-MANUAL (overview-e.tex 1437-1440 "and restores it"; IPSJ 36239 p7 `restore from MT`); '
        'that it makes a new version INFERENCE (TR-524 PDF p9); messages OURS',
    (MT, 'class', 'attributes', 4):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 36239 p7 `attribute`); which attributes INFERENCE: with labels or without is '
        'overview-e.tex 1264-1268, the code and the block length are what an exchange with other models needs',
    (MT, 'class', 'set_attributes', 4): 'INFERENCE (as attributes/4)',
    (MT, 'class', 'why', 2): 'OURS (what the drive last refused)',
    (DEV, 'class', 'get', 1): _USE + 'BCKFIF.ESP 884, "Cannot get device !!" when it fails; body OURS)',
    (DEV, 'class', 'release', 1): _USE + 'BCKFIF.ESP 937; body OURS)',
    (LV, 'instance', 'define', 2):
        _USE + 'BCKFIF.ESP 893, its list 1210-1245: volume_identifier, accessibility(protect), owner, label_code; '
        'body OURS)',
    (LV, 'instance', 'initialize', 2): _USE + 'BCKFIF.ESP 896, the unit; body OURS)',
    (LV, 'instance', 'mount', 3):
        _USE + 'BCKFIF.ESP 899, 908: the unit, `read` or `append`; that the volume on the drive must be the one '
        'defined INFERENCE; body OURS)',
    (LV, 'instance', 'dismount', 1): _USE + 'BCKFIF.ESP 932; body OURS)',
    (LV, 'instance', 'at_eov', 1):
        _USE + 'TGTSMT.ESP 161, BCKFIF.ESP 945: asked when a file cannot be opened; body OURS)',
    (UV, 'instance', 'initialize', 2): 'INFERENCE (as labeled_volume; the class is HELD usage, BCKFIF.ESP 69-70)',
    (TF, 'class', 'create', 3): _USE + 'TGTSMT.ESP 121, the file by its number, to be read; body OURS)',
    (TF, 'class', 'create', 4):
        _USE + 'TGTSMT.ESP 184, a new file by its name with [block_length(B),record_length(R)]; body OURS)',
    (TF, 'instance', 'define', 2): _USE + 'BCKFIF.ESP 1297; body OURS)',
    (TF, 'instance', 'open', 2):
        _USE + 'TGTSMT.ESP 118-160: on a mounted volume; a variable-length file opens as one, else as a fixed-length '
        'one; body OURS)',
    (TF, 'instance', 'close', 1): _USE + 'BCKFIF.ESP 1010; body OURS)',
    (TF, 'instance', 'file_name', 2): _USE + 'BCKFIF.ESP 1093; body OURS)',
    (TF, 'instance', 'record_length', 2): _USE + 'TGTSMT.ESP 126, in bytes; body OURS)',
    (TF, 'instance', 'tap', 2): _USE + 'BCKFIF.ESP 1000; body OURS)',
    (TF, 'instance', 'at_eof', 1): _USE + 'TGTSMT.ESP 206; body OURS)',
    (TF, 'instance', 'ask_status', 4):
        _USE + 'TGTSMT.ESP 211, 268: result, detail (`eof_detected`), detector; the other values OURS)',
    (TF, 'instance', 'multi_volume', 1):
        _USE + 'BCKFIF.ESP 1026: the file goes on in another volume; here none does, so it fails, OURS)',
    (TAP, 'instance', 'read', 2): _USE + 'BCKFIF.ESP 1067, a record into a string_buffer; body OURS)',
    (TAP, 'instance', 'write', 2): _USE + 'BCKFIF.ESP 1023, a record from a string_buffer; body OURS)',
    (TAP, 'instance', 'at_eof', 1): _USE + 'BCKFIF.ESP 1144; body OURS)',
}


def install(models, K, tools):
    import simpos_disk as SD
    import simpos_fs as FS

    def text(t):
        t = K.deref(t)
        return FS.text_of(t.codes()) if isinstance(t, K.Str) else None

    def attributes(m):
        if not hasattr(m, 'tape_attributes'):
            m.tape_attributes = dict(ATTRIBUTES)
        return m.tape_attributes

    def image(m):
        return getattr(m, 'tape', None) or IMAGE[0]

    def answer(n):
        """a model whose last argument gets its lines, or the refusal's text"""
        def deco(f):
            def run(m):
                try:
                    lines = f(m, *[text(m.x[i]) for i in range(n)])
                except TapeError as e:
                    lines = [str(e)]
                out = K.NIL
                for s in reversed(lines):
                    v = K.Str('')
                    v.set_codes(SD.codes_from_text(s))
                    out = K.Cons(v, out)
                return m.proceed() if m.unify(m.x[n], out) else m.fail()
            models[(MT, 'class', f.__name__, n + 2)] = run
            return run
        return deco

    def today(m):
        import datetime
        d = K.deref(m.get_slot(K.ClassRef('simpos##date_time'), 'date'))
        return datetime.date(1901, 1, 1) + datetime.timedelta(d)      # day 0, standin/date_time.esp year/8

    def full(m, path):
        """a pathname typed: `me:` and a bare name in the home directory"""
        path = path.strip()
        if path.startswith('me:'):
            path = path[3:]
        return path if path.startswith('>') else FS.ME + '>' + path

    def disk_files(m, path):
        """[(full name without version, version, file)], the newest version
        of each name unless PATH gives one"""
        d, name = full(m, path).rsplit('>', 1)
        dd = tools['lookup'](m, d or '>')
        if dd is None or not name:
            return []
        mt = re.fullmatch(r'(.+)\.(\d+)', name)
        want = None
        rx = re.compile('.*'.join(re.escape(p) for p in name.split('*')))
        names, t = set(), K.deref(m.get_slot(dd, 'entries'))
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if K.deref(e.args[1]).cid != 'simpos##directory':
                names.add(text(e.args[0]))
            t = K.deref(t.args[1])
        hits = sorted(n for n in names if rx.fullmatch(n))
        if not hits and mt and mt.group(1) in names:
            hits, want = [mt.group(1)], int(mt.group(2))
        out = []
        for n in hits:
            fs = [f for f in tools['files_named'](m, dd, n) if want in (None, f[0])]
            if fs:
                out.append(('%s>%s' % (d, n), fs[-1][0], fs[-1][1]))
        return out

    @answer(0)
    def volume_label(m):
        return volume_lines(Tape(image(m)))

    @answer(0)
    def file_labels(m):
        return file_lines(Tape(image(m)))

    def to_raw(codes, code):
        return SD.words(codes) if code == 'jis16' else \
            b'\n'.join(SD.jis_from_codes(ln) for ln in split(codes))

    def split(codes):
        out = [[]]
        for c in codes:
            if c == 10:
                out.append([])
            else:
                out[-1].append(c)
        return out

    def codes_in(m, f):
        """the SIMPOS codes of the tape file F: its own label tells the code,
        else the drive's attribute (a tape of another model: text, or as
        words when the attribute says so and no records are declared)"""
        code = f.code or ('jis7' if f.labelled else attributes(m)['code'])
        raw = f.data()
        if code == 'jis16':
            return [raw[i] << 8 | raw[i + 1] for i in range(0, len(raw) - 1, 2)]
        if f.form == 'D' and not f.ended:
            raw = raw[:-1]
        return SD.codes_from_jis(raw)[0]

    @answer(1)
    def save(m, path):
        t, a = Tape(image(m)), attributes(m)
        t.initialized()
        fs = disk_files(m, path)
        if not fs:
            raise TapeError('no such file')
        out = []
        for name, version, f in fs:
            codes = tools['codes_of'](m, f)
            if codes is None:
                out.append('%s: not a text file' % base(name))
                continue
            try:
                g = t.add(tape_name(base(name)), '%s.%d' % (name, version), version, today(m), to_raw(codes, a['code']),
                          a['code'], a['block'])
            except TapeError as e:
                return out + ['%s: %s' % (base(name), e)]
            out.append('%s.%d -> file %d, %d block%s' % (
                base(name), version, g.number, len(g.blocks), '' if len(g.blocks) == 1 else 's'))
        return out

    @answer(2)
    def restore(m, what, to):
        t = Tape(image(m))
        t.initialized()
        fs, to = t.chosen(what), to.strip()
        if not fs:
            raise TapeError('no such file on the tape')
        out = []
        for f in fs:
            own = re.sub(r'\.\d+$', '', f.path) or FS.ME + '>' + (
                f.name.lower().replace(' ', '_') or 'tape_%d' % f.number)
            place = own
            if to:
                place = full(m, to)
                d = tools['lookup'](m, place.rstrip('>'))
                if d is not None and K.deref(d).cid == 'simpos##directory':
                    place = place.rstrip('>') + '>' + base(own)
                elif len(fs) > 1:
                    raise TapeError('no such directory')
            d, name = place.rsplit('>', 1)
            dd = tools['lookup'](m, d)
            if dd is None:
                if to:
                    raise TapeError('no such directory')
                dd = tools['made_dir'](m, d)
            try:
                codes = codes_in(m, f)
            except TapeError as e:
                out.append(str(e))
                continue
            new = tools['new_file'](m, dd, re.sub(r'\.\d+$', '', name), codes)
            out.append('file %d -> %s' % (f.number, text(m.get_slot(new, 'full_name'))))
        return out

    def attributes_(m):
        """:attributes(#magnetic_tape, ^Label, ^Code, ^Block) -- LABELS"""
        a = attributes(m)
        return m.proceed() if m.unify(m.x[0], K.Atom(a['label'])) and m.unify(m.x[1], K.Atom(a['code'])) and \
            m.unify(m.x[2], a['block']) else m.fail()

    def set_attributes(m):
        """:set_attributes(#magnetic_tape, Label, Code, Block) -- LABELS"""
        lb, code, block = (K.deref(m.x[i]) for i in range(3))
        if lb.name not in ('standard', 'none') or code.name not in ('jis16', 'jis7') or \
                not isinstance(block, int) or not SMALLEST <= block <= 99998 or block % 2:
            return m.fail()
        attributes(m).update(label=lb.name, code=code.name, block=block)
        return m.proceed()

    models[(MT, 'class', 'attributes', 4)] = attributes_
    models[(MT, 'class', 'set_attributes', 4)] = set_attributes

    # -- the held interface.  An object's state is kept beside it (OURS)
    def state(m, o):
        if not hasattr(m, 'tape_objects'):
            m.tape_objects = {}
        return m.tape_objects.setdefault(id(o), (o, {}))[1]

    def model(cid, section, name, arity):
        """a model that fails, its reason kept for why/2, when the tape
        refuses; f(m, the arguments, the object last) -> False to fail, else
        what the arguments given as outputs are"""
        def deco(f):
            def run(m):
                try:
                    r = f(m, *[K.deref(m.x[i]) for i in range(arity)])
                except TapeError as e:
                    m.tape_why = str(e)
                    return m.fail()
                if r is False:
                    return m.fail()
                for i, v in (r or {}).items():
                    if not m.unify(m.x[i], v):
                        return m.fail()
                return m.proceed()
            models[(cid, section, name, arity)] = run
            return run
        return deco

    def definitions(t):
        """[{Name, Value}, ...], other elements passed over (TGTSMT.ESP's
        volume definition may hold `nil`)"""
        out, t = {}, K.deref(t)
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if isinstance(e, K.Vec) and len(e.args) == 2:
                v = K.deref(e.args[1])
                out[K.deref(e.args[0]).name] = text(v) if isinstance(v, K.Str) else \
                    v.name if isinstance(v, K.Atom) else v
            t = K.deref(t.args[1])
        return out

    @model(MT, 'class', 'why', 2)
    def why(m, _out, _c):
        return {0: K.Str(getattr(m, 'tape_why', 'the tape cannot be used'))}

    @model(DEV, 'class', 'get', 1)
    def device_get(m, _c):
        if getattr(m, 'tape_got', False):
            raise TapeError('the tape is in use')
        m.tape_got = True

    @model(DEV, 'class', 'release', 1)
    def device_release(m, _c):
        if not getattr(m, 'tape_got', False):
            return False
        m.tape_got = False

    @model(LV, 'instance', 'define', 2)
    def volume_define(m, defs, v):
        state(m, v).setdefault('defined', {}).update(definitions(defs))

    def begin(m, unit, v, standard):
        d = state(m, v).get('defined', {})
        if unit != 0:
            raise TapeError('no such unit')
        Tape.initialize(image(m), (d.get('volume_identifier') or '').strip(), (d.get('owner') or '').strip(), standard,
                        d.get('label_code') in ('ebcdic', 'ebicdic'), d.get('accessibility') == 'protect')

    @model(LV, 'instance', 'initialize', 2)
    def volume_initialize(m, unit, v):
        begin(m, unit, v, True)

    @model(UV, 'instance', 'initialize', 2)
    def unlabeled_initialize(m, unit, v):
        begin(m, unit, v, False)

    @model(LV, 'instance', 'mount', 3)
    def mount(m, unit, mode, v):
        s = state(m, v)
        d, t = s.get('defined', {}), Tape(image(m))
        t.initialized()
        want = (d.get('volume_identifier') or '').strip()
        if unit != 0 or t.label is None:
            raise TapeError('no such unit' if unit != 0 else 'no volume label')
        if want and a_characters(want, 6).rstrip() != field(t.label, 5, 10):
            raise TapeError('the volume is %s' % field(t.label, 5, 10))
        if field(t.label, 11, 11) and d.get('accessibility') != 'protect':
            raise TapeError('the volume is protected')
        if mode.name not in ('read', 'append') or mode.name == 'append' and not writable(t.path):
            raise TapeError('the tape is write protected')
        s.update(tape=t, mode=mode.name, missed=not t.files)

    def mounted(m, v):
        s = state(m, v)
        if 'tape' not in s:
            raise TapeError('no volume is mounted')
        return s

    @model(LV, 'instance', 'dismount', 1)
    def dismount(m, v):
        del mounted(m, v)['tape']

    @model(LV, 'instance', 'at_eov', 1)
    def at_eov(m, v):
        return None if mounted(m, v)['missed'] else False

    def created(m, c, **kw):
        f = K.new_instance(m.lib, c.cid, m)
        state(m, f).update(form='D' if 'variable' in c.cid else 'F', defined={}, **kw)
        return f

    @model(TF, 'class', 'create', 3)
    def file_by_number(m, _f, n, c):
        return {0: created(m, c, number=n)} if isinstance(n, int) else False

    @model(TF, 'class', 'create', 4)
    def file_by_name(m, _f, name, defs, c):
        if text(name) is None or not 0 < len(text(name)) <= 17:
            raise TapeError('not a file name')
        f = created(m, c, name=text(name))
        state(m, f)['defined'] = definitions(defs)
        return {0: f}

    @model(TF, 'instance', 'define', 2)
    def file_define(m, defs, f):
        state(m, f)['defined'].update(definitions(defs))

    @model(TF, 'instance', 'open', 2)
    def file_open(m, v, f):
        s, vol = state(m, f), mounted(m, v)
        t, d = vol['tape'], s['defined']
        if 'name' in s:                     # a new file, after the last
            if vol['mode'] != 'append':
                raise TapeError('the volume is mounted to be read')
            r, b = d.get('record_length', 4096), d.get('block_length', 4096)
            if not 2 <= r <= b - (4 if s['form'] == 'D' else 0) or s['form'] == 'F' and b % r or r % 2:
                raise TapeError('the block and record lengths do not fit')
            s.update(open='append', record=r, block=b, records=[], volume=v)
            return None
        vol['missed'] = s['number'] > len(t.files)
        if vol['missed'] or s['number'] < 1:
            return False
        g = t.files[s['number'] - 1]
        if (g.form in 'DV') != (s['form'] == 'D'):
            return False                    # of the other kind (TGTSMT.ESP tries both)
        g.checked()
        s.update(open='read', record=g.record - (4 if s['form'] == 'D' else 0), records=g.records(), at=0, name_read=base(g.path) or g.name, ended=False)

    def opened(m, f, mode=None):
        s = state(m, f)
        if 'open' not in s or mode and s['open'] != mode:
            raise TapeError('the file is not open')
        return s

    @model(TF, 'instance', 'close', 1)
    def file_close(m, f):
        s = opened(m, f)
        if s['open'] == 'append':
            t, d = mounted(m, s['volume'])['tape'], s['form'] == 'D'
            raw = b''.join(s['records'])
            bs = d_blocks(s['records'], s['block'], t.ebcdic) if d else f_blocks(raw, s['block'])
            t.add_file(s['name'], s['name'], 1, today(m), s['form'], s['block'], s['record'] + (4 if d else 0), 'jis16', bs, len(raw))
        del s['open']

    @model(TF, 'instance', 'file_name', 2)
    def file_name(m, _n, f):
        s = state(m, f)
        n = s.get('name') or s.get('name_read')
        return {0: K.Str(n)} if n else False

    @model(TF, 'instance', 'record_length', 2)
    def record_length(m, _n, f):
        return {0: opened(m, f)['record']}

    @model(TF, 'instance', 'tap', 2)
    def file_tap(m, _t, f):
        opened(m, f)
        t = K.new_instance(m.lib, TAP, m)
        state(m, t)['file'] = f
        return {0: t}

    def at_end(m, f):
        s = opened(m, f, 'read')
        return None if s['at'] >= len(s['records']) else False
    model(TF, 'instance', 'at_eof', 1)(at_end)

    @model(TAP, 'instance', 'at_eof', 1)
    def tap_at_eof(m, t):
        return at_end(m, state(m, t)['file'])

    @model(TF, 'instance', 'ask_status', 4)
    def ask_status(m, _r, _d, _w, f):
        s = state(m, f)
        eof = s.get('ended', False)
        return {0: K.Atom('abnormal' if eof else 'normal'), 1: K.Atom('eof_detected' if eof else 'none'),
                2: K.Atom('tape')}

    @model(TF, 'instance', 'multi_volume', 1)
    def goes_on(m, f):
        return False

    @model(TAP, 'instance', 'read', 2)
    def tap_read(m, b, t):
        s = opened(m, state(m, t)['file'], 'read')
        if s['at'] >= len(s['records']):
            s['ended'] = True
            return False
        raw = s['records'][s['at']]
        s['at'] += 1
        v = K.Str('')
        v.set_codes([raw[i] << 8 | raw[i + 1] for i in range(0, len(raw) - 1, 2)])
        m.set_slot(b, 'data', v)
        m.set_slot(b, 'data_size', len(raw))

    @model(TAP, 'instance', 'write', 2)
    def tap_write(m, b, t):
        s = opened(m, state(m, t)['file'], 'append')
        v = K.deref(m.get_slot(b, 'data'))
        if not isinstance(v, K.Str):
            return False
        raw = SD.words(v.codes()) if v.type != 8 else bytes(c & 255 for c in v.codes())
        if len(raw) > s['record'] or s['form'] == 'F' and len(raw) != s['record']:
            raise TapeError('the record is not %d bytes' % s['record'])
        s['records'].append(raw)

    for k in LABELS:
        assert k in models, k


# ------------------------------------------------------------------- the drive

ITEM = '{"MT utility",     simpos##mt_utility}'
COMMANDS = ['initialize volume', 'show volume label', 'show file label', 'save to MT', 'restore from MT',
            'attribute', 'exit']
MENU_AT = (920, 120)            # the tape menu's place (mt_utility.esp)


def install_item(m):
    """the manipulator in the system menu (after what is there)"""
    import drawing as D
    D.add_items(m, [ITEM])


def command(name, *answers):
    out = ['click l %d %d' % (MENU_AT[0] + 60, MENU_AT[1] + 27 + 16 * COMMANDS.index(name)), 'quiet']
    for a in answers:
        out += ([('text', a)] if a else []) + ['key enter', 'quiet']
    return out


NOTE = 'A tape for the PSI.\n磁気テープの試験\nend'


def prepared(image, files=(('memo.txt', NOTE),)):
    def prepare(m):
        import simpos_disk as SD
        import simpos_fs as FS
        import simpos_tools as ST
        install_item(m)
        m.tape = image
        for n, s in files:
            f = ST.place(m, FS.ME, n, '')
            codes = SD.codes_from_text(s)
            m.get_slot(f, 'contents').set_codes(codes)
            m.set_slot(f, 'size', 2 * len(codes))
    return prepare


def trip():
    import drawing as D
    return [
        ('1_menu', D.menu_item(8)),
        ('2_definition', command('initialize volume') + field_typed(0, 'ICOT01') + field_typed(2, 'pmpsi')),
        ('2_initialized', choice(3, 4) + [('text', 'yes'), 'key enter', 'quiet']),
        ('3_volume', command('show volume label')),
        ('4_saved', command('save to MT', 'memo.txt') + command('save to MT', '*.init')),
        ('5_attribute', command('attribute')),
        ('6_files', choice(20, 1) + choice(3, 3) + command('save to MT', 'memo.txt') + command('show file label')),
        ('7_restored', command('restore from MT', '4', '')),
        ('8_exit', command('exit')),
    ]


def choice(col, row):
    """a cell of the choice window at (360, 280), as test_spooler.py's"""
    return ['click l %d %d' % (362 + 11 * col + 5, 305 + 14 * row), 'quiet']


def field_typed(row, s):
    """a string item of ` volume  definition `"""
    return choice(22, row) + [('text', s), 'key enter', 'quiet']


def run(image, plan=None, stages=None, files=(('memo.txt', NOTE),)):
    import simpos_tools as ST
    return ST.run(plan or trip(), prepared(image, files), stages)


def transcript(m):
    import simpos_tools as ST
    import kl0 as K
    P = m.get_slot(K.ClassRef('simpos##mt_utility'), 'last')
    return ST.pane_history(m, m.get_slot(P, 'text'))


def main(argv):
    if argv[:1] == ['list'] and len(argv) == 2:
        t = Tape(argv[1])
        print('\n'.join(volume_lines(t) + file_lines(t)))
        return 0
    if argv[:1] == ['extract'] and len(argv) == 3:
        sys.stdout.buffer.write(Tape(argv[1]).files[int(argv[2]) - 1].data())
        return 0
    if argv[:1] == ['run']:
        import tempfile
        import tutorial
        with tempfile.TemporaryDirectory() as d:
            sess, stop, frames = run(os.path.join(d, 'tape.tap'))
        print('\n'.join('| ' + s for s in transcript(sess.m)))
        print('stop:', stop)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for k, rows in frames.items():
                tutorial.png(rows, os.path.join(out, 'magnetic_tape_%s.png' % k))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
