# The Librarian program and the TM-134 tutorial (2026-12-02)

Recreation plan §1.3 milestones TA, L1, L2 and L3
([`docs/recreation_plan.md`](../../docs/recreation_plan.md)). The owner's
goal (2026-12-02): "start with the basics, like the librarian and pmacs
first. We want the system usable so you can use it in a tutorial". The
acceptance script is TM-134 §6.4-6.7 (`docs/nonlocal/lit/trtm/tm0134.pdf`,
PDF pp.59-72, read as page images).

**Era (ASSUMPTION, the lead's recommendation pending the owner):** the
held SIMPOS 6.1 Librarian classes run, with TM-134's (SIMPOS 1.00) words in
the text pane and TM-143's (1.5x) command names.

## What runs

`python3 -I psi/tutorial.py --png DIR` runs, from the system after login:

| stage | what happens | screen |
|---|---|---|
| files | the three class files put in `me:` (`>sys>user>pmpsi`), version 1: since P1 (2026-12-03) typed in Pmacs ([`pmacs_program.md`](pmacs_program.md)); `--placed` still puts them directly (OURS) | `tutorial_pmacs_*.png` |
| system_menu | two right clicks open the system menu | `docs/simpos/screens/tutorial_system_menu.png`: the menu with its `librarian` item |
| librarian | its `librarian` item starts `simpos##librarian` | `tutorial_librarian.png`: the `Command` pane (12 items) and an empty `<< Librarian Text >>` |
| catalogue_C | Catalogue, then the class name and the file name typed after `@ ` | `tutorial_catalogue_trigonometric_function.png`, `tutorial_catalogue_with_user_window.png`, `tutorial_catalogue_hypocycloid_drawer.png`: the dialogue, `Registering C ...`, `Registered C.` |
| compile_C | Compile, then the class name | `tutorial_compile_trigonometric_function.png`, `tutorial_compile_with_user_window.png`, `tutorial_compile_hypocycloid_drawer.png`: `Compiling C ...`, `Compiled C.` |

The classes go in TM-134's order (PDF p66, folio 62): trigonometric_function,
with_user_window, hypocycloid_drawer. The whole run takes about 2 s.

Behind the pane, Catalogue runs the **HELD COPY** of SIMPOS 6.1's
`library_utility` catalogue/2 (cil `src/ds_bep.esp:3123-3518`, unedited).
Its own transcript goes to a window that is never shown (OURS):
`Catalogging ">sys>user>pmpsi>trigonometric_function.esp.1"...` and then
`   trigonometric_function`. The held chain it walks is
catalogue_one → read_term_and_catalogue → catalogue_by_tap → analize_term →
catalogue_term → set_local_disk_version → make_class_objects
(librarian.md §5).

After Compile, `trigonometric_function` is a class in the machine.
`:sin(#trigonometric_function, 0.785398, X)` gives X = 0.7071066. TM-134
folio 50 prints 0.707105. An integer argument fails (folio 50 (a)).

## Screens compared with Figs. 6-3 and 6-4

Fig. 6-4 (PDF p71, folio 67) is the only printed screen of the Librarian's
text pane. Its legible text is in
`docs/simpos/printed/listings/tm0134_p68_p71_figs.txt`.

- **Matches:**
  - the title `<< Librarian Text >>`;
  - `Input Class Name.`;
  - `@ ` followed by the typed name (`@ hypocycloid_drawer`);
  - each Catalogue asks two questions and prints two lines starting
    `Regist`;
  - each Compile asks one question and prints two lines starting
    `Compil`;
  - the text is a scrolling pane in the default font.
- **Does not match, or not shown:**
  - Fig. 6-4's first line `Printed.` comes from a Print command, stood
    in since 2026-12-03 (T7, [`pmacs_program.md`](pmacs_program.md)
    "Print"; T7's session ends with the figure's 21 lines);
  - the words after `Input ` in Catalogue's second question and after
    `Regist`/`Compil` are hidden in the figure. Ours are INFERENCE;
  - the window's place and size are OURS. Fig. 6-4 has the pane at
    centre with 21 visible lines, ours has 21 lines at (440, 120);
  - TM-143 p3's command pane centres its items, ours are left-aligned
    (as_menu.esp's single column);
  - Fig. 6-4's debugger_1 and Hypocycloid windows are T7, run since
    2026-12-03 (`tutorial.py --t7`); file_manipulator_1 is a stand-in
    since 2026-12-10 ([`simpos_tools.md`](simpos_tools.md)), not in the
    tutorial's run.
- **Fig. 6-3 (PDF p68):** debugger_3 runs `:new(#hypocycloid_drawer,...)`
  and `:initiate(...)`. That is T5. It was not reached on 2026-12-02,
  because espc refused initiate/1. It runs since 2026-12-03
  ([`pmacs_program.md`](pmacs_program.md)).

## Labels

| piece | label |
|---|---|
| `psi/standin/librarian.esp` class `librarian`: two windows, twelve command names | RECONSTRUCTED-FROM-MANUAL (TM-143 p3; places OURS) |
| `Input Class Name.`, `@ ` | PRINTED (Fig. 6-4) |
| `Input File Name.`, `Registering`/`Registered`/`Compiling`/`Compiled` | INFERENCE (Fig. 6-4's prefixes) |
| Print: `Input Class Name.` INFERENCE, `Printed.` PRINTED (Fig. 6-4), the text kept in `#librarian!printed` OURS (2026-12-03) | see the label column |
| the nine other commands: Execute, Save, Load, Classes, Info since 2026-12-10, Check, Uncompile, Delete, Predicates since 2026-12-13 ([`simpos_tools.md`](simpos_tools.md) sections 2, 2a); none answers `<Command>: not stood in.` any more | see there |
| class `librarian_command_menu` (multi_column_menu + as_input) | OURS |
| `psi/librarian_simpos.py`: held classes compiled into package `spec_ds` | HELD COPY, unedited |
| library models get_class_id_in_package/6, catalogue_class/2, make_class_template_from_internal_format/4, abolish_class_object/2, update_class_source_file/4, register/2 | INTERPOLATED (selector HELD COPY; body OURS) |
| library compile/2 (the L3 hook to espc), catalogued/2 | INTERPOLATED / OURS |
| `standin/librarian_version.esp`, `librarian_delete.esp`, `librarian_package.esp`, `librarian_spy.esp`, `librarian_reference.esp`, `librarian_fdd.esp`, `librarian_subroutine.esp`, `as_assert_utility.esp`, `librarian_catalogue.esp`, `as_class_maker.esp`, `compiler_error_reporter.esp`: the eleven natures (librarian_catalogue's three methods, as_class_maker make_all_classes/2; nine empty) | INTERPOLATED (names HELD COPY; bodies OURS) |
| `standin/esp_macro_expander.esp`, `esp_macro_expander_for_compiler.esp` (identity expand_definition/5) | INTERPOLATED (selector HELD COPY; body OURS) |
| `standin/editor_yank_buffer.esp`, `named_yank_buffer_subsystem.esp` | INTERPOLATED (selector HELD COPY; body OURS) |
| the reader's `{class, {has, Name, Text}}` with Text the source | shape KNOWN (ds_bep.esp:2838-2843, :1335); Text OURS |
| the file placed on disk instead of typed | OURS (T3) |

## The transcriptions (TA)

`docs/simpos/printed/listings/`, PRINTED, misprints kept and listed in
each header:

| file | TM-134 page | what |
|---|---|---|
| `tm0134_p53.esp` | PDF p53, folio 49 | Example 13, exponent/2 (clauses, not run) |
| `tm0134_p54.esp` | PDF p54, folio 50 | Example 14, trigonometric_function |
| `tm0134_p62.esp` | PDF p62, folio 58 | with_user_window |
| `tm0134_p64-65.esp` | PDF pp64-65, folios 60-61 | hypocycloid_drawer, the subroutine form |
| `tm0134_p70.esp` | PDF p70, folio 66 | hypocycloid_drawer, the as_program changes |
| `tm0134_p68_p71_figs.txt` | PDF pp68, 71 | Figs. 6-3 and 6-4, the legible text |

The runnable copies are `psi/tutorial/<class>.esp`. Each correction is
listed in the file's header and marked `% CORRECTED` on its line.
`test_runnable_differs_only_where_corrected` checks that every other line
is the printed one. The corrections:

- the printed margin marks (①...⑩) are left out;
- TM-134's `1.0^-5` is written `0.00001` (INFERENCE);
- obvious misprints are fixed: `coc`, `recerse_decode`, `W<R1`, `Size_x`;
- the Japanese comments are given in English, because kl0 has no codes
  for kanji text.

What espc refuses after the corrections (the Librarian keeps the class,
without these predicates, and lists them in the entry's `refused`):

- `with_user_window`: check_character/6, because `Ch-#"0"` is an
  arithmetic immediate over 255 (`#"0"` is JIS 0x2330). The three locals
  that call it are refused with it;
- `hypocycloid_drawer`: initiate/1, because `set_substring/4` has no
  witnessed opcode.

## Shared files changed (additive)

- `psi/kl0_opcodes.tsv`:
  - row `blt 0c list` (KNOWN-PLAINTEXT, kappa##kappaUPT_ACC_KP @6ea);
  - row `blt 02 floating_point` (KNOWN-PLAINTEXT, kappa##kappaHLC_join_hash
    get_key_value/2 @7b; name PRINTED TM-134 folio 50; mnemonic FLT?
    from pu_sysinit 102).
- `psi/kl0.py`:
  - handlers op_list and op_floating_point;
  - a generic `method/3` answer in send (INTERPOLATED, ds_bep.esp:3205);
  - `librarian_simpos.install` imported at the end.
- `psi/espc.py`:
  - BUILTINS list/1, floating_point/1, area_top_pointer/3;
  - a local predicate of a class now shadows a built-in of the same name
    and arity (INFERENCE). Without this, as_menu.esp's local list/1,
    which succeeds on `[]`, compiled to blt 0c, and MENDELS's
    graphic_select menu refused (`vector_element on []`, found by the
    quick checks).
- Pins moved (each explained row by row in the test's comment):
  - `test_espc.py`:
    - kappa2 16,124 -> 16,676 compared, 1,809 -> 1,834 exact, no exact
      row lost;
    - paragraph 1,834 -> 1,835 compared;
    - the fep census: 4 new inherited rows and 3 rows refused ->
      failure (1,566 -> 1,570 after kl1graph's merge);
    - the stand-in class list gains 17 classes;
    - `test_win_m7_save_areas` clicks `shell` where it clicked the
      not-loaded `librarian`.
  - `test_kl0.py`: 180 -> 182 opcode rows.
  - `test_csp.py`: 21 new inherited rows (9,934 -> 9,955 after
    kl1graph's merge), and no existing row changes outcome.
- `psi/esp_reader.py`: class_segments, class_end, class_term and
  text_codes. read_terms reads a class definition as one term. A text
  with no class line reads as before.
- `psi/held.py`: member `cil_ds_bep`.
- `psi/standin/process.esp`:
  - set_package/get_package;
  - throwing_hook/7;
  - check/set/get_library_environment.
- `psi/standin/binary_file.esp`: is_fdd/1 (fails), open/1.
- `psi/standin/symbolizer.esp`: get_interned_atom_string/3.
- New stand-ins:
  - `librarian.esp`;
  - the eleven natures, one file each (`librarian_catalogue.esp`, `as_class_maker.esp`, ...);
  - `librarian_command_menu.esp`;
  - `esp_macro_expander.esp`, `esp_macro_expander_for_compiler.esp`;
  - `editor_yank_buffer.esp`;
  - `named_yank_buffer_subsystem.esp`.

## Tests and injections

`psi/test_tutorial.py` (12 tests on 2026-12-02, 22 since P1 and T5; see
[`pmacs_program.md`](pmacs_program.md)). The injections are in
`tools/injections/tutorial.json`. Re-run on 2026-12-03 after P1 and T5
(OBSERVED; all 7 caught, each matching its `expect`, which was updated to
these sets: the drive now runs T5 after Compile, so an injection that
stops a class from compiling also fails test_stop and the T5 tests).
Re-run again after Fig. 6-3 and T7 (2026-12-03, all 7 caught, `expect`
and this table set to the observed sets; none fails fewer tests than
before, several also fail the new T5 and T7 tests):

| injection | file | failed |
|---|---|---|
| fp_always_succeeds | psi/kl0.py | test_floating_point |
| fp_builtin_gone | psi/espc.py | test_catalogue, test_floating_point, test_frames, test_sin_runs, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_stop, test_t7_window |
| reader_comment_not_skipped | psi/esp_reader.py | test_segments |
| question_misworded | psi/standin/librarian.esp | test_frames, test_t7_frames, test_text_pane |
| compile_not_marked | psi/librarian_simpos.py | test_catalogue |
| runnable_line_edited | psi/tutorial/trigonometric_function.esp | test_frames, test_runnable_differs_only_where_corrected |
| held_catalogue_skipped | psi/standin/librarian.esp | test_catalogue, test_frames, test_held_transcript, test_sin_runs, test_stop, test_t5_curve, test_t5_first_curve, test_t5_save_memory, test_t5_top_left, test_t5_window, test_t7_catalogued_twice, test_t7_curve, test_t7_frames, test_t7_killed, test_t7_printed, test_t7_stop, test_t7_text_pane, test_t7_variables, test_t7_window, test_text_pane |

register_refuses_any (psi/librarian_simpos.py: refuse to register a class
with refused predicates) was retired on 2026-12-03. It was caught on
2026-12-02, when two tutorial classes had refused predicates; since T5 none
does, so the injected condition never holds.

## Next

P1 and T5 were done on 2026-12-03; see
[`pmacs_program.md`](pmacs_program.md) "Next" for what follows them.
What is left from this step:

1. **L3's other half:** the held `librarian_class_generator` making the
   object in place of espc's template, checked against
   `psi/librarian.py`.
2. **The other commands:** done (Print 2026-12-03; the other nine by
   2026-12-13, [`simpos_tools.md`](simpos_tools.md) sections 2 and 2a).
