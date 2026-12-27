# Shell probe, row 47: the performance meters (2026-12-26)

`rmonitor`, `amonitor` and `pmeter` typed at PIMOS's `Shell>>` on
`ref/native` (4 PEs, checkpoint pimos36-slim-c05ec9cb), after
`processor_profile` was ported from `ref/pimm/pimm.py`. Before, each one
stopped the run (`docs/shell_probe_2026-12-23b/out_tune_*.txt`).

(2026-12-27: they show real load since; `docs/shell_probe_2026-12-27_row47/`.)

**The meters run, but they always show full load.** Every sample is run
time = the interval, idle time 0, no GC, whatever the PEs do. `pimm.py`
gives the same: its `processor_profile` measures nothing between two
calls, and this port keeps that. Making the numbers a measurement is open
item 1.

| Session | What it shows |
|---|---|
| rmon | `rmonitor` at 100 msec, past its 110th sample; Control-C twice ends the session |
| amon, pmon | `amonitor` (100% calculation) and `pmeter`, 200 msec |
| prdev | a program (`pptest.kl1`, OURS) asks PIMOS's profiling device for six kinds of record; every PE collects garbage between the samples |

`script_`, `out_` and `err_` are each session's input, output and stderr
(there with the FEP's packets); `samples_` are the meter's packets decoded
by `ref/native/meter.py`. `run.sh` makes them again.

## The numbers against pimm.py

`crosscheck.py N OUTDIR METER` types the same session on `pimm_pe.py` and
on `ref/native`, under the deterministic clock, for 6 samples at 100 msec.
On 2 PEs, for each of the three meters, every line of the two traces is
the same (about 9.3 million instructions, with every register and memory
write, so the records and Current too), and so are the 151 FEP packets:
`crosscheck_n2.txt`. PE 1 shows run 0 there because under that clock an
idle PE's time stands still; at the console the wall clock gives it the
interval. The console sessions cannot be compared word for word, their
clock being real time. prdev was not run on `pimm.py`.

## What was changed (OURS)

- `ref/native/src/instr.rs` `processor_profile`: `pimm.py`
  `i_processor_profile` and its helpers, the writes in the same order.
  One difference: bad input raises PIMOS's exception (illegal_input,
  range_overflow), as the other built-ins here do; `pimm.py` stops.
- `ref/native/src/threads.rs`: under the wall clock, 100 alarms in a row
  no longer stop the run. That guard ended every meter at its 100th
  sample (200 s at the default interval).

PIMOS is unchanged. Its callers: `debugger/paragraph/processor/rmonitorio.kl1`
`make_p_meter/7` (idling_time, local_gc, message_handling_time),
`server/profiler/device.kl1` 194-271 (the records' sizes) and
`process.kl1` 93-160 (`prof/2`), in `docs/nonlocal/pimos.tar.Z`.

## Open

1. Real load. The PE threads would have to log idle, message and GC time
   into the installed records. `pimm.py` needs the same first, or the two
   part.
2. A meter typed without `&` holds the console: `demo.py` waits for
   quiet, and a meter always has an alarm set. After Control-C the
   meter's timer goes on, so only a second Control-C (the session's end)
   helps. With `&` it no longer does since row 3 (b) was merged
   (2026-12-26, `docs/shell_probe_2026-12-26_rows2-3-7-8/`): session
   meterbg (script only, no checks; OBSERVED on 4 PEs) types
   `rmonitor &`, then `status` (`1 --> running rmonitor`) and `cn`,
   both answered while the meter goes on: 43 samples in about 9 s at
   200 msec (`samples_meterbg.txt`).
3. No window under `demo.py`: the FEP stand-in answers the samples and
   draws nothing. The held window class draws in `psi/pmeter.py`.
4. An interval under 100 msec: PIMOS refuses it (HELD,
   `server/profiler/rdevice.kl1` 128), `make_p_meter1/7` has no clause for
   that, and the run stops (`reduction failure of arity 7 inside a shoen`).
5. `gevc` asked of the profiling device aborts PIMOS's server (`SYSTEM
   Server Aborted`): the firmware that filled it is lost. No meter asks it.
6. ParaGraph needs a host-side viewer: a program that answers the FEP
   string I/O device `paragraph##receiver` (or listens on TCP for
   `x_prof_tcpip.kl1`), takes the profile messages and draws the charts.

## Injections

Nine, in `ref/native/shell_check.py`'s header (OBSERVED): eight caught,
`nocopy` not.

## Checks run (Linux, 4 cores, 16 GB, CPython; the full suite not run)

- `cargo test` passes; `shell_check.py --n 4` 21 of 21 cases.
- `pe_tracediff.py` N = 2 boot IDENTICAL (8,566,717 instructions).
- M1-M4 on `pimm_pe.py` and natively: stdout IDENTICAL (21, 54, 38, 82
  lines). `m_native.py --diff` itself did M1 only: for M2-M4 the server
  keeps every System of the run and passes 13 GB, so they were run with a
  wrapper that frees each System when the next is put (nothing in the
  repo changed for it).
- `pe_tracediff.py --check`'s two sides for M3 and M4, the native one with
  the same wrapper: whole traces IDENTICAL (51,892 and 112,378 lines).
- `demo.py --n 16` in one run does NOT fit in 16 GB (killed at nq13).
  In parts, with `--heap 6000000`, at N = 16: `cn,hist,files,nq13,nq12,nq14`
  PASS, `mgtp` PASS, `sched` PASS; `far` gives both answers, but its
  child demo (a second 16-PE machine) was killed for memory. `far` PASSes
  at N = 4. The whole run at N = 16 is still to be done on a larger machine.
