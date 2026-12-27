#!/usr/bin/env python3
"""The POOL system and ESCOPS (RCN-pool, TM-803) on PDSS, and their PIMOS
run as pinned in pins/pool.json.  About 2 s (12 s more when PDSS has to be
built first).  Page numbers are TM-803's printed ones.

    python3 ref/rcn/test_pool.py --pin SNAP       run PIMOS and pin it

Discriminating: tools/injections/pool.json; OBSERVED sets are its `expect`
lists (test_pin_is_current is left out there: it fails on any edit).
"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pool as P                                                # noqa: E402
from kl1host import Line                                        # noqa: E402

PIN = os.path.join(HERE, 'pins', 'pool.json')
ODL = ('goala', 'goal', 'trials', 'escops')
CALC = ('escops_calc', 'escops_io')
TRY = 'try@top_new(t,[do(t)])'
TRIALS = ('inherit', 'slots', 'exclusive(20)', 'e1', 'e1n', 'e6', 'e7', 'e8',
          'e9', 'e10', 'e11', 'e11g', 'e12,then', 'e12l,then', 'e13', 'e15',
          'e15k', 'e16', 'e17', 'esp', 'e16,hello', 'kill,hello')
FIG21 = 'figure21@top_new(f,[do(f)])'
SESSION = ['1', '9000', 'medium', '2', '3', '4', 'ladder', 'inactive', '5',
           '4', 'ladder', 'active', '6', '7']
# p. 26, figure 21: the money of the bonds #0 to #8
MONEY = [220, 591, 1869, 1360, 220, 640, 540, 1780, 1780]

SOLO = '''class(name(%s),super(%s),slot(%s),method(%s),local(%s)).
'''


def sources():
    return {n: P.read(n + '.odl') for n in ODL}


def everything(snap=None):
    """(translator's window, trials' window, ESCOPS's window)"""
    odl = sources()
    win, ghc = P.translate(odl, snap)
    esc = ghc.pop('escops.ghc')
    trials = P.run([TRY] + ['trial@top_new(t,[%s])' % m for m in TRIALS],
                   ghc, snap).window
    more = [(n, P.read(n + '.kl1')) for n in CALC]
    files = {'escops.ghc': esc, 'goala.ghc': ghc['goala.ghc']}
    e = P.run([FIG21], files, snap, more).window
    host = P.system('pimos' if snap else 'pdss') + more + [
        (n.replace('.', '_'), t) for n, t in files.items()]
    s = P.session(snap, host, ['top_level_object:top_new(top,[do(top)])']
                  + [Line(x) for x in SESSION]).window
    return win, answers(trials), answers(e), answers(s)


def answers(window):
    """what a session shows after the compilations, without the collector's
    reports and the prompts of the host"""
    for mark in ('\n[1] ', 'Module name :'):
        if mark in window:
            window = window[window.rfind(mark):].split('\n', 2)[-1]
            break
    window = re.sub(r'\nGC-\d+ .*?GC Time: \d+ msec\n', '', window, flags=re.S)
    window = re.sub(r'^(\| \?- |\[\d+\] |yes\.$|\[stop\].*)', '', window,
                    flags=re.M)
    # PIMOS's unparser writes a space after `@` and around operators
    window = window.replace('trial@ user', 'trial@user')
    return [x.rstrip() for x in window.splitlines() if x.strip()]


def printed(lines):
    return [''.join(x[1:].split()) for x in lines if x.startswith('@')]


class Checks:
    """the same for PDSS's run and the pinned PIMOS one"""

    def test_sample_class(self):
        """appendix 2 (p. 36), with goal's slots 100, 80, 5"""
        self.assertEqual(printed(self.trials)[0],
                         '[maximum,mid,minimum,approve,reject,draw,95,80]')

    def test_inheritance(self):
        """pp. 1, 5: slots depth first, methods from the class up"""
        self.assertEqual(printed(self.trials)[1],
                         '[top1,left,top1,right,low,left,right,top1,low(3),'
                         'top1(30)]')

    def test_slots(self):
        """pp. 6-7: default 0, set/3's flag, getandset with a variable"""
        self.assertEqual(printed(self.trials)[2], '[0,ok,fail,1,late]')
        self.assertEqual(printed(self.trials)[3], '[65]')   # exclusive

    def test_run_time_errors(self):
        """appendix 4 (pp. 38-39): numbers 6 1 1 6 7 8 9 10 11 11 12 12 13
        15 15 17 17 11 16"""
        got = [a for a, b in zip(self.trials, self.trials[1:])
               if b == '>>ODLSYSERROR:']
        body = "do_body_fail(trial,trial@user_method_32314_58866755(%s,t,'_',done,trial))"
        self.assertEqual(got, [
            'set_to_nonexist_slot(zz,2,t)',
            'make_super_classes_initial_status_failure(nowhere)',
            'make_super_classes_initial_status_failure(nowhere)',
            'set_to_nonexist_slot(zz,1,t)',
            "getandset_to_nonexistent_slot(zz,'_',1,t)",
            "getting_from_nonexist_slot(zz,'_',t)",
            'getvalue_return_unification_failure(m,4,5,t)',
            'getandsetvalue_return_unification_failure(m,4,1,5,t)',
            'nomethod(absent(1))', 'nomethod(guarded(1))',
            body % 'e12', body % 'e12l',
            'no_remove_ldic_entry(nobody,t)',
            'send_to_nonexist_obj_lg(nobody,hello,t)',
            "send_to_nonexist_obj_lg(u,who('_'),t)",
            'killed_gdic(hello)', 'killed_gdic(new(top1,u))',
            'nomethod(hello)', 'send_to_nonexist_obj_g(t,hello)'])

    def test_esp_link(self):
        """no SIMPOS beside either host: the flag is `fail` (p. 8)"""
        self.assertEqual(printed(self.trials)[-1], '[fail]')

    def test_figure_21(self):
        """p. 26: the groups' numbers and every bond's money"""
        want = [(0, 8, 9), (1, 2, 10), (6, 10, 11), (4, 7, 12), (3, 5, 13)]
        text = '\n'.join(self.fig21)
        self.assertEqual([tuple(map(int, x)) for x in re.findall(
            r'^#(\d+): combined with #(\d+), part of the composite agent '
            r'#(\d+)', text, re.M)],
            [x for a, b, c in want for x in ((a, b, c), (b, a, c))])
        self.assertEqual(printed(self.fig21), ['[%s]' % ','.join(
            '%d-%d' % x for x in enumerate(MONEY))])

    def test_escops_session(self):
        text = '\n'.join(self.session)
        self.assertIn('fund 9000 x 10,000 yen, from Showa 62/7, risk '
                      'tolerance medium', text)              # figure 19
        self.assertIn('active strategies: [interest,spread,immune,barbell]',
                      ''.join(text))
        money = [int(x) for x in re.findall(
            r'^government bond \d+: (\d+)', text, re.M)]
        self.assertEqual([len(money), sum(money[:9]), sum(money[9:])],
                         [18, 9000, 9000])
        self.assertNotEqual(money[:9], money[9:])
        votes = [tuple(map(int, x)) for x in re.findall(
            r'for (\d), abstained (\d), against (\d); satisfied (\d), '
            r'acceptable (\d), not satisfied (\d)', text)]
        self.assertGreater(len(votes), 10)
        for a, b, c, x, y, z in votes:                       # figure 25
            self.assertEqual((a + b + c, x + y + z), (5, 5))
            self.assertGreater(a, c)
        unsatisfied = [v[5] for v in votes]
        self.assertEqual(unsatisfied, sorted(unsatisfied, reverse=True))
        self.assertEqual((unsatisfied[0], unsatisfied[-1]), (1, 0))
        levels = re.findall(r'^\S.*: .*, (maximum|mid|minimum)$', text, re.M)
        self.assertEqual(sorted(set(levels)), ['maximum', 'mid'])
        self.assertEqual(len(levels), 5)


class OnPdss(Checks, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.trans, cls.trials, cls.fig21, cls.session = everything()

    def test_figure_7_and_8(self):
        """pp. 15-16: the translator's window, the row of letters aside"""
        odl = SOLO % ('top_level_object', '[]', '[]', '[]', '[]')
        win, ghc = P.translate({'top': odl})
        self.assertEqual(
            [re.sub('^io+$', 'io', x) for x in win.splitlines()],
            ['ODL-FileName: -- Open "top.odl" ...Ok.',
             '-- Make "top.ghc" ...OK.', 'io', '-- End_of_Input detected.',
             '-- Files "top.odl" and "top.ghc" are closed.', '',
             'ODL-FileName: '])
        self.assertEqual(list(ghc), ['top.ghc'])
        # figure 11 (p. 17): what the compiler lists for that module
        files = P.system('pdss') + [('top', ghc['top.ghc'])]
        out = P.kl1host.pdss(files, []).window
        self.assertIn('name/1,agent_group/1,super/1,slot/2,'
                      'make_initial_status/1,new/6,top_new/2,object/4,'
                      'method/6,user_method_32314_58866755/5,local/5,END.',
                      out)

    def translator(self, text, typed=None):
        win, ghc = P.translate({'x': text}, typed=typed)
        return win, ghc.get('x.ghc', '')

    def test_translator_errors(self):
        """appendix 3 (p. 37), all but 4 and 5 (the disk's own failures)"""
        for text, want in [
                ('class(name(a', '>>ERROR: Input-term error!!'),
                ('foo(1).\n', '>>TRANS-ERROR: top-syntax(foo(1))'),
                (SOLO % ('1', '[]', '[]', '[]', '[]'),
                 '>>TRANS-ERROR: name(1,zzzz)'),
                (SOLO % ('a', 'b', '[]', '[]', '[]'),
                 '>>TRANS-ERROR: super_list(b)'),
                (SOLO % ('a', '[1]', '[]', '[]', '[]'),
                 '>>TRANS-ERROR: super_name(1)'),
                (SOLO % ('a', '[]', 'b', '[]', '[]'),
                 '>>TRANS-ERROR: slots_def(b)'),
                (SOLO % ('a', '[]', '[7]', '[]', '[]'),
                 '>>TRANS-ERROR: slot_1_def(7)'),
                (SOLO % ('a', '[]', '[]', 'b', '[]'),
                 '>>TRANS-ERROR: predicate_defs(method,b)'),
                (SOLO % ('a', '[]', '[]', '[]', 'b'),
                 '>>TRANS-ERROR: predicate_defs(local,b)')]:
            with self.subTest(want):
                win, ghc = self.translator(text)
                self.assertIn(want, win.splitlines())
                self.assertEqual(win.count('ERROR'), 1)
        self.assertIn(':- module zzzz.', self.translator(
            SOLO % ('1', '[]', '[]', '[]', '[]'))[1])
        win, _ = self.translator('', ['nofile', 'end'])
        self.assertIn('--Open "nofile.odl"... ERROR: Open failed!!', win)

    def test_make_failed(self):
        odl = SOLO % ('a', '[]', '[]', '[]', '[]')
        real = P.session

        def no_place(snap, files, goals, **kw):
            files = [(n, t.replace('open_out(S,File,Status) :- true |',
                                   'open_out(S,_,Status) :- true | '
                                   'File="/nowhere/x.ghc",')) for n, t in files]
            return real(snap, files, goals, **kw)
        P.session = no_place
        try:
            win, _ = P.translate({'a': odl})
        finally:
            P.session = real
        self.assertIn('--Make "a.ghc"... ERROR: Make failed!!', win)

    def test_quoted_path(self):
        """p. 15: a path name between quotes"""
        win, ghc = P.translate({'a': SOLO % ('a', '[]', '[]', '[]', '[]')},
                               typed=["'a'", 'end'])
        self.assertIn('-- Open "a.odl" ...Ok.', win)
        self.assertEqual(list(ghc), ['a.ghc'])


class OnPimos(Checks, unittest.TestCase):
    """the pinned run"""

    @classmethod
    def setUpClass(cls):
        with open(PIN) as f:
            cls.pin = json.load(f)
        for k in ('trans', 'trials', 'fig21', 'session'):
            setattr(cls, k, cls.pin[k])

    def test_translator(self):
        self.assertNotIn('ERROR', self.trans)
        for n in ODL:
            self.assertIn('-- Files "%s.odl" and "%s.ghc" are closed.'
                          % (n, n), self.trans)


class Pin(unittest.TestCase):
    def test_same_plan_on_both(self):
        """ESCOPS's session, line for line but for the order of the lines
        that different agents say at the same time"""
        with open(PIN) as f:
            pin = json.load(f)
        self.assertEqual(sorted(squash(pin['session'])),
                         sorted(squash(everything()[3])))

    def test_pin_is_current(self):
        with open(PIN) as f:
            self.assertEqual(json.load(f)['sources'], digest(),
                             'a source changed: run --pin again')


def squash(lines):
    # The prompt is a line of its own: what an agent says while the prompt
    # waits lands after it on one system and on the next line on the other
    # (the last prompt of the session, on PDSS on macOS, 2026-12-27).
    out = []
    for x in lines:
        x = re.sub(r'[\s\']', '', x)
        if x.startswith('command:') and len(x) > len('command:'):
            out += ['command:', x[len('command:'):]]
        else:
            out.append(x)
    return out


def digest():
    return P.digest('pimos', *[P.read(n + '.kl1') for n in CALC],
                    *sources().values())


def pin(snap):
    win, trials, fig21, session = everything(snap)
    for x in (win, *trials, *fig21, *session):
        print(x)
    with open(PIN, 'w') as f:
        json.dump({'about': 'POOL and ESCOPS on PIMOS (ref/native, '
                            'PROMPT.pkl): the windows; test_pool.py --pin',
                   'sources': digest(), 'trans': win, 'trials': trials,
                   'fig21': fig21, 'session': session}, f, indent=1)
        f.write('\n')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--pin']:
        pin(sys.argv[2])
    else:
        unittest.main()
