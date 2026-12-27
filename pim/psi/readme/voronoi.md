# `psi/`: the Voronoi diagram program (IFS No.20) on PIMOS, GDCC and SIMPOS (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). The program
builds the Voronoi diagram of points in the plane. It is written in GDCC,
ICOT's constraint logic language (IFS No.18), and KL1; its menus and drawing
are ESP. Archives `docs/nonlocal/ifs/kbms-clp/pimos/voronoi.tar.Z` and
`gdcc.tar.gz`. The run: `../voronoi.py` on `../app_link.py`; the tape
`../app_tapes/voronoi.json`; the test `../test_voronoi.py`.

**State: done, RUNS-MATCHES.** INSTALL is followed: GDCC started from its
held objects, `make_voronoi.com` (three `.gdcc` files translated by GDCC, ten
`.kl1`), `voronoi.com` in GDCC's window; then every item of the Menu, to
`end` and GDCC's prompt.

- **The oracle**: the manual's figure `man/Voro-E.eps`, whose source holds
  the ten points and the lines as numbers. Given those points, the program
  draws the same diagram: each of the 16 printed lines is one of its lines.
  The figure is a hand drawing, so its vertices are up to 6 of its units off.
- **Exact check**: the ten vertices inside the window are the true ones,
  computed independently, cut to whole dots.
- "Search" at a point marks the polygon of the nearest of the ten.
- The archive's sample `rnd10` is not used: it is not in the manual's data
  format, and its points lie outside the manual's bounds.

## What it needed

- **PIMOS, a merger's input** (`ref/pimm/pimm.py`, `ref/native`): unified with
  a variable goals already wait on, or itself waited on by a goal. Both were
  refused as not read on the firmware. Now as PDSS (`unify.c`
  `active_unify_stream_hook`) and VPIM (`f_WaitMGHOK`) do it: one goal more
  waits, and unifies the value with the input. IFS row `ppss` stopped at the
  same place.
- **Windows**: `show/1` raises a window already on the screen (TM-125 p16,
  printed); a right click reaches a window being read for clicks; the choice
  sheet's seven-element fields; the line styles `broken` and `dashed`.
- **`linked_simpos`**: `directory/6`, `font` `kill/1`.
