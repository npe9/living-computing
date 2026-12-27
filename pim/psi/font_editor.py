#!/usr/bin/env python3
"""The PSI font editor (REC-S19), reconstructed from TM-112 (user guide)
and TM-115 (implementation notes): install, the data models, the drive.
OURS code.  The design note, with every label and page, is
psi/readme/font_editor.md; the ESP program is psi/font_editor/*.esp
(package `font_editor`); the font formats psi/font_files.py.

    python3 -I psi/font_editor.py run [--png DIR] [--upto STAGE]
        the system menu's font_editor item, then TM-112 ch. 3's "first
        trip" as a script (TRIP below): the character mode, the pattern
        mode's commands, CREATE, FLOPPY, DISC save and load (an unknown
        name first), the scroll menus, SET SAMPLE, SCALE, test_11's `A`
        edited, stored, a save answered n then y, EXIT; prints each stage
        and the read-back verdict (the saved font loaded by SIMPOS's own
        :create(#font, ...), psi/standin/font.esp, and compared)
    python3 -I psi/font_editor.py roundtrip
        the six held psdpim fonts decoded and re-encoded, byte-equal

INSTALL (OURS, the way psi/chal.py installs CHAL): the program's classes
compiled into the package `font_editor` and put in the machine's library;
the item {"font_editor", font_editor##font_editor} added after the held
login.com's first column's last item in this session's copy of login.com
(SCREENSHOT: the museum video's system menu shows `font_editor` as the
first column's last item, docs/simpos/subsystems/notes/video.md §3;
TM-115 p109 recommends the entry; the place in the held 1989 login.com
OURS).  The models are put in the machine's own copy of the model table.

THE FILES the editor writes are OURS scratch, never a held file: the
1985 pair and fonts.bin in >sys>user>font (TM-112 PDF p8 §2.2), and an
f822 copy `<name>.font` beside them for SIMPOS's own font loader
(psi/simpos_fs.py PLACED, keyed by this directory; a held path is
refused, `guard`).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import font_files as FF  # noqa: E402

PACKAGE = 'font_editor'
SRC = os.path.join(HERE, 'font_editor')
FILES = ('windows.esp', 'program.esp')
FONT_DIR = '>sys>user>font'               # TM-112 PDF p8 §2.2, TM-115 p13 (RM)
NAMES_FILE = 'fonts.bin'                  # TM-112 PDF p8 (RM)
MENU_ANCHOR = '{"pattern editor",simpos##pattern_editor}'
MENU_ITEM = '{"font_editor",    font_editor##font_editor}'
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


# ---------------------------------------------------------------- compile

_COMPILED = None


def compile_package():
    global _COMPILED
    if _COMPILED is None:
        import espc
        text = ''
        for f in FILES:        # one text, so each file knows the other's classes
            with open(os.path.join(SRC, f)) as fh:
                text += fh.read() + '\n'
        ts, failed = espc.compile_text(text, PACKAGE, path=SRC)
        if failed:
            raise SystemExit('font_editor: does not compile: %r' % (failed,))
        _COMPILED = ts
    return _COMPILED


def login_com_text(held):
    """this session's login.com: the font_editor item after the first
    column's last (module doc)"""
    assert held.count(MENU_ANCHOR) == 1, "login.com: the first column's last item moved"
    return held.replace(MENU_ANCHOR, MENU_ANCHOR + ',\n           ' + MENU_ITEM)


def install(m):
    """the font editor on machine M (module doc)"""
    import chal
    import simpos_fs as FS
    install_program(m)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))


def install_program(m):
    """the program without its menu item (the system menu's `pattern
    editor` starts it too: psi/standin/pattern_editor.esp)"""
    import kl0 as K
    import simpos_fs as FS
    for t in compile_package():
        m.lib.add(t)
    if m.models is K.SIMPOS_MODELS:
        m.models = dict(m.models)
    for k, fn in models(K).items():
        m.models[k] = fn
    m.font_editor = State()
    # TM-112 PDF p8 §2.2: the user makes sure >sys>user>font exists before
    # the first run (here made at install, OURS)
    import simpos_tools as ST
    ST.directory(m, FONT_DIR)
    for p in [p for p in FS.PLACED if p.startswith(FONT_DIR + '>')]:
        del FS.PLACED[p]


# ------------------------------------------------------------------ state

class Edit:
    """The pattern mode's state (TM-115 ch. 5: as_edit_pattern_window's
    tables, edit_record; the registers, pattern_registers_window p49-53).
    Dots are squares of the pattern window, (x, y) from its top-left."""

    def __init__(self):
        self.cols, self.rows = 50, 44
        self.black, self.grey = set(), set()
        self.colour, self.shape = 'black', 'dot'
        # the box: TM-115 p68-69 the default from font_13's space, 13 x 19,
        # bias 3 (PROSE); placed in the middle (OURS)
        self.box = [(self.cols - 13) // 2, (self.rows - 19) // 2, 13, 19, 3]
        self.stack = []                 # the protected register (a stack)
        self.registers = {}             # n >= 1: a set of dots
        self.nregs = 17
        self.sample = []                # [Glyph] drawn in the sample window
        self.params = (13, 19, 3)

    def extent(self, cols, rows):
        self.cols, self.rows = cols, rows
        bx, by, bw, bh, b = self.box
        self.box = [min(bx, max(0, cols - bw)), min(by, max(0, rows - bh)), bw, bh, b]

    def baseline(self):
        bx, by, bw, bh, b = self.box
        return by + bh - b

    def record(self, which):
        """the dots inside the box as a Glyph (code 0), or None"""
        bx, by, bw, bh, b = self.box
        dots = {(x - bx, y - by) for x, y in getattr(self, which)
                if bx <= x < bx + bw and by <= y < by + bh}
        if not dots:
            return None
        return FF.Glyph.from_dots(0, bw, bh, b, dots)

    def put(self, which, g):
        if g is None:
            setattr(self, which, set())
            return
        if which == 'black':
            # INFERENCE (TM-112 PDF p11 §3.3.1, "the pattern you want to
            # modify will be displayed there as the black pattern"): the
            # box takes the black record's size and bias, so a character
            # edited goes back at its own size
            bx, by = self.box[0], self.box[1]
            self.box = [min(bx, max(0, self.cols - g.w)), min(by, max(0, self.rows - g.h)),
                        g.w, g.h, g.bias]
            self.params = (g.w, g.h, g.bias)
        bx = self.box[0]
        top = self.baseline() - (g.h - g.bias)
        setattr(self, which, {(bx + x, top + y) for x, y in g.dots()})


class State:
    def __init__(self):
        self.fonts = {}         # handle -> FF.Font
        self.records = {}       # handle -> FF.Glyph
        self.edits = {}         # handle -> Edit
        self.next = 1

    def new(self, table, obj):
        h = self.next
        self.next += 1
        table[h] = obj
        return h


def state(m):
    return m.font_editor


# --------------------------------------------------------------- the files

def guard(path):
    """refuse a held path (the brief: never overwrite a held font file)"""
    import simpos_fs as FS
    if not path.startswith(FONT_DIR + '>'):
        raise ValueError('font_editor: %s is outside %s' % (path, FONT_DIR))
    if FS.raw_of(path) is not None and path not in FS.PLACED:
        raise ValueError('font_editor: %s is a held file' % path)


def write_file(m, name, words=None, raw=None):
    """a new version of >sys>user>font>NAME holding WORDS (16-bit) or RAW
    bytes (TM-115 p14 "Creates new files each time")"""
    import kl0 as K
    import simpos_fs as FS
    import simpos_tools as ST
    path = FONT_DIR + '>' + name
    guard(path)
    if raw is not None:
        words = FF.bytes_words(raw)
        FS.PLACED[path] = raw
    d = ST.directory(m, FONT_DIR)
    old = [n for n in entries(m, d) if n[0] == name]
    version = 1 + max([K.deref(m.get_slot(f, 'version')) for _, f in old], default=0)
    f = K.new_instance(m.lib, 'simpos##binary_file', m)   # not make_instance: it resets m
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', version)
    m.set_slot(f, 'size', 2 * len(words))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, version)))
    m.set_slot(f, 'directory', d)
    s = K.Str('')
    s.set_codes(list(words))
    m.set_slot(f, 'contents', s)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))
    return f


def entries(m, d):
    import kl0 as K
    out, t = [], K.deref(m.get_slot(d, 'entries'))
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        out.append((K.deref(e.args[0]).text, K.deref(e.args[1])))
        t = K.deref(t.args[1])
    return out


def read_words(m, name):
    """the newest >sys>user>font>NAME's words, or None"""
    import kl0 as K
    import simpos_tools as ST
    d = ST.directory(m, FONT_DIR, make=False)
    if d is None:
        return None
    vs = [(K.deref(m.get_slot(f, 'version')), f) for n, f in entries(m, d) if n == name]
    if not vs:
        return None
    f = max(vs, key=lambda v: v[0])[1]
    return K.deref(m.get_slot(f, 'contents')).codes()


def font_names(m):
    w = read_words(m, NAMES_FILE)
    return FF.decode_names(w) if w else []


def save_font(m, font):
    """TM-115 p96 save_font, p21 save: the pair, then the name registered;
    the f822 copy for SIMPOS's loader (OURS, module doc)"""
    head, pat = FF.encode_pair(font)
    write_file(m, font.name + 'hd.bin', head)
    write_file(m, font.name + 'pat.bin', pat)
    write_file(m, font.name + '.font', raw=FF.encode_f822(font))
    names = font_names(m)
    if font.name not in names:
        write_file(m, NAMES_FILE, FF.encode_names(names + [font.name]))


def load_font(m, name):
    """TM-115 p96 load_font: a registered name's pair; else (OURS) a held
    font:NAME.font, read as f822 (the later SIMPOS format), so the held
    fonts can be edited (saved under >sys>user>font, never back)"""
    import simpos_fs as FS
    if name in font_names(m):
        head, pat = read_words(m, name + 'hd.bin'), read_words(m, name + 'pat.bin')
        if head is not None and pat is not None:
            return FF.decode_pair(head, pat, name)
    raw = FS.raw_of('%s>%s.font' % (FS.FONT, name))
    if raw is not None:
        try:
            f = FF.decode_f822(raw, name)
        except ValueError:
            return None
        return f
    return None


# ----------------------------------------------------- the character mode

PAGE_COLS, PAGE_ROWS = 13, 21           # TM-112 PDF p25: 0..C, 0..14 (SCREENSHOT)
STEP_X, STEP_Y = 78, 41                 # OURS: measured from the same figure
LEFT, BASE = 14, 30                     # OURS: a glyph's left, a row's base line


def view_glyphs(font, row0, col0):
    out = []
    if font is None:
        return out
    for code, g in font.glyphs.items():
        r, c = (code >> 8) - row0, (code & 0xff) - col0
        if 0 <= r < PAGE_ROWS and 0 <= c < PAGE_COLS:
            out.append((code, r, c, g))
    return sorted(out)


def glyph_place(r, c, g):
    """the glyph's top-left in the font display (OURS)"""
    return LEFT + c * STEP_X, r * STEP_Y + BASE - (g.h - g.bias)


def runs_of(g, ox=0, oy=0):
    """horizontal runs {x, y, len} of a glyph's black dots"""
    out = []
    for y, row in enumerate(g.rows):
        x = 0
        while x < g.w:
            if row >> (g.w - 1 - x) & 1:
                x0 = x
                while x < g.w and row >> (g.w - 1 - x) & 1:
                    x += 1
                out.append((ox + x0, oy + y, x - x0))
            else:
                x += 1
    return out


def dot_runs(dots):
    out = []
    for y in sorted({y for _, y in dots}):
        xs = sorted(x for x, yy in dots if yy == y)
        i = 0
        while i < len(xs):
            j = i
            while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1:
                j += 1
            out.append((xs[i], y, j - i + 1))
            i = j + 1
    return out


# --------------------------------------------------------------- the models

def models(K):
    """{key: model}: every model labelled in LABELS"""
    import simpos_fs as FS
    C = PACKAGE + '##font_store'
    new = {}

    def ints(m, i):
        v = K.deref(m.x[i])
        if not isinstance(v, int):
            raise K.Refusal('unbound argument' if isinstance(v, K.Var) else 'simpos',
                            'font_store: argument %d %r' % (i, v))
        return v

    def text(m, i):
        v = K.deref(m.x[i])
        if isinstance(v, K.Str):
            return FS.text_of(v.codes())
        if isinstance(v, K.Atom):
            return v.name
        raise K.Refusal('simpos', 'font_store: argument %d %r is not a string' % (i, v))

    def atom(m, i):
        v = K.deref(m.x[i])
        if not isinstance(v, K.Atom):
            raise K.Refusal('simpos', 'font_store: argument %d %r is not an atom' % (i, v))
        return v.name

    def lst(items):
        out = K.NIL
        for it in reversed(items):
            out = K.Cons(it, out)
        return out

    def vec(*a):
        return K.Vec(list(a))

    def ret(m, i, v):
        return m.proceed() if m.unify(m.x[i], v) else m.fail()

    def font_of(m, i):
        h = K.deref(m.x[i])
        return state(m).fonts.get(h) if isinstance(h, int) and h else None

    def edit_of(m, i):
        return state(m).edits[ints(m, i)]

    def rec_of(m, i):
        v = K.deref(m.x[i])
        if isinstance(v, int):
            return state(m).records[v]
        return None

    def rec_term(m, g):
        if g is None:
            return K.Atom('nil')
        return state(m).new(state(m).records, g)

    # -- fonts and files
    def new_font(m):
        return ret(m, 1, state(m).new(state(m).fonts, FF.Font(text(m, 0))))

    def font_name(m):
        f = font_of(m, 0)
        return ret(m, 1, K.Str(f.name if f else ''))

    def registered(m):
        return m.proceed() if text(m, 0) in font_names(m) else m.fail()

    def load(m):
        f = load_font(m, text(m, 0))
        if f is None:
            return m.fail()
        return ret(m, 1, state(m).new(state(m).fonts, f))

    def save(m):
        f = font_of(m, 0)
        if f is None:
            return m.fail()
        save_font(m, f)
        return m.proceed()

    def get_record(m):
        f = font_of(m, 0)
        g = f.glyphs.get(ints(m, 1)) if f else None
        return ret(m, 2, rec_term(m, g))

    def set_record(m):
        f, code, g = font_of(m, 0), ints(m, 1), rec_of(m, 2)
        if f is None:
            return m.fail()
        if g is None:
            f.glyphs.pop(code, None)
        else:
            f.glyphs[code] = FF.Glyph(code, g.w, g.h, g.bias, g.rows)
        return m.proceed()

    def first_view(m):
        f = font_of(m, 0)
        pages = {}
        for c in (f.codes() if f else []):
            p = ((c >> 8) // PAGE_ROWS * PAGE_ROWS, (c & 0xff) // PAGE_COLS * PAGE_COLS)
            pages[p] = pages.get(p, 0) + 1
        r0, c0 = max(sorted(pages), key=lambda p: pages[p]) if pages else (0, 0)
        return ret(m, 1, r0) if m.unify(m.x[2], c0) else m.fail()

    def code_at(m):
        r0, c0, x, y = ints(m, 1), ints(m, 2), ints(m, 3), ints(m, 4)
        c, r = (x - LEFT // 2) // STEP_X, y // STEP_Y
        if not (0 <= c < PAGE_COLS and 0 <= r < PAGE_ROWS):
            return ret(m, 5, K.Atom('nil'))
        code = ((r0 + r) << 8) | (c0 + c)
        return ret(m, 5, code if code < 65536 else K.Atom('nil'))

    def column_labels(m):
        c0 = ints(m, 1)
        return ret(m, 2, lst([vec(LEFT + c * STEP_X, 20, K.Str('%X' % (c0 + c)))
                              for c in range(PAGE_COLS) if c0 + c < 256]))

    def row_labels(m):
        r0 = ints(m, 1)
        return ret(m, 2, lst([vec(40, r * STEP_Y + BASE - 12, K.Str('%X' % (r0 + r)))
                              for r in range(PAGE_ROWS) if r0 + r < 256]))

    def display_runs(m):
        f, r0, c0 = font_of(m, 0), ints(m, 1), ints(m, 2)
        sel = K.deref(m.x[3])
        rs, frames = [], []
        for code, r, c, g in view_glyphs(f, r0, c0):
            x, y = glyph_place(r, c, g)
            rs += runs_of(g, x, y)
            if code == sel:
                frames.append((x - 3, y - 3, g.w + 6, g.h + 6))
        if isinstance(sel, int) and not any(code == sel for code, *_ in view_glyphs(f, r0, c0)):
            r, c = (sel >> 8) - r0, (sel & 0xff) - c0
            if 0 <= r < PAGE_ROWS and 0 <= c < PAGE_COLS:
                frames.append((LEFT + c * STEP_X - 3, r * STEP_Y + BASE - 20, 26, 26))
        return ret(m, 4, lst([vec(*t) for t in rs])) if m.unify(
            m.x[5], lst([vec(*t) for t in frames])) else m.fail()

    def record_look(m):
        g, flag = rec_of(m, 0), ints(m, 1)
        rs, frames = [], []
        if g is not None:
            ox, oy = max(4, (131 - g.w) // 2), max(4, (240 - g.h) // 2)
            rs = runs_of(g, ox, oy)
        if flag:
            frames.append((3, 3, 125, 240))
        return ret(m, 2, lst([vec(*t) for t in rs])) if m.unify(
            m.x[3], lst([vec(*t) for t in frames])) else m.fail()

    # -- the dialogues' filters (TM-115 p92-94)
    def filtered(m):
        s = ''.join(ch for ch in text(m, 0) if ch.isascii() and (ch.isalnum() or ch == '_'))[:256]
        return ret(m, 1, K.Str(s) if s else K.Atom('abort'))

    def yes_no(m):
        s = text(m, 0).strip()
        return ret(m, 1, K.Atom('yes' if s in ('', 'y', 'Y') else 'no'))

    def codes_list(m):
        import re
        nums = [int(n) for n in re.findall(r'\d+', text(m, 0))][:10]
        return ret(m, 1, lst(nums) if nums else K.Atom('abort'))

    def grid_size(m):
        s = text(m, 0)
        if not (s.isdigit() and 1 <= len(s) <= 2):
            return ret(m, 1, K.Atom('abort'))
        return ret(m, 1, min(25, max(5, int(s))))

    # -- the pattern mode
    def new_edit(m):
        return ret(m, 1, state(m).new(state(m).edits, Edit()))

    def grid_layout(m):
        g, mode = ints(m, 0), atom(m, 1)
        items = []
        t = K.deref(m.x[2])
        while isinstance(t, K.Cons):
            items.append(list(K.deref(t.args[0]).args))
            t = K.deref(t.args[1])
        if mode == 'pattern_mode':
            cols = (1280 - 276) // g
            rows = (944 - 6) // (g + 1)
            left, up = 1280 - cols * g, 944 - rows * g
            for it in items:
                name = K.deref(it[0]).name
                if name == 'registers_window':
                    it[2:6] = [left, 0, cols * g, up]
                elif name == 'pattern_window':
                    it[2:6] = [left, up, cols * g, rows * g]
                else:
                    it[4] = left
            e = state(m).edits.get(1)
            for ed in state(m).edits.values():
                ed.extent(cols, rows)
                ed.nregs = max(1, (cols * g) // (cols + 6))
        return ret(m, 3, lst([K.Vec(it) for it in items]))

    def set_grid(m):
        return m.proceed()

    def brush(m):
        e, item = edit_of(m, 0), atom(m, 1)
        if item in ('black', 'white', 'inverse'):
            e.colour = item
        elif item in ('dot', 'square', 'line'):
            e.shape = item
        elif item == 'cycle':
            e.colour = {'black': 'white', 'white': 'inverse', 'inverse': 'black'}[e.colour]
        return m.proceed()

    def paint(m):
        e, x, y, g = edit_of(m, 0), ints(m, 1), ints(m, 2), ints(m, 3)
        cx, cy = x // g, y // g
        pts = {'dot': [(0, 0)], 'line': [(-1, 0), (0, 0), (1, 0)],
               'square': [(i, j) for j in (-1, 0, 1) for i in (-1, 0, 1)]}[e.shape]
        for dx, dy in pts:
            p = (cx + dx, cy + dy)
            if not (0 <= p[0] < e.cols and 0 <= p[1] < e.rows):
                continue
            if e.colour == 'black':
                e.black.add(p)
            elif e.colour == 'white':
                e.black.discard(p)
            else:
                e.black.symmetric_difference_update({p})
        return m.proceed()

    def clear(m):
        e, which = edit_of(m, 0), atom(m, 1)
        if which in ('all', 'black'):
            e.black = set()
        if which in ('all', 'grey'):
            e.grey = set()
        return m.proceed()

    def move(m):
        e, which = edit_of(m, 0), atom(m, 1)
        x0, y0, x1, y1, g = (ints(m, i) for i in range(2, 7))
        dx, dy = x1 // g - x0 // g, y1 // g - y0 // g
        for w in (('black', 'grey') if which == 'all' else (which,)):
            setattr(e, w, {(x + dx, y + dy) for x, y in getattr(e, w)
                           if 0 <= x + dx < e.cols and 0 <= y + dy < e.rows})
        return m.proceed()

    def add(m):
        e = edit_of(m, 0)
        e.black |= e.grey
        e.grey = set()
        return m.proceed()

    def swap(m):
        e = edit_of(m, 0)
        e.black, e.grey = e.grey, e.black
        return m.proceed()

    def cut(m):
        e = edit_of(m, 0)
        x0, y0, x1, y1, g = (ints(m, i) for i in range(1, 6))
        ax, bx = sorted((x0 // g, x1 // g))
        ay, by = sorted((y0 // g, y1 // g))
        part = {(x, y) for x, y in e.black if ax <= x <= bx and ay <= y <= by}
        e.stack.append(part)
        return m.proceed()

    def put(m):
        e, which, g = edit_of(m, 0), atom(m, 1), rec_of(m, 2)
        e.put(which, g)
        return m.proceed()

    def record(m):
        e, which = edit_of(m, 0), atom(m, 1)
        return ret(m, 2, rec_term(m, e.record(which)))

    def edit_runs(m):
        e, which = edit_of(m, 0), atom(m, 1)
        return ret(m, 2, lst([vec(*t) for t in dot_runs(getattr(e, which))]))

    def box_lines(m):
        e, g = edit_of(m, 0), ints(m, 1)
        bx, by, bw, bh, _b = e.box
        x0, y0, x1, y1, yb = bx * g, by * g, (bx + bw) * g, (by + bh) * g, e.baseline() * g
        ls = [(x0, y0, x1, y0), (x0, y1, x1, y1), (x0, y0, x0, y1), (x1, y0, x1, y1),
              (x0, yb, x1, yb)]
        return ret(m, 2, lst([vec(*t) for t in ls]))

    def box_reshape(m):
        """TM-112 PDF p19 B.3.7 2: the line nearest the click moves one
        square towards the mouse (RM); nearest by squares (OURS)"""
        e, x, y, g = edit_of(m, 0), ints(m, 1), ints(m, 2), ints(m, 3)
        bx, by, bw, bh, b = e.box
        fx, fy = x / g, y / g
        yb = e.baseline()
        cand = [(abs(fx - bx), 'left'), (abs(fx - (bx + bw)), 'right'),
                (abs(fy - by), 'top'), (abs(fy - (by + bh)), 'bottom'), (abs(fy - yb), 'base')]
        side = min(cand)[1]
        if side == 'left':
            d = -1 if fx < bx else 1
            bx, bw = bx + d, bw - d
        elif side == 'right':
            bw += 1 if fx > bx + bw else -1
        elif side == 'top':
            d = -1 if fy < by else 1
            by, bh = by + d, bh - d
        elif side == 'bottom':
            d = 1 if fy > by + bh else -1
            bh, b = bh + d, b + d
        else:
            b += -1 if fy > yb else 1
        if bw >= 1 and bh >= 1 and 0 <= b <= bh:
            e.box = [bx, by, bw, bh, b]
        return m.proceed()

    def box_move(m):
        """B.3.7 3: double middle near the exterior moves the box one square
        towards the mouse (RM)"""
        e, x, y, g = edit_of(m, 0), ints(m, 1), ints(m, 2), ints(m, 3)
        bx, by, bw, bh, b = e.box
        fx, fy = x // g, y // g
        dx = -1 if fx < bx else (1 if fx >= bx + bw else 0)
        dy = -1 if fy < by else (1 if fy >= by + bh else 0)
        if 0 <= bx + dx and bx + dx + bw <= e.cols and 0 <= by + dy and by + dy + bh <= e.rows:
            e.box = [bx + dx, by + dy, bw, bh, b]
        return m.proceed()

    def real_sample(m):
        e = edit_of(m, 0)
        g = e.record('black')
        e.sample = [g] if g else []
        e.params = (e.box[2], e.box[3], e.box[4])
        return m.proceed()

    def set_sample(m):
        e, f = edit_of(m, 0), font_of(m, 1)
        codes = []
        t = K.deref(m.x[2])
        while isinstance(t, K.Cons):
            codes.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        e.sample = [f.glyphs[c] for c in codes if f and c in f.glyphs]
        return m.proceed()

    def sample_runs(m):
        e = edit_of(m, 0)
        rs, x = [], 8
        base = 8 + max((g.h - g.bias for g in e.sample), default=0)
        for g in e.sample:
            rs += runs_of(g, x, base - (g.h - g.bias))
            x += g.w + 2
        return ret(m, 1, lst([vec(*t) for t in rs]))

    def parameter_items(m):
        w, h, b = edit_of(m, 0).params
        col = lambda *a: lst([vec(K.Str(s), K.Atom('string'), K.Atom(i), K.Str(''))  # noqa: E731
                              for s, i in a])
        return ret(m, 1, lst([col(('Width', 'width'), ('Height', 'height'), ('Bias', 'bias')),
                              col((str(w), 'width'), (str(h), 'height'), (str(b), 'bias'))]))

    # -- the registers (TM-112 PDF p19 B.3.6; TM-115 p103 automatic_registers)
    def reg_box(e, n):
        w = e.cols + 6
        return n * w, 0, w, e.rows + 6

    def register_at(m):
        e, x = edit_of(m, 0), ints(m, 1)
        n = x // (e.cols + 6)
        return ret(m, 2, n if 0 <= n < e.nregs else K.Atom('nil'))

    def register_click(m):
        e, n, click = edit_of(m, 0), K.deref(m.x[1]), atom(m, 2)
        if not isinstance(n, int):
            return m.proceed()
        if click == 'mouse#mm':
            e.stack, e.registers = [], {}
        elif click == 'mouse#m':
            if n > 0 and e.black:
                e.registers[n] = set(e.black)
        elif click == 'mouse#l':
            if n == 0:
                if not e.black:
                    if e.stack:
                        e.black = e.stack.pop()
                else:
                    old = e.black
                    e.black = e.stack.pop() if e.stack else set()
                    e.stack.append(old)
            elif n not in e.registers:
                if e.black:
                    e.registers[n] = set(e.black)
            else:
                old = e.black
                e.black = set(e.registers[n])
                if old:
                    e.stack.append(old)
        return m.proceed()

    def register_look(m):
        e = edit_of(m, 0)
        frames, rs = [], []
        for n in range(e.nregs):
            x, y, w, h = reg_box(e, n)
            frames.append((x + 1, y + 1, w - 2, h - 2))
            dots = (e.stack[-1] if e.stack else set()) if n == 0 else e.registers.get(n, set())
            rs += [(x + 3 + a, y + 3 + b, ln) for a, b, ln in dot_runs(dots)]
        return ret(m, 1, lst([vec(*t) for t in frames])) if m.unify(
            m.x[2], lst([vec(*t) for t in rs])) else m.fail()

    for name, arity, fn in [
            ('new_font', 3, new_font), ('font_name', 3, font_name),
            ('registered', 2, registered), ('load_font', 3, load),
            ('save_font', 2, save), ('get_record', 4, get_record),
            ('set_record', 4, set_record), ('first_view', 4, first_view),
            ('code_at', 7, code_at), ('column_labels', 4, column_labels),
            ('row_labels', 4, row_labels), ('display_runs', 7, display_runs),
            ('record_look', 5, record_look), ('filtered', 3, filtered),
            ('yes_no', 3, yes_no), ('codes_list', 3, codes_list),
            ('grid_size', 3, grid_size), ('new_edit', 3, new_edit),
            ('grid_layout', 5, grid_layout), ('set_grid', 3, set_grid),
            ('brush', 3, brush), ('paint', 5, paint), ('clear', 3, clear),
            ('move', 8, move), ('add', 2, add), ('swap', 2, swap), ('cut', 7, cut),
            ('put', 4, put), ('record', 4, record), ('edit_runs', 4, edit_runs),
            ('box_lines', 4, box_lines), ('box_reshape', 5, box_reshape),
            ('box_move', 5, box_move), ('real_sample', 2, real_sample),
            ('set_sample', 4, set_sample), ('sample_runs', 3, sample_runs),
            ('parameter_items', 3, parameter_items), ('register_at', 4, register_at),
            ('register_click', 4, register_click), ('register_look', 4, register_look)]:
        key = (C, 'class', name, arity)
        assert key in LABELS, 'font_editor: %r has no label' % (key,)
        new[key] = fn
    return new


_RM = 'RECONSTRUCTED-FROM-MANUAL'
LABELS = {('font_editor##font_store', 'class', n, a): lab for n, a, lab in [
    ('new_font', 3, _RM + ' (TM-115 p96 new_font, p20 edited_font create/3; body OURS)'),
    ('font_name', 3, _RM + ' (TM-115 p19 get_name)'),
    ('registered', 2, _RM + ' (TM-115 p97 registrated_name: the name in fonts.bin)'),
    ('load_font', 3, _RM + ' (TM-115 p96 load_font, p19-20 load; the held f822 fallback OURS)'),
    ('save_font', 2, _RM + ' (TM-115 p96 save_font, p20-22 save; the f822 copy OURS)'),
    ('get_record', 4, _RM + ' (TM-115 p20 get_record: nil when none)'),
    ('set_record', 4, _RM + ' (TM-115 p20 set_record: a copy stored; nil deletes)'),
    ('first_view', 4, 'OURS (the page holding the most characters shown after a load)'),
    ('code_at', 7, _RM + ' (TM-112 PDF p11 §3.3.2: code = row * 256 + column; cells OURS)'),
    ('column_labels', 4, _RM + ' (TM-112 PDF p11, p25: hexadecimal column numbers; places OURS)'),
    ('row_labels', 4, _RM + ' (TM-112 PDF p11, p25: hexadecimal row numbers; places OURS)'),
    ('display_runs', 7, _RM + ' (TM-112 PDF p25: patterns in rows and columns, the selected '
     'one framed; cells OURS)'),
    ('record_look', 5, 'INFERENCE (TM-115 p31, p46: the grey/black window shows its pattern; '
     'the flag shown as a frame OURS)'),
    ('filtered', 3, _RM + ' (TM-115 p92 ask_for: letters, digits, `_`, at most 256)'),
    ('yes_no', 3, _RM + ' (TM-115 p93 ask_confirmation: y, Y or CR is yes)'),
    ('codes_list', 3, _RM + ' (TM-112 PDF p18 B.3.3 3: Code_0,...,Code_n, up to 10; TM-115 p94 '
     'read_number: decimal figures)'),
    ('grid_size', 3, _RM + ' (TM-115 p104 check_grid_size: 1 or 2 figures; p36: 5 to 25)'),
    ('new_edit', 3, 'OURS (the pattern mode\'s state, TM-115 ch. 5\'s tables)'),
    ('grid_layout', 5, _RM + ' (TM-115 p35-37: the pattern window a multiple of the grid size, '
     'the registers as many as fit; dots OURS)'),
    ('set_grid', 3, 'OURS (no state beyond grid_layout/5)'),
    ('brush', 3, _RM + ' (TM-112 PDF p17 B.3.1; double left cycles black, white, inverse, PDF p6)'),
    ('paint', 5, _RM + ' (TM-112 PDF p17 B.3.1: dot, line = left and right too, square = the '
     'eight around)'),
    ('clear', 3, _RM + ' (TM-112 PDF p17-19 CLEAR, CLEAR BLACK, CLEAR GREY)'),
    ('move', 8, _RM + ' (TM-112 PDF p18-19 MOVE, MOVE BLACK, MOVE GREY: origin and destination)'),
    ('add', 2, _RM + ' (TM-112 PDF p19 ADD: grey added to black; the grey cleared OURS)'),
    ('swap', 2, _RM + ' (TM-112 PDF p19 SWAP)'),
    ('cut', 7, _RM + ' (TM-112 PDF p18 CUT: the black part in the rectangle to the first register)'),
    ('put', 4, _RM + ' (TM-115 p101 set_record: a record shown in the box; the base line '
     'alignment OURS)'),
    ('record', 4, _RM + ' (TM-112 PDF p10: only the part inside the box goes to the font)'),
    ('edit_runs', 4, 'OURS (the dots drawn as runs)'),
    ('box_lines', 4, _RM + ' (TM-112 PDF p9 §3.2.5: a rectangle cut by the base line)'),
    ('box_reshape', 5, _RM + ' (TM-112 PDF p19 B.3.7 2; nearest line OURS)'),
    ('box_move', 5, _RM + ' (TM-112 PDF p19 B.3.7 3)'),
    ('real_sample', 2, _RM + ' (TM-112 PDF p18 REAL SIZE: the black part in the box at real size, '
     'the parameters from the box)'),
    ('set_sample', 4, _RM + ' (TM-112 PDF p18 SET SAMPLE; TM-115 p104 load_record_list)'),
    ('sample_runs', 3, 'OURS (the sample drawn left to right on one base line)'),
    ('parameter_items', 3, _RM + ' (TM-112 PDF p9-10, p25: Width, Height, Bias)'),
    ('register_at', 4, _RM + ' (TM-115 p35-37: register boxes a pattern window wide plus a frame '
     'of 3)'),
    ('register_click', 4, _RM + ' (TM-112 PDF p19 B.3.6; TM-115 p103 automatic_registers)'),
    ('register_look', 4, _RM + ' (TM-112 PDF p25: the boxes across the top; dots OURS)'),
]}


# ---------------------------------------------------------------- the drive

# the places clicked, MEASURED on the drawn screens (--png): the system
# menu's eighth row of the first column; the character mode's menus; the
# pattern mode's menus (TM-112 PDF p25's order), the registers
SYSTEM_MENU = (640, 560)
FONT_EDITOR_ITEM = (730, 701)
CHAR = {'up': (18, 10), 'down': (52, 10), 'left': (1162, 10), 'right': (1194, 10),
        'exit': (1178, 72), 'create': (1188, 88), 'disc': (1178, 104),
        'floppy': (1188, 120), 'edit': (1178, 136),
        'save into file': (1190, 131), 'load from file': (1190, 147),
        'grey': (1200, 560), 'black': (1200, 800)}
PAT = {'black': (52, 10), 'white': (52, 26), 'inverse': (52, 42),
       'dot': (145, 10), 'square': (145, 26), 'line': (145, 42),
       'char mode': (60, 93), 'help': (156, 93),
       'clear': (40, 138), 'move': (36, 154), 'set sample': (68, 170),
       'real size': (62, 186), 'scale': (40, 202),
       'clear black': (74, 274), 'move black': (68, 290), 'rotate': (46, 306),
       'reflect': (52, 322), 'cut': (30, 338), 'draw line': (62, 354), 'draw': (36, 370),
       'clear grey': (68, 458), 'add': (167, 458), 'move grey': (68, 474),
       'swap': (167, 474), 'parameters': (60, 534)}


def sq(x, y):
    """the screen dot at the middle of pattern-window square (x, y), grid 20
    (the window at (280, 64), MEASURED)"""
    return 280 + 20 * x + 10, 64 + 20 * y + 10


def reg(n):
    return 280 + 56 * n + 28, 30


def cell(r, c):
    """the screen dot of font-display cell (row r, column c) of the page"""
    return 106 + 3 + LEFT + c * STEP_X + 5, 63 + 3 + r * STEP_Y + 20


def click(p, button='l'):
    return 'click %s %d %d' % (button, p[0], p[1])


def typed(text):
    return [('text', text), 'key enter', 'quiet']


# TM-112 ch. 3, "A first trip through the font editor" (PDF p9-13), as a
# script; each stage names its section.  Then the edit of test_11's `A`
# (0x2341) for the read-back (TM-112 PDF p11-12 §3.4-3.5).
A_CELL = cell(14, 0)                # test_11's page 0x15/0x41 (first_view): row 0x23, col 0x41
TRIP = [
    ('1_char_mode', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet',
                     click(FONT_EDITOR_ITEM), 'quiet']),                         # §3.1
    ('1b_no_font', [click(CHAR['disc']), 'quiet', click(CHAR['save into file']), 'quiet']),
    ('2_pattern_mode', [click(CHAR['edit']), 'quiet']),                         # §3.1 EDIT
    ('3_dots', [click(sq(10, 10)), 'quiet', click(sq(11, 10)), 'quiet',
                click(sq(12, 11)), 'quiet']),                                    # §3.2.1
    ('4_clear', [click(PAT['clear']), 'quiet']),                                # §3.2.1 CLEAR
    ('5_square_line', [click(PAT['square']), 'quiet', click(sq(10, 10)), 'quiet',
                       click(PAT['line']), 'quiet', click(sq(10, 14)), 'quiet']),  # §3.2.1
    ('6_eraser', ['click l %d %d' % sq(10, 10), 'click l %d %d' % sq(10, 10), 'quiet',
                  click(PAT['dot']), 'quiet', click(sq(10, 10)), 'quiet']),       # double left
    ('7_cut', [click(PAT['cut']), 'quiet', click(sq(8, 8)), 'quiet',
               click(sq(12, 12)), 'quiet']),                                     # §3.2.3
    ('8_register', [click(reg(3)), 'quiet', click(PAT['clear']), 'quiet',
                    click(reg(3)), 'quiet']),                                    # §3.2.3
    ('9_swap', [click(PAT['swap']), 'quiet']),                                  # §3.2.4
    ('10_move_black', [click(PAT['black']), 'quiet', click(PAT['square']), 'quiet',
                       click(sq(20, 20)), 'quiet', click(PAT['move black']), 'quiet',
                       click(sq(20, 20)), 'quiet', click(sq(22, 18)), 'quiet']),  # §3.2.4
    ('11_add', [click(PAT['add']), 'quiet']),                                   # §3.2.4 ADD
    ('12_real_size', [click(PAT['real size']), 'quiet']),                       # §3.2.5
    ('13_not_yet', [click(PAT['rotate']), 'quiet']),                            # B.3.4 3
    ('14_char_mode', [click(PAT['char mode']), 'quiet']),                       # §3.3.1
    ('15_flag', [click(CHAR['black']), 'quiet']),                               # §3.3.1
    ('16_create', [click(cell(3, 2)), 'quiet']),                                # "asking for a font name"
    ('17_font_name', typed('font_test')),
    ('18_save', [click(CHAR['disc']), 'quiet', click(CHAR['save into file']), 'quiet']),  # §3.4
    ('19_confirm', typed('y')),
    ('20_create', [click(CHAR['create']), 'quiet']),                            # B.2.3 CREATE
    ('20b_used', typed('font_test')),                                           # TM-115 p107
    ('20c_other', typed('font_two')),
    ('20d_floppy', [click(CHAR['floppy']), 'quiet']),                           # B.2.3 FLOPPY
    ('20e_load', [click(CHAR['disc']), 'quiet', click(CHAR['load from file']), 'quiet']),  # §3.5
    ('21_unknown', typed('nofont')),                                            # TM-115 p107
    ('21_load_name', typed('test_11')),
    ('21b_down', [click(CHAR['down']), 'quiet']),                               # §3.3.2, B.2.1
    ('21c_back', [click(CHAR['up']), 'quiet', click(CHAR['right']), 'quiet',
                  click(CHAR['left']), 'quiet']),                               # B.2.1-2
    ('22_select_a', [click(A_CELL), 'quiet', click(CHAR['black']), 'quiet']),     # §3.3.1
    ('23_edit_a', [click(CHAR['edit']), 'quiet']),
    ('24_paint_a', [click(PAT['dot']), 'quiet', click(sq(24, 21)), 'quiet',
                    click(sq(24, 22)), 'quiet']),
    ('24a_erase', [click(sq(25, 22)), 'quiet', click(PAT['white']), 'quiet',
                   click(sq(25, 22)), 'quiet', click(PAT['black']), 'quiet']),  # B.3.1 white
    ('24b_sample', [click(PAT['set sample']), 'quiet']),                        # B.3.3 3
    ('24c_codes', typed('9025,9026,9027,')),
    ('24d_scale', [click(PAT['scale']), 'quiet']),                              # B.3.3 5
    ('24e_grid', typed('10')),
    ('24f_bad_grid', [click(PAT['scale']), 'quiet'] + typed('x')),               # TM-115 p104
    ('25_back', [click(PAT['char mode']), 'quiet', click(CHAR['black']), 'quiet',
                 click(A_CELL), 'quiet']),
    ('25b_save_no', [click(CHAR['disc']), 'quiet', click(CHAR['save into file']), 'quiet']),
    ('25c_answer_no', typed('n')),                                              # TM-115 p93
    ('26_save_a', [click(CHAR['disc']), 'quiet', click(CHAR['save into file']), 'quiet']),
    ('27_confirm_a', typed('y')),
    ('28_exit', [click(CHAR['exit']), 'quiet']),                                # B.2.3 EXIT
]
# the screens kept as PNGs (docs/simpos/screens/font_editor_<n>_<step>.png)
SHOTS = ['1_char_mode', '2_pattern_mode', '5_square_line', '7_cut', '8_register',
         '9_swap', '11_add', '12_real_size', '16_create', '18_save', '20b_used',
         '21_unknown', '21_load_name', '21b_down', '22_select_a', '23_edit_a', '24_paint_a', '24c_codes',
         '24e_grid', '28_exit']
# TM-112 PDF p18 B.3.4 7 (DRAW) and p19 B.3.7 2-3 (the middle clicks on the
# box): a drive of their own (2026-12-27), so TRIP's pins stay
BOX_TRIP = TRIP[0:1] + [
    ('2_pattern_mode', [click(CHAR['edit']), 'quiet']),
    ('3_reshape', ['click m %d %d' % sq(20, 20), 'quiet']),
    ('4_move', ['click m %d %d' % sq(35, 20)] * 2 + ['quiet']),
    ('5_draw', [click(PAT['draw']), 'quiet'] + [ln for x in range(4) for ln in ('moveto %d %d' % sq(3 + x, 5 + x), 'quiet')]),
    ('6_quit', [click(sq(8, 5)), 'quiet', 'moveto %d %d' % sq(12, 12), 'quiet']),
    ('7_exit', ['click r %d %d' % sq(30, 30), 'quiet']),
]
# the dots painted in `A` at 24_paint_a, in the glyph's own coordinates: the
# box takes A's 11 x 14 at (18, 12) (Edit.put), so squares (24, 21) and
# (24, 22) are its (6, 9) and (6, 10)
A_CODE = 0x2341
A_DOTS = {(6, 9), (6, 10)}


def run(plan=None, stages=None):
    import simpos_tools as ST
    return ST.run(plan or TRIP, prepare=install, stages=stages)


def executive(m):
    import kl0 as K
    return K.deref(m.get_slot(K.ClassRef(PACKAGE + '##font_executive'), 'last'))


def trace(m):
    """the editor's trace (font_executive's slot), oldest first"""
    import kl0 as K
    fe = executive(m)
    if not isinstance(fe, K.Instance):
        return []
    out, t = [], K.deref(m.get_slot(fe, 'trace'))
    while isinstance(t, K.Cons):
        out.append(K.resolve(t.args[0]))
        t = K.deref(t.args[1])
    return list(reversed(out))


def read_back(m, name, code):
    """the character CODE of >sys>user>font>NAME.font as SIMPOS's own font
    loader reads it (:create(#font, Path, F), psi/standin/font.esp ->
    windev load_font/5 -> winfb.Font): (w, h, bias, rows) or None"""
    import kl0 as K
    import windev
    (_p, f) = K.call_class_method(m, 'simpos##font', 'create',
                               [K.Str('%s>%s.font' % (FONT_DIR, name)), K.Var()])[0]
    fid = K.deref(m.get_slot(f, 'id'))
    font = windev.device(m).frame.fonts[fid]
    if code not in font.records:
        return None
    x, y, w, h, bias = font.records[code]
    return w, h, bias, [font.bits(x, y, w, r) for r in range(h)]


def expected_a():
    """test_11's held `A` with A_DOTS added (the edit the drive makes)"""
    import simpos_fs as FS
    held = FF.decode_f822(FS.raw_of(FS.FONT + '>test_11.font'))
    g = held.glyphs[A_CODE]
    return FF.Glyph.from_dots(A_CODE, g.w, g.h, g.bias, g.dots() | A_DOTS)


def main(argv):
    if argv[:1] == ['roundtrip']:
        import simpos_fs as FS
        FS.population()
        bad = 0
        for n in sorted(FS._RAW):
            if n.startswith(FS.FONT + '>') and n.endswith('.font'):
                raw = FS.raw_of(n)
                ok = FF.encode_f822(FF.decode_f822(raw)) == raw
                bad += not ok
                print('%-32s %6d bytes  %s' % (n, len(raw), 'byte-equal' if ok else 'DIFFERS'))
        return 1 if bad else 0
    if argv[:1] == ['run']:
        import tutorial
        out = argv[argv.index('--png') + 1] if '--png' in argv else None
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        sess, stop, frames = run(stages=upto)
        print('stop:', stop)
        for t in trace(sess.m):
            print('  ', t)
        got = read_back(sess.m, 'test_11', A_CODE)
        e = expected_a()
        print('read back test_11 A:', 'EQUAL' if got == (e.w, e.h, e.bias, e.rows) else 'DIFFERS')
        if out:
            os.makedirs(out, exist_ok=True)
            for i, (k, rows) in enumerate(frames.items()):
                if k in SHOTS:
                    n, step = k.split('_', 1)
                    tutorial.png(rows, os.path.join(out, 'font_editor_%s_%s.png' % (n, step)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
