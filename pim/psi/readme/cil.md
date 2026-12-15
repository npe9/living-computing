# CIL v4.0 and its SPEC environment (IFS No.40), the twelfth census application

CIL ("Complex Indeterminates based Language", the linguistic knowledge
description language) comes from `natural-lang/simpos/cil.tar.gz` (ICOT
1992, ICOT Free Software). It runs inside SPEC, its own programming
environment: a coordinator, a workspace, a tracer, inspectors and a SPEC
compiler, all written in ESP (the packages spec_ms, spec_es, spec_ds), with
the CIL language itself written in SPEC (`*.spec`). This page covers running
it on kl0 with the SIMPOS stand-ins. It follows CAL's and KWIC's pattern
(`readme/cal_esp.md`, `readme/kwic_esp.md`): espc compiles the held ESP
source, and the session follows the routes the held INSTALL and manual give.

- Driver: `psi/cil.py`
- Test: `psi/test_cil.py`
- Injections: `tools/injections/cil.json`
- Screens: `docs/simpos/screens/cil_1-10` (the `session` route)

The archive is read in memory only. Nothing from it is in git except short
fragments and counts.

## Verdict

**RUNS-MATCHES the manual's session** (workspace.tex §2.5, §ゴールの実行),
with two OURS route steps (below):

1. **Install** (INSTALL 2.2 (2), HELD): system menu → `shell` →
   `call cil_install`. The held cil_install catalogues spec_ms, spec_es and
   spec_ds, then runs the held SPEC compiler over every `.spec` file (the
   SPEC capsules spc_*.spec, then the CIL capsules cil_*.spec). The SPEC
   back end hands each module to the library as a class term; espc compiles
   it. The MESSAGE window shows, in order, `!!install starting !!`, `!!ms
   install end!!`, `!!es install end!!`, `!!ds install end!!`, `!!spec
   install end!!`, `!!cil install end!!` and `!!install end !! 0:0`.
   187 classes are catalogued this way and all load (the SPEC modules of
   spc_*.spec and the capsules cil, constraint, dcg, esp_call, io, kl0,
   meta, meta_esp_call, prolog, pst, tst); the refusals are below.
2. **Coordinator** (coordinator.tex §2.1): system menu → `spec` (the OURS
   `login.com` item for INSTALL 2.3's `{"spec", spec_ms##coordinator}`):
   the coordinator lists spec_ds, spec_es and spec_ms (screen cil_5).
3. **Workspace** (workspace.tex §ワークスペースの起動と終了): spec_es →
   the selection menu (選択メニュ: 中止する, graphic_inspector, inspector,
   tracer, workspace; screen cil_6) → workspace: ワークスペース(8) with its
   command menu (モジュール 変数 状態 アイコン 終了), its command window
   with the prompt `SPEC>` and its variable menu 変数一覧 (screen cil_7), as
   the manual describes its three windows.
4. **Environment** (§環境の設定): the command `environment.` (OURS step,
   below) → the capsule selection menu 「どれを?」 with 中止する, spec and
   the 15 capsules (screen cil_8) → cil: `環境 cil が設定されました` and the
   prompt becomes `CIL>` (screen cil_9), as the manual says.
5. **Goal** (§ゴールの実行, PRINTED): `CIL> A = {a/1},  B= A!a.` answers
   `A => {a/1}`, `B => 1` and 成功, and the variable menu lists A and B
   (screen cil_10). The manual prints `yes`: its English mode. The session
   runs in Japanese mode, where the held es_dic.esp gives 成功 for `yes`.

The session waits at `CIL>` for the next goal (the stop is the workspace's
getl/2: no more input in the route).

### OURS route steps

- **「モジュール」 → 「環境を設定する」 is typed, not clicked.** The held
  do_menu/1 (es_wks.esp:1590-1626) writes the chosen command's name and
  `.` in the command window and ends the line (put_window/3). So the route
  types `environment.`, the line those two clicks produce. A click on the
  command menu does not reach the command window's editor here: the menu's
  code reaches the editor only through set_key_assign/4 `do_menu`, which is
  modelled as succeeding without binding a key.
- **A mouse move after each typed line, and a click on the command window
  before the goal.** After reading a line the workspace polls its variable
  menu once (read_sense/2), which gives way; the move is the input that lets
  it go on. After the capsule menu closes, the click selects the command
  window again so the keys reach it.

## Compile

`python3 -I psi/cil.py compile` gives 151 classes (spec_ms 39, spec_es 54,
spec_ds 43, kl0 2, esp_call 4, meta 4, user 2), 0 dropped, 0 failed and 151
predicates refused:

- 105 in kl0##builtin and 38 in meta##builtin: these capsules wrap ESP's
  built-ins one by one for SPEC programs, and the refused ones are the
  built-ins espc has no opcode for (bind_hook/2 7 times, when/3,
  or_string_elements/5, and_string_elements/5, complement_string_elements/3,
  code/3, apply/2, word/3, type/2 ...) and their callers;
- 8 in spec_es##inspector_body.

The SPEC back end's classes (made during the install) refuse 80 more:
constraint##builtin 64, pst##builtin 11 and tst##builtin 5, all
bind_hook/2 (PRINTED program-e.tex:1865-1890; opcode blt 8a witnessed in
sancho2, no row) and their callers. None of them is on the manual's goal.

## What changed, and where

### CIL-local (psi/cil.py, each labelled in place)

- **Models of SIMPOS methods the SPEC environment sends** (HELD USAGE cited
  at each): pmacs_window activate/2, putt/3, putt/4; editor_text_buffer
  clear_lock/1,2; pmacs_window assign_window/1, resign_window/1; process
  get_name/2; library make_package/2, change_environment_in_package/3;
  list add_contents/2; as_inferior set_mode/2 (KWIC's), set_max_depth/2,
  set_max_length/2, set_key_assign/4; workspace_command_window put_back/2;
  character to_uppercase/3 (the prompt `CIL>` from the capsule's name);
  process catch_for_specified_throw/5 by the dynamic call (the
  workspace_command class defines its own refute/3, and a send of refute/3
  ran `environment.` as a goal in the spec environment: OBSERVED).
- **Session classes** (INFERENCE, OURS bodies): hash_set (cil_esp.esp's slot
  and nature sets), character, the cil_simpos forwarders.
- **The workspace's variable information** (HELD form es_wks.esp:924:
  `{0, b([],Name,Var,[]), b([],Var,Name,[])}`): the command window's gett/4
  gives `{0, VT, ST}` (the stand-in gives a list); variable_symbolizer
  merge_variable_tree/4 (INFERENCE: a name in both is one variable).
- **The SPEC back end's class terms** (`unsuppress`): the deep macro
  suppressor `` on a method, head or goal is kept on each compound argument
  (PRINTED program-e.tex:7770-7779), so `L/V` stays a structure.
  `macro_constant` gives `#"c"`, `string#Str` and key#/control#/pf#
  constants to expand_goals.
- **Library wrappers**: register/2 by the catalogue being built (syntax,
  builtin, operator exist in several capsules); make_class_object/2 fails for
  a class the library has not; a directory that does not exist fails
  directory_list (ms_mdm make_capsule).
- **Rewrite, owner decision**: INSTALL.esp create_compiler gets
  `:set_state(Spec_compiler,S)` after `:set_state(S,warning,off)`. Without
  it the compiler state with warnings off is dropped, the syntax checker's
  confirm menu appears and the install stops.

### Shared changes (additions, each labelled in place)

- **`psi/two_three_tree.py`** (new; moved from kwic_esp.py): row
  CLS-two_three_tree. String keys (by text) and any-term keys (by `==`),
  remove_at/5, and the held `b(L,K,O,R)` node read.
- **`psi/esp_reader.py`**: `{}` reads as the empty vector; a name followed
  by `(` with no space is a functional term, an operator or not
  (cil_pst.spec `^(...)`, cil_tst.spec `@@(`, `<=(`); `` is not a prefix
  operator; tokens_ops records each token's end.
- **`psi/mendels_simpos.py`** read_one: the rest of the text starts after the
  `.` token's end (before, a split `-1` lost the next clause's first token).
- **`psi/espc.py`**: a `\+` head of arity other than 1 is a predicate
  (cil_prg.spec:74-77); the CIL built-in rows.
- **`psi/kl0.py`, `kl0_opcodes.tsv`**: complement/2 (blt 53) and
  absolute_cut/1 (pmi d8), INFERENCE rows.
- **`psi/table_file.py`** (new; moved from kwic_esp.py): row
  CLS-table_file, with CIL's index_file and key_file uses (ms_idx.esp).
- **`psi/tools_simpos.py`**: library get_all_predicates_with_information/4,
  get_direct_superclasses/3, get_class_id/5 (the SPEC module manager's
  class queries).
- **`psi/apps_simpos.py`** putf: `@` takes a parameter from the argument
  list, `\N.Mb` blanks the product, all-empty parameters (`\.s`) are none
  (window.md's putf table; es_wks.esp indent/4 `"\.@b"`).

## Tests

`psi/test_cil.py`: Units (complement, absolute_cut), Shared (the reader,
unsuppress, macro_constant, two_three_tree, hash_set and character) and
Session (the `session` route once, about 5 minutes: the MESSAGE lines, the
catalogue and its refusals, the coordinator's capsules, the workspace's
text and the stop). Injections, OBSERVED: the test file's header.

## Open

- bind_hook/2 (BLT-bind_hook_2): pst, tst and constraint builtins refuse
  their bind_hook predicates; kl0 has no hooks on variables.
- The command menu click (set_key_assign/4 not bound); the route types the
  command.
- The MESSAGE window shows only the end of its last line
  (`をロード中です`): its text is wider than the window.
- The rest of the manual: the tracer, inspectors, graphic inspector,
  browser and editor are not run.
