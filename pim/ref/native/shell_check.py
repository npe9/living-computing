#!/usr/bin/env python3
"""shell_check.py: rows 2, 3, 4, 7, 8, 10, 11, 12, 13, 14, 15, 22, 23, 27, 33, 37, 43, 44, 45, 47, 49, 50 and 52 of docs/native_full_support.md, checked
at PIMOS's console (demo.py --shell) on ref/native.

Usage (from pim/):
    M5_CACHE=~/pim-checkpoints/slim.pkl python3 ref/native/shell_check.py \
        [--n N] [--case NAME ...] [--out DIR]

Each case is one demo.py --shell session, driven as a person at the
console would drive it: a line typed, '<^C>' the attention key (SIGINT
to the session's process group, as a terminal sends it), '<sleep S>' a
pause, '<wait TEXT S>' a wait (at most S seconds) until TEXT shows in
the session's output.  The checks are TEXTs that must appear in the
output in order; a check '!TEXT' means TEXT must not show between the
checks either side of it.  '<wait-exit S>' waits (at most S seconds)
for the session to end by itself, stdin still open; a case with an exit
status (third element) must end so, with that status.  '<kill-stopped>' types `kill N`, N the job
`status` last listed as stopped.  '<wait-draws K S>' waits (at most S seconds) until a
performance meter has sent the FEP K samples (row 47).  --out DIR keeps each session's script, output and
stderr (DIR/script_NAME.txt, out_NAME.txt, err_NAME.txt).  Prints one
line per case and exits non-zero if any failed.

Cases:
  lis   at the Listener: X := 1/0 and X := a+1 report Exception>
        (row 4), where:bad_node(P) reports the @node(99) throw (row 4),
        where:loop. is stopped by Control-C, ' ?? Interruption' asks,
        `a` aborts it and the Listener answers again (row 3); then the
        Listener-pool deadlock where:w(X). is found by Control-C and `g`
        (the interrupter's batch GC, row 3/15).
  undef at the Listener, umtest.kl1 compiled with `!link_error warning`:
        a call to a module that does not exist reports `Undefined
        module>`, one to a predicate the module lacks `Undefined
        predicate>` (row 23, e-listener.tex 6433-6450), a merger input
        bound to an atom `Illegal merger input>` (row 45); then each
        inside a shoen of the program's own (umsh:t/2) comes on its
        report stream as exception(undefined_module | undefined_predicate
        | illegal_merger_input, Info) and the shoen goes on to
        terminated.
  shell at Shell>>: exception(5) reports "Integer zero division
        occurred !!" and aborts the job (row 4); work::where:lp runs as
        a job, Control-C stops it (moved to the background, stopped,
        e-shell.tex 320-322), `status` shows it, `kill N` ends it (a
        second `status` lists no stopped job), and the shell answers
        `cn` (row 3).
  node  row 2: `set node = 1`, then `cn` twice prints `Current node   =
        1`; where.kl1 compiled with node 1 set (the compiler runs there),
        work::where:show and `cn` on node 1; `set node = 0`; at the
        Listener atom_table:get_atom_name(abc, S)@node(3). answers
        S = normal("abc"), where:show@node(3). prints its line and
        cn:go@node(2). `Current node   = 2`, and the Listener answers
        after each (X = ok1, X = ok2).
  trace row 7, at the Listener: `trace.`, then where:count(2, X).
        prints each reduction (the goal, current_node(B,C), E := 2- 1,
        2= D, the numbered child goals) and waits at `?`; five Returns
        and X ={0,2}; `notrace.` and the goal again with no trace lines;
        spy(where, c, *)., `sr.`, where:count(1, Z). reports
        `<1> where: count/ 2 -->`, `+ c(1,0,B)` and Z ={0,1}.
  pipe  at Shell>>: the primer's `grep(":-") <= file(F) | lc` prints no
        count and the system console shows `EXCEPTION WAS OCCURRED in
        PIMOS` (row 13, HELD behaviour: kernel/stdio/stdhdl.kl1 299-305,
        std.kl1 281-296); Control-C, `status` (stopped), `kill N`
        (aborted); then the `=> window("out")` form counts 22.
  shutdown  at Shell>>: `shutdown`, `no` goes back (`cn` answers);
        `shutdown`, `maybe` asks again; `yes` writes Shutdown started ..
        PIMOS END******** on the system console and the session ends by
        itself with status 0 on the FEP's {-1, 80} (row 14).
  prof  profiling (rows 8, 22), proftest.kl1 of
        docs/shell_probe_2026-12-23_rows8-22, --heap 4000000: at Shell>>
        prof:go of cnt(1000,_) (c/ 3 ranked first, 1001 reductions;
        1005 in all), gc2 (consumer/ 2 101 reductions, 1 suspension),
        fanat(7,2) (fan/ 1 255 on Node 2: a foster parent's type-0
        data), bw (a waiting built-in: unknown <= firm::D-Code) and
        junk(30000,_) (collections during the profile; mk/ 2 1950000),
        p3 (an ordinary shoen inside: c/ 3 at Depth 1);
        at the Listener shoen:profile/7 (p1: type-0 data before
        terminated, then profile rejected; p2: profiling_started, type 1,
        profiling_completed; p3: profile on an ordinary shoen rejected;
        p4: node 1 answers a profile, type 1 Node {1,0}; p5: a second
        profile while node 1 has not answered is rejected) and
        profile(proftest:cnt(1000,X)) (1005 reductions).

Injections, OBSERVED (2026-12-23, N = 4; each planted, the check run,
the patch reversed and the file compared with its copy):
  noattn  fep.py Fep.attention queues no {Id, 3} packet: lis FAIL at the
          first ' ?? Interruption' (and every check after it); shell
          FAIL at 'stopped work:: where: lp' and after.
  noslit  machine.rs interrupt_check never sets slit (a busy PE never
          yields): the same failures as noattn, in both cases.
  norot   machine.rs yield_goal never moves the goal to the tail of the
          ready queue: the same failures as noattn, in both cases.
  div     instr.rs b_divide's zero divisor back to a refusal: the run
          stops; lis FAIL from 'Exception> integer_zero_division' on,
          shell FAIL from 'Integer zero division occurred !!' on.
  node    pe.rs to_processor's bad node back to a refusal (no
          node_exception): the run stops at where:bad_node(P); lis FAIL
          from 'Cannot throw the goal to node "99"' on; shell PASS.
  (noattn, noslit, norot, div and node were run before the undef case
  was added.)
  undef   instr.rs external's undefined module/predicate back to a
          refusal: the run stops at um:a.; undef FAIL from 'Undefined
          module>' on; lis, shell PASS.
  merger  instr.rs illegal_merger_input back to a refusal: the run
          stops at um:d.; undef FAIL from 'Illegal merger input> bad' on
          (the two undefined reports pass); lis, shell PASS.
  Rows 13-14 (2026-12-23, N = 4, restored with cp and compared with cmp;
  each run with all five cases):
  noend   demo.py never sets `ended` on the FEP's {-1, 80}: shutdown
          FAIL only ('the session did not end by itself within 120s');
          pipe, lis, shell, undef PASS.
  exit1   demo.py returns 1, not 0, when PIMOS has ended: shutdown FAIL
          ('exit status 1, not 0') (run with the shutdown case alone).
  nocons  demo.py prints no console lines: pipe FAIL from 'PE00
          console> EXCEPTION WAS OCCURRED' on (its wait times out);
          shutdown FAIL at the four 'PE00 console>' lines (the session
          still ends, on the FEP's packet); lis, shell, undef PASS.
  goempty src/serve.rs GO's "console" always empty: the same failures
          as nocons; lis, shell, undef PASS.
  rfdrop  instr.rs suspend drops a reduction failure inside a shoen (no
          exception raised): pipe FAIL from 'PE00 console> EXCEPTION
          WAS OCCURRED' on; shutdown, lis, shell, undef PASS.

  (the injections above were run before the node case was added; the
  two below were run on the node case alone.)
  mout    instr.rs merger_output's external-cell branch removed (the
          output written into the import cell, as before row 2): node
          FAIL from the first 'Current node   = 1' on (the `cn` after
          `set node = 1` never answers).
  mod     pe.rs level0 sends a MOD word as COD again: the run stops at
          the compile on node 1 (`code at e495fcfd has no predicate
          head`); node FAIL from '"work:: where" Loaded' on.
  The EUNDF merger branches (pe.rs pe_merger_bind, pe_merger_tail_other)
  have no injection that fails reliably: the stop they fix came in 1
  run of 25 of this case (OBSERVED), and none in 79 since.

  The four below were run on the trace case alone (trace.rs):
  noenter trace_enter never enters a mode: trace FAIL from '@0@4096   1
          where: count(2,X)' on (no '?' comes; the goals run untraced).
  nosusp  a traced goal that suspends is made a plain goal: trace FAIL
          at 'where: wait_c(2,0,X)' and 'X ={0,2}?' only (wait_c waited
          for its D, and ran untraced).
  unify3  a unification recorded as {OpCode, X, Y} (TM-1044's form):
          trace FAIL from 'where: c(0,2,D)' on (PIMOS's
          translate_subGoalsInfoList has no clause for it).
  nospy   spy_match never matches: trace FAIL from '<1> where: count/ 2
          -->' to '1= B ?' (' Z ={0,1}' still answers).

  (prof, 2026-12-23, 25 checks; each patched into the source file, cargo
  build, the case run, the file restored from a backup copy and compared,
  all 6 caught, the other cases not run:)
  noexec  instr.rs execute counts nothing: 11 FAIL, every count of a
          tail call (c/ 3 1001, cnt/ 2, consumer/ 2, gen/ 3, fan/ 1 255,
          the D-code line, p3's c/ 3 at Depth 1, mk/ drop/ junk/, p1's
          info).
  noflush pe.rs pe_terminate drops the home's type-0 data: 12 FAIL (the
          prof:go rankings but fan/ 1 on node 2, '1 suspensions', p1's
          info, p2's 'profiling_completed,info({0,0},0,0,').
  swap    prof.rs counts a dequeue as a suspension and back: 14 FAIL
          (every ranking line, '1 suspensions', p1's info, p4's and p5's
          node-1 infos).
  noask   pe.rs a foster parent ignores %ask_profile: p4 never gets
          profiling_completed (its Listener goal waits): 7 FAIL, from
          p4's node-1 info on.
  noflag  pe.rs receive_goal ignores the throw's profiling flag: 3 FAIL
          (fan/ 1 on node 2, p4's two node-1 infos).
  nogc    gc.rs leaves the profiling codes where they were: the run
          stops ('KeyError ... a memory cell never written') in the
          junk/2 profile: 15 FAIL, from mk/ 2 on.

  Intermittent, OBSERVED 2026-12-25: on a loaded machine prof can FAIL at
  p5's 'profiling_rejected,info({1,0},1,0,' alone.  p5 sends its second
  `profile` hoping node 1 has not yet answered the first; the PEs are OS
  threads, and when node 1 is first the second is accepted, as it should
  be.  With 3 other processes busy on 4 cores: 2 of 16 runs at 091af5ee,
  1 of 16 with rows 10 and 33 added.  Run the case again alone.

Rows 11, 12, 37, 43 and 44 (2026-12-24; docs/shell_probe_2026-12-24_rows11-44/,
whose README has the held sources):
  clock    row 11, at the Listener with clk.kl1: a timer's get_date_time
           is today (PIMOS's day count and timer_utility's string,
           computed here from the host's date), on_after(3000) and
           on_after(1500) wake in time (judged in KL1: elapsed within
           [Ms, Ms + 1000)), `statistics` prints msec, clk:days (the
           timer server's bignum arithmetic on the system timer) gives
           today's count, `date.` today and its weekday, `who` today.
  local    row 43, lcl.kl1: lcl!c(3, 0, X) X = 3, lcl!d, lcl!e(6, 7, X)
           42, work::lcl!e 6; a public predicate `Public predicate>>`, a
           missing one `Nonexistent local predicate>>`, lcl:e (local)
           `Local predicate>>`.
  versions row 12: ipl_versions lists the IPL files and comments;
           show_console is refused for this user (HELD: Type :
           show_console, the job aborted); cn answers.
  package  row 37: package:define gives normal and the package is
           listed with owner {101,1}; define_package and remove_package
           give protection_violation (HELD, super_pimos only).
  calc     row 44: the calculator answers Illegal input!! to 10, 1+2 and
           the manual's example (HELD); `?` helps; makeUpGoals drops an
           empty pre-instruction vector and keeps a non-empty one.
  Injections, OBSERVED (2026-12-24, N = 4, restored with cp, cmp same):
  nohandler instr.rs handler table without module_offset_to_code: local
           FAIL, all 8 checks (the run stops at lcl!c).
  minus1   instr.rs code = module + offset - 1: local FAIL, 7 of 8 (not
           'X = d'): lcl!c lands in go/1, `Exception> arity_mismatch`.
  noclock  clock.rs wall_ticks always None: clock FAIL, all 8 (date
           33742; the 3 s alarm never wakes, the clock not moving).
  nowait   machine.rs alarm_skip neither waits nor moves the clock:
           clock FAIL from ',in_time]' on (the run stops: 100 alarms in
           a row).
  nodays   ref/pimm/fep.py 304 answers the fixed DATE: clock FAIL at the
           4 date checks only (now, its string, date., who).
  ces1     instr.rs change_element_size refuses 1: clock FAIL at
           'R = days(..)' and the 2 checks after it (range_overflow in
           bignum:shift_right/7).
  Rows 12, 37 and 44 changed nothing: their cases guard held behaviour.

Rows 15, 49 and 50 (2026-12-24; docs/shell_probe_2026-12-24_rows15-52/,
whose README has the held sources):
  gcdl     row 15, at the Listener with gcdl.kl1, Control-C then `g`
           (the batch GC) each time: the manual's _GR example reports
           `Goal> pimos:: genreq_filter: genreq_filter(A,B,C,[])`;
           add(_,_,Y), divide(Y,_,Z), modulo(Z,_,_) reports add alone
           (`Builtin>`, `Caller> pimos:: listener_cmd_builtin:
           do_command/ 1`); gcdl:dl2 one goal of the two (`gcdl:
           b(A,B)`, no `gcdl: a(`); gcdl:w(_) `gcdl: w(A)`; the manual's
           merger example `3 merger inputs were abandoned`, `Abandoned>
           {B,C,D}`, then `e` and the substitute goal give
           `OUT =[koichi,nakao,27,10,1961]`.
  passwd   row 50: change_password at Shell>>: a wrong old password,
           `Sorry`; the right one, nothing printed (since 2026-12-27 the
           202 write of pimos:pimos.logins goes to a copy under --home;
           before, `Sorry` too); then the old one is wrong and the new
           one right.  A looping shell job is stopped by Control-C, and a
           Listener goal is interrupted (Control-C at a password prompt
           does not stop the command: the next lines typed are taken as
           passwords, OBSERVED).  Then two sessions on the same --home:
           passnew logs in with the new password, passold is refused
           with the held file's.
  user     row 49: demo.py --user super_pimos: `who` `super_pimos:  0`,
           get_puid normal(0), getenv(task:user) normal("super_pimos");
           work::regt:reg(R), register/3 from a program, R = normal_closed
           (the service registered and its stream closed).
  baduser  row 49: --password x: `Login incorrect`, exit status 2.
  Injections, OBSERVED (2026-12-24, N = 4, checkpoint
  pimos36-slim-c05ec9cb; planted, built, run, restored with git
  checkout of the committed file, git diff clean after each):
  notaken  gc.rs copies a TAKEN goal record with its arguments: gcdl
           FAIL from the first report on (no `Exception (` comes).
  noblt    machine.rs a built-in's wait is no candidate: gcdl FAIL from
           the add report on (_GR still reported).
  nosift   gc.rs every lost goal reported, no sift: gcdl FAIL at
           `gcdl: b(A,B)` and `!gcdl: a(` only (a reported first; add
           alone still, divide waits on Y, which the Listener keeps).
  nomerger instr.rs a merger is no candidate: gcdl FAIL from the merger
           report on.
  openout  gc.rs a merger whose output is closed is a candidate: gcdl
           FAIL from the first check (262 console lines `MERGER DEADLOCK
           WAS OCCURRED in PIMOS`).
  no202    ref/pimm/fep.py 202 not served: passwd FAIL from the second
           `Sorry` (the run stops, FepError on the 202).  (Before
           2026-12-27, when the case waited for a second `Sorry`.)
  no112    fep.py 112 not held: passwd FAIL from the first `New
           Password:` (FepError io(112)).
  nostr    machine.rs two string objects never unify: passwd FAIL from
           the first `Retype New Password:` (a goal failed inside a
           shoen).
  nouser   demo.py ignores --user: user FAIL at its 4 user checks
           (as pimos, R = got(abnormal), HELD for uid 101);
           baduser FAIL (the session does not end).
  Injections, OBSERVED (2026-12-27, N = 2, private copies; also
  ref/pimm/test_fep_fs.py, `unit`), row 50's written pimos.logins:
  norefuse fep_fs.py passes the 202 of pimos.logins on, refused as
           before: passwd FAIL at both `!Sorry` only; unit 4 `logins:`.
  noread   fep_fs.py read_open gives the held file always: passwd PASS,
           passnew FAIL (`Login incorrect`, the session ends); unit 4.
  nokeepv  every write is version 2: the sessions PASS, unit 1
           (`logins: every version kept`).
  pwalone  demo.py ignores --password without --user: passnew FAIL.
  noprev   fep.py prev_getl (the attention key back to the device
           before a closed window): NOT caught, every flow tried found a
           held getl; so the change was reverted (2026-12-24).

Rows 10 and 33 (2026-12-25; docs/shell_probe_2026-12-25_rows10-33/, wmt.kl1):
  windows  row 10: a shell job's `=> window("out")` as window 2, the
           Listener's own window, two windows of a program written in
           turn, one text buffer in two windows (`%window b2` draws it),
           a line typed into a program's window, monitor/2 reporting in
           the Listener's window and monitor_and_fork/2 in its own,
           answered there after `%window`.
  winmsg   row 33: every window message of e-ioctrl.tex 413-580 with its
           answer, get_max_size, set_position(mouse), a refused size.
  Injections, OBSERVED (2026-12-25, N = 4, each in a private copy of pim/,
  the file restored and compared; also ref/pimm/test_fep_windows.py,
  `unit`).  fep.py:
  title    set_title not kept: windows FAIL (the wait for `[2 out:
           closed]`, all after it), winmsg 10 checks, unit 5.
  unserved WINDOW_SET's requests not served, as before: the run stops
           (FepError); windows FAIL from '[4 left: opened' on, winmsg
           from '[3 set: beep]' on, unit stops.
  nosize   set_inside_size not kept: windows 8 (the sizes, the panes),
           winmsg 3 ('33 x 7', normal(33,7), normal(40,9)), unit 2.
  swappos  get_position answers Y, X: winmsg 'normal(12,34),', unit 1.
  noclear  clear leaves the text buffer: unit 2 ONLY (windows, winmsg
           PASS: no session looks into a cleared buffer).
  ownbuf   a buffer of its own for each window: windows 2 (the panes),
           unit 1.
  nobufsel select_buffer keeps the old buffer: windows '|in shared   |',
           winmsg 2 (text buffer notes, normal("notes")), unit 2.
  nofont   set_font not kept: winmsg 'normal("font:kanji_16.font"),', unit 1.
  zerosize a size of 0 taken: winmsg 'R =[abnormal,normal(6,7)]', unit 1.
  nobeep   a beep not noted: windows 1, winmsg 1, unit 1.
  nohide   a hide not noted: winmsg 1, unit 1.
  nofocus  the chosen window ignored: windows FAIL (the Listener gets the
           line; the wait for '== []', 6 checks), unit 4.
  mouse0   set_position(mouse) moves nothing: winmsg 1.
  maxsize  get_max_size with the cell turned: winmsg 'normal(107,60)]', unit 1.
  windows.py:
  oneconsole  every window's text as the console's (as before row 10):
           windows 26 checks, winmsg '[3 set] before' and 'after', unit 2.
  noclose  a closed window stays the one typed into: windows 1 (the
           Listener's answer labelled as another window's).
  pe_native.py (after row 3 (b), 2026-12-26, the merge of rows 47 and
  2-3-7-8 onto rows 10/33):
  anygetl  a getl held in ANY window ends the GO (console_state without
           dev.typed_into, as the rows 2-3-7-8 branch had it): windows
           FAIL, '[9 INSPECTOR: 1 f _] aq:1 f B == [a,b|A] ?' and
           '[now in window 9 INSPECTOR: 1 f _]' (the inspector's window
           taken as the one typed into while the Listener's goal still
           runs; 3 of 3 runs); back, killstop, profint, sf PASS.

Row 47 (2026-12-26; docs/shell_probe_2026-12-26_row47/), the performance
meters.  Their samples are read from the FEP's packets on stderr
(PIMNATIVE_FEPLOG=1; meter.py decodes and checks them):
  rmon     `setenv pmeter:interval = 100`, `rmonitor`: 110 samples, each
           PE's run time the interval (the median within 0.9 to 1.5 of
           it), idle time and GC flag 0; Control-C twice ends the
           session, status 130.
  amon, pmon  `amonitor` (every sample 100% calculation) and `pmeter`
           (as rmon), 10 samples at 200 msec.
  prdev    at the Listener pptest:gc: a program asks the profiling device
           for six kinds of record, 3 samples and the stop's, every PE
           collecting between them: run = stop - start, each sample
           starts where the last stopped, the heap top falls.
  Until 2026-12-27 they showed full load whatever the load; what they ask
  now is under "Row 47, real load" below.
  Injections, OBSERVED (2026-12-26, N = 4, checkpoint
  pimos36-slim-c05ec9cb; each planted in a private copy of the crate and
  run through PIMNATIVE_BIN):
  norun    instr.rs profile_terminate does not write the run time: all
           four FAIL (run time 0, amonitor 0%).
  nostart  profile_init writes 0 for idle's start time: all four FAIL
           (run times of 100 million msec; amonitor 99% in 2 samples).
  noidx    idle's index not moved onto the stop time: all four FAIL, no
           sample comes (`SYSTEM Server Aborted`).
  noterm   the replaced records not terminated: all four FAIL, the same.
  gcidx    local_gc's index not moved: all four FAIL, the same.
  keepold  the new records not installed over old ones: rmon, pmon (run
           times grow) and prdev FAIL; amon PASS (a ratio does not see it).
  noroot   gc.rs the records moved by a collection not put back: prdev
           alone FAILs (`a memory cell never written`).
  guard    threads.rs the 100-alarm stop kept under the wall clock: rmon
           alone FAILs, at 100 samples.
  nocopy   the caller's record installed, not a copy: NOT caught (PIMOS's
           records are fresh and reached only through Next).

Row 47, real load (2026-12-27; docs/shell_probe_2026-12-27_row47/).  The
checks of rmon, amon, pmon and prdev above asked for idle 0 and GC 0 until
then; they now ask an idle machine to show idle, and prdev's collections,
messages and times to be counted (meter.py):
  load     `rmonitor &` at 200 msec, nq13 as a shell job (73712): every PE
           idle before and after, busy between, GC flags in some samples.
  Injections, OBSERVED (2026-12-27, N = 4, private copies of the crate through
  PIMNATIVE_BIN; load, prdev, amon and rmon run for each):
  noidle    threads.rs never calls load_idle: all four FAIL (idle 0).
  runidle   load.rs idle_start adds the run time to the idle total: load
            FAIL (busy in 0 to 2 samples), prdev FAIL (GC beyond the run
            time); amon, rmon PASS (the machine is idle).
  nogc      gc.rs a collection's start not logged: load FAIL (0 GC flags),
            prdev FAIL (0 collections).
  gcnotime  load.rs a collection's time not added: prdev alone FAILs.
  norecv    load.rs received messages not counted: prdev alone FAILs.
  nsasticks load.rs message time in 16 ns, not in ticks: prdev alone FAILs
            (message time beyond the run time).
  Message time that is never written would NOT be caught: here it is mostly
  under 1 msec a sample, which reads 0.

Rows 2, 3, 7 and 8, what 2026-12-23 left open (2026-12-26;
docs/shell_probe_2026-12-26_rows2-3-7-8/, whose README has the sources):
  noderep  row 2's hang: 60 Listener lines with @node goals under --det
           --quota 4, PE_NATIVE_SEED=3 (the seeded round-robin), so the
           schedule is the same every run; then X = done1.
  killstop row 3 (a): a stopped job's `kill N` aborts it with no second
           Control-C; status lists nothing after it; cn answers.
  back     row 3 (b), bg.kl1: `work::bg:lp &` gives the prompt back; cn
           and status answer beside it; stop, back, fore, Control-C and
           kill act on it; a loop on node 1 beside the Listener; a count
           that ends while nothing is typed, its output held until
           `fore` (HELD, e-shell.tex 71).
  sf       row 7, where.kl1 and bg.kl1: the fork spy (sf., sf(Goals),
           `sf` and `sf 1` at the tracer), a spied goal below goals not
           spied.
  profint  row 8: Control-C and `a`, once each, on profile(loop) and on
           a profiled loop on node 1, print the profile.
  Injections, OBSERVED (2026-12-26, N = 4, checkpoint
  pimos36-slim-c05ec9cb; each in a private copy of the crate or of the
  tree, only the case named run):
  no_prio  PE_NATIVE_INJECT=no_prio (no PIM/m priorities, row 9): noderep
           FAIL (15 lines answer, then the prompt [17] and no line more:
           the hang; the answers after it missing); killstop FAIL from 'stopped work::
           where: lp' on; profint FAIL at every check but one (the first
           'reductions' is in demo.py's own help text).
  noleave  threads.rs leave_check never leaves for the console: back FAIL
           from the first 'Number of node' on.
  notyped  machine.rs console_typed never asks the FEP: back FAIL, the
           same checks.
  nopump   pe_native.py go_done never starts the pump: back FAIL at
           'done(a,15000000)' and the check after it only.
  nospy    trace.rs spy_match never matches: sf FAIL from '<1> where:
           count/ 2 -->' on (all but {SpyFork} and the first X answer).
  nospyq   trace.rs spy_enqueue enqueues a plain goal: sf FAIL at the
           second 'mid/ 2' and its c(1,0, only.

The SCSI request server (2026-12-27; docs/shell_probe_2026-12-27_storage/,
scsi.kl1; injections OBSERVED in ref/pimm/test_scsi_targets.py's header):
  scsi      the held scsi_request, DAM and SAM drivers on a disk and a
            tape image (demo.py --disk, --tape) as super_pimos: the bus
            scan's configuration, blocks written and read, errors, tape
            records, filemarks, spacing; then the images' bytes checked
            on the host
  mfep      two FEPs on the SCSI and a remote one (mfep.kl1;
            demo.py --fep, --node): number_of_feps 2, each FEP's own
            node name, files and window through general_request(1, ..)
            and general_request(0, "FAR", ..); a node nobody has and a
            FEP number past the last are abnormal
  pfs       the PIMOS file system (ref/pimosfs/) on a disk image, used
            by KL1 goals through its service pimos_file on every node;
            then the image read without it, and a stop after every write
            (and inside every log write) of the whole session recovered
  pfs2      two disks cut in the middle of case pfs: mounted, recovered
            by the KL1 code; and a volume filled up
  pfskappa  Kappa-P's own client (HELD, io_pimos.kl1) on it; two volumes
            linked
  scsiuser  the same request by user pimos is refused (HELD, the
            server's protection)

Row 27 (2026-12-26; docs/shell_probe_2026-12-26_row27/, strio.kl1):
  strio    a string I/O device: the manual's KL1 program (e-strio.tex
           155-198, unchanged) on the stand-in for its ESP class: the
           menu, a word that is no item, each item's answer in the echo
           window, `exit`; the same job stopped at the menu by Control-C
           and killed; at the Listener, create of a class the FEP does
           not have (abnormal) and then of the manual's on the same
           request device, commands before the initialization, too short
           an initialization, a command with no clause, two devices at
           once.
  Injections, OBSERVED (2026-12-26, N = 4, each in a private copy of pim/;
  also ref/pimm/test_fep_strio.py, `unit`).  fep.py:
  noclass  an unknown class raises FepError, as before: strio FAIL from
           'R =[abnormal,made]' on (the run stops); unit stops.
  anyclass a class of any package is made: strio FAIL from 'R =[abnormal,
           made]' on (no answer comes), unit stops after 'no such class'.
  swapbyte the item's value low byte first: strio FAIL from '[3 ECHO
           WINDOW] analysis start ... end' on (test, 0, is right), unit 4.
  anyitem  a word that is no item chooses the first: strio FAIL from '[2
           MENU: no such item, nothing chosen]' on, unit 7.
  nohold   read_from_menu answers 0 at once: strio FAIL at the first menu
           (the program loops on `test`), unit stops.
  noclause a command with no clause answers "": strio 2 ('R =[abnormal,
           abnormal,abnormal]' and siot:edges's R), unit 2.
  noexit   no pimos_user_exit: strio 2 (both 'Terminate Device'), unit 1.
  shortinit  too short an initialization taken: strio 7 (siot:edges's R and
           the window numbers after it), unit 3.
  keytomenu  the attention key goes to the menu's window: strio FAIL from
           '[now in window 1 PIMOS CONSOLE]' after Control-C on, unit
           stops (no such device id fits a packet).
--script FILE NAME drives one more session from a script file (same
syntax, no checks), writing out_NAME.txt and err_NAME.txt in --out:
docs/shell_probe_2026-12-23_rows3-4/run.sh and
docs/shell_probe_2026-12-23_rows2-7/run.sh use it.

  The network (2026-12-27, docs/network.md; N = 2, private copies of
  ref/native and ref/pimm).  Cases: sockets (soct.kl1: PIMOS listens and
  calls out on the host's sockets), telnet (PIMOS's TELNET: two users at
  once, one compiles and runs nq13; a wrong name), telnetint (Control-C and
  IAC IP, rubout, IAC AYT, the Listener), rlogin (the tcpip login service,
  two terminals on two nodes).  OBSERVED:
  no_poke        demo.py NetLines.poke never makes the attention file:
                 telnetint FAIL (the prompt never comes back from lp);
                 telnet PASS.
  conf_as_held   fep_net.conf_line leaves ICOT's telnet line a comment:
                 telnet, rlogin FAIL (no login service line on the console).
  login_refused  fep_net's io(0,"tcpip") always [5]: rlogin, telnet FAIL
                 (the same line; CANNOT MAKE is back).
  no_users_file  pimos.telnet not served: telnet FAIL (PIMOS: "Sorry! Please
                 make a TELNET USER FILE.").
  no_time_out    a receive_timeout has no effect: sockets FAIL at late/1.
  no_quiet       fep_net.QUIET empty: telnet FAIL (the password `secret` of a
                 wrong user shows; `cn`, the first command, does not).
  option_refused fep_socket.OPTIONS so_debug alone: telnet, sockets FAIL (a
                 FepError at the TELNET server's options stops the run).
"""
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meter        # noqa: E402 (row 47)

PIM = os.path.dirname(os.path.dirname(HERE))
WHERE = os.path.join(PIM, 'docs', 'shell_probe_2026-12-23', 'where.kl1')

UMTEST = os.path.join(PIM, 'docs', 'shell_probe_2026-12-23_rows3-4', 'umtest.kl1')
PROFTEST = os.path.join(PIM, 'docs', 'shell_probe_2026-12-23_rows8-22', 'proftest.kl1')
CASE_FILE = {'undef': UMTEST, 'prof': PROFTEST}
# rows 11-44 (2026-12-24)
R1033 = os.path.join(PIM, 'docs', 'shell_probe_2026-12-25_rows10-33', 'wmt.kl1')
CASE_FILE.update(windows=R1033, winmsg=R1033)
R1144 = os.path.join(PIM, 'docs', 'shell_probe_2026-12-24_rows11-44')
CASE_FILE.update(clock=os.path.join(R1144, 'clk.kl1'), local=os.path.join(R1144, 'lcl.kl1'))
# rows 15-52 (2026-12-24)
R1552 = os.path.join(PIM, 'docs', 'shell_probe_2026-12-24_rows15-52')
CASE_FILE.update(gcdl=os.path.join(R1552, 'gcdl.kl1'), passwd=os.path.join(R1552, 'gcdl.kl1'),
                 user=os.path.join(R1552, 'regt.kl1'))
CASE_ARGS_1552 = {'user': ['--user', 'super_pimos'],
                  'baduser': ['--user', 'super_pimos', '--password', 'x']}
# a heap limit low enough for junk/2 to make the PEs collect (prof)
CASE_ARGS = {'prof': ['--heap', '4000000']}
CASE_ARGS.update(CASE_ARGS_1552)
# row 47 (2026-12-26); the FEP's packets on stderr, the meter's samples among them
CASE_FILE['prdev'] = os.path.join(PIM, 'docs', 'shell_probe_2026-12-26_row47', 'pptest.kl1')
CASE_ENV = {k: {'PIMNATIVE_FEPLOG': '4000'} for k in ('rmon', 'amon', 'pmon', 'load')}
# rows 2, 3, 7, 8 (2026-12-26)
R2378 = os.path.join(PIM, 'docs', 'shell_probe_2026-12-26_rows2-3-7-8')
CASE_FILE.update(back=os.path.join(R2378, 'bg.kl1'), profint=PROFTEST)
# noderep: the seeded round-robin (src/pe.rs System::run), turns of 1..4
# goal switches
CASE_ARGS.update(noderep=['--det', '--quota', '4'], sf=['--file', os.path.join(R2378, 'bg.kl1')])
CASE_ENV['noderep'] = {'PE_NATIVE_SEED': '3'}

COMPILE_WHERE = ['compile', '!package work', 'klicshim', 'where', '!exit',
                 '<wait COMPILE> 300>']


def _today():
    """the clock case's expected day: PIMOS's day count (days from
    01-Jan-1901, utility/timer/date.kl1) and timer_utility's string"""
    import datetime
    d = datetime.date.today()
    mon = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[d.month - 1]
    day = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()[d.weekday()]
    return (d - datetime.date(1901, 1, 1)).days, '%02d-%s-%04d' % (d.day, mon, d.year), day


TODAY, TODAY_S, TODAY_W = _today()


def compile_listener(mod):
    return ['<wait Shell>> 120>', 'compile', '!package work', mod, '!exit',
            '<wait COMPILE> 300>', 'listener', '<wait [1] 120>',
            'default_package(work).', '<wait [2] 60>']

def meter_session(name, interval, draws):
    """a meter typed at Shell>>, `draws` samples waited for"""
    return ['<wait Shell>> 120>', 'setenv pmeter:interval = %d' % interval, '<wait is %d 30>' % interval,
            name, '<wait-draws %d 90>' % draws, '<^C>', '<sleep 0.4>', '<^C>', '<wait-exit 30>']


def passwords(old, new, then=None):
    """change_password's three prompts answered; `then` waited for."""
    return (['<wait Old Password: 60>', old, '<wait New Password: 60>', new,
             '<wait Retype 60>', new] + (['<wait %s 60>' % then] if then else [])
            + ['<wait Shell>> 60>'])


CASES = {
    'lis': (COMPILE_WHERE + [
        'listener', '<wait [1] 120>',
        'default_package(work).', '<wait [2] 60>',
        # the Listener asks ' !! Exception (N msec)? ' after each
        # report: an empty line goes on (e-listener.tex 658-690)
        'X := 1 / 0.', '<wait Exception ( 60>', '', '<wait [3] 60>',
        'X = ok1.', '<wait ok1 60>',
        'X := a + 1.', '<wait Exception ( 60>', '', '<sleep 2>',
        'X = ok2.', '<wait ok2 60>',
        'where:bad_node(P).', '<wait node 60>', '<sleep 3>', '', '<sleep 2>',
        'X = ok3.', '<wait ok3 60>',
        'where:loop.', '<sleep 6>',
        '<^C>', '<wait Interruption 120>',
        'a', '<sleep 3>',
        'X = ok4.', '<wait ok4 120>',
        'where:w(X).', '<sleep 6>',
        '<^C>', '<wait Interruption 120>',
        # g: gc:go, then the goal goes on (interrupt.kl1 40-42); X is
        # the Listener's, so w(X) is no garbage and waits on: the key
        # again and `a` end it
        'g', '<sleep 8>',
        '<^C>', '<wait Interruption 120>',
        'a', '<sleep 3>',
        'X = ok5.', '<wait ok5 120>',
        'exit.', '<wait Shell>> 60>',
        'cn', '<wait Number 60>',
        'quit'],
        ['Exception> integer_zero_division',
         # the variable's name: the Listener prints its own (B with
         # sched.rs's priorities, X before), as e-listener.tex 1526-1528
         # prints add(D,E,F) for a typed add(X,_,Y)
         ':= 1/ 0',
         'X = ok1',
         'Exception> illegal_input_at_arg1',
         'X = ok2',
         'Cannot throw the goal to node "99"',
         'X = ok3',
         '?? Interruption',
         'X = ok4',
         '?? Interruption',
         '?? Interruption',
         'X = ok5',
         'Number of node']),
    'shell': (['<wait Shell>> 120>',
               'exception(5)', '<wait aborted 120>',
               'cn', '<wait Number 60>'] + COMPILE_WHERE + [
        'work::where:lp', '<sleep 6>',
        '<^C>', '<wait Shell>> 60>', '<sleep 2>',
        'status', '<wait stopped 60>',
        # kill N first starts the job again, then aborts it (HELD,
        # comexe.kl1 74-78: startJob, then killJob); the restarted loop
        # holds PE 0 and the shell's goals behind it wait, as ref/native
        # has no priorities yet (row 9): the key once more lets them run
        '<kill-stopped>', '<sleep 5>',
        '<^C>', '<sleep 8>',
        'status', '<sleep 3>',
        'cn', '<wait Number 60>',
        'quit'],
        ['Integer zero division occurred !!',
         'divide(1,0,A)',
         'Job 1 was aborted',
         'Number of node',
         'Loaded',
         'stopped work:: where: lp',
         'was aborted',
         '!stopped',
         'Number of node']),
    'undef': (['compile', '!package work', '!link_error warning', 'umtest', '!exit',
               '<wait COMPILE> 300>',
               'listener', '<wait [1] 60>',
               'default_package(work).', '<wait [2] 60>',
               'print_depth(10).', 'print_length(60).',
               'um:a.', '<wait Exception ( 60>', '', '<sleep 2>',
               'X = ok1.', '<wait ok1 60>',
               'um:b.', '<wait Exception ( 60>', '', '<sleep 2>',
               'X = ok2.', '<wait ok2 60>',
               'um:d.', '<wait Exception ( 60>', '', '<sleep 2>',
               'X = ok3.', '<wait ok3 60>',
               'umsh:t(a, R).', '<wait statistics( 60>',
               'umsh:t(b, R).', '<wait statistics( 60>',
               'umsh:t(d, R).', '<wait statistics( 60>',
               'X = ok4.', '<wait ok4 60>',
               'exit.', '<wait Shell>> 60>', 'quit'],
              ['Undefined module> shtest_no_such_module: p/ 1',
               'Caller> um: a/ 0',
               'X = ok1',
               'Undefined predicate> um2: nope/ 2',
               'Caller> um: b/ 0',
               'X = ok2',
               'Illegal merger input> bad',
               'X = ok3',
               'exception(undefined_module,', 'terminated',
               'exception(undefined_predicate,', 'terminated',
               'exception(illegal_merger_input,', 'terminated',
               'X = ok4']),
    # row 2: a job on another node (set node = 1) and Goal@node(K) at the
    # Listener; needs N >= 4
    'node': (['<wait Shell>> 120>',
              'set node = 1', '<wait node is 1 60>',
              'cn', '<wait Number 60>',
              'cn', '<wait Number 60>'] + COMPILE_WHERE + [
              'work::where:show', '<wait [{0, 60>',
              'cn', '<wait Number 60>',
              'set node = 0', '<wait node is 0 60>',
              'listener', '<wait [1] 120>',
              'default_package(work).', '<wait [2] 60>',
              'atom_table:get_atom_name(abc, S)@node(3).', '<wait normal( 60>',
              'X = ok1.', '<wait ok1 60>',
              'where:show@node(3).', '<wait [{0, 60>',
              'cn:go@node(2).', '<wait Number 60>',
              'X = ok2.', '<wait ok2 60>',
              'exit.', '<wait Shell>> 60>', 'quit'],
             ['The value of node is 1',
              'Current node   = 1',
              'Current node   = 1',
              '"work:: where" Loaded',
              '[{0,',
              'Current node   = 1',
              'The value of node is 0',
              'S = normal("abc")',
              'X = ok1',
              '[{0,',
              'Current node   = 2',
              'X = ok2']),
    'trace': (COMPILE_WHERE + [
        'listener', '<wait [1] 120>',
        'default_package(work).', '<wait [2] 60>',
        'trace.', '<wait {Trace} 60>',
        'where:count(2, X).', '<wait ? 60>',
        '', '<sleep 1>', '', '<sleep 1>', '', '<sleep 1>', '', '<sleep 1>',
        '', '<wait [4] 60>',
        'notrace.', '<wait [5] 60>',
        'where:count(2, Y).', '<wait Y = 60>',
        'spy(where, c, *).', '<wait Spypoint 60>',
        'sr.', '<wait {SpyReduction} 60>',
        'where:count(1, Z).', '<wait ? 60>',
        '', '<sleep 1>', '', '<wait Z = 60>',
        'exit.', '<wait Shell>> 60>', 'quit'],
       ['{Trace}',
        '@0@4096   1   where: count(2,X)',
        'current_node(B,C)',
        '(1)  c(2,0,D)',
        '(2)  wait_c(D,B,X)?',
        'where: c(2,0,D)',
        'E := 2- 1',
        'where: c(0,2,D)',
        '2= D ?',
        'where: wait_c(2,0,X)',
        'X ={0,2}?',
        ' X ={0,2}',
        '!@0@4096',
        ' Y ={0,2}',
        'Spypoint set on where:c/ * .',
        '{SpyReduction}',
        '<1> where: count/ 2 -->',
        '+ c(1,0,B)',
        '+ * (1)  c(C,D,B)?',
        '+ where: c(0,1,B)',
        '1= B ?',
        ' Z ={0,1}']),
    # row 13: HELD behaviour.  The primer's pipe with `<=` and no `=>`
    # gives lc the vector {in, out, *} (kernel/stdio/stdhdl.kl1 299-305
    # answers make_branch(out_inter) with `out`), and
    # task_stdio:invoke_std_handler/3 has no clause for it
    # (kernel/stdio/std.kl1 281-296): a reduction failure in PIMOS's own
    # code, lc never gets its stdio and prints nothing (ref/pimm
    # r7p_pipe.py: the same on the reference, and one atom of ICOT's
    # code changed makes it count).  The failure is PIMOS's own, so it
    # goes up to the BIOS's monitor, which writes it on the system
    # console (bios/boot/bios.kl1 157-165).  Checked: that report and
    # no count, the
    # attention key gives the console back with the job stopped, `kill`
    # aborts it, and the manual's form with `=> window("out")` counts
    # where.kl1's 22 lines holding ":-" (DERIVED: grep -c of the file)
    'pipe': (['<wait Shell>> 120>',
              'grep(":-") <= file("where.kl1") | lc',
              '<wait EXCEPTION WAS OCCURRED 120>', '<sleep 2>',
              '<^C>', '<wait Shell>> 60>', '<sleep 2>',
              'status', '<wait stopped 60>',
              '<kill-stopped>', '<wait aborted 60>',
              'grep(":-") <= file("where.kl1") | lc => window("out")',
              '<wait Line = 60>', '<sleep 2>',
              'cn', '<wait Number 60>',
              'quit'],
             ['Shell>> ',
              '!Line =',
              'PE00 console> EXCEPTION WAS OCCURRED in PIMOS : error code:',
              '!Line =',
              'stopped grep(":-") <= file("where.kl1")|lc',
              'was aborted',
              '$$$ Line = 22 $$$',
              'Number of node']),
    # row 14: `shutdown`, `no` goes back to Shell>>; `shutdown`, a wrong
    # answer is asked again, `yes` ends PIMOS: the system console's
    # lines (display_console, HELD: kernel/init/init.kl1 313,
    # server/login/init/usersvman.kl1 195, bios/boot/bios.kl1 144-147,
    # 166-167; e-sysman.tex 136-145), then the FEP link's {-1, 80}
    # (bios/fep_module/scsi_fep.kl1 232-235), on which demo.py ends the
    # session by itself with exit status 0 (<wait-exit>, before stdin
    # is closed).  The manual prints `login Server End` where the held
    # 3.6 writes `User Server End`
    'shutdown': (['<wait Shell>> 120>',
                  'shutdown', '<wait Really 60>',
                  'no', '<sleep 3>',
                  'cn', '<wait Number 60>',
                  'shutdown', '<wait Really 60>',
                  'maybe', '<wait Enter yes or no 60>',
                  'yes', '<wait-exit 120>'],
                 ['Really(yes/no)?',
                  '!Shutdown started',
                  'Number of node',
                  'Really(yes/no)?',
                  'Enter yes or no !!',
                  'PE00 console> Shutdown started',
                  'PE00 console> User Server End',
                  'PE00 console> Statistics in PIMOS:',
                  'PE00 console> PIMOS END********'], 0),
    'prof': (['compile', '!package work', 'proftest', '!exit', '<wait COMPILE> 300>',
              # interval infinite: the data comes once, at the end (type 0)
              'prof:go(work::proftest:cnt(1000,_), infinite, all, call)', '<wait msec\nShell>> 120>',
              'prof:go(work::proftest:gc2(_), infinite, all, call)', '<wait msec\nShell>> 120>',
              'prof:go(work::proftest:fanat(7,2), infinite, all, call)', '<wait msec\nShell>> 120>',
              'prof:go(work::proftest:bw(_), infinite, all, call)', '<wait msec\nShell>> 120>',
              # an ordinary shoen inside the profiled goal: Depth 1
              'prof:go(work::proftest:p3(_), infinite, all, call)', '<wait msec\nShell>> 120>',
              # collections during the profile (--heap): the codes move
              'prof:go(work::proftest:junk(30000,_), infinite, all, call)', '<wait msec\nShell>> 300>',
              'listener', '<wait [1] 60>',
              'default_package(work).', '<wait [2] 60>',
              'print_depth(10).', 'print_length(60).',
              'proftest:p1(R).', '<wait statistics( 60>',
              'proftest:p2(R).', '<wait statistics( 60>',
              'proftest:p3(R).', '<wait statistics( 60>',
              'proftest:p4(R).', '<wait statistics( 60>',
              'proftest:p5(R).', '<wait statistics( 60>',
              'profile(proftest:cnt(1000,X)).', '<wait X = 1000 60>',
              'exit.', '<wait Shell>> 60>', 'quit'],
             ['Ranking/Red/Susp/Node/Type/Depth',
              ':  1001  0  0  0  0  work:: proftest: c/ 3',
              ':     1  0  0  0  0  work:: proftest: cnt/ 2',
              '1005 reductions',
              ':  101  1  0  0  0  work:: proftest: consumer/ 2',
              ':  101  0  0  0  0  work:: proftest: gen/ 3',
              '1 suspensions',
              ':  255  0  2  0  0  work:: proftest: fan/ 1',
              ':   1  1  0  0  0  unknown <= firm::D-Code',
              ':  11  0  0  0  1  work:: proftest: c/ 3',
              ':  1950000  0  0  0  0  work:: proftest: mk/ 2',
              ':  1950000  0  0  0  0  work:: proftest: drop/ 1',
              ':    30001  0  0  0  0  work:: proftest: junk/ 2',
              'info({0,0},0,0,[{cnt/ 2,1,0},{c/ 3,1001,0}]),terminated,profiling_rejected',
              'started,profiling_started,info({0,0},1,0,', 'profiling_completed,info({0,0},0,0,',
              ',terminated,',
              'resource_added,profiling_rejected,started,terminated',
              'info({1,0},1,0,[{fw/ 2,1,0}', 'profiling_completed,info({1,0},0,0,[{fanw/ 2,',
              ',terminated,',
              'info({0,0},1,0,[{w4/ 2,1,0}]),profiling_rejected,info({1,0},1,0,',
              '1: proftest: cnt(1000,X)', '1005 reductions', 'X = 1000']),
    'clock': (compile_listener('clk') + [
        'clk:now(R).', '<wait R = 60>',
        'clk:after(3000, R).', '<wait time] 60>',
        'statistics.', '<sleep 2>',
        'clk:after(1500, R).', '<wait msec 60>',
        'nostatistics.', '<sleep 2>',
        'clk:days(R).', '<wait days 60>',
        'date.', '<wait day 60>',
        'exit.', '<wait Shell>> 60>',
        'who', '<wait local 60>',
        'quit'],
        ['R ={%d,' % TODAY, '"%s"' % TODAY_S,
         ',in_time]', ',in_time]', ' msec',
         'R = days(%d)' % TODAY,
         '%s %s' % (TODAY_S, TODAY_W),
         'pimos:  0  %s' % TODAY_S]),
    'local': (compile_listener('lcl') + [
        'lcl!c(3, 0, X).', '<wait X = 60>',
        'lcl!d(X).', '<wait X = 60>',
        'lcl!e(6, 7, X).', '<wait X = 60>',
        'lcl!go(X).', '<wait Public 60>',
        'lcl!nothere(X).', '<wait Nonexistent 60>',
        'work::lcl!e(2, 3, X).', '<wait X = 60>',
        'lcl:e(2, 3, X).', '<wait Local 60>',
        'X = ok.', '<wait X = ok 60>',
        'exit.', '<wait Shell>> 60>', 'quit'],
        ['X = 3', 'X = d', 'X = 42',
         'Public predicate>> lcl: go/ 1',
         'Nonexistent local predicate>> lcl: nothere/ 1',
         'X = 6', 'Local predicate>> lcl: e/ 3', 'X = ok']),
    'versions': (['<wait Shell>> 120>',
                  'ipl_versions', '<wait KERNEL 60>',
                  'show_console', '<wait aborted 60>',
                  'cn', '<wait Number 60>', 'quit'],
                 ['>sys>csp>PIMOS.DIR>pimm_patch_lis360E.sav',
                  '    PIMM KERNEL     :3.600:25-Nov-93',
                  'Type         : show_console', 'aborted',
                  'Number of node']),
    'package': (['<wait Shell>> 120>', 'listener', '<wait [1] 120>',
                 'print_depth(20).', 'print_length(60).',
                 'package:define(pgpk2, work, 493, A).', '<wait A = 60>',
                 'module_table:cache_table(M), M=[get_super_package(pgpk2,S), '
                 'get_package_info(pgpk2,I), get_all_packages(L), remove_package(pgpk2,R)].',
                 '<wait R = 60>',
                 'module_table:cache_table(M), M=[define_package(pgpk3, work, 493, S)].',
                 '<wait pgpk3,work 60>', '<sleep 2>',
                 'exit.', '<wait Shell>> 60>', 'quit'],
                ['A = normal',
                 'pgpk2(normal(work),normal({{101,1},493}))',
                 'get_super_package(pgpk2,normal(work))',
                 'remove_package(pgpk2,protection_violation)',
                 'define_package(pgpk3,work,493,protection_violation)']),
    'calc': (['<wait Shell>> 120>', 'listener', '<wait [1] 120>',
              'calculator.', '<wait Calculator 60>',
              '10', '<sleep 3>', '1+2', '<sleep 3>',
              "(10+2'100)+16'FF/3>>8'7", '<sleep 3>',
              '?', '<wait CR 60>', '', '<wait [2] 60>',
              'print_depth(20).', '<sleep 2>',
              "kl1cmp_macro_driver:makeUpGoals(non_macro, vector({atom(','), "
              'vector({vector({})}), vector({atom(=),variable("Ans"),integer(10)})}), G).',
              '<wait G = 60>',
              "kl1cmp_macro_driver:makeUpGoals(non_macro, vector({atom(','), "
              'vector({vector({atom(a)})}), vector({atom(=),variable("Ans"),integer(10)})}), G).',
              '<wait G = 60>',
              'exit.', '<wait Shell>> 60>', 'quit'],
             ['>Hexa Calculator(? for help)',
              # (a check may not start with '!': that is a 'not between')
              ' >Illegal input!!', ' >Illegal input!!', ' >Illegal input!!',
              ' Enter mathematical expression.', '[2]',
              'G = vector({atom( =),variable("Ans"),integer(10)})',
              "G = vector({atom((',')),vector({vector({atom(a)})})"]),
    # row 15: the batch GC (Control-C, then `g`) reports the goals no
    # one can wake, e-listener.tex 1515-1550; after each report the
    # Listener asks ' !! Exception (N msec)? ' and `a` aborts the goal
    'gcdl': (compile_listener('gcdl') + [
        'shoen:raise(pimos_tag#task, general_request, _GR).', '<sleep 5>',
        '<^C>', '<wait Interruption 60>', 'g', '<wait Exception ( 60>',
        'a', '<wait [3] 60>',
        'add(_,_,Y), divide(Y,_,Z), modulo(Z,_,_).', '<sleep 5>',
        '<^C>', '<wait Interruption 60>', 'g', '<wait Exception ( 60>',
        '<sleep 3>', 'a', '<wait [4] 60>',
        'gcdl:dl2.', '<sleep 5>',
        '<^C>', '<wait Interruption 60>', 'g', '<wait Exception ( 60>',
        '<sleep 3>', 'a', '<wait [5] 60>',
        'gcdl:w(_).', '<sleep 5>',
        '<^C>', '<wait Interruption 60>', 'g', '<wait Exception ( 60>',
        'a', '<wait [6] 60>',
        'merge({_,[koichi],_,[nakao],_},OUT).', '<sleep 5>',
        '<^C>', '<wait Interruption 60>', 'g', '<wait Exception ( 60>',
        'e', '<wait substitutive 60>',
        'B=[27], C=[10], D=[1961].', '<wait 1961] 60>',
        'X = ok.', '<wait ok 60>',
        'exit.', '<wait Shell>> 60>', 'quit'],
       [' *** Deadlock detected during GC.',
        # the package shows once the default package is not pimos, as
        # in the manual's samples
        ' Goal> pimos:: genreq_filter: genreq_filter(A,B,C,[])',
        '[3]',
        ' *** Deadlock detected during GC.',
        ' Builtin> ', ' + ',
        '  Caller> pimos:: listener_cmd_builtin: do_command/ 1',
        # add alone: divide and modulo wait on add's output
        '!Builtin> ',
        '[4]',
        ' *** Deadlock detected during GC.',
        ' Goal> gcdl: b(A,B)',
        '!gcdl: a(',
        '[5]',
        ' Goal> gcdl: w(A)',
        '[6]',
        ' *** Merger deadlock detected during GC.',
        ' *** 3 merger inputs were abandoned.',
        ' Abandoned> {B,C,D}',
        '    Caller> pimos:: listener_cmd_builtin: do_command/ 1',
        '>Please execute substitutive goals.',
        'OUT =[koichi,nakao,27,10,1961]',
        'X = ok']),
    # row 50: change_password at Shell>> (server/user/pass_body.kl1): a
    # wrong old password, Sorry (HELD, wait_go04 72-75 of the user
    # table's abnormal); the right one ("" in the held pimos.logins)
    # prints nothing: the 202 write of pimos:pimos.logins goes to a copy
    # under --home (fep_fs.py LOGIN_FILES, OURS); the old password again
    # is now wrong, the new one right.  Then the attention key stops a
    # shell job (the closed window's device no longer has it, fep.py
    # prev_getl) and reaches a Listener goal.  CASE_FOLLOW: two more
    # sessions on the same --home log in with the new and the old password
    'passwd': (['<wait Shell>> 120>',
                'compile', '!package work', 'gcdl', '!exit', '<wait COMPILE> 300>',
                'change_password'] + passwords('x', 'abc', 'Sorry')
               + ['change_password'] + passwords('', 'abc')
               + ['cn', '<wait Number 60>', '<wait Shell>> 60>',
                'change_password'] + passwords('', 'def', 'Sorry')
               + ['change_password'] + passwords('abc', 'k9')
               + ['cn', '<wait Number 60>', '<wait Shell>> 60>',
                'work::gcdl:lp', '<sleep 6>',
                '<^C>', '<wait Shell>> 60>', '<sleep 2>',
                'status', '<wait stopped 60>',
                'listener', '<wait [1] 120>',
                'shoen:raise(pimos_tag#task, general_request, _GR).', '<sleep 4>',
                '<^C>', '<wait Interruption 60>', 'a', '<sleep 3>',
                'X = ok.', '<wait ok 60>',
                'exit.', '<wait Shell>> 60>', 'cn', '<wait Number 60>', 'quit'],
               ['Old Password: ', 'New Password: ', 'Retype New Password: ',
                'Sorry',
                'Old Password: ', 'New Password: ', 'Retype New Password: ',
                '!Sorry',
                'Number of node',
                'Old Password: ', 'New Password: ', 'Retype New Password: ',
                'Sorry',
                'Old Password: ', 'New Password: ', 'Retype New Password: ',
                '!Sorry',
                'Number of node',
                'stopped',
                '?? Interruption',
                'X = ok',
                'Number of node']),
    # row 49: demo.py --user super_pimos logs in as that user of the
    # held pimos.logins (uid 0): who, the task's uid and user name
    'user': (['<wait Shell>> 120>', 'who', '<sleep 4>',
              'compile', '!package work', 'regt', '!exit', '<wait COMPILE> 300>',
              'listener', '<wait [1] 120>',
              'shoen:raise(pimos_tag#task,general_request,[get_puid(P),getenv(task:user,U)]).',
              '<wait U = 60>',
              # register/3, for uid 0 only (genRhdl.kl1 300-304, 668-675)
              'work::regt:reg(R).', '<wait R = 60>',
              'exit.', '<wait Shell>> 60>', 'cn', '<wait Number 60>', 'quit'],
             ['super_pimos:  0',
              'P = normal(0)',
              'U = normal("super_pimos")',
              'R = normal_closed',
              'Number of node']),
    # a wrong password: PIMOS's Login incorrect (login.kl1 1088) and the
    # session ends, status 2 (demo.py says why on stderr)
    'baduser': (['<wait-exit 120>'],
                ['Login procedure starts.Login incorrect'], 2),
    # row 47: the performance meters.  A meter draws for ever and the
    # console waits for quiet, so Control-C twice ends the session (130).
    # rmonitor past its 100th sample (100 alarms in a row, all waited for)
    'rmon': (meter_session('rmonitor', 100, 110), ['pmeter: interval is 100'], 130),
    'amon': (meter_session('amonitor', 200, 10), ['pmeter: interval is 200'], 130),
    'pmon': (meter_session('pmeter', 200, 10), ['pmeter: interval is 200'], 130),
    # real load (2026-12-27): rmonitor beside nq13, busy PEs while it runs
    # and idle ones before and after it
    'load': (['<wait Shell>> 120>', 'compile', '!package work', 'klicshim', 'nq13_s0', '!exit', '<wait Total 300>',
              '<wait Shell>> 60>', 'setenv pmeter:interval = 200', '<wait is 200 30>',
              'rmonitor &', '<wait-draws 8 60>', 'work::main:main', '<wait 73712 200>', '<sleep 3>',
              '<^C>', '<sleep 0.4>', '<^C>', '<wait-exit 30>'], ['pmeter: interval is 200', '73712'], 130),
    # the profiling device from a program, a collection before each sample
    'prdev': (compile_listener('pptest') + [
        'print_depth(20).', 'print_length(60).', '<sleep 1>',
        'pptest:gc([idling_time,encoded_message_frequency,decoded_message_frequency,local_gc,'
        'log_event,message_handling_time],3,R).', '<wait end_of_data 60>',
        'X = ok1.', '<wait ok1 60>',
        'exit.', '<wait Shell>> 60>', 'cn', '<wait Number 60>', 'quit'],
        ['R =[[{0,', 'stop normal', 'normal(end_of_data)', 'X = ok1', 'Number of node']),

    # rows 2, 3, 7, 8, the open items of 2026-12-23 (2026-12-26)
    # row 2: the Listener's lines with @node goals, 60 of them, on a
    # seeded deterministic schedule (CASE_ENV, CASE_ARGS): the hang that
    # came once in 40 runs on threads comes there every time without
    # PIM/m's priorities
    'noderep': (COMPILE_WHERE + [
        'listener', '<wait [1] 60>',
        'default_package(work).', '<wait [2] 60>'] + [
        'atom_table:get_atom_name(abc, S)@node(3).',
        'where:show@node(3).',
        'cn:go@node(2).'] * 20 + [
        'X = done1.', '<wait done1 60>',
        'exit.', '<wait Shell>> 60>', 'quit'],
        ['S = normal("abc")', '[{0,', 'Current node   = 2'] * 20 + ['X = done1']),
    # row 3 (a): `kill N` of a stopped job, no second Control-C
    'killstop': (COMPILE_WHERE + [
        'work::where:lp', '<sleep 3>',
        '<^C>', '<wait Shell>> 60>', '<sleep 1>',
        'status', '<wait stopped 30>',
        '<kill-stopped>', '<wait was aborted 30>',
        'status', '<sleep 1>',
        'cn', '<wait Number 30>',
        'quit'],
        ['stopped work:: where: lp', 'was aborted', '!stopped', 'Number of node']),
    # row 3 (b): jobs in the background (every command is a job: the
    # compile 1, lp 2, cn 3, lp on node 1 4, the Listener 5, slow 6)
    'back': (['<wait Shell>> 120>',
              'compile', '!package work', 'klicshim', 'bg', '!exit', '<wait Total 300>', '<wait Shell>> 60>',
              # the prompt comes back while job 2 loops; stop, back
              'work::bg:lp &', '<sleep 1>',
              'cn', '<wait Number 30>',
              'status', '<wait running 30>',
              'stop 2', '<sleep 1>',
              'status', '<wait stopped 30>',
              'back 2', '<sleep 1>',
              'status', '<wait running 30>',
              # fore, and the attention key puts it back, stopped
              'fore 2', '<sleep 2>',
              '<^C>', '<wait Shell>> 30>', '<sleep 1>',
              'status', '<wait stopped 30>',
              'kill 2', '<wait was aborted 30>',
              # a loop on node 1, the Listener beside it on node 0
              'set node = 1', '<wait node is 1 30>',
              'work::bg:lp &', '<sleep 1>',
              'set node = 0', '<wait node is 0 30>',
              'listener', '<wait [1] 60>',
              'X = ok1.', '<wait ok1 30>',
              'exit.', '<wait Shell>> 30>',
              'kill 4', '<wait was aborted 30>',
              # a job that ends its count while nothing is typed, its
              # output held until `fore` (HELD, e-shell.tex 71)
              'work::bg:slow(15000000, a) &', '<sleep 13>',
              'cn', '<wait Number 30>',
              'fore 6', '<wait done(a, 2>',
              'status', '<sleep 1>',
              'cn', '<wait Number 30>',
              'quit'],
             ['"work:: bg" Loaded',
              'Number of node', '2 --> running work:: bg: lp', '2 --> stopped', '2 --> running', '2 --> stopped',
              'Job 2 was aborted',
              'The value of node is 0', 'X = ok1', 'Job 4 was aborted',
              '!done(', 'Number of node', 'done(a,15000000)', '!running', 'Number of node']),
    # row 7: fork spy (e-listener.tex 3418-3442, 4925-4970): the mode,
    # sf(Goals), and at the tracer `sf` (all the child goals) and `sf 1`
    # (the first only: wait_c, the second, stays traced)
    'sf': (['<wait Shell>> 120>',
            'compile', '!package work', 'klicshim', 'where', 'bg', '!exit', '<wait "work:: bg" Loaded 60>',
        'listener', '<wait [1] 60>',
        'default_package(work).', '<wait [2] 60>',
        'spy(where, c, *).', '<wait Spypoint 30>',
        'sf.', '<wait {SpyFork} 30>',
        'where:count(1, X).', '<wait ? 30>',
        '', '<sleep 1>', '', '<sleep 1>', '', '<wait X = 30>',
        'notrace.', '<wait [6] 30>',
        'sf( where:count(1, Y) ).', '<wait ? 30>',
        'n', '<wait Y = 30>',
        'trace( where:count(1, Z) ).', '<wait wait_c(D,B,Z)? 30>',
        'sf', '<wait ? 30>',
        '', '<sleep 1>', '', '<sleep 1>', '<wait Z = 30>',
        'trace( where:count(1, W) ).', '<wait wait_c(D,B,W)? 30>',
        'sf 1', '<wait ? 30>',
        '', '<sleep 1>', '', '<sleep 1>', '', '<sleep 1>', '', '<wait W = 30>',
        # a spied goal two calls down, through a goal not spied
        'spy(bg, c, *).', '<wait bg:c/ 30>',
        'sf( bg:top(1, V) ).', '<wait ? 30>',
        '', '<sleep 1>', '', '<sleep 1>', '', '<sleep 1>', '', '<sleep 1>',
        '', '<sleep 1>', '', '<wait V = 30>',
        'X = ok1.', '<wait ok1 30>',
        'exit.', '<wait Shell>> 30>', 'quit'],
        ['{SpyFork}',
         '<1> where: count/ 2 -->',
         '@0@4096       count/ 2',
         '+ * (1)  c(1,0,B)?',
         'where: c(1,0,B)',
         'X ={0,1}',
         '<1> where: count/ 2 -->', '+ * (1)  c(1,0,B)?', '!where: c(', 'Y ={0,1}',
         'wait_c(D,B,Z)?', 'where: c(1,0,D)', '!where: wait_c(', 'Z ={0,1}',
         'wait_c(D,B,W)?', 'where: c(1,0,D)', 'where: wait_c(1,0,W)', 'W ={0,1}',
         '<1> bg: top/ 2 -->', 'mid/ 2', '+ * (1)  c(1,0,', 'mid/ 2', '+ * (1)  c(1,0,', 'V ={1,1}',
         'X = ok1']),
    # row 8: e-listener.tex Example 6, Control-C and `a` once each on a
    # profiled loop, here and on node 1
    'profint': (compile_listener('proftest') + [
        'profile(proftest:loop).', '<sleep 3>',
        '<^C>', '<wait Interruption 60>', 'a',
        '<wait reductions 30>', '<wait [3] 30>',
        'X = after1.', '<wait after1 30>',
        'profile(proftest:farloop).', '<sleep 3>',
        '<^C>', '<wait Interruption 60>', 'a',
        '<wait reductions 30>', '<wait [5] 30>',
        'X = after2.', '<wait after2 30>',
        'exit.', '<wait Shell>> 30>', 'quit'],
        ['?? Interruption', 'Attention accepted', '1: proftest: loop', 'reductions', 'X = after1',
         '?? Interruption', 'Attention accepted', '2: proftest: farloop', 'reductions', 'X = after2']),
}
# checks on a session's whole output and stderr: f(out, err, n), what failed
CASE_CHECK = {'rmon': meter.check_meter('rmonitor', 100, 110),
              'amon': meter.check_meter('amonitor', 200, 10),
              'pmon': meter.check_meter('pmeter', 200, 10),
              'prdev': meter.check_device(3, 100),
              'load': meter.check_load(200)}


# rows 10 and 33 (2026-12-25), wmt.kl1; compile_listener's prompts
CASES['windows'] = (['<wait Shell>> 120>', 'compile', '!package work', 'wmt', '!exit',
                     '<wait COMPILE> 300>', '<wait Shell>> 60>',
                     # e-shell.tex 161: a shell job's output in a window
                     'cat <= file("wmt.kl1") => window("out")', '<wait [2 out: closed] 60>',
                     'listener', '<wait [1] 120>',
                     'default_package(work).', '<wait [2] 60>',
                     'wmt:two(R).', '<wait [3] 60>',
                     'wmt:buf(R).', '<wait [now in window 60>', '<sleep 1>',
                     '%window', '%window b2', 'a line', '<wait [4] 60>',
                     '%window 0',
                     'wmt:talk(R).', '<wait name? 60>', '<sleep 1>', 'Ann', '<wait [5] 60>',
                     # e-inspecto.tex, the monitor: in the Listener's window ..
                     'monitor(S, s), wmt:late(S).', '<wait == [a 60>', '<sleep 1>', '',
                     '<wait == [] 60>', '<sleep 1>', '', '<wait [6] 60>',
                     # .. and in one of its own
                     'monitor_and_fork(S, f), wmt:late(S).', '<wait == [a 60>', '<sleep 4>',
                     '%window INSPECTOR: 1 f _', '', '<wait == [] 60>', '<sleep 1>',
                     '%window 0', 'X = done.', '<wait X = done 60>', '<sleep 1>',
                     'exit.', '<wait Shell>> 60>', 'quit'],
                    ['[2 out: opened, 47 x 14 at (224,224)]',
                     '[2 out] % wmt.kl1 (OURS', '[2 out] :- module wmt.', '[2 out: closed]',
                     '[3 KL1 Listener: opened,', '[now in window 3 KL1 Listener]',
                     '[4 left: opened, 20 x 3', '[5 right: opened, 20 x 3',
                     '[4 left] one', '[5 right] two', '[4 left] three', '[5 right] four',
                     'R =[normal,normal]',
                     '[now in window 7 b2]', '[6 b1] in shared',
                     '[6 b1] 12 x 2 at (0,0), off the screen',
                     '[7 b2] 12 x 2 at (0,0), shown, waits for a line',
                     '+- 7 b2 -----+', '|in shared   |', '[7 b2: closed]',
                     '[now in window 3 KL1 Listener]', 'R =[normal,normal]',
                     '[now in window 8 talk]', 'name? hello Ann', '[8 talk: closed]',
                     'R =["Ann',
                     '>monitor:1 s started', 'aq:1 s C == [a,b|B] ?', 'aq:1 s D == [] ?',
                     '>monitor:1 s terminated', 'S =[a,b]',
                     '[9 INSPECTOR: 1 f _: opened, 40 x 10', '[9 INSPECTOR: 1 f _] >monitor:1 f started',
                     '[9 INSPECTOR: 1 f _: beep]', '[9 INSPECTOR: 1 f _] aq:1 f B == [a,b|A] ?',
                     '|aq:1 f B == [a,b|A] ?', '[now in window 9 INSPECTOR: 1 f _]', 'aq:1 f C == [] ?',
                     '[now in window 3 KL1 Listener]', 'X = done',
                     '[3 KL1 Listener: closed]', '[now in window 1 PIMOS CONSOLE]'])
CASES['winmsg'] = (compile_listener('wmt') + [
    'print_depth(20).', 'print_length(60).',
    'wmt:set(R).', '<wait R =[ 60>', '<sleep 1>',
    'wmt:asks(R).', '<wait R =[ 60>', '<sleep 1>',
    'wmt:mouse(R).', '<wait R =[ 60>', '<sleep 1>',
    'wmt:bad(R).', '<wait R =[ 60>', '<sleep 1>',
    'exit.', '<wait Shell>> 60>', 'quit'],
    ['[3 set: opened, 20 x 5 at (30,40)]', '[3 set: beep]', '[3 set] before', '[3 set: cleared]',
     '[3 set: under the other windows]', '[3 set: 33 x 7 at (30,40)]', '[3 set: shown]',
     '[3 set] after',
     'R =[normal,normal,normal,normal,normal,normal,normal,normal,normal,normal(33,7),normal,normal]',
     '[4 asks: text buffer notes]',
     # get_title, get_char_size, get_position, get_font, get_buffer_name, get_max_size
     'R =[normal("asks"),', 'normal(40,9),', 'normal(12,34),', 'normal("font:kanji_16.font"),',
     'normal("notes"),', 'normal(107,60)]',
     'R =[normal,normal(296,296),normal,normal(47,14)]',
     'R =[abnormal,normal(6,7)]'])

# row 27 (2026-12-26), strio.kl1
CASE_FILE['strio'] = os.path.join(PIM, 'docs', 'shell_probe_2026-12-26_row27', 'strio.kl1')
CASES['strio'] = (['<wait Shell>> 120>', 'compile', '!package work', 'strio', '!exit',
                   '<wait COMPILE> 300>', '<wait Shell>> 60>',
                   'work::string_io_example:go', '<wait [now in window 60>', '<sleep 1>',
                   'tset', '<wait nothing chosen 60>',
                   'test', '<wait test start 60>', '<sleep 1>',
                   'analysis', '<wait analysis start 60>', '<sleep 1>',
                   'manipulate', '<wait manipulate start 60>', '<sleep 1>',
                   'check', '<wait check start 60>', '<sleep 1>',
                   '%window ECHO WINDOW', '%window 0',
                   'exit', '<wait Shell>> 60>',
                   'work::string_io_example:go', '<wait [now in window 60>', '<sleep 1>',
                   '<^C>', '<wait Shell>> 60>', '<sleep 1>', 'status', '<wait stopped 60>',
                   '<sleep 1>', '<kill-stopped>', '<wait aborted 60>',
                   'cn', '<wait Number 60>',
                   'listener', '<wait [1] 60>', 'default_package(work).', '<wait [2] 60>',
                   'siot:missing(string#"paragraph##receiver", R).', '<wait R = 60>',
                   'siot:early(R).', '<wait R = 60>',
                   'siot:edges(R).', '<wait R = 60>', '<sleep 1>',
                   'siot:twice(R).', '<wait [now in window 60>', '<sleep 1>',
                   'check', '<wait [now in window 60>', '<sleep 1>', 'analysis', '<wait R = 60>',
                   'exit.', '<wait Shell>> 60>', 'quit'],
                  ['"work:: string_io_example" Loaded',
                   '[2 MENU: opened, 10 x 5 at (224,224)]',
                   '[2 MENU] test', '[2 MENU] analysis', '[2 MENU] manipulate',
                   '[2 MENU] check', '[2 MENU] exit',
                   '[3 ECHO WINDOW: opened, 36 x 13 at (180,0)]',
                   '[3 ECHO WINDOW] PLEASE SELECT MENU', '[now in window 2 MENU]',
                   '[2 MENU: no such item, nothing chosen]',
                   '[3 ECHO WINDOW] test start ... end', '[3 ECHO WINDOW] PLEASE SELECT MENU',
                   '[3 ECHO WINDOW] analysis start ... end',
                   '[3 ECHO WINDOW] manipulate start ... end',
                   '[3 ECHO WINDOW] check start ... end',
                   '|test start ... end ',
                   '[3 ECHO WINDOW] SESSION END', '[3 ECHO WINDOW] Terminate Device',
                   '[2 MENU: closed]', '[3 ECHO WINDOW: closed]',
                   '[now in window 1 PIMOS CONSOLE]',
                   '[now in window 4 MENU]', '[now in window 1 PIMOS CONSOLE]',
                   'stopped work:: string_io_example: go',
                   '[5 ECHO WINDOW] Terminate Device', '[4 MENU: closed]', 'was aborted',
                   'Number of node',
                   'R =[abnormal,made]',
                   'R =[abnormal,abnormal,abnormal]',
                   '[9 ECHO WINDOW] a line', '[9 ECHO WINDOW] another',
                   'R =[abnormal,normal(""),normal(""),abnormal,normal("")]',
                   '[11 ECHO WINDOW] first', '[13 ECHO WINDOW] second',
                   '[now in window 10 MENU]', '[now in window 12 MENU]',
                   'R =[3,1]', '[now in window 1 PIMOS CONSOLE]'])


# the SCSI request server (2026-12-27), scsi.kl1: a disk and a tape image
# made afresh in the case's output directory ({out})
CASE_FILE['scsi'] = os.path.join(PIM, 'docs', 'shell_probe_2026-12-27_storage', 'scsi.kl1')
CASE_ARGS['scsi'] = ['--disk', '{out}/scsi_disk.img', '--tape', '{out}/scsi_tape.tap',
                     '--user', 'super_pimos']
CASE_FRESH = {'scsi': ('scsi_disk.img', 'scsi_tape.tap')}


def scsi_session(goals):
    return (['<wait Shell>> 120>', 'compile', '!package work', 'scsi', '!exit',
             '<wait COMPILE> 300>', 'listener', '<wait [1] 120>',
             'default_package(work).', '<wait [2] 60>', 'print_depth(20).', 'print_length(60).'] +
            [x for g in goals.split() for x in ('scst:%s(R).' % g, '<wait R = 60>', '<sleep 1>')] +
            ['exit.', '<wait Shell>> 60>', 'quit'])


CASES['scsi'] = (scsi_session('may conf disk again bad tape marks limits none'), [
    'R = allowed',
    'R = normal([processor({0,0,0},7,""),direct_access({0,0,0},2,""),sequential_access({0,0,0},4,"")])',
    'R =[ok,normal,normal(1312343,512),normal(1024),normal(512),same(1024),same(512)]',
    'R =[ok,same(1024),same(512),differs(1,0)]',
    'R =[ok,abnormal(check_condition(0,0,extended(0,5,1312344,8#{0,0,0,0,33,0})),0),'
    'abnormal(others(0,1,0),0),refused,same(512)]',
    # a filemark (128) and the end of the data (8), each with the 50 not read
    'R =[ok,normal,normal(50),normal,same(100),same(7),same(1024),'
    'abnormal(check_condition(0,0,extended(0,128,50,8#{0,0,0,0,0,0})),0),same(50),'
    'abnormal(check_condition(0,0,extended(0,8,50,8#{0,0,0,0,0,0})),0)]',
    # 60 asked of a record of 100: the wrong length (32), 60 - 100
    'R =[ok,normal,same(50),normal,same(7),'
    'abnormal(check_condition(0,0,extended(0,32,-40,8#{0,0,0,0,0,0})),60),normal,'
    'abnormal(check_condition(0,0,extended(0,8,50,8#{0,0,0,0,0,0})),0)]',
    'R =[ok,{0,255,255,1},{0,0,{0,512,0}},abnormal(check_condition(0,0,extended(0,5,8#{0,0,0,0,26,0})))]',
    'R = abnormal(no_status(8,0))'])
# an ordinary user, and a bus with the FEP alone
CASE_FILE['scsiuser'] = CASE_FILE['scsi']
CASES['scsiuser'] = (scsi_session('may'), ['R = refused'])


def scsi_images(text, _err, _n):
    """the images on the host, read without scsi_targets.py: the bytes
    scsi.kl1's disk/1 and tape/1 say they wrote, and nothing else"""
    def buf(n, k):
        return bytes((i * 7 + k) % 256 for i in range(n))
    bad = []
    m = re.search(r'unit 2: disk (.*)', text), re.search(r'unit 4: tape (.*)', text)
    if None in m:
        return ['no SCSI images named']
    disk, tape = m[0].group(1), m[1].group(1)
    with open(disk, 'rb') as f:
        f.seek(4 * 512)
        got = f.read(4 * 512)
        f.seek(1312342 * 512)
        end = f.read()
    if got != bytes(512) + buf(1024, 3) + bytes(512):
        bad.append('the disk image, blocks 4 to 7')
    if end != bytes(512) + buf(512, 90):
        bad.append('the disk image, its last two blocks')

    def rec(b):
        n = len(b).to_bytes(4, 'little')
        return n + b + b'\0' * (len(b) % 2) + n
    three = buf(1024, 3)
    if open(tape, 'rb').read() != rec(buf(100, 1)) + rec(buf(7, 2)) + rec(three[:512]) + rec(three[512:]) \
            + bytes(4) + rec(buf(50, 4)):
        bad.append('the tape image')
    return bad


CASE_CHECK['scsi'] = scsi_images
# Sessions run after a case that passed, on its --home ('<home>' in the
# arguments): (name, demo.py's arguments, script, checks[, exit status]).
CASE_ARGS['passwd'] = ['--home', '<home>']
CASE_FOLLOW = {'passwd': [
    # the last password set logs in, and is the one change_password takes
    ('passnew', ['--home', '<home>', '--password', 'k9'],
     ['<wait Shell>> 120>', 'who', '<sleep 4>', 'change_password'] + passwords('k9', 'k9')
     + ['cn', '<wait Number 60>', 'quit'],
     ['pimos:  0', 'Retype New Password: ', '!Sorry', 'Number of node']),
    # the held file's password no longer does
    ('passold', ['--home', '<home>'], ['<wait-exit 120>'],
     ['Login procedure starts.Login incorrect'], 2)]}

# more than one FEP (2026-12-27), mfep.kl1: FEP number 1 on the SCSI and
# the node FAR behind FEP 0 (ref/pimm/fep_multi.py), their files afresh
CASE_FILE['mfep'] = os.path.join(PIM, 'docs', 'shell_probe_2026-12-27_leftovers', 'mfep.kl1')
CASE_ARGS['mfep'] = ['--home', '{out}/mfep_home', '--fep', 'SLAVE', '--node', 'FAR']
CASE_FRESH['mfep'] = tuple('mfep_home-fep/%s/sys/user/pmpsi/who.txt.%d' % (n, v)
                           for n in ('SLAVE', 'FAR') for v in (1, 2))
_MFEP = [('n(R)', 'R = normal(2)'), ('host(own,R)', 'R ="PSI"'), ('host(1,R)', 'R ="SLAVE"'),
         ('host({0,"FAR"},R)', 'R ="FAR"'), ('host({0,"NONE"},R)', 'R = abnormal'),
         ('host(2,R)', 'R = abnormal'),
         ('write(1,"on one",R)', 'R = normal(normal("SLAVE::>sys>user>pmpsi>who.txt.1"))'),
         ('write({0,"FAR"},"on far",R)', 'R = normal(normal("FAR::>sys>user>pmpsi>who.txt.1"))'),
         ('read(own,R)', 'R = open(abnormal)'), ('read(1,R)', 'R = normal("on one")'),
         ('read({0,"FAR"},R)', 'R = normal("on far")'), ('read(2,R)', 'R = file(abnormal)'),
         ('conn(1,R)', 'R = normal(1)'), ('over(R)', 'R ={normal("again"),normal("on far")}'),
         ('mix(R)', 'R ={"PSI","SLAVE","FAR",normal("again"),normal("on far")}')]
CASES['mfep'] = (compile_listener('mfep') + [x for g, _r in _MFEP
                                             for x in ('mfep:%s.' % g, '<wait R 15>', '<sleep 0.5>')] +
                 ['mfep:win(1,R).', '<wait [FEP SLAVE] name? 15>', '%fep SLAVE bob', '<wait normal("bob") 15>',
                  'mfep:win({0,"FAR"},R).', '<wait [FEP FAR] name? 15>', '%fep FAR amy',
                  '<wait normal("amy") 15>', 'exit.', '<wait Shell>> 15>', 'quit'],
                 [r for _g, r in _MFEP] + ['[FEP SLAVE] name?', 'R = normal("bob")', '[FEP SLAVE] thanks',
                                           '[FEP FAR] name?', 'R = normal("amy")', '[FEP FAR] thanks'])

# the PIMOS file system (2026-12-27, ref/pimosfs/README.md): its modules
# compiled and its service started, then goals at the Listener
PFS = os.path.join(PIM, 'ref', 'pimosfs')
CASE_SETUP = {}


def pfs_session(goals, tests=('pfst',)):
    """goals: [(goal, what the Listener shows for its R)]"""
    mods = ('pfsd', 'pfsl', 'pfsv', 'pfsc', 'pfs') + tests
    return (['<wait Shell>> 120>', 'compile', '!package work'] + list(mods) + ['!exit', '<wait COMPILE> 100>'] +
            ['work::pfs:go &', '<wait Shell>> 20>', 'listener', '<wait [1] 60>', 'default_package(work).',
             '<wait [2] 20>', 'print_depth(20).', 'print_length(100).', '<wait [4] 20>'] +
            [x for g, _w in goals for x in ('%s.' % g, '<wait R 30>', '<sleep 0.3>')] +
            ['exit.', '<wait Shell>> 20>', 'quit'], [w for _g, w in goals])


def pfs_args(disk, tests=()):
    return ['--user', 'super_pimos', '--disk', disk] + [
        x for m in ('pfsl', 'pfsv', 'pfsc', 'pfs', 'pfst') for x in ('--file', os.path.join(PFS, m + '.kl1'))] + [
        x for t in tests for x in ('--file', t)]


# a collection on every node: PIMOS reports what waits for ever and aborts
# its job, so a stream the service forgot to close shows
PFS_GC = [('pfst:gc(R)', 'R = normal'), ('pfst:gc(R)', 'R = normal')]


def req(text, result='normal'):
    return 'pfst:one({%s},R)' % text, 'R = %s' % result


for _c in ('pfs', 'pfs2', 'pfskappa'):
    CASE_FILE[_c] = os.path.join(PFS, 'pfsd.kl1')
CASE_ARGS['pfs'] = pfs_args('{out}/pfs.img,blocks=8192,journal={out}/pfs.journal')
CASE_FRESH['pfs'] = ('pfs.img', 'pfs.journal')
CASES['pfs'] = pfs_session([
    req('format,2,0,{3,512,64,64}'), req('format,2,0,{3,500,64,64}', 'abnormal(bad_shape)'), req('mount,r,2,0'),
    ('pfst:fill(">f",R)', 'R =[normal,1000,3000,same(3000),same(50),normal(3000),normal]'),
    ('pfst:tree(R)', 'R =[normal(normal,normal,normal),data(2,0),{abnormal(exists),abnormal(not_empty),'
     'abnormal(into_itself),normal},[".","..","y"],[".","..","f","a","c"],normal(abnormal(no_file)),data(1,0),'
     '{abnormal(not_empty),normal,normal,normal},[".","..","f"],abnormal(no_file)]'),
    ('pfst:many(">d",70,R)', 'R = normal(70,72)'), ('pfst:less(">d",70,R)', 'R ={63,9,directory(2,2048)}'),
    ('pfst:big(R)', 'R =[normal,6000,6000,same(6000),same(6000),zeros(10),normal(106000),normal]'),
    ('pfst:share(R)', 'R =[[1,1,1,1],[2,2,2,2],[3,3,3,3],[4,4,4,4]]'), ('pfst:race(20,R)', 'R = kept(all)'),
    ('pfst:names(R)', 'R =[[data,data,data,data],normal,[abnormal(no_file),abnormal(no_file),abnormal(no_file),'
     'abnormal(no_file)],normal,[directory,directory,directory,directory],normal]'),
    ('pfst:busy(R)', 'R =[normal,same(3000),-4,abnormal(no_file),0]'),
    req('dismount,r')] + PFS_GC + [req('list,">"', 'abnormal(no_volume)'), req('mount,r,2,0'),
    ('pfst:back(R)', 'R ={[same(6000),same(6000),normal(106000)],same(3000)}'),
    ('pfst:dirty(R)', 'R =[normal,500]')])


def pfs_volume(path, base=0, failed=False):
    sys.path.insert(0, PFS)
    import pfs_check
    with open(path, 'rb') as f:
        return pfs_check.Volume(f.read(), base, failed)


def pfs_images(text, _err, _n):
    """the image left without a dismount, and every stop on the way to it"""
    out = os.path.dirname(re.search(r'unit 2: disk (.*)', text).group(1))
    v = pfs_volume(os.path.join(out, 'pfs.img'))
    bad = list(v.wrong)
    want = {'>d', '>f', '>big', '>sh', '>race', '>late'} | {'>d>file%03d' % i for i in range(0, 70, 10)}
    if set(v.paths) != want or v.clean:
        bad.append('the names on the disk: %r' % sorted(set(v.paths) ^ want))
    elif v.contents(v.paths['>f']) != bytes((i * 7 + 5) % 251 for i in range(3000)):
        bad.append('the bytes of >f')
    import pfs_check
    stops, vols, states, wrong = pfs_check.crash(os.path.join(out, 'pfs.journal'), 0)
    if states < 150:
        bad.append('only %d updates in %d stops' % (states, stops))
    return bad + wrong[:3]


CASE_CHECK['pfs'] = pfs_images


# a failure in the middle of an update: of case pfs's journal, the disk as
# it was with one block of three written of a log, and with all three
def pfs_cut(out, n):
    if not os.path.exists(os.path.join(out, 'pfs.journal')):
        print(drive('pfs', n, out, False)[1], flush=True)
    sys.path.insert(0, PFS)
    import pfs_check
    ws = list(pfs_check.writes(os.path.join(out, 'pfs.journal')))
    v = pfs_volume(os.path.join(out, 'pfs.img'))
    logs = [k for k, (at, d) in enumerate(ws) if (at - 8) % (v.size * 2) < v.logs and len(d) == 3 * 512]
    def cut(n, name):
        img = os.path.join(out, 'pfs_%s.img' % name)
        shutil.copy(os.path.join(out, 'pfs.img'), img)
        pfs_check.main(['--cut', os.path.join(out, 'pfs.journal'), n, img])
        shutil.copy(img, img + '.was')
        return sum(p.startswith('>d>') for p in pfs_volume(img).paths)
    # an unlink of >d's: its first block alone says that the file has no
    # name left, while the directory still has it
    for k in logs[len(logs) // 2:]:
        if cut('%d.1' % k, 'torn') > cut('%d' % (k + 1), 'whole') > 20:
            break


CASE_SETUP['pfs2'] = pfs_cut
CASE_ARGS['pfs2'] = pfs_args('{out}/pfs_torn.img') + ['--disk', '{out}/pfs_whole.img,unit=3']
CASES['pfs2'] = pfs_session([
    req('mount,r,2,0', 'normal(recovered)'), ('pfst:count(">d",R)', 'R = '), req('dismount,r'),
    req('mount,w,3,0', 'normal(recovered)'), ('pfst:count(">d",R)', 'R = '),
    ('pfst:fill(">g",R)', 'R =[normal,1000,3000,same(3000),same(50),normal(3000),normal]'), req('dismount,w'),
    # a volume of 84 blocks filled
    req('format,2,6144,{1,128,64,32}'), req('mount,s,2,6144'),
    ('pfst:smalls(R)', 'R = done'), ('pfst:full(s,R)', 'R =[88000,abnormal(volume_full),same(8000),normal,normal,normal,87]'), req('dismount,s'),
    # who may do what: user 5 cannot write the root directory; 6, of the
    # file's group, reads it only; 9 neither, until its owner says so
    ('pfst:perm(6600,R)', 'R =[{abnormal(no_permission),normal,normal},abnormal(refused),{abnormal(no_permission),'
     'abnormal(no_permission),abnormal(no_permission)},abnormal(no_permission),abnormal(no_permission),normal,4]')] + PFS_GC + [req('stop')] + PFS_GC)


def pfs_recovered(text, _err, _n):
    out = os.path.dirname(re.search(r'unit 2: disk (.*)', text).group(1))
    bad, seen, before = [], [int(x) for x in re.findall(r'\] +R = (\d+)\n', text)], []
    for name in ('torn', 'whole'):
        img = os.path.join(out, 'pfs_%s.img' % name)
        was, now = pfs_volume(img + '.was'), pfs_volume(img, failed=True)
        bad += was.wrong + now.wrong
        before.append(2 + sum(p.startswith('>d>') for p in was.paths))
        if not was.incomplete == (name == 'torn') or not now.clean:
            bad.append('%s: %d incomplete, clean %d' % (name, was.incomplete, now.clean))
        if set(now.paths) - {'>g'} != set(was.paths):
            bad.append('%s: the names after the recovery' % name)
    if seen != before or before[0] == before[1]:
        bad.append('the Listener counts %r, the images hold %r' % (seen, before))
    return bad + pfs_volume(os.path.join(out, 'pfs_torn.img'), 6144).wrong


CASE_CHECK['pfs2'] = pfs_recovered


# Kappa-P's own client of this file system (HELD), and two volumes
def kappa_sources(out, _n):
    import tarfile
    import io
    tar = os.path.join(PIM, 'docs', 'nonlocal', 'ifs', 'kbms-clp', 'pimos', 'kappa-p.tar.Z')
    raw = subprocess.run(['gzip', '-dc', tar], stdout=subprocess.PIPE, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for m in t:
            if os.path.basename(m.name) in ('io_pimos.kl1', 'file_info_pimos.kl1') and m.isfile():
                with open(os.path.join(out, os.path.basename(m.name)), 'wb') as f:
                    f.write(t.extractfile(m).read())


CASE_SETUP['pfskappa'] = kappa_sources
CASE_FRESH['pfskappa'] = ('pfsk.img',)
CASE_ARGS['pfskappa'] = pfs_args('{out}/pfsk.img,blocks=8192', (
    '{out}/file_info_pimos.kl1', '{out}/io_pimos.kl1', os.path.join(PFS, 'pfsk.kl1')))
CASES['pfskappa'] = pfs_session([
    req('format,2,0,{2,512,64,64}'), req('format,2,4096,{2,512,64,64}'), req('mount,r,2,0'), req('mount,k,2,4096'),
    req('mkdir,">vol",493'), req('connect,k,">vol"'), req('mkdir,">vol>in",493'),
    req('list,">vol>in>..>.."', 'normal([{".",63},{"..",63},{"vol",62}])'),
    req('rmdir,">vol"', 'abnormal(not_empty)'), req('move,">vol>in",">x"', 'abnormal(other_volume)'),
    req('dismount,r', 'abnormal(volumes_mounted)'),
    ('pfsk:kappa(R)', 'R =[normal,0,normal,12288,normal,normal,normal(same(4096)),normal(same(4096)),out_of_bounds,normal]'),
    req('dismount,k'), req('list,">vol"', 'normal([{".",62},{"..",63}])'), req('mount,k,2,4096'),
    ('pfsk:kappa2(R)', 'R =[normal,12288,normal,same(4096)]'), req('dismount,k'), req('dismount,r')] + PFS_GC + [req('stop')],
    ('pfst', 'file_info_pimos', 'io_pimos', 'pfsk'))


def pfs_two(text, _err, _n):
    img = re.search(r'unit 2: disk (.*)', text).group(1)
    k = pfs_volume(img, 4096)
    page = bytes((i * 7 + 2) % 251 for i in range(4096))
    return pfs_volume(img).wrong + k.wrong + ([] if k.contents(0)[8192:] == page else ['page 2 of file 0'])


CASE_CHECK['pfskappa'] = pfs_two


# ---- the network (docs/network.md, 2026-12-27) --------------------------------
class Client:
    """A program outside PIMOS: a TELNET caller, a plain TCP one, or a
    terminal at a user's node (ref/pimm/fep_remote.py).  text: all it was
    sent, in the case's output directory as net_CASE_NAME.txt"""

    def __init__(self, path, out, kind, *a):
        import select
        import socket
        self.select, self.log, self.text, self.pos = select.select, open(path, 'w'), '', 0
        self.proc = self.sock = None
        if kind == 'terminal':
            m = re.search(r'fep_remote.py (\S+)\]', out)
            self.proc = subprocess.Popen([sys.executable, '-u', os.path.join(PIM, 'ref', 'pimm', 'fep_remote.py'),
                                          m.group(1)] + list(a), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT)
            self.fd = self.proc.stdout.fileno()
        else:
            m = re.search(r"PIMOS's port %d is 127.0.0.1:(\d+)" % a[0], out)
            self.sock = socket.create_connection(('127.0.0.1', int(m.group(1))), 10)
            if kind == 'telnet':        # IAC DO ECHO, IAC DO SGA
                self.sock.sendall(b'\xff\xfd\1\xff\xfd\3')
            self.fd = self.sock.fileno()

    def read(self, seconds):
        """what has come; False at the end of it"""
        if not self.select([self.fd], [], [], seconds)[0]:
            return True
        b = os.read(self.fd, 65536)
        t = b.decode('latin-1')
        self.text += t
        self.log.write(t)
        self.log.flush()
        return bool(b)

    def send(self, b):
        if self.sock:
            self.sock.sendall(b)
        else:
            self.proc.stdin.write(b)
            self.proc.stdin.flush()

    def until(self, text, seconds):
        end, open_ = time.time() + seconds, True
        while True:
            i = self.text.find(text, self.pos)
            if i >= 0:
                self.pos = i + len(text)
                return None
            if not open_ or time.time() > end:
                return 'no %r within %gs: %r' % (text, seconds, self.text[self.pos:][-200:])
            open_ = self.read(0.2)

    def close(self):
        if self.sock:
            self.sock.close()
        else:
            self.proc.stdin.close()
            try:
                self.proc.wait(20)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
                return 'it did not end'
        self.log.close()


def net_step(step, clients, name, out_dir, out):
    """a script's ('net', CLIENT, WHAT, ..): 'telnet' or 'tcp' PORT and
    'terminal' ARG.. begin one; 'line' TEXT and 'raw' BYTES go out; 'until'
    TEXT SECONDS; 'kill'; 'close'; 'status' N, a terminal has ended so.  -> what is
    wrong, or None"""
    who, what, *a = step[1:]
    if what in ('telnet', 'tcp', 'terminal'):
        clients[who] = Client(os.path.join(out_dir, 'net_%s_%s.txt' % (name, who)), open(out).read(), what, *a)
        return None
    c = clients[who]
    if what == 'line':
        c.send(a[0].encode('latin-1') + (b'\r\n' if c.sock else b'\n'))
    elif what == 'raw':
        c.send(a[0])
    elif what == 'kill':            # the job `status` last listed as stopped
        c.send(b'kill %s\r\n' % (re.findall(r'(\d+) --> stopped', c.text) or ['0'])[-1].encode())
    elif what == 'until':
        why = c.until(*a)
        return why and '%s: %s' % (who, why)
    elif what == 'close':
        why = c.close()
        return why and '%s: %s' % (who, why)
    elif what == 'status':
        try:
            got = c.proc.wait(20)
        except subprocess.TimeoutExpired:
            got = 'none'
        if got != a[0]:
            return '%s: exit status %s, not %s' % (who, got, a[0])
    return None


def telnet_login(who, user='pimos', password=''):
    """the three questions of PIMOS's TELNET (tlogin.kl1 login3 ..
    wait_tlogin6), answered at once, the options too, as a host's `telnet`
    does: no password may show (fep_net.QUIET)"""
    return [('net', who, 'telnet', 5023), ('net', who, 'until', '(Ver 3.600)\r\nlogin: ', 30),
            ('net', who, 'line', user), ('net', who, 'until', 'password:', 30),
            ('net', who, 'line', password), ('net', who, 'until', 'password of FEP[pmpsi@0]:', 30),
            ('net', who, 'line', ''), ('net', who, 'until', '\r\nShell>> ', 30)]


NET = os.path.join(PIM, 'docs', 'shell_probe_2026-12-27_net', 'soct.kl1')
# every port a free one, so that checks may run side by side
NET_ARGS = ['--net'] + [x for p in (5023, 7001, 7777) for x in ('--net-port', '%d=0' % p)]
NET_CASES = ('sockets', 'telnet', 'telnetint', 'rlogin')
for _k in NET_CASES:
    CASE_FILE[_k], CASE_ARGS[_k] = NET, NET_ARGS
CASE_FILE['telnetint'] = os.path.join(R2378, 'bg.kl1')
# N1: soct.kl1 on the host's sockets
CASES['sockets'] = (compile_listener('soct') + [
    'soct:taken(7777, R).', '<wait R = 60>', 'soct:late(R).', '<wait R = 60>',
    'soct:serve(7001, R).', "<wait port 7001 is 60>", '<sleep 0.3>',
    ('net', 'a', 'tcp', 7001), ('net', 'a', 'raw', b'abc'), ('net', 'a', 'until', 'Abc', 20),
    ('net', 'a', 'raw', b'Hello'), ('net', 'a', 'until', 'hello', 20), ('net', 'a', 'close'),
    '<wait R = 60>',
    # PIMOS calls out: to itself, a server of its own on another job's socket
    'soct:serve(7001, S), soct:call({127,0,0,1}, 7001, R).', '<wait S = 60>',
    'soct:serve(7001, S), soct:call(string#"localhost", 7001, R).', '<wait S = 60>',
    'soct:call({10,0,0,1}, 7001, R).', '<wait R = 60>', 'soct:call({127,0,0,1}, 7001, R).', '<wait R = 60>',
    '<sleep 0.5>', 'exit.', '<wait Shell>> 60>', 'quit'],
    ['R = abnormal', 'R = abnormal', 'R =[{127,0,0,1},3,5,disconnected]',
     'R =[80,105,110,103]', 'R =[80,105,110,103]', 'R = abnormal', 'R = abnormal'])
# N2: PIMOS's own TELNET.  Two users at once, a third refused; 13 queens
# compiled and run by one while the other is answered
CASES['telnet'] = (['<wait logins at 120>'] + telnet_login('a') + telnet_login('b', 'me') + [
    ('net', 'c', 'telnet', 5023), ('net', 'c', 'until', 'login: ', 30), ('net', 'c', 'line', 'nobody'),
    ('net', 'c', 'until', 'password:', 30), ('net', 'c', 'line', 'secret'), ('net', 'c', 'until', 'Sorry!', 30),
    ('net', 'a', 'line', 'cn'), ('net', 'a', 'until', 'Number of node = ', 30), ('net', 'a', 'until', 'Shell>> ', 30),
    ('net', 'b', 'line', 'who'), ('net', 'b', 'until', 'telnet', 30), ('net', 'b', 'until', 'Shell>> ', 30),
    ('net', 'a', 'line', 'compile'), ('net', 'a', 'until', 'COMPILE> ', 60)]
    + [x for y in ('!package work', 'klicshim', 'nq13_s0') for x in (
        ('net', 'a', 'line', y), ('net', 'a', 'until', 'COMPILE> ', 120))] + [
    ('net', 'a', 'line', '!exit'), ('net', 'a', 'until', 'Shell>> ', 60),
    ('net', 'a', 'line', 'work::main:main'), '<sleep 0.3>',
    ('net', 'b', 'line', 'cn'), ('net', 'b', 'until', 'Number of node = ', 30),
    ('net', 'a', 'until', '73712', 240), ('net', 'a', 'until', 'Shell>> ', 60),
    # a caller who goes, and one who comes after
    ('net', 'b', 'close')] + telnet_login('d') + [
    ('net', 'd', 'line', 'who'), ('net', 'd', 'until', 'Shell>> ', 30),
    'cn', '<wait Number of node 60>', '<wait Shell>> 60>', 'quit'],
    ['TELNET LOGIN SERVICE STARTS ***', "[network: PIMOS's port 5023 is 127.0.0.1:", 'Number of node = '])
# N2: Control-C and the TELNET Interrupt Process, IAC IP, are PIMOS's
# attention key (tel_ses.kl1 telnet_parse1_ip, telnet_parse2 tel#ip)
CASES['telnetint'] = (['<wait logins at 120>'] + telnet_login('a')
                      + [x for y in ('compile', '!package work', 'klicshim', 'bg') for x in (
                          ('net', 'a', 'line', y), ('net', 'a', 'until', 'COMPILE> ', 120))]
                      + [('net', 'a', 'line', '!exit'), ('net', 'a', 'until', 'Shell>> ', 60)]
                      + [x for key in (b'\3', b'\xff\xf4\xff\xf2') for x in (
                          ('net', 'a', 'line', 'work::bg:lp'), '<sleep 1>', ('net', 'a', 'raw', key),
                          ('net', 'a', 'until', 'Shell>> ', 30), ('net', 'a', 'line', 'status'),
                          ('net', 'a', 'until', '--> stopped work:: bg: lp', 30), ('net', 'a', 'until', 'Shell>> ', 30),
                          ('net', 'a', 'kill'), ('net', 'a', 'until', 'was aborted', 30),
                          ('net', 'a', 'until', 'Shell>> ', 30))]
                      # rubout, "are you there" (IAC AYT), and the Listener on the line
                      + [('net', 'a', 'raw', b'cx\x7fn\r\n'), ('net', 'a', 'until', 'Number of node = ', 30),
                         ('net', 'a', 'until', 'Shell>> ', 30),
                         ('net', 'a', 'raw', b'\xff\xf6'), ('net', 'a', 'until', '[Yes]', 30),
                         ('net', 'a', 'line', 'listener'), ('net', 'a', 'until', '[1] ', 60),
                         ('net', 'a', 'line', 'X = 7.'), ('net', 'a', 'until', '[2] ', 30),
                         ('net', 'a', 'line', 'exit.'), ('net', 'a', 'until', 'Shell>> ', 30), 'quit'],
                      ['Shell>> '])
# N3: the tcpip login service, by two terminals on two nodes; a third
# with a wrong name
CASES['rlogin'] = ([
    '<wait logins at 120>', ('net', 'a', 'terminal', '--user', 'pimos'), ('net', 'a', 'until', 'Shell>> ', 60),
    ('net', 'b', 'terminal', '--node', 'icpsi248', '--user', 'nobody'), ('net', 'b', 'status', 2),
    ('net', 'b', 'terminal', '--node', 'icpsi248', '--user', 'me'), ('net', 'b', 'until', 'Shell>> ', 60),
    ('net', 'a', 'line', 'cn'), ('net', 'a', 'until', 'Number of node = ', 30), ('net', 'a', 'until', 'Shell>> ', 30),
    ('net', 'b', 'line', 'who'), ('net', 'b', 'until', 'tcpip', 30), ('net', 'b', 'until', 'Shell>> ', 30),
    ('net', 'a', 'close'), '<sleep 1>', 'who', '<wait local 60>', '<wait Shell>> 60>', 'quit'],
    ['TCPIP  LOGIN SERVICE STARTS ***', '!CANNOT MAKE', '[network: tcpip logins at icpsi108: ', 'local'])


def net_check(name, want):
    """what the clients were sent: {CLIENT: [texts, in order; '!TEXT' never]}"""
    def check(_text, err, n):
        bad = []
        for who, texts in want.items():
            got, k = NET_TEXTS.get((name, who), ''), 0
            for t in texts:
                if t.startswith('!'):
                    if t[1:] in got:
                        bad.append('%s: %r' % (who, t))
                    continue
                t = t.replace('{n}', str(n))
                i = got.find(t, k)
                if i < 0:
                    bad.append('%s: missing %r' % (who, t))
                else:
                    k = i + len(t)
        if 'Traceback' in err or 'anomaly' in err:
            bad.append('stderr: ' + err[-300:])
        return bad
    return check


NET_TEXTS = {}
GREETING = '\xff\xf9\xff\xfb\x01\xff\xfb\x03*** Welcome to PIMOS *** (Ver 3.600)\r\nlogin: '
CASE_CHECK['sockets'] = net_check('sockets', {'a': ['Abchello']})
CASE_CHECK['telnet'] = net_check('telnet', {
    # the name echoed; the passwords not (getb_noecho)
    'a': [GREETING + 'pimos\r\npassword:\r\npassword of FEP[pmpsi@0]:\r\nShell>> ',
          'cn\r\nCurrent node   = 0\r\nNumber of node = {n}\r\nShell>> ', '"work:: main" Loaded', '73712\r\n'],
    'b': ['me:  0', 'telnet', 'pimos:  0', 'telnet', 'local', 'Number of node = {n}'],
    'c': [GREETING + 'nobody\r\npassword:\r\nSorry!', '!secret', '!Shell>>'],
    'd': ['pimos:  0', '!me:  0']})
CASE_CHECK['telnetint'] = net_check('telnetint', {'a': [
    'was aborted', 'was aborted', 'cx\x08 \x08n\r\nCurrent node', '[Yes]', ' X = 7\r\n']})
CASE_CHECK['rlogin'] = net_check('rlogin', {
    'a': ['Your request is accepted.\nLogin procedure starts.\nOK. Your initial program starts.\nGood luck!\nShell>> ',
          'Current node   = 0\nNumber of node = {n}\nShell>> '],
    'b': ['me:  0', 'icpsi248  pmpsi  tcpip', 'pimos:  0', 'icpsi123  pmpsi  tcpip', 'local']})


def drive(name, n, out_dir, verbose, where=None):
    """One case, then its CASE_FOLLOW sessions."""
    home = tempfile.mkdtemp(prefix='home_%s_' % name, dir=out_dir)
    ok, line = drive1(name, n, out_dir, verbose, where, home)
    for name2, args, *case in CASE_FOLLOW.get(name, []):
        if not ok:
            break
        CASES[name2], CASE_ARGS[name2] = tuple(case), args
        try:
            ok, line2 = drive1(name2, n, out_dir, verbose, where, home)
        finally:
            del CASES[name2], CASE_ARGS[name2]
        line += '\n' + line2
    return ok, line


def drive1(name, n, out_dir, verbose, where, home):
    script, checks = CASES[name][:2]
    # a third element: the session must end by itself (<wait-exit S>)
    # with that exit status
    want_exit = CASES[name][2] if len(CASES[name]) > 2 else None
    exited = False
    out = os.path.join(out_dir, 'out_%s.txt' % name)
    err = os.path.join(out_dir, 'err_%s.txt' % name)
    with open(os.path.join(out_dir, 'script_%s.txt' % name), 'w') as f:
        f.write('\n'.join(map(str, script)) + '\n')
    if name in CASE_SETUP:
        CASE_SETUP[name](out_dir, n)
    env = dict(os.environ)
    env.update(CASE_ENV.get(name, {}))
    env.setdefault('M5_CACHE', os.path.expanduser('~/pim-checkpoints/slim.pkl'))
    env.update(CASE_ENV.get(name, {}))
    cmd = [sys.executable, '-u', os.path.join(HERE, 'demo.py'), 'none', '--shell',
           '--n', str(n), '--file', where or CASE_FILE.get(name, WHERE)] + CASE_ARGS.get(name, [])
    cmd = [home if x == '<home>' else x.replace('{out}', os.path.abspath(out_dir)) for x in cmd]
    for x in CASE_FRESH.get(name, ()):
        if os.path.exists(os.path.join(out_dir, x)):
            os.unlink(os.path.join(out_dir, x))
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=PIM, stdin=subprocess.PIPE, stdout=open(out, 'w'),
                         stderr=open(err, 'w'), start_new_session=True, text=True, env=env)
    pos = 0
    why = None
    clients = {}
    try:
        for line in script:
            if isinstance(line, tuple):
                why = net_step(line, clients, name, out_dir, out)
                if why:
                    break
                continue
            if line == '<^C>':
                os.killpg(p.pid, signal.SIGINT)
                continue
            if line == '<kill-stopped>':
                # `kill N`, N the job `status` last listed as stopped
                js = re.findall(r'(\d+) --> stopped', open(out).read())
                line = 'kill %s' % (js[-1] if js else '0')
            m = re.match(r'<wait-exit (\S+)>$', line)
            if m:
                try:
                    p.wait(timeout=float(m.group(1)))
                    exited = True
                except subprocess.TimeoutExpired:
                    why = 'the session did not end by itself within %ss' % m.group(1)
                break
            m = re.match(r'<wait-draws (\d+) (\S+)>$', line)
            if m:
                k, end = int(m.group(1)), time.time() + float(m.group(2))
                while len(meter.samples(meter.from_log(open(err).read()))[2]) < k:
                    if p.poll() is not None or time.time() > end:
                        why = 'no %d meter samples within %ss' % (k, m.group(2))
                        break
                    time.sleep(0.5)
                if why:
                    break
                continue
            m = re.match(r'<sleep (\S+)>$', line)
            if m:
                time.sleep(float(m.group(1)))
                continue
            m = re.match(r'<wait (.+) (\S+)>$', line)
            if m:
                text, limit = m.group(1), float(m.group(2))
                end = time.time() + limit
                while True:
                    got = open(out).read()
                    i = got.find(text, pos)
                    if i >= 0:
                        pos = i + len(text)
                        break
                    if p.poll() is not None or time.time() > end:
                        why = 'no %r within %gs' % (text, limit)
                        break
                    time.sleep(0.5)
                if why:
                    break
                continue
            if verbose:
                sys.stderr.write('  %s> %s\n' % (name, line))
            p.stdin.write(line + '\n')
            p.stdin.flush()
        if why is None and not exited:
            p.stdin.close()
            p.stdin = None
            try:
                p.wait(timeout=120)
            except subprocess.TimeoutExpired:
                why = 'the session did not end after quit'
    except (BrokenPipeError, OSError) as e:
        why = 'the session ended early (%s)' % e
    finally:
        for who, c in clients.items():
            NET_TEXTS[name, who] = c.text
            if not c.log.closed:
                c.close()
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
    if why is None and want_exit is not None and p.returncode != want_exit:
        why = 'exit status %s, not %s' % (p.returncode, want_exit)
    text = open(out).read()
    k = 0
    missing = []
    for j, c in enumerate(checks):
        if c.startswith('!'):
            # not between the text before and the text after
            nxt = text.find(checks[j + 1], k) if j + 1 < len(checks) else len(text)
            if text.find(c[1:], k, nxt if nxt >= 0 else len(text)) >= 0:
                missing.append(c)
            continue
        i = text.find(c, k)
        if i < 0:
            missing.append(c)
        else:
            k = i + len(c)
    if name in CASE_CHECK:
        try:
            found = CASE_CHECK[name](text, open(err).read(), n)
        except Exception as e:
            # nothing there to check: a failure of the case, not of the run
            found = ['the check stopped: %s: %s' % (type(e).__name__, e)]
        if found:
            why = (why + '; ' if why else '') + '; '.join(found)
    secs = time.time() - t0
    if why or missing:
        return False, '%s FAIL (%.0fs): %s%s' % (
            name, secs, why + '; ' if why else '',
            'missing in order: ' + ', '.join(repr(x) for x in missing) if missing else '')
    return True, '%s PASS (%.0fs, %d checks)' % (name, secs, len(checks))


def main(argv):
    n = 4
    names = []
    out_dir = None
    verbose = '-v' in argv
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--n':
            n = int(argv[i + 1]); i += 1
        elif a == '--case':
            names.append(argv[i + 1]); i += 1
        elif a == '--script':
            CASES[argv[i + 2]] = ([x for x in open(argv[i + 1]).read().split('\n') if x != '' or True][:-1], [])
            names.append(argv[i + 2]); i += 2
        elif a == '--where':
            os.environ['SHELL_CHECK_WHERE'] = argv[i + 1]; i += 1
        elif a == '--out':
            out_dir = argv[i + 1]; i += 1
        elif a == '-v':
            pass
        else:
            raise SystemExit(__doc__)
        i += 1
    names = names or list(CASES)
    if out_dir is None:
        out_dir = tempfile.mkdtemp(prefix='shell_check_')
    os.makedirs(out_dir, exist_ok=True)
    bad = 0
    for name in names:
        ok, line = drive(name, n, out_dir, verbose, os.environ.get('SHELL_CHECK_WHERE'))
        print(line, flush=True)
        bad += not ok
    print('shell_check: %d of %d cases pass (outputs in %s)' % (len(names) - bad, len(names), out_dir))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
