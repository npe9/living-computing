# KLIC 3.002 parallel on this host (stage S1, milestone C1; OURS)

The multicore sidequest's Route C spike (`docs/multicore_plan.md` §3.3,
§6 row S1; goal: owner, 2026-12-10). KLIC 3.002 (ICOT Free Software,
Sept. 1997) built from the held archive on macOS arm64 (Apple M4 Max,
12 performance + 4 efficiency cores) with clang, and its own parallel
test programs checked against its own printed answers (`cmpdir/`).

**Result (2026-12-10):**
- **Sequential runtime:** builds; `make tests` passes all 22 of its
  programs against their `.res.cmp`.
- **Distributed runtime over the `shm` transport (`libklicd`): SOUND in
  every run made.** All 14 `disttest/` protocol tests and `slife`
  match `cmpdir/` on 1, 2, 4, 8 and 16 workers, 30 times each (2,250
  runs), plus `read`, `throw`, `unify` at `-p2` (180 runs); nqueen 12,
  13, 14 print 14200, 73712, 365596 at every worker count; the 61-line
  `nq13.kl1` printed 73712 in 150 of 150 runs. Load average 7-60 from
  other agents' jobs throughout.
- **Shared-memory runtime (`libklics`, `shmtest/`): builds and runs
  nqueen correctly, but is UNSOUND on arm64.** `vector_built` and
  `vector_built_2` hang, or die with "out of range" or "perpetual
  suspending goals", in about 1 run in 5 at 2-8 workers (shrunk case
  below). Per the time box it was not debugged further.

## What is OURS

Our work, except: `COPYRIGHT` and `COPYRIGHT-JIPDEC` (KLIC 3.002's own
licence files, copied unchanged, as its terms require); the diff's
context and removed lines and the template lines in the two `.in`
files, which are held KLIC text under the same terms:

| File | What |
|---|---|
| `build.sh` | extracts the held archive (checksum-checked) into an empty scratch dir, applies the diff, writes Configure's four outputs by hand, `make all` |
| `config.h.in`, `Makefile.head.in` | hand-written stand-ins for what `Configure` writes (Configure:1011-1210, `runtime/config/shm/config.h.sh`); Configure needs a `libc.a` to scan, which macOS lacks, and knows only SPARC, Alpha and i386 for shared memory |
| `lock_arm64.c` | the one new piece for the distributed runtime: `s_lock`, `s_unlock`, `store_barrier` on GCC/clang `__atomic` builtins, modelled on the held `runtime/config/shm/INTEL/lock.s` (swap in -1 until 0 comes back; store 0), with acquire/release ordering and a real fence because arm64 is weakly ordered |
| `klic-3.002-arm64.diff` | patches to held source (below) |
| `check.py` | builds the test programs and checks every answer; prints the timing table |

The diff (`patch -p1`), each change marked `patched` in the source:
- clang fixes, the same as the KLIC 2.002 recipe
  (`docs/pkl1/klic_oracle/README.md`): the gcc "volatile function does
  not return" idiom (`basic.h`, `g_basic.h`, `generic.c`); an early
  `extern` of an incomplete array (`options.h`);
- held-source bugs a modern compiler rejects: a missing `&`
  (`runtime/bb.c`:263), `#ifdef 0` (`xio.c`:57, `kmain.c`:197),
  `<malloc.h>` (`interpe.h`), two lvalue casts and four declarations
  that disagree with `shm.h` on `Volatile` (`shm_rsv.c`);
- an `ARM64` branch in `runtime/config/shm/distpkt.h` (declares the
  lock functions and makes `store_barrier` a function);
- an `ARM64` branch in `include/klic/shm_machine.h`: `n_lock`,
  `n_unlock`, `s_lock`, `s_unlock`, `klic_barrier` on `__atomic`
  builtins. The logic is SPARC/INTEL's; the widths are ALPHA's (the
  generator slot is the pair's second 64-bit word).

## Licence finding

KLIC 3.002's `COPYRIGHT` ("ICOT Free Software", §2) lets anyone use,
modify, copy and distribute the program, original or modified, provided
the §3 NO WARRANTY text always appears on or is attached to it.
`COPYRIGHT-JIPDEC` applies the same terms to the parts JIPDEC/AITEC
holds (the 1996-97 changes). So the diff, which carries held source
lines as context, is committed with both files beside it. The archive
itself stays out of git (`docs/nonlocal/`, manifest row
`ICOT_OTHER_MANIFEST.md`:1547, SHA-256 `a69b4616...0fbc40`, checked by
`build.sh`).

## Recipe

    pim/ref/klic_par/build.sh  SCRATCH/klic3        # about 1 min
    python3 pim/ref/klic_par/check.py SCRATCH/klic3/klic-3.002              # dist, ~1 min
    python3 pim/ref/klic_par/check.py SCRATCH/klic3/klic-3.002 --suite shm  # expect FAIL lines (vector_built*)

`build.sh` finds the archive in this tree's `docs/nonlocal/`, else the
main checkout's (worktrees may lack held files), else `$KLIC_TGZ`. It
builds all four libraries (`libklic`, `libklict`, `libklicd` over
`shm`, `libklics`). `check.py` options: `--workers 1,2,4,8,16`,
`--reps` (nqueen timing runs, default 3), `--test-reps` (protocol test
repeats, default 1), `--nq13-reps`, `--timeout` (default 300 s per run),
`--no-nq14`, `--json`.

`-pN` starts N reduction processes plus the parent "shoen" process,
each `fork()`ed, sharing `mmap`ed blocks (`runtime/config/shm/distproc.c`).
`check.py` starts every run in its own session and kills its process
group at the end; it reports any run that left processes behind (none
did).

It is opt-in, **not in the suite**: it needs a C compiler, builds into
scratch, and its timings depend on the machine's load.

## Measurements

`check.py --reps 5 --nq13-reps 5`, 2026-12-10 10:00, nqueen built with
`-O`. Wall time is the median of 5 runs, launch to exit, from
`check.py`; "resp" is the program's own "Response time" median. The
host's 1-minute load average was **31-55** during these runs (other
agents' jobs). The distributed runtime is slower at `-p16` than at
`-p8`; that was so at load 6.5 too (nq13 0.206 s against 0.121 s;
nq12 0.227 s against 0.041 s), so it is not only the load. The cause
was not investigated. Candidates (INFERENCE): 17 processes on 12
performance + 4 efficiency cores with static `mod NNodes` placement
(the slowest core bounds the run), spin-waits, and the 10 ms polling
timer. The shared-memory runtime held 5.1-7.0x at `-p16`.

Distributed runtime over `shm` (`disttest`, sound):

| N | -p1 | -p2 | -p4 | -p8 | -p16 | answer |
|---|---|---|---|---|---|---|
| 12 | 0.113 s | 0.074 (1.5x) | 0.054 (2.1x) | 0.059 (1.9x) | 0.172 (0.7x) | 14200, 25/25 |
| 13 | 0.638 s | 0.459 (1.4x) | 0.227 (2.8x) | 0.170 (3.8x) | 0.565 (1.1x) | 73712, 25/25 |
| 14 | 3.749 s | 1.947 (1.9x) | 1.108 (3.4x) | 0.795 (4.7x) | 1.842 (2.0x) | 365596, 25/25 |
| 14 resp | 3.742 s | 1.942 | 1.101 | 0.780 | 1.722 | |
| nq13.kl1 | 0.608 s | 0.359 | 0.204 | 0.182 | 0.249 | 73712, 25/25 |

Shared-memory runtime (`shmtest`, answers right for nqueen but the
runtime is unsound, see below; for comparison only):

| N | -p1 | -p2 | -p4 | -p8 | -p16 | answer |
|---|---|---|---|---|---|---|
| 13 | 0.503 s | 0.257 (2.0x) | 0.139 (3.6x) | 0.089 (5.7x) | 0.098 (5.1x) | 73712, 25/25 |
| 14 | 2.956 s | 1.506 (2.0x) | 0.770 (3.8x) | 0.457 (6.5x) | 0.423 (7.0x) | 365596, 25/25 |

Earlier runs at lower load agree: at load about 7, dist nq13 took
0.557 s at `-p1` and 0.121 s at `-p8` (4.6x). In the dist soak (load
about 24), nq13 was 0.497 s at `-p1` and 0.121 s at `-p8` (4.1x). For
scale: KLIC 2.002 sequential ran nq13 in 0.49 s user (§2.2), and the
held `disttest/Makefile`'s own reference times (1990s hardware) were 181 s for
nq13 on one node and 24.9 s on 8.

The headline is nq14 (the 12 and 13 runs are short enough that
process start-up shows): 3.7 s on one worker, 0.80 s on 8 (4.7x) for
the distributed runtime, 0.46 s on 8 (6.5x) for the shared-memory one,
under a load average of about 40.

## Proven discriminating (injections, OBSERVED, 2026-12-10)

Each was a private copy of this directory, built and run with
`check.py --workers 2,8 --test-reps 1 --nq13-reps 5 --reps 1 --no-nq14
--timeout 20` (50 runs: 15 programs x 2, read/throw/unify x 2 args,
nqueen 12/13 x 2, nq13 x 10):

| Injection | Observed |
|---|---|
| A: dist `s_lock` returns at once (no lock) | 47 of 50 FAIL: every protocol test, nqueen and nq13 hang (TIMEOUT), most printing "illegal exp record" or "Error in check_decode_stack"; only `unify` 1000/2000 and `t0thr2 -p2` passed |
| B: dist `store_barrier` empty | 0 FAIL: NOT caught. `store_barrier` orders only `sendsig`'s wake-up flags; the buffer itself is under the lock, and the 10 ms interval timer (`-I10000`) polls anyway |
| C: shm `s_lock` empty | 17 of 50 FAIL: every `-p8` run hangs (10 protocol tests, nqueen 12/13, 5 nq13); every `-p2` run passes |
| D: shm `klic_barrier` empty | 1 of 50 FAIL: `vector_built -p8`, "Fatal Error: out of range (in unknown method of data object of class "vector")". NOT discriminating: the un-injected build fails that test the same way about 1 run in 5 |

So A and C prove the checks see a missing lock; B and D are not caught
above the shared-memory runtime's own failure rate.

## The shared-memory runtime: what failed (time-boxed, not fixed)

Shrunk case: `shmtest/vector_built -p2` (or `-p8`), 100 runs each,
3 s timeout, load average about 50:

| Build | `-p1` | `-p2` | `-p4` | `-p8` |
|---|---|---|---|---|
| as committed (acquire/release, fences) | 100 ok | 76 ok, 24 hang | 82 ok, 13 hang, 5 die | 81 ok, 16 hang, 3 die |
| every lock op `SEQ_CST` plus fences around `n_lock`/`n_unlock` | | | | 80 ok, 16 hang, 4 die |
| runtime and programs at `-O0` | | 84 ok, 16 hang | | 73 ok, 14 hang, 13 die |

`vector_built_2 -p8`: 94 ok, 6 hang. The 30-repeat soak failed only
these two programs (33 of 2,430 runs); the other 13 protocol tests,
nqueen 12/13 and nq13 always matched.

Reading (INFERENCE): stronger ordering at the lock and barrier sites
does not change the rate, and neither does stopping the compiler's
reordering. That rules out too-weak ordering at those sites. It does
not rule out a logic slip in our `n_lock` port, nor a shared write
published with no barrier at all (safe on SPARC and i386, whose stores
are seen in order; the held Configure warns the INTEL variant "has been
not tested on parallel computers yet"), nor a race in the held runtime.
The failing tests pass a vector to another PE with `@node` and read and
update it there (`vector_element`, `set_vector_element`).

Next step if wanted (not run, per the time box): the ARM64 branch is
plain `__atomic` C, so the same tree should build with `cc -arch x86_64`
and run under Rosetta 2 on this host (`arch -x86_64 /usr/bin/true`
works), which gives x86-64 store ordering. A pass there points at weak
ordering (then fence each shared publication in `shm_*.c`,
`gg_shvar.c`, `gmvv.c` and bisect); a fail points at our `n_lock` or a
held race.

The distributed runtime over `shm` passes its own `vector_built` tests
in all 150 soak runs, so C1 stands on it.

## For Route A

- `runtime/export_table.c`, `import_table.c` and the `ge_*.c`
  generic-exref objects are a held C implementation of export/import
  tables with WEC, running and checked here; `disttest/wec_exhaust_1-3`,
  `wec_indirect`, `unify_exrefs`, `t0thr1-3` are ready-made protocol
  oracles (with printed answers) for a native emulator's tables.
- The `shm` transport (`distpkt.c`: one locked ring buffer per PE in an
  `mmap`ed block, a wake-up by writing the target's `heaplimit0`) is a
  working model of PE-to-PE messaging on one host. It needs the polling
  timer: with `-noitimer`, nq13 hung at `-p2` and `-p8` (5 of 5 runs
  observed) and `wec_exhaust_2 -p8` did not match its answer within 30 s.
  Reading (INFERENCE): a wake-up written while a PE is idle can be
  missed, and the timer's poll is what recovers it.
