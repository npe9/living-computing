#!/usr/bin/env python3
"""The dots of the PSI graphics tool's figures (RCN-graphics_tool, TM-785):
a canvas (rows of ints, the leftmost dot the highest bit, 1 = black) and
every figure of TM-785 PDF p40's data/2 drawn on it.  OURS code.

THE DOTS are those the window stand-ins draw (psi/standin/window_pane.esp
shape_in/9, frame_in/7, lines_in/5, pattern_in/7; psi/winfb.py line), so
that a figure looks the same in the tool and drawn by the generated
program on a standard_window (psi/test_drawing.py compares them dot by
dot).  No source shows which dots SIMPOS set.  What the stand-ins do not
draw is defined here, OURS: the broken line styles, characters scaled to
any size, a region turned by any angle.

A figure is (METHOD, [ARGS]) as TM-785 p40 prints it (PRINTED-INTERFACE):
  draw_line               X1 Y1 X2 Y2 Width Style Op
  draw_rectangle          X Y W H Width Style Op
  draw_circle             CX CY R Width Style Op
  draw_arc, draw_fan      CX CY R A1 A2 Width Style Op
  draw_ellipse            CX CY RX RY Width Style Op
  draw_elliptical_arc     CX CY RX RY A1 A2 Width Style Op
  draw_graph, draw_polygon  [(X,Y)...] X Y W H Width Style Op
  draw_filled_rectangle   X Y W H Frame Pattern Op
  draw_filled_circle      CX CY R Frame Pattern Op
  draw_filled_ellipse     CX CY RX RY Frame Pattern Op
  draw_filled_fan         CX CY R A1 A2 Frame Pattern Op
  draw_filled_polygon     [(X,Y)...] Frame Pattern Op   (not on p40; the
                          held rmon.esp draw_gc/7 vector {PL, 0, fix, OP})
  draw_characters         [(Code,X,Y,W,H)...] Op Font
Frame 1 draws the figure's outline too, 0 does not: INFERENCE (TM-785 p11
Fig. 2-6 item 4, "the fill pattern's frame, yes or no", is the only fill
attribute beside the pattern, and p40 prints 1 where held callers pass 0).
Op: set, reset, exclusive_or, or a colour number (TM-785 p12); the one-
plane screen shows a colour as set (OURS).
"""
import math

STYLES = {                      # the 16-dot style word; the looks OURS from
    'solid': 0xFFFF,            # TM-785 p7 Fig. 2-2's five boxes; the names
    'dashed': 0xFCFC,           # solid and dotted PRINTED (p40), others OURS
    'dotted': 0xCCCC,
    'dash_dotted': 0xFF18,
    'dash_dot_dotted': 0xFCCC,
}
PATTERNS = {                    # window_pane.esp named/3, four rows a tile
    'fix': (0xFFFF,) * 4,
    'light_paint': (0x7777, 0xDDDD, 0x7777, 0xDDDD),
    'dotted': (0xAAAA, 0, 0xAAAA, 0),
    'rough_dotted': (0x8888, 0, 0x2222, 0),
    'mesh': (0xFFFF, 0x8888, 0x8888, 0x8888),
    'small_mesh': (0xAAAA, 0x5555, 0xAAAA, 0x5555),
    'left_hatch': (0x8888, 0x4444, 0x2222, 0x1111),
    'right_hatch': (0x1111, 0x2222, 0x4444, 0x8888),
}


def op_name(op):
    return 'set' if isinstance(op, int) else op


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rows = [0] * h
        self._pat = {}

    def copy(self):
        c = Canvas(self.w, self.h)
        c.rows = list(self.rows)
        return c

    def pattern_row(self, name, y):
        k = (name, y & 3)
        if k not in self._pat:
            word, v = PATTERNS[name][y & 3], 0
            n = (self.w + 15) // 16
            for _ in range(n):
                v = v << 16 | word
            self._pat[k] = v >> (16 * n - self.w)
        return self._pat[k]

    def dot(self, x, y):
        return self.rows[y] >> (self.w - 1 - x) & 1

    def put(self, y, mask, op):
        if 0 <= y < self.h and mask:
            if op == 'reset':
                self.rows[y] &= ~mask
            elif op == 'exclusive_or':
                self.rows[y] ^= mask
            else:
                self.rows[y] |= mask

    def bits(self, x0, x1):
        """the mask of the dots x0 <= x < x1, cut to the canvas"""
        x0, x1 = max(0, x0), min(self.w, x1)
        return ((1 << (x1 - x0)) - 1) << (self.w - x1) if x1 > x0 else 0

    def span(self, y, x0, x1, op, pat='fix'):
        if 0 <= y < self.h:
            m = self.bits(x0, x1)
            self.put(y, m if pat == 'fix' else m & self.pattern_row(pat, y), op)

    def plot(self, x, y, op):
        if 0 <= x < self.w:
            self.put(y, 1 << (self.w - 1 - x), op)

    def fill(self, x, y, w, h, op, pat='fix'):
        for yy in range(max(0, y), min(self.h, y + h)):
            self.span(yy, x, x + w, op, pat)

    # -- lines (winfb.Frame.line: Width dots across the minor axis)
    def line(self, x1, y1, x2, y2, width, style, op):
        word = STYLES[style]
        dx, dy = abs(x2 - x1), -abs(y2 - y1)
        sx, sy = (1 if x1 < x2 else -1), (1 if y1 < y2 else -1)
        xmajor, err, x, y, i = dx >= -dy, dx + dy, x1, y1, 0
        while True:
            if word >> (15 - (i & 15)) & 1:
                for k in range(width):
                    self.plot(*((x, y + k) if xmajor else (x + k, y)), op)
            if x == x2 and y == y2:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy
            i += 1

    def frame(self, x, y, w, h, width, style, op):
        if style == 'solid':
            for yy in range(y, y + h):
                if yy < y + width or yy >= y + h - width:
                    self.span(yy, x, x + w, op)
                else:
                    self.span(yy, x, x + min(width, w), op)
                    self.span(yy, max(x + width, x + w - width), x + w, op)
            return
        for k in range(width):                  # OURS: ring by ring, clockwise
            x0, y0, x1, y1 = x + k, y + k, x + w - 1 - k, y + h - 1 - k
            if x1 < x0 or y1 < y0:
                return
            ring = ([(a, y0) for a in range(x0, x1 + 1)] + [(x1, b) for b in range(y0 + 1, y1 + 1)]
                    + ([(a, y1) for a in range(x1 - 1, x0 - 1, -1)] if y1 > y0 else [])
                    + ([(x0, b) for b in range(y1 - 1, y0, -1)] if x1 > x0 else []))
            for i, p in enumerate(ring):
                if STYLES[style] >> (15 - (i & 15)) & 1:
                    self.plot(p[0], p[1], op)

    # -- shapes (window_pane.esp shape_in/9)
    def shape(self, cx, cy, rx, ry, width, angles, pat, op, style='solid'):
        """WIDTH 0 fills; ANGLES None or (A1, A2) anticlockwise from the
        right in degrees"""
        inside = sector(angles)
        for y in range(-ry, ry + 1):
            yy = cy + y
            if not 0 <= yy < self.h:
                continue
            h = half(rx, ry, y)
            inner = -1
            if width and rx - width >= 0 and ry - width >= abs(y):
                inner = half(rx - width, ry - width, y)
            spans = [(-h, h)] if inner < 0 else [(-h, -inner - 1), (inner + 1, h)]
            for a, b in spans:
                if a > b:
                    continue
                if inside is None and style == 'solid':
                    self.span(yy, cx + a, cx + b + 1, op, pat)
                    continue
                m = 0
                for x in range(max(a, -cx), min(b, self.w - 1 - cx) + 1):
                    if (inside is None or inside(x, -y)) and \
                            (style == 'solid' or on_arc(x, -y, rx, ry, style)):
                        m |= 1 << (self.w - 1 - cx - x)
                if pat != 'fix':
                    m &= self.pattern_row(pat, yy)
                self.put(yy, m, op)

    def polygon_fill(self, pts, pat, op):
        """every row between the edges' crossings, even-odd (OURS; the
        stand-in's draw_filled_polygon/5 fills a convex one the same)"""
        for y in range(max(0, min(p[1] for p in pts)), min(self.h - 1, max(p[1] for p in pts)) + 1):
            m, xs = 0, []
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                if ya == yb:
                    if y == ya:
                        m |= self.bits(min(xa, xb), max(xa, xb) + 1)
                    continue
                if min(ya, yb) <= y <= max(ya, yb):
                    x = xa + trunc((y - ya) * (xb - xa), yb - ya)
                    m |= self.bits(x, x + 1)
                    if y < max(ya, yb):
                        xs.append(x)
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                m |= self.bits(a, b + 1)
            self.put(y, m if pat == 'fix' else m & self.pattern_row(pat, y), op)

    # -- blocks of dots, ints of w bits
    def block(self, x, y, w, h):
        out = []
        for yy in range(y, y + h):
            if not 0 <= yy < self.h:
                out.append(0)
                continue
            r = self.rows[yy] << max(0, x + w - self.w) >> max(0, self.w - x - w)
            out.append(r & ((1 << w) - 1))
        return out

    def put_block(self, x, y, w, rows, op):
        """TM-785 p18's transfer operations: exclusive_or, copy (opaque),
        reverse (the block inverted, opaque); or set (its 1 dots only)"""
        for j, r in enumerate(rows):
            yy = y + j
            if not 0 <= yy < self.h:
                continue
            area = self.bits(x, x + w)
            sh = self.w - x - w
            if op == 'reverse':
                r ^= (1 << w) - 1
            v = (r << sh if sh >= 0 else r >> -sh) & area
            if op == 'exclusive_or':
                self.rows[yy] ^= v
            elif op == 'set':
                self.rows[yy] |= v
            else:
                self.rows[yy] = self.rows[yy] & ~area | v

    def region(self, x, y, clip=None):
        """the 4-connected dots of (x, y)'s value (window_pane.esp
        paint_in/5), as {row: mask}, inside CLIP (x0, y0, x1, y1)"""
        x0, y0, x1, y1 = clip or (0, 0, self.w, self.h)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
        if not (x0 <= x < x1 and y0 <= y < y1):
            return {}
        area, v = self.bits(x0, x1), self.dot(x, y)
        free = {}
        done = {}
        todo = [(y, 1 << (self.w - 1 - x))]
        while todo:
            yy, seed = todo.pop()
            if yy not in free:
                free[yy] = area & (self.rows[yy] if v else ~self.rows[yy])
            f = free[yy] & ~done.get(yy, 0)
            m = seed & f
            if not m:
                continue
            m = flood(m, f)
            done[yy] = done.get(yy, 0) | m
            if yy > y0:
                todo.append((yy - 1, m))
            if yy + 1 < y1:
                todo.append((yy + 1, m))
        return done


def flood(seed, free):
    """SEED widened along the row over the FREE dots.  A carry added to a
    run of 1s travels to its high end, so each side costs one addition"""
    up = free & ~(free + (seed & free)) | seed
    n = free.bit_length()
    rev = int(bin(free | 1 << n)[2:][::-1], 2) >> 1 if free else 0
    rs = int(bin(seed | 1 << n)[2:][::-1], 2) >> 1 if free else 0
    down = rev & ~(rev + (rs & rev)) | rs
    back = int(bin(down | 1 << n)[2:][::-1], 2) >> 1 if free else 0
    return (up | back) & free


def trunc(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def half(rx, ry, y):
    """the half-width of the ellipse's row Y (shape_in/9)"""
    if abs(y) > ry:
        return -1
    h = math.isqrt(ry * ry + ry - y * y)
    return rx if ry == 0 else rx * h // ry


def cs(a):
    a = math.radians(a % 360)
    return math.floor(1024 * math.cos(a) + 0.5), math.floor(1024 * math.sin(a) + 0.5)


def sector(angles):
    if angles is None or (angles[1] - angles[0]) % 360 == 0:
        return None
    (c1, s1), (c2, s2) = cs(angles[0]), cs(angles[1])
    if (angles[1] - angles[0]) % 360 <= 180:
        return lambda x, u: c1 * u - s1 * x >= 0 and c2 * u - s2 * x <= 0
    return lambda x, u: c1 * u - s1 * x >= 0 or c2 * u - s2 * x <= 0


def on_arc(x, u, rx, ry, style):
    """a broken style along a curve (OURS): the style's bit at the dot's
    angle times the mean radius"""
    t = math.atan2(u * max(rx, 1), x * max(ry, 1)) % (2 * math.pi)
    return STYLES[style] >> (15 - (int(t * (rx + ry) / 2) & 15)) & 1


def rim(cx, cy, r, a):
    c, s = cs(a)
    rnd = lambda v: trunc(2 * v + (1024 if v >= 0 else -1024), 2048)  # noqa: E731
    return cx + rnd(r * c), cy - rnd(r * s)


def scaled(rows, w, h, w2, h2):
    """a w x h block at w2 x h2, nearest dot (OURS)"""
    out = []
    cols = [x * w // w2 for x in range(w2)]
    for y in range(h2):
        r = rows[y * h // h2]
        v = 0
        for c in cols:
            v = v << 1 | (r >> (w - 1 - c) & 1)
        out.append(v)
    return out


def turned(rows, w, h, degrees):
    """a w x h block turned DEGREES anticlockwise about its bottom-left dot:
    (dx, dy, w2, rows2), its new top-left relative to the old bottom-left
    (TM-785 p19 "回転": the angle from the bottom-left corner; the pivot
    INFERENCE, the nearest dot OURS)"""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    pts = [(x * c - u * s, x * s + u * c) for x in (0, w - 1) for u in (0, h - 1)]
    x0, x1 = (f(round(p[0], 6) for p in pts) for f in (min, max))
    u0, u1 = (f(round(p[1], 6) for p in pts) for f in (min, max))
    x0, x1, u0, u1 = math.floor(x0), math.ceil(x1), math.floor(u0), math.ceil(u1)
    out = []
    for u in range(u1, u0 - 1, -1):
        v = 0
        for x in range(x0, x1 + 1):
            sx, su = round(x * c + u * s), round(-x * s + u * c)
            on = 0 <= sx < w and 0 <= su < h and rows[h - 1 - su] >> (w - 1 - sx) & 1
            v = v << 1 | on
        out.append(v)
    return x0, -u1, x1 - x0 + 1, out


def glyph(font, code):
    """(w, h, rows) of CODE in a winfb.Font, or None"""
    r = font.records.get(code)
    if r is None:
        return None
    x, y, w, h, _bias = r
    return w, h, [font.bits(x, y, w, j) for j in range(h)]


def draw(cv, fig, fonts):
    """FIG drawn on canvas CV; FONTS(name, code) -> (w, h, rows)"""
    method, a = fig
    if method == 'draw_characters':
        chars, op, name = a
        for code, x, y, w, h in chars:
            g = fonts(name, code)
            if g is None or w < 1 or h < 1:
                continue
            rows = scaled(g[2], g[0], g[1], w, h)
            for j, r in enumerate(rows):
                sh = cv.w - x - w
                cv.put(y + j, (r << sh if sh >= 0 else r >> -sh) & cv.bits(x, x + w), op_name(op))
        return
    op = op_name(a[-1])
    how = a[-2]
    wd = a[-3]
    if method == 'draw_line':
        cv.line(*a[:4], wd, how, op)
    elif method == 'draw_rectangle':
        cv.frame(*a[:4], wd, how, op)
    elif method == 'draw_circle':
        cv.shape(a[0], a[1], a[2], a[2], wd, None, 'fix', op, how)
    elif method in ('draw_arc', 'draw_fan'):
        cv.shape(a[0], a[1], a[2], a[2], wd, (a[3], a[4]), 'fix', op, how)
        if method == 'draw_fan':
            for ang in (a[3], a[4]):
                cv.line(a[0], a[1], *rim(a[0], a[1], a[2], ang), wd, how, op)
    elif method == 'draw_ellipse':
        cv.shape(*a[:4], wd, None, 'fix', op, how)
    elif method == 'draw_elliptical_arc':
        cv.shape(*a[:4], wd, (a[4], a[5]), 'fix', op, how)
    elif method in ('draw_graph', 'draw_polygon'):
        pts = list(a[0]) + ([a[0][0]] if method == 'draw_polygon' else [])
        for p, q in zip(pts, pts[1:]):
            cv.line(*p, *q, wd, how, op)
    elif method == 'draw_filled_rectangle':
        cv.fill(*a[:4], op, how)
    elif method == 'draw_filled_circle':
        cv.shape(a[0], a[1], a[2], a[2], 0, None, how, op)
    elif method == 'draw_filled_ellipse':
        cv.shape(*a[:4], 0, None, how, op)
    elif method == 'draw_filled_fan':
        cv.shape(a[0], a[1], a[2], a[2], 0, (a[3], a[4]), how, op)
    elif method == 'draw_filled_polygon':
        cv.polygon_fill(list(a[0]), how, op)
    else:
        raise ValueError('no figure %r' % (method,))
    if method.startswith('draw_filled_') and wd:
        draw(cv, outline(fig), fonts)


OUTLINE = {'draw_filled_rectangle': 'draw_rectangle', 'draw_filled_circle': 'draw_circle',
           'draw_filled_ellipse': 'draw_ellipse', 'draw_filled_fan': 'draw_fan'}


def outline(fig):
    """a filled figure's frame, one solid dot (OURS)"""
    method, a = fig
    if method == 'draw_filled_polygon':
        x, y, w, h = bounds(fig)
        return 'draw_polygon', [a[0], x, y, w, h, 1, 'solid', a[-1]]
    return OUTLINE[method], list(a[:-3]) + [1, 'solid', a[-1]]


def bounds(fig):
    """the figure's rectangle (x, y, w, h) (TM-785 p16 Fig. 2-11: a figure
    is managed by the rectangle around it)"""
    method, a = fig
    if method == 'draw_line':
        x0, x1 = sorted((a[0], a[2]))
        y0, y1 = sorted((a[1], a[3]))
        return x0, y0, x1 - x0 + 1, y1 - y0 + 1
    if method in ('draw_rectangle', 'draw_filled_rectangle'):
        return tuple(a[:4])
    if method in ('draw_circle', 'draw_filled_circle'):
        return a[0] - a[2], a[1] - a[2], 2 * a[2] + 1, 2 * a[2] + 1
    if method in ('draw_ellipse', 'draw_filled_ellipse'):
        return a[0] - a[2], a[1] - a[3], 2 * a[2] + 1, 2 * a[3] + 1
    if method in ('draw_graph', 'draw_polygon', 'draw_filled_polygon'):
        pts = a[0]
    elif method == 'draw_characters':
        pts = [p for c in a[0] for p in ((c[1], c[2]), (c[1] + c[3] - 1, c[2] + c[4] - 1))]
    else:                       # arcs and fans: the ends and the axes crossed
        if method == 'draw_elliptical_arc':
            cx, cy, rx, ry, a1, a2 = a[:6]
        else:
            cx, cy, rx, a1, a2 = a[:5]
            ry = rx
        sweep = (a2 - a1) % 360 or 360
        angs = [a1, a2] + [k for k in range(0, 720, 90) if a1 % 360 < k < a1 % 360 + sweep]
        pts = [(round(cx + rx * math.cos(math.radians(t))),
                round(cy - ry * math.sin(math.radians(t)))) for t in angs]
        if 'fan' in method:
            pts.append((cx, cy))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1


def moved(fig, dx, dy):
    method, a = fig
    a = list(a)
    if method == 'draw_line':
        a[:4] = [a[0] + dx, a[1] + dy, a[2] + dx, a[3] + dy]
    elif method in ('draw_graph', 'draw_polygon', 'draw_filled_polygon'):
        a[0] = [(x + dx, y + dy) for x, y in a[0]]
    elif method == 'draw_characters':
        a[0] = [(c, x + dx, y + dy, w, h) for c, x, y, w, h in a[0]]
    else:
        a[:2] = [a[0] + dx, a[1] + dy]
    return method, a


def rects(rows, w):
    """rows of W bits as {x, y, w, h} blocks of 1 dots: runs, equal runs of
    rows that follow joined"""
    out, live = [], {}
    for y, r in enumerate(list(rows) + [0]):
        now = {}
        while r:
            top = r.bit_length()
            low = (~r & ((1 << top) - 1)).bit_length()
            run = (w - top, top - low)
            r &= (1 << low) - 1
            now[run] = live.pop(run, y)
        out += [(x, y0, n, y - y0) for (x, n), y0 in live.items()]
        live = now
    return sorted(out, key=lambda t: (t[1], t[0]))
