#!/usr/bin/env python3
"""The E5 ESP class census (psi/esp_census.py, docs/apps_plan.md §1 E5).

Fast checks on a few rows (about 10 s; the whole census is ~35 s and its
--check runs in run_tests.sh, not here):

- test_mendels_anchor: the MENDELS row is psi/mendels.py compile_package
  exactly (121 classes compiled, 17 parser items dropped, 0 failed, 75
  predicates refused; 371 before espc gained equal/2, not/1 and the rest in
  the MENDELS create merge, 2026-11-28; 209 -> 193 when espc read a slot
  inside a structure got against a bound variable, the marker stop step,
  2026-11-30; 193 -> 136 with MENDELS's next gaps, 2026-11-30:
  divide_with_remainder/4 193 -> 189, a float in a head 189 -> 141, `==`
  on a never-bound variable 141 -> 136; 136 -> 123 with minus/2 as blt
  47, MENDELS's recommended gaps, 2026-11-30; 123 -> 92 with the
  back-quote read as TM-388 p.71, MENDELS's expand_mdl step, 2026-11-30:
  `(Name/_) is a structure, ``(T) one ``); 92 -> 79 with `=\\=` as blt
  65, MENDELS's phase drives, 2026-12-01; 79 -> 75 with frozen/2 as blt
  04, MENDELS's census-30 gaps, 2026-12-01; 8 -> 2 with a slot read of a
  never-bound object, MENDELS's simulation step, 2026-12-03), so the
  census's compile is MENDELS's.
- test_standin_removed (the discriminating check): with the stand-in
  string.esp removed in-process (Provided(standins=...)), the class
  string moves from provided to missing in exactly the rows that name it
  (OBSERVED: aligndp, chal, mendels; logisim does not name it and is
  unchanged), and nothing else in those rows moves between provided and
  missing.
- test_link_and_kind: the FEP string I/O link is read from natures only
  (logisim's is commented out in simulation.esp: no link, kind '(b) no
  link'; aligndp links and is kind (a)).
- test_simpos_qualified: `simpos##C` and a bare `C` are one class.

Injections, OBSERVED 2026-11-28 (`python3 tools/inject_run.py
tools/injections/esp_census.json`: planted, tested, restored by the
reversed patch and compared):
1. Provided ignores its `standins` argument (`ts = espc.standins()`):
   test_standin_removed fails (string stays provided); the others
   pass.
2. (tried, not kept) the link read from every named class, not only
   natures: equivalent on all 41 rows (a full census run, no row's link
   set changes: no archive names the link class outside a nature), so no
   test can catch it.
3. the simpos## normalisation dropped (`if pkg else c`):
   test_simpos_qualified fails (aligndp names both simpos##standard_window
   and standard_window); the others pass.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import esp_census as E  # noqa: E402

ROWS = {r[0]: r for r in E.ROWS}
SOME = [ROWS[n] for n in ('mendels', 'aligndp', 'logisim', 'chal')]


class Census(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = E.census(rows=SOME)

    def test_mendels_anchor(self):
        import mendels
        ts, rep = mendels.compile_package()
        m = self.C['mendels']
        self.assertEqual((m['compiled'], m['dropped'], len(m['failed']), m['refused']),
                         (len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused'])))
        self.assertEqual((m['compiled'], m['dropped'], len(m['failed']), m['refused']), (121, 1, 0, 0))   # 16 dropped, 1 refused before DESQ (2026-12-27: quoted infix operators; never-bound variables); 2 before KNOV's vector_tail/3 (flat_mdl head_name_modify/3); 64 refused before the doit step, 8 before the simulation step (switch.esp chkLink/2's chain); 17 dropped before the execute step (esplex: `****` one atom)
        self.assertEqual(m['beyond'], [])          # MENDELS needs nothing beyond itself

    def test_standin_removed(self):
        names = sorted(f[:-4] for f in os.listdir(os.path.join(HERE, 'standin'))
                       if f.endswith('.esp') and f != 'string.esp')
        C2 = E.census(provided=E.Provided(standins=names), rows=SOME)
        changed = sorted(n for n in self.C if C2[n] != self.C[n])
        naming = sorted(n for n in self.C if 'string' in self.C[n]['resolved'])
        self.assertEqual(changed, naming)
        self.assertEqual(naming, ['aligndp', 'chal', 'mendels'])      # OBSERVED; logisim does not name it
        for n in naming:
            a, b = self.C[n], C2[n]
            self.assertIn('string', a['provided'])
            self.assertIn('string', b['missing'])
            self.assertEqual(sorted(set(b['missing']) - set(a['missing'])), ['string'])
            self.assertEqual(sorted(set(a['provided']) - set(b['provided'])), ['string'])

    def test_link_and_kind(self):
        self.assertEqual(self.C['logisim']['link'], [])
        self.assertEqual(self.C['logisim']['kind'], '(b) no link')
        self.assertEqual(self.C['aligndp']['link'], ['pimfep##as_pimos_string_io_device'])
        self.assertEqual(self.C['aligndp']['kind'], '(a)')
        self.assertEqual(self.C['chal']['kind'], 'SIMPOS')

    def test_simpos_qualified(self):
        r = self.C['aligndp']['resolved']
        self.assertFalse([q for q in r if q.startswith('simpos##')])
        # standard_window was the example until EUODHILOS (2026-12-10)
        # stood it in (psi/standin/standard_window.esp): now provided,
        # and font_13, its last missing class, stood in for cbcdss
        # (2026-12-27, psi/standin/font_13.esp)
        self.assertEqual(r.get('standard_window'), 'provided')
        self.assertEqual(r.get('font_13'), 'provided')


if __name__ == '__main__':
    unittest.main()
