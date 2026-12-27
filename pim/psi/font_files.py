#!/usr/bin/env python3
"""Font files for the PSI font editor (REC-S19, psi/readme/font_editor.md).
OURS code; each rule labelled.

Two formats:

1. f822, the `.font` file SIMPOS loads (`:create(#font, Name, F)`,
   psi/standin/font.esp; psi/winfb.py Font; docs/simpos/
   window_environment_plan.md §1.4).  MEASURED on the six held psdpim
   FONT.DIR fonts: 21 header words, one 8-word record a glyph (code, x, y,
   width, height, bias, 0, 0), one bitmap strip, ceil(width/16) words a
   row, MSB leftmost, rows padded on the right.  The re-encoding rule
   (DERIVED, checked on all six held fonts, psi/test_font_editor.py
   Codec): records in code order, x the sum of the widths before, y 0,
   the strip as wide as the widths' sum and as high as the tallest glyph,
   each glyph from the strip's top row, padding 0; header word 4 the
   glyph count, 5 the strip width, 6 its height.  Header words 1-3 and
   7-20 differ between the held fonts (test_11: 20, 14, 14 and a default
   record in 13-16; test_10: 18, 14, 11 and zeros) and are not decoded:
   a font read from a file carries them through unchanged (`extra`); a
   font made new takes 1-3 = the line height, the highest point, the
   tallest glyph, and 7-20 zero (OURS, by analogy with test_10).

2. The 1985 pair TM-115 describes (PDF p13-14 §2.5 as_font_file, p19-22
   §2.7 edited_font, p69-70 put_one_line; TM-112 PDF p12 §3.5), in
   >sys>user>font (TM-112 PDF p8 §2.2; TM-115 p13):
     <name>hd.bin  the head, 5 double bytes: line_height, base,
                   number_of_char, raster_width, total_height; then
                   6 double bytes a character: code, font_x, font_y,
                   width, height, bias  (RECONSTRUCTED-FROM-MANUAL);
     <name>pat.bin the patterns one after another, top to bottom; a
                   pattern starts at raster_width * font_y and is
                   raster_width * height double bytes; every row
                   raster_width words, padded with white on the LEFT
                   (TM-115 p69-70), MSB = the leftmost dot
                   (RECONSTRUCTED-FROM-MANUAL);
     fonts.bin     the names of the fonts made: word 0 the file length
                   in double bytes (the names' characters + one
                   separator each + 1), then each name followed by the
                   delete code (TM-115 p95-97, RECONSTRUCTED-FROM-MANUAL).
   INFERENCE: the order of the characters is code order (TM-115 keeps a
   code_list; its order is not printed); font_x = 16 * raster_width -
   width (the pattern's first dot in the left-padded row; "absolute
   position", TM-115 p19); base = the highest point above the base line
   and line_height = Max_height + Max_height / E + 1 with E = 3 (TM-115
   p19's formula; the editor's espacement value is not printed, OURS);
   the delete code is 0x007f (ASCII DEL, INFERENCE); a name's characters
   are the PSI's JIS codes (KNOWN-PLAINTEXT: SIMPOS strings are JIS
   words, psi/kanji_font.py).
"""
import struct

E_SPACING = 3           # OURS (module doc): the espacement E
DELETE = 0x007f         # INFERENCE (module doc)


class Glyph:
    """One character: CODE, W x H dots, BIAS, ROWS (H ints, W bits each,
    MSB = the leftmost dot)."""

    def __init__(self, code, w, h, bias, rows):
        self.code, self.w, self.h, self.bias = code, w, h, bias
        self.rows = list(rows)
        assert len(self.rows) == h, (code, h, len(self.rows))

    def dots(self):
        """the black dots as {(x, y)}"""
        return {(x, y) for y, r in enumerate(self.rows) for x in range(self.w)
                if r >> (self.w - 1 - x) & 1}

    @classmethod
    def from_dots(cls, code, w, h, bias, dots):
        rows = [0] * h
        for x, y in dots:
            if 0 <= x < w and 0 <= y < h:
                rows[y] |= 1 << (w - 1 - x)
        return cls(code, w, h, bias, rows)

    def key(self):
        return (self.code, self.w, self.h, self.bias, tuple(self.rows))

    def __eq__(self, other):
        return isinstance(other, Glyph) and self.key() == other.key()

    def __repr__(self):
        return 'Glyph(%#06x, %dx%d, bias %d)' % (self.code, self.w, self.h, self.bias)


class Font:
    """NAME, GLYPHS {code: Glyph}, EXTRA (f822 header words 1-3 and 7-20
    carried from a file, or None)."""

    def __init__(self, name, glyphs=None, extra=None):
        self.name = name
        self.glyphs = dict(glyphs or {})
        self.extra = extra

    def codes(self):
        return sorted(self.glyphs)

    def highest_lowest(self):
        hi = max((g.h - g.bias for g in self.glyphs.values()), default=0)
        lo = max((g.bias for g in self.glyphs.values()), default=0)
        return hi, lo

    def line_height(self):
        hi, lo = self.highest_lowest()
        mh = hi + lo
        return mh + mh // E_SPACING + 1


# ------------------------------------------------------------------- f822

def decode_f822(data, name=''):
    w = struct.unpack('>%dH' % (len(data) // 2), data)
    if len(data) % 2 or w[0] != 0xf822:
        raise ValueError('not an f822 font')
    n, bits, height = w[4], w[5], w[6]
    wpr = (bits + 15) // 16
    base = 21 + 8 * n
    if len(w) != base + height * wpr:
        raise ValueError('f822 length identity fails')
    strip = []
    for j in range(height):
        v = 0
        for k in range(wpr):
            v = (v << 16) | w[base + j * wpr + k]
        strip.append(v)
    nb = wpr * 16
    glyphs = {}
    for i in range(n):
        code, x, y, gw, gh, bias = w[21 + 8 * i:27 + 8 * i]
        rows = [(strip[y + r] >> (nb - x - gw)) & ((1 << gw) - 1) for r in range(gh)]
        glyphs[code] = Glyph(code, gw, gh, bias, rows)
    extra = (list(w[1:4]), list(w[7:21]))
    return Font(name, glyphs, extra)


def encode_f822(font):
    codes = font.codes()
    gs = [font.glyphs[c] for c in codes]
    bits = sum(g.w for g in gs)
    height = max((g.h for g in gs), default=0)
    wpr = (bits + 15) // 16
    nb = wpr * 16
    if font.extra is not None:
        w13, w720 = font.extra
    else:
        hi, _lo = font.highest_lowest()
        w13, w720 = [font.line_height(), hi, height], [0] * 14
    head = [0xf822] + list(w13) + [len(gs), bits, height] + list(w720)
    recs, x = [], 0
    strip = [0] * height
    for g in gs:
        recs += [g.code, x, 0, g.w, g.h, g.bias, 0, 0]
        for r in range(g.h):
            strip[r] |= g.rows[r] << (nb - x - g.w)
        x += g.w
    words = head + recs
    for v in strip:
        words += [(v >> (16 * (wpr - 1 - k))) & 0xffff for k in range(wpr)]
    if any(not 0 <= v < 65536 for v in words):
        raise ValueError('f822: a word out of range (font too wide?)')
    return struct.pack('>%dH' % len(words), *words)


def decode_f32(data, name=''):
    """The font files of the PIMOS applications celplace (title, arrow and
    GRID36io.font; examds's and gog-kl1's are of the same family, not read
    here): f822's layout without its first word and with the head in 32-bit
    words (MEASURED on the three, 2026-12-27; the length identity holds on
    each): line height, highest point, count, strip width, strip height, a
    default record in 8-15; from word 16 one 8-word record a glyph (code, x,
    y, width, height, bias, 0, 0); then the strip, ceil(width/16) 16-bit
    words a row.  (Whether PIMOS or SIMPOS loaded this form is UNKNOWN; the
    program names the file to SIMPOS's `:create(#font, Name, F)`.)"""
    n = len(data) // 4
    w = struct.unpack('>%dI' % n, data[:4 * n])
    if len(data) % 4 or n < 16 or w[0] >> 16:
        raise ValueError('not a 32-bit-head font')
    count, bits, height = w[2:5]
    wpr, base = (bits + 15) // 16, 4 * (16 + 8 * count)
    if len(data) - base not in (2 * wpr * height, 2 * wpr * height + 2):
        raise ValueError('32-bit-head font: length identity fails')
    strip = [int.from_bytes(data[base + 2 * wpr * j:base + 2 * wpr * (j + 1)], 'big') for j in range(height)]
    glyphs = {}
    for i in range(count):
        code, x, y, gw, gh, bias = w[16 + 8 * i:22 + 8 * i]
        rows = [(strip[y + r] >> (16 * wpr - x - gw)) & ((1 << gw) - 1) for r in range(gh)]
        glyphs[code] = Glyph(code, gw, gh, bias, rows)
    return Font(name, glyphs)


# ------------------------------------------------- the 1985 pair (TM-115)

def encode_pair(font):
    """-> (head words, pattern words) of <name>hd.bin, <name>pat.bin"""
    codes = font.codes()
    gs = [font.glyphs[c] for c in codes]
    maxw = max((g.w for g in gs), default=0)
    rw = (maxw + 15) // 16
    hi, _lo = font.highest_lowest()
    total = sum(g.h for g in gs)
    head = [font.line_height(), hi, len(gs), rw, total]
    body, pat, y = [], [], 0
    for g in gs:
        body += [g.code, 16 * rw - g.w, y, g.w, g.h, g.bias]
        for r in g.rows:        # left-padded: the row's value as it is
            pat += [(r >> (16 * (rw - 1 - k))) & 0xffff for k in range(rw)]
        y += g.h
    return head + body, pat


def decode_pair(head, pat, name=''):
    if len(head) < 5:
        raise ValueError('hd.bin: no head')
    _lh, _base, n, rw, total = head[:5]
    if len(head) != 5 + 6 * n or len(pat) != rw * total:
        raise ValueError('hd.bin / pat.bin: sizes disagree')
    glyphs = {}
    for i in range(n):
        code, _fx, fy, gw, gh, bias = head[5 + 6 * i:11 + 6 * i]
        rows = []
        for r in range(gh):
            v = 0
            for k in range(rw):
                v = (v << 16) | pat[(fy + r) * rw + k]
            rows.append(v & ((1 << gw) - 1))
        glyphs[code] = Glyph(code, gw, gh, bias, rows)
    return Font(name, glyphs)


def encode_names(names):
    """fonts.bin's words (TM-115 p95-97)"""
    body = []
    for nm in names:
        body += [jis(c) for c in nm] + [DELETE]
    return [len(body) + 1] + body


def decode_names(words):
    if not words:
        return []
    out, cur = [], []
    for c in words[1:words[0]]:
        if c == DELETE:
            out.append(''.join(unjis(x) for x in cur))
            cur = []
        else:
            cur.append(c)
    return out


def jis(ch):
    """an ASCII letter, digit or `_` as the PSI's full-width JIS code
    (KNOWN-PLAINTEXT, psi/espc.py jis_code)"""
    import espc
    return espc.jis_code(ch)


def unjis(c):
    import ptfdump as P
    return P.ch(c)


def words_bytes(words):
    return struct.pack('>%dH' % len(words), *words)


def bytes_words(data):
    return list(struct.unpack('>%dH' % (len(data) // 2), data))
