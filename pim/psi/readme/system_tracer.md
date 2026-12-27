# The system tracer, SIMPOS's KL0 tracer (REC-S15)

Built 2026-12-27. No code, screen or manual of it is held, so it is a
reconstruction from two sentences; the commands are the ESP debugger's by
INFERENCE.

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

Sato et al. 1984, which TR-087 cites for it, is not held. All held archives were
searched by content (2026-12-27): the other tracers are PIMOS's, KLIC's, PDSS's
and CIL's.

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
