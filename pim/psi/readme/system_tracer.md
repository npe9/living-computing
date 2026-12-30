# The system tracer, SIMPOS's KL0 tracer (REC-S15)

Built 2026-12-27 from two sentences; rebuilt 2026-12-28 after its own paper,
Sato, Watanabe, Hori, Ueda and Chikayama, 「SIMPOSのシステム・トレーサ」 (IPSJ
29th convention, 1984), which TR-087 cites. It is in TM-078, PDF p46-47
(TM-078-23). No code of it is held.

**What the paper contradicted.** The first version drew the ESP debugger's
CALL, EXIT, REDO and FAIL boxes with step, skip, leap and fail, by INFERENCE. The paper
says the trace is of head unifications and "therefore different from DEC-10
Prolog's box model trace". That version is gone.

Files: `psi/standin/system_tracer.esp` (the program), `psi/kl0_tracer.py` (the
machine's side, labels, the drive), `psi/test_system_tracer.py` (20 tests),
`tools/injections/system_tracer.json` (20).

    python3 -I psi/kl0_tracer.py run [--png DIR]     the drive (system_tracer_*.png)

Live, the system menu's `system tracer` opens it.

## The line (PRINTED, Fig. 1)

    <5> (20) (SUCCESS) (2) test(atom, 1, {0, 0, 0})

The process number; the level; success or failure of the head unification or of
the built-in; which clause it is, or that it is a built-in; the predicate and its
arguments. The words `FAIL` and `builtin` are ours: the figure shows neither.

## What it does

| Command | Effect | Label |
|---|---|---|
| step | every head unification and every built-in, at its end | PRINTED |
| clause | every head unification | PRINTED |
| procedure | a success, or the failure of a predicate's last clause | PRINTED; that a middle clause's failure is not shown is our reading |
| spy | the predicates with a spy point; there may be several | PRINTED |
| off | no trace | PRINTED |
| spy point | set by predicate name, or taken back | PRINTED; the toggle OURS |
| registers, memory | the registers and `IBR`; a predicate's code | PRINTED that they are shown; the form OURS |
| symbol | an atom's number, or a number's atom | PRINTED |
| slots | an object's slots, or the one named | PRINTED; how the object is named OURS |
| process, go, run, stop, exit | the process to trace; on to the next trap; lines without a stop; stop at the next | OURS |

## The mechanism (OURS)

`psi/kl0.py` is not edited for it. While a process is traced the machine's class is
`Traced`, a subclass; otherwise it is `kl0.Machine` and nothing is slower.

The PSI interpreted clauses; kl0 runs the PSI-II's compiled code. So a head's end is the
first instruction that is not a get, a unify, an index or a choice point, and
the clauses are found from the code (`clause_starts`). Checked on ICOT's own
code: the clause count found in the held object equals the count found in our compile
of the same source for 1,271 of 1,278 predicates of ParaGraph and 13,176 of 13,339 of
Kappa-II (MEASURED 2026-12-28 with a scratch script; the test keeps five of them,
against the source). Where it is wrong the clause number shown is wrong.

A trap inside `suspend/2` keeps the status the process had.

## Limits

- One process at a time.
- Memory cannot be changed (the paper's tracer could), and a terminal
  interrupt does not start the tracer (the system menu does).
- A method kl0 models in Python is shown as a built-in: it has no clause here.
- On the native engine (`PSI_ENGINE=native`) no process can be traced.
