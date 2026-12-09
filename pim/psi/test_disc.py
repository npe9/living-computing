#!/usr/bin/env python3
"""DISC, the experimental system analysing the discourse structure of
Japanese text (IFS No.50, natural-lang/simpos/disc.tar.Z, ICOT 1992) on
kl0 with the SIMPOS stand-ins: psi/disc.py, docs/apps_plan.md §4,
psi/readme/disc.md.

The archive compiles whole (90 classes in four packages; two classes
defined twice, the later kept).  The session (psi/disc.py run): INSTALL
3's second route, bun_cut from the system menu, "file -> pool", exit,
then through.  The held through runs bun_cut .. struct, struct_io's view,
wadai, preio_for_display out and convert; the three files it writes again
(display1.data, display2.data, bunmyaku.view) are the archive's copies
of the 1992 run's, text for text but for the held copy's final newline
(RUNS-MATCHES on them).  It stops where the held preio_for_display in
opens a second input file with an unbound name (demo_disp.esp:162),
fails, and backtracks into convert's repeat, which closes its output a
second time.  The OURS display stage (run --ours: the same held steps,
the pool read without the stray create) reaches the display, takes
chapter 1 typed into its menu window, and stops in the held
context_disp's candidate menu (a substring past the end: the held code
takes the menu's inside width in dots as a count of characters).
Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).

Injections, OBSERVED 2026-12-09 (python3 tools/inject_run.py
tools/injections/disc.json; 8 of 8 caught, each failed set as listed
there; R = test_route, O = test_ours_display):
  unquote_atom_ignored          test_unquote_atom
  title_not_put                 R, O
  load_id_term_refused          O
  superior_window_not_superior  O
  typed_not_to_superior         O
  choice_window_at_origin       test_choice_window_position, O
  menu_clear_missing            O
  less_than_not_builtin         test_compile, R, O
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import disc  # noqa: E402

LIMIT = 300      # s for a whole session (about 5 s, 2026-12-09)
_RUN = {}


def session(ours=False):
    """(stop, report) of a whole session, run once in a child process
    killed after LIMIT s (psi/test_utter.py's form)"""
    if ours not in _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'disc.py'), 'run', '--report']
        if ours:
            args.append('--ours')
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN[ours] = ('timeout', {})
            return _RUN[ours]
        stop, rep = None, {}
        for line in p.stdout.splitlines():
            if line.startswith('stop: '):
                stop = line[6:]
            elif line.startswith('report: '):
                rep = json.loads(line[8:])
        _RUN[ours] = (stop, rep)
    return _RUN[ours]


class Compile(unittest.TestCase):
    def test_compile(self):
        ts, rep = disc.compile_packages()
        self.assertEqual(len(ts), 90)
        self.assertEqual((rep['dropped'], rep['failed'], rep['refused']), ([], {}, []))
        self.assertEqual(sorted(rep['replaced']), ['tjbunmyaku##bounded_sorted_set',
                                                    'unilingua##bobj_TOSSFTB50'])
        pk = sorted({t.id.split('##')[0] for t in ts})
        self.assertEqual(pk, ['jo_exk', 'jo_v10', 'tjbunmyaku', 'unilingua'])


class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        self.assertEqual(stop, 'simpos: standard_output_file close_output/1 after close_output/1')
        self.assertEqual(rep['where'][:2], ['tjbunmyaku##convert @20a',
                                            'tjbunmyaku##demo_through_tmp @c9'])
        self.assertEqual(rep['stages'], ['menu', 'bun_cut', 'to_pool', 'bun_cut_exit',
                                         'through_menu', 'through'])
        through = rep['transcripts'][-1]
        self.assertEqual(len(through), 11)
        self.assertEqual((through[0], through[-1]), ('bun_cut executing...', 'struct executing...'))
        # the three files the 1992 run wrote, written again: the same text
        # but for the held copy's final newline
        self.assertEqual(rep['files'], {
            'display1.data': {'held': 2114, 'ours': 2113, 'same': True},
            'display2.data': {'held': 6226, 'ours': 6225, 'same': True},
            'bunmyaku.view': {'held': 3546, 'ours': 3545, 'same': True}})

    def test_ours_display(self):
        stop, rep = session(ours=True)
        self.assertEqual(stop, 'built-in: substring 0+299 of 45')
        self.assertEqual(rep['where'][:1], ['tjbunmyaku##context_disp @d6d'])
        self.assertIn('tjbunmyaku##disc_ours_through @8f', rep['where'])
        self.assertEqual(rep['stages'][-2:], ['through_ours', 'chapter'])
        self.assertEqual(rep['files']['display2.data']['same'], True)


class Units(unittest.TestCase):
    def test_login_com(self):
        held = ('"pimos" := [ ">sys>csp>PIMOS.DIR"]\n'
                '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}')
        t = disc.login_com_text(held)
        self.assertIn('"me" := [ "user:bunmyaku" ]', t)
        self.assertIn('tjbunmyaku##demo_through_tmp', t)
        self.assertNotIn('disc_ours_through', t)
        self.assertIn('disc_ours_through', disc.login_com_text(held, ours=True))

    def test_choice_window_position(self):
        # the menu window is put right of the execute menu (position(We,0),
        # We = 200): its stand-in's create/3 keeps the position given
        import kl0 as K
        import simpos_live as SL
        sess = SL.Session(SL.Screen(None))
        m = sess.m
        m.reset()
        w = K.Var()
        opts = K.Cons(K.Vec([K.Atom('position'), 200, 0]), K.NIL)
        # the first solution: this class's create/3 (the inherited one is
        # the combination's alternative, TM-388 §3.4)
        for _ in m.solve_send(K.ClassRef('simpos##choice_window_with_no_execute'), 'create',
                              [opts, w, K.ClassRef('simpos##choice_window_with_no_execute')]):
            at = K.resolve(m.get_slot(K.deref(w), 'at'))
            break
        self.assertEqual(repr(at), '[200,0]')

    def test_unquote_atom(self):
        # standard_output_file unquote_atom/1 (structio.esp's view file):
        # putt/2 writes an atom quoted before it, bare after
        import kl0 as K
        import simpos_fs
        import simpos_live as SL
        sess = SL.Session(SL.Screen(None))
        m = sess.m
        m.reset()
        out, p = K.Var(), K.Str('')
        p.text = '>sys>user>unq.txt'
        cls = K.ClassRef('simpos##standard_output_file')
        self.assertEqual(len(list(m.solve_send(cls, 'create', [out, p, cls]))), 1)
        o = K.deref(out)
        list(m.solve_send(o, 'putt', [K.Atom('Ab c'), o]))
        list(m.solve_send(o, 'unquote_atom', [o]))
        list(m.solve_send(o, 'putt', [K.Atom('Ab c'), o]))
        self.assertEqual(simpos_fs.text_of(K.deref(m.get_slot(o, 'text')).codes()), "'Ab c'Ab c")


if __name__ == '__main__':
    unittest.main()
