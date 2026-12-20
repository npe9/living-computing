# `psi/`: SIMPOS live's speed (2026-12-08)

Part of `psi/`; the index is [`../README.md`](../README.md) ("Using
SIMPOS live" there says how to start and what to type). The owner's
goal, 2026-12-08: "I want to be able to run SIMPOS at a decent speed to
be able to get a feel for the system." Everything on this page is OURS
(tooling and engine speed). The first step (to "The remaining costs")
changes nothing SIMPOS's stand-ins compute; the second ("Memory and the
Pmacs redraw") changes OURS stand-ins only, with one change of
behaviour, stated there: an input the Pmacs program's command fails on
is dropped without a redisplay.

## Measured

Before = master aae9fed4, after = this step; this Mac (16 cores, load
5-7 from other sessions). Rows marked (3) are serial, min of 3 wall
seconds. Rows marked (1) are single runs, some with one other job
running: read them as about 10% either way. "One key a batch" is the
tutorial's events (`tutorial.py`, 6,941 keys) with a quiet moment after
every key, as slow typing gives the live loop, the screen teed to the
viewer protocol (`simpos_live.Peer`): 5,565 batches instead of 44.

| | before (python3) | after (python3) | after (pypy3) |
|---|---|---|---|
| boot to the listener (debugger_dialogue to its first batch) (3) | 0.94 s | 0.94 s | 1.74 s |
| `tutorial.py` typed drive, 14.7 M kl0 steps (3) | 39.1 s | 9.0 s | 5.7 s |
| `tutorial.py --t7` (3) | 12.0 s | 5.5 s | 4.2 s |
| live_sessions `pmacs_edit` (3) | 2.8 s | 2.1 s | 2.5 s |
| live_sessions `mendels_top_menu` (from the tape) (3) | 4.7 s | 3.9 s | 5.6 s |
| kl0 steps/s, typed drive, run only (1) | 0.48 M | 1.75 M | 3.3 M |
| tutorial one key a batch, 423 M steps (1) | 336 s | 202 s | 68 s |
| per key, Pmacs, third file typed (median / max) (1) | 73 ms / 6.2 s | 48 ms / 125 ms | 13 ms / 272 ms |
| per key, Pmacs, first file typed (median) (1) | 36 ms | 23 ms | 7 ms |
| per key at the debugger's listener (median) (1) | 1.2 ms | 0.8 ms | 0.9 ms |
| drawing the hypocycloid, `t5_ratio` (1) | 2.2 s | 1.5 s | 0.7 s |

Under pypy3 the first keys of a session are slower (the JIT warms up:
the one slow pypy3 key, 784 ms, is in the second file). A headless run of
the real viewer through `tools/simpos.sh` (`SDL_VIDEODRIVER=dummy`, the
tutorial's Pmacs start and 200 keys pushed at 100 ms a key by winview's
`--events`) kept up under both interpreters: 31-32 s wall for a 28 s
timeline plus a 2 s linger, the same `--dump` frame. Nobody has typed at
a real display yet.

## What was changed

| Change | Where | Gain |
|---|---|---|
| A slot's list shares its marked tail: a list cell `resolve_value` made, with no variable on its spine or in its list cars, is marked `resolved` and the next store shares it instead of copying (list cells are never written after they are made; lists compare by structure; a frozen list is never marked) | `kl0.py` `_struct_copy` (blt 3e / 3f; until F6-22 `Machine.resolve_value`), `Cons.resolved` | the typed drive 39 s -> 14 s: post_queue's `[X | Q!back]` and `Q!objects := E` had copied 20 M cells (cProfile: 26.5 s of 77 s) |
| Each cell's decoded handler and operands kept by pc (`functools.partial`), inlined in the two run loops; the trace hook, Syn code and every refusal take the old path | `kl0.py` `exec1`, `solve`, `_solve_send` | 14 s -> 9 s |
| `gc.freeze()` at each quiet moment (CPython only) | `../tools/simpos_live.py` `gc_quiet` | removed pauses of up to 7.6 s per key: full collections over kl0's growing heap |
| `tools/simpos.sh`: builds winview if missing, runs under pypy3 when installed | `../tools/simpos.sh` | 3-4x per key once warm |

Not done: a checkpoint of the loaded class world. Loading the six
packages and compiling the stand-ins takes 0.6 s, so it would save at
most that.

## Same behaviour: the evidence

- The 13 `live_sessions/*.script`, run headless before and after (and
  under pypy3): the same kl0 step count at every batch and the same
  frame sha.
- `tutorial.py`, `tutorial.py --t7`, `tutorial.py --placed`: output
  byte-identical to master's (every stage's frame sha, the saved files,
  the Librarian's history, the catalogue). The one-key-a-batch run ends
  on the same frame and files before and after.
- `test_kl0.py` `SlotListSharing` pins the sharing rule and (its
  `test_trace_sees_every_cell`) the decoded-cell cache under a trace
  hook; injections S1-S3, D1, D2 OBSERVED in its docstring. K4 of
  `test_espc.py` (resolve_value uncopied) re-run, its observed set
  written there; since F6-22 it is `k4_frozen_uncopied` in
  `tools/injections/kl0_slot_lists.json`. The times above are from before
  F6-22 and were not measured again. pypy3 (PyPy 8.1.1, Python 3.12) passes
  test_kl0, test_espc, test_boot_route, test_live, test_tutorial,
  test_mendels, test_mendels_drive, test_fep_bridge and test_kl1graph
  (the last four each skip their live PIMOS-checkpoint leg, as under python3 here:
  so `--pimos` is run under python3 by `tools/simpos.sh`). Quick checks and the
  full suite: the step's commit messages.

## The remaining costs

- **Pmacs redisplays its whole window at every key** and **memory grows
  with typing**: both done, see "Memory and the Pmacs redraw" below.
- **Held programs' windows keep the recursive loop.** The fail back is
  opt-in for the Pmacs program only; the windows of held code (exshow,
  MENDELS's editors, PIMOS's) still keep every binding while open, as
  Pmacs did before. Their loops store vectors in slots (the hazard
  below), so each would need checking before it fails back.
- **A very large buffer costs Python time, not kl0 steps.** A key in a
  132,000-code buffer (2,000 lines, MEASURED with a scratch drive,
  python3): median 25 ms at the start, 30 ms after 30 pages, about
  21,000 kl0 steps a key (most in pmacs_display seg/5 reading the point's
  line and the rows below it again). kl0's search_character/5 copies the
  whole string's codes at each call: 2.5 s of a 97 s profile; a slice in
  kl0 halved the median (13.6 ms, tried and not kept: kl0 is another
  agent's file). Rows below an edit inside one line are still read
  again; keeping them is the next step if large files matter.
- **Other long-lived processes still keep their trail.** kl0 trails every
  binding and never trims the trail, so a process whose oldest choice
  point lives as long as it does keeps every binding it makes. The
  coordinator (about 11 bindings an event: a trail of 195 K after the
  tutorial, MEASURED), the Librarian and the debugger still do. The
  coordinator's loop was tried failing back and refused (`send invoke/1
  to an unbound receiver`: starting a program keeps the process's entry,
  a vector, whose variable the fail unbinds), so it was left as it was.
  Small beside what Pmacs kept; a kl0 trail that keeps only bindings
  older than the newest choice point (the WAM's) would end it for every
  process (a kl0 change, not done).
- **A refusal replays the session from boot** (`simpos_live.sessions`,
  the take-back): its cost is the whole session's, e.g. about 70 s
  (pypy3) or 200 s (python3) after the tutorial typed a key at a time.
  The run is a generator deep in kl0's stack, so a checkpoint of it
  cannot be pickled as it is; checkpoints would need kl0's run loop
  restructured (a larger redesign, not started).

## Memory and the Pmacs redraw (2026-12-08, second step)

The owner's decision, 2026-12-08: "Yes, in OURS code only" (cuts and
clause order in the stand-ins labelled INTERPOLATED/OURS, never in a
PRINTED body). Everything below is OURS code; the frames are the same.

### What held the memory (MEASURED before the change)

One key a batch through the tutorial's first file (1,022 keys), at the
last quiet moment: the Pmacs process held 26,105 choice points and a
trail of 3,234,114 bindings. Its bottom three choice points live as long
as the process: kl0's own `process ends`, the PRINTED as_program
invoke/1's disjunction (TM-100 Fig. 3.3, `(:goal(Program), !, ... ;
...)`, open while the goal runs), and the combined goal's. kl0 trails
every binding, so the trail kept every binding since the program
started, whatever the stand-ins cut. Freed apart (sys.getallocatedblocks,
of 24.3 M): the trail alone 5.45 M blocks, the choice points alone 6.09
M, the two together 11.5 M more. So cuts alone could free only the
choice points' share; the trail needed the loop to fail back.

The choice points left, by predicate (per 1,022 keys): pmacs_display
append/3 12,216, coordinator unpeel/1 1,933, part_of/3 1,900,
lifted_in/2 1,900, waiting_queue append/3 1,023, post_queue reverse/3
1,018, pmacs_display drawn_rows/5, count_lines/3, cached/3, cache/3
1,018 each, editor_text_buffer append/3 1,015, put_codes/4 994. Each is
a `[]` base clause first with no cut, in OURS code. The PRINTED
invoke/1 disjunction is a cause of the trail's reach and was not
changed.

### What was changed

| Change | Where | Label |
|---|---|---|
| The Pmacs program's command loop fails back after each input: one cut iteration, then a fail to repeated/1; opt-in (`fails_back`, set by pmacs.esp), every other window (held MENDELS, PIMOS, exshow) keeps the recursive loop. More than a cut or a clause order: an input whose command fails is now dropped (no redisplay, the next input read); before, the failure backtracked into the earlier inputs' iterations. No session or test meets one | `standin/editor_command_interpreter.esp` THE LOOP FAILS BACK, `standin/pmacs.esp` | OURS |
| A cut in each base clause above (and editor_text_buffer lines/3) | pmacs_display, editor_text_buffer, coordinator, waiting_queue, post_queue (`standin/`) | OURS |
| The buffer keeps its count of codes 10 (`lines`; line_count/2 no longer walks the text) and the lowest change since a display drew it (`low`, `low_for`) | `standin/editor_text_buffer.esp` THE REDISPLAY'S BOOKKEEPING | OURS |
| Pmacs's screen read in place from the gap buffer (the codes 10 found by search_character/5), counted from the line starts kept at the last drawing, rows above the first changed line kept, the mode line's codes and the echo line kept while unchanged; the two views read all their rows | `standin/pmacs_display.esp` REDISPLAY FROM WHAT CHANGED | OURS (nothing held or printed on how Pmacs redisplayed: pmacs.md and pmacs_program.md have only the screen form) |

A hazard found on the way, kept in the comments: a VECTOR stored in a
slot keeps its variables (kl0 stores it as it is), and a
fail back unbinds them. So the fail back is opt-in, and pmacs_display
keeps its mode line's key in separate slots. (The coordinator's loop,
tried the same way, met it at once: above, "The remaining costs".)

### Measured (this Mac; single runs, run serially; before = master 8f84e17e)

The tutorial's events one key a batch (tutorial.py, 5,587 batches, T5
included; the max is T5's drawing, not a key):

| | before python3 | after python3 | before pypy3 | after pypy3 |
|---|---|---|---|---|
| max RSS | 14.6 GB | 298 MB | 11.0 GB | 715 MB |
| Python blocks at the end | 202.6 M | 2.6 M | - | - |
| choice points / trail, all processes, at the end | 133,087 / 27.8 M | 64 / 195 K | the same | the same |
| per batch median / p99 | 32.6 / 84.2 ms | 2.4 / 5.0 ms | 9.8 / 85.4 ms | 0.8 / 8.7 ms |
| whole run (batch times summed) | 204 s | 18 s | 72 s | 8 s |
| Pmacs part (batches 1-4,499) median / max | 30.3 / 105 ms | 2.4 / 57.6 ms | 9.1 / 261 ms | 0.8 / 62.9 ms |
| memory per batch in the Pmacs part (Python blocks, sampled every 50) | 31,416 | 141 | - | - |
| choice points / trailed bindings per batch in the Pmacs part | 25.0 / 4,414 | 0.0 / 11 | the same | the same |

The long Pmacs edit (`test_live.long_edit(5)`: 200 lines typed, edits in
the middle of the text, paging, two views, a second buffer and back,
5,140 batches one key each):

| | before python3 | after python3 | before pypy3 | after pypy3 |
|---|---|---|---|---|
| max RSS | 9.3 GB | 275 MB | 7.1 GB | 684 MB |
| Pmacs choice points / trail at the end | 146,536 / 16.5 M | 10 / 857 | the same | the same |
| per key median / p99 / max | 24.8 / 66.6 / 91.5 ms | 2.2 / 37.5 / 83.8 ms | 7.4 / 40.0 / 124 ms | 0.8 / 11.4 / 60.5 ms |

One key typed in a Pmacs buffer: 2,952 kl0 steps (MEASURED by a trace,
the display's part a few hundred), against 40-215 thousand before.

### Same behaviour: the evidence

- The 13 `live_sessions/*.script` headless: every batch's frame sha and
  every file in the file system the same as 8f84e17e's. Step counts
  moved (kl0 steps at the end): debugger_dialogue 156,601 -> 156,569,
  debugger_rubout 166,828 -> 166,796, editor_menu 317,389 -> 211,114,
  mendels_create 2,816,157 -> 2,818,091, mendels_net 4,042,491 ->
  4,045,129, mendels_top_menu 2,806,881 -> 2,808,815, pmacs_edit
  2,239,065 -> 925,362, pmacs_editor 407,848 -> 243,438, tour_pmacs
  855,781 -> 367,328 (manipulator_hide, manipulator_reshape,
  system_menu, tour unchanged). No step pin in the tests moved.
- `tutorial.py`, `--t7`, `--placed`: output byte-identical to master's.
- The long edit one key a batch: the same frame at every one of its
  1,032 batches (one rep; pinned in test_live.py LiveMemory.LONG_EDIT)
  and 5,140 batches (five reps), before and after.
- test_live.py LiveMemory (test_leaf_cuts, test_pmacs_fails_back,
  test_long_edit): injections J1-J8 OBSERVED in its docstring
  (tools/injections/live_memory.json); test_pmacs_fails_back also ends
  the program with C-x C-z (the failing loop still ends). An injection
  into :load_file's line count is caught by test_espc's
  test_win_m10_scroll and test_win_pmacs_page_and_input.
- MENDELS's tape was not re-recorded: the PIMOS checkpoint PROMPT.pkl
  the retape needs is not on this machine (its scratchpad link is
  dangling, and no PROMPT*.pkl file is under the repository or the
  session scratch); test_mendels's tape replay and the three MENDELS
  live_sessions frames pass unchanged. editor_text_buffer, coordinator,
  waiting_queue and post_queue are on MENDELS's path: re-record before
  relying on the tape.
  (Done 2026-12-09: PROMPT.pkl rebuilt, docs/oracle_suite.md "The
  checkpoint rebuilt"; all four MENDELS tapes re-recorded byte-identical.)
