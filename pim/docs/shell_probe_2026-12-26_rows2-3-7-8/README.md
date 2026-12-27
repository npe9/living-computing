# Shell probe, the open items of rows 2, 3, 7 and 8 (2026-12-26)

Sessions at PIMOS's console on `ref/native` (`demo.py none --shell
--n 4`, checkpoint pimos36-slim-c05ec9cb) for what
`docs/native_full_support.md` rows 2, 3, 7 and 8 still listed as open.
`run.sh [NAME ...]` runs them again. All but the last two are
`ref/native/shell_check.py` cases of the same name; its header has the
injections and what each was seen to fail. `bg.kl1` is an OURS test
module. Local paths in the outputs are written `<repo>` and `~`.

| Session | Row | Verdict | What it shows |
|---|---|---|---|
| noderep | 2 | fixed (by row 9's priorities) | 60 Listener lines with `@node` goals on a seeded schedule, all answered |
| noderep_noprio | 2 | the hang, on purpose | the same lines and schedule with the priorities off (`PE_NATIVE_INJECT=no_prio`): 15 answer, the prompt `[17]` comes, and no line is taken any more. Prints FAIL |
| killstop | 3 (a) | works (since row 9's priorities) | a stopped job, one `kill N`: `Job 2 was aborted .`, no second Control-C |
| back | 3 (b) | fixed (OURS) | `work::bg:lp &`: `cn` and `status` answer beside it; `stop`, `back`, `fore` and Control-C, `kill`; a loop on node 1 beside the Listener; a count that ends while nothing is typed, printed at `fore` |
| sf | 7 | works | the fork spy: `sf.`, `sf(Goals)`, `sf` and `sf 1` at the tracer, as e-listener.tex 3418-3442 and 4925-4970; a spied goal below goals not spied |
| profint | 8 | works (since row 9's priorities) | e-listener.tex Example 6: Control-C and `a`, once each, on a profiled loop, here and on node 1: `Attention accepted`, then the profile |
| bgheld | 3 (b) | HELD behaviour | `work::bg:lp &` on node 0, then `listener`: it does not start until the loop is killed |

## Row 2: the hang

OBSERVED on 2026-12-23, once in 40 runs of `shell_check.py --case node`
(`docs/shell_probe_2026-12-23_rows2-7/out_fail_node_run17.txt`): after
`where:show@node(3).` the Listener printed its next prompt, and the line
typed there ran 0 reductions.

**What happens** (the FEP's messages of the console's device, 48, in a
run that hung):

    < 1 LINE        the line typed
    > 70            abort: the device goes over to the goal's task
    > 111 .. 111    the goal's output, the new prompt [5]
    > 112, > 110    flush, getl: the Listener asks for the next line
    > 70            abort, late
    < 6             the FEP gives the getl up; nothing asks again

A run that answers has no second 70. When a task ends, PIMOS's
standard-I/O handler sends its channel `desert` (HELD,
`kernel/stdio/s-hndl.kl1` 207-212), and the switch then binds the abort
line it had from the device (`kernel/stdio/stdio.kl1` 180-182). The
window's driver passes an abort on when it has a request waiting
(`server/fep/window/win_dvc.kl1` 236-238). So the old task must be out
of the way before the Listener asks for its next line. PIMOS sees to it
with priorities: the Listener's task manager is started at
`@relative_priority(-96)` (`debugger/listener/listener.kl1` 89), below
the handler. That this pragma is there for this reason is INFERENCE; that
the hang depends on priorities is OBSERVED, below.

The emulator had one ready queue without priorities until row 9
(commit b0406e2b, `ref/native/src/sched.rs`), which was merged after the
hang was recorded. Nothing more was needed.

**Counts** (OBSERVED 2026-12-26, `--n 4`; a replay is the five Listener
lines of the `node` case, run from a copy of the System at the prompt
`[3]`, on threads; replays used a private build with a fork command added):

| Emulator | Runs | Hangs |
|---|---|---|
| c5a836c5 (the row 2 commit, no priorities), replays | 306 | 6 |
| c5a836c5, whole sessions | 36 | 0 |
| 307337d8 (master), replays | 796 | 0 |
| 307337d8, the case's lines from the boot | 278 | 0 |
| 307337d8 with `no_prio`, replays | 201 | 8 |
| 307337d8 with `no_bell`, replays | 189 | 0 |
| 307337d8, 9 seeded schedules (some 250 lines each) | 9 | 0 |
| 307337d8 with `no_prio`, the same 9 schedules | 9 | 9 |
| this branch, `shell_check.py --case node` | 50 | 0 |
| merged with rows 10/33 and 47 (f53206ee), `--case node`, released `pimos36-slim-c05ec9cb.pkl` | 50 | 0 |

## Row 3 (b): a job in the background

`demo.py` sends a line and waits until the System is quiet, so a job
that did not end held the console. PIMOS itself was ready: it had asked
for the next line. Now (OURS) a run under `--shell` ends as well when
PIMOS has had a getl held for 0.3 s and no line is typed. Every PE
leaves at its next goal switch, its goals and packets kept
(`src/threads.rs` `Leave`, `src/quiet.rs` `set_pause`, `leave`). While
nothing is typed, `pe_native.py`'s pump goes on with the run on a thread
of its own, and stops it when a line comes; PE 0 then asks the FEP for
the line at once (`src/machine.rs` `console_typed`). `ref/pimm/fep.py`
and `demo.py` are unchanged. With `--det` there are no threads, and a
background job still holds the console.

Merged with rows 10 and 33 (windows, 2026-12-26): the getl that ends a
run must be the one in the window typed into (`demo.py` sets
`Fep.typed_into` to windows.py's choice, `%window` or the last window
typed into; `pe_native.py` `console_state`). A getl in another window,
such as the inspector's that `monitor_and_fork` opens while the
Listener's goal runs, lets the run go on to quiet as before, so the
window does not take the typing from the Listener mid-goal. With any
getl ending the run, `shell_check.py` case `windows` failed 3 of 3
(table in its header); `back`, `killstop`, `profint`, `sf` pass either
way.

Two things that look like faults are PIMOS's (HELD):
- a background job's output to the shell's window waits until the job is
  brought to the foreground (e-shell.tex 71);
- an endless loop at the shell's priority on node 0 holds up whatever
  PIMOS runs below it there, the Listener's task manager among them
  (`listener.kl1` 89; session bgheld). On another node it does not
  (session back).

Checked too (OBSERVED 2026-12-26): `quit`, end of input and Control-C
twice while `work::bg:lp &` runs each end the session within 2 s and
leave no process behind; a background job that fills the heap stops the
run, and the next line typed says so (`heap full`, exit status 1).
