# F5 CU: the PIM/m memory unit under the Bluespec PU

Plan: `../../../docs/pu_fast_plan.md` F5. Owner, 2026-12-20: "Our bluespec
processor should be identical to the original pim/m", in structure and in
cycle timing; the CU first, then the PU pipeline (D/A/R/S/E). The machine
around the PU: `f5_machine.md`.

## What was built (2026-12-22)

`bsv/PimKl1Cu.bsv` `mkPimCU`: an I-cache and a D-cache, direct-mapped, over
main memory (the C store of `bsv/PimKl1PuMem.c`, now behind the CU only).

- `PuMemPort` (in `PimKl1Pu.bsv`): split-phase, `req(MemReq)` / `resp`.
  A read is answered in order; a write (or write_stack) is not answered.
- `mkKl1Pu#(PuMemPort)`: the E stage sends its read when the word is sure to
  commit (`doSeq`) and its commit waits in `RdWait` for the answer; its
  write is a request at the commit. The microinstruction stream is
  unchanged: one read or one write per word, as before.
- `mkSStage#(PimCU, Kl1Pu)`: the D stage reads the instruction cell and the
  instruction's second cell (dpt_ir) on the I port; the dereference walk and
  a constant's cell (`FLabelCell`) on the D port. A walk step now reads only
  when it follows a pointer (it read and ignored a cell before).
- The E-stage bench (`PimKl1PuTb.bsv`, U4a lockstep) keeps the flat store,
  through `mkPuMemFlat` (every read answered the next cycle).
- The machine bench (`PimKl1MachineTb.bsv`): before each event to the driver
  the D-cache is flushed (dirty lines stored back, kept valid); after GO the
  cells the driver wrote (`pu_mem_write_dev`, `PimKl1Bridge.c` command 2)
  drop the lines holding them; a memory loaded whole drops every line and
  clears the counts. The idle test at instruction boundaries peeks the cell
  (no effect on the caches). `f5_machine.py` reads the counts (script op
  `26`) and prints them per checkpoint and for the run.

## Parameters

Labels as `pim/tools/agent_rules.md`. "Thesis" is Nakashima's 1991 thesis
(`docs/nonlocal/lit/theses/kurenai_2433_168749_nakashima_D_Nakashima_Hiroshi.pdf`,
printed pages; read from the page images); M92, OV92, TR659 as
`docs/pim_architecture.md`.

| Parameter | Model | Label | Source |
|---|---|---|---|
| I-cache size | 1 K words of 40 bits | CITED | M92 p. 426, Fig. 2 |
| D-cache size | 4 K words of 40 bits | CITED | M92 p. 426, Fig. 2 |
| Mapping | direct-mapped, both | CITED | TR659 p. 7 Table 4; OV92 p. 63 Table 4 |
| Coherence protocol | none (one PE, one CU) | CITED | TR659 / OV92 Table 4 |
| The R stage reads the D-cache | the S stage's operand reads on the D port | CITED | M92 p. 428 |
| Same CU as PSI-III | 1 K / 4 K direct-mapped, 610 K transistors, 1 um, on both | CITED (the facts); that it is one design is INFERENCE | M92 p. 426; thesis p. 123 |
| Separate I and D ports (Harvard) | two ports, two arrays; since 2026-12-25 served in the same cycle ("Harvard" below) | CITED, PSI-III and PIM/m | thesis p. 121 (「命令キャッシュとデータ・キャッシュを分離して、並行にアクセスすることを可能とする」), p. 123, p. 142; Giho 65(6) p. 606 (「命令キャッシュとデータキャッシュが同時にアクセスされることもあり」); Giho91 Fig. 8 (separate blocks, their own comparators and READY lines), as `docs/pimm_pipeline_spec.md` 8.1 |
| Index | the low address bits: I a[9:2], D a[11:2]; tag the rest | INFERENCE | thesis p. 123 says direct mapping only; PSI-II's directory held the page-map address, equal to the physical one but for stack grey pages (pp. 110-111). The I-cache's 256-word and the D-cache's 1 Kw tag memories (Giho91 pp. 108-109) fit one tag a 4-word block |
| TLB | not modelled: the addresses are physical | CITED that both caches have one (not modelled) | each cache has a 2-set, 64-entry TLB (Giho91 pp. 108-109 (1160-1161); thesis p. 123); an earlier version of this row said "PIM/m has no TLB in M92", which was wrong: M92 is silent, Giho91 gives them |
| Line size | 4 words | CITED | PIM/m: 「4ワード/blockのダイレクトマッピング方式」 for the I-cache and 4 words a block for the D-cache (Giho91 pp. 108-109 (1160-1161); `docs/pimm_pipeline_spec.md` 8.3, 8.4). Before that reading it was INFERENCE from PSI-I: 「ライン・サイズは4wであり」 (thesis p. 72, p. 211). The held microcode agrees: new_module's misc commands 1edc-1ede (clear_D_Cache, MCR 02: TR-709 Table 2, a per-line command by its definition) step over the module's code 4 words a command ((length + 2) >> 2 commands, `pu.py` MISC_NOP_WORDS note, F4 twenty-fourth milestone), a per-line operation if the line is 4 words |
| Write policy | store back (write back), write allocate | INFERENCE (a "Write Back" block in Giho91 Fig. 8 is a figure label only: its policy and timing are not given) | PSI-I chose Store Back (p. 72; Store Through simulated 5% slower, p. 210); PSI-II re-confirmed it (p. 213, Fig. 5-14); PSI-III not stated. OV92 p. 63's "write-back" sentence is about the other PIMs' coherent caches (pim_architecture.md §6) and is not used |
| write_stack (CCF 16, 17) | at a line's first word: the line allocated with no block load; elsewhere a plain write | INFERENCE | the held rassy names `write_stack ++ mar1 mdr1`, `write_stack ++ mar2 mdr2` (HELD-SOURCE, `pu.py` CCF_RASSY); the rule is PSI-II's: 「write-stackのアドレスがキャッシュ・ラインの境界でなければ、通常の書込とみなす」 (thesis p. 111); PSI-III keeps PSI-II object code (p. 121). Tested on the held boot: its 1,436 reads of a word such a line left unwritten change nothing when they get the array's old word (`cu_stack_part_off`, all 230 stretches); the whole-line store-back changes 16 cells and no register or stop by instruction 100,000 (`cu_stack_garbage`, its first stretch), which the bench's per-word valid bits keep equal to ref/pu's |
| Block load (a miss) | 15 machine cycles before the word is answered | INFERENCE | PSI-II: 6 cycles (thesis p. 214's (1 - hit) x 6 x frequency); PSI-III: "block-load cycles grow in inverse proportion to the machine cycle, 2.5-3 times PSI-II's" (p. 215), 15-18; PIM/m: memory access time "not greatly evolved from Multi-PSI/v2" (M92 p. 433); 6 x 155 ns / 65 ns = 14.3, rounded up |
| Victim store-back | after the block load, 15 cycles more before the CU serves the next request (the read is answered first) | INFERENCE | PSI-I: 「ブロック・ロードをストア・バックに先行して行う」 (p. 73); its cycles are not given anywhere: OURS that they equal a block load |
| Load through (the read resumes at the word's arrival) | not modelled: the word is answered after the whole block load | OURS | PSI-I has it (p. 73); not stated for PSI-II / PSI-III |
| A write miss | the microinstruction goes on; the D-cache is busy for the block load (since 2026-12-25 the D-cache alone, not the I-cache: H2) | INFERENCE | PSI-I: a miss stops the microinstruction only at the use of the data or the next memory access (pp. 72-73) |
| A read | the commit waits for the answer (the PU is not pipelined yet) | OURS | the held CCF codes `wait_mdr1`, `wait_mdr2`, `wait` (HELD-SOURCE, rassy ccf/2) show that the hardware lets a read run under later words; that is the pipeline milestone's |
| Hit | answered the next cycle (1 machine cycle) | INFERENCE | the R stage is one stage of the 65 ns pipeline (M92 p. 428); the external D-cache data RAM (15 ns) gives "the same machine cycle as on the chip" (thesis pp. 215-216) |
| I-cache miss refill | from main memory only (since 2026-12-29; before it, through the D-cache: a word the D-cache held came from it, OURS) | INFERENCE from the held microcode (TR659 / OV92 Table 4 say only "no coherence protocol"; no source says what an I miss reads) | the held software keeps the two caches coherent itself: new_module's 1edc-1ede issue clear_D_Cache (MCR 02) over the module's code, so the I-cache refills new code from main memory ("clear_D_Cache" below). Count 18 (`i_from_dirty_d`) is the check: the I-refill words for which the D-cache held a dirty word different from main memory (the stale word the refill got) |
| clear_D_Cache (MCR 02, executed by execute_misc_write, CCF 1f) | the D line holding the address dropped, written back first if dirty; a line not held: nothing; the I-cache untouched | CITED | TR-709 PDF p. 17 (printed 16): "invalidate date of DCM according to data of address bus, if the data of the block is renewed, the data is written back to main memory"; code 00010, Table 2 (PDF p. 25); set_misc_command "set misc_command code in Command Register (MCR)" (PDF p. 15, printed 14); execute_misc_write "execute command which is set in MCR using address data from address bus and data from data bus" (PDF p. 16, printed 15) |
| MCR 03 (the long new_module's) | the D line at the address's index dropped, whatever its tag, written back first if dirty | INFERENCE | code 00011 is not in TR-709 Table 2; 1024 of them a 4-word step apart cover the 4 K-word D-cache ("clear_D_Cache" below) |
| clear_D_Cache's cycles | a dirty line: the store-back holds main memory and the D-cache for 15 cycles (as a victim's); a clean or absent line: one cycle | INFERENCE | TR-709 gives no cycles for a misc command (pp. 13-18 read); the store-back's cost is the victim row's (itself INFERENCE / OURS) |
| A D write over an I-cache line | the I line dropped | OURS | as above |
| A device's write (the driver at the idle goal) | to main memory; the lines holding the cell dropped | OURS | the devices are Python at the idle goal (owner decision 39) |
| Flush before an event | the bench stores back every dirty D line so the driver reads main memory | OURS | the bench; it changes no hit or miss, but a flushed line later leaves clean, so the timed store-backs and busy cycles are low by up to 555,562 x 15 cycles over the boot (the flushes' store-backs are counted apart) |
| Per-word valid bits in a D line | a write_stack line stores back only the words written | OURS (bench) | the hardware has none: see "write_stack's holes" |
| Cancel (CCF 0f) | no memory operation | as `pu.py` (INFERRED there) | PSI-II's cancel annuls the preceding read's exception and its block load (thesis pp. 111-112): no read is outstanding at a cancel in this model |

Not stated anywhere searched (M92 pp. 425-435, OV92 pp. 53-54 / 61-63, TR659
pp. 1-9, the thesis §3.1.6, §3.2.3, §3.2.6, §3.3.2, §3.3.5, §5.3, Giho91):
PIM/m's or PSI-III's write policy (beyond Giho91 Fig. 8's label), block-load
cycles, hit latency, an I/D coherence rule, and which cache's miss goes to
main memory first. The line size is CITED (Giho91, above).

## Harvard: the I-cache beside the D-cache (2026-12-25)

Owner, 2026-12-25: "yes" to serving the instruction-cache port alongside the
data port, as the papers say (`docs/pimm_pipeline_spec.md` 8.1, §12 B5). It
replaces the 2026-12-24 decision that kept one request a cycle, the D port
first. `mkPimCU`'s one `serve` rule now holds two caches' worth of state
and serves, each cycle, one request of the I port and one of the D-cache's
users (E, else R / S). The rules and their labels:

| # | Rule | Label | Source |
|---|---|---|---|
| H1 | The I-cache serves an I request in the same cycle as the D-cache serves E's or R / S's | CITED | thesis p. 121, p. 142 (8.2's estimate of the gain); Giho 65(6) p. 606; Giho91 Fig. 8 |
| H2 | Each cache has its own busy time and its own held answer: an I miss's block load does not hold the D-cache, nor a D miss the I-cache; a hit on one is served under the other's miss | CITED in structure (separate comparators and READY lines, Giho91 Fig. 8); the cycles are the model's (the block-load row above) | |
| H3 | Main memory (block loads and store-backs) is shared: one at a time; a miss waits until it is free (`memFree`) | INFERENCE | one main-memory interface in the CU, with its ECC, DRAM timing and the "Write Back" block (Giho91 Fig. 8, 109(1161); spec 8.5, 8.10); no source gives two memory paths |
| H4 | When both caches want main memory in the same cycle, the D-cache's miss (or store-back) goes first and the I block load follows it | INFERENCE | no source names the order. Reasons: E waits for a D read at once (`f5_pipeline.md` row 8), while D fetches the I cells ahead of their use; and it keeps the old one-port model's D-first order where the two still meet |
| H5 | The D-cache's users keep their order: E's request first, then R / S's (one D-cache request a cycle) | OURS, kept (`f5_pipeline.md` row 18) | the D-cache's one operand-address input (Giho91 Fig. 8; spec 8.9) |
| H6 | An I read and a D write to the same cell in one cycle: the I read gets the old word; the D write then drops the I line, including a line the I-cache refilled in that cycle | OURS | the I / D coherence is OURS throughout ("I-cache miss refill", "A D write over an I-cache line" above); the whole boot has no D write over an I line (count 0) |
| H7 | An I refill takes a word the D-cache holds from the D-cache as it stood before this cycle's D request | OURS | as H6 |
| H8 | The bench's operations on the D queue (snoop, flush, invalidate-all, clear counts) wait until both caches are quiet | OURS (bench) | as before, when one queue served everything |
| H9 | The I-cache's valid bits are a register (`iV`), its tags a RegFile written only by an I refill, so a refill and a D write's drop of another I line land in one cycle | OURS (the model's structure) | |

Counts added (count 20-23, `f5_machine.CU_NAMES`): `cu_dual` cycles in
which an I request and a D-cache request were both served; `cu_both_miss`
cycles in which both caches wanted main memory (H4 decided); `i_mem_wait` /
`d_mem_wait` the cycles an I / D miss waited for main memory held by the
other cache. `stall_cycles` is now the sum over the two caches of the busy
cycles beyond a request's first, a memory wait included; `wait_cycles`
counts a cycle once for each cache that was busy with a request or an
answer of its own waiting.

**The same-cycle paths** (for `f5_timing.md`). The one-port `serve` put a
three-way queue mux (E, R / S, I) in front of both tag compares. Now the
I-cache's compare reads `rqI` alone and the D-cache's a two-way mux (E,
R / S): one mux level less on each (expected shorter). Main memory's times
and the bench's counts of them are formed from registers only (`memAt`,
`atD`, `atDI`, `atDI1`, `stD`, `stI`, `stDI`, `wI`, `wD`: every sum and
difference computed before any compare); after a tag compare there is a
4-way select (H4 needs D's miss to pick I's times) and then only the
count's own add, as the one-port model had. Two paths are new: the D
write's drop of an I line (H6) also compares against the I request's tag
(a mux on the `iV` write), and the bench operations' gate (H8) reads the I
side's `iGo`, which is formed from registers and `rqI`'s notEmpty only. One
coupling is not new: the answer FIFOs' fullness is the enq's implicit
condition under `-aggressive-conditions`, so a hit's compare on either side
gates the whole rule's firing when its answer FIFO is full (an explicit
`notFull` closed a cycle in the bench's schedule, bsc G0041). The one-port
rule had the same coupling.

**The counted boot** (`bsv/run_pu_machine.sh --counted --check`,
2026-12-25, on this step's code): **PASS, equal to ref/pu at all 229
checkpoints and at the idle stop**, 200,226,415 instructions, 1,094,520,003
microinstructions, the console ending `Shell>> `; 11,425 s in the
simulator at a load of 60-90. Run again twice with the same counts to
the digit: on 499d7dd5 (the times and counts precomputed from registers,
no arithmetic after a compare) and on ade5405c (master merged, with the
critical-path agent's F1 in `PimKl1Pu.bsv`): PASS at all 229 checkpoints
and the stop. The fit (`f5_timing.md` "The CU's Harvard step"): no-stops
Fmax 11.21 -> 11.49 MHz, abc9 9.57 -> 10.49 MHz, no CU path longer.

| Count, the whole boot | Before (third pipeline step, 2026-12-25) | Harvard | Change |
|---|---|---|---|
| Bluesim cycles | 2,284,001,637 (2.087 a microinstruction) | 2,233,873,504 (2.041) | -50,128,133 (-2.2%) |
| D waits (`b_fetch`: the bench waits for D's bundle) | 416,826,374 | 382,796,466 | -34,029,908 |
| E's read stalls (`p_stall_read`) | 286,226,144 | 275,233,418 | -10,992,726 |
| E's queue stalls | 33,887,485 | 35,294,389 | +1,406,904 |
| E cycles | 1,414,633,632 | 1,405,047,810 | -9,585,822 |
| R and S not hidden (`b_setup`) | 452,541,631 | 446,029,228 | -6,512,403 |
| I hits / misses | 503,635,693 / 8,241,817 | 504,031,670 / 8,242,036 | |
| eop words that took S's set-up | 16,467,411 | 17,119,113 | +651,702 |
| cycles serving an I and a D request (`cu_dual`) | - | 52,332,772 | |
| cycles both caches wanted main memory (`cu_both_miss`, H4) | - | 63,664 | |
| main-memory waits: I / D (`i_mem_wait`, `d_mem_wait`) | - | 7,919,834 / 3,900,779 | |

Where the saving came from: most of it (34.0 M) is the I fetch no longer
waiting behind the D-cache (D's bundle ready sooner at the boundary); 11.0 M
is E's reads no longer waiting behind an I block load (a D hit is served
under an I miss); R and S, fed sooner, are 6.5 M less exposed. The shared
memory costs back 7.9 M cycles of I misses and 3.9 M of D misses waiting
for the other cache's block load or store-back, which the one-port model
had as busy cycles of the whole CU. The bounded check's two stretches,
re-pinned (`f5_machine.CU_BOUNDED`): 0-10,000 Bluesim 430,747 -> 426,329
(the first stretch is traced, a word a step, so little overlaps);
200,200,000 to the stop 594,586 -> 579,452.

## Counts

`bsv/run_pu_machine.sh --counted --check`, 2026-12-22, one run from
instruction 0 with no resume, on 57221e0e (and before it on f970cc72, with
the same counts but for the timing fix of 57221e0e): **equal to ref/pu
at all 229 checkpoints and at the idle stop** (registers, flags, every
memory cell, the devices' log), 200,226,415 instructions, 1,094,520,003
microinstructions, 219 kinds, the console ending `Good luck!`, `Shell>> `;
3189 s in the simulator at a load of 11-30 on 16 cores.

| Count, the whole boot | Value |
|---|---|
| I-cache reads: hits / misses | 393,572,368 / 6,880,462 (98.28%) |
| D-cache reads: hits / misses | 191,293,574 / 13,445,886 (93.43%); of the misses, 1,436 by instruction 200,000,000 were a write_stack line's unwritten word |
| D-cache writes: hits / misses | 128,924,842 / 3,582,264 (97.30%); of the misses 1,242,058 write_stack at a line's first word (no block load) |
| Victim store-backs | 10,732,539 (and 555,562 at the bench's flushes before an event) |
| I lines dropped by a D write | 0 |
| Lines dropped by a device's write | 4,032 (a dirty one: 0) |
| I-refill words taken from a dirty D line that differ from main memory | 0 |
| CU busy beyond a request's first cycle (block loads, store-backs), machine cycles | 477,387,653, over 740,568,025 requests |
| of which a request or an answer was waiting | 356,609,088 |
| Bluesim cycles of the machine (the bench's fetch, set-up and run states) | 9,352,568,837 |
| write_stack lines stored back with a word never written | 27,821; 2,306 of them over a cell that held a value |

For comparison: PSI-III's simulated rates for these sizes were I 94.4%,
D 99.2% (thesis p. 216, Fig. 5-16, from PSI-II traces); PSI-II measured
93.4% on instruction reads and 97.7% on data reads (p. 214, Fig. 5-14).

**What the CU costs in Bluesim cycles.** The same build with a block load of
1 cycle and no store-back cycles (every access answered as a hit; the
counts are unchanged) on the bounded check's two stretches: instructions
0-10,000 929,984 Bluesim cycles against 985,311 with the CU (+5.9%);
200,200,000 to the stop 2,083,140 against 2,253,559 (+8.2%). Measured on
these two stretches only, not over the whole boot. Most of the
CU's busy cycles fall under the PU's own multi-cycle microinstruction
(five or six Bluesim rules a word); with one microinstruction a 65 ns cycle, as
the pipeline milestone will have, the 357 M cycles a request or an answer
waited on the CU are 33% of the 1,095 M microinstructions (the 477 M busy
cycles 44%), an upper bound while the PU waits for each read at its commit.

**write_stack's holes.** The PSI-II rule leaves a line allocated with no
block load holding three words the program has not written. 27,821 such
lines were stored back with a word never written, 2,306 over a cell holding
a value: a whole-line store-back of the hardware's would overwrite those
cells with the array's old contents. Injection `cu_stack_garbage` (the
hardware's whole line) is caught only by the cell-by-cell compare (16 cells
at instruction 100,000), not by any register or stop: the held code does
not read them back there. The reads of an unwritten word (1,436 to
200,000,000) are tested by `cu_stack_part_off`. The first three (instructions
0-10,000, a debug build printing them) are in the FEP command area: 66ae /
66af copy a packet out of a0015c17.. to 30000015.., and a0015c19 (a cell of
the start state's memory, 00:00000000) lies in the line write_stack
allocated at a0015c18 earlier; under the PSI-II rule the copy would carry
the array's old word.

## Injections, OBSERVED

`pypy3 ref/pu/f5_inject.py --jobs 3` (2026-12-22, the whole table on
23edecb3: **60 of 60 as expected**, 54 caught; F5's 45 as before, the CU's
14 below, the control): each in a private copy of the sources, run on the 52 stretches of
`f5_machine.md` "Injections" (each from a checkpoint, the caches empty at
its start) until one differs. The control (`none`) is equal on all 52.

| Injection | What it plants | Observed |
|---|---|---|
| `cu_d_index_bits` | D index a[12:3] for a[11:2] | caught, stretch 0: stops at instruction 12 |
| `cu_i_index_bits` | I index a[10:3] for a[9:2] | caught, stretch 0: S-stage stop (decode class) at instruction 3 |
| `cu_d_tag_off` | the D tag compare dropped | caught, stretch 0: stop at instruction 7 |
| `cu_i_tag_off` | the I tag compare dropped | caught, stretch 0: S-stage stop at instruction 36 |
| `cu_line_base` | a block load from the word, not the line's first word | caught, stretch 0: stop at instruction 3 |
| `cu_store_back_dropped` | a dirty victim not stored back | caught, stretch 0: S-stage stop at instruction 45 |
| `cu_dirty_not_set` | a write leaves the line clean | caught, stretch 0: instruction 45, as above |
| `cu_flush_off` | the bench's flush before an event | caught, stretch 0: a stop at instruction 4714 (the driver read stale memory) |
| `cu_snoop_off` | a device's write leaves the lines | caught, stretch 0: a stop at instruction 4826 (a stale line after the FEP's reply) |
| `cu_stack_garbage` | write_stack's line stores back all four words (the hardware's line, the other words the array's old contents) | caught, stretch 0, by the cell compare only: 16 cells at instruction 100,000; no register or stop differs |
| `cu_timing_only` | a block load of 2 cycles | not caught by the stretches (they compare values); caught by `bsv/run_pu_machine.sh`'s pinned counts (`f5_machine.CU_BOUNDED`: busy and Bluesim cycles differ) |
| `cu_i_stale_kept` | a D write leaves the I line | NOT caught on the 52, nor with `--whole` on all 230: no D write met an I line in the whole boot (count `i_dropped_by_d` 0) |
| `cu_i_stale` (since 2026-12-29 the model; its reverse is `cu_i_through_d`, "clear_D_Cache") | an I refill from main memory only, not through the D-cache | NOT caught on the 52, nor with `--whole` on all 230: no I refill took a word from a dirty D line that differed from memory in the whole boot (count 0) |
| `cu_stack_part_off` | a read of a write_stack line's unwritten word gets the array's old word, no block load | NOT caught on the 52, nor with `--whole` on all 230 stretches of the boot to the stop: the boot's reads of such a word (1,436 to 200,000,000) change no register, stop, or cell at a checkpoint |

### The Harvard step's injections (2026-12-25)

`pypy3 ref/pu/f5_inject.py --jobs 3` on the Harvard CU (67ebec08 with the
re-pinned `CU_BOUNDED` of aef07eaa), the whole table: **87 of 88 as
expected**; the 88th, `cu_same_cycle_drop_old`, was NOT caught as predicted
and was then added to `UNCAUGHT` (so the table now reads 88 of 88). Every
F5, CU and pipeline injection caught before is caught again. Those whose
text moved with the CU's rewrite (`cu_i_tag_off`, `cu_i_stale`,
`cu_i_stale_kept`, `cu_stack_garbage`) plant the same fault in the new code.
`pipe_cu_i_first` (the one-port CU's I-first order) is gone. The new ones:

| Injection | What it plants | Observed |
|---|---|---|
| `cu_serial_ports` | the one-port CU's order: the I-cache serves only in a cycle the D-cache does not | caught by the pins, the first stretch (Bluesim 426,329 -> 426,373; stall 162,550 -> 162,576) |
| `cu_both_miss_i_first` | H4 reversed: at a both-miss the I block load goes first, D's after it | caught by the pins, the first stretch (Bluesim 426,329 -> 426,380; stall 162,550 -> 162,296) |
| `cu_mem_unshared` | H3 off: an I miss never waits for main memory | caught by the pins, the first stretch (Bluesim 426,329 -> 423,826; stall back to the one-port model's 158,997) |
| `cu_same_cycle_drop_old` | H6's same-cycle case off: a D write's drop looks at the I-cache before this cycle's refill | NOT caught, 52 stretches equal, as predicted: no D write meets an I line in the whole boot (`i_dropped_by_d` 0) |

After 499d7dd5 moved the timing arithmetic, the three timing injections
were re-run (their texts follow the new lines with the same meaning): 3 of
3 caught, every count as above to the digit. An early start of this table
ran with `~/.cabal/bin/bluetcl` first on PATH: every stretch's simulator
exited 126 and read as "caught"; it was stopped and re-run with the pinned
bsc first, and the figures above are from that re-run only.

The timing three are judged, like `cu_timing_only`'s kind, by the bounded
check's pinned counts. `cu_both_miss_i_first` being slower than H4 on the
first stretch (+51 Bluesim cycles over its 10 both-miss cycles) is a small
measured point for D first, not a source.

## clear_D_Cache (2026-12-29)

Owner decision 2026-12-29 ("do recommended"): model TR-709's clear_D_Cache
in the CU. TR-709 is the PIM/m cache chip (`docs/pimm_pipeline_spec.md`
8.13). Its misc unit, as printed:

- set_misc_command (D-cache code 01110, CCF 0e): "set misc_command code in
  Command Register (MCR)" (PDF p. 15, printed 14; Table 1, PDF p. 24).
- execute_misc_write (11111, CCF 1f): "execute command which is set in MCR
  using address data from address bus and data from data bus" (PDF p. 16,
  printed 15).
- MCR 00010, clear_D_Cache (Table 2, PDF p. 25): "invalidate date of DCM
  according to data of address bus, if the data of the block is renewed,
  the data is written back to main memory" (PDF p. 17, printed 16).
  Its exec_misc_read column is "(nop)".

The held new_module puts 02 in MCR at 1edc (MDR1 = {INT, 2}, observed in
f4_count's boot) and runs execute_misc_write at MAR2 at 1edd (a loop, MAR2
+= 4) and 1ede, once for each 4-word line of the module's code. In the
model:

| Part | What | Label |
|---|---|---|
| `PimKl1Pu.bsv` | at `wMiscNop` words (pu.MISC_NOP_WORDS, the fam group's 1edc-1ede), CCF 0e sends `MSetMisc` with MDR1, CCF 1f `MExecMiscW` with MAR2 and MDR2, the values before the word (as a write's). These go on the D port in the commit, in a write's place. They are not in `PuRes.memw`: no cell changes, as in ref/pu | CITED (the commands); the operands HELD |
| `PimKl1Cu.bsv` | `mcr` (5 bits) loaded by `QSetMisc`; `QExecMiscW` with MCR 02: the D line at the address, if held, is written back if dirty and dropped. A line not held: nothing. MCR 03: the line at the index, whatever its tag (count 28; INFERENCE, below). Any other MCR code: count 27, no effect, and `f5_machine` fails the run (TR-709 names others; the held words issue only 02 and 03 here) | CITED (02); INFERENCE (03); the "other code" rule OURS |
| The I-cache refill | from main memory only (it took a word the D-cache held from the D-cache before) | INFERENCE: new_module's clear_D_Cache over new code is needed only if an I miss reads main memory, not the D-cache |
| The cycles | a dirty line's store-back holds main memory and the D-cache for 15 cycles (`storeBack`); a clean or absent line one cycle | INFERENCE (TR-709 gives none) |
| `mkPuMemFlat` (the U4a lockstep), `mkFitCu` (the fit) | a misc command is nothing (no cache) | OURS |

Counts added (24-27, `f5_machine.CU_NAMES`): `cu_clear_d`, `cu_clear_d_wb`
(of them, a dirty line written back), `cu_misc_set`, `cu_misc_other`.
Count 18 (`i_from_dirty_d`) now counts the I-refill words for which the
D-cache held the word dirty and different from main memory: the stale words
the refill got.

**The directed test** (`bsv/run_cu_clear.sh`, `bsv/PimKl1CuClearTb.bsv`, in
`run_tests.sh`): the CU alone, no bench flush in between. (A) old code in
main memory; the new code written through the D-cache; set_misc_command 02;
execute_misc_write at the line; then four I fetches get the new words.
Count 18 stays 0, the clear wrote the line back with 14 busy cycles beyond
its first, and a D read is then a miss that reads the new word. (B) The same
without the clear: the I fetch gets main memory's old words, and count 18
counts the 4. (C) A clean line is dropped with no write-back. (D) A line
with another tag at the index is left alone. (E) MCR 19 counts as not
modelled. (F) MCR 03 at another tag's address with the same index writes the
held dirty line back and drops it; the I fetch then gets its new words. 43
checks, PASS.

Injections into a private copy of `PimKl1Cu.bsv` (`bsv/run_cu_clear.sh
--inject`, OBSERVED 2026-12-30 with case F; each line's full FAIL set is in
`PimKl1CuClearTb.bsv`'s header):

| Injection | What it plants | Observed |
|---|---|---|
| `cu_clear_off` | the clear finds no line (a silent no-op, 02 and 03; the commands still counted) | caught, 18 FAIL: A's counts 25 / 13, main-memory word, 4 fetches (the old words), count 18 (4), D-read miss (a hit); C's D-read miss; F's count 25, main-memory word, 4 fetches, count 18 (4), D-read miss |
| `cu_clear_no_wb` | the line dropped, not written back | caught, 12 FAIL (F's 6 as A's): A's main-memory word, A's 4 fetches (old words), A's D read (the old word). Count 18 does not see it: the dirty line is gone before the fetch |
| `cu_clear_idx_tag` | MCR 03 tag-matched, as 02 | caught, 8 FAIL: F's count 25, main-memory word, 4 fetches (old words), count 18 (4), D-read miss |
| `cu_i_through_d` | the I refill through the D-cache (the model before this step) | caught, 4 FAIL: B's 4 fetches get the new words |

**MCR 03, the long new_module (2026-12-30).** A new_module whose code is
1000h words or longer (the 1ed7 carry test) leaves 1ed9's MDR1 = {00, 3}
in MCR, and 1ed8's count 400h makes 1edd / 1ede issue 1025
execute_misc_write: from the code's first word, a 4-word step apart, over
4096 words, the D-cache's whole size (4 K words, CITED). Observed on the
machine (a private copy printing the commands): stretch 9,000,000, one
set_misc_command {00, 3}, 1025 commands from e0072336 to e0073336. Code
00011 is not in TR-709 Table 2, which is "part of" the set (PDF p. 16).
The model reads it as **clear the D line at the address's index, whatever
its tag** (written back if dirty, dropped): **INFERENCE**. The reason: a
sweep of 1024 indexes then clears the whole D-cache, which a module larger
than the cache needs, while a tag-matched clear of the first 4096 code
words would leave the rest of the code in the D-cache. Count 28
(`cu_clear_idx`). The first version of this step (99fcd9ea7) counted
these as "not modelled", and the whole boot in pieces failed there.

**On the boot** (the whole boot in pieces, `f5_machine.piece` over all 230
checkpoint stretches, each with the caches empty at its start, 2026-12-30,
on the MCR 03 code): **PASS, all 230 stretches equal to ref/pu** (the
whole state, every cell, the devices). No piece has an MCR code not
modelled, and count 18 is 0 in every piece. `piece` now fails on either
(`f5_machine.cu_checks`, also in the traced and counted runs). The boot
runs 502 set_misc_command (one per new_module, most stretches have some)
and 171,606 clears, 65,871 of which wrote a dirty line back. The bounded
check's two stretches (0-10,000 and 200,200,000 to the stop) have none:
every `CU_BOUNDED` pin is unchanged (the suite on 99fcd9ea7, and the
pieces), so nothing was re-pinned.

Cycles: the 230 pieces take 2,102,911,238 Bluesim cycles, against
2,102,282,168 on master 3c0b56507's build (+629,070, +0.03%). 159 pieces
are slower, none faster; the most is +13,249 (stretch 43,000,000), and the
long new_module's stretch 9,000,000 is +6,338. These are pieces (cold
caches at each start). The counted boot (`bsv/run_pu_machine.sh --counted
--check`, 2026-12-30, 6859 s, `f5_machine.PIPE7_SEEN`): **PASS**, equal to
ref/pu at all 229 checkpoints and at the stop; **2,102,134,977 Bluesim
cycles, against 2,101,497,746 before (PIPE6_SEEN), +637,231, +0.03%**; E
1,413,482,228 -> 1,414,159,256; read stalls 280,820,584 -> 280,672,056;
queue stalls 38,141,641 -> 38,967,197; CU busy 518,973,109 -> 519,363,883;
I misses 8,484,332 (unchanged), I hits +14. The run's misc counts equal the
pieces' sum: 502 set_misc_command, 171,606 clears, 52,275 of them by index
(MCR 03), 65,871 wrote back, 0 not modelled; count 18 (an I-refill word
stale against a dirty D line) is 0 over the whole boot with warm caches.

ref/pu's side of the first new_module (stretch 800,000, traced: 663,871
records equal): 1ed6 XR = 0ce5 (the code length less one), 1edb MDR2 = 339,
1edc's MDR1 = {00, 2}, 826 execute_misc_write at 1edd / 1ede with MAR2 from
e00156b1 to e0016395 in steps of 4. The CU served the same 826 addresses,
in order (a private copy printing each clear's address, compared with the
list). The stretch is +172 Bluesim cycles over master (15 of the 826 lines
were dirty).

Count 18 stays 0 whether or not the clears are modelled: the bench's flush
before each event writes every dirty line back, and no I refill meets a
line the clear would have written back before that. On the boot count 18
is a must-stay-0 check; the directed test is what discriminates. Why the
clear is an arm of `serve` and not a rule of its own: a misc command is a
D-cache command (TR-709 Table 1's 5-bit D-cache code), and `serve` takes one
D-cache request a cycle (H5), as it does the bench's snoop and flush. A
separate rule would write the same D arrays, `dBusyTo` and `memFree` and
could never fire with `serve`.

Injections on the boot (`F5_INJECT_LIFE=1200 pypy3 ref/pu/f5_inject.py
NAME ...`, on the suite's checkpoint set; the 52 stretches of
`f5_machine.md` "Injections"). First run 2026-12-30 on 99fcd9ea7, again on the
MCR 03 code with `cu_checks` in `piece` (`split_r_any_answer
split_s_takes_late none cu_clear_off cu_clear_idx_tag cu_clear_no_wb`), and
`cu_clear_off` once more after its text became a silent no-op:

| Injection | Observed |
|---|---|
| `cu_clear_no_wb` | caught, stretch 800,000: 58 memory cells differ, the first e0016395 (the dirty lines' new code lost: the write-back is needed for main memory, not only for the I-cache). Both runs |
| `cu_clear_off` | the first run (`if (mcr == 2)` made false): NOT caught, 52 equal. On the MCR 03 code, with the commands then counted as not modelled, caught by `cu_checks` at 800,000; with the silent no-op text: NOT caught, 52 equal (as expected: `UNCAUGHT`) (1023 s) |
| `cu_clear_idx_tag` | NOT caught, 52 equal (`UNCAUGHT`; case F of the directed test catches it) |
| `cu_i_through_d` | NOT caught, 52 equal, as `cu_i_stale` was the other way round (`UNCAUGHT`) |
| `misc_nop_off` | caught, stretch 800,000: the stop at 1edc (bits #70, CCF 0e not modelled) |
| `split_s_takes_late`, `split_r_any_answer`, `none` | both runs as before: caught by the pins in stretch 0 (Bluesim 419,420 -> 419,787), caught in stretch 200,100,000, 52 equal: the split 3 of 3 |

## Open

- (2026-12-22, `f5_pipeline.md`: E runs a word a cycle; a read is answered
  into its MDR before the next word, which waits for it; the I port has its
  own queue, the D port served first; since 2026-12-25 the I port beside it, "Harvard".) Before that: the PU waited for each
  read at its commit. The held CCF waits
  (`wait_mdr1`, `wait_mdr2`, `wait`) are where the hardware stops for a
  read's data; using them needs the pipeline (next).
- (Done 2026-12-25, "Harvard" above.) The I and D ports shared one request
  queue, served one a cycle; now the I-cache and the D-cache each serve a
  request a cycle, over a shared main memory.
- Load-through and the store-back's own cycles are OURS. The I/D coherence is
  the software's (clear_D_Cache, since 2026-12-29) but for one OURS rule
  left: a D write drops the I line holding the cell (count 0 over the boot).
  The real CU's rule is not documented; new_module issues no clear_I_Cache
  (MCR 12), so an I line holding old code at a re-used address would stay.
- Next (the owner's order, 2026-12-20): the PU pipeline, D/A/R/S/E at one
  microinstruction a 65 ns cycle (M92 p. 428). The CU's ports are ready for
  it: the A stage's address goes to the D port a cycle ahead of S, the
  D stage's fetch to the I port; the E stage's reads become CCF requests
  answered into MDR, waited on only at `wait_mdrN` or a use of the MDR.
