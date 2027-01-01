#!/usr/bin/env python3
"""Short STATE files, generated from the pins so they cannot drift.

    python3 tools/state.py pu        print ref/pu's state (ref/pu/STATE.md)
    python3 tools/state.py mendels   print MENDELS's state (psi/MENDELS_STATE.md)
    python3 tools/state.py --write   regenerate both files
    python3 tools/state.py --check   both files equal what the pins give, each
                                     under 40 lines, and each hand-kept item
                                     still found in its README page section

Everything but the hand-kept lists (PU_OPEN, MENDELS_NEXT below) is read
from pin constants and the committed tape by import: nothing is run.  A
pin that moves without `--write` makes `--check` print STALE with the
first differing line; quick_checks.sh runs `--check`.

The hand-kept lists say what the pins cannot (an undecoded field, the
manual's next step).  `--check` requires each item's KEY to appear in
the README page section it was read from (ref/pu/readme/*.md,
psi/readme/*.md: the READMEs' detail since the 2026-11-30 split), so
an item the page drops is flagged too.
"""
import json
import os
import sys

PIM = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PU_STATE = os.path.join(PIM, 'ref', 'pu', 'STATE.md')
MENDELS_STATE = os.path.join(PIM, 'psi', 'MENDELS_STATE.md')
MAX_LINES = 40

# Hand-kept: the open undecoded fields, read from ref/pu/readme/rassy.md "The
# rassy-decoding step" and ref/pu/readme/u3e.md.  (key that must appear in
# one of those sections, the line.)  A section is (page, head).
PU_RASSY = os.path.join(PIM, 'ref', 'pu', 'readme', 'rassy.md')
PU_U3E = os.path.join(PIM, 'ref', 'pu', 'readme', 'u3e.md')
PU_FAMA = os.path.join(PIM, 'ref', 'pu', 'readme', 'family_a.md')
PU_FAMB = os.path.join(PIM, 'ref', 'pu', 'readme', 'family_b.md')
PU_F4 = os.path.join(PIM, 'ref', 'pu', 'readme', 'f4.md')
PU_SECTION = ((PU_F4, '## F4, second milestone: boot0 to 257, boot to 27 (2026-12-08)'),
              (PU_F4, '## F4, fourth milestone: the REF arms and four routines (2026-12-08)'),
              (PU_RASSY, '## The rassy-decoding step'), (PU_U3E, '## U3e'),
              (PU_U3E, '## U3e, second step'), (PU_U3E, '## U3e, third step'),
              (PU_U3E, '## U3e, fourth step'), (PU_U3E, '## U3e, fifth step'),
              (PU_U3E, '## U3e, sixth step'), (PU_U3E, '## U3e, seventh step'),
              (PU_U3E, '## U3e, eighth step'), (PU_U3E, '## U3e, ninth step'),
              (PU_U3E, '## U3e, tenth step'), (PU_U3E, '## U3e, eleventh step'),
              (PU_U3E, '## U3e, twelfth step'), (PU_U3E, '## U3e, thirteenth step'),
              (PU_U3E, '## U3e, fourteenth step'),
              (PU_U3E, '## U3e, fifteenth step'),
              (PU_U3E, '## U3e, sixteenth step'),
              (PU_U3E, '## U3e, seventeenth step'),
              (PU_U3E, '## U3e, eighteenth step'),
              (PU_U3E, '## U3e, nineteenth step'),
              (PU_U3E, '## U3e, twentieth step'),
              (PU_U3E, '## U3e, twenty-first step'),
              (PU_U3E, '## U3e, F1 close'),
              (PU_U3E, '## U3e, F3 family (C)'),
              (PU_FAMA, '## F3 family (A), first milestone'),
              (PU_U3E, '## U3e, F3 family (C) continued'),
              (PU_FAMA, '## F3 family (A), second milestone'),
              (PU_U3E, '## U3e, F3 family (C), past 1152'),
              (PU_FAMB, '## F3 family (B), first milestone'),
              (PU_U3E, '## U3e, F3 family (C), cell 202'),
              (PU_U3E, '## U3e, F3 family (C), the cell 202 probe'),
              (PU_U3E, '## U3e, F3 family (C): what the CSP sends after idle'),
              (PU_U3E, '## U3e, F3 family (C): the goal packet into the PE'),
              (PU_U3E, '## U3e, F3 family (C): the packet drained'),
              (PU_F4, '## F4, thirteenth milestone: %supply_resource, the stop at 2f1 (2026-12-10)'),
              (PU_F4, '## F4, fourteenth milestone: apply at 2f1 (decision 17), to the resource exchange (2026-12-10)'),
              (PU_F4, '## F4, fifteenth milestone: the resource exchange, the child foster parent, the stop at 2d2 (2026-12-10)'),
              (PU_F4, '## F4, fifteenth milestone, second part: owner decision 18, the runs to the boot goal\'s record (2026-12-10)'))  # an item's key in any
PU_OPEN = [
    ('CCF 1b', '203a CCF 1b unify_write: a plain write of MDR2 at MAR2 at 203a-203d (ECR_FILL)'
     ' and 2a16 / 2a17 / 2a24 / 2a26 (F4 timer_ecr): INFERENCE, word-scoped. TR-709 Table 1'
     ' (PDF p. 24) prints unify_write (18) as a write plus an unconditional push of the'
     ' address (PDF p. 16), no compare; 1b as its port variant is rassy\'s name only; the push'
     ' is not modelled (read_TRB_top, CCF 07, not run). Discriminated: 203d writes cell 10'
     ' := 1800, which crr_proceed_short reads at 219e (the old stop 219f; the run now carried to the end); the other 12 CCF 1b'
     ' words not run'),
    ('1da3', '1da3 JMPF 1 goto jr = 1d80 | JR & f, jr := 1da1\'s ALU result at 1da2 (DSTF e,'
     ' WRBF set; MULTIWAY_JR_WORDS, SPECIAL_DST_WRBF_WORDS: INFERENCE, word-scoped,'
     ' discriminated by the product); OR vs + NOT told apart; SYNTHETIC 364d / 3601 / 3664'
     ' (FAMF_MULTIWAY_WORDS, synth_float.py, F3 family (F)); other goto-jr words not run.'
     ' The product: VPIM\'s low + ((high - low) >> 12) x X on R13\'s record'
     ' (pimm.py computes the same since 2026-12-05, DECLARE_PRIO_FORMULA off); 1da5\'s shift amount'
     ' and the zero-digit, swap, negative and overflow arms NOT run'),
    ('CNDF 1', 'CNDF 1 = carry (a >= b), INFERENCE (pu.py CND1_WORDS and the families\''
     ' sets; no held field definition: acquisition targets 1-2), at CND1_WORDS only: 2981, 1e7e, 502c (discriminated)'
     ' and 1d94 (the multiply\'s factor order: NOT discriminated by value, only by the word'
     ' count), and SYNTHETIC the shift count checks 3af0, 3af6, 3af9, 2992, 2989'
     ' (FAMA_CND1_WORDS: F3 family (A), ref/pu/synth_check.py), the short vector\'s bound 5020'
     ' (FAMB_CND1_WORDS: F3 family (B)), the string element\'s bound 50bb / 50ad'
     ' (FAMB2_CND1_WORDS: F3 family (B), second milestone), and SYNTHETIC the multiply'
     ' copy 24d4 / 24d8 / 24d9 (MUL2_CND1_WORDS, the factor order: discriminated by the'
     ' product, the loop\'s 5-digit cap makes the wrong order overflow), and SYNTHETIC the'
     ' extended entries\' carry 29c8 / 29d0 / 29d8 / 29e0 (FAMA4_CND1_WORDS), and SYNTHETIC'
     ' multiply_extended / divide_extended 254d, 257a, 2593, 25a3, 25bc, 25c1 (FAMA5_CND1_WORDS;'
     ' 254d\'s order NOT discriminated by the product), and SYNTHETIC the bignum kinds'
     ' 50d8 / 50db / 50f8 / 50fb (FAMA6_CND1_WORDS) and 511e, 5126, 5168, 5120, 51f0, 51e2,'
     ' 30b9 (FAMA7_CND1_WORDS), and SYNTHETIC the floats\' 20 words (FAMF_CND1_WORDS,'
     ' synth_float.py, F3 family (F)); synth_check 52'
     ' kinds 982 cases, 852 equal, 104 exc-equal (the bodies\' exception arms, compared at'
     ' 1924\'s entry), 26 KNOWN_UNEQUAL (firmware differs from the contract); no kind'
     ' done until re-run at a reached shape; the other CNDF 1 words raise'),
    ('tag_to_value', '2269 \'alu <- (MDR1)/16\' is ALF 2 EM2 1, byte_operation (decided,'
     ' pu.RULES alf2; was \'em2_01: not decoded\'): executed on the F4 carried boot (ipl:boot/0'
     ' 9501572, the run-out\'s foster-parent test by its low 16 bits, pimf'
     ' runout_fp_state_low16_off) and by crr_proceed entered at 2003 past the run-out'
     ' (2027-01-01, not pinned: its PMPF-set run-out is not in pimf). ALF 2 EM2 0 / 10 (rassy'
     ' tag_to_value / value_to_tag): named, not modelled (the sweep\'s ALF 2 stops) but EM2 0 at'
     ' 0f32, 0b6c, 501a (TAG_TO_VALUE_WORDS, INFERENCE from the name, word-scoped; 501a\'s value'
     ' NOT discriminated, only its presence);'
     ' EM2 1-7, 9-f decided (byte_operation), EM2 3\'s half NOT discriminated by a run;'
     ' EM2 8 (prior) = the Am29332 PRIORITIZE, the leading zeros, at 2525 (PRIOR_WORDS,'
     ' SYNTHETIC, the divide; a count below the leading zeros NOT discriminated: 2527 loops)'
     ' and 2559 (FAMA5_PRIOR_WORDS, SYNTHETIC, multiply_extended; again NOT discriminated'
     ' below: 255b loops) and 3634 / 37d7 / 37da / 37de (FAMF_PRIOR_WORDS, SYNTHETIC, the'
     ' floats\' normalise, F3 family (F)); the other prior words raise (image 2 has 23 ALF 2'
     ' EM2 8 words, counted 2026-12-07); SYNTHETIC 18dd stamps the result'
     ' INTo under TGIF 2 (TTV_STAMP_WORDS, F3 family (G), ref/pu/synth_data.py: 11 kinds 114'
     ' cases, 87 equal, 13 FINDING, 4 OPEN: CNDF 5 values-only compare at read_atom /'
     ' wait_constant / diff, get_constant\'s MRB-on cell)'),
    ('END_WORD_R04', 'u3e R04 written by the end word = next + 1 (END_WORD_R04, INFERENCE,'
     ' held two-cell exits; mechanism not printed): decides FAIL 44; deref_reg kept-as-stored'
     ' form (DEREF_REG_STORED, OURS)'),
    ('x_val', 'u3e display_console set-up MDR1 := A[x], MAR1 := its value (x_val, INFERENCE,'
     ' TM-862 A/S stages); dereference first NOT discriminated (A0 held directly);'
     ' less_than tests both tags, NOT discriminated from x alone at u3e (lt_tested_x;'
     ' SYNTHETIC: synth_xy_tested_x, F3 family (A))'),
    ('load_jr', 'u3e S9 = rassy load_jr, JR := 7ff8 | CNDF & 7 (INFERENCE), and DSTF e ='
     ' special registers wcs0-2 / mcr taking the PREVIOUS word\'s ALU result (INFERENCE,'
     ' discriminated by cmp_console vs the CSP\'s register_halt): word-scoped to 0f1f-0f33;'
     ' other S9 words raise, other DSTF e still R0e; WCS word assembly OURS. SYNTHETIC: EM3 f'
     ' = load_jr at 7 words and EM3 c = goto JR + n at 8 (LOAD_JR_WORDS / JR_PLUS_N_WORDS,'
     ' inert in pu.py, filled by synth_float.FAMF_*, F3 family (F), INFERENCE), and DSTF e ='
     ' jr from the previous word\'s ALU at 364b / 3662 (FAMF_SPECIAL_DST_WORDS)'),
    ('VECTOR_LIMIT', 'u3e (10 : 42) = new_vector\'s size limit (VECTOR_LIMIT: meaning'
     ' INFERENCE, VPIM; value 800000 OURS), only >= 400 discriminated; JMPF 1 CNDF a condition'
     ' at 1ef6 / 1ef8 (J1_CNDF_WORDS, INFERENCE, rassy), pass count NOT discriminated.'
     ' 165 matched (ninth step): header {VDESC, body}, n, n (kbnheap.kl1) off f3p,'
     ' body at R1f, paired with pimm.py\'s cell by cell (vector_layout, OURS projection,'
     ' discriminated); the cell past the body at R1f ({02, 400}, nv_top, OURS): reader UNDECIDED.'
     ' SC2F e WRBF clear = W(EM2), SC2F 4-7 = A[op/x/y/z] (rassy names, INFERENCE; merge'
     ' x = y = 3: x vs y NOT discriminated). 167 merge matched (tenth step): input cell'
     ' {MGHOK, R} + 5-cell record {output, {GOAL, n}, {FPREC, R13}, {MOD, m}, {INTo, pc - m}}'
     ' (order as Multi-PSI TR-466 Fig. 2 / PDSS merger_record, lineage; MOD/offset values checked, role INFERENCE'
     ' from excpt_tbl.kl1); since the merger replacement (owner "Replace", 2026-12-01) pimm.py'
     ' writes the same record and cell (merger_cells pairs them, merger_fpp declares word 2;'
     ' merger_layout removed); R16 + 1 (MERGERS_IN_R16, INFERENCE, PDSS number_of_children++).'
     ' ODPF 2 entry JMPF f tests the S-stage tag test (ODPF2_S_COND, INFERENCE).'
     ' Eleventh step: cond MRP (CNDF 7 EM1 1e) = some MRB on in the chain, NOT SRP'
     ' (MRP_SOME_ON, INFERENCE; PDSS deref.c / get_value MRBON, HELD-SOURCE): FAIL 176 was'
     ' the old reading (24b8 stamped an all-white REFo REFx); discriminated at 176 and the'
     ' stream\'s 24 (bind through REFx -> LISTx, BIND_MRB declared, OURS); 2442 (51 etc.) NOT'
     ' discriminated. {REFx} -> {LISTx} on the match side row 1 (S_MATCH_MRB_ON, INFERENCE).'
     ' 339 get_value: the merger\'s unify-time half (0802 -> 09ce -> 3c42) runs to its end'
     ' (twelfth step); since F1\'s close (2026-12-05) both machines run its reuse arm on the'
     ' held MRB (put_list 31d0 {LISTo}; pimm.py the same; merger_mrb removed).'
     ' Twelfth step: 3c46 = rassy \'xr shift_left 10\' (XR << 16, COND the'
     ' sign: HELD-SOURCE form) on XR := DR = istr (3c44\'s special-register read; DR the'
     ' thesis p.129 interface register; DR_WORDS, INFERENCE; istr 0 OURS, SREG_OURS): shift'
     ' amount NOT discriminated (XR 0); 3cff alf_zero = the previous word\'s ALU flags'
     ' (ALF_PREV_WORDS, INFERENCE; ALF vs set_alf UNDECIDED); ADF 3 = (mdr1, mar1)'
     ' (ADF3_WORDS, rassy HELD-SOURCE); 3d8a case_branch on the old TDAR (CASE_OLD_TDAR_WORDS,'
     ' INFERENCE): all word-scoped. The merger\'s arms read by 26 probes at 339'
     ' (u3e_merger.py; pimm.py and the Bluespec core follow them, 15 compared equal, 2 loud on'
     ' both). NOT run: the slit/istr arm 3c49-3c5f (STOP 3c57 shift_left), the parent check'
     ' 3de7 body, illegal_merger_input.'
     ' Thirteenth step: 34a1\'s refo row run (DEREF_RUN, INFERENCE), 3452 select d = W1d'
     ' (word-scoped); read_single / sp_step (OURS: pimm.py marks a list\'s element, PDSS'
     ' read_car does not: pimm.py gap open); x_tdar form (switch_on_non_vector /'
     ' _constant), MRP at 2401 NOT discriminated; STOP 351 2481: MAR2 after an ODPF 2'
     ' entry not given. Past 4d25: ALF 3 EM2 19 = or (rassy 1x -> x, value NOT'
     ' discriminated), MCF 0a/19 set_slit_check (INFERENCE).'
     ' Fourteenth step: x_tdar MAR2 := A[x] (X_TDAR_MAR2, INFERENCE; only "not a REFo"'
     ' discriminated, a REF operand NOT decided); collect_list = push on R1a (ODSF 2 = MDR2,'
     ' INFERENCE); SC2F 2 = rassy dpt_ir, the second cell (HELD-SOURCE name); STOP 390'
     ' integer_to_floating_point (no set-up form). Merger probes: 0e36 held TDAR, 3c57 / 3c5c'
     ' shift_left, alf_sign, 3c5e W18 (all INFERENCE, word-scoped); 3d4d (out_input) not'
     ' examined.'
     ' Fifteenth step: pimm.py write_variable in the firmware\'s layout (an element {REFo/x,'
     ' cell}, HELD-SOURCE 3195-3199; declarations indirect / sp_step_indirect removed);'
     ' set_vector_element\'s in-cell-variable copy rule (OURS) NOT re-examined; 23:FC f_r_r'
     ' set-up MDR1 := A[y], MDR2 := F (INFERENCE, rassy-read 35e8-35ec; only F < 4 and a'
     ' non-float A[y] run: the float arithmetic 3625-36ac, prior, NOT run); JMPF 2 TDAR five'
     ' bits, SC2F 3 dpt_ir_pull into IR (INFERENCE). Sixteenth step: the firmware\'s hash 26e1'
     ' run (hash form OURS; 26f1 shift_left INFERENCE): the same function as PDSS\'s on every'
     ' arm pimm.py had (check_hash.py), so no pin moved; pimm.py takes its long-vector and'
     ' code/module/shoen arms; still loud: EXFLT (26d8), the 26da / 26df tags (26df\'s CNDF a'
     ' on S1 select 0 not decided); a REF operand runs since the eighteenth step (check_hash REF same);'
     ' Seventeenth step: 429-554 match, STOP 557 put_marked_value on a REFo (its own-tag'
     ' row 3278 not run): SC2F 3 dpt_ir_pull with WRBF set at 500b'
     ' (PULL_WRBF_WORDS: rassy sc2f/8 keyed on SC2F alone, HELD-SOURCE name; INFERENCE,'
     ' word-scoped; 15 such words); JMPF 8 CNDF f goto (JMPF8_GOTO_CNDF, timing INFERENCE;'
     ' 501b\'s own CNDF f NOT tested on the path); set_vector_element / new_atom / put_vector_3'
     ' forms OURS with support (set_vector_element\'s (None, None) vs (x, None) NOT'
     ' discriminated: 0d87 loads MDR1 itself); new_atom\'s supply cells (10 : 68) next atom / (10 : 69) count'
     ' (ATOM_SUPPLY: meaning INFERENCE from 1e40-1e47 and supply_atom_number 1e5c-1e66;'
     ' values OURS = pimm.py\'s NEW_ATOM0, so the atoms agree by construction; count only'
     ' > 1 discriminated); supply_atom_number\'s writes not run (may settle pimm_semantics\''
     ' X/Y question); the immediate\'s tag held directly, MRB on: row 1'
     ' (S_MATCH_DIRECT_MRB, INFERENCE; row 0 STOPs at 3309); projections OURS: read_single'
     ' carried into a suspension (CARRY_SUSPEND, the hook MRB off), the merger\'s arm'
     ' in a wake / get_bound_value (DECLARE_WAKE_MERGER; the reuse arm since F1\'s close), read_variable\'s dereference'
     ' and collect (READ_DEREF, carried), R19\'s refill (R19_REFILL; when it runs set by the'
     ' OURS seed). Eighteenth step: 557-1007 match, STOP 1012 wait_value (no set-up form):'
     ' put_marked_value\'s own row 3278 on a REFo (ODPF0_OWN_ROW: MAR1 := A[y]\'s pointer,'
     ' INFERENCE; MDR1 NOT given; x = y at 557 so A[x] vs A[y] writes NOT discriminated); the'
     ' firmware\'s single-reference GC declared as OURS projections (the freed cells: col_free,'
     ' COL_FREE_OPS, COL_FREE_WHOLE_HEAD, declare_sve_old_deref; the value against pimm.py\'s'
     ' marked reference, carried: PMV_DEREF); 0d95 ADF 3, 0dcf / 0dc2 cancel keeps MAR2'
     ' (CANCEL_KEEP_MAR2_WORDS, INFERENCE, the step discriminated), 297a CNDF 8 (J1_CNDF_WORDS),'
     ' 0e0b / 3443 W1d (LONG_EM1_FREE_W_WORDS), 32b8 / 32bc goto (JMPF8_CTS_WORDS), DEREF_RUN'
     ' refx: INFERENCE, word-scoped; b_add on a REFo: the entry, MDR1 dereferenced, COND false'
     ' (ODPF2_OTHER_ENTRY, INFERENCE); set_marked_value (s_odpf7: one start, COND = REFo,'
     ' MAR1 := R10 + x; INFERENCE; the goto vs the 32a0 fall-through NOT discriminated by'
     ' value, only the freeing); otherwise\'s label (suspend\'s form) and OTHERWISE_SUSPENDS;'
     ' wait_vector_N s_tag (OURS); READ_DEREF_KEPT (an MRB-on value keeps the variable).'
     ' Nineteenth step: 1012-1125 match, STOP 1131 at 1d94: wait_value s_tag (OURS; DFF 3 NOT'
     ' discriminated); 34db\'s own CNDF forms the COND 34be returns (J1_CNDF_WORDS, INFERENCE;'
     ' 34be\'s unbound exits 34dc / 34d3 / 34f2 NOT run); 354a TDAR held, alf_same_tag (6-bit'
     ' tags; the MRB bit NOT discriminated): INFERENCE, word-scoped; set_marked_value on INTo'
     ' (goto vs fall-through NOT discriminated there); write_marked_value s_odpf0 x (own row'
     ' NOT run); OURS projections GV_ATOM_MRB, DEREF_PAIRS, CARRY_SUSPEND_DEREF'),
    ('R15 (crr) := crr - 1', 'u3e R15 (crr) after enqueue_goal_external: crr - 1 ADOPTED'
     ' (S stage MDR2 := R(10 | EMO1), INFERENCE; thesis p.128 WR set-up), value NOT'
     ' discriminated (quota near 2^24); the same for enqueue_goal_with_priority (F3 (C), label_mdr1:'
     ' the label in MDR1 discriminated, R15 in MDR2 only known vs STALE); its goal stack entry'
     ' cell order (0 goal, 1 lower, 2 higher) HELD, pstr bit 16 = the high-priority event INFERENCE'
     ' (VPIM); its other arms (same / lower / non-empty entry, existing higher entry) NOT run.'
     ' The slit switch (F3 (C) continued): Cell 201 = a proceed (CELL_201, INFERENCE,'
     ' OURS placement; the requeue sets R04 := 201); shift_left at 4cc5 / 4cc6 / 4c18 and proceed\'s'
     ' event-arm words (INFERENCE, word-scoped): only bit 16\'s amount discriminated, 21c0 / 21b3'
     ' NOT; END_PENDING_FRAMES {4cc2} (INFERENCE); 4cc7 (bit 18), 4ccd (bit 21) and the lowest'
     ' entry\'s empty arm NOT run; prio past its rejoin diverges from pimm.py (7 wait_atom).'
     ' Past 1152: switch_on_non_vector\'s S stage dereferences a REF (X_TDAR_DEREF, INFERENCE,'
     ' word-scoped; 2401\'s REF row goes to the micro-trap entry 6c07, so 6c81 CCF 0e is a trap,'
     ' not decoded); MAR1 last pointer vs A[x] NOT discriminated; a bound REF, a chain of two NOT'
     ' run; switch_on_constant left without it (open); pimm.py\'s 1154-1156 ran earlier in the'
     ' firmware\'s order (RAN_EARLIER, OURS compare); STOP 1157 the boot goal\'s code at cell 202'
     ' (no held source). Cell 202 (F3 (C)): no held loader of the low KL1-B block 200-20c'
     ' (negative list, u3e.md); the firmware forms 200-20c itself (DCODE_SITES, 41 sites pinned;'
     ' micro start pc := 20c, START\'s cell); BOOTREC = the idle goal, 202 its D-code (INFERENCE,'
     ' VPIM TM-1044 s5/s6), PIM/m form NOT held; STOP 1157 reworded "idle reached (INFERENCE)".'
     ' PROBE 202 (owner decision): 202 laid as HALT (INFERENCE), 1 probe step (27 words, NOT'
     ' matched), console halt request 80 -> the CSP stops the PE; halt\'s MDR1 OURS, 0ef5 amount NOT'
     ' discriminated, interrupt / PMPF / trace arms NOT run. After idle (psi/csp_after_start.py,'
     ' held CSP run on kl0): start(pimos, 20c) throws no goal, the CSP sends nothing while the PE'
     ' idles; only start(pimos, 200) throws the goal packet and a read packet, then starts the PE at'
     ' KL1-B 200 (cell 200 NOT held). Second step (the goal packet into the PE): the 200 arm runs'
     ' to the CSP\'s wait (stream_set get/2) once alive/1 is stood in; the held send_to_PE/2'
     ' (pseudo_scsi_handler -> pseudo_memory write_packet/3) writes the packets one byte a word into'
     ' PE 0\'s buffer at [a1] = 30000004 (alias physical = PE 0 memory: INFERENCE); the receive'
     ' routine 46eb (reads rpkbl, rpkbb, (10 : 1a) rpkbwp, [a1] pmp_ncab: names HELD) is called from'
     ' proceed\'s event arm under pstr bit 19 (INFERENCE); probes from 1157 stop at 46f0 ((10 : 1a)'
     ' never written: START\'s 20a9-20c0 not run in u3e) and, with it run first (OURS order), at'
     ' 46f1 CNDF 1, before the packet; stadr\'s reader is execute_first_predicate 2032 (decode'
     ' 379). The packet drained (probes): peno (10 : 0) = 0 laid as the held initialize writes it;'
     ' 46f1 CNDF 1 = carry, tested by 46fa\'s JMPF e (rp >= wp: arm 46fb, else the wrapping arm'
     ' 4707; discriminated only by an OURS wrap state), 46fb / 4707 form their own CNDF 1 (else'
     ' the copy is unreachable), 46f5 / 035f shift amount NOT discriminated, 46fe ADF 3, 4704'
     ' a - b - 1 (PACKET_* in u3e_packet.py, word-scoped, INFERENCE): 87 bytes copied into the'
     ' ring at rpkbb, bit 19 cleared, bit 20 set; pstr bit 19 set by the network poll 0366'
     ' (run) and 21a1 (crr run-out, ECR cell 10 bit 0; not run). The event arm past 4828:'
     ' 4828 select 0 with WRBF set = DR (rassy sc1f/7 \'dr\' with WRBF 0 and 1, HELD-SOURCE;'
     ' istr bit 15 turns 482b to 7b36), stop 4833 (10 : 9) never written (no held writer);'
     ' event_arm_c9 lays it INT 0 (OURS): the packet reader 42d0, the type dispatch 4848'
     ' (goto 4800 | jr, as 1da3), the words assembled (MCF 30 \'++ sr\'), the black import'
     ' table entry made (START\'s own 2056-2061 clears now in u3e\'s boot, pins unchanged),'
     ' 4258 (JMPF 8 cond tag0) = rassy\'s \'goto if cond\' on 4257\'s sw00 (word-scoped, F3 (C)'
     ' leftovers), on to stop 11f9 (11f8 CNDF 7 EM1 03 = alf_overflow in the separate check c9_ovf: INFERENCE, word-scoped, value NOT discriminated, STOP 4697; not in the pkt group). wpkbb / wpkbl: no held value (OURS'
     ' a0020000 / a0027fff, value NOT discriminated); START 20a8-20c0 in u3e\'s boot writes'
     ' (10 : 68) := INT 0 over the OURS atom supply. Owner 2026-12-07 "Follow firmware": u3e runs'
     ' START 209f-20c0 whole (START_FULL_PROGS), 472 of 1157, stop 475 new_atom 4e8a (1e54 ->'
     ' 4e4f -> 4e84 reads [3200 + k], never written); the probes keep the old boot (OURS order),'
     ' and u3e_ipl.py runs that old boot second, pinned 1148/1157. The atom supply (u3e_atom.py,'
     ' 2026-12-07): in the held ipl:boot0 the first new_atom runs before top:go1/4\'s'
     ' supply_atom_number (INFERENCE: pimm.py\'s LIFO order, boot0 enqueues top:go below load/4);'
     ' supply_atom_number run on the held words: (512, 15872) empty arm, (10 : 68) := {ATOM, X},'
     ' (10 : 69) := Y (X first number, Y count), the waiters at (10 : 67) woken, Done := 0 at'
     ' once; a second call holds its block at (10 : 6a/6b), Done a fresh variable hooked at'
     ' (10 : 67) on a {COD, 210} goal. 3200 is NOT a cluster counter: 4e85 reads S2 select 0 ='
     ' rassy \'ir\' (HELD-SOURCE name), so k = the opcode (d2: cell 32d2), and 1980 indexes it'
     ' by an instruction word\'s opcode (a per-opcode table, INFERENCE); the CSP reads'
     ' 32c0-33ff as its builtin table blttbl, 3000 + decode index, 2d2 = newatm (HELD-SOURCE,'
     ' u3e_blttbl.py); sysinit\'s loader writes 3000-320c only (KL0 data); no held writer of'
     ' 32d2 found. Blocked past 475: the table, and the firmware saves new_atom\'s goal'
     ' where pimm.py hands out an atom at once (owner decision)'),
    ('S_DIRECT_MRB_ROW', 'u3e another tag held directly, MRB on: row 5 (S_DIRECT_MRB_ROW,'
     ' INFERENCE), NOT discriminated from row 4; TDPF 1\'s TDAR column 6 discriminated (wait_value 1012);'
     ' put_marked_value\'s other row entry | 4, TDAR column 5 (ODPF0_OTHER_ROW, INFERENCE,'
     ' discriminated), its REFo row 3278 run since the eighteenth step (ODPF0_OWN_ROW), REFx NOT run.'
     ' set_marked_value on a REFx (1135): ODPF7_TAGS_RUN + 07, COND false, 32b9 -> the REFx row'
     ' 32a1 (read, not freed), 3298-3299, ATOMx row 32a5 (MRB off, discriminated), 32b4; the value'
     ' vs pimm.py\'s {REFx, cell} declared (SMV_REFX_ROW, OURS projection); the 32ba walk vs 32a1'
     ' told apart only by the walk projection\'s REFo premise; a second hop, rows 8-f, 32b2 NOT run'),
    ('0da3', 'F4 (ref/pu/readme/f4.md; INFERENCE, word-scoped, f4_count.F4_*): new_string past 7'
     ' cells 1f07 shift_left, 1f08 prior, 1f09 jr, 1f0a goto jr (only the 17-32-cell class'
     ' discriminated); string_operation 5403 CND1, 5407/5408 JMPF 8, 12 shift words, 5431 SC2F 0 ='
     ' rassy \'ir\' (IR_S2_WORDS, WRBF set: IR_S2_WRBF_WORDS), 5432 pull, 5439 A[rfar & 255] (RFAR_LOW_WORDS), 544a jr := Op,'
     ' 544d sub_with_one, 555f goto jr; enqueue_goal_to_processor 4c6a shift_left, 4c70 EM2 shared'
     ' (ALU_CONST_EM2_SHARED_WORDS), ODSF 3 head not loaded (ENQ_HEAD_STALE, OURS, NOT'
     ' discriminated); 24a1 cancel keeps MDR2; 0da3 ADF 3 (ipl:boot/0\'s two-reference chain);'
     ' 4d1a-4d3e run, not decoded; fourth milestone (INFERENCE, word-scoped, setup.py):'
     ' collect_list on an MRB-on immediate (LISTx held directly) enters the other row 30ac, a lone'
     ' end (COLLECT_OTHER_ROW = 4; f4_arms clist_listx, injection collect_other_row_entry);'
     ' read_eagerly\'s form (FORMS[\'read_eagerly\'], OURS: 1ce2 MAR1 := R18, COND := SUSPF, 1ce3'
     ' a conditional end; only the SUSPF-clear arm run, injection read_eagerly_form_off);'
     ' switch_on_constant\'s x_tdar form dereferences (X_TDAR_DEREF, injection soc_no_deref);'
     ' fifth milestone (inert outside F4, switched on by f4_count.apply_f4): the s_tag forms\''
     ' MAR2 := the operand as held (S_TAG_MAR2: the single-reference frees 2445 / 38e0 / 38ec /'
     ' 3940 / 3001 name the freed cell; discriminated for the switches, wait, collect_value; NOT'
     ' for the ODPF 4 kinds, get_value, get_nil, wait_value / _nil / _vector_N; A[x] vs the last'
     ' pointer NOT), 248b cancel keeps MDR2 (as 24a1: switch_on_constant\'s REFo free),'
     ' set_marked_value\'s ODPF 7 start on 22 more tags (ODPF7_TAGS_F5); f4_arms setup:s_tag_mar2_off,'
     ' soc_cancel_mdr2_off, smv_tags5_off; sixth milestone (pimf only, no ref/pu change): the'
     ' two-noting suspend 1c65 -> 1d20 (the MHOOK ring of 4-cell blocks off (10 : 4)), one noting on'
     ' an MHOOKed variable (1c88-1c8d), the wake through MHOOK (0aa9-0b1f), read_eagerly\'s walk,'
     ' the module walk\'s R03 (count - 2 - k, 0 at the last), set_marked_variable; seventh milestone'
     ' (INFERENCE, word-scoped, f4_count F4_STROP, inert outside F4): the slit event at enqueue_goal'
     ' 4c08 and execute_external 4ce4 / 4ce5 (shift_left, 4cc5 / 4cc6\'s form), 4cdf\'s frame 4ce0'
     ' dropped at the end (END_PENDING_FRAMES); put_vector\'s set-up form (\'c16\', None) and its size'
     ' class 320c shift_left, 320d prior, 320e jr, 3210 goto 31c0 | jr (1f07-1f0a\'s twins), 320d S2'
     ' select d = EM3 (S2_IMM_WRBF, rassy HELD-SOURCE); 34a1\'s imm row (pu.DEREF_IMM_WORDS, VECTo);'
     ' the middle unlink 0ab8 S2 select d = EM3 (YR 3: [newer + 1] := the older chain; only a nil'
     ' older chain run, copy vs constant NOT discriminated); the Bluespec PU mirrors 3439 (family G'
     ' DEREF_SETUP_WORDS, wDerefSetup), 34a1\'s imm row (wDerefImm) and 6051 (wMrbOp) since the'
     ' fifteenth milestone: u4_lockstep BSV_UNMIRRORED (zero_nop) cuts f4_count, f4_boot and the'
     ' segments at 65fe (boot0 377); OPEN: raise (4ef2 reads an exception table never written),'
     ' put_vector over 32 (the (10 : c) refill 3364), child shoens (3de7); thirteenth milestone: 1020 CNDF 7 EM1 08 = rassy alf_less_zero (not EM1 20:'
     ' a misreading of EM 2033) on 101e\'s latch, read as sign XOR overflow (ALF_LESS_ZERO_WORDS,'
     ' INFERENCE, word-scoped, off_sr_lz): only "false" run; sign alone / N xor V / less-or-zero NOT'
     ' discriminated (sr_lz_sign not caught); the taken arm 1021 -> 102d NOT run. Both counted runs'
     ' stopped at the apply goal\'s code cell 2f1; fourteenth milestone (decision 17): 2f1 an OURS'
     ' apply, its OURS proceed at 212 (214 since decision 21; state.A_STAGE_NEXT); apply 1aa6-1ad4 with six ap_* readings'
     ' (INFERENCE, word-scoped; ap_slit_shift NOT discriminated: pstr 0); 32d2 select d WRBF clear'
     ' EM1 < 10 = R(10 | EM1) (SEL_D_LOW_R_WORDS, INFERENCE); fifteenth milestone: pimf runs the'
     ' seven packets (1681 held words: several per event, rp := {02, end - 1}, the short supply'
     ' 1392-1397, the distribution to a waiting child 1060-106c), allow_shoen_resource_report, the'
     ' switch to a running child foster parent and a goal cell 14 through a VECT3o (pimf only, no'
     ' ref/pu reading); S + 1 bit 200 = the report-disallowed flag (INFERENCE); both runs stop at'
     ' new_atom\'s deferred goal\'s code cell 2d2, unlaid (row 3d2); then owner decision 18: 2d2 an'
     ' OURS new_atom, 213 its OURS proceed (state.A_STAGE_NEXT), the scout\'s na_* readings 3364 /'
     ' 2225 / 1c22-1c24 (INFERENCE, word-scoped; the shifts NOT discriminated), the shoen-pool'
     ' refill (four 32-cell blocks), the packet arm\'s budget exit ((10 : 9) + 1 & f zero: the'
     ' event left pending, so the OURS (10 : 9) seed is on the route), a suspend into the arm;'
     ' boot0 1947 -> 2027, boot/0 1973 -> 2216, both stop at the boot goal\'s record\'s code cell'
     ' 202, never written (u3_goals PROBE 202: an owner question); raise (2f2) not on this route;'
     ' sixteenth milestone (decisions 19-22): 202 an OURS execute-self idle goal (boot0 stops'
     ' idle at 2027, pinned there), an OURS wake on boot/0 (pstr bit 19, slit_check, the FEP\'s TUR'
     ' reply: two type-1d packets, decision 13 bytes), 21d an OURS uni_v body, 212 jump 22f to an'
     ' OURS list unifier (not run; --unifier-cells), apply continuation 212 -> 214, 32d2 bits'
     ' 15..0 body_builtin 1000 (INFERENCE), 11f8 in the pkt group; boot/0 2216 -> 2986;'
     ' seventeenth milestone (decisions 23, 24): the 2986 stop was a set-up gap, not a misread'
     ' header: put_reused_structure\'s ODPF 3 ODSF 1 start on a VECTo held directly loads MAR1 :='
     ' the vector (S_MAR1_ODPF3_ENTRIES, INFERENCE, entry-scoped), so 31e8-31f3 reuse it in place'
     ' (R02 := the descriptor); the twins 31b1-31b5 and the allocating arm 31f4-31f7 are not on the'
     ' route (31f5-31f7\'s MAR2 / MAR1 pairing read, UNDECIDED, not run); collect_vector\'s'
     ' size-class twins 30c1-30c4 (cv_*, INFERENCE; 30c3 jr NOT discriminated), 354d dropped'
     ' at the end (wv_str_frame); boot/0 2986 -> 3827, stop new_string on an unbound Length: the'
     ' body builtin suspends, held STOP 4d82 (the ALU constant, EM2 1 or EM1 4: not discriminated'
     ' by the path), past it the unwritten builtin entry 32d4 and D-code cell 3d4 (an owner'
     ' question); eighteenth milestone (decision 25, a suspended body built-in): 32xx := the'
     ' rule table\'s entry (DERIVED, V 1000), 3xx := {COD, 2xx}, 2xx := an OURS instruction,'
     ' get_value per output (pimm_stubs\' form, reported) and proceed, for new_string (2d4 ->'
     ' 215), string_operation (2b0 -> 240) and b_string (2cb -> 245); 4d82 constant EM2 1 (NOT'
     ' discriminated), the built-ins\' frames 1e8b / 3adc / 5410 / 5418 dropped at 4dbc, 572e /'
     ' 0e02 / 0e10 select d = W1d (INFERENCE, word-scoped), 4e8a skips the parent record for a'
     ' D-code; boot/0 3827 -> 4411, stop a second scsi_command to the FEP (WRITE(6), CDB 0a 00'
     ' 00 00 48 00, not modelled); nineteenth milestone (decisions 26-29): 2d2 continues to 24b'
     ' get_value 1, 0 and 24c proceed (213 no longer laid; boot0 2027 -> 2030), pimf\'s FEP'
     ' command general (scsi.fep_command / fep_send: the CDB, Data and Length from the held'
     ' record; 6669 / 6622 J1 conditions, INFERENCE), the WRITE\'s reply laid OURS at the next'
     ' idle (decision 13), the waiting READ sent from COMMAND COMPLETE, f_CopyStringMRB in'
     ' string_operation (segments 1282 / 2000 to scsi_command\'s 610b); boot/0 4411 -> 4722, stop'
     ' idle with the READ connected (its data-in reply not laid); OPEN: the interrupt condition'
     ' and the poll 0353-0366 (decision 24: not read); twentieth milestone (decision 30): the'
     ' READ\'s reply from ref/pimm/fep.py (read_open\'s 16 bytes) as a data_in packet [offset,'
     ' length, one word a cell] (OURS, no held sender), pimf\'s data_in arm 6410-6596 and the'
     ' Direction 2 completion\'s copy 639e-63dc; jr / multiway pairs 6428 / 6429, 6445 / 6446,'
     ' 6524 / 6526, 63a7 / 63aa, 63d8 / 63d9 (INFERENCE, word-scoped; two bits used, the width'
     ' beyond NOT discriminated; 6445 and 6524 jr 1-3 SYNTHETIC, --data-in-offsets), 63d6 S2'
     ' select d WRBF = EM3 (rassy sc2f arm d, NOT discriminated on the route); FINDING on the'
     ' nineteenth: 62c4\'s own CNDF 5 (tail = head) for 62c5\'s goto 62c9: (10 : 57) emptied,'
     ' not [rec + 1]; new_vector suspended under decision 25 (2d3 -> 24d), put_marked_variable;'
     ' boot/0 4722 -> 5131, stop b_add on a REFx to an unbound variable; F4 twenty-first'
     ' (owner decision 31): an ODPF 2 entry on an unbound end takes TGT column 5\'s row,'
     ' entry | 4 -> 0d87 -> 4d80 (decision 25\'s suspension; INFERENCE, the triples run);'
     ' 610b JMPF 8 / CNDF 1 and 1c39 / 1c3e jr multiway word-scoped; boot/0 5131 -> 66757, stop'
     ' put_marked_value on a REFx to a hooked variable (held words stop in setup: the ODPF 0'
     ' immediate\'s row on tag 07, not run); F4 twenty-second (decision 32): the ODPF 0'
     ' immediate\'s REFx twin starts at entry | 4, TDAR from TGT column 5, MAR1 := the pointer'
     ' (INFERENCE, the triples run; rival row 0 caught only by f4_arms pmv_refx_into); wakes onto'
     ' another priority entry, sized lists 8 / 10-13, wait_value\'s string arms; boot/0 66757 ->'
     ' 247030, stop set_string_element unbound on operand 3 (held words stop at 0de2, the'
     ' operand exit\'s multiway on jr); later milestones: f4.md and f4_count.F4_STROP / F4_SETUP. F4 thirty-third:'
     ' boot/0 reaches PIMOS\'s `Shell>> ` (idle at 200226415, the FEP model holding the GETL)'),
]

# Hand-kept: where MENDELS goes next, read from psi/readme/mendels_drives.md
# "The create step's drives" and after.  (key that must appear in that
# section, the line.)
MENDELS_SECTION = ((os.path.join(PIM, 'psi', 'readme', 'mendels_drives.md'),
                    "**The create step's drives"),
                   (os.path.join(PIM, 'psi', 'readme', 'mendels_execute_plan.md'),
                    '## The port net'),
                   (os.path.join(PIM, 'psi', 'readme', 'mendels_drives.md'), '## The TSL formula, proved and run'))
MENDELS_NEXT = [
    ('robot.json', 'the printed Robot set (TR-792 p.24 Fig. 8, owner decision 2026-12-29: adopt): net drawn flat'
     ' (INFERENCE; subprocess nets not printed), the printed domain, formulas and EXTERN rows typed; the held'
     ' tableau gives NO automaton for the printed formulas (FINDING, WAR: TSL graph data not exist; robot.json,'
     ' 384 exchanges); with TR-500\'s printed alternation form a 5-state automaton, graph and mdl (robot_next.json,'
     ' 391); psi/test_mendels_robot.py; psi/readme/mendels_drives.md "The Robot set"; owner questions in'
     ' docs/deep_sweep_followup_2026-12-29.md'),
    ('constrain.json', 'manual.j §4 driven to its end (2026-12-27): RUNS-NO-ORACLE; the TSL panes match the one'
     ' printed screen that shows them (FGCS\'92 demo 18).  In one run on the execute route: t1 edited in the'
     ' method editor (§4 (1) 詳細), `□(t1⇒○(¬t1∪t2))` proved by the tableau on PIMOS, the arbiter made part of'
     ' example1 ($e1, $e2, $t2_1, $t2_2), registered, compiled, fired: each t1 is followed by $t2_2'
     ' (constrain.json, test_mendels_drive CONSTRAIN; mendels_formula_mdl.png).  Also special_reduce\'s number'
     ' (LEVEL) and the data phase\'s `list` (list.json, LIST: the net ends by itself).  Open, owner: the unheld'
     ' font_13 is 13 dots wide on the printed screen, our stand-in 11; closed PIMOS windows stay on the PSI;'
     ' psi/readme/mendels_drives.md "The TSL formula, proved and run"'),
    ('pnet', 'a net that ends (manual.j:269-294 §4 (4)-(6), 2026-12-04): an OURS net, the external input'
     ' port in! linked to the method m1, registered as pnet; the data phase leaves in! as window (the default of set_stdio/1); execute;'
     ' `take "fmnet"` opens the port window \'in(pnet,0)\' (:292), `a.` fires m1 once, `eos.` ends the'
     ' stream (m1 terminates, $blink-end), `exit` closes the shell (70, 60; the end pinned by these packets);'
     ' every PIMOS goal then waits, at 18,037,463 instructions (port.json, 308 exchanges, budget 100,000,000 not reached; test_mendels_drive PORT, 33 actions;'
     ' mendels_port_end.png).  Open: closed PIMOS windows stay on the PSI (the held pimfep erases nothing on close; owner question, rec. keep: mendels_drives.md "MENDELS\'s last two items").  tsl [6]-[7] done since (tsl.json below);'
     ' psi/readme/mendels_execute_plan.md "The port net"'),
    ('execute([example1])', 'execute and simulation (manual.j:279-294 §4 (5)-(6), plan E0-E4 done'
     ' 2026-12-03): on the execute route (mendels.row_for: the OURS relink adapter in mdl_comp.kl1 relink/4,'
     ' the owner\'s decision; the held shell.com2 as KL1>shell.com; the OURS take file fmnet.com; PIMOS\'s'
     ' windows on the PSI) execute([example1]) opens " Shell for pimos" (mendels_sim_shell.png) and'
     ' execute_exit(...,normal) gives "*: please return"; `take "fmnet"` typed there runs fmnet:go: "*:'
     ' firing methods", t2 and t1 fire in turn, each blinking (mendels_sim_fire_t2.png, _t1.png), 36 by'
     ' PIMOS\'s budget of 20,000,000 (execute.json, 324 exchanges; test_mendels_drive SIM, 26 actions).'
     '  example1 has no port, so it never ends and `exit` is not typed (the port net does: pnet above);'
     ' psi/readme/mendels_execute_plan.md "E2 finished, E3, E4"'),
    ('tsl.json', 'TSL edges (manual.j:265-266 §4 (3) [6]-[7], 2026-12-04, the owner\'s decision: an OURS'
     ' TSL input with a visible g(..) edge): the one domain line `domain([\'t1(example1,1)\'])` typed at'
     ' `tsl>` (OURS; no formula, no .tsl file), doit, `ok.`.  The held rule: graph_omg_pe.k'
     ' generate_new_node_net/6-2/7 (:209-227) makes a fired method\'s edge visible iff it is in'
     ' atomic_propositions (the domain); so t1\'s edges are l([t1],[],..) and main_reduce writes'
     ' e(1,1,\'t1(example1,1)\').  The display menu (graph, mdl, exit) appears (mendels_tsl_menu.png), graph'
     ' draws the automaton, one state and t1 (mendels_tsl_graph.png), exit restores the net and leaves the'
     ' tsl phase: MENDELS waits for a Top Menu pick (mendels_tsl_exit.png).  tsl.json 253 exchanges (the first'
     ' 215 doc.json\'s), PIMOS 10,304,511 instructions; test_mendels_drive EDGES, 31 actions.  New: simpos set'
     ' stand-in, a bracketed comma one vector element (esplex.Paren), get_atom_string/3 fails on an integer.'
     '  doc.json keeps domain([2]) (no edge, `WAR: TSL graph data not exist`).  [7]\'s mdl and [8] save done'
     ' since (tsl_save.json below); a formula since (constrain.json above); psi/readme/mendels_drives.md "The TSL edges"'),
    ('tsl_save.json', 'TSL [7] mdl and [8] save (manual.j:266-267, 2026-12-09): after graph, mdl writes the'
     ' automaton as the MDL object \'$current\' (state $e1; TEMP>$current.mdl) and expands it'
     ' (mendels_tsl_mdl.png); exit; the Top Menu\'s tsl twice (the first click only selects the window, the OURS'
     ' coordinator rule, PRINTED for SIMPOS 1.0 by TM-112 p10, later releases unsettled: mendels_drives.md'
     ' "The selecting click: the manuals searched"); the TSL title\'s save, `file name>` pnet.tsl (OURS): USER>pnet.tsl holds the domain'
     ' line, `*: save end` (mendels_tsl_save.png).  tsl_save.json 258 exchanges (tsl.json\'s 253, then 5 empty),'
     ' PIMOS not asked again; test_mendels_drive SAVE, 36 actions.  PROMPT.pkl rebuilt 2026-12-09 and the four'
     ' tapes re-recorded, byte-identical; psi/readme/mendels_drives.md "TSL [7] mdl and [8] save"'),
    ('polls', 'drive gaps, ranked (100 seeds of 8): no loud stop; all wait for input or poll for a place'
     ' (piping 49, bind 13, system_io 12, e_i_w_controler 8, phase_window 5, ...; since the doit step an'
     ' empty name at a create prompt abandons the create, bind_win.esp:270 `\\== ""`; gett/2-failed'
     ' annotations 4, each group\'s shortest drive at mendel##buffer\'s pool-less buffer); of 30: 0 loud'
     ' (seed 40 writes tree.key/tree.obj as the held files, then polls; blt 5c backwards, get_variable/5,'
     ' putt/4 the census-30 seed 40 step; 7 before the census-30 gaps step)'),
    ('mendels_net.script', 'drives: python3 -I psi/mendels_drive.py net | random SEED | census 1 40 8'
     ' --shrink (OURS input); the owner\'s live view: simpos_live.py live --program mendels --pre'
     ' psi/live_sessions/mendels_net.script (or mendels_create.script) --pimos COPY.pkl'),
]


def _path(*parts):
    for p in parts:
        p = os.path.join(PIM, p)
        if p not in sys.path:
            sys.path.insert(0, p)


def pu_lines():
    _path('asm', 'ref/pimm', 'ref/pu')
    import check_pu
    import u2_append
    import u3_goals as U

    def stop(p):
        return 'stop %d %s' % p['stop'] if p.get('stop') else 'no stop'
    a16 = U.APPEND16_PINNED
    out = ['# ref/pu STATE (generated: python3 tools/state.py --write; do not edit)', '',
           'Pins: ref/pu/u3_goals.py, u3e_ipl.py, u2_append.py, check_pu.py. Story: ref/pu/readme/rassy.md'
           ' "The rassy-decoding step", then ref/pu/readme/u3e.md.', '',
           '## Runs (pinned)',
           '- append2 (U3): %d of %d matched, %d picks, %s' % (
               U.PINNED['matched'], U.PINNED['steps'], U.PICKS_PINNED,
               'no stop' if U.PINNED['stop'] is None else 'stop %s' % U.PINNED['stop']),
           '- APPEND16: %d/%d (%s .. %s, pick %d reads only firmware-written state)' % (
               a16['matched'], a16['instructions'], a16['first'], a16['last'], a16['pick']),
           '- u2_append standalone: %d/%d, %d words, stop at instruction %d (seeds the scheduler)'
           % (u2_append.PINNED['matched'], u2_append.PINNED['steps'], u2_append.PINNED['words'],
              u2_append.PINNED['stop'])]
    for name, p in (('suspend', U.SUSP_PINNED), ('stream', U.STREAM_PINNED)):
        out.append('- %s: %d of %d matched (%d skipped), %d picks, %d suspends, %d wakes, %s' % (
            name, p['matched'], p['steps'], p['skipped'], p['picks'], p['suspends'], p['wakes'],
            'no stop' if p['stop'] is None else 'stop %s' % (p['stop'],)))
    for name in ('slice', 'crr_proceed', 'slice_short', 'crr_proceed_short', 'twovar', 'prio'):
        p = U.STOP_PINS[name]()
        out.append('- %s: %d/%d, %d words, %s' % (name, p['matched'], p['steps'], p['words'],
                                                 stop(p)))
    out.append('- ECR probe (crr_proceed + 2038): %s' % (U.ECR_PINNED or 'no stop (2038 runs to its return, ECR_FILL)'))
    import u3e_ipl as E
    e = E.IPL_PINNED
    out.append('- U3e ipl (ref/pu/u3e_ipl.py, ipl_loader:load/4): %d/%d, %d words, %s'
               % (e['matched'], e['steps'], e['words'],
                  'stop %s' % e['stop'] if e['stop'] else 'FAIL %d %s (pinned, IPL_FAIL: %s)'
                  % (E.IPL_FAIL[0], E.IPL_FAIL[2], E.IPL_FAIL[3][0].split(':')[0])))
    import u3e_merger as MG
    out[-1] += ('; merger probes at 339 (u3e_merger.py): %d pinned, %d stop'
                % (len(MG.PINNED), sum(1 for v in MG.PINNED.values() if v[1])))
    import check_hash as H
    out[-1] += ('; hash (check_hash.py): pimm.py = firmware 26e1 on %d tags/shapes, %d strings,'
                ' %d tags loud' % (H.PINNED['same'], H.PINNED['random'], H.PINNED['loud']))
    import u3e_packet as PK
    out[-1] += ('; packet probes after idle (u3e_packet.py, receive routine %04x, the held CSP\'s'
                ' goal packet and peno laid): %s' % (PK.ENTRY, '; '.join(
                    '%s %d words, %s' % (n, v[0], 'stop %s' % (v[1].split(':')[0] + ' '
                                                             + v[1].split(': ')[1])
                                         if v[1] else 'no stop')
                    for n, v in sorted(PK.PINNED.items()))))
    import u3e_atom as AT
    out[-1] += ('; atom supply (u3e_atom.py): held boot0 on pimm.py, first new_atom at %d, no'
                ' supply_atom_number before it; supply_atom_number on the held words from 475: %s'
                % (AT.ORDER_PINNED, '; '.join('%s %d words' % (n, v[0])
                                              for n, v in sorted(AT.SUPPLY_PINNED.items()))))
    import u3e_blttbl as BT
    out[-1] += ('; builtin table (u3e_blttbl.py): the CSP reads 32c0-33ff (3000 + decode index,'
                ' 2d2 = newatm); sysinit\'s 3000 block ends at %x; no held writer of 32d2'
                % (0x3000 + [n for d, _s, _f, n in BT.BLOCKS_PINNED if d == 0x3000][0] - 1))
    import f4_count as F4
    fp = F4.F4_PINNED
    out[-1] += ('; F4 counted run (f4_count.py, held ipl:boot0/0 from u3e\'s boot, carried, pimf at'
                ' every boundary): %d matched, %d words, %d kinds, stop %d %s %s (%s)'
                % (fp['matched'], fp['words'], fp['kinds'], fp['stop'][1], fp['stop'][2],
                   fp['stop'][3], fp['stop'][0]))
    import f4_segments as FS
    import f4_arms as FA
    sp = FS.SWEEP_PINNED
    out[-1] += ('; F4 segments (f4_segments.py, MODEL-STARTED from pimm.py\'s census route, decision 1):'
                ' every goal code\'s first start, %d segments, %d GAP / %d DIFF / %d START-LIMIT,'
                ' %d GAP/DIFF rows, top %s (%d) (ref/pu/f4_segments_distinct.tsv); 201 spread starts'
                ' to "Shell>>", %d segments, %d GAP / %d DIFF / %d START-LIMIT (f4_segments.tsv)'
                % (sp['distinct'], sp['d_GAP'], sp['d_DIFF'], sp['d_START-LIMIT'], sp['d_rows'],
                   sp['d_top'][0], sp['d_top'][1], sp['segments'], sp['GAP'], sp['DIFF'],
                   sp['START-LIMIT']))
    import pu_coverage as C
    import u4_lockstep as L
    c, lp, bc = C.COVERAGE_PINNED, L.PINNED, L.BSV_COVERAGE_PINNED
    runs = dict((k, v) for k, v in lp.items() if k not in ('sweep', 'sweep_on'))
    out += ['', '## U4a: the Bluespec PU (bsv/PimKl1Pu.bsv; bsv/run_pu_lockstep.sh, pins in'
            ' ref/pu/u4_lockstep.py)',
            '- lockstep: %d runs, %d held words matched word for word, stops %s matched'
            % (len(runs), sum(v[0] for v in runs.values()),
               ', '.join(sorted(v[2] for v in runs.values() if v[2]))),
            '- sweep of the whole WCS (each non-zero word once): %d records and %d stops'
            ' identical; with the harness-filled reading groups on (F5, sweep_on): %d and %d'
            % (lp['sweep'][:2] + lp['sweep_on'][:2]),
            '- coverage, ref/pu pinned runs (ref/pu/pu_coverage.py): image 2 %d of %d non-zero'
            ' words (%.1f%%), syspsi %d of %d; Bluespec PU in lockstep: image 2 %d, syspsi %d'
            % (c['img2_run'], c['img2_nz'], 100.0 * c['img2_run'] / c['img2_nz'],
               c['psi_run'], c['psi_nz'], bc['img2_run'], bc['psi_run'])]
    import f5_machine as FM
    sg, cs = FM.SEGMENTS_SEEN, FM.COUNTED_SEEN
    out += ['- F5, the machine around it, no tape (bsv/run_pu_machine.sh, ref/pu/readme/f5_machine.md; manual runs %s):'
            ' ipl:boot/0 from instruction 0, %d instructions and %d microinstructions equal to ref/pu at %d checkpoints'
            ' and at the stop (%s); %d segments ran %d of the boot\'s %d held words; run_tests.sh runs the first %d'
            ' instructions and the last stretch'
            % (cs['date'], cs['matched'], cs['words'], cs['checkpoints'], cs['stop'], sg['segments'], sg['held'],
               sg['of'], FM.BOUNDED)]
    cu = FM.CU_SEEN
    out[-1] += ('; since %s through the CU (bsv/PimKl1Cu.bsv, ref/pu/readme/f5_cu.md: 1 K / 4 K direct-mapped),'
                ' equal at every checkpoint and the stop, I %d hits / %d misses, D reads %d / %d, D writes %d / %d,'
                ' %d CU busy cycles (%d waited on), %d Bluesim cycles'
                % (cu['date'], cu['i_hit'], cu['i_miss'], cu['d_read_hit'], cu['d_read_miss'], cu['d_write_hit'],
                   cu['d_write_miss'], cu['stall'], cu['waited'], cu['bluesim']))
    pp = FM.PIPE_SEEN
    out[-1] += ('; since %s in stages (ref/pu/readme/f5_pipeline.md: E a microinstruction a cycle, D ahead),'
                ' equal at every checkpoint and the stop, %d Bluesim cycles (%.3f a microinstruction):'
                ' E %d (read stalls %d, queue %d), D waits %d, R and S %d; I %d hits / %d misses'
                % (pp['date'], pp['bluesim'], pp['bluesim'] / cs['words'], pp['e_cycles'], pp['read_stall'],
                   pp['queue_stall'], pp['d_wait'], pp['rs'], pp['i_hit'], pp['i_miss']))
    p2 = getattr(FM, 'PIPE2_SEEN', None)
    if p2:
        out[-1] += ('; since %s R and S overlap E (f5_pipeline.md row 16: the interlock on the registers and cells'
                    ' R / S read), equal at every checkpoint and the stop, %d Bluesim cycles (%.3f a microinstruction):'
                    ' E %d (read stalls %d, queue %d), D waits %d, R and S not hidden %d; R / S begun while E ran %d,'
                    ' redone by the interlock %d, dropped %d'
                    % (p2['date'], p2['bluesim'], p2['bluesim'] / cs['words'], p2['e_cycles'], p2['read_stall'],
                       p2['queue_stall'], p2['d_wait'], p2['rs'], p2['s_ahead'], p2['s_redo'], p2['s_drop']))
    p3 = getattr(FM, 'PIPE3_SEEN', None)
    if p3:
        out[-1] += ('; since %s the instruction boundary (f5_pipeline.md row 21: the eop word fetches the next'
                    ' entry in its own cycle when S has the set-up, else the run ends in that cycle), equal at every'
                    ' checkpoint and the stop, %d Bluesim cycles (%.3f a microinstruction): E %d (read stalls %d,'
                    ' queue %d), D waits %d, R and S not hidden %d; eop words that took S\'s set-up %d of %d'
                    % (p3['date'], p3['bluesim'], p3['bluesim'] / cs['words'], p3['e_cycles'], p3['read_stall'],
                       p3['queue_stall'], p3['d_wait'], p3['rs'], p3['chain'], p3['runs']))
    p4 = getattr(FM, 'PIPE4_SEEN', None)
    if p4:
        out[-1] += ('; since %s the CU\'s Harvard step (f5_cu.md "Harvard": the I-cache served beside the'
                    ' D-cache, shared main memory, a D miss first), equal at every checkpoint and the stop, %d'
                    ' Bluesim cycles (%.3f a microinstruction): E %d (read stalls %d, queue %d), D waits %d,'
                    ' R and S not hidden %d; cycles serving I and D together %d, both missing %d'
                    % (p4['date'], p4['bluesim'], p4['bluesim'] / cs['words'], p4['e_cycles'], p4['read_stall'],
                       p4['queue_stall'], p4['d_wait'], p4['rs'], p4['dual'], p4['both_miss']))
    p5 = getattr(FM, 'PIPE5_SEEN', None)
    if p5:
        out[-1] += ('; since %s F5 timing\'s P1 and P3 (f5_timing.md "P1 and P3": the eop word\'s own writes'
                    ' from its fields, the end\'s pc the cycle after; the eop chain kept by the owner\'s rule),'
                    ' equal at every checkpoint and the stop, %d Bluesim cycles (%.3f a microinstruction): E %d'
                    ' (read stalls %d, queue %d), D waits %d, R and S not hidden %d; eop words that took S\'s'
                    ' set-up %d of %d'
                    % (p5['date'], p5['bluesim'], p5['bluesim'] / cs['words'], p5['e_cycles'], p5['read_stall'],
                       p5['queue_stall'], p5['d_wait'], p5['rs'], p5['chain'], p5['runs']))
    p6 = getattr(FM, 'PIPE6_SEEN', None)
    if p6:
        out[-1] += ('; since %s R and S are two stages (f5_pipeline.md "The split"), equal at every checkpoint'
                    ' and the stop, %d Bluesim cycles (%.3f a microinstruction): E %d (read stalls %d, queue %d),'
                    ' D waits %d, R and S not hidden %d; eop words that took S\'s set-up %d of %d; read again by'
                    ' the interlock %d'
                    % (p6['date'], p6['bluesim'], p6['bluesim'] / cs['words'], p6['e_cycles'], p6['read_stall'],
                       p6['queue_stall'], p6['d_wait'], p6['rs'], p6['chain'], p6['runs'], p6['s_redo']))
    p7 = getattr(FM, 'PIPE7_SEEN', None)
    if p7:
        out[-1] += ('; since %s clear_D_Cache in the CU (f5_cu.md "clear_D_Cache": MCR 02 and 03, the'
                    ' I-cache refilling from main memory), equal at every checkpoint and the stop, %d Bluesim'
                    ' cycles (%.3f a microinstruction): E %d (read stalls %d, queue %d), D waits %d; %d'
                    ' set_misc_command, %d clears (%d by index, %d wrote back), %d stale I-refill words'
                    % (p7['date'], p7['bluesim'], p7['bluesim'] / cs['words'], p7['e_cycles'], p7['read_stall'],
                       p7['queue_stall'], p7['d_wait'], p7['misc_set'], p7['clears'], p7['clears_idx'],
                       p7['clear_wb'], p7['i_from_dirty_d']))
    n = (len(check_pu.INJECT), len(u2_append.INJECT), len(U.INJECT), len(E.INJECT),
         len(MG.INJECT), len(H.INJECT), len(PK.INJECT), len(AT.INJECT), len(BT.INJECT),
         len(F4.INJECT))
    out += ['', '## Injections (--inject NAME; tools/inject_rediff.sh re-runs them all)',
            '- %d in all: check_pu %d, u2_append %d, u3_goals %d, u3e_ipl %d, u3e_merger %d,'
            ' check_hash %d, u3e_packet %d, u3e_atom %d, u3e_blttbl %d, f4_count %d;'
            ' and f4_segments %d (--segments-injections), f4_arms %d (--injections), not in'
            ' inject_rediff'
            % ((sum(n),) + n + (len(FS.PROJ_INJECT), len(FA.INJECT))), '',
            '## Open undecoded fields (hand-kept in tools/state.py PU_OPEN)']
    out += ['- ' + line for _k, line in PU_OPEN]
    return out


def mendels_lines():
    _path('psi')
    import mendels as M
    import test_mendels as T
    with open(os.path.join(PIM, 'psi', 'mendels_tapes', 'doc.json')) as f:
        tape = json.load(f)
    res = tape['result']
    where, text = M.MANUAL_PROCEDURE
    screen = os.path.relpath(T.TAPE_PNG, PIM)
    out = ['# MENDELS STATE (generated: python3 tools/state.py --write; do not edit)', '',
           'Pins: psi/test_mendels.py, psi/mendels_tapes/doc.json, psi/mendels.py. Story:'
           ' psi/readme/mendels_title.md "The graphic editor\'s create", then'
           ' psi/readme/mendels_drives.md.', '',
           '## Where it is',
           '- last step done: %s %s (the tape\'s drive, %d actions after the picks)' % (
               T.TAPE_STEP[0], T.TAPE_STEP[1], len(tape.get('actions', ()))),
           '- the scripted run (first %d exchanges): %s %s' % (T.SCRIPTED, where, text),
           '- the picks: %s at exchanges %s (TOP_PICKS)' % (
               ', '.join('%s %s' % (' '.join(map(str, ev)), gate) for ev, gate in M.TOP_PICKS),
               [T.TOP_AT, T.CREATE_AT]),
           '- tape: %d exchanges (test pin %d), title RETURN at %s, picks at %s, route %s' % (
               len(tape['exchanges']), T.EXCHANGES, res['title_at'], res['picks_at'], tape['route']),
           '- stop: %s' % res['stop'],
           '- screen: %s, sha256 %s.., %d dots' % (screen, T.TAPE_FRAME[0][:12], T.TAPE_FRAME[1]),
           '- PIMOS instructions to the stop: %d' % res['instructions'],
           '', '## Next (hand-kept in tools/state.py MENDELS_NEXT)']
    out += ['- ' + line for _k, line in MENDELS_NEXT]
    # pins that must agree with each other (a tape re-recorded without
    # the test's pin moved, or the other way round)
    agree = [('tape exchanges', len(tape['exchanges']), T.EXCHANGES),
             ('tape stop', res['stop'], T.STOP),
             ('tape title_at', res['title_at'], T.TITLE_AT),
             ('tape picks_at', res['picks_at'], [T.TOP_AT, T.CREATE_AT]),
             ('tape screen', (res['screen']['sha256'], res['screen']['dots']), tuple(T.TAPE_FRAME))]
    return out, [k for k, a, b in agree if a != b]


def section(path, head=None):
    """The text from HEAD to the next '## ' heading in PATH; called with a
    tuple of (path, head) pairs, their sections joined."""
    if isinstance(path, tuple):
        secs = [section(p, h) for p, h in path]
        return None if None in secs else ''.join(secs)
    text = open(path, encoding='utf-8').read()
    i = text.find(head)
    if i < 0:
        return None
    j = text.find('\n## ', i + len(head))
    return text[i:j if j > 0 else len(text)]


def check():
    bad = []
    pl = pu_lines()
    ml, disagree = mendels_lines()
    for path, lines, secs, items in (
            (PU_STATE, pl, PU_SECTION, PU_OPEN),
            (MENDELS_STATE, ml, MENDELS_SECTION, MENDELS_NEXT)):
        where = ' + '.join('%s %r' % (os.path.relpath(p, PIM), h) for p, h in secs)
        rel = os.path.relpath(path, PIM)
        want = '\n'.join(lines) + '\n'
        try:
            have = open(path, encoding='utf-8').read()
        except OSError:
            bad.append('MISSING %s (python3 tools/state.py --write)' % rel)
            continue
        if have != want:
            hl, wl = have.splitlines(), want.splitlines()
            k = next((i for i in range(max(len(hl), len(wl)))
                      if i >= len(hl) or i >= len(wl) or hl[i] != wl[i]), 0)
            bad.append('STALE %s line %d: has %r, the pins give %r' % (
                rel, k + 1, hl[k] if k < len(hl) else None, wl[k] if k < len(wl) else None))
        if len(lines) > MAX_LINES:
            bad.append('LONG %s: %d lines (max %d)' % (rel, len(lines), MAX_LINES))
        sec = section(secs)
        if sec is None:
            bad.append('README section gone: %s' % where)
        else:
            for key, _line in items:
                if key not in sec:
                    bad.append('HAND-KEPT %s item %r not in %s' % (rel, key, where))
    for k in disagree:
        bad.append('DISAGREE MENDELS pins: %s (tape vs psi/test_mendels.py)' % k)
    for b in bad:
        print(b)
    print('state: %s' % ('PASS (ref/pu/STATE.md %d lines, psi/MENDELS_STATE.md %d lines)'
                         % (len(pl), len(ml)) if not bad else 'FAIL (%d)' % len(bad)))
    return 1 if bad else 0


def main(argv):
    if argv[1:] == ['pu']:
        print('\n'.join(pu_lines()))
    elif argv[1:] == ['mendels']:
        print('\n'.join(mendels_lines()[0]))
    elif argv[1:] == ['--write']:
        for path, lines in ((PU_STATE, pu_lines()), (MENDELS_STATE, mendels_lines()[0])):
            with open(path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines) + '\n')
            print('wrote %s (%d lines)' % (os.path.relpath(path, PIM), len(lines)))
    elif argv[1:] == ['--check']:
        return check()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
