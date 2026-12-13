#!/usr/bin/env python3
"""kanji_11.font: the default font's kanji partner (the font sweep,
2026-12-12, OURS file; glyphs OURS-SUBSTITUTE).

The device's default font is test_11.font (HELD, psdpim FONT.DIR; the OURS
stand-in for SIMPOS's default font_13, which no archive holds: psi/
windev.py).  test_11 holds JIS rows 0x21 and 0x23 only (128 records), so
every kana, kanji and most symbols a stand-in draws in the default font
were test_11's missing-glyph box.  agent_rules.md "Fonts: greatest
fidelity, no boxes" (owner, 2026-12-12) makes that a defect.  This font
is the default font's partner: psi/windev.py draws a code test_11 lacks
from it, as its own font id in the stream (so the stream says which font
drew each glyph), at test_11's cell: 11 x 14, bias 3.

The source, by the rule's order (psi/fonts/README.md "kanji_11.font"):
  1. the font the program names at its own size: test_11 (no kana or
     kanji) or font_13 (not held);
  2. a held ICOT font holding the glyph: grape_16 (kanji_16.font's held
     glyphs) is 16 x 16, so it would be scaled to 11; a 16 -> 11 scaling
     loses strokes (MEASURED 2026-12-12 on 選 and 識: rows and columns
     merge, the glyphs are not readable), so it is passed over; no held
     ICOT font of 10-12 dots has kana or kanji (the 38 font files of the
     held archives, read 2026-12-12: the README's table);
  3. a free JIS bitmap font of the same size: M+ BITMAP FONTS
     mplus_j12r.bdf (2.2.4, COZ; free licence, terms in the README): a
     12 x 13 cell whose kanji are 11 dots wide (column 11 inked in 37 of
     6,963 glyphs: box-drawing rules, ￣ ＿ ―, Щ and 11 kanji) and 12 high,
     the size of test_11's 11 x 11 box.  Used here, each glyph cut to 11
     columns (column 11 dropped: OURS) and set with its BDF baseline on
     test_11's (the BDF's 11 rows above the baseline at the cell's rows
     0-10, as test_11's capitals; its 2 below at rows 11-12).

Layout (OURS, as kanji_16.font): f822, the JIS code chart, glyph (row r,
cell c) at x = (c - 0x21) * 11, y = (r - 0x21) * 14; no 0xffff record (a
code this font lacks stays test_11's box, so a gap still shows).

Use:
    python3 -I psi/kanji11_font.py build MPLUS_J12R.BDF OUT.font
    python3 -I psi/kanji11_font.py check
    python3 -I psi/kanji11_font.py show CODE
The tests are psi/test_font_sweep.py.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_FILE = os.path.join(HERE, 'fonts', 'kanji_11.font')
NAME = 'kanji_11.font'
CW, CH, BIAS = 11, 14, 3          # test_11's cell (winfb.test_11 records)
COLS = 94


def bdf_glyphs(path):
    """{JIS code: CH rows of CW dots, MSB leftmost} of mplus_j12r.bdf (12 x 13
    cells, baseline 2 rows up): each cut to CW columns, its top row at the
    cell's row 0."""
    out, code, rows, bb = {}, None, None, None
    with open(path, 'rb') as f:
        for raw in f:
            line = raw.decode('ascii', 'replace').strip()
            if line.startswith('ENCODING '):
                code = int(line.split()[1])
            elif line.startswith('BBX '):
                bb = [int(v) for v in line.split()[1:5]]
            elif line == 'BITMAP':
                rows = []
            elif line == 'ENDCHAR':
                if bb != [12, 13, 0, -2] or len(rows) != 13:
                    raise ValueError('glyph %04x: BBX %r, %d rows' % (code, bb, len(rows)))
                cell = [(r >> (16 - CW)) & ((1 << CW) - 1) for r in rows]   # 2 hex bytes a row
                out[code] = cell + [0] * (CH - len(cell))
                rows = None
            elif rows is not None:
                rows.append(int(line, 16))
    return out


def build(glyphs):
    codes = sorted(c for c in glyphs if 0x21 <= c >> 8 <= 0x7e and 0x21 <= c & 0xff <= 0x7e)
    if len(codes) != len(glyphs):
        raise ValueError('a code outside JIS rows/cells 0x21-0x7e')
    bands = max(c >> 8 for c in codes) - 0x21 + 1
    width = COLS * CW
    wpr = (width + 15) // 16
    height = bands * CH
    rowbits = [0] * height
    recs = []
    for c in codes:
        x, y = ((c & 0xff) - 0x21) * CW, ((c >> 8) - 0x21) * CH
        for j, r in enumerate(glyphs[c]):
            rowbits[y + j] |= r << (wpr * 16 - x - CW)
        recs += [c, x, y, CW, CH, BIAS, 0, 0]
    bitmap = []
    for v in rowbits:
        bitmap += [(v >> (16 * (wpr - 1 - k))) & 0xffff for k in range(wpr)]
    head = [0xf822, CH, CH, CH, len(codes), width, height] + [0] * 6 + \
        [CW, CH, BIAS, CW] + [0] * 4
    words = head + recs + bitmap
    return struct.pack('>%dH' % len(words), *words)


def font_bytes():
    with open(FONT_FILE, 'rb') as f:
        return f.read()


_FONT = None


def font():
    """The committed kanji_11.font, decoded (winfb.Font), named for winfb's
    missing-glyph counter."""
    global _FONT
    if _FONT is None:
        sys.path.insert(0, HERE)
        import winfb
        _FONT = winfb.Font(font_bytes())
        _FONT.name = NAME
    return _FONT


# The held partner ahead of M+ (rung 2 of the rule, a held ICOT font at
# test_11's own height): examds's b_8_14.font (IFS exper-apps/pimos/
# examds.tar.Z, member examds/font/b_8_14.font; ICOT Free Software), 8 x 14,
# decoded with psi/euod.py f822_of (the 32-bit .font family, MEASURED there
# on euod's four files; b_8_14 reads clean the same way: A, the digits).
# Of its 117 glyphs, 17 are JIS row 0x21 symbols test_11 lacks (・ ´ ｀ ￣
# ∥ 〔 〕 〈 〉 《 》 ÷ ≧ ≦ ∞ ′ ″); its row 0x22-0x24 records are blank
# (not glyphs), so only row 0x21 is taken.
EXAMDS = os.path.join(HERE, '..', 'docs', 'nonlocal', 'ifs', 'exper-apps', 'pimos',
                      'examds.tar.Z')
HELD_MEMBER = 'examds/font/b_8_14.font'
HELD_NAME = 'b_8_14.font'
_HELD = None


def held_partner():
    """b_8_14.font's row 0x21 glyphs that test_11 lacks, as a winfb.Font
    (the other records dropped)."""
    global _HELD
    if _HELD is None:
        import io
        import subprocess
        import tarfile
        sys.path.insert(0, HERE)
        import euod
        import winfb
        raw = subprocess.run(['gzip', '-dc', EXAMDS], stdout=subprocess.PIPE, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
            data = tf.extractfile(HELD_MEMBER).read()
        f = winfb.Font(euod.f822_of(data))
        t = winfb.test_11()
        keep = {}
        for c, rec in f.records.items():
            gx, gy, gw, gh, _ = rec
            if c >> 8 == 0x21 and c not in t.records and any(
                    f.bits(gx, gy, gw, j) for j in range(gh)):
                keep[c] = rec
        f.records = keep
        f.name = HELD_NAME
        _HELD = f
    return _HELD


def show(f, code):
    gx, gy, gw, gh, _ = f.records[code]
    return '\n'.join(''.join('#' if f.bits(gx, gy, gw, j) >> (gw - 1 - i) & 1 else '.'
                             for i in range(gw)) for j in range(gh))


def main(argv):
    sys.path.insert(0, HERE)
    if len(argv) == 3 and argv[0] == 'build':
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
