# F5 pipeline: the Bluespec PU in stages, a microinstruction a cycle

Plan: `../../../docs/pu_fast_plan.md` F5. Owner, 2026-12-20: "Our bluespec
processor should be identical to the original pim/m" (structure and cycle
timing); confirmed as the next step 2026-12-22. The machine: `f5_machine.md`;
the memory unit under it: `f5_cu.md`. Sources as `docs/pim_architecture.md`
(M92, OV92, TR659) and "thesis" = Nakashima 1991 (PSI-III, whose PU the
PIM/m PU is: TM-862; read through `docs/psi_microword.md` §3b, printed pages).
Labels as `pim/tools/agent_rules.md`.

The specification from the design papers (stages, the cycle budget,
interlocks, eop, the CU), with each point where this design differs:
[`../../../docs/pimm_pipeline_spec.md`](../../../docs/pimm_pipeline_spec.md)
(2026-12-25). It supersedes rows 3 and 16 (c)'s labels and contradicts row
18 for I against D (its §12).

## What was built (2026-12-22)

| Stage | Module | Does |
|---|---|---|
| D | `mkDStage` (`bsv/PimKl1Machine.bsv`) | the instruction cell and its second cell (dpt_ir) from the I-cache, the decode table's entry; a bundle. When R takes it, D goes on at pc + 1 while E runs |
| A | `mkDStage` (pc + 1) and the bench's end rule (R04, `routine_check.held_npc`) | the sequential address ahead; the real next address at the end |
| R | `mkRStage` (since 2026-12-27) | An / Xn, the dereference's root test, the first read (a pointer's cell, a constant's) on the CU's R / S port |
| S | `mkSStage` | the rest of the dereference, the set-up (`doSet`), held (`ld`) until the boundary, where the bench's `startE` loads it into E (`sLoad`) |
| F | `mkMicroFetch` (`bsv/PimKl1Pu.bsv`) | the WCS read at the address E's sequencer forms, into the microinstruction register |
| E | `mkKl1Pu` rule `doE` | one word a cycle: phase 1, phase 2, the sequencer, the commit; `doLoad` puts a read's answer in its MDR |

The bench (`bsv/PimKl1MachineTb.bsv`) is the orchestration: it moves D's
bundle to R/S while E runs (`ahead`; at the boundary when D was late),
starts E with the held set-up and `run(start)`, and takes one record a flow.
E runs the flow by itself (`run`); traced runs step a word (`exec`) so that
every record comes back.

Since the second step (2026-12-24, below): R and S overlap E, with the
interlock of row 16. Since the third step (2026-12-24, row 21): the eop word
fetches the next instruction's entry in its own cycle when S has the set-up,
and otherwise the run ends in the eop word's cycle (no end record the cycle
after). Since 2026-12-27 R and S are two modules ("The split"): R works on the
instruction after next while S holds the next. The A stage's operand address
is still R's.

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
| 8 | Load-use | the next word waits until the answer is in (all of a miss's cycles); no word runs on under a read miss | OURS; kept by the owner's decision of 2026-12-24 ("do recommended" on the open question: keep the read wait) | the held CCF codes `wait_mdr1` / `wait_mdr2` / `wait` (HELD-SOURCE, rassy ccf/2) say the hardware lets a read run under later words and waits where told; which words may run under a miss is not documented. Waiting at the next word is the conservative choice; the cost is the 'read' stall below. Static census of the held image (`build/pu/wcs.hex`, rassy's CCF value table): 23,556 words, 2,623 reads (CCF 08-0d), 4,848 `wait_mdr1` (CCF 01), 2,181 `wait_mdr2` (CCF 02), 29 `wait` (04); of the words at a read's address + 1, 706 are `wait_mdr1` and 367 `wait_mdr2`. `pu.py` gives CCF 01 / 02 no effect (no memory bit) |
| 9 | Special register written through DSTF e | takes the previous word's ALU result | INFERENCE (held microcode) | `pu.py` SPECIAL_DST_PREV_ALU (console words 0f20 / 0f21, 0f30 / 0f31): a pipeline latch the microcode schedules around |
| 10 | DR (S1 select 0) | the previous word's special-register read or ALU result | INFERENCE (held microcode) | `pu.py` DR_WORDS, DR_PREV_ALU_WORDS; thesis p. 129 DR |
| 11 | ALF at ALF_PREV_WORDS | the previous word's ALU flags | INFERENCE (held microcode) | `pu.py` ALF_PREV_WORDS (3cff) |
| 12 | Writes | posted: the word goes on; the CU takes the request when its queue (2) has room | INFERENCE | PSI-I: a miss stops the microinstruction only at the next memory access or the use of the data (thesis pp. 72-73; f5_cu.md 'A write miss') |
| 13 | A full CU queue | a word with a memory request waits ('queue' stall); others go on | OURS | not documented |
| 14 | Instruction fetch ahead | D fetches pc + 1 while E runs; a jump drops it | CITED (the mechanism) | thesis p. 130-132: "the fetch side is fixed per instruction and a miss flushes"; the held microcode cancels the prefetch on a branch: the MCF 08 pipeline_cancel words load R04 (2453, 245d, 2461, 31ee, 2035; `readme/u2.md` row MCF_NAMED 08, the name HELD-SOURCE). Measured, bounded last stretch: of 2,263 flows with pipeline_cancel, 2,247 were followed by a refetch; 2,635 refetches came without one (not yet sorted: an R04 set by the S stage's A_STAGE_NEXT, a jump with no cancel, or a stale bundle) |
| 15 | A cell E writes after D read it | the bundle is dropped and fetched again | OURS | no I/D coherence rule is documented (f5_cu.md); the hardware's own answer may be the software's purge (new_module's misc commands) |
| 16 | R/S of the next instruction | since the second step (2026-12-24): R and S take D's bundle while E runs the instruction before (`ahead`) and hold the set-up until E's end; E then starts with it and F's fetch of the entry. Interlock rules: (a) a register R / S reads (by form: A[x] / A[op], A[y], R10, R02, R(10 \| EMO1), the same registers `doSet` reads) that E writes in or after the cycle R / S read it: R / S runs again from the bundle once E has ended (`b_s_redo`); (b) R / S does not begin while MCF rf_lock is held (`b_s_lockwait`); (c) a cell R / S read (the dereference, a constant's cell; more than 4: any E write) that E writes after: R / S again; (d) E writes one of the bundle's two cells: the bundle is dropped and D fetches it again; (e) the bundle is not at the address E's end gives: dropped (`b_s_drop`) | the overlap CITED: M92 p. 428 (E's phase 1, the An / Xn, WR and special registers, is shared by S and E for operand set-up; `docs/pim_architecture.md` stage table); thesis p. 125 (phase 1 shared with S). The interlock's existence CITED: thesis p. 127 (page image read 2026-12-24; our translation): RF, E and CP are set by the E stage, "so interlock control is done: the A stage has an interlock flag for each RF entry and for E and CP, and an instruction that updates these registers interlocks through the nano-code field LKF"; PC has none (the A stage fetches, IFF). Rule (a) INFERENCE: LKF's codes are not decoded (bits 43-40 of the held KL1 entries take the values 0 (166 entries), 2 (9), 3 (15), 4 (36), 6 (1), 7 (5), 8 (41, proceed among them), a (1), c (50); not read), so the model's flag is E's write itself, and R / S, having read early, runs again rather than waiting on a flag set at decode. Rule (b) INFERENCE: rassy's rf_lock / rf_unlock (MCF 0a / 02 sub-key 2, HELD-SOURCE names; `pu.py` MCF_SUB) bracket proceed's argument loads (2217 .. 2224, `readme/u2.md`); the KL1 store has 3 rf_lock words (2217, 31a1, 699d) and 33 rf_unlock words. Rule (c) OURS: no source gives the R stage's coherence with E's writes (as row 15). (d) as row 15, (e) as row 14 |
| 17 | Dereference | a pointer every 2 cycles (the D-port request; the answer and the step in the next), since 39a13226 | CITED | thesis pp. 137-138: 2 cycles a pointer in S |
| 18 | The CU's ports | E's D-port requests, R / S's reads (since the second step, its own port) and D's I-port reads queue apart. Since 2026-12-25 (the CU's Harvard step, `f5_cu.md` "Harvard") the I-cache serves an I read in the same cycle as the D-cache serves E's request, else R / S's; main memory below them is shared, a D miss first when both miss in one cycle | I beside D CITED (thesis pp. 121, 142; Giho 65(6) p. 606), by the owner's "yes" of 2026-12-25, which replaces the D-port-first decision of 2026-12-24; E before R / S on the D-cache OURS, kept; the both-miss order INFERENCE (`f5_cu.md` H4) | Until 2026-12-25 one request a cycle across all three, E's first, then R / S's, then I (OURS). E's requests made before an R / S read are served before it, so R / S sees E's earlier writes (rule 16 (c) covers the later ones) |
| 19 | Rf_lock, deref_lock, f_jump | rf_lock holds R / S back (row 16 (b), since the second step); deref_lock and f_jump recorded only (no effect; the KL1 store has no deref_lock word) | as `pu.py`, but rf_lock: INFERENCE | rassy names (HELD-SOURCE) |
| 20 | A device write (the driver's, at GO) over a cell in D's bundle | the CU drops the I line, and since the second step D is told too (`snoopDev` calls `ds.snoop`) | OURS | done as the owner decided 2026-12-24. D holds nothing at GO: `flushReq` clears D (and drops R / S's bundle) at every event, before the driver writes, so the call changes no run today and no injection can show it; it keeps D right if an event ever leaves a bundle in place. The CU's whole-boot count shows 4,032 I lines dropped by device writes |
| 21 | The instruction boundary (eop) | since the third step (2026-12-24): a free run's eop word (JMPF 1, EM bit 3 and bit 2 clear: the sequencer's kind 4, 'end') takes the next instruction's set-up from S in its own cycle (`offerS`, `Offer`): F fetches the entry in the eop word's cycle and E runs its first word the next; the set-up goes into E over the eop word's own writes (`doChain`, as `sLoad` did after the end). Taken only when (a) the eop word does not write R04 and the next address (`routine_check.held_npc` on R04, then R04 before the word: a register, not E's result; since F5 timing's F1, 2026-12-25, [`f5_timing.md`](f5_timing.md)) is the bundle's; (b) the eop word writes no register or cell R / S read nor the bundle's two cells (row 16 (a), (c), (d), checked for the eop word's own cycle, which `track` sees only after; since F5 timing's P1, 2026-12-26, from the word's fields and MAR, a superset, not from its decoded writes: [`f5_timing.md`](f5_timing.md) "P1 and P3"); (c) the eop word reads no memory; (d) the micro stack is empty after it; (e) S's result is done, not stale, with no S stop; (f) the next instruction is not the driver's limit nor the idle cell. Otherwise the run ends in the eop word's cycle (`endNow`: the end rule's work then, not on a record the cycle after; since P3, 2026-12-26, the next pc formed the cycle after from R04, its write flag and pc + 1 kept in registers, INFERENCE) and E starts the cycle after S is done (`fetchGo` / `setup`, as before) | the mechanism CITED: M92 p. 428 (the second cycle "generates the jump address and fetches the microinstruction"); the eop word HELD-SOURCE: rassy's special_jump/8 (@30ec), keyed on EM3, prints 'eop' / 'return' for its arms (`pu.py` J1_CNDF_WORDS note), the sequencer's kind 4 = `mekbn.flow`'s 'end' (JMPF 1, EM bits 3 and 2 clear); supported by the thesis p. 113 / 117 (PSI-II JMPF "conditional eop", "eop / return selected by EM3"; `psi_microword.md` §2) and Fig. 3-25 (PSI-III JMPF); the entry CITED: M92 p. 428 (D's decode-table entry holds the routine's start address and the nano-code for the stages after) and thesis pp. 121, 125, 128 (A / R / S by nano-code; ODPF / MAF form the start address). (a), (b), (d), (e) INFERENCE: what the bench's end rule and boundary required, so the run's values are unchanged; (a)'s "does not write R04" OURS (F1: the decision off E's ALU path; an eop word that writes R04 ends the run instead); (c) OURS (the hardware may let the read run under the next flow; the answer would land after the set-up); (f) OURS (the bench's events). No end record: INFERENCE (one microinstruction a cycle, M92 pp. 426, 428; TR-733 p. 4). Never reached on the boot, so no injection can show them: (c) (no eop word reads memory: 0 over the whole boot), (d) (0), the bundle's cells written (row 16 (d), 0); `b_run` = E cycles shows no run ended through the old record path |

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

### The second step: R and S overlap E (2026-12-24)

The bounded check (`bsv/run_pu_machine.sh`, pins re-pinned in
`f5_machine.CU_BOUNDED`):

| | before (39a13226) | R / S overlap E |
|---|---|---|
| 0-10,000 (traced) Bluesim cycles | 448,120 | 430,747 |
| the last stretch Bluesim cycles | 643,331 | 606,756 |
| the last stretch: cycles at D / in R and S | 118,333 / 94,015 | 110,356 / 57,447 |
| the last stretch: R / S begun while E ran / redone by the interlock / dropped | - | 23,759 / 2,821 / 4,647 (of 26,415 instructions) |
| the last stretch: I-cache misses | 6,932 | 7,312 (D runs two ahead while R / S holds a bundle) |

The whole boot, `bsv/run_pu_machine.sh --counted --check` on 2ea8ba46's
Bluespec (run 2026-12-24, 5,392 s in the simulator): **PASS, equal to ref/pu
at all 229 checkpoints and at the stop** (200,226,415 instructions,
1,094,520,003 microinstructions, 219 kinds; the console ends `Good luck!`,
`Shell>> `). **2,373,741,739 Bluesim cycles, 2.169 a microinstruction** (was
2,687,992,344, 2.456).

| A microinstruction's cycles, the whole boot | step 1 (39a13226) | step 2 (R / S overlap E) |
|---|---|---|
| E: the word | 1.000 | 1.000 |
| E: read stalls (row 8: the read wait, kept) | 0.255 | 0.261 |
| E: CU queue stalls | 0.027 | 0.029 |
| boundary: waiting for D (and, since step 2, the start cycle when R / S was ready) | 0.400 | 0.383 |
| boundary: R and S not hidden (and the start cycle after them) | 0.591 | 0.313 |
| boundary: E's end record | 0.183 | 0.183 |
| **total** | **2.456** | **2.169** |

R and S, the whole boot: begun while E ran for 193,981,357 of 200,226,415
instructions (96.9%); redone by the interlock (rule 16 (a) / (c)) 23,714,191
(11.8%); dropped 31,071,079 (the next address was not D's pc + 1, or the
bundle's cells were written); held back by rf_lock 3,944 cycles. R and S not
hidden: 342,732,227 cycles, 1.71 an instruction (was 3.23). I-cache
503,805,396 hits / 8,241,897 misses (98.39%; D runs two ahead while R / S
holds a bundle); D reads 195,086,649 / 13,478,330 (R / S's dropped and
redone reads add 3.8 M); D writes 132,507,106 as before (128,921,561 hits / 3,585,545 misses: 3,281 more misses); CU busy 497,065,188
(483,302,850 waited on).

### The third step: the instruction boundary (2026-12-24 / 25)

Row 21. The bounded check (`bsv/run_pu_machine.sh`, re-pinned in
`f5_machine.CU_BOUNDED`; the first stretch is traced, a word a step, so no
eop word takes an offer there and its pins are unchanged):

| the last stretch (200,200,000 to the idle stop) | second step | third step |
|---|---|---|
| Bluesim cycles | 606,756 | 594,586 |
| E (words and stalls; the run state now ends with E's last word) | 412,538 | 412,786 |
| the end record (a cycle after E's last word, each run) | one a run (26,415 runs) | none (b_run = E) |
| at D (with the start cycle when R / S was ready) | 110,356 | 112,319 |
| in R / S (not hidden) | 57,447 | 69,481 |
| eop words that took S's set-up | - | 3,004 of 26,415 |

Why an eop word took no set-up, the last stretch (`p_chain_*`, `b_eop_*`):
another next address 1,906 (a jump: the bundle is pc + 1's); the eop word
writes what R / S read 1,009; no offer 20,496: R / S holds no bundle while D
has one ready 9,558 (the bundle could not enter R / S before E began the
instruction before: one R / S slot), R / S working 4,919, R / S empty and D
not ready 3,317, an S-stage stop on the bundle 1,902 (a wrong-path cell,
dropped later), stale 800; never a read on the eop word, never the micro
stack. The 0-1,000,000 stretch (untraced, `--counted --to 1000000`): 85,167
of 1,000,000 took the set-up; of the rest 444,366 R / S empty with D ready,
239,954 working, 39,927 empty with D not ready, 72,792 another address,
56,685 a stop, 31,642 an own write, 29,467 stale; 11,877,729 Bluesim cycles
(the second step's code: 12,327,992).

So the end record (0.183 a microinstruction) is gone, but most of it moves
to R / S and D: E now reaches the eop sooner than R / S finishes. R / S
begins the next instruction only when E starts the one before (one bundle,
R and S in one module taking two cycles or more), so for a flow of one to
three words it cannot be ready at the eop. The hardware's R and S are two
one-cycle stages with their own latches (M92 p. 428; thesis p. 121): R of
the next instruction runs while E runs the one before that. That is the
open item "R and S as two modules", now the largest part of the boundary.

The whole boot, `bsv/run_pu_machine.sh --counted --check` on 4286ceb4's
Bluespec (unchanged since; run 2026-12-25, 6,165 s in the simulator): **PASS, equal to ref/pu
at all 229 checkpoints and at the stop** (200,226,415 instructions,
1,094,520,003 microinstructions, 219 kinds; the console ends `Good luck!`,
`Shell>> `). **2,284,001,637 Bluesim cycles, 2.087 a microinstruction** (was
2,373,741,739, 2.169).

| A microinstruction's cycles, the whole boot | step 1 (39a13226) | step 2 (R / S overlap E) | step 3 (the boundary) |
|---|---|---|---|
| E: the word | 1.000 | 1.000 | 1.000 |
| E: read stalls (row 8: the read wait, kept) | 0.255 | 0.261 | 0.262 |
| E: CU queue stalls | 0.027 | 0.029 | 0.031 |
| boundary: waiting for D (and the start cycle when R / S was ready) | 0.400 | 0.383 | 0.381 |
| boundary: R and S not hidden (and the start cycle after them) | 0.591 | 0.313 | 0.413 |
| boundary: E's end record | 0.183 | 0.183 | 0 |
| **total** | **2.456** | **2.169** | **2.087** |

Step 3's counts (the identity holds: Bluesim = E 1,414,633,632 + D
416,826,374 + R / S 452,541,631): eop words that took S's set-up 16,467,411
of 200,226,415 (8.2%); of the others, another next address 13,115,538, an
own write to what R / S read 10,243,634, no offer 160,399,832 (R / S empty
with D ready 84,334,317, R / S working 47,341,838, a stop on the bundle
12,507,985, R / S empty and D not ready 10,634,733, stale 5,580,906, the
idle cell 53); never a read on the eop word, never the micro stack. R and S
begun while E ran 189,590,805, redone by the interlock 23,438,653, dropped
31,057,234; held back by rf_lock 14,034 cycles. CU: I 503,635,693 hits /
8,241,817 misses; D reads 195,073,595 / 13,478,266; D writes 128,921,565 /
3,585,541; busy 497,062,860 (484,906,123 waited on).

### F5 timing's P1 and P3 (2026-12-26)

The owner's critical-path rule ([`f5_timing.md`](f5_timing.md) "P1 and
P3"): keep the eop chain if P1 and P3 bring the no-stops Fmax within 10%
of step 2's, else drop it; the result must have the best ns a
microinstruction of the options measured. Kept: P1 + P3 175 ns (seeds 1-4;
173 over 8), the chain dropped 175 ns (174), master 178 ns.

- P1 (row 21 (b)): the eop word's own writes from its fields (DSTF, MCF
  10 / 20 / 30, the '++ rfar' step, CCF and MAR) against S's watch, not
  its decoded writes; a superset where a word scope picks the name (OURS).
- P3 (`endNow`): R04, its write flag and pc + 1 into registers; the next pc
  formed from them the cycle after (`pcB`), folded into pc at E's start.

The bounded check: both stretches equal to the pins to the count (the last
stretch 579,452 Bluesim cycles, 3,027 eop words took the set-up, 1,039 own
writes); `CU_BOUNDED` unchanged. The whole boot (`run_pu_machine.sh
--counted --check`): PASS at all 229 checkpoints and the stop, 200,226,415
instructions, 1,094,520,003 microinstructions, **2,233,873,504 Bluesim
cycles, 2.041 a microinstruction: every count equal to the Harvard step's**
(`f5_machine.PIPE5_SEEN` = `PIPE4_SEEN`): the superset refuses no offer the
old test took (17,119,113 taken, 10,635,213 refused for an own write), and
P3 moves no cycle.

### The split: R and S as two stages (2026-12-27)

`mkSStage` held one bundle through register read, dereference, set-up and
wait. Now (`bsv/PimKl1Machine.bsv`; the bench moves the bundles in small
rules, `bsv/PimKl1MachineTb.bsv`):

| Piece | What | Label |
|---|---|---|
| `mkRStage` | takes D's bundle (`ahead`); in one cycle reads the registers the form names, tests the dereference's root and asks for the first read | the stage and its latch CITED: M92 p. 428; thesis pp. 121, 125-128. The A stage's part done in R: OURS |
| `mkSStage` | takes R's result (`toS`), finishes the dereference (2 cycles a pointer, row 17), makes the set-up, holds it for E | CITED: thesis pp. 125, 137-138 |
| `mkWatch`, one a stage | row 16's watch, for two bundles now: it goes with the bundle from R to S | rows 16 (a), (c), (d) as before |
| `redoS`, `fromRedo` | a bundle whose registers or cells E wrote is read again at once, not only after E's end; S's through R's one read circuit, before R's own bundle | INFERENCE: closer to the stall in A until the update is done (thesis pp. 130-131), still E's write in place of the LKF flag |
| `mkTagPort` | both stages' reads on the CU's R / S port, each with a tag; an answer no stage waits for (a dropped or re-read bundle's) is thrown away (`dropAnswer`) | OURS |
| `fetch` | at the boundary S's bundle is dropped when it is not the next address's; R's is kept if it is | OURS |

S takes R's bundle in the cycle E takes S's. The offer to the eop word (row
21) is unchanged; its count of "working" now includes a bundle still in R.
bsv/PimKl1Pu.bsv and PimKl1Cu.bsv are unchanged.

The whole boot, `--counted --check` on ef95d356's Bluespec (2026-12-27,
23,889 s in the simulator on a cloud machine): **PASS, equal to ref/pu at
all 229 checkpoints and at the stop** (200,226,415 instructions,
1,094,520,003 microinstructions, 219 kinds; `Good luck!`, `Shell>> `).
**2,101,497,746 Bluesim cycles, 1.920 a microinstruction** (was
2,233,873,504, 2.041).

| The whole boot | before (P1 + P3) | the split | why |
|---|---|---|---|
| Bluesim cycles | 2,233,873,504 | 2,101,497,746 | the sum of the next three |
| E | 1,405,047,810 | 1,413,482,228 | the words are the same; read stalls 275,233,418 -> 280,820,584 and queue stalls 35,294,389 -> 38,141,641: more R / S reads beside E's on the D-cache |
| waiting for D | 382,796,466 | 449,303,594 | R / S no longer hides D: E reaches the boundary sooner, and D still needs four cycles an instruction |
| R / S not hidden | 446,029,228 | 238,711,924 | the gain: R has read the next instruction before S is free |
| eop words that took S's set-up | 17,119,113 | 36,251,370 | 8.6% -> 18.1% of the instructions |
| ... another next address | 13,038,198 | 13,388,012 | more offers meet a jump |
| ... an own write to what was read | 10,635,213 | 14,351,590 | more offers |
| I misses | 8,242,036 | 8,484,332 | D runs one bundle further ahead, on wrong paths too |

R and S: begun while E ran 192,371,191; read again by the interlock
42,055,708 (23,438,653 in the third step: a bundle may now be read again
more than once, and at once); dropped 31,457,694; held by rf_lock 473,504
cycles (14,034: R is free to take a bundle more often while it is held). No
offer: 136,235,443 (R and S empty with D ready 58,343,683, working
61,066,449, a stop on the bundle 9,675,460, both empty and D not ready
3,624,953, stale 3,491,187, limit or idle 33,711).

A microinstruction's cycles: E 1.291 (the word 1, read stalls 0.257, queue
0.035), D 0.411, R / S 0.218: 1.920. The counted run was made while the
checkpoint set was still being recorded: each comparison waited for its
checkpoint, and the finished set's stop, words and kinds are the ones
compared.

The bounded check (`f5_machine.CU_BOUNDED`, re-pinned): 0-10,000 426,329 ->
419,420 cycles; the last stretch 579,452 -> 560,549. `run_pu_lockstep.sh`:
PASS (23 runs). The fit and the decision: [`f5_timing.md`](f5_timing.md)
"The split of R and S".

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
| `pipe_cu_i_first` | timing: the CU serves the I port first | caught by the pins, the first stretch (Bluesim 448,120 -> 449,721). Removed 2026-12-25 with the one-port CU; its successors are `f5_cu.md`'s `cu_serial_ports`, `cu_both_miss_i_first`, `cu_mem_unshared` |

**The second step (2026-12-24, on 2ea8ba46 with the re-pinned
`CU_BOUNDED`, `--jobs 3`): 75 of 76 as expected**; the other,
`pipe_rs_cells_off`, NOT caught on the 52, as `pipe_d_snoop_off` (now listed
in UNCAUGHT). Every injection above caught or not caught as before, but
`pipe_d_drop_off` is now caught as a hang at instruction 65 (the machine
waits at the boundary for answers it took as another address's), and the
timing ones are judged against the new pins. The new ones:

| Injection | What | Observed |
|---|---|---|
| `pipe_rs_reg_interlock_off` | rule 16 (a) removed: R / S's result kept though E wrote a register it read | caught, stretch 0 (instruction 8: an S-stage stop on an operand not yet a value) |
| `pipe_rs_mem_interlock_off` | rule 16 (c) removed: kept though E wrote a cell it read | caught, stretch 199,200,000 (at 199,202,960: R02 differs) |
| `pipe_rs_cells_off` | rule 16 (d) removed: kept though E wrote the bundle's own cells | NOT caught on the 52 (no E write met such a cell; as `pipe_d_snoop_off`) |
| `pipe_rs_rflock_off` | timing: rule 16 (b) removed, R / S begins under rf_lock (rule (a) still holds the values) | caught by the pins, the first stretch (Bluesim 430,747 -> 430,749, b_s_redo 813 -> 814) |
| `pipe_rs_after_e` | timing: no overlap (step 1's R / S after E) | caught by the pins, the first stretch (I misses 1,878 -> 1,766, ...) |

**The third step (2026-12-25, on 8aa9511c with the re-pinned
`CU_BOUNDED`, `--jobs 3`): 80 of 81 as expected.** (A first try without
BLUESPECDIR in the environment had every stretch's simulator fail to start,
which reads as "caught"; `f5_inject.py` now sets it as `run_pu_machine.sh`
does.) The
other, `npc_end_word_off`, NOT caught on the 52: its text was only in the
bench's run rule, which free runs no longer reach (an eop word's end is
`endNow`, or the PU's chain). The injection now edits all three places;
re-run alone, caught as before, stretch 0 (instruction 1914). So 81 of 81;
with the four for rule 21 (e) and (f) run after (two caught, two not caught
and listed UNCAUGHT, below), 85 of 85. Every other injection caught or not caught as before; `pipe_d_drop_off`
is now caught at instruction 18 (a decode-class stop; was a hang at 65), and
the timing ones are judged against the new pins. The new ones:

| Injection | What | Observed |
|---|---|---|
| `pipe_eop_own_write_off` | rule 21 (b) removed: the set-up taken though the eop word wrote what R / S read | caught, stretch 0 (instruction 59: R02 differs, an S-stage stop) |
| `pipe_eop_any_npc` | rule 21 (a) removed: the set-up taken whatever the next address | caught, stretch 0 (instruction 23) |
| `pipe_eop_r04_kept` | the set-up loaded but R04 left as the eop word had it (the load not over the word) | caught, stretch 0 (instruction 51) |
| `pipe_eop_stale_offered` | rule 21 (e): the set-up offered though E wrote what R / S read since it read it | caught, stretch 0 (instruction 27) |
| `pipe_eop_stop_offered` | rule 21 (e): the set-up offered though S stopped on the bundle | NOT caught on the 52, listed UNCAUGHT: every S stop in the boot is on a wrong-path bundle (one at the next address would end the run with an S-stage stop, which the boot never does), so (a) refuses it first |
| `pipe_eop_past_limit` | rule 21 (f): offered when the next instruction is the driver's limit | caught, stretch 0 (the machine runs past the limit; killed after 180 s) |
| `pipe_eop_idle_offered` | rule 21 (f): offered at the idle cell (its idle test skipped) | NOT caught on the 52, listed UNCAUGHT: no eop word finds the idle cell's bundle in R / S (the idle cell is entered by a jump, D fetches it again; its own eop jumps to itself while R / S holds the cell after it) |
| `pipe_eop_chain_off` | timing: the eop word never takes the set-up | caught by the pins, the last stretch (Bluesim 594,586 -> 597,114, ...) |
| `pipe_eop_end_late` | timing: the end record the cycle after the eop word (the second step's end) | caught by the pins, the last stretch (Bluesim 594,586 -> 601,593, ...) |

**F5 timing's F1 (2026-12-25, [`f5_timing.md`](f5_timing.md)): 86 of 86
as expected** (`--jobs 4`). Rule 21 (a) decided on R04 before the eop word
and an eop word that writes R04 refused: `npc_end_word_off` now edits only
the bench's run rule and `endNow` (the chain no longer has the rule), caught
as before, stretch 0 (instruction 1914). New `pipe_eop_wr4_taken` (the
refusal dropped: the offer taken on R04 before a word that writes R04):
caught, stretch 0 (instruction 2839). Every other injection as before. (A
first try had every stretch's simulator fail to start, read as "caught": a
development `bluetcl` earlier on PATH answered '' for BLUESPECDIR to the
simulator's wrapper; `f5_inject.py` now puts the pinned bsc first on PATH.)

**F5 timing's P1 and P3 (2026-12-26, [`f5_timing.md`](f5_timing.md)
"P1 and P3"): 94 injections, all as expected.** The whole table
(`f5_inject.py --jobs 4`, the pinned bsc first on PATH, no stretch exiting
126) gave 91 of 93; the two off were fixed and re-run alone with the new
one: `pipe_eop_flag_opd_off` (its first patch did not build) caught,
stretch 0 (instruction 3407); `pipe_endpc_unfolded` NOT caught on the 52
and not by the timing pins either, listed UNCAUGHT (the fold is not
observable: the offer's `cur` matters only when R04 is not a value, a chain
sets pc itself, and an end's `endPc1` differs only where R04 is the real pc
+ 1 and the eop word wrote it, never on the boot); `pipe_endpc_r04_lost`
caught, stretch 0 (instruction 4).

| Injection | What | Observed |
|---|---|---|
| `pipe_eop_flag_regs_off` | P1: the field flags against S's register watch dropped (only the cell tested) | caught, stretch 0 (instruction 59) |
| `pipe_eop_flag_opd_off` | P1: the A[op / x / y / z] destination left out of the field decode | caught, stretch 0 (instruction 3407) |
| `pipe_endpc_wr4_lost` | P3: the eop word's R04 write flag not kept for the pc formed the cycle after | caught, stretch 0 (instruction 1914) |
| `pipe_endpc_r04_lost` | P3: R04 as the eop word left it not kept (the end as if in sequence) | caught, stretch 0 (instruction 4) |
| `pipe_endpc_unfolded` | P3: the pc not folded into pc at E's start | NOT caught (52 stretches; timing pins equal), UNCAUGHT: not observable |
| `npc_end_word_off` | re-anchored on `pcB` (the end's pc) and the run rule | caught, stretch 0 (instruction 1914) |

**The split (2026-12-27 / 28, on ef95d356's Bluespec, the bounded check
re-pinned): the whole table, 107 rows** (106 injections and the control
`none`, equal on the 52), run with `F5_INJECT_LIFE=1200` (a cloud machine
needs 120-150 s for a 1M stretch; the default limit of 180 s would risk
reading a slow one as caught). None lost: every row caught before is caught.
Changed or corrected:

- `pipe_eop_idle_offered` (rule 21 (f)) was NOT caught and now is, stretch
  200,100,000: S can hold the idle cell's bundle by the eop now, so the idle
  test is needed there. No longer in UNCAUGHT.
- Eleven rows edit the split's text in place of the old; `pipe_rs_after_e`
  now stops the overlap at D -> R.
- `split_r_any_answer`'s first form and `split_s_takes_late`'s (it did not
  build) were corrected and run again alone.

| Injection | What | Observed |
|---|---|---|
| `split_s_any_answer` | S takes an answer whatever its tag | caught, stretch 200,100,000 (stops at 200,157,523) |
| `split_r_any_answer` | R takes one, and `dropAnswer` leaves it to R | caught, stretch 200,100,000 (alone, without the second edit: 52 equal, the wrong answer is thrown away first) |
| `split_no_drop_answer` | an answer no stage waits for not thrown away | caught, stretch 0 (a hang at instruction 73) |
| `split_r_hazard_lost` | E's write to what R read forgotten in R | caught, stretch 0 (instruction 51) |
| `split_watch_not_moved` | the watch left behind as the bundle goes to S | caught, stretch 0 (instruction 8) |
| `split_first_read_unwatched` | R's first read not in the watch | caught, stretch 200,100,000 (45 words fewer) |
| `split_stale_not_moved` | the mark that E wrote the bundle's cells lost on the way | NOT caught, UNCAUGHT (as `pipe_rs_cells_off`: no E write meets such a cell) |
| `split_redo_orphan` | S's bundle dropped while R reads it again, R not told | NOT caught, UNCAUGHT: not observable, the re-read is over before S can wait for another |
| `split_second_lost` | S not told that R's first read was the second operand's | NOT caught, UNCAUGHT: the whole boot in pieces is equal too (230 stretches, 200,226,415 instructions, 2026-12-28), so the boot never needs it (two operands to dereference, only the second a reference): that path of R is NOT verified by any run, only by reading it against the code before the split (open, below) |
| `split_one_bundle` | timing: R takes a bundle only when S is empty | caught by the pins, the first stretch (Bluesim 419,420 -> 423,769) |
| `split_redo_late` | timing: S's bundle read again only after E's end | caught by the pins, the first stretch (419,420 -> 420,756) |
| `split_s_takes_late` | timing: S takes R's bundle the cycle after E took the one before | caught by the pins, the first stretch (419,420 -> 419,787) |
| `split_r_not_kept` | timing: R's bundle dropped with S's though it is the next address's | caught by the pins, the first stretch (419,420 -> 421,371) |

The F5 and CU tables on the pipeline (step 1's run): the 44 F5 injections and
the CU's 9 caught as before; `fama3_row_off`, `cu_timing_only`,
`cu_i_stale_kept`, `cu_i_stale`, `cu_stack_part_off` and the control `none`
equal on all 52, as expected. Log: the run's output, summarised here.

`pipe_d_snoop_off` over the whole boot (`--whole`, 230 stretches, 7,645 s,
2026-12-22): NOT caught, as the CU's 0 I lines dropped by D writes predicts.

## Open

Decided 2026-12-24 (owner, "do recommended"): R and S overlap E (done, row
16); the read wait kept (row 8); the D-port-first arbitration kept (row 18;
replaced 2026-12-25 by the owner's "yes" to I beside D, `f5_cu.md`
"Harvard"); `snoopDev` tells D (done, row 20).

- The instruction boundary (row 21, done 2026-12-24 as the previous open
  item recommended): the end record is gone, and the eop word fetches the
  next entry in its own cycle when S has the set-up. What is left of the
  boundary is R / S not hidden and D: see "The third step" for the census
  of why an eop word found no set-up.
- LKF (row 16): NOT decoded, a FINDING. The page image of p. 127 (PDF
  67 right, read again 2026-12-25) gives the field's width (4 bits, Fig.
  3-22) and its function only: the A stage holds an interlock flag for each
  RF entry and for E and CP, and an instruction that updates them
  interlocks through LKF; no code table (`psi_microword.md` §3: "No code
  values are listed for any PSI-III field"). Four bits cannot be a mask
  over 32 RF entries, E and CP, so the RF entry is presumably named by the
  instruction's operand field and LKF says which kind (INFERENCE, not
  used). The held KL1 entries' bits 43-40 take
  the values 0, 2, 3, 4, 6, 7, 8, a, c (census in row 16). Reading the codes
  from which registers the instructions happen to write would be fitting
  usage, which the rules forbid; the model's interlock stays E's write
  itself (R / S runs again, row 16 (a)).
- R and S as two modules: done 2026-12-27 ("The split").
- D is now the largest part of the boundary (0.411 a microinstruction; R / S
  not hidden 0.218): recommended next. D asks for two cells an instruction
  (`iss < 2`), one a cycle, and takes four cycles an instruction, while the
  second cell (dpt_ir) is most often the next instruction's first. Keeping it
  would halve D's reads; the hardware fetches one word or two by LNF (thesis
  p. 125, CITED), and LNF is not decoded.
- R's first read for the second operand (`second`, forms FXy and FBn with a
  first operand that is no reference) is in no run (`split_second_lost`, whole
  boot equal): it wants a small directed test.
- rf_lock's state is not part of a checkpoint (a run started from one
  begins unlocked): timing only, no value.
