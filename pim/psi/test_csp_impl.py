#!/usr/bin/env python3
"""P5b step 3 (2026-12-02; init and boot/1 since step 5, 2026-12-03): the
held console processor's boot command `impl` loads pimm.MEkbn into a
pseudo PE's memory, word for word.

    python3 -I psi/test_csp_impl.py -v

psi/csp_impl.py runs the held pimmcsp.ptf on psi/kl0.py against the
interface model psi/csp_machine.py (OURS) and compares every blt 83
(write_pe_word) with the file as asm/psdpim.py reads it, at the code base
0x4200 (asm/mekbn.py LOAD; the file's own header field 0).  What runs as
held code and what is OURS wiring: csp_impl.py's docstring and
docs/simpos/csp_boundary.md §8.

Pinned (OBSERVED 2026-12-02):
  - impl/1 succeeds, from the boot command, in 14,714,295 kl0 steps;
  - 100,866 blt 83 writes, all to context 1 (PE 0's, the PseudoPSI's
    numbering), no address written twice: the 100,864 words of the file at
    0x4200.. EQUAL in tag and value, and two header words, 6 = start
    address 0, 7 = size 0x18a00, as read from the file's header;
  - image 2 (the KL1 microprogram, 0x6800 microinstructions) rebuilt from
    that PE memory equals asm/mekbn.py's Firmware().img2;
  - the file opened is boot.init's /usr/psi/pimos/kl1/pimm.MEkbn, and the
    boot command reports completed(on, impl);
  - (2026-12-03, P5b step 5 continued: build() runs create/8 whole, see
    test_csp_pmp.py) init (initialize/1) runs whole: past
    set_kl1_heap_limit/2 @d5-ef (PE 0's limit 2048, 0x800, under half of
    register 4 - 120 - size_of_area5 = (0x10000 - 120 - 87) / 2) and
    write_kl1_heap_limit/3, which hands set_area_limit_execution/7
    {16#"FFFE", 2048, 2048} built with pmi 48 (test_heap_limit_vector),
    to completed(on, init): 90 blt 83 writes, all to context 1, 48,923 kl0
    steps (test_clear_and_init); its parameter cells against
    ref/pu/u3_goals.PARAM_PLAIN: a2..d3 EQUAL, the console break table at
    (10 : 70..97) not plain 70..97, a0 = 1 not u3's OURS 0
    (test_init_parameter_cells);
  - boot/1 with boot.init's files runs clear, init, impl, the $comm patch
    step (no file opened), ipl, and stops at $version, blt 78 @5c9 in
    pseudo_mpc read_wcs/4, after 16,610,093 kl0 steps
    (test_boot_stops_at_version); without the files it stops in impl at
    the class default pmpsi:kl1kp.kbn (test_boot_without_the_files);
  - without a model attached, the machine built-ins refuse as before.

Injections, OBSERVED 2026-12-02 (`python3 tools/inject_run.py
tools/injections/csp_impl.json`, 5 of 5 caught, each its listed set):
  written_word_corrupt   csp_machine write_pe_word logs value+1 at
                         0x5000 -> test_impl_equal
  code_base_off_by_one   CODE_BASE 0x4201 -> test_impl_equal,
                         test_impl_pins
  substring_copies       kl0 substring makes a copy again ->
                         test_image2_as_mekbn, test_impl_equal
  standin_stream_set     stream_set try_to_get/2 succeeds on an empty set
                         -> test_impl_pins (the words still load; the
                         step count moves)
  standin_time_minus     time minus/3 removed -> test_impl_equal,
                         test_impl_pins (impl stops after the load)
Re-run 2026-12-03 (P5b step 5 continued), 11 of 11 caught, each its
listed set (init and boot now run whole, so the injections that break init
also break boot's and init's whole-run tests):
  written_word_corrupt   test_impl_equal
  code_base_off_by_one   test_impl_equal, test_impl_pins
  substring_copies       test_image2_as_mekbn, test_impl_equal
  standin_stream_set     test_boot_stops_at_version, test_impl_pins
  standin_time_minus     test_boot_stops_at_version,
                         test_boot_without_the_files, test_clear_and_init,
                         test_impl_equal, test_impl_pins,
                         test_init_parameter_cells
  sysreg4_small          SYSTEM_REGISTERS[4] = 0x1000 ->
                         test_boot_stops_at_version, test_clear_and_init,
                         test_heap_limit_vector, test_kl1_heap_limit,
                         test_system_register
  sysreg_result_dropped  test_boot_stops_at_version, test_clear_and_init,
                         test_heap_limit_vector, test_kl1_heap_limit
  radix_word_not_wrapped esp_reader keeps 16'E0000000 unsigned ->
                         test_boot_stops_at_version,
                         test_boot_without_the_files, test_clear_and_init,
                         test_init_parameter_cells
  unify_integer_word_plus_one  kl0 pmi 48 unifies the integer + 1 ->
                         test_heap_limit_vector
  list_stack_pop_fifo    list_stack pop/2 gives 0 and keeps the stack ->
                         test_boot_stops_at_version
  build_skips_create8    build() leaves out initiate_pseudo_multi_psi ->
                         test_boot_stops_at_version,
                         test_boot_without_the_files, test_clear_and_init,
                         test_heap_limit_vector, test_image2_as_mekbn,
                         test_impl_equal,
                         test_impl_pins, test_init_parameter_cells,
                         test_kl1_heap_limit
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402
import csp_machine as CM  # noqa: E402
import csp_impl as I  # noqa: E402

_RUN = {}

# P5b step 5 (2026-12-03): init runs whole; boot/1 (boot.init's files in
# the slots) stops in $version at blt 78
# (one step more since 2026-12-19: the LOCelm after a class constant,
# espc.CLASS_LOC; with it off 48922 holds)
INIT_STEPS = 49570       # 49,560 before F6-47 (+10, pmacs_request and post_queue freeze and mark); 49,082 before examds (2026-12-27, window stand-ins' switches); 48,923 before F6-22 (2026-12-20): lists frozen in slots, post_queue a chain
# 49,082 -> 49,447 (+365), F6 seventeenth (2026-12-26): the kernel's new (blt 1e, set_slot/3) is kl0.py's default, every new/2 takes more instructions
# 49,447 -> 49,457 (+10), F6-47 (2026-12-27): pmacs_request freezes its arguments
# blt 78 has a row since the census built-ins' kl0 rows (2026-12-31,
# psi/readme/espc.md): the same cell now refuses in psi/csp_machine.py's
# register space, register 37fff (30000 + 7fff, read_wcs/4's second space)
# never written; the place and the step count unchanged
STOP_BOOT = ('refused machine: blt 78: register 37fff never written (the register space is not read '
             'from held firmware yet, csp_boundary.md §11)')
STOP_BOOT_AT = ('pimmcsp##pseudo_mpc', 0x5c9)
# Merged with P1 (2026-12-03): 16,610,093 -> 16,610,393, the two-list
# post_queue (standin/post_queue.esp; MEASURED by putting only that file
# and fep_bridge.py into a master bb2258b1 tree, recomputed, not added)
# DISC's owner decisions (2026-12-09): 16,610,393 -> 16,610,399, the
# inside_in test basic_window's get_inside_size/3 and get_inside_units/3
# now make (standin/basic_window.esp; MEASURED, the stop the same)
# (one step more since 2026-12-19: the LOCelm after a class constant,
# espc.CLASS_LOC; with it off 16610399 holds)
# (16610400 before espc.SHALLOW_ARGS, 2026-12-20: moves after the cut; the
# old count holds with it off)
# 16610364 -> 16610356 (2026-12-27, the parallel GOG): string.esp's append
# cuts in its two empty-list clauses, so no choice point is left (MEASURED:
# string.esp alone put back gives the old counts; the stop the same)
# examds, 2026-12-27: +269 (its count beside master 16610633)
# (16,611,871 with it, before F6 eighteenth)
# F6 eighteenth (2026-12-27): 16,611,610 -> 16,613,100 (+1,490), the directory's
# retrieve/3 and /4 run as ESP (kl0.ESP_ROUTE); the same stop
# 3 fewer since 2026-12-27, when sound_generator play/2 became a model
# (psi/sound.py): a step a sound
# 16,611,871 + 1,490 beside the above (integrate-2); + 42 with F6-45 to F6-47
# (pmacs_request freezes its arguments, post_queue marks what it froze; the
# same + 42 as on a7a0's branch)
BOOT_STEPS = 16613400
# 16,610,364 -> 16,611,610 (+1,246), F6 seventeenth (2026-12-26): the kernel's new (blt 1e, set_slot/3) is kl0.py's default, every new/2 takes more instructions
# 16,611,610 -> 16,611,652 (+42), F6-47 (2026-12-27), as INIT_STEPS


def impl_run():
    if 'r' not in _RUN:
        _RUN['r'] = I.run()
    return _RUN['r']


class TestImpl(unittest.TestCase):

    def test_impl_equal(self):
        r = impl_run()
        self.assertEqual(r['outcome'], 'success')
        o = I.oracle(r['psi'])
        self.assertEqual((o['missing'][:3], o['differ'][:3], o['outside'][:3], o['conflicting_rewrites']),
                         ([], [], [], 0))
        self.assertEqual(o['header'], {6: (0, 0), 7: (0, 0x18a00)})
        self.assertTrue(o['equal'])
        self.assertEqual((o['writes'], o['addresses'], o['expected'], o['contexts']), (100866, 100866, 100864, [1]))

    def test_image2_as_mekbn(self):
        # the KL1 microprogram as asm/mekbn.py reads it (image 2, 0x6800
        # microinstructions at file word 0xba00, two words each, low first),
        # rebuilt from the PE memory the CSP wrote
        sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
        import mekbn
        r = impl_run()
        psi = r['psi']
        ctx = I.pe_context(r['m'], 0)       # the held pe_number_table (P5b step 5)
        base = mekbn.LOAD + mekbn.IMG2

        def word(a):
            t, v = psi.read_pe_word(ctx, a)
            self.assertEqual(t, 0)
            return v & 0xffffffff
        img = [word(base + 2 * i) | word(base + 2 * i + 1) << 32 for i in range(mekbn.IMG2_LEN)]
        self.assertEqual(img, mekbn.Firmware().img2)

    def test_impl_pins(self):
        r = impl_run()
        # P1 (2026-12-03): 14,714,295 -> 14,714,535, the two-list
        # post_queue (standin/post_queue.esp: the FIFO's order unchanged,
        # its add an O(1) push; MEASURED by putting only that file into a
        # bd2704f8 tree)
        # 14,714,537 -> 14,714,377, F6-22 (2026-12-20): lists frozen in slots, post_queue a chain
        # 14,714,377 -> 14,714,441, examds (2026-12-27): the window stand-ins' new OURS switch and option
        # tests (coordinator lift_once, standard_choice_window title), steps only
        # 14,714,377 -> 14,714,753 (+376), F6 seventeenth (2026-12-26): the kernel's new (blt 1e, set_slot/3) is kl0.py's default, every new/2 takes more instructions
        # 1 more before play/2's model (BOOT_STEPS)
        # 14,714,816 -> 14,714,828 (+12), F6-47: pmacs_request freezes its arguments
        self.assertEqual(r['steps'], 14714828)
        psi = r['psi']
        self.assertEqual(psi.opened, [I.IMPL_FILE1])
        self.assertEqual(K.resolve(psi.completed), [(K.Atom('on'), K.Atom('impl'))])
        self.assertEqual(I.CODE_BASE, 0x4200)
        self.assertEqual(I.expected()[0], (0x4200, 0, 0x4a011280))

    def test_clear_and_init(self):
        m, psi = I.machine()
        main = I.build(m)
        I.send(m, main, 'clear', [K.Atom('on')])
        # P5b step 5 (2026-12-03): build() runs create/8, so init runs whole
        I.send(m, main, 'initialize', [])
        self.assertEqual(m.steps, INIT_STEPS)
        self.assertEqual(len(psi.writes), 90)
        self.assertEqual(set(w[0] for w in psi.writes), {1})
        self.assertEqual(K.resolve(psi.completed), [(K.Atom('on'), K.Atom('init'))])
        text = ''.join(psi.console)
        self.assertIn(' Reading Parameter File : sys:PIMM.PARAM \n', text)
        self.assertIn(' Network Initializing ', text)

    def test_init_parameter_cells(self):
        # init's writes against ref/pu's transcription of how the CSP loads
        # PIMM.PARAM (u3_goals.PARAM_PLAIN, U3d third step, OURS reading of
        # csp_system_address_table and csp_sys_init init_reg/3)
        sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pu'))
        import u3_goals as U
        m, psi = I.machine()
        main = I.build(m)
        I.send(m, main, 'initialize', [])
        got = {}
        for ctx, a, t, v in psi.writes:
            got[a & 0xffffffff] = (t, v & 0xffffffff)
        plain = {a: v for a, (_n, v) in U.PARAM_PLAIN.items() if a >= 0xa0}
        brk = {a: v for a, (_n, v) in U.PARAM_PLAIN.items() if a < 0xa0}
        # the plain cells a2..d3: EQUAL, tag INT
        self.assertEqual({a: got.get(a) for a in plain}, {a: (0, v) for a, v in plain.items()})
        # the console break table: the CSP writes it at (10 : N), not at N
        self.assertEqual({a: got.get(a) for a in brk}, {a: None for a in brk})
        self.assertEqual({a: got.get(0xa0000000 + a) for a in brk}, {a: (0, v) for a, v in brk.items()})
        # a0 (pmp_pes): the CSP writes 1; u3_goals' PARAM_A0 is the same
        # value since F4's thirty-third milestone (it was an OURS 0)
        self.assertEqual((got[0xa0], U.PARAM_A0), ((0, 1), (0, 1)))
        # ihp (10 : 4a) as PIMM.PARAM writes it, 16'E0000000 (ipl puts the image's end)
        self.assertEqual(got[0xa000004a], (0, 0xe0000000))

    def test_boot_stops_at_version(self):
        # boot/1 with boot.init's files in the slots (OURS wiring, as the
        # impl and ipl runs): clear, init, impl, the patch step ($comm, no
        # command file read), ipl, then $version stops at blt 78 (pseudo_mpc
        # read_wcs/4 @5c9, WCS 6800..7fff: not modelled)
        import csp_ipl as P
        m, psi = P.machine()
        main = I.build(m)
        I.set_impl_file(m, main)
        P.set_boot_slot(m, main, 'ipl_file', P.IPL_FILE)
        P.set_boot_slot(m, main, 'sym_file', P.SYM_FILE)
        with self.assertRaises(I.Stopped) as e:
            I.send(m, main, 'boot', [])
        self.assertEqual(e.exception.outcome, STOP_BOOT)
        self.assertEqual(((m.pc[0].id, m.pc[1]), m.steps), (STOP_BOOT_AT, BOOT_STEPS))
        self.assertEqual(K.resolve(psi.completed), [(K.Atom('on'), K.Atom(c)) for c in ('clear', 'init', 'impl', 'ipl')])
        self.assertEqual(psi.opened, ['/usr/psi/pimos/kl1/pimm.MEkbn', '>sys>csp>PIMOS.DIR>pimm_ipl.kbn'])
        text = ''.join(psi.console)
        for c in ('$boot\n', '$clear\n', '$initialize\n', '$impl\n', '$comm pmpsi:kl1pat\n', '$ipl\n', '$version\n'):
            self.assertIn(c, text)

    def test_boot_without_the_files(self):
        # boot/1 as built (no boot.init values): impl opens the class's
        # default pmpsi:kl1kp.kbn, not in the mounted tree
        m, psi = I.machine()
        main = I.build(m)
        with self.assertRaises(I.Stopped) as e:
            I.send(m, main, 'boot', [])
        self.assertEqual(e.exception.outcome,
                         'refused simpos: binary_file open/5: pmpsi:kl1kp.kbn is not in the mounted tree')
        self.assertEqual(K.resolve(psi.completed), [(K.Atom('on'), K.Atom('clear')), (K.Atom('on'), K.Atom('init'))])

    def test_kl1_heap_limit(self):
        # P5b step 5: what set_kl1_heap_limit/2 @d5-ef computes from blt 91
        # register 4 (0x10000) and hands write_kl1_heap_limit/3 (@102) for
        # PE 0: PIMM.PARAM's 0x800, kept by $or$0/3 @10a-11d since it is
        # under (0x10000 - 120 - size_of_area5 87) / 2 = 32664
        m, psi = I.machine()
        main = I.build(m)
        I.send(m, main, 'clear', [K.Atom('on')])
        m.stop_before = {('write_kl1_heap_limit', 3)}
        with self.assertRaises(K.CreatorStopped) as e:
            I.send(m, main, 'initialize', [])
        name, arity, regs = e.exception.args[:3]
        self.assertEqual([K.resolve(a) for a in regs[:2]], [0, 0x800])
        self.assertEqual(K.resolve(m.get_slot(K.deref(m.get_slot(main, 'pes')), 'area5')), 87)

    def test_heap_limit_vector(self):
        # P5b step 5 continued (2026-12-03): write_kl1_heap_limit/3 @200
        # builds {16#"FFFE", Limit, Limit} with pmi 48 unify_integer_word
        # (the integer in the next cell) and hands it to pseudo_pe_process
        # set_area_limit_execution/7 (A3)
        m, psi = I.machine()
        main = I.build(m)
        m.stop_before = {('set_area_limit_execution', 7)}
        with self.assertRaises(K.CreatorStopped) as e:
            I.send(m, main, 'initialize', [])
        v = K.resolve(e.exception.args[2][3])
        self.assertEqual([K.resolve(a) for a in v.args], [0xfffe, 0x800, 0x800])


class TestModel(unittest.TestCase):

    def test_refuses_without_model(self):
        m = K.Machine.__new__(K.Machine)
        m.csp = None
        with self.assertRaises(K.Refusal) as e:
            K.Machine._csp(m, type('Code', (), {'id': 'x'})(), 0, '83')
        self.assertIn('no PSI machine model', e.exception.detail)

    def test_unwritten_reads_refuse(self):
        psi = CM.PseudoPSI()
        with self.assertRaises(K.Refusal):
            psi.read_pe_word(1, 0x4200)
        with self.assertRaises(K.Refusal):
            psi.read_physical(0x100)
        psi.write_pe_word(1, 0x4200, 8, 5)
        self.assertEqual(psi.read_pe_word(1, 0x4200), (8, 5))
        psi.firmware[0x100] = (0, 7)
        self.assertEqual(psi.read_physical(0x100), (0, 7))
        with self.assertRaises(K.Refusal):
            psi.write_pe_word(1, 0, 256, 0)

    def test_system_register(self):
        # blt 91 (P5b step 5): only register 4 has a model value
        psi = CM.PseudoPSI()
        self.assertEqual(psi.system_register(4), 0x10000)
        with self.assertRaises(K.Refusal):
            psi.system_register(5)


if __name__ == '__main__':
    unittest.main()
