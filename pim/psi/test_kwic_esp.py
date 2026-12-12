"""KWIC in ESP, the "yourei kensaku" (example sentence search) system,
version 2 (IFS No.47, natural-lang/simpos/kwic-esp-002.tar.Z, ICOT 1992) on
kl0 with the SIMPOS stand-ins: psi/kwic_esp.py, psi/readme/kwic_esp.md.

The routes (HELD: doc/INSTALL (4)-(5); the manual kwman.tex §2.1-2.2):
  start  the system menu, KWIC (its top menu "KWIC system_N", §2.1.1 Fig.
         fiKwSysRoot), 終了 (§2.1.2): the KWIC process ends;
  sheet  INSTALL (4) in the SIMPOS shell (`alias dtc yourei_v2##
         dbDeclTableCompiler.`, `dtc +s { ltbroot:source>kwic>standard.
         decl.`: the declaration table db29s##declaration_table compiled,
         catalogued and saved, the shell back at `$`), then KWIC and the
         keyword sheet (§2.2.1.1): the stop is FINDING, the word dictionary
         db29s##dic is not catalogued, because INSTALL (5) dbm cannot run
         (dbD_Maker's goal/5 is refused at compile: the machine built-ins
         new_atom/1 and value/2 have no witnessed opcode; test_dbm_refused).

Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).  The archive is read in memory; without it the tests are
skipped.

Injections, OBSERVED 2026-12-12 (tools/injections/kwic_esp.json, all
caught as documented; 8, re-run at the F6 tenth milestone: qualified_terms_off
removed, as the reader gives the term (kl0_f6_tenth.json qualified_atom
replaces it); test_dbm_stop, whose route runs dtc first, joins the dtc sets):
  bank_inserts_dropped: test_compile, test_dbm_refused, test_dbm_stop, test_dtc, test_inserted_locals, test_sheet_stop, test_start_route
  anonymous_not_shared: test_dbm_stop, test_dtc, test_shared_anonymous, test_sheet_stop
  term_class_cells_kept: test_dbm_stop, test_dtc, test_sheet_stop
  set_package_rewrite_off: test_dbm_stop, test_dtc, test_sheet_stop
  decl_package_not_made: test_dbm_stop, test_dtc, test_sheet_stop
  dic_missing_silent: test_sheet_stop
  time_present_missing: test_dbm_stop, test_dtc, test_sheet_stop
  options_dropped: test_dtc, test_sheet_stop
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

LIMIT = 300      # s for a session (a few s measured, 2026-12-12)
_RUN = {}


def have_archive():
    try:
        import kwic_esp
        kwic_esp.archive()
        return True
    except Exception:
        return False


def session(route):
    """(stop, report) of the route, run once in a child process"""
    if route not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'kwic_esp.py'), 'run', '--route', route,
                '--report']
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN[route] = ('timeout', {})
            return _RUN[route]
        stop, rep = None, {}
        for line in p.stdout.splitlines():
            if line.startswith('stop: '):
                stop = line[6:]
            elif line.startswith('report: '):
                rep = json.loads(line[8:])
        _RUN[route] = (stop, rep)
    return _RUN[route]


def shell_text(rep):
    ws = rep.get('texts', {}).get('shell_window', [])
    return ws[0][1] if ws else ''


_COMPILED = {}


def compiled():
    if not _COMPILED:
        import kwic_esp
        ts, rep = kwic_esp.compile_package()
        _COMPILED['ts'], _COMPILED['rep'] = ts, rep
    return _COMPILED['ts'], _COMPILED['rep']


@unittest.skipUnless(have_archive(), 'the KWIC archive is not on disk')
class Install(unittest.TestCase):
    def test_compile(self):
        # MEASURED 2026-12-12: 109 classes in 31 files (two defined twice,
        # the later kept, as the librarian's catalogue does), 107 held
        # classes compiled (+2 OURS), 1 dropped, 0 failed, 205 predicates
        # refused (each listed by `kwic_esp.py compile`); 160 since the F6
        # tenth milestone gave espc new_atom/1 (blt 18) and value/2 (blt 12)
        # (KWIC question 4, OBSERVED 2026-12-12)
        ts, rep = compiled()
        self.assertEqual((rep['classes'], rep['dups'], len(ts) - len(rep['ours']),
                          len(rep['dropped']), len(rep['failed']), len(rep['refused'])),
                         (109, 2, 107, 1, 0, 160))

    def test_inserted_locals(self):
        # the macro banks' `:- inserta(l, (...))` predicates are compiled
        # into each class that names the bank (espc inserted_clauses):
        # dtCompiler's 'CHECK_OPTIONS'/4 from v2_tool.mac
        ts, _ = compiled()
        t = [t for t in ts if t.id == 'yourei_v2##dbDeclTableCompiler'][0]
        self.assertIn(('CHECK_OPTIONS', 4), {(p.name, p.arity) for p in t.locals})

    def test_dbm_refused(self):
        # INSTALL (5)'s dbD_Maker: its goal/5 called locals refused for the
        # built-ins new_atom/1 and value/2 until the F6 tenth milestone
        # (KWIC question 4: blt 18 and blt 12 in espc); now no predicate of
        # dbD_Maker is refused (OBSERVED 2026-12-12).  INSTALL (5) itself
        # is not run here (psi/readme/kwic_esp.md)
        _, rep = compiled()
        mine = [r for r in rep['refused'] if r[0] == 'yourei_v2##dbD_Maker']
        self.assertEqual(mine, [])
        why = ' '.join(str(r[2]) + ' ' + str(r[3]) for r in rep['refused'])
        self.assertNotIn('built-in new_atom/1', why)
        self.assertNotIn('built-in value/2', why)

    def test_rewrites_found_once(self):
        import kwic_esp
        for member, subs in kwic_esp.REWRITES.items():
            held = kwic_esp.text(member)
            for old, _new, _why in subs:
                self.assertEqual(held.count(old), 1, (member, _why))


@unittest.skipUnless(have_archive(), 'the KWIC archive is not on disk')
class Session(unittest.TestCase):
    def test_start_route(self):
        stop, rep = session('start')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(rep['stages'], ['menu', 'top', 'exit'])
        # OBSERVED 2026-12-12 (docs/simpos/screens/kwic_esp_1-3): the
        # system menu with KWIC, the top menu "KWIC system_6" (five
        # items), the screen after 終了
        self.assertEqual(rep['dots'], {'menu': 124193, 'top': 118281, 'exit': 118174})

    def test_dtc(self):
        stop, rep = session('sheet')
        t = shell_text(rep)
        for frag in ('$ alias dtc yourei_v2##dbDeclTableCompiler.\n',
                     '$ dtc +s { ltbroot:source>kwic>standard.decl.\n',
                     'grammatical_declaration_table compiler version 2.0',
                     '06-Dec-90',
                     '% read grammatical_declaration\n% parse features\n'
                     '% design outline of tag 1\n% bit size is 70\n'
                     '% design outline of tag 2\n% arrange bit_pattern of tag\n'
                     '% generate kyouki_table\n% put compiled source_file\n'
                     '% catalogue&save&output compiled source_file\n'
                     '   declaration_table\nSaving declaration_table...\n end.\n'
                     '% making time = 00:00:00\n$'):
            self.assertIn(frag, t)
        self.assertEqual(rep['catalogue'], ['db29s##declaration_table'])

    def test_sheet_stop(self):
        stop, rep = session('sheet')
        self.assertEqual(stop, 'simpos: library: class db29s##dic is not catalogued')
        self.assertEqual(rep['stages'], ['menu', 'shell', 'alias_dtc', 'dtc', 'menu2', 'top', 'sheet'])
        self.assertEqual(rep['where'][:3], ['yourei_v2##fncFunction @231', 'yourei_v2##fncFunction @215',
                                            'yourei_v2##dbSearch_F @168'])
        # OBSERVED 2026-12-12 (docs/simpos/screens/kwic_esp_4-7): the
        # shell, dtc's report, the top menu again (KWIC system_8), the
        # sheet's "making the window" window
        self.assertEqual(rep['dots'], {'menu': 124193, 'shell': 118443, 'alias_dtc': 119826,
                                       'dtc': 131461, 'menu2': 137480, 'top': 131572,
                                       'sheet': 121111})

    def test_dbm_stop(self):
        # INSTALL (5) `dbm` since the F6 tenth milestone (espc new_atom/1
        # and value/2): dbD_Maker's goal/1 runs, and stops at the first
        # SIMPOS method the stand-in lacks, before any value/2 (which
        # would refuse) is reached (OBSERVED 2026-12-12)
        stop, rep = session('dbm')
        self.assertEqual(stop, 'simpos: send simpos##directory:retrieve_with_wildcard/3 (not in the stand-in)')
        self.assertEqual(rep['where'][:1], ['yourei_v2##dbD_Maker @499'])


@unittest.skipUnless(have_archive(), 'the KWIC archive is not on disk')
class Units(unittest.TestCase):
    def test_reader_kanji_after_operator(self):
        # esp_reader: a symbol atom stops before a two-byte cell, so
        # `#<494a>` is `#` then the atom (standard.decl's `#品詞/...`)
        import esp_reader
        import kl0 as K
        terms, err = esp_reader.read_terms(K, 'a(#<494a><3b6c>/b, c::<4c3e><3b6c>).',
                                           pool=[('::', 'xfy', 500)], upto_error=True)
        self.assertIsNone(err)
        self.assertEqual(len(terms), 1)

    def test_shared_anonymous(self):
        # espc: `_` passed to a macro variable used twice in the expansion
        # is one variable; used once, it stays `_`
        import espc
        b = {'X': ['var', '_', 1]}
        exp = ['cmp', 'f', [['var', 'X', 1], ['var', 'X', 1]], 1]
        out = espc.shared_anonymous(dict(b), exp)
        self.assertNotEqual(out['X'][1], '_')
        once = ['cmp', 'f', [['var', 'X', 1]], 1]
        self.assertEqual(espc.shared_anonymous(dict(b), once)['X'][1], '_')

    def test_cells_as_chars(self):
        import librarian_simpos as LS
        self.assertEqual(LS.cells_as_chars('f(<3b6c>)'), 'f(詞)')


if __name__ == '__main__':
    unittest.main()
