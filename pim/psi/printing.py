"""kl0 models (Python) for the printer system's rest (2026-12-27): the dots
of a hardcopy and the net print files, for psi/standin/printer.esp and
net_print.esp.  Stand-ins, NOT SIMPOS.  Installed after psi/spooler.py from
the end of psi/tools_simpos.py install().  psi/readme/spooler.md.

The files (OURS):
  >sys>spool>net_print.file        a line a job for another PSI: `NETFILE NODE NAME`
  >sys>spool>net_N.spool           the job's text (the net print file)
  >sys>net>NODE>sys>spool>...          the other PSI's own spool directory
"""
import re

NP, PR = 'simpos##net_print', 'simpos##printer'
SPOOL = '>sys>spool'

LABELS = {
    (PR, 'class', 'image_text', 6):
        'OURS (selector and body: the display\'s dots in a rectangle as a page: `P1`, `W H`, then a row a line, 1 '
        'black, the plain PBM form, so a page kept on the host is a picture)',
    (NP, 'class', 'net_spooled', 4):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2: the net print file and the net print management file); '
        'selector and the files\' forms OURS',
    (NP, 'class', 'next_job', 5):
        'OURS (selector and body: the first job whose node is up, set_node/3; a job for another waits)',
    (NP, 'class', 'net_done', 2): 'OURS (selector and body: a job sent leaves the management file)',
    (NP, 'class', 'net_received', 4):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114017 p2: received into a spool file, the message to that PSI\'s spooler); '
        'the other PSI\'s disk as `>sys>net>NODE` OURS',
}


def page_codes(s):
    """S as a file's codes (tutorial.file_codes), a form feed as code 12,
    which that function has no code for"""
    import tutorial
    out = []
    for i, part in enumerate(s.split('\x0c')):
        out += ([12] if i else []) + (tutorial.file_codes(part)[:-1] if part else [])
    return out + [10]


def install(models, K, tools):
    import simpos_fs as FS

    def text(t):
        t = K.deref(t)
        # a new page's code 12 as itself, not text_of's `<000c>`
        return FS.text_of(t.codes()).replace('<000c>', '\x0c') if isinstance(t, K.Str) else None

    def lines(m, d, name):
        dd = tools['lookup'](m, d)
        fs = tools['files_named'](m, dd, name) if dd is not None else []
        s = FS.text_of(tools['codes_of'](m, fs[-1][1])).replace('<000c>', '\x0c').strip('\n') if fs else ''
        return s.split('\n') if s else []

    def drop(m, d, name):
        dd = tools['made_dir'](m, d)
        out, t = [], K.deref(m.get_slot(dd, 'entries'))
        while isinstance(t, K.Cons):
            if text(K.deref(t.args[0]).args[0]) != name:
                out.append(t.args[0])
            t = K.deref(t.args[1])
        lst = K.NIL
        for e in reversed(out):
            lst = K.Cons(e, lst)
        m.set_slot(dd, 'entries', lst)

    def write(m, d, name, s):
        drop(m, d, name)
        tools['new_file'](m, tools['made_dir'](m, d), name, page_codes(s))

    def jobs(m):
        return [ln.split(' ', 2) for ln in lines(m, SPOOL, 'net_print.file')]

    def image_text(m):
        """:image_text(#printer, X, Y, W, H, ^Text) -- LABELS"""
        import windev
        import winfb
        x, y, w, h = (K.deref(m.x[i]) for i in range(4))
        rows = windev.device(m).frame.rows
        if min(x, y) < 0 or min(w, h) < 1 or x + w > winfb.W or y + h > len(rows):
            return m.fail()
        mask = (1 << w) - 1
        page = ['P1', '%d %d' % (w, h)]
        page += [bin(rows[r] >> (winfb.W - x - w) & mask | 1 << w)[3:] for r in range(y, y + h)]
        out = K.Str('')
        codes = []
        for ln in page:
            codes += [0x2121 if c == ' ' else 0x2300 | ord(c) for c in ln] + [10]
        out.set_codes(codes[:-1])
        return m.proceed() if m.unify(m.x[4], out) else m.fail()

    def net_spooled(m):
        """:net_spooled(#net_print, Node, Name, Text) -- LABELS"""
        node, name, s = (text(m.x[i]) for i in range(3))
        if not node or not name or s is None or re.search(r'[\s>]', node):
            return m.fail()
        js = jobs(m)
        used = [int(j[0][4:-6]) for j in js]
        f = 'net_%d.spool' % (max(used) + 1 if used else 0)
        write(m, SPOOL, f, s)
        write(m, SPOOL, 'net_print.file', '\n'.join(' '.join(j) for j in js + [[f, node, name]]))
        return m.proceed()

    def next_job(m):
        """:next_job(#net_print, ^File, ^Node, ^Name, ^Text) -- LABELS"""
        up, t = [], K.deref(m.get_slot(K.ClassRef(NP), 'nodes'))
        while isinstance(t, K.Cons):
            up.append(text(t.args[0]))
            t = K.deref(t.args[1])
        for f, node, name in jobs(m):
            if node in up:
                body = K.Str('')
                body.set_codes(page_codes('\n'.join(lines(m, SPOOL, f)))[:-1])
                vals = [K.Str(f), K.Str(node), K.Str(name), body]
                return m.proceed() if all(m.unify(m.x[i], v) for i, v in enumerate(vals)) else m.fail()
        return m.fail()

    def net_done(m):
        """:net_done(#net_print, File) -- LABELS"""
        f = text(m.x[0])
        drop(m, SPOOL, f)
        write(m, SPOOL, 'net_print.file', '\n'.join(' '.join(j) for j in jobs(m) if j[0] != f))
        return m.proceed()

    def net_received(m):
        """:net_received(#net_print, Node, Name, Text) -- LABELS"""
        node, name, s = (text(m.x[i]) for i in range(3))
        d = '>sys>net>%s%s' % (node, SPOOL)
        old = lines(m, d, 'management.file') or ['mode spool']
        used = [int(ln[4:ln.index('.')]) for ln in old[1:]]
        f = 'job_%d.spool' % (max(used) + 1 if used else 0)
        write(m, d, f, s)
        write(m, d, 'management.file', '\n'.join(old + ['%s 1 0 %s' % (f, name)]))
        return m.proceed()

    for key, f in zip(LABELS, (image_text, net_spooled, next_job, net_done, net_received)):
        assert key not in models, 'net_print: %r is modelled already' % (key,)
        assert key[2] == f.__name__, (key, f)
        models[key] = f
