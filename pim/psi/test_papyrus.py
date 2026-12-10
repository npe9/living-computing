"""PAPYRUS, the program generation system (IFS No.23, solver-prover/simpos/
papyrus.tar.Z, ICOT 1992) on kl0 with the SIMPOS stand-ins: psi/papyrus.py,
docs/apps_plan.md §4, psi/readme/papyrus.md.

The route (manual 3.1 and 3.9 2(a), HELD): the system menu, PAPYRUS (the
PROOF EDITOR, manual Fig. 4), Load, the theorem name `implication`, the
theorem `a=>(a=>b)=>b` (drawn as goal 1, `a=>(a=>b)=>b.`, as the manual
prints it), "filter class(system(nj)) does not exist" (HELD: system_filter
holds mu only), "Create type definition.Nature >>", RETURN (manual 3.9
2(a)iv).  The stop: the held papyrus##papyrus_library makes the type
definition class at run time from a class TERM (`:catalogue(UT,
[use_package(P), Term], _)`, demo/DATA_BASE/library.esp.1:135-139), which
the held Librarian copy hands to make_class_template_from_internal_format/4,
whose model takes source text only (psi/librarian_simpos.py).

Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).  The archive is read in memory; without it (a checkout
with no docs/nonlocal/ifs) the session tests are skipped.

Injections, OBSERVED 2026-12-10 (tools/injections/papyrus.json, all
13 caught as documented):
  records_not_entered: test_route
  superior_input_not_shared: test_route
  keys_not_to_clicked_window: test_route
  keys_without_a_reader (with psi/test_knov.py): test_ends,
    test_fig_4_13_hypotheses, test_fig_4_15_atms, test_infer_contra_modify,
    test_verification (all KNOV's)
  library_utility_check_missing: test_library_utility_check, test_route
  make_package_missing: test_library_utility_make_package, test_route
  accessor_unparsing_missing: test_route
  buffer_ignores_unparsing_pool: test_buffer_unparsing_pool, test_route
  set_region_missing: test_region, test_route
  sash_flags_off: test_route
  cascade_remove_at_fails: test_cascade_index
  max_answers_integer: test_mathematical_functions_max, test_route
  esp_operator_pool_not_a_pool: test_buffer_unparsing_pool, test_esp_operator_pool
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


@unittest.skipUnless(have_archive(), 'the PAPYRUS archive is not on disk')
class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        self.assertTrue(stop.startswith('simpos: make_class_template_from_internal_format/4 on '
                                        '{class,{has,implication,{local,{;,{nature,{##,system_type,nj}}'),
                        stop)
        self.assertEqual(rep['stages'], ['menu', 'papyrus', 'load', 'name', 'theorem',
                                         'superclass_stop'])
        where = rep['where']
        self.assertIn('papyrus##papyrus_library @1d1', where)
        self.assertIn('papyrus##my_file_load @5c0', where)
        # OBSERVED 2026-12-10 (docs/simpos/screens/papyrus_1-6): the system
        # menu with PAPYRUS, the PROOF EDITOR, "- load - Theorem Name >>",
        # the name typed and <NEW-THEOREM>, goal 1 `a=>(a=>b)=>b.` and
        # "filter class(system(nj)) does not exist.Create type
        # definition.Nature >>", RETURN
        self.assertEqual(rep['dots'], {'menu': 107722, 'papyrus': 154665, 'load': 155316,
                                       'name': 156678, 'theorem': 161195,
                                       'superclass_stop': 161023})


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


if __name__ == '__main__':
    unittest.main()
