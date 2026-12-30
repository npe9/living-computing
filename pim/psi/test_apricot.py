#!/usr/bin/env python3
"""APRICOT/0 (psi/apricot.py, psi/readme/apricot.md): the held program of 1989
run on its manual's printed examples.

    python3 -I psi/test_apricot.py

The oracle is TM-676 (Ota and Inoue, "APRICOT/0 users manual", January 1989),
PRINTED, read as page images: PDF p6 Fig. 5, p8 example 2's two answers, p13
Fig. 10, p18 Fig. 13, p19 Fig. 14 and Fig. 15.  Nothing printed there was used
to make the program: it is the archive's (IFS No.21).

Which strategy Fig. 14 and Fig. 15 were run with is not printed.  Fig. 14's
trace is `no schedule`'s; Fig. 15's order, and its empty OUT list, are
`schedule`'s (OBSERVED: the other strategy gives neither).

Injections, OBSERVED: tools/injections/apricot.json (tools/inject_run.py).
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import apricot as A     # noqa: E402

_RUNS = {}


def text(name, debug=0):
    """the APRICOT/0 window's text after plan NAME, without its blanks"""
    if name not in _RUNS:
        _s, _stop, _f, ts = A.run(A.PLANS[name](), debug=debug)
        _RUNS[name] = ts[0]
    return _RUNS[name]


def flat(s):
    return s.replace(' ', '')


class Program(unittest.TestCase):
    def test_whole(self):
        """the manual's 22 files (PDF p20) are held and compile whole"""
        ts, failed, refused = A.compile_package()
        self.assertEqual((len(A.FILES), failed, refused), (22, {}, []))
        names = {t.id.split('##')[1] for t in ts}
        # PDF p20's class names (`rete_environme`, cut short there)
        printed = ('analyst apricot0 atms consistent env ie inconsistent interface rete_interface matms rete_net node '
                   'print rete_atms rete_environment union rete_print trans rete_inconsistent solution rete_union '
                   'scheduler').split()
        self.assertEqual(names, set(printed) | set(A.EXAMPLES))


class Atms(unittest.TestCase):
    def test_pairs(self):
        """PDF p8: `[pair(a,e),pair(b,h),pair(c,g),pair(d,f)]`,
        `[pair(a,g),pair(b,e),pair(c,h),pair(d,f)]`: 2 ways"""
        got = re.findall(r'\[([^\]]*)\]', text('testp'))
        self.assertEqual([re.findall(r'pair\((\w),(\w)\)', g) for g in got],
                         [[('a', 'e'), ('b', 'h'), ('c', 'g'), ('d', 'f')], [('a', 'g'), ('b', 'e'), ('c', 'h'), ('d', 'f')]])

    def test_example1(self):
        """PDF p7's problem 1 in Fig. 5's format (PDF p6): the or of two
        environments side by side, two justifications one above the other;
        with c, d made contradictory e keeps only b's environment"""
        s = flat(text('example1'))
        e = '\n<Node>:e\n<Label>:%s\n<Justifications>\n[ab]\n[cd]\n'
        self.assertIn('***Environment:[1]\n\n<Node>:b\n<Label>:[1]\n<Justifications>\n[[1]]\n' + e % '[1][6]', s)
        self.assertEqual(re.findall(r'Environment:(\[\d+\])', s), ['[0]', '[1]', '[2]', '[4]', '[6]'])
        self.assertTrue(s.rstrip('\n').endswith((e % '[1]').rstrip('\n')))


class Meeting(unittest.TestCase):
    """Fig. 9's rule set, PDF p12"""

    def test_network(self):
        """Fig. 10 (PDF p13): each environment, the node or rule it is of, and
        Fig. 13 (PDF p18) the display"""
        s = flat(text('meeting', debug=1))
        net = s[s.index('***ConsistentEnvironment***'):s.index('!-Running')]
        envs = net.split('***Environment:')[1:]
        got = {int(re.match(r'\[(\d+)\]', e).group(1)): re.findall(r'<Node>:(.*)', e) for e in envs}
        self.assertEqual(got, {
            0: ['root'], 1: ['出席可能(A,B,C)'], 2: ['出席不可能(A,B,C)'], 3: ['#矛盾1'], 4: ['空き会議室(A,B)'],
            8: ['予約済み(A,B)'], 12: ['#矛盾2'], 16: ['出席候補(A,B)'], 32: ['日(A)'], 48: ['#出席可能'],
            64: ['会議室(A)'], 96: ['#空き会議室'], 128: ['出席可能(a,A,B)'], 256: ['出席可能(b,A,B)'], 384: [],
            388: ['#会議開催'], 512: ['空き会議室(A,月曜日)', '#月曜日予約済み']})
        self.assertEqual(envs[0].split('<Super>')[1].split('<Sub>')[0].split(),
                         ['[%d]' % 2 ** k for k in range(10)])
        self.assertEqual(envs[1].strip(), '[1]\n<Super>\n[3]\n<Sub>\n[0]\n\n<Node>:出席可能(A,B,C)\n<Label>:[1]\n'
                                          '<Justifications>\n[[1]]')

    def test_trace(self):
        """Fig. 14 (PDF p19), its two entries as printed"""
        s = re.sub(r'\n+', '\n', flat(text('meeting', debug=1)))
        first = ('!-Running\n***CheckRule:#出席可能\n*Token:\n<Node>:出席候補(a,本人)^日(月曜日)\n<Label>:[0]\n'
                 '<Justifications>\n[日(月曜日)出席候補(a,本人)]\n***Fired\n')
        later = ('***CheckRule:#月曜日予約済み\n*Token:\n<Node>:空き会議室(212,月曜日)\n<Label>:[16]\n<Justifications>\n'
                 '[[temporary,空き会議室(212,月曜日)]会議室(212)^日(月曜日)]\n***Fired\n')
        self.assertIn(first, s)
        self.assertGreater(s.find(later), s.find(first))

    def test_results(self):
        """Fig. 15 (PDF p19): IN 開催(火曜日,212,a(代理人),b(代理人)), then
        a(本人); OUT nothing"""
        got = {k: [x for x in v if x.startswith('*開催')] for k, v in A.sections(text('schedule')).items()}
        want = ['*開催(火曜日,212,a(代理人),b(代理人))', '*開催(火曜日,212,a(本人),b(代理人))']
        self.assertEqual((got['IN Datum'], got['OUT Datum']), (want, []))
        # with `no schedule` the same answers are IN, whatever the order
        got = A.sections(text('meeting', debug=1))
        self.assertEqual(sorted(x for x in got['IN Datum'] if x.startswith('*開催')), sorted(want))


if __name__ == '__main__':
    unittest.main()
