"""ICOTEXT, the support system for generating controlled Japanese text and
semantic structures (IFS No.46, natural-lang/simpos/icotext.tar.Z, ICOT
1992) on kl0 with the SIMPOS stand-ins: psi/icotext.py,
docs/apps_plan.md §4, psi/readme/icotext.md.

The archive compiles whole (122 classes; nine defined twice, the later
kept; ki_dat.esp's one item, a list of sentences, not parsed; six
predicates refused, each a variable used before it is bound).  The
session (psi/icotext.py run): ICOTEXT from the system menu (ict4##ki,
OURS item); its goal opens the morpheme, semantic and dependency windows,
closes each to its icon, and leaves the sentence-division window open;
its CLOSE puts it away, the main window's 文入力 (bun) asks whether the
dictionary "source" (init_typ.dat, the archive's init_typ.esp) will do,
and "y" goes to LAX: `lax##laxinf get_lex_obj/3`, a class this archive
does not hold (its BUGS, 1994-01-11: ICOTEXT cannot run on PSI-II from
IFS alone; IFS has LAX in CESP and SAX in Prolog).  The stop is the
held route's end; the decision on LAX/SAX is open (readme).
Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).

Injections, OBSERVED 2026-12-09 (python3 tools/inject_run.py
tools/injections/icotext.json; S = test_route):
  class_slot_is_not_instance  test_class_slot_is, S
  struct_arith_refused        test_compile, test_head_struct_arith, S
  font_name_no_default_type   test_font_name_without_type, S
  add_icon_missing            test_add_icon, S
  popup_window_missing        S
  close_not_deactivate        test_close_takes_off, S
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import icotext  # noqa: E402

LIMIT = 300      # s for a whole session (about 10 s, 2026-12-09)
_RUN = {}


def session():
    """(stop, report) of a whole session, run once in a child process
    killed after LIMIT s (psi/test_disc.py's form)"""
    if not _RUN:
        args = [sys.executable, '-I', os.path.join(HERE, 'icotext.py'), 'run', '--report']
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN[0] = ('timeout', {})
            return _RUN[0]
        stop, rep = None, {}
        for line in p.stdout.splitlines():
            if line.startswith('stop: '):
                stop = line[6:]
            elif line.startswith('report: '):
                rep = json.loads(line[8:])
        _RUN[0] = (stop, rep)
    return _RUN[0]


def live():
    import simpos_live as SL
    sess = SL.Session(SL.Screen(None))
    sess.m.reset()
    return sess.m


class Compile(unittest.TestCase):
    def test_compile(self):
        ts, rep = icotext.compile_packages()
        self.assertEqual(len(ts), 122)
        self.assertEqual(len(rep['dropped']), 1)
        self.assertTrue(rep['dropped'][0].startswith('src/ki_dat.esp'))
        self.assertEqual(rep['failed'], {})
        self.assertEqual(sorted((r[0], r[1][0]) for r in rep['refused']), [
            ('ict4##bunkatu', 'doushi_shikaku'), ('ict4##imi_draw_win', '$or$100'),
            ('ict4##imi_draw_win', '$or$109'), ('ict4##imi_draw_win', '$or$111'),
            ('ict4##imi_draw_win', '$or$99'), ('ict4##imi_draw_win', 'dummy')])
        self.assertEqual(len(rep['replaced']), 9)


class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        # the dictionary accepted, ki_2's get_dict_obj/3 asks LAX for it
        self.assertEqual(stop, 'simpos: send lax##laxinf:get_lex_obj/3 (class class not loaded)')
        self.assertEqual(rep['where'][:4], ['ict4##ki_2 @421', 'ict4##ki_2 @168',
                                            'ict4##ki_2 @65', 'ict4##ki:goal/1 @4'])
        self.assertEqual(rep['stages'], ['menu', 'icotext', 'close', 'bun', 'dict'])


class Units(unittest.TestCase):
    def test_class_slot_is(self):
        # a class slot `X is Class` holds an instance of Class (TM-388
        # p.49 (3), PRINTED; kei_main.esp:36 `environment is list`)
        import kl0 as K
        m = live()
        for t in icotext.compile_packages()[0]:
            m.lib.add(t)
        co = m.lib.build('ict4##keitaiso_main')
        k = [e.name for e in co.class_slots].index('environment')
        v = m.slot_store(None, co, 'class')[k]
        self.assertIsInstance(K.deref(v), K.Instance)
        self.assertEqual(K.deref(v).cid, 'simpos##list')

    def test_head_struct_arith(self):
        # window_test.esp set_initial_list/5: `T1 = [superior(Oya),
        # size(W-200,200)]` with T1 bound compiles (the expression
        # evaluated first, as in a structure put)
        ts, rep = icotext.compile_packages()
        self.assertFalse([r for r in rep['refused'] if r[0] == 'ict4##bunkatu_window'])

    def test_font_name_without_type(self):
        # "font:kanji_16" names kanji_16.font (ki_window.esp:18, INFERENCE)
        import kl0 as K
        import mendels
        m = live()
        mendels.install_fonts(m)
        cls = K.ClassRef('simpos##font')
        f = K.Var()
        self.assertEqual(len(list(m.solve_send(cls, 'create', [K.Str('font:kanji_16'), f, cls]))), 1)
        self.assertEqual(K.deref(m.get_slot(K.deref(f), 'height')), 16)

    def test_add_icon(self):
        # utls.esp get_free_icon_id/3: an id taken once, the next one free
        import kl0 as K
        m = live()
        cls = K.ClassRef('simpos##window_subsystem')
        p = K.Str('user:x.icon')
        icon = K.Atom('icon')
        self.assertEqual(len(list(m.solve_send(cls, 'add_icon', [icon, p, 3, cls]))), 1)
        # the same file again under its own id succeeds and changes nothing
        # (GOG, 2026-12-10, window_subsystem.esp); an id taken by another
        # file still fails
        self.assertEqual(len(list(m.solve_send(cls, 'add_icon', [icon, p, 3, cls]))), 1)
        q = K.Str('user:y.icon')
        self.assertEqual(len(list(m.solve_send(cls, 'add_icon', [icon, q, 3, cls]))), 0)
        self.assertEqual(len(list(m.solve_send(cls, 'add_icon', [icon, p, 4, cls]))), 1)

    def test_close_takes_off(self):
        # with_icon close/1: the window off the screen (no icon drawn, OURS)
        import kl0 as K
        m = live()
        for t in icotext.compile_packages()[0]:
            m.lib.add(t)
        cls = K.ClassRef('ict4##keitaiso_super_window')
        w = K.Var()
        opts = K.Cons(K.Vec([K.Atom('size'), 300, 200]), K.NIL)
        for _ in m.solve_send(cls, 'create', [opts, w, cls]):
            break
        w = K.deref(w)
        self.assertEqual(len(list(m.solve_send(w, 'activate', [w]))), 1)
        self.assertEqual(K.deref(m.get_slot(w, 'active')), 1)
        self.assertEqual(len(list(m.solve_send(w, 'close', [w]))), 1)
        self.assertEqual((K.deref(m.get_slot(w, 'active')), K.deref(m.get_slot(w, 'pane'))), (0, 0))

if __name__ == '__main__':
    unittest.main()
