# `psi/`: ExReps (IFS No.6) on PIMOS and SIMPOS together (2026-12-26)

Part of `psi/`; the index is [`../README.md`](../README.md). ExReps is the
Experimental Reflective Programming System (ICOT, 1992): a GHC machine
written in KL1, many of them wired into a network (ring, mesh, tree, cube,
...) with every PE drawn in a window, and on it a small programming system
whose processes can create objects and channels by reflection. Archive
`docs/nonlocal/ifs/symbolic-proc/pimos/exreps.tar.Z`, read in memory. The
runs: `../exreps.py` on `../app_link.py`; tapes `../app_tapes/exreps_*.json`;
test `../test_exreps.py`.

**State: done, RUNS-NO-ORACLE.** The archive documents the installation and
nothing else (README, INSTALL; EXREPSUM.tex is empty), so the session is read
from its source (HELD-SOURCE, each action's line cited in `../exreps.py`) and
its end is the source's own `halt`. The one published description (Tanaka,
Ohta, Matono, *FUJITSU Sci. Tech. J.* 26, 1, 1990, p. 86) is not held; a scan
is on bitsavers, which this session's network does not reach.

| drive | what runs | result |
|---|---|---|
| `ring` | 4 PEs in a ring; `d4queen` thrown right round it; the PS window, `fourQueen(A)`, its state, everything halted | `fourQueen([[3,1,4,2],[2,4,1,3]])`, the two solutions |
| `goodpath` | the PS window; `goodpath(a,d,X)`: five objects and twelve channels made by reflection | the tree of the paths a-d and a-b-d, all there are |
| `mesh` | 4 x 4 PEs; `dfourQueen` thrown right and forward | goals caught on every one of the 16; the canvas shows 12 (HELD layout); its answer is never printed (HELD: a goal typed in the VM window has no output) |

The answers are checked against the problems, worked out by the test.

    python3 psi/exreps.py live SLIM --drive ring --record psi/app_tapes/exreps_ring.json
    python3 psi/exreps.py replay psi/app_tapes/exreps_ring.json --drive ring

SLIM is `slim.pkl` (`MULTICORE.md` "Quick path"). A live drive takes 20 to 40
s, a replay 5.

## Two PEs

`ntt92.kl1`:79-81 throws each abstract PE's network manager and GHC machine
to node 1 and keeps its window goal on node 0; all of them poll, handing one
token round, so PIMOS never has nothing to run. On one PE the polling goals
stay on top of the goal stack and the goals under them never run (OBSERVED;
VPIM's stack is a LIFO too). So the KL1 half runs on `ref/native`'s N-PE
System with 2 PEs, its deterministic round-robin: `native_pim.NativePimN`,
`App.nodes`. `GO ... poll=N` (`ref/native/src/serve.rs`) looks at the FEP
every N rounds of a run that does not end by itself. The same for one PE
(`pimnative run --poll N --prio`) is there and not used here.

## What it needed

| piece | where | label |
|---|---|---|
| a goal and a merger reading one stream | `ref/pimm/pimm.py`, `ref/native/src/{machine,instr}.rs` | HELD-SOURCE (VPIM `f_Unify_MGHOK_HookGrp_Sub`, `f_WaitMGHOK`) |
| `alternatively` reads the external cells it passes | `ref/pimm/pimm_pe.py`, `ref/native/src/pe.rs` | HELD-SOURCE (VPIM `f_ReadEagerly`; TM-1044 s3) |
| the binding order between PEs | the same | HELD-SOURCE (TM-1044 s9 1666-1693; TR-390 6.1); PE numbers only, see Open |
| `unbound/2` of a reference that would go back as an indirect one | the same | the end HELD-SOURCE (VPIM `f_Send_IntClMsg_ThrowUnbound_Sub`), the messages OURS |
| `uni:unify_1/2`, which the archive names and lacks | `../exreps.py` | INTERPOLATED from `solve_sys.kl1`:973-976 |
| class `link`, the same | `../app_standin/exreps_link.esp` | RECONSTRUCTED from its use |
| `as_scroll`; pools, `putt/2`, `gett/2`, `putc/2`, `background/2` | `../app_standin/as_scroll.esp`, `../esp_c_standins.py` | labelled there; in this application's copy of the stand-ins only |
| `gett/2` reads `#rnd` as the class object | `../esp_c_standins.py` | INFERENCE (HELD-SOURCE use, `ntdp92.esp`:91-111) |

## What was seen

- **The Listener stops at a deadlock** (`goodpath`): `channel:io/4`
  (`pslio92.kl1`:94-97) leaves the stream after its last answer to nobody,
  and PIMOS reports `Deadlock occurred. [suspend(VOID)]` or finds it in a
  collection. The drive answers `c`, "continue" (e-listener.tex), eight
  times. After the goal's `end` it answers no more: continuing the mergers
  abandoned then stops the emulator at `merger output already bound`.
- **`ps_canvas`** is made hidden, 1040 x 544, and d_node is put at y = 664.
  The user was to raise it and make it larger; the drive raises it from the
  debugger. d_node and its four channels are off it.
- **After `halt`** the Listener's prompt does not come back: a GHC machine
  that halts passes the token to nobody (`ghcm92.kl1` ghc_machine1/6), so
  the other PEs' goals wait for ever. HELD-SOURCE.

## Injections, OBSERVED

`tools/injections/exreps.json`, 10 of 10 caught as documented there.
`ref/pimm/ref_two_readers.py`, each in a private copy of `ref/pimm`:

| injection | failed |
|---|---|
| a variable goals wait on and a merger input: refused, as before | 1 on both models |
| a goal waiting on a merger input: refused, as before | 2 on both |
| the unifying goal not hooked | 1, 2, 3 on both |
| no path from the old input cell | 1, the input cell, on both |
| a tail goals wait on: refused, as before | 3 on both |
| `read_eagerly` does nothing, as before | 4 |
| `unbound/2` thrown with an indirect reference, as before | 5, no answer in 300 rounds |
| no binding order, as before | 6, KeyError |
| the variable sent on a white path | 6, KeyError |

## Open

- The unsafe flag of a reference exported again (TR-390 6.1) is not kept, so
  with three PEs or more a loop through an indirect reference is possible.
- The published paper's figures, if its scan is fetched, would be the oracle
  for the screens.
