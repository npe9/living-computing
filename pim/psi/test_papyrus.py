"""PAPYRUS, the program generation system (IFS No.23, solver-prover/simpos/
papyrus.tar.Z, ICOT 1992) on kl0 with the SIMPOS stand-ins: psi/papyrus.py,
docs/apps_plan.md §4, psi/readme/papyrus.md.

The routes (psi/readme/papyrus.md): `start`, papyrus.init's logic
system(nj): Load, the theorem drawn as goal 1, the two definition classes
made from class terms, "undefined type : true", "Error : apply(true,...)"
(the held nj data is not read).  `manual`, manual 3.9 steps 1-2: the
definition window's compiles of implication_logic, the default logic,
Load, structure mode, the right click on goal 1, Prover, DO IT, "Proving
start ...", and since the F6 tenth milestone (decision F6-10) "Proving
success !!", then the input editor waits for a key (no kl0 stop).  Since
the filter-class milestone (2026-12-14) both routes go on to manual 3.9
step 3: Extract ("end.", through the RECONSTRUCTED filter classes
system_filter##nj / ##implication_logic, psi/papyrus_esp/system_filter.esp)
and execute ("fail!": no P_TERM execution system here; with it on PIMOS:
psi/papyrus_link.py, test_papyrus_link.py), then wait for a key.

Injections, OBSERVED 2026-12-14 (tools/injections/papyrus_filter.json,
the filter-class milestone):
  nj_filter_identity, implication_filter_identity: test_filter_classes
    (manual 3.9's program is already normal: the routes cannot tell)
  filter_classes_not_installed: test_manual_route, test_route

Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).  The archive is read in memory; without it (a checkout
with no docs/nonlocal/ifs) the session tests are skipped.

Injections, OBSERVED 2026-12-12 (tools/injections/kl0_f6_eleventh.json,
the F6 eleventh milestone's held clauses):
  held_clauses_off, clause_link_off_by_one, clause_pool_base_13,
    clause_args_unshared: test_held_clauses, test_manual_route, test_route
  held_clauses_record_order: test_held_clauses (the routes do not tell
    the two orders apart)
Injections, OBSERVED 2026-12-10 (tools/injections/papyrus.json, all
35 caught as documented):
  records_not_entered: test_manual_route, test_route
  superior_input_not_shared: test_manual_route, test_route
  keys_not_to_clicked_window: test_manual_route, test_route
  keys_without_a_reader (with psi/test_knov.py): test_ends,
    test_fig_4_13_hypotheses, test_fig_4_15_atms,
    test_infer_contra_modify, test_verification
  library_utility_check_missing: test_library_utility_check,
    test_manual_route, test_route
  make_package_missing: test_library_utility_make_package,
    test_manual_route, test_route
  accessor_unparsing_missing: test_manual_route, test_route
  buffer_ignores_unparsing_pool: test_buffer_unparsing_pool,
    test_manual_route, test_route
  set_region_missing: test_manual_route, test_region, test_region_type,
    test_route
  sash_flags_off: test_manual_route, test_route
  cascade_remove_at_fails: test_cascade_index
  max_answers_integer: test_manual_route, test_mathematical_functions_max,
    test_route
  esp_operator_pool_not_a_pool: test_buffer_unparsing_pool,
    test_esp_operator_pool
  class_term_not_written: test_manual_route, test_route
  catalogue_current_ignored: test_manual_route, test_route
  get_class_object_term_not_read: test_manual_route, test_route
  check_info_bare_name_kept: test_manual_route
  session_class_no_class_id: test_manual_route
  no_rule_class: test_manual_route
  term_to_string_missing: test_manual_route, test_term_string
  string_to_term_missing: test_manual_route, test_term_string
  get_class_names_missing: test_manual_route
  backquote_kept: test_manual_route, test_route
  reader_lpar_ignored: test_manual_route
  read_only_mode_missing: test_manual_route, test_region_type
  region_type_missing: test_manual_route, test_region_type
  inside_of_start_included: test_region_type
  right_click_not_routed: test_manual_route
  mouse_r_in_editor_table: test_manual_route
  cell_at_row_off: test_manual_route
  shared_buffer_not_read: test_manual_route
  own_key_not_first: test_manual_route
  read_with_code_missing: test_manual_route
  package_not_kept: test_library_utility_package, test_manual_route
  keys_not_to_waiting_inferior (with psi/test_knov.py): test_ends,
    test_fig_4_13_hypotheses, test_fig_4_15_atms,
    test_infer_contra_modify, test_verification
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

LIMIT = 120      # s for the whole session (about 3 s measured, 2026-12-10)
_RUN = {}


def have_archive():
    try:
        import papyrus
        papyrus.archive()
        return True
    except Exception:
        return False


def session(route='start'):
    """(stop, report) of the session ROUTE, run once in a child process
    killed after LIMIT s (psi/test_gog_esp.py's form)"""
    if route not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'papyrus.py'), 'run', '--report',
                '--route', route]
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


def live():
    import simpos_live as SL
    sess = SL.Session(SL.Screen(None))
    sess.m.reset()
    return sess.m


# the end of both routes since the filter-class milestone (2026-12-14):
# execute has written "fail!" and the main editor waits for a key
WAIT = 'would suspend: no process is ready: <simpos##process> is suspended'
# The first frame: the Syn 'simpos##process:suspend/2 + dispatcher @4' until
# the F6 sixteenth milestone (2026-12-26, decision F6-28); since then the
# stand-in's kernel_dispatch/1 (process.esp), waiting at its blt 9b
# (re-pinned by tools/repin.py; the other frames unchanged)
WAITING = ['simpos##process @4c5', 'simpos##stream @78',
           # (@291 before espc.SHALLOW_ARGS, 2026-12-20, @2b3 before
           # set_original_buffer/2, cbcdss, 2026-12-27, @2ba before
           # command_interpret/1's refresh, TXTSTRCT: the same instruction)
           'simpos##stream @54', 'simpos##editor_command_interpreter @2d0',
           'simpos##editor_command_interpreter @102', 'papyrus##main_editor_window @f2']


@unittest.skipUnless(have_archive(), 'the PAPYRUS archive is not on disk')
class Session(unittest.TestCase):
    def test_route(self):
        # the logic system(nj) of papyrus.init: Load makes the theorem's
        # type and ext definition classes from class terms (owner decision
        # 1, 2026-12-10).  Until the F6 eleventh milestone it then asked a
        # type for `true` and wrote "Error : apply(true,a=>(a=>b)=>b)": the
        # held nj type and macro data were not read.  Now they are
        # (kl0.load_held_clauses, test_held_clauses): `=>` is expanded by
        # system_macro##nj, so Load asks the types of a and b (manual 3.9
        # 2(a)vi-vii), structure mode starts, and Prover, DO IT: "Proving
        # success !!" with nj's own data; the main editor then waits for a
        # key with its text pane drawn blank (papyrus.md FINDING) until the
        # window clean-up milestone (2026-12-13: basic_window show/1 keeps
        # an inferior already shown); then manual 3.9 step 3's Extract
        # stops at the filter class of the logic, which no held package
        # has (system_filter.pak holds only mu), until the filter-class
        # milestone (2026-12-14): system_filter##nj RECONSTRUCTED
        # (papyrus_esp/system_filter.esp, test_filter_classes), so Extract
        # writes "end." (manual 3.5) and execute "Put program to executor
        # ..." / "fail!" (no P_TERM execution system: manual p30 "if the
        # execution system is created"); the editor then waits for a key
        stop, rep = session('start')
        self.assertEqual(stop, WAIT)
        self.assertEqual(rep['stages'], ['menu', 'papyrus', 'load', 'name', 'theorem',
                                         'type_class', 'ext_class', 'type_a', 'type_b',
                                         'goal_select', 'prover', 'prover_do_it', 'extract',
                                         'execute'])
        self.assertEqual(rep['where'][:6], WAITING)
        # OBSERVED 2026-12-10 (docs/simpos/screens/papyrus_1-8); from
        # ext_class on, the F6 eleventh milestone's (the a / b prompts, the
        # prover's lines); theorem to ext_class moved at the filter-class
        # milestone: Load no longer writes "filter class(system(nj)) does
        # not exist." (editor_lib.esp load_system_main/6)
        self.assertEqual(rep['dots'], {'menu': 124316, 'papyrus': 158722, 'load': 159373,
                                       'name': 160735, 'theorem': 164170,
                                       'type_class': 164864, 'ext_class': 163590,
                                       'type_a': 163762, 'type_b': 164676,
                                       'goal_select': 164676, 'prover': 164201,
                                       'prover_do_it': 165783, 'extract': 165914,
                                       'execute': 166743})
        # 2026-12-14 (the Pmacs follow-ups, pmacs.md §9.6 (d)): prover_do_it,
        # extract and execute +48 each, the press mark `*` before goal 1
        # drawn (pmacs_window refresh/1 now redisplays the proof buffer the
        # editor visits), nothing else

    def test_manual_route(self):
        # manual 3.9 step 1 (owner decision 2): the definition window
        # compiles implication_logic's macro, type and extract ("compile
        # succeed."), the setup sets it the default logic; step 2: Load,
        # the theorem, a: prop, b: prop, structure mode; the right click
        # on goal 1, Prover, DO IT, "Proving start ..."; the stop: pmi 31
        # (no kl0 row; F6's file) at the first cell of the held
        # nj_prover's trans_parameter/2, `trans_parameter({N1},A1)`, until
        # the F6 sixth milestone's pmi 31 get_vector_1 row reached master
        # (merged with the F6 eighth milestone, 2026-12-11).  Now the
        # prover runs on to nj_prover big/2 @878-879 (PROVER/nj.esp:170-177,
        # `big(1,_):-!,fail;`): pmi c6 switch_on_term on an integer first
        # argument, which kl0.py's c6 row refused (only unbound, atom, list
        # and vector witnessed; the cc chain after it holds the integer 1),
        # until decision F6-6 (F6 ninth milestone, 2026-12-11: an integer
        # takes the constant target, syspsi's SWT row 0ce6).  Now the
        # prover runs on to nj_prover @15c, pmi ce switch_on_vector whose
        # vector's element 0 is itself a vector (kl0.py's ce row: only
        # unbound or an atom witnessed) until decision F6-10 (F6 tenth
        # milestone, 2026-12-12: a bound non-atom element 0 gives the key
        # N, the held compiler's integer cc keys, syspsi EVCT's rows).  Then
        # the prover finished: "Proving success !!", "undefined type : a in
        # 1;1" (drawn "ain") and the prompt "Input Type >": the types typed
        # at Load had gone to the theorem itself, as `=>` was not expanded
        # (the macro class stays system(nj), whose held data was not read).
        # Since the F6 eleventh milestone (kl0.load_held_clauses) Load asks
        # a, then b (manual 2(a)vi-vii), cap_type##implication holds
        # data(a,prop), data(b,prop), and after "Proving success !!" the
        # main editor waits for a key, its text pane drawn blank (the held
        # set_result_to_buffer presses the proof, my_prover.esp:183-195;
        # papyrus.md FINDING)
        # since the window clean-up milestone (2026-12-13): the pane keeps
        # its text, and Extract stopped at system_filter##implication_logic
        # until the filter-class milestone (2026-12-14, test_route): now
        # "end." and execute's "fail!", manual 3.9 step 3(a)-(b)
        stop, rep = session('manual')
        self.assertEqual(stop, WAIT)
        self.assertEqual(rep['stages'], [
            'menu', 'papyrus', 'definition', 'macro_mode', 'macro_compile', 'macro_file',
            'macro_user', 'macro_class', 'macro_nature', 'macro_done', 'type_mode',
            'type_file', 'type_macro', 'type_done', 'ext_mode', 'ext_file', 'ext_done',
            'definition_exit', 'setup', 'setup_default', 'setup_logic', 'setup_do_it',
            'load', 'name', 'theorem', 'type_class', 'ext_class', 'type_a', 'type_b',
            'goal_select', 'prover', 'prover_do_it', 'extract', 'execute'])
        self.assertEqual(rep['where'][:6], WAITING)
        # OBSERVED 2026-12-10 (docs/simpos/screens/papyrus_9-17, a selection;
        # prover_do_it 165756 -> 165670 at the F6 tenth milestone, the
        # prover's output; ext_class to prover_do_it moved at the F6
        # eleventh: the a / b prompts, the blank pane; theorem to ext_class
        # at the filter-class milestone: no "filter class(...) does not
        # exist." at Load, so from Load on the two routes draw the same)
        self.assertEqual(rep['dots'], {
            'menu': 124316, 'papyrus': 158722, 'definition': 168116, 'macro_mode': 168038,
            'macro_compile': 163384, 'macro_file': 164627, 'macro_user': 165039,
            'macro_class': 165802, 'macro_nature': 166692, 'macro_done': 169402,
            'type_mode': 167748, 'type_file': 170266, 'type_macro': 171678,
            'type_done': 169351, 'ext_mode': 170566, 'ext_file': 171540, 'ext_done': 169351,
            'definition_exit': 161027, 'setup': 159352, 'setup_default': 165609,
            'setup_logic': 165013, 'setup_do_it': 158722, 'load': 159373, 'name': 160735,
            'theorem': 164170, 'type_class': 164864, 'ext_class': 163590, 'type_a': 163762,
            'type_b': 164676, 'goal_select': 164676, 'prover': 164201,
            'prover_do_it': 165783, 'extract': 165914, 'execute': 166743})
        # 2026-12-28: putl/2 writes its newline first (docs/simpos/putl_order.md):
        # type_macro, ext_file and type_class..execute (both routes) re-pinned
        # 2026-12-14: the press mark `*` drawn (+48), as on the start route
        # examds, 2026-12-27 (standard_choice_window.esp reads the create
        # option title(T)): setup_default 165163 -> 165609, setup_logic
        # 163133 -> 165013, the sheet's own title `set up(default)` in its
        # label strip and in the status line; nothing else


@unittest.skipUnless(have_archive(), 'the PAPYRUS archive is not on disk')
class Install(unittest.TestCase):
    def test_login_com(self):
        import papyrus
        held = ('define :- "pimos" := [ ">sys>csp>PIMOS.DIR"] .\npackage :- user .\n'
                '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}')
        out = papyrus.login_com_text(held)
        self.assertIn('"demo"  := [ "me:demo" ]', out)
        self.assertIn('package :- papyrus .', out)
        self.assertIn('{"PAPYRUS", papyrus}', out)

    def test_packages(self):
        # INSTALL 5's ten packages, every one in the archive; the eleven
        # classes the census counted missing are in papyrus.pak (MEASURED)
        import papyrus
        import ptfdump as P
        ids = set()
        for p in papyrus.PACKAGES:
            ids |= {r['id'] for r in P.parse_bytes(papyrus.archive()['PACKAGE/%s.pak.1' % p])[2]}
        for c in ('match', 'proof_tree', 'eval_top', 'type_parse', 'goal_menu', 'subgoals_menu',
                  'variable_menu', 'assumption_menu', 'goal_number_window', 'my_pmacs',
                  'string_utility'):
            self.assertTrue(any(i.split('##')[1] == c for i in ids), c)

    def test_filter_classes(self):
        # the filter classes system_filter##nj and ##implication_logic,
        # RECONSTRUCTED (papyrus_esp/system_filter.esp: manual p16 "filter
        # class", p26-27 3.8.2 :evaluate/3; the body the held
        # system_filter##mu's evaluator, INFERENCE).  The routes' program,
        # lambda(X,lambda(Y,app(X,Y))), is already normal, so they cannot
        # tell a filter from the identity; these redexes can
        import espc
        import kl0 as K
        import ptfdump as P
        import papyrus
        m = live()
        data = papyrus.archive()['PACKAGE/system_filter.pak.1']
        m.lib.load_ptf(data, 'system_filter')
        for r in P.parse_bytes(data)[2]:
            K._RECORDS[r['id']] = r
        papyrus.filter_classes(m)
        cases = [
            # beta reduction (nj.ext / implication_i.ext imp_intro, imp_elim)
            ':evaluate(#system_filter##nj, app(lambda(x,x),c), O), O == c',
            ':evaluate(#system_filter##implication_logic, app(lambda(x,app(x,x)),c), O), '
            'O == app(c,c)',
            # a projection of a pair (nj.ext and_intro, and_eliml)
            ':evaluate(#system_filter##nj, app(proj(2),[pair,a,b]), O), O == a',
            # a select on a known side (nj.ext or_elim)
            ':evaluate(#system_filter##nj, select(l,a,b), O), O == a',
            # manual 3.9's program, already normal, kept
            ':evaluate(#system_filter##implication_logic, lambda(x,lambda(y,app(y,x))), O), '
            'O == lambda(x,lambda(y,app(y,x)))']
        for i, body in enumerate(cases):
            src = 'class papyrus_filter_unit%d has\n:go(_) :- %s;\nend.\n' % (i, body)
            ts, failed = espc.compile_text(src, 'user')
            self.assertFalse(failed, failed)
            for t in ts:
                m.lib.add(t)
            m.reset()
            self.assertTrue(K.call_class_method(m, 'user##papyrus_filter_unit%d' % i, 'go', [],
                                                limit=1), body)

    def test_held_clauses(self):
        # F6 eleventh milestone (kl0.load_held_clauses, papyrus.md open
        # decision 2): the clauses asserted into the ten packages' classes
        # before they were saved.  MEASURED: 309 blocks in 26 classes; 124
        # ground clauses read from their term, 155 with variables read by
        # running their held code, 30 chain ends `P(_,..) :- fail`
        import collections
        import kl0 as K
        import ptfdump as P
        import papyrus
        import simpos_files as SF
        m = live()
        how = collections.Counter()
        classes = 0
        for p in papyrus.PACKAGES:
            data = papyrus.archive()['PACKAGE/%s.pak.1' % p]
            m.lib.load_ptf(data, p)
            for r in P.parse_bytes(data)[2]:
                K._RECORDS[r['id']] = r
                h = K.load_held_clauses(m, r)
                classes += bool(h)
                how.update(x[2] for x in h)
        self.assertEqual((classes, dict(how)), (26, {'term': 124, 'code': 155, 'end': 30}))
        st = K.dynamic_store(m.lib)

        def u(k):
            return [SF.unparse(K, e[1], who='test') for e in st[k]]
        # KNOWN-PLAINTEXT MACRO/nj.mac and TYPE/nj.def: the sharing is the
        # held code's (the term blocks number every occurrence apart), and
        # the order the chain's, the record's reversed, which is the
        # source's: every key in the order of the source lines
        import re
        mac = u(('system_macro##nj', 'data', 2))
        self.assertEqual(mac[0], "data(A=B,((= ^'!'(type(A)))^A)^B)")
        self.assertIn('data((A=>B),(=> ^A)^B)', mac)
        self.assertEqual(mac[-1], 'data(less([A,B],C,D),(((less^A)^B)^C)^D)')
        src = [ln.split('<-')[0] for ln in papyrus.text(papyrus.archive()['MACRO/nj.mac.1']).split('\n')
               if '<-' in ln]
        ops = [re.sub(r'[A-Z]\w*|[ ()\[\],:.]', '', x) for x in src]
        self.assertEqual(ops, ['=', '/\\', '\\/', '=>', '~', 'all', 'some', 'less'])
        lhs = [SF.unparse(K, K.deref(e[1]).args[1], who='test') for e in st[('system_macro##nj', 'data', 2)]]
        self.assertEqual([re.sub(r'[A-Z]\w*|[ ()\[\],:.\']', '', x) for x in lhs], ops)
        ty = u(('system_type##nj', 'data', 2))
        names = re.findall(r'^define\s*\(?([^ :)]+)\)?\s*:', papyrus.text(
            papyrus.archive()['TYPE/nj.def.1']), re.M)
        self.assertEqual(len(names), 33)
        self.assertEqual([x[5:].split(',')[0] for x in ty], names)
        self.assertEqual(ty[:2], ['data(prop,type)', 'data(order,type)'])
        self.assertIn('data(=>,(prop->prop->prop))', ty)
        # every clause's pmi fd lands on its cell 4 (the 8c00 link), every
        # template stub's on its pool cell 13 or 14 (a chain's `8c00 n`)
        fd = collections.Counter()
        for p in papyrus.PACKAGES:
            for r in P.parse_bytes(papyrus.archive()['PACKAGE/%s.pak.1' % p])[2]:
                t = m.lib.templates[r['id']]
                dyn = set((q.name, q.arity) for q, _f in t.dynamic)
                cells = [c for blk in (K.held_clause_blocks(r, dyn) if dyn else ()) for c in blk[3]]
                cells += [c for q in (t.locals if dyn else ()) for c in q.cells]
                for c in cells:
                    if c[1] == 0x20 and c[3] >> 24 == 0xfd:
                        v = c[3] & 0xffff
                        fd[c[0] + (v - 0x10000 if v & 0x8000 else v)] += 1
        self.assertEqual(dict(fd), {4: 309, 13: 26, 14: 4})
        # the 8c00 links (kl0.check_clause_links): each clause names the
        # one before it in the record (the next one tried, fd above);
        # reversed, the first link refuses
        data = papyrus.archive()['PACKAGE/system_macro.pak.1']
        rec = [r for r in P.parse_bytes(data)[2] if r['id'] == 'system_macro##nj'][0]
        blocks = K.held_clause_blocks(rec, {('data', 2), ('r_data', 2)})
        self.assertEqual([b[8] for b in blocks[:3]], [(8, 0), (0xb, 2), (0xb, 3)])
        K.check_clause_links(rec, blocks)
        with self.assertRaises(K.Refusal):
            K.check_clause_links(rec, blocks[::-1])


class Units(unittest.TestCase):
    """the stand-ins and models PAPYRUS needed, on a live machine"""

    @classmethod
    def setUpClass(cls):
        cls.m = live()

    def run_goal(self, text):
        """solve the ESP body TEXT in a class compiled for the test; True
        when it succeeds (the bindings checked in the body itself)"""
        import espc
        import kl0 as K
        Units.n = getattr(Units, 'n', 0) + 1
        name = 'papyrus_unit%d' % Units.n
        src = 'class %s has\n:go(_) :- %s;\nend.\n' % (name, text)
        ts, failed = espc.compile_text(src, 'user')
        self.assertFalse(failed, failed)
        for t in ts:
            self.m.lib.add(t)
        self.m.reset()
        return len(K.call_class_method(self.m, 'user##' + name, 'go', [], limit=1)) > 0

    def test_mathematical_functions_max(self):
        # a float, converted back by the held caller
        self.assertTrue(self.run_goal(
            ':max(#mathematical_functions, [3, 9, 4], M), floating_point(M), '
            'floating_point_to_integer(M, 9)'))

    def test_cascade_index(self):
        self.assertTrue(self.run_goal(
            ':create(#cascade_index, I, 20), :add_at(I, x, "k"), :add_at(I, y, "k"), '
            ':remove_at(I, L, "k"), :get_contents(L, [x, y]), '
            '\\+ :get_at(I, _, "k")'))

    def test_esp_operator_pool(self):
        self.assertTrue(self.run_goal(
            ':create(#esp_operator_pool, P), :add_operator(P, (=>), xfy, 700), '
            ':operator(P, (=>), xfy, 700)'))

    def test_library_utility_check(self):
        self.assertTrue(self.run_goal(
            ':create(#library_utility, U), :check(U, [simpos##window], [I]), '
            'I = [_, _, {_, none}, {_, present}]'))

    def test_library_utility_make_package(self):
        self.assertTrue(self.run_goal(
            ':create(#library_utility, U), :make_package(U, papyrus_unit_pkg, simpos)'))
        self.assertIn('papyrus_unit_pkg', self.m.lib.packages)

    def test_buffer_unparsing_pool(self):
        # a buffer given an unparsing pool writes with it: `=>` xfy 700
        # needs no brackets on the right (the manual's `a=> (a=>b)=>b.`)
        self.assertTrue(self.run_goal(
            ':create(#esp_operator_pool, P), :add_operator(P, (=>), xfy, 700), '
            ':create(#standard_io_buffer, B), :set_unparsing_operator(B, P), '
            'I = {(=>), a, b}, :putt(B, {(=>), a, {(=>), I, b}}), :getl(B, S), '
            'equal_string(S, "a=>(a=>b)=>b")'))

    def test_region(self):
        self.assertTrue(self.run_goal(
            ':new_buffer(#editor_text_buffer, "", B), :set_region(B, 0, 0, transparence, R), '
            ':position(R, 0, 0), :remove_region(B, R)'))


    def test_term_string(self):
        # library_utility term_to_string/3, string_to_term/3 (the setup
        # window's fields)
        self.assertTrue(self.run_goal(
            ':create(#library_utility, U), :term_to_string(U, {system, nj}, S), '
            'equal_string(S, "system(nj)"), :string_to_term(U, "implication_logic", T), '
            'T == implication_logic, :string_to_term(U, "{20}", V), V = {20}'))

    def test_library_utility_package(self):
        self.assertTrue(self.run_goal(
            ':create(#library_utility, U), :get_package(U, user), '
            ':set_package(U, system_macro), :get_package(U, system_macro)'))

    def test_region_type(self):
        # as_region's selectors: the type, inside_of (start excluded,
        # finish included), the size
        self.assertTrue(self.run_goal(
            ':new_buffer(#editor_text_buffer, "", B), :set_read_only_mode(B), '
            ':reset_read_only_mode(B), :set_region(B, 2, 5, transparence, R), '
            ':get_type(R, transparence), :set_type(R, reverse), :get_type(R, reverse), '
            ':inside_of(R, 3), :inside_of(R, 5), \\+ :inside_of(R, 2), '
            '\\+ :inside_of(R, 6), :get_size(R, 3)'))

    def test_class_term_text(self):
        # librarian_simpos class_term_text/3: a class term back to text
        import kl0 as K
        import librarian_simpos as L
        A = K.Atom
        # `nature a instance p(x) :- true; end`: the section word an
        # infix operator between what comes before and after it
        body = K.Vec([A('instance'), K.Vec([A('nature'), A('a')]),
                      K.Vec([A(';'), K.Vec([A(':-'), K.Vec([A('p'), A('x')]), A('true')]),
                             A('end')])])
        txt = L.class_term_text(K, A('c'), body)
        self.assertEqual(txt.splitlines(), ['class c has', '    nature a;', 'instance',
                                            '    p(x):-true;', 'end.'])


if __name__ == '__main__':
    unittest.main()
