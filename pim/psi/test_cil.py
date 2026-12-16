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
           command `environment.`, the capsule cil, and the manual's goal
           `A = {a/1},  B= A!a.` (workspace.tex §ゴールの実行):
           `A => {a/1}`, `B => 1`, 成功 (the manual's English `yes`).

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

LIMIT = 900      # s for a session (install about 240 s measured, 2026-12-15)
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
local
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

    def test_absolute_cut(self):
        # gen/1's other answers and aa's second clause both cut: one
        # answer; X=9 (no gen answer) reaches the second clause
        self.assertEqual([self.run_('a', x) for x in (2, 9)], ['[[2, 2]]', '[[9, none]]'])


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
                          'workspace', 'environment', 'cil', 'goal'])

    def test_install_messages(self):
        # INSTALL.esp's messages in the MESSAGE window, in order
        lines = [t[1] for t in self.rep['texts'].get('standard_io_window', []) if t[1]]
        self.assertEqual(lines[:7], ['!!install starting !!\n', '!!ms install end!!\n', '!!es install end!!\n',
                                     '!!ds install end!!\n', '!!spec install end!!\n',
                                     '!!cil install end!!\n', '!!install end !! 0:0\n'])
        self.assertEqual(self.rep['texts'].get('shell_window'), [['shell_1', '$ call cil_install\n$ ']])

    def test_catalogue(self):
        # every class the SPEC back end made is catalogued and loaded; the
        # refusals are bind_hook/2's (BLT-bind_hook_2) and their callers
        cat = self.rep['catalogue']
        self.assertEqual(len(cat), 187)
        self.assertEqual([c for c, e in cat.items() if e['failed'] or not e['loaded']], [])
        self.assertEqual({c: (e['refused'], e['causes']) for c, e in cat.items() if e['refused']},
                         {'constraint##builtin': (64, ['built-in bind_hook/2']),
                          'pst##builtin': (11, ['built-in bind_hook/2']),
                          'tst##builtin': (5, ['built-in bind_hook/2'])})

    def test_workspace(self):
        # the workspace's command window: the environment set, the prompt
        # CIL> and the manual's goal answered as printed
        self.assertEqual(self.rep.get('workspace'),
                         '\n\nSPEC> environment.\n\n環境 cil が設定されました\n\n'
                         'CIL> A = {a/1},  B= A!a.\n\nA => {a/1}\nB => 1\n成功\n\nCIL> ')

    def test_stop(self):
        # waiting for the next goal: every process waits
        self.assertTrue((self.stop or '').startswith('would suspend: no process is ready'), self.stop)


if __name__ == '__main__':
    unittest.main()
