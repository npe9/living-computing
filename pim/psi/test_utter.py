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

Units: the KL0 rows and the stand-in and writer rules Utter needed, each
against its source (labels in the code).

Injections, OBSERVED 2026-12-09 (python3 tools/inject_run.py
tools/injections/utter.json; 17 of 17 caught, each failed set as listed
there; S = test_dialogue, test_standard_output, test_stop):
  output_end_unused              S
  double_click_passed_over       S
  accessor_writes_nothing        S
  object_with_package            test_dialogue, test_unparse_object
  c7_const_other_swapped         S
  get_integer_word_float_as_int  S
  float_slot_zero                test_float_slot
  no_standard_output             S
  wildcard_unsorted              S
  asserta_at_end                 test_dynamic_facts
  retract_keeps_fact             test_dynamic_facts
  dynamic_fact_args_from_0       S, test_dynamic_facts
  putt_term_as_string            test_standard_output
  new_line_nothing               test_standard_output
  unbound_least_off              test_less_than_unbound, test_standard_output, test_stop
  unbound_greatest               test_less_than_unbound, test_standard_output, test_stop
  flash_missing                  test_standard_output, test_stop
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


def session():
    """(stop, report) of the whole session, run once in a child process
    killed after LIMIT s (psi/test_knov.py's form)"""
    if 'all' not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'utter.py'), 'run', '--report']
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


class Units(unittest.TestCase):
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
