"""CIL v4.0 (Complex Indeterminates Language, the "Linguistic Knowledge
Description Language", IFS No.40, natural-lang/simpos/cil.tar.gz) and its
SPEC environment on kl0 with the SIMPOS stand-ins: psi/cil.py,
psi/readme/cil.md.

The routes (HELD: INSTALL 2.2-2.3; the manual man/coordinator.tex §2.1,
man/workspace.tex §2.5):
  start    the system menu, `spec` (the OURS login.com item for INSTALL
           2.3's `{"spec", spec_ms##coordinator}`): the coordinator window
           (Fig. cdn.ps), waiting for a command;
  install  the system menu, shell, `call cil_install` (INSTALL 2.2 (2)):
           the held cil_install catalogues spec_ms, spec_es, spec_ds,
           compiles the SPEC capsules (spc_*.spec) and the CIL capsules
           with the held SPEC compiler, to "!!install end !!";
  session  install, the coordinator again, spec_es, workspace, the
           command menu's 「モジュール」 then 環境設定をする (since
           2026-12-16; typed `environment.` before), the capsule cil, and
           the manual's goal `A = {a/1},  B= A!a.` (workspace.tex
           §ゴールの実行): `A => {a/1}`, `B => 1`, 成功 (the manual's
           English `yes`);
  trace    install, the editor (the manual's a(X) program typed and
           compiled), the tracer (its module on, the expand box on), the
           workspace: the goal a(X), `c` at every leash point (2026-12-27;
           tracer.tex §トレース・コントロール・モデル, the printed trace);
  tools    install, the coordinator again, the tracer started, 「終了」,
           「はい」 and ended, the inspector started, 「終了」, 「はい」 and
           ended (2026-12-18), then the editor started, a line typed,
           「終了」, 「はい」 and ended (2026-12-16; tracer.tex,
           inspector.tex, editor.tex).
BindHook needs no archive: bind_hook/2 (blt 8a) on small classes.

Only short fragments and counts are pinned (the archive's text is not in
the repository).  The archive is read in memory; without it the Session
tests are skipped.  Session runs the route once in a child process (about
5 minutes).

Injections, OBSERVED 2026-12-15 (python3 tools/inject_run.py
tools/injections/cil.json; 13 caught; the failed sets):
  braces_not_a_vector (esp_reader `{}`)         test_reader_braces
  sym_paren_not_functional (esp_reader)         test_reader_functional
  read_one_rest_by_tokens (mendels_simpos)      test_reader_next_clause
  unsuppress_drops_quote (cil.py)               test_unsuppress
  string_macro_not_constant (cil.py)            test_macro_constant
  ttt_string_key_by_storage (two_three_tree)    test_two_three_tree
  hash_set_keeps_duplicates (cil.py)            test_hash_set_and_character
  complement_is_negation (kl0 blt 53)           test_complement
  absolute_cut_keeps_own (kl0 pmi d8)           test_absolute_cut
  putf_at_not_taken (apps_simpos putf `@`)      test_catalogue, test_install_messages,
                                                test_stages, test_stop, test_workspace
  catch_by_refute_send (cil.py model removed)   test_catalogue, test_install_messages,
                                                test_stop, test_workspace
  compiler_state_dropped (INSTALL rewrite)      test_catalogue, test_install_messages,
                                                test_stages, test_stop, test_workspace
  workspace_vi_a_list (term_of_line wrap)       test_stop, test_workspace

Injections, OBSERVED 2026-12-16 (the same command; 16 more, all caught):
  bind_hook_off (kl0 BIND_HOOK)                 test_bound_runs_at_once, test_chain_and_nested,
                                                test_failing_goal_fails_binding,
                                                test_head_binding_sees_whole_value,
                                                test_runs_when_bound, test_two_hooked_made_one,
                                                test_undone_on_backtracking
  hook_never_woken (kl0 bind)                   test_chain_and_nested, test_failing_goal_fails_binding,
                                                test_head_binding_sees_whole_value,
                                                test_runs_when_bound, test_two_hooked_made_one
  hook_not_undone (kl0 HookUndo)                test_undone_on_backtracking
  var_var_hooks_lost (kl0 hook_bound)           test_two_hooked_made_one
  wake_mid_structure (kl0 wake_hooks)           test_head_binding_sees_whole_value
  hook_registers_lost (kl0 resume)              test_bound_runs_at_once, test_chain_and_nested,
                                                test_two_hooked_made_one
  hook_goal_no_shared_vars (espc bind_hook)     test_bound_runs_at_once, test_chain_and_nested,
                                                test_head_binding_sees_whole_value,
                                                test_runs_when_bound, test_two_hooked_made_one
  when_3_a_macro (espc item_clause)             setUpClass
  messenger_width_11 (messenger.esp)            test_messenger_fits
  menu_item_id_passed_over (pmacs_window)       test_workspace
  key_assign_not_run (pmacs_window line_key)    test_workspace
  submenu_no_regrow (cil.py menu_regrow)        test_workspace
  get1_missing (pmacs_window get1/2)            test_editor_ended, test_tracer_and_editor_opened
  set_size_ch_missing (basic_window set_size)   test_editor_ended, test_tracer_and_editor_opened
  die_runs_on (cil.py die/1 model)              test_editor_ended
  input_window_missing (pmacs_window)           test_editor_ended, test_tracer_and_editor_opened

Injections, OBSERVED 2026-12-18 (the same command, all 35 re-run; 35
caught).  The 2026-12-18 tests widened earlier sets: putf_at_not_taken,
catch_by_refute_send and compiler_state_dropped now also fail
test_messenger_fits (and compiler_state_dropped no longer test_stages);
get1_missing and set_size_ch_missing now fail test_editor_ended,
test_inspector_ended, test_inspector_started,
test_tracer_and_editor_opened, test_tracer_ended.  Six more:
  code3_not_rewritten (espc code/3)             test_code_and_location
  code_never_code (kl0 blt 07)                  test_code_and_location
  location_no_row (espc BUILTINS)               setUpClass, test_editor_ended, test_inspector_ended,
                                                test_inspector_started, test_stages,
                                                test_tracer_and_editor_opened, test_tracer_ended
  code2_no_row (espc BUILTINS)                  the same seven
  string_buffer_set_max_missing (cil.py)        test_editor_ended, test_inspector_ended,
                                                test_inspector_started, test_tracer_and_editor_opened
  show_both_primaries (cil.py show_once off)    test_inspector_started, test_tracer_ended
  appended_no_cut (as_superior.esp) was NOT caught and is not in the
  table: appended/3's second clause, left as an alternative, fails at once
  on retry, so the tracer's fall-back passes it; the cut is kept as
  hygiene (no answer changes), the load-bearing fix is show_once

Injections, OBSERVED 2026-12-27 (the whole table, 45, all caught; the 35
above with the same sets; every set is in the JSON's `expect`).  Ten new,
on Trace:
  trace_capsule_not_defined, buffer_without_name_fails: nothing compiled,
                                                test_answer, test_compiled_in_the_editor,
                                                test_one_key_a_leash_point, test_printed_trace
  prompt_in_inferior_form_unread (pmacs_window) those and test_gate_menu_closed
  trace_module_not_on                           test_one_key_a_leash_point, test_printed_trace
  trace_expand_left_off                         test_printed_trace
  on_off_menu_read_twice (cil.py as_menu_input) test_gate_menu_closed
  see_buffer_missing, suspended_reader_woken, on_off_item_not_turned
                                                test_answer, test_one_key_a_leash_point,
                                                test_printed_trace
  nameless_class_refused                        test_answer, test_printed_trace
And putf_window_pool_unused (pmacs_window putf/3, the same day):
                                                test_printed_trace, test_putf_window_operators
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

LIMIT = 1200     # s for a session (install about 240 s measured, 2026-12-15; 1200 since the tools route, 2026-12-16)
_RUN = {}


def have_archive():
    try:
        import cil
        cil.archive()
        return True
    except Exception:
        return False


def session(route):
    """(stop, report) of the route, run once in a child process"""
    if route not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'cil.py'), 'run', '--route', route, '--report']
        try:
            env = dict(os.environ, PYTHONIOENCODING='utf-8')
            p = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', timeout=LIMIT, env=env)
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


_COMPILED = {}


def compiled():
    if not _COMPILED:
        import cil
        ts, rep = cil.compile_package()
        _COMPILED['ts'], _COMPILED['rep'] = ts, rep
    return _COMPILED['ts'], _COMPILED['rep']


class Units(unittest.TestCase):
    """The two kl0 rows CIL added, on a small class (no archive needed):
    complement/2, blt 53 (INFERENCE row: R is ~X, as cil es_gin.esp
    absolute_position/2 needs it for search_string_difference/3's
    negative ~k); absolute_cut/1, pmi d8 (INFERENCE row; meaning PRINTED,
    TM-388 4.6 folio 112: the alternatives below the Level, that Level's
    own included, are cut)."""
    T = '''class t has
:c(C, X, R) :- complement(X, R);
:a(C, X, R) :- aa(X, R);
:k(C, X, R) :- kind(X, R);
:l(C, R) :- V = {a, b}, first_location(V, L), kind(L, R);
local
kind(X, {code, Y}) :- code(X, Y, _), !;
kind(X, location) :- location(X), !;
kind(_, other);
gen(1); gen(2); gen(3);
aa(X, R) :- level(L), gen(R), R >= X, absolute_cut(L);
aa(_, none);
end.'''

    @classmethod
    def setUpClass(cls):
        import espc
        import kl0 as K
        ts, failed = espc.compile_text(cls.T, 'user')
        assert not failed and not any(t.refusals for t in ts), (failed, [t.refusals for t in ts])
        cls.K = K
        cls.m = K.Machine(espc.library(ts))

    def run_(self, sel, x):
        return repr(self.K.call_class_method(self.m, 'user##t', sel, [x, self.K.Var()]))

    def test_complement(self):
        self.assertEqual([self.run_('c', x) for x in (0, 5, -6)], ['[[0, -1]]', '[[5, -6]]', '[[-6, 5]]'])

    def test_code_and_location(self):
        # code/3 is Y = 0 and code/2, blt 07 (cil src/cil_kl0.esp:67, HELD);
        # location/1 blt 0a (2026-12-18, INFERENCE rows; es_ins.esp
        # is_type/3): a code reference is code, a location a location, the
        # rest neither
        K = self.K
        co = self.m.code('user##t')
        ref = K.CodeRef(co, min(co.preds))
        self.assertEqual(self.run_('k', ref), '[[%r, {code,0}]]' % ref)
        self.assertEqual([self.run_('k', x) for x in (5, K.Atom('a'))], ['[[5, other]]', '[[a, other]]'])
        self.assertEqual(repr(K.call_class_method(self.m, 'user##t', 'l', [K.Var()])), '[[location]]')

    def test_absolute_cut(self):
        # gen/1's other answers and aa's second clause both cut: one
        # answer; X=9 (no gen answer) reaches the second clause
        self.assertEqual([self.run_('a', x) for x in (2, 9)], ['[[2, 2]]', '[[9, none]]'])


class BindHook(unittest.TestCase):
    """bind_hook/2 (CIL follow-ups, 2026-12-16): espc compiles the goal as a
    local predicate of one argument, the vector of its shared variables,
    and a blt 8a with the variable, a code reference and that vector
    (kl0_opcodes.tsv row 8a, KNOWN-PLAINTEXT sancho2##sancho5); kl0 runs
    the goal at once when the variable is bound, else when it is bound
    (PRINTED, ESPtex program-e.tex:1865-1890), at the next instruction
    boundary with the registers kept (kl0 wake_hooks, OURS).  The cases are
    the forms the CIL capsules use (cil_con.spec, cil_pst.spec, cil_mta.esp,
    ms_utl.esp list_size/2): a goal that fails the binding, a hook undone
    on backtracking, two hooked variables made one, a hook that binds
    another hooked variable, nested hooks, a hook on a variable's first
    occurrence, and a binding by head unification."""
    T = '''class tb has
:b1(C, R) :- X = 3, bind_hook(X, R = X);
:b2(C, R) :- bind_hook(X, R = done(X)), X = 5;
:b3(C, R) :- (bind_hook(X, X > 10), X = 5, R = no ; R = failed);
:b4(C, R) :- (bind_hook(X, fail), fail ; true), X = 1, R = ok;
:b5(C, R) :- bind_hook(X, add(X, 1, A)), bind_hook(Y, add(Y, 2, B)), X = Y, Y = 10, R = {A, B};
:b6(C, R) :- bind_hook(X, Y = X), bind_hook(Y, R = got(Y)), X = 7;
:b7(C, L, S) :- ls(L, S);
:b8(C, X, R) :- bind_hook(X, true), R = {X, X};
:b9(C, R) :- bind_hook(X, whole(X, R)), p(X);
:b10(C, R) :- bind_hook(A, bind_hook(B, R = both(A, B))), A = 1, B = 2;
:b11(C, R) :- when(1, R, 2);
local
when(A, B, C) :- B = {A, C};
ls([], 0) :- !;
ls([H|T], S) :- bind_hook(TS, add(TS, 1, S)), !, ls(T, TS);
p(f(_, 1));
whole(f(A, B), R) :- unbound(B), !, R = partial;
whole(_, whole);
end.'''

    @classmethod
    def setUpClass(cls):
        import espc
        import kl0 as K
        ts, failed = espc.compile_text(cls.T, 'user')
        assert not failed and not any(t.refusals for t in ts), (failed, [t.refusals for t in ts])
        cls.K = K
        cls.m = K.Machine(espc.library(ts))
        cls.listing = espc.listing(ts[0])

    def run_(self, sel, *args):
        K = self.K
        return repr(K.call_class_method(self.m, 'user##tb', sel, list(args) + [K.Var()]))

    def test_compiled_form(self):
        # the goal a local of one argument named $Parent/N$K, called by
        # code reference; blt 8a in the clause
        self.assertIn('<local or $b2/2$0/1>', self.listing)
        self.assertIn('blt 8a', self.listing)
        self.assertIn("pool ('code',", self.listing)

    def test_bound_runs_at_once(self):
        self.assertEqual(self.run_('b1'), '[[3]]')
        self.assertEqual(self.run_('b8', 4), '[[4, {4,4}]]')

    def test_runs_when_bound(self):
        self.assertEqual(self.run_('b2'), '[[{done,5}]]')
        self.assertEqual(self.run_('b7', self.K.Cons(1, self.K.Cons(2, self.K.Cons(3, self.K.Atom('[]'))))),
                         '[[[1,2,3], 3]]')

    def test_failing_goal_fails_binding(self):
        self.assertEqual(self.run_('b3'), '[[failed]]')

    def test_undone_on_backtracking(self):
        self.assertEqual(self.run_('b4'), '[[ok]]')

    def test_two_hooked_made_one(self):
        self.assertEqual(self.run_('b5'), '[[{11,12}]]')

    def test_chain_and_nested(self):
        self.assertEqual(self.run_('b6'), '[[{got,7}]]')
        self.assertEqual(self.run_('b10'), '[[{both,1,2}]]')

    def test_head_binding_sees_whole_value(self):
        self.assertEqual(self.run_('b9'), '[[whole]]')

    def test_local_when_3(self):
        # a local when/3 (cil_mta.esp:335, which solve/2 calls) is a
        # predicate, not a macro's `when` tail
        self.assertEqual(self.run_('b11'), '[[{1,2}]]')


class Shared(unittest.TestCase):
    """The shared rows CIL needed, each on a small case (no archive): the
    reader (psi/esp_reader.py, psi/mendels_simpos.py read_one), the SPEC
    back end's `` (cil.unsuppress), constant macros (cil.macro_constant),
    two_three_tree (psi/two_three_tree.py) and the session classes
    hash_set and character (cil.SIMPOS_SRC and MODELS)."""

    def read(self, text):
        import kl0 as K
        import mendels_simpos as MS
        pool = [('^', 'xfy', 200), ('!', 'xfx', 100)]
        out, rest = [], text
        while rest.strip():
            r = MS.read_one(K, rest, pool)
            if r is None:
                break
            t, rest = r
            out.append(t)
        return out

    def shape(self, t):
        """T's text with its variables as _"""
        import re
        return re.sub(r'_G\d+', '_', repr(t))

    def test_reader_braces(self):
        # `{}` the empty vector (INFERENCE, cil_pst.spec:245)
        self.assertEqual([self.shape(t) for t in self.read('X = {}.')], ['{=,_,{}}'])

    def test_reader_functional(self):
        # a name followed by `(` with no space is a functional term, an
        # operator or not (cil_pst.spec `^(...)`, cil_tst.spec `@@(`)
        self.assertEqual([self.shape(t) for t in self.read('f(^(a,b)).')], ['{f,{^,a,b}}'])
        self.assertEqual([self.shape(t) for t in self.read('g(@@(a)).')], ['{g,{@@,a}}'])

    def test_reader_next_clause(self):
        # read_one's rest after a clause ending in `N-1,...)`: the next
        # clause's `-1` is read whole (cil_tst.spec same_vector/3)
        self.assertEqual([self.shape(t) for t in self.read('same(N-1,X,Y).\nsame(-1,_,_).')],
                         ['{same,{-,_,1},_,_}', '{same,-1,_,_}'])

    def test_unsuppress(self):
        # ``(h(f(X)) :- unify(X, L/V)) as a method: each compound argument
        # of the head and of the body goal keeps a `` (espc reads L/V as a
        # structure, not a division)
        import kl0 as K
        import cil
        X, L, V = K.Var(), K.Var(), K.Var()
        A = K.Atom
        meth = K.Vec([A(':-'), K.Vec([A('h'), K.Vec([A('f'), X])]),
                      K.Vec([A('unify'), X, K.Vec([A('/'), L, V])])])
        self.assertEqual(self.shape(cil.unsuppress(K.Vec([A('``'), meth]))),
                         '{:-,{h,{``,{f,_}}},{unify,_,{``,{/,_,_}}}}')

    def test_macro_constant(self):
        import kl0 as K
        import cil
        a = K.Str('a')
        self.assertEqual(cil.macro_constant(K, K.Vec([K.Atom('#'), a])), a.codes()[0])
        s = K.Str('ab')
        self.assertIs(cil.macro_constant(K, K.Vec([K.Atom('#'), K.Atom('string'), s])), s)
        self.assertIsNone(cil.macro_constant(K, K.Vec([K.Atom('f'), a])))

    def machine(self, src):
        import espc
        import kl0 as K
        ts, failed = espc.compile_text(src, 'user')
        self.assertFalse(failed)
        return K.Machine(espc.library(ts))

    def test_two_three_tree(self):
        import kl0 as K
        import two_three_tree as T
        m = self.machine('''class t has
:put(C, T, O, Key, T2) :- :add_at(#two_three_tree, T, O, Key, T2);
:get(C, T, O, Key) :- :get_at(#two_three_tree, T, O, Key);
:rm(C, T, O, Key, T2) :- :remove_at(#two_three_tree, T, O, Key, T2);
:all(C, T, L) :- :get_contents(#two_three_tree, T, L);
end.''')
        T.install(m)

        def call(sel, args):
            return K.call_class_method(m, 'user##t', sel, args)
        (r,) = call('put', [K.NIL, K.Atom('one'), K.Str('b'), K.Var()])
        (r,) = call('put', [r[-1], K.Atom('two'), K.Str('a'), K.Var()])
        t2 = r[-1]
        (r,) = call('all', [t2, K.Var()])
        # in key order: strings by their text
        self.assertEqual([K.deref(o) for _s, _k, o in T._items(r[-1])], [K.Atom('two'), K.Atom('one')])
        # a string made anew finds its key (== on the text)
        self.assertEqual(K.deref(call('get', [t2, K.Var(), K.Str('b')])[0][1]), K.Atom('one'))
        # any term as a key: by ==, a variable only itself
        v = K.Var()
        (r,) = call('put', [K.NIL, K.Atom('x'), v, K.Var()])
        self.assertEqual(K.deref(call('get', [r[-1], K.Var(), v])[0][1]), K.Atom('x'))
        self.assertEqual(call('get', [r[-1], K.Var(), K.Var()]), [])
        (r,) = call('rm', [t2, K.Var(), K.Str('a'), K.Var()])
        self.assertEqual(K.deref(r[1]), K.Atom('two'))
        self.assertEqual(len(T._items(r[-1])), 1)
        # the held one-entry tree b([], Key, Object, []) (es_wks.esp:924)
        b = K.Vec([K.Atom('b'), K.NIL, K.Str('V'), K.Atom('val'), K.NIL])
        self.assertEqual(K.deref(call('get', [b, K.Var(), K.Str('V')])[0][1]), K.Atom('val'))

    def test_putf_window_operators(self):
        # a Pmacs window's putf/3 writes a term (`\\q`) with the window's own
        # operators, as putt/2 does (2026-12-27; CIL's `?`, a postfix one);
        # with none, as before
        import cil
        import fep_bridge as FB
        import kl0 as K
        m, A = FB.PsiSide().m, K.Atom
        m.reset()
        w = K.call_class_method(m, 'simpos##pmacs_window', 'create', [K.NIL, K.Var()])[0][1]

        def send(obj, name, *args):
            m.reset()
            self.assertTrue(any(True for _ in m.solve_send(obj, name, list(args) + [obj])), name)
        t = K.Vec([A('integer'), K.Vec([A('?'), A('x')])])
        send(w, 'putf', K.Str('\\q\n'), K.Cons(t, K.NIL))
        pool = K.Var()
        m.reset()
        next(iter(m.solve_send(w, 'get_parsing_operator', [pool, w])))
        send(K.deref(pool), 'add_operator', A('?'), A('xf'), 180)
        send(w, 'putf', K.Str('\\q\n'), K.Cons(t, K.NIL))
        self.assertEqual(cil.pmacs_text(m, w), "integer('?'(x))\ninteger(x?)\n")

    def test_hash_set_and_character(self):
        import cil
        import espc
        import kl0 as K
        ts, failed = espc.compile_text(cil.SIMPOS_SRC + '''
class u has
:hs(C, L) :- :create(#hash_set, S), :add(S, b), :add(S, a), :add(S, b), :get_contents(S, L);
:up(C, X, Y) :- :to_uppercase(#character, X, Y);
end.''', 'simpos')
        self.assertFalse(failed)
        m = K.Machine(espc.library(ts))
        for key, f in cil.MODELS.items():
            if key[0] == 'simpos##character':
                m.models[key] = f
        (r,) = K.call_class_method(m, 'simpos##u', 'hs', [K.Var()])
        self.assertEqual(repr(r[-1]), '[b,a]')
        (r,) = K.call_class_method(m, 'simpos##u', 'up', [0x2361, K.Var()])
        self.assertEqual(r[-1], 0x2341)
        self.assertEqual(K.call_class_method(m, 'simpos##u', 'up', [0x2330, K.Var()]), [])


@unittest.skipUnless(have_archive(), 'the CIL archive is not here')
class Session(unittest.TestCase):
    """the `session` route (module doc)"""

    @classmethod
    def setUpClass(cls):
        cls.stop, cls.rep = session('session')

    def test_stages(self):
        self.assertEqual(self.rep.get('stages'),
                         ['menu', 'shell', 'cil_install', 'menu_2', 'coordinator_2', 'spec_es',
                          'workspace', 'module', 'environment', 'cil', 'goal'])

    def test_install_messages(self):
        # INSTALL.esp's messages in the MESSAGE window, in order
        lines = [t[1] for t in self.rep['texts'].get('standard_io_window', []) if t[1]]
        self.assertEqual(lines[:7], ['!!install starting !!\n', '!!ms install end!!\n', '!!es install end!!\n',
                                     '!!ds install end!!\n', '!!spec install end!!\n',
                                     '!!cil install end!!\n', '!!install end !! 0:0\n'])
        self.assertEqual(self.rep['texts'].get('shell_window'), [['shell_1', '$ call cil_install\n$ ']])

    def test_catalogue(self):
        # every class the SPEC back end made is catalogued and loaded, with
        # no predicate refused: since bind_hook/2 (blt 8a, 2026-12-16) the
        # 80 of constraint##builtin (64), pst##builtin (11) and tst##builtin
        # (5) compile.  186: the 187 of 2026-12-15 less the OURS class
        # spec_es##cil_bind_hook, which is gone
        cat = self.rep['catalogue']
        self.assertEqual(len(cat), 186)
        self.assertEqual([c for c, e in cat.items() if e['failed'] or not e['loaded']], [])
        self.assertEqual({c: (e['refused'], e['causes']) for c, e in cat.items() if e['refused']}, {})

    def test_messenger_fits(self):
        # the MESSAGE window holds its last line whole: cells of the
        # font's width (SPEC's 16-dot font), not 11 dots a character
        # (2026-12-16: only "をロード中です" stayed before)
        m = self.rep['messenger']
        last = [t[1] for t in self.rep['texts'].get('standard_io_window', [])
                if t[0] == ' MESSAGE' and t[1]]
        self.assertEqual(m['cw'], 16)
        self.assertTrue(last and len(last[-1].rstrip('\n')) <= m['cols'], (last[-1:], m))

    def test_workspace(self):
        # the workspace's command window: `environment.` from the clicks
        # 「モジュール」 then 環境設定をする (do_menu/1 by set_key_assign/4,
        # 2026-12-16; nothing is typed before the capsule), the environment
        # set, the prompt CIL> and the manual's goal answered as printed
        self.assertEqual(self.rep.get('workspace'),
                         '\n\nSPEC> environment.\n\n環境 cil が設定されました\n\n'
                         'CIL> A = {a/1},  B= A!a.\n\nA => {a/1}\nB => 1\n成功\n\nCIL> ')

    def test_stop(self):
        # waiting for the next goal: every process waits
        self.assertTrue((self.stop or '').startswith('would suspend: no process is ready'), self.stop)



@unittest.skipUnless(have_archive(), 'the CIL archive is not here')
class Manual(unittest.TestCase):
    """The examples of the LTB manual's CIL volume (TM-756, CIL 3.6, 1989:
    PDF pp.55-57, folios 3-5, and pp.115-120, folios 63-68) typed at the
    workspace of the held CIL 4.0 (route `manual`, one install).  PRINTED: the
    answers.  `_` is a variable without a value (the workspace writes A, B..);
    a goal's variables are numbered (cil.manual_goal, OURS).

    Two answers are the printed ones in another order (4.0 against 3.6, held
    code): subpat's and frontier's lists.  Not typed: the examples that need
    a program or `;`.

    What the examples needed: method_call/3 and code/2 of the held
    kl0##builtin (cil.py REWRITES), quote_atom/1 of the window.

    Injections: tools/injections/cil.json, 2026-12-28 round."""
    ANSWERS = [
        ({'X': '{x/a,y/b}'}, 1), ({}, 0), ({'X': '2', 'Y': '{c/1}'}, 1), ({'X': '2'}, 1), ({}, 0),
        ({'X': '{a/1,b/1}', 'Y': '{a/1,b/1}'}, 1), ({'X': '{x/1,y/1,z/1}', 'Y': '{x/1,y/1,z/1}'}, 1),
        ({'X': '3'}, 1), ({'X': '{a/1,b/2,c/3}'}, 1), ({'X': '{a/1,b/1}', 'Y': '{a/1,b/1}'}, 1),
        ({'P': '1', 'Q': '2'}, 1),
        ({}, 1), ({}, 0), ({'X': '_', 'Y': '_'}, 1),
        ({'A': '1', 'B': '2'}, 1), ({}, 0, 'ok'),
        ({'R': 'false', 'X': '1', 'Y': '4'}, 1), ({'C': 'true', 'I': '1', 'J': '1', 'R': 'true'}, 1),
        ({'A': '_', 'X': '{a/_}', 'Y': '{a/2}'}, 1), ({'X': '_'}, 1), ({'L': 'c', 'X': '{a/1,b/2,c/3}'}, 1),
        ({'V': '2'}, 1), ({}, 0), ({'L': 'a', 'V': '1'}, 1),
        ({'Set': '[a,b]'}, 1), ({'Record': '[(a,1),(b,2)]'}, 1), ({'X': 'a,1', 'Y': 'b,3', 'Z': 'end', 'W': '_'}, 1),
        ({'X': '1', 'P1': '{a/1,b/2}', 'P2': '{a/1,c/3}'}, 1), ({'X': '2', 'P1': '{a/1,b/2}', 'P2': '{a/1,b/2,c/3}'}, 1),
        ({'Y': '3'}, 1), ({'X': '1', 'P1': '{a/1,b/2}', 'P2': '{a/1,b/3}'}, 1),
        ({'P': '{b/2}'}, 1), ({'U': '{a/2,c/1}'}, 1),
        # printed [(b,1,Y),(c,X,2)|Z]-Z
        ({'P1': '{b/1,c/_}', 'P2': '{a/2,b/_,c/2,d/2}', 'X': '_', 'Y': '_', 'D': '[(c,_,2),(b,1,_)|_]-_'}, 1),
        ({'Y': '_'}, 1), ({}, 0),
        ({'P1': '{a/1}', 'P2': '{a/_,b/2}', 'D': '[(a,1,_)|_]-_'}, 1), ({'L': '[(b,2,3)]'}, 1),
        ({'A': '_', 'B': '_', 'L': '[g(b)=_,a=_]'}, 1),         # printed [(a=A),(g(b)=B)]
        ({}, 0), ({'L': '[a=b]'}, 1),
        # when a hook runs: freeze's goal at the binding, before the goal
        # after it; when's only when no variable is left
        ({'X': 'f(1)', 'M': '1'}, 1, '1ok2'), ({'X': 'f(1)', 'M': '1'}, 1, '12ok'),
        ({'X': '1', 'R': 'true'}, 1), ({'X': '_', 'R': '_'}, 1), ({'X': '2', 'R': 'false'}, 1), ({}, 0),
        ({'X': '_', 'C': '_', 'R': '_'}, 1),
        ({'A': '_', 'B': '_', 'T': 'true'}, 1), ({'A': '_', 'T': '_'}, 1), ({'A': 'a', 'T': 'true'}, 1)]

    def test_printed_examples(self):
        import cil
        _, rep = session('manual')
        said = rep['workspace'].split('CIL> ')[1:]
        self.assertEqual(len(self.ANSWERS), len(cil.MANUAL_GOALS))
        for i, want in enumerate(self.ANSWERS):
            lines = [x for x in said[i].split('\n') if x.strip()]
            self.assertEqual(lines[0], cil.manual_goal(i))
            values, text = {}, ''
            for x in lines[1:-1]:
                m = re.match(r'(\w+)%d => (.*)$' % (i + 10), x)
                if m:                                   # a variable is written as a capital
                    values[m.group(1)] = re.sub(r'\b[A-Z]\b', '_', m.group(2))
                else:
                    text += x
            self.assertEqual((values, int(lines[-1] == '成功'), text), (want + ('',))[:3], lines[0])


@unittest.skipUnless(have_archive(), 'the CIL archive is not here')
class Tools(unittest.TestCase):
    """the `tools` route (2026-12-16, psi/readme/cil.md "The tools"): the
    tracer from spec_es (tracer.tex §トレーサの起動と終了), its command
    menu's 「終了」 and the confirm menu's 「はい」, and the tracer ends, its
    window killed (2026-12-18); the inspector from spec_es (inspector.tex
    §インスペクタの起動と終了), its three windows, 「終了」 and 「はい」, and
    it ends, its windows killed (2026-12-18); then the editor from spec_ds
    (editor.tex §エディタの起動と終了), a line typed, 「終了」 and 「はい」,
    and the editor ends"""

    @classmethod
    def setUpClass(cls):
        cls.stop, cls.rep = session('tools')

    def test_stages(self):
        self.assertEqual(self.rep.get('stages'),
                         ['menu', 'shell', 'cil_install', 'menu_2', 'coordinator_2', 'spec_es',
                          'tracer', 'tracer_exit', 'tracer_yes', 'select_1', 'spec_es_2', 'inspector',
                          'inspector_exit', 'inspector_yes', 'select_2', 'spec_ds', 'editor',
                          'editor_text', 'editor_exit', 'editor_yes'])

    def test_tracer_and_editor_opened(self):
        # one tracer window and one editor (its frame and edit window); the
        # line typed is in the edit window (input_window/2 stood in)
        t = self.rep.get('tools', {})
        self.assertEqual(len(t.get('tracer_window', [])), 1, t)
        self.assertEqual(len(t.get('editor_frame_window', [])), 1, t)
        self.assertEqual([e.get('text') for e in t.get('editor_edit_window', [])], ['goal :- true.\n'])

    def test_editor_ended(self):
        # OBSERVED 2026-12-16: the route runs to its end with no refusal
        # (the tracer's get1/2 read the menu's exit, its confirm menu sized
        # in ch() and read; the editor's input_window/2; the confirm menu
        # kept and asked alive/1) and the editor's 「はい」 ends its process
        # by die/1: the run stops with no process ready, the editor's the
        # one that ended, its registers under die/1's dispatcher
        where = self.rep.get('where', [])
        self.assertEqual(where[:1], ['simpos##process:die/1 + dispatcher @4'])
        self.assertIn('spec_ds##editor_body @81', where)
        self.assertEqual(self.stop, 'would suspend: no process is ready: <simpos##process> has ended')

    def test_tracer_ended(self):
        # 2026-12-18 (was OPEN): the confirm menu's yes fails command_loop/1's
        # first clause (`!, fail` in its disjunction, es_trc.esp:145-162),
        # the second ends the loop and goal/1 kills the tracer's window
        # (tracer.tex 「ウインドウが消えて」); the goal window's show/1 and
        # as_superior's list helpers leave no alternative to fail back to
        t = self.rep.get('tools', {})
        self.assertEqual(t.get('tracer_window'), [{'active': 0, 'killed': 1}])

    def test_inspector_started(self):
        # 2026-12-18 (was OPEN): inspector_body's goal/1 compiles (code/3 and
        # location/1 in is_type/3, blt 07 and 0a), so the SPEC compiler's
        # spec_es##inspector goal/0 calls it; the frame window, its
        # display, memory and command menus (inspector.tex: ディスプレイ・
        # メニュー, メモリ・メニュー, コマンド・メニュー) are drawn
        t = self.rep.get('tools', {})
        self.assertEqual(len(t.get('inspector_frame_window', [])), 1, t)
        self.assertEqual(len(t.get('inspector_message_window', [])), 1, t)
        self.assertGreater(self.rep['dots']['inspector'], self.rep["dots"]["spec_es_2"] + 2000)

    def test_inspector_ended(self):
        # 2026-12-18: 「終了」 then 「はい」: inspect_flow(exit, ...) kills the
        # message window and the frame window (inspector.tex 「ウインドウが
        # 消えてインスペクタが終了します」)
        t = self.rep.get('tools', {})
        self.assertEqual(t.get('inspector_frame_window'), [{'active': 0, 'killed': 1}])
        self.assertEqual(t.get('inspector_message_window'), [{'active': 0, 'killed': 1}])


@unittest.skipUnless(have_archive(), 'the CIL archive is not here')
class Trace(unittest.TestCase):
    """the `trace` route (2026-12-27): the manual's trace of a(X)
    (tracer.tex §トレース・コントロール・モデル, PRINTED): its program typed
    in the editor and compiled by the held SPEC compiler, its module traced
    with the expand box's gates on, the goal in the workspace, `c` at every
    leash point"""

    # the manual's listing: level, gate, goal (its variable X is A here,
    # the window's own naming; `X?` with CIL's own postfix operator, which
    # the tracer gives its goal window: putf's \\q, 2026-12-27)
    PRINTED = [('1', 'HCALL', 'a(A)'), ('1', 'HEXIT', 'a(A)'), ('1', 'BCALL', 'integer(A?)'),
               ('1', 'ECALL', 'bind_hook(A,integer(A))'), ('1', 'DGEN', 'integer(A),A'),
               ('1', 'EEXIT', 'bind_hook(A,integer(A))'), ('1', 'BEXIT', 'integer(A?)'),
               ('1', 'BCALL', 'one(A)'), ('2', 'HCALL', 'one(1)'), ('3', 'DCALL', 'integer(1)'),
               ('3', 'DEXIT', 'integer(1)'), ('2', 'HEXIT', 'one(1)'), ('1', 'BEXIT', 'one(1)')]

    @classmethod
    def setUpClass(cls):
        cls.stop, cls.rep = session('trace')

    def lines(self):
        import re
        ws = self.rep.get('tools', {}).get('tracer_goal_window', [])
        self.assertEqual(len(ws), 1, self.stop)
        return re.findall(r'(\d+) (\w+) *\((\w+) +(test/a) +\d+\)> +(.*?) *(\? child)? *\n',
                          ws[0]['text'] + '\n')

    def test_stages(self):
        self.assertEqual(self.rep.get('stages', [])[-6:],
                         ['use', 'use_a', 'goal', 'hcall', 'steps', 'answer'])

    def test_printed_trace(self):
        # every line of the manual's listing, in its order.  The held
        # tracer shows two more pairs, the expansion `true` of a head with
        # nothing to expand (E1, E5), which the listing leaves out
        got = [(lv, g, goal) for lv, g, _box, _m, goal, _c in self.lines()]
        self.assertEqual([x for x in got if x[2] != 'true'], self.PRINTED)
        self.assertEqual([x for x in got if x[2] == 'true'],
                         [('1', 'ECALL', 'true'), ('1', 'EEXIT', 'true'),
                          ('2', 'ECALL', 'true'), ('2', 'EEXIT', 'true')])

    def test_one_key_a_leash_point(self):
        # one `c` a leash point (unhook_reader): every gate but DGEN stops
        # and is answered `child`
        self.assertEqual([g for _l, g, _b, _m, _t, child in self.lines() if not child], ['DGEN'])

    def test_gate_menu_closed(self):
        # the gate menu's 「終了」, the second click it is given, reaches
        # as_on_off_menu's read/2 as exit(on), and the menu goes (「ゲート・
        # メニューが消えます」, tracer.tex)
        t = self.rep.get('tools', {})
        self.assertEqual(t.get('tracer_gate_menu'), [{'active': 0, 'killed': 0}])

    def test_answer(self):
        # `X => 1`, 成功 (the manual's yes), the prompt again
        self.assertTrue(self.rep.get('workspace', '').endswith('CIL> a(X).\n\nX => 1\n成功\n\nCIL> '),
                        self.rep.get('workspace'))
        self.assertTrue((self.stop or '').startswith('would suspend: no process is ready'), self.stop)

    def test_compiled_in_the_editor(self):
        # the SPEC compiler, from the editor's コンパイル, made test##a
        self.assertIn('test##a', self.rep.get('catalogue', {}))
        self.assertEqual(self.rep['catalogue']['test##a'], {'failed': False, 'loaded': True, 'refused': 0,
                                                            'causes': []})


if __name__ == '__main__':
    unittest.main()
