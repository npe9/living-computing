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


def idle(n):
    """N quiet moments in which nothing happens"""
    return ['quiet'] * n


def printing(name, *lines):
    """a program printing LINES as the job NAME, typed in the debugger"""
    return S.menu('debugger') + [('text', ':create(#virtual_printer,"%s",P),%s,:close(P).' % (
        name, ','.join(':putl(P,"%s")' % ln for ln in lines))), 'key enter', 'quiet']


def jobs_left(m, jobs=JOBS, mode='spool', copies=1):
    """JOBS as a shut down leaves them: on the disk alone, the management
    file and a spool file each (IPSJ 114017 p1: they are not lost)"""
    S.place(m, '>sys>spool', 'management.file', '\n'.join(
        ['mode ' + mode] + ['job_%d.spool %d 0 %s' % (i, copies, n) for i, (n, _) in enumerate(jobs)]))
    for i, (_, s) in enumerate(jobs):
        S.place(m, '>sys>spool', 'job_%d.spool' % i, s)


class Run:
    def __init__(self, script=None, jobs=JOBS, marks=None, online=False, disk=None, **left):
        """the jobs are left on the disk before the machine starts.  ONLINE
        False: the printer has the first job's page and does not finish it,
        so the queue stands still under the mouse"""
        import spooler

        def prepare(m):
            if jobs:
                jobs_left(m, jobs, **left)
            for n, s in (disk or {}).items():       # another run's >sys>spool
                S.place(m, '>sys>spool', n.rsplit('.', 1)[0], s)
            spooler.device(m).online = online
        sess, stop, self.frames = S.run(marks or [('end', script.lines)], prepare)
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

    def names(self):
        return [j.split()[-1] for j in self.queue()[1:]]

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
        # the mode is kept with the queue, and what comes in it is printed
        # with no spool file (overview-e.tex:1432-1435)
        r = Run(Script().command('Direct'))
        self.assertEqual((r.queue()[0], r.columns()[0][1:3]), ('mode direct', ['* Direct', '  Spool']))
        self.assertEqual(len(r.queue()), 4)
        r = Run(Script().command('Direct').command('Spool'))
        self.assertEqual((r.queue()[0], len(r.queue())), ('mode spool', 4))
        r = Run(marks=[('end', printing('four.txt', 'fourth'))], mode='direct', jobs=[], online=True)
        self.assertEqual(r.files('>sys>printer'), {})           # spool is what a new disk has
        r = Run(marks=[('end', printing('four.txt', 'fourth'))], mode='direct', jobs=JOBS[:1], online=True)
        self.assertEqual(r.files('>sys>printer')['four.txt.1'], 'fourth')
        self.assertNotIn('job_1.spool.1', r.files('>sys>spool'))

    def test_test_print(self):
        r = Run(Script().command('Test'), online=True, jobs=[])
        self.assertTrue(r.files('>sys>printer')['test_print.1'].startswith('TEST PRINT\n'))
        self.assertEqual(r.files('>sys>spool'), {})

    def test_order(self):
        # the job being printed stays the first
        r = Run(Script().job(2).op('print first'))
        self.assertEqual(r.names(), ['one.txt', 'three.txt', 'two.txt'])
        r = Run(Script().job(1).op('print later').job(1).op('print earlier'))
        self.assertEqual(r.names(), ['one.txt', 'three.txt', 'two.txt'])
        r = Run(Script().job(1).op('print later').job(2).op('print earlier'))
        self.assertEqual(r.names(), ['one.txt', 'two.txt', 'three.txt'])
        r = Run(Script().job(0).op('print later'))
        self.assertEqual(r.names(), ['one.txt', 'two.txt', 'three.txt'])

    def test_delete_by_manipulate(self):
        # Manipulate shows the jobs, then what to do with the one chosen
        r = Run(Script().command('Manipulate').popup(1).op('delete'))
        self.assertEqual(r.names(), ['one.txt', 'three.txt'])

    def test_parameters(self):
        # copies 2, left margin 4: two versions printed, each line moved
        s = Script().job(1).op('parameters').choice(16, 0).choice(16, 1).choice(3, 2)
        r = Run(s)
        self.assertEqual(r.queue()[2], 'job_1.spool 2 4 two.txt')

    def test_printed_with_parameters(self):
        r = Run(marks=[('end', idle(4))], jobs=[JOBS[1]], online=True, copies=2)
        page = 'second\nline'
        self.assertEqual([r.files('>sys>printer').get('two.txt.%d' % v) for v in (1, 2, 3)], [page, page, None])
        # the margin: blanks before the lines
        s = Script().job(1).op('parameters').choice(16, 1).choice(3, 2)
        r = Run(s)
        self.assertEqual(r.queue()[2], 'job_1.spool 1 4 two.txt')
        r.m.printer.online = True
        q = Run(marks=[('end', idle(4))], jobs=[], online=True, disk=r.files('>sys>spool'))
        self.assertEqual(q.files('>sys>printer')['two.txt.1'], '    second\n    line')

    # -- the spooler's process and the printer

    def test_prints_in_the_background(self):
        # nobody touches the manipulator: a page a quiet moment, in order,
        # and nothing is left in the queue
        r = Run(marks=[('p%d' % i, idle(1)) for i in range(6)], online=True)
        self.assertEqual(r.files('>sys>printer'), {'%s.1' % n: s for n, s in JOBS})
        self.assertEqual(r.files('>sys>spool'), {'management.file.1': 'mode spool'})

    def test_page_a_moment(self):
        for n in (0, 1, 2):
            r = Run(marks=[('end', idle(n))], online=True)
            self.assertEqual(sorted(r.files('>sys>printer')), sorted('%s.1' % j for j, _ in JOBS[:n]))
            self.assertEqual(r.names(), [j for j, _ in JOBS[n:]])

    def test_program_goes_on(self):
        # a program's job is in the queue, not on paper, when it goes on
        r = Run(marks=[('end', printing('four.txt', 'fourth'))], jobs=[], online=False)
        self.assertEqual(r.queue(), ['mode spool', 'job_0.spool 1 0 four.txt'])
        self.assertEqual(r.files('>sys>spool')['job_0.spool.1'], 'fourth')

    def test_printed_after_it(self):
        # and it is printed then, the queue having been empty before
        r = Run(marks=[('end', printing('four.txt', 'fourth') + idle(2))], jobs=[], online=True)
        self.assertEqual((r.files('>sys>printer'), r.queue()), ({'four.txt.1': 'fourth'}, ['mode spool']))

    def test_closed_takes_no_more(self):
        # putl/2 on a closed printer fails, and the goal's next job with it
        r = Run(marks=[('end', S.menu('debugger') + [
            ('text', ':create(#virtual_printer,"a",P),:putl(P,"one"),:close(P),:putl(P,"late"),'
                     ':create(#virtual_printer,"b",Q),:close(Q).'), 'key enter', 'quiet'])], jobs=[], online=False)
        self.assertEqual(r.names(), ['a'])

    def test_cancelled_after_a_page(self):
        # seven pages: Cancel after some; those are out, the rest never, and
        # the next job is printed
        text = '\n'.join('line %d' % i for i in range(400))
        s = Script().command('Cancel')
        r = Run(marks=[('end', idle(1) + s.lines + idle(4))], jobs=[('long', text), JOBS[1]], online=True)
        out = r.files('>sys>printer')
        got = out['long.1'].split('\n')
        self.assertIn(len(got), (66, 132, 198, 264, 330))
        self.assertEqual(got, text.split('\n')[:len(got)])
        self.assertEqual(out['two.txt.1'], 'second\nline')

    def test_outlives_shut_down(self):
        # printed on one machine and cut off; the disk's files on another:
        # the job is printed there, from its first page
        r = Run(marks=[('end', printing('four.txt', 'fourth'))], jobs=[], online=False)
        q = Run(marks=[('end', idle(3))], jobs=[], online=True, disk=r.files('>sys>spool'))
        self.assertEqual(q.files('>sys>printer'), {'four.txt.1': 'fourth'})
        self.assertEqual(q.queue(), ['mode spool'])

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
