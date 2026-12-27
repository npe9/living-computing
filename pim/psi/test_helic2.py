#!/usr/bin/env python3
"""HELIC-II (IFS No.54; psi/helic2.py): the packets of the live run
(psi/app_tapes/helic2.json, PIMOS on ref/native) replayed, its screens, the
engines' models, and the two kl0 rules it needed.  About 20 s; no checkpoint
needed.

    python3 psi/test_helic2.py

Injections: tools/injections/helic2.json (9, all caught, OBSERVED 2026-12-27),
run by tools/inject_run.py."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')]
import espc  # noqa: E402
import fep_bridge as FB  # noqa: E402
import helic2  # noqa: E402
import kl0 as K  # noqa: E402

TAPES = os.path.join(HERE, 'app_tapes')
MARY = ('mary', 'desert1', 'aggravatedAbandonmentResultingInDeath')
METHODS = """
class upper has
instance
:which(O, upper);
:pick(O, upper) :- ! ;
end.

class lower has
nature upper;
instance
:which(O, lower);
:pick(O, lower) :- ! ;
:named(O, X) :- :upper:which(O, X);
end.
"""


class Session(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = helic2.APP.replay(os.path.join(TAPES, 'helic2.json'))
        with open(os.path.join(TAPES, 'helic2_models.txt')) as f:
            cls.models = helic2.models(f.read())

    def test_compiled_whole(self):
        ts, rep = helic2.APP.compile_esp()
        # 58: with_mouse_scroll is the shared stand-in since KWIC's results
        # window (2026-12-27); 59 with its own before
        self.assertEqual((len(ts), rep), (58, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """every packet as recorded and every click taken; the Listener's prompt"""
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        window = self.psi.pimos_window()
        self.assertTrue(window.endswith('Continue?[do] >\n[13] '), window[-80:])
        self.assertNotIn('!ERROR!', window)

    def test_screens(self):
        """the models by their crimes, a model's conclusions, the tree of
        Mary's crime, a statute's and a case's explanation"""
        self.assertEqual(helic2.APP.screens_differ(self.psi), [])

    def test_models(self):
        """8 models, the three causations that can be denied both ways; 13
        crimes, each with one tree.  DIFFERS: the archive's paper
        (LEGAL>DOC>paper) counts 12 trees for its version of the case"""
        self.assertEqual(len(self.models), 8)
        denied = {tuple(sorted(re.findall(r'-\s*causation\(\[cause\((\w+)\)', m[3]))) for m in self.models}
        self.assertEqual(denied, {tuple(c for k, c in enumerate(('desert1', 'desert2', 'protect1')) if n >> k & 1)
                                  for n in range(8)})
        crimes = helic2.crimes(self.models)
        self.assertEqual((len(crimes), len(helic2.crime_trees(self.models))), (13, 13))
        # dead by the abandonment only where that causation is held
        self.assertEqual({k: n for k, n in crimes.items() if n == 4}, {
            MARY: 4, ('mary', 'desert1', 'abandonmentResultingInDeath'): 4,
            ('bill', 'desert2', 'aggravatedAbandonmentResultingInDeath'): 4,
            ('bill', 'desert2', 'abandonmentResultingInDeath'): 4, ('bill', 'desert2', 'deathByNegligence'): 4})

    def test_tree_shown(self):
        """the tree the PSI was sent (io 51) is one of the engines' trees"""
        for e in self.tape['exchanges']:
            for raw in e['to_psi']:
                p = FB.show(bytes.fromhex(raw))
                if list(p[2:4]) == [620, 51]:
                    text = helic2.A.PsiSide.text(None, K.Str(jis(p[4])))
        top, why = helic2.split(text)
        why = {a: helic2.split(b) for a, b in map(helic2.split, helic2.split(why))}

        def shape(n):
            return (re.sub(r'\(\d+,r\(\d+\)\)$|,c\(\d+\)\)$|,i\(\d+\)\)$', '', n),
                    tuple(sorted(map(shape, why.get(n, ())))))

        def bare(t):
            return (re.sub(r',c\(\d+\)\)$|,i\(\d+\)\)$', '', t[0]), tuple(sorted(map(bare, t[2] if len(t) > 2 else ()))))
        # a case's conclusion is a leaf of the statutes' tree
        for n in [n for n in why if ',c(' in n]:
            del why[n]
        self.assertIn(shape(top), {bare(t) for t in helic2.crime_trees(self.models)})

    def test_built(self):
        """every file load_all_eng.com loads is one the archive has or
        SESSIONS makes, and every command file SESSIONS takes is the archive's"""
        names = {n.split('/', 1)[1] for n in helic2.APP.members()}
        com = helic2.APP.members()['helic2/LEGAL/COM/load_all_eng.com'].decode('latin-1')
        loads = [x.replace('>sys>user>demo>LEGAL>', '') for x in re.findall(r'^load "([^"]+)"', com, re.M)]
        self.assertEqual(len(loads), 8)
        self.assertEqual(sorted(loads), sorted(set(helic2.BUILT.values()) - {helic2.BUILT['plib.sav']}))
        takes = re.findall(r'take\(">sys>user>demo>([^"]+)"\)', ' '.join(sum(helic2.SESSIONS, [])))
        self.assertEqual(len(takes), 4)
        self.assertEqual([t for t in takes if t.replace('>', '/') not in names], [])


def jis(data):
    """the 16-bit characters of a packet's string"""
    return ''.join('<%02x%02x>' % (data[k], data[k + 1]) for k in range(0, len(data), 2))


class Methods(unittest.TestCase):
    """kl0: a method of a named class, and a cut in a method"""
    def answers(self, name, method_cut=False):
        ts, failed = espc.compile_text(METHODS, 'legal')
        self.assertEqual(failed, {})
        lib = K.load_six()
        for t in espc.standins() + ts:
            lib.add(t)
        m = K.Machine(lib)
        m.method_cut = method_cut
        o = K.new_instance(lib, 'legal##lower', m)
        m.reset()
        v = K.Var()                                 # the receiver last
        return [str(K.deref(v)) for _ in m.solve_send(o, name, [v, o])]

    def test_named(self):
        self.assertEqual(self.answers('which'), ['lower', 'upper'])
        self.assertEqual(self.answers('named'), ['upper'])

    def test_method_cut(self):
        """ESP.md "Cut" (TH p.244); a switch, off elsewhere"""
        self.assertEqual(self.answers('pick', True), ['lower'])
        self.assertEqual(self.answers('pick'), ['lower', 'upper'])
        self.assertEqual(self.answers('which', True), ['lower', 'upper'])


if __name__ == '__main__':
    unittest.main()
