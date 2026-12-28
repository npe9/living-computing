# Stretch microarchitecture plan: from ISA model to the real machine

Written 2026-09-03 on the owner's instruction: *"make the microarchitecture
the same as the original stretch, this includes pipelining and the other
tricks they did."* This supersedes the founding scope statement in
`bsv/README.md` ("ISA-level correctness, not the famous pipelined
microarchitecture"). Everything the project built up to this point --
the STRAP assembler, the listing oracle, and above all the suite of
verbatim 1961 diagnostic programs -- becomes the correctness oracle for
the rewrite.

## 1. Scope: a cycle-accurate replica, every documented feature, and the folklore

**Target (owner's instruction, 2026-09-03): a cycle-accurate replica of
the IBM 7030 Stretch that corresponds to every documented feature and
to the folklore.** That means:

- *Cycle-accurate*: for any program, the model's clock count matches
  what the real machine's documented timing says -- IBM's Performance
  Characteristics tables and worked examples, Blosk's and the CE
  manual's timing charts, and vol.2's measured benchmarks are the
  oracles; a discrepancy is a bug in the model until a source shows
  the document was wrong.
- *Every documented feature*: everything the Reference Manual, the
  pocket card, Buchholz, Blosk, the CE manuals and the diagnostics
  describe the machine as doing -- the whole instruction set including
  what is unimplemented today (floating-point arithmetic, decimal VFL,
  radix conversion, EXIC, LVE/SVA/RNX/LVS, bit branching, swap (
  backward transmit is built, 2026-10-22), all I/O and channel
  functions), the interrupt
  system with its mask and left-most-one priority, boundary
  protection, the interval timer and time clock, the maintenance
  console's manual controls and repeat mode, ECC and parity checking
  with their indicators, memory interleaving and the bus priorities,
  the look-ahead's forwarding, recovery and housecleaning, the
  I-box's branch guess and updated indicators, index storage's
  destructive read and two-cycle write, the two arithmetic units and
  their register sharing.
- *The folklore*: the behaviors the machine was known for, which the
  documents describe as consequences rather than features -- that
  successful branches empty the buffers and cost a refetch; that a
  store close to a fetch stalls or forwards; that consecutive stores
  fight over the single LAAR; that a VFL crossing a word boundary
  costs extra levels; that I-box instructions load recovery levels
  and can leave the E-box idle; that the machine appears sequential
  despite everything in flight; that it delivered less than the
  promised speed (the performance figures in Perf. Char. §2 and
  Buchholz §15.7 are part of the record, not embarrassment to hide).
  §1a below is the running inventory of both, each with its source
  and status, and grows whenever a source turns up something new.

The 7030 was built from ~170,000 transistors in current-mode logic with
ECC on every memory word and parity on every internal register. The
model reproduces the machine at the level its own designers described
it: the functional units, their registers and buses, the buffering
between them, the interlocks that keep out-of-sequence execution
invisible, branch guessing and recovery, and the cycle timing of each
unit. It does not reproduce gate-level logic or physical clock
distribution; the error-checking hardware is modeled as the pipeline
stages it occupied plus the indicators and interrupts it raised (the
"I checker" takes a cycle whether or not there is an error), with the
correction algorithms themselves modeled only insofar as a diagnostic
exercises them.

### 1a. Feature and folklore inventory (living)

Status: **done** = modeled and tested, the whole row; **partial**; **planned** (a
milestone names it); **open** = no milestone; **no-source** = searched, not printed.

**Refreshed 2026-11-24 (`fidelity_plan.md` step 0.2), from the code and the suite, not from the
table.** Each row's status now opens its Status cell in bold (done / partial / planned / open /
no-source), and the new fourth column names its evidence (a deck in `tests/run_tests.sh` or a
grep of `bsv/`) and the `fidelity_plan.md` milestone that closes it; "no milestone" is said where
none does. "Done" now means the row's WHOLE claim: a row whose own text says "for FP", "as
budgets", CHOSEN or RECONSTRUCTION is partial. The older status text is kept after the new
status, as history. Corrections from `ibox_la_spec.md` §12 (items 2, 4, 5, 6, 7) were applied
after reading the page images (R23-9732 PDF 76, 77, 84, 85 at 150 and 300 dpi, 88, 94, 274).
The last five rows are new, from `ibox_la_spec.md` and `sau_pau_spec.md`.

**Audited 2026-12-28** (`completion_plan.md`): 8 done, 38 partial, 3 planned. Four rows changed status and
say so. In these rows the status holds but the text is behind the code, so trust the plan and
the code: units (`mkPAU` exists), decimal VFL, branch refetch, recovery, four levels, internal operand, immediate compare,
pseudo-stores, interrupts, Address Invalid, protection, ECC (IJ is set), VFL times.

| Item | Source | Status | Evidence; what closes it |
|---|---|---|---|
| Six interleaved 16K-word 2.1 µs memory units, MBCU busy handling | Buchholz §14.1/14.3 | **partial** (was: done). done (stage 1); 8-channel priority partial | `bsv/StretchMemory.bsv` mkMemoryUnit/mkMBCU, `InstalledWords` 98304, `memCycleClocks` 7, `memReadClocks` 5; every deck runs through it (`make run` smoke test; `decks/la_timing_loads.strap` pins it). AGAINST THE CE, R23-9732 §4 Procedure 1, printed 1-3 (PDF 274, page image checked 2026-11-24): the Busy trigger "is on for 1800 nanosec" (6 clocks, not 7); the same page names the six CSUs A0, A1, B0-B3. Perf. Char. printed 3-15 gives a 2.2 µs recycle and 1 µs readout; the CE prints the 5th SP pulse for an LA level and the 5th-6th for 1Y/2Y (`ibox_la_spec.md` §12 item 7). CYCLE SETTLED 2026-12-25 (`fidelity_plan.md` A11a): 6 clocks busy + 1 to reselect = 7; the model did 8 until then. Read latency: owner decision there. Closes: **A11** (8-channel priority, the exchange as a requester) |
| Bus return tags per requester | Blosk p.19 | **done** (was: LA levels planned). done for operand/1Y/2Y; LA levels planned (3) | `StretchMemory.bsv` `RetTag`/`NumTags` = 7 (0 operand, 1-2 1Y/2Y, 3-6 levels); `StretchStorage.bsv` `laReq`/`laReady`/`laResp` map level k to tag 3+k; `decks/ibox_supply.strap` (an FP level read yields to a waiting 1Y/2Y fetch). The exchange is not a requester: row "Exchange", **A11** |
| Instruction fetch beats a look-ahead load for the memory bus. FP: on Fig 3.1.21 FPL2E is turned on under "NOT IC FETCH PRIORITY" on one column AND unconditionally ("COND FPL2E TON", 28.13.21.1) on column A of the "ZL FP4 OR ZL FP6" bus; "BLOCK TYPE 2 LD TO LA" (28.13.33.1) also hangs unconditionally off its column (CORRECTED 2026-11-24 from "FPL2E only under NOT IC FETCH PRIORITY", `ibox_la_spec.md` §12 item 5). The IF sequencers' E.M latch is wired "TO LA LD SEQ VFL2-VFL5", FPL3/4, FPR3/4, FPDD and "TO FLLI TON CKT", and on the same page it prints "BLOCK FLLI TURN ON" (FLLI is a full-word LA load that puts "Z 0-17 TO MAB") | R23-9732 Fig. 3.1.21 (PDF 85), Figs 3.1.1/3.1.3 (PDF 63/65), Fig. 3.1.27 (PDF 91); Blosk printed p.30 (PDF 32) | **partial**. partial (2026-11-17): FP levels yield (`fpYields`, StretchStorage `memCtl`). VFL/connective levels do not: their receiving logic is not drawn and no VFL gate is printed (read 2026-11-18, `docs/NEXT.md` "ATLAS: I-BOX SUPPLY"). FLLI is not modeled as such. 2026-11-24: `fpYields` (StretchStorage `memCtl`) yields EVERY FP level's read to a waiting instruction fetch, and so rests on the gated term alone; the FP4/FP6 path's unconditional FPL2E says that path does not test the priority, so the sourcing of that yield rests on the gated box alone. Both boxes carry the same ALD (28.13.21.1), whose logic page, which combines them, was not read: whether the model over-applies the yield on the FP4/FP6 path is DERIVED and open, not shown. Which FP operations ride ZL FP4/FP6 is not established either | `fpYields` in `bsv/StretchStorage.bsv`; `decks/ibox_supply.strap`. Page image PDF 85 checked 2026-11-24 at 300 dpi: both column-A boxes are fed straight from the column line, no hexagon above. Closes: **A6** (the fetch leg, `atlas_oracle.md` item 15) for the FP path; the VFL levels and FLLI are in no milestone (VFL receiving logic not drawn: no-source so far, `NEXT.md` "ATLAS: I-BOX SUPPLY") |
| 1Y/2Y instruction buffers, I-checker cycle, program-store compare | Blosk pp.10, 15, 21 | **partial** (was: done; the compare is conservative, and the CE's IRCY/PIRCY recovery is not modelled). done (2a); compare is conservative | `mkInstrBuffers` in `bsv/StretchIBox.bsv`; `decks/la_timing_loop.strap`, `decks/store_into_prepared_instr.strap`. The CE draws PROGRAM STORE COMPARE -> TON IRCY REQ TGR / TON PIRCY TGR on Figs 3.1.13 sh.2-3, 3.1.20, 3.1.21 (`ibox_la_spec.md` §2.5). Closes: **A9** (PIRCY/IRCY are listed with recovery, `ibox_la_spec.md` §9) |
| Successful branch empties the buffers and refetches | Perf. Char. p.3-17, Blosk p.35 | **partial**. done (2a); overlap of the refetch inside CB's sequence planned (2b/3) | `decks/la_branch_guess.strap`, `decks/la_timing_loop.strap`. Closes: **A7** (CB 16/15 clocks, BXL/BAL). 2026-11-28, A7 part 2: a successful branch to its own fall-through now refetches too (`ExecDone.branched`); CB and index-indicator Bind charged by `bsv/StretchBranchTiming.bsv` (PDF 112 within 1 on 20 of 24 cells); BAL recorded open, `fidelity_plan.md` A7 |
| Per-class I-box instruction times (tables 4-8) | Perf. Char. §3 | **partial** (budgets, not stages). done as budgets (2b) | `iboxCycles` in `bsv/StretchTiming.bsv`; `decks/la_timing_loop.strap`, `decks/prep_floor.strap`. Closes: **A8** |
| FP/VFL preparation cycles; VFL SAU equation | Blosk figs 6-7; Perf. Char. tables 2-3 | **partial**. done as budgets (2b); overlap with E-box planned (3/4). SINCE 2026-11-25 the byte term, z and the recomplement of L/LWF decimal and `+`/`+MG` come from `mkSAU`'s stepping (`fidelity_plan.md` A3 (b)) | `eboxClocks` in `bsv/StretchTiming.bsv` (Table 3 as budgets). Closes: **A3** (the SAU steps), **A8** (preparation as stages) |
| Y-to-Z transfer, index fetch, modification, WBC as explicit register stages | Blosk pp.13-14, 31; CE figs 3.1.6-3.1.24. The index word is read ("XS READ P", 24.00.09.1) in the transfer phase, before decode, on Figs 3.1.6, 3.1.8 and 3.1.9 but not drawn on 3.1.7; half-word pairing (IHW) Figs 3.1.14, 3.1.22 (`ibox_la_spec.md` §2.1) | **partial** (2026-12-28, was: planned): the stage modules exist (`StretchIBoxStages.bsv`), all act in the load clock | No Y-to-Z, modification or WBC stage in `bsv/` (a case-insensitive grep of `bsv/*.bsv` for "y-to-z" and for "ytoz": 0 hits). Closes: **A8** |
| Index storage destructive read, 2-cycle write, word 17 timer/clock | Blosk p.11 | **planned**. planned (2c) | Not modelled in `bsv/StretchIBox.bsv`. Closes: **A8** |
| Updated indicator register; index-indicator branches resolved in the I-box | Blosk p.17; R23-9732 Figs 3.2.14, 3.2.21 (a store to $IND gates the modified index indicators into the updated index indicator register, "START IND REG TIMER") and 3.2.23 (HSCLN OVER restores it from the indicator register), `ibox_la_spec.md` §2.4, §2.6 | **partial** (2026-12-28, was: planned): index-indicator branches resolve in the I-box, no separate register | Not modelled (index indicators live in `ind`). Closes: **A8** |
| Arithmetic-conditional branch guessed not taken; wrong-way recovery | Buchholz §15.2; Perf. Char. p.3-23; R23-9732 Fig 3.2.24 (PDF 116, LAOP 11: the ABC compares the indicator with the I box's guess and sets BRANCH or PSEUDO-INTERRUPT RECOVERY), Fig 3.2.18 | **partial** (was: done; by snapshot, not recovery levels). done (3c); since A9 (a), 2026-11-30, from recovery levels (`StretchRecovery.bsv`), not a snapshot; the levels' occupancy is not modelled | `decks/la_branch_guess.strap`, `decks/la_guess_target_index.strap`. Closes: **A9** |
| Four look-ahead levels, five counters, tags, indicators, IC per level | Buchholz §15.3; R23-9732 Figs 3.2.1, 3.2.3, 3.2.4-3.2.14, 3.2.25 (IAUC, OCC, TBC, ABC, SCC, each with its own advance flow; the interlock is ANTICIPATORY, a counter may move onto its predecessor's level in the step the predecessor leaves it, Figs 3.2.1, 3.2.6, 3.2.25; `ibox_la_spec.md` §2.2) | **partial**. partial (3a): levels, in-order removal, fetch-ahead; the five counters' separate interlocks are collapsed into head/tail | `mkLookAhead` in `bsv/StretchLookAhead.bsv`; `decks/la_timing_loads.strap`, `decks/la_timing_loop.strap`. Closes: **A5** (a level per part), **A8** (the five counters) |
| The arithmetic unit never indexes: a look-ahead level holds op code, operand, indicators and instruction counter, and no address or index field; the instruction unit forms the address, requests the operand and puts a store's address in the look-ahead address register | Buchholz §15.3-15.5 (printed pp.238-241, PDF 263-266); 7101 CE manual R23-9732 Fig. 3.2.2 (PDF 93: the load pulses gate tag bits, op code, indicators, IC and data into a level) | **partial** (was: done; by the model's own device, the level holds an address where the machine's holds the operand). done (2026-11-15), by the model's own device: the level carries the I-box's indexing (`LaCarry`: effective address, and VFL length/byte size/offset after the second index) and the E-box is dispatched the instruction with its index fields cleared, so an I-box index write no longer waits for a pending level (`levelIndexedBy` removed; `decks/index_after_level.strap`). Still the model's and not the machine's: the level holds an address where the machine's holds the fetched operand; progressive indexing reads its register in the E-box under `progressiveWrites`/`progressivePending`; and a pending level that stores into word 11, 12 or 16-31 holds ALL preparation until it retires (`storeWait`, 2026-11-16: the 7101's STORE WAIT, R23-9732 Figs 3.1.13 sheets 2-3, 3.1.20 and 3.1.21 for an FP store, PDF 76/77/84/85, and Fig 3.1.24, PDF 88, for a VFL class-2 store, keyed on the store's own address; the I-unit recovery request is on 3.1.13 sh.2-3, 3.1.20 and 3.1.21 only (CITATION CORRECTED 2026-11-24, `ibox_la_spec.md` §12 item 6); it replaced `indexStorePending` and closed an I-box index instruction overtaking such a store, `decks/index_after_index_store.strap`). What releases STORE WAIT and the I-unit recovery's time are not on those pages; the model releases it at the store's retirement and charges nothing | `LaCarry` (`bsv/StretchTypes.bsv`), `storeWait`; `decks/index_after_level.strap`, `decks/index_after_index_store.strap`. Closes: **A5** (levels as the machine's), **A6** (the operand in the level) |
| STORE WAIT and I-unit recovery: preparing a store whose own address is word 11, 12 or 16-31 turns on STORE WAIT; an FP store also requests an I-unit recovery (IRCY) | R23-9732: FP stores, "ZOAR EQ 11 +12 + 16 - 31" -> TON STORE WAIT TGR and TON IRCY REQ TGR (28.42.51.1, 28.42.72.1) on Figs 3.1.13 sheets 2 and 3, 3.1.20 and 3.1.21 ("ZOAL", ZL side) (PDF 76, 77, 84, 85; printed 1-26, 1-27/1-28, 1-41/1-42, 1-43/1-44); Fig 3.1.20 adds "BLOCK STORE WAIT TGR TOF". VFL stores: Fig 3.1.24 (PDF 88, printed 1-49/1-50), hexagons "W EQ 11 + 12 + 16 - 31" and "ZL 11 + 12 + 16 - 31" -> "VFL 5 CL 2 COND STORE WAIT" (28.21.71.1), and NO recovery request. CE Table 3.4.1 (PDF 183): "STORE WAIT LA TO 16-31 OR 11&12". CITATIONS CORRECTED 2026-11-24 (`ibox_la_spec.md` §12 item 6; it had cited 3.1.24 for the recovery request) | **partial**. partial (2026-11-16): `storeWait` holds all preparation while a pending level stores into 11, 12 or 16-31, released at its retirement; the recovery is not charged. What STORE WAIT blocks and what releases it are not on those pages. `decks/index_after_index_store.strap` | `storeWait`/`storeWaitWord` in `bsv/StretchIBox.bsv`; `decks/index_after_index_store.strap`, `decks/vfl_cross_storewait.strap`. Page images PDF 76, 77, 84, 85, 88 checked 2026-11-24. What RELEASES STORE WAIT is **no-source** (searched: Figs 3.1.6-3.1.24, 3.2.1-3.2.27, Table 3.4.1, the OCR of the whole manual; `ibox_la_spec.md` §11 item 2); the model's release at retirement agrees with Perf. Char. p.3-21 and Blosk p.19 (DERIVED, §2.4). Closes: **A9** (the IRCY recovery and its cost, `ibox_la_spec.md` §9) |
| LAAR, forwarding, store-close-to-fetch cases (1)-(3) | Buchholz §15.4; Perf. Char. pp.3-20..21 (also fetch-to-fetch forwarding: "the fetch address is gated into LAAR unless the latter is busy", p.3-21); R23-9732 Fig 3.2.2 sheet 1 (PDF 93, "IS LAAR COMPARE ENABLED", "ADDRESS COMPARE", only its NO exit drawn) | **partial**. partial (3a/3b): same-word waits and Y invalidation; no data forwarding yet. Case (1), a store into a prefetched instruction: DONE 2026-11-17 -- rl_prepare's `instrStored` does not prepare an instruction whose word a pending level stores, nor while `recentStore()` reports it (CHOSEN: the wait is at the stored instruction, not at the store's decoding). The base model failed it latently; `decks/store_into_prepared_instr.strap` | `decks/store_into_prepared_instr.strap`, `decks/cm_adjacent_offsets.strap`, `decks/ebox_register_close_to_fetch.strap`. The forward itself is drawn on no CE page: **no-source** in the CE (`ibox_la_spec.md` §11 item 3); Perf. Char. and Blosk p.21 describe it. Closes: **A6** |
| One LAAR: busy from store-level loading until the store operand is "available, ... checked, and accepted by the MBCU"; internal-operand fetches (3, 5-12) take it too and free it sooner; a second LAAR instruction waits at decoding; a store into index storage stops decoding until the new contents arrive; repeated "to memory" operations queue for it | Perf. Char. Vol. 1 printed pp.3-19..3-21 (PDF 37-39, page images). AGAINST IT, TWO LAARs: R23-9732 Fig 3.2.1 (TYPE 3 load enabled unless "BOTH LAARS BUSY") and Fig 3.2.2 sheet 2 (PDF 94, printed 2-4, page image checked 2026-11-24: "I BOX WILL LOAD LAAR 1 OR 2"; "LAAR 1 BUSY" NO -> "SET FROM 1 & LAAR 1 BUSY", YES -> "SET FROM 2 & LAAR 2 BUSY": fixed priority, not round-robin), Fig 3.2.12 (the FROM tag picks the LAAR the TBC sends); `ibox_la_spec.md` §12 items 2, 4; Vol. 2 PDF 41 (printed 34D), PDF 104 (environmental test: ST alone 4.82 us, with three adds between it costs nothing) | **partial**. partial, 2026-11-17: modelled for FP levels (`StretchCore.bsv` laarRetire and the rl_prepare gate; `StretchTiming.bsv` laarCheckClocks 0.6 us documented, laarStorePost a FIT on PDF 48 per destination, held out on PDF 49-51); the index-store decode stop for every class (`xstoreFreeAt`). An E-box-register fetch wait (words 7-15 after the E-box finishes) was tried and not kept: it is weakly sourced and gained about a clock. (The FP internal-operand wait of 2026-11-17, below, is narrower: FP levels and addresses 3, 5-12 only, sourced to p.3-20, timed by the store path.) The PAST T MOVE failure first blamed on it was a collision on the shared /tmp tape file between concurrent runs; with a private STRETCH_TAPE it passes. VFL/connective levels not gated, since their E-box charges are back-to-back fits that already contain the queuing. Open: M+/M+MG to memory (PDF 69 +3.97, PDF 100 +6.31; their index-storage stores take the index remainder since 2026-11-17). Diagnosed 2026-11-18, not built: a trace puts the store path at the documented 8 clocks, so the surplus is the fetch leg (read latency against Buchholz p.206's 1.6 us, the body address, instruction-fetch priority) plus, on PDF 100, forwarding (p.3-22, Blosk p.21), about 3 clocks, which no page times (`docs/atlas_oracle.md` item 15). Also open: VFL I-box and WB XOVR stores. LFT, a "to memory" operation ($FT is memory, p.3-20; p.3-21 and Vol. 2 PDF 41 name it), takes the LAAR and ST's memory remainder since 2026-11-17, and waits for it at the head (RECONSTRUCTION, against p.3-21's wait at decoding). D/ ($RM, PDF 41's pp. 48, 79) is in the same list and is not built. Examined 2026-11-18: R23-9732 Fig. 3.2.21 (PDF 113) sends its remainder through the FP store ABC, inhibited on a zero divisor. Holding the LAAR moves PDF 55/86 D/ from exact to +2 with the check alone, or +11 with ST's remainder. With the second divide cycle not counted (V3), D/ stays exact, and `/` and `R/` go +1 → −1. That is an open RECONSTRUCTION, so nothing is built (`docs/atlas_oracle.md` item 14). An indexed FP operand in index storage, prepared out of the index-store hold, spends 2 + 2 clocks in series (RECONSTRUCTION, PDF 69's 4 clocks). `decks/fp_to_memory_laar.strap`. `docs/atlas_oracle.md` "Closing the residuals" items 2 and 10 | `laarRetire`, `xstoreFreeAt` in `bsv/StretchCore.bsv`; `decks/fp_to_memory_laar.strap`. VFL stores take a LAAR too, through VFL loader 4 ("COND VFL 4 T3", Fig 3.1.24), and an external store frees it at the SCC's STO DATA TIMER (Fig 3.2.26), after the ABC (`ibox_la_spec.md` §7). Closes: **A6** (every store level), one LAAR or two is owner decision 2 in `fidelity_plan.md` |
| The I-box decodes while the E-box executes: a VFL decode is 3.6 us (12 clocks, two LA levels), an FP decode 1.2 us (4 clocks); the level-load and removal clocks are not extra | Perf. Char. Vol. 1 printed pp.3-17, 3-18 (PDF 35-36); Vol. 2 PDF 177-182 (immediate compares print 12 at every field up to 32 bits) | **done**. DONE 2026-11-17: `StretchCore.bsv` `ib` counts `ibusy` down in rl_au_remove, rl_exec_resume (a level's read) and rl_idx_write, as `eb` does for `ebusy`; rl_prepare loads `2 * iboxCycles - 1` (the load clock is the decode's first). The model's floor was 14 clocks, now 12. Not in rl_io / rl_xmit / rl_tail_write (CHOSEN). `decks/prep_floor.strap`; `docs/atlas_oracle.md` "Closing the residuals" item 7 | `ib`/`ibusy` in `bsv/StretchCore.bsv`; `decks/prep_floor.strap` |
| An FP operand in index storage passes the I-Checker's "I-box data error check" at decoding, 0.6 us | Perf. Char. Vol. 1 printed p.3-19 item 2 (PDF 37); Vol. 2 PDF 42, 64 (I-BOX columns 6.0 clocks against a 4-clock FP decode) | **done**. DONE 2026-11-17: `StretchTiming.bsv` fpIboxCheckClocks, +2 preparation clocks for an FP fetch from words 16-31. Before the floor fix the model reached the printed 6 through the two lost clocks. `decks/prep_floor.strap` | `fpIboxCheckClocks` in `bsv/StretchTiming.bsv`; `decks/prep_floor.strap` |
| An internal operand (3, 5-12) is not available at decoding; its fetch uses the store mechanism (LAAR, check) | Perf. Char. Vol. 1 printed p.3-20 (PDF 38); p.3-19 items 4, 8 | **partial** (FP only). DONE for FP 2026-11-17: `StretchCore.bsv` headReady's `intWait` holds the head until `fpInternalOperandClocks` (= laarCheckClocks + laarStorePost's internal remainder, the ST $R fit reused, not refitted) after the E-box finishes (`eboxDoneAt`). Held out on the $R columns of PDF 73-101: F+, E+ exact, +, K within 0.5, L +1. VFL INTERNL (+4 on the 7030) not changed. Since 2026-11-17 the fetch also waits for the LAAR to be free of the store before it (`intFrom`; one LAAR, p.3-21): LFT $R −11.53 → −0.53, M+ $R −5.06 → −3.07. `decks/fp_internal_operand.strap`, `decks/fp_to_memory_laar.strap`; `docs/atlas_oracle.md` items 8, 10 | `intWait`, `intFrom` in `bsv/StretchCore.bsv`; `decks/fp_internal_operand.strap`, `decks/fp_to_memory_laar.strap`. VFL INTERNL not gated. Closes: **A6** |
| A store into index storage is time-consuming whatever the operation | Perf. Char. Vol. 1 printed p.3-21 (PDF 39) | **partial** (FP only, words 16-31 only). DONE for FP 2026-11-17: `laarRetire` gives every FP store into words 16-31 laarStorePost's index remainder (the ST fit), so M+ and M+MG to $X9-$X12 take it; their memory and $R stores still do not (PDF 69 prints M+ to memory below ST). PDF 69/70 I-BOX unindexed median −18.18 → −1.18, indexed −22.22 → −5.22. Still 16-31 only here (and in `fpIboxCheckClocks`), though p.3-20 puts $IT and $TC (words 1, 2) in index storage too: CHOSEN, open. `docs/atlas_oracle.md` item 9 | `laarRetire` in `bsv/StretchCore.bsv`; `decks/fp_to_memory_laar.strap`. Closes: **A6** |
| Index storage is words 1, 2 and 16-31; 11 and 12 are internal registers | Perf. Char. Vol. 1 printed p.3-20 (PDF 38): "an internal operand address is ... address 3, or an address between 5 and 12 inclusive ... $IT, $TC and $0 through $15 are in index storage" | **partial** (words 1 and 2 untested). DONE 2026-11-17 for the decode hold: StretchCore `indexStorageWord` (1, 2, 16-31) replaces STORE WAIT's set (11, 12, 16-31) in `laarRetire`'s `xstoreFreeAt`. Word 11 measured (vfl_cross_special_words 404 → 389 alone); words 1 and 2 moved no pin and no deck is known to exercise them: untested | `indexStorageWord` in `bsv/StretchCore.bsv`; `decks/vfl_cross_special_words.strap` (word 11). Closes: **A6** |
| SHF time grows with the shift amount: 4 cycles for a shift of 3 or less, +1 for each further 4, +1 execution | Perf. Char. Vol. 1 Table 2 (printed p.3-4, PDF 22); Vol. 2 PDF 72 | **partial** (an indexed amount is not seen). DONE 2026-11-17: `StretchTiming.bsv` eboxClocks, 5 + n/4. PDF 72 is exact except at SHIFT 12 (+0.5). An indexed amount is not seen. `docs/atlas_oracle.md` "Closing the residuals" item 6 | `eboxClocks` in `bsv/StretchTiming.bsv`; atlas PDF 72. Closes: **A4** (the PAU shifter, 4 right a period, Fig 3.8.6, `sau_pau_spec.md` §11) |
| The FP divide skips over 0s and 1s and selects one of three divisor multiples (1, 3/4, 3/2) from 3 remainder bits and 5 divisor bits (Fig. 14.11), at most six shifts per add cycle and dummy shift cycles beyond six, about 3.5 quotient bits a cycle; reduction cycles are two clocks; the shift counter is loaded with 47 or 48 after the trial reduction; a zero divisor ends a divide, divide double or reciprocal divide after two clocks of execution | Buchholz, Planning a Computer System, pp.213-216 (PDF 238-241), Figs. 14.11-14.13; R23-9732 fig. 3.8.15 sheets 1-3 (PDF 239-241, printed 8-16 to 8-19); Perf. Char. Vol. 1 Table 2 (printed pp.3-4, 3-5, PDF 22-23); Vol. 2 PDF 41 ("about 10 us") | **partial** (the length only; the quotient still comes from restoring steps; RECONSTRUCTION). DONE 2026-11-17 for the LENGTH: `mkDivBox` walks the algorithm one reduction loop a clock beside its restoring divider and charges Table 2's divide row from it (`bsv/StretchPAU.bsv (was StretchDivBox.bsv)`, "THE 7030'S REDUCTION LOOP"). Atlas /, R/ +1 (as `*`), D/ exact. The answer still comes from restoring steps. RECONSTRUCTION: the counter-loading cycle counted as a loop. | `mkDivBox` in `bsv/StretchPAU.bsv (was StretchDivBox.bsv)`; `decks/fp_arith_f217a.strap`. Divide bits per cycle ARE sourced (Buchholz Figs 14.11-14.12; `sau_pau_spec.md` §2 item 5, §8 item 2). Closes: **A4** |
| An indexed FP operand in index storage costs one more I-box cycle (0.6 us): the index register and the operand are two reads of index storage | Perf. Char. Vol. 1 printed pp.3-17, 3-18, 3-23; Vol. 2 PDF 42, 64, 73 (I-BOX columns +0.6 us indexed) | **done**. DONE 2026-11-17: `StretchTiming.bsv` fpIndexedIboxClocks, +2 preparation clocks; + L LWF exact on PDF 42, 64, 65, 73, 95. `docs/atlas_oracle.md` "Closing the residuals" item 5 | `fpIndexedIboxClocks` in `bsv/StretchTiming.bsv`; atlas PDF 42, 64, 65, 73, 95 |
| An immediate compare (KI ... KFEI) does not step through its own immediate bytes: 10 + 2(b − 24/y), read row by row | Perf. Char. Vol. 2 PDF 177-182 | **partial** (the inverted-sign early end is not modelled). DONE 2026-11-17 as a measurement at the atlas operands (`StretchTiming.bsv` eboxClocks, kFamily). The inverted-sign early end (PDF 127-132, 177-182: 12/14 clocks) is not modelled because eboxClocks sees no data. `docs/atlas_oracle.md` "Closing the residuals" item 4 | `eboxClocks` kFamily in `bsv/StretchTiming.bsv`. Closes: **A3** (the compare's early exit, Fig 3.11.12, `sau_pau_spec.md` §10) |
| I-box instructions load index-recovery pseudo-store levels | Perf. Char. p.3-22; Blosk p.33; R23-9732 Figs 3.2.19 (LAOP 02/04/06 pseudo-stores), 3.2.22 (housecleaning resets their LF tag, PDF 114), 3.2.25 (the SCC steps past a level with LF on, PDF 117), 3.2.27 (the SCC writes them, PDF 119; a pseudo-store NULLIFIES the other store levels to the same index address, 35.31.03.1); so the I box writes index storage at once and the old contents go back only on recovery (A9 (b) step 2, 2026-12-01: the I box's own stores into words 16-31 are such writes, not SCC stores: Perf. Char. Vol. 1 Tables 4, 6-8, PDF 29-32, no LAAR "to XS"); `ibox_la_spec.md` §2.4, §2.6 | **partial**. partial (3c; 2026-11-20; A9 (a) 2026-11-30): since A9 (a) the model loads RECOVERY LEVELS, each holding the old contents of what changed (at most two index words and the index indicators), and a look-ahead level keeps only its position among them (`mkRecoveryLevels`, `bsv/StretchRecovery.bsv`); the per-slot snapshot record is gone. Still the snapshot's semantics (every writer loads a level, not only the I-box), and their per-level cost and occupancy are not charged (`fidelity_plan.md` §A9) | `rl_int_recover` in `bsv/StretchCore.bsv`; `decks/int_recovery_undo.strap`, `decks/la_branch_guess.strap`, `decks/int_recovery_levels.strap`, `decks/int_recovery_index_stores.strap`. The nullify rule is the recovery's "oldest level after the position" (`StretchRecovery.since`), pinned by int_recovery_index_stores case 7 (2026-12-01). Not modelled: the pseudo-store's look-ahead slot and the SCC's level-by-level write-back. Closes: **A9** |
| Interrupt recovery / housecleaning | Buchholz §15.6 (printed pp.246-247, PDF 271-272); Perf. Char. Vol. 1 printed pp.3-22..3-24 (PDF 40-42), PDF 11, 63; CE figs 3.2.22-23 (PDF 114-115: the HSCLN timer per level, the execution units polled and a VFL in pre-execution rejected, HSCLN OVER's phase order, `ibox_la_spec.md` §2.6); in NOOP mode a no-op'd store level drains in order (Figs 3.2.5, 3.2.14) | **partial**. partial (2026-11-20, §1c 5f "INTERRUPTION RECOVERY"): an interruption raised by the level that just completed cancels the younger levels, restores the index words and index indicators and returns the counter (`rl_int_recover`); an I-box store run ahead waits in a store level and is housecleaned (second milestone, same day); NOT when a store was made ahead into words 0-15 or by T/RNX (since A9 (b), 2026-11-30, a store into an index word 16-31 is given back by the recovery levels; `decks/int_recovery_levels.strap`; an EX / EXIC no longer starts in the two clocks before an older level's interruption is seen, since A9 step 7 (c), 2026-12-04, StretchCore `execOpsWaitWindow`, `decks/int_recovery_exic.strap`), NOT for other sources, housecleaning not timed (docs/NEXT.md) | `rl_int_recover` in `bsv/StretchCore.bsv`; `decks/int_recovery_undo.strap`, `decks/int_recovery_resume.strap`, `decks/int_recovery_store.strap`, `decks/int_recovery_exic.strap`, `decks/fp_box_interrupt_landing.strap`. No NOOP mode in `bsv/` (grep "noop" in StretchLookAhead/StretchCore: 0). Housecleaning's DURATION is **no-source** (Figs 3.2.22-3.2.23 print none; Perf. Char. pp.3-23..3-24 none; `ibox_la_spec.md` §11 item 4). Closes: **A9** |
| Serial and parallel arithmetic units, A/B and C/D registers | Buchholz §14.4 (p.208: one register file, AB and CD; p.209 Fig 14.6: the SAU's byte-pair step, 0.6 µs; p.210 Fig 14.7: the PAU's 100-bit adder, a shifter of 4 right / 6 left a cycle, 12 multiplier bits a cycle through four CSAs); R23-9732 Figs 3.8.1-3.8.20 (PDF 225-244), 3.11.1-3.11.14 (PDF 255-268); `sau_pau_spec.md` §2, §10, §11 | **partial**. `mkSAU` BUILT 2026-11-25, half (a) (`fidelity_plan.md` A3): one module, one register set, absorbing `mkDecBox`, `mkVflBox` and `mkCvtBox` at their old rates (no clock moved). HALF (b) STARTED 2026-11-25: L/LWF decimal and `+`/`+MG` both radices are STEPPED, 2 clocks (0.6 µs) a pass with Table 3's z and recomplement terms, and own their time (the `eboxClocks` row's byte term is not charged for them; `fidelity_plan.md` A3 (b) has the atlas deltas). NOT DONE: the same for the M+ family, K family, SRD's round and the converter; a byte-wide datapath (the sum is still 16 digits a clock inside the stepped time); `mkPAU` (A4) | `bsv/StretchSAU.bsv` (`mkSAU`; `mkSauAddTb`, `mkSauMulTb`, `mkSauCvtTb`, `mkSauMixTb`, `mkSauStepTb`). No `module mkPAU` in `bsv/`; the boxes it absorbs exist: `mkFpBox`, `mkDivBox`, `mkFpDivBox`, and `mkSAU`'s multiplier. Closes: **A3** (b), **A4** (`mkPAU`) |
| Floating-point arithmetic (all ops), timing per table 2 and CE figs 3.8.x | Ref. Manual pp.78-94; CE 3.3.x/3.8.x | **partial** (was: partial with divide, double precision, root, LFT, `*+` and F+ open). ARITHMETIC: every operation now executes and is checked against IBM's own diagnostic -- jb_af1c F207 (load double), F208/F209 (add double, magnitude), F214X (multiply double), F215 (LFT), F216 (`*+`), F217/F217W/F217X (divide, divide double, reciprocal divide), F218 (store root), F212X (F+, add to fraction), F219 (noisy mode) all run on the model. TIMING is what is left: `*+` mean −1.64 to −28, D+/D+MG to −37 (`fidelity_plan.md`), and the 1962 charts disagree with Table 2 for SRD (3 periods against 4), `*+` (11 or 14 against 20) and D/ (`/` + 5 against + 6), `sau_pau_spec.md` §8 items 7-8. Earlier text: partial (4c): single-precision L/LWF/+/+MG/M+/M+MG/ST/K/KMG/KR/KMGR/*/E+/E+I/SHF; divide, double precision, root (SRT), LFT, *+, F+ open. K compare VERIFIED against jb_af1c F202A1-6/A15-20 (all of AL/AE/AH, normal + XFN/XFP ranges). jb_af1c F202G (KR Compare-for-Range, p.45) RUNS and passes (`fp_compare_f202g.strap`, `verify_fp_compare_g_listing.py`): `Z,$IND` clears indicators (b1a6ad0), `BB1,$AH` sets the gate (63721f1), and KR was fixed to p.91 -- it sets AE to "accumulator low" and leaves AL and AH unchanged (the range path had wrongly set AH := acc>=opnd). Discriminating on KR's AE via G15. (F202G's own operands do not distinguish the AH-leave-vs-set aspect -- its AH-preset sub-tests all have cmp>=0 -- but p.91 mandates leaving AH.) | `decks/fp_arith_f207a.strap` ... `fp_arith_f219e.strap` (in `tests/run_tests.sh`, "on the model" for F202 and F204-F219; F200 is an encoding check only, `verify_fp_signmods.py`; F201 and F203 are not in the suite). `tests/audit_opcode_coverage.py`, run 2026-11-24: 117 mnemonics, 0 unimplemented; the only fail-loud `$display` left in `bsv/` is the interruption-instruction one (row "Interrupt system"), `decks/ce_vol2_sqrt_check.strap`, `pau_srte30.strap`. Closes: **A4** |
| Decimal VFL, radix conversion, VFL multiply/divide | Ref. Manual pp.58-74; CE 3.11.x (PDF 255-268). Buchholz p.208 (1962): "Decimal multiplication and division are not built in"; the Reference Manual makes decimal `*`, `*+` and `/` the LTRS action (printed pp.67-70) | **partial** (was: open). ARITHMETIC DONE: decimal L, LWF, +, +MG, M+ family, ST, SRD, K family, LTRS and decimal `*`/`*+`/`/` as its action, LFT, CV, LCV, LTRCV, DCV, and binary VFL `*` and `/`, through `mkDecBox`, `mkCvtBox`, `mkVflBox` (one unit, `mkSAU`, since 2026-11-25) (G2.3 stages 1-3 built 2026-11-16, `NEXT.md` "DECIMAL VFL ARITHMETIC (G2.3)"). NOT DONE: the rates are not the drawn ones -- `decDigitsPerCycle` (32 bits a clock) and `cvtBitsPerCycle` (16) against the SAU's byte pair per 0.6 µs and one digit or bit a pass (`sau_pau_spec.md` §8 item 6); what the SAU does with a decimal byte that is not a digit is open; the boxes are one serial unit, `mkSAU`, since 2026-11-25, but at the boxes' rates | `decks/vfl_decimal_add.strap`, `vfl_decimal_compare.strap`, `vfl_ltrs.strap`, `vfl_lft_decimal.strap`, `vfl_st_decimal.strap`, `vfl_dcv.strap`, `load_converted.strap`, `vfl_convert.strap`, `vfl_multiply.strap`, `vfl_divide.strap`, `vfl_divide_box.strap`. Closes: **A2** (the VflCommit split), **A3** (`mkSAU` absorbs the three boxes) |
| Branch on Bit (BB/BB1/BBN/BBZ/BZB/BZB1/BZBN/BZBZ): test one bit anywhere in storage, take the branch if it matches instruction bit 62, then set the bit per bits 60-61 whether or not the branch was taken | Ref. Manual p.41; X22-6533 pocket card "BRANCH ON BIT" | **done**. executed, including a BB that changes an INDICATOR-register bit (word 11, positions 20-63, p.41 -- folded into `ind` rather than the no-op writeWord(11)) (StretchExecute BitBranch arm; `decks/bb_branch_on_bit.strap`, `bb_indicator.strap`, `verify_bb_encoding.py`, `verify_bb_listing.py`) | `decks/bb_branch_on_bit.strap`, `decks/bb_indicator.strap`, `decks/bb_branch_if_off.strap` |
| **EX** (with LA drains, table 6; Ref. Manual pp.49-50: subject instruction may not change the interruption state or the IC -- EXE indicator) | Ref. Manual pp.49-50; Perf. Char. table 6 | **partial**. **executed, 2026-09-25** (StretchExecute's EX arm + mkEBox's subject swap + the EXE suppression in the five branch arms; `decks/ex_subject.strap`, `ex_exe.strap`, `ex_exe_bind.strap`, `ex_monitor.strap`). USA's 1 ms end and p.50's two exceptions while DISABLED built 2026-12-24 (`fidelity_plan.md` A13) | `decks/ex_subject.strap`, `ex_exe.strap`, `ex_exe_bind.strap`, `ex_monitor.strap`. `ex_usa.strap`, `exec_op_disabled.strap`, `ex_subject_alerts.strap`. Closed by A13 |
| EXIC (pseudo-IC stepped after fetch, before execution, by the subject's length; pseudo-IC not in 0-15; subject at 32.00 and above), LVE, RNX, LVS, swap/backward transmit | Ref. Manual pp.26-30, p.50 (LVE: indirect addressing, 1 ms limit -> USA; RNX: rename via X0's refill; LVS: sum of the value fields selected by address bits 0-15; T/SWAP: count rules, backward stepping); Perf. Char. table 6 | **partial**, nearly done (was: EXIC/LVE/RNX/LVS/SWAP open). EXIC built 2026-09-29 (`NEXT.md` 4a), LVE with p.29's 1 ms USA end, RNX, LVS and SWAP all execute. EXIC's p.51 item (d) built 2026-12-24 (A13, `subjectStops`). Earlier text: **backward transmit done, 2026-10-22** (`XmitXfer.backward`, `rl_xmit` decrements, `decks/transmit_multiword.strap` steps 6-7 -- the overlap case printed p.30 says it is *required* for); EXIC/LVE/RNX/LVS/SWAP open, specified -- EXIC reuses all of EX's machinery and adds only the pseudo-IC and its two address restrictions | `decks/exic_subject.strap`, `exic_addr.strap`, `lve_indirect.strap`, `lve_chain_usa.strap`, `ax4b_156_test2_lve.strap`, `rnx.strap`, `ibox4_rnx_run.strap`, `lvs_multiple_indexing.strap`, `ax4b_156_test1_lvs.strap`, `swap_scope.strap`, `transmit_multiword.strap`. Closes: residual in **no milestone** |
| Interrupt system: indicators, mask, left-most-one, the "free instruction" | Ref. Manual pp.43-50 (indicator list with mask/class per indicator, definitions, mask register: bits 0-19 always 1, 20-47 settable, 48-63 always 0; interruption address register; the single interruption instruction fetched from IA + leftmost indicator number, IC not stepped, executed before a second interruption); Blosk pp.16-17; Buchholz ch.10 | **partial** (was: open, specified). BUILT: the indicator register, the mask (bits 0-19 one, 20-47 settable, 48-63 zero), the interruption address register, the leftmost masked indicator turned off and its number added to IA in words, one instruction fetched from there with the counter not stepped, IF exempt for that fetch (`intIC`, p.32), BE/BD/BEW, and since 2026-11-20 the recovery of a level's interruption (row "Interrupt recovery"). MISSING against printed pp.43-50 (OCR of PDF 46-53 read 2026-11-24): (1) IK and EK are never set (no source for what sets IK, no exchange fault to report; MK since A10, IJ since A13); (2) CBJ built 2026-12-24 (`busyRejects`, A13); (3) CPUS is never set (a second CPU); (4)-(6) built 2026-12-24 (A13: an E-box-class interruption instruction, p.50's exceptions, a Class S alert during a subject); (7) interruptions due from sources other than a level, and a BD in the latch clocks (`NEXT.md`) | `intDueCalc` (`bsv/StretchStorage.bsv`), `rl_interrupt` (`bsv/StretchCore.bsv`); `decks/interrupt_pg0.strap`, `int_timing_bracket.strap`, `ax5b_160_test1ab_mask.strap`, `ax5b_160_test1c_mask.strap`, `ax5b_160_test2_ia.strap`, `mask_register_fields.strap`, `be_sic_interrupt_entry.strap`, `problem_1_7.strap`; `tests/audit_indicator_coverage.py` (43 indicators written, every one named by a program). Closes: **A10** (1), **A11** (2), owner decision 5 in `fidelity_plan.md` (3, recommended left out), **A9** (7); (4)-(6) are in **no milestone** |
| Address Invalid (AD): effective word address beyond installed core -> AD + no-op | Ref. Manual p.20 | **partial**. partial: floating-point operand addresses (StretchExecute Fp arm); VFL and connective operands since 2026-11-18 (vflIntOp/connectiveOp, first word, `decks/cwf_address_invalid.strap`); BRANCH TARGETS since 2026-11-18 (`StretchExecute.branchAddrInvalid`: below word 32, printed p.39, or not installed, printed p.21; a successful branch only; the whole branch suppressed -- no count, refill, clear, bit change or SIC store -- but BE/BD/BEW's enable change kept, printed p.52 item 4; AD beside EXE under EXECUTE, p.52's example; `decks/branch_invalid_address.strap`); other classes open (SIC's own address uninstalled); the instruction counter stepped past the end of storage since 2026-12-24 (A13, `mkFetchAlert`) | `branchAddrInvalid` in `bsv/StretchExecute.bsv`; `decks/cwf_address_invalid.strap`, `branch_invalid_address.strap`, `negative_effective_address.strap`. The counter stepped past the end of storage is unbuilt (StretchExecute's comment above `branchAddrInvalid`). Closes: **no milestone** |
| Storage protection: two address boundary registers (word 3: UB bits 0-17, LB 32-49, control bit 57), alarm on an effective address inside OR outside the region (control-bit selectable), storing in protected areas suppressed, indicators DS (store)/DF (fetch)/IF (instruction fetch), gated by the interrupt system + mask | Ref. Manual p.15 "Address Monitoring", **pp.31-32 in full**, indicator defs pp.44-45, Appendix C (word 3 layout) | **partial**, nearly done (was: STORE type only, DF/IF/termination/straddling open). DF, IF, whole-operation termination and the straddling rule for crossing fields are executed. IF beside EXE under EXECUTE and p.51 item (d) built 2026-12-24 (A13). Residual: DF beside DS for a protected SWAP address (p.53 example 1). Earlier text: executed for STORE-type references: the permanently protected words 1-3, the boundary-register area with either control-bit polarity, gated on the enable bit, address-invalid addresses exempt (StretchExecute `protViolates`; `decks/storage_protection.strap`, `storage_protection_boundary.strap`). THE CONTROL-BIT POLARITY DID NOT NEED APPENDIX C: p.31 states it outright -- control bit zero signals INSIDE the area, one signals OUTSIDE. Still open: DF, IF, whole-operation termination, the straddling rule. (UPDATE 2026-11-18: DF is executed for every VFL and connective fetch-type operation by p.32's definition -- "read out for use but not subject to change" -- one classification, `StretchExecute.vflRef`/`connFetchType`, shared by `prepareExec` and `execute()`, both words of a crossing field; stores are DS's and fetch whatever DF's mask is, Perf. Char. Vol. 1 printed p.2-3 item 6, "All VFL stores are fetch-and-stores"; `decks/cwf_df_fetch_type.strap`. Floating-point M+/M+MG are store-type too -- DS, never DF -- since 2026-11-18: printed p.51 item a says so of ADD TO MEMORY in so many words; one predicate, `StretchExecute.fpFetchType`, shared by `prepareExec` and `execute()`; `decks/fp_mplus_ds_not_df.strap`.) DECK WITNESS 2026-09-22: `jb_ax5b` routine 1260's block I6086 (`decks/ax5b_16086_ds.strap`, encoding checked bit-exactly) stores into word 1 and reports *"SV TO 1.0 FAILS TO SET DS WHEN ENABLED."* -- word 1, DS and the enable gate in IBM's own words, and it polls DS only after disabling | `protViolates`, `ifViolates` in `bsv/StretchExecute.bsv`; `decks/storage_protection.strap`, `storage_protection_boundary.strap`, `ds_terminates_branch.strap`, `if_branch_alarm.strap`, `df_data_fetch_alarm.strap`, `df_fetch_suppress.strap`, `df_refill_alarm.strap`, `cwf_df_fetch_type.strap`, `fp_mplus_ds_not_df.strap`. Closes: residual in **no milestone** |
| Interval timer and time clock | Ref. Manual p.15 "Clocks" (interval timer measures a short interval, settable, sets an indicator (Time Signal, TS) when the period ends, can cause an interrupt; time clock runs continuously, not programmer-alterable, for logging/time-of-day); word 1 = timer bits 0-18 + clock 28-63 (Appendix C); **RATE SOURCED 2026-09-24, Ref. Manual printed p.34 (PDF 37), read first-hand**: "The oscillator operates at 1,024 (2^10) cycles per second, or a pulse about every millisecond... Whenever it goes from one to zero, it turns on the time signal indicator... The next oscillator pulse then sets the timer to all ones unless the program in the meantime has changed its contents. The timer does not stop after reaching zero." p.35 adds that the 36-bit time clock in bits 28-63 counts UP on the SAME oscillator, "the two clocks are updated consecutively in the same time interval". At 0.3 us/model clock that is one tick every 78125/24 = 3255.2083... clocks -- NOT an integer, and **IMPLEMENTED 2026-10-16 as the exact rational** rather than a rounding (Bresenham in `StretchCore.bsv`'s `rl_clock` against `StretchTiming.bsv`'s `oscPulseNumer`/`oscPulseDenom`: 19 intervals of 3255 clocks and 5 of 3256 per 24 ticks, zero long-run drift). The reload rule below needed no special case -- 0 - 1 modulo 2^19 IS all ones -- and the predicted TS disaster never had a way in. THE RELOAD RULE IS LOAD-BEARING -- faithful to p.34 no existing test ever sees TS; a naive wrap-at-zero would fire TS (always masked on, and leftmost-wins) every ~3255 clocks in every enabled program. See docs/NEXT.md item 5 | **done**. **DONE 2026-10-16** (both counters step; `decks/interval_timer_steps.strap`, eight injections, six CYCLES<= benchmarks unchanged); DECK ORACLE IN PLACE 2026-09-22, before any implementation: `jb_ax5b` routine 1260 block I6071 (`decks/ax5b_16071_ts.strap`, encoding checked bit-exactly) loads the timer with ONE via `SV,$X4,1.0`, spins 512 times on `CB,$X4,$`, and tests `BTS`. Ref. Manual p.44 read first-hand: "4. Time Signal (TS). The interval timer has become zero." The card's footnote (a) -- the timer is "read-only except for store-value/count/refill/address" -- is why the deck writes it with SV | `rl_clock` in `bsv/StretchCore.bsv`; `decks/interval_timer_steps.strap`. NOTE: `decks/ax5b_16071_ts.strap` and `ax5b_16086_ds.strap` are checked for encoding only (`verify_ax5b_16071_listing.py`, `verify_ax5b_16086_listing.py`); neither runs on the model |
| ECC/parity: check cycles, correction, indicators, I-checker conflicts | Blosk p.15; Perf. Char. p.3-19; R23-9732 Figs 3.2.3 (the OCC asks "3RD PRIORITY CHKR REQUEST") and 3.2.26 (the SCC "REQUEST 4TH PRIORITY FOR I CHKR"), priorities 1-2 not printed there; SAU checking by parity on the switch matrices and DUPLICATE logic units compared (Buchholz p.209; Fig 3.9.9, PDF 252); the code: R23-9695 §7.5, printed pp.43-45 and Fig. 7.5-1 (PDF 43-46); the indicator: R23-9695 p.43 and R23-9732 printed 7-1, Table 3.7.2 (PDF 205, 210) | **partial**. Correction and MK built 2026-11-30 (fidelity_plan.md A10): the 72-bit word, single errors corrected (no program indication, p.43), double errors detected and MK set. Not built: the IJ route (Table 3.7.7), the E-box operand's route, the exchange's block termination, I-checker conflicts (Perf. Char. p.3-19 gives only "0.3 to 0.6 us", "not completely studied") | `bsv/StretchEcc.bsv`; the check in `StretchMemory.bsv` `route`; MK in `StretchStorage.commitIndicators`; `decks/ecc_storage_word.strap`, `tests/run_ecc_test.sh`. The I-checker cycle as clocks (`fpIboxCheckClocks`, `bsv/StretchIBox.bsv` collect). Closes: **A10** (partly) |
| Exchange as a bus requester with real overlap; disk synchronizer | Buchholz ch.16 | **partial** (was: open; the exchange executes, as a synchronous state machine, and MCP boots on it). open (I/O is a synchronous FSM today) | `mkStretchIO` in `bsv/StretchIO.bsv`; `decks/io_status_report.strap`, `io_channel_signal.strap`, `io_exchange_reject.strap`, `io_tape_mark.strap`; `./run_ipl_test.sh`. 2026-12-28: channels 32-63, address checks, status combinations and the load key by the page (`docs/refman_ledger.md`); overlap still open. Closes: **A11** |
| Maintenance console: start/stop, display/store, single step, repeat mode, index-storage test | Blosk p.6 | **partial** (2026-12-28, was: planned): built, `StretchMaintConsole.bsv`; error stops and resets left | Nothing in `bsv/`. Closes: **A12** |
| Measured benchmark timings (GERB2 etc.) | Perf. Char. vol.2 | **partial** (was: planned (5)). planned (5) | `tests/atlas_oracle.py` measures every Perf. Char. Vol. 2 family (re-measured 2026-11-23, `fidelity_plan.md` "Where the model stands"); GERB2 itself is not run. Closes: **A3-A7** by the "done" rule 2 (no one milestone) |
| VFL time depends on the operation; "All VFL stores are fetch-and-stores"; VFL decoding minimum 3.6 us, two LA levels | Perf. Char. Vol. 1 printed p.2-3 item 6 (PDF 10), p.3-18 (PDF 36); Vol. 2 atlas PDF 116-142 | **partial**. E-box per-operation times DONE 2026-11-16 (`StretchTiming.bsv` eboxClocks, `docs/atlas_oracle.md`); store-to-I-box and word-boundary store time open | `eboxClocks` in `bsv/StretchTiming.bsv`; `docs/atlas_oracle.md`. Closes: **A3** (stepping), **A6** (WB XOVR, store to the I-box) |
| Floating-point sequences are E-box limited: decoding (1.2 us an instruction) and operand fetch are overlapped by the look-ahead | Perf. Char. Vol. 1 printed p.3-17 (PDF 35); Vol. 2 atlas PDF 42-101 | **done**. DONE 2026-11-17 for the fetch: every fetching FP operation now gets its operand from its level (`StretchIBox.bsv` fpFetches; before, only L did, and the rest read memory in series at removal). `docs/atlas_oracle.md` "Closing the residuals" item 1 | `fpFetches` in `bsv/StretchIBox.bsv`; `docs/atlas_oracle.md` item 1 |
| Progressive indexing is executed in two parts and the second sets the index result indicators, so an index-indicator branch, and an index instruction that sets those indicators, must wait for a pending progressive level | Reference Manual printed p.21 (as `execute()` implements it) | **done**. DONE 2026-11-16 as a conservative wait (`StretchIBox.bsv` iboxHazard, anyProgressive/setsIndexInd; `decks/vfl_pack_cross.strap`, `decks/vfl_index_ind_order.strap`) | As a wait: `iboxHazard` in `bsv/StretchIBox.bsv`; `decks/vfl_pack_cross.strap`, `decks/vfl_index_ind_order.strap` |
| A level is typed by its look-ahead op code (LAOP): VFL fetch 1 of 2 / 1 of 1 / 2 of 2 (03, 05, 07), special operand (15), FP level (X2), VFL store 1st / 2nd / special (17, 23, 21), I-box real store (33), I-box internal fetch (51), BI fetch / store (37, 41), indicator only (63), test level (00), pseudo-stores (02, 04, 06; 42-46 illegal), branch recovery (45, 47), branch-on-indicator (11), I/O dummies (25, 65); the LAOP selects the level's flow at every counter | R23-9732 Figs 3.2.1-3.2.27 (PDF 92-119) legends and hexagons; no single page prints the table (`ibox_la_spec.md` §2.3) | **partial** (2026-12-28, was: planned): kinds and part lists built (`StretchLaParts.bsv`), multi-part E-box instructions still one level. ADDED 2026-11-24. The model's level is one record per instruction (`LaLevel`, `Whole` entries), not a typed level per part | Closes: **A5** ("a level is a PART of an instruction") |
| VFL word-boundary crossover: the WBC + DEC sequencer turns the test on only for a non-immediate VFL instruction; the WBC trigger requests the second word ("W 0-17 TO MAB") and sets the level's WBC tag | R23-9732 Figs 3.1.23, 3.1.24 (PDF 87, 88; `ibox_la_spec.md` §2.1 item 6); Perf. Char. Vol. 1 printed p.2-3 item 6 | **partial**. ADDED 2026-11-24. The crossing field is fetched and stored as two words; its time is off (WB XOVR columns 2-10% within 3) | `decks/vfl_store_cross_fetch.strap`, `vfl_crossing_store.strap`, `vfl_cross_storewait.strap`, `cm_crossing_field.strap`. Closes: **A6** |
| Square root and binary-decimal conversion are executed "in unison" by both units: SRT's root development runs "UNDER SAU CONTROL" between PAU periods; each conversion sends a digit or a bit a pass to the PAU ("CONVERT DEC TO BIN SIGNAL TO PAU") | Buchholz p.208 (PDF 233); R23-9732 Fig 3.8.10 (store root), Figs 3.11.4-3.11.7, 3.11.13, 3.11.14 (`sau_pau_spec.md` §2 item 2, §10, §11) | **planned**. ADDED 2026-11-24. The model computes both in single boxes (`mkFpBox` root, `mkCvtBox`) with budgeted time | Closes: **A3** with **A4** (the SAU-PAU handshake) |
| FP exponent arithmetic runs in the SAU adder in the same periods as the PAU works the fraction, one period behind the adder lane | Buchholz p.216 (PDF 241); every R23-9732 3.8.x chart ("GATE A EXP TO SAU ADDER", "EXPONENT LOOP n" beside "ADDER LOOP n"; `sau_pau_spec.md` §2 item 2, §11) | **planned**. ADDED 2026-11-24 | No SAU port in `mkFpBox`. Closes: **A4** |
| One parallel multiplier and one divider, shared: VFL `*`, `/` and `*+` assemble the operand in the SAU a byte a pass, request the PAU ("WAIT FOR PAU TO MULT AND XFER RESULT TO AB"), then unload | Buchholz p.208, Fig 14.7; R23-9732 Figs 3.8.18, 3.8.19, 3.11.1, 3.11.8, 3.11.10 (`sau_pau_spec.md` §6; `fidelity_plan.md` decision 3, settled) | **partial**. ADDED 2026-11-24. VFL `*` uses `mkSAU`'s multiplier class (was `mkVflBox`), at the PAU's rate, beside `mkFpBox`'s multiplier | `decks/vfl_multiply.strap`, `vfl_divide_box.strap`. Closes: **A3** (SAU half), **A4** (the one PAU) |

### 1b. Execution roadmap (prioritized)

The order below is the intended attack, most-actionable first. It is
codesign-driven: each item is validated by running real historical
source (the `jb_af1c` FP diagnostic, the I-Box decks, the DCP) with the
listing-oracle-then-run-then-injection pattern (AGENTS.md), not by
hand vectors alone. "Enables" notes the dependency chain.

1. **Finish the FP-compare family.** DONE (`20edcf9`): KR/KMGR range
   path fixed per Ref. Manual p.91 and `jb_af1c` F202G (p.45) runs
   bit-exact; K/KMG were already verified via F202A1-6/A15-20. The
   whole COMPARE family (K/KMG/KR/KMGR, all of AL/AE/AH, normal and
   extreme ranges) is now validated against the diagnostic.
2. **FP arithmetic against the diagnostic** — the largest FP gap and
   the E-box's core; **the current focus now that item 1 is done.**
   The routine is LOCATED (no hunting needed): `jb_af1c` F204 "ADD TO
   MEM TEST ROUTINE" / F204A "ARITHMETIC CHECKS", p.53, octal
   012325.40+ (sub-tests F204A1-A7). Each does L/ST to set a memory
   operand, then M+ (Add to Memory) an operand across the XFP/XFN/N
   exponent ranges, then a CT0110 connective test of the result and
   BRGZ (result-greater-zero) to the error routine -- "ERROR IF
   FRACTIONS ADDED" (it checks that far-apart exponents do not add the
   fractions). All instructions it uses (L, ST, M+, CT0110, SIC, BRGZ)
   are implemented; F204A1-3 are transcribed (`fp_arith_f204a.strap`)
   and assemble BIT-EXACT (`verify_fp_arith_f204a_listing.py`, in the
   suite) and run to PASS -- but only as encoding checks, because
   F204A1-3's "error if fractions added" passes even for an M+ that
   leaves the sum unchanged (far-apart exponents drop the low operand).
   The DISCRIMINATING M+ test is DONE: F204A5 (`fp_arith_f204a5.strap`,
   in the suite as encoding + model run) uses N-range operands and
   checks the sum FPK35+FPK39 against a precomputed FPK32 via
   CT0110+BRGZ; the model passes, and an injection making fpAdd drop the
   added operand halts at SERS, so it genuinely catches a broken M+. So
   M+ (FP add to memory) is now verified against the diagnostic.
   F204B "TEST SIGN + MOD COMBS" (pp.55-58) is DONE too
   (`fp_arith_f204b.strap`, 183 words bit-exact, all sixteen sub-tests
   pass on the model): M+/M+A/M-/M-A over every memory-sign /
   accumulator-sign combination, establishing p.81-82's rule (A on the
   storage operand, N on the accumulator) -- and its first run caught a
   real bug, the order-of-magnitude-zero sign on an exponent tie
   (p.82: the modified ACCUMULATOR sign; fpAdd took its first operand's,
   which for the M+ family is the storage word). F204C "TEST UNCHANGED
   REGS" (p.59) and F204D "INDICATOR TESTS" (pp.60-64, sixteen
   sub-tests: MOP, RLZ/RN, RZ, RGZ, PSH, LC, LS, XPFP/XPO/XPH/XPL/XPU)
   are DONE and in the suite; each caught a real bug on its first run:
   F204C the accumulator layout (the VFL sign lived in bit 0 of word 8
   over a 127-bit magnitude, and word 10 held its low byte -- now 128
   magnitude bits and the sign byte at IBM bits 0-7 of word 10, sign
   in bit 4, shared by VFL and FP), F204D a look-ahead ordering bug
   (Z,$IND ran ahead of the unretired E-box load that sets XPL; an
   I-box store to words 7-15 now drains the look-ahead, StretchIBox
   `eboxRegister`). F204E "TEST NORMALIZATION MODIFIER" (p.65, six
   sub-tests of M+(N)) is DONE too; its first run caught fpAdd
   suppressing post-normalization of the unflagged survivor of
   XFN + N (the modifier is ignored only when the RESULT is flagged).
   The whole F204 family (A-E: add to memory) is now verified against
   the diagnostic. F205 (ADD TO MAGNITUDE, pp.66-74) is DONE as well:
   F205A (nine arithmetic checks; caught the flagged-operand path
   skipping the forced-zero rule), F205B (thirty-two sign/modifier
   combinations; the result keeps the accumulator's own sign, forced
   zeros included -- and its arithmetic disambiguated the scan of
   FPK23, "230" vs "250"), F205C/D (unchanged registers, the LS
   indicator). F206A (ADD MAGNITUDE TO MEMORY, pp.75-77, fifteen
   arithmetic checks) follows: it caught fpAdd running ONE forced-zero
   rule for both directions. p.89 gives the to-memory form its own --
   the sum's sign is compared with the ADDRESSED operand's, and the
   forced zero takes that operand's sign and exponent, not the
   surviving operand's (A9: XFN -2047 negative in storage under XFN
   -1791 positive in the accumulator wants -2047 with sign 1). The
   accumulator operand's sign is also the one assumed positive there,
   and assumed positive BEFORE the negative-sign modifier (the M-MG
   mnemonic, not the (N) that selects normalization), so that had to
   move out of fpAdd into the M+ arm. F206B (pp.78-84, thirty-two sign
   and modifier combinations, the mirror of F205B) followed and caught
   the last piece: the result keeps the ADDRESSED operand's own
   original sign whatever the sum's, the mirror of p.88's "in an ADD TO
   MAGNITUDE operation, the sign byte register bit position 4 never
   changes" and of F205B's rule for the accumulator direction. B19/B24
   are the discriminating pair -- A makes the memory operand's sign
   positive for the arithmetic only. B23 vs B24 also confirms that the
   forced-zero comparison uses the A-modified sign, and B9-B16 that the
   accumulator operand's sign is the one assumed positive. Assembler:
   M-MG / M-MGA accepted as M+MG with N / N+A (.52 / .72). F206C
   (p.85, unchanged registers) and F206D (pp.86-88, the LS indicator
   and the five exponent-range indicators) close the family; both
   passed as the model stood, and F206D1 against F206D3 is what earns
   the `sum != 0` forced-zero guard written blind for F206A -- removing
   it halts D1 at 014304.40. The whole ADD MAGNITUDE TO MEMORY family
   (F206A-D) is now verified against the diagnostic.
   **Correction to the order (established 2026-09-05 by reading the
   routine banners of pp.89-140): the multiply block is NOT next.**
   What jb_af1c reaches after F206 is DOUBLE PRECISION -- F207 LOAD
   DOUBLE (A arithmetic, B unchanged registers, C, E load double with
   flag, pp.89-96), F208 ADD DOUBLE (D+), F209 DOUBLE ADD TO MAGNITUDE
   (D+MG / D-MGA) and STORE ROUNDED (SRD) -- and it only gets to F+
   (add to fraction) and E+I (add immediate to exponent) later still,
   with multiply later than that. (This sentence used to name those
   two as "F212" and "F213 ... around pp.128-135". Falsified from the
   page 2026-09-07: F212 is the SHIFT FRACTION TEST ROUTINE and it
   begins on p.115, immediately after F211. The routine numbers for
   F+ and E+I were a guess; they are left unnamed here rather than
   guessed a second time.) So the next codesign
   step is not another transcription but the double-precision datapath
   the model does not have: the 96-bit fraction across the
   accumulator's two halves, DL/DLWF, D+/D+MG/D-/D-MGA, SRD/SLO/LFT.
   Transcribing F207 needs only DL/DLWF plus connectives already in
   hand, so that is the natural first increment, and it is DONE: DL and
   DLWF are implemented (StretchExecute's Fp arm writes all three
   accumulator words -- left, right, sign byte -- clearing IBM bits
   60-107 and keeping 108-127; `fpNormalize96Wide` in StretchFP now
   returns the whole 96-bit normalized fraction, since noisy mode's
   one-bits land in bits 60-107 for the double-precision family, and
   the old 48-bit `fpNormalize96` is a slice of it). F207A (p.89, five
   sub-tests) passes, and its bits-60-107 check is discriminating --
   making DL leave the right half alone halts it at 014461.00. The
   assembler already encoded DL/DLWF from FP_CODES, verified against
   the listing's own 22205.44 60 / 22006.44 60 / 22167.04 60 -- all
   three DL forms. CORRECTION to 057e47d's commit message, which also
   listed 22205.46 60 for DLWF(U) as one of "the listing's own": that
   one is this assembler's output and has not been checked against any
   printed line. F207E carries real DLWF encodings and will settle it.
   Untested in what 057e47d shipped, worth knowing before building on
   it: DLWF has no coverage at all; noisy mode has none (it is the only
   case where DL leaves bits 60-107 non-zero); and neither does the
   generated-EF path where a DL(N) normalization drives the exponent
   past -1024. The last is safe by inspection -- fpMakeExp passes its
   fraction argument through untouched, so the high half taken from
   `v.frac` and the low half taken from `f96` cannot disagree -- but
   that is inspection, not a run.
   F207B (bits 108-127 survive) and F207C/F207D (the sign byte's flag
   bits zeroed; the data flag indicators follow the addressed operand)
   are DONE too. F207C1 found a REAL INTERLOCK BUG -- see the
   store-close-to-fetch note in §7: the look-ahead's fetch wait
   compares against earlier levels' STORE targets, and storeTarget()
   reports only stores to storage, so an FP write to one of the
   E-box's own registers (words 7-15) did not hold a following VFL or
   connective fetch of that word. A level fetching 7-15 now waits for
   the newest earlier level whatever it does.
   F207E (DLWF) is DONE too and passed as the model stood, which also
   settles the encoding note above: 22007.46 60 and 22142.46 60 are
   now listing-verified. Its E2 is the discriminating case -- FK0 is
   zero everywhere but its three flag bits, so a DLWF that ignored
   them passes every arithmetic check and fails only the sign byte
   (halts at 014602.40). The whole LOAD DOUBLE family (F207A-E) is now
   verified against the diagnostic. **D+ (ADD DOUBLE) is implemented
   and verified too**: `FpDouble`/`fpAddDouble` in StretchFP work on
   the accumulator's whole 96-bit fraction (IBM 12-107) against a
   storage operand extended with 48 low-order zeros, with the three
   differences from ADD the manual states -- the fractions are 96 bits
   rather than 48 extended to 96, so a preparatory shift LOSES what it
   pushes past the right end; PSH is still "difference exceeds 48";
   and noisy mode does not pre-extend the operands. The WHOLE of
   jb_af1c F208A (pp.93-96, A1-A20: nine unflagged, five flagged, five
   normalization-modifier and A20) passes, and the block's address
   arithmetic closes on 015026.40, where the listing's own exit
   sequence (BD,$+1.0 / B,FAD1 / SIC,SENO+.32 / B,SSW) begins.
   Four injections, each halting in its own quarter: D+ reading
   only the accumulator's high 48 bits halts at 014617.40 (A1); the
   flagged path dropping the surviving operand's low half halts at
   014732.00 (A10) while A1-A9 still pass -- worth having, since that
   path returns an operand whole rather than computing anything, so
   nothing unflagged would have noticed it losing 48 bits;
   normalizing only the high 48 bits halts at 015014.00 (A19); and
   dropping the normalization exponent adjustment on the UNFLAGGED
   branch halts at A20's own exponent check while A1-A19 pass.
   That last one separates two things that read alike. A15-A19 all use
   D+(N), but every one of them has a flagged operand, so the
   normalization they do (or, for A15-A18, the suppression of it)
   happens inside the flagged branch. A20 is the only sub-test in the
   routine that normalizes an unflagged 96-bit sum -- and the only one
   whose result exponent is checked on its own, 12 bits at accumulator
   offset 116 (IBM 0-11), with the fraction checked as two separate
   48-bit fields at offsets 68 and 20 rather than folded into a
   60-bit check. Its arithmetic sits exactly on the PSH boundary: the
   exponents differ by 48, so the operand shifts out of the high half
   into the low half exactly, and the 12-place normalization then
   pulls bits back across that boundary (50 - 12 = 38, the exponent
   FK101 checks).
   Constant-pool addressing worth recording: FKn (n decimal) sits at
   octal 022141 + n, not 022142 + n -- one FK number is skipped
   between FK48 and FK101, so the later constants run one address
   below the naive formula. Verified: FK46=022220, FK47=022221,
   FK48=022222, FK101=022306, FK105=022312.
   jb_af1c F208B (pp.96-98, B1-B7: "TESTS OF SIGN AND MODIFIER
   COMBINATIONS") passes too, closing on 015123.00 where the listing's
   own exit begins. It sweeps D+, D+A, D-, D-A against both
   accumulator signs -- the two accumulator signs from DL versus DLN,
   the two memory signs from FPK39 versus FPK40, which is the same
   word with the sign bit set -- and checks each result on both
   fraction halves AND on the sign bit itself, with BB/BZB on the
   accumulator sign byte at 10.04. The model needed nothing: D+
   already took its operand's sign from the modifier-applied FpNum and
   DL already did the same. Only the assembler did -- D- and D-A had
   no rule, exactly as M-/M-A and -MG/-MGA had none before their own
   blocks; D+A needed none, since the generic "A" suffix strips to D+.
   Two injections halt at B3's low order check (015055.40) with the
   whole of F208A still passing: D+ reading the raw operand sign
   instead of the modifier-applied one, and the unlike-signs magnitude
   subtraction replaced by an addition. The second is the one worth
   recording -- every operand F208A adds is positive on the unflagged
   path, so until F208B the unlike-signs branch of fpAddDouble had
   never been entered at all. Three hundred passing rows of ADD DOUBLE
   arithmetic that never subtracted.
   Still unreached in double precision, and stated rather than
   assumed: the sub-branch where the SMALLER-exponent operand has the
   larger magnitude, so the result takes ITS sign. Forcing that arm to
   the wrong sign leaves both F208A and F208B green, so no check in
   either block distinguishes it.
   jb_af1c F208C (p.98, C1-C2, "TEST UNCHANGED REGISTERS") found a
   real bug -- the first one in this stretch of work that the listing
   caught rather than confirmed. D+ works on IBM bits 12-107, so two
   fields must survive it untouched: accumulator right bits 44-63
   (IBM 108-127) and sign byte bits 5-7, the data flags. C1 checks
   both from zero, C2 from ones: C1111 forces both accumulator halves
   to all ones and CM1111 forces the whole sign byte to ones, then
   D+(U) FPK0.
   That is the discriminating case, and it discriminates twice over.
   FPK1 is all ones INCLUDING its flag bits, so the accumulator's
   flags are 111 going in while FPK0's are 000; and an all-ones
   accumulator has EF = 1, so the add takes the FLAGGED path, where
   Figure 23 hands back one operand WHOLE. The model wrote that
   operand's flags into the sign byte and C2 halted at 015141.00's
   check. The fix is to take bits 5-7 from accS and say so, rather
   than from the result -- on the unflagged path the two agree, which
   is why nothing before noticed.
   The same hole was in fpAdd's flagged path, reached by + and +MG
   through the identical fpSignByte(r.res, accS) call, and is fixed
   the same way. That half is NOT under the oracle and should not be
   claimed as such: jb_af1c has no "TEST UNCHANGED REGISTERS" routine
   for plain ADD -- F203 ends at F203B, the exponent-range indicator
   test, with F204 beginning straight after -- and F205C checks +MG's
   sign byte bits 0-3 only, not 5-7. It rests on p.86 being ADD's own
   page and on the code path being the same one F208C2 proved.
   jb_af1c F208D1-D6 (pp.98-99, "INDICATOR TESTS") caught a second
   real bug, in Lost Significance. D1 against D2 is the same addition
   one modifier apart -- FPK21 + FPK21 unnormalized sets LC, and
   normalized does not, because the normalizing right shift keeps the
   carry. D3 against D4 is p.96's "at least one operand is non-zero"
   clause: an exact cancellation sets LS, FPK0 + FPK0 does not.
   D5 is the one that bit. Its accumulator is
   0xffffffffffff400000000000 and its operand shifts right 47 places
   to 0xc00000000000, so the 97-bit sum is a 1 followed by 96 zeros:
   the carry is lost and what lands in the accumulator is 96 zeros.
   LS was testing the 97-bit intermediate, saw a non-zero value and
   stayed off; p.96 asks whether "the 96 bits of the RESULT fraction
   are zero", and the listing demands LS on. Fixed by testing
   res.frac. zeroResult, on the 97-bit sum, is left alone -- it serves
   the separate normalization-suppression rule.
   D6 is the only sub-test in the block that says anything about the
   flagged path's indicators: FK35 is flagged and FK32 is in the N
   range, so Figure 23 returns one operand whole rather than adding,
   and although that operand's fraction is zero, LS must stay off,
   because nothing was lost. The model already did this (the flagged
   branch never sets ls) and D6 now holds it in place.
   The same LS fix was applied to single-precision fpAdd. As with the
   sign-byte flags in F208C, that half is NOT under the oracle: no
   single-precision sub-test in the suite distinguishes the two forms,
   because F204D's and F206D's LS tests reach the indicator only
   through exact cancellations, where the intermediate sum and the
   result fraction are both zero. That is now twice in this series
   that double precision has proved a rule single precision states but
   does not test -- worth remembering as a standing asymmetry in
   jb_af1c's coverage rather than a claim about the model.
   jb_af1c F208D7-D11 (pp.99-100) completes F208 and closes on
   015265.00, the listing's own exit. Five sub-tests, one per
   exponent-range indicator -- XPFP, XPO, XPH, XPL, XPU -- each
   asserting its own is on and the others off after a single D+, with
   Z,$IND clearing everything first. All five passed on the first run.
   Their value is coverage rather than a fix: this is the only place
   in the suite that checks D+'s range indicators at all. Making D+
   never report a propagated exponent flag leaves F208A, F208B, F208C
   and F208D1-D6 all green and halts at D7's XPFP check, SIC storing
   015173.00.
   The "off" lists are not uniform and are transcribed as printed: D7
   checks five, including ZM at 11.33, while D8-D11 check only the
   four other exponent-range bits. Nothing in the listing explains why
   D7 alone looks at ZM.
   With that, ADD DOUBLE is done end to end: A (arithmetic), B (signs
   and modifiers), C (unchanged registers), D (indicators), every
   block closing on the listing's own exit address, and 342 code rows
   read off the printed encoding column individually.
   jb_af1c F209A (pp.101-102, A1-A9) adds ADD DOUBLE TO MAGNITUDE.
   fpAddDouble gained an `addMag` flag -- no accIsB, since there is no
   ADD DOUBLE MAGNITUDE TO MEMORY -- forcing the accumulator's sign
   positive before the add, forcing a zero when the sum comes out
   negative (with the `sum != 0` guard F206A pinned, since an exact
   cancellation is an order-of-magnitude zero, not a sign reversal),
   and leaving LS off for a forced zero. The D+MG arm restores the
   accumulator's own sign afterward, as +MG's does. All nine passed on
   the first run.
   What F209A does NOT do is worth more than what it does. Every
   operand in all nine sub-tests is positive, so no sum is ever
   negative and the forced zero is never reached; eight of the nine
   take the flagged path, and the one unflagged sub-test (A5) does not
   force a zero either. Disabling every addMag rule -- the sign
   forcing, both forced-zero arms, and the sign restore -- leaves the
   program passing. So F209A proves D+MG is decoded and computes what
   D+ computes, and nothing about ADD TO MAGNITUDE's own behaviour.
   That also leaves unresolved the question of which exponent a forced
   zero keeps on the unflagged path: fpAdd uses `big`'s, the manual's
   words say the accumulator's, and F205A7 settled the FLAGGED case in
   favour of the survivor's. No sub-test yet reaches the unflagged
   forced zero in either precision.
   Two more things the diagnostic itself gets odd, transcribed as
   printed: A1's low order check has no SIC/BRGZ after it, so its
   result is computed and never acted on (the address arithmetic
   confirms it -- A2 starts eleven half-words after A1, not thirteen);
   and sub-tests 5 and 6 are labelled F209D5/F209D6 between A4 and A7,
   almost certainly a typo in the SSIP source.
   jb_af1c F209B1-B8 (pp.102-104) is the block F209A could not be. It
   sweeps D+MG, D+MGA, D-MG and D-MGA against both accumulator signs
   -- DL versus DLN -- and checks each result on both fraction halves
   and then on the sign bit itself. D-MG and D-MGA needed rules in
   strap_asm.py's strip_fp_sign, the same shape as D-/D-A before them
   (D+MG = .46, D+MGA = .66, D-MG = .56, D-MGA = .76). All eight
   passed on the first run.
   Two of D+MG's four magnitude-specific rules are now covered, both
   by B5, the first sub-test with a DLN accumulator: not forcing the
   accumulator's sign positive before the add halts at B5's low order
   fraction check (SIC stores 015433.40), and not restoring the
   accumulator's own sign afterward halts at B5's sign bit check
   (015437.40).
   The other two are still NOT covered, and this was checked rather
   than assumed: disabling either forced-zero arm, flagged or
   unflagged, leaves all eight passing. Every sub-test here uses FPK39
   as its memory operand and checks a non-zero result, so no sum comes
   out negative and no zero is ever forced. The unflagged forced zero
   is also what would settle which exponent it keeps -- fpAdd's `big`
   against the manual's "accumulator operand" -- still open.
   jb_af1c F209B9-B13 (pp.104-105) does the same sweep with the MEMORY
   operand negative -- FPK40, and FK119 at 022330, which holds
   identical bits. All five passed on the first run, and they do not
   reach the forced zero either. The reason is now clear rather than
   incidental: throughout F209B the accumulator sits at exponent +50
   and the memory operand at +2, so the accumulator dominates by 48
   places and no sum can come out negative. Only the sign forcing is
   covered (halt 015537.00).
   The forced zero has its own routine, which the page scan turned up:
   F209E "TEST FORCED ZERO RESULT" (p.107). Its E1 is DL(U) FPK38 then
   D-MG(U) FPK37 -- two constants at the SAME exponent, which is what
   lets a negative sum happen -- and it checks the result fraction
   against FPK0 at both offsets. That is the block to transcribe if
   the forced zero is the target, and it is also what would settle
   which exponent the unflagged forced zero keeps.
   The same scan corrected a claim: F209B runs to B16, not B13, so
   015543.00 is where B14 begins and not the routine's exit. The
   program and verifier say so. Between B13 and F209E lie B14-B16,
   F209C ("UNCHANGED REGISTERS", C1-C2) and F209D ("TESTS OF
   INDICATORS", D1-D8).
   jb_af1c F209B14-B16 (p.105) closes the routine: both signs negative
   -- DLN accumulator and FPK40 operand -- completing the grid. F209B
   is now transcribed end to end, 015365.40 to 015574.40 across three
   programs, each ending exactly where the next begins, and the last
   closing on the listing's own exit. All sixteen sub-tests pass and
   none of them reaches the forced zero.
   jb_af1c F209C (pp.105-106, C1-C2, "UNCHANGED REGISTERS") passes,
   and its C2 is the strongest single check in the D+MG work. Where
   F208C looked at only sign byte bits 5-7 with a 3-bit field at 10.5,
   F209C checks all EIGHT bits at 10.0, so C2 covers the sign (bit 4)
   as well as the flags. Two separate injections halt on it: not
   restoring the accumulator's own sign after the add, and taking the
   sign byte's flag bits from the result instead of from accS. F208C2
   caught the second for D+ but could not have caught the first.
   C2's accumulator is all ones, so EF = 1 and the add takes the
   flagged path -- which makes it a check of what "hand back the
   operand whole" may touch in the magnitude direction too.
   jb_af1c F209D1-D5 (pp.106-107) covers D+MG's arithmetic result
   indicators -- RLZ, RZ, RGZ, RN -- one SIC/branch pair per question.
   D1 and D2 pin an ordering nothing before them could: their
   accumulators are loaded NEGATIVE with DLN, and D+MG assumes the
   accumulator positive for the addition, so the sign must be restored
   before the INDICATORS are set, not merely before the sign byte is
   written. Restoring it only at the byte write leaves F209C -- which
   checks all eight sign byte bits -- passing, and halts at D1's first
   question, BZRLZ. The byte is correct in that state; only an
   indicator test can see it.
   Transcribed as printed: D1's third question is BRGZ (1304.35 42)
   where its comment says "error if RZ on", and D2 asks that question
   with BRZ (1304.34 C2). The encodings distinguish them, so it is the
   listing's own inconsistency; D1 asks about RGZ twice and never
   about RZ.
   jb_af1c F209D6-D9 (p.107) is the Lost Significance half, and D7 --
   DL(U) FPK0 + D+MG(U) FPK0, a zero result that must NOT set LS -- is
   the printed source of the exception clause in the F208D5 LS fix,
   which until now rested on p.96's wording alone. Dropping that clause
   halts D7 (SIC stores 015661.00) and leaves F209D1-D5 and F208D7-D11
   green. D9 is the first LS question put to the flagged path; setting
   r.ls on fpAddDouble's flagged-path return halts it (015670.00), so
   that path's silence on LS is pinned rather than merely untested.
   BLSZ (46) was new encoding ground -- the first branch-on-indicator
   with both the clear and branch-on bits set -- and assembled right
   unchanged. Transcribed as printed: D8's header says "LS INDICATOR
   OFF" while its question is BZLS, "error if LS ind off", which
   requires it ON; the encodings settle it.
   Checking the label column while transcribing turned up a fidelity
   slip worth remembering. F209D1-D5 carried FADM4 as its entry label,
   but p.106 prints NO label at 015614.40, and the listing's real FADM4
   is at 015672.00, on F209E1. FADM2 (015365.40) and FADM3 (015576.40,
   confirmed by the exit's B,FADM3) are genuine. Both F209D programs
   now use ENTRY, with a note; F209E uses FADM4 at its true address.
   jb_af1c F209E "TEST FORCED ZERO RESULT" (pp.107-108) is the block
   the whole D+MG series was heading toward: E1-E4 (015672.00) is the
   first thing anywhere in jb_af1c that reaches fpAddDouble's UNFLAGGED
   forced zero. FPK37 and FPK38 share exponent 0031 with |FPK37| >
   |FPK38|, so subtracting FPK37 from the accumulator's magnitude
   gives the negative sum p.95 replaces with a zero fraction.
   Constant-folding the forced-zero guard to False halts E1 at
   015677.00 and leaves F209A, F209C, F209D1-D5 and F209D6-D9 all
   green: nothing else in the suite covers it, and the path had been
   written from the manual and never executed. E3 and E4 load the
   accumulator negative, putting the forced zero and the F209D1
   sign-restore ordering in the same instruction.
   E5-E8 (p.108) reach the same forced zero from the other side. FPK43
   is FPK37 with its sign bit set -- same exponent, same magnitude,
   negative -- so D+MG ADDS a larger negative operand where E1-E4
   subtracted a positive one. E6 and E8 use D-MGA, whose A-then-minus
   double inversion lands on the same arithmetic through a different
   route in strip_fp_sign. All eight passed on the first run.
   **The exponent question survives F209E untouched, and the earlier
   expectation that F209E would settle it was wrong.** Every CT0110 in
   E1-E8 is 48 bits at offset 20 or 68, together covering IBM 12-107 --
   the fraction only. IBM 0-11 is never compared. And both operands
   share an exponent throughout, so the manual's reading (keep the
   accumulator's) and fpAdd's (keep the larger operand's) would agree
   here even if the exponent were checked. Whether anything in jb_af1c
   distinguishes them is still unknown.
   jb_af1c F209E9 (pp.108-109) closes F209 out in six rows: clear LS
   with BLSZ, re-run E8's arithmetic (which the listing itself
   annotates "FORCED ZERO RESULT"), ask once with BLS that LS came out
   OFF. It is the oracle for the last unverified term in the
   double-precision LS rule -- F208D5 forced the res.frac term and
   F209D7 the both-zero term, but a forced zero HAS a zero result
   fraction, so without !forcedZero LS would come on and nothing until
   now both produced a forced zero and asked about LS. Dropping it
   halts E9 at 015770.00 with F209D6-D9 and F208D7-D11 green. All
   three terms are now under a run.
   One more injection pins the D-MGA claim in E5-E8: dropping the abs
   bit from strip_fp_sign's D-MGA rule halts E6 (015744.00), while
   F209E1-E4 stays green (its D-MGA operand FPK37 is already positive,
   so abs is a no-op) and F209E9 stays green (its question is blind to
   it -- no abs means no forced zero, and LS is off either way). E6/E8
   are the only place in the suite where the A-then-minus ordering is
   observable.
   METHOD NOTE, learned the hard way this session. A killed injection
   script left stale artifacts in bsv/build, bsv/simbuild and the _sim
   binaries, and a subsequent run reported PASS from a stale
   simulator. The give-away was the PC: 14314, which belongs to
   F209E5-E8, not E9's 14320. Every run_program.sh result prints the
   PC alongside the program's own PASS symbol -- if they disagree, the
   binary is stale. Delete the three artifacts and rebuild before
   trusting anything.
   jb_af1c F210A1-A2 (p.110) drove SRD's execute arm, which is the
   first model work since the D+MG rules -- SRD decoded but set
   OP-invalid. It passed on the first implementation, and three
   injections say precisely how much of it the block pins. Removing
   the rounding entirely halts A1 at 016002.40. But rounding one place
   LOW (IBM 59) and one place HIGH (IBM 61) BOTH PASS, because A1 and
   A2's accumulator fraction is 96 ONES: a +1 anywhere in the
   discarded low half carries the whole way out to the same zero
   result. So they pin that rounding happens, that the overflow is
   lost, that the XFP/XFN exponent is unchanged, and the stored sign
   -- but not the bit position their own comment names.
   AN OPEN QUESTION FOR F210A3, worth stating before it is run. A3 is
   DL(U) FPK0 -- a zero accumulator -- then SRD(U) ROS, expecting
   FPK68 = 0000000000000000000020, whose fraction is 1 in its LEAST
   significant bit, IBM 59. Adding 1 at IBM 60 to a zero fraction sets
   a bit in the DISCARDED half and stores a zero fraction, not a one.
   Either SRD really rounds at IBM 59, or A3's CT0110 offset (68,
   where A1/A2 use 4) means something other than it appears. The model
   rounds at IBM 60 on the manual's own words ("adding one to the
   fraction in the accumulator in bit position 60", p.96); A3 is the
   run that decides. Note that whichever way it goes, A1/A2 stay green
   -- so A3 is not redundant with them, it is the only thing that can
   settle it.
   jb_af1c F210A3-A4 (p.110) answers it, and the answer is that the
   model was right and the question above was mis-posed: both passed
   on the first run with the rounding at IBM 60. A3's offset-68 check
   reads what the manual implies; the reading that FPK68's low-order
   one had to come from the rounding was simply wrong.
   The coverage it adds is real but narrower than "pins the position".
   Injecting the rounding one place LOW (IBM 59, inside the KEPT
   fraction) halts A3 at 016020.40 while A1-A2 stays green -- the
   complement of A1-A2's blindness. But rounding one place HIGH (IBM
   61) leaves BOTH green, because for these operands any one placed
   below IBM 60 propagates the same carry: A3's fraction is zero so
   nothing carries either way, and A4's low half is all ones so
   everything does. So A1-A4 together pin the BOUNDARY -- the rounding
   one lands in the discarded half, not in the kept fraction -- and
   nothing in the routine so far distinguishes IBM 60 from IBM 61 or
   lower. Worth remembering if a later SRD sub-test ever disagrees.
   jb_af1c F210A5 (p.110) closes F210A "ARITHMETIC CHECKS" in eleven
   rows, and it is the unflagged analogue of A1: a 96-bit all-ones
   fraction in the N range at exponent +2, so the rounding overflows
   out of the kept 48 bits, and the expected result FPK67 still has
   exponent +2. That is the unnormalized rule -- "the overflow bit
   does not enter storage but sets LC" -- and A5 is the only place it
   meets an exponent that would move if the carry were absorbed.
   Absorbing it halts A5 at 016037.40 with F210A1-A2 and F210A3-A4
   both green.
   STILL UNCOVERED in F210A: the lost carry indicator itself. A5
   produces the overflow that sets LC and never asks about it; there
   is no BLC or BZLC anywhere in A1-A5. The routine's "TEST
   NORMALIZATION MODIFIER" section (F210A6, from 016041.40) is the
   next candidate, and it is also the first thing that will exercise
   SRD's NORMALIZED path -- every sub-test so far is SRD(U).
   jb_af1c F210A6-A7 (p.111), the routine's "TEST NORMALIZATION
   MODIFIER" section, is the FIRST SRD(N) in the diagnostic -- every
   sub-test through A5 is SRD(U), so the model's normalized path had
   never run. A6/A7 run it in the XFP and XFN ranges, where p.96 says
   normalization is suppressed, and their expected results FK109 and
   FK110 are still UNNORMALIZED (four and two leading zeros). Both
   passed first run. Honouring the modifier for flagged operands halts
   A6 at 016047.00 with A1-A5 all green -- A1/A2 are flagged too but
   round to a ZERO fraction, and normalizing zero shifts nothing, so
   A6/A7 are the first flagged sub-tests whose result is nonzero AND
   unnormalized, which is what it takes to tell the behaviours apart.
   Note SRD's normalized path on the UNFLAGGED side is still
   unexercised: F210A8 "TEST NORMALIZATION PROCESS" (016054.40) is
   where that starts, and it is also still the first candidate for LC.
   jb_af1c F210A8 (p.111) closes F210A and is the ONE sub-test in the
   routine where SRD actually normalizes: FK47 (exponent +50, fraction
   000fffffffff) with FK22's all-ones low half rounds to
   001000000000, which shifts eleven places left to 800000000000 and
   takes the exponent to +39 -- exactly FK52, pre-computed before the
   run. Forcing the unflagged path never to normalize halts it at
   016062.00 with A1-A7 green; A6/A7 survive because they are flagged,
   where the shift was already suppressed.
   jb_af1c F210B "TEST UNCHANGED REGISTERS" (p.111, 27 rows) guards
   p.96's "the entire accumulator and its sign byte register remain
   unchanged". B2's questions are live -- redirecting SRD's write to
   the accumulator's left half halts B2A (016103.40) and to the sign
   byte halts B2C (016107.40) -- while B1's do not fire, its registers
   being zero and a zero write leaving them zero.
   A STRUCTURAL FINDING from trying to break it the other way. SRD
   cannot be made to violate the rule by ADDING a write: an
   st.writeWord(addrAccSignByte, ...) alongside the existing
   st.writeWord(ea, ...) is a COMPILE error (bsc G0004, "methods that
   conflict in parallel"), because the variable-address write may
   itself target the sign byte -- the manual's own "unless used as the
   effective address". So the current write-port arrangement enforces
   the rule that F210B checks. That guarantee belongs to the
   arrangement, not to SRD, so F210B stays in the suite even though no
   single-line mutation isolates it today: it is the guard that would
   catch the rule being lost if the write ports are ever rearranged.
   (This previously named "section 1c step 5c's refactor" as the thing
   that would rearrange them. That refactor has since been withdrawn --
   see the 1c-audit -- so no such change is planned; the guard is kept
   against any future one.)
   jb_af1c F210C "ACCUMULATOR FLAGS TO MEMORY FLAGS" (pp.111-112, 22
   rows) guards the other half of p.96's storage-word sentence -- the
   accumulator flag bits go to storage bits 61-63, where F210A's BZB
   questions covered only bit 60, the sign. C1 pre-loads ROS with ONES
   before zeroing the accumulator, making it a test of COPYING rather
   than of leaving alone. Forcing the unflagged branch to write flags
   111 halts C1 at 016116.40 with F210A3-A4 green.
   A NARROW GAP found while probing C: the same forcing applied to the
   FLAGGED branch changes nothing anywhere. C1's accumulator is zeroed
   so it takes the unflagged path; C2's is all ones so it takes the
   flagged path but already expects flags of 7. Nothing in F210
   distinguishes the flagged branch's flag handling, because the two
   readings agree everywhere the routine looks.
   jb_af1c F210D "TESTS OF INDICATORS" (p.112, 13 rows) closes F210
   out, and D2 is the LOST CARRY oracle recorded as missing since A5.
   D1 clears MOP with BMOPZ and asks with BZMOP that a to-memory
   operation set it; D2 clears LC with BLCZ, runs the same 96-ones
   operand at exponent +2 that A5 uses, and asks with BZLC that the
   rounding overflow set LC. Suppressing MOP halts D1 (016133.40),
   suppressing LC halts D2 (016137.40) -- and under the LC suppression
   F210A5 and F210C both stay GREEN. A5 and D2 are complementary
   halves of one rule: what the overflow did to the stored word, and
   what it did to the indicator.
   F210 IS NOW TRANSCRIBED END TO END, 015775.00 to 016137.40 across
   seven programs, each ending exactly where the next begins.
   SLO (STORE LOW ORDER) IMPLEMENTED, driven by jb_af1c F211 "STORE
   LOW ORDER TEST ROUTINE" -- the second instruction this series has
   written from its own diagnostic. Per Ref. Manual p.97 the stored
   fraction is the accumulator's LOW half (bits 60-107) and the stored
   exponent is the accumulator's MINUS 48; sign and flags go to
   storage bits 60-63; the accumulator is not written. A flagged
   accumulator exponent is kept and normalization suppressed
   (propagated flags); an underflow of the -48 gives a GENERATED flag,
   and p.97 is explicit that normalization then DOES occur, which is
   why the shift precedes fpMakeExp rather than being suppressed by
   it. p.97 lists no LC for SLO, unlike SRD.
   SLO needed its own fpNormalize48. p.97 says "if noisy mode is also
   specified, ONES are entered from the right during the normalization
   shifting", where p.96 says of SRD that "noisy mode does not affect
   this operation" -- and fpNormalize96Wide could not serve, because
   its noisy fill lands in the low 48 bits, exactly the half SLO does
   not have.
   F211A1-A2 (p.113, 21 rows) are the flagged case and drove the
   implementation. F211A3-A4 (20 rows) are the first UNFLAGGED SLO and
   the only exercise of the -48: A3 takes FPK28 at +256 to FPK44 at
   +208, A4 takes FPK38 at +50 to FPK39 at +2, and the listing's own
   comments say "EXP+208" and "EXPONENT++2". Changing the subtraction
   to 47 halts A3 at 016170.00 with A1-A2 green.
   STILL UNEXERCISED in SLO: the normalized path, and with it the
   noisy-mode fill that fpNormalize48 exists for, and the
   generated-flag case where the -48 underflows. Everything so far is
   SLO(U). F211A5 onward (016201.00) is where to look.
   jb_af1c F211A7-A10 (p.114, 28 rows, the "TEST NORMALIZATION
   MODIFIER" section) is the first SLO(N) anywhere and CAUGHT A REAL
   MODEL BUG -- in fpMakeExp, which predates both new instructions.
   A7 and A8 check that a flagged accumulator exponent suppresses the
   shift; A9 is the real normalization, FPK53's fraction having 46
   leading zeros so +50 goes through -48 to +2 and then 46 places left
   to -44 (FK51). A10 drives the exponent to -1073, out of range, and
   expects FK112 -- whose exponent field is -49, and 1073 - 1024 = 49.
   So the machine keeps the LOW TEN BITS of an out-of-range magnitude
   and uses EF only to mark the overflow, where fpMakeExp wrote
   "em = gen ? 10'd0 : truncate(pack(mag))" and stored XFN -0. A10
   halted at 016243.00 with A7-A9 green (A9 normalizes too but stays
   in range), and the fix -- always keeping the low ten bits -- leaves
   the whole suite green, so nothing had been written against the
   wrong behaviour.
   Worth noting how it was found: the arithmetic was pre-computed
   against every expected constant BEFORE the run, which is what made
   the -49 visible as a discrepancy rather than as a mysterious halt.
   That step is cheap and has now paid for itself twice.
   jb_af1c F211B-C (p.114, 20 rows) closes F211. B1 is the SLO
   analogue of F210B -- all three registers set to ones, one SLO(U),
   three questions that none moved -- and has no zero-pattern
   sub-test, which F210B's probing showed never fires anyway. C is
   interesting by OMISSION: its whole indicator test is BMOPZ/BZMOP,
   and there is no LC question anywhere in F211 where F210D2 had one
   for SRD. That matches p.97, which lists no LOST CARRY among SLO's
   indicators because a shift has no carry to lose. The model was
   written that way from the page and the listing agrees by leaving
   the question out.
   F211 is transcribed A1-A4, A7-A10 and B-C; A5-A6 are deliberately
   skipped as more SLO(U) exponent-walking (2-48=-46, then -94), with
   no behaviour A3-A4 does not already cover.
   SHIFT FRACTION MADE 96-BIT, driven by jb_af1c F212 "SHIFT FRACTION
   TEST ROUTINE" (pp.115-121), the block immediately after F211.
   Reference Manual p.102: "Only accumulator bits 12-107 participate
   in the shifting; all other accumulator bits remain unchanged" -- 96
   bits across BOTH accumulator halves. The model's SHF arm shifted
   the 48-bit high half only and wrote back accLeft alone, so a bit
   starting in the low half could neither move nor be lost. F212A12 is
   the row that sees it: Z,$IND clears the indicators, FPK0 goes in
   the high half and FPK34 in the LOW (its fraction is 000000000001,
   one bit at IBM 107), then SHFL(U),107 must leave both halves +0 and
   turn LC ON (BZLC,SERS "ERROR IF LC INDICATOR OFF"). Injecting the
   old behaviour back -- reading the low half as zero -- halts A12 at
   016365.40 (SEN = 016366.00, the instruction after that BZLC) while
   A1-A11 STAYS GREEN. That green is the point, not a disappointment:
   A1-A11 load with DL (which zeroes the low half) and shift LEFT, so
   the low half is zero before and after and they cannot discriminate.
   Shift counts wider than the field are capped before forming "what
   fell off the top" -- A12 shifts left 107, A24 right 107.
   ALSO FIXED, MANUAL-PINNED NOT DIAGNOSTIC-PINNED: the arm used to OR
   ones into the vacated positions under noisy mode. p.102 rules that
   out -- "The operation is not affected by the normalization
   modifier. No noisy mode one bits are entered on left shift if noisy
   mode is specified" -- but every SHF in F212 is (U) and none selects
   noisy mode, so nothing transcribed would have caught it. Recorded
   as a manual reading, not a diagnostic result.
   ENCODING: SHF's amount rides in the address field as amount<<7 and
   its DIRECTION is spelled with the SIGN MODIFIERS, not with address
   bit 11 -- p.102, "the sign of the shift ... is subject to
   modification by the sign modifiers". The listing prints SHFL(U),1
   and SHFR(U),1 with the SAME address (200 octal, direction bit
   CLEAR), differing only in bits 19-20: SHFL/SHFA = A (.67),
   SHFR/SHFNA = A+N (.77), SHFN = N (.57), bare SHF = neither (.47).
   Emitting amount*128+64 for SHFR would have been wrong twice -- the
   address would not match the page, and N would invert a set bit back
   to a LEFT shift, which for a symmetric operand can pass silently.
   strap_asm gained SHFL and SHFR; SHFA/SHFN/SHFNA need no rule, since
   the generic suffix loop strips them to SHF, itself a real FP op.
   The listing's "Z,SIND" is Z,$IND -- STRAP's dollar sign scanned as
   an S -- and $IND is the Appendix A system symbol for word 11.
   F212A IS COMPLETE (A1-A11, A12-A23, A24-A30). A24 is the LC-OFF row
   (SHFR 107 after BLCZ, "ERROR IF LC INDICATOR ON") -- it closes the
   coverage gap noted above for the RIGHT-shift side only; nothing in
   F212A still asks for LC off after a LEFT shift. A26 pins "NORM MOD
   IGNORED" with SHFL(N),1 ("200.27 20", the unnormalized bit CLEAR)
   behaving as SHFL(U),1, which is p.102's "not affected by the
   normalization modifier". A27-A30 run flagged XFP/XFN operands and
   check SIXTY bits at offset 68 rather than 48 -- the exponent
   together with the fraction -- because the question there is that the
   shift leaves the EXPONENT alone.

   TWO REAL I-BOX BUGS, both found by F212A25 and neither reachable by
   anything else in the suite. A25 is SELF-MODIFYING CODE: a CM1111
   writes six ones into the address field of the VERY NEXT instruction
   and then executes it.
     (1) PROGRAM STORE COMPARE DID NOT REWIND THE FETCH STREAM. The
     I-box invalidated a buffered word on a matching store, but
     prefetch only ever issues at `nextFetch` and moves FORWARD, so a
     word at or ahead of the instruction counter was dropped and never
     re-read -- and mkStretchCore's prepare arm simply retries when
     lookup misses. The model livelocked at 016500.00, the modified
     instruction's own address. Fixed by rewinding `nextFetch` to the
     invalidated word, guarded by `sw >= pcw` so a store to a word the
     counter has already passed cannot drag the stream backward.
     (2) THE REWIND THEN BROKE `nextFetch`'s INVARIANT, and the stall
     merely MOVED to 016501.40. `nextFetch` means "the lowest word not
     yet buffered"; after a rewind the word after the invalidated one
     is usually still held by the other Y, and re-requesting it put
     BOTH buffers on the same address. Only strictly-lesser addresses
     are freed by "the counter has passed it", so neither slot ever
     freed, the word after them was never fetched, and the core wedged
     again. Fixed by skipping addresses already held or outstanding
     when advancing `nextFetch`. Diagnosed from a temporary trace of
     the prepare arm (prepared=0 with everything else clear) plus one
     of the Y buffers, not by reading -- the second bug was invisible
     until the first was fixed.
   ORDERING IS CORRECT BY CONSTRUCTION and is a SEPARATE claim from
   those two: a re-fetch cannot read a stale word, because
   StretchStorage issues no read at all while the store queue is
   non-empty (`!busUsed && !issued && !storeQ.notEmpty`), and
   mbcu.canAccept requires the target unit free, so a read cannot
   overtake the store inside its memory unit either.
   A25 CANNOT GUARD EITHER FIX ON ITS OWN, which is why
   decks/store_then_execute.strap was added beside it. A25 patches
   effective-address bits 12-17, which the shift ignores by
   definition, so the stale and the modified instruction are BOTH
   no-op shifts: the row proves the machine does not hang, not that
   the re-fetch saw the new word. The new program has the same shape
   -- a CM1111 into the next instruction's address field -- but sets a
   bit that MATTERS, turning "L(U), SRC0" into "L(U), SRC1" so stale
   and fresh give different answers. store_close_to_fetch.strap
   covered store-then-LOAD; store-then-EXECUTE had no test at all,
   which is why this survived.

   F212B AND F212C DONE. B "TESTS OF SIGN AND MODIFIER COMBINATIONS"
   (p.119) runs the four spellings, all at the same address 200 octal
   with the direction bit CLEAR, so the direction is entirely the
   modifiers' doing: SHFR ".77" A+N right, SHFA ".67" A left, SHFN
   ".57" N right, SHFNA ".77" A+N right. B1 and B4 assemble to the
   IDENTICAL word -- the page prints it twice -- so between them they
   pin the STRAP spellings, not the machine. B3 IS THE ONLY
   DISCRIMINATING ROW: it is the one place N acts WITHOUT A, so it is
   what separates "invert the address bit" from "ignore N unless A is
   present". Injecting exactly that (invert only when absSign is also
   set) halts B3 at its first check -- SEN 016557.40, the BRGZ after
   the high-order question -- while F212A12-A23 STAYS GREEN, because
   every SHFR there carries A and cannot see the difference.
   C "TEST UNCHANGED REGISTERS" (pp.119-120) is the guard on the new
   three-write SHF arm, and it earns that name: fill both accumulator
   halves and the sign byte with ones, SHFL 1, then ask three separate
   questions -- C1 CT1010(BU,12) at offset 116 (IBM 0-11, the
   EXPONENT), C2 CT1010(BU,20) at offset 0 (IBM 108-127, the part of
   the right half OUTSIDE the fraction), C3 CT1100(BU,8) on word 10
   (the sign byte). Injecting the obvious way to break the new arm --
   fpdAccRight(v, 0) instead of fpdAccRight(v, accRs), dropping
   oldRight[19:0] -- halts C2 (SEN 016602.00) while F212B stays green,
   since B never looks at those bits. So the two blocks are not
   redundant: each catches what the other cannot.
   ENCODING NOTE worth keeping: the page prints C's third row as
   "BBZ,8,13,$+1." -- that comma is STRAP's word.bit POINT, scanned
   wrong. It is BBZ,8.13 (word 8, bit 13), which is exactly the 0o10 /
   0o15 pair in the assembled "10.15 80 016573.74 06".

   F212D DONE, AND F212 IS COMPLETE (A, B, C, D). D1 is LOST CARRY in
   three sub-cases, each preceded by a BLCZ clearing LC: ones in both
   halves + SHFL 1; L(U),FK134 + SHFL 1; L(U),FK134 + SHFL 2, closed
   with BZLCZ. D2-D5 cover all four arithmetic result indicators, each
   after a Z,$IND, asking that the right one came on AND the other
   three stayed off: D2 FK55 negative nonzero -> RLZ+RN; D3
   DLN(U),FPK0 a NEGATIVE ZERO -> RN+RZ with RLZ and RGZ off; D4
   positive zero -> RZ; D5 FK21 positive nonzero -> RGZ. D2's SHF(U),3
   (".47 20") is the only shift in all of F212 carrying NEITHER sign
   modifier, so its direction comes from address bit 11 alone.
   D3 IS THE INTERESTING ROW and it is verified by injection: the
   model's setResultIndicatorsFp has RLZ = !zero && negative but RN =
   sign outright, so a negative zero sets RN WITHOUT RLZ. Making RN
   depend on !zero as well halts D3 at its BZRN (SEN 016627.00, the
   check immediately after DLN(U),FPK0) while F212B stays green.

   CORRECTION TO THIS DOCUMENT'S OWN NOTE ABOVE. The "ONE TRAP WAITING
   IN F212D1" paragraph said D1 is where the carried-forward low half
   "starts to matter" and to pre-compute D1 by carrying accRight
   forward. The MECHANISM is real -- L(U) is single-precision, writes
   only the high half and sign byte, and leaves the low half holding
   what the previous shift left (fffffffffffe after D1a) -- but the
   CONCLUSION was wrong: at shift counts of 1 and 2 the bits that
   leave IBM 12 come from the high half alone, and FK134's top
   fraction bit is 1, so D1's LC answers do not depend on the low half
   at all. Computed before running, not discovered by a halt. D1 tests
   LOST CARRY, not the carry-forward; nothing transcribed so far tests
   the carry-forward.

   THE LC COVERAGE GAP PERSISTS ACROSS THE WHOLE ROUTINE, and that is
   now measured rather than inferred from A alone: with lc forced True
   unconditionally on a left shift, F212D and F212A24-A30 BOTH stay
   green. So no row anywhere in F212 requires LC to be OFF after a
   LEFT shift -- A24 is the LC-off row and it shifts RIGHT, and every
   LC question in D1 wants LC ON. Still open, and no longer expected
   to close inside F212.

   NEXT IN THE LISTING: p.122 banners "----F212-X---ADD TO FRACTION
   ROUTINE", so F+ (ADD TO FRACTION, opcode 1010010, not yet
   implemented) is what immediately follows F212, beginning at SAP14
   016651.00 with F212XA1. That settles the question the older
   paragraph above left open by guessing -- F+ is next, and it is a
   MODEL-DRIVING block rather than a pure transcription.
   COVERAGE LIMIT, measured not assumed: NOTHING in A1-A23 requires LC
   to be OFF after a LEFT shift. A12 wants it ON; A24 is the "ERROR IF
   LC INDICATOR ON" row but shifts RIGHT, where the model cannot set
   it at all. Forcing lc = True unconditionally on the left branch
   leaves BOTH blocks green -- so the sh == 0 case (which leans on
   BSV's >> 96 being zero) is currently unguarded by any test. A24 and
   D1 are where that closes. Noted in the arm and in both program
   headers rather than left as an assumption.
   ONE TRAP WAITING IN F212D1, worth writing down before it becomes a
   mysterious halt: now that SHF is 96-bit, THE ACCUMULATOR'S LOW HALF
   IS LIVE STATE ACROSS SUB-TESTS. The single-precision FP arms write
   only addrAccLeft and addrAccSignByte -- fpAccLeft(x, oldLeft)
   preserves IBM 60-63 and nothing touches addrAccRight -- so an L or
   a + leaves whatever the previous instruction put in the low half,
   and a subsequent left shift pulls accRight[63:20] up into the high
   half. This is faithful (D+'s own p.95 text has bits 108-127 remain
   unchanged), and it was invisible while SHF was 48-bit. F212D1 is
   where it starts to matter: it does C1111(BU,64),FPK1,64 and
   C1111(BU,64),FPK1 (both halves all ones), SHFL(U),1, then later
   L(U),FK134 and another SHFL(U),1 -- and that L does NOT clear the
   low half. Pre-compute D1 by carrying accRight forward from
   sub-test to sub-test, not by assuming zero the way A1-A23 could.

   F212-X (ADD TO FRACTION) STARTED, SUB-BLOCK F212XA DONE (pp.122-123,
   016651.00-016740.00, nine sub-tests XA1-XA9). This is the first
   model-driving block since F210: F+ was in opcodes.py and in the
   decoder's valid-op list but not in StretchExecute's `known` set, so
   it set OP INVALID.

   F+ IS D+ WITH ONE SUBSTITUTION, and the substitution has to happen
   at the right moment. Reference Manual p.101: "the exponent of the
   operand in the accumulator is used for both the addressed operand
   and the operand in the accumulator... When the accumulator operand
   is a value in the XFP or XFN range, the fraction addition is not
   performed." Implemented by copying ef/em/es (NOT the flags, which
   stay the addressed operand's, because that is what the TF/UF/VF
   indicators and D+'s flagged-survivor path read) from the
   accumulator onto the storage operand and then calling fpAddDouble
   unchanged. The second sentence then needs no code: equal exponents
   put both operands in the same range, so a flagged accumulator takes
   fpAddDouble's like-flagged branch, which returns `a`.

   ORDER IS THE LOAD-BEARING PART, AND XA4 IS THE ROW THAT PINS IT.
   Six of the nine sub-tests (XA1-XA3 with an XFP accumulator, XA7-XA9
   with XFN) demand the accumulator back untouched, and they pass
   whether the range test happens before or after the substitution.
   XA4 is the discriminator: an N accumulator with an XFP OPERAND,
   where the addition must be performed. Test the ranges first and the
   operand's own XFP exponent sends it down the no-addition path and
   the sub-test fails. Verified by injection, not by reading.

   NEW COVERAGE, MEASURED: F+ IS THE ONLY OP IN THE TREE THAT FORCES
   TWO OPERANDS TO EQUAL EXPONENTS, and that turns out to reach a line
   nothing else did. fpAddDouble's flagged path sets `res` in an
   else-if ladder over the range combinations and then, for LIKE-
   flagged pairs, OVERWRITES it unconditionally with the tie-break
   `res = (fpExp(hb) > fpExp(ha)) ? b : a`. (Unconditionally: the
   second `if` is not a rung of the ladder above it. Reading it as an
   else -- which is easy to do and I did -- makes the tie-break look
   like a no-op at equality, and predicts the opposite of what
   happens.) Because F+ makes the two exponents exactly equal, the
   strict `>` is what returns the ACCUMULATOR; `>=` returns the
   storage operand, whose fraction is {w[51:4], 48'b0}. Injected: XA1
   then compares 555555555555/000000000000 against FK23/FK22 and
   halts at 016654.40, its first BRGZ. Scanning every FP add in every
   program for a like-flagged operand pair finds them in five
   programs and an EQUAL-exponent one in none, so before F212XA
   nothing pinned that comparison at equality.

   THREE INJECTIONS, EACH HALTING ON THE ROW IT SHOULD (SIC's stored
   address decoded from SEN):
     tie-break `>` -> `>=`          016654.40  XA1's high-half check
     drop the exponent substitution 016676.40  XA4's high-half check
     F+ does not report LC          016715.40  XA6's BZLC
   The second is the order test: with the substitution gone, XA4's
   XFP operand keeps its own exponent, the pair goes down the flagged
   path, and the addition that must happen does not.

   A COVERAGE LIMIT, MEASURED FROM THE PRINTED CODE RATHER THAN THE
   MNEMONICS: every F+ in the whole of F212-X is unnormalized. The
   unnorm bit is bits-18 of the FP format, printed as the first octal
   digit of the pair -- .45 for XA1-XA9, XC1 and XC2, .65 for XB1
   (F+A) and .75 for XB2 (F-A, which is F+ with both sign-modifier
   bits). All thirteen have it set, so F+'s NORMALIZED path never
   executes in this routine and will not be closed by finishing XB or
   XC. Alongside the LC-after-a-left-shift gap from F212D.

   XA6 IS THE ONE ARITHMETIC EDGE: 000000000001_ffffffffffff +
   ffffffffffff_000000000000 over the 96-bit fraction carries out of
   IBM bit 12. The listing demands high 000000000000 (FPK67), low
   ffffffffffff (FPK32), the exponent UNCHANGED at +2, and
   "BZLC,SERS -- ERROR IF LC INDICATOR OFF": the carry is dropped, not
   renormalized, and LC records it. All nine expected results were
   computed from the pool constants against the listing's own
   comparison operands before the model ran, and the block passed
   first try.

   TRANSCRIPTION NOTES. (a) XA2's comment reads "-EXP++50" but writes
   FK38 at 022210, whose exponent is +1023; FPK38 at 022053 is the
   +50 constant and XA5 is the row that uses it. The range annotation
   "XFP + N RNGS" is right and FK38 is in the N range, so only the
   "+50" is loose, and it cannot matter: XA2's accumulator is XFP so
   the operand's exponent is discarded either way. (b) On p.123 the
   two connective rows of XA8 print their third field as "30" where
   all 34 other occurrences of the identical instruction print "80";
   read as OCR damage. (c) FPK23 is transcribed with two different
   values in this tree -- ...525250 in three programs, ...525230 in
   fp_compare_f202g.strap -- and the discrepancy is already SETTLED:
   F205B's own note records that 3 and 5 are near-identical in the
   pool's typewriter font and that the block's arithmetic decides it
   (B20/B22 add FPK4 to the magnitude of FPK23 and expect the
   all-ones FPK22, which only "250" gives; the model on the "230"
   reading came out one unit short and halted). Reading p.176 again
   here reproduced "230" in both the source and the assembled-value
   column, which is a good reminder that re-OCRing the same scan is
   not independent evidence. So fp_compare_f202g.strap is the outlier
   and was corrected to ...250; its KR compares pass either way, which
   is why it went unnoticed. XB uses FPK23, hence the check.

   F212XB AND F212XC DONE, AND F212-X IS COMPLETE (XA, XB, XC;
   016651.00-017005.40). XB "SIGN AND MODIFIERS" is two sub-tests that
   address the SAME operand and differ only in the invSign bit: F+A
   forces it positive so the magnitudes subtract, F-A inverts it back
   so they add, and each closes with "BB,10.4,$+2.0 -TEST SIGN BIT 1"
   demanding a negative result either way. F-A is the sixth
   written-minus mnemonic (after M-, M-A, -MG, M-MG, D-, D-MG) and
   strap_asm gained the rule; F+A needed none, the generic "A" suffix
   strips to F+.

   XB CLOSES A GAP XA COULD NOT REACH. Every F212XA row is a plain F+,
   so nothing there separates db.sign = opnd.sign (sign modifiers
   already applied) from the raw storage word's sign bit. Injecting
   the raw bit halts XB at 016746.00 -- XB1's first BRGZ -- and leaves
   XA green.

   XC "TEST UNCHANGED REGS" zeroes $L/$R/$SB, runs an F+, and checks
   that R 44-63 (IBM 108-127) and sign byte bits 0-3 and 5-7 survive;
   then repeats it with everything set to ones. Bit 4 is deliberately
   excluded, being the result sign. Injecting the loss of
   fpdAccRight's oldRight[19:0] halts XC2 at 017001.40, its "DOES
   R44-63 REMAIN+1-S" check; XC1 cannot see it, its low 20 bits being
   zero either way, which is why the block runs both polarities.

   A CLAIM OF MINE THAT THE INJECTION FALSIFIED, recorded because the
   commit message for XB/XC (7579bc6) asserts it and is already
   pushed. I read XC1's "MEM FLAGS+7" comment -- FPK21's flag bits are
   111 against a just-zeroed accumulator -- as the row that catches an
   implementation taking the sign byte's flags from the ADDRESSED
   OPERAND rather than from accS, and said so. It does not. Injecting
   sbWith(accS, sign, r.res.flags) leaves BOTH XC sub-tests green.
   The reason is structural and specific to F+: fpAddDouble's
   unflagged path builds its result with `flags: a.flags` always, and
   on the flagged path F+'s exponent substitution makes the two
   operands like-flagged with equal exponents, so the tie-break
   returns `a`. There is no F+ input for which r.res.flags differs
   from the accumulator's, so the two expressions are equivalent and
   nothing can separate them. For D+ they are NOT equivalent -- its
   flagged path can return the storage operand whole with its own
   flags, which is what F208C2 pinned -- and that remains the only
   cover the sbFlags(accS) choice has. XC1's check is still a real
   test of a MACHINE; it just cannot fail on this model.

   THE UNIFYING MECHANISM, and it is worth stating precisely because
   it has now bitten three times in this one routine: F+ makes the two
   operands identical in exponent, which silently MERGES paths a
   reader expects to be distinct. Everything downstream that
   discriminates on an exponent difference collapses.
     - fpAddDouble's like-flagged tie-break becomes an equality test,
       so the strict `>` -- and only the strict `>` -- returns the
       accumulator.
     - r.res.flags becomes provably a.flags on both paths, so
       sbFlags(accS) and r.res.flags are indistinguishable for F+.
     - r.psh = (adiff > 48) is DEAD for F+: adiff is always 0. So is
       the `adiff > 95` early return. The arm still carries the PSH
       line, deliberately -- keeping it shaped like D+'s is worth more
       than removing dead uniformity -- but nothing can exercise it.
   The two mistakes were not the same mistake, either. One was reading
   an unconditional `if` as an `else`; the other was taking a
   listing comment that names an interesting input ("MEM FLAGS+7") as
   evidence that the input discriminates. Only the injections
   separated them.

   OPEN COVERAGE ON F+, all three of which F212-X cannot close:
   the normalized path (every one of the thirteen F+ rows is %U); LS,
   which IS reachable -- an exact cancellation gives a zero result
   fraction with non-zero operands -- but which no row here produces;
   and PSH, which is not reachable at all, per above.

   F213 (ADD TO EXPONENT) DONE, AND IT FOUND THREE BUGS IN AN
   INSTRUCTION THAT HAD BEEN GREEN FOR MONTHS. E+ was implemented long
   ago as a plain exponent sum and nothing had ever contradicted it.
   A1-A9 (pp.125-126) walk Fig.32's range table exhaustively and A10-A13
   (pp.126-127) the normalization modifier; commit 1e11abd.

     1. No flagged-range table. p.102 defines E+'s flagged behaviour by
        reference to MULTIPLY -- Fig.32, XFP over everything, XFN over
        N, ties to the accumulator. fpMul already had the selector; it
        is now fpExpRangeWinner and both callers share it.
     2. Normalization was 48-bit where p.102 says "the accumulator
        exponent and fraction bits 12-107 are normalized", and the arm
        never wrote addrAccRight at all. Same paragraph, third clause,
        also wrong: a generated EF suppressed normalization for either
        sign, where the rule is "occurs if ES is 0 and is suppressed if
        ES is 1".
     3. fpExp DROPS EF. An exponent that has to be arithmetic across
        the flagged boundary loses 1024.

   BUG 3 WAS UNREACHABLE UNTIL BUG 2 WAS FIXED -- the old guard never
   normalized a flagged value, so the path was dead code. That is the
   second time in two routines that a fix has uncovered a fault beneath
   it (F212's PSH deadness was the other shape of the same thing), and
   it is an argument for re-running the diagnostic after every fix
   rather than batching them.

   fpExp IS DELIBERATELY LEFT WRONG-LOOKING. It returns the ten-bit
   magnitude field, which is what every existing caller wants: a
   comparison between two operands of the SAME range sees the same EF
   on both, so the missing 1024 cancels. fpExpFull adds it and is used
   only where a value must survive the boundary. The two coincide
   exactly when ef == 0, which is WHY L/LWF/E+I are still correct with
   the plain one -- each guards normalization on v.ef == 0. Recorded
   next to fpExpFull, because loosening such a guard without switching
   the function reintroduces A12.

   WHAT THE INJECTIONS MEASURED, and the one place the block is blunt:
     plain exponent sum (the arm as it stood)   halts A1  017017.00
     generated EF always suppresses (old rule)  halts A12 017150.40
     normalize only the high 48                 halts A12 017150.40
   The last two, AND bug 3, all halt at the SAME row with byte-identical
   SEN. A12 carries three distinct faults and cannot separate them;
   what separated them was reading the accumulator, where ACCR came
   back exactly right and ACCL's exponent field was 37 against FK57's
   1061. Worth remembering: a halt address identifies a row, not a
   cause, and when several faults converge on one row the register dump
   is the only thing that distinguishes them.

   Modelling the injected arm over all nine A-rows (fpExp's dropped EF
   included) says A5 is the ONLY sub-test a plain sum satisfies -- it
   is the only one that adds anything -- so eight of nine carry the
   range table. A9 is the narrowest miss, failing by one in em (766
   against 767, since -767-1023 = -1790 and 1790-1024 = 766).

   COVERAGE GAP IN F213A, CLOSED BY THE VERY NEXT BLOCK. No E+ row in
   A1-A13 carries a sign modifier (A1-A9 print ".45 60", A10-A13 ".05
   60"; absSign and invSign zero in both), so nothing there tests "the
   sign modifiers are ignored if either one or both of the exponents
   are in the XFP or XFN range" -- which matters because es is exactly
   what separates XFP from XFN. F213B "TESTS OF SIGN AND MODIFIER
   VARIATIONS" (p.128, from 017163.00) is that test, and its own header
   states the rule the other way round: "THE SIGN MODIFIERS APPLY TO
   THE SIGN OF THE EXPONENTS ONLY". So the gap is a to-do, not a
   permanent hole -- do not cite it as unclosable the way the F+
   normalized-path gap genuinely is. F213B also brings E-, a written-
   minus mnemonic the assembler has not seen (E-%U prints "22020.55
   60", E+ with invSign; E-A%U prints ".75 60"), which will be the
   seventh of that family after M-, -MG, M-MG, D-, D-MG and F-.

   STILL GENUINELY OPEN after F213: E+I, which p.102 makes the same
   operation as E+ but which no transcribed block drives.

   F213B AND F213C DONE, F213 COMPLETE (A, B, C), commit f134a1d. B is
   sixteen sign-and-modifier sub-tests, C the unchanged-registers pair;
   both green on the model first run, suite 156.

   THE GAP FROM d2b730d IS CLOSED, AND MEASURED. F213A could not test
   p.102's "the sign modifiers are ignored if either one or both of the
   exponents are in the XFP or XFN range", because every A row is a
   plain E+. B10 and B11 pair an N accumulator (+256) with FPK48, whose
   -1791 exponent is XFN, and demand -1791 back. Injecting the fault --
   apply the modifiers BEFORE the Fig.32 range test -- halts F213B at
   017221.00, which is B10, and leaves F213A1-A9 green. So the rule the
   E+ arm followed on the manual's authority alone is now pinned by the
   diagnostic.

   THE 2x2 IS NOT AS EXHAUSTIVE AS IT LOOKS, and this is the third time
   in three routines that a suggestive row turned out not to
   discriminate, so it is worth stating as a pattern rather than an
   anecdote. Four B sub-tests address the flagged FPK48 across all four
   modifier combinations, but only two can detect the fault:
     B13  no modifier   es untouched, FPK48 stays XFN      blind
     B16  N+A           A clears es, N sets it again --
                        they CANCEL, FPK48 stays XFN       blind
     B10  A alone       es cleared -> XFP +1791            discriminates
     B11  N alone       es cleared -> XFP +1791            discriminates
   The general shape, seen now at F212XC1 (a substitution had collapsed
   the two flag sources), at F212XA (an unconditional if read as an
   else) and here (two modifiers cancelling): WHEN AN INSTRUCTION
   REWRITES ONE OPERAND FIELD FROM ANOTHER, OR WHEN TWO MODIFIERS TOUCH
   THE SAME BIT, COUNT THE CASES THAT ACTUALLY REACH THE CODE, NOT THE
   CASES THE LISTING ENUMERATES.

   Assembler: E-/E-A -> E+ with N / N+A, the seventh and last of the
   written-minus family (M-, M-A, -MG, M-MG, D-, D-MG, F-, E-).

   F213C checks the sign byte in ONE eight-bit connective where F212XC
   needed two pieces: E+ never writes the sign, so bit 4 need not be
   excluded, and the printed code shows it ("010000.07" against
   F212XC's "004000.07"). Both its sub-tests take the flagged path from
   opposite sides -- C1's zeroed accumulator against an all-ones FPK1
   (XFN memory wins), C2's all-ones accumulator, itself XFN, against
   FPK0 -- which neither comment says.

   F213D DONE, F213 COMPLETE (A, B, C, D -- 40 sub-tests), commit
   320debc. D1-D4 are the arithmetic result indicators, D5-D9 the
   exponent range ones. D5 AND D6 ARE THE PAIR WORTH HAVING: the pocket
   card gives indicators 28 (XPFP) and 29 (XPO) what reads as the same
   predicate, both "E >= 2^10", and both sub-tests produce a result
   >= 2^10 while demanding their own indicator on and the other OFF. So
   the distinction is not magnitude but PROVENANCE -- D5's operand is
   already XFP so Fig.32 propagates its flag, D6's two N operands sum
   across the boundary so the flag is generated. That is fpRangeBits'
   two arguments, and F213D is the first block to drive them through
   E+'s flagged path. Injecting `gen` for `prop` halts D5 at 017317.00;
   never clearing ZM halts D5's ZM row at 017331.00; F213A stays green
   through both.

   F213-X (ADD TO EXPONENT IMMEDIATE) DONE, commit b77ea83, AND IT
   CLOSED THE E+I ITEM THE RIGHT WAY. 1e11abd deliberately did NOT port
   the E+ fixes to E+I, on the grounds that no block drove it; F213XA
   is that block and rediscovered both faults independently. E+I now
   has Fig.32, the ES normalization rule, fpExpFull and the 96-bit
   fraction on the diagnostic's authority rather than on an argument
   from similarity. Worth keeping as a method note: when two
   instructions are "the same operation", waiting for the second one's
   own block costs only sequencing and buys a real second measurement.

   THE IMMEDIATE HAS A RANGE OF ITS OWN -- E+I's addend is a 12-bit
   exponent field (EF, ten-bit magnitude, ES at address bits 17, 16-7,
   6), so +2047 is XFP and -1791 is XFN and Fig.32 applies between the
   accumulator and the IMMEDIATE. XA1 and XA7 are ties resolved to the
   accumulator from the XFP and XFN sides; XA8 is the only row the
   immediate wins. XA8 is also self-modifying ("CHECK THAT BITS TO THE
   RIGHT OF EFFECTIVE ADDRESS ARE IGNORED"): a CM1111 sets address bits
   5-0 to ones and the patched instruction then executes, so the block
   exercises store-close-to-fetch as well.

   THREE INJECTIONS, and the second one is the lesson:
     no Fig.32 table (the arm as it stood)   halts XA1  017432.00
     the immediate's ES ignored              halts XA4  017462.00
     honours the bits to the right           halts XA8  017523.00
   The ES injection halts at XA4, NOT at XA3, even though XA3 is the
   earlier row with a negative immediate: XA3's accumulator is XFP
   +1791 and the sign-flipped immediate is still XFP +1791, so the tie
   resolves to the accumulator either way and XA3 is blind. That is the
   "count the cases that actually reach the code" rule turning up
   unprompted in the results rather than in review.

   The third injection had to be designed for that too. Reading es from
   ea[0] would have halted at XA3 -- the first negative immediate --
   and proved nothing about the ignored bits; es = ea[6] ^ ea[5] flips
   only where XA8's CM1111 patches, so it discriminates XA8 ALONE.

   Assembler: E+I now takes its addend as a SIGNED EXPONENT the way the
   listing writes it ("E+I(U), +2047"), encoding EF, the low ten bits
   of the magnitude and ES into address bits 17, 16-7 and 6 -- the same
   representation fpMakeExp stores and fpExpFull reads back. All five
   immediates reproduce the printed code. Without a sign the field
   stays an ordinary effective address (fp_exp_shift.strap's
   "E+I(N), 128.0"), the two forms told apart by the sign alone.

   F213-XB AND F213-XC DONE, F213-X COMPLETE (XA 8, XB 16, XC 2),
   commit c60b1ad. The E+I arm applied no sign modifiers at all; XB
   drives them. Its header is narrower than F213B's: for E+I there is
   no addressed operand, so the only sign in play is the ADDEND's own
   ES in bit 6 of the effective address.

   PREDICTED, THEN MEASURED -- the first time this session an injection
   was written down as a falsifiable prediction before running:
     no modifiers at all   predicted XB3   halted XB3   017542.00
     invSign dropped       predicted XB3   halted XB3   017542.00
     absSign dropped       predicted XB10  halted XB10  017567.00
   F213XA stays green through the first, having no modifiers anywhere.
   The absSign result is the one worth having: it sails PAST XB2 and
   XB6, which apply A to a POSITIVE addend and therefore change
   nothing. XB12 and XB16 are blind for the other reason -- A makes the
   addend positive and N puts it back, so the pair cancels. Six of the
   sixteen carry N, two carry A, and four carry nothing at all.

   ALL SIXTEEN ARE N-RANGE, so XB pins that the modifiers are APPLIED
   and nothing about their being IGNORED when an exponent is flagged.
   For E+ that is F213B10/B11; for E+I no block reaches it and the
   model follows p.102 by analogy. OPEN, and not closable inside F213.

   Assembler: E+AI, E-I, E-AI are the one family whose modifier letters
   sit INSIDE the mnemonic (the "I" belongs to the operation), so the
   generic trailing-N/A rule cannot reach them and all three needed
   explicit entries -- unlike E+A, F+A, D+A. They print .67, .57, .77
   against plain E+I's .47.

   A DEFECT IN THE DIAGNOSTIC ITSELF, not in the scan: F213XC2's final
   CT1100 ("DOES SB0-7 REMAIN+1-S") has no SIC/branch after it, where
   every other check in F213 does, so the comparison runs and its
   result is discarded and XC2 effectively checks only R44-63. The
   instruction lengths rule out a dropped row -- CT1100 is a full word
   at 017626.40-017627.00 and BD is printed at 017627.40, leaving
   nowhere for the pair -- and the assembled PASS lands on 017627.40
   independently. Unlike the FPK23 "230/250" and FPK49 "22056/022066"
   calls, this is not OCR damage: the addresses are internally
   consistent. Transcribed as printed.

   F214A/B/C DONE (commits 9ee7fcd, fe0c2be), suite 172. The multiply
   routine found NO BUGS -- fpMul already had the Fig.32 table E+ was
   missing -- but it converted three assumptions into measured facts:
   that multiply leaves IBM 64-127 alone, that fpMul's range selector
   is right across all four combinations, and that multiply's sign
   modifiers act on the FRACTION sign where E+'s act on the exponent's.

   F214C ANSWERED A QUESTION 9ee7fcd HAD RECORDED AS UNANSWERABLE, two
   commits later. C2 fills the sign byte, the left word and the right
   word with ones, multiplies by zero, and demands the right word still
   be all ones; a 96-bit product written into IBM 12-107 would zero IBM
   64-107 and fail. So the single-length result the model already
   produced is correct, for a reason nothing had checked.

   FOUR INJECTIONS, AND ONE OF MY PREDICTIONS WAS WRONG IN A USEFUL
   WAY:
     double-length product     predicted C2's R check   halted C2  OK
     IBM 60-63 not preserved   predicted C1's check     halted C2  WRONG
     sign modifiers ignored    predicted F214B3         halted B3  OK
   C1 CANNOT catch the 60-63 clobber. It zeroes everything first, so a
   fault that WRITES ZEROS leaves it looking correct; only C2, which
   fills those bits with ones, can see it. That is why the C1/C2 pair
   is not redundant -- C1 catches "multiply leaves garbage behind", C2
   catches "multiply clobbers with zeros", and neither alone suffices.
   Generalises the blindness rule in a new direction: a test whose
   set-up value equals the faulty output is blind to that fault,
   whichever way round the values fall.

   Both negative controls held: F214A stays green through the
   double-length and sign-modifier injections, seeing neither the low
   half nor the modifiers.

   The A-BLINDNESS PATTERN HAS NOW APPEARED SIX TIMES across four
   routines and is stable enough to state as a rule: a modifier that
   FORCES A SIGN POSITIVE is invisible wherever that sign is already
   positive, so in any N+A matrix expect about half the rows to be
   blind to A. F214B4 is blind and F214B5 carries it, the same split as
   F213B's B16/B10 and F213XB's XB12/XB10.

   A SPELLING HAZARD: the listing's two uses of "%N" around multiply
   mean different things -- F214A5's "*%N" is the NORMALIZED modifier
   on a bare `*` (printed .01), F214B3's "*N%U" is the mnemonic `*N`
   with the unnormalized modifier (printed .51). Only the printed code
   tells them apart. Neither needs an assembler rule.

   F214D DONE, F214 COMPLETE (A, B, C, D), commit cedeaa1, suite 174.
   D6 IS THE FIRST TEST OF ZM ANYWHERE IN THE TRANSCRIBED DIAGNOSTIC:
   fpMul has always set it from `normalized && zero && (e > -1024)` and
   nothing had ever reached that condition. D1/D2 separate propagated
   from generated a second time, now through multiply where F213D5/D6
   did it through E+, so fpRangeBits' two boolean arguments finally
   have two independent callers.

   THREE INJECTIONS, TWO PREDICTED AND ONE WRONG IN THE MOST USEFUL WAY
   YET:
     ZM never set                   predicted D6   halted D6  020106.00
     ZM ignores the (N) modifier    predicted D1   PASSED -- nothing
                                                   in F214 catches it
     flagged reported as generated  predicted D1   halted D1  017766.00

   WHY THE SECOND PREDICTION WAS WRONG, and it is the sharpest instance
   of this session's recurring rule. I reasoned that D1 would catch it
   because D1's product is zero (FK35's fraction is zero) and its
   multiply is unnormalized. But D1's operands are BOTH FLAGGED --
   FK59 XFP times FK35 XFP -- so fpMul takes the Fig.32 path and
   RETURNS EARLY, never reaching the zm assignment at all. The line I
   was testing is unreachable for those inputs.

   Scanning all fifteen multiplies in F214: the only one where dropping
   `normalized` changes anything is C1 (FPK0 x FPK56, unflagged, zero
   product, unnormalized) -- and C1 checks REGISTERS, not indicators.
   So nothing in F214 discriminates that term. A real gap, characterised
   exactly rather than guessed at.

   This is the same mechanism as F+'s exponent substitution: A BRANCH
   UPSTREAM MAKES A DOWNSTREAM LINE UNREACHABLE FOR THE INPUTS IN PLAY.
   Until now that rule had only caught claims about what a LISTING row
   discriminates; here it caught an INJECTION DESIGN, which is worse,
   because a badly aimed injection that happens to fail looks like
   confirmation.

   A SECOND PROCESS NOTE: the first attempt at the third injection
   never ran, because its `assert s.count(old)==1` found the pattern
   twice in StretchFP.bsv (fpMul at line 656 and again at 695). The
   assert did its job -- an ambiguous edit would have patched the wrong
   function or both, and produced a result that looked meaningful and
   was not. Keep anchoring these edits on the enclosing function.

   Next after F214: F215 and onward in the diagnostic's own order; the
   still-open model items are D*, LFT and *+ (no structural work
   needed) and then D/, which needs a divide box -- Piccolo's
   mkMBox/mkFPU idiom, plan steps 2-3. `*` is
   already implemented, so this exercises fpMul -- including the Fig.32
   path it has always had and which F213 has only now given a second
   caller. FK60 IS SETTLED, AND MY FIRST GUESS AT IT WAS WRONG.
   3f0f5db's message says the value is 1000200000000000000000, inferred
   from "-1024 needs EF 1 with ES 1, so a 2 in the fifth octal digit".
   It is 1000300000000000000000. The '2' reading gives a ZERO fraction,
   and A2's own title is "NON ZERO MULTIPLICAND FRACT."; the '3' gives
   fraction 800000000000. Three independent constraints pick it and
   none picks the other: the exponent -1024, the non-zero fraction, and
   the product itself -- FK59.frac x FK60.frac keeping the top 48 bits
   is 14e5dc14e5dc, which is exactly FK15's fraction, the constant A2
   compares against. My earlier note also mis-indexed the octal digits
   (FK59 reads +1024 only when digit 4 is counted correctly), which is
   what produced the false "+1024 vs -1024" conflict in the first
   place. Arithmetic settled it, as with FPK23; inference did not. Then D*, LFT and *+,
   then D/ -- which is the one that needs a
   multi-cycle unit, because an unrolled combinational 48-place divide
   is a different proposition from the 48x48 multiplies already in
   fpMul. (This paragraph previously called that "section 1c step 5c's
   E-box refactor" and "the gating item for the rest of double
   precision". Both were wrong, corrected 2026-09-07: step 5c is
   routing STORAGE through request/response methods so mkEBox can be
   synthesized, which the 1c-audit has since withdrawn as unjustified
   and unwanted; what D/ needs is a divide BOX -- Piccolo's
   mkMBox/mkFPU idiom, plan steps 2-3 -- which is a separate and much
   smaller piece of work. And it gates D/ only, not D*, LFT or *+.)

   F214-X DONE (XA 3, XB 2), suite 178, AND IT ADDED AN INSTRUCTION.
   D* (MULTIPLY DOUBLE, opcode 1011010) had been in the decoder's valid
   list since the tables were transcribed but never in the executor's
   `known`, so this is the first new FP instruction since F+. Reference
   Manual p.97 defines it in one sentence -- "the operation is the same
   as MULTIPLY, except that the 96-bit product fraction is placed in
   accumulator bits 12-107" -- and fpMulDouble is fpMul line for line
   with fpNormalize96 swapped for fpNormalize96Wide and the product
   kept whole instead of p[95:48].

   WHAT MAKES THE BLOCK WORTH HAVING is that it is shaped to see
   exactly that difference. Every F214XA sub-test checks the result in
   THREE pieces -- the exponent at offset 116, the high fraction at 68
   (IBM 12-59) and the LOW fraction at 20 (IBM 60-107) -- where F214A,
   MULTIPLY's arithmetic block, checked only the first two and could
   not have checked the third, since F214C proves MULTIPLY leaves IBM
   64-127 alone. XA2 is the discriminating row: FPK52 x FPK53 has a
   ZERO high half and puts the whole answer, 539770539772, in the low
   one. F214XB is D*'s F214C, drawing the line at the other end: p.97
   says D* writes IBM 12-107, and XB1/XB2 demand IBM 108-127 survive
   from both polarities.

   All three XA results and both XB set-ups were computed from the pool
   constants before the model ran, and both programs passed first try.

   THREE INJECTIONS, ALL THREE PREDICTED CORRECTLY (and the first
   of them turned out to prove a fourth thing -- see the gaps below):
     D* leaves IBM 60-127 alone     predicted XA2 low   halted 020131.00
       (i.e. behaves like *)        predicted XB PASSES  XB PASSED
     D* zeroes IBM 108-127          predicted XB2 R      halted 020161.00
                                    predicted XA PASSES  XA PASSED
     D* zeroes the sign-byte flags  predicted XB2 SB5-7  halted 020165.00
                                    predicted XA PASSES  XA PASSED

   Each halt is the instruction after the BRGZ following the check I
   named, which is where SIC leaves it. The two PASSES matter as much
   as the three halts: they are what says the XA and XB checks are
   measuring different things rather than both tripping on any fault.

   THE SIGN-BYTE CHECKS SKIP BIT 4 ON PURPOSE and that is why the third
   injection has somewhere to land. XB tests SB 0-3 and SB 5-7, never
   bit 4, because bit 4 is the result sign and D* is entitled to write
   it -- which leaves 5-7, the flag bits, covered. So XB2 pins
   something no arithmetic block does: D* carries the ACCUMULATOR's
   flags through unchanged.

   FOUR GAPS RECORDED RATHER THAN GUESSED AT. All five D* instructions
   in F214-X are %U, so nothing here exercises D* NORMALIZED -- the
   same gap F214A had before its A5. fpMulDouble's
   order-of-magnitude-zero branch is unreachable from this block:
   XA1's product IS zero, but its operands are both flagged so the
   Fig.32 arm returns before reaching it, and every other product here
   is non-zero. That is the F214D ZM mechanism exactly -- A BRANCH
   UPSTREAM MAKES A DOWNSTREAM LINE UNREACHABLE FOR THE INPUTS IN PLAY
   -- caught this time before writing the code rather than after
   mis-aiming an injection at it. And D*'s sign modifiers are untested
   here: F214B covered MULTIPLY's modifier matrix, but F214-X has no
   equivalent, XB being unchanged-regs. That is code-identity risk
   rather than untested-logic risk (fpMulDouble's sign is fpMul's
   `a.sign ^ b.sign` and the arm's operand path is `*`'s), but it is
   not covered and should not read as though it were.

   THE FOURTH GAP IS THE ONE I ASSERTED MOST CONFIDENTLY, and my own
   injection is what disproves the assertion. The D* arm passes the
   48-bit accumulator fraction as the multiplier, on the reading that
   p.97 changes only where the product goes. NOTHING IN F214-X CHECKS
   THAT, and structurally nothing can. INJ1 never wrote the right word,
   yet XA1's low-half check against zero still PASSED -- which means
   the accumulator's IBM 60-107 is already zero when every XA
   sub-test's D* runs, and with a zero low half a 96-bit multiplier and
   a 48-bit one give the identical product. XB's low half is NOT zero
   (XB2 fills it with ones) but XB inspects only IBM 108-127 and the
   sign byte, never the product. So the block is blind to it from both
   sides. The comment in StretchExecute.bsv now says so instead of
   stating it as fact; it wants a later block that loads the low half
   with DL and then multiplies.

   A NOTE FOR WHOEVER REVISITS fpMakeExp: the zero-product exponent
   override now exists in TWO places, fpMul and fpMulDouble, both
   writing `em = (mag > 1023) ? 0 : truncate(pack(mag))`. That sits
   against fpMakeExp's own comment -- the one jb_af1c F211A10 forced --
   which says an out-of-range exponent keeps the LOW TEN BITS rather
   than zero. Whether the zero-product path should follow that rule is
   a pre-existing fpMul question that D* inherited rather than
   introduced, but there are two sites now, so an answer that fixes
   only one is not an answer.

   ARITHMETIC BEAT THE SCAN AGAIN, on an ADDRESS this time rather than
   a constant. The scan prints F214XB2's first check at 020157.40. It
   cannot be: the D* above it is at 020156.40 and XB1 shows D* is a
   half word (its own D* at 020145.00 is followed by a connective at
   020145.40). Reading the row as 020157.00 puts all eleven rows below
   it on their printed addresses through B,SSW at 020166.40; reading it
   as .40 puts none of them there. Eleven independent constraints
   against one smudged digit.

   AND THE ASSEMBLER CONFIRMED THE OPCODE WITHOUT BEING TOLD. D* was
   already in FP_CODES from the opcode-table transcription, so
   "D*(U),FPK53" assembled to 22072.45 A0 -- the listing's printed word
   -- with no work on the assembler at all. Two independent
   transcriptions, the opcode table and this listing page, agreeing.

   Next: F215 "LOAD FACTOR TEST" (p.144, 020167.00-020231.00), which
   drives LFT -- the same situation, decoded but not in `known`. F215A
   is three arithmetic checks against the Factor register (word 14) and
   F215B four sign/modifier combinations. After that the still-open
   model items are *+ (no structural work needed) and D/, which needs a
   divide box -- Piccolo's mkMBox/mkFPU idiom, plan steps 2-3.

   F215 DONE (A 3, B 4), suite 182, AND IT ADDED LFT. Same situation as
   D* a page earlier: opcode 1001010 was in the decoder's valid list
   and in the assembler's FP_CODES from the opcode-table transcription,
   never in the executor's `known`. Reference Manual p.98 makes LOAD
   FACTOR a LOAD with word 14 as the destination and no sign byte --
   operand to FT bits 0-59, sign-modified sign to FT bit 60, FT bits
   61-63 set to zero, accumulator untouched -- so the arm is the L arm
   with `st.writeWord(addrFactor, fpToWord(v))` in place of the two
   accumulator writes.

   THREE READINGS CHECKED RATHER THAN COPIED FROM L, because p.98's
   wording differs from LOAD's in three places and only one of the
   three turned out to be a real difference:
     "FT bits 61-63 are set to zero" -- v.flags = 0, and fpMakeExp
       passes flags through unaltered so the zero survives the
       normalized path. Real difference from LWF, which keeps them.
     p.98's indicator list has XPU where LOAD's has only XPFP/XPH/XPL
       -- but fpRangeBits already derives XPU from `generated && es ==
       1`, so the call is LOAD's unchanged. The difference is in which
       inputs can reach it (LOAD cannot drive an exponent down,
       LFT's normalization can), not in the function. Not a code
       difference; commented so it is not re-litigated.
     "If a shift of 48 or more is required, normalization is suppressed
       and the order of magnitude zero is stored in bits 0-59" -- a
       48-bit fraction needs a shift of 48 or more exactly when it is
       ZERO, so LOAD's `frac != 0` guard IS that rule rather than an
       optimization. Also commented, since it reads like a missing case
       otherwise.

   HOW THE BLOCK READS A REGISTER IT CANNOT LOAD THE ACCUMULATOR WITH.
   FT is word 14, so a connective addresses it as storage. Each A
   sub-test fills the accumulator's RIGHT word with the value it
   expects and XORs FT against it -- CT0110(BU,60), $FT, 4, where
   offset 4 is IBM 64-123, the right word's own bits 0-59 -- then
   checks the sign separately with BZB/BB on $FT+.60, since bit 60 sits
   outside that field.

   A3 IS A STORE-CLOSE-TO-FETCH ACROSS INSTRUCTION CLASSES: a CM1111
   writes ones into word 14 and the very next instruction reads word 14
   as its FP storage operand. Written down as a prediction beforehand,
   since Connective is not in storeTarget; it passed, E-box levels
   being in program order. No storeTarget entry was added -- code
   nothing drives is untested code.

   THREE INJECTIONS, ALL THREE SUB-TEST PREDICTIONS RIGHT:
     LFT writes the accumulator,     predicted A2 halted A2  020203.00
       not FT                        predicted B1 halted B1  020220.00
     LFT ignores the sign modifiers  predicted B2 halted B2  020222.40
                                     predicted A PASSES  A PASSED
     LFT keeps the operand flags     predicted BOTH PASS  BOTH PASSED
       in FT 61-63

   THE THIRD ONE IS THE POINT, though not the point I first drew from
   it. It measures rather than asserts: FPK1's flags are 7, so the
   fault genuinely puts 111 where p.98 says 000, and no row in F215A or
   F215B notices. A gap MEASURED beats a gap reasoned about, and this
   was the first injection here aimed at confirming a gap rather than
   coverage -- the cheaper direction, since a wrong gap claim shows up
   as a halt.

   AND THE CLAIM I ATTACHED TO IT WAS WRONG. I wrote in both program
   headers and here that "the whole of F215" leaves FT 61-63 and the
   normalized path uncovered. F215 has four more sub-blocks, on the two
   pages after the one I had read, and TWO OF THEM ARE EXACTLY THOSE
   CHECKS: F215C's single row is "WERE BITS 61-63 OF $FT SET TO ZERO",
   and all three of F215F's sub-tests are LFT(N). The injection was
   sound; the scope I put around it was not. THE MEASUREMENT WAS OVER
   A AND B AND I REPORTED IT OVER F215 -- an injection can only speak
   for the blocks it was run against, and the fix is to run it against
   the rest rather than to reason about them. Corrected in both headers
   and re-measured below.

   A1 IS BLIND TO AN LFT THAT DOES NOTHING, which is why the first
   injection halts at A2 and not A1: A1's expected FT is zero and FT
   starts zero. Exactly F214C1's shape -- a test whose set-up value
   equals the faulty output cannot see the fault.

   ONE PREDICTION ARITHMETIC SLIP, recorded because it is the kind that
   looks like a wrong prediction and is not. I named B1 correctly for
   the first injection but wrote its SEN as 020217.40, the address of
   the B,SERS itself. SIC stores the address AFTER the branch that
   follows it, so it is 020220.00. The A-side prediction used the rule
   correctly in the same file; only the B-side did not.

   F215 COMPLETE (A 3, B 4, C 1, D 1, E 3, F 3), suite 190. C "TEST
   CHANGED REGS", D "TEST UNCHANGED REGS", E "TEST ARITH RESULT
   INDICATORS" and F "TEST NORM MOD" all passed first run with no model
   change -- the LFT arm as written for A and B was already right for
   them, including the normalized path F is the first thing to
   exercise. Every printed word reproduces, and each block's assembled
   PASS lands on the listing's own exit address.

   D CHECKS THE WHOLE EIGHT-BIT SIGN BYTE, bit 4 included, where
   F214XB had to skip bit 4 because D* writes the result sign there.
   LFT writes no accumulator sign at all, so p.98's "the accumulator
   does not participate in the operation and remains unchanged" is
   checked with nothing exempted.

   F3 IS THE STRONGEST SINGLE ROW IN F215: an exact 64-bit equality
   after LFT(N),FPK10. FPK10 is +5 with fraction 055555555555; five
   places of normalization gives aaaaaaaaaaa0 at exponent +0, which is
   FPK9 bit for bit. The shift amount, the exponent adjustment, the
   vacated low-order zeros and the zeroed FT 61-63 all have to be
   right together. F1 and F2 are the suppression rule and neither is
   vacuous -- FK21's fraction has five leading zeros and FK30's three,
   so both would shift if the range test were missing.

   TWO INJECTIONS RE-MEASURING THE GAP OVER ALL SIX BLOCKS, both
   predicted correctly:
     LFT copies the operand's flags   predicted ALL SIX PASS   ALL PASSED
       into FT 61-63
     LFT writes ONES into FT 61-63    predicted C and F halt
                                        C halted 020236.00
                                        F halted 020276.00 (F1)
                                        A, B, D, E passed

   SO THE GAP IS REAL BUT MUCH NARROWER THAN I SAID. F215C and F215F
   both catch an LFT that fails to write those bits; what NOTHING in
   F215 catches is an LFT that writes them FROM THE OPERAND, because
   every operand paired with a check that reaches bit 61 has zero flags
   of its own -- FPK2 in C, FK21/FK30/FPK10 in F. The one operand with
   flags 7 is FPK1, and the four blocks that use it never look above
   bit 60. That is a one-sentence gap instead of the two-feature gap I
   first recorded, and it took an injection over all six blocks to say
   it precisely.

   F215F ALSO COVERS FT 61-63 AS A SIDE EFFECT, which is why the second
   injection halts twice. Its checks are full 64-bit equalities, so
   they pin every field at once; C's three-bit check is redundant with
   them against this particular fault. Predicted before running, on the
   grounds that F's connective has no byte-size restriction -- if F had
   not halted, my reading of its field width would have been wrong.

   Next: *+ (MULTIPLY AND ADD, p.98) -- and unlike D* and LFT this one
   is NOT free, because it is the only operation that READS FT as an
   operand: "The operand in the FT register, designated as the
   multiplicand, is multiplied by the operand specified by the
   effective address, designated as the multiplier. The product is
   added to the contents of the accumulator, bits 0-107." So it is
   fpMulDouble followed by fpAddDouble, and p.98 says the intermediate
   product fraction "remains unnormalized throughout the addition".
   Then D/, which needs a divide box -- Piccolo's mkMBox/mkFPU idiom,
   plan steps 2-3.

   *+ (MULTIPLY AND ADD) IMPLEMENTED, F216A DONE (6 sub-tests), suite
   192. It really is fpMulDouble feeding fpAddDouble, and the two
   existing functions covered it with no change to either -- the arm is
   the composition plus the indicator wiring. It needed one new storage
   method, a combinational readFactor() alongside readAccLeft/Right,
   because *+ is the only operation that READS word 14.

   THE ONE PLACE *+ DIFFERS FROM MULTIPLY IS AN ARGUMENT ORDER. p.99:
   "When both operands are in the XFP range or both in the XFN range,
   the product exponent is the exponent of the operand specified by the
   EFFECTIVE ADDRESS" -- where Fig.32, and so fpMul and D*, give it to
   the accumulator-side operand. fpExpRangeWinner resolves a same-range
   pair to its FIRST argument, and nothing else in fpMulDouble is
   asymmetric (the sign is an xor, the fraction a product, the
   unflagged exponent a sum), so fpMulDouble(opnd, ftv) IS the rule.
   Worth noting it is not a tie-break: p.99 gives the effective address
   the exponent whatever the two magnitudes are.

   p.99's GENERATED/PROPAGATED RULE NEEDED NO CODE, which is worth
   recording because it looks like it should. Its three clauses map
   onto the composition exactly: "generated if all operands are
   initially in the N range" is fpAddDouble's unflagged path; the
   second clause -- an XFN product with a propagated flag against an N
   accumulator, the sum reaching EF 1 / ES 1 "owing to final
   normalization" -- is its FLAGGED path, where an unflagged survivor
   still normalizes and fpMakeExp reports the underflow, and
   fpRangeBits' propagated arm requires es == 0 so an es == 1 result
   falls through to the generated one; "all other cases lead to a
   propagated EF of 1" is r.propagated = (res.ef == 1). Checked against
   the code before writing the arm rather than assumed.

   A6 IS THE ONLY SUB-TEST THAT DOES ARITHMETIC. A1-A3 are range-table
   cases where the accumulator survives and A4-A5 ones where the
   product wins whole; only A6 has every operand unflagged, and its
   product exponent equals the accumulator's so nothing even shifts:
     eb1a23eb1a23 7fffffffffff   (accumulator, DL + a C0011 of FPK27)
   + 14e5dc14e5dc 800000000000   (product, FPK52 x FPK80)
   = ffffffffffff ffffffffffff   no carry out
   and both halves are checked against FPK32. So F216A pins the range
   tables and the 96-bit product placement; the preparatory shift, the
   >48 PSH threshold and the >95 not-added threshold are all untouched
   here, as is every indicator.

   THREE INJECTIONS, TWO PREDICTED AND ONE WRONG IN A WAY WORTH
   KEEPING:
     Fig.32 tie direction        predicted ALL PASS   ALL PASSED
       (accumulator wins)
     multiplicand from the acc   predicted A4 halt    halted A2 020325.00
       instead of FT
     accumulator low half zero   predicted A1 halt    halted A1 020320.40

   THE FIRST IS THE MEASUREMENT. A1 is the only sub-test whose two
   multiply operands share a flagged range, so it is the only candidate
   for the memory-wins rule -- and it cannot discriminate it either,
   because the addition discards the product whichever exponent it
   carries: FK68's +2047 beats both FK67's +1791 and FK59's +1024. So
   the one rule that makes *+ different from MULTIPLY is UNTESTED by
   F216A, measured rather than argued. Whether F216B reaches it is the
   next thing to find out.

   WHY THE SECOND PREDICTION WAS WRONG, and it is a new instance of an
   old rule rather than a new rule. I predicted A4 on the grounds that
   "A1-A3's products are discarded, so a wrong multiplicand cannot
   show" -- which is true OF THE CORRECT MODEL. Under the fault the
   multiplicand becomes the ACCUMULATOR, and in A2 that swaps FK61
   (XFN) for FK18 (N), so both multiply operands are now unflagged, the
   product is no longer in a flagged range, and the addition stops
   discarding it. The fault moved an operand between range classes and
   thereby changed which branch the sub-test takes.

   So: A BRANCH UPSTREAM MAKES A DOWNSTREAM LINE UNREACHABLE FOR THE
   INPUTS IN PLAY (F214D) has a converse -- AN INJECTION CAN CHANGE
   WHICH BRANCH IS TAKEN, so a prediction must re-run the range logic
   UNDER THE FAULT, not under the correct model. Both halves of this
   are about the same mistake: reasoning about control flow from the
   wrong version of the program.

   F216B DONE (16 sub-tests), suite 194. Passed first
   run with no model change. It is the full 2x2x2x2 of memory sign
   (FPK80 / FPK86, identical but for bit 60), accumulator sign (DL /
   DLN) and *+'s own N and A modifiers; fifteen rows check the sign
   byte's bit 4 and B7 also checks LOST CARRY.

   AND IT TURNS OUT TO HAVE NO DISCRIMINATING POWER OVER *+'s SIGN
   MODIFIERS AT ALL. That took five injections to establish and two of
   my predictions were wrong, so the reasoning is worth setting down.

   FIRST, THE FIFTEEN SIGN CHECKS ARE BLIND BY CONSTRUCTION. The
   accumulator is FPK62 (+4, fraction all ones) or FPK60 (+3), the
   product is FPK52 x FPK80 -- so the accumulator's magnitude dominates
   the product in every row. Same signs: the sum keeps the common sign.
   Opposite signs: the larger magnitude wins, which is the accumulator
   again. So the result sign IS the accumulator sign in all sixteen
   rows whatever the product's sign is. Computed from the constants
   first, then measured: forcing the product's sign to the
   accumulator's leaves every row green.

   SECOND, B7's CARRY CHECK IS LIVE BUT CANNOT SEE THE MODIFIERS
   EITHER, and this is the part I got wrong. Whether the addition ADDS
   or SUBTRACTS does depend on the product's sign, and B7 is
   DLN FPK62 with *+N FPK80 -- both negative, so they add, carry out of
   96 bits, and set LC. The listing knows: B7 alone carries the comment
   "PRODUCES LOST CARRY" and the extra BZLC. I predicted that ignoring
   the modifiers would halt there. It did not.

   WHY: LC IS CLASS P -- set by an operation, never cleared by one,
   "off only by interruption or branch-on-indicator". In the correct
   model B1-B6 are all carry-free and B7 is THE FIRST ROW TO CARRY;
   the block is built that way. Under the fault, B3 and B4 acquire
   carries they do not have correctly, LC is already on when B7's BZLC
   runs, and the check cannot tell that B7 itself failed to carry.
   THE FAULT MASKED ITSELF THROUGH A DIFFERENT SUB-TEST.

   Two more injections separated "B7 is dead" from "the fault masked
   itself", and both halted at B7 with SEN 020420.40:
     LC never set at all              B7 halts -> the check IS live
     modifiers ignored AND LC cleared  B7 halts -> stickiness was the
       by every *+                       masking mechanism

   FIVE INJECTIONS OVER F216A AND F216B:
     modifiers ignored             predicted B7 halt   BOTH PASSED (masked)
     Fig.32 tie direction          predicted BOTH PASS BOTH PASSED
     product sign := acc sign      predicted BOTH PASS BOTH PASSED
     LC never set                  predicted B7 halt   halted 020420.40
     modifiers ignored + LC clear  predicted B7 halt   halted 020420.40

   THE NEW RULE, and it is a third member of a family. F214D gave "a
   branch upstream can make a downstream line unreachable"; F216A gave
   its converse, "an injection can change which branch is taken". This
   is the third: A FAULT CAN TRIP THE VERY STICKY STATE A LATER CHECK
   RELIES ON BEING CLEAN, so an injection can be masked by its own
   effect on an EARLIER sub-test. All three are the same underlying
   error -- reasoning about the faulty program using the correct
   program's control flow or state.

   Practically: when a check reads a PERMANENT indicator, the
   injection has to be paired with a run that clears it, or the result
   is uninterpretable. That is what the fifth injection is for, and it
   should be the standard companion to any indicator-based prediction
   from here on.

   EVERY F216B OPERAND IS UNFLAGGED, so p.99's "both operands in the
   same flagged range -> the effective address's exponent" is not
   reached here either. Measured, not assumed: injecting Fig.32's tie
   direction leaves both F216A and F216B green. That rule -- the ONE
   thing that makes *+ different from MULTIPLY -- is untested by the
   whole of F216.

   A SPELLING COLLISION WORTH RECORDING. The listing writes *+'s
   modifier forms as "*A", "*N", "*NA". Those exact mnemonics already
   mean MULTIPLY with the same modifiers in F214B, where "*N" prints
   .51 (opcode 0011010) against F216B's .53 (0111010). The source
   language is genuinely ambiguous and only the surrounding block
   resolves it. The transcription writes "*+A" / "*+N" / "*+NA", which
   strip_fp_sign already handles (the remainder "*+" is in FP_CODES)
   and which assemble to the listing's printed words exactly, so no
   assembler change was needed and F214B's spelling is untouched.

   "F216 COMPLETE" IN e067fb4's COMMIT MESSAGE IS WRONG, AND IT IS THE
   SECOND TIME. F216 has C and D sub-blocks on pp.151-153: F216C "TEST
   OF UNCHANGED REGISTERS" and F216D "INDICATOR TESTS". I declared
   completion after transcribing the pages I had read, exactly as with
   F215's "the whole of F215" claim two entries above. The commit is
   pushed and its message cannot be corrected in place; this is the
   correction.

   THE STANDING RULE FROM NOW ON: READ THE NEXT PAGE BEFORE SAYING A
   ROUTINE IS COMPLETE. Every jb_af1c routine so far has had more
   sub-blocks than the first page showed -- F214 had X, F214X had B,
   F215 had C/D/E/F, F216 has C/D. The cost of one more page read is
   nothing against the cost of a wrong claim in a pushed message, and
   twice now the extra sub-blocks have been exactly the ones that close
   the gaps the earlier ones left open.

   F216C DONE (2 sub-tests), suite 196. *+'s version of F214XB: p.98's
   "accumulator bits 108-127 remain unchanged" checked from both
   polarities, with the sign byte's bit 4 skipped because the sum's
   sign belongs there. C2 is load-bearing -- its DL zeroes IBM 60-107
   while leaving 108-127 as ones, so *+ genuinely writes across 60-107
   and the twenty bits above have to survive it. SB 5-7 are the flag
   bits, so C2 also pins that *+ carries the accumulator's flags
   through, which is what the arm's sbWith(accS, sign, sbFlags(accS))
   does. Passed first run.

   F216D IS THE INDICATOR BLOCK AND IT CLOSES F216A's LARGEST GAP.
   F216A checks no indicator at all and has no exponent difference
   anywhere; F216D1 is titled "ADD SHIFT GREATER THAN 48" and asks
   BZPSH, and D2-D6 walk the exponent range indicators one at a time
   (XPFP, XPO, XPH, XPL, XPU), each clearing $IND first and then
   demanding the right one on AND the other four off. So the PSH
   threshold and the whole XPFP/XPO/XPH/XPL/XPU ladder -- recorded as
   untouched when F216A landed -- are covered two pages later. That is
   the third time in three routines.

   F216D DONE (7 sub-tests), F216 COMPLETE (A 6, B 16, C 2, D 7), suite
   198 -- and this time "complete" was CHECKED rather than assumed:
   p.154 begins F217 "DIVIDE TEST ROUTINE", so D really is the last
   sub-block. That is the new rule working on its first outing.

   F216D passed first run, which means *+'s indicator wiring -- written
   blind from p.99 and the composition, and covered by nothing in
   F216A/B/C -- was right. D1 is the >48 preparatory shift (FK4 at +198
   against a product at +4, a difference of 194, over both the 48 that
   sets PSH and the 95 past which the smaller operand is not added at
   all). D2-D7 walk XPFP/XPO/XPH/XPL/XPU one at a time, and each
   sub-test asks about ALL FIVE: the four negative questions are what
   stop a model that sets the whole ladder from passing five positive
   ones.

   D1 OPENS WITH A BPSHZ, AND NOW I KNOW WHY. It clears PSH before the
   test, because PSH is class P like LC -- set by an operation, never
   cleared by one. F216B's lesson from the other side: the diagnostic's
   own authors guard against exactly the contamination that masked my
   modifiers injection. Where a block does NOT clear a permanent
   indicator (F216B never clears LC), that is the block relying on
   ordering instead, and it is where an injection can mask itself.

   TWO ROWS ARE NORMALIZED AND THE SOURCE COLUMN HIDES IT. D3 and D6
   read as "*+%N=" and every neighbouring block uses %N for a SIGN
   modifier, but their printed code is .03 against the .43 of every
   other *+ in F216 -- bit 18 clear, the NORMALIZATION modifier. Taken
   as sign modifiers they give +1023 and -1023; taken as normalized
   they give +1024 (the 96-bit sum carries out, shift right one,
   generated -> XPO) and -1025 (two places of left shift, generated ->
   XPU), which is exactly what the listing's own "RESULT EXP" comments
   say. The printed word settled it against my first reading of the
   source column -- the same rule that settled FPK23, FK60 and F216A's
   "+1026", now applied to a MODIFIER rather than a constant or an
   address.

   D5 IS THE FIRST BOTH-OPERANDS-IN-ONE-FLAGGED-RANGE MULTIPLY IN F216
   (FK61 and FK60 are both XFN), so p.99's effective-address rule is
   finally REACHED -- but both operands carry exponent -1024, so it
   still cannot be told from Figure 32's. The rule that makes *+
   different from MULTIPLY is reached exactly once in the whole routine
   and discriminated nowhere.

   / (DIVIDE) IMPLEMENTED, F217A DONE (8 sub-tests), suite 200.

   THE "DIVIDE BOX / PICCOLO mkMBox IDIOM, PLAN STEPS 2-3" NOTE THAT
   HAS BEEN IN THIS DOC FOR MONTHS IS WITHDRAWN. It predates the
   evidence. fpMul already does a combinational 48x48 multiply and
   fpMulDouble a 96-bit one; a 96-step unrolled compare-subtract is the
   same class of thing and keeps the E-box's shape. A multi-cycle
   divider is a structural change nothing in the diagnostic forces.
   This is the second such withdrawal, after "section 1c step 5c's
   E-box refactor" -- both were plans made before the work that would
   have justified them.

   THE DIAGNOSTIC CAUGHT A REAL BUG ON THE FIRST RUN, which is the
   first time that has happened with a freshly written function rather
   than an old one. I wrote fpDivFrac as 49 compare-subtract steps,
   reasoning that the quotient needs 49 bits. Wrong: the quotient needs
   49 bits but the DIVIDEND has 96, and stopping early computes
   floor(dvd[95:47] / dvs) rather than floor(dvd / dvs). F217A1 divides
   a value by itself and wants 2^48; the short loop returned 2. It
   halted at 020635.40 -- A1's own row -- on the first execution.

   AND A DEAD FUNCTION HAD BEEN WRONG THE WHOLE TIME. StretchFP.bsv
   already contained an FpResult fpDiv, never in the executor's `known`
   list and so never run. Its flagged table tested the DIVIDEND's range
   first, so an XFN dividend over an XFP divisor kept the dividend's
   exponent where p.94 gives it the divisor's with the sign reversed --
   which is exactly F217A3 (FK86 -1791 over FK59 +1024, answer FK60's
   -1024). It would have passed A1, A4, A5, A6 and A7. Removed and
   replaced. Dead code does not get checked, and this one had been
   sitting there looking finished.

   F217A CANNOT SEE THE DIVISION AT ALL, and that is measured rather
   than argued. Every one of the seven quotients is exactly
   800000000000: after pre-normalization the dividend either EQUALS the
   divisor (A1, A3, A4, A6) or is exactly half of it (A2, A5, A7).
   Replacing the whole of fpDivFrac with a two-way constant selector --
   "1.0 if the dividend is not smaller, else 0.5", no division
   whatsoever -- leaves all eight sub-tests green. So what A1 pins is
   that the equal case gives 2^48, not that 48 quotient bits are
   developed; the 96-step loop is unexercised by this block. Nothing in
   F217A reads LZC or PF either -- but F217D does, so that gap closes
   one page on; see below.

   A8 IS THE ZERO DIVISOR and the arm writes NOTHING for it -- not the
   same value back. p.93: "the accumulator and the sign byte register
   remain unchanged. The data flag and MOP indicators will be set but
   the arithmetic result and exponent range indicators are not
   changed." A8 checks the dividend's exponent and fraction survive; it
   cannot check the sign byte, since FPK52 and the divisor are both
   positive and a wrongly written sign would still read zero.

   F217B AND F217C DONE, both first run, suite 204. B is four sign rows
   checking sign byte bit 4; the pool supplies sign-pairs for it
   (FPK52/FPK55 and FPK64/FPK69 are each the same number but for bit
   3). B4's A modifier is invisible -- FPK55's sign is already 1 -- so
   B3 and B4 expect the same answer, the recurring blind spot. C fills
   L, R and the sign byte with ones, divides by FPK1 (a real division,
   fraction ffffffffffff), and demands R and the sign byte's other
   seven bits survive.

   THE SIGN-PAIR POOL CAUGHT ME OUT AND F217A COULD NOT. I transcribed
   FPK64 as 0001051627340516273450, which is FPK69 -- the two sit next
   to each other in the pool and differ in EXACTLY ONE BIT, bit 3, the
   sign. Every F217A check is a 60-bit field ending at IBM 59, so the
   sign is outside all of them and the block passed with the wrong
   constant, verifier included, because the same wrong value was in
   both. F217B's rows are all sign tests and would have caught it; I
   found it reading B's constants instead. The lesson is narrow and
   worth keeping: A CONSTANT VERIFIED ONLY BY A BLOCK THAT CANNOT SEE
   ONE OF ITS FIELDS IS VERIFIED ONLY IN THE FIELDS THAT BLOCK READS.
   The listing-oracle check does not help here, because it compares the
   assembled constant against what I typed into the verifier.

   F217 IS NOT FINISHED: p.156 has F217D "TESTS OF INDICATORS", D1-D6+,
   and it drives exactly what F217A left untouched -- D1 checks ZD and
   the data flags after a zero divisor, D2 the arithmetic result
   indicators, and D3/D4/D5 read the LEFT ZEROS COUNTER directly
   ("CT0110%BU,7=,7.17 -TEST LZC++2") and branch on PF. That is four
   routines running where the sub-blocks past the first page are the
   ones that close the first page's gaps.

   F217D DONE (6 sub-tests), F217 COMPLETE (A 8, B 4, C 1, D 6), suite
   206 -- and complete was CHECKED: p.158 begins F217-W "DIVIDE DOUBLE
   TEST", so D is the last sub-block. Passed first run, which means the
   ZD path, the data flags, LZC and PF were all right as written, none
   of them exercised by anything before.

   D1 AND D2 ARE THE TWO HALVES OF ONE SENTENCE in p.93: "the
   accumulator and the sign byte register remain unchanged. The data
   flag and MOP indicators will be set but the arithmetic result and
   exponent range indicators are not changed." D1 divides by FPK66 --
   a zero fraction whose FLAG BITS ARE ALL THREE SET -- and demands ZD,
   TF, UF and VF all come on. D2 turns RGZ on with an L, divides by the
   zero-fraction FPK29, and demands RGZ SURVIVES with RLZ, RZ and RN
   still off. A suppressed division that touched the result indicators
   would fail D2 while passing everything else.

   D3-D6 ARE THE FIRST READS OF THE LEFT ZEROS COUNTER ANYWHERE IN THE
   TRANSCRIBED DIAGNOSTIC. The check is a connective on word 7 bits
   17-23 against the accumulator's IBM 121-127, loaded beforehand with
   FK91 (2) or FPK0 (0) through an L(BU,64) -- so LZC is read as
   ordinary storage, which is exactly what p.94 means by "the contents
   of LZC remain available for program use". D3 wants 2 (divisor shift
   2, dividend shift 1, plus 1 for the quotient overflow), D4 wants 0
   from the same pair reversed, D5 wants 2 again from FK83/FK59 --
   the same FRACTIONS as D3 with flagged exponents, which is what shows
   the counter comes from the fraction work and not the exponent path
   -- and D6 wants 0 with both operands XFN.

   EACH LZC ROW OPENS WITH A BPFZ, for the same reason F216D1 opens
   with a BPSHZ: PF is class P, set by an operation and never cleared
   by one. That is now the third permanent indicator where the
   diagnostic's own authors clear before testing (PSH, LC, PF), and it
   is the pattern F216B's masked injection taught me to look for.

   D/ (DIVIDE DOUBLE) IMPLEMENTED, F217WA DONE (7 sub-tests), suite 208.
   Passed first run. It is the only operation that uses the REMAINDER
   REGISTER, so word 13 finally has a writer.

   THE BLOCK IS BUILT TO ISOLATE WHAT DOUBLE ADDS. Its seven dividends,
   divisors and expected quotient constants are exactly F217A1-A7's, so
   the quotient must come out unchanged and everything new is in two
   places: a FORTY-NINTH quotient bit in accumulator IBM 60 -- which is
   why p.94's field is 0-60 and not DIVIDE's 0-59 -- and the remainder.
   Each sub-test checks the 49th bit with a BZB on word 8 bit 60 and
   the remainder with a 64-bit connective on word 13.

   THE REMAINDER EXPONENT SPLITS THE WAY THE QUOTIENT'S DOES, which is
   the one rule the manual does not state outright and the listing
   does. Where either operand is flagged (WA1, WA2, WA3, WA6, WA7) it
   is the DIVIDEND's own exponent; where both are in the N range (WA4,
   WA5) it is the adjusted dividend exponent -- the quotient overflow's
   +1 included -- less 48, the remainder being what is left after 48
   quotient bits. WA4 and WA5 are what pin it: both have dividends at
   +2 and want -46 and -47. Derived from those two rows and then
   checked against the other five before writing any code.

   TWO GAPS RECORDED. All seven divisions are exact, so every 49th bit
   is zero and the block cannot say which reading of it applies -- the
   bit dropped by the quotient-overflow right shift, or the next bit
   the division would produce; the implementation does the first on an
   overflow and the second otherwise. And all seven remainder FRACTIONS
   are zero, so nothing here develops a non-trivial remainder or can
   reach p.94's "if the low-order 49th bit dropped in storing is a one,
   the lost carry indicator is turned on" -- which a restoring divide
   never reaches anyway, since its remainder is already under the
   divisor and so under 2^48.

   F217-W IS NOT FINISHED, checked on p.160: WB "TEST SIGN AND MOD
   COMBS" (4 rows), WC "TEST CHANGED REGS" (whose CT0110(BU,47) at
   offset 20 is exactly p.94's "accumulator bits 61-107 are set to
   zero"), WD "TEST UNCHANGED REGS", and WE "REMAINDER UNFLO IND
   TESTS" -- which drives the RU indicator, remainder underflow, that
   nothing in the model sets yet. WE1's comment says why it exists:
   "REMAINDER EXP. HAS GENERATED EF+1, ES+1", i.e. the remainder
   exponent underflowing past -1024, which is exactly what the
   dividend-exponent-less-48 rule can produce.

   F217-W COMPLETE (WA 7, WB 4, WC 1, WD 1, WE 2), suite 216, and
   checked: p.162 begins F217-XA "RECIPROCAL DIVIDE TESTS", so WE is
   the last sub-block.

   WA, WC AND WD ARE p.94's WRITEBACK RULE FROM ALL THREE SIDES -- what
   D/ writes (quotient in accumulator 0-60 including the 49th bit, and
   the remainder in word 13), what it ZEROES (61-107), and what it
   LEAVES (108-127 and every sign byte bit but 4). WC and WD are the
   telling pair: from the same all-ones accumulator, WC demands 61-107
   become zero and WD demands 108-127 stay ones, so between them the
   boundary sits exactly where the manual puts it.

   F217WE ADDED THE RU INDICATOR (34, remainder underflow), the last
   indicator in the floating-point set with no writer. Two rows, and
   the pair is the whole definition: WE1 divides FK98 (-1021) by FK97
   (-1022), both unflagged, so the remainder exponent is the adjusted
   dividend exponent less 48 = -1070 -- out of range by GENERATION, and
   the listing says so: "REMAINDER EXP. HAS GENERATED EF+1, ES+1". WE2
   reuses F217WA1's flagged pair, whose remainder exponent is the
   dividend's own +1028: EF of 1 but PROPAGATED and positive. RU on,
   then RU off.

   In the model that is fpMakeExp's generated flag together with
   es == 1 -- the same test fpRangeBits uses to tell XPU from XPFP, now
   applied to the remainder. MEASURED with two injections, both
   predicted:
     RU on any out-of-range remainder exponent  halted WE2  021125.40
     RU never set                               halted WE1  021123.00
   The first is the one that matters: WE2's remainder exponent IS out
   of range, just positive, so a model that only asked "is it out of
   range" passes WE1 and fails only there.

   EACH WE ROW OPENS WITH A BRUZ, the fourth class-P indicator in this
   diagnostic that the authors clear before testing (PSH, LC, PF, RU).
   WE2 is the row asking for RU OFF, so it is precisely the one a stale
   indicator would break -- the same shape as F216B's masked injection,
   guarded against here by the listing itself.

   Next: F217-XA "RECIPROCAL DIVIDE TESTS" (p.162, 8 sub-tests
   mirroring F217A with the operands interchanged), which drives R/.
   p.94: "The operand specified by the effective address, the dividend,
   is divided by the operand in the left half of the accumulator, the
   divisor... the same as the process described in DIVIDE with the
   exception of the interchange of the operands." So the arm is
   fpDiv(opnd, acc) rather than fpDiv(acc, opnd), and the sign
   modifiers still land on the addressed operand -- which for R/ is the
   DIVIDEND. After that only SRT remains.

   R/ DONE, F217-X COMPLETE (XA 8, XB 4, XC 1, XD 4), suite 224, and
   checked: p.165 begins F218 "STORE ROOT TEST", so XD is the last
   sub-block. Every one of the four passed first run.

   R/ IS ONE LINE OF DIFFERENCE and the block is built to prove it.
   F217-XA is F217A with the operands swapped between accumulator and
   storage, checking the SAME seven constants, so an arm that failed to
   interchange them fails every row -- measured: injecting fpDiv(acc,
   opnd) halts at XA1, SEN 021136.00. XD is F217D3-D6 the same way, and
   expects the same LZC values, which is right because LZC records the
   excess of divisor shift over dividend shift and that is a property
   of the PAIR, not of where each operand sits.

   XA8 IS THE ZERO DIVISOR FROM THE OTHER SIDE: for R/ the accumulator
   IS the divisor, so the suppression is triggered by the accumulator's
   fraction and the check is "CHECK THAT DIVISOR REMAINS IN ACC."

   ONE PLACE THE MODEL HAD TO CHOOSE AND F217-X CANNOT ADJUDICATE. For
   R/ the result's flag bits come from the DIVIDEND, which is the
   storage operand, so the arm writes the sign byte with sbFlags(accS)
   explicitly rather than through fpSignByte -- the accumulator's own
   flags are what should survive, as everywhere else. F217-XC checks SB
   5-7, but it fills the sign byte with ones AND uses FPK1 (flags 7) as
   the dividend, so both readings write 111 and it passes either way.
   Recorded rather than claimed.

   XB IS WHERE FPK69 FINALLY EARNS ITS KEEP: it and FPK64 are the pool
   sign-pair I conflated in F217A, and XB uses both, one row apart,
   with the sign as the only thing checked.

   Next: F218 "STORE ROOT TEST" (p.165 on), which drives SRT -- the
   last floating-point operation with no implementation. p.94: "The
   square root of the operand in the left half of the accumulator is
   placed in the storage location specified by the effective address.
   The entire accumulator and its sign byte remain unchanged." p.93 has
   the details: the exponent is divided by two, an odd exponent adds
   one and shifts the fraction right one place, and the fraction square
   root is taken to 48 bits.

   SRT (STORE ROOT) IMPLEMENTED, F218A DONE (7 sub-tests), suite 226,
   passed first run. WITH IT EVERY FLOATING-POINT OPERATION IN THE
   OPCODE TABLE IS IMPLEMENTED -- the executor's `known` list no longer
   has a "not yet" arm.

   fpSqrt48 is a restoring bit-by-bit square root, 48 steps, over the
   fraction extended with 48 low-order zeros -- p.93's own phrase.
   Same class of thing as the combinational multiply and divide, and
   the same argument against a multi-cycle unit.

   THE RULE EASIEST TO GET WRONG, and F218A5 pins it. For the N range
   an odd exponent has one ADDED and the fraction shifted right, so the
   value is unchanged and an even exponent is left to halve. But for
   XFP and XFN, "the exponent is not modified as a result of the
   shift": the fraction still halves, the exponent does not move, and
   the result exponent is the operand's. A5 is FK126 at +1791, odd,
   whose answer keeps +1791 with the fraction halved before the root.
   An implementation that added one there, or that skipped the shift,
   fails A5 and passes A6 and A7, both even.

   THE SIGN MODIFIERS DO TWO DIFFERENT JOBS in SRT, unlike every other
   operation: the ABSOLUTE one applies to the accumulator sign BEFORE
   the extraction and governs whether IR can come on, while the
   NEGATIVE one applies to the RESULT "as in the store operation", so
   the stored sign is just that modifier. Nothing in F218A uses either
   -- all seven are SRT(U) over positive operands -- so both readings
   and the IR indicator are manual-only here.

   EVERY F218A SUB-TEST IS A STORE-CLOSE-TO-FETCH: the SRT writes ROS
   and the very next instruction reads ROS as its memory operand. SRT
   therefore joins the I-box's storeTarget, the sixth FP operation
   storing to its effective address after ST, M+, M+MG, SRD and SLO.
   Unlike the storeTarget entry declined for D*, this one is driven --
   seven times over in this block.

   The check arrangement is neat enough to record: each sub-test loads
   the EXPECTED answer into the accumulator's RIGHT word and the
   operand into the LEFT, so one accumulator holds both the question
   and the answer, and the comparison is ROS against the right word.

   F218A EXTENDED TO ALL TWELVE SUB-TESTS (p.166 had A8-A12), suite
   228, still first run. A8 is the odd-exponent flagged rule again at
   -2047. A9-A11 are the normalization modifier: SRT(N) suppressed for
   XFP and XFN, applied in the N range. A12 is the imaginary root.

   A12 SHARPENS WHAT I HAD RECORDED. When only A1-A7 were transcribed I
   noted that nothing exercised SRT's two sign modifiers or IR. A12
   does exercise one of them: its radicand FK135 is NEGATIVE, and the
   comparison is a full 64-bit CT0110 covering bit 60, where FK136's
   sign is ZERO. That is p.93's "the negative sign modifier is applied
   to the result of the square root process as in the store operation.
   When this modifier is zero, the sign of the stored result is
   positive" -- the radicand's sign never reaches the stored word.

   BUT A12 STILL DOES NOT CHECK IR. Its BIRZ branches to $+.32, the
   very next half word, so both paths continue to the same place: the
   branch is there to CLEAR IR on the way out, not to test it. SRT sets
   IR and nothing in F218A reads it.

   Next: F218B "SIGN AND MODIFIER COMBINATIONS" (p.167 on), which is
   where the modifiers are actually driven -- and it needs assembler
   work first. The mnemonics are SRT / SRTA / SNRT / SNRTA, printing
   .46 / .66 / .56 / .76, so the NEGATIVE modifier is spelled by an "N"
   INSIDE the name ("Store Negative RooT") rather than as a trailing
   suffix. strip_fp_sign handles SRTA already (the remainder SRT is in
   FP_CODES) but not SNRT or SNRTA; they need the same explicit
   treatment as M-/M-A and the E+AI/E-I/E-AI family. That is the third
   mnemonic family whose modifier letters do not sit at the end.

   F218 COMPLETE (A 12, B 8, C 3, D 1), suite 232, and checked: p.169
   begins F219 "NOISY MODE TEST ROUTINE". B, C and D all passed first
   run once the assembler knew SNRT.

   (Correction to 49c6f0a's message, which said suite 228: extending
   F218A added no new sections, the program being already wired. It was
   226 there and is 232 now, with B, C and D added.)

   F218B IS EIGHT ROWS FOR ONE SENTENCE. p.93: the stored sign is the
   NEGATIVE MODIFIER and nothing else. B1-B4 root a positive
   accumulator and B5-B8 a negative one -- the LN load inverts it --
   and within each group the answer follows N alone. So the
   accumulator's own sign never reaches the stored word, which is what
   the B5-B8 half exists to show.

   F218C IS THE ONLY UNCHANGED-REGISTERS BLOCK IN THE WHOLE DIAGNOSTIC
   THAT CHECKS ALL EIGHT SIGN-BYTE BITS. p.95's "the entire accumulator
   and its sign byte remain unchanged" holds for SRT without exception,
   where F214XB, F216C and F217WD all had to skip bit 4 because their
   operations put a result sign there.

   F218D CLOSES THE LAST GAP: it is where IR is finally asked about.
   F218A12 set IR and cleared it with a BIRZ without ever testing it; D
   makes the accumulator negative with an LN, clears $IND, runs a plain
   SRT and demands both MOP and IR. SRT is also the operation that SETS
   MOP rather than clearing it.

   TWO MORE SCAN CORRECTIONS, both settled by the address chain.
   F218B5's first SIC prints as "021409.00", which is not an octal
   address at all; the chain from B5's B,$+.32 at 021372.40 puts it at
   021400.00 and every later row on its printed address. And F218D's
   source column reads LN%N=,FPK72 while its printed code is 22114,
   which is FPK73 -- transcribed from the printed code, as F214C2's
   similar disagreement was.

   Next: F219 "NOISY MODE TEST ROUTINE" (p.169 on). Every operation it
   uses is already implemented -- ADD, ADD TO MAGNITUDE, LOAD, LOAD
   WITH FLAG -- so it is a pure transcription, and it drives the NOISY
   MODE paths, which almost nothing so far has.

   F219A-D DONE (8 sub-tests), suite 234, AND IT FOUND TWO MODEL BUGS
   -- the first block in a long while to fail on its first run, and it
   failed for two independent reasons. Every operation it uses was
   already implemented; what was untested was NOISY MODE, which nothing
   before F219 ever switched on. F219 sets it once with a BB1 on
   indicator 63 and leaves it on.

   BUG ONE: fpAdd's noisy extension. p.87, verbatim: "When the noisy
   mode and normalized operation are specified, the 48-bit fraction of
   the number WITH HIGH EXPONENT is extended with 48 low-order
   one-bits. If the operands have equal exponents, the ACCUMULATOR
   operand is extended. The extension takes place before the
   intermediate sum is formed." fpAdd extended BOTH operands with
   ZEROS and let noisy mode show only in fpNormalize96's fill of
   positions vacated during normalization. Two different answers, and
   A1 is where they part: the ones carry out of the low half, so the
   listing wants aaaaaaaaaaad where the old code gives aaaaaaaaaaab.

   THE BLOCK ALSO PINS "ONE OPERAND, NOT BOTH". A3 has equal exponents
   and B2 a shift of one, which are exactly the two shapes where the
   second operand's ones would still be in range. Extending both gives
   800000000000 at +2 for A3 (against ffffffffffff at +1) and
   aaaaaaaaaaaf for B2 (against aaaaaaaaaaab).

   BUG TWO: LOAD's noisy normalization was 96-bit. The L/LWF arm
   normalized {frac, 48'b0} through fpNormalize96, so the noisy ones
   landed in a low half LOAD then discards. LOAD is a 48-bit "Replace"
   per p.86's table with no 96-bit intermediate; it wants
   fpNormalize48, which already existed for SLO. C1 catches it: FPK77's
   fraction is 000000000007, forty-five leading zeros, and the answer
   wanted is ffffffffffff where the 96-bit route gives e00000000000.
   LFT had the identical fault and is fixed with it. DL and DLWF are
   deliberately NOT changed -- for LOAD DOUBLE the vacated positions
   ARE accumulator bits 60-107, which is why that arm uses
   fpNormalize96Wide and says so.

   THREE INJECTIONS, ALL THREE PREDICTED EXACTLY:
     fpAdd extends both with zeros (the old code)  halted A1  021456.40
     fpAdd extends BOTH with ones                  halted A3  021464.40
     L and LFT back to the 96-bit normalize        halted C1  021475.00

   Neither change touches the non-noisy paths -- the extension is zero
   when noisy is off, and fpNormalize48 and fpNormalize96 agree when
   nothing is shifted in -- and the suite confirms it at 234 sections.

   C2 IS THE OTHER SIDE OF C1 and worth its own line: FPK31's fraction
   is ZERO, so normalization is not performed at all and the answer is
   FPK31 unchanged. A model that normalized a zero fraction, or filled
   ones into one, passes C1 and fails C2.

   F219E, F AND G DONE (extended into the same program, since noisy
   mode is set once in A and left on), suite 234 -- AND G FOUND A THIRD
   BUG.

   E and F carry the ADD rule into ADD TO MEMORY and p.89 states it
   there in the same words: "the fraction of the operand associated
   with the larger exponents, or the accumulator fraction if the
   exponents are equal, is extended with 48 low-order ones before the
   sum is formed". M+ goes through fpAdd, so the A-block fix covered
   it, including the equal-exponent case where for M+ the accumulator
   is the storage-side argument and the ones have to follow the
   OPERAND, not the position. Both passed first try after that fix.

   BUG THREE: STORE DID NOT NORMALIZE AT ALL. The ST arm applied the
   sign modifiers and wrote. p.90, verbatim: "When normalized operation
   is specified, the 48-bit operand fraction in the accumulator is
   normalized before being placed in storage. If the noisy mode is also
   specified, ones enter the low-order fraction bit positions as they
   are shifted left on normalization. Normalization is suppressed when
   the 48 fraction bits are zero." Plus, from the next paragraph,
   suppression on a flagged exponent and XPU when normalization
   generates an EF of 1. F219G is ST(N) of FPK77 wanting FK122 --
   the same pair C1 uses for LOAD -- and it halted at 021522.00
   exactly as predicted.

   AND IT BROKE A HAND-WRITTEN TEST, WHICH IS THE POINT. fp_exp_shift
   does SHF right one and then ST(N), and fp_exp_expected.py said the
   stored word was the UNNORMALIZED 0.25 at exponent 2. It is 0.5 at
   exponent 1 -- the same value, renormalized by the store. That
   expectation was written from the model's behaviour rather than from
   the manual, so it encoded the bug. The transcribed diagnostic and
   the manual agree against it, so the expectation was corrected. Worth
   keeping as a warning about hand-written oracles: they can only
   confirm what you already believed.

   A PROCESS SLIP TO NOT REPEAT: I started a second run_tests.sh while
   the first was still running, and they raced on bsv/simbuild -- one
   deleted the directory the other was writing into, producing a
   "Directory does not exist" failure that looked like a model error
   and was not. One suite at a time.

   Next: F219H, I and J (p.170) -- COMPARE, COMPARE MAGNITUDE and
   COMPARE FOR RANGE, each clearing $IND and re-setting noisy mode for
   itself. p.90 gives their rule and it is ADD's: "the normalization
   modifier affects the operation only during noisy mode operation.
   When noisy mode and normalized operation are specified, the operand
   having the higher exponent, or the accumulator operand if both
   operands have equal exponents, is extended with 48 low-order ones
   prior to forming the intermediate difference, as in ADD." So the
   fpAdd fix may already cover them -- which the blocks will say.

   F219H, I AND J DONE, F219A-J COMPLETE (11 sub-tests), suite 234 --
   AND THE COMPARES FOUND A FOURTH FAULT, in fpCompare, which the fpAdd
   fix did NOT cover because fpCompare never saw noisy mode at all.
   Two things were wrong, and H catches both at once:

     * fpCompare took neither `normalized` nor `noisy`. p.90: "the
       normalization modifier affects the operation only during noisy
       mode operation. When noisy mode and normalized operation are
       specified, the operand having the higher exponent, or the
       accumulator operand if both operands have equal exponents, is
       extended with 48 low-order ones prior to forming the
       intermediate difference, as in ADD."
     * IT COMPARED THE FULL 96-BIT ALIGNED MAGNITUDES. p.90 says the
       subtraction "is identical to ADD except for a sign inversion"
       and that "a zero result is considered an equality" -- and ADD's
       result is the HIGH 48 BITS of the 96-bit intermediate. Two
       numbers differing only below that are EQUAL to a compare.

   F219H is DL(U) FK124 (+5, fraction 1fffffffffff) against K(N) FPK32
   (+2, ffffffffffff). Aligned, they differ by 1fffffffffff -- entirely
   below bit 48 -- so the answer is AE, and the old code reported AL.
   Both corrections are needed: with the full-96 comparison the noisy
   extension alone flips AL to AH, and with the high-48 rule alone the
   answer is right for the wrong reason.

   That is FOUR noisy-mode faults from one routine (fpAdd's operand
   extension, LOAD/LFT's 96-bit normalization, STORE's missing
   normalization, and fpCompare's two), none of which anything before
   F219 could reach, because nothing before it ever set indicator 63.

   A STRUCTURAL REVIEW AGAINST PICCOLO, run in parallel at the owner's
   request, plus a magic-number audit. Three findings acted on, one
   recorded and deliberately left alone.

   THE MASK REGISTER WAS WRONG, and no test could have caught it.
   StretchStorage initialised word 12 to 64'hFFFF_0000_0000_0000 with a
   {16'hFFFF, v[47:16], 16'h0000} write mask -- sixteen forced ones,
   thirty-two writable bits. Its own comment, the write site's comment
   and StretchTypes' addrMask comment ALL say IBM bits 0-19 are always
   one, which is twenty bits and twenty-eight writable, and so does the
   Appendix A field table in this document. Three descriptions against
   one implementation, and the implementation lost. Corrected to
   64'hFFFFF000_00000000 and {20'hFFFFF, v[43:16], 16'h0000}. Nothing
   in the transcribed diagnostic touches word 12, so the regression net
   was never going to find it -- which is the argument for reading the
   code as well as running it.

   THE FILE HEADER OF StretchExecute.bsv HAD BEEN LYING for a long
   time: it listed "floating point arithmetic beyond L/ST",
   "input-output" and "bit branching" among the unimplemented
   operations that set OP and no-op. All three have been implemented
   for a while, and line 1427 of the same file says so. A stale comment
   is precisely what a regression suite cannot catch.

   ExecResult NOW SITS ABOVE execute(). It was defined at the foot of
   the file, after the function that should return it, so the signature
   spelled its Tuple4 out longhand and mkEBox read it back through
   tpl_1..tpl_4. Behaviour-neutral and compiler-checked.

   AND THIRTY BARE CASE LABELS IN StretchStorage GOT THEIR NAMES.
   lookupSpecial and writeWord both switched on 1..15 while
   StretchTypes had named every one of those addresses since the file
   was written.

   ONE FINDING RECORDED RATHER THAN FIXED. fpMul and fpMulDouble each
   carry a line-for-line copy of an order-of-magnitude-zero exponent
   block that sets em = 0 when the summed exponent is out of range.
   fpMakeExp's own header records that zeroing em is WRONG -- jb_af1c
   F211A10 forced it to keep the low ten bits instead. The two rules
   disagree, and the disagreement is only visible if you read both
   copies. But nothing reaches either block (recorded when D* landed: a
   flagged operand returns before it, and every unflagged product in
   the diagnostic is non-zero), so there is no evidence either way, and
   guessing is what the FK60 episode taught me not to do. Left as-is
   with this note; a later block producing an unflagged zero product
   with an out-of-range exponent will settle it.

   WHAT THE REVIEW SAID THE MODEL DOES BETTER, worth recording because
   it bears on what NOT to change: DecodedInstr as a union tagged with
   per-format payloads is stronger than Piccolo's flat Decoded_Instr
   (the case is exhaustive and type-checked); StretchFP's forty
   top-level pure functions returning named result structs are more
   testable than Piccolo's single 1,284-line mkFBox_Core FSM; and the
   citation density -- a manual page or a jb_af1c case tag on nearly
   every non-obvious line -- has no Piccolo equivalent and is the thing
   no refactor may shred. The review explicitly advised AGAINST
   pipelining execute(), adding pipeline registers, or replacing the
   tick/step() harness: all three are synthesis-motivated and would
   cost this model both testability and its cycle-budget fidelity.

   NAMED OPCODE CONSTANTS DONE, the review's first item. StretchTypes
   now carries all twenty-nine floating-point codes as fpop_*, beside
   the ind_* and addr* blocks it already had, and all 104 raw 7-bit
   literals across StretchExecute, StretchDecode and StretchIBox are
   gone. The identifier keeps the machine's own mnemonic -- "*+" is
   fpop_STAR_PLUS, "R/" is fpop_R_SLASH -- so a listing row and a case
   arm read alike.

   THE SUBSTITUTION WAS CHECKED BEFORE IT WAS MADE: every 7-bit binary
   literal in those files is an FP opcode (29 distinct, 104
   occurrences, nothing else uses that width), so a global replacement
   could not touch anything else. VFL codes are 6-bit and connective
   and direct-index codes 5-bit, which is also why those are still to
   do.

   Twenty-eight trailing comments that did nothing but restate the
   mnemonic came out with them -- that was the point of the change. The
   case arms KEPT their comments, because those carry manual page
   references ("// LFT (LOAD FACTOR, p.98)") rather than the mnemonic
   alone.

   The three hand-maintained copies of the set are still three copies;
   naming them does not merge them. isValidFpCode says what DECODES and
   `known` says what is IMPLEMENTED, and although those sets are equal
   today, conflating them would throw away the distinction the moment a
   decodable-but-unimplemented operation appears again.

   THE FIVE-BIT COLLISION IS NAMED TOO, the review's second item. The
   direct-index operation codes (IBM 23-27) and the connective suffixes
   (IBM 55-59) are both five-bit fields and THREE PATTERNS COLLIDE:
   00111 is LR and also C, 01111 is V+CR and also CM, 10111 is SR and
   also CT. As bare literals, grepping for one of a pair found the
   other -- 5'b01111 appeared eleven times across three files, meaning
   CM in most of them and V+CR in the rest.

   Unlike the seven-bit pass, this one could NOT be global: the same
   literal means different things by context, so it was done by arm --
   StretchExecute's DirIndex arm and Connective arm separately,
   StretchDecode's suffix-validity test and its direct-index list
   separately, and StretchIBox's single refill test. 43 replacements,
   and the two remaining 5'b10000 markers were named apart as litIoOp
   (IBM 55-59) and litImmIndex (IBM 23-27) rather than shared, because
   they are the same pattern in different fields and sharing a constant
   would assert a relationship that does not exist.

   THE FIRST CUT OF execute() IS MADE. fpStoreClass now holds the six
   floating-point operations that read NO storage operand -- ST, SRT,
   SRD, SLO, SHF, E+I -- and execute() is 1,991 lines rather than
   2,270. That is a move, not a redesign: the Fp arm already handled
   this group BEFORE the prefetch requirement, precisely because none
   of them fetches an operand, so the seam was drawn in the code
   already and lifting along it needed no judgement about which arm
   goes where.

   THE MEASUREMENT THAT SAID IT WAS SAFE came before the cut. Over the
   289 lines: zero references to needsRead, doIdxWrite, idxWriteVal,
   ioStart or io., one mention of prefetch and that inside a comment,
   ten writes through `st`, and twenty-six assignments to `ind`. So the
   only state crossing the boundary is the indicator word, in and out --
   ten values in, one out. The one-write-per-instruction rule for
   `indicators` is untouched: `ind` is still a value threaded to a
   single commit in the caller, which is what the review predicted and
   why it advised not to over-warn about it.

   Two incidental fixes found while reading that prologue, both the same
   species as the stale file header: a comment saying divide "is
   deferred to the multi-cycle arithmetic unit... decodes but does not
   execute" (four divide operations later), and the literal 18'd98304
   where StretchMemory has had `installed(a)` and InstalledWords all
   along.

   ONE PROCESS NOTE, THIRD TIME: I chained the extraction edit and the
   build into one shell command again, the assert failed on stale line
   numbers, and the build cheerfully compiled the UNMODIFIED file and
   reported success. An anchored edit fails safe for the FILE and not
   for the PIPELINE. Edit, verify, then build, as separate commands.

   AND THE SECOND CUT: fpArithClass takes the other half of the same
   seam -- the loads, adds, compares, multiplies, divides, LFT, *+ and
   E+, everything the Fp arm reaches only after the prefetch
   requirement is satisfied, which is exactly the set that needs an
   operand word.

   THE FP ARM IS NOW 72 LINES, from 1,038. execute() is 1,305, from
   2,270. What is left in the arm is the part that genuinely belongs to
   the caller: the effective address, the address-invalid guard, the
   accumulator reads, the modifier booleans, the `known` test, and the
   prefetch bail -- deciding to ASK for a read is the caller's
   business, and both extracted functions are only ever entered once
   the decision is made.

   Same measurement discipline as the first cut, and the same answer:
   over 688 lines, zero references to needsRead, doIdxWrite,
   idxWriteVal, ioStart or io.; thirty-seven writes through `st`;
   eighty-nine assignments to `ind`; and the only DecodedInstr fields
   used are the two sign-modifier bits. One value added over
   fpStoreClass's boundary -- the operand word itself, which is what
   the two halves differ by and why the seam falls where it does.

   Both builds were clean first time, and the suite is unchanged at 234
   sections. Neither cut moved a line of logic: the diffs are pure
   relocation plus the substitution of three names (fp.absSign,
   fp.invSign, prefetch[0]) for their parameters.

   AND A FIND THAT CHANGED THE ORDER OF THE REST. Measuring VflInt
   for the third cut turned up something better than a relocation:
   the Connective arm carried a CHARACTER-IDENTICAL copy of VflInt's
   progressive-index bookkeeping -- pVal/pSub/pInc/pSum/vflPx1/pLow/
   vflNeedsRefill, nine lines, differing only in whether they read
   vi.a or cn.a, which is the same VflAddr type in both. Connective's
   locals are even still NAMED after Vfl (vflPx1, vflNeedsRefill),
   which is the fingerprint of the copy.

   Two greps decided the helper's signature, and both had to be run
   before writing it rather than after:

     - isProgressive is computed identically in the two arms
       (a.p != 0 && a.p != 4), so the helper derives it and does not
       take it as a parameter;
     - pLow, pSub, pVal, pInc and pSum are read NOWHERE outside the
       two blocks, so a two-value return is enough and the helper
       need not hand back its scaffolding.

   progressiveIndex(VflAddr a, IndexWord x) -> (IndexWord, Bool).
   Both arms now call it. Build clean, suite unchanged at 234.

   THE NEAR-MISSES ARE LEFT ALONE, DELIBERATELY. DirIndex's V+ block
   and ImmIndex's C+I/C-I blocks have the SAME SHAPE -- value plus
   increment, count down except for the no-count opcode, refill when
   the count reaches zero -- but different opcode tests and different
   increment sources. They are not copies of one another, and folding
   them into one helper would be a forced fit that hid three real
   distinctions behind a parameter. The rule this settles: extract
   what is identical, not what merely rhymes.

   THE THIRD CUT: vflIntOp, the whole VFL integer arm, 302 lines down
   to six. execute() is now 984 lines, from 2,270 where the review
   found it.

   This one needed a named type first. The VflInt payload was an
   ANONYMOUS struct inside DecodedInstr, which cannot be passed to a
   function; naming it VflInstr is what made the cut possible, and it
   cost one construction site (StretchDecode.bsv's `tagged VflInt {...}`
   becomes `tagged VflInt VflInstr {...}` -- bsc says so plainly:
   "Constructor `VflInt' for type `DecodedInstr' does not have named
   fields").

   The boundary is wider than the Fp classes' and was measured the same
   way. Of execute()'s locals this arm touches exactly three --
   needsRead, vflPending and ind -- so those three are the return
   channel (a VflOutcome struct) and nothing else crosses. It never
   mentions doIdxWrite, idxWriteVal, ioStart, io., next, fallthrough,
   pc or len; of storage it uses only readIndex and writeWord.

   needsRead is threaded rather than merely returned, because the
   trailing progressive-index block READS it: `!isValid(needsRead)`
   suppresses the update when an arm above has already asked for a
   read. An out-parameter would have been wrong.

   THE G0004 RISK DID NOT MATERIALIZE. The arm's own comments warn
   that bsc refuses two request.put call sites in one execute()
   invocation even on provably-exclusive paths across different case
   arms, which is why vflWriteArmHandled exists at all -- so moving
   four st.writeWord sites and a refill's readWordReq into a
   package-level function was a pure-relocation diff that could
   legitimately have changed the scheduling verdict. It built clean.
   The reason is that this arm had ALREADY consolidated itself to one
   write site per path; an arm that had not would need that done
   first, not the cut abandoned.

   F219K THROUGH P2 DONE (pp.171-172, 021537.40-021573.00): compare
   magnitude for range, multiply, divide, reciprocal divide, store root
   and add double. Every one of them PASSED FIRST RUN -- the first
   block of F219 to find nothing -- so the whole of its value is in
   what the injections proved it can see.

   These are the operations F219A-J never reached under noisy mode.
   All of them already took a `noisy` argument; none had ever been RUN
   with it set, so the plumbing was untested rather than absent. That
   is a distinction worth keeping: "implemented" and "exercised" are
   not the same claim, and only the second one a diagnostic can make.

   SIX INJECTIONS, PREDICTION WRITTEN FIRST, ONE PREDICTION WRONG:

     A  divide, dividend NOT extended with noisy ones
        predicted PASS -- measured FAIL, caught by F219M
     B  divide, divisor NOT extended with noisy ones
        predicted FAIL -- measured FAIL, caught by F219M
     C  multiply, noisy ones OR-ed into the 48-bit result
        predicted FAIL -- measured FAIL, caught by F219L
     D  store root, a one bit left in the root
        predicted FAIL -- measured FAIL, caught by F219O
     E  add double, normalization not noisy
        predicted FAIL -- measured FAIL, caught by F219P1's LOW half
     F  KMGR loses its magnitude modifier
        predicted PASS -- measured PASS, caught by nothing

   WHY A WAS WRONG, WHICH IS THE INTERESTING PART. The reasoning was
   that removing the dividend's noisy extension leaves the RATIO
   unchanged, since the divisor is extended too. It does not. F219M
   divides FK95 by FK96, two constants with the IDENTICAL fraction
   0x1fffffffffff at exponents +8 and +6, and the answer it wants is
   exactly 1.0 -- which appears as +0.800000000000 at +3, since 1.0 is
   not a representable normalized fraction. That answer comes out only
   if the extended dividend is exactly divisible by the extended
   divisor, which happens only when BOTH carry their ones. Extend
   neither and the quotient is still exact; extend one and it is not.

   So F219M is not testing "does divide do something under noisy mode".
   It is testing that the dividend's extension and the divisor's
   extension AGREE, and the constants were chosen with identical
   fractions to make that the only way through. Injections A and B are
   the two halves of that one claim, and both are caught.

   F219L AND THE OTHER DIRECTION. Multiply's expected value is the
   CLEAN product: FPK52 x FPK80 normalizes left three, and the three
   positions noisy mode fills sit forty-five places below the 48-bit
   answer, in a half the result discards. The block asserts that noisy
   mode does NOT leak upward, and injection C -- which makes it leak --
   is caught. A block whose expected value is the clean result is still
   a noisy-mode test; it is the negative half of the rule.

   F219O SAYS SO IN ITS OWN PRINTED COMMENT: "CHECK NO LOW ORDER ONE
   BITS IN RESULT". The root of FK81 terminates exactly, and the model
   already carried a verbatim quotation for why -- "No noisy mode
   1-bits are entered when normalizing and noisy mode are specified" --
   with fpSqrt not even taking a `noisy` argument. Injection D confirms
   the block would have caught it if it did.

   F219P1'S LOW HALF IS THE POSITIVE CASE. The accumulator holds
   {0x555555555555, 0x555555555555} at +50 (DL of FPK38 with a C0011
   writing FPK38's own fraction into the low half); D+ of FPK35 at +2,
   exactly 48 lower, adds 0xaaaaaaaaaaaa into the low half and gives
   0x555555555555_FFFFFFFFFFFF. That normalizes left ONE, and the
   vacated position is bit 0 of the 96 -- inside the low half, which
   the second CT checks against FPK32's 0xffffffffffff. Without the
   noisy fill it reads 0xFFFFFFFFFFFE. Injection E halts at exactly
   that second check.

   Note what this means for fpAddDouble: it has NO noisy pre-extension
   of its operands, unlike fpAdd, and that is right -- the operands are
   already 96 bits wide and there is nothing below them to extend into.
   p.87's pre-extension rule is about a 48-bit fraction acquiring a low
   half it did not have. F219P1 exercises the OTHER half of noisy mode,
   the normalization fill, and passes.

   A ROW PRINTED OUT OF ORDER NEARLY COST P2 ITS CHECK. The SIC and
   BRGZ that test P2's low-half compare are printed at the TOP of
   p.172, above F219P3, not below the compare at the bottom of the
   page -- this listing does not always print in address order. The
   first transcription ended at the compare, so P2's low half was
   COMPARED AND NEVER TESTED: the indicators were set and nothing
   branched on them. Neither check could see it. The listing verifier
   only compares encodings that are present, and the model run passed
   because a compare with no branch cannot fail.

   That is the same shape as the FPK64/FPK69 lesson, one level up: a
   constant checked only by a block that cannot see one of its fields
   is verified only in the fields that block reads -- and an
   INSTRUCTION transcribed without the branch that reads its result is
   not tested at all. The rule that follows: after the last row of a
   page, look for the rows that page prints out of order before
   declaring the block transcribed.

   DL READS ONE WORD, NOT TWO. Worth recording because it looks like
   it should: LOAD DOUBLE takes a single 64-bit operand and SETS
   accumulator bits 60-107 to zero (p.96) rather than fetching a
   second word. So `DL(U), FK124` never touches 22336, and the pool
   words adjacent to each DL operand -- FPK36, FPK39, FK125 -- do not
   need declaring for the transcription to be exact.

   F219K DISCRIMINATES NOTHING, AND IT IS WORTH SAYING SO. KMGR on
   FK124 against FPK32 -- both positive -- gives the same answer as
   F219J's KR, so dropping the magnitude modifier entirely changes no
   bit the block can see. It is a coverage line in the historical
   routine, not a test the model can fail. Recording that is the same
   discipline as recording a caught fault: a block that passes is only
   evidence about the paths an injection shows it can reach.

   F219P3 THROUGH S DONE (p.172, 021575.00-021636.00): add double with
   equal exponents, add double to magnitude, load double and load
   double with flag. Passed first run, like K-P2.

   THESE ARE THE POSITIVE HALF OF THE RULE. K-P2 were mostly negative:
   multiply, divide and store root all want the CLEAN answer, because
   the positions noisy mode fills lie below the 48 bits the result
   keeps. P3-S are all DOUBLE-precision operations whose low 48 bits
   are a real part of the answer and get their own CT -- so the ones
   normalization shifts in are visible, and in two of these blocks they
   are the ENTIRE content of the low half:

     R1  DL(N) of FPK16, whose fraction has NINETEEN leading zeros.
         The high half normalizes to FPK17's 0xaaaaaaa80000 at exponent
         zero, and the low half -- which LOAD DOUBLE sets to zero
         BEFORE normalizing -- comes back 0x00000007ffff. Nineteen
         ones. FK128 is that constant and exists in the pool for
         nothing else.
     S   DLWF(N) of FPK56, two leading zeros: high half FPK76, low half
         0x000000000003. FPK58 is those two ones.

   And Q2 is the sharpest of the three arithmetic ones. The accumulator
   is FPK16 at +19 with FK125's fraction below it; the memory operand
   FPK18 at +6, so the alignment shift is thirteen. The 96-bit sum is
   0x00007ffffffffffffffffffff -- thirteen leading zeros -- and
   normalizing left thirteen gives 0xffffffffffff_ffffffffe000. The
   expected low half is FPK32's 0xffffffffffff, so the last THIRTEEN
   bits of the wanted answer are noisy-mode ones and nothing else.
   Computed before the run, and the run agreed.

   FIVE INJECTIONS, AND THE ONE THAT DID NOT BEHAVE ADDS A FOURTH
   MEMBER TO THE METHODOLOGICAL FAMILY:

     G   add double, normalization not noisy
         predicted FAIL -- measured FAIL, caught by P3's LOW half
     H   load double, normalization not noisy
         predicted FAIL -- measured FAIL, caught by R1's LOW half
     I   the zero-fraction guard removed from the DL arm
         predicted FAIL -- measured PASS, caught by NOTHING
     I2  the same rule removed at BOTH of its sites
         predicted FAIL -- measured FAIL, caught by R2's high half
     J   DLWF loses the operand's flag bits
         predicted PASS -- measured PASS, caught by nothing

   (d) A FAULT INJECTED AT ONE SITE CAN BE MASKED BY A REDUNDANT
   IMPLEMENTATION OF THE SAME RULE ELSEWHERE. R2 tests p.81's zero
   suppression -- "if the 96-bit intermediate sum has a zero fraction,
   normalization, if specified, will be suppressed" -- and the DL arm
   guards it with `v.frac != 0`. Removing that guard changes nothing,
   because fpNormalize96Wide opens with `if (v == 0) return tuple3(0,
   0, False)` and suppresses it a second time. Break both and R2 halts
   immediately.

   So the first injection's PASS was NOT evidence that R2 is blind. It
   was evidence that the model is belt-and-braces at that rule. The
   three earlier members of this family are all about a fault being
   unreachable or redirected; this one is about the fault being
   reachable and CORRECTED on the way. The practical rule: before
   concluding from a passing injection that a block discriminates
   nothing, count the sites that implement the rule.

   AND THEN F219S TURNED OUT NOT TO END WHERE THE PAGE DID. Injection
   J -- DLWF dropping the operand's flag bits -- passed, and the first
   reading of that was that S simply cannot see flags: its high-half CT
   covers IBM 0-59 and its low-half CT IBM 60-107, and the flag byte is
   outside both windows. That reading was incomplete. The NEXT PAGE
   opens with three more checks that belong to S:

     SIC / BZTF, SERS   "ERROR IF DATA FLAG INDS. OFF"   021637.00
     SIC / BZUF, SERS                                    021640.00
     SIC / BZVF, SERS                                    021641.00

   FPK56 carries all three flag bits, and the block insists all three
   indicators come on. This is the second time in two blocks that the
   rows completing a check were somewhere other than under it -- P2's
   were at the top of its own page, S's are on the following one. The
   rule stands and generalizes: a block is not transcribed until the
   rows that READ its result are found, wherever the printer put them.

   The three rows changed the answer for J only partly, which is worth
   being exact about. J still passes: the data-flag indicators are set
   at the top of fpArithClass, from the OPERAND's flags, for every FP
   arithmetic operation -- not from the loaded value's `v.flags`, which
   is what J breaks. So DLWF's flag-to-sign-byte path really is
   invisible here and F215 remains where it is tested. But a new
   injection, K, removing those three setBit lines outright, halts at
   021637.40 -- the first of the new checks -- so the rows are not
   redundant: they reach a path nothing in the suite had tested.

   F219T THROUGH Y DONE (pp.173-174, 021641.40-021712.40): store
   rounded, store low order, multiply double, load factor, multiply and
   add, divide double. THIS ONE FOUND TWO BUGS, after three blocks that
   found none, and it closes a gap the plan has carried since the
   divide work: "p.99 gives the remainder register a role nothing uses
   yet; D/ is what needs it." F219Y is that block, and nothing in the
   suite had ever read $RM.

   IT HALTED AT THE 49TH QUOTIENT BIT, which is what the listing's own
   comment predicts: "NOISY MODE FAILED IF 49TH QUOT BIT NOT A ONE".

   BUG ONE: fpDivDouble never entered noisy ones into the dividend.
   Single DIVIDE gives its 48-bit dividend a 96-bit form by extending
   it with ones; a DOUBLE dividend is ALREADY 96 bits, so the only
   positions noisy mode can fill are the ones the pre-division
   normalization shift vacates -- and that shift entered zeros. F219Y
   shifts the dividend forty-eight places, so forty-eight ones were
   missing. The quotient came out right anyway (0x82082082081f, FK138)
   which is why the block's FIRST check passed; only the 49th bit
   showed it.

   BUG TWO: THE REMAINDER BELONGED TO THE WRONG QUOTIENT. p.99,
   verbatim: "the remainder may be 48 or 49 bits AFTER A 48-BIT
   QUOTIENT IS DEVELOPED. In normalized operation, the entire remainder
   is normalized and in the case of 49 significant bits, the low-order
   bit is discarded ... If the low-order 49th bit dropped in storing is
   a one, the lost carry indicator (LC) is turned on." The model stored
   the residue left AFTER the 49th quotient bit was taken. The right
   number is the residue matching the 48-bit quotient: with the
   quotient overflowed, the stored 48 bits are q[48:1] and the divide
   has consumed one further bit q[0], so the residue is rem with that
   one divisor added back --

     r48 = rem + q[0]*vf = 0xf7efbefbefc0 + 0xfc0000000001
         = 0x1F3EFBEFBEFC1                    (49 significant bits)
     discard the low-order bit -> 0xF9F7DF7DF7E0 = FK139 exactly.

   The arithmetic was done before the fix, from the manual's sentence,
   and the model then agreed to the bit.

   AND THE FIRST VERSION OF THE FIX BROKE F217WA4, which is the suite
   earning its keep. WA4 is a D/(U) -- UNNORMALIZED -- whose remainder
   is zero, and the fix normalized the 49-bit residue unconditionally,
   shifting WA4's remainder exponent from -46 to -47. p.99 gates that:
   "in NORMALIZED operation the entire remainder is normalized", and
   "in UNNORMALIZED operation the 48 high-order bits are stored". A
   zero remainder is not normalized either, for the same reason a zero
   fraction is not normalized anywhere else. Both conditions are in the
   guard now.

   WHAT IS DELIBERATELY LEFT SHORT. "The entire remainder is
   normalized" would mean shifting a residue with several leading
   zeros; the fix shifts one place, because one place is what the
   49-bit case needs and nothing transcribed reaches the others. The
   comment says so at the site rather than guessing a general shift no
   block can check. LC is set from the dropped bit on p.99's authority
   alone -- F219Y does not branch on LC -- and that too is marked.

   THE OTHER FIVE BLOCKS PASSED FIRST RUN, and two are worth recording
   for the shape of the rule they show:

     V   MULTIPLY DOUBLE is F219L's opposite. L wanted the CLEAN
         product because its noisy fill landed in a discarded half; V
         keeps the whole 96-bit product, so its low half is checked
         against FK7's 0x1fffffffffff -- forty-five noisy ones and
         three bits of the product's own tail. Same operation, same
         rule, opposite expected value, because the result is twice as
         wide.
     T   STORE ROUNDED says "TEST NOT AFFECTED BY NOISY MODE" and means
         it: the rounding carries out of a low half that is all ones
         either way.

   F219 IS COMPLETE. Z, A1A, B1A and C1A (p.174,
   021713.00-021745.40) finish it -- the listing's next two rows are
   BD, ROSA and a CNOP at 021746.00, the exit. All four passed first
   run.

   What was left to test by this point is the four operations that work
   on PARTS of a floating-point number rather than the number: F+ on
   the fraction alone, SHF on the fraction alone, E+ and E+I on the
   exponent alone. Two are affected by noisy mode and two are not, and
   the routine says which in its own printed comments.

   F219A1A CONVERTS A MANUAL-ONLY CLAIM INTO A DIAGNOSTIC-PINNED ONE,
   which is the most valuable thing in the block. The SHF arm carried
   this note, written when the arm was fixed: "Manual-pinned, not
   diagnostic-pinned: every SHF in F212 is (U) and none of it selects
   noisy mode, so nothing transcribed here would have caught it." The
   rule is p.102's -- "No noisy mode one bits are entered on left shift
   if noisy mode is specified" -- which makes SHF the one left shift in
   the machine that does not fill. A1A is a SHF(N) with noisy mode on,
   carrying "TEST NOT AFFECTED BY NOISY MODE" on both compares and
   demanding FPK0's zeros in the low half. Injection L, which fills the
   vacated positions, halts it at 021726.40. The comment at the site
   has been updated to say so.

   That is worth naming as a category of its own. The model carries a
   number of claims held on the manual's authority alone, each marked
   as such at its site. A transcribed block that reaches one does not
   change the behaviour -- it changes what the marking should say, and
   the marking is only honest if it is revisited when a block arrives.
   Grepping for those notes is a way of choosing what to transcribe
   next.

   TWO IMMEDIATE OPERANDS HERE ARE WRITTEN AS BIT ADDRESSES, which is
   how STRAP spells them and how the listing prints them: SHF's count
   of 128 is 16384.0 and prints 040000.07; E+I's immediate of 5 is
   640.0 and prints 001200.07. Both were pinned against the assembler
   BEFORE the verify table was written, rather than reverse-engineered
   from the octal -- the same discipline as computing an expected value
   before running.

   AND THE RUNNING TALLY FOR F219, over five programs and pp.169-174:
   four faults from A-J (fpAdd's operand extension, LOAD and LFT's
   96-bit normalization, STORE's missing normalization, and fpCompare's
   two), none from K-P2, none from P3-S, two from T-Y (fpDivDouble's
   dividend extension and its remainder), none from Z-C1A. Six faults,
   all in code that was already written and already believed correct,
   from a routine whose every operation was implemented before it was
   transcribed.

   THE GREP WORKED, WHICH IS THE POINT OF WRITING THE RULE DOWN.
   Searching the model for claims held on the manual's authority alone
   turned up four, and acting on them took an hour and produced three
   corrections:

   ONE. fpDivDouble's remainder note said the 49-significant-bit case
   was "unreachable in this formulation and untested by F217WA, whose
   seven remainders are all zero", and that LC could never fire there.
   Both were true when written and both were made false by F219Y in
   the same session -- it reaches that case exactly. "Unreachable" was
   a statement about what had been TRANSCRIBED, not about the machine,
   and it expired when a block arrived. The note now says so.

   TWO. The SHF arm's left-shift note said "F212D1, still to
   transcribe, is an LC row". F212D1 has since been transcribed, and
   it does NOT close the gap: its three sub-cases all drive LC ON (a
   one leaving IBM 12), never off. So the pointer was stale in one
   direction and wrong in the other -- the block arrived and did not
   do what the note expected of it.

   THREE. The gap itself was RE-MEASURED rather than assumed. Forcing
   `lc = True` after every left shift leaves the ENTIRE 242-section
   suite green, so the sh == 0 case remains unguarded. The old
   measurement was dated 2026-09-07 against a much smaller suite; a
   coverage claim carries a date for the same reason a reachability
   claim does.

   AND THEN I MADE THE SAME MISTAKE AGAIN, IN THE SAME HOUR. Having
   just corrected a note that pointed at F212D1 without checking what
   F212D1 branches on, I wrote a note pointing at the PAU GATES
   ROUTINE's SHF0 loop -- `L(BU,64),WRDA[X1],64 / +(BU,64),WRDB[X1],0 /
   SHF(U),0 / two CTs / CBR+,X1,SHF0` -- on the grounds that a shift of
   EXACTLY ZERO is the fragile case. It is. But reading pp.180-181
   shows every block of that routine (SHF0, SHFR1-3, SHFL1-3, ...)
   branches only on RZ from its two CT compares. NOTHING IN IT TESTS
   LC. It cannot see the injection.

   Worse, the fragile expression is `lc = ((ds.frac >> (96 - sh)) !=
   0)` and nothing else: at sh == 0 the fraction path is `ds.frac << 0`,
   which is trivially right. So SHF0's two CTs would not touch the
   unguarded code even incidentally.

   THE RULE THAT COST TWICE, now written down: A POINTER TO A FUTURE
   BLOCK MUST NAME THE BRANCH THAT WOULD FAIL, NOT JUST THE OPERATION
   THAT WOULD DIFFER. `SHF(U),0` differs from what the model does
   wrong; `BZB,$RZ` does not look at what differs. Both bad pointers
   named an operation and neither checked a branch.

   The gap is left UNOWNED. What would close it is a left shift whose
   top `sh` bits are zero followed by a branch on LC being off; F212's
   LC-off row shifts right, and F212D1's three sub-cases all drive it
   on. Marked, dated, and not pointed at a third time.

   AND THE JUSTIFICATION FOR OPENING PAU EVAPORATES WITH IT. The
   routine was costed honestly as a bigger opening than any F2xx block,
   and the reason to pay that was the LC gap. It is not the reason any
   more. What SHF0 DOES pin is different and still worth having -- that
   a shift of exactly zero leaves both accumulator halves unchanged,
   checked at 52 bits high and 44 low, across a whole indexed table --
   but that is a claim about the shifter's data path and the index
   machinery, not about LC, and the decision to open the routine should
   be made on that basis rather than inherited.

   WHAT THE PAU ROUTINE IS, AND WHY IT IS A DIFFERENT KIND OF WORK
   FROM F2xx. Its own header: "THIS ROUTINE TESTS THE SEVERAL GATES
   AND REGISTERS LOCATED IN PANELS A1, A2, A3, A4 AND B1 OF FRAME 25,
   AND ALL OF FRAMES 26 AND 27. ONLY THE FRACTION OPERATIONS ARE
   CHECKED ... INCLUDED IN THE TESTS FOR THE GATES ARE TESTS OF THE F
   REGISTER AND SHIFT CONTROL REGISTER." Where F2xx blocks are
   straight-line sequences over a constant pool, this is a LOOP over
   indexed data tables (WRDA at 024120, WRDB at 024122, the index
   control word XA at 024117) driven by LX and CBR+. It exercises the
   shifter and the index machinery together, which nothing transcribed
   does, and it needs framework symbols the F2xx programs never
   touched -- CHKSZ, SSW, SENO, RET1, IDF1, FPGR, DPET13 -- plus data
   tables on pages not yet located. Costed honestly, it is a bigger
   opening than any single F2xx block; recorded here so the decision
   to start it is made deliberately.

   ITEM (3) IS DONE. execute() is 466 lines, from the 2,270 the review
   found. Seven functions came out of it, and the useful result is not
   the line count but that the boundaries fell into FOUR SHAPES, not
   seven:

     fpStoreClass   323   indicators only
     fpArithClass   698   indicators only (plus an operand in)
     vflIntOp       310   needsRead + vflPending + indicators
     connectiveOp   165   needsRead + vflPending + indicators
     dirIndexOp     152   needsRead + shared index write + indicators
     immIndexOp     108   needsRead + shared index write + indicators
     ioOpExec       161   needsRead + ioStart + indicators
     progressiveIndex 12  a pure function shared by two of them

   THE SHAPES ARE THE SEAMS THE HARDWARE CONSTRAINT ALREADY CUT, and
   the extraction only named them. Both Fp classes return indicators
   alone because a store or an arithmetic op writes storage once and is
   done. The two VFL-format arms share VflOutcome because they are two
   spellings of one instruction format -- which is the same fact
   progressiveIndex found from the other direction, that they shared
   nine lines verbatim. The two index-format arms share IndexOutcome
   for exactly the same reason. And ioOpExec is alone in its shape
   because it is alone in reaching the I/O interface.

   The `vflPending` channel exists separately from `doIdxWrite` only
   because bsc will not take two st.writeIndex call sites in one
   execute() invocation, so VflInt's progressive update needed its own.
   That is a scheduling constraint showing through as a type. Worth
   keeping visible rather than tidying away.

   MY OWN ESTIMATE WAS OFF AND THE MEASUREMENT CORRECTS IT. The entry
   above put the reachable size at "roughly 380" by subtracting the
   arms' line counts from 984. The answer is 466: each call site costs
   six or seven lines of unpacking that the subtraction did not
   account for, and the arms were measured slightly larger once their
   true end lines were found. 466 is the measured number; 380 was an
   arithmetic guess about a measurement, which is the same category of
   error as reading a scan instead of computing from it.

   ALL SEVEN CUTS ARE PURE RELOCATION. No line of logic moved; the
   diffs are the arm bodies dedented by two, plus parameter names
   substituted for four locals, plus the typedefs that gave five
   anonymous DecodedInstr payloads names so they could be passed at
   all. Each named payload cost exactly one construction site in
   StretchDecode.bsv. Suite unchanged at 242 sections throughout.

   AND A BETTER ONE ON p.38, WITH EVERY CONSTANT NOW FOUND: routine
   IBP54-IBP65 at 004653.00-004676.00. It uses C+I FOUR TIMES and SC
   FOUR TIMES -- two of the seven open gaps -- plus LCI, LV, SV and V+,
   in the same self-modifying hang structure as p.37 but more compactly
   and with no second group entangled with it.

     IBP54  LCI,$X1,IBP58+2.32     set up the count
     IBP55  C+I,$X1,3.0            then, four times over:
            SC,$X1,ISTOY             store the COUNT to scratch,
            LV,$X1,ISTOY             read it back as a VALUE,
            V+,$X1,COM04             add a constant,
            SV,$X1,IBP59             and store the result OVER a
                                     branch-to-self further down.

   The listing prints what each overwritten pair BECOMES ("-BE, IBP61 +
   BD, $"), so the intended chain is unambiguous: IBP59 -> IBP61 ->
   IBP62 -> IBP64 -> IBP63 -> IBP65. Every link is a branch target
   COMPUTED by the index arithmetic under test. Get any of the four
   sums wrong and the machine stops on a branch-to-self instead of
   reporting an error.

   ALL CONSTANTS ARE NOW LOCATED, which was the gating unknown:

     ISTOZ   006104   DD(BU,64,8), 0        (all zeros)
     ISTOY   006105   DD(BU,64,8), 0        (all zeros)
     COM04   006106   VF, 0.04              prints 0.04+
     IBP59-IBP65      004670-004676, inside the block itself

   COM04 being a VF -- a 24-bit value field with a sign, printing
   "0.04+" rather than as a full word -- is worth noting before
   transcribing: it is the third pseudo-op shape in these decks after
   DD and XW, and the listing prints it differently again.

   THE ARITHMETIC IS NOW DONE, and it lands on the listing's stated
   chain exactly. Three model facts make it computable without running
   anything:

     * LCI and C+I take "bits 0-17 of the address part" -- the 19-bit
       field's TOP 18 bits, not the raw field. The model carries this
       with its p.25 citation and says it was caught by
       verify_ibox1_listing.py, where "LCI,$X1,4" prints 4.03 02.
     * SC writes {count(18), 7 zeros, 7 preserved} into a half-word;
       LV reads its top 24 bits as the value. So the round trip
       through ISTOY multiplies the count by 64 -- it turns a COUNT
       into the WORD ADDRESS of a bit address.
     * COM04 is a VF whose 24-bit value is 0.04, so V+ adds 4 -- which
       sets bits 19-23 of the resulting half-word to 00100, and that
       is the branch opcode. The arithmetic does not merely compute an
       address; it manufactures an instruction.

   Then, with LCI giving count = 04667:

     IBP55  C+I 3   count 04672  SV into IBP59 writes 4672.04 -> IBP61
     IBP56  C+I 1   count 04673  SV into IBP61 writes 4673.04 -> IBP62
     IBP57  C+I 2   count 04675  SV into IBP62 writes 4675.04 -> IBP64
     IBP58  C+I -1  count 04674  SV into IBP64 writes 4674.04 -> IBP63

   IBP59 -> IBP61 -> IBP62 -> IBP64 -> IBP63 -> IBP65, which is exactly
   the chain the listing's own comments name. Four independent sums,
   every one landing on a label that already exists in the block.

   THE FOURTH IS THE ONE WORTH HAVING: C+I with 0o777777.0, whose top
   18 bits are 0o777777 -- MINUS ONE in eighteen-bit two's complement.
   So the sequence is +3, +1, +2, -1, and the -1 is why the chain goes
   IBP64 -> IBP63, backwards, the only link that does. A count
   subtraction that silently did nothing would send it to IBP65's
   address instead and the machine would run on into data.

   AND IT IS NOW TRANSCRIBED AND RUNNING. Thirty-eight rows verified,
   every label landing on its listing address -- and the derived chain
   targets 04672, 04673, 04675, 04674 are exactly IBP61, IBP62, IBP64
   and IBP63's assembled addresses, so the arithmetic and the
   transcription agree independently.

   ONE SPELLING GAP, THE SAME CLASS AS SHF'S SHIFT COUNT. The listing
   writes count immediates as ADDRESS EXPRESSIONS -- LCI,$X1,IBP58+2.32
   and C+I,$X1,3.0 -- but the field they encode is the WORD part, and
   this assembler wants the count value itself. Written as (8)4667 and
   3, every row matches. Third time this has come up (SHF's count, the
   XW value forms, now this): the listing's source column and this
   assembler's input are not always the same language, and the octal
   column is what adjudicates.

   IT CLOSES C+I AND SC, measured both ways:

     C+I ignores its immediate  -> STEP CAP reached, PC stuck at 011556
     SC stores a zeroed count   -> PC = 0

   Two of the three failure signatures in one block, and NEITHER is a
   halt at 1416. That taxonomy -- 1416 means the program rejected
   something, PC=0 means it fell off the end of what was assembled, a
   step cap means it is spinning on a branch-to-self -- was written
   down two entries ago from the IBOX-2 bridge mishap, and it paid for
   itself here: both results read instantly as "the chain broke where
   the injection broke it" rather than as a puzzle.

   Seven open gaps become five: SC and C+I are closed, leaving LR,
   KCI, C-I, V-I (the direct opcode) and V+ICR's refill.

   THE NEXT BLOCK IS SCOUTED: IBOX-1 pp.36-37, routine IBP14A-IBP45 at
   004565.00-004637.00. Two adjacent test groups, "SV-IC" (add to value
   immediate + count) and "V-ICR", and between them they use SC, SR,
   V-IC, V-ICR, V+I, LV, SV and SX -- including SC, which is one of the
   seven still open, and the V-ICR refill path which is V+ICR's mirror.

   ITS STRUCTURE IS NEW TO THIS SUITE and is the reason to want it.
   IBP30-IBP32 is a SELF-MODIFYING REFILL TEST with no SERS at all:

     IBP30  LX,$X1,IBPA3          set up the control word
            V-ICR,$X1,2.0         "SHOULD REFILL"
            SX,$X1,IBP31          store the refilled index word OVER
                                  the two instructions at IBP31
     IBP31  BE,$                  which are branch-to-self -- a HANG --
            BE,$                  until the store overwrites them with
                                  NOP and B,IBP33 (the listing prints
                                  both the before and the after)
     IBP32  BD,$                  "HANG UP"

   So a refill that does not happen does not report an error; THE
   MACHINE STOPS. That is a failure mode nothing transcribed has: every
   block so far halts at SERS, which a testbench sees as PC=1416. A
   hang shows as PC stuck somewhere else entirely, and the PC=0 lesson
   from the IBOX-2 bridge is the neighbouring case -- three distinct
   failure signatures now, each meaning something different.

   CONSTANTS TO COLLECT BEFORE TRANSCRIBING (addresses read off the
   code column, values not yet read):

     IBPA3   004620   XW,IBPA3+.34,1,IBPA4   prints 4620.42 00 000020.11 91
     IBPA4   004621   NOP,(8)525252.0        prints 525252.30 00
     IBPA5   004650   (the second control word, value not yet read)
     ISTOY   006105   scratch, target of SC and SR
     ISTOZ   006104   scratch
     IBPSTO  004647   scratch
     COM04   006106   the constant V+ adds

   The accumulate-and-compare group on p.36 shares those scratch cells,
   so the two groups want transcribing together or not at all -- p.36's
   checks are not inline, and a slice of it alone would assert nothing.

   THE GAP LIST RE-MEASURED AFTER THE BLOCK LANDED (2026-09-14), one
   suite run for seven answers:

     CLOSED   KC            -- CmpHigh halts TEST 5E at its count check
     CLOSED   progressiveIndex -- the shared VFL progressive path;
                             failing to advance the value halts it
     STILL OPEN, all seven broken together and all 258 sections passed:
              SC            store count
              LR            load refill
              KCI           compare count immediate
              C+I, C-I      count immediate arithmetic
              V-I (direct)  the ImmIndex opcode, NOT the VFL modifier
              V+ICR         its refill path

   AND THE SEVEN ARE NOW SIX CLOSED AND ONE BLOCKED (2026-09-14, five
   blocks transcribed from ja_ax1a pp.34-41, all of them matching the
   listing's encodings on the first attempt, each one injected):

     CLOSED   C+I, SC       ibox1_cpi_chain   pp.38, 59
     CLOSED   C-I           ibox1_cmi_chain   pp.38-39
     CLOSED   KCI           ibox1_kci         pp.40-41 + p.28 constants
     CLOSED   V-I (direct)  ibox1_vmi         pp.35-36
     CLOSED   V+ICR refill  ibox1_vpicr       p.35 + p.34 constants
     CLOSED   LR            ibox3_lr          jb_ax3a p.200 + p.213/214

   AND LR'S ENTRY IS A CORRECTION OF THIS ONE. What stood here said LR
   was BLOCKED, on the grounds that I-Box 1's only LR test -- IBQ30 at
   005074.00, "LOAD + STORE REFILL IN INTERNAL MEMORY" -- round-trips
   the refill through the INDICATOR REGISTER (`SR,$X1,$IND+.32` then
   `LR,$X1,$IND+.32`), using thirty-two live indicators as scratch,
   which this model keeps read-only. All of that is true, and none of
   it is a fact about LR.

   I-BOX 3'S ROUTINE 1230, "TEST LOAD REFILL AND LOAD REFILL IMMED.",
   tests the same operation with no indicator register in it anywhere,
   and needs nothing the model did not already have. Two blocks
   transcribed (I301/I302, p.200, 032636.40-032661.40); 43 rows matched
   the listing first try; it runs; and the nine-way injection's own LR
   fault -- "LR loads a zeroed half-word" -- halts it at SERS.

   THE RULE: A TAPE'S TEST FOR AN OPERATION IS NOT THE ONLY TEST FOR
   IT. "Blocked" is a claim about a diagnostic, and it should never be
   promoted to a claim about the instruction without looking at the
   other tapes first. I-Box 3's own routine list (front matter, p.2)
   names what each routine covers in one line each; reading it costs
   one page render and would have prevented the wrong entry.

   AND I-BOX 3 PAID FOR ITSELF TWICE, because routine 1222 -- the same
   tape's SVA test -- produced a MODEL BUG and a SPEC CORRECTION in one
   block. SVA itself was `setOpInvalid`, which is what made I-Box 3, -4
   and -5 usable only in slices chosen to avoid it; implementing it was
   the standing item. Blocks I2231-I2233 (p.144, 030324.00-030350.40)
   are the listing's own test for it, and they found:

   (1) THE THIRD ADDRESS WIDTH IS FLOATING POINT, WHICH THE MANUAL DOES
   NOT SAY. Ref. Manual p.29 gives "the first 18, 19, or 24 bits of the
   value field" and its ONLY mention of 18 is a programming note about
   the second half-word of TRANSMIT and SWAP -- so the arm was written
   with two widths, 24 for a full-word first half and 19 for everything
   half-length. The deck settles it in its error messages:

     SVA into a DIRECT INDEX instruction   -> "FAILS TO STORE BIT 18"
     SVA into a FLOATING POINT instruction -> "STORES BIT 18"

   One class must have bit 18 replaced and the other must not, and the
   formats agree: every half-length format carries a 19-bit address at
   0-18 EXCEPT floating point, whose address is 18 bits with the a/b/c
   modifiers at 18-20 -- StretchDecode's tryFpFixed already reads
   hw[31:14] where tryDirIndex reads hw[31:13]. The class test is the
   machine's own decode in the machine's own priority order, i.e.
   decodeHalfWord. (T/SWAP second half-words, the case the manual's
   note is actually about, are still not distinguishable from the
   half-word alone and are not modeled.)

   THE DECK LATER STATES THE WHOLE RULE, AND THAT SUPERSEDES THE
   INFERENCE ABOVE. The pair of error messages is what CAUGHT the
   error; it is not the best citation for the rule. Three pages earlier
   (p.140), the comment block closing the SVA data-bit series writes
   out all six cases:

     1. IF BIT 27 IS 1, INSTRUCTION IS DIRECT INDEX, STORE 19 BITS.
     2. IF BITS 26 AND 27 ARE 10, INSTRUCTIO IS FP, STORE 18 BITS.
     3. IF BITS 25-27 ARE 100, INSTRUCT IS CB OR BIND, STORE 19 BITS.
     4. IF BITS 24-27 ARE 1000, INSTRUCT IS FULL WD, STORE 24 BITS.
     5. IF BITS 23-27 ARE 10000, INSTRUCT IS IMMED IX, STORE 19 BITS.
     6. IF BITS 23-27 ARE 00000, INSTRUCT IS MISC, STORE 19 BITS.

   ("INSTRUCTIO" is the listing's typo.) That is the machine's own
   length tag read outward from bit 27, and the six patterns PARTITION
   bits 23-27 exactly -- xxxx1, xxx10, xx100, x1000, 10000, 00000 --
   so it is a decision table, not a priority order, and whether
   decodeHalfWord happens to try formats in the same sequence is
   irrelevant to the agreement. Case for case: FP -> 18, the full-word
   tag -> 24, cases 1, 3, 5 and 6 -> 19, which is what the model does.

   (3) AND THE 24-BIT WIDTH HAD NO TEST AT ALL, which only showed up
   when the question was asked directly. Both SVA blocks transcribed
   first use half-length templates -- I22K2 is op 0x60, I22K4 is op
   0x30 -- so `instrLen(h) == Full` was implemented from p.29 alone and
   driven by nothing in 274 sections. Measured rather than argued:
   forcing that arm to the 19-bit path leaves the entire suite green.
   Section I2221 (pp.139-140, 030167.00-030214.40) closes it, using
   I22K1 -- "$L%BU,0", a full-word VFL Load, bits 24-27 = 1000 -- and
   the two data bits ABOVE a 19-bit field, 22 and 23. Under the same
   injection it halts at SERS with SEN = 030176.00, its first check.

   With it the trio bounds the width from both sides: this block fails
   if SVA stores too FEW bits for a full word, and the direct-index
   block's sixth check ("store some bits in 19-23") fails if it stores
   too many. And I2221 stores to all three memories per bit -- I22WRK,
   $R (word 9) and $X1 itself (word 17) -- so it is also the only SVA
   coverage of the internal-memory path.

   THE GENERAL RULE THIS IS THE SECOND INSTANCE OF: an arm written from
   a manual and never driven is not covered by a passing suite, and the
   cheapest way to find out is to BREAK IT AND RUN. Two of SVA's three
   widths had blocks behind them and read as "tested"; the third read
   the same way and had nothing.

   (4) AND THE TABLE IS WORTH MORE THAN THE THREE BLOCKS, because it is
   a claim about all 2^14 half-words and they pin three points. Having
   it, the natural question is whether the model agrees with it
   everywhere -- and it did not. SVA had been taking the class from
   decodeHalfWord; a sweep (bsv/StretchSvaWidthSweep.bsv) shows that
   disagrees with p.140 on 768 half-words, all of them the three 7-bit
   codes ending in 10 that isValidFpCode does not list (1101010,
   1111010, 1111110). Bits 26-27 say FLOATING POINT and 18 bits; the
   decode returns Invalid and the width fell back to 19.

   THE FIX IS ALSO THE MORE FAITHFUL MODEL. Real hardware selects the
   width combinationally from the length tag; it cannot consult a table
   of which operation codes happen to be assigned. So SVA now tests the
   bits p.140 names, and its width no longer depends on how complete
   this model's operation tables are -- a dependency that was invisible
   until the table made it askable.

   AND THE SWEEP ITSELF NEEDED THREE PROBES, NOT ONE, which only came
   out by attacking it. The extent probe below (all-zero XOR all-one)
   is blind to two whole classes of error, and so is the entire
   transcribed suite:

     A PERMUTATION of the value field. All-zero and all-one are
     symmetric under any reordering, so the probe cancels. MEASURED:
     swapping IBM bits 0 and 1 passes all 277 sections. The blocks test
     IBM bits 22-23 (ibox3_sva_full) and all-ones patterns over 0-17
     (ibox3_sva_fp, _dix), where swapping two ones changes nothing.
     Closed by walking a ONE-HOT value through bits 0-23 and requiring
     one bit per step, the first at the half-word's top bit, strictly
     decreasing, and a prefix as long as the width -- four conditions
     that force the identity mapping without writing it down.

     A CONSTANT CLOBBER below the field. Returning {v, 8'b0} instead of
     {v, h[7:0]} cancels out of every XOR probe, including the one-hot
     walk (base and result both carry it). The blocks cannot see it
     either: they read back with LX then KV, which compares the value
     field, bits 0-23, and never looks at the operation byte. Closed by
     checking that nothing outside the bits the extent probe identified
     differs from the original half-word.

   Each has its own negative control and each fires on its own probe.
   The general shape is worth keeping: A PROBE THAT CANCELS THE ERROR
   IT IS MEANT TO CATCH LOOKS EXACTLY LIKE A PASSING ONE, and symmetric
   inputs (all-zero, all-one) cancel more than they appear to.

   TWO MECHANICAL NOTES FROM BUILDING IT. The first version unrolled 24
   copies of svaReplaceAddr per half-word and bsc did not finish
   elaborating in ten minutes; sequenced one step per cycle it is one
   instance, 32768*25 cycles, and compiles in seconds. And an "applied,
   and it passes" result was once the UNMODIFIED file passing: a `&&`
   chain with a bad relative path short-circuited before the edit, and
   only the trailing command ran. Absolute paths, and check that an
   edit actually landed before reading its result.

   AND THE CHANGE ITSELF HAS A TEST, which took care to arrange. The
   new rule is a strict SUPERSET of the old -- every fpop_* ends in 10
   -- so no assigned operation code moves and all three transcribed
   blocks pass either way. A green suite is not evidence for it. So the
   replacement was factored out of dirIndexOp into svaReplaceAddr,
   beside instrLen, and the sweep probes THAT function at every
   half-word: substitute an all-zero and an all-one value, XOR the
   results, and the bits that differ are exactly the ones replaced.
   That pins the width, that the field is the top of the half-word, and
   that everything below it survives. Putting the decode-based test
   back reports the 768 again, through the permanent test rather than a
   one-off. (The first version of this sweep compared a copy of the
   width formula against another copy of the same formula, which can
   only ever pass.)

   THE SECOND HALF OF THE SWEEP PROTECTS SOMETHING ELSE, and the
   distinction is worth keeping straight: every format decodeHalfWord
   DOES recognize must sit inside the tag class p.140 assigns it
   (DirIndex needs bit 27, Fp needs bits 26-27 = 10, CB and BIND need
   bits 25-27 = 100, and a full-word tag must not decode as any
   half-length format). That holds for all 32768 cases swept. It is not
   guarding SVA any more -- SVA does not consult the decode -- it
   guards the decode tables, which fetch and execute depend on, and
   whose disagreement with the tag is what made the old width wrong.

   A NEGATIVE CONTROL THAT FAILED, AND WHAT IT SHOWED. The first
   attempt to break the sweep -- adding a bogus code ending in 00 to
   isValidFpCode -- changed nothing, because tryFpFixed is tried LAST
   and every code ending in 00 is already claimed by an earlier format:
   bits 26-27 = 00 forces the rest to be the CB/BIND tag, the full-word
   tag, the immediate index literal, or tryBranchOrMisc's two literals.
   So the FP table alone cannot break the tag structure; it takes an
   edit to one of the earlier formats, and changing tryCountBranch's
   literal from 1001 to 0001 duly reports 1536 mismatches. A control
   that does not fire is worth reading rather than replacing -- this
   one was evidence about the decode's shape.

   (2) AN INDEX REGISTER MUST ROUND-TRIP ALL SIXTY-FOUR BITS. This one
   is a real bug and the block was built to catch it. packIndexWord
   wrote `2'b00` into IBM bits 26-27, so every LX-then-SX through an
   index register quietly rewrote them. The deck's comment names the
   dependency outright -- "A FP INSTRUCT BITS 26 AND 27 OF WHICH ARE
   10" -- because those two bits are part of the operation code that
   makes the half-word decode as floating point. Zeroed, the template
   decoded as a BRANCH ON INDICATOR instead (its literal 1000 sits at
   the same place), SVA used 19 bits, and "STORES BIT 18" fired.
   IndexWord now carries a `spare` field; eighteen construction sites.

   THE DIAGNOSIS WAS CONFIRMED BEFORE THE FIX, not after, and cheaply:
   the block's six checks each store the instruction counter through
   SIC before branching to SERS, so which check fired is readable out
   of SEN. It held 030342.40 -- the fourth check, "STORES BIT 18",
   exactly as predicted. One extra run to turn "it halts" into "it
   halts HERE"; worth it before a twenty-site model change.

   What routine 1230 checks, which is more than "does LR load": the
   same LR runs three times per block, from EXTERNAL memory, from INDEX
   CORE STORAGE ($X1, word 17) and from INTERNAL memory ($R, word 9),
   so a load path or a store path that worked only on real storage
   fails here and only here. And the two constants are cut to match:
   BIT63 is `XW,0,0,1` (refill 1) while BIT17 is `XW,(8)1.00,0,0`
   (value 1.00, whose top 18 bits are 1) -- one a refill field, the
   other a value field, the same eighteen bits, so the whole check
   is expressible in KV value comparisons.

   THE C-I BLOCK FOUND SOMETHING ABOUT THE HARNESS, not about the
   model, and it is the most useful result of the five. Injected with a
   no-op C-I, the block STILL REACHED ITS EXIT. Its manufactured chain
   ends at 004723, two words short of the next test, so a count that
   never moves sends the very first link to the fall-through instead of
   into a branch-to-self. The C+I sibling hangs on the identical
   injection; this one walks out looking like a pass.

   SO "REACHES PASS" IS NOT A CHECK FOR A BLOCK WHOSE FAILURE MODE IS
   ENDING EARLY. The fix was not to weaken the transcription or invent
   a check: the block's real outputs are the four half-words it
   manufactures, and the listing's own comments say what each must
   become ("-BE, IBP76 + BD, $"). Those four words are now what the
   harness compares, derived in run_tests.sh from the symbol table so
   an SLC change cannot silently re-point them. Under the injection all
   four hold 4723.04 -- the count that never changed -- and the PC
   check still passes. A fourth failure signature, then, beside halt-at
   -1416, PC=0 and step-cap: PASSES WHILE BROKEN, and only a check on
   the block's own output can see it.

   WHAT EACH OF THE OTHER FOUR INJECTIONS DID, for the record, all
   pointed by reading the branch's condition bit rather than the
   operation's name:

     KCI forced to compare EQUAL always -> hangs at 004766.00, the
       "hang up if not XL" after IKCI2 (the block asserts LOW there).
     V-I made a no-op -> IBP13 branches to itself at 004562.40.
     V+ICR's count decrement removed -> test 1's count never reaches
       zero, so no refill fires, IBN1 stays "BE,$" and hangs.
     C+I made a no-op -> step cap (measured earlier, PC 011556).

   AND V+ICR'S BLOCK IS THE ONE WORTH HAVING for a reason beyond the
   opcode. Its first test loads count 1, runs ONE V+ICR to take the
   count to zero, and stores the REFILLED word with SX over IBN1 --
   where it is then EXECUTED. IBM70's word is not an index word at
   all: it is "NOP,0" followed by "BD,IBN3", two valid instructions,
   which is what the deck means by "IBN1 SHOULD NOW BE TWO VALID OP".
   The refill has to deliver that word bit for bit, because the machine
   runs it. The second test is the complementary case -- a V+ICR whose
   count does NOT reach zero -- and checks value, count and refill
   through three SEPARATE manufactured branches rather than one
   combined comparison.

   AND IT IS A STORE-CLOSE-TO-FETCH TEST AT DISTANCE TWO, which the
   deck says out loud: the SX is followed by "NOP,0" annotated "SPACE
   FOR STORE CLOSE TO" and "CNOP,0" annotated "INSTRUCT FETCH
   INTERLOCK" -- two half-words between the store and the instruction
   it modifies. Every other self-modifying chain in these decks stores
   many instructions ahead of its target. It passed on the first run,
   so the model's store-to-fetch forwarding is right at that distance;
   worth knowing which mechanism to look at first if it ever stops
   passing, because a fetch-interlock failure here would look exactly
   like an index-arithmetic bug.

     CLOSED   SR            -- settled with the one program run the
                            previous version of this entry said had not
                            been spent. Storing an ALL-ONES refill
                            halts the block.

   AND SR'S FIRST RESULT WAS THE WRONG-DIRECTION ERROR A THIRD TIME,
   which is enough repetitions to state the rule properly. The check
   after SR is `BZXVZ,SERS`, and the encodings settle what that means:
   IBOX-2's BXVZ prints 1304.31 42 while this prints 1304.31 40 -- same
   target, different condition bit -- so BZXVZ branches when XVZ is
   ZERO, i.e. when the value is NOT zero. The block therefore EXPECTS
   the value to be zero after SR and LX, and "SR stores a zeroed
   refill" produces exactly the expected state. It could not fail.

   THE RULE: AN INJECTION MUST MOVE THE MODEL AWAY FROM WHAT THE BLOCK
   ASSERTS, AND THE ONLY RELIABLE WAY TO KNOW WHICH WAY THAT IS, IS TO
   READ THE BRANCH -- not the mnemonic's name, not the comment beside
   it, the CONDITION BIT in its printed encoding. Three times in this
   session an injection was chosen from what the operation does rather
   than from what the check asserts, and all three times it passed and
   looked like blindness. The listing prints the condition; use it.

   That is the honest shape of it: three closed, seven measured open.

   IT IS TRANSCRIBED AND IT DISCRIMINATES -- but the first round of
   injections said it did not, and the error was mine in two distinct
   ways worth separating.

   TEST 5E and 5F run and pass; thirty-nine rows verified against
   pp.150, 153 and 191 on the first attempt, from a third tape,
   including the V+ICR and V-I progressive forms.

   THEN THREE INJECTIONS ALL PASSED, which looked like the block being
   blind. It was not:

     (1) WRONG DIRECTION. I injected "KC compares always EQUAL". The
         block's check is BZXE,SERS -- halt if NOT equal -- so it
         ASSERTS equality, and an injection that forces equality can
         only make it pass harder. Injecting CmpHigh instead halts it
         at once.
     (2) WRONG ARM. I injected the ImmIndex V-I arm (4'b1101). But
         `L(V-I)(BU,64,8), 1.0($X1)` is a VFL instruction with a
         progressive-index MODIFIER; it goes through the shared
         progressiveIndex() function, not the direct V-I opcode at all.
         Patching progressiveIndex halts the block immediately.

   A CONTROL SETTLED IT. Forcing XE permanently off -- which any
   working BZXE check must notice -- halts the block, proving the
   checks are live before any conclusion was drawn about them. That
   control should have been the FIRST injection, not the fourth: when
   several injections pass together, the cheapest explanation to
   eliminate is that the harness is not testing anything.

   AND THE SECOND ERROR CORRECTS THE ENTRY BELOW. The nine-way
   measurement listed "V-I" as unreachable, and this block does not
   reach it either -- the mnemonic in the listing is a VFL MODIFIER
   spelled the same way as the direct-index opcode. Two different
   machine facilities share one spelling, and a coverage list keyed on
   spelling will confuse them. That is the grep lesson again, one level
   deeper: matching the string correctly is not enough when the same
   string names two things.

   THE BLOCK THAT CLOSES THREE OF THE NINE IS FOUND AND SCOUTED:
   jb_ax4b IBOX-4 p.150, "TEST 5E, CHK PROG IX V+ICR" and "TEST 5F,
   CHK PROG IX V-I", at 011214.00 onward. It uses KC, SR and V-I --
   three of the nine measured gaps -- in a straight line with per-check
   SIC/BZXE pairs and NO SVA, so it is runnable as it stands.

   Its shape, per test:

     LX,$X1,I48XW6                     load the progressive control word
     L(V+ICR)(BU,64,8), 1.0($X1)       a VFL load with progressive index
     LX,$X2,$R  /  KV,$X2,I48K25       did it fetch the right operand
     KV,$X1,I48K28                     did it modify the value correctly
     KC,$X1,BIT17                      did it modify the COUNT correctly
     SR,$X1,$X1  /  LX,$X1,$X1         did it refill correctly
                                       (checked with BZXVZ)

   TEST 5F is the same with V-I instead of V+ICR.

   CONSTANTS ALREADY READ OFF pp.153-154, so the transcription does not
   need the page hunt again:

     I48K25  011352  XW,(8)123456.70          123456.70 00 000000.00 00
     I48K26  011353  XW,(8)765432.10          765432.10 00 000000.00 00
     I48K27  011354  XW,(8)123456.70          123456.70 00 000000.00 00
     I48K28  011355  XW,I48K26,1,0            11353.00 00 000020.00 00
     I48XW6  011366  XW,I48K25,1,I48K28       11352.00 00 000020.22 ED
     I48XW7  011367  XW,I48K27,1,0            11354.00 00 000020.00 00
     I48DMP  011373  XW,0,0,0                 0.00 00 000000.00 00

   STILL TO FIND: BIT17 at 013075, which the KC check compares against
   -- a different constant block from the 148-series, and the only
   piece missing. ibox-4's BIT0M..BIT23M (negative value words) are on
   p.154 at 011374-011423 if they turn out to be wanted too.

   AND A STRUCTURAL FACT FROM docs/archival_inventory.md WORTH
   PROMOTING, because it explains why ibox-2 worked and sets the price
   of the other tapes: IBOX-3, IBOX-4 AND IBOX-5 USE SVA as a
   self-modifying-code mechanism, patching operand and address fields
   into scratch instruction templates before falling through to execute
   them. SVA was `setOpInvalid` in the model WHEN THIS WAS WRITTEN, so
   those three tapes were only usable in slices chosen to avoid it --
   p.150's block is one such slice. It is implemented now, with all
   three address widths driven by routine 1222 (see the SVA entry
   above), so that price has been paid. Appendix A already specifies it ("replace the address field,
   18/19/24 bits per the target op's class, of the instruction at the
   effective address with bits 0-17/18/23 of J's value field"), and
   StretchDecode already classifies instructions well enough to pick
   the width. IBOX-5's routine 1262 needs EX/EXIC as well, which has no
   decode tag at all -- a larger job.

   AND THEN THE CANDIDATES WERE MEASURED, ALL OF THEM, IN ONE SUITE RUN.
   The entry below ends by saying each candidate needs its own
   injection before it justifies a transcription, and that this costs
   one suite run apiece -- eleven runs. It does not. BREAK THEM ALL AT
   ONCE: if the suite still passes, no test detected any of the
   changes, and for faults sitting in disjoint operation arms that
   settles every one of them together.

   Nine implemented candidates were broken simultaneously:

     SC      stores a zeroed count field
     KC      compares always equal
     C+I     ignores its immediate
     C-I     ignores its immediate
     V-I     (with V-IC, V-ICR) subtracts nothing
     KCI     compares always equal
     LR      loads a zeroed half-word
     V+CR    never refills

   ALL 256 SECTIONS PASSED. Every one of those nine is genuinely
   unreachable by anything transcribed -- measured now, not inferred
   from a grep, and the distinction matters because the same list built
   by grep had seven wrong entries an hour earlier.

   (The other two candidates, RNX and SVA, together with LVE and LVS,
   are `setOpInvalid` in the model -- deliberately out of scope. They
   cannot be "broken" because there is nothing there; they would need
   implementing before they could be tested, which is a different kind
   of work and should not sit in the same list.)

   THE TECHNIQUE IS WORTH THE NAME. A combined injection answers N
   coverage questions in one run when the expected answer is "none of
   these is covered", which is the common case for a candidate list.
   If it FAILS, bisect; if it passes, every member is settled. Nine
   answers for the price of one is the difference between a measurement
   worth doing and one that gets skipped.

   WHAT IT MAKES WORTH TRANSCRIBING. Nine measured gaps, all in index
   arithmetic, and the IBOX-2 tape is an index-arithmetic diagnostic.
   Its KV/KVI check is already transcribed; a KC/KCI counterpart is the
   obvious next block and now has a measurement behind it rather than a
   guess.

   A COVERAGE TABLE THAT LIED, AND WHAT IT TEACHES. Choosing the next
   block by page order had run out -- p.16 simply repeats the KV/KVI
   pattern for BIT3, and more of the same shape is worth little -- so I
   built a table instead: grep every index-arithmetic mnemonic across
   the programs and take the ones with a count of zero. It reported
   V+, V+C, V+CR, V+I, V-I, C+I and C-I all at ZERO, alongside KC, KCI,
   LR, RNX and SVA.

   Seven of those twelve were wrong. The pattern was
   `(^|[[:space:]])V+[(,]` and `+` IS A REGEX QUANTIFIER: `V+` matches
   one or more V, never the mnemonic. Every operation whose name
   contains + or - read as untested.

   THE MEASUREMENT CAUGHT IT. Before transcribing anything I injected
   the fault the supposedly-missing coverage would catch -- direct
   index V+ adding zero instead of its operand -- and SIX SECTIONS
   FAILED: the look-ahead timing loop (whose name is literally
   "L/+/ST/V+/CB loop") and Problem 2.2 Method 1, a historical program
   from the Programming Examples manual. V+ was never untested; it was
   untested-by-grep.

   THE RULE: GREP IS NOT A COVERAGE MEASURE, AN INJECTION IS. A grep
   over source text answers "does this string appear", which is a
   question about spelling. Whether a model path is reachable is a
   question about execution and only an injection answers it. The table
   is worth keeping as a CANDIDATE LIST -- it is cheap and it narrows
   the search -- but every candidate needs one injection before it
   justifies a transcription, and that injection costs one suite run.

   Corrected with fixed-string matching, the candidates now are KC,
   KCI, LR, RNX, SVA, V+C, V+CR, V-I, C+I, C-I and SC. Each is a
   CANDIDATE, not a gap; LC's count of 941 in the same table is a false
   positive the other way (it matches inside BLC and $LC), which is the
   same lesson from the opposite direction.

   RE-SCREENED 2026-09-14, AND THE CORRECTED LIST ABOVE WAS WRONG IN
   THREE DIFFERENT WAYS. The screen this entry asked for is: take the
   mnemonic token before the comma and test it for MEMBERSHIP in
   opcodes.py's own DIR_INDEX_CODES / IMM_INDEX_CODES, so `+` is never
   a quantifier and BLC/$LC cannot match LC. (That screen gives LC = 2
   where the broken one gave 941, which is the cleanest evidence it is
   now right.) Run against the 140 programs run_tests.sh actually
   references, the modeled index operations at ZERO are:

     V+C, V+CR (direct)   LVNI, LRI, KVNI, V+IC, V-IC, V-ICR (immediate)

   Against the eleven above: eight (KC, KCI, LR, SVA, V-I, C+I, C-I,
   SC) are now nonzero because they were transcribed -- ordinary
   staleness. RNX was never a candidate: it is `setOpInvalid`, like
   V-/V-C/V-CR, and an UNIMPLEMENTED operation is not a coverage gap,
   it is a different row of the table entirely. And six of the eight
   found now -- LVNI, LRI, KVNI, V+IC, V-IC, V-ICR -- were OMITTED
   outright, because the old screen's operation list never reached
   them. That is the one worth remembering: "the corrected list" read
   as complete and was not, and nothing about a list of gaps tells you
   what it failed to look at.

   THE RULE ABOVE STILL BINDS, and for a reason the screen cannot fix:
   zero occurrences means not WRITTEN, not not EXECUTED, and these
   decks MANUFACTURE instructions at runtime by storing into
   instruction fields -- SV into a branch, SVA into an address. A
   static screen structurally cannot see an operation built that way.
   So the eight are candidates until one combined poison run says
   otherwise: green confirms all eight at once, and any failure names
   an operation assembled at runtime, which would be the better find.

   RUN, AND ALL EIGHT CONFIRMED. Poisoning V+C and V+CR (count
   decremented twice), LVNI (wrong value), LRI (wrong refill), KVNI
   (wrong compare) and V+IC, V-IC, V-ICR (count decremented twice)
   ALL AT ONCE left 277 sections passing. The shared arms were
   corrupted under a code test so the tested member of each group --
   V+, V+I, V+ICR, V-I -- was spared, which is what makes one run
   attributable: the prediction was "nothing fails", and nothing did.

   THE CONFIRMED GAP LIST, then, is eight operations:

     direct index   V+C, V+CR
     immediate      LVNI, LRI, KVNI, V+IC, V-IC, V-ICR

   V-IC, V-ICR AND LRI ARE CLOSED (ibox1_vic_chain, ja_ax1a pp.36-37
   routine IBP14A-IBP29; ibox1_vicr_chain, p.37 routine IBP30-IBP53;
   ibox3_lri, jb_ax3a pp.210-212 routine 1230 blocks I3021-I3027).
   AND THE SCREEN GENERALISES, BUT MOST OF WHAT IT FLAGS IS NOT A GAP.
   Run over the WHOLE opcode space rather than index arithmetic alone
   (FP_CODES, VFL_INT_CODES, CB_CODES, BB_CODES, UNCOND_BRANCH_CODES,
   MISC_CODES, IO_OP and the two index tables), 31 of 116 mnemonics
   come out at zero. Sorted by what zero actually MEANS:

     FP 0/29, CB 0/16, immediate index 0/15   genuinely covered
     VFL int      10/24   UNIMPLEMENTED -- vflIntOp has arms for only
                          L, ST, +, M+ and K; the rest are setOpInvalid
     I/O          11/11   out of scope
     direct index  2/16   LVE, RNX -- unimplemented
     misc          4/ 5   EX, EXIC unimplemented; R and RCZ IMPLEMENTED
                          (EX has since been implemented, 2026-09-25;
                           this screen's numbers are as of its own run)
     BB            3/ 8   SCREEN ARTIFACT, see below

   TWO SYSTEMATIC FLAWS THE INDEX RUN NEVER EXPOSED, both worth
   knowing before this screen is trusted again:

   (a) FP AND VFL SHARE MNEMONICS -- +, K, *, /, LWF, SRD, LFT, *+,
       +MG, M+MG are all in both tables, and the two are distinguished
       by the data description, not by the name. Merging them into one
       namespace makes an FP program's "+" count as covering VFL's.
       The VFL row above is only readable because the ten that came out
       zero happen to be the VFL-ONLY names.

   (b) HAND-WRITTEN BSV TESTBENCHES ARE NOT STRAP PROGRAMS. BZB1,
       BZBN and BZBZ read as zero while StretchBBTb and its siblings
       drive them through fifteen suite entries. A screen over
       decks/ cannot see them at all.

   AND THE REAL LESSON: THE INDEX-ARITHMETIC LIST WAS UNUSUAL. Index
   arithmetic is essentially fully implemented, so "zero occurrences"
   meant a real coverage gap eight times out of eight. Everywhere else
   zero mostly means NOT IMPLEMENTED, which is a different row of the
   table -- exactly the distinction the RNX correction above records.
   Before treating a zero as a gap, check that the operation has an
   execute arm and not a setOpInvalid.

   TWO NEW GAPS DO SURVIVE THAT FILTER: R (Refill, unconditional) and
   RCZ (Refill on Count Zero), both implemented in execute()'s
   BranchOrMisc arm and both at zero. CONFIRMED BY INJECTION: with the
   refilled index word corrupted in both arms, all 293 sections still
   pass. Note the result is specifically about the R and RCZ
   INSTRUCTIONS -- the refill FIELD is round-tripped by CB/CBR and the
   PAU programs, which is a different path.

   AND THEY ARE SCOUTED. ja_ax1a's routine list does not name them, but
   I-BOX 4's does: jb_ax4b p.2, routine 1238, "Checks R and RCZ from
   all three memories where legal". The routine starts at p.57 --
   "----1238---REFILL AND REFILL IF COUNT ZERO", entry I38 at
   005277.00 -- and runs to 005450.00 across pp.57-62. Its own header
   sets out three tests:

     TEST 1  basic control and the X TO W TRANSFER, which it checks BIT
             BY BIT because that path "has not been previously checked"
             (the refill data itself it does not re-check, on the
             grounds that those paths already were)
     TEST 2  six cases of addressing, AND NOPING IF RF IS FROM 1 TO 15
     TEST 3  RCZ, zero gating

   Later pages sweep the refill address over powers of two, checking
   that the refill came from location 20 and not from 1, 2, 4, 10, 40,
   100 ... 20000 -- the error text is "REFILLED X15 FROM LOCN 40
   INSTEAD OF LOCN 20". Test 1 closes R, test 3 closes RCZ.

   AND A MODEL BUG, which scouting the block turned up before a line of
   it was transcribed. R AND RCZ TAKE THEIR OPERAND FROM THE WRONG
   FIELD. Two independent sources agree on the right one:

     - This document's own spec entry for R/RCZ (Ref. Manual p.26,
       below) says the instruction replaces "the full word at THE
       EFFECTIVE ADDRESS's word with the word at THAT index word's
       REFILL field".
     - The listing encodes it that way. jb_ax4b p.58 has "R,$X15"
       assembling to 37.02 00: the ADDRESS field holds 037, which is
       word 31 -- index register 15 -- and the idx field is 0.

   execute()'s arm instead does `st.readIndex(bm.idx)` and writes back
   to `idxWriteReg = bm.idx`. But bm.idx is hw[3:0], IBM bits 28-31 --
   the register that MODIFIES the address, which is a different thing
   entirely, and which Z in the same case statement correctly feeds
   through effAddr24. So on "R,$X15" this model refills index register
   0 from index register 0's refill field and never touches $X15.

   MEASURED AND FIXED, and in that order. The first check of routine
   1238's test 1 is transcribed (ibox4_refill, p.58, 005303.00-
   005313.00); against the unfixed arm it halted at SERS with
   SEN = 005313.00 -- its own first check, "REFILLED X15 FROM LOCN 1
   INSTEAD OF LOCN 20" -- and it passes with the arm corrected to use
   the effective address. The fix landed WITH its test, which is why
   the bug was recorded and left alone when it was only a reading: a
   correction with no test behind it is the same mistake the SVA width
   change nearly was.

   SCOPE THE FIX KEEPS, stated rather than hidden. An index word held
   OUTSIDE index core storage needs two SEQUENTIAL reads -- the word at
   the effective address, then the word its refill field names -- which
   is the shape V+CR already has and this arm does not. That case is
   left setOpInvalid. Routine 1238 checks R and RCZ "from all three
   memories", so the rest of it is what should drive the general form.

   RCZ IS CLOSED TOO (ibox4_rcz, p.66, test 3's first check, six
   half-words): I38K1 is an index word whose COUNT IS ZERO and whose
   refill names I38XW3, so the single RCZ must fire and KV compares.
   With RCZ made never to refill it halts at SERS with SEN =
   005551.00, the deck's own "RCZ FAILS TO REFILL WHEN CT ZERO".

   AND WHY THAT BLOCK COULD NOT HAVE FOUND THE OPERAND BUG, which is
   the point worth keeping. For "RCZ,$X0" the effective address and the
   idx field COINCIDE -- it addresses word 020 = word 16 = index
   register 0, and its idx field is also 0 -- so the old, wrong arm
   would have passed it by luck. Test 1's "R,$X15" addresses word 037 =
   word 31 with idx = 0, where the two differ, and that is the one that
   halted. A BLOCK ONLY DISCRIMINATES WHERE ITS OPERANDS MAKE THE WRONG
   ANSWER DIFFERENT FROM THE RIGHT ONE; two blocks can exercise the
   same corrected code and only one of them ever be able to catch the
   fault. Both suite comments say so, because a reader taking ibox4_rcz
   as evidence for the operand semantics would be taking a coincidence.

   WHAT REMAINS OF ROUTINE 1238, with what is known about each:

   TEST 1'S REFILL-ADDRESS SWEEP (pp.58-62) -- checks the refill came
   from location 020 and not from 0, 1, 2, 4, 10, 40 ... 20000. Large
   and mechanical; the first check is already taken as ibox4_refill.

   TEST 2 CASES 2C AND 2D -- operand in index core storage, so they
   take the ONE-read path ibox4_refill already drives and pass under
   either implementation. Low value; take them only for completeness.

   TEST 2 CASES 2E AND 2F -- "OP ADR IS IM": the operand is INTERNAL
   MEMORY, reached by a VFL load into the accumulator, and R then
   refills word 9 ($R) in place. That would exercise the two-read form
   with a SPECIAL REGISTER as the operand, which nothing else does. The
   catch is that it depends on the model's VFL L placing the loaded
   word exactly in $R, which is a separate question from the refill
   arm; settle that first or the result will not mean what it looks
   like.

   TEST 3'S ZERO-GATING LOOP -- NOW CLOSED (ibox4_rcz_zerogate), and
   the open question below resolved exactly where it said to look. The
   suspect named first was right: LC takes h[31:14], the top 18 bits of
   the addressed HALF-WORD, not an index word's count field. So
   stepping $X14 through BIT0 ... BIT17 loads counts 2^17 ... 2^0 --
   EVERY ONE of the 18 count bits, one per pass -- and RCZ must refill
   for none of them. That is what "zero gating" means. Measured: with
   RCZ's zero test narrowed to the low 8 bits, 2^17 misreads as zero and
   the run halts at 005732.00, entry 0 of the routine's error table,
   which names the missed bit.

   AND IT FOUND A FOURTH MODEL BUG. The loop does C-I then BXCZ back
   to back, so the branch reads XCZ from the C-I -- and C-I did not set
   the index result indicators. Every DIRECT index load (LV/LC/LR)
   already set them; six IMMEDIATE arms (LVI, LVNI, LCI, LRI, C+I, C-I)
   did not. Without the fix the loop never terminates: a step cap
   spinning at 005553.40. C-I was fixed first, because the deck drove
   it.

   AND THEN THE MANUAL SETTLED THE REST, which changes what "no test
   drives it" should mean. Ref. Manual p.25, directly under C-I:
   "The index flag and index result indicators are set in ALL OF THE
   PRECEDING immediate index arithmetic operations. The index
   comparison indicators are not changed." That sentence names LVI,
   LVNI, LCI, LRI and C+I outright, so their omission is a stated
   defect rather than a suspicion, and they are now fixed on its
   authority. p.24 says the same for the direct side, and adds for KV
   and KC -- and p.25 again for KVI, KVNI and KCI -- that "the
   index-flag and index-comparison indicators are set". The shared
   compare helper set only XL/XE/XH, so ALL FIVE compares left XF
   stale; it now takes the index word and sets XF from its flag.

   THE DISTINCTION WORTH KEEPING. Leaving a suspected gap alone for
   want of a test is right when the gap is INFERRED -- the SVA width
   change was derived, and a green suite could not tell it from the
   old rule. It is not right when the primary source STATES the
   behaviour for the named operations. Then the suite run's job is
   narrower: to show nothing already depends on the omission. It says
   nothing positive about the fix.

   AND THEN ALL SIX GOT WITNESSES. C-I had the deck's (routine 1238
   test 3). LVI got one by accident, from the I/O test's
   whole-indicator-word check, once that check was corrected. For the
   other four there is NO DECK WITNESS TO FIND, and that is a fact
   about the diagnostics' style worth recording: they verify a count or
   value by COMPARING it and branching on the COMPARISON indicators,
   never on the operation's own RESULT indicators. jb_ax4b routine
   1236, a whole routine titled "Checks C+I and C-I", is C+I then KC
   then BXE throughout. So decks/index_result_indicators.strap is
   hand-written -- manual-derived, not deck-derived, which is the
   weaker of the two standards in this suite, and it says so in its own
   header. Each of the four halts on its own failure line under its own
   injection, so they are four independent tests.

   XF IS NOW PINNED, by the block that paragraph named. ja_ax1a
   pp.24-25's "BRANCH ON I BOX INDICATORS" is transcribed whole as
   decks/ibox1_bind.strap -- all five groups, XF, XCZ, XVLZ, XVZ and
   XVGZ, which is every indicator an index load sets,
   004023.00-004061.40, 70 checks (14 label addresses against the
   addresses the page prints beside them, 56 rows of machine code), all
   green on the first assembly. It also pins the BRANCH-AND-ZERO CLEAR,
   which nothing had exercised: the mnemonic grammar is a leading Z for
   "branch if the bit is OFF" and a trailing Z for "turn the bit off
   after testing", and each group walks its indicator through both
   polarities before clearing it with the doubled form.

   Four injections, each halting at the line whose own comment names
   that exact failure: LX setting no indicators -> IBIN1 (004023.40,
   "hang up if bit off"); the trailing-Z clear disabled -> IBIN4
   (004025.40, "hang up if bit on"); XVZ never set -> IBIN22
   (004044.40, "hang up if bit off"); XVGZ never set -> IBIN29
   (004053.40, "hang up if bit off"). The deck diagnoses itself, which
   is what transcription buys over a hand-written vector -- the halt
   address IS the diagnosis, written in 1960.

   AND A FIFTH INJECTION THAT PASSED, which is worth more than the four
   that failed. Setting all five UNCONDITIONALLY TO 1 on every index
   load passes the entire routine -- re-measured after the XVGZ group
   was added, since the program had changed and the old measurement was
   about the old program. Every group checks
   its indicator ON, and the only OFF any of them checks is the one the
   trailing-Z CLEAR produces -- never an indicator off because its
   condition is false. So the block pins that each indicator can be
   turned on by the right load and turned off by the trailing Z, and
   nothing whatever about the conditions being discriminating.

   THAT WAS AN OPEN COVERAGE HOLE, and decks/index_indicators_off.strap
   now closes it. Nothing in the suite pinned the OFF-state of XF, XCZ,
   XVLZ, XVZ or XVGZ. index_result_indicators.strap does not close it -- every
   check in it is Z,$IND then the operation then a branch-IF-ON, so the
   same unconditional injection passes it too; that was run, not
   assumed. The compares are a weaker disclaimer than first written:
   they go through setIndexCmpIndicatorsF, which that injection does
   not touch and which DOES set XF from the flag, so the compare path's
   XF is uncovered either way rather than complementary.

   The p.25 "RESTART OF ROUTINE" sections were read to see whether
   either closes it, and neither does. The first turned out to be a
   FIFTH GROUP of the same routine -- XVGZ, IBIN29-IBIN34, off a third
   seed word IBXWZ2 XW,1,1,0,0 -- and is now transcribed, the same
   ON-only shape. The second, IBIN35 onward, is a DIFFERENT MECHANISM
   and is now transcribed whole as decks/ibox1_bind_ind.strap
   (IBIN35-IBIN55, pp.25-26, 55 checks): three blocks -- XL, XE, XH --
   ending where "COMPARE VALUE %KV%" begins. Each does LX to zero, LV
   of a single bit, then SV,$X1,$IND+.32 storing straight into the
   INDICATOR REGISTER, with BZ/B/BZ..Z over it, because XL, XE and XH
   are COMPARISON indicators and no index load touches them. One
   constant changes between the three: value bit 20, 21, 22 ->
   indicator bit 52, 53, 54. It does not close the off-state hole;
   index_indicators_off.strap does.

   IT FOUND A REAL GAP, fail-first. st.writeWord(11) was a deliberate
   no-op (README "Scope": the execute stage owns the single
   per-instruction write to `indicators`, and a plain register cannot
   take two independent writes in one rule), so the block hung at
   IBIN36 -- 004063.40, the deck's own "hang up if bit off" -- which is
   the line predicted from reading the storage path BEFORE anything was
   changed. Locating the fault before fixing it is what makes the pass
   afterwards mean something. The fix folds the half-word into the
   `ind` value that single write already uses, the same technique the
   BB arm adopted for one bit; all four index half-word stores (SV, SC,
   SR, SVA) go through it, not only the witnessed one, because leaving
   the other three silently wrong is the failure mode this suite exists
   to catch.

   TRANSCRIBING ALL THREE EARNS ITS KEEP, measured: a fold that keeps
   only indicator bit 52 passes the XL block and halts at IBIN43
   (004073.40), the XE block's first check. Three blocks pin the
   store's bit PLACEMENT; one pins only its existence.

   ANOTHER LOW-RESOLUTION MISREAD, and this time the ENCODING PATTERN
   caught it before the page did. Five XH rows read as ...72/...32 at a
   small crop and are ...73/...33; the assembler disagreed and was
   right. The structural reason to believe it: bits 19-23 carry the
   indicator address and the op byte's high bit splits each pair, so
   XCZ/XVLZ = 24, XVZ/XVGZ = 25, XL/XE = 26, and XH must be 27 -- an XH
   sharing 26 would make BZXH and BZXL the same instruction. A
   transcription disagreeing with a model that has been right about the
   other six cases is a reason to re-render, not to edit the model.

   HOW THE HOLE WAS CLOSED, and why the program is the weaker kind.
   The deck has no block that checks an index indicator OFF because its
   condition is false, so index_indicators_off.strap is HAND-WRITTEN
   from p.24 -- an index load sets the flag and result indicators FROM
   THE LOADED WORD, which makes all five ASSIGNED, so a load must clear
   the ones whose condition is false. It uses the deck's own three seed
   constants (IBXWZO, IBXWZ2, IBXWZ1), which walk the value negative,
   positive and zero, and it orders them so that EVERY off-check
   follows an on-state -- each one therefore tests clearing, not mere
   absence.

   Two injections, failing at different lines, each where the semantics
   predict: all five forced ON halts at 002202.00 (BXVZ,$, the first
   off-check), and "sets but never clears" -- OR the new indicators
   into the old instead of assigning -- halts at 002203.40 (BXF,$, the
   first clear-check, after the second load). The first of those is
   exactly the injection that passes ibox1_bind.strap and
   index_result_indicators.strap, so this program is its control.

   THAT HOLE PROMPTED A SEARCH FOR THE SAME SHAPE ELSEWHERE, and
   tests/audit_indicator_coverage.py is it: which indicators does the
   model WRITE that no program ever NAMES? Static, one second, wired
   into the suite as a RATCHET so a new indicator write with nothing
   looking at it fails rather than landing silently.

   THE AUDIT NEEDED AUDITING, THREE TIMES, and that is the part worth
   keeping. Version one reported 29 gaps. Nearly all were its own blind
   spots -- mechanisms programs use that I had not accounted for:

     - ZM came back untested, and this document already said F214D6 was
       its first test anywhere. Programs test indicators with BRANCH ON
       BIT against word 11 (BZB, 11.33, $+2.0), the indicator register
       as ordinary storage, not only with B<ind> mnemonics.
     - NM came back untested, and F219 turns noisy mode on with
       BB1, $NM, $+1.0. The $<IND> symbol resolves to word 11, that bit.
     - Comments name indicators constantly, so prose counted as
       coverage until they were stripped.

   Each correction shrank the list. An audit that has not been audited
   is a claim, not a measurement -- and the thing that caught all three
   was checking its output against what this document and the programs
   already recorded, rather than believing the tool.

   WHAT SURVIVED: exactly two, and both are real.

     OP (bit 15, "Operation Code Invalid") -- setOpInvalid, 24 sites.
       bsv/README.md claims decoded-but-unexecuted instructions "set
       indicator 15, OP, and no-op, matching real-machine behavior for
       a suppressed instruction". NEITHER HALF of that claim is checked
       anywhere.
     AD (bit 16, "Address Invalid") -- set on a branch whose target is
       inside special storage (ha < 32, StretchExecute ~2900) and on an
       FP operand address that is not installed (~3003). Both reachable,
       neither exercised.

   Those are the next two things to pin. Note what the audit is NOT: it
   is a REFERENCE audit, not a discrimination audit. It answers "does
   any program mention this indicator", never "would any program notice
   if it were wrong" -- XF was mentioned by several and pinned by none
   until ibox1_bind.strap. A hit means look closer, not covered.

   BOTH ARE NOW PINNED by decks/op_ad_indicators.strap, so KNOWN_GAP
   is empty and the ratchet holds at "every indicator the model writes
   (35) is named by at least one program". Hand-written from the manual
   and from the README's own claim -- the weaker standard -- because no
   deck block transcribed so far reaches either bit.

   BOTH POLARITIES, which is now the standing pattern for an indicator
   test: each bit is checked OFF after an ordinary instruction FIRST,
   and only then ON after the offending one. OP and AD are set-only in
   the model -- nothing clears either -- so the off-check has to come
   first to mean anything.

   Three injections, three distinct halts, all predicted:
     OP never set   -> 002305.40, the BZB,$OP,$ after LVE
     AD never set   -> 002311.00, the BZB,$AD,$ after the off-core load
     both forced ON -> 002300.40, the FIRST off-check, after an
                       ordinary LX
   The last is the analogue of the injection that passed everywhere
   before index_indicators_off existed. Here it fails.

   A REAL INTERACTION FOUND BY THE AD CASE, worth recording because
   nothing else in the suite reaches it. The program makes StretchCore
   print "E-box instruction at 2449 executed at preparation
   (classification mismatch)". That is neither a defect nor noise. The
   core prepares an operand-fetching E-box instruction by running
   execute() with no operand and expecting it to BAIL OUT with the
   address it wants -- a probe that is side-effect-free precisely
   because the instruction cannot finish without its operand. The AD
   guard skips the operand read entirely, so the instruction COMPLETES
   inside the probe. The core detects exactly that case, says so, and
   commits the probe as the execution, which is why AD ends up set and
   the accumulator untouched. The classification cannot know in
   advance, because AD depends on the effective address, which is not
   known until execute computes it. Left as is, with the message
   documented in run_tests.sh as expected on this path.

   AD's SECOND TRIGGER needed a SECOND PROGRAM, and the reason is worth
   keeping. decks/ad_sic_indicator.strap covers SIC storing below
   19-bit address 16.0 -- Reference Manual p.42, "the instruction
   counter may be stored in any available location with 19-bit address
   16.0 or above", below which AD is set and NOTHING IS STORED. It
   cannot live in op_ad_indicators.strap because AD IS SET-ONLY:
   nothing in the model clears it, and BRANCH ON BIT cannot either --
   p.41 only lets BB change indicator positions 20-63, and AD is bit
   16. A second AD case appended to the first program would find AD
   already on and its on-check would prove nothing. A fresh program is
   what makes the check discriminating, the same reason the off-checks
   come first.

   THE ONE-BIT TRICK, reusable: $FT is word 14, the Factor register --
   below 16.0, freely writable, no side effects. Set its bit 0 with
   BB1, aim the SIC at it, and since SIC stores the counter into bits
   0-18 of the target half-word and the counter's top bit is 0 at these
   addresses, a store that actually happened CLEARS that bit. One BZB
   then separates "nothing stored" from "something was" -- no compare,
   no second constant, no expected-value table.

   BOTH HALVES HAD TO BE MEASURED SEPARATELY, because one injection
   cannot separate them: dropping the ha < 32 test both skips AD AND
   performs the store, so it only ever proves whichever check comes
   first. The second needed a mutation that sets AD and stores anyway.

     AD never set                  -> 002404.00, the BZB,$AD,$
     AD set but the store happens  -> 002405.00, the BZB,$FT,$

   AND ONE INJECTION THAT PASSED, which is a fact about the model, not
   about the program. Relaxing the READ-bail guard from
   "o.taken && ha >= 32" to "ha >= 0" -- so a SIC below 16.0 goes and
   fetches its target word before discarding it -- changes nothing
   observable, because the AD branch downstream suppresses the store
   regardless. That guard is an OPTIMISATION, not a correctness
   requirement: it avoids a pointless read of a special register. Worth
   recording before someone simplifies it and expects a test to notice.

   THE GENERAL SHAPE, now seen enough times to name it: when one
   mutation disables two behaviours at once, a single test can only
   witness the first. Either order the checks so the one you care about
   comes first, or build a mutation that breaks exactly one. Reporting
   "the injection fired" without asking WHICH check caught it is how a
   half-tested pair looks fully tested.

   THE SAME AUDIT ONE LEVEL UP found a real model bug.
   tests/audit_opcode_coverage.py asks which OPERATIONS STRAP can emit
   that no program uses -- 22 of 116 -- and the first run turned up BR.

   BR IS "BRANCH RELATIVE", NOT A SPELLING OF B. bsv/README.md listed
   it among the implemented unconditional branches and the model
   executed it as an ABSOLUTE branch identical to B. Two primary
   sources contradict that:

     X22-6533 pocket card, UNCONDITIONAL BRANCHING: B = 010000000,
     BR = 011000000 -- a different operation code -- named "Branch
     Relative".

     Reference Manual p.42: "A simple storage of the instruction
     counter without branching action is accomplished by STORE
     INSTRUCTION COUNTER IF BRANCH RELATIVE with a branch address of
     0." An address of 0 producing NO BRANCHING ACTION is only possible
     if the address is a displacement. Under the absolute reading it
     would have branched to 0.0 -- which p.39 separately calls an
     invalid branching address ("the addresses between 0.0 and 31.32
     are invalid branching addresses"), so the old behaviour was wrong
     twice over.

   NOT IMPLEMENTED, DELIBERATELY. BR now sets OP and does not branch,
   pinned by decks/br_unimplemented.strap. The base is almost
   certainly the stepped instruction counter -- p.39: "after an
   instruction is fetched, but before its execution, the instruction
   counter contents are stepped in ordinary fashion... prior to any
   attempt to replace the instruction counter contents", so the counter
   already holds the fall-through and fall-through + 0 is exactly "no
   branching action" -- but whether the displacement is SIGNED and in
   what UNITS is not established by anything read so far. Implementing
   it would be a guess dressed as a fix. A silent wrong answer became a
   visible unimplemented one, which is the honest intermediate state.

   THE FIX HAD TO BE MADE TWICE, and only the test caught it. The first
   edit set OP in evalBranch's BranchOrMisc arm; the program still
   failed, at "hang up if OP off", because execute()'s own BranchOrMisc
   arm keeps o.taken and o.target and DISCARDS o.ind. (The SIC arm does
   propagate o.ind, so a SIC-prefixed BR was covered by the first edit
   alone.) Writing the test before the fix is what turned a silently
   ineffective edit into a visible failure -- the same fail-first
   discipline that located the AD gap, applied to my own change rather
   than to the model.

   A USEFUL BY-PRODUCT: the run confirmed that Z,$IND really does clear
   the indicators, through the same word-11 fold, which several
   hand-written programs rely on and none had established.

   OF THE UNUSED MNEMONICS, 15 are documented scope limits reaching
   setOpInvalid -- only five VFL integer arms exist (L, ST, +, M+, K),
   which accounts for the ten compare/convert codes. The rest were the
   actionable list, and it has shrunk twice since.

   BZB1/BZBN/BZBZ are now driven by decks/bb_branch_if_off.strap.
   bb_branch_on_bit and bb_indicator drive the branch-IF-ON half of the
   family; the branch-IF-OFF forms that also CHANGE the bit had no
   coverage at all. The rule the block really pins is p.41's "WHETHER
   OR NOT the branch was taken, the tested bit is set" -- step 2 is
   that case alone, a BZBN on a bit that is ON, which does not branch
   and must still invert. Three injections, three distinct halts, all
   predicted: modifier applied only on the taken path -> 002603.40
   (exactly that step); branch polarity inverted -> 002601.00;
   set-to-one writing zero -> 002601.40.

   WSEOP AND RELSEOP WERE NEVER UNEXERCISED -- the audit was wrong, for
   the fourth time, and in a new way. io_reader_printer.strap drives
   both and has since it was written; it spells them W(SEOP) and
   REL(SEOP). An I/O operation has two spellings that assemble
   identically (strap_asm: `lookup = op + 'SEOP'` when the modifier is
   present and the base is an I/O op), and the audit counted only the
   base mnemonic.

   THE PATTERN IS NOW UNMISTAKABLE. Using the assembler's PARSER is not
   the same as using the assembler's NAME RESOLUTION, and every one of
   these four misses was the audit not knowing a way the thing could be
   written: branch-on-bit against word 11 (ZM), the $<IND> symbol (NM),
   comments, and now modifier spellings. What caught all four was
   checking a suspicious result against the program that supposedly did
   not exist. THE RULE, now in the script's header: before writing a
   test for anything an audit names, GREP FOR THE OTHER SPELLING.

   MUTATION SCORING IS WHAT THE AUDITS CANNOT DO, and it changed the
   picture immediately. Both audits ask "is anything completely
   untouched" and both now say no; neither asks "would any program
   NOTICE if the model were wrong". tests/mutation_score.py applies
   single-point mutations that some primary source contradicts, runs
   the suite against each with the new FAIL_FAST=1, and reports
   survivors. First campaign: 5/8 scored (2 skipped on stale patterns,
   since fixed -- a SKIP is the harness admitting it tested nothing,
   and is easy to miss in a summary line).

   THREE SURVIVORS, all real missing tests, all now closed:

     xvlz-ignores-zero -- no program ever loaded a NEGATIVE ZERO index
       word, so dropping XVLZ's non-zero term was invisible. p.24 sets
       XVLZ only when the value is "non-zero and negative".
     cmp-leaves-flag -- the compares' XF. This is the bug
       StretchExecute's own comment records as previously FIXED ("this
       helper used to set only XL/XE/XH, so all five compares left XF
       stale"). A documented past fix with no regression test is an
       invitation to reintroduce it silently.
     branch-target-unmodified -- effAddr19 returns the raw address when
       idx is 0, so a survivor means NOT ONE PROGRAM IN 160+ branched
       through an index register. The whole address-modification path
       for branch targets was unexercised.

   FOURTH CAMPAIGN: 18/20, with both ZM mutations now caught in 2.5
   minutes by the program written for them. Three addressing/counting
   mutations added, chosen where the manual states an EXACT BIT
   POSITION, which is where an off-by-a-power-of-two hides. Two were
   caught at once -- Count-and-Branch's H adding a word instead of a
   half-word by I-Box 1's pp.43-51 span, and a VFL length of 0 meaning
   0 instead of 64 by the smoke test.

   THE THIRD SURVIVED, AND THE STRUCTURAL LESSON IS SHARPER THAN THE
   GAP. effAddr24 always adding -- ignoring the index value's SIGN --
   survived the whole suite: not one program in 160+ indexes with a
   NEGATIVE value. Index words with negative values are everywhere in
   the suite, but as DATA; none was being used as a MODIFIER.

   THIS IS NOT THE HELPER CLOSED BY branch_index_modified.strap. That
   one closed effAddr19, the 19-bit half-word-address helper the
   branches use. effAddr24 is the BIT-address helper behind VFL,
   connectives, Store Zero, Refill and Branch-on-Bit, and it keeps its
   OWN copy of the sign test. Closing one said nothing about the other:
   two helpers, two mutations, two tests. A single test called "index
   modification works" would have looked like coverage of both, and
   only the campaign distinguished them.

   That is the same shape as SIC's AD-and-store pair: WHEN TWO CODE
   PATHS IMPLEMENT THE SAME RULE INDEPENDENTLY, ONE TEST WITNESSES ONE
   PATH. Worth checking for a second copy whenever a rule is closed.

   AND THERE WAS A THIRD. Acting on that immediately turned up
   effAddr18, the floating-point helper, which writes the same sign
   test out again. Mutated on its own it SURVIVED too, so all three
   copies of p.20-21's signed address modification were untested for
   the negative case and each was covered only once it had its own
   program:

     effAddr18  floating point            fp_negative_modifier.strap
     effAddr19  branches                  branch_index_modified.strap
     effAddr24  bit-addressed operations  index_negative_modifier.strap

   THE GENERAL FORM, stated precisely: a test named "index modification
   works" would have implied all three, and HOW MANY COPIES EXIST IS A
   FACT ABOUT THE CODE THAT HAS TO BE LOOKED UP -- no test can report
   it, and no coverage audit did. Five rounds of reference auditing
   found nothing here; one mutation per copy found all three.

   AND THE THREE-ROW TABLE WAS WRONG WHEN FIRST WRITTEN. An audit of
   this session caught it: branch_index_modified.strap used a POSITIVE
   index value, and effAddr19 reads "(x.sign == 1) ? (raw - m) :
   (raw + m)", so a positive value takes the same branch either way.
   That program died only to a mutation dropping modification ENTIRELY,
   which is what it was written against -- so it pinned "modification
   happens", not "the sign is honoured", while four places (a commit
   message, this document, a program header and mutation_score.py) said
   all three copies had the SIGNED rule pinned. A second case with a
   negative value closes it: mutating effAddr19 to "return raw + m" now
   halts at 002744.00 and passed before. THE LESSON IS NOT ABOUT
   effAddr: a test only discriminates against the faults its INPUTS can
   expose, and a positive index cannot expose a sign error. Choosing an
   input that cannot fail is the same mistake as the flag/count
   confound, in a different dress.

   THE SAME PATTERN IN A SECOND SUBSYSTEM, which is what makes it a
   pattern rather than a coincidence. "if (!seop) cw.eop = 1" -- p.121,
   a SEOP form must not set the control word's EOP bit -- is written
   out SIX times: normal completion, the End Exception path, CTL
   REWIND, BACKSPACE BLOCK's two sub-cases, and REL. Three were driven
   by io_reader_printer and io_tape steps 10-11. The other three each
   SURVIVED their mutation for eleven minutes, and io_tape steps 12-15
   now close them.

   EACH MUTATION FAILS EXACTLY ONE CHECK, AND THE RIGHT ONE: end
   exception -> CCWP, backspace at the load point -> CCWM, backspace
   success -> CCWO. That one-to-one mapping is the evidence that each
   check witnesses its own copy, rather than one check incidentally
   covering several -- which is the failure mode this whole line of
   work keeps turning up.

   THE PREDICTIONS CAME FROM VALUES THE SUITE ALREADY VERIFIES: each
   expected control word is the existing NON-SEOP expectation with
   eop=0, since exp_ccwI (load-point reject) and exp_ccwJ (end
   exception) are those same operations without SEOP. CCWO equals CCWN
   for the same reason CCWL equals CCWK -- a successful BACKSPACE under
   SEOP writes its control word back untouched. All four matched first
   time.

   A THIRD INSTANCE, AND THE LARGEST: "ind = setBit(ind, ind_ZM, 0)"
   appears SIXTEEN times. ZM is a MULTIPLY-ONLY indicator, so every
   other floating-point arm must turn it off, and the model writes that
   out once per arm -- L/LWF, LFT, DL/DLWF, D+, F+, +, M+, /, R/, D/,
   E+ and more. What witnessed it before: ONE copy, the plan doc's own
   note that "never clearing ZM halts D5's ZM row at 017331.00".
   decks/fp_zm_cleared.strap now covers TEN in a single program,
   since the copies are uniform, each case setting ZM with a zero-
   product multiply, confirming it is on, running the operation, and
   requiring it off. One mutation per arm, each halting at its own
   check.

   F+ IS IN THAT PROGRAM BECAUSE ITS MUTATION PASSED. The first version
   listed F+ in its header among the arms and did not test it. A
   DESCRIPTION IS NOT COVERAGE, and only the mutation told the two
   apart -- the same error as claiming a test discriminates without
   injecting against it, one level up.

   R/ IS DELIBERATELY ABSENT, and the reason is a finding. Its case
   hung, and not from a model bug: for RECIPROCAL DIVIDE the divisor is
   the ACCUMULATOR (p.94, the operands are interchanged), and R/'s ZM
   clear sits inside the else of "if (r.zd)". ZM can only be ON after a
   multiply that left an order-of-magnitude ZERO product in the
   accumulator -- so the divisor is always zero, r.zd always fires, and
   the clear is always skipped. Reaching it needs a non-zero
   accumulator while ZM stays on, and every FP operation clears ZM on
   the way past. Recorded as POSSIBLY-UNREACHABLE rather than dead
   code, because no non-FP path was checked. This is the plan's own
   "a branch upstream makes a downstream line unreachable" rule
   catching a test DESIGN rather than the model, for the second time.

   TWO TOOLING FAILURES THE SAME SESSION FOUND AND FIXED.

     mutation_score.py's restore WAS NOT SIGNAL-SAFE. Stopping a
     campaign left StretchExecute.bsv mutated, because SIGTERM skips
     the try/finally -- and a leftover mutation looks exactly like an
     ordinary edit, so every later result would have been scored
     against a wrong model. The pending restore is now global, replayed
     on exit and on SIGTERM/SIGINT/SIGHUP, and a clean-tree guard
     refuses to start when bsv/ has uncommitted changes. Both verified.

     A SILENT CODE/DATA COLLISION. DD emits at the location counter, so
     a data section written after the code sits wherever the code ends.
     Growing fp_zm_cleared from six cases to eleven ran the code
     straight over its own constants, and the assembler said nothing.
     The symptom was perfect misdirection: case 1, the FIRST check,
     failing with identical source that had passed minutes earlier,
     because the multiply's operand was no longer zero. An explicit SLC
     puts data out of reach however much the code grows -- worth doing
     in any hand-written program with a data section.

   AND TWO DISCOVERY ROUTES WERE NEEDED. A name-family scan found the
   effAddr trio (same rule, different widths, different variable names,
   so no textual duplicate-finder would have seen it). Grepping one
   distinctive line found the six SEOP copies (identical text, six call
   sites, so no name scan would have seen it). Neither tool finds the
   other's case, and the only thing that finds both is asking the model
   whether anything notices.

   THAT OPEN OBSERVATION IS NOW CLOSED, AND IT WAS A REAL BUG. The
   question was whether effAddr18 and effAddr24 reading one field in
   different units could be right. The Reference Manual settles it on
   p.20-21: "The value field of the index is interpreted as a signed
   24-bit field. The address part of the instruction is interpreted as
   a positive unsigned field... THE MISSING LOW-ORDER BITS, IF ANY, ARE
   ALWAYS ASSUMED TO BE ZERO", and then "The effective address which
   results from an indexing operation always has 24 numeric bits and a
   sign... In each case, ONLY THE APPLICABLE PART of the effective
   address is used."

   So the INSTRUCTION's short address is what gets aligned, and the
   index value goes in AS-IS: ONE WORD IS AN INDEX VALUE OF 64 AND ONE
   HALF-WORD IS 32. Corroborated by p.41's index-increment table, which
   equates "H add half to value" with "add one in bit position 18" and
   "+ add one to value" with position 17 -- weights 2**5 and 2**6 over
   a value field whose bits are 0-23. effAddr18 and effAddr19 were
   adding the value straight to a word / half-word address, wrong by
   64x and 32x. effAddr24 was always right, having nothing to align.

   WHY NOTHING CAUGHT IT: no transcribed deck indexes a floating-point
   or branch address at all -- the same fact that let
   branch-target-unmodified survive until branch_index_modified.strap
   existed. One root cause, two symptoms: the mutation campaign found
   the missing coverage, the manual found the wrong behaviour under it.

   AND FAIL-FIRST CAUGHT SOMETHING I WOULD HAVE MISSED. After the fix
   branch_index_modified FAILED, its constants having encoded the old
   units -- that breakage is the evidence the fix took effect. But
   fp_negative_modifier PASSED, and the reason matters: with a value of
   1, subtracting one BIT from a word-aligned address borrows below the
   boundary, so the truncation to a word address gives the same answer
   as subtracting 64. It passed under BOTH the wrong and the corrected
   model, for different reasons, and therefore never discriminated the
   units at all -- only the sign, which is exactly what its header
   claimed. The claim was honest; what I had not seen was how narrow it
   was. With the constants corrected to 32 and 64 both programs now pin
   units AND sign, and reverting the helpers fails both -- the branch
   one landing 32 half-words away, at 8034.

   THE GENERAL SHAPE, worth more than the bug: A TEST CAN PIN ONE
   PROPERTY OF A RULE AND SAY NOTHING ABOUT ANOTHER, and an input that
   happens to agree under both readings hides the difference. Same
   family as the flag/count confound and the positive-index sign test.
   decks/index_negative_modifier.strap reaches effAddr24 through
   Branch-on-Bit, with a decoy word on the far side that must stay
   zero; the mutation halts at 003302.40.

   THIRD CAMPAIGN pushed into FP and VFL, where most of the model's
   complexity lives and where jb_af1c -- the most heavily transcribed
   tape -- is the only driver: 14/17. Every REGRESSION mutation whose
   comment named a witness was caught BY that witness (the index spare
   bits by IBOX-3's SVA block, the noisy fill by F219, the mask
   boundary by the program added for it), so the codebase's claims
   about its own coverage check out.

   TWO NEW SURVIVORS, both ZM, and both now closed by
   decks/fp_zm_terms.strap. fpMul sets ZM as
   "normalized && zero && (e > -1024)" (p.99), and F214D6 -- the first
   and only test of ZM anywhere in the transcribed diagnostic -- pins
   the indicator's EXISTENCE, not its two qualifying terms.

     The NORMALIZED term was already characterised in this document,
     after an injection "wrong in the most useful way yet": the only
     F214 multiply where dropping `normalized` changes anything is C1,
     and C1 checks REGISTERS, not indicators. The campaign
     rediscovered that without being told, which is the right kind of
     confirmation for a gap that had been found by reasoning alone.

     The EXPONENT BOUND is new. Nothing transcribed lands a zero
     product ON the boundary, so > and >= were indistinguishable.

   THE CONSTANTS had to be built from the format directly (fpFromWord:
   ef at 63, em at 62-53, es at 52, fraction at 51-4) because the pool
   has nothing with a zero fraction at a chosen exponent. A multiply by
   a zero-fraction operand gives a zero product whose exponent is the
   SUM, so -512 x -512 lands on exactly -1024. Case 1 is a POSITIVE
   CONTROL and not optional: without it a model that never set ZM would
   pass both off-checks -- the same trap the index indicators were in.
   Three distinct halts, one per case.

   AND A TRAP ALREADY ON RECORD, WALKED INTO ANYWAY: a bare `*` is
   ambiguous and assembles as a 64-bit VFL instruction, not an FP
   multiply, exactly as a bare `L` does. The first version of the
   program used `*` and failed in a way that looked like a model bug.
   Knowing a trap is written down is not the same as remembering it at
   the moment it applies.

   SECOND CAMPAIGN, after closing all three: 9/10 CAUGHT, and the one
   survivor is the EXPECTED one -- ad-bound-off-by-one, the SIC
   read-bail guard already shown to be an optimisation rather than a
   correctness requirement, since the AD branch downstream suppresses
   the store regardless. That is an independent confirmation of the
   earlier reading rather than a restatement of it: I had claimed it
   from one hand-built injection, and a campaign that knew nothing
   about the claim agreed.

   THE OTHER HALF OF THE SECOND CAMPAIGN'S SIGNAL IS THE TIMING. The
   three former survivors are now caught in ~2.4 minutes each, by the
   test written for each, where index-flag-from-count previously took
   10.9 minutes and landed in an I/O test. WHERE a mutant is caught,
   and HOW EARLY, is what distinguishes a deliberate catch from a
   lucky one.

   REGRESSION MUTATIONS are the next seam, and the model's own "used
   to" comments are the index to it. The codebase mostly tracks which
   past fixes are diagnostic-pinned -- the index spare bits 26-27 name
   I-Box 3 routine 1222, the SHF noisy-fill names F212 -- which is
   exactly why the MASK REGISTER comment stands out by saying the
   opposite: "nothing drives word 12 in the transcribed diagnostic, so
   this was never caught by a test -- found by a code review against
   the Appendix A field table."

   decks/mask_register_fields.strap closes it. p.45 and the Appendix
   A field table: mask bits 0-19 permanently one, 20-47 settable, 48-63
   permanently zero. BIT 16 IS THE WHOLE POINT -- the old code forced
   only 0-15, so only an attempt to clear bit 16 that must fail
   separates the two boundaries; bit 0 passes under both and proves
   nothing. Measured: reverting the masker and the register's initial
   value to the pre-fix boundary halts at 003101.00, the bit-16 check,
   and nowhere else. That is the XF/count lesson applied BEFORE writing
   the test rather than after -- probe the boundary, not the middle.

   AND ONE CAUGHT RESULT THAT WAS WORSE NEWS THAN A SURVIVOR.
   index-flag-from-count was caught -- 300 sections later, by an I/O
   test, by accident. Every index word in every purpose-written
   index-indicator program had flag == (count == 0): the deck's three
   seed constants, inherited without ever checking whether the two
   fields varied independently. A CONFOUNDED INPUT MAKES A WHOLE FAMILY
   OF TESTS BLIND, and nothing else here could have shown it -- the
   suite was green and both audits were empty while the tests could not
   tell the flag from the count. WHERE a mutant is caught matters as
   much as WHETHER it is; a catch 300 sections away from the subsystem
   is a near miss, not a pass. Closed by WFLAG (flag 1, count 1) and
   WNOFLG (flag 0, count 0), which vary the fields independently in
   both directions.

   RDSEOP AND CTLSEOP are now driven too, by io_tape.strap steps 10-11,
   and the audit's actionable list is EMPTY: every operation STRAP can
   emit that the model implements is driven by some program, and what
   remains unused is exactly the unimplemented set.

   ORDER WAS THE WHOLE TRICK, and it is the same trick as AD's two
   triggers. CTL reads the CHANNEL's existing control word rather than
   adopting a fresh one from storage, so its eop must be 0 going in --
   and only a preceding SEOP operation can leave it that way. RD(SEOP)
   adopts CTLW7 wholesale (eop=0) and completes without setting eop;
   CTL(SEOP) REWIND then reads that word back and must write it out
   untouched, so CCWL must equal CCWK bit for bit. io_reader_printer
   had already discovered this shape, putting a W(SEOP) before its
   REL(SEOP) for exactly the same reason.

   TWO INJECTIONS, AND THE SECOND IS WHY BOTH CHECKS EXIST:

     RD ignores its SEOP flag  -> CCWK fails, and CCWL with it, since
                                  CCWL inherits the same control word
     CTL ignores its SEOP flag -> CCWL fails ALONE, CCWK still passing

   The difference is the single EOP bit each time, 0x1662.. against
   0x1660... Without CCWL a CTL that ignored SEOP would be invisible --
   which is precisely the bug REL(SEOP) was once found to have, caught
   then by review rather than by a test.

   A CLAIM OF MINE THAT THE INJECTION CAUGHT. I wrote in the program
   header that a model computing XVZ as "not XVGZ" would pass the first
   three groups and fail in the XVZ group. It is false and the
   injection passed. XVZ is only ever observed under IBXWZ1, whose
   value IS zero, and there the two rules agree. Same rule as always: a
   green result is only evidence about faults its inputs could have
   made visible -- and the rule applies to the claims I write about my
   own tests, not only to the tests.

   A HARNESS FAILURE WORTH MORE THAN THE RESULT IT HID. The first run
   of those four injections was INERT: all four printed "injected" and
   all four PASSED. The script sliced each case arm up to the following
   "end", so the arm's last line carried no trailing newline, while the
   removal pattern included one -- the replace matched nothing and
   reported success. The assert checked only that the call was PRESENT
   before, never that it was GONE after. The reading "my test does not
   discriminate" was available and wrong. THE RULE: when a control
   comes back green, suspect the control -- and make an injection
   assert its own postcondition, not just its precondition. This is the
   second instance; the refill-address gate's control passed because
   the entry point skipped the half of the block it was meant to test.

   WHICH WORD the result indicators report is not stated for C-I. The
   RESULT is used, as LV/LC/LR use their new word, and p.25's
   programming note supports it: "to set the index flag and index
   result indicators according to the status of an index without
   modifying that index", use V+I with a zero address.

   HOW IT WAS RESOLVED, since the route is the useful part. The first
   reading assumed LC loads an INDEX WORD's count field (bits 28-45).
   BIT0-BIT17 carry their bit in the value field, so under that reading
   every count would be zero, RCZ would fire on pass one, and the loop
   could not do what its title says. That contradiction was written
   down as an open question naming two suspects -- which field LC
   takes, or which table $X14 walks -- instead of being papered over
   with a derivation that read well. Checking the model's LC arm
   settled it on the first suspect in one look.

   HOW TEST 1 IS BUILT, decoded far enough that the next session can
   start on it rather than on the arithmetic. Its constants are the
   BIT table at 013054 (BIT_n = a 64-bit word with IBM bit n set, the
   same shape ibox3_lr uses), and which FIELD each one lands in is the
   whole trick:

     BIT59  IBM bit 59 -> the REFILL field = 020   the seed
     BIT13  IBM bit 13 -> the VALUE  field = 020   the expected result
     BIT14  IBM bit 14 -> the VALUE  field = 010   a decoy location
     BIT16  IBM bit 16 -> the VALUE  field = 002   a decoy location

   So LX,$X15,BIT59 seeds $X15's refill with 020, R,$X15 must refill
   from word 020, and KVI then checks the value that arrived. The
   decoys are how the sweep says WHICH location was used -- hence the
   error text "REFILLED X15 FROM LOCN 10 INSTEAD OF LOCN 20".

   AND THE SETUP PLANTS ITS MARKERS IN THE SPECIAL REGISTERS. SX,$X0,8
   writes an index word into word 8, SV,$X0,2 into word 2, SV,$X1,1
   into word 1 -- which are $L (accumulator left), IA (interruption
   address) and IT (interval timer). That is deliberate, because words
   1-15 are exactly the range test 2's "NOPING IF RF IS FROM 1 TO 15"
   is about. It also means the block leans on StretchStorage's
   special-register write paths, several of which this model
   deliberately simplifies (the interval timer is fully writable here
   where real hardware splits timer from clock; word 11 is read-only
   through ordinary stores). Those simplifications need checking
   against this block before its results are read.

   A SECOND SEMANTIC THE MODEL DOES NOT IMPLEMENT, from the same
   header: "NOPING IF RF IS FROM 1 TO 15" -- AND THE BOUNDARY IS
   SHARPER THAN THAT PHRASE SUGGESTS. Test 2 spells it out in two
   adjacent cases on p.65:

     TEST 2G  "CHK REFILL FRM LOCN 0"      -- a refill from word 0
              DOES happen, and its failure text is "FAILED TO REFILL
              FRM LOCN 0"
     TEST 2H  "CHK NO REFILL FRM LOCNS 1 THROUGH 17" (octal, so 1-15
              decimal) -- those must be SUPPRESSED.  "DID REFILL" is
              the IN-LINE comment on 13825's "$B,0" in the main line;
              the ERROR TABLE that 2H actually halts in says something
              else, and the distinction matters because 005674.00 is
              quoted just below as a measured halt address.  Read
              first-hand 2026-09-24, jb_ax4b PDF p.70: the table is
              headed "-YOU CAME TO THIS ERROR TABLE FROM 13825" and
              its first entry is

                 138B6  SIC,SEN
                        B,SERS   -FAILED TO NOP WHEN RF ADR IS 1.
                        B,13826

              with one such entry per location, 1 through 15.  This
              project's own ibox4_refill_nop.strap STUBS that table as
              bare halts, so the row at 005674.00 had never been read
              when its text was written down here

   So it is not "suppress low addresses": word 0 refills, from the
   permanently protected zero, and only 1-15 are gated. A fix that
   tested `refill < 16` would pass 2H and FAIL 2G, which is exactly why
   the pair is worth having together -- 2G is the guard against an
   over-eager implementation of 2H.

   IMPLEMENTED AND MEASURED ALL THREE WAYS (ibox4_refill_nop, both
   cases in one program because neither alone pins the rule):

     no suppression        2G passes, 2H halts at 005674.00, the first
                           entry of the routine's own error table
     refill >= 16          2G halts at SERS, 2H passes
     refill == 0 or >= 16  both pass

   AND THE CONTROL CAUGHT THE TEST BEFORE IT CAUGHT THE MODEL. The
   "refill >= 16" injection PASSED when it should have failed, because
   the entry point was END,I3822 -- after the 2G section -- so 2G never
   ran. A two-case block executing one case, and green. That is the
   strongest argument yet for running a control you expect to confirm
   what you already believe: it is the only thing that distinguishes
   "my test works" from "my test is inert", and every earlier control
   in this document was justified on the weaker ground of showing a
   block discriminates.

   2H'S STRUCTURE, decoded so it can be started cleanly. I3822 at
   005532.00 seeds $X14 from I38XW5 (value 1.0, count 15) and $X15 from
   I38XW6, then loops I3823-I3826: two SVAs patch the address fields of
   I3824's "LRI,$X0,0.0" and I3825's "B,0", so each pass sets $X0's
   refill to the next location 1..17 and points the failure branch at
   the next entry of the error table at 005630. LVI plants a known
   value, R must NOT disturb it, and KVI checks. C-I/BXCZ count the
   loop down. It needed that error table as well as the two XW
   constants; both are in ibox4_refill_nop, the table stubbed as halts
   at its own addresses.

   THAT PARAGRAPH USED TO END "this is a READING of the deck, not yet a
   measurement". It is a measurement now. Words 1-15 are the special
   registers, the deck expects a refill addressed there to be
   SUPPRESSED, execute()'s R arm had no such check, and transcribing
   test 2 halted the model at 005674.00 -- the first entry of the
   routine's own error table -- exactly as predicted. The gate is
   implemented and the entry above records what pinned its boundary.

   ALL EIGHT ARE NOW CLOSED.  V+IC was the last (ibox1_vpic_chain,
   ja_ax1a pp.33-34 routine IBM-IBM60), and it is the ONLY TWO-PHASE
   BLOCK IN THE SUITE: phase 1 stores each V+IC result over one chain
   of branch-to-self half-words and each COUNT into a plain data word
   (IBM29-IBM34, "COUNT FIELD STORAGE"), and phase 2 -- the listing's
   "RESTART OF ROUTINE" -- reads those counts back, adds IBM59 (a 0.4
   constant annotated "TO CONVERT C TO BD, C") and stores the sums over
   a SECOND chain.  IBM8 marks the seam ("PROVE ADD TO VALUE") and
   IBM23 the hinge ("TO PROVE COUNTING OPN").  With V+IC decrementing
   the count twice, the failure splits exactly on that boundary: all
   six VALUE-chain words pass, all six COUNT-chain words fail.

   AN ASYMMETRY THAT READS LIKE AN ERROR AND IS NOT, and it had to be
   resolved before the block could be derived at all.  IBM2 and IBM7
   apply V+ COM04 before storing their count; IBM3-IBM6 store the RAW
   count; phase 2 then adds IBM59's 4 to all six alike.  So IBM53 and
   IBM43 end up with 8 in the low bits and the other four with 4 -- and
   since the branch code at IBM bits 19-21 is BE = 000, BD = 001,
   B = 010, the first two become B and the rest BD.  All six branch
   unconditionally to the addresses the listing names, which is why it
   calls them all "BD".  Confirmed in the run: W4477 and W4504 carry
   code 010, the other ten 001.

   AND ONE MORE LOW-RESOLUTION MISREAD, the third this project has
   recorded.  IBM58's value read as 4447.04 at 70 dpi and would not
   reconcile with anything; at 240 dpi it is 4447.44, and the whole
   seed falls into place.  GO TO 240 DPI BEFORE TREATING A VALUE AS A
   PUZZLE -- the same lesson as 5001.33 vs 5002.33 and 4544.40 vs
   4542.40.

   LVNI is closed (ibox1_lvni, ja_ax1a p.30 routine
   IBH30-IBH40), the SMALLEST self-checking block in the suite --
   twenty half-words with no constants outside itself, because the V+
   operand IBH39 is a BD,$ sitting INSIDE the block, used as data.

   AND IT GAVE THE SHARPEST "REACHES PASS IS NOT A CHECK" YET, the
   same lesson ibox1_cmi_chain taught but arriving from the opposite
   direction. The block works BECAUSE LVNI's result is negative: each
   test loads minus an immediate, adds that one fixed positive
   half-word, and the four sums step DOWN by half-words, walking back
   through the chain. Make LVNI load PLUS -- that is, make it LVI --
   and every sum comes out too LARGE, so IBH34 becomes a branch to
   004312.00, which is IBH40, THE EXIT. The block jumps past its own
   chain and halts normally: all three manufactured words wrong, PC
   check green. There the chain ended two words SHORT of the next test;
   here a too-large sum leaps FORWARD onto the exit. Both times the
   only thing that sees it is a check on the block's own manufactured
   output.

   KVNI is closed (ibox1_kvni, ja_ax1a
   p.40 routine IKVNI-IKVNI8), found by the map in ONE page render: the
   routine list placed it between the C-I block (pp.38-39) and the KCI
   block (pp.40-41), both already transcribed.

   ITS OPERANDS STRADDLE ZERO, which is the point of the negative form.
   The first group loads MINUS (1 in bit 0) and compares against
   +400000.0 expecting EQUAL -- a case only KVNI can pass, because the
   immediate is negated first.  Measured: with the negation removed so
   KVNI behaves as KVI, the run halts at 004747.40, the FIRST check,
   the BXL the listing annotates "HANG UP IF LOW".

   TWO TRANSCRIPTION SLIPS WORTH THE WARNING.  The constant is IBKVDO,
   letter O, not IBKVD0 -- the table runs ...N, O, P, Q, W, X and a
   digit there is a misreading.  And an SLC to a HALF-WORD boundary
   written "(8)4746.32" is wrong: the (8) prefix makes BOTH parts
   octal, so the listing's 004746.40 is "(8)4746.40".  The assembler
   caught that one as an alignment error rather than silently
   misplacing the block, which is the good failure mode.

   V+IC REMAINS THE LARGER JOB and has an asymmetry that must be worked
   out before its expected values can be derived: IBM2 and IBM7 apply
   V+ COM04 before storing their count, while IBM3-IBM6 store the RAW
   count for the "RESTART OF ROUTINE" phase (IBM35-IBM40) to convert by
   adding IBM59.  That changes which opcode each manufactured link ends
   up holding, and the two paths must be reconciled first.  V+C and V+CR are closed
   (ibox1_vpc_chain, ja_ax1a pp.22-23 routine IBG39-IBG54;
   ibox1_vpcr_refill, p.23 routine IBG55-IBG64), and V+C was found BY
   THE MAP below rather than by page order: the routine list bounded it
   to before p.33 and two low-resolution renders found the banner.

   V+CR'S DECK PREDICTED ITS OWN FAILURE AND THE INJECTION REPRODUCED
   IT VERBATIM, which is the most satisfying confirmation this method
   has produced. The listing annotates the two stores after the V+CR
   "IF NOT SV WILL BE B,IBG63" and "WHICH WILL CAUSE HANG UP". With
   direct-index V+CR made never to refill, IBG57 comes out holding
   exactly B,003766.00 -- IBG63 -- and the run stops there, because
   IBG63's own first half-word -- 3766.04, a CONSTANT, the value field
   of the initial XW -- decodes as a branch to itself. The deck laid its
   constants out so that a failed refill lands on a self-branch.

   AND THE NEW SURFACE IS NARROW, worth stating so it is not
   re-derived: V+ICR's refill is closed by ibox1_vpicr and V-ICR's by
   ibox1_vicr_chain, but BOTH ARE IMMEDIATE. This is the DIRECT-INDEX
   refill, whose operand half-word comes from storage rather than from
   the instruction. All three fields of the refilled index word are
   checked by separate links -- value straight to IBG57, count through
   ISTOY by SC/LV, refill through ISTOY by SR/LV.

   ONLY THE SECTION'S FIRST TEST IS TAKEN, the listing's own "START OF
   TEST" through where it writes "RESTART OF ROUTINE". The remainder,
   IBG65-IBG91 at 003770.00-004022.40, runs the complementary pair (a
   V+CR that must NOT refill, count 2, then one that must). That test
   alone closes the operation; the other would add the boundary on the
   far side.

   AND ALL FIVE ARE IN ONE TAPE, which its own front matter says
   outright. ja_ax1a pp.3-4 list every operation the program covers,
   one line each, and the five are all there:

     V+C    "BD setup as before.  All positions of Y Registers varies
             stored address."
     V+CR   "Same as V+C.  One case no refill, other case refills."
     LVNI   "Same as LV & SV."
     KVNI   "Same as KV."
     V+IC   "Same as V+C."

   The list is in program order, which makes it a map: V+C and V+CR sit
   early, before B(IND)/KV/KC; then LVI, LVNI, LCI, LRI; then V+I,
   V+IC, V+ICR, V-I, V-IC, V-ICR, C+I, C-I; then KVI, KVNI, KCI. The
   blocks already transcribed pin that order to addresses -- V+IC at
   p.33 (section IBM, 004423.00), V+ICR at p.35 (IBN), V-I at pp.35-36
   (IBP), V-IC at pp.36-37 (IBP14A), V-ICR at p.37 (IBP30) -- so V+C
   and V+CR are earlier than p.33 and KVNI is later than the C-I block
   at pp.38-39. READING A TAPE'S ROUTINE LIST FIRST IS THE THIRD TIME
   THIS HAS PAID; it is the same one-page render that would have
   prevented the wrong "LR is blocked" entry.

   V+IC IS SCOUTED: ja_ax1a pp.33-34, section IBM at 004423.00 through
   the IBM56-IBM74 constants at 004505-004521. Same self-modifying
   chain idiom as ibox1_vic_chain but in TWO PHASES, which is what
   makes it worth having: IBM1-IBM7 run seven V+IC tests storing each
   value over one link and each COUNT into a plain word (IBM29-IBM34,
   "COUNT FIELD STORAGE"), and then IBM35-IBM40 -- the listing's
   "RESTART OF ROUTINE" -- convert those counts into branches by adding
   IBM59 (a 0.04 constant the listing annotates "TO CONVERT C TO BD,
   C") and store them over a second set of links.

   LRI IS ROUTINE 1230'S OTHER HALF -- the routine is named "TEST LOAD
   REFILL AND LOAD REFILL IMMED." and ibox3_lr took only the LR part
   from p.200. One more case of A TAPE'S TEST FOR AN OPERATION NOT
   BEING THE ONLY TEST FOR IT, the lesson that entry already records,
   arriving from the other direction: the second half of the same
   routine was sitting there the whole time.

   ITS SIX-HALF-WORD TEST TURNS ON THE TWO IMMEDIATE FORMS BEING
   DIFFERENT, which is worth knowing because it reads like a typo
   otherwise. The same octal digits appear in both operands and KV
   still compares equal: LVI,$X2,<n>. is a VALUE operation and takes
   the address part shifted left five, so "<n>." is 64*n; LRI,$X0,<n>
   is a COUNT operation and takes a bare count into the refill field;
   and SR then writes that 18-bit refill into bits 0-17 of a half-word,
   where reading it back as a 24-bit value multiplies by 64 again.

   AND THE WHOLE SWEEP EARNS ITS LENGTH, measured, not assumed. The
   entry above already established that bit sweeps are field-width
   tests whose value is at the two EDGES. The refill field is IBM bits
   46-63, and each edge catches only its own fault: LRI dropping bit 63
   halts at SEN = 033177.40, the FIRST test, while LRI dropping bit 46
   halts at SEN = 033262.40, the EIGHTEENTH. Neither is visible to the
   other end, so a sample from one end would have left the other
   unpinned.

   ONE DEPARTURE FROM METHOD, flagged because it is the only one in the
   suite. verify_ibox3_lri_listing.py GENERATES its oracle rows from a
   table where every other verify script writes them out longhand. The
   block is twenty near-identical six-row tests differing in one octal
   immediate; the (bit, immediate) table was read off all three pages
   and the row pattern confirmed against the printed encodings on every
   test before being written down, so what is generated is the
   REPETITION and not the values. The script asserts both the row count
   and that its last row lands on the listing's own final address.

   AND THE V-ICR BLOCK CARRIES A TRICK WORTH NAMING, because nothing
   else in the suite does it. IBPA4 is not a constant: it is TWO
   INSTRUCTIONS sharing a word, a NOP and a B,IBP33. IBPA3 carries
   count 1 and refill IBPA4, so a single V-ICR drives the count to
   zero, the refill reloads the index register FROM THAT WORD, and SX
   writes it straight over IBP31, where it is executed as the pair it
   always was. An index word and an instruction pair are the same 64
   bits and the deck uses that identity as its test. With V-ICR made
   never to refill, the run stops at octal 004617.00 -- IBP32, the
   half-word the listing itself labels "HANG UP" -- and IBP31 holds the
   un-refilled index word.

   SCOPE NOTE, because the block is long and most of its length is not
   new: SR already appears in ibox1_vpicr, ibox3_lr and
   ibox4_prog_ix_v, and V+ICR's refill is closed by ibox1_vpicr. The
   new surface is V-ICR's own count-and-refill arm driven BOTH ways --
   one that must refill, one that must not -- plus the IBP30-IBP32
   trick. Worth writing down so the next reader does not re-derive it.

   AND THE V-IC BLOCK CHECKS ITSELF COMPLETELY, which is the contrast
   worth recording against ibox1_cmi_chain three entries up. Ten
   branch-to-self half-words, eight of them stored over: the value
   after each V-IC into one, the count -- through ISTOY by SC then LV,
   which multiplies it by 64 and so turns a count into a word address,
   then V+ COM04 to set the branch opcode -- into another. ALL EIGHT
   lie on the traversal path, so "reaches the exit" really does mean
   all eight came out right, where for the C-I chain it meant nothing.

   THE INJECTION'S SIGNATURE WAS PRECISE ENOUGH TO READ. Under V-IC
   decrementing twice the block hangs (step cap) and every COUNT-path
   link is wrong while W4611 -- the one word holding only a VALUE-path
   link, which the count cannot reach -- still passes. A block that
   fails in a shape you can explain is worth more than one that merely
   goes red.

   TWO SMALL THINGS THE TRANSCRIPTION SETTLED BY MEASUREMENT rather
   than by reading the page. The XW seed word wants the COUNT as a word
   address where the listing writes an address expression (the same
   wrinkle ibox1_cmi_chain's header records for LCI), which showed up
   as a wrong count field and nothing else. And the listing annotates
   four of the eight manufactured links "BE" and four "BD": assembling
   each branch mnemonic and reading the bits gives BE = 000, BD = 001,
   B = 010 at IBM bits 19-21, and COM04's +4 sets bit 21 -- so all
   eight are BD. The addresses its comments give are all correct; only
   the mnemonic is loose, and since both branch unconditionally the
   chain is unaffected.

   THE KV AND KVI CHECK (p.13, 006713.00-006734.00), chosen over the
   refill sweep for the reasons the entry below records.

   Nothing in the suite used KV, KVI, BXL, BXH or BXE: index
   COMPARISON and its three result indicators -- XL, XE, XH, indicators
   52-54 -- were untouched by everything transcribed before it. $X0 is
   loaded with BIT0 (value 400000.00) and compared four ways: KV and
   KVI against an equal operand, then KV and KVI against BIT1
   (200000.00) where the index is higher. Each check names the
   indicator that must be OFF as well as the one that must be on, which
   is why reversing the compare's high and low halts it.

   Two of the three outcomes, twice each -- and then p.14 supplied the
   third. I024-I029 load $X0 with BIT1 instead and compare it against
   BIT1 (equal), BIT2 (smaller, index HIGH) and BIT0 (larger, index
   LOW), completing all three for both KV and KVI. The low checks
   invert which branches are errors: BXH and BXE become the failures
   and BXL is the one that must be taken. Forcing XL permanently off
   now halts the block, which it would not have done an hour ago.

   Ninety-three rows verified. The gap between the two sub-blocks --
   where the listing has its SSIP return and an ident block -- is
   bridged by a NOP and a branch, and only those two rows differ from
   the listing.

   THE BRIDGE COST TWO ATTEMPTS AND THE REASON IS WORTH A LINE. `B,
   $+1.0` from 006734.40 targets 006735.40, not 006735.00, because
   `$+1.0` is plus one WORD from a half-word boundary. The first bridge
   sat at 006735.00 and execution ran into zeroed storage, which
   decodes as a branch to zero -- the failure printed as "PC = 0"
   rather than a halt at SERS, and that distinction is the tell: a halt
   at 1416 means the program rejected something, PC 0 means it fell off
   the end of what was assembled.

   Forty-four rows verified, including both KVI immediates, which
   print their operand in the address field (400000.01 04) where KV
   prints a storage address (17326.00 90).

   AND THE COUNT FIELD AFTER IT (pp.10-12, 006622.40-006676.00), which
   the previous entry's conclusion predicted before the page was
   opened. If a bit sweep is a test of field width and placement, the
   natural counterpart to the value field is the OTHER field, with its
   own two edges -- and p.10 opens "START CHK OF EACH BIT IN COUNT".

   Eighteen bits, IBM 28-45, BIT28 at 2^17 and BIT45 at 2^0, using
   BXCZ where the value sweep used BXVZ. Both edges measured:

     count field drops its BOTTOM bit (IBM 45)  -> FAILS
     count field drops its TOP bit    (IBM 28)  -> FAILS

   Forty-two index words and the whole two-field sweep verified against
   the listing; the program is one block of 006506.00-006676.00 and
   every address matches.

   WHAT THE TWO SWEEPS TOGETHER ARE WORTH. The index word has four
   fields -- value (24), sign (1), flags (3), count (18), refill (18)
   -- and unpackIndexWord slices all of them out of one 64-bit word
   with hand-written bit ranges. That is exactly the kind of code where
   an off-by-one in a range is invisible to ordinary tests and obvious
   to a sweep. Two of the five fields are now pinned at both edges. The
   refill field (BIT46-BIT63, constants at 017404-017425) looked like
   the obvious remaining one.

   IT IS NOT, AND TWO CHECKS SAID SO BEFORE ANY OF IT WAS WRITTEN. I
   had also said "the listing has a sweep for it too". Both halves were
   wrong:

     * THE REFILL FIELD IS ALREADY COVERED. Dropping its bottom bit
       fails TWENTY-NINE sections of the existing suite -- xw_refill,
       the CBR+ blocks and the PAU programs all build XW words with
       refill fields and read them back. A sweep would have added rows
       and no discrimination.
     * THE LISTING DOES NOT HAVE ONE. p.13 leaves the sweeps behind
       entirely and opens "1202 --- LX DATA, KV AND KVI CHECK". The
       BIT46-BIT63 constants exist in the pool but this block does not
       use them.

   Guessing what a listing contains is the same error as guessing what
   it prints, and it costs the same way: the fix is to look. What p.13
   DOES offer clears the bar easily -- nothing in the suite uses KV,
   KVI, BXL, BXH or BXE, so index comparison and its three indicators
   (XL, XE, XH) are untouched.

   AND THEN TO ALL TWENTY-FOUR BITS (pp.7-9, through 006622.00), with
   the margin measured BOTH WAYS before and after -- the discipline the
   CHKSSR multi-bit case established, applied deliberately this time
   rather than discovered:

     injection: the index value field drops its BOTTOM bit (bit 23)
       against the 8-bit sweep   -> PASSES.  Not caught.
       against the 24-bit sweep  -> FAILS at BIT23's check.

   The eight-bit version covers the TOP of the field; the bottom edge
   is a different bug and needs its own case. That is the whole
   argument for the other sixteen, and it is an argument with a
   measurement under it rather than "more coverage is better".

   It also settles what these single-bit sweeps are for in general. A
   bit sweep is not a thorough test of the operation -- LX is the same
   instruction twenty-four times -- it is a test of FIELD WIDTH AND
   PLACEMENT, and its value is concentrated at the two edges. The
   fourteen middle cases are cheap insurance against a mis-shifted
   field; the first and last are the ones that pay.

   IBOX-2'S FIRST BLOCK EXTENDED through its SIC-linked subroutine and
   the first eight bits of the value-field sweep (006521.40-006551.00),
   sixty-one rows verified.

   THE SWEEP WORKS: dropping the top bit of the 24-bit index value
   field -- making it 23 bits -- halts the block at BIT0's check. That
   is what a bit-by-bit sweep is for and it does its job.

   AND A CLAIM I PUT IN THE PROGRAM'S HEADER WAS WRONG, again. I wrote
   that the sweep exercises the model's store-then-execute path once
   per bit, since SIC writes a return address INTO a branch instruction
   that is then executed. Measurement: disabling the look-ahead's
   recent-store invalidation ENTIRELY -- the guard in StretchIBox that
   discards a prefetched word when storage has just been written at its
   address -- leaves the program passing.

   The reason is DISTANCE. SIC writes I0010, a branch is taken to the
   subroutine, and five instructions execute before I0010 is reached;
   by then nothing stale is held. The hazard needs a store followed
   IMMEDIATELY by execution of the written word, which is exactly what
   store_then_execute.strap already covers.

   So the block exercises the LINKAGE -- eight calls and eight returns
   through a word rewritten each time -- and not the hazard. Those are
   different claims and the header now says which one it is.

   THAT IS THREE PROGRAM-HEADER CLAIMS DISPROVED BY MEASUREMENT IN ONE
   SESSION: SHFR1/2's separate tables, the accumulator assertions'
   reach, and now this. The pattern in all three is the same -- a
   plausible mechanism written down as though verified, when what was
   verified was only that the block passes. The habit that catches it
   is cheap: for every "this exercises X" in a header, name the
   injection that would prove it and run it.

   IBOX-2 IS OPEN. Its LOAD INDEX CNTRL CHECK (pp.6 and 200,
   006506.00-006521.00) is the first block transcribed from jb_ax2a,
   and every row of a tape the project had never touched matched the
   listing on the first attempt -- including three XW forms this
   assembler had never been asked for: a zero index word, a NEGATIVE
   value (I00VO prints 777777.77 80, sign bit set) and a count-only
   word (I00CO prints 0.00 0F 777760.00 00).

   It cleared the bar before being written. Nothing in the suite
   touches $X0 AT ALL, and only one program anywhere uses BXCZ or BXVZ.

   WHAT IT PINS. Index register zero is special as an ADDRESS MODIFIER
   -- i=0 means "no indexing", which is why effAddr24 returns its
   argument unchanged -- but it is an ORDINARY REGISTER for LX and for
   the index indicators. I002 is what says so: it loads $X0 with an
   index word of all ones and treats "both count and value read zero"
   as an ERROR. A register 0 hardwired to read back as zero -- the RISC
   convention, and a perfectly plausible thing to have implemented --
   is exactly what that catches. The model already had it right, and
   an injection making $X0 read as zero halts the block.

   A second injection confirms I006 separates the two indicator fields:
   deriving XVZ from the whole index word rather than the value field
   alone halts it too. Both caught through the block's own branches, no
   testbench assertion needed -- the shape criterion holding up on a
   new tape.

   WHY THE PAGE SEARCH IS WORTH RECORDING. The code is on p.6 and its
   index words are on p.200 of a 203-page listing, found by binary
   search on the address column (p.60 -> 0141xx, p.120 -> 0141xx,
   p.186 -> 0166xx, p.198 -> 0172xx, p.200 -> 0173xx). Constants living
   two hundred pages from the code that uses them is the normal shape
   of these tapes, and the address column crops cheaply enough that
   three or four renders locate anything.

   WHAT THIS TAPE HAS THAT jb_af1c DOES NOT, from the two pages read so
   far: a bit-by-bit sweep of the 24-bit index VALUE field (BIT0
   through BIT23, each a single-bit XW, asserting XVZ stays off), and
   SIC-LINKED SUBROUTINES -- `SIC,I0010` stores a return address INTO a
   `$B,0` instruction, which is self-modifying return linkage. Neither
   has an equivalent in the floating-point tape. Both are the obvious
   next blocks.

   WHICH DIAGNOSTIC NEXT, ASSESSED RATHER THAN ASSUMED. Of the
   machine's diagnostics in docs/, three I-box tapes and the I/O
   exchange tape have NEVER been opened -- zero programs between them:

     jb_ax2a ibox-2   203pp   untouched
     jb_ax3a ibox-3   215pp   untouched
     jb_ax5b ibox-5   116pp   untouched
     ka_ex1  bx-0      78pp   untouched
     ja_ax1a ibox-1            used (6 programs)
     jb_ax4b ibox-4            used (3 programs)
     jb_af1c floating-point    used (43 programs)

   KA_EX1 WAS OPENED AND RULED OUT, which is worth recording so it is
   not opened again. It is the I/O exchange test, not the B-box as its
   name suggests, and it does contain STRAP listings (p.45 has
   byte-level DD tables for card and printer patterns). But an I/O
   diagnostic would run straight into the model's DOCUMENTED scope:
   StretchIO.bsv states plainly that "chaining and multiple-block
   operation are also NOT implemented ... the chain/multiple flags are
   captured in the control word (readable via CCW) but the transfer FSM
   in StretchCore ignores them". Its failures would be known scope, not
   findings. A diagnostic whose first divergence is a deliberate
   simplification teaches nothing, and transcribing it would produce
   red tests that have to be explained away rather than fixed.

   IT DID CONFIRM SOMETHING, INDEPENDENTLY. p.14 of ka_ex1 gives the
   control-word OP encoding as a table of three flags, which matches
   the model's field assignments exactly (chain IBM 25, multiple IBM
   26, skip IBM 27) and names the eight operations:

     CR    0 0 0   Count Within Record
     CCR   0 0 1   Chain Counts Within Record
     CD    0 1 0   Count Disregarding Record
     CDSC  0 1 1   Count Disregarding Record, Skip and Chain
     SCR   1 0 0   Skip, Count Within Record
     SCCR  1 0 1   Skip, Chain Counts Within Record
     SCD   1 1 0   Skip, Count Disregarding Record
     SCDSC 1 1 1   Skip, Count Disregarding Record, Skip and Chain

   A second primary source agreeing with the Reference Manual on a bit
   layout is worth having written down, and the eight mnemonics are
   what a CW pseudo-op would need if STRAP's CW is ever implemented --
   strap_asm raises "not implemented by this assembler yet" for it
   today, and the I/O programs build packed control words as raw DD
   values instead.

   THE I-BOX TAPES ARE THE BETTER FRONTIER and are left named rather
   than opened. They exercise instruction fetch, look-ahead and branch
   guessing -- a unit the model implements in earnest (StretchIBox.bsv,
   la_branch_guess, la_timing_*) and which ibox-1 and ibox-4 already
   found bugs in -- so unlike the I/O tape their first divergence would
   be a real answer either way.

   AND THEN THE ROUTINE'S OWN HEADER EXPLAINED BOTH RESULTS, which is
   worth more than another block would have been.

   p.180, verbatim: "THIS ROUTINE TESTS THE SEVERAL GATES AND REGISTERS
   LOCATED IN PANELS A1, A2, A3, A4 AND B1 OF FRAME 25, AND ALL OF
   FRAMES 26 AND 27. **ONLY THE FRACTION OPERATIONS ARE CHECKED. SAU
   HANDLING OF EXPONENTS IS NOT CHECKED.**"

   That is why the shift blocks found nothing and SRTE30 found a bug.
   Every other block of the routine builds its operand with a VFL load,
   which clears the exponent field, so every other block runs with an
   exponent of zero -- exactly as the header says. SRTE30 is the
   exception: it ADDS a one into IBM 10 to make the exponent odd, and
   that single deviation from the routine's own stated scope is what
   reached a path nothing else could.

   THE BLOCK THAT VIOLATED ITS ROUTINE'S HEADER IS THE ONE THAT FOUND
   THE FAULT. Recorded as a heuristic in its own right: a diagnostic's
   preamble says where its authors believed its coverage lay, and the
   places where a block does something its preamble disclaims are worth
   reading first.

   AND IT DOWNGRADES THE REST OF THE ROUTINE HONESTLY. What remains is
   fraction-path and shifter coverage, which F212 and F213 already
   exercise. Two candidates were checked against the model before
   transcribing rather than after:

     CHKL4 and CHKRST use `E+(N), SMANO` and `E+(U), SMANO` -- adding
     ZERO to the exponent, so E+ is being used purely to force (or
     suppress) a normalization of the 96-bit accumulator. That looked
     promising until the E+ arm turned out to carry a comment saying
     its 96-bit normalization was forced by F213A12, with the
     constants and the expected halves spelled out. Already covered;
     not transcribed.

   That is the discipline working in the cheap direction. "Is this
   block worth transcribing" is answerable before the transcription, by
   naming the model path it would reach and looking to see whether
   something already reaches it -- and the answer here was no twice and
   yes once, for seven rows that found a real bug.

   SRTE30 FOUND A BUG (p.195, 023666.40-023673.00), the first from the
   PAU routine and the reason for having transcribed any of it.

   It is seven rows. It loads a single fraction bit at IBM 59, then
   ADDS a one into IBM 10 -- the low bit of EM -- which makes the
   exponent +1, ODD. Every square-root case in the suite before it had
   an even exponent, because a VFL load leaves the exponent field zero;
   this is the first that does not. And its branch is BBZ where every
   other check uses BZB: BZB branches when the indicator is zero, BBZ
   when it is one, so this halts if the root comes back ZERO. Its
   message says what that would mean: "SHIFT R1-BIT LOST".

   THE MODEL HALTED, AS PREDICTED IN THE PROGRAM'S HEADER BEFORE THE
   RUN. p.95, verbatim: "When the exponent is odd, a one is added to
   the exponent prior to the division and the fraction is shifted right
   one position. Subsequently, the square root of the 48- OR 49-BIT
   FRACTION is obtained."

   FORTY-EIGHT *OR FORTY-NINE*. The shifted-out bit is not lost -- it
   becomes the radicand's 49th bit. fpSqrt held the radicand in a
   Bit#(48) and did `fr = fr >> 1`, which drops it, so a radicand whose
   only fraction bit sat at IBM 59 came back with a root of zero. The
   fix shifts the 96-BIT radicand instead:

       Bit#(96) rad = { a.frac, 48'b0 };
       if (pack(e)[0] == 1) rad = rad >> 1;

   and fpSqrt48 becomes a thin wrapper on a new fpSqrt96. Nothing with
   an even exponent changes, and nothing with an odd exponent and an
   EVEN fraction changes either -- only an odd fraction has a bit to
   lose -- which is why the suite went from halting to green with no
   other movement.

   WHY NOTHING FOUND THIS BEFORE, which is the part worth keeping. F219O
   is a store-root block and it passed; so did the fourteen single-bit
   positions and the four multi-bit perfect squares. All of them build
   their radicand with a VFL load, and a VFL load clears the exponent
   field, so all of them have an even exponent and none can reach the
   odd-exponent path at all. The path was not weakly tested; it was
   UNREACHABLE by every block transcribed, and no amount of more
   square-root cases of the same construction would have found it. What
   found it was a block that built its operand differently.

   THAT IS THE ARGUMENT FOR READING AHEAD RATHER THAN TRANSCRIBING IN
   ORDER. The ten single-bit cases on p.194 sitting between the sweep
   and this one would have added nothing; skipping them and taking the
   seven rows that construct their operand a different way found a real
   fault in the model.

   AND THE MULTI-BIT ROOT CASES AFTER IT (p.195,
   023636.40-023666.00), which are the first block in this session
   whose value over its predecessor was MEASURED rather than argued.

   CHKSSR's sweep pins where a root lands and nothing else -- every
   radicand is a single bit, so every root is an exact power of two.
   p.195 changes shape: four multi-bit radicands, each named in its own
   error exit, "SQ RT OF .1001----", ".011001---", ".110001----",
   ".11100001---". They are perfect squares whose ROOTS have two, three
   and four bits set:

     .1001      = (3/4)^2    -> .11        c00000000000
     .011001    = (5/8)^2    -> .101       a00000000000
     .110001    = (7/8)^2    -> .111       e00000000000
     .11100001  = (15/16)^2  -> .1111      f00000000000

   WHY THAT MATTERS FOR A RESTORING ROOT. Each step subtracts a trial
   value and keeps the bit only if the remainder stays non-negative,
   and the trial is built from the root SO FAR -- {root, 2'b01}, four
   times the root plus one. With a single-bit radicand exactly one
   subtraction succeeds, and it succeeds at a step where the root so
   far is still zero. So the sweep never exercises the step where a
   previously accepted root bit feeds the next trial. These four do,
   two and three and four times over.

   AND THE MARGIN WAS MEASURED, NOT ASSERTED. Injection T replaces the
   trial with a constant 1, which is what it degenerates to when
   previously accepted bits are ignored. Simulated first in Python over
   both blocks' radicands, then run on the model: ALL FOURTEEN
   single-bit cases pass unchanged, ALL FOUR multi-bit cases halt. The
   prediction and the measurement agreed exactly.

   THAT IS THE ANSWER TO "IS THIS BLOCK WORTH TRANSCRIBING". Not "it
   looks like more coverage" but: construct the fault the new block
   should catch and the old one should not, and check both. When the
   old block already catches it, the new one is rows without value.
   Here it is not.

   WHAT IS STILL NOT REACHED, so this is not read as more than it is:
   these radicands are perfect squares, so the root is exact and the
   remainder ends at zero. Nothing yet exercises how an INEXACT root
   truncates. The routine continues -- SRTE30 is a "SHIFT R1-BIT LOST"
   check and SRNDT begins a STORE ROUNDED sequence at 023675.40 -- and
   those are where to look next.

   AND THEN CHKSSR, WHICH IS THE SHAPE THAT WORKS (pp.192-193,
   023410.40-023462.00). After two blocks that measured as weakly
   discriminating, the right response was not to transcribe a third of
   the same shape -- SHFR3, SHFL1, SHFL2 and the rest differ only in
   the shift amount -- but to look for a block shaped differently.

   CHKSSR walks a single one-bit down the radicand and takes its square
   root at each position: "RDCND WAS ALL ZERO", "RDCND HAD 1 IN POS
   59", "... POS 57", down through 49 in the part transcribed here. It
   differs from the shift blocks in every way that mattered:

     * NO INDEX REGISTER. Every operand is a plain address, so none of
       the index blindness applies.
     * A SEPARATE ERROR EXIT PER CASE, each naming its own failure,
       rather than one shared CHKSZ.
     * It drives SQUARE ROOT bit by bit. F219O touched SRT exactly
       once; this exercises the 48-step restoring root at seven
       positions.

   AND IT DISCRIMINATES THROUGH ITS OWN BRANCHES, which no PAU block
   had yet. Two injections -- the root landing one bit position too
   low, and the odd-exponent pre-shift test inverted -- both halt it at
   SERS. No testbench assertion needed; the block catches them itself.
   Its run_tests entry has no ACCL/ACCR precisely because it does not
   need them.

   EXTENDED TO ITS FULL RUN: fourteen positions, IBM 59 down to 33,
   plus the all-zero case -- SRTE15's exit at 023541.40 is the last of
   them and SMANL1+.63 the last window the four-word table reaches at a
   one-bit stride. 128 rows, all verified.

   AND A LIMIT OF THE BLOCK WORTH STATING, since it bounds what the
   coverage means. A single bit at an ODD IBM position gives an EVEN
   fraction exponent, so every root here is an exact power of two.
   These fourteen cases pin WHERE the root lands -- which is what the
   injections confirm they catch -- but none of them exercises how it
   ROUNDS, because none has a remainder. An inexact radicand would be
   a different test and this block does not contain one.

   THE EXPECTED-VALUE TABLE IS ONE CONSTANT READ AT SLIDING OFFSETS,
   worth recording as a piece of 1960 test-writing craft. SMANL1
   through SMANL4 form a bit string whose 48-bit window starting at bit
   50 is 000001000000, at 51 is 000002000000, at 52 is 000004000000 --
   successive powers of two, one per case. Seven expected values out of
   four words, addressed as SMANL1+.50, +.51, +.52 ... Every one was
   computed here from the constants and checked against an integer
   square root before the first run.

   ONE TRANSCRIPTION ERROR, AND THE ORACLE CAUGHT IT IN THE USEFUL
   DIRECTION. The generated verify table had the operand offset field
   wrong: it is the offset DIVIDED BY TWO, so an accumulator offset of
   68 prints as 0010(42) octal and 70 as 0010(43), not 42 and 44. The
   assembler was right and my table was wrong. Worth saying because the
   listing oracle is usually described as checking the assembler; it
   checks the transcription just as often, and this time that is which
   way it fired.

   WHAT THE THREE PAU BLOCKS ADD UP TO. SHF0: blind to a wrong index,
   and with only one block also blind to a short loop; needs testbench
   assertions to say anything. SHFR1/SHFR2: still blind to a wrong
   index, and the assertions that rescued SHF0 are themselves blind to
   a short loop here, because CBR+ advances the value whether or not it
   branches. CHKSSR: catches both of its injections unaided. The lesson
   is not that indexed loop blocks are worthless -- they exercise the
   index machinery, and running them is how the blindness was found --
   but that WHAT A BLOCK CAN SEE IS A PROPERTY OF ITS SHAPE, and the
   shape is visible before transcribing it. Straight-line code with
   per-case exits and unindexed operands is worth more per row than a
   loop whose two sides move together.

   SHFR1 AND SHFR2 FOLLOWED, AND DISPROVED THE HYPOTHESIS THEY WERE
   TRANSCRIBED TO TEST (pp.180-181, 022400.40-022430.00). Encoding
   passed first time: thirty-four code rows and twelve data words.

   THE HYPOTHESIS. SHF0 is blind to a wrong index because its shift is
   zero, so its expected values ARE its inputs. SHFR1 and SHFR2 compare
   against SEPARATE tables -- WRDAR1/WRDBR1, WRDAR2/WRDBR2 -- so I
   expected them to catch an index fault that SHF0 could not, and wrote
   that into the program's header before measuring.

   MEASUREMENT SAYS NO. With the 24-bit VFL effective address ignoring
   its index register entirely, SHFR1 and SHFR2 STILL report no error
   and still reach their exit. The separateness of the table is
   IRRELEVANT. What blinds the block is that both sides -- operands and
   expected values -- are indexed through the SAME register: a wrong
   index selects entry 0 on both sides, and entry 0 matches entry 0.

   (e) CORRECTED. A block that indexes its operands and its expected
   values through one register cannot detect a wrong index, NO MATTER
   HOW MANY TABLES IT HAS. The first statement of this rule blamed the
   zero shift and the shared table; both were incidental. Only an
   assertion on state outside the block's own compares can see an index
   fault, which is what the accumulator checks are for.

   AND A SECOND MEASUREMENT THAT UNDERMINES THOSE CHECKS TOO, in this
   program though not in SHF0. Making CBR never take its branch, so
   each block runs ONE iteration instead of two, leaves EVERYTHING
   passing here -- including the accumulator assertion that caught the
   same injection on SHF0. The reason is that CBR+ adds one to the
   value field whether or not it branches. SHFR1's single pass uses
   entry 0 and still advances X1, so SHFR2's single pass uses entry 1,
   and the final accumulator is exactly what two full loops would have
   left. TWO BLOCKS RUNNING ONCE EACH ARE INDISTINGUISHABLE, AT THE
   END, FROM ONE BLOCK RUNNING TWICE.

   That is worth stating as its own caution: an assertion on final
   state measures the END of a computation, and a fault that changes
   the PATH without changing the endpoint is invisible to it. The
   accumulator checks are still worth having -- they catch the index
   fault that nothing else does -- but they are not a general
   substitute for the block's own branches, and this program shows the
   case where they are not enough.

   BOTH PREDICTIONS FOR THIS PROGRAM WERE WRONG, which is two in two.
   The value of writing them down first is entirely in that: neither
   error would have been visible if the injections had been run without
   a prediction to contradict.

   THE PAU GATES ROUTINE IS OPEN, one block of it: SHF0 (p.180 for the
   code, p.199 for the tables). Opened on the merits stated when the LC
   justification was retracted, not on that justification.

   IT IS THE FIRST LOOP IN THE SUITE. Everything before it is a
   straight line over a constant pool. This one loads an index register
   from a control word with LX, indexes BOTH its operands through it
   (WRDA($X1), WRDB($X1)), and closes with CBR+ -- count, branch and
   refill. SHF0 is the smallest block of the routine that has all of
   that, and it is self-contained for a reason: the shift is by ZERO,
   so the expected values ARE the input tables and no result table is
   needed. Every other block (SHFR1-3, SHFL1-3, ...) shifts by a real
   amount and needs its own WRDAR/WRDBR or WRDAL/WRDBL pair.

   THE ENCODING PASSED FIRST TIME, ALL TWELVE ROWS AND FOUR DATA WORDS,
   which is a stronger result than it looks. Nothing in the assembler
   was written for this routine, and the rows check three things no
   earlier table does: that an indexed VFL operand puts its index
   register in the second half-word (the "81" where an unindexed
   operand prints "80"), that XW lays VALUE, COUNT and REFILL where the
   machine reads them, and that CBR+'s count-and-branch encoding is
   right. IBM's own printed output agreed with all of it.

   AND THEN THE BLOCK TURNED OUT TO BE NEARLY BLIND, WHICH IS THE
   FINDING. It passes on the model. It also passes with the 24-bit VFL
   effective address IGNORING its index register entirely, and it
   passes with CBR never taking its branch so the loop runs ONCE
   instead of twice. Both measured, both predicted.

   (e) A BLOCK WHOSE EXPECTED VALUES ARE INDEXED BY THE SAME REGISTER
   AS ITS INPUTS CANNOT DETECT A WRONG INDEX. The self-consistency that
   makes SHF0 compact -- expected equals input, because the shift is
   zero -- is exactly what blinds it: a wrong index moves both sides
   together. And reaching the exit never required iterating at all.

   THE RULE THAT FOLLOWS, and it is new because nothing before this was
   a loop: WHEN TRANSCRIBING A LOOP, ASSERT ON STATE THAT ACCUMULATES
   ACROSS ITERATIONS. The suite entry checks the accumulator's FINAL
   contents -- WRDA[1] in the left word, WRDB[1] in the right -- and
   those two assertions are what both injections fail. Without them the
   program is close to vacuous on the model; with them it pins that the
   index register stepped and that the loop went round twice.

   Note what this is NOT. It is not a defect in the historical routine.
   On the real machine a loop that ran once would be a machine fault
   the surrounding SSIP framework and the other blocks would catch
   elsewhere; the block's job is to report a gate failure, not to
   audit its own control flow. It is a limit on what a block transcribed
   IN ISOLATION can tell us, and the fix belongs in the testbench, not
   in the transcription.

   ONE THING THE BLOCK ESTABLISHED IN PASSING: the accumulator's low
   half is zero before the `+(BU,64), WRDB($X1), 0` on the second
   iteration, since the sum equals WRDB[1] exactly rather than
   WRDB[0]+WRDB[1]. So a VFL LOAD of 64 bits at offset 64 clears what
   it does not write. Nothing had shown that before.

   STILL OPEN FROM THE REVIEW: the rest of (3) the literal 5'b01111
   means CM in the connective path and V+CR in the direct-index path,
   eleven occurrences, with the same collision for 5'b10111 and
   5'b00111; (3) execute() is 2,270 lines with a 13-arm case whose Fp
   arm alone is 1,038 -- and that arm already has its seam drawn, a
   no-operand store class and an operand-fetching arithmetic class, so
   splitting it is mechanical if done one arm at a time against the
   testbenches. Then R/, D/ and SRT -- R/ is
   p.94's "same process with dividends and divisors interchanged" and
   falls out of fpDiv, but it waits for a block that drives it. p.99
   also gives the remainder register a role nothing uses yet; D/ is
   what needs it. -- CLOSED by F219Y, which reads $RM and found two
   faults doing it; see that entry.

   WHERE THE SPLIT CAN ACTUALLY LAND, since the review's sketch of a
   "roughly sixty-line dispatcher" is out of reach from the arms alone
   and should not be quoted as the target. execute() is 984 lines
   today. The four arms still to move -- IoOp 202, Connective about
   154 after the progressive-index dedup, DirIndex 146, ImmIndex 103
   -- come to about 605, which leaves roughly 380: the preamble, the
   branch and miscellaneous arms, and the epilogue. That 380 is the
   honest target for finishing item (3). Getting below it would mean
   moving the preamble and the branch arms too, which is a different
   decision from the one the review argued for and should be made on
   its own merits rather than inherited from a round number.




   Its prologue is FSR1 (015772.00) and F210A1 begins at SAP11
   (015775.00): DL(U) FPK26, C0011 FK40+.12 into offset 20, then
   SRD(U) ROS, L(BU) FK35, CT0110(BU,60) ROS,4 -- "error if 1 not
   added in bit pos 60". So unlike everything since F204 this one is
   not a pure transcription: SRD is not implemented yet, and F210 is
   the diagnostic driving it. Still open in double
   precision: D+MG, D-, SRD, SLO, D*, D/, LFT -- the first real double-precision
   ARITHMETIC, which needs the 96-bit adder and the accumulator's low
   half as a genuine operand rather than something only cleared.
   Related nearby routine also located and runnable-with-effort: F203B
   "EXP RNG INDIC TEST" (p.52, octal 012260+) verifies the exponent-
   range indicators XPFP/XPH/XPL/XPU (set by ST, cleared by Z,$IND)
   via BB/BZB on the indicator register -- exercises this session's
   BB-on-indicator and Z,$IND-clear work.
   After F204A, run the add/subtract/multiply blocks to
   verify +/+MG/-/M+/* on real operands (result checked by a following
   K compare, the pattern already validated), then implement the open
   ops in the order the diagnostic reaches them: `*+` (multiply-add),
   `F+` (add to fraction), double precision, `SRT` (root), `LFT`,
   and finally `divide` (multi-cycle; the combinational form blows up
   elaboration — needs the serial/parallel E-box of item 5).
3. **The interrupt system** — the biggest single documented feature
   still absent, and a prerequisite for EXIC, storage protection,
   the timer, and any diagnostic that traps. Indicators → mask →
   left-most-one priority → the single "free" interruption instruction
   at IA+indicator#, IC not stepped; enable/disable via BE/BD. Ref.
   Manual pp.43-50, Blosk pp.16-17, Buchholz ch.10.
4. **Remaining instruction gaps** (mostly self-contained): EXIC
   (needs item 3's interrupt-state rules; `EX` itself is done as of
   2026-09-25), LVE/SVA/RNX/LVS, swap and
   backward Transmit + crossing-field VFL stores (needs a multi-cycle
   store), decimal VFL and radix conversion. Also finish Address
   Invalid for all operand classes (only FP today).
5. **Microarchitecture fidelity / the folklore** — the "cycle-accurate"
   half. Split the E-box into the real serial (SAU) and parallel (PAU)
   units sharing A/B and C/D; look-ahead data forwarding via the LAAR
   (today it drains/waits, no forwarding); per-level index-recovery
   levels with their real cost; the five ring-counter interlocks;
   ECC/parity check cycles; the Exchange as a real bus requester;
   the maintenance console. Validate against Perf. Char. vol.2
   measured timings (GERB2 etc.).
6. **DCP-scale transcription** — now unblocked on memory (BRAM, 98,304
   words). Remaining blockers are I/O and print macros: `CTL` SPACE
   FILE / WRITE TAPE MARK / BACKSPACE FILE, channel chaining/multi-
   block, and the `%IQSZ` print-formatting macros; then the
   self-contained Memory Compare (G5) and Panel Dump (H7) routines.
   See `docs/archival_inventory.md`.

Cross-cutting throughout: keep the regression suite green at every
commit; every timing claim carries a documented number; every new
feature gets a discriminating test proven by a reverted injection.

### 1c. Idiomatic Bluespec rewrite plan (mandatory -- AGENTS.md)

The model was one ~1450-line combinational `execute()` (the whole
E-box) inlined into a single monolithic `StretchCore.step()` rule. It
had to be rewritten to the structure of Bluespec's own RISC-V cores
(Piccolo/Flute): separate pipeline-stage modules, expensive datapath in
multi-cycle "box" sub-modules, off-pipe paths as separate rules.
Reference cores are studied (bsv/README.md item 9). The correctness
oracle throughout is the existing regression suite: every step keeps it
green (behavior unchanged) and is a committed milestone.

**Correction (2026-09-07), from reading Piccolo's own source rather
than describing it from memory.** Earlier revisions of this section and
of README item 9 said the target was "separate pipeline-stage modules
communicating through FIFOs". That is NOT Piccolo's idiom and the
wording was wrong. In `src_Core/CPU/CPU.bsv`, stages hand off through
combinational `.out` bundles and `enq`/`deq` methods inside one
`rl_pipe` rule -- `stage3.enq(stage2.out.data_to_stage3); stage2.deq;`
-- and the only FIFOs are at the edges: `f_reset_reqs`/`f_reset_rsps`,
the GDB `f_run_halt_*`/`f_gpr_*` pairs, and `f_trace_data`. Nothing
between stages. Anyone reading the old wording would have refactored
the model AWAY from the reference. See the audit at the end of this
section.

Staged, each step green and committed:

1. **E-box as a module.** Wrap `execute()` in a singleton module
   `mkEBox(st, io)` exposing `method ActionValue exec(...)`; the four
   (mutually-exclusive) call sites in `step()` call the shared method.
   Behavior-neutral scaffolding for the box structure. **Done**
   (suite green; build time unchanged at ~121s, as item 9 predicted).
2. **FP box.** Move the floating-point datapath (`StretchFP`) behind a
   singleton module `mkFPU`. Piccolo's `mkFBox` interface is the model:
   `method Action req(op, a, b)`, `method Bool valid`, `method result
   word` -- the stage issues `req` once, reports BUSY while `! valid`
   (stalling the pipe), then consumes `word`. Do it in two sub-steps so
   each stays green:
   - 2a (behavior-neutral): `mkFPU` with a COMBINATIONAL `compute`
     method that just dispatches to the existing `StretchFP` functions;
     `execute`'s FP arm calls `fpu.compute(...)`. Idiomatic structure,
     no timing change.
   - 2b (cycle-accurate, changes timing): make `mkFPU` MULTI-CYCLE
     (req/valid/word, a state machine reusing a small datapath -- the
     real serial SAU / parallel PAU), and have the E-box/look-ahead
     stall for it like Stage2 stalls on `! fbox.valid`. Update the
     timing-bound tests to the new cycle counts. This is cycle-accuracy
     item 5.
3. **VFL / connective / integer boxes.** Same treatment for the
   variable-field-length unit and the connectives (and eventually VFL
   multiply/divide), each a singleton module.
   **2026-11-25: the VFL boxes are ONE unit, `mkSAU`** (`fidelity_plan.md`
   A3 half (a)): the serial adder, the converter and the VFL multiplier
   merged, behaviour-neutral, as the serial arithmetic unit Buchholz
   p.208 describes, rather than three singletons. The connectives are
   still `connectiveOp`; the multiplier leaves for `mkPAU` (A4).
4. **Split `step()` into per-stage rules.** Replace the one giant
   method with an I-box (fetch/decode/prepare/index) rule, look-ahead
   rules, and the E-box interaction, communicating through registers
   -- the `rl_pipe` + off-pipe-rules shape. **Done** (suite
   green, every CYCLES<= bound unchanged). How the harness contract
   was kept: `step()` is now an `Action` that sends a `tick` pulse and
   every core rule is gated on it, so one call is still exactly one
   clock and the core never moves while the harness loads or inspects;
   the halt is a register the executing arms write, read through a new
   `halted()` method that the harness's run rule polls in its guard --
   which yields the same step count at halt as the old returned Bool.
   The rules: `rl_clock`, `rl_la_fetch` (look-ahead operand collect /
   fetch issue) and `rl_ic_controls` (1Y/2Y), every clock; then one of
   six `(* mutually_exclusive *)` decision arms, the old if/else-if
   ladder: `rl_recover`, `rl_io`, `rl_idx_write`, `rl_exec_resume`,
   `rl_au_remove`, `rl_prepare`. The intra-clock ordering the single
   method had implicitly is explicit in two places: the look-ahead
   levels are `mkCReg(2)` (collect on port 0, arms on port 1) and the
   Y buffers are `mkConfigReg` (the IC controls write them while the
   preparation arm reads them and writes `pcReg`/`branchSeq` that the
   IC controls read -- all pre-clock reads, which ConfigReg states
   without a scheduling cycle). Build time: ~121s, unchanged -- the
   arms are still elaborated in full, as item 9 predicted; the win is
   structure, and step 5 (stage modules) is where compilation units
   actually split.
5. **Stage modules.** Extract the I-box, the look-ahead, and the E-box
   into separate modules with interfaces (the `mkCPU_Stage1/2/3`
   shape), so no single rule elaborates the whole design.
   - **5a done: the core as its own compilation unit.** `(* synthesize
     *)` on `mkStretchCore` (Piccolo synthesizes `mkCPU` and each stage
     the same way). Measured: the core elaborates ONCE per suite run
     (~117s, `build/mkStretchCore.ba`) and every testbench then builds
     against it in ~0s elaboration + ~10s link, versus ~120s per
     testbench before -- the whole suite went from ~12 min to
     ~3.5 min. Two harness facts fell out of the boundary: (i) bsc must
     assume the harness could call the exported bus-channel methods in
     a ticked clock, so `fire_when_enabled` is off `rl_la_fetch` and
     `rl_ic_controls` (the harness never does; the suite's CYCLES<=
     bounds are the check, and `bsv/check_schedule.py`, run by
     `build.sh` on the `-show-schedule` output, fails the build if any
     core rule is ever blocked by another core rule); (ii) a parent
     rule may not call `setPC`
     together with a `mem` method (bsc orders `rl_prepare` between
     them: KPNS #29 "dynamic scheduling"), even from exclusive case
     arms -- `StretchSmoke.bsv`'s setup now has `setPC` in its own
     rule, as `gen_tb.py`'s runners always did.
   - **5b done: stage modules inside the core.** `StretchIBox.bsv`
     holds `mkInstrBuffers` (the 1Y/2Y buffers with their IC controls:
     `advance(pcw, restart)` once per clock, `lookup(word)` for the
     preparation arm) plus the instruction classification and the
     I-box hazard test as functions; `StretchLookAhead.bsv` holds
     `mkLookAhead` (the four-level ring: `collect()` every clock,
     `levels/head/tail/count/headLevel`, and the three mutations the
     arms perform -- `retireHead`, `load`, `cancelAll`);
     `StretchTiming.bsv` holds the time-budget tables as functions.
     The stages take the storage interface as a module argument and
     are flattened into the synthesized `mkStretchCore`, exactly the
     Piccolo `mkCPU_Stage1/2/3(gpr_regfile, csr_regfile, ...)` shape;
     the core's rules are now orchestration (`rl_la_fetch` is
     `la.collect()`, `rl_ic_controls` is `ibuf.advance(...)`) plus the
     six decision arms calling the stages' methods. StretchCore.bsv
     went from 884 to 573 lines. Behavior-neutral: suite green, every
     CYCLES<= count unchanged. `mkEBox` keeps taking the storage and
     I/O interfaces as module arguments, so it too is flattened; to
     make the E-box its own compilation unit it would have to route
     its storage traffic through exported request/response methods
     instead of calling `st` directly -- the real `mkFBox` shape, a
     larger change, and only worth it together with steps 2-3.
   - **5c done: the E-box as a request/busy/result box.** `mkEBox` now
     owns the operand-read bail/resume state that was the core's
     `execPending`/`execPrefetch`/`auActive`: `start(pc, len, di,
     words, n, owner)` returns the result at once (Valid) or issues the
     operand read, holds the instruction and reports `busy` /
     `busyFor(owner)`; `canResume` says the word is back; `resume()`
     collects it, re-runs, and either completes or bails again for a
     second word. The core's arms are now `ebox.start`/`ebox.resume`
     calls plus the retire-or-advance-the-counter decision by owner
     tag; the bare `exec` stays for the preparation arm's side-effect-
     free operand-address probe. This is the mkFBox req/valid/result
     protocol with the box's multi-cycle time being its operand
     fetches (the arithmetic itself is still one clock: step 2b, the
     serial/parallel unit timing, remains the optional refinement).
     Behavior-neutral: suite green, every CYCLES<= count unchanged.
   - **5d done (2026-11-16): the first arithmetic box behind the
     same bail -- the divider.** `execute()` gains a third answer,
     `NeedBox DivReq`, and an argument `Maybe#(DivRsp) boxResult`;
     `mkEBox` instantiates `mkDivBox` (StretchPAU.bsv (was StretchDivBox.bsv)) once, issues
     the request on `NeedBox`, holds the instruction exactly as for a
     read (`boxWait`), and `canResume()` is "read answered OR box
     answered". VFL `/` first (the 96-bit combinational `/` and `%`,
     118,755 LUT4 + 22,896 CCU2C alone), then FP `/`, `R/`, `D/` (three
     inlined copies of `fpDivFrac`'s 96 unrolled steps) onto the same
     box and the same bail: `fpArithClass` reports the fractions to
     divide in a new `FpCommit.divReq` and takes the answer as
     `divQR`; `fpDivFrac` survives only as the testbenches' reference.
     The E-box time is held fixed: the box's clocks are taken off the
     E-box budget (`ebox.boxClocks()` in `rl_exec_resume`). **The
     overlap is not**: while the box runs, the held level stops
     `rl_prepare` executing I-box instructions, which used to overlap
     the countdown. Measured: 8 of the 16 FP-divide decks are +1 to
     +16 clocks, mostly in proportion to the box's clocks (re-measured
     at 48 and 96 bits a clock). The f217a (+2) and f217c (+1)
     residues are constant and unexplained. No CYCLES check moved; the
     table is in StretchPAU.bsv (was StretchDivBox.bsv)'s header. **Next for this step:**
     let `rl_prepare` run independent I-box instructions during a box
     wait (`prepareExec` already knows whether one would bail for a
     read and overwrite `held`). Call sites: `execute()`'s two callers in
     `mkEBox` (`start`, `resume`), `vflIntOp`, `fpArithClass` (and its
     test harness `StretchFpCommitTest.bsv`), and `fpDiv`/`fpDivDouble`,
     which now take the quotient and remainder as an argument and
     report what to divide (`boxDvd`/`boxDvs`). Two scheduling facts surfaced and are
     recorded in the box: its state must be CRegs with the rule on port
     0 and the methods on port 1 (otherwise bsc G0096, dynamic
     scheduling, because `resume()` both polls and requests), and no
     method may carry an implicit condition (one on `response` became
     the condition of all of `resume()` and stalled every read).
     Remaining: make the box's count the time (Table 2, R23-9732 figs
     3.8.15/3.8.19 -- see the box header's open item on two clock
     periods per pass), then multiply, SRT and the `/ 10` chain of the
     binary-to-decimal conversion (96 constant divides in the
     generated Verilog), which are the next combinational giants.
   - **5e (2026-11-18): `vflIntOp`'s datapath into a box, stage 1 --
     the binary multiply.** AGENTS.md's mandatory rewrite applied to the
     largest remaining function. `mkVflBox` (StretchVflBox.bsv) is the
     fourth box behind the same `NeedBox` bail (`BoxReq.BoxVfl`,
     `boxKind` 3, `vflOf(boxResult)`), instantiated once in `mkEBox`.
     Stage 1 moves the two inlined 48 x 48 -> 96 multipliers, VFL `*`
     and `*+`, into it. THE RATE IS SOURCED: Buchholz printed p.208
     (PDF 233), VFL binary multiply "performed by the parallel unit";
     printed p.210 (PDF 235), "12 bits of the multiplier are handled in
     one cycle"; and p.211
     (PDF 236), "the four cycles when multiplicand multiples are added"
     with the carry-propagate add "during the last cycle" -- so four
     clocks, request at T, answer at T+4. Behaviour-preserving by the
     NeedOperand contract: the asking run writes nothing (every
     accumulator write is on the answered run; the indicators of the
     asking run are discarded at execute()'s foot), and the box is asked
     only after every operand and refill read, so no read moves.
     Timing: the box's clocks come off the E-box budget as for the other
     boxes (binary `*` is charged 36 + 2s or more, `*+` 46 + 2s or more,
     against the box's 4). The hold cost the divider measured -- a held
     level stops I-box instructions overlapping the countdown -- was
     MEASURED here against baseline runs of the same programs with
     `STRETCH_HALT_REPORT=1` (gen_tb.py; every program's halt clock and
     read count, pinned or not). **RESULT: NOTHING MOVED** in what was
     compared: (a) the 48 `run_program.sh` runs in run_tests.sh whose
     deck contains `*(` or `*+(` (33 VFL/mixed, 15 FP), (b) the 15 MCP
     and binary-loader runs (MCP's own bootstrap, ASSIGN, past T MOVE,
     pp.17-19, the eight loader decks) -- every halt clock and read
     count identical to a baseline copy of master dc5331e, 63 of 63 --
     and (c) the Python-driven model runs of the 7030 STRAP II
     (check_strap2_7030*.py: the same "model steps" to the step, up to
     70,810,942) and the SMAC (pass/fail only). Other suite programs
     were checked through their pins only; at stage 2 all 322 halt
     reports of the suite were identical to stage 1's. Why the hold
     costs no clock here was NOT traced; the likely
     reason is that none of these programs has an I-box instruction
     ready to overlap the first four clocks of a multiply's countdown
     (36 + 2s or more), where the FP divides the divider moved did. The
     full suite is green with every pin as it was. This is NOT a proof
     for programs the suite does not have: a `*` followed at once by
     I-box work that used to fit inside the first four clocks of its
     countdown would now wait for them.
     **Line counts** (`StretchExecute.bsv`, raw / non-comment):
     `vflIntOp` 2325 / 906 before, 2343 / 914 after. It is LONGER: the
     arms are operand-fetch boilerplate and citations around one
     multiply line each, and the bail adds a branch. What left is the
     hardware (two 96-bit combinational multipliers), which is the
     "expensive datapath" row of the 1c-audit, not the "stage body"
     row. The others are unchanged: `execute()` 1535, `fpArithClass`
     730, `ioOpExec` 434, `dirIndexOp` 427, `connectiveOp` 352,
     `fpStoreClass` 348.
     **Stage 2 (structure only, its own commit):** the 22-line operand
     fetch ladder (`prefetchCount` / `fieldCrosses` / `needsRead`) that
     nine arms -- L/LWF, +/+MG, *, LFT/*+, /, KR/KFR, LCV, LTRCV, LTRS --
     repeated verbatim is one pure function, `vflFetchOperand`,
     returning the field, the slots used and the word to read; each arm
     calls it in four lines. ST and M+ keep their own (their RMW reads
     interleave with the store). `vflIntOp` 2343 / 914 -> **2181 / 752**
     (the function itself, 58 lines with its contract, sits above it).
     Same hardware: BSV inlines functions.
     **Stage 2b (2026-11-19, structure only, two commits):**
     `connectiveOp`'s C/CT/CM main path calls `vflFetchOperand` too (its
     ladder was the same one; CM keeps the words it read for the write
     back), and the read-modify-write arms -- ST/SRD's three ladders,
     M+/M+MG/M+1, and CM's refill path -- share `vflRmwNextRead` /
     `vflRmwNeed`, the one order they read in (the field's word, its
     second if it crosses, then the refill word). Each commit: the full
     suite green and all 330 `STRETCH_HALT_REPORT` halt reports (cycles
     and reads) identical to a batch42 (3ab7949) baseline. Line counts
     (raw / non-comment; a function counted from its `function` line to
     `endfunction`, `execute()` to its closing `endactionvalue;`, which
     gives 1519 on batch42 -- the 1535 above was the same function with
     a different boundary, not a longer one): `vflIntOp` 2181 / 752 ->
     **2176 / 747**, `connectiveOp` 352 / 159 -> **332 / 136**,
     `execute()` 1519 / 391 unchanged.
     **Stage 3 (2026-11-19): the binary add, through `mkDecBox`.**
     Buchholz printed p.208 (PDF 233) puts the VFL add, "binary or
     decimal", in the SERIAL unit. That is not the parallel unit
     `mkVflBox` models. Printed p.209 (PDF 234) gives the serial unit one
     adder, with "a decimal-correction circuit ... switched into the data
     path when decimal addition or subtraction is specified". So the
     binary `+`/`+MG` sum is a `binary` mode of `mkDecBox`, not a variant
     of `mkVflBox`:
     - the correction is off and complementing is inversion;
     - the passes and clocks are the decimal ones (4, or 8 to recomplement);
     - `boxKind` is unchanged.
     The arm keeps the alignment and the Partial Field rule (`binAlign`).
     It takes the sign and the Lost Carry from the box's carry. `*+`
     keeps `binAccAdd`. Verified:
     - the box test has 15 vectors and two measured injections;
     - the indicator deck gained injection i7, which fails B1, B2 and B10;
     - the full suite is green, and no pin or value moved.
     Nine unpinned halt clocks moved, by +4 to +75 (bsv/README.md has the
     table). The atlas `+`/`+MG` mean residual went from -0.72 to -0.70.
     Three (BU,8,8) cells each got about one clock worse. The cause was
     TRACED, and it is the hold's length, set by the box's chosen rate:
     - either the resume clock takes `rl_prepare`'s slot exactly when the
       I-box would load the next level;
     - or, with the look-ahead full, the level leaves 4 clocks later, so
       the next crossing operand arrives late.
     A one-pass-a-clock box removes both. p.209's own rate (0.6 µs a byte
     pair) and the overlap are open in `docs/NEXT.md`, "THE BINARY ADD'S
     BOX HOLD". Line counts: `vflIntOp` 2176 / 747 -> 2200 / 754, because
     the arm gains its ask branch; `connectiveOp` 332 / 136 and `execute()`
     1519 / 391 are unchanged.
   - **5f (2026-11-19): `fpArithClass`'s datapath into a box, stage 1 --
     the multiply.** `mkFpBox` (StretchPAU.bsv (was StretchFpBox.bsv)) is the fifth box behind
     the `NeedBox` bail (`BoxReq.BoxFp`, `boxKind` 4, so `boxKind` and
     `boxKindOf` are now three bits; `fpOf(boxResult)`), instantiated
     once in `mkEBox`, with `mkVflBox`'s shape. Stage 1 moves the three
     inlined 48 x 48 -> 96 multipliers and their normalizers: `*`
     (fpMul), `D*` and the product of `*+` (fpMulDouble). StretchFP.bsv
     splits each into `fpMulProd` / `fpMulDoubleProd`, which take the
     product as an argument; the box forms the product twelve multiplier
     bits a pass and applies them, and fpMul / fpMulDouble remain only as
     the one-step reference its testbench checks against. The arm sets
     `FpCommit.fpReq`; execute() bails on it as on `divReq`, and the
     answered re-run hands the answer in as `fpAns`. THE RATE IS
     SOURCED, as in 5e: Buchholz printed p.208 (PDF 233), FP fraction
     work in the parallel unit; p.210 (PDF 235), "12 bits of the
     multiplier are handled in one cycle"; p.211 (PDF 236), "the four
     cycles"; and Perf. Char. Vol. 1 Table 2 (printed p.3-3, PDF 21),
     `*` and `D*` "4 cycles (norm. <= 6)" of execution. So the box takes
     4 clocks. The instruction's time is unchanged: eboxClocks' 9 for
     `*`/`D*` (Table 2's 5 + 4) and 20 for `*+`, with the box's clocks
     taken off it in rl_exec_resume as for every box; no `OVERRAN`
     report in the suite.
     Verified: `tests/run_fpbox_test.sh`, 11 vectors bit for bit against
     the one-step reference, two literal fractions, the literal clock
     count 4, and four injections whose OBSERVED failure sets are in the
     box header (shift by 11: all but the zero multiplier; top bit of
     each group dropped: all but 7 and 8; a/b swapped into the result
     functions: only 9 and 10; an extra idle pass: all 11 on clocks). The
     shift-by-11 injection in the real file (reversed, confirmed with
     cmp) also fails the transcribed diagnostic decks that reach the box
     through the core: jb_af1c F214A (`*`), F214D (`*` indicators) and
     F216B (`*+`) each fail on SEN and PC (the error stop, half-word
     1416, instead of PASS). Full suite green, no pin and no value moved.
     **TIMING: eleven unpinned halt clocks moved, all later; read counts
     identical in all 366 halt reports** (`STRETCH_HALT_REPORT=1`
     against a batch48 7590ec8 baseline run the same day):

     | run | before | after | delta |
     |---|---|---|---|
     | ZM's normalized term and exponent bound | 146 | 158 | +12 |
     | ZM on the DOUBLE multiply | 146 | 158 | +12 |
     | Every FP operation but MULTIPLY clears ZM | 526 | 566 | +40 |
     | FP multiply indicators (F214D) | 887 | 911 | +24 |
     | FP multiply and add sign and modifiers (F216B) | 711 | 774 | +63 |
     | FP multiply and add indicators (F216D) | 806 | 834 | +28 |
     | Buchholz B.3, matrix multiplication | 973 | 982 | +9 |
     | C22-6578 Problem 3.3 Method 1 | 1471 | 1475 | +4 |
     | C22-6578 Problem 3.3 Method 3 | 1414 | 1487 | +73 |
     | C22-6578 Problem 3.4 Method 1 | 1449 | 1533 | +84 |
     | C22-6578 Problem 3.4 Method 2 | 2378 | 2462 | +84 |

     (2026-11-26, fidelity_plan.md A4 step 3: a further data point for
     this hold cost.  `*+` became one chained request to mkPAU,
     multiply then add pass, so the box answers in 5 clocks, not 4.
     The halts moved: F216B 774 -> 790, F216D 834 -> 836 and B.3
     980 -> 986, each measured as the chain's by a switch-off run.  The
     mechanism is still not traced.)

     CAUSE: THE SCALING IS MEASURED, THE MECHANISM IS NOT TRACED. With
     the box at 24 bits a pass (2 clocks, a scratch edit of
     `FpMulGroup`, since reverted and confirmed with cmp) ZM's normalized
     term went 146 -> 152 and Problem 3.4 Method 1 1449 -> 1509; at 48
     bits (1 clock) 149 and 1450. So the cost comes from the hold's
     length, the box's latency, and is not a double charge. The likely
     mechanism is the divide box's, traced there on F217B
     (StretchPAU.bsv (was StretchDivBox.bsv) header): the old combinational arm wrote the
     product and the indicators in the clock the instruction left the
     look-ahead, so an I-box consumer right behind it (`fp_zm_terms`'s
     `BZB,$ZM` / `BB,$ZM` after each multiply) ran during the 9-clock
     countdown, and now it waits for the box's answer. Five decks are
     exactly +4 per multiply in the source (source lines, not executed
     counts): `fp_zm_terms` and `fp_zm_terms_double` 3 each, `fp_zm_cleared`
     10, F214D 6, F216D 7. Only `fp_zm_terms` was read for its
     consumers. Problem 3.4 Method 1 is not linear in the box's clocks
     (+84, +60, +1 at 4, 2 and 1), so a consumer's wait alone does not
     explain it; F216B (+63, four `*+`) was not run at the other
     rates. Both are open. THE ATLAS DID NOT MOVE: Perf. Char. Vol. 2's
     FP `*`, `D*` and `*+` pages (PDF 52, 53, 57, 83, 84, 88; 960 cases,
     a thousand back-to-back copies each), compared case by case from
     `atlas_oracle.py --tsv`: every case's model time within 0.004 clock
     of the baseline's. These moves are a
     model artifact in both directions: the old numbers let a consumer
     see a result before Table 2's four execution cycles were over, and
     the new ones let it see the result after 4 of the instruction's 9.
     Neither is sourced; what a dependent I-box instruction should wait
     for is the look-ahead interlock question in docs/spec_lookahead.md,
     and getting the overlap back is the divide box's open item
     (`rl_prepare` in the resume clock), in `docs/NEXT.md`.
     Line counts: `fpArithClass` 730 / 303 -> 745 / 310 (raw /
     non-comment; the arms gained the request and the comment), and the
     three multipliers and normalizers left the E-box rule for one 48 x 12
     multiplier in the box. Remaining classes for later stages: the FP
     add/subtract (fpAdd / fpAddDouble, including `*+`'s sum), the square
     root, and the merge with `mkVflBox` (one parallel unit, p.208;
     `docs/NEXT.md`, "ONE PARALLEL-UNIT MULTIPLIER").
     **Stage 2 (2026-11-19): the add's datapath.** `+`, `+MG`, `M+`,
     `M+MG`, `D+`, `D+MG` and `F+` ask `mkFpBox` (`FpReq.FpAdd`) for the
     alignment shift, the 97-bit sum and the post-normalization: four
     of the five inlined copies of a 96-bit shifter, adder, magnitude
     comparator and normalizer left the E-box rule for one in the box
     (the fifth is `*+`'s fpAddDouble, below) (Buchholz printed
     p.210, PDF 235: "the shifter and adder extend to 96 bits"). fpAdd and
     fpAddDouble (StretchFP.bsv) are split three ways: a PREPARATION
     (`fpAddPrep` / `fpAddDoublePrep`: Fig. 23's flagged rules, the
     "difference exceeds 95" rule, the p.87 noisy extension), which
     answers those cases itself and makes no request; the DATAPATH; and a
     FINISH (`fpAddFinish` / `fpAddDoubleFinish`). fpAdd / fpAddDouble
     remain as preparation + `fpAddSumRef` + finish, the one-step
     reference. The box's adder is a different circuit from the
     reference's: p.210's "1s complement form with automatic end-around
     carry ... always converted to absolute-value form", complementing the
     PRE-SHIFTED operand and recomplementing when it was the larger (Perf.
     Char. Vol. 1 Table 2 note 1, printed p.3-6, PDF 24); the reference
     compares and subtracts the smaller magnitude. THE RATE: one clock,
     Table 2's minimum execution, "1 cycle (norm <= 6)" (printed p.3-3,
     PDF 21). The shifter's step ("up to four positions to the right and
     up to six positions to the left at one time", p.210) is NOT walked:
     Table 2 charges the repetition ("1 cycle for each additional
     pre-shift of 4", "2 ... for each additional norm. of 6", "2 ... if
     recomplement"), eboxClocks still charges the flat 5, and walking it
     in the box without that charge would only lengthen the hold -- the
     data-dependent add time is `docs/NEXT.md`'s open item "Make the FP
     values data-dependent", and the box is now where its counts are.
     That the four pre-execution cycles fall before the request is an
     INFERENCE from Table 2's two columns. `*+`'s sum stays in the arm:
     a second box trip on the re-run would be handed the multiply's
     answer ("good for one run only", mkEBox), so it needs a chained
     request. COMPARE (fpCompare) and the square root are not moved.
     **Measured before building (a scratch spike, a one-clock box
     returning fpAdd's answer, discarded):** three pinned FP decks
     (`fp_to_memory_laar` 786 with twelve `M+`, `fp_internal_operand`
     204, `prep_floor` 361) did not move, and the atlas's add pages
     (PDF 42, 43, 46, 47, 62, 69, 70, 73, 74, 77, 78, 93, 100, 101; 2,304
     cases) moved by at most 0.0045 clock a case. The spike's deck list
     was INCOMPLETE (it matched `CYCLES=` only on a deck's own line): the
     built stage moves the pin of `fp_mplus_ds_not_df` (printed p.51 item
     a), **981 -> 985**; it was NOT re-pinned, and the LEVEL RELEASE
     (below) gives the overlap back. The one-clock rate was chosen to keep the hold as short as
     the bail allows.
     **THE MOVED PIN, TRACED** (a per-clock `$display` of rl_au_remove /
     rl_exec_resume / rl_prepare in a scratch tree, with and without the
     box): at clock 218 the arithmetic unit removes an `M+`'s level; with
     the add inline it completes there and at 219 rl_prepare starts the
     `NOP` behind it (ibusy 0); with the box it is held, 219 is the
     resume clock, and the `NOP` starts at 220. Every clock after moves
     by one; the deck's five adds cost +4. Letting rl_prepare share the
     resume clock would NOT recover it: an I-box instruction is not
     started while `ebox.busyFor(OwnerLA)` (one `held`, shared by
     execute()'s two call sites in mkEBox, `start` and `resume`), and the
     level is still held at 219. Only releasing the
     level at the request would. The pin is a MODEL pin ("CYCLES and
     MEMREADS are MODEL behaviour", run_tests.sh); no page gives either
     number, and the sources that speak to it favour the old overlap,
     not the new wait: Perf. Char. Vol. 1 printed p.3-16 (PDF 34), "the
     local autonomy of the major units ... the I-box, the look-ahead
     (LA), the E-box", and p.3-17 (PDF 35), "the decoding time for
     average floating point sequences is completely overlapped by
     concurrent E-box execution time". Neither states when an I-box
     instruction behind an E-box one may EXECUTE, so neither sources
     985 or 981. It is NOT re-pinned: 985 is the model's box hold, not a
     7030 number, and the pages that speak to it lean toward the old
     overlap; the LEVEL RELEASE below recovers it and the pin passes at
     981.
     Verified: `tests/run_fpbox_test.sh`, 17 add vectors built by the
     preparation (shifts 0-4, 7, 47, 48, 95; carry out, LC, recomplement,
     exact cancellation with M+'s tie, a 47- and a 91-place
     normalization, the three forced zeros, F219A1 and F208D5, and
     exact cancellations through both `M+` and `+`) bit for bit against
     fpAdd / fpAddDouble, seven hand-worked literals, the literal clock
     count 1; six injections whose OBSERVED failure sets are in the box
     header (no end-around carry: a3, a9, a14; no recomplement: a4, a8,
     a15, a16; the alignment one short: eight; the forced zero off: the
     three forced zeros; the cancellation sign rule off: a16 only; an idle
     pass: all 17 on clocks). The end-around-carry
     injection in the real file (reversed, cmp clean) fails jb_af1c F204B
     (`M+` sign modifiers) on SEN and PC (the error stop, half-word 1416)
     through the core. Full suite, STAGE 2 AS FIRST BUILT (without the
     level release): the run (`STRETCH_HALT_REPORT=1`, against a
     same-day baseline run of batch49 2c1b098, both complete, 368 halt
     reports each) passes every section but ONE: `FAIL cycles = 985, want
     981 +- 0 (981..981)` in "FP M+ / M+MG ON A PROTECTED WORD" (and the two
     expected `UNREPRODUCED` p359 DD(N) lines). All 89 `CYCLES` pins were
     also run on the stage on their own: 88 pass. Read counts are
     identical in all 368 halt reports; no `OVERRAN` line. **Eighteen halt
     clocks moved:**

     | run | before | after | delta |
     |---|---|---|---|
     | FP M+ / M+MG on a protected word (PINNED 981) | 981 | 985 | +4 |
     | Every FP operation but MULTIPLY clears ZM | 566 | 570 | +4 |
     | FP M+ indicators (F204D) | 2094 | 2103 | +9 |
     | FP +MG unchanged registers and LS (F205C/D) | 778 | 781 | +3 |
     | FP M+MG indicators (F206D) | 1581 | 1586 | +5 |
     | FP add double indicators (F208D1-D6) | 448 | 453 | +5 |
     | FP add double exp range (F208D7-D11) | 682 | 684 | +2 |
     | FP add double magnitude indicators (F209D1-D5) | 591 | 596 | +5 |
     | FP add double magnitude LS indicator (F209D6-D9) | 340 | 343 | +3 |
     | FP add double magnitude forced zero (F209E9) | 97 | 98 | +1 |
     | C22-6578 Problem 3.3 Method 1 | 1475 | 1477 | +2 |
     | C22-6578 Problem 3.3 Method 3 | 1487 | 1489 | +2 |
     | C22-6578 Problem 3.4 Method 1 | 1533 | 1560 | +27 |
     | C22-6578 Problem 3.4 Method 2 | 2462 | 2292 | **-170** |
     | C22-6578 Problem 3.9 Method 1, less / equal / greater (3 runs) | 156 | 157 | +1 each |
     | C22-6578 Problem 3.9 Method 2, less | 213 | 214 | +1 |

     Only the pinned deck and Problem 3.4 were traced; the other +1..+9
     rows are CONSISTENT with the pinned deck's mechanism (an I-box
     instruction behind an add waits for the resume clock) and were not
     traced. **PROBLEM 3.4, TRACED (2026-11-19), box vs inline at 2c1b098,
     both methods**: a per-clock `$display` of every removal, resume and
     I-box start, and of every request memCtl puts on the bus with each
     store's data (scratch trees). THE BEHAVIOUR IS UNCHANGED: the same
     sequence of removals and I-box starts, the same stores with the same
     data in the same order (56 in Method 2, 55 in Method 1), the same
     multiset of bus requests, every check passing. Only the order in
     which two requests reach ONE storage unit changes. Method 2: each
     pass's `M+(N),ANS` stores into ANS (word 40) and the CB's taken
     branch fetches LOOP (word 36), and both are unit 0 of the four-way
     interleave (Buchholz §14.1; StretchMemory `unitOf`, `a[1:0]`). Inline
     the store is made in the removal clock, and memCtl gives a queued
     store the bus before any read, so the fetch waited out the unit's
     cycle behind it; with the box the store is made a clock later, the
     fetch reaches the unit first, and the next pass starts ten clocks
     sooner: -10 + the one-clock hold = **-9 a pass** (store clocks shift
     0 ... +1, +8, -8, -1, -17, ... -170). Method 1 (`M+` inside the loop
     body, no such collision a pass): **+1 a pass** (the hold), and at the
     last pass the order flips the other way (the 2Y fetch of word 41
     before the store into word 45, both unit 1): +7; 20 + 7 = +27. Both
     are timing, not path: the -170 is a bank collision the inline add's
     earlier store had and the box's does not. Which order the 7030's
     storage bus gave the two is not modelled from a page (memCtl's store-first
     priority is the model's), so neither 2462 nor 2292 is sourced. THE ATLAS DID
     NOT MOVE: the add pages above, on the built stage, every case within
     0.0045 clock of the baseline (`atlas_oracle.py --tsv`, case by case).
     Line counts: `fpArithClass` 745 / 310 -> 767 / 322 (raw /
     non-comment): the four arms gained the request and the comment.
     **THE LEVEL RELEASE (2026-11-19, confined 2026-11-20, same
     milestone).** In the clock mkFpBox has ANSWERED for a look-ahead
     level, the resume YIELDS once per request (`resumeYielded`) if
     rl_prepare would START AN I-BOX instruction (rl_prepare's own
     ladder, hoisted to module level as `prepPc`/`prepPrepared`/
     `prepInstrStored`/`prepProgressivePending`, and `iboxHazard` clear),
     and rl_prepare may start that ONE instruction BESIDE the held level
     (`!busyFor(OwnerLA) || yieldToPrepare`; StretchCore's `yieldToPrepare`
     note; mkEBox start()'s "beside" refusal; `EBox.fpBoxWaiting`). mkEBox
     runs it only if it completes at once and REFUSES it, with no effect,
     if it would need a read or a box (one `held`; execute() commits
     nothing on a bail, which start()'s read path already relies on). The
     E-box's time does not move: the resume charges `ebudget - boxK`, and
     boxK counts the yielded clock. NOT a second execute() call site: the
     beside start uses start()'s, in a clock the resume does not fire.
     THE INTERLOCK: the level stays in the look-ahead until the resume
     retires it, so `iboxHazard` holds back an I-box instruction that reads
     or writes what it writes, exactly as for any pending level.
     **CONFINED, 2026-11-20, for two measured and sourced reasons.** The
     first version (c823af2) also (i) started I-box instructions BESIDE
     during the box's hold clocks (`|| fpBoxWaiting()`) and (ii) yielded
     for an E-box-class load or an indicator branch's guess. (ii) moved
     the atlas -- the Vol. 2 timing pages are the printed timing oracle --
     the wrong way: PDF 100-101's `M+` EXTERNAL columns up to +0.62 clock
     a case further from the page (ni_ext median +6.31 -> +6.94), and gave
     an untraced +1 to ch.3 item 4. (i) commits instructions before the
     held level's indicators are set, and the 7030 does not let a program
     see that on an interruption: Ref. Manual printed p.48 (PDF 51), "at
     the end of the operation during which the indicator is turned on";
     Perf. Char. Vol. 1 printed p.3-23/3-24 (PDF 41-42), "All changes in
     the index registers and/or index indicators due to the advance
     processing by the I-box must now be undone", "The interruption action
     is quite similar to branch recovery"; Buchholz §15.6 (printed
     pp.246-247, PDF 271-272); Ref. Manual printed p.9 (PDF 12). The model
     cannot undo, so nothing beside the box during its hold clocks is
     allowed. The one instruction beside the ANSWERED level is not what
     the pages describe either; it is kept because the add had exactly
     that overlap inline (the 981 pin). **WHERE A BOX-HELD MULTIPLY'S
     INTERRUPTION LANDS** (`decks/fp_box_interrupt_landing.strap`, MODEL
     fact; the pages' answer is nothing after the multiply): case 1 (the
     I-box running ahead) two trail LVIs committed, counter 4236 -- they
     ran ahead of the level before ZM came on, the window armInterrupt's
     note states for any pending level; case 2 (the I-box held back to
     the multiply) one, counter 4251. Measured in the deck's earlier NOP
     form in scratch trees: case 1 the same at 7590ec8 (inline), 2c1b098
     and c823af2; case 2 none late inline, one late from 2c1b098 on -- the
     multiply box moved it, not the release; untraced. The gap is
     docs/NEXT.md's "AN INTERRUPTION RAISED BY A BOX-HELD LEVEL".
     p.51 item a's DS-not-DF is decided in execute(), untouched, and
     `fp_mplus_ds_not_df` passes (its DS and DF routines run as pinned).
     NOT DONE: the divide, decimal and VFL boxes do not release their
     level. **Discriminating, OBSERVED 2026-11-20 with each injection in
     the REAL files, reverted by the exact inverse edit and cmp IDENTICAL
     to a saved copy** (the sets are also at the run lines):
     `fp_box_release_interlock` -- iboxHazard dropped from both release
     paths -> `zout` only (the `Z,$L` behind a `+` ran beside it; the
     `LX,$X1,$L` needs a read and is refused); start() not refusing a
     bailing beside instruction -> CYCLES 1151 only (was 1153); beside
     starts in the hold clocks too -> CYCLES 1142 only (c823af2's value);
     the release off -> the 981 pin at 985 (2026-11-19).
     `fp_box_interrupt_landing` -- beside starts in the hold clocks too ->
     CYCLES 422 only (was 424; the landing unmoved on this deck);
     rl_prepare also waiting while an interruption is due -> the step cap,
     hung at PC 4236 with WHERE, WHERE1 0 and X10 unset (X6, X7 set). No
     observed injection moves the landing alone.
     **Full suite on these files** (`STRETCH_TAPE` private,
     `STRETCH_HALT_REPORT=1`, run after the last edit to any file): see
     the commit message for its FAIL lines and halt-report diff. The
     halt clocks below were measured with a targeted run of every row of
     this and stage 1's tables on the final files, before that suite.
     **Halt clocks against the 2c1b098 baseline (stage 1 only)**: of the
     rows measured, eighteen halt reports moved, no pin:

     | run | 2c1b098 | stage 2 as first built | first release (c823af2) | confined release | delta |
     |---|---|---|---|---|---|
     | FP M+ / M+MG on a protected word (PINNED 981) | 981 | 985 | 981 | **981** | 0 |
     | Every FP operation but MULTIPLY clears ZM | 566 | 570 | 570 | 570 | +4 |
     | FP M+ indicators (F204D) | 2094 | 2103 | 2103 | 2103 | +9 |
     | FP +MG unchanged registers and LS (F205C/D) | 778 | 781 | 781 | 781 | +3 |
     | FP M+MG indicators (F206D) | 1581 | 1586 | 1586 | 1586 | +5 |
     | FP add double indicators (F208D1-D6) | 448 | 453 | 453 | 453 | +5 |
     | FP add double exp range (F208D7-D11) | 682 | 684 | 684 | 684 | +2 |
     | FP add double magnitude indicators (F209D1-D5) | 591 | 596 | 596 | 596 | +5 |
     | FP add double magnitude LS indicator (F209D6-D9) | 340 | 343 | 343 | 343 | +3 |
     | FP add double magnitude forced zero (F209E9) | 97 | 98 | 98 | 98 | +1 |
     | Buchholz B.3, matrix multiplication | 982 | 982 | 980 | 983 | +1 |
     | C22-6578 Problem 3.3 Method 1 | 1475 | 1477 | 1471 | 1476 | +1 |
     | C22-6578 Problem 3.3 Method 3 | 1487 | 1489 | 1414 | 1452 | -35 |
     | C22-6578 Problem 3.4 Method 1 | 1533 | 1560 | 1554 | 1560 | +27 |
     | C22-6578 Problem 3.4 Method 2 | 2462 | 2292 | 2292 | 2292 | -170 |
     | C22-6578 Problem 3.9 Method 1, less / equal / greater (3 runs) | 156 | 157 | 157 | 157 | +1 each |
     | C22-6578 Problem 3.9 Method 2, less | 213 | 214 | 214 | 214 | +1 |
     | C22-6578 ch.3 item 4, an FP operand and store at address 8 | 140 | 140 | 141 | 140 | 0 |

     (The two new decks have no baseline: `fp_box_release_interlock`
     1153, `fp_box_interrupt_landing` 424.) THE CONFINEMENT COSTS MOST OF
     WHAT THE FIRST RELEASE GAVE BACK of stage 1's multiply hold: c823af2
     returned Problem 3.3 Methods 1 and 3 exactly to their pre-stage-1
     clocks (1471, 1414); confined, Method 1 is 1476 and Method 3 1452,
     and B.3 is 983, a clock LATER than with no release at all (982;
     untraced). Problem 3.4 Method 1 is stage 2's 1560. Those were the
     hold-clock beside starts, which the interruption sources rule out.
     The ch.3 item 4 +1 is gone with the E-box-class yield. The 981 pin,
     the add's case, is kept. Problem 3.4 Method 2's -170 and Method 1's
     move were TRACED at stage 2 as first built (above); Problem 3.3
     Method 3's and B.3's moves at c823af2 were checked for behaviour
     (stores with their data, in order, base vs c823af2, scratch trees):
     identical. The consumer decks (`fp_zm_terms` 158, `fp_zm_cleared`,
     the jb_af1c F2xx rows) did NOT move with either release: each has a
     consumer straight behind the add or multiply (`BB,$ZM`; `SIC,SEN`
     then an indicator branch), which must wait for the box's answer.
     THE ATLAS, on this build against 2c1b098 (`atlas_oracle.py --tsv`,
     case by case, all sixteen FP add and multiply pages, PDF 42, 43, 46,
     47, 57, 62, 69, 70, 73, 74, 77, 78, 88, 93, 100, 101): every case
     within 0.0045 clock; the `M+` EXTERNAL medians are the baseline's,
     +3.97 (PDF 69) and +6.31 (PDF 100) (StretchTiming's laarStorePost
     note).
   - **5f (2026-11-20): INTERRUPTION RECOVERY, first milestone.** WHAT
     THE PAGES SAY IS RESTORED: Perf. Char. Vol. 1 printed p.3-22 (PDF
     40), an I-box instruction's level "may be an index recovery level
     containing the old contents of an index register to enable the
     restoration in case of unexpected interruptions"; printed p.3-23/3-24
     (PDF 41-42), on "Interruption" as on a wrong branch, "All changes in
     the index registers and/or index indicators due to the advance
     processing by the I-box must now be undone ... The correct
     instruction counter value is also shipped back to the I-box. The
     interruption action is quite similar to branch recovery"; Buchholz
     §15.6 (printed pp.246-247, PDF 271-272): the units "stop preparing
     and executing more instructions", each level "for which the
     instruction unit has previously modified an index word" gets the old
     contents as a pseudo store, and "the proper instruction-counter
     setting is sent to the instruction unit to return that unit to the
     point in the program at which interruption occurred"; PDF 63, "I-box
     is house-cleaned except the index storage ... Recovery information is
     shipped back to the I-box. This includes all index register recovery
     information and the interrupted IC value". So: the index words, the
     index indicators and the instruction counter; and the younger levels
     are not executed. Nothing is said of storage, which the 7030's I-box
     does not write ahead (its stores go through store levels, §15.3).
     THE MECHANISM, reusing the wrong-way recovery's: the snapshot that
     recovery took for a guessed branch is now taken for EVERY level at
     its load (`ixRec`, one `IxRecov` per slot: the 16 index words, the
     indicators, and the counts of I-box instructions and I-box stores
     started so far), and the branch's recovery reads its slot's record
     (`recoverSlot`; `xSnap`/`indSnap` are gone; `undoAdvance` is the one
     restore for both). A completing level leaves its record in
     `lastRet` with what it wrote itself (`keepX`: progressive indexing's
     index, a store or tail write into words 16-31; `ownInd`). When an
     interruption becomes due (a rising `interruptDue()`) in the two
     clocks after a level completes -- the model's latch, measured: the
     rise comes at +2 -- `rl_int_recover` cancels the younger levels,
     clears a pending guess, restores the index words and index
     indicators if any I-box instruction started after the level's load,
     sets the counter to the instruction after the level and refetches;
     rl_interrupt then takes the interruption there, as before. In those
     two clocks the next level is not removed into the E-box (`intWin`,
     only with the system enabled); the I-box may prepare, which the
     recovery undoes. NOT RECOVERED, loud (a `$display`): an I-box store
     (`isIboxStore`) started after the level's load -- it cannot be taken
     back, and re-running the counter would run it twice; the interruption
     is then taken late, after the drain, as before. Not for any other
     source of interruption. No time is charged (no page gives one).
     FPGA COST: four 1,104-bit records and a fifth copy in `lastRet` replace one 1,088-bit snapshot (about 4.5 K more flip-flops).
     THE LANDING (`decks/fp_box_interrupt_landing.strap`, re-pinned to
     the pages): case 1 counter 4234, case 2 4249, no trail register set
     (was 4236 with X6, X7; 4251 with X10). Case 2's sourced counter is
     4249, not the 4250 the deck's header and this plan said: the LX at
     4249 shares the multiply's word and is the next instruction. CYCLES
     424 -> 426 and MEMREADS 36 -> 40: TRACED by injection (J8 below):
     without the recovery's own refetch the deck gives 424 / 36 with every
     other pin unchanged: the refetch at the restored counter, thrown away
     by rl_interrupt's restart at the routine. Kept, because without it
     the counter would move with no restart when no interruption follows.
     NEW DECKS: `int_recovery_undo` (A: a younger `L(U)` level behind the
     multiply cancelled, accumulator = the product; B: a VFL level raising
     VF with three LVIs ahead of it; C: a progressive VFL level raising TF,
     a NOP ahead of it, its own X4 += .16 kept) and `int_recovery_resume`
     (the routine returns: D, the younger level and a `V+I` run exactly
     once after it; E, `LX/V+I/SX` with the LX and V+I ahead, recovered,
     CNT 1; F, the same with all three ahead behind an older divide: the
     store guard, CNT2 1, taken late).
     DISCRIMINATION (observed, real file, exact inverse edit, cmp
     IDENTICAL; failure sets in tests/run_tests.sh at the three run
     lines): J2 undo dropped -- land x6 x7 x10, undo x6 x8 x9, resume x5
     (counted twice); J3 cancelAll dropped -- undo whereb CYCLES MEMREADS,
     resume CYCLES MEMREADS; J5 keepX dropped -- undo x4 only; J6 store
     guard dropped -- resume cnt2 x2 (counted twice) CYCLES MEMREADS; J8
     refetch dropped -- land CYCLES MEMREADS only; J1b window off -- land
     back to master's answer, undo whereabc x6, resume CYCLES MEMREADS; J1
     arm forced off -- hangs (step cap); J4 removal hold dropped -- NOTHING
     moves (no deck reaches it: a completing level charges `ebusy`); J7
     recoverSlot+1 -- nothing (each guessing branch was the head level);
     J7b rl_recover's restore dropped -- la_branch_guess X1 only; J9
     foreign-indicator guard dropped -- nothing in any deck run.
     HALT CLOCKS against master 857fb21 (`STRETCH_HALT_REPORT=1`, both
     suites complete): the table is in this milestone's commit message
     (it was made from the final suite run, after the last file edit).
     THE ATLAS (Vol. 2 FP add/multiply pages, PDF 42-101, `atlas_oracle.py
     --tsv`, 2560 cases): the TSV is byte-identical to master 857fb21's
     (exact 899, 35%; mean -0.13; mean |resid| 1.52 clocks). Nothing moved.
     WHOSE INDICATOR (found on review, 2026-11-20): `interruptDue()` names
     an entry, not who raised it, so an I-box instruction run ahead that
     raised its OWN indicator in the window would have been recovered
     before and raised again on return. Guard: `rl_int_watch` counts
     (`otherSeq`) every non-index indicator rise outside the clock after a
     level's completion (or in it, beside an I-box start); one since the
     level's load means no recovery. Conservative, and unreached by any
     deck (injected off, J9: nothing moves).
     THE SMOKE TEST (found by the suite, 2026-11-20): merging the kept index
     words by reading them (`snapshotIndex()`) in `rl_int_recover` ordered
     that rule before `writeWord` (which writes them), hence `getPC` /
     `halted` before `writeWord`, a restricted pair that broke
     StretchSmoke's setup rule. `restoreIndex` now takes the keep mask and
     only writes; method relations otherwise identical to master's.
     MOVED PINS (all MODEL, all J1b-attributed: the recovery window off
     gives back master's numbers exactly; every landing checked to be the
     instruction after the level): `fp_mplus_ds_not_df` 981/103 ->
     1056/113, `cwf_df_fetch_type` 6031/569 -> 6110/581,
     `vfl_cross_protect` 1196 -> 1225, `vfl_refill_df` 1115 -> 1155 --
     the instructions run ahead of each DS-raising level re-run after the
     return; the refetch's share by J8. Unpinned halt clocks also moved
     (commit message): two by +1 with no recovery line (`df_fetch_suppress`,
     `int_timing_bracket`), given back by J1b and not by J4; the likely
     mechanism, UNTRACED, is a recovery with nothing to give back still
     holding rl_interrupt one clock.
     NOT DONE (docs/NEXT.md "AN INTERRUPTION RAISED BY A LEVEL"): I-box
     stores ahead (the fix moves enabled timing); the level release's
     hold-clock beside starts stay confined -- recovery now undoes their
     index changes but not a store, so lifting it is its own risk; a BD
     in the latch clocks; other sources; housecleaning time; level
     occupancy.
   - **5f (2026-11-20): INTERRUPTION RECOVERY, second milestone: AN I-BOX
     STORE GOES INTO A STORE LEVEL.** WHAT THE PAGES SAY OF A STORE RUN
     AHEAD: Perf. Char. Vol. 1 printed p.3-20 (PDF 38), "All 'to-memory'
     operations involving the main memory from the 7030 CPU are prepared
     by the I-box and accomplished by the look-ahead", and "In the case of
     I-box store type instructions (SX, SV, SC, SR, SVA, R, RXZ, T, SWAP,
     etc.) the store operands are already available during I-box
     processing time and can be converted to ECC check bits during
     shipment to LA"; Table A-2 (PDF 69; docs/spec_lookahead.md 1.7): SX,
     Z, SV, SC, SR, SVA and a taken SIC each load a "store" level (LAAR
     "yes"). Buchholz §15.3 (printed p.240, PDF 265): the store-check
     counter "designates the next level from which an operand is to be
     sent to storage", the counters advancing level by level; §15.5
     (printed p.246, PDF 271): "The arithmetic-bus counter first tests
     whether an interrupt is waiting, which would cause the present
     sequence to be abandoned"; §15.1 (printed p.230, PDF 255): the units
     "may be working on instructions which may never recur after the
     interruption and which, therefore, should leave no traces"; and
     printed p.229 (PDF 254), "A store operation causes the result to be
     returned to an available level in the look-ahead unit and then to be
     sent to storage". So the store is not undone: it was never made. The
     model wrote it at once. THE MECHANISM: an I-box store into core
     storage (word 32 up) that completes while a level is pending, in the
     two clocks after one completed with the system enabled, or with a
     recovery owed, still executes as before, but StretchStorage keeps its
     write (`captureStore(slot, word)`, one register per look-ahead slot)
     and the core loads a STORE LEVEL at the tail (`LaStore`, storeAddr =
     the word). Everything that sees levels sees it: younger readers wait
     (levelHolds, waitFor, the instruction-word compare), a drain waits,
     cancelAll housecleans it (its register is never released and is
     rewritten by the next capture into the slot). `rl_store_retire`
     releases the write when the level is the head, outside the two
     latch clocks and with no recovery owed -- the same gate the E-box
     removal has -- in an arm clock, with no E-box time and no further
     I-box time (p.3-22's "0.9 to 1.2 us to process an LA level
     corresponding to I-box instructions" is charged for no I-box level in
     this model and is not started here). `storeSeq` now counts only the
     I-box stores MADE ahead, so the `stored` guard is the backstop for
     what is not held: stores into words 0-31 (7-15 wait on a pending
     level by iboxHazard; 16-31 are in the recovery record; 1-6 are not),
     KC/LVE (isIboxStore counts them), a T/SWAP/RNX word when the
     look-ahead is full, and everything with the switch off. T/SWAP and
     RNX (and EXIC's step) hold each stored word in a store level of its
     own since fidelity_plan.md A9 step 8 (StretchCore `storeRowLevels`,
     ON 2026-12-05; the E-box and mkXmitBox report the word in the clock
     they write it; decks/store_row_levels.strap). No suite run reaches it now (no "an I-box store ran
     ahead" line). NOT MODELLED: the LAAR for these levels (Table A-2 says
     "yes"; the model's one LAAR is FP-only); a not-taken SIC still gets a
     store level, with nothing captured (Table A-2: "SIC store level will
     not exist if branch is not taken"). A held word is not forwarded: an
     older reader must see storage as it is, and no younger one passes
     the level.
     NEW DECK `int_recovery_store` (G: SX run ahead of an interrupting
     multiply behind an older divide; H: SV, which reads first and
     completes in rl_exec_resume; I: an SX in the two latch clocks after
     the multiply completed, nothing older pending): the stored words stay
     0, the landing is the instruction after the multiply (4236, 4250,
     4262), the trail registers stay 0. `int_recovery_resume` case F now recovers (its store was the
     open case) and still counts once.
     DISCRIMINATION (observed; failure sets at the run lines in
     tests/run_tests.sh): K1 deferIboxStores := False (real file, exact
     inverse edit, cmp IDENTICAL) -- store deck wheregi/stwghi/x6-x10,
     CYCLES 564, MEMREADS 43 (case G's interruption lost to the BD, H's and
     I's late), resume CYCLES 561 / MEMREADS 56 only; K2 the retire's
     window gate dropped -- store deck stwg stwh CYCLES 595 MEMREADS 48,
     resume cnt2 x2 (counted twice); K4 no capture -- store deck stwg stwh
     stwi CYCLES 592, resume cnt2 x2; K5 storeNeedsLevel's window terms
     dropped -- store deck wherei stwi x10 CYCLES 592 MEMREADS 48 (case I),
     nothing on the other decks (all in the real file, exact inverse
     edit, cmp IDENTICAL).
     MOVED PINS (all MODEL, all given back by K1 with every value check
     passing): `int_recovery_resume` 561/56 -> 612/60 (case F recovers and
     its trail re-runs), `index_after_level` 2896 -> 2875, and
     `negative_effective_address` 811 -> 827 (812 with only the LVE wait
     injected off, K8: its LVEs wait 15 clocks for store levels); both are
     I-box stores behind pending levels whose writes no longer sit in the
     store queue (which holds every read off while non-empty) and whose
     levels retire in an arm clock -- from the mechanism, not a per-clock
     trace. THE LVE WAIT (`lveBehindStore`, a MODEL rule): LVE reads a
     chain of words and iboxHazard tests only the first, so an LVE waits
     while a store level is pending (the pages drain the look-ahead for
     LVE only with its address in index storage, Tables 4-9 IR column).
     UNREACHED GUARD, recorded: K6 (headReady's `kind != LaStore`
     dropped) moves nothing on the recovery decks, index_after_level or
     negative_effective_address; K7 (the full-look-ahead wait in
     rl_prepare dropped) moves only index_after_level's CYCLES
     (2875 -> 2797, values pass).
     HALT CLOCKS against master (the 7a1065f suite log, whose bsv/ is
     byte-identical to master's; `STRETCH_HALT_REPORT=1`; only sections
     that print a halt report are compared, so `index_after_level`, whose
     CYCLES pin moved, is outside it): the table is in this milestone's
     commit message, made from the final suite run. Two unpinned MCP runs
     move (`PAST T MOVE` 6339176 -> 6339172, `MCP's OWN IOD DECK`
     6734474 -> 6734458, MEMREADS unchanged); K1 gives both master numbers
     back.
     THE ATLAS (Vol. 2 PDF 42-101, every FP page, `atlas_oracle.py --pdf
     42 ... --pdf 101 --tsv`, 9406 cases): the TSV is byte-identical to
     master's (2da597e's bsv/, run the same way). Nothing moved.
     NOT DONE: the LAAR and p.3-22's per-level time for I-box levels; the
     IX-Rec. levels' occupancy (an index change ahead is still undone from
     the record, not a level); other interruption sources; a BD in the
     latch clocks.
   - **5f stage 2 (2026-11-23): THE CONFINEMENT LIFTED -- the I-box starts
     beside a box-held level in the box's HOLD CLOCKS too**, not only in
     the clock the box answered. The confinement (2026-11-20) stood in for
     the undo the 7030 does on an interruption (Perf. Char. Vol. 1 printed
     p.3-24; Buchholz §15.6), which the model lacked for a store made
     there; since the store level (second milestone above) it has it. Two
     parts, each with its switch in StretchCore: (a) `liftHoldClocks` --
     `besideHold` (the FP box holds a look-ahead level, no resume ready)
     opens rl_prepare's E-box gate; mkEBox start() still refuses an
     instruction that needs a read or a box; (b) `uncountRefused` -- an
     instruction start() refuses is not counted as an advance (advSeq,
     iboxAt) and holds nothing (storeSeq, the store level).
     THE ATLAS DECIDES (Vol. 2 PDF 42-101, all 9406 cases, `atlas_oracle.py
     --tsv`): byte-identical to master's, so the lift stays.
     MOVED PINS (MODEL; each given back by HA, `liftHoldClocks := False`,
     real file, exact inverse edit, cmp IDENTICAL, values passing):
     fp_box_release_interlock 1153 -> 1142 (its 2026-11-20 number back),
     fp_box_interrupt_landing 426 -> 425, int_recovery_resume 612 -> 611.
     HB (`uncountRefused := False`) moves nothing on any of the seven FP
     and recovery decks: unreached, kept (counting an instruction that did
     nothing is wrong in kind).
     NEW DECK `fp_box_hold_store`: A, an SX in an interrupting multiply's
     hold clocks (seen there with a temporary $display, removed) leaves no
     trace; B, beside a multiply that does not interrupt, is made; C, a
     SIC not taken stores nothing. HA: CYCLES 313, MEMREADS 28 only; K1:
     wherea 4237, stwa 1, "NOT recovered".
     TRIED AND BACKED OUT: Table A-2's "SIC store level will not exist if
     branch is not taken", as a switch (`sicLevelIfTaken`): with it
     removed no deck moved (fp_box_hold_store's case C, also with an LVE
     after the SIC to wait on store levels, and the six FP/recovery decks),
     so it had no pin to attribute; recorded in NEXT.md.
   - **5f stage 3 (2026-11-23): THE DIVIDER, THE DECIMAL ADDER AND THE VFL
     MULTIPLIER RELEASE THEIR LEVEL** as the FP box does: in the clock the
     box answers and in its hold clocks. mkEBox `laBoxWaiting()` names the
     box a look-ahead level waits on (boxKind 0 divider, 1 decimal adder, 3
     VFL multiplier, 4 FP box); StretchCore `boxReleases` gates
     `yieldToPrepare` and `besideHold` on it, with one switch per box
     (`releaseDivBox`, `releaseDecBox`, `releaseVflBox`). THE PAGES: Perf.
     Char. Vol. 1 printed p.3-16 (PDF 34), "the local autonomy of the major
     units", "Each major unit is responsible for processing at top speed as
     long as there is data to process"; printed p.3-18 (PDF 36), "The
     processing time of I-box instructions can be largely overlapped by
     concurrent E-box action". No page was found that exempts the serial
     (VFL, decimal) unit or the divider. The radix converter (DCV, boxKind
     2) stays confined: not measured. Interruption recovery and the store
     levels already key on the held level, not on the box, so they cover a
     level any of these holds (K1 and IH below).
     NEW DECKS `div_box_release`, `dec_box_release`, `vfl_box_release`: L,
     the box's level interrupts (XPL from an FP divide, p.85-86; PF from a
     decimal add, p.60, and a VFL multiply, p.67) and the trail run beside
     it is undone; S, an SX started in the box's hold clocks (seen with a
     temporary $display: div pc 4250, dec 4249, vfl 4250, each `yield=0`)
     waits in a store level and is cancelled; T, I-box work beside the held
     level; I, the interlock (an LX and a Z of the accumulator wait for the
     answer). The divider deck uses an FP divide: its walk holds the box 17
     clocks, where the VFL divide holds it 4 (96 bits at 24 a clock) and
     the decimal adder and VFL multiplier 3 -- too short for the I-box,
     which charges about 10 clocks an instruction, to reach much beside
     them.
     OBSERVED INJECTIONS (real file, exact inverse edit, cmp IDENTICAL;
     each over all three decks): RDIV moves only div_box_release's CYCLES
     866 -> 891; RDEC only dec_box_release's 859 -> 867; RVFL only
     vfl_box_release's 945 -> 949; K1 (`deferIboxStores := False`) makes
     each S case's store and leaves it unrecovered (stws 1, wheres later);
     IH (iboxHazard skipped beside a held level) fails each I case's zout.
     FOUND ON THE WAY: with no NOPs before case L's BD the divider deck lost
     its interruption (WHEREL 0, X7 = X8 = 1): the trail ran beside the
     walk and the BD came in the two clocks after the level, NEXT.md item
     3. A switch refusing BE/BD/BEW beside a held level was tried and moved
     nothing there (the BD was not beside the level), so it was backed out.
     THE ATLAS DECIDES EACH BOX (`tests/atlas_oracle.py --tsv`, all 27,644
     cases, on the merged tree, against master 3997745's bsv/ with the same
     generator; 2026-11-24): 347 cases move, all on the VFL decimal pages
     (PDF 116-121, 127-131, 143-158, 171-181), none by more than 0.0063
     clocks a copy; 175 come closer to the printed time and 172 go farther,
     the sum of |residual| over them 819.769 -> 819.745 clocks, the mean
     over the atlas 3.6984 unchanged, the exact count 10,989 unchanged.
     Per box (one switch False, the 26 pages re-run, real file, exact
     inverse edit, cmp IDENTICAL): RDEC gives all 347 back to master's
     value; RDIV and RVFL give back none and move nothing else there.  So
     the divider's and the VFL multiplier's releases leave the atlas where
     it was, and the decimal adder's holds it (a net 0.024 clocks closer);
     all three are kept.
     MOVED PINS (MODEL; each given back by its switch's injection, real
     file, exact inverse edit, cmp IDENTICAL, values passing):
     int_recovery_undo CYCLES 558 -> 550, MEMREADS 48 -> 46 (RDIV gives
     558 / 48 back; RDEC and RVFL do not). HALT CLOCKS against master (the
     hold-lift suite log, master 3997745's bsv/; `STRETCH_HALT_REPORT=1`):
     besides that deck and the three new ones, two unpinned MCP runs move
     one clock, `PAST T MOVE` 6339172 -> 6339173 and `MCP's OWN IOD DECK`
     6734458 -> 6734459, MEMREADS unchanged; RDEC gives both back, RDIV
     and RVFL do not.
   - **5g (2026-11-30, fidelity_plan.md A8 part (a)): THE I-BOX'S
     PREPARATION STAGES AS MODULES.** `StretchIBoxStages.bsv`:
     `mkYZTransfer` (Y-to-Z transfer and decode; was the core's
     `preparedAt`), `mkIndexModify` (index fetch + modification +
     word-boundary crossing, one `ZMod` bundle; was `carryIndex` /
     `prepareExec` / the `da`, `da2` derivation inline in rl_prepare),
     `mkPrepSequencer` (the preparation time and its holds; was the core's
     `ibusy`, `redecodeAfterHold`, `xholdPc`, `serialPaid`, `serialPc`,
     now `pseq.remaining / runOn / charge / redecode / holdAt / paySerial
     / paidFor / discard`), `mkIndexStore` (the index write-back port; was
     `pendingIdxWrite`, rl_idx_write's body). The stages are R23-9732's
     sequencers (Figs 3.1.6-3.1.24, `ibox_la_spec.md` §2.1, §8) and Blosk's
     I-box cycles (TR00.722 pp.13-14, 31). Flattened into mkStretchCore,
     no `(* synthesize *)`, no register or wire added between stages: the
     same registers (all `mkReg`, as before) in the same clocks.
     VERIFIED: the mkStretchCore `-show-schedule` output is identical to
     580bea6b's after removing the instance prefixes (`ixs_`, `pseq_`) and
     bsc's `__h` numbering; the warning census (G0010 74, G0036 26, G0117
     48 in StretchCore) unchanged; `check_schedule.py` clean; every
     `HALTREPORT_ALL` line of the full suite identical, in order, to
     580bea6b's (fidelity_plan.md §A8 records the run). NOT DONE HERE (part (b),
     timing): the stages still all happen in the level's load clock with
     their time charged afterwards as `pseq.remaining`; index storage's
     destructive read and two-cycle write; the updated-indicator register;
     the five counters (`fidelity_plan.md` §A8 has the state).

Note on the ~120s build: profiling (item 9) showed elaborating the
E-box logic ONCE is the cost, and neither replication nor the FP
arithmetic specifically is it -- so the primary payoff of this rewrite
is idiomatic structure and cycle-accuracy; a build-time win is likely
(splitting across modules/rules and genuinely multi-cycle iterative
units reduce per-rule elaboration) but is to be MEASURED at each step,
not assumed.

**Reassessment (2026-09-04), which reorders the above.** The FP box
(step 2) is LOWER value for Stretch than the Piccolo comparison
suggested, for two measured reasons: (a) Stretch already models FP as
multi-cycle in TIMING via the E-box time budgets (`ebusy`/`eboxClocks`/
`iboxCycles`), so a real multi-cycle FP unit would largely duplicate
that; (b) the FP datapath is not the elaboration cost (item 9's stub
experiment). Boxing combinational FP into a module is also not more
idiomatic than keeping it as `StretchFP` functions -- Bluespec cores
use plain functions for combinational ALU work (`EX_ALU_functions`) and
reserve modules for genuinely multi-cycle units. So the REAL remaining
"weird Verilog" for Stretch is the monolithic `step()` method itself:
one giant rule doing fetch + look-ahead + execute + I/O. The
highest-value idiomatic work is therefore steps 4-5 (split `step()`
into per-stage RULES, then STAGE MODULES with register hand-off,
the `rl_pipe` + off-pipe-rules shape), not step 2. Step 1 (E-box as a
module) still stands as the foundation; steps 2-3 (multi-cycle boxes)
become an OPTIONAL cycle-accuracy refinement, done only if/when a
serial iterative unit is wanted, not as the primary idiom fix. The hard
part of 4-5 is that `step()` returns a "halted" Bool per call to the
test harness (`gen_tb.py`), and its state updates (pcReg, the four
look-ahead levels, execPending, the Y buffers) are interdependent and
currently atomic in one method -- splitting them into rules that keep
the exact cycle behavior and the harness contract is the work.

Concretely, "the same" means these things, each with a primary source:

| Aspect | Real machine | Source |
|---|---|---|
| Memory | 16,384-word units, 2.1 µs read-write cycle, each with its own addressing and data registers; typical system 6 units: 4 interleaved (consecutive addresses in different units) for data + 2 interleaved for instructions | Buchholz ch.14 §14.1 (p.202); Blosk fig.1 |
| Memory bus control unit (MBCU) | Arbitrates 8 requesters with priority exchange > disk > look-ahead > instruction unit; accepts one store/fetch per 0.3 µs; returns a word ~1.6 µs after request when the unit is free; holds requests for busy units; each request carries a 3-bit return address (which Y register or LA level) | Buchholz §14.3 (pp.205-206); Blosk p.19 |
| Instruction unit (I-box) | ICR (19 bits) with +2 adder giving n..n+3; two 64-bit instruction/data buffers 1Y, 2Y; index storage: 17-word × 73-bit core array (word 17 = timer/clock) with one data register XR; preparation/execution register ZR (64 bits + 3-bit P for progressive indexing); working register WR (19 bits); 24-bit index adder with in-buses A (IC, WR, XR, ZR, complementable) and B (Y registers, ZR); shared I checker; up to six instructions in progress | Blosk TR00.722 pp.7-15, fig.3 |
| I-box responsibilities | Fetches and checks every instruction; indexes (normal and progressive); pre-decodes; executes index arithmetic, branches, transmit and misc itself; initiates operand fetches for FP/VFL and loads them into look-ahead; monitors all addresses against the boundary registers; runs the interrupt mechanism; steps the timer/clock | Blosk pp.4-6, Appendix B |
| Branch guessing | Conditional branches on arithmetic results are assumed *not* taken; the I-box continues; index-indicator branches (CB family, B on XF/XVLZ/XVZ/XVGZ/XCZ/XL/XE/XH) are resolved in the I-box from an "updated indicator register" of eight triggers | Buchholz §14.3 p.207, §15.2 p.238; Blosk p.17; Perf. Char. vol.1 p.3-22 |
| Look-ahead (LA) | Four levels, each: op code, 8 tag bits (level filled, level checked, internal operand, IC valid, LA op code, word-boundary crossover, no-op, from), 15 indicators, instruction counter, 64-bit operand; five ring counters (instruction-unit, operand-check, transfer-bus, arithmetic-bus, store-check) advancing under interlocks; one look-ahead address register (LAAR) with forwarding; all stores to memory and internal registers performed by LA; index-recovery pseudo-store levels; recovery ("housecleaning") on interrupt or wrong-way branch | Buchholz ch.15 §15.3-15.6 (pp.238-247), figs 15.6-15.10 |
| Arithmetic unit (E-box) | Serial unit (VFL add/subtract, connectives, FP exponent) and parallel unit (FP fraction add/multiply/divide, VFL multiply/divide), sharing the 128-bit accumulator A/B and 128-bit operand register C/D; slave to LA (receives op + operand, signals termination, returns store results to LA); basic cycle 0.3 µs | Buchholz §14.4 (pp.208-216); Perf. Char. vol.1 ch.3 |
| Timing | E-box cycle 0.3 µs; I-box control cycle 0.5 µs as designed (Blosk p.23) and 0.6 µs as shipped (Perf. Char. p.3-17: "decoding time of I-box instructions is 0.6 µs", table entries in multiples of 0.6); FP preparation one instruction per 1.2 µs; VFL preparation 3.6 µs minimum loading two LA levels, +0.6 per extra level or indexing; per-instruction pre-execution/execution cycle counts | Perf. Char. vol.1 ch.3 tables 2-9; Blosk figs 6-10 |
| Clocks | Units asynchronous with respect to each other, synchronous within; one master oscillator | Buchholz §14.2 p.204; Blosk p.21 |

Sources are all in `docs/` (downloaded from bitsavers 2026-09-03; the
site refuses non-browser user agents): `Planning_A_Computer_System.pdf`
(Buchholz, 1962; ch.14 = PDF pp.227-250, ch.15 = PDF pp.253-272),
`TR00.722_Stretch_I-Unit_Design_Mar60.pdf` (Blosk), `TR00.03000.703_
StretchVM_59.pdf` (Cocke & Kolsky, the look-ahead simulation study),
`Bloch_EngrDesOfStretch_1959.pdf`, `7030_Performance_Characteristics_
Vol1_Mar61.pdf` and `_Vol2_` (vol.2 is benchmark listings with measured
times -- a timing validation set), `ADescriptionOfStretch_Dec59.pdf`,
and the CE manuals `R23-9732_Manual04_7101_CPU_Jan63.pdf` (section 3:
flow, block and timing charts) and `R23-9694/9695` (CE programming
introduction). Only Buchholz and the two Performance Characteristics
volumes have text layers; the rest are read as page images.

### 1c-audit. Measured against Piccolo, 2026-09-07

Asked directly: "is the structure still wrong?" Answer: **no, not in the
way README item 9 meant it.** This is a point-by-point measurement, not
a recollection. The eight rows score **5 match, 1 n/a, 2 differ**.

(The first draft ended "with one genuine gap left" and named the
E-box's storage access as that gap; both halves of that were withdrawn
the same day -- see "The gap that isn't one" below. A replacement line
then claimed "seven of eight rows match, and the eighth differs by a
decision that is still deliberate", which is the same overclaim with
the sign flipped, and is also withdrawn: it silently dropped the
`stage body` row. Two rows differ, and only ONE of them is a deliberate
decision. The other -- `execute()` at 1679 lines against Piccolo's
largest stage function at 310 -- is README item 9's "giant
combinational FUNCTION" half, and it is still genuinely open. Nothing
measured on 2026-09-07 touches it: a synthesis boundary was never what
would shorten a 1679-line function, which is exactly why withdrawing
the boundary plan does not close this row.) Piccolo numbers are from
`raw.githubusercontent.com/bluespec/Piccolo/master/src_Core/CPU/`.

| | Piccolo | Stretch today | |
|---|---|---|---|
| `(* synthesize *)` | `mkCPU` only; `mkCPU_Stage1/2/3` have none | `mkStretchCore` only; `mkInstrBuffers`, `mkLookAhead`, `mkEBox` have none | match |
| stage hand-off | combinational `.out` bundles + `enq`/`deq` in `rl_pipe` | combinational method calls + `mkReg`/`mkCReg(2)`/`mkConfigReg` | match |
| FIFOs between stages | **none** | none | match |
| FIFOs at edges | reset, GDB (`f_gpr_*`, `f_run_halt_*`), `f_trace_data` | none yet (no debug/trace edges exist) | n/a |
| stage deps | module arguments (`mkCPU_Stage2(verbosity, csr_regfile, near_mem.dmem)`) | module arguments (`mkEBox #(StretchStorage st, StretchIO io)`) | match |
| rule shape | one `rl_pipe` + off-pipe rules (`rl_trap`, `rl_stage1_interrupt`, FENCE/WFI) | 9 rules: `rl_clock`/`rl_la_fetch`/`rl_ic_controls` + 6 mutually-exclusive decision arms, largest `rl_prepare` 122 lines | match |
| stage body | combinational `fv_out`: Stage1 75 lines, **Stage2 310**, Stage3 41 | `execute()` **1679 lines** (StretchExecute.bsv:412). Re-measured 2026-11-18: `execute()` 1535, but the arms it calls are functions it inlines, the largest `vflIntOp` **2181** (752 non-comment; 2325 / 906 before §1c step 5e; 2176 / 747 after stage 2b and **2200 / 754** after stage 3, 2026-11-19, with `connectiveOp` 332 / 136 and `execute()` 1519 / 391 counted to its `endactionvalue;`), `fpArithClass` 730 (745 / 310 after §1c step 5f stage 1, 2026-11-19: the arms gained their box requests; 767 / 322 after stage 2, the add arms likewise) | **differs, 5.4x** (2026-11-18: 7.0x on `vflIntOp`) |
| expensive datapath | `mkMBox` and `mkFPU` ARE `(* synthesize *)`, multi-cycle `rg_state` FSMs behind `Server` req/rsp | `fpAddDouble` etc. are plain combinational functions; multi-cycle-ness lives in TIMING as E-box budgets. Since 2026-11-15/19: five synthesized boxes behind `request`/`responseReady`/`response` -- `mkDivBox`, `mkDecBox` (decimal, and since 2026-11-19 the binary VFL add: the serial unit's one adder), `mkCvtBox`, `mkVflBox` (VFL binary multiply, §1c step 5e), `mkFpBox` (FP multiply, §1c step 5f; and the FP add's shifter, adder and normalizer, stage 2). Since 2026-11-25/26 two units, `mkSAU` and `mkPAU` (`fidelity_plan.md` A3, A4), and since A5 step 1 (2026-11-26) the E-box time after a unit's answer is the unit's TERMINATION (`terminate`/`terminated`): the core has no countdown (`ebusy` 0 hits) and the head waits on the units. What the units do not yet step is still a count inside them (the timing row's remainder, and the whole row for unboxed families). A5 part 4 (2026-11-27) took the census of the unboxed families and measured the one request/response shape the units have (the NeedBox hold) on them: even a one-clock unit moves halt clocks (MCP's bootstrap +41 for C/CT; two pins fail for VFL/FP), so none moved (`fidelity_plan.md` A5 item 1) | **differs, narrowing**: the shape matches; the units' time is part stepped, part counted (`fidelity_plan.md` A5 "what is left") |

**What this changes.** The plan and README item 9 both said the target
was "stage modules communicating through FIFOs". Piccolo does not do
that; it hand-offs combinationally and reserves FIFOs for the reset,
debug and trace edges (and for the `Server` faces of its boxes). Both
lines are corrected above. Anyone building to the old wording would have
inserted FIFOs Piccolo does not have.

**The gap that isn't one (corrected 2026-09-07, same day, after
measuring).** An earlier draft of this section called `execute()`'s
direct `st.` calls "the one real gap" and named routing storage through
request/response methods -- so that `mkEBox` could carry its own
`(* synthesize *)` -- as "the concrete, Piccolo-grounded next move, and
the only one." **That was wrong on its own evidence, twice over.**

1. *It contradicts row 1 of the table above.* Piccolo's
   `mkCPU_Stage1/2/3` carry no `(* synthesize *)`; neither does
   `mkEBox`; the row scores that a match. Giving `mkEBox` a synthesis
   boundary would move this model AWAY from the stage idiom, not toward
   it. The modules Piccolo *does* synthesize are `mkMBox` and `mkFPU` --
   multi-cycle `rg_state` FSMs behind `Server` faces -- which is plan
   steps 2-3, deferred on separate measured grounds, not step 5c.
2. *The call count was miscounted.* "74 direct `st.` calls" is the whole
   of `StretchExecute.bsv`, dominated by the `execute()` *function*,
   which takes `StretchStorage st` as a parameter -- and Piccolo does
   exactly the same thing (`mkCPU_Stage2(verbosity, csr_regfile,
   near_mem.dmem)`, whose `fv_out` calls the memory argument directly;
   row "stage deps" scores that a match too). `mkEBox` itself makes
   **four**: `st.readWordReq` x2, `st.responseReady`, `st.readWordResp`.

**And the surviving justification was measured and does not hold.**
README item 9's real argument for splitting is elaboration cost: it
"splits the design across compilation units so no single rule elaborates
everything." Item 9 already records two *disproven* cost hypotheses
(replication; the FP datapath). Measured 2026-09-07 on a clean tree,
this is the third:

| | cost | paid |
|---|---|---|
| all `.bo` compiles + `mkStretchCore` elaboration + testbench | 139s wall / 117s user | once per clean tree |
| `mkStretchCore.cxx` (5.9 MB generated C++) -> `.o` | ~10s | once per clean tree |
| per-testbench elaborate, core cached | **0.73s** | x66 program runs |
| per-testbench link, core `.o` cached | **1.29s** | x66 program runs |

Measured end to end rather than inferred, because the inference was
wrong: `run_tests.sh` on a WARM tree is **228.77s wall (3.81 min)**,
129 sections, zero failures. Its 66 `run_program.sh` invocations account
for ~133s of that (66 x ~2.0s elaborate+link); the balance is Bluesim
runtime plus the ~63 non-`bsc` sections. A COLD tree adds the ~149s
one-time column on top, so a from-scratch suite is ~6.3 min, not 3.5.
The recorded "~3.5 min suite" is the warm figure and is about right for
that; it was never the cold one. (An earlier draft of this paragraph
wrote "~2.5 min one-time against ~2.2 min of per-test work -- which is
where the recorded ~3.5 min comes from". 2.5 + 2.2 = 4.7, not 3.5;
that sentence claimed a re-derivation it had not done, which is the
same species of error as the ones this section exists to correct.)

None of that changes the verdict, and it sharpens it: the one-time
column is ~40% of a cold run and the refactor could shave only part of
its elaboration half. The `(* synthesize *)` boundary on `mkStretchCore`
(item 10) already captured essentially all of the available win: it is
what makes the per-testbench elaboration 0.73s instead of ~120s. A
second boundary at `mkEBox` could shave only a fraction of the
elaboration half of a one-time 2.5 min, in exchange for a structure
further from the reference. **Not worth doing, and not done.**

A measurement trap worth recording: the *first* testbench link after a
clean tree takes 11.7s, because that is when `mkStretchCore.cxx` gets
compiled. Every link after it takes 1.29s and does not rebuild
`mkStretchCore.o`. Timing one link off a fresh tree and multiplying by
66 overstates the suite's link cost by ~9x -- it was very nearly the
number this section was going to be written around.

**What is still genuinely open** is BOTH differing rows, and withdrawing
the boundary plan closes neither.

*`stage body`* -- `execute()` at 1679 lines vs Stage2's 310 -- is
untouched by anything measured here; shortening it is a decomposition
problem, not a synthesis-boundary one. No work is scheduled against it
and none should be until there is a reason beyond the line count.
(2026-11-18: superseded -- AGENTS.md's mandatory rewrite is that reason;
the work is §1c step 5e, and the row above carries the new counts.)

*`expensive datapath`* -- the multi-cycle boxes. That stays
deferred for FP add/multiply on the 2026-09-04 grounds. It becomes live
the moment `D/` is transcribed, because an unrolled combinational
48-place divide is a different proposition from a 48x48 multiply -- and
the Piccolo-idiomatic answer there is a small divide box (one
`(* synthesize *)` multi-cycle FSM behind a `Server`), NOT a wholesale
E-box refactor. Those two were conflated; they are separate pieces of
work and only the second one is justified.

**Not a gap:** the FBox/MBox item. Piccolo's boxes really are multi-cycle
synthesized FSMs, so the idiom is confirmed -- but the 2026-09-04
reassessment above stands on its own two measured grounds (Stretch
already models FP as multi-cycle via E-box TIMING budgets, and the FP
datapath was disproven as the elaboration cost). Restating, not
reopening.

**Measured after all.** The line that stood here said build and suite
times "were not re-taken for this audit." They have been -- see the
table above. The 2026-09-04 figures hold up: 139s wall for a clean
build of everything (the old "~117s core" is exactly the user-time
figure, 117.40s), and the suite's shape is one-time-heavy, not
per-test-heavy. Nothing added since 2026-09-04 (SRD, SLO, the whole
F209-F211 block) moved the elaboration cost measurably.

## 2. Where the current model stands

(As of 2026-09-05; the paragraph this replaces described the
2026-09-03 starting point, a single non-pipelined `step()` core with
one BRAM and no timing.) `bsv/` today is the synthesized core
`mkStretchCore` orchestrating stage modules with per-clock rules:
`StretchMemory` (six interleaved 2.1 µs units behind the MBCU),
`StretchStorage` (the CPU's bus client: store queue, tagged read
channels, special registers, index storage), `StretchIBox`
(`mkInstrBuffers`: 1Y/2Y and the IC controls, plus classification and
the I-box hazard test), `StretchLookAhead` (`mkLookAhead`: the
four-level ring), `StretchExecute` (`mkEBox`: the execute datapath as
a start/busy/resume box holding its own operand reads), and
`StretchTiming` (the per-class time budgets). The core's rules are
the every-clock `rl_la_fetch`/`rl_ic_controls` and six mutually
exclusive decision arms (§1c step 4). `step()` is a clock enable,
`halted()` the halt flag, and the step count at halt is the clock
count the `CYCLES<=` bounds check. What is still not modeled is the
list in §1b item 5 (the SAU/PAU split and their real cycle timing,
LAAR forwarding, index-recovery levels, the ring-counter interlocks,
ECC cycles, the Exchange as a bus requester) and the functional gaps
in §1b items 3-4. The 44-section suite is the correctness oracle every
change must keep green.

## 3. Target structure (Bluespec modules)

```
                    +----------------------------------------------+
  memory units      |  mkMemoryUnit x6  (16K words, 2.1 µs cycle)   |
                    +----------------------------------------------+
                                       ^ requests / data
                    +----------------------------------------------+
  bus               |  mkMBCU  priority arbiter, interleave map,   |
                    |          busy tracking, 3-bit return tags    |
                    +----------------------------------------------+
                        ^ fetch (I-box)      ^ store / fetch (LA)
   +--------------------+------+     +--------+--------------------+
   |  mkInstructionUnit         |     |  mkLookAhead                |
   |  ICR, 1Y/2Y, XS+XR, ZR+P,  | --> |  4 levels, 5 ring counters, |
   |  WR, IAU, I checker,       |     |  LAAR + forwarding, store   |
   |  updated indicator reg,    |     |  path, recovery             |
   |  tags, boundary compare    | <-- |                             |
   +----------------------------+     +-------------+---------------+
                                                    | transfer bus / arithmetic bus
                                      +-------------v---------------+
                                      |  mkArithmeticUnit           |
                                      |  serial (VFL/conn/exp) +    |
                                      |  parallel (FP fraction,     |
                                      |  mul/div); A/B, C/D regs    |
                                      +-----------------------------+
   +----------------------------+
   |  mkInterruptMechanism      |  indicator reg (64), mask (20),
   |                            |  left-most-one detect
   +----------------------------+
   +----------------------------+
   |  StretchIO (exchange) --   |  becomes an MBCU requester with
   |  existing simulated devices|  highest priority
   +----------------------------+
```

Cycle base: one Bluespec clock = one E-box cycle = 0.3 µs. Units that
are asynchronous in the real machine are modeled as separately-clocked
FSMs on that common base (I-box control stages advance every 2 clocks;
a memory unit is busy for 7 clocks; the MBCU accepts one request per
clock). A global cycle counter exposed to the testbench gives every run
a time, and per-unit trace output (`$display` under a flag) gives the
same view Blosk's figures 6-10 draw.

## 4. Stages, each ending green on the full suite

The order follows the data: memory first (everything else waits on it),
then the unit that drives everything (I-box), then the buffering between
I-box and E-box (look-ahead), then splitting execution. Each stage is a
separate commit series with the full `run_tests.sh` suite green before
the next begins; the suite checks only architectural results, so a
stage that changes timing but not results is exactly what "green"
should mean.

**Stage 0 -- observability.** Add the cycle counter, a `PC=`-style
`CYCLES<=` bound check to `gen_tb.py`, and a per-unit trace flag. No
behavior change. (Small; lets every later stage report its timing.)

**Stage 1 -- memory units and the MBCU.** Replace `StretchStorage`'s
single BRAM with six `mkMemoryUnit`s behind `mkMBCU`: interleave map
(4-way over the data block, 2-way over the instruction block, per
Buchholz §14.1), per-unit busy for 7 clocks, priority arbitration,
return tags, and the request/response latency the rest of the machine
sees (~5 clocks when free). The 0-31 special-register words stay
register-backed inside the CPU (they are, on the real machine: index
storage and internal transistor registers -- Blosk p.19). The existing
core keeps working with a longer, variable memory latency; its
bail/resume design already tolerates that.

**Stage 2 -- the instruction unit.** New `mkInstructionUnit` replacing
the core's fetch/decode/step loop: ICR with n..n+3 addressing; 1Y/2Y
buffers filled ahead by the IC controls; I checker stage; Y-to-Z
transfer with the half-word criss-cross that aligns full-word
instructions; index storage as a 17-entry array with its 1-cycle read
and 2-cycle write through XR; ZR/P/WR; the index adder; pre-decoding
and the tag triggers; execution of the I-box instruction classes
(Blosk Appendix B: index arithmetic, branches, transmit, misc, SIC);
the updated indicator register for I-box-resolved branches; the
not-taken guess for arithmetic-conditional branches. At this stage the
E-box-class instructions (VFL, FP, connectives, I/O) are still executed
in order by the old execute path fed from ZR, so the suite must stay
green while instruction fetch and I-box execution become real.
Timing target: Blosk fig.6 (FP preparation one per two I-box cycles),
fig.8 (CB in six cycles), Perf. Char. tables 4-9 for I-box instruction
times.

**Stage 3 -- the look-ahead.** `mkLookAhead` with four levels of the
exact register set (op code, 8 tags, 15 indicators, IC, operand), the
five ring counters with the interlocks of Buchholz figs 15.7-15.10,
the LAAR with forwarding and store-close-to-fetch handling (Perf. Char.
pp.3-20..3-21: prefetched-instruction invalidation, delayed operand,
forwarding), all stores routed through LA, index-recovery pseudo-store
levels for every I-box instruction, and recovery/housecleaning on
interrupt and on wrong-way branch (I-box IC and index registers
restored from LA, intervening operations cancelled). The old execute
path becomes the consumer of LA levels. This is the largest stage and
the one the suite's SIC/CB/branch programs exercise hardest: every
verbatim I-Box 1 group is a sequence of I-box branches interleaved
with LA-loaded operations, and the p.50-51 SIC groups in particular
store into instructions that have just been prefetched.

**Stage 4 -- the arithmetic unit.** Split execution into the serial
and parallel units with A/B and C/D, driven by LA's transfer-bus
counter and reporting termination to the arithmetic-bus counter;
pre-execution vs. execution cycle accounting per Perf. Char. table 2
(FP) and the VFL tables; VFL word-boundary-crossover operands
arriving in two LA levels. Floating-point arithmetic beyond L/ST
(unimplemented today) is added here, since the parallel unit's timing
is the reason the machine exists.

**Stage 5 -- timing validation.** Reproduce Perf. Char. vol.1 ch.4's
worked timing examples and vol.2's benchmark programs (STRAP source
with measured times) as tests with `CYCLES<=` bounds; compare Blosk's
figures 6-10 against the trace output cycle by cycle. The aggregate
oracle is vol.1 Table 10 (p.4-9), the "Execution Frequency Chart for
Stretch Programs": per benchmark it gives the count of each operation
executed, the total execution time in ms, and the average us/op.
Benchmarks (source in vol.2): matrix inversion GERB2 (10x10 0.02s ...
100x100 14.61s), matrix multiply MXM16 (25x25 0.20s ... 125x125
21.44s), prime sieve PRIMC (106.7s, two-thirds of it an interruption
table -- the interrupt-system timing test), Monte Carlo (10,000
particles, 33s), the weather inner loop (AO 5.98 ms / 1711 ops / 3.5
us-op, A1 5.57, A2 7.0135, grid 7.07 ms), elementary functions
(.38/.309 ms). Table 10's operation counts also check the model's
cycle attribution independently of the totals.

Deferred, in scope, after stage 5: the interrupt system as a whole
(indicator/mask/left-most-one, the "free instruction"), boundary
protection alarms, the timer/clock stepping through index storage word
17, the exchange as an MBCU requester with real overlap (the current
synchronous I/O FSM is a stage-1 compatibility path).

## 5. Oracles and how each stage is verified

1. **Architectural**: `tests/run_tests.sh` -- 20 blocks, ~600 listing
   rows, seven verbatim diagnostic programs with the deck's own pass/
   fail mechanisms. Green before every commit, as now.
2. **Discriminating checks for the microarchitecture**: programs whose
   *result* depends on the machine doing the trick correctly rather
   than merely fast -- store-into-prefetched-instruction (the SIC
   groups already do this; add Perf. Char.'s three "store close to
   fetch" sequences as programs), forwarding (`LOAD a; MULTIPLY a;
   MULTIPLY a` per Buchholz §15.4), wrong-way branch recovery with
   index registers modified by prefetched I-box instructions, and
   interrupt recovery once interrupts exist.
3. **Timing**: `CYCLES<=` bounds from Perf. Char. tables, Blosk's
   diagrams, and vol.2's measured benchmarks. Timing checks are
   separate from architectural checks so a timing regression cannot
   masquerade as a correctness failure or vice versa.
4. **Bug injection** stays the rule: every interlock gets a test that
   fails when the interlock is removed (e.g. remove the instruction-
   unit-counter/store-check interlock and watch a store be lost).

## 6. Known risks

- **bsc scheduling.** The single-rule `step()` design was chosen partly
  because bsc rejected same-rule combinations of storage and index
  writes (README "Toolchain" item 7). Six concurrently firing units
  with shared buses will need explicit arbitration modules and FIFOs/
  RWires rather than one big rule; expect to rediscover G0004
  conflicts early in stage 2 and design the buses as modules with
  single-writer methods from the start.
- **Fidelity vs. documentation gaps.** Blosk's report predates the
  shipped machine (0.5 µs vs 0.6 µs I-box cycle); where Buchholz,
  Blosk and Performance Characteristics disagree, the 1961
  Performance Characteristics (measured on the built machine) wins
  for timing and the CE manual (1963) wins for structure. Record each
  such choice in this document.
- **Elaboration size.** Four LA levels × 64-bit operands, two Y
  registers, a 17-word index array and six memory units are modest;
  the earlier Vector-of-Reg blowup came from a 256-entry register
  file with dozens of read ports, which none of these are.
- **Suite runtime.** A cycle-level model runs the same programs in more
  simulated cycles; the suite's ~10-minute wall time is dominated by
  bsc compilation, not simulation, so this should stay tolerable.

## 6a. Stage 2 design: the instruction unit

Written after reading Blosk TR00.722 in full and the CE manual's
section-3 figure index. The CE manual's I-unit flow diagrams are the
sequencer-level reference: figures 3.1.1-3.1.5 (IF 1Y / IF 2Y
sequencers, IC 1Y/2Y triggers, IWC1/IWC2, IC Adv and ICOR), 3.1.6-3.1.9
(Y-Z start trigger and the four YL/YR to ZL/ZR transfer sequencers),
3.1.10-3.1.21 (ZR/ZL Mod Req triggers and Mod sequencers, block/suspend
triggers, the ZL/ZR FP triggers 1-6), 3.1.22 (IHW = "instruction half-
word" triggers, 1-bit mod, FP Z ALT), 3.1.23 (WBC+DEC and XF+DEC
sequencers), 3.1.24-3.1.28 (WBC trigger, FW/FWS/FW-not-S triggers, ZL
DEC trigger). The LA's are 3.2.1-3.2.27 (IAUC load, LA load pulses,
operand check, TBC advance, SAU/VFL/FP levels, LAOP codes, ABC actions
and indicator timers, houseclean timers, SCC advance/actions/stores).
PAU data flow 3.3.x, FP timing 3.8.x, error conditions 3.7.x/3.9.x.

**Time base.** The I-box control cycle is two clocks (0.6 µs as
shipped, Perf. Char. p.3-17); sequencers advance on I-box cycles,
memory on clocks. A `phase` toggle in the unit selects the A/B pulse.

**Registers** (Blosk pp.7-15): `ICR` (19); `Y1`, `Y2` (64 + valid +
checked + word address + fetch-outstanding); index storage `XS`
(Vector of 16 words + word 17 timer/clock) with data register `XR`;
`Z` (64, with `P` 3 bits) and its two halves; `W` (19); the index
adder `IAU` as functions over bus-A/bus-B selections; the updated
indicator register `UIR` (XL XE XH XCZ XVLZ XVZ XVGZ XF). The I
checker is a one-cycle stage between a Y register's arrival and its
`checked` flag (no error paths yet).

**Control areas** (Blosk p.25-27), each an FSM stepping on I-box
cycles:
- *IC controls*: keep 1Y/2Y filled -- when a Y is empty and no fetch
  is outstanding for it, request the next instruction word (the ICR
  and adder give n..n+3) through the MBCU with that Y as return tag;
  on a taken branch or recovery, invalidate both and restart at the
  target. Interlocks: a store whose address compares equal to a
  prefetched word invalidates the Y registers (program store compare,
  Blosk p.21; Perf. Char. p.3-21 sequence (1)).
- *Preparation controls*: when Z is free and the next half-word (per
  ICR) is in a checked Y, transfer Y->Z (one cycle; a full-word
  instruction straddling 1Y/2Y needs both), fetch the index word (XF,
  one cycle, reading XS into XR) when I != 0, modify (MOD, one cycle
  through the IAU; progressive indexing takes its two-step form); for
  VFL, the word-boundary-crossover test (WBC) adds the length to the
  24-bit address and gates the second word's address into W. The ICR
  advances as Z is loaded.
- *Look-ahead load controls*: for FP/VFL/I-O (E-box class) the
  prepared instruction leaves Z for execution. **Stage-2 simplification:**
  there is no look-ahead yet, so the existing `execute()` runs the
  instruction to completion in order, performing its own operand
  fetches through the storage handshake; its cycle cost is therefore
  unoverlapped. Stage 3 replaces this with the four levels.
- *Instruction-execution controls*: I-box instructions (Blosk
  Appendix B: direct and immediate index arithmetic, unconditional
  branches, branch on indicator, branch on bit, count-and-branch
  family, SIC, transmit/swap, refill, execute, store zero) execute in
  the I-box. Their *semantics* come from the existing `execute()`
  arms (already verified by the suite); their *timing* comes from a
  per-class I-box cycle count taken from Blosk's figures 8-10 and
  Perf. Char. tables 4-8 (e.g. CB successful 4.2 µs + decode = 8 I-box
  cycles; LVI 2.4 µs + dec = 5; LX from external memory 4.8 µs + dec =
  9, of which the operand fetch's real memory time is charged as it
  happens). Index-storage stores take two cycles.
- *Branches*: unconditional and index-indicator branches (CB family;
  B on XF/XVLZ/XVZ/XVGZ/XCZ/XL/XE/XH) are resolved in the I-box from
  the UIR at preparation time and cost a Y refill. Branches on other
  indicators are guessed not taken: the I-box goes on fetching and
  preparing the fall-through path. **Stage-2 simplification:** since
  the guess cannot yet be undone for index registers (no pseudo-store
  recovery levels), the I-box does not *execute* an I-box instruction
  past an unresolved arithmetic-conditional branch; it prepares and
  waits. When the executor resolves the branch as taken, the prepared
  fall-through work is discarded and fetching restarts at the target
  (the wrong-way recovery cost of Perf. Char. p.3-23).

**Deliverables**: `bsv/StretchIBox.bsv` (new) replacing
`StretchCore.step()`'s fetch/decode loop; `StretchCore` becomes the
composition of I-box + executor + storage + I/O. Suite green. Timing
tests: Blosk fig.6 (four indexed FP loads prepared in eight I-box
cycles), fig.8 (CB in six), tables 4-8 spot checks, all as `CYCLES<=`
programs. Trace flag showing, per I-box cycle, the IC/Y/Z/XF/MOD
activity in the format of Blosk's diagrams.

## 6b. Stage 3a design: the look-ahead, first cut

Four levels in a ring (`LaLevel`: instruction, IC value, operand
address, operand, fetch-issued, wait-for). The instruction unit loads
an E-box-class instruction (VFL, connective, floating point) into the
tail level at preparation: if it fetches a memory operand, the
operand address is obtained by running `execute()` with no operand,
which bails out with the address of the first read it needs and no
side effects (the contract established in the BRAM migration) -- so
the address arithmetic lives in one place; instructions that fetch
nothing (immediate VFL, FP store) are loaded without a probe and run
only at removal. Levels issue their fetches ahead on their own bus
channels (tags 3-6, priority above the Y buffers); a level whose
operand address equals an earlier unretired level's waits for that
level to retire (store-then-load ordering, the LAAR's job -- Cocke &
Kolsky fig.6A's compare/forward, done conservatively for any earlier
level rather than only stores).

>>> THAT INTERLOCK HAD A HOLE UNTIL 2026-10-21, and what it was is
worth keeping beside the design. It compares a younger level's
operand address against earlier levels' `storeAddr`, which comes from
`storeTarget()` -- and `storeTarget()` had no case for the
CONNECTIVES, so CONNECT TO MEMORY, which writes storage and IS
`isEboxClass`, could never trigger it. Because CM's store is a
read-modify-write that reuses the fetched word, a stale copy went
straight back and undid the CM before it. Found by running MCP
printed p.19, isolated in `decks/cm_adjacent_offsets.strap`, fixed by
adding the case. **The invariant the function now states: every
`isEboxClass` instruction that writes general storage needs a case,
and only those.**

The conservatism itself is unchanged and still deliberate: waiting
for ANY earlier level rather than only for stores, and no data
forwarding. That is sound for the MCP-first ordering -- it can only
delay, never corrupt -- but it is NOT the real LAAR's behaviour, which
compared and forwarded with specific timing (Buchholz §15.4,
Performance Characteristics pp.3-20..21). **This is one of the places
the cycle-accuracy phase has to come back to**, and the hole above is
a reminder that the conservative version still has to be COMPLETE to
be safe: being conservative about the levels it checks does not help
if an instruction never announces that it stores. <<< The arithmetic unit removes the head
level when its operand is present, executing with the operand
pre-supplied; further reads (crossing words, refills) go through the
existing resume path. E-box time (`eboxClocks`) holds the next
removal, the I-box budget holds the next preparation, so preparation
and fetch-ahead overlap execution. Conservative rules of this cut,
to be relaxed in 3b/3c: an I-box-class instruction waits for the
levels to drain before executing (no index-recovery levels yet, so
nothing the I-box does can run ahead of an E-box store or a
progressive-indexing modification); a load waits while a
progressive-indexing instruction is in the levels; branches on
non-index indicators are I-box-class and therefore also wait, which
is Cocke & Kolsky's "hold up on every branch" option -- the
not-taken guess comes with recovery in 3b.

## 6c. Stage 3b design: I-box instructions running ahead

Perf. Char. p.3-17: "I-box operations usually do not involve the
E-box, and the I-box time can be covered largely by neighboring
floating point operations" -- the folklore item that index arithmetic
and count-and-branch hide behind arithmetic. In 3a every I-box-class
instruction waits for the levels to drain; 3b lets it execute while
levels are pending unless a hazard exists:

- *Memory it reads* (LX/LV/LC/LR/KV/KC/V+ family, R/RCZ and CBR's
  refill word, Transmit's source): wait if any unretired level's
  operand address is that word (an E-box store ahead in program order
  may not have happened yet -- Cocke & Kolsky fig.5's "does index
  address compare with an address in a virtual memory").
- *Memory it writes* (SX/SV/SC/SR, Z, SIC's store, Transmit's
  destination): wait if any unretired level's operand address is that
  word (a level ahead in program order must fetch the old value).
- *Arithmetic indicators* (branch on a non-index indicator): wait for
  the levels to drain -- this stays "hold up on every branch" until 3c
  adds the not-taken guess with recovery.
- *Index registers*: free -- pending E-box levels were indexed at
  preparation and only progressive indexing modifies an index register
  at execution, and a progressive-indexing level already blocks further
  loading (3a rule), so it also blocks I-box run-ahead until it retires.

The operand word of an I-box-class instruction is computed at
preparation with the same effective-address arithmetic execute() uses
(index value plus address; refill from the index word), the second
place that arithmetic appears, kept to the one-line cases; anything
not in the list above waits for a drain. Its time budget and Y-buffer
restart behave as before. No recovery levels are needed yet because
nothing the I-box does ahead can be wrong: no guessed branches, no
interrupts.

## 6d. Stage 3c design: the not-taken guess and wrong-way recovery

Buchholz §15.2 item 4 and Blosk p.28: "for a branch instruction
conditional on the result of arithmetic-unit operations, the
instruction unit proceeds as if the branch will fail"; Perf. Char.
p.3-23: "all changes in the index registers and/or index indicators due
to the advance processing by the I-box must now be undone ... The
correct instruction counter value is also shipped back to the I-box."

- A branch on a non-index indicator (Perf. Char. p.3-22: everything but
  XF/XVLZ/XVZ/XVGZ/XCZ/XL/XE/XH) is loaded into a look-ahead level as a
  *branch level* -- the real machine uses four levels (instruction,
  indicator fetch, store, recovery); the model charges their time and
  keeps one level -- with its target address computed at preparation.
  The instruction unit records the guess (a snapshot of the sixteen
  index words and the index indicators, standing for the recovery
  pseudo-store levels the machine would have loaded one at a time) and
  continues down the fall-through path. Only one guess is outstanding
  at a time; a second arithmetic branch waits.
- While a guess is unresolved the I-box executes index arithmetic and
  index branches ahead, as 3b allows, but stalls anything whose effect
  could not be undone by the snapshot: stores to memory (SX/SV/SC/SR,
  Z, SIC, Transmit -- on the real machine these become store levels
  that the store-check counter does not release before the branch
  level), unconditional branches and halts (so a halt is never reported
  under a wrong guess), and a second guess.
- When the arithmetic unit reaches the branch level, all earlier
  operations are complete, so the indicators are final: the branch
  executes with its normal semantics (test, optional clear). Guess
  right: retire the level. Guess wrong: cancel every younger level,
  restore the index registers and index indicators from the snapshot,
  set the instruction counter to the target, invalidate the Y buffers,
  and charge the recovery time (Blosk fig.10: the branch's own five
  cycles; plus the refetch).

- **Fixed 2026-11-14: the branch level waits for the E-box to be
  free of an I-box instruction too.** `headReady` tested only
  `!ebox.busyFor(OwnerLA)`. An I-box instruction on the fall-through
  (an LV reading its index word) could still be held in the E-box
  waiting on its read when the branch level reached the head. On a
  wrong guess `rl_recover` set the counter to the target, and on the
  next clock `rl_exec_resume` finished the LV and committed the LV's
  next address over it. The LV's index write also landed after the
  snapshot was restored. Found by the 7030 STRAP II's TABMAN (TBMOV's
  backward loop, `KI 0; BZAE` back, then `LV,$3; B,0($3)`) losing a
  step at some code alignments, diagnosed with a memory and branch
  trace. Now `headReady` requires `!ebox.busy()`. Test:
  `decks/la_guess_ibox_inflight.strap` runs four copies of that loop
  at different timings. With the old test exactly one (CNT3) fails,
  so the four timings are needed.

Cost model: the branch level's four-level load is charged as the
branch's I-box time (6 cycles); a wrong guess adds a Y refill. The
interrupt system, when it arrives, uses the same recovery path
(Buchholz §15.6: "the interruption action is quite similar to branch
recovery except that in addition a new instruction has to be fetched").

## 6e. Stage 4 design: the arithmetic unit

Buchholz §14.4 (pp.208-216), Perf. Char. tables 2-3, CE manual figs
3.3.x (PAU data flow) and 3.8.x (FP timing):

- *Registers*: the 128-bit accumulator A/B and the 128-bit operand
  register C/D, shared by both units, plus the parallel unit register,
  shifter, and the sum/carry registers of the multiply tree. The model
  already keeps the accumulator as one 128-bit sign-magnitude value
  (`readAcc`/`writeAcc`); C/D become explicit so the transfer-bus
  counter's "operand to C/D" step has a place.
- *Serial arithmetic unit (SAU)*: two symmetrical byte-extraction paths
  (16-of-128 then 8-of-16 switch matrices) into one binary adder or
  logic unit, true-complement switches before and after, a decimal
  corrector, one byte pair per clock (0.6 µs "clock" in Buchholz's
  1959 description; the shipped SAU equation of table 3 charges 0.6
  µs per byte, i.e. two of this model's clocks). Handles VFL add/
  subtract/compare/load/store, connectives, decimal arithmetic and
  radix conversion, and floating-point exponent arithmetic. The
  model's `StretchVFL`/`StretchALU` do the arithmetic as whole fields;
  stage 4 wraps them in a per-byte timing loop (bytes = ceil(length /
  byte size), plus the unlike-sign and recomplement extra cycles table
  3 lists) rather than re-deriving the byte datapath.
- *Parallel arithmetic unit (PAU)*: 100-bit carry-propagate adder with
  4-bit carry look-ahead (0.15 µs for 96 bits), shifter (4 right / 6
  left per step), true-complement switch, and the multiply tree (four
  carry-save adders taking 12 multiplier bits per cycle as four 3-bit
  groups of ±multiplicand multiples), divide by table-selected
  multiples (1, 3/2, 3/4 of the divisor, skipping over 1s and 0s,
  ~3.5 quotient bits per cycle). Handles FP fraction add/multiply/
  divide (48-bit single, 96-bit double) and VFL binary multiply/
  divide. Floating-point arithmetic beyond L/ST is unimplemented today,
  so stage 4 is also where the FP instruction set is completed
  (Reference Manual ch. on floating point; Buchholz ch.8 for the
  format, normalization, singularities and the flags), with per-
  instruction pre-execution/execution cycles from table 2 and the CE
  timing charts 3.8.1-3.8.20, and multiply/divide cycle counts derived
  from the 12-bits-per-cycle and ~3.5-bits-per-cycle rules rather than
  fixed numbers.
- *Interface to the look-ahead*: the transfer-bus counter's hand-off
  (op code + operand to the unit; "was it accepted?"), the arithmetic-
  bus counter's completion (indicators into the indicator register,
  store results back into the level), per Buchholz figs 15.9-15.10 --
  replacing the model's direct call of `execute()` at removal with a
  unit that accepts an instruction, runs for its cycle count, and
  reports. Pre-execution (before any addressable register changes)
  vs. execution matters for interrupt timing and is kept as two
  phases.
- *Checking*: duplicate arithmetic and parity on the switch matrices
  (Buchholz p.209, p.216) modeled as the cycles they occupy only.

Order within stage 4: (a) SAU per-byte timing wrapper and explicit
C/D, (b) the LA/AU hand-off protocol, (c) FP add/subtract/compare with
normalization timing, (d) multiply, (e) divide, (f) decimal and radix
conversion, each with `CYCLES<=` tests from table 2/3 and the CE
timing charts.

### 6f. Stage 4c note: floating-point arithmetic, and why divide waits

`StretchFP.bsv` is the single-precision arithmetic, pure functions over
the Reference Manual's format (pp.78-94): add and its magnitude/to-
memory variants, load, compare (plain/magnitude/range), and multiply,
with normalization (noisy mode included), the sign modifiers, the
flagged-exponent range tables (Fig.23-24), and the LC/LS/PSH/ZM/range
indicators. It is wired into `execute()`'s Fp arm and tested by
`fp_arith.strap` (2 -> x3 -> +3, each stored and checked against the
Python-derived format). **Divide and reciprocal-divide are deferred to
the multi-cycle arithmetic unit (stage 4e).** A combinational
full-width divide unfolds hugely in bsc, and the real divide is
iterative (~3.5 quotient bits per cycle) -- it belongs in
`mkArithmeticUnit` once execute()'s combinational hand-off becomes the
staged one of §6e, not inlined here. Measured: the FP arithmetic adds
~12s to the smoke build; the ~270s baseline is the look-ahead logic
inlined at the smoke test's two step() call sites, not the FP.

## 6g. Stage 4b implementation design: splitting execute() into an arithmetic-unit module

Stage 4b is now the highest-value step: it is the structural prerequisite
for divide/double precision AND the fix for the ~45-minute suite. The
build cost is `execute()` -- a single monolithic combinational function
carrying every instruction arm including the floating-point multiply and
(future) divide -- being inlined at FOUR call sites in `StretchCore.step()`
(startExecute, the operand-resume path, the look-ahead removal path, and
the E-box-class preparation probe). The floating-point logic is paid four
times over.

**The split.** Divide `execute()` into two functions:
- `executeIbox(...)` -- the I-box-class arms (DirIndex, ImmIndex,
  CountBranch, BranchInd, BranchOrMisc, Sic, Transmit, and the AD/OP
  fall-throughs). These are cheap and are called from `step()`'s
  preparation path (and the shared `evalBranch`).
- `executeEbox(...)` -- the heavy arms (VflInt, Connective, Fp, IoOp).
  These are called ONLY from the new arithmetic-unit module.

**The arithmetic-unit module** `mkArithmeticUnit`:
```
interface ArithmeticUnit;
  method Bool ready();                       // idle, can accept
  method Action start(HWordAddr pc, InstrLen len, DecodedInstr di,
                      Vector#(2, Word64) prefetch, Bit#(2) prefetchCount);
  method Bool needsRead();                   // bailed for an operand
  method WordAddr readAddr();
  method Action resume(Word64 data);         // supply the operand, continue
  method Bool done();                        // result ready
  method AuResult result();                  // next PC, index write, io start, indicator word
endinterface
```
It instantiates `executeEbox()` at its one call site, holds the result
for the instruction's E-box cycle count (`eboxClocks`), and reports
`done`. The operand-read bail/resume moves inside the AU (done in
§1c step 5c: `mkEBox` holds it as `start`/`busy`/`resume`). The
look-ahead removal path becomes: when the head level's operand is
present and `au.ready()`, `au.start(...)`; while `!au.done()`, wait;
on `done`, commit `au.result()` and retire.

**Divide becomes multi-cycle here.** Inside the AU, a divide (or
double-precision, root) runs an iterative FSM -- the 7030's own
~3.5-quotient-bits-per-cycle SRT-style loop (Buchholz pp.213-215),
producing the quotient a few bits per clock over a bounded number of
cycles -- instead of a combinational `/`. Its cycle count is then real,
not a table lookup, and the combinational blowup disappears. The
`executeEbox` Fp arm's divide case, currently deferred, calls this FSM.

**Why this is safe to stage.** Step 1: split `execute()` into
`executeIbox`/`executeEbox` with NO behavior change (the two are called
exactly where the one was) -- rebuild, full suite green, commit. The
build should already shrink, since the preparation probe and I-box paths
no longer inline the FP arms. Step 2: introduce `mkArithmeticUnit`
wrapping `executeEbox`, route the removal path through it -- suite green,
commit. Step 3: add the iterative divide FSM inside the AU and enable the
Fp divide case -- a divide test (a/b with a known quotient) plus a
`CYCLES<=` bound from the ~3.5-bits/cycle rule. Each step is one revert
from green, per the project's rule.

**Risk.** The `executeEbox` arms set indicators and do index writes
through the same locals `execute()` uses; the split must carry those out
of both functions identically (an `AuResult`/`IboxResult` struct each).
bsc's one-write-per-rule scheduling means the AU's single `executeEbox`
call site and `step()`'s single `executeIbox` call site must not both
write storage in one rule -- they are in different rules (the AU is its
own module), so this is naturally satisfied.

## 7. Status

- **Stage 0 -- done** (2026-09-03): `CYCLES<=N` check in `gen_tb.py`;
  `stepCount` at halt is the clock count. Per-unit trace flag still
  to add.
- **Stage 1 -- done** (2026-09-03): `StretchMemory.bsv` (six units,
  interleave map, 7-clock cycle, 5-clock read-out, single-requester
  MBCU with nonexistent-address handling) and `StretchStorage.bsv`
  reworked as the bus client (in-order store queue of 8, one
  outstanding read, `responseReady`/`writeReady` handshake). Three
  stall guards in `StretchCore.step()`, and the generated and hand-
  written testbenches poll the handshake instead of assuming one-cycle
  latency. Full 20-block suite green unchanged; first cycle bounds
  recorded (Problem 2.1: 94 clocks; pp.43-51 span: 2714). Found on the
  way: Bluesim's BRAM is not zero-initialized (0xAA..), so tests must
  not rely on unwritten storage reading as zero -- the smoke test now
  halts on its own data word instead of on fall-through. Not yet
  modeled: the eight-channel priority arbitration (one requester so
  far), address-invalid indication for nonexistent addresses.

- **Stage 2a -- in test** (2026-09-03): tagged bus responses
  (`RetTag`: operand, 1Y, 2Y) in `StretchMemory.bsv`; three read
  channels with priority order stores > operand > 1Y > 2Y in
  `StretchStorage.bsv`, instruction fetches held while stores are
  queued (conservative program-store compare); `StretchCore.step()`
  now begins with the IC controls -- two `YReg` buffers filled ahead
  through their own channels, a two-clock I-checker delay, freeing
  behind the instruction counter, invalidation on a taken branch, on
  `setPC`, and on a store to a buffered word (`recentStore`), with
  in-flight fetches for invalidated buffers discarded on arrival --
  and prepares each instruction from the buffers (a full word may
  straddle 1Y/2Y). The old one-fetch-at-a-time FSM is gone. Two
  real findings from the suite on the way: (1) reads on the operand
  channel must still wait for queued stores (the first channel
  generalization dropped that and a testbench read a control word
  before its store reached memory); (2) a 16-word tape transfer
  streams stores faster than four interleaved 2.1 µs units absorb
  them and overflowed the 8-deep store queue -- the exchange now
  waits for queue space per word, and an instruction does not start
  while the queue is full (the LAAR-busy wait of Perf. Char. p.3-21
  in miniature). Cycle counts with prefetch overlap: Problem 2.1 94
  -> 54 clocks, the pp.43-51 span 2714 -> 2065.
- **Stage 2b -- done** (2026-09-03): per-class time budgets (§6a),
  `ibox_timing_cb.strap` (250 table clocks, measured 291).
- **Store-close-to-fetch: found 2026-09-03 by the floating-point
  diagnostic's sign-modifier test, FIXED same day.** A load whose
  operand word was written by an immediately preceding store read the
  stale value: the look-ahead's same-word wait compared fetch addresses
  (`da`) only, and an E-box store (ST/M+) writes at removal, so a younger
  load to that word fetched before the store retired. Fix: each E-box
  level now carries `storeAddr` (its store target, `storeTarget()` --
  Fp ST/M+/M+MG, VflInt ST/M+/M+MG/M+1), a load `waitFor`s the newest
  earlier level whose `storeAddr` equals its fetch word (every current
  level is program-earlier than a new one, and they retire head-first,
  so the newest such store covers all older ones), and `levelHolds`
  (the I-box hazard check) also matches `storeAddr`. Test
  `store_close_to_fetch.strap`: `ST(N),X ; L(N),X` now reads the new
  value; the same pattern failed before the fix. This is the
  store-into-a-nearby-operand case of Perf. Char. pp.3-20..21; genuine
  operand FORWARDING (returning the store data without a re-fetch) is a
  later refinement -- the load currently waits for the store to retire
  rather than being handed the value. Residual gap: Connective CM's
  store target is not tracked (no current program stores via CM then
  reloads).
- **E-box-register-close-to-fetch: found 2026-09-06 by jb_af1c F207C1,
  fixed same day.** The sibling hazard for the E-box's OWN registers,
  words 7-15. `storeTarget()` reports only stores to storage --
  deliberately, since an FP load or add writes the accumulator, not
  memory -- so nothing made a following VFL or connective fetch of one
  of those words wait. F207C1 is `CM1111(BU,8),10.0` / `DL(U),FPK1` /
  `CT0011(BU,3),10.5`: the CT read the sign byte one half-word after
  the DL that zeroes its flag bits, and got the pre-load value. The
  sign byte itself was correct at the halt, which is what pointed at
  ordering rather than arithmetic; three half-words of separation and
  the same pair passed. Fix: a level whose fetch word is 7-15 waits
  for the newest earlier valid level whatever that level does (there
  is no address to compare against). Conservative and free -- every
  measured cycle count in the suite is unchanged, since no benchmark
  fetches those words in a hazardous position. Test:
  `decks/ebox_register_close_to_fetch.strap`.
- **Stage 3a -- done** (2026-09-03; full 21-block suite green, Problem
  2.1 113 -> 92 clocks, pp.43-51 span 4006 -> 3985, the CB loop
  unchanged at 291 since it holds no E-box work): the look-ahead of §6b, seven
  bus tags, level channels in `StretchStorage`, `LaLevel` in
  `StretchTypes`, the engine in `StretchCore.step()` (levels
  collected/issued at the top of every clock; removal and preparation
  as branches of the one instruction chain so at most one `execute()`
  runs per clock). Follow-up: the E-box busy wait and the resume wait
  had preempted preparation (four loads measured 162 clocks against
  ~115); fixed, 120 clocks, benchmark `la_timing_loads.strap`.
- **Stage 3b -- done** (2026-09-03; 23-block suite green): I-box-class instructions run
  ahead of pending levels under §6c's hazard checks (`iboxHazard`:
  operand-word compare against every level's address for the direct
  index ops, refills, Z, SIC's store and its embedded branch; drain
  for branches on arithmetic indicators and for everything else).
  Benchmark `la_timing_loop.strap`: L/+/ST/V+/CB x10 in 807 clocks
  vs ~1120 serialized. Caught by the suite: the halt (a branch to
  itself) is unconditional and hazard-free, so it executed ahead of
  pending stores and the run ended before they retired -- unconditional
  branches now drain the levels first (the machine's "BD empties the
  LA" behavior, Perf. Char. p.3-18).
- **Stage 3c -- done** (2026-09-03; 24-block suite green): branch levels for branches on
  arithmetic indicators, guessed not taken; snapshot of the sixteen
  index words and the indicators at the guess (`snapshotIndex`/
  `restoreIndex` in `StretchStorage`); I-box stores stall while a
  guess is unresolved; wrong guess cancels the younger levels and
  recovers on the next clock (index words and index indicators
  restored, instruction counter to the target, Y buffers refetched,
  12 clocks charged). `la_branch_guess.strap`: one wrong and one right
  guess, 197 clocks; injection without the restore fails the wrong-
  guess check.
- **Idiomatic-Bluespec rewrite (§1c) steps 1, 4, 5a, 5b, 5c -- done**
  (2026-09-04/05, commits cc0d401, 0068366, 59a9627, aa6d8aa, 035e385;
  suite green with every cycle count unchanged at each step): the
  E-box as a module, `step()` split into per-clock rules, the core as
  its own compilation unit (suite ~12 min -> ~3.3 min cold, ~80 s
  warm), the instruction buffers / look-ahead / timing tables as their
  own packages, and the E-box as a start/busy/resume box owning its
  operand reads. Details and the measured numbers are in §1c.
- **G1, VFL time by operation -- done** (2026-11-16): `eboxClocks` gives
  every VFL operation and connective the E-box occupancy its Perf. Char.
  Vol. 2 atlas page measures (PDF 116-142, each number cited in
  `StretchTiming.bsv`), and the "lost M+ budget" is diagnosed as the
  look-ahead's concurrent `ibusy`/`ebusy` (throughput max(prep + 2,
  E-box + 1)), not a lost charge. The atlas residual on those pages
  went from mean -18.93 clocks (423 exact of 6,098) to -3.46 (2,225
  exact); `docs/atlas_oracle.md` has the per-page table and what
  remains: store-to-I-box and word-boundary store time, the
  data-dependent unlike-sign terms, the K/CT preparation floor. Open:
  whether VFL decode is concurrent with the E-box in MIXED sequences
  (homogeneous GENER runs cannot tell). The new times exposed two latent
  look-ahead hazards, fixed in the same change. A progressive level sets
  the index indicators when it executes, and I-box instructions ran
  ahead of it: a branch on an index indicator (BZXCZ) read XCZ too early,
  and an index instruction (V-ICR) set XCZ only to have the level
  overwrite it. Both now wait while a progressive level is pending
  (`anyProgressive`/`setsIndexInd` in `iboxHazard`;
  `decks/vfl_pack_cross.strap`, `decks/vfl_index_ind_order.strap`;
  C22-6578 Problems 2.6 Method 3 and 4.7 Method 2 had lost results).

## 8. Immediate next steps

1. The codesign roadmap, §1b item 2: FP arithmetic against the
   `jb_af1c` diagnostic -- the multiply and remaining add/subtract
   blocks, then the open ops in the order the diagnostic reaches them.
2. Optional structural refinements left by §1c: the multi-cycle
   SAU/PAU timing (steps 2b/3), the branch-guess snapshot into the
   look-ahead module, `mkEBox` as its own compilation unit.
3. Per-unit trace flag (stage 0 leftover).

---

# Appendix A. Gathered specifications (the knowledge base)

This appendix captures, cited by page, the primary-source facts gathered
for the rebuild, so the plan is self-contained and no knowledge lives
only in a session transcript or a code comment. Page numbers are printed
pages; PDF page = printed + 3 for the Reference Manual (22-6530-2) and
for C22-6531. Buchholz = *Planning a Computer System* (1962). Blosk =
TR00.722. Perf. Char. = 7030 Performance Characteristics vol.1 (Mar 61).

## A.1 Word formats and addressing (Ref. Manual pp.12-21)

- **Bit/word addressing**: 24-bit bit address = 18-bit word address (high)
  + 6-bit bit-in-word (low). The whole core is one consecutively
  numbered bit string; word boundaries may be ignored. Instructions use
  18-bit (full-word ops), 19-bit (half-word/branch/index/transmit), or
  24-bit (VFL integer/connective) address parts, with zeros filling the
  missing low-order bits.
- **Index word** (p.19): VALUE (bits 0-23) + sign (24), index flag XF
  (25), two unused bits (26-27), COUNT (28-45), REFILL (46-63). VALUE is
  a signed 24-bit field interpreted as a bit address. In I/O the flag +
  bits 26-27 become control bits and part of VALUE is status.
- **Indexing** (p.20): the index VALUE is added algebraically to the
  instruction address part (a positive unsigned field). Carry out of
  bit 0 (overflow) is ignored. X0 (word 16) is not available for
  address modification; I=0 means no modification. XF/XCZ/XVLZ/XVZ/
  XVGZ/XL/XE/XH are NOT changed when an index is used for address
  modification (only when modified by an index-arithmetic op).
- **Progressive indexing** (p.21, field P bits 32-34): P=0 direct, P=4
  immediate (effective address IS the operand), P in {1,2,3,5,6,7}
  progressive. The effective address is the index VALUE directly; then
  the instruction address part is added (1-3) or subtracted (5-7) into
  the VALUE; count stepped down (2,3,6,7); refilled on count zero (3,7).
  Index result indicators set from the new index before any refill.
  Only for variable-field-length ops. Executed in two parts (prepare,
  then modify) -- the model's `pendingIdxWrite` two-step.

## A.2 The floating-point instruction set (Ref. Manual pp.78-102)

- **Format**: exponent field bits 0-11 = EF flag (0), EM magnitude
  (1-10), ES sign (11); fraction bits 12-59 magnitude, 60 sign; data
  flags T/U/V bits 61-63. Value = (-1)^s * F * 2^((-1)^es * EM). Binary
  point left of bit 12; a 1 in bit 12 = one-half. Accumulator: exponent
  bits 0-11, fraction 12-59; fraction sign in the sign byte register
  (address 10) bit 4, flags in bits 5-7. Double precision: fraction
  12-107 (96 bits), accumulator bits 60-107 the low fraction.
- **Ranges** (Fig.22, p.79): N (EF=0, |E| <= 1023, magnitudes ~10^-308
  to 10^308), XFP ("infinity-like": EF=1, ES=0, E >= 1024), XFN
  ("zero-like": EF=1, ES=1, E <= -1024). Result exponent tables for
  flagged operands: Fig.23 (add/multiply/divide), which range dominates.
- **Normalization** (p.81, bit 18 modifier, 0 = normalized): a
  normalized fraction is 1 > F >= 1/2 or zero. Left shift subtracts from
  the exponent, a right shift for fraction overflow adds one. Zero
  fractions are not normalized. Pre-normalization aligns operands in add
  and divide.
- **Sign control** (p.81-82): bit 19 "absolute sign" forces the
  operand's sign positive before the op; bit 20 "negative sign" inverts
  the sign of the unreplaced operand. For accumulator-changing ops both
  apply to the storage operand; for stores, to the accumulator.
- **Data flags** (p.82): T/U/V of the addressed operand set TF/UF/VF for
  any op that fetches. Stores put the accumulator flags into the stored
  word's bits 61-63. Only LOAD/LOAD-DOUBLE/-WITH-FLAG set the sign
  byte's flag positions.
- **Zero definition** (p.82-83): order-of-magnitude zero keeps the
  exponent of the larger-exponent operand; a forced zero (ADD TO
  MAGNITUDE with a negative sum) sets RZ but not LS.
- **Noisy mode** (indicator NM, program-set only): ones instead of zeros
  enter the low-order bits during left-shift normalization.
- **Indicators** (pp.85-86): result RLZ/RZ/RGZ/RN (from the fraction
  sign/zero); to-memory MOP; LC (unnormalized overflow / left-shift-out
  of SHF / lost remainder bit); LS (add giving a zero from cancellation,
  with exceptions); PF (unnormalized divide, |dividend fraction| >=
  |divisor fraction|); ZD (zero divisor, division suppressed); PSH
  (exponent difference > 48 in add); ZM (normalized order-of-magnitude
  zero from multiply with exponent > -1024); exponent range XPFP
  (propagated EF, ES=0), XPO (generated EF, ES=0), XPH (1024 > E >= 512),
  XPL (512 > E >= 64), XPU (generated EF, ES=1); IR (STORE ROOT of a
  negative), RU (remainder underflow, divide double). Fig.24/27
  comparison-result tables (AL/AE/AH).
- **Operations** (arithmetic action, sign result altered):
  - *Single, cheap (no big multiply/divide) -- DONE or DOABLE now*:
    `+`/`+MG` (add, add-to-magnitude); `L`/`LWF` (load, load-with-flag);
    `M+`/`M+MG` (add-to-memory, add-magnitude-to-memory); `ST` (store);
    `K`/`KMG`/`KR`/`KMGR` (compare, magnitude, for-range, magnitude-for-
    range); `E+` (add addressed operand's exponent to the accumulator's,
    fraction ignored); `E+I` (add bits 0-11 of the effective address as
    an exponent; no storage access, not boundary-monitored); `SHF`
    (shift the fraction, bits 0-10 amount / bit 11 direction; LC on a
    left-shift-out; no storage access); `F+` (add to fraction -- like
    add but both operands take the accumulator's exponent, no pre-shift).
    DONE: `+ +MG L LWF M+ M+MG ST K KMG KR KMGR * E+ E+I SHF`.
  - *Single, heavy (full multiply/divide) -- stage 4e AU*: `*` (DONE,
    48x48 multiply), `/`, `R/` (reciprocal divide), `SRT` (store root,
    exponent halved + fraction square root).
  - *Double precision -- stage 4e AU*: `D+`/`D+MG` (add double), `DL`/
    `DLWF` (load double), `SRD` (store rounded, +1 at bit 60 then
    truncate to 48), `SLO` (store low-order half), `D*` (multiply
    double), `LFT` (load factor into the FT register, address 14, for a
    following `*+`), `*+` (multiply FT by the operand, add to
    accumulator, 96-bit intermediate), `D/` (divide double, 49-bit
    quotient + remainder in RM register address 13).
  - Multiply: exponents added, 96-bit product, post-normalized up to 96
    places. Divide: divisor and dividend pre-normalized, 48-bit quotient
    (49 for double), exponent difference +1 on quotient overflow.

## A.3 The interrupt and indicator system (Ref. Manual pp.43-53)

- **Indicator register** (word 11): 64 bits, Fig.11 lists each with a
  mask class. Equipment check (MK/IK/IJ/EK, mask permanent 1), attention
  (TS/CPUS), I/O reject (EKJ/UNRJ/CBJ) and status (EPGK/UK/EE/EOP/CS),
  instruction exception (OP/AD/USA/EXE/DS/DF/IF), result exception
  (LC/PF/ZD and the FP-only IR/LS/PSH/XPFP/XPO/XPH/XPL/XPU/ZM/RU), data
  flags (TF/UF/VF/XF), transit (BTR/DTR), program (PG0-6 program-set),
  index result (XCZ/XVLZ/XVZ/XVGZ/XL/XE/XH), arithmetic result (MOP/RLZ/
  RZ/RGZ/RN), accumulator compare (AL/AE/AH), mode (NM). Indicators are
  temporary (reset by the next relevant result) or permanent (stay until
  interrupt or programmed reset). Class T/P/C/H/S = when actuated
  relative to the instruction.
- **Mask register** (word 12): bits 0-19 permanently 1, 20-47 program-
  settable, 48-63 permanently 0. A masked (mask=1) indicator turning on
  while the interrupt system is enabled causes an interruption.
- **Interruption address register** (18 bits): the interruption develops
  the number of the left-most actuated masked indicator, adds it to the
  interruption address, and fetches ONE instruction executed before a
  second interruption can occur. The instruction counter is not stepped;
  a successful branch in that instruction can replace it. IF cannot be
  turned on by the fetch of that instruction even in protected storage.

  IMPLEMENTED 2026-09-21, from p.48 in full rather than the overview.
  `StretchStorage`'s `intDueCalc` answers "is one due, and where does it
  go" -- leftmost masked indicator, EIA = IAR + N **in words** ("a table
  of 48 successive full-word locations") -- and `StretchCore`'s
  `rl_interrupt` turns that indicator off, points the fetch stream at
  the routine and leaves the instruction counter alone.
  `commitNext` is the single place the counter is committed, so
  "not stepped, but replaceable by a successful branch" is written once
  rather than at each of the three completion sites.

  THREE SCHEDULING LESSONS, each one a rebuild:
  * Two writes to `branchSeq` in one rule -- one inside a called
    function, one beside it -- is G0004, "methods that conflict in
    parallel". Two plain assignments would have been fine; a function
    call plus an assignment cannot be ordered. So `commitNext` owns the
    fetch-stream restart as well as the address.
  * Reading `mask`/`indicators` from a CORE rule to build the predicate
    compiled `mkStretchCore` and then broke the SMOKE TEST's loader:
    `readWordResp` reads every special register through `lookupSpecial`
    and `writeWord` writes them, so a new read forced an ordering
    between two exported methods the harness uses in one rule. The
    decision moved inside `StretchStorage`, which owns all four
    registers; the core reads one latched `Maybe`.
  * That rule then closed a loop through the synthesized boundary
    (G0095, `mem_writeWord -> rl_prepare -> intDueCalc ->
    mem_writeWord`). `mkConfigReg` on the four registers breaks it: the
    read is unordered against the write and yields the start-of-clock
    value, which is what the rule wanted anyway.

  AND THE FINDING THAT COST THE MOST, which is also the model being
  right: A PROGRAM CANNOT POLL DS. DS is indicator 19 and mask bits
  0-19 are permanently 1, so an ENABLED machine raising DS interrupts
  at once and the mechanism turns that indicator off before forming the
  address -- it is gone before the next instruction. Both
  storage-protection programs read DS directly and both had been green
  only because interruptions did not exist; with the mechanism in, both
  ran away to address 0, interrupting to word 19 with the interruption
  address register never set (measured: `n=19 eia=19 pc=4234`). They
  now observe the violation through the routine at table entry 19,
  which is how the machine reports it, and are stronger for it: they
  witness the suppression AND the interruption that p.32 and p.48
  together require. It is also why the decks poll indicators with the
  system disabled -- jb_af1c's operator sets *Interrupt disable* at the
  console before the tape is loaded.

  The marker those routines set has to live in words 4-31 (p.31: "0 and
  4 through 31, inclusive, never cause an address monitoring signal").
  With the boundary control bit set every address outside the monitored
  area signals, so a marker in ordinary core would be suppressed, raise
  DS again, and interrupt forever.

  AND ONE MORE BEHAVIOURAL SURPRISE, same character. A ZERO
  HALF-WORD DECODES AS `BE, 0` -- BranchOrMisc code 000 is BRANCH
  ENABLED. The smoke test ran its RNX check by stepping 40 clocks and
  hoping untouched storage stayed quiet; with interruptions implemented
  it no longer does. Measured: `BE` executed at half-word 80, and the
  interruption fired the moment RNX set OP -- correctly, since OP is
  indicator 15 and mask bits 0-19 are permanently 1, and an
  interruption turns its indicator off. The test now disables first and
  halts on a self-branch instead of wandering.
- **Enable state**: BRANCH ENABLED (BE) enables the interrupt system,
  BRANCH DISABLED (BD) disables it, BRANCH ENABLED AND WAIT (BEW)
  enables and stops (there is no machine stop; only BEW). (Since
  superseded twice: the enable flag was added with storage protection
  on 2026-09-19 and now gates the interruption mechanism itself. The
  paragraph below is kept for the reasoning, not as current state.)

  ATTEMPTED 2026-09-19 AND REVERTED, and the reason is a real
  constraint rather than a false start. The plan was the smallest
  TESTABLE slice of the interrupt system: the enable bit plus storage
  protection for the permanently protected locations 1-3, because p.45
  gates DS/DF/IF on "while the interruption system was enabled" and
  p.32 says DS is permanently masked on, so a protected store is
  ALWAYS suppressed with no mask-dependent branch. Locations 1,2,3 are
  protected regardless of the boundary registers (p.31), so no boundary
  setup is needed, and a two-sided test falls straight out: disabled,
  the store proceeds; enabled, it is suppressed and DS comes on.
  Checked first that no transcribed program stores to words 1-3, so
  nothing would regress.

  WHERE IT BROKE: storage cannot report same-cycle protection status to
  the execute stage. `writeWord` is the single choke point for
  suppression -- 64 call sites in StretchExecute reach it -- but it
  cannot raise DS, because the execute stage owns the one
  per-instruction write to `indicators`. Reporting the suppression on a
  DWire and folding DS in (either in the shared tail or inside
  setIndicatorBits) fails to schedule: bsc pulls the wire's read into
  the RULE PREDICATE, which then conflicts with the same rule writing
  it (G0004, confirmed with -show-range-conflict, the predicate
  containing st_protW.wget). A `schedule (writeWord) SB (...)`
  annotation does not parse in this bsc.

  WHAT THE REAL FIX LOOKS LIKE: route the 64 store sites through ONE
  execute-side path that both checks protection and stores -- an
  ActionValue returning whether the store was suppressed, so the
  indicator decision happens where `ind` lives. That is a refactor of
  64 call sites, not a bolt-on, and it is exactly the
  one-rule-many-copies shape this project keeps meeting: the 64 sites
  are why the check cannot simply be written at each of them.

  Recorded rather than hacked around. The enable bit ALONE compiles
  fine and is unobservable from a program, so adding it without
  protection would be untested state -- worse than nothing.

  RESOLVED THE SAME DAY, AND THE OBSTACLE ABOVE WAS NOT REAL. Of the 64
  `st.writeWord` sites, 43 write a CONSTANT special-register address --
  the accumulator halves, the sign byte, the zeros/ones counts,
  remainder, factor -- all in words 4-31, which p.31 says never signal.
  Only the computed-address stores can reach a monitored word, and they
  now share ONE execute-side predicate, `protViolates`, with about
  twenty mechanical uses. The "refactor of 64 call sites" was a count I
  had written down and never checked; checking it was what unblocked
  the work. The wire-from-storage design that would not schedule was
  never needed.

  THEN THE BOUNDARY REGISTERS, from pp.31-32 in full rather than the
  p.15 overview. `protViolates` reads word 3 through a plain-Reg
  `readBoundaries()` method -- the same shape as `irqEnabled()`, for the
  same scheduling reason -- and splits out upper (bits 0-17), lower
  (32-49) and the control bit (57) on the execute side. The 0-31
  carve-out GATES the compare rather than sitting beside it, which is
  what keeps the 43 unguarded constant-address stores correct: with the
  control bit set they would all be "outside the area". An
  address-invalid address is exempt (p.32).

  Still open, each its own piece: DF and IF (both mask-dependent,
  unlike DS, which p.32 says is permanently masked on), whole-operation
  TERMINATION (p.32 terminates the operation; this suppresses only the
  store, so a `BB` whose write is suppressed still branches), and the
  straddling rule (p.31: "an instruction or data field which straddles
  a boundary always gives an address monitoring signal" -- this
  compares one word address per store, not a field's extent).
- **Correction-routine patterns** (p.48-49): single instruction; a
  subroutine entered by STORE-INSTRUCTION-COUNTER-IF-BRANCH-DISABLED and
  returned by BRANCH ENABLED; up to 48 routines addressed from the
  interruption address register.
- **EX / EXIC** (pp.49-50): EXECUTE gives the address of a subject
  instruction fetched and executed without stepping the instruction
  counter; EXECUTE INDIRECT AND COUNT uses a pseudo-instruction counter
  stepped after the fetch. A subject instruction may not change the
  interrupt state or the instruction counter (EXE indicator). Table 6
  (Perf. Char.) gives their timing: decode + LA drain + fetch (per an
  address-dependent table) + the subject op + LA drain + 3.0 us refetch.

## A.4 Remaining instruction semantics (Ref. Manual pp.22-33, 55-77)

- **Refill (R) / Refill on Count Zero (RCZ)** (p.26): replace the full
  word at the effective address's word with the word at that index
  word's REFILL field (bits 46-63). RCZ only if the count field (28-45)
  is zero. Index flag / index result indicators set from the original.
- **Count and Branch (CB) / Count, Branch, Refill (CBR)** (p.26): count
  down index J, increment VALUE per the advance code (bits 23-24: 00
  none, 01 add one in bit 18 = a half-word = 32 bits, 10 add one in bit
  17 = a word = 64 bits, 11 subtract one in bit 17), then branch on the
  resulting count being non-zero (or zero, bit 30). CBR also refills if
  the count reached zero.
- **Rename (RNX)** (p.27): store the index word in J into X0's REFILL-
  addressed location, put the effective address's word into J, replace
  X0's refill with bits 0-17 of the effective address. AD/DS/DF rules
  for names in 0-31.
- **Load Value with Sum (LVS)** (p.28): add (into bits 0-24 of J) the
  value fields of the index registers selected by ones in address bits
  0-15 (multiple indexing); no address modification.
- **Load Value Effective (LVE)** (p.28-29): indirect addressing -- the
  effective address selects another instruction whose own effective
  address (+ sign) is placed in J; chains through further LVEs; a loop
  is broken after ~1 ms by USA. The final non-LVE instruction is not
  executed, only its effective address computed.
- **Store Value in Address (SVA)** (p.29-30): replace the address field
  (18/19/24 bits per the target op's class) of the instruction at the
  effective address with bits 0-17/18/23 of J's value field. Used for
  self-modifying setup in the diagnostics. The manual gives only the
  three numbers; the width rule itself comes from jb_ax3a p.140, which
  writes it out as the machine's own length tag read outward from bit
  27 -- bit27=1 direct index 19, bits26-27=10 FP 18, bits25-27=100
  CB/BIND 19, bits24-27=1000 full word 24, bits23-27=10000 immediate
  index 19, bits23-27=00000 misc 19. All three widths are exercised
  (ibox3_sva_fp, _dix, _full).
- **Transmit (T) / Swap (SWAP)** (p.30-31): move a block of `count` full
  words (count from index J bits 28-45, 0 meaning 2^18; or immediate,
  bits 51-54, 0 meaning 16) from the left effective address to the right.
  Modifier bits 55-57: 57 = bidirectional (swap), 56 = immediate count,
  55 = backward (addresses decrement). Modeled today, since
  2026-10-18: **forward, non-swap, ANY count, immediate or direct** --
  the first word in the execute arm and the rest in `StretchCore`'s
  `rl_xmit`, one per clock, with protection and installed-address
  checked per word (p.30: an invalid or protected address "is not
  detected... until the data transmission actually encounters" it).
  SWAP and backward still set OP and no-op
  (`decks/transmit_scope.strap`, `decks/transmit_multiword.strap`).
  Until 2026-09-22 bit 57 was
  DISCARDED by the decoder, so a forward SWAP executed as a one-word
  Transmit and the count was never read at all; both were silent, and
  unreachable from STRAP until the assembler could encode Transmit.
- **VFL integer** (pp.55-77): L/ST/+/M+/K and variants, byte size 1-8,
  offset (accumulator bit position), signed/unsigned/decimal/binary
  modifiers; immediate addressing (P=4) with the operand left-justified.
  Decimal mode and radix conversion decode but are OP-invalid today.
- **Connectives** (Fig.20, p.75-77): 16 boolean functions x {CONNECT
  (to accumulator), CONNECT TO MEMORY, CONNECT FOR TEST}; byte size 8
  assumed; the left-zeros / all-ones counts at word 7 and partial-field
  padding not modeled.
- **Bit branching** (p.100): a full-word op testing/optionally modifying
  a single indicator bit anywhere in storage. Decoded, not executed.

## A.5 The arithmetic units (Buchholz pp.208-216, Perf. Char. ch.3)

- **Serial arithmetic unit (SAU)**, Fig.14.6: symmetric byte extraction
  (16-of-128 then 8-of-16 switch matrices) from A/B (accumulator) and
  C/D (operand), a binary adder OR a logic unit, true-complement switches
  before and after, a decimal corrector, one byte-pair per clock. Handles
  VFL add/subtract/compare/load/store, connectives, decimal, radix
  conversion, FP exponent arithmetic. SAU equation (Perf. Char. table 3):
  pre-execution 1.8 us, execution 0.6 us per byte, termination 0.6 us
  (7.2 us full-word), plus unlike-sign/recomplement/forced-zero extras.
- **Parallel arithmetic unit (PAU)**, Fig.14.7: 100-bit carry-propagate
  adder with 4-bit carry look-ahead (0.15 us for 96 bits, 1s-complement
  subtraction with end-around carry to absolute-value form); a shifter
  (4 right / 6 left per step); the multiply tree -- 12 multiplier bits
  per cycle decoded as four 3-bit groups selecting +-multiplicand
  multiples fed to four carry-save adders (S = A xor B xor C, C' = AB or
  AC or BC), two in parallel then two in series; divide by table-selected
  multiples 1, 3/2, 3/4 of the divisor skipping over 1s/0s (~3.5 quotient
  bits per cycle, Figs 14.11-14.13). Handles FP fraction add/multiply/
  divide (single 48-bit, double 96-bit) and VFL binary multiply/divide.
  FP instruction times: Perf. Char. table 2 (pre-execution + execution
  cycles at 0.3 us).

## A.6 The instruction unit and look-ahead (Blosk, Buchholz ch.15, Perf. Char.)

- **I-box registers** (Blosk pp.7-15): ICR (19) + adder giving n..n+3;
  1Y/2Y (two 64-bit instruction buffers, four half-word instructions);
  index storage XS (17-word x 73-bit core, word 17 = timer/clock, 500 ns
  read, 2 cycles to store) with data register XR; preparation/execution
  register Z (64 + 3-bit P); working register W (19); 24-bit index adder
  IAU with in-buses A (IC/W/XR/Z, complementable) and B (Y/Z); shared
  I-checker (ECC->parity, 0.6 us); updated indicator register (XF/XCZ/
  XVLZ/XVZ/XVGZ/XL/XE/XH). Up to six instructions in progress.
- **Control areas** (Blosk pp.25-27): IC controls (keep 1Y/2Y full,
  program-store compare invalidates a prefetched word); preparation
  controls (Y->Z transfer, XF index fetch, MOD modification, WBC word-
  boundary-crossover test); look-ahead load; instruction-execution
  (I-box ops execute here); branch (index-indicator and unconditional
  resolved in the I-box; arithmetic-conditional guessed not taken).
- **Look-ahead** (Buchholz ch.15, Cocke/Kolsky III.C): four levels, each
  {op code, 8 tags (level filled/checked, internal operand, IC valid, LA
  op code, word-boundary crossover, no-op, from), 15 indicators, IC,
  64-bit operand + forwarding bit F + forwarding address FA}; five ring
  counters C1 (I-unit/IAU load), C2 (operand fetch), transfer-bus, C4
  (arithmetic remove), C3 (store check), advancing under interlocks I1
  (unexecuted store), I2 (store), I3 (all fetches started), I4 (next
  ready), I5 (unexecuted arithmetic op); one LAAR with store forwarding
  (store-close-to-fetch cases (1)-(3), Perf. Char. pp.3-20..21); all
  stores done by LA; index-recovery pseudo-store levels; recovery
  (housecleaning) on interrupt or wrong-way branch. Bus priority:
  exchange > disk > look-ahead > I-box (8 requesters).
- **I-box timing tables** (Perf. Char. ch.3, dec = 0.6 us, at 0.3 us
  clocks): table 4 direct index (LX 4.8, LV/LC/LR/SV/SC/SR/V+/V+C/KV/KC
  4.2, SX 1.2, V+CR 8.4 us + dec), table 5 immediate (LVI/LCI 2.4,
  V+IC 3.0, V+ICR 7.2), table 6 misc (R/RCZ/Z, EX/EXIC with LA drains),
  table 7 unconditional branch (B 3.6, BR 4.8, NOP 1.2, BD +2 LA drains),
  table 8 index branch (CB successful 4.2 / unsuccessful 3.6, CBR 6.6/
  6.0). FP prep one per 1.2 us; VFL prep 3.6 us min + 0.6 per level or
  index. Table 9 transmit.

## A.7 Memory, address monitoring, clocks, states (Buchholz ch.14, Ref. Manual pp.15,20,51-54)

- **Memory** (Buchholz §14.1): 16,384-word units, 2.1 us read-write
  cycle, own clock/addressing/data registers; six units typical -- four
  4-way interleaved (65,536 addresses) + two 2-way (32,768). MBCU
  (§14.3): 8 requesters, priority as above, one request per 0.3 us,
  ~1.6 us return when free, holds requests for busy units, 3-bit return
  tag.
- **Address Invalid** (p.20): an effective word address not physically
  installed sets AD; the instruction executes as a NO OPERATION. A
  branch to an invalid address is also a no-op; a negative effective
  address is not invalid (its magnitude is used).
- **Address monitoring / storage protection** (p.15, and pp.31-32 in
  full): two boundary registers (word 3: upper 0-17, lower 32-49,
  control bit 57) define a region; an alarm (DS store / DF fetch / IF
  instruction fetch, gated by the interrupt system enabled + mask)
  fires for an effective address inside OR outside the region,
  control-bit selectable; storing in protected areas is suppressed.
  THE POLARITY WAS NEVER AN OPEN QUESTION -- p.31 says it in one
  sentence: "When the boundary control bit is zero, a signal is
  obtained for a comparand inside the specified area.  When the
  boundary control bit is one, a signal is obtained for a comparand
  outside the specified area."  This file carried "still to source from
  Appendix C" in two places for months because the overview on p.15 was
  read and the operand-designation chapter twenty pages later was not.
  The area is HALF-OPEN, [lower, upper): p.31, "all words in subsequent
  locations up to, but not including, the address in the upper boundary
  register", and "if it is equal or smaller, no words are contained in
  the core storage area".  References to locations 0-31 are INDEPENDENT
  of the boundary registers -- 1, 2, 3 always signal, 0 and 4-31 never
  do -- which is a gate on the boundary compare, not a clause beside
  it: with the control bit set, the special registers 4-31 lie outside
  every area a program can name.
- **Clocks** (p.15): interval timer measures short intervals, settable,
  sets Time Signal (TS) when the period ends, can interrupt; time clock
  runs continuously, not programmer-alterable. Word 1 = timer bits 0-18,
  clock 28-63 (Appendix C). ~~Step rate still to confirm.~~ **SOURCED
  2026-09-24 — printed p.34 (PDF 37), twenty pages past the p.15
  overview this entry was built from: 1,024 (2^10) cycles per second,
  one pulse ~every millisecond, ONE oscillator driving both clocks,
  "updated consecutively in the same time interval" (p.35). TS fires on
  the 1->0 transition only, and the next pulse reloads the timer to ALL
  ONES unless the program changed it; the timer does not stop at zero.**
  Same failure mode as the boundary-polarity correction: the overview
  chapter was read, the detail chapter twenty pages later was not.
- **System states** (pp.51-54): running, programmed waiting (BEW),
  initial program load (IPL key: terminate current op, disable
  interrupts, run from a channel signal), initial power on (registers
  0-12 random, interrupts disabled). Two status lights (running /
  inactive). At power-on registers 0,2-12 hold random bits.

## A.8 Timing oracles (Perf. Char. vol.1 ch.4 + vol.2)

- **Table 10** (p.4-9), "Execution Frequency Chart": per benchmark, the
  count of each operation, total execution time (ms), average us/op.
  Weather inner-loop AO: 1711 ops (FP 1364, VFL 98, index 100, branch 97,
  misc 52), 5.98 ms, 3.5 us/op; A1 5.57; A2 7.0135; grid param 1883 ops,
  7.07 ms, 3.8; elementary functions .38/.309 ms.
- **Benchmarks** (source in vol.2, 189 pp): GERB2 matrix inversion (10x10
  0.02 s ... 100x100 14.61 s), MXM16 matrix multiply (25x25 0.20 s ...
  125x125 21.44 s), PRIMC prime sieve 106.7 s (two-thirds an
  interruption table -- the interrupt timing test), Monte Carlo 10,000
  particles 33 s. These are the stage-5 `CYCLES<=` oracles once their
  source is transcribed.

## A.9 Complete instruction mnemonic set (pocket card X22-6533)

The authoritative enumeration of every documented instruction, from the
STRAP mnemonic operation-code tables on the pocket card. "(A)" = sign
modifiers N/A/NA apply; "(I)" = index field; "(dds)" = data description.
This is the master checklist for "every documented feature"; each
non-modeled entry is a future target.

**Floating point (full word).**
Add/subtract family: `+ -` , `+MG -MG` (to/from magnitude). Multiply:
`* *+ *A+ *N+ *NA+` (multiply, multiply-and-add and its absolute/negative
variants). Divide: `/ R/` (divide, reciprocal divide). Double precision:
`D+ D- D+MG D-MG DL DLWF D* D/`. Exponent: `E+ E+I E+AI E- E-I E-AI`
(add/subtract, immediate, absolute-immediate). Fraction: `F+ F-`. Shift:
`SHF SHFL SHFR` (by address / dedicated left / dedicated right). Load:
`L LWF LFT DL DLWF`. Store: `ST SLO SRD SRT SNRT Z` (store, low-order,
rounded, root, negative root, zero). Compare: `K KMG KR KMGR`. Misc:
`NOP R RCZ`. Branch: `B BD BE BEW BR`. `SIC` (store instruction counter
if). `EX EXIC` (execute, execute indirect and count).
*Modeled now*: `+ +MG - -MG L LWF ST K KMG KR KMGR M+ M+MG * E+ E+I SHF`
(SHF by address) `B BD BE BEW BR NOP R RCZ Z SIC`. *Open (stage 4e /
later)*: `* variants *+ / R/ SRT SNRT`, all double precision, `E±I/AI
E-`, `F+ F-`, `SHFL SHFR`, `LFT`, `EX EXIC`.

**Variable field length (full word).** `+ +MG - -MG` , `* *+ *I+ *N+
*NI+ /` (multiply/divide, immediate/negative variants), `C CM CT` (the
16 connectives x connect / to-memory / for-test), `CV DCV LCV LTRCV`
(convert, convert double, load converted, load transit converted),
`K KE KF KFE KFR KR` (compare and compare-field family), `L LF LWF LFT
LTRS` (load, load field, with flag, factor, load transit and set),
`M+ M+1 M+MG M+A M- M-1 M-MG M-A` (to-memory add/subtract, one, magnitude,
absolute), `SF SRD ST` (store field, rounded, store). Modes: B/BU/D/DU
(binary/unsigned, decimal/unsigned) and P (progressive). *Modeled*: `L
ST + M+ K`, binary modes, connectives (BS=8), immediate (P=4),
progressive. *Open*: decimal, radix conversion (`CV/DCV/LCV`), multiply/
divide, compare-field variants, `SF`, `M±1`, `M±A`, transit ops.

**Direct index arithmetic (half word).** `LX LV LC LR SX SV SC SR`
(load/store value/count/refill/index-word), `V+ V+C V+CR V- V-C V-CR`
(advance value, count, count+refill), `KV KC` (compare value/count),
`RNX LVE LVS SVA` (rename, load value effective, load value with sum,
store value in address). *Modeled*: `LX LV LC LR SX SV SC SR V+ V+C V+CR
KV KC SVA`. *Open*: `V- V-C V-CR` (subtract), `RNX LVE LVS`.

**Immediate index arithmetic (half word).** `LVI LVNI LCI LRI C+I C-I
V+I V+IC V+ICR V-I V-IC V-ICR KVI KVNI KCI LVS`. *Modeled*: all but
`LVS`.

**Count and branch (half word).** `CB[R][Z][H|+|-]` -- the 16 variants
(count, +refill, +branch-on-zero, +half/plus-one/minus-one value).
*Modeled*: all 16 encode; CB and CBR executed and tested.

**Branch on indicator (half word).** `B[Z]<indicator>[Z]` for each of
the 64 indicators (branch on, or on zero of, optionally clearing).
*Modeled*: full grammar, index and arithmetic indicators.

**Branch on bit (full word).** `BB BB1 BBN BBZ BZB BZB1 BZBN BZBZ`
(branch on bit, set-to-one, negate, zero, and the zero-bit forms).
*Open*: decoded, not executed.

**Transmit (full word).** `T T] SWAP SWAP]` (transmit / swap, forward /
backward with the "]" backward marker), immediate or index count.
*Modeled*: forward `T`, one word, non-swap.

**Input-output (full word).** `RD W CCW REL CTL LOC` (read, write, copy
control word, release, control, locate) each with an optional `(SEOP)`;
control functions `BS SP SPFL ERG REW UNLOAD WEF CRDRUN` (backspace,
space, space file, erase gap, rewind, unload, write end of file, card
run-out), density/parity `HD LD ECC EVEN NOECC ODDECC ODDNEC`, and light/
gong `KLN RLF RLN TILF GONG`. *Modeled*: `RD W CCW REL`, `CTL` for the
tape's REWIND/BACKSPACE codes; the rest of the control functions open.

## A.10 Special storage assignment and indicator list (pocket card X22-6533-1)

The exact special-storage layout (addresses 0-31) and the complete
indicator list, read off the reference card. This supersedes the
approximate bit positions given above where they differ.

**Special storage assignment** (Length = field width in bits, then bit
positions; P = permanently protected area):
| Addr | Name | Bits |
|---|---|---|
| 0 | Zero | 0-63 |
| 1 (P,a) | Interval Timer | 0-18 |
| 1 (P,b) | Time Clock | 28-63 |
| 2 (P) | Interruption Address | 0-17 |
| 3 (P) | Upper Boundary | 0-17 |
| 3 (P) | Lower Boundary | 32-49 |
| 3 (P) | Boundary Control Bit | 57 |
| 4 | Maintenance Bits | 0-63 |
| 5 (b) | Channel Address | 12-18 |
| 6 | Other CPU Bits | 0-18 |
| 7 | Left Zeros Count | 17-23 |
| 7 | All Ones Count | 44-50 |
| 8 | Left Half of Accumulator | 0-63 |
| 9 | Right Half of Accumulator | 0-63 |
| 10 | Accumulator Sign Byte | 0-7 |
| 11 (c) | Indicators | 0-63 |
| 12 (d) | Mask | 0-63 |
| 13 | Remainder | 0-63 |
| 14 | Factor | 0-63 |
| 15 | Transit | 0-63 |
| 16-31 | Index Registers X0-X15 | 0-63 |

Footnotes: a = read-only except for store-value/count/refill/address;
b = read operation only; c = indicator bits 0-19 are read-only;
d = mask bits 0-19 always one, 48-63 always zero. (This is why the
model keeps word 11 read-only via generic STORE and word 12's mask
forced.) The interval timer and time clock are BOTH in word 1 (a
19-bit down-counter in 0-18 and a 36-bit up-counter in 28-63); the
boundary control bit is bit 57 -- its inside/outside polarity is the
one storage-protection detail still to source. The timer/clock STEP
RATE is not on the card. It is **Reference Manual printed p.34**: "the oscillator operates at 1,024 (2^10) cycles per second", with p.35 adding that the time clock is stepped by "the same 1024 cycle per second oscillator". **IMPLEMENTED 2026-10-16**: `bsv/StretchTiming.bsv`'s `oscPulseNumer`/`oscPulseDenom` divide the 0.3 us model clock by the EXACT RATIONAL 78125/24 (= 3255.2083... clocks per tick) with a Bresenham accumulator, so 24 ticks are exactly 78125 clocks and the rate does not drift; the stepping itself is `bsv/StretchStorage.bsv`'s `oscillatorStep`, checked by `decks/interval_timer_steps.strap`.

**Indicator list** (No. / mnemonic / mask / class): mask 1 = permanently
masked (0-19), m = program-settable (20-47), 0 = permanently unmasked
(48-63). Class: P permanent (off only by interruption or branch-on-
indicator), T temporary (reset by a later relevant operation), C when
set the instruction still completes, H when set execution terminates,
S when set execution is suppressed (except EX/EXIC/T/SWAP).
0 MK(P,H) machine check; 1 IK(P,H) instruction check; 2 IJ(P,S)
instruction reject; 3 EK(P,C) exchange control check; 4 TS(P,C) time
signal; 5 CPUS(P,C) CPU signal; 6 EKJ(P,S) exchange check reject; 7
UNRJ(P,S) unit not ready reject; 8 CBJ(P,S) channel busy reject; 9
EPGK(P,C) exchange program check; 10 UK(P,C) unit check; 11 EE(P,C) end
exception; 12 EOP(P,C) end of operation; 13 CS(P,C) channel signal; 14
reserved; 15 OP(P,S) operation code invalid; 16 AD(P,S) address invalid;
17 USA(P,S) unended sequence of addresses; 18 EXE(P,S) execute
exception; 19 DS(P,S) data store; 20 DF(P,* ) data fetch; 21 IF(P,* )
instruction fetch (* = class S when mask one, else C); 22 LC(P,C) lost
carry; 23 PF(P,C) partial field; 24 ZD(P,C) zero divisor; 25 IR(P,C)
imaginary root; 26 LS(P,C) lost significance; 27 PSH(P,C) preparatory
shift > 48; 28 XPFP exp flag positive (E >= 2^10); 29 XPO exp overflow
(E >= 2^10); 30 XPH exp high (2^10 > E >= 2^9); 31 XPL exp low (2^9 > E
>= 2^6); 32 XPU exp underflow (E <= -2^10); 33 ZM exp flag negative (E
<= -2^10); 34 RU remainder underflow (E <= -2^10) -- all P,C; 35 TF, 36
UF, 37 VF data flags T/U/V (T,C, reset by VFL/FP ops needing a data
fetch); 38 XF(T,* ) index flag (* = class S with index branching + mask
one + system enabled, else C); 39 BTR(P,C) binary transit; 40 DTR(P,C)
decimal transit; 41-47 PG0-PG6(P,C) program indicators; 48 XCZ, 49 XVLZ,
50 XVZ, 51 XVGZ index count/value zero/less/greater (T,C, reset by
index arithmetic other than comparisons); 52 XL, 53 XE, 54 XH index
low/equal/high (T,C, reset by index comparisons); 55 MOP(T,C) to-memory
op; 56 RLZ, 57 RZ, 58 RGZ, 59 RN result less/zero/greater/negative
(T,C, reset by VFL/FP non-comparison ops); 60 AL, 61 AE, 62 AH
accumulator low/equal/high (T,C, reset by comparisons); 63 NM(P,C)
noisy mode.

**Transmit/Swap and index-arithmetic mnemonics** (completing A.9 from
the card's own tables): `T TI TB TBI` (transmit, immediate, backward,
backward-immediate) and `SWAP SWAPI SWAPB SWAPBI`; count-and-branch
`CB/CBR/CBZ/CBRZ` each with `+`/`-`/`H` (add one / subtract one / add
half to value), `K` meaning index register 1 only; index arithmetic
`C+I C-I KC KV LC LR LV LVE LVS LX RNX SC SR SV SVA SX V+ V+C V+CR V+I
V+IC V+ICR V-I V-IC V-ICR` (`*` codes = immediate or, in OP2,
progressive indexing).
