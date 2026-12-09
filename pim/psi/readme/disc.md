# DISC: the fifth SIMPOS-only application (2026-12-09)

DISC, the experimental system analysing the discourse structure of
Japanese text (IFS No.50, `natural-lang/simpos/disc.tar.Z`, ICOT 1992),
cuts a syntactically analysed text into sentences and paragraphs,
finds the relations between them (conjunctions, pronouns, topics) and
builds the discourse structure of each chapter, shown in a display of
trees and candidates. It runs on SIMPOS alone (`docs/apps_plan.md` §4).

- Code: `psi/disc.py` (compile, install, run, report); the kl0 models in
  `psi/simpos_files.py` and `psi/mendels_simpos.py`; the stand-ins in
  `psi/standin/`.
- Test: `psi/test_disc.py`; injections `tools/injections/disc.json`.
- The archive is read in memory only. Nothing from it is in the
  repository; the test pins ASCII fragments and counts.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-MATCHES on the three files the held route writes; then a stop
in held code (the as-shipped route), and a second stop past an OURS
step in the display.**

- **Compile.** The 90 classes of four packages compile whole
  (tjbunmyaku, the default; jo_exk and unilingua by `use_package/1`;
  jo_v10 for demo_menu.esp). Nothing is dropped, failed or refused.
  Two classes are defined twice, and the later catalogued one is kept
  (INFERENCE, `psi/disc.py`'s head): bounded_sorted_set (new_bsset.esp)
  and unilingua's bobj_TOSSFTB50 (INSTALL (5): TOSSFTB99.esp, then
  TOSSFTB50.esp).
- **The route.** `python3 -I psi/disc.py run` (about 5 s) follows
  INSTALL 3's second route: bun_cut from the system menu, "file ->
  pool", exit, then through. The held through runs bun_cut, reduce,
  conjbun, kankei, bun_type, bun_zokusei, bunpu, daimeisi, setuzoku,
  segment, struct, struct_io's view, wadai, preio_for_display out and
  convert. Its window shows the eleven progress lines.
- **The oracle.** The archive holds the files a 1992 run wrote:
  display1.data, display2.data and bunmyaku.view. The run writes each of
  them again as a new version. Each is the held text exactly, except
  that the held copy has one more newline at the end (2113 / 6225 / 3545
  characters, the held ones 2114 / 6226 / 3546). This checks:
  - the whole analysis chain (the data pool built from analysis.data and
    title.data);
  - putf/3's `\q` and putt/2 to a file;
  - convert's read-convert-write loop.
- **Stop 1: the as-shipped route.**
  `simpos: standard_output_file close_output/1 after close_output/1` at
  convert @20a. This is not the cause.
  - The cause: preio_for_display's `in` clause (demo_disp.esp:157-164)
    opens "BUNMYAKU:display2.data". Then it calls create_file/2 a second
    time, with `Display2data`, which nothing binds (the `:append/2` that
    built it is commented out at :160), and the `Obj` it already holds.
  - Here that create fails: the stand-in's file_of/2 (OURS) takes an
    unbound pathname as a file, and new/2 cannot unify a new instance
    with the bound Obj. That failure is decided by OURS code, not by
    held code. Then psi_lib's message (`"ELEGAL INPUT FILENAME !!"`)
    fails too (its font).
  - The process backtracks into convert's `repeat` (convert.esp:19-28),
    which closes its output a second time.
  - What SIMPOS's create/3 does with an unbound pathname is not known.
    INSTALL 3 (3) says the route goes on to "Input a chapter number and
    paragraph number for display". **Open decision** below.
- **The OURS display stage.** `run --ours` gives the system menu an
  OURS item, "through (OURS)" (tjbunmyaku##disc_ours_through, OURS,
  DERIVED). It runs the same held steps in the held order, then reads
  the pool from display2.data the way preio_for_display's
  set_bunmyaku/1 does (demo_disp.esp:166-180, copied), without the
  stray create. Then it loads display_window and runs the held
  `:main_disp(#context_disp)`.
  - The display is drawn: the execute, menu, move and input windows,
    and the inter-paragraph, candidate, diagnosis and source-text
    windows (screen disc_7).
  - Chapter 1 is typed into the menu window's chap field
    (`click`, `1`, RETURN). It reaches context_disp as `chap("1")` from
    the menu window, by the superior's read/3.
- **Stop 2.** `built-in: substring 0+299 of 45` at context_disp @d6d.
  This is the held items_entry/4 (context.esp:871-917) filling the
  candidate menu. It takes `Ucnt is W - 7` with W from
  `:get_inside_size(Window, W, _)`, which is in dots here (306). It
  fetches `:get_inside_units(Window, WW, _)` and never uses WW. Then
  `substring("<45 blanks>", 0, Ucnt - Length + 1, BL)` asks for 299
  characters of 45.
  - For the held code to work, W must be about a count of characters
    (under 46 + Length). So either get_inside_size of a scrolling menu
    gives characters in SIMPOS, or the held code relies on something we
    do not model.
  - Not decided here. The candidate menus (`structure candidate window`)
    are where it stops.

## Classes and rules added (labels)

Stand-in classes (`psi/standin/`, package simpos):

| class | label | basis |
|---|---|---|
| superior_window | INFERENCE (composition) | standard_superior_window's natures without labeled_sash; window.md §1.6 also has labeled_superior_window |
| choice_window_with_no_execute | INFERENCE (composition); create/3 position INTERPOLATED; set_size/3 INTERPOLATED; RETURN to the superior INFERENCE | temporary_choice_window_with_no_execute on the standard choice window; context.esp's `chap(Chapter)` |
| menu_with_superior_input_buffer | INFERENCE (composition) | multi_column_menu_with_superior_input_buffer without as_multiple_column |

Methods and rules:
- essential_scrolling_menu_with_superior_input_buffer clear/1:
  INTERPOLATED (the drawing erased, the items kept, INFERENCE).
- standard_output_file unquote_atom/1: INTERPOLATED (selector USAGE
  window.md :607; the meaning as pmacs_window's, INFERENCE). putt/2
  (`simpos_files.output_putt`) honours it (test_unquote_atom). The held
  bunmyaku.view does not decide it: no atom it holds needs quotes, so
  the view is the same either way (injection unquote_atom_ignored is
  caught only by the unit test).
- library_utility load/2 takes the id written as the term `Pkg##Class`
  (demo_through_tmp.esp, demo_disp.esp): INFERENCE (`mendels_simpos.py`).
- espc: `less_than(X, Y)` by name compiles as `X < Y` (blt 66).
  PRINTED: program-e.tex:7165 and TM-388 p.67 name less_than/2 as what
  `<` is. The call by name is the same instruction: KNOWN-PLAINTEXT,
  two kappa2 predicates that call it compile exact against their held
  cells (test_espc test_kappa2: 19,515 -> 19,527 compared, 1,996 ->
  1,998 exact, none lost). A class's own local less_than/2 wins (OURS).
  DATA/TOSSFTB99.esp:5360-5376 calls it.
- The session: the held login.com's define `"me" := [ "user:bunmyaku" ]`
  (the code opens `me:` files) and its two menu items (HELD).
  title.data is not in the archive, so DATA/title1.data is put there
  too. INFERENCE, MEASURED: DATA/analysis1.data is analysis.data byte
  for byte, and title1.data's 5 titles are its 5 chapters. Without it,
  "file -> pool" ends at the title read. The three matching files
  above rest on this substitution.

Not on either route, so not stood in: `builtin` (a LINGUIST runtime
class; LINGUIST is held only as CESP, natural-lang/cesp/linguist.tar.Z,
prog/trans.esp:1062-1065 shows its generator emitting
`:builtin(#builtin, ..)`), bup_BUP_BUN/2/3 (LINGUIST-generated grammar
classes, reached only from demo_linguist), pf and pf2 (`:through`, in
the demo_* pp_file items and general_io pp_file), reshape_notifier and
as_scroll (natures of disc's own standard_input_window and
standard_output_window; no method of theirs is sent),
standard_multi_column_menu (system_data.esp:122). Each stays a loud
refusal.

## Open decisions

1. preio_for_display in's second create_file/2 with an unbound name
   (stop 1). Option (a): SIMPOS's create/3 fails on it, and the route
   ends as shipped, backtracking into convert's repeat. Option (b): it
   succeeds, or the clause was not as held in the run INSTALL describes,
   and the route goes on to the display. The OURS stage takes (b)
   without changing any held clause.
   **Decided (owner, 2026-12-09, "Do recommended"):** follow INSTALL 3:
   create/3 with an unbound pathname makes an OURS scratch file, and the
   route goes on to the display. Not yet implemented
   (`docs/gaps.md` row DEC-disc-create).
2. get_inside_size of a scrolling menu: dots or characters (stop 2).
   **Decided (owner, 2026-12-09):** search the window manual (TM-125)
   first; if it is silent, a scrolling menu returns characters
   (INFERENCE from the held caller, context.esp items_entry/4). Not yet
   implemented (`docs/gaps.md` row DEC-inside-size-units).

## Screens

`docs/simpos/screens/disc_<n>_<step>.png`, rendered by
`python3 -I psi/disc.py run --png DIR` (1-6) and `run --ours --png DIR`
(6_through_ours, 7_chapter):
1 menu, 2 bun_cut, 3 to_pool, 4 bun_cut_exit, 5 through_menu, 6 through
(the as-shipped stop), 6_through_ours (the display drawn), 7 chapter
(chapter 1 typed).

## Injections

8 of 8 caught (`python3 tools/inject_run.py tools/injections/disc.json`);
the observed sets are in `psi/test_disc.py`'s header.
