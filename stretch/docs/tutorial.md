# Using the Stretch: a tutorial

You will program an IBM 7030 as its users did in the early 1960s: write card decks,
let IBM's own operating system (MCP) run them, and read the printed listing.

1. Hello world in FORTRAN
2. How the compiler turns it into machine code
3. Hello world in assembly language
4. How the assembler turns it into machine code
5. A real problem: how many neutrons get through a radiation shield
6. How people worked: programmer, analyst, operator, engineer, system programmer

You need a Mac or Linux machine with git, Python 3 and Rust. No knowledge of the
7030 is assumed. The output shown is real, from 2026-12-25.
`sh $STRETCH/tutorial/check_tutorial.sh` runs every lesson and says whether it still works
(under a minute).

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

## Lesson 1: hello world in FORTRAN

### Write it

Make a folder for your own work, `mkdir -p ~/stretch-work`, and type this into
`~/stretch-work/hello.cards`. Each line is one punched card, so columns matter:
statement numbers go in columns 1-5 and statements start in column 7 (six spaces).
On the `T` card, `SUBTYPE` starts in column 10.

    B JOB,HELLOF
    B TYPE,COMPILGO,FORTRAN
    T        SUBTYPE,FORTRAN
          PRINT 10
       10 FORMAT (12H HELLO WORLD)
          RETURN
          END

(A finished copy is `$STRETCH/tutorial/hello_fortran.cards`. In this file everything is
indented four extra spaces; leave those off.)

| card | what it says |
|---|---|
| `B JOB,HELLOF` | to MCP: a new job, called HELLOF |
| `B TYPE,COMPILGO,FORTRAN` | to MCP: compile it with FORTRAN, then run it |
| `T SUBTYPE,FORTRAN` | to the compiler: FORTRAN cards follow |
| `PRINT 10` | print a line laid out by statement 10 |
| `10 FORMAT (12H HELLO WORLD)` | the next 12 characters after the H, exactly as they stand |
| `RETURN` | the program is finished; go back to MCP |
| `END` | no more cards in this program |

You count the characters yourself: a blank, `HELLO`, a blank and `WORLD` make 12.

### Run it

    ./run_job.py ~/stretch-work/hello.cards

The first run also starts MCP from its system tape. Look for these lines:

    CONSOLE  HELLOF     00:00:02
    PRINTER  1       JOB,HELLOF
    PRINTER  - TIME  00/00/02,  DATE 00/00/00,    VERSION    03/15/63
    PRINTER  -HELLO WORLD

`CONSOLE` is what MCP types to the operator. `PRINTER` is the listing you would
collect. Lines marked `OPERATOR (ours)` are our script doing a person's job. A job called
`LASTCARD` is rejected at the end of FORTRAN runs. That is not your mistake: the script
adds that card to mark the end of your data.

### Break it, then change it

1. **Take out the blank:** `(11HHELLO WORLD)`. The listing now shows `HELLO WORLD` with
   no `-` before it. The first character of every line is not printed: it tells the
   printer how far to space, and yours was the H. On paper you would read `ELLO WORLD`.
2. **Misspell `PRINT` as `PRNT`.** The job never starts:
   `card 1: not a statement of C22-6751: 'PRNT10'`. (C22-6751 is IBM's FORTRAN manual.)
3. **Print it five times**, numbered. Replace the `PRINT` and `FORMAT` cards:

          DO 20 I=1,5
       20 PRINT 10,I
       10 FORMAT (12H HELLO WORLD,I3)

   `DO 20 I=1,5` repeats everything down to statement 20; `I3` prints a whole number
   three characters wide.

## Lesson 2: what the compiler did

IBM's FORTRAN did not turn your cards straight into machine code. It rewrote them in
phases until they were assembly language, then handed them to the assembler, STRAP II
(C22-6729, Figure 1, p.7). Ours has the same phases, and you can watch them:

    python3 $STRETCH/tutorial/show.py ~/stretch-work/hello.cards

IBM's phase names are real. What each phase writes is our own design, because IBM's
compiler is lost. For the original seven cards, follow the `PRINT`:

| step | what your `PRINT 10` has become |
|---|---|
| your card | `PRINT 10` |
| Phase 3, syntax | `(STMT 4 0 (PRINT (SYS) (FMT 10) ()))`: which statement it is, and its parts |
| Phase 2-1, data glean | the same; with variables, their types and storage are settled here |
| Phase 2-2, expansion | two calls: `(CAL L IOWS ...)` starts a line, `(CAL L IOWE ...)` ends it |
| Phase 2-3, indexing | the calls again, with every operand given an address |
| Phase 1 | assembly language, below |

    !       PRINT 10
            CNOP
            LVI, $15, $+1.0
            B, IOWS0TV
            VF, FM00010
            VF, 0

`LVI` puts an address in index register 15, so the routine knows where to return. `B`
branches to it. The `VF` cards are its arguments; `FM00010` is your FORMAT.

Then the assembler lists the result. The columns are line, location, machine code, name
and statement, with locations and code in octal:

    31- 000037.00    000040.37 01                           LVI, $15, $+1.0
    32- 000037.40    000002.10 00                           B, IOWS0TV

Most of the rest is housekeeping: saving the sixteen index registers and calling the
library's start and stop routines.

**Then it is loaded.** The assembler punches binary cards that do not yet know where they
will sit in storage or where `IOWS` is. The loader, BSS, brings in the library routines,
places everything and prints the map you saw in your listing:

    PRINTER  -*MAIN*      000041      000026.0    000050      NO
    PRINTER  -IOWS        000123      000607.0    003603      YES

Your program went to 000041, starts 26 words in and is 50 words long, all in octal. Check
that against the listing: `ENTRY00` is at 000026.00 and the last line is 000050.00. `YES`
marks a library routine.

## Lesson 3: hello world in assembly language

### Write it

In assembly you ask MCP to print, and you lay out the line yourself. Type this into
`~/stretch-work/hello.strap`. Names start in column 1 and statements in column 9.

            SLC,(8)200000.0
    START   B,$MCP
            ,$SPR
            ,LINE
            ,1.0
            B,$MCP
            ,$EOJ
            CNOP
    LINE    (A*)DD(BU,64,8),-HELLO W*
            (A*)DD(BU,64,8),ORLD    *

then **fifteen** copies of this card, with eight blanks before the last `*`:

            (A*)DD(BU,64,8),        *

and last:

            END,START

(Or copy `$STRETCH/tutorial/hello_asm.strap`.)

| card | what it says |
|---|---|
| `SLC,(8)200000.0` | put what follows at address 200000; `(8)` means octal |
| `B,$MCP` | branch to MCP: this is how a program asks for a service |
| `,$SPR` | the service: System Print |
| `,LINE` | where the text is |
| `,1.0` | how many lines |
| `B,$MCP` then `,$EOJ` | the service: End Of Job |
| `CNOP` | move on to a whole word, because text must start at one |
| `(A*)DD(BU,64,8),...*` | data: up to the `*`, eight characters of eight bits, one 64-bit word |
| `END,START` | no more cards; begin at `START` |

A printed line is always 17 words, 136 characters, which is why you need the blanks
(C22-6678-1 p.20). The leading `-` means single space; `J` would double space and `1`
would start a new page.

### Run it

    ./run_job.py --job HELLO ~/stretch-work/hello.strap

    PRINTER  -HELLO WORLD

You wrote no JOB or TYPE card: `--job` adds the first, and the assembler punches the
second.

### Break it, then change it

1. **Leave out the fifteen blank cards.** MCP finds that the line runs past the end of
   your program, ends the job and prints a dump:
   `JOB TERMINATED - ERROR IN OUTPUT CALLING SEQUENCE`.
2. **Print it five times**, with a loop. Change the start to:

            SLC,(8)200000.0
    START   LCI,$1,5
    AGAIN   B,$MCP
            ,$SPR
            ,LINE
            ,1.0
            CB,$1,AGAIN

   and leave the rest. `LCI` loads 5 into the count of index register 1. `CB`, Count and
   Branch, takes one off and goes back to `AGAIN` until it reaches zero.

## Lesson 4: what the assembler did

    python3 $STRETCH/tutorial/show.py ~/stretch-work/hello.strap

     2- 200000.00    000040.10 00                  START    B,$MCP
     3- 200000.40    000103.40 80                           ,$SPR
     4- 200001.00    200003.00 80                           ,LINE
     5- 200001.40    000001.00 80                           ,1.0
     ...
     9- 200003.00                                  LINE     (A*)DD(BU,64,8),-HELLO W*

An assembler makes one instruction from each statement, so there are no phases to watch.
It does read the program twice:

1. **First it finds where everything goes.** `SLC` starts it at 200000. These
   instructions are half a word each, so the locations go 200000.00, 200000.40, 200001.00.
   When it reaches `LINE` it notes 200003.00.
2. **Then it writes the machine code.** On line 4, `,LINE` has become `200003.00`: the
   name is now an address. `$MCP` is address 40, `$SPR` is service 103.4. The last
   digits, `10 00`, are the operation, a branch.

`LINE` is used on line 4 but defined on line 9. That is why it takes two passes.

**See a mistake caught.** Change `,LINE` to `,LINNE` and run `show.py` again.
The line above that card now says `UNDEF`, and the listing ends with

    LINNE  200024.00
    SYMBOLS DEFINED BUT NOT USED
    LINE  200003.00

Nothing defines `LINNE`, so the assembler gave it the first word after your program, as
IBM's did (C28-6129, on the UNDEF flag). Run the job and MCP stops it, because there is no
line of text there. IBM's assembler marked such a job to be rejected before it ran; our
job runner does not do that yet.

**See your code in the machine.** Run the version without the blank cards and look at the
last lines of the dump:

    PRINTER  -200000  000040.10 00    000103.40 80    200003.00 80    000001.00 80

That is storage at 200000: lines 2 to 5 of your listing, word for word.

### The two side by side

| | FORTRAN | assembly |
|---|---|---|
| you wrote | 4 statements and 3 control cards | 26 cards |
| steps to machine code | five compiler steps, then the assembler | the assembler |
| who lays out the line | the library's `IOWS` | you |
| who prints it | MCP's `$SPR` | MCP's `$SPR` |
| how it is loaded | BSS adds library routines, then MCP's loader | MCP's loader |

On a real 7030 the compiler and assembler ran there too, as programs under MCP. Here they
run on your computer, and `run_job.py` hands MCP the finished binary cards. The rebuilt
assembler can also run on the emulated 7030; see "The system programmer" below.

## Lesson 5: something interesting, neutrons through a wall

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

(The rejected `LASTCARD` job at the end is our script's, as before.)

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

## Lesson 6: how people really worked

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
