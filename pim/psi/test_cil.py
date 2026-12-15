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
           compiles the SPEC capsules (spc_*.spec) and the CIL capsule
           with the held SPEC compiler, to "!!install end !!";
  session  install, then the coordinator again (SESSION_NOTE).

Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).  The archive is read in memory; without it the tests are
skipped.

Injections: see INJECTIONS below (tools/injections/cil.json).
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
