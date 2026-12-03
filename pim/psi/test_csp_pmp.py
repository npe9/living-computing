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
import csp_machine as CM  # noqa: E402
import simpos_fs as F  # noqa: E402

_RUN = {}


def pmp_run():
    if 'r' not in _RUN:
        _RUN['r'] = P.run()
    return _RUN['r']


class TestPseudoMultiPSI(unittest.TestCase):

    def test_create8_completes(self):
        # since 2026-12-03 (physical word 5 an OURS base): create/8 runs to
        # its end, inside csp_impl.build()
        r = pmp_run()
        self.assertEqual(r['outcome'], P.STOP)
        self.assertEqual(r['outcome'], 'success')
        self.assertEqual(r['steps'], 5369)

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
        # the held table, written by generate_pe_processes/4 @2de (blt 28)
        # after activate/1: PE 0 -> context 1, nothing else
        self.assertEqual([K.resolve(a) for a in table.args], [1] + [0] * 0x40)
        self.assertEqual(I.pe_context(m, 0), 1)

    def test_processes(self):
        # instance_array (the printed class slot): the boot process, PE 0's
        # pseudo_pe_process (suspended for pmp_scheduler by activate/1),
        # the yield trap handler's trap process (ready)
        m = pmp_run()['m']
        arr = K.deref(m.get_slot(K.ClassRef('simpos##process'), 'instance_array'))
        got = [(i, K.deref(p).cid, K.resolve(m.get_slot(K.deref(p), 'status')))
               for i, p in enumerate(arr.args) if isinstance(K.deref(p), K.Instance)]
        self.assertEqual(got, [(0, 'simpos##boot_process', K.Atom('dormant')),
                               (1, 'pimmcsp##pseudo_pe_process', K.Atom('suspended')),
                               (2, 'simpos##trap_process', K.Atom('ready'))])
        pe = K.deref(arr.args[1])
        self.assertEqual(K.resolve(m.get_slot(pe, 'suspend_reasons')) is not None, True)
        tp = K.deref(arr.args[2])
        self.assertEqual((K.resolve(m.get_slot(tp, 'trap_code')), K.resolve(m.get_slot(tp, 'trap_level'))),
                         (7, 5))

    def test_physical_memory(self):
        # word 5 (OURS base) and the one word create/8 writes: PE 0's start
        # code 0x200 at word 5 + 0x100 * 1 + 0x70 (set_start_code/2 @2ae-2b6)
        psi = pmp_run()['psi']
        self.assertEqual(psi.physical, {5: (0, CM.CONTEXT_BLOCKS), CM.CONTEXT_BLOCKS + 0x170: (0, 0x200)})
        self.assertEqual(CM.CONTEXT_BLOCKS, 0x8000)


class TestWord5(unittest.TestCase):
    """Physical word 5: the role HELD-SOURCE, the value OURS (owner
    decision 2026-12-03: the held firmware searched first)."""

    def test_firmware_reads_word_5(self):
        w = P.word5_search()
        self.assertEqual(len(w['reads']), 40)
        # the PCB (blt 90) and EPCB (blt 93) entries read it
        self.assertEqual(w['reads'][0x4417], ['PCB'])
        self.assertEqual(w['reads'][0x4462], ['EPCB'])
        self.assertIn('chgPROC', w['reads'][0x4597])

    def test_no_held_writer(self):
        w = P.word5_search()
        # the one word that writes through a MAR it loads with 5 in the
        # same word: by pu.py's CCF rule (old[MAR]) the write is to the MAR
        # of the word before, so not to word 5
        self.assertEqual(w['writes'], [0x48ff])
        self.assertEqual(w['init_ops'], 78)
        self.assertEqual(w['init_imm'], {0x2b: [0x503e], 0x8: [0x515d]})

    def test_pcb_alias(self):
        # blt 90/94's PCB is the block's first 32 words: one store
        m, psi = I.machine()
        m.pcb[(1, 3)] = 77
        self.assertEqual(psi.read_physical(CM.CONTEXT_BLOCKS + 0x103), (0, 77))
        psi.write_physical(CM.CONTEXT_BLOCKS + 0x204, 0, 9)
        self.assertEqual(m.pcb[(2, 4)], 9)
        with self.assertRaises(K.Refusal):
            psi.read_physical(CM.CONTEXT_BLOCKS + 0x105)        # never written, as blt 90
        # the block's other words read {INT, 0} until written (OURS)
        self.assertEqual(psi.read_physical(CM.CONTEXT_BLOCKS + 0x1d8), (0, 0))
        # outside the blocks a word never written still refuses
        with self.assertRaises(K.Refusal):
            psi.read_physical(0x100)


def pe_state_create(substitute=True):
    """csp_pe_state create/3 on a built main program's pes, as the held
    initiator sends it ($or$2/3 @2c4-2c9).  SUBSTITUTE: csp_impl.machine()
    enters kanji_16.font for test_11.font (mendels.SUBSTITUTE_FONTS,
    imported; owner decision 2026-12-03); False runs without it."""
    saved = I.substitute_fonts
    if not substitute:
        I.substitute_fonts = lambda m: None
    try:
        m, psi = I.machine()
        main = I.build(m)
    finally:
        I.substitute_fonts = saved
    pes = K.deref(m.get_slot(main, 'pes'))
    try:
        I.send(m, I.C('csp_pe_state'), 'create', [pes, K.Var()])
        return 'success'
    except I.Stopped as e:
        return e.outcome


class TestPEState(unittest.TestCase):

    def test_kanji_16_not_held(self):
        F.population()
        self.assertIn(F.FONT + '>csppestate.font', F._RAW)
        self.assertIn(F.FONT + '>tiny_7.font', F._RAW)
        self.assertNotIn(F.FONT + '>kanji_16.font', F._RAW)

    def test_create_fails_without_the_substitute(self):
        self.assertEqual(pe_state_create(substitute=False), 'failure')

    def test_create_goes_on_with_the_substitute(self):
        import mendels
        self.assertIn(('kanji_16.font', 'test_11.font'), mendels.SUBSTITUTE_FONTS)
        self.assertEqual(pe_state_create(),
                         'refused simpos: send simpos##library:get_predicates/4 (class class not loaded)')


if __name__ == '__main__':
    unittest.main()
