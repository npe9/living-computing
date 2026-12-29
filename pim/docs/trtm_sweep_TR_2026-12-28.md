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
| Fully OCR'd (every page), chosen by title | 32 (640 pages) |
| Read on the page image (the rows below say which pages): TR-709, TR-634, TR-797, TR-491, TR-081, TR-569 (contents), and the held TR-799 for the cross-check | 7 |

## 1. Findings, ranked

| # | Report | PDF page | What it gives | Affects | Label | Value |
|---|---|---|---|---|---|---|
| 1 | **TR-709** Yasuda et al. (Mitsubishi), "An Intelligent Cache Memory Chip Suitable for Logical Inference", 1991-11. The PIM/m CU chip | p.9 (printed 8) | "The trail buffer, which can hold up to **16 addresses** of assigned variables, is a cache of the trail stack." It stores **addresses**; it supplies the address of the variable to reset; TRBAR counts the entries | `pimm_pipeline_spec.md:200` and `:269` (32 entries, Giho91), `psi3_hw_spec.md:143` (size conflict "not reconciled") and `:192` (open item 3) | READ | HIGH |
| 2 | TR-709 | p.26 (printed 25), Table 3 | "Trail Buffer **16 entry x 32 bit**". Also: I-cache TLB 32 entries x 2 ways, tag 22 b x 256, data 40 b x 1024; D-cache TLB 32 x 2, tag 22 b x 1024, data (off-chip) 40 b x 4096; write-back; SEC-DED ECC; operating cycle **32 ns at 4.5 V, 25 °C**; I-cache ready 27 ns, data 17 ns; D-cache ready 4 ns (next cycle); 610 K transistors, 361-pin PGA | the same rows; `pimm_pipeline_spec.md:75` row 1.7 (what "chip cycle" means); `:270` (TLB "64 entries" against "32 x 2": the same) | READ | HIGH |
| 3 | TR-709 | p.24 (printed 23), Table 1; p.15-16 (printed 14-15) | **The D-cache command codes** (5 bits, bus DCCOM): 00 nop, 05 undo, 06 reset_TRB, 07 read_TRBAR, 08 read, 0e set_misc_command, 0f cancel, 10 write, 18 unify_write, 1d execute_misc_read, 1f execute_misc_write. I-cache (2 bits, ICCOM): 0 nop, 1 fetch, 2 set_PC, 3 nop. Semantics: **undo** "pop Trail Buffer (TRB); then data and address buses input data to Data Cache Memory (DCM). register -1 in TRBAR"; **unify_write** "write the data from data bus in DCM according to address data from address bus, write same address data in TRB; +1 is registered in TRBAR"; read_TRBAR reads the count; reset_TRB writes 0 to TRBAR | rassy's CCF names (`ref/pu/pu.py:125-129`): 05, 06, 07, 0e, 18, 1d, 1f agree code for code (rassy 18-1b, 1c, 1e add register selects the table does not list). `gaps.md:162` MC-OPEN-1 (203a CCF 1b unify_write "semantics undecided"); `psi3_hw_spec.md:104` (the push INFERENCE); `ref/psi3/kl0_pu.py:282-291` | READ | HIGH |
| 4 | TR-709 | p.25 (printed 24), Table 2; p.16-17 | **The misc commands** (code in MCR, run by execute_misc_read / _write): 00 re_execute_D_Cache (a D access suspended by a TLB miss), 02 clear_D_Cache (invalidate, writing back a dirty block), 09 TRB: pop TRB / push TRB, 10 re_execute_I_Cache, 12 clear_I_Cache (the ICM line at IPC), 17 ICM: read_ICM / write_ICM, 19 IPC: read_IPC / write_IPC. "The processor element can maintain all resources by these miscellaneous commands" | `ref/pu/pu.py:130-144` MISC_NOP_WORDS (new_module's 1edc-1ede: "an instruction-cache purge would fit; UNPROVEN"); `psi3_hw_spec.md:143` ("a full buffer must be handled somehow": push / pop TRB by misc command is a way, INFERENCE) | READ | HIGH |
| 5 | **TR-634** Machida, Ando, Ikenaga, Nakashima, Maeda, Nakaya (Mitsubishi), "A 1.5 MLIPS 40-Bit AI Processor", 1991-03. The PU chip | p.4 (printed 3) Table 1; p.3 (printed 2) §5.1 | "Frequency (**worst condition**) 16.7 MHz", "System performance 1.51 MLIPS"; text: 1.5 MLIPS in append "at a 16.7-MHz operation (worst condition)"; "30-MHz chip operation at room temperature with a 5-V power supply"; 384 K transistors, 361-pin PGA, 16.3 x 13.6 mm | `pimm_pipeline_spec.md:69` row 1.1 reads 16.7 MHz as the *typical* figure and 65 ns as the worst case; `:75` row 1.7 (30 ns = the chip alone at room temperature: TR-634 says so in words) | READ | HIGH |
| 6 | TR-634 | p.5 (printed 4) Table 3 | "Performance Improvement by PU", append in ESP: PSI-II 167 ns, 15 steps; 0.8-µm PSI-II 100 ns, 15 steps; **PU 60 ns, 11 steps** | `psi3_hw_spec.md:159-160` and `pimm_pipeline_spec.md:276` (11 steps, TR-799, against 13, TM-862 / IPSJ118810): a second Mitsubishi source for 11; and the PSI-II cycle: 167 ns here against 155 ns in `pimm_pipeline_spec.md` §9's PSI-II row | READ | MED |
| 7 | TR-634 | p.2-3 (printed 1-2) | Already in our specs, now from the chip paper: 32K-word WCS; the D-stage OPT RAM table holds "a start address of a microprogram routine and a nano-code"; ARF a copy of RF; the S stage's three data-typing functions (entry-address modify by the R operand's tag against an immediate; multi-way offset by that tag; two-way condition by the E operand's tag) and its two dereference cases. **It is the paper `pimm_pipeline_spec.md:288` lists as not held** (title and authors match; the TR does not print the venue, so "= CICC'91" is INFERENCE) | `pimm_pipeline_spec.md:288` (move to held); its reference [7] is the ICCD'90 paper, still not held | READ | MED |
| 8 | TR-709 | p.27 (printed 26) Table 4 | Append, KLIPS (parallel / sequential language): PIM/m one PE **833 / 1510**; PSI-II 179 / 430; Pegasus ~350 (sequential). p.4: "the CPU board of the PIM/m is now tuned for 16.7 MHz operation" | the KLIPS rows of `pimm_pipeline_spec.md` §9: 833 at 60 ns = 20 cycles a KL1 step (agrees); KL0 1510 = 11 steps, not 1282 = 13 | READ | MED |
| 9 | **TR-797** Wada, Ichiyoshi, Rokusawa, IDA* with stack-splitting load balancing on PIM/m, 1992-08 | p.5 (printed 4): Fig. 2, Table 1, Table 2 | The 15-puzzle start state of Fig. 2 (`2 _ 10 5 / 15 13 8 4 / 6 14 3 9 / 1 7 12 11`, goal 1..15 with the blank last); Table 1: seven problems [A]-[G] with search depth, iterations and the final iteration's node count ([A] 43, 6, 262,019); Table 2: 1-PE and 256-PE times on PIM/m ([A] 411.2 s and 4.8 s) | `reconstruction_survey.md` REC-A6 (FGCS'92 PIM/m benchmarks incl. the 15-puzzle, grade B; a KLIB 15-puzzle is held): an output oracle | READ; check below DERIVED; "Fig. 2 is [A]" INFERENCE | MED |
| 10 | **TR-491** Yoshida, "Remote Object Access Mechanism", 1989-10 (25 pp.; the later, longer version of the held TR-283) | p.8, p.21-23 | ROAM's interface classes `remote_object` (complete global objects) and `as_remote_object` (incomplete); each external method calls `:g_call`, which dispatches to `:r_call` (proxy) or `:l_call` (original); user-redefinable: create a proxy, freeze / melt an incomplete object, the extra field. Fig. 6 the message data representation (integer X'0010, atom by name X'0030, string X'0*0#, heap vector X'0*60, list X'0070, stack vector X'0*80, class object X'FF10 by name, exported / imported instance X'FF20 / X'FF30 with a GOID); Fig. 9 a sample ESP class `test` with `nature remote_object`. p.12-13: a PSI-NET and a TCP-IP version; PSI-NET packets up to 4,200 bytes, TCP 1,024 | `gaps.md:374` CLS-remote_object (needed by kappa2; today "PROSE TR-057 p7, TR-283 p9"): the class's protocol, its sibling class and a printed caller | READ p.8 p.21-23 (OCR elsewhere) | MED |
| 11 | **TR-081** Taguchi et al., INI compound LAN, physical network and bridge protocol, 1984 (Japanese; **TR-082**, held in master, is its English twin and is not cited in `lia_net.md`) | p.4 (printed 3), p.8 Fig. 3, p.9 Table 1-2 | LIA address = subnetwork address + node-address-in-subnetwork (the Ethernet node address); terminal number unique in its LIA; process number unique in its terminal; Fig. 3 lays them out node address, terminal number, process number. Table 1: the Ethernet destination field carries a multicast bit and the LIA address; multicast off = intra-subnetwork, on = inter-subnetwork (bridged), the broadcast LIA address, and an intra-subnetwork broadcast (node "don't care") | `lia_net.md:85` (the four-byte order Net, LIA, Terminal, process: INFERENCE; the printed hierarchy supports it, no widths given); `lia_net.md:66` ("the frame layout is printed nowhere": the destination-field part is printed, for the 1984 INI design) | READ | MED |
| 12 | **TR-569** KL1 Programming Workshop '90 proceedings (190 pp.) | p.70-74 (printed 57-61), §4.1 Fujise (MRI), 「PIMOSの資源管理におけるストリームの扱いについて」 | PIMOS's resource tree: task handler, I/O handler, monitor, filter; the parent-child termination rules (a resource ends only with its parent's permission and after its children end; after granting, the parent sends nothing more on that stream) | background for the held PIMOS objects (`gaps.md` PIMOS rows REC-O1/O2); no model row depends on it | OCR (contents page p.12 READ) | LOW |
| 13 | TR-799 (held; the spec's `docs/nonlocal/tr/TR-0799.pdf`), read again for C1-C4 | p.7 (printed 6) | "TLB replacement method is a least recently used algorithm" (both TLBs). Not in `pimm_pipeline_spec.md` §8 (rows 8.3-8.4 give size and sets only) | `pimm_pipeline_spec.md:197-198`; `bsv/PimKl1Cu.bsv`'s TLB, if it models replacement | READ | LOW |
| 14 | TR-557 Onishi, Inamura, perpetual-suspension detection (Japanese) | p.3-4 | The Japanese twin of TR-530 (already read, `literature_gaps.md:1388`): `exception(Info, Goal, ^NewGoal)` on the report stream; maximal goals only | none new | OCR | LOW |

The other 19 fully OCR'd reports gave nothing for a model row: TR-778 (bypassing transit PEs,
a proposal: `%read` / `%answer`, the merger's one-way `%put`), TR-660 / TR-674 (WTC state
change of a process pool across PEs; English and Japanese; TR-737 is held), TR-736 / TR-823
(WTC termination detection with combining), TR-445 / TR-497 (KL1 clause indexing),
TR-486 (Multi-PSI export / import tables, WEC), TR-338 / TR-413 / TR-394 / TR-342 (LRC and
MRB GC studies), TR-412 (structure handling, the "chonan" scheme), TR-589 (Ueda and
Chikayama on the design of KL1), TR-702 (ParaGraph's animation, Fujitsu), TR-734 (the
earlier IDA* on PIM/m), TR-747 (KL1 to C, the KLIC scheme), TR-760 (VPIM's design, the
FGCS'92 paper `literature_gaps.md` already cites as H92), TR-884 (PIM/p load balancing),
TR-891 (PIM/c load balancing), TR-617 (IPSJ 42nd: four pages, co-LODEX only), TR-054
(KL1 first-version concept, 1984), TR-772 / TR-773 (the parallel application programs,
overview). All LOW.

### The TR-797 check

`scripts/ida.py` (scratch, not committed): IDA* with the Manhattan distance, no move back to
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
| C1 | `docs/pimm_pipeline_spec.md:200` row 8.6 "A 32-entry stack caching the top of the trail stack" (Giho91), and `:269` | TR-709 p.9 "up to 16 addresses"; p.26 Table 3 "16 entry x 32 bit" (the PIM/m CU's own paper). **TR-799, which the spec already cites (`docs/nonlocal/tr/TR-0799.pdf`), says the same**: PDF p.7 (printed 6) "the "Trail Buffer" with 16-word x 32-bit RAM" (READ) | Three Mitsubishi papers and the thesis give 16; only Giho91 gives 32. Giho91's "32" may be the entry width (32 bits, an address), not the count; Giho91 was not re-read in this pass, so that reading is INFERENCE |
| C2 | `ref/psi3/kl0_count.py:333` (`self.trb`: "(cell, its word before)"), `:417-423` (undo writes the saved old word back); `bsv/Psi3MBox.bsv:4-5` (an entry holds the address and the old word, OURS); `psi3_hw_spec.md:144` ("The papers say only that the CU resets it") and `:192-193` (2,048 entries, stops when full) | TR-709 p.15 (printed 14): undo pops an **address**, and the word written there comes from the **data bus**, i.e. from the PU; Table 3: 16 x 32 bit | The model's result is the same while the PU's data-bus word equals the old word ({gundf or lundf, its own address}, as `psi3_hw_spec.md:144` already notes), so this changes the mechanism, not the boot's outcome. Which register drives the data bus at the held undo words (08c7-08c9) is not printed: INFERENCE |
| C3 | `docs/pimm_pipeline_spec.md:69` row 1.1: 65 ns "the worst case; 60 ns (16.7 MHz) is the typical figure", citing "TR-799 calls 16.7 MHz typical" | TR-634 p.4 Table 1 "Frequency (worst condition) 16.7 MHz" and p.3 "at a 16.7-MHz operation (worst condition)" (PSI-UX); TR-709 p.4: "the CPU board of the PIM/m is now tuned for 16.7 MHz operation". TR-799 PDF p.10 (printed 9) does say "16.7-MHz operation (typical condition)" and "KL1 at 16.7 MHz under typical condition" (READ) | **A conflict between two Mitsubishi papers, not an error in our row**: TR-634 (1991-03) calls 16.7 MHz the worst condition, TR-799 (1992-08) the typical one. Add it to `pimm_pipeline_spec.md` §10. The owner's rule (1 µinstr per 65 ns, Giho9106's figure for the built machine) is not touched |
| C4 | `docs/pimm_pipeline_spec.md:221`, the PSI-II row: 155 ns | TR-634 p.5 Table 3: PSI-II 167 ns (and 0.8-µm PSI-II 100 ns); its text: factor 3.78 = 1.67 (technology) x 2.27 (architecture). TR-799 PDF p.10: factor 3.51 = **1.55** x 2.27 (OCR; the same page READ for C3), which fits 155 ns. Likewise the PU alone at room temperature: TR-634 "30-MHz", TR-799 PDF p.7 "33-MHz" (READ) | Two Mitsubishi papers differ; the spec follows TR-799 / TM-862. KLIPS 179 / 430 agree in both (TR-709 Table 4). Record in §10, not reconciled |
| C5 | `docs/pimm_pipeline_spec.md:288` lists Machida et al., "A 1.5 MLIPS 40-bit AI Processor" as not held | TR-634 is a paper of that title and authors | INFERENCE that it is the CICC'91 paper (venue not printed) |

## 3. What each HIGH finding would let the next agent do (INFERENCE, not done here)

- Close the trail-buffer size conflict at 16 for both machines (C1), and decide the model's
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

The rest of this section records what the title triage and the pages-1-3 OCR found beyond
the rows above. (Filled in by the second pass below.)
