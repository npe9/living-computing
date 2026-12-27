# `psi/`: ARGUS/V (IFS No.31) on PIMOS and SIMPOS together (2026-12-26)

Part of `psi/`; the index is [`../README.md`](../README.md). The program:
the Argus Verification System 0.6 (T. Kanamori, Mitsubishi Electric; ICOT
1994), an inductive prover for Horn-clause programs. Archive
`docs/nonlocal/ifs/solver-prover/pimos/argus-v.tar.Z`, read in memory.
The run: `../argus_v.py` (the drive, each action citing its MANUAL section)
on `../app_link.py` (the harness) and `../native_pim.py` (PIMOS on
`ref/native`). The tape: `../app_tapes/argus_v.json`. The test:
`../test_argus_v.py`.

**State: done, RUNS-MATCHES.** MANUAL sections 1 to 11 run in order from
`:create(#interface_window).` in the debugger and `argusV:go.` in the
Listener to the Listener's prompt back and the window gone.

| MANUAL | what it prints | here |
|---|---|---|
| 1 | `automatic mode`, `1/1`, `scratch` on the mode line | the same |
| 2 | `test.pr loaded` | `programs loaded`: the held ESP writes that (if_manipu.esp:101); a DIFFERENCE between the archive's manual and its program |
| 4, 5 | `initial`; `search depth (default 3):`; `proving(fine-trace)` | the same (the program spells it `proving(fine trace)`) |
| 7 | `initial goal proved`, nodes marked `+` and `t`, `terminated` | message 354 arrives; 31 nodes, all `+` or `t`; `terminated` |
| 8 | the Apply Rule window, courses chosen by a left and a middle click | the same; G1 and G2 made by `unfold body` |
| 9 | `2/2`, `1/2` | the same; 401 clears a `scratch` proof (if_manipu.esp:506-508, HELD), where the MANUAL says its windows are shown again |
| 10 | `proof saved` | the same, and the file holds program, goal and tree |
| 11 | the prompts, the Listener's prompt back, the window gone | the same |

The KL1 half: 70 modules compiled by PIMOS's compiler, 0 errors; the whole
session 849,913,535 PIMOS instructions, 140 exchanges, about 45 s live and
18 s replayed. The ESP half: 55 classes, nothing refused.

    python3 ref/native/export_image.py PROMPT.pkl SNAP     # pypy3: 72 s
    python3 psi/argus_v.py live SNAP --record psi/app_tapes/argus_v.json --shots OUT
    python3 psi/argus_v.py replay psi/app_tapes/argus_v.json --seen

## What it needed

| piece | where | label |
|---|---|---|
| `copy_string_elements/7` (KL1-B 22:D7), which neither machine had | `ref/pimm/pimm.py`, `ref/native/src/instr.rs`; `ref_ifs_stops.py` part 7, `tests/tiny.rs` | PRINTED (PIMOS manual e-builtin.tex) |
| `meta#del` | `espc.py key_constant` | OURS value, as meta#"c" |
| `set_subvector` from a longer vector | `kl0.py` | HELD-SOURCE (if_manipu.esp:1495) |
| font `get_max_size/3`, `standard_line_and_base/3` | `linked_simpos.py` | INTERPOLATED; TM-115 p16-18 |
| standard_io_window `read_click_with_position/4`, the middle and double click, `draw_polygon/5`, `assign_window/2` | `standin/standard_io_window.esp`, `coordinator.esp` | INFERENCE, OURS bodies |
| a deactivated window keeps its dots and takes drawing | the same, `window_pane.esp`; class slot `keep_dots` | OURS after TM-225 p10; on for `app_link` runs only |
| a string drawn with `set` draws whole cells | class slot `string_set` | INFERENCE from if_util.esp's line editor; on for `app_link` runs only |
| `font:italic.font` | `app_link.install_italic` | OURS: the held test_11 slanted |

## Open

- The window's `size(W, H)` is taken as its inside; argus_v's own numbers
  (940 + 340 = 1,280; 938 of the 944 rows) say it is the outside
  (INFERENCE). Shared by every application, so not changed here.
- `label_font(ITA)` is accepted and the title drawn in test_11
  (`fonts/README.md`, "fonts the held code names that a stand-in drops").
- Owner question: make `string_set` = `copy` and `keep_dots` = `on` the
  default for every application, re-reading their pinned screens?
  Recommended: yes, both, in one pass.
  **Owner decision (2026-12-26, "do recommended"):** yes, both. Not made
  yet: it draws every application's pinned screens again, so it is a step
  of its own after the cloud branches land.
