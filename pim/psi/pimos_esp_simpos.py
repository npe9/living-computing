#!/usr/bin/env python3
"""The colour display of psi/pimos_esp.py's runners (OURS): the kl0 models
of `simpos##colour_device`, which psi/pimos_esp_standin/colour_canvas.esp
sends, and the colours beside the 1-bit frame.

A colour window's inside is a canvas of colour numbers, one byte a dot.
paint/8 runs a list of drawing commands on it; present/10 puts a part of it
on the device's frame (a dot not of colour 0 is set, through the winfb
commands fill and styled line, so the frame's stream stays whole) and its
colours in the INK: an RGB (or none) for every dot of the frame.  The ink
follows the device through its tee: a command that draws on the frame
takes the ink of its rectangle off, copy moves it, save and restore keep
it with their slot.  png_bytes gives the frame with its inks as an RGB PNG.

What is OURS: all of it, but the glyphs (test_11, held, for font_13: psi/
windev.py) and the shapes, which are window_pane.esp's (a disc x*x + y*y
=< R*R + R, a line's pen across its major axis).  `dotted`, `broken` and
`left_hatch` are patterns with no held dots; here every second dot
(window.md §2.5 names them only)."""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import windev  # noqa: E402
import winfb  # noqa: E402

DEVICE = 'simpos##colour_device'
W, H = winfb.W, winfb.H
FONT_13_ADVANCE = 13        # font_13.esp's printed cell


class Canvas:
    def __init__(self, w, h):
        self.w, self.h, self.dots, self.pairs, self.black = w, h, bytearray(w * h), None, False
        self.box = None

    def rgb(self, n):
        """the RGB of colour N: its pair's, else for 0 the background and
        for any other number the background's opposite"""
        got = self.pairs.get(n & ~1)
        if got:
            return got[n & 1]
        return (0, 0, 0) if (n == 0) == self.black else (255, 255, 255)

    def touch(self, x0, y0, x1, y1):
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, self.w), min(y1, self.h)
        if x0 < x1 and y0 < y1:
            b = self.box
            self.box = (x0, y0, x1, y1) if b is None else \
                (min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1))

    def dot(self, x, y, op):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            self.dots[i] = self.dots[i] ^ 1 if op == 'xor' else op


class Ink:
    """the colours beside the frame of one device"""

    def __init__(self, dev):
        self.dev, self.palette, self.index = dev, [None], {}
        self.rows = [bytearray(W) for _ in range(H)]
        self.saved, self.off = {}, False      # OFF: drawing on an area, not the frame
        self.quiet = False
        dev.tees.append(self.command)

    def code(self, rgb):
        if rgb not in self.index:
            if len(self.palette) > 255:
                raise ValueError('more than 255 colours')
            self.index[rgb] = len(self.palette)
            self.palette.append(rgb)
        return self.index[rgb]

    def wipe(self, x, y, w, h):
        w = min(w, W - x)
        if w > 0:
            for j in range(y, min(y + h, H)):
                self.rows[j][x:x + w] = bytes(w)

    def command(self, op, a):
        prim = op >> 4
        if prim == winfb.TARGET:
            if a[0] & 255 == 0:
                self.off = a[1] == 1
            return
        if prim == winfb.RESTORE:
            got = self.saved.get(a[0])
            if got:
                x, y, rows = got
                for j, r in enumerate(rows):
                    self.rows[y + j][x:x + len(r)] = r
            return
        if prim == winfb.SAVE:
            i, x, y, w, h = a[0] & 255, a[1], a[2], a[3], a[4]
            x1, y1 = min(x + w, W), min(y + h, H)
            self.saved[i] = (x, y, [bytes(self.rows[j][x:x1]) for j in range(y, y1)])
            return
        if self.off or self.quiet:
            return
        if prim == winfb.FILL:
            self.wipe(*a[:4])
        elif prim == winfb.COPY:
            sx, sy, w, h, dx, dy = a
            w, h = min(w, W - sx, W - dx), min(h, H - sy, H - dy)
            rows = [bytes(self.rows[sy + j][sx:sx + w]) for j in range(max(h, 0))]
            for j, r in enumerate(rows):
                self.rows[dy + j][dx:dx + w] = r


def ink(m):
    d = windev.device(m)
    i = getattr(d, 'ink', None)
    if i is None:
        i = d.ink = Ink(d)
    return i


def png_bytes(m):
    """the frame as a PNG: windev's 1-bit one, or RGB when a dot has ink"""
    d = windev.device(m)
    i = getattr(d, 'ink', None)
    if i is None or not any(any(r) for r in i.rows):
        return windev.png_bytes(d.frame)
    sw, sh = windev.SCREEN_W, H
    pal = [bytes(p) if p else None for p in i.palette]
    out = bytearray()
    for y in range(sh):
        bits, inks = d.frame.rows[y], i.rows[y]
        line, text = bytearray(), bin(bits)[2:].zfill(W)
        for x in range(sw):
            c = inks[x]
            line += pal[c] if c else (b'\0\0\0' if text[x] == '1' else b'\xff\xff\xff')
        out += b'\0' + line

    def chunk(kind, data):
        c = kind + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', sw, sh, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(out), 9)) + chunk(b'IEND', b''))


def uncovered(p, c):
    """the parts of the rectangle P (x0, y0, x1, y1) that C does not cover"""
    x0, y0, x1, y1 = p
    cx0, cy0, cx1, cy1 = max(x0, c[0]), max(y0, c[1]), min(x1, c[2]), min(y1, c[3])
    if cx0 >= cx1 or cy0 >= cy1:
        return [p]
    return [q for q in ((x0, y0, x1, cy0), (x0, cy1, x1, y1), (x0, cy0, cx0, cy1), (cx1, cy0, x1, cy1))
            if q[0] < q[2] and q[1] < q[3]]


OPS = {'set': 1, 'reset': 0, 'exclusive_or': 'xor', 'copy': 1}


def install(models, K):
    def canvases(m):
        c = getattr(m, 'colour_canvases', None)
        if c is None:
            c = m.colour_canvases = {}
        return c

    def refuse(what, v):
        raise K.Refusal('simpos', 'colour_device %s: %r' % (what, v))

    def items(v):
        out, v = [], K.deref(v)
        while isinstance(v, K.Cons):
            out.append(K.deref(v.args[0]))
            v = K.deref(v.args[1])
        return out

    def colour(v):
        v = K.deref(v)
        if isinstance(v, int) and 0 <= v < 256:
            return v
        if isinstance(v, K.Atom) and v.name in OPS:
            return OPS[v.name]
        refuse('operation', v)

    def ints(vs):
        out = [K.deref(v) for v in vs]
        for v in out:
            if not isinstance(v, int):
                refuse('coordinate', v)
        # a kl0 word is unsigned here and there: 32-bit two's complement
        return [v - (1 << 32) if v >= 1 << 31 else v for v in out]

    def solid(pt, x, y):
        return pt in ('solid', 'fix') or (x + y) % 2 == 0

    def pattern(v):
        v = K.deref(v)
        if not isinstance(v, K.Atom) or v.name not in ('solid', 'fix', 'dotted', 'broken',
                                                       'left_hatch'):
            refuse('pattern', v)
        return v.name

    def font(m, v):
        """-> (windev font id, the advance)"""
        v = K.deref(v)
        if isinstance(v, K.Instance):
            return K.deref(m.get_slot(v, 'id')), K.deref(m.get_slot(v, 'width'))
        if v == 0 or getattr(v, 'cid', getattr(v, 'id', None)) == 'simpos##font_13':
            return 0, FONT_13_ADVANCE
        refuse('font', v)

    def rect(c, x, y, w, h, op, pt='solid'):
        if op != 'xor' and pt in ('solid', 'fix'):
            x0, x1 = max(x, 0), min(x + w, c.w)
            if x0 < x1:
                for j in range(max(y, 0), min(y + h, c.h)):
                    c.dots[j * c.w + x0:j * c.w + x1] = bytes([op]) * (x1 - x0)
        else:
            for j in range(max(y, 0), min(y + h, c.h)):
                for i in range(max(x, 0), min(x + w, c.w)):
                    if solid(pt, i, j):
                        c.dot(i, j, op)
        c.touch(x, y, x + w, y + h)

    def draw(m, c, name, a):
        d = windev.device(m)
        if name == 'background':
            k = K.deref(a[0])
            c.black = getattr(k, 'name', None) == 'black'
            c.touch(0, 0, c.w, c.h)
        elif name == 'draw_string':
            x, y = ints(a[:2])
            s, (fid, adv), op = K.deref(a[2]), font(m, a[3]), colour(a[4])
            for k, code in enumerate(s.codes()):
                f = d.partner(fid, code)
                fnt = d.frame.fonts[f]
                r = fnt.records.get(code)
                if r is None:
                    refuse('a code the font lacks', '%04x' % code)
                gx, gy, gw, gh, bias = r[:5]
                for j in range(gh):
                    b = fnt.bits(gx, gy, gw, j)
                    for i in range(gw):
                        if b >> (gw - 1 - i) & 1:
                            c.dot(x + k * adv + i, y + bias + j, op)
            c.touch(x, y, x + adv * len(s.codes()), y + 24)
        elif name == 'draw_filled_rectangle':
            x, y, w, h = ints(a[:4])
            rect(c, x, y, w, h, colour(a[6]), pattern(a[5]))
        elif name == 'draw_rectangle':
            x, y, w, h, l = ints(a[:5])
            op, pt = colour(a[6]), pattern(a[5])
            for r in ((x, y, w, l), (x, y + h - l, w, l), (x, y + l, l, h - 2 * l),
                      (x + w - l, y + l, l, h - 2 * l)):
                rect(c, *r, op, pt)
        elif name == 'draw_line':
            x1, y1, x2, y2, wd = ints(a[:5])
            op, pt = colour(a[6]), pattern(a[5])
            dx, dy = abs(x2 - x1), -abs(y2 - y1)
            sx, sy, e, x, y = 1 if x2 > x1 else -1, 1 if y2 > y1 else -1, dx + dy, x1, y1
            while True:
                for k in range(wd):
                    px, py = (x, y + k) if dx >= -dy else (x + k, y)
                    if solid(pt, px, py):
                        c.dot(px, py, op)
                if (x, y) == (x2, y2):
                    break
                e2 = 2 * e
                if e2 >= dy:
                    e, x = e + dy, x + sx
                if e2 <= dx:
                    e, y = e + dx, y + sy
            c.touch(min(x1, x2), min(y1, y2), max(x1, x2) + wd, max(y1, y2) + wd)
        elif name in ('draw_circle', 'draw_filled_circle'):
            x, y, r, wd = ints(a[:4])
            op, pt = colour(a[5]), pattern(a[4])
            for j in range(-r, r + 1):
                for i in range(-r, r + 1):
                    q = i * i + j * j
                    if q <= r * r + r and (name == 'draw_filled_circle'
                                           or q > (r - wd) * (r - wd) + (r - wd)):
                        if name == 'draw_filled_circle' and not solid(pt, i, j):
                            continue
                        c.dot(x + i, y + j, op)
            c.touch(x - r, y - r, x + r + 1, y + r + 1)
        elif name == 'transfer':
            # seqanal (IFS No.68, 2026-12-27): transfer(SX, SY, DX, DY, Wd,
            # Ht, Op) in the window itself: Op copy, exclusive_or (the
            # colour numbers xor-ed, plane by plane), or the matrix {A, B,
            # C, D, E, F} (gademo.esp:140 {2,0,0,0,2,0}, the title's two
            # lines enlarged): the dot (x, y) to (A x + B y + C, D x + E y +
            # F) (INFERENCE, the form of docs/simpos/subsystems/window.md's
            # matrix), here integer scales only
            sx, sy, dx, dy, w, h = ints(a[:6])
            block = [[c.dots[(sy + j) * c.w + sx + i] if 0 <= sx + i < c.w and 0 <= sy + j < c.h
                      else 0 for i in range(w)] for j in range(h)]
            op, kx, ky = K.deref(a[6]), 1, 1
            if isinstance(op, K.Vec):
                kx, b0, c0, d0, ky, f0 = ints(op.args)
                if b0 or c0 or d0 or f0 or kx < 1 or ky < 1:
                    refuse('transfer matrix', op)
                op = 'copy'
            elif getattr(op, 'name', None) in ('copy', 'exclusive_or'):
                op = op.name
            else:
                refuse('transfer operation', op)
            for j in range(h * ky):
                for i in range(w * kx):
                    x, y, v = dx + i, dy + j, block[j // ky][i // kx]
                    if 0 <= x < c.w and 0 <= y < c.h:
                        c.dots[y * c.w + x] = v ^ c.dots[y * c.w + x] if op == 'exclusive_or' else v
            c.touch(dx, dy, dx + w * kx, dy + h * ky)
        elif name == 'copy':
            src = canvases(m).get(id(K.deref(a[0])))
            if src is None:
                refuse('copy from a window not drawn on', a[0])
            sx, sy, dx, dy, w, h = ints(a[1:7])
            if getattr(K.deref(a[7]), 'name', None) != 'copy':
                refuse('copy operation', a[7])
            block = [bytes(src.dots[(sy + j) * src.w + sx:(sy + j) * src.w + min(sx + w, src.w)])
                     for j in range(min(h, src.h - sy))]
            for j, b in enumerate(block):
                if 0 <= dy + j < c.h and 0 <= dx < c.w:
                    b = b[:c.w - dx]
                    c.dots[(dy + j) * c.w + dx:(dy + j) * c.w + dx + len(b)] = b
            c.touch(dx, dy, dx + w, dy + h)
        else:
            refuse('command', name)

    def paint(m):
        """:paint(#colour_device, W, Iw, Ih, Pairs, New, Commands, ^{X0,Y0,X1,Y1})"""
        w = K.deref(m.x[0])
        iw, ih = ints([m.x[1], m.x[2]])
        cs = canvases(m)
        c = cs.get(id(w))
        if c is None or K.deref(m.x[4]).name == 'yes':
            old, c = c, Canvas(iw, ih)
            c.black = old.black if old else getattr(K.deref(m.get_slot(w, 'background')),
                                                    'name', '') == 'black'
            c.window = w                # keeps the window alive, so its id its own
            cs[id(w)] = c
        elif (c.w, c.h) != (iw, ih):
            n = Canvas(iw, ih)
            for j in range(min(ih, c.h)):
                k = min(iw, c.w)
                n.dots[j * iw:j * iw + k] = c.dots[j * c.w:j * c.w + k]
            n.black, n.window, c = c.black, w, n
            cs[id(w)] = c
        pairs = {}
        for e in items(m.x[3]):
            n, p = items(e)
            if isinstance(p, K.Vec):
                pairs[n] = [tuple(v >> 8 for v in ints(K.deref(t).args)) for t in p.args]
        fresh, c.box = c.pairs is None, None
        c.pairs = pairs
        if fresh:                       # a new canvas shows its background
            c.touch(0, 0, c.w, c.h)
        for cmd in items(m.x[5]):
            draw(m, c, K.deref(cmd.args[0]).name, K.deref(cmd.args[1]).args)
        out = K.Vec(list(c.box or (0, 0, 0, 0)))
        return m.proceed() if m.unify(m.x[6], out) else m.fail()

    def present(m, covers=()):
        """:present(#colour_device, W, AX, AY, BX, BY, X0, Y0, X1, Y1): the
        canvas's [X0, X1) x [Y0, Y1) at the inside's top-left (AX, AY), cut
        at (BX, BY).  present/11 (seqanal, 2026-12-27): one more argument,
        the list of the frame's rectangles {X, Y, Width, Height} of windows
        in front, whose dots stay"""
        c = canvases(m)[id(K.deref(m.x[0]))]
        ax, ay, bx, by, x0, y0, x1, y1 = ints([m.x[i] for i in range(1, 9)])
        x1, y1 = min(x1, bx - ax, c.w), min(y1, by - ay, c.h)
        parts = [(x0, y0, x1, y1)]
        for v in covers:
            x, y, w, h = ints(K.deref(v).args)
            parts = [q for p in parts for q in uncovered(p, (x - ax, y - ay, x - ax + w, y - ay + h))]
        for x0, y0, x1, y1 in parts:
            if x0 >= x1 or y0 >= y1:
                continue
            d, k = windev.device(m), ink(m)
            d.aim_at(None)
            k.quiet = True
            d.run(winfb.FILL, 1, [ax + x0, ay + y0, x1 - x0, y1 - y0])
            codes = bytes(k.code(c.rgb(n)) if n in used else 0
                          for used in (set(c.dots),) for n in range(256))
            for y in range(y0, y1):
                row = c.dots[y * c.w + x0:y * c.w + x1]
                k.rows[ay + y][ax + x0:ax + x1] = row.translate(codes)
                if not any(row):
                    continue
                for i in range(0, len(row), 16):
                    part = row[i:i + 16]
                    if any(part):
                        style = sum(1 << (15 - j) for j, v in enumerate(part) if v)
                        xx = ax + x0 + i
                        d.run(winfb.LINE, 0, [xx, ay + y, xx + len(part) - 1, ay + y, 1, style])
            k.quiet = False
        return m.proceed()

    def get_save_area(m):
        """:get_save_area(#colour_device, ^Display): psi/lsirout.py PLANES"""
        return m.proceed() if m.unify(m.x[0], K.ClassRef(DEVICE)) else m.fail()

    def size(m):
        """:size(Display, _, _, ^Planes, _, _)"""
        return m.proceed() if m.unify(m.x[2], 4) else m.fail()

    models[(DEVICE, 'class', 'get_save_area', 2)] = get_save_area
    models[(DEVICE, 'class', 'size', 6)] = size
    models[(DEVICE, 'class', 'paint', 8)] = paint
    models[(DEVICE, 'class', 'present', 10)] = present
    models[(DEVICE, 'class', 'present', 11)] = lambda m: present(m, items(m.x[9]))
