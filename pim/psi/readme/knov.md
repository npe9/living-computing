# KNOV: the third SIMPOS-only application (2026-12-09)

KNOV, the Knowledge Verification System with assumption-based reasoning
(IFS No.21, `kbms-clp/simpos/knov.tar.Z`, ICOT 1992), checks a rule
base against test cases. It finds the rules that contradict a test
case, makes hypotheses (rule variants) that would remove the
contradiction, and shows them with an ATMS node view. It runs on
SIMPOS alone (`docs/apps_plan.md` §4). APRICOT/0, the assumption-based
reasoner, is held inside the same archive and compiled with it.

- Code: `psi/knov.py` (compile, install, run); `psi/apps_simpos.py`,
  `psi/simpos_files.py` and `psi/mendels_simpos.py` (kl0 models); the
  stand-ins in `psi/standin/`.
- Test: `psi/test_knov.py`.
- The archive and its manual (`manual.j`) are read in memory only.
  Nothing from them is in the repository; the test reads the manual's
  figures at run time.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-MATCHES on Figs. 4-5, 4-13 and 4-15; RUNS-NO-ORACLE after.**

The session `python3 -I psi/knov.py run` takes about 45 s and runs to
終了 (KNOV's process ends). Its steps follow manual.j §4.2.2, with
example A's files:
1. The system menu's KNOV item.
2. 初期設定 with `rf4.frm`. Fig. 4-5: every line, in order.
3. データベース set up with `db.db`.
4. 検証 with `tc4.tst`. One contradiction (rule1 ID 24) is found and
   仮説生成 is answered `y.`.
5. 仮説 表示 with the printed dialogue (`id.`, `4.`, `e.`, `ad.`,
   `105.`). Fig. 4-13: every line, in order. That includes the counts
   101 / 59 / 42 / 58 / 1 / 0 and rule ID 105's text.
6. 仮説 ATMS with both ○ and ⊥ selected. Fig. 4-15: the header's 21
   nodes, and the printed node#1-7, line for line.
7. 推論 (rule1, `r24.`) and 矛盾検出 (error1, `r64.`, `[s6].`, `x.`),
   once each. Figs. 4-17 to 4-20 print XX for their values, so there is
   no oracle; the output is pinned as it runs. For 矛盾検出, ID 2002 and
   ID 2005 succeed.
8. データベース Modify with Fig. 4-9's dialogue: `追加>[a,b,c,d].`, then
   Refer 2 `a.` reads the row back.
9. 終了 and its yes.

What the comparison normalises, each a listed difference:
- The manual prints `bc線11`, `ab線11`, `ab線21` where db.db has
  `bc線1l`, `ab線1l`, `ab線2l` (a lower-case L).
- The program writes `〓` (a JIS cell) where the manual has a space.
  INFERENCE: the manual's printer had no such glyph.
- The program writes `【 】` where the manual has `[ ]`.
- The manual's `...` ending a line is compared as a prefix.
- Widths and spaces are not compared (NFKC).

Not driven:
- 仮説 Save. Figs. 4-17 to 4-20 for debug mode.
- 推論 with r24 alone shows its input line and no result. This is what
  the code writes when no rule succeeds: inf.esp exec_only/7 (全探査,
  単独) writes the method and the input, then `disp_result_1([],_,_)`
  writes nothing. Whether rule1 should succeed for r24 outside 検証 (the
  test case's relay state) is UNKNOWN: the manual prints XX.

## FINDING: the first Modify needs Exit twice (OBSERVED)

Where the cut stops:
- `run(dbase,modify,_,Obj)` (kvs.esp:102-109) is `get_mobj(Obj,Mobj),
  repeat, ..., modify_db(Code,Mobj), :put(...), cut_and_fail`.
- espc compiles the goals after `repeat` as a `$or$` (KNOWN-PLAINTEXT,
  `split_repeat`).
- A cut in a `$or$` cuts only the `$or$` (TM-388 4.6 p.111, kl0.py
  "Cut").

So Exit's cut_and_fail stops the repeat but not `get_mobj/2`'s second
clause (kvs.esp:413). That clause then returns the db_mm the first
clause made, and the menu is read once more. Later Modifys have no such
choice point. The script clicks Exit twice (`modify_exit2`).

Whether the PSI's compiler made the same `$or$` for this clause is
UNKNOWN. Only KNOV's source is held, not its compiled templates, and
the held evidence for a cut that stays inside a `$or$` is from
disjunctions, not from `repeat`.

## The route

- INSTALL 3.1:
  - The 39 .esp files (KNOV's 25, APRICOT/0's 14) and example A's
    prim.esp are compiled unedited by espc into `user`: 40 classes,
    nothing failed or refused.
  - One item is dropped by design: kb_m.esp:135-136, a method clause in
    the local part. It is a slip, and the clause is never called.
  - The classes go into the library before login (OURS, as CHAL).
  - `{"KNOV",knov}` ends login.com's menu, in this session only.
- Example A's files go in `kdb` under `me:` (Fig. 4-4's default name;
  the place is OURS).
- The census row (`docs/esp_census.md`) is now 2/4, from 7/11. The 2
  classes and 4 built-ins left are not sent on the route.

## What it took

**espc and the reader:**
- New built-ins: `and/3`, `or/3`, `xor/3`, `shift_left/3`,
  `shift_right/3`, `subvector/4`, `vector_tail/3`, `level/1`.
- `relative_cut/1` (pmi d9) and `absolute_cut_and_fail/1` (pmi da).
- `relative_cut_and_fail(N)` for N > 1.
- A never-bound variable of a slip is allowed when only built-ins name
  it (`loose_unbound`).
- `esp_reader`'s atom token takes JIS cells, so `bc線1l` and kanji
  atoms read.
- `read_one`: a leading full stop with no term reads as the atom `'.'`.
  fman.esp:46-63 puts `". "` first. Before this, rule2 was dropped
  silently.

**kl0:**
- The rows in `kl0_opcodes.tsv`, with the tsv's labels:
  - blt 31 vector_tail and blt 52 xor (KNOWN-PLAINTEXT);
  - blt 81 level, pmi d9 relative_cut and pmi da absolute_cut_and_fail
    (INFERENCE; the held microcode's mnemonics name 181 LEVEL and 152
    XOR).
- A generic `is_class/1`.
- `refute_selector`: a selector of JIS cells is tried as its characters
  when the class has only those (OURS: espc names compiled methods by
  their characters).
- `fs_lookup` takes a `>`-rooted default.

**Python models (INTERPOLATED/INFERENCE, their LABELS entries):**
- `change_directory/3` and directory `find/4`.
- `current_directory/3` binding the object and its name.
- `term_text/4,6` (unquoted when the window says so).
- standard_io_buffer `putt/4` and `size/2`.
- time `get_string/2` (HH:MM:SS, the form PRINTED in Fig. 4-11).
- `unparse(quote=False)`.

**Stand-ins:**
- New: `cascade`, `list_bucket`, `list_tap` (its class name is OURS),
  `standard_menu`, `standard_temporary_choice_window`,
  `temporary_choice_window_with_no_execute`.
- `array`: an element is `'$$void'` until it is put (rule_net.esp:46,
  69, 119); `size/2` and `count/2` added.
- `list`: `in/2`, `stick_tap/2` and `get_at/3`.
- `hash_index` and `list_index`: `count/2`.
- `basic_window`: `expose/1`.
- `pmacs_window`:
  - `unquote_atom/1`, `putt/4`, `gett/2`, `getc/2`, `expose/1`;
  - `set_input_position/1` keeps the point. `getl/2` reads from it, so
    the prompt written on the same line is not read back. KNOV's
    `Term==y` failed before this.
- `standard_choice_window` deactivate takes the sheet off before handing
  the selection back. Lifting KNOV's 992x600 superior over its pop-up
  needed two whole-window save areas at once, past winfb's save memory
  (BADSAVE).
- `standard_menu` has its own `read/2` instead of the nature
  `as_input`. With as_input, `clear_buffer/1` had two clauses (as_input's
  and basic_window's), which left a choice point. kvs_menu's `read_s/2`
  backtracked into it and the Modify loop sent its last command again
  without reading the menu.

**Counts moved by these changes, each compared row by row against
65d39f73:**
- kappa2: 19,515 compared, 1,996 exact; 112 rows became exact; none
  lost. The cause is espc's new built-ins over kl0's existing rows
  (vector_tail/3, and/3, subvector/4, shift_left/3, shift_right/3,
  or/3) and the predicates that called them. No compiled kappa2 row
  uses level/1, relative_cut/1, absolute_cut_and_fail/1 or xor/3, so
  kappa2 witnesses none of them.
- MENDELS: 1 refusal left (flat_mdl `head_name_modify/3` now compiles).
- The FEP census: 8 new inherited rows.
- The CSP census: 16 new rows.
  - The 15 rows that stopped at blt 81 now stop further on.
  - `set_input_position/1` now reads the editor's buffer: it refuses
    in the plain census (no buffer) and succeeds with the recipes.
- csp_after_start: the start arms at 200 (no IPL) and 202 now ask for
  the prompt's answer and wait, past blt 81. Their console lines end in
  `<simpos##pmacs_request>`: csp_impl's console shows the request that
  way.
- blt 81 was read in `docs/simpos/csp_boundary.md` §2 as reading the
  console. It is now `level/1`, and `csp_scan.MACHINE` no longer lists
  it. The evidence: the held microcode's mnemonic 181 LEVEL, and
  `csp_inspector what_do_you_want/2` keeps the value in the slot
  `inspector_top_level`.

## Screens (docs/simpos/screens)

Re-rendered 2026-12-09: the window, its menu and its message windows
draw their kanji in `font:kanji_16.font` (`psi/kanji_font.py`,
held glyphs (fuzclust grape_16, level 1 and the symbol rows) and Shinonome 16 for level 2; before, the substitute test_11's boxes,
MENDELS's owner decision 2026-12-03).  The menu's items are now 18 dots
apart, so POS's main-menu and pop-up rows were re-measured on the
glyph commands; the choice sheets were stand-ins in test_11 (the
default font's partner drew their kanji) until the window clean-up
milestone (2026-12-13), when standard_choice_window took the font the
program names (screens 11-12).  `psi/test_knov.py test_title_kanji_dots`
reads the window title back from the dots.
1. `knov_1_window.png`: KNOV's window, its menu on the left.
2. `knov_2_setup.png`: 初期設定 done (Fig. 4-5's messages).
3. `knov_3_db.png`: db.db loaded.
4. `knov_4_hypotheses.png`: 検証 found rule1 ID 24 contradictory and
   asks about 仮説生成 (Fig. 4-11's layout).
5. `knov_5_display_end.png`: 仮説 表示 (Fig. 4-13).
6. `knov_6_atms.png`: the ATMS node view (Fig. 4-15).
7. `knov_7_infer_end.png`: 推論 with r24.
8. `knov_8_cont_end.png`: 矛盾検出, IDs 2002 and 2005.
9. `knov_9_modify_refer2_1.png`: Modify, the added row read back.
10. `knov_10_exit_menu.png`: 終了's yes/no.
11. `knov_11_setup_menu.png`: 初期設定's choice sheet, its labels in
    kanji_16 (window clean-up milestone, 2026-12-13: the sheet is made in
    the font kvs_menu gives it by set_font/2; the rows are 16 dots apart,
    POS row_h re-measured; before, test_11 and the default font's
    partner).
12. `knov_12_atms_sheet.png`: the ATMS sheet (Fig. 4-14) in kanji_16, 無矛盾
    reversed (POS atms_both re-measured).

## Injections

`tools/injections/knov.json`, run by `tools/inject_run.py`; the
OBSERVED table is in `psi/test_knov.py`'s header.
