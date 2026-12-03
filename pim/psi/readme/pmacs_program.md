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
system after login: 26 stages, about 130 s, most of it typing the three
files key by key. `--placed` puts the files on disk as before (OURS) and
skips the Pmacs stages.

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
| t5_initiate | `:initiate(Object1).` | `tutorial_t5_initiate.png`: the window `< Hypocycloid >`, its circle and `Ratio(2,3,..<199)= ` |
| t5_ratio | a click in that window, `3`, RETURN | `tutorial_t5_ratio.png`: the inner circle and the three-cusp curve, `> Success !!` |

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
| the EDITOR MENU on the right button | pmacs_window (existing) | as pmacs.md §4.2 | TM-229 p6 |
| C-x C-f `Find File:`, C-x C-w `Write File:`, C-x C-s | standard_editor.esp (existing) | as pmacs.md §3 | KWIC kwme.tex, pmacs.md §3 |
| the save echo `<name> > write end` | pmacs_program_editor.esp `written/3` | PRINTED words; that the name is the one typed is INFERENCE | TM-134 Fig. 6-4 (PDF p71) |
| other editors keep `Written! <path>` | standard_editor.esp `written/3` | as before | pmacs.md §4.8 |
| the window redrawn only when no typed key waits | editor_command_interpreter.esp `deferred` | INFERENCE (Emacs redisplay); opt-in, only Pmacs sets it | - |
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

The debugger then runs `:new(#hypocycloid_drawer,Object1).` and
`:initiate(Object1).`. A click in the object's window gives it the
keyboard, and `3` RETURN draws the curve: 1,257 points, each through two
`:sin` and two `:cos` of the compiled trigonometric_function.

## Screens compared with TM-134's figures

- **Fig. 6-3 (PDF p68), debugger_3 and two Hypocycloid windows:**
  - Matches:
    - the dialogue's shape: `:- :new(#hypocycloid_drawer,Object1).`,
      `> Success !!`, an empty line, `:- :initiate(Object1).`, `> Success
      !!`;
    - the Variable Window line `Object1 = $hypocycloid_drawer;`;
    - the window title `< Hypocycloid >`;
    - its prompt for radius 200, `Ratio(2,3,..<199)= ` followed by the
      typed digit (Fig. 6-3's second window: `<199)= 4`);
    - the outer circle, the rolling circle at the bottom inside it, and
      the curve with ratio-many cusps on the outer circle, one at its
      bottom.
  - Differs:
    - our ratio is 3, theirs 4 in that window;
    - the figure's first window, `:initiate(Object1,351)`, does not run
      to the end (see Next); T5 ran `:initiate(Object1)`, radius 200;
    - the window's place is OURS: (508, 335), from the stand-in's
      default, where TM-134 moved it by the manipulator.
    - the debugger is `debugger_1` at the stand-in's place, theirs
      `debugger_3`.
- **Fig. 6-4 (PDF p71):**
  - Matches: Pmacs's line `hypocycloid_drawer.esp > write end`, which
    is the echo line of `tutorial_pmacs_saved_hypocycloid_drawer.png`.
  - Differs:
    - the figure shows the echo cut at its left under another window,
      and its Pmacs window's place is not visible;
    - the process form (T7, `:create(#hypocycloid_drawer,300,Cyc)`) is
      not run on the tutorial class yet.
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
- `standin/post_queue.esp`: two lists (`objects`, plus a new `back`).
  - The order (FIFO) and the frames are unchanged.
  - An add is O(1). Before, it was an append, and the typed drive took
    205 s; it now takes about 90 s.
  - `fep_bridge.py take_output` reads both lists.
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

`psi/test_tutorial.py` has 22 tests and takes about 95 s, because the
drive runs once with typing. Since P1 it is in `run_tests.sh` (it was in the quick checks only). The new tests are:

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
(OBSERVED, 2026-12-03; all 13 caught, each matching its `expect`;
percent_not_typed from its own run with `--only`, after its first form
tested code 37, which the drive never sends: it types `%` as JIS
0x2173):

| injection | file | failed |
|---|---|---|
| pmacs_not_swept | psi/standin/coordinator.esp | test_frames, test_pmacs_window, test_stop, test_t5_curve |
| swept_size_ignored | psi/standin/coordinator.esp | test_frames, test_pmacs_window, test_stop, test_t5_curve |
| save_words_changed | psi/standin/pmacs_program_editor.esp | test_frames, test_pmacs_echo |
| percent_not_typed | psi/standin/editor_command_interpreter.esp | test_catalogue, test_frames, test_held_transcript, test_sin_runs, test_stop, test_t5_curve, test_t5_window, test_text_pane, test_typed_equals_placed |
| new_buffers_named_main | psi/standin/standard_editor.esp | test_frames, test_pmacs_buffers |
| post_queue_lifo | psi/standin/post_queue.esp | test_post_queue_order |
| set_substring_offset | psi/espc.py | test_frames, test_set_substring, test_stop, test_t5_curve, test_t5_window |
| immediate_over_255 | psi/espc.py | test_catalogue, test_frames, test_stop, test_t5_curve, test_t5_window |
| unify_counts_twice | psi/espc.py | test_unify_two_new_temporary |
| unify_consumes_twice_perm | psi/espc.py | test_unify_two_new |
| user_package_not_known | psi/librarian_simpos.py | test_frames, test_stop, test_t5_curve, test_t5_window |
| point_drawn_white | psi/standin/window.esp | test_frames, test_t5_curve |
| circle_1985_refused | psi/standin/window.esp | test_frames, test_stop, test_t5_curve, test_t5_window |

## Next

1. **Fig. 6-3's first window**, `:initiate(Object1,351)`. Its window is
   742 x 796 dots (2*(351+20), plus 54: folio 60). It is made and drawn
   at (358, 137), with its circle and the prompt `Ratio(2,3,..<350)= `
   (prototype run, 2026-12-03). After the click and the ratio, the run
   stops at `bitmap_display save/7: winfb status 4`. The debugger
   (standard_io_window → coordinator → save_memory) is then saving the
   area under a window it shows. Status 4 is BADSAVE (psi/winfb.py
   `save_area`): the window box's save memory (65,536 words) or its 16
   slots are used up. The area of the 742-dot window alone is 47 x 796 =
   37,412 words. Which limit was hit is NOT YET MEASURED. Fixing either
   means a bigger save memory in the window box model and its Bluesim
   twin, or freeing saved areas sooner.
2. **T7 on the tutorial class:** `:create(#hypocycloid_drawer,300,Cyc)`
   and the process form (folio 66, the as_program variant).
3. **Typing cost:** editor_text_buffer `insert/4` on a list is
   quadratic. A gap buffer (IPSJ 114007) would make typing linear.
4. **Pmacs:** two left clicks closer together than the double-click time
   merge into `ll`, so the sweep needs a pause between its corners (the
   drive's `quiet`). TM-134 says nothing about the time.
