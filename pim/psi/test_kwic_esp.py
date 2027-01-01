"""KWIC in ESP, the "yourei kensaku" (example sentence search) system,
version 2 (IFS No.47, natural-lang/simpos/kwic-esp-002.tar.Z, ICOT 1992) on
kl0 with the SIMPOS stand-ins: psi/kwic_esp.py, psi/readme/kwic_esp.md.

The routes (HELD: doc/INSTALL (4)-(5); the manual kwman.tex §2.1-2.2):
  start  the system menu, KWIC (its top menu "KWIC system_N", §2.1.1 Fig.
         fiKwSysRoot), 終了 (§2.1.2): the KWIC process ends;
  sheet_exit  INSTALL (4) in the SIMPOS shell (`alias dtc yourei_v2##
         dbDeclTableCompiler.`, `dtc +s { ltbroot:source>kwic>standard.
         decl.`: the declaration table db29s##declaration_table compiled,
         catalogued and saved, the shell back at `$`); INSTALL (5) (`alias
         dbm yourei_v2##dbD_Maker.`, `dbm overwrite +s &source ltbroot:
         source>kwic>*.cil &def_jukugo ltbroot:source>kwic>idiom.`: the
         word dictionary db29s##dic and its indexes made from the held
         5G.cil and db/idiom, catalogued and saved, through the OURS
         built-ins new_atom/1, value/2 and apply/2 behind
         kwic_esp.OURS_BUILTINS); then KWIC, the keyword sheet (§2.2.1.1,
         Fig. fiKwInSheet: 出典, key#, #1, WILD CARD, #2, コマンド), its
         コマンド (§2.2.1.2, fiKwInSheetCom) and キーワード入力・検索を
         終了する: the sheet's process ends, the top menu stays.
With OURS_BUILTINS off, dbD_Maker's goal/5 is refused at compile (the
machine built-ins new_atom/1 and value/2 have no witnessed opcode;
test_builtins_off).

Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).  The archive is read in memory; without it the tests are
skipped.

Injections, OBSERVED 2026-12-12, second round (tools/injections/kwic_esp.json,
all 15 caught as documented (16 until F6's tenth milestone removed
qualified_terms_off with the driver's conversion); dic_missing_silent dropped: db29s##dic is
catalogued now, so that path runs on no route):
  bank_inserts_dropped: test_builtins_off, test_compile, test_dbm, test_dtc, test_inserted_locals, test_sheet, test_start_route
  anonymous_not_shared: test_dbm, test_dtc, test_shared_anonymous, test_sheet
  term_class_cells_kept: test_dbm, test_dtc, test_sheet
  set_package_rewrite_off: test_dbm, test_dtc, test_sheet
  decl_package_not_made: test_dbm, test_dtc, test_sheet
  time_present_missing: test_dbm, test_dtc, test_sheet
  options_dropped: test_dbm, test_dtc, test_sheet
  ours_builtins_off: test_compile, test_dbm, test_sheet
  idiom_tabs_placed: test_idiom_tabs_kept
  dic_package_rewrite_off: test_dbm, test_sheet
  prefix_section_word_off: test_dbm, test_prefix_section_word, test_sheet
  ttt_reverse_order: test_two_three_tree
  font_13_clause_off: test_sheet
  set_mode_model_off: test_sheet
  kwic_font_fallback_off: test_sheet
Since then the sets are in the JSON's `expect` (re-observed 2026-12-27:
test_editor joins the routes' sets; the last three rows' changes and the
search route's 13: psi/readme/kwic_esp.md).
"""
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

LIMIT = 1200     # s for a session (print 336 s, search 240 s, alone, 2026-12-27; dbm is most of it, 280 s beside three other jobs)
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
        # MEASURED 2026-12-12 (second round): 109 classes in 31 files (two
        # defined twice, the later kept, as the librarian's catalogue
        # does), 107 held classes compiled (+5 OURS), 0 dropped (the
        # inEditor1.esp `<+` rewrite), 0 failed, 151 predicates refused
        # (205 with OURS_BUILTINS off; each listed by `kwic_esp.py compile`)
        # Kappa-II (2026-12-26, espc's rows for its built-ins,
        # psi/readme/kappa2.md): 151 -> 148; 160 -> 157 with them off
        ts, rep = compiled()
        self.assertEqual((rep['classes'], rep['dups'], len(ts) - len(rep['ours']),
                          len(rep['dropped']), len(rep['failed']), len(rep['refused']),
                          len(rep['ours'])),
                         (109, 2, 107, 0, 0, 5, 5))
        # examds, 2026-12-27 (espc.py MacroEval carries an argument with
        # variables through a rule that does not look into it): 151 -> 121 (148 -> 118 beside Kappa-II),
        # fncExPool's and fncExArray's 30 of v2_macro.mac rsx_pool_macro,
        # `'CELL_ELEMENT'(Cell, Label, Element) => vector_element(Cell,
        # Position, Element) :- cell_label_position(Label, Position)`
        # and add_extended/4 (celplace, 2026-12-27): functions.esp's six, 118 -> 112
        # the search (2026-12-27): MacroEval's vectors and
        # or/complement_string_elements: 112 -> 5, all outDev's
        # is_ControlCode/2 (a control# macro)

    def test_inserted_locals(self):
        # the macro banks' `:- inserta(l, (...))` predicates are compiled
        # into each class that names the bank (espc inserted_clauses):
        # dtCompiler's 'CHECK_OPTIONS'/4 from v2_tool.mac
        ts, _ = compiled()
        t = [t for t in ts if t.id == 'yourei_v2##dbDeclTableCompiler'][0]
        self.assertIn(('CHECK_OPTIONS', 4), {(p.name, p.arity) for p in t.locals})

    def test_builtins_off(self):
        # with kwic_esp.OURS_BUILTINS off (the owner's flag): before F6's
        # tenth milestone dbD_Maker's goal/5 called locals refused for the
        # built-ins new_atom/1 and value/2 (205 refused); espc now has both
        # (decision F6-15: blt 18 and blt 12), so dbD_Maker compiles whole
        # and 160 are refused (OBSERVED 2026-12-12; 130 since examds,
        # 2026-12-27, as test_compile's 121; 14 since the printer system's
        # espc rows, as its 5; 5 since the census rows, 2026-12-31: apply/2
        # compiles to pmi 65 call_apply, so fncListIndex get_at/7,
        # get_contents_at/6 and fncSort quick/4, thru/7 and their 5 callers
        # compile; kl0 refuses value/2's
        # operand at run time, the meaning not laid).  A child process, so
        # the flag-on compile here is not touched
        code = ('import sys; sys.path[:0] = %r\n'
                'import kwic_esp\n'
                'kwic_esp.OURS_BUILTINS = False\n'
                'ts, rep = kwic_esp.compile_package()\n'
                'mine = [r for r in rep["refused"] if r[0] == "yourei_v2##dbD_Maker"]\n'
                'print(len(rep["refused"]), len(rep["ours"]))\n'
                'print(" ".join(str(r[2]) + " " + str(r[3]) for r in mine))\n'
                'print(("goal", 5) in {(r[1][0], r[1][1]) for r in mine})\n'
                % ([HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'ref', 'pimm'),
                    os.path.join(HERE, '..', 'asm')],))
        p = subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True,
                           timeout=LIMIT)
        lines = p.stdout.splitlines()
        self.assertEqual(lines[0], '5 4', p.stderr[-500:])
        self.assertEqual(lines[1:], ['', 'False'])

    def test_builtin_sites(self):
        # the OURS built-in rewrites' sites in the held sources (grep,
        # 2026-12-12): new_atom/1 15 (dbDM, dbDM_Tsearch, displays,
        # functions, inSheet2, menus, scrolls, vsearch, v2_macro.mac),
        # value/2 1 (dbDM.esp:575), apply/2 5 (functions.esp)
        import kwic_esp
        tot = {}
        files = {}
        for n in kwic_esp.sources():
            for why, c in kwic_esp.builtin_sites(kwic_esp.text(n)):
                tot[why] = tot.get(why, 0) + c
                if c:
                    files.setdefault(why, set()).add(n.split('/')[-1])
        self.assertEqual(tot, {'new_atom/1 (OURS builtin)': 15, 'value/2 (OURS builtin)': 1,
                               'apply/2 (OURS builtin)': 5})
        self.assertEqual(files['value/2 (OURS builtin)'], {'dbDM.esp'})
        self.assertEqual(files['apply/2 (OURS builtin)'], {'functions.esp'})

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
        stop, rep = session('sheet_exit')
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
        self.assertIn('db29s##declaration_table', rep['catalogue'])

    def test_dbm(self):
        # INSTALL (5) to its end on 5G.cil + db/idiom (RUNS-NO-ORACLE:
        # nothing printed shows dbm's output): the dictionary, its source
        # (SBB), the feature index (two keys) and the tag index, each
        # catalogued in db29s and saved, the shell back at `$`
        stop, rep = session('sheet_exit')
        t = shell_text(rep)
        for frag in ('$ alias dbm yourei_v2##dbD_Maker.\n',
                     '$ dbm overwrite +s &source ltbroot:source>kwic>*.cil '
                     '&def_jukugo ltbroot:source>kwic>idiom.\n',
                     'text_database maker\n',
                     '% 20-May-93\n',
                     '% reading >sys>user>pmpsi>ltbroot>source>kwic>5G.cil.1 at 00:00:00\n',
                     '% put manager_file at 00:00:00\n',
                     'Saving dic1...\n end.', 'Saving dic...\n end.',
                     'Saving dic_SBB...\n end.', 'Saving dic_Findex...\n end.',
                     'Saving dic_Tindex...\n end.\n\n% 0H 0M 0.0S\n$ '):
            self.assertIn(frag, t)
        # 21 sentences read (the dots and the ! every tenth)
        read = t.split('5G.cil.1 at 00:00:00\n')[1].split('\n\n')[0]
        self.assertEqual(read.count('.') + read.count('!'), 21)
        self.assertEqual(rep['catalogue'], ['db29s##' + c for c in (
            'declaration_table', 'dic', 'dic1', 'dic_Findex', 'dic_Findex1', 'dic_Findex2',
            'dic_SBB', 'dic_SBB1', 'dic_Tindex', 'dic_Tindex1')])

    def test_sheet(self):
        # the keyword sheet (kwman §2.2.1.1, fiKwInSheet), its コマンド
        # window (§2.2.1.2, fiKwInSheetCom) and キーワード入力・検索を終了する:
        # the sheet's process ends, the top menu stays (RUNS-MATCHES the
        # text's items; the figures are blank in the held TeX)
        stop, rep = session('sheet_exit')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(rep['stages'], ['menu', 'shell', 'alias_dtc', 'dtc', 'alias_dbm', 'dbm',
                                         'menu2', 'top', 'sheet', 'command', 'sheet_end'])
        # OBSERVED 2026-12-12 (docs/simpos/screens/kwic_esp_4-13): the
        # shell, dtc's report (its “ drawn since the fonts rule, not a
        # box), dbm's, the top menu again (KWIC system_9), the sheet
        # (KWIC keyword_sheet_10), its command window, the sheet gone
        # re-pinned 2026-12-12 (the font sweep's merge): dtc and alias_dbm
        # +3, the “ drawn by M+ kanji_11, not kanji_16 scaled; command +475,
        # the command menu in the font KWIC gives it (kanji_16)
        self.assertEqual(rep['dots'], {'menu': 124193, 'shell': 118443, 'alias_dtc': 119826,
                                       'dtc': 131423, 'alias_dbm': 129607, 'dbm': 125024,
                                       'menu2': 131043, 'top': 126561, 'sheet': 136006,
                                       'command': 137580, 'sheet_end': 129071})

    def test_print(self):
        # kwod.tex's steps (HELD): the output window's middle click, ウイン
        # ドウ以外へ出力する, プリンタ出力.  The held outPrinter lays the
        # page (outDev.esp:115-370: 66 lines less the margins, 90 kanji
        # columns less two); what stands on the paper is checked against
        # its own numbers.  OBSERVED 2026-12-27: 53 pages (RUNS-NO-ORACLE:
        # no printed listing is held)
        stop, rep = session('print')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual([(n, len(p)) for n, p in rep['printed']], [('printer.1', 53)])
        pages = rep['printed'][0][1]
        head = re.compile(r'^\s*用例(\d+)\s')
        nums = [m[1] for p in pages for ln in p for m in [head.match(ln)] if m]
        # every case once and in order, as the title's count
        self.assertEqual([int(n) for n in nums], list(range(1, 838)))
        # the matched words underlined: some in every case
        text = '\n'.join(ln for p in pages for ln in p)
        cases = re.split(r'用例\d+\s', text)[1:]
        self.assertEqual([i for i, c in enumerate(cases) if '[' not in c.split('\n', 1)[1]], [])
        self.assertLessEqual(max(len(ln.replace('[', '').replace(']', '')) for p in pages for ln in p), 90)
        self.assertLessEqual(max(len(p) for p in pages), 66)


    def test_editor(self):
        # the keyword editor (kwike.tex 「起動する」, 「終了する」, HELD):
        # キーワードエディタ, the click that places it, the editor window
        # (KWIC keyword_editor_11: the input pane titled 英字入力モード, the
        # コマンド menu, the keyword list, the macro pane with its
        # definitions in kanji), 編集を終了する: the editor's process ends,
        # the top menu stays.  OBSERVED 2026-12-26 (docs/simpos/screens/
        # kwic_esp_14-15); before, the place click was missing (the FINDING)
        stop, rep = session('editor')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(rep['stages'][-3:], ['editor', 'editor_place', 'editor_end'])
        self.assertEqual({k: rep['dots'][k] for k in ('sheet_end', 'editor', 'editor_place',
                                                      'editor_end')},
                         # editor_place 150021 before the input pane's label
                         # took its held label_font (kanji_16, 2026-12-26)
                         {'sheet_end': 129071, 'editor': 126561, 'editor_place': 150078,
                          'editor_end': 129071})


def held_pairs():
    """{sentence number: count} of a noun or pronoun with a case particle
    after it, counted straight from the held db/5G.cil (one word a line)"""
    import re
    import kwic_esp
    import librarian_simpos as LS
    t = LS.cells_as_chars(kwic_esp.text(kwic_esp.DB_DIR + '5G.cil'))
    out = {}
    for n, s in enumerate(re.split(r'\n\s*sentence\(', '\n' + t)[1:], 1):
        w = [ln for ln in s.split('\n') if '品詞/' in ln]
        out[n] = sum(1 for a, b in zip(w, w[1:]) if re.search('品詞/(名詞|代名詞)[,}]', a)
                     and re.search('品詞/助詞.*種類/格助詞', b))
    return {n: c for n, c in out.items() if c}


def held_matches():
    """[(sentence, [word, particle])] of held_pairs' pairs, in the text's
    order: the words' 出現形"""
    import kwic_esp
    import librarian_simpos as LS
    t = LS.cells_as_chars(kwic_esp.text(kwic_esp.DB_DIR + '5G.cil'))
    out = []
    for n, s in enumerate(re.split(r'\n\s*sentence\(', '\n' + t)[1:], 1):
        w = [ln for ln in s.split('\n') if '品詞/' in ln]
        form = [re.search("出現形/'?([^,}']+)", ln)[1] for ln in w]
        out += [(n, form[i:i + 2]) for i in range(len(w) - 1)
                if re.search('品詞/(名詞|代名詞)[,}]', w[i]) and re.search('品詞/助詞.*種類/格助詞', w[i + 1])]
    return out


@unittest.skipUnless(have_archive(), 'the KWIC archive is not on disk')
class Search(unittest.TestCase):
    """the `search` route (2026-12-27; kwike.tex, HELD): in the keyword
    editor 体言, `+`, 格助詞, then キーワードを保存する and 検索を行う"""

    @classmethod
    def setUpClass(cls):
        cls.stop, cls.rep = session('search')

    def test_stages(self):
        self.assertEqual(self.rep.get('stages', [])[-8:],
                         ['save', 'named', 'search', 'next_line', 'next_page', 'page_right', 'exit_asked',
                          'results_end'])

    def test_saved(self):
        # the window キーワードに名前を付けてください read the name, and the
        # editor's keyword list has the item
        self.assertEqual(self.rep['keyword']['saved'], ['standard_scrolling_menu'])

    def test_found(self):
        # the held search (dbSearch_F) ends and starts one output process,
        # its title 検索用例数:132/20文.  The oracle: 131 such word pairs in
        # the 20 sentences counted from the held text (held_pairs), each
        # sentence's count the same, and one more in sentence 2, where the
        # idiom dictionary's compound 第5世代コンピュータ (four words) is a
        # noun too
        found = self.rep['keyword']['found']
        self.assertEqual(len(found), 1, found)
        self.assertRegex(found[0]['title'], r'^KWIC output\(1\).*検索用例数:132/20文\)$')
        hits = {int(n): h for n, h in found[0]['hits'].items()}
        self.assertEqual(max((b - a, n) for n, h in hits.items() for a, b in h), (4, 2))
        want = held_pairs()
        want[2] += 1
        self.assertEqual({n: len(h) for n, h in hits.items()}, want)

    def shown(self, stage):
        """[(example number, sentence, the reversed words)] of the results
        window's page after STAGE; each example is its heading row and its
        sentence row"""
        rows = self.rep['pages'][stage]
        self.assertEqual(len(rows) % 2, 0, rows)
        out = []
        for head, line in zip(rows[::2], rows[1::2]):
            h = re.match(r'用例(\d+) *出典:5G概要1/第(\d+)文$', head)
            self.assertTrue(h, head)
            out.append((int(h[1]), int(h[2]), ' '.join(re.findall(r'\[(.*?)\]', line)).split()))
        return out

    def test_results_window(self):
        # the KWIC display (kwod.tex §スクロール操作 ⑦ ⑧): an example's
        # number, source and sentence, then the sentence, the words that
        # match reversed.  The oracle: the words counted from the held text
        # (held_matches), in its order; example 11 is the idiom's
        want = held_matches()
        want.insert(10, (2, ['世代コンピュータ', 'を']))
        page = self.shown('search')
        self.assertEqual([n for n, _s, _w in page], list(range(1, 14)))
        self.assertEqual([(s, w) for _n, s, w in page], want[:13])

    def test_scrolled(self):
        # ctrl-N: one example down; ctrl-V: a page less one
        # (:next_page, displays.esp:341-344), the words still the text's
        want = held_matches()
        want.insert(10, (2, ['世代コンピュータ', 'を']))
        for stage, first in (('next_line', 2), ('next_page', 14)):
            page = self.shown(stage)
            self.assertEqual([n for n, _s, _w in page], list(range(first, first + 13)), stage)
            self.assertEqual([(s, w) for _n, s, w in page], want[first - 1:first + 12], stage)

    def test_page_right(self):
        # ctrl-H: the same examples, the sentences moved a page: the centred
        # words are off the window
        page = self.shown('page_right')
        self.assertEqual([n for n, _s, _w in page], list(range(14, 27)))
        self.assertEqual([w for _n, _s, w in page if w], [])

    def test_results_end(self):
        # C-x C-z, 「Exit ?」, Yes: the output process ends.  Its window
        # stays drawn: dspProcess goal/1 ends without killing it, and that
        # a process's windows go with it is not modelled (as CIL's editor;
        # docs/integrate_2_2026-12-27.md on cloud/integrate-2 asks)
        self.assertEqual(self.stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(self.rep['dots']['results_end'], self.rep['dots']['page_right'])

    def test_results_drawn(self):
        # the drawing: the words reversed, the bars, the centring mark and,
        # since 2026-12-28, the shade behind the headings (PRINTED, TM-644
        # PDF p.8 fig. 3.5).  Without the shade the five were 180465, 180607,
        # 176459, 157829, 159210 (OBSERVED; injection cwi_shade_not_drawn).
        # OBSERVED (docs/simpos/screens/kwic_esp_20-24)
        self.assertEqual({k: self.rep['dots'][k] for k in ('search', 'next_line', 'next_page', 'page_right',
                                                           'exit_asked')},
                         {'search': 186088, 'next_line': 186253, 'next_page': 182329, 'page_right': 163731,
                          'exit_asked': 165112})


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

    def test_two_three_tree(self):
        # the OURS two_three_tree representation (psi/two_three_tree.py,
        # shared with CIL): [{Key, Object}, ...] in key order (integers
        # before atoms, atoms by name)
        import two_three_tree as T
        import kl0 as K
        items = [(T._probe(k)[0], k, K.Atom('v%s' % i))
                 for i, k in enumerate([K.Atom('b'), 3, K.Atom('a'), 1])]
        t = T._term(items)
        self.assertEqual([K.deref(k) for _s, k, _v in T._items(t)],
                         [1, 3, K.Atom('a'), K.Atom('b')])
        self.assertEqual(T._term([]), K.NIL)

    def test_prefix_section_word(self):
        # librarian class_term_text: a section word read as a prefix
        # operator after `;` (dbDM.esp:1452 `... ; local Local`) is written
        # on its own line (before: "does not end with `end`")
        import kl0 as K
        import librarian_simpos as LS
        A, V, X = K.Atom, K.Vec, K.Var()
        c1 = V([A(':-'), V([A('p'), X]), A('true')])
        c2 = V([A(':-'), V([A('q'), X]), V([A('r'), X])])
        body = V([A(';'), c1, V([A(';'), V([A('local'), c2]), A('end')])])
        self.assertEqual(LS.class_term_text(K, 'c', body),
                         'class c has\n    p(A):-true;\nlocal\n    q(A):-r(A);\nend.\n')

    def test_idiom_tabs_kept(self):
        # db/idiom's 12 tabs reach the machine as they are: kl0.file_text
        # gives the reader a tab as layout (F6-20), so the driver no longer
        # places them as spaces (its layout_tabs, removed 2026-12-13); the
        # routes reading the idiom file (test_dbm, test_dtc, test_sheet)
        # pass with the tabs in.  A guard on install's source: the DB files
        # are put unchanged
        import inspect
        import kwic_esp
        self.assertEqual(kwic_esp.text(kwic_esp.DB_DIR + 'idiom').count('\t'), 12)
        self.assertIn('txtstrct.put_file(m, SOURCE, n, text(DB_DIR + n))\n',
                      inspect.getsource(kwic_esp.install))
        self.assertFalse(hasattr(kwic_esp, 'layout_tabs'))

    def lowered(self):
        import espc
        import kl0 as K
        ts, failed = espc.compile_text("""class t has
:u(C, D, S) :- or_string_elements(D, 1, 2, S, 0);
:n(C, A, B, R) :- complement_string_elements(A, 0, 3), and(1, 1, R);
end.""", 'user')
        self.assertFalse(failed or any(t.refusals for t in ts), (failed, [t.refusals for t in ts]))
        return K, K.Machine(espc.library(ts))

    def test_or_string_elements(self):
        # or_string_elements/5 (search_F.esp:763), 2 elements of S from 0
        # or-ed into D from 1; the others stay
        K, m = self.lowered()
        d, x = K.Str(''), K.Str('')
        d.set_codes([1, 2, 4, 8])
        x.set_codes([1, 3, 5])
        K.call_class_method(m, 'user##t', 'u', [d, x])
        self.assertEqual(d.codes(), [1, 3, 7, 8])

    def test_macro_bank_vectors(self):
        # espc MacroEval: an element's place found by its name in the
        # bank's own vector at compile time (v2_macro.mac:235-350's form,
        # a bank of our own); a name not there refuses the predicate
        import espc
        src = """macro_bank b has
'EL'(V, T, E) => vector_element(V, P, E) :-
    names(F), stack_vector(F, N), loop(0, N, F, T, P);
'NEW' => V :- names(F), stack_vector(F, N), new_stack_vector(V, N);
local
names({one, two, three});
loop(N, N, _, _, _) :- !, fail;
loop(P, _, F, T, P) :- vector_element(F, P, T), !;
loop(P, N, F, T, R) :- loop(P + 1, N, F, T, R);
end.
class t with_macro b has
:e(C, V, X) :- 'EL'(V, three, X);
:w(C, X) :- X = 'NEW';
%s
end."""
        import kl0 as K
        ts, failed = espc.compile_text(src % '', 'user')
        ts = [t for t in ts if t.id == 'user##t']
        self.assertFalse(failed or ts[0].refusals, (failed, ts and ts[0].refusals))
        m = K.Machine(espc.library(ts))
        v = K.Vec([10, 11, 12])
        self.assertEqual(repr(K.call_class_method(m, 'user##t', 'e', [v, K.Var()])), '[[{10,11,12}, 12]]')
        got = K.call_class_method(m, 'user##t', 'w', [K.Var()])
        self.assertEqual(len(K.deref(got[0][0]).args), 3)
        ts, failed = espc.compile_text(src % ":z(C, V, X) :- 'EL'(V, four, X);", 'user')
        # the loop ends at the vector's size (`P + 1` in a call is its value,
        # so it meets N): the rule fails, not the evaluator's step limit
        self.assertEqual([r[1] for r in [t for t in ts if t.id == 'user##t'][0].refusals], ['built-in EL/3'])

    def test_cells_as_chars(self):
        import librarian_simpos as LS
        self.assertEqual(LS.cells_as_chars('f(<3b6c>)'), 'f(詞)')


if __name__ == '__main__':
    unittest.main()
