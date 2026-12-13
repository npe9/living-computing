#!/usr/bin/env python3
"""font:kanji_16.font: a 16-dot JIS X 0208 font in the held f822 format.

SIMPOS's applications open `font:kanji_16.font` (MENDELS mendel_win.esp
create_kanji_font/1, KNOV kvs_win.esp, TXTSTRCT ctx_system.esp, the CSP's
csp_pe_state; `>sys>font>kanji_16.font` in cal-esp deb2.12/init.esp:314).
No held archive has the file (docs/simpos/csp_boundary.md, the search of
the 326 tar archives).  Until 2026-12-09 its name was entered for
test_11.font's file (OURS), so every kanji drew test_11's missing box.

This module builds a REAL kanji font for that name and places it:

  * the glyphs: HELD where the held 16-dot font has them, fuzclust's
    grape_16.font (IFS solver-prover/simpos/fuzclust.tar.Z; decoded
    below, grape_glyphs): JIS rows 0x21-0x28, 0x2b-0x2e and all of level
    1, 3,842 glyphs, the PSI's own 16-dot JIS font as two applications
    copied it (INFERENCE that it is the system kanji_16: psi/fonts/
    README.md); OURS-SUBSTITUTE for level 2, which that file does not
    hold: Shinonome Gothic 16 (shnmk16.bdf, public domain).  Sources,
    checksums, terms (the ICOT Free Software NO WARRANTY text) and the
    verdict on the candidates: psi/fonts/README.md and
    docs/simpos/subsystems/window.md §3.6 "kanji_16".
  * the code: a glyph's record code is its JIS X 0208 code, row byte
    high, cell byte low (0x2422 is あ, row 4 cell 2: the BDF's ENCODING
    and STARTCHAR, both JIS).  KNOWN-PLAINTEXT: SIMPOS
    strings are 16-bit JIS words (psi/espc.py jis_code; the held
    templates' symbols, asm/ptfdump.py ch), and the device draws a word
    as the record of that code (winfb jis_indexable).
  * the layout (OURS): f822 as decoded (window_environment_plan.md §1.4:
    21 header words, 8-word records (code, x, y, w, h, bias, 0, 0), one
    bitmap of `height` rows, ceil(width/16) words a row, MSB leftmost).
    A one-row strip of 7,232 16-dot glyphs would be 115,712 dots wide,
    past the header's 16-bit width word, so the bitmap is the JIS code
    chart: glyph (row r, cell c) at x = (c - 0x21) * 16, y = (r - 0x21) *
    16, 94 cells (1,504 dots) a row.  No held font has a record with
    y != 0 (all six psdpim fonts measured 2026-12-09), so the use of the
    y field is OURS; winfb.Font.bits honours it.  The missing-glyph box
    (code 0xffff, as test_11's) is an OURS 16 x 16 frame in a last band.
  * the header (OURS, by analogy with the held square-cell font
    csppestate.font, 17 x 17: words 1-3 the cell height, 13-14 the cell,
    16 the widest glyph): 16, 16, 16 / 16, 16; word 15 and every
    record's bias 2, Shinonome's FONT_DESCENT (OURS: grape_16 gives its
    16-dot glyphs bias 0 against a 24-dot line; the stand-ins do not
    apply the bias).

Use:
    python3 -I psi/kanji_font.py build SHNMK16.BDF OUT.font   (the build:
                                     grape_16 read from the held archive)
    python3 -I psi/kanji_font.py build-bdf F.BDF OUT.font     (one BDF alone)
    python3 -I psi/kanji_font.py check                         (the committed file)
    python3 -I psi/kanji_font.py show CODE                     (one glyph, '#'/'.')
The tests are psi/test_kanji_font.py.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_FILE = os.path.join(HERE, 'fonts', 'kanji_16.font')
NAME = 'kanji_16.font'
CELL = 16
COLS = 94
BIAS = 2
BOX = 0xffff
# the committed file's sha256 (psi/fonts/README.md)
SHA256 = None


def bdf_glyphs(path):
    """{JIS code: [16 row ints, MSB = the leftmost dot]} of a 16 x 16 BDF."""
    out, code, rows, in_bm = {}, None, None, False
    with open(path, 'rb') as f:
        for raw in f:
            line = raw.decode('ascii', 'replace').strip()
            if line.startswith('ENCODING '):
                code = int(line.split()[1])
            elif line.startswith('BBX '):
                w, h, _x, _y = (int(v) for v in line.split()[1:5])
                if (w, h) != (CELL, CELL):
                    raise ValueError('%s: glyph %04x is %dx%d, not 16x16' % (path, code, w, h))
            elif line == 'BITMAP':
                rows, in_bm = [], True
            elif line == 'ENDCHAR':
                if len(rows) != CELL:
                    raise ValueError('glyph %04x has %d rows' % (code, len(rows)))
                out[code] = rows
                in_bm = False
            elif in_bm:
                rows.append(int(line, 16))
    return out


def place(code):
    """(x, y) of CODE's cell in the chart bitmap."""
    hi, lo = code >> 8, code & 0xff
    return (lo - 0x21) * CELL, (hi - 0x21) * CELL


def build(glyphs):
    """The f822 bytes of GLYPHS ({JIS code: 16 rows}) plus the 0xffff box."""
    codes = sorted(c for c in glyphs if 0x21 <= c >> 8 <= 0x7e and 0x21 <= c & 0xff <= 0x7e)
    if len(codes) != len(glyphs):
        raise ValueError('a code outside JIS rows/cells 0x21-0x7e')
    bands = (max(c >> 8 for c in codes) - 0x21 + 1)
    width = COLS * CELL
    height = (bands + 1) * CELL          # + the box's band
    wpr = width // 16
    bitmap = [0] * (height * wpr)
    recs = []
    box = [0xffff] + [0x8001] * (CELL - 2) + [0xffff]
    for code, rows, (x, y) in ([(c, glyphs[c], place(c)) for c in codes]
                               + [(BOX, box, (0, bands * CELL))]):
        for j, r in enumerate(rows):
            bitmap[(y + j) * wpr + x // 16] = r     # 16-aligned: one word
        recs += [code, x, y, CELL, CELL, BIAS, 0, 0]
    n = len(codes) + 1
    head = [0xf822, CELL, CELL, CELL, n, width, height] + [0] * 6 + \
        [CELL, CELL, BIAS, CELL] + [0] * 4
    words = head + recs + bitmap
    return struct.pack('>%dH' % len(words), *words)


# The held 16-dot kanji: fuzclust's grape_16.font (IFS, solver-prover/
# simpos/fuzclust.tar.Z, member fuzclust/install/grape_16.font; ICOT Free
# Software).  Its 32-bit .font layout (gap G9), decoded 2026-12-09
# (MEASURED: every glyph read clean, 亜 A あ ア at their codes):
#   16 header words of 32 bits: w0 the tall strip's rows (24), w3 strip
#   A's width in dots (10,925), w6 strip B's (53,072), w8 strip C's
#   (54,208), w9 strip B's rows (16), w10 strip C's (24);
#   then 8-word records (code, x, y, w, h, bias, 0, 0), codes ascending;
#   then the strips one after another, A, B, C: each `rows` rows of
#   ceil(width / 16) 16-bit words, MSB leftmost; a record's x counts
#   across the strips (A from 0, B from w3, C from w3 + w6).
# Held: JIS rows 0x21-0x28 and 0x2b-0x2e and all of level 1 (0x3021-
# 0x4f53) at 16 x 16, besides 8 x 16 single-byte glyphs; strip C (level 2)
# is cut short in the file (mostly zero), so level 2 is not held.
FUZCLUST = os.path.join(HERE, '..', 'docs', 'nonlocal', 'ifs', 'solver-prover', 'simpos',
                        'fuzclust.tar.Z')
GRAPE_MEMBER = 'fuzclust/install/grape_16.font'


def grape_bytes(tar_path=FUZCLUST):
    """grape_16.font's bytes, read in memory from the held archive."""
    import io
    import subprocess
    import tarfile
    raw = subprocess.run(['gzip', '-dc', tar_path], stdout=subprocess.PIPE, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
        return tf.extractfile(GRAPE_MEMBER).read()


def grape_glyphs(data):
    """{JIS code: 16 rows} of the 16 x 16 (or narrower, 16 high) glyphs of
    a held 32-bit .font at JIS rows/cells 0x21-0x7e, each row left-aligned
    in 16 dots; a glyph whose strip is cut short is left out."""
    w = struct.unpack('>%dI' % (len(data) // 4), data)
    recs, i, last = {}, 16, -1
    while w[i] <= 0xffff and w[i] > last:
        recs[w[i]] = w[i:i + 8]
        last = w[i]
        i += 8
    off, strips = i * 4, []
    for xs, wid, h in ((0, w[3], w[0]), (w[3], w[6], w[9]), (w[3] + w[6], w[8], w[10])):
        stride = (wid + 15) // 16 * 2
        strips.append((xs, wid, h, off, stride))
        off += h * stride
    out = {}
    for code, (_c, x, y, gw, gh, _b, _z0, _z1) in recs.items():
        if not (0x21 <= code >> 8 <= 0x7e and 0x21 <= code & 0xff <= 0x7e) or gh != CELL or gw > CELL:
            continue
        for xs, wid, h, o, st in strips:
            if xs <= x < xs + wid:
                if o + (y + gh) * st > len(data):
                    break
                rows = []
                for j in range(gh):
                    base = (o + (y + j) * st) * 8 + (x - xs)
                    v = 0
                    for k in range(gw):
                        bit = base + k
                        v = (v << 1) | (data[bit >> 3] >> (7 - (bit & 7))) & 1
                    rows.append(v << (CELL - gw))
                out[code] = rows
                break
    return out


def merged_glyphs(held, filler):
    """HELD's glyphs, and FILLER's for every code HELD lacks (level 2)."""
    out = dict(filler)
    out.update(held)
    return out


def font_bytes():
    with open(FONT_FILE, 'rb') as f:
        return f.read()


_FONT = None


def font():
    """The committed kanji_16.font, decoded (winfb.Font)."""
    global _FONT
    if _FONT is None:
        import winfb
        _FONT = winfb.Font(font_bytes())
        _FONT.name = NAME           # for winfb's missing-glyph counter
    return _FONT


def install(m):
    """Place kanji_16.font in machine M's >sys>font (the directory of the
    held psdpim fonts, psi/simpos_fs.py FONT) as a binary file of its own,
    version 1, as mount places the held fonts; its bytes are entered in
    simpos_fs.PLACED (the files a run places that no archive holds), which
    simpos_fs.raw_of, and so the display device's load_font/5, reads after
    the held ones (the held population, _RAW, is left as it is).  OURS
    placement: the PSI's own >sys>font held the system fonts (cal-esp
    deb2.12/init.esp:314-318 names >sys>font>kanji_16.font); the file in
    it is our substitute (the module docstring)."""
    import kl0 as K
    import simpos_fs as FS
    data = font_bytes()
    path = FS.FONT + '>' + NAME
    FS.PLACED[path] = data
    d = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for part in FS.FONT.strip('>').split('>'):
        d = dict(_entries(m, d))[part]
    if NAME in dict(_entries(m, d)):
        return dict(_entries(m, d))[NAME]
    f = K.make_instance(m, 'simpos##binary_file')
    m.set_slot(f, 'name', K.Str(NAME))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(data))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, 1)))
    m.set_slot(f, 'directory', d)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(NAME), f]), m.get_slot(d, 'entries')))
    return f


def _entries(m, d):
    import kl0 as K
    t, out = K.deref(m.get_slot(d, 'entries')), []
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        out.append((K.deref(e.args[0]).text, K.deref(e.args[1])))
        t = K.deref(t.args[1])
    return out


def char(code):
    """The Unicode character of JIS code CODE (Python's euc_jp codec: a
    JIS X 0208 code is its EUC-JP bytes less 0x80 each), '?' if none."""
    try:
        return bytes([(code >> 8) | 0x80, (code & 0xff) | 0x80]).decode('euc_jp')
    except UnicodeDecodeError:
        return '?'


def read_text(rows, x, y, n, f=None):
    """The N 16-dot cells from (X, Y) of a frame's ROWS (winfb rows, one
    int a row, dot x is bit W-1-x) read back as text by matching each
    cell's dots against kanji_16's glyphs: ' ' a blank cell, '?' a cell
    no glyph matches.  So a test proves the frame's dots, not a shadow
    (as windev.read_cells does for test_11)."""
    import winfb
    f = f or font()
    table = {}
    for code in sorted(f.records):
        gx, gy, gw, gh, _ = f.records[code]
        v = 0
        for j in range(gh):
            v = (v << gw) | f.bits(gx, gy, gw, j)
        table.setdefault(v, code)
    out = ''
    for c in range(n):
        px = x + c * CELL
        v = 0
        for j in range(CELL):
            v = (v << CELL) | ((rows[y + j] >> (winfb.W - px - CELL)) & 0xffff)
        code = table.get(v)
        out += ' ' if v == 0 or code == 0x2121 else ('?' if code is None else char(code))
    return out


def show(f, code):
    gx, gy, gw, gh, _ = f.records[code]
    return '\n'.join(''.join('#' if f.bits(gx, gy, gw, j) >> (gw - 1 - i) & 1 else '.'
                             for i in range(gw)) for j in range(gh))


def main(argv):
    sys.path.insert(0, HERE)
    if len(argv) == 3 and argv[0] == 'build':
        # the committed file: the held grape_16 glyphs, Shinonome's for
        # the codes they lack (ARGV[1] the shnmk16.bdf)
        held = grape_glyphs(grape_bytes())
        data = build(merged_glyphs(held, bdf_glyphs(argv[1])))
        print('held glyphs', len(held))
        with open(argv[2], 'wb') as f:
            f.write(data)
        print(argv[2], len(data), hashlib.sha256(data).hexdigest())
        return 0
    if len(argv) == 3 and argv[0] == 'build-bdf':
        data = build(bdf_glyphs(argv[1]))
        with open(argv[2], 'wb') as f:
            f.write(data)
        print(argv[2], len(data), hashlib.sha256(data).hexdigest())
        return 0
    if argv == ['check']:
        data = font_bytes()
        print(FONT_FILE, len(data), hashlib.sha256(data).hexdigest(), len(font().records), 'records')
        return 0
    if len(argv) == 2 and argv[0] == 'show':
        print(show(font(), int(argv[1], 16)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
