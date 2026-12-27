"""The PSI's speaker, sound_generator play/2: psi/sound.py,
psi/standin/sound_generator.esp, psi/readme/sound.md.

The chip on data of its own (pitch, wait, envelope, mixer), the clock
against GOG's note table (HELD, gog-esp KE_SOUND.ESP), the held CSP's
music (pimmcsp##as_music through csp_music) and GOG's sound editor (the
held `Sound` item) clicked to play A = 440 Hz.  About 25 s.

Injections, OBSERVED 2026-12-27 (tools/injections/sound.json, run by
tools/inject_run.py in a private copy; all 11 caught):
  clock_2_mhz: test_a_440, test_a_note, test_registers_kept_between_plays,
    test_the_clock_is_the_note_table_s, test_the_coarse_byte
  coarse_byte_ignored: test_the_coarse_byte
  wait_a_60th: test_a_440, test_a_note, test_a_tune,
    test_a_wav_for_each_sound, test_the_siren
  mixer_bits_inverted: test_a_440, test_a_note, test_a_tune,
    test_registers_kept_between_plays, test_the_coarse_byte
  no_tail: test_an_envelope_ends_the_sound
  chip_new_each_play: test_registers_kept_between_plays
  bad_number_taken: test_refused
  wav_half_rate: test_a_wav_for_each_sound
  play_makes_nothing: test_a_440, test_a_note, test_a_tune,
    test_a_wav_for_each_sound, test_an_envelope_ends_the_sound,
    test_effects, test_registers_kept_between_plays, test_the_coarse_byte,
    test_the_mixer_off, test_the_siren
  str8_constant_as_text: test_a_tune, test_effects, test_the_siren
  alternate_circle_refused: test_a_440
"""
import array
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import sound  # noqa: E402

# put_dachaku_on/1's data (DISPB2.ESP:417-423, numbers only): the stone
STONE = bytes([6, 0x0a, 7, 7, 8, 0x10, 9, 0x10, 0x0a, 0x10, 0x0c, 4, 0x0d, 0])


def hz(samples):
    """Rising zero crossings a second."""
    s = list(samples)
    n = sum(1 for a, b in zip(s, s[1:]) if a <= 0 < b)
    return n * sound.RATE / float(len(s))


def peak(samples):
    return max(abs(x) for x in samples) if len(samples) else 0


class TheChip(unittest.TestCase):
    def test_a_note(self):
        s = sound.Speaker()
        s.play(bytes([0, 254, 1, 0, 7, 0x3e, 8, 15, 16, 100, 8, 0]))
        p = s.render()[0]
        self.assertEqual(len(p['samples']), sound.RATE)         # 100 waits, 1 s
        self.assertAlmostEqual(hz(p['samples']), 440, delta=2)
        self.assertFalse(p['on'])

    def test_the_coarse_byte(self):
        s = sound.Speaker()
        s.play(bytes([0, 0xac, 1, 1, 7, 0x3e, 8, 15, 16, 100, 8, 0]))   # C, 428
        self.assertAlmostEqual(hz(s.render()[0]['samples']), 261.4, delta=2)

    def test_an_envelope_ends_the_sound(self):
        s = sound.Speaker()
        s.play(STONE)
        p = s.render()[0]
        # one envelope of 256 * 1024 / CLOCK s, then silence
        self.assertAlmostEqual(len(p['samples']) / float(sound.RATE), 0.1465, delta=0.011)
        self.assertGreater(peak(p['samples'][:2000]), 8 * peak(p['samples'][-1500:]))
        self.assertFalse(p['on'])

    def test_the_mixer_off(self):
        s = sound.Speaker()
        s.play(bytes([0, 254, 7, 0x3f, 8, 0, 16, 10]))
        self.assertEqual(peak(s.render()[0]['samples']), 0)

    def test_registers_kept_between_plays(self):
        s = sound.Speaker()
        s.play(bytes([0, 254, 7, 0x3e, 8, 15]))
        s.play(bytes([16, 50]))
        a, b = s.render()
        self.assertEqual((len(a['samples']), a['on'], b['on']), (0, True, True))
        self.assertAlmostEqual(hz(b['samples']), 440, delta=3)

    def test_refused(self):
        s = sound.Speaker()
        for bad in (b'\x07', bytes([17, 0])):
            self.assertRaises(sound.SoundError, s.play, bad)
        self.assertEqual(s.plays, [])

    def test_a_wav_for_each_sound(self):
        with tempfile.TemporaryDirectory() as d:
            s = sound.Speaker(os.path.join(d, 'snd'))
            s.play(STONE)
            s.play(bytes([0, 254, 7, 0x3e, 8, 15, 16, 10, 8, 0]))
            self.assertEqual(sorted(os.listdir(s.dir)), ['sound_0001.wav', 'sound_0002.wav'])
            with wave.open(s.plays[1]['wav']) as w:
                self.assertEqual((w.getframerate(), w.getnframes()), (sound.RATE, sound.RATE // 10))
                got = array.array('h', w.readframes(w.getnframes()))
            if sys.byteorder == 'big':
                got.byteswap()
            self.assertEqual(got, s.plays[1]['samples'])

    def test_the_clock_is_the_note_table_s(self):
        """DERIVED: note_data/4's periods are round(CLOCK / 16 f)"""
        import gog_esp
        t = gog_esp.text('KE_SOUND.ESP')
        rows = [int(a + b, 16) for a, b in re.findall(
            r'note_data\([1-8], *\d+,16#"(\w\w)",16#"(\w\w)"\)', t)]
        self.assertEqual(len(rows), 96)
        tuned = [440 * 2 ** (k / 12.0) for k in range(-60, 60)]

        def fits(clock):
            ps = {round(clock / 16 / f) for f in tuned}
            return sum(p in ps for p in rows)
        self.assertEqual(fits(sound.CLOCK), 93)
        self.assertLess(max(fits(1.92e6), fits(2e6)), 40)


class TheCspMusic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.music = sound.csp_music()

    def plays(self, name, *args):
        import csp_impl as I
        self.m.sound = sound.Speaker()
        I.send(self.m, self.music, name, list(args))
        return [p['data'].hex() for p in self.m.sound.plays]

    def test_effects(self):
        # HELD: as_music's own data and loops; the counts OBSERVED
        got = {n: len(self.plays(n)) for n in sound.EFFECTS}
        self.assertEqual(got, dict(beep=1, bang=1, bomb=1, don=1, keen=113, rkeen=113,
                                   sairen=11, sairen1=11, jet=243))
        self.assertEqual(self.plays('bang'), ['060f0707081009100a100c100d00'])

    def test_the_siren(self):
        import csp_impl as I
        self.m.sound = s = sound.Speaker()
        I.send(self.m, self.music, 'sairen', [])
        p = s.render()
        self.assertEqual([x['waited'] for x in p[:10]], [0.56] * 10)
        # the low periods 0xaa and 0xd6 in turn
        self.assertEqual([x['data'][1] for x in p[:4]], [0xaa, 0xd6, 0xaa, 0xd6])

    def test_a_tune(self):
        import csp_impl as I
        self.m.sound = s = sound.Speaker()
        I.send(self.m, self.music, 'set_default', [])
        I.send(self.m, self.music, 'auto_play', [sound.tune(
            [(n, None, None, 4) for n in sound.SCALE] + [(4,), ('do4', 'mi4', 'so4', 1)])])
        p = s.render()
        low = [x['data'][1] | x['data'][3] << 8 for x in p]
        self.assertEqual(low[5], 254)               # ra4 = A, 440 Hz
        self.assertEqual(low[:8], sorted(low[:8], reverse=True))
        self.assertEqual([round(x['waited'], 2) for x in p[:10]], [0.24] * 9 + [0.96])
        self.assertLess(peak(p[8]['samples'][-2000:]), 100)     # the pause
        self.assertGreater(peak(p[5]['samples'][-2000:]), 1000)


class GogsEditor(unittest.TestCase):
    def test_a_440(self):
        """the held `Sound` editor: its faders set, the right button plays"""
        p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'gog_esp.py'), 'run', '--report',
                            '--route', 'sound'], capture_output=True, text=True, timeout=300)
        lines = p.stdout.splitlines()
        self.assertIn('stop: would suspend: no process is ready: <simpos##process> is suspended', lines, p.stderr[-800:])
        rep = json.loads([x for x in lines if x.startswith('report: ')][0][8:])
        self.assertEqual(rep['stages'], ['menu', 'sound', 's_set', 's_play', 's_store', 's_file'])
        first, played, whole = (bytes.fromhex(x) for x in rep['sounds'])
        self.assertEqual((len(first), len(played), len(whole)), (68, 40, 68))
        self.assertEqual(whole[:34], played[:34])               # stored, then played from the array
        s = sound.Speaker()
        s.play(played)
        r = s.render()[0]
        self.assertAlmostEqual(r['waited'], 0.86, places=6)
        self.assertAlmostEqual(hz(r['samples']), 440, delta=3)


if __name__ == '__main__':
    unittest.main()
