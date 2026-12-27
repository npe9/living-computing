# `psi/`: seqanal (IFS No.68) on PIMOS and SIMPOS together (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). seqanal finds
motifs in protein sequences with a parallel genetic algorithm: the search in
KL1, its windows, in colour, in ESP. Archive
`docs/nonlocal/ifs/exper-apps/pimos/seqanal.tar.Z`. The run:
`../seqanal.py` on `../app_link.py`; the tape `../app_tapes/seqanal.json`;
the test `../test_seqanal.py`.

**State: done, RUNS-NO-ORACLE.** OPERATE's session runs to its end: the
protein, the parameter and display sheets, Execute, the four displays, Pause
and the structure's operations, Stop, Exit, the Listener's prompt. No held
document prints a run's result.

| | here |
|---|---|
| protein | cytochrome c, 10 sequences |
| PEs | 4: the search on nodes 1 to 3 (PE = 3; the default 63 is a 64-PE machine's) |
| crossover | on 2 nodes, rate 0.9 |
| generations reported | 85 a node, then Stop |
| shortest description | 416.0 on each node, from 683.8 to 786.2 |
| PIMOS instructions | 1,544,360,979 |

![the search](../../docs/simpos/screens/seqanal_2_searching.png)

The search never waits, so PIMOS is never idle and its packets would never
reach the PSI: `../native_system.py` runs PIMOS in slices and hands them
over after each.

## Found

- The program polls its Stop with `alternatively` across PEs. No `%read`
  was sent for it, in either model, and Stop was never seen: the eager read
  of VPIM's `f_ReadEagerly` (HELD-SOURCE) is now in both.
- The title is enlarged by two transfers of exclusive-or; its letters come
  out as dots (the held call as written, on our transfer).
- INFERENCE and OURS: the colours (`pimos_esp_standin/colour_canvas.esp`);
  a covered window's drawing stays under the windows in front.
