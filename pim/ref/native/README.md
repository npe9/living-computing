# ref/native: the native KL1-B emulator (OURS, multicore_plan.md S2 / A1)

A Rust port of `ref/pimm/pimm.py` (the KL1-B instruction-level
reference of PIM/m) and of `ref/pimm/pimm_gc.py` (its collector): one
PE, deterministic, running the held PIMOS objects unmodified from the
PROMPT checkpoint. It is a port, not a new reading: every instruction
is pimm.py's `i_*` method, one Rust function each, in the file's order,
and every INFERENCE/OURS rule of pimm.py is carried as it is. An
instruction pimm.py refuses, this refuses with the same text; one this
port does not have stops the run loud ("Not ported" below).

Ported from pimm.py blob `9643c2a9c01d2eaee8d1befa194a40bd83ea42a1` and
pimm_gc.py blob `9793ad1cb3f7107349d5d1b8b2a0b24d8a072305`. A change
to either needs the same change here; `tracediff.py` finds where they
part.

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
| `src/machine.rs` | `Machine` (pimm.py's class Machine: memory, registers, scheduler, goals, shoen, exceptions, deadlock detection, clock, alarms, SCSI) and `Static` |
| `src/instr.rs` | the instructions, `i_*` for `i_*`, and the merger; `handler_for` the name table |
| `src/gc.rs` | pimm_gc.py's Collector; its `K gc LO HP TO TOP SUM` line (FNV-1) |
| `src/float.rs` | pimm.py's single-float rounding (`round_f32`, `int_to_f32`, `f32_op`: exact, ties away), with a small big integer |
| `src/snapshot.rs` | loading a snapshot; the decode tables (as `Machine.opname`); `blank()` for a machine with nothing run |
| `src/play.rs` | `lockstep_shell.play`'s loop (run, SCSI poll, alarms, the FEP's idle script) and its stop strings |
| `src/device.rs` | the FEP seam: `trait Device`, `PipeDevice` (the bridge), `NoDevice` |
| `src/json.rs` | a small JSON reader (the crate has no dependencies, so it builds offline) |
| `src/main.rs` | `pimnative run SNAPDIR [--budget N] [--heap-limit N] [--trace FILE] [--pipe]`; `pimnative f32diff FILE` |
| `tests/tiny.rs` | `cargo test`: a program built cell by cell (10! by a guarded loop), a collection, a refusal, `Machine: Send`; no checkpoint (with `src/float.rs`'s held cases, in `tools/quick_checks.sh`) |
| `fep_bridge.py` | the FEP (ref/pimm/fep.py) in Python, and the oracle runner |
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

## Not ported

`processor_profile` only, refused loud with `native: processor_profile
at PC is not ported`: no run here reaches it (a histogram of every
instruction pimm.py executed over the 21 KLIC programs, 2026-12-10:
about 150 distinct, not it; nor do the 117 PDSS programs). Everything
else of pimm.py's instruction set is here, the floats included
(`src/float.rs`, checked by `f32diff.py` and by the PDSS float tests,
`t_b_f_*`, identical).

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

## For S3 (N PEs)

- One PE's whole state is `Machine`; the code below the heap and the
  decode tables are `Static` behind an `Arc`, shareable read-only by N
  machines. No globals.
- The seams `pimm_pe.py` overrides are methods here, to be made
  PE-aware the same way: `VAR_TAGS` (`Machine::is_var_tag`; a PE adds
  EUNDF/EHOOK), `deref`, `hook`, `bind`, `ready`, `unify`,
  `exception`, `report`, `terminate`, `goal_switch`, and the
  instructions `current_node`, `current_processor`, `unbound`,
  `get_heap_size`, `collect_garbage`, `enqueue_goal_to_processor`,
  `to_processor`, `wait_value`, `shoen_statistics`. The collector's
  PE hooks (`more_roots`, `after_scan`, the export tags in `word`) are
  the empty defaults in `gc.rs`.
- The FEP is a `Box<dyn Device>` on the machine; on N PEs it belongs to
  PE 0. `Device: Send` and the trace is `dyn Write + Send`, so a
  `Machine` moves to a thread (S4; `cargo test` asserts it).
- The run loop (`play.rs`) is one PE's: S3 needs pimm_pe.py's
  round-robin over machines and the inter-PE messages in its place.
- Memory is a flat `Vec<u64>` of `size` cells (1 GiB for 2^27), one per
  PE; a written cell has bit 63, so a read of one never written fails
  as pimm.py's memory dict does (its KeyError: the run stops FATAL), and
  `mem.get(a, (0, 0))` reads stay `get0`.
