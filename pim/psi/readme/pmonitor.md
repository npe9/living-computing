# `psi/`: pmonitor on PIMOS and SIMPOS together (2026-12-26)

Part of `psi/`; the index is [`../README.md`](../README.md). pmonitor is
ICOT's KL1 Performance Monitor (1992): a preprocessor makes every goal of a
user's program report itself, a simulator of N nodes (one goal a step each)
runs the report again, and four SIMPOS windows show what each node or goal
did over time. Archive `docs/nonlocal/ifs/exper-apps/pimos/pmonitor.tar.Z`,
read in memory. The runs: `../pmonitor.py` on `../app_link.py`; tapes
`../app_tapes/pmonitor_*.json`; test `../test_pmonitor.py`. (`pmeter.md` is
another program, PIMOS's own meter.)

**State: done, RUNS-MATCHES.** The manual (`Doc/pm.tex`, Japanese) prints one
result, the chart of its figure `graph` (`Doc/graph.ps`, a 1-bit raster).
The chart drawn here has that figure's axis, legend, seven rows and 140
boxes, dot for dot, but for one shift of (1, 2) dots common to all its
patterns (the origin a pattern is counted from).

| drive | what runs | result |
|---|---|---|
| `manual` | the installation and the session of pm.tex: `take`, the user's program through the preprocessor, `pm:do(primes,primes(10,_),1)`, Method, Select, `[do it]`, the chart, the Scroll bar's four buttons, `[quit]` | to its end; the Listener's next prompt; each of the five charts equals the test's own simulator |
| `figure` | `primes(50,_)`, the trace's nodes written as 16 PEs would have them | the manual's figure |

    python3 psi/pmonitor.py live SNAP --drive manual --record psi/app_tapes/pmonitor_manual.json
    python3 psi/pmonitor.py replay psi/app_tapes/pmonitor_figure.json --drive figure

SNAP is `native_pim.py`'s. A live drive takes 10 to 15 s, a replay 3.
Screens: `docs/simpos/screens/pmonitor_{1_start,2_select,3_chart,4_scrolled,5_figure}.png`.

## Which run the figure shows

The manual does not say. `test_pmonitor.py` has the trace of `primes.kl1` and
the archive's simulator written again in Python from their text (OURS); it
gives every chart PIMOS sent, number for number. Of all `primes(N,_)`, N 12
to 169, on 1 to 17, 32 and 64 nodes, with a period of 1 to 7, only
**`primes(50,_)`, period 1, on 14 nodes or more** gives the figure's legend
and boxes; N = 49 already differs. So the figure was made on a machine of 14
PEs or more, 16 the nearest cluster count (INFERENCE).

The node of a goal in the trace is the PIMOS node it ran on
(`current_node/2`), and the cloud machine's memory does not hold 16 emulated
PEs. The `figure` drive therefore runs on one PE and rewrites those numbers
between `sim:freeze` and `sim:reform` (`SIXTEEN` in `../pmonitor.py`, OURS:
the k-th `sift` goes to the node `slb:do/1` gives it). Everything after
that is the archive's. A run on 16 real PEs has not been made.

## What it needed

All of it in this application's own copy of the stand-ins
(`App.standin_adds`, `standin_edits`; `../esp_c_standins.py`), but for the
first row.

| piece | label |
|---|---|
| `app_link.App.senses`: Method, Select and Scroll ask `read_sense/2` for ever, so PIMOS and the PSI never both rest; after four turns of nothing else the user's next action is given, the questions kept and answered after it | OURS |
| the chart's ten colours (`set_color_pair/3`, five pairs) drawn as the figure's five patterns | patterns HELD-DERIVED from the figure; a pair is a pattern: INFERENCE |
| `draw_filled_rectangle/8`'s sixth argument is the width of an outline | INFERENCE from the figure and `scroll_bar.esp` |
| `get_inside_units/3` answers the font's cell where no units were set | INFERENCE from the figure |
| `transfer/8` with six numbers `{0,-1,0,1,0,0}`: a quarter turn clockwise, the block itself erased | INFERENCE from the figure; other matrices refuse |
| a menu longer than its window: the right button shows the next page | OURS; what the user did is not printed |
| `standard_io_window` `create/2`, `read_sense/6`, `get_font/2`, an arc from a negative angle; `get_atom_token/3` fails on a number | INFERENCE (use) |

`pm_kl1.com` names `chart_ctl.kl1`; the archive's file is `chart_ctrl.kl1`,
served under both names.

## What differs from the figures

- The font: SIMPOS's default font_13 is not held, test_11 stands for it, so
  the letters and the margins they set are smaller (figure 13 dots a cell).
- Titles are black on white here, white on black there; a window with no
  title shows its class's name there (`pm_scroll`) and nothing here.
- The Scroll bar's two zoom signs: SIMPOS's ellipses are 1 to 4 dots
  narrower or wider than `window_pane.esp`'s in some rows, and a filled one has an
  outline. The figure `PM_init` is evidence for SIMPOS's own curves; the
  shared stand-in is not changed.
- `rough_dotted`, whose dots `window_pane.esp` had to guess (OURS), is the
  figure's third and fourth level exactly: now HELD-DERIVED.

## Not driven

The bar's own menu (`MOVE`, `ZOOM`, a box dragged by the mouse) and the seven
other charts of the Method menu beyond choosing one.

## Injections, OBSERVED

`tools/injections/pmonitor.json`, 11 of 11 caught, each failure set there.
