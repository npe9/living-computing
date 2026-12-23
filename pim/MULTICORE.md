# PIMOS on a multi-core computer

This page is for KL1 and FGCS researchers. It explains how to run the
original PIMOS 3.6 on an ordinary multi-core machine, with parallel KL1
programs typed at its shell. The full details, with every measurement
and every caveat, are in [`docs/multicore_demo.md`](docs/multicore_demo.md)
and [`docs/quickstart.md`](docs/quickstart.md).

## What it is

- **PIMOS 3.6 is ICOT's own, unchanged.** The kernel, shell, Listener
  and KL1 compiler are the original object modules from the PIMOS
  distribution. ICOT's own IPL loads and links them. Nothing in PIMOS
  was rewritten.
- **The processor is emulated.** `ref/native` is a new emulator of
  PIM/m's KL1-B instruction set, written in Rust. It runs each PE on
  its own OS thread, with shared-nothing PE memories and messages
  between PEs, as on PIM/m. It is not cycle-accurate, and it has no
  microcode or mesh network. A separate track of this project works on
  PIM/m's real microcode (`ref/pu`).
- **The programs are ICOT's.** They are KLIC 2.002's `disttest/nq13.kl1`
  and `disttest/nqueen.kl1`, read from the original KLIC tarball, and
  MGTP/N from its distribution. Each answer is compared byte for byte
  with KLIC's own expected output (`disttest/cmpdir`). The ports change
  only two things: `@lower_priority` becomes `@priority($,-1)`, and
  output goes through `io:outstream`.
- **You type at the PIMOS shell yourself.** The programs are compiled
  with PIMOS's own compiler and run from its own Listener.

## Quick path: without the IPL step

The one-time setup below needs a 64 GB machine. To skip it, download the
linked PIMOS machine (18 MB) from the release
[`pimos36-slim-2026-12-22`](https://github.com/npe9/living-computing/releases/tag/pimos36-slim-2026-12-22).
It was made by the setup below from a fresh clone of commit c05ec9cb.
You need Python 3 and Rust/cargo, and about 16 GB of memory for a run.

    git clone https://github.com/npe9/living-computing
    cd living-computing/pim
    cargo build --release --manifest-path ref/native/Cargo.toml
    mkdir -p ~/pim-checkpoints
    curl -L -o ~/pim-checkpoints/slim.pkl \
      https://github.com/npe9/living-computing/releases/download/pimos36-slim-2026-12-22/pimos36-slim-c05ec9cb.pkl
    shasum -a 256 ~/pim-checkpoints/slim.pkl
    # must print 2e63a0fb103307803d2de5d2790989f55a6f70ee3e1bd5dc3ccbf552d0a1f5d2
    export M5_CACHE=~/pim-checkpoints/slim.pkl
    python3 ref/native/demo.py none --shell --n 16

`none` stands for `LINK.pkl`, which is not read once `slim.pkl` exists.
The file is a Python pickle, and loading a pickle runs code, so check the
hash first. If a later change to `ref/pimm` stops it loading, make it
yourself with the setup below, which stays the reproducible route.
Then go on at "Starting PIMOS on N PEs" below.

## Setting up (once)

You need Python 3, Rust/cargo and about 9 GB of disk. The one-time
setup needs a machine with 64 GB of memory: on 2026-12-22 it peaked at
36 GB resident (47 GB footprint). Each run after it needs about 16 GB.
PyPy 3 is optional; plain `python3` works for every command below.
It was tested on an Apple M4 Max with 16 cores and 64 GB, most recently
from a fresh clone on 2026-12-22 (Python 3.15, Rust 1.102 nightly).

    git clone https://github.com/npe9/living-computing
    cd living-computing/pim
    mkdir -p ~/pim-checkpoints

    # About 15-25 minutes: run ICOT's IPL to load and link PIMOS.
    python3 ref/pimm/longrun_ipl.py --reference --save ~/pim-checkpoints/LINK.pkl

    # Build the emulator.
    cargo build --release --manifest-path ref/native/Cargo.toml

## Starting PIMOS on N PEs

    export M5_CACHE=~/pim-checkpoints/slim.pkl
    pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --shell --n 16

(Use `python3` in place of `pypy3` if PyPy is not installed.) The first
run makes `slim.pkl` (18 MB), the linked PIMOS with its garbage
collected. Later runs read only `slim.pkl`, so `LINK.pkl` may then be
deleted; keep the path argument, which is not read once `slim.pkl`
exists.

`--n` sets the number of PEs; each PE is one OS thread. After about 30
seconds (loading the checkpoint), PIMOS prints its greeting and
`Shell>>`. From then on, every line you type goes to PIMOS, and PIMOS's
reply is printed. After each reply, a bracketed line gives the time,
the number of PE threads and the reductions. The console does not echo,
so your typing appears only as you type it. Type `quit` or press Ctrl-D
to end.

## Running 13 queens from `Shell>>`

Type these lines one at a time. The program is KLIC 2.002's
`disttest/nq13.kl1`, already in your home directory as `nq13_s0.kl1`.
`klicshim.kl1` supplies `io:outstream`, which the KLIC programs use.

    Shell>> cn
    Current node   = 0
    Number of node = 16

    Shell>> compile
    ** KL1 Compiler **
    COMPILE> !package work
    COMPILE> klicshim
    "work:: io" Loaded
    COMPILE> nq13_s0
    "work:: main" Loaded
    COMPILE> !exit

    Shell>> listener
    *** KL1 LISTENER (V 3.600 20-May-93) ***
    [1] default_package(work).
    [2] statistics.
    [3] main:main.
    73712
     153117247 reductions
    [4] exit.
    Shell>>

`statistics.` makes the Listener print the reduction count after each
goal. The compiler prints more lines than are shown here, including
warnings that are expected: "not included in the working packages :
work" when the package is first made, and "no with_macro declaraion.
assumed `pimos'" (PIMOS's spelling) for each KLIC file.
`73712` is the answer in KLIC's `disttest/cmpdir/nqueen13.out`.

To run other board sizes, compile `nqueen_s0` (KLIC's `nqueen.kl1`) in
the same way, then type `main:main(12).` (answer 14200) or
`main:main(14).` (answer 365596) at the Listener.

## Your own KL1 program

Name the file when you start, and it appears in the PIMOS home
directory:

    pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --shell --n 16 --file hello.kl1

Then compile it as above (`compile`, `!package work`, `hello`, `!exit`),
and call it from the Listener after `default_package(work).`. Tested
with a three-line module, `hello:main(X).`, which printed `X = 42`.

## Checking that it works, without typing

`demo.py` without `--shell` types the steps above by itself and checks
every answer against KLIC's expected output. It prints `demo: PASS` or
`FAIL` lines. A run on 2026-12-18 on 16 threads, with the machine
heavily loaded (load average about 180):

    pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 16

    nq13     drive    8.274 s  answer 73712
    nq12     drive    1.046 s  answer 14200
    nq14     drive   49.649 s  answer 365596
    mgtp     drive    0.397 s  answer unsat
    demo: PASS (N = 16, 9 steps, 77.3 s in all)

On a quieter machine (load 8-35), the same run took 2.4 s for 13
queens and 14.2 s for 14 queens.

## How fast

These are 13-queens times, drive only. The emulator is the same in
every row:

| PE threads | time (s) | speed-up |
|---|---|---|
| 1 | 18.45 | 1.0x |
| 2 | 9.61 | 1.9x |
| 4 | 6.76 | 2.7x |
| 8 | 4.31 | 4.3x |
| 16 | 3.02 | 6.1x |

Source: `ref/native/README.md`, "Threads (S4, 2026-12-10)", the
median of three runs at load average 10-21.

At 16 threads, 13 queens runs at about 50 million reductions a second
(153,117,247 reductions in 3.02 s).
For comparison, PIM/m's printed figure for one PE is about 615 KLIPS on
`append`. The two are not the same unit: reductions of a parallel search
are not logical inferences of `append`. KLIC, which compiles KL1 to C,
is still 25-29 times faster than this emulator, measured at comparable
load,, which interprets KL1-B
one instruction at a time. No tuning has been done yet.

## Limits today

- The demo starts from the saved link checkpoint (ICOT's IPL, run once),
  not from a cold boot of the hardware. From there it takes about 0.4 s
  to reach `Shell>>`.
- PIM/m's ready-queue priorities are not modelled. Four small scheduling
  rules stand in for them, and `docs/multicore_demo.md` lists each one.
  The answers are fixed by the programs. Reduction counts and MGTP/N's
  step count vary slightly with the thread schedule.
- A file of your own goes in with `--file` when PIMOS starts. There
  is no editor at this console; to type a program inside the system,
  use the SIMPOS window (`tools/simpos.sh`, `docs/quickstart.md` §4).
- PIMOS, the KLIC programs and MGTP/N are ICOT Free Software and come
  with NO WARRANTY. The emulator, the console stand-in and the demo
  driver are this project's own.
