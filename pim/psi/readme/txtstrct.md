# The Text Structure Analysis System: the second SIMPOS-only application (2026-12-08)

The Text Structure Analysis System (IFS No.49,
`natural-lang/simpos/txtstrct.tar.Z`, ICOT 1992) analyses the rhetorical
structure of a Japanese editorial from the writer's intention: sentence
types, topics, demonstratives, conjunctions and repeated words feed
about 400 rules in five compiled phases (README [1]). It runs on SIMPOS
alone (`docs/apps_plan.md` §4 item 3). Code: `psi/txtstrct.py` (compile,
stage, run), `psi/apps_simpos.py` (kl0 models), stand-ins in
`psi/standin/`; test `psi/test_txtstrct.py`. The archive is read in
memory only.

Labels as in `tools/agent_rules.md`: HELD-SOURCE, PRINTED,
RECONSTRUCTED-FROM-MANUAL, KNOWN-PLAINTEXT, INFERENCE, INTERPOLATED, OURS.

## The route

- INSTALL (1)-(2) (HELD): `"ctx" := [">sys>ctx"]` after login.com's
  last define, `{"CTX system",ctx_system}` at the end of the menu's
  second column (OURS place), in this session's login.com only.
- INSTALL (3)-(6): the seven directories under `>sys>ctx`, the example
  and rule files placed. INSTALL (4) says `ctx:txt>` and `ctx:mor>`; its
  own (3) and the code (`get_txt_file/2`, `get_mor_file/2`) say `text`
  and `morph`, which are used (INFERENCE: a slip in (4)). The example
  files' distribution comment block is followed by blank lines that hide
  `文書名` from make_txt's `text_check/3`; they are dropped (INFERENCE).
- INSTALL (7)-(8): the two .tmp and seventeen .esp files compiled
  unedited by espc into the package `user`: 29 classes, 0 dropped, 0
  refused (4 refused before this milestone), put in the library before
  login (OURS, as CHAL). The census row (`docs/esp_census.md`) still
  lists 4 refusals (rule/5, a refused local): all are in `code.1`, an
  ESP-headed member outside INSTALL's list (class `context_rule`, a
  sample of the rule compiler's output, INFERENCE), which the census scans and the
  install does not compile.
- `font:kanji_16.font` is held nowhere: MENDELS's substitute (owner
  decision 2026-12-03), since 2026-12-09 a real 16-dot JIS font
  (`psi/kanji_font.py`: held glyphs (fuzclust grape_16, level 1 and the symbol rows) and Shinonome 16 for level 2), so CTX's windows
  show their kanji; the menu's items are 18 dots apart (a 16-dot line
  plus 2), and POS was re-measured on the glyph commands.  The pop-up
  file menu (popup_choice_window, a stand-in in the device's default
  test_11) drew its kanji as boxes until the font sweep (2026-12-12): now
  the default font's partner drew them (M+ j12r); since the window
  clean-up milestone (2026-12-13) the held set_font/2
  (ctx_system.esp:520-532, kanji_16) reaches the sheet: it is made in
  kanji_16 (standard_choice_window.esp, THE NAMED FONT).
- The session (`psi/txtstrct.py run [--upto STAGE] [--png DIR]`): the
  system menu, the CTX item, then in the CTX window each command of its
  menu, the file menu (a pop-up choice window) given `1002_2` by a click
  on its field, the keys, RETURN and `do_it`.

## The comparison with the held examples

- **文章形式変換 (make_txt)** writes `ctx:text>1002_2.txt` (version 2)
  from the held .org. 74 of the held .txt's 76 data lines are ours, in
  order. The held .txt has one more sentence, 14-2; the held .org has
  no text after sentence 14-1, so the held code cannot write it
  (INFERENCE: the .org was cut after the .txt was made). Listed, pinned
  by `test_make_txt`.
- **文解析 (make_wmdata)** writes `ctx:init>1002_2.init` (version 2) from
  the .txt, .mor and the parse template: all 1,089 data lines are the
  held .init's ("output of sentence analysis", README [3]), in order
  (RUNS-MATCHES on the intermediate oracle). Pinned by `test_make_wmdata`.
- **構造解析実行 (rule_interpreter)** reads the held .init, runs phases
  12, 13, 14, 5 and 6 (the compiled rules `out_ph*.esp`) and keeps the
  working memory: 31 groups (gr0-gr30) and 27 arcs (the highest arc133). No held result exists
  (RUNS-NO-ORACLE). Headless only (`stage rule_interpreter`): about
  450 s, the phases about 59, 102, 227, 22 and 51 s. `TXTSTRCT_FULL=1`
  runs it in `test_rule_interpreter`. The live session stops before
  this command (see Not reached).

## What the run needed

espc (each with a test in `test_txtstrct.py`, each refusal of the census
fixed in the compiler, not the source):
- a repeated head temporary (`p(LEX1,[No|LINE1],LEX1,[No|LINE1])`): its
  argument register holds the argument (was KeyError `LINE1`; HELD
  object code paragraph##history_manipulator mem/4 as witness);
- a new call argument with no later use keeps its register until the
  call (make_wmdat.esp node_topic_print/3: argument 1 had been parked
  over it, so no `topic = yes`; 38 compiled classes of other programs
  change, 8 more template rows exact, none lost);
- `cut_and_fail` (TM-0444; in a disjunction the `$or$` clause's cut,
  INFERENCE), `add/3`, `subtract/3` (PRINTED program-e.tex:7189-7191),
  `double_bytes#{..}` (PRINTED program-e.tex:926-947);
- a non-ASCII atom is its JIS cell text (`<hhhh>`), as held templates'
  symbols are, so a kanji atom of compiled code is the atom enter_atom/3
  makes from its codes (KNOWN-PLAINTEXT).

Writer and machine:
- putt/2 names every variable, a singleton too, and writes a two-byte
  name bare (KNOWN-PLAINTEXT, the held .init); CHAL's pin changed from
  `f(A,_,A)` to `f(A,B,A)` with it;
- kl0: enter_atom/3 takes a list of codes (initial_wm.esp get_token/4,
  INFERENCE from that use);
- models (`apps_simpos.py`, INTERPOLATED): standard_output_file putf/2
  and putf/3, standard_input_file getc/2;
- the Librarian's template reader decodes `<hhhh>` (OURS).

Stand-ins (each method labelled in its file):
- new: `with_label`, `with_border` (border_flag PRINTED TM-065 p15),
  `with_margin`, `with_pmacs_window` (pmacs_window with
  create_with_input/4,5, its command loop reading the superior's shared
  buffer), `popup_choice_window` (a standard_choice_window shown at the
  mouse), `as_multiple_column` (as_menu under it, INFERENCE);
- standard_choice_window: a 7-element text field (`common`) typed into
  (TM-125 p7 "changed by selecting the item and typing", INFERENCE);
- symbolizer get_number_string/4 (radix PRINTED program-e.tex:6758-6762,
  radix 10 INFERENCE); library_utility save/2 (lines HELD ds_bep.esp);
  pmacs_window putf/2; standard_editor goto_end/1,
  delete_character_forward/1, delete_character_backward/1,
  kill_line_forward/1; editor_text_buffer move_begin_of_line/1,
  move_end_of_line/1 (INTERPOLATED: the names str_dsp.esp sends, the
  meanings Emacs's); editor_command_interpreter reads a shared buffer's
  events (OURS).

## Not reached

- The structure display that follows rule_interpreter (`str_dsp.esp`).
  Headless after the five phases it runs but does not end. In 300 s:
  4,214 insert_string/2 sends, each followed by a whole-buffer
  redisplay (2,164,462 bitmap_display glyph/6 sends). With redisplay/1
  stubbed out (a diagnosis only, not committed) it still does not end
  in 600 s: 16,116 insert_string/2 sends, nearly all of one character,
  and 67,388 next_line/2. So the redraw cost is not the cause, or not
  the only one. The display places the cursor before each write
  (goto_beginning/1, next_line by Y, end_of_line/1; then
  `:putf(Pmacs, ...)`, str_dsp.esp:489-508, 991-994), and our
  pmacs_window putf/3 writes at the end of the buffer
  (standard_io_buffer, end_of_buffer then insert_string). A write at the
  cursor is what the code seems to expect (INFERENCE, not checked
  against a manual). The editor methods added for this file
  (goto_end/1, delete_character_forward/1, delete_character_backward/1,
  kill_line_forward/1, move_begin_of_line/1, move_end_of_line/1) are
  labelled but no test exercises them. The live session therefore
  ends after make_wmdata, and rule_interpreter runs headless only.
- **Re-run 2026-12-26** (the six-app round): the five phases headless,
  then `:struct_display(#struct_display, WM)` on a fresh headless
  machine with phase 6's working memory. The display had not ended
  when it was stopped after 1,443 s: 69,346 next_line, 38,402
  current_buffer and 3,945,514 glyph sends. The rate falls as the
  buffer grows: 19,312 next_line in the first 120 s, 3,110 in the last
  120 s. That fits each write redrawing the whole buffer. str_dsp.esp's
  layout (print_one_snode/7, :476-479) puts node k on line 2k-1, reached
  each time by goto_beginning/1 and k-1 next_line/1 (:489-505). So the
  next_line count grows with the square of the node count even if every
  write went to the cursor. Not changed: making pmacs_window putf/2,3
  and putl/2 write at the point is a shared stand-in change (Pmacs,
  MENDELS, GRAPE and CIL all write output there), with no manual text
  behind it. Owner question: (a) leave it (recommended until a manual
  names putf's position), or (b) a TXTSTRCT-only write at the point,
  plus a redisplay that appends, to see whether the display ends.
- The 表示 (display) and コンパイル (compile) commands. The compile command's oracle would be `out_ph*.esp` (the
compiled rules, held) against what lex/parse/codegen make of
`txt_struct.rule`.

## Injections

`tools/injections/txtstrct.json` (`python3 tools/inject_run.py
tools/injections/txtstrct.json`), OBSERVED 2026-12-08: 14 of 14 caught,
each failing exactly its listed tests (the table is in
`psi/test_txtstrct.py`'s header): the four espc fixes, the atom text,
putt/2's naming and bare kanji, the template decoding, getc/2,
enter_atom/3 on codes, get_number_string/4's radix 10, the typed text
field and the shared input buffer. CHAL's putt injection is now
`putt_singletons_unnamed` (`tools/injections/chal.json`).

## Screens

`psi/txtstrct.py run --png DIR` (2026-12-08), in
`docs/simpos/screens/`; re-rendered 2026-12-09 with kanji_16.font's
kanji (the pop-up file menu's still boxes, above); screens 3 and 5
re-rendered in the window clean-up milestone (2026-12-13): the file menu
is made in the font ctx_system gives it (kanji_16, set_font/2 and
set_label_font/2, ctx_system.esp:513-532), its label, value and buttons
in kanji_16's cells, not the default font's partner:
1. `txtstrct_1_system_menu.png`: the system menu with `CTX system`.
2. `txtstrct_2_ctx_window.png`: CTX's window (command menu left,
   message window right).
3. `txtstrct_3_make_txt_file_menu.png`: make_txt's pop-up file menu,
   `1002_2` typed into its field.
4. `txtstrct_4_make_txt_done.png`: after do_it, make_txt's messages.
5. `txtstrct_5_make_wmdata_file_menu.png`: make_wmdata's file menu.
6. `txtstrct_6_make_wmdata_done.png`: after do_it, make_wmdata's
   messages; the session ends here (suspended, waiting for a command).
