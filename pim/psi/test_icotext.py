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
its CLOSE puts it away; a click on the semantic window's icon (OURS
window_icon) shows it again, and the letters a, g, r typed to it draw
the held imi_sample.esp bun(1), bun(7) (the paper's Fig. 4.12) and
bun(18) (Fig. 4.6), checked against the held node labels and the
paper's prose; its menu's CLOSE puts it away; then the main window's 文入力 (bun) asks whether the
dictionary "source" (init_typ.dat, the archive's init_typ.esp) will do,
and "y" goes to LAX: `lax##laxinf get_lex_obj/3`, a class this archive
does not hold (its BUGS, 1994-01-11: ICOTEXT cannot run on PSI-II from
IFS alone; IFS has LAX in CESP and SAX in Prolog).  The stop is the
held route's end; the decision on LAX/SAX is open (readme).
Only ASCII fragments and counts are pinned (the archive's text is not in
the repository).

Injections, OBSERVED 2026-12-10 (python3 tools/inject_run.py
tools/injections/icotext.json; S = test_route; clear_unguarded runs
psi/test_gog_esp.py test_route too, and only that fails: GOG's route
times out):
  class_slot_is_not_instance  test_all_samples_draw, test_class_slot_is, S, test_semantic_samples
  struct_arith_refused        test_compile, test_head_struct_arith, S, test_semantic_samples
  font_name_no_default_type   test_font_name_without_type, S, test_semantic_samples
  add_icon_missing            test_add_icon, test_no_sentence_generated, S, test_semantic_samples
  popup_window_missing        S, test_semantic_samples
  close_not_deactivate        test_close_takes_off, test_icon_reopens, S, test_semantic_samples
  sorted_sequence_descending  test_sorted_sequence
  math_sin_sign               test_math
  copy_missing                test_all_samples_draw, test_copy_and_clear, S, test_semantic_samples
  filled_ellipse_missing      test_all_samples_draw, S, test_semantic_samples
  icon_not_reopening          test_icon_reopens, test_semantic_samples
  clear_unguarded             test_gog_esp test_route
  no_icon_shown               test_icon_reopens, S, test_semantic_samples
"""
import json
import os
import re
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


def paper():
    """the archive's doc/ipsj-nl-paper as text (read in memory)"""
    return icotext.text('doc/ipsj-nl-paper')


def held_nodes(n):
    """{id: label} of the held imi_sample.esp bun(N)'s node list"""
    t = icotext.text('src/imi_sample.esp')
    body = re.search(r'^bun\(%d,(.*?)\}\);' % n, t, re.M | re.S).group(1)
    return {int(i): w.strip("'") for i, w in re.findall(r'\{(\d+),([^,{}\[\]]+),(?:n|p|m|d|c|f|and)\b', body)}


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
        # 6 -> 3 (DESQ, 2026-12-26: espc puts a variable that no goal before
        # a built-in could bind as a new variable): bunkatu's
        # doushi_shikaku and imi_draw_win's $or$109 and $or$111 compile
        self.assertEqual(sorted((r[0], r[1][0]) for r in rep['refused']), [
            ('ict4##imi_draw_win', '$or$100'), ('ict4##imi_draw_win', '$or$99'),
            ('ict4##imi_draw_win', 'dummy')])
        self.assertEqual(len(rep['replaced']), 9)


class Session(unittest.TestCase):
    def test_route(self):
        stop, rep = session()
        # the dictionary accepted, ki_2's get_dict_obj/3 asks LAX for it
        self.assertEqual(stop, 'simpos: send lax##laxinf:get_lex_obj/3 (class class not loaded)')
        # (the same instructions: offsets moved 2026-12-19 by the LOCelm after
        # each class constant, espc.CLASS_LOC; with it off the old ones hold)
        self.assertEqual(rep['where'][:4], ['ict4##ki_2 @43b', 'ict4##ki_2 @16b',
                                            'ict4##ki_2 @65', 'ict4##ki:goal/1 @4'])
        self.assertEqual(rep['stages'], ['menu', 'icotext', 'close', 'imi', 'sample1', 'sample7',
                                         'sample18', 'imiclose', 'bun', 'dict'])

    def test_semantic_samples(self):
        # the semantic-structure window, opened from its icon, draws the
        # held imi_sample.esp bun/2 sentences typed as letters (imi_super.esp
        # send_command/3): a = bun(1), g = bun(7), r = bun(18)
        stop, rep = session()
        d = rep['drawn']
        self.assertEqual([(len(d[s]['nodes']), len(d[s]['arcs'])) for s in ('sample1', 'sample7', 'sample18')],
                         [(5, 5), (5, 6), (3, 2)])
        # each drawn node is a node of the held bun/2 (ids and labels)
        for s, n in (('sample1', 1), ('sample7', 7), ('sample18', 18)):
            held = held_nodes(n)
            for i, kind, label in d[s]['nodes']:
                if i < 1000:
                    self.assertEqual(held.get(i), label, (s, i))
        # Fig. 4.6 (paper ipsj-nl-paper §4.2.3, PRINTED prose): the meaning
        # of an adverbial particle joined to an Rpp is added to the Rpp
        # branch's label; こそ is given there as (強調).  bun(18), the
        # figure's sentence, draws 降る -> 延期する labelled 場合+<that>.
        m = re.search(r'こそ（(\S+?)）', paper())
        arcs = {(a, b): l for a, b, l in d['sample18']['arcs']}
        self.assertTrue(arcs[(2, 3)].split(',')[1].endswith('+' + m.group(1)))
        # Fig. 4.12 (§4.2.4): an Spp that has its own subject (られる 受身)
        # gets a subject node like a case element: bun(7), the figure's
        # sentence, draws an arc from 人 (1) to the Spp node (1001)
        self.assertIn([1, 1001], [a[:2] for a in d['sample7']['arcs']])
        self.assertIn([1001, 'n'], [n[:2] for n in d['sample7']['nodes']])

    def test_no_sentence_generated(self):
        # FINDING: output_term/2 (imi_main.esp) asks #ict_gen for the
        # sentence; the ict_gen kept is make_sentence.esp's (catalogued
        # after ict_gen92.esp), whose input is the X*Y form, not the
        # displayed {Kakari, Nodes, Attributes}: it fails, and output_term's
        # `; true` hides it.  The output window stays empty.
        stop, rep = session()
        self.assertEqual(rep['output'], [])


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

    def test_sorted_sequence(self):
        # TR-056 p8: elements kept in order; a repeated one kept (OURS);
        # a non-number refused by add/2 (OURS: no order given for it)
        import kl0 as K
        m = live()
        cls = K.ClassRef('simpos##sorted_sequence')
        s = K.Var()
        self.assertEqual(len(list(m.solve_send(cls, 'create', [s, cls]))), 1)
        s = K.deref(s)
        for x in (4, 1, 1002, 2, 1):
            self.assertEqual(len(list(m.solve_send(s, 'add', [x, s]))), 1)
        self.assertEqual(len(list(m.solve_send(s, 'add', [K.Atom('a'), s]))), 0)
        out = K.Var()
        list(m.solve_send(s, 'get_contents', [out, s]))
        self.assertEqual(icotext._items(out), [1, 1, 2, 4, 1002])

    def test_math(self):
        # mathematical_functions sqrt/3, sin/3, cos/3, atan/4 (imi_draw_win.esp
        # arrowheads and labels): floating-point answers
        import math
        import kl0 as K
        m = live()
        c = K.ClassRef('simpos##mathematical_functions')

        def f(sel, *a):
            r = K.Var()
            a = [K.Flt.of(x) if isinstance(x, float) else x for x in a]
            for _ in m.solve_send(c, sel, list(a) + [r, c]):
                return K.deref(r).value
        for x in (0.5, 2.0, 3.0, 7.0, -4.0):
            self.assertAlmostEqual(f('sin', x), math.sin(x), places=5)
            self.assertAlmostEqual(f('cos', x), math.cos(x), places=5)
        for x in (2, 100, 0.01):
            self.assertAlmostEqual(f('sqrt', x), math.sqrt(x), places=5)
        for y, x in ((1, 1), (3, 4), (1, 100), (100, 1), (5, 0), (-3, -4)):
            self.assertAlmostEqual(f('atan', y, x), math.atan2(y, x), places=5)

    def test_all_samples_draw(self):
        # every held bun/2 of imi_sample.esp (a-z) is drawn: imi_main
        # set_imi_data/2 leaves the drawing window's node_data holding it
        import kl0 as K
        m = live()
        icotext.install(m)
        im = K.ClassRef('ict4##imi_main')
        self.assertEqual(len(list(m.solve_send(im, 'create_w', [im]))), 1)
        s = K.ClassRef('ict4##imi_sample')
        win = K.deref(icotext.class_slots(m, 'ict4##imi_main')['draw_kaku_win'])
        counts = []
        for n in range(1, 27):
            d = K.Var()
            for _ in m.solve_send(s, 'sample', [n, d, s]):
                break           # bound only while the solution stands
            self.assertIsInstance(K.deref(d), K.Vec, n)
            m.set_slot(win, 'node_data', 0)
            for _ in m.solve_send(im, 'set_imi_data', [K.Cons(d, K.NIL), im]):
                break
            v = K.deref(m.get_slot(win, 'node_data'))
            self.assertIsInstance(v, K.Vec, n)
            counts.append(len(icotext._items(v.args[1])))
        self.assertEqual(len(counts), 26)

    def test_copy_and_clear(self):
        # as_graphics copy/9 (util_scroll.esp's order: Dst, Src, SX, SY, DX,
        # DY, W, H, copy): the source's drawings inside the rectangle,
        # moved; clear/1 forgets them
        import kl0 as K
        m = live()
        for t in icotext.compile_packages()[0]:
            m.lib.add(t)
        cls = K.ClassRef('ict4##scroll_win')
        ws = []
        for size in ((400, 400), (100, 100)):
            w = K.Var()
            opts = K.Cons(K.Vec([K.Atom('size'), size[0], size[1]]), K.NIL)
            for _ in m.solve_send(cls, 'create', [opts, w, cls]):
                break
            ws.append(K.deref(w))
        src, dst = ws
        for a in ([10, 10, 20, 20], [200, 210, 220, 230], [150, 150, 300, 300]):
            self.assertEqual(len(list(m.solve_send(src, 'draw_line', a + [1, K.Atom('solid'), K.Atom('set'), src]))), 1)
        self.assertEqual(len(list(m.solve_send(dst, 'copy', [src, 190, 200, 0, 0, 100, 100, K.Atom('copy'), dst]))), 1)
        self.assertEqual(icotext.term_text(m.get_slot(dst, 'drawings')), '[[line,10,10,30,30,1,set]]')
        self.assertEqual(len(list(m.solve_send(dst, 'clear', [dst]))), 1)
        self.assertEqual(icotext.term_text(m.get_slot(dst, 'drawings')), '[]')

    def test_icon_reopens(self):
        # with_icon close/1 shows an OURS icon; its selection shows the
        # window again and takes the icon off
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
        list(m.solve_send(w, 'activate', [w]))
        list(m.solve_send(w, 'close', [w]))
        i = K.deref(m.get_slot(w, 'icon_window'))
        self.assertEqual((K.deref(m.get_slot(w, 'active')), K.deref(m.get_slot(i, 'active'))), (0, 1))
        # selected with the mouse elsewhere (the window over it hidden: sme,
        # 2026-12-27) it stays; with the mouse on it, it opens
        for _ in m.solve_send(i, 'has_been_selected', [i]):
            break
        self.assertEqual((K.deref(m.get_slot(w, 'active')), K.deref(m.get_slot(i, 'active'))), (0, 1))
        c = K.ClassRef('simpos##coordinator')
        for s, d in (('mouse_x', 'x'), ('mouse_y', 'y')):
            m.set_slot(c, s, K.deref(m.get_slot(i, d)) + 2)
        for _ in m.solve_send(i, 'has_been_selected', [i]):
            break
        self.assertEqual((K.deref(m.get_slot(w, 'active')), K.deref(m.get_slot(i, 'active'))), (1, 0))


if __name__ == '__main__':
    unittest.main()
