#!/usr/bin/env python3
"""The SIMPOS disk volume in an image file (psi/simpos_volume.py, OURS
layout on the reports' structure).

    python3 -I psi/test_disk_image.py      (about 50 s)

1. Structure: a new volume read here by offsets alone, with none of
   simpos_volume's reading code: the label, the file file describing
   itself, the two bit maps, the root; a file's bytes found from the root
   by directory record, file-file record and block numbers.
2. Files: contents of every size about the record's and map record's limits
   survive a remount; new contents, delete, undelete, expunge; a full
   volume refuses and loses nothing; 1,200 files (the file file grows past
   its record's 32 blocks); a random run against a dictionary.
   Volume.check() finds nothing wrong after each.
3. Session: psi/test_simpos_disk.py's own tests on an image instead of a
   host directory, unchanged (the directory is imported into an image when
   a session starts and written back when it ends): CHAL edited and
   recompiled over two sessions, a stand-in the same, purge over three.
   Its other two use what an image has not: drop-in host files, and host
   paths in Disk.written; `saved_once` is the second's check here.

4. RawUnits: Kappa-II's disk units (disk_unit, disk_io_request) on a raw
   image: two units' pages, their places in the file, and both units and
   the free map in a second session.

Injections, OBSERVED (2026-12-27, each planted in simpos_volume.py in a
private copy; the last two run with Session, the others with Structure
and Files):
  onemap      a map record does not name the next: test_sizes
  nofree      a file's old blocks stay in use: test_by_offsets, full,
              many, random, replace_delete_expunge, sizes
  nomaps      the free maps never written: test_by_offsets, full, random,
              replace_delete_expunge, sizes
  leak        a refused write keeps its blocks: test_full
  leakrec     a refused new file keeps its record: test_full
  ffgrow      the file file's own size not kept: test_by_offsets
  ffmap       its fixed map entered one record on: test_many
  latest      an entry found by name alone: test_random,
              replace_delete_expunge
  readdel     a deleted file still read: test_replace_delete_expunge
  remount     the file file taken for one block: test_full, many, random,
              replace_delete_expunge, sizes
  lowbyte     a bit set from the other end of its byte: all but
              test_refused's label check (every test of the two classes)
  notomb      a held file's removal not kept: test_purge
  nodelete    a deletion not kept: test_purge
In kappa2_simpos.py, with RawUnits (test_two_sessions fails for each):
  norestore   the units not made again; nostart, every unit at page 0;
  notable     the table never written
"""
import os
import random
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm', 'simpos_census'))

import kl0 as K  # noqa: E402
import simpos_disk as D  # noqa: E402
import simpos_fs as FS  # noqa: E402
import simpos_volume as V  # noqa: E402
import test_simpos_disk as TD  # noqa: E402

TMP = None


def setUpModule():
    global TMP
    TD.setUpModule()
    TMP = TD.TMP


def tearDownModule():
    TD.tearDownModule()


def new(mb=1):
    return V.Volume.create(os.path.join(tempfile.mkdtemp(dir=TMP), 'v.img'), mb, 'TEST')


def again(v):
    v.close()
    return V.Volume(v.path)


def pattern(n, k=0):
    return bytes((i * 7 + i // 251 + k) & 255 for i in range(n))


class Structure(unittest.TestCase):
    def test_by_offsets(self):
        v = new()
        v.write('>sys>a.txt', 3, pattern(5000))
        v.close()
        with open(v.path, 'rb') as f:
            raw = f.read()

        def word(at):
            return struct.unpack('>I', raw[at:at + 4])[0]
        self.assertEqual(raw[:4096], bytes(4096))
        self.assertEqual((raw[4096:4112], raw[4112:4128]), (b'SIMPOS OURS 1\0\0\0', b'TEST'.ljust(16, b'\0')))
        self.assertEqual([word(4128 + 4 * k) for k in range(5)], [1024, 4, 244, 256, 2])
        self.assertEqual(len(raw), 244 * 4096)

        def record(n):
            # 16 records a block; the file file's blocks from record 0
            at = word(2 * 4096 + 128 + 4 * (n // 16)) * 4096 + 256 * (n % 16)
            return word(at), word(at + 4), [word(at + 128 + 4 * k) for k in range(32)]
        # record 0 is the file file, whose block is the one it is in
        self.assertEqual((record(0)[0], record(0)[2][0]), (3, 2))
        self.assertEqual([record(k)[0] for k in range(4)], [3, 3, 3, 2])
        self.assertEqual([record(k)[1] for k in range(4)], [8192, 31, 31, 128])

        def entry(rec):
            at = record(rec)[2][0] * 4096
            n = word(at + 12)
            return word(at), word(at + 4), word(at + 8), raw[at + 16:at + 16 + 2 * n]
        sys_rec, flags, version, name = entry(3)
        self.assertEqual((flags, version, name), (3, 0, bytes.fromhex('237323792373')))      # sys
        rec, flags, version, name = entry(sys_rec)
        self.assertEqual((flags, version, name[:4]), (1, 3, bytes.fromhex('23612125')))      # a.
        kind, size, nums = record(rec)
        self.assertEqual((kind, size, len([x for x in nums if x])), (1, 5000, 2))
        self.assertEqual((raw[nums[0] * 4096:][:4096] + raw[nums[1] * 4096:][:4096])[:5000], pattern(5000))
        used = {k for k in range(244) if raw[record(1)[2][0] * 4096 + k // 8] >> k % 8 & 1}
        self.assertEqual(used, {0, 1, 2, 3, 4, record(0)[2][1], record(3)[2][0], record(sys_rec)[2][0], nums[0], nums[1]})


class Files(unittest.TestCase):
    def ok(self, v):
        self.assertEqual(v.check(), [])

    def test_sizes(self):
        v = new(4)
        sizes = [0, 1, 4096, 4097, 32 * 4096, 32 * 4096 + 1, 94 * 4096, 94 * 4096 + 1]
        for n in sizes:
            v.write('>d>f%d.x' % n, 1, pattern(n, n))
        self.ok(v)
        v = again(v)
        for n in sizes:
            self.assertEqual(v.read('>d>f%d.x' % n, 1), pattern(n, n), n)
        self.assertEqual(v.data(v.directory('>d'))[12:16], bytes([0, 0, 0, 4]))
        self.ok(v)

    def test_replace_delete_expunge(self):
        v = new()
        v.directory('>d', make=True)
        v.write('>d>keep.x', 1, b'keep')
        free = v.block_map.used(), v.record_map.used()
        v.write('>d>f.x', 1, pattern(200000))
        v.write('>d>f.x', 1, b'short')
        v.write('>d>f.x', 2, b'second')
        self.ok(v)
        self.assertTrue(v.delete('>d>f.x', 1))
        self.assertFalse(v.delete('>d>f.x', 1))
        self.assertEqual((v.read('>d>f.x', 1), v.read('>d>f.x', 2)), (None, b'second'))
        v = again(v)
        self.assertTrue(v.undelete('>d>f.x', 1))
        self.assertEqual(v.read('>d>f.x', 1), b'short')
        v.delete('>d>f.x', 1)
        v.delete('>d>f.x', 2)
        self.ok(v)
        self.assertEqual(v.expunge(), 2)
        self.assertEqual((v.block_map.used(), v.record_map.used()), free)
        self.assertEqual(v.read('>d>keep.x', 1), b'keep')
        self.ok(again(v))

    def test_full(self):
        v = new()
        v.write('>f.x', 1, b'first')
        used = v.block_map.used(), v.record_map.used()
        for name, version in (('>g.x', 1), ('>f.x', 1)):
            with self.assertRaises(V.VolumeError):
                v.write(name, version, pattern(2000000))
            self.assertEqual((v.block_map.used(), v.record_map.used()), used)
        v = again(v)
        self.assertEqual((v.read('>f.x', 1), v.read('>g.x', 1)), (b'first', None))
        self.ok(v)

    def test_many(self):
        v = new(10)
        # in directories of 100, as a directory is written whole each time
        for k in range(1200):
            v.write('>d%d>f%d.x' % (k // 100, k), 1, b'%d' % k)
        self.assertGreater(len(v.file_file), 32)
        self.ok(v)
        v = again(v)
        for k in range(1200):
            self.assertEqual(v.read('>d%d>f%d.x' % (k // 100, k), 1), b'%d' % k)

    def test_random(self):
        r = random.Random(5)
        v, want = new(), {}
        for step in range(400):
            key = '>%s>f%d.x' % (r.choice('abc'), r.randrange(8)), r.randrange(1, 4)
            if r.random() < 0.3:
                self.assertEqual(v.delete(*key), want.pop(key, None) is not None)
            else:
                want[key] = pattern(r.choice((3, 5000, 140000)) if len(want) < 8 else 9, step)
                try:
                    v.write(*key, want[key])
                except V.VolumeError:
                    v.expunge()
                    v.write(*key, want[key])
            if step % 40 == 0:
                self.ok(v)
                v = again(v)
        got = {(p, n): v.read(p, n) for p, n, _r, f in v.walk() if not f & (V.IS_DIR | V.DELETED)}
        self.assertEqual(got, want)
        self.ok(v)

    def test_refused(self):
        v = new()
        with self.assertRaises(V.VolumeError):
            v.write('>' + 'n' * 57 + '.x', 1, b'')
        self.ok(v)
        p = os.path.join(TMP, 'not.img')
        with open(p, 'wb') as f:
            f.write(bytes(100000))
        with self.assertRaises(V.VolumeError):
            V.Volume(p)


def export(vol, root):
    """the volume as simpos_disk.Disk's host directory"""
    shutil.rmtree(root)
    os.makedirs(root)
    removed = []
    for path, version, rec, flags in vol.walk():
        host = os.path.join(root, *path[1:].split('>'))
        if flags & V.IS_DIR:
            os.makedirs(host, exist_ok=True)
        elif flags & V.REMOVED:
            removed.append('%s.%d\n' % (path, version))
        else:
            if flags & V.DELETED:
                host = os.path.join(root, '.deleted', *path[1:].split('>'))
                os.makedirs(os.path.dirname(host), exist_ok=True)
            with open('%s.%d' % (host, version), 'wb') as f:
                f.write(vol.data(rec))
    if removed:
        with open(os.path.join(root, '.removed'), 'w') as f:
            f.write(''.join(removed))


ATTACHED = TD.Attached


class OnImage(ATTACHED):
    """test_simpos_disk.Attached with an ImageDisk in Disk's place"""
    used = 0

    def __enter__(self):
        disk = ATTACHED.__enter__(self)
        if self.root:
            path = os.path.join(tempfile.mkdtemp(dir=TMP), 'v.img')
            vol = V.Volume.create(path, 10)
            V.import_directory(vol, self.root)
            vol.close()
            disk = FS.DISK = V.ImageDisk(path)
            OnImage.used += 1
        return disk

    def __exit__(self, *a):
        disk = FS.DISK
        ATTACHED.__exit__(self, *a)
        if self.root and a[0] is None:
            disk.volume.close()
            vol = V.Volume(disk.root)
            assert vol.check() == [], vol.check()
            export(vol, self.root)
            vol.close()


class Session(unittest.TestCase):
    maxDiff = None

    def on_image(self, case, name, sessions):
        old, TD.Attached, OnImage.used = TD.Attached, OnImage, 0
        try:
            res = unittest.TestResult()
            case(name).run(res)
        finally:
            TD.Attached = old
        self.assertEqual((res.testsRun, ''.join(t for _c, t in res.failures + res.errors)), (1, ''))
        self.assertEqual(OnImage.used, sessions)

    def test_chal(self):
        self.on_image(TD.Loop, 'test_held_app_two_sessions', 2)

    def test_standin(self):
        self.on_image(TD.Loop, 'test_standin_two_sessions', 4)

    def test_purge(self):
        self.on_image(TD.Purge, 'test_purge_two_sessions', 3)

    def test_saved_once(self):
        import fep_bridge as FB
        root = tempfile.mkdtemp(dir=TMP)
        with OnImage(root, sources=False) as disk:
            m = FB.PsiSide(max_steps=10 ** 9).m
            disk.sync(m)
            directory = TD.lookup(m, FS.ME)
            s = K.Str('')
            s.set_codes(D.codes_from_text('kept\n'))
            D.add_file(m, directory, FS.ME, 'keep.txt', 1, s, 10)
            self.assertEqual((disk.sync(m), disk.sync(m)), (1, 0))
            self.assertEqual(disk.written, [FS.ME + '>keep.txt.1'])
        with open(os.path.join(root, 'sys', 'user', 'pmpsi', 'keep.txt.1'), 'rb') as f:
            self.assertEqual(f.read(), bytes.fromhex('236b236523702374000a'))


class RawUnits(unittest.TestCase):
    """disk_unit's pages in an image (kappa2_simpos.DISK_IMAGE), by the
    requests Kappa-II's VOL1.ESP request3/6 sends"""

    def machine(self):
        import kappa2
        import kappa2_simpos
        import test_simpos_fs_classes as T
        _K, m = T.machine()
        kappa2_simpos.DISK_IMAGE = self.path
        self.addCleanup(setattr, kappa2_simpos, 'DISK_IMAGE', None)
        for t in kappa2.standins():
            m.lib.templates.pop(t.id, None)
            m.lib.add(t)
        kappa2_simpos.install(m)
        kappa2_simpos.restore_units(m)
        return m

    def send(self, m, recv, name, *args):
        recv = K.ClassRef('simpos##' + recv) if isinstance(recv, str) else recv
        return next(m.solve_send(recv, name, [K.Str(a) if isinstance(a, str) else a for a in args] + [recv]),
                    False) is True

    def page(self, m, name, command, page, words=None):
        u, r, msg, e = K.Var(), K.Var(), K.Var(), K.Var()
        s = K.Str('')
        s.set_codes(words or [0] * 2048)
        self.assertTrue(self.send(m, 'disk_unit', 'get', u, name))
        self.assertTrue(self.send(m, 'disk_io_request', 'take', r, K.Atom(command), s, 0, page, 0))
        self.assertTrue(self.send(m, 'disk_io_message', 'take', msg))
        self.assertTrue(self.send(m, K.deref(msg), 'set_request', K.deref(r)))
        self.assertTrue(self.send(m, K.deref(u), 'execute', K.deref(msg)))
        self.assertTrue(self.send(m, K.deref(r), 'get_status', e, K.Var(), K.Var()))
        return K.deref(e).name, s.codes()

    def free(self, m):
        v = K.Var()
        self.assertTrue(self.send(m, 'disk_unit', 'get_free_map_with_unit', v))
        return repr(K.deref(v))

    def test_two_sessions(self):
        self.path = os.path.join(TMP, 'raw.img')
        m = self.machine()
        for name, start in (('DK0', 100), ('DK1', 300)):
            self.assertTrue(self.send(m, 'disk_unit', 'create', K.Var(), name, start, 50))
        one, two = list(range(2048)), [0xffff - k for k in range(2048)]
        self.assertEqual(self.page(m, 'DK0', 'write', 7, one)[0], 'normal')
        self.assertEqual(self.page(m, 'DK1', 'write', 49, two)[0], 'normal')
        self.assertEqual(self.page(m, 'DK1', 'write', 50, one)[0], 'hard_error')
        free = self.free(m)
        m.kappa_raw.f.close()
        with open(self.path, 'rb') as f:
            raw = f.read()
        self.assertEqual(raw[(1 + 107) * 4096:][:4], b'\0\0\0\1')
        self.assertEqual(len(raw), (1 + 350) * 4096)
        m = self.machine()
        self.assertEqual(self.page(m, 'DK0', 'read', 7), ('normal', one))
        self.assertEqual(self.page(m, 'DK1', 'read', 49), ('normal', two))
        self.assertEqual(self.page(m, 'DK1', 'read', 48), ('normal', [0] * 2048))
        self.assertEqual(self.free(m), free)
        self.assertFalse(self.send(m, 'disk_unit', 'create', K.Var(), 'DK2', 120, 10))   # DK0 is there
        m.kappa_raw.f.close()


if __name__ == '__main__':
    unittest.main(warnings='ignore')
