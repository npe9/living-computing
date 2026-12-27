#!/usr/bin/env python3
"""kl0.ESP_ROUTE (F6 eighteenth milestone, 2026-12-27; ref/psi3/README.md
"Eighteenth milestone"): directory retrieve/3, retrieve/4 and
standard_input_file end_of_input/1 as OURS stand-in ESP, against the Python
models they replace (kl0.py directory_retrieve, input_end; psi/simpos_files.py
input_end), which stay in the table for this comparison and for the harness
that changes the Python walk (psi/euod.py).

About 10 s.  No held file is needed beyond the tree psi/simpos_fs.py mounts.

Injections, OBSERVED 2026-12-27 (tools/inject_run.py tools/injections/esp_route.json):
  esp_no_table_file         a table file does not answer is_directory/1: test_both_routes
  esp_oldest_version        the oldest version wins: test_both_routes, test_versions
  esp_version_ignored       `.N' matches any version: test_both_routes, test_versions
  esp_system_first          the world's aliases not looked at: test_both_routes
  esp_first_directory_only  an alias's first directory only: test_both_routes
  esp_default_off           no default directory: test_both_routes
  esp_guard_off             kl0's guard refuses nothing: test_refusals
  esp_end_chars_only        end_of_input/1 by characters only: test_end_of_input
  esp_end_error_lost        one term too many left: test_end_of_input
  (9 of 9 caught)
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import esp_reader  # noqa: E402
import espc  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402
import table_file  # noqa: E402

D = K.ClassRef('simpos##directory')
DEEP = 'nested over 8 deep'


def lst(*xs):
    r = K.NIL
    for x in reversed(xs):
        r = K.Cons(x, r)
    return r


def alias(name, *dirs):
    return K.Cons(K.Str(name), lst(*(K.Str(d) for d in dirs)))


# the worlds: none; no alias; aliases; and three defaults
ALIASES = (('me', 'user:pmpsi'), ('two', '>nosuch', 'font:', 'me:'), ('loop', 'loop:'), ('loop2', 'loop:a'),
           ('user', '>sys>user'))
WORLDS = (('none', None), ('plain', ((), 0)), ('aliases', (ALIASES, 0)), ('default', (ALIASES, 'me')),
          ('path', (ALIASES, '>sys>user>pmpsi')), ('unknown', (ALIASES, 'zz')))
NAMES = ['', '>', ':', 'a', '>nosuch', 'me:', 'user:', 'font:', 'user:nosuch', '>sys>', '>sys>>user', '>sys>user>x.y.z',
         'user:a:b', '.', '..', '>.', '>..1', 'a.b.1', 'user:pmpsi>login.com', 'user:pmpsi', 'font:kanji_16.font',
         'loop:x', 'loop2:x', 'login.com', 'login.com.1', 'pmpsi>login.com', '>sys>user>pmpsi>login.com>x',
         'two:login.com', 'two:kanji_16.font', 'bad:x', '>sys>t>many.txt', '>sys>t>many.txt.1', '>sys>t>many.txt.3',
         '>sys>t>many.txt.10', '>sys>t>many.txt.4', '>sys>t>table', '>sys>t>table.x.1', '>sys>t>table>x']
NAMES += ['>sys>user>pmpsi>login.com' + v for v in ('.0', '.1', '.99', '.', '.1x', '.01')]


class Retrieve(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lib = K.load_six()
        for t in espc.standins():
            lib.add(t)
        ts, failed = espc.compile_text(table_file.SRC, 'simpos', path='table_file')
        assert not failed
        for t in ts:
            lib.add(t)
        cls.m = m = K.Machine(lib, max_steps=400000)
        cls.root = FS.mount(m)
        # a directory of versions out of order, and a table file (psi/table_file.py)
        sys_dir = m.fs_walk(cls.root, 'sys')
        d = K.make_instance(m, 'simpos##directory')
        ents = K.NIL
        for v in (3, 10, 1, 2):
            f = K.make_instance(m, 'simpos##binary_file')
            m.set_slot(f, 'version', v)
            m.set_slot(f, 'full_name', K.Str('>sys>t>many.txt.%d' % v))
            ents = K.Cons(K.Vec([K.Str('many.txt'), f]), ents)
        f = K.make_instance(m, 'simpos##table_file')
        m.set_slot(f, 'full_name', K.Str('>sys>t>table'))
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str('table'), f]), ents))
        m.set_slot(d, 'full_name', K.Str('>sys>t'))
        m.set_slot(sys_dir, 'entries', K.Cons(K.Vec([K.Str('t'), d]), m.get_slot(sys_dir, 'entries')))
        cls.paths = []
        cls.walk(cls.root, '')

    @classmethod
    def walk(cls, d, path):
        t = K.deref(cls.m.get_slot(d, 'entries'))
        while isinstance(t, K.Cons):
            e, t = K.deref(t.args[0]), K.deref(t.args[1])
            p, x = path + '>' + K.deref(e.args[0]).text, K.deref(e.args[1])
            cls.paths.append(p)
            if x.cid == 'simpos##directory':
                cls.walk(x, p)

    def tearDown(self):
        K.ESP_ROUTE[0] = True

    def ask(self, route, path, four):
        m = self.m
        K.ESP_ROUTE[0] = route
        o, f = K.Var(), K.Var()
        try:
            return [(K.deref(o).serial, K.deref(f).text if four else None)
                    for _ in m.solve_send(D, 'retrieve', [o, K.Str(path)] + ([f] if four else []) + [D])]
        except K.Refusal as e:
            return str(e)

    def world(self, spec):
        m = self.m
        p = m.get_slot(K.ClassRef(K.PROCESS), 'current')
        if spec is None:
            return
        if not isinstance(p, K.Instance):
            p = K.make_instance(m, 'simpos##boot_process')
            m.set_slot(K.ClassRef(K.PROCESS), 'current', p)
        w = K.make_instance(m, 'simpos##world')
        m.set_slot(w, 'aliases', lst(*(alias(*a) for a in spec[0])))
        m.set_slot(w, 'default', K.Str(spec[1]) if spec[1] else 0)
        m.set_slot(p, 'world', w)

    def test_both_routes(self):
        n, deep, found = 0, [], 0
        names = NAMES + self.paths + [p + '.1' for p in self.paths] + [p + 'x' for p in self.paths] + \
            ['user:' + p[len('>sys>user>'):] for p in self.paths if p.startswith('>sys>user>')]
        for world, spec in WORLDS:
            self.world(spec)
            for path in names:
                for four in (False, True):
                    py, esp = self.ask(False, path, four), self.ask(True, path, four)
                    n += 1
                    if DEEP in py:
                        # an alias defined by itself: the Python refuses, the
                        # ESP fails (OURS, the one declared difference)
                        self.assertEqual(esp, [], (world, path))
                        deep.append((world, path))
                    else:
                        self.assertEqual(esp, py, (world, path, four))
                        found += bool(py)
        self.assertEqual(sorted({p for _w, p in deep}), ['loop2:x', 'loop:x'])
        # both routes find something, and not everything
        self.assertGreater(found, 300)
        self.assertGreater(n - found, 300)

    def test_versions(self):
        self.world(None)
        self.assertEqual(self.ask(True, '>sys>t>many.txt', True)[0][1], '>sys>t>many.txt.10')
        self.assertEqual(self.ask(True, '>sys>t>many.txt.2', True)[0][1], '>sys>t>many.txt.2')

    def test_refusals(self):
        # the guard refuses what the Python model refused
        m = self.m
        for route in (True, False):
            K.ESP_ROUTE[0] = route
            with self.assertRaisesRegex(K.Refusal, 'unbound pathname'):
                list(m.solve_send(D, 'retrieve', [K.Var(), K.Var(), D]))
        m.set_slot(D, 'root', 0)
        try:
            for route in (True, False):
                self.assertIn('no file system is mounted', self.ask(route, '>sys', False))
        finally:
            m.set_slot(D, 'root', self.root)

    def reads(self, route, text, char, pool=False):
        """The answers of end_of_input/1 before each read of a stream of TEXT,
        by terms (gett/2) or by lines (getl/2); POOL: with an operator pool, a
        term that does not read makes gett/2 fail."""
        m = self.m
        K.ESP_ROUTE[0] = route
        f = K.make_instance(m, 'simpos##binary_file')
        s = K.Str('')
        s.set_codes(esp_reader.text_codes(K, text))
        m.set_slot(f, 'contents', s)
        i = K.make_instance(m, 'simpos##standard_input_file')
        m.set_slot(i, 'file', f)
        if pool:
            list(m.solve_send(i, 'get_parsing_operator', [K.Var(), i]))
        out = []
        for _ in range(6):
            out.append(bool(list(m.solve_send(i, 'end_of_input', [i]))))
            if not list(m.solve_send(i, 'getl' if char else 'gett', [K.Var(), i])):
                out.append('none')
                break
        return out

    def test_end_of_input(self):
        for text in ('', 'a.\n', 'a. b. c.\n', 'a.\n% the end\n', '\n\n'):
            for char in (False, True):
                self.assertEqual(self.reads(True, text, char), self.reads(False, text, char), (text, char))
        self.assertEqual(self.reads(True, 'a. b.\n', False), [False, False, True, 'none'])
        self.assertEqual(self.reads(True, 'a\nb\n', True), [False, False, True, 'none'])
        # a term that does not read is input not yet at its end
        for route in (True, False):
            self.assertEqual(self.reads(route, 'a. b c.\n', False, pool=True), [False, False, 'none'])


if __name__ == '__main__':
    unittest.main()
