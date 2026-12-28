#!/usr/bin/env python3
"""P5b step 4 (2026-12-02): the held console processor's boot command
`ipl` loads pimm_ipl.kbn into a pseudo PE's memory and puts ihp, stadr
and bmadr; compared with ref/pu/u3e_ipl.py's loader word for word.

    python3 -I psi/test_csp_ipl.py -v

psi/csp_ipl.py runs csp_boot_command ipl/1 as held code on psi/kl0.py
against psi/csp_machine.py (OURS) and compares the blt 83 writes with
pimm.py's machine as u3e_ipl.py makes it (the image's cells) and with
asm/kbn.py's reading of the file header (the three parameter cells).
What is held and what is OURS: csp_ipl.py's docstring and
docs/simpos/csp_boundary.md §9.

Pinned (OBSERVED 2026-12-02):
  - ipl/1 succeeds, from the boot command, in 1,843,397 kl0 steps (on a
    fresh build) and the same writes after impl/1 on one machine;
  - 18,303 blt 83 writes, all to context 1, no address twice: the image,
    18,300 cells at e0000000.., EQUAL to u3e's, and three parameter cells:
    bmadr a0000049 {27, e0001e25}, ihp a000004a {06, e000477c}, stadr
    a000004b {26, e0001e81}, the file header's module address, load +
    size and start (the tags are the loader's held constants, @607,
    @20e, @220);
  - (step 4) the first differing word was ihp: u3e's harness put {00,
    e000c7cc} (pimm.py's heap pointer after its run), placed neither stadr
    nor bmadr, and 903 cells of its own (pimm.py's stubs and goal heap)
    from e000477c, where the CSP's ihp starts the heap;
  - (the correction, ref/pu/readme/u3e.md "The CSP-built start") u3e
    takes the CSP's three cells, tags included: no differing word; the
    only u3e-only cells are the bench goal's 506 (OURS), from e0100000
    (pimm.py's heap at load + u3e_ipl.PIMM_HEAP), none of pimm.py's stubs;
  - one memory_manager request, set_pe_code_area_top {1, 477c}; the file
    opened is >sys>csp>PIMOS.DIR>pimm_ipl.kbn only: the .sym's name is
    kept in csp_parameters' slot symbol, not read;
  - completed(on, ipl); the console shows `Loading File :
    pimos:pimm_ipl.kbn from  E0000000 (477C words)`.

Injections, OBSERVED 2026-12-02 (`python3 tools/inject_run.py
tools/injections/csp_ipl.json`, 10 of 10 caught, each its listed set;
the last three and get_data_byte_flipped's second test added with the
u3e correction):
  submit_area12_only       submit/3 sets area 12's top only -> ipl stops
                           at set_code_area_top's check: test_impl_then_ipl,
                           test_ipl_image_equal, test_ipl_params,
                           test_ipl_pins
  area_limit_small         AREA_LIMIT 0x12 pages (the loader asks 0x12) ->
                           the same four
  get_data_byte_flipped    get_data/2 flips byte 300 (a tag) ->
                           test_ipl_image_equal, test_ipl_params (the
                           first differing word is that cell)
  oracle_header_start_off  the oracle's stadr from header start + 1 ->
                           test_ipl_params
  ipl_placed_elsewhere     SIMPOS_FILES puts the .kbn in MPSI.DIR -> the
                           four, test_unknown_simpos_file_refuses
  radix_as_decimal         esp_reader reads R'Digits in base 10 ->
                           test_reader_param_terms, test_csp_impl's
                           test_clear_and_init, test_boot_stops_at_version
                           (renamed 2026-12-03; re-run, the same set)
  colon_infix_off          esp_reader without the infix `:` -> the same
  u3e_ihp_pimm_hp          u3e_ipl's old OURS ihp ({INT, pimm.py's hp}, no
                           stadr / bmadr) -> test_ipl_params
  u3e_stubs_copied         pimm.py's stubs copied into ref/pu's memory ->
                           test_ipl_params (397 more u3e-only cells)
  u3e_bmadr_tag            u3e's bmadr tagged COD, not MOD -> test_ipl_params
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402
import csp_machine as CM  # noqa: E402
import csp_ipl as P  # noqa: E402

_RUN = {}


def ipl_run():
    if 'r' not in _RUN:
        _RUN['r'] = P.run()
    return _RUN['r']


def u3e():
    if 'u' not in _RUN:
        _RUN['u'] = P.u3e_placement()
    return _RUN['u']


class TestIpl(unittest.TestCase):

    def test_ipl_image_equal(self):
        r = ipl_run()
        self.assertEqual(r['outcome'], 'success')
        o = P.oracle(r['psi'], u3e())
        self.assertEqual((o['missing'][:3], o['differ'][:3], o['outside'][:3]), ([], [], []))
        self.assertTrue(o['image_equal'])
        self.assertEqual((o['writes'], o['addresses'], o['image'], o['contexts']), (18303, 18303, 18300, [1]))

    def test_ipl_params(self):
        o = P.oracle(ipl_run()['psi'], u3e())
        self.assertEqual(o['params'], {P.BMADR: (0x27, 0xe0001e25), P.IHP: (0x06, 0xe000477c),
                                       P.STADR: (0x26, 0xe0001e81)})
        self.assertTrue(o['params_as_header'])
        # u3e's harness takes the CSP's cells (the correction): no difference
        self.assertTrue(o['params_equal_u3e'])
        self.assertEqual(o['first_difference'], None)
        self.assertEqual(o['outside'], [])
        # what only u3e places: the bench goal (OURS), at pimm.py's heap
        self.assertEqual((o['u3e_only'], o['u3e_only_min']), (506, 0xe0100000))

    def test_ipl_pins(self):
        r = ipl_run()
        psi, m = r['psi'], r['m']
        # P1 (2026-12-03): 1,843,397 -> 1,843,457, the two-list
        # post_queue (standin/post_queue.esp, its add an O(1) push;
        # MEASURED by putting only that file and fep_bridge.py into a
        # bd2704f8 tree)
        # 1,843,459 -> 1,843,419, F6-22 (2026-12-20): lists frozen in slots, post_queue a chain
        # 1,843,419 -> 1,843,488, examds (2026-12-27): the window stand-ins' new OURS switch and option
        # tests (coordinator lift_once, standard_choice_window title), steps only
        # 1,843,419 -> 1,843,795 (+376), F6 seventeenth (2026-12-26): the kernel's new (blt 1e, set_slot/3) is kl0.py's default
        # 1 more before 2026-12-27: the bang/1 at the end plays by a model
        # (sound_generator play/2, psi/sound.py), a step less
        # 1,843,863 -> 1,843,875 (+12), F6-47: pmacs_request freezes its arguments
        self.assertEqual(r['ipl_steps'], 1843875)
        self.assertEqual(psi.opened, ['>sys>csp>PIMOS.DIR>pimm_ipl.kbn'])
        # the first two are build()'s create/8 (P5b step 5, 2026-12-03)
        self.assertEqual(psi.requests, [('allocate_kl1_network_area', 0, 3, 13),
                                        ('set_pe_system_area_top', 1, 87),
                                        ('set_pe_code_area_top', 1, 0x477c)])
        self.assertEqual(K.resolve(psi.completed), [(K.Atom('on'), K.Atom('ipl'))])
        text = ''.join(psi.console)
        self.assertIn('Loading File : pimos:pimm_ipl.kbn from  E0000000 (477C words)', text)
        self.assertIn('KL1 Program was loaded', text)
        # the .sym is named, not read: pes:parameter(symbol, _, File) keeps it
        pes = K.deref(m.get_slot(r['main'], 'pes'))
        param = K.deref(m.get_slot(pes, 'param'))
        self.assertEqual(K.deref(m.get_slot(param, 'symbol')), K.Str(P.SYM_FILE))

    def test_impl_then_ipl(self):
        # one machine, boot.init's order: impl's writes, then ipl's, the
        # same as on a fresh machine
        r = P.run(impl_first=True)
        self.assertEqual(r['outcome'], 'success')
        self.assertEqual(r['impl_writes'], 100866)
        psi = r['psi']
        self.assertEqual(psi.writes[r['impl_writes']:], ipl_run()['psi'].writes)
        self.assertEqual(psi.opened, ['/usr/psi/pimos/kl1/pimm.MEkbn', '>sys>csp>PIMOS.DIR>pimm_ipl.kbn'])


class TestModel(unittest.TestCase):

    def test_reader_param_terms(self):
        # PIMM.PARAM's notation (ESP manual program-e.tex:250-251 radix
        # integers; :7848 the infix `:`, xfx 100)
        import esp_reader as R
        t = R.read_terms(K, "[(kl1_heap_limit , 16'800) , (mpqtb , (10 : 16'180)) , end_of_param_file ].")
        self.assertEqual(repr(K.resolve(t)),
                         '[[{,,kl1_heap_limit,2048},{,,mpqtb,{:,10,384}},end_of_param_file]]')
        self.assertEqual((R.number("2'1001"), R.number("-16'FF")), (9, -255))
        with self.assertRaises(ValueError):
            R.number("8'9")

    def test_area_registers(self):
        psi = CM.PseudoPSI()
        self.assertEqual(psi.area_register(1, 12, 'limit'), CM.AREA_LIMIT)
        with self.assertRaises(K.Refusal):
            psi.area_register(1, 14, 'top')
        psi.set_area_top(1, 14, 0x477c)
        self.assertEqual(psi.area_register(1, 14, 'top'), 0x477c)

    def test_unknown_simpos_file_refuses(self):
        psi = CM.PseudoPSI()
        with self.assertRaises(K.Refusal):
            psi.simpos_file_bytes('>sys>csp>PIMOS.DIR>pimos.kbn')
        self.assertEqual(len(psi.simpos_file_bytes('>sys>csp>PIMOS.DIR>pimm_ipl.kbn')), 92160)


if __name__ == '__main__':
    unittest.main()
