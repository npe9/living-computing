# MENDELS execute and simulation: plan (manual.j §4 (5)-(6))

Written 2026-12-02 by the pim lead. Status: E0-E4 done (2026-12-03):
the OURS relink adapter (the owner's decision), the "Shell for pimos"
window, `take "fmnet"` and example1's simulation run to a fixed budget.
The port net is done too (2026-12-04): a net that ends, through data
(4), execute (5) and (6) to `eos.` and `exit` (sections at the end).
Next: tsl [6]-[8] with an OURS .tsl (the owner's decision 2026-12-04). Sources are the
held archive `docs/nonlocal/ifs/exper-apps/pimos/mendels.tar.Z`
(paths below are inside `mendels/`).

## Why now, and why from a held example

The recorded run (tape 249, `psi/mendels_tapes/doc.json`) reached the tsl
phase with no net in it, so doit's tableau gives an empty automaton
(`WAR: TSL graph data not exist`). Separately, the EXPAND/REGISTER drives
(`mendels_drives.md`, "Editing the expanded object" and the register
section) already bring the held example1 net into the editor, register
it, and compile its KL1 with PIMOS's own compiler ("Compile Succeeded :
example1", "Relink Succeeded"). The execute phase needs only a current
object: `mendelmain.esp:476-480` phase(Class,execute) requires
`get_current_parts_name(#top_down,ObjName)` with `ObjName \== ****`.
Nothing in its code reads tsl output (INFERENCE, to confirm in E0).
All three held examples have `ports([])` (example1-3.mdl), so the data
phase (4), which sets external port formats, has nothing to set for
them. So: drive (5) and (6) from example1, then come back to tsl
[6]-[8] and data (4) with a net that has ports.

## The route, from the held code

ESP side, `mendelmain.esp:496-517` execute/4:
message 2; `flat_mendel_net`; `get_flat_data(no_tbl)`; completeness
check (`get_not_completed`, else error and Type = abnormal, messages
12/13); `ex_port_data`; message 3; `interface_data` (writes
TEMP>interface.kl1, mdl_comp.kl1:33-35); message 9; `write_link_data`;
message 7; `set_sw`; `set_blink_data(#display)`; next phase execute(ObjL).
KL1 side, `main.kl1:99-103`: the ESP device sends `execute(ObjNmL)`;
`execute_main:go/2` (execute.kl1) runs
`mdl_compiler:compile_interfacedata/2` (mdl_comp.kl1:31-39: compile
TEMP>interface.kl1, then `relink:do`), and on normal
`shell:go(at(0,0),char(25,5),"font_13")`: the manual's
"Shell for fgcs92" window. The answer is `execute_exit(ObjNmL,Result)`.
Simulation: `take "fmnet"` typed in that shell; mdl_comp.kl1:122-133
compile_fmnet/2; fmnet.kl1 (427 lines, generic runtime: fplink_data,
blink, create_input/output/method/place) runs the net, blink.esp
`to_fmnet` lights the transitions in MENDELS.

## Oracles (what each is good for)

- `example1.kl1`: the per-object code; already KNOWN-PLAINTEXT (the
  REGISTER drive writes it byte for byte).
- `interface.kl1` (21 lines, empty check_method/do_method/pool): a
  shipped stub. Whether it is also what interface_data writes for a
  port-less net is open; compare, but label the match only after E0
  reads the writer.
- `fmnet.kl1`: NOT the output of `fmnet.esp` write_kl1. The writer emits
  `:- public go/0,go/1,check_method/3,do_method/5.` and a `Prio = [...]`
  method list; the held file exports `go/0` only and reads
  `fplink_data/7`. Treat the held file as the runtime that is loaded,
  and find out in E3 which one `take "fmnet"` uses.
- Screens: the system window messages 2/3/9/7 and the shell window's
  geometry (at(0,0), char(25,5), font_13) are from held code.

## Milestones (one agent each; at most two pim agents at once)

E0. Trace, no code change. From the REGISTER checkpoint, list every PSI
device request and file the route above makes, with file:line, and
confirm execute does not need tsl output. Settle which checkpoint to
start from (register stop at `*: please return`, after compiled1).
Done: a section in this file; the open items below answered or narrowed.

E1. ESP half. Drive Top Menu `execute` with example1 current, through
messages 2/3/9/7, TEMP>interface.kl1 and the link data written, to the
ESP device's `execute([example1,...])` exchange. Pinned as a tape-only
drive (as REGISTER was). Done: tests for the files written (compared to
held files where E0 allows), the messages, the stop exchange; injections
proven discriminating.

E2. KL1 half, live. PIMOS live from the checkpoint: "Compile Succeeded :
interface", "Relink Succeeded", the shell window opened at (0,0),
`execute_exit(...,normal)` answered. Done: screen PNG pinned, tape
re-recorded, PIMOS instruction count to the stop, full suite PASS.

E3. Simulation trace. What `take "fmnet"` reads (a command file? which
directory?), which fmnet code runs, how the run history reaches the
system window, and how a run ends. example1's t1 and t2 both go s0 -> s0
and are always enabled, so its run may never end by itself; the manual
ends it with `eos.` at an external input port and `exit` in the shell,
and example1 has no port. Pick the net for E4 (example1-3 or one built
by a drive), labelled.

E4. Simulation run. Type `take "fmnet"` into the shell window (OURS
input through the held input path), watch transitions blink and the run
history, end with `exit`. Done: screens, history text, tape, suite.

Then: tsl [6]-[8] and data (4) with a net that has a port, and phase 6
step [2]'s external-port window.

## Open items and risks

- Typing into a PIMOS shell window from the scripted drive has not been
  done in MENDELS; the R8 compiler run used the shell's console.
- The library `mdllibrary.exe` differs from the held one (module order,
  example1 twice, no `tspsi579::` prefix; still-open owner question).
  Relink after interface compile must still succeed.
- Long PIMOS runs: the compile alone was ~8M instructions; keep the
  REGISTER/EXECUTE checkpoints in the scratchpad, one per agent.
- Shared files (psi/kl0.py, kl0_opcodes.tsv, esp_reader.py, census docs)
  as in agent_rules.md.

## E0: the route traced (2026-12-02)

Read from the held archive (paths inside `mendels/`) and checked on the
drive (E1). Status: done.

**Where to start.** Start from COMPILE_STOP (test_mendels_drive.COMPILE,
20 actions). That is the register stop's `*: please return` answered with
RETURN. REGISTER_STOP itself is too early: mdl_check after_KL1compiler/1
waits there, and the library entry comes after it. At COMPILE_STOP the
current object is the root `****`: reduce_graphic/0 moved up one level,
and top_down.esp:93 names the root `'****'`. phase(Class,execute)
(mendelmain.esp:476-481) needs `get_current_parts_name(#top_down,ObjName)`
(top_down.esp:695-699) with `ObjName \== ****`. So a drive must expand
example1 again before `execute`:
- a click on it in the editor, then the pop-up's expand;
- the load menu that follows, because example1 was expanded before.
  top_down.esp:211-216 set_expand_display_data/4 calls read_load_menu/3
  (:228-236), which offers expand / file / buffer.

At the root the second clause runs (:522-529): `ERR: Current is root`, and
the phase goes back to top (OBSERVED, mendels_execute_root.png).

**The ESP half, in order** (mendelmain.esp unless named):
1. The Top Menu's execute. mendel_main's check_phase/2 (:286-291) gives
   check(bind,execute,2) (:312), so chk_shori/3 (:353-363) shows
   `Change phase ?`. Yes calls set_phase(execute).
2. phase(Class,execute) :476-495 calls execute/4 :496-517:
   - message 2, `*: flat...` (system_io.esp:418);
   - flat_mdl flat_mendel_net/1 and get_flat_data(no_tbl), then
     get_obj_list/3 (:572-580): ObjL = [example1];
   - the completeness check: get_not_completed/2 (:684-696) asks
     object_lib for each object's type. example1 is `completed` (the
     register step), so the error branch (messages 12/13) is not taken;
   - ex_port_data/1 (:582-598): data_main type_all_data(port). example1 has
     no external port, so the list is [];
   - message 3, `*: creating interface-data...`;
   - interface_data/1 (interf.esp:17-28) writes TEMP>interface.kl1
     (create_file/1 :31-36: delete_path_name, then standard_output_file
     create/3);
   - message 9, `*: creating petrinet-link-data...`;
   - link_data write_link_data/2 (link_data.esp:30-171) writes TEMP>fmnet.dat
     through c_pro_sys_j tell/2;
   - message 7, `*: compiling interface-data...`;
   - set_sw/0 (:670-675, switch_data set_data1/4) and display
     set_blink_data/1 (display.esp:2057-2070);
   - Type = normal.
3. set_next_phase(execute([example1])). check(execute, execute(_), 1)
   (:329) calls set_phase, and phase(Class, execute(_)) :530 succeeds.
   exec/3 :225 gives `execute([example1])`.
4. esp_device.esp: esp_control/2 (:106-108) passes `execute(_)` on, and
   ck_exit/1 (:44) ends the device's repeat. to_string/3 answers PIMOS's io
   on device 50 with `execute([example1])`.

**PSI device requests.** None between the click and that answer. The
drive's exchanges 190-194 are the tape's empty idle ones, and the 196th
(index 195) is the answer (test_execute EXECUTE_DIVERGED). Both files go
to the PSI's own store: standard_output_file is a SIMPOS file on the PSI.
PIMOS reads them through the held pimos_file, as it read
PARTS>example1.kl1 in the compile step.

**Files written** (E1 pins them, test_mendels_drive EXECUTE_INTERFACE and
EXECUTE_FMNET):
- TEMP>interface.kl1.1, 1,019 characters. The header (interf.esp:46-56 write_header/1)
  and the empty pool clause (:211-212) are interf.esp's literals
  (HELD-SOURCE). There is one check_method/3 and one do_method/5 clause per
  flat method, `'t1(example1,0)'` and `'t2(example1,0)'`. Each calls
  `example1: check_method(t1, [IP1], Ans1)` or `do_method(t1, [IP1],
  [OP1])` (the held example1.kl1's public check_method/3 and do_method/3),
  then `fmparts: check_flag/2` or `blink_method/5` (the held fmparts.kl1's
  public list).
- TEMP>fmnet.dat.1: the five terms external_type, external, method, place,
  priority. These are exactly what the held runtime fmnet.kl1 reads
  (fplink_data/7, :25-35).

**The interface.kl1 verdict.** The held interface.kl1 is NOT what
interface_data writes, for a port-less net or any other:
- it has a copyright head;
- it has `:- module interface.` where the writer pads with spaces
  (`:- module         interface.`);
- it has three-line clauses where write_check_method/4's empty case writes
  `check_method(_,_,_) :- true| true.`;
- example1 has methods, so TBL is not empty anyway.

It is a shipped stub, so that `interface` exists before the first execute
(INFERENCE). It is never an oracle for the writer. The flat names are
quoted because standard_io_buffer putt/3 quotes them; that is INFERENCE,
and E2's compile settles it.

**tsl output.** Execute does not need it. flat_mdl.esp, interf.esp,
link_data.esp and switch.esp read no tsl file and call no tsl_input,
tableau or tab_to_main. The drive runs no tsl phase, and the execute phase
writes no tsl file. The tsl data that expand reads (top_down.esp:176-177,
get_tsl_data/put_items) is expand's, not execute's.

**The KL1 half** (read only; E2):
- main.kl1:97-103 call_KL1/2 takes `execute(ObjNmL)`.
- execute.kl1 go/2 runs mdl_compiler:compile_interfacedata/2
  (mdl_comp.kl1:31-39):
  - esp_utility file_name("temp","interface.kl1");
  - compile/3;
  - relink/4 (:162-166): relink:do of `[fmnet,common,interface|ObjNmL]`;
    fmnet is fmnet.kl1 and common is net_common.kl1;
  - wt_message/1 (:174-185) deletes TEMP>compiler.msg and writes it again.
- On normal it runs `shell:go(at(0,0),char(25,5),"font_13")`.
- end_pipe/3 answers `execute_exit([example1],Result)`.
- mendelmain.esp:531-546 phase(execute_exit) shows compiler.msg
  (after_KL1compiler/1), then message 11 or 12, then 13 `please return`.

**Gaps found, and what was done about them:**
- espc's reader (asm/simpos_census/esplex.py) split mendelmain.esp:480's
  `****` into four infix `*` and dropped the whole phase(Class,execute)
  clause (test_mendels's "17 dropped"). Execute then said `ERR: Current is
  root` inside example1 too. esplex now keeps a symbol run whole when
  splitting it would put an infix-only operator after the first part.
  - The rule is OURS (DEC-10 Prolog reads a symbol-character run as one
    atom). The held evidence is the next item.
  - KNOWN-PLAINTEXT: utter's fts##basic pp/2 (`write(---->)`,
    source/FTS/BASIC.esp:545-554) now compiles to its held template
    (psi/test_librarian.py PLAIN utter 874 -> 875 locals).
  - The census lists 14 fewer dropped items (485 -> 471: cbcdss,
    mendels, kappa2, kwic_esp, utter) and 2 fewer refused.
- standard_io_buffer putt/3 (interf.esp:377-381 atom_string/4) was missing.
  It is now a model: putt/4 without VarsOut (INFERENCE).
- The phase/2 watch in mendels.py (OURS) refused at the root. The failing
  `\==` had choice points above phase's entry barrier, left by the sends
  in its body, so the failure stayed inside the call. The watch now fires
  only when no choice point is left above B0.

**Refused predicates on later routes** (not reached by example1's execute;
for E3/E4):
- switch_data get_sw_data/4 and its chain (blink.esp's `to_fmnet` side);
- flat_mdl head_name_modify/3 (vector_tail/3; nets with sub-objects).

## E1: the EXECUTE drive (2026-12-02)

Status: done (tape-only). test_mendels_drive.EXECUTE is COMPILE plus
these actions, 25 in all, every one OURS input:
1. the graphic click on example1 at (700, 400);
2. pop-up row 3, expand;
3. load menu `file`;
4. the Top Menu's execute;
5. `Change phase ?` Yes.

The stop is `waits: no process is ready`. The only unanswered packet is
device 50's `execute([example1])`. Tests: test_execute (EXECUTE_ROOT, the
four steps, the stop, the two files, the held anchors) and test_mendels
test_io_buffer_putt3. Injections: tools/injections/mendels_execute.json.

Screens (docs/simpos/screens/):
- mendels_execute_root.png: `ERR: Current is root`, execute from
  COMPILE_STOP;
- mendels_execute_expanded.png: example1 expanded again;
- mendels_execute_click.png: `Change phase ?` after the execute click;
- mendels_execute_stop.png: the system window's `*: flat...`, `*: creating
  interface-data...`, `*: creating petrinet-link-data...` and `*:
  compiling interface-data...`, with the Top Menu's execute inverted, at
  the stop.

## E2: PIMOS live (2026-12-02): stopped at an owner decision

PIMOS was run live from a PROMPT.pkl built in the agent's own scratchpad
(longrun_ipl.py `--reference --save` and then `--save-prompt`, 40 minutes
in all). It re-records psi/mendels_tapes/doc.json byte for byte
(mendels_retape.py, 251 exchanges). The PSI ran the EXECUTE drive
(`mendels.py live --actions`).

The recording is pinned as a second tape, psi/mendels_tapes/execute.json
(mendels_drive.EXECUTE_TAPE). doc.json keeps the tsl route and its tableau
answers. execute.json has 235 exchanges; its first 195 are doc.json's.
PIMOS ran 11,442,855 instructions. test_mendels_drive test_execute_live
pins it.

OBSERVED:
- mdl_compiler compile_interfacedata/2 compiled the written
  TEMP>interface.kl1. TEMP>compiler.msg shows "Compile Succeeded :
  interface", `"mendel:: interface" Updated` and "Compilation(s)
  Succeeded". So PIMOS's compiler accepts the quoted flat names.
- relink/4 (mdl_comp.kl1:162-165, relink:do/4) relinked, and the shell shows "Relink Succeeded".
- This PIMOS's relink:do answers `normal([mendel:: fmnet, mendel::
  example1, mendel:: interface, mendel:: common])` (OBSERVED). The held
  PIMOS 4.0 source agrees (pimos.tar.Z): relink_modules/10 ends with
  `flush(MESG0,MESG,Status)` to the module table
  (src/library/utility/relink.kl1:559), and loader/modtbl.kl1:274-277
  check_flush answers `Status = normal(Loaded)`. That is the same path
  load:do/4 takes. The V3.0 manual
  prints the atom `normal` (pimosman Eman/e-proginfo.tex:476-477, PRINTED;
  :479-481 the same for relink:do/5). This is the load:do/4 mismatch
  again (psi/mendels.py LOAD_ADAPTER).
- execute.kl1 go/2 (:10-15) tests `Result = normal` and `Result = abnormal` only.
  PIMOS reports "Reduction failure occurred !! ...
  mendel::execute_main:$go/2_0(normal([...]))" and "Job 4 was aborted".
  shell:go never runs, so no "Shell for fgcs92" window opens.
- main.kl1's end_pipe/3 still answers `execute_exit([example1],
  normal([...]))`. mendel_main phase(execute_exit(ObjL,R))
  (mendelmain.esp:531-546) shows compiler.msg in the system window
  (after_KL1compiler/1). It then has no clause for R `normal([...])`,
  and mendels.py's phase/2 watch stops the run there.
  Screen: docs/simpos/screens/mendels_execute_relink.png.

**The owner's decision** (taken 2026-12-03: option (a), one OURS KL1
adapter in mdl_comp.kl1 relink/4; see "E2 finished" below). The bare
`normal` that execute.kl1 needs has to come from somewhere. The PSI-side
adapter used for loaded_library cannot reach it: the failing test is in
KL1, on PIMOS. Options:
- (a) An OURS KL1 shim that reduces relink:do's normal(_) to `normal`, for
  example a labelled patched mdl_comp.kl1 relink/4 or execute.kl1 go/2
  compiled into the mendel package in place of the held one. The held
  source is unchanged on disk.
- (b) Make this PIMOS's relink:do answer the V3.0 atom. That changes PIMOS
  for every caller.
- (c) Stop E2 here as a documented version mismatch.

With (a), the shell window would follow, and execute_exit(..., normal)
would reach mendelmain.esp:531-546 (message 11 and `please return`).

Scope of the decision (HELD-SOURCE):
- relink/4's Result has three consumers, and each tests the bare atom:
  - execute.kl1 go/2 (:13-15);
  - mdl_comp.kl1 compile_fmnet/2 (:124-140, `LinkResult = normal`),
    called from comp.kl1:69 in the simulation phase;
  - the ESP half's phase(execute_exit(ObjL,R)) (mendelmain.esp:531-546,
    `R == normal` / `R == abnormal`), which receives R through main.kl1
    call_KL1/2 (:96-102) unreduced.
- One shim at mdl_comp.kl1 relink/4 (:162-165) would serve all three.
  One at go/2 would leave compile_fmnet and the ESP clause failing.
- Precedent, and its limit: compile:compile's Status is already tested
  against the bare atom (mdl_comp.kl1:21, compile_objectcode). The
  compile1 route works live, so this PIMOS's compiler answers the atom.
  main.kl1:108-118 reduces a `normal(SaveObjNmL)`, but that is MENDELS's
  own result (mdl_comp.kl1:90), not PIMOS's. No held MENDELS code reduces
  a PIMOS normal(_) to the atom.

Re-recording execute.json (`pim-mendels-retape` covers doc.json only):
`python3 -I psi/mendels.py live PROMPT.pkl --actions A.json --record
psi/mendels_tapes/execute.json`. A.json holds the actions as a JSON list,
which is test_mendels_drive.EXECUTE, also kept as the tape's `actions`.
Then check test_mendels_drive test_execute_live.

Injections, OBSERVED (tools/injections/mendels_execute.json, with test_execute
and test_execute_live):

| injection | failed |
|---|---|
| execute_tape_ignored (run() plays doc.json) | test_execute_live |
| relink_answer_reduced (the tape's "Relink Succeeded" edited) | test_execute_live |

The whole spec was re-run with test_execute_live added, 7/7 caught as
recorded. symbol_run_split_as_before and putt3_missing also fail
test_execute_live, because the live drive goes through the same 25
actions. The six older mendels specs were re-run against test_execute and
test_execute_live alone. The same 34 injections fail both, and both were
added to their expect sets. Those specs' other members were not
re-observed in this step: a full re-run of the mendels injection tables
is still owed.

## E2 finished, E3, E4: the shell, `take "fmnet"`, the run (2026-12-03)

Status: done as far as example1 goes. Tape psi/mendels_tapes/execute.json
(re-recorded once, 324 exchanges, route `execute`, PIMOS budget
20,000,000 instructions kept in the tape); tests test_mendels_drive
test_execute_live, test_simulation, test_execute_route; injections
tools/injections/mendels_sim.json.

**The execute route** (mendels.row_for('execute'); the doc route and
doc.json are unchanged):
- THE ADAPTER (OURS; the owner's decision 2026-12-03). The held
  mendels/mdl_comp.kl1 with one hunk of relink/4 (:162-166) replaced:
  `relink:do(RLinkL,STDO,STDM,Result0), relink_result(Result0,Result)`,
  and relink_result/2 appended (normal(_) -> normal, normal -> normal,
  abnormal -> abnormal), labelled in the file with both citations: PIMOS
  4.0 relink.kl1:559 flush(MESG0,MESG,Status) -> loader/modtbl.kl1:274-277
  check_flush `Status = normal(Loaded)` (HELD-SOURCE), against the V3.0
  manual's atom (pimosman Eman/e-proginfo.tex:476-477, PRINTED). It is
  served as >sys>user>MENDEL>KL1>mdl_comp.kl1 and compiled by one typed
  line after mendel.exe's load, `compile(["mdl_comp.kl1"]) .` (OURS);
  shell.com1:39's own relink then names mdl_compiler. PIMOS shows "Compile
  Succeeded : mdl_compiler", `"mendel:: mdl_compiler" Updated`, then
  "Relink Succeeded". The compile costs 6,262,080 PIMOS instructions
  (typed lines at 5,367,206 and 11,629,286). PIMOS is unchanged.
- shell.com2 served as the KL1 directory's shell.com (install.e "Copied
  Files": `shell.com2.1 ( shell.com.1 )`; HELD, 0 bytes). The shell that
  execute.kl1:14 opens takes home("shell.com") at its start (PIMOS
  shell.kl1:283-284); task:home is the KL1 directory (shell.com1:23).
- PIMOS's windows on the PSI (mendels.bridged_codes: 104 bridged, as in
  fep_bridge's window M4), so the shell is drawn by the held pimfep
  window classes and read from the PSI's keyboard.

**E2 (OBSERVED).** relink:do's normal([...]) becomes `normal`, so
execute.kl1 go/2 runs shell:go(at(0,0),char(25,5),"font_13"). The
window " Shell for pimos" opens at the top left with `Shell>>`
(shell.kl1:225-230 getTitle1: " Shell for " and task:user, here pimos;
the manual's fgcs92, manual.j:285, was its writers' user, and :294
writes "Shell for xxx"). main.kl1 answers execute_exit([example1],normal),
and mendelmain.esp:531-546 shows compiler.msg, "*: compile succeeded."
(message 11) and "*: please return" (13), then waits in scroll_read.
Screen: mendels_sim_shell.png. PIMOS 17,910,389 instructions to that
idle moment (11,442,855 to the old stop; the adapter compile is most of
the difference).

**E3, the trace (HELD-SOURCE unless labelled).**
- What `take "fmnet"` reads. PIMOS shell.kl1 cmdSlct4(take(F)) and
  makeDevReq/makeDev: the file `fmnet` in the task directory, then
  `fmnet.com` (OBSERVED on the bridge: two 201s, on
  >sys>user>MENDEL>KL1>fmnet and >...>fmnet.com). No such file is held:
  not in mendels/ or metis/, and no held writer makes one (the writers
  name TEMP>fmnet.dat, fmnet.tsl, fmnet.kl1: link_data.esp:35,
  fmnet_data.esp:60, fmnet.esp:23; fmnet.esp's fmnet_kl1 class has no
  caller). Without it PIMOS answers ` Unable to open take-file "fmnet" .`
  (OBSERVED, a scratch run). The take file is therefore OURS
  (INFERENCE): >sys>user>MENDEL>KL1>fmnet.com holding `fmnet .`, i.e.
  fmnet.kl1's only public goal go/0, named as shell.com1:42 names
  mendel's (`mendel .`), and labelled in its own comment line.
- Which fmnet code runs: the held fmnet.kl1 (module fmnet in mendel.exe,
  relinked with common and interface by relink/4). fmnet.esp's writer is
  not used. go/0 reads TEMP>fmnet.dat (fplink_data/7; OBSERVED as the
  third 201), starts fmparts's ESP device (blink_device/2, `$blink-start`),
  and creates the places and methods (net_common.kl1 place/6, method/4).
  Each firing calls interface:do_method, hence fmparts:blink_method/5
  (fmparts.kl1), which sends fire(Name,on,End) to blink/2.
- How the history reaches the system window: the PSI's mendel##fmparts
  (fmparts.esp). `$blink-start` writes message 5 "*: firing methods"
  (system_io.esp:421). Each on(Name) writes message2 1, ` : fire( Name )`
  (:448), and with blink_mode `quick` (:13; set_blink_mode/2 has no
  caller) blink_graphic/3 turns the method on and off within the one io
  (switch_data get_sw_data/4, display_com change_color_method/4 then
  cancel_change_method/4, dis_com.esp:297-327 and 477-498). fmnet's
  monitor window (common:monitor_window/1) is commented out in the held
  net_common.kl1:21-32, so the Mt_S fire strings go nowhere.
- How a run ends: an output port's stream ends (exit_fmnet/2 with
  EndL, fmnet.kl1:388-408) and fmparts's io(1) shows an `exit?` menu
  (fmparts.esp:148-157); a method ends when its input streams are empty
  (net_common.kl1 method_main(terminate,...) :300-303). A net with no
  port (example1-3 all have ports([])) never closes a stream: example1's
  t1 and t2 (both s0 -> s0, check_method yes for [1]) fire in turn for
  ever. The manual's ending (:294, `eos.` at a window input port, then
  `exit` in the shell) needs an input port of type window, i.e. a net
  with ports and the data phase (4).
- The net: example1 (held, registered and compiled by the drive), the
  only one the execute drive reaches; the run is bounded by PIMOS's
  instruction budget (OURS, 20,000,000), and `exit` is not typed (the
  shell runs fmnet:go in the foreground and is not reading).
- One espc gap on the way: switch.esp:264-266 chkLink/2's second clause
  `C = Class!flg` (Class not in its head) refused as an unbound input,
  and with it get_sw_data/4 (the first firing stopped, "no method:
  get_sw_data/4"). espc never_bound_slot_object now puts such an object
  as a new variable before blt 27 (INFERENCE; kl0 refuses loudly if it
  runs, 'unbound receiver'; example1 never runs it: switchObj/4 takes its
  [] clause). MENDELS refused 8 -> 2; census total 10,518 -> 10,511 (sum's
  src/textname.v32:17, the same slip, 204 -> 203).

**E4 (OBSERVED).** SIM = EXECUTE + `take "fmnet"` typed (OURS input,
through the held path: the coordinator's keys to the selected window,
the shell, selected since it opened; MENDELS's `please return` is left
waiting, OURS order, the manual names nothing there). The shell echoes
the line, and the system window shows "*: firing methods", then
` : fire( 't2(example1,0)' )`, ` : fire( 't1(example1,0)' )`, ... in
turn: 36 firings by the budget (20,000,001 instructions; the PSI's
answer `quick` to the 36th is its last packet, which PIMOS, out of
budget, never takes). The blink watch (mendels.
watch_blinks, OURS: the frame at each cancel_change_method/4 entry) shows
the lit transition drawn hollow (color 5) while the other stays filled.

Screens (docs/simpos/screens/):
- mendels_sim_shell.png: " Shell for pimos" at (0,0), "*: compile
  succeeded.", "*: please return";
- mendels_sim_fire_t2.png: the first firing, t2 lit, "*: firing methods"
  and ` : fire( 't2(example1,0)' )`;
- mendels_sim_fire_t1.png: the second, t1 lit;
- mendels_sim_run.png: at the budget, the history's last twelve lines.
- (mendels_execute_relink.png, the pre-adapter stop of 2026-12-02, is no
  longer reproduced by any tape; kept as history, unpinned.)

Re-recording execute.json: `python3 -I psi/mendels.py live PROMPT.pkl
--route execute --actions A.json --budget 20000000 --record
psi/mendels_tapes/execute.json` (A.json: the tape's `actions`, which is
test_mendels_drive.SIM), then test_mendels_drive test_execute_live and
test_simulation. About 3 minutes.

Next: a net that ends, as the manual's (6) [4] does it: an input port
of type window (data phase (4), then the external-port window of (6)
[2]), `eos.` typed there and `exit` in the shell. That needs a drive
that builds a net with a port (NET/EXTERN drives reach the editor's
port), registers and compiles it, sets its data, and executes it.

Injections, OBSERVED 2026-12-03 (tools/injections/mendels_sim.json, with
test_mendels_drive test_execute_live, test_simulation, test_execute_route,
test_espc MendelsSlotNeverBound and the package pins; 9 of 9 caught):

| injection | failed |
|---|---|
| adapter_hunk_not_applied (relink/4 as held, relink_result/2 appended) | test_execute_live, test_execute_route, test_simulation |
| relink_result_normal1_dropped | test_execute_live, test_execute_route, test_simulation |
| adapter_line_not_typed | test_execute_route |
| windows_not_bridged (104 not the PSI's) | test_execute_route |
| shell_com_not_served | test_execute_live, test_execute_route, test_simulation |
| take_file_other_goal (`fmnet:go .`) | test_execute_route, test_simulation |
| blink_watch_at_the_on (the frame at change_color_method/4) | test_simulation |
| slot_never_bound_rule_off | test_compiles, test_loud, test_mendels_anchor, test_mendels_expand_mdl, test_package, test_simulation |
| slot_never_bound_object_atom (the object put as []) | test_compiles, test_loud |

The typed adapter line and the bridged 104 act on PIMOS only, so a
replay (which plays PIMOS from the tape) cannot see them; test_execute_route
checks the route's setup directly, and a re-record would show them.

**The deferred re-run of every MENDELS injection table** (2026-12-03, on
cae51b8e, `tools/inject_run.py` over all 21 tools/injections/mendels_*.json,
163 injections). 13 tables ran as documented. In 7 tables (drives,
edit_expanded, marker, next_gaps, operator_pool, output_file,
recommended), 42 injections are now caught by MORE tests than documented,
mostly drive tests added after those tables were written (test_compile,
test_doit, test_ok, test_special_reduce, test_tsl, test_register_yes, and
this step's test_simulation). Their `expect` sets now hold the OBSERVED
sets; nothing else in the specs changed. Three injections caught FEWER
tests than documented. They are left as documented, and they behave the
same on the parent commit b7d8e862 (re-run 2026-12-03), so this step did
not cause them:
- mendels_drives dollar_not_in_atoms (esp_reader atoms without `$`): NOT
  caught (documented test_extern, test_in, test_seeds);
- mendels_marker gett_refuses_again: test_in no longer fails (test_gett_pool
  does);
- mendels_register_yes write_mode_trailed: test_register_yes no longer
  fails (test_write_mode_keeps_cells still does).
All three are open; the first is an injection that no test catches now.
After the merge with master 05516519 (T5's immediates above 255 rewrote
espc's immediate test), mendels_edit_expanded's negative_operand_refused
plants the same bug on the new code (a negative immediate refused); it
fails the same 7 tests as before (re-run 2026-12-03).

## The port net: a net that ends (2026-12-04)

Status: done. This runs MENDELS's manual.j §4 (4)-(6) to the end with a
net that has an external input port.
- Tape: psi/mendels_tapes/port.json, 308 exchanges, route `execute`,
  recorded with a budget of 100,000,000 that it does not reach. The net
  ends: test_port_live pins the packets that show it (`$blink-end`, then
  70 and 60 on the port window, then 70 and 60 on the shell after
  `exit`). After them every PIMOS goal waits, at 18,037,463
  instructions. The stop string `would suspend: no process is ready`
  does not show the end by itself, because doc.json has it mid-session
  too.
- Tests: test_mendels_drive test_port_steps, test_port_live and
  test_port_replay.
- Injections: tools/injections/mendels_port.json.

The owner's TSL-edges decision (2026-12-04: an OURS .tsl, the next
milestone) was not needed here, because this net does not go through
the tsl phase.

**The net (OURS: manual.j names none of it).**
- An external input port `in!` (§5 :329-331: create, extern_port, and a
  name ending in `!` for an input port).
- A method `m1` (:354-356).
- The link in! -> m1 (:381-383).

The net has no state, so m1's only input is the port's stream, and the
net ends when that stream ends. It is registered as `pnet` with the
title `Port Net` (§4 (2) :242-245). test_port_steps pins what register
writes:
- PARTS>pnet.mdl: `object pnet([],[in],[])` and
  `method(m1,[],[],[],[],[in(A)],[],nor)`;
- PARTS>pnet.kl1: `check_method(m1,[A],B)`;
- TEMP>fmnet.dat: `external_type([stdio],[])`,
  `external([('in(pnet,0)',[I1],0)],[])` and `place([])`.

**The drive** is test_mendels_drive.PORT, 33 actions, starting from the
create menu:

| manual.j | step | actions |
|---|---|---|
| :329-331, :354-356, :381-383 | the port, the method, the link | PORT_NET (10) |
| :223, :242-245 | BIND exit; bind, utility, reduce, register yes, name, title, RETURN | PORT_REGISTER (+8) |
| :273-277 (4) [1]-[4] | pnet expanded again (pop-up expand, load menu `file`); data, then Yes at `Change phase ?`; `in!` in the EXTERN window; `window`; the EXTERN title's exit | PORT_DATA (+8) |
| :284 (5) | execute (from the data phase it asks no `Change phase ?`) | PORT_EXECUTE (+1) |
| :291 (6) [1] | `take "fmnet"` in " Shell for pimos" | +1 |
| :292 [2] | the port's window 'in(pnet,0)' opens at the top left | (PIMOS) |
| :293 [3] | a click in that window (OURS), then `a.` (OURS): " : fire( 'm1(pnet,0)' )" | +2 |
| :294 [4] | `eos.`; a click on the shell (OURS), then `exit` | +3 |

The data phase is pinned by its frame (mendels_port_data.png: the
EXTERN window shows `in!  window`, and MENDELS waits in phase_window).
Neither that frame nor TEMP>fmnet.dat can show the `window` pick itself:
extern.esp set_stdio/1 (:298-308) gives every external port that has no
format the format stdio and shows it as `window`. A data phase of only
Yes then exit gives the same frame (OBSERVED). Picking `file` instead
(popup row 1) shows that the pick does reach extern.esp: MENDELS then
asks for a file name (e_i_w_controler waits in system_io, OBSERVED;
not taken further). A first
version of the drive skipped the data phase without noticing: its `data`
pick opened `Change phase ?`, and the next click only closed that menu.
The injection table showed this, since moving the EXTERN click row
changed nothing. The tape was the same (308 exchanges), because the data
phase is PSI-side only.

**New on the PSI side** (commit e6f03bdf). Every model and stand-in is
labelled INFERENCE, with an OURS body. No pimm.py change was needed.
- standard_io_buffer putb/3 and gett/4 (used by med_buff.esp
  put_head_meth/2, which writes a method's head when a link is made).
- symbolizer get_variable_string/5 now names a fresh variable.
- standard_input_file gett/4 keeps the variable names. Without this,
  obj_code.esp wrote `check_method(m1,[A],A)`, with both variables
  named A.
- get_atom_string/3 fails on a string (extern.esp read_tmp/3).
- as_menu change_item/3 (extern.esp data_add_item/2).
- with_shared_window resign_window/1 (fmparts.esp:72-77, at
  `$blink-end`).
- The drive's new action kinds: extern, externtitle and click.

**How the run ends, from the tape.** Within an exchange, the PSI's
answers come first and PIMOS's packets answer them. Exchange 306 shows
this: the shell's abort and close answer `exit`.
- Exchange 295: `a.` is read, `>>` is shown again, and fmparts gets
  `on('m1(pnet,0)')`.
- Exchange 298: `eos.` is read and fmnet.kl1 ck_read_window/3
  (:278-281) ends the stream. m1 terminates (net_common.kl1
  ck_exist_tokens2/4 :380-385: "the run ends when the input stream is
  empty"), and fmparts gets `$blink-end`.
- Exchange 299: the port window is aborted and closed (70, 60).
- Exchange 300: `Shell>> ` is shown again.
- Exchange 306: `exit` is read. shell.kl1 cmdSlct4(exit) (:572) goes
  through cmdSlctExit (:627) to exit_immediately (:555-558), which
  closes the shell's standard I/O (70, 60 on its window). No prompt
  follows, and every PIMOS goal then waits.

**Screens** (docs/simpos/screens/):
- mendels_port_net.png: the net drawn;
- mendels_port_data.png: the EXTERN window, showing `in!  window`;
- mendels_port_window.png: the port window, showing `>>`;
- mendels_port_run.png: `>>a.`, after m1 fired;
- mendels_port_fire.png: the blink frame of `on('m1(pnet,0)')`;
- mendels_port_end.png: the end.

**Tapes.** doc.json (251 exchanges) and execute.json (324) were
re-recorded live on this tree and are byte-identical. port.json was
re-recorded too and is also byte-identical.

**Open:**
- A click on the full-screen MENDELS base while the shell window is on
  top raises the base, and the coordinator then saves the whole screen
  (1280 x 944, 75,520 words > the 65,536-word save memory). This fails
  loudly: `simpos: bitmap_display save/7: winfb status 4`. A drive with
  an extra click after execute reached it. It is the same gap as the
  tutorial's whole-rectangle saves (psi/readme/pmacs_program.md "Fig. 6-3
  as printed"), and the hidden-part pane is the way out there. That
  change is not made here.
- Both PIMOS windows (the port's and the shell's) stay in the PSI
  coordinator's window list and on the screen after PIMOS aborts and
  closes them (70, 60). OBSERVED from the coordinator's `windows` after
  the drive, and after `eos.`. The port window disappears from view only
  because the click on the shell raises the shell over it. The held
  pimfep classes do not erase a window on close: read from their cells
  2026-12-10 (psi/readme/mendels_drives.md "MENDELS's last two items").
  Whether SIMPOS erased it is an owner question there.
- MENDELS itself stays at `please return` (system_io). The manual names
  no step after `exit` (:294), so the drive stops there.
- The clicks that move the keyboard between the port window and the
  shell are OURS: the manual says only "input". Their places are the
  windows' OBSERVED positions.

**Injections** (tools/injections/mendels_port.json, run with
tools/inject_run.py), OBSERVED:

| injection | failed (OBSERVED) |
|---|---|
| putb3_newline_added (putb/3 appends a newline) | test_io_buffer_putb_gett4 |
| putb3_length_ignored (the whole string, not its first Len) | test_io_buffer_putb_gett4 |
| buffer_gett4_vars_in_dropped (VarsOut without VarsIn) | test_io_buffer_putb_gett4 |
| file_gett4_names_not_kept (kl0 input_gett4 without var_names) | test_port_replay, test_port_steps |
| fresh_variable_name_refused (get_variable_string/5) | test_port_replay, test_port_steps |
| get_atom_string_string_refused | test_port_replay, test_port_steps |
| change_item_not_stored (as_menu change_item/3 redraws only) | test_port_steps |
| resign_window_missing (with_shared_window) | test_port_replay |
| extern_title_exit_is_attribute (the drive's EXTERN exit on `attribute`) | test_port_replay, test_port_steps |

The three putb/gett4 buffer injections change nothing the drive pins
(the buffer's text is not drawn or written on this path; not traced
further), so only the unit test catches them.
test_port_live reads only the tape, so no PSI injection can reach it.
| click_kind_ignores_place (the drive's `click` lands at (640, 500)) | test_port_replay, test_port_steps |

One injection from the first table was dropped: extern_row_moved (the
EXTERN click row moved to y 64, then y 200) is NOT caught. A click at
(60, 200) opens no format menu (OBSERVED), but the port still ends up
`window` by set_stdio/1's default (see above), so nothing the drive
pins changes. On the drive that skipped the data phase,
get_atom_string_string_refused and change_item_not_stored were NOT
caught either, and that is how the skipped phase was found.
