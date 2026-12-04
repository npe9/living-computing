# E1: the speed of `pimm.py`

E1 is the speed enabler of `docs/run_everything_plan.md` §3 and §4. The
owner ordered it on 2026-12-03 (item 7): the tutorial first, then speed.
The aim is a faster KL1 reference (`ref/pimm/pimm.py` and the modules it
calls) with its behaviour unchanged, so that the rows stopped at BUDGET
can be run to their real ends.

The order of the work was:
1. PyPy;
2. the cProfile hot spots, removed in pure Python;
3. Cython or mypyc only if 1 and 2 fell short. They did not, so step 3
   was not taken. A Rust lockstep engine is out of scope.

## The benchmark

```sh
python3 -I ref/pimm/bench_e1.py PROMPT.pkl [--reps 3] [--budget N] [--hash] [--profile F] [ROW ...]
pypy3   -I ref/pimm/bench_e1.py PROMPT.pkl ...
```

- `PROMPT.pkl` is the shell-prompt checkpoint that `ifs_sweep.py --run`
  and `tools/mendels_retape.py` read. It is about 1.1 GB and not in git.
- It is loaded once. Each repetition of each row (default: laputa,
  mgtp_n) then runs in a forked child, as `ifs_sweep.py --run` does: the
  row's lines are typed and the budget is N instructions (default 5M).
- It prints the rate with and without the time spent in collections.
  - A row's first collection comes at once, because the prompt's heap is
    past `ifs_sweep`'s 50M-cell limit.
  - That collection is a fixed start-up cost of every row: 7-9 s on
    CPython, about 3 s on PyPy.
- It also prints a fingerprint of the outcome: the instructions, the
  trace lines, steps, reductions, hp, the stop and the window's text.
- `--hash` adds the sha256 of every trace line, in order, to the
  fingerprint. A trace line is every instruction, register write and
  memory write.
- The per-row summary is the median of the repetitions.

## Behaviour unchanged

| Check | laputa 5M | mgtp_n 5M |
|---|---|---|
| `--hash` fingerprint on master 62491a79, CPython and PyPy | fe089e6c2eb88005 | 61fae79012512ea8 |
| `--hash` after E1, CPython and PyPy | fe089e6c2eb88005 | 61fae79012512ea8 |
| plain fingerprint (terse trace), master and E1, both Pythons | d7e5c1a2d8dd82d0 | 6f512610650be9ef |

Further checks:
- **A string differential.** 4,000 random strings were compared against
  master's `string`, `make_string` and `element`, with the trace
  included: sizes 1, 8, 16 and 32, odd pads, out-of-range and negative
  elements, and junk above bit 32. The results were identical.
- **The MENDELS tapes.** doc.json (251 exchanges) and execute.json (324)
  re-recorded byte-identical.
- **`inject_rediff` against master.** 368 injections were re-run vs 0c759843; none changed (344 caught in both, 24 uncaught in both, as documented).
- **The full suite.** It was run once on the final commit (the branch's hand-back gives the verdict).

## What changed (OURS, speed only)

- **PyPy.** Everything in `ref/pimm` runs under `pypy3` (Homebrew
  `pypy3`, PyPy 8.1.1 / Python 3.12) unchanged. The same pickles load,
  and the fingerprints are identical.
  - `tools/quick_checks.sh` passes under PyPy (35 checks) with a
    `python3` -> `pypy3` shim first on PATH. It took 8m42s (load about
    10). The CPython run of the same day took 17m14s at a load of
    15-40, so the two are not comparable. The quick_checks header says
    "about 1 min" for an idle machine.
  - The full suite was not run under PyPy.
- **Strings.**
  - `Machine.string` unpacks the words whole (struct, or a bit string
    for 1-bit strings).
  - `string_length` and `string_element` read the descriptor, or one
    word. `i_string` decoded a whole string to get its length, and was
    the top hot spot of laputa's compile.
  - `make_string` packs whole and writes through `_Mem.block`. That is
    the same writes and trace lines in the same order, in one call.
- **Terse trace.**
  - The sweep's sink, `ifs_sweep.Capped`, reads only a trace line's
    first character. It is registered in `pimm.TERSE` by its exact
    class.
  - pimm.py then hands it the letter alone, and `many(letter, n)` for a
    block. The line and instruction counts and the Budget stop are the
    same.
  - Every other sink still gets whole lines: lists, files, lockstep
    benches, and subclasses such as bench_e1's hashing one.
- **`reduce()`.**
  - The opname cache and the code fetch are inlined, and method names
    are cached. The dispatch of an instruction is still `getattr` on
    the machine, so an `i_*` method patched on the class or the
    instance is still taken.
  - The `I` event is written inline unless `event` is replaced on the
    machine (u2_append, u3_goals, r8_entry_trace) or `type(self).event`
    is not `Machine.event`.
  - `end_reduction`'s resource walk up the shoen chain is inlined
    unless `rsc_left`, `set_rsc_left` or `chain_of` differs from
    Machine's on the machine's class.
  - **Caveat on these guards.** A patch assigned to `Machine.event`,
    `Machine.opname` or `Machine.rsc_left` and its kind on the class
    itself would be bypassed, as would an instance patch of `opname`,
    `rsc_left`, `set_rsc_left` or `chain_of`.
    - None exists in the tree (grep, 2026-12-04). The patches found
      replace `i_*` methods, `alloc` and `merger_*` (u3e_merger), or
      `reduce` and `end_reduction` on an instance or on PE
      (r9_mgtp_probe, m4_shoen). Each of those is still taken.
    - A future patch of one of the inlined methods must go through a
      subclass.
- **`pimm_gc`.**
  - The from-space is dropped in C: the same pops.
  - A block (a string, a module, a record) is copied with two
    `dict.update` calls when the ranges are apart.
  - `get` and `put` are bound to the dict's own methods, unless a
    subclass has its own.

## The profile (CPython, cProfile, the first 2M instructions from the prompt)

Before the change, laputa's 2M took 63.8 s under the profiler and
mgtp_n's 32.7 s. Laputa's top 10 by own time:

| # | function | calls | tottime |
|---|---|---|---|
| 1 | `pimm.string` | 96,236 | 18.6 s |
| 2 | `_Mem.__setitem__` | 18,951,622 | 9.2 s |
| 3 | `make_string` | 34,036 | 7.0 s |
| 4 | `pimm_gc.run` (the first collection) | 1 | 6.5 s |
| 5 | `dict.pop` (its from-space) | 76,714,832 | 5.8 s |
| 6 | `reduce` | 60,712 | 2.3 s |
| 7 | `Capped.append` | 22,551,678 | 1.4 s |
| 8 | `Collector.put` | 3,520,445 | 0.9 s |
| 9 | `dict.__getitem__` | 5,035,667 | 0.9 s |
| 10 | `jis_to_euc` (the runner's file serving) | 110 | 0.8 s |

After the change, laputa's 2M took 34.3 s and mgtp_n's 22.2 s. Laputa's
top 10:

| # | function | calls | tottime |
|---|---|---|---|
| 1 | `pimm_gc.run` (the first collection, its pops now in C inside it) | 1 | 7.6 s |
| 2 | `pimm_gc.scan` | 1 | 4.7 s |
| 3 | `make_string` | 34,036 | 3.1 s |
| 4 | `reduce` | 60,712 | 2.4 s |
| 5 | `pimm.string` | 59,237 | 2.0 s |
| 6 | `dict.update` (`_Mem.block`, gc blocks) | 80,850 | 1.2 s |
| 7 | `jis_to_euc` | 110 | 1.0 s |
| 8 | `dict.__getitem__` | 4,067,813 | 1.0 s |
| 9 | `_Mem.__setitem__` | 1,960,919 | 0.8 s |
| 10 | `home_bytes` (the runner's file serving) | 55 | 0.6 s |

What is left at the top is the one-off first collection and the
runner's start-up (file serving). In a long run, the work per
instruction is `reduce`, the traced writes and the strings.

## Rates

The headline, measured 2026-12-04:
- **What was run.** `bench_e1.py PROMPT.pkl --budget 20000000 ROW`, the
  median of 3, in instr/s.
- **What is compared.** "Before" is master 62491a79's `ref/pimm`; "after"
  is this branch. The two were run back to back for each row and Python.
- **The machine.** Other agents' jobs were running, at the load averages
  shown; no other job of this work ran beside them.
- **Same outcome.** Each fingerprint is identical before and after.

| row | Python | before (master 62491a79) | after (E1) | speed-up | fingerprint |
|---|---|---|---|---|---|
| mgtp_n | CPython 3.15 | 249,159 (277,666 without gc; load 13.6) | 355,954 (406,645; load 9.7) | 1.4x (1.5x without gc) | ed96cf463af3a617 same |
| mgtp_n | PyPy 3.12 | 1,059,434 (1,140,381 without gc; load 12.9) | 1,606,426 (2,034,795; load 12.6) | 1.5x (1.8x without gc) | ed96cf463af3a617 same |
| laputa | CPython 3.15 | 200,034 (216,736 without gc; load 18.7) | 410,130 (476,963; load 15.0) | 2.1x (2.2x without gc) | b6e9be0af906305e same |
| laputa | PyPy 3.12 | 867,566 (924,727 without gc; load 11.6) | 1,390,627 (1,715,855; load 11.0) | 1.6x (1.9x without gc) | b6e9be0af906305e same |

mgtp_n: CPython before -> PyPy after: 6.4x (7.3x without gc)

laputa: CPython before -> PyPy after: 7.0x (7.9x without gc)

The 5M runs at each step are noisier, and the start-up is a larger part
of them. They are the medians of 3 from the same bench, in instr/s:

| step | load | laputa CPython | mgtp_n CPython | laputa PyPy | mgtp_n PyPy |
|---|---|---|---|---|---|
| master 62491a79 | 10 | 86,298 | 170,911 | 319,489 | 738,225 |
| strings, terse trace, gc pops in C | 14-17 | 201,232 | 252,653 | 484,496 | 841,609 |
| + reduce loop, end_reduction, gc block copy, make_string fast path | 17-24 | 134,016 | 211,051 | 401,897 | 706,015 |

The last step's 5M figures came at a load of 17-24 and do not separate
its gain from the load: the 20M table above is the comparison.  The
strings and the terse trace carry most of the pure-Python gain (laputa's
compile is string-bound: `i_string` decoded whole strings for a length,
`string_operation` and `set_element` copy them), PyPy the rest.

**Step 3 not taken.**  CPython before to PyPy after is about 6-7x at
20M instructions, and the long runs below went at 1.6-6.1M instr/s
against the planning 120k: every former BUDGET row now runs to its end
in minutes, so Cython/mypyc was not needed.

## Long runs (PyPy, from the prompt, `ifs_sweep.py --run --budget`)

Commands: `pypy3 -I ref/pimm/ifs_sweep.py --run PROMPT.pkl DIR --jobs 2|3 --budget 1000000000|3000000000 ROWS`.
These runs used the code of commit 386cda1b. Each row's wall time is
from the runner's `running` and `done` lines, so it includes the row's
start-up (its first collection and the file serving).

| row | budget | instructions | s | M instr/s | stop |
|---|---|---|---|---|---|
| mgtp_n | 1G | 156,224,303 | 59 | 2.65 | nothing left to run (RUNS-DIFFERS: Ncalc = 31, manual 18) |
| mmi | 1G | 120,697,672 | 69 | 1.75 | nothing left to run (RUNS-NO-ORACLE; STOPS(failure: Error> multiply_keyed_bag) since the ` Error>` rule, 2026-12-04, ifs_apps.md §2) |
| multialign_run | 1G | 1,000,000,001 | 174 | 5.75 | budget |
| multialign_run | 3G | 1,346,945,136 | 221 | 6.09 | heap full |
| ppss | 1G | 195,974,854 | 83 | 2.36 | model: a variable goals wait on bound to a merger input |
| h907_nseq | 1G | 774,599,913 | 211 | 3.67 | nothing left to run (RUNS-DIFFERS) |
| h907_nogc | 3G | 447,467,555 | 129 | 3.47 | heap full |
| h907_shell | 3G | 767,034,124 | 203 | 3.78 | nothing left to run (RUNS-DIFFERS) |
| h907_nseq+alt | 3G | 658,651,039 | 199 | 3.31 | heap full (not taken: the row keeps its 150M budget and pin) |
| dulcinea | 3G | 105,039,404 | 66 | 1.59 | past the heap limit |
| dulcinea+alt | 3G | 407,135,418 | 230 | 1.77 | heap full |
| colodex | 3G | 217,345,765 | 108 | 2.01 | model: complement |
| colodex+alt | 3G | 217,233,847 | 134 | 1.62 | model: complement |
| rodin | 3G | 250,178,389 | 121 | 2.07 | heap full |
| laputa | 3G | 301,160,852 | 107 | 2.81 | heap full |
| ldlib_mended | 3G | 207,991,594 | 108 | 1.93 | compile: invalid macro argument |
| robot | 3G | 197,106,352 | 104 | 1.90 | nothing left to run (RUNS-NO-ORACLE) |
| aya+alt | 3G | 529,911,012 | 207 | 2.56 | past the heap limit |

**The PyPy-made pins hold under CPython.** mgtp_n was run again with
`python3` (CPython 3.15, after E1) and its own new budget (200M, no
`--budget`). It ended at the same 156,224,303 instructions, with
`Result = unsat` and `Ncalc = 31`. It took 281 s, about 556k instr/s.
Only this row was cross-checked; the other pins come from the one PyPy
run each.

What moved is recorded in `run_everything_plan.md` §3 ("E1, done"),
`ifs_apps.md` §2-§4 and `ifs_rows.py`. Every former BUDGET row now ends
before its budget, and none spends it.

The planning rate of `run_everything_plan.md` §3 was 120k instr/s
(84k-247k), on CPython before E1. The long runs above went at
1.6-5.8M instr/s, 2-3 rows at a time on a machine at load 15-24.
