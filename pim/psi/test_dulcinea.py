#!/usr/bin/env python3
"""dulcinea (IFS No.42), argument text generation, on PIMOS and SIMPOS
together (psi/dulcinea.py, psi/readme/dulcinea.md): the papers' example
goal, with the good and the bad parameters, to `quit`.

The oracle: doc/nlc/nlc2.tex of the archive prints both texts, in English
translation; test_good and test_bad pair them with the generated Japanese
sentence by sentence (the pairing is a reading, OURS).  The program says
one paragraph more, on entering cars, from beliefs the archive holds
(test_extra).  Injections: tools/injections/pimos_esp.json."""
import os
import re
import sys
import unicodedata
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dulcinea  # noqa: E402
import pimos_esp_check as C  # noqa: E402

# (the printed sentence's words, the generated sentence), paragraph by paragraph
GOOD = [[('a one-way system was introduced while a two-way lane for buses was not introduced',
          '御堂筋では逆行レーンを実施しなくて,一方通行を実施した'),
         ('This forced a change in the routes of bus services',
          'だから,バスのルートが変わった'),
         ('resulting in a decrease in passengers of 40\\%', 'その結果,乗客が40%減った'),
         ('In this way, if a two-way lane is not introduced into a one-way system, the routes of '
          'bus services changes and the number of passengers will decrease',
          'このように,一方通行を実施するときに逆行レーンを実施しなければルートが変わって,乗客が減る'),
         ('Moreover, if the number of passengers decreases, the bus service may be forced to stop',
          'また,会社がバスを廃止してしまう')],
        [('introducing a two-way lane seems to put pedestrians in danger, however introduction of a '
          'two-way lane does not put pedestrians in danger if the buses turn their headlights on',
          '逆行レーンを実施すれば歩行者が危険なように見えるが,'
          'バスがライトをつける歩行者は逆行レーンを実施しても危険でない'),
         ('For example, in London, a two-way lane is introduced with the headlights of the buses '
          'turned on', '例えば,ロンドンでは逆行レーンを実施していて,バスがライトをつけている'),
         ('So, the pedestrians were not in danger', 'そして,危険でない')],
        [('Therefore, a two-way lane must be introduced',
          'したがって,逆行レーンを実施しなければならない')]]
BAD = [[('a two-way lane for buses was not introduced', '御堂筋では逆行レーンを実施しなかった'),
        ('Introduction of the one-way system forced a change in the routes of bus services '
         'resulting in a decrease in passengers of 40\\%',
         'また,一方通行を実施したので,バスのルートが変わったから,乗客が40%減った'),
        ('In this way, if the routes of bus services change then the number of passengers decrease',
         'このように,ルートが変われば乗客が減る'),
        ('If a two-way lane is not introduced into a one-way system, the routes of bus services '
         'change', 'また,一方通行を実施するときに逆行レーンを実施しなければルートが変わる'),
        ('Moreover, if the number of passengers decrease, the bus service may be forced to stop',
         'また,乗客が減れば会社がバスを廃止してしまう')],
       [('introducing a two-way lane seems to put pedestrians in danger',
         '逆行レーンを実施すれば歩行者が危険なように見える'),
        ('However the two-way lane was introduced in London',
         'しかし,ロンドンでは逆行レーンを実施している'),
        ('There the buses turned their headlights on, and the pedestrians were not put in danger',
         'また,バスがライトをつけているために,歩行者が危険でない'),
        ('In this way, if the buses turn their headlights on, the pedestrians will not be in danger '
         'even though a two-way lane is introduced',
         'このように,バスがライトをつける歩行者は逆行レーンを実施しても危険でない')],
       [('Therefore, a two-way lane must be introduced',
         'したがって,逆行レーンを実施しなければならない')]]


def held(name):
    import ifs_sweep as X
    return X.jis_to_euc(dulcinea.APP.members()[name]).decode('euc_jp', 'replace')


def kanji(data):
    """a string of JIS X 0208 codes, full-width ASCII narrowed"""
    out = ''
    for i in range(0, len(data), 2):
        a, b = data[i], data[i + 1]
        out += (b'\x1b$B' + bytes([a, b]) + b'\x1b(B').decode('iso2022_jp') if a else chr(b)
    return unicodedata.normalize('NFKC', out)


class Dulcinea(C.Session):
    APP = dulcinea.APP
    CLASSES = ['dul_if##' + c for c in ('debug', 'dul_buffer_window', 'dul_editor', 'dul_if',
                                        'dul_interpreter', 'dul_window')]
    LABELS = ['listener_place', 'load', 'demo', 'dom_traffic', 'goals', 'gen_1', 'para1',
              'gen_1_para1', 'quit']
    SHOTS = {'demo': 'dulcinea_1_listener.png', 'gen_1': 'dulcinea_2_goals.png',
             'para1': 'dulcinea_3_text.png', 'quit': 'dulcinea_4_text_bad.png'}
    PINS = dict(exchanges=316, instructions=234441405)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        import fep_bridge as FB
        win = ''.join(kanji(p[4]) for e in cls.tape['exchanges'] for h in e['to_psi']
                      for p in [FB.show(bytes.fromhex(h))] if p[2:4] == [620, 2])
        texts = re.findall(r'TEXT:\n(.*?)\n\n', win, re.S)
        cls.texts = [[[s for s in p.strip().split('.') if s] for p in t.split('\n')]
                     for t in texts]
        # nlc2.tex's two quotations, the good parameters' first
        cls.printed = [' '.join(q.split()) for q in re.findall(
            r'\\begin\{quotation\}(.*?)\\end\{quotation\}', held('doc/nlc/nlc2.tex'), re.S)]

    def paired(self, k, pairs):
        self.assertEqual((len(self.texts), len(self.printed)), (2, 2))
        at = 0
        for en, _ja in sum(pairs, []):
            at = self.printed[k].index(en, at) + len(en)
        # the third of four paragraphs is the one not printed (test_extra)
        got = self.texts[k]
        self.assertEqual(len(got), 4)
        self.assertEqual(got[:2] + got[3:], [[ja for _en, ja in p] for p in pairs])

    def test_good(self):
        """nlc2.tex "using plausible parameters": the defaults (para0's)"""
        self.paired(0, GOOD)

    def test_bad(self):
        """nlc2.tex "rather implausible parameters": para1"""
        self.paired(1, BAD)

    def test_extra(self):
        """the paragraph not printed: entering cars and road signs, two rules
        of the held traffic.bel"""
        for t in self.texts:
            text = ''.join(t[2])
            self.assertTrue('進入車が危険なように見える' in text and
                            '標識を立てる進入車は逆行レーンを実施しても危険でない' in text, text)
        bel = ''.join(held('Bel/traffic.bel').split())
        self.assertIn('enforce(obj=two_way_lane,loc=L)=>dangerous(obj2=entering_car,loc=L).', bel)
        self.assertIn('put_up(obj=traffic_sign,loc=L)=>not(cont=dangerous(obj2=entering_car', bel)

    def test_other_paper(self):
        """doc/fgcs92/fgcs.tex's Japanese text is another version's: it says
        変化 and 減少 where the held term table has 変わる and 減る"""
        s = held('doc/fgcs92/fgcs.tex')
        i = s.index('御堂筋で一方通行を実施して')
        self.assertTrue('変化した' in s[i:i + 200] and '減少して' in s[i:i + 200])
        table = held('sancho/terms.kl1')
        self.assertRegex(table, r'term_table\(change,X\):- true \| X=変わる')
        self.assertRegex(table, r'term_table\(decrease,X\):- true \| X=減る')


if __name__ == '__main__':
    unittest.main()
