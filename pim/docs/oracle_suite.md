# B3: the small-program oracle runner (PIMOS)

`ref/pimm/oracle_suite.py` is enabler B3 of `docs/run_everything_plan.md`
(§4 item 1). It serves a small program as a home file, compiles it with
the held compiler at the PIMOS shell, runs it at the Listener on the
reference model (`pimm.py`), and compares its output with the program's
own oracle. Its first program set is the 21 KLIC 2.002 `test/` programs
that have a held `.out.cmp`. The owner chose those, and only those, of
the KLIC-PORT rows (decision 8, 2026-12-03). Each is an OURS port.
Since 2026-12-04 it also runs PDSS V2.52.20's `test/` (80 programs, set
`pdss_test`, B3a) and `sample/` (37 jobs of the 15 files, set
`pdss_sample`, B3b); their part is `ref/pimm/oracle_pdss.py` and the
section "The PDSS sets" below. The primer's 16 samples (Lane C item 3)
are not done.

## Running it

```sh
pypy3 -I ref/pimm/oracle_suite.py --run PROMPT.pkl DIR [--jobs N] [NAME ...]
python3 -I ref/pimm/oracle_suite.py --report [DIR]     # the outcome table
python3 -I ref/pimm/oracle_suite.py --summary DIR      # writes the pin
python3 -I ref/pimm/oracle_suite.py --check            # in run_tests.sh
python3 -I ref/pimm/oracle_suite.py --port NAME        # a port as served
```

- `PROMPT.pkl` is the shell-prompt checkpoint (about 1.1 GB, not in
  git) that `ifs_sweep.py` and `mendels_retape.py` read too. It lives in
  `~/pim-checkpoints/` with LINK.pkl (owner, 2026-12-09; see "The
  checkpoint rebuilt" below).
- **The full run of all 138 (21 KLIC, 80 PDSS test/, 37 PDSS sample
  jobs) took 291 s** with PyPy at 6 jobs (2026-12-04, run2, load
  average 12-15). A PDSS program takes 6-22 s in its own process
  (1.6M-40M instructions).
- **The full run of the 21 took 74-76 s** with PyPy at 4 jobs
  (2026-12-04, load average 12-18, 11 s of it loading the checkpoint).
  Each program takes 10-23 s in its own forked process; the wall time is
  recorded and never compared.
- **`--check` is in `run_tests.sh`**, after the IFS sweep's check. It
  needs no checkpoint and takes under a second. The live run stays out
  of the suite because it needs `PROMPT.pkl`, not because of its time.
  `--check` does the following:
  - checks each held source and oracle by its sha256 in
    `klic-2.002.tgz`, and each PDSS source against
    `ref/pdss/pristine.sha256`;
  - re-counts the PDSS port's rules (`PUT_CONSOLE`);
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

## The PDSS sets (B3a, B3b; 2026-12-04)

`ref/pimm/oracle_pdss.py` defines them; its header is the full account.
In short:

- **Sources.** `ref/pdss/src/test/` and `sample/`, pristine
  (`pristine.sha256`). The goals are `ref/pdss/jobs.txt`'s, the ones
  PDSS's own conformance run types into `golden/`. PDSS's `stat(G)` is
  the Listener's `statistics.` line, then `G.`. No KL1 stands in for
  it.
- **The port (OURS),** two rules, applied outside strings and
  comments:
  - **`put_console(` becomes `display_console(`.** That is 6,334 calls
    in the 80 programs, pinned per program in `PUT_CONSOLE`.
    - `put_console` is a PIMOS guard built-in too (`e-builtin.tex`
      1446; held `library/compiler/blt.kl1`:294, op 7d).
    - `pimm.py` does not execute it, and is not changed here. OBSERVED
      with one call left unconverted (`t_b_arith@put`): `refused:
      put_console`.
    - `display_console` is op 7f, in the same form, and it also never
      suspends on a bound value or fails. `pimm.py` executes it and
      traces its value (`C`/`S` events).
    - The runner keeps those events with their instruction counts. It
      reads them as PDSS's `blt_put_console` shows them: an integer as
      its character, an 8-bit string as its text, no line feed. The
      calls happen where the guard makes them, in order.
  - **`substring(`, `set_substring(` and `append_string(` become
    `builtin#substring(` and so on** in b_string, b_string_s and
    b_string_e. PIMOS writes these PDSS built-ins that way (held
    `shell/utils/rmdir.kl1`:76, `server/login/login/int.kl1`:34; 248
    uses of `builtin#append_string` in the held PIMOS source). OBSERVED
    before each was added: `undefined predicate found : substring/ 5`,
    then `set_substring/ 4`, then `append_string/ 3`. With all three,
    b_string and b_string_s match.
- **The shim (OURS), `ref/pimm/oracle_pdss_shim.kl1`.** It is compiled
  before a program that names `'Sho-en'` (16 test/ programs) or
  `file:create` (sample check). It has two parts.
  - **`'Sho-en':execute/7` onto PIMOS `shoen:execute/7`:**
    - the code vector is looked up in the module table;
    - the priorities are mapped;
    - PDSS's `add_resource(N)` becomes `add_resource(0,N)`;
    - exceptions get PDSS's numbers (`emulator/pdss.h` 390-399). PIMOS's
      zero division and out_of_bounds become PDSS's range_overflow
      (`blt_basic.c`:194);
    - Info's node is made 0, as PDSS's `runtime/shoen.kl1` writes it;
    - a PIMOS `resource_low` is answered by the shim and not passed on.
      Nor is the `resource_added` that acknowledges that answer.
      OBSERVED without them: b_raise_e failed in
      `shoen_check([resource_low|_])`, then in
      `shoen_check([resource_added|_])`.
  - **Stubs `window:create/2` and `file:create/3`,** which fail loudly
    if called.
    - sample/check names them in `io_test/1` and `buffer/0`, which no
      job runs.
    - Without them the held compiler refuses the module (OBSERVED
      run1: `undefined module : work:: window`).
    - bup names `window:create` too, and compiles without the stub.
- **Oracles.**
  - **test/: the header comment** (`check_headers.header`), compared
    exactly with the console text.
    - PDSS's own console text (`golden/t_*.out`) is a second oracle. It
      may stand in for the header (MATCHES-PDSS) only for the seven
      programs in `ref/pdss/headers_expected.txt`, for the reason
      recorded there. In this run none of the seven matched either
      way.
    - The Listener's window must print nothing for a test.
  - **sample/: each goal's Listener output against PDSS's.** PDSS's is
    the golden text from `| ?- ` to `Total of`, with the collector's
    reports and the blank lines they leave taken out.
    - It is empty for all ten samples that have one. So MATCHES there
      means the program compiled, loaded and ended.
    - PDSS's reduction count is kept beside the Listener's
      (`pdss_reductions`) and not compared. The two are within 1 for
      append, prime, prime_dd, semi and tri, and within 2 for qlay and
      queen (two goals each). They differ by 1.6-7.7% for bup,
      espascal and etsmall.
  - **dead and check (25 jobs):** the golden is PDSS's own deadlock
    detector's report.
    - PIMOS detects the same cases at the instruction and reports them
      as `deadlock` and `merger_deadlock` exceptions, in its own words
      (`e-shoen.tex` 636-676, types 10-14: collect_value, suspend,
      unify, on HOOKo, MGHOKo and VOID variables). Since 2026-12-04
      `pimm.py` does too (`docs/pimm_semantics.md` "Deadlock
      detection"). The Listener prints the report and waits for a
      command, so the run ends with nothing left to run.
    - There is no byte compare: the words differ (PDSS `[suspend(
      UNDEFoo)]`, PIMOS `[suspend(VOID)]`). The runner compares the
      Listener's FIRST report with PDSS's (`oracle_suite.py`
      `deadlock_outcome`; the correspondence is OURS, read off the two
      tables' words):
      - the operation (suspend, unify, collect) and the kinds of
        variable (PDSS UNDEF = PIMOS VOID; HOOK; MGHOK; the MRB
        suffixes dropped; PIMOS's merger report `[suspend(HOOKo)]` is
        a goal waiting on the merger's input, MGHOK);
      - the predicate PDSS's `Goals :` names must be one the PIMOS
        report names as `Goal>`, `Caller>` or `With>`. For a built-in
        (`$$$SYSTEM:add/3`) that is PDSS's `Suspended in :`; for a
        merger (`merge/2(in M:P/N)`), M:P/N.
    - **DEADLOCK**: both agree. **DEADLOCK-DIFFERS**: a deadlock was
      reported, but the kind or the predicate differs (the detail says
      which).
    - Only the first report is visible in the window. The model's own
      record of every deadlock it reported (`E deadlock NUM TYPE`, kept
      by the Console sink with its instruction count) is pinned per
      program as `deadlocks`. `--check` requires that it is empty for
      every program whose outcome is not DEADLOCK*. For one that is,
      its first entry must be the exception and Type the window's
      report words.
    - Before 2026-12-04, outcome SUSPENDS: the goal never ended,
      nothing left to run (15 jobs). The other 10 stopped first on a
      merger refusal (`a goal suspends on a merger input`; `merger
      input unified with ...`).
  - **bestpath:** names module `bp`, which is not in the distribution.
    PDSS's own run aborts too.
  - **kl1cmp:** kl1cmp1 and kl1cmp2 run as one program, job `s_kl1cmp`,
    goals go1-go4. It has no golden and is not in `jobs.txt`.

### Counts (pin 2026-12-05, the shim's closed control stream, run full)

Since the pin of 2027-01-01 ("Built-in exceptions", below):
pdss_test MATCHES 48, DIFFERS 16, STOPS 16; pdss_sample unchanged.
The tables below are the 2026-12-05 state.

| set | MATCHES | MATCHES-PDSS | DIFFERS | DEADLOCK | SUSPENDS | STOPS | total |
|---|---|---|---|---|---|---|---|
| pdss_test | 32 | 0 | 14 | - | - | 34 | 80 |
| pdss_sample (jobs) | 10 | 0 | 0 | 25 | 0 | 2 | 37 |

The shim's closed control stream (2026-12-05, run full, 309 s at 6
jobs, the same e234 checkpoint; "The shim's cause" below): b_func_e,
b_f_func2_e and b_f_tfunc_e STOPS (`port`) -> DIFFERS (`PDSS-only`),
each ending at 932 goals waiting. Compared with the write_constant pin
field by field:
- 108 programs and 4 port injections (fact@mul, pp@fail,
  t_b_arith@ans, t_b_arith@put): identical on every field but wall time.
- The other 27 programs that compile the shim (14 check jobs, 13 `_e`
  tests) and s_check_10@nostub: the same outcome, detail, output and
  console text. The instructions grow by 0.34M-1.10M (the longer shim
  compiled), and with them the instruction stamps (`line_at`, `csp`,
  `deadlocks`: the same events). The goal's own instructions moved by
  -71 to +9,125 (the shim's extra goals `sent`/`acked` in each
  `execute_in_shoen`). b_code_e's stop names a heap address 5 words
  further on (`predicate_to_code((2, 75586), ...)`, was 75581).
- t_b_raise_e@low: still STOPS on `shoen_check([resource_low|_])`, but
  in the first case, before its `a` (was: after it, in the second).
  INFERENCE: the shim's extra reductions move when PIMOS's
  `resource_low` lands relative to the shoen's exception.

write_constant (2026-12-04, run wc full, 277 s at 6 jobs, the same
e234 checkpoint): write_cnst STOPS -> MATCHES; the seven `_e` tests
stay STOPS, further on (the gaps table below); the other 130 programs
and the 6 port injections are identical to the deadlock-detection pin
on every field but wall time and msec (the 25 DEADLOCK jobs among
them, as pinned); none of the 8 reports a deadlock.
Before that, the deadlock-detection pin (run full2): pdss_test 31
MATCHES, 38 STOPS.

Before deadlock detection (run2, the same day): pdss_sample 10 MATCHES,
15 SUSPENDS, 12 STOPS. The 25 that changed are the dead and check jobs
(SUSPENDS: check_0, 10, 11, 20, 21, 22, 30, 31, dead_10, 11, 20, 21, 22,
30, 31; STOPS on a merger refusal: check_12, 13, 15, 23, 24, go, dead_0,
12, 23, 24); all 25 are DEADLOCK, none DEADLOCK-DIFFERS. The other 113
programs and the 6 port injections are identical to run2 on outcome,
detail, instructions, reductions and output, and report no deadlock.
False-positive probe outside this suite (OBSERVED 2026-12-04, unpinned):
14 IFS sweep rows (multialign, +alt, mendels, editalign, +alt, dpool,
mgtp, p_chal, p_chal_normon, gdcc, kl1graph, gog_kl1, logisim,
consort; `ifs_sweep.py --run` from the same e234 checkpoint) report
no deadlock. Four of them (multialign, mendels, editalign, dpool) run
to the same instruction count and stop with detection on and off. The
MENDELS retape is identical (251 exchanges).

- **pdss_test by cause:**
  - 32 MATCHES;
  - 23 stop or differ on the model (`model`);
  - 21 on a PDSS feature PIMOS does not have (`PDSS-only`; b_f_func2_e,
    b_f_tfunc_e and b_func_e since 2026-12-05, below);
  - 0 on the shim (`port`; the three of 2026-12-04 fixed, below);
  - 3 `unsettled` (b_raise_e, b_raise_s, b_type_s; below);
  - 1 on PIMOS's documented behaviour (`PIMOS`).
- **pdss_sample by cause:**
  - 10 MATCHES;
  - 25 DEADLOCK (dead, check);
  - 1 model stop (kl1cmp);
  - 1 `held` (bestpath).
- **run_everything rows.** Each D: row takes the worst of its jobs. Of
  the 95:
  - 44 DONE (dead and check, STOPS before deadlock detection; write_cnst
    since write_constant);
  - 14 RUNS-DIFFERS (b_func_e, b_f_func2_e, b_f_tfunc_e since
    2026-12-05);
  - 36 STOPS;
  - 1 SEE-ROW (kl1cmp2 runs with kl1cmp1).

### The model's gaps, by programs blocked

First stops only: a program past its first stop may meet another.
The two top rows of 2026-12-04 (no deadlock detection, 15 samples;
a goal suspending on, or unifying, a merger input, 10 samples) are
closed by deadlock detection; no other row moved. The next top row,
`write_constant` not executed (8 programs), is closed by its
implementation (2026-12-04, `pimm.py` `i_write_constant`,
`docs/pimm_semantics.md`): write_cnst MATCHES, and the seven `_e`
tests run further: four to the model rows marked "since
write_constant" below, three (b_f_func2_e, b_f_tfunc_e, b_func_e) to
the end of their output and then a wait between the shim and PIMOS
("The shim's cause" below, `port`). That wait is fixed in the shim
(2026-12-05): the three now end and DIFFER on a PDSS-only cause; no new
model stop is reached by them.
Each `_e` test met it at its first case, an integer outside 24 bits
or a float in the argument vector of `execute_in_shoen` (b_arith_e
`{16#"7FFFFFFF",0,Z}`, b_logic_e `{16#"5A5A5A5A",-1,Z}`,
b_f_arith_e `{3.0e38,3.0e38,Z}`), so each stopped with no letter
printed.

| gap (`pimm.py`) | blocks |
|---|---|
| `wait_constant` on a structure | 6: check_cnst, jnon_type, jnon_type_s, test_cnst, wait_cnst, wait_cnst_s |
| built-in exception: not an integer (`pimm.py` `need_int`, the illegal_input a body built-in raises on it is not made) | 3: b_arith_e (since write_constant: `a*c*`, then add04's `{0,atom,Z}`, tag 2), b_f_func1_e (since write_constant: six groups, then B_Integer_To_Float's first case `{100.0,Z}`, a float, tag 30h), kl1cmp (tag 23h) |
| priorities: `current_priority`, `enqueue_goal_with_priority` with 2 arguments, `calculate_priority_from_minimum` of -1 (its `range_overflow` exception not made; the value in range is the firmware's since 2026-12-05, below) | 3: b_pri_pro, b_pri_s, b_pri_e |
| `predicate_to_code` built-in exception | 3: b_code, b_code_s, b_code_e |
| built-in exception: a float built-in on a non-float | 1: b_f_arith_e (since write_constant: `*b`, then add02's `{3.0e38,1234,Z}`) |
| built-in exception: shift count out of range | 1: b_logic_e (since write_constant: B_Shift_Left's first case, `{16#"5A5A5A5A",-1,Z}`) |
| guard integer arithmetic that overflows does not fail (`e-builtin.tex` 236-239: it fails) | 1: g_arith (DIFFERS, checks j and k) |
| unify of two string objects (the KLIC set's gap) | 1: get_val_e |
| a goal failed inside a shoen | 1: get_cnst_e |
| built-in exception: not a string | 1: b_string_e |
| built-in exception: vector | 1: b_vector_e |
| `diff` on two non-atomic terms | 1: g_diff |
| guard `or` | 1: g_logic |

**`calculate_priority_from_minimum`'s value (2026-12-05).** `pimm.py`
gave Y = X over a range of ours (0..4096); it now gives VPIM's
`low + ((high - low) >> 12) * X` on the boot's range ffffffff / 0, the
value the held firmware computes (`docs/pimm_semantics.md`,
`ref/pimm/ref_prio_min.py`). Re-run from the e234 checkpoint (138
programs and the 9 port injections, PyPy at 6 jobs): **no program
moved**: every pinned field but the wall time is identical (outcome,
detail, instructions, reductions, output, window), DEADLOCK 25, DIFFERS
14, MATCHES 57, MATCHES-NORMALIZED 3, STOPS 39; `run_everything.py
--write` changed no row (411). As expected: the value reaches only
`enqueue_goal_with_priority`, which drops it, and the three priority
rows stop before or apart from it (`current_priority`, an unbound
priority, X = -1). `calculate_priority_from_current` keeps its PDSS
form (it needs the running goal's priority, which the models drop).

**`put_list`'s MRB off (F1 close, 2026-12-05).** `pimm.py`'s `put_list`
and `put_reused_structure` of a list now give the pointer MRB off, as
the held 31d0 does (`ref/pu/readme/u3e.md` "U3e, F1 close"); an
unshared list reaching a merger is reused in place. Re-run from the
e234 checkpoint (138 programs, PyPy at 4 jobs, 387 s, then the 9 port
injections): **no outcome, instruction count, reduction count or output
moved** (DEADLOCK 25, DIFFERS 14, MATCHES 57, MATCHES-NORMALIZED 3,
STOPS 39). Only heap addresses moved: the first `csp` entry of 70
`t_*` programs, and the address inside 6 refusal details (prio,
s_kl1cmp, t_b_pri_pro, t_b_pri_s, t_g_logic, t_b_arith@put). The
checkpoint was built by the old `pimm.py`, so PIMOS's boot to the
prompt is not re-run under the change here (the full suite's PIMOS
runs cover it).

### The shim's cause (`port`), fixed 2026-12-05: a closed control stream

**Before (pin 2026-12-04).** Since write_constant, b_f_func2_e,
b_f_tfunc_e and b_func_e printed every group's line and then never
ended: `nothing left to run`, 1079 (b_func_e), 1087 (b_f_func2_e) and
1255 (b_f_tfunc_e) goals waiting, no deadlock reported. write_cnst,
which makes no shoen, ends at 932. The three were exactly 932 + 23 + 4
x the test's `execute_in_shoen` cases (31, 33, 75): each shoen left 4
goals waiting. A probe (OBSERVED 2026-12-04, unpinned) found one of the
4 in the shim's old `report/4`, three in PIMOS modules.

**Why (HELD-SOURCE).** PIMOS closes a shoen's report stream only after
its control stream is closed: `control([],Sh) :- remove_shoen(Sh)`
(`pimos/src/kernel/builtin/shoen.kl1` 139-140), and the same file's
`monitor` state diagram (352-375): after `terminated`, `Cin==[]` gives
`Cout<=[]`, then `R==[]`. The model closes the report stream at
remove_shoen (`pimm.py` `remove`, VPIM's order). The shim's old
`serve/5`, once the PDSS control stream was closed, called
`report(R, C1, O, S)`, which closed PIMOS's control stream `C1` only
when `R` ended. Each waited for the other.

**What PDSS does (HELD-SOURCE).** "When the control stream is closed,
the Sho-en is abandoned" (`ref/pdss/src/doc.e/pdss.tex` 367-369).
PDSS's `runtime/shoen.kl1`: on a closed control stream before the
shoen ends, it stops, aborts and removes the shoen
(`normal_control([])` 97-101, `reported_control([])` 147-151,
`reported_low([])` 190-194) and keeps passing reports (`removed/2`
219-230, `removed_reported/2` 232-241) until the shoen's `succeeded`
or `aborted`, which it sends as `terminated`, closing the report
stream and reading no more. After the shoen has ended, a closed
control stream closes the report stream at once (`exit([])` 216-218).
It sends no ack for its own abort.

**The fix (OURS, `ref/pimm/oracle_pdss_shim.kl1`, header and
`serve/6`, `removed/4`).** On a closed PDSS control stream the shim
sends `abort` and closes PIMOS's control stream at once
(`C1 = [abort]`); it passes PIMOS's reports on until `terminated`,
then closes the PDSS report stream and drains the rest (the
return_resource, the close) unread. PIMOS acks in order (e-shoen.tex
200-205), so the shim counts the PDSS side's aborts not yet acked and
passes that many `aborted` on, dropping the next (its own). On a
shoen already terminated PIMOS acks the abort with `aborted` only
(`pimm.py` `i_abort_shoen`, after VPIM), so the PDSS report stream
closes with nothing more, as PDSS's `exit([])`. The clause for
PIMOS's report stream closing first (`serve(C, [], ...)`) is kept;
it is not reached under PIMOS (INFERENCE: R closes only after C1).
Every test/ program that calls `'Sho-en'` (16) closes its control
stream after `terminated` (`C=[]`) or right after its own `abort`
(`C=[abort]`), so the shim's abort never meets a live shoen in the
suite: that path is untested.

**After (pin 2026-12-05).** The three end at 932 goals waiting, back at
the Listener's prompt with their statistics line, and DIFFER:

| program | before | after | goal reductions | first difference |
|---|---|---|---|---|
| b_func_e | STOPS, 1079 waiting | DIFFERS, 932 waiting | 3391 | line 2, `% B_Min ... ab**********` |
| b_f_func2_e | STOPS, 1087 waiting | DIFFERS, 932 waiting | 3609 | line 2, `% B_Float_Min ... a**********` |
| b_f_tfunc_e | STOPS, 1255 waiting | DIFFERS, 932 waiting | 8201 | line 2, `% B_Float_Sin ... ab*****` |

Their cause is `PDSS-only` (min, max, abs, sin and the like inside
`:=` and `$:=`, below). Checked letter by letter (OBSERVED, a scratch
script over the 16 group lines of the three): every case whose
expected answer is `success` prints its letter and every case that
expects an exception prints `*`. So no shoen raised an exception and
each ended `terminated`: the function was not evaluated, as in the
non-`_e` siblings, not an exception the shim mapped wrongly (a report
`shoen_check` has no clause for would have suspended, not printed `*`).
None of the three reaches a new model stop.

**Injection (OBSERVED 2026-12-05, pinned).** `t_b_func_e@wait`,
`t_b_f_func2_e@wait`, `t_b_f_tfunc_e@wait` serve the shim with the old
wait restored (`serve([], ...)` calling `report/4`, which closes `C1`
only when `R` ends). All three STOPS, `listener: goal 1: (nothing)`,
at 1079, 1087 and 1255 goals waiting: the old pin's counts exactly.
The other 135 programs were not run with it.

### PDSS-only and PIMOS causes

- **No PIMOS built-in:**
  - `intern_atom/2`: b_atom, b_atom_s, b_atom_e (compile);
  - `unbound/4`: b_type. PIMOS's is `unbound/2`.
- **min, max, abs, sin and the like inside `:=` and `$:=`.** PIMOS's
  expressions are only those of `e-syntax.tex`'s table "Arithmetic
  Operation Macro".
  - In a body, every check is `*`, so these DIFFER: b_func, b_func_s,
    b_f_func1(_s), b_f_func2(_s), b_f_tfunc(_s). In b_func_e,
    b_f_func2_e and b_f_tfunc_e (since 2026-12-05) every case that
    expects an exception prints `*`: none is raised.
  - In a guard, the held compiler refuses them (`uninstanciated
    variable`): g_func, g_f_func1, g_f_func2, g_f_tfunc.
- **Refused by the held compiler:**
  - the guard `float(X)` blocks is_type (`invalid guard goal`);
  - a predicate with no clause after `otherwise` blocks g_vec_str.
- **Unsettled.**
  - **b_type_s, check f.** The expected value 1769188620 is PDSS's hash
    of a string. The same clause also matches a string in its head. So
    the cause is either PDSS's hash function or the string-unify gap.
  - **b_raise_e, b_raise_s.** Each printed `ab` (two raised exceptions
    reported, as code 12 with PDSS's Info) and then stopped:
    `refused: an exception (tag 0) no shoen accepts`. The shim passes
    PDSS's tag and mask bits to PIMOS unchanged. So the cause is either
    the model or that mapping.
- **g_f_arith, checks j and k (`PIMOS`).** A float overflow gives
  infinity in PIMOS (`e-builtin.tex` 509), so the guard succeeds. PDSS
  fails the guard (`docs/float.md` "Overflow").

### Injections (OBSERVED 2026-12-04)

**Port injections.** These are live runs, pinned in `port_injections`:

| injection | change | outcome |
|---|---|---|
| t_b_arith@ans | `add00(2468):-` becomes `add00(2469):-` | DIFFERS, line 2: `*bcdefghi` |
| t_b_arith@put | one `put_console` left unconverted | STOPS, `refused: put_console` |
| s_check_10@nostub | the shim served without its window and file stubs | STOPS, `compile: !ERROR! undefined module : work:: window` |
| t_b_raise_e@low | the shim's answer to `resource_low` left out | STOPS, `Failure> b_raise_e: shoen_check/ 3` (since 2026-12-05 in the first case, no `a`) |
| t_b_func_e@wait | the shim's old wait on a closed control stream (2026-12-05) | STOPS, `listener: goal 1: (nothing)`, 1079 goals waiting |
| t_b_f_func2_e@wait | the same | STOPS, 1087 goals waiting |
| t_b_f_tfunc_e@wait | the same | STOPS, 1255 goals waiting |

**write_constant injections (2026-12-04).** Each is a change to
`Machine.i_write_constant` made in the running process only
(`ref/pimm/wc_inject.py INJ PROMPT.pkl DIR NAME...`, the file not
touched), run on the 8 programs that execute it. OBSERVED:

| injection | outcome |
|---|---|
| skip: one cell, not two | all 8 STOPS: `pc N is not an instruction` (the constant cell, `00:7fffffff`, `00:5a5a5a5a` or a float `30:...`) |
| nosp: the structure pointer not advanced | all 8 runs crash, a KeyError reading a cell never written (`taken`): in 7 through `apply` (the `_e` tests' argument vector), in write_cnst through `read_variable` (a list read in a head) |
| cell: the opcode cell written, not the constant | t_write_cnst STOPS (`wait_constant on a structure`); b_arith_e and b_f_arith_e stop earlier and b_f_func1_e on another value, each refusing the opcode cell (tag 23h) as a built-in's argument; the other four unchanged |
| int0: an integer constant written as 0 (floats kept) | none: not caught. All 8 identical to the real run; the two-cell integer form reaches only `_e` cases that print `a` or `*` either way here. Recorded untested |

**What the shim was seen to do.** Letters were printed through it
(a report the shim passed on or translated): get_cnst_e and get_val_e
(`abcdefgh` per group), b_pri_e (`ab`), b_string_e and b_vector_e (`a`),
and b_raise_e and b_raise_s (`ab`). b_raise's `a` needs
`exception(12,{_,key,info},..)`, so the code-12 mapping and the Info
rewrite were compared there. Which of the other letters came through an
exception, and not `terminated`, is not separated. Codes 1, 3, 5, 16, 17
and 18 are unproven.

**Compare injections.** There are 16 new ones (11, then 5 for the deadlock compare on 2026-12-04), run by `--check`. All
came out as predicted:

| injection | program | outcome |
|---|---|---|
| a check letter of the console made `*` | t_b_arith | DIFFERS, line 2 |
| the console's last call (an LF) dropped | t_b_arith | DIFFERS, line 10 |
| the goal's start one instruction late | t_b_arith | DIFFERS, line 1 |
| console reader: an LF added per call | t_b_arith | DIFFERS, line 2 |
| console reader: an integer read as its digits | t_b_arith | DIFFERS, line 1 |
| header reader: the `/*` skip removed | t_br_cnst | DIFFERS, line 1 |
| header reader: a letter of the header changed | t_b_arith | DIFFERS, line 2 |
| the Listener printed a line | t_b_arith | STOPS, `goal 1 printed` |
| sample: the golden output a line | s_queen | DIFFERS, goal 1 |
| sample: the golden with a goal fewer | s_queen | DIFFERS, `the golden has 1` |
| sample: the second goal's statistics lost | s_queen | STOPS, listener goal 2 |
| deadlock: the golden's report another kind (`[suspend(UNDEFoo)]`) | s_dead_11 | DEADLOCK-DIFFERS, kind |
| deadlock: the golden's `Goals :` another predicate | s_dead_11 | DEADLOCK-DIFFERS, predicate |
| deadlock: the golden's merger `(in dead:go/1)` | s_dead_24 | DEADLOCK-DIFFERS, predicate |
| deadlock: the Listener's report another kind (`[suspend(VOID)]`) | s_dead_11 | DEADLOCK-DIFFERS, kind |
| deadlock: the Listener's report not in the window | s_dead_11 | SUSPENDS |

The two header-reader injections first came out MATCHES-PDSS: the
golden was standing in for a broken header. Since then MATCHES-PDSS
holds only for the programs listed in `headers_expected.txt`.

**Code injections into the runner.** Each was restored with `cp` and
checked with `cmp`:

| change | `--check` result |
|---|---|
| the console reader shows an integer as nothing | FAIL: 68 programs re-derived otherwise |
| the SUSPENDS rule removed (before deadlock detection; no SUSPENDS since) | FAIL: the 15 SUSPENDS re-derived as STOPS |
| the DEADLOCK rule removed (`deadlock_outcome` not called; 2026-12-04) | FAIL: the 25 DEADLOCK re-derived as STOPS (`listener: goal 1: *** ...`) |
| PDSS's UNDEF read as HOOK in the correspondence (`DL_KIND`) | FAIL: 4 re-derived (check_0, check_10, dead_0, dead_10: PDSS's `[suspend(UNDEFoo)]`; dead_20 and check_20 name `VOID` in PDSS's own words) |
| t_b_arith's `PUT_CONSOLE` pin made 113 (it is 114) | FAIL: `114 put_console calls made display_console, pinned 113` |

**Detector injections (pimm.py deadlock detection, 2026-12-04).** Each
is a change to `Machine.dl_*` made in the running process only
(`ref/pimm/dl_inject.py INJ PROMPT.pkl DIR NAME...`, the file not
touched), run on the 25 dead and check jobs (the last four on all 138
programs). OBSERVED; every other job stayed DEADLOCK:

| injection | jobs no longer DEADLOCK |
|---|---|
| t10: type 10 off | 4 SUSPENDS: check_30, check_31, dead_30, dead_31 |
| t11: type 11 off | 2 SUSPENDS (check_11, dead_11); 6 STOPS on the merger refusal `a goal suspends on a merger input` (check_12, 13, 15, go, dead_0, dead_12) |
| t12: type 12 off | 2 DEADLOCK-DIFFERS (check_22, dead_22: the bound goals suspend again and report suspend(HOOK), PDSS unify(HOOK,HOOK)); 5 STOPS on the merger refusal `merger input unified with ...` (check_23, 24, dead_0, 23, 24) |
| t13: type 13 off | 3 SUSPENDS (check_0, check_10, dead_10); dead_0 DEADLOCK-DIFFERS (its next case, suspend(HOOK), reported first) |
| t14: type 14 off | 3 SUSPENDS (check_20, check_21, dead_21); dead_20 DEADLOCK-DIFFERS (the bound goal suspends on the VOID: suspend(VOID)) |
| void: no VOID from register 31 | 7 SUSPENDS (check_0, 10, 20, 21, dead_10, 20, 21); dead_0 DEADLOCK-DIFFERS |
| collect: collect_value makes no VOID | none: not caught (no job reaches a VOID made by collect_value) |
| mrb: the MRB not looked at (all 138 programs) | all 138 STOPS: a false deadlock (type 11) in PIMOS at instruction 5,866, before any program is compiled (`work::... not loaded`) |
| held: "the goal holds the variable once" not checked (all 138) | all 138 STOPS, the same false deadlock at 5,866 |
| alone: "the goal waits on it alone" not checked (all 138) | all 138 STOPS: a false deadlock (type 10) in PIMOS at 5,653 |
| gcdrop: the tables kept across a collection (all 138) | none: not caught (all 138 identical to the pin on the five fields; no program reports a deadlock after a collection that moved a VOID or a waiting goal) |

**The checkpoint.** run1 and run2 used the session 3c7aeb5e
`scratchpad/e234/PROMPT.pkl`. The b73c2e1d one predates the merger
replacement and is refused. On e234 the KLIC 21 and their two port
injections re-ran identical to the earlier pin: outcome, detail,
instructions, reductions and output. The deadlock-detection pin (run
full2, 529 s at 6 jobs, load average over 100) used the same e234
checkpoint.

**The checkpoint rebuilt (2026-12-09).** The e234 pickle was gone
(scratch cleared), so PROMPT.pkl was made again on master d14ac64a,
the two commands of `bsv/README.md` "The lockstep from a saved machine":

    python3 ref/pimm/longrun_ipl.py --reference --save LINK.pkl
    python3 ref/pimm/longrun_ipl.py --load LINK.pkl --go --fep --save-prompt PROMPT.pkl

- LINK.pkl: 772 s on a shared machine; PASS, 20 files loaded and linked,
  10,032 atoms, 480 modules, 20 comments, heap 76,318,749 cells (73,594,186
  on 2026-11-24: the merger replacement and the F4 changes since);
  1,140,020,832 bytes, sha256 0f15d680de0a....
- PROMPT.pkl: PASS, `Shell>> ` after 8,558,059 instructions, 711 goals
  waiting, 126 FEP commands; 1,207,282,035 bytes, sha256 ae5b1415f2b2....
- Kept in `~/pim-checkpoints/` on the build machine, outside the repo
  (owner, 2026-12-09), with a `SHA256SUMS` file there; copied from the
  session scratchpad and checked against the sums above. Pickle bytes are not
  claimed to be reproducible; the checks below are what is pinned.
- Accepted: `oracle_suite.py --run` (PyPy, 6 jobs) ran all 138; against
  `docs/oracle_suite_results.json` every outcome, instruction count,
  goal instruction count, reduction count and output is the same. Five
  details differ, each only in a heap address inside the refusal text
  (prio, s_kl1cmp, t_b_pri_pro, t_b_pri_s, t_g_logic: `at 84628908` now
  `at 88753472` and the like), since the heap is laid out larger. The pin
  was not rewritten (it carries the port injections, not re-run here).
- The four MENDELS tapes re-recorded from it are byte-identical
  (`psi/readme/mendels_drives.md` "TSL [7] mdl and [8] save").

**The pin re-pinned (2026-12-10).** The pin of 64b4b6d9 (2026-12-05)
came from the e234 checkpoint. Since the 2026-12-09 rebuild, refusal
texts and console words carry other heap addresses (prio's
`(6, 3844652127)` is now `(6, 3848773323)`). The cause is **the
checkpoint, not pimm.py 87ec38d5** (floats, 2026-12-07). Bisect, prio
from PROMPT.pkl:
- the pin's own tree (64b4b6d9; its pimm.py is 87ec38d5's parent's, no
  pimm.py commit between) on today's PROMPT.pkl gives `(6, 3848773323)`,
  the same as HEAD. The run-time code does not move it.
- LINK.pkl and PROMPT.pkl rebuilt on the 64b4b6d9 tree (the recipe
  above, CPython, 1087 s) are byte-identical to the 2026-12-09 pair built
  on d14ac64a (sha256 0f15d680.., ae5b1415..). So 87ec38d5 does not act
  through the build either.
- So the move came with the remake itself. e234 had been built by an
  older pimm.py, and the boot was not re-run under 64b4b6d9's `put_list`
  MRB change (the paragraph "`put_list`'s MRB off" above) or what came
  before it. Which of those moved it was not separated (e234's commit is
  not recorded).

Re-pinned with `pypy3 -I ref/pimm/oracle_suite.py --run
~/pim-checkpoints/PROMPT.pkl DIR --jobs 6` over all 138 programs and the
9 port injections (641 s, load average 25-50), then `--summary DIR`.
Old pin against new, every field but `wall`:
- 76 runs differ only in `csp`: 408 console entries, each a `C 0f..`
  word (a tagged heap address) at the same instruction count, its value
  moved by 4,114,868 to 4,129,409 (224 distinct deltas; prio's is
  4,121,196). These are 70 PDSS programs and 6 port injections.
- 6 differ in `detail` and `stop`, only by the address inside the
  refusal: prio, t_b_pri_pro, t_b_pri_s, t_g_logic, t_b_arith@put
  (moved by 4,121,196 to 4,126,886), and s_kl1cmp, whose refused word
  `(23, ..)` moved by 10,188.
- `wall` differs in all 147 (not judged).
- Nothing else moved. Outcome, instructions, goal instructions,
  reductions, msec, output, exact, window, line_at, deadlocks and the
  PDSS fields are identical in all 147 (DEADLOCK 25, DIFFERS 14,
  MATCHES 57, MATCHES-NORMALIZED 3, STOPS 39, as before).
- A second run of all 147, with `allow_shoen_resource_report` watched
  for `ref/pimm/s0_park.py`, was identical to the first in every judged
  field but `wall`.
- `ref/native/fep_bridge.py`'s STALE table is empty now: 21 of 21 KLIC
  and 117 of 117 PDSS programs are IDENTICAL to the new pin.

## Built-in exceptions and the shim's exception mends (2027-01-01)

**What changed in `pimm.py`** (each cited in its code comment):
- **Body built-in exceptions are reported**, not refused
  (`BuiltinException`, `Machine.builtin_raise`, onto the existing
  `builtin_exception`): a wrong-typed input is `illegal_input` at its
  1-origin position in register order (`need_int`, `need_string`,
  `need_float`); an add / subtract / multiply overflow and divide's
  2^31 / -1 are `integer_overflow`, a zero divisor
  `integer_zero_division`, neither with a position (PIMOS manual
  e-builtin.tex 232-300; VPIM `klb_body_blt_arith.psl.c`; the held
  words' redone add / subtract 2933 / 2943, `ref/pu/readme/family_a.md`).
  Before, a body add or subtract **wrapped**. Shift counts outside
  0..31: `range_overflow` at 2. `vector`, `vector_element`,
  `new_vector`, `new_string`, `string_element`, `set_string_element`:
  VPIM's checks in VPIM's order (`klb_body_blt_struct.psl.c`).
  Floats: `invalid_floating_point_operation`; float-to-integer overflow
  `integer_overflow` (INFERENCE: the manual names no kind).
  `calculate_priority_from_minimum` / `_current` out of range:
  `range_overflow` (VPIM `klb_body_blt_cont.psl.c` 1174-1190).
  `predicate_to_code`: `illegal_input` at the operand (order INFERENCE).
  OURS: every input is waited for before any is checked (VPIM raises on
  a bad first input without waiting for the second).
- **`raise` with Tag 0 is `range_overflow` at 1 (INFERENCE, an owner
  question).** PDSS does so (`emulator/blt_system.c` 202-206); PIMOS's
  own `shoen:raise/3` refuses 0 ("Illegal mask data 0", kernel
  `shoen.kl1` 263-265); VPIM raises it, and by its
  `s_IfExceptionMasked` (mask AND tag = tag) the innermost shoen would
  accept it as `raised`. Before: refused. With VPIM's reading b_raise_e
  and b_raise_s would print `ab*`.
- `wait_constant` of a list, vector with elements or string fails the
  guard (VPIM `klb_equal`, `klb_compare.psl.c` 91-97).
- A failed `get_constant` in a shoen is a `unification_failure` and the
  body goes on (two cells), as the one-cell `get_*` already were.
- Two different string objects unify when their descriptors and words
  are equal, else fail (VPIM `klb_unify_bound.psl.c` 286-292). The
  Bluespec core still stops there (not mirrored: batched, plan F5).
- Guard `subtract` fails on an overflow, as `add` did (VPIM 670,
  `ref/pimf/arith.py` subtract_3a70). It wrapped.

**What changed in the shim** (OURS, its header; each with a port
injection):
- PDSS's `NewCode = []` ("no goal is executed any more", `pdss.tex`
  474) becomes the code of the shim's `dummy/0` and `{}`, PIMOS's own
  fall-back (`shoen.kl1` 476-477). Without it PIMOS's `report/2` waits
  on NewArgv forever (`check_NewCode_and_NewArgV_in_exception`, 470-507):
  OBSERVED with a probe, 2 PIMOS goals and the handler's `apply` left
  per exception, the goal's task never ends (b_arith_e: 1199 goals
  waiting, not 932).
- The exception mask's PDSS bits 16-31 (`macro/pdss` 64-83) are mapped
  to PIMOS's (e-shoen.tex 818-841); bits 0-15 and -1 kept. Both systems
  report to the innermost shoen whose mask AND tag is not 0 (PDSS
  `shoen.c` 520-529).
- A `range_overflow` of `calculate_priority_from_*` is PDSS's
  `incorrect_priority` (16), read off the translated Info's built-in
  name.

**Runs.** A run of master 23166a547 (no change) from PROMPT.pkl already
differed from the 2026-12-10 pin: t_b_pri_s and t_g_logic MATCHES, prio
DIFFERS (`pimm.py` of 744e93049, guard `or` and the priority built-ins).
Against that run, the change moves only the programs it targets and
those that compile the shim (the shim is longer: +1.8M instructions each,
outcomes and words unchanged for the 14 check jobs): every other program
is identical on instructions, window and console. The MENDELS retape is
byte-identical (251 exchanges). Newly MATCHES: b_arith_e, b_logic_e,
b_pri_e, b_raise_e, b_raise_s, check_cnst, g_arith, get_cnst_e,
get_val_e, jnon_type, jnon_type_s, test_cnst, wait_cnst, wait_cnst_s,
and KLIC atomfunc. Moved but not matching:
- b_f_arith_e DIFFERS (`PIMOS`): every `*` is a float overflow or a
  division by 0.0, which give infinity in PIMOS (e-builtin.tex 509-561)
  and `floating_point_error` in PDSS.
- b_vector_e DIFFERS (`PIMOS`): `vector_element` / `set_vector_element`
  on `{}` is `illegal_input` at 1 (VPIM, the null vector), PDSS's
  `range_overflow`; two letters.
- b_code, b_code_s, b_code_e STOPS (`PDSS-only`): PDSS's
  `predicate_to_code` takes a module atom and gives its code as the
  vector `{Module, Name, Arity}`; PIMOS takes a module object.
- b_string_e STOPS (`model`) at `string_operation`'s exception; past it,
  PIMOS's `builtin_utility:substring/5` guards `string(S, ..)`, so a
  non-string is a reduction failure, not PDSS's `illegal_input`.
- b_f_func1_e (NOT-TARGET) DIFFERS; vecstr (KLIC) DIFFERS; s_kl1cmp
  STOPS at a reported `illegal_input` (the refused word is a code cell,
  tag 23h: the model's).
- g_diff STOPS: two non-atomic terms are "Illegal DIFF!!!" on the CSP,
  answered by an operator (e-builtin.tex 114-143); not modelled.

**Injections (OBSERVED 2027-01-01).** Model: `ref/pimm/exc_inject.py`,
each a change made in the running process only:

| injection | run on | outcome |
|---|---|---|
| noraise: exceptions refused, as before | b_arith_e, b_logic_e, b_vector_e | all STOPS (`add overflow`, `shift count -1`, `vector`) |
| wrap: an overflow wraps | b_arith_e | DIFFERS, line 2 `a*c*...` |
| kind: integer_overflow as illegal_input | b_arith_e | DIFFERS, line 2 `a*c*...` |
| shift: count taken mod 32 | b_logic_e | DIFFERS, line 2 `*bc*...` |
| wcst: wait_constant of a structure succeeds | check_cnst, jnon_type, wait_cnst | all DIFFERS (line 5, 7, 5) |
| getc: get_constant's failure refused | get_cnst_e | STOPS, `a goal failed inside a shoen` |
| strg: any two strings unify | get_val_e, atomfunc | get_val_e DIFFERS (line 7 `abcdef*h`); atomfunc NOT caught (its strings are equal) |
| gsub: guard subtract wraps | g_arith | DIFFERS, line 3 `...i**` |
| raise0: tag 0 refused | b_raise_e, b_raise_s | both STOPS, `raise with tag 0` |
| prio: priority out of range gives 0 | b_pri_e | DIFFERS, line 2 `ab**efghi` |

Shim: port injections (`PORT_INJECTIONS`, pinned in `port_injections`):
- `t_b_arith_e@newcode` (NewCode = [] passed on): STOPS, `listener: goal
  1: (nothing)`, the goal's task never ends.
- `t_b_raise_e@mask` (the PDSS mask passed on unmapped): STOPS, the
  first raise reaches the Listener, `Exception> range_overflow_at_arg1`.
- `t_b_pri_e@code16` (no `incorrect_priority`): STOPS, `Failure>
  b_pri_e: shoen_check/ 3` (the test's handler has no clause for 1).
- `t_b_raise_e@low`, re-observed on the edited shim: STOPS as before,
  `Failure> b_raise_e: shoen_check/ 3`.

**The pin (2027-01-01).** Re-pinned from `pypy3 -I
ref/pimm/oracle_suite.py --run ~/pim-checkpoints/PROMPT.pkl DIR --jobs
5` on the committed tree (all 138 and the 12 port injections), then
`--summary DIR`: DEADLOCK 25, DIFFERS 18, MATCHES 74,
MATCHES-NORMALIZED 3, STOPS 18. The scout run before the commit was
identical to it in every judged field for the 147 names both ran.
Against the 2026-12-10 pin the outcomes that moved are those listed
above; the 14 s_check deadlocks and the other shim programs only grew
(+1.8M instructions, the longer shim compiled), with the same outcome,
detail and output.

**`ref/native` against the change (read, not run).** Its body built-ins
already raise the same exceptions (`instr.rs` `int32`, `blt_exc`;
`docs/native_full_support.md` row 4) and it already unifies strings by
contents (`instr.rs` 1783). Two differences remain, left for its owner:
guard `subtract` still wraps (`instr.rs` 767-775) and `wait_constant`
of a structure is still refused (`instr.rs` 451). `fep_bridge.py` run
against the new pin would show the programs that pass through these
(g_arith, check_cnst, jnon_type(_s), test_cnst, wait_cnst(_s)) as DIFF.
