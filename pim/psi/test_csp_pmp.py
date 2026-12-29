#!/usr/bin/env python3
"""P5b step 5 (2026-12-02, continued 2026-12-03): the held console
processor makes its pseudo PE processes (main init/1's
initiate_pseudo_multi_psi/1 -> pseudo_multi_psi create/8), whole, with
physical word 5 an OURS base; the firmware search for word 5; and
csp_pe_state create/3 with MENDELS's substitute kanji_16 font.

    python3 -I psi/test_csp_pmp.py -v

psi/csp_pmp.py runs it (its docstring lists what is HELD and what is OURS);
docs/simpos/csp_boundary.md §10-§11 is the write-up.

Pinned (OBSERVED 2026-12-03):
  - create/8 succeeds in 5,369 kl0 steps (test_create8_completes);
  - the memory manager got allocate_kl1_network_area for area 3 of
    context 0 (13 pages) and set_pe_system_area_top for context 1 (87
    pages); total_pe_count 1 (test_memory_manager);
  - the held pe_number_table, 0x41 elements, maps PE 0 to context 1 (blt
    28 @2de), and csp_impl.pe_context reads it (test_pe_processes);
  - contexts 0 boot (dormant), 1 PE 0 (suspended), 2 the trap process
    (ready, trap_code 7, trap_level 5), in process's instance_array
    (test_processes);
  - physical memory: word 5 = 0x8000 (OURS), 0x8170 = PE 0's start code
    0x200 (test_physical_memory);
  - the word-5 search: 40 syspsi words load MAR := 5 and read it, among
    them the PCB entry 4417 and EPCB 4462, chgPROC in 4597
    (test_firmware_reads_word_5); no held word writes it, by pu.py's
    old[MAR] rule, and sysinit's immediate addresses are 2b and 8 only
    (test_no_held_writer); the block's PCB words are kl0's Machine.pcb
    (test_pcb_alias);
  - kanji_16.font is in no held archive (test_kanji_16_not_held); without
    the substitute csp_pe_state create/3 fails
    (test_create_fails_without_the_substitute); with mendels's OURS
    substitute, imported, it stops at csp_pe_state half_size/1 @325-32f,
    simpos##library get_predicates/4
    (test_create_goes_on_with_the_substitute).

Injections, OBSERVED 2026-12-03 (`python3 tools/inject_run.py
tools/injections/csp_pmp.json`, 16 of 16 caught, each its listed set;
"create8" = test_create8_completes, test_create_fails_without_the_substitute,
test_create_goes_on_with_the_substitute, test_pe_processes,
test_physical_memory, test_processes):
  network_area_in_use_left_off    create8 + test_memory_manager
  system_area_size_not_stored     create8 + test_memory_manager
  c3_reads_the_next_area          create8 + test_memory_manager
  is_terminal_process_succeeds    create8 + test_memory_manager
  no_boot_context (csp_impl.build skips the boot context)
                                  create8 + test_memory_manager
  font_missing_succeeds           test_create_fails_without_the_substitute
  pseudo_pe_context_args_swapped  create8 + test_memory_manager
  create_core4_not_delegating     create8
  pcb_alias_off                   test_pcb_alias
  word5_base_moved (0x8100)       test_physical_memory
  block_words_refuse              create8 + test_pcb_alias
  set_status_not_queued           test_create8_completes,
      test_create_fails_without_the_substitute,
      test_create_goes_on_with_the_substitute, test_pe_processes,
      test_processes
  get_process_order_swapped       test_create8_completes,
      test_create_fails_without_the_substitute,
      test_create_goes_on_with_the_substitute, test_processes
  trap_activate_dormant           test_create8_completes, test_processes
  font_not_substituted            test_create_goes_on_with_the_substitute
  word5_same_word_mar             test_no_held_writer
(Since create/8 runs whole inside csp_impl.build(), every test that builds
the machine sees an early break; the 2026-12-02 test_stop is gone.)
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
        # 5369 -> 5375 (2026-12-09): basic_window's inside_in test (DISC)
        # 5375 -> 5380 (2026-12-10): as_program entry_of_invoke/2 builds
        # the entry with new_heap_vector/set_vector_element (GRAPE);
        # OBSERVED: the old {Program, invoke} body gives 5375 again
        # 5380 -> 5386 (2026-12-19): espc.py's class constants are followed by
        # LOCelm, as held (5380 with espc.CLASS_LOC off)
        # 5386 -> 5463, F6-22 (2026-12-20): lists frozen in slots, post_queue a chain
        # 5463 -> 5488, F6 sixteenth (2026-12-26, decision F6-28): suspend/2
        # is no longer a Python model; activate/1's suspend(pmp_scheduler)
        # runs the printed body as a combined method with the stand-in's
        # after demon (kernel_dispatch/1); re-pinned by tools/repin.py
        # 5488 -> 5484 (2026-12-27, the parallel GOG): string.esp's append
        # cuts in its empty-list clauses (MEASURED: that file put back, 5488)
        # and 5484 -> 5486, cbcdss (2026-12-27): boot_process sizes its table by
        # `#context!limit`, a slot read, where it had the number 63
        # 5488 -> 6907 (+1,419), F6 seventeenth (2026-12-26): the kernel's new
        # is kl0.py's default; the run's 236 new/2 (700 slots, MEASURED) each
        # run make/4, blt 1e and set_slot/3 per slot; re-pinned by tools/repin.py
        # F6 eighteenth (2026-12-27): 6,907 -> 7,896 (+989), the directory's
        # retrieve/3 and /4 run as ESP (kl0.ESP_ROUTE)
        # 6,905 + 989 beside the above (integrate-2); + 2, F6-47: pmacs_request
        # freezes its arguments
        # 7896 -> 7905 (2026-12-28, APRICOT/0): standard_input_file's slot
        # parsing_op_pool, an operator_pool made with each file (MEASURED:
        # that file put back, 7896)
        self.assertEqual(r['steps'], 7905)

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
    places kanji_16.font (mendels.install_fonts, imported; owner decision
    2026-12-03; since 2026-12-09 the 16-dot JIS font of psi/kanji_font.py);
    False runs without it."""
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
        self.assertEqual(mendels.SUBSTITUTE_FONTS, [])   # a real file since 2026-12-09
        self.assertEqual(pe_state_create(),
                         'refused simpos: send simpos##library:get_predicates/4 (class class not loaded)')


if __name__ == '__main__':
    unittest.main()
