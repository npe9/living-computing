# ref/pu STATE (generated: python3 tools/state.py --write; do not edit)

Pins: ref/pu/u3_goals.py, u3e_ipl.py, u2_append.py, check_pu.py. Story: ref/pu/readme/rassy.md "The rassy-decoding step", then ref/pu/readme/u3e.md.

## Runs (pinned)
- append2 (U3): 41 of 41 matched, 3 picks, no stop
- APPEND16: 16/16 (try_me_else .. proceed, pick 2 reads only firmware-written state)
- u2_append standalone: 15/16, 49 words, stop at instruction 15 (seeds the scheduler)
- suspend: 22 of 23 matched (1 skipped), 4 picks, 1 suspends, 1 wakes, no stop
- stream: 64 of 68 matched (4 skipped), 5 picks, 2 suspends, 2 wakes, no stop
- slice: 33/33, 664 words, no stop
- crr_proceed: 26/26, 432 words, no stop
- slice_short: 16/33, 417 words, stop 16 cell 201
- crr_proceed_short: 16/26, 289 words, stop 16 219f: ALU input from a read of memory never written
- twovar: 18/18, 283 words, no stop
- prio: 2/15, 17 words, stop 2 1d94: CNDF 1 (condition not known)
- ECR probe (crr_proceed + 2038): 203a: CCF 1b (rassy unify_write mar2 mdr2): not modelled
- U3e ipl (ref/pu/u3e_ipl.py, ipl_loader:load/4): 415/1157, 19352 words, stop 417 hash 'no set-up form for hash'; merger probes at 339 (u3e_merger.py): 31 pinned, 5 stop

## U4a: the Bluespec PU (bsv/PimKl1Pu.bsv; bsv/run_pu_lockstep.sh, pins in ref/pu/u4_lockstep.py)
- lockstep: 15 runs, 211469 held words matched word for word, stops 1d94, 203a, 216c,21b3,31ee, 219f, 336a,3378,337d matched
- sweep of the whole WCS (each non-zero word once): 21108 records and 2447 stops identical
- coverage, ref/pu pinned runs (ref/pu/pu_coverage.py): image 2 890 of 18343 non-zero words (4.9%), syspsi 0 of 5213
- coverage, Bluespec PU in lockstep: image 2 890 of 18343, syspsi 0 of 5213

## Injections (--inject NAME; tools/inject_rediff.sh re-runs them all)
- 359 in all: check_pu 11, u2_append 81, u3_goals 116, u3e_ipl 131, u3e_merger 20

## Open undecoded fields (hand-kept in tools/state.py PU_OPEN)
- 203a CCF 1b unify_write: semantics undecided (cell 10, ECR probe, crr_proceed_short)
- 1da3 JMPF 1 goto jr: JR the source (rassy), base/JR combination undecided (prio probes)
- 1d94 CNDF 1: carry or borrow, not decidable by value here (prio stop); decided carry (a >= b) at 2981 and 1e7e only (CND1_WORDS: b_shift_left, new_vector's size check; discriminated)
- 2269 ALU operation em2_01: not decoded (crr_proceed entered at 2003, PMPF-set only; not pinned)
- ALF 2 EM2 0 / 10 (rassy tag_to_value / value_to_tag) and 8 (prior): named, not modelled (the sweep's ALF 2 stops) but EM2 0 at 0f32 (TAG_TO_VALUE_WORDS); EM2 1-7, 9-f decided (byte_operation), EM2 3's half NOT discriminated by a run
- u3e R04 written by the end word = next + 1 (END_WORD_R04, INFERENCE, held two-cell exits; mechanism not printed): decides FAIL 44; deref_reg kept-as-stored form (DEREF_REG_STORED, OURS)
- u3e display_console set-up MDR1 := A[x], MAR1 := its value (x_val, INFERENCE, TM-862 A/S stages); dereference first NOT discriminated (A0 held directly); less_than tests both tags, NOT discriminated from x alone (lt_tested_x)
- u3e S9 = rassy load_jr, JR := 7ff8 | CNDF & 7 (INFERENCE), and DSTF e = special registers wcs0-2 / mcr taking the PREVIOUS word's ALU result (INFERENCE, discriminated by cmp_console vs the CSP's register_halt): word-scoped to 0f1f-0f33; other S9 words raise, other DSTF e still R0e; WCS word assembly OURS
- u3e (10 : 42) = new_vector's size limit (VECTOR_LIMIT: meaning INFERENCE, VPIM; value 800000 OURS), only >= 400 discriminated; JMPF 1 CNDF a condition at 1ef6 / 1ef8 (J1_CNDF_WORDS, INFERENCE, rassy), pass count NOT discriminated. 165 matched (ninth step): header {VDESC, body}, n, n (kbnheap.kl1) off f3p, body at R1f, paired with pimm.py's cell by cell (vector_layout, OURS projection, discriminated); the cell past the body at R1f ({02, 400}, nv_top, OURS): reader UNDECIDED. SC2F e WRBF clear = W(EM2), SC2F 4-7 = A[op/x/y/z] (rassy names, INFERENCE; merge x = y = 3: x vs y NOT discriminated). 167 merge matched (tenth step): input cell {MGHOK, R} + 5-cell record {output, {GOAL, n}, {FPREC, R13}, {MOD, m}, {INTo, pc - m}} (order as Multi-PSI TR-466 Fig. 2 / PDSS merger_record, lineage; MOD/offset values checked, role INFERENCE from excpt_tbl.kl1); since the merger replacement (owner "Replace", 2026-12-01) pimm.py writes the same record and cell (merger_cells pairs them, merger_fpp declares word 2; merger_layout removed); R16 + 1 (MERGERS_IN_R16, INFERENCE, PDSS number_of_children++). ODPF 2 entry JMPF f tests the S-stage tag test (ODPF2_S_COND, INFERENCE). Eleventh step: cond MRP (CNDF 7 EM1 1e) = some MRB on in the chain, NOT SRP (MRP_SOME_ON, INFERENCE; PDSS deref.c / get_value MRBON, HELD-SOURCE): FAIL 176 was the old reading (24b8 stamped an all-white REFo REFx); discriminated at 176 and the stream's 24 (bind through REFx -> LISTx, BIND_MRB declared, OURS); 2442 (51 etc.) NOT discriminated. {REFx} -> {LISTx} on the match side row 1 (S_MATCH_MRB_ON, INFERENCE). 339 get_value: the merger's unify-time half (0802 -> 09ce -> 3c42) runs to its end (twelfth step); since the replacement 339 matches (merger_mrb, OURS: the firmware given pimm.py's MRB, the copying arm), 340-348 match, STOP 349 read_variable 34a1. Twelfth step: 3c46 = rassy 'xr shift_left 10' (XR << 16, COND the sign: HELD-SOURCE form) on XR := DR = istr (3c44's special-register read; DR the thesis p.129 interface register; DR_WORDS, INFERENCE; istr 0 OURS, SREG_OURS): shift amount NOT discriminated (XR 0); 3cff alf_zero = the previous word's ALU flags (ALF_PREV_WORDS, INFERENCE; ALF vs set_alf UNDECIDED); ADF 3 = (mdr1, mar1) (ADF3_WORDS, rassy HELD-SOURCE); 3d8a case_branch on the old TDAR (CASE_OLD_TDAR_WORDS, INFERENCE): all word-scoped. The merger's arms read by 26 probes at 339 (u3e_merger.py; pimm.py and the Bluespec core follow them, 15 compared equal, 2 loud on both). NOT run: the slit/istr arm 3c49-3c5f (STOP 3c57 shift_left), the parent check 3de7 body, illegal_merger_input. Thirteenth step: 34a1's refo row run (DEREF_RUN, INFERENCE), 3452 select d = W1d (word-scoped); read_single / sp_step (OURS: pimm.py marks a list's element, PDSS read_car does not: pimm.py gap open); x_tdar form (switch_on_non_vector / _constant), MRP at 2401 NOT discriminated; STOP 351 2481: MAR2 after an ODPF 2 entry not given. Past 4d25: ALF 3 EM2 19 = or (rassy 1x -> x, value NOT discriminated), MCF 0a/19 set_slit_check (INFERENCE). Fourteenth step: x_tdar MAR2 := A[x] (X_TDAR_MAR2, INFERENCE; only "not a REFo" discriminated, a REF operand NOT decided); collect_list = push on R1a (ODSF 2 = MDR2, INFERENCE); SC2F 2 = rassy dpt_ir, the second cell (HELD-SOURCE name); STOP 390 integer_to_floating_point (no set-up form). Merger probes: 0e36 held TDAR, 3c57 / 3c5c shift_left, alf_sign, 3c5e W18 (all INFERENCE, word-scoped); 3d4d (out_input) not examined. Fifteenth step: pimm.py write_variable in the firmware's layout (an element {REFo/x, cell}, HELD-SOURCE 3195-3199; declarations indirect / sp_step_indirect removed); set_vector_element's in-cell-variable copy rule (OURS) NOT re-examined; 23:FC f_r_r set-up MDR1 := A[y], MDR2 := F (INFERENCE, rassy-read 35e8-35ec; only F < 4 and a non-float A[y] run: the float arithmetic 3625-36ac, prior, NOT run); JMPF 2 TDAR five bits, SC2F 3 dpt_ir_pull into IR (INFERENCE); STOP 417 hash: the firmware's hash 26e1 vs pimm.py's PDSS hash (OURS): decision open
- u3e R15 (crr) after enqueue_goal_external: crr - 1 ADOPTED (S stage MDR2 := R(10 | EMO1), INFERENCE; thesis p.128 WR set-up), value NOT discriminated (quota near 2^24)
- u3e another tag held directly, MRB on: row 5 (S_DIRECT_MRB_ROW, INFERENCE), NOT discriminated from row 4; TDPF 1's TDAR column NOT discriminated (wait); put_marked_value's other row entry | 4, TDAR column 5 (ODPF0_OTHER_ROW, INFERENCE, discriminated), its REFo row 3278 and REFx NOT run
