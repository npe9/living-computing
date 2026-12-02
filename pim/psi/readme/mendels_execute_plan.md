# MENDELS execute and simulation: plan (manual.j §4 (5)-(6))

Written 2026-12-02 by the pim lead. Status: not started. Sources are the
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
