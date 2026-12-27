"""kl0 models (Python) for the printer spooler (2026-12-26): the queue, its
management file and the pages printed, for psi/standin/printer_spooler.esp,
virtual_printer.esp and spooler_manipulator.esp.  Stand-ins, NOT SIMPOS.
Installed from the end of psi/tools_simpos.py install().
psi/readme/simpos_tools.md §1a.

The state is on SIMPOS's disk alone (OURS; that jobs are written to a
management file and outlive a shut down is IPSJ 114017 p1, PROSE):
  >sys>spool>management.file   `mode MODE`, then a line a job, in the order
                               of printing: `SPOOLFILE COPIES MARGIN NAME`
  >sys>spool>job_N.spool       the job's text (the spool file)
  >sys>printer>NAME            what was printed, a version a job (OURS: no
                               printer is attached)
"""
import re

PS = 'simpos##printer_spooler'
SPOOL, PRINTER = '>sys>spool', '>sys>printer'
TEST_PAGE = ['TEST PRINT', '', ''.join(chr(c) for c in range(0x21, 0x50)), ''.join(chr(c) for c in range(0x50, 0x7f))]

LABELS = {
    (PS, 'class', 'spooled', 3):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p1: on close a virtual_printer sends the spool file and its '
        'destination to the spooler, which writes the job to the management file); selector OURS; in direct mode '
        'the job is printed at once (INFERENCE from the mode\'s name)',
    (PS, 'class', 'mode', 2): 'OURS (selector and body: the mode, spool until it is changed)',
    (PS, 'class', 'set_mode', 2):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2 (1): spool mode and direct mode switched); that Direct prints '
        'the jobs waiting, in order, OURS',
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
    import simpos_fs as FS

    def text(t):
        t = K.deref(t)
        # a new page's code 12 as itself, not text_of's `<000c>`
        return FS.text_of(t.codes()).replace('<000c>', '\x0c') if isinstance(t, K.Str) else None

    def read(m, d, name):
        dd = tools['lookup'](m, d)
        fs = tools['files_named'](m, dd, name) if dd is not None else []
        return FS.text_of(tools['codes_of'](m, fs[-1][1])).replace('<000c>', '\x0c') if fs else None

    def write(m, d, name, s, keep=True):
        import printing
        dd = tools['made_dir'](m, d)
        if not keep:
            drop(m, d, name)
        tools['new_file'](m, dd, name, printing.page_codes(s))

    def drop(m, d, name):
        dd = tools['lookup'](m, d)
        out, t = [], K.deref(m.get_slot(dd, 'entries'))
        while isinstance(t, K.Cons):
            if text(K.deref(t.args[0]).args[0]) != name:
                out.append(t.args[0])
            t = K.deref(t.args[1])
        lst = K.NIL
        for e in reversed(out):
            lst = K.Cons(e, lst)
        m.set_slot(dd, 'entries', lst)

    def state(m):
        """(mode, [[spool file, copies, margin, name], ...])"""
        lines = (read(m, SPOOL, 'management.file') or 'mode spool').strip('\n').split('\n')
        jobs = []
        for ln in lines[1:]:
            f, c, g, n = ln.split(' ', 3)
            jobs.append([f, int(c), int(g), n])
        return lines[0].split(' ')[1], jobs

    def save(m, mode, jobs):
        write(m, SPOOL, 'management.file',
              '\n'.join(['mode ' + mode] + ['%s %d %d %s' % tuple(j) for j in jobs]), keep=False)

    def printed(m, name, s, copies=1, margin=0):
        page = '\n'.join(' ' * margin + ln if ln else ln for ln in s.rstrip('\n').split('\n'))
        for _ in range(copies):
            write(m, PRINTER, name, page)

    def print_job(m, j):
        printed(m, j[3], read(m, SPOOL, j[0]) or '', j[1], j[2])
        drop(m, SPOOL, j[0])

    def spooled(m):
        """:spooled(#printer_spooler, Name, Text) -- LABELS"""
        name, s = text(m.x[0]), text(m.x[1])
        if not name or s is None:
            return m.fail()
        # a file name of the printer's directory: the last part of a
        # pathname, blanks and SIMPOS's illegal characters as `_`
        name = re.sub(r'[*?: ]', '_', re.sub(r'\.\d+$', '', name.rsplit('>', 1)[-1]))
        mode, jobs = state(m)
        if mode == 'direct':
            printed(m, name, s)
            return m.proceed()
        used = [int(j[0][4:-6]) for j in jobs]
        f = 'job_%d.spool' % (max(used) + 1 if used else 0)
        write(m, SPOOL, f, s)
        save(m, mode, jobs + [[f, 1, 0, name]])
        return m.proceed()

    def mode_(m):
        """:mode(#printer_spooler, ^Mode) -- LABELS"""
        return m.proceed() if m.unify(m.x[0], K.Atom(state(m)[0])) else m.fail()

    def set_mode(m):
        """:set_mode(#printer_spooler, Mode) -- LABELS"""
        new, jobs = K.deref(m.x[0]).name, state(m)[1]
        if new == 'direct':
            for j in jobs:
                print_job(m, j)
            jobs = []
        save(m, new, jobs)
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
        printed(m, 'test_print', '\n'.join(TEST_PAGE))
        return m.proceed()

    def delete_job(m):
        """:delete_job(#printer_spooler, K) -- LABELS"""
        k, mode, jobs = at(m)
        if k is None:
            return m.fail()
        drop(m, SPOOL, jobs[k][0])
        save(m, mode, jobs[:k] + jobs[k + 1:])
        return m.proceed()

    def move_job(m):
        """:move_job(#printer_spooler, From, To) -- LABELS"""
        k, mode, jobs = at(m)
        if k is None:
            return m.fail()
        j = jobs.pop(k)
        jobs.insert(K.deref(m.x[1]), j)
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

    for key, f in zip(LABELS, (spooled, mode_, set_mode, listing, job_name, test_print, delete_job, move_job,
                               parameters, set_parameters)):
        assert key not in models, 'spooler: %r is modelled already' % (key,)
        assert key[2] == f.__name__.rstrip('_'), (key, f)
        models[key] = f
