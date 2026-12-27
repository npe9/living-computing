# aligndp (IFS No.55): sequence alignment by 3-D dynamic programming

aligndp (`exper-apps/pimos/aligndp.tar.Z`, ICOT 1992) aligns protein
sequences three at a time on a pipeline of KL1 processes, one for each node
of a 57 x 57 x 57 grid. Its KL1 half (8 `.kl1`) runs on PIMOS; its ESP half
(`dna3d.esp`, `user##dpmatch_display`) shows the alignments in colour on
the PSI, linked by PIMOS's string I/O (dp_color.kl1:57). Code:
`psi/aligndp.py` on the shared runner ([pimos_esp.md](pimos_esp.md)); test
`psi/test_aligndp.py`; tape `psi/pimos_esp_tapes/aligndp.json`.

**State: RUNS-NO-ORACLE to its documented session's end (2026-12-26).** The
archive prints no result.

    pypy3 -I psi/aligndp.py install PROMPT.pkl aligndp.json
    pypy3 -I psi/aligndp.py live PROMPT.pkl aligndp.json --heap 30000000 --budget 4000000000

## The session (DEMO)

INSTALL 2(3) compiles, relinks and unloads the eight modules
(`DEMO_TDN.exe`, the name setup.com loads; INSTALL says "dp_color.exe").
Then, in the Listener, `take("setup.com").`, `gc.`, `dp.`: PIMOS's INPUT and
OUTPUT windows and the ESP window open (`aligndp_1_windows.png`); RETURN at
"START PROGRAM>" makes the grid (`_2_grid`); RETURN at "START ALIGNMENT>"
runs the six held triples (`_3_alignments`), costs -328, -228, -175, -248,
-362, -183; `q` at "END>" ends it and "then, disappear DEMO windows"
(`_4_end`). `3DP_RESULT.TMP` holds the same alignments.

test_alignments checks each one against the held input: three whole
sequences, in order, of one length, with no column of gaps only. That they
are optimal is not checked.

The machine here is one processor where the demo had 64, so its times are
not comparable.

## What was missing

- **The model** (`ref/pimm/pimm.py`): `Goal@priority(*, P)` with P not yet
  bound (makeGrid.kl1 getPri/5) was refused; it waits, as VPIM's does.
- **The ESP half**, app-local (pimos_esp.md): the colour window, the class
  object `#font_13`, a window at (0, 0) when it gives no position.
- **The windows' end.** DEMO's "then, disappear DEMO windows" is PRINTED
  evidence on the open question of [mendels_drives.md](mendels_drives.md)
  "The closed PIMOS windows": the held pimfep takes no window down when
  PIMOS closes it, and nothing held kills the ESP window. Here the windows a
  process made go when the process ends (INFERENCE, one rule that covers
  all three), in this package only.
