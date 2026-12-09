# `psi/`: SIMPOS live's speed (2026-12-08)

Part of `psi/`; the index is [`../README.md`](../README.md) ("Using
SIMPOS live" there says how to start and what to type). The owner's
goal, 2026-12-08: "I want to be able to run SIMPOS at a decent speed to
be able to get a feel for the system." Everything on this page is OURS
(tooling and engine speed); nothing in it changes what SIMPOS's
stand-ins compute.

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
| A slot's list shares its marked tail: a list cell `resolve_value` made, with no variable on its spine or in its list cars, is marked `resolved` and the next store shares it instead of copying (list cells are never written after they are made; lists compare by structure; a frozen list is never marked) | `kl0.py` `Machine.resolve_value`, `Cons.resolved` | the typed drive 39 s -> 14 s: post_queue's `[X | Q!back]` and `Q!objects := E` had copied 20 M cells (cProfile: 26.5 s of 77 s) |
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
  written there. pypy3 (PyPy 8.1.1, Python 3.12) passes
  test_kl0, test_espc, test_boot_route, test_live, test_tutorial,
  test_mendels, test_mendels_drive, test_fep_bridge and test_kl1graph
  (the last four each skip their live PIMOS-checkpoint leg, as under python3 here:
  so `--pimos` is run under python3 by `tools/simpos.sh`). Quick checks and the
  full suite: the step's commit messages.

## The remaining costs

- **Pmacs redisplays its whole window at every key.** `standin/
  pmacs_display.esp` builds the text list, walks it to the point
  (`walk/6`), counts all its lines for the mode line (`count_lines/3`),
  and cuts every shown row again (`a_line/3`, `cut/3`, `same/2`): those
  five took 88% of the kl0 steps of the third file's find prompt (one
  key costs 40-215 thousand steps, growing with the buffer). Batched
  keys share one redisplay, so a fast typist's keys are taken together.
  A redisplay that redraws from what changed is a stand-in redesign
  (OURS code, the same frames), not started.
- **Memory grows with typing.** One key a batch through the first file
  (1,022 keys): RSS 273 MB -> 1.9 GB; the Pmacs process holds 26,076
  choice points (312,817 saved registers) and a trail of 3.2 M bindings.
  The stand-ins leave choice points they never return to
  (`editor_text_buffer` put_codes/4's `[]` clause first, `pmacs_display`
  append/3 and count_lines/3, the coordinator's unpeel/1, part_of/3,
  lifted_in/2), and the oldest is from the program's start, so the trail
  keeps every binding since. Which of the two holds most of the memory is
  INFERENCE (not measured apart). Cuts in those stand-ins would end it,
  but change their step counts and what a later failure backtracks to:
  an owner decision, not done.
- **A refusal replays the session from boot** (`simpos_live.sessions`,
  the take-back): its cost is the whole session's, e.g. about 70 s
  (pypy3) or 200 s (python3) after the tutorial typed a key at a time.
  The run is a generator deep in kl0's stack, so a checkpoint of it
  cannot be pickled as it is; checkpoints would need kl0's run loop
  restructured (a larger redesign, not started).
