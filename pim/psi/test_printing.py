#!/usr/bin/env python3
"""The printer system beside the spooler manipulator (REC-S18, 2026-12-27):
HARDCOPY, the classes printer and laser_printer, remote print:
psi/standin/{printer,laser_printer,net_print,virtual_printer}.esp,
psi/printing.py; psi/readme/spooler.md.  OURS.  (The manipulator itself:
psi/test_spooler.py.)

    python3 -I psi/test_printing.py [--png DIR]      (about 25 s)

Everything is driven from the debugger's listener or by the mouse: a window
printed through the manipulator's HARDCOPY and from a program, its page
compared dot for dot with the screen, covered and not; a held program's
sends to #printer; a job for another PSI that waits, outlives the machine,
and is sent over the circuit when the node is up.

Injections: tools/injections/printing.json (re-run by tools/inject_run.py).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import simpos_tools as S  # noqa: E402
import test_spooler as TS  # noqa: E402

_RUNS = {}
LISTENER = (300, 700)               # inside the debugger's window


def run(name, plan, prepare=None):
    """a Run (test_spooler.py's reader of the disk) of PLAN, kept"""
    if name not in _RUNS:
        r = TS.Run.__new__(TS.Run)
        sess, stop, r.frames = S.run(plan, prepare)
        r.m, r.stop = sess.m, str(stop)
        _RUNS[name] = r
    return _RUNS[name]


def codes(m, d, name):
    import kl0 as K
    import simpos_fs as FS
    t = K.deref(m.get_slot(m.fs_lookup(m.get_slot(K.ClassRef('simpos##directory'), 'root'), d, 0), 'entries'))
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        if FS.text_of(K.deref(e.args[0]).codes()) == name:
            return list(K.deref(m.get_slot(K.deref(e.args[1]), 'contents')).codes())
        t = K.deref(t.args[1])


def goals(*gs):
    out = []
    for g in gs:
        out += [('text', g), 'key enter', 'quiet']
    return out


def windows(m):
    import kl0 as K
    out, t = [], K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


def rect(m, title):
    import kl0 as K
    import simpos_fs as FS
    for w in windows(m):
        t = K.deref(m.get_slot(w, 'title'))
        if isinstance(t, K.Str) and FS.text_of(t.codes()) == title:
            p = K.deref(m.get_slot(w, 'pane'))
            return [K.deref(m.get_slot(p, k)) for k in 'xywh']
    raise KeyError(title)


def picture(r, name='job_0.spool'):
    """the picture that is the job NAME: its size, then a row a string"""
    import printer_page as P
    (page,) = P.pages(codes(r.m, '>sys>spool', name))
    w, h, rows = page.picture
    return ['%d %d' % (w, h)] + [format(v, '0%db' % w) for v in rows]


def dots(rows, x, y, w, h):
    return ['%d %d' % (w, h)] + [
        ''.join(str(rows[r] >> (1280 - 1 - c) & 1) for c in range(x, x + w)) for r in range(y, y + h)]


def opened():
    """two windows, B over A's corner, made from the debugger"""
    return S.menu('debugger') + goals(
        ':create(#debugger_window,[{size,{ch,30},{ch,5}},{position,60,60}],A),:set_title(A,"A"),:activate(A),'
        ':putl(A,"the lower window").',
        ':create(#debugger_window,[{size,{ch,20},{ch,5}},{position,200,100}],B),:set_title(B,"B"),:activate(B),'
        ':putl(B,"the upper one").')


MANIPULATOR = ['SHOW', 'HIDE', 'RESHAPE', 'MOVE', 'EXPAND', 'MENU', 'PERMISSION', 'ATTRIBUTE', 'HARDCOPY', 'EXIT']


def hardcopied():
    x, y = 100, 80
    return [('1_open', opened()),
            ('2_menu', ['click m %d %d' % (x, y), 'quiet']),
            ('3_taken', ['click l %d %d' % (x + 40, y + 28 + 16 * MANIPULATOR.index('HARDCOPY')), 'quiet'])]


class Hardcopy(unittest.TestCase):
    def test_covered_window_whole(self):
        # TM-125 p8 9): A, partly under B, printed whole; the screen after
        # it is the screen before
        r = run('hardcopy', hardcopied())
        self.assertEqual(r.queue(), ['mode spool', 'job_0.spool 1 0 hardcopy'])
        page = picture(r)
        x, y, w, h = rect(r.m, 'A')
        self.assertEqual(page[0], '%d %d' % (w, h))
        seen = dots(r.frames['1_open'], x, y, w, h)
        self.assertNotEqual(page, seen)                 # B is not in it
        bx, by, _w, _h = rect(r.m, 'B')
        # outside B, the page is the screen's dots
        clip = by - y
        self.assertEqual(page[1:1 + clip], seen[1:1 + clip])
        self.assertEqual([ln[:bx - x] for ln in page[1:]], [ln[:bx - x] for ln in seen[1:]])
        # under B, A's bottom border goes on to its right corner
        self.assertEqual(set(page[-1]), {'1'})
        self.assertEqual(r.frames['1_open'], r.frames['3_taken'])

    def test_from_a_program(self):
        # euod's :hardcopy(W,laser_printer), cbcdss's with a rectangle
        r = run('program', [('1_open', opened() + goals(
            ':create(#debugger_window,[{size,{ch,10},{ch,3}},{position,900,60}],C),:activate(C),'
            ':hardcopy(C,laser_printer),:hardcopy(C,2,1,30,20).'))])
        q = r.queue()
        self.assertEqual(q[1:], ['job_0.spool 1 0 hardcopy', 'job_1.spool 1 0 hardcopy'])
        whole, part = picture(r), picture(r, 'job_1.spool')
        w, h = map(int, whole[0].split())
        self.assertEqual(whole, dots(r.frames['1_open'], 900, 60, w, h))
        self.assertEqual(part, dots(r.frames['1_open'], 902, 61, 30, 20))

    def test_menu_in_tm125_order(self):
        with open(os.path.join(HERE, '..', 'docs', 'simpos', 'printed', 'listings', 'tm0125_p08.txt')) as fh:
            printed = [ln.split(')')[1].split()[0] for ln in fh if ln.strip()[:1].isdigit() and ') ' in ln]
        self.assertEqual([x for x in printed if x in MANIPULATOR], MANIPULATOR)


class Printer(unittest.TestCase):
    def test_held_sends(self):
        # REMLOG.ESP:39-46 and you_edit.v32:1390-1405, as they send
        r = run('printer', [('1', S.menu('debugger') + goals(
            ':get(#printer,P),:put_line(P,"*** KAPPA remote log ***"),:new_line(P),:put_string(P,"one "),'
            ':put_string(P,"two"),:set_font(P,kanji),:set_left_margin(P,60),:set_line_pitch(P,300),'
            ':new_page(P),:release(P).'))])
        self.assertEqual(r.queue()[1:], ['job_0.spool 1 0 printer'])
        self.assertEqual(r.files('>sys>spool')['job_0.spool.1'], '*** KAPPA remote log ***\n\none two'
                         '<001b>Fkanji;<001b>L60;<001b>P300;<000c>')
        self.assertEqual(codes(r.m, '>sys>spool', 'job_0.spool')[-1:], [12])      # one code, not its name


REMOTE = ':get(#laser_printer,P,[dest("mjpsi307")]),:put_line(P,"%s"),:release(P).'
LONG = 'x' * 40


class Remote(unittest.TestCase):
    def test_waits_for_the_node(self):
        r = run('waits', [('1', S.menu('debugger') + goals(REMOTE % 'far'))])
        fs = r.files('>sys>spool')
        self.assertEqual(fs['net_print.file.1'], 'net_0.spool mjpsi307 printer')
        self.assertEqual(fs['net_0.spool.1'], 'far')
        self.assertNotIn('management.file.1', fs)               # nothing for this PSI's printer
        self.assertEqual(r.files('>sys>net>mjpsi307>sys>spool'), {})

    def test_sent_when_up(self):
        # two jobs wait; then the node is up: both go, in order, one of
        # them longer than a block
        r = run('sent', [('1', S.menu('debugger') + goals(
            REMOTE % 'far', (REMOTE % 'b').replace(':release', ','.join([':put_line(P,"%s")' % LONG] * 8) + ',:release')
            .replace('P,', 'Q,').replace('(P)', '(Q)'),       # the listener keeps P
            ':set_node(#net_print,"mjpsi307",up),:start(#net_print).'))])
        there = r.files('>sys>net>mjpsi307>sys>spool')
        self.assertEqual(there['management.file.1'].split('\n'),
                         ['mode spool', 'job_0.spool 1 0 printer', 'job_1.spool 1 0 printer'])
        self.assertEqual(there['job_0.spool.1'], 'far')
        self.assertEqual(there['job_1.spool.1'], '\n'.join(['b'] + [LONG] * 8))
        here = r.files('>sys>spool')
        self.assertEqual(here.get('net_print.file.1', ''), '')
        self.assertNotIn('net_0.spool.1', here)

    def test_own_name_is_local(self):
        r = run('own', [('1', S.menu('debugger') + goals(REMOTE.replace('mjpsi307', 'psi') % 'near'))])
        self.assertEqual(r.queue()[1:], ['job_0.spool 1 0 printer'])
        self.assertNotIn('net_print.file.1', r.files('>sys>spool'))

    def test_outlives_shut_down(self):
        # IPSJ 114017 p2: nothing is lost at a shut down: the disk's files
        # put on another machine, the job goes from there
        r = run('waits', [('1', S.menu('debugger') + goals(REMOTE % 'far'))])
        kept = r.files('>sys>spool')

        def disk(m):
            for n, s in kept.items():
                S.place(m, '>sys>spool', n.rsplit('.', 1)[0], s)
        q = run('later', [('1', S.menu('debugger') + goals(
            ':set_node(#net_print,"mjpsi307",up),:start(#net_print).'))], disk)
        self.assertEqual(q.files('>sys>net>mjpsi307>sys>spool')['job_0.spool.1'], 'far')


def png(out):
    import tutorial
    os.makedirs(out, exist_ok=True)
    r = run('hardcopy', hardcopied())
    tutorial.png(r.frames['2_menu'], os.path.join(out, 'simpos_spooler_4_hardcopy_menu.png'))


if __name__ == '__main__':
    if '--png' in sys.argv:
        png(sys.argv[sys.argv.index('--png') + 1])
    else:
        unittest.main()
