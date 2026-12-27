#!/usr/bin/env python3
"""SIMPOS's tree kept on a host directory, and the apps' sources in the
tree (OURS throughout, 2026-12-14; the owner: "Will the apps source code
be in the environment so I can improve/change them?").

THE TEXT CODES.  A SIMPOS text file is 16-bit JIS words, high byte first
(MEASURED on the held psdpim login.com, psi/simpos_fs.py codes_of): an
ASCII letter is its full-width JIS code (row 0x23, punctuation row 0x21:
kl0's own mapping, kl0._decode), a newline 0x000a.  The held IFS sources
are ISO-2022-JP bytes (or plain ASCII); `codes_from_jis` reads them pair
by pair with no detour through Unicode, and `jis_from_codes` writes them
back with the escapes the file used.  OURS beyond the measured form: a
tab is 0x0009, any other control byte (a form feed, a CR) its own value,
a byte of 0x80 or more outside two-byte mode its own value, a half-width
katakana byte B (ESC ( I) is 0x0e00 + B; in two-byte mode every pair is
one code (papyrus and euod hold pairs such as 0x005d and 0x0104).

THE SOURCES (`place_sources`, when simpos_fs.SOURCES): every ESP member
(by content, psi/esp_census.py esp_files) of the 14 SIMPOS applications
that run (APPS) is placed at `>sys>user>pmpsi>src>APP>MEMBER` (OURS place;
`/` and a nested archive's `!` become `>`; papyrus's `x.esp.1` keeps its
version, every other member is version 1), its contents
codes_from_jis(the member's bytes less the NUL padding at its end,
`unpadded`).  Measured 2026-12-14 on the 985 members: jis_from_codes gives
back the unpadded bytes exactly for 856 (2026-12-15 with cil's 32: 1,017
members, 888 exact, the same 129 differing); the other 129 differ only in
choices SIMPOS's 16-bit form does not record (which escape the Unix copy
used to leave two-byte mode, `ESC ( J` or `ESC ( H`; a full-width letter or
comma written in two-byte mode, the same code as its ASCII one), so their
codes are still the held text's (psi/test_simpos_disk.py pins the counts).
Our stand-ins (psi/standin/*.esp, UTF-8) go to `>sys>src>standin>` by
codes_from_text.  The contents are read on first use (LazyStr).

THE DISK (`Disk`, when simpos_fs.DISK): a host directory, by default
~/simpos-disk (tools/simpos_live.py --disk DIR, --no-disk), mirrors the
tree: `>sys>user>pmpsi>a.esp` version 3 is `sys/user/pmpsi/a.esp.3`, its
bytes the codes as 16-bit words (`words`), the held text files' own form.
Versions are kept until removed by hand (TR-524 PDF p9, folio 8: versions
are preserved until the user purges them).  Boot mounts the held tree
(psi/simpos_fs.py), then the sources, then the disk's files on top: a
version the tree has is replaced, the others added.  A host file with no
version (`a.esp`, dropped in by the user) is read as UTF-8 text at the
next start, becomes the next version of its name, and moves to `.adopted/`.
A disk file that SIMPOS deletes, purges or renames moves to `.deleted/`
(not mounted again: undelete across sessions is not stood in).  A held or
placed file (the archive brings it back at each boot) deleted, purged or
renamed is recorded as `PATH.VERSION` in `.removed`, and the next start
leaves it out (never a file the disk itself holds).

THE REPLAY RULE.  The live view takes back a refused batch by booting
again and replaying every batch taken before it (tools/simpos_live.py
sessions).  So the disk is read ONCE, when the process starts (the
snapshot, `Disk.__init__`), and every boot of the process mounts that same
snapshot; nothing is written as it happens.  `sync(m)`, called at each
idle moment (tools/simpos_live.py Session.run: every batch before it ran
without a refusal), compares the tree with the tree as it booted (each
file object and its contents object, by identity) and writes each new or
changed file's PATH.VERSION, unless the disk already holds those very
bytes.  A refused batch never reaches an idle moment, so it is never
written; a replay remakes the same files with the same versions (the same
snapshot under it), and they are found on the disk already: nothing is
written twice.  Files put in the host directory during a session appear
at the next start.

PRECEDENCE.  The tree holds every version, so SIMPOS itself (Pmacs's
C-x C-f, the Librarian's Catalogue, fxd and include) takes the newest: an
edited source wins in the session and in every later one.  What is
compiled on the host at boot follows the same rule: espc.standins() takes
a stand-in's newest disk version over the repository's (if it compiles
whole; else the repository's, with a notice), psi/chal.py the edited CHAL
members.  `--held` (SIMPOS_HELD=1) boots without the edits; deleting the
`.N` files from the disk goes back for good.
"""
import array
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ('', '../tools', '../ref/pimm', '../asm/simpos_census'):
    if os.path.join(HERE, _p) not in sys.path:
        sys.path.append(os.path.join(HERE, _p))

import kl0 as K  # noqa: E402

# ASCII -> its SIMPOS code (kl0._decode's mapping: row 0x23 for letters and
# digits, row 0x21 for space and punctuation; one to one on 0x20-0x7e)
_ASCII = {}
_FROM_CODE = {}


def _tables():
    if not _ASCII:
        import ptfdump as P
        punct = {v: k for k, v in P.PUNCT.items()}
        for b in range(0x20, 0x7f):
            c = chr(b)
            code = 0x2100 | punct[c] if c in punct else 0x2300 | b
            _ASCII[b] = code
            _FROM_CODE[code] = b
    return _ASCII, _FROM_CODE


KANA0 = 0x0e00      # OURS: a half-width katakana byte B is KANA0 + B


def codes_from_jis(raw):
    """ISO-2022-JP (or ASCII) bytes -> (codes, escapes).  ESCAPES: the
    escape sequences the file uses to enter two-byte and one-byte mode,
    first seen (for jis_from_codes)."""
    asc, _ = _tables()
    out = []
    i, n, mode = 0, len(raw), 'a'
    kin, kout = None, None
    while i < n:
        b = raw[i]
        if b == 0x1b and i + 2 < n:
            s = raw[i + 1:i + 3]
            if s in (b'(B', b'(J', b'(H'):
                mode = 'a'
                kout = kout or s
                i += 3
                continue
            if s in (b'$@', b'$B'):
                mode = 'k'
                kin = kin or s
                i += 3
                continue
            if s == b'(I':
                mode = 'h'
                i += 3
                continue
        if mode == 'k' and b not in (0x0a, 0x0d, 0x1b) and i + 1 < n and raw[i + 1] not in (0x0a, 0x0d, 0x1b):
            # any pair in two-byte mode is one code (papyrus my_expand.esp
            # 0x005d, euod calc.esp 0x0104: SIMPOS's own non-JIS codes)
            out.append(b << 8 | raw[i + 1])
            i += 2
            continue
        if mode == 'h' and 0x21 <= b < 0x60:
            out.append(KANA0 + b)
            i += 1
            continue
        out.append(asc.get(b, b))
        i += 1
    return out, (kin or b'$B', kout or b'(B')


def jis_from_codes(codes, escapes=(b'$B', b'(B')):
    """The inverse of codes_from_jis: codes -> ISO-2022-JP bytes."""
    _, back = _tables()
    kin, kout = escapes
    out = bytearray()
    mode = 'a'
    for c in codes:
        if c in back or c < 0x20 or 0x7f <= c < 0x100:
            want, bs = 'a', bytes([back.get(c, c)])
        elif KANA0 <= c < KANA0 + 0x80:
            want, bs = 'h', bytes([c - KANA0])
        else:
            want, bs = 'k', bytes([c >> 8, c & 0xff])
        if want != mode:
            out += b'\x1b' + {'a': kout, 'k': kin, 'h': b'(I'}[want]
            mode = want
        out += bs
    if mode != 'a':
        out += b'\x1b' + kout
    return bytes(out)


def codes_from_text(text):
    """A host text (str) -> codes: ASCII as above, a newline 0x000a, a
    control character its value, any other character its JIS X 0208 code
    (EUC-JP's two bytes less 0x8080), else its JIS X 0213 plane-1 code
    (euc_jis_2004: the circled digits, the guillemets in the stand-ins'
    comments; OURS), else 0x222e (the geta mark, OURS)."""
    asc, _ = _tables()
    out = []
    for ch in text:
        o = ord(ch)
        if o < 0x80:
            out.append(asc.get(o, o))
            continue
        if 0xff61 <= o <= 0xff9f:
            out.append(KANA0 + o - 0xff61 + 0x21)
            continue
        code = None
        for enc in ('euc_jp', 'euc_jis_2004'):
            try:
                b = ch.encode(enc)
            except UnicodeEncodeError:
                continue
            if len(b) == 2:
                code = (b[0] & 0x7f) << 8 | (b[1] & 0x7f)
                break
        out.append(0x222e if code is None else code)
    return out


def text_from_codes(codes):
    """codes -> str (the inverse of codes_from_text; the decoding
    esplex.decode gives an ISO-2022-JP file: EUC-JP pairs, an unmapped
    pair U+3013)."""
    _, back = _tables()
    out = []
    for c in codes:
        if c in back:
            out.append(chr(back[c]))
        elif c < 0x20 or 0x7f <= c < 0x100:
            out.append(chr(c))
        elif KANA0 <= c < KANA0 + 0x80:
            out.append(chr(0xff61 + c - KANA0 - 0x21))
        else:
            b = bytes([c >> 8 | 0x80, c & 0xff | 0x80])
            for enc in ('euc_jp', 'euc_jis_2004'):
                try:
                    out.append(b.decode(enc))
                    break
                except UnicodeDecodeError:
                    continue
            else:
                out.append('〓')
    return ''.join(out)


def words(codes):
    """codes -> the file's bytes on the host disk (16-bit words, high byte
    first: the held text files' form, psi/simpos_fs.py codes_of).  A code
    wider than 16 bits (a 32-bit string's) keeps its low 16 bits (OURS)."""
    a = array.array('H', [c & 0xffff for c in codes])
    if sys.byteorder == 'little':
        a.byteswap()
    return a.tobytes()


def from_words(raw):
    """the inverse of words()"""
    a = array.array('H', raw[:len(raw) & ~1])
    if sys.byteorder == 'little':
        a.byteswap()
    return a.tolist()


# -- the apps' sources in the tree (OURS place) ------------------------------

SRC = '>sys>user>pmpsi>src'       # the held apps' sources (OURS place; me: is >sys>user>pmpsi)
STANDIN_SRC = '>sys>src>standin'  # our stand-ins' sources (OURS place)
STANDIN = os.path.join(HERE, 'standin')
IFS = os.path.join(HERE, '..', 'docs', 'nonlocal', 'ifs')
# the SIMPOS applications that run: docs/run_everything_plan.md's rows E:
# with status DONE or PARTIAL (2026-12-14), each from the archive its row
# compiles (psi/esp_census.py ROWS, the first archive); the members that
# are ESP by content (esp_census.esp_files) are placed; cil since its
# row turned PARTIAL (2026-12-15, psi/readme/cil.md: 32 ESP members; its
# .spec files are not ESP by content and are not placed)
APPS = ['cal_esp', 'chal', 'cil', 'disc', 'euod', 'fuzclust', 'gog_esp', 'icotext', 'knov', 'kwic_esp',
        'papyrus', 'sum', 'txtstrct', 'utter']
INDEX_VERSION = 2


def _cache_dir():
    d = os.environ.get('SIMPOS_CACHE') or os.path.join(os.path.expanduser('~'), '.cache', 'simpos-live')
    os.makedirs(d, exist_ok=True)
    return d


def split_version(name):
    """'a.esp.3' -> ('a.esp', 3); 'a.esp' -> ('a.esp', None) (kl0
    fs_walk's rule: three parts or more, the last one digits)"""
    parts = name.split('.')
    if len(parts) >= 3 and parts[-1].isdigit():
        return '.'.join(parts[:-1]), int(parts[-1])
    return name, None


def _archive_rel(app):
    import esp_census as C
    return {r[0]: r for r in C.ROWS}[app][3][0]


_ARCH = {}


def app_files(app):
    """{member: bytes} of APP's archive (esp_census.read_archive: nested
    tars as `outer!inner`), read in memory and kept"""
    if app not in _ARCH:
        import esp_census as C
        _ARCH[app] = C.read_archive(_archive_rel(app))[0]
    return _ARCH[app]


def member_place(app, member):
    """(SIMPOS path without version, version) of APP's MEMBER: under
    SRC>APP, the member's `/` and a nested archive's `!` as `>`; a name
    ending in a version (papyrus's `buffer_goal.esp.1`) keeps it, else 1"""
    comps = member.replace('!', '/').split('/')
    name, v = split_version(comps[-1])
    return '>'.join([SRC, app] + comps[:-1] + [name]), v or 1


def unpadded(raw):
    """a held member's bytes without the NUL bytes padding its end (76 of
    the 1,017 placed members, 75 of 985 before cil: the Unix copy's padding to a block, not text,
    INFERENCE as esplex reads a NUL; the held SIMPOS reader refuses them:
    CHAL pre.esp's catalogue stopped at `second on <0000>...`).  OURS."""
    return raw.rstrip(b'\0')


def _stamp(paths):
    return [[os.path.basename(p), os.stat(p).st_size, int(os.stat(p).st_mtime)] for p in paths]


_INDEX = {}


def source_index():
    """[(SIMPOS path, version, number of codes, origin)] of every placed
    source; ORIGIN ['app', APP, MEMBER] or ['standin', FILE].  Built once
    (about 10 s: the 13 archives are read) and kept, in memory and as JSON
    in $SIMPOS_CACHE (default ~/.cache/simpos-live), keyed by the archives'
    and the stand-ins' sizes and times: derived data, never the repo."""
    import json
    stand = sorted(os.path.join(STANDIN, f) for f in os.listdir(STANDIN) if f.endswith('.esp'))
    key = json.loads(json.dumps([INDEX_VERSION, APPS, [_archive_rel(a) for a in APPS], _stamp(stand),
                                 _stamp([os.path.join(IFS, _archive_rel(a)) for a in APPS])]))
    if _INDEX.get('key') == key:
        return _INDEX['rows']
    path = os.path.join(_cache_dir(), 'src_index.json')
    try:
        with open(path) as f:
            got = json.load(f)
        if got['key'] == key:
            _INDEX.update(key=key, rows=[tuple(r) for r in got['rows']])
            return _INDEX['rows']
    except (OSError, ValueError, KeyError):
        pass
    import esp_census as C
    out = []
    for app in APPS:
        files = app_files(app)
        for member, _text in C.esp_files(files):
            p, v = member_place(app, member)
            out.append((p, v, len(codes_from_jis(unpadded(files[member]))[0]), ['app', app, member]))
    for p in stand:
        with open(p, 'rb') as f:
            n = len(codes_from_text(f.read().decode('utf-8')))
        out.append((STANDIN_SRC + '>' + os.path.basename(p), 1, n, ['standin', os.path.basename(p)]))
    _INDEX.update(key=key, rows=out)
    tmp = '%s.%d' % (path, os.getpid())
    with open(tmp, 'w') as f:
        json.dump({'key': key, 'rows': out}, f)
    os.replace(tmp, path)
    return out


def origin_codes(origin):
    """the codes of a placed source, read from its ORIGIN (source_index)"""
    if origin[0] == 'app':
        return codes_from_jis(unpadded(app_files(origin[1])[origin[2]]))[0]
    with open(os.path.join(STANDIN, origin[1]), 'rb') as f:
        return codes_from_text(f.read().decode('utf-8'))


class LazyStr(K.Str):
    """A file's contents read when first asked for (the placed sources:
    11 MB of held text is not read at each boot).  OURS."""
    __slots__ = ('_load',)

    def __init__(self, load):
        K.Str.__init__(self, '')
        self._load = load

    def _force(self):
        if self._load is not None:
            load, self._load = self._load, None
            self._codes, self._text = list(load()), None

    @property
    def text(self):
        self._force()
        return K.Str.text.fget(self)

    @text.setter
    def text(self, v):
        self._load = None
        K.Str.text.fset(self, v)

    def code_list(self):
        self._force()
        return K.Str.code_list(self)

    def set_codes(self, codes):
        self._load = None
        K.Str.set_codes(self, codes)


def _name_str(name):
    s = K.Str('')
    s.set_codes(codes_from_text(name))
    return s


def add_file(m, d, dpath, name, version, contents, size):
    """a binary_file NAME.VERSION in directory D (path DPATH), as
    psi/simpos_fs.py mount makes one"""
    f = K.new_instance(m.lib, 'simpos##binary_file', m)
    for k, v in (('name', _name_str(name)), ('version', version), ('size', size),
                 ('full_name', _name_str('%s>%s.%d' % (dpath, name, version))),
                 ('directory', d), ('contents', contents)):
        m.set_slot(f, k, v)
    m.set_slot(d, 'entries', K.Cons(K.Vec([_name_str(name), f]), m.get_slot(d, 'entries')))
    return f


def entries(m, d):
    """[(name, node)] of directory D"""
    out, t = [], K.deref(m.get_slot(d, 'entries'))
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        out.append((K.deref(e.args[0]).text, K.deref(e.args[1])))
        t = K.deref(t.args[1])
    return out


def place_sources(m, directory):
    """every source of source_index() in the tree, its contents lazy"""
    for p, v, n, origin in source_index():
        dpath, name = p.rsplit('>', 1)
        add_file(m, directory(dpath), dpath, name, v,
                 LazyStr(lambda o=origin: origin_codes(o)), 2 * n)


# -- the host disk -------------------------------------------------------------

DEFAULT_DISK = os.path.join(os.path.expanduser('~'), 'simpos-disk')
README = '''A SIMPOS disk (pim/psi/simpos_disk.py, OURS).
Each file is SIMPOS's PATH.VERSION: >sys>user>pmpsi>a.esp version 3 is
sys/user/pmpsi/a.esp.3, its bytes SIMPOS text codes (16-bit JIS words, high
byte first).  `python3 -I pim/psi/simpos_disk.py cat FILE` prints one.
A file put here with no version (a.esp) is read as UTF-8 text at the next
start, becomes the next version of its name, and moves to .adopted/.
A file deleted or purged in SIMPOS moves to .deleted/; a held file deleted
or purged is listed in .removed (remove its line to have it back).
'''


class Disk:
    """A host directory holding SIMPOS files (module docstring, THE DISK).
    The directory is read ONCE, when the Disk is made (the snapshot); every
    boot of the process mounts that snapshot, and sync() writes the
    tree's new and changed files.  OURS."""

    def __init__(self, root, interval=0.0):
        self.root = os.path.abspath(os.path.expanduser(root))
        self.interval = interval
        self.last = 0.0
        self.files = {}         # SIMPOS path (no version) -> {version: codes}
        self.dirs = set()       # SIMPOS directory paths
        self.dropins = []       # [(SIMPOS path, host path)]: unversioned host files
        self.written = []       # host paths written by sync(), in order
        self.deleted = []       # host paths moved to .deleted by sync()
        self.notices = []       # what boot took from the disk (edited sources)
        self.told = set()       # the notices already printed (tools/simpos_live.py)
        self._attach()
        self._scan()

    # what the disk is kept on: these seven, and _adopt's drop-in files
    # (psi/simpos_volume.py ImageDisk has its own)
    def _attach(self):
        os.makedirs(self.root, exist_ok=True)
        readme = os.path.join(self.root, '.README')
        if not os.path.exists(readme):
            self._write(readme, README.encode())

    def _read(self, path):
        """the bytes at PATH (host's), or None"""
        try:
            with open(path, 'rb') as fh:
                return fh.read()
        except OSError:
            return None

    def _mkdir(self, spath):
        os.makedirs(self.host(spath), exist_ok=True)

    def _retire(self, path):
        """PATH deleted in SIMPOS: moved to .deleted/; False if not there"""
        if not os.path.exists(path):
            return False
        dest = os.path.join(self.root, '.deleted', os.path.relpath(path, self.root))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        os.replace(path, dest)
        return True

    def _tombstone(self, line):
        """the held file LINE (PATH.VERSION) left out from the next start"""
        with open(os.path.join(self.root, '.removed'), 'a', encoding='utf-8') as fh:
            fh.write(line + '\n')

    def host(self, spath, version=None):
        rel = spath.lstrip('>').replace('>', os.sep)
        return os.path.join(self.root, rel + ('' if version is None else '.%d' % version))

    def _scan(self):
        self.removed = set()        # SIMPOS PATH.VERSION of held files removed (.removed)
        try:
            with open(os.path.join(self.root, '.removed'), encoding='utf-8') as fh:
                self.removed = {ln.strip() for ln in fh if ln.strip()}
        except OSError:
            pass
        self.tombstones = set(self.removed)     # .removed as it is now (written by _gone)
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith('.'))
            rel = os.path.relpath(dirpath, self.root)
            sdir = '' if rel == '.' else '>' + rel.replace(os.sep, '>')
            if sdir:
                self.dirs.add(sdir)
            for fn in sorted(filenames):
                if fn.startswith('.'):
                    continue
                name, v = split_version(fn)
                full = os.path.join(dirpath, fn)
                if v is None:
                    self.dropins.append((sdir + '>' + fn, full))
                    continue
                with open(full, 'rb') as f:
                    self.files.setdefault(sdir + '>' + name, {})[v] = from_words(f.read())

    def newest(self, spath, above=0):
        """(version, codes) of the newest version of SPATH on the disk
        above version ABOVE, or None"""
        vs = [v for v in self.files.get(spath, {}) if v > above]
        return (max(vs), self.files[spath][max(vs)]) if vs else None

    def _write(self, path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + '.tmp%d' % os.getpid()
        with open(tmp, 'wb') as f:
            f.write(data)
        os.replace(tmp, path)

    def _adopt(self, m, directory):
        """the host files with no version (dropped in by the user): each
        becomes the next version of its name, UTF-8 text read as SIMPOS
        text codes; the original goes to .adopted/ (first boot only)"""
        for spath, full in self.dropins:
            dpath, name = spath.rsplit('>', 1)
            have = [K.deref(m.get_slot(x, 'version')) for n, x in entries(m, directory(dpath))
                    if n == name and x.cid == 'simpos##binary_file']
            v = max(have + list(self.files.get(spath, {})) + [0]) + 1
            with open(full, 'rb') as f:
                codes = codes_from_text(f.read().decode('utf-8', errors='replace'))
            self._write(self.host(spath, v), words(codes))
            dest = os.path.join(self.root, '.adopted', os.path.relpath(full, self.root))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if os.path.exists(dest):
                dest += '.%d' % int(time.time())
            os.replace(full, dest)
            self.files.setdefault(spath, {})[v] = codes
            self.notices.append('adopted %s as %s.%d' % (full, spath, v))
        self.dropins = []

    def mount(self, m, directory):
        """the snapshot into machine M's tree (DIRECTORY(path) makes or
        finds a directory): a version the tree has already (a held file
        changed in place) is replaced, the others added.  Remembers which
        files came from the disk (for a delete, sync)."""
        self._adopt(m, directory)
        for d in sorted(self.dirs):
            directory(d)
        origin = {}
        for spath in sorted(self.files):
            dpath, name = spath.rsplit('>', 1)
            d = directory(dpath)
            have = {K.deref(m.get_slot(x, 'version')): x for n, x in entries(m, d)
                    if n == name and x.cid == 'simpos##binary_file'}
            for v, codes in sorted(self.files[spath].items()):
                s = K.Str('')
                s.set_codes(codes)
                if v in have:
                    f = have[v]
                    m.set_slot(f, 'contents', s)
                    m.set_slot(f, 'size', 2 * len(codes))
                else:
                    f = add_file(m, d, dpath, name, v, s, 2 * len(codes))
                origin[id(f)] = (f, self.host(spath, v))
        m.disk_origin = origin
        for line in sorted(self.removed):
            dpath, nv = line.rsplit('>', 1)
            name, v = split_version(nv)
            if not dpath or v is None:
                continue
            d = directory(dpath)
            keep, t = [], K.deref(m.get_slot(d, 'entries'))
            while isinstance(t, K.Cons):
                e = K.deref(t.args[0])
                x = K.deref(e.args[1])
                if not (K.deref(e.args[0]).text == name and isinstance(x, K.Instance)
                        and x.cid == 'simpos##binary_file' and K.deref(m.get_slot(x, 'version')) == v
                        and id(x) not in origin):     # the disk's own file is never hidden
                    keep.append(e)
                t = K.deref(t.args[1])
            lst = K.NIL
            for e in reversed(keep):
                lst = K.Cons(e, lst)
            m.set_slot(d, 'entries', lst)

    def walk(self, m):
        """[(directory path, name, file)], [directory paths] of M's tree"""
        files, dirs = [], []
        stack = [('', K.deref(m.get_slot(K.ClassRef('simpos##directory'), 'root')))]
        while stack:
            path, d = stack.pop()
            dirs.append(path)
            for name, x in entries(m, d):
                if not isinstance(x, K.Instance):
                    continue
                if x.cid == 'simpos##directory':
                    stack.append((path + '>' + name, x))
                elif x.cid == 'simpos##binary_file':
                    files.append((path, name, x))
        return files, dirs

    def sync(self, m, force=False):
        """Write what changed in M's tree since the session's start to the
        disk (module docstring, THE REPLAY RULE).  The first call on a
        machine only records the tree as it booted."""
        now = time.time()
        if not force and self.interval and now - self.last < self.interval:
            return 0
        self.last = now
        files, dirs = self.walk(m)
        base = getattr(m, 'disk_base', None)
        if base is None:
            m.disk_base = {id(f): (f, K.deref(m.get_slot(f, 'contents')), p, n, K.deref(m.get_slot(f, 'version')))
                           for p, n, f in files}
            m.disk_dirs = set(dirs)
            return 0
        wrote = 0
        seen = set()
        origin = m.__dict__.setdefault('disk_origin', {})
        for p, n, f in files:
            seen.add(id(f))
            c = K.deref(m.get_slot(f, 'contents'))
            v = K.deref(m.get_slot(f, 'version'))
            b = base.get(id(f))
            if b is not None and b[1] is c and b[2:] == (p, n, v):
                continue
            if b is not None and b[2:] != (p, n, v):
                self._gone(m, f, *b[2:])        # renamed: its old place is gone
            base[id(f)] = (f, c, p, n, v)
            if not isinstance(c, K.Str) or not isinstance(v, int):
                continue
            data = words(c.codes())
            path = self.host(p + '>' + n, v)
            origin[id(f)] = (f, path)
            if self._read(path) == data:
                continue
            self._write(path, data)
            self.written.append(path)
            wrote += 1
        for p in dirs:
            if p not in m.disk_dirs:
                m.disk_dirs.add(p)
                self._mkdir(p)
        for k in [k for k in base if k not in seen]:
            f, _c, p, n, v = base.pop(k)
            self._gone(m, f, p, n, v)
        return wrote

    def _gone(self, m, f, p, n, v):
        """File F is no longer P>N.V (deleted, purged, renamed): a file the
        disk holds there moves to .deleted/; a held or placed one (the
        archive brings it back at each boot) is recorded in .removed, and
        mount leaves it out from the next start on.  OURS."""
        if not isinstance(v, int):
            return
        hit = getattr(m, 'disk_origin', {}).get(id(f))
        path = self.host(p + '>' + n, v)
        if hit is not None and hit[1] == path:
            if self._retire(path):
                self.deleted.append(path)
            return
        line = '%s>%s.%d' % (p, n, v)
        if line not in self.tombstones:
            self.tombstones.add(line)
            self._tombstone(line)
            self.deleted.append(line)


def disk():
    import simpos_fs as FS
    return FS.DISK


def edited(spath, held_version=1):
    """(version, codes) of the newest version of SPATH on the attached
    disk above HELD_VERSION (a user's edit), or None: none attached, none
    edited, or $SIMPOS_HELD set (boot ignores the edits)"""
    d = disk()
    if d is None or os.environ.get('SIMPOS_HELD'):
        return None
    return d.newest(spath, held_version)


def edited_member_text(app, member):
    """the text of APP's MEMBER as the user last saved it on the disk, or
    None (boot then uses the held one).  OURS."""
    p, v = member_place(app, member)
    got = edited(p, v)
    if got is None:
        return None
    disk().notices.append('boot: %s.%d (edited) in place of the held %s' % (p, got[0], member))
    return text_from_codes(got[1])


def edited_standin(fname):
    """(SIMPOS name, text) of the stand-in FNAME as the user last saved it,
    or None"""
    p = STANDIN_SRC + '>' + fname
    got = edited(p, 1)
    if got is None:
        return None
    return '%s.%d' % (p, got[0]), text_from_codes(got[1])


def edits_key(app):
    """what boot would take from the disk for APP (a cache key)"""
    d = disk()
    if d is None or os.environ.get('SIMPOS_HELD'):
        return None
    pre = SRC + '>' + app + '>'
    return tuple(sorted((p, max(vs)) for p, vs in d.files.items() if p.startswith(pre)))


def mount(m, directory, sources, dsk):
    """psi/simpos_fs.py mount's last step: the sources (SOURCES), then the
    disk DSK, into M's tree"""
    if sources:
        place_sources(m, directory)
    if dsk is not None:
        dsk.mount(m, directory)


# -- the demonstration (screens for psi/readme/simpos_disk.md) ---------------

def demo(out, root=None):
    """CHAL's title changed in Pmacs, compiled by the Librarian, shown,
    and shown again in a second session; then the file manipulator
    stand-in the same way.  PNGs in OUT; ROOT the disk (a fresh temporary
    directory by default).  -> [png paths]"""
    import tempfile
    import simpos_fs as FS
    import simpos_tools as ST
    import test_simpos_disk as TD
    import tutorial
    root = root or tempfile.mkdtemp(prefix='simpos_disk_demo')
    os.makedirs(out, exist_ok=True)
    shots = []

    def run(plan, prepare, keep):
        old = FS.SOURCES, FS.DISK
        FS.SOURCES, FS.DISK = True, Disk(root)
        try:
            sess, stop, frames = ST.run(plan, prepare)
        finally:
            FS.SOURCES, FS.DISK = old
        for stage, name in keep:
            p = os.path.join(out, 'simpos_disk_%s.png' % name)
            tutorial.png(frames[stage], p)
            shots.append(p)
        return sess, stop
    run(TD.pmacs_open() + TD.edit_line('me:src>chal>control.esp', TD.CHAL_LINE, TD.CHAL_TITLE)
        + TD.librarian_execute(TD.CHAL_EXECUTE) + TD.chal_start(), TD.chal_menu,
        [('find', '1_source'), ('save', '2_saved'), ('execute', '3_compiled'), ('chal', '4_chal_edited')])
    run(TD.librarian_execute(TD.CHAL_EXECUTE) + TD.chal_start(), TD.chal_menu, [('chal', '5_next_session')])
    run(TD.pmacs_open() + TD.edit_line(TD.FM_PATH, TD.FM_LINE, TD.FM_NEW)
        + TD.librarian_execute(TD.FM_EXECUTE) + [('file', ST.menu('file'))], None,
        [('save', '6_standin_saved'), ('file', '7_standin_edited')])
    run([('file', ST.menu('file'))], None, [('file', '8_standin_next_session')])
    return shots


USAGE = """    python3 -I psi/simpos_disk.py ls [DISK]          every file on the disk, its versions
    python3 -I psi/simpos_disk.py cat FILE           a disk file (a.esp.3) as UTF-8 text
    python3 -I psi/simpos_disk.py put TEXT FILE.N    a UTF-8 text as a disk file (a.esp.4)
    python3 -I psi/simpos_disk.py demo --png DIR [--disk DIR]   the loop's screens
DISK defaults to ~/simpos-disk."""


def main(argv):
    if argv[:1] == ['demo'] and '--png' in argv:
        root = argv[argv.index('--disk') + 1] if '--disk' in argv else None
        for p in demo(argv[argv.index('--png') + 1], root):
            print(p)
        return 0
    if argv[:1] == ['cat'] and len(argv) == 2:
        with open(argv[1], 'rb') as f:
            sys.stdout.write(text_from_codes(from_words(f.read())))
        return 0
    if argv[:1] == ['put'] and len(argv) == 3:
        if split_version(os.path.basename(argv[2]))[1] is None:
            raise SystemExit('simpos_disk put: %s has no version (name.ext.N)' % argv[2])
        with open(argv[1], encoding='utf-8') as f:
            data = words(codes_from_text(f.read()))
        os.makedirs(os.path.dirname(os.path.abspath(argv[2])), exist_ok=True)
        with open(argv[2], 'wb') as f:
            f.write(data)
        return 0
    if argv[:1] == ['ls'] and len(argv) <= 2:
        d = Disk.__new__(Disk)
        d.root = os.path.abspath(os.path.expanduser(argv[1] if len(argv) == 2 else DEFAULT_DISK))
        d.files, d.dirs, d.dropins = {}, set(), []
        d._scan()
        for p in sorted(d.files):
            print('%s  versions %s' % (p, ' '.join(map(str, sorted(d.files[p])))))
        for p, _full in d.dropins:
            print('%s  (no version: adopted at the next start)' % p)
        return 0
    print(USAGE)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
