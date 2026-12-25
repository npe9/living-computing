# Using the Stretch: a tutorial

You will run a shift on an IBM 7030 as its users did in the early 1960s: hand in
card decks, let IBM's own operating system (MCP) run them, and read the printed
listing. The main job works out how many neutrons get through a radiation shield.

You need a Mac or Linux machine with git, Python 3 and Rust. No knowledge of the
7030 is assumed. Every command below was run on 2026-12-25, and the output shown
is real.

## What is IBM's and what is ours

| piece | whose |
|---|---|
| MCP: job control, loader, console messages, error dumps | IBM's code, transcribed from the March 1963 listing |
| the system tape's dictionary and index, BSS (the FORTRAN loader), the FORTRAN library | our reconstructions; no original is held |
| the FORTRAN compiler and the assembler | our reconstructions, and in this tutorial they run on **your** computer, not on the 7030 |
| the operator who mounts tapes and loads the reader | a script of ours |
| the demonstration decks in `tutorial/` | ours |

The jobs run on a functional emulator, which is quick but keeps no 7030 time. The
timed machine is the Bluespec model; see "How long would it really have taken?".

## Set up, once

The emulator is on a branch that is not merged yet, so check it out beside this
repository. From the repository's top folder:

    export STRETCH=$PWD/stretch
    git fetch origin
    git worktree add --detach ../stretch-emu origin/stretch-software-up
    cd ../stretch-emu/stretch/emu
    cargo build --release

Stay in that `emu` folder, in the same terminal, for the rest of the tutorial.

## 1. Your first job

    ./run_job.py --job HELLO $STRETCH/tutorial/hello.strap

The first run also starts up MCP from its system tape, so MCP's start-up messages
come first. Then:

    CONSOLE  HELLO      00:00:02
    PRINTER  1       JOB,HELLO
    PRINTER  - TIME  00/00/02,  DATE 00/00/00,    VERSION    03/15/63
    PRINTER  -HELLO FROM A JOB UNDER MCP
    PRINTER  -SECOND LINE

`CONSOLE` is what MCP types to the operator. `PRINTER` is the listing you would
collect; the first character of each line tells the printer how far to space.
`OPERATOR (ours)` lines are the script doing what a person did.

## 2. Something interesting: neutrons through a wall

Neutrons enter a wall. Each travels a random distance, then collides. At a
collision it either scatters in a new direction or is absorbed. Follow 5,000 of them
and count how many get out the far side. This is the Monte Carlo method.

    ./run_job.py $STRETCH/tutorial/shield.cards > ~/shield.out
    grep PRINTER ~/shield.out

After the loader's storage map come three walls of the same thickness:

    PRINTER  JTHROUGH      0.1316   NO-SCATTER LAW   0.1353   BACK OUT   0.0000
    PRINTER  JTHROUGH      0.1940   NO-SCATTER LAW   0.1353   BACK OUT   0.1158
    PRINTER  JTHROUGH      0.3584   NO-SCATTER LAW   0.1353   BACK OUT   0.3582

Each is followed by a bar chart of where the absorbed neutrons stopped.

The listing ends with a job called `LASTCARD` that is rejected. That is not your
mistake: our operator script adds that card to mark the end of your data.

**Is it right?** With no scattering the exact answer is e^-2 = 0.1353. The first
wall gives 0.1316, less than one standard error (0.0048) away. The other two
walls show why shields are hard: the more a material scatters instead of
absorbing, the more neutrons get through.

The same program in Python must agree on every neutron:

    python3 $STRETCH/tutorial/check_shield.py ~/shield.out

    PASS: every count agrees

**Make it yours.** The last lines of `shield.cards` are the data cards:

      5000    2.0000    0.5000

That is the number of neutrons, the wall's thickness in mean free paths, and the
chance of scattering. Copy the file, keep the columns lined up, and try:

- a thicker wall: how thick before fewer than 1 in 100 get through?
- more neutrons: ten times as many should cut the error about threefold;
- your own FORTRAN. Statements start in column 7. This is 1963 FORTRAN IV, so
  initial values are written `DATA STAR(1H*)`, not with slashes.

(`check_shield.py` only knows the three walls in the original deck.)

## 3. How people really worked

These come from IBM's MCP Reference (C22-6678-1). Page numbers are the printed ones.
Page 37 was read on the page image, the others in the machine-read text.

### The programmer: cards in, listing out

You wrote on coding forms, had cards punched, and handed in a deck. You did not
touch the machine. The deck told MCP what to do (pp.7-8, 13):

| card | meaning |
|---|---|
| `B JOB,name` | a new job starts here |
| `B TYPE,COMPILGO,FORTRAN` | compile it and run it |
| `B TYPE,COMPILE,...` | only compile it, and punch a binary deck |
| `B TYPE,GO` | run a deck that is already binary |
| `B IOD,...`, `B REEL,...` | the tapes and files it needs |
| `T SUBTYPE,FORTRAN`, `T SUBTYPE,DATA` | what the next cards are |

*Try it:* open `shield.cards` and find each part. Here only `COMPILGO` and `GO`
work for FORTRAN; `COMPILE` is refused.

### The programmer again: reading a dump

When a job failed, MCP ended it, printed the registers and storage, and went on to
the next job. You worked out the fault on paper.

    ./run_job.py --job CRASH $STRETCH/tutorial/crash.strap

    PRINTER  - DS  INTERRUPT AT LOCATION 200000.4
    PRINTER  -LC 200000.4    IT 1772214    UB 200002    LB 200000 ...
    PRINTER  -200000  001750.40 E0    000040.10 00 ...

*Read it:* `DS` means the program tried to store outside its own area. `LB` and
`UB` are the area's limits. The last line is storage from 200000 on: the first
instruction names address 001750. All of these are octal, and octal 1750 is 1000,
the bad address in `crash.strap`.

### The analyst: a real research program on a data tape

CHITRAN is a chi-square statistics program from a 1960s report. Its data comes on
cards and on tape 4156, which the operator had to mount:

    ./run_job.py --reel PUL=PUL04156 \
      --tape-text 04156=../decks/fortran/ad0646577_chitran.tape4156 jobs/chitran.cards

*Test it:* this compares CHITRAN and two more report programs with the printed
pages, in about 12 seconds:

    ./check_fortran_jobs.py

It ends `ALL CHECKS PASSED`. The `FINDING` lines are known differences: 26 of
CHITRAN's 350 lines differ in a last digit.

### The operator: keeping the queue moving

The operator stacked many jobs in the reader, mounted the tapes MCP asked for, and
gave MCP commands on cards between jobs or at the console (pp.37-39). The finished
output tape went to a small IBM 1401, which did the printing (p.6).

    ./run_job.py $STRETCH/tutorial/day.cards

This is a shift: a comment for the log, a job that crashes, the shield, a short
job, and a deck with no TYPE card. The crash does not stop the jobs after it. The
faulty deck is refused:

    PRINTER  -    TYPE CARD ERROR            -   JOB REJECTED.

**Open:** when a very short deck is rejected, the job after it is lost here. We do
not know yet whether IBM's machine did that or ours is wrong, so `day.cards` puts
the faulty deck last.

### The maintenance engineer: is the machine well?

IBM's engineers ran diagnostic programs. Many are transcribed in `decks/`. One
floating-point load test:

    ./run_deck.py ../decks/fp_load_f200.strap FPLOAD "PC=8621"

It ends `ALL TESTS PASSED`. 8621 is where the program stops when every test is good;
a fault sends it to another stop, and the check fails.

### The system programmer: the assembler assembles itself

The 7030's assembler, STRAP II, is lost. Ours is a 7030 program rebuilt from IBM's
description of its insides. Here it runs on the emulated 7030 and assembles its own
13,589 cards, in about half a minute:

    ./with_emu.sh check_strap2_7030_disk.py SELF

## How long would it really have taken?

The emulator cannot say. The Bluespec model can, but it is slow: building it took
10 minutes on a busy Mac. It needs the Bluespec compiler (see `bsv/README.md`).
From `$STRETCH/tests`:

    ./run_program.sh ../decks/problem_2_1.strap StretchProblem21Tb \
        "DOG_rotated:32=0x6e5d4c3b2a19087f" "CYCLES<=140"

`PASS cycles = 68` is 68 clocks of 0.3 microseconds, about 20 microseconds of
7030 time.

## What you cannot do yet

- Sit at the console and type commands: the operator is still a script.
- Compile under MCP: the compiler and assembler are not yet jobs on the 7030.
- Run the shield on the timed model: that has not been tried.

`docs/lessons_learned.md` says what is left and why it matters.

## Tidy up

    cd $STRETCH/.. && git worktree remove ../stretch-emu

Git refuses if you have saved decks of your own there; move them out first.
