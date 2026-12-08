#!/usr/bin/env python3
"""U3e (docs/pu_microcode_plan.md, "PIMOS boot"): the IPL's own KL1-B
instruction stream on the held KL1 microcode, instruction by instruction
against pimm.py (the oracle), as far as it goes.

    python3 ref/pu/u3e_ipl.py [-v]          the run, pinned (IPL_PINNED)
    python3 ref/pu/u3e_ipl.py --inject NAME

The plan's U3 is "the IPL image (pimm_ipl.kbn, the same cells pimm.py
runs) executes on the simulator up to the point pimm.py's long runs
reach (longrun_ipl.py)".  This run starts where that long run starts:
ipl_loader:load/4 on the held pimos.ipl file list (longrun_ipl.names(),
20 files), its goal made as lockstep_link.one makes it (the list as
strings of 16-bit JIS, four fresh variables; OURS, the bench's stand-in
for ipl:boot0, which reads the list from the FEP).  pimm.py runs it on a
fresh Machine until it waits for the first open request (1,173
instructions, 8 goals waiting: the file service is the FEP's, not run).
Both the IPL image and the list are read from the held archives at run
time; nothing of them is committed.

ref/pu then runs the same stream through u3_goals.run (the held boot,
then each instruction's held routine from its decode entry, compared
with pimm.py's registers and heap writes), and stops at the first
instruction no held source or decided rule carries.  The go_pimos1 boot
(after the link, longrun_ipl.go) needs the 1.1 GB link checkpoint and is
not run here.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402
import driver  # noqa: E402
import longrun_ipl as lr  # noqa: E402
import lockstep_cons as cons  # noqa: E402
import u3_goals as U3  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import check_pu  # noqa: E402

PIMM_INSTRUCTIONS = 1157      # pimm.py's run to the first open request (observed; 1173 before the merger replacement)
PIMM_WAITING = 6
# The pinned run (2026-11-30): 32 of the 1173 instructions matched, 106
# held microinstructions, the stop in the 33rd, enqueue_goal_external
# ipl_link_table:link/1, at 4c52: the first ALF 2 special operation met
# (pu.RULES['alf2_as_alf3']), in the walk of the module's entry table.
#
# Second step (2026-11-30): ALF 2 decoded (pu.RULES['alf2']
# 'byte_operation', rassy alf/7 -> byte_operation/3).  4c52 is lc :=
# the slot's high half (count), 4c53 / 4c59 s16 of the low half (the
# offset, then the entry's code offset 5): the walk finds the entry and
# the firmware's code address e00025ba is pimm.py's.  Instruction 32
# now runs to its end (51 held words, 130 in all) and FAILs against
# pimm.py: pinned below (IPL_FAIL).  The firmware writes the
# descriptor's cached code ({DREF, ..} at 4c3a, e0002753) and the
# dereferenced module (4c33, e0002754), and its goal record is taken
# from R10's list (e000c830 ..; 4c0f-4c2e) where pimm.py allocates
# e000821a-e000821e on the heap: neither is declared yet.
#
# Third step (2026-11-30): instruction 32 compared as enqueue_goal is
# (u3_goals.cmp_enqueue_external): the record is R10's (pimm.py's heap
# record mapped to it, the U3 declaration), cells 13 / 14 R12 / R13, and
# the descriptor's cache field ({DREF, code}, 4c3a; TM-662 p. 2) and
# module field (the dereferenced {MOD, ..}, 4c33; held words only)
# declared, each checked against pimm.py's lookup.  It matches, so does
# 33 (set_value); the run stops in 34, execute_external, which has no
# set-up form yet (setup.FORMS).  R15 (crr) is STALE after 32: 4c0e's
# R15 := MDR2 - 1 reads the S stage's MDR2, not decided (nothing reads
# R15 before the stop).
#
# Fourth step (2026-11-30; ref/pu/readme/u3e.md "U3e, fourth step"):
# execute_external's set-up form (the label in MAR1, as 32's) and its
# compare (u3_goals.cmp_execute_external: the descriptor's two writes
# declared as 32's, the next pc); R15 (crr) after 32 decided as crr - 1
# (setup.LABEL_ODSF_MDR2_EMO1, INFERENCE: 34's 4cdd-4ce1 read and test
# it); switch_on_non_list / switch_on_non_atom / wait on {STRGx, ..} held
# directly (setup.S_DIRECT_MRB_ROW, row 5, INFERENCE); set-up forms for
# switch_on_non_atom, wait, string, wait_integer (OURS); shift_left at
# string's 3ae3 / 3ae7 (pimm.py's values).  44 matched, 222 held words;
# instruction 44, wait_integer 3, 16 on A3 = {INT, 8}, FAILs, pinned
# (IPL_FAIL): both fail the guard, but the firmware's fail exit 3986-
# 3987 makes R04 := R11 + 1 ({REFo, e00044b3}, rassy's ALU constant EM2
# 1), the cell after the alternative's try_me_else, where pimm.py goes
# to the alternative itself (e00044b2, that try_me_else).  Not decided:
# the noting exit (3a33) makes R04 := R11 exactly.
#
# Fifth step (2026-11-30; ref/pu/readme/u3e.md "U3e, fifth step"): the
# FAIL in 44 is a representation, not a difference.  An R04 written by
# the END word itself holds the next instruction's address + 1 (its
# A-stage R04): u2_append.END_WORD_R04 (INFERENCE, HELD static support:
# the two-cell instructions' end words add 2 to pc + 1, set_constant 3181,
# put_constant 31cc, get_constant, wait_constant, the floating-point
# routines; run here as end_word_case below), so 3987's R04 := R11 + 1
# is the alternative itself, e00044b2.  The run goes on: 45-49 (the
# alternative clause: try_me_else, string, wait_integer 3, 8 passing,
# get_value, proceed, pick 1), 50-55 (display_console_0/1's first clause;
# 51's switch_on_non_list on {REFo, cell}, the cell {STRGx, ..}, leaves
# the STRGx in A0 as stored: u3_goals.DEREF_REG_STORED, OURS) and stops
# in 56, display_console, which has no set-up form (nano-code ODPF 0,
# DFF 0, ACF 5: nothing names its operand; probes with MDR1 := A[x] or
# nothing stop inside the routine, at 0ecf and 0f1f).
#
# Sixth step (2026-12-01; ref/pu/readme/u3e.md "U3e, sixth step"):
# display_console's set-up (MDR1 := A[x], MAR1 := its value: setup 'x_val',
# INFERENCE, TM-862's A / S stages PRINTED for the mechanism), 0ed5's
# shift_left, and the console request: rassy's load_jr and special
# registers (HELD-SOURCE names) fill the WCS words 7ff8-7ffa that the CSP's
# register_halt reads (pimmcsp, HELD-SOURCE), compared with pimm.py's
# console line (u3_goals.cmp_console).  Then set-up forms for
# switch_on_non_integer, less_than / not_less_than (two operands, the S
# stage's COND := the tag test), b_shift_left (2983's shift_left; 2981's
# CNDF 1 decided as the carry there, word-scoped).  Stop in 164,
# put_marked_value (ACF 4, DFF 0, ODPF 0, TDPF 2, immediate REFo: the
# held entry 3278 pops R19 and reads [MAR1]; probes MDR1 := A[y] FAIL 164,
# with MAR1 := its value STOP 164 at 3279, the S-stage tag form STOP on
# the row).
#
# Seventh step (2026-12-01; ref/pu/readme/u3e.md "U3e, seventh step"):
# put_marked_value's ODPF 0 start (setup.ODPF0_OTHER_ROW, INFERENCE): the
# entry 3278 is the REFo chain walk (it pushes [MAR1]'s cell on R19), the
# other tags start at 327c with MDR1 := A[y] and TDAR from column 5.  A1
# is {INTo, 400} (163's wait left it so): 327c, 3282, 3283, A2 = A1 =
# {INTo, 400}, pimm.py's REFx to a cell holding it (u3_goals
# declare_marked_carried, OURS).  165, new_vector (no set-up: 0d87 reads
# A[x] itself, OURS) stops at 1e7e: the size is compared with the
# parameter cell (10 : 42) (1e7c: a0000000 + EM2 2a), which no held source
# names (csp_system_address_table's 61 '(10 : N)' terms skip 37-44;
# PIMM.PARAM has none) and nothing writes: a genuinely undecided value.
#
# Eighth step (2026-12-01; ref/pu/readme/u3e.md "U3e, eighth step"):
# (10 : 42), new_vector's size limit (VECTOR_LIMIT below: meaning
# INFERENCE, value OURS), 1e7e's CNDF 1 the carry (pu.CND1_WORDS), the W1f
# tests 1ee8 / 1ef7 (shift_left), 1ef5's JMPF 8 on CNDF b, and the CNDF of
# the JMPF 1 words 1ef6 / 1ef8 a condition (pu.J1_CNDF_WORDS, INFERENCE from
# rassy's special_jump/8): instruction 165 runs to its end, 1,082 held words
# (the header's three cells off f3p, (10 : 3); the page loop 1eef-1ef8 over
# lc = size >> 10, two passes; the body filled with {INTo, 0} by 1f0e-1f1x),
# and FAILs against pimm.py: 2,056 heap differences, all
# of them the layout.  pimm.py's vector is contiguous at hp (e0008233:
# {VDESC, body}, 400, 400, then 1024 cells of {INT, 0}); the firmware's
# header is a size-3 record ({INTo, 10} from R0e, 400, 400) apart from a body
# at R1f, and a second page mark {02, 400} is written at body + 400, past
# the body.  No declaration maps one onto the other (pimm.py's layout is its
# own, the firmware's header word 0 named by no source): pinned (IPL_FAIL).
#
# Ninth step (2026-12-01; ref/pu/readme/u3e.md "U3e, ninth step"): the
# eighth step's header word {INTo, 10} was pu.py's misreading: 1e85's
# SC2F e with WRBF clear and EM2 19 is rassy's 'wr19' (sc2f/8 arm e, a
# 32-way switch on EM2), W19 = {VDESC, body} (1e83), not R0e (the boot's
# 202e constant 10): pu.RULES['sc2_e_w_em2'] (names HELD-SOURCE; WRBF
# picks the half, INFERENCE from the census, 40 of 40).  The header is
# then {VDESC, body}, n, n, as library/kbn/kbnheap.kl1 116-124 writes a
# vector (HELD-SOURCE), pimm.py's vnew too; only the body's place
# differs, and both sides read it through the header.  Declared
# (u3_goals 'vector_layout', OURS projection): the header and body cells
# pair with pimm.py's cell by cell before the compare; the (10 : 3) pop
# (sized_pop on y) and the one cell past the body at R1f (nv_top, OURS)
# declared apart.  165 matches; 166 put_variable matches once the cell
# 163's wait freed is unpaired (UNPAIR_FREED, OURS) and the new cells pair
# first (REG_PAIR_FIRST, OURS: the compare's order).  167 merge (no
# set-up, OURS; 3e5f's SC2F 5 = rassy '@ r1' = A[x], pu.RULES
# ['sc2_opd_4_7'], INFERENCE) runs to its end (34 words) and FAILs on the
# merger: the firmware's MHOOK cell {MGHOK, record} in A3 and a 5-cell
# record off (10 : 5) (output, {goal, 1}, {FPREC, R13}, {MOD, code},
# {INTo, 3f}: VPIM str_merger_record's fields, ANALOGY), pimm.py's own
# merge_in goal hooked on a 3-cell record (OURS, by its own comment).  No
# declaration maps one merger onto the other: pinned (IPL_FAIL).
#
# Tenth step (2026-12-01; ref/pu/readme/u3e.md "U3e, tenth step"): the
# merger's record decoded from sources: {output, count} first as TR-466
# Fig. 2 (printed p. 4, Multi-PSI/V2) and PDSS's merger_record (cell.h
# 138-146, blt_system.c 242-259 blt_b_merge: output, count = 1, priority,
# parent, pcode; number_of_children++), not VPIM's count-first order; the
# input tag MGHOK 28 (PIMOS tagtbl.kl1:56); MOD / offset (role INFERENCE) as PIMOS's merger
# exceptions' {Mod, Offs} (excpt_tbl.kl1:54,63).  Every firmware-only word
# checked against an independent value (R13, pimm.py's module walk, the
# merge instruction's offset 3f).  Declared (u3_goals 'merger_layout',
# OURS projection; merge only, the unify-time merger NOT declared), R16's
# + 1 counted (MERGERS_IN_R16, INFERENCE, PDSS's number_of_children++):
# 167 matches.  170 b_subtract: b_shift_left's form, and the entry word's
# JMPF f tests the S stage's tag test (setup.ODPF2_S_COND, INFERENCE;
# before, a COND an earlier instruction left).  FAIL 176
# switch_on_non_list 0 on A0 = {REFo, f2000006} (the merger's output,
# unbound): the firmware's held path (3310, 2447-24b8, 3a34-3a40)
# writes A0 := {REFx, f2000006}, pimm.py nothing: pinned (IPL_FAIL).
#
# Eleventh step (2026-12-01; ref/pu/readme/u3e.md "U3e, eleventh step"):
# 176 was pu.py's reading of the flag MRP, not a difference.  2444 forms
# cond MRP and 24b1 calls 24b8 (TGIF 3 stamp REFx on A[x]) if it holds;
# read as Fig. 3-23's SRP (every MRB off), an all-white REFo -> UNDF was
# stamped shared.  MRP read as SRP's complement (setup.MRP_SOME_ON,
# INFERENCE; PDSS deref.c marks only through an MRB-on pointer): 176
# writes nothing, as pimm.py.  The stream program's get_bound_value then
# binds through a REFx with the MRB on (PDSS get_value's Mrbof(regx) |
# Mrbof(regy); declared u3_goals.BIND_MRB) and its switch_on_non_list
# meets {REFx} -> {LISTx} (setup.S_MATCH_MRB_ON, row 1).  Here 177-338
# match: the 'mrb' carried also at a pick (u3_goals.CARRY_PICK, 182) and
# new_vector(.., 4000h) at 336 runs its 16384-word element loop
# (u3_goals.STEP_LIMIT, OURS).  STOP 339 get_value: the merger's
# unify-time half (an input bound: 0802 -> 0898 -> 09ce -> 3c42-3c46, the
# MGHOK cell read, its record + 2), at 3c46's ALU operation shift_left,
# not decoded.  The owner decision on pimm.py's $merge_in stands before
# this instruction can be compared.
# Twelfth step (2026-12-01; ref/pu/readme/u3e.md "U3e, twelfth step"):
# 3c46 is 'xr shift_left 10' (rassy), XR the 16-bit istr through DR
# (pu.DR_WORDS, 3c44's read; istr 0, u3_goals.SREG_OURS, OURS): COND false.
# The firmware's unify-time half then runs to its end (72 words): the
# input list held directly with its MRB off (3c45's tag test LISTo),
# record word 2 the current foster parent (3cff alf_zero on 3c48's ALU,
# pu.ALF_PREV_WORDS: 3d00 does not call the parent check 3de7), a fresh
# variable off R19 (3d02, ADF 3 = MDR1 and MAR1, pu.ADF3_WORDS), the
# list's cdr made a REF to it (3d0b), the record's output word moved to it
# (3d0c), the old output variable (dereferenced, 3d83-3d8a-0e12,
# pu.CASE_OLD_TDAR_WORDS) bound to the list cell itself (3d64), the
# input's tail variable (3d87) bound to {REFo, the MGHOK cell} (3cca).  No
# goal is enqueued and R16 and the count are unchanged.  FAIL 339 against
# pimm.py, which binds the input variable and wakes $merge_in: the
# difference recorded (8 lines), NOT declared (the owner's merger
# decision).
# The merger replacement (2026-12-01; ref/pu/readme/u3e.md "The merger
# replacement"): pimm.py's merger is the firmware's (owner, "Replace"):
# merge writes the same 5-cell record and MGHOK input cell (u3_goals
# pair_merger: the cells paired, 'merger_cells'; record word 2 the
# foster parent, 'merger_fpp').  pimm.py's run is 1157 instructions, 6
# waiting (it was 1173, 8: the $merge_in goals and their reductions are
# gone).  At 339 pimm.py's list is MRB on (put_list's 'mrb'), the held
# run's MRB off: the firmware's register given pimm.py's MRB
# (u3_goals.align_merger_mrb, 'merger_mrb', OURS), so the firmware runs
# its copying arm (90 words; the reuse arm stays pinned by u3e_merger.py
# 'reuse'), the same writes as pimm.py's under the projection (the new
# cells paired, the variable's value word, the car marked in place, the
# cdr cell pimm.py holds in the cons).  339-348 match (347's
# switch_on_non_list stores the list reached through REFo's only,
# u3_goals.DEREF_REG_PLAIN).  STOP 349 read_variable at 34a1: the
# dereference set-up on a REFo (EM1 2d, the refo row), not decoded.
#
# Thirteenth step (2026-12-02; ref/pu/readme/u3e.md "U3e, thirteenth
# step"): the refo row run (pu.DEREF_RUN), 3452's select d (pu.
# LONG_EM1_FREE_W_WORDS), 349's x the element as stored (u3_goals
# 'read_single', 'sp_step'); switch_on_non_vector / switch_on_constant's
# set-up form 'x_tdar' (setup.py), 246b's JMPF 8 CNDF 6.  349-350 match;
# STOP 351 switch_on_constant at 2481: the key matched (R04 the label as
# pimm.py's), 2481 reads MAR2, which the S stage left and 2425 copied to
# W10: what an ODPF 2 entry leaves in MAR2 is not decided.
#
# Fourteenth step (2026-12-03; ref/pu/readme/u3e.md "U3e, fourteenth
# step"): an ODPF 2 entry's MAR2 = A[x] as held (setup.X_TDAR_MAR2,
# INFERENCE; only "not a REFo" discriminated); the sp one past an element
# write_variable filled 'indirect' (u3_goals 'sp_step_indirect', removed in
# the fifteenth step); set-up
# forms for collect_list (ODPF 1 with ODSF 2: R1a into MDR2,
# setup.ODSF_MDR) and collect_vector, the freed list cell declared
# ('collect_list'); 'read_single' carried by a copy; SC2F 2 = rassy's
# dpt_ir, the instruction's second cell (pu.RULES['sc2_dpt_ir']), and
# put_constant's form.  351-389 match; STOP 390 integer_to_floating_point:
# no set-up form (the floating-point builtins, nano-code ODPF 0, OS1F 1,
# OS2F 4: what the S stage loads is not decided).
#
# Fifteenth step (2026-12-03; ref/pu/readme/u3e.md "U3e, fifteenth step"):
# pimm.py's write_variable in the firmware's layout ('sp_step_indirect'
# removed, nothing moved here); the 23:FC float guards' set-up 'f_r_r'
# (setup.FORMS 'integer_to_floating_point': MDR1 := A[y], MDR2 := the
# function F; 390 is floating_point_not_less_than, F 3, on a string: the
# guard fails to R11); otherwise's form; JMPF 2's five-bit TDAR
# (pu.RULES['jmpf2_tdar5'], 413 on a string: 2416); SC2F 3 dpt_ir_pull
# (pu.RULES['sc2_dpt_ir_pull'], 2417 pulls the label cell).  390-415
# match; STOP 417 at the hash built-in (no set-up form).
# Sixteenth step (2026-12-03): the hash built-in on the held firmware (setup
# FORMS 'hash', no set-up; 26f1 shift_left, pu.GSET_SHIFT_WORDS), whose
# function is the same as pimm.py's (PDSS's: check_hash.py, every arm and
# 1000 seeded strings; pimm.py takes the firmware's arms beyond PDSS's);
# 422's switch_on_non_integer through a single REFo (u3_goals
# DEREF_GUARD_OPS), integer's and and's forms.  417-428 match; STOP 429
# set_vector_element (no set-up form: tried as 'x', it stops at 501a, ALF 2
# tag_to_value, and with that word-scoped, at 501b's JMPF 8; not taken).
# Seventeenth step (2026-12-04; ref/pu/readme/u3e.md "U3e, seventeenth
# step"): set_vector_element on the held firmware (no set-up: 5007 / 5008
# dereference their own operands; 501a tag_to_value, 501b JMPF 8 on CNDF
# f, 502c's bound check as carry, 500b's pull with WRBF set), put_vector_3,
# b_add and new_atom's forms, new_atom's supply cells (10 : 68) / (10 : 69)
# (ATOM_SUPPLY, OURS values), a list held directly MRB on at a switch's
# match row (setup.S_MATCH_DIRECT_MRB), and four projections in u3_goals
# (the read_single difference carried into a suspension, the merger's
# copying arm reached by a wake / get_bound_value, read_variable's
# dereference, R19's refill).  429-554 match; STOP 557 at put_marked_value
# on a REFo (its own-tag row 3278, not run: setup.ODPF0_OTHER_ROW).
# Eighteenth step (2026-12-04; ref/pu/readme/u3e.md "U3e, eighteenth
# step"): put_marked_value's own row on a REFo (setup.ODPF0_OWN_ROW: the
# entry 3278 with MAR1 := A[y]'s pointer; the cell freed to R19 and the
# value copied, declared against pimm.py's marked reference and carried,
# u3_goals PMV_DEREF).  557-607 match; then set_vector_element on a REF
# operand (0d87's dereference: 0d95 ADF 3, pu.ADF3_WORDS; 0dcf's cancel
# keeps MAR2, pu.CANCEL_KEEP_MAR2_WORDS; the REFo's cell freed, u3_goals
# COL_FREE_OPS) and b_add on a REFo (setup.ODPF2_OTHER_ENTRY: the entry,
# MDR1 the dereferenced value, COND false; 297a's CNDF 8 forms COND,
# pu.J1_CNDF_WORDS; the cell freed, the link R19's whole old word,
# COL_FREE_WHOLE_HEAD).  610-894 match; then wait_vector_N's form (setup
# 'wait_vector_N', s_tag), otherwise that suspends (u3_goals
# OTHERWISE_SUSPENDS; setup FORMS 'otherwise' the label, suspend's),
# read_variable's REFx row (pu.DEREF_RUN 'refx'), set_marked_value
# (setup 's_odpf7'; pu.JMPF8_CTS_WORDS; u3_goals declare_set_marked, the
# PMV_DEREF carry in registers).  898-994 match; then set_vector_element's
# old element dereferenced (pu LONG_EM1_FREE_W_WORDS + 0e0b; u3_goals
# declare_sve_old_deref) and read_variable's 3440 row 3 (+ 3443;
# READ_DEREF_KEPT).  999-1007 match; STOP 1012 wait_value (no set-up form).
# Nineteenth step (2026-12-04; ref/pu/readme/u3e.md "U3e, nineteenth
# step"): wait_value on two strings (setup FORMS 'wait_value', s_tag; y's
# freeing dereference 34be returns COND from its exit word's own CNDF,
# pu.J1_CNDF_WORDS + 34db; the string compare's case_branch 354a on
# 3548's set-up, pu.TDAR_HELD_WORDS; 3536's alf_same_tag, pu.ALF_LATCHED),
# get_value binding through a REFx with the MRB on (u3_goals
# DECLARE_GV_ATOM_MRB), the guard's dereferenced register carried into
# write_value (u3_goals CARRY_DEREF_REG).  1008-1030 match; STOP 1035
# set_marked_value on an INTo (ODPF7_TAGS_RUN).  Then set_marked_value on
# an INTo (setup ODPF7_TAGS_RUN + 00: the 32a0 table's constants row) and
# the dereference pairs carried into a suspension record (u3_goals
# CARRY_SUSPEND_DEREF).  1035-1115 match; STOP 1121 write_marked_value (no
# set-up form).  Then write_marked_value's form (setup 's_odpf0' on x, as
# put_marked_value's).  1121-1130 match; STOP 1131
# calculate_priority_from_minimum at 1d94, CNDF 1 (the prio stop's word).
# U3e twentieth step (2026-12-05; ref/pu/readme/u3e.md "U3e, twentieth
# step"): the builtin's multiply subroutine 1d92-1da9 (1d94 CNDF 1 carry,
# pu.CND1_WORDS; the shift_left words, pu.MUL_SHIFT_WORDS; jr written at
# 1da2 and 1da3's goto jr, pu.MULTIWAY_JR_WORDS), A14 = VPIM's formula
# on R13's record (pimm.py the same since 2026-12-05; the declaration
# u3_goals.DECLARE_PRIO_FORMULA is off).  1131-1134 match; STOP
# 1135 set_marked_value on a REFx (tag 07: setup.ODPF7_TAGS_RUN).
# U3e twenty-first step (2026-12-05; ref/pu/readme/u3e.md "U3e,
# twenty-first step"): set_marked_value on a REFx (setup ODPF7_TAGS_RUN +
# 07: 32b9's case to the 32a0 table's REFx row 32a1, the shared cell read,
# not freed; 3298-3299 then the ATOMx row 32a5, 32b4), the value reached
# declared against pimm.py's marked reference (u3_goals SMV_REFX_ROW).
# 1135-1141 match; STOP 1142 enqueue_goal_with_priority (no set-up form).
# F1 close (2026-12-05; ref/pu/readme/u3e.md "F1 close"): 'merger_mrb'
# removed.  pimm.py's put_list and put_reused_structure of a list give the
# pointer MRB off as the held 31d0 ({LISTo, MAR1}, TGIF 2 EM1 04) and
# 31ec-31ee do, so at 339 both machines run the merger's reuse arm
# (3d01-3d0c, 72 words where the copying arm took 90) on the held state.
# What the held trajectory then runs that the copying one masked: 358
# collect_vector on its 4-vector's one reference, row 4 (3012, 306c-307c,
# the vector pushed on (10 : 4); setup.S_MAR1_ODSF1, u3_goals
# declare_collect_vector); 484 / 501 / ... the reuse arm again, its new
# variable in the reused reference cell (3d02 ADF 3 from MAR1; u3_goals
# REUSE_CELL); 525 get_value's col_free (u3_goals COL_FREE_OPS).  No stop
# moved: 1136 of 1157 matched, STOP 1142 as before; 23075 held words
# (23182 before).
# F3 family (C) (2026-12-05; ref/pu/readme/routine_check.md
# "enqueue_goal_with_priority"): 1142 runs its 45 held words (setup FORMS
# 'label_mdr1', pu RULES['s2_imm_wrbf'], 4c60 in LONG_EM1_FREE_W_WORDS),
# compared by u3_goals.cmp_enqueue_priority: the goal onto its priority's
# own goal stack entry (a000bbb4), hpr and the entry links set, the
# high-priority event raised (pstr bit 16, slit_check).  1143-1149 match;
# STOP 1150 execute at 4cc5, the slit event's arm (its first word an ALU
# shift_left not decided).  1144 of 1157 matched, 23129 held words.
# F3 family (C) continued (2026-12-05; ref/pu/readme/u3e.md "U3e, F3
# family (C) continued"): 1150 runs execute's slit-event arm (pu
# SLIT_SHIFT_WORDS, END_PENDING_FRAMES; u3_goals.cmp_execute_slit): the
# goal requeued on R14, R04 = 201.  Cell 201 holds a proceed
# (u3_goals.CELL_201, INFERENCE), and the firmware runs on in its own order
# (u3_goals.fw_segment, 'fw' below): 1150.1 the proceed at 201 switches to
# the higher entry (OBSERVED: cmp_slit_switch; pu PROCEED_EVENT_SHIFT_WORDS,
# reset_slit_check), 1150.2-1150.4 the higher goal runs try_me_else,
# wait_atom and suspends in otherwise, whose pick takes the requeued goal
# (lower entry) up again at pimm.py's 1151.  1151 matches; STOP 1152
# switch_on_non_vector on an unbound REFo, 2401 -> 2400 -> 6c07 .. 6c81
# (CCF 0e).  1146 of 1157 matched, 23357 held words.
# F3 family (C) continued, past 1152 (2026-12-06; ref/pu/readme/u3e.md
# "U3e, F3 family (C), past 1152"): 1152 switch_on_non_vector's S
# stage dereferences its REF operand (setup.X_TDAR_DEREF, INFERENCE: 2401's
# REF row 2400 goes to the micro-trap entry 6c07), so the unbound variable
# takes the UNDF row 241a -> 24b1 and the guard notes it (3a34-3a40); 1152
# matches.  1153 otherwise suspends the requeued goal; its pick is the boot
# goal: pimm.py's pick is the higher goal the firmware ran at 1150.2-1150.4,
# and pimm.py's 1154-1156 are those steps (u3_goals.RAN_EARLIER, 'ranb'
# below, not counted as matched).  STOP 1157: the boot goal's code, cell
# 202, which no held source gives.  1148 of 1157 matched, 23421 held words.
# PROBE 202 (2026-12-06, owner decision "Probe 202"; ref/pu/readme/u3e.md
# "U3e, F3 family (C), the cell 202 probe"): STOP 1157 stays the last
# pinned point, reworded "idle reached (INFERENCE)" (the boot goal read as
# VPIM's idle goal).  The probe (u3_goals.probe_segment) lays cell 202 as
# HALT (INFERENCE) and runs on: 1 probe step, halt, 27 held words, kept
# apart ('probe', 'probe_words', 'probe_stop'; not in matched / words / fw);
# it files the console halt request (80 at 7ff8, 7ff9 0) and the CSP's
# halt_check/4 answers stop (HELD clause, read): the PE halted.
# Owner decision, 2026-12-07, in-session: "Follow firmware".  START 209f-
# 20c0 runs whole in the firmware's order (u3_goals.START_FULL_PROGS), and
# 20b4 writes (10 : 68) := {INT, 0} over the OURS atom supply; new_atom at
# 475 then takes the empty-supply arm 1e45 -> 1e54 -> 4e4f -> 4e84, which
# reads [3200 + k], a cell no held code writes in this boot: the run stops
# at 4e8a.  k is the instruction's opcode (4e85's S2 select 0 is rassy's
# 'ir'; u3e_atom.py, u3e.md "the atom supply"), not a cluster number.  Was matched=1148, words=23421, stop 1157 idle reached
# (with START's network set-up skipped), PROBE 202's halt run after it.
IPL_PINNED = dict(steps=PIMM_INSTRUCTIONS, matched=472, words=19663,
                  stop="475 new_atom 4e8a: CNDF 1 (condition not known)",
                  fw=(), ran=(), probe=(), probe_words=None, probe_stop=None)
IPL_FAIL = None
# The old boot, START's network set-up 20a8-20c0 skipped (OURS order,
# labelled): run second by main() so the checks of instructions 476-1157
# (and their injections) keep a run that reaches them; its pin is the one
# before the owner's "Follow firmware" (2026-12-07).
IPL_OLD_ORDER_PINNED = dict(steps=PIMM_INSTRUCTIONS, matched=1148, words=23421,
                  stop="1157 idle reached (INFERENCE) the boot goal (the idle goal, INFERENCE"
                       ": VPIM TM-1044 s5/s6, priority 0, no arguments) dispatched at the empty"
                       " queue",
                  fw=('proceed', 'try_me_else', 'wait_atom', 'otherwise'),
                  ran=('1150.2', '1150.3', '1150.4'),
                  probe=((1, 0x202, 'halt', 27),), probe_words=27,
                  probe_stop="P1 00000202 halt: console request 80, 7ff9 00:00000000; the CSP's"
                             " halt_check/4 answers cpu_halt, stop (HELD clause, read): the PE"
                             " halted")
OLD_ORDER = [True]          # main() also runs the old boot (False: the pinned run alone)

# U3e eighth step (2026-12-01; ref/pu/readme/u3e.md "U3e, eighth step"):
# new_vector's size limit, the parameter cell (10 : 42) that 1e7b-1e7d read
# (a0000000 + EM2 2a) and 1e7e compares with the size (1e7e: [(10 : 42)] -
# size, CNDF 1; 1e7f's JMPF e takes the exception, YR 8, on no carry, i.e.
# when limit < size, unsigned, so a negative size fails too; 1e7d took the
# other one, YR 1, for a size not INTo).  No held source names or writes
# the cell (csp_system_address_table skips 37-44, PIMM.PARAM has none, no
# other image-2 word forms base + 25 .. 2c).  MEANING, INFERENCE: the
# largest vector new_vector makes, as VPIM's kblt_b_new_vector (ANALOGY,
# klb_body_blt_struct.psl.c 194-210: a size below 0 or above
# D_AvailableHeapSize, "the heap's words, one side", bsc_heap_page.psl.c
# 310-328, raises RANGE_OVERFLOW; a non-INT size ILLEGAL_INPUT).  VALUE,
# OURS: 8 M words, half the PE's 16 M-word local memory (M92 p. 426), the
# VPIM formula with the whole local memory as the heap.  pimm.py has no
# limit (i_new_vector).  Discriminated only as 'at least the size' (the run
# makes two vectors of 1024, A2 = {INTo, 400}): injections 'nv_limit_off'
# (the STOP 1e7e back), 'nv_limit_small' (3ff: the exception taken),
# 'nv_cnd1_off', 'nv_cnd1_borrow'.  The exact number is NOT discriminated.
VECTOR_LIMIT_N = 42
VECTOR_LIMIT = [0x800000]
# U3e seventeenth step (2026-12-04): new_atom's supply, the parameter
# cells (10 : 68) and (10 : 69).  HELD-SOURCE words (rassy, run): 1e40-1e42
# form a0000068 (A0 >> 8, + 68); 1e43 / 1e44 read the next atom (68; 1e44
# A[x] := it, cond tag ATOM) and the count left (69); 1e45 tests count - 1
# for zero; 1e46 / 1e47 write the count - 1 and the atom + 1 back.
# supply_atom_number (entry 1e5c) forms the same a0000068 (1e60, EM 68)
# from its two integer operands.  MEANING, INFERENCE: a per-PE block of
# atom numbers (the next one, how many are left), the block that
# supply_atom_number hands over (docs/pimm_semantics.md: pimos::top's
# server).  No held source gives the IPL's values (the CSP's
# csp_system_address_table names (10 : N) for N = 0-36, 45-67, 72-75, 79,
# 159, 160, 192 decimal: not 104 / 105).  VALUE, OURS: the next atom is
# pimm.py's NEW_ATOM0 (its own counter, OURS too), so the atoms 475 and
# 492 give agree with pimm.py's BY CONSTRUCTION; the count is the rest of
# the 24-bit atom space (pimm.py's limit).  PIMM.PARAM (u3_goals.PARAMS,
# 70-d3) has no line for them either.  Injections, OBSERVED: 'atom_next_off'
# (the cells unset) STOP 475 at 1e44; 'atom_next_plus1' FAIL 475 (the
# atom); 'atom_count_one' STOP 475 at 1e4a (count - 1 = 0: the exhausted
# arm, not run): the count is discriminated only as 'more than one'.
# Since 2026-12-07 (u3e_atom.py) the MEANING is read off the held words:
# supply_atom_number(X, Y, _) on an empty supply writes (10 : 68) := {ATOM,
# X} and (10 : 69) := Y, so X is the block's first number and Y its count.
# These cells are used only by the old boot; START's own order zeroes
# (10 : 68) in the main run.
ATOM_SUPPLY_N = (0x68, 0x69)
ATOM_SUPPLY = [(pimm.ATOM, pimm.NEW_ATOM0), (pimm.INT, 0x1000000 - pimm.NEW_ATOM0)]


# The CSP's parameter cells (P5b step 4's correction, 2026-12-02;
# ref/pu/readme/u3e.md "The CSP-built start"; docs/pimos_roadmap.md §9).
# The held console processor's ipl/1 (psi/csp_ipl.py, pinned by
# psi/test_csp_ipl.py) loads the image (18,300 cells EQUAL to pimm.py's)
# and puts three cells: bmadr (10 : 49) {MOD, module}, ihp (10 : 4a)
# {REFo, load + size}, stadr (10 : 4b) {COD, start}: the file header's
# values with the loader's held tags (csp_micro_loader @607, @20e, @220).
# This run writes those (csp_params(), from asm/kbn.py's reading of the
# same header; test_csp_ipl compares them with the CSP's writes) and the
# boot's heap-top routine reads ihp from them.  Before: ihp was OURS,
# {INT, pimm.py's heap pointer after its run} (e000c7cc), and stadr and
# bmadr were not placed.
# Two harness changes follow from ihp = the image's end:
#  - pimm.py's built-in stubs (asm/pimm_stubs.py, OURS, 397 cells at the
#    image's end) are pimm.py's alone and are no longer copied into
#    ref/pu's memory (the firmware's heap starts there);
#  - pimm.py's heap (the bench goal, the stand-in for ipl:boot0, and
#    pimm.py's own allocations) starts at load + PIMM_HEAP (OURS), above
#    anything the firmware's heap reaches in this run, checked after the
#    run (R1f below it, else a FAIL line).  At pimm.py's default (load +
#    8000) the firmware's 16384-cell vector at 336 runs through the
#    goal's cells (FAIL 336, observed).
# Injections 'ihp_pimm_hp' (the old OURS ihp back), 'stubs_copied',
# 'pimm_heap_default'.
PIMM_HEAP = [0x100000]
CSP_PARAMS = [True]           # injection 'ihp_pimm_hp'
DROP_STUBS = [True]           # injection 'stubs_copied'
TAG_REFO, TAG_COD, TAG_MOD = 0x06, 0x26, 0x27   # asm/kbn.py TAGS


def csp_params():
    """{address: (tag, value)}: bmadr, ihp, stadr as the CSP's ipl/1 puts
    them, from asm/kbn.py's reading of pimm_ipl.kbn's header."""
    import kbn
    h = kbn.decode(kbn.image())[0]
    b = PU.param_base()
    return {b + 0x49: (TAG_MOD, h['module']),
            b + 0x4a: (TAG_REFO, (h['load'] + h['size']) & 0xffffffff),
            b + 0x4b: (TAG_COD, h['start'])}


def ipl_machine():
    """A fresh pimm.Machine with ipl_loader:load(Files, Open, Close,
    Loaded) ready: lockstep_link.one's goal on the held list (OURS: the
    bench's way of making it), pimm.py's heap at load + PIMM_HEAP."""
    im = pimm.kbndis.Image()
    s = driver.Script()
    s.make = lambda: pimm.Machine(heap=PIMM_HEAP[0])
    s.setslot(0, (pimm.ATOM, 0))
    for f in reversed(lr.names()):
        s.string(4, 16, cons.jis(f))
        s.cons(5, 6, ('slot', 4), ('slot', 0))
        s.setslot(0, (0, 0))
        s.newvar(0)
        s.unify(0, 5)
    for i in (1, 2, 3):
        s.newvar(i)
    for a in (1, 2, 3, 4):
        s.arg(a, a - 1)
    s.spawn(pimm.predicate(im, 'ipl_loader', 'load/4'), 4)
    return s.live()


def ipl_trace():
    m = ipl_machine()
    out = {}

    def go():
        try:
            m.run()
        except pimm.Suspend:
            out['waiting'] = m.nsusp
    m, snap, steps = U3.pimm_trace(m, go)
    if len(steps) != PIMM_INSTRUCTIONS or out.get('waiting') != PIMM_WAITING:
        raise SystemExit('u3e: pimm.py ran %d instructions, %s waiting; pinned %d, %d'
                         % (len(steps), out.get('waiting'), PIMM_INSTRUCTIONS, PIMM_WAITING))
    if DROP_STUBS[0]:
        # ref/pu's memory: the image and the goal, not pimm.py's stubs
        end = m.load + len(m.im.cells)
        for a in [a for a in snap['mem'] if end <= a < m.load + len(m.cells)]:
            del snap['mem'][a]
    return m, snap, steps, None


def fmt_w(w):
    return U3.fmt(w) if w else '-'


def placement():
    """What this run places in ref/pu's memory before the boot (the
    oracle psi/csp_ipl.py compares with the CSP's writes): -> dict(
    image={addr: (tag, value)}, params={addr: (tag, value)}, goal={addr:
    cell} (the bench goal, OURS), load, size)."""
    m, snap, _steps, _ = ipl_trace()
    n = len(m.im.cells)
    image = {a: (t, v & 0xffffffff) for a, (t, v) in snap['mem'].items() if m.load <= a < m.load + n}
    goal = {a: w for a, w in snap['mem'].items() if not m.load <= a < m.load + n}
    params = csp_params() if CSP_PARAMS[0] else {U3.U2.param_hp(): (pimm.INT, m.hp & 0xffffffff)}
    return dict(image=image, params=params, goal=goal, load=m.load, size=n)


U3.PIMM_RUNS['ipl'] = ipl_trace
U3.PROGRAMS['ipl'] = (None, None)
U3.BOOT_PARAMS['ipl'] = lambda: csp_params() if CSP_PARAMS[0] else None
# START's own 2056-2061 (the hash tables and the multi-packet queue area
# cleared, u3_goals.START_CLEARS): run in the u3e boot (F3 (C), the event
# arm past 4828); pins unchanged
U3.START_CLEAR_PROGS.add('ipl')
# owner, 2026-12-07, "Follow firmware": START 209f-20c0 whole, in its own
# order (u3_goals.START_FULL_PROGS; wpkbb / wpkbl OURS, u3_goals.WPKB)
U3.START_FULL_PROGS.add('ipl')

def _set(mod, **kw):
    return lambda: [setattr(mod, k, v) for k, v in kw.items()]


# Fault injections (each a rule or declaration of this run turned off),
# OBSERVED 2026-11-30 (the first STOP / FAIL; ref/pu/readme/u3e.md "U3e, first step").
INJECT = {
    # put_structured_constant's MDR1 the label's address (try_me_else's
    # form): FAIL 0 (reg 4 01:e0002751, and the label cell rewritten)
    'psc_form_label': _set(SU, LABEL_CELL_ADDR=True),
    # its MAR1 left as the harness had it: FAIL 0 (31dc writes e000c810)
    'psc_mar1_off': _set(SU, LABEL_CELL_MAR1=False),
    # no set-up form for put_vector_4: STOP 1; for enqueue_goal_external: STOP 32
    'pv4_form_off': lambda: SU.FORMS.pop('put_vector_4'),
    'ege_form_off': lambda: SU.FORMS.pop('enqueue_goal_external'),
    # enqueue_goal_external's label in MAR2 for ODSF 1: FAIL 32 (writes
    # through the stale MAR1)
    'ege_label_mar2': _set(SU, LABEL_ODSF_MAR={1: 'MAR2'}),
    # U1's 'mrb' not declared at put_list / put_vector_N: FAIL 1
    'fresh_cells_undeclared': _set(U3, FRESH_CELLS={}),
    # the (10 : N) pop not declared: FAIL 1 (heap a0000004)
    'sized_pop_undeclared': _set(U3, DECLARE_SIZED_POP=False),
    # put_list / put_vector_N's sp compared only when pimm.py's moved: FAIL 6
    # set_atom compared by the generic compare (no argv): FAIL 18
    'set_one_value_only': _set(U3, SET_ONE={'set_value': 'x'}),
    # the declared 'mrb' not carried at all (U3d's switch): FAIL 7 (write_value)
    'carried_mrb_off': _set(U3, CARRY_FRESH_MRB=False),
    # not carried into set_* argv / enqueue_goal records (same_carried): FAIL 29
    'same_carried_off': _set(U3, CARRY_SAME=False),
    # JMPF 8 with CNDF c not a goto: STOP 32 at 4c34
    'jmpf8_cndfc_off': lambda: PU.JMPF8_GOTO_CNDF.discard(0xc),
    # ALF 2 read as ALF 3 (the old reading): STOP 32 at 4c56 (off the
    # table: ALU input from a read of memory never written), 110 words
    'alf2_as_alf3': lambda: PU.RULES.update(alf2_as_alf3=True),
    # ALF 2 not decoded (the first step's reading): STOP 32 at 4c52, 106 words
    'alf2_off': lambda: PU.RULES.update(alf2=False),
    # EM2 3 the low half (count and offset swapped at 4c52): NOT
    # discriminated (PASS: the slot is {INT, 10001}, both halves 1; in
    # 34's walk too, the run reaches the pinned stop in 43)
    'alf2_em2_3_low': lambda: PU.ALF2_FIELDS.update({3: (0, 16, False)}),
    # EM2 9 the high half (4c53's offset, 4c59's code offset): FAIL 32,
    # the firmware's code address e00025b5 where pimm.py's is e00025ba
    'alf2_em2_9_high': lambda: PU.ALF2_FIELDS.update({9: (16, 16, True)}),
    # EM2 9 a byte (s8, as EM2 c): NOT discriminated in instruction 32
    # (1 and 5); since the fourth step FAIL 34 (execute_external's walk:
    # offset 165, code e000436d where pimm.py's is e000446d)
    'alf2_em2_9_byte': lambda: PU.ALF2_FIELDS.update({9: (0, 8, True)}),
    # U3e third step (instruction 32 compared as enqueue_goal, the
    # descriptor's two writes declared; u3_goals.cmp_enqueue_external):
    # the generic compare (the second step's pin): FAIL 32
    'ege_generic_compare': _set(U3, EGE_AS_ENQUEUE=False),
    # the cache field's write not declared: FAIL 32 (heap e0002753)
    'ege_cache_undeclared': _set(U3, EGE_CACHE=False),
    # the cache field wanted {COD, code}: FAIL 32
    'ege_cache_cod': _set(U3, EGE_CACHE_TAG=0x26),
    # the module field's write-back not declared: FAIL 32 (heap e0002754)
    'ege_module_undeclared': _set(U3, EGE_MODULE=False),
    # the module field wanted unchanged (no dereference): FAIL 32
    'ege_module_raw': _set(U3, EGE_MODULE_DEREF=False),
    # cells 13 / 14 wanted R13 / R12 (swapped): FAIL 32
    'ege_cells_13_14_swapped': _set(U3, EGE_CELLS_13_14=((13, 0x13), (14, 0x12))),
    # U3e fourth step (2026-11-30), OBSERVED (ref/pu/readme/u3e.md "U3e,
    # fourth step").  enqueue_goal_external's MDR2 STALE (the third
    # step's reading; setup.LABEL_ODSF_MDR2_EMO1): STOP 34 at 4ce1 (crr
    # STALE, tested)
    'ege_mdr2_stale': _set(SU, LABEL_ODSF_MDR2_EMO1=()),
    # no set-up form: execute_external STOP 34, switch_on_non_atom STOP 40,
    # wait STOP 41, string STOP 43, wait_integer STOP 44
    'eex_form_off': lambda: SU.FORMS.pop('execute_external'),
    'sona_form_off': lambda: SU.FORMS.pop('switch_on_non_atom'),
    'wait_form_off': lambda: SU.FORMS.pop('wait'),
    'string_form_off': lambda: SU.FORMS.pop('string'),
    'wait_integer_form_off': lambda: SU.FORMS.pop('wait_integer'),
    # execute_external's label in MAR2 for ODSF 3: FAIL 34 (cache field
    # unwritten, module field and R04 wrong; 8 words)
    'eex_label_mar2': lambda: SU.LABEL_ODSF_MAR.update({3: 'MAR2'}),
    # execute_external by the generic compare (the descriptor's writes
    # undeclared): FAIL 34 (heap e0002759, e000275a)
    'eex_generic_compare': _set(U3, EEX_DECLARE=False),
    # another tag held directly, MRB on (setup.S_DIRECT_MRB_ROW): None, the
    # old raise: STOP 39; row 4 (S_OTHER_ROW's): NOT discriminated (PASS:
    # 3310 / 32f2 compute the label as 3314 / 32f6, and wait's 38d0 ends
    # with x := MDR1 as 38d4 -> 38ef does)
    'direct_mrb_row_off': _set(SU, S_DIRECT_MRB_ROW=None),
    'direct_mrb_row4': _set(SU, S_DIRECT_MRB_ROW=0),
    # the S stage's TDAR column (setup.S_TDAR; u2_append's two, re-run
    # here): = TDPF FAIL 39 (A0 STALE, R04 wrong); 6: STOP 39 at 244e (a
    # zero word).  TDPF 1 (wait's, first met here) moved alone to column
    # 7: NOT discriminated (PASS: 38d4's case branch lands on 38e3, x :=
    # MDR1 and end, as 38ef)
    'ipl_tdar_col_tdpf': _set(SU, TDAR_COLUMN=lambda t: t),
    'ipl_tdar_col6': _set(SU, TDAR_COLUMN=lambda t: 6),
    'ipl_tdar_tdpf1_col7': _set(SU, TDAR_COLUMN=lambda t: 7 if t == 1 else 7 - t),
    # wait_integer's MDR2 not given c16 (setup.S_CONST): NOT discriminated
    # in the fourth step (8 against 16 fails either way); since the fifth
    # step FAIL 47 (wait_integer 3, 8 fails to the alternative, R04
    # e00044b8 - 1, where pimm.py passes the guard)
    'wait_integer_const_own': lambda: SU.S_CONST.pop('wait_integer'),
    # shift_left at 3ae3 / 3ae7 not modelled: STOP 43 at 3ae3
    'string_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update({0x3ae3, 0x3ae7}),
    # U3e fifth step (2026-11-30), OBSERVED (ref/pu/readme/u3e.md "U3e,
    # fifth step").  u2_append.END_WORD_R04 off (the end word's R04 the
    # next address itself, the fourth step's compare): FAIL 44 (the old
    # pin, R04 06:e00044b3) and the side case FAILs (R04 503, pimm.py 502);
    # offset 2: FAIL 44 and the side case FAILs; applied to every R04
    # write, not only the end word's: FAIL 34 (execute_external's R04
    # {COD, e000446d}, written before the end word, read as e000446c)
    'end_word_r04_off': lambda: setattr(U3.U2, 'END_WORD_R04', None),
    'end_word_r04_2': lambda: setattr(U3.U2, 'END_WORD_R04', 2),
    'end_word_r04_all': lambda: setattr(U3.U2, 'end_word_wrote_r04', lambda p: True),
    # u3_goals.DEREF_REG_STORED off (the word reached with its own MRB on
    # wanted with the MRB off, the old 'deref_reg'): FAIL 51 (reg 0:
    # firmware wrote 0f:e0002c97, pimm.py no write)
    'deref_reg_stored_off': _set(U3, DEREF_REG_STORED=False),
    # U3e sixth step (2026-12-01), OBSERVED (ref/pu/readme/u3e.md "U3e,
    # sixth step").  display_console's set-up form off / MAR1 not set
    # (MDR1 := A[x] alone, the fifth step's probe) / 0ed5's shift_left off
    'dc_form_off': lambda: SU.FORMS.pop('display_console'),
    'dc_mar1_off': lambda: SU.FORMS.update(display_console=('x', None)),
    'dc_shl_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x0ed5),
    # the console request: S9 load_jr off; the special registers written as
    # R0e (the old reading) or from the word's own ALU result; tag_to_value off
    's9_off': lambda: PU.RULES.update(s9_load_jr=False),
    'special_dst_r0e': lambda: PU.RULES.update(special_dst=None),
    'special_dst_same_alu': lambda: PU.RULES.update(special_dst='same'),
    'ttv_off': lambda: PU.RULES.update(tag_to_value=False),
    # set-up forms off: switch_on_non_integer, less_than, not_less_than, b_shift_left
    'soni_form_off': lambda: SU.FORMS.pop('switch_on_non_integer'),
    'lt_form_off': lambda: SU.FORMS.pop('less_than'),
    'nlt_form_off': lambda: SU.FORMS.pop('not_less_than'),
    'bsl_form_off': lambda: SU.FORMS.pop('b_shift_left'),
    # less_than's S-stage COND: false (not the test), or left as the
    # previous instruction left it; only x's tag tested
    'lt_cond_false': _set(SU, ODPF3_XY_COND=False),
    'lt_cond_none': _set(SU, ODPF3_XY_COND=None),
    'lt_tested_x': _set(SU, ODPF3_XY_TESTED=1),
    # b_shift_left: 2983's shift_left off; 2981's CNDF 1 the borrow, or undecided
    'bsl_shl_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x2983),
    'cnd1_2981_borrow': lambda: PU.RULES.update(cnd1_scoped='borrow'),
    'cnd1_2981_off': lambda: PU.CND1_WORDS.discard(0x2981),
    # the console compare off (the generic compare alone): NOT caught, as
    # recorded at u3_goals.DECLARE_CONSOLE (the compare is the discriminating check)
    'console_undeclared': _set(U3, DECLARE_CONSOLE=False),
    # U3e seventh step (2026-12-01), OBSERVED (ref/pu/readme/u3e.md "U3e,
    # seventh step").  put_marked_value's set-up form off; the other row off
    # (the entry 3278 for every tag); its TDAR off, or from column 6 / 7;
    # the carried 'deref_reg' undeclared; new_vector's form off
    'pmv_form_off': lambda: SU.FORMS.pop('put_marked_value'),
    'pmv_row_entry': _set(SU, ODPF0_OTHER_ROW=None),
    'pmv_tdar_off': _set(SU, ODPF0_TDAR=False),
    'pmv_tdar_col6': _set(SU, ODPF0_COLUMN=lambda tdpf: 6),
    'pmv_tdar_col7': _set(SU, ODPF0_COLUMN=lambda tdpf: 7),
    'pmv_carried_undeclared': _set(U3, DECLARE_MARKED_CARRIED=False),
    'nv_form_off': lambda: SU.FORMS.pop('new_vector'),
    # U3e eighth step (2026-12-01), OBSERVED (ref/pu/readme/u3e.md "U3e,
    # eighth step"): the (10 : 42) limit unset, or below the size (3ff);
    # 1e7e's CNDF 1 undecided, or the borrow.  Since the ninth step the
    # exception path of 'nv_limit_small' / 'nv_cnd1_borrow' stops at 19c0
    # (SC2F e EM2 12: W12, never set), was 6c81 (CCF 0e)
    'nv_limit_off': lambda: VECTOR_LIMIT.__setitem__(0, None),
    'nv_limit_small': lambda: VECTOR_LIMIT.__setitem__(0, 0x3ff),
    'nv_cnd1_off': lambda: PU.CND1_WORDS.discard(0x1e7e),
    'nv_cnd1_borrow': lambda: PU.CND1_MODE.update({0x1e7e: 'borrow'}),
    # 1ee8 / 1ef7's shift_left off; 1ef5's JMPF 8 on CNDF b off; 1ef6 / 1ef8's
    # CNDF not a condition (the old cndf_free)
    'nv_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update({0x1ee8, 0x1ef7}),
    'jmpf8_cndfb_off': lambda: PU.JMPF8_GOTO_CNDF.discard(0xb),
    'j1_cndf_off': lambda: PU.J1_CNDF_WORDS.clear(),
    # U3e ninth step (2026-12-01), OBSERVED (ref/pu/readme/u3e.md "U3e,
    # ninth step"): SC2F e (WRBF clear) read as R0e again; the vector
    # layout, the (10 : 3) pop or the cell past the body undeclared; the
    # firmware's vector corrupted after the held run (one body element, a
    # size cell, the header's body address + 1, a stray write past the
    # top); the freed cell's pairing kept; put_variable's pairing not first
    'sc2_e_w_off': lambda: PU.RULES.update(sc2_e_w_em2=False),
    'nv_layout_undeclared': _set(U3, DECLARE_NEW_VECTOR=False),
    'nv_pop_undeclared': _set(U3, NV_SIZED_POP=False),
    'nv_top_undeclared': _set(U3, DECLARE_NV_TOP=False),
    'nv_body_poke': lambda: U3.STEP_POKES.append(_nv_poke('body')),
    'nv_size1_poke': lambda: U3.STEP_POKES.append(_nv_poke('size1')),
    'nv_size2_poke': lambda: U3.STEP_POKES.append(_nv_poke('size2')),
    'nv_header_poke': lambda: U3.STEP_POKES.append(_nv_poke('header')),
    'nv_stray_poke': lambda: U3.STEP_POKES.append(_nv_poke('stray')),
    'freed_pairing_kept': _set(U3, UNPAIR_FREED=False),
    'pv_pair_first_off': _set(U3, REG_PAIR_FIRST=set()),
    # merge's set-up form off; SC2F 4-7 read as R04-R07 again
    'merge_form_off': lambda: SU.FORMS.pop('merge'),
    'sc2_opd_off': lambda: PU.RULES.update(sc2_opd_4_7=False),
    # U3e tenth step (2026-12-01), OBSERVED (ref/pu/readme/u3e.md "U3e,
    # tenth step"): the merger_layout undeclared; R16's merger count off;
    # the firmware's merger corrupted after the held run (each record
    # word, the input cell's tag, a stray write past the record); the
    # ODPF 2 entry's S-stage COND off; b_subtract's set-up form off
    'merger_undeclared': _set(U3, DECLARE_MERGER=False),
    'merger_r16_off': _set(U3, MERGERS_IN_R16=False),
    # F1 close (2026-12-05): the switch is gone (align_merger_mrb removed);
    # a no-op kept for the record, SUPERSEDED below
    'merger_mrb_off': lambda: None,
    'deref_reg_plain_off': _set(U3, DEREF_REG_PLAIN=False),
    'merger_out_poke': lambda: U3.STEP_POKES.append(_merge_poke(0)),
    'merger_count_poke': lambda: U3.STEP_POKES.append(_merge_poke(1)),
    'merger_fprec_poke': lambda: U3.STEP_POKES.append(_merge_poke(2)),
    'merger_mod_poke': lambda: U3.STEP_POKES.append(_merge_poke(3)),
    'merger_offset_poke': lambda: U3.STEP_POKES.append(_merge_poke(4)),
    'merger_stray_poke': lambda: U3.STEP_POKES.append(_merge_poke(5)),
    'merger_hook_tag_poke': lambda: U3.STEP_POKES.append(_merge_poke('hook')),
    'odpf2_s_cond_off': _set(SU, ODPF2_S_COND=False),
    'bsub_form_off': lambda: SU.FORMS.pop('b_subtract'),
    # U3e eleventh step (2026-12-01)
    'mrp_srp': _set(SU, MRP_SOME_ON=False),
    'pick_carried_off': _set(U3, CARRY_PICK=False),
    'nv_step_limit_off': _set(U3, STEP_LIMIT={}),
    # U3e twelfth step (2026-12-01; ref/pu/readme/u3e.md "U3e, twelfth
    # step"), OBSERVED: 3c46's shift_left off (STOP 339 at 3c46); istr not
    # given (STOP 339 at 3c45, the DR read); istr's bit 15 set (STOP 339 at
    # 3c57: 3c47 takes 3c49, the slit-check arm's own shift_left); 3cff's
    # alf_zero on the set_alf latch alone (STOP 339 at 3d00); ADF 3 not
    # decoded (STOP 339 at 3d02); 3d8a's case_branch on its own set-up
    # (STOP 339 at 3d8a).  DR read as 0 again (RULES['dr_sreg'] False) gives
    # the pinned FAIL with istr 0: NOT discriminated alone, so no injection
    'mg_shl_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x3c46),
    'istr_unset': lambda: U3.SREG_OURS.pop('istr'),
    'istr_bit15': lambda: U3.SREG_OURS.update(istr=(0, 0x8000)),
    # NOT caught here 2026-12-01 .. 2026-12-05 (the run took the copying
    # arm, 'merger_mrb'); caught here again since F1's close (STOP 339 at
    # 3d00, the reuse arm) and in u3e_merger.py
    'alf_prev_off': lambda: PU.RULES.update(alf_prev=False),
    'adf3_off': lambda: PU.RULES.update(adf3_pair=False),
    'case_old_tdar_off': lambda: PU.RULES.update(case_old_tdar=False),
    # P5b step 4's correction ("The CSP's parameter cells" above), OBSERVED
    # 2026-12-02: the old OURS ihp back (ihp 00:e01047cc, the firmware's heap
    # above pimm.py's: the heap line FAILs, the pins hold; test_csp_ipl's
    # test_ipl_params catches it too); pimm.py's stubs copied in (FAIL 1,
    # put_vector_N: the firmware's fresh cell e0004818 is a stub cell);
    # pimm.py's heap at its default, load + 8000 (FAIL 336, new_vector: the
    # firmware's 16384-cell vector runs through the goal, R1f e0008fc8)
    'ihp_pimm_hp': lambda: CSP_PARAMS.__setitem__(0, False),
    'stubs_copied': lambda: DROP_STUBS.__setitem__(0, False),
    'pimm_heap_default': lambda: PIMM_HEAP.__setitem__(0, pimm.HEAP),
    # The thirteenth step's rules and declarations off (OBSERVED in the
    # step's README section)
    'deref_refo_off': lambda: PU.DEREF_RUN.discard('refo'),
    'long_em1_free_w_3452_off': lambda: PU.LONG_EM1_FREE_W_WORDS.discard(0x3452),
    'read_single_off': _set(U3, DECLARE_READ_SINGLE=False),
    'sonv_form_off': lambda: SU.FORMS.pop('switch_on_non_vector'),
    'sonv_reports_off': _set(SU, X_TDAR_REPORTS=False),
    'soc_form_off': lambda: SU.FORMS.pop('switch_on_constant'),
    'jmpf8_cndf6_off': lambda: PU.JMPF8_GOTO_CNDF.discard(0x6),
    # The fourteenth step's rules and declarations off (OBSERVED in the
    # step's README section)
    'x_tdar_mar2_off': _set(SU, X_TDAR_MAR2=False),
    'collect_list_form_off': lambda: SU.FORMS.pop('collect_list'),
    'odsf_mdr_off': lambda: SU.ODSF_MDR.clear(),
    'collect_list_undeclared': _set(U3, DECLARE_COLLECT_LIST=False),
    'collect_vector_form_off': lambda: SU.FORMS.pop('collect_vector'),
    'read_single_carried_off': _set(U3, CARRY_READ_SINGLE=False),
    'sc2_dpt_ir_off': lambda: PU.RULES.update(sc2_dpt_ir=False),
    'put_constant_form_off': lambda: SU.FORMS.pop('put_constant'),
    # The fifteenth step's rules off (OBSERVED in the step's README section)
    'frr_form_off': lambda: SU.FORMS.pop('integer_to_floating_point'),
    'frr_f_as_y': _set(SU, FRR_MDR2_FUNCTION=False),
    'otherwise_form_off': lambda: SU.FORMS.pop('otherwise'),
    'jmpf2_tdar4': lambda: PU.RULES.update(jmpf2_tdar5=False),
    'dpt_ir_pull_off': lambda: PU.RULES.update(sc2_dpt_ir_pull=False),
    # The sixteenth step's rules off (OBSERVED in the step's README section)
    'hash_form_off': lambda: SU.FORMS.pop('hash'),
    'hash_shl_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x26f1),
    'soni_deref_undeclared': _set(U3, DEREF_GUARD_OPS=U3.GUARD_OPS),
    'integer_form_off': lambda: SU.FORMS.pop('integer'),
    'and_form_off': lambda: SU.FORMS.pop('and'),
    # The seventeenth step's rules off (OBSERVED in the step's README section)
    'sve_form_off': lambda: SU.FORMS.pop('set_vector_element'),
    'sve_ttv_off': lambda: PU.TAG_TO_VALUE_WORDS.discard(0x501a),
    'jmpf8_cndff_off': lambda: PU.JMPF8_GOTO_CNDF.discard(0xf),
    'sve_cnd1_borrow': lambda: PU.CND1_MODE.update({0x502c: 'borrow'}),
    'pull_wrbf_off': lambda: PU.PULL_WRBF_WORDS.discard(0x500b),
    'pv3_form_off': lambda: SU.FORMS.pop('put_vector_3'),
    'badd_form_off': lambda: SU.FORMS.pop('b_add'),
    'suspend_carried_off': _set(U3, CARRY_SUSPEND=False),
    'match_direct_mrb_off': _set(SU, S_MATCH_DIRECT_MRB=None),
    'match_direct_mrb_row0': _set(SU, S_MATCH_DIRECT_MRB=0),
    'new_atom_form_off': lambda: SU.FORMS.pop('new_atom'),
    'atom_next_off': lambda: ATOM_SUPPLY.__setitem__(0, None),
    'atom_next_plus1': lambda: ATOM_SUPPLY.__setitem__(0, (pimm.ATOM, pimm.NEW_ATOM0 + 1)),
    'atom_count_one': lambda: ATOM_SUPPLY.__setitem__(1, (pimm.INT, 1)),
    'atom_supply_undeclared': _set(U3, DECLARE_ATOM_SUPPLY=False),
    'wake_merger_undeclared': _set(U3, DECLARE_WAKE_MERGER=False),
    'read_deref_undeclared': _set(U3, DECLARE_READ_DEREF=False),
    'read_deref_carried_off': _set(U3, CARRY_READ_DEREF=False),
    'r19_refill_undeclared': _set(U3, DECLARE_R19_REFILL=False),
    # The eighteenth step's rules off (OBSERVED in the step's README section)
    'pmv_own_row_off': _set(SU, ODPF0_OWN_ROW=False),
    'pmv_own_mar1_stale': _set(SU, ODPF0_OWN_MAR1=False),
    'pmv_refo_free_undeclared': _set(U3, DECLARE_PMV_REFO_FREE=False),
    'pmv_refo_regs_undeclared': _set(U3, DECLARE_PMV_REFO=False),
    'pmv_refo_carried_off': _set(U3, CARRY_PMV_REFO=False),
    'adf3_0d95_off': lambda: PU.ADF3_WORDS.discard(0x0d95),
    'cancel_keep_mar2_off': lambda: PU.CANCEL_KEEP_MAR2_WORDS.discard(0x0dcf),
    'cancel_step_mar2': lambda: PU.CANCEL_STEP_MAR2_WORDS.add(0x0dcf),
    'sve_col_free_undeclared': _set(U3, COL_FREE_OPS=set()),
    'odpf2_other_off': _set(SU, ODPF2_OTHER_ENTRY=False),
    'odpf2_other_deref_off': _set(SU, ODPF2_OTHER_DEREF=False),
    'j1_cndf_297a_off': lambda: PU.J1_CNDF_WORDS.discard(0x297a),
    'badd_col_free_undeclared': _set(U3, COL_FREE_OPS={'set_vector_element'}),
    'col_free_whole_head_off': _set(U3, COL_FREE_WHOLE_HEAD=False),
    'wvn_form_off': lambda: SU.FORMS.pop('wait_vector_N'),
    'otherwise_suspend_off': _set(U3, OTHERWISE_SUSPENDS=False),
    'otherwise_label_off': lambda: SU.FORMS.update(otherwise=(None, None)),
    'deref_refx_off': lambda: PU.DEREF_RUN.discard('refx'),
    'smv_form_off': lambda: SU.FORMS.pop('set_marked_value'),
    'smv_cond_off': _set(SU, ODPF7_COND=None),
    'smv_cond_inverted': _set(SU, ODPF7_COND=False),
    'smv_mar1_off': _set(SU, ODPF7_MAR1_ARG=False),
    'jmpf8_cts_off': lambda: PU.JMPF8_CTS_WORDS.clear(),
    'long_em1_free_w_0e0b_off': lambda: PU.LONG_EM1_FREE_W_WORDS.discard(0x0e0b),
    'long_em1_free_w_3443_off': lambda: PU.LONG_EM1_FREE_W_WORDS.discard(0x3443),
    'sve_old_deref_undeclared': _set(U3, DECLARE_SVE_OLD_DEREF=False),
    'read_deref_kept_off': _set(U3, READ_DEREF_KEPT=False),
    # The nineteenth step's rules off (OBSERVED in the step's README section)
    'wait_value_form_off': lambda: SU.FORMS.pop('wait_value'),
    'j1_cndf_34db_off': lambda: PU.J1_CNDF_WORDS.discard(0x34db),
    'tdar_held_354a_off': lambda: PU.TDAR_HELD_WORDS.discard(0x354a),
    'alf_same_tag_poison': _set(PU, ALF_LATCHED=tuple(n for n in PU.ALF_LATCHED
                                                     if n != 'alf_same_tag')),
    'alf_same_tag_false': _set(PU, ALF_SAME_TAG_FALSE=True),
    'gv_atom_mrb_undeclared': _set(U3, DECLARE_GV_ATOM_MRB=False),
    'deref_reg_carried_off': _set(U3, CARRY_DEREF_REG=False),
    'smv_into_off': lambda: SU.ODPF7_TAGS_RUN.discard(0x00),
    'suspend_deref_carried_off': _set(U3, CARRY_SUSPEND_DEREF=False),
    'wmv_form_off': lambda: SU.FORMS.pop('write_marked_value'),
    # The twentieth step's rules off (OBSERVED in the step's README section)
    'mul_cnd1_off': lambda: PU.CND1_WORDS.discard(0x1d94),
    'mul_cnd1_borrow': lambda: PU.CND1_MODE.update({0x1d94: 'borrow'}),
    'mul_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(PU.MUL_SHIFT_WORDS),
    'mul_shl_1da5_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x1da5),
    'mul_jr_off': lambda: PU.RULES.update(multiway_jr=False),
    'mul_jr_plus1': lambda: PU.RULES.update(multiway_jr_add=1),
    'mul_jr_same_alu': lambda: PU.SPECIAL_DST_SAME_WORDS.add(0x1da2),
    'mul_jr_wrbf_off': lambda: PU.SPECIAL_DST_WRBF_WORDS.discard(0x1da2),
    'prio_formula_undeclared': _set(U3, DECLARE_PRIO_FORMULA=False),
    'prio_formula_shift11': _set(U3, PRIO_FORMULA=[11]),
    # pimm.py's old Y = X (its range 0..4096): with the declaration off
    # (2026-12-05) the 1131 compare catches it
    'prio_pimm_identity': _set(pimm, PRIO_HIGH=4096),
    # The twenty-first step's rules off (OBSERVED in the step's README section)
    'smv_refx_off': lambda: SU.ODPF7_TAGS_RUN.discard(0x07),
    'smv_cond_mrb_blind': _set(SU, ODPF7_COND_MRB_BLIND=True),
    'smv_refx_undeclared': _set(U3, DECLARE_SMV_REFX=False),
    # F1 close (2026-12-05; ref/pu/readme/u3e.md "F1 close"), OBSERVED:
    # pimm.py's put_list MRB on again (the old 'mrb'); its put_reused_structure
    # of a list MRB on again; put_list's other cell not paired; an ODSF 1
    # entry's MAR1 STALE again; collect_vector's push, the reused reference
    # cell's pairing and get_value's col_free undeclared
    'put_list_mrb_on': lambda: _pimm_put_list_mrb_on(),
    'reused_list_mrb_on': _set(pimm, REUSED_LIST_MRB_OFF=False),
    'fresh_same_unpaired': _set(U3, PAIR_FRESH_SAME=False),
    's_mar1_odsf1_off': _set(SU, S_MAR1_ODSF1=False),
    'collect_vector_undeclared': _set(U3, DECLARE_COLLECT_VECTOR=False),
    'reuse_cell_kept': _set(U3, REUSE_CELL=False),
    'gv_col_free_undeclared': lambda: U3.COL_FREE_OPS.discard('get_value'),
    # F3 family (C) (2026-12-05; ref/pu/readme/routine_check.md
    # "enqueue_goal_with_priority"), OBSERVED there: the decided fields of
    # 1142 each off or given F2's other candidates, and the compare's parts
    'egp_form_off': lambda: SU.FORMS.pop('enqueue_goal_with_priority'),
    'egp_mdr1_x': _set(SU, LABEL_MDR1_X=True),
    'egp_mdr2_stale': _set(SU, LABEL_MDR1_MDR2_EMO1=False),
    's2_imm_wrbf_off': lambda: PU.RULES.update(s2_imm_wrbf=False),
    'egp_yr_r19': lambda: _yr_4c5f(('R', 0x19)),
    'egp_yr_w0d': lambda: _yr_4c5f(('W', 0x0d)),
    'long_em1_free_w_4c60_off': lambda: PU.LONG_EM1_FREE_W_WORDS.discard(0x4c60),
    'egp_undeclared': _set(U3, EGP_DECLARE=False),
    'r16_no_prio': _set(U3, R16_COUNTS_PRIO=False),
    # F3 family (C) continued (2026-12-05; ref/pu/readme/u3e.md "U3e, F3
    # family (C) continued"), OBSERVED there: the slit arm's and the
    # switch's rules off, the shift amounts moved, pstr poked after 1142
    'slit_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(PU.SLIT_SHIFT_WORDS),
    'slit_shl_4cc5_f': lambda: PU.SHIFT_AMOUNT_OVERRIDE.update({0x4cc5: 0xf}),
    'end_pending_off': lambda: PU.END_PENDING_FRAMES.clear(),
    'slit_bit18': lambda: U3.STEP_POKES.append(_pstr_poke(1 << 18, 0)),
    'slit_bit21': lambda: U3.STEP_POKES.append(_pstr_poke(1 << 21, 0)),
    'slit_bit16_clear': lambda: U3.STEP_POKES.append(_pstr_poke(0, U3.PSTR_HIGH_PRIO)),
    'cell201_off': _set(U3, CELL_201_PROGS=set()),
    'proceed_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(PU.PROCEED_EVENT_SHIFT_WORDS),
    'proceed_shl_21fb_e': lambda: PU.SHIFT_AMOUNT_OVERRIDE.update({0x21fb: 0xe}),
    'mcf_reset_slit_off': lambda: PU.MCF_SUB_FLAGS.pop((0x02, 0x19)),
    'r16_below_off': _set(U3, R16_BELOW_CURRENT=False),
    # F3 family (C) continued past 1152 (2026-12-06; ref/pu/readme/u3e.md
    # "U3e, F3 family (C), past 1152"), OBSERVED there
    'sonv_deref_off': _set(SU, X_TDAR_DEREF=set()),
    'sonv_mar1_addr': _set(SU, X_TDAR_MAR1_PTR=False),
    'sonv_mrp_true': _set(SU, X_TDAR_FORCE={'MRP': True}),
    'sonv_col_true': _set(SU, X_TDAR_FORCE={'COL': True}),
    'ran_earlier_off': _set(U3, RAN_EARLIER=False),
    'ran_earlier_short': _set(U3, RAN_EARLIER_DROP=1),
    # PROBE 202 (2026-12-06; ref/pu/readme/u3e.md "U3e, F3 family (C), the
    # cell 202 probe"), OBSERVED there.  The separation (a probe step never
    # matched, never firmware order, its words apart):
    'probe_off': _set(U3, PROBE_PROGS=set()),
    'probe_as_matched': _set(U3, PROBE_LEAK='matched'),
    'probe_as_fw': _set(U3, PROBE_LEAK='fw'),
    'probe_words_counted': _set(U3, PROBE_LEAK='words'),
    # the probe's own checks (the boot goal kept, the 201 path, R16, the CSP
    # reading) and halt's arms
    'probe_bootrec_poke': _set(U3, PROBE_POKE=lambda p: p.mem.__setitem__(
        U3.BOOTREC + 12, (U3.COD, 0x203))),
    'probe_cell201_poke': _set(U3, PROBE_POKE=lambda p: p.mem.__setitem__(
        U3.SLICE_R04, (0x23, 0x70000000))),
    'probe_r16_poke': _set(U3, PROBE_POKE=lambda p: p.r.__setitem__(
        0x16, (p.r[0x16][0], p.r[0x16][1] + 1))),
    'probe_csp_start': lambda: U3.PROBE_CSP_ANSWER.update({0: 'cpu_halt, start'}),
    'halt_shl_off': lambda: PU.GSET_SHIFT_WORDS.difference_update(PU.HALT_SHIFT_WORDS),
    'halt_mdr1_stale': _set(U3, PROBE_HALT_MDR1=PU.STALE),
    'halt_mdr1_1000': _set(U3, PROBE_HALT_MDR1=(0, 0x1000)),
    'halt_trace_bit18': _set(U3, PROBE_HALT_MDR1=(0, 0x1000),
                             PROBE_PRE=lambda p: p.w.__setitem__(0x1f, (0, 1 << 18))),
    'halt_trace_bit18_shl_c': lambda: (
        _set(U3, PROBE_HALT_MDR1=(0, 0x1000),
             PROBE_PRE=lambda p: p.w.__setitem__(0x1f, (0, 1 << 18)))(),
        PU.SHIFT_AMOUNT_OVERRIDE.update({0x0ef5: 0xc})),
    'halt_interrupt': _set(U3, PROBE_PRE=lambda p: p.flags.__setitem__('interrupt', True)),
    'halt_pmpf': _set(U3, PROBE_PRE=lambda p: p.flags.__setitem__('PMPF', True)),
}


def _pstr_poke(set_bits, clear_bits):
    """pstr (W1f) poked once, after the first put_value that follows 1142's
    enqueue_goal_with_priority (1143; the harness's write, injections only)"""
    done = []

    def f(p, name):
        t, v = p.w.get(0x1f, (0, 0))
        if not done and SU.base(name) == 'put_value' and v & U3.PSTR_HIGH_PRIO:
            p.w[0x1f] = (t, (v | set_bits) & ~clear_bits)
            done.append(1)
    return f


def _yr_4c5f(reg):
    """4c5f's WRBF-set S2 select d read as reg (F2's candidates)"""
    PU.RULES['s2_imm_wrbf'] = False
    orig = PU.PU.sel_name

    def sel_name(self, x, sel):
        if self._upc == 0x4c5f and sel == 0xd and PU.bit(x, PU.mekbn.WRB_BIT):
            return reg
        return orig(self, x, sel)
    PU.PU.sel_name = sel_name


def _pimm_put_list_mrb_on():
    def put_list(self, pc, x, y, z, c16):
        a = self.alloc(2)
        self.sp = a
        self.reg[x] = (pimm.LIST + 1, a)
    pimm.Machine.i_put_list = put_list


SUPERSEDED = {
    # F1 close (2026-12-05): align_merger_mrb removed; the decided field
    # (put_list's MRB, the held 31d0 TGIF 2 EM1 04) is caught by
    # 'put_list_mrb_on' (pimm.py's MRB on again: FAIL at the first put_list)
    'merger_mrb_off': 'u3e_ipl.py put_list_mrb_on',
    # F1 close: pimm.py's reused list is MRB off as the firmware's, so no
    # set_* argument or enqueue_goal record holds a declared 'mrb' list
    # that pimm.py marks; same_carried's 'mrb' branch is no longer met by
    # the ipl run (inject_rediff vs fd0fdeae: not caught).  A pimm.py
    # reused list MRB on again is caught by 'reused_list_mrb_on' (FAIL 484)
    'same_carried_off': 'u3e_ipl.py reused_list_mrb_on, put_list_mrb_on',
    # 2026-12-05: pimm.py computes the firmware's priority formula, so
    # DECLARE_PRIO_FORMULA is off and these two have nothing to remove;
    # the plain 1131 compare (prio_pimm_identity) and ref/pimm/
    # ref_prio_min.py catch a wrong pimm.py formula instead
    'prio_formula_undeclared': 'u3e_ipl.py prio_pimm_identity; ref/pimm/ref_prio_min.py',
    'prio_formula_shift11': 'u3e_ipl.py prio_pimm_identity; ref/pimm/ref_prio_min.py',
}


def _merge_poke(k):
    """An injection's corruption of merge's firmware merger, made after
    the held run and before the compare (u3_goals.STEP_POKES): record
    word k (+ 1 to its value; 5 a stray write past the record), or the
    input cell's tag MGHOK -> HOOKo ('hook')."""
    def f(p, name):
        if SU.base(name) != 'merge':
            return
        c = p.an[p.ir_field('y')][1]
        r = p.mem[c][1]
        if k == 'hook':
            p.mem[c] = (0x0a, r)
        elif k == 5:
            p.mem[r + 5] = (0, 0)
        else:
            w = p.mem[r + k]
            p.mem[r + k] = (w[0], w[1] + 1)
    return f


def _nv_poke(kind):
    """An injection's corruption of new_vector's firmware vector, made
    after the held run and before the compare (u3_goals.STEP_POKES)."""
    def f(p, name):
        if SU.base(name) != 'new_vector':
            return
        h = p.an[p.ir_field('y')][1]
        b, n = p.mem[h][1], p.mem[h + 1][1]
        if kind == 'body':
            p.mem[b + 5] = (0, 1)
        elif kind == 'size1':
            p.mem[h + 1] = (0, n - 1)
        elif kind == 'size2':
            p.mem[h + 2] = (0, n - 1)
        elif kind == 'header':
            p.mem[h] = (p.mem[h][0], b + 1)
        elif kind == 'stray':
            p.mem[b + n + 1] = (0, 0)
    return f


def end_word_case():
    """U2.END_WORD_R04's other half, a side case (U3e fifth step): the
    held put_constant routine (31ca-31cc: XR := R04; ...; R04 := XR + 2 in
    the END word) run from its decode entry with the A stage's R04 =
    {COD, pc + 1}, against pimm.py's i_put_constant (two cells: next
    instruction pc + 2), through U2.compare_next_pc.  Since the fourteenth
    step A1 is compared too: 31ca takes the constant, the second cell, from
    the S2 bus (pu.RULES['sc2_dpt_ir']); before, MDR1 / R02 were given
    (OURS) and only R04 was compared.  Returns a list of failures."""
    import mekbn
    fw = mekbn.Firmware()
    idx, start, imm = fw.kl1_entries()['put_constant']
    op, pc, load = idx & 0xff, 0x500, 0
    m = pimm.Machine()
    m.cells = {pc: (0x23, op << 24 | 1 << 16), pc + 1: (pimm.INT, 7)}
    want = m.i_put_constant(pc, 1, 0, 0, 0) or pc + 1
    p = PU.PU(fw)
    check_pu.seed_lists(p, U3.U2.NFREE)
    p.ir, p.pc = m.cells[pc], pc
    p.r[U3.R_PC] = (U3.COD, pc + 1)
    r04_0 = p.r[U3.R_PC]
    # U3e fourteenth step: the constant is the instruction's second cell,
    # which 31ca takes from the S2 bus itself (pu.RULES['sc2_dpt_ir']); the
    # code cells are in the firmware's memory, as the ipl run's are.  Before
    # it, R02 and MDR1 were given (OURS) and A[x] was not compared.
    p.mem[pc], p.mem[pc + 1] = m.cells[pc], m.cells[pc + 1]
    try:
        n = p.run(start)
    except PU.Unmodelled as e:
        return ['put_constant side case: STOP %s' % e]
    m.load = load                             # compare_next_pc: addresses are m.load + pc
    fails = U3.U2.compare_next_pc(p, m, pc, {'next_pc': want}, 'put_constant', r04_0)
    if p.an.get(1) != m.reg[1]:
        fails.append('A1: firmware %s, pimm.py %s' % (fmt_w(p.an.get(1)), fmt_w(m.reg[1])))
    return ['put_constant side case (%d words, %s): %s' % (n, ' '.join('%04x' % u for u, _ in
                                                                     p.trace), f) for f in fails]


def fail_key(f):
    """A pinned FAIL as (instruction, pc, name, [summary]): the list of
    differences by its length and digest (165's has about 2,000 lines)."""
    import hashlib
    lines = list(f[3])
    return (f[0], f[1], f[2], ['%d differences, sha1 %s'
                               % (len(lines), hashlib.sha1('\n'.join(lines).encode()).hexdigest()[:12])])


def main(argv):
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT[name]()
        print('injected: %s' % name)
    rc = run_ipl(argv, IPL_PINNED, 'u3e ipl', side_case=True)
    if OLD_ORDER[0]:
        full = 'ipl' in U3.START_FULL_PROGS
        U3.START_FULL_PROGS.discard('ipl')
        try:
            rc |= run_ipl(argv, IPL_OLD_ORDER_PINNED,
                          'u3e ipl, old boot (START 20a8-20c0 skipped, OURS order)')
        finally:
            if full:
                U3.START_FULL_PROGS.add('ipl')
    return rc


def run_ipl(argv, ipl_pinned, name, side_case=False):
    import contextlib
    import io
    buf = io.StringIO()
    if VECTOR_LIMIT[0] is not None:
        U3.PARAM_OURS[VECTOR_LIMIT_N] = VECTOR_LIMIT[0]
    for k, v in zip(ATOM_SUPPLY_N, ATOM_SUPPLY):
        if v is not None:
            U3.PARAM_OURS[k] = v
    try:
        with contextlib.redirect_stdout(buf):
            out, n = U3.run('-v' in argv, prog='ipl')
    finally:
        U3.PARAM_OURS.pop(VECTOR_LIMIT_N, None)
        for k in ATOM_SUPPLY_N:
            U3.PARAM_OURS.pop(k, None)
    pinned = out['fail'] and IPL_FAIL and fail_key(out['fail']) == IPL_FAIL
    for ln in buf.getvalue().splitlines():
        # the pinned difference is not a failure of this check (suite_verdict
        # counts every FAIL line): printed as 'diff' when it is IPL_FAIL
        if pinned and ln.startswith('FAIL %2d ' % IPL_FAIL[0]):
            ln = 'diff' + ln[4:] + '  (as pinned)'
        print(ln)
    got = dict(steps=n, matched=out['matched'], words=out['words'],
               stop=out['stop'] and '%d %s %s' % (out['stop'][0], out['stop'][2],
                                                  ':'.join(out['stop'][3].split(':')[:2])),
               fw=tuple(out.get('fw_kinds', ())),
               ran=tuple(r for _k, _pc, r in out.get('ran_earlier_steps', ())))
    pr = out.get('probe') or {}
    got.update(probe=tuple(pr.get('steps', ())), probe_words=pr.get('words'),
               probe_stop=pr.get('stop'))
    # probe_separate: a probe step is never a matched or firmware-order step
    # (only pimm.py's steps, k < n, are matched; FW_RAN is fw_segment's)
    sep = [] if not pr.get('fail') else ['probe FAIL: %s' % '; '.join(pr['fail'])]
    if any(kk >= n for kk, _b, _p in out['ok_steps']) or out['matched'] != len(out['ok_steps']):
        sep.append('a step past pimm.py\'s %d counted as matched' % n)
    if any(f['k'] >= n for f in U3.FW_RAN):
        sep.append('a step past pimm.py\'s %d counted as firmware order' % n)
    print('%s  probe_separate: %d probe step(s) kept apart from the %d matched%s'
          % ('FAIL' if sep else 'ok  ', len(pr.get('steps', ())), out['matched'],
             ': ' + '; '.join(sep) if sep else ''))
    fail = out['fail'] and fail_key(out['fail'])
    # the firmware's heap stays below pimm.py's (PIMM_HEAP): R1f, its top
    r1f = out['pu'].r.get(0x1f)
    heap_ok = bool(r1f) and not PU.is_stale(r1f) and r1f[1] < 0xe0000000 + PIMM_HEAP[0]
    print('%s  firmware heap: ihp %s, R1f at the end %s, below pimm.py\'s heap e%07x'
          % ('ok  ' if heap_ok else 'FAIL', fmt_w(out['pu'].mem.get(U3.U2.param_hp())),
             fmt_w(r1f), PIMM_HEAP[0]))
    side = end_word_case() if side_case else []
    if side_case:
        print('%s  END_WORD_R04 side case: put_constant 31ca-31cc, R04 = pc + 3 = next + 1%s'
              % ('FAIL' if side else 'ok  ', ': ' + '; '.join(side) if side else ''))
    ok = got == ipl_pinned and fail == IPL_FAIL and not side and heap_ok and not sep
    print('%s: %d of %d instructions matched, %d held microinstructions, stop %s,'
          ' fail in %s; PROBE 202 (not matched): %d step(s), %d words, %s: %s'
          % (name, got['matched'], n, got['words'], got['stop'], fail and fail[0],
             len(got['probe']), got['probe_words'] or 0, got['probe_stop'], 'PASS' if ok else
             'FAIL (pinned %s, %s; got %s, %s)' % (ipl_pinned, IPL_FAIL, got, fail)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
