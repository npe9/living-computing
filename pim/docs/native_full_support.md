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

Status: MISSING (seen not to work), UNPROBED (not tried yet), DONE.
The evidence for each MISSING row is `MULTICORE.md` "What you can do at
`Shell>>`" and `docs/shell_probe_2026-12-23/`.

| # | Behaviour | Manual | Status | Work |
|---|---|---|---|---|
| 1 | A goal sent with `@node(K)` that runs past ~35,000 reductions answers (resource supply between PEs) | e-rsc.tex | MISSING | in progress (2026-12-23) |
| 2 | Dead console after `set node = K` + a job, and after `G@node(K)` at the Listener | e-shell.tex 838-846 | MISSING | with row 1 if the same cause |
| 3 | The attention key (Control-C): abort the running goal, batch deadlock detection (`g`), job control | e-shell.tex 316-318, e-listener.tex 658-690, 1454-1472 | MISSING | next |
| 4 | Builtin exceptions raise and are reported (division by zero, not an integer, `@node` range_overflow) instead of stopping the run | e-error.tex, e-builtin.tex | MISSING | next |
| 5 | History recall `!!`, `!str`, `!N` at the shell and Listener (the window's `ungetb`) | e-shell.tex 374-397 | MISSING | |
| 6 | Files: write (`=> file`), `mkdir`, `cd` / `pushd` to other directories, wildcard `ls` / `listing` | e-shutil.tex, e-io.tex | MISSING | |
| 7 | Tracing and spying: `trace`, `spy_reduction`, spy points that fire | e-debug.tex, e-listener.tex | MISSING | |
| 8 | Profiling: `profile(G)`, `prof:go` (`create_profiling_shoen`) | e-tuning.tex | MISSING | |
| 9 | Priorities: `@priority` typed at the Listener (`enqueue_goal_with_priority`, 2 arguments); PIM/m's ready-queue priorities in place of the four S0 rules | e-kl1.tex, e-syntax.tex | MISSING | |
| 10 | Windows: `=> window("name")` as a separate window; several windows | e-io.tex, e-stdio.tex | MISSING | |
| 11 | Clock: the real date and time; Listener `msec` as elapsed time; timer I/O | e-ioutltim.tex | MISSING | |
| 12 | `versions`, `console` shell utilities in the loaded system | `shell/utils/*.kl1` | MISSING | |
| 13 | Pipes whose job ends with `<=` and no `=>` (primer's `grep <= file \| lc`) | `kernel/stdio/std.kl1` 281-296 | MISSING (HELD behaviour? check) | |
| 14 | Shutdown (`shutdown`, `yes`) ends PIMOS cleanly | e-shutil.tex 106, e-sysman.tex | MISSING | |
| 15 | Deadlock of a Listener-pool variable / merger deadlock reported via the batch collector | e-listener.tex 1454-1507 | MISSING (needs row 3) | |
| 16 | Shoen and task control from user programs (resource limits, exceptions caught, shoen control streams) | e-shoen.tex, e-task.tex, e-rsc.tex | UNPROBED | probe 2026-12-23 |
| 17 | String I/O | e-strio.tex | UNPROBED | probe |
| 18 | Module and library management, atoms | e-proginfo.tex | UNPROBED | probe |
| 19 | Login, users | e-login.tex, e-user.tex | UNPROBED | probe |
| 20 | System management: IPL setup, startup, user-defined servers | e-sysman.tex, e-server*.tex | UNPROBED | probe |
| 21 | Network: TCP/IP, LIA-net | e-network.tex | UNPROBED | probe |
| 22 | Tuning tools: Performance Meter, ParaGraph (graphical) | e-tuning.tex | UNPROBED | probe |
| 23 | The rest of the Listener and inspector commands; I/O control and I/O utilities | e-listener.tex, e-inspecto.tex, e-ioctrl.tex, e-ioutls.tex, e-iores.tex | partly probed | probe |

## Order

1. Rows 1-2 (the hang), then 3-4 (attention key, exceptions): these end
   sessions early for any user.
2. The second probe turns every UNPROBED row into DONE or MISSING rows.
3. Then 5-6 (history, files), 7-8 (tracing, profiling), 9 (priorities),
   10-11 (windows, clock), the rest, and the new rows from the probe.

Each row is its own milestone and commit. Keep `demo.py none --n 16`
(nq13 73712, nq12 14200, nq14 365596, MGTP/N unsat) passing at every
step. If a change alters what goes into `slim.pkl`, a new release must
be published and `MULTICORE.md`'s URL and hash updated.
