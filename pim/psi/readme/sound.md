# The PSI's speaker: `sound_generator` play/2 (2026-12-27)

SIMPOS's class `sound_generator` is lost and no document found describes
it. Its two held callers now play: each `:play(SG, Data)` gives a WAV file
on the host.

| piece | file |
|---|---|
| the class | `standin/sound_generator.esp` |
| the chip, the WAV files | `psi/sound.py` |
| test (12) | `psi/test_sound.py` (about 20 s) |
| injections (11, all caught) | `tools/injections/sound.json` |

    SIMPOS_SOUND_DIR=/tmp/snd python3 psi/gog_esp.py run --route sound
    python3 -I psi/sound.py csp --dir /tmp/snd        # the held CSP's music

`$SIMPOS_SOUND_DIR` works for any run on kl0; without it the sounds are
kept in memory only (`Machine.sound.plays`).

## What the data is

An 8-bit string of byte pairs, {number, value}.

| fact | label |
|---|---|
| 6 noise frequency, 7 mixer of channels A, B, C, 8-10 their volumes, 12 the envelope's frequency (rough), 13 its type | HELD: the comments of gog-esp DISPB2.ESP:417-423 |
| 0-5 the three channels' periods, low byte then high | HELD: KE_SOUND.ESP slot_to_temp/1; `pimmcsp##as_music` set_tone/3 |
| these are the registers of the AY-3-8910 family of sound chips, with that chip's behaviour | DERIVED from the numbers, names and ranges; the chip's name is in no held text |
| the clock, 1.7897725 MHz | DERIVED: 93 of the 96 periods of KE_SOUND.ESP's note_data/4 are round(clock / 16 f) for equal temperament at A = 440 Hz (2 MHz fits 31, 1.92 MHz 18) |
| 16 is a wait | INFERENCE: KE_SOUND.ESP's "note_on time", as_music's set_tempo_msec/2 |
| its unit, 1/100 s | INFERENCE: KE_SOUND.ESP fits the envelope to it by `7500.0 / 100.0` (clock / 256 is 6,991 a second); as_music's siren then holds each tone 0.56 s. If wrong, the lengths change and the pitches do not |
| play/2 returns at once and sounds follow each other; a sound's file ends with its data or its envelope; levels, mixing | OURS |

GOG writes the stone's data `bytes:{..}`, not `bytes#{..}`. It is taken as
the same string (INFERENCE: kappa-p writes `double_bytes:{0}` where a string
is wanted; `psi/kappa_p.py` reads it so too).

## What plays

- **GOG** (`gog_esp.md`): the stone's click on each move, with [sound] on,
  as the demo sets it; no sound for a pass.
- **GOG's sound editor**, the item `Sound` of the held `cgs` login.com
  (`--route sound`). The test sets channel A's faders to note A, octave 5,
  and the right button plays 440 Hz. Its array of sounds is
  `celplace_standin/expandable_array.esp`. LOAD and SAVE were not tried.
- **The CSP's music**, `pimmcsp##csp_music` (as_music's compiled code):
  bang, bomb, keen, rkeen, sairen, sairen1, jet, don, beep, and `auto_play`
  on an OURS tune. No held tune was found.

Its data are 8-bit constants with bytes that are no characters.
`librarian.py` read them as text and kl0 refused them; they are now kept as
bytes.

The CSP's own waits (dummy_wait/2) return at once here, so in a joined file
of one effect the gaps between plays are missing (jet, hanabi).

Screens: `gog_esp_22_sound.png`, `gog_esp_23_sound_set.png`.
