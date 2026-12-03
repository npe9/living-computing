#!/usr/bin/env python3
"""P5b step 5 (2026-12-02): the held console processor makes its pseudo PE
processes (main init/1's initiate_pseudo_multi_psi/1 -> pseudo_multi_psi
create/8) up to the physical word it cannot read; and why the held
csp_pe_state create/3 fails.

    python3 -I psi/test_csp_pmp.py -v

psi/csp_pmp.py runs it (its docstring lists what is HELD and what is OURS);
docs/simpos/csp_boundary.md §10 is the write-up.

Pinned (OBSERVED 2026-12-02):
  - initiate_pseudo_multi_psi/1 stops at pseudo_pe_process set_start_code/2
    @2af, blt 72 of physical word 5, from activate/1 @199 for PE 0, in
    4,687 kl0 steps;
  - before it: the memory manager got allocate_kl1_network_area for area 3
    of context 0 (13 pages, the size pes:size_of_area2_5/4 gave create/8)
    and set_pe_system_area_top for context 1 (87 pages, area 5's size);
    the area instance is in use, its process_no 0;
  - total_pe_count is 1 (PIMM.CONFIG's map names PE 0 only) in the
    pseudo_multi_psi instance and in pseudo_pe_process's class slot;
  - pe_number_table is the held vector, 0x41 elements (initiate/4
    @4d-50), not csp_impl's OURS one, and still all 0: its entry is
    written after activate/1 (blt 28 @2de), past the stop;
  - csp_pe_state create/3 FAILS as the fonts are held: its create_window/1
    @158-16b opens font:tiny_7.font, font:csppestate.font (both held,
    psdpim FONT.DIR) and font:kanji_16.font, which no held archive has; the
    font stand-in fails create/3 for a missing file (INFERENCE, font.esp),
    and the failure backtracks through state_pes create_pes_y/6 to its
    `[]` case @171.  With a throwaway kanji_16.font (a copy of test_11's
    bytes, this test only, never a model) it goes on and stops at
    csp_pe_state half_size/1 @325-32f, simpos##library get_predicates/4.

Injections, OBSERVED 2026-12-02 (`python3 tools/inject_run.py
tools/injections/csp_pmp.json`, each caught, its listed set):
  network_area_in_use_left_off  the model leaves Area!in_use off ->
                         test_memory_manager, test_pe_processes, test_stop
  system_area_size_not_stored   set_pe_system_area_top stores no size ->
                         test_memory_manager, test_stop
  c3_reads_the_next_area        blt c3 reads area + 1 -> test_memory_manager,
                         test_pe_processes, test_stop
  is_terminal_process_succeeds  -> test_memory_manager, test_stop (create/3
                         fails before any context)
  no_boot_context        csp_pmp.run() skips the boot process's context ->
                         test_memory_manager, test_stop
  font_missing_succeeds  font.esp create/3 succeeds without a file ->
                         test_create_fails_on_the_font
  pseudo_pe_context_args_swapped  context.esp create_for_pseudo_pe_process/7
                         takes A0 and A1 the other way -> test_memory_manager,
                         test_stop
  create_core4_not_delegating  process.esp create_core/4 only makes the
                         instance -> test_stop
(8 of 8, the last two added after the suite run on e5071c19.)
(test_pe_processes holds where the stop is earlier but after initiate/4's
table: it sees the vector, not the stop.)
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402
import csp_impl as I  # noqa: E402
import csp_pmp as P  # noqa: E402
import simpos_fs as F  # noqa: E402

_RUN = {}


def pmp_run():
    if 'r' not in _RUN:
        _RUN['r'] = P.run()
    return _RUN['r']


class TestPseudoMultiPSI(unittest.TestCase):

    def test_stop(self):
        r = pmp_run()
        self.assertEqual(r['outcome'], P.STOP)
        self.assertEqual(r['steps'], 4687)
        # the cell that refused: set_start_code/2's first blt 72 (seven held
        # predicates read word 5; this one, from activate/1)
        code, off = r['m'].pc
        self.assertEqual((code.id, off), ('pimmcsp##pseudo_pe_process', 0x2af))

    def test_memory_manager(self):
        r = pmp_run()
        psi, m = r['psi'], r['m']
        self.assertEqual(psi.requests, [('allocate_kl1_network_area', 0, 3, 13), ('set_pe_system_area_top', 1, 87)])
        self.assertEqual((psi.area_register(0, 3, 'size'), psi.area_register(1, 10, 'size')), (13, 87))
        a = psi.heap_areas[3]
        self.assertEqual((K.resolve(m.get_slot(a, 'in_use')), K.resolve(m.get_slot(a, 'process_no'))),
                         (K.Atom('on'), 0))

    def test_pe_processes(self):
        r = pmp_run()
        m = r['m']
        pmp = K.deref(m.get_slot(I.C('pseudo_multi_psi'), 'self_instance'))
        self.assertEqual(K.resolve(m.get_slot(pmp, 'total_pe_count')), 1)
        self.assertEqual(K.resolve(m.get_slot(I.C('pseudo_pe_process'), 'total_pe_count')), 1)
        table = K.deref(m.get_slot(I.C('pseudo_pe_process'), 'pe_number_table'))
        self.assertEqual(len(table.args), 0x41)
        self.assertEqual([K.resolve(a) for a in table.args], [0] * 0x41)


def pe_state_create(alias=False):
    """csp_pe_state create/3 on a built main program's pes, as the held
    initiator sends it ($or$2/3 @2c4-2c9).  ALIAS: font:kanji_16.font is
    given test_11.font's bytes for this call only (the cache restored)."""
    F.population()
    key, src = F.FONT + '>kanji_16.font', F.FONT + '>test_11.font'
    pop = list(F._POP)
    if alias:
        F._POP.append((key, len(F._RAW[src]), None))
        F._RAW[key] = F._RAW[src]
    try:
        m, psi = I.machine()
        main = I.build(m)
        pes = K.deref(m.get_slot(main, 'pes'))
        try:
            I.send(m, I.C('csp_pe_state'), 'create', [pes, K.Var()])
            return 'success'
        except I.Stopped as e:
            return e.outcome
    finally:
        F._POP[:] = pop
        F._RAW.pop(key, None)


class TestPEState(unittest.TestCase):

    def test_kanji_16_not_held(self):
        F.population()
        self.assertIn(F.FONT + '>csppestate.font', F._RAW)
        self.assertIn(F.FONT + '>tiny_7.font', F._RAW)
        self.assertNotIn(F.FONT + '>kanji_16.font', F._RAW)

    def test_create_fails_on_the_font(self):
        self.assertEqual(pe_state_create(), 'failure')

    def test_create_goes_on_with_a_font(self):
        self.assertEqual(pe_state_create(alias=True),
                         'refused simpos: send simpos##library:get_predicates/4 (class class not loaded)')
        F.population()
        self.assertNotIn(F.FONT + '>kanji_16.font', F._RAW)


if __name__ == '__main__':
    unittest.main()
