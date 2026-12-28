# A day at ICOT: a tutorial

You will use the Fifth Generation project's machines as its researchers did around
1992: a PSI, the logic-programming workstation on the desk, and a PIM, the
parallel machine behind it. Then two shorter parts say what people did with them, and
where the idea was going.

- [Part A: the sessions](#part-a-the-sessions)
- [Part B: what work people did with it](#part-b-what-work-people-did-with-it)
- [Part C: the natural conclusion](#part-c-the-natural-conclusion)

| # | Session | Machine | Time to run | Needs |
|---|---|---|---|---|
| 1 | [Log in; a class from ICOT's own tutorial](#session-1-log-in-and-run-icots-own-tutorial) | PSI | 2 s | - |
| 2 | [Write an ESP class, find its bug, fix it](#session-2-write-debug-and-fix-an-esp-class) | PSI | 1 s | - |
| 3 | [Write a KL1 program, find two bugs](#session-3-write-and-debug-a-kl1-program) | PIM | 5 s | `slim.pkl` |
| 4 | [13 queens on more processors; watch the load](#session-4-add-processors-and-watch-the-load) | PIM, PSI | 20 s; 22 s | `slim.pkl` |
| 5 | [Both machines at once: edit here, run there](#session-5-both-machines-at-once) | PSI + PIM | 12 s | `slim.pkl` |
| 6 | [MENDELS: draw a concurrent program and run it](#session-6-mendels-draw-a-program-and-run-it) | PSI + PIM | 11 s, after 55 s once | `PROMPT.pkl` |
| 7 | [Four research applications](#session-7-four-research-applications) | both | 1 to 12 s each | one needs `slim.pkl` |
| 8 | [Mail a colleague, print, go home](#session-8-mail-print-and-go-home) | PSI | 3 s; 3 s | - |

The times are seconds of one run on a 4-core, 15 GB Linux machine, 2026-12-27.
The output shown is real, trimmed. `python3 tools/tutorial_check.py` runs the
sessions again and says whether each still gives it.

## What is ICOT's and what is ours

| piece | whose |
|---|---|
| PIMOS 3.6, its shell, Listener, tracer and KL1 compiler | ICOT's object code, unchanged |
| the research applications | ICOT's code, from ICOT Free Software; where some of it is lost, that session says so |
| ParaGraph, the profiler's display | ICOT's object code |
| SIMPOS: the windows, Pmacs, the Librarian, the debugger, mail, the printer | **our stand-ins**. SIMPOS is lost. They are rebuilt from manuals, papers and the calls the surviving programs make |
| the ESP compiler, and both processors | **ours**: emulators in Rust. They are not cycle-accurate |
| `squares`, the small program of sessions 2 and 3 | ours |
| the person at the keyboard | in most commands below, a script of ours |

So session 3 shows how PIMOS behaved. Session 2 shows how the manuals say SIMPOS
behaved.

## Set up, once

You need Python 3.12 or later and Rust. From the repository's top folder:

    cd pim
    cargo build --release --manifest-path ref/native/Cargo.toml
    cargo build --release --manifest-path ref/psinative/Cargo.toml
    export PSI_ENGINE=native

Sessions 3, 4, 5 and part of 7 need `slim.pkl`, PIMOS ready to boot (18 MB):
[`MULTICORE.md`](../MULTICORE.md) "Quick path" gives the download and its checksum.
Then

    export M5_CACHE=~/pim-checkpoints/slim.pkl

`PSI_ENGINE=native` picks the fast PSI. Without it everything gives the same answers on
the Python model, more slowly: session 2 takes 5 s and not 1. PIMOS has a Python
model too, but do not use it here: 13 queens took it over nine minutes
([`multicore_demo.md`](multicore_demo.md)).

## Part A: the sessions

### Session 1: log in and run ICOT's own tutorial

ICOT gave new users a tutorial, TM-134 (1985). Its section 6.5 has you type three ESP
classes, register them, and draw a curve. ESP is Prolog with classes: a method is a
clause whose name starts with a colon. This plays that session, from the login to
the shut down:

    python3 psi/tutorial.py --me

    Registering hypocycloid_drawer ...
    Registered hypocycloid_drawer.
    Compiling hypocycloid_drawer ...
    Compiled hypocycloid_drawer.

An unregistered user logs in as `me`, password `me`. Then, as TM-134 has it:

1. **Pmacs**, the editor, from the system menu. Sweep out its window with two clicks.
   Type a class; `C-x C-w` writes the file.
   ([screen](simpos/screens/tutorial_pmacs_typed_trigonometric_function.png))
2. **The Librarian**. `Catalogue` reads a class from its file into the system;
   `Compile` compiles it. ([screen](simpos/screens/tutorial_compile_hypocycloid_drawer.png))
3. **The debugger**, which is where you type goals:
   `:new(#hypocycloid_drawer,Object1).` then `:initiate(Object1,351).`
4. A window opens and asks for a ratio. Type 3 and you get a curve with three points.

![Two curves, as in TM-134's Figure 6-3](simpos/screens/tutorial_t5_moved.png)

**To do it by hand** you need SDL2 (`brew install sdl2 pkg-config`, or
`apt-get install libsdl2-dev pkg-config`):

    ref/psinative/simpos.sh

You start in the debugger. Type `:create(#process,P).` and it answers `> Success !!`.
The right button twice on the background opens the system menu.
[`psi/README.md`](../psi/README.md) "Using SIMPOS live" lists every key and button.

### Session 2: write, debug and fix an ESP class

Now a class of your own: the sum of the squares of 1 to N.
([`tutorial/squares.esp`](tutorial/squares.esp))

    class squares has
    :total(Class,0,0):- !;
    :total(Class,N,S):- M = N-1, :total(Class,M,R),
            :square(Class,N,Q), S = R+Q;
    :square(Class,X,Y):- Y = X+X;
    end.

Play the whole session, keys and mouse, and print what the windows said:

    python3 tools/tutorial_play.py docs/tutorial/session2.script

**The bug.** `:total(#squares,3,S).` should give 1+4+9 = 14. The Variable Window says
`S = 12`. Ask the debugger to trace a smaller case, and answer `step` at each stop:

    :- trace.
    :- :total(#squares,1,T).
    (1)1 CALL> :total(#squares,1,A) ? step
    (2)2 CALL> :total(#squares,0,A) ? step
    (2)2 EXIT> :total(#squares,0,0) ? step
    (3)2 CALL> :square(#squares,1,A) ? step
    (3)2 EXIT> :square(#squares,1,2) ? step
    (1)1 EXIT> :total(#squares,1,2) ? step

The fifth line says the square of 1 is 2. The class has `X+X` where it needs `X*X`.

**The fix.** Back in Pmacs, change it and save with `C-x C-s`. That makes version 2 of
the file; version 1 stays. In the Librarian, `Catalogue` it again, then `Compile`. The
first click on a window that is not selected only selects it. Ask again:

    U = 14;

![The end of session 2](simpos/screens/tutorial_squares_fixed.png)

The session catalogues the class at first and compiles it only when it works, because
the tracer sees inside a catalogued class but shows a compiled one as a single step.
The trace's form is TM-181's; the tracer is our reconstruction.

### Session 3: write and debug a KL1 program

KL1 is the PIM's language. It looks like Prolog but there is no backtracking: every goal
is a process, and a clause waits until its guard, the part before `|`, can be decided.
The same sum, as two processes: one makes the numbers while the other adds them up.
([`tutorial/squares.kl1`](tutorial/squares.kl1))

    total(N,S) :- true | numbers(1,N,L), sum(L,0,S).

    numbers(I,N,L) :- I < N | L=[I|T], J:=I+1, numbers(J,N,T).
    numbers(N,N,L) :- true  | L=[].

    sum([X|T],A,S) :- true | B:=A+X*X, sum(T,B,S).
    sum([],   A,S) :- true | S=A.

Start PIMOS on four processors with your file in its home directory:

    python3 ref/native/demo.py none --shell --n 4 --heap 8000000 --file docs/tutorial/squares.kl1

(`none` stands where a bigger checkpoint could go. `--heap` keeps four processors within
a small machine's memory.) At `Shell>>`, type the lines of
[`tutorial/session3.txt`](tutorial/session3.txt), or send them all with
`< docs/tutorial/session3.txt`. First compile, then open the Listener, where goals
are typed:

    Shell>> compile
    COMPILE> !package work
    COMPILE> squares
    Compile Succeeded : squares
    COMPILE> !exit
    Shell>> listener
    [1] default_package(work).
    [2] squares:total(4,S).
     S = 14

**Bug one: a wrong answer.** 1+4+9+16 is 30. Type `trace.`, ask for the total of 3,
and press Return at each `?`. The tracer reports each reduction: the goal, what it
bound, and the goals it left.

    @0@4096   4   squares: numbers(2,3,C)
                      C =[2|G]
                      H := 2+ 1
       6     * (1)  numbers(H,3,G)?
    @0@4096   6   squares: numbers(3,3,G)
                      G =[]?

At 3 of 3 the list ends without the 3. `L=[]` in the second clause must be `L=[N]`. The
two processes take turns in the full trace: that is the concurrency, visible. `notrace.`
stops it.

Correct your copy of the file, start again with it, and `squares:total(4,S).` gives `S = 30`.

**Bug two: a program that never answers.** `stuck/1` adds up a list whose writer never
finishes it:

    stuck(S) :- true | L=[1,2|_], sum(L,0,S).

Type `squares:stuck(U).` and nothing comes back. Press Control-C, PIMOS's attention
key, and answer `g`, which runs the garbage collector:

     ?? Interruption (999 msec): g
     *** Deadlock detected during GC.
     Goal> squares: sum(B,5,C)

`sum` waits for a list `B` that nothing else can reach, so nobody can ever wake it. The
collector found that out because it follows every reference anyway. It also says how
far the program got: 1+4 = 5.

**Work on every processor.** `@node(K)` after a goal sends it to processor K. `spread`
counts to a million on each and collects their numbers:

    squares:spread(1000000,R).
     R =[0,1,2,3]

A trap we fell into: this program first called its adder `add/3`. PIMOS's compiler
turns `B:=A+X*X` into a call of `add/3`, took ours for it, and the sum failed.

### Session 4: add processors and watch the load

This types ICOT's own 13-queens program (from KLIC 2.002) at PIMOS's shell and checks the
answer. Change `--n` and compare:

    python3 ref/native/demo.py none --n 4 --heap 10000000 --goals nq13

    nq13     drive   12.349 s  ...  answer 73712

| processors | seconds | speedup | garbage collections, in all |
|---|---|---|---|
| 1 | 37.9 | 1 | 60 |
| 2 | 21.6 | 1.8 | 59 |
| 4 | 12.4 | 3.1 | 58 |

(One run each, on 4 cores. [`multicore_demo.md`](multicore_demo.md) has a Mac's table to 16.)

Where did the rest go? ICOT's tool for that question was **ParaGraph**. The next command
runs the same program under `profile_node`, types `paragraph` at the Listener, and clicks
through its views on the PSI:

    python3 psi/paragraph.py live node 4 --shots /tmp/pg

![ParaGraph: what the four processors did over time](simpos/screens/tutorial_paragraph_4pe.png)

Computing 69% of the time, garbage collection 4%, messages near 0. The viewer and the
profiler are ICOT's. The figures are this computer's, not a PIM's. Without `slim.pkl`,
`python3 psi/paragraph.py replay node` plays a recorded run on 16 processors.

### Session 5: both machines at once

Most KL1 users never sat at a PIM. They sat at a PSI, edited there, and logged in to
PIMOS through it. This session does that: `Login PIMOS` from the system menu, the program
typed in Pmacs, compiled in PIMOS's console window, run in the Listener's window, edited,
and run again.

    python3 ref/psinative/both.py drive --n 4 --heap 8000000

    [2] sample1:sieve([1,2,3],E,O).
     E =[2]
     O =[1,3]
    [3] sample1:sieve([1,2,3],E,O).
     E =[1,3]
     O =[2]
    both drive: PASS

Between `[2]` and `[3]` the program was edited and compiled again.
([screen](simpos/screens/psinative_both_1_listener.png)) By hand, in a window:
`ref/psinative/simpos.sh --with-pimos --n 4 --heap 8000000`, then log in with `local`,
`pimos` and an empty password.

### Session 6: MENDELS, draw a program and run it

MENDELS (IFS No. 61) is a tool for designing concurrent programs. You draw a net: boxes
are methods, circles are states. MENDELS writes KL1 from it, PIMOS compiles it, and
the boxes blink on the PSI as the program runs. Its two halves are ICOT's: ESP on the PSI,
KL1 on PIMOS.

This one needs `PROMPT.pkl`, a 1.2 GB checkpoint that is not public
([`oracle_suite.md`](oracle_suite.md) "The checkpoint rebuilt" says how to make it).
Unpack it once (55 s, 0.6 GB), then run:

    python3 ref/native/export_image.py ~/pim-checkpoints/PROMPT.pkl ~/pim-checkpoints/SNAP
    python3 ref/psinative/mendels_both.py ~/pim-checkpoints/SNAP execute --png /tmp/mendels.png

    execute: 324 exchanges, identical to the tape's

Each exchange is a message between the two machines, compared with a recorded session.

![MENDELS running example1](simpos/screens/mendels_sim_run.png)

`t1` and `t2` both want the token in `s0`, and at the lower right they fire in turn. The
manual's next step is to forbid orders you do not want. You state the rule in temporal
logic, a prover on PIMOS turns it into an arbiter, and the arbiter joins the net.
[`MENDELS_STATE.md`](../psi/MENDELS_STATE.md) has that session. One link between
MENDELS's phases is ours, because the archive's did not run as it stood
([`mendels_execute_plan.md`](../psi/readme/mendels_execute_plan.md)).

### Session 7: four research applications

**EUODHILOS**, a workbench for logics (IFS No. 28). You define a logic's grammar and
rules, then prove things in it on a "sheet of thought". The session defines a small
logic, adds the rule "from A and A⊃B, conclude B", and uses it:

    python3 psi/euod.py run --png /tmp

![EUODHILOS: B derived from A and A>B](simpos/screens/euod_25_apply_rule.png)

The steps are those printed on a slide from ICOT's 1989 symposium, and so is the result. A few of
its classes are lost and are our reconstructions ([`euod.md`](../psi/readme/euod.md)).

**HELIC-II**, legal reasoning (IFS No. 54). Mary leaves her baby in the street; Bill picks him
up, has an accident and leaves him, and he freezes. Who is guilty of what? One engine
applies the Penal Code, the other argues from old cases. This plays the PSI's side of a
recorded run:

    python3 psi/helic2.py replay psi/app_tapes/helic2.json --shots /tmp/helic2

You see [the possible judgments](simpos/screens/helic2_1_models.png), [the inference tree
for one](simpos/screens/helic2_3_tree.png) and [the statute
behind it](simpos/screens/helic2_4_statute.png). The archive is damaged. What it lost was rebuilt
with its own command files, and we get 13 trees where the paper prints 12, for a slightly
different case ([`helic2.md`](../psi/readme/helic2.md)).

**MGTP/N**, the theorem prover (IFS). It proves a theorem of propositional logic by
refutation: `unsat` means the theorem holds. It needs six processors, one the master:

    python3 ref/native/demo.py none --n 6 --heap 8000000 --goals mgtp

    mgtp     drive    0.623 s  ...  answer unsat

**GOG**, which plays Go (IFS No. 53). This plays the PSI's side of a recorded short game on
four processors: two moves, both players pass, and it counts the score.

    python3 psi/gog_kl1.py replay psi/gog_kl1_tapes/score.json --shots /tmp/gog

![GOG: white is 5.5 ahead](simpos/screens/gog_kl1_6_score.png)

[`ifs_apps.md`](ifs_apps.md) and the "Current state" list of
[`psi/README.md`](../psi/README.md) cover the rest: circuit design from past cases,
protein alignment, databases, Japanese text analysis.

### Session 8: mail, print and go home

Write to a colleague on another PSI. Two simulated PSIs talk over this computer's network:

    python3 psi/tcpip_demos.py mail --png /tmp

    New mail from hiroyuki@icpsi123
    1  hiroyuki@icpsi123  the demo
    Can we show talk

Print the logic you defined in session 7. Each page is written as a picture:

    SIMPOS_PRINTER=/tmp python3 psi/euod.py run --route print

[A printed page](simpos/screens/printer_3_euod_syntax.png). No code of SIMPOS's mail or
printer survives, so these are ours throughout. Then `shut down` on the system menu, as at the end of
session 1.

### Keeping this page true

    python3 tools/tutorial_check.py            # every session that has its checkpoint
    python3 tools/tutorial_check.py --quick    # those that need none

It runs the commands above, looks for the output quoted here, compares the final screens
with the pictures dot for dot, and fails if this page and its list of commands
differ. The quick form is part of `tools/quick_checks.sh`.

---

## Part B: what work people did with it

This part is history. "FGCS'92" and "FGCS'94" are the conference proceedings, with
printed page numbers. We hold both.

### How many machines, and whose

- **PSI.** "Some 500 PSIs, including modified versions" were made and used in the project
  (Fuchi, FGCS'92 p.6). They were personal machines: about 100 of the first model (Uchida,
  p.36), then about 300 PSI-II "distributed to the researchers" (p.38).
- **Multi-PSI.** From 1988 "more than 15 systems", of 16 to 64 processors, ran at ICOT and at the
  companies (Taki, FGCS'92 p.52).
- **PIM.** Five models. The largest were PIM/p, 512 processors, and PIM/m, 256 (ICOT's
  "What is FGCS Technologies" page, held in `nonlocal/lit/web`).
- **People.** In fiscal 1991 ICOT had 90 researchers and its contractors 500
  (Uchida, FGCS'94 p.2). They came from computer makers on loan and went back after some years
  (p.2).
- **Abroad.** ICOT's own list has PSIs at Argonne, NIH, Lawrence Berkeley, SICS in Sweden, the
  Australian National University and the University of Oregon, between 1990 and the
  mid-1990s ([`icot_software_survey.md`](icot_software_survey.md), "Overseas sites").

### How work moved between PSI and PIM

ICOT changed its working environment once per stage: Prolog on a DEC machine, then ESP on PSI and
SIMPOS, then KL1 on Multi-PSI or PIM with PIMOS (Kurozumi, FGCS'92 p.11). In the last stage the PSIs
stayed on the desks as "a workbench and remote terminals to parallel machines"
(p.15). A single PSI could also pretend to be a Multi-PSI, so a program could be debugged at the
desk first (p.11). That is why so many applications come in two halves, as MENDELS does: windows in
ESP, computing in KL1. The database Kappa kept its PSI programming interface on the PIM for
the same reason (FGCS'92 p.250).

### What they worked on

| Field | Systems | What was reported | Try it here |
|---|---|---|---|
| Theorem proving | MGTP | "more than one-hundred-fold speedup" on 128 processors of PIM/m (FGCS'92 p.132); later 220 times on 256 (ICOT's page above). With the ANU it settled some open problems on quasi-groups (FGCS'94 pp.4, 7) | session 7 |
| Molecular biology | MASCOT and other protein alignment | 128 processors "about 64 times faster" than one (FGCS'92 p.171); joint work with NIH and Berkeley (FGCS'94 p.7) | `alignsa`, `multialign` |
| Law | HELIC-II | judgments from statutes and old cases (FGCS'92 p.1115). Uchida called it "the most appropriate program for general evaluation" of the technology (FGCS'94 p.5) | session 7 |
| Chip design | logic simulation, routing, placement | simulation 48 times faster on 64 processors (p.169); routing 24 times (p.242) (FGCS'92) | `celplace`, `lsirout` |
| Japanese language | LTB, a toolbox; DUALS, which understood a discourse | from the first stage on (FGCS'92 p.14) | `disc`, `utter` |
| Knowledge bases | Kappa, Quixote | Kappa-II: 180,000 lines of ESP, widely released, used mainly for genetic data (FGCS'92 p.110) | `kappa2`, `quixote` |
| Games | GOG | ICOT's verdict was frank: more power "can not always increase its intelligence" (FGCS'92 p.47) | session 7 |
| Parallel programming itself | PIMOS, ParaGraph, MENDELS | write the logic first, then add the placement pragmas as a second step (FGCS'92 p.47) | sessions 3, 4, 6 |

The names in the last column are programs in this repository; `psi/readme/` and
[`ifs_apps.md`](ifs_apps.md) say how to run each and how far it gets. The speedups are what ICOT
printed. We have not reproduced them.

**Not established here:** how many hours anyone used a PIM, how many people outside the project
used a PSI for daily work, and how many machines each maker had. We found no source.

---

## Part C: the natural conclusion

### How it ended (history)

- **1992.** At the FGCS'92 conference in June a two-year follow-on was announced (FGCS'94 p.2).
  A committee of the ministry judged the results academically strong but "so far away
  from the market's needs that computer companies could not commercialize them in a few years"
  (p.5).
- **1993.** The main project ended in March. Its budget had been 7.2 billion yen in fiscal 1991. The
  follow-on had 1.3 billion a year; the 90 researchers at ICOT became 40, and the contractors'
  500 became 50 (FGCS'94 Table 1, p.2).
- **The software was given away** as ICOT Free Software. But it was in KL1 and ran "only on
  PIMs. This is obviously an obstacle to the dissemination" (p.2). So the follow-on's main task
  was **KLIC**, which compiles KL1 to C on Unix.
- **1995.** ICOT closed in March. The PIMs were to go to universities (FGCS'94 p.8). The
  software went to JIPDEC that July ([`icot_software_survey.md`](icot_software_survey.md),
  "Custody of the masters").
- **On Unix.** The PSI went there too: PSI-III was a commercial product built from PIM/m's processor,
  "by using UNIX" (FGCS'92 p.12). A separate Common ESP for Unix was started by AIR (p.11). We
  found no port of PIMOS itself to Unix; KLIC's library took over its functions (FGCS'94 p.3).

**Why the special hardware lost.** ICOT measured it. One PIM/m processor ran at 615 thousand
inferences a second (FGCS'92 p.425). By late 1993 KLIC gave 2 million on a Sun
workstation and 3.7 million on a DEC Alpha (FGCS'94 p.3). ICOT's own evaluation found KLIC on a
Sun server "two to five times faster" than PIM/m or PIM/p at computing, and about a hundred times slower at
communicating (FGCS'94 p.88). KLIC's authors dropped the PIM's hardware-assisted
incremental garbage collection as not worth its cost (FGCS'94 p.13).

Lisp machines had met the same thing some years earlier, when ordinary workstations became the cheaper way
to run Lisp, and the money for AI shrank around the same time. (General background from secondary
sources, for example [MIT's case study of Symbolics](https://ocw.mit.edu/courses/6-933j-the-structure-of-engineering-revolutions-fall-2001/30eb0d06f5903c7a4256d397a92f6628_Symbolics.pdf);
we did not check it against primary ones.)

### Where it was going (our analysis)

Everything from here on is our opinion, with what we measured.

**1. The language outlives the machine.** ICOT predicted that by 2000 a cabinet beside the desk
would hold about 100 processors (Kurozumi, FGCS'92 p.18). The processors came, later, on one chip, and not
for logic programming. KL1's bet was that a program should say what depends on
what, and placement should be a note added afterwards. That bet fits today's machines. The
evidence is session 4: PIMOS's 1993 object code and an ICOT-era program run on
four ordinary cores 3.1 times as fast as on one. The program needed two small edits to
compile under PIMOS, and PIMOS none.

It is not evidence that KL1 is fast. We emulate the PIM's instructions. KLIC compiled the same program and
finished in 0.6 s on one core of a Mac, where our emulator took 18 to 38 s
([`multicore_demo.md`](multicore_demo.md)). A real revival would start from KLIC, as ICOT did.

**2. SIMPOS was heading for the integrated environment.** Session 2 has an editor, a
class library, a tracer and an inspector that share one object system, and session 5 adds a
parallel machine behind the same windows. Smalltalk and Lisp machines had the same idea, and
development environments later took it up. We claim a resemblance, not an influence: we know of no
evidence that later tools drew on SIMPOS. What was peculiar to it, one logic language from the operating system up
to the applications, was tied to the PSI and went with it.

**3. The applications were ahead of their data.** HELIC-II argues from precedents, cbcdss designs from past
circuits, GOG plays from books of openings. Their knowledge was typed in by hand, and ICOT
said as much of GOG: textbook knowledge could not simply be transcribed into rules (FGCS'92 p.47).
Later systems learned it from data. What they often lack is what HELIC-II shows on its screen: the
tree of reasons.

### What you can now test

| ICOT's claim | What we measured, 2026-12-27 | What it means |
|---|---|---|
| Speedup nearly proportional to processors (FGCS'94 p.1) | 13 queens: 1.8 on 2, 3.1 on 4 | On 4 cores ParaGraph shows 69% computing. We did not separate the emulator's own losses from the program's |
| Load can be balanced by placing goals | The busiest processor's share of the reductions allows at best 3.9 on 4, 14.4 on 16 and 26.8 on 32 | The balance is good but worsens. The program makes 132 placed goals, so 256 processors could never all be busy |
| Large machines need large problems: pentomino's speedup on 128 processors was 105 for the bigger box, and lower for the small one (FGCS'92 pp.433-434) | We have a rebuilt pentomino that runs, but no speedup curve ([`fgcs92_benchmarks.md`](fgcs92_benchmarks.md)) | Agrees with the row above, not tested |
| Letting each processor collect its own garbage works well (FGCS'94 p.12) | 4 processors: 4% of the time. With a heap five times smaller there were 7 times as many collections, and the run took about 10% longer | True for this program, which keeps little data alive |

The balance figures count work, not time, so they do not depend on how many cores the host
has. The 16- and 32-processor runs used 4 cores and say nothing about speed. A 64-processor run
ran out of memory (15 GB). Nothing here is a PIM's timing: the emulator has no model of the PIM's
network or clock. For that you need the microcode-level models in `ref/pu` and `bsv/`, which boot PIMOS but do
not yet run programs.

To repeat them, add `--json OUT.json` to session 4's command. `reductions` and `collections`
in the file are per processor. The 16 and 32 runs used `--heap 5000000`; the garbage
collection row used `--heap 4000000` and `--heap 20000000`, two runs each.

### So where would it have ended up?

Our answer: about where the follow-on project was already pointing. The special processors go, because
ordinary ones overtake them every few years. The language stays, compiled to C, with
placement as an annotation. The workstation becomes a set of windows on someone else's operating
system. The applications stay interesting for their explanations, not their speed. What the project did
not get was users: KLIC arrived in November 1993, months after the big team had gone home.
