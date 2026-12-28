# COGITO (Summarizing): a SIMPOS-only application (2026-12-10)

COGITO, the Summarizing Support System (IFS No.45,
`natural-lang/simpos/sum.tar.Z`, ICOT 1992), reads a text already turned
into its intermediate language (`NAME.mea`, `NAME.org`), analyses it
(case frames, anaphora, theme, dependency, coherence between simple
sentences), weighs each simple sentence for a summary, and has a
Man-machine Interface for editing the summary and a World Knowledge
Editor. It runs on SIMPOS alone (`docs/apps_plan.md` §4).

- Code: `psi/sum.py` (compile, install, run, report); kl0 models in
  `psi/apps_simpos.py`; stand-ins in `psi/standin/`; one compiler rule in
  `psi/espc.py`; one loader rule in `psi/librarian.py`.
- Test: `psi/test_sum.py`; injections `tools/injections/sum.json`.
- The archive is read in memory only. Nothing from it is in the
  repository; the test pins ASCII fragments, the stand-ins' drawn table
  header, and counts.

Labels as in `tools/agent_rules.md`.

## Verdict

**2026-12-28: the importance evaluation RUNS-MATCHES.** The held samples CRAY
and COMPUTER hold, after their text, the analysis and the values `eval/3` that
a PSI gave them (seen when TM-751's worked article was looked for in the
archive: its Fig. 6 is CRAY, the names blanked). `:eval` run again here on that
analysis gives every one of the 20 and 23 values (`--session evaluate --text
CRAY`, test_saved_evaluation). IF1000 holds values with no analysis, all 0; here
each is 1, as the held first_sentence/2 gives (test_evaluation_is_made_again).
The analysis itself (テキスト解析) has no oracle still: next section.

What follows is the verdict before it.

**RUNS-NO-ORACLE. The Summarizing Program's analysis and the importance
evaluation run to `> Success !!` on the sample GOLF, by a route that
needs one OURS file per text (open decision 1). The Man-machine
Interface runs MAN's example of operation whole, prints included, with its
windows rebuilt (2026-12-27, below). The World Knowledge Editor (MAN 3) runs
from its line to 終 and the debugger's `> Success !!` (2026-12-26). The other
documented start stops, named below.**

The archive prints no session and no sample output: MAN.j (Japanese)
describes the operation in prose and lists the menus; INSTALL lists the
catalogue steps. The program is also described in the FGCS'88 R&D
report, `docs/nonlocal/lit/fgcs/1988/FGCS88en-proc1/88eRandD-5.pdf`
p.12 §4.5 ("A Summarization Support System ...", references p.15),
which prints no screen of it either. So nothing is matched. The one
checkable item is the menu: MAN 1 (2)'s list of the analysis menu
against the menu the held top_menu.v32 draws. They differ in small ways
(MAN "一貫性関係の表示", drawn "4.一貫性の表示"; MAN's "...表示" with "の";
the second column's order), so the archive's MAN is of an earlier
version than its code (INFERENCE).

## The papers (2026-12-28)

TM-415 (1987), TM-428 and TM-429 (1988), TM-637 (1988) and TM-751 (1989), read
as page images, describe four states of a program that changed; the held one
is the archive's v3.2 (1992).

- **How importance is scored.** Three papers, three rule sets, none of them the
  held default one:
  - TM-428 Fig. 4 (PDF p.3): seven rules added up (first of a paragraph +1;
    the longest path of links; the links; the links that point to it; the
    largest frame +1; a new fact +1; a word the user names +999), Table 1 an
    example for 11 sentences;
  - TM-751 §4.1 (PDF pp.13-16): E = sum of W_i E_i over seven rules, rule 1 the
    sentences that depend on it at n links, weighted (1/2)^(n-1); Table 5 and
    Fig. 15 give CRAY's 19 sentences (16.50, 9.00, 2.00, ...);
  - held `cog_eval.v32` (`eval_all2/1`, not on MAN's route) is nearest TM-637
    and TM-751 (frequent, important and emphatic words, embedded sentences -1,
    links, anaphora, fact or opinion), with its own weights;
  - held `evaltest.v32`, which MAN's `:eval(#cogito_v32##eval)` runs, adds
    four: 1 for a sentence with a unit, the number of links to it, and two
    that are 0. This is what the samples' saved values are.
  So TM-751's Table 5 cannot be an oracle for the held code: CRAY's saved
  values are 8, 5, 2, 4, 3, 3 ... for 20 sentences.
- **The analysis does not give the saved one.** テキスト解析 run here on CRAY
  gives 35 coherence links; the file has 26, and 3 are the same. The relation names
  differ too (接続 there, 文内連続 / 文外連続 in the held coherence.v32), so the
  file's analysis was made by an older version (INFERENCE). Not a
  mismatch of ours that can be told apart; TM-751 Fig. 13 differs from both.
- **The windows.** TM-429 (PDF pp.1-2) shows the 1988 interface: a main menu of
  summary editor, shallow and deep processing, and a table editor with four
  windows (table_menu, canvas, information, text). None is the held
  you_edit.v32's, and gen_menu_win is not named: the rebuilt windows
  (`sum_esp/`) stay as they are, their look OURS.
- **The intermediate language**: TM-751 Fig. 3 (PDF p.23) gives meaning/4's form,
  `meaning([concept,id], relation, [concept,id], [paragraph, sentence, simple
  sentence, word])`, that of the held .mea files.

## The sessions (`python3 -I psi/sum.py run --session S [--route con]`)

Each is started as MAN.j says: "デバッガから次のように入力する", the system
menu's debugger, then MAN's line (`COMMANDS` in `psi/sum.py`, HELD
text). About 10 s each.

| session | MAN | stages | stop |
|---|---|---|---|
| `analyse`, con route | 1 (2) (f)-(j) | 中間言語のロード `GOLF`, テキスト解析, 終了, then the line's `:eval` | **none**: the debugger answers `> Success !!` and prompts again |
| `show`, con route | 1 (2) "フレームの表示" | from the system menu (INSTALL Remark item, OURS label): load, analysis, 3.フレームの表示, `l` (list), `0` (frame 0), RETURN, 終了 | none: the process ends |
| `extract`, con route | 1 (2) (a)-(d) | load, 3.未知語の抽出 (GOLF.dic written empty: every word known), 4.世界知識未登録語の抽出 | **unbound receiver** in michigo.v32 (held slip, FINDING 1) |
| `analyse`, held route | 1 (2) (f) | load: `TextName>GOLF` | the load asks `TextName>` again: no `GOLF.con` is held (open decision 1) |
| `edit`, con route | 2 (1)-(2), the 操作例 | the text named, 解析, 評価, 要約箇所表示, borderline 4, 印刷, 切り替え, 印刷, 切り替え, 終了 (2026-12-27) | **none**: `> Success !!` |
| `evaluate`, con route | 1 (2) (j) | load, 終了, `:eval` on the analysis the file holds (`--text CRAY`, COMPUTER, IF1000; 2026-12-28) | **none**: `> Success !!` |
| `wkm` | 3 (1)-(3) | `:new(#main,Obj),:summary(Obj,wk,100,0),...`, then 終 | **none**: the editor ends, the debugger answers `> Success !!`, `:backup(#backup_wk)` has written `wk.bak` (260 lines). The system window MAN 3 (3) then names ("Save All asserted predicates") is not drawn (OURS gap, open decision 7) |

What the analysis does (con route, measured, the test pins it):
- the load reads GOLF.mea exactly: 89 `meaning/4`, 5 `topic/2`, 76
  `unit_tbl/8` (the file's own counts), `max_ss` 16 through cprolog's
  setof;
- テキスト解析 runs over 6 sentences and 16 simple sentences (the
  analysis window prints each number) and asserts 64 frames, 66
  `meaning2`, 39 `anaphora`, 16 `theme`, 16 `dep`, 28 `coherence`
  (65, 42, 29 before 2026-12-26, when class wk's world knowledge was
  empty: below);
- five warnings come in the error window (`analyze_np1>` x4,
  `analyze_np3>`), each acknowledged with RETURN as the window asks. The
  first was traced: link_frames' `:temp(#dynamic,...)` fails after a
  cut. It is the program's own behaviour on this text (INFERENCE: menu
  items 5 and 6 show or ignore such words);
- `:eval(#cogito_v32##eval)` asserts `eval(tanbun, N, V)` for N = 1..16
  (V = 17 for the first, then 1 to 4);
- フレームの表示: the list shows frames 0 メジャー大会, 1 root, 14 アウト,
  16 イン, 18 人; frame 0's table is drawn with the header
  `|\.15s|\.15s|\.4s|\.7s|`.

The `show` session is started from the system menu, not the debugger:
the frame window (1600 x 1120 at (0,0), text_anal.v32) drawn over the
debugger's two windows needs a save area larger than winfb's 65,536
words (`bitmap_display save/7: winfb status 4`, observed). OURS choice;
the PSI's own save memory size is not known.

## Install (`psi/sum.py` head)

- INSTALL 2: package cogito_v32, `*.V32` then `*.wkm` catalogued; "If
  error message is displayed, skip that class." 109 classes compile;
  title.v32 is dropped (a method head in the local part: the class is
  skipped, as INSTALL says). Three classes are defined twice:
  inherit and dummy keep the later; **focus_pro is kept from
  focus_pro.v32** (`KEEP`, INFERENCE, open decision 3): comp_pro.v32 and
  if_pro.v32 define it too, naming the world knowledge classes
  hitachi_wk and if1000_wk, which the archive does not hold; wk.v32
  holds GOLF's.
- The samples (COMPUTER, CRAY, GOLF, IF1000: `.mea`, `.org`) are put in
  `me:` (OURS place). The con route adds `NAME.con` = `textname("NAME").`
  (OURS).
- Fonts as `psi/knov.py`; kanji_28.font (not held) entered for
  kanji_16.font's file.

## The built-ins: the census's "63 beyond", counted

`docs/apps_plan.md` gives sum 22/63 (classes / built-ins beyond MENDELS).
Of the 63:
- **51 are not built-ins.** They are `:- dynamic` local predicates of the
  classes dynamic, cogito_eval, gen, morph_result, wk, which espc parses
  but `psi/esp_census.py`'s walk does not count as locals.
- **prohibit/1 and the six of the census's unknown list** (is_a/2,
  numeric/3, part_of/2, rel/2, unique/1, val/2) are data.wkm's dynamic
  predicates in the prefix-operator form `:- dynamic is_a/2,...;` after
  `add_operator(dynamic,fx,1080)`. espc now reads that form (OURS
  reading, one declaration per element).
- **unify/2, less_than/2**: already compiled by espc.
- **True KL0 rows, both off every route run here:**
  - `method_call/3` (to /11): TM-388 App. D pp.145-147, a built-in
    (`docs/simpos/layers/KL0.md:181`, ESP.md:177; Giho 8609 p16 shows
    it in a trace). Used only by cwindow.v32:95-111, behind the analysis
    menu's 5.デバッグ. Six cwindow predicates are refused for it.
    Recommendation: leave it until a route needs it (open decision 4).
  - `set_slot/3` in the bare form: cprolog.v32 set_debug/reset_debug,
    not called on the route. Closed 2026-12-15: espc compiles it (blt 2f,
    INFERENCE row added for CIL, psi/readme/cil.md); 8 refused now.

The census's own count is not changed here (open decision 6).

## Classes and rules added (labels)

- `psi/espc.py`: the prefix-operator `:- dynamic` list (data.wkm:5,
  18-19, HELD form; OURS reading).
- `psi/apps_simpos.py`:
  - library_utility `assertz/3` (INTERPOLATED as assert/3; USAGE
    inp.v32);
  - library_utility's class argument given as the term
    `cogito_v32##dynamic` (no `#`), taken as the atom (USAGE, 155 uses;
    OURS reading);
  - putf/3's `\.Mc`, `\.Md`, `\.Ms` with no first parameter (fwindow.v32
    display/3), read as kwic's re-implementation fncSPutf.esp command/9
    does (INFERENCE). `\.Ms` cuts and pads by characters, not by the
    text (a kanji with no mapping is one `<hhhh>` token).
- `psi/librarian.py` slot_number: a plain slot name that misses is tried
  as the receiver's own component `pkg##class$name` (cprolog.v32
  recorda/3's `:get_slot(#cprolog, ref, Ref)` on its `component ref`;
  INFERENCE). Only lookups that missed before change.
- `psi/standin/as_standard_io_window.esp`: `unquote_atom/1` (a no-op,
  INTERPOLATED: putt writes through a fresh buffer), `putb/3` (the first
  N characters as a line, INFERENCE from evaltest/michigo's use),
  `getl/2` (the line typed, echoed, to RETURN, as a string; INFERENCE).
- `psi/standin/multi_column_menu.esp`: the nature as_input, for its
  `read/2` (a nature, not a copy: a copied read/2 was a second
  alternative in librarian_command_menu and broke the file manipulator's
  abort) and a menu made with no size resized when
  set_font/2, set_label_font/2 or set_title/2 change its natural size
  (TM-125 p7, INFERENCE). Without it 7.終了 was cut off. A menu given a
  size by set_size/3 keeps it (`before:set_size`; MENDELS's title strips
  are sized so, then given a font).

## Not held (searched 2026-12-10)

All 298 IFS archives were searched by content (each member, in memory)
for gen_menu_win, jyuuyou_win, you_menu_win, hitachi_wk, if1000_wk and
focus_pro2. Only sum.tar.Z names them, as callers. COGITO's own classes
not in the archive (22): the Man-machine Interface's windows
gen_menu_win, gen_hyoji_win, jyuuyou_win, you_hyouji_win, you_menu_win,
hyou_sen_win, gen_file_win, keyw_in_win, uni_sen_win, gen_mes_win,
y_sa_w, b_in_w (you_edit.v32:2050-2098), dbg_win, printer; gen_summary
(run.v32:108), simple (run.v32:87), peek, debug (top_menu's debug
items), focus_pro2 (nwindow), hitachi_wk, if1000_wk; as_turning_menu and
with_default_mouse (natures). The README's `*.edt`, `*.sum` and `*.wk`
files are not in the archive either. None of these is SIMPOS
but `printer` ([`spooler.md`](spooler.md)).

**The Man-machine Interface's twelve window classes are rebuilt** in
`psi/sum_esp/` (2026-12-27): RECONSTRUCTED-FROM-MANUAL where MAN.j 2 (2)
names a menu's items, INFERENCE from what you_edit.v32 sends them; the
places and look OURS, drawn at 4/5 of the held sizes so that the 28-dot text
fits the screen. Its two 印刷 print through SIMPOS's spooler: the text with
what is over the borderline underlined, and the extract.

## FINDINGs

1. **sub.v32 append_string/3** calls `string(S,L1,_)` with S unbound,
   and the clause keeps FileName/L/ExtL/Ext left from
   textname_to_filename; so init_wk fails, the second clause prints its
   putb message, and `read_dict1` refutes on an unbound ObjClass. This
   is the held code's own slip; 世界知識未登録語の抽出 cannot run as held.
2. **write_line/2 as a line end.** COGITO uses `:write_line(W,"")` for a
   new line (context.v32:179 `ttynl`, fwindow ol_lp, michigo). The
   shared as_output stand-in's write_line writes no newline (TM-112 p16
   gives only the signature), so the lists run together on one line
   (screen 5). Shared stand-in: not changed (open decision 2).
3. The warnings of テキスト解析 (above) come from the held code on the
   held text.
4. **終了 in the extract's menu works only as its first command**
   (2026-12-27): end_youyaku2/1 (you_edit.v32:1485-1488) keeps its later
   answers to itself. The held code's slip; MAN's example goes back first.

## Open decisions (recommendation first)

1. **The `.con` file.** Recommend the con route as the default:
   `NAME.con` = `textname("NAME").`, OURS. inp.v32's load reads
   `NAME.con` for #dynamic's saved predicates before the .mea; none is
   held, an empty one loops on "input file error" for ever (observed),
   and with none the load asks `TextName>` again. MAN 1 (2)(i) makes the
   .con by saving; the sample's first one is not in the archive.
2. **write_line/2 ends the line** in the shared as_output stand-in.
   Recommend yes (COGITO's three uses need it); other apps' tests must be
   re-run. Not done here: shared. (2026-12-27: EUODHILOS's and Kappa-II's
   prints need it too; `spooler.md`, open decision 4.)
3. **focus_pro kept from focus_pro.v32** (KEEP). Recommend keeping;
   the alternative (the last catalogued, if_pro's) stops at
   if1000_wk:rel/3, a class not held.
4. **method_call/3..11 as a KL0 row.** Recommend later, off route.
5. **bare set_slot/3 as a KL0 row.** Done 2026-12-15 for CIL (blt 2f).
6. **The census counts `:- dynamic` locals as built-ins** (51 of sum's
   63). Recommend fixing `psi/esp_census.py` in its own commit and
   listing the rows that move (utter's too).
7. **The wkm stop: done 2026-12-26.** Stand-ins (INFERENCE from the held
   calls): library_utility get_class_id_atom_list/4 with `'$$local'`
   (main.wkm load_syori/2: the ids of the classes of that name in every
   package) and get_packages/2 (kwMan.esp's use); the nature-only
   as_turning_menu (main_win.wkm's windows). A driver change came with
   it: `psi/sum.py` install now starts each class's `:- dynamic`
   predicates with their source clauses, as librarian_simpos does for a
   catalogued class (INFERENCE). Before, class wk's 260 world-knowledge facts
   (wk.v32:38-) were not there: the editor found no is_a(root, X)
   and asserted is_a(root,icot) in their place (main.wkm tuika_syori/1),
   and the analysis ran without world knowledge (its counts above
   moved). Still open: the system window MAN 3 (3) names after 終,
   asking whether to retract the asserted predicates ("ALWAYS select
   Save All asserted predicates"), is SIMPOS's, not the archive's, and
   is not drawn; nothing names its code. Owner decision 2026-12-27: the
   window is left until a source for it is found.
8. **The analysis counts after wk.v32 loads** (64 frames, 39 anaphora, 28
   coherence, sentence 1 evaluated 4; 65, 42, 29 and 17 without the world
   knowledge). Owner decision 2026-12-27: COGITO keeps the counts it gives
   with wk.v32 loaded.

## Screens

`docs/simpos/screens/`, drawn by `--png` (2026-12-10):

| file | what |
|---|---|
| sum_1_analyzer.png | MAN 1 (1)'s line typed in the debugger; the analysis menu |
| sum_2_load.png | 中間言語のロード, `TextName>GOLF` |
| sum_3_analysis.png | テキスト解析 done (the menu again) |
| sum_4_eval_success.png | after 終了 and :eval: `> Success !!` |
| sum_5_frames_list.png | フレームの表示, `l`: the frames (one line: FINDING 2) |
| sum_6_frames_one.png | frame 0's table |
| sum_7_extract_stop.png | 世界知識未登録語の抽出's message before the stop |
| sum_8_edit_print.png | MAN 2 (2)'s example at 印刷 (2026-12-27; the windows rebuilt) |
| sum_9_wkm_stop.png | MAN 3 (1)'s line; the old stop (2026-12-10) |
| sum_11_wkm.png | 2026-12-26: the World Knowledge Editor, root's entries from wk.v32 and the command window |
| sum_12_wkm_end.png | 2026-12-26: after 終, the debugger's `> Success !!` |
| sum_10_held_textname.png | the held route: `TextName>` again |

## Injections

`python3 tools/inject_run.py tools/injections/sum.json`, OBSERVED
2026-12-10 (A = test_analyse, Sh = test_show_frames, E = test_extract,
H = test_held_route, C = test_compile, K = test_focus_pro_kept):

13 of 13 caught:

```
  putf_s_cut_by_text             Sh
  dynamic_operator_form_skipped  C
  dyn_class_term_refused         A, E, H, Sh
  assertz_missing                A, E, Sh
  slot_component_fallback_off    A, E, Sh
  getl_missing                   A, E, H, Sh
  putb_missing                   E
  unquote_atom_missing           A, test_edit, E, H, Sh
  menu_as_input_missing          A, E, H, Sh
  menu_not_resized               A, Sh
  focus_pro_last_kept            A, C, K, Sh
  con_file_empty                 A, test_con_text, E, Sh
  menu_given_size_not_kept       test_mendels_drive test_method_editor_title_kanji_16
```

2026-12-26 (the World Knowledge Editor), 4 of 4 caught, OBSERVED:

```
  get_class_id_atom_list_missing test_wkm
  turning_menu_not_a_menu        test_wkm
  dynamic_source_not_seeded      A, test_wkm
  wkm_end_not_clicked            test_wkm
```

2026-12-28 (the importance evaluation), 1 of 1 caught, OBSERVED:

```
  evaluation_drops_a_link_kind   A, test_saved_evaluation
```
