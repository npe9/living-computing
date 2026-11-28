#!/usr/bin/env python3
"""MENDELS's bind-phase drives (psi/mendels_drive.py), pinned (2026-11-28).

The owner (2026-11-28): "quickcheck style drives to exercise the system
and figure out what we need to implement".  OURS: every action sequence
here is OURS input (mendels_drive.py's head); each starts where the
scripted run stops, the `create` menu open (mendels.TOP_PICKS).  Each pin
is a stop the drives found, kept so that a change that moves it shows
(psi/README.md "The create step's drives", the ranked list):

  - NET, the fixed net (an internal port p1, then a state s1, manual.j
    §5 :338-348): stops after its second action, the name of the port
    typed, at marker.esp read_marker/4's set_marker_size/4 on the graphic
    window (as_markers' marker methods past create_marker are not stood
    in; read from the source, read_marker/4 then polls read_sense/2);
  - EXTERN, an extern_port named p2: past extern.esp chk1/1's
    retrieve_item/3 (as_menu.esp, new here) and testname/2's `test$p2`
    (esp_reader.py, `$` in an atom, new here), to setting.esp max_other/3,
    refused by espc (`MaxOther = (Class!x, Class!y)`, a slot inside a
    structure);
  - GARNET, garnet twice then the first item of its menu: the directory
    stand-in has no delete/4 (path_name.esp delete_path_name/2 :116);
  - BAD_NAME, a state named `out?` (OURS name): the stand-in reader
    refuses `out?` loudly, where the held callers expect gett/2 to fail
    (bind_win.esp buffer/2's second clause, extern.esp testname/2): a
    decision, psi/README.md;
  - MOUSE, a click in the graphic pane then the or item: past
    mendel_win.esp read_window/2's get_mouse_dot_position/3 (:1119) on
    the window read/3 names, the system window mendel_pmacs, an inferior
    pmacs_window (pmacs_window.esp, new here), MENDELS waits in
    piping/2's read again.

StandIns tests retrieve_item/3 (as_menu.esp, new here) on the extern
port window's class directly: an atom id found, a string id found by its
characters with a new string, a missing id failing.

Seeded generated drives: the same seed gives the same actions
(random.Random); SEEDS pins two seeds' outcomes.  shrink() is pinned on a
three-action sequence whose first action does not matter.

Injections, OBSERVED: psi/README.md "The create step's drives".
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402
import mendels  # noqa: E402
import mendels_drive as D  # noqa: E402

MARKER = ('simpos: send mendel##graphic:set_marker_size/4 (not in the held classes; ancestors '
          'simpos##as_scroll simpos##as_graphics simpos##as_mouse_input simpos##as_inferior)')
EXTERN = [('popup', 0), ('type', 'p2')]
EXTERN_STOP = 'no method: class mendel##setting:max_other/3 is not in the class'
GARNET = [('bind', 'garnet'), ('bind', 'garnet'), ('popup', 0)]
GARNET_STOP = 'simpos: send simpos##directory:delete/4 (not in the stand-in)'
BAD_NAME = [('popup', 5), ('type', 'out?')]
BAD_NAME_STOP = "simpos: standard_io_buffer gett/2: reader: cannot read '?\\n' at 3"
MOUSE = [('graphic', 1047, 699), ('popup', 4)]
MOUSE_STOP = 'waits: mendel##mendel_window < mendel##piping'
# seed -> (signature, actions given before the stop), 8 actions each
SEEDS = {
    4: (MARKER, 8),
    15: (EXTERN_STOP, 6),
}


class Drives(unittest.TestCase):
    def test_net(self):
        sig, given, _psi = D.run(D.NET)
        self.assertEqual((sig, given), (MARKER, 2))

    def test_extern(self):
        self.assertEqual(D.run(EXTERN)[:2], (EXTERN_STOP, 2))

    def test_garnet(self):
        self.assertEqual(D.run(GARNET)[:2], (GARNET_STOP, 3))

    def test_bad_name(self):
        self.assertEqual(D.run(BAD_NAME)[:2], (BAD_NAME_STOP, 2))

    def test_mouse(self):
        self.assertEqual(D.run(MOUSE)[:2], (MOUSE_STOP, 2))

    def test_seeds(self):
        for seed, pin in sorted(SEEDS.items()):
            sig, given, _psi = D.run(D.generated(seed, 8))
            self.assertEqual((sig, given), pin, seed)

    def test_generated(self):
        a = D.generated(7, 8)
        self.assertEqual(a, D.generated(7, 8))
        self.assertNotEqual(a, D.generated(8, 8))
        for act in D.generated(1, 200):
            k = act[0]
            self.assertIn(k, ('top', 'bind', 'popup', 'type', 'graphic'))
            if k == 'top':
                self.assertIn(act[1], D.TOP_ITEMS)
            elif k == 'bind':
                self.assertIn(act[1], D.BIND_ITEMS)
            elif k == 'popup':
                self.assertTrue(0 <= act[1] < D.POPUP_ROWS)
            elif k == 'type':
                self.assertIn(act[1], D.NAMES)
            else:
                x0, y0, x1, y1 = D.GRAPHIC
                self.assertTrue(x0 <= act[1] < x1 and y0 <= act[2] < y1)

    def test_shrink(self):
        acts = [('bind', 'create')] + EXTERN
        self.assertEqual(D.shrink(acts), EXTERN)


class StandIns(unittest.TestCase):
    def test_retrieve_item(self):
        psi = mendels.PsiSide()
        m = psi.m
        m.reset()

        def s(text):
            x = K.Str('')
            x.text = text
            return x

        def item(label, value):
            return K.Vec([s(label), K.Atom('common'), value, K.Var()])

        items = K.Cons(item('Yes', K.Atom('yes')), K.Cons(item('pi!', s('pi!')), K.NIL))
        opts = K.Cons(K.Vec([K.Atom('items_list'), items]), K.NIL)
        (r,) = K.call_class_method(m, 'simpos##essential_scrolling_menu_with_superior_input_buffer',
                                   'create', [opts, K.Var()])
        menu = K.deref(r[1])

        def retrieve(key):
            regs = [key, K.Var(), menu]
            return [K.deref(K.deref(regs[1]).args[0]).text
                    for _ in m.solve_send(menu, 'retrieve_item', regs)]
        self.assertEqual(retrieve(K.Atom('yes')), ['Yes'])
        self.assertEqual(retrieve(s('pi!')), ['pi!'])       # a new string
        self.assertEqual(retrieve(K.Atom('no')), [])
        self.assertEqual(retrieve(s('pj!')), [])


if __name__ == '__main__':
    unittest.main()
