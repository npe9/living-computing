#!/usr/bin/env python3
"""The Librarian with its 5.0 menus, packages and environments
(2026-12-26): psi/standin/librarian_menus.esp, librarian_package.esp,
librarian_delete.esp, psi/librarian50.py, psi/readme/simpos_tools.md
§2b.  OURS.

    python3 -I psi/test_librarian_menus.py [--png DIR]

Each case places psi/tutorial/librarian.init (IPSJ 118681 Fig. 2's text,
completed) and small class files in `me:`, starts the Librarian from the
system menu and clicks its items; it reads the text window, the library
and the disk.

Injections: tools/injections/librarian_menus.json.
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402
import simpos_tools as S  # noqa: E402
import tutorial  # noqa: E402

with open(os.path.join(HERE, 'tutorial', 'librarian.init')) as _f:
    INIT = _f.read()
RULE = '- - - - - - - -'
FILES = {
    'shapes.esp': 'class shape has\n:area(_, 0);\nend.\n'
                  'class circle has\n% not #ghost\nnature shape;\n:two(_, X) :- :one(#unit, X);\nend.\n',
    'unit.esp': 'class unit has\n:one(_, 1);\nend.\n',
    'all.com': '[make_environment(geo_env,[simpos]), save_environment(geo_env),\n'
               ' make_package(geo,geo_env), use_package(geo),\n'
               ' fxds(["me:unit.esp","me:shapes.esp"]), save_package(geo), save_all_classes].\n',
}
TOP = ['Set up', 'Check', 'Catalogue', 'Save', 'Load', 'Delete', 'Package', 'Execute', 'Utility',
       'ESP tool', '[Close]']
SUB = {
    'Set up': ['Set up', 'Save state', 'Check menu item', ' [Exit]'],
    'Delete': ['Delete', 'Abolish', 'Forget', 'Delete resource', ' [Exit]'],
    'Package': ['Set default package', 'Define package', 'Define environment', '----', 'Delete package',
                'Delete environment', '----', 'Retrieve', '----', 'Other command', '----', ' [Exit]'],
    'Other command': ['Load package template', 'Load one package', 'Save package template',
                      'Save environment', 'Define public class', ' [Exit]'],
    'Utility': ['Compile', 'Uncompile', 'Print', 'Info', 'Classes', 'Predicates', 'Save changed classes',
                ' [Exit]'],
    'ESP tool': ['Superclasses', 'Referred classes', ' [Exit]'],
}
EXIT = ' [Exit]'


class Script:
    """the clicks and typed lines, the mouse followed (a pop-up opens at
    it, psi/simpos_tools.py popup)"""

    def __init__(self):
        self.lines, self.at = S.menu('librarian'), (0, 0)

    def click(self, x, y):
        self.lines += ['click l %d %d' % (x, y), 'quiet']
        self.at = (x, y)

    def type(self, *answers):
        for a in answers:
            self.lines += [('text', a)] * bool(a) + ['key enter', 'quiet']
        return self

    def pick(self, items, item):
        self.click(tutorial.MENU_ITEM0[0], tutorial.MENU_ITEM0[1] + tutorial.ROW * items.index(item))

    def do(self, *path, typed=()):
        """PATH clicked from the top menu, the answers typed, the
        submenus left"""
        items = TOP
        for p in path:
            self.pick(items, p)
            items = SUB.get(p, items)
        self.type(*typed)
        return self

    def leave(self, *menus):
        for n in menus:
            self.pick(SUB[n], EXIT)
        return self

    def popup(self, i):
        x, y = self.at
        self.click(x + 40, y + 28 + 16 * i)
        return self


def drive(script, init=INIT, files=FILES, marks=None):
    def prepare(m):
        for n, t in files.items():
            S.place(m, FS.ME, n, t.rstrip('\n'))
        if init is not None:
            S.place(m, FS.ME, 'librarian.init', init.rstrip('\n'))
    sess, stop, frames = S.run([('end', script.lines)] if marks is None else marks, prepare)
    return Run(sess, stop, frames)


class Run:
    def __init__(self, sess, stop, frames):
        # a refusal ends the run: say so in every failure
        self.why = str(stop)
        self.m, self.stop, self.frames = sess.m, str(stop), frames
        # a line typed after a question joined to it
        self.text = []
        for t in S.librarian_history(self.m):
            if self.text and self.text[-1].endswith(('>', '>[geo]', '>[user]', '>[simpos]')) \
                    and self.text[-1].count(' Name>') == 1 and re.search(r'>(\[\w+\])?$', self.text[-1]) \
                    and t != RULE:
                self.text[-1] += t
            else:
                self.text.append(t)

    def slot(self, cls, name):
        return self.m.get_slot(K.ClassRef('simpos##' + cls), name)

    def title(self):
        return FS.text_of(K.deref(self.m.get_slot(
            self.m.get_slot(self.slot('librarian', 'last'), 'text'), 'title')).codes())

    def files(self, path):
        d = self.m.fs_lookup(self.slot('directory', 'root'), path, 0)
        out, t = {}, K.deref(self.m.get_slot(d, 'entries')) if d is not None else K.NIL
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            f = K.deref(e.args[1])
            n = FS.text_of(K.deref(e.args[0]).codes())
            if f.cid == 'simpos##binary_file':
                out['%s.%d' % (n, self.m.get_slot(f, 'version'))] = \
                    FS.text_of(K.deref(self.m.get_slot(f, 'contents')).codes()).rstrip('\n')
            t = K.deref(t.args[1])
        return out


def catalogued():
    s = Script()
    return s.do('Catalogue', typed=['unit,shapes'])


class LibrarianMenus(unittest.TestCase):
    maxDiff = None

    def has(self, run, *lines):
        """LINES stand together in the text window"""
        n = len(lines)
        self.assertTrue(any(run.text[i:i + n] == list(lines) for i in range(len(run.text))),
                        '%r not in %s' % (lines, '\n'.join(run.text + [run.why])))

    def test_without_the_file_the_old_menu(self):
        r = drive(Script(), init=None)
        self.assertEqual(r.title(), '<< Librarian Text >>')

    def test_menu_is_the_figures(self):
        # Fig. 1's title and items, and Check menu item's list
        r = drive(Script().do('Set up', 'Check menu item').leave('Set up'))
        # `----` is not an item
        self.assertEqual(drive(Script().do('Package', '----')).text, [])
        self.assertRegex(r.title(), r'^librarian \d+ \( default: user \)$')
        tops = [t.split(' : ')[0] for t in r.text if not t.startswith('    ') and ' : ' in t]
        self.assertEqual(tops, TOP)
        self.has(r, 'Delete : delete_menu', '    Delete : delete', '    Abolish : abolish',
                 '    Forget : forget', '    Delete resource : delete_resource')

    def test_catalogue_and_check(self):
        r = drive(catalogued().do('Check', typed=['circle']))
        self.has(r, 'File Name>unit,shapes', 'Catalogging ">sys>user>pmpsi>unit.esp.1"...', '   unit',
                 'Catalogging ">sys>user>pmpsi>shapes.esp.1"...', '   shape', '   circle', RULE,
                 'Class Name>circle', 'circle', 'source   present')
        self.assertIn('user##circle', r.m.lib.templates)

    def test_catalogue_wildcard(self):
        r = drive(Script().do('Catalogue', typed=['sh*.esp']))
        self.has(r, 'File Name>sh*.esp', 'Catalogging ">sys>user>pmpsi>shapes.esp.1"...')
        self.assertNotIn('user##unit', r.m.lib.templates)
        r = drive(Script().do('Catalogue', typed=['nofile']))
        self.has(r, 'File me:nofile.esp not found.', RULE)

    def test_class_name_popup(self):
        # an empty answer: the pop-up; `circle` marked, ALL BUT SELECTED:
        # the two others are saved
        s = catalogued().do('Save', typed=[''])
        s.popup(4).popup(2)
        r = drive(s)
        # (the answer was empty, so the next line is joined to the question)
        self.has(r, 'Class Name>Saving user##shape...', ' end.', 'Saving user##unit...', ' end.', RULE)
        self.assertEqual(sorted(r.files('>sys>library>user>template')), ['shape.template.1', 'unit.template.1'])
        # DO IT with `circle` marked, then `unit` marked and unmarked
        s = catalogued().do('Save', typed=[''])
        s.popup(4).popup(6).popup(6).popup(0)
        self.assertEqual(sorted(drive(s).files('>sys>library>user>template')), ['circle.template.1'])

    def test_abolish_forget_delete(self):
        s = catalogued().do('Delete', 'Abolish', typed=['circle'])
        s.pick(SUB['Delete'], 'Forget')
        s.type('unit')
        s.pick(SUB['Delete'], 'Delete')
        s.type('shape')
        r = drive(s.leave('Delete').do('Check', typed=['circle']))
        self.has(r, 'Class Name>circle', 'Abolishing circle...', ' end.', RULE, 'Class Name>unit',
                 'Forgetting unit...', ' end.', RULE)
        # the abolished class is catalogued still, with no object
        i = r.text.index('Class Name>circle', r.text.index('Deleting shape...'))
        self.assertEqual(r.text[i + 1:i + 3] + r.text[i + 6:i + 7],
                         ['circle', 'source   present', 'object   none'])
        cat, lib = set(r.m.catalogue), {c for c in r.m.lib.templates if c.startswith('user##')}
        self.assertEqual((cat, lib), ({'user##circle'}, {'user##unit'}))

    def test_delete_resource(self):
        s = catalogued().do('Save', typed=['circle,unit']).do('Delete', 'Delete resource', typed=['circle'])
        s.pick(SUB['Delete'], 'Delete resource')
        s.type('circle')
        r = drive(s.leave('Delete'))
        self.assertEqual(sorted(r.files('>sys>library>user>template')), ['unit.template.1'])
        self.has(r, 'Class circle template file not found ')

    def test_packages(self):
        s = Script().do('Package', 'Define environment', typed=['geo_env', 'simpos'])
        for item, typed in (('Define package', ['geo', 'geo_env']), ('Define package', ['geo']),
                            ('Define package', ['other', 'none_env']), ('Set default package', ['nowhere']),
                            ('Set default package', ['geo']), ('Retrieve', ['g*'])):
            s.pick(SUB['Package'], item)
            s.type(*typed)
        r = drive(s.leave('Package').do('Catalogue', typed=['unit']))
        self.has(r, 'Environment Name>geo_env', 'Package Name>simpos', 'Environment geo_env defined.', RULE,
                 'Package Name>geo', 'Environment Name>[simpos]geo_env', 'Package geo defined.', RULE,
                 'Package Name>geo', 'Package geo already exists', RULE,
                 'Package Name>other', 'Environment Name>[simpos]none_env',
                 'Environment none_env does not exist.', RULE,
                 'Package Name>[user]nowhere', 'Package nowhere does not exist.', RULE,
                 'Package Name>[user]geo', RULE,
                 'Package Name>g*', 'geo ( environment: geo_env ) 0 classes', 'geo_env = simpos', RULE)
        self.assertRegex(r.title(), r'\( default: geo \)$')
        self.assertIn('geo##unit', r.m.lib.templates)

    def test_delete_package(self):
        # a package with classes asks Really?: STOP keeps it, ERASE does not
        s = Script().do('Package', 'Define environment', typed=['e', 'simpos'])
        s.pick(SUB['Package'], 'Define package')
        s.type('geo', 'e')
        s.pick(SUB['Package'], 'Set default package')
        s.type('geo')
        s.leave('Package').do('Catalogue', typed=['unit']).do('Package', 'Delete package', typed=['geo'])
        s.pick(SUB['Package'], 'Set default package')
        s.type('user')
        s.pick(SUB['Package'], 'Delete environment')
        s.type('e')
        s.pick(SUB['Package'], 'Delete package')
        s.type('geo')
        s.popup(1)
        kept = list(s.lines)
        r = drive(s)
        self.has(r, 'Package geo is the default package.', RULE)
        self.has(r, 'Environment e is used by a package.', RULE)
        self.assertIn('geo##unit', r.m.lib.templates)
        s.lines = kept
        s.pick(SUB['Package'], 'Delete package')
        s.type('geo')
        s.popup(0)
        s.pick(SUB['Package'], 'Delete environment')
        s.type('e')
        r = drive(s)
        self.has(r, 'Package geo deleted.', RULE, 'Environment Name>e', 'Environment e deleted.')
        self.assertNotIn('geo##unit', r.m.lib.templates)

    def test_command_file(self):
        # the items of gog-esp's cgscmp.com, on two small files
        r = drive(Script().do('Execute', typed=['fxd("me:all.com").']))
        self.has(r, 'Command>', 'fxd("me:all.com").', 'Catalogging ">sys>user>pmpsi>unit.esp.1"...')
        self.assertEqual(r.files('>sys>library'), {'geo_env.env.1': 'environment(geo_env,[simpos]).'})
        self.assertEqual(sorted(r.files('>sys>library>geo>template')),
                         ['circle.template.1', 'shape.template.1', 'unit.template.1'])
        ptf = r.files('>sys>library>geo')['geo.ptf.1']
        self.assertTrue(ptf.startswith('package_template(geo,geo_env,[]).\nclass unit has'), ptf)

    def test_package_template(self):
        # saved by the command file, loaded over itself: the error window
        # of TM-785 p3, Erase..., Really? ERASE; and by LOAD ALL
        s = Script().do('Execute', typed=['fxd("me:all.com").'])
        s.do('Package', 'Set default package', typed=['user'])
        s.pick(SUB['Package'], 'Other command')
        s.pick(SUB['Other command'], 'Load package template')
        s.type('>sys>library>geo')
        s.popup(0)                      # LOAD ALL
        stop = list(s.lines)
        at = s.at
        s.popup(0).popup(0)             # Erase existing package..., ERASE
        r = drive(s)
        self.has(r, 'Directory Name>>sys>library>geo', 'Loading package geo...', ' end.', RULE)
        self.assertEqual(r.m.catalogue['geo##unit']['loaded_from'], '>sys>library>geo>geo.ptf.1')
        self.assertIn('geo##circle', r.m.lib.templates)
        self.assertEqual(r.m.lib.packages['geo']['attrs']['environment'], 'geo_env')
        # Return to librarian top level: left as it is
        s.lines, s.at = stop, at
        r = drive(s.popup(2))
        self.assertNotIn('Loading package geo...', r.text)
        self.assertNotIn('loaded_from', r.m.catalogue['geo##unit'])

    def test_public_class(self):
        # a class of package `base` seen from `app` through its environment
        # once it is public (librarian.md §1.4)
        def go(public):
            s = Script().do('Package', 'Define package', typed=['base', ''])
            for item, typed in (('Set default package', ['base']),):
                s.pick(SUB['Package'], item)
                s.type(*typed)
            s.leave('Package').do('Catalogue', typed=['unit,shapes']).do('Package', 'Define environment',
                                                                 typed=['ae', 'simpos,base'])
            s.pick(SUB['Package'], 'Define package')
            s.type('app', 'ae')
            s.pick(SUB['Package'], 'Other command')
            s.pick(SUB['Other command'], 'Define public class')
            s.type(public)
            s.leave('Other command')
            s.pick(SUB['Package'], 'Set default package')
            s.type('app')
            s.leave('Package').do('Catalogue', typed=['shapes']).do('ESP tool', 'Referred classes',
                                                                   typed=['circle'])
            s.pick(SUB['ESP tool'], 'Superclasses')
            s.type('circle')
            return drive(s)
        r = go('base##unit')
        self.has(r, 'Class base##unit is public.', RULE)
        self.has(r, 'Class Name>circle', 'app##circle', '    base##unit', RULE,
                 'Class Name>circle', 'app##circle', '    app##shape', RULE)
        m = r.m
        self.assertTrue(any(True for _ in K.call_class_method(m, 'app##circle', 'two', [1])))
        # another class public: `unit` is not seen
        self.has(go('base##shape'), 'Class Name>circle', 'app##circle', '    simpos##unit', RULE)

    def test_state(self):
        # Save state keeps the default package, and Set up reads it back
        s = Script().do('Package', 'Define package', typed=['geo', ''])
        s.pick(SUB['Package'], 'Set default package')
        s.type('geo')
        s.leave('Package').do('Set up', 'Save state').leave('Set up')
        s.do('Package', 'Set default package', typed=['user']).leave('Package')
        r = drive(s)
        self.assertIn('Saved >sys>user>pmpsi>librarian.init.2', r.text)
        self.assertTrue(r.files(FS.ME)['librarian.init.2'].endswith('].\ndefault_package := geo.'))
        self.assertRegex(r.title(), r'default: user')
        s.do('Set up', 'Set up')
        self.assertRegex(drive(s).title(), r'default: geo')

    def test_edited_menu(self):
        # the user's own menu (IPSJ 118681 §4): two items, one a command
        # nobody defined
        init = 'menu_list := [("Kurasu", check), ("X", no_such), ("End", close)].'
        s = Script()
        s.pick([0, 1, 2], 1)
        r = drive(s, init=init)
        self.has(r, 'Command no_such is not defined.', RULE)
        s.pick([0, 1, 2], 2)
        r = drive(s, init=init)
        self.assertEqual(r.m.get_slot(r.slot('librarian_menus', 'last'), 'closed'), 1)
        self.assertIn('has ended', r.stop)

    def test_utility(self):
        s = catalogued().do('Utility', 'Compile', typed=['unit'])
        s.pick(SUB['Utility'], 'Predicates')
        s.type('unit')
        s.pick(SUB['Utility'], 'Save changed classes')
        s.pick(SUB['Utility'], 'Save changed classes')
        s.pick(SUB['Utility'], 'Print')
        s.type('unit')
        r = drive(s)
        self.has(r, 'Class Name>unit', 'Printed.', RULE)
        self.assertTrue(r.files('>sys>spool')['job_0.spool.1'].startswith('class unit has'))
        self.has(r, 'Class Name>unit', 'Compiling unit ...', 'Compiled unit.', RULE,
                 'Class Name>unit', 'PREDICATE', 'class:', '   one/2', 'instance:', 'local:', RULE)
        self.assertEqual(sum(t.startswith('Saving') for t in r.text), 3)
        self.assertEqual(len(r.files('>sys>library>user>template')), 3)


def shots(out):
    """the committed screens (docs/simpos/screens/simpos_librarian50_*.png)"""
    s, marks, last = catalogued(), [], [0]

    def mark(name):
        marks.append((name, s.lines[last[0]:]))
        last[0] = len(s.lines)
    mark('1_catalogue')
    s.do('Set up')
    mark('2_set_up_menu')
    s.leave('Set up').do('Package')
    mark('3_package')
    s.pick(SUB['Package'], 'Retrieve')
    s.type('*')
    s.leave('Package').do('Save', typed=[''])
    s.popup(4)
    mark('4_class_name')
    s.popup(0).do('ESP tool', 'Superclasses', typed=['circle'])
    mark('5_superclasses')
    r = drive(s, marks=marks)
    for k, rows in r.frames.items():
        tutorial.png(rows, os.path.join(out, 'simpos_librarian50_%s.png' % k))


if __name__ == '__main__':
    if '--png' in sys.argv:
        shots(sys.argv[sys.argv.index('--png') + 1])
    else:
        unittest.main()
