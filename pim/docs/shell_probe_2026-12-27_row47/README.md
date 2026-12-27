# Shell probe, row 47: real load (2026-12-27)

PIMOS's meters now show what the PEs do. `ref/native/src/load.rs` logs idle
time, garbage collections, messages and the time spent encoding and decoding
them into the records PIMOS installs with `processor_profile`. The layouts and
the places of logging are HELD (VPIM `str_processor_profiler.psl.c`); the values
are MEASURED under the wall clock. Without the wall clock (`--det`,
`crosscheck.py`, `pe_tracediff.py`) nothing is logged, as in `pimm.py`.

| file | what |
|---|---|
| `script_load.txt` | shell_check's case `load`: `rmonitor &` at 200 msec, nq13 as a shell job (73712), idle again |
| `samples_load4.txt`, `samples_load16.txt` | its samples on 4 and 16 PEs, decoded by `meter.py` |
| `samples_amonitor16.txt` | the same with `amonitor`, 16 PEs |
| `out_prdev.txt` | case `prdev`: every kind of record, a collection before each sample |

On 16 PEs (4 host cores), over the 43 samples with load: PE 0 runs 100% of the
time, the others 60 to 70%; each PE's GC flag is set once or twice.

Limits. A PE thread with work that waits for a host core counts as running; so
does one waiting for another PE's module. Message time per sample is mostly
under 1 msec and shows as 0. The records have no suspended time.

OBSERVED, not changed: a Listener started from Shell>> while a meter runs in
the background shows no prompt (`demo.py` waits for quiet, which a meter never
gives). Run the goal as a shell job, as the case does.
