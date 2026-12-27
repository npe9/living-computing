#!/usr/bin/env python3
"""The magnetic tape system and its manipulator (REC-S17): psi/magtape.py,
psi/standin/mt_utility.esp and the tape classes (tape_device.esp),
psi/readme/magnetic_tape.md.

Oracles: IPSJ 36239 p7's `tape menu` (SCREENSHOT, read back from our screen);
Kappa-II's own tape code, HELD (IFS No.12, kappaBCK_as_mt_file_interface),
in ICOT's own compiled form, run on the tape classes, writing and reading a tape; tapes of
another model written here byte by byte, not with magtape's writer.

    python3 -I psi/test_magtape.py [--png DIR]

Injections, OBSERVED: tools/injections/magtape.json (tools/inject_run.py).
"""
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K               # noqa: E402
import magtape as T           # noqa: E402

_RUN = {}


def setUpModule():
    import winfb
    winfb.MISSING_DRAWS.clear()
    _RUN['dir'] = tempfile.TemporaryDirectory()
    image = _RUN['image'] = os.path.join(_RUN['dir'].name, 'drive.tap')
    sess, stop, frames = T.run(image)
    _RUN.update(m=sess.m, stop=str(stop), frames=frames, said=T.transcript(sess.m), missing=len(winfb.MISSING_DRAWS))


def tearDownModule():
    _RUN['dir'].cleanup()


def tape(name):
    return os.path.join(_RUN['dir'].name, name)


def disk_text(m, name):
    """the text of the newest version of NAME in the home directory"""
    import simpos_disk as SD
    import simpos_fs as FS
    d = m.fs_lookup(m.get_slot(K.ClassRef('simpos##directory'), 'root'), FS.ME, 0)
    hits, t = {}, K.deref(m.get_slot(d, 'entries'))
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        if FS.text_of(K.deref(e.args[0]).codes()) == name:
            f = K.deref(e.args[1])
            hits[m.get_slot(f, 'version')] = SD.text_from_codes(K.deref(m.get_slot(f, 'contents')).codes())
        t = K.deref(t.args[1])
    return hits


def dialogue(image, plan, files=(('memo.txt', T.NOTE),)):
    import drawing as D
    sess, stop, _f = T.run(image, [('open', D.menu_item(8)), ('do', plan), ('exit', T.command('exit'))], files=files)
    assert 'has ended' in str(stop), stop
    return T.transcript(sess.m), sess.m


class Drive(unittest.TestCase):
    def test_tape_menu(self):
        """IPSJ 36239 p7: the menu's title and seven items"""
        import windev
        import winfb
        fr = winfb.Frame()
        fr.rows = list(_RUN['frames']['1_menu'])

        def seen(s, x0, y0):
            return any(windev.read_cells(fr, x, y, len(s), 1)[0] == s
                       for x in range(x0, x0 + 16) for y in range(y0 - 8, y0 + 8))
        self.assertTrue(seen('tape menu', 918, 122))
        self.assertTrue(seen('mt_utility_window/1', 118, 122))
        for i, s in enumerate(['initialize volume', 'show volume label', 'show file label', 'save to MT',
                               'restore from MT', 'attribute', 'exit']):
            self.assertTrue(seen(s, 926, 141 + 16 * i), s)

    def test_dialogue(self):
        said = _RUN['said']
        self.assertEqual(said[:7], ['Everything on the tape is lost. Initialize ? (yes/no) > yes', 'Initialized !',
                                    'Volume  : ICOT01', 'Owner   : PMPSI', 'Access  : any', 'Code    : ASCII',
                                    '0 files'])
        self.assertIn('usercom.init.1 -> file 3, 1 block', said)
        self.assertIn('  4 MEMO.TXT             1  20-May-93    D  2048   2048       1', said)
        self.assertEqual(said[-1], 'file 4 -> >sys>user>pmpsi>memo.txt.2')
        self.assertIn('has ended', _RUN['stop'])
        self.assertEqual(_RUN['missing'], 0)

    def test_restored_text(self):
        """the kanji, and the last line without an end, come back"""
        self.assertEqual(disk_text(_RUN['m'], 'memo.txt'), {1: T.NOTE, 2: T.NOTE})

    def test_short_files(self):
        """a file shorter than the least block is filled up on the tape, and
        comes back as it was; an empty one too"""
        said, m = dialogue(tape('short.tap'), T.command('initialize volume') + T.field_typed(0, 'S') + T.choice(3, 4) +
                           [('text', 'yes'), 'key enter', 'quiet'] + T.command('save to MT', '*.s') +
                           T.command('restore from MT', '*', ''), files=(('a.s', 'ab'), ('b.s', '')))
        self.assertEqual(said[-1], 'file 2 -> >sys>user>pmpsi>b.s.2')
        self.assertEqual((disk_text(m, 'a.s'), disk_text(m, 'b.s')), ({1: 'ab', 2: 'ab'}, {1: '', 2: ''}))
        self.assertEqual([len(b) for b in T.Tape(tape('short.tap')).files[0].blocks], [18])

    def test_errors(self):
        said, _m = dialogue(None, T.command('show volume label'))
        self.assertEqual(said, ['no tape is mounted'])
        said, _m = dialogue(tape('none.tap'), T.command('save to MT', 'memo.txt'))
        self.assertEqual(said[-1], 'the tape is not initialized')
        p = tape('ring.tap')
        T.Tape.initialize(p, 'RING', '')
        os.chmod(p, 0o444)
        before = T.read_image(p)
        said, _m = dialogue(p, T.command('save to MT', 'memo.txt') + T.command('restore from MT', 'x', ''))
        self.assertEqual(said[1], 'memo.txt: the tape is write protected')
        self.assertEqual(said[-1], 'no such file on the tape')
        self.assertEqual(T.read_image(p), before)

    def test_not_initialized_without_yes(self):
        p = tape('keep.tap')
        T.Tape.initialize(p, 'KEEP', '')
        said, _m = dialogue(p, T.command('initialize volume') + T.field_typed(0, 'NEW') + T.choice(3, 4) +
                            [('text', 'no'), 'key enter', 'quiet'])
        self.assertEqual(said[-1], 'Not initialized.')
        self.assertEqual(T.field(T.Tape(p).label, 5, 10), 'KEEP')

    def test_without_labels(self):
        """overview-e.tex 1264-1268: formats without labels"""
        p = tape('bare.tap')
        said, m = dialogue(p, T.command('attribute') + T.choice(18, 0) + T.choice(3, 3) +
                           T.command('initialize volume', 'yes') + T.command('save to MT', 'memo.txt') +
                           T.command('show volume label') + T.command('restore from MT', '1', 'back.txt'))
        self.assertEqual(said[1:3], ['Initialized !', 'Save file > memo.txt'])
        self.assertIn('no volume label', said)
        self.assertEqual(disk_text(m, 'back.txt'), {1: T.NOTE})
        self.assertEqual([b is None for b in T.read_image(p)], [False, True, True])


class Labels(unittest.TestCase):
    """the standard's places, written out here"""

    def test_the_tape_byte_for_byte(self):
        b = T.read_image(_RUN['image'])
        self.assertEqual(b[0], b'VOL1ICOT01' + b' ' * 27 + b'PMPSI'.ljust(14) + b' ' * 28 + b'3')
        self.assertEqual(b[1], b'HDR1MEMO.TXT         ICOT0100010001000100 93140 00000 000000SIMPOS              ')
        self.assertEqual(b[2][:15], b'HDR2F0204800002')
        self.assertEqual({len(x) for x in b[:4]}, {80})
        self.assertIs(b[4], None)
        self.assertEqual(b[5][:6], b'\x23\x41\x21\x21\x23\x74')      # `A tape`, JIS words
        self.assertEqual([x and x[:4] for x in b[6:9]], [None, b'EOF1', b'EOF2'])
        self.assertEqual(b[7][54:60], b'000001')
        self.assertEqual(b[-2:], [None, None])
        self.assertIsNot(b[-3], None)

    def test_the_image_format(self):
        """SIMH's .tap: an odd block is padded, its length is not"""
        p = tape('odd.tap')
        T.write_image(p, [b'abc', None, b'de'])
        with open(p, 'rb') as f:
            raw = f.read()
        self.assertEqual(raw, b'\3\0\0\0abc\0\3\0\0\0' + b'\0' * 4 + b'\2\0\0\0de\2\0\0\0')
        self.assertEqual(T.read_image(p), [b'abc', None, b'de'])
        with open(p, 'ab') as f:
            f.write(b'\xff' * 4 + b'junk')              # after the end of the medium
        self.assertEqual(len(T.read_image(p)), 3)
        with open(p, 'wb') as f:
            f.write(struct.pack('<I', 9) + b'abc')
        self.assertRaises(T.TapeError, T.read_image, p)

    def test_names(self):
        """17 characters at most, by Kappa-II's rule (BCKFIF.ESP 957-962)"""
        self.assertEqual(T.tape_name('usercom.init'), 'usercom.init')
        self.assertEqual(T.tape_name('a_very_long_file_name.esp'), 'a_very_long_f.esp')
        self.assertEqual(T.a_characters('a_b#c', 6), 'A-B-C ')


def foreign(ebcdic):
    """a tape of another model: a text of variable-length records, and card
    images, written without magtape"""
    def e(s):
        return s.encode('cp037' if ebcdic else 'ascii')

    def label(s):
        assert len(s) == 80, len(s)
        return e(s)
    vol = 'VOL1OTHER1' + ' ' * 27 + 'SOMEBODY'.ljust(14) + ' ' * 28 + '3'

    def one(kind, name, seq, n):
        return kind + '1' + name.ljust(17) + 'OTHER1' + '0001' + '%04d' % seq + '0001' + '00' + ' 86251' + \
            ' 00000' + ' ' + '%06d' % n + 'OS 360'.ljust(13) + ' ' * 7

    def two(kind, form, b, r):
        return kind + '2' + form + '%05d%05d' % (b, r) + ' ' * 35 + '00' + ' ' * 28
    out = [label(vol)]
    for seq, name, form, b, r, data in [
            (1, 'LETTER', 'D', 100, 40, [e('0009HELLO0004') + e('^') * 7, e('0010A TAPE^^^^^^^^')]),
            (2, 'CARDS', 'F', 160, 80, [e('CARD ONE'.ljust(80) + 'CARD TWO'.ljust(80))])]:
        out += [label(one('HDR', name, seq, 0)), label(two('HDR', form, b, r)), None] + data + \
            [None, label(one('EOF', name, seq, len(data))), label(two('EOF', form, b, r)), None]
    raw = b''.join(b'\0' * 4 if x is None else
                   struct.pack('<I', len(x)) + x + b'\0' * (len(x) % 2) + struct.pack('<I', len(x)) for x in out + [None])
    p = tape('foreign%d.tap' % ebcdic)
    with open(p, 'wb') as f:
        f.write(raw)
    return p


class OtherModels(unittest.TestCase):
    """overview-e.tex 1264-1268: "data can be exchanged with other models" """

    def test_read(self):
        for ebcdic in (0, 1):
            t = T.Tape(foreign(ebcdic))
            self.assertEqual([(f.name, f.form, f.short_date()) for f in t.files],
                             [('LETTER', 'D', '08-Sep-86'), ('CARDS', 'F', '08-Sep-86')])
            self.assertEqual(t.files[0].data(), b'HELLO\n\nA TAPE\n')
            self.assertEqual(t.files[1].data(), b'CARD ONE\nCARD TWO\n')

    def test_restore(self):
        said, m = dialogue(foreign(1), T.command('restore from MT', 'letter', ''))
        self.assertEqual(said[-1], 'file 1 -> >sys>user>pmpsi>letter.1')
        self.assertEqual(disk_text(m, 'letter'), {1: 'HELLO\n\nA TAPE\n'})

    def test_append_in_ebcdic(self):
        p = foreign(1)
        import datetime
        t = T.Tape(p)
        t.add('new.txt', '', 1, datetime.date(1993, 5, 20), b'one\ntwo\n', 'jis7', 100)
        b = T.read_image(p)
        self.assertEqual(b[-9][:11].decode('cp037'), 'HDR1NEW.TXT')
        self.assertEqual(b[-6].decode('cp037'), '0007one0007two^^^^')
        self.assertEqual([f.name for f in T.Tape(p).files], ['LETTER', 'CARDS', 'NEW.TXT'])
        self.assertRaises(T.TapeError, t.add, 'k', '', 1, datetime.date(1993, 5, 20), b'\x1b$B0!\x1b(B', 'jis7')

    def test_block_count(self):
        p = foreign(0)
        b = T.read_image(p)
        del b[4]                                        # a data block lost
        T.write_image(p, b)
        self.assertRaises(T.TapeError, T.Tape(p).files[0].data)


def held_machine():
    """the stand-ins with Kappa-II's package as ICOT compiled it (the held
    kappa.ptf), its tape classes looked up by its own :initialize(Class, on)"""
    import espc
    import librarian
    lib = librarian.Librarian()
    lib.load_held(pkgs=['kappa'])
    m = K.Machine(espc.library(espc.standins(), lib), max_steps=2000000)
    for c in ('kappa##kappaBCK_file_interface', 'kappa##kappaLUU_file_interface'):
        assert K.call_class_method(m, c, 'initialize', [K.Atom('on')], limit=1), c
    return m


class HeldKappa(unittest.TestCase):
    """HELD compiled code (kappa.ptf, of kappa2/utility/bck/BCKFIF.ESP) on the tape classes"""

    @classmethod
    def setUpClass(cls):
        cls.m = held_machine()

    def send(self, o, sel, *args):
        self.m.reset()
        for _ in self.m.solve_send(o, sel, list(args) + [o]):
            return [K.resolve(a) for a in args]
        return None

    def interface(self, **kw):
        m = self.m
        (r,) = K.call_class_method(m, 'kappa##kappaBCK_file_interface', 'create', [K.Var()], limit=1)
        f = r[0]
        for k, v in dict(dict(device='MT_file'), **kw).items():
            m.set_slot(f, k, K.Atom(v) if k in ('device', 'protect', 'code', 'initialize') else K.Str(v))
        self.assertIsNotNone(self.send(f, 'initialize'))
        return f

    def test_save_and_load(self):
        """a volume initialized, two pages saved under a long name, read
        back: Kappa-II's own calls, in its own order"""
        m, dev = self.m, K.Atom('MT_file')
        m.tape = tape('kappa.tap')
        f = self.interface(volume_id='bck', owner='kappa', protect='not', code='ebicdic', initialize='do_it')
        self.assertIsNotNone(self.send(f, 'get_device', dev, K.Atom('append')))
        self.assertIsNone(self.send(K.ClassRef('simpos##tape_device'), 'get'))     # one user at a time
        self.assertIsNotNone(self.send(f, 'create_file', dev, K.Str('employee_table_1.bck'), 2))
        self.assertIsNotNone(self.send(f, 'open_file', dev))
        pages = []
        for i in range(2):
            s = K.Str('')
            s.set_codes([(i * 4099 + 7 * k) & 0xffff for k in range(2048)])
            pages.append(list(s.codes()))
            self.m.set_slot(f, 'buffer', K.NIL)
            self.assertIsNotNone(self.send(f, 'write_file', dev, s, K.NIL))
        self.assertIsNotNone(self.send(f, 'close_file', dev))
        self.assertIsNotNone(self.send(f, 'release_device', dev))

        t = T.Tape(m.tape)
        self.assertTrue(t.ebcdic)
        self.assertEqual([(g.name, g.form, g.block, g.record, len(g.blocks)) for g in t.files],
                         [('EMPLOYEE-TABL.BCK', 'F', 20480, 4096, 1)])

        f = self.interface(volume_id='bck', owner='kappa', protect='not', code='ebicdic')
        self.assertIsNotNone(self.send(f, 'get_device', dev, K.Atom('read')))
        self.assertIsNotNone(self.send(f, 'create_file', dev, K.Var(), K.Var()))
        self.assertIsNotNone(self.send(f, 'open_file', dev))
        self.assertEqual(self.send(f, 'get_file_name', dev, K.Var())[1].text, 'employee_tabl.bck')
        for want in pages:
            self.assertIsNone(self.send(f, 'check_eof', dev))
            b = K.Str('')
            b.set_codes([0] * 2048)
            self.assertIsNotNone(self.send(f, 'read_file', dev, b, K.NIL))
            self.assertEqual(list(b.codes()), want)
        self.assertIsNotNone(self.send(f, 'check_eof', dev))
        self.assertIsNotNone(self.send(f, 'close_file', dev))
        self.assertIsNotNone(self.send(f, 'create_file', dev, K.Var(), K.Var()))
        self.assertIsNone(self.send(f, 'open_file', dev))
        self.assertIsNotNone(self.send(f, 'check_eov', dev))
        self.assertIsNotNone(self.send(f, 'release_device', dev))

    def test_the_wrong_volume(self):
        m, dev = self.m, K.Atom('MT_file')
        m.tape, m.tape_got = tape('wrong.tap'), False
        T.Tape.initialize(m.tape, 'OTHER', '', protect=True)
        for vol, protect, ok in (('bck', 'set', False), ('OTHER', 'not', False), ('OTHER', 'set', True)):
            f = self.interface(volume_id=vol, protect=protect, code='ascii')
            r = self.send(f, 'get_device', dev, K.Atom('read'))
            self.assertEqual(r is not None, ok, (vol, protect))
            m.tape_got = False

    def test_variable_length(self):
        """TGTSMT.ESP 118-160: a tape's file opens as a variable-length one,
        else as a fixed-length one; its records of 8192 in blocks of 8196"""
        m = self.m
        m.tape, m.tape_got = tape('variable.tap'), False
        T.Tape.initialize(m.tape, 'VAR', '')
        v = self.send(K.ClassRef('simpos##labeled_volume'), 'create', K.Var())[0]
        self.assertIsNotNone(self.send(v, 'mount', 0, K.Atom('append')))
        C = 'simpos##%s_length_tape_file'
        defs = K.Cons(K.Vec([K.Atom('record_length'), 8192]), K.Cons(K.Vec([K.Atom('block_length'), 8196]), K.NIL))
        f = self.send(K.ClassRef(C % 'variable'), 'create', K.Var(), K.Str('t.tbl'), defs)[0]
        self.assertIsNotNone(self.send(f, 'open', v))
        tap = self.send(f, 'tap', K.Var())[0]
        b = self.send(K.ClassRef('simpos##string_buffer'), 'create', K.Var(), 4096, 16)[0]
        lines = ['one', '', 'three']
        for s in lines:
            self.assertIsNotNone(self.send(b, 'put_data', K.Str(s)))
            self.assertIsNotNone(self.send(tap, 'write', b))
        self.assertIsNotNone(self.send(b, 'put_data', K.Str('x' * 4097)))
        self.assertIsNone(self.send(tap, 'write', b))           # longer than a record
        self.assertIsNotNone(self.send(f, 'close'))
        opened = []
        for kind in ('fixed', 'variable'):
            f = self.send(K.ClassRef(C % kind), 'create', K.Var(), 1)[0]
            opened.append(self.send(f, 'open', v) is not None)
        self.assertEqual(opened, [False, True])
        self.assertEqual(self.send(f, 'record_length', K.Var()), [8192])
        tap = self.send(f, 'tap', K.Var())[0]
        got = []
        while self.send(tap, 'read', b) is not None:
            got.append(self.send(b, 'get_data', K.Var())[0].text)
        self.assertEqual(got, lines)
        self.assertEqual([a.name for a in self.send(f, 'ask_status', K.Var(), K.Var(), K.Var())][1], 'eof_detected')


if __name__ == '__main__':
    if '--png' in sys.argv:
        sys.exit(T.main(['run'] + sys.argv[1:]))
    unittest.main()
