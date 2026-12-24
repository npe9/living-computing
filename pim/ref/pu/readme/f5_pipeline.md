# F5 pipeline: the Bluespec PU in stages, a microinstruction a cycle

Plan: `../../../docs/pu_fast_plan.md` F5. Owner, 2026-12-20: "Our bluespec
processor should be identical to the original pim/m" (structure and cycle
timing); confirmed as the next step 2026-12-22. The machine: `f5_machine.md`;
the memory unit under it: `f5_cu.md`. Sources as `docs/pim_architecture.md`
(M92, OV92, TR659) and "thesis" = Nakashima 1991 (PSI-III, whose PU the
PIM/m PU is: TM-862; read through `docs/psi_microword.md` §3b, printed pages).
Labels as `pim/tools/agent_rules.md`.

## What was built (2026-12-22)

| Stage | Module | Does |
|---|---|---|
| D | `mkDStage` (`bsv/PimKl1Machine.bsv`) | the instruction cell and its second cell (dpt_ir) from the I-cache, the decode table's entry; a bundle. When R takes it, D goes on at pc + 1 while E runs |
| A | `mkDStage` (pc + 1) and the bench's end rule (R04, `routine_check.held_npc`) | the sequential address ahead; the real next address at the end |
| R | `mkSStage` (R part) | An / Xn, the dereference on the D port, a constant's cell |
| S | `mkSStage` (`doSet`) | the set-up, `sLoad` into E |
| F | `mkMicroFetch` (`bsv/PimKl1Pu.bsv`) | the WCS read at the address E's sequencer forms, into the microinstruction register |
| E | `mkKl1Pu` rule `doE` | one word a cycle: phase 1, phase 2, the sequencer, the commit; `doLoad` puts a read's answer in its MDR |

The bench (`bsv/PimKl1MachineTb.bsv`) is the orchestration: it moves D's
bundle to R/S at the boundary, starts E with `run(start)`, and takes one
record a flow. E runs the flow by itself (`run`); traced runs step a word
(`exec`) so that every record comes back.

Not yet as the documents describe (open, below): R and S run after E has
ended (an interlock: no R/S overlap with E); R and S are one module.

## The rows

| # | Item | Model | Label | Source |
|---|---|---|---|---|
| 1 | Stages | D, A, R, S, E; A/R/S by nano-code, E by microprogram | CITED | M92 p. 428; OV92 p. 62; thesis pp. 121, 125 |
| 2 | Machine cycle | one microinstruction a cycle from the 32 Kw WCS | CITED | M92 pp. 426, 428; TR-733 p. 4 (`pim_architecture.md` §5) |
| 3 | E's two phases | in one machine cycle (phase 1 the S1 / S2 buses, phase 2 the ALU and the writes); not two pipeline stages | INFERENCE | "phase 1 and phase 2 concurrent; phase 1 shared with S" (thesis p. 125, `psi_microword.md` §3b); M92 p. 428 "two pipelined phases". The held microcode is equal to `pu.py`, which gives each word the registers the word before wrote: a phase split across words would need a forward on every path, which neither source names. The non-forwarded paths the microcode does show are rows 9-11 |
| 4 | Next microaddress | formed in the cycle the word is in E, from the word and the state the words before left (COND, TDAR, jr, the micro stack); F reads the WCS there the same cycle | CITED (the mechanism) | M92 p. 428: "the second [cycle] generates the jump address and fetches the microinstruction" |
| 5 | Tag-test branch cost | two words: one forms COND (CNDF), the next jumps on it; no bubble beyond | CITED | M92 p. 428; thesis p. 130 (COND one step, branch the next); `pu.py` RULES['cjump_time'] 'prev' (EXECUTED). Measured: 77,417 of 84,255 COND tests in the bounded last stretch use the COND of the word just before |
| 6 | Branch penalty in E | none: no prediction, no delay slot, no bubble | CITED | thesis p. 130-132: no branch prediction, delay slots or multiple streams; injection `pipe_jump_bubble` |
| 7 | A read (CCF 08-0d) | requested in its word's cycle; answered (a hit) the next cycle into its MDR, before the next word's phase 1 | INFERENCE | the R stage is one 65 ns stage (M92 p. 428); f5_cu.md 'Hit' row. Equality with `pu.py` needs the next word to see the MDR |
| 8 | Load-use | the next word waits until the answer is in (all of a miss's cycles) | OURS | the held CCF codes `wait_mdr1` / `wait_mdr2` / `wait` (HELD-SOURCE, rassy ccf/2) say the hardware lets a read run under later words and waits where told; which words may run under a miss is not documented. Waiting at the next word is the conservative choice; the cost is the 'read' stall below. Static census of the held image (`build/pu/wcs.hex`, rassy's CCF value table): 23,556 words, 2,623 reads (CCF 08-0d), 4,848 `wait_mdr1` (CCF 01), 2,181 `wait_mdr2` (CCF 02), 29 `wait` (04); of the words at a read's address + 1, 706 are `wait_mdr1` and 367 `wait_mdr2`. `pu.py` gives CCF 01 / 02 no effect (no memory bit) |
| 9 | Special register written through DSTF e | takes the previous word's ALU result | INFERENCE (held microcode) | `pu.py` SPECIAL_DST_PREV_ALU (console words 0f20 / 0f21, 0f30 / 0f31): a pipeline latch the microcode schedules around |
| 10 | DR (S1 select 0) | the previous word's special-register read or ALU result | INFERENCE (held microcode) | `pu.py` DR_WORDS, DR_PREV_ALU_WORDS; thesis p. 129 DR |
| 11 | ALF at ALF_PREV_WORDS | the previous word's ALU flags | INFERENCE (held microcode) | `pu.py` ALF_PREV_WORDS (3cff) |
| 12 | Writes | posted: the word goes on; the CU takes the request when its queue (2) has room | INFERENCE | PSI-I: a miss stops the microinstruction only at the next memory access or the use of the data (thesis pp. 72-73; f5_cu.md 'A write miss') |
| 13 | A full CU queue | a word with a memory request waits ('queue' stall); others go on | OURS | not documented |
| 14 | Instruction fetch ahead | D fetches pc + 1 while E runs; a jump drops it | CITED (the mechanism) | thesis p. 130-132: "the fetch side is fixed per instruction and a miss flushes"; the held microcode cancels the prefetch on a branch: the MCF 08 pipeline_cancel words load R04 (2453, 245d, 2461, 31ee, 2035; `readme/u2.md` row MCF_NAMED 08, the name HELD-SOURCE). Measured, bounded last stretch: of 2,263 flows with pipeline_cancel, 2,247 were followed by a refetch; 2,635 refetches came without one (not yet sorted: an R04 set by the S stage's A_STAGE_NEXT, a jump with no cancel, or a stale bundle) |
| 15 | A cell E writes after D read it | the bundle is dropped and fetched again | OURS | no I/D coherence rule is documented (f5_cu.md); the hardware's own answer may be the software's purge (new_module's misc commands) |
| 16 | R/S of the next instruction | after E's end word (interlock), then E starts with F's fetch of the entry address | OURS | M92 p. 428 and the thesis put S beside E (phase 1 shared); the held microcode's rf_lock / rf_unlock bracket proceed's argument loads (`pu.py` MCF_SUB, `readme/u2.md` 2213-2216), which says the hardware's S read the register file ahead of E's end unless locked. Not modelled: no source gives when S may read |
| 17 | Dereference | a pointer every 2 cycles (the D-port request; the answer and the step in the next), since 39a13226 | CITED | thesis pp. 137-138: 2 cycles a pointer in S |
| 18 | The CU's ports | I and D requests queue apart, one served a cycle, the D port first | OURS | Harvard ports CITED for PSI-III (thesis pp. 123, 142); one access a cycle is the CU model's |
| 19 | Rf_lock, deref_lock, f_jump | recorded only (no effect) | as `pu.py` | rassy names (HELD-SOURCE) |
| 20 | A device write (the driver's, at GO) over a cell in D's bundle | the CU drops the I line (`snoopDev`); D's bundle is not told | OURS (a gap) | D is told only of E's writes (`snoopE`). The boot is equal; the CU's whole-boot count shows 4,032 I lines dropped by device writes, so device writes do land on code lines; whether one lands on the two cells D holds at an event is not counted. Fix: `snoopDev` also calls `ds.snoop` (open) |

## Counts

`bsv/run_pu_machine.sh` (the bounded check), 2026-12-22. Bluesim cycles are
the machine's (the bench's fetch, set-up and run states). E cycles = words +
read stalls + queue stalls (the identity the counts keep).

| | before (F5 CU, 2124b67b) | step 1 (E a word a cycle) | step 2 (D ahead) | 39a13226 (dereference 2 cycles; the pins) |
|---|---|---|---|---|
| 0-10,000 (traced, a word a step) | 985,311 | 495,455 | 448,688 | 448,120 |
| 200,200,000 to the idle stop (281,034 words, 26,415 instructions) | 2,253,559 | 766,244 | 645,856 | 643,331 |

The last stretch at step 2: E 404,365 cycles for 281,034 words (1.439 a
word): 116,982 read stalls, 6,349 queue stalls. At the boundary: 118,128
cycles waiting for D (I-cache misses: 6,932 at 15 cycles), 96,948 in R / S
(3.7 an instruction; 94,015 since the 2-cycle dereference).

The whole boot, `bsv/run_pu_machine.sh --counted --check` on fb045fc4 (step 2,
the dereference still 3 cycles a pointer), 2026-12-22: **PASS, equal to
ref/pu at all 229 checkpoints and at the stop** (200,226,415 instructions,
1,094,520,003 microinstructions, 219 kinds, registers, flags, every cell,
the devices; the console ends `Good luck!`, `Shell>> `), 4,743 s in the
simulator.

Again on the final code (39a13226's Bluespec, the dereference 2 cycles a
pointer; run 2026-12-22, 6,109 s): **PASS** at all 229 checkpoints and the
stop, **2,687,992,344 Bluesim cycles, 2.456 a microinstruction**; R and S
646,569,770 (was 658,520,353); read stalls 279,563,613; the CU's counts
equal to the table's but 463,531,099 cycles waited on. The table is
fb045fc4's.

| Count, the whole boot | F5 CU (before) | pipeline |
|---|---|---|
| Bluesim cycles | 9,352,568,837 | 2,699,324,440 |
| per microinstruction | 8.54 | 2.47 |
| E cycles (Run / Drain) | - | 1,403,094,685 (1.282 a word) |
| of them, read stalls (the next word waits for the answer) | - | 279,358,658 |
| of them, queue stalls (a request the CU's queue cannot take) | - | 29,216,024 |
| reads | - | 192,765,212 |
| COND tests / of them on the COND of the word just before | - | 373,666,628 / 318,513,470 (85%) |
| boundary: waiting for D (I-cache misses, refetches) | - | 437,482,987 (2.18 an instruction) |
| boundary: R and S | - | 658,520,353 (3.29 an instruction) |
| boundary: F's first fetch and the end record | - | 200,226,415 (1 an instruction) |
| instructions D fetched again / after a pipeline_cancel flow / such flows | - | 31,799,975 / 13,411,218 / 13,655,165 |
| I-cache hits / misses | 393,572,368 / 6,880,462 | 456,538,159 / 7,518,061 (D reads pc + 1 ahead) |
| D reads, D writes | as before | equal (191,293,574 / 13,445,886; 128,924,842 / 3,582,264) |
| CU busy cycles (waited on) | 477,387,653 (356,609,088) | 486,314,039 (463,512,917) |

Where the cycles go: E 52% (words 41%, read stalls 10%, queue 1%), the
boundary 48% (R / S 24%, D 16%, start and end 7%). The boundary is the
model's (row 16): in the hardware R and S overlap E (owner question 1).

## Injections

`pypy3 ref/pu/f5_inject.py NAME ...`, each into a private copy. The value
injections run on the stretches until one differs; the timing ones
(`PIPE_TIMING`) on the bounded check, caught when a pinned count of
`f5_machine.CU_BOUNDED` differs (the timing oracle). OBSERVED 2026-12-22 on
39a13226, the whole table (`--jobs 3`): **69 of 71 as expected**; the two
others are `cu_flush_off` (its text had moved with the D stage's clear: fixed;
re-run, caught as before at instruction 4714) and `pipe_d_snoop_off` (its row).

| Injection | What | Observed |
|---|---|---|
| `pipe_no_load_wait` | a missing forward: the next word runs before the read's answer is in its MDR | caught, stretch 0 (instruction 3) |
| `pipe_load_wrong_mdr` | the answer forwarded to the other MDR | caught, stretch 0 (instruction 3) |
| `pipe_f_old_address` | a stage out of order: F reads the WCS at the address before | caught, stretch 0 (a stop at instruction 0) |
| `pipe_cond_same_word` | the jump on the COND its own word forms (one cycle, not two) | caught, stretch 0 (instruction 12) |
| `pipe_d_any_pc` | D's bundle taken whatever its address (a wrong prediction kept) | caught, stretch 0 (instruction 4) |
| `pipe_d_drop_off` | after a redirect, the old address's answers taken as the new one's | caught, stretch 0 (instruction 171) |
| `dpt_as_ir` | D's second cell the instruction cell | caught, stretch 0 (instruction 45) |
| `pipe_d_snoop_off` | E's writes not snooped: a bundle read before E wrote its cells kept | NOT caught on the 52: no E write met a cell D had read ahead (as `cu_i_stale_kept`: the boot writes no code it then runs within the window). The whole boot agrees: the CU counts 0 I lines dropped by D writes (`PimKl1Cu.bsv` cIInvD, bumped on any E write to a cell whose line the I-cache holds), and every cell D reads ahead comes through the I-cache a few cycles before; the `--whole` run is in the final report |
| `pipe_jump_bubble` | timing: a taken jump costs a bubble | caught by the pins, the last stretch (643,331 -> 733,545 Bluesim cycles; the traced first stretch steps a word and has no bubble) |
| `pipe_load_late` | timing: a read answered a cycle after the hit | caught by the pins, the first stretch (read stalls 59,033 -> 73,870) |
| `pipe_no_prefetch` | timing: D does not fetch ahead | caught by the pins, the first stretch (I misses 1,766 -> 1,633) |
| `pipe_cu_i_first` | timing: the CU serves the I port first | caught by the pins, the first stretch (Bluesim 448,120 -> 449,721) |

The F5 and CU tables on the pipeline (same run): the 44 F5 injections and
the CU's 9 caught as before; `fama3_row_off`, `cu_timing_only`,
`cu_i_stale_kept`, `cu_i_stale`, `cu_stack_part_off` and the control `none`
equal on all 52, as expected. Log: the run's output, summarised here.

`pipe_d_snoop_off` over the whole boot (`--whole`, 230 stretches, 7,645 s,
2026-12-22): NOT caught, as the CU's 0 I lines dropped by D writes predicts.

## Open

- R and S overlap with E (the rf_lock evidence, row 16): the boundary's
  3.3 cycles an instruction over the boot.
- Which words may run under a read miss (row 8): the static census is in the
  row; letting non-waiting words run on needs `pu.py` to give CCF 01 / 02 an
  effect first (a source decision).
- Device writes and D's bundle (row 20).
- R and S as two modules.
