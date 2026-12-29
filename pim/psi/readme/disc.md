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

**Done bar (2026-12-26): RUNS-MATCHES on INSTALL 3's second route (the
three files, below) to the session's end; INSTALL 3's first route also
runs now.** `python3 -I psi/disc.py run --route syntax` takes
ex_bunkaiseki from the system menu (the held login.com's item
`jo_exk##exec_bunkaiseki`): it reads Data:test.doc into the data pool
(sentence.esp) and **stops in the held code**: `exception:
('illegal_input', 'an unbound variable stored in a heap vector ..')`
under tjbunmyaku##sentence @df (since decision F6-47, 2026-12-27; before,
`'add on _G..'` at @e0, the next goal of the same clause). The held
test.doc has two empty lines before each title; sen_set/10 reads empty
lines as states sen -> para -> para2 -> chap, and only `chap` ends a
chapter. After two (para2) the title line falls to the last clause,
which files the sentence under the Para the para2 clause left unbound
(a key in our list_index's entry) and whose `BN2 is BN + 1` meets the BN
it left unbound: either way the
firmware's illegal-input exception (kl0.Trapped), which nothing catches
(no SIMPOS handler is modelled). A FINDING in held code and held data,
like Utter's held route (checked again 2026-12-27, "Gap G2" below: not
the reader). The opt-in OURS route `--route syntax_repair`
gives test.doc a third empty line before each title (what the held
clauses read as a chapter's end, OBSERVED; DATA/test1.doc ends with
three):
then the 12 sentences of its three chapters are read, **every one is
parsed** by the grammar object unilingua##bobj_TOSSFTB50 (analy.esp; the
pool's 12 Results are structures, none `[]`), through runs its eleven
steps and writes the three files, and the display takes chapter 1 and
paragraph 1 and waits (about 125 s; RUNS-NO-ORACLE: the held files are
analysis.data's, not test.doc's). It needed one session class, builtin
(below). Owner question: keep `syntax_repair` as the route past the held
stop (recommended, as Utter's decision (b)), or record the held stop
only. **Owner, 2026-12-27 (standing answer, "do recommended"):** kept.

Before (2026-12-09):
**RUNS-MATCHES on the three files the held route writes; then the held
route runs on to the display and takes INSTALL 3 (3)'s chapter and
paragraph numbers; it ends waiting for the display's next input (the end
of what INSTALL names).** Two owner decisions of 2026-12-09 carry it past
the two earlier stops; both are labelled (OURS, INFERENCE).

- **Compile.** The 90 classes of four packages compile whole
  (tjbunmyaku, the default; jo_exk and unilingua by `use_package/1`;
  jo_v10 for demo_menu.esp). Nothing is dropped, failed or refused.
  Two classes are defined twice, and the later catalogued one is kept
  (INFERENCE, `psi/disc.py`'s head): bounded_sorted_set (new_bsset.esp)
  and unilingua's bobj_TOSSFTB50 (INSTALL (5): TOSSFTB99.esp, then
  TOSSFTB50.esp).
- **The route.** `python3 -I psi/disc.py run` (about 5 s) follows
  INSTALL 3's second route: bun_cut from the system menu, "file ->
  pool", exit, then through. The held through (demo_through_tmp.esp:
  22-70) runs bun_cut, reduce, conjbun, kankei, bun_type, bun_zokusei,
  bunpu, daimeisi, setuzoku, segment, struct, struct_io's view, wadai,
  preio_for_display out, convert, preio_for_display in, then loads
  display_window and runs `:main_disp(#context_disp)`. Its window shows
  the eleven progress lines.
- **The oracle.** The archive holds the files a 1992 run wrote:
  display1.data, display2.data and bunmyaku.view. The run writes each of
  them again as a new version. Each is the held text exactly (2113 /
  6225 / 3545 characters as stored; until 2026-12-27 this page said "but
  for the held copy's final newline": that newline was the stand-in's,
  `txtstrct.file_codes`, not the archive's). This checks:
  - the whole analysis chain (the data pool built from analysis.data and
    title.data);
  - putf/3's `\q` and putt/2 to a file;
  - convert's read-convert-write loop.
- **Decision (a), the unbound pathname (was stop 1).**
  preio_for_display's `in` clause (demo_disp.esp:159-166) opens
  "BUNMYAKU:display2.data" into Obj, then calls create_file/2 a second
  time with `Display2data`, which nothing binds (the `:append/2` that
  built it is commented out at :163), and the Obj it already holds.
  The owner chose to follow INSTALL 3 (3) ("Input a chapter number and
  paragraph number for display"), so the route goes on. The stand-in's
  create/3 (standin/standard_input_file.esp, OURS) binds an unbound
  pathname to a new empty scratch file, and keeps an In that is already
  bound (a new instance could not unify with it), so set_bunmyaku/1 reads
  display2.data from the Obj opened first. Before, create/3 failed there
  and the process backtracked into convert's `repeat`
  (convert.esp:19-28): `standard_output_file close_output/1 after
  close_output/1` at convert @20a. Injection create_unbound_name_fails
  brings that stop back.
- **Decision (b), a scrolling menu's inside size (was stop 2).** The held
  items_entry/4 (context.esp:871-917) fills the candidate menu with
  `Ucnt is W - 7`, W from `:get_inside_size(Window, W, _)`, then
  substrings of Ucnt characters; in dots (306) it asked for 299
  characters of 45 (`built-in: substring 0+299 of 45` at context_disp
  @d6d). No printed source decides the unit:
  - TM-125 p9 (PDF p10) as_inside and Figure 5 (what the inside is), p13
    Table 1 `units(Width, Height)` "the inside units (the grid size in
    the window)", default "1 dot";
  - TM-115 p41 "the default inside units given by the window system are
    the width and the height of the space character in the default font
    font_13"; p80 the units set to a grid square so the mouse position
    reads "in number of squares";
  - IPSJ 122601 p2: only get_mouse_position/3 is divided by the unit in
    the CESP port.
  None says in which unit get_inside_size/3 answers. So, INFERENCE from
  the held callers, the owner's fallback: a scrolling menu answers in
  characters of its font's cell (standin/essential_scrolling_menu_with_
  superior_input_buffer.esp). The callers: disc context.esp items_entry/4,
  items_entry2/4 (`W - 5`), :358-360 and :381-383 (`W - 2`); MENDELS
  turn_down.esp:54-62 add_item/4 on its tsl_menu (`Inside_width1 - 2`
  against a string's length). DISC's draw_rectangle_check
  (context.esp:1653-1658) multiplies get_inside_size by get_inside_units
  to get dots, so the menu's units are its font's cell (kanji_16 here,
  16 dots: 306 dots are 19 characters). Other windows keep dots.
  Injection menu_inside_in_dots (the size left in dots) brings the old
  stop back. MENDELS's TSL menu is built on the same class (tsl_menu,
  win_class.esp:5-9), so its held add_item/4 now gets characters too: the
  TSL string wraps onto a second line in screens mendels_tsl_menu,
  _graph and _exit (test_mendels_drive's three EDGES frames re-pinned;
  stops, tape and files unchanged).
- **The display.** Past both, the held context_disp draws the display
  (the execute, menu, move and input windows; the inter-paragraph,
  candidate, diagnosis and source-text windows) and reads its input.
  - Chapter 1 typed into the menu window's chap field reaches context_disp
    as `chap("1")`; its held clause (context.esp:191-199) sets the
    paragraph to 1 too and draws chapter 1's inter-paragraph tree (one
    node: each chapter of analysis.data has one paragraph,
    display2.data) and fills the candidate menu with
    `" 1[1]          0"`: the number, the head, Ucnt - Length + 1 blanks
    and the score, Ucnt + 4 = 16 characters, the score at the menu's
    right edge (screen disc_7).
  - Paragraph 1 typed into the para field (`para("1")`, :200-202) fills
    the intra-paragraph candidate menu (two items, not shown in the inter
    mode; screen disc_8).
  - write_form/3 (context.esp:976-1014) asks the candidate windows'
    font: get_font/2 added (RECONSTRUCTED-FROM-MANUAL, TM-112 p16).
- **The end.** INSTALL 3 names nothing after the numbers; the session ends
  with every process waiting (`would suspend: no process is ready`),
  context_disp's select_disp/1 in read/3 (@175).

## Gap G2: the first route's stop is not the reader's (2026-12-27)

`docs/gaps_plan_2026-12-27.md` G2 asked for the cause of the first
route's stop, expecting it in our text reader, and for test.doc to parse
as printed. **It does not: the held test.doc and the held sentence.esp
do not fit each other, and no fault of ours was found.** The stop is
kept and syntax_repair stays OURS.

- **What the program is given.** The getl/2 answers up to the stop have
  the lengths of the printed lines 1 to 10: the title, six sentences,
  `""`, `""`, the second title (test_held_stop, `lines`).
- **What it needs.** The held sentence.esp, run on two short chapters
  (OURS) with N empty lines between them (test_chapter_end_is_three_
  empty_lines): N = 0 or 1 gives one chapter, the title read as a
  sentence; 2 the stop; 3 two chapters; 4 a refusal (string_element of
  the empty line taken for a title). Only three will do. No held .doc has
  three between chapters: test.doc has two, test1.doc and test2.doc one.
- **getl/2 gives each line once** (HELD USAGE). KWIC's held copy/3
  (getl, putl to the end), run on our reader, copies test.doc, test1.doc
  and test2.doc code for code (test_getl_through_held_copy); putl's
  layout is KNOWN-PLAINTEXT. DISC's own util.esp:316-329 file_to_window/2
  and CHAL's file.esp:155-164 rebuild a file the same way. A getl that
  gave three `""` for two empty lines would break all of them.
- **The archive kept the empty lines.** bunmyaku.view, written on the PSI
  by code we hold, has five pairs of empty lines and no final newline,
  and the run writes the same text. So the transfer that made the archive
  did not drop empty lines from that file (for test.doc: INFERENCE).
- **The trap.** `BN2 is BN + 1` with BN unbound: the held syspsi words
  take the exception (MEASURED, `ref/psi3/README.md`). They are the
  PSI-III's; INSTALL names a PSI-II (INFERENCE: the same). If SIMPOS's
  handler made the goal fail instead, exbunseki.esp would print
  `<< sentence error >>`: no parse either.
- **No sign that ICOT ran this pair.** No output for test.doc is held.
  analysis.data has test1.doc's subject and five chapters, but its
  sentences differ in places and its fourth number is always 0, where
  this sentence.esp counts from 1: it came from another text and another
  version of the program (INFERENCE).

## Classes and rules added (labels)

Stand-in classes (`psi/standin/`, package simpos):

| class | label | basis |
|---|---|---|
| superior_window | INFERENCE (composition) | standard_superior_window's natures without labeled_sash; window.md §1.6 also has labeled_superior_window |
| choice_window_with_no_execute | INFERENCE (composition); create/3 position INTERPOLATED; set_size/3 INTERPOLATED; RETURN to the superior INFERENCE | temporary_choice_window_with_no_execute on the standard choice window; context.esp's `chap(Chapter)` |
| menu_with_superior_input_buffer | INFERENCE (composition) | multi_column_menu_with_superior_input_buffer without as_multiple_column |

Methods and rules:
- standard_input_file create/3 with an unbound pathname: OURS (the
  owner's decision 2026-12-09, decision (a) above): the name bound to a
  new empty scratch file (a binary_file in no directory), a bound In
  kept, an unbound In made on the scratch file (test_create_unbound_
  pathname).
- essential_scrolling_menu_with_superior_input_buffer get_inside_size/3
  and get_inside_units/3: INFERENCE (decision (b) above): characters of
  the menu's font cell, the units that cell unless set_inside_units/3 set
  them (test_menu_inside_in_characters). basic_window get_inside_dots/3
  and the slot inside_in: OURS (the stand-ins' own drawing and hit tests
  in dots; basic_window's dots clauses do not answer for the menu, since
  a combined method's primaries are alternatives, TM-388 §3.4).
- basic_window get_font/2: RECONSTRUCTED-FROM-MANUAL (TM-112 p16,
  window.md §2.2; 0 when no font was given, OURS).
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

- builtin (2026-12-26, route syntax_repair; session class in
  `psi/disc.py` BUILTIN_SRC, bodies OURS Python): the grammar object's
  cond/2 ends in `:is_builtin(#builtin, B), :execute_builtin(#builtin,
  B)` (DATA/TOSSFTB99.esp:7122-7124; conv.esp:342-344 the same). LINGUIST,
  which generates such objects, is held only as CESP: its generator once
  wrote these two lines and now writes `:builtin(#builtin, ..)` instead
  (natural-lang/cesp/linguist.tar.Z prog/trans.esp:1059-1065, the PSI
  form commented out). The conditions that reach it are unifications
  (`SYN = [...]`, `REL = [...]`, `F = (...)`). INFERENCE: is_builtin/2
  succeeds for a built-in espc compiles or `=`/2; execute_builtin/2 runs
  `=`/2, or `unify`/2, which a `X = Y` written as data becomes (espc
  `GENERATED`, 2026-12-27), and refuses any other goal loudly (none met). Tests
  test_builtin, test_repair_route.
- Data:test.doc for route syntax_repair: a third empty line before each
  title (OURS, `disc.repaired_test_doc`; test_repaired_test_doc). Still
  needed after gap G2: it is the only way on from the held stop.
- A kl0 exception (Raised / Trapped) that nothing catches is the run's
  stop (`exception: ...`), not a Python traceback (OURS, disc.run).

Not on either route, so not stood in: bup_BUP_BUN/2/3 (LINGUIST-generated grammar
classes, reached only from demo_linguist), pf and pf2 (`:through`, in
the demo_* pp_file items and general_io pp_file), reshape_notifier and
as_scroll (natures of disc's own standard_input_window and
standard_output_window; no method of theirs is sent),
standard_multi_column_menu (system_data.esp:122). Each stays a loud
refusal.

## Open decisions

None open. Both of 2026-12-09 are taken (above): (a) follow INSTALL 3
(3), the unbound create succeeds (OURS); (b) characters for scrolling
menus (INFERENCE; no printed source found). Both are implemented
(`docs/gaps.md` rows DEC-disc-create, DEC-inside-size-units).

## Screens

`docs/simpos/screens/disc_<n>_<step>.png`, rendered by
`python3 -I psi/disc.py run --png DIR`:
1 menu, 2 bun_cut, 3 to_pool, 4 bun_cut_exit, 5 through_menu, 6 through
(the display drawn), 7 chapter (chapter 1's tree and candidate),
8 paragraph (paragraph 1 typed); 2026-12-26, route syntax: 9
syntax_held_stop (SENTENCE START, then the exception), 10
syntax_repair_analyzed (sentence end, analyze end), 11
syntax_repair_paragraph (the display after chapter 1 and paragraph 1);
screens 1 and 5 re-rendered (the menu's new ex_bunkaiseki item). The OURS display stage (`run --ours`,
class disc_ours_through) is withdrawn: the held through reaches the same
display (its frames were the same as the OURS stage's, compared
2026-12-09); disc_6_through_ours.png is that stage's screen, kept as it
was (no longer rendered).

## Injections

17 of 17 caught (`python3 tools/inject_run.py tools/injections/disc.json`,
re-observed 2026-12-27); the observed sets are in
`psi/test_disc.py`'s header. 2026-12-27 (gap G2): three added, two of
them the tempting false fixes (getl/2 giving three `""` for two empty
lines; an unbound operand taken as 0). 2026-12-26: three added for route syntax
(eq_not_builtin, test_doc_not_repaired, exception_not_the_stop); the
earlier eleven now also fail the new route tests (test_repair_route, and
title_not_put / less_than_not_builtin test_pool_route_parsed).

## The nemuri text (2026-12-27)

`psi/disc_nemuri.py` (test `psi/test_disc_nemuri.py`) runs DISC's own demonstration text against the analysis printed
at FGCS'92 (`docs/literature_review_2026-12-27.md` §2.1). Chapter 2 of the held DATA/nemuri_a.data is the booklet's
14-sentence text; DATA/nemuri_d.data (HELD) is its final tree, equal to the PRINTED one (test_held_trees).

- **The display: matches.** The held demo_disp's "display", chapter 2, draws 1 説明 ((2 並列 3) 順接 4), the booklet's
  tree over the four paragraphs (`docs/simpos/screens/disc_nemuri_6_chapter.png`). Two OURS steps: display2.data is
  given nemuri_d.data's text (the held line naming `<file>_d.data` is commented out, demo_disp.esp:163), and the system
  menu gets an item for tjbunmyaku##demo_disp.
- **The generator: gives every printed tree** (struct process/4 on each paragraph's relation sequence). With the
  printed marks, `2 @` leaves only the printed tree for paragraph 1, and `[5 .. 7]` drops two of paragraph 2's five.
- **FINDING: the held scorer does not choose the printed trees.** Without the marks it puts the printed tree first for
  paragraph 3 only; for the chapter and paragraphs 1, 2 and 4 it comes last (scores -21, -1, -11, -2). The booklet's rules score
  -1 each; the held struct_rule takes -10 for a table hit. The scorer itself is checked: `through` rewrites the held
  bunmyaku.view exactly. With the held segrule.tbl empty (0 bytes), the marks cannot come from the release, so
  the printed analysis cannot be reached from the text. INFERENCE: the demonstration used rules that were not released.
- **Papers read 2026-12-28.** DISC is the system of TR-501 and TM-657 (Toshiba; the README's two kinds of rule are
  theirs, and the grammar files are TOSSFTB*: INFERENCE, no name is printed in both). TM-657 PDF p.9 prints a five-paragraph example: the held
  generator gives its 14 combinations, and of those that join paragraphs 2 and 3, as the paper's topic rule asks, the
  held scorer puts none above the printed tree (test_printed_example). TR-501 PDF p.9 (folio 7) 4.3.2 gives the rules that use topics, sentence
  ends and sentence types, "points added"; the held struct_rule has none of them, which supports the INFERENCE above:
  the published results came from more rules than the release has. Neither paper prints segrule.tbl's contents.

Open:
1. The first click after "display" is answered "set the chapter number again", and the message waits for a click
   (OBSERVED; whether the PSI did this is not known).
2. After the chapter is drawn, a click on `all` or `intra` in the execute window closes the menu window and draws
   nothing (OBSERVED). `all` should draw the whole 14-sentence tree, the booklet's figure 2. Cause not found: the
   window stand-ins, or the click's reading.
