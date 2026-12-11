#!/usr/bin/env python3
"""Utter, the Experimental Dialogue System with Pragmatics-based
Utterance Selection Mechanism (IFS No.48, natural-lang/simpos/
utter.tar.Z, ICOT 1992) on kl0 with the SIMPOS stand-ins: psi/utter.py,
docs/apps_plan.md §4, psi/readme/utter.md.

The session (psi/utter.py run): USAGE 1-4.2, the debugger from the
system menu, `:start(#tt_top_level).`, the situation file sit_go.txt,
then a double click in the dialogue window and current_goal_and_plan
from the held editor's menu, sent with RETURN.  The held package
templates run (qxt, fts, sancho2, tour; tour_bel.esp compiled at run
time by the held library_utility copy).  There is no printed dialogue
to compare (RUNS-NO-ORACLE); this file pins only ASCII fragments and
counts of the windows' text (the archive's text is not in the
repository):
  - the dialogue window: the chosen term after the `>>` prompt, read back
    as a term, the belief written, `utterances=` and
    `[inform(system,user,$node)]`;
  - the debugger window (the program's standard output): the three
    asserta_belief traces, the inference graph (5 nodes, 4 connectors)
    and the two traces after it;
  - the held tour##knowledge_evaluater @6f compares the threshold 4 with
    an unbound variable (the held slip: soc_IF.esp evaluate_node/3 does
    not pass Eval on); blt 66 takes the variable as the less (TM-388
    p.68, PRINTED), so only the graph's root is evaluated and the
    generator's input is empty (fts2/5's traces `create_tree_structure
    0` .. `set_connect_mode 0`);
  - the stop: fts##estimate @274, vector_element index 0 of an empty
    vector (sort_est_vector/2 on no estimates; psi/readme/utter.md).

The repair route (owner decision (b), 2026-12-10, OURS; utter.py
--route repair): class knowledge_evaluater compiled by espc from its held
source with Eval passed on; past KL0 row blt e5 (fts##cts @4da, a row
since the F6 sixth milestone) and past fts##estimate @359 (blt f4
if_less_than on two floats, 5.0 < 4.0: compared as blt 66 since the F6
seventh milestone) it stops in qxt##lib @2da at blt 39 (FRSTloc in the
held mnemonic table; no kl0_opcodes.tsv row).
The control route (the same class compiled unchanged) gives the held
route's whole report (RepairRoute).

Units: the KL0 rows and the stand-in and writer rules Utter needed, each
against its source (labels in the code), and the repair's text change.

Injections, OBSERVED 2026-12-10, re-observed 2026-12-11 (python3 tools/inject_run.py
tools/injections/utter.json; 18 of 18 caught, each failed set as listed
there; S = test_dialogue, test_repair_output, test_repair_stop,
test_standard_output, test_stop):
  output_end_unused              S
  double_click_passed_over       S
  accessor_writes_nothing        S
  object_with_package            test_dialogue, test_unparse_object
  c7_const_other_swapped         S
  get_integer_word_float_as_int  S
  float_slot_zero                test_float_slot (test_repair_stop too from the e5 row until the
                                 F6 seventh milestone: f4 now compares the slot's float either way)
  no_standard_output             S
  wildcard_unsorted              S but test_repair_stop (since the F6 seventh milestone)
  asserta_at_end                 test_dynamic_facts
  retract_keeps_fact             test_dynamic_facts
  dynamic_fact_args_from_0       S but test_repair_stop, test_dynamic_facts (F6 seventh)
  putt_term_as_string            test_repair_output, test_standard_output
  new_line_nothing               test_repair_output, test_standard_output
  unbound_least_off              test_control_is_held, test_less_than_unbound, test_standard_output,
                                 test_stop (the refusal's address differs between held and espc code)
  unbound_greatest               test_less_than_unbound, test_standard_output, test_stop (the
                                 repair route binds Eval: no unbound comparison on it)
  flash_missing                  test_standard_output, test_stop, test_repair_output,
                                 test_repair_stop (since the e5 row the repair route reaches
                                 fts's putf traces)
  repair_off                     test_repair_output, test_repair_stop (the repair route compiles the
                                 class unrepaired: the held stop comes back)
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import kl0 as K  # noqa: E402
import simpos_files  # noqa: E402
import utter  # noqa: E402

LIMIT = 300      # s for the whole session (about 4 s, 2026-12-09)
_RUN = {}


def session(route='held'):
    """(stop, report) of the whole session on ROUTE (utter.ROUTES), run
    once per route in a child process killed after LIMIT s
    (psi/test_knov.py's form)"""
    if route not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'utter.py'), 'run', '--report']
        if route != 'held':
            args += ['--route', route]
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN[route] = ('timeout', {})
            return _RUN[route]
        lines = p.stdout.split('\n')
        if p.returncode != 0 or len(lines) < 2 or not lines[1].startswith('report: '):
            _RUN[route] = ('crashed: %s' % p.stderr[-500:], {})
        else:
            _RUN[route] = (lines[0][len('stop: '):], json.loads(lines[1][len('report: '):]))
    return _RUN[route]


def ascii_lines(text):
    """TEXT's lines with every non-ASCII character as `#` (the pins below
    hold ASCII only)"""
    return [''.join(c if ord(c) < 128 else '#' for c in ln) for ln in text.split('\n')]


def dialogue(r):
    """the dialogue window's text: the pmacs_window holding the `>>`
    prompt"""
    ws = [t for t in r.get('pmacs', []) if '>>' in t]
    return ws[0] if len(ws) == 1 else ''


def standard_output(r):
    """the debugger window the goal was typed in (the program's standard
    output): the one whose text starts with the prompt"""
    ws = [t for t in r.get('debugger', []) if t.startswith(':- ')]
    return ws[0] if len(ws) == 1 else ''


class Session(unittest.TestCase):
    def test_stop(self):
        # every stage ran; the stop is the held slip (module doc)
        stop, r = session()
        self.assertEqual(stop, 'built-in: vector_element index 0 of 0')
        self.assertEqual(r['stages'], [n for n, _ in utter.script()])
        self.assertEqual(r['where'][:5], ['fts##estimate @274', 'fts##estimate @255', 'fts##estimate @4d',
                                          'fts##fts_internal @1bc', 'fts##fts_internal @12d'])

    def test_dialogue(self):
        # the term the held editor put after the prompt (EDIT.esp
        # get_term/1 through standard_output_text_buffer_accessor), read
        # back by MAN.esp read/3's gett/2 from after the prompt, then the
        # belief the analysis made of it and the utterance chosen
        stop, r = session()
        ls = ascii_lines(dialogue(r))
        self.assertEqual(sum(ln.startswith('>>current_goal_and_plan(user,(') for ln in ls), 1, ls[:3])
        self.assertEqual(sum(ln.startswith('[bel(system,current_goal_and_plan(user,(') for ln in ls), 1)
        i = ls.index('utterances=')
        self.assertEqual(ls[i + 1], '[inform(system,user,$node)]')
        self.assertEqual(sum(ln == 'utterances=' for ln in ls), 1)

    def test_standard_output(self):
        # tour_3.esp's belief traces (putt/new_line on standard#output),
        # graph2.esp print_nodes/1 and print_connectors/1 (putf on
        # standard#input and standard#output), then tour_6's two traces
        stop, r = session()
        ls = ascii_lines(standard_output(r))
        self.assertTrue(ls[0].startswith(':- :start(#tt_top_level).'), ls[:1])
        text = '\n'.join(ls)
        self.assertEqual(text.count('asserta_belief'), 3)
        self.assertEqual(text.count('asserta_beliefcurrent_goal(user,'), 1)
        self.assertEqual(text.count('asserta_beliefcurrent_plan(user,plan('), 1)
        nodes = [ln for ln in ls if ln[:1] == 'n' and ln[1:2].isdigit()]
        conns = [ln for ln in ls if ln[:1] == 'c' and ln[1:2].isdigit()]
        self.assertEqual([ln.split()[0] for ln in nodes], ['n3', 'n5', 'n4', 'n2', 'n1'])
        self.assertEqual(conns, ['c2 n3, n2', 'c3 n4, n5', 'c4 n2, n4', 'c1 n2, n1'])
        self.assertTrue(nodes[-1].startswith('n1   c1    unable('), nodes[-1])
        # tour_6's two traces, then fts.esp fts2/5's (putf/2 and flash/1
        # on standard#output): the generator's input is empty
        tail = ls[:-1] if ls[-1] == '' else ls
        self.assertEqual(tail[-7:], ['fail_to_retract_system_belief',
                                     'subgoal_path_about_previous_system_utterance_goal(A)',
                                     'create_tree_structure 0', 'estimate_and_reduce_order',
                                     'convert_cts 0', 'determine_attribute_mode 0',
                                     'set_connect_mode 0'])


class RepairRoute(unittest.TestCase):
    """--route repair (owner decision (b), 2026-12-10, OURS): class
    knowledge_evaluater compiled by espc from its held source with Eval
    passed on (utter.repair_source); --route control: the same class
    compiled with no change"""

    def test_control_is_held(self):
        # espc's compilation of the held source behaves as the held
        # template on this session: the whole report (stop, where, every
        # window's text) is the held route's.  So on the repair route
        # the substitution is the only change in behaviour
        self.assertEqual(session('control'), session('held'))

    def test_repair_stop(self):
        # past fts##estimate (the held route's stop) to KL0 row blt e5
        # in fts##cts (CTS.esp:196 `list(Value)`) until the F6 sixth
        # milestone gave blt e5 a row (if_list); since then past cts, back
        # in fts##estimate @359, where blt f4 if_less_than met two floats
        # (5.0 < 4.0; kl0.py's if_less_than took integers only) until the
        # F6 seventh milestone: f4 compares as blt 66 (the held f4 words'
        # non-integer arm is LESST's, ref/psi3 kl0_check --cmp), so the
        # route goes on through tour##generator @4a into qxt and stopped at
        # blt 39 (FRSTloc in syspsi's mnemonic table, no tsv row) until the
        # F6 eighth milestone gave blt 39 first_location and blt 2d
        # set_location_element rows and blt 25 its location arm (qxt
        # lib.esp new_obj_term_cell/2, KNOWN-PLAINTEXT; kl0.Loc), and the
        # debugger_window stand-in putc/2 (s_IF.esp:99).  Now qxt writes the
        # turn's m_content / m_gen terms (test_repair_output), and
        # tour##sancho_driver's show_surface/3 fails: its initialize
        # (s_drive.esp:27-28) creates font:kanji_28.font, which no held
        # file holds.  :utter fails, the turn backtracks into its other
        # answers (16 generator runs in all), start/0's repeat makes the
        # windows anew, and the session idles at tt_situation's menu
        # (the read of the next situation file).  Several broken runs
        # end at the same idle (utter.json: output_end_unused and three
        # more no longer fail this test), so test_repair_output is the
        # discriminating one for the repair route
        stop, r = session('repair')
        self.assertEqual(stop, 'would suspend: no process is ready: <simpos##process> is suspended')
        self.assertEqual(r['stages'], [n for n, _ in utter.script()])
        self.assertEqual(r['where'][:6], ['simpos##process:suspend/2 + dispatcher @4',
                                          'simpos##stream @78', 'simpos##stream @54',
                                          'tour##tt_situation @91', 'tour##tt_situation @24',
                                          'tour##tt_top_level @1e6'])

    def test_repair_output(self):
        # the turn as on the held route up to tour_6's two traces; then
        # convert.esp:62's `\q \q` lines, one per node the evaluator now
        # keeps (four: n5, n4, n2, n3's contents with their sentence
        # structures ti(...)); then, since the F6 sixth milestone's blt e5
        # row, fts's traces (create_tree_structure 4 .. set_connect_mode
        # 11); since the F6 seventh milestone the route runs on past the
        # estimate's if_less_than with no more lines to the qxt stop.
        # F6 eighth milestone: past qxt's first_location, a blank line
        # (putc 10) and qxt's m_content / m_gen lines (s_IF.esp
        # write_to_qxt_internal), three m_gen per run; the run fails in
        # sancho_driver (test_repair_stop) and the turn backtracks: 16
        # generator runs, 48 m_gen.  The dialogue window is made anew by
        # start/0's repeat, so it is not compared with the held route's
        stop, r = session('repair')
        self.assertEqual(dialogue(r), '')
        ls = ascii_lines(standard_output(r))
        tail = ls[:-1] if ls[-1] == '' else ls
        i = tail.index('subgoal_path_about_previous_system_utterance_goal(A)')
        self.assertEqual(tail[i - 1], 'fail_to_retract_system_belief')
        after = tail[i + 1:]
        self.assertEqual(after[4:10], ['create_tree_structure 4', '1 2 3 4 estimate_and_reduce_order',
                                       'convert_cts 4', 'determine_attribute_mode 11',
                                       'set_connect_mode 11', ''], after[:12])
        self.assertTrue(after[10].startswith('m_content(id=1,sid=1)::'), after[10])
        self.assertTrue(after[12].startswith('m_gen(id=1)::top(1=top(mood= '), after[12])
        self.assertIn('connective= ', after[12])
        self.assertEqual(sum(ln.startswith('m_gen(id=') for ln in tail), 48)
        self.assertEqual(sum(ln == 'create_tree_structure 4' for ln in tail), 16)
        after = after[:4]
        self.assertTrue(all(' ti(' in ln and '[mood= ' in ln for ln in after), after)
        self.assertTrue(after[0].startswith('good('), after[0])
        self.assertIn('modality= ', after[0])
        self.assertIn('[fov= ##,pov= ###]', after[1])
        self.assertEqual(sum('attention= ' in ln for ln in after), 2)


class Units(unittest.TestCase):
    def test_repair_source(self):
        # the repair (OURS) adds Eval at the slip's three sites in the
        # held class text (soc_IF.esp:113, 115, 122) and nowhere else
        src = utter.evaluater_source()
        self.assertTrue(src.startswith('class knowledge_evaluater has'))
        self.assertEqual(src.count(utter.SLIP), 3)
        fixed = utter.repair_source(src)
        self.assertEqual(fixed.count(utter.SLIP), 0)
        self.assertEqual(fixed.count(utter.REPAIRED), 3)
        self.assertEqual(fixed.replace(utter.REPAIRED, utter.SLIP), src)

    def test_unparse_object(self):
        # an object is written `$` and its class's name (TM-134 Fig. 6-4's
        # Variable Window; simpos_files.unparse)
        self.assertEqual(simpos_files.unparse(K, K.Instance('tour##node', [])), '$node')

    def test_float_slot(self):
        # a float initial value (fts EST2.esp `kg := 1.0`): the template's
        # word, 0x3f800000
        class S:
            name, init, term = 'kg', ('const', 1.0), ('flt', 0x3f800000)
        v = K.slot_value(S)
        self.assertIsInstance(v, K.Flt)
        self.assertEqual(v.value, 1.0)

    def test_dynamic_facts(self):
        # a `:- dynamic(p/1)` predicate (tour_bel.esp's form) compiled by
        # espc to the stub (pmi fd), its facts put by the library_utility
        # models: assert/3 at the end, asserta/3 at the front, retract/3
        # takes the first that unifies, retract_all/4 every fact; the
        # stub's answers follow the store's order
        import espc
        src = ('class t has\n:get(C, X) :- p(X);\nlocal\n:- dynamic(p/1);\n'
               'p(src);\nend.\n')
        ts, failed = espc.compile_text(src, 'user')
        self.assertFalse(failed or ts[0].refusals, (failed, ts[0].refusals))
        m = K.Machine(espc.library(ts))
        # the store as librarian_simpos's reset_dynamic sets it after a
        # catalogue: the source clauses (`p$source`) its one entry
        (src_p,) = [p for p in m.lib.templates['user##t'].locals if p.name == 'p' + espc.DYNAMIC_SOURCE]
        K.dynamic_store(m.lib)[('user##t', 'p', 1)] = [('code', src_p.offset)]

        def lu(sel, *args):
            m.reset()
            m.x[0] = K.Atom('t')
            for i, a in enumerate(args):
                m.x[i + 1] = a
            m.cont = ('halt',)
            m.pc = None
            K.SIMPOS_MODELS[('simpos##library_utility', 'class', sel, len(args) + 2)](m)
            return m.pc == ('halt',)

        def answers():
            return [K.resolve(r[0]) for r in K.call_class_method(m, 'user##t', 'get', [K.Var()])]
        p = lambda a: K.Vec([K.Atom('p'), K.Atom(a)])
        self.assertEqual(answers(), [K.Atom('src')])
        self.assertTrue(lu('assert', p('a')))
        self.assertTrue(lu('asserta', p('b')))
        self.assertEqual(answers(), [K.Atom('b'), K.Atom('src'), K.Atom('a')])
        self.assertTrue(lu('retract', p('b')))
        self.assertEqual(answers(), [K.Atom('src'), K.Atom('a')])
        self.assertFalse(lu('retract', p('b')))
        self.assertTrue(lu('retract_all', K.Atom('p'), 1))
        self.assertEqual(answers(), [K.Atom('src')])

    def test_less_than_unbound(self):
        # blt 66 / 67 with one unbound operand: the variable is the less
        # (TM-388 p.68 (iv), PRINTED; kl0.Machine._unbound_least); two
        # unbound variables, or one with an object, still refuse
        def run(op, x, y):
            m = K.Machine.__new__(K.Machine)
            m.x = {0: x, 1: y}
            went = []
            m.nxt = lambda code, off, k=1: went.append(True)
            m.fail = lambda: went.append(False)
            getattr(m, op)(None, 0, 0, 1, 0, 0)
            return went[0]
        v = K.Var()
        self.assertTrue(run('op_less_than', v, 4))
        self.assertFalse(run('op_less_than', 4, v))
        self.assertFalse(run('op_not_less_than', v, 4))
        self.assertTrue(run('op_not_less_than', 4, v))
        self.assertTrue(run('op_less_than', v, K.Atom('a')))
        self.assertTrue(run('op_less_than', 3, 4))
        for x, y in ((v, K.Var()), (v, K.Instance('tour##node', []))):
            with self.assertRaises(K.Refusal):
                run('op_less_than', x, y)

    def test_rows(self):
        # the KL0 rows Utter added (kl0_opcodes.tsv), each with a handler
        with open(os.path.join(HERE, 'kl0_opcodes.tsv'), encoding='utf-8') as f:
            rows = {(r[0], r[1]): r[2] for r in (ln.split('\t') for ln in f) if len(r) > 2}
        for key, name in [(('pmi', '28'), 'get_integer_word'), (('pmi', '2c'), 'get_var_varp_list'),
                          (('pmi', '2e'), 'get_varp_varp_list'), (('pmi', '3c'), 'get_val_varp_list'),
                          (('pmi', '6d'), 'deallocate_execute_local_switch'),
                          (('pmi', 'fd'), 'jump_external'), (('blt', '63'), 'not_identical_63')]:
            self.assertEqual(rows.get(key), name, key)
            self.assertTrue(hasattr(K.Machine, 'op_' + name), name)


if __name__ == '__main__':
    unittest.main()
