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
2. **Depth below a typed send.** Recommended: an interpretive mode for
   classes whose source the Librarian holds (the debugger interprets their
   clauses, as SIMPOS traced interpretive code), so TM-181's depth-2 line
   can be reached; costs an ESP meta-interpreter with cut.
3. **The error hook in the live view.** Recommended: on by default in
   `tools/simpos_live.py` (a refusal in the debugger would then show the
   error window instead of replaying from boot); it needs a one-line call
   in simpos_live (a shared tool).
4. **The goal prompt** `:- ` (1.00) vs `?- ` (2.x): kept `:- `, as every
   pinned session prints it.
