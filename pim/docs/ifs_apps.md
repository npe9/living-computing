# The IFS applications for PIMOS, run on the PIM/m model

*2026-11-26; rerun 2026-11-27 on master bc9a6dd3, after the KL1
floating-point merge (which added `set_constant` and the float
built-ins, the first sweep's two largest stops); three partial reruns
the same day, after model and runner changes (section 2).* Every application in the held ICOT Free Software tree
(`nonlocal/ifs`, `nonlocal/IFS_MANIFEST.md`) that was written for PIMOS,
run on the PIM/m reference model the way its own documentation says, and
sorted by what happened. This is triage: no model feature was added for
it. The product is the ranking of first stops (section 4): which missing
piece of the model, of PIMOS's environment or of the FEP stand-in would
let the most applications run.

The runner is `ref/pimm/ifs_sweep.py`, the rows (one per application,
with its procedure and its printed result) `ref/pimm/ifs_rows.py`, the
committed outcome of the last sweep `docs/ifs_sweep_results.json`.

## 1. The route

R8's and R9's (`pimos_roadmap.md` R8, R9): the PIMOS login prompt
checkpoint (`lockstep_shell.load`), forked once per row, each row's
files served as home files of that process only
(`longrun_ipl.add_home_file`; objects as `fep.FileData`, so `ls`'s pins
are untouched), and the lines its documentation types played into the
shell or the Listener (`lockstep_shell.play`). A row ends when the model
refuses an instruction, the FEP stand-in a request, the machine has
nothing left to run, or its instruction budget is spent.

What the runner adds to the environment, each OURS and each recorded in
the code where it is done:

- **The package work.** The prompt's task package is `pimos`, and PIMOS
  refuses to register a user's module there (`module registration
  error : pimos:: X` for every module of `pia_s2.exe`, `system.sav`,
  `mgtpv0`, `backet`, then `Load Failed`, OBSERVED). A user's login would
  have had its own package; every row that names no package itself has
  `setenv task:package=work` typed first (R8's and R9's package).
- **The collector on.** R7G's copying collector (`pimm_gc.py`) with a
  heap limit of 50M cells. The prompt's heap is 77.8M cells of 134.2M,
  most of it the IPL's garbage; the first collection is made at once and
  leaves 2,239,232 live cells (OBSERVED, from the prompt); the copy goes
  above hp first and back to the bottom next, so the limit must fit in
  the 56.4M cells above the prompt's heap. A first sweep had 130M: the
  first collection then came with no room for its to-space
  (`gc: the to-space is full`) or not at all (`heap full`), and 14 rows
  stopped on memory (OBSERVED, superseded). **40M for the rows that
  name it, since 2026-12-15** (OURS, the row's `heap_limit`): the to-space goes to the bottom only when hp - lo <= lo -
  base, and a collection asked for at the limit leaves both sides about
  L, so when the bottom loses by a few cells the copy goes above hp, near
  base + 2L, and the heap grows to 3L: past the 134.2M cells at 50M (the
  plain `heap full` of rodin, which lost by 2 cells, 49,995,918 against
  49,995,916, OBSERVED), inside them at 40M. The rows at 40M are named
  in section 9; the rest keep 50M and their pins until a re-sweep at 40M
  (not made: aya+alt, h907_nogc, dulcinea+alt and multialign_run end
  close to their budgets, so their pins would move). **40M for every row
  since 2026-12-27** (`ROW_HEAP_LIMIT`; the NEEDS-SIMPOS rows keep their
  committed runs at 50M).
- **Text in EUC.** Several archives keep their text in 7-bit JIS
  (rodin's INSTALL:61,101 asks for the conversion when the files go to
  the FEP); `jis_to_euc` does it, as the PSI's file transfer would.
- **Directories.** Files go where the documentation puts them: flat in
  the home, as a tree below it (`HOME>prog>compile>rodin.com`), or in an
  absolute directory the documentation names (`>sys>user>cgs>`,
  `>sys>user>MENDEL>`), with the listings PIMOS's wildcards read
  (`compile"Bel>*.kl1"`).
- **Two FEP services the stand-in lacks, in the runner only**:
  `fep#write_open` (202) with its putb, flush and close, the written
  bytes kept and compared with the printed results too (pia_s2 writes
  its alignment to `test.res`); `fep#beep` (113) on a window
  (mendels); and `fep#pathname` (221) on a directory device, which the
  shell's `cd` asks (cohlex; the answer `PSI::` and the path, as a
  file's, INFERENCE). `ref/pimm/fep.py` is unchanged. These were
  FepError stops in the first sweep, so each was a FEP stand-in gap,
  not the application's.
- **The directories on the way, wildcards, versions, `..` and 221 on a
  written file (2026-11-27), in the runner only**: 204 on the root `>`
  and on each directory on the way to a served one (`>sys`,
  `>sys>user`), each directory listing the directories in it (by name,
  no version: no period, a directory to `shell/utils/pathname.kl1`
  `is_directory_or_file/4`); 237 with any wildcard, the listing's
  entries that match it (`*` and `?`, a file matched without its
  version, INFERENCE; fep.py serves `*.*` only, as the FEP tapes pin);
  a served file opened by its listed name with `.1`; a `..` node in a
  204 path resolved (INFERENCE that the FEP resolves it); and 221 on a
  file the runner's 202 opened, `PSI::` + the path + `.1` (the request
  as on a read file, `bios/fep_module/file_dvc.kl1` device_io1 318-321,
  which every open's device reaches; the new file's version 1,
  INFERENCE). The shell expands a wildcard from the root: for
  `compile(["*.mac"])` in `>sys>user>pmpsi>cohlex` it opens
  `directory(">", normal(Dir,_,_))` and asks `listing("sys", S)`, then
  each directory down the path (`pathname.kl1` 183-189, `checkNode`
  254-283), so a root the FEP refuses fails that unification inside
  the shell's task (cohlex and dulcinea, OBSERVED: their `a goal failed
  inside a shoen`, section 4). Each OURS (`install_listing`,
  `install_write_files`), checked without a checkpoint by `--check`
  (`services_check`, section 8).
- **The Listener's take, typed out.** In the first sweep every `take`
  typed at the Listener stopped at `set_constant` (OBSERVED 2026-11-26;
  the instruction is on master since the float merge, and in the rerun
  no take stops there: each `+alt` row now meets the same stop as its
  plain row, or the budget, except rodin's and h907_nseq's, section 4).
  Such a row has a second
  try (`NAME+alt`): the command file's commands typed one by one at the
  Listener (`{TAKE file}`, `expand_take`; a take inside expanded too, a
  last command without its full stop given one). Two variants first
  tried the files at the shell; the shell reads a command file line by
  line, so a command spread over lines is a `*** Syntax Error ***`
  (OBSERVED, superseded).
- **A line typed in the application's own window (2026-11-28, in the
  runner only).** `fep.Fep.idle` answers the lowest-numbered window
  holding a line request, the shell's; a typed line marked `{WINDOW}`
  goes instead to the newest window the row's run created (FEP
  `create_window`, 104) that holds one (`install_window`). gdcc's query
  is so marked: `gdcc:go` opens "the GDCC shell window" (README:41-50),
  a Listener of its own (`Shell/gdcc.kl1` 20-21), and the query typed
  in the shell's window was the shell's syntax error (section 4).
- **A row serving a mended file (2026-11-28), and second names.** No
  plain row edits a file. One variant, `ldlib_mended`, serves ldlib's
  `src/util/misc.kl1` with a stray `1w` at the start of a comment line
  removed (row `mend`, each text found exactly once; section 4); the
  plain ldlib rows keep the archive's stop. `pmonitor+alt` serves
  `chart_ctrl.kl1` as `chart_ctl.kl1` too, the name the release's own
  `pm_kl1.com` compiles (as aya+alt serves `ayaparse.k1l` as `.kl1`;
  each OURS in `ifs_rows.py`).
- **Files from a second archive (2026-11-30).** A serve entry may name
  another archive: robot and p_chal are GDCC programs, and GDCC's held
  objects and command files come from row gdcc's archive beside theirs
  (p_chal's `shell.com` loads them from `>sys>user>ksatoh>gdcc`, where
  they are served). OURS, the rows' only.

## 2. Outcomes

- **RUNS-MATCHES**: ran to the end and printed what the documentation
  prints (compared without white space, in the window and in the files
  it wrote).
- **RUNS-DIFFERS**: ran to the end and printed something else.
- **RUNS-NO-ORACLE**: ran to the end; the documentation prints nothing to
  compare with.
- **STOPS / STOPS(float)**: the first stop named. A refused floating-point
  operation is marked STOPS(float); floating point is on master since
  the float merge. mssd (a NEEDS-OTHER row, since the second partial
  rerun) and mmi (STOPS(float), since the fourth) had a `float:` stop,
  a float built-in waiting on an unbound input with no stub; since the
  float stubs (2026-11-30) no row has.
- **BUDGET**: still running, without an error, when its instruction
  budget was spent.
- **NEEDS-SIMPOS**: the application has an ESP half that runs on the
  PSI under SIMPOS (its window, its user interface); the KL1 half was
  run where it could be, and its stop is still recorded.
- **NEEDS-OTHER**: a UNIX client, a program not held, a damaged archive.

The rules, in order (`ifs_sweep.py` header, CLASSIFY): a memory shortage;
a refused instruction (float if it names floating point); a FEP error; a
model failure; the window's first error line (`!ERROR!`, `Illegal`,
the shell's and the Listener's syntax errors, `Module not found`,
`Load Failed`, `unable to open`) as `missing:` or `compile:`, and the
Listener's report of a goal's failure (` Failure>`, since 2026-11-28)
as `failure:`, the application's own; the
budget; else the printed values. A row's `ignore` patterns skip errors
its documentation shows as expected (MGTP's manual order compiles
`otter` before the module it calls).

Counted once per application (46 rows that are no other row's variant;
the `+alt` rows and the variants `h907_nogc`, `h907_shell`,
`multialign_run` are second tries; `ldlib_mended` too). The rerun of
2026-11-27, with its partial reruns to 2026-11-28, beside the first
sweep's counts:

| Outcome | Natively, placed (2026-12-27) | The ` Error>` rule (2026-12-04) | After E1 (2026-12-04) | Applications (2026-11-30) | First sweep (2026-11-26) |
|---|---|---|---|---|---|
| RUNS-MATCHES | 1 (`h907_nseq`; and three second tries: `aya+alt`, `multialign_run`, `p_chal_gdcc3`) | 0 | 0 | 0 | 0 |
| RUNS-DIFFERS | 4 (`mgtp`, `mgtp_tarZ`, `mgtp_n`, `gdcc`: each explained below) | 5 | 5 (+ `mgtp_n`: `Result = unsat` but `Ncalc = 31`, the manual's 18; `h907_nseq`: nothing printed after `ns(50).`, 1,008 goals waiting) | 3 (`mgtp` and its second archive `mgtp_tarZ`; `gdcc`, a power printed `^`) | 2 |
| RUNS-NO-ORACLE | 8 (+ `laputa`, `dpool`, `mmi`) | 3 (`mmi` now STOPS) | 4 (+ `mmi`, `robot`) | 2 (`objects`: all 16 held objects load; `multialign`: `load.pia` takes, `Load Succeeded`) | 1 |
| STOPS | 5 (`aya`, `dulcinea`, `ldlib`, `p_chal`, `ppss`: each the archive's own, below) | 10 (+ `mmi`: `failure: Error> multiply_keyed_bag`) | 9 (+ `laputa`, `rodin`, `dulcinea`: memory; `ppss`, `colodex`: model) | 4 (`aya`, `dpool`, `ldlib`, `p_chal`) | 10 |
| STOPS(float) | 0 | 0 | 0 | 0 (`mmi` until the float stubs, 2026-11-30) | 2 |
| BUDGET | 0 | 0 | 0 | 9 (`laputa`, `ppss`, `colodex`, `rodin`, `mgtp_n`, `h907_nseq`, `dulcinea`, `robot`, `mmi`) | 1 |
| NEEDS-SIMPOS | 23 (not rerun) | 23 | 23 | 23 (20 of them undetermined: budget spent while compiling) | 23 (10 undetermined) |
| NEEDS-OTHER | 5 | 5 | 5 | 5 (robot and p_chal now run) | 7 |

**The sweep on the native emulator, 2026-12-27.** `ref/native/
ifs_native.py` plays the rows on `ref/native` (section 7). On one PE it
starts from the same prompt checkpoint and is the reference model
instruction for instruction: dpool, mgtp, gdcc and ppss run the same day
on both are identical (instructions, stop, window, written files;
OBSERVED), and rodin, rodin+alt, rodin_run, colodex, colodex+alt, robot,
ldlib_mended and mmi give the instruction counts committed from
`pimm.py`. The 23 rows outside NEEDS-SIMPOS took five minutes, against
hours. Every run row but those 23 was rerun with the final build; no
such row is left at its budget. The 23 NEEDS-SIMPOS rows are as they
were (their first stops are for the SIMPOS work, section 6). What
changed:

- **Placed on their PEs** (the rows' `pes`; OS threads, so counts and
  whatever depends on the schedule differ from run to run). A row's PEs
  are those its documentation or its query asks for.
  - `h907_nseq` (51 PEs: `ns(50)` takes nodes 1 to 50, mgtpNS7.kl1
    5-10): **RUNS-MATCHES**, the AITEC log's `Number of Failed Branches =
    43782`, `Number of Models = 0`, `unsat`, in 64,076,939 reductions
    (the log: 64,089,346). `h907_nogc` and `h907_shell` the same. The
    one-PE runs that ended with nothing printed had no node 1 to 50
    (INFERENCE that this is why).
  - `p_chal_gdcc3` (16 PEs, `gear(16, ..)`): **RUNS-MATCHES**, all ten
    values of README:98-107; its one-PE `out_of_bounds_at_arg2` was the
    missing 15 PEs, as inferred on 2026-11-30.
  - `mmi` (16 PEs, README:25-26): demand generation runs and `10.` ends
    it; the one-PE `multiply_keyed_bag` stop was the missing PEs. It
    needed floats sent between PEs (both N-PE models refused them;
    VPIM's `case AtomicGrp(): /* ATOM, INT, FLT */`, HELD-SOURCE).
  - `multialign_run` (16 PEs; README:136's machine had 256):
    **RUNS-MATCHES**, `Count = 33` and `Energy = -19749` (DOC.pia:61-62),
    in 12,982,336,310 reductions for the whole session where DOC.pia:122
    prints 12,963,187,445 for the goal; 57 minutes on 4 cores. The
    22 aligned sequences written to `test.res` are DOC.pia's, character
    for character, and so are the ten iterations the window's print length
    shows (OBSERVED).
  - `dpool` (3 PEs): its ten rounds run and print a `data` line each.
  - `mgtp_n` (6 PEs): `Result = unsat`, below.
  - `rodin_run` (8 PEs, USAGE:58): the four phases and its Verilog file,
    after **a bug of ours**: on 8 PEs PIMOS reported ` *** Deadlock
    occurred. [unify(HOOKo,VOID)]` for `vhdl_prep: check_and_bind` in 1 of
    2 threaded runs and in all 5 deterministic schedules tried. The
    N-PE models bound a variable reached through a marked path (MRB on)
    without marking its value, so the variable's other, unmarked
    reference took a shared list for its own, and the detection saw a
    deadlock that was none. Now the value's MRB is the OR of the two
    (HELD-SOURCE: VPIM f_IfSuccessActUnifyWithPtrMRBX, PDSS `unify.c`):
    the schedules 1 and 2 that reported it end with the file written
    (OBSERVED). `pimm.py`, one PE, still leaves the value unmarked, with
    the Bluespec core: section 9.
- **`aya+alt`: RUNS-MATCHES**, the primes 2 to 19 of doc/INSTALL:55-63.
  Its memory stop, and dulcinea's, was the 1,001-cell string copied by
  each set_string_element inside one goal (section 9): the collection is
  now asked for 20M cells before the limit for those rows (the row's
  `heap_insurance`, OURS, the runner's; VPIM's is 4,096).
- **`laputa` compiles to its end**, 3,285,387,504 instructions, no error.
- **`dulcinea`**: after its `cd"rosi"` the Listener names files `PSI::>..`,
  as 221 answered, and `rosi>Compile` loads the `save>metalib` the run
  itself unloaded: both now served (`plain_path` and the written files
  read back, OURS). Then its own stop: `install.com:11`'s
  `take"Compile" ; dfp(soc2).` runs `dfp(soc2)` BEFORE the taken file
  (PIMOS 3.6's take only queues the file's commands, HELD-SOURCE
  `debugger/listener/reader.kl1` 65-85), so soc2 is compiled into the
  package bel and `soc2:: f` is undefined. `dulcinea+alt`, the same
  commands typed in order, compiles every directory with no error and
  unloads all seven packages.
- **`ppss`**: a merger's input met a variable goals wait on, now VPIM's
  f_Unify_MGHOK_HookGrp_Sub (section 4). It then stops in its own
  output: its `melt_list` (src/ioutil.kl1) ends a wrapped list with a
  bare `[]`, and PIMOS 3.6's printer wants `atom([])`
  (`utility/ioutls/uparse.kl1` 249): `illegal wrapped term`. Its README
  names PIMOS 2.502 (INFERENCE that 2.5 took it). **`ppss_mended`
  (2026-12-30): RUNS-NO-ORACLE**, README:53-66's three steps to their
  end. The variant wraps the tail with the file's own `melt_and_wrap`
  (ioutil.kl1:78, one call renamed, OURS): `[]` becomes `atom([])` and a
  list `list(..)`, 3.6's form (uparse.kl1 249-258); the read side needs
  nothing (`unwrap_list`'s otherwise clause, 44-45). `andor_top:go`
  writes `-TEMP-.KL1` (compute and cycle, OBSERVED), it compiles, and
  the goals `compute:compute([1,2,3],Z)` and `cycle:cycle(20,Z)` (OURS:
  README names none) print every world: 2, 20 and 90 (Y*Y + Y^4 for Y
  in the list), and cycle's five, `{[stop],[256,stop]}` and the four
  through 16 and 15 or 17, each checked by hand against the `.ar2` text.
  The plain row keeps the archive's stop.
- **`ldlib_mended`**: the two files that refuse are the two that say
  `:- with_macro loop, klib.` in that order (tsrtc_8p, tsrtc_15p); every
  other sample using both names `klib, loop` (tpm_torus:6, tpm_mesh:5).
  PIMOS 3.6 applies a with_macro list's macro modules one after another
  in the order named, each followed by its supers (HELD-SOURCE,
  `library/compiler/driver.kl1` getAllCodes 1694-1700, callExpandMacro
  1148-1154, `end` reversed in epilogue 1646-1651); in `loop, klib`
  order loop's `&res0` reaches pimos's implicit macro undeclared
  (`implicit.mac` 556-558). **Since 2026-12-30 the variant turns the two
  lines round as well (OURS; the plain rows serve the archive as held):
  RUNS-NO-ORACLE**, `compile_all` ends `Compilation(s) Succeeded`, all
  of INSTALL:11-24 (208,714,427 instructions on ref/native).

**The RUNS-DIFFERS, each a documentation or schedule difference:**

- `gdcc` prints `X^2 = X` where README:56 has `X**2 = X`: the `^` is in
  the held solver's own printer (`Alg/poly_filter.kl1` 159,
  `putb("^")`), so v3.0 as shipped cannot print README's form
  (HELD-SOURCE). The two answers come in the other order: the same
  order on 4 PEs under three random schedules (`ifs_native.py --pes --n
  4 --det 2, 3, 4`, OBSERVED 2026-12-30), so it is v3.0's own, not the
  schedule's. INFERENCE: README:37-56's example was written for v2.5
  (Change Log README:18-20: v2.5 Aug 1992, v3.0 Apr 1993, "Revision of
  ... Algebraic constraint solvers") and kept, `**` and order with it;
  v3.0's Manual.tex prints no answer for this example to compare.
- `mgtp_n` prints `Ncalc = 23` or `Ncalc = 18` (INSTALL.j:107's) from run
  to run on 6 PEs: 18 in 1 of 8 runs, 23 in 7 (OBSERVED; reductions 413,805
  then, the print's 385,832). The step at which unsat is seen depends on
  the schedule (`ref/pimm/m6_mgtpn.py`), so the printed value is one of
  its outcomes. The committed run is the last made, not chosen.
  Under 20 randomized schedules (2026-12-31, `ref/native/mgtpn_schedules.py`,
  `ifs_native.py --pes --det 2..21`): Result = unsat in all 20; Ncalc 18 in
  6, 21 in 4, 23 in 3, 26 in 1, 28 in 5, 33 in 1; seed 18 prints Ncalc 18 at
  385,326 reductions, the print's 385,832 (0.13 % fewer). No schedule
  gives INSTALL.j's Delta entry for entry (at most 16 of its 18 (node,
  number, term) entries; 8 to 11 at Ncalc 18; 16 to 18 of its terms in
  every run): which worker numbers which candidate first is the
  schedule's too. So the model reaches the printed run's values.
  Owner decision 2026-12-31 (relayed by the lead): a value counts as
  matched when some seeded model schedule prints it, labelled
  "schedule-dependent, matched under seed N" (`ifs_sweep.py` CLASSIFY
  `schedule`; a row's `seeded` key, value -> seed; the seeded run's
  summary committed in `docs/ifs_seeded_results.json` by `ifs_sweep.py
  --seeded`). The row's fields since: `Result = unsat` matched (the
  committed run); `Ncalc = 18` schedule-dependent, matched under seed
  18 (re-run 2026-12-31: Ncalc 18, 385,326 reductions, the window's
  tail byte-identical to the first seed-18 run); `Delta` differs: it is
  now a printed value too, elided as INSTALL.j:110-129 prints it (each
  entry's first term, in order; `…` for the omitted second term), and
  no seed of 2..21 prints it entry for entry (seed 18: 10 of 18 (node,
  number, term) entries, 16 of 18 terms; the committed run: Ncalc 23).
  So the row stays RUNS-DIFFERS, on Delta alone. (`mgtpn_schedules.py`
  read every term as `p` until 2026-12-31, its table's `terms 1 of 18`;
  mended, the counts above are the mended table's.)
- `mgtp` (and `mgtp_tarZ`, the same code): the right models, and more
  reductions than manualE.tex 235 prints: 19,186 for 18,759. The excess
  is the same share at each size of the manual's table that was run (N =
  6, 7, 8, 9: 19,186, 83,859, 393,914, 1,935,385 for 18,759, 82,011,
  384,567, 1,889,067; 2.3, 2.3, 2.4, 2.5 %), so it is a cost per step of
  the search and not a fault met once. Its KL1 code alone reduces
  17,696 times (R9); the rest is the merger's unifier goals, which the
  model counts as reductions. The reference counts that work too: VPIM
  charges a unification with a merger's hook one reduction a cons cell,
  "the same as merge/3 written by the user" (HELD-SOURCE, `vpim.tar.Z`
  `functions/f_reduce_merger_unify.psl.c` header, the resource taken at
  326, 1099, 1532), checked 2026-12-30. So counting the merger is not by
  itself the difference; how many units each merged element costs may
  be (VPIM one per cons cell, the model one per unifier goal), or the
  manual's compiler's code. Counted 2026-12-31
  (`ref/pimm/mgtp_merger_tally.py`, the row on ref/pimm, the mergers
  of the query's shoen): 745 vectors bound to merger inputs (1,490
  elements), 80 cons cells, 1,490 inputs closed, 1,490 unifier goals,
  so 17,696 of KL1 (R9's figure again) and 1,490 of unifier goals make
  the printed 19,186. VPIM's charge on the same work (one a vector,
  f_Unify_MGHOK_VECT 1532; one a cons cell; one a closed input,
  f_Unify_MGHOK_NIL 326) gives 20,011; a user-written merge/2 and
  merge/3 (one a vector, one a cons, one [] a two-input merger) 19,266;
  no charge 17,696. The manual's 18,759 is 1,063 over the KL1 and
  matches none of them: the difference is not in how the merger is
  charged under any held rule, but in what is merged or reduced (the
  manual's PIMOS and compiler, INFERENCE: manualE.tex names neither).

The Listener's ` Error>` rule (2026-12-04, owner: "do your
recommendation"; `ifs_sweep.LISTENER_ERROR`): the Listener's report of
an exception PIMOS detected in a goal, ` Error> ID`, `Info>`, `Data>`,
then `!! Exception` (held PIMOS `debugger/listener/exception.kl1`
437-442), is the application's own failure, STOPS(failure: TEXT), as
`Failure>`, `Raised>` and `Exception>` already were. Every row was
re-checked against it: from the committed summary, whose saved window
is the whole window for every row but mgtp_n, ldlib, ldlib_mended,
rodin, dulcinea, dulcinea+alt and objects; from the E1 runs' full
windows for the first six (and every other E1 row); ldlib and objects
rerun under PyPy for theirs (no ` Error>` in either; objects ended at
72,385,608 instructions this time, not the pinned 72,652,650, so its
summary was not replaced). Only mmi moved: RUNS-NO-ORACLE to STOPS,
`failure: Error> multiply_keyed_bag Info>
tried_to_get_nonexistent_element Data> getp(pe= 0,...)`, after its
`main:go` and the first menu answer `0.`. The `10: Command not
found.` after it is no rule: the runner's next line `10.` reached the
exception's own prompt, whose catch-all (exception.kl1 696-698) hands
it to `listener_sub_command:do` (`sub_com.kl1` 47-48), which prints
that and redisplays the report (` !! ---------`, exception.kl1 35-39);
it answers a typed line, not a goal, and always follows a report
already counted.

The no-return rule (2026-12-31, the owner's decision relayed by the
lead: "a typed goal that never returns should count as STOPS
everywhere"; `ifs_sweep.no_return`, CLASSIFY in its header): a run
that ends quiet (`nothing left to run`) with no error, whose last typed
goal never came back to its prompt, is STOPS(no return: LINE), not
RUNS-NO-ORACLE. Read from the window's end: it ends at output, not at
a prompt (`[N]`, `Shell>>`, an application's own); or at the
Listener's `[N]` with N below its typed lines + 1, read only when no
`take` is among them and less the lines a row declares its
application reads (`app_read`: mmi 2, helic2_drs 5, helic2_cui and
helic2_cui_manual the debate's 31, primer_window 1, primer_sample6 2,
primer_sample10 4). Every row was re-classified from the committed
summaries. Moved: rlrpar and rlrpar_20 (`ifs_uncovered.md`),
RUNS-DIFFERS (by the OURS check `OCTREE =`, now dropped) to STOPS(no
return). No sweep row moved. Looked at and not moved: aligndp,
alignsa, laputa, lsirout, mssd and multialign+alt end at `Shell>>`;
mendels at `Shell>> package>>`; dulcinea and dulcinea+alt at the
application's own `dul:[N]%`, waiting for input the documentation
stops giving (owner decision 2026-12-31: it is the application
waiting for input, not a stop; the rows declare it, `own_prompt`, the
prompt install.com:1 sets with `prompt("\p:[\!]% ")`, and the bare `%`
left NO_RETURN_PROMPT, which held it for these two windows alone;
dulcinea+alt's outcome reads `- (waits at its own prompt dul:[49]%)`,
dulcinea's stays its `soc2:: f` stop); ppss,
p_chal_normon and alignga stop first at the Listener's report; the
rows with a `take` (h907_nseq, colodex, ldlib, rodin, ...) end at a
fresh prompt and are not counted. Not seen by it: a goal that never
returns inside a `take`'s file, or a sweep row's last goal that prints
nothing when a `take` came before it.

Injections for the two decisions of 2026-12-31 (OBSERVED; `ifs_sweep.py
--check`'s own, pinned, each reported for exactly its row): `seed 18's
Ncalc altered (mgtp_n)` (the committed seed-18 window made to print
Ncalc = 21) -> mgtp_n, `Ncalc = 18: differs`; `own_prompt dropped from
dulcinea+alt` -> dulcinea+alt, STOPS(no return); `an entry of mgtp_n's
elided Delta altered` (`((1,3,` made `((1,9,`), the archive lookup ->
mgtp_n. In the code (a backup restored with cp and cmp): the seeded
branch taken out of classify fails `--check` on mgtp_n alone; the
own_prompt test taken out of no_return fails it on dulcinea+alt alone
(`no return: unload:package(dul,"save>dul").`; dulcinea stops first at
its error); `ifs_uncovered.py --check` passes in both.

After E1 (docs/speed_e1.md, 2026-12-04):
- **The nine BUDGET rows and their variants** were run again under PyPy
  with `--budget` 1G or 3G. Each ended before its budget. The
  instruction counts are in section 3, and the row budgets in
  ifs_rows.py now sit above those ends.
- **Five of the second tries moved too:**
  - `h907_nogc` and `multialign_run` stop at memory;
  - `h907_shell` runs to its end with nothing printed (RUNS-DIFFERS);
  - `ldlib_mended` stops at `!ERROR! invalid macro argument`;
  - `aya+alt` stops at memory.
- **`h907_nseq+alt`** keeps its 150M budget and its pinned stop.

No row stops at `set_constant` or at a float built-in any more: of
the 14 behind set_constant and the 5 behind float, 9 now spend their
budget compiling (ppss, colodex, rodin, aligndp, celplace, examds,
gog_kl1, logisim, seqanal), 4 stop at `wait_value on a structure`
(ldlib, dulcinea, consort, desq, which were their "next" stops; with
kappa_p, as before, it is now the largest first stop, 5), and the
other 6 meet new stops: mmi a second PE,
h907_nseq `get_heap_size`, gdcc a Listener syntax error on its
documented query, editalign the FEP socket request, pmonitor its
missing `chart_ctl`; multialign's take now loads `pia_s2.exe` and ends.

**Partial rerun, 2026-11-27, after `wait_value` on modules and
`get_heap_size` on one PE** (`ref_wait_value.py`; section 4). The ten
rows pinned at the two stops removed were rerun from a rebuilt
checkpoint (`--run ... kappa_p ldlib ldlib+alt dulcinea dulcinea+alt
consort consort+alt desq desq+alt h907_nseq`, 350 s ten at a time) and
merged into the committed summary (`--summary --update DIR`); a model
stop ends a run, so no other row can change. What the five met at
`wait_value`, OBSERVED with each pair logged from a private copy: a
module against the integer 0 or an atom, at a macro file's load (every
pair a module `{27h, ...}` and `{00h, 0}` or `{02h, atom}`, 1 to 4 per
row), so the guard fails and the next clause is taken, as VPIM does.
Their next stops: ldlib `wait_value of a variable with itself` (after
the library's modules compile, at `xia.mac`), dulcinea `a goal failed
inside a shoen` (at `compile["rosi>meta>Copy>*.kl1", ...]`, past
`meta.mac`), consort and desq the FEP `pathname` request (221) on
`unload([bignum_macro],"kl1>bignum_macro")` after both macro files
load, kappa_p the budget (compiling, past `isch.mac`, 60M; now
undetermined); h907_nseq passes `get_heap_size` and stops at the next
built-in, `set_heap_alert`. The outcome counts do not change (STOPS 8,
NEEDS-SIMPOS 23); the undetermined are 21.

**Second partial rerun, 2026-11-27, after `wait_value` of a variable
with itself, `enqueue_goal_to_processor` on one PE and
`set_heap_alert`** (`ref_node_alert.py`; section 4). The eleven rows
pinned at the three stops were rerun from the same prompt checkpoint
(`--run ... mgtp_n h907_nseq h907_nseq+alt h907_nogc h907_shell aya+alt
multialign_run ldlib ldlib+alt mmi mssd`, eleven at once, 1,347 s,
aya+alt the last) and merged with `--summary --update`; `mgtp` run
apart with the changed model repeats its committed run exactly
(26,598,077 instructions, 21,497 reductions), not merged. Their next
stops: the four H9-07 rows `enqueue_goal_with_priority` of 12
arguments; mmi the guard `list` (23:E3); ldlib and ldlib+alt the
window's `!ERROR![misc.kl1@0] *** Syntax Error ***` (there before,
behind the model stop, which the rules take first: not examined),
compiling on to their 80M budget; mssd `b_floating_point_multiply`
waiting on an unbound input with no stub (a `float:` stop; the row
stays NEEDS-OTHER); mgtp_n, multialign_run and aya+alt their budgets
(150M, 60M, 400M; aya+alt past `ayagen.kl1` into `cllib.kl1`). Counts:
STOPS 7, BUDGET 5 (mgtp_n), the rest unchanged; the undetermined are 22.

**Third partial rerun, 2026-11-27, after `enqueue_goal_with_priority`
of more than 11 arguments, the guard `list`, the model's
`unification_failure` and the runner's directory and written-file
services** (`ref_prio_list.py`; `--check`'s `services_check`; sections
1 and 4). The twelve rows pinned at the four stops were rerun from the
same prompt checkpoint (`--run ... h907_nogc h907_shell h907_nseq
h907_nseq+alt dulcinea dulcinea+alt cohlex consort consort+alt desq
desq+alt mmi`, twelve at once, 1,256 s, the two 400M rows the
last) and merged with `--summary --update`. The runner's changes reach
every row, so the rows that could meet them were looked for in the
lines each row types and the command files it takes (no model run): a
wildcard, a `..`, a `cd` or an absolute path; beyond these twelve only
gdcc (a `*` in its query, not a path) and gog_kl1 (absolute file names,
no wildcard; INFERENCE, from its committed run, which spent its budget
compiling and so never met the root's refusal: the shell walks from
the root for a wildcard only) have one, so no other row was rerun. The
rerun ran at 9d7bfb79. (`unification_failure` came after it; a model
stop ends a run, and the only rows that met it are cohlex and
dulcinea, which no longer do.) Their next stops: h907_nseq, h907_nogc
and h907_shell run the query `main:main(50,ns,A)` to their budgets
(150M, 400M, 400M), past the 12-argument goal; h907_nseq+alt too, its
stop now the window's first error, the shell's `*** Syntax Error ***`
on the `take("Nseq")` typed before the Listener (there since the first
sweep, behind the model stop); dulcinea and dulcinea+alt compile past
`rosi>meta>Copy`, `Share` and `Common`, unload `metalib` and are in
`Bel>belief.kl1` at 150M; cohlex compiles `layout1.mac` and is in its
86 `.kl1` files at 60M; consort, desq and their +alt rows unload
`bignum_macro` and `long_macro` and compile on, in `c_util.kl1` at 60M;
mmi, past `list` after `" Now intializing DIS?? "`, meets
`enqueue_goal_to_processor` of 13 arguments with the node unbound
(section 4). Counts: STOPS 5, BUDGET 7 (h907_nseq, dulcinea),
NEEDS-SIMPOS 23 (20 undetermined); the undetermined are 27.

**Fourth partial rerun, 2026-11-28, after the one-row stops of
section 4** (`clause_info`, `Goal@node(P)` of 13 arguments waiting,
null vectors, `ref_ifs_stops.py`; the runner's `{WINDOW}` line, the
`ldlib_mended` variant, pmonitor+alt's second name and the `failure:`
rule; section 1). The rows pinned at those stops were rerun from the
same prompt checkpoint (`--run ... ldlib_mended gdcc dpool mmi
pmonitor+alt`, five at once, 462 s) and merged with `--summary
--update`; each run repeats an earlier one of the same code exactly
(instructions, stop and window: dpool 14,822,099, mmi 34,859,172,
pmonitor+alt 60,000,001, gdcc 44,536,540). ldlib and ldlib+alt are not
rerun: the archive's stop is theirs. aya stays at its missing
`ayaparse`, decided misnamed (section 4). The new first stops: gdcc
answers the documented query (RUNS-DIFFERS: `X^2 = X` for README's
`X**2 = X`, the two answers in the other order); dpool the application's own failure on one PE (its query
asks for nodes 1 and 2); mmi `b_floating_point_multiply` waiting with
no stub (STOPS(float)); ldlib_mended and pmonitor+alt their budgets.
Counts: RUNS-DIFFERS 3, STOPS 3, STOPS(float) 1, the rest unchanged;
the undetermined are 27 (ldlib_mended and pmonitor+alt are second
tries).

**The GDCC programs' rows, 2026-11-30** (section 4): robot, p_chal and
p_chal_gdcc3 run from the same checkpoint (`--run ... p_chal_gdcc3
robot p_chal`, 720 s) and merged. robot BUDGET (150M), p_chal STOPS at
the model's `processor_profile`, p_chal_gdcc3 at the model's refusal of
`set_vector_element`'s exception. Counts: STOPS 4, BUDGET 8, NEEDS-OTHER
5; the undetermined are 28.

**processor_profile and FEP 120/124, 2026-11-30** (owner's decision,
"go"; section 4): the model's `processor_profile` (ref/pimm/pimm.py,
`ref_ifs_stops.py`) and the FEP stand-in's 124 and 120 (fep.py,
`ref_scsi.py`). p_chal, gdcc, robot and p_chal_gdcc3 rerun (`--run ...
--jobs 4`, 1,092 s), p_chal again after PIM/m's record sizes (416 s),
and a new second try `p_chal_normon` (334 s); merged. p_chal goes past
`processor_profile` and STOPS at the FEP: rmonitor's meter is a PSI
program (601 `paragraph##performance_meter`) the stand-in lacks.
p_chal_normon (shell.com typed without `rmonitor &`, OURS): GDCC's
window placed and sized (124, 120), then GDCC's own `Raised>`
`Nonexistent package (simplex)` (v2.5 against v3.0). gdcc, robot and
p_chal_gdcc3 unchanged (same stop, same instruction counts). Counts
unchanged: STOPS 4, BUDGET 8, NEEDS-OTHER 5.

**The float stubs, 2026-11-30** (owner's decision, "go": revise the
stub table; section 4): `asm/pimm_stubs.py` FLOAT_FORMS gives the 35
float body built-ins waiting stubs, after the 83 earlier ones (118
stubs, 397 cells), on both models. The link and prompt checkpoints were
made afresh with the new table (the link's heap 73,594,186 cells and
the prompt's 8,595,408 instructions, both as before). mmi and mssd
rerun from the new prompt (`--run ... mmi mssd --jobs 2`) and merged:
mmi no longer stops at `b_floating_point_multiply` (34,859,172
instructions before) and spends its 80M budget, its window still at
`" Now intializing DIS?? "` (BUDGET, undetermined); mssd no longer
stops there either (50,539,275 before), compiles past `main5_p` into
`calcH5` and spends its 60M budget (NEEDS-OTHER, undetermined).
Counts: STOPS(float) 1 -> 0, BUDGET 8 -> 9; the undetermined are 30
(28 before, by `--report`).

**rmonitor's meter and set_vector_element's exception, 2026-11-30**
(owner's decision, "GDCC defaults stand"; section 4): fep.py serves 601
`paragraph##performance_meter` (OURS, after its held ESP half,
`src_util/pmeter/rmonitor.esp`), and the reference model reports
`set_vector_element`'s exception to the shoen (Info in PIM/m's firmware
format, `kernel/builtin/excpt_tbl.kl1`). p_chal, p_chal_gdcc3 and
p_chal_normon rerun (`--run ... --jobs 3`, 543 s). p_chal passes the
meter, meets GDCC's `Raised> 'Nonexistent package'(simplex)` as
p_chal_normon does, and STOPS in PIMOS's profiler at `string index -1`
(33,103,607 instructions); p_chal_gdcc3 now ends in the Listener's
` Exception> out_of_bounds_at_arg2` in `std_block:code_divide_local/4`
(73,190,239); p_chal_normon unchanged (32,993,053). Counts unchanged:
STOPS 4, BUDGET 9, NEEDS-OTHER 5.

**processor_profile's records as VPIM installs them, 2026-11-30**
(owner's decision, "Do recommended"; section 4): the model copies,
initialises and terminates the records as VPIM's firmware does.
p_chal, p_chal_gdcc3 and p_chal_normon rerun (`--run ... --jobs 3`,
551 s) and merged: p_chal past `get_time1/4`, STOPS at `string index
6` in the converter's `gc/4` (33,104,046 instructions); p_chal_gdcc3
and p_chal_normon unchanged (the same stops and instruction counts).
p_chal_gdcc3 is now a deferred multi-PE row (owner), its pin the
one-PE stop. Counts unchanged: STOPS 4, BUDGET 9, NEEDS-OTHER 5.

**processor_profile's terminate moves the index, 2026-11-30** (owner's
decision, "Yes to all"; section 4): idle's index moved by 1, local_gc's
by 2, past the stop terminate writes (INFERENCE from PIMOS's reader;
VPIM does not move it). p_chal rerun alone (`--run ... p_chal`) and
merged: past `gc/4`; the run then reaches p_chal_normon's stop, the
Listener's `Raised> GDCC Shell internal errors Data> 'Nonexistent
package'(simplex)` and its `!! Exception (16 msec)?` prompt, with
rmonitor's meter still re-arming its alarm, until the runner's guard
(`100 alarms in a row with nothing else to do`, OURS) ends it at
33,635,274 instructions. That guard is not a model gap: classify()
reads it, with an error in the window, as `nothing left to run`
(`ifs_sweep.py` ALARM_GUARD; rule confirmed by the owner
2026-11-30, in-session), so p_chal STOPS at that `failure:`, as
p_chal_normon does. No model or float stop is left in the summary.
Counts unchanged: STOPS 4, BUDGET 9, NEEDS-OTHER 5.

**Before 2026-12-27 no application matched its printed result**
(superseded above). MGTP/G (No.22) runs to
the end and prints the four 6-Queens models, all of them and each
correct, with 21,497 reductions where the manual prints 18,759; R9
(`pimos_roadmap.md`) explains 3,801 of the difference (our merger
stub's runs) and has no source for the rest. The sweep's mgtp row
repeats R9's run exactly (26,598,077 instructions, 21,497 reductions,
OBSERVED with the collector on), so the collector changes nothing there.
The nearest to a match are past the first stop: `multialign_run`
(No.75) loads the held `pia_s2.exe`, takes the documented query
(DOC.pia:27-60) and writes the start of its output file (`test.res`:
the sequences,
`Cut_ratio = 97`, `(U,V,S) = (7,1,0)`); past `enqueue_goal_to_processor`
(its `@node` goals made on the one PE since 2026-11-27) it computes to
its 60M budget with no more output yet. `mgtp_n` (No.91) compiles its
1,871 lines and runs the documented query to its 150M budget, also
past that stop, without the result printed yet.

## 3. The table

One row per application (43 archives, the H9-07 contract archive and
the KLIC-apps Distributed Pool for PIMOS), plus the second tries. "No."
is the IFS catalogue number. Generated by `ifs_sweep.py --markdown`
from the committed results.

| Row | No. | Archive | Outcome | First stop | Second stop (+alt) | Typed (procedure) | Printed result | Last window line / stop |
|---|---|---|---|---|---|---|---|---|
| mgtp | 22 | `solver-prover/pimos/MGTP/mgtp.tgz` | RUNS-DIFFERS | - |  | `compile; !package work; preotter; otter; !attach clause clause_trans_o; q6.clause; !exit; relink(hyper_o); relink(work::hyper_o); listener; default_package(w...` | `18759 reductions` (manualE.tex:235 (MGTP/G/MERC, N=6)) | 26,362,437 instr.; [6] ; doc mgtp/manualE.tex:86-128, 214-240 |
| mgtp_tarZ | 22 (unlinked copy) | `solver-prover/pimos/mgtp.tar.Z` | RUNS-DIFFERS | - (code identical to mgtp.tgz: row mgtp) |  | (not run) | none |  |
| mgtp_n | 91 | `solver-prover/pimos/MGTP-N/MGTP-N-KL1.tgz` | RUNS-DIFFERS | - (Result = unsat: matched; Ncalc = 18: schedule-dependent, matched under seed 18; Delta: differs) |  | `setenv task:package=work; listener; compile(["mgtpv0","util"]).; statistics.; print_length(100).; print_depth(20).; mgtpv0: main(1,5,3,[((0,0,0),p(i({4},i(n(...` | `Result = unsat` (INSTALL.j:106); `Ncalc = 18` (INSTALL.j:107); `Delta = …, 18 entries elided` (INSTALL.j:110-129) | 132,529,084 instr. on 6 PEs; [6] ; doc INSTALL.j:25-130 |
| h907_nseq | 97/H9-07 | `contract-research/97/DH9-07/H9-07.tgz` | RUNS-MATCHES | - | compile: Shell>> *** Syntax Error *** | `listener; take("Nseq").; compile("SYN002-1-020dom_merc.kl1").; load("mgtpNS7").; ns(50).` | `Number of Failed Branches = 43782` (aitec19980402.log:26); `unsat` (aitec19980402.log:29) | 986,453,843 instr. on 51 PEs; [29] ; doc nseq/pim/Nseq.com; documents/manual.tex:834; aitec19980402.log:1-33 |
| h907_nogc | 97/H9-07 | `contract-research/97/DH9-07/H9-07.tgz` | RUNS-MATCHES | - |  | `listener; compile("SYN002-1-020dom_merc.kl1").; load("mgtpNS7").; main:main(50,ns,A).` | `Number of Failed Branches = 43782` (aitec19980402.log:26); `Number of Models = 0` (aitec19980402.log:27); `unsat` (aitec19980402.log:29) | 983,728,874 instr. on 51 PEs; [4] ; doc aitec19980402.log:1-33 (the session as logged, Nseq.com's gc step left out) |
| h907_shell | 97/H9-07 | `contract-research/97/DH9-07/H9-07.tgz` | RUNS-MATCHES | - |  | `package:define(mgtp,pimos); setenv task:package=mgtp; load("SYN002-1-020dom_merc"); load("mgtpNS7"); relink(main,problem); listener; default_package(mgtp).; ...` | `Number of Failed Branches = 43782` (aitec19980402.log:26); `Number of Models = 0` (aitec19980402.log:27); `unsat` (aitec19980402.log:29) | 977,716,938 instr. on 51 PEs; [3] ; doc aitec19980402.log:1-33 with the held objects: the problem's compile stops at the shell as at the Listener (wait_value of a variable with itself, OBSERVED 2026-11-26), so the held SYN002-1-020dom_merc.sav is loaded instead (aliases.com l_syn2), then mgtpNS7.sav, relink(main,problem) (aliases.com r), and the query at the Listener |
| aya | 73 | `symbolic-proc/pimos/aya.tar.Z` | STOPS | missing: !ERROR! unable to open file : ayaparse | - | `take("ayainst.com"); compile; prime.aya; !exit; listener; prime:top(20).` | `2 3 5 7 11 13 17 19` (doc/INSTALL:55-63) | 811,501,673 instr.; [2] ; doc doc/INSTALL:18-63 |
| gdcc | 18 | `kbms-clp/pimos/gdcc.tar.gz` | RUNS-DIFFERS | - |  | `take("gdcc.init"); {WINDOW}alloc(0,X,Y), alg#X**2 + Y**2 = 1, alg#(X-1)**2 + (Y-1)**2 = 1.` | `Y = -X + 1` (README:55); `X**2 = X` (README:56) | 44,372,793 instr.; [13] ; doc README:37-56 |
| laputa | 51 | `natural-lang/pimos/laputa.tar.Z` | RUNS-NO-ORACLE | - |  | `compile([{KL1}])` | none | 3,285,387,504 instr.; Shell>> ; doc INSTALL:23; jikken.data:5-60 |
| multialign | 75 | `exper-apps/pimos/multialign.tar.Z` | RUNS-NO-ORACLE | - | - | `setenv task:package=work; listener; take"load.pia".` | none | 4,792,575 instr.; [3] ; doc INSTALL:32-34; DOC.pia:27-123 |
| multialign_run | 75 | `exper-apps/pimos/multialign.tar.Z` | RUNS-MATCHES | - |  | `setenv task:package=work; take"load.pia"; listener; pia_s2:top(["KLGQGCFGEVWMGTWNGTTRVAIKTLKPGTMSPEAFLQEAQVMKKLRHEKLVQLYAVVSEEPIYIVTEYMSKGSLLDFLK","KLGGGQYGE...` | `Count = 33` (DOC.pia:61); `Energy = -19749` (DOC.pia:62) | 487,315,349,376 instr. on 16 PEs; [2] ; doc DOC.pia:27-60 (the query as printed, its comments dropped, one line), after the load as in multialign+alt |
| dpool | 86 | `symbolic-proc/klic-apps/d-pool/dpool_pimos.tgz` | RUNS-NO-ORACLE | - |  | `setenv task:package=work; listener; load("obj>owner-migration>dpool.sav").; compile(["dp_bench","dp_bench_main_int"]).; dp_bench:test_pool(2,int,put_cc,10,0,...` | none | 41,944,033 instr. on 3 PEs; [4] ; doc INSTALL:28-35; test/eval_access.com:14 |
| ldlib | 74 | `symbolic-proc/pimos/ldlib.tar.Z` | STOPS | compile: !ERROR![misc.kl1@0] *** Syntax Error *** | compile: !ERROR![misc.kl1@0] *** Syntax Error *** | `listener; take("Make.com").; compile_all.` | none | 189,801,981 instr.; [32] ; doc INSTALL:11-24 |
| ldlib_mended | 74 | `symbolic-proc/pimos/ldlib.tar.Z` | RUNS-NO-ORACLE | - |  | `listener; take("Make.com").; compile_all.` | none | 208,714,427 instr.; [32] ; doc INSTALL:11-24, with src/util/misc.kl1:10 mended and tsrtc_8p/15p:6 turned round |
| ppss | 30 | `solver-prover/pimos/ppss.tar.Z` | STOPS | failure: Error> buffer: output_filter Info> illegal wrapped term in putwt(q)/printwt Data> [] |  | `compile(["a_builtin","andTran2","andor_io","apool","atpimos","ioutil","mode_analyzer","orTran","ppri","rand1024","spcc","tandor","top","utandor"]); listener;...` | none | 197,489,660 instr.;  !! Exception (216 msec)? ; doc INSTALL:45-47; README:53-66 |
| ppss_mended | 30 | `solver-prover/pimos/ppss.tar.Z` | RUNS-NO-ORACLE | - |  | `compile(["a_builtin","andTran2","andor_io","apool","atpimos","ioutil","mode_analyzer","orTran","ppri","rand1024","spcc","tandor","top","utandor"]); listener;...` | none | 227,072,828 instr.; [5] ; doc INSTALL:45-47; README:53-66, with src/ioutil.kl1:78 mended |
| colodex | 66 | `exper-apps/pimos/colodex.tar.Z` | RUNS-NO-ORACLE | - | - | `listener; take("s.com").; test_ex:t.` | none | 217,433,807 instr.; [4] ; doc install:23-25; Par-Par/test_ex.kl1:14 |
| mmi | 71 | `exper-apps/pimos/mmi.tar.Z` | RUNS-NO-ORACLE | - |  | `setenv task:package=work; listener; load("system.sav").; main:go.; 0.; 10.` | none | 644,867,910 instr. on 16 PEs; [3] ; doc README:120-176 |
| rodin | 70 | `exper-apps/pimos/rodin.tar.Z` | RUNS-NO-ORACLE | - | - | `listener; take("prog>compile>rodin").` | none | 847,808,363 instr.; [28] ; doc INSTALL:122-135; USAGE:31-64 |
| rodin_run | 70 | `exper-apps/pimos/rodin.tar.Z` | RUNS-NO-ORACLE | - |  | `listener; take("prog>compile>rodin").; rodin:go("ell", "ex1", "ex1", 8, 1, cancel).` | none | 1,832,796,182 instr. on 8 PEs; [29] ; doc USAGE:58-59 (the eight-processor example, after the compile as in rodin) |
| dulcinea | 42 | `natural-lang/pimos/dulcinea.tar.Z` | STOPS | missing: !ERROR! undefined module : soc2:: f (referred from : sancho:: sancho) | - (waits at its own prompt dul:[49]%) | `listener; take "install.com".` | none | 1,118,642,040 instr.; dul:[51]% ; doc INSTALL:6-9; install.com:1-23; doc/manual-e:11-37 |
| aligndp | 55 | `exper-apps/pimos/aligndp.tar.Z` | NEEDS-SIMPOS | - |  | `compile([{KL1}])` | none | 355,671,188 instr.; Shell>> ; doc INSTALL:21-25; dp_color.kl1:57 string_io |
| alignsa | 56 | `exper-apps/pimos/alignsa.tar.Z` | NEEDS-SIMPOS | - |  | `compile([{KL1}])` | none | 307,534,511 instr.; Shell>> ; doc INSTALL:22-27; io3.kl1:31-34 string_io |
| cbcdss | 69 | `exper-apps/pimos/cbcdss.tar.Z` | NEEDS-SIMPOS | budget |  | `compile([{KL1}])` | none | 60,000,001 instr.; Shell>> ; doc INSTALL:48-50; car.kl1:20-65 string_io car##car_top |
| celplace | 57 | `exper-apps/pimos/celplace.tar.Z` | NEEDS-SIMPOS | budget |  | `compile(["top","main","an1mat1","an_module1","init","util","overlap","rn"])` | none | 60,000,001 instr.; Compile File : PSI::>sys>user>pmpsi>util.kl1.1; doc INSTALL:128-137; top.kl1:43 string_io |
| cohlex | 65 | `exper-apps/pimos/cohlex.tar.Z` | NEEDS-SIMPOS | budget |  | `take("cohlex>Makefile")` | none | 60,000,001 instr.;  The value of compile: distribution is [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15] . ; doc INSTALL:17-27; alien3.kl1:14 string_io |
| consort | 63 | `exper-apps/pimos/consort.tar.Z` | NEEDS-SIMPOS | budget | budget | `listener; take("kl1_source>comp_4p.com").` | none | 60,000,001 instr.; =>  :- module c_util .; doc INSTALL:12-20; main.kl1:23,44 string_io user##esp_io_kl1 (desq's ESP) |
| desq | 64 | `exper-apps/pimos/desq.tar.Z` | NEEDS-SIMPOS | budget | budget | `listener; take("kl1_source>comp_4p.com").` | none | 60,000,001 instr.; =>  :- module c_util .; doc INSTALL:13-49 |
| examds | 67 | `exper-apps/pimos/examds.tar.Z` | NEEDS-SIMPOS | budget |  | `take("mdl_demo>cmpMDL5gc.inf")` | none | 60,000,001 instr.; Shell>> ; doc INSTALL:481-535; mdl_demo/ReadMe.doc:10-30 (model_main:run, the KL1-alone learning part) |
| gog_kl1 | 53 | `exper-apps/pimos/gog-kl1.tar.Z` | NEEDS-SIMPOS | budget | budget | `listener; take("make.com").` | none | 60,000,001 instr.; [4] compile[">sys>user>cgs>capcd",">sys>user>cgs>capture",">sys>user>cgs>client",">sys>use; doc INSTALL.e:104-107; commu.kl1:34-35 string_io |
| gpsstap | 60 | `exper-apps/pimos/gpsstap.tar.Z` | NEEDS-SIMPOS | budget |  | `take("async.com")` | none | 60,000,001 instr.; =>  :- module planUtil .; doc INSTALL:207-223; planTop.kl1:183 string_io |
| logisim | 59 | `exper-apps/pimos/logisim.tar.Z` | NEEDS-SIMPOS | budget | budget | `listener; take("compile.com").` | none | 60,000,001 instr.; [2] compile["batch","block","data","dbms","demo_io","diag","dsp_lib","engine","expand","fi; doc README:34-51; interface.kl1:335-341 string_io |
| lsirout | 58 | `exper-apps/pimos/lsirout.tar.Z` | NEEDS-SIMPOS | - |  | `compile(["top_l","part1","part2","part3","top_p","dists","masters","lines","terminals","utilities"])` | none | 221,692,623 instr.; Shell>> ; doc INSTALL:53-67; part1.kl1:37 string_io |
| mendels | 61 | `exper-apps/pimos/mendels.tar.Z` | NEEDS-SIMPOS | - |  | `package:define(mendel,user) .; setenv task:package = mendel .; load(">sys>user>MENDEL>mendel.exe") .; relink([mendel,tableau_main,execute_main,mdl_compiler,m...` | none | 6,157,417 instr.; Shell>> package>>; doc readme.e:33-39; shell.com1:20-21, 39-44 typed (the system ships prebuilt as mendel.exe) |
| pmonitor | 62 | `exper-apps/pimos/pmonitor.tar.Z` | NEEDS-SIMPOS | missing: !ERROR! unable to open file : chart_ctl | budget | `listener; take("pm_kl1.com").` | none | 60,000,001 instr.; Compile File : PSI::>sys>user>pmpsi>select.kl1.1; doc INSTALL:11-13; pm.tex:65-78 |
| seqanal | 68 | `exper-apps/pimos/seqanal.tar.Z` | NEEDS-SIMPOS | budget | budget | `listener; take(cmpfiles).` | none | 60,000,001 instr.; Compile File : PSI::>sys>user>pmpsi>print.kl1.1; doc INSTALL:11-44; ga.kl1:14-19 string_io |
| sme | 32 | `solver-prover/pimos/sme.tar.Z` | NEEDS-SIMPOS | budget |  | `compile([{KL1}])` | none | 60,000,001 instr.; =>  :- module util2 .; doc INSTALL:20-79; sme.doc:21; sm_dev_mg.esp:4-5 |
| exreps | 6 | `symbolic-proc/pimos/exreps.tar.Z` | NEEDS-SIMPOS | budget |  | `compile([{KL1}])` | none | 60,000,001 instr.; Shell>> ; doc README:29-31; scrio92.kl1:20-22 string_io |
| kl1graph | 7 | `symbolic-proc/pimos/kl1graph.tar.Z` | NEEDS-SIMPOS | budget |  | `compile([{KL1}])` | none | 60,000,001 instr.; Compile File : PSI::>sys>user>pmpsi>q_program.kl1.1; doc README:22-24; DOC/ppuserman.tex:30 |
| strtgysh | 8 | `symbolic-proc/pimos/strtgysh.tar.Z` | NEEDS-SIMPOS | budget |  | `compile([{KL1}])` | none | 60,000,001 instr.; Shell>> ; doc INSTALL:7-50 (also a UNIX Prolog step first) |
| argus_v | 31 | `solver-prover/pimos/argus-v.tar.Z` | NEEDS-SIMPOS | budget |  | `listener &; compile; !take "compile.com"; !exit` | none | 60,000,001 instr.; COMPILE> ; doc INSTALL:137-150; MPX/mpx.kl1:82 string_io |
| voronoi | 20 | `kbms-clp/pimos/voronoi.tar.Z` | NEEDS-SIMPOS | budget |  | `compile([{KL1}])` | none | 60,000,001 instr.; =>  :- module vline .; doc INSTALL:18-41; demo3.gdcc:38-70 string_io (the .gdcc files need GDCC's shell) |
| kappa_p | 13 | `kbms-clp/pimos/kappa-p.tar.Z` | NEEDS-SIMPOS | budget |  | `take("KL1comp.com")` | none | 60,000,001 instr.; Compilation Time = 3054 [MSEC]; doc INSTALL:18-66; 7 .esp catalogued as a required step |
| objects | - | `contract-research/97/DH9-07/H9-07.tgz` | RUNS-NO-ORACLE | - |  | `setenv task:package=work; listener; load("gc").; load("SYN002-1-020dom_merc").; load("SYN009-1dom_merc").; load("SYN036-4dom_merc").; load("test2_445").; loa...` | none | 72,385,608 instr.; [17] ; doc the object files of the IFS tree whose magic is 5502h/5602h (asm/unlsav.py decodes each): load(...) at the Listener, one after another |
| editalign | 76 | `exper-apps/pimos/editalign.tar.Z` | NEEDS-OTHER | fep: FepError: device 40: request [801, b'', b'#p#m#p#s#i', b''] | fep: FepError: device 39: request [801, b'', b'#p#m#p#s#i', b''] | `setenv task:package=work; listener; take"load.com".; dp_new:go.` | none | 9,250,171 instr.; [3] ; doc INSTALL:50-79; socket.kl1:10-46 |
| mssd | 84 | `exper-apps/pimos/mssd.tar.Z` | NEEDS-OTHER | - |  | `compile; cp1,wavelet,geometric1,data,calcH5,main5_p,socket5; !exit` | none | 152,419,827 instr.; COMPILE> Shell>> ; doc parallel/compile.me:5; test.me:5; socket5.kl1:186-224 |
| quixote | 11 | `kbms-clp/pimos/quixote.tar.gz` | RUNS-DIFFERS | - (psi/readme/quixote.md: with its ESP half and a client over a loopback socket; six printed answers of seven, the seven |  | (not run) | none |  |
| qxt_motif | 83 | `exper-apps/pimos/qxt_motif.tar.Z` | NEEDS-OTHER | other: Quixote Ver.III (quixote.sav, not held) and its UNIX client (INSTALL:33-64) |  | (not run) | none |  |
| robot | 16 | `kbms-clp/pimos/robot.tar.Z` | RUNS-NO-ORACLE | - |  | `take("gdcc.init"); {WINDOW}compile(["kinematics.gdcc","statics.gdcc","det.gdcc"]).` | none | 197,106,352 instr.; [13] ; doc INSTALL:3-6 |
| p_chal | 17 | `kbms-clp/pimos/p-chal.tar.Z` | STOPS | failure: Raised> GDCC Shell internal errors Data> 'Nonexistent package'(simplex) |  | `take("shell.com"); {WINDOW}compile("gear.gdcc").; {WINDOW}# use(alg).; {WINDOW}alg# alloc(100,R1,R2,R3,R4,R5,R6,R7,R8,X1,X2).; {WINDOW}gear: gear(16,R1,R2,R3...` | `R1 = 3` (README:98); `R6 = (16/5)` (README:103); `X2 = 4` (README:107) | 33,500,585 instr.;  !! Exception (13 msec)? ; doc INSTALL:5-6; README:26-118 |
| p_chal_normon | 17 | `kbms-clp/pimos/p-chal.tar.Z` | STOPS | failure: Raised> GDCC Shell internal errors Data> 'Nonexistent package'(simplex) |  | `package:define(gdcc,pimos); package:define(alg,gdcc); package:define(parser,gdcc); setenv task:package=gdcc; load(">sys>user>ksatoh>gdcc>shell.sav").; relink...` | `R1 = 3` (README:98); `R6 = (16/5)` (README:103); `X2 = 4` (README:107) | 32,858,360 instr.;  !! --------- (14 msec)? ; doc INSTALL:5-6; README:26-118; shell.com:7-24 typed, rmonitor (:26) left off |
| p_chal_gdcc3 | 17 | `kbms-clp/pimos/p-chal.tar.Z` | RUNS-MATCHES | - |  | `take("gdcc.init"); {WINDOW}compile("gear.gdcc").; {WINDOW}# use(alg).; {WINDOW}alloc(100,R1,R2,R3,R4,R5,R6,R7,R8,X1,X2), gear:gear(16,R1,R2,R3,R4,R5,R6,R7,R8...` | `R1 = 3` (README:98); `R6 = (16/5)` (README:103); `X2 = 4` (README:107) | 640,782,557 instr. on 16 PEs; [13] ; doc README:69-118 (the query README:93-97), on GDCC v3.0 (gdcc README:19-22) |
| pax | 39 | `natural-lang/pimos/pax.tar.Z` | NEEDS-SIMPOS | simpos: the DCG-to-KL1 translator is ESP (TRANS/*.esp), run in the SIMPOS debugger (README:23-25); no translated grammar |  | (not run) | none |  |
| helic2 | 54 | `exper-apps/pimos/helic2.tar.Z` | RUNS-DIFFERS | - (psi/readme/helic2.md: with its ESP half, the lost build products made again from its own source; 13 crime trees, its  |  | (not run) | none |  |

The held objects, one line per file loaded (rows `objects` and `gdcc`):

| Row | Object | Result |
|---|---|---|
| objects | `gc.sav` | Load Succeeded |
| objects | `SYN002-1-020dom_merc.sav` | Load Succeeded |
| objects | `SYN009-1dom_merc.sav` | Load Succeeded |
| objects | `SYN036-4dom_merc.sav` | Load Succeeded |
| objects | `test2_445.sav` | Load Succeeded |
| objects | `mgtpNS7.sav` | Load Succeeded |
| objects | `mgtp-NS-pim7-noRT.sav` | Load Succeeded |
| objects | `obj>owner-migration>dpool.sav` | Load Succeeded |
| objects | `obj>owner-fixed>dpool.sav` | Load Succeeded |
| objects | `obj>access-info>dpool.sav` | Load Succeeded |
| objects | `mmi_system.sav` | Load Succeeded |
| objects | `rf.exe` | Load Succeeded |
| objects | `pia_s2.exe` | Load Succeeded |
| objects | `tpia_s2.exe` | Load Succeeded |
| objects | `mdllibrary.exe` | Load Succeeded |
| objects | `mendel.exe` | Load Succeeded |
| gdcc | `shell.sav` | Load Succeeded |
| gdcc | `alg.sav` | Load Succeeded |
| gdcc | `simplex_if.sav` | Load Succeeded |
| gdcc | `bool.sav` | Load Succeeded |
| gdcc | `parser.sav` | Load Succeeded |

## 4. The stops, ranked

The main product of this work. First, how many applications each stop
is the first one of, with each application's next stop where a second
try (an `+alt` row, or a variant such as `h907_shell`) got past the
first. Then the applications still compiling when their budget ran out
(no stop, listed apart). Then every stop met, first or next: the number
of applications each stands in front of. Generated by `--markdown`
(`ifs_sweep.ranking`).

| Rank | First stop | Applications | Each, with its next stop (second try) |
|---|---|---|---|
| 1 | `compile: !ERROR![misc.kl1@0] *** Syntax Error ***` | 1 | ldlib (next: compile: !ERROR![misc.kl1@0] *** Syntax Error ***) |
| 2 | `failure: Error> buffer: output_filter Info> illegal wrapped term in putwt` | 1 | ppss |
| 3 | `failure: Raised> GDCC Shell internal errors Data> 'Nonexistent package'` | 1 | p_chal (next: failure: Raised> GDCC Shell internal errors Data> 'Nonexistent package') |
| 4 | `fep: FepError: device N: request [801]` | 1 | editalign (next: fep: FepError: device N: request [801]) |
| 5 | `missing: !ERROR! unable to open file : ayaparse` | 1 | aya |
| 6 | `missing: !ERROR! unable to open file : chart_ctl` | 1 | pmonitor (next: budget) |
| 7 | `missing: !ERROR! undefined module : soc2:: f ` | 1 | dulcinea |
| 8 | `other: Quixote Ver.III ` | 1 | qxt_motif |
| 9 | `simpos: the DCG-to-KL1 translator is ESP ` | 1 | pax |

undetermined, the budget spent with no stop (17): cbcdss, celplace, cohlex, consort (next: budget), desq (next: budget), examds, gog_kl1 (next: budget), gpsstap, logisim (next: budget), seqanal (next: budget), sme, exreps, kl1graph, strtgysh, argus_v, voronoi, kappa_p

every stop met, first or next (applications it stands in front of):
- `compile: Shell>> *** Syntax Error ***`: 1 (h907_nseq)

What each is:

- **`a variable goals wait on bound to a merger input`** (ppss; done
  2026-12-27 on pimm.py, pimm_pe.py and ref/native): a unifier goal of
  the two waits on the variable; an input reached MRB on becomes the path
  to it, the goal having a new input cell (HELD-SOURCE, VPIM
  `functions/f_reduce_merger_unify.psl.c` f_Unify_MGHOK_HookGrp_Sub;
  the list's tail the same, f_Unify_MGHOK_LIST_Sub).
  `ref_ifs_stops.py` part 7. Two merger inputs unified is still
  refused; the Bluespec core has neither.
- **Gone since the first sweep: `set_constant` (was 14, every one
  first) and `b_integer_to_floating_point` (was 5 first, 8 in all).**
  The KL1-B instruction `23:10` (`set_constant`, the integer 32768 as
  a goal's argument, OBSERVED operand `23:10010000` `00:00008000` in
  the first sweep) and the float built-ins came with the KL1
  floating-point merge. In the rerun no row refuses either, and no
  row is STOPS(float). Every take typed at the Listener now runs past
  the point where the first sweep stopped; what the 19 meet instead is
  in the table (section 2's paragraph). The first sweep's INFERENCE
  that gdcc's set_constant came from `gdcc:go` is consistent with the
  rerun (the whole `gdcc.init` take, `gdcc:go` last, now runs and opens
  GDCC's window) but still not observed: nothing refuses set_constant
  any more, so where it was met is not shown.
- **`wait_value on a structure` (was 5 first, 5 in all): done
  2026-11-27.** The guard `X = Y` on two words neither atomic, a
  string, a list nor a vector: now VPIM's `klb_equal` and
  `f_EqualStruct` (`interpreter/klb_compare.psl.c` 91-97,
  `functions/f_reduce_passive_unify.psl.c` 45-105) on both reference
  models (`pimm.py` `equal_other`, `ref_wait_value.py`); met as a
  module against 0 or an atom (paragraph in section 2). Before: kappa_p met it at once; ldlib,
  dulcinea, consort and desq in their Listener take (their "next" stop
  in the first sweep; the +alt rows the same). It was the
  largest stop, all in compiles or macro loads (ldlib after two
  compiled modules, dulcinea at `meta.mac`, consort at
  `bignum_macro.mac`).
- **`enqueue_goal_to_processor (0, 1)` (was 2 first, 4 in all): done
  2026-11-27 on the one-PE reference.** A goal sent to node 1
  (`@node`): mgtp_n's load balancing (nodes 1 to 5, INSTALL.j's
  `main(1,5,...)`), mmi's `main:go`, H9-07's `main:main(50,ns,A)`,
  multialign's query (`multialign_run`). `pimm.py` now makes the goal
  of any integer node here, as the single-processor systems do: PDSS
  compiles `enqueue_to_node` to a plain `enqueue_goal`
  (`compiler/outp.kl1` 360-363; "Because PDSS is a single processor
  system, there is no processor pointing function", `doc.e/pdss.tex`
  71-72), and KLIC built for one node enqueues a goal for another node
  number locally (`runtime/sched.c` 277-289). A DECLARED DIFFERENCE,
  OURS: on PIM/m a node outside the shoen's range is the exception
  `range_overflow` (`e-shoen.tex` 491-514; VPIM `klb_fork.psl.c`
  1068-1070), which the multi-PE model `pimm_pe.py` keeps
  (`ref_node_alert.py`). A node that is not an integer is still
  refused. Next: mgtp_n runs its documented query to its 150M budget
  (compiled, then `[2]`..`[5]` and the query, OBSERVED), multialign_run
  computes to its 60M budget (`test.res` as before: the sequences,
  `Cut_ratio = 97`, `(U,V,S) = (7,1,0)`, no more yet), mmi stops at the
  guard `list` (23:E3, `inst_tab.kl1`:190; "Succeeds if X is a
  list", suspends on an unbound X, PIMOS manual `e-builtin.tex` 62-66,
  PRINTED; the model lacks it) after
  `" Now intializing DIS?? "`, and H9-07's four rows at
  `enqueue_goal_with_priority` of 12 arguments (below).
- **`wait_value of a variable with itself` (was 2 first, 4 in all):
  done 2026-11-27.** The guard `X = Y` with X and Y the same unbound
  variable, refused before; now it waits on the variable, as VPIM's
  `klb_equal` does ("when undefined, it suspends even if both point to
  the same variable", `interpreter/klb_compare.psl.c` 36-43; PDSS
  `passive_unify` the same; INFERENCE for PIM/m, whose microcode is
  not held), on both models (`ref_node_alert.py`). Met while compiling:
  H9-07's SYN002 problem, ldlib at `xia.mac`, mssd, and aya's
  `ayagen.kl1`. Next: ldlib (and ldlib+alt): its first window error
  is `!ERROR![misc.kl1@0] *** Syntax Error ***` (earlier in the take,
  there before but behind the model stop), then past `xia.mac`
  `!ERROR! This module can't be accessed :pimosx` at `klib.mac`, then
  its 80M budget spent; mssd compiles all seven files and stopped
  at `b_floating_point_multiply waiting on an unbound input (no stub)`
  (a float built-in with no waiting stub: a `float:` stop, the row
  NEEDS-OTHER; gone with the float stubs, 2026-11-30); h907_nogc and
  h907_nseq+alt compile the problem, load `mgtpNS7` and meet the
  12-argument goal; aya+alt compiles `ayagen.kl1` (where it waited
  before, after 371,289,179 instructions) and is in `cllib.kl1` at its
  400M budget (undetermined).
- **`get_heap_size`** (h907_nseq; done 2026-11-27, on one PE as on the
  PEs, `pimm.Machine.i_get_heap_size`, `ref_wait_value.py`). H9-07's
  `mgtp_gc:allocate(80)`, after `gc.sav` ("the GC auto-start program",
  `documents/manual.tex` 824) loads at the Listener, calls the built-in
  `22:FE`, which the one-PE reference `pimm.py` lacked.
- **`set_heap_alert`** (h907_nseq; done 2026-11-27 on both models,
  `pimm.Machine.i_set_heap_alert`, `ref_node_alert.py`).
  `set_heap_alert(Size, ^Alarm)`, 22:FD, after VPIM
  (`klb_pimos.psl.c` 163-181 and 209-351, the firing in
  `f_event_self_int.psl.c` 67-116): Alarm is the heap's use at once when
  the use is past Size, else the alert is armed and Alarm bound to the
  use at the first goal switch after it passes Size (after the
  collection; VPIM checks at each growth of the heap top, INFERENCE
  that the goal switch is within a reduction of it); a second request
  binds the first Alarm to `[]`; Size at or above get_heap_size's Size
  (`range_overflow`) and a Size not an integer (`illegal_input`) are
  refused, loud; an unbound Size waits; the armed Alarm is a root of
  the collector (`str_gc_pre_post.psl.c` 2.11). What H9-07 asks,
  OBSERVED from a private copy logging the call: `set_heap_alert(
  53673920, A)`, 80% of the Size 67,092,480 that get_heap_size reports,
  at a use of 3,577,109; armed. That Size is half the memory above the
  heap's start, not the sweep's 50M-cell heap limit (section 1), so the
  runner's own collection comes first at 50M and the alert does not
  fire within it: a gap of the runner's heap (OURS), recorded, not
  changed. Next: all four H9-07 rows (h907_nseq, +alt, h907_nogc,
  h907_shell) reached `enqueue_goal_with_priority (0, 3000), 12
  arguments` in the query (below).
- **`enqueue_goal_with_priority` of 12 arguments** (the four H9-07
  rows; done 2026-11-27 on both models, `ref_prio_list.py`). A goal of
  12 with `@priority(3000)`: the compiler packs a goal with a pragma as
  it packs a plain one, the arguments from the 11th on in a vector in
  the 11th (PIMOS `library/compiler/newnorm.kl1` 907-909,
  `normalize_body_goal(Goal@Pragma)` calls `pack_body_goal` first;
  `pack.kl1` 13-29), and the instruction's arity is the unpacked
  goal's (newnorm.kl1 893-901), so the vector is spread as
  `enqueue_goal` spreads it; the priority is still dropped. Next: the
  query runs to the budget on h907_nseq, h907_nogc and h907_shell
  (undetermined); h907_nseq+alt's stop is now its window's first error
  (section 2's third rerun).
- **The guard `list`** (mmi; done 2026-11-27 on both models,
  `ref_prio_list.py`): 23:E3, "Succeeds if X is a list", suspends on an
  unbound X, fails on anything else (PIMOS manual `e-builtin.tex`
  62-68, PRINTED); `[]` is not a list (PDSS `emulate.c` 685, VPIM
  `klb_index.psl.c` 117-127). Next: `enqueue_goal_to_processor` of
  13 arguments with the node unbound (below).
- **`enqueue_goal_to_processor` of 13 arguments with the node
  unbound** (mmi; done 2026-11-28 on both models, `ref_ifs_stops.py`).
  mmi's `initializeBlockDB/13` is placed `@node(No)` with No bound later
  by its PE server's `get_node(No)` (`DIS/SIM/sim_init.kl1` 113-115,
  HELD-SOURCE). A goal waiting on its node goes through the stub
  `to_processor N`, which `asm/pimm_stubs.py` has for N up to 11
  (`TO_PROCESSOR_MAX`, a fixed table shared with the Bluespec core and
  held by every saved machine), so the table is unchanged: the goal
  waits on `to_processor 11` packed, its code word the 2-vector
  `{code, arity}` where an 11-argument goal's is the integer code, and
  the 11th slot is spread when the node is bound (OURS,
  `Machine.to_processor_goal`); the collector relocates the packed
  form's code (`pimm_gc.py` fix_record). With the node an integer the
  goal is spread and made at once, as `enqueue_goal` makes it. The
  compiler packs the goal as any goal (`newnorm.kl1` 907-909,
  `pack.kl1` 13-29). Next: mmi is past `" Now intializing DIS?? "` and
  stopped at `b_floating_point_multiply waiting on an unbound input (no
  stub)`, mssd's stop (below): STOPS(float), until the float stubs
  (2026-11-30); it now spends its budget.
- **GDCC's documented query, a syntax error: the wrong window**
  (gdcc; separated and gone 2026-11-28). Not the reader: from the
  prompt checkpoint a plain Listener reads `X = (a#b**2).`, and with
  the operators GDCC's expander declares (`Shell/expander.kl1` 56-67:
  `#` 950 xfx and 850 fx, `**` and `^` 80 xfx) the whole query
  (OBSERVED, probes). The runner typed it into the shell's window, the
  lowest-numbered one holding a line request, and the shell has no
  infix `#`: after the take `X = (a#b).` there is the same `*** Syntax
  Error ***` and `Shell>>` (OBSERVED). `gdcc:go` opens GDCC's own
  window, a Listener (`Shell/gdcc.kl1` 20-21); the query now goes
  there (section 1, `{WINDOW}`). Next, in the model: a body
  unification of two null vectors `{}` in GDCC's algebraic solver
  (`unify of (17, 0) and (16, 0)`), refused by the active unify, which
  had no case for them; now unified, nothing to compare, as VPIM's
  `f_Unify_Vect_Vect` does for two vectors of one size
  (`functions/f_reduce_active_unify.psl.c` 446-471), on both models
  (`ref_ifs_stops.py`). Then GDCC answers in its window `[12] X^2 = X`,
  `Y = -X + 1`, 4,149 reductions, 44,536,540 instructions: README:55-56
  prints `Y = -X + 1` then `X**2 = X`. Two differences: the held
  solver prints a power as `^` (`Alg/poly_filter.kl1` 159, `putb("^")`;
  INFERENCE that README's line came from another version of the
  printer: the held GDCC is v3.0, README:19-22), which makes the row
  RUNS-DIFFERS (each printed value is looked for in the window, in any
  order); and the two answers come in the other order, not separated
  (the solver's output order, or the model's one-PE scheduling). The
  commit that made the query run (54ffa6b0) says "by that notation
  alone": the order was missed there.
- **The GDCC programs, robot and p_chal** (2026-11-30; were NEEDS-OTHER,
  "needs GDCC's shell"). Now rows: GDCC's held objects and command
  files served from row gdcc's archive beside each program's files
  (OURS). The held GDCC is v3.0 (gdcc README:19-22, Apr 1993); p_chal
  names itself a v2.5 program. robot (INSTALL:3-6: set up GDCC, compile
  the three `.gdcc` files; no query documented): GDCC's translator
  compiles in GDCC's window, in `det.gdcc` at the 150M budget (BUDGET,
  undetermined; at best RUNS-NO-ORACLE). p_chal, as INSTALL:5-6 says,
  with its own `shell.com` (GDCC loaded from `>sys>user>ksatoh>gdcc`):
  the take loads shell, alg and parser, compiles `copy.kl1`, starts
  `gdcc:go(at(0,0),mouse,..) &` and ends `rmonitor &` (:26). rmonitor
  asks the profiler for a profiling device (`debugger/paragraph/
  processor/rmonitorio.kl1` 240-262, `server/profiler/device.kl1` 61,
  `handler.kl1` 22-27), whose process calls `processor_profile` (22:FC,
  `inst_tab.kl1` 372; `server/profiler/process.kl1` 160): the chain
  read in the source, so no longer INFERENCE. Built 2026-11-30 on the
  reference model (pimm.py `i_processor_profile`; semantics HELD-SOURCE
  from VPIM, `interpreter/klb_body_blt_profile.psl.c`, `functions/
  f_reduce_processor_profiler.psl.c` 59-123, 415-533: Next `{}` turns
  the profile off, a vector of at most 7 records turns it on; Current
  `{}` if it was off, else the records installed until then); the
  record's PIM/m shape (a slot holds the record, not VPIM's one per
  processor: `converter.kl1` 18-27) and its sizes (`device.kl1`
  `case(mpsi,pimm)`: message_handling_time 2, gevc measured) are
  INFERENCE for the PIM/m firmware; nothing is measured (OURS; until
  2026-11-30 the records came back as given, since then they are
  installed as VPIM's firmware installs them, below). The first run met the size: VPIM's
  bound for message_handling_time is 4, PIM/m's profiler asks 2
  (refused, then mended). p_chal then STOPS at the FEP: rmonitor's
  meter opens a string I/O of the PSI program
  `paragraph##performance_meter` (`rmonitorio.kl1` 262), which the
  stand-in does not have (a performance display, not the
  application). The second try `p_chal_normon` (OURS) types shell.com's
  lines 7-24 at the shell and leaves `rmonitor &` off: GDCC's window
  asks FEP 124 and 120 (`set_position`, `set_size`: placed at (0,0),
  sized by the mouse), now served by fep.py (`[1]` each, at once, no
  mouse: OURS; PIMOS reads the status alone, `win_dvc.kl1` 334-344),
  the window opens and its `#set_mode(go)` raises `Nonexistent package
  (simplex)`, classified as GDCC's own failure (the Listener's
  `Raised>`/`Data>` report, `debugger/listener/exception.kl1` 453-458;
  a new classification rule, its injection in section 8): v3.0's
  expander registers alg, simplex and bool (`Shell/expander.kl1` 18),
  and p_chal's `shell.com` defines and loads no simplex. The version gap is the block for p_chal as shipped. The
  second try `p_chal_gdcc3` (OURS) installs GDCC v3.0 as row gdcc does
  (its `gdcc.init` and `compile.param`: p_chal's `$USER_POOL$` has no
  `solver_bool`, and with it `pchal.gdcc` fails `No solver registered
  for bool`, OBSERVED) and takes p_chal's `gdcc.com` in GDCC's window:
  `pchal.gdcc` (1,113,718 reductions; README:66 prints 1,752,444 on the
  PSI) and `gear.gdcc` compile, and README:93-97's query in v3.0's form
  (alloc a goal of the query, gdcc `Manual.tex` 571-574, 721-722; the
  printed `alg# alloc(..)` fails in `alg::solver:std_con/4`, OBSERVED)
  met the model's refusal of a built-in exception,
  `set_vector_element` out of range or on a non-vector.
  **Since 2026-11-30** (owner, "GDCC defaults stand"): (1) fep.py
  serves 601 `paragraph##performance_meter` (OURS). Its PSI half is
  held: `pimos.tar.Z` `src_util/pmeter/rmonitor.esp`, class
  `performance_meter`, nature `pimfep##as_pimos_string_io_device`, whose
  `execute/4` answers `""` to command 3 (the meter's type), 1 (PEx,
  PEy, Interval, Info, Color: the meter's window made; `"abnormal"`
  only for a screen too small, `set_rec_size/6`), 2 (one sample drawn)
  and any other (HELD-SOURCE); PIMOS's side sends 3, 1, then 2 per
  sample (`debugger/paragraph/processor/rmonitor.kl1` 25-45, 264-268).
  The stand-in answers `[1, ""]` to each, draws nothing and counts the
  draws (OURS: a screen wide enough taken). **Since 2026-12-18** the
  held class itself runs on the PSI side when one is present (the
  bridge hands every 601 device to it): rmonitor, pmeter and amonitor
  draw from paragraph.ptf on kl0 with the same replies
  (`psi/pmeter.py`, `psi/readme/pmeter.md`). `ref_scsi.py` checks the
  clauses against the ESP text. p_chal then goes on: GDCC's window
  raises `Nonexistent package (simplex)` as in p_chal_normon, and the
  run stopped in PIMOS's profiler, `server/profiler/converter.kl1`
  `get_time1/4` (370-371): `string_element(Gc, Idx-1, ..)` with the
  local_gc record's element 0, its index, still 0, so -1: the model's
  processor_profile gave the records back as given.
  **Since 2026-11-30 (owner, "Do recommended")** the model installs
  each record as VPIM's firmware does (HELD-SOURCE, `vpim.tar.Z`
  `functions/f_reduce_processor_profiler.psl.c` 672-750, the swap; the
  `s_Init..`/`s_Terminate..` routines of
  `structures/str_processor_profiler.psl.c`; pimm.py `profile_copy`,
  `profile_init`, `profile_terminate`): every record copied first
  (VPIM copies one whose MRB is on; here all, the same to PIMOS, whose
  records are fresh `new_string`s reached only through Next), then
  slot 6 down to 0 the new record initialised and the one it replaces
  terminated. Initialised: idle `{3, 0, 0, Now, ..}` (Offset 3, the PE
  running; 639-668), the message counts 32 zeros (964-974), local_gc
  `{5, 0, 0, 0, Now, HeapTop, ..}` (index, GC count, GC time, the
  largest heap top after a GC, the start time, the heap top;
  1168-1194), log_event all zeros (1333-1353), message_handling_time
  `{0, 0}` (1561-1574 writes the start time at 2 too; PIM/m's record
  has 2 elements, so not written: INFERENCE), gevc as given (VPIM does
  not measure it; OURS). Terminated: idle the stop time after its
  index and the run time added (670-735), local_gc the stop time and
  heap top after its index, or at the length rounded down to 4 less 2
  when it has overflowed (1196-1249); neither moves the index. Now is
  the model's clock (`timer()`, low 32 bits), HeapTop the heap used in
  cells (INFERENCE: VPIM's unit is its address). Still OURS: nothing
  is measured while the profile is on (no idle, message or GC event
  logged). `ref_ifs_stops.py` part 4 checks it, injections in its
  header. p_chal (as shipped) then STOPS at `model: built-in
  exception: string index 6` (33,104,046 instructions, OBSERVED with a
  diagnostic wrapper: `set_string_element` at 6 of the 6-element
  string `{0, 0, 0, 0, Start, HeapTop}`): `converter.kl1` `gc/4`
  (475-484), `new_string(New, Idx+1, 32)` with the local_gc index 5,
  then the stop pair copied to 6 and 7. The profile was on for 557,291
  instructions (rmonitor installs idle, local_gc and
  message_handling_time, then swaps them), and no collection fell in
  that window (the collector's count 1 before and after, OBSERVED), so
  the index is 5 as initialised. That is VPIM's firmware too: with no
  GC in the window its index stays 5 (the GC log moves it by 2 per
  start and stop, 1040-1080, 1086-1166) and its terminate writes the
  stop pair after the index without moving it. PIMOS's PIM/m reader
  expects the index to point at the stop pair (`get_time1/4` takes
  `Gc[Idx-1]` as the stop time; `gc/4` needs `Idx >= 7`; `idle/4`
  likewise reads `S[Idx]` as the stop): INFERENCE that PIM/m's
  firmware moved the index past the pair it writes at termination,
  which VPIM's does not. PIMOS's own comments say so too
  (`merge_data3`, 194-199: "Index indicates time of stop", the stop
  read at the index; `merge_data4`, 242-246: the stop time and heap
  top read at Idx-1 and Idx): where the index points at read time is
  PIM/m's reader's, the same kind of evidence as the 5-slot
  out_of_bounds form; that terminate is what moves it is INFERENCE.
  **Owner's decision 2026-11-30 ("Yes to all"):** PIM/m's terminate
  moves the index past what it writes (by 2 for local_gc, by 1 for
  idle; not when the index has overflowed, where the reader takes the
  last elements), INFERENCE from PIMOS's reader; in pimm.py
  `profile_terminate` since then (`ref_ifs_stops.py` part 4, its
  injections in its header). p_chal then gets past `gc/4` to
  p_chal_normon's stop (section 2). (2) The model reports `set_vector_element`'s exception
  (pimm.py `Machine.builtin_exception`): the kinds and their order
  HELD-SOURCE from VPIM (`klb_body_blt_struct.psl.c` 487-640: Position
  not an integer, illegal_input; negative or past the end,
  out_of_bounds; Vector not a vector or `{}`, illegal_input); Info
  `{Pe, Pos, Mod, Offs, ArgV}`, KNOWN from PIM/m's own reader of it,
  PIMOS's `kernel/builtin/excpt_tbl.kl1` ("FIRMWARE FORMAT", 36-62;
  `translate/6`; the positions 1-origin in register order,
  `replace_position/5` 553-554; the built-in's name read back from
  `module_element(Mod, Offs-1)`, `get_builtin_name/5` 495-512);
  out_of_bounds given its position form (INFERENCE, accepted by the
  owner 2026-11-30, "Do recommended": the header lists
  only `{Pe,Mod,Offs,ArgV}`, translate takes both, the manual's
  out_of_bounds names "the structure index (ArgPos'th argument)",
  `e-shoen.tex` 512-521); Old and V1 fresh variables, in ArgV too
  (VPIM `f_MakeExcp5ArgVect_IIOIO_Sub`). The Bluespec core reports
  it too since 174ff86d (lockstep part `ref/pimm/lockstep_svex.py`,
  section 8); there the image's own `exception_table:translate1/4`
  takes out_of_bounds only in the four-slot form (the five-slot Info
  fails on both models); compared with the kernel's translator
  2026-11-30 (owner's decision, "Yes to all"; section 8), the
  five-slot form is kept: the image's translator serves the IPL's own
  shoens, the kernel's reads both forms. p_chal_gdcc3 then ends in the
  Listener's report, ` Exception> out_of_bounds_at_arg2`, `Builtin>
  set_vector_element({K},15,{L,M},M,N)`, `Caller> std_block:
  code_divide_local/4` (a new classification rule, `failure:`, its
  injections in section 8). Not separated: the vector is `std_block`'s
  per-node code streams, one per node of `current_node`'s total, 1
  here (`Shell/std_block.kl1` 59-60, 241-243), and the index 15 is the
  last node `gear:gear(16, ..)` (README:97, a 16-PE query) distributes
  to (`pchal.gdcc` `distribute_task`/`next`, 92-112: solvers placed
  `@node(0..15)`, which the model makes here, any node number, since
  2026-11-27). That the 15 reaches `code_divide_local/4` from the
  `@node` number is INFERENCE: in the held source `std_block` takes
  its Node only from `current_node` (52, 371), which the model answers
  0, and the path the 15 takes in the held `shell.sav` was not traced;
  a model fault is not excluded. Where a 16-PE query would surface on
  one real PE is unsourced too (the manual's `enqueue_goal_to_node`
  hints, `e-shoen.tex`, suggest an exception at the pragma itself).
  **Owner's decision 2026-11-30 ("Do recommended"):** p_chal_gdcc3 is
  a deferred multi-PE row, as dpool: its pin stays the one-PE stop
  above (STOPS, `failure:`), and it is to be run on the multi-PE model
  with 16 PEs (section 9); no `gear(1, ..)` variant. A correction to
  the record: commit 834fa7a5's message states the mechanism as fact
  ("gear(16,..) places solvers @node(0..15), std_block's per-node
  vector has current_node's total, 1: the 16-PE query on one PE"); it
  is INFERENCE, as written here (the path of the 15 not traced, a
  model fault not excluded).
- **`clause_info`** (dpool; done 2026-11-28 on both models,
  `ref_ifs_stops.py`): 23:1B c24, one cell (`library/assembler/
  inst_tab.kl1` 29, `klb_opr.kl1` 50-54; in `dpool.sav` each of its 387
  is followed by the next instruction one cell on, `asm/unlsav.py
  --disasm`), written with `compile:profile` on before a clause's
  execute or proceed (`com3.kl1` 315-331), the clause number read only
  by a trace exception's DebugInfo (PIMOS manual `e-shoen.tex`
  691-693). No goal is traced here, so it does nothing (INFERENCE).
  Next: **the application's own failure on one PE**: `dp_bench:
  test_pool(2, ...)` (`eval_access.com`:14) asks the pool for nodes
  `[1,2]` ("for pimos", `test/dp_bench.kl1` 228-238), and on the one PE
  the request answers `abnormal(out_of_bounds(1))`, which
  `wait_pool_request_device` has no clause for: the Listener's ` Failure>
  dp_bench: wait_pool_request_device/ 2` (a `failure:` stop, CLASSIFY).
  Correct for one PE; the query needs three (nodes 0 to 2), so dpool
  joins the multi-PE rows (section 9).
- **A float built-in waiting on an unbound input** (mssd, mmi; done
  2026-11-30 on both models, owner's decision "go": the stub table
  revised). `b_floating_point_multiply` (22:CF, the body form) with an
  input not yet bound suspends (PIMOS manual `e-builtin.tex`:18,
  PRINTED); the model refused it (`need_float` in `pimm.py`, "no
  stub") because a suspended built-in resumes through a stub of its
  operand form and `asm/pimm_stubs.py` had no `f_r_r` form. Now
  FLOAT_FORMS gives every float body built-in whose encoding and
  directions are known (`kl1_encoding.md`, `bltdir.py`: 22:BE, BF, CE,
  CF, 35) a stub after the 83 earlier ones, which do not move (118
  stubs, 397 cells; OURS, as the other stubs). Both models load it
  (`pimm.py` `builtin`, `PimmStages.bsv` `fWait`); checked by
  `lockstep_float.py` (bwait parts, both models) with its injections.
  Every saved machine was made afresh. The model-only alternative
  (stubs in the free cells below the heap) was not taken. mmi and
  mssd now spend their budgets (section 2).
- **ldlib's `misc.kl1` syntax error** (ldlib, ldlib+alt; separated
  2026-11-28, the archive's): `src/util/misc.kl1`:10 is `1w%----...`,
  two stray characters before a comment line, read as `1w :-
  with_macro pimos` (HELD-SOURCE; `**** Here ****`, OBSERVED). The
  batch then has an error, so the loader flushes none of its 13
  modules (`library/loader/dstrbt.kl1` 677-687), and `klib.mac`'s
  `inherit_macro pimosx` fails with `This module can't be accessed
  :pimosx`, the same cause. The plain rows keep the archive's stop; the
  variant `ldlib_mended` (section 1) loads every module, compiles
  `xia.mac` and `klib.mac` with no window error and spends its 80M
  budget (undetermined).
- **`a goal failed inside a shoen`** (cohlex, dulcinea; separated and
  gone 2026-11-27). OBSERVED from a private copy logging the failure:
  a body unification of the 4-vector `normal(Dir,_,_)` with the atom
  `abnormal` in the file request filter's `-directory$$$enu$1/4`
  (`server/fep/file/fileRfil.kl1` 117-126), right after the FEP
  stand-in answered 204 on the root `>` with 5. The shell's wildcard
  expansion walks an absolute path from the root and writes
  `directory(">", normal(Dir,_,_))` (`shell/utils/pathname.kl1`
  183-189): it takes the root for granted, so PIMOS on a FEP that
  refuses it would report a `unification_failure` there, correctly.
  The cause was the stand-in's (the runner's directory service had no
  root); both rows now get the root and the directories on the way,
  237 with a wildcard, the listed `name.1` opened and `..` resolved
  (section 1). The model's half: a failed body unification inside a
  shoen was refused; it is now reported as the exception
  `unification_failure` (10, Info `{Pe, DataX, DataY}`, `kernel/
  builtin/excpt_tbl.kl1` 56, 209-215; VPIM
  `f_reduce_exception_handler.psl.c` 79-96), the body going on at the
  next instruction as VPIM's does (`klb_unify_bound.psl.c` 263-269,
  371-374), on both reference models for the one-cell `get_*`
  (`ref_prio_list.py`; a structure's or a built-in's failure is still
  refused; the Bluespec core has no such path). Next:
  their compiles run to the budget (undetermined).
- **FEP `fep#pathname` (221) on a written file** (consort, desq; done
  2026-11-27, in the runner, where the written files are): the same
  request as on a read file (`bios/fep_module/file_dvc.kl1`
  device_io1 318-321, reached from every open of device_create/5,
  21-44); answered `PSI::` + the path + `.1` (the new file's version,
  INFERENCE). `fep.py` serves no write-open, so the answer lives beside
  the runner's 202, not in the stand-in (a DECLARED placement; its
  tapes are unchanged). Next: both unload both macro files and compile
  on to the budget.
- **FEP `fep#create_socket` (801)** (editalign, now first; its take
  loads and `dp_new:go` asks for the socket): the X/Motif front end
  over TCP; NEEDS-OTHER anyway.
- **Missing files: misnamed in the release, decided 2026-11-28**
  (HELD-SOURCE, both): neither is built by a skipped step nor the
  user's to write. aya's parser is in README:26's list of "the 21 source
  program files" as `ayaparse.k1l` and shipped so (a one for the ell),
  while `ayainst.com`:4 compiles `ayaparse`; aya+alt serves it as
  `ayaparse.kl1` (OURS) and spends its budget. pmonitor's `pm_kl1.com`:24
  compiles `chart_ctl` and `pm_esp.com`:12 names `pm:chart_ctl.esp`,
  while the archive holds `chart_ctrl.kl1` and `chart_ctrl.esp`
  (README:23-24 lists them so), module `pm_chart_ctrl`, which `pm.kl1`:30
  calls; `pm_esp.com`:18 slips the other way (`pm:select_ctrl.esp` for
  the shipped `select_ctl.esp`). pmonitor+alt now serves
  `chart_ctrl.kl1` as `chart_ctl.kl1` too (OURS): it compiles
  `pm_chart_ctrl` and the rest of `pm_kl1.com` and spends its 60M
  budget (NEEDS-SIMPOS, its KL1 half undetermined); the plain row keeps
  the release's stop.
- **Memory, `heap full: past the heap limit`** (rodin+alt, new): the
  take typed out compiles rodin's library and is in its eighth file
  (`prog>input>exclusion.kl1`) at 62,322,163 instructions when the
  heap passes the runner's 50M-cell collector limit (section 1). The
  plain rodin row (the take at the Listener) is still compiling at its
  150M budget. A limit of the runner's heap, not of the model's
  instruction set: not separated whether a larger limit would fit.
- **Undetermined (the budget spent, no stop): 27 applications** (11 in
  the first sweep; new: ppss, colodex, rodin, aligndp, celplace,
  examds, gog_kl1, logisim, seqanal, each past its old set_constant or
  float stop; kappa_p past `wait_value` on a module; mgtp_n, running
  its query, past `@node`; h907_nseq past the 12-argument goal;
  dulcinea and cohlex past the root directory; consort and desq past
  221). Most were still compiling: the PIMOS compiler on the
  model costs about 50,000 instructions a source line (mgtp_n: 1,871
  lines compiled and its query begun in 104,283,213; aya's 14,441 lines
  took 371M to its stop, OBSERVED), and laputa has 60,483 lines,
  argus_v 23,387, gog_kl1 17,300, gpsstap 11,750. What they will meet
  is not observed. INFERENCE from a pattern count over the first
  eleven's sources (`\d+\.\d+` and the `$$` operators, a loose one):
  every one but kl1graph has files with float literals or float
  arithmetic, and all but sme and kl1graph have files with `@node`, so
  (float being in now) a second PE is the likely next stop.

## 5. The held objects

Among these applications' `.sav` and `.exe` files, 21 are whole PIMOS
objects (magic `5502` or `5602`, decoded by
`asm/unlsav.py`): mmi's `system.sav`, editalign's `rf.exe`, multialign's
`pia_s2.exe` and `tpia_s2.exe`, GDCC's five `.sav`, H9-07's seven,
mendels' `mendel.exe` and `mdllibrary.exe`, Distributed Pool's three.
Four were damaged by a JIS text conversion (they begin `1b 24 42`,
ESC $ B, before the magic): `failN.exe`, `rodin.sav`, `cbr.exe`,
`cbr_eng.exe`; rodin is rebuilt from its sources instead (rodin's
INSTALL:122-130 allows it). `plib.sav` and `failN.exeF` are text. Row
`objects` loads the 16 whole ones no other row loads into the package
work, the H9-07 problems before the provers that call them (loaded
first, `mgtpNS7` is `Load Failed`, `undefined module : work::
problem`, OBSERVED): all 16 `Load Succeeded`. GDCC's five are loaded
by row gdcc's `gdcc.init`, all five `Load Succeeded` (both in the table
under section 3). The 16 `.sav` objects among the 21 (mmi 1, GDCC 5,
H9-07 7, Distributed Pool 3) all load.

## 6. The ESP halves: SIMPOS demonstrations

**Run whole since 2026-12-27**, both halves linked (`psi/app_link.py`):
argus_v, pax, strtgysh and voronoi RUNS-MATCHES; logisim, desq, consort and
cohlex RUNS-NO-ORACLE. The table is `apps_plan.md` §3 item 3. Section 3's
rows of these are the KL1 half alone in the sweep, on its own budget. The
sweep's `ppss` stop (a merger input) is implemented since then, in
`pimm.py` and `ref/native`: on `ref/native` the row passes it and ends at an
error of its own, `illegal wrapped term in putwt`; its row is not swept
again yet.

From the sweep, not from the documentation alone:

1. **mendels (No.61).** The only NEEDS-SIMPOS application whose KL1 half
   runs to its user prompt: `mendel.exe` (the held object) loads into
   the package mendel, the relink succeeds, `mendel .` opens its window
   and asks for input: its own window, titled "ESP Package?", two beeps
   and the prompt `package>>` (mendels' `package.kl1`:60-77
   read_window), whose answer goes to `ckcreate_esp_device`, the ESP
   class package on the PSI. The rest is MENDELS's ESP half. The strongest demonstration candidate.

   **The two halves linked (2026-11-27, `psi/mendels.py`,
   `psi/test_mendels.py`).** `package>>` asks the ESP *package* name
   (package.kl1:60-77 reads it from `mendel.pac` when that file is in the
   task directory, readme.e:18-28), not the user directory: answering
   `mendel` goes on to 601 `mendel##mendel_esp_device`, where `fep.py`
   alone stops (FepError, 6,160,384 instructions). The user directory
   (readme.e:37-39) is asked later, by the ESP half's own dialog
   (init_path.esp). The documented installation (`mendel.pac` served in
   `>sys>user>MENDEL>KL1>`, `mdllibrary.exe` in `>sys>user>MENDELuser>SYSTEM>`;
   install.e) asks no `package>>` at all. On that route, with the 601s
   and 620s carried to the PSI (`fep_bridge.BridgeFep`), the ESP half
   compiled by `espc.py` (the archive's 108 ESP files as the package
   `mendel`; 17 items dropped by the parser, 371 predicates refused, since
   the window mixins step) and
   run on kl0:
   - the loader's "WAIT !" window, the package load (library_utility),
     `mendel_esp_device` io(0, "start");
   - the path dialog, "Input User Path Name>" in a pmacs_window, answered
     `>sys>user>MENDELuser`, then `y` (screen
     `docs/simpos/screens/mendels_path.png`);
   - `load_library` to the KL1 half, which loads `mdllibrary.exe` from
     the path typed and answers `loaded_library(normal([mendel::example1,
     mendel::example2, mendel::example3]))`;
   - the ESP half reads it and goes on into `mendel_main`'s create/1.
     It starts the `mendel_title` process. It makes its `Change phase ?`
     menu with the `temporary_menu` stand-in (TM-125 pp14-18; the stand-in
     also runs disc's and euod's menus, screen
     `docs/simpos/screens/temporary_menu.png`). Then it goes into
     `mendel_window`'s create_window/1, which opens `font:kanji_16.font`
     (not held; test_11 substituted, OURS) and sizes its panes in floats
     (espc and kl0 now have blt 6c/6d, float constants and X/Y);
   - it went on to stop at `:create(#base, ...)`, MENDELS's own class
     whose natures `labeled_sash`, `as_input`, `as_superior`,
     `inferior_window` and `with_shared_window` are SIMPOS mixins whose
     code is not held (`simpos/subsystems/window.md` §1.2-§1.3);
   - **window mixins step (2026-11-27):** with those mixins and the
     composites stood in (`psi/standin/basic_window.esp` and its
     neighbours, labelled per method; also run through icotext's
     kakari_super_window and disc's structure menu, screens
     `docs/simpos/screens/mendels_mixins_*.png`), the ESP half makes
     mendel_window's whole zone, garnet_window, the library window and
     the editors, and reads its library from the HELD `tree.obj` and
     `tree.key` (example1-3 are its objects; the archive has no
     `tree.field`, so that restore takes MENDELS's own "file not exist"
     path). It stopped in method_editor starting/1, at
     `standard_io_window:set_size/3` (standard_io_windows placed in the
     base as inferiors);
   - **method editor step (2026-11-27):** with standard_io_window as an
     inferior (its inferior form inside the superior, TM-125 PDF p15-16;
     the mechanism OURS), the title screen's methods (set_inside_units/3,
     background/2, draw_characters/3 of TM-785 PDF p40), the editor link
     (set_editor/2 and its neighbours) and save memory saving only what
     lies under a window (TM-225 p10), the ESP half finishes create/1 and
     resume/0 shows the whole zone over the title screen (screen
     `docs/simpos/screens/mendels_zone.png`). It now stops at the last
     window of mendel_window show_all_window/1, `system_window`, a
     pmacs_window inside the base: this repository's pmacs_window is a
     top window only (`mendel##mendel_pmacs:not_stood_in/2`). The PIMOS
     side is unchanged (21 exchanges; tape `psi/mendels_tapes/doc.json`,
     replayed by test_mendels). Next: pmacs_window as an inferior. The
     save memory stays 65,536 words (`simpos/subsystems/window.md` §7
     records the evidence).
   - **system window step (2026-11-27):** with pmacs_window as an
     inferior (a window made with superior(S) makes its inferior form in
     S at create/3, its text buffer drawn there; TM-125 p13-14 Table 1
     superior(S), p16 activate/1; the mechanism OURS) and
     with_superior_input_buffer acting on it, show_all_window/1 finishes:
     the system window shows system_io's one message so far, field_tree's
     "file not exist" error (screen `docs/simpos/screens/mendels_zone.png`,
     the live run's the same). resume/0 returns and esp_go/3 runs
     `exec(Class, kl1, _)`, which reads the phase back and calls the held
     `phase/2` on `loaded_library(normal([mendel::example1, ...]))`.
     phase/2 has clauses for `loaded_library(normal)` and
     `loaded_library(abnormal)` only (mendelmain.esp:379-568; the
     `phase(Class,_)` at :569 is the last body goal of the clause above
     it, :568 ending in a comma), while the held PIMOS 4.0 `load:do`
     answers `normal(Modules)` (pimos `src/library/unloader/load.kl1`:57
     check_status(normal(_), ...)); only MENDELS's own no-file branch
     answers a bare `normal` (mdl_comp.kl1:43-54). So phase/2 fails,
     esp_control/2 fails, and call_esp/3's `repeat` would retry the same
     message: create/1 and resume/0 again, over what the retry has undone
     (OBSERVED before the stop was made: the stand-ins' menu items came
     back unbound, because they keep pure data in slots, which the ESP
     manual forbids, program-e.tex:1899). The run now stops where phase/2
     fails (`mendels.watch_phase`, OURS):
     `mendels: held mendel##mendel_main phase/2 has no clause for
     {loaded_library,{normal,[...]}}`. That real MENDELS met this is
     INFERENCE (the `::` reading is OURS); it suggests MENDELS was built
     against a PIMOS whose load answered a bare `normal`. The PIMOS side
     is unchanged (21 exchanges, the same strings; tape re-recorded live).
     Open: making the stand-ins retry-safe (impure data in slots) before
     any honest second pass.
   - **load answer step (2026-11-28): phase/2 settled.** The PIMOS
     Manual V3.0 (November 1991, pimosman Eman/e-proginfo.tex:494-497,
     PRINTED) says load:do/4 answers the atom `normal` (unload:do/5
     beside it `normal(FullPathName)`), MENDELS names PIMOS 3.0
     (install.e:22-24), and its KL1 half reduces `normal(X)` to `normal`
     itself for compile1 and save_library (main.kl1:116-120, 135-139)
     but passes load's Status on as it is (:140-144). The PIMOS run here
     answers `normal(Loaded)` (held 4.0 src/library/loader/modtbl.kl1:
     274-277). No held source reduces it (every load module and load:do
     caller in pimos and the IFS/ICOT archives, MENDELS, the manuals). A
     version mismatch, recorded; that PIMOS 3.0's loader matched its
     manual is INFERENCE. Fixed by an OURS adapter on the PSI side
     (`mendels.adapt_load_answer`): exactly that string becomes the
     packet MENDELS's own no-file branch makes PIMOS send,
     `io(0, "loaded_library(normal)")` (OBSERVED byte for byte in a live
     run without mdllibrary.exe); anything else is refused; the tape
     keeps PIMOS's string. field_tree's "file not exist" is held
     behaviour: no tree.field in the archive or in readme.e:198-202's
     SYSTEM listing, and field_tree save/2 writes none for an empty tree
     (field_tree.esp:639-640). With phase/2 passing (and `{}` in heads
     and `X = {}` made the empty vector, pmi 30, KNOWN-PLAINTEXT, which
     mdl_ckutil message_type/2 needs to end), the system window adds
     `ERR: error '"compiler.msg"' not exist` (TEMP is empty, readme.e),
     the Top Menu waits for a pick, and the mendel_title process, told to
     exit, writes to its `permission(show)` screen under the base; the
     coordinator raises it and lifts the base whole. **Stop:**
     `simpos: bitmap_display save/7: winfb status 4`: 75,520 words over
     save memory's 65,536, the need `simpos/subsystems/window.md` §7
     predicted. Open decision: save memory on SDRAM (format change) or a
     lift that saves only the hidden part (TM-225 p10). The PIMOS side is
     unchanged (21 exchanges; tape re-recorded live; live screen =
     replay, `docs/simpos/screens/mendels_zone.png`).
   - **title raise step (2026-11-28): option (b) taken.** A restack
     (raise, HIDE, kill, output to a covered window) lifts a frame (a
     mixin window, whose under is save memory's cut form) only over the
     part it changes, the moved window's rectangle grown to the frames'
     boxes (TM-225 p10: a hidden window's image, "all or its hidden part",
     is saved; the mechanism OURS, `psi/standin/coordinator.esp`
     lift_all_in/2). The title screen's raise saves 4,564 words of the
     base, not 75,520; the most save memory holds over the run is 13,692
     words, 4,564 (the title screen's under) at the stop. The frames are
     the same as a whole lift's (master's stand-ins with save memory
     enlarged). SAVE_WORDS, the frozen format and the box are unchanged.
     The title screen then shows `loading... end` and `please return`
     and waits in its `:read` (title.esp:57). **Stop:** every process
     waits (`would suspend: no process is ready`): the title read, the
     Top Menu's read and the FEP, and PIMOS has aborted the MENDELS job
     (below); screen
     `docs/simpos/screens/mendels_title_raised.png` (live = replay). The
     RETURN is not typed: no held document asks for it (readme.e/.j
     prescribe only the user path; manual.e/.j and install.e/.j say
     nothing of the title screen), so the read is an honest stop. With
     the PSI side no longer stopped, PIMOS goes on for 7 more exchanges
     (21 -> 28, the first 21 identical): device 62 closed, esp_utility's
     set_MENDEL_directory and directory_name("temp") (answered
     `>sys>user>MENDELuser>TEMP>`) for mdl_comp.kl1 wt_message/1, which
     writes load:do's messages to TEMP>compiler.msg after the load, and
     the loader's stream closed; then del_file/3 asks PIMOS's file
     service for the directory `>sys>user>MENDELuser>TEMP`, the runner's
     FEP (fep.py's home files, not the PSI's file system) answers
     `abnormal`, and PIMOS aborts the job (OBSERVED on its console:
     `Unification failure ... normal([delete("compiler.msg",D),...]) /
     abnormal`, `Job 4 was aborted .`). So the KL1 half is dead at the
     stop; on the real system PIM's FEP was the PSI, which has that
     directory (install.e Step 1): our harness's gap, next on the PIMOS
     side. The ESP half read compiler.msg before the KL1 half began to
     write it: a race in the held code (end_pipe/3, main.kl1:162-164,
     waits only on load:do's Result), and here also the bridge's order
     (PIMOS runs only when the PSI asks for an exchange, OURS), so the
     earlier `compiler.msg not exist` line may not be the real system's.
     Past the read (read, not run): title.esp:58's `:hide` of a top
     standard_io_window is refused by the stand-in
     (standard_io_window.esp:384).
     kl0's order matters for this stop: the title process runs only when
     the main process waits (OURS scheduling); had it run at `:exit`,
     before resume/0, its screen would have been uncovered, no raise at
     all, and its read would wait under the base unselected.
   - **FEP store step (2026-11-28): one file store, the PSI's.** A
     device PIMOS makes by 201-205 (read/write/append open, directory,
     make_directory) is now the PSI's, as 601 already was
     (`mendels.BRIDGED`; routed by command code, no path looked at), and
     the held `pimfep##pimos_file` / `pimos_directory` answer it from the
     PSI's tree (`docs/fep_services.md` §6.2's handlers). The KL1 files
     are placed in that tree where install.e puts them (`mendels.
     row_files`, the bytes fep.py gave, so the load is unchanged); the
     SIMPOS methods the handlers send are kl0 models
     (`psi/simpos_files.py`, selectors and argument order HELD, bodies
     OURS). Two kl0 fixes were needed: a 16-bit code of row 0x23 with no
     JIS letter (0x2323, ...) was read back as row 0x21 punctuation, so
     mendel.exe came through altered and PIMOS refused it ("illegal
     unloaded file (Checksum Error)", OBSERVED); and strings keep their
     codes, so a 4,001-character getb is not re-encoded per element (about
     15 s a getb before, MEASURED; the live run now takes 85 s, as
     before the step). **Result:** PIMOS loads and relinks as before,
     del_file/3's 204 on TEMP is answered 1 (231 of the missing
     compiler.msg 5, which `delete(FileNmS,_)` takes; 235 1), and
     wt_message/1 writes TEMP>compiler.msg (276 bytes, the loader's four
     lines) into the PSI's TEMP. **The job no longer aborts**: PIMOS's
     console ends at `Relink Succeeded`, the KL1 half waits for the ESP
     half's next message. Stop and screen unchanged (every process
     waits; `mendels_title_raised.png`, live = replay). Tape 28 -> 103
     exchanges, none of the old ones identical (the first now carries
     mendel.exe's 201): the string I/O is the same messages but for
     69-73 (wt_message/1's second directory_name) and the loader
     stream's close, which the abort used to cause. **compiler.msg not
     exist stays:** the ESP half opens TEMP>compiler.msg in the exchange
     that delivers loaded_library (74); PIMOS's 204 comes at 82 and its
     202 at 99, after set_MENDEL_directory and directory_name round trips
     that wt_message/1 needs first. So in the held code the write trails
     the answer by about eight FEP round trips; that the real system,
     too, showed "not exist" at that point is INFERENCE (the order here
     is still the bridge's, OURS).
   - **title step (2026-11-28): the RETURN, on to the Top Menu.** The
     title screen asks for RETURN itself (title.esp:55-57), so one RETURN
     is typed (`mendels.TITLE_LINES`, OURS input) on the coordinator's
     event stream, the live view's keyboard path, at the next moment both
     sides are idle and only while the selected window shows "please
     return" (`mendels.asks_return`). The coordinator gives it to the
     title screen; its `:read` takes it. title.esp:58's `:hide` of the top
     standard_io_window now runs: TM-125 PDF p16 (PRINTED-INTERFACE, "the
     part where no other window is exist will be kept as displayed"), read
     as the manipulator's HIDE (TM-125 p8, INFERENCE). The screen is
     lowered under the base, and the base is selected. `:kill` follows,
     and the title process ends. A killed standard_io_window now leaves
     the stack before the windows above it are laid back
     (coordinator.esp take_away/2, OURS). Before, the base kept 4,564
     words of empty screen. **Stop:** every process waits, and MENDELS's
     ESP device process is in phase.esp top_menu/0's `:read_window`
     (:91): the Top Menu waits for a click (manual.j:127, 158). Screen:
     `docs/simpos/screens/mendels_zone.png` byte for byte (live =
     replay). Save memory peaks at 13,692 words as before and is empty at
     the stop. Tape 103 -> 104 exchanges (the first 103 identical; the
     new one empty both ways). No held document scripts a session.
     manual.e narrates the demonstration video, and manual.j §4 gives
     procedures ("Top Menuのbindを★ ...") but no run; the first pick is
     the lead's choice.
   - **Top Menu step (2026-11-28): the first pick, and MENDELS in the
     live view.** The lead's choice: manual.j §4 in its printed order,
     its first procedure. That is §4 (1) 《一般のオブジェクトの作成》 step [1]
     (:221), "Top Menuのbindを★（change faze?にはYesを★）". So one left
     click on the Top Menu's `bind` is given (`mendels.TOP_PICKS`, OURS
     input, at the item's place (491, 29)) on the coordinator's event
     stream at the next idle moment after the RETURN, and only while the
     held read of phase.esp:91 waits (`mendels.top_menu_waits`). From the
     top phase no "change phase?" menu comes: check(top, _, 1) at
     mendelmain.esp:305 sets the phase without asking, so no Yes is
     clicked. **Stop:** every process waits, and MENDELS's ESP device
     process is in piping.esp piping/2's `:read_window` (:25-27), the
     bind phase's loop. Screen: `docs/simpos/screens/mendels_bind.png`,
     the zone with `bind` reversed (live = replay). Step [2] (:222) asks
     for "a MENDEL net" made with create etc. §4 names no net, and the
     section it points to (:326-373) names no item, name or position, so
     the run stops there. A probe past it, not taken: a click on `create`
     is refused, because espc refuses the held bind_window/2 through
     compare_name/2's built-in equal/2, which has no witnessed opcode.
     Tape 104 -> 105 exchanges (the first 104 identical; the new one is
     empty both ways). MENDELS also runs in the live view
     (`tools/simpos_live.py live --program mendels`). There a person
     clicks the Top Menu, PIMOS is played from the tape (or run itself
     with `--pimos PROMPT.pkl`), and the clicks take the scripted pick's
     path.
   - **Create step (2026-11-28): equal/2, and the graphic editor's
     `create`.** espc compiles equal/2 as `==` (blt 62): PRINTED, the ESP
     manual's macro table (program-e.tex:7161, `X == Y` generates
     `equal(X,Y)`); KNOWN-PLAINTEXT, kappa2's kappaMDM_parse
     (KP_MDMPAS.ESP:1338, :1349 -> `blt 62` @1073, @10be). bind_window/2
     compiles, and a second scripted click, on the graphic editor's
     `create` (569, 50) (manual.j:222; each section 5 recipe's first
     click, :329 ...), opens the temporary_menu `create` (extern_port ..
     state). **Stop:** MENDELS's ESP device process waits in that menu's
     read (bind_window/2, bind_win.esp:110-115). Screen:
     `docs/simpos/screens/mendels_create.png` (live = replay). Tape 105
     -> 106 exchanges (the first 105 identical). The item, its name and
     its place are the net, which the owner draws in the live view
     (owner decision 2026-11-28): `tools/simpos_live.py live --program
     mendels --pre psi/live_sessions/mendels_create.script --pimos
     COPY.pkl`.
   - **The create step's drives (2026-11-28; owner: "quickcheck style
     drives to exercise the system").** `psi/mendels_drive.py` (OURS
     input): a fixed net and seeded, shrinkable drives of the bind phase.
     They found, and espc and the stand-ins now have, not/1 and
     increment/2 (KNOWN-PLAINTEXT, kappa2 VOL2.ESP and hash.esp),
     decrement/2 (INFERENCE), atomic/1 (blt 14, KNOWN-PLAINTEXT
     hash.esp:145), retrieve_item/3, an inferior pmacs_window's
     get_mouse_dot_position/3 and `$` in an atom (INFERENCE); MENDELS
     refused 356 -> 209. Left, ranked: directory delete/4, gett/2 on a
     syntax error, a slot inside a structure (setting.esp max_other/3),
     and the marker loop (set_marker_size/4, then read_sense/2 polling),
     where **drawing any part of a net stops**, the fixed net and the
     owner's live view alike (`psi/readme/mendels_drives.md` "The create step's drives").
   The stand-ins added for it are listed in `psi/readme/mendels_link.md` "MENDELS".

   **The end of manual.j §4 (2026-12-27): RUNS-NO-ORACLE.** A formula is
   proved by the tableau on PIMOS, its arbiter made part of example1, and
   the program compiled and run (`psi/readme/mendels_drives.md` "The TSL
   formula, proved and run"). The §3 row stays NEEDS-SIMPOS: it is the
   KL1 half alone.
2. **aligndp (No.55) and logisim (No.59).** Each has one ESP file
   (`dna3d.esp`, 503 lines; `simulation.esp`, 1,691) that reaches the
   KL1 half through `pimfep##as_pimos_string_io_device`, the FEP string
   I/O SIMPOS's login already uses. Their KL1 halves stopped only at
   float in the first sweep (aligndp at once, logisim past the
   Listener's take); in the rerun, with float in, both are still
   compiling at the 60M budget (undetermined).
   **aligndp: done 2026-12-26** (`psi/aligndp.py`, `psi/readme/aligndp.md`):
   both halves run linked, DEMO's session to `q` at "END>", the six held
   triples aligned and shown in colour. RUNS-NO-ORACLE.
3. **alignsa (No.56) and lsirout (No.58).** One and two ESP files (547
   and 756 lines), the same string-I/O link; their KL1 compiles were
   still running at the budget (undetermined).
   **Both done 2026-12-26.** lsirout (`psi/readme/lsirout.md`): INSTALL's
   session to its end, the held net routed. alignsa
   (`psi/readme/alignsa.md`): DEMO's session to the CTRL-C and `a` DEMO ends
   it with; with short loops (OURS input) to the program's own
   `exit(y)>`; `sa.` to its own end is of the order of 10^12 instructions,
   not run. RUNS-NO-ORACLE each.
   **examds (No.67)**, the largest ESP half of the PIMOS applications (272
   classes), runs linked since 2026-12-27 (`psi/examds.py`,
   `psi/readme/examds.md`), PIMOS on the native emulator. RUNS-MATCHES:
   its diagnosis of a packet switch with a part broken by us names the
   part, and the switch's seven outputs are the sequence its authors
   recorded (super.esp get_output3); its learning writes the archive's
   mdl_tree3 and mdl_tree4. Section 3's row is the KL1 half alone at the
   sweep's 60M budget.
4. **sme (No.32) and colodex (No.66).** sme has 16 ESP files; colodex
   one 320-line `demo.esp` with the string-I/O link, but 30,232 lines of
   KL1, now past the old set_constant stop and compiling at the budget
   (in `process2.kl1`, the third file, at 80M).
   **colodex: done 2026-12-27** (`psi/colodex.py`, `psi/readme/colodex.md`):
   co-LODEX itself, 152 modules and `demo.esp` linked, `adder8:go.` to its
   `q`: a design of 1436 basic cells and 21 ns. RUNS-NO-ORACLE. sme is not
   started.
5. **dulcinea (No.42): both halves run 2026-12-27** (`psi/dulcinea.py`,
   `psi/readme/dulcinea.md`): the papers' goal to `quit`, with the good and
   the bad parameters. RUNS-DIFFERS: every sentence of the two texts
   `doc/nlc/nlc2.tex` prints (in English) is generated, in order, and one
   paragraph more, from beliefs the archive holds.

5. **quixote (No.11) and helic2 (No.54)** (2026-12-27): both halves run, on
   PIMOS and SIMPOS together, to the end of their sessions. RUNS-DIFFERS
   both: QUIXOTE gives six printed answers of seven, and the seventh with an
   extra one (`psi/readme/quixote.md`); HELIC-II finds 13 crime trees where
   its paper counts 12 (`psi/readme/helic2.md`). Section 3's rows are older:
   a sweep's results are needed to print them again.

6. **cbcdss (No.69), 2026-12-27** (`psi/cbcdss.py`, `psi/test_cbcdss.py`,
   `psi/readme/cbcdss.md`; screens `simpos/screens/cbcdss_*.png`). Both
   halves run, linked by `car##car_top`: 60/60 KL1 modules compiled by
   PIMOS, 114 ESP classes with nothing refused. The table's row (§3) is
   the KL1 half alone at the sweep's 60M budget; the compile needs 975M
   instructions. Against car.doc's session:
   - initialize, analyze (all eight commands), retrieve, combine, build and
     graphic each run to their end with PIMOS back at `Shell>>`;
   - **RUNS-MATCHES** where a held file is the program's own output: the
     problem analyzer writes Aircon6.anal, its `save` Aircon6.a_save, and
     the case merger REF10.case, code for code;
   - RUNS-NO-ORACLE elsewhere. The coordinator, with the rule network made
     here from circuit.rule (the held failN.exe is damaged and cut short),
     finds no solution as released: the release joins modification
     knowledge to goals on two different spellings of a case's name. With
     the names joined by a facts file of OURS it repairs three flows and
     lists 22 solutions; the first one's block diagram (112 blocks) is laid
     out, shown, and one block's source case opened beside it.
   It needed PIM/m's goal priorities in `pimnative run` (`--priorities`, the same as `--prio`):
   under the one LIFO its rule translator silently made a wrong network. A
   row of §3 that uses `@priority` may differ for the same reason.

## 7. Running it

```sh
# natively (2026-12-27; ref/native/README.md "Running"): one PE, from the
# exported prompt, then the rows with `pes` on their PEs (M5_CACHE: the
# slim machine, MULTICORE.md); both write DIR/NAME.json as --run does
python3 -I ref/native/export_image.py PROMPT.pkl SNAP
python3 -I ref/native/ifs_native.py --run SNAP DIR --jobs 4
M5_CACHE=slim.pkl python3 -I ref/native/ifs_native.py --pes DIR
python3 -I ref/native/ifs_native.py --compare DIR     # against the committed summary
# the generated tables of this page (sections 3 and 4)
python3 -I ref/pimm/ifs_sweep.py --write
# the rows, their archives and budgets (no model run)
python3 -I ref/pimm/ifs_sweep.py --list
# the sweep: every row, forked from the prompt checkpoint (R8's)
python3 -I ref/pimm/ifs_sweep.py --run PROMPT.pkl DIR --jobs 10
# some rows, or a long run with a larger budget
python3 -I ref/pimm/ifs_sweep.py --run PROMPT.pkl DIR --budget 1200000000 aya+alt
# the outcome table and the ranking, from a run or the committed summary
python3 -I ref/pimm/ifs_sweep.py --report [DIR]
# the committed summary, refused if it classifies a row otherwise
python3 -I ref/pimm/ifs_sweep.py --summary DIR
# a partial rerun (the rows a model change can alter) into the committed summary
python3 -I ref/pimm/ifs_sweep.py --summary --update DIR
# the checkpoint-free check (run_tests.sh)
python3 -I ref/pimm/ifs_sweep.py --check
```

PROMPT.pkl is the machine at the shell's prompt, as R8 and MP1 use it
(`lockstep_shell.py` header): the IPL's link saved by
`longrun_ipl.py --reference --save LINK.pkl` (15-50 min), then
`longrun_ipl.py --load LINK.pkl --go --fep --save-prompt PROMPT.pkl`;
about 1.1 GB, not committed.
The sweep of 2026-11-26 ran every row, ten at a time, in 2,504 s on a
16-core machine at a load average of 150 to 250 (each fork about 40,000
to 50,000 instructions a second, 250 MB). aya+alt was run on its own
with `--budget 1200000000` and stopped at 371,289,179 instructions; its
row's budget is now 400M so that a plain sweep reproduces it.
The rerun of 2026-11-27 (master bc9a6dd3): LINK.pkl in 987 s (16.5
min), PROMPT.pkl from it in 41 s, the sweep ten at a time in 2,159 s at
a load average of about 7 before it started, and aya+alt alone with
`--budget 1200000000` beside it in 1,698 s, stopping at 371,289,179
instructions again (the plain sweep's 400M row the same). The
results go to DIR (NAME.json each, the window's last 200,000
characters); `--summary DIR` writes `docs/ifs_sweep_results.json` (the
stop, the error lines, the window's last 4,000 characters, the written
files, the loads), which `--report` and `--check` read without a
checkpoint.

## 8. Injections

`--check` (in `run_tests.sh`) makes these, in its own process, against
the committed summary; each must be reported for exactly the rows
named. OBSERVED 2026-11-28, against the summary after the fourth
partial rerun and the GDCC programs' rows (the stop rows are the first
row with a model stop, or with a float stop when none is left: p_chal
then; between the fourth rerun and those rows no row had a model stop
and it was mmi, OBSERVED with the same reports). Since processor_profile
(2026-11-30) p_chal stops at the FEP and the first model stop is
p_chal_gdcc3's: the first two injections report p_chal_gdcc3, and
ERROR_MARK's adds p_chal_normon (OBSERVED 2026-11-30). Since the meter
and set_vector_element's exception (2026-11-30) p_chal stops at a model
stop again and is the stop row, and ERROR_MARK's adds p_chal_gdcc3
(OBSERVED 2026-11-30); still so since the records are installed as
VPIM's firmware installs them (p_chal's stop `string index 6`,
`--check` PASS, 2026-11-30). Since processor_profile's terminate moves
the index (2026-11-30) no model or float stop is left: the stop row is
the first `failure:` row, dpool, its stop made a model stop and then a
float stop; ERROR_MARK's adds p_chal (OBSERVED 2026-11-30):

| Injection | Reported |
|---|---|
| the stop row's stop removed (`nothing left to run`); with no model or float stop left, a `failure:` row's stop made a model stop | ppss since E1 (a model stop again; OBSERVED 2026-12-04); dpool before (p_chal until 2026-11-30, p_chal_gdcc3 for a while that day) |
| the stop row's stop made a float stop (and classified `float:`) | ppss since E1 (OBSERVED again 2026-12-27); dpool before (p_chal until 2026-11-30, p_chal_gdcc3 for a while) |
| mgtp's printed value made its own window line, `21497 reductions` (the match path) | mgtp |
| `needs simpos` dropped from aligndp | aligndp |
| ERROR_MARK made to match nothing (the window's error lines unseen) | aya, dulcinea, h907_nseq+alt, ldlib, ldlib+alt, ldlib_mended, p_chal, p_chal_normon, pmonitor, ppss (OBSERVED 2026-12-27, on the merged results; before the native sweep also dpool, mmi, p_chal_gdcc3 and not dulcinea) |
| the Listener's ` Error>` rule removed (LISTENER_ERROR made to match nothing; 2026-12-04) | the row whose stop is that report: ppss since 2026-12-27 (OBSERVED), mmi before |
| a deadlock's report put in a window (2026-12-27) | that row, a `failure:` (laputa, OBSERVED) |
| mgtp's printed value altered (the archive lookup, `oracles`) | mgtp |

And one in the source (applied, run, reverted from a copy, `--check`
PASS again): `classify` with its float branch removed (every refused
instruction a `model:` stop). Against the first sweep's summary it
made `--check` FAIL on exactly the eight float rows (ppss, mmi,
rodin+alt, aligndp, celplace, examds, logisim+alt, seqanal+alt).
The rerun's summary has no float row, and the same injection left
`--check` PASS (OBSERVED 2026-11-27); so the float-stop case above now
also checks that the injected stop is classified `float:`, and with
the branch removed `--check` FAILs on that case alone (OBSERVED).
After the second partial rerun the summary has a float stop again
(mssd), and the same injection makes `--check` FAIL on mssd's pin
alone (OBSERVED 2026-11-27, a private copy; again after the third
partial rerun). After the fourth it FAILs on the pins of mmi and mssd,
the two float stops, and nothing else (OBSERVED 2026-11-30, a private
copy of the tree). Since the float stubs no row has a float stop, and
the injection FAILs `--check` on the float-stop case alone (`stop of
p_chal_gdcc3 made a float stop`, NOT as predicted; OBSERVED 2026-11-30,
a backup restored with `cp` and `cmp`).

And `Raised> ` taken out of ERROR_MARK (a private copy, restored with
`cp` and `cmp`, 2026-11-30): `--check` FAILs on p_chal_normon alone
(RUNS-DIFFERS, the GDCC shell's exception unseen).
`Exception> ` taken out of ERROR_MARK (a backup restored with `cp` and
`cmp`, 2026-11-30): `--check` FAILs on p_chal_gdcc3 alone
(RUNS-DIFFERS); `Exception> ` taken out of classify's `failure:` rule:
FAILs on p_chal_gdcc3 alone (classified `compile:`).
` Error> ` taken out of ERROR_MARK (a backup restored with `cp` and
`cmp`, 2026-12-04): `--check` FAILs on mmi alone (RUNS-NO-ORACLE);
`LISTENER_ERROR` taken out of classify's `failure:` rule: FAILs on
mmi alone (classified `compile: Error> multiply_keyed_bag ...`).

`--check` also runs `services_check`: the runner's directory and
written-file services (section 1) on a bare `fep.Fep`, no checkpoint,
16 requests and their answers (the root and `>sys>user` opened and
listed, `listing("sys")`, `"*"`, `"cohlex"`, `"*.*"` with the
directory in it, `"*.mac"`, `a.mac.1` opened and `a.mac.2` not,
`HOME>cohlex>..` opened and its pathname, `>sys>other` refused, 221 on
a written file). Injections into a private copy, OBSERVED 2026-11-27,
the services lines reported all of them: the root and the way not
served (4: the root and `>sys>user` answered 5, their 237 FepError);
no wildcard listing (4: 237 FepError for each wildcard but `*.*`); the
wildcard matched against the whole entry, version and all (1:
`*.mac` empty); directories not listed (4); no versioned open (1);
`..` not resolved (2: 5, and 221 FepError); no 221 on a written file
(1). Each is written in `services_check`'s docstring. The oracle check finds all 19 printed values in the archive files their
rows cite.

`set_vector_element`'s exception is no longer on the reference model
alone (2026-11-30, owner decision item 4): the Bluespec core reports it
the same way (`bsv/PimmStages.bsv` rules `svScan`..`svOut2`,
`bsv/PimmShBox.bsv` `exception5`), and `ref/pimm/lockstep_svex.py` (8
parts, 6998 trace lines, in `bsv/run_pimm_lockstep.sh`) runs each kind
on both models, its Bluespec injections in its header. The sweep
itself is model-only (`ifs_sweep.py`): p_chal_gdcc3's row is not run
on the core. The IPL image's own `exception_table:translate1/4` reads
a kind-2 (out_of_bounds) Info only as `{Pe, Mod, Offs, ArgV}` and fails
on the five-slot form; PIMOS's `excpt_tbl.kl1` takes both.

**The two translators compared, 2026-11-30** (owner's decision, "Yes
to all": four slots if the image's translator is the one PIM/m used,
else keep five). Kept: five slots, still INFERENCE.
- The IPL image's `exception_table` (`pimm_ipl.kbn`, HELD object;
  `asm/kl1decomp.py exception_table translate1/4`, `kind_table/2`) is
  `translate/4`, `translate1/4`, `kind_table/2`, `builtin_table/4`:
  other text than the held source (3 of 14 predicates shared,
  `docs/binary_reverse_engineering.md`). Its `translate1/4` lists kind
  0 (illegal_input, five slots), 7 (three forms), 8 (five), 9, 10, 11
  (six forms), 12 (two), 13 (four forms), 14, 15, 16; kinds 1 to 6
  (range_overflow, out_of_bounds, integer_overflow,
  integer_zero_division, invalid_floating_point_operation,
  arity_mismatch) only through its last clause, `{Pe, Mod, Offs,
  ArgV}`, the kind named by `kind_table/2`. It is code "only enough to
  load PIMOS" (`docs/pimos_binaries.md`): its translator serves the
  shoens the IPL itself runs (`ipl_monitor/3`, `bios_monitor/3`).
- PIMOS's kernel `exception_table`, the one user programs reach once
  PIMOS is loaded: `pimm_kernel360E.sav` (HELD object, "PIMM KERNEL
  3.600, 25-Nov-93", first of the files `pimos.ipl` loads; no patch
  file carries the module, `asm/savsrc.py --modules`) has the held
  source's 16 predicates, 16 in common (`asm/savsrc.py --diff
  exception_table`; the source `kernel/builtin/excpt_tbl.kl1`, PIMOS
  version 3.600 of 20-May-93, `kernel/init/version.kl1`). Its
  `translate` reads, by the vector sizes in `asm/unlsav.py`'s listing:
  illegal_input 5; range_overflow 4 and 5; out_of_bounds 4 and 5;
  integer_overflow, integer_zero_division,
  invalid_floating_point_operation, arity_mismatch, undefined_module,
  undefined_predicate 4; illegal_merger_input 5; reduction_failure 3;
  unification_failure 3 and 5; deadlock 4, 5, 6; merger_deadlock 5,
  6; trace 3, 4; spy 5; raised 3: the source's clauses. Same release
  as the source by version and predicate set (3.600); clause by clause
  compared only for these sizes (reach, not depth).
- Who makes the five-slot kinds 1 and 2: no KL1 code in the held
  PIMOS raises them (no `exception_code#out_of_bounds` or
  `range_overflow` outside `excpt_tbl.kl1` and the macro file), so
  that clause is for the firmware (INFERENCE); the Listener's
  "ILLEGAL_INPUT & RANGE_OVERFLOW, OUT_OF_BOUNDS WITH
  POSITION_INFORMATION" (`debugger/listener/exception.kl1` 493-520),
  the shell's `msgs.kl1` 110-128, the manual's two forms
  (`e-shoen.tex` 495-521) and VPIM's three position kinds
  (`f_reduce_exception_handler.psl.c` f_Exception_Sub: illegal_input,
  range_overflow, out_of_bounds with a position, the rest without)
  agree.
- Against: the header's "FIRMWARE FORMAT" (91.7.4) lists four slots
  for kinds 1 and 2, and the PIMOS manual's Listener Example 34
  (`e-listener.tex` 6573-6582, PRINTED, November 1991, machine not
  named) prints `set_vector_element({0,0,0},3,D,new,E)` as
  `Exception>> out_of_bounds`, no `_at_arg`: the four-slot form. That
  Listener prints `Exception>>` and `Builtin >`, which the held
  3.600 Listener does not (` Exception> `, `   Builtin> `): an earlier
  Listener and, INFERENCE, an earlier system than the one held.
- Not settled: which form PIM/m's firmware made. The held microcode
  (`pimm.MEkbn`) would settle it. `lockstep_svex.py`'s site is in the
  IPL image, whose translator cannot read the five-slot form; its four
  out_of_bounds parts stay on a raw Report.

## 9. Open

- set_constant and float: done (the float merge); the rerun of
  2026-11-27 is the sweep after them.
- `wait_value` on a module and `get_heap_size` on one PE: done
  2026-11-27 (partial rerun, section 2). The Bluespec core still
  refuses wait_value on a module (`PimmStages.bsv`, `E unimp`): no
  lockstep reaches it.
- `wait_value` of a variable with itself, `enqueue_goal_to_processor`
  on one PE and `set_heap_alert`: done 2026-11-27 (second partial
  rerun, section 2). The Bluespec core still refuses all three
  (`PimmStages.bsv` 1016-1017: one variable twice `E unimp`; rule
  `toProcessor`, 1502-1513: a node other than 0 `E unimp`; no
  set_heap_alert at all): no lockstep reaches them.
- `enqueue_goal_with_priority` of more than 11 arguments, the guard
  `list`, `unification_failure` inside a shoen, and the runner's root
  directory, wildcard listing, versioned opens, `..` and 221 on a
  written file: done 2026-11-27 (third partial rerun, section 2). The
  Bluespec core still refuses more than 11 arguments with a priority
  (`PimmStages.bsv`, `E unimp`), has no `list` guard and no
  unification failure path: no lockstep reaches them.
- **A marked path does not mark the value on one PE** (2026-12-27;
  section 2, rodin_run). `Machine.bind_marks` (pimm.py) is on in
  `pimm_pe.py` and in ref/native's Systems and off in `pimm.py`, because
  the Bluespec core binds the same way (the lockstep compares them) and
  could not be built or run where this was found. Without it a vector
  that two paths reach can be updated in place, or a deadlock reported
  that is none; no one-PE row is known to meet either. To do: the same
  OR in the core's bind (`bsv/PimmStages.bsv`), `bind_marks` on, the
  lockstep pins re-recorded. **Owner decision (2026-12-26, "do
  recommended"):** do it. Not made yet: the core's lockstep has to be built
  and re-recorded in the same step. With the rule on,
  m1_gc, m3_gc and m4_shoen are identical on `pimm_pe.py` and natively,
  and m2_read passes natively; m5_boot, m6_mgtpn and s0_nq (their pins)
  were not rerun: m6 needs more than the 15 GB here.
- The heap alert and the runner's limit: get_heap_size's Size (67.1M)
  is not the sweep's 50M heap limit, so H9-07's 80% alert cannot fire
  before the runner collects; whether Size should report the limit
  when one is set is open (OURS either way).
- `clause_info`, `Goal@node(P)` of more than 11 arguments with P
  unbound (waiting packed, `{code, arity}` as the code word, OURS), two
  null vectors unified, the runner's `{WINDOW}` line, `ldlib_mended`
  and pmonitor+alt's second name: done 2026-11-28 (fourth partial
  rerun, section 2). The Bluespec core has none of the three model
  cases (no `clause_info`, more than 11 arguments at `@node` refused,
  no null-vector case in its unify): no lockstep reaches them.
- **The float wait: done 2026-11-30** (owner's decision "go": the
  revision of `asm/pimm_stubs.py`'s table, both models, every checkpoint
  and the core's hex rebuilt; section 4). mmi and mssd spend their
  budgets.
- **Owner decision: a mended file.** `ldlib_mended` is the only row that
  serves a file changed from the archive (two characters, section 1);
  the plain rows keep the archive's stop. Whether the sweep should hold
  such variants at all.
- The first stops outside NEEDS-SIMPOS (section 4, 2026-12-27) are the
  archives' own: ldlib's `misc.kl1` and its macro order, aya's misnamed
  file (its second try matches), dulcinea's `take` in a sequence (its
  second try compiles whole), ppss's wrapped lists, p_chal's GDCC v2.5
  package list on the held v3.0 (its second try matches).
- The undetermined twenty are all NEEDS-SIMPOS rows, not rerun
  2026-12-27: natively each would end in minutes (`ifs_native.py --run
  SNAP DIR --budget 20000000000 NAME`).
- **The multi-PE rows are run as placed since 2026-12-27** (section 2),
  natively; the next item is what stood before.
- The multi-PE six (mgtp_n, mmi, H9-07, multialign, dpool, whose
  benchmark asks for nodes 1 and 2, and p_chal_gdcc3, whose `gear(16,
  ..)` query places solvers on 16 nodes: owner's decision 2026-11-30)
  run on one PE now
  (their `@node` goals made here); on the multi-PE model (`pimm_pe.py`),
  whose agent owns that code, they are still to be run as placed. A
  packed `@node` goal of more than 11 arguments (mmi's) whose node is
  bound to another PE is thrown spread through `pimm_pe.throw`, which
  takes any number of arguments; not run (`ref_ifs_stops.py` binds the
  node to 0 on a one-PE System).
- mgtp's reduction count (R9's open item). Measured at four sizes
  2026-12-27 (section 2): a constant 2.3 to 2.5 % over the manual.
- GDCC: separated 2026-11-28, the runner typed into the wrong window
  (section 4); the query now runs (RUNS-DIFFERS: `^` for `**`, and
  the two answers in the other order). robot and p_chal are rows since
  2026-11-30 (section 4): p_chal as shipped is a GDCC v2.5 program and
  the held GDCC is v3.0 (no simplex package in its `shell.com`).
  `processor_profile` and the FEP's 120 and 124 are built (2026-11-30,
  reference model and fep.py); the Bluespec core still has no
  processor_profile (no lockstep reaches it), and the Bluespec FEP
  emulator (`bsv/PimmFepEmu.bsv`) does not serve 120 or 124. p_chal
  passes rmonitor's PSI meter (601 `paragraph##performance_meter`,
  OURS, 2026-11-30) and, since the records are installed as VPIM's
  firmware installs them and terminate moves the index past the stop
  (owner's decisions, 2026-11-30, section 4), gets past PIMOS's
  profiler and stops where p_chal_normon does, at the v2.5/v3.0 gap
  (`'Nonexistent package'(simplex)`); p_chal_normon there too; p_chal_gdcc3 ends
  in `set_vector_element`'s out_of_bounds, now reported (reference
  model and, since 174ff86d, the Bluespec core: `lockstep_svex`), index 15 of a
  1-node vector: the 16-PE query on one PE (INFERENCE, the path of the
  15 not traced, section 4); a deferred multi-PE row (owner,
  2026-11-30), with the multi-PE six below.
- cohlex: separated (section 4): the runner's directory service had no
  root; the model's own refusal of the failure is gone too.
- The runner's directory services are INFERENCE in form: what a PSI's
  FEP lists in `>` and `>sys>user` (here only the directories on the
  way to a served one), how its 237 matches a wildcard (here fnmatch's,
  a file without its version), that it resolves `..`; and they stay in
  the runner, not `fep.py`, whose tapes pin 237 with `*.*` alone.
- **The runner's heap limit, 40M: 2026-12-15** (section 1). rodin
  compiles to the end of `rodin.com` (847,808,363 instructions, 17
  collections, the Listener's 931 goals waiting), rodin+alt the same
  (846,183,039): RUNS-NO-ORACLE. The new variant **rodin_run** types the
  documented execution after the compile, USAGE:58's eight-processor
  example `rodin:go("ell", "ex1", "ex1", 8, 1, cancel).` (the masters'
  @node goals made on the one PE): RODIN announces its four phases
  (behaviour analysis, inference, register allocation, Verilog
  generation), writes `data>verilog>ell_vrg.dat` (18,377 bytes) and
  returns to the Listener, nothing left to run at 1,426,534,850
  instructions: RUNS-NO-ORACLE. USAGE:53's one-argument example takes
  current_node's count, 1 here, so gcls makes no master and fails
  (`Failure> cls_list: get_min_cost/ 3`, OBSERVED): a one-PE fact, not a
  model gap. The archive's own ell_vrg.dat (20,707 bytes, run not
  stated) differs from ours (mi_size 126 against 117; simulated
  annealing with a seed over eight masters): not an oracle. laputa is past its stop and still
  compiling at a 2G budget (in m_dict170.kl1; 37 collections, 11.6M
  cells live at the last): BUDGET, its end not observed (row budget 2G).
  The rows at 40M: rodin, rodin+alt, rodin_run, laputa. dulcinea
  (its row at 50M) still stops, at `heap full: past the heap limit`, and that
  is not the runner's arithmetic (OBSERVED 2026-12-15, with the
  allocations traced): the collection is asked for at
  set_string_element (88 instructions before the stop) and the same
  goal goes on copying a 1001-cell string per set_string_element with
  no goal switch, so the limit is passed before the collection the
  model makes only at a goal switch. aya+alt at 40M (one run,
  2026-12-15, not pinned) stops the same way: 822.9M instructions into
  the row, the collection asked for 88 instructions before, a 1001-cell
  copy per set_string_element. The cause: the model collects only at a
  goal switch, where VPIM's event check runs between reductions
  (f_SelfIntHandler; pimm_gc.py's docstring); pimm.py's `set_element`
  copying every time (the machine may update a string in place when its
  path is single, as set_vector_element does here, M92 p. 430) only
  makes the goal allocate faster. Either change moves the lockstep pins
  that hold the present rule (lockstep_shell LIMITS, ts_heap_full) and
  needs the Bluespec core (PimmGBox / PimmGcBox, set_string_element in
  PimmStages) to follow: a decision for the lead, not made here. Since
  2026-12-27 the runner asks for the collection earlier for these rows
  (`heap_insurance`), and neither change is needed for them.
- **colodex: done 2026-12-15** (PIMOS sweep, gaps.md "What next" 10).
  Its stop `complement at N` was the guard `complement(Integer,
  ^NewInteger)` (23:ED r_r) missing from pimm.py: now every bit inverted,
  a non-integer failing the guard, an unbound one waited on (the PIMOS
  manual e-builtin.tex 405-419, the only contract: VPIM deleted
  kblt_integer_complement; the firmware model's routine,
  `ref/pimf/arith.py` complement_3b20, is SYNTHETIC from the same page).
  The row's Par-Par test, `test_ex:t` (readme:117-133), then runs to
  its end: the Listener's next prompt, nothing left to run, the 931
  goals the Listener leaves waiting (mgtp_n's count). RUNS-NO-ORACLE (t
  prints nothing). Not tried: co-LODEX proper (readme 5(1), the goals
  of `co-LODEX/Sample/ex*.kl1` without string_io), Par-Seq, and the ESP
  half (`co-LODEX/FEP/demo.esp`); the row stays open on its ESP half
  (run_everything.py: a "both" row whose KL1 half runs is NEEDS-SIMPOS,
  2026-12-15). Test:
  `ref_ifs_stops.py` part 6, its injections in the header. The Bluespec
  core has no complement guard (no lockstep reaches it).
  **co-LODEX proper with its ESP half: done 2026-12-27** (§6 item 4).
- **The heap-full stop of the bullet above, in the linked runs
  (2026-12-26):** `psi/pimos_esp.py` keeps back 4,000,000 cells
  (`HEAP_INSURANCE`, 4,096 in pimm.py) and dulcinea compiles and runs. The
  sweep's rows keep the model's own value: the decision there is still the
  lead's.
- **A merger's input unified with a variable goals wait on, or with another
  input (2026-12-27):** refused until then (ppss's stop, and colodex's and
  dulcinea's linked runs); now VPIM's rule, `ref/pimm/ref_merger_wait.py`.
  The Bluespec core and ref/native do not have it.
- mendels: done 2026-11-27 (§6 item 1): the prompt asks the package
  name, and the two halves run linked as far as mendel_main's
  temporary_menu; since the temporary_menu step (2026-11-27) as far as
  mendel_window's `:create(#base, ...)` (lost window mixins). Next:
  stand in those mixins.
