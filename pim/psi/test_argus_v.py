#!/usr/bin/env python3
"""ARGUS/V (IFS No.31; psi/argus_v.py): its ESP half replayed against the
packets of the live run (psi/app_tapes/argus_v.json, PIMOS on ref/native),
through its MANUAL's session.  About 20 s; no checkpoint needed.

    python3 psi/test_argus_v.py

Injections, OBSERVED (2026-12-26, each in a private copy of psi/; ALL is
every test but test_compiled_whole):

| injection | failed |
|---|---|
| espc: meta#del refused again | ALL, test_compiled_whole |
| kl0 set_subvector: a longer subvector refused | ALL |
| standard_io_window: a click's place not taken from the inside | ALL |
| coordinator: the middle button always the manipulator's | setUpClass (the tape is left) |
| keep_dots off: a deactivated window not kept | ALL |
| font get_max_size/3: width and height exchanged | ALL |
| string_set `set`: a string's strokes only | test_screens |
| standard_io_window read/2 echoes with the cursor erased | test_screens |
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import argus_v  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'argus_v.json')


class ArgusV(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = argus_v.APP.replay(TAPE)
        cls.seen = cls.psi.seen

    def test_compiled_whole(self):
        ts, rep = argus_v.APP.compile_esp()
        self.assertEqual((len(ts), rep), (55, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        """every action given, every exchange the live run's, both halves
        waiting for the user again"""
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.tape['result']['pimos'], 'nothing left to run, 932 goals waiting')
        self.assertEqual(self.tape['result']['not_typed'], [])
        self.assertEqual(self.res['screen'], self.tape['result']['screen'])

    def shows(self, label, mode, message=None):
        s = self.seen[label]
        self.assertEqual(s['mode'], mode)
        if message is not None:
            self.assertEqual(s['message'], message)

    def test_manual_automatic(self):
        """the lines MANUAL sections 1-7 print"""
        self.shows('load', 'automatic mode 1/1 scratch')
        self.shows('start', 'automatic mode 1/1 initial')
        self.assertEqual(self.seen['depth']['prompt'], 'search depth (default 3):')
        self.shows('fine_trace', 'automatic mode 1/1 proving(fine trace)')
        self.shows('no_trace', 'automatic mode 1/1 proving(coarse trace)')
        self.shows('terminated', 'automatic mode 1/1 terminated', 'proof search terminated')

    def test_manual_proved(self):
        """section 7: `initial goal proved` arrives, and every node of the
        proof tree is marked + (proved) or t (true)"""
        import fep_bridge as FB
        got = [FB.show(bytes.fromhex(r)) for e in self.tape['exchanges'] for r in e['to_psi']]
        self.assertEqual([p[3] for p in got if p[2] == 620 and p[3] in (354, 355)], [354])
        # one report was still on its way at the first `terminated`
        self.assertEqual([n for n in self.seen['terminated']['tree'] if n.split()[-1] not in ('+', 't')],
                         ['G_21__211111 (Wi1b1c1g1i2b1b1d1e1f1f1) [CA]'])
        tree = self.seen['save']['tree']
        self.assertEqual(len(tree), 31)
        self.assertEqual({n.split()[-1] for n in tree}, {'+', 't'})
        self.assertEqual(tree[0], 'G +')

    def test_manual_saved(self):
        """section 10: `proof saved`, and the file holds the program, the
        theorem and the tree"""
        self.assertEqual(self.seen['new_proof']['message'], 'proof saved')
        text = self.psi.file_text(argus_v.EXAMPLES + 'test.pf')
        for want in ('Proof (automatic, 1)', '[Program] reverse',
                     'C002: reverse([A|X],Z) :- reverse(X,Y),append(Y,[A],Z).',
                     '& reverse(Z,X) :- reverse(X,Z).', 'Proof Tree'):
            self.assertIn(want, text)

    def test_manual_transitions(self):
        """section 9: a new proof is 2/2, the previous 1/2, the next 2/2"""
        self.shows('previous_proof', 'automatic mode 2/2 scratch')
        self.shows('next_proof', 'automatic mode 1/2 terminated')
        self.shows('previous_proof_2', 'automatic mode 2/2 scratch')
        self.shows('interactive', 'automatic mode 1/2 terminated')

    def test_manual_interactive(self):
        """sections 7-8: interactive mode, a rule applied to a chosen course,
        the proof aborted"""
        self.shows('initialize_2', 'interactive mode 1/1 scratch')
        self.shows('apply_rule', 'interactive mode 1/1 proving')
        self.assertEqual(self.seen['apply_rule_2']['tree'], ['G', 'G1 (Wb1) [UB]', 'G2 (Wb1) [UB]'])
        self.shows('quit', 'interactive mode 1/1 aborted', 'proof aborted')

    def test_screens(self):
        """the seven committed screens, dot for dot"""
        self.assertEqual(argus_v.APP.screens_differ(self.psi), [])

    def test_window_gone(self):
        """section 11: after :kill only the debugger's windows are left"""
        import kl0 as K
        ws = self.psi.slot('simpos##coordinator', 'windows')
        self.assertEqual({w.cid for w in ws_list(K, ws)}, {'simpos##debugger_listener_window',
                                                          'simpos##debugger_window'})


def ws_list(K, t):
    out = []
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


if __name__ == '__main__':
    unittest.main()
