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

`none` stands in for the path of `LINK.pkl`. That file is read only
when `slim.pkl` is missing, so the quick path never needs it.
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

    # About 20 s and 16 GB: make slim.pkl from LINK.pkl (once).
    # LINK.pkl may be deleted after this.
    M5_CACHE=~/pim-checkpoints/slim.pkl \
      python3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --shell --n 1 < /dev/null

## Starting PIMOS on N PEs

    export M5_CACHE=~/pim-checkpoints/slim.pkl
    python3 ref/native/demo.py none --shell --n 16

This is the same command for both setups: the quick path's downloaded
`slim.pkl`, or the one the setup made. `none` stands in for the path of
`LINK.pkl`, which is read only when `slim.pkl` is missing. PyPy 3
(`pypy3` in place of `python3`) is optional.

With less than 16 GB, add `--heap 10000000` (heap cells for each PE;
the default is 25,165,824). On a 15 GB Linux machine with no swap, the
scripted demo (`demo.py none --n 16`, no `--shell`) was killed for lack of
memory at 14 queens with the default, and passed all 26 steps with
`--heap 10000000` (2026-12-27). A program that needs more live data than
that on one PE stops with `heap full`.

`--n` sets the number of PEs; each PE is one OS thread. PIMOS prints
its greeting and `Shell>>` after a few seconds: 2-3 s on 4 threads and
about 7 s on 16 (2026-12-23, load average 90). Of that, the boot from
the checkpoint to the prompt takes about 0.4 s; the rest is Python
starting and `slim.pkl` loading. From then on, every line you type goes to PIMOS, and PIMOS's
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
goal. The count varies a little from run to run (153117246 on 1 PE and
153186902 on 4 PEs in one check on 2026-12-26); the answer is the same. The compiler prints more lines than are shown here, including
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

    python3 ref/native/demo.py none --shell --n 16 --file hello.kl1

Then compile it as above (`compile`, `!package work`, `hello`, `!exit`),
and call it from the Listener after `default_package(work).`. Tested
with a three-line module, `hello:main(X).`, which printed `X = 42`.

## What you can do at `Shell>>`

This section says what happens when you go off the 13-queens path. Each
behaviour was tried on 2026-12-23 with the released `slim.pkl`
(commit c05ec9cb), mostly on 4 PE threads, at load average 75-95.
Labels: **OBSERVED** (the session that showed it), **HELD** (ICOT's own
source or manual says so), **OURS** (our console stand-in or emulator).
Each session named below is in
[`docs/shell_probe_2026-12-23/`](docs/shell_probe_2026-12-23/) as
`script_NAME.txt` (the lines typed), `out_NAME.txt` and `err_NAME.txt`;
`run.sh NAME N` there runs one again, and `runs_index.txt` says which
version of `where.kl1` each used. The manuals cited (e-shell.tex and the
rest) are `Eman/` in `docs/nonlocal/pimosman.tar.Z`; ICOT's source is
`pimos/src/` in `docs/nonlocal/pimos.tar.Z`.

### Read this first: a stopped run and a dead console

Two things can end your session early.

- **The run stops.** The emulator meets something it does not model.
  It prints `stop: raised [...]` on stderr, then
  `[the run stopped; quitting]`, and `demo.py` exits. Start again.
  The things that do this are marked "stops the run" below.
- **The console goes dead.** PIMOS is waiting, and no message comes,
  or a goal runs on and never ends. The prompt does not come back.
  Press Control-C: it is PIMOS's attention key (HELD, e-shell.tex:316-318,
  e-listener.tex:658-690), and since 2026-12-23 it reaches PIMOS (see
  "Long runs and Control-C"). At the Listener it asks
  ` ?? Interruption (N msec): `, and `a` then Return aborts the goal;
  at the shell it stops the job. Control-C twice within 1.5 s ends the
  session (OURS), as do Ctrl-D and `quit` at the prompt. With `--det`
  there is no attention key, and Control-C ends the session.
  The cases that are still dead even so are marked below.

**The system console.** Since 2026-12-23 (rows 13-14) the session also
prints what PIMOS writes on its system console (`display_console`), as
`PE00 console> ...` lines on stdout, before the prompt they came with:
at every start `PIMOS V 3.600 20-May-93`, `LOCAL  LOGIN SERVICE STARTS
***`, `CANNOT MAKE A TCPIP LOGIN SERVICE!!` (HELD, always written,
never shown before); `EXCEPTION WAS OCCURRED in PIMOS` when PIMOS's own
code fails (`bios.kl1`:157-165); the shutdown lines. OURS, the form:
an integer as the manual's `(  INTo) 00 XXXXXXXX` (e-sysman.tex:141),
an atom made at link time as `atom #N`, a vector as `vector`.

A session is cheap. With `slim.pkl` it reaches `Shell>>` in 2-3 s on
4 threads, and in about 7 s on 16 (OBSERVED empty1, empty16).
There is no way to save a session, so keep your typed lines in a file
and feed it: `python3 ref/native/demo.py none --shell --n 4 < lines.txt`.

### Shell commands

Shell commands are KL1 goals, not Unix words. Arguments go in
parentheses, and strings in double quotes: `echo("hi")`, not `echo hi`.
`cat nq13_s0.kl1` gives `*** Syntax Error ***` (OBSERVED basic1).
A name that is not a command or a loaded module gives
`Module not found !! ( name:go )` and `Job N was aborted .`, and you
stay at `Shell>>` (OBSERVED basic1: `?`). Variables are
refused on the command line (HELD, e-shell.tex:578-579).

The built-in commands are in e-shell.tex. The utilities, one module
each, are in e-shutil.tex and `pimos/src/shell/utils/*.kl1`.

| Command | What it does (manual) | What happened here |
|---|---|---|
| `help` | lists the built-in commands (e-shell.tex:339-341) | works; prints the list (basic1) |
| `status` | lists this shell's jobs (e-shell.tex:297-309) | works; empty with no job; after `cn &` it printed `1 --> running cn` (sh_21) |
| `stop`, `fore`, `back`, `kill N` | job control (e-shell.tex:268-290) | work on a job started with `&` or stopped by Control-C (rows2-3-7-8 back, see "Long runs"); accepted, nothing printed with no job (sh_27, sh_13) |
| `set hl=20`, `history` | the history; its length is 0 by default (e-shell.tex:355-370) | works (shell3) |
| `!!`, `!str`, `!N` | put an old line back on the input line (e-shell.tex:374-397) | works (since 2026-12-23; sessions in `docs/shell_probe_2026-12-23_rows5-6/`). The line comes back as typed but not yet entered: press Return (an empty line) to run it, or type more and it is added at the end (sh_14a, sh_32a, sh_33a; `!!` then ` &` ran `cn &`). A line typed after `!cn` is appended to it: `!cn` then `cn` gives `cncn` (sh_32). Set `hl` first: its default is 0, and then `!!` puts back an empty line (sh_14). OURS: the window's `ungetb` puts the string in front of the next line typed (`ref/pimm/fep.py` UNGETB) |
| `get`, `set Key = Value` | shell variables (e-shell.tex:335-337, 399-470) | works; `get` prints 12 values, e.g. `node 0`, `rscinc infinite`, `pd 20` (shell1a) |
| `unset Key` | listed by `help` | `Sorry !! : unset is future spec.` (sh_31): PIMOS 3.6 does not have it (HELD, its own message) |
| `set prompt = "..."` | the prompt | works (shell3) |
| `alias q = "cn"`, `alias`, `unalias q` | aliases (e-shell.tex:471-498) | works (shell3) |
| `do ["cn", "pwd"]` | runs the lines in order (e-shell.tex:500-513) | works (shell3) |
| `setenv K = V`, `getenv`, `getenv K`, `unsetenv K` | environment variables (e-shell.tex:864-880) | works; home and directory are `>sys>user>pmpsi`, package `pimos`; `unsetenv k` prints `Environment variable removed k .` (shell1a, shell3, sh_31) |
| `pwd` | the current directory (e-shell.tex:452-454) | works: `>sys>user>pmpsi` (basic1) |
| `cd D`, `pushd D`, `popd`, `dirs` | the current directory (e-shell.tex:410-452) | works for any directory that exists: `cd ">sys"`, `pushd ">sys>user"`, `cd ".."`, a directory you made (sh_25, sh_26, files1). A directory that does not exist gives `Unable to change directory` |
| `take F` | runs the shell lines in file F, or F.com (e-shell.tex:905-930; command at 911) | works on a file given with `--file`: `take cmds` ran `cmds.com`; `set echo = on` echoes its lines (take). `take "shell.com"` with no such file: `Unable to open take-file` (sh_4) |
| `last_error`, `inspect` | show the last error again; inspect it (e-shell.tex:790-797) | works after an error: `inspect` shows `exception(3,reduction_failure,{...})>`; `exit` leaves it (take). With no error, `last_error` prints nothing (sh_5) |
| `shell`, `sh` | a child shell (e-shell.tex:343-353) | a new `Shell>>` in the same console (sh_9, sh_10) |
| `set node = K` | run later jobs on node K (e-shell.tex:838-846) | works (since 2026-12-23, rows2-7 setnode1, node_compile): `cn` prints `Current node   = 1`, and the compiler, `work::where:show` and later jobs run on node 1; `set node = 0` brings them back. Before, the next job left the console dead (setnode1, shell3); see "Parallelism" |
| `shutdown` | ends PIMOS (e-shutil.tex:106, e-sysman.tex:120-149) | works: asks `Really(yes/no)?` (`no` goes back to `Shell>>`, anything else asks again); `yes` writes `Shutdown started`, `User Server End`, `Statistics in PIMOS:` and two integers, `PIMOS END********` on the system console (`PE00 console>` lines), and the session ends by itself with exit status 0 when the FEP gets PIMOS's last packet, `{-1, 80}` (HELD, `bios/fep_module/scsi_fep.kl1`:232-235). The manual shows `login Server End` where the held 3.6 writes `User Server End` (`usersvman.kl1`:195). Guarded by `shell_check.py` case `shutdown` (`docs/shell_probe_2026-12-23_rows13-14/`) |
| `cn` | this node and the node count (`utils/cn.kl1`) | works: `Current node = 0`, `Number of node = N` (basic1) |
| `gc`, `seqgc` | garbage collection on every node (e-shutil.tex:23-38) | works, prints nothing (shell2) |
| `rs`, `ts`, `rsall`, `tsall` | the resource tree and the task tree (e-shutil.tex:53-100) | works; each ends with `OK?`, so type an empty line after it (shell2) |
| `who` | who is logged in (e-shutil.tex:117) | works: `pimos:  0  24-Dec-2026  01:57:27  0  0  pmpsi  local` (the login's day and time, on the wall clock since 2026-12-24: rows11-44 clock; before it, `20-May-1993 00:00:30`, sh_11) |
| `ls`, `ls("pattern")` | files in the directory (e-shutil.tex:274-280) | works: `ls` lists the home directory (basic1); `ls("*.kl1")`, `ls("nq*")`, `ls("*.*.*")` (every version) list what matches; a directory is listed with `>` after it; a directory named in the pattern is listed with its files (shell1_lswild, files1). `*` is any run of characters (OURS, `ref/pimm/fep_fs.py`) |
| `cat <= file("F")` | copies its input to its output (e-shutil.tex:152) | works on a home file (shell1a) |
| `cat => file("F")` | the same, into a file | works: type the lines, then an empty line to end (sh_3, files1). Each write makes a new version, `F.1`, `F.2`, ...; `cat <= file("F")` reads the newest, `file("F.1")` an older one; `cat <= file("A") => file("B")` copies (files1). See "Your files" below |
| `echo(X)` | prints X (e-shutil.tex:241) | works: `"hello world"`, `[a,b,c]` (shell1a) |
| `lc`, `tee`, `grep(P)` | count lines; copy; select lines (e-shutil.tex:156, 249-268) | work in pipes: `echo("a b c") \| lc` gives `$$$ Line = 1 $$$`; `echo("a b c") \| tee` prints it twice; `grep("main") <= file("nq13_s0.kl1")` prints the lines (shell1a, shell2, sh_22) |
| `grep(":-") <= file("F") \| lc` | the primer's pipe (`<=` with no `=>`) | prints no count, and the system console shows `EXCEPTION WAS OCCURRED in PIMOS : error code:` (`bios.kl1`:157-165): **HELD behaviour of PIMOS 3.6**, not an emulator fault. For this job the stdio handler answers `out` (`kernel/stdio/stdhdl.kl1`:299-305), and `invoke_std_handler` has no clause for `{in, out, _}` (`kernel/stdio/std.kl1`:281-296): a reduction failure in PIMOS's own code (`ref/pimm/r7p_pipe.py`, `lockstep_shell.py`:387-396). Control-C gives the console back with the job `stopped`; `kill N` ends it. Add `=> window("out")` and it counts (`$$$ Line = 22 $$$` for where.kl1). Guarded by `shell_check.py` case `pipe` (`docs/shell_probe_2026-12-23_rows13-14/`) |
| `mkdir("D")`, `rmdir("D")` | make or remove a directory (`utils/mkdir.kl1`, `rmdir.kl1`) | work: `mkdir` twice gives `mkdir: ...: File exists`; `rmdir` of a directory with files in it gives `Directory not empty` (sh_1, files1, files2). `rmdir("pmpsi")` in the home: `No such directory` (sh_2) |
| `usage`, `usage(M)` | a module's usage text (e-shutil.tex:168-200) | works for `usage`, `echo`, `ls`, `xref`; `usage(cn)`: `Usage not found!!` (shell2, sh_15) |
| `xref` | cross reference (`utils/xref.kl1`) | prints its usage (sh_7) |
| `varchk` | checks a source file's variables (e-shutil.tex:312-370) | works: `varchk`, `where`, `!exit` checked `where.kl1` (varchk) |
| `exception`, `exception(N)` | ICOT's exception test menu (`utils/exception.kl1`) | 9, 10 and 11 are reported (see "Errors"); 5 (zero division) is reported and the job aborted (since 2026-12-23, rows3-4 exc5); 13 (merger deadlock) is not reported, and the console waits until you press Control-C, which lists the job `stopped` (rows3-4 exc) |
| `prof:go(G)`, `prof:go(G, Interval, Threshold, call \| susp)` | the profiler (`utils/prof.kl1`, e-shutil `usage(prof)`) | works (since 2026-12-23, rows8-22 prof1-prof3, profgc): a ranking per interval, `Ranking/Red/Susp/Node/Type/Depth`, then the totals. `prof:go(work::proftest:cnt(1000,_), infinite, all, call)` ranks `c/ 3` first with 1001 reductions, `1005 reductions` in all; a goal sent with `@node(2)` shows Node 2; a waiting body built-in shows as `unknown <= firm::D-Code`. Give the goal with its package (`work::`). The interval needs goal switches: a single tail-recursive loop gives one ranking at the end (the timer is looked at only when a goal is taken) |
| `ipl_versions`, `show_console` | the IPL files' versions (e-version.tex:63-68); show the system console (`utils/versions.kl1`, `utils/console.kl1`: the commands are the module names, not the file names) | `ipl_versions` works: each IPL file, `>sys>csp>PIMOS.DIR>pimm_kernel360E.sav`, and its comment, `PIMM KERNEL     :3.600:25-Nov-93` (PIMOS's own record, `fep_sv.kl1`:311-315). `show_console` prints `Type         : show_console` and the job is aborted: **HELD behaviour**, PIMOS takes `show_console` only from a task of uid 0 (`kernel/task/raisehdl.kl1`:135-141) and this console logs in as `pimos`, uid 101; for uid 0 it does nothing (`init.kl1`:309-311). Guarded by `shell_check.py` case `versions` (rows11-44) |
| `exit` | ends the shell (e-shell.tex:325-327) | not tried at the top-level shell |

### Parallelism

`cn` and the builtin `current_node(Node, Total)` (HELD,
e-builtin.tex:1490-1497) give the node a goal runs on and the number of
nodes. Here a node is one PE thread, so `Total` is `--n`.
`cn` runs where the shell runs: node 0.

A test module, `where.kl1`, sends one goal to each node with
`@node(K)` (HELD pragma, e-syntax.tex:419-450). Each goal reports
`current_node`:

    here(P) :- true | current_node(C, T), P = {C, T}.
    spread(K, N, L) :- K < N |
        L = [P|L1], here(P)@node(K), K1 := K + 1, spread(K1, N, L1).

At the Listener (OBSERVED par4, par1):

| Goal | `--n 4` | `--n 1` |
|---|---|---|
| `current_node(C, T).` | `C = 0`, `T = 4` | `C = 0`, `T = 1` |
| `where:go(L).` (one goal per node) | `L = [{0,4},{1,4},{2,4},{3,4}]` | `L = [{0,1}]` |
| `current_node(C, T)@node(2).` | `C = 2`, `T = 4` (lis_node) | |
| `where:work(4, 10000, R).` (count to 10000 on each node) | `R = [{0,10000},{1,10000},{2,10000},{3,10000}]` (work) | |
| `where:count(40000, X)@node(1).` (one long goal on node 1) | `X = {1,40000}`, 44,418 reductions (work_40000; 30000 and 50000 too, and 50000 with `--det`) | |
| `where:work(4, 1000000, R).` | `R = [{0,1000000},{1,1000000},{2,1000000},{3,1000000}]`, 4,004,443 reductions in 0.38 s (par4) | |

Fixed on 2026-12-23: **a long goal on another node never finished.**
Before the fix, `count(30000, X)@node(1)` answered but
`count(40000, X)@node(1)`, `work(2, 100000, R)` and `work(4, 100000, R)`
gave nothing and left the console dead, with or without `--det`. The
cause was OURS, in the emulator's foster parent (the stand-in for the
goal's task on the remote PE). The goal came with 4096 units of resource,
and `c/3` counts in one goal, so the whole count (about 2 units a
reduction) was charged at once. At 40,000 the foster parent was 75,912
units short; one supply (65,536) left it still short, its goals stayed
parked, and nothing asked again. Now it asks again while it is short,
as VPIM's `f_SupplyFPResource_Sub` does (HELD-SOURCE,
`vpim/src/functions/f_fp_recv_message.psl.c`; rule S5 in
`docs/multicore_demo.md`). `demo.py`'s `far` goal checks it on every run.

`@node(K)` with K not below N raises range_overflow, as the firmware
does (since 2026-12-23; before, it stopped the run, par4_node8, par1):
the Listener prints `>> Cannot throw the goal to node "99".` (rows3-4
check_lis). Take the node count from `current_node`.

Fixed on 2026-12-23 (row 2 of `docs/native_full_support.md`): **a job
after `set node = K`, and a goal with `@node(K)` that does I/O, left the
console dead.** `set node = 1` then `cn` printed nothing;
`where:show@node(3).` printed its line and the Listener never came back;
so did `atom_table:get_atom_name(abc, S)@node(3).` Now each answers and
the prompt comes back (rows2-7 setnode1, lis_node, lis_atom,
node_compile; `ref/native/shell_check.py` case `node`). Three emulator
bugs, all OURS, each fixed to what VPIM does (HELD-SOURCE,
`vpim/src/functions/f_reduce_merger_unify.psl.c` in
`docs/nonlocal/vpim.tar.Z`):

- A merger whose output stream is read on another PE wrote its messages
  into the import cell, so the reader never got them. In the cases
  above that was a request to PIMOS's server (`add_resource(atom, ..)`
  from the atom table's cache on the remote node, a stream to the shell)
  that was never answered. Now the output is unified through the
  protocol (`%unify` to its owner), as VPIM's `f_Unify_MGHOK_LIST_Sub`
  sends any output that is not UNDF, EUNDF or a hook group to the
  generic unifier.
- A merger input, or its tail, that met an exported variable (EUNDF)
  stopped the run (`merger: the input's tail (42, 0) is not a plain
  variable`), once in 25 runs of the check below (OBSERVED), when the
  stream had been sent to another PE before the merger read it. VPIM's
  `f_Unify_MGHOK_UNDF_Sub` takes UNDF or EUNDF alike; so does the model
  now.
- A module word (`MOD`) sent to another PE went as a code word and
  stopped the run (`code at ... has no predicate head`): the compiler
  run with `set node = 1` sends one. Its low bit is the tag, not an MRB.

Once in 40 runs of the check (OBSERVED 2026-12-23) the Listener line
typed after `where:show@node(3).` ran nothing and never answered. Found
on 2026-12-26: the ending task's abort of the window's device came after
the Listener had asked for the next line, and took that request away.
PIMOS keeps the two in order by priority (HELD, `listener.kl1`:89,
`@relative_priority(-96)`), and the emulator had no priorities then. With
them (row 9) the hang is gone: 0 in 796 replays, against 6 in 306
before (rows2-3-7-8 README; `shell_check.py` case `noderep`, on a fixed
schedule where it comes every time without priorities).

The goals on the remote PE still raise PIMOS's `raise` exception from
inside the foster parent, as the rows 3-4 probe saw; that part was right.
`ref/pimm/pimm_pe.py` has the same three fixes, so the two emulators
follow one rule.

### Errors

At the Listener (OBSERVED err, err2, err3, err_div):

| Goal | What the Listener prints | Afterwards |
|---|---|---|
| a failing goal, `where:f(2, X).` | `Failure> where: f/ 2`, `Goal> f(2,X)`, `Node> 0`, `Pe> 0`, ` !! Exception (0 msec)?` | it waits for a key: Return aborts; `h` lists the keys; `info` prints the module; `v` shows the variables (HELD, e-listener.tex:5871-5900) |
| an undefined predicate, `where:nosuch(X).` | `Nonexistent public predicate>> where: nosuch/ 1` | back at the prompt |
| an undefined module, `nosuchmod:p(X).` | `Nonexistent module>> nosuchmod` | back at the prompt |
| `X = 1, X = 2.` | `Unification failure> 1`, `With> 2`, `Node> 0`, `Pe> 0`, ` !! Exception (0 msec)?` | as for a failure |
| `X := 1 / 0.` | `Exception> integer_zero_division`, `Builtin> X := 1/ 0`, `Caller> pimos:: listener_cmd_builtin: do_command/ 1`, `Node> 0`, `Pe> 0`, ` !! Exception (0 msec)?` | as for a failure (since 2026-12-23; rows3-4 err, check_lis) |
| `X := a + 1.` | `Exception> illegal_input_at_arg1`, then as above | as for a failure |
| `where:bad_node(P).` (a goal to node 99) | `>> Cannot throw the goal to node "99".`, `Pragma> here/ 1 @ node(99)`, `Caller> where: bad_node/ 1` (the manual's Example 31) | as for a failure |

Since 2026-12-23 every built-in raises the exception the firmware
raises (illegal input, range overflow, out of bounds, integer overflow,
zero division, invalid floating point, arity mismatch; `excpt_tbl.kl1`
41-58), and a goal sent past the node count raises range_overflow.
Inside a shoen of your own these come on the report stream, as the
others do. So do two more (since 2026-12-23, rows3-4 undef): a call to
a module that is not there (link with `!link_error warning`) prints
`Undefined module> shtest_no_such_module: p/ 1`, one to a predicate the
module lacks `Undefined predicate> um2: nope/ 2` (e-listener.tex
Examples 23-24), and a merger input bound to an atom (the Listener's
`out(O).` with `O = used`) `Illegal merger input> used`,
`New merger input> B`.

While the Listener waits at `Exception?`, your next line is read as the
answer, not as a goal. A goal typed there gives `Command not found`, and
the question is asked again (err2). Answer with Return or `a` first.

At the shell, a job's error is reported in the form of e-shell.tex:568-693,
and the job is aborted (OBSERVED exc; `exception(5)` gives
`Integer zero division occurred !!`, `Builtin : divide(1,0,A)`, rows3-4
exc5):

    Shell>>  Reduction failure occurred !!
      [ Job#1, Node#0, PE#0 ]
      Predicate    : pimos::exception:reductionFailure(b)
     Job 1 was aborted .

`Unification failure occurred !!` and `Deadlock detected !!` look the
same. `last_error` and `inspect` then work (take).

### Deadlock

- A goal that deadlocks inside your program is found and reported.
  At the Listener, `where:dl.` (`dl :- true | w(_).`, with
  `w(X) :- wait(X) | true.`) gives
  `*** Deadlock occurred. [suspend(VOID)]`, `Goal> where: w(A)`, then
  ` !! Exception (0 msec)?` (OBSERVED dl). As a shell job,
  `work::where:dl` gives `Deadlock detected !!`,
  `Type : "[13] MRB-GC ( Suspend )"`, and the job is aborted (OBSERVED
  job).
- The batch collector finds the goals nobody can wake: Control-C,
  then `g` (e-listener.tex:1454-1472, since 2026-12-24, rows15-52
  gcdl). The manual's examples (e-listener.tex:1515-1550) print as they
  do there: `shoen:raise(pimos_tag#task, general_request, _GR).` gives
  ` *** Deadlock detected during GC.` and
  ` Goal> pimos:: genreq_filter: genreq_filter(A,B,C,[])`;
  `add(_,_,Y), divide(Y,_,Z), modulo(Z,_,_).` reports add alone
  (` Builtin> C := D  + E`, ` Caller> pimos:: listener_cmd_builtin:
  do_command/ 1`); `merge({_,[koichi],_,[nakao],_},OUT).` gives
  ` *** Merger deadlock detected during GC.`, ` *** 3 merger inputs were
  abandoned.`, ` Abandoned> {B,C,D}`, and `e` then
  `B=[27], C=[10], D=[1961].` gives `OUT =[koichi,nakao,27,10,1961]`.
  `where:w(_).` gives `Goal> where: w(A)`. After each report ` !!
  Exception (N msec)?` asks; `a` aborts. OURS: the detector in
  `ref/native/src/gc.rs` (`lost_goals`), after VPIM's
  (`f_gc_in_cluster.psl.c` 600-886, HELD-SOURCE).
- Not reported, **HELD behaviour**: a goal waiting on a variable you
  named at the Listener, such as `where:w(X).` (OBSERVED lis_wx, still
  so): X is in the Listener's variable table, so the goal can still be
  woken (e-listener.tex:1496-1507, "Effect of variable pool"). For the
  same reason the manual's `add(X,_,Y), ...` with a named X is not
  reported here; write `_` for X.
- `exception(13)` (ICOT's merger-deadlock test) in a shell job is still
  not reported: the job waits until Control-C lists it `stopped`
  (rows3-4 exc, OBSERVED again 2026-12-24). No collection runs in that
  session, and the shell has no `g`.

### Long runs and Control-C

- `demo.py` sends each line and waits until PIMOS is quiet, printing
  PIMOS's output as it comes. A goal that never ends, such as
  `where:loop.` (`loop :- true | loop.`), holds the console until you
  press Control-C.
- **Control-C is the attention key** (since 2026-12-23; rows3-4 loop,
  job, check_lis, check_shell). At the Listener it prints
  ` ?? Interruption (N msec): ` and reads one key (HELD,
  `debugger/listener/interrupt.kl1`): Return goes on, `a` aborts the
  goal, `g` collects garbage and goes on, `h` lists the others. At the
  shell, the running job is stopped and moved to the background
  (e-shell.tex:320-322): `status` lists it as `N --> stopped`, `fore`
  runs it again, `kill N` ends it.
- `kill N` on a stopped job first starts it again, then aborts it (HELD,
  `shell/main/comexe.kl1` 74-78): `Job N was aborted .` (since the
  ready queue has priorities, no second Control-C is needed;
  rows2-3-7-8 killstop, `shell_check.py` case `killstop`).
- **A job in the background** (`&`, or `back N`) gives the console back
  (since 2026-12-26; rows2-3-7-8 back, `shell_check.py` case `back`):
  `work::bg:lp &`, then `cn` answers beside it, `status` lists
  `2 --> running`, and `stop 2`, `back 2`, `fore 2` (then Control-C)
  and `kill 2` act on it. Every command is a job, so take N from
  `status`. The job runs on while you type nothing. Two rules are
  PIMOS's own (HELD): what a background job writes to the shell's window
  waits until you `fore` it (e-shell.tex 71); and a job that never
  stops on node 0 outranks what PIMOS runs at a lower priority there,
  the Listener's task manager (`listener.kl1`:89), so `listener` does not
  start beside it (rows2-3-7-8 bgheld). Start such a job on another node:
  `set node = 1`, the job with `&`, `set node = 0`. OURS, how: the
  driver's run ends when PIMOS has waited 0.3 s for a line, though goals
  still run, and goes on by itself until you press Return
  (`ref/native/src/threads.rs` `Leave`, `pe_native.py` `pump`). With
  `--det` a background job still holds the console.
- Checked on 2026-12-23 (`--shell --n 4`): with the key in place, 13
  queens still answers 73712, `where:work(4, 100000, R).` and
  `where:count(50000, X)@node(1).` answer, a loop on node 1
  (`where:loop@node(1).`) is interrupted and aborted the same way,
  Control-C at an idle prompt changes nothing, and Control-C twice,
  Control-C under `--det`, or killing `demo.py` leaves no `pimnative`
  process behind.
- How the key travels (OURS, the stand-in's part): `demo.py`'s handler
  marks the FEP stand-in and makes the server's attention file; the
  server's PE 0 polls the FEP at once, even inside a running goal, and
  the FEP answers its waiting RECEIVE with `{Id, 3}`, status
  `fep#control_c` (HELD, `bios/fep_module/scsi_fep.kl1` 573-577,
  `fep_rcvr.kl1` 75-80). A PE busy in one goal lets PIMOS's goals run
  at its next tail call (`ref/native/src/machine.rs` `interrupt_check`).
- Control-C twice within 1.5 s ends the session (OURS), as Ctrl-D or
  `quit` at the prompt do. With `--det` there is no attention key, and
  Control-C ends the session.
- There is no quota on this console. The only limit is the emulator's
  step limit, 10^12 instructions on a PE (`demo.py` `go` sends it to
  `GO`; `src/machine.rs` stops with `step limit`). OURS. At tens of
  millions of instructions a second, that is hours (an estimate, not
  measured).

### Listener features

OBSERVED lis1 unless named. Defaults from `environment.`: print depth
4, print length 10, history length 50, statistics off.

| Feature | What happened here |
|---|---|
| `help.`, `commands.`, `help(debug).` | work; list the help topics, and the debug commands (lis_rem2) |
| variable bindings | printed after each goal, e.g. ` L =[{0,4},{1,4},{2,4},{3,4}]`. Deep or long terms are cut off at depth 4 and length 10: `print_depth(3).` then `A = f(g(h(i(j)))).` printed `A = f(g( & ))`. Raise them with `print_depth(20).` and `print_length(100).` |
| `statistics.`, `nostatistics.` | work. Since 2026-12-24 the `msec` figure is elapsed time: a goal that waits 1.5 s on a timer prints `1510 msec` (rows11-44 clock; the wall clock, see "Timers"). With `--det` or `--sim-clock` it is the instruction-counted clock and stays near 0 |
| `history.`, `2.` (event number) | work; `2.` runs event 2 again (lis_event2) |
| `!!.`, `!2.` | work: the goal comes back as typed but not yet entered (`where: go(L) .`); an empty line runs it again (lis_event2a, lis_bang2a). A goal typed straight after it is appended: `*** Syntax Error ***` (lis_event2, lis_bang2) |
| `remember.`, `value.`, `forget.` | work; remembered variables are marked `^X` (lis_rem2) |
| `list.` | asks `(^X,^Y )?` and reads your next line as the answer; an empty line leaves it (lis_rem2) |
| `last_error.` | shows the last error again and waits at ` !! Exception[1.2]:`; an empty line leaves it (lis_lasterr). Typed goals there give `Command not found` (err2) |
| `date.` | today's date, weekday and local time, e.g. `24-Dec-2026 Thursday 01:57:37` (since 2026-12-24, rows11-44 clock: the wall clock). With `--det` or `--sim-clock`: `20-May-1993 Thursday 00:00:31`, the day PIMOS was booted with |
| `pwd.`, `environment.`, `info(where).` | work |
| `listing("*.kl1", F).`, `cd(D).`, `pwd.`, `delete(W).`, `deleted.`, `undelete(W).`, `purge.`, `expunge.`, `attributes(F).` | work (lis_ls, files2, ld, lc, le, lb4). The Listener prints a directory with the node in front, `PSI::>sys>user>pmpsi` (OURS; the manual's sample shows none, see "Your files") |
| `inspect(T).` | works: the inspector prompt `f(a,[1,2],"str")>`; `me` shows the elements, a number goes down, `up`, `exit` (lis_insp) |
| `spy(where, here, 1).`, `spying.` | set and listed. Without `sr.` (or `sf`) the goal runs without stopping (lis_spy) |
| `trace.`, then a goal | works since 2026-12-23 (row 7): each reduction prints in the form e-listener.tex 4227-4240 shows, `@0@4096   1   sample: qsort([5,1,4,2,3],L)`, its body built-ins (`C := 2- 1`, `current_node(B,C)`), unifications (`B =[1|F]`) and numbered child goals, then waits at `?`. Return traces the marked children, `ntr` ends tracing and lets the goal finish, `notrace.` leaves the mode (rows2-7 tr_sample, check_trace). Goals thrown with `@node(K)` are traced on their node: `@1@4096   5   where: here(G)` (rows2-7 tr_node). `where:show.` traces through to its I/O (external calls, `shoen:raise`). Two differences from the manual's lines: the clause number `#N` shows only for code compiled with profile on, and the child goals come in the order the compiler emitted them, newest first as the firmware pushes them (HELD, VPIM `f_reduce_trace_handler.psl.c` f_PushSubGoalList); the manual's own qsort lists append first and part last, ours (`sample.kl1`, OURS, the manual's source is not held) part first |
| `spy(M, P, A).`, `sr.` (spy_reduction), then a goal | works since 2026-12-23: the reduction of a spied goal is reported as `<1> sample: qsort/ 2 -->`, `@0@4096     + part([1,2],3,B,C)`, then traced (rows2-7 sp_sample, check_trace). Not working: a spy point on a goal thrown with `@node(K)`: the Listener job fails with `Reduction failure` in `listener_tracer_manager:spy_reduction` (rows2-7 tr_node). The held Listener's tracer turns the report into a `{node, ...}` goal for PIM/m (`tracer.kl1` 153-156) and `man_tr.kl1` 217-231 has no `spy_reduction` clause for that form (HELD; the firmware's report on PIM/m is INFERENCE, from VPIM). The trace commands other than Return, `ntr`, `n` and `sf` have not been tried |
| `sf.` (spy_fork), `sf(Goals).`, then a goal | works (OBSERVED 2026-12-26, rows2-3-7-8 sf, `shell_check.py` case `sf`): the reduction of the goal that calls a spied one is reported, `<1> where: count/ 2 -->`, `@0@4096       count/ 2`, `   2   + * (1)  c(1,0,B)?`, as e-listener.tex 3429-3442, also through goals not spied. At the tracer, `sf` runs all the child goals so, `sf 1` the first only, the others traced as marked (e-listener.tex 4925-4970) |
| `profile(G).` | works (since 2026-12-23, rows8-22 lisprof): ` 1: proftest: cnt(1000,X)`, `1005 reductions`, `2 msec`, as e-listener.tex Examples 1-3; `interval(3000).` is taken. A failure in the goal (Example 5) gives `Failure>`, and after an empty line the profile's lines (rows8-22 proferr). Control-C and `a` (Example 6) end a profiled loop: `Attention accepted`, then the profile's lines, for a loop here or on another node (rows2-3-7-8 profint, `shell_check.py` case `profint`; before the ready queue had priorities it took a second key). The data goes to the Listener's pool for ParaGraph, which does not run here (`paragraph` stops the run, `native_full_support.md` row 47) |
| `G@priority($,-1).`, `G@relative_priority(50).` typed at the Listener | work: `where:go(L)@priority($,-1).` answers (lis_prio, lis_prio2 in `docs/shell_probe_2026-12-23_rows9-20-21/`). The Listener's priority is computed by another goal, so the goal waits for it as VPIM's does |
| `exit.` | back to `Shell>>` |

### Program output

- `io:outstream` (the klicshim, OURS) writes to the task's standard
  output. Here that is the same console, before the Listener's own
  lines: `where:show.` printed `[{0,4},{1,4},{2,4},{3,4}]`, then the
  reduction count (OBSERVED par4).
- The Listener prints a goal's variable bindings when the goal ends,
  cut off at the print depth and length above.
- A shell job's output also comes to this console, and so does
  `=> window("out")`, as a window of its own: see "Windows".
- Output to a file (`=> file("F")`) works (sh_3, files1); see "Your files".

### Your files

What PIMOS writes goes to a directory on your computer (OURS,
`ref/pimm/fep_fs.py`; the real FEP was a PSI running SIMPOS, whose file
system is not held):

- `--home DIR` puts it in DIR, and serves DIR again next time. Without
  it, each session gets a new directory,
  `~/pim-checkpoints/home/session-DATE-TIME-PID/`, removed at the end if
  nothing was written. stderr names it at the end
  (`[your files: ...]`). Nothing is written inside the repository.
- PIMOS's `>sys>user>pmpsi>work>a.txt` is `DIR/sys/user/pmpsi/work/a.txt.N`
  there, N the version. Text is kept as plain text (EUC-JP for
  Japanese); anything that would not read back the same, such as a
  `.sav` from `unload`, is kept as PIMOS's own 16-bit JIS behind an
  `ESC $ B`. A file you copy into `DIR/sys/user/pmpsi/` is served as
  version 1.
- The files served from the repository (`klicshim.kl1`, the ports,
  `--file`) stay read-only beside yours. A session that writes nothing
  lists the home exactly as before.
- Delete, undelete, purge and expunge (the Listener's commands, the
  directory device's messages, e-ioctrl.tex 800-842) work on versions:
  `delete` moves to `.deleted/`, `expunge` empties it, `purge` keeps the
  newest version, a wildcard `*` is any run of characters.
- A directory's full name, as `pathname` gives it, has the node in front:
  `PSI::>sys>user>pmpsi`. PIMOS's code expects that: the shell's `cd`
  strips it, and the compiler's `!ls` lists files only then. The
  Listener prints it as it comes, so its `cd` and `pwd` show
  `PSI::>sys>user>pmpsi`, where the manual's `con` sample
  (e-listener.tex) shows `>sys>user>me>SAMPLE`.

Other places for files (2026-12-27; each OURS on held or printed parts):

- More FEPs: `--fep NAME[,unit=U][,home=DIR]` puts one on the SCSI bus,
  which PIMOS's scan numbers FEP 1, 2, ..; `--node NAME[,home=DIR]` makes
  one reached over the network, by the device request's node name
  ([`docs/fep_services.md`](docs/fep_services.md) 6.6; case `mfep`).
- A PIMOS file system in KL1 on a disk image (`--disk`):
  [`ref/pimosfs/README.md`](ref/pimosfs/README.md); cases `pfs`, `pfs2`,
  `pfskappa`.

The subsections below come from a second probe the same day, 2026-12-23
(binary at 6b4daad3, the same `slim.pkl`). Their sessions are in
[`docs/shell_probe_2026-12-23b/`](docs/shell_probe_2026-12-23b/), with
the test modules they load (`shtest.kl1` and the rest, OURS); there
`run_all.sh NAME` runs one again, and `sessions.txt` gives its `--file`
arguments. `docs/native_full_support.md` rows 16-52 list each behaviour
with its manual section.

### Shoen control from your program

A program can run a goal in a shoen of its own and control it
(HELD, e-shoen.tex): `shoen:execute(Code, ArgV, MinPrio, MaxPrio, Mask,
Control, Report)`, with `predicate_to_code(module#M, P, A, Code)` and
`:- with_macro pimos.` at the top of the module. What works here
(OBSERVED sh1, sh2, sh4, sh5, sh6):

- **Run and report.** Send `[add_resource(0, N), start | C]` on Control.
  Report gives `resource_added`, `started`, and `terminated` at the end.
  Send `statistics` then, and `statistics(0, R)` comes back, where R is
  twice the reductions, including those of goals sent to other nodes
  with `@node` (sh5: `statistics(0,6016)` for 3 x 1000 steps on nodes
  1-3).
- **Exceptions.** A failure, a unification failure, `shoen:raise/3`, or
  a deadlock inside the shoen comes on Report as
  `exception(Kind, Info, NewCode, NewArgV)`, e.g.
  `exception(reduction_failure,{{0,0}, code$work::shtest:fail2/1$1551 ,{2}})`.
  Bind NewCode and NewArgV to a goal that replaces the failed one, and
  the shoen goes on to `terminated`. An exception whose tag is not in
  Mask goes to the outer shoen instead (with Mask 1, the Listener's
  `Failure>` prompt; sh4).
- **The resource bound.** With `add_resource(0, 1000)`, a goal that
  makes many goals stops at the bound and Report says `resource_low`.
  Send `add_resource` and `allow_resource_report` and it goes on
  (sh2 `t2f`). With no resource at all, `resource_low` comes before
  anything runs (sh2 `t10`). A goal that runs as one tail-recursive loop
  is stopped by the bound too: `cnt(200000, X)` under a bound of 1000
  reports `resource_low` while it runs, and goes on when resource is
  added (sh1, sh2 in `docs/shell_probe_2026-12-23_rows9-20-21/`). Each
  reduction counts against the bound, as VPIM's resource cache does
  (`ref/native/src/sched.rs`).
- **Stop, start, abort.** These work before the goal starts and while
  the shoen waits at its bound (sh6 `t15`, `t16`: stopped, the bound
  raised, `statistics(0,1000)` unchanged until `start`). On a running
  shoen they act while it runs when its goals have a lower priority than
  the goal that controls it: `fan(17)` under MaxPrio 4000 reports
  `stopped` or `aborted` before `terminated` (sh6 `t11p`, `t12p`; a
  task with `prio(0,4000)`, tk5p). With MaxPrio 4096, the caller's own,
  fan's goals share the caller's priority and run first, so `terminated`
  still comes first (sh3, tk4, tk5). That is PIM/m's rule as VPIM
  codes it, kept: the manual says stopping is "not always performed in
  a click of time". Across PEs, a shoen whose goal runs a long loop on
  node 1 is stopped while it runs there: the stop reaches node 1 at
  once (`demo.py` goal r20far).
- **Profiling** (since 2026-12-23, rows8-22 shp; e-shoen.tex 285-345).
  `shoen:profile(Code, ArgV, MinPrio, MaxPrio, Mask, Control, Report)`
  makes a profiling shoen. Send `profile` on Control: Report gives
  `profiling_started`, one `profiling_information(Node, Type, Depth,
  Data)` per PE (Type 1), and `profiling_completed`. Each PE's counts
  since the last `profile` also come once more at the end, as Type 0,
  before `terminated`. Data is the chain `{Code, 0, Dequeues, Suspends,
  Next}` ending in `[]`; reductions are Dequeues - Suspends. A waiting
  body built-in shows as `{Module, Offset, N, 0, Next}`. `profile` is
  answered `profiling_rejected` on an ordinary shoen, after
  `terminated`, while a `profile` is still being answered (p5), or on
  a profiling shoen made inside another one (rows8-22 profnest). Example (`proftest:p1`):
  `info({0,0},0,0,[{cnt/ 2,1,0},{c/ 3,1001,0}]),terminated,profiling_rejected`.
  `proftest:p4` shows node 1 answering a `profile` (`info({1,0},1,0,...)`).
  The goals of an ordinary shoen inside a profiling one count at
  Depth 1 (one more per level; profnest: `c/ 3` at Depth 1). OURS:
  they are counted in the profiling shoen's tables; such a nested shoen's
  goals on another PE report only at their end (Type 0). A count past
  16#7FFFFFFF (Type 2) is not modelled.
- A call to an undefined module (compiled with `!link_error warning`)
  comes on Report as `exception(undefined_module, ...)`, and an illegal
  merger input as `exception(illegal_merger_input, ...)`; answer them as
  the others, and the shoen goes on to `terminated` (since 2026-12-23,
  rows3-4 undef; sh7 stopped the run before).

The collector in `shtest.kl1` (`coll/3`) is a pattern to copy: it
answers each message, asks for statistics at `terminated`, and closes
Control, so the Listener's goal always ends.

### Tasks and the general request device

`shoen:raise(pimos_tag#task, general_request, GR)` gives the general
request device (HELD, e-rsc.tex). On it (OBSERVED tk1-tk5, sy2):

- `execute(Code, ArgV, [resource(0, N), name("k1")], Res)` makes a task;
  `Res = normal(Control, Report)`. A task starts at once (no `start`).
  Its report stream works as a shoen's, with `exception/5`. `abort(R)`
  answers `normal`. `stop` gives `stopped(Reason, Cancel)`: Reason is a
  stream of atoms (`[my_reason]`; an atom gives `illegal_message_to_PIMOS`,
  HELD `kernel/task/genRfil.kl1`:1382), and binding Cancel releases it.
  A task parked at its bound can be stopped, raised and released this
  way, or aborted (tk6: `stopped`, then after Cancel `terminated`; `abort`
  gives `aborted`, `terminated`). On a task that is running, the stop
  comes only after `terminated` (tk4, tk5), as for a shoen; the
  collector in `tktest.kl1` binds Cancel then too.
- `id`, `absolute_id`, `connection` (`normal(0)`), `number_of_feps`
  (`normal(1)`), `setenv`, `getenv`, `unsetenv`, and
  `status([], task, detail, S)` all answer. `getenv(task:node, _)` is
  `abnormal`: HELD, PIMOS 3.6 sets `task:io_node`, not `task:node`
  (`shell/main/comexe.kl1`:345-346 has the `task:node` test commented
  out in favour of `task:io_node`).
- `get_std(out)` gives standard output with the buffer protocol:
  `putb`, `putt`, `putf`, `putl`, `tab`, `nl`, `flush` (io1). Characters
  are JIS codes: `putc(#"*")` prints `*`; `putc(42)` prints `<002a>`.

### Windows

Since 2026-12-25 (`docs/native_full_support.md` rows 10 and 33). PIMOS
opens windows as it did on the PSI; the terminal shows them all in one
stream (OURS, `ref/native/windows.py`; the PSI's screen is not here):

- The window you type into prints as it is. When it changes a line says
  so: `[now in window 2 KL1 Listener]` (the Listener has a window of its
  own), and `[now in window 1 PIMOS CONSOLE]` after `exit.`
- Every other window's text comes as whole lines with its number and
  title, `[3 out] a line`, and what happens to it as
  `[3 out: opened, 47 x 14 at (248,248)]`, `beep`, `cleared`, `closed`.
- `%window` lists the windows; `%window 3` (or `%window out`, its title)
  draws window 3 as a frame of its size and sends what you type, and
  Control-C, to it; `%window 0` goes back to the first window that waits
  for a line. A line typed for a window that does not wait is not sent;
  this includes `change_password`'s prompts, which come on PIMOS's
  string-I/O window, not one of those `%window` chooses: type `%window 0`
  first (OBSERVED 2026-12-25; `shutdown`'s question uses the same window).

Try `cat <= file("my.kl1") => window("out")` at `Shell>>`, and at the
Listener `monitor_and_fork(S, f), G.` with a goal `G` that binds `S`: the
monitor asks `aq:1 f B == [a,b|A] ?` in window 3, and
`%window 3` and Return answers it (OBSERVED windows in
`docs/shell_probe_2026-12-25_rows10-33/`).

There is no mouse: a place or size asked of it is PIMOS's own console's,
47 x 14 at (200,200), each further window 24 dots on (OURS).

### Timers, files and windows from your program

Through the request devices of the general request device (HELD,
e-iores.tex, e-ioctrl.tex; OBSERVED io1-io5, wm_*, fm_*, dm_*):

| Device | Works | Stops the run |
|---|---|---|
| timer | `get_date_time` (today: `R ={46013,7049136,"24-Dec-2026","01:57:29"}` from `clk:now(R)`), `get_count`, `where`, `get_time_unit`, `set_time_unit`, `on_after` and `on_at` (they take real time: `on_after(3000, _)` wakes after 3 s), `reset/1`; `timer_utility:*` (`get_date_string`, `get_time_string`). See "The clock" below | |
| file | `open(F, read(R))`, `pathname`, `attributes`, `getb`, `end_of_file`, `prompt`, `ungetb`; `abnormal` for a missing file; open for write and append, `unload:do` (since 2026-12-23, pg1 in `docs/shell_probe_2026-12-23_rows5-6/`) | |
| directory | `listing("*.*", L)`, and since 2026-12-23 `pathname` (`normal("PSI::>sys>user>pmpsi")`), `listing("*.kl1")`, `delete`, `undelete`, `deleted`, `purge`, `expunge`, `make_directory` (io1_dirpath, dm_* there) | |
| window | `create`, `activate`, `set_title`, `putb`, `flush`, `deactivate`, `show`, `set_position(at(X,Y))`, `reshape`, `set_font`, `prompt`; `buffer:interaction_filter`; since 2026-12-25 `beep`, `clear`, `hide`, `select_buffer`, `set_size`, `set_position(mouse)`, `get_title`, `get_char_size`, `get_position`, `get_font`, `get_buffer_name`, and the request device's `get_max_size` (winmsg in `docs/shell_probe_2026-12-25_rows10-33/`; the Bluespec FEP emulator gives the same answers, `bsv/run_fepemu.sh`) | |
| string I/O | since 2026-12-26 `create` of an ESP class the FEP does not have answers `abnormal`, the manual's answer, and the program goes on (it stopped the run); the manual's own example, `create("my_device_package##string_io_example")`, works: see "The manual's string I/O device" (strio in `docs/shell_probe_2026-12-26_row27/`) | a device class of your own: no ESP runs here, so `abnormal` |

For how a window shows see "Windows". The pure-KL1
utilities work: `buffer:character_pool`, `variable:pool2`,
`variable:wrap` / `unwrap` (io1).

**The manual's string I/O device** (since 2026-12-26,
`native_full_support.md` row 27). `e-strio.tex` prints a whole example:
an ESP class for the FEP, with a menu and an echo window, and the KL1
program that drives it. The KL1 program runs unchanged; the ESP class is
a stand-in in Python that does what each clause of the printed text does
(OURS, `ref/pimm/fep.py` `Fep.example_io`). Start with
`--file docs/shell_probe_2026-12-26_row27/strio.kl1`, compile `strio`
into `work`, and type `work::string_io_example:go` at `Shell>>`. The
menu comes as window `MENU`, one item a line: type an item's name
(`test`, `analysis`, `manipulate`, `check`) in place of the mouse's
click, and the answer shows in `[N ECHO WINDOW]`; `exit` ends it. A word
that is no item chooses nothing. Control-C at the menu goes to the
shell, which stops the job as it does any other.

**The clock** (since 2026-12-24, `native_full_support.md` row 11).
At `--shell` the machine's system timer reads the wall clock (OURS,
`ref/native/src/clock.rs`), so PIMOS's own date and time arithmetic
(HELD, `server/fep/timer/timeSdvc.kl1`) gives today's date and the
local time: `date.`, `who`, a timer's `get_date_time`, and
`timer_utility:get_date_string` agree with your computer. Timer counts
advance in real milliseconds; an alarm (`on_after`, `on_at`) waits for
its time, and the Listener's `msec` is elapsed time. `--sim-clock` (and
`--det`) keep the instruction-counted clock, the same on every run, on
which PIMOS's date is 20-May-1993. Not followed: a daylight-saving
change during the session. Control-C or `quit` typed while every PE
waits on an alarm takes effect when the alarm is due. Guarded by `shell_check.py`
case `clock` (`docs/shell_probe_2026-12-24_rows11-44/`).

### Atoms, modules and the compiler

OBSERVED pg1, mac1, cp1, cp2, bc1, bc2:

- `atom_table:get_atom`, `get_atom_name`, `intern` work. The atom device
  is made with `create(^S)` on the atom request device (HELD,
  `server/atom/atomRfil.kl1`:41; the manual's `atom(^S)` is refused by
  PIMOS itself, pg1_atomcreate). The module device likewise.
- `module_table:cache_table` answers `get_default_package`,
  `get_package_info`, `get_module`, `get_code`, `get_all_modules`;
  `module_table:dynamic_link(work::pgtest, sq, {7, Y})` binds Y to 49 (pg1: `sq7(49)`).
  Defining a package: `package:define(pgpk2, work, 493, A)` gives
  `A = normal`, and `get_all_packages` then lists
  `pgpk2(normal(work),normal({{101,1},493}))` (owner `pimos`).
  `define_package` and `remove_package` on the module table give
  `protection_violation`: **HELD behaviour**, only `super_pimos` may
  (e-proginfo.tex:148-155; the package pool is `8#775` owned by
  `super_pimos`, `server/module/mod_dvc.kl1`:24-26;
  `package:define` goes through `privilege:execute`,
  `server/module/package.kl1`). Guarded by `shell_check.py` case
  `package` (rows11-44).
- `compile:compile(["sq2"], O1, O2, S)` and `relink:package` work from a
  program. At the shell, `compile(["sq2"])` needs
  `setenv task:package = work` first (the shell's package is `pimos`,
  protected: `module registration error`), and
  `compile <= file("cmp.com")` runs a file of compiler commands.
- PIMOS's macros (`string#"abc"`, `#"x"` = 9080, `~(3 * 4 + 1)`) and a
  macro module of your own work: `mymac.mac` (one `wrap#` rule) compiled
  first, then a module with `:- with_macro mymac.` (mac1: `Y = 42`).
- The compiler's commands `!help`, `!show`, `!message verbose`,
  `!auto_link off` then `!link`, `!define`, `!describe`, `!verify`,
  `!parallel`, `!Relink`, `!make` (`nothing to make` after `!compile`),
  `!alias` / `!unalias`, `!path`, `!link_error warning` work.
  `!undefine dbg` just after `!define dbg 1` answers
  `undefined parameter :` (cp1, cp3). Since 2026-12-23 `!ls` lists the
  directory, `!keep` writes `compile.param.1`, `!klb sq2` writes
  `sq2.klb.1`, and `!cd` works (cp1-cp3 in
  `docs/shell_probe_2026-12-23_rows5-6/`).

### More Listener and inspector commands

Beyond the table in "Listener features" (OBSERVED la, lb, lb2, lc, lf,
lg, lh, li, lis_*). A command that asks a question (`alias_expansion`
or `change_nodes` with no argument, `print_depth` in the inspector)
reads your next line as the answer; so does an `Exception?` prompt.
A blank line after each command keeps a script in step.

- Work: `G1 ; G2`; a list of event numbers (`[2, 3].`);
  `prompt("L\!> ")`; `alias(sq, (X := 2 * 2))`, `alias`, `unalias`;
  `display`, `operator((:-))`, `add_op` / `remove_op`; `default_module`;
  `print_string_length`, `print_atom_length`; `printenv`, `getenv` /
  `setenv` / `unsetenv`; `predicates(shtest, cnt, 2)`; `xref`;
  `number(255)`; `in(I)` and `out(O)` (the Listener's own streams);
  `take("lis")` (a file given with `--file lis.com`); `def` / `dirs` /
  `pushd` / `popd`; `spy`, `spying`, `nospy`, `tracing`,
  `notrace_all`. `suspend.` puts a Listener started with
  `listener:listener` in the background: `status` shows
  `1 --> stopped listener: listener` and `fore` brings it back (lh).
- The inspector (`inspect(T).`): `me`, a number to go down, `up`,
  `length`, `show T`, `history`, `push_root T`, `list`,
  `monitored_terms`, `exit` (li).
- Since 2026-12-23 also `cd.`, `cd(O, D)`, `cd(O, ">sys")`, `con(h)`,
  `deleted.`, `delete`, `undelete`, `purge`, `expunge` (lc, ld, le, lb4,
  lis_* in `docs/shell_probe_2026-12-23_rows5-6/`).
- **Stop the run:** `paragraph.` (lg). (`out(O).`
  when `O` is already bound, e.g. remembered from an earlier goal,
  stopped the run too, lb3; since 2026-12-23 it reports
  `Illegal merger input>`, see "Errors".)
- `Module!Local` calls a local predicate (since 2026-12-24, rows11-44
  local): `lcl!c(3, 0, X).` gives `X = 3`, `work::lcl!e(2, 3, X).`
  `X = 6`; a public one answers `Public predicate>> lcl: go/ 1`, a
  missing one `Nonexistent local predicate>> lcl: nothere/ 1` (HELD
  Listener; the built-in `module_offset_to_code` is new in
  `ref/native`).
- The calculator (`calculator.`) starts, `?` prints its help and an
  empty line leaves it, but it answers `Illegal input!!` to every
  expression, even the manual's own example: **HELD behaviour of this
  PIMOS**. The calculator (`debugger/listener/com_util.kl1`:98-138)
  accepts only `(true, Ans = N)` from the macro expander, and the loaded
  expander gives `Ans = N` (its `makeUpGoals` drops the empty
  pre-instruction vector, `library/compiler/driver.kl1` `flatten`;
  shown at the Listener in rows11-44 calc). Guarded by `shell_check.py`
  case `calc`.
- `monitor(S, Name)` reports in the Listener's window (HELD), but only
  while the goal typed with it runs (e-inspecto.tex, "Validation term"):
  `monitor(S, s), G.` shows `>monitor:1 s started`, then
  `aq:1 s C == [a,b|B] ?` when `G` binds `S`; Return goes on.
  `monitor_and_fork(S, Name)` reports in a window of its own.
- Does not work: `display_variables(O, M)` with M
  unbound waits for ever (la).

### Users and system

OBSERVED sy1, sy2, sys1, tune_*:

- The user, group and login devices (`general_request` `user(R)`, then
  `create(user(U))` and the like) answer `get_uid("pmpsi", _)`
  (`normal(102)`), `authenticate("pimos", "", _)` (`normal`),
  `get_login("pimos", _)`. Calls for the super user only answer
  `abnormal` to a general user, as the manual says, and so does
  `register/3` (a user-defined server).
- To log in as another user of the held `pimos.logins` (super_pimos uid
  0, shutdown, pimos, pmpsi, me, kiyo; all with the empty password):
  `demo.py none --shell --user super_pimos [--password P]` (OURS; since
  2026-12-24, rows15-52 user). `who` then lists `super_pimos:  0` and a
  task's `get_puid` gives `normal(0)`. A wrong password prints PIMOS's
  `Login procedure starts.Login incorrect` and the session ends with
  status 2 (rows15-52 baduser). As super_pimos, `register/3` succeeds
  from a program (rows15-52 user, `regt.kl1`). Typed at the Listener it
  prints nothing: the service stream stays open, so the Listener's task
  does not end (HELD behaviour).
- `system_defined_servers:modules(L)` gives `L = []`.
- `change_password` (since 2026-12-24, rows15-52 passwd) asks
  `Old Password:`, `New Password:`, `Retype New Password:` (nothing
  echoed). A wrong old password prints `Sorry` (HELD). The right one
  (`""` at first) prints nothing, and the new one counts from then on
  (since 2026-12-27). The changed table is a copy in your `--home`
  directory (`.pimos/pimos.logins.N`, OURS; the held file is never
  written): start again with the same `--home DIR` and `--password NEW`
  to log in. Without `--password` that login is refused.
  Control-C at a password prompt does not stop it: the next lines typed
  are taken as passwords.
- `rmonitor`, `pmeter`, `amonitor` run since 2026-12-26 and show real load
  since 2026-12-27 (row 47, `docs/shell_probe_2026-12-27_row47/`): idle time
  and GC as measured on these PE threads. Three limits.
  - **No window here.** `demo.py`'s FEP stand-in takes the samples and
    draws nothing. Start with `PIMNATIVE_FEPLOG=1` to log its packets on
    stderr; `python3 ref/native/meter.py LOG` decodes them (above 4 PEs start with
    `PIMNATIVE_FEPLOG=4000`: whole packets).
  - **A meter typed without `&` holds the console**, because `demo.py`
    waits for quiet and a meter always has an alarm set. Control-C twice
    ends the session. `rmonitor &` gives the console back (row 3 (b)):
    `status` and other commands are answered while it samples
    (`docs/shell_probe_2026-12-26_row47/` session meterbg).
  - `setenv pmeter:interval = N`: N from 100 msec (HELD,
    `server/profiler/rdevice.kl1` 128). A smaller N stops the run
    (`reduction failure of arity 7 inside a shoen`).
- ParaGraph (`paragraph`) runs with its own viewer, ICOT's, on the PSI:
  `python3 psi/paragraph.py live node 16 --shots PREFIX`
  (`psi/readme/paragraph.md`). `demo.py` itself has no PSI.
- No network unless started with `--net`, which gives PIMOS's own TELNET on
  127.0.0.1 port 5023 and its tcpip logins ([`docs/network.md`](docs/network.md)).
  Without it PIMOS writes `CANNOT MAKE A TCPIP LOGIN SERVICE!!` at
  every boot because the stand-in has no TCP/IP login service (HELD
  message, row 52).

## Checking that it works, without typing

`ref/native/shell_check.py` types thirty-six sessions as a person would,
Control-C included, and checks PIMOS's answers: the Listener's
exception reports and ` ?? Interruption`, a shell job's error and
stop, undefined modules and merger inputs, jobs and goals on other
nodes, the Listener's trace and spy, the primer's pipe, `shutdown`, the profiler's counts,
the clock, `Module!Local`, `ipl_versions`, packages, the calculator,
the batch collector's deadlock reports, `change_password`, logging
in as super_pimos, windows and the window messages, the performance
meters, background jobs, the fork spy, Control-C while profiling and
the manual's string I/O device (`docs/native_full_support.md` rows 2, 3, 4, 7, 8, 10,
11, 12, 13, 14, 15, 22, 23, 27, 33, 37, 43, 44, 45, 47, 49, 50). It
prints one line per session (`lis PASS`, `shell PASS`, `undef PASS`,
`node PASS`, `trace PASS`, `pipe PASS`, `shutdown PASS`, `prof PASS`,
`clock PASS`, `local PASS`, `versions PASS`, `package PASS`,
`calc PASS`, `gcdl PASS`, `passwd PASS`, `user PASS`,
`baduser PASS`, `windows PASS`, `winmsg PASS`, `rmon PASS`, `amon PASS`,
`pmon PASS`, `prdev PASS`, `noderep PASS`, `killstop PASS`, `back PASS`,
`sf PASS`, `profint PASS`, `strio PASS`) and takes a few minutes on 4 threads; `--case prof` runs
one:

    python3 ref/native/shell_check.py


`demo.py` without `--shell` types the steps above by itself and checks
every answer against KLIC's expected output. It prints `demo: PASS` or
`FAIL` lines:

    python3 ref/native/demo.py none --n 16

A run on 2026-12-18 on 16 threads, under PyPy (`pypy3` in place of
`python3`) and with the machine heavily loaded (load average about 180),
printed:

    nq13     drive    8.274 s  answer 73712
    nq12     drive    1.046 s  answer 14200
    nq14     drive   49.649 s  answer 365596
    mgtp     drive    0.397 s  answer unsat
    demo: PASS (N = 16, 9 steps, 77.3 s in all)

On a quieter machine (load 8-35), the same run took 2.4 s for 13
queens and 14.2 s for 14 queens.

Since 2026-12-23 the run ends with the `far` goals: a count to 100,000
on node 1, and on nodes 0-3 at once. They check the fix for long goals
on other nodes (see "Parallelism"). A run that day (`python3`, load
22-36) printed:

    nq13     drive    3.899 s  answer 73712
    nq12     drive    0.544 s  answer 14200
    nq14     drive   22.965 s  answer 365596
    mgtp     drive    0.237 s  answer unsat
    far1     drive    0.049 s  answer X ={1,100000}
    farN     drive    0.070 s  answer R =[{0,100000},{1,100000},{2,100000},{3,100000}]
    demo: PASS (N = 16, 13 steps, 35.9 s in all)

Since 2026-12-23 it also starts, after `cn`, with the goals `hist`
(history recall at the shell and the Listener) and `files` (a directory
made, a file written, read back, listed, deleted, undeleted and
expunged, the directory removed, the compiler's `!ls`), in a home of
its own in the run's temp directory. A run that day (load 60-74)
printed:

    hist     drive    0.103 s  answer cn twice
    histlis  drive    0.127 s  answer A = 7 twice
    files    drive    0.328 s  answer written, read back, listed
    fileslis drive    0.406 s  answer delete, undelete, expunge, rmdir
    filescmp drive    0.152 s  answer !ls lists
    nq13     drive    4.312 s  answer 73712
    nq12     drive    0.538 s  answer 14200
    nq14     drive   26.460 s  answer 365596
    mgtp     drive    0.537 s  answer unsat
    far1     drive    0.058 s  answer X ={1,100000}
    farN     drive    0.076 s  answer R =[{0,100000},{1,100000},{2,100000},{3,100000}]
    demo: PASS (N = 16, 18 steps, 43.0 s in all)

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
are not logical inferences of `append`. KLIC, which compiles KL1 to C, is still 25-29 times faster than this
emulator, which interprets KL1-B one instruction at a time. Both were
measured at comparable load (`docs/multicore_demo.md`, "Not tuned").
No tuning has been done yet.

## Limits today

- The demo starts from the saved link checkpoint (ICOT's IPL, run once),
  not from a cold boot of the hardware. The boot from that checkpoint
  to `Shell>>` takes about 0.4 s. A whole start, with Python and
  `slim.pkl`, takes 2-3 s on 4 threads and about 7 s on 16.
- Goals on other PEs, with I/O (`where:show@node(3).`) or as shell
  jobs after `set node = 1`, work since 2026-12-23 (see "Parallelism");
  so do long computations there (the hang past about 35,000 reductions
  was fixed the same day).
- Each PE has PIM/m's ready queue with priorities (2026-12-23,
  `ref/native/src/sched.rs`, `docs/native_full_support.md` row 9). Three
  small scheduling rules of the model remain, and
  `docs/multicore_demo.md` lists each one. The answers are fixed by the
  programs. Reduction counts and MGTP/N's step count vary with the
  thread schedule.
- A file of your own goes in with `--file` when PIMOS starts, or is
  copied into the `--home` directory ("Your files"). There is no editor
  at this console (`cat => file("F")` takes typed lines); to type a program inside the system,
  use the SIMPOS window (`tools/simpos.sh`, `docs/quickstart.md` §4).
- PIMOS, the KLIC programs and MGTP/N are ICOT Free Software and come
  with NO WARRANTY. The emulator, the console stand-in and the demo
  driver are this project's own.
