# The system tracer, SIMPOS's KL0 tracer (REC-S15)

Built 2026-12-27. No code or screen of it is held. It was built from two
sentences, with the ESP debugger's commands by INFERENCE; its paper, TM-078
p.46-47 (1984), was found on 2026-12-29 and prints its modes and trace line,
which the stand-in does not yet follow (Sources, below).

Files: `psi/standin/system_tracer.esp` (the program), `psi/kl0_tracer.py` (the
machine's side, labels, the drive), `psi/test_system_tracer.py` (13 tests),
`tools/injections/system_tracer.json` (16).

    python3 -I psi/kl0_tracer.py run [--png DIR]     the drive (system_tracer_*.png)

Live, the system menu's `system tracer` opens it.

## Sources

| Source | What it gives | Grade |
|---|---|---|
| TR-087 PDF p11 §5.4 | "a program also written in ESP. It runs as a separate process and traces the execution of other processes in the mnemonic form"; for "tracing KL0 level execution" where the runtime support "can only trace ESP-level execution" | PROSE |
| ESP manual, `overview-e.tex` 1168-1169 | "Tool that debugs programs written in ESP at the KL0 machine instruction execution level" | PROSE |
| TR-087 PDF p10, TR-057 p8 | the procedure box model; "interactive control (skip, redo, etc.)" | PROSE |
| TM-181 PDF p4 | the debugger's line, `(17)1 CALL> :test($my_window)` | SCREENSHOT |
| CAL debugger 2.12, `kernel.esp` 1249-1309, `cm.esp` 715-770 | the PSI's trace exception: a switch with no_trace 0, skip 1, step 3, leap 6 | HELD (a copy of SIMPOS's debugger) |

Sato et al. 1984, which TR-087 cites for it, IS held: it is TM-078 PDF p.46-47
(folio TM-078-23), 「SIMPOSのシステム・トレーサ」, Sato, Watanabe, Hori, Ueda,
Chikayama, IPSJ 29th national convention, 1984 (found by the deep sweep,
docs/deep_sweep_2026-12-29.md row 4; read on the page image 2026-12-29). The
2026-12-27 content search had covered the archives, not the TR/TM scans.

### What TM-078 p.46-47 prints (PRINTED, 1984, PSI-I)

| Point | As printed |
|---|---|
| traps | two firmware traps: the KL0 step trap, at the end of each user predicate's head unification and at each built-in's end; the KL0 clause trap, at the end of a named clause's head unification |
| modes (five, set per process) | **step**: at a user predicate's head-unification end and a built-in's end; **clause**: at a user predicate's head-unification end only; **procedure**: at a unification's success other than the last clause's, and at the last clause's unification end; **spy**: at spy points only, set per predicate; **off** |
| a trace line (図-1), on the console | `<5> (20) (SUCCESS) (2) test(atom, 1, {0, 0, 0})`: the process number, the level, success or failure, the clause's number or "built-in", the predicate's name and its arguments' values |
| the process | the tracer is a separate process, the trap handler for both traps; loaded and initialised by IPL, it waits for the traced process's traps (図-2) |
| the arguments | read from the traced process's stacks, from the firmware's IBR (code address), CLBR and CGBR (local and global stack bases) at the trap |
| symbols | the symbolizer keeps the atom name / number table and converts integers and other data between external and internal form |
| other functions | spy (several predicates at once); show memory and some registers, change memory (an address may be a predicate's name); an atom's number from its name and back; an object's slots (all, or one by name); started by a terminal interrupt at any time |

**Against the stand-in.** The stand-in's words (step, skip, leap, fail, the
four ports CALL/EXIT/REDO/FAIL, the `(17)1 CALL>` line) are the ESP debugger's
(the rows above, TM-181, the held CAL debugger) by INFERENCE, and they differ
from the printed tracer: its points are head-unification ends, not procedure
boxes; its modes are step/clause/procedure/spy/off; its line is the form
above. The rebuild to the printed modes and line is not done: it needs a trap
at each clause's head-unification end, which kl0's Traced class does not
watch (it sees calls, returns and failures), and the clause number of each
predicate entry; listed in docs/deep_sweep_followup_2026-12-29.md.

## What it does

| Command | Effect |
|---|---|
| process | the processes, one to be traced; not the coordinator (it hands out all input) nor the tracer |
| step | on to the next port, or the next instruction |
| skip | on to the EXIT or FAIL of the goal just called |
| leap | on to a spied predicate |
| fail | the goal just called fails |
| registers | the argument registers, the environment, the heights of the stacks |
| instructions / ports | every KL0 instruction before it runs, or only CALL, EXIT, REDO, FAIL |
| spy | a predicate's spy point set, or taken back; its lines are marked `+` |
| no trace, exit | the process runs on |

An instruction's line is the class, the cell, the mnemonic of
`psi/kl0_opcodes.tsv` and the operands:

    simpos##tracer_demo @1f  call_local passed/1

## The mechanism (OURS)

`psi/kl0.py` is not edited. While a process is traced the machine's class is a
subclass (`Traced`) that watches calls, returns and failures; otherwise it is
`kl0.Machine` and nothing is slower. A stopped process has the status `traced`,
and the tracer is woken by a word in its menu's input. On the PSI the firmware
raised a trace exception.

A parent's EXIT follows its last callee's: a last call gives its caller's
continuation on, so one return leaves both boxes. A combined method's primaries
and demons are boxes inside the send's.

The oracle for the ports is a small Prolog interpreter in the test, printing its
own four ports for the same program.

## Limits

- One process at a time.
- The clause ports (unify, next, pick, miss) are not shown.
- Built-ins are instructions, not boxes.
- `retry` is not offered.
- The ESP debugger's own trace takes the same calls; run one at a time.
- On the native engine (`PSI_ENGINE=native`, `ref/psinative/simpos.sh`) no process
  can be traced: the engine runs the cells itself. `tools/simpos.sh` runs `kl0.py`.
