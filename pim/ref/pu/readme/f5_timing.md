# F5 timing: does the pipeline lengthen the critical path?

Owner, 2026-12-25, in-session: "Do an analysis and make sure you aren't
increasing the critical path and destroying the pipeline." The standing goal
is structure and cycle timing identical to the real PIM/m: one
microinstruction a 65 ns cycle, stages D/A/R/S/E with F (M92 pp. 426-428,
OV92 p. 62, thesis pp. 121-138; `f5_pipeline.md`). Each F5 step cut the
Bluesim cycles a microinstruction; this page asks whether a step bought its
cycles with long same-cycle combinational paths, which on hardware would
lengthen the clock and undo the pipeline. Labels as `pim/tools/agent_rules.md`.

## Method

`bsv/run_kl1_fit.sh [--rev REV]` (MANUAL; not in `run_tests.sh`; no board).
bsc 2026.01, Yosys 0.51 `synth_ecp5`, nextpnr-ecp5 0.6, ECP5 LFE5U-85F
CABGA381 speed 6.

- **What is synthesized.** `bsv/kl1_fit_src.py` turns the commit's own
  `PimKl1MachineTb.bsv` into `mkFitMachine` by substitution only: the
  BDPI calls become a 64-bit script input and an XOR fold of every emitted
  word (`bsv/PimKl1Fit.bsv`), the C store goes, and the CU becomes
  `mkFitCu` (`bsv/PimKl1FitParts.bsv`). So the netlist is the commit's
  `mkKl1Pu`, `mkDStage`, `mkSStage` and the bench's orchestration rules as
  committed, with nothing pruned. The held stores (WCS, decode table,
  stags, anext, TGT) come from the tree's own `f5_machine.tables()`: every
  netlist, config and log under `build/kl1_fit` holds held words and stays
  out of git.
- **The CU is a stand-in.** `mkFitCu` keeps the commit's request-queue kind
  (`mkFIFOF` at a14e19c2; `mkSizedBypassFIFOF(2)` from the pipeline's first
  step on, so E's and R / S's requests reach the serve rule in their own
  cycle, as in `mkPimCU`), serves one request a cycle (D port, R / S, I)
  and answers through registered FIFOs, but from a 256-cell LUT RAM. The
  real `mkPimCU` is not synthesizable as written: its tag and data arrays
  are RegFiles read in the cycle the request arrives through the bypass
  queue, which the ECP5 can hold neither in block RAM (registered read)
  nor, at 4 K x 4 words, in LUT RAM. So the CU side of an E -> CU path here
  is a lower bound (a 20-bit tag compare and the hit / miss decision are
  missing).
- **Depth.** `bsv/kl1_fit_paths.py` on the mapped netlist: for every
  endpoint (a flip-flop's D / CE / LSR, a block RAM's inputs, a LUT RAM's
  write side) the deepest path from each source stage. Two figures:
  *levels* (LUT4s and LUT-RAM reads on the path) and *cost* (LUT4 1.0,
  PFUMX / L6MUX21 0.3, a carry chain 1.0 for its first cell and 0.1 a hop:
  what picks the deepest path). Registers are named by their bsc names and
  sorted into stages by prefix: `m_pu_mf_wcs` F (the block RAM's output is
  the microinstruction register), `m_pu_` E (with `mf_u`, the address of
  the word in E, which drives the word scopes), `m_ss_` R / S, `m_ds_` D,
  `m_cu_` the CU stand-in, other `m_` the bench (the A stage's pc, the
  boundary state); the 64-bit counts, the records and the digest are
  marked bench-only and left out of the machine rows. Yosys's own `ltp`
  is not used: it does not know `TRELLIS_FF` and counts through flip-flops.
- **Three builds per commit**, because one mapping is noisy:
  *abc9* (the default `synth_ecp5`, what nextpnr gets), *abc* (`-noabc9`),
  and *no stops* (`kl1_fit_src.py --nostop`, abc9). The E stage's loud stops
  are bench instrumentation (a field value ref/pu does not model, a value of
  kind None / POISON / STALE, which hardware does not have), but every stop
  test decides whether the word commits, so with `-aggressive-conditions`
  the whole stop cone sits in front of every register E writes, of E's
  memory request and of the fetch address. *No stops* makes each E rule's
  stop test false so that bsc drops that cone: the closest of the three to
  the machine as hardware. What all three keep and hardware would not
  have: the word scopes (`PimKl1PuWords`, `w*(rdg, upc)`: ref/pu's
  per-word readings, a compare of `upc` against lists of addresses) and
  `PV`'s kind bits on every datapath.
- **Fmax.** nextpnr placement only (`--no-route`), its post-placement
  estimate. The routers did not converge on this design: router1 still had
  193,000 overused wires after 40 min, router2 about 70,000 after 12
  iterations and rising; both stopped. Several seeds, because seed noise is
  of the size of the effects (5-10%).

## The table

Cycles a microinstruction: the whole counted boot (`f5_pipeline.md`,
`f5_cu.md`). Depth: the deepest machine path, cost / levels. Fmax: MHz,
placement estimate, seeds 1-4 (mean). ns / µinstr = cycles / mean Fmax.

| Commit | Step | Cycles / µinstr | LUT4 | FF | DP16KD | Depth abc9 | Depth abc | Depth no stops | Fmax abc9 (seeds 1-4, mean) | Fmax no stops (seeds 1-4, mean) | ns / µinstr abc9 | ns / µinstr no stops |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a14e19c2 | CU | 8.54 | 44,894 | 10,286 | 119 | 23.7 / 15 | 26.8 / 16 | 17.3 / 17 | 16.97, 15.89, 16.97, 16.87 (16.68) | 12.27, 12.27, 12.17, 11.88 (12.15) | 512 | 703 |
| 011ed0fb | pipeline 1: D/A/R/S/E, E a word a cycle | 2.456 | 51,909 | 10,332 | 117 | 30.7 / 21 | 33.2 / 21 | 24.7 / 22 | 10.39, 10.46, 10.18, 10.59 (10.41) | 12.11, 12.86, 12.31, 12.19 (12.37) | 236 | 199 |
| 5ce79a0c | pipeline 2: R / S overlap E, the interlock | 2.169 | 53,817 | 11,304 | 118 | 36.0 / 33 | 33.4 / 20 | 21.2 / 20 | 10.39, 9.93, 10.31, 10.47 (10.28) | 13.18, 13.04, 13.20, 12.56 (13.00) | 211 | 167 |
| 091af5ee | pipeline 3: the eop word takes S's set-up | 2.087 | 56,835 | 12,136 | 118 | 31.6 / 28 | 42.8 / 27 | 34.2 / 30 | 10.33, 9.66, 8.83, 10.11 (9.73) | 8.96, 8.12, 8.32, 8.33 (8.43) | 214 | 248 |
| F1 (below) | step 3 with the take decided without E's ALU result | 2.087 (the whole boot equal to the cycle) | 58,801 | 12,137 | 118 | 27.2 / 20 | 36.2 / 22 | 26.5 / 25 | 9.38, 10.05, 9.34, 9.52 (9.57) | 10.46, 11.29, 11.49, 11.59 (11.21) | 218 | 186 |
| adee8b46 | the CU's Harvard step on F1: the I-cache beside the D-cache (`f5_cu.md` "Harvard"; stand-in's I port on its own copy) | 2.041 | 58,357 | 12,156 | 118 | 28.8 / 27 | 35.9 / 22 | 27.3 / 24 | 10.36, 10.54, 10.71, 10.36 (10.49) | 11.62, 11.56, 11.05, 11.74 (11.49) | 195 | 178 |
| P1 + P3 (below) | step 3 + F1 + Harvard, rule 21 (b) from the eop word's fields, the end's pc the cycle after | 2.041 (every count equal to Harvard's) | 55,886 | 12,232 | 118 | 30.0 / 24 | 41.5 / 26 | 24.9 / 24 | 10.45, 9.90, 10.04, 10.38 (10.19) | 11.89, 11.10, 12.05, 11.67 (11.68); seeds 5-8: 11.19, 11.85, 12.41, 12.22 (8 seeds 11.80) | 200 | 175 (8 seeds 173) |
| chain dropped (measure only) | the same tree with the eop chain dropped (`offerS`'s guard `False`: step 2's boundary on F1 + Harvard) | 2.132 (scaled by the plain runs) | 52,156 (no stops) | - | 118 | - | - | 24.5 / 23 | - | 12.31, 13.11, 11.51, 11.71 (12.16); seeds 5-8: 13.12, 12.07, 11.80, 12.21 (8 seeds 12.23) | - | 175 (8 seeds 174) |
| 7ff66f01 = P1 + P3, measured again 2026-12-27 on the cloud tools ("The split" below) | the base for the next row | 2.041 | 55,424 (no stops) | 12,147 | 118 | - | - | 26.7 / 24 | - | 11.66, 12.07, 12.61, 11.11 (11.86); seeds 5-8: 11.68, 11.74, 12.56, 11.64 (8 seeds 11.88) | - | 172 (8 seeds 172) |
| ef95d356, the split (below) | R and S two stages | 1.920 | 65,033 (no stops) | 13,834 | 120 | - | - | 23.8 / 22 | - | 12.56, 11.71, 11.58, 11.91 (11.94); seeds 5-8: 12.47, 12.26, 11.71, 12.03 (8 seeds 12.03) | - | 161 (8 seeds 160) |
| end kept (measure only) | no chain (doE's offer test `&&& False`), but the run still ends in the eop word's cycle (`endNow` with P3) | 2.055 (scaled) | - | - | 118 | - | - | - | - | 10.66, 10.09, 10.64, 10.57 (10.49) | - | 196 |

(DP16KD: the WCS 112-114, the decode entries 2, stags 2, anext 1. The
real PIM/m: one microinstruction in 65 ns.)

## The deepest paths

Per commit, the deepest machine paths into distinct destinations, default
build (abc9) and no stops; `source -> destination (stage -> stage), cost /
levels`. What each is, read from the bsc Verilog and the path's cells
(abc renames nets, so the names along a path are only landmarks):

**a14e19c2 (the CU milestone; E in five rule-cycles).**
1. `m_pu_upc -> m_pu_tdar` (E -> E) 23.7 / 15: the word in E's address
   through the word scopes into the sequencer's TDAR update (doSeq).
2. `m_pu_upc -> m_cu_qD` (E -> CU) 23.3 / 17: the same decode into the
   memory request (doCommit's `mem.req`) and the CU's (registered) queue.
3. `m_pu_xw -> m_pu_p1` (E -> E) 22.9 / 22: the microinstruction register
   through phase 1 (the S1 / S2 bus selects, the register files) into the
   phase register.
Every path stays inside one stage or ends at a stage register. No stops:
the same shape, 16-17.

**011ed0fb (pipeline step 1).** E's phases are one cycle now.
1. `m_cu_rD -> m_cu_rD` (CU -> E -> CU) 30.7 / 21: a read's answer (the
   CU's answer FIFO) into the MDR through doLoad's CReg bypass, through
   phase 1 / 2 and the stop cone into doE's firing, its next memory request
   through the bypass queue into the serve rule and the stand-in's RAM, and
   into the answer FIFO again: a loop through E and the CU in one cycle.
2. `m_pu_pend -> m_ds_stale` (E -> D) 29.5 / 21: the pending read's state
   through doE's firing into E's write address (`pu.wrote`), `snoopE`, and
   D's compare (row 15).
3. `m_pu_pend -> m_pu_tdar` (E -> E) 28.5 / 20: doE whole.
No stops: `m_pu_mf_u -> m_pu_rr_6` (E -> E) 24.7 / 22 and the WCS word into
the MDR / MAR registers 24.6 / 24: E's own word.

**5ce79a0c (step 2).**
1. WCS word `-> m_cu_m` write enable (F -> CU) 36.0 / 33: the word through
   decode, the stop cone and doE's firing into E's write request, the bypass
   queue and the stand-in's RAM write in the same cycle.
2. WCS word `-> m_pu_mf_u` and `-> m_pu_rr_4` (F -> E) 35.7 / 33: the
   sequencer's next address and the commit.
3. WCS word `-> m_ss_hz` (F -> R / S) 34.7 / 32: E's register writes into
   the interlock's watch (`track`, row 16), registered there.
No stops: the WCS word into MDR / MAR 21.2 / 20, `mf_u -> mf_u` 21.1 / 19:
E's own word again, no deeper than step 1.

**091af5ee (step 3).**
1. WCS word `-> m_ss_hzI` (F -> R / S) 31.6 / 28 (abc 42.8 / 27).
2. WCS word `-> m_cu_m` write enable (F -> CU) 31.3 / 28.
3. WCS word `-> m_cu_qI`, `-> m_cu_rD` (F -> CU) 31.0 / 28.
No stops, the three deepest, all new:
1. `m_pu_mf_u -> m_ss_hzI` (E -> R / S) 34.2 / 30: the word scopes, the
   ALU, R04 as the eop word writes it, the next-address arithmetic
   (`r04.v - 1`, the compare with the offer's address), the take decision
   `ch`, the bench's `chainEnd` (`ss.resp` writes S's `cellW` port 0), the
   `track` rule's port-1 read of `cellW`, the compare with E's write
   address, `hzI`.
2. WCS word `-> m_pc`, `-> m_evStop` (F -> bench) 33.7 / 26: the ALU's R04
   into `endNow`'s next pc (an eop word that took no offer), or `ch` into
   `chainEnd`'s pc.
3. WCS word `-> m_pu_wrC_5` and the other registers `doChain` loads
   (F -> E) 33.3 / 33: `ch` selects between the eop word's writes and the
   set-up.

The cross-stage view (no stops, the deepest path from each source stage to
each destination stage; cost):

| from -> to | a14e19c2 | step 1 | step 2 | step 3 | F1 |
|---|---|---|---|---|---|
| F -> E | 16.7 | 24.6 | 21.2 | 33.3 | 26.3 |
| E -> F (the fetch address) | 2.0 | 21.9 | 21.1 | 31.7 | 23.5 |
| E -> R / S | 13.8 | 17.3 | 20.5 | 34.2 | 25.1 |
| E -> bench (A stage pc, boundary) | 10.5 | 17.3 | 17.0 | 33.7 | 24.8 |
| CU -> R / S | 17.3 | 12.0 | 17.2 | 31.9 | 20.0 |
| CU -> E | 15.5 | 22.3 | 20.3 | 30.7 | 21.7 |
| R / S -> F | 3.3 | 7.0 | 12.3 | 19.6 | 12.3 |
| R / S -> E | 15.5 | 22.6 | 16.0 | 20.9 | 19.2 |
| E -> CU | 11.8 | 20.5 | 19.0 | 18.9 | 17.9 |
| E -> D | - | 18.2 | 17.8 | 19.6 | 19.3 |

## The audit: every same-cycle dependency between stages

From the BSV and bsc's schedule (`-show-schedule`, `build/kl1_fit/*/bsc/
mkKl1Fit.sched`; master's logical order: `offerS, ahead, fetch*, doLoad,
fetchGo, setup, run, D / S rules, doE, snoopE, endNow, chainEnd, srvD,
srvS, doChain, ds.doSnoop, ds.issue, srvI, track`). "Real" says whether
the PIM/m plausibly did it in one cycle.

| # | Since | Dependency (same cycle) | Real | Verdict |
|---|---|---|---|---|
| 1 | step 1 | doE: phase 1, phase 2, the sequencer and the commit of one word | yes: one microinstruction a cycle (M92 pp. 426, 428, CITED); the two phases inside it (thesis p. 125, INFERENCE, `f5_pipeline.md` row 3) | keep; its depth is mostly the stop cone (bench) and the word scopes |
| 2 | step 1 | E -> F: the sequencer's next address into the WCS block RAM's address (`mkMicroFetch.fetch`) | yes: "the second [cycle] generates the jump address and fetches the microinstruction" (M92 p. 428, CITED) | keep; ends at the RAM's address register |
| 3 | step 1 | CU -> E: doLoad puts the CU's answer (a FIFO register) into the MDR through a CReg, read by doE's phase 1 | plausible: the R stage's read lands before the next word's phase 1 (row 7, INFERENCE) | keep; starts at a register |
| 4 | step 1 | E -> CU: doE's request through the CU's bypass queue into its serve rule (index, tag compare, hit / miss, the answer FIFO) | plausible for the RAM access (a synchronous cache RAM takes the address at the cycle's end); the tag compare and the hit / miss decision in the same cycle as E forms the request are OURS (`f5_cu.md` 'Hit') | not in the fit beyond the stand-in; on hardware the compare belongs in the cycle after (the answer cycle) |
| 5 | step 1 | 3 + 4 together: an answer into the MDR, through E, into the next request in one cycle (`m_cu_rD -> m_cu_rD`) | no, as a single path: the address is MAR (a register), but `doLoad` writes `wrC[p.mdr]` with a 3-bit index, so every MAR / MDR read in doE carries the bypass mux structurally (p.mdr is only ever MDR1 / MDR2) | cheap fix, not made: a 1-bit `mdr` in `Pend` removes the structural path |
| 6 | step 1 | E -> D: `pu.wrote` -> `snoopE` -> D's compare -> `stale` (row 15) | plausible: a compare against a written address, registered | keep (OURS rule) |
| 7 | step 1 | bench (A stage) -> F: `fetchGo` / `setup` start E with S's `start` (`sLoad`, `run`) | yes: the entry's start address from D's table (M92 p. 428) | keep; registered sources |
| 8 | step 2 | E -> R / S: `track` compares E's writes (`regsWritten`, `wrote`) with S's watch (`wA`, `wR`, `ma`, `cellW`) and sets `hz` / `hzI` (CReg port 1, read the next cycle) | plausible: thesis p. 127, interlock flags per RF entry and E / CP (CITED); the model's flag is set by the write itself (INFERENCE, row 16) | keep; one compare after E's decode, registered |
| 9 | step 2 | R / S reads E's registers (`peekA`, `peekR`) while E runs | yes: phase 1 shared by S and E (M92 p. 428; thesis p. 125, CITED) | keep; register reads |
| 10 | step 2 | D -> R / S: `ahead` moves D's bundle (with the decode RAM's entry) into S | yes (the pipeline's latches) | keep; register to register |
| 11 | step 2 | R / S -> CU: S's reads through the R / S port's bypass queue | as 4 | as 4 |
| 12 | step 3 | R / S -> E: `offerS` gives S's held set-up, its `why` and its watch to doE (an RWire), with the bench's limit / idle-cell compares (`count + 1 == limit`, `bpc == idleCell`) | yes in kind: the eop takes the start address from the pipeline's latch (M92 p. 428; thesis pp. 121, 125, 128, CITED) | keep; registered sources (the limit compare is bench-only) |
| 13 | step 3 | E -> E: the take decision `ch` from (a) R04 **as the eop word writes it** (the ALU result), `r04.v - 1`, a 32-bit compare with the offer's address; (b) the eop word's register writes against S's watch, its memory write address against `ma[0..3]`, `npc`, `npc + 1`; (c) a read; (d) the stack | no for (a): the hardware's eop takes the latch when the pipeline is valid; the microcode cancels the prefetch itself (MCF 08 pipeline_cancel, HELD-SOURCE name) and the interlock flags are set before (thesis p. 127); nothing documents a compare of the eop word's own ALU result with the next instruction's address in the eop cycle (INFERENCE). (b) is the interlock (#8) evaluated for the eop word's own cycle: plausible only as flags, not as a 96-bit and 4 x 32-bit compare after E's decode | **fixed for (a) (F1)**; (b) left, measured |
| 14 | step 3 | E -> F: `ch` selects the fetch address (`fa = ofr.start`) | yes once `ch` is cheap (as 2) | after F1 |
| 15 | step 3 | E -> E: `ch` -> `loadW` -> `doChain` loads the set-up over the eop word's writes (IR, DPT, R04, MDR / MAR, COND, TDAR, flags, cycle) | plausible: the latch's operands enter E as the first word is fetched | after F1 |
| 16 | step 3 | E -> R / S and bench: `ch` -> `chainEnd` (`ss.resp`: S's state and `cellW`; the bench's count, idx, pc) | plausible (S's latch emptied as E takes it) | after F1 |
| 17 | step 3 | E -> R / S: `chainEnd`'s `cellW` port-0 write read by `track` on port 1 (#8), so `hzI` waits on `ch` | no need: when `ch`, rule 21 (b) has already excluded a write to the bundle's cells | left (proposal P2) |
| 18 | step 3 | E -> bench: `endNow` computes the next pc from R04 as the eop word wrote it (ALU -> `r04.v - 1` / compare -> pc, count, st, the event) in the eop cycle | partly: the A stage takes R04 the next cycle (the PC is not interlocked, thesis p. 127) | left (proposal P3) |

## Verdict

- **Step 1 lengthened the critical path, as it had to.** E went from five
  rule-cycles a word to one: depth +30% (abc9) / +24% (abc) / +43% (no
  stops), Fmax 16.7 -> 10.4 MHz (abc9, mean of four seeds, -38%). The
  cycles a microinstruction fell 3.5x, so the time a microinstruction fell
  from 512 to 236 ns. The one-cycle E is what the sources describe (#1,
  #2); most of its depth is bench instrumentation (the stop cone: no stops
  24.7 against 30.7) and the word scopes. (The a14e19c2 no-stops row is
  odd and not explained: with its four stop tests (in E's five
  rule-cycles) made false the build grew 27% in LUT4 (56,855 against
  44,894) and its placement estimate fell to 12.15 MHz against 16.68,
  although its logic depth is the lowest of all, 17.3 / 17. The cause is
  not established. It shows a limit of the method: the placement estimate
  follows size and congestion as well as depth, so a depth figure and an
  Fmax figure can disagree.)
- **Step 2 did not.** abc9 +17%, abc +1%, no stops -14%: within the mapping
  noise; Fmax 10.41 -> 10.28 (abc9, -1%) and 12.37 -> 13.00 (no stops,
  +5%), inside the seed spread. Its new cross-stage paths (#8-#11) end at
  registers one compare after E's decode. Cycles -12%: a real gain.
- **Step 3 did.** With the stops in, the stop cone still dominates every
  path into E's registers: abc9 depth -12% (noise), abc +28%, Fmax 10.28 ->
  9.73 (-5%, worst seed 8.83). With the stops out, the machine as
  hardware, it is the only step that costs clock: depth 21.2 -> 34.2
  (+61%), Fmax 13.00 -> 8.43 (-35%), so the time a microinstruction rose
  from 167 to 248 ns although the cycles fell 3.8% (2.169 -> 2.087). The
  new paths are #13 (a) and what hangs on it (#14-#18): E's ALU result
  decides, in the same cycle, the next microinstruction's address, the
  load of a dozen E registers, S's state and the bench's pc, across what
  should be the E -> F, E -> S and E -> A boundaries.
- **After F1 (below) step 3 still fails the 10% test** in the no-stops
  view: Fmax 11.21 against step 2's 13.00 (-14%), depth 26.5 against 21.2
  (+25%), 186 ns a microinstruction against step 2's 167. In the default
  build F1 is noise (9.57 against 9.73). What is left is #13 (b), #17 and
  #18; P1-P3 below are the candidates.
- **Owner decision** (taken 2026-12-26 by the rule below: kept, with P1
  and P3; see "P1 and P3 (2026-12-26): the decision"). Either keep step 3 and do P1 and P3 (each changes
  more than one rule; their gain is not measured), or drop the eop chain
  and go back to step 2's 2.169 cycles: in both views step 2 already gives
  the shorter time a microinstruction (211 against 214 ns abc9, 167 against
  186 ns no stops with F1). Recommended: keep F1, try P1 + P3 next, and
  drop the chain if they do not bring the no-stops Fmax within 10% of
  step 2.

## The fix: F1, the take decided without the ALU result

Rule 21 (a) now needs R04 *before* the eop word (a register) to give the
bundle's address, and the eop word not to write R04 (its decode); an eop
word that writes R04 takes no offer and ends (`endNow`), counted with
"another next address" (`p_chain_npc`). In `bsv/PimKl1Pu.bsv` doE:

```
Bool inSeq = rr[4] == pv('h26, ofr.cur + 1);
Bit#(32) npc = inSeq ? ofr.cur + 1 : rr[4].v;
Bool npcOk = !wr4 && (inSeq || rr[4].k == KVal) && npc == ofr.npc;
```

When the eop word does not write R04 this is the old test exactly (R04
after the word is R04 before it). Applied in the PU (the commit after the
flow's); checks on it:

- **Cycles: none lost.** The counted whole boot (`run_pu_machine.sh
  --counted --check`): PASS at all 229 checkpoints and the stop (200,226,415
  instructions, Shell>>), 2,284,001,637 Bluesim cycles, the same as step 3
  to the cycle, and every pipeline count the same (16,467,411 eop words took
  the offer, 13,115,538 another next address, 10,243,634 a write R / S
  read). So no eop word in the boot that wrote R04 ever took the offer: an
  eop word that writes R04 is a jump, whose target is not the bundle D
  fetched at pc + 1 (INFERENCE from the counts). The bounded check's pins
  (`CU_BOUNDED`, first and last stretch) unchanged.
- **Injections.** New `pipe_eop_wr4_taken` (the `!wr4` dropped: the
  decision on R04 before a word that writes R04): caught, stretch 0
  (instruction 2839). `npc_end_word_off` now edits the two places the rule
  is left (the bench's run rule and `endNow`): caught, stretch 0
  (instruction 1914), as before. The whole injection table (`f5_inject.py --jobs 4`): 86 of 86
  as expected. `run_pu_lockstep.sh`: PASS (23 runs).
- **Depth:** no stops 34.2 -> 26.5 (-23%), abc 42.8 -> 36.2 (-15%), abc9
  31.6 -> 27.2 (-14%); the fetch address (E -> F) 31.7 -> 23.5, E -> R / S
  34.2 -> 25.1, E -> bench 33.7 -> 24.8.
- **Fmax:** no stops 8.43 -> 11.21 (+33%); abc9 9.73 -> 9.57 (noise: the
  stop cone sets that build's clock).

Proposals not made (each changes more than one rule or the bench):
- P1: rule 21 (b) from flags: S's watch compared, the cycle before, with
  the registers the flow has written so far, so that at the eop only the
  eop word's own destination fields (DSTF / ADF, no word scopes) are
  tested. Thesis p. 127's interlock flags are this.
- P2: `track` reads `cellW` on port 0 when `chainEnd` takes the bundle
  (#17); behaviour unchanged by rule 21 (b), but it needs its own
  injection.
- P3: `endNow` keeps R04 and the write flag and the boundary computes the
  next pc from them the cycle after (#18), at no cycle cost if `fetch`
  computes it combinationally from the two registers.
- P4: a 1-bit `mdr` in `Pend` (#5), to drop the structural answer -> MAR
  path.
- The stop cone (all steps): hardware has no stops. If the fit ever goes
  to the board, `--nostop` is the build to place.

## The CU's Harvard step (2026-12-26)

The I-cache served beside the D-cache over a shared main memory
(`f5_cu.md` "Harvard", owner's "yes" of 2026-12-25), measured against
master 307337d8 (F1) with the same flow, seeds 1-4 each: master gave F1's
row above to the digit (9.38, 10.05, 9.34, 9.52; no stops 10.46, 11.29,
11.49, 11.59), so the F1 row is its baseline. The fit's CU is the stand-in:
`kl1_fit_src.py` now keeps `PimKl1FitParts.bsv`'s HARVARD lines for a tree
whose `mkPimCU` has the I-cache beside the D-cache, where `mkFitCu`'s I
port reads its own copy of the test memory and `srvI` fires in the cycle
`srvD` or `srvS` does (ONEPORT lines, the one-port order, otherwise).

- Fmax, the rule's measure (no stops): 11.21 -> 11.49 MHz (+2.5%); abc9
  9.57 -> 10.49 MHz (+9.6%). Not lengthened.
- Cycles: 2.087 -> 2.041 a microinstruction (-2.2%, the whole counted
  boot). ns a microinstruction: no stops 186 -> 178, abc9 218 -> 195.
- Depth: abc9 27.2 / 20 -> 28.8 / 27, no stops 26.5 / 25 -> 27.3 / 24,
  abc 36.2 / 22 -> 35.9 / 22. The deepest paths are inside the PU (F -> E,
  E -> R / S, E -> E), which the step does not touch; the paths into and
  out of the CU are not the deepest: abc9 F -> CU 27.4, CU -> E 27.1,
  E -> CU 26.5 (master: F -> CU 27.2, E -> CU 27.1, CU -> CU 27.1, its
  deepest); no stops the CU's deepest inputs are bench / R / S -> CU 17.9
  (master D -> CU 20.9). The small depth rise elsewhere moves with abc's
  mapping of the whole netlist (Fmax rose at the same time); no CU path
  got longer.
- Size: LUT4 58,801 -> 58,357, FF 12,137 -> 12,156 (the stand-in's second
  memory copy is LUT RAM: TRELLIS_DPR16X4 176 -> 352).
- The stand-in still has no tag compare (`f5_timing.md` "The CU"), so the
  real CU's two compares are not in this fit; `f5_cu.md` "The same-cycle
  paths" gives the structural reading (one queue mux level less on each
  side, the times precomputed from registers).

## P1 and P3 (2026-12-26): the decision

The owner's plan ("Owner decision" above): try P1 and P3 and keep the eop
chain if the no-stops Fmax comes within 10% of step 2's (13.00 MHz, so
11.70 MHz or more), else drop it; either way the result must have the best
time a microinstruction of the options measured.

**P1: rule 21 (b) from flags** (`bsv/PimKl1Pu.bsv` `fieldWrites`, doE).
The eop word's own writes are no longer taken from `commit`'s register
writes (`res.regw`, after decode and the word scopes) and its memory write
from `q.memw` (the address phase 2 forms). Instead:
- the registers it may write, from its fields and registers only: DSTF
  (with WRBF: R(d) or R(10 | EM1); without: A[rfar] and R06, R(10 | EM1),
  A[op / x / y / z] from IR, R(d)), MCF 10 / 20 / 30 (R03, R02, R01), the
  S1 / S2 '++ rfar' step (R06): ANDed with S's watch (`wA`, `wR`);
- the cell, from CCF (10-17 by MAR1 / MAR2, 1b by MAR2) and MAR as it is (a
  register) against the watch's cells and the bundle's two.
INFERENCE: these are the A stage's interlock flags of thesis p. 127 (a flag
per RF entry, set through the instruction's LKF field, CITED) for the eop
word's own cycle; the earlier words' writes were already flags (`track`, the
cycle after, row 16). OURS: a superset where a word scope picks between two
names (SEL_D_LOW_R_WORDS, SPECIAL_DST_WORDS, MCF_30_SR_WORDS,
ECR_WRITE_WORDS, TIMER_HIGH_WORDS: both readings count), so an offer the old
test refused stays refused.

**P3: the end's pc the cycle after** (`bsv/PimKl1MachineTb.bsv` `endNow`,
`pcB`). An eop word that takes no offer leaves R04 as it wrote it, whether
it wrote it, and pc + 1 (from pc, a register) in registers (`endR04`,
`endWr4`, `endPc1`); the next pc (`routine_check.held_npc`) is formed from
them the cycle after by `pcB`, which every reader of pc at the boundary
uses, and E's start (`startE`) folds it into pc, so in a run pc is the
register again (`offerS` reads pc). The count and the npc event test only
R04's kind (`pv('h26, pc + 1)` is a KVal too, so the old test was the kind
test). INFERENCE: the A stage takes R04 the cycle after the eop (thesis p.
127: PC has no interlock flag). No cycle moves: the boundary waits for S at
least that cycle (fetchGo needs S done), and pcB is a mux of registers.

**What they cost: no cycle.** The counted whole boot (`run_pu_machine.sh
--counted --check`, private checkpoint set): PASS at all 229 checkpoints
and the stop, 200,226,415 instructions, 1,094,520,003 microinstructions,
2,233,873,504 Bluesim cycles (2.041 a microinstruction), and every count of
the run equal to master's to the unit (master's own `--check` run on the
same day gives the same line; `f5_machine.PIPE5_SEEN`): 17,119,113 eop words
took S's set-up, 13,038,198 another next address, 10,635,213 a write R / S
read. So the superset refuses no offer the old test took, and P3 moves no
cycle, as designed. The bounded check's two stretches equal their pins
(`CU_BOUNDED` unchanged). The options below were compared in plain
`--counted` runs (no `--check`, so no stop at the checkpoints), which give
a slightly different cycle count for the same code: master 2,234,915,068
and P1 + P3 2,234,915,068 (equal again), the chain dropped 2,334,030,920,
no chain with the end kept 2,250,624,044; the table scales the last two by
their ratio to master's plain run.

**Depth** (no stops): 27.3 / 24 -> 24.9 / 24. The deepest paths are E's
own word (E -> E, E -> F, F -> E, 24.8-24.9), as in the no-chain build
(24.5); E -> R / S 23.9, E -> bench 23.8. A first P3 (pcB read by `offerS`
in the run, and pc + 1 formed at the boundary) put pcB in front of the
boundary's whole logic: bench (pc) -> CU 26.0, the deepest path; folding at
E's start and registering pc + 1 removed it (bench -> CU 24.5). abc9 28.8 ->
30.0, abc 35.9 -> 41.5 (the stop cone sets those builds; within the mapping
noise seen before, `Verdict`).

**The options, no stops** (ns a microinstruction = cycles / mean Fmax; four
seeds as the rule asks, and eight for the two close ones):

| Option | Cycles / µinstr | Fmax, seeds 1-4 | ns | Fmax, seeds 1-8 | ns |
|---|---|---|---|---|---|
| step 2, 5ce79a0c (before F1 and Harvard: not an option on this tree) | 2.169 | 13.00 | 167 | - | - |
| master 35c2291f (= adee8b46's netlist: master changed no PU file) | 2.041 | 11.49 | 178 | - | - |
| **P1 + P3 (kept)** | **2.041** | **11.68** | **175** | **11.80** | **173** |
| chain dropped (`offerS` off) | 2.132 | 12.16 | 175 | 12.23 | 174 |
| no chain, end in the eop cycle | 2.055 | 10.49 | 196 | - | - |

**Decision: keep step 3 with P1 and P3.** P1 + P3 has the best time a
microinstruction of the options measured on this tree (175 ns against the
dropped chain's 175.4 at four seeds; 173 against 174 at eight). Against the
10% gate it is on the line: 11.68 MHz at four seeds, 0.02 MHz under 11.70;
11.80 at eight, over it. The two clauses of the rule do not disagree at
eight seeds; at four they part by 0.2%, inside the 5-10% seed noise, and the
binding clause (the best ns) picks P1 + P3. The gap to the chain-dropped
machine (4% in Fmax, the same ns) is the cost of the chain's own muxes
(`doChain`'s load over E's registers, `ch` into F's address); step 2's 13.00
was measured before F1 and the Harvard step, and its 167 ns is not on offer
here: the same boundary on this tree gives 174-175 ns. The third option
(no chain, the end kept in the eop cycle) is the slowest: its depth is not
reported (one build), its Fmax 10.5 MHz.

## The split of R and S (2026-12-27): the decision

R and S as two modules, each with its own latch (`f5_pipeline.md` "The
split"), judged by the owner's rule: the no-stops Fmax critical path may not
grow by more than 10% unless the cycles pay for it, against the base
measured with the same tools.

**Tools.** A cloud machine: bsc 2026.01 (build 9bd39e6f), Yosys 0.51+17
(oss-cad-suite 2025-03-13), nextpnr-ecp5 0.6 (Ubuntu 0.6-3build5). Near the
versions in "Method", not the same builds, so 7ff66f01 was measured again:
11.86 MHz at seeds 1-4 (recorded above: 11.68), depth 26.7 (24.9), LUT4
55,424 (55,886). Compare the split only with that row. This nextpnr stops on
Yosys's `$scopeinfo` cells (names of flattened modules, no logic);
`run_kl1_fit.sh` now deletes them.

| No stops | base 7ff66f01 | split ef95d356 | change |
|---|---|---|---|
| Bluesim cycles, the counted boot | 2,233,873,504 | 2,101,497,746 | -5.9% |
| cycles a microinstruction | 2.041 | 1.920 | |
| Fmax, seeds 1-4 (mean) | 11.66, 12.07, 12.61, 11.11 (11.86) | 12.56, 11.71, 11.58, 11.91 (11.94) | +0.7% |
| Fmax, seeds 5-8 | 11.68, 11.74, 12.56, 11.64 | 12.47, 12.26, 11.71, 12.03 | |
| Fmax, 8 seeds (mean) | 11.88 | 12.03 | +1.2% |
| ns a microinstruction, 4 seeds (8) | 172 (172) | 161 (160) | -6.5% (-7.1%) |
| depth, cost / levels | 26.7 / 24 | 23.8 / 22 | -11% |
| LUT4 / FF / DP16KD | 55,424 / 12,147 / 118 | 65,033 / 13,834 / 120 | +17% / +14% / +2 |

**Decision: kept.** The clock is not lengthened (the +1% is inside the seed
spread: read it as equal), so the rule does not need the cycle gain, which
is all won: 172 -> 161 ns.

What it costs is area: 9,600 LUT4 (65,033 of the 85F's 83,640). By the
source it should be R's result latch, the second watch and the muxes between
them (not measured piece by piece).

The deepest paths now: the bench's `endR04` (P3's register) through the
boundary into S's watch (`m_endR04 -> m_ss_w_hzI`), 23.8 / 19, and E's own
word (WCS -> MDR / MAR), 23.8 / 22.

Two choices measured on the way (first 1,000,000 instructions, untraced;
base 11,700,786 cycles):

| Variant | Cycles | Fmax no stops |
|---|---|---|
| S takes R's bundle the cycle after E took the one before (abd75654) | 11,144,288 | 11.21, 11.27, 11.12, 11.39 (11.25) |
| ... in that cycle (kept) | 11,065,647 | seeds 1-2: 12.98, 12.62 (68,912 LUT4: the register read built twice) |
| ... and one register-read circuit for R's bundle and S's re-read (kept: ef95d356) | 11,065,647 | the table above |
| ... but S's bundle read again only after E's end (not fitted) | 11,157,398 | - |

The first row was slower in the fit though it has less same-cycle logic: a
sign of how much one netlist's mapping moves the estimate (5-10%).

Not measured here: the abc9 and abc builds with the stops in (the rule is on
the no-stops build).

## Reproduce

```
bsv/run_kl1_fit.sh                         # this tree: bsc, yosys, paths, nextpnr seed 1
bsv/run_kl1_fit.sh --rev 5ce79a0c          # another commit (git archive, its own tables)
KL1_FIT_SEED=2 bsv/run_kl1_fit.sh --pnr    # another placement seed of the last build
KL1_FIT_NOSTOP=1 bsv/run_kl1_fit.sh        # the no-stops build (build/kl1_fit/tree-nostop)
KL1_FIT_ABC=1 bsv/run_kl1_fit.sh --no-pnr  # the abc (-noabc9) mapping (tree-abc)
python3 bsv/kl1_fit_paths.py build/kl1_fit/tree/kl1_fit_top.json --path 'm_ss_hzI$'
```

About 6 min of bsc, 3 min of yosys and 7 min of placement a build on this
machine under load. The netlists hold held words: `build/kl1_fit` is
gitignored; delete `build/kl1_fit/<rev>*` when done (a `--rev` tree with its
builds takes a few hundred MB).
