# ref/native: the native KL1-B emulator (OURS, multicore_plan.md S2 / A1)

A Rust port of `ref/pimm/pimm.py` (the KL1-B instruction-level
reference of PIM/m) and of `ref/pimm/pimm_gc.py` (its collector): one
PE, deterministic, running the held PIMOS objects unmodified from the
PROMPT checkpoint. It is a port, not a new reading: every instruction
is pimm.py's `i_*` method, one Rust function each, in the file's order,
and every INFERENCE/OURS rule of pimm.py is carried as it is. An
instruction pimm.py refuses, this refuses with the same text; one this
port does not have stops the run loud ("Not ported" below). S4's fix
(a stale hook of a goal parked on a stopped or exhausted shoen wakes
nothing, `src/machine.rs` bind_base, OURS) was found here first and
ported back into pimm.py on 2026-12-10 (blob `54ce597b`, owner decision
7, `docs/multicore_plan.md` §7), so it is no longer a departure.
S5's re-request (2026-12-23, `src/pe.rs` a foster parent's
`supply_resource`: still out of resource after a supply, it asks
again; HELD-SOURCE step from VPIM `f_SupplyFPResource_Sub`, OURS test
left <= 0) was ported to pimm_pe.py the same day (blob `b33a8841`, the
same arm), so it is no longer a departure: `docs/multicore_demo.md`
"What runs", checked by `demo.py`'s `far` goal here and by
`ref/pimm/s5_far.py` on pimm_pe.py. The rungs never reach it:
`m_native.py --diff` m1_gc, m2_read, m3_gc, m4_shoen all IDENTICAL
after it (2026-12-23).

Ported from pimm.py blob `5efa23ca5f83809014c6b724e5b2aa92a9478b6a` (blob
`54ce597b916a2ce350985cb91ded875482cbaa26` is it plus S4's fix ported
back, 2026-12-10: nothing to port here) (S2 ported
`9643c2a9`; S0 added only the `merger_tail_other` hook, ported) and
pimm_gc.py blob `9793ad1cb3f7107349d5d1b8b2a0b24d8a072305`. A change
to either needs the same change here; `tracediff.py` finds where they
part. N PEs (S3): pimm_pe.py blob
`9eb40d3abfeab409d72c061119025160a29d046d` (with S0's four rules; blob
`c3418c1bc9037c85e552adba110334aebd0e244b` is it plus the S4 path count,
2026-12-10, already here; blob `b33a884172d94e24d2f96598bef484d075abff89`
is that plus S5's re-request ported from here, 2026-12-23: nothing to
port), "N PEs" below;
`pe_tracediff.py` finds where they part.

On 2026-12-27 `send_unify` changed here and in pimm_pe.py alike (OURS):
an external cell unified with a shared external cell keeps its import
entry (before, the next use stopped with `KeyError: <import>`; found by
`recon/timewarp_router` on 3 PEs, tests/pes.rs
`an_import_reached_through_a_shared_one_is_kept`). Checked that day on a
15 GB machine: `m_native.py --diff` m1_gc and m3_gc IDENTICAL; m2_read and
m4_shoen did not fit in memory there and were not compared. Known limit: export
entries are never reused, so a run stops after 2^20 exports by one PE.

The same day, on Systems of more than one PE:
- a collection wanted is taken at the next reduction, VPIM's
  `_PAGE_ALLOC_FAIL_EVENT` (`src/sched.rs`), and the heap limit gives an
  eighth more until then (OURS); before, a goal going on by execute, or
  one large vector, stopped with "heap full: past the heap limit". Native
  only, as the other slit rules are;
- a variable bound to a variable takes over the pointer's MRB (HELD-SOURCE,
  VPIM `f_IfSuccessActUnifyWithPtrMRBX`; pimm_pe.py too); before, two
  readers could be reported as a deadlock. `master` did so on `recon/phi`;
- floats go between PEs (the lines of branch cloud/pimos-kl1-apps).
Each but the last has a test in tests/pes.rs that fails without it.

## Results (2026-12-10)

The 21 KLIC oracle programs (`ref/pimm/oracle_suite.py`, set `klic`)
from PROMPT.pkl, judged by `oracle_suite.judge` and compared with
`docs/oracle_suite_results.json` in every judged field but `wall`
(outcome, detail, output, exact, instructions, goal instructions,
reductions, msec, stop, deadlocks, window):

- **21 of 21 identical.** 20 are identical to the pin as it stands.
  `prio` stops at the same instruction (8,301,579) with the same
  refusal (`enqueue_goal_with_priority ... 1 arguments`), but the heap
  address in the refusal's text is `(6, 3848773323)` where the pin
  has `(6, 3844652127)`. The pin (64b4b6d9, 2026-12-05) is older than
  pimm.py 87ec38d5 (2026-12-07, floats follow the held microcode) and
  than the PROMPT.pkl now in `~/pim-checkpoints` (2026-12-09); which of
  the two moved the address was not established. Today's pimm.py, from
  that checkpoint, gives `3848773323` too, and `tracediff.py prio`
  finds its whole trace and the binary's IDENTICAL (629,446,638 bytes,
  every I R A V M W G Q E C S B K line). `fep_bridge.py` shows it as
  `IDENTICAL*` (its `STALE` table). The pin is not re-pinned here: that
  is the oracle suite's, for its owner.
- **The 117 PDSS programs (sets `pdss_test`, `pdss_sample`) are
  identical too**, judged the same way: 46 to the pin, and the other 71
  to today's pimm.py (`oracle_suite.py --run` of those 71 on PyPy,
  2026-12-10; `fep_bridge.py --pimm DIR` shows them `IDENTICAL+`).
  Those 71 differ from the pin only in fields that carry a heap or code
  address (the console's `C` words, a refusal's `at PC` or word), as
  prio does: the same pin age. The nine port injections
  (`oracle_suite.PORT_INJECTIONS`, `fact@mul` ...) were not run here.

How it was found and fixed: `tracediff.py prio`'s first run (before the
binary took run_one's heap limit) put the first difference at the
first goal switch: pimm.py's trace had `K gc 32768 80851547 80851547
82111505 a89bc596`, the binary's none. With `--heap-limit` the traces
are identical to the end. That is the one divergence the lockstep found:
the first build never collected, and 20 of the 21 matched even so.

## `run`'s options for a long application (2026-12-27, cbcdss)

- `--priorities`: the ready queue with PIM/m's priorities (`src/sched.rs`,
  "The ready queue" below) on the one PE of `run`, as a PE of a System has
  it. Without it `run` keeps pimm.py's one LIFO, which ignores
  `@priority`, so its traces still match pimm.py's. A program can depend on
  the order: cbcdss's rule translator (trans.kl1 input_production_rule/9,
  `@priority($,-100)`) waits that way for PIMOS's reader to unify a term's
  equal variables; under the LIFO it ran first, every variable of a rule
  became a different one, and the generated network never fired its fourth
  rule (`psi/readme/cbcdss.md`).
- `--heap-insurance N`: how far below `--heap-limit` a collection is asked
  for (default 4,096 cells, pimm.py's). A program that allocates more than
  that at once can run past the limit first.

## Speed (measured 2026-12-10)

**What was run.** The 21 KLIC programs one at a time (`--jobs 1`), each
from the loaded checkpoint to its stop, three passes each side, the
median per program (docs/speed_e1.md's median of 3).
- **pimm.py.** `pypy3 -I ref/pimm/oracle_suite.py --run PROMPT.pkl DIR
  --jobs 1 NAMES` (PyPy 3.12). Its time is run_one's `wall`: the run,
  the files served and the first collection, not the pickle's load.
- **Native.** `python3 -I ref/native/fep_bridge.py SNAP DIR --jobs 1`.
  Its `wall` is the same span as pimm.py's plus the binary's start and
  the snapshot's load (0.06-0.11 s); its `run s` is the binary's run
  alone (the FEP over the pipe and the first collection included).
- **Machine reductions.** The machine's own count: every reduction,
  PIMOS's included, the same in both since the traces are identical. It
  is not the program's statistics.
- **The load.** The host's load average was 8-14 (other agents' jobs)
  for both, and no other job of this work ran beside them.

**The headline, wall against wall:** 30.8M instr/s native against
1.55M for pimm.py under PyPy over the 21, **20x**. On the binary's run
time alone it is 36.7M instr/s, 24x.

| program | instructions | machine reductions | pimm.py PyPy wall s | native wall s | native run s | pimm.py M instr/s | native M instr/s (wall) | native M red/s (wall) | speed-up (wall) |
|---|---|---|---|---|---|---|---|---|---|
| atomfunc | 13,194,738 | 813,681 | 11.2 | 0.5 | 0.43 | 1.18 | 26.4 | 1.63 | 22 |
| deriv | 10,148,898 | 622,800 | 9.6 | 0.5 | 0.37 | 1.06 | 20.3 | 1.25 | 19 |
| fact | 7,928,520 | 487,908 | 8.5 | 0.4 | 0.34 | 0.93 | 19.8 | 1.22 | 21 |
| hanoi | 8,602,859 | 530,433 | 8.8 | 0.4 | 0.34 | 0.98 | 21.5 | 1.33 | 22 |
| iotest | 8,672,404 | 536,505 | 11.2 | 0.7 | 0.65 | 0.77 | 12.4 | 0.77 | 16 |
| kkqueen | 22,578,532 | 1,292,316 | 11.3 | 0.5 | 0.46 | 2.00 | 45.2 | 2.58 | 23 |
| life | 27,146,713 | 1,390,978 | 14.0 | 0.7 | 0.60 | 1.94 | 38.8 | 1.99 | 20 |
| mastermind | 40,585,585 | 2,322,041 | 13.4 | 0.7 | 0.60 | 3.03 | 58.0 | 3.32 | 19 |
| merge | 8,660,261 | 541,263 | 8.9 | 0.5 | 0.36 | 0.97 | 17.3 | 1.08 | 18 |
| parsetest | 9,737,332 | 600,829 | 8.5 | 0.5 | 0.38 | 1.15 | 19.5 | 1.20 | 17 |
| pascal | 11,031,346 | 676,694 | 9.9 | 0.5 | 0.41 | 1.11 | 22.1 | 1.35 | 20 |
| pp | 8,384,078 | 533,701 | 8.7 | 0.4 | 0.35 | 0.96 | 21.0 | 1.33 | 22 |
| primes | 22,361,943 | 1,342,045 | 10.7 | 0.5 | 0.42 | 2.09 | 44.7 | 2.68 | 21 |
| primesp | 9,287,289 | 570,168 | 9.0 | 0.5 | 0.37 | 1.03 | 18.6 | 1.14 | 18 |
| prio | 8,301,579 | 510,503 | 8.7 | 0.4 | 0.34 | 0.95 | 20.8 | 1.28 | 22 |
| puzzle | 70,172,375 | 3,445,864 | 23.4 | 1.2 | 1.08 | 3.00 | 58.5 | 2.87 | 20 |
| qlay | 11,662,796 | 699,301 | 9.7 | 0.5 | 0.40 | 1.20 | 23.3 | 1.40 | 19 |
| qsort | 8,649,811 | 532,265 | 8.8 | 0.5 | 0.36 | 0.98 | 17.3 | 1.06 | 18 |
| turtles | 20,440,211 | 1,152,207 | 12.4 | 0.6 | 0.52 | 1.65 | 34.1 | 1.92 | 21 |
| vecstr | 8,201,501 | 506,281 | 8.7 | 0.4 | 0.34 | 0.94 | 20.5 | 1.27 | 22 |
| wave | 21,092,162 | 1,271,496 | 14.9 | 0.7 | 0.58 | 1.42 | 30.1 | 1.82 | 21 |
| **all 21** | **356,840,933** | **20,379,279** | **230.3** | **11.6** | **9.71** | **1.55** | **30.8** | **1.76** | **20** |

pimm.py ran the 21 at 0.088M machine reductions a second overall.

Every run starts the same way:
- the first collection of the checkpoint's 80.8M cells;
- some 7.9M instructions of PIMOS (the compile and the listener) before the program.

That start is most of a small program's time: fact takes 8.5 s on pimm.py and 0.34 s natively.

The marginal rate takes puzzle less fact, 62.2M instructions, on the medians:
- pimm.py: 4.2M instr/s (14.9 s);
- native: 78M instr/s (0.80 s), 19x.

Run four at a time (`--jobs 4`), the binary finishes all 21 in about 4 s of wall time.

## The parts

| file | what |
|---|---|
| `export_image.py` | PROMPT.pkl to a snapshot directory (below); read-only on the pickle (14 s under PyPy) |
| `src/word.rs` | the word (tag, value), the tags, the layout constants (`pimm_layout.py`) |
| `src/clock.rs` | row 11 of `docs/native_full_support.md`: with `PIMNATIVE_WALLCLOCK` set (`demo.py --shell` sets it, not with `--det` or `--sim-clock`) every PE's system timer reads the wall clock and an alarm with nothing else to run waits for its time; unset, the instruction-counted clock as in pimm.py. Native only |
| `src/machine.rs` switches | off unless set, and never set in a lockstep or trace comparison (they leave pimm.py's order of cells): `PIMNATIVE_BIND_MARKS`, a bind through a marked reference keeps the mark, as PDSS does (`psi/readme/cohlex.md`); `PIMNATIVE_VECTOR_MRB_OFF`, a new vector is singly referenced, and `PIMNATIVE_HEAP_INSURANCE=N`, N cells kept free for one reduction (`psi/readme/strtgysh.md`) |
| `src/machine.rs` | `Machine` (pimm.py's class Machine: memory, registers, scheduler, goals, shoen, exceptions, deadlock detection, clock, alarms, SCSI) and `Static` |
| `src/instr.rs` | the instructions, `i_*` for `i_*`, and the merger; `handler_for` the name table |
| `src/gc.rs` | pimm_gc.py's Collector; its `K gc LO HP TO TOP SUM` line (FNV-1) |
| `src/float.rs` | pimm.py's single-float rounding (`round_f32`, `int_to_f32`, `f32_op`: exact, ties away), with a small big integer |
| `src/snapshot.rs` | loading a snapshot; the decode tables (as `Machine.opname`); `blank()` for a machine with nothing run |
| `src/play.rs` | `lockstep_shell.play`'s loop (run, SCSI poll, alarms, the FEP's idle script) and its stop strings |
| `src/device.rs` | the FEP seam: `trait Device`, `PipeDevice` (the bridge), `NoDevice` |
| `src/json.rs` | a small JSON reader (the crate has no dependencies, so it builds offline) |
| `src/main.rs` | `pimnative run SNAPDIR [--budget N] [--heap-limit N] [--insurance N] [--prio] [--alarms N] [--trace FILE] [--pipe]`; `pimnative f32diff FILE`; `pimnative serve` |
| `src/pe.rs` | pimm_pe.py: `System` (the round-robin, delivery, the randomized schedule), the PE methods, the messages, the tables, WEC, fetch, the shoen accounting, the native injections (`INJ_*`) |
| `src/load.rs` | idle, GC, message counts and encode/decode time logged into the records `processor_profile` installed (row 47): layouts HELD (VPIM), values measured, under the wall clock only, so the traces against `ref/pimm` are unchanged |
| `src/prof.rs` | the profiling shoen (`create_profiling_shoen`, `shoen_profile`, the counts and `profiling_information`; `docs/native_full_support.md` rows 8, 22): native only, `ref/pimm` has no profiling (its throw packets carry flag 0, so traces without profiling are unchanged) |
| `src/pyd.rs` | `PyDict` (a Python dict's order) and `PV` (a Python value of the System's log) |
| `src/sysio.rs`, `src/serve.rs` | a System's state in and out (base, put, get) and the server `pe_native.py` talks to; `drive`, m5_boot's loop |
| `tests/tiny.rs` | `cargo test`: a program built cell by cell (10! by a guarded loop), a collection, a refusal, two goals' order with and without `--priorities`, `Machine: Send`; no checkpoint (with `src/float.rs`'s held cases, in `tools/quick_checks.sh`) |
| `tests/pes.rs` | `cargo test`: the same loop on every PE of a System, 20 randomized schedules, `PyDict`'s order, `System: Send` |
| `src/threads.rs` | S4: the System on OS threads, one a PE (`PE_NATIVE_THREADS=1`), the threaded drive, WEC at each quiescence, the watchdog; `Leave`: a drive that ends while a background job runs (row 3) |
| `src/trace.rs` | row 7 of `docs/native_full_support.md`: trace and spy modes (`apply_tracing`, `apply_spying`, exception 13), native only, not in pimm.py |
| `src/quiet.rs` | S4: the inboxes (a FIFO per sender), the quiescence count, the abortable barrier, the `Q_*` injections, the way out of a run that leaves off (`leave`) |
| `tests/quiet.rs` | `cargo test`: the network and detector alone under N threads, the control and the three `Q_*` faults; no checkpoint |
| `pe_threads.py` | S4's answer-level checks: seeded and threaded runs judged by answers, the injections, `--speed` |
| `pe_native.py` | pimm_pe.System.run (and m5/m6's drive loop) on the native System, in-process patches only |
| `m_native.py` | a rung (m1_gc ... m6_mgtpn) run on it; `--diff` both ways |
| `pe_tracediff.py` | the N-PE lockstep: whole traces, a line after its PE, the first differing line |
| `pe_inject.py` | the N-PE discriminating checks (below) |
| `pe_speed.py` | the N-PE speed table |
| `fep_bridge.py` | the FEP (ref/pimm/fep.py) in Python, and the oracle runner |
| `ifs_uncovered.py` | the PIMOS entries the IFS sweep never had and the FGCS'92 benchmarks (`docs/ifs_uncovered.md`): `--run`, `--check` (no checkpoint); rows in `ref/pimm/ifs_rows_uncovered.py`; a TCP server stand-in and a host `unix:system` for the rows that name one |
| `helic2_port.py`, `helic2/` | New HELIC-II's reasoning system DRS and debate system (IFS 100, `drs/`, `cui/`) ported from KLIC to PIMOS, OURS |
| `fgcs92/` | pentomino and best-path rebuilt (`docs/fgcs92_benchmarks.md`), OURS |
| `demo.py --shell --net` | PIMOS on the network, 127.0.0.1 only: its TELNET, its tcpip logins, a KL1 program's sockets (`../pimm/fep_net.py`, `fep_remote.py`). See [`../../docs/network.md`](../../docs/network.md). |
| `winpng.py` | PNGs of `windows.py`'s windows from a `shell_check.py --out` transcript (`--at LINE PNG`; HELD test_11 and windev.py's font ladder, a missing glyph a FINDING and exit 1, never a box); OURS, a viewer. First used for row 27's screens (2026-12-27) |
| `tracediff.py` | the lockstep: pimm.py and the binary with whole traces, the first differing line |
| `inject.py` | the discriminating checks (below) |
| `f32diff.py` | the float rounding against pimm.py's: 250,000 random and edge cases, 0 differ (no checkpoint) |

## Running

```
cd pim
cargo build --release --manifest-path ref/native/Cargo.toml
pypy3 -I ref/native/export_image.py ~/pim-checkpoints/PROMPT.pkl SNAP     # once a pimm.py change
python3 -I ref/native/fep_bridge.py SNAP OUT [--jobs 4] [NAME ...]       # default: the 21 KLIC
pypy3 -I ref/native/tracediff.py SNAP ~/pim-checkpoints/PROMPT.pkl NAME OUT
python3 -I ref/native/inject.py SNAP WORK
python3 -I ref/native/f32diff.py                                         # no checkpoint
cargo test --release --manifest-path ref/native/Cargo.toml               # no checkpoint
# the IFS sweep's rows (docs/ifs_apps.md 7): one PE from SNAP, or on their PEs
python3 -I ref/native/ifs_native.py --run SNAP OUT --jobs 4
M5_CACHE=SLIM python3 -I ref/native/ifs_native.py --pes OUT
# N PEs (S3): the rungs, unchanged, on the native System
python3 ref/native/m_native.py --diff m1_gc OUT                         # m1_gc .. m4_shoen: IDENTICAL or the line
M5_CACHE=SLIM pypy3 ref/native/m_native.py m5_boot ~/pim-checkpoints/LINK.pkl
M5_CACHE=SLIM M6_CACHE=DIR pypy3 ref/native/m_native.py m6_mgtpn ~/pim-checkpoints/LINK.pkl
M5_CACHE=SLIM pypy3 ref/native/pe_tracediff.py ~/pim-checkpoints/LINK.pkl 2 OUT [--app qsort]
pypy3 ref/native/pe_tracediff.py --check m4_shoen OUT
python3 ref/native/pe_inject.py BASEDIR WORK
M5_CACHE=SLIM pypy3 ref/native/pe_speed.py ~/pim-checkpoints/LINK.pkl
# threads (S4): the matrix, the injections, the speed table
M5_CACHE=SLIM pypy3 ref/native/pe_threads.py ~/pim-checkpoints/LINK.pkl --what nq8,nq12,m5,m6,nq13 --seeds 20 --threads 20
M5_CACHE=SLIM pypy3 ref/native/pe_threads.py ~/pim-checkpoints/LINK.pkl --injections WORK [NAME ...]
M5_CACHE=SLIM pypy3 ref/native/pe_threads.py ~/pim-checkpoints/LINK.pkl --speed --prog nq13 --n 1,2,4,8,16 --reps 3
# the demo (S5): PIMOS on N threads, goals typed at its prompt; the table
M5_CACHE=SLIM pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 16
M5_CACHE=SLIM pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --table --reps 3 --mgtp-runs 5
```

The snapshot is about 650 MB and is never committed. `fep_bridge.py`
needs a snapshot exported from the checkpoint and pimm.py it is
compared against (state.json's `pimm_sha` records the pimm.py blob).
The suite (`run_tests.sh`) does not run the oracle comparison: it
needs the checkpoint. `cargo test` needs none and takes under a second
once built.

## The snapshot (format 1)

`export_image.py` checks the machine is between runs (the assertions of
`lockstep_shell.restore_ops`), that memory below the heap is the image
and the stubs cell by cell, and that every cell is a (tag < 256, 32-bit
value) pair; then writes:

- `mem.bin`: memory from the load address (0xE0000000) to hp, one
  little-endian u64 a cell: bit 63 set for a cell that was written (a
  key of pimm.py's memory dict), bits 32-39 the tag, bits 0-31 the
  value; 0 for a cell never written (14,071 of PROMPT's 80,847,450).
  The first `code_cells` (image + stubs, 18,697) are the code.
- `state.json`: the registers (`reg`, `argv`, `wk`), `sp`,
  `sp_single`, `pc`, `rq`, `shoen`, `chain`, `next_atom`, `steps`,
  `reductions`, `nsusp`, `builtin_waits`, `goal_waits`, the SCSI
  counters and the waiting commands, `heap_limit`, `gc_count`,
  deadlock detection's tables (`dl_void`, `dl_alone`), the stub table,
  the opcode-name tables (`names`: `key`, `atom`, `functions`,
  `optab`, exactly what `Machine.opname` reads), `load`, `size`, `hp`,
  `image_cells`, `code_cells`, `pimm_sha`.
- `fep.pkl`: the FEP object, `loaded` and the checkpoint's info,
  pickled for the bridge.

## The FEP bridge

The FEP stays `ref/pimm/fep.py`. The binary (`--pipe`) asks one line on
stdout and reads one answer on stdin:

| request | answer | fep.py |
|---|---|---|
| `MAXBUF` | `N` | `MAX_BUFFER` |
| `CMD unit lun cdbhex length dir ticks outhex\|-` | `NONE`, `OK result datahex\|-`, `FEPERROR text`, `EXC text` | `ticks = ...; command(...)` |
| `IDLE` | `1` or `0` | `idle()` |
| `DONE {json}` | (none: the run's end) | |

Before the run `fep_bridge.run_one` does to the FEP what
`oracle_suite.run_one` does (the program's files served, ifs_sweep's
listing and write files, `serve_written`, the heap limit
`ifs_sweep.HEAP_LIMIT`) and what `lockstep_shell.play` does for a
prompt checkpoint (`open_file`, `list_dir`, the typed lines as the
script). After it, run_one's result dict is built from the DONE line
and the FEP's log (the window), and judged.

## The IFS sweep's rows, and a PE's memory (2026-12-27)

`ifs_native.py` plays the rows of `ref/pimm/ifs_sweep.py` here.
Identical to ref/pimm run the same day (instructions, stop, window,
written files): dpool, mgtp, gdcc, ppss (OBSERVED). The rows placed on
their PEs take 3 to 51 threads on 4 cores and 15 GB:

- `sysio::new_system` copies only the base's written pages (the slim
  machine's live cells lie above some 70M cells of nothing): 16 PEs ran
  out of 15 GB at the put before; a whole run of mmi on 16 at an 8M-cell
  limit a PE now takes 1.7 GB in the emulator (OBSERVED).
- `ifs_native.py --pes` clears the Python machines after the put. The peak is
  then the making of the System in Python, about 0.19 GB a PE.
- `heap_insurance` (Machine; `run --heap-insurance`, the put's field): how
  far before the heap limit a collection is asked for. VPIM's 4,096
  cells; `demo.py` asks 65,536 before and the runner above a quarter of
  the limit (OURS), since one goal can take more than 4,096.

Added for those rows: the guard `complement` (tests/tiny.rs), floats
between PEs, and a merger's input unified with a variable goals wait on
(docs/ifs_apps.md 2 and 4), the last two in ref/pimm as well.

## Not ported

Nothing, since 2026-12-26 (`src/instr.rs` `NOT_PORTED` is empty; a name
put there is refused loud). The last was `processor_profile` (row 47 of
docs/native_full_support.md): PIMOS's meters typed at `Shell>>` give
whole traces identical to pimm_pe.py's
(`docs/shell_probe_2026-12-26_row47/crosscheck.py`). As in pimm.py,
nothing is measured while the profile is on. All
of pimm.py's instruction set is here, the floats included
(`src/float.rs`, checked by `f32diff.py` and by the PDSS float tests,
`t_b_f_*`, identical).

## The batch GC's deadlock reports (row 15, 2026-12-24)

`src/gc.rs` `lost_goals` (OURS after VPIM `f_gc_in_cluster.psl.c`
600-886, HELD-SOURCE). Candidates are the suspended records made since
the last collection: `Machine::record` with SUSPENDED, a built-in's
wait, and `merge`'s merger records; also the ones the last collection
kept (`keep_known`; `Machine.susp_known`, `merger_known`, `blt_sites`).
A candidate the scan did not reach, whose shoen is alive, is copied, and
the maximal ones (reached from no other candidate through hooks, nor
from a lost merger's output) go to `Machine.gc_lost` /
`gc_lost_mergers`. `Machine::report_lost` raises them after the
collection: exception 11 type 0 `{Code, ArgV}`, a built-in's wait
`{Mod, Offs, ArgV}`, a merger exception 12 `{Mod, Offs, Inputs}` with one
new input per open input. Only while `Machine.deadlocks` is set (it is by default).
Also new for row 15: a TAKEN goal record is copied without its
arguments.
Checked at the console: `shell_check.py --case gcdl`
(`docs/shell_probe_2026-12-24_rows15-52/`).

## Discriminating checks (inject.py, OBSERVED 2026-12-10)

Each fault is planted in a private copy of the crate (WORKDIR, never
`src/`), built, and the 21 KLIC programs run on it through
`fep_bridge.py`; "caught" is the programs no longer identical to the
pin. The sets are the observed ones, recorded in `inject.py`; a run
checks each against its record (`inject: 9 of 9 as recorded`).

| injection | the fault | caught |
|---|---|---|
| `tick_424` | the clock 424 instructions a tick, not 423 | 11: deriv fact hanoi kkqueen life mastermind pp primes primesp puzzle qsort (their `msec`) |
| `gc_never` | no collection ever | 1: prio, through the heap address its refusal names (the others never print an address) |
| `string_element_next` | a string element read one position on | all 21 |
| `wake_keeps_nsusp` | a woken goal not counted off the suspended | 18 (all but atomfunc, prio, vecstr, which stop on a refusal first) |
| `execute_chain_two` | execute counting two reductions to the shoen | all 21 |
| `less_than_le` | the guard less_than as less-or-equal | all 21 |
| `merger_close_early` | a merger's output closed one input early | all 21 |
| `unify_step_short` | unify_step stopping one element short | all 21 |
| `write_integer_unsigned` | write_integer's 24-bit constant not sign-extended | all 21 |

Four more were tried and are caught by none of the 21; they are kept
in `inject.py` as `NOT_REACHED` so that nobody reads them as covered:
`divide` rounding to minus infinity (no negative operand),
the machine's own reduction counter doubled (not printed: the
statistics read the shoen's count), `display_console`'s S lines dropped
(KLIC prints through the window, not the console; the PDSS programs'
`csp` would see it), `hash_on_constant` matching any tag.

## N PEs (S3, 2026-12-10)

`src/pe.rs` is a port of `ref/pimm/pimm_pe.py` (blob
`9eb40d3abfeab409d72c061119025160a29d046d` (with S0's four rules)): a `System` of N `Machine`s
run by one deterministic round-robin loop in pimm_pe.py's order (each
PE in turn, PE 0 first, `quota` goal switches a turn; a PE's messages
delivered at its goal switch, the lower-numbered sender first, FIFO per
pair), the inter-PE messages (`Packet`s of (tag, int) words: a code or
module ID does not fit a byte), the export and import tables, WEC
(halved on a black ID passed on), the shoen's foster parents and
homes, module fetch, the collector's PE roots (`gc.rs` `more_roots`,
`after_scan`), and the FEP on PE 0. A change to pimm_pe.py needs the
same change here. Where pimm_pe.py walks a Python dict, `src/pyd.rs`'s
`PyDict` keeps Python's insertion order, since what is sent follows it.
A quirk is kept as it is: `level0` tests `tag & ~1` against the code
tag, so a module word goes as code (pimm_pe.py does the same).

**How a check runs on it.** `pimnative serve` (`src/serve.rs`) holds
Systems; `pe_native.py` puts `pimm_pe.System.run` on it, in its own
process, ref/pimm unchanged. The Python objects stay the authority
between runs: a put sends each PE's registers, counters and tables
whole and its memory as the cells the bench wrote since (a `_Mem`
subclass notes them) and the heap a Python-side collection moved; a
get brings back the same, memory as the cells the run changed (a
collection in the run: the from-spaces cleared, the live heap whole).
`src/sysio.rs` is the format. A forked child (M6's queries) starts its
own server and sends its System whole. For M5 and M6 the drive loop
(run, PE 0's SCSI poll, the alarms, the FEP's next scripted event) is
native too (`serve.rs` `drive`), the FEP served over the same pipe.

**Results.** Each rung on pimm_pe.py and on the native System, stdout
compared (M1-M4 under CPython, `m_native.py --diff`; M5/M6 under PyPy
with the `Ns`/`rss` timing fields masked), after S0 (master 4846c62d,
pimm_pe.py `9eb40d3a`) was merged and its four rules ported:

| rung | result |
|---|---|
| M1 `m1_gc.py` | byte-identical (`m1 gc: PASS (20 runs)`) |
| M2 `m2_read.py` | byte-identical (`m2 read: PASS (52 runs)`) |
| M3 `m3_gc.py` | byte-identical (`m3 gc: PASS (36 runs)`) |
| M4 `m4_shoen.py` | byte-identical (`m4 shoen: PASS (80 runs)`) |
| M5 `m5_boot.py --quota 1 --quota 1000000` | `m5 boot: PASS (12 runs)` on both; identical, 196 lines (instructions per PE, messages, windows, stops) |
| M6 `m6_mgtpn.py` | `m6 mgtpn: PASS (8 runs)` on both; identical, 56 lines; every pin (Ncalc, reductions) met, the 1-PE run's 658,576 |
| S0 `s0_nq.py --run --prog nq13` (N = 1, 2, 4; quota 1, 1,000,000) | `s0 nq: PASS (6 runs)`: `73712` each, 153,117,248 Listener reductions (153,117,247 on 4 PEs at quota 1,000,000); every recorded field equal to `docs/s0_nq_results.json` (reductions and instructions per PE, messages, placements, goals per node, paths, tables, window) but the seconds and rss |
| S0 `--prog nq12`, `--prog nq8` | `PASS (6 runs)` each, every field equal to the pins |

Before S0 merged, M5 and M6 failed on master on pimm_pe.py itself (the
N > 1 boot refused at 7,548,487 instructions: `merger input unified
with a variable goals wait on ((50, 1))`), and the native System failed
identically (187 and 23 lines). S0's rules (pimm_pe.py's merger_bind
and merger_tail_other with an external cell, and the two rules of
i_allow_shoen_resource_report) are in `src/pe.rs`'s last block; pimm.py's
new merger_tail_other hook is `Machine::merger_tail_other`, refusing as
before on one machine. For `s0_nq.py`, whose hook on
enqueue_goal_to_processor counts the program's own placements, the
native System records them (`SysCtx.prog`, by the hook's own test:
the placing code's module not among the loaded ones) and
`pe_native.patch_s0` gives them to the hook's list.

`pe_tracediff.py` compares whole traces, every line after its PE:
PIMOS on 4 PEs with qsort typed, after S0, is IDENTICAL (10,483,877
instructions: 10,481,956 on PE 0 and 578, 647, 696 on the others), the
N = 2 boot to the refusal before S0 was IDENTICAL too (7,548,492
instructions, 320 MB), and so are M1 (4,350 instructions over 20 Systems), M2
(18,648, 53), M3 (16,324, 37) and M4 (33,946, 80) with every PE of
every System they make traced (`--check`; the bench's pokes between
runs are in both files, in order). **No divergence was found:** the
first native run of every rung was already identical to pimm_pe.py.
What failed on the way was the harness, not the port: the first get
of a run sent every heap cell a collection had moved as a single-cell
change (233M cells for M1, so 79 s; a collection is now sent as its
from-spaces cleared and the live heap whole, 2.9M cells), and the first
N = 2 trace lacked the events Python made before the first run
(`PeSink` now writes them on both sides).

**The randomized schedule.** `PE_NATIVE_SEED=K` (or `System.rng`):
each round takes the PEs in a seeded random order and each turn is a
random 1..quota goal switches; delivery stays FIFO per pair and at a
goal switch. Native only, for S4's answer-level tests; the seed starts
a System's schedule once and later runs continue it. `cargo test`
runs 20 seeds of four PEs and checks the answers against the
deterministic run. M1 and M4 under seeds 1, 2, 3 still print `PASS`;
their outputs differ from the deterministic run only in the order a
collection's asks arrive (M1: 1-2 lines, M4: 2-4 lines).

**Discriminating checks** (`pe_inject.py`, OBSERVED 2026-12-10). Each
fault is a run-time flag of the native System (`PE_NATIVE_INJECT`, the
first five as m6_mgtpn.py's `M6_INJECT`) or a text patch in a private
copy of the crate; M1-M4 run on it, and a rung catches it when its
stdout is not byte-identical to pimm_pe.py's or it exits non-zero. The
control (no fault, the same harness) is caught by none.

| injection | the fault | caught by |
|---|---|---|
| `none` | the control | none |
| `local` | every `Goal@node(K)` kept on its PE | M1, M2, M3, M4 |
| `lifo` | each pair's channel LIFO | M4 |
| `nowake` | an exported variable bound without waking its goals | M2, M3, M4 |
| `no_unify` | a unification of an external cell sends nothing | M1, M2, M3, M4 |
| `node0` | current_node 0 on every PE | M1, M4 |
| `wec_not_halved` | a black ID passed on with all but one of its WEC | M3 |

Three more are kept as `NOT_REACHED`: `oldwait` (X = Y on one external
cell refused) and `dict_update_moves` (a dict's updated key moved to
the end) leave M3's and M4's whole traces identical (not reached);
`deliver_high_first` (the higher-numbered sender first) changes the run
(`pe_tracediff.py --check`: m3_gc from line 8,245, m4_shoen from
11,142) but nothing the rungs print.

S0's rules, injected the same way (a private copy, 2026-12-10, after
the merge): pimm_pe's merger_bind rule dropped makes M5 FAIL (24 FAIL
lines, the prompt on 2 and 4 PEs refused at the merger as before S0);
the allow rule (2) dropped (foster parents still asking not supplied)
makes nq13 FAIL on 2 and 4 PEs at quota 1 (7 FAIL lines each: no
answer, foster parents left, 61 goals left, the pins), as S0 recorded
for pimm_pe.py.

**Speed** (2026-12-10, PyPy 3 for the Python side, other agents' jobs
on the machine). nq13 is the N-PE workload: each run in a forked
process, PIMOS booted and the port compiled, then the goal run to
`73712` under the m6 drive loop; the time is that drive (s0_nq.py's
`seconds`). pimm_pe.py's are the pins' (`docs/s0_nq_results.json`, S0's
runs); the native ones are this binary's, 3 runs at a time:

| PEs | quota | Listener reductions | pimm_pe.py s | native s | ratio |
|---|---|---|---|---|---|
| 1 | 1 | 153,117,248 | 647 | 29 | 22x |
| 1 | 1,000,000 | 153,117,248 | 638 | 28 | 23x |
| 2 | 1 | 153,117,248 | 625 | 28 | 22x |
| 2 | 1,000,000 | 153,117,248 | 566 | 37 | 15x |
| 4 | 1 | 153,117,248 | 600 | 46 | 13x |
| 4 | 1,000,000 | 153,117,247 | 561 | 44 | 13x |

The native time includes the shim: a forked run starts its own server
and sends every PE's memory whole once, and the get after the run
brings back every cell it changed; that is what grows with N here, not
the emulation (one thread runs all PEs, so N PEs do the same work
in about the same time). The whole of `s0_nq.py --run --prog nq13`
(6 runs) took 85 s wall natively. Where a run is short the transfer
dominates: M6's queries on 6 PEs take 30 s natively against 22 s on
pimm_pe.py (each query is a fork that sends 6 PEs whole), while its
whole check takes 201 s against 470 s; M5 (12 runs) 74 s against
156 s. The emulator alone runs 37-48M instr/s on one PE (`pe_speed.py`
"native run s"), as S2's (the 21 KLIC programs re-run on this binary:
21 of 21 IDENTICAL, 36.0M instr/s run time against S2's 36.7M).
`pe_speed.py` gives the per-boot table (PIMOS to the prompt or an app,
both ways). For M1-M4 the native runs are a few thousand instructions
and the rungs' time is Python's.

## Threads (S4, 2026-12-10)

`PE_NATIVE_THREADS=1` runs the System on OS threads, one a PE
(`src/threads.rs`, `src/quiet.rs`). The deterministic round-robin is
unchanged and stays the oracle; the threaded mode is the speed mode,
judged by answers (`pe_threads.py`), since a real schedule moves the
instructions, the reductions per PE and M6's Ncalc. What changed from
S3's notes for it:

- **Messages**: one inbox a PE, a FIFO per sender (TR-390 3.1's per
  pair), taken at each goal switch, lowest sender first. A sender wakes
  the receiver only if it is asleep, and a PE looks at its inbox under
  the same lock before it sleeps; there is no poll.
- **Quiescence**: one count, the PEs not idle plus the messages sent and
  not yet handled. Only the PE going idle can bring it to 0.
- **No cross-PE memory access**: a module is fetched by a request to its
  home PE, answered with a flat image laid into the requester's heap.
  `mod_home` is a list under a lock; the per-PE records (log, `sent`,
  anomalies, placements) are merged at the end by a global stamp.
- **m5_boot's drive**: at quiescence the PEs meet at a barrier; PE 0's
  thread polls SCSI and asks the FEP; each PE moves its own clock to its
  own alarm. WEC (with the shoen's WTC) is checked conserved at every
  quiescence.
- **A watchdog**: a stall (every PE asleep with the count non-zero) and
  a spin (50M goal switches on one PE with no reduction, the ready
  queue's cycle named) stop the run loud.
- **The ready queue** has PIM/m's priorities on a PE of a System
  (2026-12-23, `src/sched.rs`, `docs/native_full_support.md` row 9): one
  LIFO entry per priority's top 8 bits (the firmware's gsesh 24), the
  highest taken first; a push above the running entry ends the chain
  (VPIM's `_HIGH_PRIO_GOAL_EVENT`). OURS: a goal's priority is a cell
  after its arguments (tag 0x3e; 0x3a and the variable while an unbound
  priority waits), and a goal without one (the checkpoint's, any record
  Python made) has the boot's top, ffffffff; a shoen's range is a table
  by address. A get hands Python one chain, highest entry first.
  `PE_NATIVE_INJECT=no_prio` gives the old LIFO (and S0's "resource_low
  again" rule, otherwise dropped).
- **The slit check** (`src/sched.rs`, row 21): each `execute` counts
  against the shoen chain's resource; at the PE's share (OURS: half the
  least left, 1 when none) or when a packet arrives on its thread (the
  inbox bell), the goal is pushed back and the next one taken, so
  `taken_check` sees the bound and messages are taken mid-chain.
  Injections `no_consume`, `no_bell`.
- **The rungs and pins with rows 9, 20, 21 (2026-12-23, MEASURED).**
  m1-m4 `--diff`: IDENTICAL (21, 54, 38, 82 lines) with the rules on.
  M5, M6 and S0 compare native's deterministic mode with pimm_pe.py's
  pins, which assume the LIFO without a slit check: with the rules on
  they move by the schedule only. M5: every console line and window the
  same, the boot to `Shell>>` on System(1) 8,566,165 instructions
  against pimm.Machine's 8,558,059 (so its "console or FEP messages"
  check fails too), each app about 8,300 more. M6: (6, 1, 5, quota 1)
  Ncalc 28 as pinned, 1,442,959 reductions against 1,615,889. S0: nq8
  on 4 PEs PE 0 reduced 15,386 against 15,368. With
  `PE_NATIVE_INJECT=no_prio,no_consume,no_bell` all three PASS (6, 8
  and 18 runs), every pin exact. Since 2026-12-24 `ref/pimm/pimm_pe.py`
  has the same rules (its "The scheduler"; `PE_NATIVE_INJECT=no_prio,
  no_consume` read there too) and the pins are re-pinned: native's
  deterministic mode with the rules on gives M5 `PASS (12 runs)`, M6
  `PASS (8 runs)` and S0 `PASS (18 runs)`, the same stdout as
  pimm_pe.py's runs but the seconds (`docs/multicore_demo.md` "The
  deterministic mode after rows 9, 20, 21"). The comments in
  `src/sched.rs` and `src/pe.rs` that say pimm_pe.py has none of the
  rules (its packets with zeros in fields 3, 4, 9) predate the port.
- **`PE_NATIVE_JITTER=k`**: a seeded yield at sends and before idling,
  to shake the interleavings.

**A model bug found only under threads, fixed here only** (OURS,
`src/machine.rs` bind_base). M6 spun on one PE in 2 of 16 threaded runs:
its ready queue was one goal linked to itself. pimm.py's park
(`taken_check`) marks a goal parked on a stopped or exhausted shoen
SUSPENDED, so a hook left from an earlier suspension on two or more
variables woke it while it was still on the parked list, and the
shoen's release queued it a second time. Now a SUSPENDED goal found on
a parked list of its shoen chain is not woken; the PE counts the path
`a stale hook of a parked goal wakes nothing`. pimm.py and pimm_pe.py
kept the bug until 2026-12-10, when the fix was ported into them
(owner decision 7; pimm_pe.PE counts the same path). It fired in no deterministic run measured: M1-M6, S0's
pins and the 138 oracle-suite programs are identical after it (below),
and a read-only probe of `pimm.Machine.bind` (`stale_probe.py`) counted 0 such
wakes in `lockstep_shoen.py`, `lockstep_shoen2.py` and
`lockstep_shoen3.py --reference` (74, 90 and 230 binds of a hooked
variable; its positive control: 16, 11 and 36 parks, every one found
on its parked list by the probe's lookup). Not measured: MENDELS, the
SIMPOS apps, the `ref/pu`/`ref/pimf` lockstep. VPIM (HELD-SOURCE, `vpim.tar.Z`
`src/functions/f_reduce_susp_resume.psl.c` f_WakeUpProcess_Sub, the
MHOOK case, line 1013) wakes a goal waiting on several variables
through one suspension flag, swapped to EOL by the first wake
("if not yet awaken"); every later hook finds EOL and wakes nothing.
So on VPIM a goal is woken once, parked or not (INFERENCE: its
stopped goals go on the foster parent's list,
`structures/str_fp_record.psl.c` `_FP_STOPPED_GOALS_OFFSET`, after
that wake). Ported into pimm.py 2026-12-10 (`docs/multicore_plan.md`
§7 item 7, its re-verification there).

**The matrix** (`pe_threads.py --what nq8,nq12,m5,m6,nq13 --seeds 20
--threads 20 --budget 16`, 1,097 s, load 9-22): 200 runs, 200 PASS, 0
hangs. Each program has 20 seeded-schedule runs (quota 10, 1000 or
100000 by seed) and 20 threaded runs (odd ones with jitter), spread
over N = 1, 2, 4, 8, 16 (M6: 6 PEs). Every run gave its answer (nq8
`92`, nq12 `14200`, nq13 `73712`, M5 `Shell>> `, M6 `unsat`) and met
every check of the judge (`pe_threads.py`'s header), WEC included:
3,800 quiescences WEC-checked. The stale-hook path fired in 3 of the 20
threaded M6 runs (once each, all `unsat`) and in no seeded M6 run;
not in any nq run (their judge counts it); M5's runs do not count it.

**Injections** (`pe_threads.py --injections WORK`, OBSERVED, every run
on threads; the runner's INJECTIONS table has the detail):

| injection | the fault | workload | caught |
|---|---|---|---|
| `none` | the control | nq12, 8 PEs, 6 runs | 0 of 6 |
| `lost_wake` | a sender does not wake a sleeping receiver | the same | 6 of 6, the watchdog's stall |
| `racy_count` | the count updated as load, yield, store | the same | 6 of 6: 5 stalls, 1 run ended early with 32 goals waiting |
| `no_quiet_wait` | PE 0 ends the run when it is idle | the same | 6 of 6, the answer |
| `wec_read_kept` | a `%read` of a black import keeps all its WEC | the same | 6 of 6: the System's `more WEC returned than given` anomalies, then a `%read` refused at a released export, no answer (not the quiescence WEC check: no injection here is caught by that check itself) |
| `wec_not_halved` | a black ID passed on with all but one of its WEC | the same; M6 too | 0 of 6 each: NOT CAUGHT. The fault conserves WEC (it sends `wec - 1` and keeps 1), so no conservation check or answer sees it; reach under threads not measured (its path is in none of S0's pinned runs). S3's M3 catches it by byte-identical stdout |
| `stale_wake` | the fix above undone | M6, 6 PEs, 24 runs | 2 of 24, the spin report |

`tests/quiet.rs` (`cargo test`, no checkpoint) drives the network and
the detector alone with 60 control runs and catches each of the three
`Q_*` faults.

**The deterministic mode after the fix** (all identical):
- M1-M4: `m_native.py --diff` IDENTICAL (21, 54, 38, 82 lines).
- M5 (`--quota 1 --quota 1000000`, `PASS (12 runs)`, 72 lines) and M6
  (`PASS (8 runs)`, 56 lines): pimm_pe.py and native stdout identical
  but the seconds.
- S0: `m_native.py s0_nq --run --prog nq8 --prog nq12 --prog nq13`
  `PASS (18 runs)`, every recorded field equal to
  `docs/s0_nq_results.json`.
- The 21 KLIC programs (`fep_bridge.py`, a snapshot exported from
  today's pimm.py): 21 of 21 IDENTICAL; all 138 oracle-suite programs
  (21 KLIC and 117 PDSS) 138 of 138.

**Speed** (`pe_threads.py --speed`, 2026-12-10, one run at a time,
nothing else of this session's running; other agents' jobs gave a load
average of 10-21 on the 16 cores, 12 of them performance cores). The
goal is run on threads to its answer after PIMOS's boot and the port's
compile; **drive** is the server's own time for the goal (put and get
excluded), **wall** the drive call's wall time, which adds sending
every PE's memory to the server and back (it grows with N). nq13,
quota 1,000,000, 3 runs each (median; the three in brackets), every
run `73712` (drive and wall each the median of its three):

| PEs (threads) | drive s | wall s | load before/after (median run) | drive speed-up | pimm_pe.py s (S0 pins) | KLIC distributed s (S1) |
|---|---|---|---|---|---|---|
| 1 | 18.45 (18.28-19.54) | 21.5 | 19.4 / 17.2 | 1.0x | 638 | 0.638 (1 worker) |
| 2 | 9.61 (9.49-10.22) | 13.3 | 17.2 / 20.5 | 1.9x | 566 | |
| 4 | 6.76 (6.28-7.13) | 11.5 | 15.4 / 15.9 | 2.7x | 561 | |
| 8 | 4.31 (4.03-4.58) | 10.5 | 18.2 / 15.9 | 4.3x | | 0.170 (8 workers) |
| 16 | 3.02 (2.63-3.85) | 17.0 | 15.9 / 14.0 | 6.1x | | |

nq14 (`365596`, once each, quota 1,000,000; load 10-12):

| PEs (threads) | drive s | wall s | load before/after | drive speed-up | pimm_pe.py s | KLIC distributed s |
|---|---|---|---|---|---|---|
| 1 | 112.7 | 129.9 | 12.3 / 9.7 | 1.0x | | 3.749 (1 worker) |
| 4 | 50.7 | 68.6 | 9.7 / 10.8 | 2.2x | 2,981 (S0's one run) | |
| 8 | 31.7 | 52.0 | 10.8 / 10.7 | 3.6x | | 0.795 (8 workers) |
| 16 | 16.2 | 41.0 | 10.7 / 10.8 | 6.9x | | |

- Against pimm_pe.py (one Python process, the PEs in turn): nq13 35x on
  one thread (638 / 18.45), 83x on 4 (561 / 6.76); nq14 59x on 4.
- Against KLIC's distributed runtime, the native emulator is about 29x
  slower on one PE (nq13 18.45 / 0.638) and 25x on 8 (4.31 / 0.170):
  KLIC compiles KL1 to C; this interprets the held PIMOS objects and
  runs PIMOS around the goal.
- The speed-up bends past 8 (12 performance cores, and the other
  agents' load; not measured further). The Listener's
  reductions are the same on every N to within one (153,117,248 or
  ...247; nq14 968,818,696 on 1, ...695 elsewhere, the S0 pin).
- The wall column is S3's shim, not the emulator: the snapshot of
  every PE is sent whole and the changed cells brought back, about
  14 s at 16 PEs. The demo (S5, below) keeps the System in the server
  across boot and goal instead.

## Slices for a linked application (2026-12-27)

`GO ... slice:R` (`src/serve.rs`) stops after R rounds with the reason
`slice`, whether or not PIMOS waits. `psi/native_system.py` uses it to hand
the FEP's packets to the PSI while a program runs that never waits (seqanal
on 4 PEs, celplace on 2). A run is the plain round-robin's, so the packets
are the same every time. Two protocol points those programs needed, in
`pimm_pe.py` too and after VPIM: `alternatively` sends the `%read` of the
external cells the clauses before it met (`f_ReadEagerly`); a value unified
with a cell held elsewhere goes with its MRB on
(`f_IfSuccessActUnifyWithPtrMRBX`; `ref/pimm/ref_ifs_stops.py` part 9).
Not decoded, met once: a merger whose output is bound to an atom.

## The demo (S5, 2026-12-10)

`demo.py` is "PIM/m on multi-core". It boots PIMOS on N threads, types
`cn`, nq13, nq12, nq14 and MGTP/N at its prompt, and checks every
answer, all from one command. (Since 2026-12-23 also history recall and
the file commands, goals `hist` and `files`: the FEP stand-in's window
`ungetb` and the user's files on the host, `ref/pimm/fep_fs.py`; no
change to the crate.) `docs/multicore_demo.md` has the table,
the console text, the commands to reproduce it, and what it is not.

    M5_CACHE=SLIM pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 16
    M5_CACHE=SLIM pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --table --reps 3 --mgtp-runs 5

**What it adds to the crate.** Two server commands in `src/serve.rs`:
- `GO`: S4's `DRIVE` with no memory copied before the drive and none
  sent back after it, only a summary of counts;
- `STAT`: the same summary, with no drive.

(Since 2026-12-26 `GO` takes `console` or `bg` at the end, sent only for
`demo.py --shell` on threads: a background job, row 3 of
`docs/native_full_support.md`.)

`PUT`, `RUN` and `DRIVE` are unchanged, so the deterministic mode is
unchanged. The System is put once, after it is built, and stays in the
server. The Python objects are not read again after that. The FEP
stand-in, and with it the console text, stays in Python. So a goal's
wall time is its drive plus one pipe round trip. S4's harness spent
about 14 of 17 s moving memory at 16 PEs.

**The temp-directory leak, fixed.** `s0_nq.py`, `m6_mgtpn.py` and
`pe_threads.py` end each forked run with `os._exit`, which runs no
`atexit` handlers. Each fork's server directory and its exported base
(about 600 MB) were left in `$TMPDIR`; an earlier S0 run left 27 GB.
OBSERVED before the fix: one nq8 run on 2 PEs left 2 directories
(590 MB). The fix:
- `pe_native.install()` wraps `os._exit`, so a process removes the
  directories it made itself (by pid) before it exits;
- `m_native.py` and `demo.py` run in a run-scoped `PE_NATIVE_TMP` that
  they remove at the end, on SIGTERM too.

OBSERVED after the fix: two runs left 0 directories, and so did a run
whose parent was killed with SIGTERM mid-run. The identity re-checks
(M1-M6, S0, the 21 KLIC programs) and a `pe_threads.py` nq8 run (one
seeded, one threaded, PASS) left none either.
