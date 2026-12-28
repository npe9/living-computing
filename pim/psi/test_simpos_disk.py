#!/usr/bin/env python3
"""SIMPOS as a development environment for its own apps (2026-12-14, OURS;
psi/simpos_disk.py): the apps' sources in the tree, the tree kept on a
host directory, and the edit-recompile loop, driven as a user would.

    python3 -I psi/test_simpos_disk.py      (about 90 s)

Every test uses its own fresh host directory (tempfile) and its own index
cache ($SIMPOS_CACHE in a temporary directory); none touches ~/simpos-disk.

1. Sources.placed_byte_equal: every one of the 1,017 held members of the 14
   running apps is in the tree at >sys>user>pmpsi>src>APP>..., its codes
   those of the member's bytes (less the NUL padding at its end, 76
   members); the bytes written back from those codes equal the unpadded
   member for 888 of them (985 / 75 / 856 before cil was placed,
   2026-12-15: its 32 members, 1 padded, 32 exact) (the other 129: escape choices SIMPOS's form
   does not record, psi/simpos_disk.py); the 226 stand-ins are at
   >sys>src>standin> and read back to their text exactly.
2. Loop.held_app_two_sessions (CHAL): in Pmacs, C-x C-f
   me:src>chal>control.esp, the title line edited, C-x C-s (version 2,
   on the host disk at once); the Librarian's Execute loads CHAL from the
   tree (fxd cont_inc.esp: the include takes the newest control.esp) and
   CHAL's window, from the menu, is titled `CAL EDITED ...`.  A second
   session on the same disk: version 2 is there, the same Execute gives
   the edited title again, and psi/chal.py's host-side compile takes the
   edited member too.
3. Loop.standin_two_sessions (the file manipulator): the stand-in
   >sys>src>standin>file_manipulator.esp edited in Pmacs and saved; the
   Librarian's Execute `[use_package(simpos),fxd(...)]` recompiles it in
   the session and the menu's `file` opens `files_EDITED_1`; a second
   session boots with the edited stand-in (espc.standins) and opens
   `files_EDITED_1` with no Librarian step; SIMPOS_HELD=1 boots the
   repository's (`file_manipulator_1`); an edit that does not compile is
   passed over with a notice.
4. TakeBack.no_double_write: the live loop (simpos_live.sessions) on a
   stand-in viewer: Pmacs writes keep.txt (version 1), the pattern editor item is
   refused and taken back (the session boots again and replays), C-x C-s
   gives version 2; then a batch that saves and is refused in the same
   batch.  The disk holds keep.txt.1 and keep.txt.2, each written once,
   and no keep.txt.3.
5. DropIn.adopted: a UTF-8 file put in the host directory with no version
   is SIMPOS's next version of its name at the next start, and moves to
   .adopted/; a disk file deleted in SIMPOS (the file manipulator's
   delete) moves to .deleted/.
6. Purge.purge_two_sessions: the file manipulator's `purge` (TM-401's
   purge, RECONSTRUCTED-FROM-MANUAL) keeps only each name's newest
   version; the purged disk versions move to .deleted/, a held version
   purged is recorded in .removed and left out at the next start, but a
   file the disk holds at that PATH.VERSION is mounted.

Injections, OBSERVED 2026-12-15 (tools/injections/simpos_disk.json, run
with tools/inject_run.py, which restores each by reversing the patch; 13
caught, as documented):
  snapshot_reread_each_boot: test_adopted_and_deleted, test_no_double_write
  no_sync_at_idle: test_adopted_and_deleted, test_held_app_two_sessions, test_no_double_write, test_purge_two_sessions, test_standin_two_sessions
  sync_ignores_boot_tree: test_adopted_and_deleted, test_held_app_two_sessions, test_no_double_write, test_purge_two_sessions
  padding_kept: test_held_app_two_sessions, test_placed_byte_equal
  jis_pairs_strict: test_placed_byte_equal
  newest_is_oldest: test_standin_two_sessions
  standin_edit_ignored: test_standin_two_sessions
  chal_edit_ignored: test_held_app_two_sessions
  dropin_not_adopted: test_adopted_and_deleted
  delete_not_moved: test_adopted_and_deleted, test_purge_two_sessions
  purge_keeps_every_version: test_purge_two_sessions (directory purge/1 a no-op)
  removed_not_applied: test_purge_two_sessions (.removed not read at mount)
  removed_hides_disk_file: test_purge_two_sessions (a disk file put back hidden)
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm', 'simpos_census'))

import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402
import simpos_disk as D  # noqa: E402

TMP = None


def setUpModule():
    global TMP
    TMP = tempfile.mkdtemp(prefix='test_simpos_disk')
    os.environ['SIMPOS_CACHE'] = os.path.join(TMP, 'cache')


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def fresh_disk():
    return tempfile.mkdtemp(dir=TMP, prefix='disk')


class Attached:
    """FS.SOURCES and FS.DISK set for a block, restored after"""

    def __init__(self, root, sources=True, held=False):
        self.root, self.sources, self.held = root, sources, held

    def __enter__(self):
        self.old = FS.SOURCES, FS.DISK, os.environ.get('SIMPOS_HELD')
        FS.SOURCES = self.sources
        FS.DISK = D.Disk(self.root) if self.root else None
        if self.held:
            os.environ['SIMPOS_HELD'] = '1'
        return FS.DISK

    def __exit__(self, *a):
        FS.SOURCES, FS.DISK, held = self.old
        if held is None:
            os.environ.pop('SIMPOS_HELD', None)
        else:
            os.environ['SIMPOS_HELD'] = held


def lookup(m, path):
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    return m.fs_lookup(root, path, 0)


def text_of(s):
    return D.text_from_codes(K.deref(s).codes())


def run(plan, prepare=None, record=()):
    """simpos_tools.run with the instances of the classes RECORD kept:
    -> (session, stop, {cid: [instances]})"""
    import simpos_tools as ST
    made, orig = {}, K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid in record:
            made.setdefault(cid, []).append(inst)
        return inst
    K.new_instance = recording
    try:
        sess, stop, _frames = ST.run(plan, prepare)
    finally:
        K.new_instance = orig
    return sess, stop, made


# -- the drives ----------------------------------------------------------------

def pmacs_open():
    import tutorial as T
    (x1, y1), (x2, y2) = T.SWEEP7
    return [('pmacs', ['click r %d %d' % T.SYSTEM_MENU, 'click r %d %d' % T.SYSTEM_MENU, 'quiet',
                       'click l %d %d' % T.PMACS_ITEM, 'quiet',
                       'click l %d %d' % (x1, y1), 'quiet', 'moveto %d %d' % T.SWEEP7_MID, 'quiet',
                       'click l %d %d' % (x2, y2), 'quiet'])]


def edit_line(path, line, new):
    """Pmacs: visit PATH, replace line LINE (from 1) by NEW, save"""
    return [('find', ['ctrlkey x', 'ctrlkey f', ('text', path), 'key enter', 'quiet']),
            ('edit', ['ctrlkey n'] * (line - 1) + ['ctrlkey a', 'ctrlkey k', ('text', new), 'quiet']),
            ('save', ['ctrlkey x', 'ctrlkey s', 'quiet'])]


def librarian_execute(line):
    import simpos_tools as ST
    import tutorial as T
    return [('librarian', ST.menu('librarian')),
            ('execute', ['click l %d %d' % T.COMMAND_TITLE, 'quiet',
                         'click l %d %d' % T.menu_item('Execute'), 'quiet',
                         ('text', line), 'key enter', 'quiet'])]


CHAL_DIR = D.SRC + '>chal'
CHAL_LINE = 92          # control.esp's second cal/1 clause, the window CHAL opens (MEASURED)
CHAL_TITLE = '        title(string#"CAL EDITED (solver: solver)")],W),'
CHAL_EXECUTE = '[make_package(chal,simpos),use_package(chal),fxd("me:src>chal>cont_inc.esp")].'


def chal_menu(m):
    """the CHAL item in login.com's menu (psi/chal.py's OURS place)"""
    import chal
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, chal.login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))


def chal_start():
    import chal
    return [('chal', ['click r %d %d' % chal.SYSTEM_MENU, 'click r %d %d' % chal.SYSTEM_MENU, 'quiet',
                      'click l %d %d' % chal.CHAL_ITEM, 'quiet'])]


def chal_titles(m, made):
    """the titles of the CAL windows made: the first cal/1 clause's
    (control.esp line 72, its window dropped when ask_size/3 fails), then
    the second's, the window shown (line 92, CHAL_LINE)"""
    return [text_of(m.get_slot(w, 'title')) for w in made.get('chal##cal_window', [])]


CHAL_SHOWN = ['CAL ver1.4 (solver: solver)', 'CAL EDITED (solver: solver)']


FM_LINE = 1 + [i for i, ln in enumerate(open(os.path.join(HERE, 'standin', 'file_manipulator.esp'),
                                            encoding='utf-8'))
               if '"file_manipulator_"' in ln][0]   # standin/file_manipulator.esp's title line
FM_NEW = '        :append(#string, ["files_EDITED_", NS], Title),'
FM_PATH = D.STANDIN_SRC + '>file_manipulator.esp'
FM_EXECUTE = '[use_package(simpos),fxd("%s")].' % FM_PATH


def fm_title(m):
    return text_of(m.get_slot(m.get_slot(K.ClassRef('simpos##file_manipulator'), 'last'), 'title'))


# -- the tests -----------------------------------------------------------------

class Sources(unittest.TestCase):
    def test_placed_byte_equal(self):
        import fep_bridge as FB
        with Attached(None):
            m = FB.PsiSide(max_steps=10 ** 9).m
        rows = D.source_index()
        apps = [r for r in rows if r[3][0] == 'app']
        stand = [r for r in rows if r[3][0] == 'standin']
        self.assertEqual(len(apps), 1017)   # 985 before cil (2026-12-15)
        exact = padded = 0
        for p, v, n, (_k, app, member) in apps:
            f = lookup(m, '%s.%d' % (p, v))
            self.assertIsNotNone(f, p)
            raw = D.app_files(app)[member]
            held = D.unpadded(raw)
            padded += held != raw
            codes = K.deref(m.get_slot(f, 'contents')).codes()
            want, esc = D.codes_from_jis(held)
            self.assertEqual(codes, want, p)
            self.assertEqual(m.get_slot(f, 'size'), 2 * len(codes), p)
            exact += D.jis_from_codes(codes, esc) == held
        self.assertEqual((exact, padded), (888, 76))   # (856, 75) before cil
        same = []
        for p, v, n, (_k, fname) in stand:
            f = lookup(m, '%s.%d' % (p, v))
            with open(os.path.join(D.STANDIN, fname), encoding='utf-8') as fh:
                t = fh.read()
            back = D.text_from_codes(K.deref(m.get_slot(f, 'contents')).codes())
            same.append(back == t)
            # the one that differs: a full-width comma, the same SIMPOS
            # code as the ASCII one (row 0x21: the PSI has one comma)
            self.assertEqual(back, t.replace('\uff0c', ','), p)
        # 225 since master's kana_kanji_keyboard.esp (2026-12-14), 226
        # since the whiteboard stand-in (2026-12-15); each new one exact
        # 227 and 226 since with_character.esp (2026-12-18, pmeter)
        # 231 and 230 since EUODHILOS's four menu and window stand-ins
        # (2026-12-26), each exact; 234 and 233 since KWIC's editor and
        # COGITO's wkm stand-ins (as_lasting_resource, with_two_labels,
        # as_turning_menu, 2026-12-26), each exact
        # 234 and 233 since GRAPE's seven (2026-12-26: chained_*.esp,
        # list_index_tap.esp, with_cell_units.esp)
        self.assertEqual((len(same), sum(same)), (324, 323))      # 323, 322 before scrolling_on_off_menu (CIL's tracer, 2026-12-27); 310, 309 before the tape system's and the tracer's thirteen (2026-12-27); 307, 306 before interpreter, interpreter_builtin and memory_manager (2026-12-27); 302, 301 before the printer system's five (2026-12-27); 297, 296 before rs232c and the process tools (five, 2026-12-27); 267, 266 before LIA-net's thirty (2026-12-27); 263, 262 before the four of EUODHILOS, KWIC and COGITO not there already; 256, 255 before GRAPE's; 247, 246 before cbcdss's nine (2026-12-27); 227, 226 before the seven stand-ins of 2026-12-26 and the thirteen of 2026-12-27


class Loop(unittest.TestCase):
    def test_held_app_two_sessions(self):
        import chal
        root = fresh_disk()
        held = D.text_from_codes(D.origin_codes(['app', 'chal', 'control.esp'])).split('\n')
        self.assertIn('CAL ver1.4 (solver: solver)', held[CHAL_LINE - 1])
        want = held[:CHAL_LINE - 1] + [CHAL_TITLE] + held[CHAL_LINE:]
        with Attached(root):
            plan = (pmacs_open() + edit_line('me:src>chal>control.esp', CHAL_LINE, CHAL_TITLE)
                    + librarian_execute(CHAL_EXECUTE) + chal_start())
            sess, stop, made = run(plan, chal_menu, ('chal##cal_window',))
            self.assertEqual(chal_titles(sess.m, made), CHAL_SHOWN, stop)
        host = os.path.join(root, 'sys', 'user', 'pmpsi', 'src', 'chal', 'control.esp.2')
        with open(host, 'rb') as f:
            self.assertEqual(D.text_from_codes(D.from_words(f.read())), '\n'.join(want))
        with Attached(root) as dsk:
            self.assertEqual(sorted(dsk.files[CHAL_DIR + '>control.esp']), [2])
            sess, stop, made = run(librarian_execute(CHAL_EXECUTE) + chal_start(), chal_menu,
                                   ('chal##cal_window',))
            self.assertEqual(chal_titles(sess.m, made), CHAL_SHOWN, stop)
            f = lookup(sess.m, CHAL_DIR + '>control.esp')
            self.assertEqual(K.deref(sess.m.get_slot(f, 'version')), 2)
            # the host-side compile (psi/chal.py) takes the edit too
            self.assertIn('CAL EDITED', chal.text('control.esp'))
            self.assertNotEqual(D.edits_key('chal'), None)
        self.assertNotIn('CAL EDITED', chal.text('control.esp'))

    def test_standin_two_sessions(self):
        import simpos_tools as ST
        root = fresh_disk()
        with open(os.path.join(D.STANDIN, 'file_manipulator.esp'), encoding='utf-8') as f:
            repo = f.read().split('\n')
        self.assertIn('"file_manipulator_"', repo[FM_LINE - 1])
        with Attached(root):
            plan = (pmacs_open() + edit_line(FM_PATH, FM_LINE, FM_NEW) + librarian_execute(FM_EXECUTE)
                    + [('file', ST.menu('file'))])
            sess, stop, _ = run(plan)
            self.assertEqual(fm_title(sess.m), 'files_EDITED_1', stop)
        self.assertTrue(os.path.exists(os.path.join(root, 'sys', 'src', 'standin', 'file_manipulator.esp.2')))
        with Attached(root) as dsk:
            sess, stop, _ = run([('file', ST.menu('file'))])
            self.assertEqual(fm_title(sess.m), 'files_EDITED_1', stop)
            self.assertTrue(any('file_manipulator.esp.2 (edited)' in n for n in dsk.notices), dsk.notices)
        with Attached(root, held=True):
            sess, stop, _ = run([('file', ST.menu('file'))])
            self.assertEqual(fm_title(sess.m), 'file_manipulator_1', stop)
        # an edit that does not compile is passed over, with a notice
        bad = os.path.join(root, 'sys', 'src', 'standin', 'file_manipulator.esp.3')
        with open(bad, 'wb') as f:
            f.write(D.words(D.codes_from_text('class file_manipulator has\n:create(#nope')))
        with Attached(root) as dsk:
            sess, stop, _ = run([('file', ST.menu('file'))])
            self.assertEqual(fm_title(sess.m), 'file_manipulator_1', stop)
            self.assertTrue(any('file_manipulator.esp.3 does not compile' in n for n in dsk.notices),
                            dsk.notices)


class TakeBack(unittest.TestCase):
    def test_no_double_write(self):
        import simpos_live as L
        import tutorial as T

        class FakeViewer:
            def __init__(self, groups):
                self.groups, self.closed, self.t = list(groups), False, 10 ** 6
                self.peer = L.Peer()

            def send(self, data):
                self.peer(data)

            def now(self):
                return self.t + 1000

            def poll(self, timeout):
                if not self.groups:
                    self.closed = True
                    return [(self.now(), 'X', [])]
                g = self.groups.pop(0)
                self.t = g[-1][0]
                return g
        groups, t = [], 0
        # (`spooler` until the spooler manipulator, 2026-12-26)
        spooler = ['click r 640 560', 'click r 640 560', 'click l 730 685']
        (x1, y1), (x2, y2) = T.SWEEP7
        for lines in (['click r %d %d' % T.SYSTEM_MENU, 'click r %d %d' % T.SYSTEM_MENU],
                      ['click l %d %d' % T.PMACS_ITEM], ['click l %d %d' % (x1, y1)],
                      ['moveto %d %d' % T.SWEEP7_MID], ['click l %d %d' % (x2, y2)],
                      [('text', 'kept')], ['ctrlkey x', 'ctrlkey w', ('text', 'keep.txt'), 'key enter'],
                      spooler,
                      [('text', ' twice'), 'ctrlkey x', 'ctrlkey s'],
                      [('text', ' and refused'), 'ctrlkey x', 'ctrlkey s'] + spooler):
            evs, t, _p = T.compile_lines(lines, t + 1000, None)
            groups.append(evs)
            t += 1000
        root = fresh_disk()
        with Attached(root) as dsk:
            v = FakeViewer(groups)
            import simpos_tools
            with simpos_tools.class_refused('pattern_editor'):
                self.assertEqual(L.sessions(v, [], []), 2)
            home = os.path.join(root, 'sys', 'user', 'pmpsi')
            self.assertEqual([os.path.relpath(p, home) for p in dsk.written], ['keep.txt.1', 'keep.txt.2'])
            self.assertEqual(sorted(f for f in os.listdir(home) if f.startswith('keep')),
                             ['keep.txt.1', 'keep.txt.2'])
            with open(os.path.join(home, 'keep.txt.2'), 'rb') as f:
                self.assertEqual(D.text_from_codes(D.from_words(f.read())).rstrip('\n'), 'kept twice')


class DropIn(unittest.TestCase):
    def test_adopted_and_deleted(self):
        import simpos_tools as ST
        root = fresh_disk()
        home = os.path.join(root, 'sys', 'user', 'pmpsi')
        os.makedirs(home)
        with open(os.path.join(home, 'hello.esp'), 'w', encoding='utf-8') as f:
            f.write('class hello has\n:hi(_, "こんにちは") ;\nend.\n')
        with open(os.path.join(home, 'old.txt.4'), 'wb') as f:
            f.write(D.words(D.codes_from_text('old')))
        with Attached(root, sources=False) as dsk:
            rows = sorted(['boot.init.1', 'hello.esp.1', 'login.com.1', 'old.txt.4', 'usercom.init.1'],
                          key=lambda s: [ord(c) for c in s])
            plan = [('file', ST.menu('file')),
                    ('delete', ST.popup('old.txt.4', rows, 'delete', 'yes', x=155))]
            sess, stop, _ = run(plan)
            f = lookup(sess.m, FS.ME + '>hello.esp')
            self.assertEqual(K.deref(sess.m.get_slot(f, 'version')), 1)
            self.assertIn('こんにちは', text_of(sess.m.get_slot(f, 'contents')))
            self.assertIsNone(lookup(sess.m, FS.ME + '>old.txt'), stop)
            self.assertTrue(any('adopted' in n for n in dsk.notices))
        self.assertEqual(sorted(os.listdir(home)), ['hello.esp.1'])
        self.assertTrue(os.path.exists(os.path.join(root, '.adopted', 'sys', 'user', 'pmpsi', 'hello.esp')))
        self.assertTrue(os.path.exists(os.path.join(root, '.deleted', 'sys', 'user', 'pmpsi', 'old.txt.4')))


class Purge(unittest.TestCase):
    def test_purge_two_sessions(self):
        # the file manipulator's purge (TM-401 PDF p11 (7)) in the home
        # directory: notes.txt 1-3 and login.com 2 on the disk, the held
        # login.com 1 under it; after purge only notes.txt.3 and
        # login.com.2 are left; on the host the purged disk versions move
        # to .deleted/ and the held login.com.1 is recorded in .removed, so
        # the next session (booting from login.com.2) has neither
        import simpos_tools as ST
        import fep_bridge as FB
        root = fresh_disk()
        home = os.path.join(root, 'sys', 'user', 'pmpsi')
        os.makedirs(home)
        for v in (1, 2, 3):
            with open(os.path.join(home, 'notes.txt.%d' % v), 'wb') as f:
                f.write(D.words(D.codes_from_text('notes %d' % v)))
        held = [p for p in FS.population() if p[0] == FS.ME + '>login.com'][0][2]
        with open(os.path.join(home, 'login.com.2'), 'wb') as f:
            f.write(D.words(held))
        with Attached(root, sources=False) as dsk:
            sess, stop, _ = run([('file', ST.menu('file')), ('purge', ST.command('purge', 'home'))])
            m = sess.m
            self.assertIsNone(lookup(m, FS.ME + '>notes.txt.1'), stop)
            self.assertIsNone(lookup(m, FS.ME + '>notes.txt.2'))
            self.assertIsNone(lookup(m, FS.ME + '>login.com.1'))
            self.assertEqual(text_of(m.get_slot(lookup(m, FS.ME + '>notes.txt'), 'contents')), 'notes 3')
            self.assertIn('Purged !', ST.pane_history(m, m.get_slot(
                m.get_slot(K.ClassRef('simpos##file_manipulator'), 'last'), 'text')))
        self.assertEqual(sorted(os.listdir(home)), ['login.com.2', 'notes.txt.3'])
        self.assertEqual(sorted(os.listdir(os.path.join(root, '.deleted', 'sys', 'user', 'pmpsi'))),
                         ['notes.txt.1', 'notes.txt.2'])
        with open(os.path.join(root, '.removed')) as f:
            self.assertEqual(f.read(), FS.ME + '>login.com.1\n')
        with Attached(root, sources=False):
            m = FB.PsiSide(max_steps=10 ** 9).m
            self.assertIsNone(lookup(m, FS.ME + '>login.com.1'))
            self.assertEqual(K.deref(m.get_slot(lookup(m, FS.ME + '>login.com'), 'version')), 2)
            self.assertIsNone(lookup(m, FS.ME + '>notes.txt.2'))
            sess, stop, _ = run([('file', ST.menu('file'))])
            self.assertEqual(fm_title(sess.m), 'file_manipulator_1', stop)
        # a file the disk itself holds at a removed PATH.VERSION is never
        # hidden by .removed (put back by the user: mounted)
        with open(os.path.join(home, 'login.com.1'), 'wb') as f:
            f.write(D.words(D.codes_from_text('mine')))
        with Attached(root, sources=False):
            m = FB.PsiSide(max_steps=10 ** 9).m
            self.assertEqual(text_of(m.get_slot(lookup(m, FS.ME + '>login.com.1'), 'contents')), 'mine')


if __name__ == '__main__':
    unittest.main()
