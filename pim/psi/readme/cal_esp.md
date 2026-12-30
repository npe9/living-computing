# CAL in ESP (cal_esp): the tenth SIMPOS-only application (2026-12-10)

CAL ("Contrainte Avec Logique", version 2.12; IFS No.19,
`kbms-clp/simpos/cal-esp.tar.Z`, ICOT 1992) is a sequential constraint
logic programming language on PSI-II/III under SIMPOS 7. It has four
solvers: algebraic (Buchberger), Boolean, linear (simplex) and set. It
keeps the history of constraint sets as a context tree.

- Code: `psi/cal_esp.py` (compile, install, run, report). The stand-ins are
  in `psi/standin/`.
- Test: `psi/test_cal_esp.py`. Injections: `tools/injections/cal_esp.json`.
- The archive is read in memory only. Nothing from it is in the
  repository. The test pins ASCII fragments and counts. Without the
  archive on disk, the session tests are skipped.

Labels as in `tools/agent_rules.md`.

## Why CAL and not KWIC (No.47)

The brief offered KWIC on ESP (census row 27 missing, 19 built-ins, 479
refused, 33 other goals) or CAL (30 missing, 24 built-ins, 40 no-method).
CAL is far cheaper once the archive is split (MEASURED 2026-12-10):

- the archive holds two programs: `cal2.12/`, the CAL processor, and
  `deb2.12/`, the CAL debugger, a second system menu item (INSTALL 12, 15).
  The census row counts both.
- `cal2.12/` alone is 40 ESP files and 45 classes. espc compiles all of
  them: 0 dropped, 0 failed, 3 refused. It names 5 missing SIMPOS classes
  (interpreter, messenger, with_character, with_default_mouse,
  with_mouse_scroll) and 3 built-ins lacking (cut_and_fail/0, new_atom/1,
  unify/2). Most of the row's 30/24 is the debugger's (debugger_*,
  kl0_compiler, esp_compiler, purs_builtin, pcb/3, code/3, ...).
- KWIC's 479 refusals include 92 `member/2`, 48 non-ground macro-bank
  rules and 33 user macros. It also needs its 11 MB text database.
- No compiled code is held for either app (the tar listings: sources,
  manuals and READMEs only), so both would be espc over held source.

The census row is left as it is (the whole archive). Narrowing it to
`cal2.12/` is open decision 2.

## Verdict

**RUNS-MATCHES on the manual's printed answers, from the system menu to
`halt.`** (users_manual.tex ch. 3 and ch. 7 "Examples", HELD). Past it,
`--route contexts` runs 4.4.1's context commands (RUNS-NO-ORACLE; "The
contexts route" below).

- "CAL" in the system menu opens the CAL window, titled `CAL ver2.12
  (solver: alg)`, with the prompt `?-` (Fig. 2). It also opens the context
  tree window and the current context window.
- Fig. 1's goal `alg:x^2+y^2 = 2.` is answered `y^2 = -x^2 + 2`, then
  `? `, then ` 0msec yes`. The current context window shows `Current
  Context(no1)`, `Query : alg:x^2+y^2=2`, `Result : add` and the
  constraint. Fig. 1 prints `x^2 = 2-y^2`: the same constraint solved for
  the other variable (below).
- `solver(smplx).` (ch. 3 "Changing the constraint solver") retitles the
  window `(solver: smplx)` and answers `yes`.
- The ch. 7 linear-solver session, goal by goal:

  | Goal | Printed (manual) | This run |
  |---|---|---|
  | `smplx:y=< -x+5, smplx:9>=x+3*y.` | `yes` | the slack form `x = -3/2*'$VAR'(1)+1/2*'$VAR'(2)+3`, `y = ...`, `yes` |
  | `smplx:max(x+2*y).` | `max = 7`, `y = 2`, `x = 3` | `max = 7`, `x = 3`, `y = 2` |
  | `smplx:max(2*x+y).` | `max = +inf` | `max = +inf` |
  | `smplx:min(x+y).` | `min = -inf` | `min = -inf` |
  | `smplx:max(x+y).` | `max = 5`, `y = 5-x`, `-3+x >= 0` | `max = 5`, `x = 1/2*'$VAR'(2)+3`, `y = -1/2*'$VAR'(2)+2` |

  The last row is the same answer: with the slack variable `$VAR(2) >= 0`,
  `x + y = 5` and `x >= 3`.
- `halt.` (Fig. 3): "all windows created by CAL system are varnished".
  The CAL process exterminates itself (control.esp goal/1). That is where
  the run ends.

Differences from the printed pages, all listed:
- the order of variables. Our `y^2 = -x^2 + 2` is Fig. 1's `x^2 = 2-y^2`
  solved for the other variable. The answer lines list `x` before `y`.
  Both orders come from the atom numbers that get_atom_token/3 gives
  (decision F6-9: kl0's interning order).
- the manual's first linear goal starts `smplx:clear,`. The held
  `smplx212.slv` has no clear/4 (FINDING 1), so the route leaves it out.
- the held 2.12 code prints the slack form after each answer and writes
  `? ` before `yes` (control.esp exe2/3). The manual's transcript shows
  neither, so it is of an earlier CAL.
- `0msec` everywhere: there is no clock (the stop_watch stand-in).
- the window places and sizes are OURS. The manual's user sweeps each
  window with the mouse; no sweep is modelled for these windows (below).
- the context tree window draws its nodes as short dashes, without their
  names (FINDING 3).

## FGCS'88 demonstration 5B (2026-12-27)

The oracle is `88jDEMO05b.pdf`, folios 5B-2 to 5B-4 (CAL 0.1; the held
program is 2.12). `psi/cal_esp.py run --route fgcs88` types the printed
programs' goals. **RUNS-MATCHES on all five printed goals.**

| goal | printed | this run |
|---|---|---|
| horse and man | m = 3, h = 1 | m = 3, h = 1 |
| constrained extremum | x = y = a/2 | y = 1/2*a, x = 1/2*a |
| crossing circuit | y = a, x = b | x and b one variable, y and a another |
| ones-counter, forward | y1, y2, y3 = 0, 1, 1 | 0, 1, 1 |
| ones-counter, backward | x1 .. x5 = 1 | 1, 1, 1, 1, 1 |

0.1 to 2.12: `[-'ham.cal'].` is `["ham.cal"].`; `L=R:alg` is `alg:L=R`; a bare
`=` needs `alg:`; `solver(bool).` comes before a Boolean goal.

FINDINGS, both on the page: 5B-4's listing has `I2` where the circuit needs
`I12` (the CESP CAL's count.cal has `I12`; as printed the program answers
y2 = 0, against the page's own y2 = 1). 5B-2 lists `horseandman` and calls
`horse_and_man`.

## The run

`python3 -I psi/cal_esp.py run [--png DIR] [--report]`, about 8 s.

1. Install (INSTALL, HELD): `cal2.12/` in `me:cal>cal_src`, `cal.init`
   as `me:cal.init`, every class compiled into the package `contrainte`.
   login.com gets `package :- contrainte .` and the item `{"CAL",
   contrainte##cal}` (HELD line, OURS place). `font:kanji_cal.font` is not
   held, so kanji_16's file is entered under that name (OURS).
2. The system menu, then "CAL".
3. A left click in the CAL window (OURS). The manual says the keyboard
   cursor moves into the CAL window; this model selects the window shown
   last, the context tree's. The click is below the context pane, which
   sits over the CAL window's upper left (both at the default place).
4. Each goal is typed and RETURN pressed. CAL then writes `? ` and reads
   a key: `;` asks for another solution (ch. 3 "Goal Sequence"). RETURN
   ends it (OURS key choice).
5. `halt.`

## The contexts route (F6 eleventh milestone, 2026-12-12)

`run --route contexts` goes past `halt.` into users_manual.tex 4.4.1,
"Operations on contexts through CAL window" (HELD prose; no printed
transcript, so RUNS-NO-ORACLE): Fig. 1's goal, a second algebraic goal
`alg:x+y=3.` (OURS input; answered `x^2 = 3*x - 7/2`, `y = -x + 3`,
context no2), then `retrieve.`, `context(no1).`, `save("ctx").`,
`all_clear.`, `load("ctx").`, `context(no2).`, `halt.`

- `retrieve.` stopped at `unbound argument: symbolizer get_atom_string/3`:
  the held clause (control.esp:324-328) first asks the string of a
  variable that occurs nowhere else. **Decision F6-18 (INFERENCE):** an
  unbound atom fails, as a string, an integer or a structure does
  (owner decision 2026-12-12: fail); CAL
  answers ` no` (get_term/3 :248-250) and goes on. Rival: an exception
  (`kl0.SYMBOLIZER_UNBOUND_REFUSES`), which SIMPOS's top-level catcher
  (:catch "Return to top level", :229) would also survive. Either way
  `retrieve` shows no terms on the held 2.12: FINDING 5.
- `context(no1).` answers `true`; the manual's `context(``no1'')` (a
  string) answers ` no`, since exe/4 asks the atom's string (:293-298).
- `save("ctx").` writes `{alg, Tree}.` with putt/2; `all_clear.` answers
  `true` and leaves the root; `load("ctx").` stopped at the reader
  (`expected ')', got '^'`): gett/2 with no operator pool read with the
  login files' three operators. **Decision F6-19 (INFERENCE):** a file
  that does not read that way is read with the system operators
  (esp_reader.SYSTEM_OPS, the ESP manual's table) before it is refused;
  only files refused before read differently (`kl0.INPUT_SYSTEM_OPS`).
  load then answers `yes`, the tree is drawn again (11 drawings, as
  before the save; 12 until 2026-12-27, a fault of kl0's, METHOD_CUT; the
  tree read back is the tree written, term for term) and `context(no2).`
  answers `true`.
- Pinned by test_cal_esp.Contexts; screen `cal_esp_12_contexts_load.png`.
- Not driven: 4.3.2 file input (needs a `.cal` file; Fig. 4's `source`
  is not held), the context tree window's menu (4.4.2; the nodes are
  dashes, open decision 1), close/open/clear.

## FINDINGS

1. **The manual's linear example does not run as printed on the held
   code.** `smplx:clear` is not a method of `smplx212.slv`. Its class
   methods are init, positive, negative, max, min, normalize, cprint and
   constr. The transcript also lacks the `? ` prompt and the slack form
   that the held 2.12 code writes. So the transcript is of an earlier CAL.
   **Confirmed 2026-12-28** by the CAL 1.4 manual (TM-964, 1990): `smplx:clear`,
   `smplx:interval` and `smplx:get_result` are there (PDF p65), and the same five goals
   are its worked example (p67). Its last answer is `y = -1/2*'$SLACK'(2)+2`, `x =
   1/2*'$SLACK'(2)+3`: the held 2.12 gives the same form with `'$VAR'` for `'$SLACK'`,
   while the 2.12 manual prints `y = 5-x`. Read, not run: 1.4's program is not held.
2. **One held call is a named-class send:** `standard_popup_menu:create(
   Class, [items_list(Items)], Menu)` (ccmenu.esp:37). context_control_menu
   overrides create/3 and calls its nature's create/3 on its own class.
   Since decision F6-7 (2026-12-11) espc compiles it as a send naming
   the class and kl0 runs that class's combined method, so ccmenu.esp is
   compiled as held. Until then the driver rewrote the call to a selector
   of its own and modelled it (OURS, removed).
3. **The context tree draws its nodes as dashes.** as_tree_menu's
   set_font/2 `after` demon sets the node size in characters. It runs from
   `:initial_set(Window, font(Font))` (grmenu.esp:26), the window creation
   protocol's per-option call (TM-125). basic_window.esp's create/3 does
   not send initial_set/2 for its options. So the node sizes stay 0 and
   the names are not drawn. Not stood in; open decision 3.
4. **A failure-driven loop undid a binding that another process
   needed.** CAL's top level (control.esp get_term_forcatcher/2, `repeat
   ... T == halt`) runs `:redisplay(ContextTree)`, which puts `{W, W,
   mouse#m, redisplay, 0, 0}` in the context pane's buffer. W is a
   variable bound to the pane. The loop then fails back and unbinds W.
   The context tree's process reads the entry afterwards and finds W
   unbound. On the PSI, a bound variable put in a structure is its value
   (OURS reading). Since decision F6-8 (2026-12-11) kl0's unify_value
   stores the value in a structure it builds, so the entry keeps W; the
   as_superior input_data/6 freeze/melt copy that stood in until then is
   removed.

## Stand-ins and models added (all additive)

| Where | What | Label |
|---|---|---|
| `psi/tools_simpos.py` (master's) | `catch/5`: the goal run, no throw (the shell agent's model of the same held form; this branch's stand-in clause was dropped at the merge) | INTERPOLATED |
| `standin/basic_window.esp` | `get_inside_pixel_size/3`: the inside in dots (scawin.esp:196-198) | INTERPOLATED |
| `standin/basic_window.esp` | option `size(manipulator)`: 0 x 0, no sweep, so the program's minimum applies (ctree.esp:90-104; manual ch. 3 steps 1-3). `position(manipulator)` stays ignored: placing it at the mouse moved KNOV's windows (test_knov, MEASURED) | INFERENCE |
| `standin/standard_io_window.esp` | `get_position/3` of a top window not drawn yet: the option's place, or the mouse for `manipulator` (cwindow.esp:33-45; ch. 3 step 4) | INFERENCE |
| `psi/cal_esp.py` | context_window `get_parsing_operator/2`, `set_parsing_operator/2`: an OURS class keeps one operator_pool per window, made at the first ask (cwindow.esp:50, :61). A slot in the shared standard_io_window lengthened the shell debugger's inspector (test_simpos_shell, MEASURED) | INTERPOLATED |
| `standin/standard_editor.esp` | `move_to_input_position/1`: the point to the buffer's end (ccwindow.esp:29-31) | INFERENCE |
| `standin/pmacs_window.esp` | `read/2`: the next key, as getc/2 (control.esp exe2/3) | INTERPOLATED |
| `standin/as_superior.esp` | `input_data/6` puts its entry (the freeze/melt copy removed by decision F6-8) | INTERPOLATED |
| `psi/kl0.py` (F6) | `get_atom_token/3`: the atom's interning number (decision F6-9; was this driver's model) | INFERENCE |
| `psi/espc.py`, `psi/kl0.py` (F6) | the named-class send (FINDING 2; decision F6-7; was this driver's rewrite and model) | OURS encoding |
| `psi/cal_esp.py` | tree_menu `clear/1` model: grmenu.esp's `before` demon, then an OURS primary that drops the drawings and redraws (astree.esp draw_tree/2) | INFERENCE |

tree_menu's clear/1 is modelled in the driver, not in as_graphics. In
as_graphics it would be a second primary beside as_output's clear/1 in
every essential window, and ESP ORs primaries (TM-388 §3.4). GOG's
board then backtracked into it and its route ran ten times slower: 12 s became
130 s, and test_gog_esp timed out (MEASURED 2026-12-10).

as_graphics copy/9 (scawin.esp redisplay/1's block copy from the world
window into the view) is master's, from ICOTEXT: the destination's
drawings become the source's inside the block, moved. This branch's own
copy/9 was dropped at the merge.

No new SIMPOS class was needed on this route. The five missing classes
are not sent to: with_mouse_scroll and with_default_mouse are natures
whose methods the route never reaches, and messenger, interpreter and
with_character are on other paths (a right click on a tree node, the
debugger, the file menu).

5. **retrieve shows nothing on the held 2.12.** control.esp:324-328's
   first goal asks the string of a fresh variable, so the clause fails
   (or raises) before `:retrieve(TREE, Terms)`. The manual (4.4.1)
   describes it working: the held code is newer or older than the page,
   as FINDING 1.

## kl0.py questions: decided (2026-12-11)

The three questions this page asked were decided under "do recommended"
and done by F6's ninth milestone (docs/pu_fast_plan.md F6-7..F6-9;
ref/psi3/README.md "Ninth milestone"): F6-7 a send naming the class
(`Class:m(Recv, ...)`, espc's tag-02 selector cell, kl0 runs the named
class's combined method with Recv), F6-8 a bound variable put in a
structure is stored as its value, F6-9 get_atom_token/3 is the atom's
interning number. The driver's three workarounds are removed and
test_cal_esp passes unchanged. kwic_esp's census `Class:m()` refusal now
compiles too.

F6's tenth milestone (2026-12-12) gave espc new_atom/1 (blt 18, the
existing INFERENCE row) for KWIC's question 4. contrainte##graph
make_database/1 (2 refused clauses, off the route) now compiles, so
cal2.12 compiles with no refusal (test_cal_esp test_compile 2 -> 0). The
run is unchanged.

## Open decisions (recommendation first)

1. **The context tree's node names** (FINDING 3). Recommended: have
   basic_window create/3 send initial_set/2 for each option the class
   answers, then initial_set_default/1 (TM-125's creation protocol). That
   touches every window, so the full suite decides. Alternative: leave the
   tree drawn without names.
2. **The census row.** Recommended: keep counting the whole archive, and
   add a note that `cal2.12/` alone is 5/3 (this page). Alternative: an
   `ONLY` entry for cal_esp, as MENDELS has. That would hide the debugger,
   which INSTALL makes part of the app.
3. **The CAL debugger** (`deb2.12/`, the second menu item; see "The CAL
   debugger" below). Since 2026-12-27 `:create(#interpreter, ...)` runs
   ([`interpreter_gc.md`](interpreter_gc.md)); it now stops at
   `dummy_debugger`. Before, it stopped at the interpreter.
   Recommended: reconstruct the class interpreter (REC-S6, CLS-interpreter)
   next, as CHAL, kwic and cil need it too; then pcb/3, code/3,
   predicate_call/4 and the other built-ins in the list below, which are
   kl0 questions. Alternative: an OURS interpreter just for the debugger.
4. **Window sweeps.** The manual's user sweeps the CAL, context tree and
   current context windows. Recommended: keep the OURS places (no sweep
   modelled). Alternative: a coordinator sweep for any `manipulator` window
   (shared coordinator change).

## Screens

FGCS'88 demonstration 5B: cal_esp_13_fgcs88_cross, 14_fgcs88_count.

`docs/simpos/screens/cal_esp_N_STAGE.png`, from `run --png`:

| # | Stage | Shows |
|---|---|---|
| 1 | menu | the system menu with CAL |
| 2 | cal | the CAL window `CAL ver2.12 (solver: alg)` with `?-` (Fig. 2); the context pane (context tree and current context) over its upper left, at the default place |
| 3 | select | the CAL window selected |
| 4 | fig1 | (the CAL window selected and in front; the context pane behind it) `alg:x^2+y^2 = 2.` answered `y^2 = -x^2 + 2`; Current Context(no1) |
| 5 | solver | `solver(smplx).`, `yes`, the title `(solver: smplx)` |
| 6 | smplx_constr | the two constraints in slack form |
| 7 | smplx_max1 | `max = 7`, `x = 3`, `y = 2` |
| 8 | smplx_max2 | `max = +inf` |
| 9 | smplx_min | `min = -inf` |
| 10 | smplx_max3 | `max = 5` |
| 11 | halt | every CAL window gone (Fig. 3) |
| 12 | contexts_load | `--route contexts` (F6 eleventh milestone), stage load: retrieve's ` no`, context(no1)'s `true`, save, all_clear's `true`, load("ctx")'s `yes` |

## Pins moved (row by row against master 795c71ae's stand-ins, 2026-12-11)

- `psi/test_csp.py` test_totals goes from 11,160 to 11,177 rows. There
  are 17 new rows, all pimmcsp classes inheriting the new stand-in
  methods, and none is gone:
  - get_inside_pixel_size/3: 12, success;
  - read/2 (3) and move_to_input_position/1 (2): refused at a
    slot-constant receiver.

  4 rows changed. csp_eyecon get_position/3 now succeeds, and three
  pimos_local_login_requester rows pass it and stop at directory
  retrieve/3. The outcomes are 3,924 / 1,391 / 5,801 (success +13,
  refused +4). The categories move by run +13, artefact +5, files +3,
  standin -4. Master's 11,160 was reproduced exactly with master's five
  stand-in files swapped in.
- `psi/test_espc.py`: the FEP census goes from 1,682 to 1,684 rows. The
  2 new inherited rows are pimos_window read/2 and pimos_window_editor
  move_to_input_position/1. Both are refused at a slot-constant receiver,
  so refused is 502 and the slot-constant count is 266. With the recipes
  (test_step3f), move_to_input_position/1 succeeds and read/2 waits for a
  key: 958 / 320 / 388, and 'would suspend' is 44. test_step3i's forward
  census is 1,684.
- No other pin moved.

## Injections

`tools/injections/cal_esp.json`, run with `tools/inject_run.py`
(2026-12-11): 10 injections, all caught; the observed failure sets are the
file's `expect` lists and `psi/test_cal_esp.py`'s header. Every stand-in
and model in the table above has one. `input_position_missing` and
`pmacs_read_missing` are caught only by the route's pins.
`tree_clear_keeps_drawings` is caught by the context tree's drawings
count, 7 -> 3 at `solver(smplx).`.

## The CAL debugger (2026-12-13)

`python3 -I psi/cal_esp.py run --route debugger` installs CAL with INSTALL
steps 4 and 12 (HELD): `deb2.12/` (all files but install.esp, whose
include/1 lines name the rest), compiled into contrainte by espc:
33 classes, 0 dropped, 0 failed. Step 15's second item, `{"CAL debugger",
contrainte##cal_debugger}`, goes into login.com after CAL's. The other
routes do not install it. Screens (`--png`): `cal_debugger_1_menu.png`
(the system menu with both CAL items) and `cal_debugger_2_cal_debugger.png`
(after the choice: no window yet, the process stopped).

It needed seven classes that are not held. They are reconstructed as
stand-ins from their deb2.12 call sites (INTERPOLATED; bodies OURS):

| class | call sites | what the stand-in does |
|---|---|---|
| debugger_gate | init.esp:693-714, :414-417 | slots target and gate, set/3 and get/3 |
| debugger_recorder | break.esp:18-21, :108-123 | save/3 and restore/2 keep debug_mode (INFERENCE) |
| debugger_stop_watch | cm.esp:1185-1255 | start/2, stop/3 and start_stop/3, the debugger's measure (OURS units) |
| debugger_error | dmenu.esp:555, winpar.esp:264 and 9 more | raise/4 and raise/5: the error window, Continue (fails) or Kill |
| debugger_error_with_retry | winpar.esp:266-268 | raise/4: the error window, Retry (succeeds) or Kill |
| as_debugger_goal_input | io.esp:23 | empty: nothing is reached |
| as_debugger_input_buffer_processing | io.esp:24 | empty: nothing is reached |

process `catch_for_specified_throw/6` (deb.esp:148) is added to
standin/process.esp in tag_catch/6's form (INTERPOLATED; no throw).

**The stop:** choosing `CAL debugger` runs cal_debugger's goal to
`create_interpreter/1`, `:create(#interpreter, Debugger, Interpreter)`
(deb.esp:212), and it stops at `simpos##interpreter:create/3`. The class
interpreter is not held (CLS-interpreter, REC-S6). After it the code
would reach built-ins espc refuses: system_register/2 (5 uses),
trace_on/0 (2), and pcb/3, code/3, set_system_register/2,
predicate_call/4, overridden_method_call/4, set_slot/3,
code_position/4, module_element/3, apply/2 and location/1 (1 use each).
The `ascii#` constant macro (4 uses) has no value table. Another 61
locals that call those are refused too. Also missing: debugger_indicator,
as_debugger_heap_indicator, debugger_variable_with_name, dummy_debugger,
kl0_compiler, purs_builtin, trace_exception_handler,
standard_temporary_multi_select_menu and
standard_temporary_scrolling_menu (a shared stand-in since 2026-12-26,
EUODHILOS; not re-run for the debugger here).

Tests: `test_cal_esp.py` classes Debugger (3) and DebuggerUnits (5);
7 injections, all caught (its header).

