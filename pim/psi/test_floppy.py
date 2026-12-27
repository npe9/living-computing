#!/usr/bin/env python3
"""SIMPOS's floppy files (psi/floppy.py), driven by the held programs' own
code.

    python3 -I psi/test_floppy.py      (about 15 s)

- Printed: TM-388 PDF p21 Fig. 1-7, the ESP Guide's floppy example.
- Cil: the clauses of cil's installer (HELD-SOURCE, src/ms_ist.esp:
  initialize_fdd to size_to_sector, room_in_fdd, read_information's first)
  taken from the archive and compiled unchanged: a floppy initialised,
  mounted, `INFO` written with a term and read back from another mount.
- Kappa: the classes kappaBCK_as_fd_file_interface and
  kappaBCK_with_string_buffer (HELD-SOURCE, utility/bck/BCKFIF.ESP),
  compiled unchanged: a save of 1,000 pages of 4,096 bytes over five
  floppies (240 pages and a half fit on one), the next put in when the
  program asks, and the restore from them; a floppy out of order is asked
  for again.  OURS: the object around them (DRIVE), the user's answers, and
  the user's hand on the drive.
- Image: the labels and data found by offsets, without floppy.py's reader.
- Rules: 71 files, 17 characters, a sized file's end, replace, delete,
  dismount, reading at the end, a floppy not formatted or in use.

- Booted: SIMPOS started with a floppy in drive 0 (simpos_fs.FLOPPIES,
  tools/simpos_live.py --floppy), twice in one process.

Injections, OBSERVED (2026-12-27, each planted in floppy.py in a private
copy; before the Booted test was added):
  eodlast      a label's end of data one sector short: test_71_files, info,
               by_offsets, five_floppies
  notrim       a file made without a size keeps the floppy: test_by_offsets
  slots        the labels one place on: test_by_offsets
  seventy      70 files: test_71_files
  name13       13 characters: test_five_floppies, names
  overrun      a write past the extent done: test_five_floppies, sized
  bigend       the low byte first: test_info, by_offsets, five_floppies,
               end_and_modes
  noend        a read at the end does not fail: test_five_floppies,
               end_and_modes
  stayslinked  the name stays after dismount: test_five_floppies, 71_files,
               replace_delete, volumes
  anymount     a drive mounted twice: test_volumes
  idpad        the volume id with its blanks: test_info, fig_1_7,
               replace_delete
  free         a file's unused sectors counted free: test_fig_1_7,
               replace_delete
  inputwrites  a file open for input written: test_end_and_modes
  nuls         a sector's zeros put in the buffer as text: test_info
  oldlabel     a deleted file's label left: test_replace_delete
"""
import os
import re
import shutil
import subprocess
import sys
import tarfile
import io
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

import floppy as F  # noqa: E402
import kl0 as K  # noqa: E402
import test_simpos_fs_classes as T  # noqa: E402

IFS = os.path.join(HERE, '..', 'docs', 'nonlocal', 'ifs')
TMP = None


def setUpModule():
    global TMP
    TMP = tempfile.mkdtemp(prefix='test_floppy')


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def member(archive, name):
    raw = subprocess.run(['gzip', '-dc', os.path.join(IFS, archive)], stdout=subprocess.PIPE, check=True).stdout
    t = tarfile.open(fileobj=io.BytesIO(raw))
    hit = [x for x in t.getmembers() if x.name.lstrip('./').endswith(name)]
    return t.extractfile(hit[0]).read().decode('iso-2022-jp', errors='replace')


class Machine:
    """a kl0 machine with the tree, the floppy classes and SRC"""

    def __init__(self, units, src=''):
        _K, self.m = T.machine()
        self.m.max_steps = 10 ** 9
        self.drives = F.install(self.m, units)
        if src:
            import espc
            ts, failed = espc.compile_text(src, 'simpos')
            assert not failed, failed
            for t in ts:
                self.m.lib.templates.pop(t.id, None)
                self.m.lib.add(t)

    def cls(self, name):
        return K.ClassRef('simpos##' + name)

    def send(self, recv, name, *args):
        if isinstance(recv, str):
            recv = self.cls(recv)
        return next(self.m.solve_send(recv, name, [K.Str(a) if isinstance(a, str) else a for a in args] + [recv]),
                    False) is True

    def got(self, recv, name, *args):
        """the send with a new variable first; its value"""
        v = K.Var()
        assert self.send(recv, name, v, *args), '%s fails' % name
        return K.deref(v)

    def volume(self, unit=0, path='>fd0'):
        v = self.got('fdd_volume', 'create')
        dev = self.got('directory', 'retrieve', '>device>fdd1')
        return (v if self.send(v, 'mount', dev, unit) and self.send(v, 'link', path) else None)

    def info(self, v):
        a = [K.deref(x) for x in self.got(v, 'get_sub_info').args]
        return a[1].text, a[2], a[3]


def image(name, ident='VOL'):
    p = os.path.join(TMP, name + '.img')
    if ident is None:
        with open(p, 'wb') as f:
            f.truncate(F.IMAGE)
    else:
        F.Floppy.initialize(p, ident).close()
    return p


class Printed(unittest.TestCase):
    def test_fig_1_7(self):
        M = Machine([image('fig')])
        v = M.volume(path='>FD1')
        self.assertEqual(M.info(v), ('VOL', 0, 3848))
        f = M.got('fdd_binary_file', 'make', 'FD1>MYFILE', 20)
        self.assertTrue(M.send(f, 'close'))
        self.assertEqual(M.info(v), ('VOL', 1, 3828))
        self.assertTrue(M.send(v, 'dismount'))
        self.assertFalse(M.send('fdd_binary_file', 'open', K.Var(), 'FD1>MYFILE'))


CIL = """class message_manager has
:messenger(_, _, _);
end.
class confirm_manager has
:yes(_, _, _);
end.
class cil_floppy has
:create(Class, F) :- :new(Class, F);
instance
attribute fdd_volume := 0, standard_io_buffer := 0;
:start(F) :- initialize_fdd, mount(F);
:mount_only(F) :- mount(F);
:finish(F) :- dismount(F);
:put(F, Term) :- write_information(F, Term);
:take(F, Term) :- read_information(F, Term);
:room(F, File) :- room_in_fdd(F, File);
local
%s
end.
"""


class Cil(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = member('natural-lang/simpos/cil.tar.gz', 'src/ms_ist.esp').replace('\r', '')

        def clauses(first, last):
            i = src.index('\n' + first)
            return src[i:src.index('\n' + last, i)]
        cls.src = CIL % '\n'.join([
            clauses('initialize_fdd:-', 'make_information('), clauses('write_information(', 'move_to_fdd_files('),
            clauses('room_in_fdd(', 'make_fdd_pathname('), clauses('read_information(', 'read_information(File_io, Infoes):-\n    dismount'),
        ])

    def test_info(self):
        p = image('cil', None)
        M = Machine([p], self.src)
        self.assertIsNone(M.volume())           # not formatted
        cil = M.got('cil_floppy', 'create')
        self.assertTrue(M.send(cil, 'start'))
        term = K.Cons(K.Vec([1, K.Str('>sys>spec>manual.inf'), K.Vec([K.Atom('date'), 33000, 7]), 5120]), K.NIL)
        self.assertTrue(M.send(cil, 'put', term))
        self.assertTrue(M.send(cil, 'finish'))
        with open(p, 'rb') as f:
            self.assertEqual(f.read()[6 * 128 + 4:][:6], b'spec  ')
        # another session reads it
        M = Machine([p], self.src)
        cil = M.got('cil_floppy', 'create')
        self.assertTrue(M.send(cil, 'mount_only'))
        got = M.got(cil, 'take')
        self.assertEqual(repr(got), repr(term))
        self.assertEqual(M.info(K.deref(M.m.get_slot(cil, 'fdd_volume')))[:2], ('spec', 1))

    def test_room(self):
        # room_in_fdd: a file of 3,848 sectors less one byte has room on an
        # empty floppy, one of all their bytes has not (HELD, `<')
        M = Machine([image('room')], self.src)
        cil = M.got('cil_floppy', 'create')
        self.assertTrue(M.send(cil, 'mount_only'))
        f = M.got('directory', 'retrieve', '>sys>user>pmpsi>login.com')
        for size, room in ((3848 * 256 - 1, True), (3848 * 256, False)):
            M.m.set_slot(f, 'size', size)
            self.assertEqual(M.send(cil, 'room', f), room)


DRIVE = """class bck_window has
:create(Class, W) :- :new(Class, W);
instance
attribute asked := 0;
:putl(W, S);
:flash(W);
end.
class bck_user has
:create(Class, U) :- :new(Class, U), :create(#bck_window, W), U!main_window := W;
instance
attribute main_window := 0;
:message(U, S);
end.
class access_status has
:create(Class, S) :- :new(Class, S);
end.
class bck_drive has
:create(Class, F, Mode) :- :new(Class, F), F!exec_mode := Mode;
nature kappaBCK_as_fd_file_interface, kappaBCK_with_string_buffer;
instance
attribute exec_mode := 0, unit := zero, link := "fd0", initialize := do_it, open_mode := nil,
    request_mode := immediate, status_object := nil, file_name := nil, file_object := nil,
    file_size := 0, tap := nil, current_page := 0, multi_flag := off;
:close_file(F) :- :close_file(F, 'FD_file');
:open_file(F) :- :open_file(F, 'FD_file');
:save(F, U, Name, N) :- :get_device(F, 'FD_file', append), :create_file(F, 'FD_file', Name, N),
        :open_file(F, 'FD_file'), save(0, N, F, U), :close_file(F, 'FD_file'), :release_device(F, 'FD_file');
:restore(F, U, Name, N) :- F!initialize := nil, :get_device(F, 'FD_file', read), F!file_name := Name,
        :open_file(F, 'FD_file'), new_string(S, 2048, 16), restore(0, N, F, U, S),
        :check_eof(F, 'FD_file'), :close_file(F, 'FD_file'), :release_device(F, 'FD_file');
local
save(N, N, _, _) :- !;
save(I, N, F, U) :- new_string(S, 2048, 16), set_string_element(S, 0, I), set_string_element(S, 2047, I + 1),
        :write_file(F, 'FD_file', S, U), I1 = I + 1, save(I1, N, F, U);
restore(N, N, _, _, _) :- !;
restore(I, N, F, U, S) :- :read_file(F, 'FD_file', S, U), string_element(S, 0, I),
        I1 = I + 1, string_element(S, 2047, I1), restore(I1, N, F, U, S);
end.
"""


class Kappa(unittest.TestCase):
    PAGES = 1000

    @classmethod
    def setUpClass(cls):
        text = member('kbms-clp/simpos/kappa2.tar.Z', 'utility/bck/BCKFIF.ESP').replace('\r', '')
        cls.src = '\n'.join(re.search(r'^class %s has.*?^end\.' % c, text, re.S | re.M).group(0)
                            for c in ('kappaBCK_as_fd_file_interface', 'kappaBCK_with_string_buffer')) + '\n' + DRIVE

    def drive(self, images, mode):
        """a machine whose user puts the next of IMAGES in unit 0 when asked
        to (getl after "Please change fdd"), and answers `yes' to "FD
        initialize?" """
        M = Machine([images[0], None], self.src)
        M.asked = []
        rest = list(images[1:])

        def putl(m):
            M.asked.append(K.deref(m.x[0]).text)
            return m.proceed()

        def getl(m):
            if 'return' in M.asked[-1]:
                M.drives.insert(0, rest.pop(0))
                ans = ''
            else:
                ans = 'yes'
            return m.proceed() if m.unify(m.x[0], K.Str(ans)) else m.fail()
        M.m.models[('simpos##bck_window', 'instance', 'putl', 2)] = putl
        M.m.models[('simpos##bck_window', 'instance', 'getl', 2)] = getl
        M.drive, M.user = M.got('bck_drive', 'create', K.Atom(mode)), M.got('bck_user', 'create')
        return M

    def test_five_floppies(self):
        images = [image('bck%d' % k, None) for k in range(5)]
        M = self.drive(images, 'save_db')
        self.assertTrue(M.send(M.drive, 'save', M.user, 'a_long_database_name.bck', self.PAGES))
        self.assertEqual(len([a for a in M.asked if 'return' in a]), 4)
        for k, p in enumerate(images):
            flop = F.Floppy(p)
            self.assertEqual((flop.id, [(x.name, x.size()) for x in flop.files.values()]),
                             ('BCK%03d' % (k + 1), [('a_long_databa.bck', 3840 if k < 4 else 16 * 40)]))
            flop.close()
        # floppy 3 is put in where 2 is asked for: asked again
        order = [images[0], images[2], images[1]] + images[2:]
        M = self.drive(order, 'restore_db')
        self.assertTrue(M.send(M.drive, 'restore', M.user, 'a_long_databa.bck', self.PAGES))
        self.assertEqual(len([a for a in M.asked if 'return' in a]), 5)


class Image(unittest.TestCase):
    def test_by_offsets(self):
        p = image('raw', 'ID1234')
        M = Machine([p])
        v = M.volume()
        for name, chars in (('one.txt', 'a' * 129), ('two.txt', 'b')):
            f = M.got('fdd_binary_file', 'make', '>fd0>' + name)
            self.assertTrue(M.send(f, 'write_data', chars))
            self.assertTrue(M.send(f, 'close'))
        self.assertTrue(M.send(v, 'dismount'))
        with open(p, 'rb') as f:
            raw = f.read()
        self.assertEqual(len(raw), 3328 + 153 * 26 * 256)
        self.assertEqual((raw[512:517], raw[768:778], raw[768 + 71:768 + 72]), (b'ERMAP', b'VOL1ID1234', b'M'))
        one, two = raw[7 * 128:8 * 128], raw[8 * 128:9 * 128]
        self.assertEqual((one[:22], one[28:33], one[34:39], one[74:79]),
                         (b'HDR1 one.txt'.ljust(22), b'01001', b'01002', b'01003'))
        self.assertEqual((two[:22], two[28:33], two[34:39], two[74:79]),
                         (b'HDR1 two.txt'.ljust(22), b'01003', b'01003', b'01004'))
        data = raw[3328 + 26 * 256:]
        self.assertEqual(data[:512], b'\x23\x61' * 129 + bytes(254))
        self.assertEqual(data[512:768], b'\x23\x62' + bytes(254))
        self.assertEqual(F.address(3847), '74126')


class Rules(unittest.TestCase):
    def setUp(self):
        self.path = image('rules')
        self.M = Machine([self.path, None])
        self.v = self.M.volume()

    def make(self, name, *size):
        f = K.Var()
        return K.deref(f) if self.M.send('fdd_binary_file', 'make', f, '>fd0>' + name, *size) else None

    def names(self):
        out, t = [], self.M.got(self.v, 'file_names')
        while isinstance(t, K.Cons):
            out.append(K.deref(t.args[0]).text)
            t = K.deref(t.args[1])
        return out

    def test_71_files(self):
        for k in range(71):
            self.assertIsNotNone(self.make('f%d' % k, 1), k)
        self.assertIsNone(self.make('one_more', 1))
        self.assertTrue(self.M.send(self.v, 'dismount'))
        self.v = self.M.volume()
        self.assertEqual(self.names(), ['f%d' % k for k in range(71)])

    def test_names(self):
        self.assertIsNotNone(self.make('n' * 17, 1))
        self.assertIsNone(self.make('n' * 18, 1))

    def test_sized(self):
        f = self.make('s', 2)
        self.assertTrue(self.M.send(f, 'write_data', 'x' * 256))
        self.assertFalse(self.M.send(f, 'write_data', 'x'))
        self.assertEqual(self.M.got(f, 'size'), 2)

    def test_replace_delete(self):
        self.make('a', 5)
        self.make('b', 5)
        self.make('a', 7)
        self.assertEqual(self.names(), ['a', 'b'])
        self.assertEqual(self.M.info(self.v), ('VOL', 2, 3848 - 12))
        self.assertTrue(self.M.send('file_utility', 'delete', K.Cons(K.Str('>fd0>a'), K.NIL), K.Var()))
        self.assertEqual((self.names(), self.M.info(self.v)), (['b'], ('VOL', 1, 3843)))
        self.assertFalse(self.M.send('fdd_binary_file', 'open', K.Var(), '>fd0>a'))
        self.M.send(self.v, 'dismount')
        self.v = self.M.volume()
        self.assertEqual(self.names(), ['b'])

    def test_end_and_modes(self):
        f = self.make('e')
        self.M.send(f, 'write_data', 'x' * 128)
        self.M.send(f, 'close')
        f = self.M.got('fdd_binary_file', 'open', '>fd0>e', K.Atom('input'), K.Atom('immediate'))
        self.assertTrue(self.M.send(f, 'new_buffer', 128, 16))
        self.assertTrue(self.M.send(f, 'read'))
        self.assertFalse(self.M.send(f, 'read'))
        self.assertEqual(self.M.got(f, 'get_data').text, 'x' * 128)
        with self.assertRaises(K.Refusal):
            self.M.send(f, 'write_data', 'y')

    def test_volumes(self):
        M = self.M
        self.assertEqual(M.got('fdd_volume', 'get_physical_units'), 2)
        self.assertIsNone(M.volume(unit=0, path='>fd9'))        # in use
        self.assertIsNone(M.volume(unit=1, path='>fd9'))        # no floppy in it
        self.assertFalse(M.send('fdd_volume_utility', 'initialize', 0, 'X'))
        with self.assertRaises(F.FloppyError):
            M.drives.insert(0, None)
        d = M.got('directory', 'retrieve', '>fd0')
        self.assertTrue(M.send(d, 'is_fdd'))
        self.assertFalse(M.send(M.got('directory', 'retrieve', '>sys'), 'is_fdd'))
        f = self.make('f', 1)
        self.assertTrue(M.send(f, 'is_fdd'))
        M.send(self.v, 'dismount')
        with self.assertRaises(K.Refusal):
            M.send(f, 'size', K.Var())
        self.assertFalse(M.send('directory', 'retrieve', K.Var(), '>fd0'))


class Booted(unittest.TestCase):
    def test_boot(self):
        import fep_bridge as FB
        import simpos_fs as FS
        FS.FLOPPIES = [image('boot', 'BOOT'), None]
        self.addCleanup(setattr, FS, 'FLOPPIES', None)
        for _ in range(2):
            M = Machine.__new__(Machine)
            M.m = FB.PsiSide(max_steps=10 ** 9).m
            v = M.volume()
            self.assertEqual(M.info(v)[0], 'BOOT')
            f = M.got('fdd_binary_file', 'make', '>fd0>a')
            self.assertTrue(M.send(f, 'write_data', 'kept'))
            self.assertTrue(M.send(f, 'close') and M.send(v, 'dismount'))
        self.assertEqual(len(F.Floppy(FS.FLOPPIES[0]).files), 1)


if __name__ == '__main__':
    unittest.main(warnings='ignore')
