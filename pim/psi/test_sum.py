#!/usr/bin/env python3
"""Summarizing Support System COGITO (IFS No.45, natural-lang/simpos/
sum.tar.Z, ICOT 1992) on kl0 with the SIMPOS stand-ins: psi/sum.py,
docs/apps_plan.md §4, psi/readme/sum.md.

RUNS-MATCHES for the importance evaluation (2026-12-28: the values the samples
CRAY and COMPUTER hold, test_saved_evaluation); RUNS-NO-ORACLE for the
analysis: the archive prints no session; the
route is MAN.j's (1 (2) example of operation, 2 (1), 3 (1)), described
also by the FGCS'88 R&D report §4.5 (psi/readme/sum.md).

The archive compiles to 109 classes (title.v32 dropped, ten refusals all
off the route: bare set_slot/3, method_call/3).  The sessions, each from
the debugger with MAN.j's line:
  analyse (con route): 中間言語のロード reads GOLF.mea (89 meaning, 5
    topic, 76 unit_tbl), テキスト解析 runs over its 6 sentences / 16
    simple sentences (five warnings, acknowledged), 終了, then :eval
    asserts eval/3 for the 16; the debugger answers `> Success !!`;
  show (con route, from the system menu): フレームの表示, frame 0 drawn;
  extract (con route): 未知語の抽出 (no unknown word), then
    世界知識未登録語の抽出 stops on an unbound receiver (held slip, sub.v32
    append_string/3);
  edit: stops at the class gen_menu_win (not held);
  wkm: the World Knowledge Editor from MAN 3's line to 終 and the
    debugger's `> Success !!`, wk.bak written by the held backup_wk;
  analyse on the held route: TextName> asked again (no .con held).
Only ASCII fragments, kanji the stand-ins draw (the frame table's
header), and counts are pinned.

Injections, OBSERVED 2026-12-10 (python3 tools/inject_run.py
tools/injections/sum.json; 13 of 13 caught; A = test_analyse, Sh =
test_show_frames, E = test_extract, H = test_held_route, C =
test_compile, K = test_focus_pro_kept):
  putf_s_cut_by_text             Sh
  dynamic_operator_form_skipped  C
  dyn_class_term_refused         A, E, H, Sh
  assertz_missing                A, E, Sh
  slot_component_fallback_off    A, E, Sh
  getl_missing                   A, E, H, Sh
  putb_missing                   E
  unquote_atom_missing           A, test_edit, E, H, Sh
  menu_as_input_missing          A, E, H, Sh
  menu_not_resized               A, Sh
  focus_pro_last_kept            A, C, K, Sh
  con_file_empty                 A, test_con_text, E, Sh
  menu_given_size_not_kept       (psi/test_mendels_drive.py
                                 test_method_editor_title_kanji_16)
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import sum as S  # noqa: E402

LIMIT = 300      # s for a session (about 10 s, 2026-12-10)
_RUN = {}


def session(name, route='con', sample='GOLF'):
    """(stop, report) of one session, run once in a child process killed
    after LIMIT s (psi/test_disc.py's form)"""
    key = (name, route, sample)
    if key not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'sum.py'), 'run',
                '--session', name, '--route', route, '--text', sample, '--report']
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN[key] = ('timeout', {})
            return _RUN[key]
        stop, rep = None, {}
        for line in p.stdout.splitlines():
            if line.startswith('stop: '):
                stop = line[6:]
            elif line.startswith('report: '):
                rep = json.loads(line[8:])
        _RUN[key] = (stop, rep)
    return _RUN[key]


WARNINGS = ['analyze_np1>', 'analyze_np3>', 'analyze_np1>', 'analyze_np1>', 'analyze_np1>']


class Compile(unittest.TestCase):
    def test_compile(self):
        ts, rep = S.compile_package()
        # 109 of the archive's, 14 rebuilt (sum_esp/, 2026-12-27)
        self.assertEqual(len(ts), 123)
        self.assertEqual(rep['failed'], {})
        self.assertEqual(len(rep['dropped']), 2)
        self.assertTrue(all(x.startswith('src/title.v32') for x in rep['dropped']))
        self.assertEqual(sorted(rep['replaced']), ['dummy', 'focus_pro', 'inherit'])
        # the refusals: method_call/3, off the route.  CIL (2026-12-15):
        # espc's set_slot/3 row (blt 2f, psi/readme/cil.md) compiles
        # cprolog set_debug/1 and reset_debug/1: 10 -> 8 (MEASURED against
        # espc.py before that row)
        why = sorted({r[2] for r in rep['refused'] if r[2].startswith('built-in')})
        self.assertEqual(why, ['built-in method_call/3'])
        self.assertEqual(len(rep['refused']), 8)
        # data.wkm's operator-form `:- dynamic ...` (espc): prohibit/1 is
        # a dynamic predicate of the class data, not a refusal
        data = [t for t in ts if t.id == 'cogito_v32##data']
        self.assertEqual(len(data), 1)

    def test_focus_pro_kept(self):
        # focus_pro is kept from focus_pro.v32 (KEEP): comp_pro's and
        # if_pro's name world knowledge classes the archive lacks
        self.assertEqual(S.KEEP, {'focus_pro': 'src/focus_pro.v32'})


class Session(unittest.TestCase):
    def test_analyse(self):
        stop, rep = session('analyse')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'debugger', 'analyzer', 'load', 'textname',
                                         'analysis', 'end'])
        self.assertEqual(rep['warnings'], WARNINGS)
        c = rep['counts']
        # GOLF.mea read whole (its own counts), the analysis's results
        self.assertEqual((c['meaning/4'], c['topic/2'], c['unit_tbl/8']), (89, 5, 76))
        self.assertEqual((c['max_ss/1'], c['frame/7'], c['meaning2/4'], c['anaphora/9'],
                          c['theme/3'], c['dep/3'], c['coherence/5']), (1, 64, 66, 39, 16, 16, 28))
        # re-pinned 2026-12-26 (65, 42, 29 -> 64, 39, 28 frames, anaphora,
        # coherence): the classes' dynamic predicates now start with their
        # source clauses (sum.py install, as a catalogued class's), so the
        # world knowledge of class wk (wk.v32, 260 facts) is there for the
        # analysis; before, it was empty.  No printed oracle for the counts
        # :eval(#cogito_v32##eval) after 終了: one value per simple sentence
        self.assertEqual([e[1] for e in rep['eval']], list(range(1, 17)))
        # 17 before 2026-12-26: with wk's world knowledge (above) sentence
        # 1 weighs 4
        self.assertEqual(rep['eval'][0], ['tanbun', 1, 4])
        self.assertTrue(rep['debugger'][-1].endswith('> Success !!:- '))
        self.assertEqual(rep['awindow'][0].count('単文番号 = '), 16)

    def test_saved_evaluation(self):
        # 2026-12-28.  HELD: CRAY.mea and COMPUTER.mea hold, after the text, the
        # analysis and the values a PSI gave it (sum.saved).  The importance
        # evaluation run again here on that analysis gives the same value for
        # every simple sentence, 20 and 23.  CRAY is the article TM-751 works
        # through (its Fig. 6, PDF p.26; the names blanked there)
        for name, n in (('CRAY', 20), ('COMPUTER', 23)):
            stop, rep = session('evaluate', sample=name)
            self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
            values, links = S.saved(name)
            self.assertEqual(len(values), n)
            self.assertEqual({no: v for _t, no, v in rep['eval']}, values)
            self.assertEqual(len(rep['eval']), n)
            # the analysis read whole, as the file has it
            self.assertEqual(rep['coherence'], links)

    def test_evaluation_is_made_again(self):
        # IF1000.mea holds values but no analysis: 0 for each sentence, where the
        # held evaltest.v32 gives 1 to a sentence with a unit (first_sentence/2);
        # so the values above are not just the ones read
        _stop, rep = session('evaluate', sample='IF1000')
        self.assertEqual(set(S.saved('IF1000')[0].values()), {0})
        self.assertEqual([v for _t, _no, v in rep['eval']], [1] * 18)

    def test_show_frames(self):
        stop, rep = session('show')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> has ended')
        self.assertEqual(rep['warnings'], WARNINGS)
        f = rep['fwindow']
        # fwindow.v32's table: `\.46c`, then the header `|\.15s|\.15s|\.4s|\.7s|`
        self.assertEqual(f[0], '=' * 46)
        self.assertIn('フレーム識別子=   0', f[1])
        self.assertEqual(f[3], '|             属性|            属性値|単文番号|      格|')
        self.assertEqual(f[-1].rstrip(), 'リターン:終了,l:一覧,番号:表示 >')

    def test_extract(self):
        stop, rep = session('extract')
        self.assertEqual(stop, 'unbound receiver: send refute/3 to an unbound receiver')
        # (offset moved 2026-12-19 by the LOCelm after each class constant,
        # espc.CLASS_LOC; with it off @2c9 holds)
        self.assertEqual(rep['where'][0], 'cogito_v32##michigo @2cc')
        self.assertEqual(rep['warnings'], [])

    def test_edit(self):
        # MAN.j 2 (2)'s example of operation, whole (2026-12-27: the windows
        # rebuilt, sum_esp/; before, the stop was gen_menu_win), back in the
        # debugger
        stop, rep = session('edit')
        self.assertEqual(rep['stages'][-3:], ['edit_print2', 'edit_back', 'edit_end'])
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertTrue(rep['debugger'][-1].endswith('> Success !!:- '))
        # the same values as the Summarizing Program's own (test_analyse)
        self.assertEqual([e[1] for e in rep['eval']], list(range(1, 17)))

    def test_edit_printed(self):
        # its two 印刷, through the printer's spooler: the text, what is over
        # the borderline (4) underlined; then the extract, which is just that
        _stop, rep = session('edit')
        (n1, (text,)), (n2, (extract,)) = rep['printed']
        self.assertEqual((n1, n2), ('printer.1', 'printer.2'))
        import re
        self.assertEqual(''.join(re.findall(r'\[(.*?)\]', ''.join(text))), ''.join(extract))
        # the units of GOLF.mea, which gives five of them twice, in order
        org = re.sub(r'\s', '', S.text('src/GOLF.org'))
        got = re.sub(r'[\[\]\s]', '', ''.join(text))
        self.assertTrue(got.startswith(org[:org.index('スコアだった。') + 7][:60]), got[:80])
        self.assertEqual(got.count('スコアだった。'), 2)

    def test_edit_held(self):
        # with no .con (the held route) the text is not read
        stop, rep = session('edit', 'held')
        self.assertEqual(rep['printed'], [])

    def test_wkm(self):
        # MAN 3: the line, the World Knowledge Editor (世界知識管理プログラム:
        # root, its entries from wk.v32, the command window), 終: the
        # editor's windows go, the debugger answers `> Success !!` and :backup(#backup_wk) has written wk.bak,
        # 260 lines, one per fact of wk.v32 (29 is_a, 94 rel, 85 val, 27 numeric,
        # 23 part_of, 1 unique, 1 prohibit; counted in the archive) (OBSERVED
        # 2026-12-26, docs/simpos/screens/sum_11_wkm.png, sum_12_wkm_end.png).
        # Before: the stop at library_utility get_class_id_atom_list/4
        stop, rep = session('wkm', 'held')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(rep['stages'], ['menu', 'debugger', 'wkm', 'wkm_end'])
        self.assertIn('> Success !!', rep['debugger'][-1])
        self.assertEqual(rep['wk_bak'][0], 260)
        self.assertTrue(rep['wk_bak'][1].startswith('rel('))

    def test_held_route(self):
        # no .con held: the load asks TextName> again, nothing read
        stop, rep = session('analyse', 'held')
        self.assertEqual(rep['counts'], {'textname/1': 1})
        self.assertEqual(rep['warnings'], [])


class Units(unittest.TestCase):
    def test_con_text(self):
        self.assertEqual(S.con_text('GOLF'), 'textname("GOLF").')

    def test_login_com(self):
        held = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
        self.assertEqual(S.login_com_text(held), held + ',\n           ' + S.MENU_ITEM)


if __name__ == '__main__':
    unittest.main()
