# The PIMOS performance meter (src_util/pmeter, 2026-12-18)

`psi/pmeter.py`, `psi/test_pmeter.py`. The meter's PSI half runs from
ICOT's own object code: `paragraph.ptf` (pimosobj.tar.Z) holds every class
of `pimos.tar.Z src_util/pmeter/` (performance_meter, runtime_monitor,
runtime_window, overall_runtime_monitor, p_meter, c_p_meter,
performance_pes, performance_pe, hidden_window, x_performance_meter).
Nothing of it is compiled by espc.

## The manual

pimosman.tar.Z `Eman/e-tuning.tex` §"Performance Meter" (lines 9-111),
PRINTED:
- `pmeter` shows each node on the node configuration diagram, `rmonitor`
  shows each node's operating ratio as a gradation graph, and `amonitor`
  shows the average ratio of all nodes as a bar graph (:14, :47-58).
- rmonitor: "The axis of abscissas is the cycle number, and the axis of
  the ordinates is the node number." If GC occurs, a triangle mark is
  drawn for that node (:34). The graph fills from the left and scrolls
  when it is full (:38).
- The environment variables `pmeter:interval` (default 2,000 ms),
  `pmeter:display` (color/mono; "For monochrome displays, the display
  will be in monochrome mode regardless", :68) and `pmeter:item` (a 3-bit
  string, calculation, transmission, receipt; default 111) (:60-97).
- The two figures, `rmonitor.ps` and `amonitor.ps` (:40-45, :53-58), are
  not held. pimosman.tar.Z has no `.ps` member at all, and no other
  archive under docs/nonlocal has a .ps or .eps file or member of those
  names (366 tar archives searched by member name 2026-12-18; one,
  `icot-other/Museum/FinalEval/GIF/tm1216.tgz`, could not be read). FINDING: the screen's oracle is the text and
  rmon.esp's geometry.

## The route

PIMOS's side is held: `debugger/paragraph/processor/rmonitorio.kl1` makes a
string I/O device of the PSI program `paragraph##performance_meter` (601)
and `rmonitor.kl1` r_monitor:p_meter0/7 sends io 3 (the type: 0 rmonitor,
1 pmeter, 2 amonitor), io 1 (PEx, PEy, Interval, Info, Color), then io 2
for each sample. Each sample is 5 words per PE: idle time high and low,
run time high and low, and a GC flag (filter/6, 105-123). For amonitor it
is 4 per cent values over all PEs (counter2/7).

`psi/pmeter.py` gives a fresh PSI (`fep_bridge.PsiSide`: the stand-in
SIMPOS booted with the held pimfep front end; nothing typed) these
packets, one at a time. The held front end makes the held object, its
nature `pimfep##as_pimos_string_io_device` calls `:io/4`, and the held
`execute/4` answers. The 601 is answered `[1]` and every 620 `[1, ""]`,
which is what fep.py's own stand-in answers (`ref/pimm/fep.py` PMETER), so
the p_chal sweep pins do not move. In a bridged run (`BridgeFep`, psi/kl1dev.py),
the 601 goes to the PSI by the same path. `psi/pmeter.py live LINK.pkl`
ran it on 2026-12-18: PIMOS booted from LINK.pkl, `rmonitor &` typed in its
shell, its own 601 and 620s answered, eight samples drawn.

The live run needed one change of order (pmeter.py LiveSide): packets for
the PSI are delivered before the next alarm is skipped. With
fep_bridge.PimSide as it stands, the run ends in "100 alarms in a row"
with the 601 undelivered. psi/kl1dev.py inherits that order, so
`rmonitor &` in the interactive session is expected to stop there (open
item 2).

## FGCS'88 demonstration 1 (folio 1-7-1, compared 2026-12-27)

The page prints the 64-PE display: PE00 at the bottom left to PE63 at the
top right, a dashed box with its percentage for each, lines between
neighbours, FEP#1 below PE01, #2 below PE05, #3 above PE62, #4 above PE58, and a
default interval of 2 s. The held `pmeter` with 8 x 8 PEs draws 64 plain
boxes, gray by ratio, and six discs: no numbers, percentages, lines or FEP
boxes. FINDING: it is another program (the page's is of 1988; the held one is
PIMOS 3's `src_util/pmeter`), so the page is no oracle for it. Only the interval
agrees (2,000 ms). The page's program is not in the held PIMOS archives (no
`FEP#` label in any member).

## The samples (OURS)

`--samples idle` gives every PE run 0,
which is ratio 0, the white box. `--samples test` is an OURS TEST PATTERN,
not a measurement: PE k at sample c runs ((c + k) mod 10) * 10 + 5 per
cent, and PE 0 has a GC every fourth sample.

The live samples are PIMOS's own, but they are NOT a measurement. Every one
is run 2000, idle 0, so the bar is 100% black while PIMOS waits for input.
`pimm.py` processor_profile logs no idle time, so the whole interval counts
as run time.

## What runs, and how far

| type | result (2026-12-18) |
|---|---|
| rmonitor | Runs. The window is the held size (set_rec_size/6: 16 x 15 cells, 30 cycles, scroll 2). The PE numbers and "100%"/"0%" are in the held tiny_7.font. The legend of ten boxes is drawn, and each sample is a transfer from the legend. GC triangles and scrolling work. Title from `make_title/2`. |
| amonitor | Runs. Bars per cycle (rmon2.esp performance_draw/10) and the legend (idle, GC, receive, send, compute). |
| pmeter | Runs. The node diagram (pmeter.esp init/3). An idle PE stays black: its workrate 0 equals the pool's first value, so nothing is copied (pmeter.esp show_workrate/7, HELD behaviour). |
| over 64 PEs | Stops: `opcode: blt 57 (paragraph##runtime_monitor @97a)`, `move_string_elements/4` (rmon.esp copy_extend_image/4, copy_image_one_line/3). kl0 has no row for it, and espc refuses the same predicates for the same reason. |
| colour | Not reached. `:get_plane_count(#bitmap, N)` is 1 (bitmap.esp), so `execute/4` takes mono whatever Color says (manual :68). |

## Stand-ins added (psi/standin/, SCAFFOLDING, each labelled in its file)

- `as_graphics.esp`:
  - `execute_graphics_command/2`: transfer/7, draw_filled_polygon/4, draw_polygon/4, draw_filled_rectangle/7, draw_rectangle/7.
  - `draw_filled_polygon/5`: a row fill, exact for convex polygons.
  - `save_full_color_image/6` and `restore_full_color_image/6`: the 1-plane layout, Y counted from the window's top. A window that is not shown is read from a surface pane that its kept drawings are replayed into.
- `with_character.esp` (new): the class slot `character_font`, set to `#font_13` (rmon.esp:77-80, TM-115 p41).

FINDING: deciles 3 and 4 look the same on our screen. rmon.esp gives decile 3 the named pattern `dotted` and decile 4 the held words 0000/AAAA. The stand-in's `dotted` (window_pane.esp named/3, its look OURS) has the same rows. The real `dotted` is not known. The held patterns around it run from sparse (decile 1) to one dot in four (decile 4), so a `dotted` lighter than 0000/AAAA would restore the gradation; not changed, as other screens use it.

## Tests (psi/test_pmeter.py, about 25 s)

test_route, test_mono, test_title, test_axes_and_deciles,
test_fill_left_to_right, test_gc_triangle, test_scroll,
test_pool_is_the_legend, test_restore_image. Each test's
property and its manual line are in the file header, together with the
injections OBSERVED.

## Screens (docs/simpos/screens/)

`python3 -I psi/pmeter.py screens DIR` writes:
- `pmeter_1_rmonitor_created.png`
- `pmeter_2_rmonitor_idle.png`
- `pmeter_3_rmonitor_test_pattern.png` (OURS test pattern)
- `pmeter_4_rmonitor_test_pattern_scrolled.png` (OURS test pattern, 31 samples)
- `pmeter_5_amonitor_idle.png`
- `pmeter_6_pmeter_idle.png`

`psi/pmeter.py live LINK.pkl --png FILE` wrote
`pmeter_7_rmonitor_live_not_measured.png`: PIMOS's shell with `rmonitor &`
and the meter it opened (the black bar is the artefact above).

## Open

1. Over 64 PEs: blt 57 `move_string_elements/4` in kl0. It needs an opcode row with a witness: rmon.esp copy_image_one_line/3 is the held source next to its cells.
2. Interactive `rmonitor &`: move LiveSide's order into fep_bridge.PimSide.run (it changes a shared route, so it needs its tapes and the suite rerun).
3. DONE 2026-12-27 on `ref/native` (`src/load.rs`; [`paragraph.md`](paragraph.md), screens `paragraph_13` to `15`). `pimm.py` still logs none.
4. The look of the named pattern `dotted` (the FINDING above).
5. The multi-core demo (MULTICORE.md, ref/native) has no FEP 601 path. Its per-PE counts could feed `MeterRun` as samples. Not done.
