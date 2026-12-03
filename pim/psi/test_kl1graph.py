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
classes, 0 failed, 0 items dropped, 62 predicates refused (none reached).

The run: PIMOS from the install's machine, `pp:pp` typed
(ppuserman.tex:29-30); the PSI side scripted (kl1graph.ACTIONS): the
system button (ppuserman.tex:38-39), define_clause in the "PP command"
menu (:65-66), a click to select the system window, the clause window's
`W` (textual input) button (:313-315), and the manual's own clause
(code2.ps, PRINTED) typed with RETURN (:316-318).  PIMOS's KL1 model lays
the clause out and the PSI draws it: head, guard, body1-3 and their links
(docs/simpos/screens/kl1graph_5_clause_graph.png).  Then the system button
again and `run` (:320-321): the queue window of Figure 7-1, five buttons
along its top, S and A at its right (kl1graph_7_queue_window.png).  The
stop: PP waits for the next click (read_click_with_position), 18
exchanges, 558,065 PIMOS instructions.  The tape, psi/kl1graph_tapes/clause.json, was recorded by

    python3 -I psi/kl1graph.py live COMPILED.pkl --record psi/kl1graph_tapes/clause.json

(COMPILED.pkl: `kl1graph.py install PROMPT.pkl COMPILED.pkl`, ~20 min).
The live run is opt-in (KL1GRAPH_LIVE=COMPILED.pkl, about 60 s); the
replay feeds the PSI side PIMOS's packets and checks each packet the PSI
sends; its screen at each step equals the committed PNGs.

Injections, OBSERVED (2026-12-02, pim-inject-run; the documented set is
each injection's failed tests):
  espc_move: espc.py call/2 without the placed-argument mark (the
    2026-12-02 fix) -> Compile.test_espc_repeated_argument, Run.test_replay,
    Run.test_shots
  clause_ops: CLAUSE_OPS `|` at xfy 1100 (below `:-`) -> Units.test_clause_read,
    Run.test_replay, Run.test_shots
  object_string: get_object_string/3 without the `$` -> Units.test_object_string,
    Run.test_replay, Run.test_shots
  write_button: WRITE_BUTTON_AT 50 dots lower (the `M` button) ->
    Run.test_replay, Run.test_shots
  graph_width: as_graphics draw_graph/5 with an unbound width as 2 ->
    Run.test_shots (the final screen is the queue window, over the graph)
  (Not kept: draw_graph/5 drawn closed, Close 1, was NOT caught: the held
  callers repeat the first point last, so closing adds nothing.)
Spec: tools/injections/kl1graph.json (python3 tools/inject_run.py ...).
  superior_key: pmacs_window superior_key/2 without the passing over ->
    Run.test_replay, Run.test_shots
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
         7: 'kl1graph_7_queue_window.png'}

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
        self.assertEqual(len(rep['refused']), 62)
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
        self.assertEqual(len(tape['exchanges']), 18)
        self.assertEqual(res['instructions'], 558065)
        self.assertEqual([w for _, w in res['given']],
                         ['system_button', 'define_clause', 'select', 'write_button', 'clause_typed',
                          'system_button_2', 'run'])

    def test_replay(self):
        stop, psi, left = replayed()
        self.assertEqual(left, [])
        self.assertEqual([w for _, w in psi.given],
                         ['system_button', 'define_clause', 'select', 'write_button', 'clause_typed',
                          'system_button_2', 'run'])
        self.assertIn('no process is ready', stop.detail)
        # PP waits for a click (the gate of the system window's actions:
        # read_click_with_position under pp_window_mnger); where() names
        # the last process to suspend, here the FEP's SCSI output
        self.assertTrue(G.system_window_waits(psi.m))
        with open(os.path.join(TAPES, 'clause.json')) as f:
            res = json.load(f)['result']
        import fep_bridge as FB
        self.assertEqual(FB.screen(psi.inner), res['screen'])

    def test_shots(self):
        _stop, psi, _left = replayed()
        self.assertEqual(len(psi.shots), 8)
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
