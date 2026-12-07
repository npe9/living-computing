#!/usr/bin/env python3
"""What the held CSP sends the PE at and after `start` (u3e past "idle
reached", 2026-12-06): psi/csp_after_start.py's pins, one test per reading.

    python3 -I psi/test_csp_after_start.py -v

Pinned (OBSERVED 2026-12-06; the readings and labels are in
psi/csp_after_start.py's docstring and ref/pu/readme/u3e.md "U3e, F3 family
(C): what the CSP sends after idle"):
  - start_pimos/2's arm cells (ARMS); no reader of bmadr / stadr in the
    1a0 + N form, the form 204b / 20fc read ihp / dmfp in (PARAM_READERS);
  - the send order of seven held clauses (ORDER) and the parameters two of
    them read (PARAMS); halt_check's keys, real and pseudo (HALT_KEYS); only
    pimos_front_end defines throw_goal_and_read/6, nothing /5;
  - throw_goal_and_read/6 run alone: two packets (72 and 15 bytes), the
    byte positions each argument moves, number_of_feps 2 (two exports),
    0 / 5 / 6 fail;
  - start(pimos, 20c) after ipl: no packet, pe_state run(0), stop at
    pseudo_csp_pes_control @153 (get_pe/3); start(pimos, 200) after ipl
    and the control stream: both packets, then the console line, then
    run(0), start/1 whole, stop at the CSP's wait (csp_stream_interface
    @127, stream_set get/2); 200 without ipl: the packets, "IPL is not
    done yet"; 202: "Abnormal start address" (START_AT);
  - stadr's reader in the base-first form: execute_first_predicate 2032
    (PARAM_READERS_BASE_FIRST);
  - the delivery: send_to_PE/2 writes both packets into PE 0's network
    buffer, one byte a word, write pointer 3000185f (DELIVER, NET_INIT);
    network_words() is 97 words (test_deliver, test_network_words).

Injections, OBSERVED 2026-12-06 (`python3 tools/inject_run.py
tools/injections/csp_after_start.json`), 14 of 14 caught, each its set:
  - order_reads_sorted (order() sorts the sends): test_order
  - halt_keys_drop_1000 (halt_keys() drops key 1000): test_halt_keys
  - params_first_atom_kept (params() keeps the first atom it saw):
    test_params
  - netout_drops_read (the recorder keeps only the first packet):
    test_deliver, test_packets, test_start, test_vary
  - packet_byte_order (packet_bytes() reverses each packet): test_nfeps,
    test_packets, test_start, test_vary
  - putf_x_decimal (\\x printed in decimal): test_start
  - start_addr_20c_as_200 (run_start passes 200 for 20c): test_start
  - arms_drop_last_call (arms() skips @15b): test_arms
  - param_pair_base_1a1 (the 1a0 + N form read at 1a1): test_param_readers,
    test_param_readers_base_first
  - alive_fails (process alive/1 always fails): test_start (the delivery
    hands the packets to send_to_PE/2 itself, so it does not move)
  - control_stream_skipped (no set_control_stream/2): test_deliver,
    test_start
  - alias_off (physical a1 / area 3 not PE 0's words): test_deliver
  - head_mark_lost (the first byte's | 100 not expected): test_deliver,
    test_network_words
  - base_first_as_n_first (the base-first scan runs as N-first):
    test_param_readers_base_first
Added 2026-12-07 (F3 (C), the packet drained; test_init pins the held
initialize: 89 PE 0 words, peno (10 : 0) = 0, [a0] = 1, b8 / b9 not
written), OBSERVED, 16 of 16 caught with the two below:
  - init_peno_pe1 (the peno pin read as 1): test_init
  - init_context_0 (run_init keeps context 0's words): test_init
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import csp_after_start as A  # noqa: E402


class TestAfterStart(unittest.TestCase):

    def test_order(self):
        for k, want in A.ORDER.items():
            self.assertEqual(A.order(*k), want, k)

    def test_params(self):
        for k, want in A.PARAMS.items():
            self.assertEqual(A.params(*k), want, k)

    def test_halt_keys(self):
        for k, want in A.HALT_KEYS.items():
            self.assertEqual(A.halt_keys(*k), want, k)

    def test_definers(self):
        for sel, want in A.DEFINERS.items():
            self.assertEqual(A.definers(sel), want)
        self.assertEqual(A.definers('throw_goal_and_read/5'), ())

    def test_arms(self):
        self.assertEqual(A.arms(), A.ARMS)

    def test_param_readers(self):
        self.assertEqual(A.param_readers(), A.PARAM_READERS)

    def test_packets(self):
        pk, _steps = A.run_throw()
        self.assertIsNotNone(pk)
        self.assertEqual(tuple(A.hexs(p) for p in pk), A.PACKETS)

    def test_vary(self):
        base, _ = A.run_throw()
        for i, (val, want) in sorted(A.VARY.items()):
            a = list(A.ARGS)
            a[i] = val
            pk, _ = A.run_throw(tuple(a))
            self.assertIsNotNone(pk, i)
            self.assertEqual(len(pk), len(base), i)
            diff = tuple(tuple(j for j in range(max(len(p), len(q)))
                               if j >= len(p) or j >= len(q) or p[j] != q[j])
                         for p, q in zip(base, pk))
            self.assertEqual(diff, want, i)

    def test_nfeps(self):
        a = list(A.ARGS)
        a[2] = 2
        pk, _ = A.run_throw(tuple(a))
        seg, at = A.NFEPS2
        self.assertEqual(A.hexs(pk[0][at:at + 11]), seg)
        for v in A.NFEPS_FAIL:
            a[2] = v
            self.assertIsNone(A.run_throw(tuple(a))[0], v)

    def test_start(self):
        for (addr, ipl), want in sorted(A.START.items()):
            r = A.run_start(addr, ipl)
            self.assertEqual((r['outcome'], tuple(r['events']), tuple(r['console'])), want,
                             (hex(addr), ipl))
            if (addr, ipl) in A.START_AT:
                self.assertEqual(r['at'], A.START_AT[(addr, ipl)], hex(addr))

    def test_param_readers_base_first(self):
        self.assertEqual(A.param_readers(base_first=True), A.PARAM_READERS_BASE_FIRST)

    def test_deliver(self):
        bad = [(n, d) for n, ok, d in A.check_deliver() if not ok]
        self.assertEqual(bad, [])

    def test_network_words(self):
        # the rebuilt words (what ref/pu/u3e_packet.py lays): 10 init words
        # + 72 + 15 packet words; the write pointer moved past both
        w = A.network_words()
        self.assertEqual(len(w), 97)
        self.assertEqual(w[A.PE0_ENTRY + 2], (0, 0x3000185f))
        self.assertEqual((w[0x30001808], w[0x3000184f]), ((0, 0x100), (0, 0x180)))

    def test_init(self):
        # the held initialize alone: 89 PE 0 words, peno (10 : 0) = 0 (what
        # ref/pu/u3e_packet.py lays), [a0] = 1, b8 / b9 not written
        bad = [(n, d) for n, ok, d in A.check_init() if not ok]
        self.assertEqual(bad, [])
        self.assertEqual(A.pe0_param_words(), {0xa0000000: (0, 0)})


if __name__ == '__main__':
    unittest.main()
