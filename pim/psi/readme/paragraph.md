# ParaGraph on the PSI, linked to PIMOS on ref/native (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). ParaGraph is
PIMOS's graphic profiler: `profile_node`, `profile_msg` or `profile` at the
KL1 Listener measures a goal, `paragraph` opens the viewer on the PSI, its
View selector chooses among six views (pimosman.tar.Z `Eman/e-tuning.tex`,
section ParaGraph). The harness is `../paragraph.py`, the test
`../test_paragraph.py`, the tapes `../app_tapes/paragraph_{node16,all4}.json`.

**State: RUNS, both halves ICOT's own.** It had been listed as missing; both
halves are held. No printed screen is held to compare with (the manual's
figures `whatwhen.ps` .. are not in the archive), so the result is
RUNS-NO-ORACLE.

## What is held and what is ours

| part | label |
|---|---|
| the viewer: `paragraph##receiver` and all its classes, `paragraph.ptf` (pimosobj.tar.Z), run as object code; its source, `src_util/paragraph`, 83 files | HELD |
| PIMOS's half: `debugger/paragraph/shoen/`, the profiling device `server/profiler/`, the Listener's commands, in the PIMOS that boots | HELD |
| the measurement records and where they are written: VPIM `str_processor_profiler.psl.c` | HELD |
| the figures: `ref/native/src/load.rs`, under the wall clock | MEASURED on N PE threads of this host; not a PIM/m's |
| SIMPOS's window classes: `psi/standin/`, with `ADDS` and `EDITS` of `paragraph.py` for these runs only | OURS (each with its basis there) |
| the link: `paragraph.py` `Link` (threads, wall clock), `LinkFep` (devices of package `paragraph` go to the PSI, all others to `fep.py`) | OURS |

## The route

The Listener's `paragraph.` makes a string I/O device (601,
`paragraph##receiver`), then sends `io(1, "init")`, terms as text with `io(0)`
(`set_what_items`, `add_history_items`, `goal_name`), and the graphs' values
with `io(10)` to `io(14)` as 16-bit elements. `out(read_code)` stays open until
the user has clicked; its answer is a term such as
`code(do_it,plot(what_when,r,1,4,1,1))`.

    python3 psi/paragraph.py live node 16 --shots PREFIX     # about 60 s on 4 cores
    python3 psi/paragraph.py live all 4 --shots PREFIX       # about 70 s
    python3 psi/paragraph.py replay node
    python3 psi/paragraph.py screens

| drive | what runs |
|---|---|
| `node` | `profile_node(main:main).` of nq13 (73712) on 16 PEs at `interval(200)`, then the six views |
| `all` | the three profiles of nq13 on 4 PEs in one pool; Result, What x Where, the window's `s` button; the What manipulator (`reset*`, one item, `set`, `exit`) and a view of that item; the History manipulator (the message profile chosen) and its Result; the exit; the Listener again |

## The figures in the tapes

- `node`, 16 PEs, 47 cycles, 9578 msec: compute 56%, GC 4%, send 1%, receive
  0% of all PEs' time. Four host cores carried the 16 threads: a PE with work
  that waits for a core counts as computing.
- `all`, 4 PEs: `work::main:c1/7` 88,909,872 reductions, `append/3`
  42,987,353, `count/3` 53,201 suspensions; messages by VPIM's numbers under
  the viewer's names, `request_rsc` 3,513, `answer_value` 2,676,
  `throw_goal` 99.
- PIMOS's meters beside nq13 on 16 PEs: `../app_tapes/pmeter_load16.json`,
  drawn by the held meter classes.

Suspensions are not a kind of time in any held record: `profile_node` has
run, idle, encode, decode and GC time. They are counted per predicate by
`profile`.

## Screens (docs/simpos/screens/)

`paragraph_1` to `7`: the View selector and the six views of `node`; `8` to
`12`: `all`'s Result, suspensions, What manipulator, History manipulator,
messages; `13` to `15`: rmonitor, pmeter and amonitor under the 16-PE load.

## Open

1. The colour screen (the stand-in screen has 1 plane, so the viewer takes its
   mono images and patterns).
2. Not driven: `new_win`, the scroll buttons, the scale button, reshaping, the
   What manipulator's shell, the History manipulator's load, save, remove and
   plot.
3. The label is drawn by the stand-in window system in its own style; the held
   selector image shows SIMPOS's (white on black, 13-dot characters).
4. `demo.py --shell` itself has no PSI: `paragraph` typed there gets
   `abnormal` from the FEP stand-in. Use `paragraph.py live`.
