# colodex (IFS No.66): co-LODEX, cooperative logic design, on PIMOS and SIMPOS together

colodex (`exper-apps/pimos/colodex.tar.Z`, ICOT 1992) designs a CMOS
standard cell circuit under area and delay limits with cooperating
agents. The archive holds three programs; the one with an ESP half is
co-LODEX: 152 KL1 modules (`co-LODEX/*/*.kl1`) on PIMOS and its dialogue
windows (`co-LODEX/FEP/demo.esp`, `user##demoMar1991`) on the PSI, linked
by PIMOS's string I/O. Code: `psi/colodex.py` on the shared runner
`psi/pimos_esp.py` ([pimos_esp.md](pimos_esp.md)); test
`psi/test_colodex.py`; tape `psi/pimos_esp_tapes/colodex.json`.

**State: RUNS-NO-ORACLE to its documented session's end (2026-12-27).**
Neither readme nor the samples print a result.

    pypy3 -I psi/colodex.py install PROMPT.pkl colodex.json     # 1,392,882,712 instructions
    pypy3 -I psi/colodex.py live PROMPT.pkl colodex.json --heap 25000000 --shots co

## The session (install, readme 5(1))

1. install (1): the seven directories compiled; 152 modules, no error;
   `colodex.exe` (1,051,491 bytes) saved. One `compile` of all seven (OURS):
   compiled a directory at a time, 47 of the 152 were loaded, since the
   modules name each other across directories.
2. readme 5(1), "to execute with interaction, select the goal that
   includes string_io", in the Listener: `adder8:go.` (exAdder8.kl1, the
   adder array of a 4 by 4 bit multiplier). The windows "co-LODEX" and
   "constraint" open; seven agents are made.
3. RETURN to `area :=` and to `time :=`, demo.esp's "no limit" (MAX)
   (`colodex_1_constraint.png`).
4. `*** yes ***`, area 1436 basic cells, delay time 21 ns
   (`colodex_2_result.png`).
5. `q` to `[detail(d)/continue(c)/quit(q)]`: the goal ends, the Listener
   prompts `[2]` (`colodex_3_end.png`). 23 exchanges, 70,880,401
   instructions.

What is checked of the answer (test_result): all seven agents report
success, with one area, and the delay shown is the largest of theirs. The
times in msec are this model's clock, not a measurement.

## What was missing

In the model (`ref/pimm/pimm.py`, `ref/pimm/ref_merger_wait.py`): a
merger's input unified with another merger's input, and a list on an
input whose tail is a variable goals wait on or another input. Both were
refused. They follow VPIM now (HELD-SOURCE
`f_reduce_merger_unify.psl.c`); that the PIM/m firmware does the same is
INFERENCE.

App-local (`psi/colodex.py`, `psi/pimos_esp.py`):

| what | label |
|---|---|
| `fade_edaf(Goal)`, 23 uses, replaced by `true`: what the held macro bank gives for its `development` purpose. espc refuses the bank's rule, which tests a slot | HELD-SOURCE, by hand |
| `pmacs_window` `getc/2`: RETURN is `key#lf`, the code demo.esp waits for after its one-letter answer | INFERENCE |

The line breaks looked one step late in both windows (`area :=`, then `MAX`
on the next line) while `putl/2` wrote the string, then the new line.
Settled 2026-12-28 (owner, "do recommended"; `docs/simpos/putl_order.md`):
the new line comes first, as demo.esp reads (Giho 8609 p20 Fig. 10 shows
it; the "printed" newline-after was a misreading of Fig. 8, the program).

Not run: `detail` and `continue`, the other samples, Par-Par and Par-Seq
(no ESP half), the EDAF plot windows (not in the archive).
