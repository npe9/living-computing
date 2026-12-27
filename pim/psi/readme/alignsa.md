# alignsa (IFS No.56): sequence alignment by parallel simulated annealing

alignsa (`exper-apps/pimos/alignsa.tar.Z`, ICOT 1992) aligns seven protein
sequences by annealing at 63 fixed temperatures at once, one process each,
exchanging states between neighbours. Its KL1 half (9 `.kl1`) runs on PIMOS;
its ESP half (`dna1c.esp`, `user##dna_display`) shows the alignment in
colour on the PSI (io3.kl1:33). Code: `psi/alignsa.py` on the shared runner
([pimos_esp.md](pimos_esp.md)); test `psi/test_alignsa.py`; tapes
`psi/pimos_esp_tapes/alignsa.json`, `alignsa_short.json`.

**State: RUNS-NO-ORACLE to its documented session's end (2026-12-26).** The
archive prints no result.

    pypy3 -I psi/alignsa.py install PROMPT.pkl alignsa.json
    pypy3 -I psi/alignsa.py live PROMPT.pkl alignsa.json            # DEMO
    pypy3 -I psi/alignsa.py live PROMPT.pkl alignsa.json --short    # to exit(y)>

## The session (DEMO)

In the Listener `take("setup.com").` (the package `sa3.1`, `sa3_1.exe`) and
`sa.`: PIMOS's ENERGY, TEMPERATURE LOG, MONITOR and Annealing Result
windows, and the ESP window above them (`alignsa_1_start.png`); RETURN at
"START[877]>" starts it. DEMO gives one way to end: "interruption can be
done by, input "CTRL-C" and 'a' [RETURN] on Listener". Both are typed once
the first computed alignment shows: " ?? Interruption" (`_2_interruption`),
then `a` (`_3_aborted`).

Not run to `sa.`'s own end: input3.kl1 asks for 200 rounds of 1,000 moves at
63 temperatures. A move costs about 90,000 instructions here (253M for 2
rounds of 20), so the whole is of the order of 10^12.

**The short run** (`--short`, OURS input) calls the program's public goal
`sa:param({random,721},10,2,20)`, the same with 2 rounds of 20 moves, and
does reach the program's end: energy 877, then 802, best 402 in the result
window (`_4_short_result`); `q.` at the monitor, `y.` at both "exit(y)>",
and the Listener's next prompt (`_5_short_end`). test_moves: the first
alignment shown is the held one, and each later one is the same seven
sequences with their gaps moved.

## What was missing

- **The model** (`ref/pimm/pimm.py`): the body built-ins
  `move_string_elements` and `copy_string_elements` (move_io3.kl1).
- **CTRL-C.** The held PIMOS window sends the attention packet; PIMOS's FEP
  receiver then never ran, since this model drops priorities and its ready
  queue is a stack. From an attention on, the runner
  puts the queue's oldest goals first every 10,000 instructions
  (`PimSide.oldest_first`, OURS). KL1 promises no order.
- **The ESP half**, app-local: as aligndp's ([aligndp.md](aligndp.md)).

## Open

After the abort MONITOR stays on the screen (`_3_aborted`): it was waiting
for a line, PIMOS sends it the abort (70) and waits for that line's answer
before the close (60), and the PSI side sends none. The held
`pimos_window_editor` has an abort_getl/1; what of it the shared stand-ins
do not carry is not traced.
