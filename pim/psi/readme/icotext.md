# ICOTEXT: the sixth SIMPOS-only application (2026-12-09)

ICOTEXT, a support system for generating controlled Japanese text and
semantic structures (IFS No.46, `natural-lang/simpos/icotext.tar.Z`,
ICOT 1992), joins morphological analysis, syntax analysis, semantic
analysis and sentence generation. Given a Japanese sentence, it gives
back a clearer sentence and the sentence's semantic structure. It runs
on SIMPOS 7.1 with two other ICOT systems, LAX (the morphological
analyser) and SAX (the syntactic analyser) (README 2, INSTALL 1).

- Code: `psi/icotext.py` (compile, install, run, report); the stand-ins
  in `psi/standin/`.
- Test: `psi/test_icotext.py`; injections `tools/injections/icotext.json`.
- The archive is read in memory only. Nothing from it is in the
  repository; the test pins ASCII fragments and counts.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-MATCHES on the paper's prose for Figs. 4.6 and 4.12 (the semantic-structure window's held samples);
RUNS-NO-ORACLE elsewhere, up to the first call into LAX; then STOP (not
held).** The program opens all its windows and takes the first command.
Since 2026-12-10 the semantic-structure window, reopened from its icon,
draws the held sample structures (below, "The held-data route"). At the
first sentence the program asks LAX for the dictionary, and LAX is not
held for PSI.

- **Compile.** INSTALL 2 (4) catalogues 112 .esp files, and they give
  122 classes. Packages: saxobj and laxobj where a file's
  `use_package/1` names one, else ict4 (INFERENCE: the code names
  `ict4##ki_2`). Nine classes are defined twice (ki_h3.esp and
  ki_main_test.esp, dummy_ki.esp, ...); the later catalogued one is kept,
  as in DISC (INFERENCE). Other results:
  - ki_dat.esp is a list of sentences, not ESP, so its one item is
    dropped. Its text is the sentence file `ki:TEXT>ki_h3.dat` (below).
  - Six predicates are refused, each because a variable is used before
    it is bound: bunkatu doushi_shikaku/4, and five in imi_draw_win's
    or-branches. None is on the route.
- **Install.** INSTALL 2 (2) and (3) translate the LAX dictionary and the
  SAX grammar with those systems, so they are NOT DONE (see the stop).
  - `ki:init_typ.dat` is the archive's init_typ.esp, `init_typ("source",
    "ki_h3.dat.1")` (HELD; the reader's file name, INFERENCE).
  - The sentences are ki_dat.esp's.
  - The defines `me` and `ki` point at `>sys>user>ict4` (INFERENCE).
  - The menu item `{"ICOTEXT", ict4##ki}` is OURS (INSTALL names no
    entry). `ki`'s goal is the one that opens the whole window set.
  - Fonts: as in KNOV (`mendels.install_fonts`). kanji_28.font is not
    held, so kanji_16.font is entered under that name (OURS).
- **The session** (`psi/icotext.py run`, screens below):
  1. ICOTEXT from the system menu. ki_2 ki/1 starts the analysis
     processes. keitaiso_main (morphemes), imi_main (semantics) and the
     dependency windows each make their windows and close them to icons.
     bun_bunkatu (sentence division) makes its window and leaves it open
     (window_test.esp:24-25 closes it, then activates it again).
  2. The division menu's CLOSE puts that window away (bun_bunkatu
     case_by_code clo). ICOTEXT's main window shows: the input window,
     the message window, the command menu (文入力, 文選択, 環境設定,
     再解析, abort, close, exit) and the output window.
  3. 文入力 (`bun`), the main window's sentence input. The first click
     selects the menu; the second picks the item (the coordinator
     stand-in's rule). toiawase/2 asks whether the dictionary "source"
     is the one to use ([y/n]).
  4. `y`. get_dict_obj/3 sends `:get_lex_obj(#lax##laxinf, Dict, Lex)`.
  Since 2026-12-10 the held-data route (below) runs between steps 2 and
  3: the semantic-structure window opened from its icon, three samples
  drawn, its CLOSE.
- **The stop.** `simpos: send lax##laxinf:get_lex_obj/3 (class class
  not loaded)` at ki_2 @43b. The send fails loudly by design.
  - LAX and SAX are separate ICOT systems: IFS No.37 (morphana, CESP on
    UNIX) and IFS No.41 (synana, Prolog/DCG).
  - The archive's BUGS (1994-01-11) says it cannot run on PSI-II from IFS
    alone, because IFS holds LAX in its CESP version and SAX in its
    Prolog version.
  - The classes ICOTEXT calls are not in either archive: lax##laxinf,
    laxobj, sax##lax_sax, sax_starter, saxobj##rdg_v26_4. Nor is the
    grammar rdg_v23.dcg that INSTALL names.
  - Every analysis path (文入力, 文選択, 再解析) goes through them first.

## The held-data route (2026-12-10)

The analysis needs LAX and SAX, which the owner parked on 2026-12-10
(option (a)). One path in the held code needs neither: the
semantic-structure window (意味構造表示ウィンドウ, imi_main.esp) draws
the held sample structures of imi_sample.esp. Its superior's
send_command/3 (imi_super.esp:43-55) takes a letter typed into it:
`A`-`Z` (JIS 9025-9050) and `a`-`z` (9057-9082) draw `bun(N)`, N the
letter's place, through `:sample(#imi_sample, N, Data)` and
`:set_imi_data(#imi_main, [Data])`. That is the held program's own
analysis-free entry to the display. imi_sample.esp holds 26 live
`bun/2` facts, most with the sentence they encode in a comment above
them (HELD, dated "H3,12,4", 1991-12-04).

**The session** (`psi/icotext.py run`, after the division window's CLOSE):
1. `imi`: a click on the semantic-structure window's icon (OURS icon,
   below) shows the window again.
2. `sample1`: `a`. bun(1) is drawn: 私, 彼, 食べる, 受身, 確かな推量 (5
   nodes, 5 arcs; no comment names its sentence).
3. `sample7`: `g`. bun(7), "人は努力するほど認められる", the sentence of
   the paper's Fig. 4.12 (5 nodes, 6 arcs).
4. `sample18`: `r`. bun(18), "雨が降る場合こそ、延期する", the sentence of
   the paper's Fig. 4.6 (3 nodes, 2 arcs).
5. `imiclose`: its menu's CLOSE (imi_menu.esp execute_command(close)):
   back to its icon; the main window is uncovered.
Then 文入力 and `y` to the LAX stop, as before.

**The oracle.** The archive has no printed session. The paper
(doc/ipsj-nl-paper, the IPSJ NL paper on the semantic representation
SDG) names example sentences in its figure captions, but the figures'
bodies are not in the text file. What its PROSE states is checked:
- Fig. 4.6 (§4.2.3): an adverbial particle joined to an Rpp adds its
  meaning to the label of the Rpp's branch; こそ is listed as (強調).
  Drawn: the branch 降る -> 延期する labelled 場合+強調. MATCH.
- Fig. 4.12 (§4.2.4): an Spp that has its own subject (させる, られる,
  てもらう) gets a subject node like a case element. Drawn: an arc from
  人 to the 受身 node. MATCH. Difference: the arc has no case label
  (bun(7)'s data gives the subject as `1`, where bun(1)'s gives
  `{(が,agt),1}` and its arc is labelled が).
- Every drawn node (id below 1000) is the held bun/2's node with that id
  and label, in all three (test_semantic_samples). The nodes from 1001
  are the attribute nodes imi_kaiseki makes (受身, 確かな推量).
- All 26 samples draw (test_all_samples_draw, headless).
Not checked: the layout (positions, the curve of an arc), which no
held source gives.

**Sentence generation: FINDING.** After a drawing, draw_imi_kozo/5 calls
`:output_term(#imi_main, IDList)`, which asks `#ict_gen` for the
generated sentence and shows it in the main window's output pane
(ki_main_test.esp display_sentence/2, "文生成結果:"). Nothing is shown.
`ict_gen` is defined twice: ict_gen92.esp (92-02-24, "generation from the
semantic-structure display data", taking the displayed {Kakari, Nodes,
Attributes} as a vector) and make_sentence.esp ("the latest version",
taking an `X*Y` form of n/p terms). INSTALL catalogues make_sentence.esp
later, so its class is kept (the rule above). Its choice_number/3 fails
on the displayed form, and output_term's `; true` hides the failure.
ict_gen92's version would reach LAX instead: its class slots `lex` and
`sem` are `:get_lex_obj(#lax##laxinf, "source", Lex)` and
`:get_sem_obj(...)`. So no sentence is generated on either reading
(open decision 2).

**Not taken.** 再解析 (again) and the `n` answer to the dictionary
question both reach change_main's close_loop/1 (dummy_ki.esp:15-29),
which sends `:do_forcing_input(Win, close)` to the main window.
do_forcing_input/2 has no manual entry and only these three uses
(docs/simpos/required/requirements.tsv), so it was not stood in.

**Stand-ins added** (each labelled in its file):
- `sorted_sequence` (new; PRINTED TR-056 p8 "A sorted sequence is a
  sequence where each element is sorted according to its predefined
  order"): create/2, add/2, get_contents/2 (imi_set_data.esp sort/2),
  numbers ascending, repeats kept (OURS).
- `mathematical_functions` sqrt/3, sin/3, cos/3, atan/4 (INFERENCE from
  the names and imi_draw_win.esp's call sites; the series OURS; the
  machine's floating-point words are 32-bit).
- `as_graphics` clear/1, draw_filled_ellipse/8 and copy/9 in
  util_scroll.esp's order (Dst, Src, SX, SY, DX, DY, W, H, copy): the
  window draws in a hidden 2000x2000 window and copies the part in view.
  OURS: the copy takes the source's kept drawings inside the rectangle,
  whole, moved; nothing is cut at the edge. The zoomed form (a matrix)
  is refused loudly.
- `with_icon` close/1 now shows an icon, and `window_icon` (new, OURS
  throughout): no icon of the period is held. The icon is a 48x38
  labelled window, its label the first two characters of the window's
  title, in a column at the screen's right edge (x 1228, from y 600). A
  click on it shows the window again. INFERENCE: imi_main has no `open`
  handling of its own (kei_main and kkr_main do), so the window system
  reopens a window from its icon. The place is where no ICOTEXT window
  reaches: icons laid over the windows made a restack save more than
  winfb's 65,536 words (BADSAVE).

**The window system's limit met.** Raising the main window over the
semantic-structure window (a click on it) saves 1000x500 and 1200x500
areas, 69,000 words, past winfb's 65,536: BADSAVE. The route closes the
semantic window from its menu instead.

## Classes and rules added (labels)

Stand-in classes (`psi/standin/`, package simpos):

| class | label | basis |
|---|---|---|
| standard_popup_menu | INFERENCE (composition: temporary_menu) | kei_select.esp keitaiso_select_menu; window.md §8 row |
| popup_window | INFERENCE (composition: basic_window, at the mouse) | kei_bun_menu.esp kei_bunsetu_menu's base; TM-125 p11 [10] PROSE |
| standard_popup_choice_window | INFERENCE (composition: popup_choice_window) | kei_attr_menu.esp and three more |
| with_icon | close/1, set_icon/2 INFERENCE (USAGE; bodies OURS: off the screen, no icon drawn) | kei_main.esp:331, utls.esp:16; window.md §4.3 |
| temporary_multiple_select_menu | INFERENCE (composition: temporary_menu; one item chosen, OURS) | imi_main.esp:264-268 |
| window_subsystem | add_icon/4 INFERENCE (USAGE; body OURS: the id registered, the file not read) | utls.esp:14-22; window.md §8 row |
| choice_window | INFERENCE (composition: standard_choice_window; position, set_font, set_label_font, set_title as the neighbours') | my_pmacs_w.esp my_choice_window; window_test.esp:106-112 |
| sorted_sequence (2026-12-10) | INFERENCE (PRINTED TR-056 p8; three methods USAGE; order and repeats OURS) | imi_set_data.esp:44-48 |
| window_icon (2026-12-10) | OURS (the icon and its click; reopening INFERENCE) | with_icon.esp close/1; imi_main.esp read_loop/1 |
| mathematical_functions sqrt/3, sin/3, cos/3, atan/4 (2026-12-10) | INFERENCE (USAGE; numerics OURS) | imi_draw_win.esp:962-1341 |
| as_graphics clear/1, draw_filled_ellipse/8, copy/9 (2026-12-10) | INFERENCE (USAGE; the copy OURS) | util_scroll.esp:160-211; imi_draw_win.esp:252-256 |

Methods and rules:
- kl0: a class slot `X is Class` holds a new instance of Class, as an
  instance slot already did. PRINTED: TM-388 p.49 (3), "Generate an
  instance object for the class ... and store it as the slot value".
  Without it `environment is list` (kei_main.esp:36) held the class, and
  `:clear(Class!environment)` refused (test_class_slot_is).
- espc: an arithmetic expression inside a structure that is unified with
  a bound variable is evaluated first, as a structure put already
  evaluates one. INFERENCE from that put; KNOWN-PLAINTEXT: five held
  predicates refused before now compile to their held cells exactly
  (paragraph's scroll and scale draw_title/8, profiler_icon_image_lib
  test/1; kappa2's create_replace_format/6 and a write_isr/3 $or$), and
  no exact row is lost (paragraph 297 -> 300 exact, kappa2 1,998 ->
  2,000). Example: window_test.esp:55-60 `T1 = [superior(Oya),
  size(W-200,200)]`. 21 of ICOTEXT's refusals go (27 -> 6),
  bunkatu_window's create among them (test_head_struct_arith); kl1graph's
  ESP 9 -> 4.
- font create/3: a name without a type, "font:kanji_16"
  (ki_window.esp:18), is the .font file of that name. INFERENCE: other
  files of the same program name ">sys>font>kanji_16.font"
  (test_font_name_without_type).

## Open decisions

1. **LAX and SAX for ICOTEXT.** The route needs lax##laxinf
   (get_lex_obj/3, get_sem_obj/3), laxobj, sax##lax_sax (conv/3),
   sax##sax_starter (parse/4) and saxobj##rdg_v26_4. None is held in ESP
   for PSI. Options:
   - (a) stop here, as now;
   - (b) port LAX from IFS No.37's CESP source (morphana: OBJECT/*.esp,
     SOURCE/sample) onto the stand-ins, and look for SAX's ESP form.
     CHOSEN 2026-12-09. Examined 2026-12-10 ("Option (b) examined"):
     SAX is not held in ESP, so the port can only move the stop to the
     first SAX call; the port's cost is listed there. Not done:
     PARKED by the owner 2026-12-10 (option (a) now holds: icotext
     stays at the LAX stop, blocked on SAX being held only in Prolog);
   - (c) an OURS stand-in for the five classes that answers the
     archive's sample sentence. That is not ICOT code, so the analysis
     would be OURS.
   - **Searched again by content, 2026-12-26:** every member of the 368
     archives under docs/nonlocal (.tar.Z, .tar.gz, .tgz, .zip, nested
     archives two levels down; 37,552 members) was searched for
     `laxinf`, `lax_sax`, `sax_starter`, `rdg_v26`, `class laxobj` and
     `class saxobj`. The only hits are ICOTEXT's own callers (src/
     ans_input.esp, ict_gen92.esp, ki_h3.esp, ki_main_test.esp,
     return_sent.esp, return_sent2.esp, user_int.esp). No member defines
     any of the five classes. docs/named_not_held.md rows 272-273 (SAX
     IFS 41, LAX IFS 37) are unchanged: those systems are held in forms
     that do not define these ESP classes. So the stop stays at LAX
     (option (a), the owner's 2026-12-10 parking). Option (c) is the only
     route past it, and it would be OURS throughout. It is an owner
     question again, recommended against: it would put a made-up
     analysis where the held program expects ICOT's, and the screens
     after it would show OURS output as ICOTEXT's.
2. **Which `ict_gen` INSTALL keeps** (2026-12-10, "Sentence generation:
   FINDING"). Recommended: (a) keep the rule, the later catalogued
   (make_sentence.esp), and leave the FINDING recorded: no sentence is
   generated from the display, silently. (b) keep ict_gen92.esp's (its
   header names the display data as its input): generation then stops at
   LAX, as the analysis does. Either way no sentence is generated
   without LAX.
3. **do_forcing_input/2** (再解析 and the dictionary's `n`). Recommended:
   (a) leave it out until a manual names it; (b) stand it in as "put the
   datum in the window's input buffer" (INFERENCE from the name and from
   kei_main's read_loop/1, which reads `close`), which opens 再解析 and the
   sentence prompt after `n`; both then reach LAX or SAX.

## Option (b) examined (2026-12-10)

The owner chose option (b) on 2026-12-09: port LAX from IFS No.37 and
look for SAX in ESP. This pass did the search and a compile census. It
did **not** port LAX. The stop is unchanged, and no stand-in was added.

**SAX: not held in ESP.**
- Every tar archive under `docs/nonlocal/` was searched by content: 364
  archives, 34,364 members. The patterns were `lax_sax`, `sax_starter`,
  `rdg_v2[0-9]`, `laxinf`, `saxobj` and `get_lex_obj`.
- The hits are ICOTEXT's own files, and one other: IFS No.44's
  `natural-lang/cesp/sdiv.tar.Z`, `src/laxsdiV31.esp`. Its lines that
  call `:get_lex_obj(#lax##object_inf, "source", LEX)` and
  `get_sem_obj/3` are commented out (`%!V31`). sdiv's INSTALL tells the
  user to skip `lax##object_inf`, `laxobj##select` and
  `sax_data_change` ("Skip this class and continue").
- IFS No.41 (`natural-lang/unix/synana.tar.Z`) holds SAX only as
  Prolog: `PARSER/spr24.pl`, `PARSER/sax` (a Prolog loader) and the
  grammar `GRAM/*.pl` / `.dcg`. There is no class and no ESP.
- `rdg_v23.dcg` (INSTALL 2 (3)) and `rdg_v26_4` are not held. synana
  has `GRAM/new_rdg_t2.dcg` and `DIC/1002v03.dcg`.
- So ICOTEXT would stop at its first SAX call even with LAX ported.
  That call is `:conv(#sax##lax_sax, Data, Sax_In)` in ki_main_test.esp
  analyze2/5 and ki_h3.esp. It comes right after LAX's lexs/3, sems/3,
  `laxobj##select` select/3, link_keitai and sax_data_change, all inside
  analyze/6.

**LAX: the held version is not the one ICOTEXT calls.**
- morphana (IFS 37, 1992) has a class-method interface (README §5):
  `:lexs(#laxsys##lex_interpreter, Sentence, ^R, LEX)` and
  `:sems(Class, R, ^RR, SemType, LEX)`, on an intermediate dictionary
  opened with `:open(#laxsys##imf_dictionary, ^LEX, Dictname, MdifDir)`
  or made with `:start(#laxsys##lax_trans, ...)`.
- ICOTEXT and sdiv use a later form: `:get_lex_obj(#lax##laxinf, Name,
  ^Lex)`, then `:lexs(Lex, Sentence, ^R)` and `:sems(Sem, R, ^RR)` on
  instances. sdiv also uses `:create(#laxobj##lex_engine, "standard",
  LEX)` (execV3.esp:151).
- No held archive has `laxinf`, `object_inf` or `lex_engine`. A port
  would need an OURS adapter, as the brief foresaw. `laxobj##select`
  (OBJECT/select.esp) is held under the name ICOTEXT uses.

**The compile census** (espc, in memory, INSTALL's order: _simpos,
macro.esp, lax_macro.esp, OBJECT, _source; package from each file's
`use_package`):
- laxobj: 4 of 5 classes compile. `convert` needs the macro bank `strs`.
- laxsys: 5 of 24 compile. Nineteen need the banks `lax_env`, `strs` or
  `file_macro`.
- Those banks are package lax's (macro.esp, lax_macro.esp). The lax
  package does not compile: espc stops with `KeyError: 'Ins'` in to_reg
  (an inline goal's object, ClauseCompiler.inline). That is an espc bug,
  since it should refuse, not crash. It is the first thing a port must
  fix.
- macro.esp maps CESP onto a package `cesp` (`#cesp##string`
  convert_to_16/3, `#cesp##symbolizer`, `standard_out`/`standard_in`
  files). INSTALL 1 builds lax on the environment `cesp`. No `cesp`
  package for SIMPOS is held, so it would be OURS.
- The intermediate dictionary is a set of files (cat, cid, ent_i, fea,
  rev, sav, sem, sid, trie_i, upd; README §4). They are written through
  fixrec_file / hash_files / bfiles. INSTALL 2 (2) translates
  `src/source.lax` (672 KB, held in the ICOTEXT archive) into them.

**Cost, as found.** To bring ICOTEXT from the LAX stop to the SAX stop,
a port needs all of the following:
- the espc fix;
- an OURS `cesp` compatibility package;
- the file classes;
- a full LAX translation of a 672 KB dictionary on kl0;
- the laxinf adapter.

The gain is a few steps: the morphological result and the link and
data-change steps, then the SAX stop. Open decision 1 is updated below.

## Screens

`docs/simpos/screens/icotext_N_*.png` (`psi/icotext.py run --png DIR`):
1. `icotext_1_menu`: the system menu with the ICOTEXT item;
2. `icotext_2_icotext`: the sentence-division window (input, operation,
   message panes and its menu);
3. `icotext_3_close`: ICOTEXT's main window after CLOSE, the four icons
   (OURS) at the right: 形態, 係り, 意味 and the division window's (`ic`,
   untitled);
4. `icotext_4_imi`: the semantic-structure window, reopened from its icon;
5. `icotext_5_sample1`: `a`, bun(1) drawn;
6. `icotext_6_sample7`: `g`, bun(7), Fig. 4.12's sentence;
7. `icotext_7_sample18`: `r`, bun(18), Fig. 4.6's sentence (場合+強調);
8. `icotext_8_imiclose`: its CLOSE, back to its icon;
9. `icotext_9_bun`: 文入力 chosen (the dictionary question);
10. `icotext_10_dict`: `y` typed, the stop.

Window titles in a label font showed kanji as boxes where the stand-in
draws the label in the default font. Since the font sweep (2026-12-12)
the default font's partner draws them (M+ j12r, OURS-SUBSTITUTE); the
label font the held code gives (ki_window.esp font_title_set:
set_label_font/2, kanji_16) still does not reach the Pmacs window's
label: an open item in psi/fonts/README.md "The font sweep".

## Injections

`tools/injections/icotext.json`, OBSERVED 2026-12-10 (`python3
tools/inject_run.py tools/injections/icotext.json`), all 13 caught as
listed there. The first six (2026-12-09) now also fail
test_semantic_samples (the route goes on past them); add_icon_missing's
OLD now names its first clause (GOG added a second, 2026-12-10).

| injection | caught by |
|---|---|
| class_slot_is_not_instance | test_all_samples_draw, test_class_slot_is, test_route, test_semantic_samples |
| struct_arith_refused | test_compile, test_head_struct_arith, test_route, test_semantic_samples |
| font_name_no_default_type | test_font_name_without_type, test_route, test_semantic_samples |
| add_icon_missing | test_add_icon, test_no_sentence_generated, test_route, test_semantic_samples |
| popup_window_missing | test_route, test_semantic_samples |
| close_not_deactivate | test_close_takes_off, test_icon_reopens, test_route, test_semantic_samples |
| sorted_sequence_descending | test_sorted_sequence |
| math_sin_sign | test_math |
| copy_missing | test_all_samples_draw, test_copy_and_clear, test_route, test_semantic_samples |
| filled_ellipse_missing | test_all_samples_draw, test_route, test_semantic_samples |
| icon_not_reopening | test_icon_reopens, test_semantic_samples |
| clear_unguarded | psi/test_gog_esp.py test_route (GOG's route times out; the guard keeps clear/1 off windows with text) |
| no_icon_shown | test_icon_reopens, test_route, test_semantic_samples |
