# B3: the small-program oracle runner (PIMOS)

`ref/pimm/oracle_suite.py` is enabler B3 of `docs/run_everything_plan.md`
(§4 item 1). It serves a small program as a home file, compiles it with
the held compiler at the PIMOS shell, runs it at the Listener on the
reference model (`pimm.py`), and compares its output with the program's
own oracle. Its first program set is the 21 KLIC 2.002 `test/` programs
that have a held `.out.cmp`. The owner chose those, and only those, of
the KLIC-PORT rows (decision 8, 2026-12-03). Each is an OURS port. PDSS
`test/` and `sample/` (B3a, B3b) are to be added as further sets
(`SETS` in the runner).

## Running it

```sh
pypy3 -I ref/pimm/oracle_suite.py --run PROMPT.pkl DIR [--jobs N] [NAME ...]
python3 -I ref/pimm/oracle_suite.py --report [DIR]     # the outcome table
python3 -I ref/pimm/oracle_suite.py --summary DIR      # writes the pin
python3 -I ref/pimm/oracle_suite.py --check            # in run_tests.sh
python3 -I ref/pimm/oracle_suite.py --port NAME        # a port as served
```

- `PROMPT.pkl` is the shell-prompt checkpoint (about 1.1 GB, not in
  git) that `ifs_sweep.py` and `mendels_retape.py` read too. The latest
  `docs/handoff/` file gives its path.
- **The full run of the 21 took 74-76 s** with PyPy at 4 jobs
  (2026-12-04, load average 12-18, 11 s of it loading the checkpoint).
  Each program takes 10-23 s in its own forked process; the wall time is
  recorded and never compared.
- **`--check` is in `run_tests.sh`**, after the IFS sweep's check. It
  needs no checkpoint and takes under a second. The live run stays out
  of the suite because it needs `PROMPT.pkl`, not because of its time.
  `--check` does the following:
  - checks each held source and oracle by its sha256 in
    `klic-2.002.tgz`;
  - checks each port edit against the held line it changes;
  - re-derives each pinned outcome from its pinned window against the
    held `.out.cmp`, and checks it against `EXPECTED`;
  - runs the compare injections (below).
- **The pin** is `docs/oracle_suite_results.json`: per program, the
  outcome, the first difference (and the exact compare's, when
  normalized), the instructions, the reductions, the wall time, the
  output and the window's end.
- **It is deterministic.** Two full runs (`run4`, `run5`) were identical
  on every field but the wall time.

## How a program is run

The route is R8's (`lockstep_shell._pkl1b`). These lines are typed at
the shell's prompt:

    compile
    !package work
    klicshim
    NAME_b3
    !exit
    listener
    default_package(work).
    statistics.
    main:main.

- **The shim.** `klicshim.kl1` is `ref/pimm/oracle_klic_shim.kl1`
  (OURS). It holds the modules `io`, `klicio` and `generic`: KLIC
  2.002's I/O and generic objects, mapped once for all 21 programs from
  KLIC's own `runtime/io.kl1`, `termio.kl1`, `print.c`, `gstring.c` and
  `klic.tex`, onto PIMOS's streams (`e-ioutls.tex`, `e-ioctrl.tex`).
  Its header lists each mapping and its source. In short:
  - `io:outstream` is the task's standard output (`get_std_out`);
  - `print(X)` is `puttq(X)` once X is ground, on a stream with an
    empty operator pool and no print limits. This is KLIC's `fprint`:
    canonical, no operators, strings in double quotes.
- **What the runner adds** (OURS):
  - R7G's collector and `ifs_sweep`'s 50M-cell heap limit, and its FEP
    services (`install_listing`, `install_write_files`);
  - `serve_written`: a file the run wrote is served back for reading
    (parsetest writes a file and reads it again; `fep.py` serves only
    the home files it is given);
  - a budget of 2,000M instructions a program (the largest run used
    70M).
- **The program's output** is the window's text between the goal's
  prompt `[3] ` and the Listener's statistics (` R reductions`,
  ` M msec`). Reductions are the Listener's count for the goal's task,
  with the shim's goals included. Instructions are the whole run's,
  compile included.

## Results (pinned 2026-12-04)

| program | outcome | instructions | goal reductions | wall (s) | detail |
|---|---|---|---|---|---|
| atomfunc | STOPS (model) | 13,194,738 | - | 13.3 | `refused: unify of two string objects` |
| deriv | MATCHES-NORMALIZED | 10,148,898 | 16,115 | 11.4 | the unparser's space (below) |
| fact | MATCHES | 7,928,520 | 696 | 11.3 | |
| hanoi | MATCHES | 8,602,859 | 12,956 | 11.6 | |
| iotest | MATCHES-NORMALIZED | 8,672,404 | 7,267 | 12.0 | TAB logged as `<0009>` (below) |
| kkqueen | MATCHES | 22,578,532 | 696,519 | 13.2 | |
| life | MATCHES | 27,146,713 | 357,719 | 15.7 | |
| mastermind | MATCHES | 40,585,585 | 1,525,963 | 15.7 | |
| merge | MATCHES | 8,660,261 | 20,811 | 10.4 | empty oracle |
| parsetest | MATCHES | 9,737,332 | 26,637 | 11.5 | empty oracle |
| pascal | MATCHES | 11,031,346 | 36,628 | 11.6 | |
| pp | MATCHES | 8,384,078 | 16,401 | 10.4 | empty oracle |
| primes | MATCHES | 22,361,943 | 790,990 | 11.6 | |
| primesp | MATCHES | 9,287,289 | 17,794 | 10.8 | |
| prio | STOPS (model) | 8,301,579 | - | 10.1 | `refused: enqueue_goal_with_priority` (unbound) |
| puzzle | MATCHES | 70,172,375 | 284,086 | 22.9 | |
| qlay | MATCHES | 11,662,796 | 20,174 | 11.1 | |
| qsort | MATCHES | 8,649,811 | 1,868 | 10.5 | |
| turtles | MATCHES-NORMALIZED | 20,440,211 | 165,701 | 13.6 | the unparser's space (below) |
| vecstr | STOPS (model) | 8,201,501 | - | 10.3 | `refused: unify of two string objects` |
| wave | MATCHES | 21,092,162 | 5,628 | 14.8 | empty oracle |

15 MATCHES, 3 MATCHES-NORMALIZED, 3 STOPS. All three stops are the
model's. None is the port's, a KLIC-only feature, or the runner's.

- **Empty oracles.** Five oracles are empty: atomfunc, merge,
  parsetest, pp and wave. For those, MATCHES means three things: the
  port compiled, it loaded, and the goal ended with no failure and
  printed nothing. Most of these tests fail if they go wrong. merge's
  `count/3` and parsetest's `test_match/2` unify, so a wrong answer is
  a failure the Listener reports.

### The three stops

- **atomfunc and vecstr: `unify of two string objects`.** This is
  `pimm.py` `unify`: only the same string object unifies, because
  comparing contents is not modelled (the Bluespec core stops there
  too).
  - atomfunc unifies each atom's name, from PIMOS's
    `atom_table:get_atom_name`, with KLIC's expected string.
  - vecstr unifies the result of `generic:set_element` on a string with
    the string it was given.
  - Both are the tests' own content. This is the model's first stop
    only. atomfunc's second edit (functor/3 as vector tests, line 993)
    never ran, so it is unproven.
- **prio: `enqueue_goal_with_priority` with its priority unbound.** The
  test spawns `print(N)@priority(N)` before N is bound.
  - The held compiler makes the rate with
    `calculate_priority_from_minimum`, which suspends while its input
    is unbound (`e-builtin.tex` 1479-1486).
  - The enqueue that follows gets the still-unbound result. The manual
    does not say what the machine does then, and `pimm.py` refuses it.
  - Past this stop the order could not match either. `pimm.py` drops a
    goal's priority (one ready queue, `i_enqueue_goal_with_priority`),
    and `prio.out.cmp` is the order 9..0 that KLIC's priorities give.
    Both are the model's.

### Normalizations (each listed in `NORMALIZE`, with the exact difference pinned)

| program | exact compare's first difference | normalization, and why |
|---|---|---|
| deriv | line 1: ` *( *( ...` against `*(*(...` | The held unparser writes a space before a symbol-character atom that follows `(`, `,` or `[` (`utility/ioutls/uparse.kl1` checkQuote, 577-581), so that the two cannot run together on reading. KLIC's `fprint` does not. The space is dropped where a run of symbol characters opens a structure, and nowhere else. |
| turtles | line 1: `[[ -(9,to), ...` against `[[-(9,to),...` | The same. |
| iotest | line 3: `<0009>io:outstream(Out),` against `\tio:outstream(Out),` | `fep.unjis` logs a 16-bit character it has no letter for as `<hhll>`. A control character `00hh` is read as that byte. iotest copies its own source to the window, and the source's TABs are served as element 9 (`longrun_ipl.home_bytes`, INFERENCE). |

## The ports (OURS)

KLIC 2.002 is ICOT Free Software (`klic-2.002/COPYRIGHT`, NO WARRANTY).
The tarball is in git, and each source is read from it at run time;
nothing is copied.

- **The public line.** Every port gets `:- public main/0.` after its
  `:- module main.` line. Without it, the held compiler aborts the
  module (R8).
- **The header.** `--port NAME` prints the port with a header that lists
  every change.
- **Self-reading programs.** iotest and parsetest read their own source,
  so they are served as `NAME_b3.kl1`, with the held file beside it as
  `NAME.kl1`, byte for byte.

The changes beyond the public line:

- atomfunc:
  - line 990: `atom_table:get_atom_string(A,C)` becomes
    `atom_table:get_atom_name(A,normal(C))`;
  - line 993: guard `functor(A,C,E)` becomes `vector(A,N),
    vector_element(A,0,C0)` with `C=C0, E := N-1` in the body. PIMOS
    has no functor/3, and its structures are vectors.
- deriv, lines 20, 25 and 26: infix `X^N` becomes `'^'(X,N)`. The held
  reader refuses KLIC's `^` (OBSERVED: `*** Syntax Error ***`), so the
  same term is written in prefix form.
- iotest, line 2: `@lower_priority` dropped from `io:instream(..)`. The
  held compiler refuses a pragma on another module's goal
  (`newnorm.kl1`:633, "not implemented").
- life, line 174, and primesp, line 8: `@lower_priority` becomes
  `@priority($,-1)`. The held compiler takes `priority($,R)`
  (`newnorm.kl1`:834).
- prio, line 6: `builtin:print(N)@priority(N)` becomes
  `print1(N)@priority(*,N)`, with the clause
  `print1(N) :- true | io:outstream([print(N),nl]).` added after it.
  `builtin:` cannot be stood in for (R8), and the pragma needs a local
  goal.
- fact, hanoi, kkqueen, mastermind, merge, parsetest, pascal, pp,
  primes, puzzle, qlay, qsort, turtles, vecstr, wave: the public line
  only. Their KLIC I/O and `generic:` calls reach the shim.

**Not in the set.** `client.kl1` and `server.kl1` have no `.out.cmp`.
They are a socket pair that KLIC's own `test/Makefile` does not run.
Their run_everything rows are NOT-TARGET.

## Injections (OBSERVED 2026-12-04)

**Port injections.** Each is an extra edit in a live run (`--run
NAME@INJ`), pinned in `port_injections`; `--check` re-derives them.

| injection | change | outcome |
|---|---|---|
| fact@mul | line 7: `R := R1 * N` becomes `R := R1 + N` | DIFFERS, line 1: got `66`, oracle `39916800` |
| pp@fail | line 12: `N1 = -1` added to the body (empty oracle) | STOPS, `listener: Unification failure> -1` |

**Compare injections.** There are 13, run by `--check` on the pinned
results. Each was observed as predicted:

| injection | outcome |
|---|---|
| a digit of fact's output changed | DIFFERS, line 1 |
| fact's last newline dropped | DIFFERS, line 2 (`(no line)` against `''`) |
| qsort's oracle given to fact | DIFFERS, line 1 |
| fact's oracle with a line more | DIFFERS, line 2 |
| pp (empty oracle) printing a line | DIFFERS, line 1 |
| pp with the Listener's real failure report (run1's parsetest) | STOPS, listener: Unification failure |
| pp's module not loaded | STOPS, compile |
| pp with a compile `!ERROR!` | STOPS, compile |
| pp with no statistics line | STOPS, listener |
| pascal's line cut as a print_length would cut it | DIFFERS, line 1 |
| deriv (normalized) with a digit changed | DIFFERS, line 7 |
| deriv with its NORMALIZE entry removed | DIFFERS, line 1 |
| iotest (normalized) with a TAB made a space | DIFFERS, line 3 |

**Code injections into the runner.** Each was made on a private copy,
and the copy was restored with `cp` and checked with `cmp`:

| change | `--check` result |
|---|---|
| the compare made `out.strip() == oracle.strip()` | FAIL: "fact's last newline dropped" reported MATCHES |
| the goal's prompt off by one (`[2] `) | FAIL: 20 programs re-derived otherwise than pinned |

## History of the first runs (2026-12-04)

- **run1** had a shim with the default operator pool and no read-back
  service:
  - deriv printed `x* x* ...` and turtles `9- to`, so both DIFFERS;
  - iotest DIFFERS on its TABs;
  - parsetest STOPS: its second `read_open` answered abnormal.
- **Then:**
  - the print mapping was made from KLIC's own sources for all 21 at
    once (`print.c` fprint: no operators; `gstring.c`: quoted strings);
  - `serve_written` was added;
  - the iotest and deriv/turtles normalizations were listed.
- **run2-run5** have the outcomes above. run4 is the pin.
