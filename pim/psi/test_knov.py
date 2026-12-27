#!/usr/bin/env python3
"""KNOV, the Knowledge Verification System (IFS No.21, kbms-clp/simpos/
knov.tar.Z, ICOT 1992) on kl0 with the SIMPOS stand-ins: psi/knov.py,
docs/apps_plan.md §4, psi/readme/knov.md.

The session (psi/knov.py run): the system menu's KNOV item, then in its
window the manual's steps (manual.j §4.2.2) with example A's files.  The
manual's screen figures are the oracles, read from the held manual.j in
memory at run time; this file pins only ASCII fragments and counts of
KNOV's output (the archive's text is not in the repository) and names
the few characters the normalisation maps:
  - Fig. 4-5 (初期設定経過表示画面): every line, in order, in message
    window 0;
  - Fig. 4-13 (仮説表示画面): every line, in order, in message window 4
    (the hypothesis counts 101 / 59 / 42 / 58 / 1 / 0, the succeeded ID
    105 and its rule);
  - Fig. 4-15 (仮説表示画面の例, the ATMS): every line, in order, in
    message window 4 (21 nodes, node#1-7 printed).
Listed differences, normalised before comparing (psi/readme/knov.md): the
manual's `bc線11`, `ab線11`, `ab線21` are db.db's `bc線1l`, `ab線1l`,
`ab線2l` (a lower-case L: the manual's font, or its typist); the manual
has a space where the program writes `〓` (a JIS cell the manual's
printer did not have, INFERENCE), and `[ ]` where it writes `【 】`; a
manual line ending in `...` or `>` is a prefix.  Widths and spaces are
not compared (NFKC, spaces removed).
推論, 矛盾検出 and the database Modify run once each; Figs. 4-17 to 4-20
print XX for their values (no oracle): RUNS-NO-ORACLE, their output
pinned.

Units: the KL0 rows, reader, writer and stand-in methods KNOV needed,
each against its source (labels in the code).

Injections, OBSERVED 2026-12-09 (python3 tools/inject_run.py
tools/injections/knov.json; 15 of 15 caught, each failed set as listed
there; tap_from_now is caught by the session only: test_standins sticks
its tap on an empty list):
  relative_cut_own_level        test_level_cuts
  absolute_cut_no_fail          test_fig_4_13_hypotheses, test_fig_4_15_atms,
                                test_infer_contra_modify, test_level_cuts,
                                test_verification
  relative_cut_and_fail_level_1 test_level_cuts
  level_constant                test_fig_4_13_hypotheses, test_fig_4_15_atms,
                                test_infer_contra_modify, test_level_cuts,
                                test_verification
  xor_as_or                     test_ends, test_fig_4_13_hypotheses,
                                test_fig_4_15_atms, test_infer_contra_modify,
                                test_verification, test_xor_vector_tail
  vector_tail_from_0            test_ends, test_fig_4_13_hypotheses,
                                test_fig_4_15_atms, test_infer_contra_modify,
                                test_verification, test_xor_vector_tail
  reader_no_kanji_in_atoms      test_ends, test_fig_4_13_hypotheses,
                                test_fig_4_15_atms, test_fig_4_5_setup,
                                test_infer_contra_modify,
                                test_reader_kanji_atoms,
                                test_unparse_unquoted, test_verification
  full_stop_not_an_atom         test_fig_4_13_hypotheses, test_fig_4_15_atms,
                                test_fig_4_5_setup, test_read_one_full_stop,
                                test_verification
  array_zero_fill               test_ends, test_fig_4_13_hypotheses,
                                test_fig_4_15_atms, test_fig_4_5_setup,
                                test_infer_contra_modify, test_standins,
                                test_verification
  tap_from_now                  test_ends, test_fig_4_13_hypotheses,
                                test_fig_4_15_atms, test_fig_4_5_setup,
                                test_infer_contra_modify, test_verification
  menu_two_clear_buffers        test_ends, test_infer_contra_modify
  input_position_not_kept       test_ends, test_fig_4_13_hypotheses,
                                test_fig_4_15_atms, test_infer_contra_modify,
                                test_verification
  sheet_off_after_hand_back     test_ends, test_fig_4_13_hypotheses,
                                test_fig_4_15_atms, test_fig_4_5_setup,
                                test_infer_contra_modify, test_verification
  unquote_ignored               test_fig_4_13_hypotheses, test_fig_4_15_atms,
                                test_fig_4_5_setup, test_unparse_unquoted
  refute_cells_only             test_ends, test_fig_4_13_hypotheses,
                                test_fig_4_15_atms, test_infer_contra_modify,
                                test_verification
"""
import json
import os
import re
import subprocess
import sys
import unicodedata
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import espc  # noqa: E402
import kl0 as K  # noqa: E402
import knov  # noqa: E402

LIMIT = 300      # s for the whole session (about 45 s, 2026-12-09)
_RUN = {}


def session():
    """(stop, report) of the whole session, run once in a child process
    killed after LIMIT s (CHAL's form, psi/test_chal.py)"""
    if 'all' not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'knov.py'), 'run', '--report']
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN['all'] = ('timeout', {})
            return _RUN['all']
        lines = p.stdout.split('\n')
        if p.returncode != 0 or len(lines) < 2 or not lines[1].startswith('report: '):
            _RUN['all'] = ('crashed: %s' % p.stderr[-500:], {})
        else:
            _RUN['all'] = (lines[0][len('stop: '):], json.loads(lines[1][len('report: '):]))
    return _RUN['all']


def norm(line):
    """a line as compared (the module doc's listed differences)"""
    s = unicodedata.normalize('NFKC', line)
    s = s.replace('〓', '').replace('【', '[').replace('】', ']')
    s = re.sub(r'線([12])1', r'線\1l', s)
    return re.sub(r'\s+', '', s)


def figure(n):
    """the right-hand panel's lines of manual.j's figure N (e.g. '4-13'),
    normalised, blank ones left out"""
    t = knov.text('manual.j')
    i = t.index('図%s ' % n)
    j = t.rindex('┏', 0, i)
    out = []
    for ln in t[j:i].split('\n'):
        if '│' in ln:
            s = norm(ln.split('│', 1)[1].rstrip().rstrip('┃'))
            if s:
                out.append(s)
    return out


def missing(fig, text):
    """the lines of FIG not found, in order, among TEXT's lines (a line
    ending in ... or > is a prefix)"""
    ours = [norm(x) for x in text.split('\n')]
    ours = [x for x in ours if x]
    k, out = 0, []
    for want in fig:
        pre = want[:-3] if want.endswith('...') else want if want.endswith('>') else None
        for j in range(k, len(ours)):
            if ours[j] == want or (pre is not None and ours[j].startswith(pre)):
                k = j + 1
                break
        else:
            out.append(want)
    return out


def compiled(src):
    ts, failed = espc.compile_text(src, 'user')
    assert not failed and not ts[0].refusals, (failed, ts[0].refusals)
    return K.Machine(espc.library(ts))


_STANDINS = []


def with_standins(src):
    """a machine with the SIMPOS stand-ins and SRC's class"""
    if not _STANDINS:
        _STANDINS.extend(espc.standins())
    ts, failed = espc.compile_text(src, 'user')
    assert not failed and not ts[0].refusals, (failed, ts[0].refusals)
    lib = K.load_six()
    for t in _STANDINS + ts:
        lib.add(t)
    return K.Machine(lib)


def solutions(m, sel, n):
    return [[K.resolve(x) for x in r] for r in K.call_class_method(m, 'user##t', sel, [K.Var() for _ in range(n)])]


class Package(unittest.TestCase):
    def test_compiles(self):
        # INSTALL 3.1's 39 .esp (KNOV's 25, APRICOT/0's 14) and example
        # A's prim.esp: 40 classes; the one drop is kb_m.esp's slip
        # (psi/knov.py's doc), nothing failed or refused
        ts, rep = knov.compile_package()
        self.assertEqual(len(ts), 40)
        self.assertEqual(rep['dropped'], list(knov.EXPECTED_DROPS))
        self.assertEqual((rep['failed'], rep['refused']), ({}, []))


class Session(unittest.TestCase):
    def test_ends(self):
        # 終了's yes ends KNOV's process; every stage of the script ran
        stop, r = session()
        self.assertIn('has ended', stop)
        self.assertEqual(r['stages'], [n for n, _ in knov.script()])

    def test_title_kanji_dots(self):
        # the window's title (kvs_win.esp, font:kanji_16.font) read back
        # from the frame's dots against kanji_16's glyphs (2026-12-09,
        # psi/kanji_font.py): the font file is loaded, its glyphs drawn
        # at the JIS codes of the title string
        stop, r = session()
        self.assertEqual((r.get('title') or '').strip(), '知識検証支援システム')

    def test_fig_4_5_setup(self):
        _stop, r = session()
        self.assertEqual(missing(figure('4-5'), r['windows']['0']), [])

    def test_fig_4_13_hypotheses(self):
        _stop, r = session()
        fig = figure('4-13')
        self.assertTrue(any('=101' in x and '=59' in x and '=42' in x for x in fig))   # the oracle is read
        self.assertEqual(missing(fig, r['windows']['4']), [])

    def test_fig_4_15_atms(self):
        _stop, r = session()
        fig = figure('4-15')
        self.assertTrue(any('node#7' in x and '[37,70,104]' in x for x in fig))
        self.assertEqual(missing(fig, r['windows']['4']), [])
        # the 21 nodes the header counts (the manual prints 7)
        self.assertEqual(len(re.findall(r'node#\d+', r['windows']['4'])), 21)

    def test_verification(self):
        # §4.2.2.4: 検証 with tc4.tst finds rule1 ID 24 inconsistent;
        # 仮説生成 is answered y. (set_input_position/1: the prompt is not
        # read back) and one hypothesis set is made ([1])
        _stop, r = session()
        w = [norm(x) for x in r['windows']['1'].split('\n')]
        self.assertTrue(any(x.endswith('ID=24succeed.') for x in w))
        self.assertTrue(any(x.endswith('?-y.') for x in w))
        self.assertTrue(any(x.endswith('[1]***') for x in w))

    def test_infer_contra_modify(self):
        # RUNS-NO-ORACLE (Figs. 4-17 to 4-20 print XX): pinned as run
        _stop, r = session()
        w3 = [norm(x) for x in r['windows']['3'].split('\n')]
        self.assertTrue(any(x.endswith(':[r24]') for x in w3))         # 推論: no rule succeeds for r24
        self.assertEqual([x.split('ID=')[1].split(':')[0][:4] for x in w3 if 'ID=' in x], ['2002', '2005'])
        # Fig. 4-9's dialogue: what was typed after each prompt, and the
        # added row read back by Refer 2
        w2 = [x for x in (norm(y) for y in r['windows']['2'].split('\n')) if x]
        self.assertEqual([x.split('>', 1)[1] for x in w2 if '>' in x], ['[a,b,c,d].', 'end.', 'a.', 'end.'])
        self.assertIn('[a,b,c,d]', w2)
        # FINDING: the first Modify needs Exit twice (psi/knov.py script):
        # its end message is written twice, the last two lines
        w0 = [x for x in (norm(y) for y in r['windows']['0'].split('\n')) if x]
        self.assertEqual(w0[-1], w0[-2])
        self.assertNotEqual(w0[-2], w0[-3])


class Units(unittest.TestCase):
    def test_level_cuts(self):
        # relative_cut/1 (pmi d9) from a $or$ cuts its caller's clause too
        # (TM-388 4.6 p.112); `!` there cuts the $or$ alone (p.111);
        # absolute_cut_and_fail/1 (pmi da) to a level/1 (blt 81) depth
        # cuts that call's alternatives and fails
        m = compiled('''class t has
:rc(C, X) :- p(X);
:pc(C, X) :- pp(X);
:ac(C, X) :- a(X);
:lv(C, L, M) :- level(L), deeper(M);
local
p(X) :- (X = a, relative_cut(1) ; X = b);
p(c);
pp(X) :- (X = a, ! ; X = b);
pp(c);
a(X) :- level(L), q(L, X);
a(z);
q(L, X) :- X = a, absolute_cut_and_fail(L);
q(_, b);
deeper(M) :- level(M);
end.''')
        A = K.Atom
        # relative_cut_and_fail(2) (assum_n.esp:295): from a $or$, the
        # caller's caller's alternatives too; (1): the caller's only
        m2 = compiled('''class t has
:r2(C, X) :- p2(X);
:r1(C, X) :- p1(X);
local
p2(X) :- q2(X);
p2(z);
q2(X) :- (X = a, relative_cut_and_fail(2) ; X = b);
q2(c);
p1(X) :- q1(X);
p1(z);
q1(X) :- (X = a, relative_cut_and_fail(1) ; X = b);
q1(c);
end.''')
        self.assertEqual(solutions(m2, 'r2', 1), [])
        self.assertEqual(solutions(m2, 'r1', 1), [[A('z')]])
        self.assertEqual(solutions(m, 'rc', 1), [[A('a')]])
        self.assertEqual(solutions(m, 'pc', 1), [[A('a')], [A('c')]])
        self.assertEqual(solutions(m, 'ac', 1), [])
        ((l, d),) = solutions(m, 'lv', 2)
        self.assertEqual(d, l + 1)

    def test_xor_vector_tail(self):
        # blt 52 xor/3, blt 31 vector_tail/3 (kl0_opcodes.tsv)
        m = compiled('''class t has
:xo(C, Z) :- xor(5, 3, Z);
:vt(C, T) :- vector_tail({a, b, c}, 1, T);
end.''')
        self.assertEqual(solutions(m, 'xo', 1), [[6]])
        self.assertEqual(repr(solutions(m, 'vt', 1)[0][0]), '{b,c}')

    def test_reader_kanji_atoms(self):
        # db.db's `bc線1l`: an atom whose name has a JIS cell and ends in
        # letters (esp_reader's atom token)
        import esp_reader
        (t,) = esp_reader.read_terms(K, 'db(type,bc<4073>1l,line,on). ')
        self.assertEqual([type(a).__name__ for a in t.args], ['Atom'] * 5)
        self.assertEqual(t.args[2].name, 'bc<4073>1l')     # {db, type, bc線1l, ...}

    def test_read_one_full_stop(self):
        # fman.esp:50 puts ". " before the file's text: a full stop with no
        # term reads as the atom '.', so the first rule is not swallowed
        import mendels_simpos as MS
        (t, rest) = MS.read_one(K, '. rule2(a). ')
        self.assertEqual((t, rest), (K.Atom('.'), 'rule2(a). '))

    def test_unparse_unquoted(self):
        # unquote_atom/1 (kvs_win.esp): atoms written bare.  A lower-case
        # name with a two-byte character in it is bare either way since
        # cbcdss (2026-12-27: its held Aircon6.anal, simpos_files.PUTT_NAME)
        import esp_reader
        import simpos_files
        (t,) = esp_reader.read_terms(K, 'db(type,bc<4073>1l). ')
        self.assertEqual(simpos_files.unparse(K, t, who='x'), 'db(type,bc<4073>1l)')
        q = K.Vec([K.Atom('db'), K.Atom('a b')])
        self.assertEqual(simpos_files.unparse(K, q, who='x'), "db('a b')")
        self.assertEqual(simpos_files.unparse(K, q, who='x', quote=False), 'db(a b)')
        self.assertEqual(simpos_files.unparse(K, t, who='x', quote=False), 'db(type,bc<4073>1l)')

    def test_standins(self):
        # array: an element not put is '$$void' (rule_net.esp:46/69/119),
        # size/2 and count/2 the length; list stick_tap/2 reads what is
        # added later; cascade: a list per index; list get_at/3, in/2
        m = with_standins('''class t has
:arr(C, V, N, M) :- :create(#array, A, 3), :put_at(A, x, 1), :get_at(A, V, 0), :size(A, N), :count(A, M);
:tap(C, Xs) :- :create(#list, L), :stick_tap(L, T), :add_last(L, a), :add_last(L, b), taps(T, Xs);
:cas(C, F, N, Xs) :- :create(#cascade, K, 3), :add_last(K, p, 2), :add_first(K, q, 2),
        :get_first(K, F, 2), :count(K, N, 0), :get_contents(K, Xs, 2);
:lst(C, X, Y) :- :create(#list, L), :add_last(L, a), :add_last(L, b), :get_at(L, X, 1),
        ( :in(L, b), Y = yes ; Y = no );
local
taps(T, [X | Xs]) :- :get(T, X), !, taps(T, Xs);
taps(_, []);
end.''')
        A = K.Atom
        self.assertEqual(solutions(m, 'arr', 3), [[A('$$void'), 3, 3]])
        self.assertEqual(repr(solutions(m, 'tap', 1)[0][0]), '[a,b]')
        ((f, n, xs),) = solutions(m, 'cas', 3)
        self.assertEqual((f, n, repr(xs)), (A('q'), 0, '[q,p]'))
        self.assertEqual(solutions(m, 'lst', 2)[0], [A('b'), A('yes')])


if __name__ == '__main__':
    unittest.main()
