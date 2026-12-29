# The PSI-III processor: structure and timing, for the Bluespec model

Gap G4 of `gaps_plan_2026-12-27.md`, stage 1 (2026-12-27). What the
Bluespec PSI-III (`bsv/Psi3*.bsv`) is built from: the held control store
as `ref/psi3` decodes and runs it, and the design papers. The target is
the owner's rule for the PIM/m: the same structure and the same cycle
timing as the real machine.

**The one fact that carries most of this page.** The PSI-III CPU and the
PIM/m processing element are one chip set. TM-862: "PU has capability to
execute two different type logic programming languages, KL1 for PIM/m and
ESP for the AI workstation". M92 p. 432: PSI/UX's CPU kernel is the
PIM/m PE's. So `pimm_pipeline_spec.md`, the specification already drawn
from the same papers, holds here row for row, and this page does not
repeat it. It says which of its rows the PSI-III takes, what differs on
the KL0 side, and what is not known.

**Labels**: CITED (a paper says it), HELD (read or executed from the held
control stores), INFERENCE (our reasoning, given), OURS (a modelling
choice with no source). **[III]** marks a source about the PSI-III itself
(Nakashima's 1991 thesis), **[m]** one about the PIM/m or the shared chips.
"PS n.m" is row n.m of `pimm_pipeline_spec.md`, which gives the page and
the printed words.

**How the papers were read for this page.** Not again: this clone does not
hold the thesis, the Giho issues, TM-858 or TM-862 (`nonlocal/lit/` is
disk only). The pages cited are those the repository's own readings give:
`psi_microword.md` §3 (thesis pp. 119-150, read 2026-11-23) and
`pimm_pipeline_spec.md` (2026-12-25, from page images). M92 is in git
(`FGCS92_Volume_1.pdf`). The HELD rows were run for this page.

## 1. The parts

| Part | What | Label | Source |
|---|---|---|---|
| PU | the five-stage pipeline D A R S E on one chip, about 380 K transistors, 0.8 um CMOS | CITED [III] | thesis p. 124 |
| CU | both caches' control, the TLBs, the trail buffer and main memory control on one chip; the D-cache data array is outside it | CITED [III] | thesis p. 123 |
| WCS | 32 Kw x 64 bits, off-chip fast SRAM, one word read every cycle | CITED [III][m] | thesis p. 124; PS 4.1 |
| FPP, I/O bus, timer | outside the PU; the FPP does multiply and divide of floats | CITED [III] | thesis p. 130 |
| Main memory | up to 64 Mw, 32-bit physical address | CITED [III] | thesis p. 123 |
| Decode table | 512 entries, a cache of 1,024 opcodes: KL0 0-511, KL1 512-1023, a KL0/KL1 flag each | CITED [III] | thesis p. 125 |

The held images: `syspsi` (the WCS, 32 Kw), `sysidat` (the decode table)
and `sysinit` (the tag tables; KL0's TGT at 5280, column 7 - TDPF), all in
`psdpim.tar.Z`. KL0's code lies below 6800; the words from 6800 up are the
ones the KL1 firmware shares (HELD; `ref/psi3/README.md`).

## 2. Registers

| Register | Size | Label | In the model |
|---|---|---|---|
| RF, the argument registers A | 32 w | CITED [III] Fig. 3-21 p. 126 | `an` 0-31 |
| WR | 32 w (control, scratch) | CITED [III] same | `R00`-`R1f` and `W00`-`W1f`: see below |
| phase 2: XR, YR, MAR1/2, MDR1/2 | 1 w each | CITED [III] same; MAR1/2 reach AS1 only (p. 130) | `wr` |
| COND, ALF, SW, TDAR, JR | flags and small registers | CITED [III] same | the sequencer |
| TGT | 512 entries (8 columns x 64 tags) | CITED [III] size; HELD contents | the tag RAM |
| MSTK | 32 x 16 bits | CITED [m][III] PS 4.7 | the micro stack |
| LC, PC, G, S, IR, DR | | CITED [III] same | LC is R03, PC's successor R04, G R02, S R01 (HELD names, rassy) |

**Not resolved: how many WR words there are.** The figure gives RF 32 w and
WR 32 w, and names G, S, LC and PC apart. The held words address two banks
of 32 besides A: WRBF clear, selects 10-1f, and WRBF set, selects 10-1f, are
different registers in every run (R12 the choice point, W10 the exception
code). Selects 00-0f name the control registers either way. So 16 + 16 WR
words and up to 16 named registers fits the figure's 32 (INFERENCE). The
model keeps ref/pu's two files of 32 (OURS); no held word tells W00-W0f
from R00-R0f.

A word is 40 bits: 8 of tag, 32 of value (CITED [m] TM-858's title; the
thesis prints no PSI-III word format). KL0's tags are 6 bits and the MRB
bit is KL1's (HELD: EM1 and EMO2 are 6 bits).

## 3. The microword

The layout is thesis Fig. 3-25 (p. 143), table and bit positions in
`psi_microword.md` §3. `asm/mekbn.py` reads it, and the held `rassy`
disassembler's own names settle the values. The Bluespec takes the fields
from `PimKl1Pu.bsv`, because it is the same word on the same chip.

What the values do on KL0 code is `ref/pu/pu.py`'s rules, with the readings
`ref/psi3/kl0_count.py` found the KL0 words need. There are two sets of
them in `ref/psi3`:

- `kl0_pu.py` takes ref/pu's word-scoped rules one syspsi address at a time;
- `kl0_count.py` (`install_rules`) takes each of them for every word.

**The Bluespec implements the second** (one PU has one rule). Checked before
building it, on all 3,352 census samples (11,681 executed words): every
sample is equal under both, and the only record that differs is a marker.
After `CCF 0f` (cancel) `kl0_pu` calls MAR2 and MDR2 unknown, and
`kl0_count` keeps them (words 1138 and 1143, 15 samples). HELD.

The readings that differ from the KL1 PU's (each is `kl0_count.py`'s, where
its evidence is):

| Field | KL0 reading | Label |
|---|---|---|
| CNDF 1 | the carry of the word's add or subtract, at every word | INFERENCE |
| CNDF 4 | the two ALU inputs' tags are equal | INFERENCE |
| CNDF 5 on a compare | tag and value both equal | INFERENCE |
| CNDF in a JMPF 1 word | forms its condition or TDAR when the word ends or returns; in a jump it is the target's low four bits | INFERENCE (decision F6-5) |
| CNDF 7 EM1 2c / 2d | the dereference code: 0 the tag EM2, 1 other, 2 ref, 3 ref with the low bit | INFERENCE |
| CCF 05 06 07 | undo, reset_TRB, read_TRB_top mdr1 | HELD names; the codes PRINTED for the PIM/m CU (TR-709 Table 1, PDF p. 24: 05 undo, 06 reset_TRB, 07 read_TRBAR), shared by INFERENCE (PS §8) |
| CCF 18-1b | unify_write: write, and push the trail buffer | HELD names; for 18 the write plus an unconditional push of the address PRINTED for the PIM/m CU (TR-709 PDF p. 16), shared by INFERENCE; 19-1b have no row in TR-709 |
| CCF 0f | cancel; MAR2 and MDR2 kept | INFERENCE |
| MCF 0a / 02 with key 1f, 1e | set and reset COL; set the write mode | HELD names |
| MCF 17 / 1a | -- lc, and 17 also resets SUSPF | HELD (rassy's two-field key) |
| ALF 2 EM2 10 | value_to_tag: the tag is the input's value, the value the destination's old one | HELD (18c3, 26a0) |
| S1 select 0 | DR | HELD names |
| S1 select e, EM1 1 | the mask of the argument registers in use (R0e) | INFERENCE |

**FINDING G4-1.** `kl0_count` takes ref/pu's load_jr (a JMPF 1 word whose EM3
is f sets jr and does not jump) at every word. Its test also takes in JMPF 9,
the conditional long call, when the called address ends in f. There are seven
such words in syspsi: 04d5 2190 2212 48da 4f0c 52af 74a2. The addresses they
name are routines: 691f, 786f and 534f are called by other words as well. So
they are calls (HELD). A run reaches one of them, 2212 (in the freeze and melt job), 28 times, always
with COND false. There ref/psi3 writes 2270 into jr, where the call is simply
not taken; with COND true it would skip the call. The Bluespec keeps the call.
ref/psi3 was not changed; the comparison declares and counts these words.

## 4. The pipeline

| Item | Specification | Label |
|---|---|---|
| Stages | D decode, A address calculation (and instruction fetch), R operand read, S set-up, E execute; A, R and S by the decode entry's nano-code, E by microcode | CITED [III] thesis pp. 121, 125; PS §2 |
| Cycle | 60 ns | CITED [III] thesis p. 123. The PIM/m papers print 65 ns as the worst case (PS §10); counts here are in cycles |
| E | one microinstruction a cycle. Phase 1 moves RF, WR, IR or DR over S1 and S2 into the phase-2 registers. Phase 2 takes the phase-2 registers through the ALU to DST. The two run at once, each on the state at the start of the cycle | CITED [III]; the last clause INFERENCE (PS 3.1, 3.1a). HELD support: every executed word reads the registers as the word before left them |
| Branch | COND is formed in one word and tested in the next. The next address and the WCS read share a cycle. No delay slot, prediction or bubble | CITED [III] thesis pp. 130-132; PS 4.4, 4.9 |
| Tag branch | case_tag_setup: TGT by the MDR tag into TDAR. case_branch, in a later word: TDAR ORed into the base | CITED [III] thesis p. 133 |
| Instruction boundary | the eop word's cycle is also the next instruction's set-up and entry fetch: no cycle lost | INFERENCE (PS 6.5) |
| Dereference | in S, 2 cycles a pointer | CITED [III] thesis pp. 137-138 |
| Write then read ahead | a match detector in S flushes the pipeline | CITED [III] thesis p. 131; PS 5.4 |
| Register interlock | flags in A, set by the nano field LKF | CITED [III] thesis p. 127; PS 5.1 |
| I and D cache | 1 Kw and 4 Kw, direct mapped, 4-word blocks, reached at the same time | CITED [III] sizes, thesis p. 123; [m] blocks, PS 8.3, 8.4 |
| TLB | 64 entries each for I and D, 2 ways; 3-bit process id; a miss is a micro-trap | CITED [III] thesis pp. 123, 141 |

## 5. What KL0 needs that KL1 does not

| Item | Specification | Label |
|---|---|---|
| Trail buffer (TRB) | in the CU, a stack over the top of the trail: a binding write pushes the address; undo pops and resets a cell | CITED [III][m] PS 8.6 |
| Its size | 16 entries x 32 bits (thesis p. 123, PSI-III; TR-709 PDF p. 26 Table 3, the PIM/m CU, and TR-799) against 32 entries (Giho91, PIM/m) | conflict, leaning to 16 (PS §10). HELD, measured on `kl0_count`'s runs: the counted SIMPOS boot never holds more than 10, which fits either; one method of the held census holds 1,818, so a full buffer must be handled somehow |
| What an entry holds, what undo writes | the cell's address only; undo writes {lundf, address} in the local stack (c0000000 up to the trail), {gundf, address} elsewhere (`kl0_count.trb_reset_word`, `Psi3MBox.trbResetWord`, since 2026-12-29) | the address entry PRINTED for the PIM/m CU, shared by INFERENCE: TR-709 PDF p. 26 "16 entry x 32 bit" leaves no room for a 40-bit word, and PDF p. 10 "the address data pops to the address bus from TRBDR, and the variable is reset by the address data"; PDF p. 15, undo: "data and address buses input data to" the D-cache. The tag: INFERENCE. No PU register holds it at the held undo words 08c7-08c9: their MDR select picks MDR1, which holds 08c4's read_TRBAR count, and MDR2 holds whatever came before (measured over `kl0_count --check`'s 1,805 undos, 2026-12-29). The rule gives back the old word at every one of those undos (a shadow probe kept the old word beside each address: 0 mismatches); it differs from the earlier OURS model (the old word stored) only for a cell whose old word was not an unbound variable of its own address: 22 such unify_writes in those runs, none undone. Injection `trb_reset_gundf` (kl0_count and Psi3MBox) |
| Read / write mode (MODE_A) | a flag S sets from A's tag (nano MDF 1), or to write (MDF 2); LNF 1 with it ORs 4 into the start address | CITED [III] the flag, thesis pp. 128, 137; the codes INFERENCE |
| Shallow backtrack mode | COL; MDF 3 clears it; it also changes the start address | CITED [III] that a mode does so (thesis p. 127); the codes INFERENCE |
| Process-local memory | 80000000 and up belongs to the running process; the change of process is chgPROC, held microcode | INFERENCE; the switch HELD |

The S stage's set-up per instruction (which register goes to which MDR or
MAR) is `kl0_count.sstage`'s, from the nano fields and the first held words
of each routine (INFERENCE). On the Bluespec side it is still the harness's:
see §7.

## 6. Checks the papers offer

| Check | PSI-III | Label |
|---|---|---|
| get_list steps: list; ref to list; ref to undef without trail; with trail | 1; 1; 2; 3 | CITED [III] thesis Table 3-6 p. 136 |
| append, one step of the recursive clause | 13 cycles (TM-862, IPSJ118810) or 11 (TR-799) | CITED [m] PS §9, §10 |
| the same as speed | 1,515 KLIPS (thesis) against 1,282 (TM-862); 60 ns x 11 = 1,515 and 60 ns x 13 = 1,282, so the two pairs agree | CITED; the arithmetic ours |

HELD: the lundf arm of get_list on an unbound register is 002c 0032 and,
trailed, 0033: 2 and 3 words, the printed 2 and 3.

## 7. The Bluespec, and how far it follows

| Unit | Module | State |
|---|---|---|
| F, the microinstruction fetch | `mkPsi3Fetch` (`Psi3Pu.bsv`) | a word a cycle; the next address and the WCS read in one cycle (§4) |
| Registers | `mkPsi3Regs` (`Psi3Pu.bsv`) | R, W, A, the phase-2 registers, the special registers, the flags, the ALF latch |
| E phase 1 | `mkPsi3Phase1` | the S1 and S2 buses, DR |
| E phase 2 | `mkPsi3Phase2`, `mkPsi3Alu` | the ALU, ADF and DSTF, MCF, the CCF request |
| Sequencer | `mkPsi3Seq` | COND, TDAR, the micro stack, the next address |
| Memory | `mkPsi3MBox` | the split-phase port, with the trail buffer |
| D, A, R, S | not built | the harness gives E the set-up between instructions, as rung U4a did for the PIM/m. `PimKl1Machine.bsv` is the pattern, `kl0_count.sstage` the rules |
| CU, TLB | not built | a flat memory that answers in one cycle. `PimKl1Cu.bsv` has the caches' sizes |

Both phases are combinational within one cycle, as in the PIM/m model (PS
3.1a), so E runs a word a cycle: the counted boot is 347,909 words in 347,944
cycles, the 35 being reads that an instruction's last word issues. The cycles
between instructions are the harness's and mean nothing: no speed can be read
from this model yet, and §6's cycle checks wait for D, A, R and S.

The lockstep, its coverage and its injections: `../ref/psi3/README.md`
"The Bluespec PU (G4)".

## 8. Unknown, and how each is inferred

1. The PSI-III word format (tag bits and their use): never printed. Taken as
   8 + 32 from TM-858 and the held stamps. INFERENCE.
2. The WR file's size against the figure (§2). INFERENCE.
3. The trail buffer: 16 or 32 entries; what happens when it is full. The
   model has 2,048 entries and stops loudly when full (OURS). Address-only
   entries are settled (TR-709, §5); the reset word's tag is INFERENCE.
   TR-709 Table 2's misc command 09 (pop / push TRB by exec_misc_read /
   _write) is how a full buffer could be spilled: syspsi sets MCR 09
   statically at 68f7 (68f4's EM1; then 68f8 exec_misc_read, in the store of
   a shallow frame, 68f3-68f9) and 7ae7; neither is executed in
   `kl0_count --check`'s runs, and the model reads 68f8 as a plain read
   (OURS). Not decided.
4. The code values of the nano fields (ACF, OS1F, OS2F, ODSF, MDF, LNF, LKF,
   IFF): the thesis gives functions, no codes. `sysidat.py` and
   `kl0_count.sstage` infer them entry by entry from the first held words.
   LKF and IFF are not decoded at all.
5. Cycles never printed: a flush and refetch, a D-cache hit, a block load, a
   TLB miss, and R against E on the D port (PS §11). A hit is taken as one
   cycle. INFERENCE.
6. Whether words run on under a read miss (the CCF codes wait_mdr1 and
   wait_mdr2 say some do). The model waits at the next word, as the PIM/m
   one does by the owner's decision of 2026-12-24.
7. CCF 0e, 1d, 1f (the misc unit) in chgPROC: read as the address
   translation's purge, no effect in the model. INFERENCE.
8. JMPF 1 with EM 7fff (4642, in crePROC): not decoded; both models stop.
9. Special registers 18-1a are indexed by EM bits 7-4 in chgPROC (eight
   entries); one register each in both models. Not modelled.
10. DBGF: a breakpoint or a counter (CITED [III] p. 143), no data-path
    effect. The two words that run with it set (0452, 0456) run as if clear.
