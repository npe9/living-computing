# The Pmacs program and the tutorial typed in it (P1, T5; 2026-12-03)

Recreation plan §1.3 P1 and §1.2 T3, T5
([`docs/recreation_plan.md`](../../docs/recreation_plan.md)). This
continues [`librarian_program.md`](librarian_program.md), which made L1-L3:
the TM-134 tutorial's files were then put on disk by the harness. Now they
are typed in Pmacs, and the third class runs from the debugger. The source
is TM-134 §6.5 (`docs/nonlocal/lit/trtm/tm0134.pdf`, PDF pp.66-68, read as
page images). Pmacs's own documentation, held and reconstructed, is in
[`docs/simpos/subsystems/pmacs.md`](../../docs/simpos/subsystems/pmacs.md);
its §8 summarises this page.

## What runs

`python3 -I psi/tutorial.py --png DIR` runs every stage below from the
system after login: 29 stages, about 30 s since the gap buffer (130 s
before), most of it typing the three files key by key. `--placed` puts
the files on disk as before (OURS) and skips the Pmacs stages. `--t7`
runs T7's second session instead (its stages in "T7" below).

| stage | what happens | screen (`docs/simpos/screens/`) |
|---|---|---|
| pmacs_menu | two right clicks: the system menu | `tutorial_pmacs_menu.png` |
| pmacs_sweep | its `pmacs` item, then a left click at (40, 60): the first corner | `tutorial_pmacs_sweep.png`: the rubber band from the first corner to the mouse, moved to SWEEP_MID |
| pmacs_window | a left click at (620, 520): the window `pmacs_1` at the swept place and size, buffer `main` | `tutorial_pmacs_window.png`: empty window, mode line `PMACS(fundamental)(52,29) *-1* main  --Top--` |
| pmacs_editor_menu | a right click in the window: the EDITOR MENU | `tutorial_pmacs_editor_menu.png`: the menu's 8 items |
| pmacs_list_buffers | its `List Buffers` item | `tutorial_pmacs_list_buffers.png`: the buffer list |
| pmacs_typed_trigonometric_function | the first file typed, line by line, key by key | `tutorial_pmacs_typed_trigonometric_function.png` |
| pmacs_write_prompt_trigonometric_function | C-x C-w, then the name typed after `Write File:` | `tutorial_pmacs_write_prompt_trigonometric_function.png` |
| pmacs_saved_trigonometric_function | RETURN: the file written, `trigonometric_function.esp > write end` | `tutorial_pmacs_saved_trigonometric_function.png` |
| pmacs_find_prompt_C | C-x C-f, then the name typed after `Find File:`: a new buffer | `tutorial_pmacs_find_prompt_with_user_window.png`, `tutorial_pmacs_find_prompt_hypocycloid_drawer.png` |
| pmacs_typed_C | the file typed | `tutorial_pmacs_typed_with_user_window.png`, `tutorial_pmacs_typed_hypocycloid_drawer.png` |
| pmacs_saved_C | C-x C-s: the save echo | `tutorial_pmacs_saved_with_user_window.png`, `tutorial_pmacs_saved_hypocycloid_drawer.png`: `hypocycloid_drawer.esp > write end`, as Fig. 6-4 |
| system_menu ... compile_C | the Librarian's Catalogue and Compile, as in librarian_program.md, now on the typed files | `tutorial_system_menu.png`, `tutorial_librarian.png`, `tutorial_catalogue_*.png`, `tutorial_compile_*.png` |
| t5_debugger | the system menu's `debugger` | `tutorial_t5_debugger.png`: `debugger_1` and its Variable Window |
| t5_new | `:new(#hypocycloid_drawer,Object1).` | `tutorial_t5_new.png`: `> Success !!`, `Object1 = $hypocycloid_drawer;` |
| t5_initiate | `:initiate(Object1,351).` (since 2026-12-03; before, `:initiate(Object1).`) | `tutorial_t5_initiate.png`: the window `< Hypocycloid >` at the top-left, its circle and `Ratio(2,3,..<350)= ` |
| t5_ratio | a click in that window, `3`, RETURN | `tutorial_t5_ratio.png`: the inner circle and the three-cusp curve, `> Success !!` |
| t5_new2, t5_initiate2, t5_ratio2 | a click in the debugger, `:new(#hypocycloid_drawer,Object2).`, `:initiate(Object2).`, a click in the second window, `4` | `tutorial_t5_new2.png`, `_initiate2`, `_ratio2`: see "Fig. 6-3 as printed" |

Each saved file is version 1 of `me:<class>.esp`. Code for code, it
equals the text the harness used to place (psi/tutorial/<class>.esp from
its class line on), including the leading blanks, `#"0"`, `^` and `%`.
The Librarian then catalogues those versions with the held 6.1 code, as
before. Since T5 nothing is refused: `with_user_window` and
`hypocycloid_drawer` compile whole.

## The Pmacs program's features, labels and sources

| feature | where | label | source |
|---|---|---|---|
| `simpos##pmacs` started by the system menu's `pmacs` item | standin/pmacs.esp | OURS class; the item and class name HELD (login.com) | pmacs.md §1 |
| the window swept before it is made (left click, move, left click) | coordinator.esp `chosen/5`, `swept_first/1`, `swept/5` | RECONSTRUCTED-FROM-MANUAL | TM-134 §6.5 (3), PDF p66: "show a window of any size by mouse" |
| the window at the swept place; both corners inside it | pmacs.esp `place/4` | INFERENCE | as above |
| title `pmacs_<n>` | pmacs.esp | SCREENSHOT | the video (pmacs.md §2) |
| a first buffer `main` | pmacs.esp | OURS | - |
| one pool for every Pmacs; each new Pmacs a fresh first buffer `main`, `main_2`, ... (2026-12-14, live fault (g), owner decision) | pmacs.esp `first_buffer/1`; standard_editor.esp `buffer_pool/2` | PROSE (IPSJ 114007 §3 / Fig. 1, the one pool); INFERENCE (the names) | pmacs.md §4.1 |
| the EDITOR MENU on the right button | pmacs_window (existing) | as pmacs.md §4.2 | TM-229 p6 |
| C-x C-f `Find File:`, C-x C-w `Write File:`, C-x C-s | standard_editor.esp (existing) | as pmacs.md §3 | KWIC kwme.tex, pmacs.md §3 |
| the save echo `<name> > write end` | pmacs_program_editor.esp `written/3` | PRINTED words; that the name is the one typed is INFERENCE | TM-134 Fig. 6-4 (PDF p71) |
| other editors keep `Written! <path>` | standard_editor.esp `written/3` | as before | pmacs.md §4.8 |
| the window redrawn only when no typed key waits | editor_command_interpreter.esp `deferred` | INFERENCE (Emacs redisplay); opt-in, only Pmacs sets it | - |
| the command loop fails back after each input (2026-12-08) | editor_command_interpreter.esp `fails_back` | OURS (memory); opt-in, only Pmacs sets it | readme/live_speed.md "Memory and the Pmacs redraw" |
| the screen redrawn from what changed (2026-12-08) | pmacs_display.esp REDISPLAY FROM WHAT CHANGED, editor_text_buffer.esp THE REDISPLAY'S BOOKKEEPING | OURS (nothing held or printed on Pmacs's redisplay); the same frames | readme/live_speed.md |
| C-x C-z ends the loop, then the window is killed | pmacs.esp | RECONSTRUCTED-FROM-MANUAL (C-x C-z) and INFERENCE | KWIC kwme.tex; exshow :37 |

## T5: the 1985 class `window` and the debugger run

The tutorial's classes send to `:create(#window, W)` (folio 58), SIMPOS
1.0's window class, which is not held. `psi/standin/window.esp` stands in
for it over the held-era standard_io_window stand-in:

- `draw_circle/9` `(W, X, Y, R, 0, 0, 1, 0, or)` (folios 60-61) is drawn
  as draw_circle/7 width 1, solid, `set`. INFERENCE: an OR of black is
  black. Arguments 5, 6 and 8 are uninterpreted (UNKNOWN) and refused
  unless 0.
- `set_point_value(W, X, Y, 1)` draws a BLACK dot. INFERENCE from Figs.
  6-3 and 6-4, which print the curve black on white. The held-era
  stand-in reads 1 as white (INFERENCE 2026-11-26, from saved images).
  The two disagree, and this class keeps TM-134's printed result.
- `write_lines/2` writes the prompt and leaves the cursor on its line.
- `write/2` draws one character. key#lf ends the line, key#cr does
  nothing, and key#del rubs out.
- `read/2` has no echo, because the program writes each digit back
  itself (INFERENCE, folio 58).

Other changes for T5:

- espc: arithmetic with an immediate over 255 (`Ch-#"0"`) takes the
  register form (OURS).
- espc: `set_substring/4` compiles to blt 35 `copy_string_elements(D, P,
  L, S, 0)` (INFERENCE).
- librarian_simpos.py: a class catalogued in the user's package is known
  to the next one compiled there. Before this, `nature with_user_window`
  meant `simpos##with_user_window` (INFERENCE: ESP looks in the user's
  package first).

The debugger then ran (P1/T5) `:new(#hypocycloid_drawer,Object1).` and
`:initiate(Object1).`; since 2026-12-03 it runs Fig. 6-3's whole
dialogue ("Fig. 6-3 as printed" below). A click in the object's window gives it the
keyboard, and `3` RETURN draws the curve: 1,257 points, each through two
`:sin` and two `:cos` of the compiled trigonometric_function.

## Screens compared with TM-134's figures

- **Fig. 6-3 (PDF p68) and Fig. 6-4 (PDF p71):** compared stage by stage
  in "Fig. 6-3 as printed" and "T7" below (2026-12-03). Those replace
  this section's P1/T5 notes (one window at (508, 335), radius 200, the
  process form not run).
- **The Pmacs window** has no printed screen in TM-134. The mode line
  and the EDITOR MENU are those of pmacs.md §2 and §4.2 (the video and
  TM-229).

## Shared files changed

All additive, or with behaviour unchanged for the existing callers:

- `standin/coordinator.esp`:
  - new `swept/5`;
  - `chosen/5` gets a first clause for the items in `swept_first/1`
    (only `simpos##pmacs`).
- `standin/standard_editor.esp`: the `Written! ` echo moved into a new
  method `written/3`. The words are unchanged.
- `standin/editor_command_interpreter.esp`: a new attribute `deferred :=
  0`, and a `then/1` clause that applies only when it is 1.
- `standin/post_queue.esp`: two lists (`objects`, plus a new `back`);
  since F6-22 (2026-12-20) a chain of heap vectors, adding still one step.
  - The order (FIFO) and the frames are unchanged.
  - An add is O(1). Before, it was an append, and the typed drive took
    205 s; it now takes about 90 s.
  - `fep_bridge.py take_output` reads it.
- `espc.py`:
  - the register form for an arithmetic immediate over 255;
  - `set_substring/4` and `copy_string_elements/5` (blt 35);
  - `KNOWN_STANDIN_REFUSALS` is empty (pathname's two predicates
    compile);
  - a fix in `unify`: with `X = Y` and both new, Y's occurrence was
    counted twice. Its register was then given to X while Y still had a
    use, and the next use was a KeyError (paragraph p_imag go5/1).
- `librarian_simpos.py made/2`: classes of the same package are passed
  as `known`.
- New stand-ins: `pmacs.esp`, `pmacs_program_editor.esp`, `window.esp`.
- **2026-12-03** (Fig. 6-3, T7, the gap buffer, Print), additive or for
  the new callers only:
  - `standin/window_pane.esp`: create_hidden_part/7, lift_over/2, the
    `hidden_part` attribute, lay/1 and moved/3 clauses for such panes;
  - `standin/save_memory.esp`: drawn_below/6, kept_below/6;
  - `standin/coordinator.esp`: lifted_in/2 and part_of/3 first clauses
    for hidden-part panes (part_of/3's, and window_pane.esp lay/1's,
    deleted 2026-12-16: "Tests, injections" below);
  - `standin/standard_io_window.esp`: open/1 for `{under, hidden_part}`;
  - `standin/pmacs_window.esp`, `standin/pmacs.esp`: the Pmacs window
    hidden-part;
  - `standin/window.esp`: `{position, 0, 0}` and `{under, hidden_part}`;
  - `standin/editor_text_buffer.esp` (the gap buffer),
    `standin/pmacs_display.esp` (reads through `:text/2`);
  - `standin/librarian.esp` (Print), `librarian_simpos.py` (source/3);
  - `windev.py`: show_part/11, keep_part/11.
  No census or step pin moved (QC_WIN=1 quick checks and the full suite
  pass unchanged).

Pins moved, each checked row by row against bd2704f8 (census dumps), with
no exact row lost:

- kappa2: 16,676 compared / 1,834 exact → 17,537 / 1,876.
- paragraph: 1,835 / 294 → 1,868 / 295.
- `pred under an inlined ->`: 125 → 138.
- fep census: 1,570 → 1,571, and csp census: 9,955 → 9,957. The new rows
  are `written/3`, inherited by pimos_window_editor and fep_editor; they
  fail when run alone.
- test_csp_impl steps: 14,714,295 → 14,714,535, and test_csp_ipl:
  1,843,397 → 1,843,457. Both come from post_queue.esp alone (MEASURED
  with only that file put into a bd2704f8 tree).
- test_mendels_drive: `X + 300` compiles, and runs to 307.
- esp_census refused: 10,518 → 8,781.
- **After merging master bb2258b1** (P5b step 5; recomputed on the
  combined tree, not added):
  - csp census: 9,966 rows, 3,173 / 1,162 / 5,605 / 26. Row by row
    against master's 9,964, the only new rows are the 2 `written/3`.
  - test_csp_impl BOOT_STEPS: 16,610,093 → 16,610,393, from post_queue.esp
    alone (MEASURED in a master tree with only that file and
    fep_bridge.py).
  - The impl steps (14,714,535), the ipl steps (1,843,457), test_espc's
    pins and esp_census (refused 8,781) are as above.

## Tests and injections

(P1/T5, before 2026-12-03:) `psi/test_tutorial.py` had 22 tests and
took about 95 s, because the drive runs once with typing (now 40, about
60 s: "Tests, injections" below). Since P1 it is in `run_tests.sh` (it was in the quick checks only). The new tests are:

- test_typed_equals_placed;
- test_pmacs_window;
- test_pmacs_echo;
- test_pmacs_buffers;
- test_t5_window;
- test_t5_curve;
- test_set_substring;
- test_unify_two_new and test_unify_two_new_temporary (the two branches of the fix);
- test_post_queue_order.

The injections are in `tools/injections/pmacs_program.json`.
`python3 tools/inject_run.py tools/injections/pmacs_program.json` gave
(OBSERVED, 2026-12-03; all 13 caught, each matching its `expect`. Re-run
the same day after Fig. 6-3 and T7, `expect` and this table updated to
the observed sets; two now fail fewer tests: pmacs_not_swept and
swept_size_ignored no longer fail test_stop and test_t5_curve, because
Fig. 6-3's windows are at the top-left now and a misplaced Pmacs window no
longer pushes the save memory over; both are still caught by test_frames,
test_pmacs_window and test_t5_save_memory, and pmacs_not_swept by the T7
tests. percent_not_typed from its own run with `--only`, after its first form
tested code 37, which the drive never sends: it types `%` as JIS
0x2173):

| injection | file | failed |
|---|---|---|
| pmacs_not_swept | psi/standin/coordinator.esp | test_frames, test_pmacs_window, test_t5_save_memory, test_t7_catalogued_twice, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_stop, test_t7_text_pane, test_t7_variables, test_t7_window |
| swept_size_ignored | psi/standin/coordinator.esp | test_frames, test_pmacs_window, test_t5_save_memory, test_t7_frames, test_t7_killed |
| save_words_changed | psi/standin/pmacs_program_editor.esp | test_frames, test_pmacs_echo, test_t7_saved |
| percent_not_typed | psi/standin/editor_command_interpreter.esp | test_catalogue, test_frames, test_held_transcript, test_sin_runs, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_catalogued_twice, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_saved, test_t7_stop, test_t7_text_pane, test_t7_variables, test_t7_window, test_text_pane, test_typed_equals_placed |
| new_buffers_named_main | psi/standin/standard_editor.esp | test_frames, test_pmacs_buffers (2026-12-14: OBSERVED on re-run after the owner's one-pool decision for live fault (g); test_t7_frames, which failed under the pool per program, no longer does) |
| post_queue_lifo | psi/standin/post_queue.esp | test_post_queue_order |
| set_substring_offset | psi/espc.py | test_frames, test_set_substring, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_stop, test_t7_variables, test_t7_window |
| immediate_over_255 | psi/espc.py | test_catalogue, test_frames, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_stop, test_t7_window |
| unify_counts_twice | psi/espc.py | test_unify_two_new_temporary |
| unify_consumes_twice_perm | psi/espc.py | test_unify_two_new |
| user_package_not_known | psi/librarian_simpos.py | test_frames, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_stop, test_t7_window |
| point_drawn_white | psi/standin/window.esp | test_frames, test_t5_curve, test_t5_first_curve, test_t7_curve, test_t7_frames |
| circle_1985_refused | psi/standin/window.esp | test_frames, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_stop, test_t7_window |

## Next

1. ~~Fig. 6-3's manipulator move~~: driven since 2026-12-14 ("Fig. 6-3's
   move" below). Open: the move overlaps the window's old place, so it
   still saves the pane's image (the lifted-image clause); it fits the
   software model's 1,310,720 words, not the board's 65,536 (the board
   build's limit, window.md "Save memory size").
2. **Pmacs:** two left clicks closer together than the double-click time
   merge into `ll`, so the sweep needs a pause between its corners (the
   drive's `quiet`). TM-134 says nothing about the time.
3. **The Librarian's other nine commands** (Check, Uncompile, Save, Load,
   Delete, Info, Classes, Predicates, Execute) answer `not stood in.`;
   TM-134 shows none of them.
4. **Pmacs's save echo of a visited file** is the full pathname with its
   version (`>sys>user>pmpsi>hypocycloid_drawer.esp.2 > write end`);
   Fig. 6-4 shows `hypocycloid_drawer.esp > write end`.
5. kept_below_not_copied and show_part_wrong_way are caught by the
   frame pins and TestHiddenPart's whole-save oracle, not by a check
   that samples the copied pieces themselves.

## Fig. 6-3 as printed, T7, the gap buffer and Print (2026-12-03)

The brief: run Fig. 6-3's actual dialogue, T7 on the tutorial class, make
typing linear, and the Librarian's Print. All four run;
`psi/test_tutorial.py` pins them (40 tests, about 60 s for both drives).

### Fig. 6-3 as printed

- **The stop, measured.** With radius 351 the window is 743 x 807 dots
  (2*(351+20) + 3 by that + 54 + 10, the stand-in's frame). Saved whole
  under it: 37,929 words; the debugger's `> Success !!` then lifts it
  whole (coordinator uncover/3), another 37,929: 92,904 words of 65,536,
  BADSAVE with 5 of the 16 slots in use. So the words ran out, not the
  slots. The whole printed dialogue (two windows) peaks at 137,622 words
  with whole-rectangle saves (MEASURED, the memory enlarged in a scratch
  run).
- **The size of the PSI's save memory** is not in any held document
  (`docs/simpos/m8_stops.md` §1; TM-225 p10 gives only "several to
  several tens of times" the frame memory, a lower bound). Raising
  SAVE_WORDS would be INFERENCE and the frozen-format change that
  `window.md` §7 leaves to H8. So it stays 65,536 words, and **the
  tutorial's windows save less** (TM-225 p10, PROSE: a hidden window's
  image, "all of it or its hidden part", is saved): the MENDELS title
  raise step's option (b), carried over (OURS):
  - `window_pane.esp` create_hidden_part/7: create/7's pane, its under
    saved by save_under/6 (only the box of the windows it covers);
  - lift_over/2: a restack lifts such a pane only over the part it
    changes, and does NOT grow the part to the pane's box; what lies
    under it there is copied out of its under's area (save_memory.esp
    drawn_below/6) and, when it is laid back, the frame there is copied
    back into that area (kept_below/6, which refuses loudly when a window
    below meets the part outside the area);
  - the copies are windev show_part/11 and keep_part/11: the 2026-11-26
    extension's `target` and `copy`, no new device command, so
    `bsv/Win*` and winfb.py are unchanged;
  - lay/1 after a whole lift and move_to/3 keep the cut form
    (save_under_below/7, save_under/6);
  - users: the 1985 `window` (option `{under, hidden_part}`,
    `standin/window.esp`) and the Pmacs program's window
    (`under(hidden_part)`, `standin/pmacs.esp`; `pmacs_window.esp`
    lets an erased pane go before the new one is saved). Every other
    pane keeps create/7's whole save (window M7's and MENDELS's pins).
- **Evidence:** the frames are those of the whole-save run with the
  memory enlarged to 1,048,576 words (identical shas, placed drive);
  every P1 and Librarian frame keeps its pin; the typed drive peaks at
  61,131 words (test_t5_save_memory pins the areas in use at the end).
- **Should SIMPOS free saved areas sooner? No (MEASURED).** The six
  areas in use at Fig. 6-3's end are each the under of a window still on
  the screen (the Librarian's two panes, the debugger's two, Object1's
  and Object2's windows); freeing any would lose what that window
  covers. The overflow came from the size of whole-rectangle saves
  (37,929 words each for Object1), not from areas held too long. The
  areas are freed when a window goes (T7: control-Z's `:kill(W)`).
- **Not exercised by the drives:** window_pane.esp's moved/3 and lay/1
  clauses for hidden-part panes (a move, and a put-back after a whole
  lift). Disabling either was first NOT caught (pim-inject-run, OBSERVED).
  TestHiddenPart (1.3 s, a bare PSI side) now raises a hidden-part
  standard_io_window from under another and moves it: every screen equals
  the same run with whole-rectangle saves, the end equals the start, and
  its under keeps the cut form; hidden_moved_clause_gone fails
  test_unders_cut (the fallback clause draws the same screens but saves
  the whole rectangle). lay/1's hidden-part clause was deleted 2026-12-16
  ("Tests, injections" below): since the window clean-up milestone the
  general clause saves the same cut form.
- **The windows' place, PRINTED:** folio 64's caption (TRANSLATION):
  "the window of ratio 4 has been moved to the centre with the window
  manipulator, but its original display position is the top-left
  corner". So `:create(#window, W)` places it at (0, 0) (before: OURS,
  centred on the mouse).
- **The dialogue** (`tutorial.py` t5_script): `:new(...,Object1).`,
  `:initiate(Object1,351).`, a click in its window, `3`; a click in the
  debugger, `:new(...,Object2).`, `:initiate(Object2).`, a click in the
  second window, `4`. The brief said "351, ratio 4"; the print has 351
  with ratio 3 and the default radius with ratio 4, as driven here.

| stage | screen | vs Fig. 6-3 |
|---|---|---|
| t5_initiate | `tutorial_t5_initiate.png`: the 743 x 807 window at the top-left, its circle, `Ratio(2,3,..<350)= ` | matches the prompt and the place (caption) |
| t5_ratio | `tutorial_t5_ratio.png`: three cusps | matches the first window's curve |
| t5_new2 | `tutorial_t5_new2.png`: the debugger raised over the window's right edge | Fig. 6-3 also has the debugger over the first window |
| t5_initiate2 | `tutorial_t5_initiate2.png`: the second window over the first, `<199)= ` | |
| t5_ratio2 | `tutorial_t5_ratio2.png`: four cusps; the debugger's four goals, each `> Success !!`; the Variable Window's `Object1 = ...,` and `Object2 = ...;` | matches the dialogue and the Variable Window's lines; DIFFERS: Object1's 743-dot window covers the left 23 dots of the Variable Window and the Librarian's panes (stacking: it was made after them; the same frame as the enlarged-memory whole-save run, placed shas identical, so not a lift_over artefact); the second window at the top-left until the move (t5_moved below), so here it hides `Ratio(2,3,..<350)= 3` and part of the first curve; `debugger_1` (theirs `debugger_3`); the status band's user and version are the boot route's |

| t5_manipulator | `tutorial_t5_manipulator.png`: the middle button over the second window, the WINDOW MANIPULATOR menu (OURS menu, TM-125 p8's items) | Fig. 6-3 shows the real manipulator as a window `..nipulator_1` with `abort` (not stood in) |
| t5_move | `tutorial_t5_move.png`: MOVE, the window's outline at the mouse, (344, 7) | |
| t5_moved | `tutorial_t5_moved.png`: the second window at (344, 7); `Ratio(2,3,..<350)= 3` and the first curve's left cusp drawn again | matches the caption's move and the two windows' arrangement; DIFFERS as t5_ratio2 (Object1's window over the debugger's left part, the stand-in's window sizes) |

### Fig. 6-3's move (2026-12-14)

The brief (owner 2026-12-13, "do recommended": "frame-to-frame copy when
not overlapping"):

- **The place, MEASURED:** TM-134 PDF p68 (folio 64) at 300 dpi: the
  second window's left border is 507 px right of the first window's
  (the screen's x 0) and its top 10 px below; the screen's 1,280 dots
  are 1,888 px, so (344, 7), +-2 dots (`tutorial.py` FIG63_PLACE). The
  caption says "the centre"; the figure puts it between the first window's
  left part and the debugger.
- **The drive** (`tutorial.py` t5_script, stages t5_manipulator, t5_move,
  t5_moved): the middle button at OBJECT2_AT opens the WINDOW
  MANIPULATOR (coordinator.esp, OURS menu), MOVE (MEASURED at (311, 275)
  on the drawn menu), the mouse to (344, 7), a left click there.
  coordinator move/4 raises the window, window_pane.esp move_to/3 moves
  it, has_been_reshaped/1 tells the window.
- **The move** overlaps the window's old rectangle (446 x 513 at (0, 0)
  to (344, 7)), so window_pane.esp moved/3's lifted-image clause moves it
  (as before; it now fits the software model's save memory, 1,310,720
  words since 2026-12-13).
- **The frame-to-frame clause (OURS):** a hidden-part pane moved clear of
  its old rectangle keeps no image of itself: its new under is saved
  (save_under/6, cut form), its dots copied across in the frame by the
  device's copy, and its old under drawn back. TestHiddenPart moves its
  hidden-part window from (330, 280) to (60, 150), over the window below,
  and back (so the raise after it still lifts the pane over `top`):
  every screen equals the whole-save run's, the new under is the cut form
  (box [200, 200, 297, 271], the window below's part), and the device
  log holds one frame copy 237 x 121 from (330, 280) to (60, 150) and no
  save of the pane's size (test_disjoint_move_frame_to_frame).
- **Tests:** test_t5_moved (the first window left of x 344 as t5_ratio
  drew it, but for t5_ratio's block cursor at rows 34-47; the second
  window dot for dot at its new place), test_t5_top_left (the panes'
  places after the move), test_frames (three new stages).
- **Injections, OBSERVED** (`tools/injections/fig63_move.json`, 4 of 4
  caught as documented):
  frame_to_frame_clause_gone: test_disjoint_move_frame_to_frame,
  test_unders_cut; frame_to_frame_old_under_kept:
  test_screens_as_whole_saves, test_unders_cut; apart_takes_overlap (an overlapping move
  taken as apart): test_frames, test_screens_as_whole_saves,
  test_t5_moved, test_t5_save_memory, test_unders_cut;
  fig63_move_not_driven: test_frames, test_t5_moved, test_t5_top_left.
- **The older tables re-run** (2026-12-14): `tutorial.json` (8 of 8;
  held_catalogue_skipped also fails test_t5_moved), `tutorial_me.json`
  (16 of 16; kill_menu re-pinned, the menu opens over the moved window),
  `tutorial_t7.json` (expects set to OBSERVED, the file's `about` says
  why; window_whole_save, pmacs_whole_save and erased_pane_counted now
  fail only test_t5_save_memory, since the save memory no longer
  overflows; hidden_moved_clause_gone now also fails test_t5_save_memory,
  as Fig. 6-3's move goes through that clause; part_grown_for_hidden and
  hidden_lay_clause_gone dropped, NOT caught on master 84040ebe too; the
  two clauses they disabled were deleted 2026-12-16, see "Tests,
  injections").
  The injection table above is the 2026-12-03 state; the json files are
  current. `pmacs_program.json`'s percent_not_typed no longer applies
  (its line in editor_command_interpreter.esp is gone): Pmacs's files,
  left to the Pmacs agent.

### T7: the process form, Fig. 6-4

`python3 -I psi/tutorial.py --t7` is a second session (Fig. 6-4 is one:
its debugger is `debugger_1`), on the three files of the first put on the
disk (place(), code for code what Pmacs saves, test_typed_equals_placed):

- the Librarian catalogues and compiles trigonometric_function and
  with_user_window, prints with_user_window, catalogues and compiles
  hypocycloid_drawer (version 1);
- Pmacs (swept at the lower left, clear of the Librarian, OURS) visits
  hypocycloid_drawer.esp (C-x C-f) and edits it into folio 66's process
  form with C-n, C-a, C-k and typing (`edit_keys`, OURS: line by line
  from difflib, 115 keys and 1,422 typed characters), then C-x C-s:
  version 2, code for code `psi/tutorial/hypocycloid_drawer_process.esp`;
- a click on the Command pane's title gives it the keyboard back; the
  class is catalogued (the held reader reads version 2) and compiled
  again, so the text pane ends with Fig. 6-4's 21 lines: `Printed.`,
  then the class catalogued and compiled twice;
- the debugger: `:create(#hypocycloid_drawer,300,Cyc).`,
  `:create(#process,Proc).`, `:activate(Proc,Cyc).`, each `> Success
  !!`, the Variable Window `Cyc = $hypocycloid_drawer,` `Proc =
  $process;`; a click in the window, `6`: the six-cusped curve and `Any
  key(End=^Z)?`; control-Z: `:kill(W)`, the window gone and what it
  covered drawn back.

`psi/tutorial/hypocycloid_drawer_process.esp` is tm0134_p70.esp (PRINTED)
plus folios 60-61's locals, corrections marked (C8: `2+(` -> `2*(`, the
window must hold Fig. 6-4's whole circle of radius 300; C9: `:operat` ->
operate). test_process_form_differs_only_where_corrected checks it.

| stage | screen | vs Fig. 6-4 |
|---|---|---|
| t7_print | `tutorial_t7_print.png`: `Printed.` | matches the first line |
| t7_find, t7_edited, t7_saved | `tutorial_t7_find.png`, `_edited`, `_saved`: the buffer visited, edited, saved | no printed screen |
| compile_hypocycloid_drawer_t7_process | `tutorial_compile_hypocycloid_drawer_t7_process.png` | the text pane's last 20 lines match the figure's prefixes; DIFFERS: ours keeps an empty cursor row at the bottom, so `Printed.` has scrolled off (the figure shows it) |
| t7_activate | `tutorial_t7_activate.png`: the window at the top-left | |
| t7_ratio | `tutorial_t7_ratio.png` | matches: the window `< Hypocycloid >` at the top-left with `Ratio(2,3,..<299)= 6`, `Any key(End=^Z)?` and the cursor, the six-cusped curve with the rolling circle at the bottom; debugger_1's three goals and Variable Window; the Librarian Text behind them; Pmacs at the lower left under the window. DIFFERS: Pmacs's echo is the full pathname (Next 4); no file_manipulator_1 window; places and sizes of the other windows are OURS |
| t7_end | `tutorial_t7_end.png`: after control-Z | not printed (§6.6's prose) |

### The gap buffer

editor_text_buffer kept the text as a list and inserted with insert/4,
copying the list up to the point at every key: 90% of the kl0 steps of
typing the first file (5.7 M of 6.35 M, MEASURED). Since this step the
text is a gap buffer in a 16-bit string (OURS; the structure of
Emacs-like editors, IPSJ 114007 calls Pmacs "Emacs-like"); the list is
made only when read (text/2; `:text/2` for pmacs_display). Every frame
of the typed drive keeps its pin, and test_gap_buffer checks 300 random
inserts and deletes against a Python list. The typed drive takes 31 s
(was 95 s).

### Print

The Librarian's Print asks `Input Class Name.` (INFERENCE, as Compile),
then prints `Printed.` (PRINTED, Fig. 6-4's first line). The class's
catalogued source text goes to `#librarian!printed` (OURS: no printer is
stood in), from `:source(#library, Name, ^Text)` (OURS,
`librarian_simpos.py`). A class not catalogued: `Not printed.` (OURS).

### Tests, injections

New tests: test_t5_top_left, test_t5_save_memory, test_t5_first_curve,
test_gap_buffer, test_process_form_differs_only_where_corrected, and
TestT7's ten, TestHiddenPart's three (40 tests in all). Changed: test_t5_window (both windows), test_t5_curve
(Fig. 6-3's last frame), FRAMES (the T5 stages). The injections are in
`tools/injections/tutorial_t7.json`, all 16 caught (pim-inject-run,
re-run after TestHiddenPart was added; the table is that 2026-12-03 state,
the json is current, 14 injections since 2026-12-14):

| injection | file | failed |
|---|---|---|
| window_not_top_left | `window.esp` | test_frames, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_stop, test_t7_window |
| window_whole_save | `window.esp` | test_frames, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window |
| part_grown_for_hidden | `coordinator.esp` | (dropped 2026-12-14, clause deleted 2026-12-16) test_frames, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window |
| kept_below_not_copied | `save_memory.esp` | test_frames, test_screens_as_whole_saves |
| pmacs_whole_save | `pmacs.esp` | test_frames, test_stop, test_t5_curve, test_t5_save_memory, test_t5_top_left, test_t5_window |
| erased_pane_counted | `pmacs_window.esp` | test_frames, test_stop, test_t5_curve, test_t5_save_memory, test_t5_top_left, test_t5_window |
| gap_down_off_by_one | `editor_text_buffer.esp` | test_gap_buffer, test_t7_catalogued_twice, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_saved, test_t7_stop, test_t7_text_pane, test_t7_variables, test_t7_window |
| gap_never_grows | `editor_text_buffer.esp` | test_catalogue, test_frames, test_gap_buffer, test_held_transcript, test_pmacs_buffers, test_pmacs_echo, test_sin_runs, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_catalogued_twice, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_saved, test_t7_stop, test_t7_text_pane, test_t7_variables, test_t7_window, test_text_pane, test_typed_equals_placed |
| print_word | `librarian.esp` | test_t7_frames, test_t7_text_pane |
| print_nothing_kept | `librarian.esp` | test_t7_printed |
| process_size_misprint | `hypocycloid_drawer_process.esp` | test_t7_curve, test_t7_frames |
| operate_no_kill | `hypocycloid_drawer_process.esp` | test_process_form_differs_only_where_corrected, test_t7_frames, test_t7_killed |
| show_part_wrong_way | `windev.py` | test_frames, test_screens_as_whole_saves |
| edit_keys_no_kill | `tutorial.py` | test_t7_catalogued_twice, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_saved, test_t7_stop, test_t7_text_pane, test_t7_variables, test_t7_window |
| hidden_lay_clause_gone | `window_pane.esp` | (dropped 2026-12-14, clause deleted 2026-12-16) test_unders_cut |
| hidden_moved_clause_gone | `window_pane.esp` | test_unders_cut |

**Two clauses deleted (2026-12-16, owner "do recommended" 2026-12-15).**
`coordinator.esp` part_of/3's clause for a hidden-part pane and
`window_pane.esp` lay/1's clause for one were each ENTERED (a probe
calling a missing method from each body failed test_tutorial.py: the
first in setUpClass and eight T5 tests, the second in setUpClass;
pim-inject-run, OBSERVED) but did what the next applicable clause does:
part_of's, because a hidden-part pane is never a frame (`frame := yes`
only in create_frame/8, `hidden_part := yes` only in create_hidden_part/7),
so it fails framed/1 and the last clause passes the box on unchanged;
lay/1's, because every caller (coordinator.esp unpeel/1, raised/2,
lowered/4) lays the pane of a window then in the stack, where
save_memory.esp save_under_laid/7 counts the windows below it
(laid_below/3 = below_pane/3), as save_under_below/7 did, over the same
rectangle. That is why part_grown_for_hidden and hidden_lay_clause_gone
were not caught; test_tutorial.py (42 tests) passes unchanged without them.

## T1 and T6: from the `me`/`me` login to shut down (2026-12-10)

`python3 -I psi/tutorial.py --me [--png DIR]` runs the whole tutorial as
one session: SIMPOS boots to a login prompt, `me`/`me` is typed, then the
P1, L1-L3 and T5 stages as before, then TM-134 §6.5 (6): the debugger
killed from the system menu and `shut down`. `psi/test_tutorial_me.py`
pins it (about 20 s). The default boot (`fep_bridge.BOOT`, `pmpsi`
logged in by the boot program) is unchanged, so no earlier pin moved.

| Piece | What it does | Label |
|---|---|---|
| `fep_bridge.BOOT_TYPED`, `PsiSide(typed_login=True)`, `simpos_live.Session(typed_login=True)` | BOOT without its pmpsi login; the coordinator starts with no user (empty menu, blank band), then `login_program` runs in its own process | OURS (probe) |
| `standin/login_program.esp` | a `LOGIN` window centred, `user     > ` and `password > ` (the password not echoed), the held `pimfep##simpos_user` create/4 and setup_process/2, `Login incorrect.` and the prompts again on a refusal, the window killed (the screen "returns to blank"), `:logged_in(#coordinator, SU)` | the dialogue RECONSTRUCTED-FROM-MANUAL (TM-134 PDF p66, folio 62); the prompts PRINTED for 7.x (gog-esp INSTALL.e:19-20, 37-38), INFERENCE for 1.0; window, class name and bodies OURS |
| `standin/user.esp` identify/4 | `me`/`me`, when no registered user answers, is a new user `me`, rank `general`; a name or password that is not a string fails (the CSP census's unbound rows stay failures) | RECONSTRUCTED-FROM-MANUAL (folio 62: "an unregistered user types "me" for both ... login as a general user") |
| `simpos_fs.mount(homes=...)`, `ME_UNREGISTERED` | the held login.com also in `>sys>user>me` (me: is `user:<name>`, held create/4); its define then makes me: `>sys>user>pmpsi` again (HELD), so the files are saved where the other sessions save them | INFERENCE (the held INSTALL line "copy ... login.com to me:", done as `me`) |
| `coordinator.esp` logged_in/2 | the coordinator's process takes the user and world, reads the login file, adds the system items, redraws the band: `USER : me` (TM-134 PDF p68, SCREENSHOT) | OURS (order, selector) |
| `coordinator.esp` system_items/1 | `garbage collection` and `shut down` at the end of the login file's last column (the held login.com's second column has room, so the menu keeps its size and every item its place); only after a typed login | labels PRINTED (TM-181 p3; TM-143 p3); place OURS |
| `coordinator.esp` shut_down/1 | every program started from the menu that has a window exterminated, every window killed top first, then no event taken (`shut`) | RECONSTRUCTED-FROM-MANUAL (TM-134 PDF p67, folio 63: "if "shut down" is chosen, every window vanishes and it ends"); body OURS. The held archives hold no SIMPOS shut down (grepped: only kappa2's DBMS file manager and PIMOS's shutdown server) |
| `garbage collection` (C7) | counted in `collections`; since 2026-12-27 it collects and shows the figures ([`interpreter_gc.md`](interpreter_gc.md)) | OURS |

What the test checks: the band before login reads `USER :`, after it
`USER : me`; after `kill` the screen above the band is the one before the
debugger was started (`compile_hypocycloid_drawer`), as folio 63 says the
debugger's and its objects' windows vanish; after `shut down` the whole
screen is the one right after login, and the coordinator holds no window;
a wrong password gives `Login incorrect.`; `pmpsi` logs in typed too.
Screens: `docs/simpos/screens/tutorial_me_{login_prompt,login_typed,
login,kill_menu,kill,shut_down_menu,shut_down}.png`.

Open: the system items appear only after a typed login (adding them to
the default boot's menu would move every pinned frame that shows the menu
open); the other printed system items (user process list, window
manipulator, network, shell, whiteboard, kanakan initiate, login) are not
stood in, nor is a logout and second login.

S24 in the same test file: `stop_watch` through the ESP manual's Example
1 sequence (the clock set by hand); `call_counter` (new,
`standin/call_counter.esp`): the table's 38 selectors, the PRINTED
defaults, the settings read back, count_stop/1 failing when not started
(held caller cal-esp purs.esp:375), the counting refusing loudly. The
counting is reachable: a probe with kl0's trace hook (Machine.trace) and
each code's predicate entry offsets (Code.preds) counts Example 2's run
on [0,1,2,3,4] as partition/local/4 15, quicksort/local/3 11, quicksort
(class) 1, the printed rows exactly; not wired (a Python model in a
shared module; the hook is shared with mendels.py; the printed total, 81
from the RATE column, is unexplained by the three rows' 27).

### Injections (OBSERVED 2026-12-10, `tools/injections/tutorial_me.json`, 16 of 16 caught; kill_not_exterminating was missed at first and caught after test_shut_down checked the processes' status)

| Injection | File | Failed (OBSERVED) |
|---|---|---|
| me_not_accepted | `user.esp` | test_files_saved_in_pmpsi, test_footer, test_frames, test_garbage_collection_and_after_shut_down, test_kill_restores, test_shut_down, test_user, test_wrong_password_asks_again |
| me_any_password | `user.esp` | test_wrong_password_asks_again |
| password_echoed | `login_program.esp` | test_frames, test_login_prompt, test_wrong_password_asks_again |
| no_logged_in | `login_program.esp` | test_files_saved_in_pmpsi, test_footer, test_frames, test_garbage_collection_and_after_shut_down, test_kill_restores, test_registered_user_typed, test_shut_down, test_user, test_wrong_password_asks_again |
| login_window_kept | `login_program.esp` | test_frames, test_garbage_collection_and_after_shut_down, test_shut_down |
| no_status_redraw | `coordinator.esp` | test_footer, test_frames, test_registered_user_typed, test_wrong_password_asks_again |
| no_shut_down_item | `coordinator.esp` | test_frames, test_garbage_collection_and_after_shut_down, test_shut_down |
| shut_down_keeps_windows | `coordinator.esp` | test_frames, test_shut_down |
| events_after_shut_down | `coordinator.esp` | test_garbage_collection_and_after_shut_down |
| gc_not_counted | `coordinator.esp` | test_garbage_collection_and_after_shut_down |
| kill_not_exterminating | `coordinator.esp` | test_shut_down |
| typed_boot_logs_in_pmpsi | `fep_bridge.py` | setUpClass, test_garbage_collection_and_after_shut_down, test_registered_user_typed, test_wrong_password_asks_again |
| cc_stop_unguarded | `call_counter.esp` | test_start_stop |
| cc_threshold_default | `call_counter.esp` | test_defaults_printed |
| cc_counting_succeeds | `call_counter.esp` | test_counting_refuses |
| watch_interval_reversed | `stop_watch.esp` | test_example_1 |
