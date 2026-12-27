"""psi/winfb.py's Frame and psi/windev.py's selectors on the engine (OURS;
README.md "The boundary").

The dots, the save memory, the surfaces and the eight commands are
src/raster.rs's; src/draw.rs keeps them in a `Raster`, held by each
winfb.Frame as `_r`, and runs windev.py's selectors on it from the
machine's registers.  This file puts both in place and shows a Raster as
the attributes winfb.Frame has.  winfb.py and windev.py are not changed and
stay the reference: a command the engine leaves (an operand out of range, a
code a font lacks) is run by their own code, on the same dots."""
import array
import struct
import zlib


class Rows:
    """Frame.rows, the frame's 1,024 rows as integers: a list to read and
    to assign to, over the Raster's dots"""
    __slots__ = ('r',)
    __hash__ = None

    def __init__(self, r):
        self.r = r

    def __len__(self):
        return 1024

    def __iter__(self):
        return iter(self.r.rows())

    def __getitem__(self, y):
        if isinstance(y, slice):
            return self.r.rows()[y]
        return self.r.row(y + 1024 if y < 0 else y)

    def __setitem__(self, y, v):
        if isinstance(y, slice):
            rows = self.r.rows()
            rows[y] = v
            put_rows(self.r, rows)
        else:
            self.r.set_row(y + 1024 if y < 0 else y, v)

    def __eq__(self, o):
        if isinstance(o, Rows):
            return self.r.same(o.r)
        return self.r.rows() == o if isinstance(o, list) else NotImplemented

    def __add__(self, o):
        return self.r.rows() + list(o)

    def __radd__(self, o):
        return o + self.r.rows()

    def __repr__(self):
        return repr(self.r.rows())


def put_rows(r, rows):
    if len(rows) != 1024:
        raise ValueError('ref/psinative: a frame has 1,024 rows, not %d' % len(rows))
    for y, v in enumerate(rows):
        r.set_row(y, v)


TRACE = [None]


def trace(N, f):
    """F(raster, op, operands, status) called after every command of every
    frame, `end` as 255 (lockstep.py)"""
    TRACE[0] = f
    N.draw_trace(f)


def start(N):
    """the screen of a session (psinative.install)"""
    import loading
    import windev
    import winfb
    if loading.ported(N, 'winfb.py', 'windev.py'):
        install(N, winfb)
        install_device(N, winfb, windev)


def install(N, FB):
    """the engine module N's Raster under FB (the winfb module)'s Frame"""
    F = FB.Frame
    slow = {n: F.__dict__[n] for n in ('command', 'fill', 'line', 'glyph', 'copy', 'save_area', 'restore', 'target',
                                       'read')}

    G, own_font = FB.Font, FB.Font.__init__

    def font(self, data):
        got = N.font(data)
        if got is None:
            own_font(self, data)
        else:
            (self.words, self.n, self.strip_bits, self.height, self.wpr, self.base, self.records, self.rows) = got
    G.__init__ = font

    def __init__(self, font=None, save_words=FB.SAVE_WORDS):
        self._r = N.Raster(array.array('H', bytes(2 * save_words)))
        self.font = font
        if font is not None:
            self._r.fonts = {0: font}

    def command(self, op, a):
        st = self._r.command(op, a)
        if st is None:
            st = slow['command'](self, op, a)
            if TRACE[0]:
                TRACE[0](self._r, op, list(a), 255 if st is None else st)
        return st

    def direct(name, prim, rop):
        own = slow[name]

        def f(self, *a):
            # winfb.py's argument order; the raster op, where there is one, last
            st = self._r.draw(prim << 4 | a[-1], *a[:-1]) if not rop or a and a[-1] in (0, 1, 2, 3, 4) else None
            return own(self, *a) if st is None else st

        def g(self, *a):
            st = self._r.draw(prim << 4, *a)
            return own(self, *a) if st is None else st
        return f if rop else g
    F.__init__, F.command = __init__, command
    for name, prim, n in (('fill', FB.FILL, 5), ('line', FB.LINE, 7), ('glyph', FB.GLYPH, 5), ('copy', FB.COPY, 7),
                          ('restore', FB.RESTORE, 2), ('save_area', FB.SAVE, 0), ('read', FB.READ, 0),
                          ('target', FB.TARGET, 0)):
        setattr(F, name, counted(direct(name, prim, bool(n)), slow[name]))
    F.pbm = lambda self: self._r.pbm()
    F.count = lambda self: self._r.dots()

    def of(name):
        def get(self):
            return getattr(self._r, name)

        def put(self, v):
            setattr(self._r, name, v)
        return property(get, put)
    for name in ('dst', 'src', 'status', 'reads', 'dumps', 'fonts', 'slots', 'save'):
        setattr(F, name, of(name))
    F.rows = property(lambda self: Rows(self._r), lambda self, v: put_rows(self._r, v))


def counted(f, own):
    """F for as many positional arguments as winfb.py's method OWN takes;
    any other call is OWN's to answer or refuse"""
    n = own.__code__.co_argcount - 1

    def g(self, *a, **k):
        return own(self, *a, **k) if k or len(a) != n else f(self, *a)
    g.__name__, g.__doc__ = own.__name__, own.__doc__
    return g


def install_device(N, FB, WD):
    """windev.py (WD)'s selectors on the engine, once WD.install has made
    them, and its PNG of a frame"""
    own_install, own_png = WD.install, WD.png_bytes

    def install(models, K):
        own_install(models, K)
        for key, f in list(models.items()):
            if key[0] == 'simpos##bitmap_display':
                models[key] = N.draw_model('%s/%d' % (key[2], key[3]), f) or f

    def png_bytes(frame, height=None):
        r = getattr(frame, '_r', None)
        if r is None or height is not None and not 0 <= height <= FB.H:
            return own_png(frame, height)
        h = FB.H if height is None else height

        def chunk(kind, data):
            return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', FB.W, h, 1, 0, 0, 0, 0)) +
                chunk(b'IDAT', zlib.compress(r.png(h), 9)) + chunk(b'IEND', b''))
    WD.install, WD.png_bytes = install, png_bytes
    N.draw_classes(WD.Device, FB.Frame)
