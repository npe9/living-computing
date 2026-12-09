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
    it headless (about 8 minutes) and pins what it left.

Units: the compiler, writer and machine rules the run needed, each
against its source (labels in the code).

Injections, OBSERVED 2026-12-08 (python3 tools/inject_run.py
tools/injections/txtstrct.json; 14 of 14 caught, each failed set as
listed there):
  head_temporary_free       setUpClass, test_compiles_whole, test_make_txt,
                            test_make_wmdata, ..._from_the_held_txt,
                            test_repeated_head_temporary
  singleton_argument_free   test_make_wmdata, ..._from_the_held_txt,
                            test_singleton_argument_kept
  cut_and_fail_no_cut       test_cut_and_fail
  add_as_minus              test_add_subtract
  double_bytes_reversed     test_double_bytes
  atom_text_raw             test_make_txt, test_make_wmdata, ..._from_the_held_txt
  putt_singletons_unnamed   test_make_wmdata, ..._from_the_held_txt,
                            test_putt_names_and_bare_kanji
  kanji_atom_quoted         test_make_wmdata, ..._from_the_held_txt,
                            test_putt_names_and_bare_kanji
  template_kanji_undecoded  test_make_txt, test_make_wmdata, ..._from_the_held_txt
  getc_stays                test_getc_reads_the_file
  enter_atom_no_codes       test_enter_atom_codes
  radix_10_not_plain        test_get_number_string_radix_10
  text_field_not_keyed      test_make_txt, test_make_wmdata
  input_not_shared          test_make_txt, test_make_wmdata
"""
import json
import os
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
_RUN = {}


def session(upto='make_wmdata'):
    """(stop, report) of the session to UPTO, run once in a child process
    killed after LIMIT s (CHAL's form, psi/test_chal.py)"""
    if upto not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'txtstrct.py'), 'run']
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

    @unittest.skipUnless(os.environ.get('TXTSTRCT_FULL'), 'TXTSTRCT_FULL=1 runs rule_interpreter (~8 min)')
    def test_rule_interpreter(self):
        # RUNS-NO-ORACLE, headless from the held .init: the five rule
        # phases (12, 13, 14, 5, 6) end; phase 6 leaves gr0-gr30 and 27 arcs
        # up to arc133 (440 s, 2026-12-08). The live session stops before
        # this command: the struct display that follows it redraws the
        # whole buffer per inserted line (2.16 million glyph/6 sends in
        # 300 s), listed in psi/readme/txtstrct.md.
        ok, out = txtstrct.stage('rule_interpreter')
        self.assertTrue(ok)
        self.assertEqual(highest(out['wm_phase6']), PHASE6)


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


if __name__ == '__main__':
    unittest.main()
