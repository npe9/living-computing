#!/usr/bin/env python3
"""resource_low near the limit (deep sweep C11, the owner's decision
2026-12-30), on the reference model alone.

PRINTED: TR-556 PDF p4 (folio 3) §2.3: "when a shoen has consumed
resource up to near its limit, a resource-low report is made on its
report stream".  The margin RSC_NEAR = 10000h is one supply unit (PARAM
rscsu, PRINTED; the firmware's [c3]; asm/pimm_layout.py; INFERENCE as one
PE's margin).  pimm.py
Machine.near_report reports it once (the disallowed flag) when a goal is
taken with some resource left under the margin, and the goal runs.

  test_shoen3_reference  lockstep_shoen3.py's whole script on pimm.py:
                         EXPECT (`add_resource` funded 1000 reports
                         [started, resource_added, resource_low];
                         `resource: near the limit` reports resource_low
                         with no second park) and the trace-line pin
  test_margin            the constant is the one the Bluespec and native
                         models are given

The same script runs on the Bluespec core in lockstep
(bsv/run_pimm_lockstep.sh shoen3).

Injections, OBSERVED 2026-12-30 (tools/injections/resource_near.json,
tools/inject_run.py): see that file; each caught by test_shoen3_reference.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(PIM, 'asm')]


class Near(unittest.TestCase):
    def test_shoen3_reference(self):
        import lockstep_shoen3
        self.assertEqual(lockstep_shoen3.main(['--reference']), 0)

    def test_margin(self):
        import pimm_layout as L
        self.assertEqual(L.RSC_NEAR, 0x10000)
        with open(os.path.join(PIM, 'ref', 'native', 'src', 'word.rs')) as f:
            self.assertIn('pub const RSC_NEAR: i64 = 0x10000;', f.read())


if __name__ == '__main__':
    unittest.main()
