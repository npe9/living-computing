#!/usr/bin/env python3
"""Unit tests of the window device layer psi/winfb.py (OURS scaffolding;
window_hardware_plan.md H0/H1).  Each test pins a fact written down by
hand here, not computed by the module: exact bytes of an unaligned fill
(which a flipped bit order or a short edge mask changes), the PBM size,
XOR twice erasing, save/draw-over/restore being exact, overlapping copies
against a hand-shifted pattern, the 48 dots of test_11's 'A' at 16#2341
(window_environment_plan.md §1.4, MEASURED there with its recipe), and
the stream format round trip.

Run: python3 -I psi/test_winfb.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import winfb as F  # noqa: E402


def run(mn, save_words=F.BOARD_SAVE_WORDS):
    # the frozen set's rules are the board's (the bench's reference, `run`);
    # the software model's larger bitmap memory is TestWide's
    return F.run_stream(F.assemble(mn + '\nend\n'), save_words=save_words)


def row_bytes(fr, y, n):
    return fr.pbm()[len(F.PBM_HEADER) + y * 160:][:n]


class TestFormat(unittest.TestCase):
    def test_record_layout(self):
        t = F.assemble('copy 1 2 3 4 5 65535 xor')
        self.assertEqual(t.split()[0], '42_0001_0002_0003_0004_0005_ffff')
        self.assertIn('// copy 1 2 3 4 5 65535 xor', t)
        self.assertEqual(F.parse_stream(t), [(0x42, [1, 2, 3, 4, 5, 65535])])

    def test_save_writes_copy_op(self):
        self.assertTrue(F.assemble('save 1 2 3 4 5 6').startswith('53_'))

    def test_no_end_is_an_error(self):
        with self.assertRaises(ValueError):
            F.run_stream(F.assemble('fill 1 1 1 1 set'))

    def test_bad_line(self):
        with self.assertRaises(ValueError):
            F.parse_stream('12_0000_0000\n')

    def test_every_stream_assembles_and_ends(self):
        for name in F.STREAMS:
            recs = F.parse_stream(F.gen(name))
            self.assertEqual(recs[-1][0], 0, name)


class TestFill(unittest.TestCase):
    def test_pbm_size(self):
        fr = run('')
        self.assertEqual(len(fr.dumps), 1)
        self.assertEqual(len(fr.dumps[0]), len(b'P4\n1280 1024\n') + 160 * 1024)
        self.assertEqual(fr.dumps[0][:13], b'P4\n1280 1024\n')

    def test_unaligned_fill_bytes(self):
        # dots 3..12 of row 1: 0001 1111  1111 1000
        fr = run('fill 3 1 10 2 set')
        self.assertEqual(row_bytes(fr, 0, 3), b'\x00\x00\x00')
        self.assertEqual(row_bytes(fr, 1, 3), b'\x1f\xf8\x00')
        self.assertEqual(row_bytes(fr, 2, 3), b'\x1f\xf8\x00')
        self.assertEqual(row_bytes(fr, 3, 3), b'\x00\x00\x00')
        self.assertEqual(fr.count(), 20)

    def test_word_crossing_fill(self):
        # dots 14..17: the last two of word 0 and the first two of word 1
        fr = run('fill 14 0 4 1 set')
        self.assertEqual(row_bytes(fr, 0, 4), b'\x00\x03\xc0\x00')

    def test_ops(self):
        fr = run('fill 0 0 8 1 set\nfill 2 0 4 1 reset')
        self.assertEqual(row_bytes(fr, 0, 1), b'\xc3')
        fr = run('fill 0 0 8 1 set\nfill 2 0 4 1 xor\nfill 7 0 2 1 xor')
        self.assertEqual(row_bytes(fr, 0, 2), b'\xc2\x80')
        fr = run('fill 0 0 4 1 copy\nfill 2 0 4 1 reverse')
        self.assertEqual(row_bytes(fr, 0, 1), b'\xc0')

    def test_xor_twice_erases(self):
        fr = run('fill 10 10 30 20 set\nfill 17 13 50 9 xor\n'
                 'fill 17 13 50 9 xor')
        self.assertEqual(fr.count(), 600)

    def test_clip(self):
        self.assertEqual(run('fill 1275 0 10 1 set').count(), 5)
        self.assertEqual(run('fill 0 1020 1 10 set').count(), 4)
        self.assertEqual(run('fill 1280 0 10 10 set').count(), 0)
        self.assertEqual(run('fill 0 0 0 10 set').count(), 0)
        self.assertEqual(run('fill 1279 1023 9 9 set').dot(1279, 1023), 1)

    def test_bad_op_draws_nothing(self):
        fr = F.Frame(save_words=F.BOARD_SAVE_WORDS)
        fr.run([(0x17, [0, 0, 9, 9, 0, 0]), (0x90, [0] * 6), (0, [0] * 6)])
        self.assertEqual(fr.status, [F.BADOP, F.BADOP])
        self.assertEqual(fr.count(), 0)


class TestCopy(unittest.TestCase):
    def test_overlap_right_and_left(self):
        # row pattern 1100 1010 at dots 0..7, copied onto itself
        base = 'fill 0 0 2 1 set\nfill 4 0 1 1 set\nfill 6 0 1 1 set\n'
        fr = run(base + 'copy 0 0 8 1 3 0 copy')
        self.assertEqual(row_bytes(fr, 0, 2), b'\xd9\x40')   # 110 11001 010
        fr = run(base + 'copy 1 0 7 1 0 0 copy')
        self.assertEqual(row_bytes(fr, 0, 1), b'\x94')       # 1001010 0
        self.assertEqual(run(base + 'copy 0 0 8 1 3 0 copy').count(),
                         6)

    def test_overlap_down_and_up(self):
        base = 'fill 5 0 1 1 set\nfill 5 2 1 1 set\n'
        fr = run(base + 'copy 0 0 8 4 0 1 copy')
        self.assertEqual([fr.dot(5, y) for y in range(5)], [1, 1, 0, 1, 0])
        fr = run(base + 'copy 0 1 8 4 0 0 copy')
        self.assertEqual([fr.dot(5, y) for y in range(5)], [0, 1, 0, 0, 0])

    def test_copy_clip(self):
        fr = run('fill 0 0 20 20 set\ncopy 0 0 20 20 1270 1018 copy')
        self.assertEqual(fr.count(), 400 + 10 * 6)

    def test_reverse(self):
        fr = run('fill 0 0 3 1 set\ncopy 0 0 8 1 0 1 reverse')
        self.assertEqual(row_bytes(fr, 1, 1), b'\x1f')


class TestSave(unittest.TestCase):
    def test_hide_show_exact(self):
        draw = ('fill 100 100 77 33 set\nfill 103 104 13 5 xor\n'
                'fill 150 120 2 2 reset\n')
        want = run(draw).pbm()
        fr = run(draw + 'save 3 95 97 90 40 123\nfill 96 98 80 30 xor\n'
                 'restore 3 copy')
        self.assertEqual(fr.pbm(), want)
        self.assertEqual(fr.status, [0, 0, 0, 0, 0, 0])

    def test_errors(self):
        fr = run('restore 2 copy\nsave 16 0 0 1 1 0\n'
                 'save 0 0 0 1280 1024 0\nsave 0 0 0 16 2 65534\n'
                 'save 0 0 0 17 2 65534')
        self.assertEqual(fr.status, [F.NOSAVE, F.BADSAVE, F.BADSAVE,
                                     F.OK, F.BADSAVE])


class TestWide(unittest.TestCase):
    # THE WIDE BASE (2026-12-13, psi/winfb.py's header): the software
    # model's bitmap memory is 16 frames (INFERENCE, TM-225 p10); a base
    # past 65,535 rides its high bits in the first operand's bits 8-15
    def test_sizes(self):
        self.assertEqual(F.SAVE_WORDS, 16 * 81920)
        self.assertEqual(F.BOARD_SAVE_WORDS, 65536)
        self.assertEqual(len(F.Frame().save), 1310720)

    def test_wide_save_restore(self):
        draw = 'fill 100 100 77 33 set\nfill 103 104 13 5 xor\n'
        want = run(draw, F.SAVE_WORDS).pbm()
        base = 1310720 - 6 * 40          # the memory's last 240 words
        a, f = F.wide_base(3, base)
        self.assertEqual((a, f), (3 | 19 << 8, base & 0xffff))
        fr = run(draw + 'save %d 95 97 90 40 %d\nfill 96 98 80 30 xor\n'
                 'restore 3 copy' % (a, f), F.SAVE_WORDS)
        self.assertEqual(fr.status, [0, 0, 0, 0, 0])
        self.assertEqual(fr.pbm(), want)
        self.assertEqual(fr.slots[3][4], base)
        # a word more: past the end, BADSAVE
        a, f = F.wide_base(3, base + 1)
        fr = run('save %d 95 97 90 40 %d' % (a, f), F.SAVE_WORDS)
        self.assertEqual(fr.status, [F.BADSAVE])
        # the same record on the board's memory: id >= 16, BADSAVE as before
        a, f = F.wide_base(3, 70000)
        self.assertEqual(run('save %d 0 0 16 1 %d' % (a, f)).status, [F.BADSAVE])
        self.assertEqual(run('save %d 0 0 16 1 %d' % (a, f), F.SAVE_WORDS).status, [F.OK])
        # the id keeps its byte: a seventeenth slot is BADSAVE on both
        self.assertEqual(run('save 16 0 0 16 1 16', F.SAVE_WORDS).status, [F.BADSAVE])
        self.assertEqual(run('target 2 1 0 4 64 4', F.SAVE_WORDS).status, [F.BADOP])

    def test_wide_target(self):
        a, c = F.wide_base(0, 200000)
        fr = run('target %d 1 %d 4 64 4\nfill 0 0 64 4 set' % (a, c), F.SAVE_WORDS)
        self.assertEqual(fr.status, [0, 0])
        self.assertEqual(list(fr.save[200000:200016]), [0xffff] * 16)
        self.assertEqual(fr.dst, (200000, 4, 64, 4))
        # on the board's memory the same record is BADOP (which > 1)
        self.assertEqual(run('target %d 1 %d 4 64 4' % (a, c)).status, [F.BADOP])

    def test_narrow_streams_unchanged(self):
        # a base below 65,536 packs to the operands it had
        self.assertEqual(F.wide_base(5, 65535), (5, 65535))
        mn = 'fill 1 1 30 30 set\nsave 2 0 0 40 40 100\nfill 0 0 40 40 xor\nrestore 2 copy'
        self.assertEqual(run(mn).pbm(), run(mn, F.SAVE_WORDS).pbm())


class TestLine(unittest.TestCase):
    def test_horizontal_and_diagonal(self):
        self.assertEqual(run('line 0 0 9 0 1 65535 set').count(), 10)
        fr = run('line 3 3 0 0 1 65535 set')
        self.assertEqual([fr.dot(i, i) for i in range(4)], [1] * 4)
        self.assertEqual(fr.count(), 4)

    def test_style_and_width(self):
        fr = run('line 0 0 15 0 1 43690 set')    # 0xaaaa
        self.assertEqual(row_bytes(fr, 0, 2), b'\xaa\xaa')
        fr = run('line 0 0 0 9 3 65535 set')     # y-major: pen across x
        self.assertEqual(fr.count(), 30)
        self.assertEqual(run('line 0 0 9 0 0 65535 set').count(), 0)


class TestGlyph(unittest.TestCase):
    A = ['....###....', '...##.##...', '..##...##..', '..##...##..',
         '.##.....##.', '.##.....##.', '.##.....##.', '.#########.',
         '.##.....##.', '.##.....##.', '.##.....##.', '...........',
         '...........', '...........']

    def test_font_header(self):
        f = F.test_11()
        self.assertEqual((f.n, f.strip_bits, f.height, len(f.words)),
                         (128, 1408, 14, 2277))
        self.assertEqual(f.records[0x2341], (825, 0, 11, 14, 3))

    def test_A(self):
        fr = run('glyph 0 0x2341 5 7 set')
        self.assertEqual(fr.count(), 48)
        got = [''.join('#' if fr.dot(5 + i, 7 + j) else '.'
                       for i in range(11)) for j in range(14)]
        self.assertEqual(got, self.A)

    def test_missing_glyph_is_visible(self):
        # test_11's 0xffff record, drawn for a code the font lacks: a
        # boxed '?' of 50 dots (read 2026-11-25), so a gap is never blank
        fr = run('glyph 0 0x2122 0 0 set')
        self.assertEqual(fr.status, [F.MISSING])
        self.assertEqual(fr.count(), 50)
        self.assertEqual([fr.dot(x, 0) for x in range(11)], [1] * 11)
        self.assertEqual([fr.dot(0, y) for y in range(11)], [1] * 11)

    def test_login_prompt_all_held(self):
        codes = F.jis_text(F.LOGIN_PROMPT)
        self.assertEqual(len(codes), 29)
        fr = run('\n'.join('glyph 0 %d %d 0 set' % (c, 11 * i)
                           for i, c in enumerate(codes)))
        self.assertEqual(fr.status, [F.OK] * 29)
        self.assertGreater(fr.count(), 29 * 10)

    def test_opaque_and_missing(self):
        fr = run('fill 0 0 11 14 set\nglyph 0 0x2341 0 0 copy')
        self.assertEqual(fr.count(), 48)
        fr = run('fill 0 0 11 14 set\nglyph 0 0x2341 0 0 reverse')
        self.assertEqual(fr.count(), 154 - 48)
        fr = run('glyph 0 0x2122 0 0 set\nglyph 0 0xffff 20 0 set\n'
                 'glyph 2 0x2341 0 0 set')
        self.assertEqual(fr.status, [F.MISSING, F.OK, F.BADFONT])
        a = [fr.dot(i, j) for j in range(14) for i in range(11)]
        b = [fr.dot(20 + i, j) for j in range(14) for i in range(11)]
        self.assertEqual(a, b)


class TestExtension(unittest.TestCase):
    """The 2026-11-26 extension (winfb.py header): read and target.  Each
    expected word is written out by hand."""

    def test_read_words(self):
        # dots 3..12 of rows 1, 2 (test_unaligned_fill_bytes' fill)
        fr = run('fill 3 1 10 2 set\nread 0 1 16 1\nread 3 1 10 2\n'
                 'read 2 1 12 1\nread 0 0 33 1\nread 13 1 3 1')
        self.assertEqual(fr.reads, [0x1ff8, 0xffc0, 0xffc0, 0x7fe0,
                                    0, 0, 0, 0])
        self.assertEqual(fr.count(), 20)          # reading draws nothing
        fr = run('fill 14 0 4 1 set\nread 12 0 8 1\nread 14 0 17 1')
        self.assertEqual(fr.reads, [0x3c00, 0xf000, 0x0000])

    def test_read_clip(self):
        fr = run('fill 1278 1022 2 2 set\nread 1276 1021 64 64\n'
                 'read 1280 0 4 4\nread 0 1024 4 4\nread 5 5 0 9\n'
                 'read 5 5 9 0\nread 1279 1023 1 1')
        # 4 dots wide (1276..1279), 3 rows (1021..1023): one word a row
        self.assertEqual(fr.reads, [0x0000, 0x3000, 0x3000, 0x8000])
        self.assertEqual(fr.status, [F.OK] * 7)

    def test_target_area_words(self):
        # an area of 20 x 3 dots at word 100, pitch 2: row j is words
        # 100 + 2j, 101 + 2j; dots 16..19 are bits 15..12 of the second
        fr = run('target 0 1 100 2 20 3\nfill 0 0 20 3 set\n'
                 'fill 18 0 5 1 xor\nline 0 2 19 2 1 43690 reset')
        self.assertEqual(list(fr.save[100:106]), [0xffff, 0xc000, 0xffff, 0xf000,
                                            0x5555, 0x5000])
        self.assertEqual(fr.save[99], 0)
        self.assertEqual(fr.save[106], 0)
        self.assertEqual(fr.count(), 0)           # the frame untouched
        fr = run('target 0 1 100 2 20 3\nfill 0 0 20 3 set\n'
                 'target 1 1 100 2 20 3\nread 15 1 8 2\n'
                 'target 0 0 0 0 0 0\ncopy 0 0 20 3 7 9 copy\n'
                 'glyph 0 0x2341 100 100 copy\ntarget 0 1 200 1 11 14\n'
                 'target 1 0 0 0 0 0\ncopy 100 100 11 14 0 0 copy\n'
                 'target 1 1 200 1 11 14\nread 0 0 11 14')
        self.assertEqual(fr.reads[:2], [0xf800, 0xf800])   # 5 dots: 15..19
        self.assertEqual(fr.count(), 60 + 48)
        self.assertEqual([fr.dot(7 + i, 9 + j) for j in range(3) for i in range(20)],
                         [1] * 60)
        self.assertEqual(sum(bin(v).count('1') for v in fr.reads[2:]), 48)

    def test_target_refusals(self):
        fr = run('target 0 1 0 0 16 4\ntarget 0 1 0 1 17 4\n'
                 'target 0 1 0 256 4 4\ntarget 0 1 65530 4 64 2\n'
                 'target 0 1 0 4 0 4\ntarget 0 1 0 4 4 0\n'
                 'target 0 1 65532 4 64 1\n'
                 'target 0 1 10 4 64 4\ntarget 1 1 12 4 64 4\n'
                 'copy 0 0 4 4 0 0 copy\ntarget 1 1 10 4 64 4\n'
                 'copy 0 0 4 4 1 0 copy\ntarget 1 1 26 4 64 4\n'
                 'copy 0 0 4 4 1 0 copy')
        B = F.BADSURF
        self.assertEqual(fr.status, [B, B, B, B, B, B, F.OK, F.OK, F.OK,
                                     B, F.OK, F.OK, F.OK, F.OK])
        fr = F.Frame(save_words=F.BOARD_SAVE_WORDS)
        fr.run([(0xb0, [2, 0, 0, 0, 0, 0]), (0xb0, [0, 2, 0, 0, 0, 0]),
                (0xa5, [0, 0, 1, 1, 0, 0]), (0x80, [0] * 6), (0x90, [0] * 6),
                (0xc0, [0] * 6), (0, [0] * 6)])
        self.assertEqual(fr.status, [F.BADOP] * 6)
        self.assertEqual((fr.dst, fr.src, fr.reads), (None, None, []))

    def test_save_restore_stay_on_the_frame(self):
        fr = run('fill 3 3 9 9 set\ntarget 0 1 0 4 64 4\n'
                 'target 1 1 0 4 64 4\nsave 0 0 0 16 16 1000\n'
                 'fill 0 0 16 16 xor\nrestore 0 copy')
        self.assertEqual(fr.count(), 81)
        self.assertEqual(fr.save[1003], 0x1ff0)


if __name__ == '__main__':
    unittest.main()
