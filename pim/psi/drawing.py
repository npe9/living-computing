#!/usr/bin/env python3
"""The PSI graphics tool (RCN-graphics_tool) and its drawing-class
generator, reconstructed from TM-785 "PSI図形ツール 説明書" (Aug 1989):
install, the data models, the drives.  OURS code.  The design note, with
every label and page, is psi/readme/drawing.md; the ESP program is
psi/drawing/*.esp (package `drawing`); the dots psi/draw_raster.py; the
generated program's text psi/drawing_text.py.

    python3 -I psi/drawing.py run [figure|image|generator] [--png DIR]
        a drive from the system menu (FIGURE_TRIP, IMAGE_TRIP, GEN_TRIP)
    python3 -I psi/drawing.py text [--printed]
        the generated program for TM-785 pp. 28-40's example

INSTALL (OURS, as psi/font_editor.py): the classes compiled into the
package `drawing`, TM-785 p40's forms put into the session's `simpos`
as_graphics (psi/drawing/styled_graphics.esp), and the items {'PsiDraw',
drawing##psi_drawing_tool} and {'DrawGen', drawing##drawing_class_generator}
(PRINTED, TM-785 p6, p25) after the last item of the first column of this
session's copy of login.com.

THE FILES are versions of files in the user's home `me:` unless a path is
typed; a held file is never written (psi/simpos_fs.py raw_of).
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ('../ref/pimm', '../asm', '../tools', '.'):
    sys.path.insert(0, os.path.join(HERE, _p))

import draw_raster as R       # noqa: E402
import drawing_text as DT     # noqa: E402
import wininput as W          # noqa: E402

_BACK = {W.jis(chr(c)): chr(c) for c in range(32, 127)}

PACKAGE = 'drawing'
SRC = os.path.join(HERE, 'drawing')
ITEMS = ('{"PsiDraw",        drawing##psi_drawing_tool}',
         '{"DrawGen",        drawing##drawing_class_generator}')
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


# ---------------------------------------------------------------- install

_COMPILED = {}


def source(*files):
    out = []
    for f in files:
        with open(os.path.join(SRC, f), encoding='utf-8') as fh:
            out.append(fh.read())
    return '\n'.join(out)


def compile_text(text, package):
    import espc
    ts, failed = espc.compile_text(text, package, path=SRC)
    if failed:
        raise SystemExit('%s: does not compile: %r' % (package, failed))
    return ts


def styled_graphics():
    """as_graphics with TM-785 p40's forms (psi/drawing/styled_graphics.esp)
    put first, and the class draw_dots"""
    ours = source('styled_graphics.esp')
    body, dots = ours[ours.index('class as_styled_graphics has'):].split('\nend.\n', 1)
    methods, local = body.split('\ninstance\n', 1)[1].split('\nlocal\n', 1)
    with open(os.path.join(HERE, 'standin', 'as_graphics.esp'), encoding='utf-8') as fh:
        text = fh.read()
    for mark, new in (('\nattribute background := white;\n', methods), ('\nlocal\n', local)):
        assert text.count(mark) == 1, 'as_graphics.esp: %r moved' % mark
        text = text.replace(mark, mark + new + '\n')
    return text + dots


def compile_package():
    if not _COMPILED:
        _COMPILED['simpos'] = compile_text(styled_graphics(), 'simpos')
        _COMPILED['drawing'] = compile_text(source('windows.esp', 'program.esp', 'generator.esp'), PACKAGE)
    return _COMPILED['simpos'] + _COMPILED['drawing']


def login_com_text(held, items):
    """this session's login.com, ITEMS after the first column's last item"""
    first = held.index(']', held.index('items_list'))
    return held[:first].rstrip() + ''.join(',\n           ' + i for i in items) + held[first:]


def add_items(m, items):
    import chal
    import simpos_fs as FS
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes()), items))


def add_models(m, new):
    import kl0 as K
    if m.models is K.SIMPOS_MODELS:
        m.models = dict(m.models)
    m.models.update(new)


def replace(m, t):
    """T in the machine's library, instead of an older class of its name
    (psi/librarian_simpos.py replace)"""
    if t.id in m.lib.templates:
        del m.lib.templates[t.id]
        m.lib.packages[t.package]['classes'].remove(t.id)
        if hasattr(m, 'codes'):
            m.codes.pop(t.id, None)
    m.lib.add(t)


def install(m):
    import kl0 as K
    for t in compile_package():
        replace(m, t)
    import kanji_font
    if 'kanji_16.font' not in dict(kanji_font._entries(m, font_dir(m))):
        kanji_font.install(m)
    if 'font_13.font' not in dict(kanji_font._entries(m, font_dir(m))):
        # p40 names font_13, which is not held: test_11's bytes under its
        # name (OURS-SUBSTITUTE, psi/fonts/README.md), a file of its own:
        # one file object under two names reads as a renamed file to the
        # live session's disk (psi/simpos_disk.py sync), which then lists
        # the held font in .removed
        place_font(m, 'font_13.font', 'test_11.font')
    add_items(m, ITEMS)
    add_models(m, models(K))
    m.drawing = {}


def place_font(m, name, held):
    """NAME in >sys>font, a file holding HELD's bytes (as
    psi/kanji_font.py install)"""
    import kl0 as K
    import simpos_fs as FS
    data = FS.raw_of('%s>%s' % (FS.FONT, held))
    FS.PLACED['%s>%s' % (FS.FONT, name)] = data
    d = font_dir(m)
    f = K.new_instance(m.lib, 'simpos##binary_file', m)
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(data))
    m.set_slot(f, 'full_name', K.Str('%s>%s.1' % (FS.FONT, name)))
    m.set_slot(f, 'directory', d)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


def font_dir(m):
    import simpos_fs as FS
    import simpos_tools as ST
    return ST.directory(m, FS.FONT)


# ------------------------------------------------------------------ files

def codes(text):
    """TEXT as SIMPOS codes: JIS X 0208 (ASCII full-width, as
    tutorial.file_codes), newline 0x000a"""
    out = []
    for ch in text:
        if ch == '\n':
            out.append(10)
        elif ' ' <= ch <= '~':
            out.append(W.jis(ch))
        else:
            b = ch.encode('euc_jp')
            out.append((b[0] & 0x7f) << 8 | b[1] & 0x7f)
    return out


def text_of(codes_):
    """codes/1's inverse"""
    out = []
    for c in codes_:
        if c < 0x80:
            out.append(chr(c))
        elif c in _BACK:
            out.append(_BACK[c])
        else:
            try:
                out.append(bytes([c >> 8 | 0x80, c & 0xff | 0x80]).decode('euc_jp'))
            except (UnicodeDecodeError, ValueError):
                out.append('\u3013')
    return ''.join(out)


def home(m):
    import simpos_fs as FS
    return getattr(m, 'drawing_home', None) or FS.ME


def full_name(m, name, ext):
    """NAME as a path: `me:` when none is typed (OURS), the extension added
    when there is none (p22-23, p26-27 RM)"""
    name = name.strip()
    name = name.replace('me:', home(m) + '>', 1) if name.startswith('me:') else name
    path = name if name.startswith('>') else home(m) + '>' + name
    base = path.rsplit('>', 1)[1]
    if not re.fullmatch(r'[A-Za-z0-9_$\-]+(\.[A-Za-z0-9_$\-]+)*', base):
        return None
    return path if '.' in base else path + '.' + ext


def versions(m, path):
    import kl0 as K
    import simpos_tools as ST
    parent, name = path.rsplit('>', 1)
    d = ST.directory(m, parent, make=False)
    out = []
    if d is None:
        return None, out
    t = K.deref(m.get_slot(d, 'entries'))
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        f = K.deref(e.args[1])
        if K.deref(e.args[0]).text == name:
            out.append((K.deref(m.get_slot(f, 'version')), f))
        t = K.deref(t.args[1])
    return d, sorted(out, key=lambda v: v[0])


def write_words(m, path, words):
    """a new version of PATH holding the 16-bit WORDS; False when its
    directory does not exist"""
    import kl0 as K
    d, old = versions(m, path)
    if d is None:
        return False
    name = path.rsplit('>', 1)[1]
    v = old[-1][0] + 1 if old else 1
    f = K.new_instance(m.lib, 'simpos##binary_file', m)
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', v)
    m.set_slot(f, 'size', 2 * len(words))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, v)))
    m.set_slot(f, 'directory', d)
    s = K.Str('')
    s.set_codes(list(words))
    m.set_slot(f, 'contents', s)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))
    return True


def write_text(m, path, text):
    return write_words(m, path, codes(text))


def read_words(m, path):
    import kl0 as K
    _d, old = versions(m, path)
    if not old:
        return None
    c = K.deref(m.get_slot(old[-1][1], 'contents'))
    return list(c.codes()) if isinstance(c, K.Str) else None


def read_text(m, path):
    w = read_words(m, path)
    return None if w is None else text_of(w)


# -- the figure file (p21: '***.draw'; a text file, for p21 says it is
# copied with `copy_text`): INFERENCE that it holds data/2 facts as the
# generated program does (p40); size and color_pairs OURS

def figures_text(tool):
    return ('size(%d, %d) ;\ncolor_pairs([%s]) ;\n' % (tool.cv.w, tool.cv.h, DT.pairs_text(tool.pairs()))
            + DT.data(tool.figs))


TOKEN = re.compile(r'\s*(?:16#"([0-9A-F]+)"|"([^"]*)"|(-?\d+)|([a-z_]\w*)|(.))')


def parse_figures(text):
    """a figure file -> (size, pairs, figures); ValueError when it is not
    one"""
    toks = []
    for h, s, n, a, p in TOKEN.findall(text):
        if h:
            toks.append(int(h, 16))
        elif n:
            toks.append(int(n))
        elif a:
            toks.append(('a', a))
        elif p:
            toks.append(('p', p))
        else:
            toks.append(('s', s))
    pos = [0]

    def nxt(want=None):
        if pos[0] >= len(toks):
            raise ValueError('ends early')
        t = toks[pos[0]]
        pos[0] += 1
        if want and t != ('p', want):
            raise ValueError('%r where %r belongs' % (t, want))
        return t

    def seq(close):
        out = []
        if pos[0] < len(toks) and toks[pos[0]] == ('p', close):
            nxt()
            return out
        while True:
            out.append(term())
            t = nxt()
            if t == ('p', close):
                return out
            if t != ('p', ','):
                raise ValueError('%r in a list' % (t,))

    def term():
        t = nxt()
        if isinstance(t, int):
            return t
        if t[0] in 'as':
            return t[1]
        if t[1] in '{[(':
            v = seq({'{': '}', '[': ']', '(': ')'}[t[1]])
            return v if t[1] == '[' else tuple(v)
        raise ValueError('%r begins no term' % (t,))
    size, pairs, figs = None, [(0, 0)], []
    while pos[0] < len(toks):
        name = nxt()
        nxt('(')
        args = seq(')')
        nxt(';')
        if name == ('a', 'size'):
            size = tuple(args)
        elif name == ('a', 'color_pairs'):
            pairs = args[0]
        elif name == ('a', 'data') and args[0] in R_METHODS:
            figs.append((args[0], list(args[1])))
        else:
            raise ValueError('%r' % (name,))
    if size is None or not (1 <= size[0] <= MAX and 1 <= size[1] <= MAX):
        raise ValueError('no size')
    return size, pairs, figs


R_METHODS = set(DT.SAME) | {'draw_filled_polygon'}
MAX = 2000                              # p9 (7): 2000 x 2000 dots at most


# -- the image file ('***.image', copied with `copy`: a binary file, p21).
# Its format is not printed; OURS: width, height, then the rows in 16-bit
# words, a 1 a WHITE dot as SIMPOS's own image strings (window_pane.esp
# image_in/6)

def image_words(rows, w):
    n = (w + 15) // 16
    out = [w, len(rows)]
    for r in rows:
        v = (~r & ((1 << w) - 1)) << (16 * n - w)
        out += [v >> (16 * (n - 1 - k)) & 0xffff for k in range(n)]
    return out


def parse_image(words):
    if len(words) < 2:
        raise ValueError('no image')
    w, h = words[:2]
    n = (w + 15) // 16
    if not (1 <= w <= MAX and 1 <= h <= MAX and len(words) == 2 + n * h):
        raise ValueError('no image')
    rows = []
    for j in range(h):
        v = 0
        for k in range(n):
            v = v << 16 | words[2 + j * n + k]
        rows.append(~(v >> (16 * n - w)) & ((1 << w) - 1))
    return w, h, rows


# ------------------------------------------------------------------ state

SHAPES = ['circle', 'rectangle', 'fan', 'ellipse', 'line', 'arc', 'half', 'quarter', 'graph',
          'polygon', 'filled_circle', 'filled_rectangle', 'filled_fan', 'filled_ellipse',
          'filled_polygon', 'characters']
NEED = {'fan': 3, 'arc': 3, 'filled_fan': 3, 'graph': 0, 'polygon': 0, 'filled_polygon': 0}
STYLE_ROW = ['solid', 'dashed', 'dotted', 'dash_dotted', 'dash_dot_dotted']
PATTERN_ROW = ['left_hatch', 'right_hatch', 'mesh', 'small_mesh', 'dotted', 'rough_dotted', 'fix',
               'light_paint']
IMAGE_MENU = [('erase', '消去'), ('move', '移動'), ('copy', 'コピー'), ('magnify', '拡大・縮小'),
              ('rotate', '回転'), ('fill', '閉領域塗り潰し'), ('eraser', '消しゴム'), ('curve', '曲線')]
STEP = 64                               # a scroll's dots (OURS: p10 "a little")
VIEW = (118, 36, 1162, 836)             # the edit window's place (p7 measured)


class Tool:
    def __init__(self, mode):
        self.mode = mode
        self.cv = R.Canvas(1280, 944)   # p9 (7): the screen's size
        self.figs = []
        self.last = None                # the state before the last drawing
        self.shape, self.width, self.style, self.op = 'circle', 2, 'solid', 'set'
        self.frame, self.pattern, self.page = 0, 'fix', 0
        self.colour, self.colours, self.cpage = 1, {0: None, 1: None}, 0
        self.kind = {'half': 'upper', 'quarter': 'upper_right'}
        self.text = dict(font='font:kanji_16', by='size', form='horizontal',
                         width='16', height='16', max='*')
        self.grid = False
        self.unit, self.size = 'dot', 20
        self.option = {'move': 'copy', 'copy': 'copy', 'magnify': 'expand', 'eraser': 5, 'curve': 5}
        self.at = (0, 0)                # the canvas dot at the view's top-left
        self.view = VIEW                # the edit window: place and inside
        self.inside = (VIEW[2], VIEW[3])
        self.sel = None
        self.task, self.need, self.pts, self.mouse = None, 0, [], None
        self.area = None                # the image area to save
        self.menu = (0, 0)
        self.stroke_at = None
        self.show = None                # the 1/3 window's frame, or None
        self.chars = None

    def pairs(self):
        out = [(0, 0)]
        for n in sorted({k & ~1 for k in self.colours} - {0}):
            out.append((n, (self.colours.get(n) or (0, 0, 0), self.colours.get(n + 1) or (0, 0, 0))))
        return out

    # -- drawing
    def keep(self):
        self.last = (self.cv.copy(), list(self.figs))

    def redraw(self):
        self.cv = R.Canvas(self.cv.w, self.cv.h)
        for f in self.figs:
            R.draw(self.cv, f, glyph)

    def add(self, fig):
        self.keep()
        if self.mode == 'drawing':
            self.figs.append(fig)
        R.draw(self.cv, fig, glyph)

    def operation(self):
        return self.colour if self.op == 'colour' else self.op

    def outline(self):
        return [self.width, self.style, self.operation()]

    def filling(self):
        return [self.frame, self.pattern, self.operation()]

    def figure(self, pts):
        """the chosen figure through PTS (p13-15 2.6), None when it has no
        size"""
        s = self.shape
        filled = s.startswith('filled_')
        tail = self.filling() if filled else self.outline()
        base = s[7:] if filled else s
        name = 'draw_' + s
        (x1, y1), (x2, y2) = pts[0], pts[min(1, len(pts) - 1)]
        x0, y0, w, h = min(x1, x2), min(y1, y2), abs(x2 - x1) + 1, abs(y2 - y1) + 1
        if base == 'line':
            return name, [x1, y1, x2, y2] + tail
        if base == 'rectangle':
            return name, [x0, y0, w, h] + tail
        if base == 'circle':
            r = dist(pts[0], pts[1])
            return (name, [x1, y1, r] + tail) if r else None
        if base in ('arc', 'fan'):
            r = dist(pts[0], pts[1])
            return (name, [x1, y1, r, angle(pts[0], pts[1]), angle(pts[0], pts[2])] + tail) if r else None
        if base == 'ellipse':
            return name, [(x1 + x2) // 2, (y1 + y2) // 2, (w - 1) // 2, (h - 1) // 2] + tail
        if s in ('half', 'quarter'):
            return 'draw_elliptical_arc', arc_in(self.kind[s], x0, y0, w - 1, h - 1) + tail
        if s in ('graph', 'polygon'):
            return name, [list(pts), 0, 0, self.cv.w, self.cv.h] + tail
        return name, [list(pts)] + tail

    # -- operations: self.task and how many points it needs (0: any number,
    # ended by a double click)
    def begin(self, task):
        self.task, self.pts, self.mouse = task, [], None
        if task == 'figure':
            self.sel = None
            self.need = NEED.get(self.shape, 2)
            if self.shape == 'characters' and self.text['by'] == 'size':
                self.need = 1
        elif task == 'save_area':
            self.need, self.area = 2, None
        elif task == 'place_window' or task[0] == 'figure':
            self.need = 1
        else:
            _i, item, d = task
            self.need = {'erase': 2, 'fill': 3 if d == 'mouse#ll' else 1, 'eraser': 1, 'curve': 1}.get(item, 3)

    def cancel(self):
        self.task, self.pts, self.mouse, self.stroke_at = None, [], None, None
        self.sel = None

    def step(self, click, x, y):
        if click == 'm':                        # p13, p15: the last point back
            if self.need == 0 and len(self.pts) > 1:
                self.pts.pop()
            return 'more'
        p = (x, y) if self.task == 'place_window' else self.point(x, y)
        self.pts.append(p)
        if self.need == 0:
            if click != 'll' or len(self.pts) < 2:
                return 'more'
        elif len(self.pts) < self.need:
            return 'more'
        done = self.finish()
        self.task, self.pts, self.mouse = None, [], None
        return done

    def finish(self):
        t, pts = self.task, self.pts
        if t == 'figure':
            if self.shape == 'characters':
                self.chars = list(pts)
                return 'characters'
            f = self.figure(pts)
            if f:
                self.add(f)
            return 'drawn'
        if t == 'save_area':
            self.area = box(*pts)
            return 'area'
        if t == 'place_window':
            w, h = self.cv.w, self.cv.h
            x = min(max(pts[0][0], 0), VIEW[2] - w - 2)
            y = min(max(pts[0][1], 0), VIEW[3] - h - 2)
            self.view = (VIEW[0] + x, VIEW[1] + y, w + 2, h + 2)
            return 'placed'
        if t[0] == 'figure':
            f = self.figs[self.sel]
            bx, by, _w, _h = R.bounds(f)
            g = R.moved(f, pts[0][0] - bx, pts[0][1] - by)
            self.keep()
            if t[1] == 'move':
                self.figs[self.sel] = g
            else:
                self.figs.append(g)
            self.sel = None
            self.redraw()
            return 'moved' if t[1] == 'move' else 'copied'
        return self.image_op(t[1], t[2], pts)

    def image_op(self, item, click, pts):
        self.keep()
        cv = self.cv
        if item == 'fill':
            clip = None
            if click == 'mouse#ll':
                x, y, w, h = box(pts[0], pts[1])
                clip = (x, y, x + w, y + h)
            for y, mask in cv.region(*pts[-1], clip).items():
                cv.put(y, mask & cv.pattern_row(self.pattern, y), R.op_name(self.operation()))
            return 'filled'
        x, y, w, h = box(pts[0], pts[1])
        rows = cv.block(x, y, w, h)
        if item == 'erase':
            cv.fill(x, y, w, h, 'reset')
        elif item in ('move', 'copy'):
            if item == 'move':
                cv.fill(x, y, w, h, 'reset')
            cv.put_block(pts[2][0], pts[2][1], w, rows, self.option[item])
        elif item == 'magnify':
            w2, h2 = max(1, pts[2][0] - x + 1), max(1, pts[2][1] - y + 1)
            if self.option['magnify'] == 'magnify':     # whole multiples (OURS)
                w2, h2 = w * max(1, w2 // w), h * max(1, h2 // h)
            cv.fill(x, y, w, h, 'reset')
            cv.put_block(x, y, w2, R.scaled(rows, w, h, w2, h2), 'copy')
        elif item == 'rotate':
            foot = (x, y + h - 1)
            dx, dy, w2, out = R.turned(rows, w, h, angle(foot, pts[2]))
            cv.fill(x, y, w, h, 'reset')
            cv.put_block(foot[0] + dx, foot[1] + dy, w2, out, 'set')
        return {'erase': 'erased', 'move': 'moved', 'copy': 'copied', 'magnify': 'magnified',
                'rotate': 'rotated'}[item]

    def stroke(self, click, x, y):
        p = self.point(x, y)
        item = self.task[1]
        if click in ('l', 'll', 'm'):
            if self.stroke_at:
                self.dab(self.stroke_at, p, item)
                self.stroke_at = None
            else:
                self.keep()
                self.dab(p, p, item)
                self.stroke_at = p
        elif self.stroke_at:
            self.dab(self.stroke_at, p, item)
            self.stroke_at = p

    def dab(self, a, b, item):
        n, k = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1), self.option[item]
        op = 'reset' if item == 'eraser' else R.op_name(self.operation())
        seen = R.Canvas(self.cv.w, self.cv.h) if op == 'exclusive_or' else None
        for i in range(n + 1):
            x, y = a[0] + R.trunc((b[0] - a[0]) * i, n), a[1] + R.trunc((b[1] - a[1]) * i, n)
            (seen or self.cv).fill(x - k // 2, y - k // 2, k, k, 'set' if seen else op)
        if seen:
            self.cv.rows = [r ^ s for r, s in zip(self.cv.rows, seen.rows)]

    def put_characters(self, s):
        """p16 文字: the string at its place, by size or into the area;
        beyond the greatest number of characters it goes on in the next row
        (or column)"""
        pts, self.chars = self.chars, None
        if not s or not pts:
            return
        t = self.text
        n = len(s) if t['max'] == '*' else int(t['max'])
        lines = [s[i:i + n] for i in range(0, len(s), n)]
        if t['by'] == 'size':
            x, y = pts[0]
            w, h = int(t['width']), int(t['height'])
        else:
            x, y, aw, ah = box(*pts)
            along, across = max(len(ln) for ln in lines), len(lines)
            cols, rows = (along, across) if t['form'] == 'horizontal' else (across, along)
            w, h = max(1, aw // cols), max(1, ah // rows)
        out = []
        for i, ln in enumerate(lines):
            for j, c in enumerate(ln):
                # vertical writing: the next column to the left (OURS, the
                # Japanese order), so the first starts at the right
                cx, cy = (j, i) if t['form'] == 'horizontal' else (len(lines) - 1 - i, j)
                out.append((c, x + cx * w, y + cy * h, w, h))
        self.add(('draw_characters', [out, self.operation(), font_path(t['font'])]))

    # -- the view
    def point(self, x, y):
        x, y = x + self.at[0], y + self.at[1]
        x, y = min(max(x, 0), self.cv.w - 1), min(max(y, 0), self.cv.h - 1)
        if self.unit == 'grid':                 # p10 (3): the grid point at the
            x, y = x - x % self.size, y - y % self.size     # top-left of the four
        return x, y

    def look_at(self, x, y):
        self.at = (max(0, min(x, self.cv.w - self.inside[0])), max(0, min(y, self.cv.h - self.inside[1])))

    def lattice(self):
        c = R.Canvas(self.cv.w, self.cv.h)
        row = 0
        for x in range(0, c.w, self.size):
            row |= 1 << (c.w - 1 - x)
        for y in range(0, c.h, self.size):
            c.rows[y] = row
        return c.rows

    def overlay(self):
        """what is shown over the canvas and is not in it: the chosen
        figure's frame, the operation under way"""
        o = R.Canvas(self.cv.w, self.cv.h)

        def frame(b):
            o.frame(b[0], b[1], b[2], b[3], 1, 'dotted', 'set')
        t = self.task
        if self.sel is not None and self.mouse is None:
            frame(R.bounds(self.figs[self.sel]))
        pts = self.pts + ([self.mouse] if self.mouse else [])
        if t == 'place_window':
            pass                        # picture/2 draws its frame
        elif t == 'figure' and pts:
            if self.shape == 'characters':
                if self.need == 2 and len(pts) == 2:
                    frame(box(*pts))
            elif len(pts) >= 2 and len(pts) >= NEED.get(self.shape, 2):
                f = self.figure(pts)
                if f:
                    R.draw(o, f, glyph)
            elif len(pts) >= 2:
                o.line(*pts[0], *pts[1], 1, 'solid', 'set')
        elif t and t[0] == 'figure' and self.mouse:
            frame(self.mouse + R.bounds(self.figs[self.sel])[2:])
        elif t and len(pts) >= 2:
            frame(box(pts[0], pts[1]))
            if len(pts) == 3 and t[0] == 'image':
                x, y, w, h = box(pts[0], pts[1])
                if t[1] in ('move', 'copy'):
                    frame(pts[2] + (w, h))
                elif t[1] == 'magnify':
                    frame(box((x, y), pts[2]))
                elif t[1] == 'rotate':
                    o.line(x, y + h - 1, *pts[2], 1, 'solid', 'set')
        for p in self.pts if t != 'place_window' else ():
            o.fill(p[0] - 1, p[1] - 1, 3, 3, 'set')
        return o.rows

    def picture(self, iw, ih):
        """the edit window's IH rows of IW dots"""
        c = self.cv
        full = [a | b if self.grid else a for a, b in zip(c.rows, self.lattice())] if self.grid else c.rows
        full = [a ^ b for a, b in zip(full, self.overlay())]
        ax, ay = self.at
        out = []
        for y in range(ih):
            r = full[ay + y] if ay + y < c.h else 0
            r = (r & ((1 << (c.w - ax)) - 1))
            sh = c.w - ax - iw
            out.append(r >> sh if sh >= 0 else r << -sh)
        if self.task == 'place_window' and self.mouse:
            v = R.Canvas(iw, ih)
            v.rows = out
            v.frame(*self.mouse, c.w + 2, c.h + 2, 1, 'dotted', 'exclusive_or')
        return out

    def small(self):
        """the whole canvas at 1/3 (p9 (5)): a dot is black when any of its
        nine is (OURS, so thin lines stay)"""
        c = self.cv
        w, h = max(1, c.w // 3), max(1, c.h // 3)
        out = []
        for y in range(h):
            r = 0
            for k in range(3):
                r |= c.rows[min(c.h - 1, 3 * y + k)]
            s = bin(r | 1 << c.w)[3:]
            out.append(int(''.join('1' if '1' in s[3 * x:3 * x + 3] else '0' for x in range(w)), 2))
        if self.show:
            o = R.Canvas(w, h)
            o.rows = out
            fw, fh = min(w, self.inside[0] // 3), min(h, self.inside[1] // 3)
            o.frame(self.show[0], self.show[1], fw, fh, 1, 'solid', 'exclusive_or')
            out = o.rows
        return out


def box(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]) + 1, abs(a[1] - b[1]) + 1


def dist(a, b):
    import math
    return round(math.hypot(a[0] - b[0], a[1] - b[1]))


def angle(c, p):
    import math
    return round(math.degrees(math.atan2(c[1] - p[1], p[0] - c[0]))) % 360


def arc_in(kind, x, y, w, h):
    """the half or quarter ellipse that touches the rectangle (p14-15), as
    draw_elliptical_arc's CX CY RX RY A1 A2 (angles anticlockwise from the
    right)"""
    mx, my, r, b = x + w // 2, y + h // 2, x + w, y + h
    return {'upper': [mx, b, w // 2, h, 0, 180], 'lower': [mx, y, w // 2, h, 180, 360],
            'right': [x, my, w, h // 2, 270, 90], 'left': [r, my, w, h // 2, 90, 270],
            'upper_right': [x, b, w, h, 0, 90], 'lower_right': [x, y, w, h, 270, 360],
            'upper_left': [r, b, w, h, 90, 180], 'lower_left': [r, y, w, h, 180, 270]}[kind]


def font_path(name):
    """`font:kanji_16` as p40 prints it, `>sys>font>kanji_16.font`"""
    if name.startswith('font:'):
        name = '>sys>font>' + name[5:]
        return name if name.endswith('.font') else name + '.font'
    return name


_FONTS = {}


def load_font(name):
    """a font of the held font directory (or psi/fonts, as SIMPOS's own
    loader falls back: psi/windev.py), a winfb.Font; test_11 for font_13,
    which is not held (OURS-SUBSTITUTE, psi/fonts/README.md)"""
    if name not in _FONTS:
        import simpos_fs as FS
        import winfb
        FS.population()
        p = font_path(name)
        raw = FS.raw_of(p) or FS.raw_of('%s>%s.font' % (FS.FONT, p.rsplit('>', 1)[-1].replace('.font', '')))
        if raw is None and p.endswith('kanji_16.font'):
            import kanji_font
            raw = kanji_font.font_bytes()
        _FONTS[name] = winfb.Font(raw) if raw else winfb.test_11() if name == 'font_13' else None
    return _FONTS[name]


def glyph(name, code):
    f = load_font(name)
    return R.glyph(f, code) if f else None


# ----------------------------------------------------------- the panels

CELL_H = 49                             # the figure window's row (p7: 19 rows of 944 dots)


def shape_cells():
    rows = [None] + SHAPES[:10] + [None] + SHAPES[10:15] + ['characters', 'undo']
    return [(c, 0, i * CELL_H, 116, CELL_H) for i, c in enumerate(rows)]


def attribute_cells(t):
    """{cell, x, y, w, h}: p7, p12 Fig. 2-6's two rows, 1160 x 70"""
    out = []
    for i in range(4):
        out.append((('width', i + 1), 146 + 34 * i, 4, 28, 28))
    out += [(('frame', 1), 146, 39, 28, 28), (('frame', 0), 180, 39, 28, 28),
            ('previous', 214, 39, 28, 28), ('next', 248, 39, 28, 28)]
    for i, s in enumerate(STYLE_ROW):
        out.append((('style', s), 282 + 70 * i, 0, 70, 35))
    for i, p in enumerate(pattern_page(t)):
        out.append((('pattern', p), 352 + 70 * i, 35, 70, 35))
    for i, (o, w) in enumerate((('set', 48), ('reset', 80), ('exclusive_or', 48), ('colour', 80))):
        out.append((('op', o), (670, 760, 880, 970)[i], 6, w, 24))
    return out


def pattern_page(t):
    return (PATTERN_ROW * 2)[t.page:t.page + 7]


COMMANDS = [('right', '→'), ('left', '←'), ('up', '↑'), ('down', '↓'), ('show', 'show'), ('size', 'size'),
            ('grid', 'grid'), ('load', 'load'), ('save', 'save'), ('clear', 'clear'), ('close', 'close'),
            ('exit', 'exit')]


def command_cells():
    out, x = [], 24
    for c, s in COMMANDS:
        w = 16 * len(s)
        out.append((c, x, 4, w, 28))
        x += w + (48 if len(s) == 1 else 40)
    return out


def colour_cells(t):
    out = [(n, 110 + 80 * (i // 2), 40 * (i % 2), 80, 40)
           for i, n in enumerate(sorted(t.colours)[t.cpage:t.cpage + 10])]
    x = 10
    for c, s in (('next', '→'), ('previous', '←'), ('add', 'add'), ('change', 'change'), ('exit', 'exit')):
        out.append((c, x, 82, 16 * len(s), 26))
        x += 16 * len(s) + 32
    return out


def image_cells():
    return [(c, 0, 26 * i, 158, 26) for i, (c, _s) in enumerate(IMAGE_MENU)]


def cells(t, name):
    return {'shape_window': shape_cells, 'command_window': command_cells,
            'image_menu': image_cells}.get(name, lambda: None)() or \
        (attribute_cells(t) if name == 'attribute_window' else colour_cells(t))


def icon(shape, x, y):
    """the figure window's drawings (p11 Fig. 2-5; dots OURS) as p40
    vectors, solid and one or two dots wide so as_graphics draws them"""
    cx, cy = x + 58, y + 24
    fill = shape.startswith('filled_')
    s = shape[7:] if fill else shape
    tail = [0, 'fix', 'set'] if fill else [2, 'solid', 'set']
    n = 'draw_' + shape
    pent = [(cx - 24, cy - 11), (cx + 8, cy - 11), (cx + 24, cy), (cx + 8, cy + 11), (cx - 24, cy + 11)]
    if s == 'circle':
        return [(n, [cx, cy, 16] + tail)]
    if s == 'rectangle':
        return [(n, [cx - 16, cy - 16, 33, 33] + tail)]
    if s == 'fan':
        a = [cx + 14, cy, 34, 155, 205]
        return [(n, a + tail)] if fill else [('dots', (n, a + tail))]
    if s == 'ellipse':
        return [(n, [cx, cy, 26, 14] + tail)]
    if s == 'line':
        return [(n, [cx - 20, cy, cx + 20, cy] + tail)]
    if s == 'arc':
        return [(n, [cx, cy + 8, 18, 0, 180] + tail)]
    if s in ('half', 'quarter'):
        kind = 'upper' if s == 'half' else 'upper_right'
        return [('dots', ('draw_elliptical_arc', arc_in(kind, cx - 24, cy - 7, 48, 14) + tail))]
    if s == 'graph':
        return [('dots', ('draw_graph', [[(cx - 24, cy + 10), (cx - 4, cy - 6), (cx + 4, cy + 4), (cx + 24, cy - 12)],
                                        0, 0, 116, 944] + tail))]
    if fill:
        return [('dots', (n, [pent] + tail))]
    return [('dots', (n, [pent, 0, 0, 116, 944] + tail))]


def dots_of(fig, w, h):
    c = R.Canvas(w, h)
    R.draw(c, fig, glyph)
    return R.rects(c.rows, w)


def look(t, name):
    """a panel's drawing list (program.esp looks/3)"""
    def label(s, x, y, w, h):
        return ('string', x + (w - 16 * len(s)) // 2, y + (h - 16) // 2, s)

    def boxed(x, y, w, h):
        return ('draw_rectangle', [x, y, w, h, 1, 'solid', 'set'])
    out = []
    if name == 'shape_window':
        for c, x, y, w, h in shape_cells():
            if y:
                out.append(('draw_line', [0, y, w - 1, y, 1, 'solid', 'set']))
            text = {'characters': '文字', 'undo': '取り消し'}.get(c) or (
                None if c else '線' if y == 0 else '塗り潰し')
            if text:
                out.append(label(text, x, y, w, h))
            else:
                out += icon(c, x, y)
            if c == t.shape:
                out.append(('invert', x, y + 1, w, h - 1))
    elif name == 'command_window':
        out = [('string', x, 10, s) for (c, x, _y, _w, _h), (_c, s) in zip(command_cells(), COMMANDS)]
    elif name == 'image_menu':
        out = [label(s, 0, 26 * i, 158, 26) for i, (_c, s) in enumerate(IMAGE_MENU)]
    elif name == 'attribute_window':
        out = [label('線', 0, 0, 140, 35), label('塗り潰し', 0, 35, 140, 35), label('塗潰', 282, 35, 70, 35),
               ('draw_line', [0, 35, 1159, 35, 1, 'solid', 'set'])]
        for x in (140, 282, 352, 422, 492, 562, 632, 702, 772, 842):
            out.append(('draw_line', [x, 0 if x <= 632 else 35, x, 69, 1, 'solid', 'set']))
        for c, x, y, w, h in attribute_cells(t):
            k, v = c if isinstance(c, tuple) else (c, None)
            on = False
            if k == 'width':
                out += [boxed(x, y, w, h), label(str(v), x, y, w, h)]
                on = v == t.width
            elif k == 'frame':
                out.append(('draw_filled_rectangle', [x + 5, y + 5, w - 10, h - 10, 0, 'small_mesh', 'set']))
                if v:
                    out.append(boxed(x + 4, y + 4, w - 8, h - 8))
                out.append(boxed(x, y, w, h))
                on = v == t.frame
            elif k in ('previous', 'next'):
                out += [boxed(x, y, w, h), label('←' if k == 'previous' else '→', x, y, w, h)]
            elif k == 'style':
                out.append(('dots', ('draw_line', [x + 10, y + 17, x + 60, y + 17, 2, v, 'set'])))
                on = v == t.style
            elif k == 'pattern':
                out.append(('draw_filled_rectangle', [x + 4, y + 4, w - 7, h - 7, 0, v, 'set']))
                if v == t.pattern:              # the one in use: a double frame (OURS)
                    out += [boxed(x + 1, y + 1, w - 1, h - 1), boxed(x + 2, y + 2, w - 3, h - 3)]
            else:
                s = {'exclusive_or': 'xor', 'colour': 'color'}.get(v, v)
                out += [boxed(x, y, w, h), label(s, x, y, w, h)]
                on = v == t.op
            if on:
                out.append(('invert', x, y, w, h))
        s = '* 図形 *' if t.mode == 'drawing' else '* イメージ *'      # p7-8: which program runs
        out += [label(s, 842, 35, 318, 35), ('invert', 843, 36, 317, 34)]
    elif name == 'colour_window':
        out = [('draw_filled_rectangle', [30, 18, 48, 44, 0, 'fix', 'set']) if t.colour else boxed(30, 18, 48, 44),
               ('draw_line', [0, 80, 509, 80, 1, 'solid', 'set']),
               ('draw_line', [110, 40, 509, 40, 1, 'solid', 'set'])]
        out += [('draw_line', [110 + 80 * i, 0, 110 + 80 * i, 80, 1, 'solid', 'set']) for i in range(5)]
        for c, x, y, w, h in colour_cells(t):
            s = str(c) if isinstance(c, int) else {'next': '→', 'previous': '←'}.get(c, c)
            out.append(label(s, x, y, w, h))
            if c == t.colour and isinstance(c, int):
                out.append(('invert', x + 2, y + 2, w - 4, h - 4))
    return out


def panel_place(t, name):
    if name == 'image_menu':
        x, y = t.menu
        return min(x, 1280 - 160), min(y, 944 - 210), 160, 210
    return {'shape_window': (0, 0, 118, 944), 'command_window': (118, 0, 1162, 36),
            'attribute_window': (118, 872, 1162, 72), 'colour_window': (560, 740, 512, 112)}[name]


# --------------------------------------------------------------- the blit

def blit(dev, x, y, w, rows):
    """the W-dot ROWS put on the frame at (X, Y): only the dots that differ
    are sent, by exclusive_or: a run as one fill, a row of many runs as
    styled lines of 16-dot words (OURS; the frozen commands of
    psi/winfb.py)"""
    import windev
    import winfb
    xor = windev.OPS['exclusive_or']
    W = winfb.W
    mask = (1 << w) - 1
    runs = {}
    for j, want in enumerate(rows + [None]):
        now = {}
        d = 0 if want is None else (dev.frame.rows[y + j] >> (W - x - w) & mask) ^ want
        if d and bin(d ^ d >> 1).count('1') > 12:       # many runs: words
            k = 0
            while k < w:
                word = (d >> (w - k - 16) if w - k >= 16 else d << (16 - w + k)) & 0xffff
                e = k + 16
                while e < w and (d >> (w - e - 16) if w - e >= 16 else d << (16 - w + e)) & 0xffff == word & (
                        0xffff if w - e >= 16 else 0xffff << (16 - w + e) & 0xffff):
                    e += 16
                if word:
                    dev.run(winfb.LINE, xor, [x + k, y + j, x + min(e, w) - 1, y + j, 1, word])
                k = e
            d = 0
        while d:
            top = d.bit_length()
            low = (~d & ((1 << top) - 1)).bit_length()
            d &= (1 << low) - 1
            now[(w - top, top - low)] = runs.pop((w - top, top - low), j)
        for (rx, n), j0 in runs.items():
            dev.run(winfb.FILL, xor, [x + rx, y + j0, n, j - j0])
        runs = now


# --------------------------------------------------------------- the models

def models(K):
    """{key: model}: every model labelled in LABELS"""
    import simpos_fs as FS
    new = {}

    def plain(v):
        """a kl0 term as Python: an int, an atom's name, a string's text, a
        vector's tuple, a list"""
        v = K.deref(v)
        if isinstance(v, K.Str):
            return text_of(v.codes())
        if isinstance(v, K.Atom):
            return [] if v.name == '[]' else v.name
        if v is K.NIL:
            return []
        if isinstance(v, K.Cons):
            out = []
            while isinstance(v, K.Cons):
                out.append(plain(v.args[0]))
                v = K.deref(v.args[1])
            return out
        if hasattr(v, 'args'):
            return tuple(plain(a) for a in v.args)
        return v

    def string(s):
        r = K.Str('')
        r.set_codes(codes(s))
        return r

    class S(str):
        """a string that becomes a SIMPOS string, not an atom"""

    def term(v):
        if isinstance(v, S):
            return string(v)
        if v is None:
            return K.Atom('nil')
        if isinstance(v, str):
            return K.Atom(v)
        if isinstance(v, list):
            out = K.NIL
            for it in reversed(v):
                out = K.Cons(term(it), out)
            return out
        if isinstance(v, tuple):
            return K.Vec([term(a) for a in v])
        return v

    def model(cls, name, arity, outs=0):
        """a class method: FN(m, *inputs) -> the OUTS last arguments (one
        value or a tuple), None to fail"""
        def deco(fn):
            def run(m):
                a = [plain(m.x[i]) for i in range(arity - 1 - outs)]
                r = fn(m, *a)
                if not outs:
                    return m.proceed() if r is not False else m.fail()
                r = r if isinstance(r, tuple) and outs > 1 else (r,)
                for i, v in enumerate(r):
                    if not m.unify(m.x[arity - 1 - outs + i], term(v)):
                        return m.fail()
                return m.proceed()
            key = (cls, 'class', name, arity)
            assert key in LABELS, 'drawing: %r has no label' % (key,)
            new[key] = run
            return fn
        return deco

    ST = PACKAGE + '##draw_store'
    DD = 'simpos##draw_dots'

    def tl(m, h):
        return m.drawing[h]

    # -- the windows' dots (styled_graphics.esp)
    def dots_figure(method, args):
        return method, [list(a) if isinstance(a, tuple) else a for a in args]

    def canvas_blocks(m, fig):
        x, y, w, h = R.bounds(fig)
        wd = fig[1][-3] if method_line(fig[0]) else 1
        w, h = max(0, x) + w + wd + 1, max(0, y) + h + wd + 1
        c = R.Canvas(max(1, min(w, 2 * MAX)), max(1, min(h, 2 * MAX)))
        op = R.op_name(fig[1][1] if fig[0] == 'draw_characters' else fig[1][-1])
        f = (fig[0], list(fig[1]))
        if fig[0] == 'draw_characters':
            f[1][1] = 'set'
        elif op != 'exclusive_or':
            f[1][-1] = 'set'
        else:
            f[1][-1] = 'exclusive_or'
        R.draw(c, f, glyph)
        return R.rects(c.rows, c.w), op

    def points(fig):
        method, a = fig
        if method in ('draw_graph', 'draw_polygon', 'draw_filled_polygon'):
            a[0] = [p[-2:] for p in a[0]]
        return method, a

    def method_line(name):
        return name != 'draw_characters' and not name.startswith('draw_filled')

    @model(DD, 'blocks', 5, 2)
    def blocks(m, method, args):
        return canvas_blocks(m, points(dots_figure(method, args)))

    @model(DD, 'outline_blocks', 5, 2)
    def outline_blocks(m, method, args):
        return canvas_blocks(m, R.outline(points(dots_figure(method, args))))

    # -- the tool
    @model(ST, 'new_tool', 3, 1)
    def new_tool(m, mode):
        h = len(m.drawing) + 1
        m.drawing[h] = Tool(mode)
        return h

    @model(ST, 'set_view', 7)
    def set_view(m, h, name, x, y, iw, ih):
        t = tl(m, h)
        if name == 'edit_window':
            t.inside = (iw, ih)
            t.look_at(*t.at)

    @model(ST, 'blit', 7)
    def paint(m, h, name, x, y, w, h2):
        import windev
        t = tl(m, h)
        if name == 'show_window':
            rows = t.small()
            sw = max(1, t.cv.w // 3)
            rows = [r << (w - sw) if w >= sw else r >> (sw - w) for r in rows[:h2]]
            rows += [0] * (h2 - len(rows))
        else:
            rows = t.picture(w, h2)
        blit(windev.device(m), x, y, w, rows)

    @model(ST, 'panel_place', 7, 4)
    def place(m, h, name):
        return panel_place(tl(m, h), name)

    @model(ST, 'panel_look', 4, 1)
    def panel_look(m, h, name):
        out = []
        for it in look(tl(m, h), name):
            if it[0] == 'string':
                out.append(('string', it[1], it[2], S(it[3])))
            elif it[0] == 'invert':
                out.append(it)
            elif it[0] == 'dots':
                out.append(('dots', dots_of(it[1], 1162, 944)))
            else:
                out.append((it[0], tuple(it[1])))
        return out

    @model(ST, 'panel_hit', 6, 1)
    def panel_hit(m, h, name, x, y):
        for c, cx, cy, w, hh in cells(tl(m, h), name):
            if cx <= x < cx + w and cy <= y < cy + hh:
                return c
        return None

    @model(ST, 'choose_shape', 3)
    def choose_shape(m, h, s):
        tl(m, h).shape = s

    @model(ST, 'set_kind', 4)
    def set_kind(m, h, s, k):
        tl(m, h).kind[s] = k

    @model(ST, 'choose_attribute', 3)
    def choose_attribute(m, h, a):
        t = tl(m, h)
        if a in ('previous', 'next'):
            t.page = (t.page + (1 if a == 'next' else -1)) % len(PATTERN_ROW)
        else:
            setattr(t, a[0], a[1])

    @model(ST, 'text_attributes', 8, 6)
    def text_attributes(m, h):
        x = tl(m, h).text
        return S(x['font']), x['by'], x['form'], S(x['width']), S(x['height']), S(x['max'])

    @model(ST, 'set_text_attributes', 3)
    def set_text_attributes(m, h, r):
        t, r = tl(m, h), {k: v for k, v in r}
        for k, lo in (('width', 1), ('height', 1), ('max', 1)):
            v = (r[k] or '').strip() or '*'
            if v == '*' and k != 'max' or v != '*' and not (v.isdigit() and lo <= int(v) <= MAX):
                r[k] = t.text[k]
            else:
                r[k] = v
        if load_font(r['font']) is None:
            r['font'] = t.text['font']
        t.text.update(r)

    # -- the edit window's operations
    @model(ST, 'begin_figure', 2)
    def begin_figure(m, h):
        tl(m, h).begin('figure')

    @model(ST, 'begin_edit', 3)
    def begin_edit(m, h, task):
        tl(m, h).begin(task)

    @model(ST, 'step', 6, 1)
    def step(m, h, k, x, y):
        return tl(m, h).step(k, x, y)

    @model(ST, 'hover', 4)
    def hover(m, h, x, y):
        t = tl(m, h)
        t.mouse = (x, y) if t.task == 'place_window' else t.point(x, y)

    @model(ST, 'cancel', 2)
    def cancel(m, h):
        tl(m, h).cancel()

    @model(ST, 'stroke', 5)
    def stroke(m, h, k, x, y):
        tl(m, h).stroke(k, x, y)

    @model(ST, 'typed_text', 3, 1)
    def typed_text(m, s):
        return S(s.strip())

    @model(ST, 'put_characters', 3)
    def put_characters(m, h, s):
        tl(m, h).put_characters([c for c in codes(s) if c > 0x2100])

    @model(ST, 'undo', 2)
    def undo(m, h):
        t = tl(m, h)
        if t.last:
            (t.cv, t.figs), t.last, t.sel = t.last, None, None

    @model(ST, 'clear_all', 2)
    def clear_all(m, h):
        t = tl(m, h)
        t.keep()
        t.figs, t.sel = [], None
        t.cv = R.Canvas(t.cv.w, t.cv.h)

    @model(ST, 'select_figure', 5, 1)
    def select_figure(m, h, x, y):
        t = tl(m, h)
        x, y = x + t.at[0], y + t.at[1]
        hit = [i for i, f in enumerate(t.figs)
               if inside(R.bounds(f), x, y)][::-1]              # the newest first (OURS)
        if t.sel in hit:
            t.sel = hit[(hit.index(t.sel) + 1) % len(hit)]
        else:
            t.sel = hit[0] if hit else None
        t.mouse = None
        return t.sel

    @model(ST, 'selected', 2)
    def selected(m, h):
        return tl(m, h).sel is not None

    @model(ST, 'erase_figure', 2)
    def erase_figure(m, h):
        t = tl(m, h)
        t.keep()
        del t.figs[t.sel]
        t.sel = None
        t.redraw()

    @model(ST, 'change_figure', 2)
    def change_figure(m, h):
        """p18 変更: the line's width and style, or the pattern and its
        frame, become those chosen now"""
        t = tl(m, h)
        method, a = t.figs[t.sel]
        if method != 'draw_characters':
            t.keep()
            a = list(a)
            a[-3:-1] = t.filling()[:2] if method.startswith('draw_filled') else t.outline()[:2]
            t.figs[t.sel] = (method, a)
            t.redraw()
        t.sel = None

    @model(ST, 'menu_at', 4)
    def menu_at(m, h, x, y):
        t = tl(m, h)
        t.menu = (t.view[0] + x, t.view[1] + y)

    @model(ST, 'set_option', 4)
    def set_option(m, h, item, v):
        tl(m, h).option[item] = v

    # -- the view, the size, the grid
    @model(ST, 'scroll', 3)
    def scroll(m, h, to):
        t = tl(m, h)
        dx, dy = {'right': (STEP, 0), 'left': (-STEP, 0), 'down': (0, STEP), 'up': (0, -STEP)}[to]
        t.look_at(t.at[0] + dx, t.at[1] + dy)

    @model(ST, 'show_size', 6, 4)
    def show_size(m, h):
        t = tl(m, h)
        t.show = None
        return 300, 120, t.cv.w // 3 + 2, t.cv.h // 3 + 2

    @model(ST, 'show_frame', 4)
    def show_frame(m, h, x, y):
        t = tl(m, h)
        w, hh = t.cv.w // 3, t.cv.h // 3
        fw, fh = min(w, t.inside[0] // 3), min(hh, t.inside[1] // 3)
        if x == 'nil':
            t.show = (t.at[0] // 3, t.at[1] // 3)
        else:
            t.show = (min(max(x, 0), w - fw), min(max(y, 0), hh - fh))

    @model(ST, 'view_from_show', 4)
    def view_from_show(m, h, x, y):
        t = tl(m, h)
        t.look_at(3 * x, 3 * y)
        t.show = None

    @model(ST, 'canvas_size', 4, 2)
    def canvas_size(m, h):
        c = tl(m, h).cv
        return S(str(c.w)), S(str(c.h))

    @model(ST, 'set_canvas_size', 4, 1)
    def set_canvas_size(m, h, r):
        t = tl(m, h)
        w, hh = (number(v) for _k, v in r)
        if w is None or hh is None or not (1 <= w <= MAX and 1 <= hh <= MAX):
            return 'bad'
        set_size(t, w, hh)
        return 'small' if w < VIEW[2] - 2 and hh < VIEW[3] - 2 else 'large'

    def set_size(t, w, hh):
        rows = t.cv.block(0, 0, w, hh)
        t.cv = R.Canvas(w, hh)
        t.cv.rows = rows
        t.last = None
        if t.mode == 'drawing':
            t.redraw()
        t.at = (0, 0)
        t.view = VIEW[:2] + (min(VIEW[2], w + 2), min(VIEW[3], hh + 2))

    @model(ST, 'edit_place', 6, 4)
    def edit_place(m, h):
        return tl(m, h).view

    @model(ST, 'grid', 5, 3)
    def grid(m, h):
        t = tl(m, h)
        return 'on' if t.grid else 'off', t.unit, S(str(t.size))

    @model(ST, 'set_grid', 3)
    def set_grid(m, h, r):
        t, r = tl(m, h), {k: v for k, v in r}
        n = number(r['size'])
        t.grid, t.unit = r['grid'] == 'on', r['unit']
        if n is not None and 1 <= n <= 99:              # p10 (3): 1 to 99
            t.size = n

    # -- the colours
    @model(ST, 'choose_colour', 3)
    def choose_colour(m, h, c):
        t = tl(m, h)
        if isinstance(c, int):
            t.colour = c
        elif len(t.colours) > 10:                       # p13: no effect up to ten
            t.cpage = max(0, min(t.cpage + (10 if c == 'next' else -10), (len(t.colours) - 1) // 10 * 10))

    @model(ST, 'colour_number', 4, 1)
    def colour_number(m, h, s):
        n = number(s)
        return n if n in tl(m, h).colours and n > 1 else None

    @model(ST, 'colour_parts', 6, 3)
    def colour_parts(m, h, n):
        c = tl(m, h).colours.get(n) or (0, 0, 0)
        return tuple(S(str(v)) for v in c)

    @model(ST, 'set_colour', 4)
    def set_colour(m, h, n, r):
        t = tl(m, h)
        v = tuple(number(x) for _k, x in r)
        if None in v or max(v) > 65535:
            return
        t.colours[max(t.colours) + 1 if n == 'nil' else n] = v

    # -- files
    @model(ST, 'save_area', 4, 1)
    def save_area(m, h, r):
        t = tl(m, h)
        if r == 'all':
            t.area = (0, 0, t.cv.w, t.cv.h)
            return 'known'
        x, y, w, hh = (number(v) for _k, v in r)
        if None in (x, y, w, hh) or not (0 <= x < t.cv.w and 0 <= y < t.cv.h and w and hh):
            return 'abort'
        t.area = (x, y, min(w, t.cv.w - x), min(hh, t.cv.h - y))
        return 'known'

    @model(ST, 'area_known', 2)
    def area_known(m, h):
        return tl(m, h).area is not None

    @model(ST, 'save_file', 5, 1)
    def save_file(m, h, kind, name):
        t = tl(m, h)
        path = full_name(m, name, kind)
        if path is None or FS.raw_of(path) is not None:
            return 'bad_name'
        if kind == 'draw':
            ok = write_text(m, path, figures_text(t))
        else:
            x, y, w, hh = t.area
            ok = write_words(m, path, image_words(t.cv.block(x, y, w, hh), w))
        return 'ok' if ok else 'bad_name'

    @model(ST, 'load_file', 5, 1)
    def load_file(m, h, kind, name):
        t = tl(m, h)
        path = full_name(m, name, kind)
        if path is None or not path.endswith('.' + kind):       # p24: the extension
            return 'no_file'
        try:
            if kind == 'draw':
                text = read_text(m, path)
                if text is None:
                    return 'no_file'
                (w, hh), pairs, figs = parse_figures(text)
            else:
                words = read_words(m, path)
                if words is None:
                    return 'no_file'
                w, hh, rows = parse_image(words)
        except ValueError:
            return 'no_file'
        t.figs, t.sel = [], None                        # p24: what was drawn goes
        set_size(t, w, hh)
        t.cv = R.Canvas(w, hh)
        if kind == 'image':
            t.cv.rows = rows
            return 'ok'
        for n, c in pairs:
            if c:
                t.colours[n], t.colours[n + 1] = c
        for f in figs:
            R.draw(t.cv, f, glyph)
        if t.mode == 'drawing':
            t.figs = figs
        return 'ok'

    # -- the generator (p26-27)
    @model(ST, 'generate_text', 5, 2)
    def generate_text(m, r, printed):
        r = {k: v for k, v in r}
        base = number(r['x'], True), number(r['y'], True)
        if None in base:
            return 'bad_base', None
        path = full_name(m, r['file'], 'draw')
        text = read_text(m, path) if path else None
        if text is None:
            return 'no_file', None
        try:
            size, pairs, figs = parse_figures(text)
        except ValueError:
            return 'no_file', None
        for k in ('class_name', 'method_name'):
            if not re.fullmatch(r'[a-z]\w*', r[k] or ''):
                return 'bad_name', None
        return 'ok', S(DT.text(r['class_name'], base, size, figs, pairs, r['method'], r['method_name'],
                               printed=printed == 'yes'))

    @model(ST, 'write_text', 4, 1)
    def write(m, name, text):
        path = full_name(m, name, 'esp')
        if path is None or FS.raw_of(path) is not None:
            return 'bad_name'
        return 'ok' if write_text(m, path, text) else 'bad_name'
    return new


def number(s, signed=False):
    s = str(s).strip()
    return int(s) if re.fullmatch(r'-?\d+' if signed else r'\d+', s) else None


def inside(b, x, y):
    return b[0] <= x < b[0] + b[2] and b[1] <= y < b[1] + b[3]


_RM = 'RECONSTRUCTED-FROM-MANUAL'
_S = PACKAGE + '##draw_store'
LABELS = {(c, 'class', n, a): lab for c, n, a, lab in [
    ('simpos##draw_dots', 'blocks', 5, 'INFERENCE (TM-785 p40 the vectors; the dots OURS)'),
    ('simpos##draw_dots', 'outline_blocks', 5, 'INFERENCE (TM-785 p11 item 4: a filled figure\'s frame)'),
    (_S, 'new_tool', 3, _RM + ' (p9 (7) the screen\'s size; p7 what is chosen first)'),
    (_S, 'set_view', 7, 'OURS'),
    (_S, 'blit', 7, 'OURS (the canvas on the screen)'),
    (_S, 'panel_place', 7, _RM + ' (p7 Fig. 2-2 measured; dots OURS)'),
    (_S, 'panel_look', 4, _RM + ' (p7, p11-12, p19 the figures; dots OURS)'),
    (_S, 'panel_hit', 6, 'OURS'),
    (_S, 'choose_shape', 3, _RM + ' (p11 2.5)'),
    (_S, 'set_kind', 4, _RM + ' (p14 Fig. 2-8, p15 Fig. 2-9)'),
    (_S, 'choose_attribute', 3, _RM + ' (p12)'),
    (_S, 'text_attributes', 8, _RM + ' (p17 Fig. 2-10)'),
    (_S, 'set_text_attributes', 3, _RM + ' (p16 文字, p17 Fig. 2-10)'),
    (_S, 'begin_figure', 2, _RM + ' (p13-16 2.6: the clicks each figure takes)'),
    (_S, 'begin_edit', 3, _RM + ' (p17-21 2.7)'),
    (_S, 'step', 6, _RM + ' (p13-21)'),
    (_S, 'hover', 4, 'INFERENCE (the figure follows the mouse; p18, p19 say it of the frames)'),
    (_S, 'cancel', 2, _RM + ' (p8: the right click stops)'),
    (_S, 'stroke', 5, _RM + ' (p20-21 the eraser and the curve; the clicks for the held button OURS)'),
    (_S, 'typed_text', 3, 'OURS'),
    (_S, 'put_characters', 3, _RM + ' (p16 文字)'),
    (_S, 'undo', 2, _RM + ' (p13: the state before the last drawing)'),
    (_S, 'clear_all', 2, _RM + ' (p9 (10))'),
    (_S, 'select_figure', 5, _RM + ' (p18: again for another figure that overlaps)'),
    (_S, 'selected', 2, _RM + ' (p18)'),
    (_S, 'erase_figure', 2, _RM + ' (p18 消去)'),
    (_S, 'change_figure', 2, _RM + ' (p18 変更)'),
    (_S, 'menu_at', 4, 'OURS'),
    (_S, 'set_option', 4, _RM + ' (p19-21 the double click\'s menus)'),
    (_S, 'scroll', 3, _RM + ' (p8-9 (1)-(4); the step OURS)'),
    (_S, 'show_size', 6, _RM + ' (p9 (5): 1/3)'),
    (_S, 'show_frame', 4, _RM + ' (p10 (2))'),
    (_S, 'view_from_show', 4, _RM + ' (p10 (2))'),
    (_S, 'canvas_size', 4, _RM + ' (p10 Fig. 2-3)'),
    (_S, 'set_canvas_size', 4, _RM + ' (p9-10 (1): at most 2000 x 2000)'),
    (_S, 'edit_place', 6, _RM + ' (p10: a small canvas\'s window)'),
    (_S, 'grid', 5, _RM + ' (p10-11 (3), Fig. 2-4)'),
    (_S, 'set_grid', 3, _RM + ' (p10 (3): 1 to 99)'),
    (_S, 'choose_colour', 3, _RM + ' (p13)'),
    (_S, 'colour_number', 4, _RM + ' (p13 change)'),
    (_S, 'colour_parts', 6, 'OURS (for the colour board)'),
    (_S, 'set_colour', 4, _RM + ' (p13 add, change; p31 the parts of a colour)'),
    (_S, 'save_area', 4, _RM + ' (p22-23 Fig. 2-15, 2-16)'),
    (_S, 'area_known', 2, 'OURS'),
    (_S, 'save_file', 5, _RM + ' (p21-23; the formats INFERENCE and OURS)'),
    (_S, 'load_file', 5, _RM + ' (p23-24)'),
    (_S, 'generate_text', 5, _RM + ' (p26-40; the text PRINTED)'),
    (_S, 'write_text', 4, _RM + ' (p27 (8))'),
]}


# --------------------------------------------------------------- the drives
SYSTEM_MENU = (640, 560)


def run(plan, stages=None, prepare=install):
    import simpos_tools as ST
    return ST.run(plan, prepare=prepare, stages=stages)


def menu_item(n):
    """the system menu opened, the Nth item of its first column taken (the
    held login.com has 7; MEASURED: font_editor.py's eighth at (730, 701))"""
    return ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet',
            'click l 730 %d' % (701 + 16 * (n - 8)), 'quiet']


def edit(x, y, b='l', n=1, quiet=True):
    """N clicks at the edit window's dot (X, Y)"""
    return ['click %s %d %d' % (b, 120 + x, 38 + y)] * n + (['quiet'] if quiet else [])


def hover_at(x, y):
    return ['moveto %d %d' % (120 + x, 38 + y), 'quiet']


def shape(name, n=1):
    i = {c: y for c, _x, y, _w, _h in shape_cells() if c}[name]
    return ['click l 58 %d' % (i + 25)] * n + ['quiet']


def attribute(cell):
    for c, x, y, w, h in attribute_cells(Tool('drawing')):
        if c == cell:
            return ['click l %d %d' % (119 + x + w // 2, 873 + y + h // 2), 'quiet']
    raise KeyError(cell)


def command(name):
    for c, x, y, w, h in command_cells():
        if c == name:
            return ['click l %d %d' % (119 + x + w // 2, 1 + y + h // 2), 'quiet']
    raise KeyError(name)


def typed(text):
    return [('text', text), 'key enter', 'quiet']


def main(argv):
    if argv[:1] == ['run']:
        import tutorial
        which = next((a for a in argv[1:] if a in TRIPS), 'figure')
        out = argv[argv.index('--png') + 1] if '--png' in argv else None
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        sess, stop, frames = run(TRIPS[which], stages=upto, prepare=gen_install if which == 'generator' else install)
        print('stop:', stop)
        for t in trace(sess.m, 'drawing_class_generator' if which == 'generator' else 'psi_drawing_tool'):
            print('  ', t)
        if out:
            os.makedirs(out, exist_ok=True)
            for k, rows in frames.items():
                tutorial.png(rows, os.path.join(out, 'drawing_%s.png' % k))
        return 0
    if argv[:1] == ['text']:
        sys.stdout.write(DT.text('graph_drawing', (20, 30), (1280, 944), p40_figures(),
                                 P31_PAIRS, printed='--printed' in argv))
        return 0
    print(__doc__)
    return 2


P40 = os.path.join(HERE, '..', 'docs', 'simpos', 'printed', 'listings', 'TM-785_p40.esp')
P31_PAIRS = [(0, 0), (2, ((30720, 5376, 18944), (32543, 65535, 0)))]     # PRINTED, p31


def p40_figures():
    """the printed data/2 (docs/simpos/printed/listings/TM-785_p40.esp, read
    from the page before this work)"""
    with open(P40, encoding='utf-8') as fh:
        t = fh.read()
    return parse_figures('size(1280,944) ;' + t[t.index('data(draw_line'):t.index('end.')])[2]


def trace(m, cls='psi_drawing_tool'):
    """what the tool did (drawing_executive's slot `trace`), oldest first"""
    import kl0 as K
    ref = K.ClassRef(PACKAGE + '##' + cls)
    if cls == 'psi_drawing_tool':
        ref = K.deref(m.get_slot(ref, 'last'))
        if not isinstance(ref, K.Instance):
            return []
    out, t = [], K.deref(m.get_slot(ref, 'trace'))
    while isinstance(t, K.Cons):
        out.append(show(t.args[0]))
        t = K.deref(t.args[1])
    return out[::-1]


def show(v):
    import kl0 as K
    v = K.deref(v)
    if isinstance(v, K.Str):
        return '"%s"' % text_of(v.codes())
    if isinstance(v, K.Atom):
        return v.name
    if isinstance(v, K.Cons):
        out = []
        while isinstance(v, K.Cons):
            out.append(show(v.args[0]))
            v = K.deref(v.args[1])
        return '[%s]' % ', '.join(out)
    if hasattr(v, 'args'):
        return '{%s}' % ', '.join(show(a) for a in v.args)
    return str(v)


def pick(at, n, title=True, pitch=18):
    """the Nth item of a pop-up menu opened by a click at AT (screen dots):
    the tool's menus in kanji_16, 18 dots an item under a 22-dot title
    (MEASURED); the first menu in the default font, 16 dots an item"""
    top = (22 if title else 2) if pitch == 18 else 20
    return ['click l %d %d' % (at[0] + 40, at[1] + top + pitch * n + pitch // 2), 'quiet']


def sheet(n, *acts, do='do_it', at=(480, 320)):
    """acts on a sheet of N rows (16-dot cells, MEASURED): (ROW, TEXT) types
    a field, (ROW, COLUMN) clicks a cell; then do_it or abort"""
    out = []

    def cell_(r, c):
        return ['click l %d %d' % (at[0] + 2 + 16 * c + 8, at[1] + 30 + 16 * r), 'quiet']
    for r, a in acts:
        out += cell_(r, a if isinstance(a, int) else 2)
        if isinstance(a, str):
            out += [('text', a)] * bool(a) + ['key enter', 'quiet']
    return out + cell_(n, 3 if do == 'do_it' else 9)


def last_click(lines):
    return tuple(int(v) for v in [ln for ln in lines if str(ln).startswith('click')][-1].split()[-2:])


def then(lines, n, title=True, pitch=18):
    """LINES, then the Nth item of the pop-up they open"""
    return lines + pick(last_click(lines), n, title, pitch)


START = then(menu_item(8), 0, pitch=16)

# TM-785's sections in their order: 2.2, 2.6 (every figure), 2.7 (1), 2.4,
# 2.8, 2.9, 2.5 (the colours)
FIGURE_TRIP = [
    ('1_menu', menu_item(8)),
    ('2_window', pick((730, 701), 0, pitch=16)),
    ('3_hover', edit(120, 120) + hover_at(150, 160)),
    ('4_circle', edit(180, 120)),
    ('5_lines', shape('rectangle') + edit(240, 60) + edit(359, 159)
     + shape('fan') + edit(500, 160) + edit(440, 100) + edit(400, 160)
     + shape('ellipse') + edit(560, 70) + edit(700, 150)
     + attribute(('width', 1)) + attribute(('style', 'dashed'))
     + shape('line') + edit(740, 60) + edit(860, 160)
     + attribute(('style', 'dotted')) + shape('arc') + edit(950, 140) + edit(1010, 140) + edit(890, 140)
     + attribute(('width', 3)) + attribute(('style', 'solid'))
     + shape('graph') + edit(60, 260) + edit(120, 220) + edit(200, 500) + edit(200, 500, 'm')
     + edit(160, 280) + edit(220, 230, n=2)),
    ('6_half_menu', shape('half', 2)),
    ('7_half', pick((58, 368), 1) + edit(260, 220) + edit(400, 290)),
    ('8_quarter_menu', shape('quarter', 2)),
    ('9_quarter', pick((58, 417), 3) + edit(430, 220) + edit(530, 290)
     + shape('polygon') + edit(580, 220) + edit(680, 220) + edit(710, 255) + edit(580, 290, n=2)),
    ('10_filled', attribute(('pattern', 'mesh')) + shape('filled_circle') + edit(100, 400) + edit(150, 400)
     + attribute(('pattern', 'left_hatch')) + attribute(('frame', 1))
     + shape('filled_rectangle') + edit(200, 350) + edit(320, 450)
     + attribute(('pattern', 'small_mesh')) + shape('filled_fan') + edit(440, 450) + edit(520, 380) + edit(380, 370)
     + attribute(('pattern', 'dotted')) + shape('filled_ellipse') + edit(560, 350) + edit(700, 450)
     + attribute(('pattern', 'fix')) + shape('filled_polygon') + edit(760, 350) + edit(880, 400) + edit(790, 450, n=2)),
]
EDIT_TRIP = [
    ('0_start', START),
    ('1_line', shape('line') + edit(100, 200) + edit(249, 100)
     + shape('circle') + edit(200, 180) + edit(240, 180)),
    ('2_selected', edit(200, 150, 'm') + edit(200, 150, 'm')),          # the line under the circle
    ('3_menu', edit(200, 150, 'm', n=2)),
    ('4_move', pick((319, 187), 1, False) + hover_at(300, 60) + edit(300, 60)),
    ('5_copy', edit(210, 180, 'm') + then(edit(210, 180, 'm', n=2), 3, False) + edit(500, 60)),
    ('6_change', attribute(('width', 4)) + attribute(('style', 'dash_dotted'))
     + edit(540, 100, 'm') + then(edit(540, 100, 'm', n=2), 2, False)),
    ('7_erase', edit(210, 180, 'm') + then(edit(210, 180, 'm', n=2), 0, False)),
    ('8_undo', shape('undo')),
    ('9_characters', shape('characters', 2)),
    ('10_characters_set', sheet(7, (4, '32'), (5, '48'), (6, '3'))),
    ('11_characters_asked', edit(100, 300)),
    ('12_characters_drawn', typed('PSIDRAW')),
    ('13_vertical', shape('characters', 2) + sheet(7, (1, 12), (2, 12), (6, '*')) + edit(300, 300) + edit(359, 499)
     + typed('ESP')),
    ('14_right_stops', shape('rectangle') + edit(400, 300) + hover_at(460, 340)
     + ['click r %d %d' % (120 + 460, 38 + 340), 'quiet']),
    ('15_grid', command('grid')),
    ('16_grid_on', sheet(3, (0, 6), (1, 10), (2, '40')) + edit(415, 315) + edit(505, 395)),
    ('17_scroll', command('grid') + sheet(3, (0, 9), (1, 6)) + command('right') + command('down')),
    ('18_show', command('show') + ['click l 400 250', 'quiet']),
    ('19_show_moved', ['click l 400 250', 'quiet', 'moveto 302 122', 'quiet']),
    ('20_shown', ['click l 302 122', 'quiet']),
    ('21_save', command('save')),
    ('22_save_draw', pick(last_click(command('save')), 0) + typed('graph')),
    ('23_save_image', then(command('save'), 1) + sheet(2, (0, 14), (1, 10))
     + edit(90, 290) + edit(219, 449) + typed('part')),
    ('24_clear', command('clear')),
    ('25_no_such_file', command('load') + typed('none')),
    ('26_loaded', typed('graph.draw')),
    ('27_size', command('size')),
    ('28_place', sheet(2, (0, '600'), (1, '500')) + hover_at(300, 200)),
    ('29_small', edit(300, 200)),
    ('30_colour', attribute(('op', 'colour'))),
    ('31_colour_added', ['click l %d %d' % (562 + 10 + 48 * 2 + 20, 742 + 95), 'quiet']
     + sheet(3, (0, '30720'), (1, '5376'), (2, '18944'))),
    ('32_colour_exit', ['click l %d %d' % (562 + 110 + 80 + 40, 742 + 20), 'quiet',
                        'click l %d %d' % (562 + 10 + 96 + 80 + 128 + 30, 742 + 95), 'quiet']),
    ('33_close', command('close')),
    ('34_open', ['click l 1250 625', 'quiet']),
    ('35_exit', edit(5, 5) + command('exit')),
]
def menu_pick(at, item, n=1):
    """ITEM of the image edit menu a middle click at the edit window's AT
    opens (N 2: a double click)"""
    k = [c for c, _s in IMAGE_MENU].index(item)
    x, y = min(118 + at[0], 1120), min(36 + at[1], 734)
    return edit(at[0], at[1], 'm') + ['click l %d %d' % (x + 80, y + 2 + 26 * k + 13)] * n + ['quiet']


# p19-21 2.7 (2), every item of Fig. 2-13; then the files (2.8 (2), 2.9 (2))
IMAGE_TRIP = [
    ('0_start', then(menu_item(8), 1, pitch=16)),
    ('1_drawn', shape('characters', 2) + sheet(7, (4, '64'), (5, '64')) + edit(100, 100) + typed('PSI')
     + shape('circle') + edit(500, 160) + edit(560, 160)),
    ('2_menu', edit(600, 300, 'm')),
    ('3_copy', ['click l %d %d' % (118 + 600 + 80, 36 + 300 + 2 + 26 * 2 + 13), 'quiet']
     + edit(90, 90) + edit(299, 169) + edit(90, 300)),
    ('4_move_menu', menu_pick((600, 300), 'move', 2)),
    ('5_move_reverse', pick((118 + 600 + 80, 36 + 300 + 2 + 26 + 13), 2, False)
     + edit(100, 300) + edit(163, 369) + edit(100, 420)),
    ('6_magnify', menu_pick((600, 300), 'magnify') + edit(164, 300) + edit(227, 369) + edit(291, 509)),
    ('7_rotate', menu_pick((600, 300), 'rotate') + edit(164, 100) + edit(227, 169) + edit(200, 133)),
    ('8_fill', attribute(('pattern', 'left_hatch')) + menu_pick((700, 300), 'fill') + edit(500, 160)),
    ('9_fill_clipped', attribute(('pattern', 'mesh')) + menu_pick((700, 300), 'fill', 2)
     + edit(600, 40) + edit(760, 120) + edit(650, 80)),
    ('10_erase', menu_pick((700, 300), 'erase') + edit(440, 160) + edit(560, 180)),
    ('11_curve', attribute(('pattern', 'fix')) + menu_pick((700, 300), 'curve') + edit(400, 400) + hover_at(460, 340)
     + hover_at(520, 400) + hover_at(580, 340) + edit(640, 400) + ['click r 800 700', 'quiet']),
    ('12_eraser_width', menu_pick((600, 300), 'eraser', 2)),
    ('13_eraser', pick((118 + 600 + 80, 36 + 300 + 2 + 26 * 6 + 13), 7, False)
     + edit(420, 370) + hover_at(620, 370) + edit(620, 370) + ['click r 800 700', 'quiet']),
    ('14_undo', shape('undo')),
    ('15_redo', menu_pick((600, 300), 'eraser') + edit(420, 370) + edit(620, 370) + ['click r 800 700', 'quiet']),
    ('16_save', command('save') + sheet(2, (0, 9)) + typed('whole')),
    ('17_save_key', command('save') + sheet(2, (0, 14), (1, 15))),
    ('18_save_part', sheet(4, (0, '440'), (1, '90'), (2, '130'), (3, '140')) + typed('part')),
    ('19_load', then(command('load'), 1) + typed('part')),
    ('20_exit', command('exit')),
]
GEN_FORM = dict(at=(400, 300))
# p26-27: the sheet, a data file that is not there, Fig. 3-2's settings
# with p40's figures in graph.draw (placed by gen_install)
GEN_TRIP = [
    ('1_sheet', menu_item(9)),
    ('2_no_file', sheet(8, (0, 'none'), **GEN_FORM)),
    ('3_again', ['key enter', 'quiet']),
    ('4_filled', sheet(8, (0, 'graph.draw'), (1, '20'), (2, '30'), (3, 'graph_drawing'), (7, 'graph'),
                       **GEN_FORM)[:-2]),
    ('5_written', sheet(8, **GEN_FORM)),
    ('6_buffer', menu_item(9) + sheet(8, (0, 'graph'), (6, 18), (7, 'drawing'), **GEN_FORM)),
    ('7_buffer_exists', menu_item(9) + sheet(8, (0, 'graph'), (6, 18), (7, 'drawing'), **GEN_FORM)),
    ('8_abort', ['key enter', 'quiet'] + sheet(8, do='abort', **GEN_FORM)),
]
TRIPS = {'figure': FIGURE_TRIP, 'edit': EDIT_TRIP, 'image': IMAGE_TRIP, 'generator': GEN_TRIP}


def gen_install(m):
    install(m)
    t = Tool('drawing')
    t.figs = p40_figures()
    t.colours.update({2: P31_PAIRS[1][1][0], 3: P31_PAIRS[1][1][1]})
    write_text(m, home(m) + '>graph.draw', figures_text(t))


# the generated program run (test_drawing.py): a program that makes its
# object and window and draws (OURS)
DEMO = """class graph_demo has
nature as_program;
attribute window := 0;
instance
:goal(_) :- :new(#graph_drawing, O), :get_window(O, W), :activate(W),
        #graph_demo!window := W, :draw(O, W);
end.
"""


def run_generated(figs, base=(20, 30), printed=False, pairs=((0, 0),)):
    """the program generated for FIGS, compiled by psi/espc.py and started
    from the system menu -> the rows of its window's inside, their width"""
    import kl0 as K

    def prepare(m):
        install(m)
        text = DT.text('graph_drawing', base, (1280, 944), figs, pairs, printed=printed)
        for t in compile_text(text + DEMO, 'user_draw'):
            m.lib.add(t)
        add_items(m, ['{"graph", user_draw##graph_demo}'])
    sess, stop, frames = run([('drawn', menu_item(10))], prepare=prepare)
    w = K.deref(sess.m.get_slot(K.ClassRef('user_draw##graph_demo'), 'window'))
    if not isinstance(w, K.Instance):
        raise RuntimeError('graph_demo made no window: %s' % stop)
    if 'drawn' not in frames:
        raise RuntimeError('the generated program stopped: %s' % stop)
    return sess, stop, frames['drawn'], w


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
