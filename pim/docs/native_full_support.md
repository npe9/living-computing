# ref/native: full PIMOS support (plan and checklist)

Owner, 2026-12-23: "get the rust emulator up to full support." The goal
is that every behaviour PIMOS 3.6 offers a user at its console works on
`ref/native` (the multi-core KL1-B emulator behind `MULTICORE.md`) as
the manual (`Eman/` in `docs/nonlocal/pimosman.tar.Z`) and ICOT's source
(`pimos/src/` in `docs/nonlocal/pimos.tar.Z`) say it should. PIMOS
stays ICOT's, unchanged: every fix is in the emulator or the console
stand-in (OURS), and follows what PIMOS expects (HELD, cited).

Out of scope by design: the cold boot from hardware, the microcode and
the mesh network (the F4/F5 track covers the faithful machine).

"Done" for a row: the behaviour is observed to work at `Shell>>` in a
committed session (`docs/shell_probe_*/`), an automated check guards it
(proven discriminating), and `MULTICORE.md` says it works.

## Checklist

Status: MISSING (seen not to work), DONE. "(HELD behaviour? check)"
marks a row whose cause may be ICOT's own code. The evidence for rows 1-15
is `MULTICORE.md` "What you can do at `Shell>>`" and
`docs/shell_probe_2026-12-23/`; for rows 16-52 (the second probe, which
replaced the UNPROBED rows 16-23) it is `docs/shell_probe_2026-12-23b/`,
named by session (`runs_index.txt` there). DONE in rows 16-52 means
observed to work in a committed session; no automated check guards those
rows yet, and "answered" means PIMOS got `normal` with no effect visible
at this console. e-modeexp.tex is notation only, with nothing to probe.

| # | Behaviour | Manual | Status | Work |
|---|---|---|---|---|
| 1 | A goal sent with `@node(K)` that runs past ~35,000 reductions answers (resource supply between PEs) | e-rsc.tex | DONE | S5, merge c8ee5e5d (2026-12-23): a foster parent asks again while short; demo goal `far` guards it; the Python port to `ref/pimm/pimm_pe.py` is in progress |
| 2 | Dead console after `set node = K` + a job, and after `G@node(K)` at the Listener | e-shell.tex 838-846 | MISSING | with row 1 if the same cause |
| 3 | The attention key (Control-C): abort the running goal, batch deadlock detection (`g`), job control | e-shell.tex 316-318, e-listener.tex 658-690, 1454-1472 | MISSING | next |
| 4 | Builtin exceptions raise and are reported (division by zero, not an integer, `@node` range_overflow) instead of stopping the run | e-error.tex, e-builtin.tex | MISSING | next. Also (probe b): an illegal merger input stops (row 45), and a call to an undefined module (row 23) |
| 5 | History recall `!!`, `!str`, `!N` at the shell and Listener (the window's `ungetb`) | e-shell.tex 374-397 | MISSING | |
| 6 | Files: write (`=> file`), `mkdir`, `cd` / `pushd` to other directories, wildcard `ls` / `listing` | e-shutil.tex, e-io.tex | MISSING | Probe b: request 202 (open for write) also stops the compiler's `!keep` and `!klb` (cp1, cp2) and `unload:do` (pg1); `cd(O, ">sys")` at the Listener gives `>sys not found !!` (lb4); rows 30-31 |
| 7 | Tracing and spying: `trace`, `spy_reduction`, spy points that fire | e-debug.tex, e-listener.tex | MISSING | |
| 8 | Profiling: `profile(G)`, `prof:go` (`create_profiling_shoen`) | e-tuning.tex | MISSING | Probe b: `shoen:profile/7` from a program stops the same way (row 22) |
| 9 | Priorities: `@priority` typed at the Listener (`enqueue_goal_with_priority`, 2 arguments); PIM/m's ready-queue priorities in place of the four S0 rules | e-kl1.tex, e-syntax.tex | MISSING | Probe b: probably also the cause of row 20 (a stop or abort acts only after the goals finish) |
| 10 | Windows: `=> window("name")` as a separate window; several windows | e-io.tex, e-stdio.tex | MISSING | Probe b: a window a program creates writes into the one console (io3, row 32); the Listener's `monitor(S, Name)` shows nothing (li) |
| 11 | Clock: the real date and time; Listener `msec` as elapsed time; timer I/O | e-ioutltim.tex | MISSING | Probe b: the timer device works on the stand-in's clock (row 28): `get_date_time` gives day 33742 (20-May-1993), and two 2000 ms alarms finish in a 3 s session (io2) |
| 12 | `versions`, `console` shell utilities in the loaded system | `shell/utils/*.kl1` | MISSING | |
| 13 | Pipes whose job ends with `<=` and no `=>` (primer's `grep <= file \| lc`) | `kernel/stdio/std.kl1` 281-296 | MISSING (HELD behaviour? check) | |
| 14 | Shutdown (`shutdown`, `yes`) ends PIMOS cleanly | e-shutil.tex 106, e-sysman.tex | MISSING | |
| 15 | Deadlock of a Listener-pool variable / merger deadlock reported via the batch collector | e-listener.tex 1454-1507 | MISSING (needs row 3) | |
| 16 | `shoen:execute/7` runs a goal in a shoen: `start`, then `terminated` on the report stream; `statistics` gives twice the reductions, descendants and goals sent with `@node` included | e-shoen.tex 290-293 | DONE | sh1 (`t1`: `statistics(0,206)` for 100 steps), sh5 (`t13`: 3 x 1000 steps on nodes 1-3, `statistics(0,6016)`) |
| 17 | Exceptions inside a shoen come on its report stream as `exception(Kind, Info, NewCode, NewArgV)`; binding NewCode/NewArgV replaces the goal: `reduction_failure`, `unification_failure`, `raised` (`shoen:raise/3`), `deadlock` (type 13) | e-shoen.tex "Report stream", "Occurrence of exception" | DONE | sh1 (`t3`), sh4 (`t8`) |
| 18 | The exception mask: a tag not in the mask goes to the outer shoen (here the Listener's `Failure>` prompt) | e-shoen.tex "Exception tag" | DONE | sh4 (`t7(1, R)`) |
| 19 | The resource bound for goals that are enqueued: `resource_low`, the shoen waits, `add_resource` + `allow_resource_report` resume it; with no resource at all it reports `resource_low` before running; `stop`, `add_resource` while stopped, `statistics` (still 1000), `start` | e-shoen.tex "Control stream", 291-293 | DONE | sh2 (`t10`, `t2f`), sh6 (`t16`) |
| 20 | `stop` or `abort` of a shoen or task that is running takes effect at once (the manual allows "not in a click of time", but not after the end) | e-shoen.tex 291-292, e-task.tex | MISSING | sh3 and sh6 (`t11`, `t12`, and `t11p`/`t12p` with MaxPrio 4000): for `fan(17)` (262,143 goals), `terminated` comes before `stopped` / `aborted`, and `statistics(0,524288)` is the whole run; tk5 the same for a task. A stop or abort before any reduction (sh1 `t4`, `t5`) and of a shoen parked at its bound (sh6 `t15`, `t16`) do work. Likely: the control goal (`shoen:control`, `kernel/builtin/shoen.kl1`:113-131) waits behind the shoen's goals on PE 0 because ready-queue priorities are not modelled (row 9; `ref/native/src/pe.rs`, S0's rules) |
| 21 | The resource bound stops a goal that runs as one tail-recursive chain | e-shoen.tex 290 ("execution is suspended") | MISSING | sh1 and sh2 (`t2(200000, R)`): bound 1000, `statistics(0,400006)`, no `resource_low`. The bound is checked only when a goal is taken from the queue (`ref/native/src/machine.rs` `taken_check`, 919-945); a chain of `execute` never is. What PIM/m charges per reduction inside a chain is not settled (INFERENCE) |
| 22 | A profiling shoen, `shoen:profile/7`, and its `profiling_information` | e-shoen.tex 291, 293-296 | MISSING | sh4 (`t9`): stops, `Unimplemented create_profiling_shoen`; no entry in `ref/native/src/instr.rs`'s builtin table (row 8) |
| 23 | A call to an undefined module raises `undefined_module` | e-shoen.tex "undefined_module" | MISSING | sh7 (linked with `!link_error warning`): stops, `Unimplemented execute_external: the module field` (`ref/native/src/instr.rs` `execute_external`, 1250-1275) |
| 24 | Tasks from the general request device: `execute/4` with `resource`, `name`; `terminated`, `statistics`, an exception (task form), `resource_low` and `add_resource`; on a task parked at its bound, `stop` gives `stopped/2`, and binding its CancelVar after raising the bound lets it finish; `abort/1` gives `normal`, `aborted`, `terminated` | e-rsc.tex "General request device", e-task.tex | DONE | tk1, tk6 (`k6`, `k7`). The ReasonAtom of `stopped/2` is a stream: an atom gives `illegal_message_to_PIMOS` (tk1_reason; HELD, `kernel/task/genRfil.kl1`:1382). On a running task the stop comes after `terminated` (tk4, tk5; row 20). Open (HELD behaviour? check): `status` while stopped reads `terminating([])`, not `{Cond, [stop(my_reason)]}`, and already shows the raised limit (tk6) |
| 25 | General request device queries: `id`, `absolute_id`, `connection`, `number_of_feps`, `setenv` / `getenv` / `unsetenv`, `status` (task, detail; `*`, brief), `general_request(IONode, User, Password)` with the stand-in's login | e-rsc.tex "Protocol" | DONE | tk1 (`q1`, `q2`), sy2 (`io2`). HELD: `task:node` is not set; PIMOS 3.6 sets `task:io_node` (`server/login/users/users.kl1`:382), and `shell/main/comexe.kl1`:345-346 has the `task:node` test commented out in favour of `task:io_node`, so the manual's "all tasks have task:node" is older than ICOT's code |
| 26 | Standard I/O from a program: `get_std(out)` with `putb`, `putt`, `putf`, `putl`, `tab`, `putc`, `print_depth`; the Listener's `in/1`, `out/1` | e-stdio.tex, e-ioutls.tex | DONE | io1 (`of1`), io5 (`of2`), lf, lc. Characters are JIS codes: `putc(#"*")` prints `*`, `putc(42)` prints `<002a>` (HELD encoding) |
| 27 | A string I/O device: `create` of an ESP class the FEP does not have answers `abnormal` | e-ioctrl.tex 1008-1017, e-strio.tex | MISSING | io2 (`sio1`): stops, `FepError ... create_string_io of 'my_device_package##string_io_example'` (`ref/pimm/fep.py`:625). Answering `abnormal` is the HELD contract; a real class needs an ESP object on the FEP |
| 28 | The timer device: `get_date_time`, `get_count`, `where`, `get_time_unit`, `set_time_unit`, `on_after`, `on_at`, `reset/1` (the abort line); `timer_utility` | e-ioctrl.tex 843-986, e-ioutltim.tex | DONE | io1, io2, io4 (on the stand-in's clock: row 11) |
| 29 | Files, reading: `current_directory`, `open(..., read(F))`, `pathname`, `attributes`, `getb`, `end_of_file`, `prompt`, `ungetb`; `abnormal` for a missing file; the directory device's `listing("*.*")`; Listener `attributes/1`, `listing("*.*", F)` | e-ioctrl.tex 581-842 | DONE | io1 (`fl1`, `fl2`, `dr1`), fm_prompt, fm_ungetb, le |
| 30 | `pathname/1` on a directory device; the Listener's `cd.` and `con(Atom)` and the compiler's `!cd` (which ask for it) | e-ioctrl.tex 780, e-listener.tex 3110, 3228, e-compiler.tex `!cd` | MISSING | io1_dirpath, ld, lc, cp3: stop, `FepError ... request [221]` on a directory; `ref/pimm/fep.py`:552 serves 221 on files only |
| 31 | Directories: `delete`, `undelete`, `deleted`, `purge`, `expunge` (device messages and Listener commands) | e-ioctrl.tex 800-842, e-listener.tex 3246-3281 | MISSING | dm_*, lis_delete, lis_undelete, lis_purge, lis_expunge, le (`deleted.`): stop, `FepError` requests 231, 232, 238, 233, 235; none served by `ref/pimm/fep.py` |
| 32 | A window of the program's own: `create`, `activate`, `putb`, `flush`, `prompt` work; `set_title`, `deactivate`, `show`, `set_position`, `reshape`, `set_font` are answered; `buffer:interaction_filter` on it | e-ioctrl.tex 291-580, e-iores.tex Example 1 | DONE | io3 (`wn1`, `wn2`), wm_deactivate, wm_show, wm_setpos, wm_reshape, wm_setfont, wm_prompt. Output goes to the one console (row 10) |
| 33 | Window messages `beep`, `clear`, `hide`, `select_buffer`, `set_size(char(C, L))`, `get_title`, `get_char_size`, `get_position`, `get_font`, `get_buffer_name` | e-ioctrl.tex 413-580 | MISSING | wm_beep, wm_clear, wm_hide, wm_selbuf, wm_setsize, io3_gettitle, wm_charsize, wm_getpos, wm_getfont, wm_bufname: stop, `FepError` requests 113, 145, 144, 140, 121, 131, 122, 125, 133, 146 (formats in `docs/fep_services.md`:215-235; not served by `ref/pimm/fep.py`) |
| 34 | I/O utilities: `buffer:character_pool`, `variable:pool2`, `variable:wrap` / `unwrap` | e-ioutls.tex 420-617 | DONE | io1 (`cp1`, `vp1`, `wr1`) |
| 35 | Atoms: `atom_table:get_atom`, `get_atom_name`, `intern`, `non_existent`; the atom device | e-proginfo.tex 7-87 | DONE | pg1 (`at1`, `at2`). HELD: the device is made by `create(^S)` on the atom request device (`server/atom/atomRfil.kl1`:41); the manual's `atom(^S)` is refused by PIMOS (pg1_atomcreate) |
| 36 | Modules: `module_table` (default package, super package, package info, `get_module`, `get_code`, `get_all_modules`), `dynamic_link`, `module:get_module_name` / `get_attributes` / `get_predicate_info`, the module device (`create`, `server/module/modRfil.kl1`:41) | e-proginfo.tex 88-383 | DONE | pg1 (`md1`, `md3`, `md4`, `pk1`) |
| 37 | Defining a package from a program: `define_package` and `package:define/4` | e-proginfo.tex 148, 427-446 | MISSING (HELD behaviour? check) | pg1 (`md2`, `pk1`): `define_package(pgpk, work, 457, S)` gives `protection_violation`; `package:define(pgpk2, work, 457, S)` gives `normal`, but `pgpk2` is not in `get_all_packages` and `remove_package` gives `protection_violation`. The check is the package pool's `add` for user `pimos`, uid 101 (`server/module/mod_dvc.kl1`:182-186); whether a real `pimos` login gets the same is open |
| 38 | The library from a program, and batch compiling: `compile:compile`, `relink:package`; shell `compile(["sq2"])`, `compile <= file("cmp.com")` | e-proginfo.tex 448-509, e-compiler.tex 168-200 | DONE | pg1 (`lib1`), bc1, bc2. HELD: at the shell, batch `compile` without `setenv task:package = work` fails, `module registration error : pimos:: sq2` (the shell's package is `pimos`) |
| 39 | Macros: PIMOS's (`string#`, `#"c"`, `~(...)`, `key#`), and a user macro module (`.mac`, `wrap#` rules) used with `with_macro` | e-compiler.tex 1081-1173, e-preproc.tex | DONE | pg1 (`mactest:mac`: `#"x"` = 9080), mac1 (`usemac:go(Y)`: `Y = 42`) |
| 40 | The compiler's `!` commands: `!help`, `!pwd`, `!show`, `!package`, `!message`, `!compile`, `!auto_link` + `!link`, `!working_packages`, `!define`, `!describe`, `!verify`, `!parallel`, `!alias` / `!unalias`, `!Relink`, `!revert`, `!top_modules`, `!make` (`nothing to make` after `!compile`), `!path`, `!link_error` | e-compiler.tex 294-952 | DONE | cp1, cp2, cp3, sh7. `!keep` and `!klb` write files (row 6); `!cd` is row 30. Open (HELD behaviour? check): `!get` prints nothing and `!undefine dbg` answers `undefined parameter :` just after `!define dbg 1` (cp1, cp3). Not tried: `!take`, `!preprocess`, `!load`, `!set` with a value |
| 41 | The compiler's `!ls` lists the directory | e-compiler.tex `!ls` | MISSING | cp1, cp2: `!ls` and `!ls *` print nothing, and nothing stops. Cause open (the shell's `ls` lists the home directory) |
| 42 | Listener commands: `G1 ; G2`, event-number lists, `history_length`, `prompt`, `alias` / `unalias`, `errors`, `display`, `operator`, `add_op` / `remove_op`, `statistics(on)`, `default_module`, `print_string_length`, `print_atom_length`, `print_variable_mode`, `rewrite_depth` / `length`, `printenv`, `getenv` / `setenv` / `unsetenv`, `remember` / `forget`, `display_variables`, `predicates`, `info`, `xref`, `number`, `change_macro`, `change_nodes`, `take`, `pwd(D)`, `dirs`, `def`, `pushd` / `popd`, `suspend` with the shell's `fore` (under `listener:listener`), `tracing`, `spy` / `spying` / `nospy`, `notrace_all` | e-listener.tex 1806-4135 | DONE | la, lb, lb2, lc, lf, lg, lh, lb5, lb6, lis_take. HELD: `remember(on)` is refused (`Illegal argument`), and commands with no argument (`alias_expansion`, `print_depth` in the inspector) read the next line as the value (la_aliasexp) |
| 43 | `Module!Local` calls a local predicate | e-listener.tex 1842 | MISSING | lis_local (`shtest!c(3, 0, X).`): stops, `Unimplemented module_offset_to_code` (no entry in `ref/native/src/instr.rs`'s builtin table) |
| 44 | The calculator | e-listener.tex 4092-4111 | MISSING | li, calc2: it starts (`>Hexa Calculator(? for help)`), but `10`, `10.`, `1+2` and the manual's own `(10+2'100)+16'FF/3>>8'7` all give `Illegal input!!`. Cause open (how the console line reaches it) |
| 45 | An illegal merger input raises `illegal_merger_input` | e-shoen.tex "illegal_merger_input" | MISSING | lb3 (`out(O).` with `O` remembered as `used`): stops, `Unimplemented 'merger input bound to (2, ...): illegal_merger_input, the firmware's exception path not decoded'` (`ref/native/src/instr.rs`:1926); row 4's kind |
| 46 | The inspector: `me`, a number to go down, `up`, `length`, `show`, `history`, `push_root`, `print_depth`, `list`, `monitored_terms`, `stream_auto_mode`, `query_mode`, `help`, `commands`, `exit` | e-inspecto.tex 559-1340 | DONE | li. HELD: `set_title`, `bigger` answer `Unavailable to listener window` |
| 47 | ParaGraph (`paragraph`) and the Performance Meter (`pmeter`, `rmonitor`, `amonitor`) | e-tuning.tex, e-listener.tex 3936-4067 | MISSING | lg: stops, `FepError ... create_string_io of 'paragraph##receiver'` (the FEP-side ESP receiver); tune_rmonitor, tune_pmeter, tune_amonitor: stop, `processor_profile ... is not ported` (`ref/native/README.md` "Not ported", `src/instr.rs`:3032) |
| 48 | User, group and login devices: `get_uid`, `get_info`, `status`, `authenticate`, `get_gid`, `get_login`; the super-user-only calls answer `abnormal` for this user, as the manual says | e-user.tex | DONE | sy1, sy2. The simple login at boot (`Login procedure starts.OK.`) runs in every session |
| 49 | Logging in as another user, such as `super_pimos` (needed for `register/3` user-defined servers, `get_all_info`, `uid(0)` tasks) | e-login.tex, e-server-m.tex 115-165 | MISSING | sy1: `register(probe_srv, {0,0,7}, R)` gives `abnormal` (HELD for a general user). The stand-in always logs in as `pimos`, uid 101 (`ref/pimm/fep.py`:224-230, `LOGIN`); a login option is needed |
| 50 | `change_password` | e-login.tex 189-211 | MISSING | sys1: prints `Old Password:`, then stops, `FepError ... io(112, b'') on pimos_standard_io_window`: the stand-in's `pimos_standard_io_window` string I/O device answers 104, 110, 111, 130 and 141, not 112 (flush) (`ref/pimm/fep.py`:399-426) |
| 51 | System management: `system_defined_servers:modules(L)`; the held startup files (`shell.com`, `login.com`) run at every start | e-sysman.tex 85-121, 453-480 | DONE | sys1 (`L = []`). Not tried: user programs loaded at IPL, `csp_atom_table_utility:save` (writes a file, row 6), the login handler's parameters (`pimos.conf`) |
| 52 | Network: remote login over TCP/IP or LIA-net, I/O nodes on other machines | e-network.tex | MISSING | Not tryable at this console. The stand-in would have to serve the FEP-side `pimos_remote_login_server` on a socket (`ref/pimm/fep.py`:195; `docs/fep_services.md` section 3) and `general_request(Fep, IONode, User, Password)` to a remote I/O node |

## Order

1. Rows 1-2 (the hang), then 3-4 (attention key, exceptions): these end
   sessions early for any user.
2. The second probe turned every UNPROBED row into DONE or MISSING
   rows (done 2026-12-23: rows 16-52).
3. Then 20 and 9 (a stop or abort that acts, priorities), 23 and 45
   with row 4 (exceptions that stop the run), 5-6 with 30-31 and 33
   (history, files, directories, window messages), 7-8 with 22 and 47
   (tracing, profiling, the tools), 10-11 (windows, clock), the rest.

Each row is its own milestone and commit. Keep `demo.py none --n 16`
(nq13 73712, nq12 14200, nq14 365596, MGTP/N unsat) passing at every
step. If a change alters what goes into `slim.pkl`, a new release must
be published and `MULTICORE.md`'s URL and hash updated.
