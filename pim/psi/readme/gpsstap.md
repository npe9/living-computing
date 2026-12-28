# `psi/`: gpsstap (IFS No.60) on PIMOS and SIMPOS together (2026-12-26)

Part of `psi/`; the index is [`../README.md`](../README.md). gpsstap is the
Group Problem Solving System for Task Allocation Problems (Mitsubishi
Electric and ICOT, 1992): delivery trucks as agents that hand each other
deliveries, by bids, until the total overtime falls no further. Archive
`docs/nonlocal/ifs/exper-apps/pimos/gpsstap.tar.Z`, read in memory. The runs:
`../gpsstap.py` on `../app_link.py`; tapes `../app_tapes/gpsstap_*.json`; test
`../test_gpsstap.py`.

**State: done, RUNS-NO-ORACLE to the end of the documented session**, with
both its algorithms and the example of 15 trucks: INSTALL's installation, the
README's goal and `do_it`, the result windows, and the plans written to files.
The archive prints no result.

| drive | algorithm | total overtime |
|---|---|---|
| `async` | ITM-A, the agents asynchronous | 1642 to 881 in 23 steps |
| `sync` | ITM-S, synchronous | 1642 to 479 in 26 steps |

These are this system's answers on one PE; on more PEs the messages of ITM-A
arrive in another order and its plan would differ.

    python3 psi/gpsstap.py live SNAP --drive sync --record psi/app_tapes/gpsstap_sync.json
    python3 psi/gpsstap.py replay psi/app_tapes/gpsstap_async.json --drive async

SNAP is `native_pim.py`'s. A live drive takes 70 to 90 s, a replay 35. Screens:
`docs/simpos/screens/gpsstap_{1_menu,2_result,3_time,4_sync}.png`.

## How the answer is checked

`test_gpsstap.py`, from the example's own files (`ex15/agentN.plan0`):

- the overtime each truck starts with, the sum of `Time - Limit` over its late
  deliveries, is what the program reports, all fifteen (total 1642);
- every move the program announced on its way (who gives which delivery to
  whom, or which two are exchanged, and what each gains), applied to the first
  plans, gives exactly the deliveries and the overtime of the plans it wrote;
- the 110 deliveries are all there once.

Whether 881 or 479 is near the best plan is not checked.

## What it needed

| piece | where | label |
|---|---|---|
| a goal whose priority is not computed yet waits for it (`top_loop/16`: `getLastPlan(..)@priority(Pri)`) | `App.prio`, `ref/native/src/sched.rs` | HELD-SOURCE (VPIM), there since ExReps |
| a collection asked for earlier (`pimnative run --insurance N`, `App.insurance`) | `ref/native/src/main.rs` | OURS |
| class `temporary_scrolling_menu` | `../app_standin/temporary_scrolling_menu.esp` | INFERENCE |
| `clear_items/1`, `add_items/3`, `set_title/2`, `center_mouse/1` on a choice window; `select/1`; `change_item/3` in a menu of columns; `draw_fan/9`, `draw_graph/6`; the font of `draw_string/4`; a copy from a window never shown; `asin/3`; `get_label_font/2`; the slot `maximum_width`; the flags of a window without label | `../esp_c_standins.py`, in this application's own copy of the stand-ins | labelled there |
| `makeString/2` copies six characters of a string of five: one blank added | `mends` in `../gpsstap.py` | OURS |

**`unload` and the heap.** PIMOS's `unload` (INSTALL's last step) copies its
16,384-word buffer, 8,193 cells, at a store, more than the 4,096 cells
(`HEAP_INSURANCE`) by which the emulators ask for a collection before the heap
limit; so it could pass the limit with no collection asked for: `heap full:
past the heap limit`, though little was live. `--insurance` sets that margin;
without it nothing changes. The IFS row dulcinea (No.42) stops with the same
words at its own `unload` (`docs/ifs_apps.md`): probably the same cause, not
tried here.

The archive's `sync/s-agentName.kl`, `s-planAData.kl` and `s-planAgent.kl` have
lost the last letter of their names; served as `sync.com` names them.

## Open

- After the plans are written the Listener's prompt does not come back: ITM-A's
  `planTop2`, the window that chooses an agent to show, still waits for its
  next click, and goals are left (HELD-SOURCE for that loop; not traced
  further).
- `draw_graph/6`'s four numbers (the place and size of an agent's part of the
  window) are not acted on.
- Not driven: the three larger examples, SAVE and LOAD, the scroll buttons,
  Batch, the other bid modes. In ITM-A the window that chooses agents stays on
  the screen's right, never clicked.

## Injections, OBSERVED

`tools/injections/gpsstap.json`, 7 of 7 caught, each failure set there.
