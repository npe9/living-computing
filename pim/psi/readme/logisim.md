# `psi/`: LOGISIM (IFS No.59) on PIMOS and SIMPOS together (2026-12-26)

Part of `psi/`; the index is [`../README.md`](../README.md). LOGISIM is
ICOT's parallel logic simulator: Time Warp, in KL1, with a display in ESP.
Archive `docs/nonlocal/ifs/exper-apps/pimos/logisim.tar.Z`. The run:
`../logisim.py` on `../app_link.py`; the tape `../app_tapes/logisim.json`;
the test `../test_logisim.py`.

**State: done, RUNS-NO-ORACLE.** The README's session runs to its end: the
23 KL1 modules compiled by its `compile.com`, `main:simulation.`, the
parameters, "expand start", "simulation start", the results, each display
scrolled, "quit", "really->YES", the windows killed, the Listener's prompt.
No held document prints a run's result (`DOC/docE.tex` has speedups on up to
256 PEs), so there is nothing to match.

| | here |
|---|---|
| circuit | s13207.256d12 (ISCAS'89, a README "prepared circuit") |
| TMax, StkLmt | 400, 20000 (defaults 20000, 50000) |
| messages: all, true, rolled back, killed | 97,335, 97,333, 0, 2 |
| g4665 | x throughout |
| g1246 | x, 0 at 184, 1 at 263 |
| g1894 | x, 0 at 24, 1 at 103 |
| PIMOS instructions | 593,459,367 |

One check that is not an oracle: a run with StkLmt 5000 had printed the same
changes at 103 and 263 before it was stopped (its state was saved and
collected at other times).

- **TMax 400** (OURS): the default needs more heap than the emulator's 40 M
  words on one PE.
- **StkLmt 5000 never ends**: more than 5,000 messages lie at one virtual
  time, so a GVT operation frees nothing and asks for the next. The program's
  own behaviour, not a fault here.
- **The nature line** of `simulation.esp` is switched to the string device as
  its own comment says; the archive ships it set "for test".

## What it needed

- PIMOS: the guard `or` (23:EB) in `ref/pimm` and `ref/native`, and
  `complement` in `ref/native`.
- `as_graphics`: a **canvas**. The trace displays draw in a window that is
  never shown, scroll it and copy the part in view. Such a window now keeps
  its dots (`keep_canvas`, on for `app_link` runs; ICOTEXT's 2000 x 2000 one
  does not fit bitmap memory and stays a list of drawings).
- `as_graphics`: the line style `dotted`; font 0 in a window with a label
  font.
- `as_output`: `move_cursor/3` in dots where the program set 1-dot units
  (`dot_cursor`, on for `app_link` runs); `change_font/2`.
