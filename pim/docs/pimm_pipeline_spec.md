# PIM/m processing unit: pipeline and timing, a specification from the design papers

Written 2026-12-25 from the design papers, which were read from page images
(the Japanese originals translated here; quotations kept short). This is the
yardstick for the Bluespec PU (`bsv/PimKl1Pu.bsv`, `PimKl1Cu.bsv`,
`PimKl1Machine.bsv`, `PimKl1MachineTb.bsv`). It covers cycle timing, and
what one machine cycle may contain, which bounds the critical path. Section
12 compares the Bluespec with it, at commit 39d77e2a. That tree holds the
F5 pipeline's steps: 1cfc2893 (E a word a cycle), fb045fc4 (D fetches
ahead, with D's same-cycle snoop compare) and 2ea8ba46 (R and S overlap E,
with `track`'s same-cycle compares).
The owner asked for "a specification from the design papers" (2026-12-25).
The goal behind it is the owner's of 2026-12-20: "Our bluespec processor
should be identical to the original pim/m", in structure and cycle timing.

**Labels.** CITED means a paper says it; the row gives the paper, the page
and the words (quoted, or translated by us). INFERENCE means our reasoning,
which the row gives. OURS means a modelling choice with no source. Every
CITED row also names the machine the source describes:
- **[m]** is PIM/m itself: M92, Giho91, Giho92/TR-733, TM-858, TM-862,
  TR-564, IPSJ118810, TR-799, TM-1159.
- **[III]** is PSI-III: the Nakashima thesis. TM-862 says the PIM/m PU is
  the PSI-III CPU, and M92 p. 432 says PSI/UX's CPU kernel is the PIM/m
  PE's. So [III] rows apply to PIM/m by that identity, which is INFERENCE
  for any detail the PIM/m papers do not repeat.
- **[II]** and **[I]** are PSI-II and PSI-I, cited only for a rule PSI-III
  may have inherited. Applying one to PIM/m is always INFERENCE.

## 0. Sources and page conventions

Pages are printed pages, with the PDF page in brackets where they differ.
Lit = `pim/docs/nonlocal/lit/` (disk only, gitignored; see
`nonlocal/LIT_MANIFEST.md`).

| Key | Source | File | Page map |
|---|---|---|---|
| M92 | Nakashima et al., "Architecture and Implementation of PIM/m", FGCS'92 vol. 1, pp. 425-435 | `docs/FGCS92_Volume_1.pdf` | PDF = printed + 33 |
| OV92 | Taki, "Parallel Inference Machine PIM", FGCS'92 vol. 1 | same | p. 61 [90], p. 62 [91] |
| thesis | Nakashima, 論理型言語向きプロセッサのアーキテクチャに関する研究, Kyoto, 1991 | Lit `theses/kurenai_2433_168749_nakashima_D_Nakashima_Hiroshi.pdf` | PDF n = printed 2n-8 and 2n-7 (a spread; the gutter is off-centre, so read the whole spread) |
| TR-709 | Yasuda et al. (Mitsubishi), "An Intelligent Cache Memory Chip Suitable for Logical Inference", ICOT TR-709, 1991-11: the PIM/m CU chip | Lit `trtm/tr0709.pdf` (image only) | PDF = printed + 1 |
| TR-634 | Machida et al. (Mitsubishi), "A 1.5 MLIPS 40-Bit AI Processor", ICOT TR-634, 1991-03: the PU chip | Lit `trtm/tr0634.pdf` (image only) | PDF = printed + 1 |
| Giho91 | 古谷 et al., 「並列推論マシン(PIM/m)用VLSI」, 三菱電機技報 65(11) 1991, pp. 1158-1162 (ICOT copy TM-1074) | Lit `journals/mitsubishi_giho/9111.pdf` | printed 106(1158)-110(1162) = PDF 112-116 |
| Giho92 / TR-733 | 中島 et al., 「並列推論マシンPIMのアーキテクチャ」, 三菱電機技報 66(6) 1992, pp. 682-686 | Lit `journals/mitsubishi_giho/9206.pdf`; ICOT copy Lit `trtm/tr0733.pdf` | 74(682)-78(686) = PDF 80-84; TR-733 PDF p. 4 = 76(684). The repo's older "TR-733 p. 4" is the PDF page |
| TM-858 | Andou et al., "A 40-bit Microprocessor for Logic Programming Language", 1990 | Lit `trtm/tm0858.pdf` | 2 pp. |
| TM-862 | Nakashima et al., "A Pipelined Microprocessor for Logic Programming Languages" (ICCD'90 pp. 355-359) | Lit `trtm/tm0862.pdf` | PDF = printed + 2 |
| TR-564 | 中島 et al., 「PIM/m 要素プロセッサのアーキテクチャ」, 1990 (Japanese twin of TM-862) | `docs/nonlocal/tr/TR-0564.pdf` | PDF = printed + 1 |
| IPSJ118810 | 「PIM/m要素プロセッサのアーキテクチャ」, IPSJ 40th national convention, 1990, pp. 1183-1184 | Lit `ipsj/118810_KJ00001338430.pdf` | 2 pp. |
| IPSJ24478 | 「AIワークステーションPSI/UXのアーキテクチャ」, IPSJ ARC 91-91, 1991 | Lit `ipsj/24478_IPSJ-ARC91091007.pdf` | PDF 5-8 = printed 57-60 |
| IPSJ24141 | Kumon, evaluation of a PIM processing element, IPSJ ARC 95-112, 1995 | Lit `ipsj/24141_IPSJ-ARC95112009.pdf` | |
| IPSJ4701 | 「逐次型推論マシンのアーキテクチャ」, 情報処理 32(4), 1991 | Lit `ipsj/4701_IPSJ-MGN320414.pdf` | PDF 4 = printed 453 |
| TR-659 | Imai, Hirata, Taki, "PIM Architecture and Implementations", 1991 | `docs/nonlocal/tr0659.pdf` | |
| TR-799, TM-1159 | Machida et al., "A VLSI Chip Set for a Large Scale Parallel Inference Machine: PIM/m", 1992 | `docs/nonlocal/tr/TR-0799.pdf`, `docs/nonlocal/tm/TM-1159.pdf` | cited as PDF / printed ("—n—") |
| Giho9106 | 増田 et al., PSI/UX hardware, 三菱電機技報 65(6) 1991, pp. 602-607 (the same PU and CU chips) | Lit `journals/mitsubishi_giho/9106.pdf` | printed 602-607 = PDF 88-93 |

**How each source was read (2026-12-25).** All from page images (M92 and
OV92 from their text layers), by four reading passes. The passages the spec
leans on were re-read first-hand from the page image: thesis pp. 120-121,
128-131 (p. 128 at 400 dpi), Giho91 108-109(1160-1161), Giho92 76(684).
The rest of each source was read once, by one pass. Rows citing "via
`literature_gaps.md`" rest on that file's earlier OCR reading.

The thesis pages read for this spec were 72-73, 111-143 and 210-213. The
microword field text (pp. 143-145) is cited through
`docs/psi_microword.md` §3 and was not reread. The block-load figures of
pp. 214-216 are cited through `ref/pu/readme/f5_cu.md`.

## 1. The machine

| # | Item | Specification | Label | Source |
|---|---|---|---|---|
| 1.1 | Machine cycle | **65 ns** on the fabricated machine. The 1990 design papers give 60 ns (16.7 MHz). 65 ns is 15.4 MHz, the worst case in TM-1159; whether 16.7 MHz is typical or worst case is a conflict between two Mitsubishi papers (§10) | CITED [m]: Giho9106 Table 2 prints 「65ns(15.4MHz)」, TM-1159 calls 15.4 MHz worst case, TR-799 PDF p. 10 calls 16.7 MHz typical, TR-634 PDF p. 4 (printed 3) Table 1 "Frequency (worst condition) 16.7 MHz" (page image read 2026-12-29); TR-709 PDF p. 4 (printed 3): "the CPU board of the PIM/m is now tuned for 16.7 MHz operation" | Giho91 Table 1, 107(1159): 「動作サイクル 65ns」, for PU, CU and NU alike; Giho92 Table 1, 75(683): サイクル時間 65ns; M92 p. 426; OV92 p. 62 Table 2; TR-659 Table 2; IPSJ24141 Table 1. 60 ns: IPSJ118810 p. 1184 (「マシン・サイクルは60nsであり」, against 200 ns for Multi-PSI/v2 and 155 ns for PSI-II); TR-564 p. 2 [3]; TM-858 Table 1 "Clock 16.7MHz"; TM-862 p. 11 [13]; thesis p. 123 [III]: 「マシン・サイクルは60nsである」; IPSJ4701 p. 453. TM-1159: "15.4 MHz under worst case condition"; TR-799 p. 9: "16.7 MHz under typical condition" (OCR, `literature_gaps.md` App. C 2.1) |
| 1.2 | Clock | A two-phase **non-overlapping** clock is distributed to the flip-flops (what each phase does is not stated). Buffers sit on both sides of the PU chip. Measured clock delay is within 2 ns and skew within 1 ns | CITED [m] | TR-799 p. —5— [6]: "Two phase non-overlapping clocks control many gates of flip-flops"; TM-858 p. 2: "Two phase clocks are distributed ... Less than 1ns skew to control gates of flip-flops was confirmed by simulation"; Giho91 108(1160), Fig. 6, Fig. 7: 「2ns以内のクロックディレイと1ns以内のクロックスキュー」 |
| 1.3 | "Phase 1 / phase 2" of E | Two register groups of the E stage that work **concurrently**, not the two clock phases of 1.2 | CITED [III][m] | thesis p. 125: 「フェーズ1と…フェーズ2に分かれており，これらは並行動作する」; thesis p. 129; Giho91 108(1160): 「フェーズ1とフェーズ2の並行に動作する二つのブロック」 |
| 1.4 | PU chip | 0.8 µm double-metal CMOS, cell-based. 384 K transistors (RAM 270 K, PLA 4 K, logic 110 K). 16.3 × 13.6 mm, 2.5 W, 361-pin PGA. 12 K polycells (TM-858: 13 K standard cells and eight macro cells). All five stages on the one chip | CITED [m] | Giho91 Table 1 and 108(1160); TM-858 Table 1; thesis p. 124 [III] (about 380 K, 0.8 µm) |
| 1.5 | CU chip | 1.0 µm CMOS. 610 K transistors (RAM 542 K, PLA 3 K, logic 65 K). 14.5 × 14.8 mm, 2.3 W. Holds the I-cache, the D-cache's tags, both TLBs, the trail buffer and the main-memory interface. **The D-cache data array is off-chip** | CITED [m] | Giho91 Table 1, 109(1161): 「データメモリは,チップサイズの関係からチップ外部に置かれている」; M92 Fig. 2 ("D-Cache (Addr Array)"); thesis p. 123 [III] |
| 1.6 | NU chip | 1.0 µm, 329 K transistors (the figure prints 320 K), 14.2 × 14.0 mm, 2.2 W. Sends one packet byte per four machine cycles | CITED [m] | Giho91 Table 1; M92 p. 427 |
| 1.7 | Per-chip cycle | PU 30 ns, CU 33 ns, NU 28 ns ("Chip cycle time"). Not defined by the papers, and no paper relates it to the 60/65 ns cycle. Two readings are open (INFERENCE): (a) each chip's measured maximum operating frequency alone at room temperature, 5 V (TR-799 of the PU clock: "These skew and delay result in a 33-MHz chip operation at room temperature with 5-V power supply"; TM-1159 gives the NU's 33 MHz from a schmoo plot), which would mean ample slack at 65 ns; or (b) since 33 MHz is 2 × 16.7 MHz, a half of the 60 ns machine cycle under the two-phase clock (1.2), which would mean little slack | CITED [m] (the figures); meaning INFERENCE | TR-799 Table 5 (PDF 22 / —21—) and p. —6— [7]; TM-1159 Table 1 and p. —2— [3] |
| 1.8 | On-chip arrays (PU) | Decode table (OPT) 54 b × 512 w. RF 40 b × 32 w, **two copies** (one in A, one in E). WR 40 b × 32 w. TGT 8 b × 512 w. MSTK (micro stack) 16 b × 32 w. ALU 32 bits | CITED [m] | TM-858 Table 1 and p. 1: "The A-stage has copies of a 40-bit by 32-word register file (RF) and a few special registers"; TR-799 p. 3: "ARF is a copy of a register file(RF) of the E-stage" (OCR, `literature_gaps.md` App. C 2.2) |
| 1.9 | WCS | **Off-chip** fast SRAM, 64 b × 32 Kw. The WCS address pins are 15 bits and the data pins 64 | CITED [m][III] | Giho92 76(684): 「マイクロ命令は32K語の高速のマイクロ制御メモリに格納され,毎サイクル読み出されて実行される」; thesis p. 124; IPSJ24478 Fig. 5 (WCS_ADDR<14:0>, WCS_DATA<63:0>). TM-858 alone says 64 Kw (§10) |
| 1.10 | PU-CU buses | I-cache data 40 bits, on lines shared between address and data. D-cache address 32 bits, D-cache data 40 bits. Main-memory data 47 bits (40 data + 7 ECC) | CITED [m] | IPSJ24478 Fig. 5; Giho91 108(1160) and Fig. 8; TR-564 p. 5 [6] |

## 2. The stages

The five stages are D, A, R, S and E. A, R and S are controlled by
nano-code from the decode table; E is controlled by the microprogram
(thesis p. 125 [III]: 「A, R, Sの三つのステージはDステージが生成する
「ナノコード」により，またEステージはマイクロプログラムにより，それぞれ
制御される」; M92 p. 428 [m]; Giho91 107(1159) [m]). The figures that draw
the stage latches are thesis Fig. 3-21 (p. 126), Giho91 Fig. 4, TM-858
Fig. 2 and Giho92 Fig. 3. Their latch rows agree: D holds IR; A holds IR
and OPR; R holds IR, OPR and MAR (the operand address); S holds IR, OPR,
MAR and MDR (the operand data).

| Stage | Does, in its cycle | Reads | Writes (the latch to the next stage) | Label / source |
|---|---|---|---|---|
| **D** decode | Indexes the decode table with the opcode. The entry gives the nano-code for A, R and S and the E routine's start address (MAF, with EMO2 for the high bits). The table is a cache of half the 1024 opcodes: a KL0/KL1 flag per entry, and a mismatch raises a special interrupt when the instruction reaches E | IR (the instruction word from the I-cache); OPT | IR and nano-code to A | CITED [m] M92 p. 428; TM-858 p. 1 (OPT 54 × 512); Giho92 75(683) (D finds the operand types, 「レジスタ,即値,メモリアクセス」). [III] thesis p. 125 (the cache and its flag); the nano-code fields are Fig. 3-22, p. 127: ACF 3, ASF 1, DFF 2, LKF 4, IFF 2, LNF 2, ODPF 3, OS1F 3, OS2F 3 (printed "OS1F" twice), ODSF 2, MDF 2, TDPF 3, EMO1 4, EMO2 6, MAF 10, 50 bits. TM-858 gives the entry as 54 bits |
| **A** address calculation | Adds two of: the operand field, PC, an RF entry (A's own copy), and E or CP (KL1: the goal-record base and the alternate pointer). ACF selects them; ASF can shift the result right 2 bits for byte operands. A tests whether the RF entry used is a ref (the dereference root). **A also fetches instructions**, including branch targets: IFF says whether to branch, LNF gives the length (1 w or 2 w). A holds the interlock flags (§5) | IR, ACF/ASF/IFF/LNF/LKF; A's RF copy, E, CP, PC; the interlock flags | OPR, IR and the address to R; the I-fetch address to the CU | CITED [III] thesis p. 125, p. 127 (「PCに関してはインタロック機構はなく、分岐を含む命令フェッチをAステージが行ってその値を決定する」); [m] M92 p. 428 ("The A stage also controls instruction fetch, including conditional and unconditional branch operations"); TM-858 p. 1; IPSJ118810 p. 1183; Giho92 75(683) |
| **R** read data | Reads the operand from the D-cache at A's address, if needed (DFF). Three kinds: a plain fetch; an RF-rooted dereference, which fetches only if the RF tag was ref; a memory-rooted dereference, which always fetches, with S doing the rest | the address latch; DFF | OPR, IR, MAR (address) and the data to S | CITED [III] thesis pp. 127-128; [m] M92 p. 428; Giho91 108(1160) |
| **S** set-up | Sets up the operands **into E's MAR1/2 and MDR1/2**: three of (1) the memory operand and its address, (2) the operand field extended, (3) an RF entry, (4) WR, (5) G, (6) S, chosen by OS1F/OS2F into the register ODSF names. OTF can attach EMO2 as a tag immediate. S finishes the dereference (2 cycles a pointer) and reports SRP and COL. It tests the operand's tag against an immediate into COND, sets up TDAR for a multi-way branch (TDPF), and modifies the start address (ODPF, MDF, the read/write mode). **S reads (dispatches) the routine's first microinstruction** | the R latch; RF, WR, G, S (shared with E's phase 1); TGT | E's MAR1/2, MDR1/2, COND, TDAR, the mode flags, the start address / first microword | CITED [III] thesis pp. 128-129, 133-137 (「これらの内の三つが」, three, read at 400 dpi; M92, TM-862 and Giho91 also say three); [m] M92 pp. 428-429; Giho91 107-108(1159-1160); TM-858 p. 1: "dispatch of microinstruction, setup of operands and dereference are performed"; Giho92 76(684): 「Eステージでのマイクロ命令の読出し,オペランドのセットアップ,及びデレファレンス」 |
| **E** execute | One microinstruction a cycle, read from the WCS every cycle. **Phase 1**: the registers RF, WR, G, S, LC, PC, IR and DR; two values a step go over the S1 and S2 buses to phase 2. **Phase 2**: XR, YR, MAR1/2, MDR1/2 into the ALU over AS1/AS2; the result goes over the DST bus to phase-1 and/or phase-2 registers. Phase 2 → phase 1 transfers run in parallel. MRB on/off and tag work run beside the ALU. The sequencer forms the next microaddress (§3). New in E for PSI-III: interlock, pipeline flush, and the microinstruction-level TLB-miss trap | MIR; the phase registers; COND, TDAR, JR, MSTK, TGT | the phase registers; MAR → D-cache; COND, TDAR; the next WCS address | CITED [III] thesis pp. 125, 129-130; [m] M92 p. 428; Giho91 108(1160); Giho92 76(684); TM-862 p. 6 [8] |

## 3. What one cycle may contain: the critical paths

PSI-III's cycle was set by splitting PSI-II's two critical paths in half.
Each half is about one 60 ns cycle (thesis p. 120 [III], read from the
spread; TM-862 pp. 10-11 [m] says the same in English):

| # | Path | Specification | Label | Source |
|---|---|---|---|---|
| 3.1 | Data path | (a) **RF ⇒ MDR** (phase 1) and (b) **MDR ⇒ ALU ⇒ MDR/RF** (phase 2) are two separate paths of about 60 ns each, and the two phases run concurrently. **In E alone, an RF-sourced ALU operation or an RF-to-RF transfer takes two cycles.** The thesis calls that "considerable damage" for get/put/unify, and avoids it by the pipeline: the operands are already in MDR (set up by S) when an instruction's routine starts | CITED [III][m] | thesis p. 120: 「(a) RF⇒MDR (b) MDR⇒ALU⇒MDR/RF の二つに分割する「2フェーズ」構成…これらのパスの遅延はどちらも60ns程度と見積もられ」; 「RFをソースとするALU演算や、RFからRFの転送が2サイクル要することは、かなりのダメージとなる」, hence the 「2ステージ・パイプライン」 in which 「命令実行開始時にはオペランドがRFからMDRに移されている」. M92 p. 432: "the speedup factor for major E stage operations is only 1.5 (two 65 ns cycle versus one 200 ns cycle)" |
| 3.1a | Within one cycle | Phase 1 of word n and phase 2 of word n work on different data; phase 2 reads the phase-2 registers as they stand at the start of the cycle | INFERENCE | from 3.1's concurrency and the two separate 60 ns paths |
| 3.2 | Branch path | (a) **RF ⇒ tag/immediate compare ⇒ condition select** (into COND), then (b) **condition ⇒ branch-address generation ⇒ microinstruction read** (the off-chip WCS) in the next cycle | CITED [III][m] | thesis p. 120: 「(a) RF ⇒ タグ即値比較 ⇒ 分岐条件選択 (b) 分岐条件 ⇒ 分岐アドレス生成 ⇒ マイクロ命令読出」; thesis p. 130: the branch-condition generation was split in two, COND then the branch in the next step; TM-862 p. 7 [9] and M92 p. 428: "These operations requires two machine cycles. The first cycle makes the jump condition or offset, and the second generates the jump address and fetches the microinstruction"; Giho92 76(684): 「タグ値などの判定から分岐完了までが2サイクル」 |
| 3.3 | ALU result to COND | The ALU result may go straight into COND, without the status flags, in the cycle of the ALU operation. So path 3.1(b) extends into a condition select | CITED [III] | thesis p. 130: 「ALU演算結果に関しては、ステータス・フラグを経由せずに直接CONDに設定できるようにした」 |
| 3.4 | RF read vs write | An RF read is slower than an RF write, because the read address is formed on the critical path | CITED [III] | thesis p. 120, footnote |
| 3.5 | PSI-II for comparison | Register → tag compare → next address → WCS read was **one** 155 ns cycle, PSI-II's critical path | CITED [III][m] | thesis p. 139; TM-862 pp. 10-11 |
| 3.6 | The MDR tag test | Also had to be split, which would have hurt the dereference. Hence the stages: the RF read and tag test at the dereference root (A), and the memory read on the result (R). The memory operand's tag test and the end of the dereference got a stage of their own (S) | CITED [III] | thesis pp. 120-121 |
| 3.7 | I-cache hit timing | The I-cache's READY comes 27 ns after the clock | CITED [m] | Giho91 110(1162), Fig. 11: 「命令キャッシュのREADY信号の遅延時間は27nsである」. Its critical path includes the hit checker and the PC copy |
| 3.8 | Not on one cycle's path | A phase-1 register update and a branch on it. A COND formed and a jump on it. A tag compared and a multi-way jump on it (TGT ⇒ TDAR in one step, TDAR OR base ⇒ address in the next) | CITED [III] | thesis p. 133: 「case_tag_setup」 then 「case_branch」 in the next phase |

**INFERENCE, the single-cycle budget.** A design matching the papers has no
combinational path that crosses the cut points of 3.1 and 3.2. Phase 1
ends at the S1/S2 bus inputs of the phase-2 registers. Phase 2 ends at the
DST bus into the registers and at COND. The next microaddress is formed
from registers (COND, TDAR, JR, MSTK, MIR fields) and goes off-chip to the
WCS in the same cycle. Paths that would cross a cut in one cycle are:
RF ⇒ ALU; a COND formed and used in one cycle; a memory answer ⇒ ALU ⇒
next address; and any check of a word's own results gating that word's
WCS read.

## 4. Sequencing: the WCS, next address, micro stack, branches in E

| # | Item | Specification | Label | Source |
|---|---|---|---|---|
| 4.1 | WCS read | Every cycle, one 64-bit word into MIR | CITED [m] | Giho92 76(684); TM-858 Fig. 2 (MIR, "WCS Address"); Giho91 Fig. 4 (Tag Checker → "WCS address"; MIR ← "Microinstruction") |
| 4.2 | Next address | Formed by the E stage's Condition Generator and Branch Address Generator. The sources: self-relative from EM3; EM2 and EM3 together; absolute from EM1, EM2 and EM3 (PSI-II); TDAR for multi-way; JR; MSTK | CITED [m] TM-858 Fig. 2; [II] thesis pp. 117-118 for the address forms; [III] the PSI-III field text is p. 143+, read in `psi_microword.md` §3 |
| 4.3 | Every word can branch | PSI-II and later have no non-branching word type. Branch kind (JMPF) and condition (CNDF) are separate fields, which allows a conditional eop and conditional call/return | CITED [II] | thesis pp. 113, 117 |
| 4.4 | COND branch | The condition is selected into COND in one word; the conditional jump on COND is in the **next** word. No bubble is named beyond that | CITED [III][m] | thesis p. 130; §3.2 |
| 4.5 | Multi-way tag branch | `case_tag_setup`: TGT is indexed by the MDR1/2 tag into TDAR. `case_branch`, in the next step: TDAR is ORed with a base. A 3-way dereference branch writes a 2-bit code into TDAR bits 3-2 (a 4-way form adds MRB) | CITED [III][m] | thesis p. 133; M92 p. 428 |
| 4.6 | From S to the first word | S's tag compare can be "examined by the first microinstruction"; the multi-way offset S sets up "can be performed by the first microinstruction" | CITED [m] | M92 p. 429; TM-862 p. 7 [9] |
| 4.7 | Micro stack | MSTK, 32 entries of 16 bits | CITED [m][III] | TM-858 Table 1; thesis Fig. 3-21 |
| 4.8 | TLB-miss trap | A microinstruction-level trap. The next microaddress is pushed onto MSTK automatically as the return address. The logical address, read/write, write data and the MDR destination are saved so that the routine can refill the TLB and retry | CITED [III] | thesis p. 141 |
| 4.9 | Branch penalty in E | No delay slots, no prediction and no multiple streams. No cycle count is given for any E-stage branch beyond 4.4 | CITED [III] | thesis pp. 131-132 |

## 5. Interlocks and hazards

| # | Hazard | Specification: stall, flush or forward | Label | Source |
|---|---|---|---|---|
| 5.1 | E writes an RF entry, E or CP that A reads | **Interlock flags in the A stage**: one per RF entry, and one each for E and CP. An instruction that updates these registers sets its flag through the nano-code field LKF. PC has no flag (A itself decides PC) | CITED [III] | thesis p. 127: 「AステージにはRFの各エントリとE,CPに対応するインタロック・フラグがあり、これらのレジスタを更新する命令はナノコード・フィールドLKFによりインタロックを行う」 |
| 5.2 | What waits | A dereferencing instruction **stays in the A stage** until the preceding argument-register update has completed: a stall, not a redo. S makes A and E far apart, but in `append` five instructions lie between an argument's setting and its use, so 「パイプライン・ストールは発生しない」 (no stall) | CITED [III] | thesis pp. 130-131: 「デレファレンスを行う命令は、先行する引数レジスタの更新命令が完了するまでAステージに留まる」 |
| 5.3 | When a flag is set and cleared | Not stated. INFERENCE: set at D/A when an instruction whose LKF names the register enters A; cleared when E writes it, or by microcode. The held rassy names `rf_lock`, `rf_unlock`, `deref_lock` and `unlock_CPR` (MCF sub-keys, HELD-SOURCE; `ref/pu/pu.py` MCF_SUB comment) fit the explicit clearing of these flags, and the CP flag in particular. The console register list of the pseudo-PIM/m CSP names a `rf_validity_flag__register` and a `pipeline_control_register` (`literature_gaps.md` App. C 2.2, from `pimmcsp.ptf`) | INFERENCE | as stated |
| 5.4 | E writes memory that R/S read ahead | A **match detector in the S stage** compares memory write addresses with memory operand addresses. On a match the **pipeline is flushed** (expected only for consecutive unifications of one variable). There is no store→load interlock: WAM makes about two memory accesses an instruction, so interlocking would stall often | CITED [III] | thesis p. 131: 「メモリの書込アドレスとメモリ・オペランドのアドレスとの一致検出機構をSステージに設け」; 「書込/読出アドレスの一致が検出されると、パイプライン・フラッシュが行われる」 |
| 5.5 | Reference pointers | E never rewrites a reference pointer after the pipeline has dereferenced it (single assignment), so the dereference needs no further check | CITED [III] | thesis p. 131 |
| 5.6 | After backtrack | A dereferencing instruction does not reach S until Undo has completed, and the operand fetch is suppressed (printed "D stage"; probably R). A dereference interlock lets the instructions right after backtrack dereference | CITED [III] | thesis pp. 138-139 |
| 5.7 | Forwarding | **The only bypass the papers name**: a phase-1 register update in the same step as eop is bypassed, using the ALU → phase-2 write path, into the next instruction's set-up | CITED [III] | thesis p. 129: 「eopと同時に行われるフェーズ1レジスタへの更新操作については、元来必要なALUからフェーズ2レジスタへの書込パスなどを利用してバイパスされる」 |
| 5.8 | A read and the words after it | PSI-I: on a miss, microinstructions are not stopped at once, only "when synchronisation is truly needed": at an operation that uses the read data, or at the next memory access. Load Through, and the block load before the store-back. PSI-III/PIM/m: not stated. The held microcode's CCF codes `wait_mdr1`, `wait_mdr2` and `wait` (HELD-SOURCE, `f5_pipeline.md` row 8) suggest that a wait is coded where the data is used | CITED [I]; for PIM/m INFERENCE | thesis pp. 72-73: 「真に同期が必要になった時点で停止する方式」 |
| 5.9 | Cancel | PSI-II: `cancel` at the head of an exception routine annuls the preceding read's address-translation exception and block load. So a read may be issued in the same word as the tag check that might reject it | CITED [II] | thesis pp. 111-112 |

## 6. The instruction boundary (eop)

| # | Item | Specification | Label | Source |
|---|---|---|---|---|
| 6.1 | Set-up in the eop word | In the last microinstruction of a routine (eop), or when E is idle, **E's phase-1 circuits are controlled by the S stage** and do the next instruction's operand set-up. A phase 1 → 2 transfer in the eop step is meaningless, because phase 2 holds no abstract-machine state | CITED [III][m] | thesis pp. 128-129: 「Eステージのフェーズ1回路は、通常はマイクロ命令によって制御されるが、eop操作が発効される場合には、Sステージの制御下に置かれる」 (footnote: 「Eステージがアイドルの場合も含む」); Giho91 108(1160): 「マイクロプログラムルーチンの最後のマイクロ命令では,フェーズ1はSステージによって制御され,オペランドのセットアップのために使用される」; M92 p. 428; TM-862 p. 6 [8] |
| 6.2 | Conditional eop | The set-up happens only when the branch condition is true | CITED [III] | thesis p. 129 |
| 6.3 | The phase-1 write in the eop step | Bypassed into the set-up (5.7) | CITED [III] | thesis p. 129 |
| 6.4 | The first word | S dispatches (reads) the first microinstruction of the next routine, from the start address it formed | CITED [m] | TM-858 p. 1; Giho92 76(684); 4.6 |
| 6.5 | Cycles at the boundary | INFERENCE from 6.1-6.4: **none**. The eop word's cycle carries the set-up into MAR/MDR, and S's dispatch of the entry word. In the next cycle the next routine's first word is in E. Given eop at word k in cycle t, the timing is as below | INFERENCE | 6.1-6.4 |

The boundary timing table (INFERENCE; no paper prints one). Instruction i's
last word is in E in cycle t, and instruction i+1 is already through S.

| Cycle | D | A | R | S | E phase 1 | E phase 2 |
|---|---|---|---|---|---|---|
| t-1 | i+4 | i+3 | i+2 | i+1 (dereference done, start address formed) | i, word k-1 | i, word k-1 |
| t | i+4 (or waiting) | i+3 | i+2 | i+1: controls phase 1 (set-up into MAR/MDR); dispatches the entry word | **under S**: i+1's set-up | i, word k (eop) |
| t+1 | i+5 | i+4 | i+3 | i+2 | i+1, word 0 | i+1, word 0 |

Upstream stages hold while E runs a multi-word routine. IPSJ24478 Table 2
[m, PSI/UX] measures E's busy rate (clocks E ran / all clocks) as 0.707 to
0.927 over four programs.

## 7. Instruction fetch and branches at the instruction level

| # | Item | Specification | Label | Source |
|---|---|---|---|---|
| 7.1 | Who fetches | The A stage computes branch addresses and fetches. There is no special mechanism for conditional branches: for each instruction it is **fixed in advance** whether A fetches the taken or the not-taken side. If that "prediction" fails, **E flushes the pipeline and refetches** | CITED [III][m] | thesis pp. 131-132: 「Aステージが分岐側をフェッチするか、非分岐側をフェッチするかは、命令によってあらかじめ定められており、その「予測」が外れた場合にはEステージがパイプライン・フラッシュと再フェッチを行う」; Giho92 75(683): 「分岐予測が失敗した場合や予測が不可能な場合には,Eステージの指示によって再フェッチが行われる」 |
| 7.2 | Branch classes (PSI/UX) | (1) unconditional, target known upstream: minimal disruption; (2) unconditional, target known only in E: always a pipeline cancel; (3) two-way conditional: like (2) only when the condition fails, otherwise no disruption at all; (4) multi-way: like (2) | CITED [m] (PSI/UX, the same CPU kernel) | IPSJ24478 pp. 59-60 |
| 7.3 | Measured cancels | Pipeline cancels per executed instruction 0.022-0.101; per clock 0.007-0.021. "Inefficient" cancels per clock 0.001-0.011 | CITED [m] (PSI/UX) | IPSJ24478 Table 2 |
| 7.4 | The I-cache's PC copy | The I-cache keeps a copy of PC (the PU-I-cache interface shares address and data lines). It increments on each fetch with no overhead. The PU sets it on a branch; the loss is estimated at about 1.5% | CITED [m] | Giho91 108-109(1160-1161); TR-564 p. 5 [6]: 「1.5%程度」 |
| 7.5 | Refill on backtrack | The refetch starts before the slow choice-point restore, so the pipeline is normally refilled when the saved argument count is non-zero and the I-cache hits | CITED [III] | thesis p. 132 |
| 7.6 | Instruction length | 1 or 2 words (LNF) | CITED [III] | thesis p. 127 |
| 7.7 | Flush cost in cycles | Not given | (not stated) | |

## 8. The cache unit (CU) interface

**Which machine TR-709 describes (settled 2026-12-29 from the report's
page images).** TR-709 (Yasuda et al., Mitsubishi, 1991-11; disk-only
`lit/trtm/tr0709.pdf`) is the **PIM/m** CU chip and names no other machine:
"a VLSI intelligent cache memory chip which constitutes one processor
element of a Parallel Inference Machine (PIM/m) system" (PDF p. 4, printed
3, the summary; again PDF p. 5, printed 4, the introduction), "the CPU board
of the PIM/m is now tuned for 16.7 MHz" (PDF p. 4; again p. 20, OCR). PSI appears
only as PSI-II, the predecessor (p. 19 and Table 4, OCR). It never names PSI-UX or
PSI-III: page images of PDF pp. 4, 5, 10, 15-17, 24-26 read 2026-12-29, the other
pages searched by OCR for PSI, UX and PIM. That
PSI-III (PSI-UX) uses the **same** CU chip is INFERENCE, on two grounds:
(a) the PU chip is shared, PRINTED: TR-634 PDF p. 4 (printed 3) "The PU chip
is also a key component of PIM/m" and "The AI workstation, PSI-UX, which
carries this processor"; (b) every CU parameter the thesis gives for PSI-III
(p. 123: I-cache 1 Kw, D-cache 4 Kw off-chip, TLBs 64 entries 2 ways, trail
buffer 16 w) equals TR-709 Table 3's, and the held PSI-III microcode
(`syspsi`) uses the same D-cache command codes at its trail words (05 undo at
08c7-08c9, 07 read_TRBAR at 08c4, 18-1b unify_write). So TR-709's codes and
its 16 x 32-bit trail buffer are applied to both models, labelled PRINTED for
PIM/m and INFERENCE (shared chip) for PSI-III.

| # | Item | Specification | Label | Source |
|---|---|---|---|---|
| 8.1 | Harvard | Separate instruction and data caches, **accessed concurrently** | CITED [III][m] | thesis p. 121: 「命令キャッシュとデータ・キャッシュを分離して、並行にアクセスすることを可能とする」; p. 142; Giho9106 606: 「各ステージは同時に実行されるので,命令キャッシュとデータキャッシュが同時にアクセスされることもあり」; Giho91 Fig. 8 (separate instruction-cache and data-cache blocks with their own comparators and READY lines) |
| 8.2 | Benefit estimate | About 3 cycles an instruction and 50% data accesses. In 6 cycles, 2 I-fetches and 3 data accesses conflict 0/1/2 times with probabilities 1/5, 3/5, 1/5, a 1/6 (16.7%) gain. The append clause: 7 I-fetches and 7 D-accesses take 11 cycles concurrent and 14 or more without. About 20% | CITED [III] | thesis p. 142 |
| 8.3 | I-cache | 1 Kw data, 256-word tag memory, **4 words a block**, direct-mapped. I-TLB 2-set, 64 entries. Predicted hit rate 94.4% (TLB 99.83%) | CITED [m] | Giho91 108(1160): 「4ワード/blockのダイレクトマッピング方式の1Kワードのデータメモリと256ワードのタグメモリ」 |
| 8.4 | D-cache | 4 Kw data (**off-chip**), 1 Kw tag memory, 4 words a block, direct-mapped. D-TLB 2-set, 64 entries. Hit rate 99.2% (TLB 99.88%) | CITED [m] | Giho91 109(1161) |
| 8.5 | Write policy | A block labelled "Write Back" in the main-memory interface. Its timing is not given. PSI-I chose Store Back (Store Through was simulated 5% slower) | CITED [m] (a figure label); CITED [I] | Giho91 Fig. 8; thesis pp. 72, 210 |
| 8.6 | Trail buffer | A stack caching the top of the trail stack, **16 entries x 32 bits** (an entry is an address, not a word). The address is pushed on a binding write (unify_write, D-cache command 18); undo (05) pops it onto the address bus and the CU writes the cell; read_TRBAR (07) reads the count, reset_TRB (06) zeroes it; misc command 09 pops / pushes the buffer by exec_misc_read / _write (TR-709 Tables 1-2, item 8.13). Giho91 says 32 entries (§10) | CITED [m][III] | TR-709 PDF p. 10 (printed 9): "the address of the variable is pushed into the Trail Buffer Data Register ... When backtrack occurres, the address data pops to the address bus from TRBDR, and the variable is reset by the address data"; PDF p. 26 (printed 25) Table 3 "Trail Buffer 16 entry x 32 bit"; TR-799 PDF p. 7 (16 words x 32 bits, repeating TR-709); thesis p. 123 (16 w, PSI-III); Giho91 109(1161) (32 entries). TR-709's pages read as page images 2026-12-29; TR-799 PDF p. 7 and Giho91 109(1161) as read in the 2026-12-28 TR sweep (`docs/trtm_sweep_TR_2026-12-28.md` C1); thesis p. 123 as cited before |
| 8.7 | Miss handling | "The time cache maintenance takes on a miss is the same as PSI-II's". PSI-I's block load was 6 cycles. PSI-III's block-load cycles are 2.5-3 times PSI-II's (f5_cu.md, from thesis pp. 214-215) | CITED [m] (no number); [I]; [III] through `f5_cu.md` | IPSJ24478 p. 59: 「キャッシュがミスヒットした時のメンテナンスに要する時間はPSI IIと同じ」; thesis p. 210 (3.6% × 6 × 19.9%) |
| 8.8 | D-cache hit latency | Not stated. INFERENCE: one cycle, because R is one stage of the pipeline and the off-chip data RAM is fast enough to give "the same machine cycle as on the chip" (thesis pp. 215-216, as cited in `f5_cu.md`) | INFERENCE | |
| 8.9 | D-cache users | R reads the D-cache at A's address. E's MAR1/2 also go to the data-cache address path (thesis Fig. 3-21; Giho91 Fig. 4). The priority between R and E on the one D port is **not stated** | CITED (both users); priority not stated | thesis Fig. 3-21 p. 126; M92 p. 428 |
| 8.10 | Main memory | ECC (1-bit correct, 2-bit detect), DRAM timing, refresh, in the CU | CITED [m] | Giho91 109(1161), Fig. 8 |
| 8.11 | write_stack | PSI-I: no block load on a write_stack miss. PSI-II: a write_stack not at a line boundary is a normal write | CITED [I][II] | thesis pp. 72, 111 |
| 8.12 | Queues and buffers between PU and CU | Not stated | (not stated) | |
| 8.13 | CU command codes | D-cache (5 bits): 00 nop, 05 undo, 06 reset_TRB, 07 read_TRBAR, 08 read, 0e set_misc_command (the code into MCR), 0f cancel, 10 write, 18 unify_write, 1d execute_misc_read, 1f execute_misc_write. I-cache (2 bits): 0 nop, 1 fetch, 2 set_PC, 3 nop. Misc (in MCR; "part of" the set): 00 re_execute_D_Cache, 02 clear_D_Cache (invalidate the line at the address bus, writing it back if dirty), 09 pop / push TRB, 10 re_execute_I_Cache, 12 clear_I_Cache (the ICM line at IPC), 17 read / write ICM, 19 read / write IPC. Against the held words: rassy's CCF names agree code for code (05, 06, 07, 0e, 18, 1d, 1f); rassy's 19-1b, 1c, 1e have no row. new_module's 1edc puts **02** in MCR (MDR1 := EM1 2 at 1eda; observed {INT, 2} at 1edc in f4_count's boot, 2026-12-29), so 1edd-1ede are clear_D_Cache over the module's code, one 4-word line a step: a D-cache write-back so the I-cache, which refills from main memory, sees the new code. Modelled in the F5 CU since 2026-12-29 (`ref/pu/readme/f5_cu.md` "clear_D_Cache": MCR in the CU, the I-cache refilling from main memory, directed test `bsv/run_cu_clear.sh`). A new_module whose code is 1000h words or longer puts **03** in MCR (1ed9's EM2) and issues 1025 commands over 4096 words, the D-cache's size: read in the model as clear by index (the line at the address's index whatever its tag; INFERENCE, no row in Table 2). Image 2's other set_misc_command operands (static, the nearest MDR1 load): 01 (2007), 03 (0369, 0796), 04 (078c, 078e, 0792), 13 (0788), 19 (077c-078a): only 19 (IPC) has a row | CITED [m] (the codes, PRINTED); HELD (the operands) | TR-709 PDF p. 24 (printed 23) Table 1, p. 25 (printed 24) Table 2, pp. 15-17 (printed 14-16), page images read 2026-12-29; `ref/pu/pu.py` MISC_NOP_WORDS |

## 9. Timing diagrams and figures

**There is no cycle-by-cycle timing diagram of the pipeline in any source
read.** The only waveforms are Giho91 Fig. 7 (the PU clock: delay ≤ 2 ns,
skew ≤ 1 ns, at 1 ns/div) and Giho91 Fig. 11 (Clock, READY, Data of an
I-cache read: READY 27 ns after the clock). The tables the papers do give,
transcribed:

**Append, the recursive clause: cycles by configuration** (TM-862 p. 11
[13], Fig. 5 [m]; thesis p. 140, Fig. 3-24 [III] for the KLIPS):

| Configuration | KL1 cycles | ESP/KL0 cycles | Cycle | KLIPS KL1 / KL0 |
|---|---|---|---|---|
| PSI-II | 36 | 15 | 155 ns (TR-634 Table 3: 167 ns; §10) | 179 / 430 |
| Device speed-up | - | - | about 100 ns | 278 / 667 |
| Two-phase execution | 37 | 23 | 60 ns | 450 / 725 |
| Two-stage pipeline | 29 | 19 | 60 ns | 574 / 877 |
| Four-stage (A, R added; one-level dereference, tag test in E) | - | - | 60 ns | 725 / 1111 |
| PU / PSI-III, five stages with dereference | 20 | 13 | 60 ns | 833 / 1282 (thesis: 1515) |

The two-phase row has the same KL1 step count as PSI-II (37 against 36).
So the phases cost nothing in steps where the microcode overlaps them
(INFERENCE, consistent with 3.1).

**IPSJ118810 Table 1 [m]** (append): PIM/m 20 / 13 steps, 833 / 1282
KLIPS; without S 23 / 15 steps, 725 / 1111; Multi-PSI/v2 36 / 15. "The S
stage cut steps by about 13%."

**Thesis Table 3-6 [III]** (get_list, steps; above the line in the
pipeline):

| Case | PSI-III | PSI-II |
|---|---|---|
| list | 1 | 1 |
| ref → list | 1 | 4 |
| ref → undef (no trail) | 2 | 5 |
| ref → undef (trail) | 3 | 7 |

**IPSJ24478 Table 2 [m, PSI/UX]**:

| Item | 8QUEEN | NREV | Compiler | Shortest path |
|---|---|---|---|---|
| D-cache hit rate | 0.980 | 0.974 | 0.983 | 0.976 |
| I-cache hit rate | 0.999 | 1.000 | 0.935 | 1.000 |
| Pipeline cancels per clock | 0.021 | 0.007 | 0.015 | 0.015 |
| Pipeline cancels per instruction | 0.089 | 0.022 | 0.101 | 0.058 |
| E-stage busy rate | 0.868 | 0.927 | 0.707 | 0.779 |
| Inefficient cancels per clock | 0.001 | 0.003 | 0.011 | 0.009 |

Measured performance [m]: 615 KLIPS append (M92 p. 425); Giho91 Table 2
0.60 MLIPS KL1 / 1.40 KL0; Giho92 530 K LIPS; IPSJ24141 600 K RPS
(nrev1500) and 411 K (nrev5000).

## 10. Conflicts between sources (recorded, not reconciled)

| Item | One reading | The other | Note |
|---|---|---|---|
| Cycle | 65 ns (Giho91, Giho92, M92, OV92, TR-659, IPSJ24141) | 60 ns / 16.7 MHz (IPSJ118810, TR-564, TM-858, TM-862, IPSJ4701, thesis [III]) | CITED as worst case (65 ns = 15.4 MHz) and typical (16.7 MHz), row 1.1; use 65 ns, and say which a timing claim uses |
| WCS | 32 Kw (most; 15 address pins) | 64 Kw (TM-858 only) | MSTK entries are 16 bits |
| PU / CU transistors | 384 K, 0.8 µm / 610 K (Giho91, TM-858, M92) | 350 K, 0.9 µm / 510 K (IPSJ118810 Fig. 1, 1990) | the 1990 figure is a design estimate (INFERENCE) |
| NU transistors | 329 K (Giho91 Table 1) | 320 K (Giho91 Fig. 2) | |
| Trail buffer | 32 entries (Giho91 109(1161), PIM/m: 「Trail Buffer という32エントリのスタック」) | 16 entries x 32 bits (TR-709 PDF p. 26 Table 3 and p. 10, the PIM/m CU chip's own paper; TR-799 PDF p. 7, which repeats TR-709; thesis p. 123, PSI-III) | lean to 16: the chip's feature table. The model's depth is not taken from either (`docs/psi3_hw_spec.md` §5) |
| 16.7 MHz | worst condition (TR-634 PDF p. 4 Table 1 and its text, 1991-03, the PU chip) | typical condition (TR-799 PDF p. 10, 1992-08) | two Mitsubishi papers; row 1.1's 65 ns rule is not touched |
| PSI-II cycle | 155 ns (IPSJ118810; TR-799 PDF p. 10's factor 1.55 x 2.27) | 167 ns (TR-634 PDF p. 5 Table 3; its factor 1.67 x 2.27 = 3.78) | the KLIPS 179 / 430 agree in both (TR-709 Table 4) |
| TLB | 64 entries, 2-set (Giho91, thesis) | 32 entries × 2 sets (IPSJ118810) | probably the same thing |
| Decode-table entry | 54 bits (TM-858) | 50 bits of fields (thesis Fig. 3-22) | |
| ESP / KL0 append steps on the PU | 11 (TR-799 Table 3) | 13 (TM-862 p. 11; IPSJ118810 Table 1) | |

## 11. Not stated, and not held

**Not stated in any source read** (so these rows of a model are INFERENCE
or OURS): when the LKF flags are set and cleared, in cycles; the flush and
refetch cost; the D-cache hit latency in cycles; the block-load and
store-back cycles for PIM/m; the priority between R and E on the D port;
whether a read lets later words run (for PSI-III/PIM/m); queue depths
between PU and CU; any pipeline timing chart; the meaning of LKF's codes.

**Not held** (what each would settle):

| Item | Would settle | Status |
|---|---|---|
| Nakashima et al., "A Pipelined Microprocessor for Logic Programming Languages", ICCD'90 pp. 355-359 (M92's [Nakashima et al. 1990]) | the full paper behind TM-862: possibly a pipeline timing figure | TM-862 is held and read; the proceedings version is not (dblp answered HTTP 202, `LIT_MANIFEST.md`) |
| Machida et al., "A 1.5 MLIPS 40-bit AI Processor", CICC'91 (M92's [Machida et al. 1991]) | chip-level timing, the critical path, what TR-799 Table 5's chip cycle means | **held as TR-634** (same title and authors; that it is the CICC'91 paper is INFERENCE, the venue is not printed), disk-only in `lit/trtm/tr0634.pdf`, read 2026-12-28/29: no critical path or timing diagram either; it gives the stage functions, Table 1 (16.7 MHz worst condition) and Table 3 (PSI-II 167 ns, PU 60 ns 11 steps). TR-799 and TM-1159 are held and were read: neither names a critical path or has a timing diagram (TM-1159 p. 5, its figure page, was not rendered) |
| Nakashima 90c, 90d (the thesis's citations for the pipeline, p. 121; JSPP'90 among them, cited by IPSJ4701) | the pipeline design papers | not held |
| 中島, 「PIM/m要素プロセッサのアーキテクチャ」, Technical Report 1990 (CiNii stub) | the same | RECORD-ONLY (`LIT_MANIFEST.md`) |
| A PIM/m PU or CU hardware manual or LSI specification | the interlock flag timing, LKF codes, the port priority, the flush cost | none known |
| Thesis pp. 214-216 (reread) | PSI-III block-load cycles | held; cited through `f5_cu.md` |

Nothing was downloaded for this spec.

## 12. The Bluespec against this specification

Compared at commit 39d77e2a. Code read: `bsv/PimKl1Pu.bsv` (`mkMicroFetch`,
`doE`, `doLoad`, `phase2`, `sequencer`), `bsv/PimKl1Machine.bsv`
(`mkDStage`, `mkSStage`), `bsv/PimKl1MachineTb.bsv` (`ahead`, `fetch*`,
`setup`, `run`), `bsv/PimKl1Cu.bsv` (`serve`, the queues). Docs:
`ref/pu/readme/f5_pipeline.md`, `f5_cu.md`, `f5_machine.md`. Each row says
whether the Bluespec does more in a cycle than §3 allows (a longer path),
less (more cycles), or differs in structure.

| # | Point | The papers | The Bluespec | Kind |
|---|---|---|---|---|
| B1 | **The boundary (eop)** | (CITED §6.1-6.4; the cycle count is our INFERENCE, §6.5) No extra cycle: in the eop word's cycle, S drives phase 1 for the next instruction's set-up and dispatches its first word; the next cycle runs word 0 (§6) | The eop word ends `run` (`outE`). The bench's `run` rule takes the record, works out the next pc from R04, and goes to `MFetch`. `fetchGo` / `setup` then call `startE` (`sLoad` of the held set-up, then `pu.run`, which does F's `mf.fetch` of the entry). That is **two cycles an instruction** (E's end record, then F's fetch of the entry in a cycle of its own): 0.366 a microinstruction over the boot (`f5_pipeline.md` "Open"). The set-up is held in `ld` and loaded at the boundary, not written by phase 1 in the eop cycle. There is no bypass of the eop word's phase-1 writes (5.7): the model waits for E to end instead | less in a cycle; structure |
| B2 | **R and S, and A** | A, R and S are three one-cycle stages, an instruction a stage a cycle, with S's dereference loop the only multi-cycle case (2 cycles a pointer) | (R and S are two modules, `mkRStage` and `mkSStage`, since 2026-12-27: `f5_pipeline.md` "The split"; still no A stage. As it was at the time of writing:) One serial state machine, `mkSStage` (SOpsReq → SWait → SOps → SWalk / SWalkR → SSet → SDone). It takes several cycles an instruction (R/S not hidden: 1.71 cycles an instruction over the boot after the overlap). There is **no A stage**: the address forms are in `doOpsReq` / `doOps`, and the next instruction address is an OURS table (`anext.hex`, `A_STAGE_NEXT`) rather than A's adder with IFF and LNF. D, not A, fetches, and always fetches two cells (`iss < 2`), not 1 or 2 by LNF. The nano-code is not decoded: forms come from `setup.py` by instruction name (`f5_machine.md`) | structure; less in a cycle |
| B3 | **The register interlock** (2ea8ba46) | Flags in A, set by LKF for the updating instruction. A dereferencing instruction **stalls in A** until the update completes. A reads its own RF copy (§5.1-5.2, TM-858) | No flags, no RF copy. R/S reads E's registers (`pu.peekA`, `peekR`) while E runs, and `track` compares **E's same-cycle commit** (`pu.regsWritten`, a wire set in `doE` after phase 1, phase 2, the sequencer and the stop logic) against the watch masks. On a hit, R/S **runs again** (`b_s_redo`, 11.8% of instructions). MCF `rf_lock` holds R/S back (`lockWait`). That is the model's stand-in for the stall (`f5_pipeline.md` row 16 (a), (b)) | structure; a same-cycle path from E's commit into S |
| B4 | **The memory hazard** (2ea8ba46; D's snoop fb045fc4) | A match detector in S between memory write addresses and operand addresses; on a match, a **pipeline flush** (§5.4) | `track` compares E's same-cycle write address (`pu.wrote`, gated by E's commit) with up to four cells R/S read, and with the bundle's two cells. A hit makes R/S run again (rule 16 (c)) or drops the bundle (16 (d)). D's `doSnoop` makes the same same-cycle compare against `fpc`. `f5_pipeline.md` row 16 (c) labels the rule OURS: it is now CITED in mechanism (thesis p. 131), though a flush and a redo differ in cost | structure; same-cycle path |
| B5 | **The CU's ports** | Harvard: I and D accessed **concurrently** (§8.1). The I-cache, its tags and its PC copy are a separate block with its own READY | One `serve` rule serves **one request a cycle across all three queues** (E's D port first, then R/S, then I), so an I-fetch waits for any data access. Row 18 labels the one-access-a-cycle rule OURS, and the owner kept the D-port-first order on 2026-12-24 ("do recommended"). The papers contradict one access a cycle for I against D, so this is **an owner question**, not a defect: whether the I port should be served beside the D port. One D-port user a cycle between R and E is not contradicted: the CU's data-cache block has one operand-address input (Giho91 Fig. 8; 8.9). **Resolved 2026-12-25**: the owner said "yes"; the I-cache now serves beside the D-cache over a shared main memory (`f5_cu.md` "Harvard", H1-H9) | less in a cycle; owner question (resolved 2026-12-25) |
| B6 | **E's commit gated by checks** | E's word runs; nothing checks it. The next address is formed from registers and sent to the WCS (§3 budget) | `doE` computes a stop from phase 1, phase 2 and the sequencer (bench checks: `sb(60)`..`sb(92)` and the rest) and gates the commit, the memory request (`mem.req`), `wroteW`, `regsW` and `mf.fetch` on it in the same cycle. The WCS read enable therefore hangs off the end of phase 2. The mux that forms the next address also takes `tdarN` (this word's TDAR), excluded only by the stop logic (`sb(80)`, `sb(86)`); the jumps on COND test the register `cond`, as §3.2 requires | more in a cycle (critical path) |
| B7 | **The read's answer** | Not stated (8.8). PSI-I lets words run until the data is used or another access comes (5.8) | The memory request is enqueued in `doE`'s cycle on a bypass FIFO, and `serve` does the tag compare and the data-array read in **the same cycle**, from MAR (a register: good). The answer is in a FIFO the next cycle; `doLoad` writes the MDR on CReg port 0 and `doE` reads it on port 1 in that cycle: answer FIFO ⇒ MDR mux ⇒ ALU ⇒ COND / next address in one cycle. The word after a read **waits for every read** (row 8, OURS, kept by the owner on 2026-12-24) | more in a cycle (MAR ⇒ request gating ⇒ cache in one cycle after E's stop logic); fewer words under a miss |
| B8 | **E's phases** | Phase 1 and phase 2 concurrent in one cycle (§3.1); phase 2 on the registers as the cycle starts (3.1a, INFERENCE) | Matches, traced: `alu(x)` takes its AS1/AS2 operands only from the phase-2 registers `wr[]` (XR, YR, MAR1/2, MDR1/2) and the emit constants, never from RF / WR or the S1 bus. Phase 1's loads (`o.nw`) are merged for the commit, and a clash is a stop (`sb(61)`). The S1 bus feeds the tag compare into COND (§3.2(a)). The one same-cycle input to the ALU is the read answer through the MDR CReg (B7). `f5_pipeline.md` row 3's concurrency is now CITED (thesis pp. 120, 125, 129; Giho91 108) | matches (but B7) |
| B9 | **COND and multi-way timing** | COND one word, the jump the next; TDAR one step, `case_branch` the next (§4.4-4.5) | Matches: the jump tests `cond` (last word's); JMPF 2/3 require `tdarN.cyc == cycle - 1`; injection `pipe_cond_same_word` | matches |
| B10 | **The WCS read** | Next address formed and the off-chip WCS read in one cycle, into MIR (§3.2(b), §4.1) | `mkMicroFetch.fetch` reads a `RegFile` at the address `doE` forms and registers it: the same structure (but see B6 on its enable) | matches |
| B11 | **The dereference** | 2 cycles a pointer in S (thesis p. 137) | 2 cycles a pointer (`doWalk` request, `doWalkR` step on the answer) | matches |
| B12 | **Instruction fetch and branches** | A fetches the side fixed for each instruction (IFF); E flushes and refetches on a wrong prediction; PSI/UX cancels 0.02-0.10 an instruction (§7) | D fetches pc + 1 (or the OURS `anext` table); the bench drops the bundle when E's end gives another address (rule 16 (e)). No per-instruction taken/not-taken choice and no explicit flush from E: `pipeline_cancel` (MCF 08) is recorded only. Over the boot, 31.8 M of 200.2 M instructions are fetched again (0.16 an instruction) | structure |
| B13 | **Smaller points** | Undo / dereference interlock after backtrack (5.6); the decode table as a cache with a KL0/KL1 flag (§2 D); the CU's TLBs, trail buffer and PC copy (§8); the TLB-miss trap (4.8) | `deref_lock` and `f_jump` are recorded with no effect; the decode table is a ROM (`sdec.hex`); the CU has no TLB, trail buffer or PC copy; no TLB trap | less modelled |
| B14 | **E's busy rate** | PSI/UX 0.71-0.93 (§9) | 1,094,520,003 words in 2,373,741,739 Bluesim cycles over the boot = **0.46** (`f5_pipeline.md`, the second step). The workloads differ (a boot, not the benchmarks), so this is a scale, not a check | (comparison) |

**Superseded labels elsewhere** (recorded here; those pages are not edited
in this change):
- `f5_pipeline.md` row 3 (E's two phases in one cycle): the concurrency is CITED (B8).
- `f5_pipeline.md` row 16 (c) (the R/S memory coherence rule): OURS → the mechanism is CITED, thesis p. 131 (a flush on an address match in S) (B4).
- `f5_pipeline.md` row 18 (one access a cycle on the CU): contradicted for I against D by thesis pp. 121, 142 (B5); an owner question, since the owner kept the order on 2026-12-24. Done 2026-12-25 (row 18 and `f5_cu.md` rewritten).
- `f5_cu.md` "Line size: 4 words, INFERENCE" and "Not stated anywhere searched: ... line size": CITED for PIM/m, Giho91 108-109(1160-1161), 4 words/block for both caches. Done 2026-12-25.
- `f5_cu.md` "PIM/m has no TLB in M92": both caches have 2-set 64-entry TLBs (Giho91; thesis p. 123). Done 2026-12-25.
- `f5_cu.md` "Write policy: INFERENCE": a "Write Back" block in Giho91 Fig. 8 (a label only). Done 2026-12-25.

The order of the deviations by cost to timing fidelity (INFERENCE): B1 and
B2 cost the most cycles (of the boot's 2.169 cycles a microinstruction,
E's end record is 0.183 and R/S not hidden 0.313; the start cycle sits in
the 0.383 at D); B5 costs I-fetch cycles; B6 and B7 are the
longest same-cycle paths against §3's budget, with B3 and B4's `track`
compares and D's `doSnoop` hanging off the same commit signal.
