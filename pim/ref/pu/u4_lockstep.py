#!/usr/bin/env python3
"""U4a: the Bluespec PU (bsv/PimKl1Pu.bsv) in lockstep with ref/pu, one
held microinstruction at a time (docs/pu_microcode_plan.md, rung U4a).

ref/pu is not free-running: its harnesses (u3_goals.py's boot and
driver, setup.py's D/A/R/S stand-in, u2_append.py's seeds) write PU
state between held words.  So the lockstep REPLAYS the harness and
lets the Bluespec PU COMPUTE the firmware:

  record   every pinned u3_goals.py run is played with PU.__init__ /
           evaluate / commit wrapped from here (no line of ref/pu is
           changed).  Before each evaluate, whatever the harness wrote
           since the last commit (a register, a memory cell, COND, TDAR,
           a flag, IR, the micro stack) becomes a POKE in a script, then
           EXEC upc ("cont" when upc is the previous word's own next).
           A poke is never firmware-written state: the commit's effects
           are the PU's to compute.  ref's own cycle record (README
           "Trace format") is kept as the expected line, and an
           Unmodelled raised by evaluate as an expected STOP.
  script   build/pu/script.hex (64-bit words, layout below) for the
           bench bsv/PimKl1PuTb.bsv, which applies the pokes and
           runs each word on mkKl1Pu from its own WCS (build/pu/wcs.hex,
           image 2 then syspsi, from the held archive at build time,
           never committed) and its own TGT (build/pu/tgt.hex).
  compare  the bench's lines against ref's, field by field: the reads,
           the work-register and register-file writes, memory, COND
           and the cycle that formed it, TDAR, MCF, flags, the alf
           latch, push / pop and the next micro-PC the PU computed.  A
           STOP compares the microaddress (both reasons are shown).

Values carry a kind (none / value / POISON / STALE / UNKNOWN): ref's
markers for a value nobody knows, carried through the Bluespec PU as
bench instrumentation (OURS, like X bits) so that it stops where ref
stops for the same reason.

Usage: u4_lockstep.py record DIR    (scripts, expected lines, wcs/tgt hex)
       u4_lockstep.py compare DIR SIMOUT
       u4_lockstep.py inject [NAME ...]   (INJECT, into a private copy of bsv/)

The sweep (sweep()): every non-zero word of the WCS once, from a
synthetic state (OURS), restored after each: 21121 words form a record
and 2434 stop, all identical to ref/pu's, each stop with ref's reason
among the PU's (REASONS).  So the whitelist is checked on the whole
store, not only on the 609 words the pinned runs reach.

Injections into the Bluespec PU, OBSERVED (2026-11-28; the first word
that differs, in every run that reaches it, and the field that differs;
the ECR probe's 3 words reach none of them):
  sc2_rotate_4k      11 runs FAIL: the 10 boot runs at 204c (line 3, YR
                     0000000a for the SC2F b parameter base a0000000),
                     the sweep at 0146 (MDR2)
  cnd5_inverted      9 runs FAIL: 8 at 2214 (c=, proceed's CNDF 5
                     foster-parent test; slice_short and prio never
                     reach 2214), the sweep at 0550
  cjump_ab_reversed  11 runs FAIL: 10 at 336e (n= 336f for 336e, the
                     refill's counted loop, JMPF b), the sweep at 0100
  cts_column_k       6 runs FAIL (t=): append2 and append2_pmpf_set at
                     0c0c (get_value's case_tag_setup mdr2 7), suspend,
                     stream and twovar at 1c65 (its own set-up), the
                     sweep at 01de
  cnd1_no_stop       2 runs FAIL: prio at 1d94 (ref stops, the PU runs
                     on), the sweep at 0105: the stop path.  Since U3e's
                     twentieth step (1d94 decided): 1 run, the sweep at 0105
  mul_jr_plus1_bsv   3 runs FAIL (U3e twentieth step, 2026-12-05): prio,
                     ipl and the sweep at 1da3 (the next micro-PC)
  mul_jr_same_bsv    2 runs FAIL: prio and ipl at 1da3 (prio's first pass,
                     1d88 for 1d84; ipl's second, 1d80 for 1d8d: its
                     first coincides, 8m's low bits are the digit 8)
  alf2_all_stop      2 runs FAIL (U3e second step, 2026-11-30; replaces
                     the first step's alf2_no_stop): ipl at 4c52 (the PU
                     stops, ref computes R03 := 1), the sweep at 0126
  alf2_em2_9_high    2 runs FAIL: ipl at 4c59 (XR 0 for the entry's code
                     offset 5), the sweep at 2439 (MDR1)
  jmpf8_cndfc_off    2 runs FAIL: ipl at 4c34, the sweep at 42e9
  wsel_d_no_upper    NOT caught (UNCAUGHT): no held word selects d with
                     WRBF clear and EM1 20-3f while EM1 is otherwise
                     free; the bound is kept as pu.py has it, but no
                     run discriminates it
  dpt_ir_as_ir       2 runs FAIL (U3e fourteenth step, 2026-12-03): ipl
                     and ipl_end_word at 31ca (put_constant's first word,
                     MDR1 the IR cell for the second cell)
  dpt_ir_pull_kept   2 runs FAIL (U3e fifteenth step, 2026-12-03): ipl
                     at 24ba (IR's low half 400, the first cell's; ref 2)
                     and the sweep moved
  jmpf2_tdar4_bsv    2 runs FAIL: ipl at 2401 (bsv #81, the base overlaps
                     TDAR 16), the sweep moved
  hash_shl_bsv       2 runs FAIL (U3e sixteenth step, 2026-12-03): ipl
                     and the sweep at 26f1 (bsv #35, ALU operation not
                     modelled; ref YR := the last word << 1)
  alf_sign_inverted  1 run FAIL: the sweep at 1079 (c=); no pinned run
                     reaches an alf_sign test (only the merger probes do,
                     u3e_merger.py; nor do 0e36 / 3c57 / 3c5c / 3c5e,
                     mirrored but checked by the sweep alone)
  slit_shl_bsv       3 runs FAIL (F3 (C) continued, 2026-12-05): prio, the
                     sweep and ipl at 4cc5 (bsv #35, ALU operation not
                     modelled; ref shifts pstr by EM1)
  reset_slit_bsv     3 runs FAIL: prio and ipl at 2208 (f[slit_check=1],
                     ref 0: proceed's event arm clears it), the sweep at
                     20ac (the same MCF 02 sub 19 word)

F5 first batch (2026-12-08; the run list now adds na_run, sweep_on,
f4_count, f4_boot and f4_seg.00-07, so older injections FAIL in more
runs: each is caught in every run that reaches its word).  The three
shift injections now take the word out of the PimKl1PuWords list:
  hash_shl_bsv       5 runs FAIL: sweep, ipl, ipl_old_order, sweep_on,
                     f4_seg.06, all at 26f1
  slit_shl_bsv       4 runs FAIL: prio, sweep, ipl_old_order, sweep_on
                     at 4cc5
  halt_shl_bsv       3 runs FAIL: sweep, ipl_old_order, sweep_on at 0ef5
  jmpf8_cndfc_off    8 runs FAIL: ipl, ipl_old_order, f4_count, f4_boot,
                     f4_seg.00/.01 at 4c34; sweep and sweep_on at 42e9
  dpt_ir_pull_kept   6 runs FAIL: ipl, ipl_old_order, f4_seg.06 at 24ba;
                     f4_count, f4_seg.00 at 5091; f4_boot at 1aef
The F5 mirror (one per reading or gate; first differing word):
  f5_blt_gate_on     3 runs FAIL: the BLT words on without MODE bit 0
                     (wCnd1(rdg | 1)): sweep, ipl, f4_seg.06 at 4e8a
  f5_fam_gate_on     1 run FAIL: the shift words on without MODE bit 1:
                     the sweep at 1aeb
  f5_adf3_off        2 runs FAIL: sweep_on and f4_boot at 0da3
  f5_cnd1_add_inverted 1 run FAIL: sweep_on at 29c8 (the census CND1
                     words 50bb / 5403 / 1ea1 give the same c= either way)
  f5_const_em2_off   4 runs FAIL: sweep_on, f4_count, f4_seg.00/.01 at 4c70
  f5_ir_s2_untagged  4 runs FAIL: na_run and sweep_on at 4e85, f4_count
                     and f4_seg.00 at 5431
  f5_keep_mdr2_off   5 runs FAIL: sweep_on, f4_count, f4_seg.00/.01/.02
                     at 24a1
  f5_multiway_off    4 runs FAIL: sweep_on at 1873, f4_count and
                     f4_seg.00 at 1f0a, f4_seg.05 at 509c
  f5_prior_plus1     4 runs FAIL: the sweep at 2525, sweep_on, f4_count,
                     f4_seg.00 at 1f0a
  f5_pull_off        2 runs FAIL: f4_count and f4_seg.00 at 543a
  f5_rfar_low_off    2 runs FAIL: f4_count and f4_seg.00 at 5439
  f5_sub1_plain      1 run FAIL: sweep_on at 508e
  f5_const_em1_off   NOT caught (UNCAUGHT): 4e96 (na_run) and 5096 (the
                     sweeps) are reached, but in no reached state is EM1
                     otherwise busy while EM2 is, so the exemption never
                     decides
  f5_low5_off        NOT caught (UNCAUGHT): 5092 / 50b3 are reached only
                     by the sweeps, with the shift count b = 1 (< 32)
Re-run on F4's fourth milestone (merged 74c8c8c2, f4_seg 13 segments;
the counts above are the 8-segment run's): every outcome the same, none
lost (exit 0); f4_seg indices shifted (61000 is now .10, so the .06 at
4e8a / 26f1 / 31ca / 2401 above reads .10), and several injections FAIL in
more segments: f5_ir_s2_untagged 5, f5_keep_mdr2_off 6, f5_multiway_off
7, f5_pull_off 4, f5_rfar_low_off 3, dpt_ir_pull_kept 9, jmpf2_tdar4_bsv 9,
mul_jr_plus1_bsv 10, mul_jr_same_bsv 7, alf2_all_stop 18, alf2_em2_9_high
14, cjump_ab_reversed 49, cnd5_inverted 39, cts_column_k 28,
sc2_rotate_4k 29.

F5 second batch (2026-12-09; the run list adds pkt, u3e_packet's 8 probes,
and sweep_on has the pkt group in).  OBSERVED, first differing word:
  f5_pkt_gate_on     1 run FAIL: the pkt CND1 words on without MODE bit 2
                     (wCnd1(rdg | 4)): the sweep at 46f1
  f5_dr_sel_wrbf_off 3 runs FAIL: sweep_on, pkt.00 (event_arm) and pkt.01
                     (event_arm_c9) at 4828
  f5_mcf30_off       2 runs FAIL: sweep_on and pkt.01 at 41fd (#66)
  f5_mcf30_plus2     2 runs FAIL: sweep_on and pkt.01 at 41fd (R01)
  f5_tag0_off        2 runs FAIL: sweep_on and pkt.01 at 4258 (#83)
  f5_exsw02_set_inverted 2 runs FAIL: sweep_on at 3775, pkt.01 at 41f0
  f5_exsw02_mcf_off  2 runs FAIL: sweep_on at 3775, pkt.01 at 41f0 (#66)
  f5_exsw02_cond_off 2 runs FAIL: sweep_on at 378f, pkt.01 at 42d5 (#53)
  f5_exsw02_jmpf8_off NOT caught (UNCAUGHT): no word of the WCS has JMPF 8
                     with CNDF 7 EM1 17; the arm mirrors pu.py's
                     RULES['jmpf8_flag'] 'goto' for FLAG_CONDS 17 and no
                     held word can reach it

F5 third batch (2026-12-20): all 45 re-run on the changed PU: 41 caught, NOT
caught the four of UNCAUGHT, none lost.  Five texts no longer matched
PimKl1Pu.bsv (so could not run) and are repaired, all caught again:
mul_jr_plus1_bsv, f5_tag0_off, f5_exsw02_mcf_off and f5_exsw02_cond_off since
earlier batches, mul_jr_same_bsv since this one.  The batch's own readings
are injected on the machine (f5_inject.py).
"""
import contextlib
import copy
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pu as PU  # noqa: E402

M32 = 0xffffffff
RUNS = ('append2', 'suspend', 'stream', 'slice', 'crr_proceed', 'slice_short',
        'crr_proceed_short', 'twovar', 'prio', 'ecr_probe', 'append2_pmpf_set', 'sweep',
        'check_pu', 'u2_append', 'ipl', 'ipl_end_word', 'ipl_old_order',
        'na_run', 'sweep_on', 'pkt', 'f4_count', 'f4_boot', 'f4_seg')
# runs made of several PU instances (one per case), labelled GROUP.k
GROUPS = ('check_pu', 'u2_append', 'f4_seg', 'pkt')
SWEEPS = ('sweep', 'sweep_on')      # not counted in the coverage
# The pinned lockstep table (compare FAILs on any change): run -> (held
# words matched, stops matched, the upc of the stop, the harness's pokes
# between held words).  U4a, 2026-11-28: every word of every run matched.
# The stops: crr_proceed_short 219f and the ECR probe's 203a are ref/pu's
# provenance / undecided-field stops (a read of memory never written;
# CCF 1b), prio's 1d94 the undecided CNDF 1; slice_short's pinned stop
# ("16 cell 201") is the harness's own, not a PU stop, so its script
# ends there.  The ECR probe and the PMPF-set append2 are u3_goals.main's
# two runs after the nine.
PINNED = {
    'append2': (17310, 0, None, 253),
    # U3e eleventh step (setup.MRP_SOME_ON): suspend's 24b1 now calls 24b8
    # (the REFx stamp on its already-REFx A0, no change), 1 word more; the
    # stream's get_bound_value takes 0cd7 (sw00 set) and binds the list
    # LISTx, its switch_on_non_list 3304's row: 5 words more; was 17362 /
    # 17544
    'suspend': (17363, 0, None, 158),
    'stream': (17549, 0, None, 420),
    'slice': (17801, 0, None, 151),
    'crr_proceed': (17569, 0, None, 129),
    'slice_short': (17554, 0, None, 110),
    'crr_proceed_short': (17426, 1, '219f', 105),
    'twovar': (17420, 0, None, 152),
    # U3e twentieth step: the builtin's multiply runs (1d94 CNDF 1, the
    # shift_left words, jr at 1da2, 1da3's goto jr mirrored), the run
    # reaches its set-up stop at 4 (enqueue_goal_with_priority), no PU
    # stop; was (17154, 1, '1d94', 40)
    # F3 family (C): enqueue_goal_with_priority runs, both stop at 5's 4cc5;
    # was (17181, 0, None, 45)
    # F3 (C) continued (2026-12-05): 4cc5 / 4cc6 / 4c18 and proceed's event-arm
    # shifts word-scoped (mirrored in PimKl1Pu.bsv), cell 201 laid: the slit arm,
    # the switch at 201 and the rejoin run, no PU stop (u3_goals stops prio at
    # the rejoin, REJOIN_STOP); was (17228, 1, '4cc5', 54)
    'prio': (17369, 0, None, 69),     # F4 eleventh: one STKCLR fewer (the end's pending-frame drop mirrored, wEndPending) (was 70)
    'ecr_probe': (3, 1, '203a', 2),
    'append2_pmpf_set': (17312, 0, None, 253),
    # every non-zero word of the WCS once from a synthetic state (sweep());
    # 21121 + 2434 = the 23555 non-zero words but 6c21; last stop 7fff
    # U3e: 119 words more stop (ALF 2 special operations, RULES
    # ['alf2_as_alf3'], less the JMPF 8 CNDF c words now run); was
    # (20761, 2794, '7fff', 44712).  U3e second step (ALF 2 decoded,
    # RULES['alf2'] 'byte_operation'): 477 fewer stop (EM2 1-7, 9-f
    # computed; 0, 8, 10 still stop); was (20642, 2913, '7fff', 44486).  U3e
    # fourth step: string's shift_left at 3ae3 / 3ae7 modelled, 2 fewer
    # stop; was (21119, 2436, '7fff', 45408).  U3e sixth step: 7 fewer
    # stop (the S9 load_jr words 0f1f / 0f22 / 0f25, tag_to_value at 0f32,
    # shift_left at 0ed5 / 2983, CNDF 1 at 2981, all word-scoped); was
    # (21121, 2434, '7fff', 45412).  U3e eighth step: 14 fewer stop (CNDF
    # 1 at 1e7e, shift_left at 1ee8 / 1ef7, JMPF 8 on CNDF b, the CNDF of
    # the JMPF 1 words 1ef6 / 1ef8); was (21128, 2427, '7fff', 45414).  U3e
    # ninth step: the 40 SC2F e WRBF-clear and 11 SC2F 4-7 words read
    # W(EM2) / A[field] now, in both; the counts are unchanged.  U3e
    # twelfth step: 3 fewer stop (shift_left at 3c46, ADF 3 at 3d02 / 3d64,
    # all word-scoped; 3c45's DR read stops in both, no special-register
    # read before it); was (21142, 2413, '7fff', 45461).  The merger
    # replacement (2026-12-01): 6 fewer stop (ADF 3 at 3c7f, 3d92, 3e3e,
    # 3d5c; tag_to_value at 0b6c; shift_left at 3c4c; all word-scoped,
    # mirrored in PimKl1Pu.bsv); was (21145, 2410, '7fff', 45467).  Then 1
    # fewer stop (3da2's WRBF-clear select d beside a JMPF 6,
    # long_em1_free_w, word-scoped, mirrored); was (21151, 2404, '7fff', 45487).
    # U3e thirteenth step (2026-12-02): 13 fewer stops (JMPF 8 on CNDF 6,
    # every such word; 3452's select d, word-scoped; the dereference
    # set-up's refo row; mirrored in PimKl1Pu.bsv); was (21152, 2403,
    # '7fff', 45489)
    # The enqueue past 4d25 (2026-12-02): 13 fewer stops again (ALF 3 EM2
    # 19 read as or; MCF 0a sub-key 19 set_slit_check); was (21165, 2390,
    # '7fff', 45561)
    # U3e fourteenth step (2026-12-03): dpt_ir (pu.RULES['sc2_dpt_ir']) is a
    # harness poke (SREG 63, the cell after the instruction in IR): pokes
    # grow in every run; the sweep: SC2F 2 words with no instruction cell
    # stop as ref's do, the slit arm's words run: 17 more stop, was
    # (21178, 2377, '7fff', 45606).  The ipl runs to its set-up stop at
    # 390 (no PU stop), was (36282, 1, '2481', 1518); u2_append's pokes
    # were 18869, the boot runs' 212 / 136 / 356 / 132 / 113 / 94 / 91 /
    # 134 / 37 / 212
    # U3e fifteenth step (2026-12-03): SC2F 3 (WRBF clear) is dpt_ir_pull
    # (pu.RULES['sc2_dpt_ir_pull'], the second cell into IR): in the sweep
    # an SC2F 3 word with no instruction cell stops as SC2F 2's do, 53 more
    # stops; JMPF 2's five-bit TDAR changes no sweep outcome; was (21161,
    # 2394, '7fff', 45548)
    # U3e sixteenth step (2026-12-03): 26f1 (the hash's b << 1) joins
    # GSET_SHIFT_WORDS: one word runs instead of stopping; was (21108, 2447,
    # '7fff', 45485)
    # U3e seventeenth step (2026-12-04): 501a (TAG_TO_VALUE_WORDS), CNDF f
    # in JMPF8_GOTO_CNDF, 502c (CND1_WORDS), 500b (PULL_WRBF_WORDS): four
    # more records, four fewer stops; was (21109, 2446, '7fff', 45486)
    # U3e nineteenth step (2026-12-04): records and stops unchanged; 11 fewer
    # pokes (34db, 354a, alf_same_tag form COND / hold TDAR in the words
    # the sweep runs); was (21118, 2437, '7fff', 45518)
    # U3e twentieth step: 1d94, 1d9d, 1da0, 1da2, 1da5, 1da3 no longer
    # stop (6 words more form a record); was (21118, 2437, '7fff', 45507)
    # F3 family (C): 4c5f and 4c60 run instead of stopping; was (21124, 2431,
    # '7fff', 45521)
    # F3 family (A) (SYNTHETIC, synth_check.py): 3af0 / 3af6 / 3af9 / 2992 /
    # 2989 (FAMA_CND1_WORDS), 3b0d / 3b15 / 3b1d (JMPF8_FAMA_WORDS), 3af2
    # (FAMA_SHIFT_WORDS) run instead of stopping: 9 more records, 9 fewer
    # stops, 30 more pokes (29b9 / 29bc / 2933 / 2943 form COND); was
    # (21126, 2429, '7fff', 45531)
    # F3 (C) continued (rebased on F3 (A)): the 15 new shift words form records,
    # 31 more pokes; was (21135, 2420, '7fff', 45561)
    # F3 family (A), second milestone (multiply / divide / modulo, SYNTHETIC):
    # exsw00 admitted as a flag (MCF sub-key 15 at 33 words, cond 15 at 41,
    # image 2), the MUL2_* / DIV_* / PRIOR / ALF_OVF / MCF_EM1_CONST word
    # sets: 112 more records, 112 fewer stops, 287 more pokes (rebased on F3
    # (C) continued); was (21150, 2405, '7fff', 45592).  F3 family (B), first
    # milestone (2026-12-06): FAMB_CND1 5020, FAMB_CANCEL 0dcb / 0dd0,
    # FAMB_ADF3 0dab / 0da2, FAMB_PULL 3ae9 (mirrored in PimKl1Pu.bsv): 2
    # more records, 2 fewer stops, 10 more pokes; was (21262, 2293, '7fff', 45879).
    # PROBE 202 (2026-12-06): halt's 0ef5 a shift word (pu.HALT_SHIFT_WORDS,
    # mirrored): 1 more record, 1 fewer stop, 2 more pokes; was (21264, 2291,
    # '7fff', 45889)
    # F3 family (D), first milestone (scsi_init / scsi_where, SYNTHETIC):
    # 615c's shift_left (pu.SCSI_SHIFT_WORDS) forms a record where both
    # stopped; 3346's unstamped S1 (TGIF3_S1_PLAIN_WORDS) moves no sweep
    # count; 1 more record, 1 fewer stop, 1 more poke, re-measured on
    # 9941e7e9; was (21265, 2290, '7fff', 45891)
    'sweep': (21266, 2289, '7fff', 45894),   # F4 twelfth: + 1 STKCLR, + 1 STKPUSH (END_DROPS_MSTK_WORDS mirrored: the bench drops at 2548 where this run's pu.py keeps the frame, so the frame is poked back; NOT traced to its segment) (was 45892);  (21113, 2442, '7fff', 45504) before U3e step 18
    # U3e first item (2026-11-30): check_pu's 34 cases and u2_append's 26
    # runs, one PU each; every word matched, their stops too (the
    # refills' 336a / 3378 / 337d; u2_append's pinned 216c, its proceed
    # side cases' 21b3, the case_branch probe's 31ee)
    'check_pu': (128, 5, '336a,3378,337d', 9),
    # pokes 18756 -> 18869 (2026-11-30): u2_append's snapshot seeds the PU
    # with pimm.py's whole memory (u2_append.py snap['mem']), image and
    # stubs, and the stub table grew by 113 cells (asm/pimm_stubs.py
    # FLOAT_FORMS, 284 -> 397); words, stops unchanged
    # F3 (C) continued: the empty arm's 21b3 shift runs, the stop is 21be
    # (u2_append.EMPTY_STOP); was (388, 4, '216c,21b3,31ee', 18885)
    'u2_append': (400, 4, '216c,21be,31ee', 18885),
    # U3e (ref/pu/u3e_ipl.py): the IPL's stream, 32 instructions after the
    # boot; was (17241, 1, '4c52', 147), the stop at 4c52 (the first ALF 2
    # special operation).  Second step: ALF 2 decoded, instruction 32 runs
    # to its end (24 words more) and ref FAILs it against pimm.py (a
    # harness comparison, not a PU stop): no stop here.  Third step:
    # instruction 32's writes declared, 33 (set_value) runs, ref stops in
    # 34 (execute_external: no set-up form, a harness stop): 2 words, 5
    # pokes more, still no PU stop.  Fourth step: ref FAILs
    # in 44 (wait_integer's fail exit, a harness comparison), 90 words, 52
    # pokes more, no PU stop; was (17267, 0, None, 152).  Fifth step
    # (END_WORD_R04, DEREF_REG_STORED): ref runs on to 56 (display_console:
    # no set-up form, a harness stop), 66 words, 55 pokes more, no PU
    # stop; was (17357, 0, None, 204).  Sixth step (display_console's
    # set-up and console request, less_than, b_shift_left): ref runs on to
    # 164 (put_marked_value: no set-up form, a harness stop), 342 words,
    # 459 pokes more, no PU stop; was (17423, 0, None, 259).  Seventh step
    # (put_marked_value's ODPF 0 start, new_vector's no set-up): ref runs
    # on to 165 and stops at 1e7e (the parameter cell (10 : 42), never
    # written), the PU's first stop in this run, matched; 10 words, 7 pokes
    # more; was (17765, 0, None, 718).  Eighth step ((10 : 42), CNDF 1 at
    # 1e7e, new_vector's page loop): 165 runs to its end, 1075 words more,
    # no PU stop (ref FAILs 165 against pimm.py, a harness comparison,
    # pinned in u3e_ipl.IPL_FAIL); was (17775, 1, '1e7e', 725).  Ninth step
    # (SC2F e WRBF clear = W(EM2), SC2F 4-7 = A[op/x/y/z], mirrored): 165
    # matches, 166 put_variable and 167 merge run (38 words, 5 pokes more),
    # no PU stop (ref FAILs 167, pinned); was (18850, 0, None, 725).  Tenth
    # step (merger_layout declared, a harness projection; b_subtract's form
    # and the ODPF 2 entry's S-stage COND, a set-up poke: CC 'S'): 167-176
    # run (39 words, 50 pokes more), no PU stop (ref FAILs 176, pinned);
    # was (18888, 0, None, 730).  Eleventh step (MRP_SOME_ON, the 'mrb'
    # carried at a pick, new_vector's step limit; harness and flag
    # readings): 177-338 run and 339 to the merger's unify path, both
    # stop at 3c46 (ref: ALU operation shift_left; bsv: ALU operation not
    # modelled), matched; was (18927, 0, None, 780).  Twelfth step
    # (shift_left at 3c46, DR = istr at 3c45 with istr a harness poke
    # SREG, the previous word's ALU flags at 3cff, ADF 3 at 3d02 / 3d64,
    # 3d8a's case_branch on the old TDAR): 339 runs to its end, 52 words
    # more, no PU stop (ref FAILs 339 against pimm.py, pinned in
    # u3e_ipl.IPL_FAIL); was (36164, 1, '3c46', 1462).  The merger
    # replacement (2026-12-01): 339 ran the copying arm (merger_mrb, removed at F1's close) and
    # the run goes on to 349's read_variable, STOP 34a1 in both; was
    # (36216, 0, None, 1462).  The CSP-built start (2026-12-02): the same.
    # Thirteenth step: 349-350 match, STOP 351 at 2481 (MAR2 STALE) in
    # both; was (36256, 1, '34a1', 1504)
    # Fifteenth step: 390-415 match (the 23:FC set-up, otherwise, JMPF 2's
    # five-bit TDAR at 413, 2417's dpt_ir_pull), the run reaches its set-up
    # stop at 417 (hash), no PU stop; was (36400, 0, None, 2085)
    # Sixteenth step: 417-428 match (the hash built-in, 26f1 shift_left
    # mirrored; integer's and and's set-ups, pokes), the run reaches its
    # set-up stop at 429 (set_vector_element), no PU stop; was (36489, 0,
    # None, 2223)
    # Seventeenth step: 429-554 match (set_vector_element, put_vector_3,
    # b_add, new_atom, the merger's copying arm in a wake, read_variable's
    # dereference, R19's refill), the run reaches its set-up stop at 557
    # (put_marked_value's own-tag row), no PU stop; was (36558, 0, None, 2290)
    # Nineteenth step: 1008-1125 match (wait_value's 34db COND, 354a TDAR,
    # alf_same_tag mirrored), the run stops in the PU at 1d94 (CNDF 1, the
    # prio stop), matched; was (39623, 0, None, 5541)
    # Twentieth step: 1131-1134 match (the multiply), the run reaches its
    # set-up stop at 1135 (set_marked_value on a REFx), no PU stop; was
    # (40266, 1, '1d94', 6234)
    # Twenty-first step: 1135-1141 match (set_marked_value's REFx row
    # 32a1, 3298-3299, 32a5, 32b4: no new PU rule), the run reaches its
    # set-up stop at 1142 (enqueue_goal_with_priority), no PU stop; was
    # (40302, 0, None, 6249)
    # F1 close (2026-12-05): no merger_mrb; 339 and the merger's later
    # messages run the reuse arm on the held MRB, 358 collect_vector's row 4,
    # 525 get_value's col_free (no new PU rule: the Bluespec PU matches word
    # for word, 107 words fewer); was (40319, 0, None, 6286)
    # F3 family (C) (2026-12-05): 1142 enqueue_goal_with_priority runs (4c5f's
    # S2 select d = EM3 and 4c60's W(EM1), both word-scoped, mirrored in
    # PimKl1Pu.bsv), 1143-1149 too, and both PUs stop at 1150's 4cc5 (execute's
    # slit event arm); was (40212, 0, None, 6265)
    # F3 (C) continued (2026-12-05): the slit arm, the firmware-order segment
    # 1150.1-1150.4 and 1151 run; both PUs stop at 1152's 6c81 (CCF 0e,
    # switch_on_non_vector on an unbound REFo); was (40266, 1, '4cc5', 6302)
    # F3 (C), past 1152 (2026-12-06): 1152 switch_on_non_vector's S stage
    # dereferences (setup.X_TDAR_DEREF, a harness set-up: no PU rule, the
    # Bluespec PU matches word for word), 1152 takes 241a -> 24b1 -> 3a34-3a40,
    # 1153 otherwise suspends and picks the boot goal; no stop (the run ends
    # at pimm.py's end); was (40494, 1, '6c81', 6342)
    # PROBE 202 (2026-12-06, u3_goals.probe_segment): cell 202 laid as HALT
    # (INFERENCE), halt's 27 words run after the last pinned point (0ef5 a
    # shift word, mirrored), 5 more pokes (the probe's cell, MDR1 OURS, R04 ...);
    # was (40558, 0, None, 6349)
    # F3 (C), the event arm past 4828 (2026-12-07): + 6750 words, START's own
    # 2056-2061 hash-table clears in u3e's boot (u3_goals.START_CLEARS; the
    # clears run 6750 words alone), pokes unchanged; was (40585, 0, None, 6354)
    # owner, 2026-12-07, "Follow firmware": START 20a8-20c0 in its own order,
    # u3e stops at 475 new_atom 4e8a, the stop matched by the Bluespec PU
    # (#50 CNDF 1); was (47335, 0, None, 6354)
    'ipl': (43573, 1, '4e8a', 2544),
    # u3e_ipl's second run, the old boot (START 20a8-20c0 skipped, OURS
    # order): the pin 'ipl' had before "Follow firmware"
    'ipl_old_order': (47335, 0, None, 6353),   # F4 eleventh: one STKCLR fewer (wEndPending) (was 6354);   # (37447, 0, None, 2993) before U3e step 18
    # U3e fifth step: u3e_ipl.end_word_case, put_constant's held 31ca-31cc
    # (R04 := R04 + 2 in the end word), its own PU instance
    'ipl_end_word': (3, 0, None, 0),
    # F5 first batch (2026-12-08, record_f5; pinned on master e09bb16a's ref/pu):
    # decision 8's new_atom at u3e 475 with BLT_RULES (u3e_blttbl.NA_PINNED's
    # 100 words: 4e85 S2 ir, 4e8a CNDF 1 carry, 4e91 / 4e94 / 4e96 / 4ede
    # shift_left, 4e96's EM1 constant); its state a copy, every field and
    # cell an initial poke, none between words
    'na_run': (100, 0, None, 0),
    # the sweep again with the blt, fam (and, since the F5 second batch, pkt)
    # groups' words in pu.py's sets: 235 more words form a record than in
    # 'sweep', all identical
    # F5 second batch (2026-12-09): the pkt group's words in too (MODE 7;
    # 21454 / 2101 / 46321 with blt and fam alone, F4 fifth)
    'sweep_on': (21637, 1918, '7fff', 46828),   # F5 third batch (2026-12-20): 3 stops are words now, the misc unit's 1edc-1ede (wMiscNop), equal to ref/pu's (was (21634, 1921, '7fff', 46818)); GMI and alf_carry are gated by MODE bit 3 (apply_families ran whole), not bit 1; F4 thirty-third (2026-12-19): 56 stops are words now (the milestone's word-scoped readings), every word and stop equal (was (21578, 1977, '7fff', 46654)); F4 thirty-second: 0e0c (bve_elem_vect4_w1d) joins the fam group's LONG_EM1_FREE_W set: its stop is now a word, +2 pokes, every word and stop equal (was (21577, 1978, '7fff', 46652));   # F4 thirtieth: 30c0 (cv_page_cnd) joins the fam group's J1_CNDF set: +1 poke, every word and stop equal (was 46651);   # F4 twenty-eighth: +1 word, -1 stop, +2 pokes with the 0e09 / 293d readings mirrored (was (21576, 1979, '7fff', 46649));   # F4 twenty-seventh: 0d93 (TGIF3_S1_PLAIN), 3457 (LONG_EM1_FREE_W), 1c3d (J1_CNDF) and 5001 (END_PENDING) in the fam group: +1 word, -1 stop, +4 pokes, every word equal (was (21575, 1980, '7fff', 46645)); F4 twenty-fourth: new_module's 1ed6 (SUB_WITH_ONE) / 1ed7 (CND1) in the fam group: +2 words, -2 stops, +3 pokes, every word equal (was (21573, 1982, '7fff', 46643)); F4 twenty-third: 34a1's goto (wJmpf8SetupGoto), 502f's J1_CNDF, 0de1 / 0de2 / 0ddb, 0dc4 ADF 3 and 1ead's MDR1 value_to_tag in the fam group: +5 words, -5 stops, +14 pokes, every word equal (was (21568, 1987, '7fff', 46629)); F4 twenty-second: 34c2 joins the fam group's CND1 / J1_CNDF sets: +2 pokes, every word and stop equal (was 46627);   # F4 twenty-first: after the new word-scoped readings (1c39 / 1c3e, 610b, 0dca, 0e08) joined the fam group (which word caused it NOT itemised): +3 records, -3 stops, +2 pokes, every word and stop equal (was 21565, 1990, 46625); F4 twentieth: the data_in readings (62c4, 63d6, the di_* jr / multiway words) in the fam group: +6 records, -6 stops, +3 pokes, every word and stop equal (was 21559, 1996, 46622); F4 nineteenth: 6622 / 6669 (fep_*_cnd) in the fam group, +4 pokes, every word and stop equal (was 46618); F4 eighteenth (decision 25): 4d82, 572e, 0e02, 0e10 in the fam group, four stops fewer, every word equal (was (21555, 2000, '7fff', 46607));   # F4 seventeenth: 30c1-30c4 (cv_*) and 354d in the fam group, three stops fewer, every word equal (was (21552, 2003, '7fff', 46605));   # F4 sixteenth: 11f8 (alf_overflow) in the pkt group (u3e_packet.admitted), six stops fewer, every word equal (INFERENCE that 11f8 is the cause: the only pkt-group change) (was (21546, 2009, '7fff', 46597));   # owner decision 18: 1c22 / 1c24 / 2225 / 3364 mirrored (na_* readings), four stops fewer, every word equal (was (21542, 2013, '7fff', 46586)); F4 fifteenth: wDerefSetup / wDerefImm / wMrbOp: one stop fewer, one word more (per word NOT examined) (was (21541, 2014, '7fff', 46583)); F4 fourteenth: six fewer stops, six more words (the newly read words fit; per word not examined) (was (21535, 2020, '7fff', 46565));        # F4 twelfth: wAlfOvf / wMultiwayJr5 / wEndDropsMstk mirrored (11 more records, 11 fewer stops, 37 more pokes) (was (21524, 2031, '7fff', 46528));  F4 eleventh: start_shoen's readings (147b, 4697 / 46e2 / 4418, 4419, 1464, 1483 / 1484 in fam; exsw01 under MODE bit 3) (was (21515, 2040, '7fff', 46503));         # F4 tenth: 0950 (fam J1_CNDF), 3363 / 2c05 (TGIF3_S1_PLAIN, CASE_OLD_TDAR) (was (21514, 2041, '7fff', 46501)); F4 ninth: the packet builder's 46be / 46ca (fam shift) and 46c6 / 66ab (fam CND1) run (was (21510, 2045, '7fff', 46492)); F4 eighth: create_shoen's 156c / 171c / 1699 / 16ec in the fam group (was (21508, 2047, '7fff', 46490)); F4 seventh: 4c08, 4ce4-4ce5, 320c-3210, 0ab8 in the fam group (was (21501, 2054, '7fff', 46470)); 46471 before F4 fifth (248b)  # F4 twenty-fifth: -1 poke, records and stops equal; the cause not examined (the one fam-group change the sweep can meet is 0dcc joining CANCEL_KEEP_MAR2_WORDS) (was 46646)
    # F5 second batch: u3e_packet.PROBES (F3 (C), the packet group: each a copy
    # of u3e's state at 1157, OURS order, with PACKET_* admitted, MODE 4), in
    # name order event_arm, event_arm_c9, poll, poll_empty, receive,
    # receive_after_start_net, receive_ahead, receive_wrap: every held word
    # and u3e_packet.PINNED's three stops (4833 and 46f0 a read of memory
    # never written, 11f9 JMPF 9 with no usable condition) equal
    'pkt': (1429, 3, '4697,46f0,4833', 18),   # F4 sixteenth: 11f8 admitted, event_arm_c9 runs past 11f9 to 4697 (u3e_packet PINNED), every word equal (was (1378, 3, '11f9,46f0,4833', 18))
    # the counted run on held ipl:boot0/0 (all families and F4's readings
    # applied): u3e's boot that starts it (23910 words), the 257 matched
    # instructions (2033 words, f4_count.F4_PINNED), the held words alone on
    # the stop (136 words)
    'f4_count': (62683, 0, None, 15307),     # 2026-12-31: +38 pokes, the held initialize's image cells now in F4's start (words and stops unchanged); F5 third batch (2026-12-20): the cut at 65fe lifted, the whole run played (was 27548); F4 thirty-third (2026-12-19): +38 pokes, 35 of them the new OURS cells (decision 25 for f3 / b2 / e0 / c4, 2ff and 272-276, 3a; INFERENCE from their number), every word equal (was 3197); F4 twenty-eighth: +5 pokes, the 5 decision-25 cells for b_subtract (32c1, 3c1, 2c1, 26c, 26d), every word equal (was 3192); F4 twenty-seventh: +8 pokes, the 8 decision-25 cells for b_vector_element (32cc, 3cc, 2cc, 267-26b) start() lays, every word equal (was 3184); F4 twenty-fifth (decision 25 / 31 for the shifts): +10 pokes, MEM 684 -> 694, the OURS cells 32c5 / 3c5 / 2c5 / 263 / 264 and 32c6 / 3c6 / 2c6 / 265 / 266 start() now lays, every word equal (was 3174); F4 twenty-fourth (decision 33): +1 poke, MEM 683 -> 684, the cell 10 := {INT, 1800} (ECR cell 10, ECR10_VALUE) start() now lays, read from build/pu/script.hex; every word equal (was 3173); F4 twenty-third: +22 pokes, the 22 OURS cells of 32d1 / 32c7 / 32c8 / 32d5 (decision 25), every word equal (was 3151); F4 twenty-first (decisions 25 / 31): +18 pokes, every word equal: the OURS cells 32c0 / 3c0 / 2c0 / 24f / 250, 32c2 / 3c2 / 2c2 / 256 / 257, 32d0 / 3d0 / 2d0 / 251-255 (was 3133); F4 twentieth (decision 25 for new_vector): +5 pokes, every word equal: the OURS cells 32d3, 3d3, 2d3, 24d, 24e (was 3128); F4 nineteenth (decision 27): +1 poke, every word equal: the OURS cells 24b / 24c in place of 213 (was 3127); F4 eighteenth (decision 25): +22 pokes, every word equal: the 22 OURS cells start() now lays (32d4 3d4 2d4 215 216, 32b0 3b0 2b0 240-244, 32cb 3cb 2cb 245-24a) (was 3105);     # F4 sixteenth (decisions 19-21): +33 pokes, every word equal; 32 are the OURS cells start() now lays (202, 214, 21d-22d, 22f-23b: INFERENCE, not separated by a run), 1 not examined (was 3072);      # owner decision 18 (2d2 / 213 laid, the na_* words mirrored): the last field +2, every word equal (was 3070); F4 fifteenth: the cut lifted from 3439 (instruction 369) to 65fe (scsi_command's zero word, 377): 518 words more, every word equal (was (27030, 0, None, 3016)); F4 fourteenth: one poke more, cause not examined (was 3015);     # F4 twelfth: + the (10 : 9) cell (CELL9_VALUE) as a poke (was 3014);  F4 eleventh: + the BLT_OURS cells 32d2 / 3d2 as pokes (was 3012);     # F4 ninth: + the network table's 10 cells as pokes (was 3002); F4 eighth: + the pool's cells, pecx / pecy, 3f1 as pokes (was 2950); F4 seventh: 377 matched, played up to instruction 369's 3439 (CUTS_PINNED; was (26098, 1, '4c08', 2287), decision 11's 266)
    # ipl:boot/0: the boot (23910) and 27 instructions (264 words, 0da3's ADF 3)
    'f4_boot': (155169, 0, None, 68077),     # 2026-12-31: +38 pokes, as f4_count (the held initialize's image); F5 third batch (2026-12-20): the cut at 65fe lifted, all F5_BOOT_LIMIT instructions played (was 30817); F4 thirty-third (2026-12-19): +40 pokes, as f4_count (not separated), every word equal (was 4073); run to F5_BOOT_LIMIT only; F4 twenty-eighth: +5 pokes, as f4_count, every word equal (was 4068); F4 twenty-seventh: +8 pokes, as f4_count, every word equal (was 4060); F4 twenty-fifth: +10 pokes, as f4_count (MEM 684 -> 694), every word equal (was 4050); F4 twenty-fourth (decision 33): +1 poke, as f4_count (MEM 683 -> 684, ECR cell 10 := {INT, 1800}), every word equal (was 4049); F4 twenty-third: +22 pokes (as f4_count) and +3 words (34a1's goto to 349c before the cut at 65fe), every word equal (was (30814, 0, None, 4027)); F4 twenty-first: +18 pokes, as f4_count (was 4009); F4 twentieth: +5 pokes, as f4_count (was 4004); F4 nineteenth (decision 27): +1 poke, as f4_count (was 4003); F4 eighteenth (decision 25): +23 pokes, every word equal: the 22 OURS cells, one more poke not examined (was 3980);     # F4 sixteenth (decisions 19-21): +32 pokes, every word equal: the 32 OURS cells start() now lays (INFERENCE) (was 3948);      # owner decision 18: the last field +3, every word equal (was 3945); F4 fifteenth: the same, cut at 65fe (was (30296, 0, None, 3891)); F4 fourteenth: decision 17's apply at 2f1 and boot/0 on to its cut at 3439 (deref_setup, BSV_UNMIRRORED) (was (27258, 0, None, 1495));     # F4 thirteenth: 1020 alf_less_zero (wAlfLessZero) and %supply_resource played (boot/0 to 126, the proceed's 789 words), the run ends at 2f1 (cell never written: no word, no stop) (was (26623, 1, '1021', 1495));  F4 twelfth: the packet event arm and add_shoen_resource played (boot/0 to 125), the held words alone on to 1021 (%supply_resource), the stop both sides agree on (was (25160, 1, '4828', 914));  F4 eleventh: start_shoen played to its end (228 words; VALUE_TO_TAG, DR_PREV_ALU, exsw01 mirrored), boot/0 to 47, the held words alone on to 4828, the stop both sides agree on (was (24952, 1, '1464', 897));     # F4 tenth: boot/0 to 44 (the other-foster-parent dispatch 2250, ^Shoen a SHREC), the held words alone on to 1464, the stop both sides agree on (was (24762, 0, None, 808)); F4 ninth: pimf create_shoen, boot/0 played to 33 (set_value x2, enqueue_goal, put_value, execute); + the network table's 10 cells (was (24597, 0, None, 763)); F4 eighth: create_shoen's held words alone at 27 (423), pecx / pecy, the pool, 3f1 (was (24174, 0, None, 707)); decision 11: code 210's two cells laid (was 705)
    # f4_segments.SEG_PINNED's 13 segments (F4 fourth milestone, merged
    # 74c8c8c2; MODEL-STARTED: projected copies, every cell a poke), in start
    # order 0, 60, 100, 300, 942, 1282, 2000, 2980, 21088, 30000, 61000,
    # 69924, 233500: 2169, 1231, 96, 131, 86, 455, 44, 431, 2803, 2729,
    # 17240, 610, 242 words.  The held words alone on ref/pu's stops, each
    # matched: 100 at 3498 (case_tag_setup on a POISON MDR1), 300 at 2212
    # (a read of memory never written), 1282 at 30c1 (shift_left not
    # decided there), 2000 at 4d82 (the EM1 / EM2 constant, both in use),
    # 61000 at 4e8a (CNDF 1, BLT off).  Before the merge: 8 segments,
    # (20999, 2, '4d82,4e8a', 4147)
    # F4 fifth milestone: SEG_PINNED's 17 segments (516267, 985, 17429, 67565
    # added; the others further), every word and stop equal; the held words
    # alone also stop at 2442 (67565: MRP), 3364 and 3deb (2980, 985: the
    # merger's foster parent).  Before: (28267, 5, '2212,30c1,3498,4d82,4e8a', 22035)
    # F4 sixth milestone: SEG_PINNED's 21 segments (185, 455, 3353, 60000
    # added; 100, 942, 2980, 233500 further: the MHOOK projection, 3de7's
    # root foster parent), every word and stop equal; 3498 and 3deb no
    # longer reached.  Before: (70243, 10, '2212,2442,30c1,3364,3498,3deb,4d82,4e8a', 105641)
    'f4_seg': (772467, 5, '2173,2212,31e9', 775699),   # MC-F4 (2026-12-30): segment 17429 runs 33 -> 526 (odpf0_refx_wmv_into), f4_seg.13 +5691 words +3208 pokes, every word and stop equal (was (766776, 5, '2173,2212,31e9', 772491)); F5 third batch (2026-12-20): the cut at 65fe lifted (was 571427); F4 thirty-third (2026-12-19): +3808 words, the segments 0 / 60 / 185 / 455 / 942 / 985 / 1282 / 2000 further or on the new route, three stops more at 2173 (proceed of a segment, a cell the segment does not have), every word and stop equal (was (567619, 2, '2212,31e9', 707537)); F4 twenty-ninth: +7 pokes with the twenty-ninth's pimf changes (not traced to one), the same words and stops, every word equal (was 707530); F4 twenty-eighth: segment 61000 runs 798 -> 882 (set_marked_value's REFx arms), +884 words, a stop at 31e9, every word equal (was (566735, 1, '2212', 706964)); F4 twenty-third: segment 516267 to its limit (new_instruction's 1ead mirrored as value_to_tag on MDR1), 67565 / 69924 on through 34a1's shared walk, 1282 / 2023 unchanged (cut at 65fe, before scsi_command: the same pin with them stopping at 1333 / 593 and at 3122 / 2382, OBSERVED), every word equal (was (460538, 1, '2212', 579212)); F4 twenty-second: S_OTHER_ROW_MRP carries 2442 (segment 67565 to the limit) and the new arms run the segments further: +226498 words, +266653 pokes, the 2442 stop gone, every word and stop equal (was (234040, 2, '2212,2442', 312559));   # F4 twenty-first: the segments run further (decision 31, 610b's copy, the new arms; 1282 / 2000 past 610b), +95730 words, +181487 pokes, every word and stop equal (was 138310, 131072); F4 twentieth: segment 2980 runs past new_vector's suspension (decision 25), its 4e8b stop gone, +137 words, +17 pokes, every word and stop equal (was 138173, 3, '2212,2442,4e8b', 131055); F4 nineteenth: the segments run further (f_CopyStringMRB in 1282 / 2000, the 4001-cell record in 455, +3 in 0 / 74 / 185), +26952 words, the same stops, every word equal (was (111221, 3, '2212,2442,4e8b', 126347)); F4 eighteenth (decision 25): 4d82 runs on (EM2 1, the frames, 572e / 0e02 / 0e10), +18684 words, the segments' suspensions reach 4e8b (a builtin table entry the segment does not lay: blttbl's words are not in the fam group), every word and stop equal (was (92537, 5, '2212,2442,4d82', 120991));   # F4 seventeenth: the 30c1 stop runs on (cv_* readings, collect_vector's long body freed), +4611 words, every word and stop equal (was (87926, 5, '2212,2442,30c1,4d82', 116807));   # F4 sixteenth: +2075 words, every word and stop equal, pokes unchanged; six segments (09, 11, 16, 17, 19, 21) meet 0841, whose alf_equal is now decided (ALF_EQUAL_WORDS, mirrored as wAlfEqual), so their held words run on (INFERENCE: not separated by a run) (was 85851);   # owner decision 18: 3364 mirrored (na_refill_w1d), two segment stops there run on, every word equal (was (85530, 7, .., 3364, ..)); F4 fifteenth: segments cut at 65fe instead of 3439, every word and stop equal (was 84108 words, 116645); F4 fourteenth: 3 pokes fewer, cause not examined (was 116648);   # F4 eleventh: BLT_RULES on in f4_count.start, so 61000's 4e8a stop is gone and segments 0, 60, 185 run to the packet event (was (80395, 8, '2212,2442,30c1,3364,4d82,4e8a', 112184));   # F4 eighth: + f4_seg.00, the pool init 6342 (220 words) on its copy of the boot state; F4 seventh: segments 0, 74, 185 past 4c08, played up to 3439 (CUTS_PINNED; was (77246, 11, '2212,2442,30c1,3364,4c08,4d82,4e8a', 110195))
}
# distinct microaddresses the Bluespec PU executed in lockstep (every run
# but the sweep; equal to pu_coverage.COVERAGE_PINNED since check_pu and
# u2_append are replayed, U3e first item)
BSV_COVERAGE_PINNED = dict(img2_run=4038, psi_run=0)   # MC-F4 (2026-12-30, segment 17429 runs 33 -> 526 in f4_seg): 4038 (was 4037); F5 third batch (2026-12-20, the cut at 65fe lifted): 4037 (was 3526); F4 thirty-third (2026-12-19): 3526 (was 3483); F4 twenty-eighth (f4_seg 61000 further, 0e09 / 293d): 3483 (was 3481); F4 twenty-third (34a1's goto, the suspensions, f4_seg further): 3481 (was 3398); F4 twenty-second (f4_seg past 2442): 3398 (was 3369);   # F4 twenty-first (f4_seg runs further: 610b's copy, the new pimf arms; f4_boot still cut at 65fe): 3369 (was 3319);   # F4 nineteenth (f4_seg: string_operation's copy, the 4001-cell record, segment 455 past new_string; f4_boot is still cut at 65fe, so the FEP words are not played): 3319;   # F4 eighteenth (the suspension 4d80-4ef4 and the woken D-codes in f4_seg): 3270;   # F4 seventeenth (the f4_seg segments past 30c1 and the merger MHOOK arm): 3182; F4 sixteenth (11f8 in pkt, 0841 alf_equal in the segments): 3039; owner decision 18 (3364 etc.): 3011; F4 fifteenth (the cut 3439 -> 65fe: read_atom on, scsi_command to its zero word): 3010; F4 fourteenth (apply 1aa6-1ad4, 32d2, f4_boot to 3439): 2790; F4 thirteenth (%supply_resource's 789-word proceed on f4_boot): 2750; F4 twelfth (the packet event arm, add_shoen_resource, %supply_resource to 1021): 2713; F4 eleventh (start_shoen to its end, BLT on in f4_count's segments): 2428; F4 tenth (boot/0 to 44, start_shoen's held words to 1464): 2324; F4 ninth (boot/0 to 33 past create_shoen): 2274; F4 eighth (create_shoen 423 words on boot/0, the SCSI pool init, scsi_command to 46be): 2250; F4 seventh (the slit arms, put_vector, the counted run to 3439): 2026; merged with F4 sixth (21 segments, the MHOOK projection): 1986; F5 second batch merged with F4 fifth: 1945; F5 second batch (the pkt probes): 1893; F4 fifth milestone (17 segments, S_TAG_MAR2): 1776; F5 on F4's fourth milestone (13 segments): 1724; F5 first batch: 1623 (na_run, f4_count, f4_boot, f4_seg; not sweep_on); Follow firmware (2026-12-07): 1220, u3e stops at 475, the old boot run second; F3 (C) past 4828: 1187, START's 2056-2061 clears (with 2099-209e, 209b); PROBE 202: 1170, halt's 0ef0-0efb (9 words); F3 (C), past 1152: syspsi 0 (1152 no longer reaches the trap entry 6c07); F3 (C) continued: 1161 / 6, the first syspsi words (1152 switch_on_non_vector's unbound arm, 6c07 .. 6c81; psi_run 0 before); 1098 before F3 (C) continued, 1078 before F3 (C) enqueue_goal_with_priority, 1084 before the F1 close (pu_coverage.py: the copying arm lost, the reuse arm gained), 1079 before U3e step 21, 1058 before U3e step 20, 1026 before U3e step 19, 985 before U3e step 18, 914 before U3e step 17, 890 before U3e step 16, 876 before U3e step 15, 871 before U3e step 14, 851 before U3e step 13, 837 before the merger replacement, 793 before step 12, 596 before ALF 2, 609 before U3e step 4, 635 before step 5, 643 before step 6, 698 before step 7, 708 before step 8, 747 before step 9, 771 before step 10, 781 before step 11

# script ops ([63:56]); [55:48] index, [47:44] kind, [43:40] aux,
# [39:32] tag, [31:0] value
OP = dict(END=0, RESET=1, R=2, W=3, A=4, WR=5, MEMA=6, MEMV=7, COND=8, CC=9, TDAR=0xa,
          FLAG=0xb, ALF=0xc, IR=0xd, STKCLR=0xe, STKPUSH=0xf, CYC=0x10, EXEC=0x11,
          SREG=0x12, MODE=0x13, ALFP=0x14, LOADMEM=0x15)

# --- F5 (docs/pu_fast_plan.md, decision 2): the word-scoped readings a
# HARNESS puts into pu.py's word sets (they are inert in pu.py itself).
# bsv/PimKl1PuWords.bsv holds, per mirrored set, the words pu.py starts
# with ('base') and the words each harness adds, by group:
#   blt  u3e_blttbl.apply_blttbl (decision 8, BLT_RULES)            MODE bit 0
#   fam  f4_count.apply_families: the F3 families' runners and F4's
#        own readings (apply_f4), as the counted run applies them    MODE bit 1
#   pkt  u3e_packet.admitted() (F3 (C) past 4828, the probes)        MODE bit 2
# The file is GENERATED (`u4_lockstep.py words`) from those harnesses, and
# `record` checks it is current (`words --check` in its own process: the
# families cannot be taken out once applied).  The Bluespec PU's reading
# of each set is hand-written in PimKl1Pu.bsv; the word lists are data.
# The bench's MODE register says which groups are on: before each held
# word the recorder pokes the groups whose words ALL stand in pu.py's sets
# (none: off; some but not all: Bad), so the gate follows the harness.
MIRROR = (('GSET_SHIFT_WORDS', 'wShift'), ('SHIFT_LOW5_WORDS', 'wShiftLow5'),
          ('CND1_WORDS', 'wCnd1'), ('J1_CNDF_WORDS', 'wJ1Cndf'),
          ('JMPF8_FAMA_WORDS', 'wJmpf8Fama'), ('JMPF8_CTS_WORDS', 'wJmpf8Cts'),
          ('MULTIWAY_JR_WORDS', 'wMultiwayJr'), ('SPECIAL_DST_WORDS', 'wSpecialDst'),
          ('SPECIAL_DST_WRBF_WORDS', 'wSpecialDstWrbf'), ('PRIOR_WORDS', 'wPrior'),
          ('PULL_WRBF_WORDS', 'wPullWrbf'), ('ADF3_WORDS', 'wAdf3'),
          ('S2_IMM_WRBF_WORDS', 'wS2ImmWrbf'), ('IR_S2_WORDS', 'wIrS2'),
          ('IR_S2_WRBF_WORDS', 'wIrS2Wrbf'), ('RFAR_LOW_WORDS', 'wRfarLow'),
          ('SUB_WITH_ONE_WORDS', 'wSub1'), ('ALU_CONST_EM1_SHARED_WORDS', 'wConstEm1Shared'),
          ('ALU_CONST_EM2_SHARED_WORDS', 'wConstEm2Shared'), ('MCF_EM1_CONST_WORDS', 'wMcfEm1Const'),
          ('CANCEL_KEEP_MAR2_WORDS', 'wKeepMar2'), ('CANCEL_KEEP_MDR2_WORDS', 'wKeepMdr2'),
          ('LONG_EM1_FREE_W_WORDS', 'wLongEm1FreeW'), ('TAG_TO_VALUE_WORDS', 'wTagToValue'),
          ('TTV_STAMP_WORDS', 'wTtvStamp'), ('DR_SEL_WRBF_WORDS', 'wDrSelWrbf'),
          ('MCF_30_SR_WORDS', 'wMcf30Sr'), ('JMPF8_TAG0_WORDS', 'wJmpf8Tag0'),
          # F4 tenth milestone: 3363 (f4_count 'pop32_plain', as 3346) and
          # 2c05 ('ss_old_tdar', as 3d8a)
          ('TGIF3_S1_PLAIN_WORDS', 'wTgif3S1Plain'), ('CASE_OLD_TDAR_WORDS', 'wCaseOldTdar'),
          # F4 eleventh milestone (decision 14 item 4): the end's drop of the
          # pending frames (the recorder models it: no STKCLR poke), and
          # start_shoen's 147d / 147f value_to_tag, 46db's select 0
          ('END_PENDING_FRAMES', 'wEndPending'), ('VALUE_TO_TAG_WORDS', 'wValueToTag'),
          ('DR_PREV_ALU_WORDS', 'wDrPrevAlu'),
          # F4 twelfth milestone: the packet type dispatch's five-bit JR
          # (4848), and the end that discards the calls (2548, synth_float's
          # family (F): no STKCLR poke for it any more)
          ('MULTIWAY_JR5_WORDS', 'wMultiwayJr5'), ('END_DROPS_MSTK_WORDS', 'wEndDropsMstk'),
          # and alf_overflow's words (2528 was hard-wired in the bench;
          # add_shoen_resource's 1329, %supply_resource's 101f)
          ('ALF_OVF_WORDS', 'wAlfOvf'),
          # F4 thirteenth milestone: %supply_resource's 1020 alf_less_zero
          # (f4_count 'sr_lz': the sign XOR the latched overflow)
          ('ALF_LESS_ZERO_WORDS', 'wAlfLessZero'),
          # F4 fourteenth milestone: 32d2's WRBF-clear select d with EM1
          # under 10 read as R(10 | EM1) (f4_count 'smv_mhook_r19')
          ('SEL_D_LOW_R_WORDS', 'wSelDLowR'),
          # F4 fifteenth milestone: the cut at 3439 lifted: family (G)'s
          # dereference set-up word (3439, EM1 2f, every row) and 34a1's imm
          # row (code 0), so f4_count / f4_boot / the segments play on
          ('DEREF_SETUP_WORDS', 'wDerefSetup'), ('DEREF_IMM_WORDS', 'wDerefImm'),
          # and scsi_command's 6051 (ALF 3 EM2 34, [mrb_on, -]: synth_scsi
          # FAMD2_MRB_OP_WORDS), the next word the lifted runs met
          ('ALU_EM2_MRB_OP_WORDS', 'wMrbOp'),
          # F4 sixteenth milestone: the uni_v body's 0841 alf_equal on
          # 0802's latch (f4_count 'uv_alf_equal'); the segments meet it
          ('ALF_EQUAL_WORDS', 'wAlfEqual'),
          # F4 twenty-third milestone: 34a1's JMPF 8 read as 'goto if cond'
          # past the dereference set-up (f4_count 'rv_shared_jmpf8')
          ('JMPF8_SETUP_GOTO_WORDS', 'wJmpf8SetupGoto'),
          # F4 thirty-third milestone: the packet term tables' six-bit JR
          # (4477, 4043), CNDF 1 on a word that does not add (34c8-34d1),
          # CCF 1b's write of an ECR cell
          ('MULTIWAY_JR6_WORDS', 'wMultiwayJr6'), ('CND1_NOADD_WORDS', 'wCnd1NoAdd'),
          ('ECR_WRITE_WORDS', 'wEcrWrite'),
          # F5 third batch (2026-12-20): scsi_command's zero word 65fe run as
          # a no-operation, the misc-unit words 1edc-1ede, the timer's upper
          # cell (2156), and the words whose case_branch takes a set-up held
          # over other words (0e36 / 354a were hard-wired here; 0d94)
          ('ZERO_NOP_WORDS', 'wZeroNop'), ('MISC_NOP_WORDS', 'wMiscNop'),
          ('TIMER_HIGH_WORDS', 'wTimerHigh'), ('TDAR_HELD_WORDS', 'wTdarHeld'))
MODE_GROUPS = ('blt', 'fam', 'pkt')           # MODE bit k = group k
WORDS_BSV = os.path.join(HERE, '..', '..', 'bsv', 'PimKl1PuWords.bsv')


def pu_sets():
    return {n: set(getattr(PU, n)) for n, _f in MIRROR}


def harness_words():
    """{set: {group: words}}: pu.py's own words ('base') and each
    harness's additions, measured by applying the harnesses in turn (in a
    process of its own: apply_families is for good)."""
    import u3e_blttbl
    import u3e_packet
    out = {n: {'base': set(w)} for n, w in pu_sets().items()}

    def add(g, before):
        for n, w in pu_sets().items():
            out[n][g] = w - before[n]
    b = pu_sets()
    u3e_blttbl.apply_blttbl(on=True)
    add('blt', b)
    u3e_blttbl.apply_blttbl(on=False)
    with u3e_packet.admitted():
        add('pkt', b)
    import f4_count
    f4_count.apply_families()
    add('fam', b)
    if pu_sets() == b:
        raise Bad('apply_families added nothing')
    return out


def gen_words():
    hw = harness_words()
    ln = ['// GENERATED by ref/pu/u4_lockstep.py words (do not edit; `record` checks it):',
          '// the word scopes of the readings the Bluespec PU mirrors, one function per',
          '// pu.py word set: the words pu.py starts with (base) and the words each',
          '// harness adds (F5, docs/pu_fast_plan.md decision 2), on only while the',
          '// bench\'s MODE says the harness has them in (u4_lockstep.py MIRROR):',
          '//   bit 0 blt  u3e_blttbl.apply_blttbl (decision 8, BLT_RULES)',
          '//   bit 1 fam  f4_count.apply_families (the F3 families, F4\'s apply_f4)',
          '//   bit 2 pkt  u3e_packet.admitted (F3 (C) past 4828, the probes)',
          '//   bit 3      synth_float\'s exsw01 / exsw02 flags (no words here; PimKl1Pu.bsv)',
          'package PimKl1PuWords;', '', 'typedef Bit#(4) Rdg;', '']
    for n, fn in MIRROR:
        ln.append('// pu.%s' % n)
        ln.append('function Bool %s(Rdg m, Bit#(16) u);' % fn)
        terms = []
        for g in ('base',) + MODE_GROUPS:
            ws = sorted(hw[n][g])
            lst = ', '.join("'h%04x" % w for w in ws) if ws else None
            ln.append('  Bool %s = %s;  // @ %s %s' % (
                g, 'case (u) %s: True; default: False; endcase' % lst if lst else 'False', n, g))
            terms.append(g if g == 'base' else "(m[%d] == 1 && %s)" % (MODE_GROUPS.index(g), g))
        ln.append('  return %s;' % ' || '.join(terms))
        ln.append('endfunction')
        ln.append('')
    ln.append('endpackage')
    return '\n'.join(ln) + '\n'


def parse_words():
    """{set: {group: words}} from bsv/PimKl1PuWords.bsv"""
    import re
    out = {}
    for m in re.finditer(r"Bool (\w+) = (?:case \(u\) (.*?): True; default: False; endcase|False);"
                         r"  // @ (\w+) (\w+)", open(WORDS_BSV).read()):
        ws = {int(w.strip()[2:], 16) for w in m.group(2).split(',')} if m.group(2) else set()
        out.setdefault(m.group(3), {})[m.group(4)] = ws
    return out


_MODE = {'sig': None, 'mode': 0, 'pairs': None}


def mode_of():
    """The MODE bits: group k on when all its words stand in pu.py's sets."""
    if _MODE['pairs'] is None:
        w = parse_words()
        # a word two groups share (F4 eighth: create_shoen's 1f63 / 1f78 /
        # 1fc5 are the packet path's too, the same reading) is on in the
        # bench when either bit is: a group's bit is judged on its own words
        _MODE['pairs'] = [[(getattr(PU, n), x) for n in w for x in w[n].get(g, ())
                           if not any(x in w[n].get(o, ()) for o in MODE_GROUPS if o != g)]
                          for g in MODE_GROUPS]
    sets = [getattr(PU, n) for n, _f in MIRROR]
    sig = tuple(len(s) for s in sets)
    if sig != _MODE['sig']:
        m = 0
        for k, pairs in enumerate(_MODE['pairs']):
            n = sum(1 for s, x in pairs if x in s)
            if pairs and n == len(pairs):
                m |= 1 << k
            elif n:
                raise Bad('reading group %s partly in pu.py\'s sets (%d of %d words)'
                          % (MODE_GROUPS[k], n, len(pairs)))
        _MODE['sig'], _MODE['mode'] = sig, m
    # bit 3 (F4 eleventh): synth_float's exsw01 flag ops and condition
    # (FAMF_FLAG_OPS / _CONDS), in pu.py's tables or not; exsw02 comes with
    # them there (and with u3e_packet's pkt group)
    import synth_float
    on = [k in PU.MCF_SUB_FLAGS for k, (n, _v) in synth_float.FAMF_FLAG_OPS.items() if n == 'exsw01'] \
        + [PU.FLAG_CONDS.get(k) == 'exsw01' for k in synth_float.FAMF_FLAG_CONDS if k == 0x16]
    if any(on) and not all(on):
        raise Bad('synth_float flags partly in pu.py\'s tables')
    return _MODE['mode'] | (8 if all(on) else 0)
# U3e twelfth step: the special registers a harness writes (u3_goals.SREG_OURS),
# poked by rassy's number (the bench holds istr only)
SREG_POKE = {'istr': 34, 'jr': 16}     # F5: jr (EM1 10), a copied PU's
# U3e fourteenth step: dpt_ir (pu.RULES['sc2_dpt_ir']), the cell after the
# instruction the harness put in IR, poked as special register 63 (OURS number)
SREG_DPT = 63
OP_NAME = dict((v, 'MEM' if k == 'MEMA' else k) for k, v in OP.items())
K_NONE, K_VAL, K_POISON, K_STALE, K_UNKNOWN = 0, 1, 2, 3, 4
WR_CODE = {PU.XR: 1, 'YR': 2, PU.MDR1: 4, PU.MDR2: 5, PU.MAR1: 6, PU.MAR2: 7}
WR_NAME = {PU.XR: 'XR', 'YR': 'YR', PU.MDR1: 'MDR1', PU.MDR2: 'MDR2', PU.MAR1: 'MAR1',
           PU.MAR2: 'MAR2'}
WR_ORDER = (PU.XR, 'YR', PU.MDR1, PU.MDR2, PU.MAR1, PU.MAR2)
# the flags the PU holds, by id (the bench's numbering; sorted by name)
FLAGS = sorted(set(PU.FLAG_CONDS.values()) | {n for n, _ in PU.MCF_FLAG_OPS.values()}
               | {n for d in PU.SUSP_FLAG_OPS.values() for n, _ in d.values()}
               | {n for n, _ in PU.MCF_SUB_FLAGS.values()})
# F5: exsw02 (u3e_packet.PACKET_MCF_FLAGS / PACKET_FLAG_CONDS, put in pu.py
# only while a packet probe runs) after the sorted ones: the bench's 14
FLAGS += [n for n in ('exsw02',) if n not in FLAGS]
# F4 eleventh milestone: exsw01 (synth_float.FAMF_FLAG_OPS / _CONDS, put in
# pu.py by apply_families: the fam group) at the bench's 15
FLAGS += [n for n in ('exsw01',) if n not in FLAGS]
# F5 third batch: GMI (synth_scsi FAMD3_GMI_EM1, 60c7; the fam group) at 16
FLAGS += [n for n in ('GMI',) if n not in FLAGS]
FLAG_ID = {n: i for i, n in enumerate(FLAGS)}
# pu.TIMER_HIGH is a key outside the 32-bit space (main memory's cell 3a, where
# 3a itself is the ECR file's); the bench's memory holds it at this address (OURS)
BENCH_TIMER_HIGH = 0xffff003a


def bench_addr(a):
    return BENCH_TIMER_HIGH if a == PU.TIMER_HIGH else a


# pu.py's Unmodelled messages -> the Bluespec PU's stop-reason bit
# (PimKl1Pu.bsv Stop, PimKl1PuTb.bsv stopW).  A STOP matches when the
# upc is the same and ref's reason is among the bits the PU set; a
# message with no row here FAILs.  First match wins.
REASONS = [
    (r'micro_pc outside the control store', 1), (r'illegal-instruction trap', 2),
    (r'zero microinstruction', 3), (r'DBGF set', 4), (r'[0-9a-f]{4}: DR(:| read)', 5),
    (r'SC2F [23] \(dpt_ir(_pull)?\)', 6),
    (r'select d \(WRBF\) with EM1', 20), (r'select d \(WRBF clear\) with EM1', 21),
    (r'select c \(\+\+ rfar\) read with RFAR unset', 23),
    (r'read of A[0-9a-f]+ \(\+\+ rfar\), never set', 25),
    (r'read of [RWA][0-9a-f]+, never set', 26), (r'SC2F 1: no instruction in IR', 28),
    (r'SC2F e with EM2', 29), (r'SD1F and SD2F load one register', 30),
    (r'ALU constant: EM1 and EM2 both in use', 31),
    (r'ALU input from a read of memory never written', 32), (r'ALU input never set', 33),
    (r'MRB \w+ with a TGIF stamp', 34), (r'ALU operation ', 35),
    (r'ALF 2 special operation', 36),
    (r'case_tag_setup in a JMPF', 40), (r'case_tag_setup on ', 41), (r'no set_alf latch', 42), (r'alf_overflow on a latch', 42),
    (r'lc condition with R03', 43), (r'dereference set-up with no ALU input', 44),
    (r'dereference set-up on a value the harness', 45),
    (r'dereference set-up EM1 .* takes the', 46), (r'flag \w+, value not given', 47),
    (r'TGT column or condition UNKNOWN', 48), (r'CNDF 1 \(condition not known\)', 50),
    (r'CNDF [0-9a-f] \(condition not known\)', 49),
    (r'CNDF [9bd] with no ALU input', 51), (r'CNDF 5 with no ALU operation', 52),
    (r'CNDF 7 EM1 [0-9a-f]+ with no ALU operation', 53), (r'\(lt\) without a subtract', 54),
    (r'CNDF 7 EM1 29 with no ALU input', 55), (r'\(overflow\) without an add', 56),
    (r'CNDF 7 EM1 [0-9a-f]+ \(condition UNKNOWN\)', 57),
    (r'CNDF [0-9a-f] with no S1-bus value', 58), (r'CNDF f with no ALU input', 59),
    (r'S2 ir: no instruction in IR', 28), (r'DSTF e EM1 [0-9a-f]+: special register not named', 68),
    (r'MCF 30 with R01 unset', 69),
    (r'ADF 3$', 60), (r'ADF and a bus load one register', 61),
    (r'DSTF c \(\+\+ rfar\) with RFAR unset', 62), (r'MCF set_alf with no ALU', 64),
    (r'MCF -- lc with R03', 65), (r'MCF with EM1', 66), (r'MCF 20 with R02', 67),
    (r'CCF [0-9a-f]+ \(rassy .*\): not modelled', 70), (r'CCF: MAR[12] never set', 71),
    (r'CCF: MAR[12] holds a value the harness does not know', 72),
    (r'CCF: write of ', 74), (r'read data and a load meet', 75),
    (r'JMPF 2 case_branch without a set-up', 80), (r'JMPF 2 case_branch base', 81),
    (r'JMPF [89df] conditional (goto|call) with no usable condition', 82),
    (r'JMPF [0-9a-f] \(bit 26 with this kind not decided\)', 83),
    (r'JMPF 1 EM 7fff', 84),
    (r'JMPF [0-9a-f] conditional (with no condition|tests)', 85),
    (r'JMPF 3 case_branch without a set-up in the word before', 86),
    (r'JMPF 3 (case_branch base .* overlaps|TGT byte)', 87),
    (r'JMPF 1 EM bit 2: multiway', 88), (r'JMPF 1 goto jr with no JR value', 88), (r'JMPF 1 \w+\? ', 89),
    (r'JMPF 1 \w+ with EM bit 0', 90), (r'conditional \w+ \(not decided\)', 91),
    (r'return with an empty micro stack', 92), (r'\+\+ rfar read twice', 94),
    (r'select 0 \(DR_PREV_ALU_WORDS\)', 5),
]


def reason_bit(msg):
    import re
    for rx, b in REASONS:
        if re.search(rx, msg):
            return b
    return None


def stop_match(e, g):
    """ref's 'X upc message' against the bench's 'X upc #n text; ...'."""
    if g[:2] != 'X ' or e.split()[1] != g.split()[1]:
        return False
    b = reason_bit(e[7:])
    bits = set(int(t[1:]) for t in g.split() if t[:1] == '#' and t[1:].isdigit())
    return b is not None and b in bits


class Bad(Exception):
    pass


def kind(v):
    if v is None:
        return K_NONE, 0, 0
    if v is PU.POISON:
        return K_POISON, 0, 0
    if v is PU.STALE:
        return K_STALE, 0, 0
    if v is PU.UNKNOWN:
        return K_UNKNOWN, 0, 0
    if isinstance(v, PU._Poison):       # a marker a plain copy.deepcopy duplicated (F5's copies)
        return {'POISON': K_POISON, 'STALE': K_STALE, 'UNKNOWN': K_UNKNOWN}[v.name], 0, 0
    t, x = v
    if not (0 <= t < 256 and 0 <= x <= M32):
        raise Bad('value %r outside 8 + 32 bits' % (v,))
    return K_VAL, t, x


def word(op, idx=0, k=0, aux=0, tag=0, val=0):
    return OP[op] << 56 | (idx & 255) << 48 | (k & 15) << 44 | (aux & 15) << 40 \
        | (tag & 255) << 32 | (val & M32)


def vword(op, idx, v, aux=0):
    k, t, x = kind(v)
    return word(op, idx, k, aux, t, x)


# --- canonical text, the same for ref's record and the bench's line
def fv(v):
    if v is None:
        return '-'
    if v is PU.POISON:
        return 'P'
    if v is PU.STALE:
        return 'S'
    if v is PU.UNKNOWN:
        return 'U'
    return '%02x:%08x' % (v[0], v[1] & M32)


def fcond(c):
    if c is None:
        return '-'
    if c is PU.POISON:
        return 'P'
    if c is PU.STALE:
        return 'S'
    if c is True or c is False:
        return '1' if c else '0'
    raise Bad('COND %r' % (c,))


def fcc(cc):
    return '-' if cc is None else ('S' if cc == 'S' else '%d' % cc)


def falf(a):
    if a is None:
        return '-'
    if a is PU.POISON:
        return 'P'
    x, y, v = a
    vv = 'S' if v is PU.STALE else ('-' if v is None else '%08x' % (v & M32))
    return '(%s,%s,%s)' % (fv(x), fv(y), vv)


def canon(c):
    rd = ' '.join('%s=%s' % (n, fv(v)) for n, v in c['reg_reads'])
    wr = ' '.join('%s=%s' % (WR_NAME[r], fv(c['wr'][r])) for r in WR_ORDER if r in c['wr'])
    rg = ' '.join('%s%02x=%s' % (f, n, fv(v)) for (f, n), v in c['reg_writes'])
    mr = ' '.join('%08x=%s' % (bench_addr(a), fv(v)) for a, v in c['mem_reads'])
    mw = ' '.join('%08x=%s' % (a, fv(v)) for a, v in c['mem_writes'])
    td = c['tdar']
    tdar = '-' if td is None else '%s/%02x' % ('S' if td[0] == 'S' else '%d' % td[0], td[1])
    fl = ' '.join('%s=%d' % (n, bool(v)) for n, v in sorted((c.get('flags') or {}).items()))
    nxt = c['next']
    return ('W %d %04x r[%s] w[%s] g[%s] mr[%s] mw[%s] c=%s cc=%s t=%s m=%s f[%s] a=%s p=%s o=%d n=%s'
            % (c['cycle'], c['micro_pc'], rd, wr, rg, mr, mw, fcond(c['cond']), fcc(c['cond_cycle']),
               tdar, '-' if c['mcf'] is None else '%02x' % c['mcf'], fl, falf(c.get('alf')),
               '-' if c['push'] is None else '%04x' % c['push'], bool(c['pop']),
               '-' if nxt is None else '%04x' % (nxt & 0xffff)))


# --- the recorder
def snap(p):
    return dict(r=dict(p.r), w=dict(p.w), an=dict(p.an), wr=dict(p.wr), cond=p.cond,
                cc=p.cond_cycle, tdar=p.tdar, flags=dict(p.flags), alf=p.alf, ir=p.ir,
                c8=p.ir_c8, mstk=list(p.mstk), ntr=len(p.trace),
                sreg=dict((n, p.sreg[n]) for n in SREG_POKE if n in p.sreg),
                dpt=None if p.pc is None else p.mem.get((p.pc + 1) & 0xffffffff),
                mode=mode_of())


class JDict(dict):
    """A dict that notes the keys set or removed (the memory's journal)."""

    def __init__(self, *a, **k):
        dict.__init__(self, *a, **k)
        self.dirty = set()

    def __setitem__(self, k, v):
        self.dirty.add(k)
        dict.__setitem__(self, k, v)

    def __delitem__(self, k):
        self.dirty.add(k)
        dict.__delitem__(self, k)

    def update(self, *a, **k):
        d = dict(*a, **k)
        self.dirty.update(d)
        dict.update(self, d)

    def pop(self, k, *d):
        self.dirty.add(k)
        return dict.pop(self, k, *d)

    def setdefault(self, k, v=None):
        self.dirty.add(k)
        return dict.setdefault(self, k, v)

    def clear(self):
        self.dirty.update(self)
        dict.clear(self)

    def popitem(self):
        k, v = dict.popitem(self)
        self.dirty.add(k)
        return k, v


def adopt(m):
    """F5: a memory the harness put in a copied PU before its first word
    (f4_segments.project: its own cells over a shared View of the
    projection and pimm.py's image and heap) -> the same memory, journaled,
    every cell it holds dirty (a poke)."""
    import f4_segments as FS
    if not isinstance(m, FS.Mem):
        raise Bad('the harness replaced PU.mem with a %s' % type(m).__name__)
    v = m.view
    j = JMem(v)
    dict.update(j, dict.items(m))
    keys = set(dict.keys(m))
    keys.update(a for a, c in v.proj.items() if c is not FS.ABSENT and c is not None)
    keys.update(a for a in dict.keys(v.pm)
                if FS.LOAD <= a < v.img_hi or v.heap_lo <= a < v.heap_hi)
    j.dirty = {a for a in keys if j.get(a) is not None}
    return j


def _jmem():
    import f4_segments as FS

    class JMem(FS.Mem):
        """f4_segments.Mem with JDict's journal"""
        __setitem__, __delitem__, update, pop = (JDict.__setitem__, JDict.__delitem__,
                                                  JDict.update, JDict.pop)
        setdefault, clear, popitem = JDict.setdefault, JDict.clear, JDict.popitem
    return JMem


def JMem(view):
    if _JMEM[0] is None:
        _JMEM[0] = _jmem()
    return _JMEM[0](view)


_JMEM = [None]


class Rec:
    def __init__(self, p, label):
        self.label = label
        self.base = snap(p)
        self.base['mode'] = 0   # the bench's RESET: the first word pokes the groups on (F5)
        self.words = []         # the script after RESET
        self.expect = []        # canonical lines and STOP lines
        self.pokes = 0          # pokes between held words (the harness's)
        self.init = 0           # pokes before the first word (initial state)
        self.kinds = {}         # the pokes between held words, by kind
        self.errs = []          # words ref/pu fails on with a Python error (not played)
        self.next = None        # the previous committed word's next
        self.mem = p.mem

    def pokes_for(self, p):
        b, s = self.base, snap(p)
        out = []
        for f, op in (('r', 'R'), ('w', 'W'), ('an', 'A')):
            for n in sorted(set(b[f]) | set(s[f])):
                if b[f].get(n) != s[f].get(n) or (n in b[f]) != (n in s[f]):
                    if not 0 <= n < (64 if f == 'an' else 32):
                        raise Bad('%s index %r' % (f, n))
                    out.append(vword(op, n, s[f].get(n)))
        for r in WR_ORDER:
            if b['wr'].get(r) != s['wr'].get(r):
                out.append(vword('WR', WR_CODE[r], s['wr'].get(r)))
        if b['cond'] != s['cond'] or type(b['cond']) != type(s['cond']):
            c = s['cond']
            k = K_NONE if c is None else K_POISON if c is PU.POISON else \
                K_STALE if c is PU.STALE else K_VAL
            if k == K_VAL and c is not True and c is not False:
                raise Bad('harness COND %r' % (c,))
            out.append(word('COND', k=k, val=int(bool(c)) if k == K_VAL else 0))
        if b['cc'] != s['cc']:
            cc = s['cc']
            out.append(word('CC', aux=0 if cc is None else (1 if cc == 'S' else 2),
                            val=cc if isinstance(cc, int) else 0))
        if b['tdar'] != s['tdar']:
            t = s['tdar']
            out.append(word('TDAR') if t is None else
                       word('TDAR', k=1 if t[0] == 'S' else 2, tag=t[1],
                            val=0 if t[0] == 'S' else t[0]))
        for n in sorted(set(b['flags']) | set(s['flags'])):
            if (n in b['flags']) != (n in s['flags']) or b['flags'].get(n) != s['flags'].get(n):
                if n not in FLAG_ID:
                    raise Bad('flag %s' % n)
                v = s['flags'].get(n)
                if v is not None and v not in (True, False, 0, 1):
                    raise Bad('flag %s = %r' % (n, v))
                out.append(word('FLAG', FLAG_ID[n], K_NONE if n not in s['flags'] else K_VAL,
                                val=int(bool(v))))
        if b['alf'] != s['alf']:
            a = s['alf']
            if a is None:
                out.append(word('ALF'))
            elif isinstance(a, PU._Poison):
                if a.name != 'POISON':
                    raise Bad('alf latch %r' % (a,))
                out.append(word('ALFP', 3))
            else:               # F5: a copied PU's latch (a, b, the result)
                x, y, v = a
                out += [vword('ALFP', 0, x), vword('ALFP', 1, y),
                        vword('ALFP', 2, v if v is None or isinstance(v, PU._Poison) else (0, v & M32))]
        for n in sorted(SREG_POKE):
            if b['sreg'].get(n) != s['sreg'].get(n):
                out.append(vword('SREG', SREG_POKE[n], s['sreg'].get(n)))
        if b.get('dpt') != s.get('dpt'):
            out.append(vword('SREG', SREG_DPT, s.get('dpt')))
        if b.get('mode', 0) != s['mode']:
            out.append(word('MODE', val=s['mode']))
        if b['ir'] != s['ir'] or b['c8'] != s['c8']:
            out.append(vword('IR', 0, s['ir'], aux=int(bool(s['c8']))))
        if b['mstk'] != s['mstk']:
            out.append(word('STKCLR'))
            for e in s['mstk']:
                out.append(word('STKPUSH', val=e & 0xffff))
        if b['ntr'] != s['ntr']:
            out.append(word('CYC', val=s['ntr']))
        if p.mem is not self.mem:
            raise Bad('the harness replaced PU.mem')
        for a in sorted(p.mem.dirty):
            if a != PU.TIMER_HIGH and not 0 <= a <= M32:
                raise Bad('memory address %r' % (a,))
            out += [word('MEMA', val=bench_addr(a)), vword('MEMV', 0, p.mem.get(a))]
        p.mem.dirty.clear()
        return out


RECS = []
LABEL = ['?']
OUTER = [None]          # F5: a label u3_goals.run's own naming yields to ('-': not played)
COPY_LABEL = [None]     # F5: the label of a PU copy made now (None: not played)
FRESH = [None]          # a fresh PU's snapshot (the bench's RESET state)


def uncommitted(p, r):
    """ref evaluated a word and did not commit it (check_pu's step
    contract: evaluate twice, commit the first; its case_branch landings:
    evaluate only).  The bench commits every EXEC, so its line is expected
    here, and the next pokes restore ref's state: the base becomes the
    state the bench holds after that commit."""
    c = r.pending
    r.pending = None
    r.expect.append(canon(c))
    b = snap(p)
    b['wr'].update(c['wr'])
    for (f, n), v in c['reg_writes']:
        b[{'W': 'w', 'A': 'an', 'R': 'r'}[f]][n] = v
    b['cond'], b['cc'], b['tdar'] = c['cond'], c['cond_cycle'], c['tdar']
    b['flags'].update(c.get('flags') or {})
    if 'alf' in c:
        b['alf'] = c['alf']
    if c['push'] is not None:
        b['mstk'].append(c['push'])
    if c['pop']:
        b['mstk'].pop()
    b['ntr'] += 1
    for a, _d in c['mem_writes']:
        p.mem.dirty.add(a)              # the bench wrote it: poke ref's value back
    r.base = b
    r.next = c['next']


def finish(r):
    """A run whose last word was evaluated and not committed."""
    if getattr(r, 'pending', None) is not None:
        r.expect.append(canon(r.pending))
        r.pending = None


# F4 seventh milestone (2026-12-09): readings ref/pu holds that the Bluespec
# PU does not mirror yet (the F5 catch-up, docs/pu_fast_plan.md decision 2;
# bsv/*.bsv is not edited outside it).  A recorded run is played up to the
# word before the first that uses one; the rest of that run is not played
# (Rec.cut, printed by record and kept in cuts.txt).  The uses:
#   deref_setup  pu.DEREF_SETUP_WORDS (F3 family (G), synth_data: 3439, read_atom's
#                set-up with CNDF 7 EM1 2f outside JMPF 0); PimKl1Pu.bsv sets
#                TDAR only for JMPF 0 EM1 2d
#   deref_imm    pu.DEREF_IMM_WORDS (F4 seventh: 34a1's imm row, read_variable on a
#                VECTo element); PimKl1Pu.bsv stops there ('imm row: read, not run')
#   zero_nop     pu.ZERO_NOP_WORDS (F4 ninth: 65fe, the zero word scsi_command's
#                FEP hand-off returns to, run as a no-operation); PimKl1Pu.bsv
#                stops on every zero word (sb(3)).
# F4 fifteenth milestone: deref_setup and deref_imm are mirrored (wDerefSetup,
# wDerefImm; and 6051's MRB op, wMrbOp), so the runs once cut at 3439
# (instruction 369, read_atom) now play on to zero_nop's 65fe (boot0 377,
# scsi_command's FEP hand-off): f4_count, f4_boot, f4_seg.01 / .02 / .04.
BSV_UNMIRRORED = ()     # F5 third batch: zero_nop mirrored (wZeroNop).  F4 fifteenth: deref_setup / deref_imm mirrored (wDerefSetup, wDerefImm)
# the runs cut, OBSERVED 2026-12-09: label -> (upc, use)
# F4 eighth: the copies renumbered by one (f4_seg.00 is now the pool init)
# F5 third batch (2026-12-20): none is cut any more (were seven, all at 65fe)
CUTS_PINNED = {}


def install():
    oinit, oeval, ocommit = PU.PU.__init__, PU.PU.evaluate, PU.PU.commit
    odc = PU.PU.__deepcopy__
    odref = PU.PU.deref_code

    def dref(self, upc, x):
        code = odref(self, upc, x)
        if 'deref_setup' in BSV_UNMIRRORED and upc in PU.DEREF_SETUP_WORDS:
            self._bsv_cut = 'deref_setup'
        elif 'deref_imm' in BSV_UNMIRRORED and upc in PU.DEREF_IMM_WORDS \
                and code == PU.DEREF_CODE['imm']:
            self._bsv_cut = 'deref_imm'
        return code

    def init(self, *a, **k):
        oinit(self, *a, **k)
        self.mem = JDict(self.mem)
        self._ls = Rec(self, LABEL[0])
        if FRESH[0] is None:
            FRESH[0] = copy.deepcopy(self._ls.base)
        if LABEL[0] != '-':             # '-': a harness's PU not played (F5)
            RECS.append(self._ls)

    def dcopy(self, memo):
        # F5: a copy of a PU (copy.deepcopy: f4_segments' projection,
        # u3e_blttbl's new_atom run) skips __init__.  Under COPY_LABEL it is
        # a run of its own: the bench starts it from RESET, so its base is a
        # fresh PU's and every state field, every memory cell, is a poke.
        # Otherwise it runs unrecorded (a detached Rec, as before F5).
        ls = getattr(self, '_ls', None)
        if ls is not None:
            memo[id(ls)] = None         # never copy the recorder (its script)
        q = odc(self, memo)
        q.mem = JDict(q.mem)
        if COPY_LABEL[0]:
            q.mem.dirty = set(dict.keys(q.mem))
            r = Rec(q, COPY_LABEL[0])
            r.base = copy.deepcopy(FRESH[0])
            RECS.append(r)
        else:
            r = Rec(q, '-')
        q._ls = r
        return q

    def evaluate(self, upc):
        r = self._ls
        if getattr(r, 'cut', None):
            return oeval(self, upc)     # BSV_UNMIRRORED: the rest of the run not played
        self._bsv_cut = None
        if 'zero_nop' in BSV_UNMIRRORED and upc in PU.ZERO_NOP_WORDS:
            self._bsv_cut = 'zero_nop'
        if getattr(r, 'pending', None) is not None:
            uncommitted(self, r)
        undo = (len(r.words), len(r.expect), r.pokes, r.init, dict(r.kinds))
        if self.mem is not r.mem and not r.words and r.label != '-':
            self.mem = r.mem = adopt(self.mem)      # F5: a projection's memory, before any word
        pk = r.pokes_for(self)
        items = [w for w in pk if w >> 56 != OP['MEMV']]     # a cell is MEMA + MEMV
        if r.words:
            r.pokes += len(items)
            for w in items:
                k = OP_NAME[w >> 56]
                r.kinds[k] = r.kinds.get(k, 0) + 1
        else:
            r.init += len(items)
        r.words += pk
        r.words.append(word('EXEC', aux=int(upc == r.next), val=upc & 0xffff))
        r.base = snap(self)

        def cut():
            del r.words[undo[0]:]
            del r.expect[undo[1]:]
            r.pokes, r.init, r.kinds = undo[2], undo[3], undo[4]
            r.cut = (upc & 0xffff, self._bsv_cut)
            r.pending = None
        try:
            c = oeval(self, upc)
        except PU.Unmodelled as e:
            if self._bsv_cut and r.label != '-':
                cut()
                raise
            r.expect.append('X %04x %s' % (upc & 0xffff, e))
            r.next = None
            raise
        except Exception as e:
            # ref/pu itself fails (a Python error, not a stop: the sweep's
            # synthetic state only): the word is not played
            r.words.pop()
            r.errs.append('%04x %s: %s' % (upc & 0xffff, type(e).__name__, e))
            r.next = None
            raise
        if self._bsv_cut and r.label != '-':
            cut()
            return c
        r.pending = c
        return c

    def commit(self, c):
        nxt = ocommit(self, c)
        r = self._ls
        if getattr(r, 'cut', None):
            return nxt
        pend = getattr(r, 'pending', None)
        if c is not pend and (pend is None or canon(c) != canon(pend)):
            raise Bad('a commit of a record this evaluate did not make')
        r.pending = None
        line = canon(c)
        drop = c['next'] is None and self.mstk and (
            all(f in PU.END_PENDING_FRAMES for f in self.mstk)
            or c['micro_pc'] in PU.END_DROPS_MSTK_WORDS)
        if drop:
            # pu.run drops them after this end (END_PENDING_FRAMES, or an
            # END_DROPS_MSTK_WORDS end); the bench's end drops them too
            # (wEndPending / wEndDropsMstk) and says so: o=2
            line = line.replace(' o=0 n=-', ' o=2 n=-')
        r.expect.append(line)
        r.next = c['next']
        self.mem.dirty.clear()          # the commit's writes are the PU's own
        r.base = snap(self)
        if drop:
            r.base['mstk'] = []         # no STKCLR poke for them
        return nxt

    PU.PU.__init__, PU.PU.evaluate, PU.PU.commit = init, evaluate, commit
    PU.PU.__deepcopy__ = dcopy
    PU.PU.deref_code = dref


def record():
    install()
    import u3_goals as U3
    orun = U3.run

    def run(verbose=False, entry=None, prog=None):
        if OUTER[0]:
            was, LABEL[0] = LABEL[0], OUTER[0]
            try:
                return orun(verbose, entry, prog)
            finally:
                LABEL[0] = was      # F5: a harness that runs several (u3e_packet.state) stays '-'
        LABEL[0] = (prog or 'append2') + ('_short' if U3.CRR_SHORT[0] is not None else '')
        if LABEL[0] == 'ipl' and 'ipl' not in U3.START_FULL_PROGS:
            LABEL[0] = 'ipl_old_order'      # u3e_ipl's second run, the old boot
        if U3.COLD_ECR:
            LABEL[0] = 'ecr_probe'          # crr_proceed with the cold start's 2038
        if entry == U3.PMPF_SET_ENTRY:
            LABEL[0] = 'append2_pmpf_set'   # entered at 2003 (2022 set_PMPF)
        try:
            return orun(verbose, entry, prog)
        finally:
            LABEL[0] = '?'
    U3.run = run
    # MC-OPEN-1 (2026-12-30): u3_goals' ECR fill and the short run's cold
    # start are not mirrored in the bench (u3_goals.ECR_ON): the script as before
    U3.ECR_ON[0] = False
    with contextlib.redirect_stdout(io.StringIO()):
        U3.main(['u3_goals.py'])
    U3.ECR_ON[0] = True
    sweep()
    # check_pu's cases and u2_append's runs (U3e first item): one PU per
    # case, each its own RESET, labelled GROUP.k and pinned as a group
    import check_pu
    import u2_append
    for mod in (check_pu, u2_append):
        LABEL[0] = mod.__name__
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                mod.main([mod.__name__])
            except SystemExit:
                pass
        LABEL[0] = '?'
    import u3e_ipl                      # U3e: the IPL's stream (its run is labelled 'ipl')
    oside = u3e_ipl.end_word_case

    def side():
        LABEL[0] = 'ipl_end_word'       # U3e fifth step: put_constant's end word
        try:
            return oside()
        finally:
            LABEL[0] = '?'
    u3e_ipl.end_word_case = side
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            u3e_ipl.main(['u3e_ipl.py'])
    finally:
        u3e_ipl.end_word_case = oside
    record_f5()
    k = {}
    for r in RECS:
        finish(r)
        if r.label in GROUPS:
            k[r.label] = k.get(r.label, 0) + 1
            r.label = '%s.%02d' % (r.label, k[r.label] - 1)
    got = tuple(dict.fromkeys(group(r.label) for r in RECS))
    if got != RUNS:
        raise Bad('PU instances %s, expected one per run %s' % (got, RUNS))
    if len(RECS) > 255:
        raise Bad('%d PU instances: the RESET index is 8 bits' % len(RECS))
    return RECS


def words_check():
    """bsv/PimKl1PuWords.bsv against the harnesses (its own process)"""
    import subprocess
    r = subprocess.run([sys.executable, os.path.abspath(__file__), 'words', '--check'],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if r.returncode:
        raise Bad('bsv/PimKl1PuWords.bsv is not current: %s' % r.stdout.strip()[-400:])


# f4_boot's run is the first F5_BOOT_LIMIT instructions, all of them played
# (since F5's third batch; it was cut at scsi_command's zero word before).
# The rest of the boot, 200 million instructions, is f5_segments.py's and
# f5_machine.py's
F5_BOOT_LIMIT = 10000


def record_f5():
    """F5's runs (2026-12-08): each harness-filled reading on a real run.
      na_run    decision 8's new_atom at u3e 475 (u3e_blttbl.run_new_atom,
                BLT_RULES and the OURS 32d2 / 3d2 cells; a copy of the
                state at 475, every cell a poke), families off;
      sweep_on  the sweep again with every mirrored group's words in
                pu.py's sets (MODE 7; the reading groups on the whole WCS;
                pkt through u3e_packet.admitted, with its flag exsw02);
      pkt       u3e_packet.PROBES (F5 second batch), each probe's copy of
                u3e's state at 1157 a run (every cell an initial poke),
                checked against u3e_packet.PINNED;
      f4_count  the counted run on held ipl:boot0/0 (f4_count.run, all
                families applied: from here on for good), the u3e boot
                that starts it included;
      f4_boot   the same on ipl:boot/0 (0da3's ADF 3);
      f4_seg    f4_segments' pinned segments (SEG_PINNED), one projected
                copy each (MODE-STARTED states, every cell a poke).
    ref/pu's own outcome of each is checked against its harness's pin, so
    a recorder failure swallowed by a harness (f4_segments catches every
    exception as a segment stop) cannot pass as a short run."""
    words_check()
    import u3e_blttbl as BT
    OUTER[0] = '-'
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            q0, upc = BT._at_475()
    finally:
        OUTER[0] = None
    COPY_LABEL[0] = 'na_run'
    try:
        got = BT.run_new_atom(q0, upc, BT.blt_ours_default())
    finally:
        COPY_LABEL[0] = None
    if got != BT.NA_PINNED:
        raise Bad('na_run: ref/pu %r, u3e_blttbl.NA_PINNED %r' % (got[:2], BT.NA_PINNED[:2]))
    w = parse_words()
    on = [(getattr(PU, n), x) for n in w for g in MODE_GROUPS[:2] for x in w[n].get(g, ())
          if x not in getattr(PU, n)]
    import u3e_packet as PK
    import synth_data
    for st, x in on:
        if isinstance(st, dict):    # F4 fifteenth: DEREF_SETUP_WORDS (upc -> EM1)
            st[x] = synth_data.FAMG_DEREF_WORDS[x]
        else:
            st.add(x)
    try:
        with PK.admitted():         # the pkt group, its flag exsw02 and FLAG_CONDS 17 too
            sweep('sweep_on')
    finally:
        for st, x in on:
            if isinstance(st, dict):
                st.pop(x, None)
            else:
                st.discard(x)
    # the packet probes (u3e_packet.PROBES, each a copy of u3e's state at 1157
    # with the pkt group admitted); the state is made first, unrecorded
    OUTER[0], LABEL[0] = '-', '-'
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            PK.state()
    finally:
        OUTER[0], LABEL[0] = None, '?'
    for name in sorted(PK.PROBES):
        COPY_LABEL[0] = 'pkt'
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                got = PK.probe(name)[:3]
        finally:
            COPY_LABEL[0] = None
        if got != PK.PINNED[name]:
            raise Bad('pkt %s: ref/pu %r, u3e_packet.PINNED %r' % (name, got[:2], PK.PINNED[name][:2]))
    import f4_count as F4
    with contextlib.redirect_stdout(io.StringIO()):
        F4.apply_families()
    for name, pred, pin in (('f4_count', F4.BOOT0_ENTRY, F4.F4_PINNED),
                            ('f4_boot', F4.BOOT_ENTRY, F4.F4_BOOT_PINNED)):
        OUTER[0] = name
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                out = F4.run(pred, order=False, **({'limit': F5_BOOT_LIMIT} if name == 'f4_boot' else {}))
        finally:
            OUTER[0] = None
        got = F4.summary(out)
        if name == 'f4_boot':
            # the prefix only (F5_BOOT_LIMIT): no stop before the limit
            if got['matched'] != F5_BOOT_LIMIT or got['stop'] is not None and got['stop'][0] != 'limit':
                raise Bad('%s: ref/pu %r, want %d instructions without a stop' % (name, got, F5_BOOT_LIMIT))
            continue
        keys = ('matched', 'words', 'kinds', 'stop', 'end_diff')
        if [got[k] for k in keys] != [pin[k] for k in keys]:
            raise Bad('%s: ref/pu %r, pinned %r' % (name, got, pin))
    import f4_segments as FS
    OUTER[0], COPY_LABEL[0] = '-', 'f4_seg'
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            res, _s, _n = FS.sweep(sorted(FS.SEG_PINNED), quiet=True)
    finally:
        OUTER[0], COPY_LABEL[0] = None, None
    got = {r['want']: (r['start'], r['matched'], r['cls'], r['who'], r['kind']) for r in res}
    if got != FS.SEG_PINNED:
        raise Bad('f4_seg: ref/pu %r, pinned %r' % (got, FS.SEG_PINNED))


def group(label):
    return label.split('.')[0]


def sweep_state(p):
    """The sweep's synthetic state (OURS): every register, work register,
    An, IR and flag set to a distinct value, COND and TDAR the S stage's,
    one return address on the micro stack."""
    for n in range(32):
        p.r[n] = ((5 * n + 3) & 63, 0x10 + n)     # R06 (rfar) under the bench's 64 An
        p.w[n] = ((7 * n + 1) & 63, 0x80 + n)
    for n in range(64):
        p.an[n] = ((3 * n + 2) & 63, 0x100 + n)
    for k, (t, v) in zip(WR_ORDER, ((0x04, 0x11), (0x06, 0x12), (0x02, 0x13), (0x08, 0x14),
                                    (0x00, 0x20), (0x06, 0x30))):
        p.wr[k] = (t, v)
    p.ir = (0x23, 0x7b010203)
    for f in FLAGS:
        p.flags[f] = False
    p.cond, p.cond_cycle = True, 'S'
    p.tdar = ('S', 4)
    p.mstk[:] = [0x100]


def sweep(label='sweep'):
    """Every non-zero word of the WCS once, from sweep_state, the state
    restored after each (the restores are pokes): the Bluespec PU must
    form the same record or stop at the same words as ref/pu, so its
    whitelist is checked on the 97 % of the store no pinned run reaches."""
    LABEL[0] = label
    p = PU.PU()
    sweep_state(p)
    for upc, x in enumerate(p.img):
        if not x or upc == PU.TRAP_ILLEGAL:
            continue
        n0 = len(p.cycles)
        try:
            p.step(upc)
        except Exception:
            pass
        for c in p.cycles[n0:]:
            for a, _v in c['mem_writes']:
                del p.mem[a]
        sweep_state(p)
    LABEL[0] = '?'


def write(d):
    os.makedirs(d, exist_ok=True)
    import pu_store
    import pu_sysinit
    st = pu_store.stores()
    with open(os.path.join(d, 'wcs.hex'), 'w') as f:
        for x in st.kl1_wcs:
            f.write('%016x\n' % (x or 0))
    tgt = pu_sysinit.tgt(st, PU.TGT_KL1)
    with open(os.path.join(d, 'tgt.hex'), 'w') as f:
        for col in range(8):
            for t in range(64):
                f.write('%02x\n' % tgt[col][t])
    recs = record()
    ws = []
    for i, r in enumerate(recs):
        ws.append(word('RESET', i))
        ws += r.words
        with open(os.path.join(d, r.label + '.ref'), 'w') as f:
            f.write('\n'.join(r.expect) + '\n')
    ws.append(word('END'))
    with open(os.path.join(d, 'runs.txt'), 'w') as f:
        f.write('\n'.join(r.label for r in recs) + '\n')
    with open(os.path.join(d, 'script.hex'), 'w') as f:
        for w in ws:
            f.write('%016x\n' % w)
    with open(os.path.join(d, 'pokes.txt'), 'w') as f:
        for r in recs:
            f.write('%s %d %d %s\n' % (r.label, r.init, r.pokes, ','.join(
                '%s:%d' % kv for kv in sorted(r.kinds.items()))))
    print('recorded %d runs, %d script words, %s' % (len(recs), len(ws),
          ', '.join('%s %d words %d pokes' % (r.label, sum(1 for e in r.expect if e[0] == 'W'),
                                              r.pokes) for r in recs)))
    print('(pokes: script words between held words; initial-state words apart)')
    with open(os.path.join(d, 'cuts.txt'), 'w') as f:
        for r in recs:
            if getattr(r, 'cut', None):
                f.write('%s %04x %s\n' % (r.label, r.cut[0], r.cut[1]))
                print('cut %s at %04x (%s: BSV_UNMIRRORED, the rest not played)'
                      % (r.label, r.cut[0], r.cut[1]))
    for r in recs:
        if r.errs:
            print('%s: %d words not played (ref/pu raises a Python error): %s'
                  % (r.label, len(r.errs), '; '.join(r.errs[:5])))


def compare(d, simout):
    labels = open(os.path.join(d, 'runs.txt')).read().split()
    runs, cur = {}, None
    with open(simout) as f:
        for ln in f:
            ln = ln.rstrip('\n')
            if ln.startswith('RUN '):
                cur = labels[int(ln.split()[1])]
                runs[cur] = []
            elif cur and ln[:2] in ('W ', 'X '):
                runs[cur].append(ln)
    pokes = {}
    for ln in open(os.path.join(d, 'pokes.txt')):
        f = ln.split()
        pokes[f[0]] = (int(f[2]), f[3] if len(f) > 3 else '')
    bad = 0
    cuts = {}
    if os.path.exists(os.path.join(d, 'cuts.txt')):
        for ln in open(os.path.join(d, 'cuts.txt')):
            f = ln.split()
            cuts[f[0]] = (f[1], f[2])
    if cuts != CUTS_PINNED:
        bad += 1
        print('FAIL lockstep cuts (BSV_UNMIRRORED) moved: %s, pinned %s' % (cuts, CUTS_PINNED))
    else:
        print('lockstep cuts (BSV_UNMIRRORED, the rest of the run not played): %s'
              % (', '.join('%s at %s (%s)' % (k, a, b) for k, (a, b) in sorted(cuts.items()))
                 or 'none'))
    ex = set()
    tot = {}                    # group -> [words, stops, stop upcs, pokes, kinds, instances, failed]
    for name in labels:
        ref = open(os.path.join(d, name + '.ref')).read().split('\n')[:-1]
        got = runs.get(name, [])
        stops, why = [], None
        for k, e in enumerate(ref):
            g = got[k] if k < len(got) else '(nothing)'
            if e[:2] == 'X ' and stop_match(e, g):
                stops.append((e.split()[1], e[7:], g[7:]))
                continue
            if e != g:
                why = (k, e, g)
                break
            if group(name) not in SWEEPS:
                ex.add(int(e.split()[2], 16))
        if why is None and len(got) > len(ref):
            why = (len(ref), '(end of ref)', got[len(ref)])
        t = tot.setdefault(group(name), [0, 0, [], 0, {}, 0, 0])
        t[0] += sum(1 for e in ref if e[:2] == 'W ')
        t[1] += sum(1 for e in ref if e[:2] == 'X ')
        t[2] += stops
        t[3] += pokes[name][0]
        for kv in pokes[name][1].split(','):
            if kv:
                kk, vv = kv.split(':')
                t[4][kk] = t[4].get(kk, 0) + int(vv)
        t[5] += 1
        if why:
            t[6] += 1
            bad += 1
            print('FAIL lockstep %s: line %d of %d differs (word %s)\n  ref %s\n  bsv %s'
                  % (name, why[0] + 1, len(ref), why[1].split()[2] if why[1][:2] == 'W ' else
                     why[1][2:6], why[1][:300], why[2][:300]))
    for name in RUNS:
        words, nstops, stops, npk, kinds, ninst, failed = tot.get(name, [0, 0, [], 0, {}, 0, 0])
        if failed:
            continue
        upcs = sorted(set(st[0] for st in stops))
        # a run: the upc of its last stop; a group: every stop's upc
        got_pin = (words, nstops, (','.join(upcs) or None) if name in GROUPS
                   else stops[-1][0] if stops else None, npk)
        print('lockstep %-17s %5d words, %d stop%s matched%s; %d pokes (%s)%s'
              % (name, words, nstops, '' if nstops == 1 else 's',
                 ' at %s (ref: %s; bsv: %s)' % stops[-1] if len(stops) == 1 else
                 ' at %s' % (', '.join(upcs) if name in GROUPS else stops[-1][0]) if stops
                 else '', npk,
                 ','.join('%s:%d' % kv for kv in sorted(kinds.items())),
                 '; %d PU instances' % ninst if name in GROUPS else ''))
        if PINNED.get(name) != got_pin:
            bad += 1
            print('FAIL lockstep %s moved: %s, pinned %s' % (name, got_pin, PINNED.get(name)))
    cov = dict(img2_run=len([u for u in ex if u < 0x6800]),
               psi_run=len([u for u in ex if u >= 0x6800]))
    print('Bluespec PU in lockstep on the pinned runs: image 2: %d distinct words executed,'
          ' syspsi: %d'
          % (cov['img2_run'], cov['psi_run']))
    if not bad and cov != BSV_COVERAGE_PINNED:
        bad += 1
        print('FAIL lockstep coverage moved: %s, pinned %s' % (cov, BSV_COVERAGE_PINNED))
    print('lockstep: %s' % ('PASS (%d runs, every word and stop matched)' % len(RUNS)
                            if not bad else 'FAIL (%d)' % bad))
    return bad


# Fault injections into a PRIVATE COPY of the Bluespec PU (the sources in
# bsv/ are never touched): name -> (file, old text, new text).  OBSERVED
# results are in the module docstring.
INJECT = {
    # SC2F 8-c: rotate by 4k instead of rassy's 8k
    'sc2_rotate_4k': ('PimKl1Pu.bsv', "return ror32(v, {k, 3'b0});",
                      "return ror32(v, {1'b0, k, 2'b0});"),
    # CNDF 5 (the ALU result is zero) inverted
    'cnd5_inverted': ('PimKl1Pu.bsv', 'c = cvOf(al.v.v == 0);', 'c = cvOf(al.v.v != 0);'),
    # JMPF a / b taken on a false COND (CJUMP_TAKEN_ON reversed for a, b)
    'cjump_ab_reversed': ('PimKl1Pu.bsv', "Bool on = jf == 'hb || jf == 'ha;",
                          "Bool on = !(jf == 'hb || jf == 'ha);"),
    # case_tag_setup's TGT column k instead of 7 - k
    'cts_column_k': ('PimKl1Pu.bsv', "Bit#(3) col = 7 - truncate((em1 - 'h30) >> 1);",
                     "Bit#(3) col = truncate((em1 - 'h30) >> 1);"),
    # the stop path: CNDF 1 (undecided) forms False instead of stopping
    'cnd1_no_stop': ('PimKl1Pu.bsv', 'else if (cnd == 1) s = s | sb(50);',
                     'else if (cnd == 1) c = CFalse;'),
    # U3e second step: every ALF 2 word stops (the first step's reading)
    'alf2_all_stop': ('PimKl1Pu.bsv', "if (!one || em2 == 0 || em2 == 8 || em2 > 15) s = s | sb(36);",
                      "if (True) s = s | sb(36);"),
    # ALF 2 EM2 9 read as EM2 b (s16 of the high half, not the low)
    'alf2_em2_9_high': ('PimKl1Pu.bsv', "Bit#(32) v = extIr(av, em2[3:0]);",
                        "Bit#(32) v = extIr(av, em2[3:0] == 9 ? 4'hb : em2[3:0]);"),
    # JMPF 8 with CNDF c not a goto (the U3e word 4c34)
    'jmpf8_cndfc_off': ('PimKl1Pu.bsv', "cnd == 'hb || cnd == 'hc || cnd == 'hf", "cnd == 'hb || cnd == 'hf"),
    # select d (WRBF clear) without its upper bound EM1 <= 1f
    'wsel_d_no_upper': ('PimKl1Pu.bsv', "fEM1(x) < 'h10 || fEM1(x) > 'h1f || (em1OtherField(x)",
                        "fEM1(x) < 'h10 || (em1OtherField(x)"),
    # U3e fourteenth step: SC2F 2 reads IR, not dpt_ir (the second cell)
    'dpt_ir_as_ir': ('PimKl1Pu.bsv', "        v = dptIr;\n", "        v = ir;\n"),
    # alf_sign inverted (cond on the set_alf latch's bit 31)
    'alf_sign_inverted': ('PimKl1Pu.bsv', "cvOf(la.v.v[31] == 1)", "cvOf(la.v.v[31] == 0)"),
    # U3e fifteenth step: SC2F 3 does not pull the second cell into IR
    'dpt_ir_pull_kept': ('PimKl1Pu.bsv', "      if (fSC2(xw) == 3 && (!fWRB(xw) || wPullWrbf(rdg, upc))) ir <= dptIr;",
                         "      if (False) ir <= dptIr;"),
    # JMPF 2's TDAR four bits again (the old check)
    'jmpf2_tdar4_bsv': ('PimKl1Pu.bsv', "(base[4:0] & tdarN.b[4:0]) != 0 || tdarN.b > 31",
                        "(base[3:0] & tdarN.b[3:0]) != 0 || tdarN.b > 15"),
    # U3e sixteenth step: 26f1 (the hash's b << 1) not a shift_left word
    'hash_shl_bsv': ('PimKl1PuWords.bsv', "'h26f1, ", ""),
    # U3e twentieth step: 1da3's goto jr one row off, and jr from 1da2's own
    # ALU result (pu.MULTIWAY_JR_WORDS, SPECIAL_DST_PREV_ALU)
    'mul_jr_plus1_bsv': ('PimKl1Pu.bsv', ": zeroExtend(jr.v[3:0]));",
                         ": zeroExtend(jr.v[3:0] + 1));"),
    'mul_jr_same_bsv': ('PimKl1Pu.bsv', "jr <= aluRes.k != KNone ? aluRes : pvStale;",
                        "jr <= q.alu.k != KNone ? q.alu : pvStale;"),
    # F3 (C) continued: 4cc5 not a shift word (pu.SLIT_SHIFT_WORDS), and
    # MCF 02 sub 19 setting the slit flag instead of clearing it (reset_slit_check)
    'slit_shl_bsv': ('PimKl1PuWords.bsv', "'h4cc5, ", ""),
    'reset_slit_bsv': ('PimKl1Pu.bsv', "flagw = tagged Valid tuple2(fSlit, me1 == 'h0a);",
                       "flagw = tagged Valid tuple2(fSlit, True);"),
    # PROBE 202 (2026-12-06): halt's 0ef5 not a shift word (pu.HALT_SHIFT_WORDS)
    'halt_shl_bsv': ('PimKl1PuWords.bsv', "'h0ef5, ", ""),
    # F5 first batch (2026-12-08): each harness-filled reading broken in the
    # Bluespec mirror (OBSERVED in the module docstring)
    'f5_blt_gate_on': ('PimKl1Pu.bsv', "cnd == 1 && wCnd1(rdg, upc)", "cnd == 1 && wCnd1(rdg | 1, upc)"),
    'f5_fam_gate_on': ('PimKl1Pu.bsv', "12: if (wShift(rdg, upc))", "12: if (wShift(rdg | 2, upc))"),
    'f5_ir_s2_untagged': ('PimKl1Pu.bsv', "        v = ir;\n        o.reads = addRd(o.reads, tagged Valid RdE { n: NIR",
                          "        v = pv(0, ir.v);\n        o.reads = addRd(o.reads, tagged Valid RdE { n: NIR"),
    'f5_cnd1_add_inverted': ('PimKl1Pu.bsv', "cvOf(sum[32] == 1)", "cvOf(sum[32] == 0)"),
    'f5_sub1_plain': ('PimKl1Pu.bsv', "v = av - bv - 1;", "v = av - bv;"),
    'f5_rfar_low_off': ('PimKl1Pu.bsv', "wRfarLow(rdg, upc) ? (rf.v & 255) : rf.v", "rf.v"),
    'f5_keep_mdr2_off': ('PimKl1Pu.bsv', "!isValid(nw[wMDR2]) && !wKeepMdr2(rdg, upc)", "!isValid(nw[wMDR2])"),
    'f5_const_em2_off': ('PimKl1Pu.bsv', "em2Busy(x) && !wConstEm2Shared(rdg, upc)", "em2Busy(x)"),
    'f5_const_em1_off': ('PimKl1Pu.bsv', "\n          && !wConstEm1Shared(rdg, upc)) kErr", ") kErr"),
    'f5_prior_plus1': ('PimKl1Pu.bsv', "n = fromInteger(31 - i);", "n = fromInteger(32 - i);"),
    'f5_adf3_off': ('PimKl1Pu.bsv', "dst == 3 && wAdf3(rdg, upc)", "dst == 3 && wAdf3(0, upc)"),
    'f5_multiway_off': ('PimKl1Pu.bsv', "kind == 1 && em[2] == 1 && wMultiwayJr(rdg, upc)) begin",
                        "kind == 1 && em[2] == 1 && wMultiwayJr(0, upc)) begin"),
    'f5_pull_off': ('PimKl1Pu.bsv', "(!fWRB(xw) || wPullWrbf(rdg, upc))", "(!fWRB(xw) || wPullWrbf(0, upc))"),
    'f5_low5_off': ('PimKl1Pu.bsv', "(bb < 32 || wShiftLow5(rdg, upc))", "(bb < 32)"),
    # F5 second batch (2026-12-09): the packet group (u3e_packet.admitted)
    'f5_pkt_gate_on': ('PimKl1Pu.bsv', "cnd == 1 && wCnd1(rdg, upc)", "cnd == 1 && wCnd1(rdg | 4, upc)"),
    'f5_dr_sel_wrbf_off': ('PimKl1Pu.bsv', "|| wDrSelWrbf(rdg, upc))) begin", "|| wDrSelWrbf(0, upc))) begin"),
    'f5_mcf30_off': ('PimKl1Pu.bsv', "'h30: if (wMcf30Sr(rdg, upc)) begin", "'h30: if (wMcf30Sr(0, upc)) begin"),
    'f5_mcf30_plus2': ('PimKl1Pu.bsv', "pv(sr.tag, sr.v + 1)", "pv(sr.tag, sr.v + 2)"),
    'f5_tag0_off': ('PimKl1Pu.bsv', "|| wJmpf8Tag0(rdg, upc) ", "|| wJmpf8Tag0(0, upc) "),
    'f5_exsw02_set_inverted': ('PimKl1Pu.bsv', "tuple2(fExsw02, me1 == 'h0a)", "tuple2(fExsw02, me1 != 'h0a)"),
    'f5_exsw02_mcf_off': ('PimKl1Pu.bsv', "else if (sub == 'h17 && (rdg[2] == 1 || rdg[3] == 1)) begin", "else if (False) begin"),
    'f5_exsw02_cond_off': ('PimKl1Pu.bsv', "|| em1 == 'h17 && (rdg[2] == 1 || rdg[3] == 1) ||", "||"),
    'f5_exsw02_jmpf8_off': ('PimKl1Pu.bsv', "|| em1 == 'h17 && rdg[2] == 1))\n", "|| False))\n"),
    # F4 fifteenth milestone: the lifted cut's mirrors
    'f15_deref_setup_off': ('PimKl1Pu.bsv', "|| wDerefSetup(rdg, upc) && em1 == 'h2f))", "|| False))"),
    'f15_deref_imm_off': ('PimKl1Pu.bsv', "if (wDerefImm(rdg, upc) || wDerefSetup(rdg, upc)) code = 0;", "if (wDerefSetup(rdg, upc)) code = 0;"),
    'f15_mrb_op_off': ('PimKl1Pu.bsv', "else if (alf == 3 && wMrbOp(rdg, upc) &&", "else if (False &&"),
}


UNCAUGHT = {'wsel_d_no_upper', 'f5_const_em1_off', 'f5_low5_off', 'f5_exsw02_jmpf8_off'}


def inject(name):
    import shutil
    import subprocess
    import tempfile
    pim = os.path.join(HERE, '..', '..')
    f, old, new = INJECT[name]
    tmp = tempfile.mkdtemp(prefix='pu_inject_', dir=os.path.join(pim, 'build', 'pu'))
    src = os.path.join(tmp, 'src')
    os.makedirs(src)
    for fn in ('PimKl1Pu.bsv', 'PimKl1PuShow.bsv', 'PimKl1PuTb.bsv', 'PimKl1PuMem.c', 'PimKl1PuWords.bsv'):
        shutil.copy(os.path.join(pim, 'bsv', fn), src)
    text = open(os.path.join(src, f)).read()
    if text.count(old) != 1:
        raise Bad('injection %s: the text is not in %s once' % (name, f))
    open(os.path.join(src, f), 'w').write(text.replace(old, new))
    env = dict(os.environ, PU_LOCKSTEP_KEEP='1', PU_LOCKSTEP_SRC=src,
               PU_LOCKSTEP_OBJ=os.path.join(tmp, 'obj'))
    r = subprocess.run([os.path.join(pim, 'bsv', 'run_pu_lockstep.sh')], env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    lines = r.stdout.splitlines()
    fails = [ln for ln in lines if ln.startswith('FAIL')]
    shown = [ln for i, ln in enumerate(lines) if ln.startswith('FAIL') or
             (ln.startswith('  ') and i and (lines[i - 1].startswith('FAIL')
                                             or lines[i - 2].startswith('FAIL')))]
    shutil.rmtree(tmp)
    print('injection %s: %s' % (name, 'caught, %d run(s) FAIL' % len(fails) if fails
                                 else 'NOT caught'))
    for ln in shown:
        print('  ' + ln[:240])
    return 0 if bool(fails) != (name in UNCAUGHT) else 1


def main(argv):
    if argv[1] == 'inject':
        return max(inject(n) for n in (argv[2:] or sorted(INJECT)))
    if argv[1] == 'words':
        text = gen_words()
        if '--check' in argv:
            same = open(WORDS_BSV).read() == text
            print('bsv/PimKl1PuWords.bsv: %s' % ('current' if same else
                                                 'NOT current (u4_lockstep.py words)'))
            return 0 if same else 1
        open(WORDS_BSV, 'w').write(text)
        print('wrote bsv/PimKl1PuWords.bsv')
        return 0
    if argv[1] == 'record':
        write(argv[2])
        return 0
    if argv[1] == 'compare':
        bad = compare(argv[2], argv[3])
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
