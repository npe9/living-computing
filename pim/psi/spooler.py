"""kl0 models (Python) for the printer spooler (2026-12-26; 2026-12-27 the
printer device and the pages): the queue, its management file, and the
printer, for psi/standin/{as_spooler,printer_spooler,virtual_printer,
spooler_manipulator}.esp.  Stand-ins, NOT SIMPOS.  Installed from the end
of psi/tools_simpos.py install().  psi/readme/spooler.md.

The queue is on SIMPOS's disk alone (OURS; that jobs are written to a
management file and outlive a shut down is IPSJ 114017 p1, PROSE):
  >sys>spool>management.file   `mode MODE`, then a line a job, in the order
                               of printing: `SPOOLFILE COPIES MARGIN NAME`
  >sys>spool>job_N.spool       the job's codes (the spool file)
  >sys>printer>NAME            what was printed, a version a copy (OURS)

THE PRINTER (class Printer, OURS) is a host-side device on the machine,
m.printer: it takes one page at a time from the spooler's process
(standin/as_spooler.esp) and is done with it one quiet moment later (when
every process waits: fep_bridge.py's idle hook), which is what makes the
spooler a process of low priority here: kl0's dispatcher has none.  What it
prints is also drawn, page by page, as PNG files in the host directory
$SIMPOS_PRINTER when that is set (psi/printer_page.py).
"""
import os
import re

import printing

PS = 'simpos##printer_spooler'
SPOOL, PRINTER = '>sys>spool', '>sys>printer'
TEST_PAGE = ['TEST PRINT', '', ''.join(chr(c) for c in range(0x21, 0x50)), ''.join(chr(c) for c in range(0x50, 0x7f))]


class Printer:
    def __init__(self):
        self.online = True      # off: no page comes out, no job is finished
        self.since = None       # when the page being printed was begun
        self.job = None         # the spool file being printed
        self.pages = []         # its pages not yet begun (printer_page.Page)
        self.now = None         # the page being printed
        self.out = []           # the codes of its pages printed
        self.printed = []       # (NAME.VERSION, codes) of all it printed
        self.dir = os.environ.get('SIMPOS_PRINTER')

    def due(self, clock):
        """the page being printed is done at the quiet moment CLOCK"""
        return self.online and self.since is not None and clock > self.since

    def done(self, m):
        """-> the idle hook's puts: `page` to the spooler's process"""
        import kl0 as K
        self.since = None
        return [(m.get_slot(K.ClassRef(PS), 'messages'), K.Atom('page'))]

    def drop_job(self):
        self.job, self.since, self.now, self.pages, self.out = None, None, None, [], []


def device(m):
    if getattr(m, 'printer', None) is None:
        m.printer = Printer()
    return m.printer


def printed(m):
    """[[NAME.VERSION, its codes]] of what the printer has printed on the
    machine M, in the order printed (for the tests and the apps' reports)"""
    return [list(x) for x in device(m).printed]


def character(c):
    """the code C as a character: the ASCII one of a letter, digit or sign
    (ptfdump.ch), else JIS X 0208's"""
    import simpos_fs as FS
    t = FS.text_of([c])
    return t if len(t) == 1 else \
        bytes([0x1b, 0x24, 0x42, c >> 8, c & 0xff, 0x1b, 0x28, 0x42]).decode('iso2022_jp', 'replace')


def printed_text(codes):
    """what stands on the pages of CODES: a list of lines a page, or for a
    picture its size `WxH, N dots`; the settings left out"""
    import printer_page as P
    out = []
    for page in P.pages(codes):
        if page.picture:
            w, h, rows = page.picture
            out.append(['picture %dx%d, %d dots' % (w, h, sum(bin(r).count('1') for r in rows))])
            continue
        lines = {}
        for x, y, _f, under, cs in page.runs:
            s = ''.join(character(c) for c in cs)
            lines[y] = lines.get(y, '') + ('[%s]' % s if under else s)
        out.append([lines[y] for y in sorted(lines)])
    return out


LABELS = {
    (PS, 'class', 'job_kept', 3):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p1: on close a virtual_printer sends the spool file and its '
        'destination to the spooler, which writes the job to the management file); selector OURS; in direct mode '
        'the job is printed at once (overview-e.tex:1432-1435: data goes to a disk only "when the spooler is used")',
    (PS, 'class', 'waiting', 1): 'OURS (selector and body: a job is in the management file)',
    (PS, 'class', 'next_page', 1):
        'OURS (selector and body: the next page of the first job given to the printer; fails when there is none or '
        'the printer has one)',
    (PS, 'class', 'page_printed', 1):
        'OURS (selector and body: the page is out; after a copy\'s last it is a file of >sys>printer, after the last '
        'copy\'s the job leaves the management file)',
    (PS, 'class', 'mode', 2): 'OURS (selector and body: the mode, spool until it is changed)',
    (PS, 'class', 'set_mode', 2):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2 (1): spool mode and direct mode switched); the jobs spooled '
        'before are still printed, OURS',
    (PS, 'class', 'listing', 2):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 36239 p7 SCREENSHOT: `0 : i3psi7::<file>.1`, the node before the name); '
        'the node here network_node_name\'s `psi`',
    (PS, 'class', 'job_name', 3): 'OURS (selector and body: a job\'s name by its place)',
    (PS, 'class', 'test_print', 1):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2 (2) test print); the page OURS; printed at once in either mode '
        '(INFERENCE: it tests the printer)',
    (PS, 'class', 'delete_job', 2):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2 (3) and (4): the job being printed cancelled, a queued one '
        'deleted); selector and body OURS',
    (PS, 'class', 'move_job', 3):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2 (4): the output order changed); selector and body OURS',
    (PS, 'class', 'parameters', 4):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2 (4): output parameters shown); which they are INFERENCE',
    (PS, 'class', 'set_parameters', 4):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2 (4): output parameters changed); which they are INFERENCE',
}


def install(models, K, tools):
    import printer_page as P
    import simpos_fs as FS
    import tutorial
    F = printing.Files(K, tools)

    def text(t):
        t = K.deref(t)
        return FS.text_of(t.codes()) if isinstance(t, K.Str) else None

    def state(m):
        """(mode, [[spool file, copies, margin, name], ...])"""
        lines = F.lines(m, SPOOL, 'management.file') or ['mode spool']
        jobs = []
        for ln in lines[1:]:
            f, c, g, n = ln.split(' ', 3)
            jobs.append([f, int(c), int(g), n])
        return lines[0].split(' ')[1], jobs

    def save(m, mode, jobs):
        F.write_lines(m, SPOOL, 'management.file', ['mode ' + mode] + ['%s %d %d %s' % tuple(j) for j in jobs])

    def with_margin(codes, margin):
        """MARGIN blanks before each line that has any text"""
        if not margin:
            return codes
        out, start = [], True
        for kind, cs, _v in P.tokens(codes):
            if kind == 'text' and start:
                out += [0x2121] * margin
            start = kind in ('lf', 'ff') or start and kind == 'set'
            out += cs
        return out

    def came_out(m, name, codes):
        """CODES, printed: a file, and its pages on the host"""
        f = F.write(m, PRINTER, name, codes)
        pr = device(m)
        pr.printed.append(('%s.%d' % (name, K.deref(m.get_slot(f, 'version'))), list(codes)))
        if pr.dir:
            P.write(codes, pr.dir, pr.printed[-1][0])

    def printing_first(m, jobs):
        """the first job is the one the printer has"""
        return bool(jobs) and device(m).job == jobs[0][0]

    def job_kept(m):
        """:job_kept(#printer_spooler, Name, Text) -- LABELS"""
        name, s = text(m.x[0]), printing.codes_of_term(K, m.x[1])
        if not name or s is None:
            return m.fail()
        # a file name of the printer's directory: the last part of a
        # pathname, blanks and SIMPOS's illegal characters as `_`
        name = re.sub(r'[*?: ]', '_', re.sub(r'\.\d+$', '', name.rsplit('>', 1)[-1]))
        mode, jobs = state(m)
        if mode == 'direct':
            if not device(m).online:
                return m.fail()
            came_out(m, name, s)
            return m.proceed()
        used = [int(j[0][4:-6]) for j in jobs]
        f = 'job_%d.spool' % (max(used) + 1 if used else 0)
        F.write(m, SPOOL, f, s)
        save(m, mode, jobs + [[f, 1, 0, name]])
        return m.proceed()

    def waiting(m):
        """:waiting(#printer_spooler) -- LABELS"""
        return m.proceed() if state(m)[1] else m.fail()

    def next_page(m):
        """:next_page(#printer_spooler) -- LABELS"""
        pr, jobs = device(m), state(m)[1]
        if pr.now is not None or not jobs:
            return m.fail()
        if not pr.pages:
            f, _copies, margin, _name = jobs[0]
            pr.job, pr.out = f, []
            pr.pages = P.pages(with_margin(F.read(m, SPOOL, f) or [], margin))
        pr.now, pr.since = pr.pages.pop(0), getattr(m, 'quiet_moments', 0)
        return m.proceed()

    def page_printed(m):
        """:page_printed(#printer_spooler) -- LABELS"""
        pr, (mode, jobs) = device(m), state(m)
        if pr.now is None:                      # its job was cancelled
            return m.proceed()
        pr.out += pr.now.codes
        pr.now = None
        if not pr.pages:
            f, copies, margin, name = jobs[0]
            came_out(m, name, pr.out)
            pr.drop_job()
            # a copy printed is not printed again after a shut down
            if copies > 1:
                jobs[0][1] = copies - 1
            else:
                del jobs[0]
                F.drop(m, SPOOL, f)
            save(m, mode, jobs)
        return m.proceed()

    def mode_(m):
        """:mode(#printer_spooler, ^Mode) -- LABELS"""
        return m.proceed() if m.unify(m.x[0], K.Atom(state(m)[0])) else m.fail()

    def set_mode(m):
        """:set_mode(#printer_spooler, Mode) -- LABELS"""
        save(m, K.deref(m.x[0]).name, state(m)[1])
        return m.proceed()

    def listing(m):
        """:listing(#printer_spooler, ^Lines) -- LABELS"""
        node = text(m.get_slot(K.ClassRef('simpos##network_node_name'), 'my_node'))
        out = K.NIL
        for i, j in reversed(list(enumerate(state(m)[1]))):
            out = K.Cons(K.Str('%d : %s::%s.1' % (i, node, j[3])), out)
        return m.proceed() if m.unify(m.x[0], out) else m.fail()

    def at(m, i=0):
        k, (mode, jobs) = K.deref(m.x[i]), state(m)
        return (k, mode, jobs) if isinstance(k, int) and 0 <= k < len(jobs) else (None, mode, jobs)

    def job_name(m):
        """:job_name(#printer_spooler, K, ^Name) -- LABELS"""
        k, _mode, jobs = at(m)
        return m.proceed() if k is not None and m.unify(m.x[1], K.Str(jobs[k][3])) else m.fail()

    def test_print(m):
        """:test_print(#printer_spooler) -- LABELS"""
        if not device(m).online:
            return m.fail()
        came_out(m, 'test_print', tutorial.file_codes('\n'.join(TEST_PAGE)))
        return m.proceed()

    def delete_job(m):
        """:delete_job(#printer_spooler, K) -- LABELS"""
        k, mode, jobs = at(m)
        if k is None:
            return m.fail()
        pr = device(m)
        if k == 0 and printing_first(m, jobs):
            if pr.out:                          # the pages out are out
                came_out(m, jobs[0][3], pr.out)
            pr.drop_job()
        F.drop(m, SPOOL, jobs[k][0])
        save(m, mode, jobs[:k] + jobs[k + 1:])
        return m.proceed()

    def move_job(m):
        """:move_job(#printer_spooler, From, To) -- LABELS"""
        k, mode, jobs = at(m)
        if k is None:
            return m.fail()
        # the job being printed stays the first (INFERENCE: 114017 p2 (4) is
        # of the queued ones)
        first = 1 if printing_first(m, jobs) else 0
        if k < first:
            return m.fail()
        j = jobs.pop(k)
        jobs.insert(max(first, K.deref(m.x[1])), j)
        save(m, mode, jobs)
        return m.proceed()

    def parameters(m):
        """:parameters(#printer_spooler, K, ^Copies, ^Margin) -- LABELS"""
        k, _mode, jobs = at(m)
        return m.proceed() if k is not None and m.unify(m.x[1], jobs[k][1]) and m.unify(m.x[2], jobs[k][2]) \
            else m.fail()

    def set_parameters(m):
        """:set_parameters(#printer_spooler, K, Copies, Margin) -- LABELS"""
        k, mode, jobs = at(m)
        if k is None:
            return m.fail()
        jobs[k][1:3] = [K.deref(m.x[1]), K.deref(m.x[2])]
        save(m, mode, jobs)
        return m.proceed()

    for key, f in zip(LABELS, (job_kept, waiting, next_page, page_printed, mode_, set_mode, listing,
                               job_name, test_print, delete_job, move_job, parameters, set_parameters)):
        assert key not in models, 'spooler: %r is modelled already' % (key,)
        assert key[2] == f.__name__.rstrip('_'), (key, f)
        models[key] = f
