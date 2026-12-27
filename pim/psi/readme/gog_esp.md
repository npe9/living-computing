# GOG (gog_esp): the eighth SIMPOS-only application (2026-12-10)

GOG, the Go playing game system (sequential version; IFS No.52,
`exper-apps/simpos/gog-esp.tar.Z`, ICOT 1992-93), plays Go on PSI-II
under SIMPOS 7: a board window, game record and clocks, man or computer
on either side, and a demo.

- Code: `psi/gog_esp.py` (compile, install, run, report); the stand-ins
  in `psi/standin/`.
- Test: `psi/test_gog_esp.py`. Injections:
  `tools/injections/gog_esp.json`.
- The archive is read in memory only. Nothing from it is in the
  repository. The test pins ASCII fragments and counts.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-NO-ORACLE from OPERATION.e's start ("CGS" in the system menu)
through a game: DEMO, start, a black move, a white move, black's pass,
[end] and [yes] (OPERATION.e 3, 5, 6.1, 6.3, 6.4).**

- The 19x19 board, the setup and Menu windows and the two clocks are drawn.
  The clocks run on a virtual clock (owner decision 1 below).
- Each move is placed with its last-move mark. The move list (the
  information window) reads "1st move black", "2nd move white", "3rd move
  black pass", "4th move white".
- [end] shows "Really?". [yes] clears the board, and a new game starts
  ("1st move black").
  - The game starts again because of the held code under TM-388 p.43:
    select(start)'s `fail` (MAIN_O_P.ESP:45-47, meant to go back to its
    `repeat`) backtracks into the second primary of demo_taikyoku's
    get_items_list/3. A combined method ORs its primaries, `(p1;p2;..;
    fail)`, and a cut in one primary is local to it. DISPBIG's primary
    answered first; DISPTAI's is tried now, and execute/1 runs on with it.
  - INFERENCE: the PSI did the same, since it is the printed combination
    applied to held code.
  - The route **STOPS** there, waiting for a click (every process waits),
    because OPERATION.e 7's [exit] is in the setup menu, which this replay
    does not show.
- `--route score` (OPERATION.e 6.3, both players pass) gets through
  GOG's life-and-death sort: `Ste>=Ste0` on two `ten` objects
  (SHIKATSU.ESP:1004-1008, sort_fcd2/5's tie break) compares them by
  creation order (owner decision 9, 2026-12-10). It now **STOPS** in the
  strength analysis, `built-in: integer_to_floating_point on 16` at
  `cgs##kyoudo_attribute @823` (from update_family, phase_analysis,
  read_move): the operand is already a float, 16.0 (kl0 prints it as
  16, and blt 6c's model takes integers only). Which of KYOUDO.ESP's six
  integer_to_floating_point/2 calls it is was not traced (not gone
  further).
- **F6 tenth milestone (2026-12-12, decision F6-12):** blt 6c on a float
  gives the float (syspsi NtoSFL's float arm 1356 / 1d63 / 1d68-1d6f puts
  the operand back; ref/psi3/README.md "Tenth milestone"). The score route
  runs through the strength analysis and on to the judgement display, and
  now **STOPS** at `simpos: putf/3: \s of 180` (simpos##pmacs_window @5a2,
  from cgs##information_disp_window:putf/3, read_term, display_taikyoku,
  demo_taikyoku:display_judgement/5): the shared putf/3 stand-in's `\s`
  directive is given the integer 180. A stand-in question (the format's
  meaning for an integer), not a kl0 one; not gone further.
- **F6 eleventh milestone (2026-12-12):** the 180 was meant for
  READTERM.ESP:53 write_mokusu/2's `\3.3~d` (`:putf(W,"\3.3~d\s",[Im,
  moji(moku)])`), which the stand-in did not read as a directive, so the
  `\s` after it took the integer. kwic's held re-implementation
  fncSPutf.esp reads `~` as a modifier (modifier/1, :51) that its
  put_number/6 leaves without effect (put_number_complemental/3, :204),
  and `\N.Md` as the digits cut to M, blanks to N (:193-202). The stand-in
  now does the same (INFERENCE; psi/apps_simpos.py DIRECTIVE). GOG then
  **displays which player has won, as OPERATION.e 6.3 prints**
  (RUNS-MATCHES the text): territory 180.5 / 180.5, komi 5.5, total
  180.5 / 186, "white 5.5 ahead". Then "5th move black", and the demo
  waits for a click on the board (RUNS-NO-ORACLE: OPERATION.e says the
  game is over). Screen `gog_esp_10_score_pass2.png`.

### OPERATION.e 4, 6.2, 7 and 8 (2026-12-26)

- **`--route operation`** (RUNS-NO-ORACLE): after the black and white
  moves, 6.2's [etc] opens the menu (analyze, analyze2, undo, small),
  [undo] takes back white's stone ("2nd move white" again) and white
  plays the same point again; then pass, [end], [yes] (the game starts
  again, decision 8). A second [end] and [yes] bring back the setup
  Menu (start, restart, setup, exit). **FINDING:** 7's [exit] then does
  nothing. The main process waits in `cgs##display_board1 @30c`, from
  `demo_taikyoku:select_input/2 @8`: select_input's *second* primary
  (DISPB1.ESP:114-120), entered on backtracking under TM-388 p.43's OR.
  It reads DISPB1's standard board, which demo creates hidden beside
  DISPBIG's big one (two go_disp_window and two menu_disp_window
  instances), so the visible menu's click goes to a stream no one reads.
  DISPBIG's primary has its own cut (`Obj!big_d_flag=yes,!`,
  DISPBIG.ESP:144), local to it under TM-388. 8's [QUIT] is behind 7.
- **`--route setup`**: OPERATION.e 4's [setup] opens the setup sheet
  (black / white man GOG IGO3 LIA, handicap, boardsize, sound, status,
  remote node, do_it / abort); white: GOG, then [do_it]. set_up/2's
  `repeat` (INITIATE_P.ESP:29-36) runs the items (System Setup shows
  "white: GOG") and kills the sheet. **FINDING:** the process then waits in
  `cgs##initiate_play @2a` again, and 5's [start] is not taken; the same
  backtracking reaches a second set_up read.
- **`--route operation_commit` / `setup_commit`** (OURS, opt-in, for the
  owner question below): `kl0.COMMIT_PRIMARIES` makes a combined method
  commit to the first primary that answers. This is decision 8's
  rejected alternative, and it stays off everywhere else. Two session-only
  models are added on these routes: DISPB1 close_board's unguarded
  `:resign(Buf)` (DISPB1.ESP:72) succeeds on a buffer the process does
  not hold (the as_resource stand-in fails there; psi/cil.py's model,
  INFERENCE from OPERATION.e 7 closing the board), and the class's
  `kill/2` by name (:74, not in the stand-in) succeeds, leaving the
  buffer in the pool (OURS). With them, **the whole of OPERATION.e runs in
  order**: [yes] brings back the setup Menu at once, [exit] closes the
  board back to the GOG menu, [QUIT] ends the program (empty desk); and
  setup (white: GOG), do_it and [start] begin a game in which GOG
  computes white's move and black's click on the centre is taken.

## What runs

- **Compile.** `cgscmp.com`'s list, in order (HELD), gives 227 classes.
  - Every item is read (2026-12-10). LOGOUT.ESP and MONDAIZU.ESP have
    one-backslash strings, and DISPPBMS.esp has 0xFE codes (the reader,
    below).
  - heap_time is compiled twice, and the later copy is kept.
  - 17 predicates are refused (24 before the three files were read), each
    named by `gog_esp.py compile` (7 since 2026-12-15: espc's divide/3 row,
    blt 43, added for CIL, compiles the joseki learning tool gakushu); the `keypad#`
    and `bytes#` constant macros have no held value table (in_window,
    se_sound, se_window).
- **Install** (INSTALL.e, HELD):
  - The package goes in `>sys>user>cgs`, with the CGS item on the
    system menu (login.com).
  - The archive's files are placed there: `suuji.font` and `suuji2.font`
    (already the PSI's font form), and `joseki.dat`, `joseki13ro.dat`
    and `joseki9ro.dat` (text).
  - Two fonts are substituted (OURS): `kanji_28` by `kanji_16`, and
    `font_13` by `test_11`.
- **The session** (`psi/gog_esp.py run`, screens below). The positions
  are MEASURED on the drawn screens. The steps are OPERATION.e 3, 5 and
  6.1, 6.3 and 6.4:
  - menu: the system menu;
  - CGS: the GOG menu;
  - DEMO: the demo's board and windows;
  - start: the setup is left as it is (black man, white man, 19, no
    handicap); the menu turns to pass, save, end and etc, and the clocks
    and "1st move black" appear;
  - a click on the centre: the black stone is placed;
  - a click on the upper right star point: the white stone (6.1);
  - [pass]: black passes (6.3);
  - [end], then [yes] (6.4): see the verdict.
  - `--route score`: the first five, then white's [pass] (6.3).

## Rules and stand-ins added (labels)

### espc and the reader (shared by every app)

- **Macro `when`** (TM-388 p.74, PRINTED: `ve(X,N) => E when
  vector_element(X,N,E)`).
  - The goal goes before the body goal that holds the pattern, or after
    the body for a head argument.
  - Before, it was expanded silently wrong: GOG moji.macro
    `moji(Id) => Kanji when :get(#kanji_dic, Id, Kanji)`.
- **Macro `by` with a `:-` body** (TM-388 p.73-74, PRINTED).
  - The body runs at expansion time on the bank instance's slots. This
    is GOG location.macro's `loc/1` counter.
  - The evaluator is OURS and knows only what these bodies use. It
    refuses anything else.
  - One bank instance per compile unit is an INFERENCE.
- **Bit operators** `/\ \/ xor << >>` (program-e.tex:7197-7201, PRINTED;
  the blt 50-55 rows). Before, they compiled as structures: GOG
  LATEN.ESP:302 and 370 reached `set_string_element/3` holding
  `{\/,...}`.
- **xor_string_elements/5.** A built-in with no witnessed opcode. It is
  lowered to a local loop over `string_element`, `xor/3` and
  `set_string_element` (OURS). The argument order is an INFERENCE from
  LATEN.ESP:47, `xor_string_elements(Pm,0,361,Pm,0)`, "path mark
  clear".
- **The data reader's floats** `D.D` and `D.D^Exp` (program-e.tex:256-258,
  PRINTED). They are in the held joseki.dat.

- **A backslash in a string is a character** (2026-12-10). Before, it
  escaped the next character.
  - PRINTED: program-e.tex:6762, "The double quotation in the string is
    doubled".
  - HELD: LOGOUT.ESP:113-115 `Sc2="/"; .. Sc2="\";` and MONDAIZU.ESP:121-122
    `#"/"`, `#"\"`.
  - MEASURED over the 2,656 ESP files of the census rows: the tokens of 16
    change. In each, the old reading ran a string ending `\"` on past its
    clause (gog-esp, gog-kl1, kwic-esp, kappa2, papyrus, euod, colodex,
    cbcdss; listed in `asm/simpos_census/esplex.py`).
- **0xFE and a printing byte is one character**, code 0x7Exx, JIS row 94,
  a user-defined row (INFERENCE; DISPPBMS.esp:80-90 pairs these codes with
  the box-drawing row in its comments).
  - Before, it was read as U+3013 plus an ASCII byte, so `#"\xfe""` ran on.
  - It is carried as U+E000 plus the low byte (OURS), and espc's
    `jis_code` maps it back.
  - Only DISPPBMS.esp changes (MEASURED, same files).

### Python models

- **library `check_class_id/3`** (INTERPOLATED). Info is 8 for a class
  that `library_utility load/2` has loaded in this session, else 0.
  CGS_START.ESP:26-32 loads the package on the first start.
- **library `get_a_code/7`** (INTERPOLATED; the `i`/`c` and `m` forms
  only). It succeeds when the class answers the method. DISPB2.ESP's
  `has_sound/1` uses it.
- **esp_macro_expander `expand_goals/3`** (INTERPOLATED). A term with no
  operator form is its own expansion; any other term is refused. The
  joseki files hold no operator form (checked).
- **putf.**
  - `\W.Ps` cuts the string to P characters and right-justifies it in W
    columns (INFERENCE). It shows the players' clocks, DISPTAI.ESP.
  - A `\s` with no argument left writes nothing (INFERENCE,
    DISPBIG.ESP:306).

### Stand-ins

- **`standard_multi_column_menu`** (new). Natures as the held
  inheritance names them; `read/2` as standard_menu's (INFERENCE).
- **`as_input_buffer`** (new, TM-115 p41).
  - `read/2` and `read_with_click/3,4` on the window's buffer.
  - `see_buffer/2` peeks at the buffer (INFERENCE from DISPBIG.ESP:156-159
    and 353-358).
- **window_subsystem `add_icon/4`.** The same file registered again under
  its own Id succeeds (INFERENCE). CGS_MAIN.ESP:100-103 and
  DISPB1.ESP:142-145 register `gog.icon` as icon 3 twice.
- **as_graphics.**
  - `draw_line/5,6,7` and `draw_rectangle/5,7` fill in the defaults:
    width 1, solid, exclusive_or. The defaults for `/5` are PRINTED, TM-125
    p17; the rest are INFERENCE.
  - Line style `0` is solid (INFERENCE; DISPCLOCK.ESP:210-218, the clock
    hands).
- **as_standard_io_window `putf/2,3`** go through standard_io_buffer's
  putf (INFERENCE).
- **standard_io_window `get_inside_units/3`.** The inferior form's value;
  a top window's is 1 dot each (INFERENCE; DISPCLOCK.ESP:85).
- **time `plus/3`** (INTERPOLATED; the inverse of minus/3; DISPTAI.ESP:79-82).
- **pmacs_window `get_text_window/2`** (owner decision 7, INFERENCE). An
  inferior pmacs_window's text window is its own text pane: the inferior
  form its buffer is drawn in. For a top window it is refused loudly.
  GOG sends get_inside_size/3, get_cursor_position/3 and clear/1 to it
  (DISPB3.ESP:52-65, 230).
- **as_output `get_cursor_position/3`** (PRINTED-INTERFACE TM-125 p16;
  body OURS): the column and row move_cursor/3 sets.
- **standard_editor.**
  - `execute_command/2` (INFERENCE; DISPB3.ESP:56-59 init_info/2). It
    runs the command the input is bound to, as the interpreter runs a
    typed key, and beeps when the command fails. An unbound input is
    refused loudly.
  - C-l is bound to `recenter/1`, which draws the window again
    (INFERENCE, "sai hyouji").
  - C-n given through execute_command/2 on the last line adds an empty
    line (INFERENCE, DISPB3.ESP:56 "kuuhaku gyou wo tukuru", make empty
    lines; Emacs's next-line). A typed C-n still stops at the last line,
    so window M10's pins (test_win_m10_scroll) stay as they were.
  - pmacs.md §5 gains the execute_command/2 row, and §7 item 6 is
    narrowed to the string form.
- **process `terminate/1` and `release/1`** (selectors PRINTED-INTERFACE
  TM-225 p6; bodies INFERENCE from the held pimmcsp##pseudo_pe_process).
  A suspended or ready process becomes dormant; release makes it
  on_release and gives back its context. chess_clock close/1 sends both
  (CH_CLOCK.ESP:52-54).

### For this session only (`gog_esp.py`, OURS)

- **The virtual clock** (owner decision 1, 2026-12-10). The demo's chess
  clock (CH_CLOCK.ESP:32-62, HELD) loops: an `alarm_watch` one second on,
  then a redraw that reads `:now(#time,..)`.
  - The present time is time's class slot `clock`, in ms, 0 at the start.
  - Each input batch the driver gives is one tick: the time goes 1000 on,
    and each watch whose process waits is woken by the printed stream
    `put/2` on a stream of its own, in the same idle interrupt as the
    input.
  - A watch's `wait/1` returns at once when its time has come; otherwise
    the process `get/2`s on its stream.
  - A tick goes only to a waiting watch whose process is still suspended.
    After `terminate/1` the printed `resume/2` fails, and so would the put.
  - The route gives 5 ticks, so the clock reads 5000 ms.

## Owner decisions (2026-12-10, the recommended options taken)

1. The clock: a virtual clock that the driver advances one tick per input
   (OURS). Done, see above.
2. kanji_28 and font_13: keep the substitution.
3. `\s` past the arguments writes nothing: keep.
4. Line style 0 is solid: keep.
5. xor_string_elements/5's local loop: keep.
6. One macro bank instance per compile unit: keep.
7. pmacs_window `get_text_window/2` is stood in as the window's own text
   window (INFERENCE). Done, see above.

8. [yes] starts the game again (TM-388 p.43's OR combination on held
   code): keep (owner, 2026-12-10, the recommended option; recorded by
   the PAPYRUS milestone).
10. First-argument indexing in espc is its own later milestone (owner,
    2026-12-10, the recommended option; recorded by the PAPYRUS
    milestone).

Taken 2026-12-10 too, by kl0.py's owner (the F6 fifth-milestone agent):

- Item 7: a combined method's primary that espc refused at compile is
  kept in its place among the primaries as a loud refusal (cause
  `compile`, naming the class and the refused construct), reached first
  or on backtracking; a selector whose every primary was refused says
  so instead of `no method` (kl0.py `Machine.with_refused`, OURS). A
  refused before- or after-demon is still left out silently (none met).
  Neither route reaches one: test_route is unchanged, and no census row
  moved (test_csp, test_kl0, test_espc FEP, row by row).
- Decision 9 (a): two objects compare by creation order (kl0.py
  `Machine._collate`, `Instance.serial`; INFERENCE: the tie break only
  needs some fixed order). An object with any other term still refuses.
  The score route's new stop is in the verdict.

## Open decisions (recommendation first)

8. (Taken 2026-12-10: keep, see above.) **[yes] starts the game again** (TM-388 p.43's OR combination on held
   code, see the verdict). Recommend keeping it, since it is the printed
   semantics. Reaching OPERATION.e 7's [exit] would then mean playing on
   through the replay. The alternative is to treat a cut in a primary as
   cutting the later primaries, which TM-388 p.43 does not say.
8b. (2026-12-26, OPEN) **Decision 8 blocks OPERATION.e 4, 7 and 8.**
   Under the printed OR, backtracking enters select_input's DISPB1
   primary, which reads a hidden board, so [exit], [QUIT] and [start]
   after setup are never taken (verdict, "OPERATION.e 4, 6.2, 7 and 8").
   (a) Keep decision 8 and record the FINDING (the present default).
   (b) Make the `_commit` routes the done bar: OPERATION.e (HELD)
   documents these steps working, and with commit they all run.
   Recommend (b) as an opt-in for GOG only, with decision 8 unchanged for
   kl0. That GOG on the PSI behaved like (b) suggests the held binary
   combined methods differently from TM-388 p.43's text, or the session
   differs elsewhere. Neither is known.
9. Taken 2026-12-10 (option (a), above).
10. (Taken 2026-12-10: its own milestone, see above.) **espc has no first-argument indexing** (its header: "the held code
    indexes"). So espc-compiled fact tables and the stand-ins' list
    helpers leave choice points that the PSI's code would not. While
    chasing decision 8, the `fail` first reached the stand-ins' list
    helpers (as_menu appended/3 and others). Adding cuts to those changed
    nothing on GOG's route, so they were left as they were (a CSP step pin
    moved by them). Recommend first-argument indexing in espc as its own
    milestone.

## Screens

`docs/simpos/screens/`:

- `gog_esp_1_menu.png`: the system menu.
- `gog_esp_2_cgs.png`: the GOG menu.
- `gog_esp_3_demo.png`: the board, setup and Menu windows.
- `gog_esp_4_start.png`: the clocks, "1st move black", the menu's pass,
  save, end and etc.
- `gog_esp_5_move.png`: the black stone on the centre point.
- `gog_esp_6_white.png`: the white stone on the upper right star point.
- `gog_esp_7_pass.png`: black's pass, the move list "3rd move black pass",
  "4th move white", the clocks moved.
- `gog_esp_8_end.png`: "Really?" (yes, no).
- `gog_esp_9_yes.png`: the board cleared, "1st move black" again.
- `gog_esp_10_score_pass2.png` (`--route score`, F6 eleventh milestone):
  after both passes, the judgement table and "white 5.5 ahead".
- `gog_esp_11_etc.png` (`--route operation`): the etc menu (analyze,
  analyze2, undo, small).
- `gog_esp_12_undo.png`: white's stone taken back, "2nd move white".
- `gog_esp_13_yes2.png`: the setup Menu (start, restart, setup, exit)
  after the second [yes].
- `gog_esp_14_setup.png` (`--route setup`): the setup sheet.
- `gog_esp_15_white_gog.png`: white: GOG chosen on the sheet.
- `gog_esp_16_commit_exit.png` (`--route operation_commit`, OURS flag):
  after [exit], the GOG menu alone.
- `gog_esp_17_commit_quit.png`: after [QUIT], the empty desk.
- `gog_esp_18_commit_start.png` (`--route setup_commit`): System Setup
  "white: GOG", GOG's move and "2nd move white computing".
- `gog_esp_19_commit_move.png`: black's stone on the centre.

## Injections

2026-12-26 (the OPERATION.e routes, `psi/test_gog_esp_ops.py`), OBSERVED on
cf0ccf34, 3 of 3 caught as documented: undo_row_missed (both operation
routes), commit_keeps_alternatives (test_commit_primaries and both
commit routes), close_board_resign_held_only (operation_commit).

F6 eleventh milestone (2026-12-12): `tools/injections/kl0_f6_eleventh.json`
putf_tilde_not_a_modifier and putf_nmd_removed each fail test_score_route
(OBSERVED); gog_esp.json's three putf entries re-run after the change, as
documented.

Run by `python3 tools/inject_run.py tools/injections/gog_esp.json`, 2026-12-10:
all 33 caught as documented (OBSERVED). `test_score_route` replays the first
five stages, so an injection that breaks them fails it too.

| injection | file | failed (OBSERVED) |
|---|---|---|
| bit_operators_structures | `psi/espc.py` | test_bit_operators, test_route, test_score_route |
| when_macro_plain | `psi/espc.py` | test_compile, test_route, test_score_route, test_when_macro |
| by_macro_not_evaluated | `psi/espc.py` | test_by_macro_counter, test_route, test_score_route |
| xor_string_elements_not_lowered | `psi/espc.py` | test_compile, test_route, test_score_route, test_xor_string_elements |
| time_plus_minus | `psi/standin/time.esp` | test_route, test_time_plus |
| check_class_id_always_0 | `psi/librarian_simpos.py` | test_check_class_id |
| get_a_code_fails | `psi/librarian_simpos.py` | test_route |
| expand_goals_refuses_all | `psi/librarian_simpos.py` | test_route, test_score_route |
| add_icon_same_file_fails | `psi/standin/window_subsystem.esp` | test_route, test_score_route |
| draw_line_5_missing | `psi/standin/as_graphics.esp` | test_route, test_score_route |
| draw_line_style_0_refused | `psi/standin/as_graphics.esp` | test_route, test_score_route |
| draw_rectangle_5_missing | `psi/standin/as_graphics.esp` | test_route, test_score_route |
| putf_3_missing | `psi/standin/as_standard_io_window.esp` | test_route, test_score_route |
| putf_s_past_args_refused | `psi/apps_simpos.py` | test_route, test_score_route |
| putf_s_width_precision_refused | `psi/apps_simpos.py` | test_route, test_score_route |
| read_with_click_4_missing | `psi/standin/as_input_buffer.esp` | test_route, test_score_route |
| see_buffer_missing | `psi/standin/as_input_buffer.esp` | test_route, test_score_route |
| multi_column_menu_read_missing | `psi/standin/standard_multi_column_menu.esp` | test_route, test_score_route |
| get_inside_units_not_delegated | `psi/standin/standard_io_window.esp` | test_route, test_score_route |
| suuji2_font_not_placed | `psi/gog_esp.py` | test_route, test_score_route |
| clock_wait_never_yields | `psi/gog_esp.py` | test_route, test_score_route |
| clock_tick_not_put | `psi/gog_esp.py` | test_route |
| clock_time_not_advanced | `psi/gog_esp.py` | test_route |
| get_text_window_missing | `psi/standin/pmacs_window.esp` | test_route, test_score_route |
| get_cursor_position_missing | `psi/standin/as_output.esp` | test_route, test_score_route |
| execute_command_missing | `psi/standin/standard_editor.esp` | test_route, test_score_route (since F6-12, 2026-12-12) |
| next_line_adds_no_line | `psi/standin/standard_editor.esp` | test_route |
| control_l_unbound | `psi/standin/standard_editor.esp` | test_route, test_score_route (since F6-12, 2026-12-12) |
| terminate_suspended_missing | `psi/standin/process.esp` | test_route, test_terminate_release |
| release_missing | `psi/standin/process.esp` | test_route, test_terminate_release |
| backslash_escapes_in_strings | `asm/simpos_census/esplex.py` | test_backslash_string, test_compile |
| fe_code_not_read | `asm/simpos_census/esplex.py` | test_compile, test_fe_code |
| fe_code_not_mapped | `psi/espc.py` | test_compile, test_fe_code |

Not proven: the clock's guard that ticks only a suspended waiter
(`clock_ticks_dormant`, NOT caught when injected: on this route no
terminated clock is still waiting when a tick comes). It is kept, since
the printed resume/2 fails on a dormant process.

Not proven: `mendels_simpos` keeping `m.loaded_ids` (removing it leaves
every test passing; the session starts the package once, so check_class_id/3
gives 0 either way; `test_check_class_id` sets the ids itself).

The owner decisions of 2026-12-10 in kl0.py (decision 9, item 7, and
fuzclust's decision 4) have their own spec,
`tools/injections/kl0_owner_2026_12_10.json` (tests: test_espc.py
Language, test_gog_esp.py, test_fuzclust.py, test_kl1graph.py), run
2026-12-10 by `python3 tools/inject_run.py`: 5/5 caught as documented
(OBSERVED):

| injection | failed (OBSERVED) |
|---|---|
| objects_unordered (two objects refused again) | test_compare_floats, test_score_route |
| objects_reverse_order (later object first) | test_compare_floats (the score route stops in the same place either way) |
| atom_string_structure_refused | test_replay (kl1graph), test_self_route (fuzclust) |
| refused_primary_silent (the refused primary left out) | test_refused_primary_loud |
| all_refused_as_no_method | test_refused_primary_loud |

## 2026-12-27: sound and the serial line

Two routes more: `--route line`, white played by `IGO3` over the RS-232C line
([`rs232c.md`](rs232c.md)), and `--route sound`, the `Sound` item of the held
`cgs` login.com, GOG's sound editor ([`sound.md`](sound.md)). Every stone now
sounds. `standard_io_window` draw_circle/7 takes the line style `alternate`
(KE_WINDOW.ESP:386; the arcs OURS).
