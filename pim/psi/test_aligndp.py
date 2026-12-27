#!/usr/bin/env python3
"""aligndp (IFS No.55) on PIMOS and SIMPOS together (psi/aligndp.py,
psi/readme/aligndp.md): DEMO's session to its end.

The archive prints no result, so what the alignments must be is checked
from the held input (inputTDN.kl1): test_alignments.  Injections:
tools/injections/pimos_esp.json."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aligndp  # noqa: E402
import pimos_esp_check as C  # noqa: E402


def held_input():
    """inputTDN.kl1's eight names and sequences and its six triples"""
    import ifs_sweep as X
    text = X.jis_to_euc(aligndp.APP.members()['aligndp/inputTDN.kl1']).decode('euc_jp')
    names = re.findall(r'^"( [A-Za-z0-9-]+ *)"', text, re.M)
    seqs = re.findall(r'^"([a-z]{20,})"', text, re.M)
    triples = [tuple(map(int, t)) for t in
               re.findall(r'\[(\d),(\d),(\d)\]', re.search(r'^\s*\[\[0,1,2\].*$', text, re.M).group(0))]
    return names, seqs, triples


class Aligndp(C.Session):
    APP = aligndp.APP
    CLASSES = ['user##color_palette_window2', 'user##dna_page_window2', 'user##dpmatch_display']
    LABELS = ['listener_place', 'setup', 'gc', 'dp', 'start_program', 'start_alignment', 'end']
    SHOTS = {'start_program': 'aligndp_1_windows.png', 'start_alignment': 'aligndp_2_grid.png',
             'end': 'aligndp_3_alignments.png', 'stop': 'aligndp_4_end.png'}
    PINS = dict(exchanges=71, instructions=2372272610)

    def alignments(self):
        """io(2) unpacked: 0, length, codes (1-26 the letters, 27 a gap), three
        times -> [[row, row, row]]"""
        out = []
        for k, c in self.strings():
            if k == 2:
                rows, i = [], 0
                while i < len(c):
                    self.assertEqual(c[i], 0)
                    n = c[i + 1]
                    rows.append(''.join('-' if v == 27 else chr(96 + v) for v in c[i + 2:i + 2 + n]))
                    i += 2 + n
                out.append(rows)
        return out

    def test_alignments(self):
        """six alignments, each of its triple's three sequences whole and in
        order, equal lengths, no column of gaps only"""
        names, seqs, triples = held_input()
        self.assertEqual((len(names), len(seqs), len(triples)), (8, 8, 6))
        got = self.alignments()
        self.assertEqual(len(got), 6)
        for rows, t in zip(got, triples):
            self.assertEqual([r.replace('-', '') for r in rows], [seqs[i] for i in t])
            self.assertEqual(len({len(r) for r in rows}), 1)
            self.assertFalse(any(set(col) == {'-'} for col in zip(*rows)))

    def test_costs(self):
        w = self.console('OUTPUT WINDOW')
        self.assertEqual(re.findall(r'ALIGNMENT (\d) +COST = (-?\d+)', w),
                         [('1', '-328'), ('2', '-228'), ('3', '-175'), ('4', '-248'),
                          ('5', '-362'), ('6', '-183')])
        self.assertIn('FINISHED.', w)

    def test_result_file(self):
        """dp_color.kl1 write_to_file/3: 3DP_RESULT.TMP holds the names and the
        alignments the display was given"""
        (path, data), = self.tape['result']['written'].items()
        self.assertEqual(path, '>sys>user>demo>DNA>3DP_RESULT.TMP')
        import fep_bridge as FB
        text = FB.fepm.unjis(bytes.fromhex(data))
        rows = [r for rs in self.alignments() for r in rs]
        self.assertEqual(re.findall(r'"([a-z-]{20,})"', text), rows)


if __name__ == '__main__':
    unittest.main()
