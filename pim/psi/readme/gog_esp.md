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

**RUNS-MATCHES for the local searches (TR-720's problems, 2026-12-28, below).
RUNS-NO-ORACLE: the whole of OPERATION.e, on the default route
(2026-12-27).** From "CGS" in the system menu: DEMO, setup (4), start (5),
moves (6.1), undo (6.2), both players passing and the judgement (6.3), [end]
and [yes] (6.4), [exit] (7) and [QUIT] (8); and a game against GOG. The
routes are `end`, `score`, `operation` and `setup`.

- The 19x19 board, the setup and Menu windows and the two clocks are drawn.
  The clocks run on a virtual clock (owner decision 1 below).
- Each move is placed with its last-move mark. The move list (the
  information window) reads "1st move black", "2nd move white", "3rd move
  black pass", "4th move white".
- [end] shows "Really?". [yes] clears the board and brings back the setup
  Menu (start, restart, setup, exit). Until 2026-12-27 a new game started
  instead; see "The cut of a primary".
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

### The printed problems (2026-12-28)

**RUNS-MATCHES: GOG's ladder search on all four printed problems, and its
capture search on three of four, move for move.** ICOT TR-720, "The
Specifications of GO Generation" (1991; TR-719 is the Japanese text), prints
test positions with the number of moves each search takes. `psi/test_gog_
search.py` puts them on the program's own look-ahead board (LABRD.ESP) and
runs the held searches.

| TR-720 | printed moves | the held code here |
|---|---|---|
| Fig. 5.12, Dia. 5.14 (PDF p.33, folio 32), ladders 1-4 | 30, 12, 28, 66, all captured | 30, 12, 28, 66, all captured |
| Fig. 5.15, Dia. 5.17 (p.38, folio 37), captures 1-3 | 5, 9, 15, captured | 5, 9, 15, captured |
| the same, capture 4 | 39, captured | captured, but in 189 to 215 moves by place and depth limit |
| Fig. 5.16, Dia. 5.19 (p.41-42, folios 40-41), connections 1-4 | 19, 143, 6, 12 | 3, 210 (its limit, "unknown"), 6, 4: only 3 agrees |

The last two rows are not pinned: the figures do not say where on the board
the fragments lie, and this release is later than the report (below). TR-720
itself says the connection search "is not used" (folio 40).

- **FINDING: the multi-target capture (MCAPTURE.ESP) cannot work in this
  release.** It asks `:shicho(#shicho,Obj,Ko,Tbn,Nso,[M,V])`; SHICHO.ESP:13
  answers a list of three, `[M,V,Sf]`. All three problems of Fig. 5.19 fail
  here (OBSERVED). A held defect, left as it is.
- **Which release the report describes.** The parallel archive's ESP half
  (IFS No.53): its potential patterns are TR-720's Appendix A (five pinned by
  the test, the other ten compared by eye), and its size function and edge
  base points Appendix D's. This archive's (No.52) are later, "Modified by
  Sei" (POT_P_D.ESP, PLAYSLOT.ESP, which keeps the old size function as a
  comment). Both archives differ from Appendix D in: capture limit 100 moves
  (printed 200), family and interior boundary 1 (printed 7), the dame bonus
  4.0 (printed 8.0) and dame base points.
- The eye tables (SHIKATSU.ESP:1020-1036) are TR-837's Table 3.4-2 (1993,
  PDF p.55, folio 50), row for row (read side by side, not run).

### OPERATION.e 4, 6.2, 7 and 8

- **`--route operation`**: after the black and white moves, 6.2's [etc]
  opens the menu (analyze, analyze2, undo, small), [undo] takes back white's
  stone ("2nd move white" again) and white plays the same point again; then
  pass, [end], [yes]; 7's [exit] closes the board back to the GOG menu; 8's
  [QUIT] ends the program (empty desk).
- **`--route setup`**: 4's [setup] opens the setup sheet (black / white man
  GOG IGO3 LIA, handicap, boardsize, sound, status, remote node, do_it /
  abort); white: GOG, then [do_it] (System Setup shows "white: GOG");
  [start] begins a game in which GOG computes white's move, and black's
  click on the centre is taken.

## FGCS'88 demonstration 18: the analysis mode (2026-12-27)

The oracle is `88jDEMO18.pdf`, folios 18-2 to 18-4 (GOG 3.0; the held
program is 8.1). `psi/gog_esp.py` holds the transcribed positions and answers
(`FGCS88_*`); routes `shicho`, `hokaku`, `links`, `values`. The analysis code
(ANALYSIS_M.ESP, CANDIDATE.ESP) had not run before.

| analysis | printed | held 8.1 |
|---|---|---|
| ladder (18-4) | 40 moves | **matches**: 40 moves, all 37 printed numbers on their points (26 and 32 are printed over 23 and 29; move 13, M18, has no number) |
| capture | F14, O14, E5, P6 | **matches**, all four |
| links | 89 | 89 drawn, 85 with the same ends, 71 of those with the same line. Printed only: B5-C5, C16-F15, P13-P16, R3-R4. Drawn only: Q18-T18, Q3-S3, S1-S3, S16-S19 |
| candidate values | 30 points | **differ**: 34 points, 19 of them shared, only J11 = 5 equal |
| Q15 | 16.30 + 15.00 = 31.30 | 25.0 + 0.0 = 25, by the joseki rule |

FINDING: the values are version 8.1's. The page's 3.0 adds two terms for Q15;
8.1 has a joseki rule that answers first. Cause not proved: no 3.0 source is
held. The page's 局面進行度 (0) was not compared, and TUNING.ESP's menu was not
driven.

The expert menu's `read/2` is OURS, in GOG's own class (`gog_esp.MENU_READ`,
INFERENCE from DISPEXP.ESP). It stood in the shared mixin
with_click_information for a few hours and there shadowed Kappa-II's menus
(test_kappa2 caught it).

## The cut of a primary (gap G1, 2026-12-27)

**The symptom.** On the default route [exit], [QUIT] and [start] after setup
were never taken: the main process waited in select_input/2's *second*
primary (DISPB1.ESP:114-120), which reads DISPB1's standard board, hidden
behind the big one. An opt-in, `kl0.COMMIT_PRIMARIES` (OURS), hid this.

**The cause.** kl0 kept a cut in a primary local to that primary (decision
8's reading of TM-388 p.43). DISPBIG's clause is `:select_input(..) :-
Obj!big_d_flag=yes,!,...` (DISPBIG.ESP:144); its cut is there to drop
DISPB1's. A later failure (set_up/2's and select(start)'s `repeat` loops,
which fail on purpose) then went back into the second primary. The order of
the primaries, the hidden board's stream and the stand-ins were not at fault.

**The evidence that the cut goes back to the send:**

- HELD, MEASURED (`psi/method_cuts.py`, the eleven packages): the ESP
  compiler has two sets of cuts. All 8,005 in primaries are `dc` / `dd` /
  `de`, to the barrier the predicate was given in register A_arity. All
  28,413 in demons, locals and `$or$`s are `d0`-`d6`, to their own. A primary whose cut were its own would need no second set.
- HELD, run on the PSI-III's own microcode (`ref/psi3/README.md` "The cut of
  a primary on the held words"): d3 can cut only to the predicate's own
  frame, dc / dd / de cut to what the send left. With the cut going back to
  the send the recreated SIMPOS runs 72,424 instructions beside the held
  words with no difference.
- PRINTED: ESPtex program-e.tex 6186-6227, a class inheriting a method of
  the same name has the "Same meaning" as one class with both clauses.
- PRINTED, by way of `docs/simpos/layers/ESP.md` "Cut" (the page image was
  not re-read here): the thesis p.244 compiles a method as
  `load_choice_point(C), p(C)` and its cut as `method_cut(C)`.
- TM-388 p.43 (page image read again) prints `(p1;p2;p3;fail)` and says
  nothing about a cut in p1. So it does not contradict this.
- HELD, a clause that is nothing without it (`test_kl0.py`
  test_held_avoid_reg): the pseudo CSP's csp_mm_reg/3
  (pseudo_csp_csbreak_address_table @55) begins `avoid_reg(Name), !, fail`.
  avoid_reg/1 has one fact, `float_mask`, which is not in this class's own
  table but is in the table of the inherited csp_system_address_table. The
  clause can only be there to stop the inherited primary from answering.
- HELD usage of the same kind: the CSP's `write/2` begins
  `write_flag == off, !` (csp_write_messages @28-2d), a clause that does
  nothing but stop the later primaries from printing.

**The counter-example of 2026-12-26 was a fault of ours.** The wide cut
"lost" the held CSP's `start(0)` console line. Traced: write({start,0}) was
handled by csp_write_messages_before (`dd`, the lamp run/2, `de`) and
succeeded; system_start/1 is a loop over the PEs ending in `fail`
(pseudo_csp_pes_control @c2), which went back into the cut method's fifth
primary, the default writer. The raw term `start(0)` was that.

**Other faults with the same cause:** the held librarian's save/2 saving
classes again and again (`simpos_tools.md`), HELIC-II's tree drawn once per
class (`helic2.md`), the parallel GOG's second setup window (`gog_kl1.md`),
and here the standard board's window showing behind the big one:
activate_board/1 activates it only when `:get_big_d_flag(Obj,no)`
(DISPB1.ESP:60-61), and DISPBIG.ESP:34 answers yes with a cut.

**The change** (INFERENCE from the above): `kl0.METHOD_CUT = ('after',
'primary')`, for every program. The three switches that worked round it,
`COMMIT_PRIMARIES`, `cut_to_send` and `method_cut`, are removed. So are this
program's two session-only models of `resign/1` and `kill/2`: the
editor_text_buffer stand-in has both since the parallel GOG. A cut in a
before-demon stays its own (HELD, as above).

**What else moved** (every `psi/test_*.py` run, each change traced): the
CSP's `start(0)` lines gone; CAL's reloaded tree has the 11 drawings it was
saved with, not 12; paragraph's scroll_bottom_icon has one code, its own;
17 census rows, 15 through csp_mm_reg/3 and 2 through the pimfep file and
directory devices' initiate/1. For those two a failed open still reports
`error`, since the held goal/1 of as_pimos_device puts it when initiate/1
fails; before, it was put twice.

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
   code): keep (owner, 2026-12-10). **Superseded in this tree 2026-12-27**
   by "The cut of a primary"; put to the owner again as 8b below.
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

8b. (OPEN, 2026-12-27) **A cut in a primary goes back to the send, for
   every program.** This replaces decision 8 (2026-12-10) and the "primary is
   not in it" half of the 2026-12-26 decision on demons' cuts, whose reason
   (the CSP's `start(0)`) was a fault of the narrow reading. Recommend
   accepting it: the held object code shows it, OPERATION.e runs whole, and
   three per-program switches go. To go back, take 'primary' out of
   `kl0.METHOD_CUT` (GOG, HELIC-II and gog_kl1 then stop short).
8c. (OPEN, 2026-12-27) **espc writes a primary's later cuts as a local's**
   (d0-d6), where the held compiler always writes dc / dd / de. On kl0 the
   answers are right; on the held microcode a harness rule stands in.
   Recommend a milestone of its own: espc keeps A_arity in a Y register and
   cuts with dd / de. It moves the exact-row pins of every compiled program
   (up, as expected), so it is not mixed in here.
   **Owner, 2026-12-27 (standing answer, "do recommended"), on 8b and 8c:**
   8b accepted, as it is now (it replaces decision 8 of 2026-12-10); 8c a
   milestone of its own, not made yet.
   CIL's gate menu is a second held caller that needs the first primary's
   answer to be final (`cil.md`).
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

FGCS'88 demonstration 18: gog_esp_24_analyze, 25_data, 26_links, 27_expert,
28_ladder, 29_values.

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
- `gog_esp_9_yes.png`: the board cleared, the setup Menu (start, restart,
  setup, exit) back.
- `gog_esp_10_score_pass2.png` (`--route score`, F6 eleventh milestone):
  after both passes, the judgement table and "white 5.5 ahead".
- `gog_esp_11_etc.png` (`--route operation`): the etc menu (analyze,
  analyze2, undo, small).
- `gog_esp_12_undo.png`: white's stone taken back, "2nd move white".
- `gog_esp_13_exit.png`: after [exit], the GOG menu alone.
- `gog_esp_14_setup.png` (`--route setup`): the setup sheet.
- `gog_esp_15_white_gog.png`: white: GOG chosen on the sheet.
- `gog_esp_16_quit.png` (`--route operation`): after [QUIT], the empty desk.
- `gog_esp_17_setup_start.png` (`--route setup`): System Setup "white: GOG",
  and [start].
- `gog_esp_18_setup_move.png`: black's stone on the centre and GOG's answer.

Re-rendered 2026-12-27: the standard board's window no longer shows behind
the big one ("The cut of a primary").

## Injections

The printed problems (2026-12-28): `tools/injections/gog_search.json`, the
table in `psi/test_gog_search.py`'s header.

Gap G1 (2026-12-27), OBSERVED, `tools/injections/gog_esp.json`: the 33 entries
of the table below re-run, all caught; four of them now fail test_score_route
too, which they also do on the tree before this change (the route has gone on
past the putf since 2026-12-12), so the table was out of date. New:

- undo_row_missed: test_operation_route;
- primary_cut_its_own (METHOD_CUT without 'primary'): test_held_avoid_reg,
  test_primary, test_route, test_score_route, test_operation_route,
  test_setup_route;
- only_the_first_primary (the OR lost): test_primary;
- standard_buffer_resign_missing (editor_text_buffer's resign/1 for a
  window's own buffer): test_operation_route.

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
| time_plus_minus | `psi/standin/time.esp` | test_route, test_score_route, test_time_plus |
| check_class_id_always_0 | `psi/librarian_simpos.py` | test_check_class_id |
| get_a_code_fails | `psi/librarian_simpos.py` | test_route, test_score_route |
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
| clock_tick_not_put | `psi/gog_esp.py` | test_route, test_score_route |
| clock_time_not_advanced | `psi/gog_esp.py` | test_route, test_score_route |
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
