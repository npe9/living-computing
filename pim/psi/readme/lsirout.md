# lsirout (IFS No.58): LSI routing, on PIMOS and SIMPOS together

lsirout (`exper-apps/pimos/lsirout.tar.Z`, ICOT 1992, H. Date) routes
two-terminal nets on a grid; each line segment is a KL1 process. Its KL1
half (10 `.kl1`) runs on PIMOS; its ESP half (`ESP/GRAPHIC.esp`,
`ESP/f_conv.esp`: the display `haisen##canvas`, the converter
`haisen##block_f_conv`) on the PSI, linked by PIMOS's string I/O
(part1.kl1:37). Code: `psi/lsirout.py` on the shared runner
`psi/pimos_esp.py` ([pimos_esp.md](pimos_esp.md)); test
`psi/test_lsirout.py`; tape `psi/pimos_esp_tapes/lsirout.json`.

**State: RUNS-NO-ORACLE to its documented session's end (2026-12-26).**
INSTALL and README print no result.

    pypy3 -I psi/lsirout.py install PROMPT.pkl lsirout.json     # 227,168,907 instructions
    pypy3 -I psi/lsirout.py live PROMPT.pkl lsirout.json --shots ls

## The session (INSTALL)

1. INSTALL 2(2), PIMOS: `cd`, `compile([...])`, `unload([...],"router")` in
   the package `haisen`: 10 of 10 modules, `Unload Succeeded`,
   `router.sav` (123,699 bytes). INSTALL's unload list lacks a comma after
   `part3`; put in (OURS).
2. INSTALL 2(3): `:go(#block_f_conv, ...)` run on the PSI makes
   `block.bin` from the held `blocklist` (40 words, five a block).
3. INSTALL 2(4), in the Listener: `top_level:router(A).` The "Data
   Pathname" sheet opens (`lsirout_1_data_pathname.png`), "do it" with the
   left button; "* SET UP COMPLETED !!" (`_2_set_up`); the middle button
   twice starts the routing; "* ROUTING COMPLETED !!" (`_3_routed`,
   `_4_route`); the middle button twice ends it, and the Listener prints
   `A ={1.606250E-2,1,0,1000}` (`_5_end`, the program's windows gone with
   its process, [pimos_esp.md](pimos_esp.md)): the time in seconds, nets
   routed, not routed, 100.0 % (part3.kl1).

The held data are one net, (2,2) to (0,4), in a spiral of blocks. The
route drawn is (2,2) (2,3) (5,3) (5,0) (0,0) (0,4): test_route checks that
it joins the terminals, crosses no block and bends at neither point of
`pointlist`, so (5,2) is passed straight and (6,0) not at all. That is
the only check on the answer there is.

## What was missing

Nothing in the KL1 half. In the ESP half, all app-local
(`psi/pimos_esp.py`, `psi/pimos_esp_standin/`):

| what | label |
|---|---|
| the colour window (`colour_canvas.esp`; its pairs' meaning from GRAPHIC.esp's own comment) | OURS / INFERENCE |
| `bag` (create/3, add/2, get_contents/2) | INTERPOLATED |
| `binary_file` open/3, new_buffer/3, read/1, get_data/2 | INTERPOLATED |
| `standard_choice_window` option title, show/1, beep/1; `standard_io_buffer` getb/3 | INTERPOLATED |
| `mouse#mm`, the middle button twice, to the selected window | INFERENCE |
| ADAPTER, one held text: the display asked of the colour device instead of `Win!superior` (0 for a top window here); it answers 4 planes, so the program draws in colour | OURS |

The user's left click before each middle double click selects the window
from under the message (OURS): the program empties its input after each
command, so the two are separate actions.

Not run: the map window (`keypad#"5"`), zoom and scrolling, `router/2`
and `/3` (more PEs); the documented session does not use them.
