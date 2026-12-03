#!/usr/bin/env python3
"""P5b step 3 (2026-12-02): the held console processor's boot command
`impl` loads pimm.MEkbn into a pseudo PE's memory, word for word.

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
  - boot/1 runs clear, then stops in init the same way (so impl is
    entered at impl/1, the highest point that runs);
  - the boot command clear succeeds (pseudo_csp_pes clear/2 is empty) and
    init (initialize/1) writes 9 words, reads sys:PIMM.PARAM (radix
    integers and the infix `:` since P5b step 4; it stopped at `16'15C00`
    before) and, since P5b step 5 (blt 91 system register 4 modelled,
    csp_machine.SYSTEM_REGISTERS), passes set_kl1_heap_limit/2 @d5-ef:
    it hands write_kl1_heap_limit/3 PE 0's limit 2048 (0x800, PIMM.PARAM's
    kl1_heap_limit, kept since it is under half of register 4 - 120 -
    size_of_area5 = (0x10000 - 120 - 87) / 2) and stops there @1f1-1f6, the
    class slots of pseudo_multi_psi (self_instance, then total_pe_count of
    it) never set: pseudo_multi_psi create/8 (main init/1's
    initiate_pseudo_multi_psi/1) is not run by build().  initialize/1
    stops after 19,286 kl0 steps, boot/1 after 19,832, both at @1f6;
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
P5b step 5 (OBSERVED 2026-12-02, 7 of 7 caught, the five above unchanged):
  sysreg4_small          SYSTEM_REGISTERS[4] = 0x1000 -> test_kl1_heap_limit
                         (half the remainder wins), test_system_register
  sysreg_result_dropped  blt 91 leaves its register alone (4 stays) ->
                         test_kl1_heap_limit (the limit is no longer
                         0x800); the init stop alone sees neither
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
INIT_STEPS = 48922
STOP_BOOT = 'refused opcode: blt 78 (pimmcsp##pseudo_mpc @5c9)'
STOP_BOOT_AT = ('pimmcsp##pseudo_mpc', 0x5c9)
BOOT_STEPS = 16610093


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
        self.assertEqual(r['steps'], 14714295)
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
        # a0 (pmp_pes): the CSP writes 1, u3_goals' OURS PARAM_A0 is 0
        self.assertEqual((got[0xa0], U.PARAM_A0), ((0, 1), (0, 0)))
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
