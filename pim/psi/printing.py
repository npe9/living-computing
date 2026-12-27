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
    (PR, 'class', 'area_text', 8):
        'OURS (selector and body: image_text/6 of a window not shown, whose dots are an area of bitmap memory: Base, '
        'the words a row, then the rectangle)',
    (PR, 'class', 'image_changed', 5):
        'INFERENCE (kappa2 menus.esp:451-457, `EXTENTION` normal or double, `BACKGROUND` normal or reverse: each dot '
        'two by two, black for white); selector and body OURS',
    (PR, 'class', 'setting', 4):
        'OURS (selector and body: a printer setting as the codes a job holds it by, psi/printer_page.py)',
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


def codes_of_term(K, t):
    """the 16-bit codes of the string T, or None"""
    t = K.deref(t)
    return list(t.codes()) if isinstance(t, K.Str) else None


class Files:
    """The printer system's files on SIMPOS's disk, by their codes: what a
    job says is kept as it is, kanji and settings (psi/printer_page.py) too.
    TOOLS: tools_simpos.install's"""

    def __init__(self, K, tools):
        self.K, self.t = K, tools

    def read(self, m, d, name):
        """the codes of the newest D>NAME, or None"""
        dd = self.t['lookup'](m, d)
        fs = self.t['files_named'](m, dd, name) if dd is not None else []
        return self.t['codes_of'](m, fs[-1][1]) if fs else None

    def lines(self, m, d, name):
        """a management file's lines, as text"""
        import simpos_fs as FS
        s = FS.text_of(self.read(m, d, name) or []).strip('\n')
        return s.split('\n') if s else []

    def write(self, m, d, name, codes):
        """a new version D>NAME of CODES; -> the file"""
        return self.t['new_file'](m, self.t['made_dir'](m, d), name, codes)

    def write_lines(self, m, d, name, lines):
        import tutorial
        self.drop(m, d, name)
        self.write(m, d, name, tutorial.file_codes('\n'.join(lines)))

    def drop(self, m, d, name):
        """every version of D>NAME taken off the disk"""
        import simpos_fs as FS
        K = self.K
        dd = self.t['made_dir'](m, d)
        out, t = [], K.deref(m.get_slot(dd, 'entries'))
        while isinstance(t, K.Cons):
            if FS.text_of(K.deref(K.deref(t.args[0]).args[0]).codes()) != name:
                out.append(t.args[0])
            t = K.deref(t.args[1])
        lst = K.NIL
        for e in reversed(out):
            lst = K.Cons(e, lst)
        m.set_slot(dd, 'entries', lst)


def install(models, K, tools):
    import printer_page as P
    import simpos_fs as FS
    F = Files(K, tools)

    def text(t):
        t = K.deref(t)
        return FS.text_of(t.codes()) if isinstance(t, K.Str) else None

    def string(codes):
        s = K.Str('')
        s.set_codes(codes)
        return s

    def jobs(m):
        return [ln.split(' ', 2) for ln in F.lines(m, SPOOL, 'net_print.file')]

    def picture(w, h, rows):
        """the page of W x H dots ROWS (ints): the plain PBM form's codes"""
        zero = 0x2330
        out = P.jis('P1\n%d %d' % (w, h))
        for r in rows:
            out += [10] + [zero + (r >> k & 1) for k in range(w - 1, -1, -1)]
        return out

    def image_text(m):
        """:image_text(#printer, X, Y, W, H, ^Text) -- LABELS"""
        import windev
        import winfb
        x, y, w, h = (K.deref(m.x[i]) for i in range(4))
        rows = windev.device(m).frame.rows
        if min(x, y) < 0 or min(w, h) < 1 or x + w > winfb.W or y + h > len(rows):
            return m.fail()
        mask = (1 << w) - 1
        dots = [rows[r] >> (winfb.W - x - w) & mask for r in range(y, y + h)]
        return m.proceed() if m.unify(m.x[4], string(picture(w, h, dots))) else m.fail()

    def area_text(m):
        """:area_text(#printer, Base, Pitch, X, Y, W, H, ^Text) -- LABELS"""
        import windev
        base, pitch, x, y, w, h = (K.deref(m.x[i]) for i in range(6))
        if min(x, y) < 0 or min(w, h) < 1 or x + w > 16 * pitch:
            return m.fail()
        dots = windev.device(m).frame.get_rect((base, pitch, 16 * pitch, y + h), x, y, w, h)
        return m.proceed() if m.unify(m.x[6], string(picture(w, h, dots))) else m.fail()

    def image_changed(m):
        """:image_changed(#printer, Text, Extention, Background, ^Text) -- LABELS"""
        page = P.pages(codes_of_term(K, m.x[0]))[0]
        ext, back = (K.deref(m.x[i]) for i in (1, 2))
        w, h, dots = page.picture
        if ext not in (K.Atom('normal'), K.Atom('double')) or back not in (K.Atom('normal'), K.Atom('reverse')):
            return m.fail()
        if back == K.Atom('reverse'):
            dots = [r ^ (1 << w) - 1 for r in dots]
        if ext == K.Atom('double'):
            dots = [int(''.join(2 * c for c in format(r, '0%db' % w)), 2) for r in dots for _ in (0, 1)]
            w, h = 2 * w, 2 * h
        return m.proceed() if m.unify(m.x[3], string(picture(w, h, dots))) else m.fail()

    def setting(m):
        """:setting(#printer, Letter, Value, ^Codes) -- LABELS"""
        k, v = text(m.x[0]), K.deref(m.x[1])
        v = v.name if isinstance(v, K.Atom) else v
        if k == 'F' and v not in P.CELL or k != 'F' and not (isinstance(v, int) and v >= 0):
            return m.fail()
        return m.proceed() if m.unify(m.x[2], string(P.setting(k, v))) else m.fail()

    def net_spooled(m):
        """:net_spooled(#net_print, Node, Name, Text) -- LABELS"""
        node, name, s = text(m.x[0]), text(m.x[1]), codes_of_term(K, m.x[2])
        if not node or not name or s is None or re.search(r'[\s>]', node):
            return m.fail()
        js = jobs(m)
        used = [int(j[0][4:-6]) for j in js]
        f = 'net_%d.spool' % (max(used) + 1 if used else 0)
        F.write(m, SPOOL, f, s)
        F.write_lines(m, SPOOL, 'net_print.file', [' '.join(j) for j in js + [[f, node, name]]])
        return m.proceed()

    def next_job(m):
        """:next_job(#net_print, ^File, ^Node, ^Name, ^Text) -- LABELS"""
        up, t = [], K.deref(m.get_slot(K.ClassRef(NP), 'nodes'))
        while isinstance(t, K.Cons):
            up.append(text(t.args[0]))
            t = K.deref(t.args[1])
        for f, node, name in jobs(m):
            if node in up:
                vals = [K.Str(f), K.Str(node), K.Str(name), string(F.read(m, SPOOL, f) or [])]
                return m.proceed() if all(m.unify(m.x[i], v) for i, v in enumerate(vals)) else m.fail()
        return m.fail()

    def net_done(m):
        """:net_done(#net_print, File) -- LABELS"""
        f = text(m.x[0])
        F.drop(m, SPOOL, f)
        F.write_lines(m, SPOOL, 'net_print.file', [' '.join(j) for j in jobs(m) if j[0] != f])
        return m.proceed()

    def net_received(m):
        """:net_received(#net_print, Node, Name, Text) -- LABELS"""
        node, name, s = text(m.x[0]), text(m.x[1]), codes_of_term(K, m.x[2])
        d = '>sys>net>%s%s' % (node, SPOOL)
        old = F.lines(m, d, 'management.file') or ['mode spool']
        used = [int(ln[4:ln.index('.')]) for ln in old[1:]]
        f = 'job_%d.spool' % (max(used) + 1 if used else 0)
        F.write(m, d, f, s)
        F.write_lines(m, d, 'management.file', old + ['%s 1 0 %s' % (f, name)])
        return m.proceed()

    for key, f in zip(LABELS, (image_text, area_text, image_changed, setting, net_spooled, next_job, net_done, net_received)):
        assert key not in models, 'net_print: %r is modelled already' % (key,)
        assert key[2] == f.__name__, (key, f)
        models[key] = f
