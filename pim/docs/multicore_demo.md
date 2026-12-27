# PIM/m on multi-core: the demo (S5)

Stage S5 of the multicore sidequest (`docs/multicore_plan.md` §5, §6),
2026-12-10. The held PIMOS 3.6 boots to `Shell>>` on N PE threads of
an ordinary multi-core computer. Parallel KL1 programs are then typed
at its prompt, and they print their held answers. The PE threads belong
to the project's own emulator of PIM/m's KL1-B (`ref/native`, OURS).

"PIM/m on multi-core" is the name the owner chose (2026-12-10). "VPIM"
names ICOT's own, separate system.

## What runs

| Part | What it is | Label |
|---|---|---|
| PIMOS 3.6 (kernel, shell, Listener, KL1 compiler) | the held object modules, loaded and linked by the held IPL (the link checkpoint, `ref/pimm/longrun_ipl.py --reference --save`) | HELD |
| `cn` | the held shell command (`shell/utils/cn.kl1`): prints the PE's number and the node count | HELD |
| nq13, nq12, nq14 | KLIC 2.002's `disttest/nq13.kl1` and `disttest/nqueen.kl1`, read from the held tarball at run time; each answer is checked against `disttest/cmpdir` | HELD source, ICOT Free Software, NO WARRANTY |
| the ports of nq13, nq12, nq14 | `:- public main/0.` (or `main/1`), `@lower_priority` as `@priority($,-1)`; for nqueen.kl1, the board size as an argument (not argv) and `io:outstream` output | OURS (S0, `ref/pimm/s0_nq.py` "THE PORTS") |
| `io:outstream` | the klicshim, `ref/pimm/oracle_klic_shim.kl1` | OURS |
| MGTP/N `mgtpv0` + `util` | held whole, from `MGTP-N-KL1.tgz`; the goal typed as `INSTALL.j` prints it | HELD, ICOT Free Software, NO WARRANTY |
| the KL1-B emulator, one OS thread a PE | `ref/native` (Rust): a port of `ref/pimm/pimm.py` and `pimm_pe.py` | OURS |
| the inter-PE protocol, quiescence, module fetch | `ref/native/src/pe.rs`, `threads.rs`, `quiet.rs` | OURS, after TR-390 and `docs/multi_pe.md` |
| the FEP (console, files) | the Python stand-in `ref/pimm/fep.py`, served over the server's pipe | OURS (as in every `pimm.py` run) |
| the demo driver | `ref/native/demo.py`, and the server's `GO`/`STAT` (`src/serve.rs`) | OURS |

The rules the model adds, each OURS and each recorded where it lives:
- **S0's four rules** (`ref/pimm/pimm_pe.py`, ported to `src/pe.rs`;
  three since 2026-12-23).
  - A merger input meeting an external cell is unified with it by
    `%unify` to its owner. There are two cases, the input and its tail.
  - At `allow_resource_report`, a started shoen that is out of resource,
    with goals parked, reports `resource_low` again. This stood in for
    the ready-queue priorities; since 2026-12-23 the emulator has them
    (`src/sched.rs`), the Listener's monitor runs first as on PIM/m, and
    the rule applies only under the injection `no_prio`.
- **PIM/m's ready-queue priorities and the slit check**
  (`src/sched.rs`, 2026-12-23; `docs/native_full_support.md` rows 9, 20,
  21). HELD-SOURCE: VPIM's priority goal stack and resource cache, the
  firmware's entry layout. OURS: where a goal's priority is kept, the
  default for goals without one, and a chain's share of resource (half
  the least left in its shoens).
  - At the same point, foster parents still asking for resource are
    supplied (VPIM's order).
  - See `docs/multicore_plan.md` §6.1.
- **S4's stale-hook fix** (`src/machine.rs` bind_base, native only so far).
  A goal parked on a stopped shoen is not woken by a hook left over
  from an earlier suspension. The owner decided (2026-12-10) that it is
  to be ported into `pimm.py` (§7 item 7).
- **S5's re-request** (`src/pe.rs`, a foster parent's `supply_resource`;
  2026-12-23, ported to `ref/pimm/pimm_pe.py` the same day). A foster parent that a supply leaves still
  out of resource (left <= 0) asks its shoen again at once. HELD-SOURCE
  for the re-request: VPIM `src/functions/f_fp_recv_message.psl.c`
  (`docs/nonlocal/vpim.tar.Z`), where `f_SupplyFPResource_Sub` calls
  `f_FPRequestResourceWithoutLock_Sub` when less than
  `_RSC_ENOUGH_TO_CACHE_UNIT` is left and `f_FPReceiveSupplyResource`
  then sends `Request_Resource`; the firmware model has the same step
  (`ref/pimf/shoen.py` `_pk_supply_resource`). OURS: the test, left <= 0
  rather than VPIM's cache unit, the same test the first request uses.
  Without it a goal that ran past its resource in one go (a count of
  40000 on node 1: 75,912 units short, one supply is 65,536) stayed
  parked for ever and the console went dead. `ref/pimm/pimm_pe.py` has
  the same arm (the same test, flag, message and path name), so the two
  emulators follow one resource rule. The demo's `far` goal checks it on
  the native System, `ref/pimm/s5_far.py` (opt-in, M5's slim machine) on
  pimm_pe.py.
- **Mergers across PEs, as VPIM** (`src/instr.rs` merger_output,
  `src/pe.rs` pe_merger_bind, pe_merger_tail_other, level0;
  2026-12-23, native_full_support row 2; the same in
  `ref/pimm/pimm_pe.py`). Not new rules but three OURS bugs fixed to
  HELD-SOURCE, VPIM `src/functions/f_reduce_merger_unify.psl.c`:
  a merger output that is an external cell is unified through the
  protocol (`f_Unify_MGHOK_LIST_Sub`: an output that is not UNDF, EUNDF
  or a hook group goes to `f_UnifyRetryByDcode_Sub`), where it was
  written into the import cell and lost; a merger input or tail that
  meets an exported variable (EUNDF) takes the path as UNDF does
  (`f_Unify_MGHOK_UNDF_Sub`), where it stopped the run; and a module
  word (MOD, 0x27) goes between PEs as a module, not as code (its low
  bit is the tag). Without them a job after `set node = 1`, and any
  `@node` goal whose I/O went through a merger, left the console dead.
  S0's first two rules (an input meeting an external cell is sent to
  its owner by `%unify`) are still OURS: VPIM instead reads the
  external value eagerly and unifies on arrival
  (`f_Unify_MGHOK_EX_Sub`, a D-code `unify_retry` goal); both reach the
  same binding.
- **The heap limit** per PE: `heap_limit` = 24M cells, M6's value, on
  every run. PIMOS's collections run at goal switches. S0's 8M cells
  was tried first. On 8 threads the second compile, after nq13, stopped
  with `heap full: past the heap limit` (OBSERVED 2026-12-10).

## Running it

One command boots PIMOS on N threads, types every goal and checks
every answer:

```
cd pim
cargo build --release --manifest-path ref/native/Cargo.toml
M5_CACHE=~/pim-checkpoints/slim.pkl pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 16
```

It needs the link checkpoint LINK.pkl, which is not in git (1.1 GB); keep it and slim.pkl in `~/pim-checkpoints/` as `docs/quickstart.md` does.
It is made from the held objects by
`python3 ref/pimm/longrun_ipl.py --reference --save ~/pim-checkpoints/LINK.pkl`, in about
13 minutes (`docs/oracle_suite.md` "The checkpoint rebuilt").
`M5_CACHE` keeps the slimmed machine (17 MB), so the first run makes it
and later runs reuse it.

Options:
- `--n N`: the number of threads.
- `--goals cn,hist,files,nq13,nq12,nq14,mgtp,far`: the default.
  `hist` and `files` (2026-12-23, native_full_support rows 5 and 6) type
  history recall at the shell and the Listener, and a tour of the file
  commands (mkdir, cd, cat => file, ls with a wildcard, delete, undelete,
  expunge, rmdir, the compiler's `!ls`) into a home in the run's temp
  directory (`ref/pimm/fep_fs.py`); 5 steps, about 1 s. Their checks and
  injections: `demo.py`'s docstring and `ref/pimm/test_fep_fs.py`.
  `--shell --home DIR` keeps the files you write in DIR.
  With N < 6, `mgtp` is
  skipped and the run says so, because INSTALL.j's run places its
  workers on PEs 1-5. `far` (2026-12-23, S5's check) compiles
  `ref/native/far.kl1` and types `far:count(100000, X)@node(1).` and
  `far:work(4, 100000, R).` (min(N, 4) nodes); it needs N >= 2. On the
  code before S5 both give no answer: 4 FAIL lines, the same with `--det`
  (OBSERVED 2026-12-23, `--n 4 --goals cn,far`).
- `--det`: the deterministic round-robin instead of threads. Run once
  (`--n 2 --goals cn,nq8 --det`, PASS, `92`).
- `--window FILE`: the console text.
- `--json FILE`: the per-step record.

The table below comes from one command, which runs one fresh process
at a time:

```
M5_CACHE=~/pim-checkpoints/slim.pkl pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --table --reps 3 --mgtp-runs 5 --json T.json
```

What the demo checks (it prints `FAIL` lines and exits 1 on any miss):
- the boot ends at `Shell>> `;
- `cn` prints `Number of node = N`;
- each compile ends `Loaded` (or `Updated`);
- each queens answer is the cmpdir text, byte for byte;
- every queens goal ends `nothing left to run` with no goal left
  waiting and no anomaly;
- on N > 1 every PE reduces, and the PEs' reductions are at least the
  DERIVED clause count;
- MGTP/N gives `Result = unsat`, and the goals it leaves are exactly
  its unanswered `%read`s;
- on threads, the server checks WEC at every quiescence.

The check is proven discriminating (OBSERVED 2026-12-10). With
`--inject answer`, the ports' count starts at 1, and the run fails on
exactly the two answers (`73844`, `14310`); every other check passes.

**How the time is kept.** S4's harness sent every PE's memory from
Python to the server before each drive and brought the changed cells
back after it. That was about 14 of 17 s for nq13 on 16 PEs. The demo
puts the System into the server once, after building it, and then
drives it with `GO`. `GO` makes no copy before the drive and sends
none back, only a summary of counts. The window text comes from the
FEP stand-in, which stays in Python. A goal's wall time is therefore
its drive plus one pipe round trip. This covers the goals only. The
one put, which sends the built System to the server before the boot,
took 0.2-3.9 s per process in the table's runs (MEASURED), and it is
not in any row.

## The console (N = 16, 2026-12-10)

The text PIMOS wrote, from `--window`. Typed lines are not echoed by
the FEP stand-in, so they are shown here after `>`. The compiler's
listing is cut.

```
Login procedure starts.OK. Your initial program starts.
Good luck!
Shell>> > cn
Current node   = 0
Number of node = 16
Shell>> > compile  > !package work  > klicshim  > nq13_s0  > !exit
** KL1 Compiler **
...
"work:: main" Loaded
COMPILE> Shell>> > listener
*** KL1 LISTENER (V 3.600 20-May-93) ***
DEFAULT PACKAGE   : pimos
CURRENT DIRECTORY : >sys>user>pmpsi
[1] > default_package(work).
[2] > statistics.
 20 reductions
 0 msec
[3] > main:main.
73712
 153117247 reductions
 4 msec
[4] > exit.
Shell>> > compile  > !package work  > nqueen_s0  > util  > mgtpv0  > !exit
...
"work:: main" Updated
...
[5] > main:main(12).
14200
 25753118 reductions
 5 msec
[6] > main:main(14).
365596
 968818695 reductions
 9 msec
[7] > mgtpv0: main(1,5,3,[...],[...],[...],(1,1,2,YYNN),Result,Ncalc,Delta) .
 Delta =[((0,0,0),p(i({4},i(n({4}),{6}))),...]
 Ncalc = 21
 Result = unsat
 YYNN = yes
 572777 reductions
 32 msec
[8]
```

The Listener's `msec` is not wall time: it printed 4 msec for a goal
that ran for seconds. It is not used in the table. (The demo's goals
run on the instruction-counted clock. Since 2026-12-24 `--shell`, where
you type, runs on the wall clock, and there `msec` is elapsed time:
`native_full_support.md` row 11.)

## The table (2026-12-10)

**Host.** An Apple M4 Max with 16 cores: 12 performance cores and 4
efficiency cores, 64 GB. Rows past 12 threads run on more threads than
there are performance cores, and they are marked †.

**Load.** Other agents' jobs shared the host the whole time. The
1-minute load average was 58-200 during the runs, against 10-21 for
S4's runs (S4's numbers are given beside ours). Each row's load is the
median of its runs' load before the goal. Time on a host this loaded
is mostly time spent waiting for a core. The one-thread nq13 was
measured under `/usr/bin/time` at load 64-80 (MEASURED):
- the drive took 31.8 s;
- the whole process, server included, used 21.5 s user and 0.8 s sys
  CPU, about 3 s of which was set-up;
- so the goal itself used about 18-19 s of CPU, S4's 18.45 s.

The `GO` path is therefore not slower than S4's; the rest of the
drive was waiting for a core. The times below are upper bounds for
this host, and S4's lower-load times are the better guide to the
emulator's speed.

**How it was run.** `demo.py --table --reps 3 --mgtp-runs 5` ran 23
fresh processes, one at a time, and all 23 passed every check.

**The columns.**
- **drive**: the server's own time for the goal, the median of 3 runs
  with the range in brackets. MEASURED.
- **wall**: the Python side's time around the `GO` call. It exceeded
  drive by at most 1.5 ms in every run, because nothing is copied.
  MEASURED.
- The Listener's reductions (MEASURED) moved by at most two between
  runs:
  - nq13: 153,117,248 on 1-4 threads and 153,117,247 on 8-16, except
    one 16-thread run with 153,117,246. That run is outside S0's pins
    (...248 and ...247) and S4's "within one". It was not investigated
    (INFERENCE: a shim or merge goal reduced in a different
    interleaving).
  - nq14: 968,818,696 on 1 thread and 968,818,695 elsewhere, S0's
    pins.
- **RPS**: the Listener's reductions divided by drive. DERIVED.

**nq13** (`disttest/nq13.kl1`, 132 placed goals, answer `73712` in
every run):

| threads | drive s (MEASURED) | wall s (MEASURED) | load | speed-up (DERIVED) | RPS (DERIVED) | S4 drive s, load 10-21 (MEASURED) | pimm_pe.py s (MEASURED, S0) | KLIC 3.002 distributed s (MEASURED, `ref/klic_par`) |
|---|---|---|---|---|---|---|---|---|
| 1 | 37.98 (36.97-41.08) | 37.98 | 58 | 1.0x | 4.0M | 18.45 | 638 | 0.608 |
| 2 | 31.28 (30.92-35.45) | 31.28 | 146 | 1.2x | 4.9M | 9.61 | 566 | 0.359 |
| 4 | 16.17 (14.21-18.90) | 16.17 | 87 | 2.3x | 9.5M | 6.76 | 561 | 0.204 |
| 8 | 8.00 (7.00-10.39) | 8.00 | 125 | 4.7x | 19.1M | 4.31 | | 0.182 |
| 12 | 7.58 (5.07-8.16) | 7.58 | 131 | 5.0x | 20.2M | | | |
| 16 † | 6.30 (5.19-6.34) | 6.30 | 88 | 6.0x | 24.3M | 3.02 | | 0.249 |

**nq14** (`disttest/nqueen.kl1` with 14, 156 goals, answer `365596` in
every run):

| threads | drive s (MEASURED) | wall s (MEASURED) | load | speed-up (DERIVED) | RPS (DERIVED) | S4 drive s, load 10-12 (MEASURED) | pimm_pe.py s (MEASURED, S0) | KLIC 3.002 distributed s (MEASURED, `ref/klic_par`) |
|---|---|---|---|---|---|---|---|---|
| 1 | 250.63 (232.66-252.19) | 250.63 | 87 | 1.0x | 3.9M | 112.7 | | 3.749 |
| 2 | 231.02 (216.76-289.33) | 231.02 | 147 | 1.1x | 4.2M | | | 1.947 |
| 4 | 115.81 (104.02-124.30) | 115.81 | 84 | 2.2x | 8.4M | 50.7 | 2,981 (one run) | 1.108 |
| 8 | 54.24 (45.34-73.71) | 54.24 | 129 | 4.6x | 17.9M | 31.7 | | 0.795 |
| 12 | 48.99 (35.61-50.72) | 48.99 | 125 | 5.1x | 19.8M | | | |
| 16 † | 40.31 (31.11-42.24) | 40.31 | 85 | 6.2x | 24.0M | 16.2 | | 1.842 |

Notes on the comparison columns:
- **pimm_pe.py**: the S0 pins (`docs/s0_nq_results.json`, quota
  1,000,000). It runs every PE in turn in one PyPy process.
- **KLIC 3.002 distributed**: `ref/klic_par/README.md` "Measurements",
  load 31-55. KLIC compiles KL1 to C. The nq13 column is its
  `nq13.kl1` row, the nq14 column its nqueen 14 row. KLIC was not run
  on 12 workers.
- **S4 drive**: `ref/native/README.md` "Threads (S4)". It is the same
  emulator, measured through S4's put/get harness, whose drive time
  excluded the transfer.

**Beside the table** (the machines of the 1990s; `docs/multicore_plan.md` §2.1):

| Figure | Value | Label |
|---|---|---|
| PIM/m, one PE, `append` | 615 KLIPS | PRINTED (`M92` p. 425) |
| PIM/m, one PE, nrev1500 / nrev5000 | 600 / 411 KRPS at 65 ns | PRINTED ([P10] Table 1) |
| PIM/m, 256 PEs | no aggregate rate printed. The ceiling is 256 x 615K = about 157M LIPS on `append`, if every PE ran `append` with no communication | DERIVED (an upper bound, never a measured rate) |
| This demo, 16 threads, nq13 / nq14 | 24.3M / 24.0M RPS, at load about 85 | DERIVED from MEASURED |

At load about 85, 16 threads ran the queens at about 24M reductions a
second. That is about 40 times the printed one-PE rate of PIM/m, and
about a sixth of the DERIVED 256-PE ceiling. The ceiling counts `append`
logical inferences with no communication. That is not the same unit as
reductions of a placed search, so neither number is a measured rate
for the same work.

**MGTP/N on 6 threads** (`mgtpv0`, INSTALL.j's goal, workers on PEs
1-5; 5 runs, each from a fresh boot, load 83-88):

| | Result | Ncalc | reductions | time | rate |
|---|---|---|---|---|---|
| PIM/m, 6 PEs (`INSTALL.j`) | unsat | 18 | 385,832 | 2,367 ms | about 163K RPS (DERIVED) |
| this demo, 6 threads, 5 runs (MEASURED) | unsat, 5 of 5 | 23 in each run | 686,365-786,433 (median 706,366) | drive 0.50-0.65 s (median 0.53) | about 1.3M RPS (DERIVED, median reductions / median drive) |
| the deterministic mode, 6 PEs, quota 1,000,000 (M6 pin, MEASURED) | unsat | 21 | 585,215 | | |
| the 16-thread demo run above (MEASURED; workers on PEs 1-5) | unsat | 21 | 572,777 | 0.47 s | |
| an earlier 16-thread demo run, before the final code (MEASURED) | unsat | 18 | 392,396 | 0.55 s | |

Ncalc and the reductions depend on the schedule. MGTP/N's master races
each step's test against the next step's job, and merge/2 orders the
candidates as they come (`ref/pimm/m6_mgtpn.py` "PINS"). Only `unsat`
is fixed by KL1. The 6-thread runs counted about 1.8 times PIM/m's
printed reductions (median), in about a quarter of its printed time.

## The deterministic mode after rows 9, 20, 21 (2026-12-23, ported 2026-12-24)

With `src/sched.rs` on, M5, M6 and S0 no longer met pimm_pe.py's pins
(2026-12-23; with `PE_NATIVE_INJECT=no_prio,no_consume,no_bell` they
PASSED). On 2026-12-24 the rules were ported to `ref/pimm/pimm_pe.py`
("The scheduler"; `PE_NATIVE_INJECT=no_prio,no_consume` turns them off
there too) and the rungs re-run on it and re-pinned (pypy3, M5's slim
machine `pimos36-slim-c05ec9cb.pkl`), MEASURED:
- m1-m4 `m_native.py --diff`: IDENTICAL (21, 54, 38, 82 lines), the
  rules on in both.
- M5: `PASS (12 runs)` on both. The pin moved is System(1) to the
  prompt: 8,558,059 -> 8,566,165 instructions (SYS1_PROMPT, with 119
  FEP messages: the same requests as pimm.Machine's in another order,
  one clock answer a tick later). pimm.Machine's boot (PROMPT) is
  unchanged, and System(1) under `no_prio,no_consume` still equals it
  exactly (checked). The app runs' instructions are printed, not
  pinned: e.g. sample9 N=4 quota 1,000,000 PE 0 10,136,571 (was
  10,129,873), qsort N=4 10,488,657 (was 10,481,956). Native's stdout
  is pimm_pe.py's but the seconds and the Python run's own `fep:` line.
- M6: `PASS (8 runs)` on both, Ncalc unchanged everywhere; two pins
  moved: (6, 1, 5, quota 1) 1,615,889 -> 1,442,959 reductions, (5, 0,
  4, quota 1) 1,278,064 -> 1,278,066.
- S0 (`docs/s0_nq_results.json`, all 19 runs re-pinned; native
  `m_native.py s0_nq --run --prog nq8 --prog nq12 --prog nq13`: `PASS
  (18 runs)`, every recorded field equal to pimm_pe.py's, windows,
  paths and messages too). The answers are unchanged (92, 14200,
  73712, 365596); every instruction and reduction count on PE 0 moved
  (e.g. nq8 4 PEs quota 1,000,000 PE 0 15,368 -> 15,386 reductions;
  nq14 4 PEs quota 1,000,000, re-run on pimm_pe.py only, 1,804 s: PE 0
  238,362,953 -> 238,363,226 reductions, 3,972,426,279 -> 3,972,431,033
  instructions, the Listener's 968,818,695 unchanged), the other PEs'
  did not; the Listener's reductions are now the same
  in every run of a program (39,938, 25,753,118, 153,117,246; they were
  39,938-39,939, 25,753,118-25,753,119, 153,117,247-153,117,248). The
  windows changed in two numbers: those reductions, and the msec line
  (nq12 on 1 PE `4 msec` -> `62790 msec`). Which rule moves them,
  MEASURED (nq8 and nq12, all 12 runs): under
  `PE_NATIVE_INJECT=no_prio,no_consume` every recorded field, windows
  included, equals the old pins; nq8 on 1 PE under `no_prio` alone
  equals the old pins, under `no_consume` alone the new ones: the
  priorities (row 9) move them, the slit check does not. Why
  (INFERENCE, not traced): with the priorities the Listener's goals
  read the timer before the query runs and after it, where the LIFO
  queue ran the query first; the clock counts instructions, so this
  msec is the model's, not PIM/m's. nq13's runs no longer take
  the path `resource_low again after allow_resource_report` (the rule
  applied only under `no_prio` until 2026-12-27; it applies always since:
  a job over 4 PEs that took the shoens above it past one whole grant
  ended with no answer, `src/pe.rs` pe_allow_shoen_resource_report).
- `ref/pimm/s5_far.py`: PASS (the answer with the rules; the S5 arm
  reached under `no_consume`); `--inject old` caught (2 FAIL lines, the
  no_consume run's), as native's far_no_consume step.
- `ref/pimm/sched_pe.py` (new): demo.py's sched goals r21, r20, r20far,
  r9, r9low on 2 and 4 PEs of pimm_pe.py: PASS; native's System prints
  the same; injections `no_consume` (r21) and `no_prio` (r20, r9, r9low,
  the stop) the same on both.

## The deterministic mode after S5 (re-checked 2026-12-10)

S5 adds `GO` and `STAT` only; `PUT`, `RUN` and `DRIVE` are unchanged.
The `pe_native` change (removing a fork's own temp directories) touches
no run path. Re-run on this tree, all identical:
- M1-M4: `m_native.py --diff` IDENTICAL, with 21, 54, 38 and 82 lines.
- M5 (`--quota 1 --quota 1000000`): `PASS (12 runs)` both ways. The
  72 lines are identical except for the seconds. `longrun_ipl`'s own
  `go:` and `fep` lines are printed by the Python run only.
- M6: `PASS (8 runs)` both ways, 56 lines identical except for the
  seconds.
- S0: `m_native.py s0_nq --run --prog nq8 --prog nq12 --prog nq13`
  gives `PASS (18 runs)`, every recorded field equal to the pins.
- The 21 KLIC programs (`fep_bridge.py`, a snapshot exported from
  today's PROMPT.pkl): 21 of 21 IDENTICAL.
- `cargo test`: 13 passed.

No `pe_native_*`, `m_native_*` or `pim_demo_*` directory was left in
`$TMPDIR` after these runs.

## What it is not

- **Not PIM/m's hardware, and not cycle-accurate.** It runs PIM/m's
  KL1-B instruction set, as `pimm.py` models it, on one OS thread a PE.
  There are no microcode, no PIM/m network, no clock and no cache.
- **Not unmodified in every part.** The PIMOS and program binaries are
  the held ones. The emulator carries OURS rules, listed under "What
  runs":
  - S0's three remaining rules (the merger's two cases and the foster
    parents' supply);
  - the priority store and the slit check's share (`src/sched.rs`);
  - S4's stale-hook fix;
  - S5's re-request (its HELD-SOURCE step with an OURS test);
  - the heap limit.

  The FEP is the project's stand-in, as in every `pimm.py` run.
- **Not a boot from the IPL.** The demo starts from the link
  checkpoint: the held IPL's load and link of the 20 PIMOS files, run
  once on `pimm.py` and saved. From there to `Shell>>` takes 0.3-0.4 s
  on the emulator.
- **Not PIM/m's schedule.** The ready queue has PIM/m's priorities, but
  goal distribution between PEs and the threads' timing are the model's.
  MGTP/N's Ncalc differs from the print (18 to 23 against 18 printed;
  `docs/multi_pe.md` §5 M6).
- **Not a like-for-like rate against PIM/m.** RPS on placed N-queens is
  not LIPS on `append`. The 256-PE figure is a DERIVED ceiling, not a
  rate PIM/m was measured at. This page compares with it only as a
  labelled bound.
- **Not tuned, and not on a quiet machine.** The emulator interprets
  KL1-B instruction by instruction. KLIC, which compiles KL1 to C, ran
  the same queens about 25-70 times faster on this host. That ratio is
  DERIVED from the two tables' times, which were taken at different
  loads: ours at 58-200, KLIC's at 31-55. At comparable load, S4
  measured 25-29 times. The times were taken
  under a load average of 58-200 from other jobs. The scaling past 8
  threads, and the rows past 12 (†), reflect that load as much as the
  emulator.
