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
    before) and stops at blt 91 (SYSREG, system_register/2) in
    pseudo_csp_pes set_kl1_heap_limit/2 @dd;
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
        psi = impl_run()['psi']
        ctx = psi.contexts[0]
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
        with self.assertRaises(I.Stopped) as e:
            I.send(m, main, 'initialize', [])
        # P5b step 4: the reader takes radix integers and the infix `:`
        # now; init stops at blt 91 (SYSREG) in set_kl1_heap_limit/2
        self.assertIn('blt 91 (pimmcsp##pseudo_csp_pes @dd)', e.exception.outcome)
        self.assertEqual(len(psi.writes), 9)
        self.assertIn(' Reading Parameter File : sys:PIMM.PARAM \n', ''.join(psi.console))


    def test_boot_stops_in_init(self):
        # boot/1 (boot.init's steps: clear, init, impl, ...) stops in init
        # at the PIMM.PARAM reader, so impl is entered at impl/1
        m, psi = I.machine()
        main = I.build(m)
        with self.assertRaises(I.Stopped) as e:
            I.send(m, main, 'boot', [])
        self.assertIn('blt 91 (pimmcsp##pseudo_csp_pes @dd)', e.exception.outcome)
        self.assertEqual(len(psi.writes), 9)
        self.assertEqual(K.resolve(psi.completed), [(K.Atom('on'), K.Atom('clear'))])
        text = ''.join(psi.console)
        for s in ('$boot\n', '$clear\n', '$initialize\n'):
            self.assertIn(s, text)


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

    def test_contexts(self):
        psi = CM.PseudoPSI()
        self.assertEqual([psi.new_context(p) for p in (0, 1, 0)], [1, 2, 1])


if __name__ == '__main__':
    unittest.main()
