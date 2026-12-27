# `psi/`: celplace (IFS No.57) on PIMOS and SIMPOS together (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). celplace is
ICOT's Parallel Cell Placement Experimental System (1992): standard cells
placed by simulated annealing at many temperatures at once, in KL1; menus,
the VPNR parser and the displays in ESP. Archive
`docs/nonlocal/ifs/exper-apps/pimos/celplace.tar.Z`. The run:
`../celplace.py` on `../app_link.py`; the tape
`../app_tapes/celplace.json`; the test `../test_celplace.py`.

**State: done, RUNS-NO-ORACLE.** The manual's standard sequence
(`manipulate.man`) runs to its end: READ, INITIAL PLACE, ANNEALING and its
two sheets, "hit return key", the energies drawn as they come, DISPLAY,
"remove CELL overlap", "EXIT(modify DB)", SAVE, EXIT. The documents print
measurements of another circuit on 63 temperatures and 4,800 s (`document`
(8)), so there is nothing to match.

| | here |
|---|---|
| circuit | GRID36io, the archive's example: 36 cells, 84 nets |
| temperatures, steps | 15 (2000 to 50), 17,000 |
| PEs, PIMOS instructions | 2; 1,615,194,212 |
| energy at T14 | 27,388: wire length 26,388, overlap 100 (weight 10) |
| after "remove CELL overlap" | 26,188, no penalty |

Two checks that are not oracles, both in the test:

- GRID36io's cells are named in the order of a 6 x 6 grid and each is joined
  to its neighbours. From a random placement the annealing puts all 36 in
  that order. The archive's font for the example (one glyph a cell) then
  spells `FGCS '92 ICOT`.
- The half perimeter of the 84 nets, computed from the saved file, is the
  26,188 the ESP display shows.

![the placement](../../docs/simpos/screens/celplace_3_overlap_removed.png)

## Found in the program

- **It can fail on more PEs.** On 1, 2 and 3 PEs the annealing ends; on 4 it
  stopped once in `an:sublist/4`, given no row at all. INFERENCE: a race in
  the held KL1. At the phase temperature two copies of the state share one
  table of rows (`init.kl1` `new_db`), reading all its keys empties and
  refills it (`get_all_key/3`), and with no lower neighbour the exchange is
  refused before the copy's reader is done (`an1mat1.kl1`
  `reject_exchange/5`). With the exchange made to wait for that reader the
  4 PEs end too; the wait also moves the schedule, so this is not proof.
- After EXIT the KL1 half's window still waits at "hit return key". Typing
  `exit` there (`main.kl1` `wait_user_action/4`, in no document) stops the
  model: `merger output already bound to (2, 0): not decoded`. Not done.

## Set here (OURS)

- `std_cell.init` names GRID36io (INSTALL 3-2 leaves it to the installer).
- Dots of the line styles `broken`, `alternate`, `dashed`; the label's glyph
  widths; the inside units (`celplace_standin/standard_window.esp`, where
  two printed sources disagree).
- LOAD, SET UP (the inspector), ZOOM, "show NET" and "show channel density"
  are not driven.
