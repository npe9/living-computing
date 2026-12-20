# `psi/`: The window system: the framebuffer layer and windows M0 to M7

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 7109-7123 -->
## The window framebuffer layer (`winfb.py`, 2026-11-25)

`winfb.py` is the Python device layer under the planned SIMPOS window
stand-ins (`../docs/simpos/window_environment_plan.md` §4). It is the
reference for the hardware box `../bsv/WinFbBox.bsv`. It provides a 1-bit
1280×1024 frame (MSB leftmost), fill, line, glyph, copy, save/restore and
dump with raster ops, and a text command-stream format that it shares
with the Bluesim bench. The `test_11` font is read from
`../docs/nonlocal/psdpim.tar.Z` FONT.DIR. Every OURS choice is labelled
in its header. `test_winfb.py` (26 tests) pins hand-written facts: edge
masks, overlapping copies, XOR twice erases, save/restore round trips,
and the glyphs of the Login PIMOS prompt. Since window M0/M3/M5 (the
section before) it is reached from the `SIMPOS_MODELS` hook through
`windev.py`, unchanged: the live runs draw with its commands.

<!-- end verbatim -->
<!-- verbatim: psi/README.md@80154f73 lines 3804-4544 -->
### Window M0, M3, M5: the Login PIMOS window drawn by a live run (2026-11-25)

The owner's goal: "keep going until you can connect them", that is, a
picture of the Login PIMOS window that comes from a live run of the
held code, not from a script that types the strings. The plan is
`../docs/simpos/window_environment_plan.md` (§4.1 architecture, §5
milestones); the look is `../docs/simpos/subsystems/window.md` §4.2-4.3.

**Who draws what.**

| layer | file | label | what it does on the route |
|---|---|---|---|
| held code | `pimfep##pimos_login_requester` (pimfep.ptf) | HELD | every send: `create/3` with `{size,{ch,40},{ch,7}}`, `:create(#font,"font:test_11.font",F)`, `set_font/2`, `set_title/2` (its `title_string/1`), `activate/1`, `clear/1`, `show/1`, `putl/2` of its pool prompts and of PIMOS's replies, `read/2`, `getl/2`, `inhibit_echo/1` |
| window stand-in | `standin/standard_io_window.esp` | OURS bodies, HELD selectors | keeps the step 3l/3m state (transcript, history, echo) and hands the drawing to its pane |
| window manager | `standin/window_pane.esp` (new) | OURS (class and body); the look cited per item in its head | rectangles, the 2-dot border, the label strip and rule, glyph positions, wrap, scroll, key#lf/cr, the block cursor of the selected window, erase |
| font | `standin/font.esp` | OURS body, HELD selector; file HELD | `create/3` retrieves the file and asks the device to decode it |
| device | `windev.py` (new), reached by `SIMPOS_MODELS` | OURS | `simpos##bitmap_display` `fill/6`, `glyph/6`, `copy/8`, `line/7`, `load_font/5`, `default_font/4`, `get_size/3`: each one winfb command on one frame per machine, logged |
| frame | `winfb.py` (unchanged) | OURS, frozen | the dots |
| file system | `simpos_fs.py` | placement HELD, directory `>sys>font` and alias `font` OURS | FONT.DIR's seven files under `font:` |

**Why the window manager is ESP.** The plan §4.1 recommends it: the held
classes subclass the window stand-ins and hang demons on their
primaries, so the window logic must be ESP in the inheritance order; and
on the PSI/UX the SIMPOS window manager stayed in SIMPOS and an outside
"window server" only drew (Giho 9106 p86, PROSE). So Python is kept below
the primitive line, and what a live run drew is exactly a winfb command
stream: the test replays the device's log through `winfb.run_stream` and
gets the same frame, which is also what `../bsv/WinFbBox.bsv`'s bench and
the hardware plan's UART consume. One cost, when it was written: espc
refused `X*Y` on two registers, so the pane keeps the cursor's dot
position beside its cell and multiplies by repeated addition. (espc
emits `X*Y` as blt 42 since 2026-11-25, section "espc's register cache
after an overwrite" below; the pane is unchanged.)

**The tests** (`test_espc.py`, class `Window`):

| test | what it pins |
|---|---|
| `test_win_m0_font` | the seven `>sys>font` files; test_11's bytes equal the archive's; `font:test_11.font` → id 0, cell 11×14; `test_11b` → id 1 (same cell, other glyphs: not drawable by the frozen command set); `test_10` → id 2, 10×11; `font:font_13.font` (no file) and `font:csp.icon` (not f822) fail `create/3`; the decoded 'A' is 48 dots |
| `test_win_pane` | a 10×3 pane alone: geometry, the empty frame's dots, the label cut to the strip, wrap, scroll, key#lf/cr, the 0xffff box for a missing code (status MISSING), the cursor erased by xor on deselect, clear, replay, erase to an empty frame |
| `test_win_m5_login_screen` | the live run at three stages (below): place and size, the cursor's cell, the label `Pimos remote login N` (N the process's context number), the text read back from the frame by glyph matching (`windev.read_cells`), nothing drawn outside the window, every command OK, the PBM sha256 and dot count, the stream's replay, the PNG round trip |

The pinned screens (the frame read back; `#` is the block cursor):

| stage | keys | text | sha256 (PBM), dots |
|---|---|---|---|
| name | `local` | `Enter FEP node name--------->` / `local` / `Enter your PIMOS user name-->` / `#` | `d134cbfa…`, 5,196 |
| password | `local`, `pimos`, then `sec` without RETURN | the above, `pimos`, `Enter your PIMOS password--->`, `#` | `380d5779…`, 6,265: the same frame as with no password keys, so nothing was echoed |
| login | `local`, `pimos`, `` (3m probe replies) | `Your request is accepted.` / `Login procedure starts.` / `OK. Your initial program starts.` / `` / `Good luck!` / `` / `#` | `c4e83dfd…`, 5,959 |

`python3 -I psi/winshot.py OUTDIR` writes the three PNGs and the bridged
one (1,280×1,024, 1 bit; 1.5-1.8 KB each) and checks them against the pins;
`../docs/simpos/screens/` holds the password screen and the bridged
run's final screen.

**Choices, labelled** (each also in its file):
- OURS: the window is centred on the 1,280×944 screen for the held
  `{position, manipulator}` (no mouse is modelled); the label strip is
  one cell plus 2 dots and drawn in the window's font; glyphs are drawn
  opaque (`copy`); wrap at the last column; an echoed RETURN is a
  newline; kill clears the rectangle (no save areas until M7; since
  M7 it restores what was under it);
  `default_font/4` answers test_11 for a window drawn before
  `set_font/2` (font_13 is not held).
- INFERENCE: key#lf in a string breaks the line and key#cr returns
  (window.md §2.3); output scrolls up one row past the last; the cell is
  the font's space character (TM-115 p16-17, PROSE); a missing font
  file fails `create/3`; the screen is 1,280×944 (TM-785, kl1graph).
- PRINTED-INTERFACE / SCREENSHOT behind the look: border 2 (TM-125 p15),
  margins 1 (TM-125 p16), white windows on the empty screen's dot
  stipple (since 2026-12-11, docs/simpos/interface_evidence.md F4), black
  text, thin borders, the label strip with its rule, the solid block
  cursor (window.md §4.2-4.3).
- The 0x000a at the end of two PIMOS replies (3m's probe texts) is a
  line break, so each is followed by a blank line.

**A compiler fault found on the way.** In `window_pane create/7`,
`Pane!iw := Iw, Pane!ih := Ih, Pane!w := Iw + 6, Pane!h := Ih + Ch + 9`
compiled `Pane!h`'s sum from a register that `put r0, w` (the slot name
of the assignment before it) had just overwritten: espc kept `Ih` cached
in r0 after the slot-name put reused r0. kl0 refused (`add on w`), so it
was not silent here; the pane passed the sizes through a local instead.
The fault was in `espc.py`'s register cache; it is fixed (section
"espc's register cache after an overwrite", below), and `create/7` now
assigns the sizes directly (the local `sizes/3` is gone; the screens'
pins are unchanged).

**Injections, observed** (2026-11-25; each from a backup copy, restored
by copy, `cmp` clean; the full test_espc.py and test_kl0.py run each
time; test_kl0 OK in all):
- W1 (`window_pane` draws every glyph at the row's left edge: putl
  ignoring the cursor), W3 (`windev` keeps a code's low byte: a wrong
  glyph mapping), W5 (a 1-dot border, the plan's M5 injection), W9 (the
  cursor drawn by `set`, never erased): the three live stages and
  `test_win_pane` FAIL, nothing else.
- W2 (the title not drawn): the three live stages FAIL, nothing else.
- W4 (scroll one row early: a scroll off by one): the `login` stage and
  `test_win_pane` FAIL. Only the last stage reaches the last row.
- W6 (the echo drawn with echo inhibited: the password shown): the
  `password` stage FAILS, nothing else.
- W7 (the cell's width and height swapped): `test_win_m0_font`, the
  three stages and `test_win_pane` FAIL.
- W8 (no `font` alias): `test_win_m0_font` ERRORS; the three stages,
  `test_step3l_b8_prompt`, `test_step3m_keyboard` and
  `test_step3m_local_login` FAIL (the requester's `font:create/3` fails,
  so its `initiate/1` does).
- After the step 3n merge, `test_win_m5_bridged_screen` (below) was run
  against W1-W9 with `test_fep_bridge.py`: it FAILS in all but W6, whose
  password is not on the final screen; W8 also fails test_fep_bridge's
  Scripted and Tape tests.

**Census, recomputed row by row** against 9a1a5e52 (MEASURED
2026-11-25, `_G` numbering normalised; no row new or gone), then the
step 3n merge's pins re-run:
- **Six packages:** 319 / 12 / 198, unchanged, no row moved.
- **Plain FEP** and **with recipes:** outcome totals unchanged (806 /
  234 / 411 and 832 / 235 / 384 before the 3n merge; 810 / 238 / 403 and
  837 / 239 / 375 after it, master's own figures). Three rows move their
  stop in each, all backwards and all census artifacts: the login
  requester's `initiate/1`, `goal/1` and `invoke/1` stopped at
  `get_number/2` on their unset context and now stop earlier, at
  `directory retrieve/3: no file system is mounted`, because
  `font:create/3` now reads its file and the census mounts no file
  system. Slot constants 157 → 154 (plain), and with recipes 110 → 107
  before the merge, 111 → 108 after it.
- No census row is moved forward by this work: the window's progress is
  in the `Window` tests, which mount the file system and boot.

**On step 3n's bridged run** (`test_win_m5_bridged_screen`): the
requester logged into real PIMOS (`ref/pimm/pimm.py`) through the held
pimfep, the PIMOS side replayed from the committed tape
`fep_bridge_tapes/login_pwd.json` (`fep_bridge.replay`, about 2 s). The
same window then holds PIMOS's own replies from `login.kl1` (`Login
procedure starts.`, `OK. Your initial program starts.`, `Good luck!`),
not the probe's; the frame differs from the `login` stage only in the
label's number (`Pimos remote login 8`): sha256 `cd57f0ff…`, 5,968 dots.
`../docs/simpos/screens/login_pimos_bridged.png` is that frame, and the
test checks that both committed PNGs decode to their pins. PIMOS's shell
window (`pwd`, `Shell>> `) is still `fep.py`'s, not a PSI window.

**Where it stops.** The window stops where the route stops: the
requester waits for a key after the replies. The PIMOS console (M4:
`pmacs_window` through the held `pimos_window_editor`) needs the wire of
step 3n; the status band, the system menu's mouse and the manipulator are
M6-M7.

### Window M4 and M6: PIMOS's console on the PSI, the status band and the system menu (2026-11-25)

**M4: the console, on real PIMOS.** `fep_bridge.py` now routes a device
PIMOS makes by 104 (create_window) to the PSI, as it routed 601's in step
3n. `BridgeFep.BRIDGED` gains `CREATE_WINDOW`, and the module doc
describes the boundary. One live run (PIMOS on `ref/pimm/pimm.py` from the
link checkpoint, 28 s, 8,626,640 PIMOS instructions, 26 exchanges)
recorded `fep_bridge_tapes/console_pwd.json`. A second run gave the same
exchanges and result byte for byte: it came after merging master, with
the script's extra click. PIMOS's own messages to its console, device 28:

    104 (pmpsi) -> 127 (200, 200, 47, 14) -> 130 "PIMOS CONSOLE"
    -> 132 "font:test_11.font" -> 143 -> 70 x3 -> 112 -> 111 "Shell>> "
    -> 112 x2 -> 110 -> [user: pwd] -> 111 " The value of task:
    directory is ">sys>user>pmpsi" . \n" -> 112 -> 111 "Shell>> "
    -> 112 x2 -> 110 (waits)

The PSI answers `{28, 1}` to each, except the 70s (abort: no reply, as in
fep.py) and the waiting 110. It answers the first 110 with `{28, 1,
"pwd"}`. fep.py answers none of them: its log is empty and nothing is
held.

What runs them on the PSI. HELD:
- `pimfep##pimos_window_process`: create_window/9, create_with_buffer,
  goal/1, window_loop, catch/8, command_loop, tag_catch/9, put/2;
- `pimfep##pimos_window`: kl1_message/2, which disassembles each message
  and refutes it on the editor, then replies;
- `pimfep##pimos_window_editor`: reshape, set_title, set_font/4, show,
  putb/4, flush, getl/3 and getl_from_buffer/3, and carriage_return/1's
  demons.

The new or rewritten stand-ins, with their heads giving each label:
- `pmacs_window` (rewritten): create/3 makes the editor, an
  `editor_text_buffer` and an `editor_command_interpreter`;
  get_interpreter/2, input_data/2, has_been_reshaped/1, flash/1 and
  putl/2 are stood in.
- `editor_text_buffer`: the buffer protocol the held editor sends
  (current_position, input_region, move_to, insert_string, search/5,
  see_position/4, end_of_buffer, delete, reset), with redisplay through
  `window_pane` put_codes/2.
- `buffer_region`: the region's start and finish.
- `editor_command_interpreter`: command_interpret/1 reads requests and
  keys from its input stream. RETURN is the editor's carriage_return/1;
  any other key is inserted (Pmacs's bindings are lost, gap G6; this
  minimal set is OURS).
- `pmacs_request`: put/2's `{kl1_message, {Msg}}`.

Small stand-in additions:
- `standard_editor` carriage_return/1 (INFERENCE: a line end at the point);
- `with_lock` lock_with_hook/1 and unlock_with_hook/1 (INTERPOLATED);
- `process` catch/8 (INTERPOLATED from pimos_window_process $or$1/3).

One opcode was added: **blt 69 `not_equal_string`**, KNOWN-PLAINTEXT on
kappa2 `KP_UPT.ESP`:124 and :131 (`69 02 00 00`, `69 01 00 00`), which
set_font/4 needs (157 rows).

A model hazard was found and handled in the stand-in. kl0 stores a vector
in a slot as it is (a list is frozen first since F6-22, 2026-12-20). put/2's
`{Message}` held a variable bound to the message, and the binding was
undone when put/2's process backtracked: kl1_message/2 was sent an
unbound message (OBSERVED). `pmacs_request` keeps the one argument in a
slot of its own; injection J9 puts the bug back.

**M6: the chrome.** All OURS in look and event form, with the sources in
the files' heads:
- `status_band` (new): the black band on the frame's rows 944-1023, with
  `USER : pmpsi` and `SIMPOS Version V7`. A white box names the selected
  window `<class>/<n>`. `pimos_window` shows as `pmacs_window/N`, the
  stand-in's class name (OURS). Since 2026-12-11 (decision D2 of
  docs/simpos/interface_evidence.md) the box shows the window's label
  (title) when it has one, as 2.x does, and `<class>/<n>` otherwise.
- `menu_pane` (new): the SYSTEM MENU, opened by `{mouse, rr, X, Y}` with
  its top-left at the mouse. It shows two columns of the held login.com's
  7 + 3 items. `{move, X, Y}` boxes the item under the mouse with an
  exclusive_or rectangle, so it erases exactly. `{mouse, l, X, Y}` on an
  item closes the menu and starts the program; on a window, it selects it.
- The coordinator keeps the windows, the mouse (starting at 640, 472) and
  the open menu. A window opened with `{position, manipulator}` is
  centred on the mouse (`window_pane`). At the start position this is the
  old centred place, so step 3m's pins hold.

The bridge's user is now a taped script (`fep_bridge.py`: JSON events
`['mouse', B, X, Y]`, `['move', X, Y]`, `['key', C]`). It has two batches:
- the login: the menu at (640, 560), the item at (978, 605), the three
  answers;
- the shell: a click in the login window, then in the console, then
  `pwd` RETURN. It is given at the first quiet exchange after the
  console's 110.

`replay` uses a tape's own script. `login_pwd.json`, which has none, gets
step 3m's menu select.

**Tests** (`test_espc.py` `Window`, `test_fep_bridge.py` `Console`):
- `test_win_m4_console`:
  - the console's geometry (200, 200, 523 x 219 dots, 47 x 14 cells);
  - its font object (`font:test_11.font`);
  - its text read back from the frame: `PIMOS CONSOLE`, `Shell>> pwd`,
    the answer (wrapped at 47 columns), `Shell>> ` and the cursor;
  - the login window untouched;
  - the band and box `pmacs_window/2`;
  - the script, sha256 `f9da0fe2…` with 110,676 dots, the command-stream
    replay and the PNG round trip.
- `test_win_m6_selection`: the same run with the console click left out.
  The keys go to the requester, the console's 110 is never answered, and
  the requester exits.
- `test_win_m6_system_menu`:
  - the menu's geometry, title and every item read back;
  - the box is exactly a 1-dot rectangle, 662 dots of difference;
  - moving off restores the open-menu frame;
  - a click on the item starts the requester at (755, 544) and clears the
    menu.
- The M5 tests: every pin is +97,756 dots (the band), and the frames with
  the band's rows cleared still equal M5's pins.
- `Console.test_replay`: PIMOS's messages to device 28 and the PSI's
  answers, in order.
- `winshot.py` writes `../docs/simpos/screens/pimos_console.png` and
  `system_menu.png`, and re-renders the two login PNGs.

**Injections, OBSERVED** (the list is in `test_win_m4_console`'s header):

| | injection | fails |
|---|---|---|
| J1 | blt 69 always fails | M4, Console replay, test_kl0 |
| J2 | set_font/2 drops the font | M4 only (ERROR), by the font-object check; the dots alone cannot show it |
| J3 | get_interpreter/2 answers the editor | M4, selection, replay |
| J4 | no line end on RETURN | M4, replay |
| J5 | mouse#l a no-op | selection |
| J6 | mouse#l selects the newest window | selection |
| J7 | box by `set` | menu |
| J8 | band 40 rows | every window pin |
| J9 | vector argument back | M4, selection, replay |

**Census, row by row** against the branch base 9031ff05:
- six packages: unchanged.
- FEP: 1,468 → 1,483 rows, 810 / 238 / 403 → 821 / 239 / 406.
  - The 15 new rows are methods inherited from stand-ins (with_lock's
    hooks in three tables; pmacs_window's new methods in `pimos_window`).
  - No row moves down: `pimos_window` activate/1, show/1 and flash/1 stay
    success, because a window not made by create/3 is not drawn.
- With recipes: 837 / 239 / 375 → 852 / 241 / 373.
  - `pimos_window_editor` getl/3 and carriage_return/1 go refused →
    success.
  - `pimos_window_process` goal/1 and invoke/1 now wait in the
    interpreter's get.
  - Six editor rows move on to the census's unset output stream.
  - The pins and their account are in `test_fep_census`,
    `test_step3f_census_recipes` and `test_step3i_census_order`.

**Not done** (the date, create/kill and the save areas are done since,
in the next section):
- the box's class name for held subclasses;
- Pmacs's real key bindings.

### Window M6's rest and M7's save areas (2026-11-25)

**M7, save areas.** A pop-up saves the dots under it and restores them
when it closes; until now it cleared its rectangle.
- `windev.py` gains `simpos##bitmap_display` `save/7` (Id, X, Y, W, H,
  Base) and `restore/3` (Id, Op). Each is one command of winfb's frozen
  set, which `../bsv/WinFbBox.bsv` already runs in lockstep (its bench's
  `save_restore` stream), so a live run's stream still replays on both.
- `standin/save_memory.esp` (new, OURS) picks the slot (the lowest free of
  16) and the base (first fit in winfb's 65,536 words, ceil(w/16) words a
  row). It checks no limit: an area past the end, or a seventeenth, goes
  to the device, which refuses it (BADSAVE, a kl0 Refusal). Running out
  is loud, never a silent clear. An area is the list [Id, Base, Size]: a
  vector stored in a slot would lose its bindings on backtracking (the J9
  hazard, below).
- `menu_pane` and `window_pane` save before they draw and restore on
  erase. Basis: PROSE TM-225 p10 and TM-126 p5 (window.md §4.1), a hidden
  window's image kept in a per-window save area in bitmap memory. What a
  covered window writes while covered is lost on the restore: no output
  permission is modelled (OURS).
- The panes are not clipped, so the selected window's exclusive_or
  cursor is taken off before a new pane is drawn (coordinator
  `cursor_aside/1`, OURS). Otherwise it would be saved under the new
  window and later toggled over it (injection R4).
- Not done: restacking, the manipulator (HIDE/SHOW, MOVE, RESHAPE), and
  output permission.

**M6, the date.** The band's second row ends with `20-May-93 Thursday
00:00:00`, right-aligned 8 dots from the frame's edge.
- The form `DD-Mon-YY Weekday hh:mm:ss` is SCREENSHOT: TM-153 PDF p28
  (row 2 right, `25-Jan-86 Saturday 13:01:36`), TM-115 p25 and FSTJ
  26(1) p99. The other months' and days' spellings are INFERENCE.
- The source is the PSI's `date_time`. Its class slots now start at day
  33742, the same OURS value as `ref/pimm/fep.py` DATE (PIMOS's banner
  date, days from 01-Jan-1901), and time 0. The real FEP was the PSI, so
  PIMOS's date and the PSI's are one clock. No clock runs on kl0, so the
  date is the same in every run and in every tape replay.
- `date_time` gains `create/2`, `set_count/3` and `get_value/8`,
  INTERPOLATED from the held sends in cil `src/ms_ist.esp:735-742`
  (HELD-SOURCE). The Gregorian calendar is OURS; the eighth argument (the
  milliseconds) is INFERENCE. espc has no immediate over 255 and no
  register divisor, so the constants are facts and the quotients are
  counted by subtraction.
- Every frame with the band has 941 dots fewer than before. The tests
  check that with the date's rectangle set black again each frame equals
  its pin from before the date (`assert_date`; the `M6_*` pins). The M4
  tape's recorded screen is that earlier frame.

**M6, SWAPPED and spool: not drawn.** The screenshots show them on row 1
right: TM-153 p28 (`SWAPPED` an inverse box, `spool` boxed), FSTJ p99
(both inverse) and Giho 8609 p16. No source read says what turns either
on or off (window.md §4.2, shell.md §4.4, notes/ipsj.md, notes/tm115.md,
the plan §3; searched 2026-11-25). With no state to draw them from, and
no swapping or spooler modelled, they stay out (`status_band.esp`'s
head).

**M6, create and kill from the system menu** (`coordinator.esp`'s head).
- Choosing an item whose program already has a window opens a pop-up at
  the mouse, titled with the item's label, with `create` and `kill`.
  SCREENSHOT simpos.wmv@49-60 (titled `file_manipulator`, `create`,
  `k…`) and prolog.wmv@14-15 (`WHICH ?`, `create`, `kill`); the sequence
  is INFERENCE (subsystems/notes/video.md §3).
- That the pop-up comes only when the program already has a window is
  INFERENCE, from `WHICH ?` and the video's `file_manipulator_2`. So the
  first choice starts the program at once, as before, and the M4 tape's
  path and pins are unchanged.
- `create`: the next left click is one corner. Each `{move}` redraws the
  outline from that corner to the mouse, a 1-dot exclusive_or rectangle.
  The next left click is the other corner: the outline is erased and the
  program started. Its window, made with `{position, manipulator}`, takes
  the outline's top-left (`window_pane` `placement/3`). Two corners as
  TM-125 p8's RESHAPE (PRINTED-INTERFACE). The held requester fixes its
  own size, so the swept size is not used (OURS).
- `kill`: the newest process started from that item that has a window is
  exterminated, and its windows killed. Each restores what it covered.
- The right button cancels a sweep.
- `menu_pane`: a title wider than the columns widens the last column
  (OURS; the pop-up's title is wider than `create`).

**Open, found by probes (not in a test); both FIXED in the next section
(window M7), and now pinned:**
- After `create`, keys go first to the OLDER requester: it already waits
  in get/2 on the coordinator's one keyboard stream, so the first key of
  `local` reached window 1 and the rest window 2. The created window is
  drawn and placed right, but typing into it is not right yet; per-window
  keyboard streams would fix it. After `kill`, a click in window 1 and
  `local` RETURN reach it. (`test_win_m7_keyboard_focus`.)
- Killing a window that lies under a newer one restores its saved dots
  over the newer window (no restacking or clipping). (`test_win_m7_manip`,
  the kill-under case.)

**espc fails loud on a refused stand-in predicate.** `espc.standins()`
now raises `CompileRefusal('stand-in', ...)` naming the predicate and the
reason. Before, the predicate was dropped and showed only at run time as
"not in the stand-in"; date_time's first `get_value/8` (`/ 3600000`) was
lost that way while this was written. The known refusals, HELD-SOURCE
bodies of `pathname` (`set_substring/4`), are listed in
`espc.KNOWN_STANDIN_REFUSALS`; the test checks that list equals the
refusals exactly. (Nine until 2026-11-26: `e_string`'s and `name`'s
sorts, refused at an if-then-else, compile since `->` does.)

**Tests** (`test_espc.py` `Window`):

| test | what it pins |
|---|---|
| `test_win_m7_save_areas` | the menu opened at (700, 500) over the Login PIMOS window (3,005 set dots under it: border, label, prompt, cursor), closed four ways (off the items; boxed, then outside; clamped at the right edge; an item click whose start refuses), each frame equal to the frame before the open; the save/restore commands; only the window's area left in use; a full-screen save and a seventeenth slot refused (winfb status 4) |
| `test_win_m6_date` | `get_value/8` against Python's calendar at seven counts (day 0, 33742, a leap day of 2000, the last millisecond of a day); the default slots = fep.py's DATE, time 0 |
| `test_win_m6_create_kill` | the pop-up's place, size, title and items; the outline exactly 2w + 2(h - 2) dots of difference; the created frame equal to the one with no moves; the second window at (600, 500) and the band's box `standard_io_window/2`; after kill, the second process dead and the frame the first run's with only its cursor off and the box cleared |
| `test_standin_refusals_loud` | the refusals equal `KNOWN_STANDIN_REFUSALS`; a new one raises |
| the M4, M5 and M6 tests | every band pin moved by -941 dots, accounted by `assert_date` |

Screens (`psi/winshot.py`, pinned, checked by `assert_shots`):
`../docs/simpos/screens/menu_over_window.png`, `create_kill_popup.png`,
`rubber_band.png`; the four earlier ones re-rendered with the date.

**Injections, OBSERVED** (each from a backup copy, restored by copy,
`cmp` clean; `test_espc.py` Window, `test_fep_bridge.py` and
`test_kl0.py` run; the lists are in the tests' heads):

| | injection | fails |
|---|---|---|
| S1 | menu_pane erase clears instead of restoring | M7, create/kill |
| S2 | save_memory always slot 0 | M7, M6 selection, create/kill |
| S3 | restore by exclusive_or | M7, create/kill, test_win_pane, every window pin |
| D1 | calendar from 1900 | the date test, every band pin, M7, create/kill |
| D2 | weekday off by one | every band pin, M7, create/kill |
| R1 | outline edge by set | create/kill only |
| R2 | no shown program found (no pop-up) | create/kill only (ERROR) |
| R3 | placement ignored | create/kill only |
| R4 | cursor_aside a no-op | create/kill only |
| E1 | check_standin_refusals a no-op | the refusal test only (test_espc.py and test_kl0.py run whole) |

### Window M7: the manipulator and keyboard focus (2026-11-25)

**Keyboard focus.** Each `standard_io_window` reads its own input stream
(the `input` slot, unused since step 3m), and the coordinator puts a key
on the selected window's stream (`typed/2`). Basis:
- the selected window has the keyboard (PROSE TM-225 p11, TM-115 p111;
  window.md §2.7, §4.1);
- a window is selected when it is shown (TM-225 p10-11) or by a left
  click on it (PRINTED TR-046 p28, `mouse#l` = visit; PROSE TM-115 p111);
- a selection also brings the window to the top (INFERENCE from TM-225
  p11: the selected window is the top of the stack);
- `select/1` "make it the keyboard (input) window" (PROSE Giho 8609 p19,
  TM-125 p22; window.md §2.1) and TM-126 p7 (the selected window's cursor
  blinks; clicks go to the fully visible window under the mouse).
  The held code was searched for how a program picks the keyboard window
  (`docs/simpos/subsystems/notes/ptf.md`, 2026-11-25). pimfep sends no
  `select/1`. `has_been_selected/1` is a `select_notifier` callback,
  defined by kappa `pbwin` (an after-demon) and paragraph
  `profiler_view_window`. So selection by the user, as modelled, is the
  only path the held FEP route needs. The stand-ins do not send
  `has_been_selected/1` (open).

Until M7 every requester read the coordinator's one keyboard stream, so
after `create` the first key went to the older requester, which was
already waiting in get/2. Keys typed while no window is selected go,
oldest first, to the next window selected (coordinator `type_ahead/2`,
OURS). The step 3m dialogue and the M5 screens need this: they queue all
their keys before the requester shows its window. `pmacs_window` already
had a stream of its own (its interpreter's input).

**The stack** (`coordinator.esp` "THE STACK", OURS). The coordinator's
`windows` list is now the stacking order, top first. Every restack goes
through two new pane methods (`window_pane.esp`):
- `lift/1`: the pane's own dots saved, then what was under it drawn back;
- `lay/1`: what is under it saved, then its own dots drawn back.

They are called top-down and bottom-up, so a pane is always the top one
on the screen when its dots are saved. This is the mechanism of PROSE
TM-225 p10 and TM-126 p5 (window.md §4.1 "Implementation"): a hidden
window's image is kept in a save area, and restacking copies between the
save areas and the frame. A restack that would change no dot only
reorders the list and sends nothing: this is the case when the window
overlaps none of the windows it passes. So the M4 tape's frames and the
`saves()` logs of the M6/M7 tests are unchanged.

What uses the stack:
- kill: `take_off/2` lifts the windows above, erases the pane and lays
  them back;
- a selection: raises the window;
- `pmacs_window` `drawn_again` (set_font/2, has_been_reshaped/1): peels
  the windows above before it draws the new pane;
- `cursor_aside/1`: leaves alone a selected window that is lifted, whose
  cursor is in its saved dots.

**MOVE** (`window_pane.esp` `move_to/3`, OURS order). The device's
restore draws an area back where it was saved (winfb is frozen, and
`bsv/WinFbBox.bsv` runs it). So the dots go across by a copy in the frame:
1. the pane's dots are saved;
2. the under-area of the old place is drawn back, and kept;
3. what is under the new place is saved;
4. the pane's dots are drawn at the old place and copied to the new one;
5. the moved dots are saved;
6. the old under-area is drawn back again, and the moved dots over it.

`save_memory` gains `put_back/2`, a restore that keeps the area.

**The manipulator** (`coordinator.esp` "THE MANIPULATOR").
- The middle button over a window opens a pop-up titled `WINDOW
  MANIPULATOR` at the mouse, for that window. The items are SHOW, HIDE,
  RESHAPE and MOVE, verbatim from TM-125 p8 (PRINTED-INTERFACE, window.md
  §4.4). The other eight items are not offered.
- That the middle button opens it is OURS. TM-125 puts the manipulator
  on the system menu, but the held login.com has no such item, and adding
  one would change every menu pin. The middle button moves a pimfep
  window (USAGE, window.md §5.3).
- SHOW raises and selects the window.
- HIDE moves it to the bottom of the window list (TM-125 p8). A selected
  window loses its cursor while it is still on top, and the new top
  window is then selected (INFERENCE, TM-225 p11).
- MOVE: an outline of the window's size follows the mouse (exclusive_or,
  as create's), and a left click places its top-left. The window is
  raised, selected and moved with its dots. Then `reshape/5` and the
  callback `has_been_reshaped/1` are sent (window.md §2.1, §2.12: the
  reshape notifier calls it after the geometry is set).
- RESHAPE: two corner clicks with the rubber band (TM-125 p8 "point at
  the top-left and bottom-right corners with the mouse"), then
  `reshape/5` and `has_been_reshaped/1`.

`standard_io_window` gains `reshape/5` (USAGE selector, window.md §2.1)
and `has_been_reshaped/1` (OURS bodies). When the kept rectangle is not
the pane's, the pane is made again there: as many cells of the font as
fit (at least 1 x 1), the title, the transcript's lines oldest first, and
the cursor if selected. The echoed codes are not in the transcript, so a
typed line is lost on a RESHAPE (OURS). On `pmacs_window`, the held-route
stand-ins `reshape/5` and `has_been_reshaped/1` redraw the buffer at the
new place. Its text size is not changed (open).

**espc fails loud on a swallowed head** (`espc.compile_text`:
`source_refusals`, `swallowed_heads`). A comment line could eat a
clause's head, and the body then compiled with no complaint:
- in the method part, it read as a local clause outside the local part,
  which the parser dropped into `unparsed`, reported nowhere;
- in the local part, it read as a clause headed by `','/2`, or, for a body
  of one goal, as a fact.

`compile_text` now refuses (CompileRefusal `source`) on three things:
- any item the parser dropped;
- a clause headed by a control construct (`BODY_ONLY_HEADS`);
- a comment line that ends as a clause head does (`:-`, `:- !,`) and is
  followed by an indented line of code (`SWALLOWED_HEAD`, a heuristic,
  OURS).

The held programs go through `check()`, which still records such items as
`unparsed source`. Every stand-in and test program compiles unchanged.

**Tests** (`test_espc.py` `Window`):

| test | what it pins |
|---|---|
| `test_win_m7_keyboard_focus` | after `create`, `local` RETURN reaches the new requester only (each window's history; its text read back from the frame); a left click on the older window's uncovered part raises and selects it, and the next line is its own |
| `test_win_m7_manip` | the manipulator's place, title and items; HIDE equals a frame built from `two` and `before`; HIDE then SHOW equals `two` exactly; a kill under another window equals a run that never made it, with the same line typed; MOVE of the top window equals a window made there; MOVE of the covered window equals a composed frame; RESHAPE's outline (2w + 2(h - 2) dots), the new pane (35 x 12 cells), its title, transcript and cursor, and outside it the frame with the window gone. After each: save memory holds only the windows' own areas, every command is OK, and the stream replays to the frame |
| `test_win_m7_console_move` | MOVE of PIMOS's console (HELD `pimos_window` on the `pmacs_window` stand-in): `has_been_reshaped/1` makes a new pane, the window's place is (100, 100), and the frame equals the replay's with the console's dots moved; RESHAPE moves it with its size kept |
| `test_espc_swallowed_head` | four swallowed-head forms refused (`source`); the same clause with its head on its own line compiles |

None of the earlier pins moved. The new restacks send nothing to the
device when no dot would change, so the `saves()` logs of
`test_win_m7_save_areas` and every earlier frame are as before. Screens
(`psi/winshot.py`, checked by `assert_shots`):
`../docs/simpos/screens/window_manipulator.png`, `manipulator_hide.png`,
`manipulator_reshape.png`.

**Injections, OBSERVED** (2026-11-26, at the final code): each from a backup copy, restored by copy, `cmp`
clean; `test_espc.py` Window (E2, E3: all of `test_espc.py`),
`test_fep_bridge.py` and `test_kl0.py` run; `test_kl0.py` stayed OK in
each; the lists are in the tests' heads.

| | injection | fails |
|---|---|---|
| F1b | step 3m's keyboard back: one shared stream, the read gated on selection, no type-ahead | keyboard focus, manip |
| F1 | the same with M7's type-ahead kept (it puts each key back on the stream it takes it from) | M4, bridged and login screens, M6 selection, console move, focus, manip; bridge replay and login service |
| F2 | type-ahead a no-op | M4, bridged and login screens, M6 selection, console move; bridge replay and login service |
| F3 | a selection does not raise | focus, manip |
| M1 | lift/1 skips the restore (the plan's injection) | focus, manip |
| M2 | kill lifts nothing (M6's way) | manip only |
| M3 | HIDE lays the window on top | manip only |
| M4 | MOVE leaves the old place's dots | manip, console move |
| M5 | RESHAPE draws no transcript | manip only |
| M6 | no overlap ever found | focus, manip |
| M7 | uncover/3 lifts nothing (no `out` permission) | manip only (the covered-output case) |
| M8 | MOVE and RESHAPE send no has_been_reshaped/1 | console move, manip (its RESHAPE) |
| E2 | source_refusals and swallowed_heads answer [] | swallowed-head test only |
| E3 | swallowed_heads alone answers [] | swallowed-head test only |


**Output to a covered window: permission `out`.** Per-window input made
this reachable: a covered requester reads its queued keys, echoes them
and prompts. A probe drew window 2's prompt over window 1's label. Each
output method of `window_pane` (set_title, put_string, put_code,
put_codes, new_line, clear) now asks the coordinator to uncover the pane
(`uncover/3`: the windows above are lifted if one overlaps it), draws, and
lays them back (`unpeel/2`). The covered part goes into the save areas
above, and only the shown part appears. This is TM-225 p10-11's ② and
TM-125 p6's OUTPUT, the held `permission(out)` (63 USAGE sites, window.md
§4.1). Giving every window this permission is OURS; TM-225's default is
① wait.

**The console** (`test_win_m7_console_move`). After the M4 replay, the
mouse events go straight to the coordinator's `event/2` (OURS harness:
the tape's script is fixed). MOVE of `pimfep##pimos_window` sends
`reshape/5` and `has_been_reshaped/1`. The stand-in redraws the window at
its new place with a new pane, and the frame equals the replay's with the
console's dots moved. RESHAPE moves it and keeps its size.

**Open** (all five done the next day, in the next section):
- the other output permissions (wait, show, notify) and a per-window
  choice of permission;
- a pop-up menu over a covered window that writes: the lifted windows'
  areas would be drawn back under the menu, not over it. No flow does
  this;
- the manipulator's other eight TM-125 p8 items;
- a `pmacs_window` RESHAPE that changes its text size (it moves only);
- `has_been_selected/1` is not sent.

### Window M7's rest: output permission, the other items, has_been_selected/1, Pmacs RESHAPE (2026-11-26)

**Output permission** (`coordinator.esp` "OUTPUT PERMISSION"). A window
now has one of the four permissions of TM-125 p5-6 and TM-225 p10-11
(PROSE; the ATTRIBUTE dialogue lists `out / wait / show / notify`,
SCREENSHOT TM-125 p7 Fig. 4). It is set by the held create option
`permission(P)` (read by `standard_io_window` only: `pmacs_window` reads
no options, and no held Pmacs caller gives one, OURS), by
`set_permission/2` (both stand-ins; USAGE, window.md §2.2, §4.1), or by
the manipulator's PERMISSION item. Each output method of
`window_pane` asks `uncover/3` first. While the window is covered (a
window above overlaps it):
- `out` (②): writes at once; the windows above are lifted (M7's case);
- `wait` (①): the writer's process waits on a stream of its own, held
  in the coordinator's `waiters`, until the window is uncovered or its
  permission becomes `out` or `show`. Every event, selection and kill
  wakes the writers that may now write (`wake/1`);
- `show` (③): the window is raised and selected, then writes. This
  changes the selected window (TM-125 p6), so the next key goes to it;
- `notify` (④): the writer waits, and a temporary window opens at the
  mouse (TM-125 p6-7: the system's "NOTIFY WINDOW"; a temporary window
  appears at the mouse cursor). It offers `wait` and `show` (TM-225's
  "the user chooses ① or ③ by mouse"). Its title is the window's title
  (OURS). Only one pop-up is open at a time: while another is open, or
  a sweep is under way, it waits for the next quiet moment (OURS).

The default stays `out` (OURS, as in M7). TM-225 makes ① wait the
default, but the held FEP route never sets a permission, and `out` keeps
every earlier pin. The coordinator's own process never waits: its
redraws (`has_been_reshaped/1`, a selection's cursor) would deadlock
(OURS). A killed window's waiters are dropped (`remove_window/2`, OURS):
its writer stays suspended, since its output has no pane to go to, and
no notify window is offered for it, so `show` can never select a dead
window.

**A pop-up over a writing window** (psi/readme/open.md "Open" until now). `uncover/3`
lifts an open pop-up first, when it overlaps the pane or a window being
lifted (`menu_pane` `lift/1`, `lay/1`), and lays it back last. So output
under a menu goes into the menu's save area: a temporary window "is never
hidden by an ordinary window" and saves what it covers (PROSE TM-125
p6-7). A sweep's exclusive_or outline is taken off around the write and
drawn again after it, so no text lands in it (OURS).

**The manipulator's items**, in TM-125 p8's order (PRINTED-INTERFACE):
SHOW, HIDE, RESHAPE, MOVE, EXPAND, MENU, PERMISSION, EXIT.
- EXPAND "expand the window size as large as possible but not hide
  another fully shown window". The obstacles are the fully shown
  windows it does not overlap now. The edges go out left, right, up,
  down, each to the nearest obstacle or the screen's edge (OURS order).
  Then it is raised, selected and reshaped as by RESHAPE.
- MENU "select the window using the submenu of windows list": a pop-up
  titled `WINDOWS` (OURS), each window by its title, top first. The
  chosen window is selected (and so raised).
- PERMISSION "reset the window output permission by sub-menu": `out`,
  `wait`, `show`, `notify`.
- EXIT "exit from window manipulator": closes it.

Not offered, each for want of what it acts on:
- ATTRIBUTE: TM-125 p7 Fig. 4's choice window, with typed values. Choice
  windows are milestone M9 (offered since: "Window M9" below, with
  PERMISSION only, and the manipulator has nine items).
- HARDCOPY: no printer is modelled (window.md §2.2 `hardcopy/2
  (W,laser_printer)`, USAGE).
- SUPERIOR and INFERIOR: they move the "editing base" along the window
  hierarchy. Every window here is the screen's inferior, with none of
  its own.

**`has_been_selected/1`.** `select_window/2` sends it after a window
becomes the selected one, and not again while it stays selected. It is
the select notifier's callback (window.md §2.1, §2.12): kappa `pbwin`'s
after-demon on it proves a SIMPOS primary, and paragraph
`profiler_view_window` defines its own. The stand-ins' primary does
nothing (OURS). A send with no method refuses in kl0, so both window
stand-ins define it.

**Pmacs RESHAPE changes the text size.** `pmacs_window` `reshape/5` with
a size in dots sets the text size to the cells of the window's font
that fit, at least 1 x 1. `has_been_reshaped/1` then draws the window
again at that size, its buffer wrapped to the new width. This is an
INFERENCE: the held `pimos_window_editor` `set_inside_size/5` sets the
text size (@26e) before `has_been_reshaped/1` (@271). PIMOS's own 127
(reshape/7: `set_position/3` and `set_text_size/3`, `$or$1/5` @479-48e)
does not pass through it. `manipulator` in place of the size (the held
`reshape_by_mouse/1`) leaves the text size alone. MOVE sends the pane's
own size, which gives back the same cells.

**Tests** (`test_espc.py` `Window`):

| test | what it pins |
|---|---|
| `test_win_m7_permissions` | the PERMISSION submenu's place and items; each permission set on window 2; with window 2 echoing while a click raises window 1: `wait` gives the frame without the echo, the writer held back, and SHOW then gives the frame of the keys typed on top; `show` gives that frame at once, window 2 selected, the next line its own; `notify` opens the pop-up (place, title, items, pinned screen), `show` gives the typed frame, `wait` the frame without the echo |
| `test_win_m7_popup_over_writer` | the system menu opened in the same batch as the covered echo: the frame equals the menu opened after the echo, and after closing it equals the run without the menu; MOVE's outline over the writing window: the frame equals the outline drawn after the echo |
| `test_win_m7_items` | EXPAND of window 2 moved clear of window 1: (0, 0)-(1280, 544), 115 x 37 cells, the frame outside it composed; MENU's pop-up (place, title, items by title), choosing window 1 equals HIDE of window 2; EXIT gives back the frame |
| `test_win_m7_has_been_selected` | a test class with an after-demon on `has_been_selected/1`: one call on show/1, none on another window's selection, one more on its own, none on a second click |
| `test_win_m7_permission_change` | a writer held back under `wait`, woken when PERMISSION sets `out` (the frame of `out` set before the echo, window 1 still on top) or `show` (window 2 raised and selected); a killed window's waiter dropped, no notify window; the create option `permission(wait)` held, an unknown one gives `out` |
| `test_win_m7_console_move` | (changed) RESHAPE of PIMOS's console to 351 x 251 dots gives 31 x 16 cells, its buffer wrapped at 31 columns |

Pins moved, each accounted in the test's header:
- `test_win_m7_manip`: the manipulator's height 87 -> 151 (eight items;
  167 with nine since window M9's ATTRIBUTE);
  its screen `window_manipulator.png`;
- `test_win_m7_console_move`: RESHAPE's pane 523 x 219 -> 347 x 247;
- the census pins (`test_fep_census`, `test_step3f_census_recipes`,
  `test_step3i_census_order`): 1,483 -> 1,485 rows (success 821 -> 823,
  recipes 852 -> 854), because `pimos_window` inherits `pmacs_window`'s
  new `set_permission/2` and `has_been_selected/1`, both success. This
  fix landed one commit after the M7 commit (d632c677 alone fails the
  three census tests; 906c6ff1 carries it).

No other pin moved. The two tape replays are unchanged, and no exchange
changed, so no live bridge run was made. New screens (`psi/winshot.py`
stages `expand`, `windows`, `notify`):
`../docs/simpos/screens/manipulator_expand.png`,
`manipulator_menu.png`, `notify_window.png`.

**Injections, OBSERVED** (2026-11-26; each from a backup copy, restored
by copy, `cmp` clean; `test_espc.py` Window, `test_fep_bridge.py` and
`test_kl0.py` run; the list is in `test_win_m7_items`'s head):

| | injection | fails |
|---|---|---|
| P1 | `wake/1` a no-op | permissions only |
| P2 | `wait` writes at once | permissions only |
| P3 | `show` neither raises nor selects | permissions only |
| P4 | no notify window | permissions only (ERROR) |
| P5 | the pop-up not lifted | pop-up over writer only |
| P6 | the outline not taken off | pop-up over writer only (after the outline was moved across the echo row: at first it crossed no text and nothing failed) |
| P7 | EXPAND finds no obstacle | items only |
| P8 | no `has_been_selected/1` | has_been_selected only |
| P9 | Pmacs `reshape/5` keeps the text size | console move only |

<!-- end verbatim -->
