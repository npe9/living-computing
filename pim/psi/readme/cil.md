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
- Screens: `docs/simpos/screens/cil_1-11` (the `session` route, since
  2026-12-16: cil_8_module, cil_9_environment, cil_10_cil, cil_11_goal;
  the 2026-12-15 cil_8_environment, cil_9_cil and cil_10_goal are the
  typed route's), `cil_tools_7-15` (the `tools` route) and
  `cil_ginspector_7_graphic_inspector`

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

- (Until 2026-12-16 「モジュール」 → 「環境を設定する」 was typed as
  `environment.`; the route now clicks them, "CIL follow-ups" below.)
- **A mouse move after each typed line, and a click on the command window
  before the goal.** After reading a line the workspace polls its variable
  menu once (read_sense/2), which gives way; the move is the input that lets
  it go on. After the capsule menu closes, the click selects the command
  window again so the keys reach it.

## Compile

`python3 -I psi/cil.py compile` gives 151 classes (spec_ms 39, spec_es 54,
spec_ds 43, kl0 2, esp_call 4, meta 4, user 2), 0 dropped, 0 failed and 151
predicates refused (2026-12-15).  Since 2026-12-16 (bind_hook/2, below): 150
classes (spec_es 53: the OURS cil_bind_hook is gone) and 113 refused:

- 105 in kl0##builtin: this capsule wraps ESP's built-ins one by one for
  SPEC programs, and the refused ones are the machine built-ins espc has no
  opcode for (or_string_elements/5, and_string_elements/5,
  complement_string_elements/3, apply/2, word/3, type/2, the register and
  page-map built-ins ...) and their callers;
- 8 in spec_es##inspector_body (code/3 and its callers).

meta##builtin's 38 (bind_hook/2 and when/3) compile now.  The SPEC back
end's classes (made during the install, 186) refuse none: the 80 of
constraint##builtin (64), pst##builtin (11) and tst##builtin (5) were all
bind_hook/2 and its callers.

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

## CIL follow-ups (2026-12-16)

### bind_hook/2: the 80 capsule predicates bind

Cause: espc had no form for `bind_hook(V, Goal)` and kl0 no hooks on
variables, so every predicate with one (constraint, pst, tst builtins,
cil_con.spec, cil_pst.spec, cil_tst.spec; meta##builtin's freeze/when/if
family, cil_mta.esp) was refused, with its callers.

- **The compiled form (KNOWN-PLAINTEXT, kl0_opcodes.tsv row blt 8a).** The
  one held site, sancho2##sancho5 sancho_connective/2 @118-11b
  (sancho5.esp `bind_hook(Hook, :sancho_utter(#sancho, [...]))`), is
  `a2 01 00, a9 00 fe fd, b0 02, 8a 01 00 02`: the variable in A1, a pool
  code reference (`0c00 0546`) in A0 and `{}` in A2; @546 is `<local or
  $sancho_connective/2$0/1>`, one argument, beginning get_vector_0.  The
  microcode names blt 8a BIND_HK and 8c endBHKH (asm/pu_sysinit.py
  --mnemonics).  espc (ClassCompiler.bind_hook) compiles the goal as a local
  `$Parent/N$K` of kind 0x12 whose one argument is the vector of the goal's
  variables shared with the clause (INFERENCE: the held site shares none),
  and emits that blt 8a.  OURS: the predicate ends with proceed; the held
  one ends `6f 08` and blt 8c (no rows).
- **The run (PRINTED, ESPtex program-e.tex:1865-1890: "Goal string is
  invoked when the variable is assigned a value ... If the variable has a
  value, the goal string is invoked immediately").** kl0 op_bind_hook: a
  bound variable wakes the goal at once; an unbound one keeps it (trailed,
  so backtracking takes it off); Machine.bind wakes a hooked variable's
  goals when it gets a value, and moves them to the other variable when two
  unbound variables are made one (INFERENCE: not yet "a value").  Woken
  goals run at the next instruction boundary, once the structure being
  unified is complete (the S register used up), each called with its
  vector in A0, then the machine resumes with its registers as they were
  (wake_hooks, OURS: the hook interrupt and endBHKH are not held).  A
  failing goal fails the binding.
- **Rewrites withdrawn.** The four bind_hook rewrites of 2026-12-15
  (ms_utl list_size/2, es_trc min_in_list/2, the workspace's and core
  interpreter's demon hooks to the OURS refusing class cil_bind_hook) are
  gone: the held text is compiled.
- **espc, shared: a local when/3 is a predicate.** item_clause took any
  clause headed `when`/`where`/`with`/`by` for a macro (their infix tails),
  so cil_mta.esp:335 `when(X, P, Builtin):- suspend(...)` was dropped and
  solve/2 refused; now only a binary one is a macro.

Test: test_cil.py BindHook (no archive): at once, when bound, a failing goal,
undone on backtracking, two hooked variables made one, a hook binding
another hooked variable, nested hooks, a hook on a first occurrence
(list_size/2's form), a binding by head unification, the local when/3.
Session test_catalogue: 186 classes, none refusing.

### The command menu click

Cause, two parts.  (1) set_key_assign/4 was modelled as succeeding, so no
code was bound to do_menu/1; (2) the workspace's command menu is a
with_superior_input_buffer menu: a click puts `{Menu, Item_id, mouse#l, X,
Y}` in the frame's buffer, and the command window (an inferior form reading
the superior's buffer) took the code `mouse#l` and passed it over.

Fix (psi/standin/pmacs_window.esp, INFERENCE from es_wks.esp set_command/2
:1457-1466 and do_menu/1 :1585-1626, labelled in place): set_key_assign/4
keeps {Code, Command} on the window and get_insert_code/2 answers the code
that ran the last command; a menu choice read from the superior's buffer is
its item_id (TM-125 p18); while a line is read, a bound code runs its
editor command (`:refute(Editor, do_menu, {})`), and a command that ended
the line (put_window/3's carriage_return/1) ends the line read.  The
command submenu, a standard_menu made with no items, grows to the items
do_menu adds (basic_window.esp menu_regrow, GRAPE's switch, on for CIL).
The route now clicks 「モジュール」 and the submenu's item (the held
dictionary's 環境設定をする; the manual prints 「環境を設定する」), and the
command window shows `SPEC> environment.` from the clicks (screens
cil_8_module, cil_9_environment).

### The MESSAGE window

Cause: the OURS messenger (psi/standin/messenger.esp; no part of SIMPOS's
messenger is held) sized its window at 11 dots a character whatever the
font, and SPEC writes its messages in its 16-dot font (ms_msm.esp
messenger/3 `[font(Font)]`), so "モジュール(spec_es/workspace)をロード中
です" wrapped on the one row and only "をロード中です" stayed.  Fix: L
cells of the font's width (a pane gives each character one cell).  The
manual's message boy (messageboy.tex) is SPEC's own PMACS window, not this
one; its size is not printed.  Session test: the message fits its pane.

### The tools (tracer, inspectors, editor)

Run from the coordinator as the manual says (`python3 -I psi/cil.py run
--route R --report --png DIR`; routes tracer, inspector,
graphic_inspector, editor, browser, and `tools`, the tracer then the
editor after one install).  What each did, 2026-12-16:

- **Tracer** (tracer.tex §トレーサの起動と終了; screens cil_tools_7_tracer
  .. cil_tools_9_tracer_yes).  It opens with its command menu and goal window and
  waits for a command.  Ported: pmacs_window get1/2 (es_trc.esp:164-176
  reads every command with it: a key, a click or the command menu's
  item_id; INFERENCE, the stand-in's next_key/2); basic_window
  set_size/3 with ch() sizes (the confirm menu, ms_cfm.esp get_answer/3,
  trapped `illegal_input` before); the class as_menu_input with read/2
  for this session (the confirm menu's answer; as KWIC's).  「終了」 brings
  the confirm menu 「終了する」 (はい/いいえ) and 「はい」 is read as `yes`
  (a probe recording read/2's answers, 2026-12-16).  OPEN: the tracer does
  not end.  After the yes its command_loop/1 reads the next command
  (stopped in get1/2 under tracer_body's command_loop again) and the
  window is not killed.  The held loop (es_trc.esp:145-162) is `( exit not
  read ... ; :yes(Confirm_manager, exit, spec_es), !, fail ; true ), !,
  command_loop(Tracer)`, then `command_loop(_) :- !;` and goal/1's
  `:kill(Tracer!tracer_window)`; espc compiles the disjunction as a local
  $or$ whose cut is local (a small class probe: `(true, !, fail ; ...)`
  falls to the next clause), so the loop should end and kill the window.
  Not found which step differs.
- **Editor** (editor.tex §エディタの起動と終了; screens cil_tools_11_spec_ds
  .. cil_tools_15_editor_yes).  It opens (エディタ(8), the command menu コンパイル
  セーブ 状態 アイコン 終了 ヘルプ, the PMACS window) and a typed line is
  in its buffer.  Ported: pmacs_window input_window/2 and
  change_input_window/2 (ds_edt.esp:77-82, kept and answered; the compile
  switch to the dummy window not modelled) and, for this session, die/1
  as exterminate/1 (kl0 Machine.process_die: spec_confirm_exit/1 is
  `:self(#process, P), :die(P)`, and the dying process ran on).  The confirm
  manager keeps its menu and asks alive/1 the second time (a model for
  this session: not killed).  「終了」 then 「はい」 ends the editor's
  process; its window stays drawn, as the tracer's.
- **Graphic inspector** (graphic.tex; screen cil_ginspector_7_graphic_inspector):
  opens (two panes, each with its arrow menu and ホワイトボード 状態保存
  終了する) and waits for input.  Nothing is inspected: the manual's
  examples start from a goal's variables in the workspace.
- **Inspector** (inspector.tex): not reached.  spec_es##inspector is
  loaded (MESSAGE "モジュール(spec_es/inspector)をロード中です") and then
  runs without a stop or a window: a run stopped by CIL_TIMEOUT after
  600 s was at `spec_es##inspector @27` (its goal/0, spc_ins.spec
  `goal:-goal.`, which for the tracer and the graphic inspector reaches
  the used body class's goal/1).  OPEN: what it runs there (a goal/0
  calling itself instead of inspector_body's would look like this, not
  checked; inspector_body's 8 refused predicates, code/3, did not stop it).
- **Browser**: not run (spec_ds's selection menu has it; no step taken).

Test: test_cil.py Tools (the `tools` route, one install, about 6 minutes
alone).  The route clicks the coordinator once between the two tools
(OURS step: the tracer's window covers the capsule list).

## Tests

`psi/test_cil.py`: Units (complement, absolute_cut), Shared (the reader,
unsuppress, macro_constant, two_three_tree, hash_set and character),
BindHook (bind_hook/2 on small classes, no archive), Session (the
`session` route once, about 5 minutes: the MESSAGE lines and the MESSAGE
window's fit, the catalogue and its refusals, the coordinator's capsules,
the workspace's text from the clicks and the stop) and Tools (the `tools`
route once). Injections, OBSERVED: the test file's header.

Injections, OBSERVED 2026-12-16: 16 more in tools/injections/cil.json
(bind_hook 8 on BindHook, the click and the MESSAGE window 4 on Session,
the tools 4 on Tools), all caught; the failed sets are in the test file's
header.

## Open

- (Closed 2026-12-16: bind_hook/2, the command menu click, the MESSAGE
  window; "CIL follow-ups" above.)
- bind_hook/2's held hook predicate ends `6f 08` and blt 8c (endBHKH), with
  no row; espc's ends with proceed, and the wake-up is OURS (kl0
  wake_hooks).  A second held witness of the code-reference vector form
  would settle the shared-variable vector (INFERENCE).
- The tracer does not end on 「はい」 (above).  The editor's window
  stays drawn after its process dies: SIMPOS's release of a process's
  resources is not modelled.
- The tools past their first window: tracing a goal (the manual's
  `a(X)` example prints bind_hook boxes), inspecting a variable, the
  editor's compile, the browser.
- The workspace's 「モジュール」 menu and the tools' confirm menus open at
  the mouse; the route's click positions are read off the screens
  (POS in psi/cil.py).
- The inspector does not start (above).
