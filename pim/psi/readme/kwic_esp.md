# KWIC in ESP (IFS No.47), the eleventh census application

KWIC is the "yourei kensaku" (example sentence search) system, version 2.
It comes from `natural-lang/simpos/kwic-esp-002.tar.Z` (ICOT 1992, ICOT
Free Software). This page covers running it on kl0 with the SIMPOS
stand-ins. It follows CAL's pattern (`readme/cal_esp.md`): espc compiles the
held source, and the session is driven from the system menu along the
routes the held INSTALL and manual print.

- Driver: `psi/kwic_esp.py`
- Test: `psi/test_kwic_esp.py`
- Injections: `tools/injections/kwic_esp.json`
- Screens: `docs/simpos/screens/kwic_esp_1-24` (1-3 the start route, 4-13
  the sheet_exit route, 14-15 the editor route, 16-24 the search route)

The archive is read in memory only. Nothing from it is in git except short
fragments and counts.

## Verdict

**PARTIAL.** The top menu, INSTALL (4) dtc and INSTALL (5) dbm run to their
ends. The keyword sheet opens with its items, its command window opens, and
the sheet ends as kwman §2.2.1.2 says. A search runs to its result, and the
result prints (2026-12-27). INSTALL (5) runs through three OURS
built-ins (below), behind one flag, until F6 settles their opcodes. The
keyword editor (2026-12-26) opens and ends (editor route, below), and
since 2026-12-27 it builds a keyword, saves it and searches with it (search
route, below). Its results window shows and
scrolls them (kwod.tex).

- **start route** (`--route start`): system menu → KWIC (OURS place) → the
  top menu "KWIC system_6" → 終了.
  - The five items match kwman.tex §2.1.1 Fig. fiKwSysRoot (p.9).
  - The figure prints the title "KWIC system"; the held code appends the
    process number, `APPEND_PROCESS_NUMBER`.
  - 終了 ends the KWIC process (§2.1.2, p.10).
- **dtc** (INSTALL (4), HELD) runs in the SIMPOS shell:
  `alias dtc yourei_v2##dbDeclTableCompiler.` then
  `dtc +s { ltbroot:source>kwic>standard.decl.`
  - dtCompiler reads the declaration, designs the tags and generates the
    kyouki table.
  - It writes the class term `declaration_table` and catalogues it in
    db29s through the held Librarian copy.
  - It saves the table, prints `% making time = 00:00:00` and the shell
    returns to `$`.
  - RUNS-NO-ORACLE: nothing printed shows dtc's output.
- **dbm** (INSTALL (5), HELD) runs in the same shell:
  `alias dbm yourei_v2##dbD_Maker.` then
  `dbm overwrite +s &source ltbroot:source>kwic>*.cil &def_jukugo
  ltbroot:source>kwic>idiom.`
  - The source is the held subset: `5G.cil` (94,332 bytes of the 11 MB,
    21 sentences) and `db/idiom` (owner decision 2).
  - dbm prints `text_database maker`, the date, then reads 5G.cil.
  - It writes the manager file and the dictionary, and catalogues and saves
    dic1, dic, dic_SBB1 and dic_SBB.
  - It builds the feature index: 出現形 into dic_Findex1, 代表形 into
    dic_Findex2, then dic_Findex.
  - It builds the tag index into dic_Tindex1 and dic_Tindex, prints
    `% 0H 0M 0.0S`, and the shell returns to `$`.
  - All nine classes are catalogued in db29s.
  - RUNS-NO-ORACLE: nothing printed shows dbm's output.
- **sheet_exit route** (`--route sheet_exit`): dtc, dbm, then KWIC →
  キーワードシート (§2.2.1.1, kwiks.tex p.11) → コマンド →
  キーワード入力・検索を終了する (§2.2.1.2).
  - **RUNS-MATCHES the text.** The sheet window "KWIC keyword_sheet_10"
    shows 出典 (5G概要1, ALL CLEAR, 出典表示), the key# column (品詞 …
    その他, コマンド), #1, WILD CARD (off, +1, -1) and #2.
    - The text says `#数字` (fiKwInSheet ③) is the morpheme's order, and
      the sheet shows #1 and #2.
    - The text says `コマンド` is item ⑥, and the sheet shows it.
    - The figures themselves are `\vspace` blanks in the held TeX.  TM-1086
      PDF p.1 fig. 1 prints the sheet (PRINTED, read 2026-12-28): the same
      columns, rows and order as ours, `key#` to コマンド, `#1`, WILD CARD,
      `#2`, 指定なし. **RUNS-MATCHES the picture.**
  - The manual says a rectangle appears to be placed with the mouse. The
    stand-in places the window at its `manipulator` position without that
    step (OURS).
  - コマンド opens the keyword sheet command window (fiKwInSheetCom):
    abort, 形態素数増減, keyword manipulator, 再検索対象選択, 検索開始,
    CLOSE, キーワード入力・検索を終了する.
  - Choosing the last item ends the sheet's process. The window goes and
    the top menu stays, as §2.2.1.2 says.
  - The 2026-12-12 FINDING (キーワードエディタ shows no window, every
    process waiting) was the route's, not the program's: kwike.tex
    「起動する」 says the window's outline follows the mouse and "クリック
    すると" the editor appears. With the second click it does.
- **editor route** (`--route editor`, 2026-12-26): the sheet route, then
  キーワードエディタ, the placement click (OURS place: the item's own),
  then 編集を終了する.
  - The window "KWIC keyword_editor_11" shows the input pane titled
    英字入力モード, the コマンド menu (検索を行う, キーワードを保存する,
    編集を終了する, Close), the keyword list, its copy/delete menu and the
    キーワードマクロ pane with its definitions in kanji
    (docs/simpos/screens/kwic_esp_14_editor_place.png).
  - 編集を終了する ends the editor's process; the top menu stays
    (kwic_esp_15_editor_end.png). kwike.tex 「終了する」 says the same.
    **RUNS-NO-ORACLE**: kwike.tex's figures are blank, so only the
    item names are compared, and they are the text's.
  - What it needed (labels in the files):
    - library_utility get_packages/2 (INFERENCE, kwMan.esp:656-659's
      use: get_packages_with_wildcard "*");
    - with_two_labels (new, nature-only window mixin): top title set and
      drawn as the title, the bottom title kept but not drawn (OURS gap;
      owner decision 2026-12-27: drawn in a later window milestone).
      The window's `top_title(T)` and `top_label_font(F)` creation
      options (kwMan.esp:269) were not read then (an injection showed the
      route the same without them); they are since 2026-12-27, with
      `bottom_label_font(F)`, which the search route's windows name;
    - as_lasting_resource (new, nature as_resource, INFERENCE);
    - standard_editor is_word_processor_mode/1 (INFERENCE, USAGE
      inEditor1.esp:267-271; the editor's wp_mode slot);
    - set remove/2 (INTERPOLATED, the meaning INFERENCE; kwMan.esp:257-258);
    - kl0 models for as_esp_unparser set/get_unparsing_operator and
      as_esp_parser set/get_parsing_operator: kept per machine, not used
      by putt (OURS);
    - the unparser's putt reads `<xxxx>` tokens back as JIS codes
      (esp_reader.text_codes), so the macro pane shows kanji, not
      `<494a>` (OURS reading).

- **search route** (`--route search`, 2026-12-27): dtc, dbm, KWIC →
  キーワードエディタ and its placement click, then (kwike.tex, HELD):
  - the macro pane's 体言 is clicked, `+` typed, 格助詞 clicked: a noun or
    pronoun followed by a case particle, the manual's own kind of keyword
    (its example 5);
  - 「キーワードを保存する」 opens the window
    キーワードに名前を付けてください, which shows the keyword's internal form
    and asks 名前>; the name typed (`taigen`, OURS) is in the editor's
    keyword list afterwards (screens kwic_esp_16-20);
  - 「検索を行う」 runs the held search (dbSearch_F) over the dictionary dbm
    made to its end and starts the output process, whose title reads
    `KWIC output(1)…検索用例数:132/20文`: 132 matches in 20 sentences.
  - **RUNS-MATCHES the text, with an independent count.** Counted straight
    from the held `5G.cil`, a noun or pronoun with a case particle after it
    occurs 131 times in 20 sentences, and every sentence's count is the
    search's, but for one more in sentence 2: there the idiom dictionary's
    compound 第5世代コンピュータ, four words, is a noun as well
    (test_kwic_esp Search.test_found).
  - **The results window** (kwod.tex §スクロール操作, HELD; 2026-12-27;
    screens kwic_esp_20-24): each example is a heading (number, source,
    sentence) and its sentence with the matched words reversed in the middle,
    13 to a page at the size yourei.constant itself writes out,
    `display_window_size(1100,500)` (its `%` taken off, OURS: the user draws
    the window with the mouse); the scroll bars beside and below it, the
    centring column marked. `ctrl-N` goes one example down, `ctrl-V` a page,
    `ctrl-H` a page right; `C-x C-z`, 「Exit ?」, Yes end its process
    (the window stays drawn: a process's windows are not given back when it
    ends, as for CIL's editor).
    **RUNS-MATCHES the text**: on three pages every example's sentence number
    and reversed words are those counted from the held `5G.cil`, in its order
    (test_kwic_esp Search.test_results_window, test_scrolled).
  - with_cwi, with_mouse_scroll, standard_multi_select_menu and
    as_graphics draw_graph/2 are those made for KWIC's printing (print route,
    below), with the driver's cell sizes. Mended for this route: the driver's size in characters was also taken for dots, which cut away
    the scroll bars and arrows (`inside_dots`); `set_size(ch(..), ch(..))`
    counted another line height, which left an odd number of rows
    (`set_size_cells`).
  - Not run: the other commands of its menu (one sentence, details, settings;
    printing is the print route) and the mouse on the bars.
  - **The shade behind the headings** (amikake, 2026-12-28): PRINTED, TM-644
    PDF p.8 (folio 7) fig. 3.5, dots behind `用例8 出典:…/第23文` and no further. The held
    code sets the flag for just those cells (displays.esp:567-570); with_cwi draws it since. Which dots (one in eight, near the scan's measured density) is OURS.
    TM-1086 fig. 2 prints this window with the same rows and scroll bars.
  - What it needed, each labelled in place:
    - espc: vectors in a macro bank's bodies (v2_macro.mac:235-350 finds an
      element's place by its name at compile time), or_string_elements/5 as
      a loop, complement_string_elements/3 (blt 5b);
    - kl0: shift_left on words with bit 31 set, the bits past 31 lost
      (INFERENCE, searchMan.esp:232-240 counts a word's bits so). Both were
      refused before;
    - stand-ins: standard_editor's character codes and its click, basic_window's keys
      with the clicked form as their source, as_lasting_resource resign/1,
      with_two_labels' creation options, an output accessor on a named
      buffer;
    - in the driver: as_esp_parser gett/2, the resources a process holds.
      The search's coordinator and abort handler, locked/2, parent/2,
      login_user/2 and directory find/3 are the shared stand-ins' (made for
      the print route; this branch had its own in the driver, dropped at
      cloud/integrate-3).
  - Gap (OURS): the naming window's echo area is not drawn.

- **print route** (`--route print`, 5.5 min, 2026-12-27): the sheet as it
  opens (any two words together), 検索開始, 検索を行う, the result named
  `all`; the window `KWIC output(1)` shows 837 cases in the 21 held
  sentences. Then kwod.tex's steps: middle button, ウインドウ以外へ出力する,
  プリンタ出力. 53 pages come out ([`spooler.md`](spooler.md)): the keyword,
  the title and every case, matched words underlined. RUNS-NO-ORACLE: no
  printed listing is held.
  - The held code asks the coordinator for no button. The driver has the
    output window own the middle one (`own_middle/3`, OURS place), which the
    window manipulator would take.
  - `winMessage` and `srlH_marker` get the natures `as_graphics` and
    `with_bell` for the `background/2` and `beep/1` they send (INFERENCE
    that SIMPOS has both for every window).
  - The output window's inside is answered in characters (`OUTPUT_WINDOWS`),
    as dspScrollWindow uses it.
  - `shift_left/3` drops the bits past bit 31 (searchMan.esp:226-239 counts
    bits so; kl0 refused before).

## Compile

`python3 -I psi/kwic_esp.py compile` gives (OURS_BUILTINS on):

- 109 classes in 31 files, 2 of them defined twice (the later is kept, as
  the catalogue keeps it);
- 107 compiled, plus 5 OURS classes;
- 0 dropped and 0 failed. The one drop of round one was inEditor_Operator,
  fixed by quoting `<+` (below);
- 5 predicates refused (151 on 2026-12-12; 148, 118 and 112 as espc gained
  Kappa-II's, examds's and celplace's rows; 5 since the search route's
  macro banks, below). All 5 come from outDev's is_ControlCode/2, a
  `control#` macro.

With OURS_BUILTINS off, 5 are refused (14 before the census rows of
2026-12-31, whose pmi 65 call_apply compiles apply/2 in fncListIndex and
fncSort; 160 before that) and dbD_Maker compiles whole
(test_builtins_off): espc has new_atom/1 and value/2 since F6's tenth
milestone. Before it, 205 were refused, dbD_Maker's goal/5 among them.

The refusals are listed one per line by `compile`.

The census row below is espc's own reading of the archive. It does not use
the driver's rewrites, so this round leaves it unchanged.

**Census row** (`docs/apps_plan.md` §1 E5, `docs/esp_census.md`):

| row | dropped | refused | built-ins beyond |
|---|---|---|---|
| kwic_esp, before | 8 | 468 | 19 |
| kwic_esp, after | 1 | 205 | 10 |
| kwic_esp, after F6 tenth | 1 | 160 | 8 |

The espc changes moved two other rows:

| row | before | after |
|---|---|---|
| desq | refused 847, lacking 7/7/44 | refused 183, lacking 3/3/4 |
| cil | dropped 2 | dropped 1 |

The total refused went from 3306 to 2380 (2375 after the F6 ninth merge;
2201 after the F6 tenth, whose new_atom/1 also compiled 124 PAPYRUS
predicates and CAL's two).

## What changed, and where

### Shared changes (additions, each labelled in place)

- **`psi/espc.py`**, macro banks:
  - A bank's `:- inserta(c|i|l, (...))` and `insertz` clauses are now
    compiled into each class that names the bank (`inserted_clauses`). This
    is PRINTED, program-e.tex:7577-7626.
  - Before this, they were skipped as directives. The census counted the
    predicates they define as "built-ins lacking": member/2, SIZE_OF_LIST
    and others.
  - A trailing `;` before the closing parenthesis reads as a unary `;`
    (v2_macro.mac:451-454).
- **`psi/espc.py`, `shared_anonymous`**:
  - Before, a `_` passed to a macro variable that the expansion uses twice
    became two variables. Now it is one variable. The case is
    `'STANDARD_DEVICES'(_, In, Out, Msg)`, v2_tool.mac:25-29.
  - Only such bindings are renamed. Everything else compiles as before.
- **`asm/simpos_census/esplex.py`**:
  - Radix numbers `R'digits` are now read (PRINTED, program-e.tex:249-251).
  - `local` is added as an xfx operator at 1154. This is INFERENCE: the
    manual's operator row (program-e.tex:7830) is cut, and KWIC writes
    ``((class C has M local L))``.
  - The operator is added to OPS only. SYSTEM_TABLE is unchanged.
- **`psi/esp_reader.py`**:
  - A symbol-character atom now stops before a two-byte cell `<hhhh>`. So
    `#品詞` and `::品詞` read as the operator followed by the kanji atom
    (standard.decl:8-25).
  - Before, the cell's `<` and `>` were read as symbol characters. That was
    an artifact of the OURS cell form.
- **`psi/librarian_simpos.py`, `cells_as_chars`**: a class made from a term
  whose atoms are kanji is written with its characters, not cells, so espc
  can parse it. The case is the declaration table's `features([品詞, ...])`.
- **`psi/librarian_simpos.py`, `class_term_text`** (second round): a
  section word that reads as a prefix operator after `;` is written on a
  line of its own. dbD_Maker makes `... ; local Local` (dbDM.esp:1452);
  before, it stopped with "does not end with `end`".
- **`psi/standin/as_menu.esp`, `cell/4`** (second round): the font
  `#font_13`, the class object itself, is the default font, as
  as_graphics's font_arg/2 already takes it. The sheet's wildcard window
  passes it (inSheet1.esp:303).
- **`psi/windev.py`, the default font's missing glyphs** (second round, the
  owner's fonts rule): see Fonts below.
- **`psi/standin/shell_stream.esp`**: added get_parsing_operator/2,
  end_of_input/1, input_closed/1 and output_closed/1. They are used by
  dtCompiler get_declaration/4 (:186-200) and by `CLOSE_STANDARD_DEVICES`.

### Kept in the driver (OURS, as CAL did)

Each of these would have moved other apps' pins if made in a shared file.

- **winWithIcon's `display` slot.** A nature `kwic_icon_display_slot` is
  added through a source rewrite.
- **dtCompiler catalogue_DeclSource.** `:set_package(LibUtil, P),
  :catalogue(LibUtil, [S], Id)` is rewritten to
  `:catalogue(LibUtil, [use_package(P), S], Id)`.
  - The held Librarian copy takes the process's package
    (ds_bep.esp:3023-3040), and its set_package is commented out (:3151).
  - It does honour use_package (special_term :2808).
- **The package db29s** is made at install, empty. INSTALL makes no package
  except yourei_v2, and check_package/3 fails on an unknown one.
- **Models** (one line each in the source):
  - as_program parse_arguments/2 (kwic_arguments);
  - process standard_message/2;
  - time present/2, and the class `date` present/2;
  - hash_index stick_index_tap/2;
  - bitmap_display get_mouse/2;
  - symbolizer number, atom and float token methods;
  - as_menu_input read/2;
  - library get_class_id_in_package/6 on a `##` term naming a class not
    catalogued: it stops loudly, where the held code would fail silently
    and end KWIC.
  - (Round two's `##` conversion, the class_name/2 model and the
    check_info/3 wrapper went at F6's tenth milestone: kl0 questions 1-3
    below.)
- **The OURS built-ins** (owner decision 1, "do recommended"). Each call
  site in the held text is rewritten to a send to the OURS class
  `kwic_builtin`. There are 15 sites of new_atom/1, 1 of value/2 (dbDM.esp:575)
  and 5 of apply/2 (functions.esp). Each send is answered by a Python model.
  One flag, `OURS_BUILTINS`, turns all of this off.

  | built-in | meaning chosen | source |
  |---|---|---|
  | `new_atom(A)` | "Generate a new atom, and unify it with Atom." The model names it `kwic_new_atom_N` (OURS). | PRINTED: ESP Overview, overview-e.tex:2724-2725 ("KL0 Built-In Predicates" (1) Data handling, type 2); TR-044 App. A PDF p39 (folio A-2) A.3 `new_atom(^X)` |
  | `value(X, V)` | The value part of X's tagged word: an integer is itself, and an atom gives its interning number. Anything else is refused. | Signature PRINTED in TR-044 App. A PDF p39 A.2 `value(?X, ^Value)`. Meaning INFERENCE from held use: kappa2 KP_BFMOM.ESP:207-208; cal-esp deb2.12 kernel.esp:392. The ESP manual does not describe it. |
  | `apply(Code, Args)` | Calls the local predicate that Code names, with the elements of the Args vector. Code is `kwic_code(Class, Name, Arity)`, which `get_a_code/7` gives for Kind `l` (OURS). | PRINTED: TR-044 App. A PDF p42 (folio A-5) A.11 Program Control, `apply(Definition, Arguments)` |

  apply/2 goes beyond the owner's two named built-ins. The route reached it
  in fncSort, where dbm sorts the syutten table (dbDM.esp:399-400).
- **dbD_Maker's catalogue** (dbDM.esp:1139) is rewritten as dtCompiler's
  is, `[use_package(DicPackage) | DicSource]`. Without it the dictionary
  classes land in the process's package, and the sheet finds no
  db29s##dic.
- **inEditor1.esp**: the operator atom `<+` is quoted, because the shared
  esplex splits it into `<` and `+`. The class also gets an OURS nature
  `kwic_op_table_slot` whose `op_table` answers clear/1 by doing nothing
  (INFERENCE: the real clear emptied the pool's table).
- **The logical name `DBS:`** (yourei.constant
  `database_dictionary_file_path("DBS:DB29S>DB_FILE")`) is defined at
  install, together with its directory. INSTALL defines no such name.
- **db/idiom's 12 tabs** were placed as spaces (`layout_tabs`) until the
  window clean-up milestone (2026-12-13): the file now goes in with its
  tabs, and kl0 reads them as layout (F6-20, kl0 question 5).
- **Classes and models for this session only.** Each of these is kept in
  the driver because a new stand-in class moves test_csp.
  - `date` now/2 and get_string/2 (DD-Mon-YY).
  - `two_three_tree` get_at/4, add_at/5, put_at/5 and get_contents/3. The
    OURS representation is a sorted `[{Key, Object}, ...]`, and the argument
    order is HELD USAGE. TM-146 PDF p40 describes the class.
  - `table_file` make_only/4, open, close, read, write, read_data,
    write_data, move, number and get_data (TR-059 PDF p16 "(2) Table File";
    TR-055 PDF p16).
  - `as_esp_unparser` quote_atom/1, unquote_atom/1 and putt/2.
  - `library_utility` delete/2 (librarian.md row delete/2).
  - `directory` make/3 (TR-524 PDF p36 Table 3) and
    retrieve_with_wildcard/3.
  - `standard_temporary_scrolling_menu`, drawn as standard_temporary_menu
    is, without scrolling (INFERENCE). Since 2026-12-26 a shared stand-in
    (`standin/standard_temporary_scrolling_menu.esp`, the same nature
    list), which EUODHILOS's sheet of thought needs too; no longer in the
    driver.
  - `as_inferior` set_mode/2. Only `exposed` is modelled, by running the
    window's expose/1 (INFERENCE; HELD USAGE always passes `exposed`).
  - Reading a KWIC file with no operator pool uses the system operators
    (INFERENCE; kl0 question 6), and each file's terms are cached
    (`kwic_input_terms`, the remainder of round two's qualified_terms).
- **INSTALL (6)** names `keyword_macro.def`, but the code opens
  `keyMacro.def` (sysInfo.esp:57). The held code's name is used.

## kl0 / reader questions

Questions 1-4 were taken up by F6's tenth milestone (docs/pu_fast_plan.md
F6-13..F6-15; ref/psi3/README.md "KWIC's kl0 questions"). Questions 5
and 6 came with round two and were taken up by F6's eleventh milestone
(F6-20, F6-19); question 7 is open. The window clean-up milestone
(2026-12-13) removed the driver's layout_tabs and kwic_input_terms'
no-pool branch: the routes now take kl0's own readings (a read with no
pool goes to kl0's input_terms), and every KWIC route runs as before
(test_kwic_esp 15 of 15).

1. **`##` read as a term**: done (F6-13). `psi/esp_reader.py` gives
   `'##'(P, C)` for `P##C` everywhere (QUALIFIED_TERM), and kl0's class
   lookups take the term or the atom. The driver's conversion is gone.
2. **check_info/3 and get_class_id_in_package/6 on a `##` term**: done
   (F6-13). The driver's wrappers are gone, except the loud
   not-catalogued stop.
3. **class_name/2 for a class outside simpos**: done (F6-14). kl0 gives the
   bare name for every package. The driver's model is gone.
4. **new_atom/1, value/2 and apply/2.** espc now has new_atom/1 (blt 18, the
   existing INFERENCE row) and value/2 (blt 12, VALUE?; opcode and
   operands KNOWN-PLAINTEXT on held kappa##term_code str8_to_str16/1;
   meaning not laid at F6-15; since F6-21, F6 eleventh milestone, kl0
   gives an integer itself and an atom its number, an address refused,
   INFERENCE). With
   `OURS_BUILTINS` off, dbD_Maker therefore compiles whole (160 refused,
   was 205; test_builtins_off), but dbm would stop at the first value/2.
   apply/2 is not taken up. The OURS built-ins stay (owner decision 1).
   Run against F6-21 (window clean-up milestone, 2026-12-13): with
   OURS_BUILTINS off the sheet_exit route stops at compile,
   `yourei_v2##fncSort:quick/4 ... refused (calls a refused local:
   quick/4)`, the built-in apply/2 (no witnessed opcode), reached from
   dbD_Maker via dbDM_jukugo_search and dbSearch_TaglessSearch; value/2
   is past compile. The held uses this page cites (KP_BFMOM.ESP:207-208,
   kernel.esp:392) are the next witnesses to read for that.
5. **A tab in a file.** `simpos_fs.text_of` renders 0x0009 as the cell
   `<0009>`, so the reader stopped at it. Done (F6-20): kl0.file_text
   gives the reader a tab as layout, the code 9 kept inside a string.
   `layout_tabs` is gone (window clean-up milestone).
6. **Reading with no operator pool.** kl0's input_terms with no pool reads
   with no operators at all, so 5G.cil's `{.../...}` did not read. Done
   (F6-19): a file that does not read that way is read with the system
   operators before it is refused.
7. **The esplex `<+` split.** The shared lexer reads `<+` as two tokens.
   DEC-10 Prolog reads a run of symbol characters as one atom. This is a
   census lexer question; the fix moves other census rows.

## Open decisions

1. **value/2's meaning** rests on INFERENCE. The owner's premise, "the ESP
   manual's description", does not hold, because the manual has none.
   TR-044 prints only the signature. Recommendation: keep the
   integers-and-atoms model; anything else is refused loudly.
2. **The extensions beyond the owner's two sites**: apply/2, and the
   two_three_tree, table_file and as_esp_unparser models. Recommendation:
   keep them in the driver, labelled, until the SIMPOS sources are held.
3. **op_table clear/1 as a no-op.** It keeps ESP's operators in KWIC's
   pool. Recommendation: keep it until the esp_operator_pool body is known.
4. **Menu fonts.** The temporary_menu stand-in draws every menu in the
   default font, whatever font is given. The sheet's command window names
   kanji_16, and its kanji are drawn scaled to 11 x 14 rather than at 16
   dots.
   - Recommendation: a separate milestone that makes the menu stand-ins
     draw with the given font, re-pinning MENDELS, disc and KNOV.
5. **The keyword editor FINDING: closed 2026-12-26** (the placement
   click); 検索を行う and キーワードを保存する (kwike.tex) run since
   2026-12-27, and the results window shows and scrolls. Next: its menu's
   other commands, then the top menu's 検索結果出力 (choosing and combining
   results).
6. **The scaled-glyph fallback for every app.** It is on only for KWIC's
   device (`windev.Device.fallback`). Turned on everywhere, it removes the
   boxes of CAL, GOG, fuzclust and kl1graph too, and moves their pins.
   Recommendation: a milestone of its own that turns it on for all apps,
   re-renders their screens and re-pins them.

## Fonts

The two boxes of round one are gone (owner rule 2026-12-12; the source and
labels are in `psi/fonts/README.md` "The default font's missing glyphs,
scaled"). The driver turns the scaled-glyph fallback on for its own device
(Open decision 6).

- dtc's banner `“yourei kensaku"`: the `“` (0x2148) is now drawn. dtc's
  screen dots went from 131461 to 131420.
- The band's label `ウインドウを作成中です` (12 boxes in round one's
  kwic_esp_7_sheet.png at cb2a017a): each kana and kanji is now drawn
  (test_kanji_font test_default_font_fallback draws ウ, 0x2526).
  - This round's route goes past that moment, so no screen shows the
    label.
- The command window's kanji are drawn the same way, scaled, not as boxes
  (Open decision 4).

## Injections, OBSERVED 2026-12-12 (second round)

All 15 were caught as documented (`tools/inject_run.py
tools/injections/kwic_esp.json`). Round one's dic_missing_silent was dropped,
because db29s##dic is now catalogued and that path runs on no route.

| injection | failed tests |
|---|---|
| bank_inserts_dropped | test_builtins_off, test_compile, test_dbm, test_dtc, test_inserted_locals, test_sheet, test_start_route |
| anonymous_not_shared | test_dbm, test_dtc, test_shared_anonymous, test_sheet |
| term_class_cells_kept | test_dbm, test_dtc, test_sheet |
| set_package_rewrite_off | test_dbm, test_dtc, test_sheet |
| decl_package_not_made | test_dbm, test_dtc, test_sheet |
| time_present_missing | test_dbm, test_dtc, test_sheet |
| options_dropped | test_dbm, test_dtc, test_sheet |
| ours_builtins_off | test_compile, test_dbm, test_sheet |
| idiom_tabs_placed | test_idiom_tabs_kept |
| dic_package_rewrite_off | test_dbm, test_sheet |
| prefix_section_word_off | test_dbm, test_prefix_section_word, test_sheet |
| ttt_reverse_order | test_two_three_tree |
| font_13_clause_off | test_sheet |
| set_mode_model_off | test_sheet |
| kwic_font_fallback_off | not caught since the window clean-up milestone (2026-12-13) |
| font_option_dropped | not caught (test_kwic_esp, test_fuzclust): the font(F) path is unproven on the routes |

Third round, OBSERVED 2026-12-26 (the editor route), all 9 caught, each
failing test_editor alone: editor_place_click_dropped,
get_packages_missing, bottom_title_missing, unparsing_operator_missing,
parsing_operator_missing, lasting_resource_no_assign,
is_word_processor_mode_missing, set_remove_missing,
unparser_tokens_not_decoded. A tenth, top_title_option_ignored, was not
caught; the option code it removed was taken out (above). An eleventh,
pmacs_label_font_not_kept, fails test_editor: the input pane's label
英字入力モード is drawn in the kanji_16 its held creation names
(inEditor1.esp:151 label_font(Font), windows.esp:85), not the default
font's partner, since the pmacs_window stand-in keeps the label_font
option and passes it to its inferior form (INFERENCE; found by the full
suite's font sweep).

Fifth round, OBSERVED 2026-12-27 (the results window), 5 new, all caught:
results_size_not_given, results_rows_other_cells, results_dots_in_cells,
cwi_reverse_not_drawn, key_source_pmacs_only. The fourth round's search
ones were re-run with them: each now fails the results tests too.

Fourth round, OBSERVED 2026-12-27 (the search route), all 13 new ones
caught, the failed sets in the JSON's `expect`: macro_vector_term_off,
macro_argument_not_valued (test_macro_bank_vectors: a name a bank has not
ends the search, not the step limit), or_string_elements_ands,
shift_left_bits_kept (these two make the search wrong or stop it:
test_found), search_plus_dropped, search_save_dropped, search_one_click,
search_coordinator_missing, locked_missing, parser_gett_missing,
key_source_not_kept, character_code_not_inserted, lasting_resign_as_resource.
The older table was re-run on the merged tree: whatever stops the sheet
route now fails test_editor too; lasting_resource_no_assign plants an empty
mixin, as_inferior having an assign/1 of its own now; and font_13_clause_off is not caught any
more, since cbcdss's font_13 class (2026-12-27) gives the same font without
as_menu's clause.
