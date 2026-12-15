#!/usr/bin/env python3
"""Tests of SIMPOS's tools rebuilt 2026-12-10: the file manipulator and
the Librarian's user side, each started from the system menu and driven
as a user would (psi/simpos_tools.py; psi/readme/simpos_tools.md).  OURS.

    python3 -I psi/test_simpos_files.py      (about 40 s: two drives)

1. Files: the system menu's `file` item starts a manipulator titled
   file_manipulator_1 over the home directory; its command column and a
   file's pop-up are the printed ones (docs/simpos/printed/listings/
   file_manipulator_screens.txt: TM-134 p71's four commands, IPSJ 36239
   p7's eleven items in order); the listing is NAME.TYPE.VERSION in code
   order with the path first; chal> opens CHAL's directory; describe,
   word count, copy, rename, delete (yes), dump, to whiteboard (the
   pathname written, 2026-12-14), make answer the
   dialogue below in the message pane; the disk shows the effects; type
   opens a Pmacs window on the file holding its text; abort takes the
   manipulator's windows away.
2. Librarian: the Command pane's Execute catalogues the held CHAL package
   (its cont_inc.esp) through the held library_utility; Save writes the
   class's template file; Load reads it back and rebuilds the class;
   Classes and Info list the package.  `Input Class Name.` and the `@ `
   line are TM-134 p71's.  Since 2026-12-13: Check prints TM-181 p4's
   rows (source, template, file, object, the code lines), Uncompile turns
   the object's line to `   interpretive`, Predicates lists the class's
   predicates by kind, Delete (through the held command/2) takes
   solver_menu out of the library, the catalogue and Classes.

Injections, OBSERVED 2026-12-10 (tools/injections/simpos_tools.json,
run with tools/inject_run.py, which restores each by reversing the
patch; 13 caught, as documented):
  popup_rename_copy_swapped: dialogue, disk_effects, popup_is_printed
  command_column_no_make: command_column_is_printed
  listing_unsorted: abort_ends_it, dialogue, disk_effects, listing_order, popup_is_printed, type_opens_pmacs
  copy_not_entered: dialogue, disk_effects
  yes_refused: dialogue, disk_effects
  word_count_lines: dialogue
  abort_keeps_windows: abort_ends_it
  type_titled_pmacs: type_opens_pmacs
  transcript_line_left_open: dialogue
  template_not_saved: dialogue, save_wrote_template_and_load_read_it
  load_not_from_template: save_wrote_template_and_load_read_it
  classes_every_package: dialogue
  librarian_commands_unhooked: catalogued_with_objects, dialogue, question_is_printed, save_wrote_template_and_load_read_it
Added 2026-12-13 (Check, Uncompile, Delete, Predicates), OBSERVED, 6 caught:
  check_code_line_always_compiled: uncompile_makes_interpretive
  check_file_row_from_template: check_screen, uncompile_makes_interpretive
  uncompile_keeps_mark: uncompile_makes_interpretive
  delete_not_forgotten: delete
  delete_not_through_command: delete, dialogue
  predicates_locals_as_instance: predicates
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import simpos_tools as S  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402

SCREENS = os.path.join(HERE, '..', 'docs', 'simpos', 'printed', 'listings',
                       'file_manipulator_screens.txt')


def printed(group):
    """the lines after `% items: GROUP` up to the next comment line"""
    out, on = [], False
    with open(SCREENS) as f:
        text_ = f.read()
    for line in text_.split('\n'):
        line = line.rstrip('\n')
        if line.startswith('%'):
            on = line == '%% items: %s' % group
            continue
        if on:
            out.append(line)
    return out


def labels(term):
    """the item strings of a resolved items list [{Str, _, _, _} ...]"""
    return [s.text if hasattr(s, 'text') else FS.text_of(s.codes()) for s in
            (K.deref(K.deref(v).args[0]) for v in items(term))]


def items(t):
    out, t = [], K.deref(t)
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


def text(t):
    t = K.deref(t)
    return FS.text_of(t.codes())


FILES = {}
LIBRARIAN = {}


def files():
    if not FILES:
        sess, stop, frames = S.files_drive()
        m = sess.m
        F = m.get_slot(K.ClassRef('simpos##file_manipulator'), 'last')
        FILES.update(sess=sess, stop=stop, frames=frames, m=m, F=F,
                     lines=S.pane_history(m, m.get_slot(F, 'text')))
    return FILES


def librarian():
    if not LIBRARIAN:
        sess, stop, frames = S.librarian_drive()
        LIBRARIAN.update(sess=sess, stop=stop, frames=frames, m=sess.m,
                         lines=S.librarian_history(sess.m))
    return LIBRARIAN


FILES_DIALOGUE = [
    'meeting.cal.1',
    'Size     : 1794 bytes',
    'Creation : 20-May-93 00:00:00',
    'Owner    : pmpsi',
    'Lines : 28  Words : 46  Characters : 897',
    'meeting.cal.1 Copy to > meet2.cal',
    'Success !',
    'meet2.cal.1 Rename to > meet3.cal',
    'Renamed !',
    'Delete: meet3.cal.1 ? (yes/no) > yes',
    'Deleted !',
] + ['%04x: %s' % (16 * i, ' '.join(['2173'] * 8)) for i in range(8)] + [
    'Written to the whiteboard',
    'Directory Name > work',
    'Made !',
]


class Files(unittest.TestCase):
    def test_menu_starts_it(self):
        d = files()
        self.assertTrue(isinstance(d['F'], K.Instance), 'no file manipulator started')
        self.assertEqual(text(d['m'].get_slot(d['F'], 'title')), 'file_manipulator_1')

    def test_command_column_is_printed(self):
        d = files()
        cols = items(d['m'].get_slot(d['F'], 'columns'))
        # the four printed ones, then purge (2026-12-14, TM-401's purge,
        # RECONSTRUCTED-FROM-MANUAL: psi/readme/simpos_disk.md)
        self.assertEqual(labels(cols[1]), printed('commands') + ['purge'])

    def test_popup_is_printed(self):
        d = files()
        pop = K.deref(d['m'].get_slot(d['F'], 'popup'))
        self.assertEqual(labels(pop.args[1]), printed('popup'))
        self.assertEqual(text(pop.args[0]), 'NOTES.TXT.1')

    def test_listing_order(self):
        # the last listing is the home directory after make
        d = files()
        cols = items(d['m'].get_slot(d['F'], 'columns'))
        self.assertEqual(labels(cols[0]),
                         [FS.ME] + S.HOME_ROWS + ['work>'])
        self.assertEqual(S.HOME_ROWS[0], 'NOTES.TXT.1')
        rows = S.chal_rows()
        self.assertEqual(rows, sorted(rows, key=lambda s: [ord(c) for c in s]))
        self.assertIn('meeting.cal.1', rows)

    def test_dialogue(self):
        self.assertEqual(files()['lines'], FILES_DIALOGUE)

    def test_disk_effects(self):
        d = files()
        m = d['m']
        root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        chal = m.fs_lookup(root, S.CHAL_DIR, 0)
        names = [text(K.deref(e).args[0]) for e in items(m.get_slot(chal, 'entries'))]
        self.assertNotIn('meet2.cal', names)
        self.assertNotIn('meet3.cal', names)
        self.assertIn('meeting.cal', names)
        work = m.fs_lookup(root, FS.ME + '>work', 0)
        self.assertTrue(isinstance(work, K.Instance) and work.cid == 'simpos##directory')

    def test_to_whiteboard(self):
        # 2026-12-14: `to whiteboard` (IPSJ 36239 p7) writes the file's full
        # pathname, a string (INFERENCE, standin/file_manipulator.esp)
        d = files()
        m = d['m']
        wb = K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'whiteboard'))
        self.assertEqual(str(m.get_slot(wb, 'full')), 'yes')
        self.assertEqual(text(m.get_slot(wb, 'term')), FS.ME + '>chal>meeting.cal.1')

    def test_type_opens_pmacs(self):
        d = files()
        m = d['m']
        w = m.get_slot(K.ClassRef('simpos##file_type'), 'last')
        self.assertTrue(isinstance(w, K.Instance), 'type opened no window')
        self.assertEqual(text(m.get_slot(w, 'title')), FS.ME + '>NOTES.TXT.1')

    def test_abort_ends_it(self):
        # the manipulator's two windows drawn before abort, paper after;
        # the Pmacs window type opened stays (its own process)
        d = files()
        self.assertIn('has ended', str(d['stop']))
        before, after = d['frames']['12_make'], d['frames']['13_abort']
        for x, y in [(61, 120), (61, 700), (300, 81)]:      # frame edges
            self.assertTrue(ink(before, x, y), (x, y))
            self.assertFalse(ink(after, x, y), (x, y))
        self.assertTrue(ink(after, 561, 300))               # Pmacs's edge


def ink(rows, x, y, r=1):
    # a line through the (2r+1)-square sets at least 2r+1 of its dots; the
    # empty screen's stipple (one dot in 8 x 8, save_memory.esp clear/5,
    # interface_evidence.md F4) at most one, so more than one is ink
    paper = rows[700] >> (1279 - 1250) & 1
    return sum((rows[y + j] >> (1279 - x - i) & 1) != paper
               for i in range(-r, r + 1) for j in range(-r, r + 1)) > 1

CHAL_CLASSES = ['cal_start', 'pre', 'chal', 'cal', 'cal_op_menu', 'cal_window', 'cal_editor', 'buch',
                'b_buch', 'bool', 'alg', 'trans', 'long', 'solver', 'cal_pmacs_window',
                'cal_pmacs_editor', 'cal_pmacs', 'cal_file_menu', 'solver_menu']
RULE = '- - - - - - - -'
LIBRARIAN_DIALOGUE = (
    ['Command>', S.EXECUTE_LINE, 'Catalogging ">sys>user>pmpsi>chal>cont_inc.esp.1"...']
    + ['   ' + c for c in CHAL_CLASSES]
    + [RULE, 'Input Class Name.', '@ chal##cal_start', 'Saving chal##cal_start...', ' end.', RULE,
       'Input Class Name.', '@ chal##cal_start', 'Loading chal##cal_start...', RULE,
       'Package: chal'] + ['    ' + c for c in sorted(CHAL_CLASSES)] + [RULE])


class Librarian(unittest.TestCase):
    def test_dialogue(self):
        lines = librarian()['lines']
        self.assertEqual(lines[:len(LIBRARIAN_DIALOGUE)], LIBRARIAN_DIALOGUE)
        info = lines[len(LIBRARIAN_DIALOGUE):]
        self.assertEqual(info[0], 'Package: chal (19 classes)')
        self.assertEqual(info[-1], RULE)

    def test_question_is_printed(self):
        p = printed('librarian')
        self.assertEqual(p[1], 'Input Class Name.')
        self.assertTrue(p[2].startswith('@ '))
        lines = librarian()['lines']
        i = lines.index('Input Class Name.')
        self.assertTrue(lines[i + 1].startswith('@ '))

    def test_catalogued_with_objects(self):
        m = librarian()['m']
        cat = m.catalogue
        # solver_menu is taken away by the drive's Delete (2026-12-13)
        for c in CHAL_CLASSES:
            if c == 'solver_menu':
                continue
            self.assertTrue(cat['chal##' + c].get('object'), c)
            self.assertIn('chal##' + c, m.lib.templates)

    def test_save_wrote_template_and_load_read_it(self):
        m = librarian()['m']
        root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        d = m.fs_lookup(root, '>sys>library>chal>template', 0)
        self.assertIsNotNone(d, 'no template directory')
        names = [text(K.deref(e).args[0]) for e in items(m.get_slot(d, 'entries'))]
        self.assertIn('cal_start.template', names)
        e = m.catalogue['chal##cal_start']
        self.assertTrue(e.get('saved'))
        self.assertTrue(e.get('loaded_from'))


    # -- Check, Uncompile, Delete, Predicates (2026-12-13) ----------------

    def after(self, stage_line):
        """the lines after the first `@ <x>` following the Compile"""
        lines = librarian()['lines']
        i = lines.index('Compiled chal##cal_start.')
        return lines[i + 1:]

    def test_check_screen(self):
        rest = self.after(None)
        self.assertEqual(rest[:11], [
            'Input Class Name.', '@ chal##cal_start', 'chal##cal_start',
            'source   present', 'template present', '   interpretive', '  file   present',
            'object   present', '   compiled', RULE, 'Input Class Name.'])

    def test_uncompile_makes_interpretive(self):
        rest = self.after(None)
        self.assertEqual(rest[11:15], ['@ chal##cal_start', 'Uncompiling chal##cal_start ...',
                                       'Uncompiled chal##cal_start.', 'Input Class Name.'])
        # the Check after it: the object's code line
        self.assertEqual(rest[17:24], ['source   present', 'template present', '   interpretive',
                                       '  file   present', 'object   present', '   interpretive', RULE])
        self.assertFalse(librarian()['m'].catalogue['chal##cal_start'].get('compiled'))

    def test_predicates(self):
        rest = self.after(None)
        i = rest.index('PREDICATE')
        self.assertEqual(rest[i - 1:i + 7], ['@ chal##cal_start', 'PREDICATE', 'class:', '   goal/1',
                                             'instance:', '   goal/1', 'local:', RULE])

    def test_delete(self):
        m = librarian()['m']
        rest = self.after(None)
        i = rest.index('@ chal##solver_menu')
        self.assertEqual(rest[i:i + 8], [
            '@ chal##solver_menu', 'Deleting chal##solver_menu...', ' end.', RULE,
            'Input Class Name.', '@ chal##solver_menu', 'Class chal##solver_menu not catalogued.', RULE])
        self.assertNotIn('chal##solver_menu', m.lib.templates)
        self.assertNotIn('chal##solver_menu', m.catalogue)
        # Classes after it: the package without the class
        self.assertEqual(rest[i + 8:], ['Package: chal'] + ['    ' + c for c in sorted(CHAL_CLASSES)
                                                             if c != 'solver_menu'] + [RULE])


if __name__ == '__main__':
    unittest.main()
