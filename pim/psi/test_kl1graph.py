#!/usr/bin/env python3
"""kl1graph (IFS No.7, ICOT's graphical KL1 programming environment "PP")
on PIMOS and SIMPOS together (psi/kl1graph.py, milestone K1, 2026-12-02;
psi/readme/kl1graph.md).

The install (README:19-23, INSTALL): the 12 .kl1 compiled by PIMOS's own
compiler on the model, from the shell's prompt (PROMPT.pkl), with
`setenv task:package=work` then `compile([...])`; 12/12 "Compile
Succeeded", 0 errors, 294,020,498 PIMOS instructions (1188 s).  Summary
pinned in psi/kl1graph_tapes/install.json (the window itself not kept: it
quotes the held sources).  The 8 .esp are compiled by psi/espc.py into
the package `user` (window.kl1:16 names user##pp_window_mnger): 22
classes, 0 failed, 0 items dropped, 18 predicates refused (62 before
2026-12-03: blt 15 structure/1 witnessed, and a local '=:='/3 no longer
taken for the comparison; ghc_exec io/4 had been refused, and the
pinned run's PP job was in fact aborted, readme kl1graph.md "The stop").

The run: PIMOS from the install's machine, `pp:pp` typed
(ppuserman.tex:29-30); the PSI side scripted (kl1graph.ACTIONS): the
system button (ppuserman.tex:38-39), define_clause in the "PP command"
menu (:65-66), a click to select the system window, the clause window's
`W` (textual input) button (:313-315), and the manual's own clause
(code2.ps, PRINTED) typed with RETURN (:316-318).  PIMOS's KL1 model lays
the clause out and the PSI draws it: head, guard, body1-3 and their links
(docs/simpos/screens/kl1graph_5_clause_graph.png).  Then the system button
again and `run` (:320-321): the queue window of Figure 7-1, five buttons
along its top, S and A at its right (kl1graph_7_queue_window.png).

Milestone K2 (2026-12-03, §5.3-5.5 and §7.1-7.2): Figure 7.1-1's goal
drawn in the queue window by the graphic editor's clicks
(kl1graph.figure_7_1_actions, positions INFERENCE from fig13.ps and
map.kl1's areas): data 1 2 3 4 and 100 (graph menu `atomic`,
kl1graph_8_graph_menu.png; double click and the name window,
kl1graph_9_name_window.png), the list `[...]` with four in-args, the goal
pred with two in-args and one out-arg, six linklines
(kl1graph_10_figure_7_1_1.png).  The held executor has no clause for pred
(run.esp, HELD-SOURCE), so the held demo_app goal is drawn left of it
(kl1graph_11_demo_app.png); step 1 (the S button) reduces demo_app to
append and result, redrawn by PIMOS with pred marked as the head
(kl1graph_12_step_1.png).  The stop, at step 2: the held layout puts
result leftmost, so the queue is result, first(pred), append; exec.esp
trans/2 strips `first` from the first goal only, and the redraw names the
goal first(first(pred)): queue_window draw/4 calls get_atom_string on
first(pred) (kl1graph_13_stop.png).  That refused until 2026-12-10;
since owner decision 4 (psi/readme/fuzclust.md) it fails: draw/4 fails
past its cut, the PSI answers the redraw with fep#abnormal (status 5),
PIMOS's window:window1/6 has no clause for `abnormal` ("Reduction failure
occurred", Job 2 aborted, back at Shell>>), and every process waits.  The
screen is the same.  171 exchanges (the first 169 the 2026-12-03 tape's,
byte for byte), 2,899,024 PIMOS instructions.  The tape, psi/kl1graph_tapes/clause.json, was recorded by

    python3 -I psi/kl1graph.py live COMPILED.pkl --record psi/kl1graph_tapes/clause.json

(COMPILED.pkl: `kl1graph.py install PROMPT.pkl COMPILED.pkl`, ~20 min).
The live run is opt-in (KL1GRAPH_LIVE=COMPILED.pkl, about 100 s); the
replay feeds the PSI side PIMOS's packets and checks each packet the PSI
sends; its screen at each step equals the committed PNGs.

Injections, OBSERVED (2026-12-03, pim-inject-run, 13/13 caught; the
documented set is each injection's failed tests; spec
tools/injections/kl1graph.json, python3 tools/inject_run.py ...):
  espc_move: espc.py call/2 without the placed-argument mark (the
    2026-12-02 fix) -> Compile.test_espc_repeated_argument,
    Units.test_pred_parse_runaway, Run.test_replay, Run.test_shots
  clause_ops: CLAUSE_OPS `|` at xfy 1100 (below `:-`) -> Units.test_clause_read,
    Units.test_pred_parse_runaway, Run.test_replay, Run.test_shots
  object_string: get_object_string/3 without the `$` -> Units.test_object_string,
    Run.test_replay, Run.test_shots
  write_button: WRITE_BUTTON_AT 50 dots lower (the `M` button) ->
    Run.test_replay, Run.test_shots
  graph_width: as_graphics draw_graph/5 with an unbound width as 2 ->
    Run.test_replay, Run.test_shots (K1: test_shots only; the final
    screen is no longer the queue window over the graph)
  superior_key: pmacs_window superior_key/2 without the passing over ->
    Run.test_replay, Run.test_shots
  structure_op: kl0 op_structure always failing -> Units.test_structure,
    Run.test_replay, Run.test_shots
  compare_arity: espc refusing every '=:=' call, any arity ->
    Install.test_esp_compiled, Units.test_local_compare_arity,
    Run.test_replay, Run.test_shots
  heap_limit: HEAP_LIMIT 50M (the sweep's) -> Units.test_heap_limit (the
    live run's `heap full`, not in the replay)
  double_click: coordinator click/4 for `ll` not matched -> Run.test_replay,
    Run.test_shots
  input_inherited: standard_io_window not passing input_to superior to its
    form -> Run.test_replay, Run.test_shots
  popup_select: the name window activated without being selected ->
    Run.test_replay, Run.test_shots
  menu_item: MENU_ITEM atomic at the `[...]` row -> Run.test_replay,
    Run.test_shots
  (Not kept, K1: draw_graph/5 drawn closed, Close 1, was NOT caught: the
  held callers repeat the first point last, so closing adds nothing.)
"""
import hashlib
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import espc  # noqa: E402
import esp_reader  # noqa: E402
import kl0 as K  # noqa: E402
import kl1graph as G  # noqa: E402
import kl1graph_simpos  # noqa: E402

TAPES = os.path.join(HERE, 'kl1graph_tapes')
SCREENS = os.path.join(HERE, '..', 'docs', 'simpos', 'screens')

# shot index (kl1graph.PsiSide.shots: one before each action, then the
# stop) -> its committed PNG.  Shot 3 (before the W click) equals shot 4.
# Shot 5, before the second system button click, is the clause graph.
SHOTS = {0: 'kl1graph_1_first_screen.png', 1: 'kl1graph_2_pp_command_menu.png',
         2: 'kl1graph_3_clause_window.png', 4: 'kl1graph_4_textual_input.png',
         5: 'kl1graph_5_clause_graph.png', 6: 'kl1graph_6_run_menu.png',
         7: 'kl1graph_7_queue_window.png', 9: 'kl1graph_8_graph_menu.png',
         11: 'kl1graph_9_name_window.png', 57: 'kl1graph_10_figure_7_1_1.png',
         60: 'kl1graph_11_demo_app.png', 61: 'kl1graph_12_step_1.png',
         62: 'kl1graph_13_stop.png'}

# kl1graph.ACTIONS' names, all given (pinned, not read from ACTIONS)
GIVEN = (['system_button', 'define_clause', 'select', 'write_button', 'clause_typed',
          'system_button_2', 'run']
         + [w % n for n in ('d1', 'd2', 'd3', 'd4', 'd100')
            for w in ('goal_%s', 'menu_%s', 'atomic_%s', 'name_%s', 'named_%s')]
         + ['goal_list', 'menu_list', 'list', 'list_arg1', 'list_arg2', 'list_arg3',
            'list_arg4', 'goal_pred', 'name_pred', 'named_pred', 'pred_in1', 'pred_in2',
            'pred_out']
         + [w % n for n in ('d1', 'd2', 'd3', 'd4', 'list', 'd100')
            for w in ('link_%s', 'linked_%s')]
         + ['goal_demo', 'name_demo', 'named_demo', 'step_1', 'step_2'])

_REPLAY = []


def replayed():
    if not _REPLAY:
        _REPLAY.append(G.replay(os.path.join(TAPES, 'clause.json')))
    return _REPLAY[0]


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Install(unittest.TestCase):
    def test_install_pinned(self):
        with open(os.path.join(TAPES, 'install.json')) as f:
            d = json.load(f)
        self.assertEqual(d['typed'], G.install_lines())
        self.assertEqual(sorted(d['modules']), sorted(G.KL1_FILES))
        self.assertEqual(set(d['modules'].values()), {'ok'})
        self.assertEqual(d['errors'], 0)
        self.assertEqual(d['instructions'], 294020498)

    def test_esp_compiled(self):
        ts, rep = G.compile_esp()
        self.assertEqual(len(ts), 22)
        self.assertEqual(rep['failed'], {})
        self.assertEqual(rep['dropped'], [])
        # 18 -> 9 with CHAL's espc rules (2026-12-08; psi/readme/
        # kl1graph.md step 1): `=:=` and the singleton built-in input
        # 9 -> 4 with ICOTEXT's espc rule (2026-12-09): an expression
        # inside a structure unified with a bound variable
        self.assertEqual(len(rep['refused']), 4)
        ids = {t.id for t in ts}
        for c in ('user##pp_window_mnger', 'user##ghc_clause_window', 'user##parser',
                  'user##ptestw', 'user##cwindow'):
            self.assertIn(c, ids)


class Compile(unittest.TestCase):
    def test_espc_repeated_argument(self):
        # the 2026-12-02 espc.py fix: a variable given twice as arguments
        # while the others come out of a structure (parser.esp link/6's
        # second clause); its 5th argument came out as the 2nd
        T = '''class t has
:go(C, L, A) :- l(0, a, b, [], L, A);
local
l(_,_,_,[],[(Num,Type,IO)|List],LL):- k(Num,Type,IO,List,List,LL);
k(A,B,C,D,E,F) :- F = {A,B,C,D,E};
end.'''
        ts, failed = espc.compile_text(T, 'user')
        self.assertFalse(failed)
        m = K.Machine(espc.library(ts))
        (L,) = esp_reader.read_terms(K, '[(1,guard,in),(2,body,out)].')
        (sol,) = K.call_class_method(m, 'user##t', 'go', [L, K.Var()])
        self.assertEqual(repr(sol[1]), '{1,guard,in,[{,,2,{,,body,out}}],[{,,2,{,,body,out}}]}')


class Units(unittest.TestCase):
    def test_clause_read(self):
        # the manual's clause reads as parser.esp:20's ``((H:-G|B)): `|`
        # above `:-` (program-e.tex system operators)
        toks = esp_reader.tokens_ops(G.CLAUSE_TEXT)[:-1]
        r = esp_reader.OpReader(K, toks, esp_reader.op_table(kl1graph_simpos.CLAUSE_OPS))
        t = r.term(1200)
        self.assertEqual(r.i, len(r.t))
        self.assertEqual(t.args[0].name, '|')
        self.assertEqual(t.args[1].args[0].name, ':-')
        self.assertEqual(list(r.vars), ['A', 'B', 'C', 'D', 'E', 'F'])

    def test_object_string(self):
        models = {}
        kl1graph_simpos.install(models, K)
        f = models[('simpos##symbolizer', 'class', 'get_object_string', 3)]

        class M:
            pass
        m = M()
        o = K.Instance.__new__(K.Instance)
        o.cid = 'user##ptestw'
        got = []
        m.x = [o, K.Var()]
        m.unify = lambda a, b: got.append(b) or True
        m.proceed = lambda: True
        m.fail = lambda: False
        self.assertTrue(f(m))
        self.assertEqual(got[0].text, '$ptestw')

    def test_structure(self):
        # blt 15 structure/1 (KNOWN-PLAINTEXT, kl0_opcodes.tsv): a vector
        # or a list cell succeeds (INFERENCE), an atom, integer or unbound
        # variable fails; ghc_exec io/4 needs it (exec.esp)
        T = """class t has
:go(C, X) :- structure(X);
end."""
        ts, failed = espc.compile_text(T, 'user')
        self.assertFalse(failed)
        m = K.Machine(espc.library(ts))
        for text, ok in (('f(a).', True), ('[a].', True), ('a.', False), ('3.', False)):
            (X,) = esp_reader.read_terms(K, text)
            self.assertEqual(bool(K.call_class_method(m, 'user##t', 'go', [X])), ok, text)
        self.assertFalse(K.call_class_method(m, 'user##t', 'go', [K.Var()]))

    def test_local_compare_arity(self):
        # a call to a local '=:='/3 (exec.esp:341) is a call, not the
        # unwitnessed comparison '=:='/2 (espc.py UNWITNESSED_GOALS)
        T = """class t has
:go(C, R) :- '=:='(1, 1, R);
local
'=:='(X, Y, R) :- R = yes;
end."""
        ts, failed = espc.compile_text(T, 'user')
        self.assertFalse(failed)
        m = K.Machine(espc.library(ts))
        (sol,) = K.call_class_method(m, 'user##t', 'go', [K.Var()])
        self.assertEqual(repr(sol[0]), 'yes')

    def test_heap_limit(self):
        # COMPILED.pkl's heap starts 100,024,655 cells into a memory of
        # 134,217,728 (OBSERVED 2026-12-03): the limit must be under the
        # 34,193,073 cells left, or no collection is asked for before the
        # memory's end (`heap full` at the first linkline click).  And
        # (2026-12-10, kl1graph.HEAP_LIMIT) over the 33,536,189 cells the
        # remade COMPILED.pkl has in use plus the 4096 insurance, or the
        # run ends at once
        self.assertLess(G.HEAP_LIMIT, 134217728 - 100024655)
        self.assertGreater(G.HEAP_LIMIT - 4096, 33536189)

    def test_pred_parse_runaway(self):
        # stepping pred alone (no clause for it in run.esp) returns the
        # goal undefined(pred(...), NG); the held queue_parser has no
        # parse_data/17 clause for a structure argument, so it backtracks
        # into univ/2's third clause with the list unbound and
        # make_structure/3 recurses without end (HELD-SOURCE, q_parser.esp
        # 243-259; OBSERVED, the PSI's step limit)
        ts, _rep = G.compile_esp()
        lib = K.load_six()
        for t in espc.standins() + ts:
            lib.add(t)
        m = K.Machine(lib, max_steps=100000)
        C = K.ClassRef('user##queue_parser')
        v = K.Var()
        for _ in m.solve_send(C, 'new', [v, C]):
            break
        p = K.deref(v)

        def parse(text):
            toks = esp_reader.tokens_ops(text)[:-1]
            r = esp_reader.OpReader(K, toks, esp_reader.op_table(kl1graph_simpos.CLAUSE_OPS))
            m.steps = 0
            for _ in m.solve_send(p, 'parser', [r.term(1200), K.Var(), p]):
                return True
            return False
        self.assertTrue(parse('(head :- true | undefined(a, NG)).'))
        with self.assertRaises(K.StepLimit):
            parse('(head :- true | undefined(f(a), NG)).')

    def test_models_labelled(self):
        models = {}
        kl1graph_simpos.install(models, K)
        self.assertEqual(set(models), set(kl1graph_simpos.LABELS))


class Run(unittest.TestCase):
    def test_tape(self):
        with open(os.path.join(TAPES, 'clause.json')) as f:
            tape = json.load(f)
        self.assertEqual(tape['typed'], G.GOAL_LINES)
        res = tape['result']
        # 2026-12-10 (kl0: get_atom_string/3 fails on a structure, owner
        # decision 4 of psi/readme/fuzclust.md): the first 169 exchanges
        # as recorded 2026-12-03, byte for byte; then the PSI answers the
        # step-2 redraw with fep#abnormal (status 5; queue_window draw/4
        # failed), PIMOS's window1/6 has no clause for it ("Reduction
        # failure occurred", Job 2 aborted, the shell's prompt): 171
        self.assertEqual(len(tape['exchanges']), 171)
        self.assertEqual(res['instructions'], 2899024)
        self.assertEqual([w for _, w in res['given']], GIVEN)
        self.assertEqual([a[2] for a in G.ACTIONS], GIVEN)
        # the stop (2026-12-03: `built-in: symbolizer get_atom_string/3 on
        # {first,pred}` at user##queue_window @42f): every process waits,
        # PIMOS's shell back at its prompt after the job's abort
        self.assertEqual(res['stop'], 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(res['where'][3], 'pimfep##fep_scsi_output @1a9')
        self.assertIn('Predicate    : work::window:window1(abnormal,A,[read|B],C,D,E)', res['window'])
        self.assertTrue(res['window'].endswith('Job 2 was aborted . \nShell>> '))

    def test_replay(self):
        stop, psi, left = replayed()
        self.assertEqual(left, [])
        self.assertEqual([w for _, w in psi.given], GIVEN)
        # step 2's redraw: queue_window draw/4 (queue.esp:183-190) on the
        # name first(first(pred)) asks get_atom_string of first(pred),
        # which fails since 2026-12-10 (it was refused): draw/4's
        # first(Name) clause fails past its cut (:184), the PSI answers
        # PIMOS's draw request with fep#abnormal and every process waits
        self.assertEqual(stop.detail, 'no process is ready: <simpos##process> is suspended')
        with open(os.path.join(TAPES, 'clause.json')) as f:
            res = json.load(f)['result']
        import fep_bridge as FB
        self.assertEqual(FB.screen(psi.inner), res['screen'])

    def test_shots(self):
        _stop, psi, _left = replayed()
        self.assertEqual(len(psi.shots), 63)
        for i, name in SHOTS.items():
            with open(os.path.join(SCREENS, name), 'rb') as f:
                self.assertEqual(sha(psi.shots[i][1]), sha(f.read()), name)

    @unittest.skipUnless(os.environ.get('KL1GRAPH_LIVE'), 'KL1GRAPH_LIVE=COMPILED.pkl runs PIMOS (~60 s)')
    def test_live(self):
        with open(os.path.join(TAPES, 'clause.json')) as f:
            pinned = json.load(f)
        res, _psi, _pim = G.live(os.environ['KL1GRAPH_LIVE'])
        for k in ('stop', 'where', 'instructions', 'exchanges', 'screen'):
            self.assertEqual(res[k], pinned['result'][k], k)


if __name__ == '__main__':
    unittest.main()
