#!/usr/bin/env python3
"""The spooler manipulator, what is printed to it, and the file
manipulator's pattern search (2026-12-26): psi/standin/
spooler_manipulator.esp, printer_spooler.esp, virtual_printer.esp,
psi/spooler.py, file_manipulator.esp; psi/readme/simpos_tools.md §1a.
OURS.

    python3 -I psi/test_spooler.py [--png DIR]

Injections: tools/injections/spooler.json.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402
import simpos_tools as S  # noqa: E402

COMMANDS = ['Direct', 'Spool', 'Test', 'Manipulate', 'Cancel', 'EXIT']
OPS = ['delete', 'parameters', 'print first', 'print earlier', 'print later', 'EXIT']
AT = (200, 120)
JOBS = [('one.txt', 'first'), ('two.txt', 'second\nline'), ('three.txt', 'third')]


class Script:
    def __init__(self):
        self.lines, self.at = S.menu('spooler'), (0, 0)

    def click(self, x, y):
        self.lines += ['click l %d %d' % (x, y), 'quiet']
        self.at = (x, y)
        return self

    def command(self, name):
        return self.click(AT[0] + 60, AT[1] + 43 + 16 * COMMANDS.index(name))

    def job(self, k):
        return self.click(AT[0] + 230, AT[1] + 43 + 16 * k)

    def popup(self, i):
        x, y = self.at
        return self.click(x + 40, y + 28 + 16 * i)

    def op(self, name):
        return self.popup(OPS.index(name))

    def choice(self, col, row):         # a choice window at (360, 280)
        return self.click(362 + 11 * col + 5, 305 + 14 * row)


def jobs_sent(m, jobs=JOBS):
    """JOBS printed as a program prints: a virtual_printer each"""
    for name, s in jobs:
        (r,) = K.call_class_method(m, 'simpos##virtual_printer', 'create', [K.Str(name), K.Var()])
        p = r[1]
        for ln in s.split('\n'):
            assert send(m, p, 'putl', K.Str(ln))
        assert send(m, p, 'close')
        assert not send(m, p, 'putl', K.Str('late'))     # closed: no more


def send(m, obj, sel, *args):
    m.reset()
    return any(True for _ in m.solve_send(obj, sel, list(args) + [obj]))


class Run:
    def __init__(self, script, jobs=JOBS, marks=None):
        # the jobs are sent before the machine starts: the disk alone keeps
        # them (the management file)
        sess, stop, self.frames = S.run(marks or [('end', script.lines)], lambda m: jobs_sent(m, jobs))
        self.m, self.stop = sess.m, str(stop)

    def files(self, path):
        root = self.m.get_slot(K.ClassRef('simpos##directory'), 'root')
        d = self.m.fs_lookup(root, path, 0)
        out, t = {}, K.deref(self.m.get_slot(d, 'entries')) if d is not None else K.NIL
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            f = K.deref(e.args[1])
            out['%s.%d' % (FS.text_of(K.deref(e.args[0]).codes()), self.m.get_slot(f, 'version'))] = \
                FS.text_of(K.deref(self.m.get_slot(f, 'contents')).codes()).rstrip('\n')
            t = K.deref(t.args[1])
        return out

    def queue(self):
        return self.files('>sys>spool')['management.file.1'].split('\n')

    def columns(self):
        P = self.m.get_slot(K.ClassRef('simpos##spooler_manipulator'), 'last')
        t, out = K.resolve(self.m.get_slot(P, 'columns')), []
        while isinstance(t, K.Cons):
            c, col = K.deref(t.args[0]), []
            while isinstance(c, K.Cons):
                col.append(FS.text_of(K.deref(K.deref(c.args[0]).args[0]).codes()))
                c = K.deref(c.args[1])
            out.append(col)
            t = K.deref(t.args[1])
        return out


class Spooler(unittest.TestCase):
    def test_panes(self):
        # IPSJ 36239 p7: the commands, the listing's form
        r = Run(Script())
        self.assertEqual(r.columns(), [
            ['Command', '  Direct', '* Spool', '  Test', '  Manipulate', '  Cancel', '  EXIT'],
            ['Listing', '0 : psi::one.txt.1', '1 : psi::two.txt.1', '2 : psi::three.txt.1']])
        self.assertEqual(r.queue(), ['mode spool', 'job_0.spool 1 0 one.txt', 'job_1.spool 1 0 two.txt',
                                     'job_2.spool 1 0 three.txt'])
        self.assertEqual(r.files('>sys>spool')['job_1.spool.1'], 'second\nline')

    def test_cancel(self):
        # the first job, the one being printed
        r = Run(Script().command('Cancel'))
        self.assertEqual(r.columns()[1], ['Listing', '0 : psi::two.txt.1', '1 : psi::three.txt.1'])
        self.assertNotIn('job_0.spool.1', r.files('>sys>spool'))
        self.assertEqual(r.files('>sys>printer'), {})

    def test_direct(self):
        # the jobs printed, then what comes prints at once
        r = Run(Script().command('Direct'))
        self.assertEqual(r.files('>sys>printer'), {'%s.1' % n: s for n, s in JOBS})
        self.assertEqual((r.queue(), r.columns()[0][1:3]), (['mode direct'], ['* Direct', '  Spool']))
        jobs_sent(r.m, [('four.txt', 'fourth')])
        self.assertEqual(r.files('>sys>printer')['four.txt.1'], 'fourth')
        self.assertEqual(r.queue(), ['mode direct'])
        # back to spool: it waits again
        r = Run(Script().command('Direct').command('Spool'))
        jobs_sent(r.m, [('four.txt', 'fourth')])
        self.assertEqual(r.queue(), ['mode spool', 'job_0.spool 1 0 four.txt'])

    def test_test_print(self):
        r = Run(Script().command('Test'))
        self.assertTrue(r.files('>sys>printer')['test_print.1'].startswith('TEST PRINT\n'))
        self.assertEqual(len(r.queue()), 4)

    def test_order(self):
        r = Run(Script().job(2).op('print first'))
        self.assertEqual([j.split()[-1] for j in r.queue()[1:]], ['three.txt', 'one.txt', 'two.txt'])
        r = Run(Script().job(1).op('print earlier').job(1).op('print later'))
        self.assertEqual([j.split()[-1] for j in r.queue()[1:]], ['two.txt', 'three.txt', 'one.txt'])

    def test_delete_by_manipulate(self):
        # Manipulate shows the jobs, then what to do with the one chosen
        r = Run(Script().command('Manipulate').popup(1).op('delete'))
        self.assertEqual([j.split()[-1] for j in r.queue()[1:]], ['one.txt', 'three.txt'])

    def test_parameters(self):
        # copies 2, left margin 4: two versions printed, each line moved
        s = Script().job(1).op('parameters').choice(16, 0).choice(16, 1).choice(3, 2)
        r = Run(s)
        self.assertEqual(r.queue()[2], 'job_1.spool 2 4 two.txt')
        r = Run(s.command('Direct'))
        page = '    second\n    line'
        self.assertEqual([r.files('>sys>printer').get('two.txt.%d' % v) for v in (1, 2, 3)], [page, page, None])

    def test_exit(self):
        self.assertIn('has ended', Run(Script().command('EXIT')).stop)


class PatternSearch(unittest.TestCase):
    TEXT = 'alpha beta\ngamma\nbeta alpha\nalphabet'

    def lines(self, pattern):
        def prepare(m):
            S.place(m, FS.ME, 'A.TXT', self.TEXT)
        rows = ['A.TXT.1'] + [r for r in S.HOME_ROWS if r[0].islower() and r != 'chal>']
        plan = [('open', S.menu('file')), ('search', S.popup('A.TXT.1', rows, 'pattern search', pattern, x=155))]
        sess, _stop, _frames = S.run(plan, prepare)
        F = sess.m.get_slot(K.ClassRef('simpos##file_manipulator'), 'last')
        return S.pane_history(sess.m, sess.m.get_slot(F, 'text'))

    def test_string(self):
        self.assertEqual(self.lines('alpha'), ['A.TXT.1 Pattern > alpha', '1 : alpha beta', '3 : beta alpha',
                                               '4 : alphabet', 'Found : 3'])

    def test_wildcard(self):
        self.assertEqual(self.lines('alpha*beta'), ['A.TXT.1 Pattern > alpha*beta', '1 : alpha beta', 'Found : 1'])

    def test_none(self):
        self.assertEqual(self.lines('a.pha'), ['A.TXT.1 Pattern > a.pha', 'Found : 0'])


def shots(out):
    import tutorial
    s, marks, last = Script(), [], [0]

    def mark(name):
        marks.append((name, s.lines[last[0]:]))
        last[0] = len(s.lines)
    mark('1_listing')
    s.job(1)
    mark('2_job')
    s.op('parameters')
    mark('3_parameters')
    r = Run(s, marks=marks)
    for k, rows in r.frames.items():
        tutorial.png(rows, os.path.join(out, 'simpos_spooler_%s.png' % k))


if __name__ == '__main__':
    if '--png' in sys.argv:
        shots(sys.argv[sys.argv.index('--png') + 1])
    else:
        unittest.main()
