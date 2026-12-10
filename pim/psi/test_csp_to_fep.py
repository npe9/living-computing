#!/usr/bin/env python3
"""psi/csp_to_fep.py: the held CSP reads the firmware's FEP command packets
(F4 ninth milestone).  Injections, OBSERVED 2026-12-09 (planted in place,
restored with cp from a backup and cmp; the pins unchanged):
  - the tail mark 180 -> 100 on every packet (host_words): NOT caught
    (read_receive_buffer reads the words between the pointers whatever
    their marks; the marks are not discriminated by the held CSP here);
  - the host entry's write pointer one past the packets (host_words):
    FAIL test_check (the reads);
  - pimf's FEP_PACKETS' second packet's 07 -> 06: FAIL test_same_packets.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import csp_to_fep as T  # noqa: E402


class CspToFep(unittest.TestCase):
    def test_check(self):
        bad = [(n, d) for n, ok, d in T.check() if not ok]
        self.assertEqual(bad, [])

    def test_same_packets(self):
        # the packets pinned here are the ones pimf writes (ref/pimf/scsi.py)
        src = open(os.path.join(HERE, '..', 'ref', 'pimf', 'scsi.py')).read()
        a = src.index('FEP_PACKETS = (')
        b = src.index('\n', src.index('))', a))
        ns = {}
        exec(src[a:b], ns)
        self.assertEqual(ns['FEP_PACKETS'], T.HOST_PACKETS)


if __name__ == '__main__':
    unittest.main()
