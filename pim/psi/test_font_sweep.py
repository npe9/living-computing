#!/usr/bin/env python3
"""The font sweep's enforcement (2026-12-12; agent_rules.md "Fonts:
greatest fidelity, no boxes"; tools/font_sweep.py).

  * Counter: winfb counts every MISSING draw (a code the font lacks) in
    winfb.MISSING_DRAWS, keyed (font, code), and logs it when
    WINFB_MISSING_LOG is set; run_tests.sh sets it for its PSI section and
    fails on any draw tools/font_sweep.py ALLOW_RUNS does not allow.
  * Partner: a code the default font (test_11, id 0) lacks is drawn from
    the held b_8_14.font (17 row-0x21 symbols, id 254) or else
    kanji_11.font (psi/kanji11_font.py, M+ BITMAP FONTS j12r cut to
    test_11's cell, id 255), so it is no box; a code none holds is still
    the box, and counted.  Each partner draw is logged with its drawing
    class (WINFB_PARTNER_LOG); run_tests.sh fails on a site
    tools/font_sweep.py ALLOW_PARTNER does not name.
  * Tiny partner (2026-12-27): a kana or kanji held tiny_7.font lacks is
    drawn from kanji_7.font (psi/kanji7_font.py, Misaki Gothic at tiny_7's
    height, id 252): HELIC-II's English output window.
  * Host fonts: a host font's code outside the JIS chart is drawn (euod's
    held icons).
  * Band: the status band draws a code its font lacks from kanji_16.font
    (the held 16-dot glyphs): GOG's band reads back 碁世代 from the dots.
  * Screens: no committed screen holds test_11's or kanji_16's box beyond
    ALLOW_SCREENS (the dots scanned, tools/font_sweep.py scan).

Injections, OBSERVED 2026-12-12 (tools/injections/font_sweep.json, run
by tools/inject_run.py, each restored by its exact patch):
  P1 windev Device.partner returns the font id unchanged (no partner):
     test_held_partner_first, test_partner_draws_kana FAIL, nothing else
     (since 2026-12-27 also test_partner_draws_kanji, which checks the
     default font's ladder beside tiny_7's).
  P2 status_band font_of/5 keeps the band's font for every code:
     test_band_kanji FAILS, nothing else.
  P3 winfb Frame.glyph does not call missing_glyph (the counter off):
     test_counter_counts FAILS, nothing else.
  P4 font_sweep allowed() allows every missing draw: test_check_log FAILS.
  P5 the held b_8_14 partner skipped (M+ for every code):
     test_held_partner_first FAILS, nothing else.
  P6 a host font refused a code outside the JIS chart (euod's icons):
     test_host_font_any_code FAILS, nothing else.
  P7 font_sweep partner_bad() allows every site: test_partner_log FAILS.
  M1 menu_pane create/9 drops the program's font (test_11 for every
     menu): test_mendels Menus test_disc_loop FAILS (disc's menu
     246 x 84 again), nothing else in Menus.
  P8 the scaled kanji_16 rung off (PSI rows 0x2b-0x2e boxed):
     test_kanji_font test_default_font_fallback FAILS, nothing else.
  T1 (2026-12-27) tiny_7's partner off (Device.tiny_partner finds no font):
     test_partner_draws_kanji FAILS, nothing else.
"""
import hashlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'tools'))
import winfb  # noqa: E402
import windev  # noqa: E402
import kanji_font  # noqa: E402
import kanji11_font  # noqa: E402
import kanji7_font  # noqa: E402
import font_sweep  # noqa: E402

KANJI11_SHA = '7f328216072df836ba055b13b9cadfcc58b442785cd3de6eee2ee0cd14ab73e4'
KANJI7_SHA = '3bd60e5dc024bb2bec434dd0805c8c11d3665ae83a92fe8297e9993c422ba28a'


class PartnerFont(unittest.TestCase):

    def test_file(self):
        data = kanji11_font.font_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), KANJI11_SHA)
        f = kanji11_font.font()
        self.assertEqual(len(f.records), 6963)
        self.assertNotIn(0xffff, f.records)      # a gap stays test_11's box
        self.assertEqual({r[2:] for r in f.records.values()}, {(11, 14, 3)})
        t = winfb.test_11()
        # every code the default font holds keeps its held glyph; the
        # partner covers JIS X 0208's rows 0x21-0x28 and both levels
        for code in (0x2422, 0x2522, 0x222e, 0x212e, 0x2148, 0x3441, 0x7426):
            self.assertIn(code, f.records, hex(code))
            self.assertNotIn(code, t.records, hex(code))

    def test_partner_draws_kana(self):
        d = windev.Device()
        self.assertEqual(d.partner(0, 0x2341), 0)          # A: test_11's own
        self.assertEqual(d.partner(1, 0x2422), 1)          # only the default font
        pid = d.partner(0, 0x2422)                         # あ
        self.assertEqual(pid, windev.PARTNER_ID)
        before = dict(winfb.MISSING_DRAWS)
        st = d.run(winfb.GLYPH, 0, [pid, 0x2422, 20, 30])
        self.assertEqual(st, winfb.OK)
        self.assertEqual(winfb.MISSING_DRAWS, before)
        f = kanji11_font.font()
        gx, gy, gw, gh, _ = f.records[0x2422]
        for j in range(gh):
            self.assertEqual((d.frame.rows[30 + j] >> (winfb.W - 20 - gw)) & ((1 << gw) - 1),
                             f.bits(gx, gy, gw, j))
        # the stream names the partner's id; replayed with the device's
        # font table, the same frame
        self.assertEqual(winfb.run_stream(d.stream_text(), fonts=d.font_table()).pbm(),
                         d.frame.pbm())

    def test_held_partner_first(self):
        # a symbol the held b_8_14.font (test_11's height) holds is drawn
        # from it, ahead of M+: kl1graph's ｀ (0x212e)
        h = kanji11_font.held_partner()
        self.assertEqual(sorted(h.records), [
            0x2126, 0x212d, 0x212e, 0x2131, 0x2142, 0x214c, 0x214d, 0x2152, 0x2153,
            0x2154, 0x2155, 0x215e, 0x2160, 0x2165, 0x2166, 0x216c, 0x216d])
        d = windev.Device()
        self.assertEqual(d.partner(0, 0x212e), windev.HELD_PARTNER_ID)
        self.assertEqual(d.run(winfb.GLYPH, 0, [windev.HELD_PARTNER_ID, 0x212e, 0, 0]), winfb.OK)
        self.assertEqual(d.frame.count(), 8)            # its 8 dots: rows 1-4, 2 each

    def test_host_font_any_code(self):
        # euod's held ifr_icon.font keys its icons 0x0100-0x0205: a host
        # font's code outside the JIS chart is drawn, not refused
        import euod
        f = winfb.Font(euod.f822_of(euod.archive()['Font/ifr_icon.font']))
        fr = winfb.Frame(winfb.test_11())
        fr.fonts[1] = f
        self.assertEqual(fr.glyph(1, 0x0105, 0, 0, 0), winfb.OK)
        gx, gy, gw, gh, _ = f.records[0x0105]
        self.assertEqual([(fr.rows[j] >> (winfb.W - gw)) for j in range(gh)],
                         [f.bits(gx, gy, gw, j) for j in range(gh)])
        self.assertEqual(fr.glyph(0, 0x0105, 0, 0, 0), winfb.MISSING)   # font 0: the box's rule

    def test_counter_counts(self):
        # a code no font of the ladder holds (row 0x2f, empty in JIS) is
        # the box, and counted, and logged with WINFB_MISSING_LOG
        d = windev.Device()
        self.assertEqual(d.partner(0, 0x2f21), 0)
        key = ('test_11.font', 0x2f21)
        n = winfb.MISSING_DRAWS.get(key, 0)
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, 'm.log')
            old = os.environ.get('WINFB_MISSING_LOG')
            os.environ['WINFB_MISSING_LOG'] = log
            try:
                st = d.run(winfb.GLYPH, 0, [0, 0x2f21, 0, 0])
            finally:
                if old is None:
                    del os.environ['WINFB_MISSING_LOG']
                else:
                    os.environ['WINFB_MISSING_LOG'] = old
            self.assertEqual(st, winfb.MISSING)
            self.assertEqual(winfb.MISSING_DRAWS.get(key, 0), n + 1)
            with open(log) as f:
                line = f.read().split()
            self.assertEqual(line[1:5], ['test_11.font', '2f21', '0', '0'])

    def test_check_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, 'm.log')
            with open(log, 'w') as f:
                f.write('test_kanji_font.py kanji_16.font 2f21 10 14 frame x\n')
                f.write('test_winfb.py test_11.font 2422 0 0 frame x\n')
            self.assertEqual(font_sweep.check(log), [])
            with open(log, 'a') as f:
                f.write('test_knov.py test_11.font 3441 0 0 frame x\n')
            self.assertEqual(font_sweep.check(log), [('test_knov.py', 'test_11.font', 0x3441, 1)])

    def test_partner_log(self):
        # a partner draw at a site ALLOW_PARTNER names passes; one at a new
        # site fails (app, drawing class, count)
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, 'p.log')
            with open(log, 'w') as f:
                f.write('utter.py kanji_11.font 2422 - - - simpos##window_pane<-tour##converter\n')
            self.assertEqual(font_sweep.partner_bad(log), [])
            with open(log, 'a') as f:
                f.write('knov.py kanji_11.font 3441 - - - simpos##as_output<-user##new\n')
                f.write('knov.py kanji_11.font 3442 - - - simpos##as_output<-user##new\n')
            self.assertEqual(font_sweep.partner_bad(log),
                             [('knov.py', 'simpos##as_output<-user##new', 2)])


class TinyPartner(unittest.TestCase):
    """tiny_7.font's kana/kanji partner, kanji_7.font (psi/kanji7_font.py,
    Misaki Gothic at tiny_7's height; 2026-12-27): HELIC-II's English
    output window (held LWindows.esp:61-66) writes Japanese in tiny_7"""

    def test_font(self):
        with open(kanji7_font.FONT_FILE, 'rb') as fh:
            self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), KANJI7_SHA)
        f, t = kanji7_font.font(), kanji7_font.tiny_7()
        self.assertEqual({r[2:] for r in f.records.values()}, {(8, 9, 2)})
        self.assertEqual({r[3:] for r in t.records.values()}, {(9, 2)})
        self.assertFalse(set(f.records) & set(t.records))     # tiny_7's own stay
        for code in (0x2422, 0x2522, 0x3078, 0x324c, 0x4062, 0x7426):
            self.assertIn(code, f.records, hex(code))

    def test_partner_draws_kanji(self):
        d = windev.Device()
        fid = d.font_id(kanji7_font.tiny_7())
        self.assertNotEqual(fid, 0)
        self.assertEqual(d.partner(fid, 0x2341), fid)       # A: tiny_7's own
        self.assertEqual(d.partner(0, 0x3078), windev.PARTNER_ID)   # the default font's own ladder
        other = d.font_id(winfb.Font(kanji11_font.font_bytes()))
        self.assertEqual(d.partner(other, 0x2422), other)   # only tiny_7
        pid = d.partner(fid, 0x3078)                        # 因
        self.assertEqual(pid, windev.TINY_PARTNER_ID)
        before = dict(winfb.MISSING_DRAWS)
        self.assertEqual(d.run(winfb.GLYPH, 0, [pid, 0x3078, 40, 50]), winfb.OK)
        self.assertEqual(winfb.MISSING_DRAWS, before)
        f = kanji7_font.font()
        gx, gy, gw, gh, _ = f.records[0x3078]
        for j in range(gh):
            self.assertEqual((d.frame.rows[50 + j] >> (winfb.W - 40 - gw)) & ((1 << gw) - 1),
                             f.bits(gx, gy, gw, j))
        self.assertEqual(winfb.run_stream(d.stream_text(), fonts=d.font_table()).pbm(),
                         d.frame.pbm())


class Band(unittest.TestCase):

    def test_band_kanji(self):
        # GOG (gog_esp) names its CGS window 碁世代; the band's box shows it
        # in kanji_16's held glyphs, read back from the frame's dots, and
        # the run draws no box
        import gog_esp
        before = dict(winfb.MISSING_DRAWS)
        _sess, _stop, frames = gog_esp.run('cgs')
        self.assertEqual(winfb.MISSING_DRAWS, before)
        self.assertEqual(kanji_font.read_text(frames['cgs'], 329, 974, 3), '碁世代')


class Screens(unittest.TestCase):

    def test_committed_screens(self):
        over = []
        for p, name, n, hits in font_sweep.scan(sorted(
                os.path.join(font_sweep.SCREENS, x) for x in os.listdir(font_sweep.SCREENS)
                if x.endswith('.png'))):
            if name is not None and n > font_sweep.ALLOW_SCREENS.get(os.path.basename(p), 0):
                over.append((os.path.basename(p), name, n))
        self.assertEqual(over, [])


if __name__ == '__main__':
    unittest.main()
