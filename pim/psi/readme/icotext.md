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

**Runs from the system menu to its own exit (2026-12-26). RUNS-MATCHES
where something held says what should come: LAX's result for
私がパンを食べた。 (dummy_ki.esp), SAX's output form and frame binding
(PRINTED, IFS 44), the paper's prose for Figs. 4.6 and 4.12, and the
generated sentences, which give the input back. RUNS-NO-ORACLE elsewhere:
the dependency grammar is OURS, so the attachments of longer sentences are
OURS too.** What is OURS in the analysis is in "LAX and SAX" below; the
sections before 2026-12-26's keep their history.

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
  SAX grammar with those systems: since 2026-12-26 by psi/icotext_lax.py
  ("LAX and SAX" below).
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
- **The stop until 2026-12-26** was step 4's send, `lax##laxinf:
  get_lex_obj/3`: the SIMPOS classes of LAX and SAX are in no archive (the
  archive's BUGS, 1994-01-11, says IFS has LAX in CESP and SAX in Prolog).

## What the LAX and SAX reports say (2026-12-28)

TM-756 (the LTB 1.1 manual, 1989), TM-755, TR-362, TR-200, TR-367, TM-556, and ICOTEXT's authors' own TM-434 and
TM-1163 were read against the parts below (docs/trtm_findings_2026-12-28.md has the pages).

- **LAX on ICOT's own printed example: RUNS-MATCHES.** TM-755 prints a whole sample dictionary (PDF p.21) and LAX's
  screen for くるまではとこをはこぶかね。 (PDF p.19). The dictionary, translated and run with the held interpreter, gives the
  screen's graph, every word and every link (test_icotext_lax PrintedDictionary). Three words of the screen (と, 歯, 粉) are not in the
  appendix and are added in the test.
- **Corrected by it:** `laxsys##imf_dictionary` gets/4 failed for a character whose class of 64 is empty, which stopped the
  analysis; now it has no entries. The translator refused an entry without a meaning part, which the manual allows.
- `same`, read three ways by INFERENCE, is PRINTED (TM-756 PDF p.255).
- **`sax_starter` is PRINTED** as SAX's start class (TM-756 PDF pp.340-341). Its result is a list of
  `{syntax trees, the top node's arguments, delayed goals, scores}`, so ICOTEXT's `[Phrases, Relations]` are the top
  node's two arguments. The stand-in had `{sentence, .., [], N}`; it now has that form. The tree inside is still OURS.
- **The structure shown first is PRINTED**: a modifier goes to the nearest word it can modify (TM-434 PDF p.1, 3.2).
- **Figs. 3.1 and 3.2 of TM-1163** (私がパンを食べる, 彼が来ないので会議を中止する): nodes, arcs, 原因理由 and 否定 match
  (test_printed_semantic_graphs). Difference: the figure gives 中止する a subject X; source.lax has no frame for it.
  Figs. 3.3 and 3.4 stop at LAX's select step here: one word is not in source.lax, 持てるだけ finds no path.
- Of TR-362's 30 printed segmentations eight were tried. Three have every word in source.lax, and their phrases match (test_printed_segmentation).
- LAX's dictionary set `lax##laxinf` get_lex_obj/3 is in none of these reports; it stays INFERENCE. SAX's algorithm is now
  known (TR-200, TR-367: identifiers passed between the words, left corner, bottom up); `sax_starter`'s search is still
  OURS, as the DCG grammar rdg_v23/v26_4 that SAX would run is not held.

## LAX and SAX (2026-12-26)

The owner, 2026-12-26: "It's fine to add capabilities", and stand-ins
where the original does not exist. Most of LAX turned out to be held; what
is OURS is small and is listed here. Code: `psi/icotext_lax.py`,
`psi/standin/icotext/*.esp`. By hand: `psi/icotext_lax.py lax TEXT` prints
every step for a sentence.

| part | what runs | label |
|---|---|---|
| the dictionary | IFS 46 `src/source.lax`: 6,355 entries, 1,678 categories, 1,544 rules | HELD; its translation into 104 classes OURS (64 by first character, as source.lax `classes(64)` and dict.esp get_file_no; 99 rules a class, as semdic_div.esp) |
| morphological analysis | IFS 37 `lex_interpreter`, `control_interpreter`, `convert` | HELD, with the changes ADAPT lists (the CESP macros left out, a slot read moved out of a structure, one append) |
| meaning construction | IFS 37 `sem_interpreter`, `sem_call_interpreter`; IFS 46 `sax_sem_type` | HELD |
| the open dictionary | `laxsys##imf_dictionary` | OURS (IFS 37's is a set of UNIX files), the messages the held interpreters send |
| `lax##laxinf` | get_lex_obj/3, get_sem_obj/3, lexs/3, sems/3 | INFERENCE from its seven callers; joins them to IFS 37's lexs/4, sems/5 |
| `laxobj##select` | ICOTEXT's own my_select.esp | HELD |
| `sax##lax_sax` conv/3 | the phrases' feature lists taken out | INFERENCE (both ends held) |
| `sax##sax_starter` parse/4 (class, result form PRINTED since 2026-12-28) | a left-to-right search under the printed conditions D1, D2, D4, D5 (IFS 44 DOC/rdg_gram_exp.tex) | OURS; not SAX's algorithm |
| `saxobj##rdg_v26_4` | the printed table of ranks over ICOTEXT's features | OURS; which phrase may depend on which. The case check and frame filling are the held `saxobj##check_gr_sem` |

So LAX here is ICOT's program on ICOT's dictionary; the syntax between it
and ICOTEXT's (held) dependency, node and style modules is ours, built on
ICOT's printed tables for version 1.0 of the same grammar.

**Which files' classes are kept** (`icotext.py` KEPT; before, the later
catalogued always): `ict_gen` from ict_gen92.esp, as every analysis stores
into `#ict_gen!div_data`, a slot only that class has; `ki_2`, `ki`, `init`
from ki_h3.esp ('91.12.03), as ki_main_test.esp's ('91.7.05) sends to
make_sem_data2 and conv_sem_data, which no file defines. This settles the
old open decision 2 from held code (the earlier finding that no sentence
was generated came from the wrong class).

**The session** goes on from step 3: `y`; 私がパンを食べた。 typed through
the kana-kanji handler (PF10 is the PC's F11); its structure; CLOSE, and
文生成結果 gives the sentence back; 文選択, 彼がケーキを作った。 from the
file; the morpheme window from its icon, its graph and list; the reading
of を corrected from 使役文の動作者 to 対象 (menu, DECIDE), PUT, CLOSE;
再解析; the dependency window with its diagram; exit, which ends the
program. Driven by hand besides: 文節グラフ; 環境設定 (dictionary and file
lists, saved to init_typ.dat); and
私がパンを食べたので彼がケーキを食べた。, which bun_bunkatu divides, the
first half analysed.

**Oracles** (test_icotext_lax.py): dummy_ki.esp `:dum/1` holds LAX's result
for 私がパンを食べた。: the same ten places, morphemes, connections and four
readings of が, and 食べ's two case frames, cell for cell. Differences,
from its older dictionary: the nouns' features are now lists, が is が/は,
voice and neg are absent. The printed RDG example (私が 食べた) binds the
dependents' numbers into the frames as ours does. ki_dat.esp's 17 sample
sentences all reach the last module.

**Findings.**
- *再解析 after a PUT in the dependency window does nothing* (HELD
  behaviour). ki_h3.esp reads the morphemes from `#ict_gen!div_data`, but
  the generator, run on every drawing, calls data_change/4 itself
  (ict_gen92.esp:271) and leaves its own there. From the morpheme window
  it works. Not repaired.
- 使役文の動作者 is the first reading of を in source.lax, so it is chosen
  until corrected; the held sample shows the same one.
- On a verb before a noun (食べたような ケーキ) the arc is right but its
  label is the noun's own particle: kakari_data_make.esp's rel_obj case
  queues that one. HELD behaviour given the detail names it reads.
- source.lax gives バス 乗物 where the frames say 乗り物, which nc_is_a does
  not join; such a case is let by only when no structure fits otherwise
  (rdg_v26_4.esp case/7, with check_gr_sem.esp's commented-out clauses as
  the evidence).
- `sax_sem_type!rank` is set on by a rpp and never off, which changes the
  next sentence; laxinf puts it back (OURS).
- A word source.lax lacks is marked 未登録語 by LAX, and the analysis then
  ends there (sems/3 gives it no meaning, select/3 finds no path): the
  command menu waits for the next command, with no message.
- bun(7) (sample g) gets the generator's own "Error:1".

**Stand-in rules added** (each labelled in its file): as_superior
do_forcing_input/2 (INFERENCE; old open decision 3) and read/3 taking an
input before matching it; as_graphics batch commands draw_string,
draw_line; standard_popup_menu stays until deactivate/1 (temporary_menu
slot `stays`); with_icon's icon taken off when the program shows the
window; for this session only, symbolizer get_atom_token/3 as character
codes (HELD: IFS 37 macro.esp), get_atom/3, and enter_atom/3 of a list
with an open end.

### FGCS'88 demonstrations 9B and 3 (compared 2026-12-27, no new code)

- **LAX, folio 9B-2.** 会議、会合の直前、直後の面会は避ける。 is printed as 13
  morphemes. ICOTEXT's held dictionary has no 会合: LAX marks it 未登録語 and
  no phrase list comes. With 会議 in its place the cut is the printed one, 13 of
  13, and the categories agree one to one (the page's 助詞 are rnn and 副助
  here, 用言語幹 is 動詞語幹, 用言語尾 is 活用語尾). Pinned: test_fgcs88_9b2.
- **SAX, folio 9B-2: FINDING.** The page prints a tree; our stand-in finds no
  parse of that sentence. Left until TM-756 and TR-362 are read (owner).
- **CIL, folio 9B-2:** not reached, for want of the parse.
- **LAX trace, folio 3-2 (DUALS-III).** 人間がこの地球の上で…: the page's
  dictionary cuts inflections letter by letter (生・き・続・け・て・い・く); ICOTEXT's
  gives 生き, 続け・て, and み・に for the page's 恵み・に. Different dictionaries.
- **LTB shell, folio 3-2:** a window 汎用日本語処理系ＬＴＢ with two rows of
  five icons: LAX, SAX, LDB, CIL, GEN; DUALS III, PS, PLN, IN, OUT. ICOTEXT has no
  such screen, so nothing here to compare.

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

**Sentence generation: the finding of 2026-12-10, superseded** ("LAX and
SAX": with ict_gen92.esp's class kept, sentences are generated). After a drawing, draw_imi_kozo/5 calls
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

1. **The OURS grammar.** RECOMMENDED: (a) keep it, labelled as it is, and
   replace it if rdg_v23.dcg or rdg_v26_4 is ever found (it is one class);
   (b) make the analysis opt-in, the LAX stop the default again.
2. **再解析 from the dependency window** (HELD bug above). RECOMMENDED:
   (a) leave it as ICOT wrote it; (b) an opt-in route that keeps the
   sentence's morphemes from the generator.
3. **The sentence file's copyright lines** show as five menu lines in 文選択:
   the release's header, kept in ki_dat.esp's text. RECOMMENDED: (a) keep
   the file as held; (b) drop them, as the file ICOTEXT read in 1991 surely
   had none.

**Owner, 2026-12-27 (standing answer, "do recommended"):** (a) on all three:
as now, nothing to change.

Settled: LAX and SAX for ICOTEXT (owner 2026-12-26, "LAX and SAX" above;
parked from 2026-12-10), which ict_gen (held code, above),
do_forcing_input/2 (stood in).

## Option (b) examined (2026-12-10)

History: this pass counted the port of IFS 37 as a whole, with its
dictionary files. The 2026-12-26 route needs only its interpreters.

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
9. `icotext_9_bun`, 10. `icotext_10_dict`: 文入力, the dictionary accepted;
11. `icotext_11_sentence`: 私がパンを食べた。, its structure (Fig. 4.1's);
12. `icotext_12_output`: the generated sentence;
13. `icotext_13_list`, 14. `icotext_14_pick`, 15. `icotext_15_output2`:
    文選択, 彼がケーキを作った。 and its sentence;
16. `icotext_16_keitai`, 17. `icotext_17_kgraph`, 18. `icotext_18_klist`:
    the morpheme window, its graph and list;
19. `icotext_19_correct` to 22. `icotext_22_put`: を corrected;
23. `icotext_23_again`, 24. `icotext_24_output3`: 再解析;
25. `icotext_25_kakari`, 26. `icotext_26_kclose`: the dependency window;
27. `icotext_27_exit`: ki_2 and its windows gone. The icons stay: exit's
    kill_window kills only the main windows (HELD, ki_h3.esp:200-207).

Window titles in a label font showed kanji as boxes where the stand-in
draws the label in the default font. Since the font sweep (2026-12-12)
the default font's partner draws them (M+ j12r, OURS-SUBSTITUTE); the
label font the held code gives (ki_window.esp font_title_set:
set_label_font/2, kanji_16) still does not reach the Pmacs window's
label: an open item in psi/fonts/README.md "The font sweep".

## Injections

`tools/injections/icotext.json`, OBSERVED again 2026-12-26 against the
longer session (`python3 tools/inject_run.py tools/injections/icotext.json
--timeout 200`), all 13 caught. SES = test_messages, test_route,
test_semantic_samples, test_sentences_drawn, test_sentences_generated
together; TIMEOUT: the session waits for ever.

| injection | caught by |
|---|---|
| class_slot_is_not_instance | test_all_samples_draw, test_class_slot_is, SES |
| struct_arith_refused | test_all_samples_draw, test_compile, test_head_struct_arith, SES |
| font_name_no_default_type | test_font_name_without_type, SES |
| add_icon_missing | TIMEOUT test_icotext.py |
| popup_window_missing | SES |
| close_not_deactivate | test_close_takes_off, test_icon_reopens, SES |
| sorted_sequence_descending | test_sentences_generated, test_sorted_sequence |
| math_sin_sign | test_math |
| copy_missing | test_all_samples_draw, test_copy_and_clear, SES |
| filled_ellipse_missing | test_all_samples_draw, SES |
| icon_not_reopening | test_icon_reopens, SES |
| clear_unguarded | psi/test_gog_esp.py test_route (GOG's route times out; the guard keeps clear/1 off windows with text) |
| no_icon_shown | test_icon_reopens, SES |

`tools/injections/icotext_lax.json`, 2026-12-26: the LAX/SAX part and the
stand-in rules of "LAX and SAX", 24 injections, all caught; the observed
sets are in the file. 2026-12-28: seven more, from the LAX and SAX reports
(31). 2026-12-29: four more for the manual's tests ("The LTB 1.1 manual"
below), all caught. 2026-12-29, integration round 5: the two tables are
joined, 35 injections, all caught on the merged tree, each `expect` the
observed set. The cloud's `result_vector_unprinted` now plants against
the vector of p.341 that `test_parse_out_vector` pins, `{[sentence, [Root]], ..}`.

## The LTB 1.1 manual (2026-12-29)

TM-756, the LTB 1.1 operating manual (1989, disk-only), prints LAX's
dictionary language and SAX's user interface. The whole comparison, page by
page, is in `docs/simpos/ltb_lax_sax.md`. What changed:

- **Decided by the manual (RECONSTRUCTED-FROM-MANUAL / PRINTED):**
  - imf_dictionary's connection test: the left set's matrices are tried in
    order and the first that connects wins (PDF pp. 256-257). Its "123"
    example now runs: 4 readings in the plain form, 1 in the ordered form
    (`test_icotext_lax.py Manual`).
  - open/3: a name only, no directory (p. 252).
  - The sentence ends 文頭 and 文末 (p. 255, as trans.esp already had).
  - `same`'s three cases (p. 255).
- **Changed:** sax_starter's result vectors follow p. 341,
  `{tree, [Phrases, Relations], [], [0]}`. ICOTEXT reads only the second,
  so the session is unchanged.
- **Not decided:** laxinf (LAX prints no program interface), lax_sax's step
  and the grammar rdg_v26_4 stay INFERENCE / OURS. ICOTEXT's parse/4 is a
  later arity than the manual's parse/6 (version difference; the held
  caller is kept).
- **A difference of method:** SAX parses bottom-up and deterministically
  (pp. 351-353), while sax_starter searches with backtracking. Two owner
  questions are at the end of the doc.

