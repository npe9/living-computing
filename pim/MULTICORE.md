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
- **The demo types at the PIMOS shell as a user would:** `cn`, then
  `compile`, then `listener`, then `main:main.` The answer appears on
  the PIMOS console.

## Running it

You need Python 3, Rust/cargo, about 9 GB of disk and about 28 GB of
memory for the one-time setup. PyPy 3 is optional. It was tested on an
Apple M4 Max with 16 cores.

    git clone https://github.com/npe9/living-computing
    cd living-computing/pim
    mkdir -p ~/pim-checkpoints

    # Once, about 13 minutes: run ICOT's IPL to load and link PIMOS.
    python3 ref/pimm/longrun_ipl.py --reference --save ~/pim-checkpoints/LINK.pkl

    # Build the emulator, then boot PIMOS on 16 PE threads and run the programs.
    cargo build --release --manifest-path ref/native/Cargo.toml
    export M5_CACHE=~/pim-checkpoints/slim.pkl
    pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 16

`--n` sets the number of PEs (threads). `--goals cn,nq13` picks the
programs. `--window FILE` saves the PIMOS console text.

## What you should see

Output from a run on 2026-12-18 (16 threads, a heavily loaded machine
with load average about 180):

    boot     drive    0.365 s  answer Shell>>
    cn       drive    0.024 s  answer 16
    nq13     drive    8.274 s  answer 73712
    nq12     drive    1.046 s  answer 14200
    nq14     drive   49.649 s  answer 365596
    mgtp     drive    0.397 s  answer unsat
    demo: PASS (N = 16, 9 steps, 77.3 s in all)

On a quieter machine (load 8-35), the same run took 2.4 s for 13
queens and 14.2 s for 14 queens.

And the PIMOS console:

    Shell>> cn
    Current node   = 0
    Number of node = 16
    ...
    *** KL1 LISTENER (V 3.600 20-May-93) ***
    [3] > main:main.
    73712
     153117247 reductions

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
- There is no command-line option yet for running your own KL1 file on
  N threads. On one PE you can type a program at the shell with
  `longrun_ipl.py --type` (`docs/quickstart.md` §4). You can also enter
  it in the SIMPOS window (`tools/simpos.sh`).
- PIMOS, the KLIC programs and MGTP/N are ICOT Free Software and come
  with NO WARRANTY. The emulator, the console stand-in and the demo
  driver are this project's own.
