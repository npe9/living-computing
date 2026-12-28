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
  working memory: 31 groups (gr0-gr30) and 27 arcs (the highest arc133).
  **RUNS-MATCHES, PRINTED (2026-12-28):** TR-806 (Oki, the program's authors) Figure 8,
  PDF p.24 (folio 23), is this example's result. All 31 groups with their numbers and
  members, the 8 連続 groups, the 25 arcs drawn, the 13 sentences marked 主 and the four
  parts are ours, one for one (`test_txtstrct.py` PrintedStructure). The two 転換 arcs to the
  text's ends are not in the figure. (Until then: no oracle.) Headless only (`stage rule_interpreter`): about
  450 s, the phases about 59, 102, 227, 22 and 51 s. `TXTSTRCT_FULL=1`
  runs it in `test_rule_interpreter`.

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

## The display and compile commands (2026-12-27)

**表示 (display) and the display after 構造解析実行** end: `str_dsp.esp`
draws the whole structure of the example (38 sentences, 31 groups, 27
arcs, the four text parts 序論, 本論1, 本論2, 結論 and 文章), waits for
its EXIT, and goes back to CTX's window. TR-806 Figure 8 prints the same
drawing: the content matches (above), the look (`g7` for our name's form, the arrows) is
not compared line by line; every line meets its partner over 77 text lines.

**Why it did not end.** Two causes in our stand-ins, none in the held
code:
1. `next_line/1` on the last line FAILED. `print_node/5` puts sentence k
   on line 2k - 1 by `goto_beginning` and 2k - 2 `next_line/1`
   (str_dsp.esp:473-508), but each sentence writes only one line end, so
   the lines between exist only if next_line/1 makes them. The failure
   sent the held clauses (`put_node_name2/3`'s last disjunction and
   others have no cut) back through all they had written, writing more
   each time: exponential backtracking, not a loop in the held code.
   With output at the buffer's end the later moves were wrong too.
2. The redisplay of an inferior pmacs window sent `redraw/1`, the whole
   window, for every row it wrote: the square of the rows for one write.
   This made it slow; it is not why it did not end.

**The changes** (shared stand-ins, `psi/standin/`):
- `standard_editor.esp` next_line/1: sent by a program on the last line it
  adds the line. INFERENCE from two held programs: str_dsp.esp as above,
  and GOG (`DISPB3.ESP:56`, commented there as making empty lines, until
  now a special case of execute_command/2). A typed C-n still stops there
  (`next_new_line` 0, OURS).
- `pmacs_window.esp` putl, putf, putb, putt, putc write AT THE POINT, OURS
  (no manual held says where). Witnesses: str_dsp.esp:991-994 with
  :908-1015; GOG's init_info, which moves the cursor up one line before
  the next output (`DISPB3.ESP:59`). GOG's information text changed with
  it: one empty line now after the new game's first line, not before it.
- `inferior_io_form.esp` show_text/2 (OURS): the text laid out from the
  first changed row on, only the rows that differ erased and drawn. The first row shown follows the
  point, so after goto_beginning/1 the top is shown; output at the end
  scrolls as before.
- `editor_command_interpreter.esp`: the window is shown before the first
  input is waited for (OURS).
- `editor_text_buffer.esp`: lines found in place in the gap buffer, the
  gap moved in one copy (OURS).

Measured: 8,036 next_line and 106,246 glyph sends to the end of the
display (before: 69,346 and 3.9 million in 1,443 s, not ended), about 65 s
on a busy machine. A line added to a long text costs the same after 200
lines as after 40 (`test_long_output_costs_its_line`).

The full live session (`run --full`, 2026-12-27) ran make_txt,
make_wmdata, 構造解析実行 (its display, then EXIT, at 1,403 s with other
jobs running), 表示, EXIT and コンパイル of the whole rule file, to the
stop below.

**コンパイル (compile)** runs: lex.esp, parse.esp and codegen.esp turn a
rule file into `ctx:rule>NAME.out`, and its class (`context_rule`) is
catalogued. With a file of up to 206 rules (the first of
`txt_struct.rule`, in its order; 30 in the test, 200 in the screens) it
goes to its end. **With all 423 rules in one file it stops at the last
step, the catalogue.** The rules are compiled and written, but the class
does not fit KL0: a local call would go back 32,886 words and the
instruction's field is 16 bits (`espc.py` refuses it: `code size`). So
catalogue/3 fails, the held compile/1, which has no cut after gencode,
goes back into it, and its putl/2 comes after close_code_file/1: the
session stops at `standard_output_file putl/2 after close_output/1`. The
held `out_ph*.esp` are the same rules in five classes of 192, 162, 193, 59
and 54 rules, each of which fits; that the size is why they were cut up
is INFERENCE. The command needed only `character`
is_control/2 and to_lowercase/3 (INFERENCE, `apps_simpos.py`).
RUNS-MATCHES, KNOWN-PLAINTEXT: of the 423 rules, 420 are the clauses of
the held `out_ph12/13/14/5/6.esp`, none differs, and 3 are in no held
file (`change_group_ope2`, `change_group_ope3`, `change_rel_group`); the
held files have 2 rules of their own (`change_grp_ope4`,
`change_grp_ope5`). All five are the steps from one rule group to the
next: the held files are the same rules cut up by phase (INFERENCE).
Both error files are empty. `stage compile` does it headless in about 3
minutes. The comparison drops white space and comments and reads the
class's own name as one (`compare_rules`).

`run --wm FILE` gives 表示 the working memory of a former
rule_interpreter run. `txtstrct_wm6.json` is phase 6's, from the held
.init, reduced to what str_dsp.esp reads (DERIVED: `stage
rule_interpreter --wm FILE`; TXTSTRCT_FULL=1 checks it). `run --rules N`
compiles the first N rules, `run --full` clicks 構造解析実行 too.

## Not reached

Every command of CTX's menu now runs. Left:
- the whole `txt_struct.rule` as one class (above): a limit of the
  machine's code, not of a stand-in;
- the compiled `txt_struct.out` is not itself run on a text (the
  program's own rule_interpreter calls the held phase classes);

## Owner questions (2026-12-27)

1. Output at the cursor for every pmacs window (as now), or only for
   windows made with `with_pmacs_window`? Recommended: every one; TXTSTRCT
   and GOG, two unrelated held programs, both need it.
2. A typed C-n on the last line: still stops (OURS), while next_line/1 from
   a program adds a line. Recommended: leave it. (kappa2 sets
   `next_new_line := 0` itself, which hints that SIMPOS's default was not 0.)

**Owner, 2026-12-27 (standing answer, "do recommended"):** output at the
cursor for every pmacs window; the typed C-n left as it is. Both are how it
is now.

## Injections

`tools/injections/txtstrct.json` (`python3 tools/inject_run.py
tools/injections/txtstrct.json`), OBSERVED 2026-12-08: 14 of 14 caught,
each failing exactly its listed tests (the table is in
`psi/test_txtstrct.py`'s header): the four espc fixes, the atom text,
putt/2's naming and bare kanji, the template decoding, getc/2,
enter_atom/3 on codes, get_number_string/4's radix 10, the typed text
field and the shared input buffer. CHAL's putt injection is now
`putt_singletons_unnamed` (`tools/injections/chal.json`).

All 33, the display and compile round's added, OBSERVED 2026-12-27: 33 of
33 caught (the same table; most of the old ones now fail `test_display` and
`test_compile` too; `input_not_shared` re-aimed, see there). Two were not caught at first (`next_line_uncut`,
`line_start_past_the_gap`) and the tests were made stronger
(`test_next_line_makes_the_line`, `test_lines_around_the_gap`). The four
older injections whose text this round changed (`next_new_line_off`,
`next_line_adds_no_line`, `putc_output_end_not_kept`,
`gap_down_off_by_one`) were re-aimed at the new code and re-run.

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
   messages.

2026-12-27 (`run --wm txtstrct_wm6.json --rules 200`; screens 1, 2, 4
and 6 re-rendered byte for byte the same):

7. `txtstrct_7_display.png`: 表示, the structure from its first line. The
   display after 構造解析実行 in the full session (`run --full`) is the
   same picture, byte for byte.
8. `txtstrct_8_display_end.png`: the same after ESC `>` typed: the last
   lines, to 結論.
9. `txtstrct_9_compile_rule_menu.png`: コンパイル's pop-up rule menu.
10. `txtstrct_10_compile_done.png`: its four messages and コンパイル終了;
    the session waits for the next command.
