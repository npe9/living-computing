# What the 73 new TR/TM reports change (2026-12-28)

The 73 ICOT reports of `docs/acquisition_ask_list.md` §6 (in `nonlocal/lit/trtm/`), read on the page image: none has a
text layer. Pages are the PDF's, with the printed folio when it differs. Labels as in `tools/agent_rules.md`.
"Read" lists the pages opened. A report read in part says so; nothing is claimed for the pages not opened.

## In short

**Wrong before, corrected now (each with a test that cites the page):**

| Model | What the report showed | Report |
|---|---|---|
| system tracer | not the debugger's box model: it traces head unifications | TM-078 pp.46-47 |
| GRAPE `fuzzy/4` | the last level is the 1.0 cut; the first object is at the left | TR-795 pp.10, 13 |
| EUODHILOS top level | its menus, windows and exit, from its user manual | TR-886 |
| Edips | the target after a deletion, deletion to the left, typing | TM-090 pp.52-53 |
| kana-kanji conversion | the kinds, PF0 and PF1, learning | TM-090 pp.72-73 |
| `sax_starter` | the form of SAX's result | TM-756 p.341 |
| LAX dictionary object | failed for a character no class covers (found by running the printed example) | TM-755 pp.19, 21 |
| CIL driver | a goal that sends a method stopped (found by running the printed examples) | TM-756 pp.115-120 |
| KWIC results window | the shade behind the headings | TM-644 p.8 |

**No oracle before, matched against print now:** TXTSTRCT's whole analysis (TR-806 p.24), LAX on ICOT's sample dictionary (TM-755),
51 CIL goals (TM-756), when a `bind_hook` goal runs (TM-756 pp.57, 120), GOG's ladders and captures (TR-720), GRAPE's merge and
AHP weights (TM-860, TM-997), EUODHILOS's sessions (TR-886, TR-748), KWIC's keyword sheet (TM-1086), DISC's example (TM-657),
APRICOT/0's examples (TM-676, a system not run before).

**Settled:** the five 1984 SIMPOS papers are in TM-078. TR-501 and TM-657 describe DISC; TR-806, TM-1099, 1162 and 1198 describe TXTSTRCT.
TR-796 is not `ldlib`'s manual. TM-434 and TM-1163 are ICOTEXT's authors' papers.

## 1. LAX, SAX, LTB (ICOTEXT)

### TR-362 論理型形態素解析LAX (1988)
Read: all (PDF pp.1-11).
- PDF pp.3-5: the connection rule (a morpheme's one left feature must be in the set of right features before it), the entry form
  with `&&` and `$$`, the trie. The held IFS 37 interpreters work so. Confirms `psi/icotext_lax.py`'s dictionary tables.
- PDF pp.7-8: an unregistered character passes on as one 未登録語 joined to what came before. Confirms `test_unregistered_word`.
- PDF pp.9-10, appendix 1: 30 sentences with their phrases and morphemes. Eight were tried on the held source.lax: 13, 14 and 17 have
  all their words and give the printed phrases; the other five meet words it lacks. New test `test_printed_segmentation`.
- Appendix 2's reading counts are the 1988 dictionary's (500 stems), not source.lax's. Not compared.

### TM-755 LTB機能説明資料 (1989)
Read: PDF pp.1-6, 13-24.
- PDF p.21: a complete sample dictionary. PDF p.19, screen 2: LAX's pretty printer on くるまではとこをはこぶかね。
  Run on the held interpreter: **every word and link of the screen comes out.** Tests `PrintedDictionary`.
- That run found a defect in our `laxsys##imf_dictionary` gets/4 (it failed when no class covers a character) and one in the
  translator (entries with no `$$` part refused). Both fixed.
- PDF pp.18-19: 食べていく。 has two readings, one word or 食べて and いく; ours has both (`test_printed_ambiguity`).
- PDF pp.23-24: SAX is a left-corner, bottom-up parser of DCG with delayed goals and scores.

### TM-756 LTB操作説明書 (1989, 469 pages; six volumes)
Read: PDF pp.1-6, 54-57, 115-120, 143-149, 222-223, 228-229, 253-258, 287-288, 302-303, 340-345, 351, 353, 356-359, and
pp.54-141 and 286-359 as contact sheets only. Not read: the master dictionary and sentence generation volumes.
Volumes: overview p.5, master dictionary p.6, CIL p.44, LAX p.142, SAX p.285, generation p.365.
- PDF p.255 (LAX folio 109): `same` has three uses. Our INFERENCE is right; now PRINTED, with a test.
- PDF p.254 (folio 108): `end` is the built-in table; PDF p.256 (110): one common feature exactly. Held code does both.
- PDF p.257 (folio 111): a word's meaning is `[lex_word([Data])]`, more than one when ambiguous. That is the form
  `sax##lax_sax` conv/3 takes; its input label rises from HELD-only to HELD and PRINTED.
- PDF pp.340-341 (SAX folios 50-51): `sax_starter` parse/6, parse/7, parse_no_eval/6 and the four-part result. **Contradicts** our result
  vector `{sentence, .., [], N}`: fixed. ICOTEXT's parse/4 is not in this version of SAX.
- PDF p.357 (folio 67): a tree's score is the sum of its subtrees' when no rule is written.
- `lax##laxinf` (get_lex_obj, get_sem_obj) is not in the pages read; still INFERENCE.
- The CIL volume: section 3.

### TR-200 SAX (1986), TR-367 and TM-556 (SAX's debugger, SAX in LTB)
Read: TR-200 PDF pp.4-5, TR-367 pp.4-5, TM-556 all.
- The translation of a DCG rule into identifiers (id1, id2 ...) and the two kinds of predicate, in enough detail to
  rebuild SAX. Our `sax_starter` is a different search (OURS), as its header says. Rebuilding SAX does not help ICOTEXT until a DCG
  over ICOTEXT's features is found (Owner question 1).
- TM-556 PDF p.1: LAX's result is passed on with its ambiguities folded together. Agrees with the held LAX.

### TR-521 LTB, a program library (1990); TM-557 LTB's sentence generator
Read: TR-521 PDF pp.2-3; TM-557 all. Module lists and screens of tools we do not hold. Nothing here bears on our code: ICOTEXT's
generator is its own held `ict_gen92.esp`.

### TM-434 規格化日本文作成支援 (1988); TM-1163 付属語の意味表現 (1992)
Read: all of both. **These are ICOTEXT's authors' (Sharp) papers on ICOTEXT**, which our notes had not identified.
- TM-434 PDF p.1, 3.2: each modifier goes to the nearest word it can modify; the user then corrects it. The stand-in's
  order (nearest first) was OURS; now PRINTED, with `test_printed_nearest_first`.
- TM-1163 PDF p.3: semantic graphs of four sentences. Figs. 3.1 and 3.2 match ours but for a node X (no frame for 中止する in source.lax);
  figs. 3.3 and 3.4 do not get past LAX with the held dictionary. `test_printed_semantic_graphs`.

### TM-944 主題と焦点 (topic and focus in generation)
Read: PDF pp.1-4. A theory of what an answer may leave out. No program form; nothing here bears on our code.

## 2. KWIC

### TM-433 (1988), TM-644 (1989), TM-1086 (1991)
Read: TM-433 and TM-1086 all; TM-644 PDF pp.3-9.
- TM-1086 PDF p.1 fig. 1 prints the keyword sheet: `key#`, 品詞 … その他, コマンド, then `#1`, WILD CARD (off, a rule, +1, -1),
  `#2` …, 指定なし. The held manual's figure is blank, so until now only its text was compared. Our screen
  (`kwic_esp_11_sheet.png`) has the same columns, rows and order: **RUNS-MATCHES the picture.**
- Its fig. 2 is the results window: 用例N, 出典, the sentence number, the matched words reversed, the scroll bars below and at the right. Ours is the same.
- TM-644 PDF p.8 (folio 7) fig. 3.5 shows **the shade (amikake) behind each heading**. `with_cwi.esp` and `kwic_esp.md` said no source shows it.
  **Fixed**: drawn now, over the heading's own cells and no further, as printed. Which dots is OURS (one in eight, near the density measured on the scan).
- TM-1086: 15 sources, about 4,000 sentences, and eight features.
- The review's FINDING (the keyword editor shows no window) had been solved on 2026-12-26.

## 3. CIL

### TM-756's CIL volume (CIL 3.6)
Read: PDF pp.54-57, 115-120. The held CIL is version 4.0.
- PDF pp.55-57 and 115-120 print about fifty goals with their answers. 51 were typed at the held CIL: **49 answer as printed**;
  subpat's and frontier's lists have the printed elements in another order (4.0 against 3.6). New route `manual`, `test_cil.py` Manual.
- PDF p.57 (folio 5) gives PSI's `bind_hook`: the goal runs as a subgoal of the unification, at once if the variable has a value, and two hooked
  variables made one keep both hooks. PDF p.120 (folio 68): `1ok2` for freeze, `12ok` for when. Our kl0 does this. When a hook
  runs goes from OURS, and the joined hooks from INFERENCE, to PRINTED (`kl0.py` hook_bound, wake_hooks).
- **Fixed:** a goal that sends a method (print/1) stopped. The held method_call/3 was refused by espc, and its head under
  ` `` ` misread (`cil.py` REWRITES). `cil.md` has the details.

### TM-534 CIL's debugging environment (1988)
Read: PDF pp.3-4. PDF p.3 prints the four boxes, their gates and the trace of `a(X)`. It is the listing `test_cil.py` Trace already
matches from the held tracer.tex. Confirms it.

### TM-568 partially specified terms; TM-157, TM-241 grammars in CIL
Read: TM-568 PDF pp.2-4, TM-157 pp.2-4; TM-241 not read. Theory and grammar styles. Nothing seen that bears on our code.

## 4. Text structure: which report is which program

The literature review left open which reports describe DISC and which TXTSTRCT. Settled: the README of each archive describes the
rules of its papers.

### TR-806, TM-1099, TM-1162, TM-1198 (Oki): TXTSTRCT
Read: TR-806 PDF pp.2-4, 18-19, 24-25; TM-1099, 1162, 1198 PDF pp.2-3 each.
- TR-806 PDF p.24 (folio 23) Figure 8 is the program's result for **the example the archive holds** (1002_2, the editorial of 1987-10-02).
  Our run of the held rules gives the same 31 groups with the same numbers and members, the same 25 arcs, the 13 main
  sentences and the four parts. **RUNS-NO-ORACLE becomes RUNS-MATCHES (PRINTED)**: `test_txtstrct.py` PrintedStructure, `txtstrct.md`.

### TR-501, TM-657 (Toshiba): DISC
Read: TR-501 PDF pp.3-10, 12-13; TM-657 PDF pp.2-3, 8-10.
- TM-657 PDF p.9: five paragraphs, 14 combinations, one answer. The held generator gives the 14, and the printed tree is among the best
  scored of those the paper's topic rule allows. `test_printed_example`.
- TR-501 PDF p.9: rules on topic, sentence end and sentence type add points. The held `rule.esp` has only the table of relations.
  Supports `disc.md`'s INFERENCE that the demonstrations used rules that were not released. `segrule.tbl` is in neither paper.

## 5. GOG and GRAPE

### TR-720 The Specifications of GO Generation (1991, 84 pages, English)
Read: PDF pp.1-84 as reduced sheets; pp.31-33, 37-38, 41-42, 49-50, 70-71, 82-84 in full size.
- Yes, it is the English version of TR-719 (same chapters, same data-structure tables where compared).
- PDF p.33 (folio 32), Fig. 5.12 and Dia. 5.14: four ladder problems, 30, 12, 28 and 66 moves. **The held SHICHO.ESP gives the same four
  numbers and captures all four.** PDF p.38 (folio 37), Fig. 5.15 and Dia. 5.17: captures 1-3, 5, 9 and 15 moves: **the same**.
  New `psi/test_gog_search.py`.
- Capture 4: printed 39 moves; here captured in 189-215 by place and depth limit. Not pinned (the place on the board is not printed;
  the release is later).
- PDF pp.41-42, connection search: 19, 143, 6, 12 printed; here 3, 210, 6, 4. Not pinned. The report says this search is not used.
- PDF pp.49-50, multi-target capture: FINDING, the held MCAPTURE.ESP asks SHICHO.ESP for a list of two and gets three, so it
  always fails (all three printed problems do). A held defect, left.
- PDF pp.70-71, Appendix A: the potential patterns are the **parallel** archive's (IFS 53) own POT_P_D.ESP, all 15 (five by test, ten by
  eye). The sequential archive (IFS 52) has later values, "Modified by Sei".
- PDF pp.82-84, Appendix D: the parameters. Both archives differ in the capture limit (100, printed 200), family and interior
  boundary (1, printed 7) and the dame points.
- Changed: `psi/readme/gog_esp.md` "The printed problems", `gog_kl1.md`. Label: GOG's local searches RUNS-MATCHES (was no oracle).

### TR-719 碁世代の仕様 (1991, 95 pages, Japanese)
Read: PDF pp.1-10 as reduced sheets. The rest not read, since TR-720 is its translation.

### TR-837 囲碁システム「碁世代」 (1993, 149 pages)
Read: PDF pp.1-6, 43-60, 97-114, 119-121, 135-137, mostly as reduced sheets; pp.55-56 in full size.
- PDF p.55 (folio 50), Tables 3.4-2 and 3.4-3 (eye shapes): the held SHIKATSU.ESP:1020-1036 has the same values (read, not run).
- PDF p.103 (folio 98): the parallel version is based on the sequential one of fiscal 1990. Agrees with the finding above.
- PDF p.109 (folio 104): PE 1 runs the managers, the others the workers. So the limit in `gog_kl1.md` (no answer on one PE) is the design.
- PDF pp.119-137: complete game records (Goliath, Nemesis, Handtalk, Many Faces of Go and others). **Not run**: see "Not done".

### TR-717, TR-718, TR-669, TR-545, TM-618 (GOG papers)
Read: TR-717, TR-718, TR-669 whole; TR-545 PDF pp.1-24; TM-618 pp.1-6 only; all as reduced sheets.
- TR-718 PDF pp.5-7: "flying corps", 16 PEs, speedups 5.1 to 7.5. No time here is comparable with ours. Nothing to change.
- TR-545 PDF p.23 (folio 22), Fig. 24: a position with candidate scores, of the 1988 version. Not run.
- TM-618 is the Japanese text of TR-545 as far as compared. Nothing more bears on our code.

### TM-860 GRAPE における仮説構造化 (1990)
Read: all 11 pages.
- PDF p.10 (folio 9), Appendix A: a similarity matrix of size n has at most n values; of a_ij, a_jk, a_ki the two smallest are equal.
- PDF p.11 (folio 10), Appendix B: the merge algorithm. The held matrix.tree gives the same result as the printed steps on 40
  random pairs, and the theorems hold on it. Our max-min closure leaves its result unchanged.

### TR-795 GRAPE (1992, English)
Read: PDF pp.4-18.
- PDF p.10 (folio 9), Fig. 1: a matrix and its tree. **It contradicted our `fuzzy/4`**: the last level is the
  1.0 cut, not the objects one by one, so equivalent objects stay together. Fixed.
- PDF p.13 (folio 12), Fig. 4, a screen: the first object is the tree's leftmost. **Ours was mirrored.** Fixed; the held tree code on our
  `fuzzy/4` now gives the figure's order, fork levels and level marks.
- Figs. 1 and 4 settle open decision 9 (keep the 0.0 level).
- New `psi/test_grape_printed.py`. Labels: `fuzzy/4`'s levels and order INTERPOLATED -> PRINTED; output RUNS-MATCHES.

### TM-997 GRAPE (1991)
Read: PDF pp.1-22 as reduced sheets; pp.3-4 and 19-21 in full size.
- PDF p.20 (folio 19), Fig. 13: weights 0.527, 0.139, 0.332 and consistency 0.026. PDF p.19 (folio 18), Fig. 12: Harker's
  completion, 0.85 and 1.16, weights 0.109, 0.763, 0.127. **The held matrix.comp gives all of them.**
- PDF pp.19-21: the last item of the tree windows' menus is the GRAPE mark. Ours drew `{`. The held grape_16 font
  has the mark at 0x237b. Fixed.
- PDF p.4 (folio 3): arithmetic mean for similarities, geometric for AHP. The held code does both.

### TR-640, TM-820, 934, 935, 982, 983, 1040, 1135, 1136 (GRAPE papers)
Read as reduced sheets: TR-640 PDF pp.1-12, TM-820, 934, 935, 982, 983 whole, TM-1040 pp.1-5, TM-1135 pp.1-5, TM-1136 pp.1-6.
- The same system, screens and flow as TR-795 and TM-997. Nothing contradicts our phases.
- TM-982: the planning part of GRAPE, in KL1. Not in the archive we hold.

### GOG and GRAPE: not done
- No printed game was replayed and no candidate score compared. The games were played by several versions on unknown settings.
- GOG's searches in the parallel archive (KL1) were not run on the printed problems.

## 6. EUODHILOS, COGITO, PAPYRUS

"folio" is the printed page number; PDF pages are counted from the cover.

### TR-886 A Beginner's Guide to EUODHILOS (1994)
- Read: all 73 pages (folio = PDF page - 2).
- It is the user manual that `psi/readme/euod.md` said was not held. Its menus of the held classes are the
  held program's, item for item.
- Corrected in `psi/euod_esp/`: the LOGIC menu, the menu of a logic (information, activate, rename, copy,
  delete, all wired; copy's ITEMS TO BE COPIED), the functions menu, the windows INPUT and WHICH?, one proof
  editor for PROOF / THEOREM / DERIVED_RULE, every window of a logic gone at its exit (Figures 2-5, 34, 39, 40).
- Corrected in the stand-ins: margins given are answered; the option label_position; line markers
  underline; a redrawn pop-up stays where it is; an item's status after a click; a class object written by
  putt/2; and four per-session switches (putl/2 begins a line, menus centred or with room, the middle button to a
  pane, margins kept).
- Oracles run: section 2 whole (the proof of A=>(A=>B)=>(A=>B), the theorem, the logic copied), Figure 45's test
  window, section 9's Figures 63-77. The proofs and the drawn text equal the figures.
- Label: euod RUNS-MATCHES on its manual's sessions; the top level RECONSTRUCTED-FROM-MANUAL (TR-886).
- Not driven: quantifiers and side conditions, a derived rule used in a proof, PROVER beyond its menu, the
  keyboard's `assign`, the pattern editor.

### TM-1156 Improved syntax rules and the parser of EUODHILOS (1992)
- Read: both pages.
- Confirms that the held generator (BUP/bup.esp) is this 1992 revision: `:left`, priorities kept in the constructor
  definition, the "priority lowering clause" (put_last_methods1/2).
- Fig. 2 names a binding operator by its nonterminal, `bind_op`. Used in the route `types`.

### TM-673 EUODHILOS: functions and implementation
- Read: PDF pp.4-26. Folio = PDF page.
- Fig. 9 (p.26) prints the last lines of the ~~(p v ~p) proof, each `(def {})`: the route `types` gives them.
- Fig. 2 (p.23), the software keyboard: ours has its layout; the keypad's boxes were replaced by its characters.
- Fig. 7 (p.24), the formula editor: the held one runs and draws a tree of the same form (another formula).
- Page 15: `*` marks a step whose assumption is not discharged; run (TR-886 Figure 68).

### TR-416 Syntax description and parser generation (1988)
- Read: PDF pp.1-11 of 14.
- The first design (`yfx, 100` and so on), not the held one. Nothing to change.

### TR-748 Proving on the sheet of thought (1992)
- Read: PDF pp.4-6, 10-12, 16-27.
- Section 4 run whole as the route `types`: Martin-Lof's type theory, Figures 3-9, then TM-673's last steps.
- FINDING: Fig. 3 gives the operator lambda by its sign; with that the held generator fails here. TM-1156 and TR-642
  give the nonterminal, which works.
- FINDING: the held unparser leaves out the brackets where => groups to the left; Fig. 9 prints them.

### TR-642 Logics defined in EUODHILOS (1991)
- Read: PDF pp.7-12, 16-18, 22-24, 31-33 of 48.
- Eight or so more logics with syntax, rules and small screens (NK and the halting problem, Hoare, dynamic, general
  logic). Its functions menu (Fig. 1) has no PROVER: TR-886's is the later one.
- Not run: ready-made oracles for quantifiers and side conditions (folios 5-7).

### TM-751 COGITO (1989)
- Read: PDF pp.4-40.
- Rules 1-7 with weights, and Table 5's values for one article. The article is the held sample CRAY (names blanked).
- The held code scores another way (`evaltest.v32`), so Table 5 is not an oracle for it.
- What it led to: CRAY.mea and COMPUTER.mea hold a saved analysis with its values. `:eval` run here gives all 20
  and 23 of them. Label: the importance evaluation RUNS-MATCHES (HELD values).
- The analysis stays without an oracle: run on CRAY it gives 35 links, the file has 26, 3 the same; the relation
  names differ too, so the file comes from an older version (INFERENCE).

### TM-415, TM-428, TM-429, TM-637 COGITO (1987-88)
- Read: all pages (8, 3, 2, 1).
- TM-428 has another rule set (Fig. 4) and TM-637 a third; TM-429 shows the 1988 interface (a table editor), not the
  held you_edit.v32's. gen_menu_win is in none of them: the rebuilt windows are not corrected or confirmed.

### TR-809 PAPYRUS (1992)
- Read: PDF pp.4-21.
- Fig. 11 (PDF p.19, folio 18) prints the finished proof of manual 3.9's example. ICOT's saved imp_test is the same,
  line for line. The proof our run makes is the same but for the blank before a bracketed operand.
- The example's files are the held implication_i ones, but for `lam(C,E)` against the held `lambda(C,E)`, the class name,
  and two extra held constants.
- Nothing on execute's "fail!", which has run since 2026-12-27 with P_TERM on PIMOS.

## 7. SIMPOS, PIMOS, the PSI, CAL, APRICOT/0

All pages were read as page images. "p" is the PDF page.

### TM-078 IPSJ 29th convention (1984)
- Read: title lines of every paper; p10-11, 14-19 and 28-47 in full.
- **The inference is confirmed.** All five papers we listed as not held are inside: 4E-2 resources (p30-31), 4E-6
  windows (p38-39), 4E-7 network (p40-41), 4E-8 files (p42-43), 4E-9 IPL (p44-45). Also 4E-3 to 4E-5 (p32-37).
- **p46-47 (TM-078-23), "The system tracer of SIMPOS", contradicts our tracer.** We had drawn the ESP debugger's
  CALL, EXIT, REDO, FAIL boxes, by INFERENCE. The paper says the trace is of head unifications and "different from
  DEC-10 Prolog's box model". It prints the line `<5> (20) (SUCCESS) (2) test(atom, 1, {0, 0, 0})`, the modes step,
  clause, procedure, spy, off, several spy points, and register, memory, symbol and slot displays.
  Rebuilt: `psi/kl0_tracer.py`, `psi/standin/system_tracer.esp`, their test and page. Labels: modes, line, spy points
  and displays INFERENCE -> RECONSTRUCTED-FROM-MANUAL; menu, go/run/stop, the words FAIL and builtin OURS.
- 4E-9 prints IPL file names and rules (`SYSIPL`, `IPLLIST`, `PATCHLST`, a tag's top two bits): recorded in
  `docs/simpos/layers/FORMATS.md`. It is the PSI-I's IPL; no code of ours depends on it.
- 4E-6 names the output modes WAIT, NOTIFY, OUTPUT, SHOW of a hidden window. Not modelled; not changed.
- 4E-2, 4E-7, 4E-8: nothing that contradicts us. 4E-3 to 4E-5 were read once, not compared with the stand-ins line by line.

### TM-090 IPSJ 30th convention (1985)
- Read: title lines of every paper; p36-37, 40-57, 70-73 in full (all eleven SIMPOS papers). p8-9 and p22-23 (PSI evaluation
  (1), (2)) were not read.
- **p72-73, kana-kanji conversion: the lost module's own paper.** It answers owner decision O1 (what PF1, PF2, PF5, PF6 do).
  PRINTED: seven kinds of conversion, `pf0=KANJI、pf1=TANGO、`, letters buffered until a function key, learning last in first
  out. Built in `kana_kanji_keyboard.esp`, `kana_kanji_dictionary.esp`, `standard_editor.esp`. PF0 and PF1 are PRINTED now;
  PF2 to PF6 stay INFERENCE for the key, PRINTED for the kind.
- **p52-53, the editor Edips.** Fig. 1 confirms that a part goes with its operator (INFERENCE -> PRINTED) and corrects us
  twice: the neighbour becomes the target, and the deletion can go left. §4: typing changes to string mode; ours replaced
  the target. Fixed in `psi/edips.py`. Its macro and grammar forms differ from ours: owner question 7.
- p48-49, debugger and interpreter: the gates call, unify, pick, exit, redo, miss, next, fail, and
  `:interpret(#interpreter, :goal(#example,Args))`. Agrees with `interpreter.esp`. The clause gates are still not shown by our debugger.
- p42-43, window manipulator, and p54-55, coordinator: agree with what we have (EXPAND's rule, whiteboard, translation table).
  An older menu has SHOW(MENU) and SELECT(MENU). Two printed behaviours we do not have: a stack of visited processes, and login
  ending the previous user's experts.
- p40-41, errors and help: a handler that fails passes on to the next, up to `event`. Not modelled in full; not changed.
- p36-37, object support: a slot or method hash collision takes the first free entry after it, and the average number of table accesses is
  3.6 for a method and 1.3 for a slot (SIMPOS 0.7). A possible check for `psi/librarian.py`; not run.
- p44-47 compiler, library; p50-51 transducer; p56-57 BUP; p70-71 overview: no contradiction found.

### TM-503 PIMOS functional design (1988)
- Read: p1-6, 10-12, 45-47, 51-65, 99-102, of 102.
- It is a design from before the release. The held PIMOS source is later and wins. It prints `execute/4`, shell job commands,
  the FEP device tree and a table of open and append rules by file version (Table 6.1). Nothing was changed. Our FEP
  file server was not checked against Table 6.1: that is worth doing.

### TR-796 PIMOS load-balancing utility manual (August 1992)
- Read: all 28 pages, the example pages twice.
- **It is not the manual of IFS No.74 `ldlib`**, as the review supposed. `ldlib` is KLIB, another library. TR-796 describes STB (held
  nowhere) and MLB, `multi_level_load_balancer`, which IS held: `balancer.kl1` in voronoi, cbcdss and mmi.
- New oracle test, `ref/pdss/mllb.py` and `test_mllb.py`: the manual's N-queens programs (4.1, 8.2, 8.3) with the held balancer on
  PDSS give 2, 10, 4, 92 for 4, 5, 6, 8 queens.
- Caution: as printed, that proves little on PDSS, which ignores `@node`: the counts were right even with a dead balancer.
  The test therefore makes each thrown goal wait for its processor's number (OURS). Then four planted bugs all hang the run.
  One processor only: the protocol is tested, not a distribution.

### TR-839, TR-840 PIMOS's programming environment
- Read: TR-839 all 8 pages; TR-840 p4-6. Listener, inspector, variable monitor, ParaGraph's windows. No contradiction seen; not compared in detail.

### TM-119 IPSJ 31st convention (1985)
- Read: title lines; p18-19 (garbage collector) and p28-29 (evaluation (3)).
- PSI-I collector: first return the pages of shrunk stacks, then mark and slide (Morris) over all areas, two flag bits a cell, about 40 s
  for 4M cells. This is PSI-I; our collector follows TM-1021. Nothing changed.

### TM-151 IPSJ 32nd convention (1986)
- Read: title lines; p66-67 (Multi-PSI overview).
- It is Multi-PSI/V1: 10-bit channels at 500 KB/s, 4K-word FIFOs. `docs/other_pims.md` models V2 and leaves V1 out. Nothing to change.

### TM-132, TM-150 IEICE conventions
- Read: TM-132 p1-4 of 13; TM-150 all 4. Knowledge-base machines (Delta2, KBMS PHI). **Nothing here bears on our code.** The review's
  row ("the Multi-PSI overview and others") is right for TM-151 only.

### TM-351 PSI-II garbage collection
- Read: all 4 pages. A ring table for pointers from stack to heap; mark and compact. Nothing changed.

### TM-829 volume compaction
- Read: all 10 pages. It is IPSJ 7G-2, which we already held and used in `docs/simpos/subsystems/file_system.md`. Nothing new.

### TM-1141 IJCAI-91 booklet
- Read: p1-4, 8-9. PSI/UX is Model 350 and Model 400, 1.4 MLIPS, with RPC between SIMPOS and UNIX. It names MELPLAN, EXTKERNEL II and
  Acekit, Mitsubishi products. No program of ICOT's that we did not know.

### TM-1126 ICOT's demonstrations (list as of October 1990)
- Read: p1-8 and the title line of every page. 17 demonstrations. New to us by name: DO-l, a layered deductive database (p65-68).
- Pentomino (p3-6): two-level balancing gives speedups 7.7, 15, 28.4, 50 on 8, 16, 32, 64 PEs, and the balancer comes with PIMOS.
  A timing oracle if the program is ever run on many PEs.

### TM-964 CAL 1.4
- Read: p1-24, 29-32, 61-68, of 68.
- The debugger's leash table (p29) is exactly our `standin/debugger.esp`'s.
- **p65-68 confirms FINDING 1 of `psi/readme/cal_esp.md`:** the 2.12 manual's linear example is an older CAL's. `smplx:clear` exists in
  1.4, and 1.4's printed last answer has the form our held 2.12 gives (`$SLACK` for `$VAR`).

### TM-676 APRICOT/0
- Read: all 21 pages, p7-8, 12-13 and 19-20 enlarged.
- **The held system is complete and runs.** All 22 files of p20 are in IFS 21. New: `psi/apricot.py`, `test_apricot.py`,
  `readme/apricot.md`. Matched: example 2's two solutions, Fig. 10's 17 environments, Fig. 14's two trace entries, Fig. 15's result.
- It found three faults of ours, fixed: `standard_input_file` lacked the slot `parsing_op_pool`; the ESP lexer read
  `::(` as two colons; `temporary_multiple_select_menu` answered one item, not a list.

### TM-1051 LINGUA
- Read: all 8 pages. The system is LINGUA ("LINUGA" is a misprint in the list). LUG grammars on LINGUIST, BUP and Kappa-II; two screens, no
  program. Nothing here bears on our code.

## Against the TR and TM sweeps (integration round 5, 2026-12-29)

This doc (cloud/trtm-read) and the sweeps merged to master the same day
(`docs/trtm_sweep_TR_2026-12-28.md`, `docs/trtm_sweep_TM_2026-12-28.md`) read 16 of the same
reports: TM-078, 090, 119, 151, 351, 503, 644, 657, 756, 860, 1021, 1086, 1141 and TR-501, 796, 806.
Compared claim by claim, none contradicts the other. Where they differ it is in how much was read:
- **TM-078.** Both: the five 1984 papers are inside (sweep TM row 5; here "TM-078"). The sweep listed the
  status lines left stale (its (b) 3). This branch corrected FORMATS.md, named_not_held.md and
  file_system.md (70bf603d4), and the round corrected the 4E-6 lines. The system tracer paper (pp.46-47) is
  read only here; the 1B firmware series (pp.2-19, sweep row 11) only there.
- **TM-090.** Both read pp.36-37 the same way: on a collision, the first empty entry after the hashed one
  (sweep (b) 1, "a lineage difference to record"; here, librarian.py's hashing is listed under "Worth doing
  next"). Edips (p.52) and kana-kanji (pp.72-73) are read and built only here.
- **TM-756.** The sweep mapped the volumes and read LAX ch. 3 and SAX ch. 4 by title only (its coverage
  list). This doc read pp.253-258 and 340-359 in the body and fixed `sax_starter`'s result from p.341. The
  two volume maps agree on LAX p.142, SAX p.285 and generation p.365; CIL starts at p.44 here and at about
  p.50 in the sweep ("~50-141", its estimate).
- **TM-860.** Sweep (b) 4 asks whether `average_matrix/3` only averages. Here, the held matrix.tree
  gives the printed App. B result on 40 random pairs, and the max-min closure leaves it unchanged. That
  answers (b) 4: consistent.
- **TR-796.** The sweep names it only as a PIMOS report. Read whole here: it is MLB's manual, not
  `ldlib`'s, and `ref/pdss/test_mllb.py` runs its programs.
- **TM-644, 657, 1086, TR-501, 806.** The sweeps cite this branch's findings for these (KWIC, DISC,
  TXTSTRCT) and re-label nothing.
- **TM-119, 151, 351, 503, 1141.** Read in both (here in the parts listed under each); both find nothing
  that changes the model (TM-503's Table 6.1 is a check still to make, here "Worth doing next").
  TM-1021 is cited here only as the source our collector follows.

The pmacs_window `line_first` switch (owner question 5 below) was settled meanwhile by the owner's
putl/2 rule (`docs/simpos/putl_order.md`, 2026-12-28): a newline, then the string, none on an empty
window, for every program. The round kept `line_first` only for getl/2 (no newline after an empty answer;
a line read may be rubbed out to its start).

## Owner questions

1. **Rebuild SAX's parser from TR-200 and TR-367?** RECOMMENDED: no, not now. The algorithm is printed, but the grammar ICOTEXT gave it
   (rdg_v23, rdg_v26_4) is not held, so nothing ICOTEXT shows would change. Keep `sax_starter`'s search, labelled OURS.
2. **May LAX and SAX work go on?** The rule of 2026-12-27 was "no new OURS work until TM-756 and TR-362 are read". TR-362 is read whole, TM-756's
   LAX and SAX volumes in the parts listed. RECOMMENDED: lift the rule; new work cites these pages.
3. **GOG's candidate scores as the next oracle?** RECOMMENDED: yes, with the parallel archive's program, whose patterns are the printed ones:
   TR-837 PDF p.113 prints a position with B-14 at 36 points and G-19 at 34.
4. **Window titles white on black,** as every GRAPE figure (and TM-1086's and TM-644's) shows? RECOMMENDED: yes, as a window round of its own: a shared
   stand-in and many screens change.
5. **pmacs_window putl/2 begins a line, for every application?** TR-886 and TM-676 agree that it does; it is a switch (`line_first`), on in
   those two sessions only. RECOMMENDED: yes, as its own milestone, since other screens will move. SETTLED 2026-12-28 by the owner's
   putl/2 rule (docs/simpos/putl_order.md), merged in integration round 5.
6. **The blank before a bracketed operand** (`a=> (a=>b)`), now PRINTED and HELD. RECOMMENDED: change the shared term writer, as its own step.
7. **Edips's macro and grammar forms,** invented by us; TM-090 prints the real ones. RECOMMENDED: replace ours.
8. **EUODHILOS's other three switches** (menus centred, middle button to a pane, margins kept) follow a 1994 SIMPOS II. RECOMMENDED: keep them per session.
9. **Delete three tracer screens of the old model** (`system_tracer_6_instructions`, `_7_redo`, `_10_fail`)? RECOMMENDED: yes.

## Worth doing next

- The FEP file server against TM-503's Table 6.1 (open and append by file version).
- EUODHILOS's quantifier and side-condition logics (TR-642 folios 5-7).
- `psi/librarian.py`'s hashing against TM-090 pp.36-37 (average accesses 3.6 for a method, 1.3 for a slot).
