#!/usr/bin/env python3
"""F4 third milestone (docs/pu_fast_plan.md F4, decision 1): segmented
counted runs along the census route to "Shell>>".

Each segment starts the held words (ref/pu) and pimf at one goal start
on pimm.py's census route (census_shell/route.py: held ipl:boot0/0, the
device attached, as boot0_shell.py), from a state PROJECTED from
pimm.py's, and runs f4_count's counted loop (every boundary compared,
nothing masked) until its first stop.

    python3 ref/pu/f4_count.py --segments [--jobs J] [--out DIR] [--limit L] START...
    python3 ref/pu/f4_count.py --segments-check     the pinned segments (SEG_PINNED) and the gate
    pypy3   ref/pu/f4_segments.py --sweep DIR [--jobs 3]   the sweep (sweep_starts()), one JSON per segment
    pypy3   ref/pu/f4_segments.py --sweep DIR --distinct N   also the first goal start of each of
                                                            N distinct goal codes
    python3 ref/pu/f4_segments.py --rank DIR [TSV] [--mode spread|distinct]   the ranked stop list

A START is a census instruction index; the segment begins at the first
goal start (pimm.py's reduce(), a goal taken off its queue) at or after
it whose code is not a pimm.py stub cell.

EVERY SEGMENT IS MODEL-STARTED FROM pimm.py's STATE (plan decision 1),
never from the firmware-order side: pimf cannot reach past boot0's 257
on its own, and pimm.py's order already departs from the firmware's at
102 (f4.md, second milestone), at 374 (pimm.py's suspension stubs) and
at 61,911 (priority, decision 4).  So a segment's start says where
pimm.py's run was, not where the firmware's would be.

THE PROJECTION (pimm.py's state -> the firmware's; OURS, every row):
  memory   pimm.py's cells for the image (e0000000 .. + the image's
           length) and its heap (e0008000 .. hp), as they stand; the
           firmware's own boot cells (f4_count.start's: the parameter
           area, R19/R1a's lists, the boot records and sized blocks at
           e0004780 .., peno) everywhere else.  pimm.py's stub cells
           (e000477c ..) are NOT laid: the firmware's boot cells are
           there, and a pc reaching that range stops the segment
           ('start: pimm.py stub').
  goals    each ready goal (pimm.py's pick order: the merger list, then
           rq) is written as a firmware 16-cell record (u2_append's
           layout, pimf.dispatch: {GOAL, n}, the arguments in 1.., {COD,
           code} in 12, R12 in 13, R13 in 14, the link in 15) in a block
           past pimm.py's heap, linked into R14 above the boot's idle
           goal (e0004790).  A goal of arity > 11, or of a stub's code,
           is not projected: the chain ends there in cells left
           unwritten (loud).
  hooks    a variable pimm.py hooks with exactly one suspended goal :=
           {HOOK, that goal's record} (pimf.suspend's form, record cell
           15 nil).  With 2 or more (F4 fifth milestone, the held
           suspend's chain 1c73-1c86): the records chained through cell
           15 from the oldest, each link {HOOKx, ..}, the variable :=
           {HOOKx, the newest} (OURS: every noting taken as through a
           REFx).  Unless one of its goals is hooked on another variable
           too (the held two-noting MHOOK form 1d20, not modelled): left
           UNWRITTEN, counted in proj['dup'].  None left suspended: the
           variable := {UNDF, 0}.  PROJ_INJECT multi_hook_absent,
           multi_hook_reverse, nohook_absent, multi_hook_dup_ok; which
           are discriminated: PROJ_INJECT below.
  R file   the boot's (f4_count.start), with R10 := a fresh record
           holding the current goal (as dispatch takes it), R14 := the
           projected ready chain, R03 / R06 as dispatch sets them
           (arity - 3 as a GOAL word, max(arity, 2)), R16 := 2 + the
           ready and suspended goals projected (ccc, OURS: no reading of
           R16's count past the boot), R1f := past the projected block.
           R12 (priority 0), R13 (the one foster parent), R15, R19, R1a,
           R1b and (10 : n) stay the boot's: one shoen, one priority.
  A file   pimm.py's registers A0 .. (the goal's arguments as pimm.py
           loaded them; registers past 15 only where pimm.py's are not
           {INT, 0}).
  W1f, istr, the flags: the boot's (zero, no event pending).
  W1b      STALE (MC-F4 2027-01-01; a scratch register an earlier routine
           set; injection w1b_stale_off).
What pimm.py holds in its own form (marked pointers, its suspension
stubs, its shoen records, the atom counter) is laid as it stands.

THE STOPS are classified:
  GAP         pimf or ref/pu cannot go on (no routine / form, an arm or
              a word not run, a table never written): the work list,
              ranked by `--rank`;
  DIFF        pimf and the held words disagree at a boundary.  From a
              projected state this is weaker evidence than a carried
              DIFF (the projection may be the cause); reported, ranked
              apart;
  START-LIMIT the projection's own limit: a cell the projection left
              unwritten (pimm.py's heap is laid whole, so: a multi-goal
              hook, an unprojected goal), a pimm.py stub reached, the
              idle goal reached (the ready chain drained), the
              instruction limit.  Counted, not ranked.
"""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'census_shell'))
sys.path.insert(0, HERE)
import f4_count as F  # noqa: E402
import route as R  # noqa: E402

pimm = F.pimm
ST = F.ST
RU = F.RU
M32 = 0xffffffff
LOAD = 0xe0000000
IDLE_REC = 0xe0004790           # the boot's idle goal record (R14 at the start; code cell 202)
SEG_LIMIT = 20000               # instructions per segment (a START-LIMIT past it)

# The pinned segments (--segments-check, OBSERVED 2026-12-09): start ->
# (goal-start index, matched, class, who, kind).  The early ones are
# inside the carried run's reach (0..101, where pimf's order is
# pimm.py's), so the gate compares their pc sequences with it.
# F4 thirty-third milestone (OBSERVED 2026-12-19): 0, 60, 185, 1282 and 2000
# +103, the carried run's own change (PARAM_A0, the scheduling correction);
# 455 (440 GAP get_bound_value before) to a cell never written, 942 (62) and
# 985 (20) past get_bound_value to a put_reused_structure copy not run
SEG_PINNED = {
    0: (0, 2133, 'START-LIMIT', 'idle', 'execute'),      # = the carried run (gate); F4 nineteenth (decision 27): new_atom's 24b get_value + 24c proceed, +3 (was 2027); decision 19 (F4 16th): 202 laid as the idle goal, the stop 'idle' (was 'pimf', '?'); decision 18: 2d2 / 213 laid, to the boot goal record's code cell 202, never written (a START cell: START-LIMIT; was 1947 GAP 2d2); 15th: the seven packets, allow, the child foster parent switch, to the deferred new_atom goal's unlaid 2d2 (was 1878 proceed); 14th: decision 17's apply at 2f1, to the packet arm with seven packets (was 1680 2f1); 13th: %supply_resource, the resumed apply goal's cell 2f1 (unlaid, decision 15) (was 1679 proceed); 12th: the packet event arm and add_shoen_resource, to the %supply_resource packet (was 1592 proceed); 11th: decision 8 applied, new_atom's deferred goal, boot0's create_shoen and start_shoen, to the packet event (was 896 new_atom); 10th: get_value var-var / hook-var, to the first new_atom's slow arm (was 378 get_value); 9th: the FEP command (was 377 scsi_command); 7th: the slit event's arms, code 210 run, put_vector (was 266 enqueue_goal)
    60: (74, 2059, 'START-LIMIT', 'idle', 'execute'),  # = the carried run from 74 (gate; F4 nineteenth (decision 27): +3, was 1953; decision 19: stop 'idle', was 'pimf', '?'; decision 18: to 202, was 1873 GAP 2d2; 15th was 1804 proceed, now 2d2; 14th was 1606 2f1, the merge's refill R03 on the way; 13th was 1605 proceed; 12th was 1518 proceed; 11th was 822 new_atom; 10th was 304 get_value; 9th was 303 scsi_command; 7th, was 192 enqueue_goal)
    300: (366, 5, 'START-LIMIT', 'pimf', 'otherwise'),      # past suspend on a REFx variable (4th)
    942: (942, 238, 'GAP', 'pimf', 'put_reused_structure'),       # the two-noting suspend, read_eagerly's walk (6th): boot0's stop
    1282: (1282, 3225, 'START-LIMIT', 'idle', 'execute'),  # F4 twenty-third: unchanged, after 34a1's shared walk (rv_shared_jmpf8) made the command vector a VECTx: scsi_command on a VECTx (not freed, scsi_cmd_vectx_off), its copy only for data in (scsi_copy_out_too), get_value's REFx var-var / hook-var rows (gv_vv_xrefx_off, gv_xrefx_hook_var_off), the merger output on a HOOKx (merger_out_hookx_off), rv_shared's 1c end; F4 twenty-second: get_nil's merger through two REFo, execute_external's crr - 2 keeping an INTo crr's tag (eex_crr_goal); to the idle goal (was (1282, 3102, .., 'pimf', 'get_nil'));   # F4 twenty-first: 610b (JMPF 8 / CNDF 1, word-scoped) and pimf's copy of the MRB-on Data string, get_integer's chain of two to a hooked variable; stop get_nil on a merger through two REFo (was (1282, 1475, .., 'ref/pu', 'scsi_command'));  # F4 nineteenth: string_operation's f_CopyStringMRB copy (pimf f4.py, 'so_copy_off'), to scsi_command's own MRB-on string copy, whose loop 610b (CNDF 1, JMPF 8 on its own word) is not decided (was (1282, 1135, .., 'string_operation')); F4 eighteenth (decision 25): new_string suspends, the woken D-code string_operation at 240 meets S1 with its MRB on (was (1282, 749, .., 'new_string'));   # F4 seventeenth: past collect_vector's long arm (was (1282, 101, .., 'collect_vector')); through collect_value / wait arms (4th)
    2000: (2023, 2485, 'START-LIMIT', 'idle', 'execute'),  # F4 twenty-third: as 1282 (unchanged); F4 twenty-second: as 1282 (was (2023, 2362, .., 'pimf', 'get_nil'));   # F4 twenty-first: as 1282 (was (2023, 735, .., 'ref/pu', 'scsi_command'));   # F4 nineteenth: the copy, then 610b as 1282 (was (2023, 395, .., 'string_operation')); F4 eighteenth (decision 25): new_string and string_operation suspend, read_variable's REFx-to-STRGx arm (structs, 'read_refx_strg_off'), to the D-code 240's S1 with its MRB on (was (2023, 9, .., 'new_string'): operand a chain)
    2980: (2980, 402, 'GAP', 'pimf', 'wait_nil'),  # F4 twenty-first (decision 31): past b_add's suspension, stop wait_nil on a REFx (was (2980, 270, .., 'b_add'));         # past 3de7 (6th: the root's foster parent = R13); 20th: new_vector suspends (decision 25), put_marked_variable, stop b_add on a REFx (the boot/0 stop's shape) (was 267, new_vector)
    21088: (21088, 20000, 'START-LIMIT', 'start', '-'),  # F4 twenty-first: past new_string (the sized refills), to the segment limit (was (21088, 6991, 'GAP', 'pimf', 'new_string'));      # the marked moves (5th), 6991 on
    516267: (516267, 20000, 'START-LIMIT', 'start', '-'),  # F4 twenty-third: collect_value of a long vector (cval_long), to the segment limit (was (516267, 2233, 'GAP', 'pimf', 'collect_value')); F4 twenty-first: past b_add (decision 31), read_variable's REFx to a REFo; stop collect_value of a long vector (was (516267, 765, .., 'b_add'));          # get_value's REFo free (5th; was 79 DIFF)
    985: (985, 196, 'GAP', 'pimf', 'put_reused_structure'),       # a hooked variable, no goal: unbound (5th)
    17429: (17429, 526, 'GAP', 'pimf', 'string_operation'),  # MC-F4 (2026-12-30): write_marked_value on a REFx to an INTo, decision 32's other row (f4_count odpf0_refx_wmv_into); to string_operation's element 07 (the suspension) (was (17429, 33, .., 'ref/pu', 'write_marked_value'));  # no goal hooked; execute resets SUSPF (5th)
    67565: (67565, 20000, 'START-LIMIT', 'start', '-'),  # F4 twenty-second: S_OTHER_ROW_MRP (sona_direct_mrp) carries 2442; to the segment limit (was (67565, 74, .., 'ref/pu', 'switch_on_non_atom')); the MAR2 free (5th; was DIFF R19 b4)
    30000: (30514, 20000, 'START-LIMIT', 'start', '-'),  # F4 twenty-first: past new_string, to the segment limit (was (30514, 7145, 'GAP', 'pimf', 'new_string'));      # past switch_on_constant's else (4th), the marked moves (5th)
    69924: (69924, 20000, 'START-LIMIT', 'start', '-'),  # F4 twenty-second: switch_on_non_vector's REFo to an atomic value (sonv_refo_atomic); to the segment limit (was (69924, 110, .., 'pimf', 'switch_on_non_vector')); past get_atom (5th)
    100: (104, 17, 'GAP', 'pimf', 'put_reused_structure'),  # past switch_on_non_vector (4th), the MHOOK projection (6th)
    61000: (61113, 882, 'GAP', 'pimf', 'put_reused_structure'),  # F4 twenty-eighth: was (61113, 798, 'GAP', 'pimf', 'set_marked_value') (OBSERVED: set_marked_value's REFx arms); the atom supply (decision 8): 11th, the deferred goal (was 141 new_atom); 10th, pimf stops on (10 : 68) {INT, 0} (was ref/pu 4e8a)
    233500: (233586, 31, 'GAP', 'pimf', 'put_reused_structure'),  # past wait_vector_N on a REF (4th), write_marked_value (5th), MHOOK (6th)
    185: (185, 1951, 'START-LIMIT', 'idle', 'execute'),  # F4 nineteenth (decision 27): +3 (was 1845); decision 19: stop 'idle' (was 'pimf', '?'); decision 18: to 202, was 1765 GAP 2d2; 15th: was 1696 proceed, now 2d2; 14th: was 1498 2f1; 13th: was 1497 proceed (2f1); 12th: was 1410 proceed; 11th: was 714 new_atom; 10th: was 196 get_value; 9th: was 195 scsi_command; through the MHOOK projection (6th; was 18), the slit arms (7th; was 84)
    455: (455, 484, 'START-LIMIT', 'pimf', 'proceed'),      # F4 nineteenth: new_string's 4001-cell record off the heap top (vector.py, 'copy_4001_top_off'; was (455, 119, .., 'new_string')); through the MHOOK projection (6th; was 12)
    60000: (60013, 217, 'GAP', 'pimf', 'wait_nil'),  # F4 twenty-first: +1 (wait_nil's REFo-to-nil arm), stop wait_nil on a REFx (was 216);         # through the MHOOK projection (6th; was 50)
    3353: (3353, 27, 'GAP', 'pimf', 'wait_nil'),            # F4 seventeenth: the merger output's MHOOK arm (was (3353, 12, .., 'get_bound_value')); a merger output hooked (multi_hook_dup_ok's)
}
# The sweep's result (pypy3 ref/pu/f4_segments.py --sweep DIR --distinct 3000,
# then --rank DIR TSV --mode spread / distinct; OBSERVED 2026-12-08 on
# the fifth milestone's code, 492 s wall, the route run dry; the fourth
# milestone's: spread 195 / 77 GAP / 77 DIFF / 41 START-LIMIT / 43,999,
# distinct 1,028 / 160 / 313 / 26,148 matched, 182 rows; the fifth's:
# spread 116 / 30 / 49 / 155,176, distinct 971 / 188 / 342 / 48,636, 185
# rows; the sixth's with decision 11: spread 195 / 129 / 62 / 4 / 156,595,
# distinct 1,177 / 221 / 103 / 70,938, 205 rows; this, the seventh's,
# OBSERVED 2026-12-09, 367 s wall at --jobs 8): 'spread' = the
# 201 starts of sweep_starts() (195 goal starts); 'distinct' = the first
# goal start of every goal code the route starts (1501: all of them)
# The twelfth milestone's (OBSERVED 2026-12-10, 387 s wall at --jobs 8; the eleventh's were spread 165,259 and distinct 106,652 matched, the rest the same;
# the tenth's were spread 195 / 128 / 63 / 4 / 157,489, distinct 1,100 /
# 283 / 118 / 101,360, 213 rows; before that the seventh's spread 195 /
# 129 / 62 / 4 / 156,718, distinct 1,151 / 239 / 111 / 89,213, 209 rows):
# The thirteenth milestone's (OBSERVED 2026-12-10, 526 s wall at --jobs 8):
# the twelfth's but matched spread 165,346 -> 165,347, distinct 107,252 ->
# 107,259 (the segments on the boot0 path each one further, to 2f1).
# The fourteenth milestone's (OBSERVED 2026-12-10, 943 s wall at --jobs 8,
# a loaded machine): spread matched 165,347 -> 165,545, distinct GAP 1,097
# -> 1,096, DIFF 286 -> 283, START-LIMIT 118 -> 122, matched 107,259 ->
# 113,816, rows 214 -> 211; the tops unchanged.
# The fifteenth milestone's (OBSERVED 2026-12-10, 398 s wall at --jobs 8):
# spread matched 165,545 -> 165,614, distinct 113,816 -> 114,092 (the
# segments on the boot0 path each run past the seven packets, to 2d2); the
# counts, rows and tops unchanged.
# Owner decision 18 (OBSERVED 2026-12-10, 955 s wall at --jobs 8, a loaded
# machine): spread GAP 128 -> 127, START-LIMIT 4 -> 5 (the carried run's
# segment now ends at the idle goal's cell 202), matched 165,614 ->
# 165,694; distinct GAP 1,096 -> 1,092, START-LIMIT 122 -> 126, matched
# 114,092 -> 114,412, rows 211 -> 210; DIFF and the tops unchanged.
SWEEP_PINNED = {'segments': 195, 'GAP': 127, 'DIFF': 63, 'START-LIMIT': 5, 'matched': 165694,
                'top': ('switch_on_non_atom: a REFx to a value, not run', 26),
                'distinct': 1501, 'd_GAP': 1092, 'd_DIFF': 283, 'd_START-LIMIT': 126,
                'd_matched': 114412, 'd_rows': 210,
                'd_top': ('switch_on_non_atom: 2442 CNDF 7 EM1 1e, flag MRP', 44)}
GATE_END = 102                  # the carried run's pcs equal pimm.py's below this (f4.md)
INJECTED = set()
# --segments-injections: each breaks one projected field; the pinned
# segments (by start) that must then FAIL (OBSERVED 2026-12-08; re-run 2026-12-09)
PROJ_INJECT = {
    'args_shift': (60, 100, 185, 455, 942, 985, 1282, 2000, 2980, 3353, 17429, 21088, 30000, 60000, 61000, 67565, 69924, 233500, 516267),  # A[i] := pimm.py's A[i + 1] (60 added, F4 seventh: it now runs 74 -> 303)  # 22nd: + 67565 (the segments run further)
    'r15_int': (),   # crr keeps the boot's INT tag; 14th: proceed keeps crr's tag too (held, the proceed at 212), so no pinned segment differs any more: NOT caught (was 455, 2980, 60000); 12th: execute keeps crr's tag (held, boot/0 63), so the segments that met it only at execute no longer differ (was 100, 185, 455, 942, 2980, 17429, 21088, 30000, 60000, 61000, 67565, 69924)
    'no_ready': (60, 100, 185, 300, 455, 942, 985, 1282, 2000, 2980, 60000, 61000, 67565, 69924, 233500, 516267),  # 18th: + 2000; 10th: + 60, 185 (they reach further)  # 23rd: was (60, 100, 185, 300, 942, 1282, 2000, 2980, 60000, 61000, 67565, 69924, 233500) (OBSERVED: the segments run further after 34a1's reading)
     # no ready chain: the idle goal reached
    'free_heads_swap': (0, 60, 185, 455, 1282, 2980, 17429, 21088, 30000, 60000, 61000, 67565, 69924),  # MC-F4 2026-12-30: + 17429 (it runs further: odpf0_refx_wmv_into)   # F4 twenty-second: free_tags_boot's reachable replacement (the projected R19 / R1a heads exchanged)  # OBSERVED 22nd  # 23rd: was (0, 60, 185, 1282, 2980, 21088, 30000, 60000, 61000, 67565, 69924) (OBSERVED: the segments run further after 34a1's reading)
    'eex_crr_goal': (1282, 2000),   # F4 twenty-second: execute_external's crr - 2 forces GOAL again (pimf)
    # F4 twenty-third milestone: the segment-only arms past 34a1's shared walk
    'wint_refo_intx_off': (942, 985),
    'soni_refx_ptr_off': (942, 985, 61000),   # F4 twenty-eighth: + 61000 (OBSERVED: segment 61000 runs further)
    'soni_refo_intx_off': (67565, 69924),
    'bo_refo_mrb_on_off': (67565, 69924),
    'nstr_adf3_0dc4': (67565, 69924),
    'scsi_cmd_vectx_off': (1282, 2000),
    'scsi_copy_out_too': (1282, 2000),
    'gv_vv_xrefx_off': (1282, 2000),
    'gv_xrefx_hook_var_off': (1282, 2000),
    'merger_out_hookx_off': (1282, 2000),
    'rv_shared_1c_off': (1282, 2000),
    'free_tags_boot': (),    # 18th: + 2000          # R19 / R1a keep the boot's REFo tag  # 21st: NOT caught (was (1282, 2000, 61000, 69924)); the likely cause, not isolated: pimf now stamps the R19 / R1a heads VECT0x as the held words do (collect_list 30a8, wait_nil 3981, collect_value 3075), so the projected tag no longer shows.  22nd: ISOLATED (OBSERVED): with pimf's collect_list 30a8 stamp off (pimf clist_stamp_off) it is caught again at all four (1282 +11, 2023 +26, 61113 +24, 69924 +50, DIFF at collect_list); the other two stamps off (cval_head_stamp_off, wait_nil_refo_off) do not bring it back.  Every pinned segment meets collect_list before any word reads R1a's tag, and pimf and the held words then write the same word, so the tag is unobservable here; free_heads_swap replaces it
    # pimf's REFx arms (guards.refx_value, F4 third milestone)
    'refx_mrb_off': (185, 455, 1282, 2000, 17429, 21088, 30000, 61000, 67565, 69924, 233500, 516267),  # MC-F4 2026-12-30: + 17429 (it runs further: odpf0_refx_wmv_into)   # 19th: + 1282, 2000 (they run past the copy / the 4001-cell record);          # the arms raise again (wait, switch_on_non_list)  # 22nd: + 69924 (the segments run further)   # F4 twenty-eighth: + 61000 (OBSERVED: segment 61000 runs further)
    'refx_mrb_keep': (185, 455, 1282, 2000, 17429, 61000, 67565, 69924, 233500, 516267),  # MC-F4 2026-12-30: + 17429 (it runs further: odpf0_refx_wmv_into)   # 19th: + 1282, 2000 (they run past the copy / the 4001-cell record);                      # A[x] := the value, its MRB not set  # 22nd: + 69924 (the segments run further)  # 23rd: was (185, 455, 1282, 2000, 67565, 69924, 233500) (OBSERVED: the segments run further after 34a1's reading)   # F4 twenty-eighth: + 61000 (OBSERVED: segment 61000 runs further)
    # F4 fourth milestone (each arm's own cases: ref/pu/f4_arms.py)
    'wait_ref_off': (0, 60, 185, 942, 985, 2980, 17429, 61000, 67565, 69924, 233500, 516267),  # 10th: + 0, 60, 185  # 22nd: + 67565, 69924 (the segments run further)   # F4 twenty-eighth: + 61000 (OBSERVED: segment 61000 runs further)
                          # the guards raise on a REF again
    'soc_else_off': (21088, 30000, 67565, 69924),                  # switch_on_constant's else arm raises again  # 22nd: + 67565, 69924 (the segments run further)
    'kept_free': (0, 60, 185, 1282, 2000, 2980, 60000),  # 10th: + 0, 60, 185  # 21st: was (0, 60, 185, 2980, 60000) (the segments run further)
                               # an MRB-on value freed through a REFo
    'suspend_refx_off': (185, 300, 942, 985, 1282, 2000, 2980, 3353, 67565, 69924),            # 17th: + 3353 (the segment runs past the merger's MHOOK arm)                      # suspend raises on a REFx variable again  # 21st: was (300, 3353) (the segments run further)  # 23rd: was (300, 1282, 2000, 2980, 3353) (OBSERVED: the segments run further after 34a1's reading)
    'suspend_refx_hooko': (185, 300, 942, 985, 1282, 2000, 2980, 3353, 67565, 69924),          # 17th: + 3353                    # the hook word without the REFx's MRB  # 21st: was (300, 3353) (the segments run further)  # 23rd: was (300, 1282, 2000, 2980, 3353) (OBSERVED: the segments run further after 34a1's reading)
    # F4 fifth milestone, the hook projection (OBSERVED 2026-12-08)
    'nohook_absent': (985, 17429),                   # a hooked variable with no goal left: unwritten
    'multi_hook_dup_ok': (1282, 2000, 2980, 3353),                    # the MHOOK form off: a record per variable (6th)  # 21st: was (3353,) (the segments run further)  # 22nd: + 1282, 2000 (the segments run further)
    # F4 sixth milestone: the MHOOK projection.  NOT discriminated by the
    # pinned segments (none reads a variable two goals wait on, nor a
    # ring's order).  Over the whole sweep (OBSERVED 2026-12-09, f4.md
    # sixth milestone): multi_hook_absent moves 82 segments, multi_hook_reverse
    # 35, all past instruction 200,000,000; proj_ring_reverse none
    'multi_hook_absent': (),
    'multi_hook_reverse': (),
    'proj_ring_reverse': (),
    'proj_single_back_off': (),                      # 1c8d's back pointer: f4_arms only
    'notes_stale_keep': (),                          # a reused record address: not seen in the sweep
    'fp_root_keep': (185, 942, 985, 1282, 2000, 2980, 3353, 17429, 60000),  # MC-F4 2026-12-30: + 17429 (it runs further: odpf0_refx_wmv_into)   # 19th: + 2000 (they run past the copy / the 4001-cell record);   # 17th: + 1282, 3353                   # {FPREC, 0} not taken as R13: 3de7 again
    'fp_child_keep': (),                             # a child shoen's {FPREC, s} kept: the sweep's 3de7 rows (not in the pinned segments)
    # pimf's MHOOK arms (each also in f4_arms.py)
    'suspend_stack_off': (0, 60, 185, 455, 942, 985, 1282, 2000),   # 19th: + 455 (they run past the copy / the 4001-cell record);          # 11th: + 0, 60, 185 (they run past 942's shape)  # 21st: was (0, 60, 185, 455, 942) (the segments run further)
    'mhook_wake_off': (0, 60, 185, 942, 985, 1282, 2000, 2980, 3353, 61000),     # 17th: + 3353;     # 12th: + 0, 60, 185 (past the packet arm)  # 21st: was (0, 60, 185, 942, 3353) (the segments run further)   # F4 twenty-eighth: + 61000 (OBSERVED: segment 61000 runs further)
    'mhook_unlink_off': (0, 60, 185, 942, 985, 1282, 2000, 2980, 3353, 61000),   # 17th: + 3353;   # 12th: + 0, 60, 185  # 21st: was (0, 60, 185, 942, 3353) (the segments run further)   # F4 twenty-eighth: + 61000 (OBSERVED: segment 61000 runs further)
    'mhook_free_off': (0, 60, 185, 942, 985, 1282, 2000, 2980, 3353, 61000),     # 17th: + 3353;     # 12th: + 0, 60, 185  # 21st: was (0, 60, 185, 942, 3353) (the segments run further)   # F4 twenty-eighth: + 61000 (OBSERVED: segment 61000 runs further)
    # pimf arms of the fifth milestone (each also in f4_arms.py)
    'gv_free_off': (1282, 2000, 2980, 17429, 67565, 69924, 516267),  # MC-F4 2026-12-30: + 17429 (it runs further: odpf0_refx_wmv_into)        # 18th: + 2000; 17th: + 1282  # 21st: was (1282, 2000, 516267) (the segments run further)  # 22nd: + 67565, 69924 (the segments run further)
    'reduction_end_suspf_off': (0, 60, 185, 942, 985, 1282, 2000, 17429),   # 12th: + 0, 60, 185  # 21st: was (0, 60, 185, 17429) (the segments run further)
    'free_stamp_r19': (0, 60, 185, 1282, 2000, 2980, 17429, 60000, 67565, 69924, 516267),  # MC-F4 2026-12-30: + 17429 (it runs further: odpf0_refx_wmv_into)  # 18th: + 1282, 2000; 11th: + 0; 10th: + 60, 185  # 22nd: + 67565, 69924 (the segments run further)
    # F4 eighteenth milestone: read_variable on a REFx to a STRGx (pimf
    # structs, OBSERVED only in segment 2000)
    'read_refx_strg_off': (2000,),
    # F4 nineteenth milestone: string_operation's f_CopyStringMRB copy
    # (pimf f4.py) and a 4001-cell record off the heap top (vector.py; the
    # copy's, and new_string's in segment 455)
    'so_copy_off': (1282, 2000, 67565, 69924),  # 23rd: was (1282, 2000) (OBSERVED: the segments run further after 34a1's reading)
    'copy_4001_top_off': (455, 1282, 2000),
    # F4 twenty-first milestone: scsi_command's copy of an MRB-on Data
    # string (610b's JMPF 8 / CNDF 1, f4_count F4_STROP, left out: F4_OFF;
    # pimf scsi.py's copy) and the arms met past it (data.py get_integer's
    # chain of two to a hooked variable, structs.py read_variable's REFx to
    # a REFo, OBSERVED only in these segments)
    'scsi_copy_jmpf8': (1282, 2000),
    'odpf0_refx_wmv_into': (17429,),   # MC-F4 2026-12-30: write_marked_value's REFx -> INTo row left out (OBSERVED)
    # MC-F4 2027-01-01: W1b STALE in the projection.  NOT caught by the
    # pinned segments (none reaches 5034); over the sweep the row
    # '5034: read of W1b, never set' is 31 segments without it, 0 with it
    'w1b_stale_off': (),
    'scsi_copy_cnd1': (1282, 2000),
    'scsi_copy_off': (1282, 2000),
    'gi_chain2_free_off': (1282, 2000),
    'read_refx_refo_off': (),  # 23rd: NOT caught (was (516267,)): read_variable on a REFx now takes rv_shared (34a1's shared walk), which gives the same A[x] / cell for an INT / ATOM end, so this older arm is not reached
}
# the F4_STROP readings left out (f4_count F4_OFF), not pimf arms
F4OFF_INJECT = ('scsi_copy_jmpf8', 'scsi_copy_cnd1', 'nstr_adf3_0dc4',
                'odpf0_refx_wmv_into')     # MC-F4 2026-12-30
PIMF_INJECT = ('wint_refo_intx_off', 'soni_refo_intx_off', 'soni_refx_ptr_off', 'bo_refo_mrb_on_off',   # F4 twenty-third
               'scsi_cmd_vectx_off', 'scsi_copy_out_too', 'gv_vv_xrefx_off', 'gv_xrefx_hook_var_off', 'merger_out_hookx_off', 'rv_shared_1c_off',
               'refx_mrb_off', 'refx_mrb_keep', 'wait_ref_off', 'soc_else_off', 'kept_free',
               'suspend_refx_off', 'suspend_refx_hooko', 'gv_free_off', 'reduction_end_suspf_off',
               'free_stamp_r19', 'suspend_stack_off', 'mhook_wake_off', 'mhook_unlink_off',
               'mhook_free_off', 'read_refx_strg_off', 'so_copy_off', 'copy_4001_top_off',
               'scsi_copy_off', 'gi_chain2_free_off', 'read_refx_refo_off', 'eex_crr_goal')


class _Absent:
    def __repr__(self):
        return 'ABSENT'


ABSENT = _Absent()


class _Done(BaseException):
    pass


FP_ROOT = (0x39, 0)              # pimm.py's {FPREC, 0}: the root shoen


class View:
    """the projected base: proj (the firmware's cells and the projection's
    own, ABSENT where it leaves a cell unwritten) over pimm.py's image and
    heap cells"""

    def __init__(self, proj, pm, img_hi, heap_lo, heap_hi):
        self.proj, self.pm = proj, pm
        self.img_hi, self.heap_lo, self.heap_hi = img_hi, heap_lo, heap_hi
        self.fp_root = None

    def get(self, a):
        v = self.proj.get(a)
        if v is not None:
            return None if v is ABSENT else v
        if LOAD <= a < self.img_hi or self.heap_lo <= a < self.heap_hi:
            v = dict.get(self.pm, a)
            if self.fp_root is not None and (v == FP_ROOT or v is not None and v[0] == FP_ROOT[0]
                                             and 'fp_child_keep' not in INJECTED):
                # F4 tenth milestone (OURS): any pimm.py shoen's {FPREC, s}
                # too, a child shoen's (the distinct sweep's 70 "another
                # foster parent (3de7)" rows, from 193,106,748 on: mergers
                # made inside pimm.py's child shoens).  The projection puts
                # every goal under the one foster parent R13 (cell 14), so
                # its mergers' word 2 must name it too; the firmware's own
                # child foster parents (create_shoen's C, the 2250 dispatch)
                # are run on ipl:boot/0, not projected.  Injection
                # 'fp_child_keep' (the old: only {FPREC, 0})
                # F4 sixth milestone (OURS): pimm.py's root shoen {FPREC, 0}
                # (a merger record's word 2, pimm.merge) is the boot's one
                # foster parent, R13's record (segments 942, 985, 2980 and
                # the 70 rows "another foster parent (3de7)" read pimm.py's
                # 0 against R13).  Injection 'fp_root_keep'
                return self.fp_root
            return v
        return None


class Mem(dict):
    """a machine's memory: its own writes over the shared View"""
    __slots__ = ('view',)

    def __init__(self, view):
        dict.__init__(self)
        self.view = view

    def __missing__(self, a):
        v = self.view.get(a)
        if v is None:
            raise KeyError(a)
        return v

    def get(self, a, d=None):
        if dict.__contains__(self, a):
            return dict.__getitem__(self, a)
        v = self.view.get(a)
        return d if v is None else v

    def __contains__(self, a):
        return dict.__contains__(self, a) or self.view.get(a) is not None


class Seg(R.Counted):
    """the census route's machine, keeping what the projection reads:
    the goal last taken, the hooked variables"""

    def __init__(self, *a, **k):
        R.Counted.__init__(self, *a, **k)
        self.hooked = set()
        self.notes = {}
        self._prune_at = 100000
        self._picked = 0
        self.at_goal = None         # callback(m, pc) at each goal start

    def pick(self):
        g = R.Counted.pick(self)
        self._picked = g
        return g

    def hook(self, g, var):
        R.Counted.hook(self, g, var)
        self.hooked.add(var)
        # F4 sixth milestone: each suspension's noting, in suspension order
        # (pimm.py makes a fresh record per suspension), for the MHOOK
        # projection; goals no longer suspended pruned now and then.  Keyed
        # on pimm.py's suspension count (each suspend bumps nsusp before
        # its hooks): a record address reused after the heap is
        # collected starts a fresh noting, not the dead goal's
        n = self.notes.get(g)
        if n is None or n[0] != self.nsusp and 'notes_stale_keep' not in INJECTED:
            self.notes.pop(g, None)         # to the end: the replay's order
            n = self.notes[g] = (self.nsusp, [])
        n[1].append(var)
        if len(self.notes) > self._prune_at:
            self.notes = {k: v for k, v in self.notes.items()
                          if self.mem[k + pimm.G_STATUS][1] & 3 == pimm.SUSPENDED}
            self._prune_at = max(100000, 2 * len(self.notes))

    def reduce(self, pc, limit):
        if self.at_goal is not None:
            self.at_goal(self, pc)
        return R.Counted.reduce(self, pc, limit)


def chain(m, head):
    out = []
    while head:
        out.append(head)
        head = m.mem[head + pimm.G_LINK][1]
    return out


def ready_order(m):
    """pimm.py's ready goals in its pick order (pick(): the merger
    list's pending part, the merger list, the ready queue)"""
    gs = []
    if m.mwh:
        g = m.mwh
        while True:
            gs.append(g)
            if g == m.mwt:
                break
            g = m.mem[g + pimm.G_LINK][1]
    return gs + chain(m, m.mq) + chain(m, m.rq)


def project(m, base_p, base_st, pc):
    """-> (p, st, info): ref/pu's PU and pimf's State at pimm.py's goal
    start (pc: the goal's code, a cell index)"""
    import copy
    nimg = len(m.im.cells)
    img_hi = LOAD + nimg
    nstub = len(m.cells)
    heap_lo = m.load + pimm.HEAP
    hp = m.hp
    proj = {a: v for a, v in base_p.mem.items() if not (LOAD <= a < img_hi)}
    # the block past pimm.py's heap (16-aligned)
    top = [(hp + 15) & ~15]
    info = dict(ready=0, susp=0, unproj=0, multi=0, multi_dup=0, nohook=0, dup=0)
    why = info['why'] = {}

    def stubcode(code):
        return LOAD + nimg <= code < LOAD + nstub

    def record(g, link):
        """g's firmware record -> its address, or None (not projectable)"""
        n = m.mem[g + pimm.G_ARGN][1]
        code = m.mem[g + pimm.G_CODE][1]
        if n > 11 or stubcode(code):
            return None
        a = top[0]
        top[0] += 16
        proj[a] = (F.pimf.GOAL, n)
        for i in range(11):
            proj[a + 1 + i] = m.mem[g + pimm.G_ARGS + i] if i < n else (ST.INT, 0)
        proj[a + 12] = (ST.COD, code)
        proj[a + 13] = base_st.r[0x12]
        proj[a + 14] = base_st.r[0x13]
        proj[a + 15] = link
        return a

    def hole():
        a = top[0]
        top[0] += 16
        for i in range(16):
            proj[a + i] = ABSENT
            why[a + i] = 'a goal record the projection did not write (arity > 11 or a stub\'s code)'
        return a

    # the current goal: R10's record, as dispatch takes it
    g0 = m._picked
    tag = base_st.r[0x14][0]
    cur = record(g0, ST.NIL)
    n0 = m.mem[g0 + pimm.G_ARGN][1]
    # the ready chain, built from its end (the idle goal) back
    link = base_st.r[0x14]
    rq = ready_order(m) if 'no_ready' not in INJECTED else []
    for g in reversed(rq):
        a = record(g, link)
        if a is None:
            info['unproj'] += 1
            link = (tag, hole())
        else:
            info['ready'] += 1
            link = (tag, a)
    r14 = link
    # the hooks (F4 sixth milestone: the two-noting MHOOK form).  The
    # firmware's structure on a variable depends on the order of the
    # suspensions on it and on each suspension's noting, so it is rebuilt
    # by replaying, in suspension order (Seg.notes: pimm.py's hook calls,
    # one fresh record per suspension), the suspends of the goals still
    # suspended, with the held suspend's rules (pimf heap.suspend /
    # suspend_multi; f4_arms st_* / one_mhook_*):
    #   the noting: pimm.py's noted variables with adjacent repeats
    #     collapsed (3a3c: a noting of R18's own cell adds nothing); one
    #     left: the one-noting form, else the MHOOK ring in the firmware's
    #     order, R18 (the last noted) first, then the stack from its base
    #     (the first noted, ..), an entry naming R18's cell skipped;
    #   one noting on a variable: empty: {tag, record} (record cell 15
    #     nil); a record at the head: the record's cell 15 := the head,
    #     the variable := {HOOKx, record}; a block at the head: the
    #     record goes in after it (the block's cell 1 := {HOOKx, record},
    #     the record's cell 15 := the old cell 1; an older block there:
    #     its cell 0 := {HOOKx, record}, 1c8d);
    #   the ring: per variable a 4-cell block {DREF, var} / the older
    #     chain (nil, {HOOKx, record}, {MHOOK, block}: then that block's
    #     cell 0 := {MHOOK, the new one}) / {HOOKo, record} / the next
    #     block; the variable := {MHOOK, block}; the record's cell 15 nil.
    # A variable with one record and no block keeps pimm.py's hook tag
    # (the one-goal form as before); every other link is HOOKx (OURS: a
    # variable two goals wait on is shared).  The blocks are laid past the
    # records (OURS addresses, not off (10 : 4)).  Goals woken through
    # another variable are left out (the firmware takes a woken goal's
    # blocks off their variables, 0aa9-0b1f; pimm.py leaves stale hooks).
    # A variable with none left: unbound.  Injections: 'multi_hook_absent'
    # (a variable with more than one goal left unwritten), 'multi_hook_reverse'
    # (the replay's order reversed: oldest at the head), 'multi_hook_dup_ok'
    # (the MHOOK form off: each goal a record per variable, chained, the
    # fifth milestone's duplication), 'proj_ring_reverse' (the noting
    # order taken as the ring's), 'nohook_absent'.
    hooked_now = {}
    for var in m.hooked:
        w = m.mem.get(var)
        if w is not None and w[0] & ~1 == ST.HOOK:
            hooked_now[var] = w
    live = []
    for g, (_, vs) in m.notes.items():
        if m.mem[g + pimm.G_STATUS][1] & 3 != pimm.SUSPENDED:
            continue
        coll = []
        for v in vs:
            if not coll or coll[-1] != v:
                coll.append(v)
        live.append((g, coll))
    nvar = {}
    for g, coll in live:
        for v in set(coll):
            nvar[v] = nvar.get(v, 0) + 1
    if 'multi_hook_reverse' in INJECTED:
        live = live[::-1]
    heads = {}          # var -> the word it will hold (None: empty)
    bad = {}            # var -> why it is left unwritten
    blocks = []         # [(addr, cell0..3)] written after the replay
    bcell = {}          # block addr -> [c0, c1, c2, c3]
    recs = {}

    def rec_of(g):
        if g not in recs:
            recs[g] = record(g, ST.NIL)
        return recs[g]

    def newblock():
        b = top[0]
        top[0] += 4
        bcell[b] = [None, None, None, None]
        blocks.append(b)
        return b

    HOOKx_, MHOOK_, DREF_ = ST.HOOK | 1, ST.MHOOK, ST.DREF
    for g, coll in live:            # the records first (16-cell aligned), the blocks after
        if all(v in hooked_now for v in coll) and 'multi_hook_dup_ok' not in INJECTED:
            rec_of(g)
    for g, coll in live:
        if any(v not in hooked_now for v in coll):
            for v in coll:
                bad.setdefault(v, 'a goal pimm.py holds suspended on a variable no longer hooked')
            continue
        a = rec_of(g)
        if a is None:
            for v in coll:
                bad[v] = 'a variable one of whose hooked goals was not projected'
            info['unproj'] += 1
            continue
        info['susp'] += 1
        multi_ok = 'multi_hook_dup_ok' not in INJECTED
        if len(coll) == 1 or not multi_ok:
            for v in coll:
                h = heads.get(v)
                if h is None:
                    tag = hooked_now[v][0] if nvar[v] == 1 else HOOKx_
                    if not multi_ok and len(coll) > 1:
                        a = record(g, ST.NIL)       # a record per variable (the old form)
                    proj[a + 15] = ST.NIL
                    heads[v] = (tag, a)
                elif h[0] == MHOOK_:
                    old1 = bcell[h[1]][1]
                    proj[a + 15] = old1
                    bcell[h[1]][1] = (HOOKx_, a)
                    if old1[0] == MHOOK_ and 'proj_single_back_off' not in INJECTED:
                        bcell[old1[1]][0] = (HOOKx_, a)     # 1c8d: the older block's back pointer
                else:
                    if not multi_ok and len(coll) > 1:
                        a = record(g, ST.NIL)
                    proj[a + 15] = (HOOKx_, h[1])
                    heads[v] = (HOOKx_, a)
            continue
        ring = [coll[-1]] + [v for v in coll[:-1] if v != coll[-1]]     # 1d32-1d34: R18's own cell skipped
        if 'proj_ring_reverse' in INJECTED:
            ring = coll
        bs = []
        for v in ring:
            b = newblock()
            h = heads.get(v)
            if h is None:
                older = ST.NIL
            elif h[0] == MHOOK_:
                older = h
                bcell[h[1]][0] = (MHOOK_, b)
            else:
                older = (HOOKx_, h[1])
            bcell[b][0] = (DREF_, v)
            bcell[b][1] = older
            bcell[b][2] = (ST.HOOK, a)
            heads[v] = (MHOOK_, b)
            bs.append(b)
        for i, b in enumerate(bs):
            bcell[b][3] = (MHOOK_, bs[(i + 1) % len(bs)])
        info['multi'] += 1
    for b in blocks:
        for i in range(4):
            proj[b + i] = bcell[b][i]
    top[0] = (top[0] + 15) & ~15
    for var, w in hooked_now.items():
        if var in bad:
            proj[var] = ABSENT
            why[var] = bad[var]
            continue
        h = heads.get(var)
        if h is None:
            if 'nohook_absent' in INJECTED:
                proj[var] = ABSENT
                why[var] = 'a hooked variable with no goal left suspended'
            else:
                proj[var] = (ST.UNDF, 0)
            info['nohook'] += 1
            continue
        if nvar.get(var, 0) > 1 and 'multi_hook_absent' in INJECTED:
            proj[var] = ABSENT
            why[var] = 'a variable with %d goals hooked (injection multi_hook_absent)' % nvar[var]
            continue
        proj[var] = h
    info['dup'] = sum(1 for g, coll in live if len(coll) > 1)
    info['multi_dup'] = len(blocks)
    view = View(proj, m.mem, img_hi, heap_lo, hp)
    if 'fp_root_keep' not in INJECTED:
        view.fp_root = base_st.r[0x13]
    r = dict(base_st.r)
    r[0x10] = (tag, cur) if cur is not None else (tag, hole())
    r[0x14] = r14
    r[3] = (F.pimf.GOAL, min(n0 - 3, -1) & M32)
    r[6] = (ST.INT, max(n0, 2))
    r[0x16] = (ST.INT, 2 + info['ready'] + info['susp'])
    if 'free_tags_boot' not in INJECTED:
        # R19 / R1a's tag as after a pop (VECT0x, the lists' link cells'
        # tag: the carried run holds 11:f200000f / 11:f3000004 at boot0's 101)
        r[0x19] = (F.pimf.VECT0x, base_st.r[0x19][1])
        r[0x1a] = (F.pimf.VECT0x, base_st.r[0x1a][1])
    if 'free_heads_swap' in INJECTED:
        # F4 twenty-second milestone: free_tags_boot's replacement (its
        # wrong tag is overwritten by collect_list 30a8's stamp before
        # any word reads it): the two free lists' heads exchanged
        r[0x19], r[0x1a] = (r[0x19][0], base_st.r[0x1a][1]), (r[0x1a][0], base_st.r[0x19][1])
    if 'r15_int' not in INJECTED:
        r[0x15] = (F.pimf.GOAL, base_st.r[0x15][1])     # crr's tag as after the first enqueue
    r[0x1f] = (base_st.r[0x1f][0], top[0])
    an = {}
    hi = max([15] + [i for i in range(256) if m.reg[i] != (ST.INT, 0)])
    for i in range(hi + 1):
        an[i] = tuple(m.reg[i + 1 if 'args_shift' in INJECTED else i])
    p = copy.deepcopy(base_p)       # the poison singletons stay themselves (pu._Poison)
    p.mem = Mem(view)
    if 'w1b_stale_off' not in INJECTED and 0x1b not in p.w:
        # MC-F4 (2027-01-01): W1b, a scratch register, holds whatever an
        # earlier routine left there (the carried boot's set_vector_element
        # at 5034 read such a value); the projection does not know it:
        # STALE (OURS), so a read that decides nothing (5034's 'MDR1 <- W1b',
        # overwritten by 5035 'MDR1, W1b <- XR' on the copy arm) goes on and
        # one that matters still stops.  Injection 'w1b_stale_off' (the old
        # stop: '5034: read of W1b, never set', 31 segments)
        p.w[0x1b] = F.PU.STALE
    for k, v in r.items():
        if v != RU.plain(base_p.r.get(k)):
            p.r[k] = v
    p.an = dict(an)
    st = ST.State(r=r, an=an, mem=None, w1f=base_st.w1f, istr=base_st.istr,
                  flags=dict(base_st.flags))
    st.mem = Mem(view)
    info['stub_lo'], info['stub_hi'] = img_hi, LOAD + nstub
    info['cur'] = cur
    return p, st, info


def classify(stop, info, st):
    """-> (class, key reason)"""
    who, reason = stop[0], stop[4]
    if who == 'start':
        return 'START-LIMIT', reason
    if who == 'idle':           # F4 sixteenth milestone: 202 laid (decision 19)
        return 'START-LIMIT', 'the idle goal reached (cell 202)'
    if who == 'DIFF':
        return 'DIFF', reason
    mo = re.search(r'read of cell ([0-9a-f]{8}), never written', reason)
    if mo:
        a = int(mo.group(1), 16)
        if a in info['why']:
            return 'START-LIMIT', info['why'][a]
        if info['heap_lo'] <= a < info['top']:
            return 'START-LIMIT', 'a cell of pimm.py\'s heap it never wrote'
    if 'no instruction at 00000202' in reason:
        return 'START-LIMIT', 'the idle goal reached (cell 202)'
    return 'GAP', reason


def norm(reason):
    """a stop reason with its 8-digit addresses and long values masked
    (the ranking key)"""
    r = re.sub(r'\b[0-9a-f]{2}:[0-9a-f]{8}\b', 'TAG:V', reason)
    r = re.sub(r'\b[0-9a-f]{8}\b', 'ADDR', r)
    r = re.sub(r'\b\d{6,}\b', 'N', r)
    r = re.sub(r'(\(\d+, N\)(, )?)+', lambda mo: '(%s, N)%s' % (mo.group(0)[1:mo.group(0).index(',')],
                                                          '...' if mo.group(0).count('(') > 1 else ''), r)
    return r[:160]


def held_effect(p, pc):
    """the held words alone on the instruction pimf stopped at (F4 fourth
    milestone: the evidence a new pimf arm is decided on, kept in the
    sweep's JSON; not compared): the operands and their chains before,
    then what the words changed -> dict of formatted strings"""
    fm = lambda v: ST.fmt(RU.plain(v))     # noqa: E731
    ir = p.mem.get(pc)
    pre = {}
    if ir is not None:
        for f, sh in (('x', 16), ('y', 8), ('z', 0)):
            i = ir[1] >> sh & 255
            w = RU.plain(p.an.get(i))
            ch = [fm(w)]
            k = 0
            while isinstance(w, tuple) and w[0] & ~1 == ST.REF and k < 4:
                w = RU.plain(p.mem.get(w[1]))
                ch.append(fm(w))
                k += 1
            pre[f] = '%02x %s' % (i, ' -> '.join(ch))
        sp = RU.plain(p.r.get(2))
        if isinstance(sp, tuple):
            pre['sp'] = '%s -> %s' % (fm(sp), fm(p.mem.get(sp[1])))
        pre['r11'] = fm(p.r.get(0x11))
        pre['r19'] = fm(p.r.get(0x19))
        pre['code'] = ' '.join(fm(p.mem.get(pc + i)) for i in range(1, 9))
        c16 = ir[1] & 0xffff
        lab = (pc + 2 + (c16 - 0x10000 if c16 & 0x8000 else c16)) & M32
        ch = [fm(p.mem.get(lab + i)) for i in range(3)]
        w = RU.plain(p.mem.get(lab + 1))
        k = 0
        while isinstance(w, tuple) and w[0] & ~1 == ST.REF and k < 6:
            w = RU.plain(p.mem.get(w[1]))
            ch.append('-> ' + fm(w))
            k += 1
        pre['label'] = '%08x %s' % (lab, ' '.join(ch))
    r0, an0, fl0 = dict(p.r), dict(p.an), dict(p.flags)
    del p.writes[:]
    del p.trace[:]
    try:
        held = F.held_alone(p, pc)
    except Exception as e:
        held = 'STOP %s: %s' % (type(e).__name__, e)
    eff = dict(held=held, ir=fm(ir), pre=pre)
    eff['r'] = ['%x %s -> %s' % (k, fm(r0.get(k)), fm(p.r.get(k))) for k in sorted(set(r0) | set(p.r))
                if RU.plain(r0.get(k)) != RU.plain(p.r.get(k))]
    eff['an'] = ['%x %s -> %s' % (k, fm(an0.get(k)), fm(p.an.get(k)))
                 for k in sorted(set(an0) | set(p.an)) if RU.plain(an0.get(k)) != RU.plain(p.an.get(k))]
    eff['mem'] = ['%08x := %s' % (a, fm(d)) for _u, a, d in p.writes]
    eff['flags'] = ['%s %s -> %s' % (k, fl0.get(k), p.flags.get(k)) for k in sorted(set(fl0) | set(p.flags))
                    if fl0.get(k) != p.flags.get(k)]
    try:
        n = F.RC.held_npc(p, pc)
        eff['npc'] = '%08x' % n if isinstance(n, int) else fm(n)
    except Exception as e:
        eff['npc'] = 'error %s' % e
    eff['upcs'] = ' '.join('%04x' % u for u, _w in p.trace[:120])
    return eff


def run_segment(m, base_p, base_st, pc, limit=SEG_LIMIT):
    """one segment from pimm.py's goal start (its state now) -> result dict"""
    t0 = time.process_time()
    p, st, info = project(m, base_p, base_st, pc)
    info['heap_lo'] = m.load + pimm.HEAP
    info['top'] = st.r[0x1f][1]
    fpc = LOAD + pc
    mf = F.pimf.Machine(st, fpc)
    shape = [None]
    lo, hi = info['stub_lo'], info['stub_hi']

    def guard(a):
        if lo <= a < hi:
            return 'pimm.py stub cell %08x reached (not a firmware cell)' % a
        cell = mf.s.mem.get(a)
        if cell is not None:
            d = mf.dec.get((cell[0], cell[1] >> 24 & 255))
            if d:
                try:
                    shape[0] = F.RC.shape(mf.s, d[0], cell)
                except Exception:
                    shape[0] = None
        return None
    out = F.loop(p, mf, limit, False, guard, (Exception,))
    stop = out['stop'] or ('start', out['matched'], mf.npc, '-', 'the segment limit %d' % limit)
    cls, why = classify(stop, info, st)
    held = effect = None
    if stop[0] == 'pimf' and out.get('stop_pc') is not None:
        effect = held_effect(p, out['stop_pc'])
        held = effect['held']
    end = 0
    for a in set(dict.keys(p.mem)) | set(dict.keys(mf.s.mem)):
        if mf.s.mem.get(a) != RU.plain(p.mem.get(a)):
            end += 1
    cell = m.cells[pc] if pc < len(m.cells) else m.mem[LOAD + pc]
    d = mf.dec.get((cell[0], cell[1] >> 24 & 255), ('?',))
    return dict(start=m.n, red=m.reductions, pc='%08x' % fpc, first=d[0],
                matched=out['matched'], words=out['words'], kinds=out['kinds'],
                who=stop[0], at=stop[1], stop_pc='%08x' % stop[2], kind=stop[3],
                reason=stop[4], cls=cls, key=norm(why), why=why,
                shape=','.join(str(t) for t in shape[0]) if shape[0] else '',
                held=held, effect=effect, end_diff=end, pcs=['%08x' % a for a in out['pcs'][:400]],
                proj={k: info[k] for k in ('ready', 'susp', 'unproj', 'multi', 'multi_dup', 'nohook', 'dup')},
                heap=m.hp - m.load, cpu=time.process_time() - t0)


def line(res):
    return ('segment start %d (reduction %d, pc %s %s): %d matched (%d words); %s %s at +%d'
            ' %s %s: %s' % (res['start'], res['red'], res['pc'], res['first'], res['matched'],
                            res['words'], res['cls'], res['who'], res['at'], res['stop_pc'],
                            res['kind'], res['reason'][:200]))


def base_state():
    """the boot's firmware state (f4_count.start's, families applied)"""
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        p, mf = F.start(F.BOOT0_ENTRY)
    return p, mf.s


def sweep(starts, jobs=0, out_dir=None, limit=SEG_LIMIT, quiet=False, on_result=None, distinct=0):
    """pimm.py along the route; a segment at the first goal start at or
    after each start index ('spread'), and with distinct N at the first
    goal start of each goal code not yet started from, up to N of them
    ('distinct').  jobs 0: in this process, one after another; jobs J:
    each segment in a forked child (at most J alive), its result a JSON
    file in out_dir.  -> the results (jobs 0) or [] """
    base_p, base_st = base_state()
    starts = sorted(set(starts))
    todo = list(starts)
    results = []
    alive = {}
    seen = set()

    def reap():
        pid, _st = os.waitpid(-1, 0)
        alive.pop(pid, None)

    def at_goal(m, pc):
        more = len(seen) < distinct
        if not todo and not more:
            raise _Done()
        spread = bool(todo) and m.n >= todo[0]
        new = more and pc not in seen
        if not spread and not new:
            return
        code = LOAD + pc
        if LOAD + len(m.im.cells) <= code < LOAD + len(m.cells):
            return                          # a stub's goal: the next goal start
        mode = []
        if spread:
            mode.append('spread')
            want = todo.pop(0)
            while todo and m.n >= todo[0]:
                todo.pop(0)                 # starts that fall on the same goal
        else:
            want = m.n
        if pc not in seen and len(seen) < distinct:
            seen.add(pc)
            mode.append('distinct')
        if pc in seen and 'distinct' not in mode and not spread:
            return
        if not jobs:
            res = run_segment(m, base_p, base_st, pc, limit)
            res['want'] = want
            res['mode'] = mode
            results.append(res)
            if on_result:
                on_result(res)
            if not quiet:
                print(line(res), flush=True)
            return
        while len(alive) >= jobs:
            reap()
        pid = os.fork()
        if pid == 0:
            import gc
            gc.disable()
            code_ = 0
            try:
                res = run_segment(m, base_p, base_st, pc, limit)
                res['want'] = want
                res['mode'] = mode
            except BaseException as e:      # a crash is a result too
                import traceback
                res = dict(start=m.n, want=want, red=m.reductions, cls='CRASH', mode=mode,
                           pc='%08x' % (LOAD + pc), stop_pc='-', kind='-', who='-', matched=0,
                           words=0,
                           reason=repr(e), tb=traceback.format_exc()[-2000:])
                code_ = 1
            with open(os.path.join(out_dir, 'seg_%010d.json' % m.n), 'w') as f:
                json.dump(res, f)
            os._exit(code_)
        alive[pid] = m.n

    m, dev = R.make(Seg)
    m.at_goal = at_goal
    try:
        stop = R.drive(m, dev, until=lambda m: not todo and len(seen) >= distinct)
    except _Done:
        stop = 'the last start taken'
    while alive:
        reap()
    if not quiet:
        print('route: %s at instruction %d; %d starts left unreached' % (stop, m.n, len(todo)))
    return results, stop, m.n


# The sweep (F4 third milestone): 201 starts.  Spread over the whole
# route, denser before the first new_atom (61,255), before the link's
# end (193,102,782: supply_atom_number) and in the go part to "Shell>>"
# (201,655,693).
def sweep_starts():
    s = set()
    s.update(range(0, 62000, 2000))                         # 31: to the first new_atom
    s.update(range(62000, 1000000, 31300))                  # 30
    s.update(range(1000000, 190000000, 3150000))            # 60
    s.update(range(190000000, 193200000, 80000))            # 40: the link's end
    s.update(range(193200000, 201700000, 212500))           # 40: go, to "Shell>>"
    return sorted(s)


def load_dir(d):
    out = []
    for f in sorted(os.listdir(d)):
        if f.startswith('seg_') and f.endswith('.json'):
            with open(os.path.join(d, f)) as fh:
                out.append(json.load(fh))
    return out


def rank(results):
    """-> (rows, counts): GAP and DIFF stops grouped by (class, who, kind,
    key), each with its arms (shapes), segments blocked, first start"""
    rows = {}
    counts = {}
    for r in results:
        counts[r['cls']] = counts.get(r['cls'], 0) + 1
        if r['cls'] not in ('GAP', 'DIFF'):
            continue
        r['key'] = norm(r['reason'])
        k = (r['cls'], r['who'], r['kind'], r['key'])
        row = rows.setdefault(k, dict(cls=r['cls'], who=r['who'], kind=r['kind'], key=r['key'],
                                      n=0, first=r['start'], arms={}, example=r['reason']))
        row['n'] += 1
        row['first'] = min(row['first'], r['start'])
        row['arms'][r.get('shape', '')] = row['arms'].get(r.get('shape', ''), 0) + 1
    out = sorted(rows.values(), key=lambda x: (x['cls'] != 'GAP', -x['n'], x['first']))
    limits = {}
    for r in results:
        if r['cls'] == 'START-LIMIT':
            k = (r['kind'], norm(r.get('why', r['reason'])))
            limits[k] = limits.get(k, 0) + 1
    counts['limits'] = sorted(limits.items(), key=lambda x: -x[1])
    return out, counts


def write_tsv(rows, path):
    with open(path, 'w') as f:
        f.write('rank\tclass\twho\tkind\tsegments\tfirst_start\tarms\treason\n')
        for i, r in enumerate(rows, 1):
            arms = '; '.join('%s x%d' % (a or '?', n) for a, n in
                             sorted(r['arms'].items(), key=lambda x: -x[1]))
            f.write('%d\t%s\t%s\t%s\t%d\t%d\t%s\t%s\n' % (i, r['cls'], r['who'], r['kind'], r['n'],
                                                          r['first'], arms, r['key']))


def check(inject=None):
    """--segments-check: the pinned segments and the gate -> 0 / 1"""
    if inject in F4OFF_INJECT:
        F.F4_OFF.add(inject)
    elif inject:
        (F.pimf.INJECTED if inject in PIMF_INJECT else INJECTED).add(inject)
    res, _stop, _n = sweep(sorted(SEG_PINNED), quiet=True)
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        carried = F.run(order=False)
    cpcs = ['%08x' % a for a in carried['pcs']]
    bad = 0
    for r in res:
        got = (r['start'], r['matched'], r['cls'], r['who'], r['kind'])
        pin = SEG_PINNED.get(r['want'])
        ok = got == pin
        gate = ''
        if r['start'] < GATE_END:
            want = cpcs[r['start']:]
            same = r['pcs'] == want[:len(r['pcs'])] and r['matched'] == len(want)
            gate = '; gate (the carried run from %d): %s' % (r['start'], 'same pcs, same stop'
                                                             if same else 'DIFFERS')
            ok = ok and same
        bad += not ok
        print('%s %s%s' % ('ok  ' if ok else 'FAIL', line(r), gate))
    FAILED[:] = [r['want'] for r in res if (r['start'], r['matched'], r['cls'], r['who'], r['kind'])
                 != SEG_PINNED.get(r['want'])]
    seen = {r['want'] for r in res}
    for w in sorted(set(SEG_PINNED) - seen):
        bad += 1
        print('FAIL segment %d not run' % w)
    print('segments off their pins: %s' % (' '.join(map(str, FAILED)) or 'none'))
    print('f4_segments --segments-check%s: %d segments (MODEL-STARTED), %d as pinned: %s'
          % (' --inject ' + inject if inject else '', len(res), len(res) - bad,
             'PASS' if not bad else 'FAIL'))
    return 1 if bad else 0


FAILED = []


def injections():
    """each PROJ_INJECT in its own process: the segments that FAIL must
    be the pinned set"""
    import subprocess
    bad = 0
    for name, want in PROJ_INJECT.items():
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--segments-check',
                            '--inject', name], capture_output=True, text=True)
        got = tuple(sorted(int(w) for w in re.findall(r'^segments off their pins: (.*)$', r.stdout, re.M)[0].replace('none', '').split()))
        ok = got == tuple(sorted(want))
        bad += not ok
        print('%s %-16s caught by the segments from %s%s' % ('ok  ' if ok else 'FAIL', name,
                                                            ', '.join(map(str, got)) or 'none',
                                                            '' if ok else ' (pinned %s)' % (want,)))
    print('f4_segments --segments-injections: %d, %d as pinned: %s'
          % (len(PROJ_INJECT), len(PROJ_INJECT) - bad, 'PASS' if not bad else 'FAIL'))
    return 1 if bad else 0


def main(argv):
    if '--segments-injections' in argv:
        return injections()
    if '--segments-check' in argv:
        return check(argv[argv.index('--inject') + 1] if '--inject' in argv else None)
    jobs = int(argv[argv.index('--jobs') + 1]) if '--jobs' in argv else 0
    limit = int(argv[argv.index('--limit') + 1]) if '--limit' in argv else SEG_LIMIT
    if '--rank' in argv:
        d = argv[argv.index('--rank') + 1]
        res = load_dir(d)
        if '--mode' in argv:
            mode = argv[argv.index('--mode') + 1]
            res = [r for r in res if mode in r.get('mode', ['spread'])]
        rows, counts = rank(res)
        i = argv.index('--rank') + 2
        tsv = argv[i] if len(argv) > i and not argv[i].startswith('--') else None
        if tsv:
            write_tsv(rows, tsv)
        lim = counts.pop('limits')
        print('%d segments: %s' % (len(res), ', '.join('%s %d' % kv for kv in sorted(counts.items()))))
        for (kind, why), n in lim:
            print('   START-LIMIT %3d %s: %s' % (n, kind, why))
        print('   matched %d instructions in all (%d held words); %d segments ran 50 or more'
              % (sum(r.get('matched', 0) for r in res), sum(r.get('words', 0) for r in res),
                 sum(r.get('matched', 0) >= 50 for r in res)))
        print('   breadth: %d distinct goal codes started from, %d distinct stop sites (pc),'
              ' %d distinct GAP / DIFF rows; the most started-from code %d times'
              % (len({r['pc'] for r in res}), len({r['stop_pc'] for r in res}), len(rows),
                 max(sum(1 for r in res if r['pc'] == pc) for pc in {r['pc'] for r in res})))
        for i, r in enumerate(rows[:40], 1):
            print('%2d %-4s %-6s %-28s %3d first %d  %s' % (i, r['cls'], r['who'], r['kind'], r['n'],
                                                         r['first'], r['key'][:110]))
        return 0
    if '--sweep' in argv:
        d = argv[argv.index('--sweep') + 1]
        os.makedirs(d, exist_ok=True)
        t0 = time.time()
        cap = int(argv[argv.index('--distinct') + 1]) if '--distinct' in argv else 0
        _r, stop, n = sweep(sweep_starts(), jobs or 3, d, limit, distinct=cap)
        print('sweep: %d starts and %d distinct goal codes, route %s at %d, %.0f s wall'
              % (len(sweep_starts()), cap, stop, n, time.time() - t0))
        return 0
    starts = [int(a) for a in argv[1:] if a.isdigit()]
    out_dir = argv[argv.index('--out') + 1] if '--out' in argv else None
    if jobs and not out_dir:
        raise SystemExit('--jobs needs --out DIR')
    sweep(starts, jobs, out_dir, limit)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
