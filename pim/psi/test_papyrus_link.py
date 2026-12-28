#!/usr/bin/env python3
"""PAPYRUS with its execution system P_TERM (IFS No.23; psi/papyrus_link.py):
the PSI side on kl0 against the packets of the live runs (PIMOS on
ref/native, psi/app_tapes/papyrus_*.json), every packet the PSI sends
compared.  No checkpoint needed.  About 110 s: the three sessions run side
by side, the held proof `primes` (its text drawn at Load) the longest.

    python3 psi/test_papyrus_link.py

The oracles: `imp_test`, the program ICOT saved with the held proof
(HELD, RUNS-MATCHES); `manual`, the manual's printed extraction rules
applied to 3.9's proof (p28; the manual prints no program: that program is
imp_test's too); `primes`, the numbers typed, sieved here (no printed run:
RUNS-NO-ORACLE, checked by meaning).

Injections: tools/injections/papyrus_link.json (python3 tools/inject_run.py),
the observed sets in its `expect` fields."""
import concurrent.futures
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, '..', 'tools'), HERE):
    sys.path.insert(0, _p)
import papyrus as P  # noqa: E402

TAPES = os.path.join(HERE, 'app_tapes', 'papyrus_%s.json')
ENDED = 'would suspend: no process is ready: <simpos##process> has ended'


def run(name):
    """one session replayed (in a process of its own): what the tests read"""
    import struct
    import fep_bridge as FB
    import papyrus_link as L
    import simpos_fs as FS
    app = L.APPS[name]
    try:
        res, psi, left, tape = app.replay(TAPES % name)
    except AssertionError as e:         # a packet differs from the live run's
        return dict(error=str(e)[:600])
    programs = []
    for e in tape['exchanges']:
        for raw in e['from_psi']:
            p = FB.show(bytes.fromhex(raw))
            if len(p) == 4 and p[2] == 1 and p[3][:2] in (b'#l', b'!N'):
                programs.append(FS.text_of(struct.unpack('>%dH' % (len(p[3]) // 2), p[3])))
    return dict(error=None, stop=res['stop'], left=res['left'], exchanges=len(left), programs=programs,
                pimos=tape['result']['pimos'], seen=psi.seen['end'], screens=app.screens_differ(psi))


_RESULTS = {}


def results():
    if not _RESULTS:
        names = ('manual', 'imp_test', 'primes')
        with concurrent.futures.ProcessPoolExecutor(3) as ex:
            _RESULTS.update(zip(names, ex.map(run, names)))
    return _RESULTS


def held_proof(name):
    """(its machine's kl0, the 25 fields of the saved proof cap_proof##NAME)"""
    import kl0 as K
    import ptfdump as D
    lib = K.load_six()
    m = K.Machine(lib)
    data = P.archive()['PACKAGE/cap_proof.pak.1']
    lib.load_ptf(data, 'cap_proof')
    for r in D.parse_bytes(data)[2]:
        K._RECORDS[r['id']] = r
        K.load_held_clauses(m, r)
    fact = K.dynamic_store(lib)[('cap_proof##' + name, 'data', 1)][0][1]
    return K, K.deref(K.deref(fact).args[1]).args


def renamed(program):
    """a program's text, its new_atom names numbered in their order"""
    names = {}
    return re.sub(r"'\$\$atom\$[0-9A-F]+'", lambda m: 'N%d' % names.setdefault(m[0], len(names)), program)


class Sessions(unittest.TestCase):
    def whole(self, name):
        r = results()[name]
        self.assertIsNone(r['error'])
        self.assertEqual((r['stop'], r['left'], r['exchanges']), (ENDED, [], 0))
        self.assertRegex(r['pimos'], r'^nothing left to run')
        self.assertTrue(r['seen']['EXECUTION WINDOW'].endswith('\n*** end of execution ***'))
        self.assertEqual(len(r['programs']), 1)
        self.assertEqual(r['screens'], [])
        return r

    def test_manual_3_9(self):
        # p28 (PRINTED): imp_intro <- lambda(C,E), imp_elim^C^D <- app(D,C)
        r = self.whole('manual')
        self.assertEqual(renamed(r['programs'][0]), 'lambda(N0,lambda(N1,app(N0,N1)))')

    def test_imp_test_is_icots_program(self):
        r = self.whole('imp_test')
        K, fields = held_proof('imp_test')

        def text(t):
            t = K.deref(t)
            if isinstance(t, K.Vec):
                return '%s(%s)' % (K.deref(t.args[0]).name, ','.join(map(text, t.args[1:])))
            return "'%s'" % t.name
        self.assertEqual(r['programs'][0], text(fields[23]))

    def test_primes(self):
        import papyrus_link as L
        r = self.whole('primes')
        out = []
        for n in L.NUMBERS:
            if n and all(n % q for q in out):
                out.append(n)
        self.assertEqual((r['seen']['win2'], r['seen']['win3']), (''.join(map(str, out)), 'OK'))
        # nothing of the proof's own variables is left free in the program
        self.assertNotIn('v_1', r['programs'][0])


class Units(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import simpos_live as SL
        cls.sess = SL.Session(SL.Screen(None))
        P.install(cls.sess.m)
        cls.m = cls.sess.m

    def goal(self, text):
        import espc
        import kl0 as K
        Units.n = getattr(Units, 'n', 0) + 1
        name = 'papyrus_link_unit%d' % Units.n
        ts, failed = espc.compile_text('class %s has\n:go(_) :- %s;\nend.\n' % (name, text), 'user')
        self.assertFalse(failed, failed)
        for t in ts:
            self.m.lib.add(t)
        self.m.reset()
        return len(K.call_class_method(self.m, 'user##' + name, 'go', [], limit=1)) > 0

    def test_new_atom_names(self):
        # HELD: 29 atoms of cap_proof.pak are named `$$atom$` and hexadecimal
        # capitals, each its own (ptfdump's symbols)
        import ptfdump as D
        syms = {s for r in D.parse_bytes(P.archive()['PACKAGE/cap_proof.pak.1'])[2]
                for s in r['syms'] if isinstance(s, str) and 'atom$' in s}
        self.assertEqual(len(syms), 29)
        for s in syms:
            self.assertRegex(s, r'^\$\$atom\$[0-9A-F]{4}$')
        self.assertTrue(self.goal(
            'new_atom(A), new_atom(B), A \\== B, :get_atom_string(#symbolizer, A, S), '
            ':get_atom_string(#symbolizer, B, T), \\+ equal_string(S, T), '
            'substring(S, 0, 7, H), equal_string(H, "$$atom$"), :enter_atom(#symbolizer, C, S), C == A'))

    def test_getl_fails_at_the_end(self):
        self.assertTrue(self.goal(
            ':create(#standard_io_buffer, B), :putl(B, "x"), :putl(B, "y"), :getl(B, S), equal_string(S, "x"), '
            ':getl(B, E), equal_string(E, "y"), \\+ :getl(B, _)'))

    def test_facts_are_stack_vectors(self):
        # the logic mu's rule exists2_intro^_^_^X^B <- [nonout,X,B] and
        # and_eliml^_^_^A <- app(proj(2),A) (EXT/mu.ext)
        self.assertTrue(self.goal(
            ':data(#system_ext##mu, ((and_eliml^p)^q)^z, O), stack_vector(O, 3), O == app(proj(2),z), '
            'O = app(I,_), stack_vector(I, 2)'))

    def test_installed_classes_are_saved(self):
        self.assertTrue(self.goal(
            ':create(#library_utility, U), :check(U, [cap_proof##primes, simpos##window], [I, J]), '
            'I = [_, _, {_, F}, _], F =\\= none, J = [_, _, {_, none}, _]'))

    def test_a_class_not_there_fails(self):
        self.assertTrue(self.goal('\\+ :get_class_object(#library, system_filter##nil, _), '
                                  ':get_class_object(#library, system_filter##mu, _)'))


if __name__ == '__main__':
    unittest.main()
