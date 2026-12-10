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
through DEMO and start to the first move.** The 19x19 board, the setup
and Menu windows, and the two clocks are drawn. "1st move black" is
shown. A click on the centre point places the black stone with its
last-move mark (`gog_esp_5_move.png`). After that the session **STOPS**:
the move list window is asked for its text window, which is not stood
in.

## What runs

- **Compile.** `cgscmp.com`'s list, in order (HELD), gives 227 classes.
  - LOGOUT.ESP, MONDAIZU.ESP and DISPPBMS.esp are not read: kanji or a
    `$` in a place the reader does not take (open).
  - heap_time is compiled twice, and the later copy is kept.
  - 24 predicates are refused, each named by `gog_esp.py compile`. Among
    them: `divide/3` and `convert_teban/2` have no witnessed opcode, and
    the joseki learning tool (gakushu) is refused.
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
  6.1:
  - menu: the system menu;
  - CGS: the GOG menu;
  - DEMO: the demo's board and windows;
  - start: the setup is left as it is (black man, white man, 19, no
    handicap); the menu turns to pass, save, end and etc, and the clocks
    and "1st move black" appear;
  - a click on the centre: the stone is placed.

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

### For this session only (`gog_esp.py`, OURS)

- **The clock.** The demo's chess clock (CH_CLOCK.ESP:32-47, HELD) is a
  process that loops: an `alarm_watch` one second on, then a redraw.
  - The alarm_watch stand-in has no clock, so the loop never yielded.
  - Here an alarm_watch fires `CLOCK_TICKS` (2) times. After that its
    `wait/1` is process `wait/1` with no post to come.

## Open decisions (recommendation first)

1. **The clock** (`CLOCK_TICKS`). Recommend a virtual clock that the
   driver advances per stage (one tick per input), in place of two ticks
   then stopped.
2. **The fonts kanji_28 and font_13** are not held. Recommend keeping the
   substitution until a font file is found.
3. **`\s` with no argument writes nothing.** Recommend keeping it, and
   checking against a printed putf description if one turns up.
4. **Line style `0` is solid.** Recommend keeping it. No held source
   numbers the styles.
5. **xor_string_elements/5's argument order and its lowering.** No
   witnessed opcode. Recommend keeping the loop until a held cell shows
   the built-in.
6. **One macro bank instance per compile unit.** Recommend keeping it.
7. **A refused primary in a combined method makes the method fail
   silently** (kl0.py). The `xor_string_elements` refusal showed it: the
   board's `execute/1` failed with no message. Recommend a loud refusal
   in kl0.py. That file belongs to another agent now, so it is not done
   here.
8. **The next stop: `get_text_window/2` on a pmacs_window** (the move
   list, display_board3). Recommend standing it in as the window's own
   text window.

## Screens

`docs/simpos/screens/`:

- `gog_esp_1_menu.png`: the system menu.
- `gog_esp_2_cgs.png`: the GOG menu.
- `gog_esp_3_demo.png`: the board, setup and Menu windows.
- `gog_esp_4_start.png`: the clocks, "1st move black", the menu's pass,
  save, end and etc.
- `gog_esp_5_move.png`: the black stone on the centre point.

## Injections

Run by `python3 tools/inject_run.py tools/injections/gog_esp.json`, 2026-12-10:
all 21 caught as documented (OBSERVED). A failed `test_route` on the three
marked "past LIMIT" is the session run out of its 120 s.

| injection | file | failed (OBSERVED) |
|---|---|---|
| bit_operators_structures | `psi/espc.py` | test_bit_operators, test_route |
| when_macro_plain | `psi/espc.py` | test_compile, test_route, test_when_macro |
| by_macro_not_evaluated | `psi/espc.py` | test_by_macro_counter, test_route |
| xor_string_elements_not_lowered | `psi/espc.py` | test_compile, test_route, test_xor_string_elements |
| time_plus_minus | `psi/standin/time.esp` | test_time_plus |
| check_class_id_always_0 | `psi/librarian_simpos.py` | test_check_class_id |
| get_a_code_fails | `psi/librarian_simpos.py` | test_route |
| expand_goals_refuses_all | `psi/librarian_simpos.py` | test_route |
| add_icon_same_file_fails | `psi/standin/window_subsystem.esp` | test_route |
| draw_line_5_missing | `psi/standin/as_graphics.esp` | test_route |
| draw_line_style_0_refused | `psi/standin/as_graphics.esp` | test_route |
| draw_rectangle_5_missing | `psi/standin/as_graphics.esp` | test_route |
| putf_3_missing | `psi/standin/as_standard_io_window.esp` | test_route |
| putf_s_past_args_refused | `psi/apps_simpos.py` | test_route |
| putf_s_width_precision_refused | `psi/apps_simpos.py` | test_route |
| read_with_click_4_missing | `psi/standin/as_input_buffer.esp` | test_route (past LIMIT) |
| see_buffer_missing | `psi/standin/as_input_buffer.esp` | test_route |
| multi_column_menu_read_missing | `psi/standin/standard_multi_column_menu.esp` | test_route (past LIMIT) |
| get_inside_units_not_delegated | `psi/standin/standard_io_window.esp` | test_route |
| clock_never_stops | `psi/gog_esp.py` | test_route (past LIMIT) |
| suuji2_font_not_placed | `psi/gog_esp.py` | test_route |

Not proven: `mendels_simpos` keeping `m.loaded_ids` (removing it leaves
every test passing; the session starts the package once, so check_class_id/3
gives 0 either way; `test_check_class_id` sets the ids itself).
