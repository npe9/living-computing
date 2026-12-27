# `psi/`: MENDELS history (2026-11-27): the KL1 and ESP halves linked, menus, mixins, the editors

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 5483-5932 -->
### MENDELS: the KL1 and ESP halves linked (2026-11-27)

`mendels.py` runs MENDELS (IFS No.61) on both machines at once: its KL1
half on PIMOS (ref/pimm, from the shell's prompt checkpoint), its ESP half
compiled by espc.py and run on kl0. They are linked as the real system
linked them, by the FEP's string I/O: PIMOS's 601 create_string_io
`mendel##...` reaches the held `pimos_string_io_invoker`, which makes an
instance of MENDELS's class, and each 620 io(Code, String) reaches that
class's `:io/4` (`fep_bridge.BridgeFep` with `BRIDGED=(601,)`; the rest
of the FEP stays `fep.py`'s with the sweep runner's services). The
furthest point, the route and the next stop are in
`../docs/ifs_apps.md` §6 item 1; the run is pinned by
`mendels_tapes/doc.json` and `test_mendels.py` (replay; the live run
opt-in with `MENDELS_LIVE=PROMPT.pkl`).

    python3 -I psi/mendels.py live PROMPT.pkl [--record TAPE] [--png F]
    python3 -I psi/mendels.py replay psi/mendels_tapes/doc.json
    python3 -I psi/mendels.py replay psi/mendels_tapes/doc.json --lenient \
        --key '>sys>user>MENDELuser' --png mendels_path.png     # the dialog frame
    python3 -I psi/mendels.py compile [-v]

The PSI side registers the user `pmpsi` with the password '' after the
mount, because the checkpoint's PIMOS sends that password in its 601s
(OBSERVED: with only BOOT's password, 601 is answered 5). Its keys are
the dialog's two lines, `>sys>user>MENDELuser` and `y` (`USER_LINES`).

**espc.py** (each KNOWN-PLAINTEXT on held cells):
- `repeat`: the goals after it become a `$or$` of one clause that begins
  `c5 n 00 00`, `c2 00 ff fe` (paragraph view_selector read/2's `$or$4/3`
  @d32, kappa2 kappaIVT_new_index `$or$0/1` @811; `split_repeat`).
- the built-ins freeze/2 (blt 3e) and melt/2 (3f), new rows of
  `kl0_opcodes.tsv` witnessed in paragraph (p_vwin.esp:63,
  p_MAIN.esp:407), and named FREEZE and MELT at blt 3e and 3f by the
  held KL0 microcode's mnemonic table (`asm/pu_sysinit.py`'s pin, 124 ->
  126 rows named); atom/1, heap_vector/2, object/3 and
  not_equal_string/2, whose rows were already witnessed.
- a component of the class being compiled is the slot `pkg##class$name`
  (qxt##name_table class new_expr/2 @4e).
The paragraph comparison goes from 1,289 to 1,432 predicates compared
(258 -> 263 exact), kappa2's from 13,133 to 14,406 (1,530 -> 1,777); no
exact row is lost (test_counts, test_kappa2 have the breakdown).

**kl0.py**: blt 3e freeze and 3f melt (`copy_fresh`: a copy with new
variables; the ESP manual's meaning, program-e.tex 1895-1939, PRINTED;
the form OURS). **esp_reader.py**: the infix `::` (PIMOS writes
`mendel::example1`; its priority OURS).

**Stand-ins** (each method labelled in its file):

| class | file | methods | labels |
|---|---|---|---|
| standard_io_buffer | `standin/standard_io_buffer.esp`, `mendels_simpos.py` | create/2; reset/1, reread/1, putl/2, putt/2, gett/2, getl/2 (models) | PRINTED: create and the ESP manual's Example 3 (program-e.tex 6733-6745); INFERENCE: reset, reread, the end-of-text term, putl's newline; the writer simpos_files.unparse since 2026-11-30 (layout KNOWN-PLAINTEXT, the held example*.med; rest OURS) |
| library_utility | `standin/library_utility.esp`, `mendels_simpos.py` | create/2, set_output/2, load/2; get_packages_with_wildcard/3, get_classes/4, get_classes_with_wildcard/5 (models) | HELD-SOURCE: set_output/2 and load/2 (cil ds_bep.esp, a COPY of the class); INTERPOLATED: create/2 and the queries (USAGE) |
| as_event_handler | `standin/as_event_handler.esp` | get_instance/3 | INTERPOLATED (body OURS) |
| symbolizer | `mendels_simpos.py` | is_object/2 (model) | INFERENCE |
| process | `mendels_simpos.py` | refute_in/5 (model; the catchers not installed) | INTERPOLATED (USAGE), OURS |
| standard_io_window | `standin/standard_io_window.esp` | deactivate/1, set_name/2, name/2, the create option title(T) | INTERPOLATED (selector PRINTED-INTERFACE or USAGE, body OURS) |
| pmacs_window | `standin/pmacs_window.esp` | getl/2 | INTERPOLATED (selector HELD, body INFERENCE; `../docs/simpos/subsystems/pmacs.md` §5) |
| pathname | `standin/pathname.esp` | check_pathname/3 | INTERPOLATED (USAGE MENDELS init_path.esp; body OURS) |

Labels, counted from the files (`% LABEL:` lines in the stand-ins,
`mendels_simpos.LABELS` for the models; test_models_labelled): 23
methods and models, 6 RECONSTRUCTED-FROM-MANUAL (4 of them the ESP
manual's Example 3), 14 INFERENCE, 1 OURS, 2 HELD-SOURCE (library_utility
set_output/2 and load/2, from cil's COPY of the class).

The census grows by one row, pimos_window's inherited getl/2 (1,551 ->
1,552; test_fep_census has the rows that change outcome). The injections
are in `test_mendels.py`'s header.

**The temporary_menu step (2026-11-27).** The run now goes past
`temporary_menu:create/3`. The new stop is mendel_window's
`:create(#base, ...)`. `base` is MENDELS's own class, and its natures
(`labeled_sash`, `as_input`, `as_superior`, `inferior_window`,
`with_shared_window`) are SIMPOS window mixins whose code is not held.
The tape is re-recorded live from a copy of the prompt checkpoint: the
exchanges and strings are unchanged, only the stop and `where` move. What
was added:
- `standin/temporary_menu.esp`. Of its 17 methods, 9 are
  RECONSTRUCTED-FROM-MANUAL from TM-125 pp14-18 (create/3 with `title`
  and `items_list`, show, read: the item_id or `abort` when the mouse
  leaves, hide, deactivate, kill, set_title, add_item, delete_item), 6 are
  INFERENCE (activate, set_font, set_label_font, add_items, clear_items,
  set_item_status) and 2 are OURS (beep, chosen). It runs on the
  coordinator's pop-up:
  - `coordinator.esp` gains `:temporary_menu/5`, `:take_down_menu/2`, the
    hover box, and abort on leaving or on another pop-up;
  - `menu_pane.esp` gains create/7 with `label_flag`, `inside/3` and
    `unbox/1`.
  `test_mendels.py` `Menus` runs it through two other held users (disc's
  system_data init/1 and euod's syntax_print goal/1). Screen:
  `../docs/simpos/screens/temporary_menu.png`.
- **espc.py**:
  - vectors of 7 to 255 elements (`b7 A 00 n`, KNOWN-PLAINTEXT);
  - float constants `I.D` (`pmi a8` and a tag-0a float cell, paragraph
    color_line_v @402);
  - X/Y on two registers (blt 43, the quotient over the first operand,
    color_line_v @3f6);
  - integer_to_floating_point/2 (blt 6c) and floating_point_to_integer/2
    (blt 6d), new rows of `kl0_opcodes.tsv` witnessed in paragraph
    c_bar_v.esp:249-253 (180 and 81 held uses). The held microcode's
    mnemonic table names them NtoSFL and NtoINT, so `asm/pu_sysinit.py`'s
    pin goes from 126 to 128 rows named.
  Float comparisons stay refused: blt 61 is FLTcmp in the table, and no
  comparison on floats is witnessed. Paragraph goes from 1,432 to 1,710
  predicates compared (263 -> 281 exact), kappa2 from 14,406 to 15,113
  (1,777 -> 1,782). No exact row is lost (test_counts and test_kappa2
  have the breakdown). MENDELS's refusals go from 689 to 402.
- **kl0.py**: `Flt`, a single-precision float. Its precision is an
  INFERENCE: the cell holds 32 bits. Floats get add, subtract, multiply
  and divide, and blt 6c/6d (the integer back toward zero). A float mixed
  with an integer refuses.
- **mendels.py**: `font:kanji_16.font`, which is not held, is entered in
  `>sys>font` for test_11's file (OURS, `SUBSTITUTE_FONTS`).  Since
  2026-12-09 it is a real 16-dot JIS font placed by `install_fonts`
  (`psi/kanji_font.py`: held glyphs (fuzclust grape_16, level 1 and the symbol rows) and Shinonome 16 for level 2), and SUBSTITUTE_FONTS is empty.

Labels after this step: 40 methods and models. 15 are
RECONSTRUCTED-FROM-MANUAL, 20 INFERENCE, 3 OURS and 2 HELD-SOURCE.

**The window mixins step (2026-11-27).** The run now goes past
`:create(#base, ...)` and through most of mendel_main's create/1:
mendel_window's whole zone (base and its panes), garnet_window, the
library window, setting, graphic_mode, draw_graphics, graphic_select,
marker_input, display, e_i_w_controler, object_editor, intercommunicate,
**object_lib restore/1** (MENDELS's library read from the HELD tree.obj
and tree.key: example1-3 are in its object tree), show_library,
top_down, mdl_input, buffer, flat_data and flat_mdl. The new stop is in
method_editor starting/1: med_window's title panes are
standard_io_windows placed inside the base with `set_size/3`,
`set_superior/2` and `set_position/3`, and this repository's
standard_io_window is a top window only (no inferior form, no
set_size/3). Nothing is shown yet (mendel_main shows the zone in
resume/0, after create/1), so the run's last frame is the empty screen.
Drawing the whole zone by hand also stops: the base is 1280 x 944 and its
save area (75,520 words) is larger than winfb's save memory (65,536
words, OURS, mirrored in `../bsv/WinFbBox.bsv`), so it is left alone.
The tape is re-recorded live from a copy of the prompt checkpoint: the
21 exchanges and the strings are unchanged.

What was added:
- **The window mixins** (`standin/basic_window.esp` and its
  neighbours). TM-125 p8 names basic_window the base of every window;
  inferior_window and temporary_window are it with no method of their
  own. The mixins are labeled_sash (label, border and margin flags on, the
  setters, get_border_width/2, get_label_height/2), as_input (read/2,
  clear_buffer/1), as_superior (the inferiors, read/3 and read/6 of the
  shared buffer), with_superior_input_buffer (input put in the
  superior's buffer), with_shared_window (assign_window/1, a no-op),
  as_menu (items in one column or several, a left click answers the
  item_id, TM-125 p18), as_scrolling_menu (as_menu, no scrolling),
  as_output (write/2, write_line/2-4, the text kept as rows),
  as_markers (create_marker/2 and /7, get_marker_list/2). An inferior is
  drawn inside its superior and cut at its superior's inside
  (clip_inside/5). The composites, whose nature lists are INFERENCE from
  their names and the held lists of window.md §1.5:
  essential_scrolling_menu(_with_superior_input_buffer),
  essential_window_with_superior_input_buffer, multi_column_menu(_with_
  superior_input_buffer), temporary_multi_column_menu (TM-125 p8 lists
  it), temporary_superior_window, temporary_standard_io_window,
  standard_temporary_menu.
- Smaller stand-ins: `array.esp` (create/3, put_at/3, get_at/3,
  put_contents/2, get_contents/2: USAGE classes.tsv and MENDELS),
  `operator_pool.esp` with standard_io_buffer get_parsing_operator/2 and
  set_parsing_operator/2 (the pool kept, not consulted by the reader),
  standard_input_file gett/4, list_index put_contents/2,
  editor_text_buffer insert/2 and an unbound name given to create/4,
  standard_io_window write_line/2, write_lines/2, erase_cursor/1 and
  set_superior/2 (kept only), window_pane create_frame/8.
- **kl0.py**: symbolizer get_atom_string/3 (held paragraph sends it,
  as_pred.esp:421 and g_window.esp:148) and get_quoted_atom_string/3
  (MENDELS system_io; the quoting OURS) as models.
- **espc.py and kl0_opcodes.tsv**: number/1 is blt 13 and its
  test-and-branch blt e8, both KNOWN-PLAINTEXT on held paragraph cells
  (what_manipulator_shell @11a6 for p_wshell.esp:181; time_graph @a8
  and @b2 for p_tgraph.esp:46-47). The held microcode's mnemonic table
  names them NUMB? and jmpUNUM, so `asm/pu_sysinit.py`'s pin goes to
  159 rows, 129 named. Paragraph goes from 1,710 to 1,717 predicates
  compared and kappa2 from 15,113 to 15,115; no exact row is lost.
- **The census reader** (`asm/simpos_census/esplex.py`): a backslash in
  a quoted atom is an ordinary character (it still escapes in a
  string). MEASURED over the 2,326 ESP files of the IFS archives: 10
  files change, and in every one the old reading ran a quoted atom
  ending in `\'` on past the clause (MENDELS mdl_ckutil.esp `'/\'`,
  chal bool.esp `'/\'`, cal-esp's `'\'`, exreps pe_wind92.esp). MENDELS's
  dropped items go from 18 to 17 and its refusals from 402 to 371.
- **mendels.py**: the HELD files tree.obj and tree.key placed in
  `>sys>user>MENDELuser>SYSTEM` (install.e's "Copied Files", `HELD_FILES`);
  the archive has no tree.field, so field_tree's restore/2 takes its held
  "file not exist" clause, whose system_io error/4 runs.

One held pimfep row changes outcome: pimos_fep_superviser log_menu/2
succeeds (standard_temporary_menu create/3 was not loaded): the census
gives 838 / 247 / 450.

`test_mendels.py` `Mixins` runs the mixins through two other held users
on the coordinator with the mouse. The first is icotext: its whole held
class kakari_super_window with the held command bar of ki_window.esp
inside it, read by kkr_main.esp's held read_loop/1 (`exit` ends it). The
second is disc: the held make_inter_menu/2 of disp_win.esp inside
MENDELS's own held base, read by base's read/3. Screens:
`../docs/simpos/screens/mendels_mixins_icotext.png` and
`mendels_mixins_disc.png`.

Labels of this step, counted from the files: 101 methods and models. 34
are RECONSTRUCTED-FROM-MANUAL (TM-125 pp6-18 carry most of them: the
initiation options, the sash flags, the superior, markers and menus;
TM-112 p16 write_line), 43 INFERENCE and 24 OURS.

**The method editor step: standard_io_window as an inferior
(2026-11-27).** The run goes past method_editor starting/1 and the rest
of mendel_main's create/1, through resume/0, and shows MENDELS's whole
zone: EXTERN, LIBRARY (example1-3), TSL, the Top Menu, BIND,
refresh/normal/full/name and the empty panes, over the title screen
(`../docs/simpos/screens/mendels_zone.png`, pinned by test_mendels's
test_replay; the live run's screen is the same). The new stop is the
last window of mendel_window show_all_window/1 (mendel_win.esp:789-805):
`:activate(Class!system_window)`, a pmacs_window (MENDELS's
mendel_pmacs) made with a superior, the base. This repository's
pmacs_window is a top window only, so its open/1 refuses it:
`simpos: send mendel##mendel_pmacs:not_stood_in/2 (no primary in the
held classes; stand-in ancestors simpos##with_superior_input_buffer
simpos##pmacs_window)`. The 21 exchanges and their strings are
unchanged; the tape is re-recorded live from a copy of the prompt
checkpoint.

What was added:
- **The inferior form** (`standin/inferior_io_form.esp`, a class name
  that is OURS, and "THE INFERIOR FORM" in `standin/standard_io_window.esp`).
  TM-125 PDF p15 prints set_size/3, set_position/3 ("the position to the
  superior window") and set_superior/2; PDF p16 activate/1 "scheduled to
  be displayed on the superior window". MENDELS makes med_window's
  meth_title and junk_title with no superior and places them in the base
  with the held set_window_attribute/4 (med_win.esp:135-138). Here a
  standard_io_window not yet drawn that is given a superior makes an
  inferior_io_form (labeled_sash, as_output, as_input, inferior_window)
  in it, with its kept create options, size, position, fonts and cursor,
  writes to it again what was written before (oldest first), and hands
  it from then on its geometry, life cycle, text, fonts, title,
  permission and input. Whatever would draw it as a top window or read
  its own stream is refused loudly. put_line/2 writes a line and comes
  back to row 0 past the last whole row (INFERENCE from med_show.esp,
  which writes its one-row titles with clear_line/1 then put_line/2,
  again and again).
- **with_superior_input_buffer as a create option**
  (`standin/basic_window.esp` options/2): MENDELS gives
  `nature([with_superior_input_buffer, ...])` to a standard_io_window.
  The input of an inferior form is put in its superior's buffer as
  coming from the standard_io_window the program made (the attribute
  `outer`), so base's read/3 names meth_title (med_win.esp read/3
  :319-325 compares it). The spelling `{'nature', L}` is needed because
  espscan reads `{nature,` as the keyword (OURS finding).
- **The title screen** (held title.esp, its own process):
  standard_io_window set_inside_units/3 (1,1 only; TM-125 Table 1),
  background/2 (the inside inverted, the text drawn white on black;
  window_pane invert/1, OURS), draw_characters/3 (TM-785 PDF p40
  `[{Code,X,Y,W,H}]`, Op, Font: each character magnified into its box by
  whole numbers, Op `set` only; window_pane characters_in/4, OURS), putl/1.
- **The editor link**: pmacs_window set_editor/2, assign_window/1,
  resign_window/2 (no-ops, as with_shared_window), show_buffer/1 (as
  refresh/1) and the option `superior(S)` kept;
  editor_command_interpreter set_editor/2 and an atom given as data
  looked up as a key (MENDELS's '$med_exit', med_pmacs.esp:345, bound in
  med_editor.esp:50); standard_editor c:create/4 and clear_buffer/3;
  temporary_menu name/2 (MENDELS med_comm.esp:74-77).
- **Save memory: only the part under a window that holds other windows**
  (`standin/save_memory.esp` save_under/6). resume/0 shows the base,
  1,280 x 944; saving the whole rectangle under it (75,520 words) is
  more than winfb's save memory (65,536 words), and the run stopped at
  winfb status 4 (BADSAVE). TM-225 p10 (`../docs/simpos/subsystems/
  listings/TM-225_p08-11_window.txt`) says a hidden window's image is
  saved, all or its hidden part; an empty screen is not a window, so a
  mixin window's frame (window_pane create_frame/8) now saves the
  bounding box of the coordinator's windows and the status band that it
  covers, as `[cut, X, Y, W, H, Inner]` (restore and put_back clear the
  rectangle, then draw Inner back; test_mendels test_cut_restore). At
  the stop save memory holds two areas of 4,564 words: the title screen
  window's own under-save and the base's cut box, that window's
  rectangle. The older panes (create/7, lay/1) still save the
  whole rectangle, as the window M7 tests pin. SAVE_WORDS stays 65,536
  (`../docs/simpos/subsystems/window.md` §7 has the decision).

Two harnesses in `test_mendels.py` `MethodEditor` run the held code
outside the run: the held set_window_attribute/4 placing two
standard_io_windows made with med_win's options inside MENDELS's held
base, written and clicked (screen
`../docs/simpos/screens/mendels_inferior_titles.png`), and the held
mendel_title whole (`mendels_title.png`). Known gaps, OURS: a top
standard_io_window ignores label_flag(off) and font() (the title screen
shows a label strip); its default size 40 x 10 cells is OURS (TM-125's
default is the screen); draw_characters/3 magnifies by whole numbers.

The census gains 6 inherited rows (pimos_window_editor c:create/4 and
clear_buffer/3, pimos_window assign_window/1, resign_window/2,
set_editor/2, show_buffer/1); no row changes outcome: 1,558 rows, 841 /
247 / 453 (894 / 268 / 379 with the recipes).

Labels of this step, counted from the files: 24 LABEL lines added and
1 removed (the old set_superior/2 "kept only" label, replaced), 9
RECONSTRUCTED-FROM-MANUAL (TM-125 PDF p15-16 the setters, getters,
hide/clear_line, set_superior; TM-125 Table 1 set_inside_units; TM-785
PDF p40 draw_characters) and 15 INFERENCE; and 3 methods OURS in
selector and body (save_memory save_under/6, window_pane invert/1 and
characters_in/4). The forwarding clauses added to existing
standard_io_window methods are marked OURS ("the inferior form") at each.

Injections, OBSERVED (19; `test_mendels.py` run whole for each, the
file restored by copy and compared; the cut form's put_back/2 is not told
apart, no test restacks under a mixin window):

| injection | failed |
|---|---|
| set_superior: no inferior form (kept only) | test_med_click, test_med_shown, test_replay |
| nature option: with_superior_input_buffer ignored | test_med_click |
| source/2: the inferior form named, not the standard_io_window | test_med_click |
| put_line/2: never back to row 0 | test_med_shown |
| inferior form: what was written before not written again | test_med_shown |
| save_under: the whole rectangle saved | test_cut_restore, test_replay |
| save_under: the windows below ignored (only the band) | test_cut_restore, test_replay |
| background/2: text not drawn inverted | test_title_shown |
| draw_characters/3: not magnified (factor 1) | test_title_shown |
| interpreter: an atom datum not looked up as a key | test_replay |
| pmacs_window set_editor/2: the interpreter keeps its editor | test_library_restored, test_replay |
| pmacs_window inside a superior drawn as a top window | test_replay |
| temporary_menu name/2 always fails | test_editor_link |
| standard_editor clear_buffer/3 deletes nothing | test_editor_link |
| set_size/3 before the superior: the size not kept | test_med_shown |
| set_position/3 on the inferior form: position (0,0) | test_med_click, test_med_shown |
| inferior form: label_flag not kept | test_med_shown |
| cut restore: the part under not drawn back | test_cut_restore |
| cut put_back: the part under not drawn back | NONE |

(The system window step below adds test_cut_move, which catches this
injection.)

**The system window step: pmacs_window as an inferior (2026-11-27).**
show_all_window/1 now finishes: its last window, `system_window`, a
pmacs_window inside the base (MENDELS's mendel_pmacs: with_superior_input_
buffer and pmacs_window, win_class.esp:18-25; made by create_system_
window/6, mendel_win.esp:770-777), is drawn there, and shows system_io's
one message so far, field_tree restore/2's "file not exist" error
(`../docs/simpos/screens/mendels_zone.png`, pinned by test_replay; the
live run's screen is the same, byte for byte). resume/0 returns, and
esp_go/3 runs exec/3, which calls the held phase/2 on the phase read back,
`loaded_library(normal([mendel::example1, ...]))`. **The new stop:**

    mendels: held mendel##mendel_main phase/2 has no clause for
    {loaded_library,{normal,[{::,mendel,example1},...]}} (call_esp/3 would
    retry the same message)

phase/2 (mendelmain.esp:379-568) has `loaded_library(normal)` and
`loaded_library(abnormal)` only; `phase(Class,_)` at :569 is not a clause
but the last body goal of the compiled1 clause above it (:568 ends in a
comma). The held PIMOS 4.0 load (`pimos src/library/unloader/load.kl1`:57,
`check_status(normal(_), ...)`) answers `normal(Modules)`, which is what
the KL1 half passes on (main.kl1:140-144); only MENDELS's own branch for
a missing mdllibrary.exe answers a bare `normal` (mdl_comp.kl1:43-54).
INFERENCE: MENDELS was written against a load that answered `normal`
(the `::` reading of the term is OURS, so this is not settled). When
phase/2 fails, esp_control/2 fails and call_esp/3's `repeat`
(esp_device.esp:31-42) retries with Inst!message unchanged: create/1 and
resume/0 again. OBSERVED before the stop was made: the retry backtracks
over all that the first pass bound, and the stand-ins keep pure data in
slots (menu items, text rows), which the ESP manual forbids ("The slot
can contain only atomic data and inpure data. Pure data has its value
released by backtracking", program-e.tex:1899; held MENDELS freezes its
own, esp_device.esp:39-40); every menu of the zone came back with its
items unbound, a menu draw failed silently, and the run backtracked into
create_window/1's re-entry clause to refuse at parts_normal_window
clear/1. That second pass says nothing about MENDELS, so `mendels.py`
stops where phase/2 fails, before anything is undone (`watch_phase`, OURS;
`PHASE_WATCH`). The watch fires whenever phase/2 fails as a whole; its
text says "has no clause for" because the heads were read for this term. The 21 exchanges and their strings are unchanged; the
tape is re-recorded live from a copy of the prompt checkpoint.

What was added:
- **pmacs_window as an inferior** (`standin/pmacs_window.esp` "THE
  INFERIOR FORM"): TM-125 p13-14 Table 1 makes superior(S) an initiation
  option of every window (the position "to the superior window"), p16
  activate/1 "scheduled to be displayed on the superior window". A
  pmacs_window made with superior(S) makes at create/3 its inferior form,
  an inferior_io_form in S with the kept create options (superior,
  position, size, the sash flags, permission, title, nature). Its text
  buffer is drawn in the form (editor_text_buffer set_pane/2), and the
  form is handed its geometry, life cycle, title and font. get_superior/2
  answers S (MENDELS mdl_check.esp:90 sends it to the system window).
  getl/2, read_with_prompt/3 and set_input_buffer/2 on an inferior, and
  get_inside_size/3 of a top pmacs_window, are refused loudly.
- **with_superior_input_buffer on a pmacs_window**: pmacs_window gets the
  attribute `input_to := self`, and with_superior_input_buffer's
  `superior` comes first in a class with both natures (mendel_pmacs). The
  form's input then goes to the superior's buffer, named as coming from
  the pmacs_window, so base's read/3 names the system window.
- **inferior_io_form put_codes/2**: the pane protocol's write. key#lf
  starts the next row, a row that reaches the last whole column goes on
  in the next, and a newline past the last row scrolls the rows up
  (INFERENCE, window_pane.esp's look; the wrap OURS).
- **mendels.py watch_phase** (above), OURS.

`test_mendels.py` `MethodEditor` gains a harness for the system window: a
mendel_pmacs made with create_system_window/6's options inside MENDELS's
held base (editor(#mendel_editor) left out, OURS). It is written before
and after it is shown, with more lines than it holds and one longer than
a row, then clicked (`../docs/simpos/screens/mendels_system_window.png`).
test_sys_refused covers the refusals, and test_cut_move is the cut
form's put_back/2 under the manipulator's MOVE.

The census gains 2 inherited rows (pimos_window get_superior/2 success,
get_inside_size/3 refused); no row changes outcome (row by row against
59939246): 1,560 rows, 842 / 247 / 454 (895 / 268 / 380 with the
recipes).

Labels of this step, counted from the files: 3 LABEL lines added, 1
RECONSTRUCTED-FROM-MANUAL (pmacs_window get_inside_size/3: TM-125 p8
as_inside) and 2 INFERENCE (pmacs_window get_superior/2, inferior_io_form
put_codes/2). The forwarding and refusing clauses added to existing
pmacs_window methods are marked OURS ("the inferior form") at each, and
the watch is OURS.

Injections, OBSERVED (19; `test_mendels.py` run whole for
each, the file restored by copy and compared with cmp; the two rows
marked * were NONE until test_sys_refused gained its input and font
checks; all 19 were run again on the final file, with this result):

| injection | failed |
|---|---|
| pmacs_window: no inferior form (the superior kept only) | test_replay, test_sys_click, test_sys_refused, test_sys_shown |
| inferior form: input not routed to the superior (with_superior_input_buffer ignored) | test_sys_click |
| pmacs_window input_to: superior by default (every pmacs_window shares) | test_sys_refused * |
| put_codes: no wrap at the last column | test_replay, test_sys_shown |
| put_codes: no scroll (back to row 0 past the last row) | test_sys_shown |
| put_codes: key#lf not a new row (kept in the row) | test_replay, test_sys_shown |
| kept options: size dropped | test_sys_refused, test_sys_shown |
| kept options: position dropped | test_replay, test_sys_click, test_sys_shown |
| kept options: label_flag dropped | test_replay, test_sys_shown |
| set_font not handed to the form | test_sys_refused * |
| activate not handed to the form | test_replay, test_sys_click, test_sys_shown |
| get_superior answers 0 | test_sys_click, test_sys_shown |
| the text buffer not drawn in the form (no set_pane) | test_replay, test_sys_shown |
| getl on an inferior not refused (reads the interpreter) | test_sys_refused |
| read_with_prompt on an inferior not refused | test_sys_refused (no longer plantable: stood in since CIL's trace, 2026-12-27) |
| set_input_buffer on an inferior not refused | test_sys_refused |
| mendels.py: the phase/2 watch off | test_replay |
| mendels.py: the watch fires on any failure inside phase/2 (a clause tried) | test_replay |
| cut put_back: the part under not drawn back (the method editor step's NONE) | test_cut_move |

Open: making the stand-ins retry-safe (impure data in slots, as
program-e.tex:1899 requires) before any honest second pass. A Pmacs
window inside a superior has no keyboard input of its own and no Pmacs
screen (mode line, echo line). reshape/5 and set_text_size/3 on an
inferior pmacs_window set only its own slots (not handed to the form).

<!-- end verbatim -->
