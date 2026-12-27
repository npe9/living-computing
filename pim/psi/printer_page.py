#!/usr/bin/env python3
"""The printer as a host-side device (OURS, 2026-12-27): what a job of
SIMPOS's printer system (psi/printing.py, spooler.py) looks like on paper,
page by page, as PNG files.  psi/readme/spooler.md "The page".

    python3 -I psi/printer_page.py FILE... --png DIR
        FILE: a printed file as psi/simpos_disk.py keeps it on the host
        (>sys>printer>NAME, 16-bit words, big end first)

A JOB is a list of 16-bit codes: SIMPOS text, 10 a line's end, 12 a new
page, and the printer's settings, each `ESC LETTER VALUE ;` in SIMPOS's own
letters and digits (the encoding OURS; the settings are the held programs'
sends to `printer`):
    F an; F kanji;   set_font/2 (`an` until one is set, INFERENCE: COGITO
                     and KWIC, printing kanji, both set it)
    L N;             set_left_margin/2
    P N;             set_line_pitch/2
    U1; U0;          put_string_with_underline/2, around its string
    I WxH;           a picture (a hardcopy), on a page of its own: the dots
                     follow, 16 a code, each row begun with a new code

THE PAPER, DERIVED from the held programs' arithmetic:
  - 66 lines a page, and 135 columns of font `an`, 90 of `kanji`: KWIC
    (kwic-esp src/outDev.esp:223-234, `66 - top - bottom`, `135 - right -
    left`, `90 - ...`), every character of `kanji` one column whatever it
    is (:261-263 counts string elements).  135 and 90 columns are one width
    if an `an` character is 1/10 inch and a `kanji` one 3/20 inch, 13.5
    inches; 66 lines are 11 inches at 6 lines an inch (INFERENCE: the
    usual continuous paper; the sizes in inches are nowhere printed).
  - line pitch: COGITO (sum src/you_edit.v32:1390-1405) prints at 300 and
    puts 150 back, so 150 is the one the others use: 1/6 inch, and 300
    twice that (INFERENCE).
  - left margin: in columns of 1/10 inch (INFERENCE: COGITO's 60 puts its
    47-character lines, 7.05 inches, on the paper's right half).
OURS: 120 dots an inch, so that a 16-dot glyph is drawn as it is and a dot
of the screen is a dot of the page; a line too long goes on on the next.
The printer's own fonts are not held.  `kanji` is drawn with
psi/fonts/kanji_16.font (HELD level 1 and symbols, OURS-SUBSTITUTE level 2;
fonts/README.md), `an` with the window's default font and its ladder
(test_11, then M+ kanji_11, then kanji_16 scaled: psi/windev.py), whose
11 dots fit the 12 of 1/10 inch.
"""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))

ESC, LF, FF = 27, 10, 12
DPI = 120
W, H = 27 * DPI // 2, 11 * DPI                  # 1,620 x 1,320 dots
CELL = {'an': DPI // 10, 'kanji': 3 * DPI // 20}    # 12, 18 dots
COLUMN = DPI // 10                              # the left margin's unit
PITCH = 150                                     # 1/6 inch, 20 dots


def pitch_dots(n):
    return max(1, n * DPI // 900)


# ------------------------------------------------------------ codes
def jis(s):
    """ASCII S (settings) as SIMPOS codes"""
    return [0x2121 if c == ' ' else 10 if c == '\n' else 0x2300 | ord(c) for c in s]


def ascii_of(codes):
    return ''.join(chr(c & 0xff) if c >> 8 == 0x23 else '\n' if c == LF else ' ' for c in codes)


def setting(letter, value=''):
    return [ESC] + jis('%s%s' % (letter, value)) + [0x2128]        # 0x2128 `;`


def picture(w, h, rows):
    """the codes of a picture of W x H dots, ROWS ints (the leftmost dot
    highest): `ESC I WxH ;`, then ceil(W/16) codes a row"""
    n = (w + 15) // 16
    out = setting('I', '%dx%d' % (w, h))
    for r in rows:
        r <<= 16 * n - w
        out += [r >> 16 * k & 0xffff for k in range(n - 1, -1, -1)]
    return out


def tokens(codes):
    """yields (kind, codes, value): `text`, `lf`, `ff`, `set` (value the
    letter and what follows) and `picture` (value (w, h, rows)), in order"""
    i, n = 0, len(codes)
    while i < n:
        c = codes[i]
        if c == ESC:
            j = i + 1
            while j < n and codes[j] != 0x2128:
                j += 1
            value = ascii_of(codes[i + 1:j])
            if j == n or not value:
                raise ValueError('a printer setting not ended: %r' % (codes[i:i + 8],))
            j += 1
            if value[0] != 'I':
                yield 'set', codes[i:j], value
            else:
                w, h = map(int, value[1:].split('x'))
                pitch = (w + 15) // 16
                rows = []
                for y in range(h):
                    r = 0
                    for v in codes[j:j + pitch]:
                        r = r << 16 | v
                    rows.append(r >> 16 * pitch - w)
                    j += pitch
                yield 'picture', codes[i:j], (w, h, rows)
            i = j
        elif c in (LF, FF):
            yield ('lf' if c == LF else 'ff'), [c], None
            i += 1
        else:
            j = i
            while j < n and codes[j] not in (ESC, LF, FF):
                j += 1
            yield 'text', codes[i:j], None
            i = j


class Page:
    def __init__(self):
        self.codes = []         # what of the job is on it
        self.runs = []          # (x, y, font, underlined, codes)
        self.picture = None     # (w, h, [row int])
        self.drawn = False


def pages(codes):
    """the job CODES laid out: [Page].  The settings hold from page to page;
    a last page nothing is on is none."""
    out = [Page()]
    st = dict(F='an', L=0, P=PITCH, U=0)
    x = y = 0
    full = False                # the page holds a picture

    def new():
        nonlocal x, y
        out.append(Page())
        x, y = 0, 0

    def line():
        nonlocal x, y
        x, y = 0, y + pitch_dots(st['P'])
        if y + pitch_dots(PITCH) > H:
            new()
    for kind, cs, value in tokens(list(codes)):
        if kind == 'picture':           # on a page of its own
            if out[-1].drawn:
                new()
            out[-1].codes += cs
            out[-1].picture, out[-1].drawn = value, True
            full = True
            continue
        if full and kind in ('text', 'lf'):
            new()
        if kind in ('text', 'lf', 'ff'):
            full = False
        if kind == 'set':
            k, v = value[0], value[1:]
            if k not in st or k == 'F' and v not in CELL:
                raise ValueError('no printer setting %r' % value)
            st[k] = v if k == 'F' else int(v)
            out[-1].codes += cs
        elif kind == 'lf':
            p = out[-1]
            p.codes += cs
            p.drawn = True
            line()
        elif kind == 'ff':
            out[-1].codes += cs
            out[-1].drawn = True
            new()
        else:
            cell = CELL[st['F']]
            while cs:
                left = st['L'] * COLUMN
                room = (W - left - x) // cell
                if room < 1:
                    if x == 0:
                        raise ValueError('a left margin of %d leaves no room' % st['L'])
                    line()
                    continue
                part, cs = cs[:room], cs[room:]
                out[-1].runs.append((left + x, y, st['F'], st['U'], part))
                out[-1].codes += part
                out[-1].drawn = True
                x += len(part) * cell
    if len(out) > 1 and not out[-1].drawn:
        last = out.pop()
        out[-1].codes += last.codes
    return out


# ------------------------------------------------------------ the dots
_FONTS = {}


def fonts(name):
    """the fonts NAME is drawn with, the first that holds a code"""
    if not _FONTS:
        for d in (HERE, os.path.join(HERE, '..', 'asm')):
            if d not in sys.path:
                sys.path.insert(0, d)
        import windev
        import winfb

        def of(n):
            with open(os.path.join(HERE, 'fonts', n), 'rb') as fh:
                return winfb.Font(fh.read())
        _FONTS['kanji'] = [of('kanji_16.font')]
        _FONTS['an'] = [winfb.test_11(), of('kanji_11.font'), windev.scaled_font()]
    return _FONTS[name]


def glyph(code, name):
    """(w, h, rows) of CODE in the printer font NAME.  A code no font holds
    is refused: nothing is drawn as a box"""
    for f in fonts(name):
        if code in f.records and code != 0xffff:
            x, y, w, h, _bias = f.records[code]
            return w, h, [f.bits(x, y, w, j) for j in range(h)]
    raise ValueError('the printer has no glyph for %04x' % code)


def raster(page):
    """PAGE's rows of dots, each an int of W bits, the leftmost highest"""
    rows = [0] * H
    if page.picture:
        w, h, pic = page.picture
        for j, r in enumerate(pic[:H]):         # a wider or longer one is cut
            rows[j] = r << (W - w) if w <= W else r >> (w - W)
    for x, y, name, under, codes in page.runs:
        cell = CELL[name]
        for i, c in enumerate(codes):
            if c in (0x2121, 9, 32):
                continue
            w, h, bits = glyph(c, name)
            gx = x + i * cell + max(0, (cell - w) // 2)
            for j, b in enumerate(bits):
                rows[y + j] |= b << (W - gx - w)
        if under:
            n = len(codes) * cell
            rows[y + 17] |= ((1 << n) - 1) << (W - x - n)
    return rows


def png(rows, w=W):
    nb = (w + 7) // 8
    pad = nb * 8 - w
    full = (1 << w) - 1
    raw = b''.join(b'\0' + ((full ^ r) << pad).to_bytes(nb, 'big') for r in rows)

    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data +
                struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, len(rows), 1, 0, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def write(codes, out, name):
    """the pages of the printed file CODES as OUT/NAME.pN.png; -> the paths"""
    os.makedirs(out, exist_ok=True)
    paths = []
    for i, p in enumerate(pages(codes)):
        paths.append(os.path.join(out, '%s.p%d.png' % (name, i + 1)))
        with open(paths[-1], 'wb') as fh:
            fh.write(png(raster(p)))
    return paths


def main(argv):
    if '--png' not in argv or argv.index('--png') + 1 >= len(argv):
        sys.exit(__doc__)
    k = argv.index('--png')
    for path in argv[:k] + argv[k + 2:]:
        with open(path, 'rb') as fh:
            raw = fh.read()
        codes = list(struct.unpack('>%dH' % (len(raw) // 2), raw[:len(raw) // 2 * 2]))
        print('\n'.join(write(codes, argv[k + 1], os.path.basename(path))))


if __name__ == '__main__':
    main(sys.argv[1:])
