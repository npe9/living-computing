# `psi/`: The Pmacs reconstruction

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 5446-5482 -->
### The Pmacs reconstruction (2026-11-27)

The spec is `../docs/simpos/subsystems/pmacs.md`. Every selector held code
sends to a Pmacs editor is now stood in. Before, mark/1, exchange_point/1,
next_term/1, push_to_yank/3, clear_input/1, cursor_with_mouse/1,
two_windows/1, find_file/2 and write_file/4 were refused. The behaviour
comes from the held manuals and call sites. Each body is labelled
RECONSTRUCTED-FROM-MANUAL, INFERENCE (Emacs analogy: the ESP manual calls
Pmacs "based on Emacs") or OURS, with its pmacs.md section.

What changed, by stand-in:
- `standard_editor.esp`: the methods; a yank buffer shared by every
  editor (a class slot); the bindings C-@, C-w, ESC w, C-y, C-v, ESC v,
  C-x C-x, C-x C-f, C-x C-w, C-x 2/1/o, mouse#l; kill_line/1 now pushes
  to the yank buffer.
- `pmacs_window.esp`: read_with_prompt/3 (the echo-line prompt),
  get_activate_window_count/2, exchange_window/1, two views,
  view_next_screen/1 and view_previous_screen/1 (the KWIC manual's
  ctrl-V and meta-V), mouse_cell/3 and left_click/3.
- `pmacs_display.esp`: a two-view redisplay. The one-view output is
  byte-identical, so every M10 pin holds.
- `editor_text_buffer.esp`: a mark, and term_region/3, which scans for
  ESP term ends past comments and quotes.
- `editor_command_interpreter.esp`: an ESC prefix and clear_input/1.
- `coordinator.esp`: a left click on the window already selected is
  given to it (left_click/3; `standard_io_window` has a no-op).

Three held papyrus editors (`held.py` MEMBERS my_syntax, my_delete,
my_point) run in `test_win_pmacs_syntax`, `_delete` and `_point`, with
OURS stubs for the papyrus classes not loaded. `test_win_pmacs_live` and
`_page_and_input` drive exshow's window with the defaults. Its frame is
pinned as `M10_PINS['pmacs_edit']` and replayed live by
`live_sessions/pmacs_edit.script`. The census grows by 30 rows, from 1,521
to 1,551, all of them inherited by pimos_window and pimos_window_editor;
no row changes outcome (test_fep_census). The injections are in pmacs.md
§6.

<!-- end verbatim -->

### The documented feature set (2026-12-11)

Owner's goal of 2026-12-11 (recreation plan §1.3): Pmacs gets every
capability the held documents give it. The feature table, its sources
and labels are `../docs/simpos/subsystems/pmacs.md` §9: 21 rows, 20
implemented, J (kana-kanji) only switching modes because no dictionary
is held. New source: the CIL manual's printed PMACS command list
(`cil.tar.gz` man/editor.tex:60-127), which raises most of §3.2's
default keys from INFERENCE to RECONSTRUCTED-FROM-MANUAL and gives the
incremental search's keys. IPSJ 114007's Fig. 2 prints the gap buffer
(editor_text_buffer.esp's comment corrected).

Added to the stand-ins: word, sentence and paragraph moves and kills;
case; comments; paren matching; narrowing (buffer narrow_buffer/3 and
widen_buffer/1, HELD papyrus selectors; mode line `Narrow`); auto-save;
incremental search; state variables (M-x set_variable); keyboard macros
(editor_command_interpreter: recorded, played, bound to a key); M-x and
execute_command/2's string, key-list and meta-code forms (through class
symbolizer enter_atom/3: no kl0.py change); set_package, set_size; C-x
C-v, C-x s; C-x o in one-window mode; the held see_region/2,
replace_region/3, mark_position/2, mark_whole_buffer/1,
read_only_buffer/1, view_two_windows/1, romaji_mode/1,
word_processor_mode/1; the EDITOR MENU's five remaining items. Every
default leaves the earlier behaviour unchanged (the state variables are
0, nothing is narrowed), so no pinned frame moves.

Tests: `psi/test_pmacs.py` (class PmacsFeatures on test_espc's M10
harness, 37 cases since M-x catalogue_and_save, run_tests.sh). Injections: 
`tools/injections/pmacs_features.json`, OBSERVED in pmacs.md §9.4.


### The follow-ups (2026-12-14)

The owner's "do recommended" of 2026-12-13: four items. Detail and
sources are in `../docs/simpos/subsystems/pmacs.md` §9.6, the injections
in §9.7.

- The converted text is underlined while a sequential conversion chooses
  (IPSJ 36239 p6). The span is editor_text_buffer `converting`, and
  window_pane `set_underlines/2` draws it.
- The keyboard handler's conversion works in every window that is not a
  Pmacs window. It lives in `standin/kana_kanji_keyboard.esp` and is
  hooked into coordinator key/3. PF10 turns it on; the letters wait in
  the band as `>jinnkou_`; SPACE converts. PF0, PF3 and PF4 give kanji,
  hiragana and katakana, in the handler and in Pmacs.
- pmacs_window set_label_font/2 now goes to the inferior form, so the
  titles of Utter's 対話ウインドウ and ICOTEXT's p_window are drawn in
  kanji_16.
- pmacs_window refresh/1 now redisplays the buffer the editor visits.
  PAPYRUS's pressed proof shows `*1.`.

Tests: `psi/test_pmacs_followups.py` (12 cases).
