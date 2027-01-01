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
  typed route's), `cil_tools_7-20` (the `tools` route; since 2026-12-18
  the tracer's end and the inspector's start and end are cil_tools_9 to
  cil_tools_14, the editor's screens 16-20, 11-15 before, and
  cil_tools_10_raise is cil_tools_10_select_1) and `cil_ginspector_7_graphic_inspector`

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

**The LTB manual's examples (2026-12-28): RUNS-MATCHES.** TM-756's CIL volume (CIL 3.6, 1989) prints about fifty goals with their
answers (PDF pp.55-57, 115-120). The route `manual` types 51 of them at `CIL>` of the held CIL 4.0
(`test_cil.py` Manual): 49 answer as printed, and two (subpat's and frontier's lists) give the printed elements in another
order (the held code, 4.0 against 3.6).
- `freeze(X, print(ok)), print(1), X = f(M), print(2), M = 1` writes `1ok2`, and `when` writes `12ok`: when a hook
  runs, OURS in kl0 until now, is PRINTED.
- **Two gaps of ours it found:** a CIL goal that sends a method (`print/1` does) stopped, because espc refused the held kl0##builtin's
  method_call/3 (its built-in `$$call_method/3` has no known opcode; the held comment says it is refute/3) and read a method head under
  ` `` ` as a method of that name. 78 predicates of kl0##builtin are refused now, 103 before.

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
classes (spec_es 53: the OURS cil_bind_hook is gone) and 113 refused.
Since 2026-12-18 (code/3 and location/1, "The inspector" below): 103, and
since 2026-12-28 (method_call/3 and its callers): 78; since 2026-12-31
(number_to_integer/2, number_to_single_floating_point/2 and set_pcb/3, the
census built-ins, `docs/gaps.md` BLT-*): 74; since the census built-ins' kl0 rows (later
on 2026-12-31, `readme/espc.md`): 1, bus_reset/0 (no opcode known).  The 74 were all in kl0##builtin: this capsule wraps ESP's built-ins one by one for SPEC
programs, and the refused ones are the machine built-ins espc has no opcode
for (apply/2, the register, page-map, process and byte I/O built-ins ...)
and their callers.  Each has a line in `docs/census_builtin_rows.tsv`:
the instruction the held mnemonic table names for it, the kl0_opcodes.tsv
row it needs.  spec_es##inspector_body's 8
(code/3 and its callers) compile now.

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
  (a probe recording read/2's answers, 2026-12-16).  Since 2026-12-18 the
  tracer ends and its window is killed (「ウインドウが消えて」); "The
  tracer's end" below.
- **Editor** (editor.tex §エディタの起動と終了; screens cil_tools_16_spec_ds
  .. cil_tools_20_editor_yes; 11-15 before 2026-12-18).  It opens (エディタ(8), the command menu コンパイル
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
- **Inspector** (inspector.tex §インスペクタの起動と終了): since
  2026-12-18 it starts, with the three windows the manual names (ディスプ
  レイ・メニュー, メモリ・メニュー, コマンド・メニュー: 終了 WBより WBへ
  状態 メモリの削除), and 「終了」 then 「はい」 kill its windows; "The
  inspector" below.
- **Browser**: not run (spec_ds's selection menu has it; no step taken).

Test: test_cil.py Tools (the `tools` route, one install, about 6 minutes
alone).  Before each tool after the first the route clicks the
coordinator's empty part (OURS steps select_1, select_2: the first click on
a window not selected only selects it).  Until 2026-12-18 the step (then
`raise`) also brought the coordinator over the tracer's window left
drawn.

### The trace of a(X) (2026-12-27)

**RUNS-MATCHES the manual's printed trace** (tracer.tex
§トレース・コントロール・モデル): `--route trace`, about 8 minutes, screens
cil_trace_*.

1. spec_ds → editor: the manual's program typed, 「コンパイル」 clicked, the
   file name the editor offers accepted. The held SPEC compiler makes the
   module test/a. OURS: the line `:-define test.` first; without it the held
   compiler says 「モジュール名(test/a)が不正です」.
2. spec_es → tracer: 「トレース」 → test → `a` (shown black) → 「実行する」;
   「ゲート」 → イクスパンド on (off by default, as the manual says; its
   listing shows ECALL) → 「終了」.
3. spec_es → workspace: the environment cil, 「使用する」 test/a, and the goal
   `a(X).`; then `c` (child) at every leash point, 16 of them.

Every line of the manual's listing comes, in its order, from
` 1  HCALL (H1  test/a  10)>  a(A)` to `BEXIT one(1)`, the demon
`integer(X?)` made by DGEN and run at level 3 inside HCALL one(1); the
workspace answers `X => 1`, 成功 (the manual's `yes`). Two differences:

- two more ECALL/EEXIT pairs, `true`, the expansion of a head with nothing
  to expand; the manual's listing leaves them out;
- variables are named by the window (A, not X).

`integer(X?)` is written with CIL's own postfix operator, which the held
tracer gives its goal window (operator_tool add_operator/3): a Pmacs
window's putf/3 writes a term (`\q`) with the window's operators, as putt/2
does (2026-12-27; `'?'(A)` before).

What it needed (each labelled in place): the stand-in
scrolling_on_off_menu (new, for the modules' on/off menu); pmacs_window
read_with_prompt/3 in a window's inferior form (the editor asks the file
name; refused before; its echo area is not drawn, OURS gap); in psi/cil.py the
editor's models, as_menu_input leaving an on/off menu's reading to
as_on_off_menu, see_buffer/2, unhook_reader (the traced program suspends the
tracer's process before it reads a leash command, es_trc.esp change note 33,
so a key wakes the reader that can run) and nameless_class_id.

### The tracer's end (2026-12-18)

Cause: the held loop (es_trc.esp:145-162) is `get_tracer_command(...),
( Read_command \== exit, ... ; :yes(Confirm_manager, exit, spec_es), !,
fail ; true ), !, command_loop(Tracer)`, then `command_loop(_) :- !;`, and
goal/1 `command_loop(Tracer), :kill(Tracer!tracer_window)`.  The
disjunction is a local $or$ (espc's form, KNOWN-PLAINTEXT), so its `!,
fail` (pmi d5) fails the $or$ and falls back to the newest alternative left
before it: in the held design command_loop/1's second clause, which ends
the loop.  Here two alternatives lay in between, both left by OURS
stand-ins in get_tracer_command/2's `:show(Goal_window)` (a probe of the
choice-point stack at the d5, 2026-12-18): (1) the goal window's combined
show/1 has two primaries, both stand-ins (pmacs_window.esp through
with_pmacs_window, basic_window.esp through inferior_window), and a
combined method ORs its primaries (TM-388 §3.4, PRINTED), so the second
was an alternative; (2) as_superior.esp appended/3, called with a list
given, left its second clause as one.  The fail landed in (2), then (1),
which showed the window again and read the next command.  Only (1)
matters: (2)'s second clause fails at once on retry (the injection
appended_no_cut is not caught), so its cut is hygiene, not the fix.

Fix: (1) for this session the goal window's show/1
runs its first primary only (psi/cil.py show_once; INFERENCE: SIMPOS's
show/1 is one method, as the held loop needs); (2) as_superior.esp's list
helpers (appended/3, reversed/3, without/3) cut in their first clauses
(OURS helpers, always given the list: no answer changes).  Now 「はい」 fails the
$or$ to command_loop/1's second clause, goal/1 kills the tracer window
and the program ends (the run stops with no process ready, its process
ended).  Screen cil_tools_9_tracer_yes: the coordinator, no tracer.

### The inspector (2026-12-18)

Cause: spc_ins.spec is `:-use spec_es/inspector_body.` and `goal:-goal.`,
the tracer's text; the held SPEC compiler made the tracer's goal/0 a call
of tracer_body's goal/1 (`get_object_from_compiled/4` then refute/3) but
the inspector's a jump to itself (`spec_es##inspector` local goal/1, `61
00 ff fe`, a listing of the catalogued class): inspector_body's goal/1 was
refused at compile, so the used module did not export it.  It was refused
through is_type/3 (es_ins.esp:572-597), whose `code(Obj,_,_)` and
`location(Obj)` had no opcode.

Fix (espc, kl0, kl0_opcodes.tsv): code(X, Y, Z) compiles to `Y = 0` and
code/2 (HELD SOURCE: cil src/cil_kl0.esp:67, in its list of what "The
followings are converted by esp compiler", `code(X,Y,Z) ->
unify(Y,0),code(X,Z)`); code/2 is blt 07 and location/1 blt 0a, two new
INFERENCE rows (the held microcode's mnemonic table, asm/pu_sysinit.py
--mnemonics: 107 CODE? and 10a LOC?, among 100 ATOM? .. 10d OBJ?, the type
tests; no held cell has either, MEASURED over the eleven held packages).
kl0: code/2 succeeds on a code reference or a class's code (program-e.tex
:1083, "Code is a data type used to manage the program"), location/1 on a
location, else each fails.  Then the inspector starts, past one more
model: set_max_length/2 and set_max_depth/2 on its string buffer (a
standard_io_buffer; es_ins.esp:69-70), succeed as on a pmacs window.  Its
frame window shows the display menu, the memory menu and the command menu
(終了 WBより WBへ 状態 メモリの削除), and 「終了」 then 「はい」
(inspect_flow(exit, ...), es_ins.esp:121-125) kill the message window and
the frame window.  Screens cil_tools_12_inspector, cil_tools_13_
inspector_exit (the confirm menu 終了する はい いいえ), cil_tools_14_
inspector_yes.  Nothing is inspected yet (the manual's examples start
from a goal's variables in the workspace, sent through the whiteboard).

## Tests

`psi/test_cil.py`: Units (complement, absolute_cut, code/3 and
location/1), Shared (the reader,
unsuppress, macro_constant, two_three_tree, hash_set and character),
BindHook (bind_hook/2 on small classes, no archive), Session (the
`session` route once, about 5 minutes: the MESSAGE lines and the MESSAGE
window's fit, the catalogue and its refusals, the coordinator's capsules,
the workspace's text from the clicks and the stop), Tools (the `tools`
route once) and Trace (the `trace` route once). Injections, OBSERVED: the test file's header.

Injections, OBSERVED 2026-12-16: 16 more in tools/injections/cil.json
(bind_hook 8 on BindHook, the click and the MESSAGE window 4 on Session,
the tools 4 on Tools), all caught; the failed sets are in the test file's
header.  Injections, OBSERVED 2026-12-18: all 35 re-run, all caught (six
new: code/3's rewrite, blt 07, the code/2 and location/1 rows, the string
buffer's set_max models, show_once; Units 2, Tools 4); several earlier
sets widened by the new Tools tests, as the header lists.
Injections, OBSERVED 2026-12-27: 45, all caught, ten of them new on Trace
(the route's steps, the new stand-in and psi/cil.py's five models).

## Open

- (Closed 2026-12-16: bind_hook/2, the command menu click, the MESSAGE
  window; "CIL follow-ups" above.)
- bind_hook/2's held hook predicate ends `6f 08` and blt 8c (endBHKH), with
  no row; espc's ends with proceed, and the wake-up is OURS (kl0
  wake_hooks).  A second held witness of the code-reference vector form
  would settle the shared-variable vector (INFERENCE).
- (Closed 2026-12-18: the tracer ends on 「はい」, the inspector starts
  and ends; above.)
- The editor's window stays drawn after its process dies: SIMPOS's
  release of a process's resources is not modelled.
- (Closed 2026-12-27: tracing the manual's `a(X)`, and the editor's
  compile; "The trace of a(X)" above.)
- The tools past their first window: inspecting a variable (from the
  workspace through the whiteboard, 「WBより」), the browser.
- What a combined method does when the caller fails back into it (TM-388
  p.43 prints the primaries as alternatives; gog_esp's open decision 8):
  the tracer's gate menu is a second held program that needs the first
  primary's answer to be the only one (psi/cil.py as_menu_input).  Owner,
  2026-12-27: the printed OR stays the default here. `cloud/integrate-2`
  has settled it since from held packages (a cut in a primary drops the
  other primaries, kl0.METHOD_CUT); as_menu_input's guard is harmless
  there.
- The workspace's 「モジュール」 menu and the tools' confirm menus open at
  the mouse; the route's click positions are read off the screens
  (POS in psi/cil.py).
