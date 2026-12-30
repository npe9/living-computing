#!/usr/bin/env python3
"""The user's files and directories, for the FEP stand-in (fep.py): OURS.

PIMOS asks its FEP for files and directories with the requests of
docs/fep_services.md 2.2 and 2.3 (bios/fep_module/file_dvc.kl1,
dir_dvc.kl1; server/fep/file/file_dvcb.kl1, dir_dvc.kl1).  The real FEP
was a PSI running SIMPOS, whose file system is not held.  This module
answers those requests from a directory on the host, so that a user at
`Shell>>` can write a file, make a directory, change to it, list it with
a wildcard and delete, undelete, purge and expunge, as the manual says
(Eman/e-ioctrl.tex 768-842, e-shutil.tex, e-listener.tex 3200-3290).

    fs = FepFs(root, home, base_file, base_names)
    fep.Fep(open_file, ..., fs=fs)

Every choice below is OURS unless it cites PIMOS (HELD) or the manual.

The tree.  A SIMPOS path `>a>b>c` is the host path ROOT/a/b/c.  The
directories on the way to the user's home (`>`, `>sys`, `>sys>user`,
`>sys>user>pmpsi`) always exist; they are made on the host only when
something is written under them.  The home also holds the files the
caller serves (base_file / base_names: longrun_ipl's HOME_FILES, the
klicshim, the ports, `--file`), read-only, each version 1, as before.
Nothing is written to the host until PIMOS writes, so a session that
writes nothing lists the home exactly as the stand-in without this
module did.

Versions.  SIMPOS names a file `name.type.version`
(shell/utils/pathname.kl1 is_directory_or_file/4 counts two periods for
a file; the compiler prints `...sample1.kl1.1`).  A file is kept on the
host as `name.type.N`; a host file whose name does not end in `.N` is
taken as version 1 (so a file copied into ROOT/sys/user/pmpsi by hand is
served).  write_open makes the next version (one more than any version
held, deleted ones included); read_open of `name.type` gives the newest,
of `name.type.N` that version.  append_open appends to the newest (or
makes version 1).  PRINTED for PIMOS-1 (2026-12-30): TM-503 (1988) PDF
p.65 (folio 64) Table 6.1, #pimos_binary_file's write / append open, read
on the page image: with no version given, write makes version + 1 (also
when the newest is deleted), append opens the newest non-deleted version
at its end, and a name not held gets version 1 either way.  The table's
explicit-version rows (write: make that version, emptied; append: open it
at its end if held, else make it) are NOT followed here: an explicit
version on write_open / append_open is dropped and the rules above apply
(OURS).  The held 3.x handler (docs/fep_services.md 202 write_open,
make_only/3) is the oracle for this machine, and no held caller is known
to give a version; listed in docs/deep_sweep_phase2_followup_2026-12-30.md.  A directory is listed by its name alone (no period,
or one), which pathname.kl1 reads as a directory.

The contents.  PIMOS sends 16-bit JIS bytes (file_dvcb.kl1 259-262,
change_element_size(Str, 8, ..)).  A file is kept on the host as text:
the letters, digits and punctuation of fep.py's table as ASCII, a
control character (element 0..31) as itself, any other JIS character
as EUC-JP, the inverse of longrun_ipl.home_bytes.  If that would not
give the same bytes back, the file is kept as the raw JIS bytes behind
an `ESC $ B` (the ISO-2022 designation of JIS X 0208), and read back so.

Dates.  A written file's modification time on the host is set to the
FEP's clock (fep_time: the date and time of day 304 answers, fep.py's
DATE, 20-May-1993, plus the days in the machine's clock; today under
demo.py --shell's wall clock, src/clock.rs), so attributes (222) agree
with PIMOS's own clock.  A file put on the host by hand keeps its
own date.

Wildcards (the manual names them, e-ioctrl.tex 788-842, and gives no
syntax; the PSI's directory class is not held).  `*` stands for any run
of characters, periods included; anything else stands for itself, case
counted.  A pattern is matched against a file's `name.type`: if it
matches, the newest version is selected; if not, each version whose
`name.type.N` matches is (so `x.kl1.*` names every version).  A
directory matches when its name, or its name followed by a period (an
empty type), does: `*.*` lists the directories too, as ls's default
pattern needs (shell/utils/ls.kl1 31, 40).  `..` in a path is the
parent (pathname.kl1 is_directory_or_file/4's comment).

Deleting.  delete moves what the pattern selects (files only) to the
directory's `.deleted` on the host, abnormal if nothing is selected
(e-ioctrl.tex 804); undelete moves back what matches among the deleted,
normal even if nothing does (812); deleted lists the deleted that
match, abnormal if none (822); purge removes every version but the
newest of each file that matches, and the deleted files that match
(829); expunge removes every deleted file of the directory (842); kill
(sent by rmdir, shell/utils/rmdir.kl1 rmdir1/3) removes what the
pattern selects for good, a directory only when it is empty, abnormal
when nothing is selected or a directory is not empty.  A served
(read-only) home file is copied to the host before it is changed, and
its name is noted in the home's `.fepfs-gone` so the served copy is
not shown again.

PIMOS's login files (2026-12-27, native_full_support row 50).
change_password writes the whole user table to `pimos:pimos.logins`
(HELD: server/login/login/login_sv2.kl1 change_password/6,
wait_change_user_info, sync_user_file, open(Name, write(Res))), and
add_user / add_group write `pimos:pimos.groups` the same way.  The real
FEP held both as files.  Here (OURS) the write goes to a copy under
ROOT/.pimos (LOGIN_FILES, host names `pimos.logins.N`), never to the held
object file: the held one is version 1, a write makes version 2 and so
on, and a read_open gives the newest, so the next login on the same ROOT
(demo.py --home DIR) checks the new password.  Any other pimos: name is
passed on, as before.
"""
import os
import re
import shutil
import time

import fep as fepm

PASS = object()     # fs.request's answer for a request that is not the file system's

WRITE_OPEN, MAKE_DIRECTORY = 202, 205       # pimos.vmac fep#write_open; dir_dvc.kl1:30-36 (205)
DELETE, UNDELETE, PURGE, EXPUNGE = 231, 232, 233, 235
DELETED_ALL, KILL = 238, 239                # dir_dvc.kl1 271-286; 239 at 266 (as the number)
JIS_MARK = b'\x1b$B'
DELETED, GONE = '.deleted', '.fepfs-gone'
PIMOS_DIR = '.pimos'                        # ROOT/.pimos: the copies of LOGIN_FILES
LOGIN_FILES = ('pimos.logins', 'pimos.groups')
_MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def text_to_jis(raw):
    """Host text as 16-bit JIS (longrun_ipl.home_bytes' rule)."""
    if raw.startswith(JIS_MARK):
        return bytes(raw[len(JIS_MARK):])
    out, i = [], 0
    while i < len(raw):
        c = raw[i]
        if c < 32:
            out.append(bytes([0, c]))
        elif c >= 0x80:
            out.append(bytes([c & 0x7f, raw[i + 1] & 0x7f]) if i + 1 < len(raw) else bytes([0, c]))
            i += 1
        else:
            out.append(fepm.jis(chr(c)))
        i += 1
    return b''.join(out)


_BACK = {v: k for k, v in fepm._PUNCT.items()}


def jis_to_text(data):
    """16-bit JIS as host text; the raw bytes behind JIS_MARK when the
    text would not give them back."""
    out = bytearray()
    ok = len(data) % 2 == 0
    for i in range(0, len(data) - 1, 2):
        hi, lo = data[i], data[i + 1]
        if hi == 0 and lo < 32:
            out.append(lo)
        elif hi == 0x23 and chr(lo).isalnum():
            out.append(lo)
        elif hi == 0x21 and lo in _BACK:
            out += _BACK[lo].encode('ascii')
        elif 0x21 <= hi <= 0x7e and 0x21 <= lo <= 0x7e:
            out += bytes([hi | 0x80, lo | 0x80])
        else:
            ok = False
            break
    if ok and text_to_jis(bytes(out)) == bytes(data):
        return bytes(out)
    return JIS_MARK + bytes(data)


def name_jis(text):
    """A name (unjis's text, `<hhhh>` for a character outside the table)
    as 16-bit JIS."""
    out, i = b'', 0
    while i < len(text):
        m = re.match(r'<([0-9a-f]{4})>', text[i:])
        if m:
            out += bytes.fromhex(m.group(1))
            i += 6
            continue
        ch = text[i]
        if ch in fepm._PUNCT or ch.isascii() and ch.isalnum() or ch == '\n':
            out += fepm.jis(ch)
        else:
            try:
                e = ch.encode('euc-jp')
            except UnicodeEncodeError:
                e = b''
            if len(e) != 2:
                raise ValueError('no JIS for %r' % ch)
            out += bytes([e[0] & 0x7f, e[1] & 0x7f])
        i += 1
    return out


def split_version(name):
    """'a.kl1.3' -> ('a.kl1', 3); a name with no numeric last part ->
    (name, None)."""
    if '.' in name:
        stem, v = name.rsplit('.', 1)
        if v.isdigit() and stem:
            return stem, int(v)
    return name, None


def pattern(text):
    return re.compile(''.join('.*' if c == '*' else re.escape(c) for c in text) + r'\Z', re.S)


def fep_time(ticks):
    """The FEP's clock (fep.py DATE, 20-May-1993, plus the days and the
    time of day in the machine's clock, Fep.ticks in 1/16 msec, as 304
    answers; local time, as the wall clock's base is) as
    a host time, for a written file's modification time: so attributes
    (222) give the date PIMOS's own clock has, and a source written now
    is not older than the modules compiled before it."""
    ms = ticks // 16
    return time.mktime((1993, 5, 20 + ms // 86400000, 0, 0, 0, 0, 0, -1)) + (ms % 86400000) / 1000.0


def stamp(t):
    lt = time.localtime(t)
    return ('%02d-%s-%02d' % (lt.tm_mday, _MONTHS[lt.tm_mon - 1], lt.tm_year % 100),
            '%02d:%02d:%02d' % (lt.tm_hour, lt.tm_min, lt.tm_sec))


class FepFs:
    PASS = PASS

    def __init__(self, root, home, base_file=None, base_names=None, node='PSI'):
        """root: the host directory (made when first written); home: the
        user's home, '>sys>user>pmpsi'; base_file(name) -> fep.FileData
        or None, base_names() -> the names of the served home files."""
        self.root = os.path.abspath(root)
        self.node = node        # this FEP's node name, in front of the pathnames it gives
        self.home = self.comps(home)
        self.base_file = base_file or (lambda name: None)
        self.base_names = base_names or (lambda: [])
        self.dirs = {}          # device id -> the directory's components (204, 205)
        self.writing = {}       # device id -> [host path, SIMPOS pathname, bytes]
        self.written = []       # host paths written, in order
        self.ticks = 0          # the FEP's clock at the request (fep_time)

    # ---- paths ----------------------------------------------------------
    def comps(self, path):
        """'>a>b' -> ('a', 'b'); None for a path that is not absolute or
        leaves the tree."""
        if '::' in path:
            # a node name in front (`PSI::>a>b`, as 221 answers): this FEP's
            path = path.split('::', 1)[1]
        if not path.startswith('>'):
            return None
        out = []
        for c in path[1:].split('>'):
            if c in ('', '.'):
                continue
            if c == '..':
                if out:
                    out.pop()
                continue
            if '/' in c or '\x00' in c or c in (DELETED, GONE, PIMOS_DIR):
                return None
            out.append(c)
        return tuple(out)

    def host(self, comps, *more):
        return os.path.join(self.root, *comps, *more)

    def simpos(self, comps, name=None):
        p = '>' + '>'.join(comps)
        if name is not None:
            p = (p if comps else '') + '>' + name
        return p

    def owns(self, dev):
        return dev in self.dirs or dev in self.writing

    def is_base_dir(self, comps):
        return comps == self.home[:len(comps)]

    def is_dir(self, comps):
        return comps is not None and (self.is_base_dir(comps) or os.path.isdir(self.host(comps)))

    def gone(self, comps):
        try:
            with open(self.host(comps, GONE)) as f:
                return set(f.read().split('\n')) - {''}
        except OSError:
            return set()

    # ---- what a directory holds ----------------------------------------
    def entries(self, comps):
        """(files, dirs): files {stem: {version: host path or None (served)}},
        dirs {name}."""
        files, dirs = {}, set()
        if comps == self.home:
            g = self.gone(comps)
            for n in self.base_names():
                if n not in g:
                    files.setdefault(n, {})[1] = None
        elif self.is_base_dir(comps):
            dirs.add(self.home[len(comps)])
        d = self.host(comps)
        if os.path.isdir(d):
            for n in os.listdir(d):
                p = os.path.join(d, n)
                if n in (DELETED, GONE) or n.startswith('.'):
                    continue
                if os.path.isdir(p):
                    dirs.add(n)
                    continue
                stem, v = split_version(n)
                files.setdefault(stem, {})[v or 1] = p
        return files, dirs

    def deleted(self, comps):
        """{stem: {version: host path}} of the deleted files."""
        out = {}
        d = self.host(comps, DELETED)
        if os.path.isdir(d):
            for n in os.listdir(d):
                stem, v = split_version(n)
                out.setdefault(stem, {})[v or 1] = os.path.join(d, n)
        return out

    def select(self, files, pat, newest=True):
        """[(stem, version)] the pattern names (the module doc)."""
        rx, out = pattern(pat), []
        for stem in sorted(files):
            vs = sorted(files[stem])
            if rx.match(stem):
                out += [(stem, v) for v in (vs[-1:] if newest else vs)]
            else:
                out += [(stem, v) for v in vs if rx.match('%s.%d' % (stem, v))]
        return out

    def listing(self, comps, pat):
        files, dirs = self.entries(comps)
        rx = pattern(pat)
        names = ['%s.%d' % sv for sv in self.select(files, pat)]
        names += [d for d in dirs if rx.match(d) or rx.match(d + '.')]
        return sorted(names) or None

    # ---- files ------------------------------------------------------------
    def file_data(self, comps, stem, v, p):
        if p is None:
            return self.base_file(stem)
        with open(p, 'rb') as f:
            data = text_to_jis(f.read())
        d, t = stamp(os.path.getmtime(p))
        return fepm.FileData(data, '%s::%s.%d' % (self.node, self.simpos(comps, stem), v),
                             fepm.attribute_string('pmpsi', 'pmpsi', d, t, d, t, 1, len(data), 0))

    def find(self, path):
        """(dir comps, stem, version, host path or None) of the file a
        path names, or None."""
        c = self.comps(path)
        if not c or not self.is_dir(c[:-1]):
            return None
        files, _ = self.entries(c[:-1])
        stem, v = c[-1], None
        if stem not in files:
            stem, v = split_version(c[-1])
        vs = files.get(stem)
        if not vs or (v is not None and v not in vs):
            return None
        v = v if v is not None else max(vs)
        return c[:-1], stem, v, vs[v]

    def open_read(self, path):
        f = self.find(path)
        return self.file_data(*f) if f else None

    def materialize(self, comps, stem, v):
        """A served home file copied to the host (before it is changed)."""
        data = self.base_file(stem)
        os.makedirs(self.host(comps), exist_ok=True)
        p = self.host(comps, '%s.%d' % (stem, v))
        with open(p, 'wb') as f:
            f.write(jis_to_text(bytes(data)))
        t = fep_time(0)     # the served files' 20-May-93 00:00:00
        os.utime(p, (t, t))
        with open(self.host(comps, GONE), 'a') as f:
            f.write(stem + '\n')
        return p

    def open_write(self, path, append=False):
        c = self.comps(path)
        if not c or not self.is_dir(c[:-1]):
            return None
        d = c[:-1]
        stem, _v = split_version(c[-1])
        files, dirs = self.entries(d)
        if c[-1] in dirs:
            return None
        vs = files.get(stem, {})
        data = b''
        if append and vs:
            v = max(vs)
            p = vs[v] or self.materialize(d, stem, v)
            with open(p, 'rb') as f:
                data = text_to_jis(f.read())
        else:
            v = max(list(vs) + list(self.deleted(d).get(stem, {})) + [0]) + 1
            os.makedirs(self.host(d), exist_ok=True)
            p = self.host(d, '%s.%d' % (stem, v))
        w = [p, '%s::%s.%d' % (self.node, self.simpos(d, stem), v), bytearray(data)]
        self.save(w)
        self.written.append(p)
        return w

    # ---- PIMOS's login files (the module doc) ------------------------------
    def login_versions(self, name):
        """{version: host path} of the copies of a login file written."""
        out, d = {}, self.host((PIMOS_DIR,))
        if os.path.isdir(d):
            for n in os.listdir(d):
                stem, v = split_version(n)
                if stem == name and v is not None:
                    out[v] = os.path.join(d, n)
        return out

    def login_file(self, cmd, dev, fep, name):
        """The answer to a read_open or write_open of pimos:NAME, NAME in
        LOGIN_FILES; PASS for a read before any write (the held file)."""
        vs = self.login_versions(name)
        if cmd == fepm.READ_OPEN:
            if not vs:
                return PASS
            with open(vs[max(vs)], 'rb') as f:
                fep.files[dev] = [text_to_jis(f.read()), 0]
            return [fepm.NORMAL]
        v = max(list(vs) + [1]) + 1     # the held file is version 1
        os.makedirs(self.host((PIMOS_DIR,)), exist_ok=True)
        p = self.host((PIMOS_DIR,), '%s.%d' % (name, v))
        # not saved before the close: a session killed on the way leaves
        # the last whole table, not an empty one nobody can log in with
        self.writing[dev] = [p, 'PSI::>sys>csp>PIMOS.DIR>%s.%d' % (name, v), bytearray()]
        self.written.append(p)
        return [fepm.NORMAL]

    def save(self, w):
        with open(w[0], 'wb') as f:
            f.write(jis_to_text(bytes(w[2])))
        t = fep_time(self.ticks)
        os.utime(w[0], (t, t))

    # ---- directories ----------------------------------------------------
    def mkdir(self, path):
        c = self.comps(path)
        if not c or self.is_dir(c) or not self.is_dir(c[:-1]):
            return None
        files, _ = self.entries(c[:-1])
        if c[-1] in files:
            return None
        os.makedirs(self.host(c))
        self.written.append(self.host(c))
        return c

    def to_deleted(self, comps, stem, v, p):
        if p is None:
            p = self.materialize(comps, stem, v)
        os.makedirs(self.host(comps, DELETED), exist_ok=True)
        os.replace(p, self.host(comps, DELETED, '%s.%d' % (stem, v)))

    def remove(self, comps, stem, v, p):
        if p is None:
            p = self.materialize(comps, stem, v)
        os.unlink(p)

    def delete(self, comps, pat):
        files, _ = self.entries(comps)
        sel = self.select(files, pat)
        for stem, v in sel:
            self.to_deleted(comps, stem, v, files[stem][v])
        return bool(sel)

    def undelete(self, comps, pat):
        dl = self.deleted(comps)
        for stem, v in self.select(dl, pat, newest=False):
            os.replace(dl[stem][v], self.host(comps, '%s.%d' % (stem, v)))
        return True

    def deleted_names(self, comps, pat):
        return ['%s.%d' % sv for sv in self.select(self.deleted(comps), pat, newest=False)] or None

    def purge(self, comps, pat):
        files, _ = self.entries(comps)
        rx = pattern(pat)
        for stem, vs in files.items():
            if rx.match(stem):
                for v in sorted(vs)[:-1]:
                    self.remove(comps, stem, v, vs[v])
        dl = self.deleted(comps)
        for stem, v in self.select(dl, pat, newest=False):
            os.unlink(dl[stem][v])
        return True

    def expunge(self, comps):
        shutil.rmtree(self.host(comps, DELETED), ignore_errors=True)
        return True

    def kill(self, comps, pat):
        files, dirs = self.entries(comps)
        rx = pattern(pat)
        sel = self.select(files, pat)
        ds = [d for d in sorted(dirs) if rx.match(d) or rx.match(d + '.')]
        if not sel and not ds:
            return False
        for d in ds:
            sub = comps + (d,)
            f, s = self.entries(sub)
            if f or s or self.deleted(sub) or self.is_base_dir(sub):
                return False
        for stem, v in sel:
            self.remove(comps, stem, v, files[stem][v])
        for d in ds:
            shutil.rmtree(self.host(comps, d))
        return True

    # ---- the requests ---------------------------------------------------
    def request(self, fep, dev, msg):
        """The answer to one request (a reply list, or None for no reply),
        or PASS when it is not a file-system request (fep.py answers it
        as before)."""
        cmd, n = msg[0], len(msg)
        N, AB = fepm.NORMAL, fepm.ABNORMAL
        self.ticks = getattr(fep, 'ticks', 0)
        if cmd in (fepm.READ_OPEN, WRITE_OPEN, fepm.APPEND_OPEN, fepm.DIRECTORY, MAKE_DIRECTORY) \
                and n == 5 and not fep.known(dev) and isinstance(msg[4], bytes):
            # {Id, Code, Node, User, Password, Path} (file_dvc.kl1 23-39,
            # dir_dvc.kl1 20-36): {Id, 1} or {Id, 5}
            path = fepm.unjis(msg[4])
            if '::' in path and path.split('::', 1)[1].startswith('>'):
                path = path.split('::', 1)[1]
            if cmd in (fepm.READ_OPEN, WRITE_OPEN) and path.startswith('pimos:') \
                    and path[len('pimos:'):] in LOGIN_FILES:
                return self.login_file(cmd, dev, fep, path[len('pimos:'):])
            if not path.startswith('>'):
                if cmd in (fepm.DIRECTORY, MAKE_DIRECTORY):
                    return [AB]
                return PASS             # pimos:..., me:...: as before
            if cmd == fepm.READ_OPEN:
                data = self.open_read(path)
                if data is None:
                    return [AB]
                fep.files[dev] = [data, 0]
                return [N]
            if cmd in (WRITE_OPEN, fepm.APPEND_OPEN):
                w = self.open_write(path, cmd == fepm.APPEND_OPEN)
                if w is None:
                    return [AB]
                self.writing[dev] = w
                return [N]
            c = self.comps(path) if cmd == fepm.DIRECTORY else self.mkdir(path)
            if not self.is_dir(c):
                return [AB]
            self.dirs[dev] = c
            return [N]
        if dev in self.writing:
            w = self.writing[dev]
            if cmd == fepm.PUTB and n == 2:
                # {Id, 111, String} (file_dvc.kl1 309): {Id, 1}
                w[2] += msg[1]
                return [N]
            if cmd == fepm.FLUSH and n == 1:
                self.save(w)
                return [N]
            if cmd == fepm.PATHNAME and n == 1:
                return [N, name_jis(w[1])]
            if cmd == fepm.CLOSE and n == 1:
                self.save(w)
                del self.writing[dev]
                return [N]
            return PASS
        if dev in self.dirs:
            c = self.dirs[dev]
            if cmd == fepm.PATHNAME and n == 1:
                # {Id, 221}: {Id, 1, Pathname} (dir_dvc.kl1 249; the
                # server widens it, server/fep/file/dir_dvc.kl1
                # return_pathname/3), with this FEP's node name in front,
                # as a file's (INFERENCE).  PIMOS's code expects the node:
                # the shell's cd takes what follows `::`
                # (shell/main/utils.kl1 get_simpos_pathname/2), and the
                # compiler's !ls lists the files only when the answer
                # does not begin with `>` (library/utility/fileutil.kl1
                # ls_patterns/10: a `>` answer lists the directory
                # alone).  Against it, the manual's con/1 sample prints
                # `>sys>user>me>SAMPLE` (PRINTED, e-listener.tex), where
                # this gives `PSI::>sys>user>me>SAMPLE`: the code is
                # followed, and the sample read as written without the node
                return [N, name_jis(self.node + '::' + self.simpos(c))]
            if cmd == fepm.CLOSE and n == 1:
                del self.dirs[dev]
                return [N]
            if cmd == EXPUNGE and n == 1:
                return [N] if self.expunge(c) else [AB]
            if n != 2 or not isinstance(msg[1], bytes):
                return PASS
            pat = fepm.unjis(msg[1])
            if cmd == fepm.LISTING_ALL:
                # {Id, 237, Wildcard}: {Id, 1, File_names}, one string,
                # each name ended by an LF (fep.listing's form)
                names = self.listing(c, pat)
                return [N, name_jis(''.join(x + '\n' for x in names))] if names else [AB]
            if cmd == DELETED_ALL:
                names = self.deleted_names(c, pat)
                return [N, name_jis(''.join(x + '\n' for x in names))] if names else [AB]
            if cmd in (DELETE, UNDELETE, PURGE, KILL):
                ok = {DELETE: self.delete, UNDELETE: self.undelete, PURGE: self.purge,
                      KILL: self.kill}[cmd](c, pat)
                return [N] if ok else [AB]
            return PASS
        return PASS
