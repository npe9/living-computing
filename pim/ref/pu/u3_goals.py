#!/usr/bin/env python3
"""U3, second and third steps and U3d's first: KL1 programs on ICOT's held microcode
(ref/pu/pu.py), started by the firmware's own boot words and run through
the firmware's own enqueue_goal and proceed, against ref/pimm/pimm.py at
every scheduler pick.

The program.  A driver clause, assembled here (OURS: the test's input,
three KL1-B cell kinds the IPL image uses, no micro-routine), enqueues two
goals of the IPL image's own append/3 (scsi_fep_module, cells 6644-6658,
the program of u2_append.py) and proceeds:

    driver(L1, M1, Z1, L2, M2, Z2):
        set_value 1,0   set_value 2,1   set_value 3,2   enqueue_goal 3, append/3
        set_value 1,3   set_value 2,4   set_value 3,5   enqueue_goal 3, append/3
        proceed

called as driver([a], [], Z1, [b], [], Z2).  On pimm.py: 1 + 2 + 2
reductions, 41 instructions; proceed picks append([b], [], Z2) (the
newest), then append([a], [], Z1), then finds the queue empty.

The boot (second step, 2026-11-27).  Before the driver, start's held words
write the scheduler state the program reads (the first step's INITIAL
stand-in, gone), in this order (boot(); 199 held words, pinned):
  - 2021, entry 2001's word: reset_PMPF (MCF EM1 02, EM2 1a; the cold
    start 2000 resets it at 2014 too, on a path that stops at 2007 here);
  - 204b-2052, start's heap top: R1f := the parameter 1a0 + 4a rounded up
    to 16 (u2_append, unchanged);
  - 3380 (2065's call in 2063's refill sequence): R1b's refill carves 8
    records of 16 cells from R1f, cell 0 the link (the first {VECT0x,
    next}, the others {REFo, next}: 3370's TGIF stamp, a held answer
    where the first step's seed had VECT0x throughout), the last nil;
    R1f += 80.  pu.RULES['alu_with_one'] decided here;
  - 209f-20a8, start's crr arm: R11 := {INTo, 36}; R16 := {INTo, 2} (20a0's
    S1 immediate EM2 = 2, pu.S1_IMM, moved to R16 at 20a1); COND := PMPF
    (209f) and 20a1's JMPF c ('goto if not cond', rassy) takes 20a6: R15 :=
    {INTo, 17}; W1f := 0 (20a8).  20a9-20c0 (parameter copies, R0e, R07)
    are read, not run: they read the cells b8 / ba, which nothing gives;
  - 20e7-210b (whole, 45 words): W1a := [a0]; R13 := {FPREC, record 0}
    and its 16 cells; [1a0 + 4f] := R13; R12 := {INTo, 0} (2102); R14 :=
    {HOOKo, record 1} (2104), the boot goal: cell 0 {GOAL, 0}, cell 12
    {COD, 34} (2106-2108's immediates EM3 2 + 50), 13 {INTo, 0}, 14 R13,
    15 nil (210a-210b, 209e); [[b6]] := R14 (the Goal Stack Entry Table
    entry for priority 0: INFERENCE);
  - 202d-2030: R10 := a third record off R1b (3349); 'end'.
So R13, R12, R14, R15, R16, W1f, R1b's list and R10 are firmware-written
(boot_check: the refill's first three records are R13, R14 and R10, the
other five stay on R1b, nil-ended).

R16 (rassy 'ccc') is settled by the boot: 2 = the queue's length (the
boot goal) + 1 (the goal about to run, the boot module's first goal, here
the driver).  Checked after the boot and after every enqueue_goal and
proceed (r16_check): R16 = length of R14's chain + 1 throughout.  The first
step's two readings (0, the queue length; 1, the live goals with an empty
queue) were both on an OURS start; the README's "20a0-20a1 gives 0" was
read before S1_IMM and is withdrawn.

What is still OURS, each item:
  - the boot's inputs: the entry (2001's reset of PMPF rather than 2003's
    set: the Pseudo PIM/m CSP prints "$GO/PIMos <Start Address> ... = 2000
    (Multi-PSI)", whose path resets it; the second run below takes 2003);
    the parameter cells 1a0 + 4a (pimm.py's heap pointer, as U2), a0
    (PARAM_A0) and b6 (GSEB, PIMM.PARAM's gseb (10 : 16'B800) written as
    area << 24 | address: the encoding is INFERENCE); start's instruction
    cell (START_CELL) and its operand a, A0 (STALE; no longer read since
    the third step: 20a1's SC2F a is the immediate b0); W1c (STALE, read by 3375;
    R0d until U3d, when select d with WRBF clear became W(EM1)); which calls of
    start run (2053's other refills and 2070 / 208e, 209f's tail, 20c2 are
    not run) and in what order;
  - the A stage: each instruction cell and its address from pimm.py's
    trace, in pimm.py's order (the firmware's R04 is compared at every
    branch, execute and dispatch);
  - the driver's arguments A0-A5 (the boot module is entered by
    execute_first_predicate, 2032, which passes none; read, not run);
  - the cell free lists R19 / R1a (check_pu.seed_lists) and memory:
    pimm.py's cells at the same addresses.

The walks (Prov.reads, pinned): at each pick, the R / W registers and
memory cells proceed's words read whose last writer is the harness: none
at any of the three picks (RESIDUAL_PINNED; the first step had R13 and
W1f).  Over the boot's words (R, W and A): A0, W1c (R0d before U3d), cells 1ea (1a0 + 4a),
a0 and b6 (BOOT_RESIDUAL_PINNED).  Over every other instruction (R04 and
pimm.py's cells declared apart): R19 and two of its seeded cells
(f2000000-1), and the cells 0, 123 and 124 (34a2, read_variable's pre-read
of an atomic element: the atoms' values taken as addresses, never
written, POISON, unused) (PROG_RESIDUAL_PINNED).

The third pick is not compared with pimm.py.  Under the two appends the
firmware's queue holds the boot goal where pimm.py's is empty, so
pimm.py's third proceed finds nothing (Q) while the firmware's dispatches
the boot goal: R04 = its cell 12 ({COD, 34}), R10 = {HOOKo, record 1}, R14
:= its link, nil; A0 / A1 its cells 1-2 (the arity-0 rule below).  It is
counted apart (out['boot_pick'], pinned 1): checked against the boot's own
writes only.  The empty arm 21b2 is not reached in this run any more (it
was the first step's third pick); u2_append's proceed side cases still
run it (the empty queue, crr 8).  Where a link or R14 is the boot record
and pimm.py's is 0 (the enqueue's cell 15, R14 after the second pick),
the compare takes that as the declared difference (same_link).

What runs held: every instruction's E stage, including the scheduler:
set_value writes the goal record R10 + x (3187); enqueue_goal (4c00-4c07)
stamps cell 0 {GOAL, n}, writes cells 12-15 ({COD, label}, R12, R13, the
old R14), links the record at the head of R14, pops a fresh record off
R1b into R10 and counts R16 up; proceed (216c-2224) pushes the finished
record on R1b, takes R14's head into R10, loads its code into R04 and its
arguments into A0.., and R14 := its link.

Compared, per instruction (pimm.py's trace split at its I lines):
  - set_value x, y: pimm.py's A line (argv[x]) against the firmware's
    cell R10 + x (the record being built: argv[k] IS cell k, INFERRED from
    3187's write; pseudo_pimm_microcode.md section 18); no other write;
  - enqueue_goal n: pimm.py's new goal record against the firmware's (the
    old R10): {GOAL, n}, the arguments (cells 1..n against pimm.py's), the
    code ({COD, label}), the link (cell 15 = the old R14, which must be
    the firmware record of pimm.py's previous rq, or the boot record for
    0); R14 := {HOOKo, record}; R10 := the popped record; no other cell
    written; R16 = queue + 1;
  - proceed: the PICK.  pimm.py's next goal (its G line) against the
    firmware's dispatch: R04 = {COD, its code}, R10 = {HOOKo, the record
    the firmware made for that goal}, A0.. = pimm.py's R lines, R14 = the
    record of pimm.py's rq after the pick (the boot record for 0); the
    only cell written is the finished record's cell 0 (pushed on R1b:
    declared, as u2_append's 'free'); R16 = queue + 1.  The boot goal's
    pick: above;
  - at each pick, provenance: R14 as proceed reads it, and every cell of
    the dispatched record proceed reads (0..n, 12-15), were last written
    by a held word of this run (not by the harness);
  - every other instruction: u2_append.compare and compare_next_pc (the
    U2 comparison, unchanged).

    python3 ref/pu/u3_goals.py [-v] [--inject NAME]

Exit 0 when every instruction executed matched, the furthest point, the
picks, the boot's word counts and the three walks are as pinned, and the
second run (entered at 2003: set_PMPF, 2022) stops where pinned: at 20a3,
the read of the reduction limit at 10 + start's operand a (STALE); and
(U3d) the programs 'suspend' and 'stream' are as pinned (SUSP_PINNED,
STREAM_PINNED and their residuals), stream's answer read from the
firmware's memory equal to pimm.py's; 1 otherwise.

Observed 2026-11-27 (U3 second session): the boot 199 held words; 41 of
41 instructions executed and matched, 173 held microinstructions; 3 picks,
2 compared with pimm.py and 1 the boot goal (firmware only), no mismatch;
no harness-written state read at any pick.
Injections (in-process, no file edited), observed (each alone; every
other check unchanged up to the first stop or FAIL).  Since the second
step a run that stops early also prints MOVED (its pins are not reached);
the observed point is the first STOP / FAIL line.
  reseed_r14         FAIL at 8 (the first pick): provenance, R14 last
                     written by the harness (nothing else differs)
  ccf_bits           STOP at 8, 2250 (cells 13 / 14 from MDR1: cell 14
                     is not R13, the other-parent call; the rule changed
                     after the boot)
  ccf_bits_boot      the same before the boot: STOP in the boot, 334e
                     (3349's pop read through the bit reading)
  jmpf8_goto_off     STOP at 3, 4c01 (changed after the boot)
  jmpf8_goto_off_boot  STOP in the boot, 3370 (the refill's JMPF 8)
  wsel_d_off         STOP at 3, 4c01 (W0d never set)
  execute_mdr1_stale STOP at 24 (the second pick), 216e (crr STALE)
  enq_head_mar1      STOP at 3, 4c00 (MAR2 never set)
  enq_label_mdr2     STOP at 3, 4c04 (STALE written)
  enq_label_plus1    FAIL at 3: cell 12 one past pimm.py's code
  pg_swap            FAIL at 8: R10 and R14 against pimm.py's pick
  free_undeclared    FAIL at 8 (the first pick): the freed record's cell
                     0 (the refill left {REFo, next} there, the push
                     writes {VECT0x, old R1b}; at 24 in the first step,
                     whose seed had VECT0x already)
  slit_pending       STOP at 3, 4c08 (the JMPF 8 goto taken; ALF shift)
  setv_addr_op       FAIL at 0: set_value's cell compare (R10 + 1 empty,
                     the cell written at R10 + 4)
  rec_poke           FAIL at 3: enqueue_goal's argument compare (cell 2
                     rewritten by the harness before the enqueue)
  rfar_off           FAIL at 8: the pick's A-register compare (A0, A2)
  re-homed as post-boot harness rewrites (were INITIAL edits):
  empty_int0         R14 := {INT, 0}: FAIL at the boot check (R14 not the
                     refill's second record)
  r16_zero           R16 := 0: FAIL at the boot check (R16 0, queue 1 + 1)
  crr_two            R15 := 2: STOP at 8 (the first pick), 217d (crr run
                     out: 217c forms PMPF, now given; 217d's JMPF d, a
                     conditional call, is not decided); 217c in the first
                     step
  new (second step):
  c_on_true          JMPF c taken on COND: the boot takes 20a2, STOP at
                     20a3 (as the second run)
  pmpf_cond_off      STOP in the boot, 209f (cond PMPF unknown)
  mcf_pmpf_off       STOP in the boot, 2021 (MCF EM1 02 raises)
  wide_mcf_off       STOP in the boot, 20a8 (SC2F b with MCF's EM1 07)
                     SUPERSEDED (rassy step): covered by sc2_imm_6bit
  with_one_plain     add_with_one as a + b: FAIL at the boot check (R10
                     STALE, R1b's list e00080b0 e00080c0 e00080cf 0: the
                     links one short)
  r13_harness        R13 rewritten (same value) after the boot: no STOP
                     or FAIL; MOVED, the pick walk R13 at all three picks
                     and the program walk R13 (residual pins)
  r16_plus1          R16 + 1 after the boot: FAIL at the boot check
  ccf_wait_raise     CCF 04 'wait' raises: STOP in the boot, 202f
  ecr_fill_off       (MC-OPEN-1, 2026-12-30, OBSERVED) the ECR probe's fill
                     left out: crr_proceed_short MOVED (a boot STOP at
                     203a); every other run unchanged
  ecr_short_off      (2026-12-30, OBSERVED) crr_proceed_short without the
                     cold start's 2038: MOVED back to 219f (289 words,
                     cell 10 in the residual); every other run unchanged
                     (2027-01-01: slice_short MOVED too, STOP at 219f)
  MC-RUN short runs (2027-01-01, OBSERVED; ecr_fill_off / ecr_short_off
  above now move slice_short too):
  slice_fw_off       slice_short back at its old stop, cell 201: slice_short
                     MOVED only
  runout_fill_off    2278 not read: slice_short and crr_proceed_short
                     MOVED (STOP at 2278), every other run unchanged
  runout_pimf_off    the run-out arm's cells not declared: crr_proceed_short
                     MOVED only (FAIL 16, heap e0008053 / e0008056)
  pimf_runout_off    ref/pimf's run-out arm raises: slice_short (FAIL 15.1)
                     and crr_proceed_short (FAIL 16) MOVED: the pimf
                     compares are live
  pimf_runout_r0e_off  a value fault: pimf's run-out leaves R0e (219d /
                     219f's {INT, 0}): slice_short FAIL 15.1 'pimf r e
                     00:00000010, held 00:00000000' and crr_proceed_short
                     FAIL 16 (the charge no longer declared) MOVED; every
                     other run unchanged
  U3 third step (2026-11-28): c_on_true now STOPs at 20a4 (20a1's SC2F a
  immediate b0, 20a3 reads cell b0); every other append2 result above is
  unchanged.  main() also runs the program 'suspend' (SUSP_PINNED, ref/pu/readme/u3.md
  "U3, third step"); the new injections, observed on it (append2
  unchanged by all but sc2_a_opd, whose boot residual gains A00):
  cnd_noalu_poison   STOP 19, 2440 (the resumed switch's COND POISON)
  cnd_noalu_raise    STOP 10, 3314
  f_jump_raise       STOP 10, 3a34 (MCF EM1 02)
  susp_flags_rassy   STOP 10, 3a41 (a STALE COND tested)
  jmpf8_cndf_off     STOP 10, 3a3c
  alf_high_reversed  STOP 12, 1c36 (the arity test takes the big path)
  alf_high_signed    unchanged (sspb positive): not discriminated
  src_c_rfar_off     STOP 12, 1c30 (R0c)
  em1_28_false       FAIL 12: X {HOOKo, record}, want HOOKx
  em1_28_read_off    STOP 12, 1c66
  chain_row_off      STOP 10 (S stage row UNKNOWN)
  chain_row_srp      unchanged (3310 also false): WEAK
  chain_mar1_bare    FAIL 10: A0 written untagged
  interrupt_pending  STOP 12, 1c18
  sc2_a_opd          STOP 12, 3334 (ssp ffffffff: the many-variable path)
                     SUPERSEDED (rassy step): covered by sc2_imm_6bit
  sspb_zero          STOP 12, 3334 (the same)
  long_em1_busy      STOP 16, 4d1b
  adf2_none          STOP 16, 4d20 (the GSET path)
  adf2_pair          STOP 16, 4d3e
  sc2_e_off          STOP 16, 4d1c (W0e)
  gset_ops_off       STOP 16, 4d3b (reverse_sub)
  reverse_sub_plain, shr_by_b  unchanged (priority 0): not discriminated by
                     these runs; since F3 (C) (2026-12-05) reverse_sub_plain
                     moves prio (FAIL 4: its priority 063fff9c lands on another
                     entry, 4d1e taken); shr_by_b was already caught elsewhere
  r16_queue_only     FAIL 12: R16 3, queue 1 + 1
  guard_alt_undeclared  FAIL 10: R04 against pimm.py's next instruction
  double_hook_undeclared  FAIL 12: X hooked twice by pimm.py
  atom_mrb_undeclared  FAIL 16: X {ATOMx, 0} against {ATOMo, 0}
  deref_reg_undeclared  FAIL 19: A0 := nil, pimm.py no write
  U3d first step (2026-11-28): main() also runs the program 'stream'
  (STREAM_CELLS, compiled by the held PIMOS 3.6 compiler from
  STREAM_SOURCE, re-made by ref/pu/u3d_compile.py; ref/pu/readme/u3d.md "U3d, first
  step"): go([1], A, B), 64 of 68 matched + 4 declared skips, 407 held
  words, 5 picks (4 compared), 2 suspends, 1 bind waking 2, answer A = B
  = [1] = pimm.py's.  Every append2 / suspend result above is unchanged
  but for the boot residual W1c (was R0d) and double_hook_undeclared's
  message ("once per goal").  The existing injections' stream results
  are in ref/pu/readme/u3d.md; chain_row_srp, unchanged on suspend, STOPs stream at
  24 (0c74: row 4 instead of 5 at get_bound_value), so it is no longer
  WEAK.  New, observed on stream (append2 / suspend unchanged unless said):
  rvwd_form_arg      FAIL 19 (reg 2)
  get_nil_form_y     STOP 32, 0d22 (MAR1 STALE)
  chain_odpf4_off    STOP 24 (S stage row UNKNOWN for ODPF 4)
  wsel_d_w_off       STOP 24, 0c0a (W18 never set); append2 and suspend
                     MOVED (boot residual R0d)
  chain_match_off    FAIL 35 (A0, and S's cell freed)
  tdar_odpf3_off     STOP 38, 31a1 (case_branch without a set-up)
  w1c_unset          STOP in the boot, 3375 (all three programs)
  guard_alt_retry_off  FAIL 8 (R04)
  chain_link_nil     FAIL 16 (cell 15 nil, want the old hook)
  waiters_raw        FAIL 11; suspend MOVED too (X hooked twice)
  wake_loop_reversed FAIL 24 (woken records' links)
  read_indirect_undeclared  FAIL 37
  read_indirect_carried_off REMOVED (U3e fifteenth step: nothing carried)
  fresh_mrb_undeclared      FAIL 40 (F1 close; was FAIL 38)
  fresh_mrb_carried_off     SUPERSEDED (F1 close: pimm.py's reused list MRB off;
                            was FAIL 41, get_bound_value's copy)
  sp_set_reused_off  REMOVED (U3e fifteenth step: no longer reachable)
  deref_reg_marked_off  FAIL 35
  setvar_form_op     FAIL 1 (set_marked_variable's record cell)
  answer_poke        FAIL at the answer (A1 = [2])
  wait_atom_plus1    FAIL 31 (R04)
  wait_atom_own      unchanged (the operand is the constant): NOT
                     discriminated
  free_undeclared    FAIL 11 on stream (the given-back record's cell 0)
  U3d second step (2026-11-28): main() also runs four compiled programs
  to pinned stops (ref/pu/readme/u3d.md "U3d, second step"): slice (crr out in execute:
  the slow path and goal switch 4c11, stop at cell 33), crr_proceed
  (crr out in proceed: stop at 219f, cell 10), twovar (a suspend on two
  variables: the suspension-stack push, 1c60-1c65 -> 1d20 -> 1d3a ->
  3334, stop at 3343, cell 1a4), prio (@priority: stop in
  calculate_priority_from_minimum at 1d94, CNDF 1).  Existing injections
  re-diffed against 1a4c11ba: 152 of 166 unchanged on append2 / suspend
  / stream; the 14 that changed are listed in ref/pu/readme/u3d.md, each still
  caught.  New (append2 / suspend / stream unchanged by all):
  jmpf8_fall         slice MOVED (the fast path runs on, STOP 17 at 219f)
  jmpf_d_off         crr_proceed STOP 16 at 217d; prio STOP at 1ddc
  refill_undeclared  slice FAIL 4, crr_proceed FAIL 5 (refill writes)
  wide_cndf7_off     slice STOP 15 at 4cf6; SUPERSEDED (rassy step):
                     covered by sc2_imm_6bit
  csbrk_set          slice STOP 15 at 4d03 (reads cell 70's value)
  gset_219c_off      crr_proceed STOP 16 at 219c
  gset_4c28_off      slice STOP 15 at 4c28 (needed; the value 0 is not
                     discriminated)
  alt_first_skip     twovar FAIL 6 (R04 {REFo, alt} against COD)
  susp_push_undeclared  twovar FAIL 8 (heap a0000400 since U3d third step; was 10000400)
  jmpf3_s_tdar_off   twovar STOP 6 at 3979 (3972 since U3d fourth step)
  tdar_odpf4_off     twovar STOP 6 at 3979 (3972 since U3d fourth step)
  wide_em1_raise     twovar STOP 9 at 3334
  wide_em1_16        twovar MOVED: reads cell 11a4 for 1a4 (same stop)
                     (both SUPERSEDED, rassy step: covered by sc2_imm_6bit)
  U3d third step (2026-11-28; ref/pu/readme/u3d.md "U3d, third step"): the boot loads PIMM.PARAM's values
  (PARAMS: placed by the CSP's csp_system_address_table, init_reg,
  area_address) and runs start's 2065 refills, 2070 BET and 208e GSET
  (4924 held words).  Cell 1a4 (f4p) is 3384's, so twovar's suspend runs
  whole (1d20-1d61, two MHOOK records; cmp_suspend's MSR projection,
  OURS) and picks: 10 matched, STOP 10 at collect_value (no set-up form).
  Cells 70 (PARAM), b4/b6/b7 (PARAM) leave every residual; cells 10 and
  33 unchanged (slice, crr_proceed stops pinned as before); prio still
  1d94.  New, observed:
  step_over_load     boot FAIL on all runs (size-3 / 4 lists broken)
  gset_2093_off      boot STOP at 2093 on all runs
  params_off         boot STOP at 2082 on all runs (witb never written)
  refills_off        twovar STOP 9 at 3343 (the U3d stop); others same
  msr_undeclared     twovar FAIL 9 (variable holds MHOOK, no HOOK chain)
  cnd1_carry         prio STOP at 1d9d (via 1d9a, 19 words): a probe
  cnd1_borrow        prio STOP at 1d9d (via 1d9a, 21 words): a probe;
                     the two are not told apart, so CNDF 1 stays open
                     (of the image's 357 CNDF 1 words only 1d94 runs)
  area_shift_24      unchanged on every run: NOT discriminated (the area
                     bits meet no test; A << 28 rests on area_address/3)
  msr_poke           twovar FAIL 9 (the ring cut: 'ring e00080dc')
  The ECR probe: crr_proceed with 2038 run stops at 203a (ECR_PINNED).
  Withdrawn by this step: the observations above for sc2_a_opd,
  adf2_none, adf2_pair, gset_ops_off, wide_em1_raise,
  wide_em1_16, wsel_d_off (now boot STOPs), shr_by_b (now caught) and
  the others the ref/pu/readme/u3d.md "U3d, third step" lists.
  wrbf_low_w         twovar STOP 9 at 3335 (W06 never set); SUPERSEDED
                     (rassy step): covered by s1_imm_wrbf_off
  jmpf8_cndf3_off    prio STOP at 1d93
  prio_form_off      prio STOP at the builtin (no set-up form)
  Owner decision (2026-11-28): append's 16th instruction counted, 16 of
  16, on append2's first goal (APPEND16_PINNED: pick 2 reads only
  firmware-written state).  reseed_r14: MOVED (0 of 16, FAIL at 8);
  r13_harness: MOVED (16 of 16, pick residual R13).
  U3d fourth step (2026-11-28; ref/pu/readme/u3d.md "U3d, fourth step"), path (i):
  collect_value's set-up form (setup.FORMS, OURS), CNDF d (pu.RULES
  ['cndd_tag5'], HELD-SOURCE rassy arm d) and setup.S_COL_ONE_UNBOUND
  (INFERENCE): twovar runs collect_value (matched, nothing written) and
  get_nil's bind of X and MHOOK ring walk, 11 matched, STOP 11 at 0ae2
  (CNDF f).  Observed (append2 / suspend / stream / slice / crr_proceed
  / prio unchanged by all):
  collect_value_form_off  twovar STOP 10 'no set-up form' (the old stop)
  col_one_unbound_off     twovar STOP 11 at 6c21 (row 6: 0d52 -> 0cf8
                          frees the hooked X; the bind reads the link)
  cndd_off                twovar STOP 10 at 30c5 (CNDF d, rule off)
  cndd_exact              unchanged: the MRB mask is NOT discriminated
  cndf_f_true / _false    twovar STOP 11 at 33a4 (W05 with WRBF set, read
                          as R05 by RULES['wrbf_low_r'], never written),
                          190 / 188 words: probes, CNDF f not told apart
  prio_loop_carry / _borrow  prio STOP at 1da3 (JMPF 1 multiway, low-bit
                          source UNKNOWN), 22 / 24 words: probes
  (U3e twentieth step, 2026-12-05: 1d94 carry adopted, the multiply run;
  cnd1_carry and prio_loop_carry are the pinned run now, SUPERSEDED below;
  cnd1_borrow and prio_loop_borrow: prio MOVED, 4 of 15 matched as
  pinned but 67 words for 44, the swapped factors)
  Re-diffed (changed only): c_on_true twovar FAIL 6 (wait_atom R04; was
  STOP 10), f_jump_raise twovar STOP 6 at 3971 (was 3978), ccf_bits
  append2 STOP 8 at 2267 (was 2250, CNDF d).
  The rassy-decoding step (2026-11-28; ref/pu/readme/rassy.md "The rassy-decoding step"):
  SC2F 8-c rotated immediates (pu.RULES['sc2_imm']; parameter cells at
  a0000000 + N, PU.param_base()), SC1F 5 with WRBF set the EM1
  immediate, CNDF e / f the tag's top bits, ALU shift_left_rotate, trcmd
  (OURS false), declare_msr_release and declare_col_free (OURS
  projections).  twovar 18 of 18, no stop; slice / crr_proceed run whole
  under the held quota; their run-out paths kept as slice_short (STOP 16
  cell 201, was 33) and crr_proceed_short (STOP 16 at 219f, cell 10),
  with crr 17 after the boot (CRR_SHORT, OURS); both carried to the end
  since 2027-01-01 (MC-RUN, SLICE_PINNED / CRRP_PINNED below: 33 of 33,
  26 of 26; the old stops are u4_lockstep's, ECR_ON off).  The PMPF-set run sets
  rcnt (10 : 16) to RCNT_SHORT (OURS).  Superseded (no longer change a
  run; ref/pu/readme/u3d.md): wide_em1_raise, wide_em1_16, wide_mcf_off,
  wide_cndf7_off, sc2_a_opd, wrbf_low_w.  Observed:
  sc2_imm_6bit            every program MOVED (boot words, stops)
  s1_imm_wrbf_off         twovar STOP 11 at 33a4 (read of R05, never set)
  cndf_ef_off             twovar STOP 11 at 0ae2 (the old stop)
  cndf_ef_rassy_literal   twovar FAIL 11 (Y := {EUNDFo, 0}: EM1 bit 5 out)
  alu_rotate_off          twovar STOP 11 at 33af
  msr_release_undeclared  twovar FAIL 11 (f4p and the ring records)
  col_free_undeclared     twovar FAIL 14 (wait_atom frees f2000000)
  cndf_f_true             twovar FAIL 11 (as cndf_ef_rassy_literal)
  cndf_f_false            unchanged: SUPERSEDED, the same run as the
                          adopted reading at 0ae2 (cndf_ef_rassy_literal
                          and cndf_ef_off are the injections that bite)
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pu as PU  # noqa: E402
import setup as SU  # noqa: E402
import check_pu  # noqa: E402
import u2_append as U2  # noqa: E402
import pimm  # noqa: E402
from pimm_layout import G_LINK, G_STATUS, G_CODE, G_ARGN, G_ARGS, SUSPENDED, S_NEXT, S_GOAL  # noqa: E402
from pimm_layout import READY as pimm_layout_READY  # noqa: E402

fmt = check_pu.fmt
COD, R_PC = U2.COD, U2.R_PC
HOOKO, GOAL, VECT0X, FPREC = 0x0a, 0x3c, 0x11, 0x39
NIL = (pimm.ATOM, 0)
OP_SET_VALUE, OP_ENQUEUE, OP_PROCEED = 0x14, 0x63, 0x60

# The boot (held, U3 second session; module docstring "The boot"): the
# scheduler state no instruction of the program writes first is written
# by start's own words, run before the driver.  What the boot still needs
# from outside (OURS): the PMPF entry, two parameter cells, start's
# instruction cell and its operand (STALE), and the order of the calls.
PMPF_ENTRY = 0x2021           # entry 2001's word: reset_PMPF (2000's path resets at 2014)
PMPF_SET_ENTRY = 0x2022       # entry 2003's word: set_PMPF (the second run)
START_CELL = (0x23, 0x7b << 24)   # start (decode 37b), operands 0: OURS


# U3d third step (2026-11-28): the parameter cells are PIMM.PARAM's, placed and
# encoded as the Pseudo PIM/m console (pimmcsp.ptf) loads them.
#   - values: SYSTEM.DIR/PIMM.PARAM (psdpim.tar.Z; PRINTED, JIS text),
#     each '(name, value)';
#   - cells: pimmcsp##csp_system_address_table mreg/2 (asm/ptfdump.py
#     pimmcsp csp_system_address_table --list): a hash switch from each
#     name to a cell, 'pmi 27 01 00 cc' (a plain cell cc: sspb b4, gseb
#     b6, gsesh b7, mpqtb be, rpkbb ba, ...) or a '(10 : N)' term of the
#     class's trailer (61 names, 61 terms, in order: peno 0, atomc 1, f3p
#     3, f4p 4, fmsp 4, .., ihp 74, stadr 75, dmfp 79), and
#     pimmcsp##csp_csbreak_address_table (mode_control_word 70 ..
#     mm_compare_control_2b 97, all plain);  HELD-SOURCE;
#   - the loader: csp_sys_init init_reg/3 (area_address/3, then put/3, for
#     every pair; witb, wits and pmp_ncas are also kept in the class's
#     slots, and onptb and kl1_heap_limit are computed (number_of_feps,
#     set_kl1_heap_limit/2): those two are left out here);  HELD-SOURCE;
#   - the encoding of '(Area : Address)': csp_command_method_utility
#     area_address/3, A << 28 | N (a7 1c, blt 54 shift_left, blt 51 or;
#     psi/kl0_opcodes.tsv, KNOWN-PLAINTEXT).  So (10 : 16'B800) is
#     a000b800; U3's 1000b800 (area << 24) is withdrawn;
#   - a '(10 : N)' name sits at cell 1a0 + N in the firmware's view
#     (superseded by the rassy-decoding step: 1a0 was the 6-bit reading
#     of a rotated immediate, a0 ror 8 = a0000000 = (10 : 0) itself, so
#     the cell is a0000000 + N, PU.param_base(); the uses below hold):
#     INFERENCE, from four held uses that fit the names: the heap top
#     204b-204d reads 1a0 + 4a (ihp), the boot's 20fc-20fe writes the
#     foster parent at 1a0 + 4f (dmfp), the refills 3382-338e write the
#     free lists of sizes 3..8 at 1a0 + 3..8 (f3p..f8p) and 338f-3395
#     those at 1a0 + a..d (f32p, f64p, f128p, f256p);
#   - the tag: INT (OURS; nothing read tests it).
def area_address(area, addr):
    return (area << 28 | addr) & 0xffffffff


PARAM_PLAIN = {   # cell: (PIMM.PARAM name, value)
    0xbe: ('mpqtb', area_address(10, 0x180)), 0xbc: ('pusb', area_address(10, 0x200)),
    0xbd: ('pusl', area_address(10, 0x400)), 0xb4: ('sspb', area_address(10, 0x400)),
    0xb5: ('sspl', area_address(10, 0x800)), 0xba: ('rpkbb', area_address(10, 0x3000)),
    0xbb: ('rpkbl', area_address(10, 0xafff)), 0xc8: ('srhtb', area_address(10, 0xb000)),
    0xc9: ('srhmsk', 0x3ff), 0xca: ('sridhtb', area_address(10, 0xb400)),
    0xcb: ('sridhmsk', 0x3ff), 0xb6: ('gseb', area_address(10, 0xb800)), 0xb7: ('gsesh', 0x18),
    0xa8: ('behtb', area_address(10, 0xbc00)), 0xa9: ('behmsk', 0x7ff),
    0xaa: ('betb', area_address(10, 0xc400)), 0xab: ('bets', 0x1200),
    0xac: ('bihtb', area_address(10, 0x10c00)), 0xad: ('bihmsk', 0x7ff),
    0xae: ('bitb', area_address(10, 0x11400)), 0xaf: ('bits', 0x800),
    0xb0: ('wetb', area_address(10, 0x13c00)), 0xb1: ('wets', 0x1000),
    0xb2: ('witb', area_address(10, 0x14c00)), 0xb3: ('wits', 0x1000), 0xa2: ('pmp_ncas', 0x1800),
    0xc0: ('wtctu', 0x400), 0xc1: ('wtcsu', 0x1000000), 0xc2: ('rsctu', 0x1000),
    0xc3: ('rscsu', 0x10000), 0xc4: ('rsclm', 0x20000), 0xc5: ('pfhmsk', 0xff),
    0xd2: ('cmdrecn', 5), 0xd3: ('screcb', area_address(10, 0x15c00)),
    # the Console Break Control Table (csp_csbreak_address_table; PIMM.PARAM's
    # 'A:000070 Console Break Control Table (constant area)')
    0x70: ('mode_control_word', 0), 0x71: ('step_control_word', 0),
    0x72: ('step_control_table', 0x3000), 0x73: ('address_trace_offset', 0),
    0x74: ('ir_trace_offset', 0), 0x75: ('data_trace_control_word', 0),
    0x76: ('data_trace_offset', 0)}
PARAM_PLAIN.update((0x80 + k, (n, 0)) for k, n in enumerate(
    '%s_compare%s_%s' % (w, c, i) for w, c in (('address', ''), ('ir', '_control'),
                                              ('op', '_control')) for i in ('1', '1a', '2', '2a')))
PARAM_PLAIN.update((0x8c + k, (n, 0)) for k, n in enumerate(
    '%s_compare_control_%s' % (w, i) for w in ('rf', 'mm')
    for i in ('1', '1a', '1b', '2', '2a', '2b')))
# The '(10 : N)' values PIMM.PARAM gives (atomc 200, rqwd, clwd, gccnt 0,
# bmadr 2e6, stadr 204) are NOT loaded: no run reads 1a0 + N for them,
# and their placement is the INFERENCE above, not reconciled with the
# pseudo CSP's csbreak table ((10 : 112) ..).  A misplaced value would
# turn an honest 'never written' stop into a silent read.  ihp (1a0 + 4a,
# 16'E0000000) stays the harness's: pimm.py's heap pointer, as U2 (OURS).
# Read by some run (observed, 2026-11-28, over the eight runs main()
# makes): 70 (4d02), aa
# ab ae af b0 b1 b2 b3 (2070's BET, 2072-2082), b4 (1c62 1d24 3a3e), b6
# (2090 2102 4d3d), b7 (2091 4d3a), c0 (20a3); the other 57 are loaded,
# never read.
PARAMS = dict((a, v) for a, (_n, v) in PARAM_PLAIN.items())
GSEB = PARAMS[0xb6]
# [a0]: the CSP's table names it pmp_pes; PIMM.PARAM has no such line:
# {INT, 1}, as the held CSP's initialize writes it (psi/csp_after_start.py
# INIT_A0, pinned by check_init; laid with PIMM.PARAM before START, the held
# boot order, init before start; boot row closed 2026-12-31): 20e7
# reads it into W1a, the foster parent's cell 15, the node count
# current_node gives.  It was OURS {INT, 0} until F4's thirty-third
# milestone: with 0, PIMOS's system_timer_manager made an empty vector of
# timers (boot/0 199290918).  F4 injection 'pmp_pes_zero'.
PARAM_A0 = (pimm.INT, 1)
# [b4]: sspb, the suspension stack base (the first noting, 3a3c-3a3f, and
# suspend, 1c60-1c63, read it); 3a3f makes R17 (ssp) := [b4] - 1, the
# empty stack; 1c64 tests [b4] above R17.  Discriminated only as 'not
# ffffffff + 1': [b4] = 0 makes R17 ffffffff and 1c65 takes the
# many-variable path (the injection 'sspb_zero').
SSPB = PARAMS[0xb4]
PARAM_B4 = (pimm.INT, SSPB)
# [b7]: gsesh 16'18, the Goal Stack Entry Table's shift count, read by the
# wake path at 4d3a; NOT discriminated (the woken goal's priority is 0).
GSESH = PARAMS[0xb7]
CRR_ARM_END = 0x20a9          # 209f-20a8 run; 20a9-20c0 read, not run
R1B_REFILL, CRR_ARM, FP_GOAL, START_TAIL = 0x3380, 0x209f, 0x20e7, 0x202d
POST_BOOT = {}                # injections: registers the harness rewrites after the boot
# U3 third step: R17 (rassy 'ssp') and R18 ('sst'), the suspension stack's
# pointer and its cache (VPIM D_SuspendStackPtr / D_SuspendStackCache),
# are written by no held word the boot runs (a scan of start, 2000-210e,
# finds no writer); the first noting reads both before it writes them
# (3a33 MAR1 := R18, 3a3c MAR2 := R17) and overwrites both (3a3e, 3a3f).
# OURS: STALE (a value the harness does not know), so a run that ends
# shows the values do not matter on its path.
SUSP_STALE = (0x17, 0x18)
# 'cond interrupt' (pu.FLAG_CONDS 20), read by suspend: OURS, false (a
# single PE, nothing pending), as U2's interrupt_all.
SUSP_FLAGS = {'interrupt': False, 'csbrk': False, 'trcmd': False}
# U3e twelfth step: the special register istr (rassy's 34, the CSP's
# 16-bit interrupt_status_register, pimmcsp##pe_registers), read through
# DR at get_value's merger arm 3c44 / 3c45 (pu.DR_WORDS).  No held word the
# runs execute writes it; the CSP sets bits of it (csp_console_break's
# istr_switch_on tests 20000).  OURS: 0, no interrupt status (as
# SUSP_FLAGS).  Injection 'istr_bit15' (u3e_ipl.py): 8000.
SREG_OURS = {'istr': (0, 0)}
AFTER_BOOT = []               # injections: rule changes made after the boot

PINNED = dict(steps=41, matched=41, stop=None)
# Owner decision (2026-11-28): append's 16th instruction counts here, as
# 16 of 16.  The first append goal (the instructions between pick 1 and
# pick 2, U2's append([a], [], Z): try_me_else .. proceed, 6644-6657)
# matches pimm.py whole, its 16th instruction, proceed, included, and
# that proceed's pick (pick 2) reads no state whose last writer is the
# harness: only what the held words wrote after the 199-word held boot
# (the provenance walk, RESIDUAL_PINNED[1] = []).  u2_append's standalone
# pin stays at 15 of 16: it seeds the scheduler.  Still OURS for this
# count: the driver clause (driver_cells), the boot entry (2021,
# reset_PMPF, PMPF_ENTRY); the parameter cells b4, b6, b7 were OURS here
# until U3d third step, now PIMM.PARAM's (PARAMS).  Injections, observed: 'reseed_r14' (R14
# rewritten by the harness): FAIL at 8, the provenance of pick 1, so the
# goal never runs (the pin moves: 0 of 16); 'r13_harness' (R13 rewritten,
# same value): all 16 still match, but pick 2 reads R13 last written by
# the harness, pick_residual ['R13']: the pin moves on provenance alone.
APPEND16_PINNED = dict(instructions=16, matched=16, first='try_me_else', last='proceed',
                       pick=2, pick_residual=[])


def append16_got(out):
    """The first append goal: the instructions after pick 1's proceed up
    to the proceed that makes pick 2."""
    ok = out.get('ok_steps', [])
    goal = [b for _k, b, pk in ok if pk == 1][1:] + [b for _k, b, pk in ok if pk == 2][:1]
    res = out['residual'][1] if len(out['residual']) > 1 else None
    return dict(instructions=len(goal), matched=len(goal), first=goal[0] if goal else None,
                last=goal[-1] if goal else None, pick=2 if len(goal) and goal[-1] == 'proceed'
                and out['picks'] >= 2 else None, pick_residual=res)
PICKS_PINNED = 3              # 2 compared with pimm.py + the boot goal's (firmware only)
# U3d third step: 2065's calls (3380 and the sized refills, 610 words), 2070 (the
# black export table, 3216) and 208e (the GSET, 1031) where 3380 alone ran.
# The rassy-decoding step: SC2F 8-c immediates are rotated (pu.RULES
# ['sc2_imm']), so 2085's EM1 31 is 0x100 and 2070 writes the export
# tables in 100-cell chunks, 58 calls (15222 words); 2065's refills 817.
BOOT_PINNED = {'2021': 1, '204b': 8, '2065': 817, '2070': 15222, '208e': 1031, '209f-20a8': 6,
               '20e7': 45, '202d-2030': 7}
# With PMPF set (entry 2003's 2022): the boot takes 20a2, MAR1 := R05 +
# b0 (20a1's SC2F a immediate, pu.RULES['sc2_a_imm']); 20a3 reads cell
# c0.  Until U3d third step no harness gave it and the boot stopped at
# 20a4.  Now c0 is wtctu, PIMM.PARAM 16'400 (the CSP's table): crr :=
# min([c0], 17).  20a4 forms the sign of [c0] - 17 (CNDF 3), 20a5 R15 :=
# {INTo, [c0]} and branches to 20a8 (keeping it) only when negative;
# 400 >= 17, so 20a6-20a7 make R15 := {INTo, 17} = 00:00000011, the reset
# path's value (traced).  append2 then runs as with PMPF reset, 41 of 41
# matched, 3 picks (pinned).
# The rassy-decoding step: 20a1's immediate is (10 : 16), rcnt (the
# CSP's csp_system_address_table, HELD-SOURCE), which PIMM.PARAM gives no
# value: this run sets it to RCNT_SHORT (OURS), 17, so crr := {INT, 17}
# through 20a5 -> 20a8 (8 arm words).
PINNED_PMPF_SET = dict(boot_crr=(pimm.INT, 0x11), steps=41, matched=41, picks=3, stop=None,
                       arm=8)
# At each pick, the registers and memory cells proceed's words read whose
# last writer is the harness, in order of the picks (Prov.reads).
RESIDUAL_PINNED = [[], [], []]
# The same walk over the boot's words.
# U3d third step: b6 is PIMM.PARAM's gseb now (PARAMS, sourced).
# The rassy-decoding step: (10 : 4a) ihp is read where 1ea was (its
# address is a0000000 + 4a now, PU.param_base()); the harness writes it
# (U2.boot_heap_top), as before.
BOOT_RESIDUAL_PINNED = ['W1c', 'cell a0', 'cell a000004a']
# And over every other instruction's words (pimm.py's cells, the memory
# stand-in, and R04, the A stage's, left out).
PROG_RESIDUAL_PINNED = ['R19', 'cell 0', 'cell 123', 'cell 124', 'cell f2000000',
                        'cell f2000001']

# U3 third step: the program 'suspend', driver([], [], X, X, [], Z): its
# first goal append(X, [], Z) suspends on X, the second append([], [], X)
# binds X and wakes it, the woken goal runs to its end, then the boot
# goal.  23 pimm.py instructions: 22 executed and matched, 1 skipped as
# declared (guard_to_alt: pimm.py's wait_nil after the firmware failed
# switch_on_non_list's guard to the alternative); picks: 3 compared with
# pimm.py (the first goal, the second after the suspend, the woken goal)
# and the boot goal's.
SUSP_PINNED = dict(steps=23, matched=22, skipped=1, stop=None, picks=4, dispatched=3,
                   boot_pick=1, suspends=1, wakes=1)
# What the suspend and the wake read whose last writer is the harness:
# nothing since U3d third step (the parameter cells b4 (sspb), b6 (gseb), b7
# (gsesh) were OURS values; now PIMM.PARAM's, PARAMS).
SUSP_RESIDUAL_PINNED = [('suspend', []), ('wake (get_value)', [])]
# Every instruction but proceed's: R17 / R18 (SUSP_STALE, read by the
# first noting's 3a33 / 3a3c before 3a3e / 3a3f write them; the STALE
# compare at 3a3c is tested by nothing), R19 (check_pu.seed_lists' cell
# list, the resumed wait_nil's 3980), and the three parameter cells.
SUSP_PROG_RESIDUAL_PINNED = ['R17', 'R18', 'R19']
SUSP_PICK_RESIDUAL_PINNED = [[], [], []]


# U3d first step (2026-11-28): the program 'stream', go([1], A, B) of the
# compiled module work::pc (STREAM_CELLS): c(S, A) suspends on S, c(S, B)
# suspends on S too (the second waiter: 1c73, 1c82-1c86), g([1], S) binds
# S and wakes both (get_bound_value, 3894 -> 0c0a -> 0c60 ... 4d1a), runs
# on to its end, then the two consumers run to theirs, then the boot goal.
# 68 pimm.py instructions: 64 executed and matched, 4 skipped as declared
# (guard_to_alt, the try_me_else between switch and wait_atom included:
# RETRY_SAME_ALT); 5 picks, 4 compared with pimm.py and the boot goal's;
# 2 suspends, 2 goals woken by one bind; the answer A = B = [1] read out
# of the firmware's memory equals pimm.py's.
STREAM_PINNED = dict(steps=68, matched=64, skipped=4, stop=None, picks=5, dispatched=4,
                     boot_pick=1, suspends=2, wakes=2)
# The first suspend reads A01, go's A (the program's input, OURS, as the
# driver's arguments), and b4; the wake b6 / b7, as in 'suspend'.
STREAM_RESIDUAL_PINNED = [('suspend', ['A01']), ('suspend', []),
                          ('wake (get_bound_value)', [])]
# R17 / R18 (SUSP_STALE), the seeded free lists R19 and R1a
# (check_pu.seed_lists: R1a since the consumers' put_reused_structure
# takes two-cell lists from it) and their cells' links, and the three
# parameter cells.
STREAM_PROG_RESIDUAL_PINNED = ['R17', 'R18', 'R19', 'R1a', 'cell f2000000', 'cell f2000001', 'cell f2000002',
                               'cell f2000003', 'cell f3000000', 'cell f3000002']
STREAM_PICK_RESIDUAL_PINNED = [[], [], []]
# U3d second step, path (a) (ref/pu/readme/u3d.md "U3d, second step"): both runs stop,
# pinned, before b(A) runs, so neither has an answer to compare.
# 'slice': 15 enqueue_goals (the 5th's refill 3380 declared, 141 words),
# then execute meets crr 2: its slow path (31 words) is compared as the
# requeue of the goal (cmp_execute_slice); the stop is cell 33.  U3d third step:
# no residual.  Cell 70 (4cf7-4d02's read) is PIMM.PARAM's
# mode_control_word, 16'0, the first cell of the Console Break Control
# Table (csp_csbreak_address_table: 70; PARAMS); its value still meets
# nothing tested (csbrk, the COND 4d02 tests, is a hardware flag,
# pu.FLAG_CONDS, OURS false).
# The rassy-decoding step: under the held quota (crr 1000000) execute
# never runs out, so 'slice' is run twice: under the held quota
# (SLICE_HELD_PINNED: 33 of 33, 16 picks, no stop) and with crr := 17
# after the boot (CRR_SHORT, OURS: the residual R15; 'slice_short', this
# pin): the slow path as before (31 words), R04 := 201 (4d00's #50 is
# SC2F 9's 2 ror 24 = 200: cell 33 was the 6-bit reading's artifact);
# the stop is cell 201.  (Entered at 2003 with rcnt 17 instead, the
# Pseudo-Multi-PSI arm: 4cf6's PMPF sends the slow path to 4cf8, trcmd,
# 32 words, the same stop; not pinned.)
SLICE_PINNED_OLD = dict(steps=33, matched=16, slices=1, picks=0, words=417,
                        stop=(16, 'cell 201'), residual=([], ['R15'], []))
# MC-RUN-slice_short (2027-01-01; SLICE_FW, RUNOUT_FILL, the cold start's
# 2038): no stop.  The slice (31 words), the proceed at 201 in the
# firmware's order (95 words, compared with ref/pimf), then pimm.py's
# order to the end: 33 of 33, 16 picks (the last the boot goal), 786
# words.  Was SLICE_PINNED_OLD (STOP 16 cell 201, 417 words).
SLICE_PINNED = dict(steps=33, matched=33, slices=1, picks=16, words=786, stop=None,
                    residual=([], ['R15'], [[]] * 16))
# 'crr_proceed': 11 enqueue_goals, an execute (crr 5: the fast path), three
# proceeds that pick, the fourth meets crr 1 and stops at 219f, the test
# of cell 10 that 219e read.
# The rassy-decoding step: under the held quota 26 of 26 (CRRP_HELD_PINNED);
# with crr := 17 after the boot (CRR_SHORT, OURS: the residual R15;
# 'crr_proceed_short', this pin) the old stop, 219f on cell 10.  (Entered
# at 2003 with rcnt 17 instead: the run-out arm reads (10 : 16), rcnt,
# and stops at 2269, ALU operation em2_01, not decoded; not pinned.)
# MC-RUN-crr_proceed_short (2026-12-30): with the cold start's 2038
# (ECR_SHORT_PROGS) the stop moves 219f -> 2278, 289 -> 364 words, and
# cell 10 leaves the residual (the held words wrote it).  Was
# words=289, stop=(16, '219f: ALU input from a read of memory never
# written'), residual=([], ['R15'], [[], [], [], ['cell 10']]).
CRRP_PINNED_OLD = dict(steps=26, matched=16, slices=0, picks=3, words=289,
                       stop=(16, '219f: ALU input from a read of memory never written'),
                       residual=([], ['R15'], [[], [], [], ['cell 10']]))
CRRP_PINNED_2278 = dict(steps=26, matched=16, slices=0, picks=3, words=364,
                        stop=(16, '2278: JMPF 8 (bit 26 with this kind not decided)'),
                        residual=([], ['R15'], [[], [], [], []]))
# MC-RUN-crr_proceed_short (2027-01-01; RUNOUT_FILL, declare_runout_charge):
# no stop.  The proceed at 16 takes the run-out arm (95 words), its cells
# in the foster parent's record checked against ref/pimf, then 26 of 26,
# 12 picks (the last the boot goal), 510 words.  Was CRRP_PINNED_2278.
CRRP_PINNED = dict(steps=26, matched=26, slices=0, picks=12, words=510, stop=None,
                   residual=([], ['R15'], [[]] * 12))
# 'twovar' (path b): the two notings (the second pushing X on the
# suspension stack, declared).  U3d third step: cell 1a4 is f4p, the size-4 free
# list, written by start's 3384 (2065's calls), so the suspend runs whole
# (107 words: 1c08-1c65, the many-variable path 1d20-1d61, two 4-cell
# records off [1a4], each variable {MHOOK, its record}; cmp_suspend's
# MSR projection) and picks (compared with pimm.py: 10 matched).  The
# next stop: collect_value (instruction 10, the picked goal's), which
# setup.FORMS has no form for.  pimm.py's suspend hooks two distinct
# variable cells.
# U3d fourth step: collect_value has a set-up form (setup.FORMS, OURS) and
# runs (3010 -> 303a -> 30c5-30c9 -> 303b: CNDF d, pu.RULES['cndd_tag5'],
# nothing written, as pimm.py's no-op); setup.S_COL_ONE_UNBOUND
# (INFERENCE) sends the REFo -> unbound operands to row 4 (the two
# wait_atoms now 3970-3972, one word more each).  get_nil 0 (X = [])
# binds X through row 4 (3830 -> 0cd8 -> 0d32) and 0c26 -> 09fa ([X] :=
# nil), then walks the MHOOK ring (0a05-0ab1: X's record, its cell 3 the
# next record, Y's, whose cell 0 DREF-points to Y, [Y] = {MHOOK, record})
# and stops at 0ae2: CNDF f, rassy's arm f (a tag compare whose mask and
# value EM1 packs: not decoded).  0ae2's JMPF 6 jumps either way; the COND
# picks what 0af7 writes into Y's cell, {UNDF, 0} or (0ace) {EUNDFo, 0}.
# The probes 'cndf_f_true' / 'cndf_f_false' both reach 33a4: SC1F 5 with
# WRBF set (W05), which RULES['wrbf_low_r'] reads as the register R05,
# never written (with WRBF clear, 33a3, it is the EM1 immediate; whether
# S1_IMM holds with WRBF set is not decided): not told apart.
# The rassy-decoding step: 0ae2's CNDF f is a tag compare (pu.RULES
# ['cndf_ef_upper']): false, so 0af7 writes {UNDF, 0} into Y; 33a4's W05
# is the EM1 immediate 25 (pu.RULES['s1_imm_wrbf']); 33af rotates it left
# 29 (pu.RULES['alu_rotate']) to (10 : 4), f4p, and the two ring records
# go back on it (declare_msr_release, OURS projection).  Then proceed
# picks the woken goal: its wait_atom frees A0's single-reference cell
# (declare_col_free, OURS projection), and it runs to its end, then the
# boot goal: 18 of 18, no stop.
TWOVAR_PINNED = dict(steps=18, matched=18, slices=0, picks=3, words=283, stop=None,
                     residual=([('suspend', []), ('wake (get_nil)', [])],
                               ['R17', 'R18', 'R19', 'cell f2000000', 'cell f2000001'], [[], []]))
SLICE_HELD_PINNED = dict(steps=33, matched=33, slices=0, picks=16, words=664, stop=None,
                         residual=([], [], [[]] * 16))
CRRP_HELD_PINNED = dict(steps=26, matched=26, slices=0, picks=12, words=432, stop=None,
                        residual=([], [], [[]] * 12))
TWOVAR_PIMM_HOOKS = [2]
# 'prio' (path c): two instructions matched, the stop inside the builtin.
# U3e twentieth step (2026-12-05): the builtin runs to its end (the
# multiply, pu.MULTIWAY_JR_WORDS; A3 = fffff x 64 = 063fff9c, VPIM's
# formula, DECLARE_PRIO_FORMULA; digits 4 and 6: table rows 1d84 / 1d86),
# set_variable matches, and the stop is enqueue_goal_with_priority's
# set-up (no setup.FORMS entry: pimm.py drops the priority).
# F3 family (C) (2026-12-05): enqueue_goal_with_priority runs (setup FORMS
# 'label_mdr1'; cmp_enqueue_priority), a second sample of its (2.a) arm on
# another pre-state: priority 063fff9c -> entry a000b818, and R1b tagged
# REFo (the boot's refill), so R10 := R1b keeps that tag (4c2e / 4c62), where
# u3e 1142's R1b was HOOKo: the two samples tell 'R1b as is' from {HOOKo,
# ..}.  The stop moves to 5, execute's slit event arm 4cc5, as u3e's 1150.
# 'prio' stops where the firmware takes the requeued goal up again: past a
# real switch pimm.py's order is not the firmware's (plan decision 4).  Run
# on (OBSERVED 2026-12-05), its next instruction FAILs: 7 wait_atom, "no
# branch: firmware falls through to 32781, pimm.py next instruction 32783"
# -- the higher goal ran first on the firmware (5.2 get_atom bound the
# variable), so the requeued goal's wait_atom passes where pimm.py's waits.
REJOIN_STOP_PROGS = {'prio'}
REJOIN_STOP = 'rejoin'
REJOIN_STOP_WHY = ('the requeued goal taken up again after the slit switch: pimm.py\'s order'
                   ' is not the firmware\'s past it (plan decision 4)')
# F3 family (C) continued (2026-12-05): 5 runs execute's slit arm
# (cmp_execute_slit, 37 words), then the firmware's order (CELL_201,
# fw_segment): 5.1 the proceed at 201 switches to entry a000b818
# (cmp_slit_switch, 66 words), 5.2 get_atom, 5.3 proceed (the higher goal
# ends; its empty arm takes the lower entry's requeued goal); the stop is
# the rejoin (REJOIN_STOP_PROGS).  A second sample of the switch, on
# another priority and pre-state.
PRIO_WORDS = 232
PRIO_PINNED = dict(steps=15, matched=6, slices=0, picks=0, words=PRIO_WORDS,
                   stop=(6, REJOIN_STOP_WHY),
                   residual=([], ['R19', 'cell f2000000'], []))
STOP_PINS = {'slice': lambda: SLICE_HELD_PINNED, 'crr_proceed': lambda: CRRP_HELD_PINNED,
             'slice_short': lambda: SLICE_PINNED if ECR_ON[0] else SLICE_PINNED_OLD,
             'crr_proceed_short': lambda: CRRP_PINNED if ECR_ON[0] else CRRP_PINNED_OLD,
             'twovar': lambda: TWOVAR_PINNED, 'prio': lambda: PRIO_PINNED}


def stop_got(out, n):
    st = out['stop']
    why = None
    if st:
        why = st[2] if st[2] == SLICE_STOP else st[3]
        if why.startswith('219f: ALU input from a read of memory never written'):
            why = '219f: ALU input from a read of memory never written'
    return dict(steps=n, matched=out['matched'], slices=out['slices'], picks=out['picks'],
                words=out['words'], stop=(st[0], why) if st else None,
                residual=(out['susp_residual'], sorted(out['prog_residual']), out['residual']))


def stop_moved(out, n, prog):
    if prog == 'twovar' and out.get('pimm_hooks') != TWOVAR_PIMM_HOOKS:
        return True
    return (stop_got(out, n) != STOP_PINS[prog]() or bool(out['fail']) or bool(out['boot_stop'])
            or out['boot_residual'] != BOOT_RESIDUAL_PINNED
            or out['boot_words'] != dict(BOOT_PINNED, **(ECR_BOOT_WORDS if ECR_ON[0] and prog[:-6] in ECR_SHORT_PROGS
                                                          and prog.endswith('_short') else {})))


PROG_PINS = {'suspend': lambda: (SUSP_PINNED, SUSP_RESIDUAL_PINNED, SUSP_PROG_RESIDUAL_PINNED,
                                 SUSP_PICK_RESIDUAL_PINNED),
             'stream': lambda: (STREAM_PINNED, STREAM_RESIDUAL_PINNED,
                                STREAM_PROG_RESIDUAL_PINNED, STREAM_PICK_RESIDUAL_PINNED)}


def susp_got(out, n):
    return dict(steps=n, matched=out['matched'], skipped=len(out['skipped']),
                stop=out['stop'][0] if out['stop'] else None, picks=out['picks'],
                dispatched=out['dispatched'], boot_pick=out['boot_pick'],
                suspends=out['suspends'], wakes=out['wakes'])


def susp_moved(out, n, prog='suspend'):
    pin, sres, pres, kres = PROG_PINS[prog]()
    return (susp_got(out, n) != pin or out['susp_residual'] != sres
            or out['prog_residual'] != pres or out['residual'] != kres
            or out['boot_residual'] != BOOT_RESIDUAL_PINNED or out['boot_words'] != BOOT_PINNED
            or (prog in ANSWER_ARGS and not out.get('answer')))


RESEED = None                 # injection 'reseed_r14': the step after which R14 is re-written
DECLARE_FREE = True
PG_SWAP = False               # injection 'pg_swap'


def driver_cells(pc0):
    """The driver clause at cell index pc0 (OURS)."""
    def kl(op, x=0, y=0, z=0):
        return (0x23, op << 24 | x << 16 | y << 8 | z)
    cells = []
    for k in (0, 3):
        for i in range(3):
            cells.append(kl(OP_SET_VALUE, i + 1, k + i))
        pc = pc0 + len(cells)
        c16 = (U2.APPEND - (pc + 2)) & 0xffff
        cells.append((0x23, OP_ENQUEUE << 24 | 3 << 16 | c16))
    cells.append(kl(OP_PROCEED))
    return cells


def args_append2(m, lst):
    """driver([a], [], Z1, [b], [], Z2): the first and second steps' program."""
    return [lst([0x123]), pimm.NIL, m.new_var(), lst([0x124]), pimm.NIL, m.new_var()]


def args_suspend(m, lst):
    """driver([], [], X, X, [], Z) (U3 third step, OURS): the first goal
    enqueued, append([], [], X), binds X; the second, append(X, [], Z),
    dispatched first (the newest), suspends on X.  X is held by both
    goals, so both references are marked (REFx, OURS: a compiler would
    mark a variable it passes twice); Z is held once (REFo)."""
    x = m.new_var()
    xr = (x[0] | 1, x[1])
    return [pimm.NIL, pimm.NIL, xr, xr, pimm.NIL, m.new_var()]


# U3d first step (2026-11-28): a compiled KL1 program, a producer and two
# consumers of one stream.  The source is OURS (STREAM_SOURCE, 7 lines);
# the code is the HELD compiler's: PIMOS 3.6's KL1 compiler
# (library/compiler, run on pimm.py from the prompt checkpoint, as R7 /
# R8 compile: lines 'compile', '!package work', 'pc', '!exit'; answered
# 'Compile Succeeded : pc', '"work:: pc" Loaded') made module work::pc,
# whose cells 15-61 (the three predicates' code, after the descriptor
# and go/3's head) are STREAM_CELLS, as ref/pu/u3d_compile.py prints and
# checks them (out of the suite: it needs the 1.1 GB checkpoint).  The
# compiler's choices, none of them ours: g and c compile to the same
# code; go's body enqueues g(L, S) and c(S, B) and executes c(S, A) (the
# first goal executed, the others enqueued in order); S is made by
# set_marked_variable (it is passed to three goals).  The cells hold no
# absolute address (labels are relative): placed at any cell they run
# the same (u3d_compile.py runs them on pimm.py at two placements).
STREAM_SOURCE = """\
:- module pc.
:- public go/3.
go(L, A, B) :- c(S, A), c(S, B), g(L, S).
g([], S) :- S = [].
g([X|L], S) :- S = [X|S1], g(L, S1).
c([], R) :- R = [].
c([X|S], R) :- R = [X|R1], c(S, R1).
"""
STREAM_FIRST = 15             # the module offset of STREAM_CELLS[0], go/3's code
STREAM_CELLS = [
    (0x23, 0x14010000),   # 15  set_value 1,0,0
    (0x23, 0x15020000),   # 16  set_marked_variable 2,0,0
    (0x23, 0x63020007),   # 17  enqueue_goal 2, @26
    (0x23, 0x14010000),   # 18  set_value 1,0,0
    (0x23, 0x14020200),   # 19  set_value 2,2,0
    (0x23, 0x63020018),   # 20  enqueue_goal 2, @46
    (0x23, 0x61020017),   # 21  execute 2, @46
    (0x02, 0x000108c0),   # 22  atom #108c0
    (0x00, 0x00000000),   # 23  integer 0
    (0x24, 0x02000018),   # 24  predicate head
    (0x00, 0x00100000),   # 25  integer 1048576
    (0x23, 0x6800000d),   # 26  try_me_else 0, @41
    (0x23, 0x2a000008),   # 27  switch_on_non_list 0,0,8
    (0x23, 0xa7020000),   # 28  read_variable_without_deref 2,0,0
    (0x23, 0xa7030000),   # 29  read_variable_without_deref 3,0,0
    (0x23, 0x2f060002),   # 30  put_reused_structure 6,0,2
    (0x23, 0x25020000),   # 31  write_value 2,0,0
    (0x23, 0x24050000),   # 32  write_variable 5,0,0
    (0x23, 0xbd010600),   # 33  get_bound_value 1,6,0
    (0x23, 0x34000300),   # 34  put_value 0,3,0
    (0x23, 0x34010500),   # 35  put_value 1,5,0
    (0x23, 0x6102fff4),   # 36  execute 2, @26
    (0x23, 0x68000002),   # 37  try_me_else 0, @41
    (0x23, 0x80000000),   # 38  wait_atom #0
    (0x23, 0xba010000),   # 39  get_nil 1,0,0
    (0x23, 0x60000000),   # 40  proceed 0,0,0
    (0x23, 0x6902ffef),   # 41  suspend 2, @26
    (0x02, 0x000100c2),   # 42  atom #100c2
    (0x00, 0x00000000),   # 43  integer 0
    (0x24, 0x0200002c),   # 44  predicate head
    (0x00, 0x00100000),   # 45  integer 1048576
    (0x23, 0x6800000d),   # 46  try_me_else 0, @61
    (0x23, 0x2a000008),   # 47  switch_on_non_list 0,0,8
    (0x23, 0xa7020000),   # 48  read_variable_without_deref 2,0,0
    (0x23, 0xa7030000),   # 49  read_variable_without_deref 3,0,0
    (0x23, 0x2f060002),   # 50  put_reused_structure 6,0,2
    (0x23, 0x25020000),   # 51  write_value 2,0,0
    (0x23, 0x24050000),   # 52  write_variable 5,0,0
    (0x23, 0xbd010600),   # 53  get_bound_value 1,6,0
    (0x23, 0x34000300),   # 54  put_value 0,3,0
    (0x23, 0x34010500),   # 55  put_value 1,5,0
    (0x23, 0x6102fff4),   # 56  execute 2, @46
    (0x23, 0x68000002),   # 57  try_me_else 0, @61
    (0x23, 0x80000000),   # 58  wait_atom #0
    (0x23, 0xba010000),   # 59  get_nil 1,0,0
    (0x23, 0x60000000),   # 60  proceed 0,0,0
    (0x23, 0x6902ffef),   # 61  suspend 2, @46
]
STREAM_LIST = [1]             # go([1], A, B): the input (OURS); A = B = [1]

# U3d second step (2026-11-28), path (a): the reduction count run out.
# crr (R15, rassy 'crr') is 17 after the boot (20a6-20a7, PMPF reset);
# enqueue_goal takes 1 (4c02), execute 2 (4cc0: MDR1 - EM2), proceed 1
# (216d).  Two programs, OURS sources compiled by the held PIMOS 3.6
# compiler on pimm.py (u3d_compile.py re-makes and checks the cells):
#
# 'slice': go(A) :- b(A), a x 15.  The compiler enqueues the fifteen a's
# and executes b(A), so execute meets crr 2: 4cc0 makes it 0 and 4cc1's
# CNDF 3 (2 - 3 negative) is tested by 4cc2's JMPF 8 (RULES['jmpf8_flag']
# 'goto'): execute's slow path, through the goal switch 4c11 (ref/pu/readme/u3d.md "U3d,
# second step").
SLICE_SOURCE = """\
:- module sl2.
:- public go/1.
go(A) :- b(A), a, a, a, a, a, a, a, a, a, a, a, a, a, a, a.
a :- true | true.
b(A) :- true | A = ok.
"""
SLICE_CELLS = [
    (0x23, 0x63000012),  # 15  enqueue_goal 0, @35
    (0x23, 0x63000011),  # 16  enqueue_goal 0, @35
    (0x23, 0x63000010),  # 17  enqueue_goal 0, @35
    (0x23, 0x6300000f),  # 18  enqueue_goal 0, @35
    (0x23, 0x6300000e),  # 19  enqueue_goal 0, @35
    (0x23, 0x6300000d),  # 20  enqueue_goal 0, @35
    (0x23, 0x6300000c),  # 21  enqueue_goal 0, @35
    (0x23, 0x6300000b),  # 22  enqueue_goal 0, @35
    (0x23, 0x6300000a),  # 23  enqueue_goal 0, @35
    (0x23, 0x63000009),  # 24  enqueue_goal 0, @35
    (0x23, 0x63000008),  # 25  enqueue_goal 0, @35
    (0x23, 0x63000007),  # 26  enqueue_goal 0, @35
    (0x23, 0x63000006),  # 27  enqueue_goal 0, @35
    (0x23, 0x63000005),  # 28  enqueue_goal 0, @35
    (0x23, 0x63000004),  # 29  enqueue_goal 0, @35
    (0x23, 0x61010008),  # 30  execute 1, @40
    (0x02, 0x000107d2),  # 31  atom #107d2
    (0x00, 0x00000000),  # 32  integer 0
    (0x24, 0x00000021),  # 33  ; predicate head 00000021
    (0x00, 0x00010000),  # 34  integer 65536
    (0x23, 0x60000000),  # 35  proceed 0,0,0   ; no
    (0x02, 0x000107d3),  # 36  atom #107d3
    (0x00, 0x00000000),  # 37  integer 0
    (0x24, 0x01000026),  # 38  ; predicate head 01000026
    (0x00, 0x00020000),  # 39  integer 131072
    (0x23, 0xc00100e7),  # 40  get_atom #100e7
    (0x23, 0x60000000),  # 41  proceed 0,0,0   ; no
]
# 'crr_proceed': go(A) :- a x 11, b(A).  The compiler enqueues b(A) and ten
# a's and executes the first a: crr is 5 at that execute (slow path not
# taken), and runs out at the fourth proceed (216d: 1 - 1; 216e -> 217a;
# 217c PMPF, 217d's JMPF d taken: call 219b), which reads cell 10 (219e),
# in area 5's 'Extended Control Registers (constant area)' (PIMM.PARAM,
# PRINTED): no held source gives it, so the run stops there, pinned.
CRRP_SOURCE = """\
:- module rl.
:- public go/1.
go(A) :- a, a, a, a, a, a, a, a, a, a, a, b(A).
a :- true | true.
b(A) :- true | A = ok.
"""
CRRP_CELLS = [
    (0x23, 0x14010000),  # 15  set_value 1,0,0   ; c8_r
    (0x23, 0x63010013),  # 16  enqueue_goal 1, @37
    (0x23, 0x6300000d),  # 17  enqueue_goal 0, @32
    (0x23, 0x6300000c),  # 18  enqueue_goal 0, @32
    (0x23, 0x6300000b),  # 19  enqueue_goal 0, @32
    (0x23, 0x6300000a),  # 20  enqueue_goal 0, @32
    (0x23, 0x63000009),  # 21  enqueue_goal 0, @32
    (0x23, 0x63000008),  # 22  enqueue_goal 0, @32
    (0x23, 0x63000007),  # 23  enqueue_goal 0, @32
    (0x23, 0x63000006),  # 24  enqueue_goal 0, @32
    (0x23, 0x63000005),  # 25  enqueue_goal 0, @32
    (0x23, 0x63000004),  # 26  enqueue_goal 0, @32
    (0x23, 0x61000003),  # 27  execute 0, @32
    (0x02, 0x000107d2),  # 28  atom #107d2
    (0x00, 0x00000000),  # 29  integer 0
    (0x24, 0x0000001e),  # 30  ; predicate head 0000001e
    (0x00, 0x00010000),  # 31  integer 65536
    (0x23, 0x60000000),  # 32  proceed 0,0,0   ; no
    (0x02, 0x000107d3),  # 33  atom #107d3
    (0x00, 0x00000000),  # 34  integer 0
    (0x24, 0x01000023),  # 35  ; predicate head 01000023
    (0x00, 0x00020000),  # 36  integer 131072
    (0x23, 0xc00100e7),  # 37  get_atom #100e7
    (0x23, 0x60000000),  # 38  proceed 0,0,0   ; no
]


# U3d second step, path (b): 'twovar', a goal whose guards wait on two
# variables.  p(X, Y, A) runs first (the compiler executes the first body
# goal, enqueues q), its first clause's wait_atom 0 notes X (first noting,
# 3a38-3a3f: R18 := X, R17 := [b4] - 1), the second clause's wait_atom 1
# notes Y (3a3c: R18 is not Y, 3a41-3a43: X pushed at [R17 + 1], R18 :=
# Y), then suspend 3, @24: 1c08-1c10 fill the record, 1c60-1c65 find the
# stack not empty (R17 = [b4]) and take the many-variable path, 1d20-1d21,
# 1d3a 'call 3334', the allocator's size-4 row: 3334 MAR1 := R05 (4),
# MDR1 := the wide 1a0 (pu.RULES['sc2_wide_em1']); 3335 MDR2 := R06 (3,
# pu.RULES['wrbf_low_r']), MAR1 := W1d := {VECT4o, 1a4}; 3336 R03 := 3,
# MDR1 := [1a4]; 3343 adds it: the pinned stop.  Cell 1a4 is the size-4
# entry of a table at 1a0 in area 5's MPQ (A:000180, PIMM.PARAM's map,
# PRINTED; the boot's heap-top routine reads 1a0 + 4a, cell 1ea, which
# the harness gives, OURS): no held word the run executes writes it and no
# held source gives its value.  q(X, _) would bind X = [] and wake p.
TWOVAR_SOURCE = """\
:- module mv.
:- public go/1.
go(A) :- p(X, Y, A), q(X, Y).
p([], _, A) :- true | A = x.
p(_, [], A) :- true | A = y.
q(X, _) :- true | X = [].
"""
TWOVAR_CELLS = [
    (0x23, 0x34020000),  # 15  put_value 2,0,0   ; r_r
    (0x23, 0x13010000),  # 16  set_variable 1,0,0   ; c8_r
    (0x23, 0x13020100),  # 17  set_variable 2,1,0   ; c8_r
    (0x23, 0x63020013),  # 18  enqueue_goal 2, @39
    (0x23, 0x61030003),  # 19  execute 3, @24
    (0x02, 0x000113e2),  # 20  atom #113e2
    (0x00, 0x00000000),  # 21  integer 0
    (0x24, 0x03000016),  # 22  ; predicate head 03000016
    (0x00, 0x000b0000),  # 23  integer 720896
    (0x23, 0x68000003),  # 24  try_me_else 0, @29
    (0x23, 0x80000000),  # 25  wait_atom #0
    (0x23, 0x1d010000),  # 26  collect_value 1,0,0   ; r
    (0x23, 0xc2011b3d),  # 27  get_atom 2, #11b3d
    (0x23, 0x60000000),  # 28  proceed 0,0,0   ; no
    (0x23, 0x68000003),  # 29  try_me_else 0, @34
    (0x23, 0x81000000),  # 30  wait_atom 1, #0
    (0x23, 0x1d000000),  # 31  collect_value 0,0,0   ; r
    (0x23, 0xc2012171),  # 32  get_atom 2, #12171
    (0x23, 0x60000000),  # 33  proceed 0,0,0   ; no
    (0x23, 0x6903fff4),  # 34  suspend 3, @24
    (0x02, 0x0001087b),  # 35  atom #1087b
    (0x00, 0x00000000),  # 36  integer 0
    (0x24, 0x02000025),  # 37  ; predicate head 02000025
    (0x00, 0x00030000),  # 38  integer 196608
    (0x23, 0x1d010000),  # 39  collect_value 1,0,0   ; r
    (0x23, 0xba000000),  # 40  get_nil 0,0,0   ; r
    (0x23, 0x60000000),  # 41  proceed 0,0,0   ; no
]


# U3d second step, path (c): 'prio', a goal of another priority by the
# held compiler's own pragma: q(X)@priority(*, 100) compiles to
# put_integer 3, 100; calculate_priority_from_minimum 3, 3 (a 22:ED
# builtin cell); enqueue_goal_with_priority 3, @35 (pimm.py drops the
# priority: one ready queue, i_enqueue_goal_with_priority).  The builtin
# (entry 1dda; set-up OURS, setup.FORMS) runs 1dda-1de6: X's tag tested,
# X compared with the wide 310 (X = 2000 takes 1def: W10 := 8, 1924,
# read as an error exit, not followed), cells 9 and 10 of R13's record
# read (the boot's foster parent, 20e7: {INT, ffffffff}, {INT, 0}, the
# shoen's range), (max - min) shift_right_32m 20, then 'call 1d92', a
# step routine: 1d93's JMPF 8 (CNDF 3, pu.JMPF8_GOTO_CNDF) falls through
# and 1d94 forms CNDF 1, rassy's 'cond carry' (the short condition
# table's first, HELD-SOURCE name), whose value for this ALU operation
# (ALF 1) no rule decides: the pinned stop.  pimm.py's i_calculate_
# priority_from_minimum has no shoen (Y = X, OURS): the result would not
# be comparable as it stands.
PRIO_SOURCE = """\
:- module pr1.
:- public go/1.
go(A) :- p(X, A), q(X)@priority(*, 100).
p(a, A) :- true | A = x.
q(X) :- true | X = a.
"""
PRIO_CELLS = [
    (0x23, 0x34010000),  # 15  put_value 1,0,0   ; r_r
    (0x23, 0x31030064),  # 16  put_integer 3,0,100   ; r_c16
    (0x22, 0xed030300),  # 17  calculate_priority_from_minimum 3,3,0   ; r_r
    (0x23, 0x13010000),  # 18  set_variable 1,0,0   ; c8_r
    (0x23, 0x6403000e),  # 19  enqueue_goal_with_priority 3, @35
    (0x00, 0x01000000),  # 20  integer 16777216
    (0x23, 0x61020003),  # 21  execute 2, @26
    (0x02, 0x000113e2),  # 22  atom #113e2
    (0x00, 0x00000000),  # 23  integer 0
    (0x24, 0x02000018),  # 24  ; predicate head 02000018
    (0x00, 0x00050000),  # 25  integer 327680
    (0x23, 0x68000002),  # 26  try_me_else 0, @30
    (0x23, 0x800107d2),  # 27  wait_atom #107d2
    (0x23, 0xc1011b3d),  # 28  get_atom 1, #11b3d
    (0x23, 0x60000000),  # 29  proceed 0,0,0   ; no
    (0x23, 0x6902fffa),  # 30  suspend 2, @26
    (0x02, 0x0001087b),  # 31  atom #1087b
    (0x00, 0x00000000),  # 32  integer 0
    (0x24, 0x01000021),  # 33  ; predicate head 01000021
    (0x00, 0x00020000),  # 34  integer 131072
    (0x23, 0xc00107d2),  # 35  get_atom #107d2
    (0x23, 0x60000000),  # 36  proceed 0,0,0   ; no
]


def prio_cells(pc0):
    return list(PRIO_CELLS)


def twovar_cells(pc0):
    return list(TWOVAR_CELLS)


# The compiled programs u3d_compile.py re-makes from their sources (each
# on a fresh load of the prompt checkpoint): (module, source, cells, the
# answer pimm.py gives go(A) at two placements, as pimm.term prints an
# atom of the checkpoint's table on a fresh machine: #100e7 is 'ok' and
# #11b3d 'x', the atoms get_atom carries in the cells).
COMPILED = (('sl2', 'SLICE_SOURCE', 'SLICE_CELLS', '#100e7'),
            ('rl', 'CRRP_SOURCE', 'CRRP_CELLS', '#100e7'),
            ('mv', 'TWOVAR_SOURCE', 'TWOVAR_CELLS', '#11b3d'),
            ('pr1', 'PRIO_SOURCE', 'PRIO_CELLS', '#11b3d'))


def slice_cells(pc0):
    return list(SLICE_CELLS)


def crrp_cells(pc0):
    return list(CRRP_CELLS)


def args_one_var(m, lst):
    """go(A): A unbound (OURS input); the answer A = ok."""
    return [m.new_var()]


def stream_cells(pc0):
    """work::pc's code (STREAM_CELLS) at cell index pc0: position free."""
    return list(STREAM_CELLS)


def args_stream(m, lst):
    """go([1], A, B) (U3d, OURS input): the list of integers, A and B
    unbound, each held once (REFo)."""
    c = m.alloc(2 * len(STREAM_LIST))
    for i, v in enumerate(STREAM_LIST):
        m.mem[c + 2 * i] = (pimm.INT, v)
        m.mem[c + 2 * i + 1] = (pimm.LIST, c + 2 * i + 2) if i + 1 < len(STREAM_LIST) else pimm.NIL
    return [(pimm.LIST, c), m.new_var(), m.new_var()]


PROGRAM_ARGS = args_append2
PROGRAM_CODE = driver_cells
PROGRAMS = {'append2': (args_append2, driver_cells), 'suspend': (args_suspend, driver_cells),
            'stream': (args_stream, stream_cells), 'slice': (args_one_var, slice_cells),
            'crr_proceed': (args_one_var, crrp_cells), 'twovar': (args_one_var, twovar_cells),
            'prio': (args_one_var, prio_cells)}


def pimm_run():
    """driver([a], [], Z1, [b], [], Z2) on pimm.py.  Returns (machine,
    state at the first instruction, steps): each step (pc, cell, lines,
    after), lines the instruction's R / M / A / G / Q lines."""
    m = pimm.Machine()
    code = PROGRAM_CODE(0)
    a = m.alloc(len(code))
    pc0 = a - m.load
    for i, w in enumerate(PROGRAM_CODE(pc0)):
        m.mem[a + i] = w

    def lst(atoms):
        c = m.alloc(2 * len(atoms))
        for i, at in enumerate(atoms):
            m.mem[c + 2 * i] = (pimm.ATOM, at)
            m.mem[c + 2 * i + 1] = (pimm.LIST, c + 2 * i + 2) if i + 1 < len(atoms) else pimm.NIL
        return (pimm.LIST, c)
    args = PROGRAM_ARGS(m, lst)
    return pimm_trace(m, lambda: m.run(pc0, args)) + (pc0,)


def pimm_trace(m, go):
    """Run go() on pimm.py's machine m and return (machine, state at the
    first instruction, steps) as pimm_run describes them (U3e: the IPL's
    run, ref/pu/u3e_ipl.py, is traced the same way)."""
    m.tr = []
    steps, snap, marks = [], {}, []

    def state():
        return {'reg': list(m.reg[:16]), 'argv': list(m.argv[:16]), 'sp': getattr(m, '_sp', None),
                'alt': getattr(m, 'alt', None), 'rq': m.rq}
    orig = m.event

    def event(text):
        if text.startswith('I '):
            if steps:
                steps[-1][3].update(state())
            else:
                snap.update(state())
                snap['mem'] = dict(m.mem)
                snap['rq'] = m.rq
            f = text.split()
            steps.append((int(f[1]), (int(f[2][:2], 16), int(f[2][2:], 16)), [], {}))
            marks.append(len(m.tr) + 1)
        orig(text)
    m.event = event
    go()
    if not steps[-1][3].get('reg'):
        steps[-1][3].update(state())
    for k, st in enumerate(steps):
        end = marks[k + 1] - 1 if k + 1 < len(marks) else len(m.tr)
        st[2].extend(ln for ln in m.tr[marks[k]:end]
                     if ln[:2] in ('R ', 'M ', 'A ', 'G ', 'W ', 'C ', 'S ') or ln == 'Q')
    return m, snap, steps


# U3e: programs whose pimm.py trace is made elsewhere (ref/pu/u3e_ipl.py
# registers the IPL's): prog -> a function returning pimm_run's tuple
PIMM_RUNS = {}


class Prov:
    """Who wrote each scheduler register and memory cell last: the firmware
    (a held word's commit) or the harness."""

    def __init__(self):
        self.reg, self.mem = {}, {}

    def harness(self, p):
        for n in p.r:
            self.reg[('R', n)] = 'harness'
        for n in p.w:
            self.reg[('W', n)] = 'harness'
        for a in p.mem:
            self.mem[a] = 'harness'

    def firmware(self, p, n0):
        for c in p.cycles[n0:]:
            self.commit(c)

    def commit(self, c):
        for (f, n), _v in c['reg_writes']:
            if f in ('R', 'W', 'A'):
                self.reg[(f, n)] = 'firmware'
        for a, _v in c['mem_writes']:
            self.mem[a] = 'firmware'

    def reads(self, p, n0, files=('R', 'W')):
        """Walk the words run since n0 in order: every register-file entry
        (of files) a word read, and every memory cell it read, whose last
        writer was the harness.  Run before firmware(n0)."""
        reg, mem = dict(self.reg), dict(self.mem)
        res = set()
        for c in p.cycles[n0:]:
            for nm, _v in c['reg_reads']:
                if nm[:1] in files and len(nm) == 3:
                    key = (nm[0], int(nm[1:], 16))
                    if reg.get(key, 'harness') != 'firmware':
                        res.add('%s%02x' % key)
            for a, _v in c['mem_reads']:
                if mem.get(a, 'harness') not in ('firmware', 'param', 'csp'):
                    res.add('cell %x' % a)
            for (f, n), _v in c['reg_writes']:
                if f in files:
                    reg[(f, n)] = 'firmware'
            for a, _v in c['mem_writes']:
                mem[a] = 'firmware'
        return res


def other_writes(p, mem0, allowed):
    return ['heap %x: firmware wrote %s' % (a, fmt(p.mem.get(a)))
            for a in PU.changed_cells(p.mem, mem0) if a not in allowed]


def an_unchanged(p, an0, what):
    return ['%s: firmware wrote A%d %s' % (what, i, fmt(p.an.get(i)))
            for i in sorted(set(p.an) | set(an0)) if p.an.get(i) != an0.get(i)]


def run_upto(p, upc, stop):
    """Run held words from upc until the next would be stop (a declared
    boundary inside a routine: the rest is read, not run)."""
    n0 = len(p.trace)
    while upc != stop:
        if upc is None or upc == -1:
            raise PU.Unmodelled(p.trace[-1][0], 'left the routine before %04x' % stop)
        upc = p.step(upc)
    return len(p.trace) - n0


def boot(p, hp, entry=None, params=None, clears=False, full_start=False, cold_ecr=False):
    """start's held words, in place of the old INITIAL stand-in (module
    docstring "The boot").  Returns [(what, words)]; raises Unmodelled."""
    p.ir = START_CELL                               # OURS: start's cell
    p.an[0] = PU.STALE                              # OURS: its operand a (A0), not known
    if LOAD_PARAMS:
        for a, v in PARAMS.items():                 # PIMM.PARAM, as the CSP loads it
            p.mem[a] = (pimm.INT, v)
    if RCNT[0] is not None:
        # rcnt, the reduction-count limit the PMPF-set boot reads at
        # (10 : 16) (20a1-20a3, the rassy-decoding step: csp_system_address_table
        # names (10 : 16) rcnt, HELD-SOURCE); PIMM.PARAM gives no value:
        # OURS (RCNT_SHORT, a short quota to reach the run-out paths).
        p.mem[PU.param_base() + 16] = (pimm.INT, RCNT[0])
    for n, v in sorted(PARAM_OURS.items()):
        # '(10 : N)' cells a run sets itself (no held source gives them;
        # each run's own docs label the value): u3e_ipl's (10 : 42)
        p.mem[PU.param_base() + n] = v if isinstance(v, tuple) else (pimm.INT, v)
    p.mem[0xa0] = PARAM_A0                          # pmp_pes, no PARAM line: the held initialize's word (test_csp_impl)
    p.mem[0xb6] = (pimm.INT, GSEB)
    p.mem[0xb4] = PARAM_B4
    p.mem[0xb7] = (pimm.INT, GSESH)
    # U3d: the refill's 3375 reads W1c (select d, EM1 1c: RULES
    # ['wsel_d_w_em1'], where R0d was read before) into the latch w2,
    # which nothing after it uses: OURS, STALE (a value not known).
    # Injection 'w1c_unset': STOP in the boot at 3375.
    if W1C_STALE:
        p.w[0x1c] = PU.STALE
    done = []
    p.step(PMPF_ENTRY if entry is None else entry)  # the entry's flag word (OURS: which)
    done.append(('%04x PMPF' % (PMPF_ENTRY if entry is None else entry), 1))
    if cold_ecr:
        # the cold start's ECR set-up (200b's call 2038, the writer of
        # cell 10), run where the harness enters: ECR_PINNED
        # MC-OPEN-1 (2026-12-30): 203a-203d's CCF 1b as plain writes of
        # MDR2 at MAR2 (pu.ECR_WRITE_WORDS) and 203f's ALU operation 7 as
        # a - b - 1 (pu.SUB_WITH_ONE_WORDS), word-scoped to this probe
        # (ECR_FILL; injection 'ecr_fill_off' leaves them out)
        added = [(getattr(PU, n), w - getattr(PU, n)) for n, w in ECR_FILL.items() if ECR_ON[0]]
        for st, new in added:
            st |= new
        try:
            done.append(('2038 ECR', p.call(0x2038, limit=200)))
        finally:
            for st, new in added:
                st -= new
    if params is not None:
        # P5b step 4's correction (u3e_ipl.py "The CSP's parameter cells"):
        # the cells the held console processor's ipl/1 puts (bmadr, ihp,
        # stadr, with its tags), and start's heap-top routine reads ihp
        # from them, not from pimm.py's heap pointer
        p.mem.update(params)
        done.append(('204b heap top', p.call(U2.HEAP_TOP)))
    else:
        done.append(('204b heap top', U2.boot_heap_top(p, hp)))
    # U3d third step: 2053's calls from 2065 on (R1b's 3380, then the sized free lists
    # 3382-3395), 2070 (the black export table) and 208e (the GSET).  Not
    # run: 2063 / 2064 (R19's and R1a's refills: check_pu.seed_lists stands
    # in, OURS) and 2056-2062 (2057 reads SC2F c, an immediate by rassy's sc2f/8 arm c, not decoded).
    if SIZED_REFILLS:
        done.append(('2065 refills', p.call(REFILLS_FROM, limit=40000)))
        done.append(('2070 BET', p.call(BET_INIT, limit=40000)))
        done.append(('208e GSET', p.call(GSET_INIT, limit=40000)))
    else:
        done.append(('3380 R1b refill', p.call(R1B_REFILL)))
    if clears:
        # START's own 2056-2061 (after 208e, in its order; START_CLEAR_PROGS)
        done.append(('2056-2061 clears', run_upto(p, START_CLEARS, START_CLEARS_END)))
    if full_start:
        # START 209f-20c0 in the firmware's own order (START_FULL_PROGS; owner,
        # 2026-12-07, "Follow firmware"): wpkbb / wpkbl laid first (OURS)
        for a, v in WPKB.items():
            p.mem[a] = (pimm.INT, v)
        done.append(('209f-20c0 START', run_upto(p, CRR_ARM, START_NET_END)))
    else:
        done.append(('209f-20a8 R11 R16 R15 W1f', run_upto(p, CRR_ARM, CRR_ARM_END)))
    done.append(('20e7 R13 R12 R14', p.call(FP_GOAL)))
    done.append(('202d-2030 R10', p.run(START_TAIL)))
    return done


LOAD_PARAMS = True            # injection 'params_off'
# program -> f() giving {address: (tag, value)}: the IPL's parameter cells
# as the held CSP puts them (u3e_ipl.py's 'ipl'); a program not here: the
# U2 / U3 runs' INT heap pointer (U2.boot_heap_top)
BOOT_PARAMS = {}
RCNT = [None]                 # rcnt at (10 : 16), OURS when set (boot())
PARAM_OURS = {}                # (10 : N) -> value, set by a run (u3e_ipl), boot()
RCNT_SHORT = 0x11             # the old crr: slice and crr_proceed run out of it
CRR_SHORT = [None]            # crr after the boot's arm, OURS when set (boot())
# The rassy-decoding step: 2039's SC2F c is decoded (pu.sc2_imm_rassy),
# so the probe no longer reads a register R0c; CCF 1b's rule stays the
# gap (rassy names it only).  The earlier record follows.
# Cell 10's writer: the cold start 2000 -> 200b -> call 2038, whose
# 203a-203d write [38], [3c], [3a] and [10] := 318 through CCF 1b, rassy's
# 'unify_write mar2 mdr2' (each word reads [MAR2] too).  Run (main(),
# COLD_ECR): STOP at 203a, CCF 1b not modelled.  No plain-write reading
# is taken: the name says a unifying write, whose rule on the cell's old
# contents no held source gives; and 2039 loads 'R0c' (SC2F c: an immediate, below).
# U3d fourth step (census, scratch, image 2 words not JMPF 1): CCF 1b is
# the only unify_write code used (18 / 19 / 1a: 0 words; undo 05 and
# reset_TRB 06: 0; read_TRB_top 07: 6 words), in 20 words (0325, 2015,
# 2016, 203a-203d, 2159, 2913, 2a16, 2a17, 2a24, 2a26, 583b, 5937, 594c,
# 5959, 596f, 5999, 6330).  Dumped: MAR2 is an S1 immediate (EM1, or
# EM3 at 594b-5998), cells 08-3c, area 5's 'Extended Control Registers',
# in the word or the one before, except 2a24 (W05, WRBF set, EM1 3c).
# '2039 MDR2 <- R0c' is SC2F c, which rassy's sc2f/8 arm c (@264d) prints
# as a hex number built from EM1, EM2 and EM3 (em1_not_free and
# em2_not_free set, two convert_to_hex calls): an immediate, not a
# register (HELD-SOURCE that it is one; the bit assembly is not decoded,
# so pu.py still reads it as R0c and nothing is changed here).  So R0c
# needs no writer; 2057 (2056-2062) is the same SC2F c.  The stop stays
# (ECR_PINNED): CCF 1b's rule is the gap.
COLD_ECR = False
# F3 family (C), 2026-12-07 (ref/pu/readme/u3e.md "the event arm past
# 4828"): START's 2056-2061, after 208e's call (GSET) in its own order,
# fill the multi-packet queue area [be] - 40 .. (240 words) through 2059's
# call 209b, and the four hash tables behtb, bihtb, srhtb, sridhtb (2099
# with MAR1 := a9, ad, c9, cb: each mask cell, its base the cell before)
# with {ATOMo, 0}: 6720 writes, 6750 words, HELD words in START's order.
# Run for the programs in START_CLEAR_PROGS (u3e_ipl.py adds 'ipl'); 2062's
# jump 6323 is not run (the boot goes on at 209f as before).  The packet
# arm's import-table lookup (1f61, bihtb) reads these cells.  Pins
# unchanged with it (u3e 1148/1157); injection 'start_clears_off'.
START_CLEARS, START_CLEARS_END = 0x2056, 0x2062
START_CLEAR_PROGS = set()
# Owner decision, 2026-12-07, in-session, on the (10 : 68) question ("START
# in its own order zeroes the OURS atom supply"): "Follow firmware".  For
# the programs in START_FULL_PROGS (u3e_ipl.py adds 'ipl') the boot runs
# START's 209f-20c0 whole, the network set-up 20a8-20c0 included, in the
# firmware's order, and accepts what follows: 20b4 writes (10 : 68) :=
# {INT, 0} over the OURS atom supply.  20aa reads [b8] wpkbb; both b8 and
# b9 are laid (u3e_packet's wpkb_unlaid); WPKB's values are OURS (no held source gives them:
# ref/pu/u3e_packet.py WPKBB's note): a0020000 / a0027fff, the read
# buffer's size past the SCSI records.  START_NET_END: 20c0's return.
START_FULL_PROGS = set()
START_NET_END = 0x20c0
WPKB = {0xb8: 0xa0020000, 0xb9: 0xa0027fff}
# MC-OPEN-1 (2026-12-30): with ECR_FILL the probe's 2038 runs to its
# return (203a-203d write [38] := 3c1, [3c] := ffffffff, [3a] :=
# ffffffff, [10] := 1800) and crr_proceed runs 26 of 26 after it: no
# stop.  Was '203a: CCF 1b (rassy unify_write mar2 mdr2): not modelled'
# (injection 'ecr_fill_off' gives it back).
ECR_PINNED = None
ECR_PINNED_OLD = '203a: CCF 1b (rassy unify_write mar2 mdr2): not modelled'
# ECR_ON[0] False (ref/pu/u4_lockstep.py sets it): no ECR_FILL, no cold
# start in the short run, and the old pins (ECR_PINNED_OLD,
# CRRP_PINNED_OLD), so the Bluespec PU's lockstep script stays as it was:
# the bench's word sets (bsv/PimKl1PuWords.bsv) come from pu.py's base
# sets and the blt / fam / pkt harnesses, and this fill is in none of
# them.  Mirroring it (203a-203d into wEcrWrite, 203f into wSub1) is the
# F5 catch-up's (plan decision 2).
ECR_ON = [True]
# MC-OPEN-1 (2026-12-30; ref/pu/readme/f4.md "F4, the gap rows MC-F4 /
# MC-OPEN", section 2): the probe's word-scoped fill.  CCF 1b at 203a-203d
# = a plain write of MDR2 at MAR2: TR-709 (the PIM/m CU chip) Table 1, PDF
# p. 24, prints unify_write (code 18) as a write plus an unconditional push
# of the address onto the trail buffer (PDF p. 16), no compare of the
# old contents; 1b is rassy's 'unify_write mar2 mdr2' (the port variant:
# INFERENCE); the push is not modelled (its one reader, read_TRB_top CCF
# 07, is not run).  203f = sub_with_one, a - b - 1 (family (D)'s reading,
# filled at six F4 words).  Filled only while the probe's 2038 runs.
ECR_FILL = {'ECR_WRITE_WORDS': {0x203a, 0x203b, 0x203c, 0x203d},
            'SUB_WITH_ONE_WORDS': {0x203f}}
# MC-RUN-crr_proceed_short (2026-12-30): the short crr_proceed run takes
# the cold start's 2038 too (the firmware's own order: 2000 -> 200b's call
# 2038 before the harness's entry), so cell 10 is the held words' value
# ({INT, 1800}, 203d) when 219e reads it: STOP 16 at 219f -> at 2278 (JMPF 8
# 'goto if', F4's word-scoped pk_jmpf8).  Injection 'ecr_short_off' (the old
# pin).  With 2278 read as F4 reads it (RUNOUT_FILL below) the run-out
# writes heap cells pimm.py does not (e0008053 := 9, e0008056 := 10000);
# since 2027-01-01 declared against pimf's run-out step
# (declare_runout_charge), and the run carried to the end.
ECR_SHORT_PROGS = {'crr_proceed', 'slice'}
# MC-RUN-crr_proceed_short / slice_short (2027-01-01): in the short runs
# 2278 (proceed's run-out arm, 217d's call 219b: the JMPF 8 on ECR cell
# 10's bit 0) is read as F4 reads it (f4_count 'pk_jmpf8',
# pu.JMPF8_FAMA_WORDS, 'goto if'; held on the F4 carried boot, injection
# f4_count off_pk_jmpf8).  Word-scoped, as ECR_FILL; NOT discriminated
# here (JMPF8_FAMA_NOT gives 33 of 33 too: cell 10's bit 0 decides only
# whether 21a1 sets pstr bit 19, which nothing in these runs reads).  With
# it crr_proceed_short's proceed at 16 runs the run-out arm (95 words),
# whose cells in the foster parent's record pimm.py does not write:
# declare_runout_charge checks them against ref/pimf.  Injection
# 'runout_fill_off'.
RUNOUT_FILL = {'JMPF8_FAMA_WORDS': {0x2278}}
ECR_BOOT_WORDS = {'2038': 9}      # the boot's extra step there (2038 to its return)
SIZED_REFILLS = True          # injection 'refills_off'
REFILLS_FROM, BET_INIT, GSET_INIT = 0x2065, 0x2070, 0x208e
W1C_STALE = True              # injection 'w1c_unset'
BOOT_CRR = [None]             # R15 after the boot (run() sets it)
REFILL_RECORDS = 8            # 3380's records (observed); the boot pops 3 (R13, R14, R10)


def boot_check(p, hp):
    """The boot's records: R13 (the foster parent), R14 (the boot goal)
    and R10 come off R1b's refill, which carved REFILL_RECORDS 16-cell
    records from the heap top hp; the rest stay on R1b, chained through
    cell 0 to nil."""
    fails = []
    recs = [hp + 16 * k for k in range(REFILL_RECORDS)]
    got = [(n, p.r.get(n)) for n in (0x13, 0x14, 0x10)]
    if [w[1] if isinstance(w, tuple) else None for _, w in got] != recs[:3]:
        fails.append('boot: R13 / R14 / R10 %s, want the refill\'s first three records %s'
                     % (', '.join(fmt(w) for _, w in got), ', '.join('%x' % a for a in recs[:3])))
    a, rest = p.r.get(0x1b), []
    while isinstance(a, tuple) and a != NIL and len(rest) < 64:
        rest.append(a[1])
        a = p.mem.get(a[1])
    if rest != recs[3:] or a != NIL:
        fails.append('boot: R1b\'s list %s (end %s), want %s'
                     % (' '.join('%x' % r for r in rest), fmt(a), ' '.join('%x' % r for r in recs[3:])))
    if SIZED_REFILLS:
        fails += sized_check(p, hp + 16 * REFILL_RECORDS)
    return fails


# U3d third step: the sized free lists 2065's calls leave (observed, pinned): the list
# head at 1a0 + N (f3p .. f8p, f32p .. f256p, the CSP's names), records of
# N cells carved in order from the heap top R1b's left, each cell 0 the
# link to the next (3367's write_stack: RULES['ccf_load_over_step']), nil
# at the end.  N: (records, cells each).
SIZED_PINNED = {3: (8, 3), 4: (8, 4), 5: (8, 5), 6: (8, 6), 7: (8, 7), 8: (8, 8),
                0xa: (4, 0x20), 0xb: (1, 0x40), 0xc: (1, 0x80), 0xd: (1, 0x100)}


def sized_check(p, top):
    fails = []
    for n, (count, size) in sorted(SIZED_PINNED.items()):
        want = [top + size * k for k in range(count)]
        top += size * count
        got, a = [], p.mem.get(PU.param_base() + n)
        while isinstance(a, tuple) and a != NIL and len(got) < 64:
            got.append(a[1])
            a = p.mem.get(a[1])
        if got != want or a != NIL:
            fails.append('boot: the size-%d free list [%x] %s (end %s), want %s'
                         % (size, PU.param_base() + n, ' '.join('%x' % r for r in got), fmt(a),
                            ' '.join('%x' % r for r in want)))
    return fails


def chain(p, w):
    """R14's queue as a list of records (cell 15 links, nil-ended)."""
    out = []
    while w and w[0] == HOOKO and len(out) < 64:
        out.append(w[1])
        w = p.mem.get(w[1] + 15)
    return out if w == NIL else out + [('end', w)]


R16_COUNTS_SUSPENDED = True   # injection 'r16_queue_only'
R16_COUNTS_PRIO = True        # injection 'r16_no_prio' (F3 (C): enqueue_goal_with_priority's goal uncounted)


def r16_check(p, what, susp=0):
    """R16 (ccc) = the queue's length + 1 (the running goal): held at the
    boot (20a1 R16 := 2 with 2104's one queued record).  U3 third step:
    + the goals suspended (susp), which suspend's held path 1c08-2224
    leaves counted (it does not write R16): ccc counts the live goals,
    ready, running or waiting (INFERRED: the name 'ccc', rassy's, read
    as a child count, which a shoen needs to see its goals finish; R16
    is 3 after the suspend with one goal queued).  Injection
    'r16_queue_only' (the step-2 reading): FAIL at the suspend."""
    q = chain(p, p.r.get(0x14))
    r16 = p.r.get(0x16)
    hi = prio_goals(p) if R16_COUNTS_PRIO else 0     # F3 (C): the higher priority entries' goals
    n = len(q) + 1 + (susp if R16_COUNTS_SUSPENDED else 0) + hi
    if not r16 or r16[1] != n:
        return ['%s: R16 %s, queue length %d + 1 + %d suspended + %d on higher entries'
                % (what, fmt(r16), len(q), susp, hi)]
    return []


def run(verbose=False, entry=None, prog=None):
    # RUNOUT_FILL: word-scoped to the short runs (ECR_ON, CRR_SHORT set)
    added = [(getattr(PU, n), w - getattr(PU, n)) for n, w in RUNOUT_FILL.items()
             if ECR_ON[0] and CRR_SHORT[0] is not None]
    for st, new in added:
        st |= new
    try:
        return run_prog(verbose, entry, prog)
    finally:
        for st, new in added:
            st -= new


def run_prog(verbose=False, entry=None, prog=None):
    globals().update(PROGRAM_ARGS=PROGRAMS[prog or 'append2'][0],
                     PROGRAM_CODE=PROGRAMS[prog or 'append2'][1])
    m, s0, steps, pc0 = PIMM_RUNS.get(prog, pimm_run)()
    p = PU.PU()
    p.mem.update(s0['mem'])
    if (prog or 'append2') in CELL_201_PROGS or slice_fw_on(prog):
        p.mem[SLICE_R04] = CELL_201                 # INFERENCE (OURS placement): CELL_201
    check_pu.seed_lists(p, U2.NFREE)
    U2.seed_execute(p)
    p.flags.update(SUSP_FLAGS)                      # OURS: no interrupt pending
    p.sreg.update(SREG_OURS)                        # OURS: istr 0 (SREG_OURS)
    out = {'done': 0, 'matched': 0, 'words': 0, 'stop': None, 'fail': None, 'picks': 0,
           'dispatched': 0, 'empty': 0, 'boot_pick': 0, 'residual': [], 'boot': None,
           'boot_residual': None, 'boot_stop': None, 'boot_words': None,
           'prog_residual': set(), 'skipped': [], 'suspends': 0, 'wakes': 0,
           'mergers': 0, 'susp_residual': [], 'slices': 0,
           'ok_steps': [], 'ran_earlier': 0, 'ran_earlier_steps': []}
    prov = Prov()
    prov.harness(p)
    FRESH.clear()
    READ_SINGLE.clear()
    READ_DEREF.clear()
    PMV_DEREF.clear()
    DEREF_PAIRS.clear()
    del FREED[:]
    CARRIED.clear()
    del REFILLS[:]
    del SUSP_PUSHES[:]
    if LOAD_PARAMS:                                 # PIMM.PARAM's cells: sourced (PARAMS)
        prov.mem.update((a, 'param') for a in PARAMS)
    hp, params = m.hp, None
    if prog in BOOT_PARAMS:
        params = BOOT_PARAMS[prog]()
    if params is not None:                          # the CSP's cells: sourced (u3e_ipl.py)
        prov.mem.update((a, 'csp') for a in params)
        hp = params[U2.param_hp()][1]
    out['pu'] = p
    try:
        done = boot(p, hp, entry, params, clears=prog in START_CLEAR_PROGS,
                    full_start=prog in START_FULL_PROGS,
                    cold_ecr=COLD_ECR or ECR_ON[0] and CRR_SHORT[0] is not None and prog in ECR_SHORT_PROGS)
    except PU.Unmodelled as e:
        out['boot_stop'] = str(e)
        print('STOP boot: %s' % e)
        return out, len(steps)
    out['boot'] = done
    BOOT_CRR[0] = p.r.get(0x15)
    out['boot_words'] = dict((w.split()[0], k) for w, k in done)
    out['boot_residual'] = sorted(prov.reads(p, 0, ('R', 'W', 'A')))
    prov.firmware(p, 0)
    globals().update(BOOTREC=p.r[0x14][1] if p.r.get(0x14, (0,))[0] == HOOKO else None)
    print('boot: %s; %d held words' % (', '.join('%s (%d)' % d for d in done),
                                       sum(n for _, n in done)))
    for n in SUSP_STALE:                            # OURS: not known (SUSP_STALE)
        p.r[n] = PU.STALE
        prov.reg[('R', n)] = 'harness'
    if CRR_SHORT[0] is not None:
        # the rassy-decoding step: the reset arm's crr is 20a6's immediate,
        # 1000000 (wtcsu), which these programs never run out of; the
        # run-out paths are reached with crr := CRR_SHORT after the boot
        # (OURS, the harness's write: a residual R15)
        p.r[0x15] = (pimm.INT, CRR_SHORT[0])
        prov.reg[('R', 0x15)] = 'harness'
    for f in AFTER_BOOT:                            # injections
        f()
    for n, v in POST_BOOT.items():                  # injections
        if v is None:
            v = p.r[n]                              # the same value, rewritten
        elif v == 'plus1':
            v = (p.r[n][0], p.r[n][1] + 1)
        p.r[n] = v
        prov.reg[('R', n)] = 'harness'
    for i, w in enumerate(s0['reg']):
        p.an[i] = w                                 # OURS: the first goal's arguments
    r16_bad = boot_check(p, (hp + 15) & ~15) + r16_check(p, 'after the boot')
    rn = check_pu.Rename()
    for a in s0['mem']:
        rn.f2p[a] = rn.p2f[a] = a
    fw2pg, pg2fw = {}, {}                           # goal records: firmware <-> pimm.py
    prev_after = s0
    if r16_bad:
        out['fail'] = (-1, None, 'boot', r16_bad)
        print('FAIL boot: %s' % '; '.join(r16_bad))
        steps = []
    skip_to = 0
    # pimm.py's suspends: how many variable cells each hooks (M lines with
    # a HOOK tag; the twovar pin wants 2, two distinct variables)
    out['pimm_hooks'] = [len({ln.split()[1] for ln in st[2] if ln.startswith('M ')
                              and int(ln.split()[2][:2], 16) & ~1 == HOOKO & ~1})
                         for st in steps if cell_name(p, st[1]) == 'suspend']
    PIMM_NOW['reg'] = dict(enumerate(s0['reg']))
    PIMM_NOW['mem'] = dict(s0['mem'])
    del FW_RAN[:]
    RAN_EARLIER_SKIP.clear()
    for k, (pc, cellv, lines, after) in enumerate(steps):
        pimm_now_step(m, lines)
        RUN_CTX.update(steps=steps, k=k)
        if k in RAN_EARLIER_SKIP:                   # declared: RAN_EARLIER
            out['ran_earlier_steps'].append((k, pc, RAN_EARLIER_SKIP[k]))
            print('ranb %2d %5d %-22s run earlier in the firmware\'s order, as %s'
                  % (k, pc, cell_name(p, cellv), RAN_EARLIER_SKIP[k]))
            if k == len(steps) - 1:
                # pimm.py's end; the firmware has dispatched the boot goal,
                # whose code no held source gives (BOOT_CODE_STOP)
                bc = p.r.get(R_PC)
                out['stop'] = (k + 1, None, BOOT_CODE_STOP, BOOT_CODE_WHY % (bc[1] if bc else 0))
                print('STOP %2d %5s %-22s %s' % (k + 1, '-', BOOT_CODE_STOP, out['stop'][3]))
                if (prog or 'append2') in PROBE_PROGS:
                    # the last pinned point stays here; PROBE 202 runs on, apart
                    probe_segment(p, k + 1, out, prov, verbose)
            continue
        if k < skip_to:                             # declared: guard_to_alt
            out['skipped'].append((k, pc))
            print('skip %2d %5d (pimm.py only: the firmware failed the guard to the'
                  ' alternative)' % (k, pc))
            continue
        p.ir, p.pc = cellv, m.load + pc
        p.r[R_PC] = (COD, (m.load + pc + 1) & 0xffffffff)
        prov.reg[('R', R_PC)] = 'harness'
        r04_0 = p.r.get(R_PC)
        after['next_pc'] = steps[k + 1][0] if k + 1 < len(steps) else None
        # put_reused_structure always sets sp (U3d: the new cells can lie
        # where the old sp pointed, so a compare of the values misses it)
        after['sp_moved'] = after.get('sp') != prev_after.get('sp') or \
            cell_name(p, cellv) == 'put_reused_structure' or \
            cell_name(p, cellv) in FRESH_CELLS
        after['r02_0'] = p.r.get(SU.R_SP)
        name = '?'
        n0 = len(p.trace)
        ns0 = len(p.sreg_log)
        an0, mem0, r0 = dict(p.an), dict(p.mem), dict(p.r)
        flags0, w1f0, istr0, nwr0 = dict(p.flags), p.w.get(0x1f), p.sreg.get('istr'), len(p.writes)
        base = None
        stop = None
        try:
            name = SU.decode(p)
            base = SU.base(name)
            prov_bad = check_provenance(p, prov) if base == 'proceed' else []
            p.run(SU.setup(p, name), limit=STEP_LIMIT.get(base, 2000))
        except (PU.Unmodelled, KeyError) as e:
            stop = str(e)
        nw = len(p.trace) - n0
        out['words'] += nw
        if base == 'otherwise' and OTHERWISE_SUSPENDS and not stop and any(
                w == (pimm.INT, SUSPENDED) for w in m_lines(m, lines).values()):
            base = 'suspend'        # OTHERWISE_SUSPENDS: compared as a suspend
        for f in STEP_POKES:                        # injections
            f(p, name)
        if base == 'proceed':
            out['residual'].append(sorted(prov.reads(p, n0)))
        elif base == 'suspend' or any(ln.startswith('W ') for ln in lines):
            # the suspend and the wake: what their held path reads that the
            # harness wrote last (cells pimm.py's memory holds apart)
            out['susp_residual'].append(('suspend' if base == 'suspend' else 'wake (%s)' % base,
                                         sorted(r for r in prov.reads(p, n0, ('R', 'W', 'A'))
                                                if not (r.startswith('cell ') and int(r[5:], 16)
                                                        in s0['mem']))))
            out['prog_residual'] |= set(r for r in prov.reads(p, n0) if r != 'R04' and not (
                r.startswith('cell ') and int(r[5:], 16) in s0['mem']))
        else:                                       # the rest of the program (s0's cells: declared)
            out['prog_residual'] |= set(r for r in prov.reads(p, n0) if r != 'R04' and not (
                r.startswith('cell ') and int(r[5:], 16) in s0['mem']))
        prov.firmware(p, n0)
        empty = base == 'proceed' and not any(ln.startswith('G ') for ln in lines)
        if stop and not (empty and stop.startswith('%04x:' % U2.EMPTY_STOP)):
            out['stop'] = (k, pc, name, stop)
            print('STOP %2d %5d %-22s %s' % (k, pc, name, stop))
            if verbose:                 # the stopped instruction's words, as for 'ok'
                for c in p.cycles[n0:]:
                    print('      %04x %016x' % (c['micro_pc'], c['microword']))
            break
        out['done'] += 1
        rl = [ln for ln in lines if ln[:2] in ('R ', 'M ')]
        if base in SET_ONE:
            fails = cmp_set_value(p, rn, lines, an0, mem0, r0, base)
        elif base in ('set_variable', 'set_marked_variable'):
            fails = cmp_set_variable(p, m, rn, lines, after, name, an0, mem0, r0)
        elif base == 'enqueue_goal':
            fails = cmp_enqueue(p, m, rn, lines, after, prev_after, an0, mem0, r0, fw2pg, pg2fw, n0)
        elif base == 'enqueue_goal_external' and EGE_AS_ENQUEUE:
            fails = cmp_enqueue_external(p, m, rn, lines, after, prev_after, an0, mem0, r0,
                                         fw2pg, pg2fw, n0, pc, cellv)
        elif base == 'enqueue_goal_with_priority' and EGP_DECLARE:
            fails = cmp_enqueue_priority(p, m, rn, lines, after, prev_after, an0, mem0, r0,
                                         fw2pg, pg2fw, n0, pc, cellv)
        elif base == 'execute_external' and EEX_DECLARE:
            fails = cmp_execute_external(p, m, rn, lines, after, name, an0, mem0, pc, cellv,
                                         r04_0, n0)
        elif base == 'proceed':
            out['picks'] += 1
            kind, fails = cmp_proceed(p, m, rn, lines, after, an0, mem0, r0, fw2pg, pg2fw,
                                      steps[k + 1][0] if k + 1 < len(steps) else None, n0)
            fails = prov_bad + fails
            if RUNOUT_PIMF[0] and CRR_SHORT[0] is not None and runout(r0):
                fails = declare_runout_charge(p, m.load + pc, r0, an0, mem0, flags0, w1f0, istr0,
                                              p.writes[nwr0:], fails)
            out[kind] += 1
            empty = kind
        elif base == 'suspend':
            out['picks'] += 1
            out['suspends'] += 1
            kind, fails = cmp_suspend(p, m, rn, lines, after, an0, mem0, r0, fw2pg, pg2fw,
                                      steps[k + 1][0] if k + 1 < len(steps) else None, n0)
            out[kind] += 1
            empty = kind
        elif base == 'execute' and SLICE_SLOW in [u for u, _ in p.trace[n0:]]:
            out['slices'] += 1
            fails = cmp_execute_slice(p, m, rn, lines, after, an0, mem0, r0, fw2pg, pg2fw, n0)
            base = 'slice'
        elif base == 'execute' and SLIT_ARM in [u for u, _ in p.trace[n0:]]:
            fails = cmp_execute_slit(p, m, rn, lines, after, an0, mem0, r0, fw2pg, pg2fw, n0)
            base = 'slit'
        elif any(ln.startswith('W ') for ln in lines):
            woken = [m.load + int(ln.split()[1]) for ln in lines if ln.startswith('W ')]
            out['wakes'] += len(woken)
            wm = DECLARE_WAKE_MERGER and (merger_lines(lines)
                                          or REUSE_ARM in [u for u, _ in p.trace[n0:]])
            if wm:
                prepair_merger(p, m, rn, lines, mem0)
            fails = cmp_wake(p, m, rn, lines, woken, an0, mem0, r0, fw2pg, pg2fw)
            if wm:
                fails = declare_merger_unify(p, m, rn, mem0, fails)
            fails += U2.compare_next_pc(p, m, pc, after, name, r04_0)
            base = 'wake'
        else:
            nv = pair_new_vector(p, m, rn, lines) \
                if DECLARE_NEW_VECTOR and base == 'new_vector' and not stop else None
            mg = pair_merger(p, m, rn, lines, pc) if DECLARE_MERGER and base == 'merge' else None
            if base in REG_PAIR_FIRST:
                reg_pair_first(p, rn, lines)
            # the merger's arm in a get_value (DECLARE_WAKE_MERGER)
            um = DECLARE_WAKE_MERGER and base in ('get_value', 'get_bound_value') \
                and (merger_lines(lines) or REUSE_ARM in [u for u, _ in p.trace[n0:]])
            if um:
                prepair_merger(p, m, rn, lines, mem0)
            fails = U2.compare(p, m, rn, rl, after, name, an0, mem0)
            if um:
                fails = declare_merger_unify(p, m, rn, mem0, fails)
            if nv:
                fails = declare_new_vector(p, rn, nv, fails)
            if mg:
                fails = declare_merger_pop(p, mg, mem0, declare_merger(p, rn, mg, fails))
                if MERGERS_IN_R16:
                    out['mergers'] += 1
            if base == 'new_vector' and DECLARE_SIZED_POP and NV_SIZED_POP:
                fails = declare_sized_pop(p, mem0, fails, 'y')
            if DECLARE_COL_FREE and (base in DEREF_GUARD_OPS or base in COL_FREE_OPS):
                fails = declare_col_free(p, an0, mem0, r0, fails)
            if base == 'set_vector_element' and DECLARE_SVE_OLD_DEREF:
                fails = declare_sve_old_deref(p, m, rn, an0, r0, n0, fails)
            if base == 'collect_list':
                fails = declare_collect_list(p, an0, mem0, r0, fails)
            if base == 'collect_vector':
                fails = declare_collect_vector(p, an0, mem0, fails)
            if base == 'calculate_priority_from_minimum' and DECLARE_PRIO_FORMULA:
                fails = declare_prio_formula(p, an0, fails)
            if base == 'get_value' and DECLARE_GV_ATOM_MRB:
                fails = declare_gv_atom_mrb(p, n0, fails)
            if DECLARE_DEREF_REG and base in DEREF_GUARD_OPS:
                del DEREF_NEW[:]
                fails = declare_deref_reg(p, an0, fails, mem0)
                if CARRY_DEREF_REG:
                    pair_deref_reg(p, m, DEREF_NEW)
            if base in GUARD_OPS:
                fails = declare_susp_push(p, r0, fails)
            if base == 'display_console':
                fails += cmp_console(p, m, rn, lines, ns0)
            ran = [u for u, _ in p.trace[n0:]]
            refo_row = base == 'put_marked_value' and PMV_REFO_ROW in ran \
                or base == 'set_marked_value' and SMV_REFO_ROW in ran \
                and smv_y_tag(p, an0) == pimm.REF
            if refo_row and DECLARE_PMV_REFO_FREE:
                fails = declare_col_free(p, an0, mem0, r0, fails)
            refx_row = base == 'set_marked_value' and DECLARE_SMV_REFX \
                and SMV_REFX_ROW in ran and not refo_row
            if base == 'set_marked_value':
                fails = declare_set_marked(p, m, rn, lines, r0, fails, refo_row or refx_row,
                                           'refx row' if refx_row else 'refo walk')
            if base in ('put_marked_value', 'set_marked_value') and DECLARE_MARKED_CARRIED:
                fails = declare_marked_carried(p, m, fails, refo_row and DECLARE_PMV_REFO
                                               or refx_row,
                                               'set_marked_value refx row' if refx_row
                                               else 'put_marked_value refo row')
            if base not in ('put_marked_value', 'set_marked_value'):
                CARRIED.difference_update(int(ln.split()[1]) for ln in lines
                                          if ln.startswith('R '))
            if DECLARE_FRESH_MRB and base == 'put_reused_structure':
                if PAIR_FRESH_SAME:
                    pair_fresh_same(p, rn, lines, p.ir_field('z'))
                fails = declare_fresh_mrb(p, rn, lines, after, fails)
            if base in FRESH_CELLS:                 # U3e: U1's 'mrb' and the sized pop
                if PAIR_FRESH_SAME:
                    pair_fresh_same(p, rn, lines, FRESH_CELLS[base])
                if DECLARE_FRESH_MRB and base != 'put_list':    # put_list: no 'mrb' since F1's close
                    fails = declare_fresh_mrb(p, rn, lines, after, fails, FRESH_CELLS[base])
                if DECLARE_SIZED_POP:
                    fails = declare_sized_pop(p, mem0, fails)
            if (DECLARE_FRESH_MRB and FRESH) or READ_SINGLE or PMV_DEREF or DEREF_PAIRS:
                fails = carried_fresh_mrb(p, rn, fails)
            if DECLARE_READ_INDIRECT and base in ('read_variable', 'read_variable_without_deref'):
                fails = declare_read_indirect(p, m, rn, lines, after, mem0, fails)
            if base == 'read_variable' and DECLARE_READ_DEREF:
                fails = declare_read_deref(p, m, rn, lines, after, mem0, r0, fails)
            if base == 'read_variable':
                fails = declare_read_single(p, rn, lines, after, mem0, fails)
            if base == 'new_atom' and DECLARE_ATOM_SUPPLY:
                fails = declare_atom_supply(p, m, fails)
            j = guard_to_alt(p, m, steps, k, r0) if DECLARE_GUARD_ALT else None
            if j is not None:
                skip_to = j
            else:
                fails += U2.compare_next_pc(p, m, pc, after, name, r04_0)
        if DECLARE_R19_REFILL and R19_REFILL in [u for u, _ in p.trace[n0:]]:
            fails = declare_r19_refill(p, r0, fails)
        if base in ('enqueue_goal', 'enqueue_goal_external', 'enqueue_goal_with_priority',
                    'proceed', 'suspend', 'wake', 'slice', 'slit') or base == 'merge' and DECLARE_MERGER:
            fails += r16_check(p, name, out['suspends'] - out['wakes'] + out['mergers'])
        if UNPAIR_FREED:
            # the freed cells' pairings end (UNPAIR_FREED)
            for c in FREED:
                pa = rn.f2p.pop(c, None)
                if pa is not None and rn.p2f.get(pa) == c:
                    del rn.p2f[pa]
                    print('      declared: cell %x unpaired from pimm.py %x (freed, unpair_freed)'
                          % (c, pa))
            del FREED[:]
        if fails:
            out['fail'] = (k, pc, name, fails)
            print('FAIL %2d %5d %-22s %d words: %s' % (k, pc, name, nw, '; '.join(fails)))
            break
        out['matched'] += 1
        out['ok_steps'].append((k, SU.base(name), out['picks']))
        print('ok   %2d %5d %-22s %d words%s' % (k, pc, name, nw,
                                                ('  pick %d%s' % (out['picks'], {
                                                    'empty': ' (empty)', 'boot_pick': ' (the boot goal:'
                                                    ' firmware only)'}.get(empty, '')))
                                                if base in ('proceed', 'suspend') else ''))
        if verbose:
            for c in p.cycles[n0:]:
                print('      %04x %016x' % (c['micro_pc'], c['microword']))
        if PG_SWAP and base == 'enqueue_goal' and len(pg2fw) == 2:
            (g1, f1), (g2, f2) = list(pg2fw.items())     # injection: the map crossed
            pg2fw.update({g1: f2, g2: f1})
            fw2pg.update({f1: g2, f2: g1})
        if POKE is not None and k == POKE[0]:
            p.mem[p.r[0x10][1] + POKE[1]] = POKE[2]
            prov.mem[p.r[0x10][1] + POKE[1]] = 'harness'
        if RESEED is not None and k == RESEED:
            p.r[0x14] = tuple(p.r[0x14])            # injection: the harness writes R14
            prov.reg[('R', 0x14)] = 'harness'
        prev_after = after
        if base == 'slit':
            nxt = steps[k + 1][0] if k + 1 < len(steps) else None
            if SLICE_R04 not in p.mem:
                # as the slice: the firmware's next KL1 instruction is at cell 201
                out['stop'] = (k + 1, nxt, SLIT_STOP, '4c15 ends with R04 = 201 after the slit'
                               ' event\'s requeue: the next KL1 instruction is at cell 201, which'
                               ' no held source gives')
                print('STOP %2d %5s %-22s %s' % (k + 1, out['stop'][1], SLIT_STOP, out['stop'][3]))
                break
            # CELL_201 placed: the firmware runs on in its own order until it
            # takes the requeued goal up again at pimm.py's next instruction
            seg = fw_segment(p, m, k, r0[0x10][1], None if nxt is None else m.load + nxt,
                             out, prov, verbose)
            if seg:
                out['stop'] = (k + 1, nxt) + seg
                print('     (the run stops in the firmware-order segment: %s %s)' % seg)
                break
            if (prog or 'append2') in REJOIN_STOP_PROGS:
                out['stop'] = (k + 1, nxt, REJOIN_STOP, REJOIN_STOP_WHY)
                print('STOP %2d %5s %-22s %s' % (k + 1, nxt, REJOIN_STOP, REJOIN_STOP_WHY))
                break
        if base == 'slice' and slice_fw_on(prog) and SLICE_R04 in p.mem:
            nxt = steps[k + 1][0] if k + 1 < len(steps) else None
            seg = fw_segment(p, m, k, r0[0x10][1], None if nxt is None else m.load + nxt,
                             out, prov, verbose, switch=False)
            if seg:
                out['stop'] = (k + 1, nxt) + seg
                print('     (the run stops in the firmware-order segment: %s %s)' % seg)
                break
            continue
        if base == 'slice':
            # the firmware's next KL1 instruction is at cell 201 (R04, 4d01)
            if SLICE_R04 in p.mem:              # the pin's claim: nothing wrote cell 201
                out['fail'] = (k + 1, None, SLICE_STOP, ['cell %x written: %s'
                                                         % (SLICE_R04, fmt(p.mem[SLICE_R04]))])
                print('FAIL    cell %x was written (%s): the pin does not hold'
                      % (SLICE_R04, fmt(p.mem[SLICE_R04])))
                break
            out['stop'] = (k + 1, steps[k + 1][0] if k + 1 < len(steps) else None,
                           SLICE_STOP, '4c15 ends with R04 = 201: the next KL1 instruction'
                           ' is at cell 201, which no held source gives (pinned)')
            print('STOP %2d %5s %-22s %s' % (k + 1, out['stop'][1], SLICE_STOP,
                                             out['stop'][3]))
            break
    print('scheduler state read at each pick whose last writer is the harness (OURS): %s'
          % '; '.join('pick %d %s' % (i + 1, ', '.join(r) or 'none')
                      for i, r in enumerate(out['residual'])))
    print('held state read by the boot whose last writer is the harness (OURS): %s'
          % ', '.join(out['boot_residual']))
    if out['susp_residual']:
        print('read by the suspend / wake paths whose last writer is the harness (OURS): %s'
              % '; '.join('%s %s' % (w, ', '.join(r) or 'none') for w, r in out['susp_residual']))
    out['prog_residual'] = sorted(out['prog_residual'])
    print('read by the other instructions (pimm.py\'s cells and R04 declared apart): %s'
          % ', '.join(out['prog_residual']))
    print('%d of %d instructions executed and matched, %d held microinstructions; '
          '%d picks (%d compared with pimm.py, %d empty, %d the boot goal, firmware only%s)%s'
          % (out['matched'], len(steps), out['words'], out['picks'], out['dispatched'],
             out['empty'], out['boot_pick'],
             ', %d the boot goal after pimm.py\'s pick ran earlier (RAN_EARLIER)' % out['ran_earlier']
             if out.get('ran_earlier') else '', '' if not out['stop']
             else '; first stop: instruction %d (%s %s)' % out['stop'][:3]))
    if prog in ANSWER_ARGS and not out['stop'] and not out['fail'] and steps:
        # the answer (U3d): each output argument read out of the firmware's
        # memory (fw_term) against pimm.py's (Machine.term)
        if ANSWER_POKE is not None:
            w = s0['reg'][1]
            while w[0] & ~1 == pimm.REF:            # A's list, in the firmware's memory
                w = p.mem.get(w[1])
            ANSWER_CELL[0] = w[1]
            ANSWER_POKE(p)                          # injection 'answer_poke'
        got = [fw_term(p.mem, s0['reg'][i]) for i in ANSWER_ARGS[prog]]
        want = [m.term(s0['reg'][i]) for i in ANSWER_ARGS[prog]]
        out['answer'] = (got, want)
        print('answer: firmware %s, pimm.py %s%s' % (
            ', '.join('A%d = %r' % (i, t) for i, t in zip(ANSWER_ARGS[prog], got)),
            ', '.join('A%d = %r' % (i, t) for i, t in zip(ANSWER_ARGS[prog], want)),
            '' if got == want else ': FAIL'))
        if got != want:
            out['fail'] = (len(steps), None, 'answer', ['answer %r, pimm.py %r' % (got, want)])
    return out, len(steps)


# U3d: the arguments whose terms are the program's answer (go's A and B)
ANSWER_ARGS = {'stream': (1, 2)}
ANSWER_POKE = None            # injection 'answer_poke'


def fw_term(mem, w, depth=0):
    """A term read out of the firmware's memory (U3d), as pimm.py's
    Machine.term reads its own: REF chains followed (any MRB), an
    integer, nil as [], a list as a Python list (or ('|', car, cdr)), an
    unbound or hooked variable as None, anything else as its tag and
    value."""
    n = 0
    while w and w[0] & ~1 == pimm.REF and n < 64:
        c = mem.get(w[1])
        if c is None or c[0] == pimm.UNDF or c[0] & ~1 == HOOKO:
            return None
        w, n = c, n + 1
    if not w or depth > 64:
        return ('?', w)
    t = w[0] & ~1
    if t == pimm.INT:
        return w[1] - (1 << 32) if w[1] >> 31 else w[1]
    if t == pimm.ATOM:
        return [] if w[1] == 0 else ('ATOM', w[1])
    if t == pimm.LIST:
        car, cdr = fw_term(mem, mem.get(w[1]), depth + 1), fw_term(mem, mem.get(w[1] + 1), depth + 1)
        return [car] + cdr if isinstance(cdr, list) else ('|', car, cdr)
    return ('tag %02x' % w[0], w[1])


GUARD_OPS = ('wait_nil', 'wait_list', 'wait_atom', 'wait_integer', 'wait_value', 'wait',
             'switch_on_non_list')
DECLARE_GUARD_ALT = True      # injection 'guard_alt_undeclared'
# U3e sixteenth step (2026-12-03): the guards whose dereference the two
# projections declare_col_free and declare_deref_reg cover.  Met at u3e_ipl
# 422: switch_on_non_integer 0 on A0 = {REFo, c}, c the integer hash's
# code (417's A1, bound by get_value 418): the firmware frees c onto R19
# ({VECT0x, the old head}) and leaves the integer in A0, pimm.py keeps the
# reference and collects nothing: the shape both declarations name.  OURS
# (projections, as for the other guards); the switch's own dereference
# is the S stage's (setup 's_tag', as switch_on_non_list's).  Injection
# 'soni_deref_undeclared' (u3e_ipl.py): FAIL 422 (reg 0 and heap
# f2000011, firmware writes only).
DEREF_GUARD_OPS = GUARD_OPS + ('switch_on_non_integer',)


# U3d second step (2026-11-28): the same difference with nothing skipped,
# where pimm.py's next instruction is the alternative itself (the guard
# that notes is the clause's first: wait_atom 0 / wait_atom 1 of the
# two-variable program, pimm.py's i_wait_atom on an unbound variable goes
# to the alternative at once): the firmware's R04 is R11 ({REFo, label},
# as 216a's try_me_else stamped it, HELD), the address pimm.py's; its tag
# is not COD, so compare_next_pc would refuse it.  OURS.  Injection
# 'alt_first_skip' (one skipped step needed, as before): FAIL at the
# first wait_atom (R04 06:..., pimm.py {COD, ...}).
ALT_FIRST_SKIP = 0


def guard_to_alt(p, m, steps, k, r0):
    """The declared difference 'guard_to_alt' (U3 third step): on an
    unbound variable the firmware's guard notes it and fails to the
    alternative at once (3a34 / 3a33: R04 := R11, try_me_else's label),
    where pimm.py jumps to the label and fails the next guard on the same
    variable.  Returns the index of pimm.py's step at the firmware's R04
    when that holds: the firmware's R04 is R11 as the instruction found
    it, and every pimm.py step skipped is a guard that writes nothing and
    goes on to the next one.  None otherwise (compare_next_pc decides)."""
    r04, r11 = p.r.get(R_PC), r0.get(0x11)
    if not r04 or PU.is_stale(r04) or r04 != r11 or r04 is r0.get(R_PC):
        return None
    for j in range(k + 1 + ALT_FIRST_SKIP, len(steps)):
        if m.load + steps[j][0] == r04[1]:
            break
        if [ln for ln in steps[j][2] if ln[:2] in ('R ', 'M ')]:
            return None
    else:
        return None
    for i in range(k + 1, j):
        nm = cell_name(p, steps[i][1])
        if nm == 'try_me_else' and RETRY_SAME_ALT and m.load + steps[i][3].get('alt', -1) == r04[1]:
            continue          # U3d: the next clause's try_me_else, to the same alternative
        if nm not in GUARD_OPS:
            return None
    return j


# U3d (the stream program): the compiled code puts a try_me_else between
# the switch and the next guard (cells 37 / 57: the second clause's,
# whose alternative is the same suspend, @41 / @61).  pimm.py runs it on
# the way (it writes nothing, its alt unchanged); the firmware, already
# at the alternative, never sees it.  Declared as part of guard_to_alt
# when that try_me_else's alternative is the firmware's R04.  Injection
# 'guard_alt_retry_off': FAIL at the first suspend's switch.
RETRY_SAME_ALT = True


def cell_name(p, cell):
    """The held decode table name of an instruction cell."""
    ir = p.ir
    p.ir = cell
    try:
        return SU.base(SU.decode(p))
    except KeyError:            # U3e: pimm.py's stubs (merge_in 22:00 ..) have no entry
        return None
    finally:
        p.ir = ir


def check_provenance(p, prov):
    """At proceed's entry: R14, and every cell of R14's head record that
    proceed reads, last written by a held word."""
    bad = []
    if prov.reg.get(('R', 0x14)) != 'firmware':
        bad.append('provenance: R14 %s last written by the %s' % (fmt(p.r.get(0x14)),
                                                                  prov.reg.get(('R', 0x14))))
    h = p.r.get(0x14)
    if h and h[0] == HOOKO:
        n = p.mem.get(h[1], (0, 0))[1]
        for c in list(range(0, n + 1)) + [12, 13, 14, 15]:
            if prov.mem.get(h[1] + c) != 'firmware':
                bad.append('provenance: record %x cell %d last written by the %s'
                           % (h[1], c, prov.mem.get(h[1] + c)))
    return bad


# U3e: the set_* whose argument is one cell, and the field naming it
# (set_atom's argument is the opcode's low four bits, setup.FORMS 'arg_op')
SET_ONE = {'set_value': 'x', 'set_integer': 'x', 'set_nil': 'x', 'set_atom': 'op'}


# U3e eleventh step (2026-12-01): the harness's micro step limit per
# instruction (OURS, a guard against a loop that does not end): 2000, but
# new_vector's element loop (1f12, one word per element) runs once per
# element, 16384 times for u3e_ipl's new_vector(.., 4000h) at 336.
STEP_LIMIT = {'new_vector': 40000}
CARRY_SAME = True             # injection 'same_carried_off' (u3e_ipl.py)
CARRY_PICK = True             # injection 'pick_carried_off' (u3e_ipl.py)


def same_carried(rn, fv, pv, what):
    """rn.same, or the declared 'mrb' carried (U3e): fv a pointer to a
    structure declared 'mrb' (FRESH), pv pimm.py's MRB-on pointer to the
    paired cells, in a set_* argument (cmp_set_value) or an
    enqueue_goal record cell (cmp_enqueue), and (U3e eleventh step,
    CARRY_PICK) a dispatched goal's argument at a pick (u3e_ipl 182)."""
    if CARRY_SAME and CARRY_FRESH_MRB and fv and pv and fv[1] in FRESH and pv == (fv[0] | 1, rn.f2p.get(fv[1])):
        print('      declared: %s holds %s, pimm.py %s (mrb, carried)' % (what, fmt(fv), fmt(pv)))
        return True
    if CARRY_READ_SINGLE and fv and pv and not PU.is_stale(fv) and fv[1] in READ_SINGLE \
            and not fv[0] & 1 and pv == (fv[0] | 1, rn.f2p.get(fv[1])):
        print('      declared: %s holds %s, pimm.py %s (read_single, carried)'
              % (what, fmt(fv), fmt(pv)))
        return True
    if CARRY_READ_DEREF and fv and pv and not PU.is_stale(fv) and (tuple(fv), tuple(pv)) in READ_DEREF:
        print('      declared: %s holds %s, pimm.py %s (read_deref, carried)'
              % (what, fmt(fv), fmt(pv)))
        return True
    if CARRY_PMV_REFO and fv and pv and not PU.is_stale(fv) and (tuple(fv), tuple(pv)) in PMV_DEREF:
        print('      declared: %s holds %s, pimm.py %s (put_marked_value refo, carried)'
              % (what, fmt(fv), fmt(pv)))
        return True
    if CARRY_DEREF_REG and fv and pv and not PU.is_stale(fv) and (tuple(fv), tuple(pv)) in DEREF_PAIRS:
        print('      declared: %s holds %s, pimm.py %s (deref_reg, carried)'
              % (what, fmt(fv), fmt(pv)))
        return True
    return rn.same(fv, pv, False, [], what)


def cmp_set_value(p, rn, lines, an0, mem0, r0, base='set_value'):
    """set_value x, y: argv[x] is the record's cell R10 + x (U3e: also
    set_integer, set_nil and set_atom, SET_ONE)."""
    x = p.ir_field(SET_ONE[base])
    if SET_ONE[base] == 'op':
        x &= 15
    cell = r0[0x10][1] + x
    al = [ln.split() for ln in lines if ln.startswith('A ')]
    fails = []
    if len(al) != 1 or int(al[0][1]) != x:
        return ['set_value: pimm.py A lines %s' % al]
    pv = (int(al[0][2][:2], 16), int(al[0][2][2:], 16))
    fv = p.mem.get(cell)
    if not same_carried(rn, fv, pv, 'argv[%d]' % x):
        fails.append('cell R10+%d (%x): firmware %s, pimm.py argv[%d] %s'
                     % (x, cell, fmt(fv), x, fmt(pv)))
    fails += other_writes(p, mem0, {cell})
    fails += an_unchanged(p, an0, 'set_value')
    if [ln for ln in lines if ln[:2] in ('R ', 'M ')]:
        fails.append('set_value: pimm.py wrote %s' % lines)
    return fails


def cmp_set_variable(p, m, rn, lines, after, name, an0, mem0, r0):
    """set_variable / set_marked_variable x, y (U3d): pimm.py's A line
    (argv[x], a reference to a new variable) against the record's cell
    R10 + x, which pairs the two new variable cells under the renaming;
    then its M line (the variable, UNDF) and R line (register y, the same
    reference) as u2_append.compare, the record cell accounted for."""
    x = p.ir_field('x')
    cell = r0[0x10][1] + x
    al = [ln.split() for ln in lines if ln.startswith('A ')]
    if len(al) != 1 or int(al[0][1]) != x:
        return ['%s: pimm.py A lines %s' % (name, al)]
    pv = (int(al[0][2][:2], 16), int(al[0][2][2:], 16))
    fails = []
    if not rn.same(p.mem.get(cell), pv, False, [], 'argv'):
        fails.append('cell R10+%d (%x): firmware %s, pimm.py argv[%d] %s'
                     % (x, cell, fmt(p.mem.get(cell)), x, fmt(pv)))
    mem1 = dict(mem0)
    mem1[cell] = p.mem.get(cell)
    rl = [ln for ln in lines if ln[:2] in ('R ', 'M ')]
    return fails + U2.compare(p, m, rn, rl, after, name, an0, mem1)


BOOTREC = None                # the boot's goal record (2104-210b), set by run()


def link_of(w, fw2pg):
    """A firmware link value as pimm.py's: nil -> 0, {HOOKo, r} -> record;
    the boot's record -> 'boot' (the declared difference: under the
    driver's goals the firmware's queue holds the boot goal, pimm.py's is
    empty)."""
    if w == NIL:
        return 0
    if w == (HOOKO, BOOTREC):
        return 'boot'
    if w and w[0] == HOOKO and w[1] in fw2pg:
        return fw2pg[w[1]]
    return ('unmapped', w)


def same_link(fw, pg):
    """The firmware's link against pimm.py's; the boot record stands where
    pimm.py has none (declared)."""
    return fw == pg or (fw == 'boot' and pg == 0)


def cmp_enqueue(p, m, rn, lines, after, prev, an0, mem0, r0, fw2pg, pg2fw, n0=None,
                extra=frozenset()):
    fails = []
    g = after['rq']                       # pimm.py's new record: the queue's head
    rec = r0[0x10][1]                     # the firmware's: the record being built
    n = m.mem[g + G_ARGN][1]
    if g in pg2fw:
        return ['enqueue_goal: pimm.py record %x seen before' % g]
    fw2pg[rec], pg2fw[g] = g, rec
    if p.mem.get(rec) != (GOAL, n):
        fails.append('cell 0 %s, want {GOAL, %d}' % (fmt(p.mem.get(rec)), n))
    for i in range(n):
        pv = m.mem[g + G_ARGS + i]
        if not same_carried(rn, p.mem.get(rec + 1 + i), pv, 'record cell %d' % (1 + i)):
            fails.append('cell %d %s, pimm.py argument %s' % (1 + i, fmt(p.mem.get(rec + 1 + i)), fmt(pv)))
    if p.mem.get(rec + 12) != (COD, m.mem[g + G_CODE][1]):
        fails.append('cell 12 %s, pimm.py code {COD, %x}' % (fmt(p.mem.get(rec + 12)),
                                                              m.mem[g + G_CODE][1]))
    if p.mem.get(rec + 15) != r0[0x14]:
        fails.append('cell 15 %s, the old R14 %s' % (fmt(p.mem.get(rec + 15)), fmt(r0[0x14])))
    if not same_link(link_of(p.mem.get(rec + 15), fw2pg), m.mem[g + G_LINK][1]):
        fails.append('link: firmware %s (pimm.py %r), pimm.py\'s link %x'
                     % (fmt(p.mem.get(rec + 15)), link_of(p.mem.get(rec + 15), fw2pg),
                        m.mem[g + G_LINK][1]))
    if p.r.get(0x14) != (HOOKO, rec):
        fails.append('R14 %s, want {HOOKo, %x}' % (fmt(p.r.get(0x14)), rec))
    if p.r.get(0x10) != (HOOKO, r0[0x1b][1]):
        fails.append('R10 %s, want the popped record {HOOKo, %x}' % (fmt(p.r.get(0x10)), r0[0x1b][1]))
    allowed, more = declare_refill(p, r0, mem0, n0)
    fails += more
    fails += other_writes(p, mem0, {rec, rec + 12, rec + 13, rec + 14, rec + 15} | allowed
                          | set(extra))
    fails += an_unchanged(p, an0, 'enqueue_goal')
    return fails


# U3e third step: enqueue_goal_external n, label (4c0d-4c3a, 4c0f-4c2e)
# compared as enqueue_goal is (EGE_AS_ENQUEUE): the record is the firmware's
# R10 (popped off R1b; pimm.py has no goal-record free list, allocates on
# the heap: the U3 declaration, mapped through fw2pg / pg2fw), {GOAL, n},
# cells 1..n pimm.py's arguments, 12 {COD, the code pimm.py found}, 15
# the old R14; and here also 13 = R12 (cpr) and 14 = R13, as the slice's
# requeue (4c25-4c2e build both records).  Two more cells, the label's
# four-cell predicate descriptor (TM-662 p. 2 sec. 2.3, fig. 2: cache,
# module, predicate name, module name), are the firmware's alone and
# declared, each checked against pimm.py's own lookup (external()):
#   - label + 0, the cache field := {DREF, the code address} (4c38 stamps
#     DREF, 4c3a writes; CCF 12 'write mar1 mdr2', rassy).  PRINTED for
#     Multi-PSI/V2 (TM-662 p. 2: the cache field holds the called
#     predicate's code address directly, cached at the first call so that
#     later calls are fast, cleared at GC), HELD-SOURCE for PIM/m (these
#     words); the DREF tag is the held word's (4c38).  pimm.py looks up at
#     every call and writes nothing there (OURS, kept: its traces are the
#     oracle of the other runs).  Injections 'ege_cache_undeclared',
#     'ege_cache_cod'.
#   - label + 1, the module field := the module object it dereferences to
#     ({MOD, ..}; 4c31 reads it, 4d70 dereferences, 4c33 writes it back,
#     CCF 12).  HELD-SOURCE only: TM-662 p. 2 says only that the field
#     holds "the pointer to the called module", which {MOD, ..} still is
#     (INFERENCE: a shortening of the reference chain, the module the
#     same).  pimm.py dereferences and writes nothing (OURS).  Injections
#     'ege_module_undeclared', 'ege_module_raw'.
EGE_AS_ENQUEUE = True         # injection 'ege_generic_compare' (U2.compare, the old FAIL)
EGE_CACHE = True              # injection 'ege_cache_undeclared'
EGE_CACHE_TAG = DREF = 0x3b   # injection 'ege_cache_cod' (the record's COD instead)
EGE_MODULE = True             # injection 'ege_module_undeclared'
EGE_MODULE_DEREF = True       # injection 'ege_module_raw' (want the field as it was)
EGE_CELLS_13_14 = ((13, 0x12), (14, 0x13))   # injection 'ege_cells_13_14_swapped'


def cmp_enqueue_external(p, m, rn, lines, after, prev, an0, mem0, r0, fw2pg, pg2fw, n0, pc,
                         cellv):
    e = m.load + pc + 2 + pimm.sx16(cellv[1] & 0xffff)      # the descriptor (pimm.py's external())
    fails, extra = declare_descriptor(p, m, mem0, e, m.mem[after['rq'] + G_CODE][1])
    fails += cmp_enqueue(p, m, rn, lines, after, prev, an0, mem0, r0, fw2pg, pg2fw, n0, extra)
    rec = r0[0x10][1]
    for c, r in EGE_CELLS_13_14:
        if p.mem.get(rec + c) != r0.get(r):
            fails.append('cell %d %s, R%02x %s' % (c, fmt(p.mem.get(rec + c)), r, fmt(r0.get(r))))
    return fails


# F3 family (C), 2026-12-05: enqueue_goal_with_priority x, label (entry 4c5c,
# setup FORMS 'label_mdr1'), u3e 1142.  The held routine (45 words, 4c5c-4c66
# with 4c25-4c2e, 3349, 4d1a-4d3e) is VPIM's f_PushGoalToStackWithPriority_Sub
# (functions/f_reduce_goal_queue.psl.c 194-310, HELD-SOURCE for the
# algorithm) with PIM/m's own entry layout:
#   - the record: R10's, {GOAL, n}, cells 1..n the arguments, 12 {COD,
#     label}, 13 the priority A[x] (the goal's own, VPIM's "overwrite the
#     priority", klb_fork.psl.c 263-266), 14 R13, 15 the link (4c25-4c2e,
#     enqueue_goal_external's record writer); R10 := the next off R1b (3349);
#     crr - 1 (4c5e), ccc + 1 (4c5f-4c60: YR := EM3 1, pu RULES['s2_imm_wrbf']);
#   - the goal stack entry of the priority: gseb (cell b6) + (prio >> gsesh
#     (cell b7)) * 4 (4d38-4d3e; PIMM.PARAM's names, u3_goals PARAM_PLAIN;
#     VPIM s_GetEntryPosition, str_pr_goal_stack.psl.c 460-472: base + (phys
#     - min) * 4, 4-cell entries, logical >> shift);
#   - the entry differs from the current goal's (R12 = cpr; 4d1c-4d1d): the
#     goal goes onto the entry's own stack, [E] := {HOOKo, record}, cell 15
#     the entry's old top (4d1f-4d21; VPIM (1.b)-(3.b) "PUSH"); R14 is not
#     touched;
#   - the entry was empty (nil, 4d20 CNDF 9), higher than the current
#     (4d21 CNDF 3) and no higher entry yet (pstr = W1f bit 16 clear, 4d22):
#     VPIM's (2.a) "the first goal of a priority above the current one":
#     the event flag set (W1f |= 10000, 4d25, and MCF set_slit_check), hpr
#     (10 : 20, PIMM.PARAM's name for (10 : 14) hex, csp_system_address_table)
#     := {REFo, E}, E + 1 := {REFo, C} (the lower link), C + 2 := {REFo, E}
#     (the higher link) (4d25-4d2c; VPIM s_InsertAsHighestStackEntry and
#     s_SetMaxPriority; PIM/m's entry offsets 0 goal, 1 lower, 2 higher are
#     the held words', VPIM's are 2, 0, 3).
# The other arms (a non-INT priority 4caa, a slit event at 4c60 / 4c28, the
# R1b refill 3350, the same entry 4d1e, a non-empty entry, a lower entry
# 4d23, an existing higher entry 4d26) are not run: FAIL here, named.
# pimm.py has one ready queue and drops the priority (OURS): its record is
# mapped to the firmware's (fw2pg) and its link is not compared.
HPR = 0xa0000014            # (10 : 14), PIMM.PARAM / the CSP's 'hpr'
GSEB_CELL, GSESH_CELL = 0xb6, 0xb7    # PARAM_PLAIN (the cells; GSEB / GSESH above are the values)
PSTR_HIGH_PRIO = 0x10000    # W1f (rassy 'pstr') bit 16: VPIM _HIGH_PRIO_GOAL_EVENT (INFERENCE)
EGP_PATH = (0x4c61, 0x4c2d, 0x3349, 0x4d1f, 0x4d22, 0x4d25, 0x4d2c)
EGP_NOT_RUN = {0x4caa: 'the dereference of a non-INT priority', 0x4c92: 'a slit event at 4c60',
               0x4c29: 'a slit event at 4c28', 0x3350: 'the R1b refill', 0x4d1e: 'the current entry',
               0x4d23: 'an entry below the current one', 0x4d26: 'an existing higher entry'}
EGP_DECLARE = True          # injection 'egp_undeclared' (the generic compare)


def prio_entry(mem, prio):
    """the goal stack entry of a priority (4d38-4d3e)"""
    return (mem[GSEB_CELL][1] + ((prio & 0xffffffff) >> mem[GSESH_CELL][1] << 2)) & 0xffffffff


def prio_goals(p):
    """the goals on the priority entries other than the current one (hpr
    down the lower links, cpr's entry skipped: its goals are R14's chain):
    R16 counts them (VPIM b_IncrementReg D_GoalCntInStack at PUSH).  F3 (C)
    continued: after the slit switch (u3e 1151) the current entry is the
    higher one and the requeued goals sit on the lower entry's stack, so
    the walk goes on below cpr's entry to the end of the lower links."""
    h = p.mem.get(HPR)
    if not h or h[0] != pimm.REF or GSEB_CELL not in p.mem or not p.r.get(0x12):
        return 0
    cur = prio_entry(p.mem, p.r[0x12][1])
    e, n, hops = h[1], 0, 0
    while hops < 256:
        if e != cur:
            n += len(chain(p, p.mem.get(e)))
        elif not R16_BELOW_CURRENT:             # injection: the F3 (C) walk (stop at cpr)
            break
        nxt = p.mem.get(e + 1)
        if not nxt or nxt[0] != pimm.REF:
            break
        e, hops = nxt[1], hops + 1
    return n


R16_BELOW_CURRENT = True


def cmp_enqueue_priority(p, m, rn, lines, after, prev, an0, mem0, r0, fw2pg, pg2fw, n0, pc, cellv):
    path = [u for u, _ in p.trace[n0:]]
    fails = ['enqueue_goal_with_priority: %s (%04x) not declared' % (why, u)
             for u, why in sorted(EGP_NOT_RUN.items()) if u in path]
    fails += ['enqueue_goal_with_priority: %04x not on the path' % u for u in EGP_PATH if u not in path]
    if fails:
        return fails
    g = after['rq']
    rec = r0[0x10][1]
    n = m.mem[g + G_ARGN][1]
    if g in pg2fw:
        return ['enqueue_goal_with_priority: pimm.py record %x seen before' % g]
    fw2pg[rec], pg2fw[g] = g, rec
    x = (cellv[1] >> 16) & 255
    prio = an0.get(x)
    if p.mem.get(rec) != (GOAL, n):
        fails.append('cell 0 %s, want {GOAL, %d}' % (fmt(p.mem.get(rec)), n))
    for i in range(n):
        pv = m.mem[g + G_ARGS + i]
        if not same_carried(rn, p.mem.get(rec + 1 + i), pv, 'record cell %d' % (1 + i)):
            fails.append('cell %d %s, pimm.py argument %s' % (1 + i, fmt(p.mem.get(rec + 1 + i)), fmt(pv)))
    if p.mem.get(rec + 12) != (COD, m.mem[g + G_CODE][1]):
        fails.append('cell 12 %s, pimm.py code {COD, %x}' % (fmt(p.mem.get(rec + 12)), m.mem[g + G_CODE][1]))
    if p.mem.get(rec + 13) != prio:
        fails.append('cell 13 %s, the priority A%02x %s' % (fmt(p.mem.get(rec + 13)), x, fmt(prio)))
    if p.mem.get(rec + 14) != r0.get(0x13):
        fails.append('cell 14 %s, R13 %s' % (fmt(p.mem.get(rec + 14)), fmt(r0.get(0x13))))
    e, c = prio_entry(mem0, prio[1]), prio_entry(mem0, r0[0x12][1])
    want = {rec + 15: mem0.get(e), e: (HOOKO, rec), HPR: (pimm.REF, e), e + 1: (pimm.REF, c),
            c + 2: (pimm.REF, e)}
    if mem0.get(e) != NIL:
        fails.append('entry %x was %s, not empty' % (e, fmt(mem0.get(e))))
    for a, v in sorted(want.items()):
        if p.mem.get(a) != v:
            fails.append('cell %x %s, want %s' % (a, fmt(p.mem.get(a)), fmt(v)))
    w1f = p.w.get(0x1f)
    if not w1f or not w1f[1] & PSTR_HIGH_PRIO or not p.flags.get('slit_check'):
        fails.append('pstr W1f %s / slit_check %s: the high-priority event not set'
                     % (fmt(w1f), p.flags.get('slit_check')))
    for r, v in ((0x14, r0.get(0x14)), (0x12, r0.get(0x12)), (0x10, r0.get(0x1b))):
        if p.r.get(r) != v:
            fails.append('R%02x %s, want %s' % (r, fmt(p.r.get(r)), fmt(v)))
    if p.r.get(0x15) != (r0[0x15][0], (r0[0x15][1] - 1) & 0xffffffff):
        fails.append('R15 %s, want crr - 1' % fmt(p.r.get(0x15)))
    fails += other_writes(p, mem0, {rec, rec + 12, rec + 13, rec + 14} | set(want))
    fails += an_unchanged(p, an0, 'enqueue_goal_with_priority')
    if not fails:
        print('      declared: priority %s -> goal stack entry %x (current %x): [%x] := record %x,'
              ' hpr, lower / higher links, pstr bit 16 (VPIM (2.a)); pimm.py\'s link not compared'
              % (fmt(prio), e, c, e, rec))
    return fails


def declare_descriptor(p, m, mem0, e, code):
    """An external call's two descriptor writes (the cache field e, the
    module field e + 1; the 4c2f routine's 4c3a / 4c33, which both
    enqueue_goal_external and execute_external call), each checked
    against pimm.py's lookup; code is the code address pimm.py found.
    Returns (fails, the cells)."""
    fails, cells = [], set()
    if EGE_CACHE:
        want = (EGE_CACHE_TAG, code)
        if p.mem.get(e) != want:
            fails.append('descriptor %x cache field %s, want %s (pimm.py\'s code)'
                         % (e, fmt(p.mem.get(e)), fmt(want)))
        cells.add(e)
    if EGE_MODULE:
        via = mem0.get(e + 1)
        want = m.deref(via) if EGE_MODULE_DEREF else via
        if p.mem.get(e + 1) != want:
            fails.append('descriptor %x module field %s, want %s (pimm.py\'s dereference)'
                         % (e + 1, fmt(p.mem.get(e + 1)), fmt(want)))
        cells.add(e + 1)
    return fails, cells


# U3e fourth step: execute_external label (entry 4cdc; nano-code DFF 0,
# ODPF 0, ODSF 3, EMO1 5; set-up form setup.FORMS), the fast path: 4cdc
# reads the cache field [MAR1++], keeps MAR1 in W15 and calls 4c2f (the
# lookup enqueue_goal_external's 4c0e calls: 4c2f-4c5b, the cache and
# module fields written as there) -> 4cdd (R04 := the code found; MDR2
# := R15) -> 4cde (R15 := crr - 2, the word's EM2) -> 4cdf-4ce1 (W16 :=
# the return pc; the end).  pimm.py's i_execute_external looks the
# predicate up and jumps, writing nothing: compared by the generic
# compare and the next pc (R04 = {COD, pimm.py's next instruction}),
# with the descriptor's two writes declared and checked as
# enqueue_goal_external's (declare_descriptor).  The slow path (4cde's
# jump to 4ce2 when crr runs out: the goal requeued through 4c0f, as
# execute's 4cc4) is not met and not compared: a loud FAIL (EEX_SLOW).
# Injection 'eex_generic_compare' (the descriptor's writes undeclared).
EEX_DECLARE = True            # injection 'eex_generic_compare'
EEX_SLOW = 0x4ce2             # the slow path's first word


# U3e sixth step (2026-12-01): display_console's console request, against
# pimm.py's console line (its 'C' event and, for a string, the 'S' lines).
# The firmware hands the value to the CSP in three WCS words filled through
# the special registers (pu.S9_LOAD_JR_WORDS, SPECIAL_DST_WORDS): the code
# at 7ff8 (its low byte), then MDR1 at 7ff9 and MDR2 at 7ffa, each as wcs0
# (low half), wcs1 (high half), wcs2 (tag); then one mcr write asks for the
# service.  What the CSP does with them is HELD-SOURCE
# (pimmcsp##csp_halt_interrupt register_halt/3 @44a): code ac
# display_console reads 7ff9 and 7ffa, then main memory; a4
# display_console_word reads 7ff9.  So the compare (OURS, a projection):
# for an 8-bit string (pimm.py's string() on the S lines), code ac, 7ff9 =
# {REFo, the string's address + 1} (its first word), 7ffa = {INTo, its
# length}, and the firmware's memory there holds the S lines' words; for
# an atomic value, code a4 and 7ff9 the value.  Anything else is a loud
# FAIL (not declared).  The word assembly (wcs1 << 16 | wcs0, tag wcs2) is
# OURS.  Injection 'console_undeclared' (the generic compare alone: PASS,
# nothing compared; recorded to show the check is the discriminating one).
DECLARE_CONSOLE = True
CONSOLE_WCS = 0x7ff8
CONSOLE_CODES = {'string8': 0xac, 'word': 0xa4}


def console_request(p, ns0):
    """The WCS words and service requests the special-register writes since
    sreg_log[ns0] leave: ({address: (tag, value)}, [mcr values], fails)."""
    parts, reqs, fails = {}, [], []
    for upc, name, v, jr in p.sreg_log[ns0:]:
        if name == 'mcr':
            reqs.append(v)
        elif name in ('wcs0', 'wcs1', 'wcs2'):
            if PU.is_stale(v) or PU.is_poison(v):
                fails.append('%04x %s := a value not known (the previous ALU result)' % (upc, name))
                continue
            if jr is None:
                fails.append('%04x %s written with no JR' % (upc, name))
                continue
            parts.setdefault(jr[1], {})[name] = v
    words = {}
    for a, d in parts.items():
        if 'wcs0' in d and 'wcs1' not in d and a == CONSOLE_WCS:
            words[a] = (None, d['wcs0'][1] & 0xffff)       # the code word: wcs0 alone
        elif all(k in d for k in ('wcs0', 'wcs1', 'wcs2')):
            words[a] = (d['wcs2'][1] & 63, (d['wcs1'][1] & 0xffff) << 16 | d['wcs0'][1] & 0xffff)
        else:
            fails.append('WCS %04x: pieces %s' % (a, sorted(d)))
    return words, reqs, fails


def cmp_console(p, m, rn, lines, ns0):
    if not DECLARE_CONSOLE:
        return []
    words, reqs, fails = console_request(p, ns0)
    cl = [ln for ln in lines if ln.startswith('C ')]
    if len(cl) != 1:
        return fails + ['console: pimm.py gave %d console lines' % len(cl)]
    w = (int(cl[0][2:4], 16), int(cl[0][4:12], 16))
    if len(reqs) != 1:
        fails.append('console: %d service requests (mcr writes), want 1' % len(reqs))
    code = words.get(CONSOLE_WCS, (None, None))[1]
    got = lambda a: words.get(a)          # noqa: E731
    if w[0] & ~1 == pimm.STRG:
        sl = [(int(ln[2:4], 16), int(ln[4:12], 16)) for ln in lines if ln.startswith('S ')]

        class _Str:                       # pimm.py's string() on the S lines
            mem = {w[1] + i: c for i, c in enumerate(sl)}
        size, elems = pimm.Machine.string(_Str, w)
        if size != 8:
            return fails + ['console: a %d-bit string, not declared' % size]
        if code is None or code & 0xff != CONSOLE_CODES['string8']:
            fails.append('console: code %s, want ac (display_console, 8-bit string)'
                         % (code is not None and '%x' % code))
        ptr, n = got(CONSOLE_WCS + 1), got(CONSOLE_WCS + 2)
        if ptr is None or ptr[0] != pimm.REF or not rn.pair((ptr[1] - 1) & 0xffffffff, w[1]):
            fails.append('console: 7ff9 %s, want {REFo, the string %x + 1}' % (ptr, w[1]))
        elif any(p.mem.get(ptr[1] + i) != sl[1 + i] for i in range(len(sl) - 1)):
            fails.append('console: the words at 7ff9 differ from pimm.py\'s string')
        if n != (pimm.INT, len(elems)):
            fails.append('console: 7ffa %s, want {INTo, %d}' % (n, len(elems)))
    elif w[0] & ~1 in (pimm.INT, pimm.ATOM):
        if code is None or code & 0xff != CONSOLE_CODES['word']:
            fails.append('console: code %s, want a4 (display_console_word)'
                         % (code is not None and '%x' % code))
        if got(CONSOLE_WCS + 1) != w:
            fails.append('console: 7ff9 %s, want %02x:%08x' % ((got(CONSOLE_WCS + 1),) + w))
    else:
        fails.append('console: value %02x:%08x, its request not declared' % w)
    return fails


def cmp_execute_external(p, m, rn, lines, after, name, an0, mem0, pc, cellv, r04_0, n0):
    e = m.load + pc + 2 + pimm.sx16(cellv[1] & 0xffff)      # as enqueue_goal_external's
    fails, cells = declare_descriptor(p, m, mem0, e, m.load + after['next_pc'])
    if EEX_SLOW in [u for u, _ in p.trace[n0:]]:
        fails.append('execute_external slow path (%04x, crr run out): not compared' % EEX_SLOW)
    seen = dict(mem0)
    seen.update((c, p.mem.get(c)) for c in cells)       # declared above
    fails += U2.compare(p, m, rn, lines, after, name, an0, seen)
    fails += U2.compare_next_pc(p, m, pc, after, name, r04_0)
    return fails


DECLARE_REFILL = True         # injection 'refill_undeclared' (U3d second step)


def declare_refill(p, r0, mem0, n0):
    """U3d second step: R1b ran out under the program and the held refill
    3380 ran (4c0b's call in enqueue_goal, after 4c04 popped the last
    record): it carves REFILL_RECORDS 16-cell records from R1f, as in the
    boot.  pimm.py has no goal-record free list, so those cells are the
    firmware's alone: declared, and checked to be the boot's pattern (R1f
    advanced by 16 * REFILL_RECORDS, from the old R1f rounded as the boot;
    the records chained through cell 0, nil-ended, from R1b's new head;
    every other cell of a record zero).  Returns (cells, fails)."""
    if not DECLARE_REFILL or R1B_REFILL not in [u for u, _ in p.trace[n0:]]:
        return set(), []
    lo, hi = r0[0x1f][1], p.r[0x1f][1]
    fails = []
    if hi - lo != 16 * REFILL_RECORDS:
        fails.append('refill: R1f %x -> %x, want + %d' % (lo, hi, 16 * REFILL_RECORDS))
    cells = set(range(lo, hi))
    recs = [lo + 16 * k for k in range(REFILL_RECORDS)]
    if p.r.get(0x1b, (0, None))[1] != lo:
        fails.append('refill: R1b %s, want the first new record %x' % (fmt(p.r.get(0x1b)), lo))
    for k, a in enumerate(recs):
        link = p.mem.get(a)
        if (k + 1 < len(recs) and (not isinstance(link, tuple) or link[1] != recs[k + 1])) \
                or (k + 1 == len(recs) and link != NIL):
            fails.append('refill: record %x cell 0 %s, not the chain' % (a, fmt(link)))
        for c in range(1, 16):
            if p.mem.get(a + c) != (pimm.INT, 0):
                fails.append('refill: record %x cell %d %s' % (a, c, fmt(p.mem.get(a + c))))
    REFILLS.append((lo, hi))
    return cells, fails


REFILLS = []                  # (old R1f, new R1f) of each refill met (run() empties it)

# U3e seventeenth step (2026-12-04): R19 (the one-cell free list) ran out
# under the program (u3e_ipl 543, set_variable: the seeded list's last
# cell taken; 318c-3190 -> 3378) and the held refill ran: 3378 (lc := d),
# 3379 (R19 := {REFo, R1f}), 3365-336a, 3367 looping on lc: write_stack
# carves cells from R1f, each {VECT0x, the next} (to_DST 17), the last
# {ATOMo, 0} (3368 to_DST 2), then one more {ATOMo, 0} at the new R1f
# (336a).  The same refill the boot's 2063 would run (not run there:
# check_pu.seed_lists stands in, OURS, in the shape this refill writes).
# pimm.py has no free lists, so the cells are the firmware's alone:
# declared (OURS, a projection, as declare_refill for R1b's) and checked
# to be that pattern (R1f advanced by R19_REFILL_CELLS, R19 the first).
# WHEN it runs depends on the OURS seed (check_pu.seed_lists' NFREE cells
# on R19), not on anything held.  R1f's tag also changes (06 -> 11, the
# word that sets it not examined): nothing compared reads R1f's tag
# (the heap check reads its value only); not declared further.
# Injection 'r19_refill_undeclared' (u3e_ipl.py).
DECLARE_R19_REFILL = True
R19_REFILL, R19_REFILL_CELLS = 0x3378, 16


def declare_r19_refill(p, r0, fails):
    lo, hi = r0[0x1f][1], p.r[0x1f][1]
    want = {a: (VECT0X, a + 1) for a in range(lo, hi - 1)}
    want.update({hi - 1: NIL, hi: NIL})
    bad = []
    if hi - lo != R19_REFILL_CELLS:
        bad.append('R19 refill: R1f %x -> %x, want + %d' % (lo, hi, R19_REFILL_CELLS))
    if p.r.get(0x19) != (pimm.REF, lo):
        bad.append('R19 refill: R19 %s, want {REFo, %x}' % (fmt(p.r.get(0x19)), lo))
    bad += ['R19 refill: cell %x %s, want %s' % (a, fmt(p.mem.get(a)), fmt(w))
            for a, w in sorted(want.items()) if p.mem.get(a) != w]
    if bad:
        return fails + bad
    out = [f for f in fails if not (f.startswith('heap ') and ': firmware wrote ' in f
                                    and int(f.split()[1].rstrip(':'), 16) in want)]
    print('      declared: R19 refilled from R1f %x: %d cells chained {VECT0x, next}, nil-ended,'
          ' R1f %x (r19_refill; pimm.py has no free list)' % (lo, hi - lo, hi))
    return out


# U3d second step: execute's slow path (4cc4 -> 4cd3 -> 4cf4 / 1c2c ->
# 4cf6-4d02 -> 4d00-4d01 -> 4cd4 -> 4c11 -> 4c25-4c2e -> 4c13-4c15), taken
# when crr runs out (4cc1's CNDF 3: crr - 4cc0's EM3 negative, tested by
# 4cc2's JMPF 8, pu.RULES['jmpf8_flag'] 'goto').  What the held words do:
# the running goal's record R10 becomes a ready goal (cell 0 {GOAL, n},
# cells 1..n A0..An-1 by suspend's counted copy 1c2c, cell 12 {COD, the
# label}, 13 R0e (4c27, pu.RULES['wrbf_low_r']; checked equal to R12, cpr,
# as enqueue_goal's cell 13), 14 W1d (R13 as 4c12 loaded it), 15 the old
# R14; 1c31 reads W15, left by the last enqueue_goal's 4c01, and 1c32
# overwrites the MAR1 it makes, unread), R14 :=
# {HOOKo, that record} (the queue's head), R10 := a fresh record off R1b,
# R16 + 1, R15 := 4d01's crr + 1; then R04 := {INT, 33} (4d00-4d01: MDR2
# := 0x32, R04 := MDR2 + 1, beside the boot goal's {COD, 34}: 2106-2108 put
# 0x32 + 2 in its cell 12), and 4c15 ends: the next KL1 instruction is at
# cell 33, which no held source gives (the boot module's code; PIMM.PARAM
# names area 5's cells 0-3f 'Extended Control Registers (constant
# area)', PRINTED).  pimm.py's execute goes on in the same goal; the
# firmware's requeue is compared as an enqueue_goal of that goal (its
# arguments pimm.py's argument registers, its code pimm.py's next
# instruction) and the run stops there, pinned (SLICE_STOP).  Tried and
# not kept: an OURS proceed at cell 33 meets crr 1 (4cd4 leaves 4cc0's 0,
# 4d01 + 1: the slow path does not give a new quota) and so proceed's own
# run-out arm, the 219e stop of 'crr_proceed' below: the quota's reload
# is the code at 33's work (as the boot's, 20a6, from R05 + b0).
SLICE_SLOW = 0x4cc4           # execute's slow path's first word
SLICE_STOP = 'cell 201'       # the pinned stop's reason (no held code there)
SLICE_R04 = 0x201             # the rassy-decoding step: 4d00's SC2F 9 #50 is 2 ror 24 = 200 (was 32)


def cmp_execute_slice(p, m, rn, lines, after, an0, mem0, r0, fw2pg, pg2fw, n0):
    """The slow path's writes against pimm.py's execute (declared: the
    firmware requeues the goal, pimm.py runs on in it)."""
    fails = []
    rec = r0[0x10][1]
    n = p.ir[1] >> 16 & 0xff                  # execute n, @label: the arity
    want_code = (COD, m.load + after['next_pc']) if after.get('next_pc') is not None else None
    if p.mem.get(rec) != (GOAL, n):
        fails.append('slice: cell 0 %s, want {GOAL, %d}' % (fmt(p.mem.get(rec)), n))
    rl = {int(ln.split()[1]): (int(ln.split()[2][:2], 16), int(ln.split()[2][2:], 16))
          for ln in lines if ln.startswith('R ')}
    for i in range(n):
        pv = rl.get(i, after['reg'][i] if after.get('reg') else None)
        if p.mem.get(rec + 1 + i) != an0.get(i) or not rn.same(p.mem.get(rec + 1 + i), pv,
                                                                False, [], 'A%d' % i):
            fails.append('slice: cell %d %s, A%d %s, pimm.py %s'
                         % (1 + i, fmt(p.mem.get(rec + 1 + i)), i, fmt(an0.get(i)), fmt(pv)))
    if p.mem.get(rec + 12) != want_code:
        fails.append('slice: cell 12 %s, pimm.py\'s next instruction %s'
                     % (fmt(p.mem.get(rec + 12)), fmt(want_code)))
    if p.mem.get(rec + 13) != r0.get(0x12):
        fails.append('slice: cell 13 %s, R12 (cpr) %s' % (fmt(p.mem.get(rec + 13)),
                                                          fmt(r0.get(0x12))))
    if p.mem.get(rec + 14) != r0.get(0x13):
        fails.append('slice: cell 14 %s, R13 %s' % (fmt(p.mem.get(rec + 14)), fmt(r0.get(0x13))))
    if p.mem.get(rec + 15) != r0[0x14]:
        fails.append('slice: cell 15 %s, the old R14 %s' % (fmt(p.mem.get(rec + 15)), fmt(r0[0x14])))
    if p.r.get(0x14) != (HOOKO, rec):
        fails.append('slice: R14 %s, want {HOOKo, %x}' % (fmt(p.r.get(0x14)), rec))
    if p.r.get(0x10, (0, None))[1] != r0[0x1b][1] or p.r[0x10][0] != HOOKO:
        fails.append('slice: R10 %s, want the popped record {HOOKo, %x}'
                     % (fmt(p.r.get(0x10)), r0[0x1b][1]))
    if p.r.get(R_PC, (0, None))[1] != SLICE_R04:
        fails.append('slice: R04 %s, want %x (4d00-4d01)' % (fmt(p.r.get(R_PC)), SLICE_R04))
    if p.r.get(0x15, (0, None))[1] != (r0[0x15][1] - 2 + 1) & 0xffffffff:
        fails.append('slice: R15 %s, want 4cc0\'s crr - 2, + 1 (4d01, 4cd4)' % fmt(p.r.get(0x15)))
    fails += other_writes(p, mem0, {rec, rec + 12, rec + 13, rec + 14, rec + 15}
                          | set(rec + 1 + i for i in range(n)))
    fails += an_unchanged(p, an0, 'slice')
    if not fails:
        fw2pg[rec] = ('slice', after['next_pc'])
    return fails


# F3 family (C) continued (2026-12-05): execute's slit-event arm, 4cc1's
# call to 4cc5 taken on 4cc0's slit_check (pu.SLIT_SHIFT_WORDS,
# END_PENDING_FRAMES).  u3e 1150 is the first execute after 1142's
# enqueue_goal_with_priority set the event (pstr bit 16, slit_check).  The
# held words: 4cc5 / 4cc6 test pstr bits 18 / 21 (clear), 4ccc YR := df0000,
# 4cd1 pstr and df0000 non-zero, so 4cd2 does not return; 4cd3 W10 := {COD,
# the label}, call 4cf4: 4cf4-4cf5 the arguments A0..An-1 into R10's record
# cells 1..n (suspend's counted copy 1c2c), 4cf6-4d02-4d00-4d01 R04 := 201
# (as the slice: 4d00 #50 = 200, + 1); 4cd4 R15 := crr + 1, COND :=
# slit_check (still set); 4c11 R16 + 1, and its JMPF 8 takes 4c18 on the
# flag: 4c18 pstr bit 18 clear, 4c19 to 4c12; 4c12 -> 4c25-4c2e the record
# writer (cell 0 {GOAL, n}, 12 {COD, label}, 13 R0e, 14 W1d), whose 4c28
# falls through to 4c29 on 4c25's slit_check (the flag set; 1142 took 4c2d):
# cell 15 := W0d where the slice's 4c2d writes the old R14 (W0e); 4c13-4c15
# R10 := the next record off R1b, R14 := {HOOKo, the requeued record}; the
# instruction ends at 4c15 with 4cc1's frame pending (END_PENDING_FRAMES).
# So the event requeues the running goal on the CURRENT priority's stack
# (R14), as crr's run-out does, and leaves R04 = 201: the switch to the
# higher entry is not made by these words (pstr bit 16 and slit_check stay
# set for whatever runs at 201).  pimm.py runs on in the same goal.
SLIT_ARM = 0x4cc5             # execute's slit-event arm's first word
SLIT_STOP = 'cell 201 (slit)'


def cmp_execute_slit(p, m, rn, lines, after, an0, mem0, r0, fw2pg, pg2fw, n0):
    """The slit-event arm's writes against pimm.py's execute (declared: the
    firmware requeues the goal on R14, pimm.py runs on in it)."""
    fails = []
    rec = r0[0x10][1]
    n = p.ir[1] >> 16 & 0xff                  # execute n, @label: the arity
    want_code = (COD, m.load + after['next_pc']) if after.get('next_pc') is not None else None
    if p.mem.get(rec) != (GOAL, n):
        fails.append('slit: cell 0 %s, want {GOAL, %d}' % (fmt(p.mem.get(rec)), n))
    rl = {int(ln.split()[1]): (int(ln.split()[2][:2], 16), int(ln.split()[2][2:], 16))
          for ln in lines if ln.startswith('R ')}
    for i in range(n):
        pv = rl.get(i, after['reg'][i] if after.get('reg') else None)
        if p.mem.get(rec + 1 + i) != an0.get(i) or not same_carried(rn, p.mem.get(rec + 1 + i), pv,
                                                                     'record cell %d' % (1 + i)):
            fails.append('slit: cell %d %s, A%d %s, pimm.py %s'
                         % (1 + i, fmt(p.mem.get(rec + 1 + i)), i, fmt(an0.get(i)), fmt(pv)))
    if p.mem.get(rec + 12) != want_code:
        fails.append('slit: cell 12 %s, pimm.py\'s next instruction %s'
                     % (fmt(p.mem.get(rec + 12)), fmt(want_code)))
    if p.mem.get(rec + 13) != r0.get(0x12):
        fails.append('slit: cell 13 %s, R12 (cpr) %s' % (fmt(p.mem.get(rec + 13)),
                                                         fmt(r0.get(0x12))))
    if p.mem.get(rec + 14) != r0.get(0x13):
        fails.append('slit: cell 14 %s, R13 %s' % (fmt(p.mem.get(rec + 14)), fmt(r0.get(0x13))))
    if p.mem.get(rec + 15) != r0[0x14]:
        fails.append('slit: cell 15 %s, the old R14 %s' % (fmt(p.mem.get(rec + 15)), fmt(r0[0x14])))
    if p.r.get(0x14) != (HOOKO, rec):
        fails.append('slit: R14 %s, want {HOOKo, %x}' % (fmt(p.r.get(0x14)), rec))
    if p.r.get(0x10, (0, None))[1] != r0[0x1b][1]:
        fails.append('slit: R10 %s, want the popped record %x'
                     % (fmt(p.r.get(0x10)), r0[0x1b][1]))
    if p.r.get(R_PC, (0, None))[1] != SLICE_R04:
        fails.append('slit: R04 %s, want %x (4d00-4d01)' % (fmt(p.r.get(R_PC)), SLICE_R04))
    if p.r.get(0x15, (0, None))[1] != (r0[0x15][1] - 2 + 1) & 0xffffffff:
        fails.append('slit: R15 %s, want 4cc0\'s crr - 2, + 1 (4cd4)' % fmt(p.r.get(0x15)))
    if not p.flags.get('slit_check') or not (p.w.get(0x1f) or (0, 0))[1] & PSTR_HIGH_PRIO:
        fails.append('slit: the event cleared (slit_check %s, pstr %s): want it pending'
                     % (p.flags.get('slit_check'), fmt(p.w.get(0x1f))))
    fails += other_writes(p, mem0, {rec, rec + 12, rec + 13, rec + 14, rec + 15}
                          | set(rec + 1 + i for i in range(n)))
    fails += an_unchanged(p, an0, 'slit')
    if not fails:
        fw2pg[rec] = ('slit', after['next_pc'])
    return fails


# F3 family (C) continued: cell 201.  4d01 leaves R04 = 201 after the
# slit event's requeue (and after crr's run-out, the slice), and no held
# source gives the KL1 code there (the CSP's ipl places only the image and
# three parameter cells, psi/csp_ipl.py; the boot goal's code is 2107-2108's
# R07 + 200 + 2, beside it).  INFERENCE (OURS placement): cell 201 holds a
# KL1-B proceed (decode class 3, opcode 60, the entry 216c).  Support, all
# held words: the requeue pops a fresh R10 off R1b (4c13), adds 1 to R16
# (4c11) and to crr (4cd4), and proceed's 216c-2172 undo each (R10's
# record back on R1b, R16 - 1, crr - 1); proceed's slit arm (2171 CNDF 7
# EM1 19, 2172 to 21d4) then runs whole on the held words (74 words: 21d5
# R10 off R1b again, 21d7-21fb test pstr bit by bit, 21fb bit 16 set,
# 22de-22e3 the current entry := R14 and R14 := [hpr's entry], 2200-2203
# pstr bit 16 cleared, 2208 reset_slit_check, 220f-2224 the dispatch of
# the higher entry's goal: R10, R12 its priority, R04 its code, A0..).
# Placed in the ipl run only (CELL_201_PROGS); the slice runs keep their
# pinned stop at cell 201.  Injection 'cell201_off': STOP 1151 cell 201.
CELL_201 = (0x23, 0x60000000)
CELL_201_PROGS = {'ipl', 'prio'}
# MC-RUN-slice_short (2027-01-01): the short slice run lays CELL_201 too and
# runs on in the firmware's order (fw_segment, switch=False: no slit switch
# to compare; each firmware-order instruction is compared with ref/pimf
# instead, pimf_step_check).  The proceed at 201 with crr run out takes the
# run-out arm (216d-2224, 95 held words, 2278 read as RUNOUT_FILL), charges
# the foster parent's record (pimf shoen.crr_runout: equal) and takes the
# requeued goal up again at pimm.py's next instruction; pimm.py's order
# then matches to the end, 33 of 33.  Only with ECR_ON (the cold start's
# 2038 gives cell 10, which 219e reads).  Injection 'slice_fw_off' (the old
# pinned stop at cell 201).
SLICE_FW = [True]
SLICE_FW_PROGS = {'slice'}
FW_SEGMENT_LIMIT = 64


def fw_segment(p, m, k, requeued, rejoin, out, prov, verbose, switch=True):
    """The firmware's own order after the slit requeue (u3e 1150): the
    proceed at cell 201, then each KL1 instruction at the firmware's R04,
    until it takes the requeued goal up again at pimm.py's next
    instruction (R10 = the requeued record, R04 = rejoin + 1).  Compared
    here: the switch (cmp_slit_switch) and R16 at each step; every step
    against ref/pimf by pimf_vs_u3e.py (the order oracle past 1150, plan
    decision 4).  -> None, or (stop name, reason)."""
    for j in range(1, FW_SEGMENT_LIMIT + 1):
        pc = p.r[R_PC][1]
        cell = p.mem.get(pc)
        p.ir, p.pc = cell, pc
        p.r[R_PC] = (COD, (pc + 1) & 0xffffffff)
        prov.reg[('R', R_PC)] = 'harness'
        n0 = len(p.trace)
        r0, an0, mem0 = dict(p.r), dict(p.an), dict(p.mem)
        flags0, w1f0, istr0, nwr0 = dict(p.flags), p.w.get(0x1f), p.sreg.get('istr'), len(p.writes)
        try:
            name = SU.decode(p)
            p.run(SU.setup(p, name), limit=3000)
        except (PU.Unmodelled, KeyError) as e:
            print('STOP %d.%d %08x %s (firmware order): %s' % (k, j, pc, cell_name(p, cell), e))
            if verbose:
                for c in p.cycles[n0:]:
                    print('      %04x %016x' % (c['micro_pc'], c['microword']))
            return ('fw %d.%d %08x' % (k, j, pc), '%s (firmware order) %s' % (cell_name(p, cell), e))
        nw = len(p.trace) - n0
        out['words'] += nw
        prov.firmware(p, n0)
        fails = []
        if j == 1 and switch:
            fails = cmp_slit_switch(p, r0, an0, mem0, flags0, w1f0, requeued)
        if not switch:
            fails += pimf_step_check(p, pc, r0, an0, mem0, flags0, w1f0, istr0, p.writes[nwr0:])
        if SU.base(name) == 'suspend' or SU.base(name) == 'otherwise' and flags0.get('SUSPF'):
            out['suspends'] += 1                    # a goal suspended (R16 keeps counting it)
        fails += r16_check(p, name, out['suspends'] - out['wakes'] + out['mergers'])
        if fails:
            out['fail'] = (k, pc, name, fails)
            print('FAIL %d.%d %08x %-22s %d words: %s' % (k, j, pc, name, nw, '; '.join(fails)))
            return ('fw %d.%d %08x' % (k, j, pc), 'FAIL')
        out['fw_only'] = out.get('fw_only', 0) + 1
        out['fw_kinds'] = out.get('fw_kinds', []) + [SU.base(name)]
        FW_RAN.append({'k': k, 'j': j, 'pc': pc, 'base': SU.base(name),
                       'rec': r0.get(0x10, (0, None))[1]})
        print('fw   %d.%d %08x %-22s %d words (firmware order)' % (k, j, pc, name, nw))
        if verbose:
            for c in p.cycles[n0:]:
                print('      %04x %016x' % (c['micro_pc'], c['microword']))
        if rejoin is not None and p.r.get(0x10, (0, None))[1] == requeued \
                and p.r.get(R_PC) == (COD, rejoin):
            print('      the requeued goal %x taken up again at %08x: pimm.py\'s order from here'
                  % (requeued, rejoin))
            return None
    return ('fw %d' % k, 'the requeued goal not taken up again in %d instructions' % FW_SEGMENT_LIMIT)


def slice_fw_on(prog):
    return SLICE_FW[0] and ECR_ON[0] and CRR_SHORT[0] is not None and prog in SLICE_FW_PROGS


def runout(r0):
    """proceed's 216e sign test of crr - 1: the run-out arm"""
    c = r0.get(0x15, (0, 0))[1]
    return c - 1 <= 0 or bool(c & 0x80000000)


def declare_runout_charge(p, pc, r0, an0, mem0, flags0, w1f0, istr0, writes, fails):
    """MC-RUN-crr_proceed_short (2027-01-01): a proceed whose crr has run
    out takes the run-out arm (216d-2224: the charge into the foster
    parent's record, pimf shoen.crr_runout, owner decision 33); pimm.py has
    no crr, so the cells the arm writes are firmware-only.  The step is run
    on ref/pimf from the same pre-state (plan decision 4: pimf is the
    oracle where pimm.py's order is not the firmware's) and, when pimf
    agrees with the held words in full (pimf_step_check), the 'firmware
    wrote' failures for the cells pimf wrote too are declared.  OURS (the
    compare's choice).  Injection 'runout_pimf_off' (the failures kept)."""
    bad = pimf_step_check(p, pc, r0, an0, mem0, flags0, w1f0, istr0, writes, keep=PIMF_LAST)
    if bad:
        return fails + bad
    cells = PIMF_LAST[0]
    out = [f for f in fails if not (f.startswith('heap ') and ': firmware wrote ' in f
                                    and int(f.split()[1].rstrip(':'), 16) in cells)]
    print('      declared: crr run out, the run-out arm\'s cells %s written as ref/pimf writes them'
          ' (pimf_step_check equal; pimm.py has no crr; runout_pimf)'
          % ' '.join('%x' % a for a in sorted(cells) if a in PU.changed_cells(p.mem, mem0)))
    return out


RUNOUT_PIMF = [True]          # injection 'runout_pimf_off'


def _pimf_inject(name):
    """a ref/pimf rule broken (pimf.INJECTED): the pimf_step_check compares
    must then fail"""
    pf = os.path.join(HERE, '..', 'pimf')
    if pf not in sys.path:
        sys.path.append(pf)
    import pimf
    pimf.INJECTED.add(name)
PIMF_LAST = [set()]


def pimf_step_check(p, pc, r0, an0, mem0, flags0, w1f0, istr0, writes=None, keep=None):
    """one firmware-order instruction on ref/pimf from the same pre-state
    (plan decision 4: pimf is the order oracle where pimm.py's order is not
    the firmware's), against the held words' post-state: R, A, every cell
    either wrote, W1f, istr, the flags (state.FLAGS), a known XR shadow,
    the next pc -> [fails]"""
    pf = os.path.join(HERE, '..', 'pimf')
    if pf not in sys.path:
        sys.path.append(pf)
    import record_u3e as RU
    import state as PST
    import pimf
    pl = RU.plain
    st = PST.State(r={k: pl(v) for k, v in r0.items()}, an={k: pl(v) for k, v in an0.items()},
                   mem={k: pl(v) for k, v in mem0.items()}, w1f=pl(w1f0), istr=pl(istr0),
                   flags=dict(flags0))
    mf = pimf.Machine(st, pc)
    try:
        mf.step()
    except Exception as e:
        return ['pimf: %s %s' % (type(e).__name__, e)]
    fails = []
    for part in ('r', 'an'):
        a, b = getattr(mf.s, part), getattr(p, part)
        for key in sorted(set(a) | set(b)):
            if a.get(key) != pl(b.get(key)):
                fails.append('pimf %s %x %s, held %s' % (part, key, PST.fmt(a.get(key)),
                                                         PST.fmt(pl(b.get(key)))))
    if keep is not None:
        keep[0] = set(mf.log['mem'])
    for key in sorted(set(mf.log['mem']) | {a for _u, a, _d in (p.writes if writes is None else writes)}):
        if mf.s.mem.get(key) != pl(p.mem.get(key)):
            fails.append('pimf mem %08x %s, held %s' % (key, PST.fmt(mf.s.mem.get(key)),
                                                        PST.fmt(pl(p.mem.get(key)))))
    for what, a, b in (('w1f', mf.s.w1f, pl(p.w.get(0x1f))), ('istr', mf.s.istr, pl(p.sreg.get('istr')))):
        if a != b:
            fails.append('pimf %s %s, held %s' % (what, PST.fmt(a), PST.fmt(b)))
    for fl in PST.FLAGS:
        if mf.s.flags.get(fl) != p.flags.get(fl):
            fails.append('pimf flag %s %s, held %s' % (fl, mf.s.flags.get(fl), p.flags.get(fl)))
    if getattr(mf, 'xr', None) is not None and mf.xr != pl(p.wr.get(PU.XR)):
        fails.append('pimf xr %s, held %s' % (PST.fmt(mf.xr), PST.fmt(pl(p.wr.get(PU.XR)))))
    if mf.s.npc != p.r[R_PC][1]:
        fails.append('pimf next pc %08x, held %08x' % (mf.s.npc, p.r[R_PC][1]))
    return fails


# F3 (C) continued, past 1152 (2026-12-06): RAN_EARLIER.  pimm.py has no
# priorities, so a goal the firmware ran in its own order after the slit
# switch (fw_segment: the higher entry's goal, u3e 1150.2-1150.4) is still
# in pimm.py's queue, and pimm.py picks it later (u3e 1153, the requeued
# goal's otherwise: pimm.py's G is that record).  The firmware's queue no
# longer holds it.  Compared instead (OURS, the compare's choice; plan
# decision 4: pimf is the order oracle past 1150):
#   (1) pimm.py's pick is the firmware record fw_segment ran (FW_RAN);
#   (2) pimm.py's steps from the next on are, pc for pc and kind for kind,
#       that segment's steps for the record, up to pimm.py's end;
#   (3) pimm.py's last of them ends on an empty queue ('Q');
#   (4) the firmware's own pick passes cmp_pick's boot-goal checks (its
#       queue holds only the boot goal, as pimm.py's is empty).
# Those steps are then not run again: 'ran earlier' (RAN_EARLIER_SKIP),
# not counted as matched (they ran on the firmware's pre-states, checked by
# pimf_vs_u3e.py only).  Injection 'ran_earlier_off' (u3e_ipl.py).
RAN_EARLIER = True
RAN_EARLIER_DROP = 0          # injection 'ran_earlier_short': the segment's last step dropped
FW_RAN = []                   # fw_segment's steps: {k, j, pc, base, rec}
RAN_EARLIER_SKIP = {}         # pimm.py step -> 'K.J' (run()); set by ran_earlier
RUN_CTX = {}                  # run(): the steps and the current k, for ran_earlier
BOOT_CODE_STOP = 'idle reached (INFERENCE)'
BOOT_CODE_WHY = ('the boot goal (the idle goal, INFERENCE: VPIM TM-1044 s5/s6, priority 0, no'
                 ' arguments) dispatched at the empty queue: the PE has gone idle; its code at'
                 ' cell %x, which no held source gives')


# PROBE 202 (owner decision 2026-12-06, "Probe 202"; ref/pu/readme/u3e.md
# "U3e, F3 family (C), the cell 202 probe").  STOP 1157 above stays the
# last pinned point: pimm.py has ended, and every step after it is the
# firmware's alone, with NO held source for the code it runs.  The probe
# lays cell 202 as a KL1-B HALT (decode 371, entry 0ef0; INFERENCE, OURS
# placement: the idle goal's VPIM body ends in builtin:pims_shut_down when
# every PE is idle, and this run has one PE) and runs on from the boot
# goal's dispatch.  Its steps are PROBE steps:
#   - printed 'prob 1157.PJ', never 'ok' or 'fw' (record_u3e.py sets them
#     aside by out['probe'], so pimf_vs_u3e compares what it did before);
#   - counted in out['probe'] only, never in out['matched'], out['words'],
#     out['ok_steps'], FW_RAN or out['fw_kinds'] (u3e_ipl.py checks this
#     apart: probe_separate);
#   - checked: r16_check after each step; R10 still the boot record, its 16
#     cells and cell 201 (CELL_201) unchanged (the boot goal stays the
#     running goal, the 201 path intact); for HALT, one console service
#     request (mcr written once), code 80 at 7ff8 (pimmcsp##
#     csp_halt_interrupt register_halt/3 @44a: key 80 -> @4cf, which reads
#     7ff9 and calls halt_check/3 @70c; HELD-SOURCE clauses, read, not run).
# halt_check/4 (@71f) keys on the 7ff9 word: 1000 trace_begin, 1001
# synchronized_gc, 3000 memory_1_bit_error (each 'start': the PE goes on),
# anything else writes 'cpu_halt' and answers 'stop'.  So with 7ff9 = 0 the
# CSP stops the PE: the probe's end (PROBE_CSP_ANSWER, the clause's reading).
# HALT's run (OBSERVED, 27 words): 0ef0 cond interrupt (false, OURS flag)
# YR := 1000; 0ef1 XR := pstr, YR := a, mdr1 - yr cond zero, JMPF e on
# 0ef0's interrupt -> 0ef4; 0ef4 XR := pstr, YR := d; 0ef5 'xr shift_left
# yr' cond sign (pstr bit 18; pu.HALT_SHIFT_WORDS), JMPF c on 0ef1's zero
# (MDR1 is not 1000) -> 0ef7; 0ef7 cond PMPF (false: the boot reset it at
# 2014), 0ef8 -> 0ef9 set_sw01, 0efa YR := 80, 0efb -> 0f1f, the console
# tail (S9_LOAD_JR, wcs0 := 80 at 7ff8, 7ff9 := MDR1, mcr := 100).
# MDR1 at 0ef1 ('wait_mdr1'): halt's nano-code is ACF 5 ODPF 0 ODSF 1, no
# operand form decided; PROBE_HALT_MDR1 (OURS) gives it {0, 0} (the value
# the dispatch left there too).  With it STALE the run stops at 0ef5 (the
# JMPF c tests a condition formed from it).  Not run: the interrupt arm
# (0ef2's shift), the PMPF arm (0efc .. 0eff, call 0351 -> 0353 -> 75b6:
# the same report routine as the pc := 202 sites' 0352 / 035a, XR 8 here,
# b there), the trace arm (0ef6, MDR1 1000 with pstr bit 18).
PROBE_CELL_202 = (0x23, 0x71000000)     # INFERENCE (OURS placement): HALT, decode 371
PROBE_PROGS = {'ipl'}
PROBE_LIMIT = 8                          # probe steps at most
PROBE_HALT_MDR1 = (0, 0)                 # OURS: halt's code word (MDR1 at 0ef1), not decided
PROBE_CSP_ANSWER = {0x1000: 'trace_begin, start', 0x1001: 'synchronized_gc, start',
                    0x3000: 'memory_1_bit_error, start'}      # else 'cpu_halt, stop'
PROBE_LEAK = None                        # injections only: 'matched', 'fw', 'words'
PROBE_POKE = None                        # injections only: f(p) after each probe step
PROBE_PRE = None                         # injections only: f(p) before the probe


def probe_segment(p, k, out, prov, verbose):
    """PROBE 202: the firmware's steps after the boot goal's dispatch, with
    cell 202 laid as PROBE_CELL_202; reported apart (out['probe']), never
    matched.  -> None; out['probe'] = {steps, words, stop, fail}."""
    pr = out['probe'] = {'steps': [], 'words': 0, 'stop': None, 'fail': None, 'runs': 0}
    bc = p.r.get(R_PC)
    if bc != (COD, 0x202) or p.mem.get(0x202) is not None:
        pr['fail'] = ['probe: R04 %s, cell 202 %s: not the pinned stop' % (fmt(bc), fmt(p.mem.get(0x202)))]
        print('FAIL %d.P0 probe: %s' % (k, pr['fail'][0]))
        return
    p.mem[0x202] = PROBE_CELL_202                   # INFERENCE (OURS placement)
    prov.mem[0x202] = 'harness'
    if PROBE_PRE is not None:
        PROBE_PRE(p)
    rec = BOOTREC
    rec0 = dict((a, p.mem.get(a)) for a in range(rec, rec + 16))
    c201 = p.mem.get(SLICE_R04)
    for j in range(1, PROBE_LIMIT + 1):
        pc = p.r[R_PC][1]
        cell = p.mem.get(pc)
        if cell is None:
            pr['stop'] = 'P%d %08x: cell %x empty (no held source)' % (j, pc, pc)
            break
        p.ir, p.pc = cell, pc
        p.r[R_PC] = (COD, (pc + 1) & 0xffffffff)
        prov.reg[('R', R_PC)] = 'harness'
        n0, ns0 = len(p.trace), len(p.sreg_log)
        try:
            name = SU.decode(p)
            start = SU.setup(p, name)
            pr['runs'] += 1                         # record_u3e.py sets these runs aside
            if SU.base(name) == 'halt':
                p.wr[SU.mekbn.MDR1] = PROBE_HALT_MDR1   # OURS (PROBE_HALT_MDR1)
            p.run(start, limit=3000)
        except (PU.Unmodelled, KeyError) as e:
            pr['stop'] = 'P%d %08x %s: %s' % (j, pc, cell_name(p, cell), e)
            print('STOP %d.P%d %08x %s (probe): %s' % (k, j, pc, cell_name(p, cell), e))
            break
        nw = len(p.trace) - n0
        prov.firmware(p, n0)
        if PROBE_POKE is not None:
            PROBE_POKE(p)
        base = SU.base(name)
        fails = r16_check(p, name, out['suspends'] - out['wakes'] + out['mergers'])
        if p.r.get(0x10) != (HOOKO, rec):
            fails.append('probe: R10 %s, not the boot record %x' % (fmt(p.r.get(0x10)), rec))
        fails += ['probe: boot record cell %d %s, was %s' % (a - rec, fmt(p.mem.get(a)), fmt(v))
                  for a, v in sorted(rec0.items()) if p.mem.get(a) != v]
        if p.mem.get(SLICE_R04) != c201:
            fails.append('probe: cell 201 %s, was %s' % (fmt(p.mem.get(SLICE_R04)), fmt(c201)))
        answer = None
        if base == 'halt':
            words, reqs, cf = console_request(p, ns0)
            fails += cf
            code = words.get(CONSOLE_WCS, (None, None))[1]
            arg = words.get(CONSOLE_WCS + 1)
            if len(reqs) != 1:
                fails.append('halt: %d service requests (mcr writes), want 1' % len(reqs))
            if code is None or code & 0xff != 0x80:
                fails.append('halt: code %s at 7ff8, want 80 (register_halt/3 key 80)'
                             % (code is not None and '%x' % code))
            if arg is None:
                fails.append('halt: no word at 7ff9 (halt_check/4 reads it)')
            else:
                answer = PROBE_CSP_ANSWER.get(arg[1], 'cpu_halt, stop')
        if fails:
            pr['fail'] = fails
            print('FAIL %d.P%d %08x %-22s %d words: %s' % (k, j, pc, name, nw, '; '.join(fails)))
            break
        pr['steps'].append((j, pc, base, nw))
        if PROBE_LEAK == 'matched':                 # injection: a probe step counted as matched
            out['matched'] += 1
            out['ok_steps'].append((k, base, out['picks']))
        elif PROBE_LEAK == 'fw':                    # injection: a probe step as a firmware-order step
            out['fw_kinds'] = out.get('fw_kinds', []) + [base]
            FW_RAN.append({'k': k, 'j': j, 'pc': pc, 'base': base, 'rec': rec})
        if PROBE_LEAK == 'words':                   # injection: its words in the pinned count
            out['words'] += nw
        else:
            pr['words'] += nw
        print('prob %d.P%d %08x %-22s %d words (PROBE: cell 202 INFERENCE, not matched)%s'
              % (k, j, pc, name, nw, '; console 80, 7ff9 %s -> the CSP: %s' % (fmt(arg), answer)
                 if answer else ''))
        if verbose:
            for c in p.cycles[n0:]:
                print('      %04x %016x' % (c['micro_pc'], c['microword']))
        if answer and answer.endswith('stop'):
            pr['stop'] = ('P%d %08x halt: console request 80, 7ff9 %s; the CSP\'s halt_check/4'
                          ' answers %s (HELD clause, read): the PE halted' % (j, pc, fmt(arg), answer))
            break
    else:
        pr['stop'] = 'P%d: the probe limit %d' % (PROBE_LIMIT, PROBE_LIMIT)
    print('     probe: %d step(s), %d held words (not matched, not counted); stop %s'
          % (len(pr['steps']), pr['words'], pr['stop']))


def ran_earlier(p, m, g, pg2fw, an0):
    """RAN_EARLIER's checks (2)-(4); marks pimm.py's steps as run earlier."""
    fails = []
    steps, k = RUN_CTX['steps'], RUN_CTX['k']
    seg = [f for f in FW_RAN if f['rec'] == pg2fw[g]]
    seg = seg[:len(seg) - RAN_EARLIER_DROP]
    rest = steps[k + 1:]
    if len(rest) != len(seg):
        fails.append('ran earlier: pimm.py has %d steps left, the firmware ran %d for record %x'
                     % (len(rest), len(seg), pg2fw[g]))
    for i, (st, f) in enumerate(zip(rest, seg)):
        if (m.load + st[0]) & 0xffffffff != f['pc'] or cell_name(p, st[1]) != f['base'] \
                and not (f['base'] == 'otherwise' and cell_name(p, st[1]) == 'otherwise'):
            fails.append('ran earlier: pimm.py step %d %x %s, the firmware\'s %d.%d %x %s'
                         % (k + 1 + i, m.load + st[0], cell_name(p, st[1]), f['k'], f['j'],
                            f['pc'], f['base']))
    if not rest or 'Q' not in rest[-1][2]:
        fails.append('ran earlier: pimm.py does not end on an empty queue after them')
    if BOOTREC is None or p.r.get(0x10) != (HOOKO, BOOTREC):
        fails.append('ran earlier: the firmware picks R10 %s, not the boot goal'
                     % fmt(p.r.get(0x10)))
    else:
        if p.r.get(R_PC) != p.mem.get(BOOTREC + 12) or p.r.get(R_PC, (0,))[0] != COD:
            fails.append('boot goal: R04 %s, the record\'s cell 12 %s'
                         % (fmt(p.r.get(R_PC)), fmt(p.mem.get(BOOTREC + 12))))
        if p.r.get(0x14) != p.mem.get(BOOTREC + 15) or p.r.get(0x14) != NIL:
            fails.append('boot goal: R14 %s, the record\'s link %s'
                         % (fmt(p.r.get(0x14)), fmt(p.mem.get(BOOTREC + 15))))
        for i in sorted(set(p.an) | set(an0)):
            if p.an.get(i) != an0.get(i) and not (
                    i < 2 and p.an.get(i) == p.mem.get(BOOTREC + 1 + i)):
                fails.append('boot goal: A%d written %s' % (i, fmt(p.an.get(i))))
    if not fails:
        for i, f in enumerate(seg):
            RAN_EARLIER_SKIP[k + 1 + i] = '%d.%d' % (f['k'], f['j'])
    return fails


def cmp_slit_switch(p, r0, an0, mem0, flags0, w1f0, requeued):
    """The proceed at cell 201 with the event pending (u3e 1151): VPIM's
    f_HigherPriorityGoal (functions/f_event_self_int.psl.c 30-45: the
    current goal pushed, the current priority updated, the event reset),
    then i_DequeueNewGoal, on the held words: the current entry C (R12's)
    := R14 (the requeued stack), R14 := the higher entry E's (hpr) stack,
    its top goal dispatched (R10, R12 := its cell 13, R04 := its code, A0..
    := its cells 1..), pstr bit 16 and slit_check cleared, crr - 1
    (proceed's own), R10's fresh record back on R1b."""
    fails = []
    h = mem0.get(HPR)
    if not h or h[0] != pimm.REF:
        return ['slit switch: hpr %s, not a pointer to an entry' % fmt(h)]
    e = h[1]
    c = prio_entry(mem0, r0[0x12][1])
    top = mem0.get(e)
    if not top or top[0] != HOOKO:
        return ['slit switch: entry %x holds %s, not a goal' % (e, fmt(top))]
    g = top[1]
    if p.mem.get(c) != r0.get(0x14):
        fails.append('slit switch: entry %x := %s, want R14 %s' % (c, fmt(p.mem.get(c)), fmt(r0.get(0x14))))
    if p.r.get(0x10) != top:
        fails.append('slit switch: R10 %s, want E\'s top %s' % (fmt(p.r.get(0x10)), fmt(top)))
    if p.r.get(0x12) != mem0.get(g + 13):
        fails.append('slit switch: R12 %s, want its priority %s' % (fmt(p.r.get(0x12)), fmt(mem0.get(g + 13))))
    if p.r.get(0x14) != mem0.get(g + 15):
        fails.append('slit switch: R14 %s, want its link %s' % (fmt(p.r.get(0x14)), fmt(mem0.get(g + 15))))
    if p.r.get(R_PC) != mem0.get(g + 12):
        fails.append('slit switch: R04 %s, want its code %s' % (fmt(p.r.get(R_PC)), fmt(mem0.get(g + 12))))
    n = mem0.get(g, (0, 0))[1]
    for i in range(n):
        if p.an.get(i) != mem0.get(g + 1 + i):
            fails.append('slit switch: A%d %s, want cell %d %s' % (i, fmt(p.an.get(i)), 1 + i,
                                                                 fmt(mem0.get(g + 1 + i))))
    if p.flags.get('slit_check') or (p.w.get(0x1f) or (0, 0))[1] & PSTR_HIGH_PRIO:
        fails.append('slit switch: the event still pending (slit_check %s, pstr %s)'
                     % (p.flags.get('slit_check'), fmt(p.w.get(0x1f))))
    if p.r.get(0x1b, (0, None))[1] != r0[0x10][1]:
        fails.append('slit switch: R1b %s, want R10\'s record %x back' % (fmt(p.r.get(0x1b)), r0[0x10][1]))
    if p.r.get(0x15, (0, None))[1] != (r0[0x15][1] - 1) & 0xffffffff:
        fails.append('slit switch: R15 %s, want crr - 1' % fmt(p.r.get(0x15)))
    return fails


def cmp_proceed(p, m, rn, lines, after, an0, mem0, r0, fw2pg, pg2fw, next_pc, n0):
    fails = []
    fin = r0[0x10][1]                     # the finished goal's record, pushed on R1b
    allowed = set()
    if DECLARE_FREE:
        allowed.add(fin)
        if p.mem.get(fin) != (VECT0X, r0[0x1b][1]):
            fails.append('finished record %x cell 0 %s, want {VECT0x, old R1b}'
                         % (fin, fmt(p.mem.get(fin))))
    fails += other_writes(p, mem0, allowed)
    kind, more = cmp_pick(p, m, rn, lines, after, an0, fw2pg, pg2fw, next_pc, n0)
    return kind, fails + more


def cmp_pick(p, m, rn, lines, after, an0, fw2pg, pg2fw, next_pc, n0):
    """The scheduler pick at the end of proceed or suspend, against
    pimm.py's G line (or its empty queue, or the boot goal)."""
    fails = []
    gl = [ln for ln in lines if ln.startswith('G ')]
    if not gl and BOOTREC is not None and p.r.get(0x10) == (HOOKO, BOOTREC):
        # pimm.py's queue is empty; the firmware's holds the boot goal and
        # dispatches it (firmware only: checked against the boot's own
        # writes, not against pimm.py)
        if 'Q' not in lines:
            fails.append('pimm.py neither picks a goal nor ends')
        if p.r.get(R_PC) != p.mem.get(BOOTREC + 12) or p.r.get(R_PC, (0,))[0] != COD:
            fails.append('boot goal: R04 %s, the record\'s cell 12 %s'
                         % (fmt(p.r.get(R_PC)), fmt(p.mem.get(BOOTREC + 12))))
        if p.r.get(0x14) != p.mem.get(BOOTREC + 15) or p.r.get(0x14) != NIL:
            fails.append('boot goal: R14 %s, the record\'s link %s'
                         % (fmt(p.r.get(0x14)), fmt(p.mem.get(BOOTREC + 15))))
        for i in sorted(set(p.an) | set(an0)):
            if p.an.get(i) != an0.get(i) and not (i < 2 and p.an.get(i) == p.mem.get(BOOTREC + 1 + i)):
                fails.append('boot goal: A%d written %s' % (i, fmt(p.an.get(i))))
        return 'boot_pick', fails
    if not gl:                            # the empty pick
        ran = [u for u, _ in p.trace[n0:]]
        if 'Q' not in lines:
            fails.append('pimm.py neither picks a goal nor ends')
        if U2.EMPTY_ARM not in ran:
            fails.append('pimm.py picks no goal; the firmware did not take the empty arm')
        if p.r.get(R_PC) != r0.get(R_PC):
            fails.append('pimm.py picks no goal; the firmware dispatched R04 %s' % fmt(p.r.get(R_PC)))
        fails += an_unchanged(p, an0, 'empty pick')
        return 'empty', fails
    g = m.load + int(gl[0].split()[1])
    code = m.mem[g + G_CODE][1]
    if RAN_EARLIER and g in pg2fw and any(f['rec'] == pg2fw[g] for f in FW_RAN):
        return 'ran_earlier', ran_earlier(p, m, g, pg2fw, an0)
    if next_pc is None or code != m.load + next_pc:
        fails.append('pimm.py\'s pick %x has code %x, its next instruction %r' % (g, code, next_pc))
    if p.r.get(R_PC) != (COD, code):
        fails.append('R04 %s, pimm.py\'s next goal\'s code {COD, %x}' % (fmt(p.r.get(R_PC)), code))
    if g not in pg2fw:
        return 'dispatched', fails + ['pimm.py picks record %x, which no enqueue_goal made' % g]
    if p.r.get(0x10) != (HOOKO, pg2fw[g]):
        fails.append('R10 %s, the firmware record of pimm.py\'s pick {HOOKo, %x}'
                     % (fmt(p.r.get(0x10)), pg2fw[g]))
    # pimm.py's rq after its pick: its state when the goal's first
    # instruction is taken (after['rq'])
    want = after['rq']
    if not same_link(link_of(p.r.get(0x14), fw2pg), want):
        fails.append('R14 %s (pimm.py %r), pimm.py\'s ready queue after the pick %x'
                     % (fmt(p.r.get(0x14)), link_of(p.r.get(0x14), fw2pg), want))
    n = m.mem[g + G_ARGN][1]
    rl = {int(ln.split()[1]): (int(ln.split()[2][:2], 16), int(ln.split()[2][2:], 16))
          for ln in lines if ln.startswith('R ')}
    for i in range(n):
        same = same_carried(rn, p.an.get(i), rl.get(i), 'A%d' % i) if CARRY_PICK \
            else rn.same(p.an.get(i), rl.get(i), False, [], 'A%d' % i)
        if not same:
            fails.append('A%d %s, pimm.py %s' % (i, fmt(p.an.get(i)), fmt(rl.get(i))))
    for i in sorted(set(p.an) | set(an0)):
        if i >= n and p.an.get(i) != an0.get(i) \
                and not (i < 2 and p.an.get(i) == p.mem.get(pg2fw[g] + 1 + i)):
            fails.append('A%d written %s beyond the arity %d' % (i, fmt(p.an.get(i)), n))
    return 'dispatched', fails


HOOKX = 0x0b
MHOOK = 0x0c                  # U3d third step: the many-variable suspension's tag (1d3d-1d5e)
MSR_VAR_TAG = 0x3b            # its records' cell 0: DREF (1d3d's stamp, the rtl's name;
                              # VPIM's suspendrecord: DREF to its suspendflag)
MSR_POKE = False              # injection 'msr_poke'
MSR_FREE_N = 4                # f4p (fmsp), the size-4 free list, (10 : 4) (PU.param_base())
MSR_COMPARE = True            # injection 'msr_undeclared'
SUSP_CHAIN_LINK = True        # injection 'chain_link_nil' (U3d: cell 15 always nil)
SUSP_WAITERS_ONCE = True      # injection 'waiters_raw' (U3d: pimm.py's hook list as it is)
DECLARE_DOUBLE_HOOK = True    # injection 'double_hook_undeclared'


# U3e eighteenth step (2026-12-04): otherwise when an earlier guard of the
# predicate waited (pimm.py's i_otherwise: suspend_goal, as i_suspend; the
# firmware's 1c00 then runs the suspension, u3e_ipl 931, 57 words) is
# compared as a suspend (cmp_suspend, the picks and the R16 count): OURS,
# the compare's choice, taken when pimm.py writes a SUSPENDED record.
# Injection 'otherwise_suspend_off' (u3e_ipl.py).
OTHERWISE_SUSPENDS = True


def m_lines(m, lines):
    """pimm.py's M lines as {absolute address: word}, last write wins."""
    out = {}
    for ln in lines:
        f = ln.split()
        if f[0] == 'M':
            out[m.load + int(f[1])] = (int(f[2][:2], 16), int(f[2][2:], 16))
    return out


def hook_goals(m, var, ml):
    """pimm.py's waiters on a variable cell as the instruction left it
    (ml, its M lines, over m.mem): the goal records its hook chain
    reaches (S_NEXT links, S_GOAL goals), in chain order."""
    def mem(a):
        return ml.get(a, m.mem.get(a))
    w, out = mem(var), []
    if not w or w[0] & ~1 != pimm.HOOK:
        return None
    s = w[1]
    while s and len(out) < 64:
        out.append(mem(s + S_GOAL)[1])
        s = mem(s + S_NEXT)[1]
    return out


def cmp_suspend(p, m, rn, lines, after, an0, mem0, r0, fw2pg, pg2fw, next_pc, n0):
    """suspend (U3 third step): the firmware's suspension record against
    pimm.py's, then the pick.  Compared, as a projection of pimm.py's
    structure: the record's arity, arguments and code (pimm.py's G_ARGN,
    G_ARGS, G_CODE; the firmware's cells 0, 1.., 12), and each variable
    the goal waits on: the firmware's cell {HOOKo / HOOKx, record}
    (1c70-1c81, one goal waiting: the record itself; the MRB that of the
    reference the guard noted, the goal's argument), pimm.py's a hook
    chain whose every entry is the goal.  Declared: pimm.py writes a new record (the
    firmware re-uses the running goal's, R10, and gives back the record
    1c09 popped: 2209 -> 339f), its status and link cells, and one hook
    cell per noting (it notes the variable twice, switch_on_non_list and
    then wait_nil, the guard the firmware's 3a34 skips: 'guard_to_alt').
    The firmware's cells 13-15 (cpr, the foster parent, nil) are checked
    against its own registers (firmware only)."""
    fails = []
    ml = m_lines(m, lines)
    gs = [a - G_STATUS for a, w in ml.items() if w == (pimm.INT, SUSPENDED)
          and a - G_STATUS + G_ARGN in ml]
    if len(gs) != 1:
        return 'suspend', ['pimm.py writes %d suspended records' % len(gs)]
    g = gs[0]
    rec = r0[0x10][1]                     # the running goal's record, re-used
    n = m.mem[g + G_ARGN][1]
    if p.mem.get(rec) != (GOAL, n):
        fails.append('cell 0 %s, want {GOAL, %d}' % (fmt(p.mem.get(rec)), n))
    carried = set()                       # CARRY_SUSPEND: the argument cells carried
    for i in range(n):
        pv = m.mem[g + G_ARGS + i]
        fv = p.mem.get(rec + 1 + i)
        if CARRY_SUSPEND and CARRY_READ_SINGLE and fv and pv and not PU.is_stale(fv) \
                and fv[1] in READ_SINGLE and not fv[0] & 1 and pv == (fv[0] | 1, rn.f2p.get(fv[1])):
            print('      declared: suspend record cell %d holds %s, pimm.py %s (read_single, carried)'
                  % (1 + i, fmt(fv), fmt(pv)))
            carried.add(pv)
            continue
        if CARRY_SUSPEND_DEREF and fv and pv and not PU.is_stale(fv) and (
                CARRY_PMV_REFO and (tuple(fv), tuple(pv)) in PMV_DEREF
                or CARRY_DEREF_REG and (tuple(fv), tuple(pv)) in DEREF_PAIRS):
            print('      declared: suspend record cell %d holds %s, pimm.py %s (dereferenced'
                  ' value, carried)' % (1 + i, fmt(fv), fmt(pv)))
            continue
        if not rn.same(fv, pv, False, [], 'arg'):
            fails.append('cell %d %s, pimm.py argument %s' % (1 + i, fmt(p.mem.get(rec + 1 + i)), fmt(pv)))
    if p.mem.get(rec + 12) != (COD, m.mem[g + G_CODE][1]):
        fails.append('cell 12 %s, pimm.py code {COD, %x}' % (fmt(p.mem.get(rec + 12)),
                                                              m.mem[g + G_CODE][1]))
    vars_ = sorted(a for a, w in ml.items() if w[0] & ~1 == pimm.HOOK)
    # cell 15: nil for the first waiter (1c70-1c81); for a variable other
    # goals already wait on (U3d: 1c66's tag case takes 1c73 on HOOKx,
    # 1c82-1c83 write cell 15 := the variable's old hook, 1c86 / 1c81 the
    # variable := {HOOKx, record}) the old hook, so the waiters are a chain
    # of goal records through cell 15, newest first
    old = [mem0.get(rn.p2f.get(v, v)) for v in vars_]
    link = old[0] if (len(old) == 1 and old[0] and old[0][0] & ~1 == HOOKO
                      and SUSP_CHAIN_LINK) else NIL
    for c, want, what in ((13, r0.get(0x12), 'R12'), (14, r0.get(0x13), 'R13'),
                          (15, link, 'nil' if link == NIL else 'the old hook')):
        if p.mem.get(rec + c) != want:
            fails.append('cell %d %s, want %s %s (firmware only)' % (c, fmt(p.mem.get(rec + c)),
                                                                     what, fmt(want)))
    if not vars_:
        fails.append('pimm.py hooks no variable')
    allowed = set(range(rec, rec + 1 + n)) | {rec + 12, rec + 13, rec + 14, rec + 15}
    msr = []                              # U3d third step: the goal's multiple-suspension records
    for v in vars_:
        fva = rn.p2f.get(v, v)            # the firmware's cell for pimm.py's variable
        allowed.add(fva)
        waiters = hook_goals(m, v, ml)
        # pimm.py's waiters, each once, newest first, against the
        # firmware's chain (the variable's hook, then each record's cell
        # 15), records named as pimm.py's (fw2pg, this goal's rec -> g)
        fwch, w = [], p.mem.get(fva)
        if w and w[0] & ~1 == MHOOK and MSR_COMPARE:
            # U3d third step: a goal waiting on several variables (1d20-1d61): the
            # variable holds {MHOOK, r}, r a 4-cell record off the size-4
            # free list (3334, [1a4]): cell 0 {DREF, the variable}, cell 1
            # the next waiter (nil: none), cell 2 {HOOKo, the goal's
            # record}, cell 3 {MHOOK, the goal's next record}, a ring.
            # Shape INFERENCE (the words' writes, read off this run);
            # compared as a projection of pimm.py's hooks (OURS).
            r = w[1]
            msr.append(r)
            allowed.update(range(r, r + 4))
            for c, want in ((0, (MSR_VAR_TAG, fva)), (2, (HOOKO, rec))):
                if p.mem.get(r + c) != want:
                    fails.append('suspend record %x cell %d %s, want %s'
                                 % (r, c, fmt(p.mem.get(r + c)), fmt(want)))
            fwch.append(g if p.mem.get(r + 2) == (HOOKO, rec) else ('unmapped', p.mem.get(r + 2)))
            w = p.mem.get(r + 1)
        while w and w[0] & ~1 == HOOKO and len(fwch) < 64:
            fwch.append(g if w[1] == rec else fw2pg.get(w[1], ('unmapped', w[1])))
            w = p.mem.get(w[1] + 15)
        once = list(dict.fromkeys(waiters or []))
        if not waiters or waiters[0] != g:
            fails.append('pimm.py variable %x: waiters %r, want %x first' % (v, waiters, g))
        elif len(waiters) > len(once) and not DECLARE_DOUBLE_HOOK:
            fails.append('pimm.py variable %x hooked %d times, the firmware once per goal'
                         % (v, len(waiters)))
        elif fwch != (once if SUSP_WAITERS_ONCE else waiters) or w != NIL:
            fails.append('variable %x: the firmware\'s waiters %r (end %s), pimm.py\'s %r'
                         % (v, fwch, fmt(w), once))
        # the hook's MRB is the noting reference's (1c66 forms tag0 of R18,
        # the noted pointer; 1c80 writes {HOOKo, record} and leaves on a
        # clear MRB, 1c81 rewrites {HOOKx, record}): pimm.py's argument
        # that reaches the variable gives it
        refs = [w for w in (m.mem[g + G_ARGS + i] for i in range(n))
                if w[0] & ~1 == pimm.REF and w[1] == v]
        kind_tag, to = (MHOOK, msr[-1]) if msr and p.mem.get(fva, (0,))[0] & ~1 == MHOOK \
            else (HOOKO, rec)
        mrb = refs[0][0] & 1 if refs else None
        if refs and refs[0] in carried:
            # CARRY_SUSPEND: the noting reference is the firmware's MRB-off
            # one (read_single, carried), so the hook's MRB is off too
            print('      declared: variable %x hooked with MRB off (read_single, carried)' % fva)
            mrb = 0
        want = (kind_tag | mrb if refs else None, to)
        if p.mem.get(fva) != want:
            fails.append('variable %x: %s, want {%s%s, %x} (the noted reference\'s MRB)'
                         % (v, fmt(p.mem.get(fva)), 'MHOOK' if kind_tag == MHOOK else 'HOOK',
                            'x' if want[0] & 1 else 'o', to))
    if msr and MSR_POKE:
        p.mem[msr[0] + 3] = (MHOOK, msr[0])    # injection 'msr_poke': the ring cut
    if msr:
        # the ring through cell 3 holds exactly this goal's records, and
        # they are the first len(msr) records of the size-4 free list
        ring, r = [], msr[0]
        while len(ring) < 16:
            ring.append(r)
            nx = p.mem.get(r + 3)
            if not nx or nx[0] & ~1 != MHOOK:
                fails.append('suspend record %x cell 3 %s, want {MHOOK, next}' % (r, fmt(nx)))
                break
            r = nx[1]
            if r == msr[0]:
                break
        if sorted(ring) != sorted(msr):
            fails.append('suspend records: ring %s, the variables\' %s'
                         % (' '.join('%x' % a for a in ring), ' '.join('%x' % a for a in msr)))
        MSR_FREE = PU.param_base() + MSR_FREE_N
        free, a = [], mem0.get(MSR_FREE)
        while a and a[0] != pimm.ATOM and len(free) < len(msr) + 1:
            free.append(a[1])
            a = mem0.get(a[1])
        allowed.add(MSR_FREE)
        if sorted(free[:len(msr)]) != sorted(msr) or p.mem.get(MSR_FREE, (0, None))[1] != \
                (free[len(msr)] if len(free) > len(msr) else None):
            fails.append('size-4 free list [%x] %s: the records %s are not its first %d (%s)'
                         % (MSR_FREE, fmt(p.mem.get(MSR_FREE)), ' '.join('%x' % a for a in msr),
                            len(msr), ' '.join('%x' % a for a in free)))
    # the record 1c09 popped goes back on R1b (2209 -> 339f): no net allocation
    pop = r0.get(0x1b)
    if not pop or not p.r.get(0x1b) or p.r[0x1b][1] != pop[1]:
        fails.append('R1b %s, want the record given back %s' % (fmt(p.r.get(0x1b)), fmt(pop)))
    else:
        allowed.add(pop[1])
        # its cell 0 as it was, or restamped {VECT0x, the same link} (U3d:
        # 339f's push writes VECT0x; a record fresh from 3380's refill has
        # {REFo, next} there, as proceed's freed record: DECLARE_FREE)
        c0, c00 = p.mem.get(pop[1]), mem0.get(pop[1])
        if c0 != c00 and not (DECLARE_FREE and c00 and c0 == (VECT0X, c00[1])):
            fails.append('record %x given back: cell 0 %s, was %s'
                         % (pop[1], fmt(p.mem.get(pop[1])), fmt(mem0.get(pop[1]))))
    fails += other_writes(p, mem0, allowed)
    if rec in fw2pg:
        pg2fw.pop(fw2pg[rec], None)
    fw2pg[rec], pg2fw[g] = g, rec           # the suspended goal: firmware <-> pimm.py
    kind, more = cmp_pick(p, m, rn, lines, after, an0, fw2pg, pg2fw, next_pc, n0)
    return kind, fails + more


DECLARE_ATOM_MRB = True       # injection 'atom_mrb_undeclared'
# U3e eleventh step (2026-12-01): 'atom_mrb' for a pointer.  Under
# setup.MRP_SOME_ON the stream program's get_bound_value (instruction 24)
# binds the hooked variable it reached through {REFx, ..} to {LISTx, ..}
# (0cd4 cond MRP -> 0cd7 set sw00 -> 0c84 writes the list with its MRB
# on), as PDSS's get_value does (emulator/emulate.c 1679-1684: the value
# written with Mrbof(regx) | Mrbof(regy), HELD-SOURCE); pimm.py's bind
# writes the dereferenced value as it is (LISTo).  Declared (OURS, a
# projection): a woken variable's pointer value differing from pimm.py's
# in the MRB alone, firmware on.  Injection 'bind_mrb_undeclared'.
DECLARE_BIND_MRB = True
# U3e nineteenth step (2026-12-04): 'atom_mrb' outside a wake.  get_value
# binding a variable it reached through a REFx (0e3b, MCF 0c sets sw01) to
# an atomic value: 0864 writes the value, 09d0 tests sw01 and 09d1 writes
# it again with its MRB on (mrb_on, em2_30), as cmp_wake's 0a5c-0a5e do;
# pimm.py keeps the MRB on pointers only.  Declared (OURS, a projection,
# as DECLARE_ATOM_MRB): a cell pimm.py binds to an atomic value that the
# firmware holds with the MRB on, the value equal, written by 09d1.
# Injection 'gv_atom_mrb_undeclared' (u3e_ipl.py).
DECLARE_GV_ATOM_MRB = True
GV_MRB_WORD = 0x09d1
GV_HEAP_RE = re.compile(r'heap ([0-9a-f]+): firmware ([0-9a-f]{2}):([0-9a-f]{8}), '
                        r'pimm.py ([0-9a-f]{2}):([0-9a-f]{8})$')


def declare_gv_atom_mrb(p, n0, fails):
    """DECLARE_GV_ATOM_MRB, above: drops 'heap A: firmware {Tx, v},
    pimm.py {To, v}' for an atomic T when 09d1 ran."""
    if GV_MRB_WORD not in [u for u, _ in p.trace[n0:]]:
        return fails
    out = []
    for f in fails:
        mt = GV_HEAP_RE.match(f)
        if mt:
            a = int(mt.group(1), 16)
            fv, pv = [(int(mt.group(k), 16), int(mt.group(k + 1), 16)) for k in (2, 4)]
            if fv == (pv[0] | 1, pv[1]) and fv != pv and pv[0] not in check_pu.POINTER_TAGS:
                print('      declared: heap %x := %s, pimm.py %s (bound through a REFx: 09d1'
                      ' writes the value MRB on, gv_atom_mrb)' % (a, fmt(fv), fmt(pv)))
                continue
        out.append(f)
    return out


WAKE_LOOP_REVERSED = False    # injection 'wake_loop_reversed' (the third step's loop)
DECLARE_DEREF_REG = True      # injection 'deref_reg_undeclared'
DEREF_REG_MARKED = True       # injection 'deref_reg_marked_off' (U3d)
# U3e fifth step (2026-11-30): a third form of 'deref_reg'.  The word
# reached with its OWN MRB on, through references with theirs off, kept
# as stored (u3e_ipl instruction 51, switch_on_non_list on {REFo, cell},
# the cell {STRGx, ..}: S_CHAIN_ROW's row 5, 3314, then 2442 A0 := MDR1,
# the word the S stage read, whole), which is pimm.py's own dereference
# result (deref keeps the stored word's MRB).  The MRB-off form above
# stands for the constants (2440 re-stamps them).  OURS (a projection);
# injection 'deref_reg_stored_off' (u3e_ipl.py).
DEREF_REG_STORED = True


# U3d second step (2026-11-28), path (b): a guard noting a second
# variable pushes the first one (R18, the cache) onto the suspension stack
# (3a3c compares R18 with the new variable, 3a41-3a42: [R17 + 1] := R18,
# R17 := R17 + 1; 3a43 R18 := the new one): memory pimm.py has no copy of
# (its suspension list is a Python list, pimm.py's 'S' line).  Declared
# (OURS, as 'free'): the one write at the old R17 + 1, holding the old R18,
# within the stack from SSPB, with R17 moved there.  Injection
# 'susp_push_undeclared': FAIL at the second variable's guard.
DECLARE_SUSP_PUSH = True


def declare_susp_push(p, r0, fails):
    if not DECLARE_SUSP_PUSH:
        return fails
    r17, r18 = r0.get(0x17), r0.get(0x18)
    if not r17 or PU.is_stale(r17) or not r18 or PU.is_stale(r18):
        return fails
    a = (r17[1] + 1) & 0xffffffff
    if not (SSPB <= a < SSPB + 0x400) or p.mem.get(a) != r18 or p.r.get(0x17, (0, None))[1] != a:
        return fails
    tag = 'heap %x: firmware wrote ' % a
    out = [f for f in fails if not f.startswith(tag)]
    if len(out) < len(fails):
        print('      declared: suspension stack [%x] := %s (the first noted variable;'
              ' pimm.py keeps a list)' % (a, fmt(r18)))
        SUSP_PUSHES.append(a)
    return out


SUSP_PUSHES = []


DECLARE_COL_FREE = True       # injection 'col_free_undeclared'


def declare_col_free(p, an0, mem0, r0, fails):
    """The rassy-decoding step (twovar's resumed wait_atom): a guard that
    dereferences an argument through a single reference (a REFo: MRB off)
    gives the cell it reached back to the one-cell free list R19 (cell :=
    {VECT0x, the old head}, R19 := the cell), as setup.S_COL_ONE_UNBOUND's
    0d52 -> 0cf8 does for an unbound one (INFERENCE there).  pimm.py
    collects nothing.  Declared (OURS, a projection): the freed cell is
    the end of an A register's REFo chain before the instruction, its new
    content links to R19's old head, and R19 names it."""
    head0, head = r0.get(0x19), p.r.get(0x19)
    if not head0 or not head or PU.is_stale(head0) or PU.is_stale(head):
        return fails
    c = head[1]
    if p.mem.get(c) != (VECT0X, head0[1]) and not (COL_FREE_WHOLE_HEAD and p.mem.get(c) == head0):
        return fails
    for i, w in an0.items():
        n = 0
        while w and not PU.is_stale(w) and w[0] == pimm.REF and n < 16:
            if w[1] == c:
                tag = 'heap %x: firmware wrote ' % c
                out = [f for f in fails if not f.startswith(tag)]
                if len(out) < len(fails):
                    print('      declared: cell %x (A%d\'s single reference) back on R19'
                          ' (pimm.py collects nothing)' % (c, i))
                    FREED.append(c)
                return out
            w, n = mem0.get(w[1]), n + 1
    return fails


FREED = []
# U3e eighteenth step (2026-12-04): set_vector_element's own dereference
# (5007 -> 0d87, A[x] a REFo to a long vector, u3e_ipl 610) frees the
# REFo's cell as the guards' does: 0dcf pushes it on R19 (R19 := {VECT1o,
# cell}: tag 12 here where 3278 and 0cf8 give 11, R19's tag not compared),
# 0d95 links it ([cell] := {VECT0x, the old head}).  Declared as col_free
# (OURS projection).  Injection 'sve_col_free_undeclared' (u3e_ipl.py).
COL_FREE_OPS = {'set_vector_element'}
# And b_add (u3e_ipl 636, A[x] a REFo to an integer): the entry's call 2979
# -> 0ce0 walks the chain from A[x] and frees its cell at 0cee / 0cef
# (MDR2 := R19, R19 := MAR1, [MAR1] := MDR2): the link is R19's old word
# whole, whatever its tag (here {VECT1o, ..}, as 0dcf left R19 at 610; 3278
# and 0d95 write the same whole word, VECT0x when R19 was).
# COL_FREE_WHOLE_HEAD accepts it (OURS projection, as col_free).  Injections
# 'badd_col_free_undeclared', 'col_free_whole_head_off' (u3e_ipl.py).
COL_FREE_OPS.add('b_add')
COL_FREE_WHOLE_HEAD = True
# F1 close (2026-12-05): get_value whose y is a REFo to the cell holding
# the merger input's reference (u3e_ipl 525 since the merger reuses: the
# stream's tail variable, its one reference): 0c0f-0e72 walk the chain
# and the cell goes back on R19 (R19 := {VECT1o, cell}, [cell] := R19's
# old word), as the guards' col_free.  Declared so (OURS projection).
# Injection 'gv_col_free_undeclared' (u3e_ipl.py).
COL_FREE_OPS.add('get_value')
# U3e eighteenth step: set_vector_element whose old element is a REFo to a
# structure (u3e_ipl 999): the held routine dereferences the old element
# (502e -> 4d70 -> 0df0, the 0e00 table, 0e0b W1d := the value, 0dfb the
# cell back on R19) and gives Old the value reached; with A[x] itself a
# REFo (0d87's 0dcf) two cells go back on R19 in one instruction.  pimm.py
# gives Old the element as stored and collects nothing.  Declared (OURS
# projections, as col_free and the put_marked_value refo pair):
#   - every cell on R19 between its new head and its old one, written in
#     this instruction, each the target of a REFo the instruction held
#     (an A register before it, or a word it read), the last linking to
#     R19's old word;
#   - 'reg i: firmware V, pimm.py W' with W a reference whose chain in
#     pimm.py's memory ends at a value the renaming pairs with V (or that
#     differs from V in the MRB alone where the 'mrb' difference is carried,
#     FRESH: u3e_ipl 999's VECT3o / VECT3x); the pair carried (PMV_DEREF).
# Injection 'sve_old_deref_undeclared' (u3e_ipl.py).
DECLARE_SVE_OLD_DEREF = True


def declare_sve_old_deref(p, m, rn, an0, r0, n0, fails):
    head0, head = r0.get(0x19), p.r.get(0x19)
    out = fails
    if head0 and head and not PU.is_stale(head0) and not PU.is_stale(head):
        written = set(a for c in p.cycles[-(len(p.trace) - n0):] for a, _ in c['mem_writes'])
        refo = set(w[1] for w in an0.values() if w and not PU.is_stale(w) and w[0] == pimm.REF)
        refo |= set(w[1] for c in p.cycles[-(len(p.trace) - n0):] for _, w in c['mem_reads']
                    if w and not PU.is_stale(w) and not PU.is_poison(w) and w[0] == pimm.REF)
        chain, c = [], head[1]
        while c != head0[1] and c in written and c in refo and len(chain) < 8:
            chain.append(c)
            c = p.mem[c][1]
        if chain and c == head0[1] and p.mem.get(chain[-1]) in (head0, (VECT0X, head0[1])):
            tags = tuple('heap %x: firmware wrote ' % a for a in chain)
            out = [f for f in out if not f.startswith(tags)]
            print('      declared: cells %s (single references) back on R19 (pimm.py collects'
                  ' nothing)' % ', '.join('%x' % a for a in chain))
            FREED.extend(chain)
    res = []
    for f in out:
        hit = re.match(r'reg (\d+): firmware (\w\w):(\w+), pimm\.py (\w\w):(\w+)$', f)
        if hit:
            v = (int(hit.group(2), 16), int(hit.group(3), 16))
            pw = w = (int(hit.group(4), 16), int(hit.group(5), 16))
            n = 0
            while w and w[0] & ~1 == pimm.REF and n < 16:
                w, n = m.mem.get(w[1]), n + 1
            mrb = CARRY_FRESH_MRB and n and w and v[1] in FRESH and w == (v[0] | 1, rn.f2p.get(v[1]))
            if n and w and (mrb or rn.same(v, w, False, [], 'old')):
                print('      declared: A%s := %s, the end of pimm.py\'s chain (set_vector_element'
                      ' old element; pimm.py %s%s)' % (hit.group(1), fmt(v), fmt(pw),
                                                    ', the end\'s MRB the mrb carried' if mrb else ''))
                PMV_DEREF.add((v, pw))
                continue
        res.append(f)
    return res


# U3e fourteenth step (2026-12-03): collect_list x on {LISTo, c} held
# directly (u3e_ipl 357, the merger's one-message list cell): the held 30a8
# pushes the cell on R1a, the two-cell free list (c := the old head as it
# stood, {VECT0x, next}; R1a := {VECT0x, c}).  pimm.py's i_collect_list is
# a no-op (no GC).  Declared (OURS, a projection, as col_free): the one
# write, [c] := R1a's old head, and R1a naming c; the cell pair c, c + 1
# leaves its pairing with pimm.py's (FREED, UNPAIR_FREED).  Injection
# 'collect_list_undeclared' (OBSERVED: FAIL 357, 'heap f3000006: firmware
# wrote 11:f3000008, pimm.py no write').
DECLARE_COLLECT_LIST = True


def declare_collect_list(p, an0, mem0, r0, fails):
    if not DECLARE_COLLECT_LIST:
        return fails
    head0, head = r0.get(0x1a), p.r.get(0x1a)
    own = an0.get(p.ir_field('x'))
    if not head0 or not head or not own or PU.is_stale(head0) or PU.is_stale(head) \
            or PU.is_stale(own) or own[0] != pimm.LIST:
        return fails
    c = own[1]
    if head != (VECT0X, c) or p.mem.get(c) != head0:
        return fails
    tag = 'heap %x: firmware wrote ' % c
    out = [f for f in fails if not f.startswith(tag)]
    if len(out) < len(fails):
        print('      declared: list cell %x pushed on R1a (its first word the old head %s;'
              ' pimm.py collects nothing)' % (c, fmt(head0)))
        FREED.extend((c, c + 1))
    return out


# F1 close (2026-12-05): collect_vector x on {VECTno, v} held directly,
# MRB off (u3e_ipl 358 since put_list's MRB went off on both machines: the
# merger reused the cons, and its car, a 4-vector, is read with its one
# reference): row 4 (3012 -> 306c-307c) pushes the vector on the size-n
# free list whose head is (10 : n): (10 : n) := {VECT0x, v}, [v] := the
# old head (setup.S_MAR1_ODSF1).  pimm.py's i_collect_vector is a no-op
# (no GC).  Declared (OURS, a projection, as collect_list): the two
# writes; the cells v .. v + n - 1 leave their pairing with pimm.py's
# (FREED, UNPAIR_FREED).  Injection 'collect_vector_undeclared'.
DECLARE_COLLECT_VECTOR = True


def declare_collect_vector(p, an0, mem0, fails):
    if not DECLARE_COLLECT_VECTOR:
        return fails
    own = an0.get(p.ir_field('x'))
    if not own or PU.is_stale(own) or own[0] & 1 or not pimm.VECT0 < own[0] <= pimm.VECT0 + 12:
        return fails
    n, v = (own[0] - pimm.VECT0) >> 1, own[1]
    h = PU.param_base() + n
    head0 = mem0.get(h)
    if p.mem.get(h) != (VECT0X, v) or not head0 or p.mem.get(v) != head0:
        return fails
    tags = ('heap %x: firmware wrote ' % h, 'heap %x: firmware wrote ' % v)
    out = [f for f in fails if not f.startswith(tags)]
    if len(out) < len(fails):
        print('      declared: vector %x (%d cells) pushed on (10 : %d) (its first word the old'
              ' head %s; pimm.py collects nothing)' % (v, n, n, fmt(head0)))
        FREED.extend(range(v, v + n))
    return out


# U3e ninth step (2026-12-01): a cell declare_col_free gave back to R19 ends
# its pairing with pimm.py's cell under the renaming, at the end of the
# instruction that freed it (OURS projection, the consequence of the
# declared col_free: the firmware's cell is free, pimm.py's is garbage that
# nothing of the firmware's names; FREED had no reader before).  Met at 166
# put_variable, which takes f2000006 (freed at 163's wait) off R19 again
# where pimm.py takes e0008636 at hp: the old pairing (pimm.py's e000822c)
# made the compare FAIL.  Injection 'freed_pairing_kept' (u3e_ipl.py).
UNPAIR_FREED = True


DEREF_REG_PLAIN = True        # injection 'deref_reg_plain_off' (u3e_ipl.py)


def declare_deref_reg(p, an0, fails, mem0=None):
    """The declared difference 'deref_reg' (U3 third step): a guard
    that dereferenced its argument register leaves the value it reached
    there, MRB off (the resumed goal's switch_on_non_list on {REFx, X},
    X now {ATOMx, 0}: 2447 mrb_off, 2440 writes A0 := {ATOMo, 0}, as it
    rewrites a directly held nil in place); pimm.py keeps the reference.
    Drops a 'reg i: firmware wrote V, pimm.py no write' failure when V is
    the end of A[i]'s reference chain in the firmware's memory with its
    MRB cleared."""
    out = []
    for f in fails:
        i = int(f.split()[1].rstrip(':')) if f.startswith('reg ') and f.endswith(
            'pimm.py no write') else None
        if i is not None:
            w, n, on = an0.get(i), 0, False
            while w and w[0] & ~1 == pimm.REF and n < 16:
                on = on or bool(w[0] & 1)
                w, n = (mem0 if mem0 is not None else p.mem).get(w[1]), n + 1
            v = p.an.get(i)
            # U3d: or MRB on when a reference on the way had it on (pimm.py's
            # deref marks the result so; the firmware's 3304 re-stamps a list
            # reached through a REFx LISTx)
            if n and w and v and (v == (w[0] & ~1, w[1]) and w[0] not in check_pu.POINTER_TAGS
                                  or DEREF_REG_MARKED and on and v == (w[0] | 1, w[1])
                                  or DEREF_REG_STORED and w[0] & 1 and v == tuple(w)
                                  # the merger replacement (2026-12-01, met at
                                  # 347): a pointer MRB off reached through
                                  # REFo's only, stored as reached
                                  or DEREF_REG_PLAIN and not on and not w[0] & 1
                                  and w[0] in check_pu.POINTER_TAGS and v == tuple(w)):
                print('      declared: A%d := %s, the end of its chain (pimm.py keeps the'
                      ' reference)' % (i, fmt(v)))
                CARRIED.add(i)
                DEREF_NEW.append(i)
                continue
        out.append(f)
    return out


# U3e seventh step (2026-12-01): 'deref_reg' carried.  A register a guard
# left holding the end of its chain (declare_deref_reg, above), while
# pimm.py keeps the reference, stays so until pimm.py writes it (CARRIED:
# the firmware's A registers in that state).  put_marked_value x, y with y
# such a register copies it: the firmware (327c, 3282) puts the constant
# itself in A[x] and A[y], MRB off, where pimm.py marks its reference
# (REFx) and copies that.  Declared (OURS, a projection): a 'reg i:
# firmware V, pimm.py W' failure for i = x or y is dropped when y is in
# CARRIED, W is a REF and V is the end of W's chain IN PIMM.PY'S MEMORY (a
# constant, MRB off); x then joins CARRIED.  A pimm.py R line for a
# register (any other instruction) takes it out.  Injection
# 'pmv_carried_undeclared' (u3e_ipl.py).
DECLARE_MARKED_CARRIED = True
# U3e nineteenth step (2026-12-04): the guard's 'deref_reg' carried into
# a copy.  wait_value 5, 1 (u3e_ipl 1012) on A1 = {REFo, c}, c holding a
# string: the firmware's 390d leaves the string in A1 (opda := MDR1, the
# dereferenced value; 34be's dereference gives c back, as READ_DEREF_KEPT),
# pimm.py keeps the reference; 1016 write_value 1 copies A1 into a new
# structure.  Declared (OURS, a projection): the pair (the firmware's
# value, pimm.py's register) a guard's declare_deref_reg named, held while
# pimm.py's register is a REF whose chain ends, in pimm.py's memory, at
# the same value up to the MRB, is carried where it is copied
# (carried_fresh_mrb, same_carried).  Injection 'deref_reg_carried_off'.
CARRY_DEREF_REG = True
DEREF_PAIRS = set()           # (the firmware's value, pimm.py's {REF, cell})
DEREF_NEW = []                # the registers declare_deref_reg just named
# U3e twentieth step (2026-12-05): calculate_priority_from_minimum x, y on
# the held firmware (1dda-1de8, the multiply subroutine 1d92-1da9,
# pu.MULTIWAY_JR_WORDS) gives A[y] := low + ((high - low) >> 12) * X, with
# high / low the current foster parent's cells 9 / 10 (R13's record, the
# boot's 20f5-20f7: {INTo, ffffffff}, {INTo, 0}).  That is VPIM's formula
# (kblt_b_calculate_priority_from_minimum, interpreter/klb_body_blt_cont.
# psl.c, s_GetFPMaxPriority / s_GetFPMinPriority, _PRIO_SHIFT_AMOUNT 12
# by p_ShiftRight, a logical shift (vpim DOCUMENT/6j.tex),
# b_MultiplyWithTag: HELD-SOURCE, vpim.tar.Z, docs/nonlocal/MANIFEST.md).
# pimm.py has no shoen and gives Y = X (OURS, pimm_semantics.md).
# Declared (a projection): the 'reg y' difference is dropped when the
# firmware's value is the formula on the firmware's own record (checked
# here, word for word: PRIO_FORMULA) and pimm.py's is X.  Not carried:
# nothing copies A[y] before the stop (1132-1134 match without it).
# Injections (u3e_ipl.py) 'prio_formula_undeclared', 'prio_formula_check'.
# OFF since 2026-12-05: pimm.py now computes VPIM's formula on the boot's
# range (ref/pimm/pimm.py i_calculate_priority_from_minimum, PRIO_HIGH /
# PRIO_LOW), so 1131 matches with no projection; the compare itself
# catches a pimm.py that gives X again (injection 'prio_pimm_identity').
# The two injections above are SUPERSEDED (u3e_ipl.py).
DECLARE_PRIO_FORMULA = False
PRIO_FORMULA = [12]           # VPIM's _PRIO_SHIFT_AMOUNT (an injection changes it)


def declare_prio_formula(p, an0, fails):
    """DECLARE_PRIO_FORMULA, above."""
    x, y = p.ir_field('x'), p.ir_field('y')
    out = []
    for f in fails:
        if f.startswith('reg %d: firmware ' % y):
            fv, xv = p.an.get(y), an0.get(x)
            fp = p.r.get(0x13)
            hi = fp and p.mem.get((fp[1] + 9) & PU.M32)
            lo = fp and p.mem.get((fp[1] + 10) & PU.M32)
            w = f.split()
            try:
                pv = w[w.index('pimm.py') + 1].split(':')
                pv = (int(pv[0], 16), int(pv[1], 16))
            except (ValueError, IndexError):
                pv = None
            ok = all(v and not PU.is_stale(v) for v in (fv, xv, hi, lo)) and pv
            if ok:
                want = (lo[1] + (((hi[1] - lo[1]) & PU.M32) >> PRIO_FORMULA[0]) * xv[1]) & PU.M32
                ok = fv == (pimm.INT, want) and pv == (pimm.INT, xv[1])
            if ok:
                print('      declared: A%d := %s = %x + ((%x - %x) >> %d) * %x (VPIM\'s formula'
                      ' on R13\'s record), pimm.py %s (prio_formula, OURS range)'
                      % (y, fmt(fv), lo[1], hi[1], lo[1], PRIO_FORMULA[0], xv[1], fmt(pv)))
                continue
        out.append(f)
    return out


PIMM_NOW = {}                 # pimm.py's registers and memory after the step (run())


def pimm_now_step(m, lines):
    for ln in lines:
        f = ln.split()
        if f[0] in ('R', 'M'):
            w = (int(f[2][:2], 16), int(f[2][2:], 16))
            if f[0] == 'R':
                PIMM_NOW['reg'][int(f[1])] = w
            else:
                PIMM_NOW['mem'][m.load + int(f[1])] = w


def pair_deref_reg(p, m, regs):
    """CARRY_DEREF_REG, above: record the pairs for the registers just
    declared."""
    for i in regs:
        fv, pv = p.an.get(i), PIMM_NOW['reg'].get(i)
        if not fv or PU.is_stale(fv) or not pv or pv[0] & ~1 != pimm.REF:
            continue
        end, n = pv, 0
        while end and end[0] & ~1 == pimm.REF and n < 16:
            end, n = PIMM_NOW['mem'].get(end[1]), n + 1
        if end and (end[0] & ~1, end[1]) == (fv[0] & ~1, fv[1]):
            DEREF_PAIRS.add((tuple(fv), tuple(pv)))


CARRIED = set()
# U3e eighteenth step (2026-12-04): put_marked_value x, y on A[y] a REFo
# held directly runs the immediate's own row (setup.ODPF0_OWN_ROW): the
# firmware walks the single reference, gives its cell back to R19 (the
# cell := {VECT0x, the old head}) and puts the value reached in A[x] and
# A[y] (MRB as read); pimm.py marks the reference (TR-248 sec. 6, PDSS
# marks the source first): x = y = {REFx, cell}, and collects nothing.
# Declared (OURS, projections of the firmware's single-reference GC, which
# pimm.py does not have): the freed cell as declare_col_free's (the end of
# A[y]'s REFo chain before the instruction, linked to R19's old head;
# DECLARE_PMV_REFO_FREE), and the registers as declare_marked_carried's
# (V the end of pimm.py's chain, a constant; DECLARE_PMV_REFO), x then in
# CARRIED.  Applied only when the trace holds 3278 (PMV_REFO_ROW).
# Injections (u3e_ipl.py): 'pmv_refo_free_undeclared',
# 'pmv_refo_regs_undeclared'.
# The register pair (V, pimm.py's {REFx, cell}) is then carried where the
# value is copied on (same_carried: a set_* argument, a record cell, a
# pick's argument; PMV_DEREF, CARRY_PMV_REFO), as READ_DEREF's.
PMV_REFO_ROW = 0x3278
SMV_REFO_ROW = 0x32ba         # set_marked_value's twin of 3278 (U3e eighteenth step)
DECLARE_PMV_REFO_FREE = True
DECLARE_PMV_REFO = True
CARRY_PMV_REFO = True
PMV_DEREF = set()             # (the firmware's value, pimm.py's {REFx, cell})
# U3e twenty-first step (2026-12-05): set_marked_value on a REFx (u3e_ipl
# 1135; setup.ODPF7_TAGS_RUN + 07).  COND false, 32b9 case-branches on
# 32b8's case_tag_setup (column 5) to row 1, 32a1: W1d := MAR2, MDR1 :=
# [MAR2], the shared cell read and NOT freed (no R19 write: the MRB is on);
# 3298 sets up the case again on the word read and 3299 branches to its row
# (1135: 32a5, an ATOMx: A[y] := {ATOMo, MDR1}, 32b4 [MAR1] := MDR1).  So
# the firmware stores the VALUE REACHED in A[y] and argv[x]; pimm.py's
# i_set_marked_value keeps the marked reference {REFx, cell}.  Declared
# (OURS projection, as the REFo walk's but with no freed cell): the
# registers and argv[x] against the end of pimm.py's chain (MRB dropped),
# the pair carried (PMV_DEREF).  Keyed on 32a1 alone (SMV_REFX_ROW): the
# REFo injections smv_cond_off / smv_cond_inverted reach 32a0 -> 3298 and
# must stay undeclared.  Injection (u3e_ipl.py): 'smv_refx_undeclared'.
SMV_REFX_ROW = 0x32a1
DECLARE_SMV_REFX = True
# The REFo walk's projection (a single reference's cell freed, the value
# reached) holds only when A[y] WAS a REFo before the instruction: a walk
# entered on a REFx (a shared cell) is left undeclared.  Without this the
# walk on a REFx gives the same value, word count, R19 and memory at 1135
# as 32a1 and was declared as the walk (injection 'smv_cond_mrb_blind'
# then PASSed, only its declaration lines differing).


def smv_y_tag(p, an0):
    a = an0.get(p.ir_field('y'))
    return None if not a or PU.is_stale(a) else a[0]


def declare_set_marked(p, m, rn, lines, r0, fails, refo_row, row='refo walk'):
    """set_marked_value x, y (U3e eighteenth step): the argument cell
    R10 + x against pimm.py's A line (argv[x]), as cmp_set_value's; on
    the REFo walk (32ba) the firmware's value V against pimm.py's marked
    reference W when V is the end of W's chain in pimm.py's memory (OURS
    projection, as declare_marked_carried's; the pair carried, PMV_DEREF)."""
    cell = r0[0x10][1] + p.ir_field('x')
    al = [ln.split() for ln in lines if ln.startswith('A ')]
    if len(al) != 1 or int(al[0][1]) != p.ir_field('x'):
        return fails + ['set_marked_value: pimm.py A lines %s' % al]
    pv = (int(al[0][2][:2], 16), int(al[0][2][2:], 16))
    fv = p.mem.get(cell)
    tag = 'heap %x: firmware wrote ' % cell
    out = [f for f in fails if not f.startswith(tag)]
    if same_carried(rn, fv, pv, 'argv[%d]' % p.ir_field('x')):
        return out
    w, n = pv, 0
    while refo_row and DECLARE_PMV_REFO and w and w[0] & ~1 == pimm.REF and n < 16:
        w, n = m.mem.get(w[1]), n + 1
    if refo_row and DECLARE_PMV_REFO and n and w and w[0] not in check_pu.POINTER_TAGS \
            and fv == (w[0] & ~1, w[1]):
        print('      declared: argv[%d] := %s, the end of pimm.py\'s chain (set_marked_value'
              ' %s; pimm.py %s)' % (p.ir_field('x'), fmt(fv), row, fmt(pv)))
        PMV_DEREF.add((fv, pv))
        return out
    return out + ['cell R10+%d (%x): firmware %s, pimm.py argv[%d] %s'
                  % (p.ir_field('x'), cell, fmt(fv), p.ir_field('x'), fmt(pv))]


def declare_marked_carried(p, m, fails, refo_row=False, label='put_marked_value refo row'):
    x, y = p.ir_field('x'), p.ir_field('y')
    if y not in CARRIED and not refo_row:
        return fails
    out, ok = [], True
    for f in fails:
        hit = re.match(r'reg (\d+): firmware (\w\w):(\w+), pimm\.py (\w\w):(\w+)$', f)
        if hit and int(hit.group(1)) in (x, y):
            v = (int(hit.group(2), 16), int(hit.group(3), 16))
            w, n = (int(hit.group(4), 16), int(hit.group(5), 16)), 0
            pw = w
            while w and w[0] & ~1 == pimm.REF and n < 16:
                w, n = m.mem.get(w[1]), n + 1
            if n and w and w[0] not in check_pu.POINTER_TAGS and v == (w[0] & ~1, w[1]):
                if y in CARRIED:
                    print('      declared: A%s := %s, the end of pimm.py\'s chain (carried from'
                          ' A%d)' % (hit.group(1), fmt(v), y))
                else:
                    print('      declared: A%s := %s, the end of pimm.py\'s chain (%s;'
                          ' pimm.py %s)' % (hit.group(1), fmt(v), label, fmt(pw)))
                    PMV_DEREF.add((v, pw))
                continue
            ok = False
        out.append(f)
    if ok:
        CARRIED.add(x)
        if refo_row:                # A[y] holds the value too (x == y at u3e_ipl 557)
            CARRIED.add(y)
    return out


DECLARE_READ_INDIRECT = True  # injection 'read_indirect_undeclared' (U3d)
DECLARE_FRESH_MRB = True      # injection 'fresh_mrb_undeclared' (U3d)
# SP_SET_REUSED / SP_SET_FRESH (injections 'sp_set_reused_off', U3d, and
# 'sp_set_fresh_off', U3e) were removed in the U3e fifteenth step: with
# pimm.py's write_variable in the firmware's layout, sp moves past each
# write_*'s cell, so the new structure's cells no longer lie where the
# old sp pointed and neither switch was caught (inject_rediff vs
# 05516519).  The forced sp compare stays: it is stricter, never looser.
CARRY_FRESH_MRB = True        # injection 'fresh_mrb_carried_off' (U3d)
# CARRY_READ_INDIRECT (injection 'read_indirect_carried_off', U3d) was
# removed in the U3e fifteenth step: with pimm.py's write_variable in the
# firmware's layout no register differs, so nothing is carried.


FRESH = set()                 # firmware structures declared 'mrb' (run() empties it)


def carried_fresh_mrb(p, rn, fails):
    """The declared differences carried by a copy (U3d).  'mrb': a later
    register or cell that holds a pointer to a structure declared at its
    put_reused_structure (FRESH) differs from pimm.py's in the MRB alone
    (firmware off, pimm.py on).  'read_single': the same for a reference
    read_single declared."""
    out = []
    for f in fails:
        w = f.replace(',', '').split()
        if ('firmware' in w and 'pimm.py' in w and w[0] in ('reg', 'heap')
                and 'write' not in w):
            try:
                fv = w[w.index('firmware') + 1].split(':')
                pv = w[w.index('pimm.py') + 1].split(':')
                fv, pv = (int(fv[0], 16), int(fv[1], 16)), (int(pv[0], 16), int(pv[1], 16))
            except (ValueError, IndexError):
                fv = pv = None
            if CARRY_FRESH_MRB and fv and fv[1] in FRESH and pv == (fv[0] | 1, rn.f2p.get(fv[1])):
                print('      declared: %s %s holds %s, pimm.py %s (mrb, carried)'
                      % (w[0], w[1].rstrip(':'), fmt(fv), fmt(pv)))
                continue
            if CARRY_READ_SINGLE and fv and fv[1] in READ_SINGLE and not fv[0] & 1 \
                    and pv == (fv[0] | 1, rn.f2p.get(fv[1])):
                print('      declared: %s %s holds %s, pimm.py %s (read_single, carried)'
                      % (w[0], w[1].rstrip(':'), fmt(fv), fmt(pv)))
                continue
            if CARRY_PMV_REFO and fv and (fv, pv) in PMV_DEREF:
                print('      declared: %s %s holds %s, pimm.py %s (put_marked_value refo, carried)'
                      % (w[0], w[1].rstrip(':'), fmt(fv), fmt(pv)))
                continue
            if CARRY_DEREF_REG and fv and (fv, pv) in DEREF_PAIRS:
                print('      declared: %s %s holds %s, pimm.py %s (deref_reg, carried)'
                      % (w[0], w[1].rstrip(':'), fmt(fv), fmt(pv)))
                continue
        out.append(f)
    return out


def declare_fresh_mrb(p, rn, lines, after, fails, cells=None):
    """The declared difference 'mrb' of U1 (check_pu.py: put_list,
    put_vector_N), met in put_reused_structure (U3d): on a structure it
    may not reuse (the stream program's consumer, A0 a LISTx: 31ec-31ed
    do not end) the firmware takes new cells (31ee -> 31a1 -> 31a4, the
    R1a list) and gives x the new structure MRB off, a single reference;
    pimm.py's i_put_reused_structure takes new cells always and marks
    the pointer MRB on.  Drops 'reg x' when the two differ only in the MRB
    and the firmware's cells are new to the renaming (then its z cells are
    paired with pimm.py's z), and
    the sp compare the unpaired cells made fail, if R02 now pairs."""
    x = p.ir_field('x')
    out, paired = [], False
    for f in fails:
        if f.startswith('reg %d: firmware ' % x):
            fv = p.an.get(x)
            pv = [ln.split()[2] for ln in lines if ln.startswith('R %d ' % x)]
            pv = (int(pv[0][:2], 16), int(pv[0][2:], 16)) if pv else None
            if fv and pv and fv[0] in check_pu.POINTER_TAGS and not fv[0] & 1 \
                    and pv[0] == fv[0] | 1 and fv[1] not in rn.f2p and pv[1] not in rn.p2f:
                for k in range(p.ir_field('z') if cells is None else cells):
                    # the z new cells (put_vector_N: N, put_list: 2), cell by cell
                    rn.pair(fv[1] + k, pv[1] + k)
                FRESH.add(fv[1])
                paired = True
                print('      declared: A%d := %s, MRB off, pimm.py %s (mrb)' % (x, fmt(fv), fmt(pv)))
                continue
        out.append(f)
    if paired:
        r02 = p.r.get(SU.R_SP)
        out = [f for f in out if not (f.startswith('sp: ') and '->' not in f and r02
                                      and rn.f2p.get(r02[1]) == after.get('sp'))]
    return out


# F1 close (2026-12-05): put_list's pointer is MRB off on both machines
# (the held 31d0 writes A[x] := {LISTo, MAR1}: TGIF 2, EM1 04; pimm.py's
# i_put_list since then).  The two pointers are then equal and the
# compare pairs the first cell only: the structure's other cells are
# paired here, cell by cell, as declare_fresh_mrb pairs them when the MRB
# differs (a structural fact of the two allocators, no declaration).
# Injection 'fresh_same_unpaired' (u3e_ipl.py).
PAIR_FRESH_SAME = True


def pair_fresh_same(p, rn, lines, cells):
    x = p.ir_field('x')
    fv = p.an.get(x)
    pv = [ln.split()[2] for ln in lines if ln.startswith('R %d ' % x)]
    pv = (int(pv[0][:2], 16), int(pv[0][2:], 16)) if pv else None
    if not fv or not pv or PU.is_stale(fv) or fv[0] != pv[0] or fv[0] not in check_pu.POINTER_TAGS:
        return
    if rn.f2p.get(fv[1]) not in (None, pv[1]) or rn.p2f.get(pv[1]) not in (None, fv[1]):
        return
    for k in range(cells):
        rn.pair(fv[1] + k, pv[1] + k)


# U3e (2026-11-30): the put_* that build a new structure, and its cells.
# The firmware takes them off a free list and gives x the pointer MRB off;
# pimm.py takes them at hp and marks the pointer MRB on: U1's declared
# 'mrb' (check_pu.py), declared here as at put_reused_structure.
FRESH_CELLS = {'put_list': 2, 'put_vector_1': 1, 'put_vector_2': 2, 'put_vector_3': 3,
               'put_vector_4': 4, 'put_vector_5': 5, 'put_vector_6': 6}
DECLARE_SIZED_POP = True      # injection 'sized_pop_undeclared' (u3e_ipl.py)
# put_list / put_vector_N always set sp to the new structure (as
# put_reused_structure, SP_SET_REUSED): pimm.py's sp can equal its old
# value (the new cells at hp where the last write_* left sp); U3e
# (SP_SET_FRESH removed in the U3e fifteenth step; see SP_SET_REUSED's note.)


def declare_sized_pop(p, mem0, fails, reg='x'):
    """The declared difference 'sized_pop' (U3e, OURS): a structure of
    three cells or more comes off the size-N free list whose head is the
    parameter cell (10 : N) (pu.param_base() + N; start's 3384 links
    them, sized_check): the firmware moves the head to the popped
    record's link, pimm.py keeps no such list.  Drops 'heap h' for h a
    (10 : 3..8) cell when its old value pointed at the cell x now points
    at and its new value is that cell's old content (the link).
    new_vector's header (U3e ninth step) is popped so too, into y."""
    x = p.ir_field(reg)
    xv = p.an.get(x)
    out = []
    for f in fails:
        w = f.split()
        if f.startswith('heap ') and 'pimm.py no write' in f and xv:
            h = int(w[1].rstrip(':'), 16)
            old = mem0.get(h)
            if 3 <= h - PU.param_base() <= 8 and old and old[1] == xv[1] \
                    and p.mem.get(h) == mem0.get(old[1]):
                print('      declared: (10 : %d) %x := %s, the size-%d list popped (sized_pop)'
                      % (h - PU.param_base(), h, fmt(p.mem.get(h)), h - PU.param_base()))
                continue
        out.append(f)
    return out


# U3e ninth step (2026-12-01; ref/pu/readme/u3e.md "U3e, ninth step"):
# new_vector's vector, the declared correspondence 'vector_layout' (OURS
# projection; its parts labelled below).  The firmware's vector is a
# three-cell header taken off the size-3 list (10 : 3) (1e84 -> 3331),
# written {VDESC, body}, {INTo, n}, {INTo, n} (1e85-1e88: W19, 1e83's
# {VDESC, R1f's block}), and n cells of {INTo, 0} at the body (1f0e-1f17),
# a block cut from R1f (1ee8-1ef3); pimm.py's (i_new_vector -> vnew) is
# the same header at hp with the body right after it (hp + 3).  The header
# is DOCUMENTED / HELD-SOURCE: library/kbn/kbnheap.kl1 116-124 (the
# linker's heap writer) writes a vector of 7 or more as {vect, A} ->
# {vdesc, A1}, {integer, Len}, {integer, Len}, the elements at A1; that
# A1 = A + 3 there is the writer's choice, which nothing reads:
# pimm.py's vbase / vsize go through the header (the descriptor's
# address, the first size cell) as the firmware's must.  So the two are
# one vector when A[y] is {VECTo, header} on both sides, both headers'
# first words are VDESC, and then the header cells pair by position and
# the n body cells (n pimm.py's size) pair by position from the address
# each header names.  Only then: the cells are paired (rn.pair) BEFORE the
# generic compare, which then checks every cell (both sizes, each element,
# A[y]); the header's first word, {VDESC, b} (VDESC is no pointer tag of
# check_pu.Rename), is taken as equal when b pairs with pimm.py's address.
# Nothing is paired when a guard fails, or when a cell is already paired
# (the generic FAIL stands).  Applies to new_vector only.
DECLARE_NEW_VECTOR = True     # injection 'nv_layout_undeclared' (u3e_ipl.py)
# The one cell the firmware writes past the body, at b + n, which is R1f
# after the instruction (the block's end, the new free-area start): the
# page loop 1eef-1ef8's last mark ({02, 400} at e000cfb8 in the ipl run).
# What reads it is not known (UNDECIDED; PU_OPEN); declared as a write to
# the free area past the allocation pointer, which pimm.py has no
# counterpart for: OURS.  Exactly that address; any other stray write FAILs.
DECLARE_NV_TOP = True         # injection 'nv_top_undeclared' (u3e_ipl.py)
# new_vector's header off (10 : 3): declare_sized_pop on y (the vector)
NV_SIZED_POP = True           # injection 'nv_pop_undeclared' (u3e_ipl.py)
STEP_POKES = []               # injections: f(p, name) after the held run, before the compare
# U3e ninth step (2026-12-01): put_variable's new cell.  The firmware takes
# it off R19 (f2000006 at 166), pimm.py at hp (e0008636); both write
# {UNDF, 0} there and give x and y {REFo, cell}.  The generic compare
# (u2_append.compare) checks the firmware's heap writes before the R
# lines pair the cells, so a new cell on both sides FAILs as 'firmware
# wrote, pimm.py no write'.  For the instructions here the R lines'
# pointers pair first (cells new to the renaming on both sides, the same
# tag): the order of the compare, which then checks the cell and the
# registers as before (OURS, the harness).  Injection 'pv_pair_first_off'.
REG_PAIR_FIRST = {'put_variable'}


def reg_pair_first(p, rn, lines):
    for ln in lines:
        if not ln.startswith('R '):
            continue
        i, w = int(ln.split()[1]), ln.split()[2]
        pv, fv = (int(w[:2], 16), int(w[2:], 16)), p.an.get(i)
        if fv and not PU.is_stale(fv) and fv[0] == pv[0] and fv[0] in check_pu.POINTER_TAGS \
                and fv[1] not in rn.f2p and pv[1] not in rn.p2f:
            rn.pair(fv[1], pv[1])
            print('      declared: A%d %s, pimm.py %s: the new cells paired first (reg_pair_first)'
                  % (i, fmt(fv), fmt(pv)))


def pair_new_vector(p, m, rn, lines):
    """Pair new_vector's firmware vector with pimm.py's (DECLARE_NEW_VECTOR).
    Returns (header, pimm.py's header, body, pimm.py's body, n) or None."""
    y = p.ir_field('y')
    fv = p.an.get(y)
    pr = [ln.split()[2] for ln in lines if ln.startswith('R %d ' % y)]
    if not fv or not pr:
        return None
    pv = (int(pr[0][:2], 16), int(pr[0][2:], 16))
    vecto = pimm.VECT0 + 14
    if fv[0] != vecto or pv[0] != vecto:
        return None
    pm = {}
    for ln in lines:
        if ln.startswith('M '):
            w = ln.split()[2]
            pm[m.load + int(ln.split()[1])] = (int(w[:2], 16), int(w[2:], 16))
    h, ph = fv[1], pv[1]
    hw, phw, psz = p.mem.get(h), pm.get(ph), pm.get(ph + 1)
    if not hw or not phw or not psz or hw[0] != pimm.VDESC or phw[0] != pimm.VDESC:
        return None
    n = psz[1]
    cells = [(h + k, ph + k) for k in range(3)] + [(hw[1] + k, phw[1] + k) for k in range(n)]
    if any(a in rn.f2p or b in rn.p2f for a, b in cells):
        return None
    for a, b in cells:
        rn.pair(a, b)
    return (h, ph, hw[1], phw[1], n)


def declare_new_vector(p, rn, nv, fails):
    """After the compare: drop the header's first word ({VDESC, b} where
    pimm.py has {VDESC, b'}, b paired with b') and, with DECLARE_NV_TOP,
    the firmware's write at b + n when that is R1f after the instruction."""
    h, ph, b, pb, n = nv
    print('      declared: new_vector A%d: header %x (3 cells) + body %x (%d cells) ='
          ' pimm.py %x + %x, paired cell by cell (vector_layout)' % (p.ir_field('y'), h, b, n, ph, pb))
    out = []
    r1f = p.r.get(0x1f)
    for f in fails:
        w = f.split()
        if f.startswith('heap %x: firmware ' % ph) and 'write' not in w:
            fw = p.mem.get(h)
            if fw and fw[0] == pimm.VDESC and rn.f2p.get(fw[1]) == pb and fw[1] == b:
                print('      declared: header word 0 %x = %s, pimm.py {VDESC, %x} (vector_layout)'
                      % (h, fmt(fw), pb))
                continue
        if DECLARE_NV_TOP and f.startswith('heap %x: firmware wrote ' % (b + n)) \
                and f.endswith('pimm.py no write') and r1f and r1f[1] == b + n:
            print('      declared: %x := %s, past the body at R1f (the free area; nv_top, OURS)'
                  % (b + n, fmt(p.mem.get(b + n))))
            continue
        out.append(f)
    return out


# U3e tenth step (2026-12-01; ref/pu/readme/u3e.md "U3e, tenth step"),
# and since the merger replacement (2026-12-01, "the merger replacement",
# pimm.py's merger the firmware's): merge's merger.  The firmware
# (3e54-3e7x) makes a 5-cell merger record R off the size-5 list (10 : 5)
# and the input cell off R19, written {MGHOK, R} (tag 28: PIMOS
# debugger/inspector/tagtbl.kl1:56, HELD-SOURCE), A[y] := {REFo, cell},
# and R = A[x] (the output), {GOAL, 1} (the input count), {FPREC, R13},
# {MOD, m}, {INTo, pc - m}, with m the module holding the merge
# instruction (role INFERENCE: the Mod / Offs pair of PIMOS's merger
# exceptions, kernel/builtin/excpt_tbl.kl1:54,63).  pimm.py's i_merge
# writes the same five words and the same input cell, off its heap
# pointer.  The pairing 'merger_cells' (OURS: where each machine takes
# cells): A[y] is {REF*, c} on both sides, both c hold {MGHOK, R}; c
# pairs with c and R + i with rec + i BEFORE the generic compare, which
# then checks every word.  One word is declared after it
# ('merger_fpp'): word 2, {FPREC, R13} on the firmware (the current
# foster-parent frame) against pimm.py's {FPREC, its current shoen
# record} (0, the root, in the IPL: pimm.py has no frame).  The
# firmware's (10 : 5) pop by sized_pop.  The merger counts in R16 (the
# firmware's R16 + 1 at 3e7x; pimm.py counts it in its shoen, none in
# the IPL): counted in r16_check (MERGERS_IN_R16, INFERENCE: ccc a child
# count, TM-1044 s11 counts a merger record among its foster parent's
# children).
DECLARE_MERGER = True         # injection 'merger_undeclared' (u3e_ipl.py)
MERGERS_IN_R16 = True         # injection 'merger_r16_off' (u3e_ipl.py)
MGHOK = 0x28                  # PIMOS debugger/inspector/tagtbl.kl1:56
MERGER_SIZE = 5               # the cells the firmware writes at R (3e5f-3e7x)


def pair_merger(p, m, rn, lines, pc):
    """Pair merge's firmware merger cells with pimm.py's (DECLARE_MERGER).
    Returns the description for declare_merger, or None (a guard failed)."""
    y = p.ir_field('y')
    fy = p.an.get(y)
    regs, pm = {}, {}
    for ln in lines:
        f = ln.split()
        if f[0] in ('R', 'M'):
            v = (int(f[2][:2], 16), int(f[2][2:], 16))
            if f[0] == 'R':
                regs[int(f[1])] = v
            else:
                pm[m.load + int(f[1])] = v
    py = regs.get(y)
    if not fy or fy[0] & ~1 != pimm.REF or not py or py[0] & ~1 != pimm.REF:
        return None
    c, pc_ = fy[1], py[1]
    hw, hp = p.mem.get(c), pm.get(pc_)
    if not hw or hw[0] != MGHOK or not hp or hp[0] != MGHOK:
        return None
    r, rec = hw[1], hp[1]
    cells = [(c, pc_)] + [(r + i, rec + i) for i in range(MERGER_SIZE)]
    if any(rn.f2p.get(a, b) != b or rn.p2f.get(b, a) != a for a, b in cells):
        return None
    for a, b in cells:
        rn.pair(a, b)
    return dict(c=c, pc=pc_, r=r, rec=rec, pm=pm)


def declare_merger(p, rn, mg, fails):
    """After the compare: word 2's foster parent (merger_fpp)."""
    r, rec = mg['r'], mg['rec']
    print('      declared: merge: input %x {MGHOK, %x} = pimm.py %x {MGHOK, %x}, the record\'s'
          ' %d cells paired (merger_cells)' % (mg['c'], r, mg['pc'], rec, MERGER_SIZE))
    r13 = p.r.get(0x13)
    out = []
    for f in fails:
        w = f.split()
        if f.startswith('heap %x: ' % (rec + 2)):
            fw, pv = p.mem.get(r + 2), mg['pm'].get(rec + 2)
            if fw and r13 and fw == (FPREC, r13[1]) and pv and pv[0] == FPREC:
                print('      declared: record word 2 %x := %s (R13), pimm.py %s, its current'
                      ' shoen (merger_fpp)' % (r + 2, fmt(fw), fmt(pv)))
                continue
        out.append(f)
    return out


# The merger replacement (2026-12-01) had 'merger_mrb', an OURS
# projection: pimm.py's put_list marked its pointer MRB on where the held
# 31d0 writes {LISTo, MAR1} (TGIF 2, EM1 04), and before u3e_ipl 339's
# get_value the firmware's A0 was given pimm.py's MRB so that it ran the
# merger's copying arm as pimm.py did.  Removed at F1's close
# (2026-12-05): pimm.py's put_list (and put_reused_structure of a list)
# give the pointer MRB off as the held words do, both machines run the
# reuse arm (3d01-3d0c) on the held trajectory, and the firmware's state
# is its own.  Its injection 'merger_mrb_off' is SUPERSEDED (u3e_ipl.py).
#
# The merger's arm reached by a wake (cmp_wake: u3e_ipl 484, a
# get_bound_value binds a variable a goal waits on to a list whose cdr is
# a merger's input stream) or by a get_value / get_bound_value that is no
# wake (339, 501, ...): prepair_merger before the compare pairs the new
# cells through the writes, declare_merger_unify after it declares the
# new variable's value word.  Detected by pimm.py's M lines writing a
# merger cell (the copying arm, 3d92, u3e_merger.py 'listx': no longer
# met in the ipl) or by the reuse arm's 3d01 in the trace.  OURS
# (pairing and a declared value word; no firmware state is changed).
# Injection 'wake_merger_undeclared' (u3e_ipl.py).
DECLARE_WAKE_MERGER = True
REUSE_ARM = 0x3d01             # the reuse arm's first word (u3e_merger.py 'reuse')
REUSE_CELL = True


def merger_lines(lines):
    """Whether pimm.py's M lines write a merger input cell {MGHOK, ..}."""
    return any(ln.startswith('M ') and int(ln.split()[2][:2], 16) == MGHOK for ln in lines)


def prepair_merger(p, m, rn, lines, mem0=None):
    """The merger's arm: its new cells (the reuse arm's variable off R19
    or in the reused reference cell; the copying arm's cons off R1a and
    variable; pimm.py's off its heap) are reached only through
    cells, so pair them before the compare by following each pimm.py
    write to a paired cell to the firmware's word there, to a fixed point
    (OURS: where each machine takes cells)."""
    pm = []
    for ln in lines:
        f = ln.split()
        if f[0] == 'M':
            pm.append((m.load + int(f[1]), (int(f[2][:2], 16), int(f[2][2:], 16))))
    if mem0 is not None and REUSE_CELL:
        # the reuse arm's new variable in a cell the firmware reused (F1
        # close, u3e_ipl 484: 3d02's ADF 3 takes MAR1, the cell the input
        # was reached through, {REFo, the input cell}, its one reference;
        # at 339 the input was held in a register and 3d02 popped R19):
        # pimm.py collects nothing, so that cell's old pairing ends (OURS,
        # as UNPAIR_FREED).  Injection 'reuse_cell_kept' (u3e_ipl.py).
        for pa, pv in pm:
            fa = rn.p2f.get(pa)
            fv = p.mem.get(fa) if fa is not None else None
            if fv and fv[0] == pv[0] and fv[0] & ~1 == pimm.REF and fv[1] in rn.f2p \
                    and pv[1] not in rn.p2f and p.mem.get(fv[1]) == (pimm.UNDF, fv[1]) \
                    and mem0.get(fv[1]) != p.mem.get(fv[1]):
                old = rn.f2p.pop(fv[1])
                rn.p2f.pop(old, None)
                print('      declared: cell %x reused as the merger\'s new variable (its one'
                      ' reference); unpaired from pimm.py %x (reuse_cell)' % (fv[1], old))
    more = True
    while more:
        more = False
        for pa, pv in pm:
            fa = rn.p2f.get(pa)
            fv = p.mem.get(fa) if fa is not None else None
            if fv and fv[0] == pv[0] and fv[0] in check_pu.POINTER_TAGS \
                    and pv[1] not in rn.p2f and fv[1] not in rn.f2p:
                rn.pair(fv[1], pv[1])
                if fv[0] & ~1 == pimm.LIST and fv[1] + 1 not in rn.f2p and pv[1] + 1 not in rn.p2f:
                    rn.pair(fv[1] + 1, pv[1] + 1)       # a cons: both its cells
                more = True


def declare_merger_unify(p, m, rn, mem0, fails):
    """The merger's arm, the writes the two hold differently: the new
    variable's value word (the firmware's {UNDF, its own address},
    pimm.py's {UNDF, 0}: neither reads it, OURS, 'merger_var'); on the
    copying arm (not met in the ipl since F1's close) also the car cell
    marked in place where pimm.py's was marked already, and the old cdr
    cell's REF re-stamped REFx, a cell pimm.py does not have
    ('merger_copy')."""
    out = []
    for f in fails:
        w = f.split()
        if f.startswith('heap ') and ': firmware 08:' in f and f.endswith('pimm.py 08:00000000'):
            pa = int(w[1].rstrip(':'), 16)
            fa = rn.p2f.get(pa)
            if fa is not None and p.mem.get(fa) == (pimm.UNDF, fa):
                print('      declared: new variable %x := %s, pimm.py %x {UNDF, 0} (merger_var)'
                      % (fa, fmt(p.mem.get(fa)), pa))
                continue
        if f.startswith('heap ') and (f.endswith('pimm.py no write') or ': firmware wrote ' in f):
            a = int(w[1].rstrip(':'), 16)
            old, new = mem0.get(a), p.mem.get(a)
            pa = rn.f2p.get(a)
            if old and new and new == (old[0] | 1, old[1]) and old[0] != new[0]:
                pw = m.mem.get(pa) if pa is not None else None
                if pw and pw[0] == new[0] and old[0] in check_pu.POINTER_TAGS \
                        and rn.f2p.get(old[1]) == pw[1]:
                    print('      declared: %x %s -> %s marked in place, pimm.py %x holds it'
                          ' marked (\'mrb\'; merger_copy)' % (a, fmt(old), fmt(new), pa))
                    continue
                if pa is None and old[0] == pimm.REF and rn.f2p.get(old[1]) is not None:
                    print('      declared: %x %s -> %s, the cdr cell re-stamped; pimm.py holds'
                          ' the variable %x in the cons (\'indirect\'; merger_copy)'
                          % (a, fmt(old), fmt(new), rn.f2p[old[1]]))
                    continue
        out.append(f)
    return out


def declare_merger_pop(p, mg, mem0, fails):
    """merge's record off (10 : 5): sized_pop with the record's address."""
    out = []
    for f in fails:
        w = f.split()
        if f.startswith('heap ') and 'pimm.py no write' in f:
            h = int(w[1].rstrip(':'), 16)
            old = mem0.get(h)
            if h - PU.param_base() == MERGER_SIZE and old and old[1] == mg['r'] \
                    and p.mem.get(h) == mem0.get(old[1]):
                print('      declared: (10 : %d) %x := %s, the size-%d list popped (sized_pop)'
                      % (MERGER_SIZE, h, fmt(p.mem.get(h)), MERGER_SIZE))
                continue
        out.append(f)
    return out


def declare_read_indirect(p, m, rn, lines, after, mem0, fails):
    """The declared difference 'read_indirect' (U3d; re-cut in the U3e
    fifteenth step, 2026-12-03): reading an element of a structure
    write_variable built, from a shared structure (reached through a
    REFx).  The element is {REF, its variable cell} in both models since
    pimm.py writes the firmware's layout (i_write_variable; until then
    pimm.py's element was the variable itself, and this declaration also
    paired the firmware's register with it, the 'reg' half, now gone with
    its carried form).  The firmware re-stamps the element MRB on in
    place (a shared reference now held twice); pimm.py's taken marks the
    register's copy and writes no cell (PDSS read_car: "SetMrbof(car,
    MRBON)" on the copy; HELD-SOURCE).  Drops 'heap a' when a is the
    firmware cell paired with pimm.py's element (its sp before the
    instruction), held {REF, c} and only its MRB was turned on."""
    el = after.get('sp')
    el = el - 1 if el is not None else None
    fel = rn.p2f.get(el, el)              # the firmware's element cell
    out = []
    for f in fails:
        w = f.split()
        if f.startswith('heap ') and 'pimm.py no write' in f:
            a = int(w[1].rstrip(':'), 16)
            old, new = mem0.get(a), p.mem.get(a)
            if old and new and a == fel and old[0] & ~1 == pimm.REF \
                    and new == (old[0] | 1, old[1]) and old[0] != new[0]:
                print('      declared: element %x re-stamped %s (read_indirect)' % (a, fmt(new)))
                continue
        out.append(f)
    return out


# U3e thirteenth step (2026-12-02): read_variable on a list reached with
# every MRB off (u3e_ipl 349, the merger's one-message list, its cdr
# {REFo, an unbound variable}; the list from 347's switch_on_non_list,
# DEREF_REG_PLAIN).  The firmware's refo row (pu.DEREF_RUN) leaves x the
# element as stored, {REFo, cell}; pimm.py's taken marks it {REFx, cell}
# (its sp_single is set by wait_vector only, not by a list's switch).
# PDSS read_car marks the car only when the pointer's MRB is on
# (HELD-SOURCE, as pimm.py's taken docstring cites): the firmware's
# reading.  Declared (OURS, a projection; the pimm.py gap is an open
# item): 'reg x' differing in the MRB alone, the firmware's MRB off and
# its word the element cell's as stored ('read_single', injection
# 'read_single_off').  And the structure pointer past the last element:
# R02 = the old R02 + 1 where pimm.py's sp = the cell paired with the old
# R02, + 1 (the cell after a structure is not paired; 'sp_step', the
# same injection).
DECLARE_READ_SINGLE = True
# U3e fourteenth step (2026-12-03) declared 'sp_step_indirect' here (R02
# one past an element write_variable filled 'indirect', the element's
# variable paired with pimm.py's sp - 1; injection 'sp_step_indirect_off',
# FAIL 355).  Removed in the fifteenth step: pimm.py's write_variable
# writes the firmware's layout, so the element cells pair and 'sp_step'
# covers 355.
# U3e fourteenth step: the 'read_single' difference carried by a copy (as
# 'mrb', CARRY_SAME): a later set_* argument or register holding the
# firmware's MRB-off reference to a cell read_single declared, where pimm.py
# holds the same reference MRB on (u3e_ipl 359 set_value of 349's A6).
# OURS projection.  Injection 'read_single_carried_off' (OBSERVED: FAIL
# 359, 'cell R10+1 (e00047f1): firmware 06:f200000d, pimm.py argv[1]
# 07:e010467b').
CARRY_READ_SINGLE = True
# U3e seventeenth step (2026-12-04): the same difference carried into a
# suspension (cmp_suspend, u3e_ipl 470: 468's switch_on_non_list suspends
# on A0, the firmware's {REFo, f200000d} where pimm.py holds {REFx, ..}
# since 349): the record's argument cell, and the variable's hook, whose
# MRB is the noting reference's (1c80 / 1c81), {HOOKo, record} where
# pimm.py's is HOOKx.  OURS projection of the open pimm.py gap.  Injection
# 'suspend_carried_off' (u3e_ipl.py).
CARRY_SUSPEND = True
READ_SINGLE = set()
# U3e nineteenth step (2026-12-04): the marked / guard dereference pairs
# (PMV_DEREF, DEREF_PAIRS: the firmware's value where pimm.py keeps a
# reference) carried into a suspension record's argument cells too
# (u3e_ipl 1113: argv 2 holds 00:3fff, set by set_marked_value 1035 from
# A1, where pimm.py's holds {REFx, ..}).  OURS projection, as
# CARRY_SUSPEND's.  Injection 'suspend_deref_carried_off' (u3e_ipl.py).
CARRY_SUSPEND_DEREF = True


# U3e seventeenth step (2026-12-04): new_atom's supply cells (u3e_ipl
# ATOM_SUPPLY).  The firmware steps (10 : 68) (the next atom) and (10 : 69)
# (the count left) in memory (1e46 / 1e47); pimm.py keeps the same supply
# as its counter next_atom (OURS) and writes no cell.  Declared (OURS, a
# projection): the two writes, when (10 : 68) = {ATOM, pimm.py's next_atom}
# (the atom A[x] got, compared with pimm.py's, + 1) and (10 : 69) =
# {INT, 2^24 - next_atom} after the instruction.
# Injection 'atom_supply_undeclared' (u3e_ipl.py).
DECLARE_ATOM_SUPPLY = True


def declare_atom_supply(p, m, fails):
    # pimm.py's counter after the instruction: the atom it gave A[x] + 1
    # (A[x] itself is compared with pimm.py's as any register; m is the
    # machine at the run's end, its next_atom further on)
    b = PU.param_base()
    a = p.an.get(p.ir_field('x'))
    if not a or PU.is_stale(a) or a[0] != pimm.ATOM:
        return fails
    nxt = a[1] + 1
    want = {b + 0x68: (pimm.ATOM, nxt), b + 0x69: (pimm.INT, 0x1000000 - nxt)}
    out = []
    for f in fails:
        w = f.split()
        if f.startswith('heap ') and 'pimm.py no write' in f:
            a = int(w[1].rstrip(':'), 16)
            if a in want and p.mem.get(a) == want[a]:
                print('      declared: supply cell %x := %s, pimm.py\'s next_atom %x (atom_supply)'
                      % (a, fmt(want[a]), nxt))
                continue
        out.append(f)
    return out


# U3e seventeenth step (2026-12-04): read_variable on an element {REFo, v}
# whose variable v is bound (u3e_ipl 530: the merger's copied cons, its
# cdr {REFo, f2000016}, f2000016 bound to the next message's list at 501).
# The firmware's refo row (34a0-34a2, 3498-3499, 3448; DEREF_RUN) follows
# the single reference: x := v's value, the element cell := that value in
# place, and v back on R19 ({VECT0x, the old head}, R19 := v, as
# col_free).  pimm.py's read_variable does not dereference (its docstring:
# 'the machine's read_variable dereferences what it takes at once ...
# here neither does') and its taken marks the reference: x := {REFx, v'}.
# Declared (OURS, a projection): the firmware's x and element cell both
# v's value as it stood, MRB off, pimm.py's x {REFx, v'} with v' paired
# with v and holding the same value (paired); v freed onto R19 (FREED).  The register's difference is carried
# as deref_reg's is (later compares meet pimm.py's reference, the
# firmware's value).  Injection 'read_deref_undeclared' (u3e_ipl.py).
DECLARE_READ_DEREF = True
READ_DEREF_KEPT = True        # injection 'read_deref_kept_off' (u3e_ipl.py; eighteenth step)
CARRY_READ_DEREF = True       # injection 'read_deref_carried_off' (u3e_ipl.py)
READ_DEREF = set()            # (the firmware's value, pimm.py's {REFx, v'})


def declare_read_deref(p, m, rn, lines, after, mem0, r0, fails):
    r02_0 = after.get('r02_0')
    if not r02_0 or PU.is_stale(r02_0):
        return fails
    fel = r02_0[1]
    old = mem0.get(fel)
    if not old or old[0] != pimm.REF:
        return fails
    v = old[1]
    val = mem0.get(v)
    head0, head = r0.get(0x19), p.r.get(0x19)
    if not val or val[0] & ~1 in (pimm.REF, pimm.UNDF) \
            or p.mem.get(fel) != val or not head0 or not head or PU.is_stale(head0):
        return fails
    freed = head[1] == v and p.mem.get(v) == (VECT0X, head0[1]) and not val[0] & 1
    # READ_DEREF_KEPT (U3e eighteenth step): a value with its MRB on (u3e_ipl
    # 1009, {0f, e0002cea}) takes the 3440 table's row 3, 3443: the
    # variable is given back (3455 R19 := XR, [v] := the value again, as it
    # was) and the element := the value in place, x := the value
    kept = READ_DEREF_KEPT and head[1] == head0[1] and p.mem.get(v) == val   # R19's tag not compared
    if not freed and not kept:
        return fails
    pv_ = rn.f2p.get(v)
    # pimm.py's variable v' holds the same value (paired, MRB aside)
    pw = m.mem.get(pv_) if pv_ is not None else None
    if not pw or pw[0] & ~1 != val[0] & ~1 or (rn.f2p.get(val[1]) if val[0] in check_pu.POINTER_TAGS
                                          else val[1]) != pw[1]:
        return fails
    out, hit = [], False
    for f in fails:
        w = f.split()
        if f.startswith('heap %x: firmware wrote ' % fel) or f.startswith('heap %x: firmware wrote ' % v):
            hit = True
            continue
        if f.startswith('reg ') and ': firmware ' in f and 'pimm.py no write' not in f:
            i = int(w[1].rstrip(':'))
            pv = [ln.split()[2] for ln in lines if ln.startswith('R %d ' % i)]
            pv = (int(pv[0][:2], 16), int(pv[0][2:], 16)) if pv else None
            if p.an.get(i) == val and pv_ is not None and pv == (pimm.REF | 1, pv_):
                READ_DEREF.add((tuple(val), pv))
                print('      declared: A%d := %s, the value of the element %x\'s variable %x;'
                      ' pimm.py %s (read_deref)' % (i, fmt(val), fel, v, fmt(pv)))
                hit = True
                continue
        out.append(f)
    if hit and freed:
        print('      declared: element %x := %s in place, variable %x back on R19 (read_deref;'
              ' pimm.py writes no cell)' % (fel, fmt(val), v))
        FREED.append(v)
    elif hit:
        print('      declared: element %x := %s in place, variable %x kept (read_deref;'
              ' pimm.py writes no cell)' % (fel, fmt(val), v))
    return out


def declare_read_single(p, rn, lines, after, mem0, fails):
    if not DECLARE_READ_SINGLE:
        return fails
    r02_0 = after.get('r02_0')
    el = mem0.get(r02_0[1]) if r02_0 and not PU.is_stale(r02_0) else None
    out = []
    for f in fails:
        w = f.split()
        if f.startswith('reg ') and ': firmware ' in f and 'pimm.py no write' not in f:
            i = int(w[1].rstrip(':'))
            fv = p.an.get(i)
            pv = [ln.split()[2] for ln in lines if ln.startswith('R %d ' % i)]
            pv = (int(pv[0][:2], 16), int(pv[0][2:], 16)) if pv else None
            if fv and pv and el and fv == tuple(el) and not fv[0] & 1 and pv[0] == fv[0] | 1 \
                    and fv[0] in check_pu.POINTER_TAGS and rn.f2p.get(fv[1]) == pv[1]:
                print('      declared: A%d := %s, the element as stored (pimm.py %s, MRB on;'
                      ' read_single)' % (i, fmt(fv), fmt(pv)))
                READ_SINGLE.add(fv[1])
                continue
        if f.startswith('sp: firmware R02 ') and r02_0 and not PU.is_stale(r02_0):
            r02 = p.r.get(SU.R_SP)
            psp = after.get('sp')
            if r02 and r02 == (r02_0[0], r02_0[1] + 1) and psp is not None \
                    and rn.f2p.get(r02_0[1]) is not None and rn.f2p[r02_0[1]] + 1 == psp:
                print('      declared: R02 %s, one past the cell paired with pimm.py\'s %x'
                      ' (sp_step)' % (fmt(r02), psp - 1))
                continue
        out.append(f)
    return out


def cmp_wake(p, m, rn, lines, woken, an0, mem0, r0, fw2pg, pg2fw):
    """An instruction that binds a variable goals wait on (U3 third step:
    get_value on the hooked X).  pimm.py's W line names each goal woken;
    its M lines bind the variable and make the record READY at the head
    of its ready queue (G_STATUS, G_LINK).  The firmware (0867 -> 0a5c-
    0a5e, 0a24 -> 0b20-0b23 -> 4d1a-4d1e) binds the variable and pushes
    the waiting record on R14 (cell 15 := the old R14, R14 := {HOOKo,
    record}).  Compared: every pimm.py M line but the woken records' own
    cells against the firmware's memory; each woken record is R14's head
    and its link is the old R14 (pimm.py's G_LINK: its old queue head, or
    the boot record where pimm.py has none, as same_link); nothing else
    written; the A registers unchanged.  Declared: pimm.py's status cell
    (the firmware has none), and the MRB of a non-pointer value: the
    firmware binds the variable, reached by a REFx, to {ATOMx, 0} (0a5c
    mrb_on, 0a5e writes it), pimm.py keeps the MRB on pointers only."""
    fails = []
    ml = m_lines(m, lines)
    own = set()
    for g in woken:
        own |= {g + G_STATUS, g + G_LINK}
    allowed = set()
    for a, pv in sorted(ml.items()):
        if a in own:
            continue
        fa = rn.p2f.get(a, a)             # the firmware's cell (U3d: a renamed variable)
        allowed.add(fa)
        fv = p.mem.get(fa)
        if rn.same(fv, pv, False, [], 'heap'):
            continue
        if DECLARE_ATOM_MRB and fv and pv and fv[0] == pv[0] | 1 and pv[0] not in check_pu.POINTER_TAGS \
                and fv[1] == pv[1]:
            continue
        if DECLARE_BIND_MRB and fv and pv and fv[0] == pv[0] | 1 and pv[0] in check_pu.POINTER_TAGS \
                and rn.same((fv[0] & ~1, fv[1]), pv, False, [], 'heap'):
            # BIND_MRB (U3e eleventh step): a pointer bound through a REFx
            print('      declared: heap %x := %s, pimm.py %s (bound through a REFx: MRB on,'
                  ' bind_mrb)' % (fa, fmt(fv), fmt(pv)))
            continue
        fails.append('heap %x: firmware %s, pimm.py %s' % (a, fmt(fv), fmt(pv)))
    head = r0.get(0x14)
    # each woken record pushed in pimm.py's W order, so the last woken is
    # the head and each record's link is the one woken before it (U3d:
    # the loop ran reversed, right for one waiter only)
    for g in (reversed(woken) if WAKE_LOOP_REVERSED else woken):
        if g not in pg2fw:
            fails.append('pimm.py wakes record %x, which no suspend made' % g)
            continue
        rec = pg2fw[g]
        allowed.add(rec + 15)
        if p.mem.get(rec + 15) != head:
            fails.append('woken record %x cell 15 %s, want the old R14 %s'
                         % (rec, fmt(p.mem.get(rec + 15)), fmt(head)))
        if not same_link(link_of(p.mem.get(rec + 15), fw2pg), ml.get(g + G_LINK, (0, None))[1]):
            fails.append('woken record %x link %r, pimm.py\'s %r'
                         % (rec, link_of(p.mem.get(rec + 15), fw2pg), ml.get(g + G_LINK)))
        if ml.get(g + G_STATUS) != (pimm.INT, pimm_layout_READY):
            fails.append('pimm.py record %x not made READY' % g)
        head = (HOOKO, rec)
    if p.r.get(0x14) != head:
        fails.append('R14 %s, want the woken record %s' % (fmt(p.r.get(0x14)), fmt(head)))
    if DECLARE_MSR_RELEASE:
        fails += declare_msr_release(p, m, rn, mem0, ml, allowed)
    fails += other_writes(p, mem0, allowed)
    fails += an_unchanged(p, an0, 'wake')
    return fails


DECLARE_MSR_RELEASE = True    # injection 'msr_release_undeclared'


def declare_msr_release(p, m, rn, mem0, ml, allowed):
    """The rassy-decoding step (twovar's get_nil): waking a goal that
    waited on several variables releases its multiple-suspension records
    (the ring cmp_suspend compares) and resets each other variable of the
    ring.  The firmware (0a05-0ab1, then 0ae2-0af8 per variable) pushes
    every ring record back on the size-4 free list f4p ((10 : 4), cell 0
    := {VECT0x, next}, the free-cell link) and writes {UNDF, 0} into each
    ring variable left (or {EUNDFo, 0} through 0ace for one whose tag is
    in 20-3f: CNDF f at 0ae2, RULES['cndf_ef_upper']).  pimm.py keeps no
    records and its variables stay unbound under their hook lists.
    Declared (OURS, a projection): each released record is on f4p's new
    chain, which ends in the old head; each reset variable is unbound in
    pimm.py (UNDF or a hook).  Returns the failures; widens allowed."""
    fails = []
    f4p = PU.param_base() + MSR_FREE_N
    rings = set()
    for v, w in mem0.items():
        if w and w[0] == MHOOK:
            r, ring = w[1], []
            while r not in ring and len(ring) < 16:
                ring.append(r)
                nx = mem0.get(r + 3)
                if not nx or nx[0] != MHOOK:
                    break
                r = nx[1]
            rings.add(tuple(sorted(ring)))
    for ring in rings:
        if not all(p.mem.get(r) != mem0.get(r) for r in ring):
            continue                      # not released by this instruction
        chain, a = [], p.mem.get(f4p)
        while a and a != mem0.get(f4p) and a[0] == VECT0X and len(chain) < len(ring) + 1:
            chain.append(a[1])
            a = p.mem.get(a[1])
        if sorted(chain) != list(ring) or a != mem0.get(f4p):
            fails.append('released records %s: f4p [%x] chain %s, end %s, old head %s'
                         % (' '.join('%x' % r for r in ring), f4p,
                            ' '.join('%x' % r for r in chain), fmt(a), fmt(mem0.get(f4p))))
            continue
        allowed.add(f4p)
        allowed.update(ring)
        for r in ring:
            d = mem0.get(r)
            if not d or d[0] != MSR_VAR_TAG or d[1] in allowed:
                continue
            fv, pv = p.mem.get(d[1]), ml.get(rn.f2p.get(d[1], d[1]),
                                             m.mem.get(rn.f2p.get(d[1], d[1])))
            if fv == (pimm.UNDF, 0) and pv and (pv[0] == pimm.UNDF or pv[0] & ~1 == pimm.HOOK):
                allowed.add(d[1])
                print('      declared: variable %x := %s, its waiter woken (pimm.py %s)'
                      % (d[1], fmt(fv), fmt(pv)))
        print('      declared: suspend records %s back on f4p [%x] (pimm.py keeps none)'
              % (' '.join('%x' % r for r in ring), f4p))
    return fails


def _wait_atom_plus1():
    """Injection 'wait_atom_plus1' (U3d): wait_atom's MDR2 the atom + 1."""
    s = SU.setup

    def setup(pu, name):
        start = s(pu, name)
        if SU.base(name) == 'wait_atom':
            w = pu.wr[SU.mekbn.MDR2]
            pu.wr[SU.mekbn.MDR2] = (w[0], w[1] + 1)
        return start
    SU.setup = setup


def _area_shift_24():
    """Injection 'area_shift_24': U3's (A : N) = A << 24 | N in place of
    area_address's A << 28."""
    g = globals()
    for a, v in list(PARAMS.items()):
        if v >> 28 == 0xa:
            PARAMS[a] = (0xa << 24 | v & 0xffffff)
    g.update(GSEB=PARAMS[0xb6], SSPB=PARAMS[0xb4], PARAM_B4=(pimm.INT, PARAMS[0xb4]))


def _answer_poke(p):
    """Injection 'answer_poke' (U3d): one firmware-written cell of the
    answer changed after the run, the car of A's list (2 for 1)."""
    a = ANSWER_CELL[0]
    p.mem[a] = (pimm.INT, 2)


ANSWER_CELL = [None]          # set by run(): the firmware cell of A's first element


def _prio_loop(mode):
    # U3d fourth step: a probe, not a rule.  CNDF 1 read one way, and the
    # multiply loop's shift_left words (1d9d, 1da0, 1da2: shift_left by
    # EM3 / the old MDR2, as the GSET words) and JMPF 8 with CNDF 6 (lc_one,
    # as JMPF8_GOTO_CNDF's 2 / 3) admitted: both readings stop at 1da3, a
    # JMPF 1 multiway whose low bits' source is not known (1da1 masks the
    # multiplier with YR = 15 first).  ref/pu/readme/u3d.md "U3d, fourth step".
    PU.RULES.update(cnd1_carry=mode)
    PU.GSET_SHIFT_WORDS.update((0x1d9d, 0x1da0, 0x1da2))
    PU.JMPF8_GOTO_CNDF.add(0x6)


def _reseed():
    globals().update(RESEED=7)           # after the second enqueue_goal


def _enq_label(how):
    s = SU.setup

    def setup(pu, name):
        start = s(pu, name)
        if SU.base(name) == 'enqueue_goal':
            lab = pu.wr[SU.mekbn.MDR1]
            if how == 'mdr2':
                pu.wr[SU.mekbn.MDR2], pu.wr[SU.mekbn.MDR1] = lab, PU.STALE
            else:
                pu.wr[SU.mekbn.MDR1] = (lab[0], lab[1] + 1)
        return start
    SU.setup = setup


def _ccf_bits():
    PU.RULES.update(ccf_rassy=False)


def _poke_record():
    # the harness writes the record's cell 2 before the first enqueue_goal
    globals().update(POKE=(2, 2, (pimm.INT, 0xbad)))


POKE = None                   # injection 'rec_poke': (before step k, cell, value)


def _post_boot(n, v):
    POST_BOOT[n] = v


def _r13_harness():
    POST_BOOT[0x13] = None                # placeholder: the same value, rewritten (run)


# Injections a later rule made moot (tools/inject_rediff.sh prints them
# SUPERSEDED, not LOST): {name: what now covers their words}.
SUPERSEDED = {
    # F1 close (2026-12-05): pimm.py's put_reused_structure of a list is
    # MRB off as the firmware's (the held 31d0), so U3d's copy at 41 holds
    # no declared 'mrb' list that pimm.py marks and the carry is not met
    # there (inject_rediff vs fd0fdeae: not caught).  The carry itself is
    # still caught by u3e_ipl's 'carried_mrb_off' (FAIL 7); a pimm.py
    # reused list MRB on again by 'reused_list_mrb_on' (FAIL 484)
    'fresh_mrb_carried_off': 'u3e_ipl.py carried_mrb_off, reused_list_mrb_on',
    # U3e eleventh step: under setup.MRP_SOME_ON the stream's S is bound
    # {LISTx, ..} (BIND_MRB), so the resumed consumer's A0 := {LISTx, ..} is
    # the stored word itself, which DEREF_REG_STORED also accepts; the
    # marked form (a REFx path to an MRB-off word) is met alone by no
    # pinned run now (kept, NOT discriminated)
    'deref_reg_marked_off': 'deref_reg_stored_off (u3e_ipl; the stored form covers the stream'
                            ' consumer under MRP_SOME_ON / BIND_MRB)',
    'wide_em1_raise': 'sc2_imm_6bit (pu.RULES sc2_imm, the rassy-decoding step)',
    'wide_em1_16': 'sc2_imm_6bit',
    'wide_mcf_off': 'sc2_imm_6bit',
    'wide_cndf7_off': 'sc2_imm_6bit',
    'sc2_a_opd': 'sc2_imm_6bit',
    'wrbf_low_w': 's1_imm_wrbf_off (pu.RULES s1_imm_wrbf)',
    'cndf_f_false': 'the adopted reading (cndf_ef_upper em1) gives the same run;'
                    ' cndf_ef_off, cndf_ef_rassy_literal',
}

INJECT = {
    # U3d second step (2026-11-28)
    'jmpf8_fall': lambda: PU.RULES.update(jmpf8_flag=True),
    'alt_first_skip': lambda: globals().update(ALT_FIRST_SKIP=1),
    'wide_em1_raise': lambda: PU.RULES.update(sc2_wide_em1=None),
    'wrbf_low_w': lambda: PU.RULES.update(wrbf_low_r=False),
    'jmpf8_cndf3_off': lambda: PU.JMPF8_GOTO_CNDF.discard(3),
    'prio_form_off': lambda: SU.FORMS.pop('calculate_priority_from_minimum'),
    'wide_em1_16': lambda: PU.RULES.update(sc2_wide_em1=16),
    'susp_push_undeclared': lambda: globals().update(DECLARE_SUSP_PUSH=False),
    'jmpf3_s_tdar_off': lambda: PU.RULES.update(jmpf3_s_tdar=False),
    'tdar_odpf4_off': lambda: setattr(SU, 'S_TDAR_ODPF4', False),
    'jmpf_d_off': lambda: PU.RULES.update(jmpf_d_call_ifnot=False),
    'refill_undeclared': lambda: globals().update(DECLARE_REFILL=False),
    'wide_cndf7_off': lambda: PU.RULES.update(sc2_wide_cndf7=False),
    'csbrk_set': lambda: SUSP_FLAGS.update(csbrk=True),
    'gset_219c_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x219c),
    'gset_4c28_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x4c28),
    'setv_addr_op': lambda: SU.FORMS.update(set_value=('y', 'arg_op')),
    'rec_poke': _poke_record,
    'rfar_off': lambda: PU.RULES.update(dstf_c_rfar=False),
    'reseed_r14': _reseed,
    'ccf_bits': lambda: AFTER_BOOT.append(_ccf_bits),
    'jmpf8_goto_off': lambda: AFTER_BOOT.append(lambda: PU.RULES.update(jmpf8_goto_if=False)),
    # the same two rule changes made before the boot (where the refill
    # and the pop already use them)
    'ccf_bits_boot': _ccf_bits,
    'jmpf8_goto_off_boot': lambda: PU.RULES.update(jmpf8_goto_if=False),
    'wsel_d_off': lambda: PU.RULES.update(wsel_d_em1=False),
    'execute_mdr1_stale': lambda: setattr(SU, 'EXECUTE_MDR1_EMO1', False),
    'enq_head_mar1': lambda: SU.ENQ_HEAD.update({2: 'MAR1'}),
    'enq_label_mdr2': lambda: _enq_label('mdr2'),
    'enq_label_plus1': lambda: _enq_label('plus1'),
    'pg_swap': lambda: globals().update(PG_SWAP=True),
    'free_undeclared': lambda: globals().update(DECLARE_FREE=False),
    'slit_pending': lambda: U2.EXECUTE_FLAGS.update(slit_check=True),
    # re-homed (U3 second session): post-boot harness rewrites of R14,
    # R16, R15 (were INITIAL edits)
    'empty_int0': lambda: _post_boot(0x14, (pimm.INT, 0)),
    'r16_zero': lambda: _post_boot(0x16, (pimm.INT, 0)),
    'crr_two': lambda: _post_boot(0x15, (pimm.INT, 2)),
    # the boot's rules and checks (U3 second session)
    'c_on_true': lambda: PU.CJUMP_TAKEN_ON.update({0xc: True}),
    'pmpf_cond_off': lambda: PU.FLAG_CONDS.pop(0x1a),
    'mcf_pmpf_off': lambda: PU.RULES.update(mcf_sub_flags=False),
    'wide_mcf_off': lambda: PU.RULES.update(sc2_wide_mcf=False),
    'with_one_plain': lambda: PU.RULES.update(alu_with_one='plain'),
    'r13_harness': _r13_harness,
    'r16_plus1': lambda: _post_boot(0x16, 'plus1'),
    'ccf_wait_raise': lambda: PU.CCF_RASSY.pop(0x04),
    # MC-OPEN-1 (2026-12-30): the ECR probe's fill left out
    'ecr_fill_off': lambda: ECR_FILL.clear(),
    'ecr_short_off': lambda: ECR_SHORT_PROGS.clear(),
    'slice_fw_off': lambda: SLICE_FW.__setitem__(0, False),
    'runout_fill_off': lambda: RUNOUT_FILL.clear(),
    'runout_pimf_off': lambda: RUNOUT_PIMF.__setitem__(0, False),
    'pimf_runout_off': lambda: _pimf_inject('runout_off'),
    'pimf_runout_r0e_off': lambda: _pimf_inject('runout_r0e_off'),
    # U3 third step: the suspend / wake rules and declarations
    'cnd_noalu_poison': lambda: PU.RULES.update(cnd_noalu_poison=True),
    'cnd_noalu_raise': lambda: PU.RULES.update(cnd_noalu_poison=False),
    'f_jump_raise': lambda: PU.MCF_SUB.pop((0x02, 4)),
    'susp_flags_rassy': lambda: PU.RULES.update(susp_flags='rassy'),
    'jmpf8_cndf_off': lambda: PU.RULES.update(jmpf8_goto_cndf=False),
    'alf_high_reversed': lambda: setattr(PU, 'ALF_HIGH_REVERSED', True),
    'alf_high_signed': lambda: setattr(PU, 'ALF_HIGH_SIGNED', True),
    'src_c_rfar_off': lambda: PU.RULES.update(src_c_rfar=False),
    'em1_28_false': lambda: PU.RULES.update(em1_28_s1_mrb='false'),
    'em1_28_read_off': lambda: PU.RULES.update(em1_28_s1_read=False),
    'chain_row_off': lambda: setattr(SU, 'S_CHAIN_ROW', False),
    'chain_row_srp': lambda: setattr(SU, 'CHAIN_SRP_TRUE', True),
    'chain_mar1_bare': lambda: setattr(SU, 'S_CHAIN_MAR1_PTR', False),
    'interrupt_pending': lambda: SUSP_FLAGS.update(interrupt=True),
    'sc2_a_opd': lambda: PU.RULES.update(sc2_a_imm=False),
    'sspb_zero': lambda: globals().update(PARAM_B4=(pimm.INT, 0)),
    'long_em1_busy': lambda: PU.RULES.update(long_em1_free=False),
    'adf2_none': lambda: PU.RULES.update(adf2='none'),
    'adf2_pair': lambda: PU.RULES.update(adf2='pair'),
    'sc2_e_off': lambda: PU.RULES.update(sc2_e_em2=False),
    'reverse_sub_plain': lambda: PU.RULES.update(alu_gset='reverse_sub_plain'),
    'shr_by_b': lambda: PU.RULES.update(alu_gset='shr_by_b'),
    'gset_ops_off': lambda: PU.RULES.update(alu_gset=False),
    'r16_queue_only': lambda: globals().update(R16_COUNTS_SUSPENDED=False),
    'guard_alt_undeclared': lambda: globals().update(DECLARE_GUARD_ALT=False),
    'double_hook_undeclared': lambda: globals().update(DECLARE_DOUBLE_HOOK=False),
    'atom_mrb_undeclared': lambda: globals().update(DECLARE_ATOM_MRB=False),
    'bind_mrb_undeclared': lambda: globals().update(DECLARE_BIND_MRB=False),
    'match_mrb_on_off': lambda: setattr(SU, 'S_MATCH_MRB_ON', False),
    'deref_reg_undeclared': lambda: globals().update(DECLARE_DEREF_REG=False),
    # U3d first step: the stream program's rules and declarations
    'rvwd_form_arg': lambda: SU.FORMS.update(read_variable_without_deref=(None, 'arg_x')),
    'wait_atom_own': lambda: SU.S_CONST.pop('wait_atom'),
    'get_nil_form_y': lambda: SU.FORMS.update(get_nil=('s_tag', 'y')),
    'chain_odpf4_off': lambda: setattr(SU, 'S_CHAIN_ODPF4', False),
    'wsel_d_w_off': lambda: PU.RULES.update(wsel_d_w_em1=False),
    'chain_match_off': lambda: setattr(SU, 'S_CHAIN_MATCH', False),
    'tdar_odpf3_off': lambda: setattr(SU, 'S_TDAR_ODPF3', False),
    'w1c_unset': lambda: globals().update(W1C_STALE=False),
    'guard_alt_retry_off': lambda: globals().update(RETRY_SAME_ALT=False),
    'chain_link_nil': lambda: globals().update(SUSP_CHAIN_LINK=False),
    'waiters_raw': lambda: globals().update(SUSP_WAITERS_ONCE=False),
    'wake_loop_reversed': lambda: globals().update(WAKE_LOOP_REVERSED=True),
    'read_indirect_undeclared': lambda: globals().update(DECLARE_READ_INDIRECT=False),
    'fresh_mrb_undeclared': lambda: globals().update(DECLARE_FRESH_MRB=False),
    'deref_reg_marked_off': lambda: globals().update(DEREF_REG_MARKED=False),
    'answer_poke': lambda: globals().update(ANSWER_POKE=_answer_poke),
    'wait_atom_plus1': lambda: _wait_atom_plus1(),
    'fresh_mrb_carried_off': lambda: globals().update(CARRY_FRESH_MRB=False),
    'setvar_form_op': lambda: SU.FORMS.update(set_marked_variable=(None, 'arg_op')),
    # U3d third step
    'step_over_load': lambda: PU.RULES.update(ccf_load_over_step='step'),
    'gset_2093_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x2093),
    'params_off': lambda: globals().update(LOAD_PARAMS=False),
    'refills_off': lambda: globals().update(SIZED_REFILLS=False),
    'msr_undeclared': lambda: globals().update(MSR_COMPARE=False),
    'cnd1_carry': lambda: PU.RULES.update(cnd1_carry='carry'),
    'cnd1_borrow': lambda: PU.RULES.update(cnd1_carry='borrow'),
    'area_shift_24': lambda: _area_shift_24(),
    'msr_poke': lambda: globals().update(MSR_POKE=True),
    # U3d fourth step
    'collect_value_form_off': lambda: SU.FORMS.pop('collect_value'),
    'col_one_unbound_off': lambda: setattr(SU, 'S_COL_ONE_UNBOUND', False),
    'cndd_exact': lambda: PU.CNDD_MASK.__setitem__(0, 63),
    'cndd_off': lambda: PU.RULES.update(cndd_tag5=False),
    'cndf_f_true': lambda: PU.COND_RULES.update({0xf: lambda pu, upc, x, a: True}),
    'cndf_f_false': lambda: PU.COND_RULES.update({0xf: lambda pu, upc, x, a: False}),
    # the rassy-decoding step (ref/pu/readme/rassy.md "The rassy-decoding step")
    'sc2_imm_6bit': lambda: PU.RULES.update(sc2_imm=None),
    's1_imm_wrbf_off': lambda: PU.RULES.update(s1_imm_wrbf=False),
    'cndf_ef_rassy_literal': lambda: PU.RULES.update(cndf_ef_upper='rassy'),
    'cndf_ef_off': lambda: PU.RULES.update(cndf_ef_upper=None),
    'alu_rotate_off': lambda: PU.RULES.update(alu_rotate=False),
    'msr_release_undeclared': lambda: globals().update(DECLARE_MSR_RELEASE=False),
    'col_free_undeclared': lambda: globals().update(DECLARE_COL_FREE=False),
    'prio_loop_carry': lambda: _prio_loop('carry'),
    'prio_loop_borrow': lambda: _prio_loop('borrow'),
}
# U3e twentieth step (2026-12-05): the U3d probes that read CNDF 1 as
# 'carry' everywhere are the adopted reading at 1d94 now (pu.CND1_WORDS),
# so the prio run under them is the pinned run; the rule is covered by
# u3e_ipl's 'mul_cnd1_off' (STOP 1131 at 1d94) and 'mul_cnd1_borrow'
# (caught by the word count).  The borrow probes stay: prio under them
# takes the swap and moves.
SUPERSEDED = {
    'cnd1_carry': 'pu.CND1_WORDS 1d94 (u3e_ipl mul_cnd1_off, mul_cnd1_borrow)',
    'prio_loop_carry': 'pu.CND1_WORDS 1d94 and pu.MUL_SHIFT_WORDS (u3e_ipl mul_cnd1_off, mul_shl_off)',
}


def residual_moved(out):
    return (out['residual'] != RESIDUAL_PINNED or out['boot_residual'] != BOOT_RESIDUAL_PINNED
            or out['boot_words'] != BOOT_PINNED or out['prog_residual'] != PROG_RESIDUAL_PINNED)


def main(argv):
    inj = '--inject' in argv
    if inj:
        nm = argv[argv.index('--inject') + 1]
        INJECT[nm]()
        print('injected: %s' % nm)
    out, n = run('-v' in argv)
    got = dict(steps=n, matched=out['matched'], stop=out['stop'][0] if out['stop'] else None)
    moved = (got != PINNED or out['picks'] != PICKS_PINNED or out['boot_pick'] != 1
             or out['dispatched'] != 2 or residual_moved(out))
    if moved:
        print('%s the furthest point moved: %s, %d picks (%d compared, %d boot goal), boot %s,'
              ' residual %s, boot residual %s; pinned %s, %d picks, boot %s, residual %s,'
              ' boot residual %s' % ('MOVED' if inj else 'FAIL', got, out['picks'],
                                     out['dispatched'], out['boot_pick'], out['boot_words'],
                                     out['residual'], out['boot_residual'], PINNED, PICKS_PINNED,
                                     BOOT_PINNED, RESIDUAL_PINNED, BOOT_RESIDUAL_PINNED))
    a16 = append16_got(out)
    if a16 != APPEND16_PINNED:
        moved = True
        print('%s append\'s 16 of 16 moved: %s; pinned %s'
              % ('MOVED' if inj else 'FAIL', a16, APPEND16_PINNED))
    else:
        print('append\'s 16th instruction: %d of %d (the first goal, %s .. %s, pick %d reads'
              ' only firmware-written state)' % (a16['matched'], a16['instructions'],
                                                  a16['first'], a16['last'], a16['pick']))
    bad = bool(moved or out['fail'] or out['stop'] or out['boot_stop'])
    print('--- the program suspend (U3 third step)')
    out2, n2 = run('-v' in argv, prog='suspend')
    smoved = susp_moved(out2, n2)
    if smoved:
        print('%s the suspend run moved: %s, suspend / wake residual %s, program residual %s,'
              ' pick residual %s; pinned %s, %s, %s, %s'
              % ('MOVED' if inj else 'FAIL', susp_got(out2, n2), out2['susp_residual'],
                 out2['prog_residual'], out2['residual'], SUSP_PINNED, SUSP_RESIDUAL_PINNED,
                 SUSP_PROG_RESIDUAL_PINNED, SUSP_PICK_RESIDUAL_PINNED))
    bad2 = bool(smoved or out2['fail'] or out2['stop'] or out2['boot_stop'])
    print('--- the program stream (U3d, a compiled program: work::pc go([1], A, B))')
    out3, n3 = run('-v' in argv, prog='stream')
    tmoved = susp_moved(out3, n3, 'stream')
    if tmoved:
        print('%s the stream run moved: %s, suspend / wake residual %s, program residual %s,'
              ' pick residual %s, answer %s; pinned %s, %s, %s, %s'
              % ('MOVED' if inj else 'FAIL', susp_got(out3, n3), out3['susp_residual'],
                 out3['prog_residual'], out3['residual'], out3.get('answer'), STREAM_PINNED,
                 STREAM_RESIDUAL_PINNED, STREAM_PROG_RESIDUAL_PINNED, STREAM_PICK_RESIDUAL_PINNED))
    bad3 = bool(tmoved or out3['fail'] or out3['stop'] or out3['boot_stop'])
    bad4 = {}
    for prog, what in (('slice', 'execute under the held quota'),
                       ('crr_proceed', 'proceed under the held quota'),
                       ('slice_short', 'execute\'s slow path, crr run out'),
                       ('crr_proceed_short', 'proceed with crr run out'),
                       ('twovar', 'a suspend on two variables'),
                       ('prio', 'a goal of another priority')):
        print('--- the program %s (U3d second step: %s; a pinned stop)' % (prog, what))
        if prog.endswith('_short'):
            # the rassy-decoding step: under the held quota (crr 1000000,
            # 20a6's wtcsu) neither runs out; with crr := 17 after the
            # boot (CRR_SHORT, OURS), the old value, they do
            CRR_SHORT[0] = RCNT_SHORT
            o4, n4 = run('-v' in argv, prog=prog[:-len('_short')])
            CRR_SHORT[0] = None
        else:
            o4, n4 = run('-v' in argv, prog=prog)
        bad4[prog] = stop_moved(o4, n4, prog)
        if bad4[prog]:
            print('%s the %s run moved: %s, fail %s; pinned %s'
                  % ('MOVED' if inj else 'FAIL', prog, stop_got(o4, n4), o4['fail'],
                     STOP_PINS[prog]()))
    if inj:
        print('injection %s: append2 %s, suspend %s, stream %s, slice %s, crr_proceed %s,'
              ' slice_short %s, crr_proceed_short %s, twovar %s, prio %s'
              % (nm, 'MOVED' if bad else 'unchanged', 'MOVED' if bad2 else 'unchanged',
                 'MOVED' if bad3 else 'unchanged',
                 'MOVED' if bad4['slice'] else 'unchanged',
                 'MOVED' if bad4['crr_proceed'] else 'unchanged',
                 'MOVED' if bad4['slice_short'] else 'unchanged',
                 'MOVED' if bad4['crr_proceed_short'] else 'unchanged',
                 'MOVED' if bad4['twovar'] else 'unchanged',
                 'MOVED' if bad4['prio'] else 'unchanged'))
        return 1 if bad or bad2 or bad3 or any(bad4.values()) else 0
    if bad or bad2 or bad3 or any(bad4.values()):
        return 1
    # PMPF's other value (entry 2003's set_PMPF, 2022): the boot's crr arm
    # reads the reduction limit at R05 + b0, a parameter cell no harness
    # gives: pinned at that stop.
    print('--- crr_proceed with the cold start\'s ECR set-up 2038 (cell 10\'s writer)')
    globals().update(COLD_ECR=True)
    oe, _ = run(False, prog='crr_proceed')
    globals().update(COLD_ECR=False)
    print('boot stop: %s' % oe['boot_stop'])
    want_ecr = ECR_PINNED if ECR_ON[0] else ECR_PINNED_OLD
    if oe['boot_stop'] != want_ecr:
        print('FAIL the ECR probe moved: %r, pinned %r' % (oe['boot_stop'], want_ecr))
        return 1
    print('--- the same run entered at 2003 (2022 set_PMPF), rcnt RCNT_SHORT (OURS)')
    RCNT[0] = RCNT_SHORT
    out1, n1 = run(False, entry=PMPF_SET_ENTRY)
    RCNT[0] = None
    got1 = dict(boot_crr=BOOT_CRR[0], steps=n1, matched=out1['matched'], picks=out1['picks'],
                stop=out1['stop'], arm=(out1['boot_words'] or {}).get('209f-20a8'))
    if got1 != PINNED_PMPF_SET or out1['boot_stop'] or out1['fail']:
        print('FAIL the PMPF-set run moved: %s (boot stop %r), pinned %s'
              % (got1, out1['boot_stop'], PINNED_PMPF_SET))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
