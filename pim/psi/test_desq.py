#!/usr/bin/env python3
"""DESQ (IFS No.64; psi/desq.py): its translator and Reasoner run on kl0,
and the packets of the live run (psi/app_tapes/desq.json, its solver on
ref/native) replayed: the Reasoner asks the solver 511 questions, and one
character asked otherwise leaves the tape.  Its result, the ranges of the
circuit's states, against psi/desq_circuit.py, which solves the same
circuit without it.  No checkpoint needed.  Long:
about 10 minutes under python3, 4 under pypy3 (3 GB of memory).

    python3 psi/test_desq.py                  # or pypy3
    python3 psi/test_desq.py Circuit          # the results alone, 2 s

Injections, OBSERVED (2026-12-27, each in a private copy of psi/):

| injection | failed |
|---|---|
| a comparison as data left as its operator (espc) | setUpClass (the tape is left) |
| a float with E not read (esp_reader) | setUpClass (the tape is left) |
| never-bound variables refused (espc) | test_compiled_whole, test_session_to_its_end, test_translated, test_screens |
| the filler cell 0x7E7E (esplex) | test_compiled_whole, test_session_to_its_end, test_screens |
| the numbers' text of the shared stand-in (linked_simpos) | test_session_to_its_end, test_screens |
| one resistance of the example changed | setUpClass (the tape is left) |
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import desq  # noqa: E402
import desq_circuit  # noqa: E402

TAPE = os.path.join(HERE, 'app_tapes', 'desq.json')


class Circuit(unittest.TestCase):
    """what the solver answered, from the tape"""
    @classmethod
    def setUpClass(cls):
        with open(TAPE) as f:
            cls.tape = json.load(f)
        cls.found = desq.results(cls.tape)

    def near(self, a, b, what):
        if a is None or b is None:
            self.assertEqual(a, b, what)
        else:
            self.assertLessEqual(abs(a - b), 2e-6 * max(abs(a), abs(b)) + 1e-9, (what, a, b))

    def test_states_and_resistance(self):
        """of the 12 states of the two diodes and the transistor, 8 are
        possible: DESQ finds these, in this order, and for each the same
        least and most RB to its seven digits"""
        possible = [(s, r) for s, r in ((s, desq_circuit.ranges(s)) for s in desq_circuit.STATES) if r]
        self.assertEqual((len(possible), len(self.found)), (8, 8))
        for (state, (rb, _input)), table in zip(possible, self.found):
            for a, b in zip(table['resistance_0_resistor_7'], rb):
                self.near(a, b, state)

    def test_input_voltage(self):
        """the input's range: never narrower than the exact one, and the
        same in the saturated state with both diodes on (the solver's
        ranges of a product are outer bounds)"""
        possible = [r for r in map(desq_circuit.ranges, desq_circuit.STATES) if r]
        for (_rb, (lo, hi)), table in zip(possible, self.found):
            a, b = table['vr_0_power_23']
            self.assertLessEqual(a, lo + 1e-6)
            self.assertGreaterEqual(b, hi - 1e-6)
        for a, b in zip(self.found[0]['vr_0_power_23'], possible[0][1]):
            self.near(a, b, 'input')

    def test_gate(self):
        """it is a NAND gate: the output (the collector) is 0.2 V where the
        transistor is saturated, 4.94 V where it is off"""
        out = [t['vr_0_terminal_17'] for t in self.found]
        self.assertEqual([out[i] for i in (0, 5)], [(0.2, 0.2)] * 2)
        self.assertEqual([out[i] for i in (2, 4, 7)], [(4.94, 4.94)] * 3)


class Desq(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.psi, cls.left, cls.tape = desq.APP.replay(TAPE)

    def test_compiled_whole(self):
        """both halves, nothing refused or dropped (46 refused and 4 dropped
        on 2026-12-26, 995 predicates with their callers)"""
        ts, rep = desq.APP.compile_esp()
        self.assertEqual((len(ts), rep), (52, dict(dropped=[], failed={}, refused=[])))

    def test_session_to_its_end(self):
        self.assertEqual((self.res['left'], self.left, self.res['ended']), ([], [], None))
        self.assertEqual(self.tape['result']['pimos'], 'nothing left to run, 931 goals waiting')
        self.assertTrue(self.psi.pimos_window().rstrip().endswith('[9]'))

    def test_translated(self):
        """INSTALL 2.3 (3): the class `rule` in the home directory"""
        text = self.psi.file_text('>sys>user>pmpsi>dtl.qu')
        self.assertTrue(text.startswith('% input qupras nqme << dtl >>'))
        self.assertIn('\nclass rule has\n', text)
        self.assertEqual(text.count('\ncomp_object('), 25)

    def test_screens(self):
        self.assertEqual(desq.APP.screens_differ(self.psi), [])


if __name__ == '__main__':
    unittest.main()
