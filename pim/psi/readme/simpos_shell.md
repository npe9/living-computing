# The SIMPOS shell and debugger, rebuilt from the held manuals (2026-12-10)

SIMPOS's shell and debugger are lost. This step rebuilds both as programs
on our SIMPOS (kl0 with the stand-ins), from what the held manuals,
reports and install texts print (`docs/simpos/subsystems/shell.md` §5.3,
§5.4, §6.1), under the owner's rule of 2026-11-27 (lost SIMPOS
applications may be reverse-engineered from the manuals held, labelled).
Every method carries its grade: RECONSTRUCTED-FROM-MANUAL (the page it
follows), INFERENCE, or OURS.

Files: `standin/shell.esp`, `shell_window.esp`, `shell_stream.esp`,
`shell_command.esp`, `error_window.esp`, `inspector.esp` (new);
`standin/debugger.esp`, `as_program.esp` (additions); `simpos_shell.py`
(the models, the error hook, the two sessions); `test_simpos_shell.py`;
`tools/injections/simpos_shell.json`. Shared files touched, additively:
`apps_simpos.py` (three lines: it installs simpos_shell's models, since
only kl0.py lists model modules and kl0.py is not edited here),
`fep_bridge.py` (`PsiSide.run` asks `m.error_hook` before ending a run),
`run_tests.sh`.

    python3 -I psi/simpos_shell.py run shell|debugger [--png DIR] [--report]
    python3 -I psi/test_simpos_shell.py              # about 4 s

## The shell

Started from the system menu's `shell` (the held login.com's
`{"shell", simpos##shell}`). A window `shell_1` (INFERENCE: §4.4's
counter), the prompt `$ ` (TM-786 p5, PRINTED). Commands:

| typed | does | grade |
|---|---|---|
| `call Pkg##Class`, `call class` | makes the class's program and runs it in a new process with the shell's window as its standard input and output; the shell waits for its end | RECONSTRUCTED-FROM-MANUAL TM-786 p5, cil INSTALL:18; the process and the wait INFERENCE (§5.1 row c, §7 item 9) |
| `alias Name pkg##class.` | binds a command name for this shell | RECONSTRUCTED-FROM-MANUAL kwic-esp INSTALL:91-99 |
| `Name args ... .` | runs the class bound by `alias` or by the login file's `shell_transient` (kappa2 login.com:87-101) | RECONSTRUCTED-FROM-MANUAL; an alias before a transient INFERENCE |
| `+s`, `-t 16`, `&source p`, `{ file` | the arguments as get_arguments/2 delivers them: `"+","s"`, `"-","t","16"`, `"&","source",p`; `{ file` the standard input | USAGE (kappa2 LDTPR.SHELL:80-88, kwic v2_tool.mac:82-89; shell.md §3.3); `{` INFERENCE |
| final `.` | optional (TM-786 and cil print none, kwic one) | INFERENCE |
| `help`, `alias` alone | lists the commands, the names bound | OURS (no other built-in is held, §5.3.5) |
| unknown class / name / file | `Class C does not exist.`, `Command N does not exist.`, `File F does not exist.` | OURS (after pimmcsp's text, §6.2) |

The command program: the held kappa2 `kappaLDT_process`
(`utility/tool/LDTPR.SHELL`, compiled by espc into `kappa`), the one held
.SHELL program whose own output with bad arguments is printed in its
source: `loading [-t NUM] [-s NUM] TableName` (LDTPR.SHELL:35).
The session (`simpos_shell.script('shell')`), as the window shows it:

    $ call kappa##kappaLDT_process
    loading [-t NUM] [-s NUM] TableName
    $ loading
    loading [-t NUM] [-s NUM] TableName
    $ alias ld kappa##kappaLDT_process.
    $ ld -t 16.
    loading [-t NUM] [-s NUM] TableName
    $ call simshow##simshow
    Class simshow##simshow does not exist.
    $ dtc +s { ltbroot:source>kwic>standard.decl.
    Command dtc does not exist.
    $ loading -s 0 -t 8 employee { me:login.com

The last line's arguments pass the held check_args/4 (no usage line), the
file opens as the standard input, and the held code's next send
(`:new(#gip_macro_expander, E)`: a macro bank, not a class here) is
refused; the error window comes up for `kappa##kappaLDT_process( process 9 )`
with `Kill this process`; the shell then goes on (`$ loading` again).
TM-786 p5's own line is typed too: SIMSHOW is not held.

Not built (no held text): pipes, `}`, `&`, other built-ins, `far`
(superuser##file_backup), logout (a system-menu item in 7.x, not a shell
command: §6.5).

## The debugger

The listener is unchanged (`:- `, `> Success !!`, the Variable Window;
the boot route, tutorial, Utter and PAPYRUS pin it). Added:

- **The tracer** (RECONSTRUCTED-FROM-MANUAL TM-181 p4-5, Giho 8609 p16,
  TR-057 p8): `trace.` then a goal gives `(N)1 CALL> :test($my_window) ?`,
  answered `step`, `skip_predicate`, `leap`, `fail` or `no_trace`
  (TM-181's answers and its command menu), then `(N)1 EXIT> ... ?` or
  `FAIL>`. Objects print `$class`, a string longer than five characters
  as its first five and ` ...` (TM-181's `"Pmacs ..."`, INFERENCE from
  that one case). INFERENCE: every class on kl0 is compiled code, which
  SIMPOS traced as one box like a built-in (TR-057 p8; TM-181 p4 "trace
  only in interpretive code"), so each typed send is a box at depth 1 and
  TM-181's depth-2 `:putl(...)` line is not reached (open decision 2).
- **Spy points** (TM-229 p7): `spy(Sel).` / `nospy(Sel).` / `nospy.`; a
  spied send starts the trace at its CALL.
- **The inspector** (IPSJ 36239 p6, TM-229 p7): `inspect(V).` opens a
  pop-up titled `Inspector`, the object, one item per slot `name = value`,
  `exit`; choosing a slot holding an object descends into it.
- **The error window** (RECONSTRUCTED-FROM-MANUAL TM-181 p5, TM-785 p3):
  `X := W.` gives, word for word, `Error occurred in debugger_1( process 5
  )`, `Error found by esp_macro_expander:`, a blank line, `illegal slot
  assignment: A := A`, the rule, and `Error handling menu:` with
  `Continue`, `Cancel this input`, `Kill this process`.
- **An error a goal meets** (`:no_such_method(W).`, kl0's refusal): with
  the error hook on, the same window in the debugger's process, with the
  message; `Cancel this input` gives the prompt again, `Continue` answers
  `> Fail !!` (INFERENCE: TR-087's "fail" recovery), `Kill this process`
  kills it.

The typed settings (`trace.`, `spy(S).`, `inspect(V).`) are OURS forms:
the 2.x debugger set these from its menus (TM-181 p4, `simpos.wmv@129`);
the CAL copy's super-commands are typed goals (INFERENCE that a typed
form is close). The class used is TM-181 p4's `my_window`, reconstructed
from that listing (LOW CONFIDENCE: half of each line is hidden),
`simpos_shell.MY_WINDOW`.

## The leash, the Debugger Menu and the state window (2026-12-13)

The witness is the CAL debugger 2.12 (cal-esp `deb2.12/`, held COPY code,
and its manual `deb_jman/debug.tex`, SIMPOS 7.0): DERIVED, as SIMPOS's own
debugger manual is not held (`docs/simpos/subsystems/shell.md` §5.4.4).
`python3 -I psi/simpos_shell.py run menus [--png DIR]` drives it
(screens `simpos_debugger_menus_1_menu.png` ... `_22_abort.png`); the
`debugger` session and its 17 screens are unchanged (pixel-identical).

- **The Debugger Menu**: a double left click on `debugger_N` (debug.tex
  :127-133) opens the pop-up `Debugger Menu` with `Mode_Leash`, `State`,
  `Set Spy`, `Inspector`, `Re-display`, `Abort`, `[EXIT]` (create.esp
  :1375-1392 `top_menu1`, the active list; the manual's figure spells
  `Set_spy`, `Re_display`, `[Exit]`; the code agrees with the A00 video's
  `Set Spy` and `Re-display`). It works at the prompt and at a trace
  port. The click reaches the debugger through its own window class
  `standin/debugger_listener_window.esp` (OURS; the shared
  debugger_window is unchanged).
- **The leash** (`Mode_Leash`): a choice window with `mode:` cal/all,
  `display:` restrict/full and `leash:` full/tight/half/loose/no
  (create.esp:1405-1424). The five levels are init.esp:704-714's target
  {Builtin, Method, Predicate} and gate (CALL, EXIT, REDO, FAIL): `leash`
  shows the port and asks, `trace` shows it without ` ? `, `off` hides
  it; a level whose method target is off (half, no) traces no typed send.
  Default `full` (TM-181 p5 answers at EXIT). mode and display are kept,
  without effect (no CAL code runs here). The gate pane's per-port
  switches are not built.
- **The command words**: `retry` at EXIT or FAIL runs the box again from
  its CALL (TM-181 p4's `Retry`; debug.tex:166); `print` writes the goal
  in full and asks again (INFERENCE: CAL's print shows supplementary
  arguments, which SIMPOS goals do not have).
- **The state window** (`State`, create.esp:1453-1480, debug.tex
  :229-282): print depth and length (trace lines: `[1,2,3|...]` at length
  3), macro class (must be a loaded class), top-level redo (bindings, ` ?
  `, `;` for the next solution), display vars all/used/new/no (the
  Variable Window), variable menu on/off (the Variable Window shown or
  hidden), heap counter and timer (`> heap : N objects`, `> time : N
  steps`: OURS units, kl0 has no PSI heap or clock). Defaults keep the old
  listener: display vars `all` where CAL's init.esp sets `new`.
- **Set Spy**: a choice window `Spy window` with `PREDICATE>` and
  `set` / `reset` / `reset all` (part of debug.tex:285-339; PACKAGE>,
  CLASS> and the class/instance/local switches not built).
- **Inspector**: the variables bound so far in a pop-up, the chosen one
  inspected. **Re-display** raises both windows. **Abort**, **[EXIT]**: back.
- The choice windows are put at (360, 280), left of the debugger (OURS: at
  the mouse they ran off the screen's right edge).

FINDING (kl0 semantics, OBSERVED): a method's primaries in every class of
the order are alternatives, so failing back over `:getl(W, L)` runs
standard_io_window's getl/2 and silently reads the next line. The
debugger cuts after each read it may fail back over (top-level redo,
`retry`).

Tests: `test_simpos_shell.py` class Menus (7 tests); 12 injections, all
caught (its header).

## Below the typed goal, and the rest of the menus (2026-12-26)

`python3 -I psi/simpos_shell.py run deep [--png DIR]` drives it; screens
`simpos_debugger_deep_1_tm181.png` ... `_7_changed.png`; tests
`test_simpos_shell.py` class Deep (11); 14 injections, all caught
(`tools/injections/simpos_debugger_deep.json`).

- **The trace below a typed goal.** TM-181 PDF p4 prints `(22)2 CALL>
  :putl(...)` below `(17)1 CALL> :test($my_window)` and says that trace
  works only in interpretive code. A send made by an interpretive class (one
  the Librarian catalogued and has not Compiled) is now a box one deeper,
  with CALL, EXIT, REDO and FAIL (TR-057 p8). `step`, `skip`, `leap`,
  `fail`, `retry`, `print` and `no_trace` work there. A compiled class is
  one box, as before. OURS mechanism: while a debugger traces, the
  machine's dispatch is wrapped (`simpos_shell.py` TRACER); kl0.py is not
  edited. Not reached: built-in goals (`builtin>`), local calls and the
  clause ports `unify`, `pick`, `next`, `miss`.
- **The gate of each port** in the Mode_Leash window: CALL, EXIT, REDO and
  FAIL, each leash, trace or off (DERIVED create.esp:1483-1505). Another
  level sets the four to that level's.
- **The Spy window whole** (DERIVED debug.tex:285-339): PACKAGE>, CLASS> with
  all / public / local classes, PREDICATE> with all / own, the class,
  instance and local switches, set, reset, reset all, refresh, and the spy
  points listed as `predicate(class)`. A spy point below an untraced goal
  now stops there.
- **From last input, Input string** (simpos.wmv@129-137; CAL copy
  dmenu.esp:1042-1190): the last line, or one chosen from those typed, is
  put after the prompt to be edited and entered.
- **break**: typed at a port, or the inspector's `break`: `<< Break (level
  1) >>`, a listener, and `<< Return (top level) >>` at control#"z" (DERIVED
  break.esp:38-100).
- **The settings file** `me:debugger.ini` (DERIVED debug.tex:356-387):
  debugger_size, cal_sw, display, leash, print_depth, print_length, font,
  package, macro, control_menu, and a leash level defined as
  `half([target(...),gate(...)])`.
- **The inspector**: `parameters` and `break` (SCREENSHOT IPSJ 36239 p6),
  `Memory` (the objects seen, that screen's other pane) and `change` (a slot
  given a new value; TM-229 p7, PROSE).

The Debugger Menu grew by two items, so the `menus` and `debugger` screens
were drawn again.

## The error hook (OURS mechanism)

kl0 ends the whole run at a Refusal or an uncaught Raised. With
`simpos_shell.enable(m)` (the two sessions here; off everywhere else, so
every other session's pinned stop is unchanged), `fep_bridge.PsiSide.run`
asks `m.error_hook` first: for a process whose root program is a
debugger, a shell or a shell command, the process's computation is
dropped and `:error_occurred(#error_window, P, Root, Lines)` runs in it
(never returning; `Root`'s `error_in/3` puts up the window and recovers).
"Would suspend" refusals (every process waiting: the end of a run) and an
error while that process's window is up still end the run.

## Screens

`docs/simpos/screens/simpos_shell_1_menu.png` ... `_10_after.png` and
`simpos_debugger_1_menu.png` ... `_17_after.png`, one per stage of
`simpos_shell.script()`.

## Injections

13 of 13 caught (`tools/injections/simpos_shell.json`; the observed table
in `test_simpos_shell.py`'s header).

## Open decisions (recommendation first)

1. **Shell built-ins beyond the held ones** (the brief's list, help,
   logout). Recommended: keep `help` and the alias listing as OURS, add
   nothing else until a held text names one; logout stays a system-menu
   item (gog-esp INSTALL.e:34).
2. **Depth below a typed send.** Done 2026-12-26 for sends ("Below the
   typed goal"), by a tracer in place of a meta-interpreter. Left: the
   clause ports and built-in goals, which need one.
3. **The error hook in the live view.** Recommended: on by default in
   `tools/simpos_live.py` (a refusal in the debugger would then show the
   error window instead of replaying from boot); it needs a one-line call
   in simpos_live (a shared tool).
4. **The goal prompt** `:- ` (1.00) vs `?- ` (2.x): kept `:- `, as every
   pinned session prints it.

## The whiteboard items (2026-12-14)

The Debugger Menu gains `To whiteboard` and `From whiteboard` after
`Inspector` (the A00 video's order, simpos.wmv@129-137; TM-126 p6 Fig 3
has both in 1.00). **To whiteboard** pops up the variables, each its name
then its value from the eighth column, and `[EXIT]` (DERIVED, the held CAL
copy dmenu.esp:673-740); the chosen value goes on the SIMPOS whiteboard
(an unbound one beeps). **From whiteboard** writes `value : <term>`, asks
`variable name> ` and keeps the object as that variable (a capital first;
a new variable, or one still unbound; else the object goes back and the
window beeps), so the next goal can use it (dmenu.esp:769-800). The
inspector's Command items gain `from_WB` after `exit` (IPSJ 36239 p6): it
inspects the whiteboard's object and leaves it there. control#"r" and
control#"w" in the listener paste the whiteboard's text and write the line
typed so far. Sources, grades and owner decisions:
`docs/simpos/subsystems/shell.md` §2.5; the session's stages `to_wb_menu`
.. `from_wb_used` (simpos_shell.py menus_script); tests Menus
test_to_whiteboard_menu, test_inspector_from_wb, test_from_whiteboard.
