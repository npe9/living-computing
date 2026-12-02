#!/usr/bin/env python3
"""Milestone P5b steps 1 and 2 (2026-12-02): the Pseudo PIM/m console
processor `pimmcsp.ptf` against kl0.py, and the held facts the boundary
write-up (docs/simpos/csp_boundary.md) rests on.  OURS.

    python3 -I psi/test_csp.py          the tests (~10 s)

  - Census: kl0's census of pimmcsp (kl0.census_csp, stand-ins loaded,
    every receiver by new/2), ranked by psi/csp_scan.py's categories.
    These totals move whenever a stand-in changes (the stand-ins are
    shared with the FEP and MENDELS work); the move is to be explained
    row by row in the comment, as test_espc.py test_fep_census does.
  - Scan: the static scan of every predicate of the 281 classes, which
    does not depend on the stand-ins: the cells kl0 has no handler for,
    the machine built-ins (csp_scan.MACHINE) and the sends to SIMPOS's
    process and memory classes.
  - Held: the cells behind the boundary document's conclusions, each
    asserted on the held listing (psi/fepread/ptfread.py).

Injections, OBSERVED (pim-inject-run, 2026-12-02): see the table in
docs/simpos/csp_boundary.md §6.
"""
import collections
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'fepread'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
import csp_scan as S  # noqa: E402
import kl0 as K  # noqa: E402
import ptfread as R  # noqa: E402

_CLASSES = None


def classes():
    global _CLASSES
    if _CLASSES is None:
        _CLASSES = {c.name: c for c in R.load('pimmcsp')}
    return _CLASSES


def listing(cls, pred):
    """The listing lines of CLS's predicate PRED ('kind name/n')."""
    c = classes()[cls]
    for p in c.preds:
        if '%s %s/%d' % (R.KINDS.get(p.kind), p.name, p.arity) == pred:
            return R.listing(c, p)[1:]
    raise KeyError((cls, pred))


def cells(cls, pred):
    """[(cell, text)] of a listing, the text without its cell number."""
    out = []
    for line in listing(cls, pred):
        n, _s, rest = line.strip().partition('  ')
        out.append((int(n, 16), rest.strip()))
    return out


def sends(cls, pred):
    return [t.split()[1] for _n, t in cells(cls, pred) if t.startswith('selector ')]


class Census(unittest.TestCase):
    rows = None

    @classmethod
    def setUpClass(cls):
        cls.m = K.fep_machine()
        cls.rows = K.census_csp(cls.m)

    def test_totals(self):
        # 2026-12-02, P5b step 1, on master 39132ab0's stand-ins.  The four
        # classes with no row are the four with no method at all (L 16:
        # csp_boot_choice_window, csp_break_scrolling_menu,
        # csp_schedule_rule_menu, pseudo_pe), so 277 of 281 classes.
        out = collections.Counter(r[3] for r in self.rows)
        self.assertEqual((len(self.rows), len({r[0] for r in self.rows})), (9922, 277))
        self.assertEqual(dict(out), {'success': 2852, 'failure': 1014, 'refused': 6033, 'step limit': 23})

    def test_categories(self):
        cats, keys = S.ranked(self.rows)
        self.assertEqual(dict(cats), {'run': 3866, 'artefact': 3582, 'standin': 2119, 'machine': 155,
                                      'simpos': 89, 'files': 83, 'opcode': 28})
        # one stop masks most of the stand-in rows: the slot initialiser
        # of csp_communicate (slot time/1 @1e-2b, :set_value(T,..) on a
        # new time), inherited through csp_pes and its users
        self.assertEqual(keys['standin'].most_common(1), [('simpos##time:set_value/5', 1840)])
        # the machine rows: area_address/3's 10 << 28, then the built-ins
        self.assertEqual(dict(keys['machine']), {'shift_left 10 by 28 overflows': 141, 'blt 72': 7,
                                                 'blt 81': 6, 'blt 78': 1})
        self.assertEqual(dict(keys['opcode']), {'pmi 00': 19, 'pmi 31': 5, 'blt 7d': 2, 'blt 63': 2})

    def test_mixin_artefacts(self):
        # 'no method' and 'no slot' stops: the method or slot is supplied
        # by a pimmcsp class that inherits the one the census ran alone
        # (MEASURED, csp_scan.supplied)
        self.assertEqual(S.supplied(self.m, self.rows), (1784, 1759))

    def test_boot_path_first_stops(self):
        # the first stop of each boot-path method run alone (directed by
        # the census's own rows; the ranking in csp_boundary.md §5)
        by = {(r[0].split('##')[1], r[2]): (r[3], r[5]) for r in self.rows}
        for sel in ('load_micro/2', 'load_kl0/2', 'load_kl1/2'):
            self.assertEqual(by[('csp_micro_loader', sel)],
                             ('refused', 'send simpos##stop_watch:create/2 (class class not loaded)'))
        self.assertEqual(by[('pseudo_csp_pes', 'impl/3')],
                         ('refused', 'send simpos##time:set_value/5 (not in the stand-in)'))
        self.assertEqual(by[('pseudo_mpsi_csp_main_program', 'go/1')],
                         ('refused', 'send simpos##stream_set:create/2 (class class not loaded)'))
        self.assertEqual(by[('pseudo_multi_psi', 'create/8')],
                         ('refused', 'send simpos##area:get_common_heap_area/3 (class class not loaded)'))


class Scan(unittest.TestCase):
    s = None

    @classmethod
    def setUpClass(cls):
        cls.s = S.scan()

    def test_unnamed(self):
        c = collections.Counter(r[3] for r in self.s['unnamed'])
        self.assertEqual(len(self.s['unnamed']), 97)
        self.assertEqual(c['pmi 31'], 32)
        self.assertEqual(c['pmi f4'], 15)

    def test_machine(self):
        c = collections.Counter(r[3] for r in self.s['machine'])
        self.assertEqual(dict(c), {'blt 72': 42, 'blt 73': 16, 'blt 78': 4, 'blt 79': 5, 'blt 81': 20,
                                   'blt 82': 3, 'blt 83': 2, 'blt 90': 2, 'blt 94': 6})
        where = collections.Counter(r[0] for r in self.s['machine'] if r[3] != 'blt 81')
        self.assertEqual(dict(where), {'pseudo_memory': 36, 'pseudo_mpc': 21, 'pseudo_pe_process': 22,
                                       'csp_mpsi_data_converter': 1})

    def test_system_sends(self):
        c = collections.Counter('%s:%s' % (r[3], r[4]) for r in self.s['system'])
        self.assertEqual(len(self.s['system']), 114)
        self.assertEqual(c['simpos##memory_manager:submit/3'], 3)
        self.assertEqual(c['simpos##context:create_for_pseudo_pe_process/7'], 1)
        self.assertEqual(c['simpos##boot_process:get_instance/2'], 1)


class Held(unittest.TestCase):
    def test_pseudo_mpc_load_wcs_is_a_no_op(self):
        # csp_pes_accessor load_wcs/3 @2fb-2fc sends load_wcs/6 to the
        # PE's mpc slot; pseudo_mpc's load_wcs/6 @110 binds `normal` and
        # returns: in the pseudo machine `impl` writes no control store
        self.assertIn('load_wcs/6', sends('csp_pes_accessor', 'instance load_wcs/3'))
        self.assertEqual(cells('pseudo_mpc', 'instance load_wcs/6'),
                         [(0x110, 'pmi-atom get r4, normal'), (0x111, 'pmi f0  00 00 00')])

    def test_impl_pseudo_loads_memory(self):
        # pseudo_csp_pes impl/3 -> one_of_pe, load_kl0/2 (memory);
        # csp_pes impl/3 (the real PIM/m) -> load_micro/2 (the WCS)
        self.assertEqual(sends('pseudo_csp_pes', 'instance impl/3'), ['one_of_pe/2', 'load_kl0/2'])
        self.assertIn('load_micro/2', sends('csp_pes', 'instance impl/3'))
        self.assertIn('load_memory/3', sends('csp_micro_loader', 'local load_kl0/2'))
        self.assertEqual(sends('csp_micro_loader', 'local load_5byte_wcs/6').count('load_wcs/3'), 2)

    def test_boot_command_defaults(self):
        pool = classes()['csp_boot_command'].pool
        text = R.show_term(pool[9])
        for frag in ('impl_file, 16, "(Don\'t care on Pseudo)"', 'impl_file1, 16, "pmpsi:kl1kp.kbn"',
                     'ipl_file, 16, "kl1:pimos.kbn"', 'start_adr, 16, "20c"'):
            self.assertIn(frag, text)
        # ipl/1 loads the image through the PE's load_kl1/2, not csp_ipl
        self.assertIn('load_kl1/2', sends('csp_boot_command', 'local ipl/1'))
        self.assertEqual(sends('csp_ipl', 'instance goal/1'), ['load_classes/1'])

    def test_read_wcs_spaces(self):
        t = [x for _n, x in cells('pseudo_mpc', 'local read_wcs/4')]
        self.assertIn('pmi a7  04 68 00', t)      # A < 6800 for the memory table
        self.assertIn('pmi a7  00 4a 02', t)      # its base: word 4a02, twice indirect
        self.assertEqual([x for x in t if x.startswith('blt 72')],
                         ['blt 72  00 00 04', 'blt 72  04 00 04', 'blt 72  00 00 04', 'blt 72  01 00 01'])
        self.assertIn('integer 196608 (30000)', t)
        self.assertIn('integer 262144 (40000)', t)
        import mekbn
        self.assertEqual(mekbn.IMG2_LEN, 0x6800)   # the KL1 microprogram's size, the same bound

    def test_pseudo_pe_is_a_process(self):
        self.assertEqual(classes()['pseudo_pe_process'].t.natures[1:], ['simpos##process'])
        self.assertIn('blt 82  00 01 00', [x for _n, x in cells('pseudo_memory', 'class read_pe_word/5')])
        self.assertIn('get_pe_process_number/3', sends('pseudo_memory', 'class read_pe_word/5'))


if __name__ == '__main__':
    unittest.main()
