#!/usr/bin/env python3
"""The PSI's speaker: `:play(SoundGenerator, Data)` as a WAV file
(sound_generator play/2, 2026-12-27; psi/readme/sound.md).

    python3 -I psi/sound.py csp [NAME ...] [--dir DIR]   play the held CSP's
        music (pimmcsp##csp_music) on kl0: each NAME one of its methods
        without arguments (bang bomb keen rkeen mkeen sairen sairen1 jet
        don beep), or `tune` (an OURS tune through its auto_play/2)
    python3 -I psi/sound.py render HEX OUT.wav           one Data string

Any run that plays (GOG, the CSP, tools/simpos_live.py) keeps its sounds in
memory (Machine.sound.plays) and writes one WAV per play, sound_NNNN.wav,
when $SIMPOS_SOUND_DIR (or Machine.sound.dir) names a directory.

WHAT IS HELD.  SIMPOS's class is lost and no document describes it.  Its
two held callers send an 8-bit string of byte pairs, {number, value}:
  - gog-esp KE_SOUND.ESP slot_to_temp/1 (0-15, then `16,8`, then 8, 9, 10
    with 0) and DISPB2.ESP put_dachaku_on/1, whose comments name the
    numbers: 6 "Noise Frequency", 7 "Sound Mixer Channel A,B,C", 8 / 9 / 10
    "Channel A / B / C Volume", 12 "Envelope Frequency (Raugh)", 13
    "Envelope Type";
  - pimmcsp##as_music (set_tone/3 bytes 1 and 3, set_noise_frequency 13,
    set_sound_mixer 15, set_envelope_1 23, set_envelope_2 25,
    set_envelope_type 27, set_tempo 33 of the same 34 bytes).
WHAT IS DERIVED.  Numbers 0-15 with those names are the sixteen registers of
the AY-3-8910 family (a programmable sound generator), whose public data
sheet gives the rest of the behaviour below.  Its clock: 93 of the 96
periods of KE_SOUND.ESP's note_data/4 are round(CLOCK / (16 f)) for equal
temperament at A = 440 Hz with CLOCK = 1.7897725 MHz (18 with 1.92 MHz, 31
with 2 MHz); note_data(5,3) = 254 and as_music's jihou_ra4a (the time
signal's A) = 254, both 440 Hz.
WHAT IS INFERRED.  Number 16 is no register: a wait, in 1/100 s.
KE_SOUND.ESP calls its value "note_on time" and fits the envelope to it by
`Tim * 7500.0 / 100.0` (CLOCK / 256 is 6,991 a second, the unit of the
envelope period); as_music's setter is set_tempo_msec/2; its sairen/1 (the
ambulance's two tones) holds each for 56, 0.56 s.
WHAT IS OURS.  play/2 returns at once; the sounds are taken to follow each
other in the order played, the chip keeping its registers and its phase
between them.  A sound's WAV ends with its data, or when a decaying
envelope has reached 0; a tone the data leaves on is cut there (`on` in the
play's record) where the speaker would have gone on.  The three channels
are mixed equally, 3 dB a volume step, with a DC block.  A number above 16
refuses.
"""
import array
import os
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
CLOCK = 1789772.5       # Hz, DERIVED (above)
WAIT = 16               # INFERENCE: not a register
WAIT_S = 0.01           # INFERENCE: its unit, seconds
RATE = 44100            # OURS: the WAV's
TAIL_S = 10.0           # OURS: the longest decay waited for (one envelope is at most 9.4 s)
LEVEL = [0.0] + [2.0 ** ((v - 15) / 2.0) for v in range(1, 16)]


class SoundError(Exception):
    pass


def pairs(data):
    if len(data) % 2:
        raise SoundError('play/2: %d bytes, not {number, value} pairs' % len(data))
    out = [(data[i], data[i + 1]) for i in range(0, len(data), 2)]
    for r, v in out:
        if not 0 <= r <= WAIT or not 0 <= v <= 255:
            raise SoundError('play/2: {%d, %d}: no such register or value' % (r, v))
    return out


class Chip:
    """The sound generator's registers and phases (AY-3-8910 data sheet)."""

    def __init__(self):
        self.r = [0] * 16
        self.phase = [0.0, 0.0, 0.0]
        self.noise_phase = 0.0
        self.lfsr = 1
        self.env = 0.0          # envelope steps (1/16 cycle) since register 13 was written
        self.x = self.y = 0.0   # the DC block

    def tone_hz(self, ch):
        p = self.r[2 * ch] | (self.r[2 * ch + 1] & 15) << 8
        return CLOCK / (16.0 * (p or 1))

    def write(self, reg, value):
        self.r[reg] = value
        if reg == 13:
            self.env = 0.0

    def env_level(self):
        n, k = divmod(int(self.env), 16)
        shape = self.r[13] & 15
        cont, att, alt, hold = shape & 8, shape & 4, shape & 2, shape & 1
        if n == 0:
            return k if att else 15 - k
        if not cont:
            return 0
        if hold:
            return 15 if bool(att) != bool(alt) else 0
        up = bool(att) != bool(alt and n % 2)
        return k if up else 15 - k

    def audible(self, ch):
        """Tone or noise let through by the mixer (bits 0-5, 0 = on)."""
        m = self.r[7]
        return not m >> ch & 1 or not m >> (ch + 3) & 1

    def decaying(self):
        """An audible channel still on an envelope that ends at 0."""
        shape = self.r[13] & 15
        ends = not shape & 8 or shape in (9, 15)
        return ends and self.env < 16 and any(
            self.r[8 + c] & 16 and self.audible(c) for c in range(3))

    def still_on(self):
        return any(self.audible(c) and (self.env_level() if self.r[8 + c] & 16 else self.r[8 + c] & 15)
                   for c in range(3))

    def run(self, seconds, out):
        """SECONDS of the present registers appended to OUT (16-bit samples)."""
        r, m = self.r, self.r[7]
        dt = [self.tone_hz(c) / RATE for c in range(3)]
        dn = CLOCK / (16.0 * ((r[6] & 31) or 1)) / RATE
        de = CLOCK / (16.0 * ((r[11] | r[12] << 8) or 1)) / RATE
        ph, vol = self.phase, [r[8 + c] & 31 for c in range(3)]
        for _ in range(int(round(seconds * RATE))):
            self.noise_phase += dn
            while self.noise_phase >= 1.0:
                self.noise_phase -= 1.0
                b = (self.lfsr ^ self.lfsr >> 3) & 1
                self.lfsr = self.lfsr >> 1 | b << 16
            s = 0.0
            for c in (0, 1, 2):
                ph[c] = (ph[c] + dt[c]) % 1.0
                if (m >> c & 1 or ph[c] < 0.5) and (m >> (c + 3) & 1 or self.lfsr & 1):
                    s += LEVEL[self.env_level() if vol[c] & 16 else vol[c]]
            self.env += de
            self.y = s - self.x + 0.999 * self.y
            self.x = s
            out.append(max(-32767, min(32767, int(self.y * 10000))))

    def play(self, data):
        """-> (samples, waited seconds): DATA sent to the chip."""
        out, waited = array.array('h'), 0.0
        for reg, value in pairs(data):
            if reg == WAIT:
                self.run(value * WAIT_S, out)
                waited += value * WAIT_S
            else:
                self.write(reg, value)
        tail = 0.0
        while self.decaying() and tail < TAIL_S:
            self.run(0.01, out)
            tail += 0.01
        return out, waited


def write_wav(path, samples):
    s = array.array('h', samples)
    if sys.byteorder == 'big':
        s.byteswap()
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(s.tobytes())


class Speaker:
    """A run's speaker: .plays, one record per play/2, in order."""

    def __init__(self, directory=None):
        self.dir = directory
        self.plays = []
        self._chip = Chip()
        self._made = 0

    def play(self, data):
        pairs(data)
        self.plays.append(dict(data=bytes(data)))
        if self.dir:
            self.render()

    def render(self):
        """The samples of every play not made yet; a WAV each with .dir."""
        for i in range(self._made, len(self.plays)):
            p = self.plays[i]
            p['samples'], p['waited'] = self._chip.play(p['data'])
            p['on'] = self._chip.still_on()
            if self.dir:
                os.makedirs(self.dir, exist_ok=True)
                p['wav'] = os.path.join(self.dir, 'sound_%04d.wav' % (i + 1))
                write_wav(p['wav'], p['samples'])
        self._made = len(self.plays)
        return self.plays

    def joined(self):
        out = array.array('h')
        for p in self.render():
            out.extend(p['samples'])
        return out


def speaker(m):
    s = getattr(m, 'sound', None)
    if s is None:
        s = m.sound = Speaker(os.environ.get('SIMPOS_SOUND_DIR') or None)
    return s


def older_bytes(kl0, t):
    """`bytes:{V1, ..}` as the 8-bit string `bytes#{V1, ..}` (INFERENCE).
    The held callers write the constant both ways (DISPB2.ESP:415-422 with
    `:`, KE_SOUND.ESP with `#`), and kappa-p io.esp:120 has
    `double_bytes:{0}` where a string is wanted (psi/kappa_p.py takes it as
    the older form of the macro); espc leaves the term it reads."""
    if not isinstance(t, kl0.Vec) or len(t.args) != 3:
        return t
    colon, kind, v = (kl0.deref(a) for a in t.args)
    if (colon, kind) != (kl0.Atom(':'), kl0.Atom('bytes')) or not isinstance(v, kl0.Vec):
        return t
    codes = [kl0.deref(a) for a in v.args]
    if not all(isinstance(c, int) and 0 <= c <= 255 for c in codes):
        return t
    s = kl0.Str('', 8)
    s.set_codes(codes)
    return s


def install(models, kl0):
    """The Machine model of simpos##sound_generator play/2 (kl0.py's table)."""
    def play(m):
        """:play(SoundGenerator, Data).  INTERPOLATED from the held callers
        (gog-esp KE_SOUND.ESP:29, :35, DISPB2.ESP:424; pimmcsp##as_music
        beep/1 @5a, bang/1 @a2): Data an 8-bit string.  The sound itself is
        psi/sound.py's (its header: HELD, DERIVED, INFERENCE, OURS)."""
        s = older_bytes(kl0, kl0.deref(m.x[0]))
        if not isinstance(s, kl0.Str) or s.type != 8:
            raise kl0.Refusal('not stood in', 'sound_generator play/2 of %r (the held callers send an 8-bit string)' % (s,))
        try:
            speaker(m).play(s.code_list())
        except SoundError as e:
            raise kl0.Refusal('not stood in', 'sound_generator %s' % e)
        m.proceed()
    models[('simpos##sound_generator', 'instance', 'play', 2)] = play


# the held CSP's music ------------------------------------------------------

EFFECTS = ('beep', 'bang', 'bomb', 'don', 'keen', 'rkeen', 'sairen', 'sairen1', 'jet')
# OURS, to exercise auto_play/2's three element forms (as_music @783-7df):
# {Note, V, W, N} with V and W unbound sounds one note on the three channels,
# {A, B, C, N} three notes, {N} a pause; N is set_tempo/2's divisor
SCALE = ('do4', 're4', 'mi4', 'fa4', 'so4', 'ra4', 'si4', 'do5')


def csp_music():
    """-> (machine, the held csp_music object) on psi/csp_impl.py's machine."""
    sys.path.insert(0, HERE)
    import csp_impl as I
    import kl0 as K
    m, _psi = I.machine()
    return m, I.send(m, K.ClassRef('pimmcsp##csp_music'), 'create', [K.Var()])[0]


def tune(notes):
    import kl0 as K
    out = K.NIL
    for n in reversed(notes):
        out = K.Cons(K.Vec([K.Var() if x is None else K.Atom(x) if isinstance(x, str) else x for x in n]), out)
    return out


def main(argv):
    if argv[:1] == ['render'] and len(argv) == 3:
        s = Speaker()
        s.play(bytes.fromhex(argv[1]))
        write_wav(argv[2], s.joined())
        return 0
    if argv[:1] != ['csp']:
        print(__doc__)
        return 2
    argv, where = argv[1:], None
    if '--dir' in argv:
        i = argv.index('--dir')
        where = argv[i + 1]
        del argv[i:i + 2]
    sys.path.insert(0, HERE)
    import csp_impl as I
    m, music = csp_music()
    for name in argv or EFFECTS + ('tune',):
        m.sound = sp = Speaker()
        if name == 'tune':
            I.send(m, music, 'set_default', [])
            I.send(m, music, 'auto_play', [tune([(n, None, None, 4) for n in SCALE] + [(4,), ('do4', 'mi4', 'so4', 1)])])
        else:
            I.send(m, music, name, [])
        s = sp.joined()
        print('%-8s %3d plays, %6.2f s' % (name, len(sp.plays), len(s) / float(RATE)))
        if where:
            os.makedirs(where, exist_ok=True)
            write_wav(os.path.join(where, 'csp_%s.wav' % name), s)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
