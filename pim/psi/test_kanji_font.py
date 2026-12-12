#!/usr/bin/env python3
"""font:kanji_16.font (psi/kanji_font.py, 2026-12-09): the committed
16-dot JIS font, its build, its placement in >sys>font and the display
device drawing it.  Its glyphs: HELD where fuzclust's grape_16.font (IFS)
has them (JIS rows 21-28, 2b-2e and level 1, 3,842 glyphs), Shinonome
Gothic 16 (public domain, OURS-SUBSTITUTE) for the rest (level 2);
psi/fonts/README.md.

  test_committed_file        the file's sha256 (psi/fonts/README.md) and
                             its decode: f822, 7,233 records (7,232 JIS
                             glyphs and the 0xffff box), every one 16 x 16
                             at its JIS code chart place
  test_glyphs_pinned         あ (2422, held), 漢 (3441), Ａ (2341) and the
                             box, row by row
  test_held_glyphs           the committed file's rows 21-28 and level-1
                             glyphs are grape_16's, decoded from the held
                             archive here; level 2 (e.g. 7425) is not held
  test_build_places_by_code  build() on a three-glyph BDF made here: each
                             code's record and dots where place() says
  test_install_and_draw      install() on a stand-in machine, then the
                             device's load_font/5: a new font id, the cell
                             16 x 16, and glyph commands drawing 漢あ (read
                             back from the dots with read_text)
  test_default_font_fallback a code the default font (test_11) lacks is
                             drawn by windev's ladder (held b_8_14, M+
                             kanji_11, then kanji_16 scaled to 11 x 14 for
                             the PSI rows 0x2b-0x2e), on every device since
                             the font sweep's merge, not as the box
  test_missing_box           a code the font lacks draws the 0xffff box,
                             status MISSING; an id with no font BADFONT
The KNOV session reads its window title back from the dots
(psi/test_knov.py test_title_kanji_dots).

Injections, OBSERVED 2026-12-09, re-run 2026-12-12 at the font sweep's merge
(6 caught; default_font_fallback_off retargeted at Device.partner; with the
ladder on every device frame_not_told no longer fails
test_default_font_fallback and glyph_from_font_0 now does): see
tools/injections/kanji_font.json
(python3 tools/inject_run.py tools/injections/kanji_font.json); the
observed failed sets are its `expect` lists.
"""
import hashlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import kanji_font as KF  # noqa: E402
import winfb  # noqa: E402

SHA256 = 'ae5a8a3492af717fb540747adb7fc6627d6c8b8b22d1cd0e2527c442b51c4ec2'

# あ as the committed file draws it (grape_16's, held), MSB leftmost
A_HIRA = [0x0400, 0x0200, 0x0200, 0x2260, 0x1f80, 0x0400, 0x07c0, 0x0cb0,
          0x1488, 0x2504, 0x4604, 0x4404, 0x4a08, 0x7010, 0x00e0, 0x0000]


class TestFont(unittest.TestCase):

    def test_committed_file(self):
        data = KF.font_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), SHA256)
        f = KF.font()
        self.assertEqual(f.words[0], 0xf822)
        self.assertEqual(len(f.records), 7233)
        for code, (x, y, w, h, bias) in f.records.items():
            self.assertEqual((w, h, bias), (16, 16, 2))
            if code != KF.BOX:
                self.assertEqual((x, y), KF.place(code))
        self.assertIn(0x2121, f.records)        # the space: the cell
        self.assertIn(0x7426, f.records)        # the last (JIS 1990's 熙)

    def test_glyphs_pinned(self):
        f = KF.font()

        def rows(code):
            gx, gy, gw, gh, _ = f.records[code]
            return [f.bits(gx, gy, gw, j) for j in range(gh)]
        self.assertEqual(rows(0x2422), A_HIRA)
        self.assertEqual(rows(KF.BOX), [0xffff] + [0x8001] * 14 + [0xffff])
        self.assertEqual(KF.char(0x3441), '漢')
        self.assertNotEqual(rows(0x3441), rows(0x3442))
        self.assertEqual(sum(bin(r).count('1') for r in rows(0x2121)), 0)
        a = rows(0x2341)                        # Ａ: a full-width letter
        self.assertTrue(any(a) and all(r & 0x8001 == 0 for r in a))

    def test_held_glyphs(self):
        held = KF.grape_glyphs(KF.grape_bytes())
        self.assertEqual(len(held), 3842)
        f = KF.font()

        def rows(code):
            gx, gy, gw, gh, _ = f.records[code]
            return [f.bits(gx, gy, gw, j) for j in range(gh)]
        for code in (0x2121, 0x2422, 0x2522, 0x2341, 0x3021, 0x3441, 0x4f53):
            self.assertEqual(rows(code), held[code], hex(code))
        self.assertEqual(sum(1 for c in held if rows(c) != held[c]), 0)
        self.assertNotIn(0x5021, held)          # level 2: Shinonome's
        self.assertIn(0x5021, f.records)
        # the held design: no level-1 glyph uses its 16th column
        self.assertFalse(any(r & 1 for c in held if 0x3021 <= c <= 0x4f53 for r in held[c]))

    def test_build_places_by_code(self):
        glyphs = {0x2121: [0] * 16, 0x2422: A_HIRA, 0x3441: [0x8000 >> j for j in range(16)]}
        with tempfile.TemporaryDirectory() as d:
            bdf = os.path.join(d, 't.bdf')
            with open(bdf, 'w') as fh:
                fh.write('STARTFONT 2.1\nCHARS 3\n')
                for c, rs in glyphs.items():
                    fh.write('STARTCHAR %04x\nENCODING %d\nBBX 16 16 0 -2\nBITMAP\n' % (c, c))
                    fh.write(''.join('%04X\n' % r for r in rs) + 'ENDCHAR\n')
                fh.write('ENDFONT\n')
            self.assertEqual(KF.bdf_glyphs(bdf), glyphs)
        f = winfb.Font(KF.build(glyphs))
        self.assertEqual(sorted(f.records), [0x2121, 0x2422, 0x3441, KF.BOX])
        self.assertEqual(f.records[0x3441][:2], (0x20 * 16, 0x13 * 16))
        self.assertEqual(f.records[0x2422][:2], (1 * 16, 3 * 16))
        for c, rs in glyphs.items():
            gx, gy, gw, gh, _ = f.records[c]
            self.assertEqual([f.bits(gx, gy, gw, j) for j in range(gh)], rs)

    def test_install_and_draw(self):
        import kl0 as K
        import simpos_live as SL
        import windev
        sess = SL.Session(SL.Screen(None))
        m = sess.m
        f = KF.install(m)
        self.assertEqual(m.get_slot(f, 'full_name').text, '>sys>font>kanji_16.font.1')
        # the device's load_font/5 (windev), as font create/3 sends it
        D = K.ClassRef('simpos##bitmap_display')
        regs = [f, K.Var(), K.Var(), K.Var(), D]
        for _ in m.solve_send(D, 'load_font', regs):
            break
        fid, w, h = (K.deref(r) for r in regs[1:4])
        dev = windev.device(m)
        self.assertGreaterEqual(fid, 1)
        self.assertEqual((w, h), (16, 16))
        self.assertEqual(dev.fonts[fid].words, KF.font().words)
        self.assertEqual(dev.run(winfb.GLYPH, 3, [fid, 0x3441, 100, 200]), winfb.OK)
        self.assertEqual(dev.run(winfb.GLYPH, 3, [fid, 0x2422, 116, 200]), winfb.OK)
        self.assertEqual(KF.read_text(dev.frame.rows, 100, 200, 2), '漢あ')
        # a replay of the device's stream with its font table draws the same
        self.assertEqual(winfb.run_stream(dev.stream_text(), fonts=dev.font_table()).rows,
                         dev.frame.rows)

    def test_default_font_fallback(self):
        # the owner's fonts rule (2026-12-12): a code the default font
        # (test_11, 128 glyphs) lacks is no longer the 0xffff box: since
        # the font sweep's merge every device draws it from the ladder
        # (windev.Device.partner): M+ kanji_11 for JIS X 0208, and
        # kanji_16 scaled to test_11's 11 x 14 cell (windev.scaled_font,
        # OURS-SCALED, fixed id SCALED_ID) for the PSI rows 0x2b-0x2e M+
        # lacks; a code test_11 has stays font 0, and loads no font
        import kl0 as K
        import simpos_live as SL
        import windev
        m = SL.Session(SL.Screen(None)).m
        D = K.ClassRef('simpos##bitmap_display')
        dev = windev.device(m)
        n0, log0 = len(dev.fonts), len(dev.log)

        def glyph(code, x):
            for _ in m.solve_send(D, 'glyph', [0, code, x, 300, K.Atom('copy'), D]):
                return dev.log[-1][1][0]
            self.fail('glyph/6 failed')
        self.assertTrue(dev.fallback)                           # on everywhere
        self.assertEqual(glyph(0x2341, 0), 0)                   # Ａ, test_11's
        self.assertEqual(len(dev.fonts), n0)
        self.assertEqual(glyph(0x3021, 11), windev.PARTNER_ID)  # 亜, M+
        self.assertEqual(glyph(0x2148, 22), windev.PARTNER_ID)  # “ (dtc's banner)
        self.assertEqual(glyph(0x2526, 33), windev.PARTNER_ID)  # ウ (the band's label)
        fid = glyph(0x2b21, 44)                                 # PSI row 0x2b
        self.assertEqual(fid, windev.SCALED_ID)
        self.assertIs(dev.frame.fonts[fid], windev.scaled_font())
        self.assertEqual(len(dev.fonts), n0)                    # no load-order id taken
        self.assertEqual(dev.frame.status[-1], winfb.OK)
        self.assertEqual(len(dev.log) - log0, 5)
        box = winfb.test_11().records[0xffff]
        f = windev.scaled_font()
        bits = lambda fo, r: [fo.bits(r[0], r[1], r[2], j) for j in range(r[3])]
        for code in (0x3021, 0x2148, 0x2526, 0x7425):
            r = f.records[code]
            self.assertEqual((r[2], r[3]), (11, 14))
            self.assertNotEqual(bits(f, r), bits(winfb.test_11(), box))
            self.assertTrue(any(bits(f, r)))
        # 亜 (HELD grape_16, scaled): its pinned dots
        self.assertEqual(bits(f, f.records[0x3021])[:3], [0b00000000000, 0b01111111100, 0b00010010000])
        # a replay of the stream with the device's font table draws the same
        self.assertEqual(winfb.run_stream(dev.stream_text(), fonts=dev.font_table()).rows,
                         dev.frame.rows)

    def test_missing_box(self):
        fr = winfb.Frame(winfb.test_11())
        fr.fonts[1] = KF.font()
        self.assertEqual(fr.glyph(1, 0x2f21, 0, 0, 3), winfb.MISSING)   # row 15: empty in JIS
        self.assertEqual([fr.rows[j] >> (winfb.W - 16) for j in range(16)],
                         [0xffff] + [0x8001] * 14 + [0xffff])
        self.assertEqual(fr.glyph(2, 0x2422, 0, 0, 3), winfb.BADFONT)


if __name__ == '__main__':
    unittest.main()
