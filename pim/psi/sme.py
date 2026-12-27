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
    screens = dict(target_done='sme_1_target.png', target_window='sme_2_trees.png', gmaps1='sme_3_gmaps.png')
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
        m.set_slot(K.ClassRef('simpos##standard_io_window'), 'early_text', K.Atom('on'))
        m.set_slot(K.ClassRef('simpos##standard_choice_window'), 'inferior_forms', K.Atom('on'))
        m.set_slot(K.ClassRef('simpos##coordinator'), 'leaving', K.Atom('on'))

    def actions(self):
        def menu(row, label, why):
            return at(95, 77 + 16 * row), None, label, why

        def bar(x, label, why):
            return at(x, 732), None, label, why
        out = [(['listener', 'top_sme:go.'], None, 'go', 'sme.doc:21'), menu(0, 'edit', 'sme.doc Top_Menu Edit')]
        for row, (name, trees) in enumerate((('base', BASE), ('target', TARGET))):
            out += [menu(row, name, 'sme.doc (a)')]
            for page, tree in enumerate(trees):
                if page:
                    out.append(bar(220, '%s_page_%d' % (name, page), 'sme.doc (c)'))
                out += filled(tree, name, page)
            out += [bar(340, name + '_done', 'sme.doc (c)'), at_any(name + '_done_ok'),
                    bar(437, name + '_save', 'sme.doc (c)'), at_any(name + '_save_ok'),
                    bar(790, name + '_exit', 'sme.doc (c)')]
        mouse = [95, 109]

        def pop(row, label, why):
            # the browser's temporary menus, each with its corner at the mouse
            mouse[:] = mouse[0] + 30, mouse[1] + 12 + 18 * row
            return at(*mouse), None, label, 'sme.doc (3) ' + why
        def scrolled(name, y, row):
            # スクロール of a description window, a direction of the menu that
            # comes at the mouse, then 終了
            return [(at(902, y), None, name + '_scroll', 'sme.doc (3) [1] (1)'),
                    (at(932, y + 12 + 18 * row), None, name + '_right', 'sme.doc (3) [1] (1)'),
                    (at(995, y), None, name + '_close', 'sme.doc (3) [1] (1)')]

        out += [menu(2, 'save', 'sme.doc (a) save'),
                (['keys', 'sme.file>flow.sme'], None, 'save_name', 'sme.doc (a) save'),
                (['move', 700, 700], None, 'save_seen', 'TM-125 p6-7'),
                menu(5, 'edit_exit', 'sme.doc (a) Exit'), menu(1, 'sme', 'sme.doc SME'),
                (at(150, 121), None, 'file', 'sme.doc SME'),
                (at(95, 109), A.waits_in('user##start'), 'browser', 'sme.doc Browser'),
                pop(0, 'results', '[1] (1)'), pop(0, 'result1', '[1] (1)'), pop(0, 'root1', '[1] (1)'),
                pop(0, 'base_window', '[1] (1)')]
        out += scrolled('base', 114, 3)
        mouse[:] = 995, 114
        out += [pop(1, 'target_window', '[1] (1)')] + scrolled('target', 514, 3)
        mouse[:] = 995, 514
        out += [pop(2, 'trees_exit', '[1] (1)'), pop(1, 'roots_exit', '[1] (1)'), pop(1, 'results_exit', '[1] (1)'),
                pop(1, 'gmaps', '[1]'), pop(0, 'gmap1', '[1]'), 
                (at(1210, 677), None, 'gmaps1', 'sme.doc (3) [1]'),
                # with one Gmap in the set, chiku_con.kl1 writes its inference
                # as {1,[..]}; put_inference_data/2 (sme_browse.esp) has
                # clauses for a list only and fails: the menu comes again
                (at(1210, 707), None, 'gmaps_exit', 'sme.doc (3) [1]'),
                (at(1210, 737), None, 'gmap_exit', 'sme.doc (3) [1]'),
                (at(1110, 785), None, 'browser_exit', 'sme.doc (3) [1]'),
                menu(5, 'exit', 'sme.doc EXIT')]
        return out


# The example the session enters: OURS (the archive holds no `.sme` file).  It
# is the water flow / heat flow pair of B. Falkenhainer, K. Forbus and
# D. Gentner, "The Structure-Mapping Engine: Algorithm and Examples", 1989,
# which the program implements: (name, nature, children).
def entity(name):
    return name, 'entity', []


def more(function, a, b):
    return 'greater', 'relation', [(function, 'function', [entity(a)]), (function, 'function', [entity(b)])]


BASE = [('cause', 'relation', [more('pressure', 'beaker', 'vial'),
                               ('flow', 'relation', [entity(n) for n in ('beaker', 'vial', 'water', 'pipe')])])]
TARGET = [more('temperature', 'coffee', 'ice'),
          ('flow', 'relation', [entity(n) for n in ('coffee', 'ice', 'heat', 'bar')])]

NATURE = {'relation': 218, 'function': 360, 'entity': 490, 'attribute': 620}


def filled(tree, name, page):
    """the clicks and keys that enter TREE: each node clicked and its predicate
    sheet filled in (sme.doc (b) [1]), the parent first.  The place of a node is
    sm_mg1.esp's write_child/3: a column 290 dots right of its parent, a row of
    37 dots for each node of the trees above it"""
    known, out = {(): 0}, []            # path -> how many children it has so far

    def size(path):
        return 1 + sum(size(path + (k,)) for k in range(known[path]))

    def place(path):
        x, y = 100, 103
        for d, k in enumerate(path):
            x, y = x + 290, y + 37 * sum(size(path[:d] + (i,)) for i in range(k))
        return x, y

    def enter(path, node):
        word, nature, kids = node
        label = '%s_%d_%s' % (name, page, ''.join(map(str, path)) or 'top')

        def step(event, what):
            out.append((event, None, '%s_%s' % (label, what), 'sme.doc (b)'))
        step(at(*place(path)), 'node')
        step(at(135, 134), 'field')
        step(['keys', word], word)
        if kids:
            step(at(208 + 32 * len(kids), 170), 'children')
        if nature != 'function':
            step(at(NATURE[nature], 188), nature)
        step(at(148, 224), 'do_it')
        known[path] = len(kids)
        for k in range(len(kids)):
            known[path + (k,)] = 0
        for k, kid in enumerate(kids):
            enter(path + (k,), kid)
    enter((), tree)
    return out


def at_any(label):
    """a click outside every sheet, which takes a message window away"""
    return at(1100, 600), None, label, 'sme.doc (c)'


def at(x, y, button='l'):
    return ['click', button, x, y]

APP = Sme()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
