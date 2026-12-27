#!/usr/bin/env python3
"""SME, the Structure-Mapping Engine (IFS No.32, ICOT 1992), on PIMOS and
SIMPOS together: the matching, KL1, on PIMOS; the tree editor, the result
browser and the menus, 41 ESP classes of the package user, on the PSI,
linked by the FEP's string I/O to user##st_dev.  OURS; the harness is
psi/app_link.py, its commands there.

    python3 psi/sme.py live SNAP --record psi/app_tapes/sme.json
    python3 psi/sme.py replay psi/app_tapes/sme.json

Archive: docs/nonlocal/ifs/solver-prover/pimos/sme.tar.Z, in memory only.
"""
import re
import sys

import app_link as A

HOME = '>sys>user>pmpsi'
FILES = HOME + '>sme.file'      # INSTALL 2 (1): "sme.file" under the home directory


def kl1_names():
    import ifs_sweep as X
    return sorted(re.sub(r'^sme/|\.kl1$', '', n) for n in X.archive(Sme.archive) if n.endswith('.kl1'))


class Sme(A.App):
    name = 'sme'
    package = 'user'            # s_top.kl1 go1/1 `create(string#"user##st_dev", ..)`
    # INSTALL 2 (2) "Make a package "sax"": b_tree.esp's own `use_package(sax)`
    packages = [(r'/b_tree\.esp$', 'sax')]
    archive = 'solver-prover/pimos/sme.tar.Z'
    esp = r'^sme/.*\.esp$'
    psi_dirs = [FILES]
    # util_scroll.esp's hidden 2000 x 2000 window is kept as its drawings, as
    # ICOTEXT's, the same file (as_graphics.esp keep_canvas)
    canvas = 'off'
    # OURS: sax_tree_drawer's slot `font` (a font's NAME) renamed.  Its heir
    # sax_tb_world is also a window, and our stand-in window keeps its font
    # OBJECT in a slot of that name (basic_window.esp; SIMPOS's own slot name is
    # not known): the program's set_font/2 then wrote over the name
    mends = {'sme/b_tree.esp': [
        (b'    font        := kanji_16,', b'    font_name   := kanji_16,'),
        (b':get_font_name(World, World!font);', b':get_font_name(World, World!font_name);'),
        (b'World!font, Font),\r\n    :graphic', b'World!font_name, Font),\r\n    :graphic'),
        (b'World!font, Font),\r\n    set_font', b'World!font_name, Font),\r\n    set_font'),
        (b'World!font:= FName', b'World!font_name:= FName'),
        (b'slot_value_list(World, [{Slot,Val}|SlotL]):-', b'slot_value_list(World, [{font,Val}|SlotL]):- !,'
         b'\r\n    Val = World!font_name, slot_value_list(World, SlotL);\r\n'
         b'slot_value_list(World, [{Slot,Val}|SlotL]):-')]}
    codes = (601, 201, 202, 203, 204, 205)

    @property
    def lines(self):
        return ['setenv task:package=work', 'compile([%s])' % ','.join('"%s"' % n for n in kl1_names()),
                'listener']

    @property
    def psi_files(self):
        return [('%s>%s.kl1' % (HOME, n), 'sme/%s.kl1' % n) for n in kl1_names()]

    def install(self, m):
        import kl0 as K
        # OURS scope switches of the shared stand-ins (their heads), for this run
        m.set_slot(K.ClassRef('simpos##standard_io_window'), 'font_options', K.Atom('on'))
        m.set_slot(K.ClassRef('simpos##standard_choice_window'), 'inferior_forms', K.Atom('on'))

    def actions(self):
        def menu(row, label, why):
            return at(95, 77 + 16 * row), None, label, why
        return [
            (['listener', 'top_sme:go.'], None, 'go', 'sme.doc:21'),
            menu(0, 'edit', 'sme.doc Top_Menu Edit'),
            menu(0, 'base', 'sme.doc (a) Base'),
            (at(100, 103), None, 'node', 'sme.doc (b)'),
        ]


def at(x, y, button='l'):
    return ['click', button, x, y]

APP = Sme()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
