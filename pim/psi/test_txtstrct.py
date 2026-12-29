#!/usr/bin/env python3
"""The Text Structure Analysis System (IFS No.49, natural-lang/simpos/
txtstrct.tar.Z, ICOT 1992) on kl0 with the SIMPOS stand-ins:
psi/txtstrct.py, docs/apps_plan.md §4, psi/readme/txtstrct.md.

The session (psi/txtstrct.py run): the system menu's CTX item (INSTALL
(2)), then in its window the menu's commands, each with the example name
`1002_2` typed into the file menu.  The held examples are the oracles:
  - 文章形式変換 (make_txt) writes ctx:text>1002_2.txt from the .org: 74 of
    the held .txt's 76 data lines are ours; the held file has one more
    sentence (14-2), which the held code cannot write from the held .org
    (listed difference, psi/readme/txtstrct.md);
  - 文解析 (make_wmdata) writes ctx:init>1002_2.init from the .txt, .mor
    and the parse template: from the held .txt (headless) all 1,089 data
    lines are the held .init's; in the session, from our .txt (no 14-2),
    the first 1,077 are, and the held file has 11 more (14-2's block);
  - 構造解析実行 (rule_interpreter) runs the five compiled rule phases on
    the held .init (no held result: RUNS-NO-ORACLE); TXTSTRCT_FULL=1 runs
    it headless (about 8 minutes) and pins what it left;
  - 表示 (display) draws that working memory (WM6) to its EXIT (no held
    picture: RUNS-NO-ORACLE);
  - コンパイル (compile) of the first rules of txt_struct.rule makes the
    held out_ph*.esp's clauses; TXTSTRCT_FULL=1 compiles all 423 (420 are
    the held ones, 3 in no held file).

Units: the compiler, writer and machine rules the run needed, each
against its source (labels in the code).

Injections, OBSERVED 2026-12-27 (python3 tools/inject_run.py
tools/injections/txtstrct.json; 33 of 33 caught; one with its own "tests"
there ran on those only: class Window and test_character, test_compile or
test_display).  input_not_shared had stopped being caught when
pmacs_window.esp came to share the buffer itself (PAPYRUS, 2026-12-10); it
now takes out both:
  head_temporary_free:
      setUpClass, test_a_write_draws_its_row, test_compile,
      test_compiles_whole, test_display, test_frames_as_before,
      test_lines_around_the_gap, test_long_output_costs_its_line,
      test_make_txt, test_make_wmdata, test_make_wmdata_from_the_held_txt,
      test_next_line_makes_the_line, test_only_rows_that_differ,
      test_output_goes_to_the_point, test_overlapping_windows,
      test_repeated_head_temporary, test_resized,
      test_view_follows_the_point
  singleton_argument_free:
      test_make_wmdata, test_make_wmdata_from_the_held_txt,
      test_singleton_argument_kept
  cut_and_fail_no_cut:
      test_cut_and_fail
  add_as_minus:
      test_add_subtract, test_compile, test_display, test_make_txt
  double_bytes_reversed:
      test_double_bytes
  atom_text_raw:
      test_compile, test_display, test_make_txt, test_make_wmdata,
      test_make_wmdata_from_the_held_txt
  putt_singletons_unnamed:
      test_make_wmdata, test_make_wmdata_from_the_held_txt,
      test_putt_names_and_bare_kanji
  kanji_atom_quoted:
      test_display, test_make_wmdata, test_make_wmdata_from_the_held_txt,
      test_putt_names_and_bare_kanji
  template_kanji_undecoded:
      test_compile, test_display, test_make_txt, test_make_wmdata,
      test_make_wmdata_from_the_held_txt
  getc_stays:
      test_compile, test_display, test_getc_reads_the_file, test_make_txt,
      test_make_wmdata
  enter_atom_no_codes:
      test_enter_atom_codes
  radix_10_not_plain:
      test_compile, test_display, test_get_number_string_radix_10,
      test_make_txt
  text_field_not_keyed:
      test_compile, test_display, test_make_txt, test_make_wmdata
  input_not_shared:
      test_compile, test_display, test_make_txt, test_make_wmdata
  next_line_stops:
      test_next_line_makes_the_line
  next_line_uncut:
      test_next_line_makes_the_line
  putf_at_the_end:
      test_a_write_draws_its_row, test_output_goes_to_the_point
  putl_at_the_end:
      test_output_goes_to_the_point
  putc_at_the_end:
      test_output_goes_to_the_point
  row_not_erased:
      test_frames_as_before, test_only_rows_that_differ
  every_row_drawn:
      test_a_write_draws_its_row
  view_stays_at_the_top:
      test_frames_as_before, test_view_follows_the_point
  view_stays_at_the_end:
      test_view_follows_the_point
  empty_rows_under_the_text:
      test_frames_as_before
  line_start_past_the_gap:
      test_lines_around_the_gap
  is_control_takes_all:
      test_character, test_compile
  to_lowercase_fails:
      test_character
  not_shown_before_the_first_input:
      test_display
  layout_resumed_too_late:
      test_a_write_draws_its_row, test_frames_as_before,
      test_only_rows_that_differ
  compared_from_the_next_row:
      test_frames_as_before
  layout_not_resumed:
      test_long_output_costs_its_line
  rows_only_under_another_window:
      test_overlapping_windows, test_resized
  old_size_not_forgotten:
      test_resized
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import espc  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_files  # noqa: E402
import txtstrct  # noqa: E402

LIMIT = 300      # s for the session to make_wmdata (about 25 s, 2026-12-08)
LIMIT_FULL = 2400
PHASE6 = (30, 133, 31, 27)   # (highest gr, highest arc, distinct gr, distinct arc) after phase 6
DISPLAY = '8b14568abe430e5b2f42b82cdc2a75a4'   # md5 of the 77 lines (screens txtstrct_7, _8)
SENTENCES = 38
SENTENCE = re.compile('[主\u3000][\u3000０-９][０-９]＿[０-９]')
FRAMES = '1bbaf94c4e464792c0f8dddc1da56724'   # re-pinned 2026-12-28: putl/2 writes its newline first (docs/simpos/putl_order.md)
_RUN = {}


WM6 = os.path.join(HERE, 'txtstrct_wm6.json')   # phase 6's working memory, reduced (DERIVED)
RULES = 30       # the first rules of txt_struct.rule the session's compile command is given


def session(upto='compile'):
    """(stop, report) of the session to UPTO, run once in a child process
    killed after LIMIT s (CHAL's form, psi/test_chal.py): make_txt,
    make_wmdata, 表示 of WM6 and its EXIT, コンパイル of RULES rules"""
    if upto not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'txtstrct.py'), 'run',
                '--wm', WM6, '--rules', str(RULES)]
        if upto:
            args += ['--upto', upto]
        try:
            p = subprocess.run(args, capture_output=True, text=True,
                               timeout=LIMIT if upto else LIMIT_FULL)
        except subprocess.TimeoutExpired:
            _RUN[upto] = ('timeout', {})
            return _RUN[upto]
        lines = p.stdout.split('\n')
        if p.returncode != 0 or len(lines) < 2 or not lines[1].startswith('report: '):
            _RUN[upto] = ('crashed: %s' % p.stderr[-500:], {})
        else:
            _RUN[upto] = (lines[0][len('stop: '):], json.loads(lines[1][len('report: '):]))
    return _RUN[upto]


def compiled(src):
    ts, failed = espc.compile_text(src, 'user')
    assert not failed and not ts[0].refusals, (failed, ts[0].refusals)
    return K.Machine(espc.library(ts))


def lst(xs):
    t = K.NIL
    for x in reversed(xs):
        t = K.Cons(x, t)
    return t


A = K.Atom


class Package(unittest.TestCase):
    def test_compiles_whole(self):
        # the seventeen .esp and two .tmp files of INSTALL, unedited: 29
        # classes, nothing dropped, failed or refused
        ts, rep = txtstrct.compile_package()
        self.assertEqual(len(ts), 29)
        self.assertEqual((rep['dropped'], rep['failed'], rep['refused']), ([], {}, []))

    def test_login_com(self):
        held = ('{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
                ' "pimos" := [ ">sys>csp>PIMOS.DIR"].')
        t = txtstrct.login_com_text(held)
        self.assertIn('{"CTX system",ctx_system}', t)
        self.assertIn('"ctx" := [">sys>ctx"].', t)


class Session(unittest.TestCase):
    def test_make_txt(self):
        # 74 of the held .txt's data lines; the 2 others are sentence
        # 14-2, which the held .org has no text for (listed difference)
        stop, r = session()
        self.assertIn('suspended', stop)               # waits for the next command
        self.assertEqual(r['txt']['versions'], [2, 1])  # INSTALL's copy, then ours
        self.assertEqual((r['txt']['lines'], r['txt']['same']), (75, 74))
        self.assertEqual(r['txt']['diff'], [74, 'length'])

    def test_make_wmdata(self):
        # from the session's .txt (no sentence 14-2): the held .init's
        # first 1,077 data lines; the held file's 11 more are 14-2's
        # sentence entry (b38), at its end
        _stop, r = session()
        self.assertEqual(r['init']['versions'], [2, 1])
        self.assertEqual((r['init']['lines'], r['init']['same'], r['init']['diff']),
                         (1078, 1077, [1077, 'length']))

    def test_make_wmdata_from_the_held_txt(self):
        # headless, from the held .txt: every data line of the held .init
        # (the output of sentence analysis, README [3]) is ours, in order
        ok, files = txtstrct.stage('make_wmdata')
        self.assertTrue(ok)
        (v, t), = files['init'][:1]
        same, diff = txtstrct.compare(txtstrct.our_codes(t), txtstrct.held_codes('1002_2.init'))
        self.assertEqual((v, same, diff), (1, 1089, []))

    def test_display(self):
        # 表示 (ctx_system.esp display/1): str_dsp.esp draws phase 6's
        # working memory and waits; its EXIT goes back to CTX's window,
        # where the compile command after it is taken.  DISPLAY pins
        # the text; its content is TR-806's Figure 8 (PrintedStructure), the
        # layout the
        # held code's: sentence k on line 2k - 1 (print_one_snode/7)
        stop, r = session()
        self.assertIn('suspended', stop)
        self.assertEqual(list(r['displays']), ['display'])
        text, first_row = r['displays']['display']
        lines = text.split('\n')
        self.assertEqual([k for k, x in enumerate(lines) if SENTENCE.match(x)],
                         [2 * k for k in range(SENTENCES)])
        self.assertEqual(hashlib.md5(text.encode()).hexdigest(), DISPLAY)
        # goto_beginning/1 last (:1414), then command_interpret/1: the top
        self.assertEqual(first_row, 0)

    def test_compile(self):
        # コンパイル (compile/1): lex, parse, gencode, then catalogue/3 of
        # the class.  KNOWN-PLAINTEXT: each rule's clause is the one of
        # the held out_ph*.esp
        _stop, r = session()
        c = r['compiled']
        self.assertEqual((c['rules'], c['equal'], c['absent'], c['differ']), (RULES, RULES, [], []))
        self.assertEqual(r['errors'], [['err.prs', ''], ['err.gen', '']])
        self.assertTrue(r['catalogued'])

    @unittest.skipUnless(os.environ.get('TXTSTRCT_FULL'), 'TXTSTRCT_FULL=1 compiles all 423 rules (~3 min)')
    def test_compile_all(self):
        # the whole txt_struct.rule, headless: 420 of its 423 rules are
        # the held out_ph*.esp's; the 3 others are in none of them, and
        # those have 2 of their own (the rules that go from one phase to the
        # next; the held files are a phase each)
        ok, files = txtstrct.stage('compile')
        self.assertTrue(ok)
        c = txtstrct.compare_rules(files['out'][0][1])
        self.assertEqual((c['rules'], c['equal'], len(c['absent']), c['differ'], len(c['held_only'])),
                         (423, 420, 3, [], 2))
        # as one class they do not fit a local call's 16-bit displacement
        # (the held files are five classes): the session's catalogue/3
        # fails on it (readme/txtstrct.md)
        _ts, failed = espc.compile_text(txtstrct.printed(files['out'][0][1]), 'user')
        self.assertIn('code size', str(failed['context_rule']))

    @unittest.skipUnless(os.environ.get('TXTSTRCT_FULL'), 'TXTSTRCT_FULL=1 runs rule_interpreter (~8 min)')
    def test_rule_interpreter(self):
        # RUNS-NO-ORACLE, headless from the held .init: the five rule
        # phases (12, 13, 14, 5, 6) end; phase 6 leaves gr0-gr30 and 27 arcs
        # up to arc133 (440 s, 2026-12-08); reduced, it is WM6
        ok, out = txtstrct.stage('rule_interpreter')
        self.assertTrue(ok)
        self.assertEqual(highest(out['wm_phase6']), PHASE6)
        with open(WM6, encoding='utf-8') as f:
            self.assertEqual(txtstrct.wm_reduced(out['wm_phase6']), json.load(f)['wm'])


class PrintedStructure(unittest.TestCase):
    """TR-806 PDF p.24 (folio 23), Figure 8 「文章構造解析結果」: the Oki
    authors' own result for the example the archive holds (the editorial of
    1987-10-02, 1002_2; its sentences 1-1 to 1-3 are Figure 2, PDF p.18).
    The working memory psi/txtstrct_wm6.json, which TXTSTRCT_FULL=1 derives
    again with the held rules, is compared with it: RUNS-MATCHES (2026-12-28).
    Injections, OBSERVED 2026-12-28 on a copy of the file, one change each:
    a group's member lost: test_groups; an arc renamed, an arc turned round:
    test_arcs; a sentence no longer 主張文: test_main_sentences; a part lost:
    test_parts; a 連続 group made another kind: test_continuous_groups."""
    PARAGRAPHS = (3, 5, 4, 4, 2, 3, 1, 1, 3, 1, 3, 3, 3, 2)
    # a bracket the figure gives no group name (g23 to g18, g24 to g30) is in
    # the next group named, g26 and g28
    GROUPS = {0: '3_1 3_2', 1: '6_1 6_2', 2: '12_1 12_2', 3: '2_1 2_2', 4: '5_1 5_2', 5: '3_3 3_4',
              6: 'g3 2_3', 7: '1_1 1_2 1_3', 8: '2_4 2_5', 9: '11_2 11_3', 10: '4_3 4_4', 11: '14_1 14_2',
              12: '9_1 9_2', 13: '4_1 4_2', 14: '13_2 13_3', 15: 'g1 6_3', 16: 'g12 9_3', 17: 'g2 12_3',
              18: 'g0 g5', 19: 'g6 g8', 20: 'g13 g10', 21: '11_1 g9', 22: '13_1 g14', 23: 'g7 g19',
              24: '7_1 8_1', 25: 'g16 10_1', 26: 'g23 g18 g20', 27: 'g4 g15', 28: 'g24 g30 g22', 29: 'g21 g17',
              30: 'g25 g29'}
    # name, from, to (the arrow's head)
    ARCS = """例示 2_2 2_1 / 逆接 g3 2_3 / 例示 g8 g6 / 展開 g23 g18 / 前提 g0 g5 / 補足 3_4 3_3 / 背景 4_1 4_2 /
        前提 4_3 4_4 / 根拠 g13 g10 / 逆接 g18 g20 / 補足 5_2 5_1 / 背景 g1 6_3 / 連係 g4 g15 / 前提 9_1 9_2 /
        補足 9_3 g12 / 前提 g16 10_1 / 逆接 g24 g30 / 補足 g9 11_1 / 背景 g21 g17 / 前提 g2 12_3 /
        補足 g29 g25 / 連係 13_1 g14 / 背景 13_2 13_3 / 累加 g30 g22 / 前提 14_1 14_2"""
    MAIN = '3_3 4_2 4_3 4_4 6_3 9_2 10_1 11_1 12_3 13_1 13_3 14_1 14_2'           # 主

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(HERE, 'txtstrct_wm6.json'), encoding='utf-8') as f:
            nodes, cls.arcs = json.load(f)['wm']
        cls.nodes = {n[0]: n for n in nodes}
        # b0 and b99 stand for the text's two ends; b1.. are the sentences
        cls.names = ['0_0'] + ['%d_%d' % (p + 1, k + 1) for p, n in enumerate(cls.PARAGRAPHS) for k in range(n)]

    def name(self, node):
        if node.startswith('gr'):
            return 'g' + node[2:]
        return self.names[int(node[1:])] if int(node[1:]) < len(self.names) else 'end'

    def test_groups(self):
        got = {int(k[2:]): ' '.join(map(self.name, n[2])) for k, n in self.nodes.items() if k.startswith('gr')}
        self.assertEqual(got, self.GROUPS)

    def test_continuous_groups(self):
        # 連続, named under the group in the figure
        got = {int(k[2:]) for k, n in self.nodes.items() if dict(n[1]).get('grp_type') == 'continuous'}
        self.assertEqual(got, {0, 1, 2, 7, 8, 9, 23, 24})

    def test_arcs(self):
        got = set()
        for _, p, x, y in self.arcs:
            p = dict(p)
            x, y = self.name(x), self.name(y)
            if x != '0_0' and y != 'end':               # 転換 from and to the ends: not in the figure
                got.add((p['name'],) + ((y, x) if p['direction'] == 'yx' else (x, y)))
        self.assertEqual(got, {tuple(a.split()) for a in self.ARCS.split('/')})

    def test_main_sentences(self):
        got = [self.name(k) for k, n in sorted(self.nodes.items(), key=lambda kn: (kn[0][0], int(kn[0][1:])
                                               if kn[0][1:].isdigit() else 0))
               if k[0] == 'b' and dict(n[1]).get('stype0') == '主張文']
        self.assertEqual(' '.join(got), self.MAIN)

    def test_parts(self):
        # 序論 g26, 本論1 g27, 本論2 g28, 結論 g11 make 文章
        self.assertEqual([self.name(x) for x in self.nodes['all_sentences'][2]],
                         ['0_0', 'g26', 'g27', 'g28', 'g11', 'end'])


def highest(wm):
    """(the highest gr number, the highest arc number, how many distinct
    of each) named in a phase's working memory"""
    import re
    t = repr(wm)
    g = {int(x) for x in re.findall(r'\bgr(\d+)\b', t)}
    a = {int(x) for x in re.findall(r'\barc(\d+)\b', t)}
    return (max(g), max(a), len(g), len(a))


class Units(unittest.TestCase):
    def test_repeated_head_temporary(self):
        # make_wmdat.esp's `p(LEX1,[No|LINE1],LEX1,[No|LINE1])`: the
        # argument register of a repeated head temporary holds its
        # argument (was: KeyError 'LINE1')
        m = compiled('''class t has
:hd(C, A, B, X, D) :- p(A, B, X, D);
local
p(LEX1,[No|LINE1],LEX1,[No|LINE1]);
end.''')
        call = lambda *a: len(K.call_class_method(m, 'user##t', 'hd', list(a)))
        a, b = A('a'), A('b')
        self.assertEqual(call(a, lst([1, 2]), a, lst([1, 2])), 1)
        self.assertEqual(call(a, lst([1, 2]), b, lst([1, 2])), 0)
        self.assertEqual(call(a, lst([1, 2]), a, lst([1, 3])), 0)

    def test_singleton_argument_kept(self):
        # make_wmdat.esp node_topic_print/3: a new variable with no later
        # use (Topic_part) keeps its argument register until the call (was:
        # argument 1 parked over it, no Topic_flag, no `topic = yes`)
        m = compiled('''class t has
:np(C, L, N, F) :- node_topic_print(F, L, N);
local
node_topic_print(O_fio,Topic_list,Node_name) :-
    exist_topic(Topic_list,Node_name,Topic_flag,Topic_part),
    (   Topic_flag == yes,!, O_fio = Topic_flag ; true );
exist_topic([],_,nil,_) :- !;
exist_topic([[Node_name,_,Topic,_]|Topic_rest],Node_name,yes,Topic) :- !;
exist_topic([_|Topic_rest],Node_name,Topic_flag,Topic_part) :-
    exist_topic(Topic_rest,Node_name,Topic_flag,Topic_part);
end.''')
        L = lst([lst([A('s1'), 1, A('wa'), 2]), lst([A('s2'), 3, A('mo'), 4])])
        got = lambda n: [repr(K.deref(x[2])) for x in K.call_class_method(m, 'user##t', 'np', [L, A(n), K.Var()])]
        self.assertEqual(got('s1'), ['yes'])
        self.assertEqual(got('s2'), ['yes'])
        self.assertTrue(got('s3')[0].startswith('_'))

    def test_cut_and_fail(self):
        # TM-0444: the clause's (in a disjunction, the $or$ clause's) cut,
        # then fail
        m = compiled('''class t has
:cf(C, X) :- q(X);
:cfo(C, X) :- r(X);
local
q(X) :- X == 1, cut_and_fail;
q(X);
r(X) :- (X == 1, cut_and_fail ; true);
r(X);
end.''')
        n = lambda s, x: len(K.call_class_method(m, 'user##t', s, [x]))
        self.assertEqual((n('cf', 1), n('cf', 2)), (0, 1))
        self.assertEqual((n('cfo', 1), n('cfo', 2)), (1, 2))

    def test_add_subtract(self):
        # program-e.tex:7189-7191: add(X, Y, Z), subtract(X, Y, Z)
        m = compiled('''class t has
:ad(C, X, Y, Z) :- add(X, Y, Z);
:sb(C, X, Y, Z) :- subtract(X, Y, Z);
end.''')
        r = lambda s: K.deref(K.call_class_method(m, 'user##t', s, [3, 4, K.Var()])[0][2])
        self.assertEqual((r('ad'), r('sb')), (7, -1))

    def test_double_bytes(self):
        # program-e.tex:926-947: double_bytes#{..} a string of those codes
        m = compiled('''class t has
:db(C, X) :- X = double_bytes#{16#"2149", 16#"2422"};
end.''')
        s = K.deref(K.call_class_method(m, 'user##t', 'db', [K.Var()])[0][0])
        self.assertEqual(s.codes(), [0x2149, 0x2422])

    def test_kanji_atom_is_enter_atom(self):
        # a kanji atom in the source and the atom enter_atom/3 makes from
        # its codes (initial_wm.esp get_token/4) are one atom
        s = K.Str('')
        s.set_codes([espc.jis_code(c) for c in '叙述文'])
        self.assertEqual(espc.atom_text('叙述文'), s.text)
        self.assertEqual(espc.atom_text('stype0'), 'stype0')

    def test_putt_names_and_bare_kanji(self):
        # KNOWN-PLAINTEXT the held 1002_2.init: every variable named, a
        # kanji atom bare, an atom with ASCII brackets quoted
        t = K.Vec([A('f'), K.Var(), A(espc.atom_text('叙述文')), K.Var()])
        u = simpos_files.unparse(K, t)
        self.assertTrue(u.startswith('f(A,') and u.endswith(',B)'), u)
        self.assertNotIn("'", u)
        self.assertEqual(simpos_files.unparse(K, A('a(b)')), "'a(b)'")


class Machine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sess, cls.m = txtstrct.headless_machine()

    def test_enter_atom_codes(self):
        # initial_wm.esp:251-253 `:enter_atom(#symbolizer,Token,Token1)`,
        # Token1 a list of codes
        m = self.m
        m.reset()
        v = K.Var()
        codes = lst([espc.jis_code(c) for c in 'ab'])
        sols = list(m.solve_send(K.ClassRef('simpos##symbolizer'), 'enter_atom',
                                 [v, codes, K.ClassRef('simpos##symbolizer')]))
        self.assertTrue(sols)
        self.assertEqual(K.deref(v), A('ab'))

    def test_get_number_string_radix_10(self):
        # out_ph*.esp inc_gr_id/1 `:get_number_string(#symbolizer, N, 10, S)`
        m = self.m
        m.reset()
        v = K.Var()
        sols = list(m.solve_send(K.ClassRef('simpos##symbolizer'), 'get_number_string',
                                 [42, 10, v, K.ClassRef('simpos##symbolizer')]))
        self.assertTrue(sols)
        self.assertEqual(K.deref(v).text, '42')

    def test_getc_reads_the_file(self):
        # initial_wm.esp get_char1/5: the .init a code at a time
        m = self.m
        m.reset()
        f = K.Var()
        name = K.Str('ctx:org>1002_2.org')
        C = K.ClassRef('simpos##standard_input_file')
        self.assertTrue(list(m.solve_send(C, 'create', [f, name, C])))
        f = K.resolve(f)
        # the file opens with a row of '%': read past it to the first
        # other character, so a getc that does not advance is seen
        t = txtstrct.example_text('1002_2.org')
        n = next(k for k, c in enumerate(t) if c != t[0]) + 1
        held = txtstrct.file_codes(t)[:n]
        got = []
        for _ in range(n):
            m.reset()
            c = K.Var()
            self.assertTrue(list(m.solve_send(f, 'getc', [c, f])))
            got.append(K.deref(c))
        self.assertEqual(got, held)


    def test_character(self):
        # lex.esp:105, :183 is_control/2, :195 to_lowercase/3 (INFERENCE)
        C = K.ClassRef('simpos##character')
        m = self.m

        def small(c):
            m.reset()
            v = K.Var()
            return [K.deref(v) for _ in m.solve_send(C, 'to_lowercase', [c, v, C])]

        def control(c):
            m.reset()
            return bool(list(m.solve_send(C, 'is_control', [c, C])))
        A_ = espc.jis_code('A')
        self.assertEqual([small(c) for c in (A_, A_ + 25, A_ + 26, 0x41, espc.jis_code('a'), 0x2422)],
                         [[espc.jis_code('a')], [espc.jis_code('z')], [], [0x61], [], []])
        self.assertEqual([control(c) for c in (0, 13, 31, 32, 127, A_, 0x2121)],
                         [True, True, True, False, True, False, False])


class Window(unittest.TestCase):
    """an inferior pmacs window (CTX's and the structure display's form):
    where output goes, what next_line/1 does, and the redisplay that
    draws only the rows that differ (standin/inferior_io_form.esp)"""

    def setUp(self):
        self.sess, self.m = txtstrct.headless_machine()
        size = lambda k, a, b: K.Vec([A(k), a, b])
        self.top = self.made('standard_superior_window', [size('size', 500, 260), size('position', 20, 30)])
        self.w = self.made('pmacs_window', [size('size', 470, 200), size('position', 4, 4),
                                            K.Vec([A('superior'), self.top])])
        self.send(self.top, 'activate')
        self.send(self.w, 'activate')
        self.ed = self.send(self.w, 'get_editor', K.Var())[0]
        self.buf = self.send(self.w, 'current_buffer', K.Var())[0]
        self.form = K.deref(self.m.get_slot(self.w, 'inner'))

    def made(self, cls, options):
        return self.send(K.ClassRef('simpos##' + cls), 'create', lst(options), K.Var())[1]

    def send(self, obj, sel, *args):
        """the arguments after the first solution; None: it fails"""
        self.m.reset()
        for _ in self.m.solve_send(obj, sel, list(args) + [obj]):
            return [K.resolve(a) for a in args]
        return None

    def text(self):
        s = self.send(self.buf, 'contents', K.Var())[0]
        return ''.join('\n' if c == 10 else chr(c - 0x2300 if c >> 8 == 0x23 else c) for c in s.codes())

    def frame(self):
        return repr(list(self.sess.dev.frame.rows))

    @staticmethod
    def string(t):
        s = K.Str('')
        s.set_codes([10 if c == '\n' else espc.jis_code(c) for c in t])
        return s

    def step(self, k, s, code):
        if k in ('putl', 'putf'):
            self.send(self.w, k, self.string(s))
        elif k == 'nl':
            self.send(self.w, 'putc', 10)
        elif k == 'typed':
            self.send(self.buf, 'insert_code', code)
        elif k == 'rub':
            self.send(self.ed, 'goto_end')
            self.send(self.ed, 'delete_backward_character')
        else:
            self.send(self.ed, k)
        self.send(self.buf, 'redisplay')

    WORDS = ['abc', 'rule ', '文章構造', 'x' * 70, '', 'a\nb', '構' * 45]

    def test_next_line_makes_the_line(self):
        # str_dsp.esp:489-508: sentence k on line 2k - 1 by goto_beginning
        # and 2k - 2 next_line/1, one line written each time, as the held
        # print_node/5 writes it: putf/2 of the text, then putl(Pmacs,"")
        # (the same newline in either putl/2 order).  It succeeds once (what
        # the held clauses fail back into must not add lines)
        for y, s in ((0, 'p'), (2, 'q'), (4, 'r')):
            self.send(self.ed, 'goto_beginning')
            for _ in range(y):
                self.assertIsNotNone(self.send(self.ed, 'next_line'))
            self.send(self.w, 'putf', self.string(s))
            self.send(self.w, 'putl', self.string(''))
        self.assertEqual(self.text(), 'p\n\nq\n\nr\n')
        for place in ('goto_beginning', 'goto_end'):
            self.send(self.ed, place)
            self.m.reset()
            self.assertEqual(len(list(self.m.solve_send(self.ed, 'next_line', [self.ed]))), 1, place)

    def test_lines_around_the_gap(self):
        # the line's start, end and column wherever the buffer's gap is:
        # every position of a text against the text itself, the gap put
        # at each of its places by a code typed there and rubbed out
        t = 'ab\n\ncde\nf'
        self.send(self.w, 'putf', self.string(t))
        for gap in range(len(t) + 1):
            self.send(self.buf, 'move_to', gap)
            self.send(self.buf, 'insert_code', espc.jis_code('x'))
            self.send(self.buf, 'delete', gap, gap + 1)
            for p in range(len(t) + 1):
                start = t.rfind('\n', 0, p) + 1
                end = t.find('\n', p) if '\n' in t[p:] else len(t)
                got = []
                for sel in ('beginning_of_line', 'end_of_line'):
                    self.send(self.buf, 'move_to', p)
                    self.send(self.buf, sel)
                    got.append(self.send(self.buf, 'current_position', K.Var())[0])
                self.send(self.buf, 'move_to', p)
                got.append(self.send(self.buf, 'column', K.Var())[0])
                self.assertEqual(got, [start, end, p - start], (gap, p))
        self.assertEqual(self.text(), t)

    def test_output_goes_to_the_point(self):
        # str_dsp.esp:991-994, 908-915: end_of_line/1 of a line above the
        # last, then putf/2 there; putc/2, putl/2 and putb/3 the same
        self.send(self.w, 'putl', self.string('ab'))
        self.send(self.w, 'putl', self.string('cd'))
        self.send(self.ed, 'goto_beginning')
        self.send(self.ed, 'end_of_line')
        self.send(self.w, 'putf', self.string('1'))
        self.send(self.w, 'putc', espc.jis_code('2'))
        self.send(self.w, 'putb', self.string('345'), 1)
        self.send(self.w, 'putl', self.string('4'))
        # putl/2 writes its newline first (docs/simpos/putl_order.md): `4`
        # starts a line of its own, none at the buffer's start
        self.assertEqual(self.text(), 'ab123\n4\ncd')

    def test_frames_as_before(self):
        # output at the end of the text, scrolling: after each of 60 steps
        # the frame is the one the stand-in drew before the redisplay was
        # changed (FRAMES: made with commit 249903ec's stand-ins)
        import random
        R = random.Random(5)
        seen = []
        for _ in range(60):
            k = R.choice(['putl', 'putf', 'putl', 'rub', 'nl', 'typed'])
            s = R.choice(self.WORDS)
            self.step(k, s, R.choice([65, 0x3021, 10]) if k == 'typed' else 0)
            seen.append(hashlib.md5(self.frame().encode()).hexdigest()[:10])
        self.assertGreater(len(set(seen)), 40)
        self.assertEqual(hashlib.md5(' '.join(seen).encode()).hexdigest(), FRAMES)

    def test_only_rows_that_differ(self):
        # anywhere in the text: the frame is the one the whole window
        # drawn again gives
        import random
        R = random.Random(9)
        for i in range(60):
            k = R.choice(['putl', 'putf', 'goto_beginning', 'next_line', 'end_of_line', 'backward_character',
                          'delete_character', 'putf', 'goto_end'])
            self.step(k, R.choice(self.WORDS), 0)
            got = self.frame()
            self.send(self.form, 'redraw')
            self.assertEqual(got, self.frame(), (i, k))

    def test_a_write_draws_its_row(self):
        # five lines, then a code at the end of the first: that row's
        # glyphs are sent, no other row's
        for _ in range(5):
            self.send(self.w, 'putl', self.string('abcd'))
        self.send(self.ed, 'goto_beginning')
        self.send(self.ed, 'end_of_line')
        glyphs = []
        key = ('simpos##bitmap_display', 'class', 'glyph', 6)
        model = self.m.models[key]
        self.m.models[key] = lambda m: (glyphs.append(1), model(m))[1]
        self.addCleanup(self.m.models.__setitem__, key, model)
        self.send(self.w, 'putf', self.string('z'))
        self.assertEqual(len(glyphs), 5)

    def test_long_output_costs_its_line(self):
        # a line added to a long text is laid out alone: as many steps
        # after 200 lines as after 40 (the window is full at both)
        cost = []
        for i in range(201):
            self.send(self.w, 'putl', self.string('%03d' % i))
            cost.append(self.m.steps)          # since send's reset()
        self.assertLess(cost[200], cost[40] * 1.2, (cost[40], cost[200]))

    def test_resized(self):
        # another size: no row of the old size is left, on the screen or
        # in what a redraw draws
        for i in range(12):
            self.send(self.w, 'putl', self.string('row %02d' % i))
        for h in (100, 200):
            self.send(self.w, 'set_size', 470, h)
            self.send(self.w, 'putl', self.string('at %d' % h))
            rows = [K.deref(e.args[0]) for e in items(self.m.get_slot(self.form, 'text_rows'))]
            self.assertEqual(len(rows), len(set(rows)))
            got = self.frame()
            self.send(self.form, 'redraw')
            self.assertEqual(got, self.frame(), h)
            self.assertLess(max(rows), h // 13)

    def test_overlapping_windows(self):
        # two windows of one superior, one over the other: a write brings
        # the one written to the front whole, its frame too (PAPYRUS's
        # proof panes), as the whole window drawn again gives
        size = lambda k, a, b: K.Vec([A(k), a, b])
        other = self.made('pmacs_window', [size('size', 300, 90), size('position', 40, 30),
                                           K.Vec([A('superior'), self.top])])
        self.send(other, 'activate')
        for i in range(8):
            w = (self.w, other)[i // 2 % 2]
            self.send(w, 'putl', self.string('row %d' % i))
            got = self.frame()
            self.send(K.deref(self.m.get_slot(w, 'inner')), 'redraw')
            self.assertEqual(got, self.frame(), i)

    def test_view_follows_the_point(self):
        # more lines than the window holds: the last are shown while the
        # point is at the end, the first after goto_beginning/1 (OURS, as
        # pmacs_display.esp's)
        for i in range(30):
            self.send(self.w, 'putl', self.string('%02d' % i))
        rows = lambda: sorted((r, c) for r, c in (
            (K.deref(e.args[0]), ''.join(chr(K.deref(x) - 0x2300) for x in items(e.args[1].args[0])))
            for e in items(self.m.get_slot(self.form, 'text_rows'))) if c)
        self.assertEqual(rows()[-1][1], '29')
        self.assertNotEqual(rows()[0][1], '00')
        self.send(self.ed, 'goto_beginning')
        self.send(self.buf, 'redisplay')
        self.assertEqual(rows()[0], (0, '00'))


def items(t):
    t = K.deref(t)
    while isinstance(t, K.Cons):
        yield K.deref(t.args[0])
        t = K.deref(t.args[1])


if __name__ == '__main__':
    unittest.main()
