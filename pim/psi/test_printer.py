#!/usr/bin/env python3
"""The printer itself (2026-12-27): the page a job makes on paper
(psi/printer_page.py), and the class format_printer, a window's saved bits
printed, and a job cut off by a shut down, on the machine
(psi/standin/{printer,format_printer,as_spooler}.esp, psi/spooler.py);
psi/readme/spooler.md "The page".  OURS.

    python3 -I psi/test_printer.py [--png DIR]      (about 25 s)

The queue and its manipulator: psi/test_spooler.py; HARDCOPY and remote
print: psi/test_printing.py; the four programs' print commands:
psi/test_euod.py Print, test_kappa2.py test_report_printed, test_sum.py
test_edit_printed, test_kwic_esp.py test_print.

Injections: tools/injections/printer.json, 19, all caught; what each fails is
its `expect`, OBSERVED 2026-12-27 (python3 tools/inject_run.py
tools/injections/printer.json).
"""
import os
import struct
import sys
import tempfile
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import printer_page as P  # noqa: E402
import simpos_tools as S  # noqa: E402
import spooler  # noqa: E402
import test_printing as TP  # noqa: E402
import test_spooler as TS  # noqa: E402

A, KANJI = 0x2341, 0x3441       # `A`, a kanji


def lines(n, code=A):
    return [c for _ in range(n) for c in (code, P.LF)]


def placed(page):
    """[(x, y, how many)] of a page's runs"""
    return [(x, y, len(cs)) for x, y, _f, _u, cs in page.runs]


class Page(unittest.TestCase):
    def test_lines_a_page(self):
        # KWIC's 66 (outDev.esp:227 `66 - top - bottom`), 1/6 inch each
        ps = P.pages(lines(67))
        self.assertEqual([len(p.runs) for p in ps], [66, 1])
        self.assertEqual([p.runs[-1][1] for p in ps], [65 * 20, 0])

    def test_columns(self):
        # KWIC's 135 of `an` and 90 of `kanji` (outDev.esp:228, :234)
        self.assertEqual(placed(P.pages([A] * 136)[0]), [(0, 0, 135), (0, 20, 1)])
        ps = P.pages(P.setting('F', 'kanji') + [A] * 60 + [KANJI] * 31)
        self.assertEqual(placed(ps[0]), [(0, 0, 90), (0, 20, 1)])

    def test_settings_hold(self):
        # COGITO's margin 60 and pitch 300 (you_edit.v32:1390-1405), from
        # page to page until 150 is put back
        ps = P.pages(P.setting('L', 60) + P.setting('P', 300) + lines(34) + P.setting('P', 150) + lines(2))
        self.assertEqual([p.runs[1][:2] for p in ps], [(720, 40), (720, 40)])
        self.assertEqual([len(p.runs) for p in ps], [33, 3])
        self.assertEqual([y for _x, y, _n in placed(ps[1])], [0, 40, 60])

    def test_new_page(self):
        # a last new page is no empty sheet; one within the job is
        self.assertEqual(len(P.pages(lines(1) + [P.FF])), 1)
        self.assertEqual(len(P.pages(lines(1) + [P.FF, P.FF] + lines(1))), 3)

    def test_underlined_dots(self):
        # the line is under the two characters it is asked for, no others
        def rows(u):
            under = (P.setting('U', 1), P.setting('U', 0)) if u else ([], [])
            return P.raster(P.pages([A] + under[0] + [A, A] + under[1] + [A])[0])
        plain, lined = rows(False), rows(True)
        self.assertEqual([y for y in range(P.H) if plain[y] != lined[y]], [17])
        self.assertEqual(format(lined[17], '0%db' % P.W)[:60], '0' * 12 + '1' * 24 + '0' * 24)

    def test_picture_dots(self):
        # 20 dots wide, not a multiple of 16; on a page of its own
        rows = [0x80001, 0x12345]
        ps = P.pages([A] + P.picture(20, 2, rows) + [A])
        self.assertEqual([p.picture and p.picture[2] for p in ps], [None, rows, None])
        self.assertEqual([r >> P.W - 20 for r in P.raster(ps[1])[:3]], rows + [0])

    def test_refused(self):
        # nothing is guessed: a setting that is none, one not ended, a font
        # that is none, and a code no font holds (never a box)
        for cs in (P.setting('Q', 1), P.setting('F', 'gothic'), [P.ESC] + P.jis('L6')):
            self.assertRaises(ValueError, P.pages, cs)
        self.assertRaises(ValueError, P.raster, P.pages([0x7e7e])[0])

    def test_png(self):
        rows = P.raster(P.pages([A])[0])
        raw = P.png(rows)
        self.assertEqual(struct.unpack('>II', raw[16:24]), (1620, 1320))
        k = raw.index(b'IDAT')
        n = struct.unpack('>I', raw[k - 4:k])[0]
        data, nb = zlib.decompress(raw[k + 4:k + 4 + n]), (P.W + 7) // 8
        back = [int.from_bytes(data[y * (nb + 1) + 1:(y + 1) * (nb + 1)], 'big') >> 4 for y in range(P.H)]
        self.assertEqual([(1 << P.W) - 1 ^ r for r in back], rows)      # ink is black


ASK = ':get(#format_printer,P),:set_format_by_operator(P),:put_line(P,"x"),:release(P).'


def spooled(name, plan):
    r = TP.run(name, plan)
    return r.files('>sys>spool')


class Simpos(unittest.TestCase):
    def ask(self, name, clicks, *after):
        s = TS.Script()
        s.lines = S.menu('debugger') + TP.goals(ASK)
        for c, row in clicks:
            s.choice(c, row)
        return spooled(name, [('asked', s.lines + TP.goals(*after))])

    def test_format_asked(self):
        # kanji, margin 8, double; then do_it
        fs = self.ask('ask', [(18, 0), (16, 1), (22, 2), (3, 3)])
        self.assertEqual(fs['job_0.spool.1'], '<001b>Fkanji;<001b>L8;<001b>P300;x')

    def test_format_abort(self):
        # the window's `abort`: the program's print fails and makes no job;
        # the listener is free again and prints the next one
        fs = self.ask('abort', [(18, 0), (10, 3)], ':get(#printer,Q),:put_line(Q,"after"),:release(Q).')
        self.assertEqual({k: v for k, v in fs.items() if k != 'management.file.1'}, {'job_0.spool.1': 'after'})

    def test_hard_copy(self):
        # PCN's hard_copy/9 (pcn.esp:3043-3045) of a shown window: as it
        # is; then twice as large and reversed
        r = TP.run('hard_copy', [('1', S.menu('debugger') + TP.goals(
            ':create(#debugger_window,[{size,{ch,10},{ch,3}},{position,900,60}],C),:activate(C),:putl(C,"dots"),'
            ':get(#printer,P),:hard_copy(P,{C},normal,normal,2,1,30,20,S1),'
            ':hard_copy(P,{C},double,reverse,2,1,30,20,S2),:release(P).'))])
        import printer_page
        one, two = [p.picture for p in printer_page.pages(TP.codes(r.m, '>sys>spool', 'job_0.spool'))]
        seen = TP.dots(r.frames['1'], 902, 61, 30, 20)[1:]
        self.assertIn('1', ''.join(seen))
        self.assertEqual((one[:2], [format(v, '030b') for v in one[2]]), ((30, 20), seen))
        big = [''.join(('0' if c == '1' else '1') * 2 for c in ln) for ln in seen for _ in (0, 1)]
        self.assertEqual((two[:2], [format(v, '060b') for v in two[2]]), ((60, 40), big))

    def test_cut_off_within_a_job(self):
        # three pages, one of them printed when the machine goes down: the
        # job is still kept, and printed whole when it is up again
        text = '\n'.join('line %d' % i for i in range(150))
        r = TS.Run(marks=[('end', TS.idle(2))], jobs=[('long', text)], online=True)
        self.assertEqual((len(r.m.printer.out) > 0, r.files('>sys>printer')), (True, {}))
        self.assertEqual(r.queue(), ['mode spool', 'job_0.spool 1 0 long'])
        q = TS.Run(marks=[('end', TS.idle(4))], jobs=[], online=True, disk=r.files('>sys>spool'))
        self.assertEqual(q.files('>sys>printer'), {'long.1': text})

    def test_pages_on_the_host(self):
        # $SIMPOS_PRINTER: a PNG a page, the dots of printer_page.py
        with tempfile.TemporaryDirectory() as d:
            os.environ['SIMPOS_PRINTER'] = d
            try:
                r = TS.Run(marks=[('end', TS.idle(3))], jobs=[('two', 'line\n' * 70)], online=True)
            finally:
                del os.environ['SIMPOS_PRINTER']
            ps = P.pages(r.m.printer.printed[0][1])
            self.assertEqual(len(ps), 2)
            self.assertEqual(sorted(os.listdir(d)), ['two.1.p%d.png' % (i + 1) for i in range(len(ps))])
            for i, p in enumerate(ps):
                with open(os.path.join(d, 'two.1.p%d.png' % (i + 1)), 'rb') as fh:
                    self.assertEqual(fh.read(), P.png(P.raster(p)))


class Viewer:
    """a person at the live window (tools/simpos_live.py live_run): EVENTS at
    their times, 100 ms a poll, then nothing for WAIT ms; then it is closed"""

    def __init__(self, events, wait):
        self.events, self.clock = [e for e in events if e[1] != 'Q'], 0
        self.end = max(e[0] for e in events) + 3000 + wait

    def poll(self, _s):
        self.clock += 100
        got = [e for e in self.events if e[0] <= self.clock]
        del self.events[:len(got)]
        return got if self.clock < self.end else got + [(self.clock, 'X')]

    def now(self):
        return self.clock

    def send(self, _b):
        pass


class Live(unittest.TestCase):
    def left(self, wait):
        import simpos_live as SL
        import tutorial
        ev, _t, _p = tutorial.compile_lines(TS.printing('four.txt', 'fourth'), 0, None)
        _stop, sess, _screen, _back = SL.live_run(Viewer(ev, wait), [], [])
        return [n for n, _ in spooler.device(sess.m).printed]

    def test_page_while_nobody_types(self):
        # the live window: the page comes out about four seconds (PAGE_MS)
        # after it was begun, with no event at all; not before
        self.assertEqual((self.left(0), self.left(5000)), ([], ['four.txt.1']))


def png(out):
    import tutorial
    os.makedirs(out, exist_ok=True)
    s = TS.Script()
    s.lines = S.menu('debugger') + TP.goals(ASK)
    r = TP.run('shot', [('asked', s.lines)])
    tutorial.png(r.frames['asked'], os.path.join(out, 'printer_1_format.png'))


if __name__ == '__main__':
    if '--png' in sys.argv:
        png(sys.argv[sys.argv.index('--png') + 1])
    else:
        unittest.main()
