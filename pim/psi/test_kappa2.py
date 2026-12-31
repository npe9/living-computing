#!/usr/bin/env python3
"""Kappa-II (IFS No.12, the nested relational database management system,
ICOT 1992) on kl0 with the SIMPOS stand-ins: psi/kappa2.py,
docs/apps_plan.md §4, psi/readme/kappa2.md.

The session is the held manual's (kappa2.doc.ps), from SIMPOS's login: a
logical volume, the four files, the database, RUNNING, the manual's schema
gene, its two records loaded and read back, its Table A searched, a user,
a report, SHUTDOWN, TERMINATE.  What the manual prints as a result is
compared (RUNS-MATCHES): Table A's Case 1 and Case 2 (6.2.1 (b)) and the
records of 5.3.2, each read from the archive or typed from its figure.

Since 2026-12-27 also the rest of section 6 (kappa2_example.esp), section 9's
utilities (BACKUP, LOAD/UNLOAD, INDEX MAINTENANCE, DATABASE CHECKER) and a
card sheet of the NF2 table interface.

Injections, OBSERVED (2026-12-27, 13/13 caught, the whole table; spec with
each set tools/injections/kappa2.json, python3 tools/inject_run.py
tools/injections/kappa2.json).  A command that goes wrong leaves its error
window up, so what comes after it in the session fails too; named first is
the test of the fault itself:
  retyped_part_low_half_first: a part of a page reread as 32-bit elements
    low half first -> all 17 Session tests
  vector_part_copied: a subvector of a heap vector a copy, not its cells ->
    all 17 Session tests
  disk_write_lost: a page written to the disk model as zeros -> all 17
    Session tests
  short_source_refused: a short string copied into a page refused -> all
    17 Session tests
  empty_string_kept: the loader's `"" => nil' not done ->
    test_records_read_back only
  condition_without_braces: Case 2's condition as the manual's line has it
    -> test_table_a_cases and the 12 after it
  tree_drops_last_pair: the 2-3 tree's put_contents/4 without its last pair
    -> test_search_conditions (`or' over two repeating groups) and the 11
    after it.  Not caught before 2026-12-27
  hash_index_copies_nothing: hash_index put_contents_with_key/2 puts no
    pairs -> test_roll_back (the tap is gone: not_created_tap) and the 10
    after it.  Not caught before 2026-12-27
  class_not_told_of_the_end: no cut_off when a program ends ->
    test_backup_and_restore (BACK UP ALREADY CREATED) and the 7 after it
  file_place_not_moved: binary_file_tap write/2 stays at its place ->
    test_backup_and_restore and the 7 after it
  on_off_not_turned: an item of a scrolling on/off menu clicked, its status
    kept -> test_unload_and_load (nothing to unload), and
    test_backup_and_restore, test_create_index, whose results are printed
    after it, and 5 more
  select_notice_at_once: the select notice sent inside select_window/2 ->
    test_nf2, test_report, test_shutdown, test_runs_to_terminate
  report_not_scrolled: a window's text drawn from its first row ->
    test_database_checker only
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kappa2  # noqa: E402
import kappa2_manual  # noqa: E402

LIMIT = 900      # s; the session takes about 140 s alone (2026-12-27)
_RUN = []


def session():
    """kappa2.report() of the whole session, run once in a child process
    killed after LIMIT s"""
    if not _RUN:
        try:
            p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'kappa2.py'), 'report'],
                               capture_output=True, text=True, timeout=LIMIT)
            _RUN.append(json.loads(p.stdout) if p.returncode == 0 else
                        {'stop': 'crashed: ' + p.stderr[-800:], 'stages': [], 'texts': {}, 'drawn': {}, 'io': {}})
        except subprocess.TimeoutExpired:
            _RUN.append({'stop': 'timeout after %d s' % LIMIT, 'stages': [], 'texts': {}, 'drawn': {}, 'io': {}})
    return _RUN[0]


def shown(stage, cls=None):
    """the text of the windows at the end of STAGE"""
    r = session()
    if stage not in r['texts']:
        raise AssertionError('stage %s not reached: %s' % (stage, r['stop']))
    return '\n'.join(t for c, t in r['texts'][stage] if cls in (None, c))


def term(text):
    """the value list TEXT as a Python value; `nil([..])' is putf \\q's
    writing of {nil,[..]}"""
    import esp_reader
    import kl0 as K

    def value(t):
        t = K.deref(t)
        if isinstance(t, K.Vec):
            return tuple(value(a) for a in t.args)
        if isinstance(t, K.Cons) or t == K.NIL:
            out = []
            while isinstance(t, K.Cons):
                out.append(value(t.args[0]))
                t = K.deref(t.args[1])
            return out
        if isinstance(t, K.Str):
            return 'string ' + t.text.replace('<000a>', '\n')
        return t.name if isinstance(t, K.Atom) else t
    return [value(t) for t in esp_reader.read_terms(K, text)]


def nulls(t):
    """"" is nil: LDTPR.SHELL's macro bank, `"" => nil' (HELD)"""
    if isinstance(t, (tuple, list)):
        return type(t)(nulls(x) for x in t)
    return 'nil' if t == 'string ' else t


class Package(unittest.TestCase):
    def test_compile(self):
        # the files the held CATALOG.COMs name; 11 classes from kappa.ptf
        # (HELD-COMPILED), one with two slot values not constant; 11 -> 8
        # when espc compiled on_backtrack/2 (deep sweep follow-up,
        # 2026-12-29): kappaLUU_as_kappa_interface, kappa_delete_record_tool
        # and kappaUPT_ACC_KP now come from their source, and the session
        # tests below pass on them
        ts, rep = kappa2.compile_package()
        self.assertEqual((len(rep['files']), len(ts), len(rep['held']), sorted(rep['lost'])),
                         (649, 770, 8, ['kappaLUU_SIMPOS_MT_interface']))
        self.assertEqual(rep['held']['kappaPCM_unnest'],
                         ['its head is not read (kappa2/kernel/pcm/PCPUNNEST.ESP)'])

    def test_manual(self):
        # the examples read from the typeset manual
        self.assertEqual(kappa2_manual.schema()[:2], ['gene(primitive,', '    article_id( type(integer) ),'])
        self.assertEqual(len(kappa2_manual.schema()), 40)
        self.assertEqual(len([s for s in kappa2_manual.records() if s.strip() == '}']), 2)
        self.assertIn('    max_size(10000),     %  maximum page the usercan  use', kappa2_manual.user_definition())

    def test_example(self):
        # the manual's class of 6.6 compiles as typed
        self.assertEqual([t.id for t in kappa2.example()], ['kappa##access_kappa', 'kappa##table_a_example',
                                                             'kappa##primitive_example', 'kappa##maintained_example'])


class Session(unittest.TestCase):
    def test_runs_to_terminate(self):
        r = session()
        self.assertEqual(r['stages'][-1:], ['terminate_ok'], r['stop'])
        self.assertIn('has ended', r['stop'])           # TERMINATE ends the kernel

    def test_table_a_cases(self):
        # RUNS-MATCHES: manual 6.2.1 (b)'s figure, `? - Attr21 =
        # Value21-12': Case 1 the group found, Case 2 the whole record
        text = shown('table_a', 'simpos##shell_window')
        case1, case2 = text[text.index('Case 1'):].split('Case 2')
        self.assertEqual(term(case1[len('Case 1'):]),
                         [('Value1-1', [('Value21-12', ['Value22-121', 'Value22-122'])])])
        self.assertEqual(term(case2[:case2.index('$')]),
                         [('Value1-1', [('Value21-11', ['Value22-111', 'Value22-112']),
                                        ('Value21-12', ['Value22-121', 'Value22-122']),
                                        ('Value21-13', ['Value22-131'])])])

    # the rest of the manual's section 6, kappa2_example.esp's class
    # primitive_example: each part printed under its name
    def primitives(self, name, until):
        text = shown('primitives', 'simpos##shell_window')
        text = text[text.index('\nor\n'):]
        return text[text.index('\n%s\n' % name) + len(name) + 2:text.index('\n%s\n' % until) + 1].splitlines()

    def test_search_conditions(self):
        # 6.2.1 (a), 6.2.2.  `or' over two repeating groups: article 1 has
        # the accession, so all three of its org_level; article 2 has only
        # the org_level, so all of its accessions.  Their order in 1 is the
        # held kappaPCM_unnest's (L_22: a combination found again goes last)
        self.assertEqual(self.primitives('or', 'and'), [
            '2', '{1,["M10631"],[" ss-DNA nonenveloped viruses"," Microviridae","Viridae"]}',
            '{2,["X00774"],["Viridae"]}', 'end'])
        self.assertEqual(self.primitives('and', 'initial'), ['1', '{1,["M10631"],["Viridae"]}', 'end'])
        self.assertEqual(self.primitives('initial', 'search_data'), ['2', '{1,"AL3CSA"}', '{2,"AL3J"}', 'end'])
        self.assertEqual(self.primitives('search_data', 'roll_back'), ['1', '{2,"AL3J",261}', 'end'])

    def test_roll_back(self):
        # 6.1.2: the record added is gone; the tap of the transaction before
        # is still there and goes on to the second record
        self.assertEqual(self.primitives('roll_back', 'la'), [
            "{'Value1-1'}", "{'Value1-1'}", "{'Value1-2'}", "{'Value1-3'}", 'end',
            "{'Value1-2'}", "{'Value1-1'}", "{'Value1-2'}", 'end'])

    def test_taps(self):
        # 6.3.2, 6.3.4, 6.4.2: a temporary reading does not move the tap
        one, two = '{1,"AL3CSA"}', '{2,"AL3J"}'
        self.assertEqual(self.primitives('la', 'ld'), [one, two, 'end'])
        self.assertEqual(self.primitives('ld', 'reset_tap la'), [two, one, 'end'])
        self.assertEqual(self.primitives('reset_tap la', 'reset_tap _'), [two, 'end'])
        self.assertEqual(self.primitives('reset_tap _', 'temporary'), [two, 'end'])
        self.assertEqual(self.primitives('temporary', 'replace_record'), ['{1}', '{["M10631"],26}', one, '{2}'])

    def test_replace_and_delete(self):
        # 6.5: the attribute of the tap replaced, the rest of the record
        # kept; the first record deleted
        replaced = "{'Value1-9'(['Value21-21'(['Value22-211','Value22-212'])])}"
        got = self.primitives('replace_record', 'delete_record')
        self.assertEqual((got[0], got[2:]), ("{'Value1-2'}", [replaced, "{'Value1-3'([])}", 'end']))
        self.assertEqual(self.primitives('delete_record', 'closed'), [replaced, "{'Value1-3'([])}", 'end'])

    def maintained(self):
        text = shown('maintained', 'simpos##shell_window')
        return text[text.index('\nrestored\n'):].split('\n')

    def test_backup_and_restore(self):
        # 9.1.1: Table A saved in a SIMPOS file, changed (primitives), then
        # restored: the two records as they were
        self.assertIn('Table A saved', shown('backup_saved'))
        self.assertIn('Table A.bck', shown('backup_saved'))
        got = self.maintained()
        self.assertEqual(got[2:5], [
            "{'Value1-1'(['Value21-11'(['Value22-111','Value22-112']),'Value21-12'(['Value22-121','Value22-122']),"
            "'Value21-13'(['Value22-131'])])}",
            "{'Value1-2'(['Value21-21'(['Value22-211','Value22-212'])])}", 'end'])

    def test_create_index(self):
        # 9: search_index on the attribute given an index just before (it
        # refuses one without: request_attribute_is_not_index, OBSERVED)
        self.assertIn('Create index success !', shown('index_made'))
        got = self.maintained()
        self.assertEqual(got[got.index('index') + 1:][:3], ['{2,261}', 'end', 'maintained'])

    def test_unload_and_load(self):
        # 9: gene unloaded into gene.luu and loaded as gene2: the records of
        # 5.3.2 again
        self.assertIn('All table unloaded !', shown('luu_unloaded'))
        text = shown('unloading_gene2', 'simpos##shell_window')
        text = text[text.index('\nmaintained\n'):]
        got = term(text[text.index('{1,'):text.rindex('$')])
        import kappa2_manual as M
        want = term('\n'.join(s + ' .' if s.strip() == '}' else s for s in M.records()))
        self.assertEqual(nulls(got), nulls(want))

    def test_database_checker(self):
        # 9 "Diagnosis of database structure": the held checker finds no
        # fault in the pages as our disk, hash and tree left them
        text = shown('checked_control')
        self.assertEqual((text.count('SUCCESS'), text.count('ERROR')), (12, 0))
        text = shown('checked_gene2')
        self.assertEqual((text.count('Index & record matching check SUCCESS'), text.count('ERROR')), (2, 0))
        self.assertEqual(session()['drawn']['checked_gene2'], ['check m gene2 name'])      # scrolled

    def test_nf2(self):
        # NF2 TABLE USER INTERFACE: a card of Table A's first record, NEXT
        drawn = session()['drawn']
        self.assertEqual(drawn.get('nf2_sheet'), ['Value1-1', 'Value21-11', 'Value22-11'])
        self.assertEqual(drawn.get('nf2_next'), ['Value1-2', 'Value21-21', 'Value22-21'])

    def test_records_read_back(self):
        # RUNS-MATCHES: the two records of 5.3.2, loaded, then written by
        # the held unloading utility
        text = shown('unloading', 'simpos##shell_window')
        got = term(text[text.index('{1,'):text.rindex('$')])
        want = term('\n'.join(s + ' .' if s.strip() == '}' else s for s in kappa2_manual.records()))
        self.assertEqual(len(want), 2)
        self.assertEqual(got, nulls(want))

    def test_table_list(self):
        text = shown('table_list')
        self.assertIn('> gene / kappa / 11111 / 20-May-93 / No / 0', text)
        self.assertIn('> schema_table / kappa / 10010 / 20-May-93 / No / 6', text)
        self.assertIn('Execute success !', text)

    def test_schema_read_back(self):
        # gene as stored: the attributes of 5.1.3 in order, the defaults
        # filled in (gene and article_id are scrolled off the top)
        import re
        text = shown('schema_shown')
        names = [m.group(1) for m in re.finditer(r'(\w+)\(type\(', text)]
        want = [a for a in re.findall(r'^ *(\w+)', '\n'.join(kappa2_manual.schema()), re.M)]
        groups = {'gene', 'locus', 'date', 'segment', 'source', 'organism', 'refblock', 'base_count',
                  'sequence', 'block', 'accession', 'key_words', 'org_level'}
        self.assertEqual([n for n in names if n not in groups],
                         [n for n in want if n not in groups and n != 'article_id'])
        self.assertIn('key_words(list,type(string),unique(no),access(index),value(nil))', text)
        self.assertIn('queue(type(integer),unique(no),access(no),value(nil))', text)

    def test_user(self):
        # 8.8: accepted at 1000 pages (at the sample's 10000 the kernel
        # answers max_user_area_size_over_than_db_size, OBSERVED)
        self.assertIn('Execute success !', shown('user_def'))

    def test_report(self):
        text = shown('report')
        for line in ('Database name           :          kappadb', 'Database size           :   2000',
                     'Index area size         : 600', 'Record area size        : 1000',
                     'Temporary area size     : 200', '... report end !'):
            self.assertIn(line, text)

    def test_report_printed(self):
        # PRINT in the report's menu (held REPPROCESS.ESP:337-365), through
        # the printer's spooler (psi/readme/spooler.md): the page's lines
        # are the window's
        (job,) = session()['printed']
        self.assertEqual(job[0], 'format_printer.1')
        (page,) = job[1]
        window = shown('report').split('... report end !')[0]
        self.assertIn('Database name           :          kappadb', page)
        self.assertEqual(len(page), 20)
        self.assertEqual([ln for ln in page if ln.rstrip() not in window], [])
        self.assertIn('... print end !', shown('report_format'))

    def test_shutdown(self):
        # RUNNING names the database file, the shutdown state does not
        self.assertIn('DB_file : database.kappa', shown('running_success'))
        self.assertNotIn('DB_file', shown('shutdown_success'))
        io = session()['io']
        self.assertGreater(min(io['read'], io['write']), 100)       # the pages go to the disk model


if __name__ == '__main__':
    unittest.main()
