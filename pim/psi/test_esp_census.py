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
- Builtins (2026-12-31, no census run): test_goal_rules_compile, the
  built-ins counted as compiled beyond espc.BUILTINS (compiled_builtins:
  espc's goal rules and LOWERED loops), each compiled in a probe class;
  test_not_builtins, length/3 counted as an application local
  (NOT_BUILTINS); test_builtin_rows_mnemonics, docs/census_builtin_rows.tsv
  (76 lines) against the held mnemonic table (tools/gaps.py).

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

Injections, OBSERVED 2026-12-31 (`python3 tools/inject_run.py
tools/injections/census_builtins.json`, with test_espc.py CensusAliases):
4. ARITH3_BUILTINS left out of compiled_builtins: test_goal_rules_compile
   fails (add/3, subtract/3, multiply/3 missing from the list).
5. NOT_BUILTINS not applied: test_not_builtins fails.
6. census_builtin_rows.tsv get_byte/2 at blt a0 (putBYTE) instead of a8:
   test_builtin_rows_mnemonics fails.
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



class Builtins(unittest.TestCase):
    """What the census counts as a built-in espc compiles, and the names
    it does not count as built-ins (2026-12-31; no census run, ~1 s)."""

    def test_goal_rules_compile(self):
        import espc
        extra = E.compiled_builtins() - set(espc.BUILTINS)
        # the 13 the census counted as lacking before (docs/gaps.md BLT-*),
        # and absolute_cut_and_fail/1 (KNOV's, a level cut); since the
        # census built-ins' kl0 rows (2026-12-31, later): succeed/1 (a
        # level cut, pmi f4), the calls by a pmi instruction (espc.PMI_CALLS)
        # and predicate_call/1..31
        self.assertEqual(sorted('%s/%d' % k for k in extra if k[0] != 'predicate_call'), [
            '$$call_method/3', '$$call_overridden_method/4',
            'absolute_cut/1', 'absolute_cut_and_fail/1', 'add/3', 'apply/2', 'cut_and_fail/0', 'decrement/2',
            'equal/2', 'increment/2', 'less_than/2', 'multiply/3', 'or_string_elements/5',
            'raise/6',
            'relative_cut/1', 'subtract/3', 'succeed/1', 'unify/2', 'xor_string_elements/5'])
        self.assertEqual(sorted(a for n, a in extra if n == 'predicate_call'), list(range(1, 32)))
        # each one compiles in a class with no local of its name
        for n, a in sorted(extra):
            if n == 'predicate_call' and a not in (1, 4, 31):
                continue
            q = "'%s'" % n if n.startswith('$') else n
            goal = q if a == 0 else '%s(%s)' % (q, ', '.join('V%d' % i for i in range(a)))
            ts, failed = espc.compile_text('class probe has\n:p(C, V0, V1, V2, V3, V4) :- %s;\nend.\n'
                                           % goal, 'probe')
            self.assertEqual((failed, ts[0].refusals), ({}, []), goal)

    def test_not_builtins(self):
        k = E.builtin_kinds()
        self.assertEqual(k[('length', 3)], 'app-local')
        self.assertNotIn(k[('length', 3)], E.KNOWN_KINDS)

    def test_builtin_rows_mnemonics(self):
        # docs/census_builtin_rows.tsv against the held mnemonic table
        sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
        import gaps
        rows = gaps.census_builtin_rows()
        # 76 -> 1 with the kl0 rows (2026-12-31, later): only bus_reset/0,
        # which no mnemonic of the table names, is left; and since the owner
        # fixed pmi 76 to cil's order (2027-01-01) overridden_method_call/4,
        # the debugger's goal form, not an instruction
        self.assertEqual(sorted(rows), ['bus_reset/0', 'overridden_method_call/4'])
        self.assertEqual({r['mnemonic'] for r in rows.values()}, {'-'})


if __name__ == '__main__':
    unittest.main()
