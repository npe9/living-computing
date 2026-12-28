#!/usr/bin/env python3
"""kanji_7.font: tiny_7.font's kana and kanji partner (2026-12-27, OURS
file; glyphs OURS-SUBSTITUTE).

tiny_7.font (HELD, psdpim FONT.DIR; 127 records, JIS rows 0x21 and 0x23,
a 7 or 8 x 9 cell, bias 2) has no kana or kanji.  HELIC-II (IFS No.54)
names it for its output window when the demo is not Japanese (held
LEGAL/ESP/LWindows.esp:61-66, LOutputWin.esp:15-16), and its English
system writes Japanese there: the causation sentence of the held
EXPLAIN/cbrtrans.esp (Cause, と, Result, との間には, 因果関係が, Verb) and the
held English case base's theory (LEGAL/CBR/KS/ENGLISH/case.kl1:
theory= 因果関係条件説).  Each such code was tiny_7's missing-glyph box;
agent_rules.md "Fonts: greatest fidelity, no boxes" (owner, 2026-12-12)
makes that a defect.  psi/windev.py Device.partner draws a code tiny_7
lacks from this font, under its own id (TINY_PARTNER_ID), so the stream
says which font drew each glyph.

The source, by the rule's order (psi/fonts/README.md "kanji_7.font"):
  1. the font the program names: tiny_7 (no kana or kanji);
  2. a held ICOT font holding the glyph: grape_16 / kanji_16 are 16 x 16;
     16 -> 11 already lost strokes (kanji11_font.py, MEASURED 2026-12-12),
     16 -> 8 loses more, so it is passed over; no held font of 7-10 dots
     has kana or kanji (the census in psi/fonts/README.md);
  3. a free JIS bitmap font of the same size: Misaki Gothic (美咲ゴシック,
     Num Kadoma, BDF 2021-05-05; "Unlimited permission is granted to use,
     copy, and distribute it, with or without modification": terms and
     checksums in psi/fonts/README.md), an 8 x 8 font whose full-width
     glyphs are 7 x 7, 6 dots above the baseline and 1 below.  Used here as
     drawn, set with its baseline on tiny_7's: an 8 x 9 cell, bias 2 (the
     BDF's rows y = 6 .. -2 at the cell's rows 0 .. 8).

Only codes tiny_7 lacks are taken, and only the JIS X 0208 ones (the BDF
is ISO 10646; each glyph's code is its character in EUC-JP, less 0x8080).

Layout (OURS, as kanji_11.font): f822, the JIS code chart, glyph (row r,
cell c) at x = (c - 0x21) * 8, y = (r - 0x21) * 9; no 0xffff record.

Use:
    python3 -I psi/kanji7_font.py build MISAKI_GOTHIC.BDF OUT.font
    python3 -I psi/kanji7_font.py show CODE
The tests are psi/test_font_sweep.py (TinyPartner).
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_FILE = os.path.join(HERE, 'fonts', 'kanji_7.font')
NAME = 'kanji_7.font'
CW, CH, BIAS = 8, 9, 2            # tiny_7's height and bias, Misaki's width
TOP = CH - BIAS - 1               # the cell row of the BDF's y = 0 (row = TOP - y)
COLS = 94


def jis_of(u):
    """the JIS X 0208 code of Unicode code point U, or None"""
    try:
        b = chr(u).encode('euc_jp')
    except (UnicodeEncodeError, ValueError):
        return None
    if len(b) != 2 or not (0xa1 <= b[0] <= 0xfe and 0xa1 <= b[1] <= 0xfe):
        return None
    return (b[0] - 0x80) << 8 | (b[1] - 0x80)


def bdf_glyphs(path, skip=()):
    """{JIS code: CH rows of CW dots, MSB leftmost} of misaki_gothic.bdf,
    each glyph at its BBX offset on tiny_7's baseline; codes in SKIP left out"""
    out, enc, rows, bb = {}, None, None, None
    with open(path, 'rb') as f:
        for raw in f:
            line = raw.decode('ascii', 'replace').strip()
            if line.startswith('ENCODING '):
                enc = int(line.split()[1])
            elif line.startswith('BBX '):
                bb = [int(v) for v in line.split()[1:5]]
            elif line == 'BITMAP':
                rows = []
            elif line == 'ENDCHAR':
                code = jis_of(enc)
                if code is not None and code not in skip:
                    w, h, xo, yo = bb
                    cell = [0] * CH
                    for j, r in enumerate(rows):
                        y = yo + h - 1 - j
                        row = TOP - y
                        if not 0 <= row < CH or xo < 0 or xo + w > CW:
                            raise ValueError('glyph U+%04X: BBX %r outside the cell' % (enc, bb))
                        bits = r >> (8 * ((w + 7) // 8) - w)        # the row's W dots
                        cell[row] |= bits << (CW - xo - w)
                    if code in out:
                        raise ValueError('JIS %04x twice' % code)
                    out[code] = cell
                rows = None
            elif rows is not None:
                rows.append(int(line, 16))
    return out


def build(glyphs):
    codes = sorted(glyphs)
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


_FONT = None


def font():
    """The committed kanji_7.font, decoded (winfb.Font), named for winfb's
    missing-glyph counter."""
    global _FONT
    if _FONT is None:
        sys.path.insert(0, HERE)
        import winfb
        with open(FONT_FILE, 'rb') as f:
            _FONT = winfb.Font(f.read())
        _FONT.name = NAME
    return _FONT


def tiny_7():
    """the held tiny_7.font, decoded (from >sys>font, psi/simpos_fs.py)"""
    sys.path.insert(0, HERE)
    import simpos_fs as FS
    import winfb
    return winfb.Font(FS.raw_of('%s>tiny_7.font' % FS.FONT))


def show(f, code):
    gx, gy, gw, gh, _ = f.records[code]
    return '\n'.join(''.join('#' if f.bits(gx, gy, gw, j) >> (gw - 1 - i) & 1 else '.'
                             for i in range(gw)) for j in range(gh))


def main(argv):
    sys.path.insert(0, HERE)
    if len(argv) == 3 and argv[0] == 'build':
        data = build(bdf_glyphs(argv[1], skip=set(tiny_7().records)))
        with open(argv[2], 'wb') as f:
            f.write(data)
        print(argv[2], len(data), hashlib.sha256(data).hexdigest())
        return 0
    if len(argv) == 2 and argv[0] == 'show':
        print(show(font(), int(argv[1], 16)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
