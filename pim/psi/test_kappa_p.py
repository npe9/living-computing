#!/usr/bin/env python3
"""Kappa-P (IFS No.13; psi/kappa_p.py): its ESP half replayed against the
packets of the live run (psi/app_tapes/kappa_p.json.gz, PIMOS on ref/native),
and what PIMOS showed against what the archive's documents print.  About
15 s; no checkpoint needed.

    python3 psi/test_kappa_p.py

The printed answers are read from the archive (doc/manipulator.doc 3.1-3.2,
doc/reporting.doc 3), none is kept here but the short fields named below.
"""
import os
import re
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kappa_p as G  # noqa: E402

PAGE = 4096


class Session(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = G.APP
        cls.res, cls.psi, cls.left, cls.tape = cls.app.replay(os.path.join(HERE, 'app_tapes', 'kappa_p.json.gz'))
        cls.window = cls.psi.pimos_window()
        # {file name: its bytes}, the database as it is on SIMPOS at the end
        import kanji_font as KF
        import kl0 as K
        d = cls.psi.m.get_slot(K.ClassRef('simpos##directory'), 'root')
        for part in ('sys', 'kappaP'):
            d = dict(KF._entries(cls.psi.m, d))[part]
        cls.files = {n: bytes(cls.psi.m.kappa_files[f.serial]['bytes'])
                     for n, f in KF._entries(cls.psi.m, d)}

    def test_session_to_its_end(self):
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.res['screen'], self.tape['result']['screen'])
        self.assertEqual(self.tape['result']['not_typed'], [])
        self.assertEqual(self.app.screens_differ(self.psi), [])
        self.assertTrue(self.window.rstrip().endswith('Shell>>'))

    def test_what_the_manipulator_answers(self):
        """manipulator.doc 3.1 and 3.2: `?` and `state` as printed, the
        LDBMS's name ours"""
        doc = G.held_doc('manipulator.doc')
        cut = doc[doc.index('mop>?[Return]'):doc.index('3.3 ')]
        said = [' '.join(x.split()) for x in cut.split('\n')]
        of = [said[i + 1:i + 3] for i, x in enumerate(said) if x in ('mop>?[Return]', 'mop>state_all[Return]')]
        self.assertEqual(len(of), 2)
        for answer in of:
            text = '\n'.join(answer).replace('LDBMS1', G.LDBMS)
            self.assertIn('mop>%s\n' % text, self.window)
        # after `shutdown` the same question, 3.1's other word; and up again
        self.assertEqual(re.findall(r'\*\* system message \*\*\n(.*)\n', self.window),
                         ['running', '{"LDBMS000",running}', 'running', 'shutdown'])

    def test_the_reports_as_printed(self):
        """reporting.doc's three examples field by field: which are as
        printed, and which differ (readme/kappa_p.md says why each does)"""
        got = G.compare(self.window)
        same, differ, p, q = got['database']
        self.assertEqual((sorted(differ), p, q), (
            ['control file', 'create date', 'index file', 'page size', 'record file', 'time'], [], []))
        self.assertIn('rec_log_file', same)
        self.assertIn('overflow file', same)
        same, differ, p, q = got['table_list']
        self.assertEqual(([k for k in differ if k.startswith('row')], p, q),
                         (['row CommandLog', 'row srv_tbl1', 'row test1', 'row test2', 'row test3'], [], []))
        self.assertEqual(differ['table count'], ('5 (7)', '5 (5)'))
        same, differ, p, q = got['table']
        self.assertEqual((p, q), (['RCT row 2'], []))
        for k in ('table mode', 'ATC rid count', 'ATC max rid', 'ATC att count', 'XCT new extent size',
                  'XCT total size of extent', 'RCT new extent size', 'RCT total size of extent', 'OCT row 1',
                  'OCT free size of extent', 'XRT internal schema'):
            self.assertIn(k, same)
        self.assertEqual(sorted(differ), sorted([
            'owner name', 'create date', 'time', 'last access date', 'max attribute id', 'tbd lpn', 'ATC atc lpn',
            'XCT xct lpn', 'XCT last page lpn', 'XCT row 1', 'XCT free size of extent', 'RCT rct lpn',
            'RCT last page lpn', 'RCT last page free space', 'RCT row 1', 'RCT count of extent',
            'RCT free size of extent', 'OCT oct lpn', 'OCT obt lpn', 'XRT xrt lpn', 'XRT entry count',
            'XRT row attr1']))
        # the index of attr1: 300 kinds of value, 300 values, as printed
        self.assertEqual([v.split()[-2:] for v in differ['XRT row attr1']], [['300', '300']] * 2)

    def test_records_read_back(self):
        """by index, in order, and by index again after shutdown/running"""
        r = [x[:-1] for x in G.records().decode().split('\n')]
        shown = [x[:-1] for x in re.findall(r'\{"a\d+",\[.*\]\}\.', self.window)]
        self.assertEqual(shown, [r[6], r[0], r[1], r[2], r[299]])

    def test_the_files(self):
        """the database on SIMPOS: 1000 pages each (reporting.doc's
        example), the log its regions and three pages (dbimng.kl1), and
        every record in the record area, in as many pages as the report
        says are used"""
        self.assertEqual({n: len(b) // PAGE for n, b in self.files.items()},
                         {'CA000': 1000, 'IA000': 1000, 'RA000': 1000, 'OA000': 1000, 'RL000': 375 * 4 + 3})
        ra = self.files['RA000']
        words = struct.unpack('>%dH' % (len(ra) // 2), ra)
        text = ''.join(chr(w - 0x2300) if 0x2300 < w < 0x237f else '-' if w == 0x215d else ' ' for w in words)
        found = {m.group(): m.start() // (PAGE // 2) for m in re.finditer(r'value\d{3}-\d', text)}
        self.assertEqual(set(found), {'value%03d-%d' % (i, k) for i in range(1, 301) for k in range(1, 7)})
        first, last = [int(x) - (2 << 28) for x in (
            re.search(r'RCT LPN[\s\S]*?\n +1 +(\d+) +20\n', self.window).group(1),
            re.search(r'RCT LPN[\s\S]*?Last page LPN +: (\d+)', self.window).group(1))]
        self.assertEqual((min(found.values()), max(found.values())), (first, last))

    def test_the_files_a_user_writes(self):
        """the start-up file has the names reporting.doc prints, one LDBMS"""
        text = self.app.served_ours['startup.'].decode('latin-1')
        log = dict(G.report(G.held_doc('reporting.doc'), 'database'))['rec_log_file']
        self.assertEqual(re.findall(r'recovery_file\("(.*)"\)', text), [log])
        self.assertEqual(re.findall(r'^ldbms\("(.*)"\)', text, re.M), [G.LDBMS])
        self.assertTrue(text.rstrip().endswith('end.'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
