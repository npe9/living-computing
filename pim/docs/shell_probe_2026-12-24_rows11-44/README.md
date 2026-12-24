# Shell probe, rows 11, 12, 37, 43 and 44 (2026-12-24)

Sessions at PIMOS's console on `ref/native` (`demo.py none --shell --n 4`,
the released `slim.pkl`) for rows 11 (the clock), 12 (`ipl_versions`,
`show_console`), 37 (defining a package), 43 (`Module!Local`) and 44 (the
calculator) of `docs/native_full_support.md`. They are the outputs of
`ref/native/shell_check.py --case clock --case local --case versions
--case package --case calc --out` this directory (all PASS);
`run.sh [NAME ...]` runs them again. `script_NAME.txt` is what was typed
(`<wait TEXT S>` waits for TEXT). `clk.kl1` and `lcl.kl1` are OURS test
modules, served as home files. Local paths in the outputs are written
`<repo>` and `~`. The clock case expects the host's date, so it is
recorded on 24-Dec-2026.

| Session | Row | Verdict | What it shows |
|---|---|---|---|
| clock | 11 | fixed (OURS clock, one HELD-SOURCE fix; also session midnight) | `clk:now(R)`: `R ={46013,7049136,"24-Dec-2026","01:57:29"}` (the host's local date and time); `on_after(3000)` and `on_after(1500)` wake after 3010 and 1510 msec (`in_time`); the Listener's `statistics` prints `1510 msec`; `clk:days(R)`, the timer server's own bignum arithmetic on the system timer, `days(46013)`; `date.` `24-Dec-2026 Thursday 01:57:37`; `who` the login at `24-Dec-2026  01:57:27` |
| local | 43 | fixed | `lcl!c(3, 0, X).` `X = 3`, `lcl!d(X).` `X = d`, `lcl!e(6, 7, X).` `X = 42`, `work::lcl!e(2, 3, X).` `X = 6`; `lcl!go(X).` `Public predicate>> lcl: go/ 1`, `lcl!nothere(X).` `Nonexistent local predicate>> lcl: nothere/ 1`, `lcl:e(2, 3, X).` `Local predicate>> lcl: e/ 3` (the held Listener's own reports) |
| versions | 12 | held behaviour | `ipl_versions` lists the 20 IPL files and their comments (`PIMM KERNEL     :3.600:25-Nov-93`); `show_console` gives `Type         : show_console` and `Job 2 was aborted`; `cn` answers |
| package | 37 | held behaviour | `package:define(pgpk2, work, 493, A).` `A = normal`; `get_all_packages` lists `pgpk2(normal(work),normal({{101,1},493}))`, `get_super_package` `normal(work)`; `remove_package` and `define_package` `protection_violation` |
| calc | 44 | held behaviour | `calculator.`: `10`, `1+2` and the manual's `(10+2'100)+16'FF/3>>8'7` each `>Illegal input!!`; `?` the help; an empty line leaves. Then `kl1cmp_macro_driver:makeUpGoals` shows why (below) |

## Row 11: the clock

PIMOS computes the date and time itself (HELD). When the system starts,
timer_server makes an FEP timer (310), asks it for `{Date, Time}` (304)
and keeps Date and the time equation, Time less the system timer
(`server/fep/fep/time_sv.kl1` `wait_date_time/2`, `compare/4`); a timer
device's `get_date_time` and `get_count` are then Date plus the system
timer plus the equation, whole days carried
(`server/fep/timer/timeSdvc.kl1` `get_date_time/5`, `adjust_day_time/5`).
The 304 comes in every session, in the first drive from the checkpoint
(OBSERVED with `PIMNATIVE_FEPLOG=1`: `[fep > 17 [304]]`, answered
`[1, 46013, 6183582]`). The system timer used to count instructions (423
a tick of 1/16 msec, the same on every run), and an alarm with nothing
else to run moved it forward, so a 2 s alarm took no time and the
Listener's `msec` was near 0; and the FEP's 304 answered the fixed date
20-May-1993.

OURS, `ref/native/src/clock.rs`: with `PIMNATIVE_WALLCLOCK=E` every PE's
system timer is the wall clock, in ticks since E, and an alarm waits for
its time (`Machine::timer`, `Machine::alarm_skip`). `demo.py --shell`
sets E to today's local midnight less one day per day since 20-May-1993
(not with `--det` or `--sim-clock`). `ref/pimm/fep.py` answers 304 with
DATE plus the whole days in its clock and the time of day (unchanged on
any instruction-counted run, whose clock is under a day). Both answers
come from one clock, so the time equation is exact and PIMOS's date and
time are the host's local ones.

midnight (session `midnight`, `script_midnight.txt`, not a shell_check
case: run by hand with `PIMNATIVE_WALLCLOCK` set so that PIMOS starts at
23:59:50): `clk:now` gave `{46013,86393113,"24-Dec-2026","23:59:53"}`,
fifteen seconds later `{46014,8634,"25-Dec-2026","00:00:08"}`, and
`date.` `25-Dec-2026 Friday 00:00:09`: PIMOS's own day carry. The same
session shows `timer_utility:get_date_string(46021, S)` gives
`"01-Jan-2027"` (two-digit day, as the clock case expects).

An alarm wait holds the console: Control-C and `quit` act when it is
due. The `100 alarms in a row with nothing else to do` guard of the
drive loop (src/serve.rs, src/threads.rs) is unchanged: each wait is one
round, but a program that sets 100 alarms in a row with no other work
or I/O would now stop there.

One HELD-SOURCE fix on the way: `change_element_size` refused element
size 1, which `bignum:shift_right` asks for when the day count is
divided out (`clk:days`); VPIM allows 1, 8, 16 and 32
(`interpreter/klb_body_blt_struct.psl.c` 3569-3577). `ref/pimm/pimm.py`
still refuses 1 (not ported).

## Row 12: `ipl_versions` and `show_console`

The commands are the module names (`shell/utils/versions.kl1` is
`ipl_versions`, `console.kl1` is `show_console`; e-version.tex 63-68
names `ipl_versions`); `versions` and `console`, tried before, are the
file names. `ipl_versions` asks the BIOS for its IPL comments
(`server/fep/fep/fep_sv.kl1` 311-315): PIMOS's own record, printed in
the manual's form. `show_console` is HELD behaviour:
`kernel/task/raisehdl.kl1` 135-141 takes the raise only when element 0
of the task's user record (`Info` slot 4) is 0, read as the super
user's uid (INFERENCE: the slot's layout was not traced; `shutdown`,
which passes, runs through `privilege:execute`, a general request
`execute_super`, `server/user/privilege.kl1` 104-108); this console logs in as `pimos`,
uid 101, so the general clause (143-148) passes it on as an exception
and the shell prints `Type : show_console` (`shell/main/msgs.kl1` 413)
and aborts the job. For uid 0, init's monitor does nothing with it
(`kernel/init/init.kl1` 309-311). `shutdown` passes the same guard only
because it runs through `privilege:execute` (`server/user/shutdown.kl1`
14).

## Row 37: packages

HELD behaviour, as the manual says: only the super user may create or
delete packages with `define_package` / `remove_package`
(e-proginfo.tex 148-155). The package pool is `8#775`, owned by
`super_pimos` (`server/module/mod_dvc.kl1` 24-26); adding and removing
need write permission (`kernel/table/ppool.kl1` 77-91,
`kernel/table/protect.kl1` `check/4`), which `pimos` (uid 101, not in
the group) lacks. `package:define/4` runs `package_body:define` through
`privilege:execute` and sets the owner to the caller
(`server/module/package.kl1`, `package_body.kl1`): it works, and the new
package is listed with owner `{101,1}`. Probe b's "not listed" was the
probe's own race (`pgtest.kl1` `pk1b` asked for the list without waiting
for the define).

## Row 43: `Module!Local`

The Listener finds a local predicate's offset itself (HELD,
`library/utility/modutil.kl1` `get_code`, `search_local`,
`local_predicate`: Offset = Q + 5) and calls the built-in
`module_offset_to_code`, which `ref/native` lacked. New handler in
`src/instr.rs` from HELD-SOURCE VPIM `klb_body_blt_cont.psl.c` 782-842
and `structures/str_code.psl.c` 1129-1157 (bounds, then the walk back to
the predicate's first instruction). Its stub was already in the image
(`asm/pimm_stubs.py`); `slim.pkl` is unchanged; `ref/pimm` not ported.

## Row 44: the calculator

HELD behaviour of this PIMOS. The calculator
(`debugger/listener/com_util.kl1` 98-138) reads a term, asks the macro
expander for `Ans := T`, and accepts only `normal(wrap#(true, _ = NUM))`
(`cal3`). The `:=` macro gives `Ans = Term` with an empty
pre-instruction vector (`macro/pimos/pimos/pimos.smac` 73-76,
`library/compiler/pmacsub.kl1` `convert_math_macro`), and the
expander's `makeUpGoals` drops an empty vector
(`library/compiler/driver.kl1` `flatten/4`, the `vector(Macro0, 0)`
clause; `stand.kl1` `expandTerm`). So the answer is `Ans = 10` with no
`true` (OBSERVED at the Listener, `print_depth(20)`), and `cal3` falls to
`Illegal input!!` for every expression. The calc session calls the
loaded driver directly: an empty vector gives
`G = vector({atom( =),variable("Ans"),integer(10)})`, a non-empty one
keeps the vector unflattened (the `non_macro` flag matches neither
stripping clause), so no input can give the `(true, ...)` form. The
image's driver is the patched one (`pimm_patch_driver360E.sav`,
module `kl1cmp_macro_driver`); the 1994 source gives the same. The
manual's example (e-listener.tex 4092-4111) shows another version.

## Injections, OBSERVED (2026-12-24, N = 4)

Each planted in the source, the binary rebuilt, the case run, the file
restored with `cp` and compared with `cmp` (same), the binary rebuilt.

| Injection | Where | Result |
|---|---|---|
| nohandler | `instr.rs`: the `module_offset_to_code` line of the handler table removed | local FAIL, all 8 checks: the run stops at `lcl!c(3, 0, X).` (Unimplemented) |
| minus1 | `instr.rs`: code = module + offset - 1 | local FAIL, 7 of 8 checks (not `X = d`): `lcl!c(3, 0, X)` lands in the predicate before, `Exception> arity_mismatch`, `apply( code$work::lcl:go/1$51 ,{3,0,X})` |
| noclock | `clock.rs`: `wall_ticks` always None (the instruction clock, the alarm still waiting) | clock FAIL, all 8 checks: the date is 33742 and the 3 s alarm never wakes (the clock no longer moves while the PEs wait) |
| nowait | `machine.rs`: `alarm_skip` neither waits nor moves the clock | clock FAIL from `,in_time]` on (6 checks): `100 alarms in a row with nothing else to do`, the run stops |
| nodays | `fep.py`: 304 answers the fixed DATE again | clock FAIL at the 4 date checks (`R ={46013,`, `"24-Dec-2026"`, `date.`, `who`); `days(46013)` and the alarms pass |
| ces1 | `instr.rs`: `change_element_size` refuses 1 again | clock FAIL at `R = days(46013)` and the 2 checks after it (the `days` goal raises `range_overflow_at_arg2` in `bignum:shift_right/7` and the Listener waits) |

Rows 12, 37 and 44 changed nothing; their cases guard the held
behaviour against a regression in the emulator.
