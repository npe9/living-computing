# Sweep of the ICOT TR reports for the models (2026-12-28)

What the ICOT Technical Reports (TR) now on disk add to, or change in, the PIM/m, PSI-III,
PIMOS and SIMPOS models. A second sweep, of the TM files, is separate. No model code was
changed. Nobody was contacted.

**Source.** The 891 `trNNNN.pdf` files of the archive fetch (worktree `~/pim-lit`, branch
`lit-fetch`, `pim/docs/nonlocal/lit/trtm/`, disk only, read only). 226 of them were already
in master's `nonlocal/lit/trtm/`; the other 665 are new on disk. Titles come from the
archive's own `TRlist.html` (895 entries).

**Already covered, so skipped here:** `literature_review_2026-12-27.md` (73 reports) and
the trtm-read findings (TM-644, TM-657, TR-501, TR-806, TM-1086).

**Labels**, as the literature review uses them:
- **READ**: read on the page image in this pass (PDF page given, counted from 1);
- **OCR**: tesseract `jpn+eng` text of the page only, image not opened;
- **INDEX**: the title in `TRlist.html` only;
- **INFERENCE**: this note's conclusion;
- **DERIVED**: computed by a stated rule (here the rule was checked on one case only, so
  the conclusion it supports stays INFERENCE).

**Value**: **HIGH** = settles an open row or contradicts the model; **MED** = an oracle, or a
cross-check of an INFERENCE or OURS fill; **LOW** = background.

## 0. Counts

| Set | Reports |
|---|---|
| TR PDFs on disk | 891 (none has a text layer: `pdftotext` gives form feeds only, so every reading is OCR or image) |
| Triaged by title (`TRlist.html`) | 891 |
| Skipped as held and cited in our docs: in master's `lit/trtm/` and named in a pim doc. **Caveat**: all 226 held ones are listed in `simpos/trtm_table.tsv`, so "cited" says nothing about whether one was read; the priority titles among them were spot-checked by a page citation in our docs (§4) | 226 |
| Pages 1-3 OCR'd (abstract and contents), every not-held report not fully OCR'd | 633 (§4) |
| Fully OCR'd (every page), chosen by title | 47: 32 for priorities 1-2 (640 pages), 15 application reports for priority 3 (pages 4 on, 218 pages) |
| Read on the page image (the rows below say which pages): TR-709, TR-634, TR-797, TR-081, TR-569 (contents), TR-713, TR-894, and the held TR-799 for the cross-check | 8 |

## 1. Findings, ranked

| # | Report | PDF page | What it gives | Affects | Label | Value |
|---|---|---|---|---|---|---|
| 1 | **TR-709** Yasuda et al. (Mitsubishi), "An Intelligent Cache Memory Chip Suitable for Logical Inference", 1991-11. The PIM/m CU chip | p.9 (printed 8) | "The trail buffer, which can hold up to **16 addresses** of assigned variables, is a cache of the trail stack." It stores **addresses**; it supplies the address of the variable to reset; TRBAR counts the entries | `pimm_pipeline_spec.md:200` and `:269` (32 entries, Giho91), `psi3_hw_spec.md:143` (size conflict "not reconciled") and `:192` (open item 3). **Address-only was already printed in held sources**: Giho91 PDF 115 (printed 109(1161), READ in this pass: the address is pushed on a write; on backtrack the address is popped and the reset write happens inside the CU), TM-856 p.2 (OCR: "the address of the variable is pushed into the trail buffer memory"), Giho9106 p.92 (OCR) and our own row 8.6. What is new here is the CU paper's count, 16 | READ | HIGH (the count); MED (the semantics) |
| 2 | TR-709 | p.26 (printed 25), Table 3 | "Trail Buffer **16 entry x 32 bit**". Also: I-cache TLB 32 entries x 2 ways, tag 22 b x 256, data 40 b x 1024; D-cache TLB 32 x 2, tag 22 b x 1024, data (off-chip) 40 b x 4096; write-back; SEC-DED ECC; operating cycle **32 ns at 4.5 V, 25 °C**; I-cache ready 27 ns, data 17 ns; D-cache ready 4 ns (next cycle); 610 K transistors, 361-pin PGA | the same rows; `pimm_pipeline_spec.md:75` row 1.7 (what "chip cycle" means); `:270` (TLB "64 entries" against "32 x 2": the same) | READ | HIGH |
| 3 | TR-709 | p.24 (printed 23), Table 1; p.15-16 (printed 14-15) | **The D-cache command codes** (5 bits, bus DCCOM): 00 nop, 05 undo, 06 reset_TRB, 07 read_TRBAR, 08 read, 0e set_misc_command, 0f cancel, 10 write, 18 unify_write, 1d execute_misc_read, 1f execute_misc_write. I-cache (2 bits, ICCOM): 0 nop, 1 fetch, 2 set_PC, 3 nop. Semantics: **undo** "pop Trail Buffer (TRB); then data and address buses input data to Data Cache Memory (DCM). register -1 in TRBAR"; **unify_write** "write the data from data bus in DCM according to address data from address bus, write same address data in TRB; +1 is registered in TRBAR"; read_TRBAR reads the count; reset_TRB writes 0 to TRBAR | rassy's CCF names (`ref/pu/pu.py:125-129`): 05, 06, 07, 0e, 18, 1d, 1f agree code for code; rassy's 19-1b (unify_write with other register selects), 1c write_byte and 1e write_hword have no row in Table 1. `gaps.md:162` MC-OPEN-1 (203a CCF 1b unify_write "semantics undecided"); `psi3_hw_spec.md:104` (the push INFERENCE); `ref/psi3/kl0_pu.py:282-291` | READ | HIGH |
| 4 | TR-709 | p.25 (printed 24), Table 2; p.16-17 | **The misc commands** (code in MCR, run by execute_misc_read / _write): 00 re_execute_D_Cache (a D access suspended by a TLB miss), 02 clear_D_Cache (invalidate, writing back a dirty block), 09 TRB: pop TRB / push TRB, 10 re_execute_I_Cache, 12 clear_I_Cache (the ICM line at IPC), 17 ICM: read_ICM / write_ICM, 19 IPC: read_IPC / write_IPC. "The processor element can maintain all resources by these miscellaneous commands" | `ref/pu/pu.py:130-144` MISC_NOP_WORDS (new_module's 1edc-1ede: "an instruction-cache purge would fit; UNPROVEN"); `psi3_hw_spec.md:143` ("a full buffer must be handled somehow": push / pop TRB by misc command is a way, INFERENCE) | READ p.25; OCR p.16-17 | HIGH |
| 5 | **TR-634** Machida, Ando, Ikenaga, Nakashima, Maeda, Nakaya (Mitsubishi), "A 1.5 MLIPS 40-Bit AI Processor", 1991-03. The PU chip | p.4 (printed 3) Table 1; p.3 (printed 2) §5.1 | "Frequency (**worst condition**) 16.7 MHz", "System performance 1.51 MLIPS"; text: 1.5 MLIPS in append "at a 16.7-MHz operation (worst condition)"; "30-MHz chip operation at room temperature with a 5-V power supply"; 384 K transistors, 361-pin PGA, 16.3 x 13.6 mm | `pimm_pipeline_spec.md:69` row 1.1 reads 16.7 MHz as the *typical* figure and 65 ns as the worst case; `:75` row 1.7 (the spec's PU 30 ns and CU 33 ns): the chip-alone figures are TR-634's 30 MHz (= 33 ns, PU, room temperature, 5 V), TR-799 p.7's 33 MHz (= 30 ns, PU, room temperature) and TR-709 Table 3's CU 32 ns at 4.5 V, 25 °C (row 2). So the spec's PU 30 ns matches TR-799, not TR-634, and its CU 33 ns is 1 ns off TR-709 | READ | HIGH |
| 6 | TR-634 | p.5 (printed 4) Table 3 | "Performance Improvement by PU", append in ESP: PSI-II 167 ns, 15 steps; 0.8-µm PSI-II 100 ns, 15 steps; **PU 60 ns, 11 steps** | `psi3_hw_spec.md:159-160` and `pimm_pipeline_spec.md:276` (11 steps, TR-799, against 13, TM-862 / IPSJ118810): a second Mitsubishi source for 11; and the PSI-II cycle: 167 ns here against 155 ns in `pimm_pipeline_spec.md` §9's PSI-II row | READ | MED |
| 7 | TR-634 | p.2-3 (printed 1-2) | Already in our specs, now from the chip paper: 32K-word WCS; the D-stage OPT RAM table holds "a start address of a microprogram routine and a nano-code"; ARF a copy of RF; the S stage's three data-typing functions (entry-address modify by the R operand's tag against an immediate; multi-way offset by that tag; two-way condition by the E operand's tag) and its two dereference cases. **It is the paper `pimm_pipeline_spec.md:288` lists as not held** (title and authors match; the TR does not print the venue, so "= CICC'91" is INFERENCE) | `pimm_pipeline_spec.md:288` (move to held); its reference [7] is the ICCD'90 paper, still not held | READ p.3-4; OCR p.2 | MED |
| 8 | TR-709 | p.27 (printed 26) Table 4 | Append, KLIPS (parallel / sequential language): PIM/m one PE **833 / 1510**; PSI-II 179 / 430; Pegasus ~350 (sequential). p.4 (OCR): "the CPU board of the PIM/m is now tuned for 16.7 MHz operation" | the KLIPS rows of `pimm_pipeline_spec.md` §9: 833 at 60 ns = 20 cycles a KL1 step (agrees); KL0 1510 = 11 steps, not 1282 = 13 | READ | MED |
| 9 | **TR-797** Wada, Ichiyoshi, Rokusawa, IDA* with stack-splitting load balancing on PIM/m, 1992-08 | p.5 (printed 4): Fig. 2, Table 1, Table 2 | The 15-puzzle start state of Fig. 2 (`2 _ 10 5 / 15 13 8 4 / 6 14 3 9 / 1 7 12 11`, goal 1..15 with the blank last); Table 1: seven problems [A]-[G] with search depth, iterations and the final iteration's node count ([A] 43, 6, 262,019); Table 2: 1-PE and 256-PE times on PIM/m ([A] 411.2 s and 4.8 s) | `reconstruction_survey.md` REC-A6 (FGCS'92 PIM/m benchmarks incl. the 15-puzzle, grade B; a KLIB 15-puzzle is held): an output oracle | READ; check below DERIVED; "Fig. 2 is [A]" INFERENCE | MED |
| 10 | **TR-491** Yoshida, "Remote Object Access Mechanism", 1989-10 (25 pp.; the later, longer version of the held TR-283) | p.8, p.21-23 | ROAM's interface classes `remote_object` (complete global objects) and `as_remote_object` (incomplete); each external method calls `:g_call`, which dispatches to `:r_call` (proxy) or `:l_call` (original); user-redefinable: create a proxy, freeze / melt an incomplete object, the extra field. Fig. 6 the message data representation (integer X'0010, atom by name X'0030, string X'0*0#, heap vector X'0*60, list X'0070, stack vector X'0*80, class object X'FF10 by name, exported / imported instance X'FF20 / X'FF30 with a GOID); Fig. 9 a sample ESP class `test` with `nature remote_object`. p.12-13: a PSI-NET and a TCP-IP version; PSI-NET packets up to 4,200 bytes, TCP 1,024 | `gaps.md:374` CLS-remote_object (needed by kappa2; today "PROSE TR-057 p7, TR-283 p9"): the class's protocol, its sibling class and a printed caller | OCR (p.8, p.12-13, p.21-23; images not opened, so the hex codes are OCR only). **The held TR-283 already prints most of this** (OCR via `tools/ocr_grep.py`: p.9 the two classes and their inheritance, p.19 `:l_call` clauses, p.20 `X'FF10` class name string); TR-491 adds `:g_call` / `:r_call` and the user-redefinable list | LOW |
| 11 | **TR-081** Taguchi et al., INI compound LAN, physical network and bridge protocol, 1984 (Japanese; **TR-082**, held in master, is its English twin and is not cited in `lia_net.md`) | p.4 (printed 3), p.8 Fig. 3, p.9 Table 1-2 | LIA address = subnetwork address + node-address-in-subnetwork (the Ethernet node address); terminal number unique in its LIA; process number unique in its terminal; Fig. 3 lays them out node address, terminal number, process number. Table 1: the Ethernet destination field carries a multicast bit and the LIA address; multicast off = intra-subnetwork, on = inter-subnetwork (bridged), the broadcast LIA address, and an intra-subnetwork broadcast (node "don't care") | `lia_net.md:85` (the four-byte order Net, LIA, Terminal, process: INFERENCE; the printed hierarchy supports it, no widths given); `lia_net.md:66` ("the frame layout is printed nowhere": the destination-field part is printed, for the 1984 INI design) | READ | MED |
| 12 | **TR-713** Hawley, "The Concurrent Constraint Language GDCC and Its Parallel Constraint Solver", 1991-11 | p.15-16 App. A, p.17-18 App. B | App. A: the GDCC source of the ellipse example and its query (`alloc(0,X,Y), alloc(1,A), ellipse:start(P1,P2,P3,P4,p(X,Y)), ...`); **App. B: "Result of Compiling Ellipse Example", the KL1 the GDCC compiler emitted** (`:- module ellipse.`, `'$$gdcc$$'/0`, `start/6` ..., `alg#ask` suspensions) | `docs/ifs_apps.md:530` gdcc (RUNS-DIFFERS) and `:570` robot (RUNS-NO-ORACLE: it compiles `.gdcc` files): a printed compiler-output oracle for the held GDCC compiler, if it compiles this source (its version is not stated: INFERENCE) | READ p.17; OCR p.15-16, 18 | MED |
| 13 | **TR-894** Fujita et al., 「MGTPによる有限代数の新事実の発見」, 1994-10 | p.7 (printed 6) Table 3 | Search branches before and after the heuristics, and the number of solutions: 10-queens 312,612 / 4,942 / 724; 11-queens 1,639,781 / 21,528 / 2,680; QG5(4)-QG5(12) after: 1, 1, 3, 6, 33, 239, 7,026, 51,899, 2,749,676 branches, 0, 1, 0, 3, 1, 0, 0, 5, 0 solutions. p.8-9: QG1-QG7 defined, more tables | `docs/ifs_apps.md:270-279` mgtp (RUNS-DIFFERS on reductions; "the right models"): a model-count and branch-count oracle, if the held MGTP runs QG5 (not checked) | READ p.7; OCR p.8-9 | LOW |
| 14 | **TR-569** KL1 Programming Workshop '90 proceedings (190 pp.) | p.70-74 (printed 57-61), §4.1 Fujise (MRI), 「PIMOSの資源管理におけるストリームの扱いについて」 | PIMOS's resource tree: task handler, I/O handler, monitor, filter; the parent-child termination rules (a resource ends only with its parent's permission and after its children end; after granting, the parent sends nothing more on that stream) | background for the held PIMOS objects (`gaps.md` PIMOS rows REC-O1/O2); no model row depends on it. Also skimmed (OCR): §4.5 Chikayama (p.91-94, printed 78-81), the early KL1 shoen spec `execute(Goal, Control, Result, Tag)` and `raise(Info, Data, Tag)`, and "a type mismatch in a guard builtin fails, it raises no exception": the held KL1 manuals already define the later form. The rest of the 190 pages was not read; a keyword search of its OCR found no co-LODEX section (`LODEX`, `putl`: no hit), so the handoff's colodex `putl/2` question is not answered here | OCR (contents page p.12 READ) | LOW |
| 15 | TR-799 (held; the spec's `docs/nonlocal/tr/TR-0799.pdf`), read again for C1-C4 | p.7 (printed 6) | "TLB replacement method is a least recently used algorithm" (both TLBs). Not in `pimm_pipeline_spec.md` §8 (rows 8.3-8.4 give size and sets only) | `pimm_pipeline_spec.md:197-198`; `bsv/PimKl1Cu.bsv`'s TLB, if it models replacement | READ | LOW |
| 16 | TR-557 Onishi, Inamura, perpetual-suspension detection (Japanese) | p.3-4 | The Japanese twin of TR-530 (already read, `literature_gaps.md:1388`): `exception(Info, Goal, ^NewGoal)` on the report stream; maximal goals only | none new | OCR | LOW |

The other 25 fully OCR'd reports gave nothing for a model row: TR-778 (bypassing transit PEs,
a proposal: `%read` / `%answer`, the merger's one-way `%put`), TR-660 / TR-674 (WTC state
change of a process pool across PEs; English and Japanese; TR-737 is held), TR-736 / TR-823
(WTC termination detection with combining), TR-445 / TR-497 (KL1 clause indexing),
TR-486 (Multi-PSI export / import tables, WEC), TR-338 / TR-413 / TR-394 / TR-342 (LRC and
MRB GC studies), TR-412 (structure handling, the "chonan" scheme), TR-589 (Ueda and
Chikayama on the design of KL1), TR-702 (ParaGraph's animation, Fujitsu), TR-734 (the
earlier IDA* on PIM/m), TR-747 (KL1 to C, the KLIC scheme), TR-760 and its June twin TR-779 (VPIM's design, the
FGCS'92 paper `literature_gaps.md` already cites as H92), TR-884 (PIM/p load balancing),
TR-891 (PIM/c load balancing), TR-617 (IPSJ 42nd: four pages, co-LODEX only), TR-054
(KL1 first-version concept, 1984), TR-772 / TR-773 (the parallel application programs,
overview). All LOW.

### The TR-797 check

A 30-line Python IDA* (redo from this paragraph): the Manhattan distance, no move back to
the previous square, on Fig. 2's start state. It finds the optimum at depth **43**, after 5
iterations (bounds 35, 37, 39, 41, 43). Run exhaustively at bound 43 (every node with
g + h <= 43 counted once when it is entered, the search not stopped at a solution), it
enters **262,019** nodes and finds 16 solutions. Table 1 prints [A]: depth 43, **6**
iterations, 262,019 nodes. So the node count matches exactly and the depth matches; the
iteration count does not (5 against 6: the paper may start one bound lower or count the
last exhaustive pass as its own, not stated). One fitted case, so "Fig. 2 is problem [A]"
stays INFERENCE. As an oracle for a held 15-puzzle: start state, depth 43, and 262,019
nodes in the last iteration under this counting rule.

## 2. Contradictions with our current model

| # | Ours | What the TR says | Note |
|---|---|---|---|
| C1 | `docs/pimm_pipeline_spec.md:200` row 8.6 "A 32-entry stack caching the top of the trail stack" (Giho91), and `:269` | TR-709 p.9 "up to 16 addresses"; p.26 Table 3 "16 entry x 32 bit" (the PIM/m CU's own paper). **TR-799, which the spec already cites (`docs/nonlocal/tr/TR-0799.pdf`), says the same**: PDF p.7 (printed 6) "the "Trail Buffer" with 16-word x 32-bit RAM" (READ) | Giho91 PDF 115 (printed 109(1161), READ in this pass) does say **「Trail Buffer という32エントリのスタック」**: 32 entries, not a width. So two Mitsubishi CU descriptions give 16 (TR-709, and TR-799, whose §III repeats TR-709's text, so not independent) and one gives 32 (Giho91, same group, same year); the thesis gives 16 for PSI-III. A source conflict, unreconciled; 16 has the CU chip's own feature table behind it |
| C2 | `ref/psi3/kl0_count.py:333` (`self.trb`: "(cell, its word before)"), `:417-423` (undo writes the saved old word back); `bsv/Psi3MBox.bsv:4-5` (an entry holds the address and the old word, OURS); `psi3_hw_spec.md:144` ("The papers say only that the CU resets it") and `:192-193` (2,048 entries, stops when full) | TR-709 p.15 (printed 14): undo pops an **address**, and the word written there comes from the **data bus**, i.e. from the PU; Table 3: 16 x 32 bit | Not new against our spec: Giho91 109(1161) and TM-856 p.2 (both held) already say the CU pushes the address and does the reset write itself, as row 8.6 records; the model diverges from its own spec. The model's result is the same while the PU's data-bus word equals the old word ({gundf or lundf, its own address}, as `psi3_hw_spec.md:144` already notes), so this changes the mechanism, not the boot's outcome. Which register drives the data bus at the held undo words (08c7-08c9) is not printed: INFERENCE |
| C3 | `docs/pimm_pipeline_spec.md:69` row 1.1: 65 ns "the worst case; 60 ns (16.7 MHz) is the typical figure", citing "TR-799 calls 16.7 MHz typical" | TR-634 p.4 Table 1 "Frequency (worst condition) 16.7 MHz" and p.3 "at a 16.7-MHz operation (worst condition)" (PSI-UX); TR-709 p.4: "the CPU board of the PIM/m is now tuned for 16.7 MHz operation". TR-799 PDF p.10 (printed 9) does say "16.7-MHz operation (typical condition)" and "KL1 at 16.7 MHz under typical condition" (READ) | **A conflict between two Mitsubishi papers, not an error in our row**: TR-634 (1991-03) calls 16.7 MHz the worst condition, TR-799 (1992-08) the typical one. Add it to `pimm_pipeline_spec.md` §10. The owner's rule (1 µinstr per 65 ns, Giho9106's figure for the built machine) is not touched |
| C4 | `docs/pimm_pipeline_spec.md:221`, the PSI-II row: 155 ns | TR-634 p.5 Table 3: PSI-II 167 ns (and 0.8-µm PSI-II 100 ns); its text: factor 3.78 = 1.67 (technology) x 2.27 (architecture). TR-799 PDF p.10: factor 3.51 = **1.55** x 2.27 (OCR; the same page READ for C3), which fits 155 ns. Likewise the PU alone at room temperature: TR-634 "30-MHz", TR-799 PDF p.7 "33-MHz" (READ) | Two Mitsubishi papers differ; the spec follows TR-799 / TM-862. KLIPS 179 / 430 agree in both (TR-709 Table 4). Record in §10, not reconciled |
| C5 | `docs/pimm_pipeline_spec.md:288` lists Machida et al., "A 1.5 MLIPS 40-bit AI Processor" as not held | TR-634 is a paper of that title and authors | INFERENCE that it is the CICC'91 paper (venue not printed) |

## 3. What each HIGH finding would let the next agent do (INFERENCE, not done here)

- Record the trail-buffer size as a source conflict (16 in TR-709 / TR-799, 32 in Giho91; C1), lean to 16, and decide the model's
  entry (address only, the PU supplies the reset word: C2) in `kl0_count`, `Psi3MBox.bsv` and
  the PIM/m CU, with an injection that tells the two apart only where the data-bus word is
  not the old word (none known in the held runs: the reason it is OURS today).
- For MC-OPEN-1 (203a CCF 1b on an ECR cell): the chip's unify_write is a write plus an
  unconditional push of the address. Nothing in TR-709 makes the write conditional on the
  cell being unbound. Whether a write to an ECR address goes to the DCM at all is not in
  TR-709 (the ECR is not a CU resource it names).
- MISC_NOP_WORDS: compare the code the held words put in MCR (set_misc_command, CCF 0e) at
  new_module's 1edc-1ede with Table 2: 12 = clear_I_Cache would confirm the purge reading;
  0e's operand at those words was not looked up in this pass.

## 4. Coverage

**How candidates were chosen.** Every title in `TRlist.html` was read and marked against the
targets of the brief: PIM/m and PSI-III hardware and microcode, PIMOS and SIMPOS internals,
KL1 / ESP semantics, the CITED-ONLY rows of `named_not_held.md` §4-§6, the reconstruction
grades, and printed oracles for programs we run. 32 titles were OCR'd whole first; then pages
1-3 of the other 633 not-held reports were OCR'd and searched by keyword (PSI-III, PSI/UX,
SIMPOS, PIMOS, microprogram / マイクロプログラム, firmware / ファームウェア, FEP, SCSI,
window / ウィンドウ, PIM/m, KL0, and the §4-§6 names: LESSON, IS3, QR/ESP, LINUGA, Fileman,
SEMACS, PROTON, ASTRON, GCL, SUP-INF, Coordinator, ROAM, 資源管理). The Japanese OCR is
poor, so the titles stay the main triage for Japanese reports; a keyword miss there is not
a negative.

**Boot rows.** No TR bears on the gaps.md BOOT rows (the CSP / PIMOS boot): none of the
hardware TRs prints a boot or IPL sequence.

**What the keyword pass found beyond the rows above:** nothing new (abstract level only for
the 633, and for the 25 fully OCR'd reports listed after the table, whose text was grepped,
not read). Its hits were the
reports already OCR'd whole, the overviews (TR-196, TR-473, TR-852, TR-854, TR-865: PIMOS
and PIM/m named, no new figures seen in pages 1-3), TR-668 (Kappa-P's design, the
parallel DBMS of `kappa_p`), and the A'UM papers (TR-308, TR-335). No §4-§6 name occurs
in a not-held TR except ROAM (TR-491, row 10) and 資源管理 (TR-569, row 14).

**Priority-3 application reports, OCR'd from page 4 on**: TR-743 (HELIC-II: the case and
rule representation with examples, no run output seen), TR-713 (row 12), TR-750 (GDCC's
parallel solver: `pony_and_man(5,14,Ponies,Men)`, timing tables on PIM/m and Multi-PSI),
TR-761, TR-885 (MGTP: evaluation tables), TR-894 (row 13), TR-635, TR-652, TR-831 (AYA:
the language, no session; `aya` stops on a missing `ayaparse`, which none of them names),
TR-785, TR-792 (MENDELS ZONE: the environment and its design method; neither prints a TSL
formula for the spc pane, the open owner question in `psi/MENDELS_STATE.md`), TR-567,
TR-699 (co-LODEX on a multiprocessor), TR-668 (Kappa-P), TR-369 (computer-room problem
solving). Apart from rows 12-13, none prints a session or an output that one of our runs
could be checked against.

**Held reports.** The 226 held TRs were not re-swept in this pass (the brief excludes only
the literature review's 73 and the trtm-read reports; the held set was left for time).
A spot check by page citation (a `TR-NNN ... p.` or `trNNNN ... p.` in a pim doc; a regex,
so it misses citations under another name) found 25 priority-2 titles
held but never cited by page: TR-045, 052, 075, 082, 112, 142, 219, 247, 327, 353, 354,
393, 436, 478, 487, 493, 556, 563, 656, 670, 714, 796, 839, 840, 907. Of these, this pass
looked at three: TR-082 (row 11: the English twin of TR-081, unused by `lia_net.md`),
TR-714 (the same paper as IPSJ24478, which `pimm_pipeline_spec.md:46` already reads), and
TR-799 (rows 1-2, C1-C4; it is cited by page, but not for its trail buffer). TR-283 was
checked for row 10. TR-670 is cited under another name: it is Nakashima's thesis
(`pu_acquisition_targets.md:4`, `:50`), the specs' "thesis p.". TR-796, 839 and 840 are in
the literature review. The other 18 are not checked here: TR-493 (KL1-B on PIM,
the "high-level machine language"), TR-556 (KL1 execution control on PIM) and TR-353 (an
OS written in an object-oriented language: SIMPOS) look the most likely to matter.

**Not on disk.** `TRlist.html` has 895 entries and 891 PDFs are on disk. Seven numbers in
the list have no PDF in `lit/trtm/`: TR-246, 389, 460, 564, 659, 742, 799; of these TR-564,
TR-742 and TR-799 are held as `docs/nonlocal/tr/TR-0NNN.pdf`. (Three PDFs, TR-618, 621,
622, did not parse out of the list's HTML and were missed by the first passes; page 2 of each was
OCR'd at the end: a parallel cooperative design method (618), an attribute and term formalism
(621), a Multi-PSI parallel experiment (622). All LOW on that page alone.)

**Scratch** (volatile, not committed: `/private/tmp/claude-501/s/027026293201/scratchpad/trsweep/`):
`titles.txt` and `list.txt` (the title list marked held / cited), `ocr/NNNN/p-*.txt` (all
OCR), `notes.md`. The TR-797 check is restated in full above, so it can be redone without it.

## Follow-up (2026-12-29)

- TR-709 is the PIM/m CU chip and names no other machine; PSI-III sharing it is INFERENCE
  (`docs/pimm_pipeline_spec.md` §8 "Which machine"). C1, C3, C4, C5 recorded in that spec
  (rows 1.1, 8.6, the append table, §10, §11).
- Row 4 / §3's MISC_NOP_WORDS question: the held words put **02** in MCR at 1edc (1eda's EM1;
  observed {INT, 2} at 1edc in f4_count's boot), so 1edd-1ede are clear_D_Cache (a D-cache
  write-back over the new module's code), not clear_I_Cache (12). `ref/pu/pu.py` relabelled; no
  behaviour change (ref/pu has no cache).
- C2: the PSI-III model's trail entries are now addresses and undo writes {lundf | gundf,
  address} (`ref/psi3/kl0_count.py` trb_reset_word, `bsv/Psi3MBox.bsv`). At the undo words
  08c7-08c9 the MDR select picks MDR1, which holds 08c4's read_TRBAR count: the PU does not
  drive the old word, so the reset word is built from the address (tag rule INFERENCE).
