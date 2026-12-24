# Shell probe, rows 15, 47, 49, 50 and 52 (2026-12-24)

Sessions at PIMOS's console on `ref/native` (`demo.py none --shell --n 4`,
checkpoint `~/pim-checkpoints/pimos36-slim-c05ec9cb.pkl`) for rows 15
(deadlocks found by the batch GC), 47 (ParaGraph and the performance
meters), 49 (logging in as another user), 50 (`change_password`) and 52
(the network) of `docs/native_full_support.md`. The `out_`, `err_` and
`script_` files are the outputs of `ref/native/shell_check.py --case gcdl
--case passwd --case user --case baduser --case lis --out` this directory
(all PASS); `run.sh [NAME ...]` runs them again. `gcdl.kl1` is an OURS
test module, served as the home file. Local paths in the outputs are
written `<repo>` and `~`.

| Session | Row | Verdict | What it shows |
|---|---|---|---|
| gcdl | 15 | fixed (OURS, after HELD-SOURCE VPIM) | Control-C, then `g`: the manual's `shoen:raise(pimos_tag#task, general_request, _GR).` gives ` *** Deadlock detected during GC.` / ` Goal> pimos:: genreq_filter: genreq_filter(A,B,C,[])` (e-listener.tex 1517-1520, the same lines); `add(_,_,Y), divide(Y,_,Z), modulo(Z,_,_).` reports add alone (` Builtin> C := D  + E`, ` Caller> pimos:: listener_cmd_builtin: do_command/ 1`); `gcdl:dl2` (two goals waiting on each other) one of them, `gcdl: b(A,B)`; `gcdl:w(_)` `gcdl: w(A)`; the manual's `merge({_,[koichi],_,[nakao],_},OUT).` ` *** Merger deadlock detected during GC.`, ` *** 3 merger inputs were abandoned.`, ` Abandoned> {B,C,D}`, then `e` and `B=[27], C=[10], D=[1961].` give `OUT =[koichi,nakao,27,10,1961]` (e-listener.tex 1539-1549, the same lines) |
| lis | 15 | held behaviour, unchanged | `where:w(X).`: Control-C and `g` report nothing; X is in the Listener's variable table, so w(X) can still be woken (the case from rows 3-4, still PASS) |
| passwd | 50 | fixed, one part OURS | `change_password` at `Shell>>`: `Old Password:`, `New Password:`, `Retype New Password:`; a wrong old password `Sorry` (HELD); the right one (`""` in the held `pimos.logins`) `Sorry` as well, because the stand-in refuses the 202 write of `pimos:pimos.logins` (OURS); then Control-C stops a looping shell job (`work::gcdl:lp`, `status` lists it stopped) and interrupts a Listener goal |
| user | 49 | fixed (OURS `--user`) | `demo.py --user super_pimos`: `who` lists `super_pimos:  0`; a task's `get_puid` `normal(0)` and `getenv(task:user)` `normal("super_pimos")`; `work::regt:reg(R).` (register/3 from a program, regt.kl1) `R = normal_closed` |
| baduser | 49 | held behaviour | `--user super_pimos --password x`: `Login procedure starts.Login incorrect` (login.kl1 1088), and the session ends with status 2 |

## Row 15: the batch GC finds the goals nobody can wake

VPIM finds them as it collects (HELD-SOURCE,
`functions/f_gc_in_cluster.psl.c` 600-886). After the live data is
copied, a goal record still suspended in the old area, whose shoen is
alive, is perpetually suspended. It is copied so that its arguments last
for the report. The goals that can be reached from another one through
its arguments' hooks are dropped: they wait on it. The ones left (the
maximal goals) are each reported as exception 11, type 0
(`_DEADLOCK_NORMAL_GOAL_BY_GC`, `f_reduce_exception_handler.psl.c` 2294),
with Info `{Type, PredInfo, ArgV}` (`f_PerpetualSuspensionException_Sub`,
237-336). A merger is reported as exception 12 (`f_MergerPerpetual-
SuspensionException_Sub`, 387+). PIMOS turns these into the Listener's
messages (`kernel/builtin/excpt_tbl.kl1` 55-64, 227-313;
`debugger/listener/exception.kl1` 359-398, 523+).

`ref/native/src/gc.rs` (OURS) does the same: `lost_goals`, `reached` and
`keep_known`, and `Machine::report_lost`. Its old area has no record
headers, so the candidates are the records made since the last collection
(`Machine::record`, a built-in's wait, `merge`) and those the last
collection kept. A built-in's wait is reported in the `{Type, Mod, Offs,
ArgV}` form, its site, so the Listener prints `Builtin>` and `Caller>`
(excpt_tbl.kl1 252-258). The merger's report gives one new input for each
input still open, and the merger stays, so the substitute goal can close
them.

One fix outside the detector was needed. A goal suspended on two or more
variables leaves a hook on each. Once it is taken to run, the other
hooks still name its record. The collector used to copy that record with
its arguments, and those arguments kept the Listener's query variables,
and every goal waiting on them, alive. A taken record is now copied
short, with no arguments. Only its status is read again (a binding skips
it). VPIM keeps the same short record for a goal whose shoen was aborted
(`structures/str_gc_type.psl.c` `s_GCGoalRecord`). For a taken goal the
short record is OURS.

Different from the manual: (a) the manual's `add(X,_,Y), divide(Y,_,Z),
modulo(Z,_,_).` (e-listener.tex 1526) names X. On the native machine X
stays in the Listener's variable table: the Listener's main goal holds
the table while it waits on its command stream. So add can still be
woken and is not reported. With `_` in place of X, add is reported alone,
as in the manual. (b) The built-in is printed `C := D  + E`, not
`add(D,E,F)`: the name PIMOS's `get_builtin_name` gives at that site, as
in the incremental report (row 3). (c) A `Pe>` line follows `Node>`. (d) `exception(13)` (ICOT's
merger-deadlock test) as a shell job still waits until Control-C lists
it `stopped` (OBSERVED): no collection runs in that session, and the
shell has no `g`.

## Row 50: change_password

The command is `server/user/pass_body.kl1`. It reads the passwords
through the window's `getl_without_echo`, 112 (pass_body.kl1 89-111;
`binary_reverse_engineering.md`, "getl_without_echo=112"). It sends
`change_password(Uid, Old, New, St)` to the login server, and the user
table (`kernel/table/user_dvc.kl1` 73-78) checks the old password. On
`normal` it prints nothing; otherwise it prints `Sorry` (`wait_go04`,
pass_body.kl1 43-48). With the right old password the login server
writes `pimos:pimos.logins` (`login_sv.kl1` 828-834), a 202 `write_open`
(`macro/pimos/pimos/pimos.vmac` 68). The stand-in writes no files and
answers 202 with 5, refused (`ref/pimm/fep.py`, OURS), so this prints
`Sorry` too. A FEP that writes the file would print nothing. The rows
5-6 work (file writes) replaces this branch.

Fixed on the way:

- 112 on `pimos_standard_io_window` is held like `getl` (fep.py).
Reverted: fep.py `prev_getl` (the attention key going back to the
device that had it before a window closed). Every flow tried here found
a held getl, so its injection was not caught.

Control-C at a password prompt does not stop the command. The key goes
to the window's held 112 and the request stays owed, so the next lines
typed are taken as passwords (OBSERVED, all three prompts).
- Active unification of two string objects compares them
  (`machine.rs` `unify_base`, after VPIM `klb_unify_bound.psl.c`
  286-291).

Before master's scheduler (sched.rs, rows 9/20/21) was merged, the shell
command hung after `Retype New Password:`. It does not hang on the merged
tree; that was checked on the merge commit 7eb8f81f's own build. Not
bisected further.

Also seen at the Listener: `request(login_server, ..)` with
`[reset(X), change_password(101, "x", "abc", S)]` gives `S = abnormal`
(HELD).

## Row 49: logging in as another user

`demo.py --user NAME [--password P]` (OURS) puts NAME and P into the
scripted login (`fep.LOGIN`). The held `pimos.logins` (in
`docs/nonlocal/pimosobj.tar.Z`, `object/`) has super_pimos (uid 0),
shutdown 10, pimos 101, pmpsi 102, me 103 and kiyo 201, all with the
empty password.

`register/3` (e-server-m.tex 115-165): a general user gets `abnormal`
(HELD, `kernel/task/genRhdl.kl1` 300-304, `uid_check` 668-675). For uid
0 the request goes on to the task handler (`task_hdl.kl1` 404-409) and
the resource table (`resources.kl1` `scene1` 24-28, `scene1cut2`), which
answers `normal(Stream, Abort, Attention)`. `regt.kl1`'s `reg/1` reads
that answer, closes the stream and binds `normal_closed` (user case).
Typed at the Listener itself, `shoen:raise(.., [register(probe_srv,
{0,0,7}, R)])` prints nothing. The stream stays open, so the
Listener's task does not end, and the Listener prints bindings only
when it ends (HELD behaviour).

## Row 52: the network

Held configuration: `object/pimos.conf` line 45 is
`system(0,0,"login",login:go([{0,local,0},{0,tcpip,0}],[],off)).`; line 44,
commented out by ICOT, adds `{0,telnet(5023),0}`. For each entry the
login server asks the FEP's `pimos_remote_login_server` string I/O for
`io(0, "local" | "tcpip" | "lia")` (`server/login/login/login.kl1`
940-960). When the FEP refuses tcpip, PIMOS prints
`CANNOT MAKE A TCPIP LOGIN SERVICE!!` (login.kl1 986-989). Every session
here shows that line, because the stand-in answers abnormal ("no network
here", `ref/pimm/fep.py`).

What a network would take:

1. Remote login: a remote PSI running SIMPOS's "Login PIMOS" and a
   PSI-side TCP server on port 2010 (e-network.tex), with the FEP serving
   `pimos_remote_login_server`'s tcpip side.
2. Remote I/O: `remote_window` and remote files (FEP services 700-704) to
   that I/O node.
3. TELNET, PIMOS's own: `server/login/login/tlogin.kl1` (socket stdio,
   `getb_noecho`; it reads `pimos:pimos.telnet`, which is not held),
   `server/telnet/` (`tel_sv`, `tel_ses`, `code_cv`), enabled by a
   `{Fep, telnet(Port), Node}` entry. The telnet_server line is commented
   out in `kernel/init/rsc_init.kl1` 44. It runs over the FEP's sockets,
   801-812 (`docs/fep_services.md` 2.7).

Verdict: out of scope for this console; the refusal is the held
behaviour of a FEP with no network.

## Row 47: ParaGraph and the performance meters

- `pmeter`, `rmonitor` and `amonitor` stop at `processor_profile`, which
  `ref/native` has not ported (`src/instr.rs` `NOT_PORTED`). `pimm.py`
  has it (`i_processor_profile` and its helpers, about 250 lines,
  5140-5384), and fep.py's PMETER stand-in already counts the meter's
  draws. Porting those lines to Rust is the next step. That is emulator
  work and needs no host service.
- ParaGraph (`paragraph`) needs a FEP-side ESP receiver,
  `paragraph##receiver`, a string I/O object; the stand-in refuses it
  (`create_string_io of 'paragraph##receiver'`). The held sources
  `debugger/paragraph/shoen/x_prof_tcpip.kl1` and
  `src_util/pmeter/xrmonitor.esp` show a second route, profiles sent over
  TCP to an X viewer. Either way a host-side viewer is needed: something
  that takes the receiver's messages and draws ParaGraph's charts. That
  is a window-system program, not written here.

## Injections

All of these are in `ref/native/shell_check.py`'s header (OBSERVED;
each one was planted, built, run and then restored, with `git diff`
clean afterwards). Caught: notaken, noblt, nosift, nomerger, openout
(gcdl); no202, no112, nostr (passwd); nouser (user, baduser). Not
caught: noprev (that change reverted).

## Reproduce

    M5_CACHE=~/pim-checkpoints/pimos36-slim-c05ec9cb.pkl sh docs/shell_probe_2026-12-24_rows15-52/run.sh
