# PIMOS on a multi-core server: a costed plan (scoping study)

Written 2026-12-10. This is a scoping study: research and a plan, with no
implementation. The owner has started it as a sidequest, and for it lifts the
multi-PE deferral (E6, `run_everything_plan.md` §5 "Deferred (owner)").
The goal (owner, 2026-12-10):

- PIM/m, PIM/p or VPIM reimplemented on standard multi-core or many-core
  servers;
- PIMOS and KL1 applications running on it;
- speeds well above the 256-PE PIM/m and the 512-PE PIM/p of the 1990s.

Done means PIMOS, or parallel KL1 applications, running that way.
Nobody has been contacted for this study.

Labels as everywhere in `pim/`:
- PRINTED, HELD-SOURCE: a held document or held code says it.
- MEASURED: a run made for this study, with its command in §8.
- DERIVED: computed from printed or measured figures by a stated rule.
- INFERENCE: our reading, with the reason.
- OURS: a choice of this project.

Sizes are in **agent-runs** (one agent, one brief, one milestone), the unit
of `run_everything_plan.md`.

## 0. Answer in brief

**Recommendation: Route A**, a native multi-threaded port of the reference
model, `ref/pimm/pimm.py` plus `pimm_pe.py`:
- one OS thread per PIM/m PE, each PE with its own heap;
- the held PIMOS (`pimm_ipl.kbn`, unmodified) booted on N threads;
- the KL1 inter-PE protocol that `pimm_pe.py` already implements.

Start it after a half-run that re-pins the multi-PE rungs on the current
tree (S0).

**Route C (KLIC's parallel runtimes) runs beside it** as a cheap,
time-boxed spike. KLIC 2.002, 3.001 and 3.002 are all held. 3.002 has a
distributed runtime over shared memory that needs no PVM. KLIC 2.002's
sequential build already works on this host, and it runs the demo's
N-queens to its printed answer. Route C gives the first "parallel KL1 on
a multi-core" number within 1-2 agent-runs, but not PIMOS.

**Route B (VPIM from PSL) is not recommended.** Six layers are lost, so
every one of them would be OURS.

The demo (§5): the held PIMOS booted to `Shell>>` on 1-16
PE threads. From that prompt it runs:
- a parallel N-queens placed with `@node` (KLIC's own `disttest/nq13.kl1`,
  printed answer 73712);
- MGTP/N's model-distributed prover, whose printed run is `unsat` on
  5 worker nodes.

Its scaling table sits beside PIM/m's printed rates and KLIC's.

**The brief's starting point is out of date.** The brief says `pimm.py`
"implements no inter-PE protocol". On its own that is true. But
`pimm_pe.py` (1,592 lines) implements the protocol on top of it, rungs M1
to M6 of `multi_pe.md` §5, all reached 2026-11-26:
- `%throw_goal`;
- export and import with white and black tables and WEC;
- `%read`, `%answer_value`, `%release`, `%unify`;
- the shoen across PEs (foster parents, WTC);
- the module fetch;
- PIMOS booted on 1, 2 and 4 PEs running `sample9` and a placed `qsort`
  from the prompt (M5);
- MGTP/N on 1, 2, 5 and 6 PEs, every run `unsat` (M6).

All of this is single-threaded: the PEs take turns (round-robin) in one
Python process. Route A is therefore a port of working, tested Python,
not a protocol design from the sources. The design was already done, and
labelled, in `multi_pe.md` §1-§3.

## 1. What is held, and where the repository stands

| Piece | State | Where |
|---|---|---|
| PIMOS 3.6 objects for PIM/m (`pimm_ipl.kbn`, `pimm_shell360E.sav`) | HELD; run on `pimm.py` to `Shell>> ` after 8,558,059 instructions (the PROMPT.pkl rebuild) | `oracle_suite.md` "The checkpoint rebuilt" |
| PIMOS source: `@node` (113 sites), `current_node`, the compiler's `enqueue_goal_to_processor` (23:65) | HELD-SOURCE | `multi_pe.md` §1.2 |
| The inter-PE message set: 26 kinds, codes from the Pseudo PIM/m console; VPIM's logical packets; TM-1044 chapter 9 | PRINTED / HELD-SOURCE | `multi_pe.md` §1.1, §1.3 |
| One-PE reference: 190 instruction handlers, a LIFO ready queue **without priorities** | OURS model of held binaries | `ref/pimm/pimm.py` (docstring, lines 16-17) |
| N-PE reference: separate memories, one FIFO channel per ordered pair of PEs, messages decoded at a goal switch, round-robin with a quota | OURS scaffolding on PRINTED rules | `ref/pimm/pimm_pe.py`; `multi_pe.md` §3 |
| Rungs M1-M4 | in `run_tests.sh` (lines 182-188: `m1_gc`, `m2_read`, `m3_gc`, `m4_shoen`) | `multi_pe.md` §5 |
| Rungs M5 (PIMOS on N PEs) and M6 (MGTP/N) | long runners, not in the suite; they need the link checkpoint (`~/pim-checkpoints/`). **Re-run at S0 (2026-12-10):** both had been broken on N > 1 PEs since the merger replacement of 2026-12-01 (a merger input, and a merger input's tail, met an external cell); fixed in `pimm_pe.py` (OURS, `multi_pe.md` §3). Now `m5 boot: PASS (12 runs)` in 74 s and `m6 mgtpn: PASS (8 runs)` in 95 s from its cache (PyPy), every M6 run `unsat`, the M6 pins re-pinned (the one-PE run moved too, with the merger) | `ref/pimm/m5_boot.py`, `m6_mgtpn.py` |
| KLIC's placed N-queens in PIMOS (S0) | `disttest/nq13.kl1` ported (OURS, two edits) and run from the prompt on 1, 2 and 4 PEs under quotas 1 and 1,000,000: `73712` every time, 153,117,248 reductions; nq12 (`14200`) and nq8 likewise; nq14 (`365596`) once on 4 PEs; 19 runs pinned and judged again in the suite | `ref/pimm/s0_nq.py`, `docs/s0_nq_results.json`; §6.1 |
| PDSS V2.52.20 (C KL1-B emulator, Micro PIMOS, a sibling dialect) | ported and passing; single process | `ref/pdss/README.md` |
| KLIC 2.002 with its shared-memory and distributed runtimes, `shmtest/`, `disttest/` | HELD (`nonlocal/klic-2.002.tgz`, ICOT Free Software); the sequential build works on arm64 (recipe `docs/pkl1/klic_oracle/README.md`, rebuilt for this study) | §3.3 |
| KLIC 3.002 (1997) and 3.001 | HELD: `nonlocal/icot-other/pub/klic/v3.0/klic-3.002.tgz` (`ICOT_OTHER_MANIFEST.md`:1547) and `nonlocal/ifs/symbolic-proc/KLIC-New/klic-3.001.tgz`. 3.002 BUILT on arm64 2026-12-10 (S1): sequential, distributed over `shm` (sound), shared memory (unsound on arm64); `ref/klic_par/README.md` | §3.3 "C1 result" |
| VPIM (PSL), TM-1044 | HELD-SOURCE; the PSL toolchain, the VPIM KL1-B compiler and every VPIM-built PIMOS object are LOST | `other_pims.md` §2.6 |
| The held microcode `pimm.MEkbn` (Pseudo PIM/m) and its packet routines | held, read in part (the U3e packet probes) | `ref/pu/STATE.md` |
| Bluespec mesh and NU (`PimMesh.bsv`, `PimNU*.bsv`) | bench models (MODEL choices), not wired to the core | `environment_audit.md` A rows; `multi_pe.md` M7 |
| Parallel applications held for PIMOS | MGTP/N (`mgtpv0.kl1`, printed run), STB/MLB, Distributed Pool, and the E6 rows (mgtp_n, mmi, H9-07, multialign, dpool, p_chal_gdcc3), which now run on one PE with their `@node` goals made local | `multi_pe.md` §2; `apps_plan.md` E6 |

The firmware is not needed for any route here.
- Route A emulates PIM/m at the KL1-B level, the level `pimm.py` already
  models, and needs nothing from the microcode.
- The microcode's network routines matter only for a cycle-level or
  Bluespec multi-PE machine (M7). That is a fidelity goal, not a speed
  goal, and is out of scope here.

## 2. Speed anchors

### 2.1 What was printed (the targets)

| Machine | Figure | Label, source |
|---|---|---|
| PIM/m, 1 PE | 615 KLIPS on `append` | PRINTED, `M92` p. 425 (`pim_architecture.md` §7) |
| PIM/m, 1 PE | 600 / 411 KRPS (nrev1500 / nrev5000) at 65 ns | PRINTED, [P10] Table 1 (`literature_gaps.md`:1071) |
| PIM/m, 256 PEs | no aggregate rate printed. Ceiling 256 x 615K = **about 157M LIPS** on `append`, if every PE ran `append` with no communication | DERIVED (an upper bound, never a measured rate) |
| A real application, 1 PE (machine not named) | MGTP/N (the version not held): 65,247,574 reductions in 729,807 ms = **about 89K RPS** | PRINTED (MGTP-N manual p. 57, "For 1 PE configuration", `multi_pe.md` §1.5). The page names no machine; its next goals are for PIM/m 64 and 256 PEs and PIM/p 32-128 PEs. Rate DERIVED |
| PIM/m, a real application, 6 PEs | MGTP/N `mgtpv0` (held): 385,832 reductions in 2,367 ms = **about 163K RPS** for the whole machine | PRINTED (`INSTALL.j`, `multi_pe.md` §5 M6); rate DERIVED |
| PIM/p, 1 PE / 512 PEs | 305 / 281 KRPS at 80 ns; 512 PEs (64 clusters of 8). Ceiling 512 x 305K = about 156M RPS | PRINTED (`literature_gaps.md`:902, 965); ceiling DERIVED |
| PIM/k | 76 KRPS; four PEs 3.5 x one PE on 12-queens (TR-768) | PRINTED (`other_pims.md`:143). This is PIM/k, not PIM/m |
| Multi-PSI/V2 and PIM/p speed-ups | speed-up tables only (e.g. Pentomino 7.28 on 8 PIM/p clusters) | PRINTED (`literature_gaps.md`:925) |

The 1990s machines printed speed-ups and per-PE rates, not 256-PE
throughput for a named program. So the claim "faster than the 256-PE
PIM/m" can only be made in two ways:
- against the DERIVED ceiling of about 157M LIPS;
- against the printed real-application rates: about 163K RPS on 6 PIM/m
  PEs, and about 89K RPS on one PE of a machine the manual does not name.

Any table shown outside the project must say which of the two it uses.

### 2.2 What this host does today (MEASURED, Apple M4 Max, 16 cores, load average about 8 from other agents' jobs)

| Executor | Rate | How |
|---|---|---|
| `pimm.py` (PyPy) | **about 30K-360K RPS** (DERIVED). The pins give 17-44 KL1-B goal instructions per reduction: primes 17.0, mastermind 18.1, kkqueen 18.6, life 38.0, puzzle 44.4 (`oracle_suite_results.json`, `goal_instructions` / `reductions`). Speed is 1.4-6.1M instructions/s under PyPy (`speed_e1.md` "Rates", "Long runs") | DERIVED from pins and printed rates |
| PDSS (C KL1-B interpreter, this tree's `modern.sh native` build) | **about 61M RPS**. PDSS's own counter stopped a task at its default limit of 100,000,000 reductions after 1.62-1.64 s user. nrev30 x 200,000 took 1.68 s and nrev60 x 50,000 took 1.53 s, both 3 runs, spread of 0.01 s or less | MEASURED |
| KLIC 2.002, sequential, `-O`, native arm64 | **about 710-770M RPS**: nrev30 x 2,000,000 in 1.40 s user, nrev60 x 500,000 in 1.23 s (3 runs each) | MEASURED times; reductions DERIVED (one per committed clause: nrev of n = (n+1) + n(n+1)/2, plus 2 per loop: 498 and 1,893). The PDSS runs check the rule: it predicts 1.54 s for nrev60 x 50,000 at PDSS's counted rate, and 1.53 s was measured |

Readings (INFERENCE):
- **PIM/m KL1-B in C.** A KL1-B interpreter in C as tight as PDSS would run
  about 20-60M RPS per PE thread on this host. That is 30-100 times a
  PIM/m PE's `append` rate. The range is wide because PIM/m's KL1-B takes
  17-44 instructions per reduction (§2.2 table). PDSS's instructions per
  reduction were not measured.
- **16 such threads.** With perfect placement and no communication, 16
  threads have a ceiling (320M-960M RPS) above the DERIVED 256-PE ceiling
  (157M). That is a ceiling, not a forecast. Real applications are bound
  by placement and by `%read` traffic (§3.1 risks 1 and 5). How far below
  the ceiling they land is what S4-S5 measure.
- **`pimm.py` today.** One PE of `pimm.py` is about one PIM/m PE. Run as
  processes, even 16 of them could not be "much faster" than 256 PEs. So
  the native port is required, not optional.
- **KLIC.** Compiled KL1, sequential, on one core, already runs nrev at
  about 4.5 times the DERIVED 256-PE PIM/m append ceiling. It also runs
  `disttest/nq13.kl1` to its printed `73712` on one node in 0.49 s user
  (MEASURED, §8).

## 3. The routes

### 3.1 Route A: a native multi-threaded PIM/m KL1-B emulator running the held PIMOS (RECOMMENDED)

**What PIMOS needs from the "firmware" for several PEs, and where each piece
comes from.** Each row below is already implemented in `pimm_pe.py`, with
the label `multi_pe.md` gives it.

| Need | Source | Label |
|---|---|---|
| `current_node` = (k, N); `current_processor` = (k, N, 1) | PIMOS manual `e-builtin.tex`:1490-1497; `pimos.vmac`:378-381 | PRINTED / HELD-SOURCE; N x 1 OURS |
| `Goal@node(K)` sends `%throw_goal`, level-0 copy of the arguments | compiler `newnorm.kl1`:839-905; VPIM `klb_fork.psl.c`:1040-1133; TM-1044 §9.2 | HELD-SOURCE, INFERENCE that PIM/m uses the cluster branch |
| Export and import tables (white and black by MRB, WEC 2^24, indirect export), `EXREF`/`EXVAL` tags, `EUNDF`/`EHOOK` retagging | VPIM `f_int_cl_*`; TM-1044 ch. 9; PIMOS `tagtbl.kl1`; TR-390, TR-466 | HELD-SOURCE / PRINTED, layouts OURS |
| Reading across PEs (`%read`, `%answer_value`, `%release`), `%unify` homeward | VPIM; TR-715 | HELD-SOURCE / PRINTED |
| The shoen across PEs: foster parents, WTC throw and supply units, `%ready`, `%terminated`, resource messages | `PIMM.PARAM` (`wtctu` 16'400); VPIM `_WTC_THROW_GOAL_UNIT` | PRINTED / HELD-SOURCE |
| GC per PE, with the export table a root and the import table weak | `PECollector`; TM-1044 | OURS on PRINTED rules |
| Module code on another PE | `M92` pp. 430-431 (fetched by global identifier) | the fetch is a copy, OURS |
| The PE count at boot; the boot PE; the FEP | `PIMM.CONFIG` (1-8 PEs of an 8 x 4 grid); `$GO/PIMos` throws the boot goal to "the boot PE" | PE 0 as boot PE, the FEP on PE 0: OURS (`multi_pe.md` §5 M5) |
| Message wire bytes | none held for PIM/m | logical packets (one word per item), OURS. PIM/m's byte format is not invented, and a native port does not need one |

**What the native port adds (all OURS).**
- **The emulator.** Rust or C, with a 64-bit cell holding the 40-bit tagged
  word. It is ported from the runtime part of the import closure (about
  8,700 Python lines: `pimm.py` 5,472, `pimm_pe.py` 1,592, `fep.py` 709,
  `pimm_gc.py` 560, `kbn`, `pimm_layout`). The closure of the long runners
  is 14,024 lines in 24 files, most of it the IPL and lockstep tooling,
  which stays in Python.
- **Threads.** One thread per PE, each with its own heap, so the heap
  needs no locks; the per-PE inbound queues are the shared structures.
  PIM/m had one memory per PE (`M92` p. 430), so the design is the
  machine's own. It also maps onto cores more simply than VPIM's
  shared-memory clusters. Two places in `pimm_pe.py` reach into another
  PE today and must change under threads:
  - the module fetch copies straight out of the owner's memory, with no
    messages (`multi_pe.md` §5, M5 "not reached"). It must become a
    message, or the code area must be shared and read-only;
  - each PE has its own `new_atom` counter (OURS, untested). The held
    firmware's `supply_atom_number` (a first number and a count, laid at
    `(10 : 68)`/`(10 : 69)`: `ref/pu/STATE.md`, the U3e atom supply) is a
    sourced design for per-PE atom blocks.
- **Message delivery.** FIFO per ordered pair of PEs (TR-390 §3.1), decoded
  at the goal switch (the slit check, TR-715 §4.1), as `pimm_pe.py` does
  now.
- **Two modes**:
  - *deterministic*: one thread, the PEs round-robin with a quota,
    byte-compatible with `pimm_pe.py`. It is the differential oracle: the
    M1-M6 pins must come out identical.
  - *threaded*: the real speed mode, checked by answer-level oracles,
    which are what KL1 fixes. The M6 study already shows that Ncalc and
    the reduction counts depend on the schedule.
- **Quiescence (OURS, new).** "The System is quiet" is free in one thread;
  with threads it needs a termination detector, for example message
  counters plus an idle barrier. This is the one piece of genuinely new
  concurrent design.
- **The boot image.** PROMPT.pkl and LINK.pkl are Python pickles of 1.1-1.2
  GB. A Python exporter (OURS) writes a flat cell image that the native
  loader maps. M5's slim checkpoint (1,016,836 cells, 17 MB) is the
  natural input.
- **The FEP.** Either port `fep.py` (709 lines) or keep it in Python behind
  a pipe. Only PE 0 talks to it, and FEP traffic is small.

**Held oracles.** None of these is ours:
- PIMOS's own `seqgc` and `gc` (M1);
- the primer's `sample9` placement order;
- `INSTALL.j`'s MGTP/N `unsat`;
- the 21 KLIC-test answers (single PE);
- `nq13`'s printed 73712 (§3.3).

**Risks, from held evidence.**
1. **Speed-up depends on placement.** At M5, `sample9` on 4 PEs ran
   10,129,873 instructions on PE 0 and 453 on each other PE (S0 re-run,
   2026-12-10; 10,182,092 and 459 at M5): PIMOS itself runs on PE 0. Only programs written with `@node` (MGTP/N, nq13, the E6
   rows) spread work. This is KL1-on-PIM/m as designed, not a defect, but
   the demo must pick placed programs.
2. **No priorities.** The ready queue is LIFO without priorities
   (`pimm.py`:17). Programs with a constant priority already run (KLIC's
   life and primesp MATCH with `@priority($,-1)`). The `prio` test stops
   only on a priority not yet bound (`oracle_suite.md`:146). nq13 puts
   the node-0 share `@lower_priority`. On PIM/m the priority shapes
   performance; the answers do not depend on it. A priority queue per PE
   is in scope for the port and is ordinary engineering, over the
   priority range PIMOS's shoen gives.
3. **Races found only under real concurrency.** The protocol has been run
   under two quotas, and one of them caught a no-wake bug (`multi_pe.md`
   M1 injections). Threads will expose orderings round-robin never makes.
   Mitigation: a randomized-schedule mode in the deterministic engine, and
   the M2/M3 WEC-conservation checks run at every quiescence.
4. **Untested corners.** The following are recorded open in `multi_pe.md`
   §5:
   - each PE's own `new_atom` counter (only PE 0 has made atoms so far);
   - `range_overflow` and `illegal_input` for a bad node (refused, not
     raised);
   - the module fetch as a copy;
   - relative node numbers inside a shoen.
5. **Message volume.** The 6-PE MGTP/N query sends 44,391 `%read`s at
   quota 1,000,000 and 81,924 at quota 1 (S0 re-run; 44,623 and 105,050
   at M6). Read-heavy programs will be
   bound by queue throughput, not reduction speed. The queues must be
   cheap, and a batching delivery is allowed by the slit-check rule.
6. **Port divergence.** About 9K lines of a model that is still moving
   (other agents change `pimm.py` for the SIMPOS and IFS work). The
   deterministic mode, diffed against `pimm.py` on the KLIC oracle set
   and M1-M6, is the guard. Freeze a `pimm.py` sha per port milestone.

**First runnable milestone (A1).** The native emulator, one PE, starts
from an image exported from PROMPT.pkl. It runs the 21 KLIC oracle
programs with outputs, instruction counts and reduction counts identical
to `oracle_suite_results.json`, at a measured rate.

**Size.** About 4 agent-runs to A1 (S0 + S2) and 9-12 to the demo (§6,
S0-S5). The risk is
moderate: the protocol exists and has oracles, and the new design is
confined to quiescence detection and the queues.

### 3.2 Route B: VPIM from PSL (NOT recommended now)

**Held.** `vpim.tar.Z`:
- 185 PSL files, 127,155 lines, of which 66,190 are non-blank outside
  comments (MEASURED, §8);
- TM-1044 (Japanese);
- 5 C bodies (`_function_fast.c`: `_CompareImmediate`, `_AddWithTag`,
  `_SubtractWithTag`, `_AddImmediateWithTag`,
  `_SubtractImmediateWithTag`).

VPIM's README says it is the runtime source for every PIM except PIM/m,
made to run as C on a Sequent or a SUN "after translation into C". It also
says its purpose was correctness and evaluation, "not run it very fast on
commercial hardware" (HELD-SOURCE).

**Missing, and so OURS.** Six layers:
1. **The PSL-to-C translator.** Census of the forms it must handle
   (MEASURED, comments excluded):
   - `$RELEASE` 5,524, `$USE` 4,370 (register allocation pseudo-ops);
   - `#PSL_define` 2,442, `#DATA_define` 1,426, `#SUBARG_define` 1,229,
     `#CONST_define` 1,146, `#OPF_define` 924, `#ADDR_define` 517,
     `#CTRL_define` 475;
   - `$CALL` 1,237, `$RETURN` 444;
   - `@DEBUG{}` 1,736, `@PROBE` 111, `@COUNT_TYPE` 111.
   Their semantics are documented only in TR-574 (images) and IPSJ 117943
   (held, not read).
2. **The "virtual hardware" primitives.** 79 by `other_pims.md`'s count,
   74 with no body. A crude count of distinct `_X(` names called in
   `prim.psl.c` gives 91.
3. **VPIM's instruction-word and code-memory format.** The operand-field
   primitives (`_ImmediateField1`, `_IndirectRegField2`, ...) are
   unbodied.
4. **A compiler that emits VPIM KL1-B.** VPIM's opcode table
   (`p_opecode_table.psl.c`) has 267 constants:
   - 94 KL1-B instructions (0x000-0x1FF);
   - 50 guard built-ins (0x2xx), 108 body built-ins (0x3xx) and 15
     D-codes (0x4xx).

   A raw name match (MEASURED, §8) finds 14 of the 94 KL1-B names among
   the 265 live mnemonics of PIMOS's `inst_tab.kl1` (`execute`,
   `proceed`, `suspend`, `save`, `restore`, `put_atom`, `collect_list`,
   ...), and no built-in at all matches by name. Part of that is naming
   convention, so the count alone proves little. The reason the sets
   differ is printed: Multi-PSI and PIM/m have a register-based KL1-B,
   while VPIM's is memory-based, its goal arguments read from the goal
   record explicitly (`literature_gaps.md`:801-805, `H92` 4.6.3). So the
   held compiler cannot be retargeted by renumbering: it would need a new
   code generator (OURS) behind its front end.
5. **The PIMOS object set for VPIM** (`case(pims)` or `case(pimp)`). It
   would be compiled by that compiler from the 3.6 tree. In the held 3.6
   source (MEASURED, grep):
   - `case(pimp)` occurs only at `pimos.vmac`:429, 444, 465;
   - `case(vpim)` occurs at 9 sites in 7 files: `pimos.vmac`:383 maps
     `mdlib#current_cluster` to a `current_cluster` instruction, and the
     others are in `bios/boot` (`sysTman`, `scsi_man`, `sysTdvc`),
     `debugger/listener/analyzer.kl1` and `utility/ioutls/mklib.kl1`;
   - `case(pims)` does not occur.

   So a VPIM build of PIMOS 3.6 is configured in the held source, but it
   is thin. Compiling PIMOS's own modules with the held compiler has not
   been tried even for `mpsi` (MP1, `other_pims.md` §0).
6. **VPIM's boot path and FEP interface** (`vpim` in the 1995 `pimos.h`).

**First runnable milestone.** A translated VPIM running one hand-assembled
KL1-B goal: VPIM-KL1-B of our own encoding, on our primitives. PIMOS comes
only after layers 4-6.

**Size.** About 15-30 agent-runs before PIMOS runs, with no oracle for the
lower layers except PIMOS running at the end. The risk is very high.

**What it would buy.** The real shared-memory-cluster design: in-cluster
`ENQUEUE_TO_PROCESSOR` plus cluster messages (`klb_fork.psl.c`:1040-1133).
That is closest to the goal's "VPIM on many-core". But the
result is a VPIM whose instruction set, compiler back end, primitives and
object set are all ours. Route A's result runs the held PIMOS binaries
unmodified.

**Verdict.** Record it as later research, after Route A has a running
PIMOS that can serve as its oracle.

### 3.3 Route C: KLIC 2.002 parallel, and PDSS (baselines; a cheap first number)

**Held.** `klic-2.002.tgz` (ICOT Free Software, NO WARRANTY):
- the KL1-to-C compiler;
- a sequential runtime;
- a **shared-memory** runtime (`runtime/shm_*.c`, 2,193 lines;
  `include/klic/shm_machine.h`, 149 lines);
- a **distributed** runtime (`runtime/config/pvm*`, `distrmon.c`,
  `export_table.c`, `import_table.c`).

The tests have printed answers (`cmpdir/`):
- `shmtest/` and `disttest/`, 14 protocol tests each (`throw`, `read`,
  `unify_exrefs`, `wec_exhaust_*`, ...);
- `nqueen12/13/14`, `slife`.

`disttest/nq13.kl1` is a 61-line N-queens:
- its work is placed with `@node(Num mod NNodes)`, where
  `current_node(Node, NNodes)` has PIMOS's signature;
- its printed answer is `73712`.

**KLIC 3.002 is held too** (Sept. 1997, README; `ICOT_OTHER_MANIFEST.md`:1547).
It ships the same `shmtest/` and `disttest/` with their `cmpdir/` answers
(HELD-SOURCE, read in scratch). Two changes matter here:
- its shared-memory runtime adds an `INTEL` (i386) lock variant
  (`include/klic/shm_machine.h`:153). Its Configure warns that the INTEL
  version "has been not tested on parallel computers yet";
- its distributed runtime has a third transport besides `pvm` and
  `pvm-tcp`: `runtime/config/shm` (1,311 lines). It runs the PEs as
  `fork`ed processes over `mmap`ed blocks (`distproc.c`:118-194), with one
  small lock file per CPU (`INTEL/lock.s` is 35 lines: `s_lock`,
  `s_unlock`; also MIPS, PARISC and SPARC).

So a distributed KLIC on one multi-core host needs **no PVM**: only a
`lock` for arm64 or x86-64, written on C11 atomics (OURS).

**What stops KLIC 2.002 building today** (HELD-SOURCE):
- Configure offers shared memory only on SPARC/Solaris 2 or Alpha/OSF1
  (Configure:308-372).
- The lock macros `n_lock`, `n_unlock`, `s_lock`, `s_unlock` and
  `klic_barrier` are SPARC (`swap`, `stbar`) and Alpha inline assembly
  (`shm_machine.h`:7-149), used at 92 sites.
- Processes share an `mmap(MAP_SHARED)` area and are made by `fork`
  (`shm_rsv.c`:132, 215). Both still work on Linux and macOS.
- The distributed runtime needs PVM 3.3. It uses 23 distinct `pvm_*`
  calls (`pvm_send`, `pvm_recv`, `pvm_pkint`, `pvm_spawn`, ...).

**Missing, and so OURS.**
- **The shared-memory port.** The five macros rewritten on C11 or
  `__atomic` builtins, with the Configure step written by hand as the
  sequential recipe already does. The Alpha variant shows the runtime was
  written for a 64-bit, weakly ordered machine (INFERENCE from the
  `#ifdef ALPHA` branch), which is the hard part of an arm64 or x86-64
  port.
- **The distributed port.** Either a PVM 3.4 build on Linux, or a
  `pvm_*` shim of our own over sockets or shared memory for one host.

**First runnable milestone (C1).** The 14 `disttest/` (or `shmtest/`)
programs and nq13 matching `cmpdir/` on 1, 2, 4, 8 and 16 workers, with
wall times. The sequential half is already done: nq13 prints `73712` on
KLIC 2.002 (§2.2).

**Size.** About 1-2 agent-runs. Time-box it: stop and record if the
runtime proves unsound on arm64.

**Risks.**
- The 2.002 shared-memory runtime is old and untested off SPARC and Alpha.
- The memory ordering may be wrong on arm64.
- KLIC 3.002 had not been built here at all (true until S1; see "C1
  result" below).

Recommended order (INFERENCE from the above): first 3.002's distributed
runtime over `shm` (one lock file to write); then 3.002's shared-memory
runtime (five macros, from its i386 variant); 2.002 only if 3.002 fails.

**What it is and is not.**
- It is "parallel apps written in KL1" on a multi-core, at compiled-C
  speed (§2.2: about 700M RPS sequential), and the strongest
  speed-for-effort number.
- It is **not PIMOS**. Programs written for PIMOS (`:- with_macro pimos`,
  the shoen, PIMOS I/O: MGTP/N and the E6 rows) do not run on it
  unchanged.
- KLIC's `export_table.c`, `import_table.c` and the `wec_*` tests are also
  a held C reference for Route A's tables.

**C1 result (S1, 2026-12-10; MEASURED; recipe and full tables in
`ref/klic_par/README.md`).** KLIC 3.002 was built from the held archive
on this host (arm64, clang) by `ref/klic_par/build.sh` (OURS: a
hand-written Configure output, `lock_arm64.c`, and a patch to held source
committed under the ICOT Free Software terms with its NO WARRANTY text),
and checked by `ref/klic_par/check.py` against `cmpdir/`:
- **Sequential:** all 22 `test/` programs match.
- **Distributed runtime over `shm` (no PVM), C1 MET.** The 14 `disttest/`
  protocol tests and `slife` match on 1, 2, 4, 8 and 16 workers, 30
  times each, plus `read`/`throw`/`unify` (2,430 of 2,430 runs); nqueen
  12/13/14 print 14200/73712/365596 at every worker count, and the
  61-line `nq13.kl1` printed 73712 in 150 of 150 runs. Load average
  7-60 from other agents' jobs. The only new piece was the lock
  (`s_lock`/`s_unlock`/`store_barrier` on `__atomic`, acquire/release).
  Dropping the lock makes 47 of 50 check runs hang or fail; an empty
  `store_barrier` is not caught (the 10 ms polling timer covers it).
- **Speed (load average 31-55, so `-p16` is oversubscribed).** nqueen 14:
  3.75 s on 1 worker, 1.95 s on 2, 1.11 s on 4, 0.80 s on 8 (4.7x).
  nq13: 0.64 s, 0.17 s on 8 (3.8x); at load about 7, 0.56 s and 0.12 s
  (4.6x). Each worker is a `fork`ed process; `-pN` adds a mostly idle
  parent. `-p16` is slower than `-p8` (also at load 6.5); cause not
  investigated (INFERENCE: 17 processes on 12P+4E cores, static
  placement, spin-waits).
- **Shared-memory runtime (`shmtest`): builds, faster (nq14 0.46 s on 8,
  6.5x), but UNSOUND on arm64.** `vector_built` and `vector_built_2`
  hang or die ("out of range", "perpetual suspending goals") in about
  1 run in 5 at 2-8 workers (33 of 2,430 soak runs, all in these two
  tests). Making every lock operation sequentially consistent, or
  compiling at `-O0`, does not change the rate. That rules out too-weak
  ordering at the ported macros, not a logic slip in our `n_lock`; the
  other candidates are an unfenced shared publication that SPARC and
  i386 ordering hid, or a race in the held runtime (INFERENCE). Stopped
  there, per the time box; the shrunk case is `shmtest/vector_built -p2`.
  Next step, not run: build it `-arch x86_64` and run under Rosetta 2
  (x86-64 store ordering) to split the two.
- **For Route A:** `export_table.c`, `import_table.c`, `ge_*.c` and the
  `wec_*`, `unify_exrefs`, `t0thr*` tests now run and pass here, so they
  are a checked C reference and ready-made protocol oracles. The `shm`
  transport needs its polling timer: with `-noitimer`, nq13 hung and
  `wec_exhaust_2` did not match its answer (within 30 s). Reading
  (INFERENCE): a wake-up sent to an idle PE can be lost, and the poll
  recovers it (a design point for S4's inbound queues).

**PDSS.** About 61M RPS on one core (§2.2), a C KL1-B interpreter running
Micro PIMOS. It has no parallel runtime, so it is a single-PE baseline
only. It is also the evidence that a C interpreter of the KL1-B family
reaches that rate on this host.

### 3.4 Other routes considered

- **D. `pimm_pe.py` as one PyPy process per PE, with pipes between them.**
  About 1-2 agent-runs. It would test the protocol under real concurrency
  early. But at 30K-360K RPS per PE (§2.2), 16 processes are about 0.5-6M
  RPS: not "much faster than 256 PEs". It is a testbed, not a deliverable.
  Route A's randomized deterministic mode gives most of its value, so it
  is not proposed separately.
- **E. Bluespec: N cores on `PimMesh.bsv` on an FPGA (M7).** This is a
  fidelity goal, and it is gated by the microcode work and the board, which the
  owner put last (`run_everything_plan.md` §5 "Deferred (owner)"). It is not a speed route: one ULX3S holds a few
  PEs at tens of MHz. Out of scope.
- **F. Multi-PSI/V2 (MP rungs, `other_pims.md` §4).** This is the same
  KL1-B as PIM/m, so Route A covers its runtime. Rebuilding PIMOS for
  `mpsi` adds nothing to speed.

## 4. Route comparison

| Route | Runs the held PIMOS? | Parallel KL1 apps | Expected speed (16 cores) | Size to first milestone / to demo | Risk |
|---|---|---|---|---|---|
| A native PIM/m KL1-B, threads | yes, unmodified objects | PIMOS apps with `@node` (MGTP/N, E6 rows) and ported KLIC programs | about 20-60M RPS per PE thread (INFERENCE from PDSS); placement-bound | 4 / 9-12 agent-runs | moderate |
| B VPIM from PSL | only after an OURS compiler back end and object set | same, once PIMOS runs | unknown; VPIM was not written for speed (its README) | 6-10 / 15-30+ | very high |
| C KLIC parallel (3.002 first) | no | KLIC programs (nq13, shmtest, disttest) | about 700M RPS per core sequential (MEASURED, 2.002); parallel MEASURED (S1): nq14 4.7x on 8 workers, distributed runtime | done (S1) | low-moderate (an old runtime) |
| PDSS | Micro PIMOS only | no | about 61M RPS, 1 core (MEASURED) | 0 (done) | none |

## 5. The smallest credible demo

"The held PIMOS 3.6, unmodified, booted to `Shell>>` on N PE threads of a
standard multi-core server, running parallel KL1 applications from the
prompt, with their printed answers."

1. **Boot.** PIMOS on N = 1, 2, 4, 8, 16 PE threads (`cn` at the prompt
   prints the node count: `shell/utils/cn.kl1`).
2. **nq13 from the prompt.** KLIC's `disttest/nq13.kl1`, ported as the
   oracle suite ports KLIC programs: `@lower_priority` becomes
   `@priority($,-1)` (`oracle_suite.md` "The ports (OURS)"), with output through
   the klicshim. It must print `73712` on every N. Run 12- and 14-queens
   too, which have printed answers in `cmpdir/`.
3. **MGTP/N from the prompt.** `mgtpv0` on 6 PEs, with `unsat` and its
   reductions. Beside it: PIM/m's printed 385,832 reductions in 2,367 ms
   on the same configuration (`INSTALL.j`).
4. **The table.** For each N: wall time, reductions and RPS. Beside them:
   - the same nq13 on KLIC (Route C: sequential, and the distributed
     runtime over `shm`, which met C1; §3.3 "C1 result");
   - PIM/m's printed per-PE rates and the DERIVED 256-PE ceiling, each
     labelled as what it is (§2.1).

What it does not claim:
- cycle accuracy;
- PIM/m's schedule (Ncalc differs from the print: `multi_pe.md` §5 M6);
- the real network;
- the FEP's PSI side: the FEP is the OURS stand-in, as in every
  `pimm.py` run.

## 6. The staged plan

| Stage | What | Oracle | Size |
|---|---|---|---|
| S0 | **Done 2026-12-10** (§6.1). Re-run `m5_boot.py` and `m6_mgtpn.py` on current master. Port nq13 (and 12, 14) into PIMOS and pin it on `pimm_pe.py` for 1, 2, 4 PEs under both quotas | M5/M6 pins; `73712` | 0.5 |
| S1 (in parallel with S2) | KLIC spike (C1): 3.002 distributed over `shm`, then shared memory. **DONE 2026-12-10** for the distributed runtime (C1 met); the shared-memory runtime is unsound on arm64 (§3.3 "C1 result") | `disttest/cmpdir`, `shmtest/cmpdir`, nq12-14 | 1-2 |
| S2 | Native emulator, one PE (A1): image exporter, the KL1-B interpreter, GC, FEP bridge; deterministic | the 21 KLIC oracle programs identical to `oracle_suite_results.json` (output, instructions, reductions) | 3-4. **Done 2026-12-10** (`ref/native/README.md`): Rust, 21 of 21 identical in every judged field (prio's refusal text names a heap address the pin has from an older pimm.py or checkpoint; today's pimm.py and the binary agree, whole traces identical); 30.8M instr/s over the 21 against pimm.py PyPy's 1.55M, wall against wall (20x; medians of 3). The 117 PDSS programs identical too (46 to the pin, 71 to today's pimm.py: the pin's addresses are older) |
| S3 | Native N PEs, deterministic: the `pimm_pe.py` protocol port; randomized-schedule option | M1-M4 checks byte-identical; M5/M6 and S0 pins identical | 2-3. **Done 2026-12-10** (`ref/native/README.md` "N PEs"): `src/pe.rs` ports pimm_pe.py with S0's four rules (one round-robin loop in its order; Python dict order kept); `pe_native.py` runs the unchanged rungs on it. M1-M4 byte-identical, and their whole traces identical line for line (`pe_tracediff.py --check`; PIMOS + qsort on 4 PEs too, 10.5M instructions). M5 `PASS (12 runs)` and M6 `PASS (8 runs)`, output identical to pimm_pe.py's. S0's pins identical in every recorded field: nq13 `73712` on 1/2/4 PEs under quota 1 and 1,000,000 (153,117,248 Listener reductions), nq12, nq8. Injections caught as recorded, control clean, 3 not reached (listed); S0's rules injected natively caught by M5 and nq13. Seeded random schedule (native only): M1/M4 PASS on 3 seeds. Speed: nq13 28-46 s a run against pimm_pe.py PyPy's 561-647 s (13-23x), one thread for all PEs, the shim's state transfer included |
| S4 | Threads: per-PE threads, inbound queues, quiescence detector, per-PE clocks, the FEP on PE 0's thread; priorities per PE | answer-level oracles under 20+ random schedules and real threads; WEC conserved at quiescence | 2-3. **Done 2026-12-10** (`ref/native/README.md` "Threads (S4)"): `src/threads.rs`, `src/quiet.rs`; one OS thread a PE, a FIFO per sender, wake only if asleep, one quiescence count, the module fetch a request to the home PE (no PE touches another's memory), WEC checked at every quiescence, a stall/spin watchdog. Priorities per PE NOT added (the LIFO queue S0's pins assume). Matrix (`pe_threads.py`): 200 of 200 PASS, 0 hangs (nq8 `92`, nq12 `14200`, nq13 `73712`, M5 `Shell>>`, M6 `unsat`; 20 seeded and 20 threaded runs each over N = 1-16, M6 on 6), 3,800 quiescences WEC-checked. Injections: lost wake-up, racy count, no quiescence wait, a `%read` keeping its WEC each 6 of 6; the stale-hook fix undone 2 of 24; `wec_not_halved` not caught (it conserves WEC; S3's M3 catches it). One model bug found only under threads (a stale hook woke a parked goal: M6 spun in 2 of 16 runs), fixed native-only, owner decision 7 below; the deterministic mode is identical after it (M1-M6, S0's 18 pins, 138 of 138 oracle-suite programs). Speed (load 10-21): nq13 drive 18.5 s on 1 thread, 9.6 on 2, 6.8 on 4, 4.3 on 8, 3.0 on 16 (6.1x; pimm_pe.py 638/566/561 s on 1/2/4; KLIC distributed 0.64 s on 1 worker, 0.17 on 8); nq14 113 / 51 / 32 / 16 s on 1/4/8/16 (pimm_pe.py 2,981 s on 4; KLIC 3.75 / 0.80 s); the drive call's wall adds the shim's state transfer (17 s at 16 PEs for nq13) |
| S5 | The demo (§5): scaling runs N = 1-16; the E6 rows as placed; a write-up page | §5's printed answers | 1. **Done 2026-12-10** (`docs/multicore_demo.md`; `ref/native/demo.py`). One command (`demo.py LINK.pkl --n 16`) boots the held PIMOS to `Shell>>` on N threads; `cn` prints `Number of node = N`; nq13 gives `73712`, nq12 `14200`, nq14 `365596` and MGTP/N `unsat`, typed at the prompt; every answer is checked. The System is put into the server once and driven by the new `GO`, so wall time is drive + at most 1.5 ms (S4: about 14 of 17 s was transfer). The table (`--table --reps 3 --mgtp-runs 5`) had 23 of 23 runs PASS, at a load average of 58-200 from other jobs (S4's was 10-21): nq13 drive 38.0 s on 1 thread, 16.2 on 4, 8.0 on 8, 7.6 on 12, 6.3 on 16 (6.0x; 24M RPS DERIVED); nq14 250.6, 115.8, 54.2, 49.0, 40.3 s (6.2x). MGTP/N on 6 threads: unsat 5 of 5, Ncalc 23, 686K-786K reductions in 0.50-0.65 s, beside PIM/m's printed 385,832 in 2,367 ms. Heap limit 24M cells a PE: with 8M, the second compile on 8 threads stopped `heap full`. The temp-directory leak of forked runs is fixed (`pe_native` wraps `os._exit`; `m_native.py` and `demo.py` use a run-scoped directory) |

Total for Route A with the demo: about 9-12 agent-runs (S0, S2-S5), plus
1-2 for Route C (S1). The project's 2-3 agents can run S1 beside S2. S0 needs the link
checkpoint (`~/pim-checkpoints/`) and minutes per run. S2-S4 are new code
outside `ref/pimm/`, for example `ref/native/` (OURS). They do not touch
the Python model or the other agents' trees (`ref/pu`, `ref/pimf`, `bsv`,
`psi`).

### 6.1 S0 results (MEASURED, 2026-12-10)

**M5 and M6 on current master.** Neither ran on more than one PE. The
merger replacement (2026-12-01) made `pimm.py`'s merger the firmware's,
which refuses a merger input unified with anything but a plain variable,
and an input whose tail is not one; on 2+ PEs both meet an external cell.
Its re-pin had run `m5_boot.py --n 1` only. `pimm_pe.py` now unifies the
external cell with the input by `%unify` to its owner (OURS,
`multi_pe.md` §3 "A merger input and an external cell"). M5 then passes
(12 runs). M6 passes with every run `unsat`; only its (Ncalc, reductions)
pins moved, the one-PE run's too (663,360 to 658,576 reductions, the
merger's own change), and they are re-pinned: 6 PEs 28 / 1,615,889
(quota 1) and 21 / 585,215 (quota 1,000,000). The observed failures
before the fix are the injection for it: 46 FAIL lines in M5, every
N > 1 query of M6 refused.

**nq13 in PIMOS** (`ref/pimm/s0_nq.py`). The held `disttest/nq13.kl1`
is read from `klic-2.002.tgz` at run time (ICOT Free Software, NO
WARRANTY; in git). Two edits, each in the port's header, OURS:
`:- public main/0.`, and `@lower_priority` as `@priority($,-1)`, the
oracle suite's mapping. Placement is unchanged: PIMOS's own
`@node(Num mod NNodes)` and `current_node/2`. `io:outstream` is the
oracle suite's klicshim. nq12 is `disttest/nqueen.kl1` with 12 (KLIC's
Makefile runs it so), with argv and `klicio` replaced; nq8 is the same
with 8, a run of seconds.

Two model bugs were met on the way, both in the resource path. Both
are fixed in `PE.i_allow_shoen_resource_report` (`pimm_pe.py`) and
labelled OURS:
- **One PE: nq13 parked for ever after 50M reductions.** That is the
  Listener's grant of 100M (`task_mon.kl1`). The LIFO ready queue has no
  priorities, so it ran the Listener's monitor only after the new grant
  was spent. Its `allow_resource_report` therefore came after the shoen
  ran out, and nothing reported `resource_low` again. The PE now reports
  it at once for a started shoen that is out with goals parked.
  - This is scaffolding for the missing priorities. On PIM/m the
    monitor would run first.
  - It is kept out of `pimm.Machine`, whose park-then-allow order the
    Bluespec lockstep pins (`lockstep_shoen3` "resource: reported
    again"). So on `pimm.py` alone (the oracle suite's route) a query of
    more than 50M reductions still parks. That is **open**.
  - **Reached on `pimm.py` alone, 2026-12-10** (`ref/pimm/s0_park.py`,
    opt-in, PROMPT.pkl): nq13 by the oracle suite's route parks at
    839,510,974 instructions, 976 goals waiting, after one allow that
    leaves the Listener's shoen started, out and with goals parked.
    With rule (1) applied to `pimm.Machine` in that process only, the
    query ends with `73712` and 153,117,248 Listener reductions, S0's
    one-PE pin exactly. No held-route run reaches it today. The
    smallest literal grant in the held PIMOS source is 100M resource
    (50M reductions: the Listener's and the profiler's; a shell job gets
    1,000,000,000, `shell/main/job.kl1`:209; other amounts are
    user-set). The largest oracle-suite query is 1.5M reductions, and
    every allow in the 147 oracle-suite runs was watched: 1,445, the
    case never arises (`docs/oracle_suite.md` "The pin re-pinned
    (2026-12-10)"). MENDELS (18M instructions at most) and the SIMPOS
    apps are judged by grant size only, not watched.
  - **Recommendation: keep the rule PE-only.** Measured: the case arises
    twice in `lockstep_shoen3.py --reference` (the parts `resource:
    reported again` and `, funded`), and with the rule in `pimm.Machine`
    that run FAILS (the report becomes `[started, resource_low,
    resource_report_allowed, resource_low, resource_added]` where the
    pin has `.. resource_report_allowed, resource_added, resource_low`).
    So the port is not neutral: it would move the Bluespec lockstep and
    need a `bsv/PimmShBox.bsv` change. VPIM's
    `f_AllowShoenResourceReport_Sub` (`vpim/src/functions/
    f_shoen_control.psl.c`) reports `resource_report_allowed`, clears
    the flag and supplies foster parents; it does not report
    `resource_low` again, so the rule is not the firmware's either. It
    stands in for the ready-queue priorities `pimm.py` drops, which
    stay out of `pimm.py` by owner decision 4 (`docs/pu_fast_plan.md`
    "Decisions" 4: past u3e 1150 `ref/pimf` is the order oracle,
    pimm.py unchanged, the lockstep swap decided at U3 close). The park
    stays open until then; `s0_park.py` shows it. m1-m6 run on
    `pimm_pe.PE`, which has the rule.
  - The route's heap: with ifs_sweep's 50M-cell limit the `--rule` run
    ends `heap full` (memory's end, after 4 collections) at 887M
    instructions; `s0_park.py` uses 20M (27 collections). A long query on
    the oracle suite's route would meet this too (open, OURS limit).
- **2 and 4 PEs, quota 1: a foster parent's `%request_resource` waited
  for ever.** It had come while reports were disallowed. The PE now
  supplies, or reports for, the foster parents still asking after
  `allow_resource_report` (VPIM's order).

Only nq13 meets either bug; nq12 and nq8 never spend the grant.
OBSERVED, nq13:
- with neither fix: 3 FAIL lines on 1 PE under each quota (answer, goals
  left, reductions), and 5 on 2 and 4 PEs at quota 1;
- with the first fix only: 4 on 2 and 4 PEs at quota 1.

Results, nq13 (pins in `docs/s0_nq_results.json`; wall time is the
query's, six runs at once on a loaded host):

| N | quota | answer | Listener reductions | reductions per PE | instructions per PE | goals per node | wall |
|---|---|---|---|---|---|---|---|
| 1 | 1 | 73712 | 153,117,248 | 153,121,658 | 2,539,409,245 | 132 | 388 s |
| 1 | 1,000,000 | 73712 | 153,117,248 | the same | the same | 132 | 399 s |
| 2 | 1 | 73712 | 153,117,248 | 77,736,627 / 75,385,968 | 1,289,071,964 / 1,250,341,790 | 66 / 66 | 366 s |
| 2 | 1,000,000 | 73712 | 153,117,248 | 77,736,641 / 75,451,724 | 1,289,072,110 / 1,250,670,570 | 66 / 66 | 343 s |
| 4 | 1 | 73712 | 153,117,248 | 39,119,158 / 37,837,655 / 38,617,938 / 37,548,313 | 648,685,797 / 627,558,149 / 640,388,451 / 622,783,641 | 33 each | 367 s |
| 4 | 1,000,000 | 73712 | 153,117,247 | 39,119,173 / 37,871,307 / 38,651,600 / 37,580,798 | 648,685,982 / 627,726,409 / 640,556,761 / 622,946,066 | 33 each | 334 s |

- **Parallelism, in work not in time.** The reductions split almost
  evenly: on 4 PEs each PE does 24.5-25.5% of them, on 2 PEs 49-51%. The
  132 two-row goals go 66/66 and 33/33/33/33, the DERIVED placement
  (`Num mod N`, node 0's share run locally at the lower priority). Wall
  time does not fall, because `pimm_pe.py` runs the PEs in turn in one
  process. That speed-up is S4's to measure.
- **Communication is small.** On 4 PEs at quota 1,000,000: 99 throws,
  1,124 `%read`s and 3,474 `%request_resource`s for 153M reductions.
  This contrasts with MGTP/N (§3.1 risk 5).
- **Answer-level oracle.** The Listener's reduction count is the same on
  every N and quota, to within one. The DERIVED count of the held
  clauses (153,116,107: one reduction per clause committed, by a Python
  walk of the same search that gives 92, 724, 14,200, 73,712 and
  365,596 solutions for 8, 10, 12, 13 and 14) is a lower bound. The
  1,141 more are `merge`, `sumNR`, `main` and the shim (INFERENCE, not
  counted).
- **Determinism and the collector.** A second run of nq12 gave
  identical pins. nq12 on 2 PEs with `heap_limit` 4M cells (15 and 13
  collections) gave the same instructions and reductions as with 8M (6
  and 5). The pins do not depend on when the collector runs.
- **nq14** (`nqueen.kl1` with 14, `cmpdir` 365596) ran once, on 4 PEs at
  quota 1,000,000. It gave `365596` in 2,981 s (about 50 minutes) with
  968,818,695 Listener reductions. Reductions per PE were 238,362,953 /
  244,913,701 / 242,979,370 / 242,927,089, with 39 goals a node and
  16,146,548,205 instructions. It is pinned beside the others.
- nq12 and nq8 are pinned the same way (`14200`, 25,753,118 Listener
  reductions, 56-68 s a run; `92`, 39,938). The 18 runs take 8 minutes,
  six at once.
- The suite runs `s0_nq.py --check` (under a second). It checks the held
  files by sha256 and each port edit against its held line, and judges
  every pinned run again: answer, stop, nothing left waiting, the shoen
  tables, the placement, every PE reducing, the DERIVED floor and the
  pins. Ten mutations of each pinned 4-PE run must each fail the judge.
  `--run` stays opt-in: it needs the 1.1 GB checkpoint and minutes.

Live injections (`S0_INJECT`, OBSERVED, the runner's header has the
detail). Each was run on nq12 with N=4 under both quotas:
- every `@node` made local: 5 FAIL lines a run (the placement, a PE that
  did not reduce, and three pins);
- `current_node` giving one node: the same 5;
- each goal's count one high: 1 (the answer, `14310`). Every pin holds.

On nq13 (N=4, quota 1,000,000) the local-placement injection gives the
same 5 lines. In every one of these runs the answer stays right, as KL1
says it must.

## 7. Owner decisions needed

**Decided (owner, 2026-12-10):** Route A approved with the Route C
(KLIC 3.002 parallel) spike beside it, which widens decision 8 for this
sidequest; the native emulator is written in Rust; the demo may compare
with printed rates and with the DERIVED 256-PE ceiling, each labelled.
Also decided (owner, 2026-12-10, "yes to all recommended"):
- item 4: the demo runs on this host, 1-16 threads, with rows past 12 threads
  labelled (12 performance cores); a larger Linux server stays optional;
- item 6: the name is "PIM/m on multi-core", because "VPIM" names ICOT's own
  separate system;
- S4's stale-hook fix (a parked goal woken by a leftover hook) is to be ported
  into `pimm.py` as its own change, re-verified against the Bluespec
  lockstep, M1-M6 and the 21 KLIC oracle programs (done 2026-12-10, item 7);
- KLIC over MPI is not pursued, because it only adds something across
  several hosts.
Whether the sidequest runs ahead of the SIMPOS and microcode work is moot
while it runs beside them.


1. **Route A as the recommendation**, and whether it may start before the
   SIMPOS and microcode priorities. The sidequest lifts E6's deferral for
   this study, but `tools/gaps.py`'s ORDER still lists multi-PE under
   "Deferred by the owner", and this study left that line unchanged.
2. **Rust or C** for the native emulator. Rust gives safe threads and
   queues; C matches PDSS and KLIC, and the agents' existing C build
   tooling.
3. **Route C's spike, and owner decision 8 (2026-12-03).** That decision
   limits the KLIC port to the 21 `test/` programs with a `.out.cmp`. It
   makes the parallel KLIC runtime tests and the KLIC system releases
   NOT-TARGET (`run_everything_plan.md` §5, item 6 and "Not targets").
   S0 (nq13 ported into PIMOS), S1 (building KLIC's parallel runtimes)
   and the demo all go past it. They need the owner to widen decision 8
   for this sidequest, or to drop those steps.
4. **The target host.** This host is an Apple M4 Max: 16 cores, of which
   12 are performance cores and 4 efficiency cores
   (`hw.perflevel0/1.physicalcpu`), with 64 GB. A 1-16 scaling table
   bends past 12. Memory is not the limit: M6 gave each PE a `heap_limit`
   of 24M cells (about 190 MB at 8 bytes), so 16 PEs need about 3 GB.
   Whether the demo should also run on a larger Linux server (owner's
   hardware) is a decision.
5. **What the demo may claim.** Against the DERIVED 256-PE ceiling, or
   only against the printed per-PE and real-application rates (§2.1).
6. **Whether to name the machine.** Is a threaded port of PIM/m's KL1-B
   "PIM/m on multi-core", or should it be called a "virtual PIM/m" (OURS
   runtime, held PIMOS)? The goal allows "VPIM (virtual PIM)"
   in the generic sense.
7. **Port S4's stale-hook fix into pimm.py?** (DECIDED by the owner 2026-12-10: port it, as its own re-verified change; the evidence below stands).
   **DONE 2026-12-10** (pimm.py blob `54ce597b`): `Machine.bind` skips a
   SUSPENDED goal found on a parked list of its shoen chain
   (`Machine.parked`, the walk of `ref/native` `Machine::parked`);
   `pimm_pe.PE` counts the path as the native PE does. Label: the outcome
   (woken once) INFERENCE from VPIM; the parked case and the lookup OURS.
   Test and injection: `ref/pimm/stale_hook.py` (in the suite; a synthetic
   park with the machine's own hook/bind/taken_check/release; undoing the
   fix fails 5 of its 7 checks, the ready queue a one-goal cycle).
   `PIMM_STALE_NOTE=FILE` logs each firing; with it set, the path fired
   0 times in every run below. Re-verified, each identical to its pin:
   `s0_nq.py --run` of S0's 18 pins (nq8, nq12, nq13 on 1, 2, 4 PEs, both
   quotas: 18 PASS, `92`, `14200`, `73712`);
   the oracle suite `--run` of all 138 (every judged field the pin's);
   `ref/native/fep_bridge.py` against that run, 138 of 138 IDENTICAL;
   MENDELS re-tape (251 exchanges, byte for byte); `s0_park.py` plain and
   `--rule` (839,510,974 and 2,551,461,384 instructions, as EXPECTED);
   m5 PASS (6 runs), m6 PASS (8 runs); every `ref/pu`/`ref/pimf` check
   of the suite; the Bluespec locksteps (`lockstep_shoen*` included) and
   the PSI tests in the full suite. The Bluespec core (`PimmGBox` wake)
   does not have the rule: no lockstep reaches the case, so none moved
   (open item). The text below is the evidence as it stood before. On
   OS threads M6 (6 PEs) spun on one PE in 2 of 16 runs before the fix:
   pimm.py's park (`taken_check`) marks a goal parked on a stopped or
   exhausted shoen SUSPENDED, so a hook left from an earlier suspension
   on two or more variables wakes it while it is still parked, and the
   shoen's release queues it again (a one-goal cycle in the ready
   queue). `ref/native` now skips that wake (`src/machine.rs`
   bind_base, OURS); `ref/pimm` is unchanged. Evidence:
   - Under threads after the fix: the path fired in 3 of 20 threaded M6
     runs of the S4 matrix, all `unsat`; undoing it is caught 2 of 24.
   - In no deterministic run measured does it fire: M1-M6 and S0's 18 pins
     identical natively with it, 138 of 138 oracle-suite programs
     identical, and a read-only probe of `pimm.Machine.bind` counted 0
     such wakes in `lockstep_shoen.py`, `lockstep_shoen2.py` and
     `lockstep_shoen3.py --reference` (`ref/native/stale_probe.py`; its
     positive control saw 16, 11 and 36 parks, all found). Not measured: MENDELS, the SIMPOS
     apps, the `ref/pu`/`ref/pimf` lockstep and `s0_park.py`'s route.
   - VPIM (HELD-SOURCE, `f_reduce_susp_resume.psl.c`
     f_WakeUpProcess_Sub, line 1013) wakes a goal waiting on several
     variables once: the first wake swaps the shared suspension flag's
     goal pointer to EOL, and every later hook finds EOL. So a parked
     goal is never woken by a stale hook there (INFERENCE as to the
     parked case). The fix agrees with VPIM's outcome by another
     mechanism (a parked-list lookup, not a one-shot flag).
   - A port would re-pin nothing measured above (the wake never happens
     there). Its cost is a pimm.py change that `bsv` and `ref/pu`'s
     lockstep would have to follow if they ever met the case, and a
     blob change that `ref/native/README.md` and `state.json`'s
     `pimm_sha` record. Recommendation (OURS): port it, with the
     lockstep swap that owner decision 4 (`docs/pu_fast_plan.md`)
     leaves to U3 close, so `pimm.py` stays put until then; if ported,
     VPIM's form (a one-shot wake per suspension) is the firmware's
     rule, the parked-list lookup only its effect.

## 8. How the measurements were made (OURS, scratch only, nothing kept)

- **PDSS.** `ref/pdss/modern.sh native` in this worktree. The KL1 program
  (OURS) has:
  - `go(K,R)` making a 30- or 60-element list;
  - `loop/3`, which reverses it naively K times, each pass waiting on the
    result (`wait_then/4`);
  - `loop(0,..)` printing with `display_console(finished)` in its guard.

  Compiled with PDSS's own KL1 compiler (`./pdss KL1CMP +t`) and
  `pdssasm`, loaded and run with `printf "load(..).\nbench:go(K,R).\nhalt.\n" | ./pdss`
  under `/usr/bin/time -p`. The nrev60 x 200,000 run hit PDSS's default
  task limit: "Task task_1 was {100000000} reductions so far. This task
  reached reduction limit."
- **KLIC.** KLIC 2.002 built by `docs/pkl1/klic_oracle/README.md` (hand
  `config.h` and `Makefile.head`, `klic-2.002-clang.diff`; `make all`,
  `make install`). It ran the same program with `main/0` and
  `io:outstream`, `klic -O -o bench bench.kl1`, under `/usr/bin/time -p`.
- **nq13 on KLIC.** `disttest/nq13.kl1` as held, `klic -O -o nq13
  nq13.kl1`, `/usr/bin/time -p ./nq13`: `73712`, 0.49 s user, one run.
- **PIMOS `case(...)` sites.** `grep -rn 'case(pimp)\|case(pims)\|case(vpim)'`
  over the extracted `pimos.tar.Z` `src/`.
- **Opcode overlap and PSL census.** A Python script read three files:
  - PIMOS `src/library/assembler/inst_tab.kl1`: the `t(Name, ...)` rows
    not commented out;
  - VPIM `src/primitives/p_opecode_table.psl.c`: `#CONST_define Name 0xNNN`;
  - VPIM `src/**`: directive forms counted after stripping `/* */`
    comments.
- **S0 (2026-12-10).** M5 and M6 re-run with `pypy3 ref/pimm/m5_boot.py
  ~/pim-checkpoints/LINK.pkl --quota 1 --quota 1000000` and `pypy3
  ref/pimm/m6_mgtpn.py ~/pim-checkpoints/LINK.pkl` (`M5_CACHE`,
  `M6_CACHE` in scratch). The nq runs: `pypy3 ref/pimm/s0_nq.py --run
  ~/pim-checkpoints/LINK.pkl --prog nq13 --prog nq12 --prog nq8 --jobs 6
  --json OUT`, one forked process per (program, N, quota), six at once,
  on this host with a load average of about 18 from other agents' jobs;
  nq14 the same with `--prog nq14 --n 4 --quota 1000000`. The pins are
  `docs/s0_nq_results.json`, judged again by `s0_nq.py --check` in
  `run_tests.sh`.
- **Instructions per reduction.**
  `docs/oracle_suite_results.json` `programs[*].goal_instructions /
  reductions`.

The archives were extracted into the session scratchpad and read there;
none of their text is copied here beyond identifiers, counts and
short quoted phrases.
