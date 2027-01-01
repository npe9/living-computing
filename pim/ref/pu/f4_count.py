#!/usr/bin/env python3
"""F4 of docs/pu_fast_plan.md: the counted run.  The held KL1 microcode
(ref/pu) runs the IPL from the held boot onward on the real ipl:boot0
route (owner decision 5, 2026-12-08), its state CARRIED from one
instruction to the next (never re-seeded: not MODEL-STARTED), and is
compared at every routine boundary with the firmware-level model pimf,
which drives the order (decision 4).

    python3 ref/pu/f4_count.py [-v] [N]     the run, pinned (F4_PINNED); N = an instruction limit
    python3 ref/pu/f4_count.py --inject NAME
    python3 ref/pu/f4_count.py --injections
    python3 ref/pu/f4_count.py --boot              from stadr's ipl:boot/0 (F4_BOOT_PINNED); with
                                                   no checkpoint set for this code, records one
                                                   (f4_ckpt.py, build/f4_ckpt/; F4_CKPT=0: none)
    python3 ref/pu/f4_count.py --boot --from N|last   resume from checkpoint N (a probe;
                                                   F4_CKPT_ANY=1 takes a stale set: never a pin)
    python3 ref/pu/f4_count.py --ckpt-verify [N..] each checkpoint (default first, middle,
                                                   last) resumed to the end = the full run
    python3 ref/pu/f4_count.py --missing-kinds [--boot0] [N]   the census kinds (tools/boot_census/
                                                   full_kinds.tsv) boot/0 has not run, and its
                                                   kinds not in the census (one run, not pinned)
    python3 ref/pu/f4_count.py --census [N]        the kinds in pimm.py's first N on this route
                                                   without a set-up form or a pimf routine
    python3 ref/pu/f4_count.py --stop-form-none    the held words at the stop with FORMS
                                                   (None, None) (an OURS probe, not pinned)
    python3 ref/pu/f4_count.py --bench [N]         u3e_ipl's two runs: CPU, instructions/s,
                                                   the engine's words/s (best of N)

THE START (labels as pim/tools/agent_rules.md).
  HELD          the CSP-built start and START, exactly u3e's ("Follow
                firmware", START 209f-20c0 whole): u3_goals.run(prog='ipl')
                up to its first S-stage set-up, the PU taken there whole
                (COND, W, MAR/MDR, the flags, the free lists), not a copy
                of the recorded parts.
  OURS          the bench goal removed: pimm.py's cells of load/4's goal
                (e0100000.., u3e_ipl.PIMM_HEAP) dropped, A0-A15 := {INT, 0}
                (pimm.py's unused registers), and the first instruction
                ipl:boot0/0's code (cell 7833).  The held stadr names
                ipl:boot/0 (e0001e81), whose body makes a shoen executing
                boot0; who turns stadr into pc (cell 200,
                execute_first_predicate) is not held (u3e.md "cell 202").
                boot/0 is BOOT0_ENTRY's alternative (--boot): since F4's
                second milestone pimf takes its predicate_to_code chain
                of two (decision 9; a REFx to the image's cell e0004779
                -> {REFo, e0001e24} -> the module) and it stops at 27,
                create_shoen (F4_BOOT_PINNED).  ref_scsi.boot
                and u3e_atom.order start boot0's body the same way.
THE STEP.  For each instruction at pimf's next pc:
  1. pimf (ref/pimf) steps from its own state;
  2. ref/pu runs the same cell: R04 := {COD, pc + 1} (the A stage, as
     every harness), setup.decode / setup.setup (the S stage), the held
     words from the decode entry to the end;
  3. COMPARED: the R file and the A file whole, the cells either side
     wrote this step (pimf's log, ref/pu's commit writes) - the
     written-cells compare, cheap at any heap size - W1f, istr, the
     state.FLAGS, the next pc (routine_check.held_npc's rule), and XR
     when pimf's XR shadow is known (decision 34, F4 twenty-sixth
     milestone; pimf.Machine.xr: an unknown shadow is not compared, and a
     read of it stops pimf).  The
     whole memory is compared once more at the end (pu.changed_cells).
  No projection, no masked field.  One harness write between
  instructions, labelled OURS (owner decision 20, F4 sixteenth
  milestone): on ipl:boot/0's first dispatch of the idle cell 202, the
  FEP's SCSI reply into PE 0's network area and pstr bit 19 /
  slit_check, written into both sides alike (deliver_reply).
ORDER ORACLE.  pimf is the order (plan decision 4).  pimm.py runs the
same held ipl:boot0/0 with the device attached (u3e_atom.order's
set-up); its cell sequence is compared with pimf's, and the first
difference is reported (not a stop: pimm.py drops priority and its
suspension order is its own).  This keeps pimf's order from being only
what pimf decided (the routines added for F4 are checked by the held
words, and their order by pimm.py).
WHAT IT DOES NOT DO.  The device: a SCSI command that waits on the FEP
is past the stop (scsi_command's answer arrives through the 1a0 mailbox,
not modelled).  The atom supply past u3e 475 (decision 5): the held
boot0 order runs the first new_atom at pimm.py's 61255
(u3e_atom.ORDER_PINNED); in pimf's order (which differs from pimm.py's
from instruction 102) this run reaches it at 896 (ipl_loader:
set_ipl_atoms/3, before any supply_atom_number): the supply cell holds
START's {INT, 0}, so new_atom takes the slow arm, which since the eleventh
milestone runs with decision 8's table laid (NO_BLT) and defers the goal
on (10 : 67) (pimf bodies.new_atom_defer); the run goes on to start_shoen
(F4_PINNED).
SEGMENTS (F4 third milestone; ref/pu/f4_segments.py, ref/pu/readme/f4.md):
    --segments [--jobs J --out DIR] START...   one line per segment: a start on
                      pimm.py's census route, MODEL-STARTED (decision 1)
    --segments-check  the pinned segments and the gate against this run
    --segments-injections   the projection's injections (f4_segments.PROJ_INJECT)
SYNTHETIC MODES (F4 second milestone; ref/pu/readme/f4.md):
    --string-ops      string_operation at boot0's 71, 91 cases (STROP_PINNED)
    --to-processor    enqueue_goal_to_processor at boot0's 83, 7 cases
    --families-check  decision 10: each F3 runner's --suite, apply_families on
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimf'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimm'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'asm'))
import u3e_ipl  # noqa: E402  (the pinned u3e configuration)
import u3_goals as U3  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import routine_check as RC  # noqa: E402
import record_u3e as RU  # noqa: E402
import pimf  # noqa: E402
import state as ST  # noqa: E402
import pimm  # noqa: E402
import f4_ckpt as CK  # noqa: E402  (checkpoints of --boot, F4 twenty-ninth)

BENCH_HEAP = (0xe0000000 + u3e_ipl.PIMM_HEAP[0], 0xe0000000 + 2 * u3e_ipl.PIMM_HEAP[0])
BOOT0_ENTRY = ('ipl', 'boot0/0')          # OURS (see THE START)
BOOT_ENTRY = ('ipl', 'boot/0')            # stadr's predicate (--boot)
LIMIT = 250000000                         # instructions (the pinned run stops well before; 400000 until F4 twenty-third, 3000000 until twenty-fifth, 6000000 until twenty-sixth, 20000000 until twenty-eighth, 40000000 until thirty-first, 120000000 until thirty-second)
ORDER_N = 62000                           # pimm.py's instructions for the order compare

# The pinned run (2026-12-08): instructions matched, held words, distinct
# routines (kind names) matched, the stop (who, instruction index, pc,
# kind), the first order difference with pimm.py (index or None).
# Decision 11 (2026-12-09): code 210 laid and pimf's merger vector arm
# (unify.merger_vector): 257 -> 266; the stop is enqueue_goal with the slit
# event pending (the held words alone stop at 4c08, shift_left not decided).
# Before: 257, 2033 words, stop get_bound_value at e00039d2 (the vector arm)
# F4 seventh milestone (2026-12-09): the slit event pending at enqueue_goal
# (4c08) and execute_external (4ce4 / 4ce5), the goal at 210 dispatched
# (proceed's slit switch, $merger_unify), proceed's empty arm at 211,
# put_vector (n 7), read_variable's imm row, collect_vector of a VECT6o:
# 266 -> 377; the stop is scsi_command (test_unit_ready's command to the
# FEP: the device, out of this run's scope; the held words alone stop at
# 61fe, a read of memory never written).
# Before: 266, 2186 words, 55 kinds, stop enqueue_goal at e00039db
# F4 eighth milestone (2026-12-09): 'held' (the held words alone on the
# stop's instruction, not compared) is pinned too.  With the SCSI pool built
# (build_pool) scsi_command's held words take the accepted path for unit 7
# (the FEP) into the packet builder 468d and stop at 46be (shift_left):
# the seventh milestone's "device" stop at 61fe was the unbuilt pool.
# F4 ninth milestone (2026-12-09, decision 13 "Held path"): the held
# initialize's network table laid (net_words), the packet builder's readings
# (F4_STROP 'fep_pkt_*', 'zero_nop') and pimf's FEP command (scsi.fep_command):
# scsi_command's 576 held words hand test_unit_ready to the FEP (two packets
# at the host entry 30000008..30000018), 377 -> 378; the stop is get_value
# unifying two unbound variables (A0 := NewData's variable and another), which
# pimf does not run; the held words alone stop at 2e0f (the case_branch on
# the second variable's row: the TDAR it reads is not decided).
# Before: 377, 3162 words, 64 kinds, stop scsi_command, held 'STOP 46be'.
# F4 tenth milestone (2026-12-09): get_value on two unbound variables (0950's
# set-up, 'gv_vv_cts'; pimf unify var-var) and on a hooked and an unbound one
# (pimf unify hook-var): 378 -> 896; the stop is the first new_atom
# (ipl_loader:set_ipl_atoms/3), whose supply cell (10 : 68) holds START
# 20b4's {INT, 0}: the slow arm 1e54 -> 4e4f (the builtin table 32d2, the
# goal deferred), which pimf does not run; the held words alone stop at 4e8a
# (decision 8's readings not applied here).  supply_atom_number has not run.
# Before: 378, 3738 words, 65 kinds, stop get_value, held 'STOP 2e0f'.
# F4 eleventh milestone (2026-12-10, owner decision 14 item 1): decision
# 8's builtin table applied on the run (BLT_RULES, BLT_OURS 32d2 / 3d2) and
# pimf's deferred-atom arm (bodies.new_atom_defer, OBSERVED at 896: the
# goal record {GOAL, 1} with a fresh output variable, code [3d2], the
# parent info {VECT3o, {R13, MOD, offset}}, hooked on (10 : 67)); then the
# sized list's refill (pimf popn, 1051), get_value var-var with A[y] a REFx
# (1433), create_shoen from boot0 (1572, a VECT0x-tagged free-list head) and
# execute's slit requeue refilling R1b (1577): 896 -> 1589; the stop is
# start_shoen (the shoen boot0's create_shoen made), the held words alone
# stop at 1464 (an ALU constant with EM1 and EM2 both used), as boot/0's.
# Before: 896, 23967 words, 79 kinds, stop new_atom, held 'STOP 4e8a'.
# Then (decision 14 item 3) start_shoen on the held words ('ss_*' readings,
# pimf shoen.start_shoen_1400): 1589 -> 1592; the stop is proceed at 201
# with pstr bit 20 set (start_shoen's packet to its own PE in the receive
# ring): its event arm 21d8-21ed is not run in pimf, and the held words
# alone stop at 4828 (S1 select 0 with WRBF set, u3e_packet's DR reading,
# not applied on F4).
# F4 twelfth milestone (2026-12-10): the packet event arm on both sides
# (the 'pk_*' readings, (10 : 9) laid, pimf shoen.packet_event_arm: %start
# to the child's foster parent, %request_resource back, resource_low on
# the Report stream): 1592 -> 1676, stop add_shoen_resource (PIMOS's
# answer to resource_low), held alone 'STOP 15d3' (CNDF 1).
# Before: 1592, 28967 words, 90 kinds, stop proceed at 201, held 'STOP 4828'.
# Then (item 2) add_shoen_resource's body ('asr_*', pimf
# add_shoen_resource_arm: resource_added, %supply_resource to the own
# ring), put_value, execute: 1676 -> 1679, stop proceed at 201 on the
# %supply_resource packet (type 12, 4812 -> 1000), held alone 'STOP 1021'.
# F4 thirteenth milestone (2026-12-10): 1020's alf_less_zero ('sr_lz') and
# pimf's %supply_resource (shoen._pk_supply_resource: C's request flag
# cleared, the quota added, C's stopped goal resumed by priority, C's
# re-request), %request_resource on a shoen with resource (shoen._supply_pe,
# the supply add_shoen_resource makes) and the arm's exit with pstr bit 16
# (the resumed goal under C, 2250 with R13 zero): the proceed at 1679 runs
# whole on both sides (789 held words, three packets); 1679 -> 1680.  The
# stop is the resumed goal's code {COD, 2f1}, the apply D-code cell, which
# decision 15 keeps UNLAID: an owner decision, not a reading.
# Before: 1679, 30470 words, 92 kinds, stop proceed at 201, held 'STOP 1021'.
# F4 fourteenth milestone (owner decision 17: 2f1 laid as an OURS apply
# instruction, its continuation the OURS proceed at 212): apply 1aa6-1ad4
# on the held words (f4.apply_1aa6), then a merger closed by get_nil, a
# hooked get_integer, the second create_shoen and start_shoen (the import
# hash, the packet's cell 1 and key bytes), add_shoen_resource's request
# to fp's parent; 1680 -> 1878.  The stop: the packet event arm with seven
# packets in the ring (the resource exchange, 1681 held words), refused
# before any write.
# Before: 1680, 31259 words, 92 kinds, stop 2f1 (unlaid, decision 15).
# F4 fifteenth milestone (2026-12-10): pimf runs the seven packets (several
# per event, the short supply 1392-1397, %supply_resource's distribution
# to a waiting child 1060-106c), allow_shoen_resource_report's arm, the
# switch to a running child foster parent (2263-2279, the save and load)
# and a goal's cell 14 through a VECT3o (new_atom's deferred goal);
# 1878 -> 1947.  The stop: that deferred goal's code cell 2d2 (decision 8's
# 3d2 {COD, 2d2}), never written, as boot_assumptions row 3d2 intends (an
# owner question, as 2f1 was).
# Before: 1878, 34382 words, 96 kinds, stop the packet arm (seven packets).
# Owner decision 18 (2d2 an OURS new_atom, 213 its OURS proceed; the scout's
# readings na_*): the deferred new_atom goals run, the same-foster-parent
# VECT3o dispatch (fp_vect3o_same), and the run goes on to the dispatch of
# the boot goal's own record, whose code {COD, 202} names a cell never
# written (u3_goals' PROBE 202 question): recorded, the stop.
# Before: 1947, 36826 words, 97 kinds, stop 2d2.
# F4 sixteenth milestone (owner decisions 19, 22): cell 202 laid as the
# idle goal (execute 0 to itself); boot0 stays pinned there, now the stop
# 'idle' (was ('pimf', 2027, '00000202', '?'), held 'STOP the instruction
# cell 00000202 never written')
# F4 nineteenth milestone (owner decision 27): new_atom's 2d2 continues to
# 24b get_value 1, 0 (the fresh variable bound) and 24c proceed: +3.
# Before: 2027, 37668 words.
# F4 twenty-third milestone: 37726 -> 37738 held words, the 2030 instructions
# the same: 34a1's goto to 349c (rv_shared_jmpf8) on boot0's shared reads
# (off_rv_shared_jmpf8 is NOT caught on boot0: the old count only)
# F4 thirty-third milestone: 2030 -> 2133 (37738 words, 97 kinds before): the
# node count a0 := 1 (u3_goals.PARAM_A0, one PE) and the scheduling
# correction at 4d21 change boot0's route before the same idle goal
F4_PINNED = {'matched': 2133, 'words': 38769, 'kinds': 98, 'order_diff': 102, 'end_diff': 0,
             'stop': ('idle', 2133, '00000202', 'execute'),
             'held': '4 words, A none written'}
# F4 ninth milestone (2026-12-09): pimf's create_shoen (ref/pimf/shoen.py,
# OBSERVED at this one instance) matches the held words' 423; boot/0 27 ->
# 33, the stop is proceed at 201 (the new shoen's goal, dispatched under
# the child's foster parent C: pimf's 'another foster parent', the 2250
# arm).  end_diff 2: pimf's proceed writes a000b800 / e0004b68 before it
# raises (the stop's own instruction, not compared).
# Before: 27, 264 words, 18 kinds, stop create_shoen, held '423 words'.
# F4 tenth milestone (2026-12-09): the dispatch under another foster parent
# (pimf.other_foster_parent; 2215's frame dropped at the end, 'fp_frame'):
# the apply goal parked on C's queue, 33 -> 44; the stop is start_shoen
# (shoen:control's start), accepted (pimf has no arm past the check).
# ^Shoen is {SHREC, S} since 'pop32_plain' (3363 leaves the 32-cell pop's
# S1 value unstamped, as 3346): with the stamp it was {REFo, S}, an INT when
# dereferenced, and both sides took illegal_input (held 'STOP 1927').  The
# held words alone go on through 2c05 ('ss_old_tdar', as 3d8a) and a wake,
# and stop at 1464 (an ALU constant with EM1 and EM2 both in use).
# Before: 33, 736 words, 20 kinds, stop proceed at 201, held 'STOP 2224'.
# F4 eleventh milestone (decision 14 item 3): start_shoen run on both
# sides (the held words to its end, 228 words; pimf's arm): 44 -> 47, stop
# proceed at 201 on the packet event (pstr bit 20), held alone 'STOP 4828'.
# Before: 44, 950 words, 25 kinds, stop start_shoen, held 'STOP 1464'.
# F4 twelfth milestone: the packet event arm, 47 -> 122, the same stop as boot0's.
# Before: 47, 1216 words, 26 kinds, stop proceed at 201, held 'STOP 4828'.
# Then add_shoen_resource's body: 122 -> 125, the same stop as boot0's.
# F4 thirteenth milestone: the same proceed (the same 789 words), 125 -> 126,
# the same stop (2f1).
# Before: 125, 2559 words, 35 kinds, stop proceed at 201, held 'STOP 1021'.
# F4 fourteenth milestone (decision 17): apply, then the merger vector
# pushed on the current entry (385), new_atom's R1b refill (1057), to the
# same packet-arm stop as boot0's; 126 -> 1805.
# Before: 126, 3348 words, 35 kinds, stop 2f1.
# F4 fifteenth milestone: the same packets, allow_shoen_resource_report,
# the child foster parent switch, to the same stop as boot0's (2d2);
# 1805 -> 1973.
# Before: 1805, 33538 words, 94 kinds, stop the packet arm.
# Owner decision 18: past 2d2, the third create_shoen's shoen-pool refill
# (3364, shoen._shoen_refill), the packet arm's budget exit (4837: (10 : 9)
# & f zero, the event left pending), an otherwise suspending into the arm,
# a %request_resource supplied with S + 1 = 0, then the stop at 202 as
# boot0.  Before: 1973, 37065 words, 98 kinds, stop 2d2.
# F4 sixteenth milestone (owner decisions 19-22): the idle goal at 202, the
# OURS wake with the FEP's SCSI reply, the network receive and the type-1d
# arm, the D-code vector goal at 21d: 2216 -> 2986, stop put_reused_structure
# on a long vector (VECTo, size 7), not modelled (was ('pimf', 2216,
# '00000202', '?'), 43693 words, 98 kinds)
# F4 seventeenth milestone (owner decisions 23, 24): the sixteenth's stop
# was a set-up gap (setup.S_MAR1_ODPF3_ENTRIES: MAR1 := the vector, so
# 31e8-31f3 reuse it in place; the twins 31b1-31b5 and 31f5-31f7 are not
# on the route), then the route to a body builtin's suspension: new_string
# on an unbound Length, whose held words stop at 4d82 (the constant) and,
# past it, read the builtin table's 32d4 and the D-code cell 3d4, neither
# written (an owner question, f4.md "seventeenth milestone"); 2986 -> 3827
# (was ('pimf', 2986, 'e0000ef2', 'put_reused_structure'), 60078 words,
# 106 kinds, held 'STOP 31b4: ALU operation shift_left')
# F4 eighteenth milestone (owner decision 25, a standing rule for a
# suspended body built-in): new_string (3827), string_operation on a vector
# element (3853, 4172, and again from its own D-code at 4218) and b_string
# (4118) suspend through 4d80-4dbc with their 32xx / 3xx / 2xx cells laid;
# the woken goals run their OURS D-codes (2d4 -> 215, 240-244, 245-24a);
# 3827 -> 4411, stop a second scsi_command to the FEP: WRITE(6) (CDB 0a 00
# 00 00 48 00, Direction 1, the 4097-cell buffer), whose packets and reply
# are not modelled (was ('pimf', 3827, 'e000432a', 'new_string'), 66126
# words, 113 kinds, held 'STOP 4d82: ALU constant: EM1 and EM2 both in use')
# F4 nineteenth milestone (owner decisions 26-28, 13): the general FEP
# command (scsi.fep_command: the CDB, Data and Length from the held
# record; the busy arm 6669 queues the READ on (10 : 56)), the WRITE's
# reply laid as OURS at the next idle (status GOOD + COMMAND COMPLETE, as
# TEST UNIT READY's), the waiting READ (08 20 00 40 00, Direction 2) sent
# from COMMAND COMPLETE (6622), the woken goals; 4411 -> 4722, stop idle
# with the READ connected: its data-in reply (the FEP's answer bytes) is
# not laid (was ('pimf', 4411, 'e0003a82', 'scsi_command'), 76532 words,
# 116 kinds, held '610 words, A 0,2,4,9 written')
# F4 twentieth milestone (owner decision 30): the READ's reply from the
# FEP model fep.py (read_open's 16 bytes 0, 0, 1, 0 as a data_in packet,
# then status GOOD + COMMAND COMPLETE), pimf's data_in arm and Direction 2
# completion (the copy into Data), the dequeue's 62c4 condition (a FINDING
# on the nineteenth: (10 : 57) emptied), new_vector on an unbound Size
# suspended under decision 25 (2d3 -> 24d / 24e), put_marked_variable;
# 4722 -> 5131, stop b_add on a REFx to an unbound variable: on pu.py's
# readings the held words end at 292a with A7 := {INTo, 2} (the UNDF
# word's value 0 + 2): 0ce1 returns at once on a REFx, and the only other
# arm, 2929's CNDF 7 EM1 09 (read as the add's overflow) -> 292b -> 2976
# -> the exception 1924, stops at 1927 (CNDF 1) when forced; no route to
# the suspension 4d80 is read.  pimf does not follow: an owner question
# (f4.md twentieth milestone) (was ('idle',
# 4722, '00000202', 'execute'), 81202 words, 117 kinds, held '4 words, A
# none written')
# F4 twenty-first milestone (owner decision 31: an ODPF 2 entry whose
# dereference ends at an unbound variable dispatches on TGT column 5's
# unbound row, entry | 4, 'call 0d87' -> 0dd9 -> 4d80, the suspension of
# decision 25; setup ODPF2_UNBOUND triples, INFERENCE): b_add / b_multiply /
# set_vector_element suspend and are woken; then getb's reads (data_in of
# 1700 bytes), the sized refills (R1a, (10 : a)), collect_value's string
# records, the 13-argument goal's extension record (1c39 / 1c3e multiway,
# F4_STROP 'otw_ext_*'), wait_nil's REFo / list arms; 5131 -> 66757, stop
# put_marked_value on a REFx to a hooked variable: the held words stop in
# setup ('ODPF 0 start for put_marked_value on tag 07: the immediate's row
# not run'), pimf at the hooked dereference (was ('pimf', 5131,
# 'e0001969', 'b_add'), 84959 words, 120 kinds, held '7 words, A 7
# written')
# F4 twenty-second milestone (decision 32, ref/pu/readme/f4.md): 66757 ->
# 247030, stop set_string_element unbound on operand 3 (z) through one
# REFo: pimf's body_builtin_suspend runs operand 1 only; the held words
# stop at 0de2 (the unbound exit's multiway on jr, not read for 0dd2-0de2)
# F4 twenty-third milestone (ref/pu/readme/f4.md): 247030 -> 660895, stop
# proceed at the OURS cell 201 with crr run out (217a) after execute's
# run-out requeue; the held words stop at 219f (a read of [R06] never
# written): an owner question (f4.md section 5)
# F4 twenty-fourth milestone (owner decision 33): 660895 -> 760052; the
# run-out arm (pimf shoen.crr_runout) once ECR cell 10 is laid, the long
# vectors of 32 / 128, new_module; stop b_shift_left with y a REFx to an
# unbound cell, which the held words shift by (f4.md, twenty-fourth, 5)
F4_BOOT_PINNED = {'matched': 200226415, 'words': 1094520003, 'kinds': 219, 'order_diff': None, 'end_diff': 0,
                  'stop': ('idle', 200226415, '00000202', 'execute'),
                  'held': '4 words, A none written'}
# F4 thirty-third milestone (2026-12-19): 146682101 -> 200226415, PIMOS's
# `Shell>> ` on window 32 and its GETL held by the FEP model (idle, no reply
# queued).  A scheduling correction moved the route from 61258 on (4d21's own
# CNDF 3), [a0] is 1; the arms and readings: f4.md thirty-third.  Was
# {'matched': 146682101, 'words': 815021547, 'kinds': 152, 'stop': ('pimf',
# 146682101, 'e0002de6', 'read_variable'), 'held': '10 words, A 8 written'}
# F4 thirty-second milestone (2026-12-18): 58619151 -> 146682101 (0e0c
# read as the VECT4o row, W1d := MDR1, the word of 0e0b's reading; pimf's
# b_vector_element REFo arms for VECT4o and VECT0o, new_vector 0 and 7,
# execute at the run-out with crr 0, two get_value arms, read_variable's
# chain of two to an atomic REFx and the VECT5o shared row, the deref
# bound, scsi's waiting send R0e, the long-vector page edge n - 1, the
# run-out before a pending slit event and its high-priority exit,
# switch_on_constant's W10).  The stop is read_variable on a chain of two
# REFo to an unbound variable (f4.md thirty-second); was {'matched':
# 58619151, 'words': 324717930, 'stop': ('pimf', 58619151, 'e000319f',
# 'b_vector_element'), 'held': 'STOP 0e0c: select d (WRBF clear) with EM1
# 1d: not decided'}
# F4 thirty-first milestone (2026-12-16): 35408447 -> 58619151 (the
# run-out reads a VECT3o foster parent through [b], 2251-2256; W10 from
# held words: string_operation 540d / 5430, enqueue_goal 4c00, suspend /
# otherwise 1c08; new_string 65-256 cells; b_vector_element's chain of two
# REFo to a FLT; string fails on a FLT; suspend's slit arm with the packet
# bit).  The stop is a b_vector_element element pimf does not read, where
# ref/pu itself stops on an undecided select (0e0c, EM1 1d).
# F4 thirtieth milestone (2026-12-16): 23385567 -> 35408447 (owner decision
# 2026-12-16: 30c0's CNDF 2 on L >> 8 read by 30c1's return, so records of
# 256 words or more go on no free list; the (10 : d) refill, fp_load at the
# quota, a get_value arm, the host room test without the OURS floor, the
# host's drain of its entry, new_vector 5, the XR shadow through
# read_variable's REFx arms; the stop is a crr run-out whose goal holds no
# foster parent in cell 14: f4.md thirtieth); was {'matched': 23385567,
# 'words': 132243332, 'stop': ('pimf', 23385567, 'e000198d',
# 'collect_value'), 'held': '18 words, A none written'}
# F4 twenty-ninth milestone (2026-12-15): 19303640 -> 23385567 (the
# mixed-entry wake, five pimf arms, wait_value's ODSF 2 entry; the stop is a
# string record of 1910 words that two readings class differently, an owner
# question: f4.md twenty-ninth, part 2)
# F4 twenty-eighth milestone (2026-12-14): 13476457 -> 19303640 (the merger
# reuse arm's loop, then about forty pimf arms and readings: f4.md
# "twenty-eighth"); was {'matched': 13476457, 'words': 75621697, 'stop':
# ('pimf', 13476457, 'e0002c07', 'get_bound_value'), 'held': '159 words'}
# F4 twenty-seventh milestone (2026-12-13): 13474512 -> 13476457 (owner
# decision 35: 0d94 cases on 0dc0's held set-up; set_vector_element's V
# two REFo away, REFx chains to a variable, b_vector_element's suspension,
# an arity-12 goal save; f4.md twenty-seventh); stop get_bound_value on a
# merger input bound to a message list of more than one cons (the reuse
# arm, not run); was 13474512 / 75605414 / set_vector_element
# F4 twenty-sixth milestone (2026-12-13): 2730960 -> 13474512 (decision
# 34's XR shadow past wait_value; then the run-out's budget exit, W10
# carried through the packet arms, new_module past 1000, and size rules;
# f4.md twenty-sixth); was 2730960 / 15696109 / wait_value
# F4 twenty-fifth milestone (2026-12-12): 760052 -> 2730960 (decision 31's
# unbound row for b_shift_left / b_shift_right, the arms of f4.md's
# twenty-fifth section); before: 760052, 4431447 words, 150 kinds, stop
# pimf b_shift_left (8 words, A none written)
# '_from': N: the injection is switched on at the recorded run's checkpoint N
# (a word read early that decides late: a run from its first execution would
# take hours; the stop is the first one after N, not the first of the route).
# '_limit': N: the run ends at instruction N at the latest.
# --injections: each run in its own process; the summary fields it must
# show (OBSERVED 2026-12-08, F4 second milestone).  '_boot': on ipl:boot/0
# (--boot); a name with '@boot' is the same injection pinned on that entry
# too; '_mode': a SYNTHETIC mode (--string-ops / --to-processor), pinned
# by its verdict ('caught': the mode's own check fails).  Not caught, and so not pinned:
# pimf_to_proc_any_pe (the other-PE arm: the held words stop at 4c75,
# CNDF 1, before any compare; f4.md); pimf_scsi_fep_tail_const (F4
# nineteenth: the packet tail's PE number read from PENO, which is the
# constant 0 the injection writes on this machine); F4 twentieth:
# off_di_rem_jr (63d8: jr already 0 from 63a7).  F4 twenty-first:
# data_in_words_zero, new_vector_susp_cont_off / _getv_off now caught and
# pinned on boot; not caught on boot/0 (the route does not reach them):
# off_scsi_copy_cnd1 / _jmpf8, pimf_scsi_copy_off, pimf_gi_chain2_free_off,
# pimf_read_refx_refo_off (caught by f4_segments 516267 until the twenty-third
# milestone; since then caught nowhere: rv_shared pre-empts the arm), pimf_merge_refill_r03, pimf_smv_unbound_o_off,
# off_mid_unlink_s2 (f4_arms), sr_lz_sign.  F4 twenty-second: pimf_eex_crr_goal
# (boot/0 never meets execute_external with an INTo crr; F4 twenty-third: also
# not on boot/0, caught by f4_segments 1282 / 2000 only: pimf_scsi_cmd_vectx_off,
# pimf_scsi_copy_out_too, pimf_gv_vv_xrefx_off, pimf_gv_xrefx_hook_var_off,
# pimf_merger_out_hookx_off, pimf_rv_shared_1c_off; f4_segments 1282 /
# 2000 catch it, PROJ_INJECT eex_crr_goal).  code210_unlaid is caught since the
# seventh milestone (the goal at 210 dispatched at instruction 275).
INJECT = {
    'code210_unlaid': {'matched': 275, 'stop': ('pimf', 275, '00000210', '?'), 'end_diff': 0},
    'off_enq_slit_shift': {'matched': 266, 'stop': ('ref/pu', 266, 'e00039db', 'enqueue_goal'), 'end_diff': 0},
    'off_eex_slit_shift': {'matched': 273, 'stop': ('ref/pu', 273, 'e00039e2', 'execute_external'), 'end_diff': 7},
    'off_eex_slit_frame': {'matched': 273, 'stop': ('ref/pu', 273, 'e00039e2', 'execute_external'), 'end_diff': 0},
    'pimf_enq_slit_bit18': {'matched': 266, 'stop': ('pimf', 266, 'e00039db', 'enqueue_goal'), 'end_diff': 0},
    'pimf_eex_slit_label': {'matched': 273, 'stop': ('DIFF', 273, 'e00039e2', 'execute_external'), 'end_diff': 1},
    'pimf_proceed_empty_off': {'matched': 276, 'stop': ('pimf', 276, '00000211', 'proceed'), 'end_diff': 1},
    'off_put_vector': {'matched': 335, 'stop': ('ref/pu', 335, 'e00036cb', 'put_vector'), 'end_diff': 5},
    'off_pv_shift': {'matched': 335, 'stop': ('ref/pu', 335, 'e00036cb', 'put_vector'), 'end_diff': 4},
    'off_pv_prior': {'matched': 335, 'stop': ('ref/pu', 335, 'e00036cb', 'put_vector'), 'end_diff': 3},
    'off_pv_jr': {'matched': 335, 'stop': ('DIFF', 335, 'e00036cb', 'put_vector'), 'end_diff': 3},
    'off_pv_multiway': {'matched': 335, 'stop': ('ref/pu', 335, 'e00036cb', 'put_vector'), 'end_diff': 2},
    'off_pv_s2_imm': {'matched': 335, 'stop': ('ref/pu', 335, 'e00036cb', 'put_vector'), 'end_diff': 3},
    'pimf_put_vector_off': {'matched': 335, 'stop': ('pimf', 335, 'e00036cb', 'put_vector'), 'end_diff': 0},
    'off_rv_imm_row': {'matched': 370, 'stop': ('ref/pu', 370, 'e0003a7b', 'read_variable'), 'end_diff': 0},
    'pimf_collect_v6_off': {'matched': 376, 'stop': ('pimf', 376, 'e0003a81', 'collect_vector'), 'end_diff': 0},
    'f4_jr_off': {'matched': 51, 'stop': ('ref/pu', 51, 'e0002358', 'new_string'), 'end_diff': 2},
    'f4_jr_plus1': {'matched': 51, 'stop': ('DIFF', 51, 'e0002358', 'new_string'), 'end_diff': 4},
    'f4_multiway_off': {'matched': 51, 'stop': ('ref/pu', 51, 'e0002358', 'new_string'), 'end_diff': 2},
    'f4_prior_off': {'matched': 51, 'stop': ('ref/pu', 51, 'e0002358', 'new_string'), 'end_diff': 2},
    'f4_shift_off': {'matched': 51, 'stop': ('ref/pu', 51, 'e0002358', 'new_string'), 'end_diff': 2},
    'no_written_cells': {'matched': 73, 'stop': ('DIFF', 73, 'e0002375', 'proceed'), 'end_diff': 6},
    'off_boot_adf3': {'_boot': True, 'matched': 3, 'stop': ('ref/pu', 3, 'e0001e84', 'predicate_to_code')},
    'off_enqueue_goal_to_processor': {'matched': 83, 'stop': ('ref/pu', 83, 'e00014ab', 'enqueue_goal_to_processor'), 'end_diff': 4},
    'off_gi_mrb_reg': {'matched': 177, 'stop': ('DIFF', 177, 'e00039a6', 'get_integer'), 'end_diff': 1},
    'off_sonv_cancel_mdr2': {'matched': 110, 'stop': ('DIFF', 110, 'e00014b4', 'switch_on_non_vector'), 'end_diff': 0},
    'off_string_operation': {'matched': 71, 'stop': ('ref/pu', 71, 'e0002372', 'string_operation'), 'end_diff': 8},
    'off_strop_cnd1': {'matched': 71, 'stop': ('ref/pu', 71, 'e0002372', 'string_operation'), 'end_diff': 8},
    'off_strop_ir': {'matched': 71, 'stop': ('ref/pu', 71, 'e0002372', 'string_operation'), 'end_diff': 8},
    'off_strop_jmpf8': {'matched': 71, 'stop': ('ref/pu', 71, 'e0002372', 'string_operation'), 'end_diff': 8},
    'off_strop_jr': {'matched': 71, 'stop': ('DIFF', 71, 'e0002372', 'string_operation'), 'end_diff': 1},
    'off_strop_multiway': {'matched': 71, 'stop': ('ref/pu', 71, 'e0002372', 'string_operation'), 'end_diff': 8},
    'off_strop_pull': {'matched': 71, 'stop': ('DIFF', 71, 'e0002372', 'string_operation'), 'end_diff': 0},
    'off_strop_rfar': {'matched': 71, 'stop': ('DIFF', 71, 'e0002372', 'string_operation'), 'end_diff': 0},
    'off_strop_shift': {'matched': 71, 'stop': ('ref/pu', 71, 'e0002372', 'string_operation'), 'end_diff': 8},
    'off_strop_sub1': {'matched': 71, 'stop': ('ref/pu', 71, 'e0002372', 'string_operation'), 'end_diff': 8},
    'off_toproc_const': {'matched': 83, 'stop': ('ref/pu', 83, 'e00014ab', 'enqueue_goal_to_processor'), 'end_diff': 4},
    'off_toproc_shift': {'matched': 83, 'stop': ('ref/pu', 83, 'e00014ab', 'enqueue_goal_to_processor'), 'end_diff': 4},
    'pmp_pes_zero': {'matched': 2030, 'order_diff': 102},    # F4 thirty-third: [a0] 0, the older boot
    'order_skip': {'matched': 2133, 'order_diff': 0},   # F4 thirty-third (re-observed): was 2030
    # F4 eighth milestone: create_shoen's readings, form and decision 12's
    # D-code cell, on ipl:boot/0 (the held words alone at 27; OBSERVED)
    'off_cs_cnd1': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen')},  # F4 ninth: pimf's create_shoen compares it (was the held words' stop)
    'off_cs_shift': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen')},  # F4 ninth: pimf's create_shoen compares it (was the held words' stop)
    'off_cs_adf3': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen')},  # F4 ninth: pimf's create_shoen compares it (was the held words' stop)
    'off_cs_sub1': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen')},  # F4 ninth: pimf's create_shoen compares it (was the held words' stop)
    'off_cs_pull': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 1},  # F4 ninth: pimf's create_shoen compares it (was the held words' stop)
    'off_create_shoen': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen')},  # F4 ninth: pimf's create_shoen compares it (was the held words' stop)
    'dcode_apply_unlaid': {'_boot': True, 'matched': 27,
                           'held': 'STOP 4ef3: ALU input from a read of memory never written (AS1F 4, AS2F 1)'},
    'scsi_pool_unbuilt': {'matched': 377, 'held': 'STOP 61fe: ALU input from a read of memory never written (AS1F 4, AS2F 1)'},
    # F4 ninth milestone (OBSERVED): the network table, the packet builder's
    # readings, the zero word and pimf's FEP command each left out / wrong
    'net_unlaid': {'matched': 377, 'stop': ('pimf', 377, 'e0003a82', 'scsi_command'),
                   'held': 'STOP 46bf: ALU input from a read of memory never written (AS1F 6, AS2F 3)'},
    'off_fep_pkt_shift': {'matched': 377, 'stop': ('ref/pu', 377, 'e0003a82', 'scsi_command'), 'end_diff': 21},
    'off_fep_pkt_cnd1': {'matched': 377, 'stop': ('ref/pu', 377, 'e0003a82', 'scsi_command'), 'end_diff': 20},
    'off_zero_nop': {'matched': 377, 'stop': ('ref/pu', 377, 'e0003a82', 'scsi_command'), 'end_diff': 11},
    'pimf_scsi_fep_off': {'matched': 377, 'stop': ('pimf', 377, 'e0003a82', 'scsi_command'),
                          'held': '576 words, A 0,2,4,9 written'},
    # F4 ninth (OBSERVED): pimf's create_shoen off (the old stop), and E1's
    # weight not subtracted (15a3-15a5: a000c401 differs)
    'pimf_create_shoen_off': {'_boot': True, 'matched': 27, 'stop': ('pimf', 27, 'e0003cc1', 'create_shoen'),
                              'held': '423 words, A 0,1 written'},
    # R03 off: NOT caught on boot/0 (the refill sets -1 after it); the three
    # sweep segments 193102595 / 602 / 789 catch it (DIFF r 3)
    # F4 eleventh: NOT caught on ipl:boot/0 (R1b's refill sets R03 after it, as the
    # arm's note says; the sweep segments 193102595 / 602 / 789 discriminate it)
    'pimf_create_shoen_r03_off': {'_boot': True, 'matched': 1699, 'stop': ('DIFF', 1699, 'e0003cc1', 'create_shoen')},   # 14th: boot/0 now reaches the second create_shoen (was 126, 2f1)
    'pimf_create_shoen_no_weight': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'),
                                    'end_diff': 1},
    # F4 tenth milestone (OBSERVED): 0950's set-up left out (the ninth
    # milestone's held stop), pimf's var-var and hook-var arms off / the
    # other direction, and pimf's new_atom taking the fast arm on an INT
    'off_gv_vv_cts': {'matched': 378, 'stop': ('ref/pu', 378, 'e0003a84', 'get_value'), 'end_diff': 1},
    'pimf_gv_var_var_off': {'matched': 378, 'stop': ('pimf', 378, 'e0003a84', 'get_value'),
                            'held': '16 words, A none written'},
    'pimf_gv_var_var_swap': {'matched': 378, 'stop': ('DIFF', 378, 'e0003a84', 'get_value'), 'end_diff': 2},
    'pimf_gv_hook_var_off': {'matched': 381, 'stop': ('pimf', 381, 'e0003a87', 'get_value'),
                             'held': '25 words, A none written'},
    'pimf_gv_hook_var_swap': {'matched': 381, 'stop': ('DIFF', 381, 'e0003a87', 'get_value'), 'end_diff': 2},
    'off_fp_frame': {'_boot': True, 'matched': 33, 'stop': ('ref/pu', 33, '00000201', 'proceed'), 'end_diff': 0},
    'pimf_fp_park_off': {'_boot': True, 'matched': 33, 'stop': ('pimf', 33, '00000201', 'proceed'),
                         'held': '116 words, A none written'},
    'off_pop32_plain': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 3},
    'pimf_shoen_ref': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 3},
    # F4 eleventh: start_shoen is compared now, so its held words' stop at 2c05 is a ref/pu stop
    'off_ss_old_tdar': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 21},
    # F4 eleventh: with decision 8 applied the held words run the slow arm,
    # so the fast arm's INT 0 'atom' is a DIFF (was a ref/pu stop, end_diff 2)
    'pimf_new_atom_slow_off': {'matched': 896, 'stop': ('DIFF', 896, 'e0002bb4', 'new_atom'), 'end_diff': 13},
    # F4 eleventh milestone (decision 14 item 1)
    'blt_unlaid': {'matched': 896, 'stop': ('pimf', 896, 'e0002bb4', 'new_atom'),
                   'held': 'STOP 4e8a: CNDF 1 (condition not known)'},
    'pimf_new_atom_defer_off': {'matched': 896, 'stop': ('pimf', 896, 'e0002bb4', 'new_atom'),
                                'held': '100 words, A 5 written'},
    'pimf_new_atom_r13_cell14': {'matched': 930, 'stop': ('DIFF', 930, 'e0002bb4', 'new_atom'), 'end_diff': 1},
    'pimf_new_atom_var_zero': {'matched': 896, 'stop': ('DIFF', 896, 'e0002bb4', 'new_atom'), 'end_diff': 1},
    'pimf_sized_refill_off': {'matched': 1051, 'stop': ('pimf', 1051, 'e0003493', 'put_vector_N[03]')},
    'pimf_sized_refill_seven': {'matched': 1051, 'stop': ('DIFF', 1051, 'e0003493', 'put_vector_N[03]'), 'end_diff': 2},
    'pimf_gv_vv_refx_off': {'matched': 1433, 'stop': ('pimf', 1433, 'e0003521', 'get_value')},
    'pimf_gv_vv_refx_plain': {'matched': 1433, 'stop': ('DIFF', 1433, 'e0003521', 'get_value'), 'end_diff': 1},
    'pimf_free_pop_vect0x_off': {'matched': 1572, 'stop': ('pimf', 1572, 'e0003cc1', 'create_shoen')},
    'pimf_slit_refill_off': {'matched': 1577, 'stop': ('pimf', 1577, 'e0003cc7', 'execute')},
    # decision 14 item 3: start_shoen (ipl:boot/0 44)
    'off_ss_bitmap_const': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 18},
    'off_ss_pe_shift': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 18},
    'off_ss_ttv': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 0},
    'off_ss_cnd1': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 18},
    'off_ss_dr_prev_alu': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 15},
    'off_ss_jmpf8': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 12},
    'off_ss_v2t': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 18},
    'pimf_start_shoen_off': {'_boot': True, 'matched': 44, 'stop': ('pimf', 44, 'e0003d8b', 'start_shoen'),
                             'held': '228 words, A none written'},
    'pimf_start_shoen_weight_off': {'_boot': True, 'matched': 44, 'stop': ('DIFF', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 1},
    'pimf_start_shoen_w10_off': {'_boot': True, 'matched': 44, 'stop': ('pimf', 44, 'e0003d8b', 'start_shoen')},
    'pimf_start_shoen_w10_nil': {'_boot': True, 'matched': 44, 'stop': ('DIFF', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 1},
    'pimf_scsi_fep_goal_ref': {'matched': 377, 'stop': ('DIFF', 377, 'e0003a82', 'scsi_command'), 'end_diff': 3},
    'peno_unlaid': {'matched': 83, 'stop': ('pimf', 83, 'e00014ab', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'pimf_big_off': {'matched': 51, 'stop': ('pimf', 51, 'e0002358', 'new_string'), 'end_diff': 0},
    'pimf_big_r1f': {'matched': 51, 'stop': ('DIFF', 51, 'e0002358', 'new_string'), 'end_diff': 0},
    'pimf_merger_vect_off': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 257
    'pimf_bind_hook_off': {'matched': 126, 'stop': ('pimf', 126, 'e00014c5', 'get_bound_value'), 'end_diff': 0},
    'pimf_collect_v2_off': {'matched': 155, 'stop': ('pimf', 155, 'e0003a26', 'collect_vector'), 'end_diff': 0},
    'pimf_collect_v3_off': {'matched': 190, 'stop': ('pimf', 190, 'e00014e1', 'collect_vector'), 'end_diff': 0},
    'pimf_crr_tag_goal': {'_boot': True, 'matched': 12, 'stop': ('DIFF', 12, 'e0001e8e', 'enqueue_goal_external')},
    'pimf_prs_other_reg_off': {'matched': 163, 'stop': ('pimf', 163, 'e0003a2e', 'put_reused_structure'), 'end_diff': 0},
    'pimf_put_int_no_sign': {'_boot': True, 'matched': 25, 'stop': ('pimf', 25, 'e0003cbf', 'put_integer')},
    'pimf_read_hooked_off': {'matched': 113, 'stop': ('pimf', 113, 'e00014b8', 'read_variable'), 'end_diff': 0},
    'pimf_read_refx_atomic_off': {'matched': 186, 'stop': ('DIFF', 186, 'e00014dd', 'read_variable'), 'end_diff': 1},
    'pimf_sonv_bound_ref_off': {'matched': 110, 'stop': ('pimf', 110, 'e00014b4', 'switch_on_non_vector'), 'end_diff': 0},
    'pimf_suspend_13_14_off': {'matched': 102, 'stop': ('DIFF', 102, 'e0003a54', 'otherwise'), 'end_diff': 1},
    'pimf_suspend_13_14_off@boot': {'_boot': True, 'matched': 20, 'stop': ('DIFF', 20, 'e00020ea', 'suspend'), 'end_diff': 1},   # F4 thirty-third (route): was 20 DIFF suspend
    'pimf_suspend_link_off': {'matched': 102, 'stop': ('DIFF', 102, 'e0003a54', 'otherwise'), 'end_diff': 1},
    'pimf_suspend_link_off@boot': {'_boot': True, 'matched': 20, 'stop': ('DIFF', 20, 'e00020ea', 'suspend'), 'end_diff': 1},   # F4 thirty-third (route): was 20 DIFF suspend
    'pimf_two_ref_off': {'_boot': True, 'matched': 3, 'stop': ('pimf', 3, 'e0001e84', 'predicate_to_code')},
    'pimf_wait_atom_reg_x': {'matched': 114, 'stop': ('DIFF', 114, 'e00014b9', 'wait_atom[06]'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 114
    'pimf_wait_unbound_off': {'_boot': True, 'matched': 19, 'stop': ('pimf', 19, 'e00020e6', 'wait')},
    'pimf_wait_vect_pass_off': {'matched': 144, 'stop': ('pimf', 144, 'e0003a1b', 'wait_vector_N[04]'), 'end_diff': 0},
    'pimf_walk_r03_plain': {'_boot': True, 'matched': 12, 'stop': ('DIFF', 12, 'e0001e8e', 'enqueue_goal_external')},
    'pimf_wmv_int_off': {'matched': 159, 'stop': ('pimf', 159, 'e0003a2a', 'write_marked_value'), 'end_diff': 0},
    'set_integer_plus1': {'matched': 23, 'stop': ('DIFF', 23, 'e0001eb0', 'set_integer'), 'end_diff': 1},
    'strop_jr_plus1': {'matched': 71, 'stop': ('DIFF', 71, 'e0002372', 'string_operation'), 'end_diff': 1},
    # pimf's string_operation and enqueue_goal_to_processor arms the run's
    # one shape does not discriminate: caught by the SYNTHETIC cases
    # F4 twelfth milestone (OBSERVED 2026-12-10): the packet event arm's readings,
    # pimf arm and (10 : 9); off_pk_dispatch5 is not caught (f4.md), not pinned
    'off_pk_cnd1': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_cnd1@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_shift': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_shift@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_sub1': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_sub1@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_dr': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_dr@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_s2imm': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_s2imm@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_jr': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_jr@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_dispatch': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_dispatch@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_mcf30': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_mcf30@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_tag0': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 21},
    'off_pk_tag0@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 21},
    'off_pk_weight_cnd1': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_weight_cnd1@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 23},
    'off_pk_weight_adf3': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 22},
    'off_pk_weight_adf3@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 22},
    'off_pk_mcf30_end': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 21},
    'off_pk_mcf30_end@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 21},
    'off_pk_pstr_sub1': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 20},
    'off_pk_pstr_sub1@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 20},
    'off_pk_loop_shift': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 11},
    'off_pk_loop_shift@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 11},
    'off_pk_id_shift': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 10},
    'off_pk_id_shift@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 10},
    'off_pk_scan_prior': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 8},
    'off_pk_scan_prior@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 8},
    'off_pk_scan_shift': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 8},
    'off_pk_scan_shift@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 8},
    'off_pk_jmpf8': {'matched': 1592, 'stop': ('ref/pu', 1592, '00000201', 'proceed'), 'end_diff': 0},
    'off_pk_jmpf8@boot': {'_boot': True, 'matched': 47, 'stop': ('ref/pu', 47, '00000201', 'proceed'), 'end_diff': 0},
    'pimf_pk_arm_off': {'matched': 1592, 'stop': ('pimf', 1592, '00000201', 'proceed'), 'end_diff': 0},
    'pimf_pk_arm_off@boot': {'_boot': True, 'matched': 47, 'stop': ('pimf', 47, '00000201', 'proceed'), 'end_diff': 0},
    'pimf_pk_load_off': {'matched': 1592, 'stop': ('DIFF', 1592, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_pk_load_off@boot': {'_boot': True, 'matched': 47, 'stop': ('DIFF', 47, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_pk_wtc_off': {'matched': 1592, 'stop': ('DIFF', 1592, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_pk_wtc_off@boot': {'_boot': True, 'matched': 47, 'stop': ('DIFF', 47, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_pk_req_type': {'matched': 1592, 'stop': ('pimf', 1592, '00000201', 'proceed'), 'end_diff': 14},
    'pimf_pk_req_type@boot': {'_boot': True, 'matched': 47, 'stop': ('pimf', 47, '00000201', 'proceed'), 'end_diff': 14},
    'pimf_pk_bitmap_off': {'matched': 1592, 'stop': ('pimf', 1592, '00000201', 'proceed'), 'end_diff': 16},
    'pimf_pk_bitmap_off@boot': {'_boot': True, 'matched': 47, 'stop': ('pimf', 47, '00000201', 'proceed'), 'end_diff': 16},
    'pimf_pk_report_started': {'matched': 1592, 'stop': ('DIFF', 1592, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_pk_report_started@boot': {'_boot': True, 'matched': 47, 'stop': ('DIFF', 47, '00000201', 'proceed'), 'end_diff': 1},
    'cell9_unlaid': {'matched': 1592, 'stop': ('pimf', 1592, '00000201', 'proceed'), 'end_diff': 2, 'held': 'STOP 4833: ALU input from a read of memory never written (AS1F 2, AS2F 0)'},
    'cell9_unlaid@boot': {'_boot': True, 'matched': 47, 'stop': ('pimf', 47, '00000201', 'proceed'), 'end_diff': 2},
    # F4 twelfth milestone, item 2: add_shoen_resource's body (OBSERVED 2026-12-10)
    'off_asr_cnd1': {'matched': 1676, 'stop': ('ref/pu', 1676, 'e0003dab', 'add_shoen_resource'), 'end_diff': 26},
    'off_asr_cnd1@boot': {'_boot': True, 'matched': 122, 'stop': ('ref/pu', 122, 'e0003dab', 'add_shoen_resource'), 'end_diff': 26},
    'off_asr_ovf': {'matched': 1676, 'stop': ('ref/pu', 1676, 'e0003dab', 'add_shoen_resource'), 'end_diff': 25},
    'off_asr_ovf@boot': {'_boot': True, 'matched': 122, 'stop': ('ref/pu', 122, 'e0003dab', 'add_shoen_resource'), 'end_diff': 25},
    'off_asr_borrow': {'matched': 1676, 'stop': ('DIFF', 1676, 'e0003dab', 'add_shoen_resource'), 'end_diff': 2},
    'off_asr_borrow@boot': {'_boot': True, 'matched': 122, 'stop': ('DIFF', 122, 'e0003dab', 'add_shoen_resource'), 'end_diff': 2},
    'pimf_asr_arm_off': {'matched': 1676, 'stop': ('pimf', 1676, 'e0003dab', 'add_shoen_resource'), 'end_diff': 0},
    'pimf_asr_arm_off@boot': {'_boot': True, 'matched': 122, 'stop': ('pimf', 122, 'e0003dab', 'add_shoen_resource'), 'end_diff': 0},
    'pimf_asr_borrow_off': {'matched': 1676, 'stop': ('DIFF', 1676, 'e0003dab', 'add_shoen_resource'), 'end_diff': 2},
    'pimf_asr_borrow_off@boot': {'_boot': True, 'matched': 122, 'stop': ('DIFF', 122, 'e0003dab', 'add_shoen_resource'), 'end_diff': 2},
    'pimf_asr_weight_off': {'matched': 1676, 'stop': ('DIFF', 1676, 'e0003dab', 'add_shoen_resource'), 'end_diff': 1},
    'pimf_asr_weight_off@boot': {'_boot': True, 'matched': 122, 'stop': ('DIFF', 122, 'e0003dab', 'add_shoen_resource'), 'end_diff': 1},
    # (twelfth: the held words alone stopped at 1020; since the thirteenth
    # pimf runs %supply_resource, so the ref/pu side stops there)
    'off_sr_ovf': {'matched': 1679, 'stop': ('ref/pu', 1679, '00000201', 'proceed'), 'end_diff': 16},
    'off_sr_ovf@boot': {'_boot': True, 'matched': 125, 'stop': ('ref/pu', 125, '00000201', 'proceed'), 'end_diff': 16},
    # F4 thirteenth milestone: %supply_resource and the arm's exit (OBSERVED
    # 2026-12-10).  Not caught, and so not pinned: sr_lz_sign (1020's
    # alf_less_zero as the sign bit alone: neither instance overflows)
    'off_sr_lz': {'matched': 1679, 'stop': ('ref/pu', 1679, '00000201', 'proceed'), 'end_diff': 16},
    'off_sr_lz@boot': {'_boot': True, 'matched': 125, 'stop': ('ref/pu', 125, '00000201', 'proceed'), 'end_diff': 16},
    'pimf_sr_arm_off': {'matched': 1679, 'stop': ('pimf', 1679, '00000201', 'proceed'), 'end_diff': 2},
    'pimf_sr_arm_off@boot': {'_boot': True, 'matched': 125, 'stop': ('pimf', 125, '00000201', 'proceed'), 'end_diff': 2},
    'pimf_sr_flag_off': {'matched': 1679, 'stop': ('pimf', 1679, '00000201', 'proceed'), 'end_diff': 12},
    'pimf_sr_flag_off@boot': {'_boot': True, 'matched': 125, 'stop': ('pimf', 125, '00000201', 'proceed'), 'end_diff': 12},
    'pimf_sr_resume_off': {'matched': 1679, 'stop': ('DIFF', 1679, '00000201', 'proceed'), 'end_diff': 6},
    'pimf_sr_resume_off@boot': {'_boot': True, 'matched': 125, 'stop': ('DIFF', 125, '00000201', 'proceed'), 'end_diff': 6},
    'pimf_sr_rerequest_off': {'matched': 1679, 'stop': ('DIFF', 1679, '00000201', 'proceed'), 'end_diff': 11},   # F4 thirty-third (re-observed): was 1679
    'pimf_sr_rerequest_off@boot': {'_boot': True, 'matched': 125, 'stop': ('DIFF', 125, '00000201', 'proceed'), 'end_diff': 11},   # F4 thirty-third (route): was 125 pimf proceed
    'pimf_sr_cc_off': {'matched': 1679, 'stop': ('DIFF', 1679, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_sr_cc_off@boot': {'_boot': True, 'matched': 125, 'stop': ('DIFF', 125, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_rr_supply_off': {'matched': 1679, 'stop': ('pimf', 1679, '00000201', 'proceed'), 'end_diff': 23},
    'pimf_rr_supply_off@boot': {'_boot': True, 'matched': 125, 'stop': ('pimf', 125, '00000201', 'proceed'), 'end_diff': 23},
    'pimf_pk_exit_high_off': {'matched': 1679, 'stop': ('pimf', 1679, '00000201', 'proceed'), 'end_diff': 16},
    'pimf_pk_exit_high_off@boot': {'_boot': True, 'matched': 125, 'stop': ('pimf', 125, '00000201', 'proceed'), 'end_diff': 16},
    # F4 fourteenth milestone (OBSERVED 2026-12-10): decision 17's cells,
    # apply's readings (each off: ref/pu stops at the apply instruction 2f1
    # itself, the held words not run to their end) and the arms past 2f1.
    # Not caught by either counted run, so not pinned here:
    # pimf_smv_unbound_o_off (f4_arms smv_refo_unbound: f4_arms INJECT) and
    # pimf_merge_refill_r03 (seen only by the segment from goal start 74 at
    # +1610, as the DIFF r 3 before the fix); an '@boot' entry only where the
    # boot/0 run is moved too
    'apply_unlaid': {'matched': 1680, 'stop': ('pimf', 1680, '000002f1', '?'), 'end_diff': 0},
    'apply_unlaid@boot': {'_boot': True, 'matched': 126, 'stop': ('pimf', 126, '000002f1', '?'), 'end_diff': 0},
    'apply_cont_off': {'matched': 1681, 'stop': ('pimf', 1681, '000002f2', '?'), 'end_diff': 0},
    'apply_cont_off@boot': {'_boot': True, 'matched': 127, 'stop': ('pimf', 127, '000002f2', '?'), 'end_diff': 0},
    'dcode_apply_unlaid': {'matched': 1572, 'stop': ('pimf', 1572, 'e0003cc1', 'create_shoen'), 'end_diff': 0},
    'dcode_apply_unlaid@boot': {'_boot': True, 'matched': 27, 'stop': ('pimf', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 0},
    'off_ap_size_ttv': {'matched': 1680, 'stop': ('ref/pu', 1680, '000002f1', 'apply'), 'end_diff': 11},
    'off_ap_size_ttv@boot': {'_boot': True, 'matched': 126, 'stop': ('ref/pu', 126, '000002f1', 'apply'), 'end_diff': 5},
    'off_ap_cancel_mdr2': {'matched': 1680, 'stop': ('ref/pu', 1680, '000002f1', 'apply'), 'end_diff': 11},
    'off_ap_cancel_mdr2@boot': {'_boot': True, 'matched': 126, 'stop': ('ref/pu', 126, '000002f1', 'apply'), 'end_diff': 5},
    'off_ap_slit_shift': {'matched': 1680, 'stop': ('ref/pu', 1680, '000002f1', 'apply'), 'end_diff': 11},
    'off_ap_slit_shift@boot': {'_boot': True, 'matched': 126, 'stop': ('ref/pu', 126, '000002f1', 'apply'), 'end_diff': 5},
    'off_ap_fp_const': {'matched': 1680, 'stop': ('ref/pu', 1680, '000002f1', 'apply'), 'end_diff': 10},
    'off_ap_fp_const@boot': {'_boot': True, 'matched': 126, 'stop': ('ref/pu', 126, '000002f1', 'apply'), 'end_diff': 4},
    'off_ap_argc_ttv': {'matched': 1680, 'stop': ('ref/pu', 1680, '000002f1', 'apply'), 'end_diff': 7},
    'off_ap_argc_ttv@boot': {'_boot': True, 'matched': 126, 'stop': ('ref/pu', 126, '000002f1', 'apply'), 'end_diff': 1},
    'off_ap_long_jmpf8': {'matched': 1680, 'stop': ('ref/pu', 1680, '000002f1', 'apply'), 'end_diff': 7},
    'off_ap_long_jmpf8@boot': {'_boot': True, 'matched': 126, 'stop': ('ref/pu', 126, '000002f1', 'apply'), 'end_diff': 1},
    'off_smv_mhook_r19': {'matched': 1703, 'stop': ('ref/pu', 1703, 'e0004405', 'set_marked_value'), 'end_diff': 2},
    'off_apply': {'matched': 1680, 'stop': ('ref/pu', 1680, '000002f1', 'apply'), 'end_diff': 11},
    'off_apply@boot': {'_boot': True, 'matched': 126, 'stop': ('ref/pu', 126, '000002f1', 'apply'), 'end_diff': 5},
    'off_supply_atom_number': {'matched': 1733, 'stop': ('ref/pu', 1733, 'e0004686', 'supply_atom_number'), 'end_diff': 7},
    'pimf_apply_off': {'matched': 1680, 'stop': ('pimf', 1680, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_off@boot': {'_boot': True, 'matched': 126, 'stop': ('pimf', 126, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_free_off': {'matched': 1680, 'stop': ('DIFF', 1680, '000002f1', 'apply'), 'end_diff': 2},
    'pimf_apply_prio_r12': {'matched': 1680, 'stop': ('DIFF', 1680, '000002f1', 'apply'), 'end_diff': 1},
    'pimf_apply_prio_r12@boot': {'_boot': True, 'matched': 126, 'stop': ('DIFF', 126, '000002f1', 'apply'), 'end_diff': 1},
    'pimf_apply_crr_off': {'matched': 1680, 'stop': ('DIFF', 1680, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_crr_off@boot': {'_boot': True, 'matched': 126, 'stop': ('DIFF', 126, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_args_rev': {'matched': 1680, 'stop': ('DIFF', 1680, '000002f1', 'apply'), 'end_diff': 4},
    'pimf_proceed_crr_goal': {'matched': 1681, 'stop': ('DIFF', 1681, '00000214', 'proceed'), 'end_diff': 0},   # F4 16th: the apply continuation 212 -> 214 (decision 21)
    'pimf_proceed_crr_goal@boot': {'_boot': True, 'matched': 127, 'stop': ('DIFF', 127, '00000214', 'proceed'), 'end_diff': 0},
    'pimf_enq_cell13_off': {'matched': 1712, 'stop': ('DIFF', 1712, 'e000440e', 'enqueue_goal'), 'end_diff': 1},
    'pimf_enq_cell13_off@boot': {'_boot': True, 'matched': 140, 'stop': ('DIFF', 140, 'e0001ea5', 'enqueue_goal_external'), 'end_diff': 1},
    'pimf_egx_cached_off': {'matched': 1700, 'stop': ('pimf', 1700, 'e0004402', 'enqueue_goal_external'), 'end_diff': 0},
    'pimf_smv_mhook_o_off': {'matched': 1703, 'stop': ('pimf', 1703, 'e0004405', 'set_marked_value'), 'end_diff': 0},
    'pimf_push_prio_nonempty_off': {'matched': 1733, 'stop': ('pimf', 1733, 'e0004686', 'supply_atom_number'), 'end_diff': 2},
    'pimf_push_prio_same_off': {'matched': 1752, 'stop': ('pimf', 1752, 'e00046a3', 'get_bound_value'), 'end_diff': 24},   # F4 thirty-third (re-observed): was 1781
    'pimf_push_prio_same_off@boot': {'_boot': True, 'matched': 385, 'stop': ('pimf', 385, 'e00039d2', 'get_bound_value'), 'end_diff': 7},
    'pimf_supply_atom_off': {'matched': 1733, 'stop': ('pimf', 1733, 'e0004686', 'supply_atom_number'), 'end_diff': 0},
    'pimf_supply_wake_off': {'matched': 1733, 'stop': ('DIFF', 1733, 'e0004686', 'supply_atom_number'), 'end_diff': 4},
    'pimf_merger_close_off': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 1753
    'pimf_merger_close_r16_off': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 1753
    'pimf_gi_hook_off': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 1766
    'pimf_import_hash_noshift': {'matched': 1884, 'stop': ('DIFF', 1884, 'e0003cc1', 'create_shoen'), 'end_diff': 2},   # F4 thirty-third (re-observed): was 1781
    'pimf_import_hash_noshift@boot': {'_boot': True, 'matched': 1699, 'stop': ('DIFF', 1699, 'e0003cc1', 'create_shoen'), 'end_diff': 2},
    'pimf_ss_packet_ident_old': {'matched': 1900, 'stop': ('DIFF', 1900, 'e0003d8b', 'start_shoen'), 'end_diff': 2},   # F4 thirty-third (re-observed): was 1797
    'pimf_ss_packet_ident_old@boot': {'_boot': True, 'matched': 1715, 'stop': ('DIFF', 1715, 'e0003d8b', 'start_shoen'), 'end_diff': 2},
    'pimf_asr_parent_req_off': {'matched': 1978, 'stop': ('pimf', 1978, 'e0003dab', 'add_shoen_resource'), 'end_diff': 22},   # F4 thirty-third (re-observed): was 1875
    'pimf_asr_parent_req_off@boot': {'_boot': True, 'matched': 1802, 'stop': ('pimf', 1802, 'e0003dab', 'add_shoen_resource'), 'end_diff': 22},
    'pimf_asr_parent_pending_off': {'matched': 1978, 'stop': ('DIFF', 1978, 'e0003dab', 'add_shoen_resource'), 'end_diff': 1},   # F4 thirty-third (re-observed): was 1875
    'pimf_asr_parent_pending_off@boot': {'_boot': True, 'matched': 1802, 'stop': ('DIFF', 1802, 'e0003dab', 'add_shoen_resource'), 'end_diff': 1},
    'pimf_fp_load_low_off': {'matched': 1978, 'stop': ('DIFF', 1978, 'e0003dab', 'add_shoen_resource'), 'end_diff': 1},   # F4 thirty-third (re-observed): was 1875
    'pimf_fp_load_low_off@boot': {'_boot': True, 'matched': 1802, 'stop': ('DIFF', 1802, 'e0003dab', 'add_shoen_resource'), 'end_diff': 1},
    'pimf_new_atom_refill_off@boot': {'_boot': True, 'matched': 1057, 'stop': ('pimf', 1057, 'e0002bb4', 'new_atom'), 'end_diff': 0},
    'pimf_new_atom_cell13_off@boot': {'_boot': True, 'matched': 1057, 'stop': ('DIFF', 1057, 'e0002bb4', 'new_atom'), 'end_diff': 1},
    # F4 fifteenth milestone (the seven packets, allow_shoen_resource_report,
    # the child foster parent switch): each caught on both entries
    'pimf_pk_multi_off': {'matched': 1981, 'stop': ('pimf', 1981, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 1878
    'pimf_pk_multi_off@boot': {'_boot': True, 'matched': 1805, 'stop': ('pimf', 1805, '00000201', 'proceed'), 'end_diff': 0},
    'pimf_pk_ring_more_off': {'matched': 1981, 'stop': ('pimf', 1981, '00000201', 'proceed'), 'end_diff': 4},   # F4 thirty-third (re-observed): was 1878
    'pimf_pk_ring_more_off@boot': {'_boot': True, 'matched': 1805, 'stop': ('pimf', 1805, '00000201', 'proceed'), 'end_diff': 4},
    'pimf_pk_append_off': {'matched': 1981, 'stop': ('pimf', 1981, '00000201', 'proceed'), 'end_diff': 26},   # F4 thirty-third (re-observed): was 1878
    'pimf_pk_append_off@boot': {'_boot': True, 'matched': 1805, 'stop': ('pimf', 1805, '00000201', 'proceed'), 'end_diff': 26},
    'pimf_pk_short_off': {'matched': 1981, 'stop': ('pimf', 1981, '00000201', 'proceed'), 'end_diff': 46},   # F4 thirty-third (re-observed): was 1878
    'pimf_pk_short_off@boot': {'_boot': True, 'matched': 1805, 'stop': ('pimf', 1805, '00000201', 'proceed'), 'end_diff': 46},
    'pimf_pk_short_flag_off': {'matched': 1981, 'stop': ('DIFF', 1981, '00000201', 'proceed'), 'end_diff': 16},   # F4 thirty-third (re-observed): was 1878
    'pimf_pk_short_flag_off@boot': {'_boot': True, 'matched': 1805, 'stop': ('DIFF', 1805, '00000201', 'proceed'), 'end_diff': 16},
    'pimf_sr_distribute_off': {'matched': 1981, 'stop': ('pimf', 1981, '00000201', 'proceed'), 'end_diff': 49},   # F4 thirty-third (re-observed): was 1878
    'pimf_sr_distribute_off@boot': {'_boot': True, 'matched': 1805, 'stop': ('pimf', 1805, '00000201', 'proceed'), 'end_diff': 49},
    'pimf_sr_dist_flag_off': {'matched': 1981, 'stop': ('DIFF', 1981, '00000201', 'proceed'), 'end_diff': 1},   # F4 thirty-third (re-observed): was 1878
    'pimf_sr_dist_flag_off@boot': {'_boot': True, 'matched': 1805, 'stop': ('DIFF', 1805, '00000201', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 1805 pimf proceed
    'pimf_allow_arm_off': {'matched': 1989, 'stop': ('pimf', 1989, 'e0003d9f', 'allow_shoen_resource_report'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 1886
    'pimf_allow_arm_off@boot': {'_boot': True, 'matched': 1813, 'stop': ('pimf', 1813, 'e0003d9f', 'allow_shoen_resource_report'), 'end_diff': 0},
    'pimf_allow_state_off': {'matched': 1989, 'stop': ('DIFF', 1989, 'e0003d9f', 'allow_shoen_resource_report'), 'end_diff': 1},   # F4 thirty-third (re-observed): was 1886
    'pimf_allow_state_off@boot': {'_boot': True, 'matched': 1813, 'stop': ('DIFF', 1813, 'e0003d9f', 'allow_shoen_resource_report'), 'end_diff': 1},
    'pimf_allow_report_added': {'matched': 1989, 'stop': ('DIFF', 1989, 'e0003d9f', 'allow_shoen_resource_report'), 'end_diff': 1},   # F4 thirty-third (re-observed): was 1886
    'pimf_allow_report_added@boot': {'_boot': True, 'matched': 1813, 'stop': ('DIFF', 1813, 'e0003d9f', 'allow_shoen_resource_report'), 'end_diff': 1},
    'pimf_fp_switch_off': {'matched': 2044, 'stop': ('pimf', 2044, 'e00045a9', 'otherwise'), 'end_diff': 3},   # F4 thirty-third (re-observed): was 1941
    'pimf_fp_switch_off@boot': {'_boot': True, 'matched': 1877, 'stop': ('pimf', 1877, 'e0004534', 'suspend'), 'end_diff': 7},
    'pimf_fp_switch_nosave': {'matched': 2044, 'stop': ('DIFF', 2044, 'e00045a9', 'otherwise'), 'end_diff': 1},   # F4 thirty-third (re-observed): was 1941
    'pimf_fp_switch_nosave@boot': {'_boot': True, 'matched': 1877, 'stop': ('DIFF', 1877, 'e0004534', 'suspend'), 'end_diff': 1},
    'pimf_fp_vect3o_off': {'matched': 2049, 'stop': ('pimf', 2049, 'e0004421', 'suspend'), 'end_diff': 4},   # F4 thirty-third (re-observed): was 1946
    'pimf_fp_vect3o_off@boot': {'_boot': True, 'matched': 2075, 'stop': ('pimf', 2075, '00000211', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 1972 pimf proceed
    # owner decision 18 (2d2 / 213, the na_* readings, the runs to 202): each
    # on both entries
    'new_atom_unlaid': {'matched': 2050, 'stop': ('pimf', 2050, '000002d2', '?'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 1947
    'new_atom_unlaid@boot': {'_boot': True, 'matched': 2076, 'stop': ('pimf', 2076, '000002d2', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 1973 pimf ?
    'new_atom_cont_off': {'matched': 2051, 'stop': ('pimf', 2051, '000002d3', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 1948
    'new_atom_cont_off@boot': {'_boot': True, 'matched': 2077, 'stop': ('pimf', 2077, '000002d3', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1974 pimf new_vector
    'off_na_refill_w1d': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 2030
    'off_na_refill_w1d@boot': {'_boot': True, 'matched': 2091, 'stop': ('ref/pu', 2091, 'e0003cc1', 'create_shoen'), 'end_diff': 187},   # F4 thirty-third (route): was 1988 ref/pu create_shoen
    'off_na_event_shift': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 2030
    'off_na_event_shift@boot': {'_boot': True, 'matched': 2110, 'stop': ('ref/pu', 2110, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 2007 ref/pu proceed
    'off_na_suspend_shift': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 2030
    'off_na_suspend_shift@boot': {'_boot': True, 'matched': 2113, 'stop': ('ref/pu', 2113, 'e0003db2', 'otherwise'), 'end_diff': 12},   # F4 thirty-third (route): was 2010 ref/pu otherwise
    'pimf_fp_vect3o_same_off': {'matched': 2052, 'stop': ('pimf', 2052, '0000024c', 'proceed'), 'end_diff': 1},   # F4 thirty-third (re-observed): was 1949
    'pimf_fp_vect3o_same_off@boot': {'_boot': True, 'matched': 2078, 'stop': ('pimf', 2078, '0000024c', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 1975 pimf proceed
    'pimf_shoen_refill_off': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 2030
    'pimf_shoen_refill_off@boot': {'_boot': True, 'matched': 2091, 'stop': ('pimf', 2091, 'e0003cc1', 'create_shoen'), 'end_diff': 1},   # F4 thirty-third (route): was 1988 pimf create_shoen
    'pimf_pk_budget_off': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 2030
    'pimf_pk_budget_off@boot': {'_boot': True, 'matched': 2110, 'stop': ('DIFF', 2110, '00000201', 'proceed'), 'end_diff': 9},   # F4 thirty-third (route): was 2007 DIFF proceed
    'pimf_suspend_arm_off': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 2030
    'pimf_suspend_arm_off@boot': {'_boot': True, 'matched': 2113, 'stop': ('DIFF', 2113, 'e0003db2', 'otherwise'), 'end_diff': 10},   # F4 thirty-third (route): was 2010 DIFF otherwise
    'pimf_rr_supply_s1_off': {'matched': 2133, 'stop': ('idle', 2133, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 2030
    'pimf_rr_supply_s1_off@boot': {'_boot': True, 'matched': 2188, 'stop': ('pimf', 2188, '00000201', 'proceed'), 'end_diff': 12},   # F4 thirty-third (route): was 2085 pimf proceed
    'pimf_strop_low_first': {'_mode': '--string-ops', 'synth': 'caught'},
    'pimf_strop_r03_zero': {'_mode': '--string-ops', 'synth': 'caught'},
    'pimf_so_copy_off': {'_mode': '--string-ops', 'synth': 'caught'},   # F4 nineteenth: s1_mrb_on pimf-stop again
    'pimf_to_proc_cell13_off': {'_mode': '--to-processor', 'synth': 'caught'},
    'list_unifier_unlaid#cells': {'_mode': '--unifier-cells', 'synth': 'caught'},
    'unify_vector_unlaid#cells': {'_mode': '--unifier-cells', 'synth': 'caught'},
    'idle_proceed#cells': {'_mode': '--unifier-cells', 'synth': 'caught'},
    # F4 sixteenth milestone (owner decisions 19-22; OBSERVED 2026-12-11).
    # boot0's rows that only echoed its pin now end ('idle', 2027, ...);
    # wake_off and wake_no_slit end alike (the slit check needs both)
    'idle_unlaid': {'matched': 2133, 'stop': ('pimf', 2133, '00000202', '?'), 'end_diff': 0},   # F4 thirty-third (re-observed): was 2030
    'idle_unlaid@boot': {'_boot': True, 'matched': 2322, 'stop': ('pimf', 2322, '00000202', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 2219 pimf ?
    'idle_proceed': {'matched': 2133, 'stop': ('pimf', 2133, '00000202', 'proceed'), 'end_diff': 1},   # F4 thirty-third (re-observed): was 2030
    'idle_proceed@boot': {'_boot': True, 'matched': 2322, 'stop': ('pimf', 2322, '00000202', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 2219 pimf proceed
    'unify_vector_unlaid@boot': {'_boot': True, 'matched': 2824, 'stop': ('pimf', 2824, '0000021d', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 2721 pimf ?
    'list_unifier_unlaid@boot': {'_boot': True, '_limit': 1000000, 'matched': 1000000, 'words': 6147465, 'stop': None, 'end_diff': 0},   # F4 thirty-third: the first 1000000 instructions only; NOT caught here (the clean run has the same words); #cells catches it. Was run to 146682101, the same
    'wake_off@boot': {'_boot': True, 'matched': 2323, 'stop': ('idle', 2323, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 2220 idle execute
    'wake_no_slit@boot': {'_boot': True, 'matched': 2323, 'stop': ('idle', 2323, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 2220 idle execute
    'reply_unlaid@boot': {'_boot': True, 'matched': 2323, 'stop': ('pimf', 2323, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 2220 pimf proceed
    'pimf_exec_slit_zero_off@boot': {'_boot': True, 'matched': 2322, 'stop': ('DIFF', 2322, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 2219 DIFF execute
    'pimf_net_receive_off@boot': {'_boot': True, 'matched': 2323, 'stop': ('pimf', 2323, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 2220 pimf proceed
    'pimf_scsi_status_off@boot': {'_boot': True, 'matched': 2323, 'stop': ('pimf', 2323, '00000201', 'proceed'), 'end_diff': 14},   # F4 thirty-third (route): was 2220 pimf proceed
    'pimf_scsi_complete_off@boot': {'_boot': True, 'matched': 2323, 'stop': ('pimf', 2323, '00000201', 'proceed'), 'end_diff': 16},   # F4 thirty-third (route): was 2220 pimf proceed
    'pimf_scsi_goal_order@boot': {'_boot': True, 'matched': 4717, 'stop': ('DIFF', 4717, '00000201', 'proceed'), 'end_diff': 2},   # F4 thirty-third (route): was 4614 DIFF proceed
    'pimf_scsi_pool_off@boot': {'_boot': True, 'matched': 2323, 'stop': ('DIFF', 2323, '00000201', 'proceed'), 'end_diff': 2},   # F4 thirty-third (route): was 2220 DIFF proceed
    'pimf_gv_hook_chain_free_off@boot': {'_boot': True, 'matched': 2326, 'stop': ('DIFF', 2326, '00000210', 'get_value'), 'end_diff': 1},   # F4 thirty-third (route): was 2223 DIFF get_value
    'pimf_gv_atoms_equal_off@boot': {'_boot': True, 'matched': 2852, 'stop': ('pimf', 2852, '0000022b', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 2749 pimf get_value
    'pimf_gbv_vect_dcode_off@boot': {'_boot': True, 'matched': 2820, 'stop': ('pimf', 2820, 'e0001560', 'get_bound_value'), 'end_diff': 0},   # F4 thirty-third (route): was 2717 pimf get_bound_value
    'pimf_new_string_top_off@boot': {'_boot': True, 'matched': 2499, 'stop': ('pimf', 2499, 'e000152d', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 2396 pimf new_string
    'pimf_sized_refill4_off@boot': {'_boot': True, 'matched': 2395, 'stop': ('pimf', 2395, 'e0001506', 'put_vector_N[04]'), 'end_diff': 0},   # F4 thirty-third (route): was 2784 pimf put_vector_N[04]
    'pimf_sized_refill5_off@boot': {'_boot': True, 'matched': 2505, 'stop': ('pimf', 2505, 'e0001533', 'merge'), 'end_diff': 0},   # F4 thirty-third (route): was 2404 pimf merge
    'pimf_suspend_refill_off@boot': {'_boot': True, 'matched': 3139, 'stop': ('DIFF', 3139, 'e0000fbd', 'suspend'), 'end_diff': 129},   # F4 thirty-third (route): was 2864 DIFF suspend
    'pimf_wait_nil_unbound_off@boot': {'_boot': True, 'matched': 2792, 'stop': ('pimf', 2792, 'e0001597', 'wait_nil'), 'end_diff': 0},   # F4 thirty-third (route): was 2689 pimf wait_nil
    'pimf_velem_deref_free_off@boot': {'_boot': True, 'matched': 2833, 'stop': ('DIFF', 2833, '00000227', 'vector_element'), 'end_diff': 2},   # F4 thirty-third (route): was 2730 DIFF vector_element
    'pimf_me_atom_off@boot': {'_boot': True, 'matched': 2849, 'stop': ('DIFF', 2849, '00000228', 'mark_element'), 'end_diff': 1},   # F4 thirty-third (route): was 2746 DIFF mark_element
    'off_me_atom@boot': {'_boot': True, 'matched': 2849, 'stop': ('DIFF', 2849, '00000228', 'mark_element'), 'end_diff': 1},   # F4 thirty-third (route): was 2746 DIFF mark_element
    'pimf_collect_v5_off@boot': {'_boot': True, 'matched': 2868, 'stop': ('pimf', 2868, 'e0001373', 'collect_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 2765 pimf collect_vector
    'off_nr_cnd1@boot': {'_boot': True, 'matched': 2323, 'stop': ('ref/pu', 2323, '00000201', 'proceed'), 'end_diff': 46},   # F4 thirty-third (route): was 2220 ref/pu proceed
    'off_nr_j1@boot': {'_boot': True, 'matched': 2323, 'stop': ('DIFF', 2323, '00000201', 'proceed'), 'end_diff': 46},   # F4 thirty-third (route): was 2220 DIFF proceed
    'off_nr_shift@boot': {'_boot': True, 'matched': 2323, 'stop': ('ref/pu', 2323, '00000201', 'proceed'), 'end_diff': 46},   # F4 thirty-third (route): was 2220 ref/pu proceed
    'off_nr_adf3@boot': {'_boot': True, 'matched': 2323, 'stop': ('ref/pu', 2323, '00000201', 'proceed'), 'end_diff': 46},   # F4 thirty-third (route): was 2220 ref/pu proceed
    'off_nr_sub1@boot': {'_boot': True, 'matched': 2323, 'stop': ('ref/pu', 2323, '00000201', 'proceed'), 'end_diff': 36},   # F4 thirty-third (route): was 2220 ref/pu proceed
    'off_sc_mcf30@boot': {'_boot': True, 'matched': 2323, 'stop': ('ref/pu', 2323, '00000201', 'proceed'), 'end_diff': 36},   # F4 thirty-third (route): was 2220 ref/pu proceed
    'off_sc_jr@boot': {'_boot': True, 'matched': 2323, 'stop': ('ref/pu', 2323, '00000201', 'proceed'), 'end_diff': 36},   # F4 thirty-third (route): was 2220 ref/pu proceed
    'off_sc_dispatch@boot': {'_boot': True, 'matched': 2323, 'stop': ('ref/pu', 2323, '00000201', 'proceed'), 'end_diff': 36},   # F4 thirty-third (route): was 2220 ref/pu proceed
    'off_sc_cnd1@boot': {'_boot': True, 'matched': 2323, 'stop': ('ref/pu', 2323, '00000201', 'proceed'), 'end_diff': 35},   # F4 thirty-third (route): was 2220 ref/pu proceed
    'off_uv_w1d@boot': {'_boot': True, 'matched': 2833, 'stop': ('ref/pu', 2833, '00000227', 'vector_element'), 'end_diff': 2},   # F4 thirty-third (route): was 2730 ref/pu vector_element
    'off_uv_alf_equal@boot': {'_boot': True, 'matched': 2852, 'stop': ('ref/pu', 2852, '0000022b', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 2749 ref/pu get_value
    'off_gv_odsf2_mar1@boot': {'_boot': True, 'matched': 2852, 'stop': ('ref/pu', 2852, '0000022b', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 2749 ref/pu get_value
    'off_gbv_odpf4_other@boot': {'_boot': True, 'matched': 2820, 'stop': ('ref/pu', 2820, 'e0001560', 'get_bound_value'), 'end_diff': 8},   # F4 thirty-third (route): was 2717 ref/pu get_bound_value
    # F4 seventeenth milestone (OBSERVED 2026-12-11; off_cv_jr NOT caught: 30c3's jr
    # reading off gives the same run, so not pinned)
    'pimf_prs_long_raise_off@boot': {'_boot': True, 'matched': 3092, 'stop': ('DIFF', 3092, 'e0000ef2', 'put_reused_structure'), 'end_diff': 0},   # F4 thirty-third (route): was 2989 DIFF put_reused_structure
    'pimf_sve_old_unbound_off@boot': {'_boot': True, 'matched': 3102, 'stop': ('pimf', 3102, 'e0000efc', 'set_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 2999 pimf set_vector_element
    'pimf_merger_out_mhook_off@boot': {'_boot': True, 'matched': 1978, 'stop': ('pimf', 1978, 'e00046cf', 'get_bound_value'), 'end_diff': 3},   # F4 thirty-third (route): was 3007 pimf get_bound_value
    'pimf_wait_nil_undf_self_off@boot': {'_boot': True, 'matched': 3179, 'stop': ('pimf', 3179, 'e0001597', 'wait_nil'), 'end_diff': 0},   # F4 thirty-third (route): was 3076 pimf wait_nil
    'pimf_collect_long_off@boot': {'_boot': True, 'matched': 3285, 'stop': ('pimf', 3285, 'e0000f75', 'collect_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 3182 pimf collect_vector
    'pimf_me_int_off@boot': {'_boot': True, 'matched': 3336, 'stop': ('DIFF', 3336, 'e0001616', 'mark_element'), 'end_diff': 1},   # F4 thirty-third (route): was 3233 DIFF mark_element
    'pimf_string_fail_int_off@boot': {'_boot': True, 'matched': 3489, 'stop': ('pimf', 3489, 'e0001906', 'string'), 'end_diff': 0},   # F4 thirty-third (route): was 3386 pimf string
    'pimf_new_string_r1b_off@boot': {'_boot': True, 'matched': 3752, 'stop': ('pimf', 3752, 'e0001a24', 'change_element_size'), 'end_diff': 0},   # F4 thirty-third (route): was 3649 pimf change_element_size
    'pimf_wait_value_str_fail_off@boot': {'_boot': True, 'matched': 3773, 'stop': ('pimf', 3773, 'e0004360', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 3670 pimf wait_value
    'pimf_rv_free_retag_off@boot': {'_boot': True, 'matched': 3817, 'stop': ('DIFF', 3817, 'e00019f6', 'read_variable'), 'end_diff': 1},   # F4 thirty-third (route): was 3714 DIFF read_variable
    'off_prs_odsf1_mar1@boot': {'_boot': True, 'matched': 3092, 'stop': ('DIFF', 3092, 'e0000ef2', 'put_reused_structure'), 'end_diff': 2},   # F4 thirty-third (route): was 2989 ref/pu put_reused_structure
    'off_cv_shift@boot': {'_boot': True, 'matched': 3285, 'stop': ('ref/pu', 3285, 'e0000f75', 'collect_vector'), 'end_diff': 2},   # F4 thirty-third (route): was 3182 ref/pu collect_vector
    'off_cv_prior@boot': {'_boot': True, 'matched': 3285, 'stop': ('ref/pu', 3285, 'e0000f75', 'collect_vector'), 'end_diff': 2},   # F4 thirty-third (route): was 3182 ref/pu collect_vector
    'off_cv_multiway@boot': {'_boot': True, 'matched': 3285, 'stop': ('ref/pu', 3285, 'e0000f75', 'collect_vector'), 'end_diff': 2},   # F4 thirty-third (route): was 3182 ref/pu collect_vector
    'off_wv_str_frame@boot': {'_boot': True, 'matched': 3773, 'stop': ('ref/pu', 3773, 'e0004360', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 3670 ref/pu wait_value
    # F4 eighteenth milestone (owner decision 25: suspended body built-ins;
    # OBSERVED 2026-12-11).  off_bb_susp_const is caught only because 4d82
    # stops unread: EM2 1 against EM1 4 is NOT discriminated (decision 25)
    'off_bb_susp_const@boot': {'_boot': True, 'matched': 3933, 'stop': ('ref/pu', 3933, 'e000432a', 'new_string'), 'end_diff': 13},   # F4 thirty-third (route): was 3830 ref/pu new_string
    'off_bb_susp_frame_ns@boot': {'_boot': True, 'matched': 3933, 'stop': ('ref/pu', 3933, 'e000432a', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 3830 ref/pu new_string
    'off_bb_susp_frame_bs@boot': {'_boot': True, 'matched': 4224, 'stop': ('ref/pu', 4224, 'e000169b', 'b_string'), 'end_diff': 0},   # F4 thirty-third (route): was 4121 ref/pu b_string
    'off_bb_susp_frame_so@boot': {'_boot': True, 'matched': 3959, 'stop': ('ref/pu', 3959, 'e000434d', 'string_operation'), 'end_diff': 0},   # F4 thirty-third (route): was 3856 ref/pu string_operation
    'off_bb_susp_frame_so2@boot': {'_boot': True, 'matched': 4278, 'stop': ('ref/pu', 4278, 'e0001a11', 'string_operation'), 'end_diff': 0},   # F4 thirty-third (route): was 4175 ref/pu string_operation
    'off_so_susp_w1d@boot': {'_boot': True, 'matched': 3959, 'stop': ('ref/pu', 3959, 'e000434d', 'string_operation'), 'end_diff': 15},   # F4 thirty-third (route): was 3856 ref/pu string_operation
    'off_so_elem_w1d@boot': {'_boot': True, 'matched': 4154, 'stop': ('ref/pu', 4154, '00000240', 'string_operation'), 'end_diff': 3},   # F4 thirty-third (route): was 4051 ref/pu string_operation
    'new_string_susp_unlaid@boot': {'_boot': True, 'matched': 3933, 'stop': ('pimf', 3933, 'e000432a', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 3830 pimf new_string
    'new_string_susp_cont_off@boot': {'_boot': True, 'matched': 4151, 'stop': ('pimf', 4151, '000002d5', 'new_instruction'), 'end_diff': 0},   # F4 thirty-third (route): was 4048 pimf new_instruction
    'new_string_susp_getv_off@boot': {'_boot': True, 'matched': 4340, 'stop': ('idle', 4340, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 4237 idle execute
    'string_operation_susp_unlaid@boot': {'_boot': True, 'matched': 3959, 'stop': ('pimf', 3959, 'e000434d', 'string_operation'), 'end_diff': 0},   # F4 thirty-third (route): was 3856 pimf string_operation
    'string_operation_susp_cont_off@boot': {'_boot': True, 'matched': 4153, 'stop': ('pimf', 4153, '000002b0', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 4050 pimf ?
    'string_operation_susp_getv_off@boot': {'_boot': True, 'matched': 4344, 'stop': ('idle', 4344, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 4241 idle execute
    'b_string_susp_unlaid@boot': {'_boot': True, 'matched': 4224, 'stop': ('pimf', 4224, 'e000169b', 'b_string'), 'end_diff': 0},   # F4 thirty-third (route): was 4121 pimf b_string
    'b_string_susp_cont_off@boot': {'_boot': True, 'matched': 4312, 'stop': ('pimf', 4312, '000002cb', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 4209 pimf ?
    'b_string_susp_getv_off@boot': {'_boot': True, 'matched': 4483, 'stop': ('pimf', 4483, 'e0003a82', 'scsi_command'), 'end_diff': 0},   # F4 thirty-third (route): was 4380 pimf scsi_command
    'pimf_bb_suspend_off@boot': {'_boot': True, 'matched': 3933, 'stop': ('pimf', 3933, 'e000432a', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 3830 pimf new_string
    'pimf_bb_susp_hook_old@boot': {'_boot': True, 'matched': 3933, 'stop': ('DIFF', 3933, 'e000432a', 'new_string'), 'end_diff': 1},   # F4 thirty-third (route): was 3830 DIFF new_string
    'pimf_bb_susp_r04_one@boot': {'_boot': True, 'matched': 3959, 'stop': ('DIFF', 3959, 'e000434d', 'string_operation'), 'end_diff': 0},   # F4 thirty-third (route): was 3856 DIFF string_operation
    'pimf_bb_susp_refill_off@boot': {'_boot': True, 'matched': 4039, 'stop': ('pimf', 4039, 'e000434d', 'string_operation'), 'end_diff': 0},   # F4 thirty-third (route): was 4016 pimf string_operation
    'pimf_so_suspend_off@boot': {'_boot': True, 'matched': 3959, 'stop': ('pimf', 3959, 'e000434d', 'string_operation'), 'end_diff': 0},   # F4 thirty-third (route): was 3856 pimf string_operation
    'pimf_so_elem_ref_off@boot': {'_boot': True, 'matched': 4154, 'stop': ('DIFF', 4154, '00000240', 'string_operation'), 'end_diff': 1},   # F4 thirty-third (route): was 4051 pimf string_operation
    'pimf_gv_var_chain_free_off@boot': {'_boot': True, 'matched': 4200, 'stop': ('DIFF', 4200, '00000242', 'get_value'), 'end_diff': 1},   # F4 thirty-third (route): was 4097 DIFF get_value
    'pimf_bb_susp_dcode_parent@boot': {'_boot': True, 'matched': 4324, 'stop': ('pimf', 4324, '00000240', 'string_operation'), 'end_diff': 2},   # F4 thirty-third (route): was 4221 pimf string_operation
    'idle_pending_stop@boot': {'_boot': True, 'matched': 4716, 'stop': ('idle', 4716, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 4613 idle execute
    'new_atom_getv_off': {'matched': 2130, 'stop': ('idle', 2130, '00000202', 'execute'), 'end_diff': 0},   # F4 nineteenth: decision 27 off: 2d2 continues to 213 (the eighteenth's), 3 instructions fewer   # F4 thirty-third (re-observed): was 2027
    'new_atom_getv_off@boot': {'_boot': True, 'matched': 1333592, 'stop': ('idle', 1333592, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 1339332 idle execute
    'off_fep_busy_cnd@boot': {'_boot': True, 'matched': 4659, 'stop': ('DIFF', 4659, 'e0003a82', 'scsi_command'), 'end_diff': 20},   # F4 thirty-third (route): was 4556 DIFF scsi_command
    'off_fep_next_cnd@boot': {'_boot': True, 'matched': 4717, 'stop': ('ref/pu', 4717, '00000201', 'proceed'), 'end_diff': 7},   # F4 thirty-third (route): was 4614 ref/pu proceed
    'pimf_cval_v4_off@boot': {'_boot': True, 'matched': 4707, 'stop': ('pimf', 4707, 'e0003a51', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 4604 pimf collect_value
    'pimf_gv_merger_nil_off@boot': {'_boot': True, 'matched': 2074, 'stop': ('DIFF', 2074, '00000210', 'get_value'), 'end_diff': 2},   # F4 thirty-third (route): was 4597 pimf get_value
    'pimf_merger_close_k_off@boot': {'_boot': True, 'matched': 2074, 'stop': ('pimf', 2074, '00000210', 'get_value'), 'end_diff': 1},   # F4 thirty-third (route): was 4597 pimf get_value
    'pimf_pmv_hook_off@boot': {'_boot': True, 'matched': 4689, 'stop': ('pimf', 4689, 'e0001c3f', 'put_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 4586 pimf put_marked_value
    'pimf_rv_chain2_off@boot': {'_boot': True, 'matched': 4798, 'stop': ('pimf', 4798, 'e000164b', 'read_variable'), 'end_diff': 0},   # F4 thirty-third (route): was 4695 pimf read_variable
    'pimf_scsi_complete_dir1_off@boot': {'_boot': True, 'matched': 4717, 'stop': ('pimf', 4717, '00000201', 'proceed'), 'end_diff': 2},   # F4 thirty-third (route): was 4614 pimf proceed
    'pimf_scsi_fep_cdb_const@boot': {'_boot': True, 'matched': 4517, 'stop': ('DIFF', 4517, 'e0003a82', 'scsi_command'), 'end_diff': 2},   # F4 thirty-third (route): was 4414 DIFF scsi_command
    'pimf_scsi_fep_data_off@boot': {'_boot': True, 'matched': 4517, 'stop': ('DIFF', 4517, 'e0003a82', 'scsi_command'), 'end_diff': 43},   # F4 thirty-third (route): was 4414 DIFF scsi_command
    'pimf_scsi_fep_free_tag_old@boot': {'_boot': True, 'matched': 4517, 'stop': ('DIFF', 4517, 'e0003a82', 'scsi_command'), 'end_diff': 1},   # F4 thirty-third (route): was 4414 DIFF scsi_command
    'pimf_scsi_fep_queue_off@boot': {'_boot': True, 'matched': 4659, 'stop': ('DIFF', 4659, 'e0003a82', 'scsi_command'), 'end_diff': 23},   # F4 thirty-third (route): was 4556 DIFF scsi_command
    'pimf_scsi_fep_sent_off@boot': {'_boot': True, 'matched': 4517, 'stop': ('DIFF', 4517, 'e0003a82', 'scsi_command'), 'end_diff': 1},   # F4 thirty-third (route): was 4414 DIFF scsi_command
    'pimf_scsi_fep_w10_7@boot': {'_boot': True, 'matched': 4717, 'stop': ('DIFF', 4717, '00000201', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 4614 DIFF proceed
    'pimf_scsi_next_off@boot': {'_boot': True, 'matched': 4717, 'stop': ('pimf', 4717, '00000201', 'proceed'), 'end_diff': 2},   # F4 thirty-third (route): was 4614 pimf proceed
    'pimf_wait_chain2_off@boot': {'_boot': True, 'matched': 4777, 'stop': ('DIFF', 4777, 'e0003be4', 'wait'), 'end_diff': 0},   # F4 thirty-third (route): was 4674 DIFF wait
    'pimf_wait_ref_intx_off@boot': {'_boot': True, 'matched': 4697, 'stop': ('DIFF', 4697, 'e0001dad', 'wait'), 'end_diff': 0},   # F4 thirty-third (route): was 4594 DIFF wait
    'pimf_wint_hooked_off@boot': {'_boot': True, 'matched': 4687, 'stop': ('pimf', 4687, 'e0001c3b', 'wait_integer'), 'end_diff': 0},   # F4 thirty-third (route): was 4584 pimf wait_integer
    'reply_once@boot': {'_boot': True, 'matched': 4714, 'stop': ('idle', 4714, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 4611 idle execute
    'pimf_scsi_deq_last_off@boot': {'_boot': True, 'matched': 4717, 'stop': ('DIFF', 4717, '00000201', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 4614 DIFF proceed
    'pimf_scsi_data_in_off@boot': {'_boot': True, 'matched': 4826, 'stop': ('pimf', 4826, '00000201', 'proceed'), 'end_diff': 25},   # F4 thirty-third (route): was 4723 pimf proceed
    'pimf_scsi_complete_dir2_off@boot': {'_boot': True, 'matched': 4826, 'stop': ('pimf', 4826, '00000201', 'proceed'), 'end_diff': 32},   # F4 thirty-third (route): was 4723 pimf proceed
    'pimf_scsi_complete_copy_off@boot': {'_boot': True, 'matched': 4826, 'stop': ('DIFF', 4826, '00000201', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 4723 DIFF proceed
    'pimf_scsi_data_in_count_off@boot': {'_boot': True, 'matched': 4826, 'stop': ('DIFF', 4826, '00000201', 'proceed'), 'end_diff': 2},   # F4 thirty-third (route): was 4723 DIFF proceed
    'pimf_nv_operand_off@boot': {'_boot': True, 'matched': 5231, 'stop': ('pimf', 5231, 'e0001966', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 5128 pimf new_vector
    'pimf_pmvar_refo@boot': {'_boot': True, 'matched': 5232, 'stop': ('DIFF', 5232, 'e0001967', 'put_marked_variable'), 'end_diff': 0},   # F4 thirty-third (route): was 5129 DIFF put_marked_variable
    'data_in_unlaid@boot': {'_boot': True, 'matched': 4825, 'stop': ('idle', 4825, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 4722 idle execute
    'data_in_status_only@boot': {'_boot': True, 'matched': 4826, 'stop': ('ref/pu', 4826, '00000201', 'proceed'), 'end_diff': 34},   # F4 thirty-third (route): was 4723 ref/pu proceed
    'off_fep_deq_cnd@boot': {'_boot': True, 'matched': 4717, 'stop': ('DIFF', 4717, '00000201', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 4614 DIFF proceed
    'off_di_jr@boot': {'_boot': True, 'matched': 4826, 'stop': ('ref/pu', 4826, '00000201', 'proceed'), 'end_diff': 40},   # F4 thirty-third (route): was 4723 ref/pu proceed
    'off_di_dispatch@boot': {'_boot': True, 'matched': 4826, 'stop': ('ref/pu', 4826, '00000201', 'proceed'), 'end_diff': 40},   # F4 thirty-third (route): was 4723 ref/pu proceed
    'off_di_s2imm@boot': {'_boot': True, 'matched': 4826, 'stop': ('ref/pu', 4826, '00000201', 'proceed'), 'end_diff': 33},   # F4 thirty-third (route): was 4723 ref/pu proceed
    'off_di_rem_dispatch@boot': {'_boot': True, 'matched': 4826, 'stop': ('ref/pu', 4826, '00000201', 'proceed'), 'end_diff': 32},   # F4 thirty-third (route): was 4723 ref/pu proceed
    'off_bb_susp_frame_nv@boot': {'_boot': True, 'matched': 5231, 'stop': ('ref/pu', 5231, 'e0001966', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 5128 ref/pu new_vector
    'new_vector_susp_unlaid@boot': {'_boot': True, 'matched': 5231, 'stop': ('pimf', 5231, 'e0001966', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 5128 pimf new_vector
    'b_add_susp_cont_off@boot': {'_boot': True, 'matched': 5313, 'stop': ('pimf', 5313, '000002d3', 'new_vector'), 'end_diff': 1},   # F4 thirty-third (route): was 5210 pimf new_vector
    'b_add_susp_getv_off@boot': {'_boot': True, 'matched': 5330, 'stop': ('idle', 5330, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 5227 idle execute
    'b_add_susp_unlaid@boot': {'_boot': True, 'matched': 5234, 'stop': ('pimf', 5234, 'e0001969', 'b_add'), 'end_diff': 0},   # F4 thirty-third (route): was 5131 pimf b_add
    'b_multiply_susp_cont_off@boot': {'_boot': True, 'matched': 5326, 'stop': ('pimf', 5326, '000002c3', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 5223 pimf ?
    'b_multiply_susp_getv_off@boot': {'_boot': True, 'matched': 11263, 'stop': ('idle', 11263, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 11160 idle execute
    'b_multiply_susp_unlaid@boot': {'_boot': True, 'matched': 5241, 'stop': ('pimf', 5241, 'e0001972', 'b_multiply'), 'end_diff': 0},   # F4 thirty-third (route): was 5138 pimf b_multiply
    'data_in_words_zero@boot': {'_boot': True, 'matched': 7212, 'stop': ('pimf', 7212, 'e0004463', 'halt'), 'end_diff': 0},   # F4 thirty-third (route): was 5509 pimf wait_atom[02]
    'odpf0_refx_mar1_stale@boot': {'_boot': True, 'matched': 235260, 'stop': ('ref/pu', 235260, 'e0002c0c', 'write_marked_value'), 'end_diff': 1},   # F4 thirty-third (route): was 72418 ref/pu write_marked_value
    'odpf0_refx_row0@boot': {'_boot': True, '_limit': 1000000, 'matched': 1000000, 'words': 6147466, 'stop': None, 'end_diff': 0},   # F4 thirty-third: the first 1000000 instructions only; caught by the word count only, +1. Was run to 146682101, +2194
    'odpf0_refx_row3@boot': {'_boot': True, 'matched': 66858, 'stop': ('DIFF', 66858, 'e0001c3f', 'put_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 66757 DIFF put_marked_value
    'off_odpf0_refx_hooko@boot': {'_boot': True, 'matched': 66858, 'stop': ('ref/pu', 66858, 'e0001c3f', 'put_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 66757 ref/pu put_marked_value
    'off_odpf0_refx_undf@boot': {'_boot': True, 'matched': 234689, 'stop': ('ref/pu', 234689, 'e0002bfd', 'put_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 68715 ref/pu put_marked_value
    'off_odpf0_refx_wmv_undf@boot': {'_boot': True, 'matched': 235260, 'stop': ('ref/pu', 235260, 'e0002c0c', 'write_marked_value'), 'end_diff': 1},   # F4 thirty-third (route): was 72418 ref/pu write_marked_value
    'off_odpf2_unbound_mul_refx@boot': {'_boot': True, 'matched': 71568, 'stop': ('DIFF', 71568, 'e0000231', 'b_multiply'), 'end_diff': 13},   # F4 thirty-third (route): was 72596 DIFF b_multiply
    'off_sona_direct_mrp@boot': {'_boot': True, 'matched': 68115, 'stop': ('ref/pu', 68115, 'e00028bd', 'switch_on_non_atom'), 'end_diff': 0},   # F4 thirty-third (route): was 68014 ref/pu switch_on_non_atom
    'off_soni_direct_mrp@boot': {'_boot': True, 'matched': 235240, 'stop': ('ref/pu', 235240, 'e0003321', 'switch_on_non_integer'), 'end_diff': 0},   # F4 thirty-third (route): was 72398 ref/pu switch_on_non_integer
    'off_sonl_direct_mrp@boot': {'_boot': True, 'matched': 68520, 'stop': ('ref/pu', 68520, 'e00028a7', 'switch_on_non_list'), 'end_diff': 0},   # F4 thirty-third (route): was 68434 ref/pu switch_on_non_list
    'off_wv_deref_cnd1@boot': {'_boot': True, 'matched': 68064, 'stop': ('ref/pu', 68064, 'e000006c', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 67963 ref/pu wait_value
    'off_wv_deref_j1@boot': {'_boot': True, 'matched': 68064, 'stop': ('DIFF', 68064, 'e000006c', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 67963 DIFF wait_value
    'pimf_cpfm_r03_three@boot': {'_boot': True, 'matched': 68086, 'stop': ('DIFF', 68086, 'e0000082', 'calculate_priority_from_minimum'), 'end_diff': 0},   # F4 thirty-third (route): was 67985 DIFF calculate_priority_from_minimum
    'pimf_cv2_r1a_tag_keep@boot': {'_boot': True, 'matched': 75320, 'stop': ('DIFF', 75320, 'e00028ff', 'collect_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 83203 DIFF collect_vector
    'pimf_egp_same_off@boot': {'_boot': True, 'matched': 68088, 'stop': ('pimf', 68088, 'e0000084', 'enqueue_goal_with_priority'), 'end_diff': 0},   # F4 thirty-third (route): was 67987 pimf enqueue_goal_with_priority
    'pimf_gbv_hook_chain2_free_off@boot': {'_boot': True, 'matched': 71566, 'stop': ('DIFF', 71566, 'e000022f', 'get_bound_value'), 'end_diff': 1},   # F4 thirty-third (route): was 72072 DIFF get_bound_value
    'pimf_get_nil_merger2_off@boot': {'_boot': True, 'matched': 66863, 'stop': ('pimf', 66863, 'e0001c49', 'get_nil'), 'end_diff': 0},   # F4 thirty-third (route): was 66762 pimf get_nil
    'pimf_gv_var_hook2_off@boot': {'_boot': True, 'matched': 71553, 'stop': ('pimf', 71553, 'e0000205', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 69732 pimf get_value
    'pimf_gv_vv_chain2_off@boot': {'_boot': True, 'matched': 69063, 'stop': ('pimf', 69063, 'e000041c', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 71779 pimf get_value
    'pimf_new_string_class8_off@boot': {'_boot': True, 'matched': 82181, 'stop': ('pimf', 82181, '000002d4', 'new_string'), 'end_diff': 1},   # F4 thirty-third (route): was 87043 pimf new_string
    'pimf_new_string_r1b11_off@boot': {'_boot': True, 'matched': 70587, 'stop': ('pimf', 70587, 'e0000533', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 71256 pimf new_string
    'pimf_nv_class8_off@boot': {'_boot': True, 'matched': 68962, 'stop': ('pimf', 68962, 'e00005c7', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 69631 pimf new_vector
    'pimf_pmv_refx_hook_off@boot': {'_boot': True, 'matched': 66858, 'stop': ('pimf', 66858, 'e0001c3f', 'put_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 66757 pimf put_marked_value
    'pimf_pmv_refx_undf_off@boot': {'_boot': True, 'matched': 234689, 'stop': ('pimf', 234689, 'e0002bfd', 'put_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 68715 pimf put_marked_value
    'pimf_slit_crr_goal@boot': {'_boot': True, 'matched': 13395255, 'stop': ('DIFF', 13395255, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 68481 DIFF proceed
    'pimf_soni_hooked_refx_off@boot': {'_boot': True, 'matched': 71578, 'stop': ('pimf', 71578, 'e000024a', 'switch_on_non_integer'), 'end_diff': 0},   # F4 thirty-third (route): was 72606 pimf switch_on_non_integer
    'pimf_sonv_refo_atomic_off@boot': {'_boot': True, 'matched': 69067, 'stop': ('pimf', 69067, 'e0000603', 'switch_on_non_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 69736 pimf switch_on_non_vector
    'pimf_wait_value_content_fail_off@boot': {'_boot': True, 'matched': 243000, 'stop': ('pimf', 243000, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 144749 pimf wait_value
    'pimf_wait_value_ref_fail_off@boot': {'_boot': True, 'matched': 237800, 'stop': ('pimf', 237800, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 76998 pimf wait_value
    'pimf_wait_value_refo_int_off@boot': {'_boot': True, 'matched': 68064, 'stop': ('pimf', 68064, 'e000006c', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 67963 pimf wait_value
    'pimf_wait_value_same_r03@boot': {'_boot': True, 'matched': 235347, 'stop': ('DIFF', 235347, 'e000351f', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 72505 DIFF wait_value
    'pimf_wake_nonempty_off@boot': {'_boot': True, 'matched': 1096154, 'stop': ('pimf', 1096154, 'e0000734', 'get_bound_value'), 'end_diff': 1},   # F4 thirty-third (route): was 68503 pimf get_bound_value
    'pimf_wake_other_entry_off@boot': {'_boot': True, 'matched': 68481, 'stop': ('pimf', 68481, 'e0000734', 'get_bound_value'), 'end_diff': 0},   # F4 thirty-third (route): was 68380 pimf get_bound_value
    'pimf_wake_same_entry_off@boot': {'_boot': True, 'matched': 68356, 'stop': ('DIFF', 68356, 'e0002929', 'get_value'), 'end_diff': 1},   # F4 thirty-third (route): was 68255 DIFF get_value
    'pimf_wc_refo_off@boot': {'_boot': True, 'matched': 68062, 'stop': ('pimf', 68062, 'e0000069', 'wait_constant'), 'end_diff': 0},   # F4 thirty-third (route): was 67961 pimf wait_constant
    'sona_direct_mrp_true@boot': {'_boot': True, 'matched': 68115, 'stop': ('DIFF', 68115, 'e00028bd', 'switch_on_non_atom'), 'end_diff': 0},   # F4 thirty-third (route): was 68014 DIFF switch_on_non_atom
    'new_vector_susp_cont_off@boot': {'_boot': True, 'matched': 5313, 'stop': ('pimf', 5313, '000002d4', 'new_string'), 'end_diff': 1},   # F4 thirty-third (route): was 5210 pimf new_string
    'new_vector_susp_getv_off@boot': {'_boot': True, 'matched': 5334, 'stop': ('idle', 5334, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 5231 idle execute
    'odpf2_unbound_row7@boot': {'_boot': True, 'matched': 5234, 'stop': ('ref/pu', 5234, 'e0001969', 'b_add'), 'end_diff': 13},   # F4 thirty-third (route): was 5131 ref/pu b_add
    'off_bb_susp_frame_ba@boot': {'_boot': True, 'matched': 5234, 'stop': ('ref/pu', 5234, 'e0001969', 'b_add'), 'end_diff': 0},   # F4 thirty-third (route): was 5131 ref/pu b_add
    'off_bb_susp_frame_bm@boot': {'_boot': True, 'matched': 5241, 'stop': ('ref/pu', 5241, 'e0001972', 'b_multiply'), 'end_diff': 0},   # F4 thirty-third (route): was 5138 ref/pu b_multiply
    'off_bb_susp_frame_sve@boot': {'_boot': True, 'matched': 5237, 'stop': ('ref/pu', 5237, 'e000196c', 'set_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 5134 ref/pu set_vector_element
    'off_cv_jr@boot': {'_boot': True, 'matched': 233609, 'stop': ('ref/pu', 233609, 'e0002394', 'collect_value'), 'end_diff': 1},   # F4 thirty-third (route): was 248288 ref/pu collect_value
    'off_odpf2_unbound_add_refo@boot': {'_boot': True, 'matched': 5243, 'stop': ('DIFF', 5243, 'e0001974', 'b_add'), 'end_diff': 12},   # F4 thirty-third (route): was 5140 DIFF b_add
    'off_odpf2_unbound_add_refx@boot': {'_boot': True, 'matched': 5234, 'stop': ('DIFF', 5234, 'e0001969', 'b_add'), 'end_diff': 13},   # F4 thirty-third (route): was 5131 DIFF b_add
    'off_odpf2_unbound_mul_hookx@boot': {'_boot': True, 'matched': 5241, 'stop': ('DIFF', 5241, 'e0001972', 'b_multiply'), 'end_diff': 13},   # F4 thirty-third (route): was 5138 DIFF b_multiply
    'off_otw_ext_jr@boot': {'_boot': True, 'matched': 64863, 'stop': ('DIFF', 64863, 'e00000a2', 'otherwise'), 'end_diff': 5},   # F4 thirty-third (route): was 64887 DIFF otherwise
    'off_otw_ext_multiway@boot': {'_boot': True, 'matched': 64863, 'stop': ('ref/pu', 64863, 'e00000a2', 'otherwise'), 'end_diff': 4},   # F4 thirty-third (route): was 64887 ref/pu otherwise
    'off_pk_dispatch5@boot': {'_boot': True, 'matched': 125, 'stop': ('ref/pu', 125, '00000201', 'proceed'), 'end_diff': 17},   # F4 twenty-first: first run on ipl:boot/0, caught there (boot0: not caught, f4.md)
    'off_soc_cancel_mdr2@boot': {'_boot': True, 'matched': 4815, 'stop': ('DIFF', 4815, 'e0000fc3', 'switch_on_constant'), 'end_diff': 0},   # F4 thirty-third (route): was 4712 DIFF switch_on_constant
    'off_sve_cancel_vect2@boot': {'_boot': True, 'matched': 5316, 'stop': ('ref/pu', 5316, '00000251', 'set_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 5213 ref/pu set_vector_element
    'off_ve_elem_refo_w1d@boot': {'_boot': True, 'matched': 5498, 'stop': ('ref/pu', 5498, '00000227', 'vector_element'), 'end_diff': 2},   # F4 thirty-third (route): was 5395 ref/pu vector_element
    'off_wint_mrb_match@boot': {'_boot': True, 'matched': 5332, 'stop': ('ref/pu', 5332, 'e000198a', 'wait_integer'), 'end_diff': 0},   # F4 thirty-third (route): was 5229 ref/pu wait_integer
    'pimf_ba_hooked_off@boot': {'_boot': True, 'matched': 5241, 'stop': ('pimf', 5241, 'e0001972', 'b_multiply'), 'end_diff': 0},   # F4 thirty-third (route): was 5138 pimf b_multiply
    'pimf_ba_unbound_off@boot': {'_boot': True, 'matched': 5234, 'stop': ('pimf', 5234, 'e0001969', 'b_add'), 'end_diff': 0},   # F4 thirty-third (route): was 5131 pimf b_add
    'pimf_bb_susp_hooked_off@boot': {'_boot': True, 'matched': 5241, 'stop': ('pimf', 5241, 'e0001972', 'b_multiply'), 'end_diff': 0},   # F4 thirty-third (route): was 5138 pimf b_multiply
    'pimf_bb_susp_hookx_off@boot': {'_boot': True, 'matched': 5234, 'stop': ('DIFF', 5234, 'e0001969', 'b_add'), 'end_diff': 1},   # F4 thirty-third (route): was 5131 DIFF b_add
    'pimf_big_refill_off@boot': {'_boot': True, 'matched': 24536, 'stop': ('pimf', 24536, 'e000202e', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 24433 pimf new_string
    'pimf_clist_stamp_off@boot': {'_boot': True, 'matched': 7486, 'stop': ('DIFF', 7486, 'e00032b1', 'collect_list'), 'end_diff': 0},   # F4 thirty-third (route): was 66066 DIFF collect_list
    'pimf_cval_head_stamp_off@boot': {'_boot': True, 'matched': 5333, 'stop': ('DIFF', 5333, 'e000198b', 'collect_value'), 'end_diff': 1},   # F4 thirty-third (route): was 5230 DIFF collect_value
    'pimf_cval_refo_strg_off@boot': {'_boot': True, 'matched': 5335, 'stop': ('pimf', 5335, 'e000198d', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 5232 pimf collect_value
    'pimf_cval_strg0_off@boot': {'_boot': True, 'matched': 64927, 'stop': ('DIFF', 64927, 'e0002a81', 'collect_value'), 'end_diff': 2},   # F4 thirty-third (route): was 64951 pimf collect_value; 2026-12-31 (the held initialize's image, (10 : 1) = 200 laid): was a pimf stop, end_diff 0 -- the arm-off path now writes (10 : 1) and DIFFs
    'pimf_cval_strg_off@boot': {'_boot': True, 'matched': 19514, 'stop': ('pimf', 19514, 'e000204b', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 19411 pimf collect_value
    'pimf_cval_v2_off@boot': {'_boot': True, 'matched': 21351, 'stop': ('pimf', 21351, 'e0001bed', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 21248 pimf collect_value
    'pimf_cval_v3_off@boot': {'_boot': True, 'matched': 5942, 'stop': ('pimf', 5942, 'e00018fa', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 5839 pimf collect_value
    'pimf_egp_below_raise@boot': {'_boot': True, 'matched': 61361, 'stop': ('pimf', 61361, 'e00027ce', 'enqueue_goal_with_priority'), 'end_diff': 0},   # F4 thirty-third (route): was 61258 pimf enqueue_goal_with_priority
    'pimf_enq_tag_r10@boot': {'_boot': True, 'matched': 64728, 'stop': ('DIFF', 64728, 'e0002896', 'enqueue_goal'), 'end_diff': 0},   # F4 thirty-third (route): was 64626 DIFF enqueue_goal
    'pimf_gbv_chain2_free_off@boot': {'_boot': True, 'matched': 61410, 'stop': ('DIFF', 61410, 'e0001cf9', 'get_bound_value'), 'end_diff': 1},   # F4 thirty-third (route): was 61311 DIFF get_bound_value
    'pimf_get_nil_hook_off@boot': {'_boot': True, 'matched': 21393, 'stop': ('pimf', 21393, 'e0001f23', 'get_nil'), 'end_diff': 0},   # F4 thirty-third (route): was 21290 pimf get_nil
    'pimf_goal_ext_off@boot': {'_boot': True, 'matched': 64860, 'stop': ('DIFF', 64860, 'e000003d', 'proceed'), 'end_diff': 2},   # F4 thirty-third (route): was 64884 DIFF proceed
    'pimf_gv_ints_equal_off@boot': {'_boot': True, 'matched': 5578, 'stop': ('pimf', 5578, '0000022b', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 5475 pimf get_value
    'pimf_gv_var_mhook_off@boot': {'_boot': True, 'matched': 5664, 'stop': ('pimf', 5664, 'e0001d30', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 5561 pimf get_value
    'pimf_gv_vect_dcode_off@boot': {'_boot': True, 'matched': 5548, 'stop': ('pimf', 5548, 'e0001bd4', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 5445 pimf get_value
    'pimf_new_string_top424_off@boot': {'_boot': True, 'matched': 7068, 'stop': ('pimf', 7068, 'e0004273', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 6965 pimf new_string
    'pimf_nv_small_off@boot': {'_boot': True, 'matched': 5312, 'stop': ('pimf', 5312, '000002d3', 'new_vector'), 'end_diff': 1},   # F4 thirty-third (route): was 5209 pimf new_vector
    'pimf_pv2_pop2_off@boot': {'_boot': True, 'matched': 67658, 'stop': ('pimf', 67658, 'e00018bd', 'put_vector_N[02]'), 'end_diff': 0},   # F4 thirty-third (route): was 21012 pimf put_vector_N[02]
    'pimf_r1a_refill_off@boot': {'_boot': True, 'matched': 5911, 'stop': ('pimf', 5911, 'e0001a45', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 5863 pimf new_string
    'pimf_refx_intx_off@boot': {'_boot': True, 'matched': 5309, 'stop': ('pimf', 5309, '000002c0', 'b_add'), 'end_diff': 0},   # F4 thirty-third (route): was 5206 pimf b_add
    'pimf_rv_unbound_retag_off@boot': {'_boot': True, 'matched': 64866, 'stop': ('DIFF', 64866, 'e00028a8', 'read_variable'), 'end_diff': 0},   # F4 thirty-third (route): was 64890 DIFF read_variable
    'pimf_scsi_queue_r03_13@boot': {'_boot': True, 'matched': 24898041, 'stop': ('DIFF', 24898041, 'e0003a82', 'scsi_command'), 'end_diff': 0},   # F4 thirty-third (route): was 20355 DIFF scsi_command
    'pimf_smv_hook_o_off@boot': {'_boot': True, 'matched': 5632, 'stop': ('pimf', 5632, 'e0001016', 'set_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 5529 pimf set_marked_value
    'pimf_soc_refo_mrb_off@boot': {'_boot': True, 'matched': 21381, 'stop': ('pimf', 21381, 'e0001d6e', 'switch_on_constant'), 'end_diff': 0},   # F4 thirty-third (route): was 21278 pimf switch_on_constant
    'pimf_sve_unbound_off@boot': {'_boot': True, 'matched': 5237, 'stop': ('pimf', 5237, 'e000196c', 'set_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 5134 pimf set_vector_element
    'pimf_wait_nil_list_fail_off@boot': {'_boot': True, 'matched': 66751, 'stop': ('pimf', 66751, 'e0001291', 'wait_nil'), 'end_diff': 0},   # F4 thirty-third (route): was 66650 pimf wait_nil
    'pimf_wait_nil_refo_fail_off@boot': {'_boot': True, 'matched': 65922, 'stop': ('pimf', 65922, 'e0001291', 'wait_nil'), 'end_diff': 0},   # F4 thirty-third (route): was 65821 pimf wait_nil
    'pimf_wait_nil_refo_off@boot': {'_boot': True, 'matched': 62941, 'stop': ('pimf', 62941, 'e0001290', 'wait_nil'), 'end_diff': 0},   # F4 thirty-third (route): was 62842 pimf wait_nil
    'pimf_wint_hooked_refx_off@boot': {'_boot': True, 'matched': 66856, 'stop': ('pimf', 66856, 'e0001c3b', 'wait_integer'), 'end_diff': 0},   # F4 thirty-third (route): was 66755 pimf wait_integer
    'pimf_wint_refx_intx_off@boot': {'_boot': True, 'matched': 5332, 'stop': ('DIFF', 5332, 'e000198a', 'wait_integer'), 'end_diff': 0},   # F4 thirty-third (route): was 5229 DIFF wait_integer
    'pimf_bb_suspend_pos3_off@boot': {'_boot': True, 'matched': 232351, 'stop': ('pimf', 232351, 'e0002498', 'set_string_element'), 'end_diff': 0},   # F4 thirty-third (route): was 247030 pimf set_string_element
    'pimf_bb_suspend_prior_off@boot': {'_boot': True, 'matched': 232391, 'stop': ('DIFF', 232391, 'e0002498', 'set_string_element'), 'end_diff': 1},   # F4 thirty-third (route): was 247070 DIFF set_string_element
    'pimf_bb_suspend_pos2_off@boot': {'_boot': True, 'matched': 509385, 'stop': ('pimf', 509385, 'e0003102', 'new_instruction'), 'end_diff': 0},   # F4 thirty-third (route): was 556211 pimf new_instruction
    'pimf_cval_strg_class_minus1@boot': {'_boot': True, 'matched': 233609, 'stop': ('DIFF', 233609, 'e0002394', 'collect_value'), 'end_diff': 2},   # F4 thirty-third (route): was 248288 DIFF collect_value
    'pimf_cval_strg_r1b_off@boot': {'_boot': True, 'matched': 233609, 'stop': ('DIFF', 233609, 'e0002394', 'collect_value'), 'end_diff': 2},   # F4 thirty-third (route): was 248288 DIFF collect_value
    'pimf_sized_refill6_off@boot': {'_boot': True, 'matched': 443557, 'stop': ('pimf', 443557, '000002d4', 'new_string'), 'end_diff': 1},   # F4 thirty-third (route): was 458506 pimf new_string
    'pimf_sized_refill7_off@boot': {'_boot': True, 'matched': 463235, 'stop': ('pimf', 463235, '000002d4', 'new_string'), 'end_diff': 1},   # F4 thirty-third (route): was 489828 pimf new_string
    'pimf_sized_refill8_off@boot': {'_boot': True, 'matched': 447491, 'stop': ('pimf', 447491, '000002d4', 'new_string'), 'end_diff': 1},   # F4 thirty-third (route): was 465227 pimf new_string
    'pimf_rv_refo_atomicx_off@boot': {'_boot': True, 'matched': 508199, 'stop': ('DIFF', 508199, 'e0002d1d', 'read_variable'), 'end_diff': 1},   # F4 thirty-third (route): was 555025 DIFF read_variable
    'pimf_cv_long_r1b_off@boot': {'_boot': True, 'matched': 508209, 'stop': ('pimf', 508209, 'e0002d27', 'collect_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 555035 pimf collect_vector
    'pimf_nv_top_ceb_off@boot': {'_boot': True, 'matched': 508221, 'stop': ('pimf', 508221, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 555047 pimf new_vector
    'pimf_nv_top_past_cell@boot': {'_boot': True, 'matched': 508221, 'stop': ('DIFF', 508221, 'e0002d33', 'new_vector'), 'end_diff': 1},   # F4 thirty-third (route): was 555047 DIFF new_vector
    'pimf_bve_refo2_off@boot': {'_boot': True, 'matched': 46038077, 'stop': ('pimf', 46038077, 'e000319f', 'b_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 556295 pimf b_vector_element
    'pimf_string_fail_atom_off@boot': {'_boot': True, 'matched': 508800, 'stop': ('pimf', 508800, 'e000318b', 'string'), 'end_diff': 0},   # F4 thirty-third (route): was 555626 pimf string
    'pimf_nv_r1b_off@boot': {'_boot': True, 'matched': 508839, 'stop': ('pimf', 508839, 'e0002e85', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 555665 pimf new_vector
    'pimf_ni_hooked_off@boot': {'_boot': True, 'matched': 509385, 'stop': ('pimf', 509385, 'e0003102', 'new_instruction'), 'end_diff': 0},   # F4 thirty-third (route): was 556211 pimf new_instruction
    'pimf_gv_y_hookx_mark@boot': {'_boot': True, 'matched': 509407, 'stop': ('DIFF', 509407, '0000025f', 'get_value'), 'end_diff': 1},   # F4 thirty-third (route): was 556233 DIFF get_value
    'pimf_rv_shared_rows_off@boot': {'_boot': True, 'matched': 1021, 'stop': ('pimf', 1021, 'e0002bb2', 'read_variable'), 'end_diff': 0},   # F4 twenty-third
    'pimf_ba_y_unbound_off@boot': {'_boot': True, 'matched': 515628, 'stop': ('pimf', 515628, 'e000301c', 'b_add'), 'end_diff': 0},   # F4 thirty-third (route): was 562454 pimf b_add
    'pimf_cval_long_off@boot': {'_boot': True, 'matched': 514076, 'stop': ('pimf', 514076, 'e0002f3a', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 560902 pimf collect_value
    'pimf_rv_shared_off@boot': {'_boot': True, 'matched': 1055, 'stop': ('DIFF', 1055, 'e0002bb2', 'read_variable'), 'end_diff': 0},   # F4 twenty-third
    'pimf_ni_unbound_off@boot': {'_boot': True, 'matched': 522083, 'stop': ('pimf', 522083, 'e0002ff8', 'new_instruction'), 'end_diff': 0},   # F4 thirty-third (route): was 568909 pimf new_instruction
    'pimf_nv_class_b_off@boot': {'_boot': True, 'matched': 582744, 'stop': ('pimf', 582744, 'e0003013', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 629570 pimf new_vector
    'pimf_big_refill_b_off@boot': {'_boot': True, 'matched': 582744, 'stop': ('pimf', 582744, 'e0003013', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 629570 pimf new_vector
    'pimf_cv_long_b_off@boot': {'_boot': True, 'matched': 600906, 'stop': ('pimf', 600906, 'e00030bb', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 647732 pimf collect_value
    'pimf_exec_runout_off@boot': {'_boot': True, 'matched': 645945, 'stop': ('DIFF', 645945, 'e00030d3', 'execute'), 'end_diff': 5},   # F4 thirty-third (route): was 660894 DIFF execute
    'off_bb_susp_frame_sse@boot': {'_boot': True, 'matched': 232351, 'stop': ('ref/pu', 232351, 'e0002498', 'set_string_element'), 'end_diff': 0},   # F4 thirty-third (route): was 247030 ref/pu set_string_element
    'off_bb_susp_frame_band@boot': {'_boot': True, 'matched': 509373, 'stop': ('ref/pu', 509373, 'e00030f5', 'b_and'), 'end_diff': 0},   # F4 thirty-third (route): was 556199 ref/pu b_and
    'off_bb_susp_frame_ba_y@boot': {'_boot': True, 'matched': 515628, 'stop': ('ref/pu', 515628, 'e000301c', 'b_add'), 'end_diff': 0},   # F4 thirty-third (route): was 562454 ref/pu b_add
    'off_bb_susp_frame_band_y@boot': {'_boot': True, 'matched': 522081, 'stop': ('ref/pu', 522081, 'e0002ff6', 'b_and'), 'end_diff': 0},   # F4 thirty-third (route): was 568907 ref/pu b_and
    'off_bb_susp_frame_bor_y@boot': {'_boot': True, 'matched': 522082, 'stop': ('ref/pu', 522082, 'e0002ff7', 'b_or'), 'end_diff': 0},   # F4 thirty-third (route): was 568908 ref/pu b_or
    'off_bb_susp_frame_bor@boot': {'_boot': True, 'matched': 509380, 'stop': ('ref/pu', 509380, 'e00030fd', 'b_or'), 'end_diff': 0},   # F4 thirty-third (route): was 556206 ref/pu b_or
    'off_bb_susp_frame_ni@boot': {'_boot': True, 'matched': 509385, 'stop': ('ref/pu', 509385, 'e0003102', 'new_instruction'), 'end_diff': 0},   # F4 thirty-third (route): was 556211 ref/pu new_instruction
    'off_bb_susp_pos_jr@boot': {'_boot': True, 'matched': 232351, 'stop': ('ref/pu', 232351, 'e0002498', 'set_string_element'), 'end_diff': 23},   # F4 thirty-third (route): was 247030 ref/pu set_string_element
    'off_bb_susp_pos_multiway@boot': {'_boot': True, 'matched': 232351, 'stop': ('ref/pu', 232351, 'e0002498', 'set_string_element'), 'end_diff': 23},   # F4 thirty-third (route): was 247030 ref/pu set_string_element
    'off_bb_susp_pos3_w12@boot': {'_boot': True, 'matched': 232351, 'stop': ('ref/pu', 232351, 'e0002498', 'set_string_element'), 'end_diff': 23},   # F4 thirty-third (route): was 247030 ref/pu set_string_element
    'off_bve_elem_vect2_w1d@boot': {'_boot': True, 'matched': 508691, 'stop': ('ref/pu', 508691, 'e000319f', 'b_vector_element'), 'end_diff': 2},   # F4 thirty-third (route): was 555517 ref/pu b_vector_element
    'off_sve_walk_j1@boot': {'_boot': True, 'matched': 509851, 'stop': ('DIFF', 509851, 'e000316a', 'set_vector_element'), 'end_diff': 7},   # F4 thirty-third (route): was 556677 DIFF set_vector_element
    'off_rv_shared_jmpf8@boot': {'_boot': True, 'matched': 1055, 'stop': ('DIFF', 1055, 'e0002bb2', 'read_variable'), 'end_diff': 0},   # F4 twenty-third
    'off_odpf2_unbound_and_refo@boot': {'_boot': True, 'matched': 509373, 'stop': ('DIFF', 509373, 'e00030f5', 'b_and'), 'end_diff': 13},   # F4 thirty-third (route): was 556199 DIFF b_and
    'off_odpf2_unbound_or_refo@boot': {'_boot': True, 'matched': 509380, 'stop': ('DIFF', 509380, 'e00030fd', 'b_or'), 'end_diff': 14},   # F4 thirty-third (route): was 556206 DIFF b_or
    'off_odpf2_unbound_and_refx@boot': {'_boot': True, 'matched': 509382, 'stop': ('DIFF', 509382, 'e00030ff', 'b_and'), 'end_diff': 23},   # F4 thirty-third (route): was 556208 DIFF b_and
    'off_odpf2_unbound_mul_refo@boot': {'_boot': True, 'matched': 515626, 'stop': ('DIFF', 515626, 'e000301a', 'b_multiply'), 'end_diff': 13},   # F4 thirty-third (route): was 562452 DIFF b_multiply
    'set_string_element_susp_unlaid@boot': {'_boot': True, 'matched': 232351, 'stop': ('pimf', 232351, 'e0002498', 'set_string_element'), 'end_diff': 0},   # F4 thirty-third (route): was 247030 pimf set_string_element
    'set_string_element_susp_cont_off@boot': {'_boot': True, 'matched': 232375, 'stop': ('pimf', 232375, '000002d1', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 247054 pimf ?
    'set_string_element_susp_getv_off@boot': {'_boot': True, '_limit': 3000000, 'words': 18327059, 'matched': 3000000, 'stop': None, 'end_diff': 0},   # F4 thirty-third (route) caught by the word count (the first 3000000 instructions): was 1028204 pimf read_variable
    'b_and_susp_unlaid@boot': {'_boot': True, 'matched': 509373, 'stop': ('pimf', 509373, 'e00030f5', 'b_and'), 'end_diff': 0},   # F4 thirty-third (route): was 556199 pimf b_and
    'b_and_susp_cont_off@boot': {'_boot': True, 'matched': 509398, 'stop': ('pimf', 509398, '000002c8', 'b_or'), 'end_diff': 0},   # F4 thirty-third (route): was 556224 pimf b_or
    'b_and_susp_getv_off@boot': {'_boot': True, 'matched': 629751, 'stop': ('DIFF', 629751, 'e0003a82', 'scsi_command'), 'end_diff': 0},   # F4 thirty-third (route): was 677526 DIFF scsi_command
    'b_or_susp_unlaid@boot': {'_boot': True, 'matched': 509380, 'stop': ('pimf', 509380, 'e00030fd', 'b_or'), 'end_diff': 0},   # F4 thirty-third (route): was 556206 pimf b_or
    'b_or_susp_cont_off@boot': {'_boot': True, 'matched': 509407, 'stop': ('pimf', 509407, '000002c9', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 556233 pimf ?
    'b_or_susp_getv_off@boot': {'_boot': True, 'matched': 749913, 'stop': ('idle', 749913, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 753343 idle execute
    'new_instruction_susp_unlaid@boot': {'_boot': True, 'matched': 509385, 'stop': ('pimf', 509385, 'e0003102', 'new_instruction'), 'end_diff': 0},   # F4 thirty-third (route): was 556211 pimf new_instruction
    'new_instruction_susp_cont_off@boot': {'_boot': True, 'matched': 509413, 'stop': ('pimf', 509413, '000002d6', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 556239 pimf ?
    'new_instruction_susp_getv_off@boot': {'_boot': True, 'matched': 750707, 'stop': ('idle', 750707, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 754137 idle execute
    'set_vector_element_susp_cont_off@boot': {'_boot': True, 'matched': 5315, 'stop': ('pimf', 5315, '000002d0', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 5212 pimf ?
    'set_vector_element_susp_getv_off@boot': {'_boot': True, 'matched': 5338, 'stop': ('idle', 5338, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 5235 idle execute
    'set_vector_element_susp_unlaid@boot': {'_boot': True, 'matched': 5237, 'stop': ('pimf', 5237, 'e000196c', 'set_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 5134 pimf set_vector_element
    'ecr10_unlaid@boot': {'_boot': True, 'matched': 645946, 'stop': ('pimf', 645946, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 660895 pimf proceed
    'ecr10_bit0@boot': {'_boot': True, 'matched': 645946, 'stop': ('pimf', 645946, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 660895 pimf proceed
    'pimf_runout_off@boot': {'_boot': True, 'matched': 645946, 'stop': ('pimf', 645946, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 660895 pimf proceed
    'pimf_runout_no_request@boot': {'_boot': True, 'matched': 645946, 'stop': ('DIFF', 645946, '00000201', 'proceed'), 'end_diff': 27},   # F4 thirty-third (route): was 660895 DIFF proceed
    'pimf_runout_no_charge@boot': {'_boot': True, 'matched': 645946, 'stop': ('DIFF', 645946, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 660895 DIFF proceed
    'pimf_cv_long_c_off@boot': {'_boot': True, 'matched': 646764, 'stop': ('pimf', 646764, 'e00030bb', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 693590 pimf collect_value
    'pimf_cv_long_a_off@boot': {'_boot': True, 'matched': 660935, 'stop': ('pimf', 660935, 'e00030bb', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 708046 pimf collect_value
    'pimf_nv_class_a_off@boot': {'_boot': True, 'matched': 650586, 'stop': ('pimf', 650586, 'e0003013', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 697697 pimf new_vector
    'pimf_goal_ext2_off@boot': {'_boot': True, 'matched': 704376, 'stop': ('pimf', 704376, 'e0003051', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 754204 pimf proceed
    'pimf_new_module_off@boot': {'_boot': True, 'matched': 819247, 'stop': ('pimf', 819247, 'e0002d9f', 'new_module'), 'end_diff': 0},   # F4 thirty-third (route): was 754232 pimf new_module
    'pimf_nm_r1a_off@boot': {'_boot': True, 'matched': 819247, 'stop': ('DIFF', 819247, 'e0002d9f', 'new_module'), 'end_diff': 2},   # F4 thirty-third (route): was 754232 DIFF new_module
    'off_new_module@boot': {'_boot': True, 'matched': 819247, 'stop': ('ref/pu', 819247, 'e0002d9f', 'new_module'), 'end_diff': 5},   # F4 thirty-third (route): was 754232 ref/pu new_module
    'off_nm_sub1@boot': {'_boot': True, 'matched': 819247, 'stop': ('ref/pu', 819247, 'e0002d9f', 'new_module'), 'end_diff': 2},   # F4 thirty-third (route): was 754232 ref/pu new_module
    'off_nm_cnd1@boot': {'_boot': True, 'matched': 819247, 'stop': ('ref/pu', 819247, 'e0002d9f', 'new_module'), 'end_diff': 2},   # F4 thirty-third (route): was 754232 ref/pu new_module
    'off_nm_misc@boot': {'_boot': True, 'matched': 819247, 'stop': ('ref/pu', 819247, 'e0002d9f', 'new_module'), 'end_diff': 2},   # F4 thirty-third (route): was 754232 ref/pu new_module
    'pimf_runout_r06@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route) NOT caught: reached, no difference: was 146682101 pimf read_variable
    'off_bb_susp_frame_bshl@boot': {'_boot': True, 'matched': 708487, 'stop': ('ref/pu', 708487, 'e00005a1', 'b_shift_left'), 'end_diff': 0},   # F4 thirty-third (route): was 760052 ref/pu b_shift_left
    'off_bb_susp_frame_bshr@boot': {'_boot': True, 'matched': 708491, 'stop': ('ref/pu', 708491, 'e00005a5', 'b_shift_right'), 'end_diff': 0},   # F4 thirty-third (route): was 760056 ref/pu b_shift_right
    'off_bb_susp_frame_sse_x@boot': {'_boot': True, 'matched': 708519, 'stop': ('ref/pu', 708519, 'e00005a7', 'set_string_element'), 'end_diff': 0},   # F4 thirty-third (route): was 760084 ref/pu set_string_element
    'off_sve_cancel_v4@boot': {'_boot': True, 'matched': 1427813, 'stop': ('ref/pu', 1427813, 'e000315e', 'set_vector_element'), 'end_diff': 1},   # F4 thirty-third (route): was 1430352 ref/pu set_vector_element
    'off_odpf2_unbound_shl_refx@boot': {'_boot': True, 'matched': 708487, 'stop': ('DIFF', 708487, 'e00005a1', 'b_shift_left'), 'end_diff': 13},   # F4 thirty-third (route): was 760052 DIFF b_shift_left
    'off_odpf2_unbound_shr_refo@boot': {'_boot': True, 'matched': 708491, 'stop': ('DIFF', 708491, 'e00005a5', 'b_shift_right'), 'end_diff': 13},   # F4 thirty-third (route): was 760056 DIFF b_shift_right
    'off_odpf2_unbound_shl_hookx@boot': {'_boot': True, 'matched': 708513, 'stop': ('DIFF', 708513, 'e00005a1', 'b_shift_left'), 'end_diff': 13},   # F4 thirty-third (route): was 760078 DIFF b_shift_left
    'off_odpf0_refx_hookx@boot': {'_boot': True, 'matched': 708512, 'stop': ('ref/pu', 708512, 'e00005a0', 'put_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 760077 ref/pu put_marked_value
    'pimf_bshl_unbound_off@boot': {'_boot': True, 'matched': 708487, 'stop': ('pimf', 708487, 'e00005a1', 'b_shift_left'), 'end_diff': 0},   # F4 thirty-third (route): was 760052 pimf b_shift_left
    'pimf_bshr_unbound_off@boot': {'_boot': True, 'matched': 708491, 'stop': ('pimf', 708491, 'e00005a5', 'b_shift_right'), 'end_diff': 0},   # F4 thirty-third (route): was 760056 pimf b_shift_right
    'pimf_bshl_hookx_off@boot': {'_boot': True, 'matched': 708513, 'stop': ('pimf', 708513, 'e00005a1', 'b_shift_left'), 'end_diff': 0},   # F4 thirty-third (route): was 760078 pimf b_shift_left
    'pimf_rv_hookx_off@boot': {'_boot': True, 'matched': 709123, 'stop': ('pimf', 709123, 'e00028d7', 'read_variable'), 'end_diff': 0},   # F4 thirty-third (route): was 760688 pimf read_variable
    'pimf_read_refx_mod_off@boot': {'_boot': True, 'matched': 1114693, 'stop': ('DIFF', 1114693, 'e00025e7', 'read_variable'), 'end_diff': 1},   # F4 thirty-third (route): was 826552 DIFF read_variable
    'pimf_nv_top_58f_off@boot': {'_boot': True, 'matched': 1027531, 'stop': ('pimf', 1027531, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1028753 pimf new_vector
    'pimf_si_no_sign@boot': {'_boot': True, 'matched': 1028219, 'stop': ('pimf', 1028219, 'e0002e5e', 'set_integer'), 'end_diff': 0},   # F4 thirty-third (route): was 1029441 pimf set_integer
    'pimf_sonl_chain2_free_off@boot': {'_boot': True, 'matched': 1028287, 'stop': ('pimf', 1028287, 'e000313a', 'switch_on_non_list'), 'end_diff': 0},   # F4 thirty-third (route): was 1029509 pimf switch_on_non_list
    'pimf_rv_chain2_strg_off@boot': {'_boot': True, 'matched': 1028694, 'stop': ('pimf', 1028694, 'e0002de6', 'read_variable'), 'end_diff': 0},   # F4 thirty-third (route): was 1029916 pimf read_variable
    'pimf_nv_class_d_off@boot': {'_boot': True, 'matched': 1113139, 'stop': ('pimf', 1113139, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1115801 pimf new_vector
    'pimf_cv_long_8_off@boot': {'_boot': True, 'matched': 1331689, 'stop': ('pimf', 1331689, 'e0002f3a', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 1118521 pimf collect_value
    'pimf_nm_r1f_stamp@boot': {'_boot': True, 'matched': 819247, 'stop': ('DIFF', 819247, 'e0002d9f', 'new_module'), 'end_diff': 0},   # F4 thirty-third (route): was 1123144 DIFF new_module
    'pimf_nv_small6_off@boot': {'_boot': True, 'matched': 1134102, 'stop': ('pimf', 1134102, 'e00005c7', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1143344 pimf new_vector
    'pimf_nv_small6_r03@boot': {'_boot': True, 'matched': 1134102, 'stop': ('DIFF', 1134102, 'e00005c7', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1143344 DIFF new_vector
    'pimf_exec_runout2_off@boot': {'_boot': True, 'matched': 3230395, 'stop': ('DIFF', 3230395, 'e00002dd', 'execute'), 'end_diff': 3},   # F4 thirty-third (route): was 1274352 DIFF execute
    'pimf_runout_r0e_off@boot': {'_boot': True, 'matched': 1255974, 'stop': ('DIFF', 1255974, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 1274353 DIFF proceed
    'pimf_nv_top_464_off@boot': {'_boot': True, 'matched': 1325130, 'stop': ('pimf', 1325130, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1330314 pimf new_vector
    'pimf_nv_class_d_9f_off@boot': {'_boot': True, 'matched': 1397752, 'stop': ('pimf', 1397752, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1405728 pimf new_vector
    'pimf_nv_class_a17_off@boot': {'_boot': True, 'matched': 1415049, 'stop': ('pimf', 1415049, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1416399 pimf new_vector
    'pimf_nv_class_rule_off@boot': {'_boot': True, 'matched': 1426951, 'stop': ('pimf', 1426951, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1429435 pimf new_vector
    'pimf_nv_small4_off@boot': {'_boot': True, 'matched': 1427724, 'stop': ('pimf', 1427724, 'e0002e85', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1430263 pimf new_vector
    'pimf_nv_top_10f_off@boot': {'_boot': True, 'matched': 1468489, 'stop': ('pimf', 1468489, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1480620 pimf new_vector
    'pimf_wv_content_last_r03@boot': {'_boot': True, 'matched': 1755846, 'stop': ('DIFF', 1755846, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 1581469 DIFF wait_value
    'pimf_nv_top_rule_off@boot': {'_boot': True, 'matched': 2018714, 'stop': ('pimf', 2018714, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 2025259 pimf new_vector
    'pimf_rv_chain2_atomicx_off@boot': {'_boot': True, 'matched': 9297679, 'stop': ('pimf', 9297679, 'e000313c', 'read_variable'), 'end_diff': 0},   # F4 thirty-third (route): was 2310957 pimf read_variable
    'pimf_xr_shadow_off@boot': {'_boot': True, 'matched': 2832824, 'stop': ('pimf', 2832824, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 2730960 pimf wait_value
    'pimf_wv_last_xr_r19@boot': {'_boot': True, 'matched': 2832824, 'stop': ('DIFF', 2832824, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 2730960 DIFF wait_value
    'pimf_xr_rv_off@boot': {'_boot': True, 'matched': 2832824, 'stop': ('pimf', 2832824, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 2730960 pimf wait_value
    'pimf_xr_rv_tag@boot': {'_boot': True, 'matched': 1555, 'stop': ('DIFF', 1555, 'e000351c', 'read_variable'), 'end_diff': 0},   # F4 twenty-sixth
    'pimf_xr_rv_chain2_first@boot': {'_boot': True, 'matched': 4798, 'stop': ('DIFF', 4798, 'e000164b', 'read_variable'), 'end_diff': 0},   # F4 thirty-third (route): was 4695 DIFF read_variable
    'pimf_xr_wv_fail_r19@boot': {'_boot': True, 'matched': 3773, 'stop': ('DIFF', 3773, 'e0004360', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 3670 DIFF wait_value
    'pimf_runout_budget_off@boot': {'_boot': True, 'matched': 9359364, 'stop': ('pimf', 9359364, '00000201', 'proceed'), 'end_diff': 18},   # F4 thirty-third (route): was 9501572 pimf proceed
    'pimf_runout_budget_clear@boot': {'_boot': True, 'matched': 9359364, 'stop': ('DIFF', 9359364, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 9501572 DIFF proceed
    'pimf_runout_fp_state_low16_off@boot': {'_boot': True, 'matched': 9359364, 'stop': ('pimf', 9359364, '00000201', 'proceed'), 'end_diff': 19},   # F4 thirty-third (route): was 9501572 pimf proceed
    'pimf_w10_arm_top12@boot': {'_boot': True, 'matched': 9359373, 'stop': ('DIFF', 9359373, 'e0003161', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 9501581 DIFF proceed
    'pimf_nm_long_off@boot': {'_boot': True, 'matched': 9839998, 'stop': ('pimf', 9839998, 'e0002d9f', 'new_module'), 'end_diff': 0},   # F4 thirty-third (route): was 9720600 pimf new_module
    'pimf_nm_long_r03_cdesc@boot': {'_boot': True, 'matched': 9839998, 'stop': ('DIFF', 9839998, 'e0002d9f', 'new_module'), 'end_diff': 0},   # F4 thirty-third (route): was 9720600 DIFF new_module
    'pimf_nv_class9_off@boot': {'_boot': True, 'matched': 10759469, 'stop': ('pimf', 10759469, 'e00005c7', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 10758096 pimf new_vector
    'pimf_di_len_rule_off@boot': {'_boot': True, 'matched': 13192994, 'stop': ('pimf', 13192994, '00000201', 'proceed'), 'end_diff': 954},   # F4 thirty-third (route): was 13183004 pimf proceed
    'pimf_ns_top_rule_off@boot': {'_boot': True, 'matched': 13193317, 'stop': ('pimf', 13193317, 'e0004273', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 13183327 pimf new_string
    'pimf_cval_strg_rule_off@boot': {'_boot': True, 'matched': 13193648, 'stop': ('pimf', 13193648, 'e000198d', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13183658 pimf collect_value
    'pimf_cval_refo_long_off@boot': {'_boot': True, 'matched': 13395213, 'stop': ('pimf', 13395213, 'e00032c5', 'collect_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13370040 pimf collect_value
    'pimf_cval_refo_long_stamp@boot': {'_boot': True, 'matched': 13395213, 'stop': ('DIFF', 13395213, 'e00032c5', 'collect_value'), 'end_diff': 1},   # F4 thirty-third (route): was 13370040 DIFF collect_value
    'pimf_cv_long_d_off@boot': {'_boot': True, 'matched': 13395213, 'stop': ('pimf', 13395213, 'e00032c5', 'collect_value'), 'end_diff': 1},   # F4 thirty-third (route): was 13370040 pimf collect_value
    'pimf_gv_vv_xx_off@boot': {'_boot': True, 'matched': 190376384, 'stop': ('pimf', 190376384, '0000022b', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13394176 pimf get_value
    'off_sve_chain2_tdar_held@boot': {'_boot': True, 'matched': 648217, 'stop': ('ref/pu', 648217, 'e000315e', 'set_vector_element'), 'end_diff': 16},   # F4 thirty-third (route): was 13474512 ref/pu set_vector_element
    'off_sve_chain2_s1_plain@boot': {'_boot': True, 'matched': 648217, 'stop': ('DIFF', 648217, 'e000315e', 'set_vector_element'), 'end_diff': 1},   # F4 thirty-third (route): was 13474512 DIFF set_vector_element
    'off_rv_refo_refx_w1c@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route) NOT caught: not reached on the corrected route: was 13474825 ref/pu read_variable
    'off_otw_ext_lc_j1@boot': {'_boot': True, 'matched': 1093608, 'stop': ('ref/pu', 1093608, 'e0002d81', 'otherwise'), 'end_diff': 7},   # F4 thirty-third (route): was 13475581 ref/pu otherwise
    'off_odpf0_refx_wmv_hookx@boot': {'_boot': True, 'matched': 199439892, 'stop': ('ref/pu', 199439892, 'e0078b17', 'write_marked_value'), 'end_diff': 1},   # F4 thirty-third (route): was 13474990 ref/pu write_marked_value
    'off_bb_susp_frame_bve@boot': {'_boot': True, 'matched': 1114108, 'stop': ('ref/pu', 1114108, 'e0002f13', 'b_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 13475421 ref/pu b_vector_element
    'sve_chain2_tdar_0d93@boot': {'_boot': True, 'matched': 648217, 'stop': ('ref/pu', 648217, 'e000315e', 'set_vector_element'), 'end_diff': 16},   # F4 thirty-third (route): was 13474512 ref/pu set_vector_element
    'b_vector_element_susp_unlaid@boot': {'_boot': True, 'matched': 1114108, 'stop': ('pimf', 1114108, 'e0002f13', 'b_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 13475421 pimf b_vector_element
    'b_vector_element_susp_cont_off@boot': {'_boot': True, 'matched': 1117556, 'stop': ('pimf', 1117556, '000002cc', '?'), 'end_diff': 0},   # F4 thirty-third (route): was 13479031 pimf ?
    'b_vector_element_susp_getv_off@boot': {'_boot': True, 'matched': 1126329, 'stop': ('idle', 1126329, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 13523348 idle execute
    'pimf_sve_chain2_off@boot': {'_boot': True, 'matched': 648217, 'stop': ('pimf', 648217, 'e000315e', 'set_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 13474512 pimf set_vector_element
    'pimf_bb_suspend_chain2_off@boot': {'_boot': True, 'matched': 648217, 'stop': ('pimf', 648217, 'e000315e', 'set_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 13474512 pimf set_vector_element
    'pimf_sonl_chain2_unbound_off@boot': {'_boot': True, 'matched': 1398465, 'stop': ('DIFF', 1398465, 'e000313a', 'switch_on_non_list'), 'end_diff': 1},   # F4 thirty-third (route): was 13474931 DIFF switch_on_non_list
    'pimf_goal_ext12_off@boot': {'_boot': True, 'matched': 1093608, 'stop': ('pimf', 1093608, 'e0002d81', 'otherwise'), 'end_diff': 0},   # F4 thirty-third (route): was 13475581 pimf otherwise
    'b_shift_left_susp_unlaid@boot': {'_boot': True, 'matched': 708487, 'stop': ('pimf', 708487, 'e00005a1', 'b_shift_left'), 'end_diff': 0},   # F4 thirty-third (route): was 760052 pimf b_shift_left
    'b_shift_left_susp_cont_off@boot': {'_boot': True, '_limit': 3000000, 'words': 17909144, 'matched': 3000000, 'stop': None, 'end_diff': 0},   # F4 thirty-third (route) caught by the word count (the first 3000000 instructions): was 146682745 pimf read_variable
    'b_shift_left_susp_getv_off@boot': {'_boot': True, '_limit': 3000000, 'words': 18286344, 'matched': 3000000, 'stop': None, 'end_diff': 0},   # F4 thirty-third (route) caught by the word count (the first 3000000 instructions): was 1026868 pimf read_variable
    'b_shift_right_susp_unlaid@boot': {'_boot': True, 'matched': 708491, 'stop': ('pimf', 708491, 'e00005a5', 'b_shift_right'), 'end_diff': 0},   # F4 thirty-third (route): was 760056 pimf b_shift_right
    'b_shift_right_susp_cont_off@boot': {'_boot': True, 'matched': 763394, 'stop': ('pimf', 763394, '000002c7', 'b_and'), 'end_diff': 0},   # F4 thirty-third (route): was 822781 pimf b_and
    'b_shift_right_susp_getv_off@boot': {'_boot': True, '_limit': 3000000, 'words': 18323981, 'matched': 3000000, 'stop': None, 'end_diff': 0},   # F4 thirty-third (route) caught by the word count (the first 3000000 instructions): was 1027930 pimf read_variable
    'b_subtract_susp_cont_off@boot': {'_boot': True, 'matched': 1118239, 'stop': ('DIFF', 1118239, '000002c2', 'b_multiply'), 'end_diff': 0},   # F4 thirty-third (route): was 15191864 DIFF b_multiply
    'b_subtract_susp_getv_off@boot': {'_boot': True, '_limit': 2000000, 'words': 11833057, 'matched': 2000000, 'stop': None, 'end_diff': 0},   # F4 thirty-third (route) caught by the word count (the first 2000000 instructions): was 23067070 pimf execute
    'b_subtract_susp_unlaid@boot': {'_boot': True, 'matched': 1117691, 'stop': ('pimf', 1117691, 'e0002f65', 'b_subtract'), 'end_diff': 0},   # F4 thirty-third (route): was 15191589 pimf b_subtract
    'off_bb_susp_frame_bsub@boot': {'_boot': True, 'matched': 1117691, 'stop': ('ref/pu', 1117691, 'e0002f65', 'b_subtract'), 'end_diff': 0},   # F4 thirty-third (route): was 15191589 ref/pu b_subtract
    'off_bve_elem_vect1_w1d@boot': {'_boot': True, '_from': 16000000, 'matched': 17637625, 'stop': ('ref/pu', 17637625, 'e000319f', 'b_vector_element'), 'end_diff': 2},   # F4 thirty-third (route): was 17629360 ref/pu b_vector_element
    'off_odpf0_refx_wmv_hooko@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route) NOT caught: not reached on the corrected route: was 15260231 ref/pu write_marked_value
    'off_odpf2_unbound_sub_hookx@boot': {'_boot': True, 'matched': 1117691, 'stop': ('DIFF', 1117691, 'e0002f65', 'b_subtract'), 'end_diff': 12},   # F4 thirty-third (route): was 15191589 DIFF b_subtract
    'pimf_bsub_hookx_off@boot': {'_boot': True, 'matched': 1117691, 'stop': ('pimf', 1117691, 'e0002f65', 'b_subtract'), 'end_diff': 0},   # F4 thirty-third (route): was 15191589 pimf b_subtract
    'pimf_exec_runout_neg_off@boot': {'_boot': True, 'matched': 30492241, 'stop': ('DIFF', 30492241, 'e0003106', 'execute'), 'end_diff': 7},   # F4 thirty-third (route): was 17676636 DIFF execute
    'pimf_proceed_runout_neg_off@boot': {'_boot': True, 'matched': 2576246, 'stop': ('DIFF', 2576246, '00000201', 'proceed'), 'end_diff': 26},   # F4 thirty-third (route): was 17676637 DIFF proceed
    'pimf_gat_hook_chain2_free_off@boot': {'_boot': True, 'matched': 1118231, 'stop': ('DIFF', 1118231, 'e0002fbb', 'get_atom[02]'), 'end_diff': 1},   # F4 thirty-third (route): was 13479159 DIFF get_atom[02]
    'pimf_gv_hook_chain2_free_off@boot': {'_boot': True, 'matched': 1117554, 'stop': ('DIFF', 1117554, 'e000316c', 'get_value'), 'end_diff': 1},   # F4 thirty-third (route): was 13479029 DIFF get_value
    'pimf_gv_hook_chain3_free_off@boot': {'_boot': True, 'matched': 807571, 'stop': ('pimf', 807571, '00000254', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 15141632 pimf get_value
    'pimf_gv_vh_xchain2_off@boot': {'_boot': True, 'matched': 1118073, 'stop': ('pimf', 1118073, 'e0002f9c', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13479147 pimf get_value
    'pimf_gv_vv_xchain2_off@boot': {'_boot': True, 'matched': 656145, 'stop': ('pimf', 656145, 'e0002f9c', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13479079 pimf get_value
    'pimf_gv_vv_xychain2_off@boot': {'_boot': True, 'matched': 1118224, 'stop': ('pimf', 1118224, 'e0002f9c', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 15191833 pimf get_value
    'pimf_gv_xrefx_var_hook_off@boot': {'_boot': True, 'matched': 1117700, 'stop': ('pimf', 1117700, 'e0002f9d', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 15191641 pimf get_value
    'pimf_merger_reuse_loop_keep@boot': {'_boot': True, 'matched': 191661575, 'stop': ('DIFF', 191661575, '00000210', 'get_value'), 'end_diff': 4},   # F4 thirty-third (route): was 13476457 DIFF get_bound_value
    'pimf_merger_reuse_loop_off@boot': {'_boot': True, 'matched': 191661575, 'stop': ('pimf', 191661575, '00000210', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13476457 pimf get_bound_value
    'pimf_ns_class_b_off@boot': {'_boot': True, 'matched': 15319781, 'stop': ('pimf', 15319781, 'e0000546', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 15308181 pimf new_string
    'pimf_nv_small1_off@boot': {'_boot': True, 'matched': 15179766, 'stop': ('pimf', 15179766, 'e00005c7', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 15170797 pimf new_vector
    'pimf_smv_refx_hookx_off@boot': {'_boot': True, 'matched': 199340972, 'stop': ('pimf', 199340972, 'e00790be', 'set_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 14392378 pimf set_marked_value
    'pimf_smv_refx_undf_off@boot': {'_boot': True, 'matched': 2174758, 'stop': ('pimf', 2174758, 'e000307b', 'set_marked_value'), 'end_diff': 0},   # F4 thirty-third (route): was 14376238 pimf set_marked_value
    'pimf_sonl_refx_atomx_off@boot': {'_boot': True, 'matched': 1115030, 'stop': ('DIFF', 1115030, 'e000313a', 'switch_on_non_list'), 'end_diff': 0},   # F4 thirty-third (route): was 13476460 DIFF switch_on_non_list
    'pimf_sve_chain2_bound_off@boot': {'_boot': True, 'matched': 768754, 'stop': ('pimf', 768754, 'e000315e', 'set_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 13477253 pimf set_vector_element
    'pimf_wait_ref_atomx_off@boot': {'_boot': True, 'matched': 768390, 'stop': ('DIFF', 768390, 'e000312d', 'wait'), 'end_diff': 0},   # F4 thirty-third (route): was 14435004 DIFF wait
    'pimf_wait_refo_hookx_off@boot': {'_boot': True, 'matched': 199352789, 'stop': ('pimf', 199352789, 'e03ff434', 'wait'), 'end_diff': 0},   # F4 thirty-third (route): was 14386325 pimf wait
    'pimf_xr_carry_rv_off@boot': {'_boot': True, 'matched': 13411346, 'stop': ('pimf', 13411346, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13478076 pimf wait_value
    'pimf_xr_carry_wint_off@boot': {'_boot': True, 'matched': 13411346, 'stop': ('pimf', 13411346, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13478076 pimf wait_value
    'pimf_xr_sonv_off@boot': {'_boot': True, 'matched': 13411346, 'stop': ('pimf', 13411346, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 13478076 pimf wait_value
    'pimf_wake_mixed_off@boot': {'_boot': True, 'matched': 199373150, 'stop': ('pimf', 199373150, 'e046818d', 'get_integer'), 'end_diff': 0},   # F4 thirty-third (route): was 19303640 pimf get_value
    'pimf_gv_xrefx_hook_yrefx_off@boot': {'_boot': True, 'matched': 1117730, 'stop': ('pimf', 1117730, 'e0002f9d', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 21258464 pimf get_value
    'pimf_gv_hook_xchain2_var_off@boot': {'_boot': True, 'matched': 1117753, 'stop': ('pimf', 1117753, 'e0003160', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 21258487 pimf get_value
    'pimf_gv_xx_hook_var_off@boot': {'_boot': True, 'matched': 199259530, 'stop': ('pimf', 199259530, 'e003e9d5', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 21350445 pimf get_value
    'pimf_wait_value_atoms_fail_off@boot': {'_boot': True, 'matched': 21665439, 'stop': ('pimf', 21665439, 'e000347f', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 21850822 pimf wait_value
    'pimf_cval_strg_big_off@boot': {'_boot': True, 'matched': 7399, 'stop': ('DIFF', 7399, 'e000198d', 'collect_value'), 'end_diff': 2},   # F4 thirty-third (route): was 7296 DIFF collect_value
    'off_wv_odsf2_mar1@boot': {'_boot': True, '_from': 20000000, 'matched': 21665439, 'stop': ('ref/pu', 21665439, 'e000347f', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 21850822 ref/pu wait_value
    # F4 thirty-first milestone (OBSERVED, F4_INJ_ONLY on the committed code)
    'pimf_runout_fp_vect3o_off@boot': {'_boot': True, 'matched': 7244721, 'stop': ('pimf', 7244721, '00000255', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 35408447 pimf proceed
    'pimf_ns_class_cd_off@boot': {'_boot': True, 'matched': 44435811, 'stop': ('pimf', 44435811, 'e0004273', 'new_string'), 'end_diff': 0},   # F4 thirty-third (route): was 44437827 pimf new_string
    'pimf_bve_refo2_flt_off@boot': {'_boot': True, 'matched': 46038077, 'stop': ('pimf', 46038077, 'e000319f', 'b_vector_element'), 'end_diff': 0},   # F4 thirty-third (route): was 46034198 pimf b_vector_element
    'pimf_string_fail_flt_off@boot': {'_boot': True, 'matched': 46038094, 'stop': ('pimf', 46038094, 'e000318b', 'string'), 'end_diff': 0},   # F4 thirty-third (route): was 46034215 pimf string
    'pimf_enq_w10_off@boot': {'_boot': True, 'matched': 101945460, 'stop': ('DIFF', 101945460, '00000260', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 52734477 DIFF proceed
    'pimf_susp_w10_off@boot': {'_boot': True, 'matched': 33899868, 'stop': ('DIFF', 33899868, 'e000071a', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 122467767 DIFF suspend
    'pimf_susp_slit_arm_off@boot': {'_boot': True, 'matched': 51965147, 'stop': ('pimf', 51965147, 'e00002b6', 'suspend'), 'end_diff': 0},   # F4 thirty-third (route): was 54112429 pimf suspend
    # F4 thirtieth milestone (OBSERVED, F4_INJ_ONLY on the committed code)
    'off_cv_page_cnd@boot': {'_boot': True, 'matched': 7399, 'stop': ('DIFF', 7399, 'e000198d', 'collect_value'), 'end_diff': 2},   # F4 thirty-third (route): was 7296 DIFF collect_value
    'pimf_big_refill_d_off@boot': {'_boot': True, 'matched': 1113139, 'stop': ('pimf', 1113139, 'e0002d33', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 1115801 pimf new_vector
    'pimf_cv_long_page_off@boot': {'_boot': True, 'matched': 13395213, 'stop': ('DIFF', 13395213, 'e00032c5', 'collect_value'), 'end_diff': 2},   # F4 thirty-third (route): was 13370040 DIFF collect_value
    'pimf_fp_load_eq_off@boot': {'_boot': True, 'matched': 19461510, 'stop': ('DIFF', 19461510, '00000201', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 26525548 DIFF proceed
    'pimf_host_room_floor@boot': {'_boot': True, 'words': 1094520003, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route) NOT caught: reached, no difference: was 146682101 pimf read_variable
    'pimf_nv_small5_off@boot': {'_boot': True, 'matched': 30975330, 'stop': ('pimf', 30975330, 'e00005c7', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 30974553 pimf new_vector
    'pimf_xr_carry_rv_refx_off@boot': {'_boot': True, 'matched': 32347862, 'stop': ('pimf', 32347862, 'e000332d', 'wait_value'), 'end_diff': 0},   # F4 thirty-third (route): was 32387650 pimf wait_value
    'pimf_runout_fp_precheck_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # F4 thirty-third (route) NOT caught: not reached on the corrected route: was 146682101 pimf read_variable
    'host_drain_off@boot': {'_boot': True, 'matched': 28368476, 'stop': ('pimf', 28368476, 'e0003a82', 'scsi_command'), 'end_diff': 46},   # F4 thirty-third (route): was 28572542 pimf scsi_command
    # F4 thirty-second milestone (OBSERVED 2026-12-18, each `--inject NAME --boot` on the code of the pin run)
    'off_bve_elem_vect4_w1d@boot': {'_boot': True, '_from': 57000000, 'matched': 58631563, 'stop': ('ref/pu', 58631563, 'e000319f', 'b_vector_element'), 'end_diff': 2},   # F4 thirty-third (route): was 58619151 ref/pu b_vector_element
    'pimf_nv_small0_off@boot': {'_boot': True, 'matched': 61312583, 'stop': ('pimf', 61312583, 'e00005c7', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 61320735 pimf new_vector
    'pimf_exec_runout0_off@boot': {'_boot': True, 'matched': 2576245, 'stop': ('pimf', 2576245, 'e0003274', 'execute'), 'end_diff': 0},   # F4 thirty-third (route): was 61718260 pimf execute
    'pimf_gv_xrefx_var_yrefx_off@boot': {'_boot': True, 'matched': 3508845, 'stop': ('pimf', 3508845, 'e0002f9d', 'get_value'), 'end_diff': 0},   # F4 thirty-third (route): was 68447926 pimf get_value
    'pimf_gv_var_chain3_free_off@boot': {'_boot': True, 'matched': 773676, 'stop': ('DIFF', 773676, '00000254', 'get_value'), 'end_diff': 2},   # F4 thirty-third (route): was 79008909 DIFF get_value
    'pimf_rv_shared_1a_off@boot': {'_boot': True, 'matched': 87165188, 'stop': ('pimf', 87165188, 'e0003175', 'read_variable'), 'end_diff': 0},   # F4 thirty-third (route): was 87178206 pimf read_variable
    'pimf_scsi_wait_r0e_off@boot': {'_boot': True, 'matched': 828078, 'stop': ('DIFF', 828078, '00000201', 'proceed'), 'end_diff': 0},   # F4 thirty-third (route): was 90964564 DIFF proceed
    'pimf_cv_long_page_edge_off@boot': {'_boot': True, 'matched': 97595862, 'stop': ('DIFF', 97595862, 'e00030bb', 'collect_value'), 'end_diff': 2},   # F4 thirty-third (route): was 97614712 DIFF collect_value
    'pimf_runout_before_slit_off@boot': {'_boot': True, 'matched': 33899868, 'stop': ('DIFF', 33899868, 'e000071a', 'proceed'), 'end_diff': 27},   # F4 thirty-third (route): was 114192942 DIFF proceed
    'pimf_runout_exit_high_off@boot': {'_boot': True, 'matched': 33899868, 'stop': ('pimf', 33899868, 'e000071a', 'proceed'), 'end_diff': 29},   # F4 thirty-third (route): was 114192942 pimf proceed
    'pimf_nv_class7_off@boot': {'_boot': True, 'matched': 129398371, 'stop': ('pimf', 129398371, 'e00005c7', 'new_vector'), 'end_diff': 0},   # F4 thirty-third (route): was 129454089 pimf new_vector
    'pimf_soc_w10_off@boot': {'_boot': True, 'matched': 11332804, 'stop': ('DIFF', 11332804, 'e000041e', 'proceed'), 'end_diff': 1},   # F4 thirty-third (route): was 133417615 DIFF proceed
    # (the thirty-third's NOT caught rows whose reason is in SUPERSEDED / OFF_ROUTE)
    'pimf_bve_refo2_unbound_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_atomic_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_atomicx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_refx_unbound_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_unbound_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_vect0_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_vect1_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_vect3_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_vect4_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refx_atomic_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_merger_vect_push_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_wait_refx_hookx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see SUPERSEDED
    'pimf_bve_refo_hookx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_bve_refo_refx_atomic_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_egp_nonempty_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_gv_hook_value_ychain2_free_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_gv_value_ychain2_free_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_gv_value_ychain3_free_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_gv_vv_chain3_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_gv_xchain2_var_hook2_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_rv_chain2_refx_atomic_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_rv_refo_refx_atomic_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_rv_refo_refx_unbound_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_rv_refx2_atomic_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_rv_refx_chain_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_rv_refx_hookx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_rv_shared_chain3_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_sderef_64@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_so_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_sonl_refx_hookx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_sonv_refo_hookx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_sonv_refx_hookx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    'pimf_wake_many_other_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: see OFF_ROUTE
    # F4 thirty-third milestone: its new rules and readings, OBSERVED on the pinned run
    'add_extended_susp_cont_off@boot': {'_boot': True, 'matched': 199208935, 'stop': ('pimf', 199208935, '000002b2', '?'), 'end_diff': 0},
    'add_extended_susp_getv_off@boot': {'_boot': True, 'matched': 199909772, 'stop': ('pimf', 199909772, 'e0086f99', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'add_extended_susp_unlaid@boot': {'_boot': True, 'matched': 199208850, 'stop': ('pimf', 199208850, 'e00f5b34', 'add_extended'), 'end_diff': 0},
    'alarm_off@boot': {'_boot': True, 'matched': 199203138, 'stop': ('idle', 199203138, '00000202', 'execute'), 'end_diff': 0},
    'alarm_time_still@boot': {'_boot': True, 'matched': 199333787, 'stop': ('pimf', 199333787, 'e03deddd', 'subtract_bignum'), 'end_diff': 0},
    'b_modulo_susp_cont_off@boot': {'_boot': True, 'matched': 199397619, 'stop': ('pimf', 199397619, '000002c5', 'b_shift_left'), 'end_diff': 0},
    'b_modulo_susp_getv_off@boot': {'_boot': True, 'matched': 199491159, 'stop': ('idle', 199491159, '00000202', 'execute'), 'end_diff': 0},
    'b_modulo_susp_unlaid@boot': {'_boot': True, 'matched': 199397552, 'stop': ('pimf', 199397552, 'e00f2232', 'b_modulo'), 'end_diff': 0},
    'create_shoen_susp_cont_off@boot': {'_boot': True, 'matched': 199257784, 'stop': ('pimf', 199257784, '000002e0', '?'), 'end_diff': 0},
    'create_shoen_susp_getv_off@boot': {'_boot': True, 'matched': 199257976, 'stop': ('pimf', 199257976, 'e002518a', 'add_shoen_resource'), 'end_diff': 0},
    'create_shoen_susp_unlaid@boot': {'_boot': True, 'matched': 199257661, 'stop': ('pimf', 199257661, 'e00250b0', 'create_shoen'), 'end_diff': 0},
    'dcode_to_proc_unlaid@boot': {'_boot': True, 'matched': 199201708, 'stop': ('pimf', 199201708, 'e0465b02', 'enqueue_goal_to_processor'), 'end_diff': 16},
    'disconnect_off@boot': {'_boot': True, 'matched': 199204754, 'stop': ('idle', 199204754, '00000202', 'execute'), 'end_diff': 0},
    'ecr10_bit11@boot': {'_boot': True, 'matched': 199202527, 'stop': ('ref/pu', 199202527, 'e0467a67', 'system_timer'), 'end_diff': 1},
    'ecr3a_one@boot': {'_boot': True, 'matched': 199333787, 'stop': ('pimf', 199333787, 'e03deddd', 'subtract_bignum'), 'end_diff': 0},
    'ecr3a_unlaid@boot': {'_boot': True, 'matched': 199202527, 'stop': ('pimf', 199202527, 'e0467a67', 'system_timer'), 'end_diff': 0},
    'fep_event_off@boot': {'_boot': True, 'matched': 199708529, 'stop': ('idle', 199708529, '00000202', 'execute'), 'end_diff': 0},
    'gmi_unset@boot': {'_boot': True, 'matched': 191662962, 'stop': ('ref/pu', 191662962, 'e048423a', 'scsi_command'), 'end_diff': 8},
    'off_alarm_shift@boot': {'_boot': True, 'matched': 199203139, 'stop': ('ref/pu', 199203139, '00000201', 'proceed'), 'end_diff': 2},
    'off_asr_pull@boot': {'_boot': True, 'matched': 122, 'stop': ('DIFF', 122, 'e0003dab', 'add_shoen_resource'), 'end_diff': 0},
    'off_bb_susp_frame_addx@boot': {'_boot': True, 'matched': 199208850, 'stop': ('ref/pu', 199208850, 'e00f5b34', 'add_extended'), 'end_diff': 0},
    'off_bb_susp_frame_bmod@boot': {'_boot': True, 'matched': 199397552, 'stop': ('ref/pu', 199397552, 'e00f2232', 'b_modulo'), 'end_diff': 0},
    'off_bb_susp_frame_cs@boot': {'_boot': True, 'matched': 199257661, 'stop': ('ref/pu', 199257661, 'e00250b0', 'create_shoen'), 'end_diff': 0},
    'off_bb_susp_frame_cs_two@boot': {'_boot': True, 'matched': 199908075, 'stop': ('ref/pu', 199908075, 'e00250e5', 'create_shoen'), 'end_diff': 0},
    'off_bb_susp_frame_p2c@boot': {'_boot': True, 'matched': 191064192, 'stop': ('ref/pu', 191064192, 'e000284c', 'predicate_to_code'), 'end_diff': 0},
    'off_bb_susp_frame_p2c_y@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'off_bb_susp_frame_so4@boot': {'_boot': True, 'matched': 199892481, 'stop': ('ref/pu', 199892481, 'e01695c3', 'string_operation'), 'end_diff': 0},
    'off_bb_susp_frame_sve_y@boot': {'_boot': True, 'matched': 199345739, 'stop': ('ref/pu', 199345739, 'e038c60a', 'set_vector_element'), 'end_diff': 0},
    'off_boot_adf3@boot': {'_boot': True, 'matched': 3, 'stop': ('ref/pu', 3, 'e0001e84', 'predicate_to_code'), 'end_diff': 0},
    'off_c2p_const_em2@boot': {'_boot': True, 'matched': 199257567, 'stop': ('ref/pu', 199257567, 'e007c750', 'code_to_predicate'), 'end_diff': 0},
    'off_code_at_entry@boot': {'_boot': True, 'matched': 199793732, 'stop': ('DIFF', 199793732, 'e0132418', 'code'), 'end_diff': 0},
    'off_create_shoen@boot': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 177},
    'off_cs_adf3@boot': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 163},
    'off_cs_cnd1@boot': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 177},
    'off_cs_pull@boot': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 1},
    'off_cs_shift@boot': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 173},
    'off_cs_sub1@boot': {'_boot': True, 'matched': 27, 'stop': ('ref/pu', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 152},
    'off_cs_two_jmpf8@boot': {'_boot': True, 'matched': 199908075, 'stop': ('ref/pu', 199908075, 'e00250e5', 'create_shoen'), 'end_diff': 17},
    'off_cs_two_range@boot': {'_boot': True, 'matched': 199908075, 'stop': ('ref/pu', 199908075, 'e00250e5', 'create_shoen'), 'end_diff': 17},
    'off_cs_two_shift@boot': {'_boot': True, 'matched': 199908075, 'stop': ('ref/pu', 199908075, 'e00250e5', 'create_shoen'), 'end_diff': 17},
    'off_dcode_goal_slit_j1@boot': {'_boot': True, '_from': 165000000, 'matched': 165453769, 'stop': ('ref/pu', 165453769, 'e000311f', 'b_add'), 'end_diff': 8},   # (from 199000000: 199209632, enqueue_goal_to_processor)
    'off_deref_adf3_0d64@boot': {'_boot': True, '_from': 199000000, 'matched': 199397506, 'stop': ('ref/pu', 199397506, 'e012dc49', 'get_value'), 'end_diff': 1},
    'off_deref_adf3_0d65@boot': {'_boot': True, 'matched': 199309690, 'stop': ('ref/pu', 199309690, 'e046ba2a', 'get_nil'), 'end_diff': 0},
    'off_deref_adf3_0d68@boot': {'_boot': True, 'matched': 199420162, 'stop': ('ref/pu', 199420162, 'e01213ba', 'get_value'), 'end_diff': 1},
    'off_deref_adf3_0da4@boot': {'_boot': True, '_from': 199000000, 'matched': 199201872, 'stop': ('ref/pu', 199201872, '00000274', 'enqueue_goal_to_processor'), 'end_diff': 3},
    'off_deref_adf3_0da5@boot': {'_boot': True, 'matched': 191653984, 'stop': ('ref/pu', 191653984, '0000026e', 'predicate_to_code'), 'end_diff': 0},
    'off_deref_adf3_0dac@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'off_deref_adf3_0dc3@boot': {'_boot': True, '_from': 199000000, 'matched': 199311618, 'stop': ('ref/pu', 199311618, 'e05298ef', 'change_element_size'), 'end_diff': 7},
    'off_di_rem_jr@boot': {'_boot': True, '_from': 199000000, 'words': 1094519998, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # caught by the word count only, -5
    'off_di_tail_cancel@boot': {'_boot': True, '_from': 199000000, 'matched': 199194831, 'stop': ('ref/pu', 199194831, '00000201', 'proceed'), 'end_diff': 32},
    'off_di_tail_shift@boot': {'_boot': True, 'matched': 199194831, 'stop': ('ref/pu', 199194831, '00000201', 'proceed'), 'end_diff': 32},
    'off_disconnect_j1@boot': {'_boot': True, 'matched': 199204755, 'stop': ('ref/pu', 199204755, '00000201', 'proceed'), 'end_diff': 26},
    'off_egp_slit_shift@boot': {'_boot': True, 'matched': 13395246, 'stop': ('ref/pu', 13395246, 'e00027ce', 'enqueue_goal_with_priority'), 'end_diff': 0},
    'off_entry_below_j1@boot': {'_boot': True, 'matched': 61361, 'stop': ('DIFF', 61361, 'e00027ce', 'enqueue_goal_with_priority'), 'end_diff': 6},
    'off_entry_below_jmpf8@boot': {'_boot': True, 'matched': 61361, 'stop': ('ref/pu', 61361, 'e00027ce', 'enqueue_goal_with_priority'), 'end_diff': 4},
    'off_ex_jr@boot': {'_boot': True, 'matched': 191664945, 'stop': ('DIFF', 191664945, 'e00252d0', 'raise'), 'end_diff': 12},
    'off_ex_jr6@boot': {'_boot': True, 'matched': 191664945, 'stop': ('ref/pu', 191664945, 'e00252d0', 'raise'), 'end_diff': 24},
    'off_ex_shift@boot': {'_boot': True, 'matched': 191664945, 'stop': ('ref/pu', 191664945, 'e00252d0', 'raise'), 'end_diff': 24},
    'off_ex_ttv@boot': {'_boot': True, 'matched': 191664945, 'stop': ('ref/pu', 191664945, 'e00252d0', 'raise'), 'end_diff': 24},
    'off_fp_end_borrow@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'off_fp_end_s2_imm@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'off_fp_end_shift@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'off_fp_frame@boot': {'_boot': True, 'matched': 33, 'stop': ('ref/pu', 33, '00000201', 'proceed'), 'end_diff': 0},
    'off_gat_odpf4_other@boot': {'_boot': True, 'matched': 199041184, 'stop': ('ref/pu', 199041184, 'e0056398', 'get_atom[05]'), 'end_diff': 0},
    'off_gbv_direct_mrb@boot': {'_boot': True, 'matched': 199208834, 'stop': ('ref/pu', 199208834, 'e008d712', 'get_bound_value'), 'end_diff': 8},
    'off_hoc_deref@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'off_identify_j1@boot': {'_boot': True, '_from': 199000000, 'matched': 199204868, 'stop': ('ref/pu', 199204868, '00000201', 'proceed'), 'end_diff': 33},
    'off_merger_out_adf3@boot': {'_boot': True, 'matched': 191661583, 'stop': ('ref/pu', 191661583, '00000210', 'get_value'), 'end_diff': 13},
    'off_mid_unlink_rec_s2@boot': {'_boot': True, 'matched': 199249717, 'stop': ('ref/pu', 199249717, 'e00735b0', 'get_bound_value'), 'end_diff': 7},
    'off_mid_unlink_s2@boot': {'_boot': True, 'matched': 199208494, 'stop': ('ref/pu', 199208494, 'e00251da', 'get_bound_value'), 'end_diff': 7},
    'off_module_at_entry@boot': {'_boot': True, 'words': 1094520007, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # caught by the word count only, +4
    'off_na_ext_event_j1@boot': {'_boot': True, '_from': 199000000, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'off_na_ext_event_shift@boot': {'_boot': True, '_from': 199000000, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'off_nstr_adf3_0dc4@boot': {'_boot': True, 'matched': 199397537, 'stop': ('ref/pu', 199397537, '00000259', 'set_string_element'), 'end_diff': 1},
    'off_odpf0_refx_listx@boot': {'_boot': True, 'matched': 199417345, 'stop': ('ref/pu', 199417345, 'e0120f58', 'put_marked_value'), 'end_diff': 0},
    'off_odpf0_refx_mhook@boot': {'_boot': True, 'matched': 199429144, 'stop': ('ref/pu', 199429144, 'e003e9d3', 'put_marked_value'), 'end_diff': 0},
    'off_odpf0_refx_strgx@boot': {'_boot': True, 'matched': 199798785, 'stop': ('ref/pu', 199798785, 'e01384ec', 'put_marked_value'), 'end_diff': 0},
    'off_odpf0_refx_wmv_atomo@boot': {'_boot': True, 'matched': 199415262, 'stop': ('ref/pu', 199415262, 'e011df82', 'write_marked_value'), 'end_diff': 1},
    'off_odpf0_refx_wmv_atomx@boot': {'_boot': True, 'matched': 191063963, 'stop': ('ref/pu', 191063963, 'e000280f', 'write_marked_value'), 'end_diff': 1},
    'off_odpf0_refx_wmv_code@boot': {'_boot': True, 'matched': 199246909, 'stop': ('ref/pu', 199246909, 'e00365f1', 'write_marked_value'), 'end_diff': 1},
    'off_odpf0_refx_wmv_intx@boot': {'_boot': True, 'matched': 199200104, 'stop': ('ref/pu', 199200104, 'e0465a25', 'write_marked_value'), 'end_diff': 1},
    'off_odpf0_refx_wmv_mhook@boot': {'_boot': True, 'matched': 199212127, 'stop': ('ref/pu', 199212127, 'e002750b', 'write_marked_value'), 'end_diff': 0},
    'off_odpf0_refx_wmv_strgx@boot': {'_boot': True, 'matched': 199909234, 'stop': ('ref/pu', 199909234, 'e042f851', 'write_marked_value'), 'end_diff': 1},
    'off_odpf2_unbound_mod_refo@boot': {'_boot': True, 'matched': 199397552, 'stop': ('DIFF', 199397552, 'e00f2232', 'b_modulo'), 'end_diff': 12},
    'off_odpf2_unbound_sub_refx@boot': {'_boot': True, 'matched': 199333942, 'stop': ('DIFF', 199333942, 'e0405ec5', 'b_subtract'), 'end_diff': 13},
    'off_otw_ext_long_jr@boot': {'_boot': True, 'matched': 200104088, 'stop': ('DIFF', 200104088, 'e00af462', 'otherwise'), 'end_diff': 7},
    'off_otw_ext_long_multiway@boot': {'_boot': True, 'matched': 200104088, 'stop': ('ref/pu', 200104088, 'e00af462', 'otherwise'), 'end_diff': 5},
    'off_otw_ext_long_prior@boot': {'_boot': True, 'matched': 200104088, 'stop': ('ref/pu', 200104088, 'e00af462', 'otherwise'), 'end_diff': 5},
    'off_otw_ext_long_shift@boot': {'_boot': True, 'matched': 200104088, 'stop': ('ref/pu', 200104088, 'e00af462', 'otherwise'), 'end_diff': 6},
    'off_pk_export_weight_cnd1@boot': {'_boot': True, '_from': 170000000, 'matched': 170789381, 'stop': ('ref/pu', 170789381, 'e0002956', 'otherwise'), 'end_diff': 5},
    'off_pk_type10_shift@boot': {'_boot': True, 'matched': 170789381, 'stop': ('ref/pu', 170789381, 'e0002956', 'otherwise'), 'end_diff': 1},
    'off_pk_weight_adf3_carry@boot': {'_boot': True, '_from': 170000000, 'matched': 170789381, 'stop': ('ref/pu', 170789381, 'e0002956', 'otherwise'), 'end_diff': 23},
    'off_pop32_plain@boot': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 3},
    'off_scsi_copy_cnd1@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'off_scsi_copy_jmpf8@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'off_soc_cancel_mdr2_2@boot': {'_boot': True, 'matched': 199506750, 'stop': ('DIFF', 199506750, 'e0121570', 'switch_on_constant'), 'end_diff': 0},
    'off_sp_jr@boot': {'_boot': True, 'matched': 199201708, 'stop': ('ref/pu', 199201708, 'e0465b02', 'enqueue_goal_to_processor'), 'end_diff': 20},
    'off_sp_multiway@boot': {'_boot': True, 'matched': 199201708, 'stop': ('ref/pu', 199201708, 'e0465b02', 'enqueue_goal_to_processor'), 'end_diff': 20},
    'off_sp_prior@boot': {'_boot': True, 'matched': 199201708, 'stop': ('ref/pu', 199201708, 'e0465b02', 'enqueue_goal_to_processor'), 'end_diff': 20},
    'off_sp_shift@boot': {'_boot': True, 'matched': 199201708, 'stop': ('ref/pu', 199201708, 'e0465b02', 'enqueue_goal_to_processor'), 'end_diff': 20},
    'off_ss_bitmap_const@boot': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 18},
    'off_ss_cnd1@boot': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 18},
    'off_ss_dr_prev_alu@boot': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 15},
    'off_ss_jmpf8@boot': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 12},
    'off_ss_old_tdar@boot': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 21},
    'off_ss_pe_shift@boot': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 18},
    'off_ss_ttv@boot': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 0},
    'off_ss_v2t@boot': {'_boot': True, 'matched': 44, 'stop': ('ref/pu', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 18},
    'off_sve_cancel_v1@boot': {'_boot': True, 'matched': 199202411, 'stop': ('ref/pu', 199202411, 'e045d8fe', 'set_vector_element'), 'end_diff': 1},
    'off_sve_cancel_v5@boot': {'_boot': True, '_from': 199000000, 'matched': 199440923, 'stop': ('ref/pu', 199440923, '00000251', 'set_vector_element'), 'end_diff': 1},
    'off_sve_cancel_v6@boot': {'_boot': True, 'matched': 199210672, 'stop': ('ref/pu', 199210672, 'e0078e51', 'set_vector_element'), 'end_diff': 1},
    'off_sve_diff_walk_j1@boot': {'_boot': True, 'matched': 199426242, 'stop': ('DIFF', 199426242, 'e007fb66', 'set_vector_element'), 'end_diff': 4},
    'off_sve_old_vect6_w1d@boot': {'_boot': True, '_from': 199000000, 'matched': 199217505, 'stop': ('ref/pu', 199217505, 'e0086f88', 'set_vector_element'), 'end_diff': 2},
    'off_timer_ecr@boot': {'_boot': True, 'matched': 199202529, 'stop': ('ref/pu', 199202529, 'e0467a69', 'modname_to_module'), 'end_diff': 9},
    'off_timer_high@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'off_to_proc_args_jr@boot': {'_boot': True, 'matched': 199238691, 'stop': ('DIFF', 199238691, 'e038c5ef', 'enqueue_goal_to_processor'), 'end_diff': 5},
    'off_to_proc_args_multiway@boot': {'_boot': True, 'matched': 199238691, 'stop': ('ref/pu', 199238691, 'e038c5ef', 'enqueue_goal_to_processor'), 'end_diff': 9},
    'off_to_proc_susp_frames@boot': {'_boot': True, 'matched': 199201708, 'stop': ('ref/pu', 199201708, 'e0465b02', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'off_velem_vect_w1d@boot': {'_boot': True, 'matched': 199491881, 'stop': ('ref/pu', 199491881, '00000227', 'vector_element'), 'end_diff': 2},
    'off_wat_direct_mrb@boot': {'_boot': True, 'matched': 199417352, 'stop': ('ref/pu', 199417352, 'e0121007', 'wait_atom'), 'end_diff': 0},
    'off_wat_odpf4_other@boot': {'_boot': True, 'matched': 199210075, 'stop': ('ref/pu', 199210075, 'e0084268', 'wait_atom[08]'), 'end_diff': 0},
    'off_watom_chain_match@boot': {'_boot': True, 'matched': 199420372, 'stop': ('DIFF', 199420372, 'e0120f0a', 'wait_atom[05]'), 'end_diff': 1},
    'off_watom_mrb_match@boot': {'_boot': True, 'matched': 199795066, 'stop': ('ref/pu', 199795066, 'e0132a28', 'wait_atom[01]'), 'end_diff': 0},
    'off_wint_chain_match@boot': {'_boot': True, 'matched': 199245766, 'stop': ('DIFF', 199245766, 'e008a5ed', 'wait_integer'), 'end_diff': 1},
    'off_wint_direct_mrb@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'off_wint_odpf4_other@boot': {'_boot': True, 'matched': 199673056, 'stop': ('ref/pu', 199673056, 'e04138c5', 'wait_integer'), 'end_diff': 0},
    'off_wv_const@boot': {'_boot': True, 'matched': 199202261, 'stop': ('ref/pu', 199202261, 'e045d87f', 'wait_value'), 'end_diff': 2},
    'off_wv_exit_cnd1@boot': {'_boot': True, 'matched': 199199206, 'stop': ('ref/pu', 199199206, 'e013dfcc', 'wait_value'), 'end_diff': 6},
    'off_wv_exit_j1@boot': {'_boot': True, 'matched': 199199206, 'stop': ('DIFF', 199199206, 'e013dfcc', 'wait_value'), 'end_diff': 6},
    'off_wv_jmpf8@boot': {'_boot': True, 'matched': 199202261, 'stop': ('ref/pu', 199202261, 'e045d87f', 'wait_value'), 'end_diff': 2},
    'off_wv_vect_alf_equal@boot': {'_boot': True, 'matched': 199264638, 'stop': ('ref/pu', 199264638, 'e013e620', 'wait_value'), 'end_diff': 0},
    'off_wv_vect_next_s2@boot': {'_boot': True, 'matched': 199264638, 'stop': ('ref/pu', 199264638, 'e013e620', 'wait_value'), 'end_diff': 0},
    'off_wv_vect_ttv@boot': {'_boot': True, 'matched': 199264638, 'stop': ('ref/pu', 199264638, 'e013e620', 'wait_value'), 'end_diff': 0},
    'pimf_addx_y_unbound_off@boot': {'_boot': True, 'matched': 199208850, 'stop': ('pimf', 199208850, 'e00f5b34', 'add_extended'), 'end_diff': 0},
    'pimf_alarm_arm_off@boot': {'_boot': True, 'matched': 199203139, 'stop': ('pimf', 199203139, '00000201', 'proceed'), 'end_diff': 0},
    'pimf_allow_hook_off@boot': {'_boot': True, 'matched': 199845814, 'stop': ('pimf', 199845814, 'e0025179', 'allow_shoen_resource_report'), 'end_diff': 0},
    'pimf_allow_running_off@boot': {'_boot': True, 'matched': 199846798, 'stop': ('pimf', 199846798, 'e0025179', 'allow_shoen_resource_report'), 'end_diff': 0},
    'pimf_allow_supply_off@boot': {'_boot': True, 'matched': 199276616, 'stop': ('pimf', 199276616, 'e0025179', 'allow_shoen_resource_report'), 'end_diff': 0},
    'pimf_apply_deref0_off@boot': {'_boot': True, 'matched': 199257997, 'stop': ('pimf', 199257997, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_deref_long_off@boot': {'_boot': True, 'matched': 199849322, 'stop': ('pimf', 199849322, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_deref_off@boot': {'_boot': True, 'matched': 191665098, 'stop': ('pimf', 191665098, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_free1_off@boot': {'_boot': True, 'matched': 199745834, 'stop': ('DIFF', 199745834, '000002f1', 'apply'), 'end_diff': 2},   # 2026-12-31 (the held initialize's image): was a pimf stop, end_diff 6 -- the arm-off path now writes (10 : 1) and DIFFs
    'pimf_apply_free_stamp@boot': {'_boot': True, 'matched': 199249562, 'stop': ('DIFF', 199249562, 'e002fd5e', 'apply'), 'end_diff': 1},
    'pimf_apply_high_prio_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_apply_long_off@boot': {'_boot': True, 'matched': 199201874, 'stop': ('pimf', 199201874, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_mrb_atom_off@boot': {'_boot': True, 'matched': 199929036, 'stop': ('DIFF', 199929036, '000002f1', 'apply'), 'end_diff': 2},
    'pimf_apply_mrb_off@boot': {'_boot': True, 'matched': 199929036, 'stop': ('pimf', 199929036, '000002f1', 'apply'), 'end_diff': 0},
    'pimf_apply_packet_off@boot': {'_boot': True, 'matched': 199257997, 'stop': ('pimf', 199257997, '000002f1', 'apply'), 'end_diff': 1},
    'pimf_arm_budget_top_old@boot': {'_boot': True, 'matched': 199257996, 'stop': ('DIFF', 199257996, 'e0025193', 'otherwise'), 'end_diff': 2},
    'pimf_arm_high_req_off@boot': {'_boot': True, 'matched': 199998588, 'stop': ('pimf', 199998588, '00000201', 'proceed'), 'end_diff': 65},
    'pimf_arm_high_top_old@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_arm_top_old@boot': {'_boot': True, 'matched': 199209308, 'stop': ('DIFF', 199209308, 'e00252d1', 'proceed'), 'end_diff': 2},
    'pimf_arm_vect3o_off@boot': {'_boot': True, 'matched': 95253178, 'stop': ('pimf', 95253178, 'e0003133', 'proceed'), 'end_diff': 0},
    'pimf_asr_dormant_off@boot': {'_boot': True, 'matched': 199257978, 'stop': ('pimf', 199257978, 'e002518a', 'add_shoen_resource'), 'end_diff': 0},
    'pimf_asr_new_y@boot': {'_boot': True, 'matched': 122, 'stop': ('DIFF', 122, 'e0003dab', 'add_shoen_resource'), 'end_diff': 0},
    'pimf_asr_running_off@boot': {'_boot': True, 'matched': 199846429, 'stop': ('pimf', 199846429, 'e002518a', 'add_shoen_resource'), 'end_diff': 0},
    'pimf_b_string_mrb_off@boot': {'_boot': True, 'matched': 199315481, 'stop': ('pimf', 199315481, 'e0533360', 'b_string'), 'end_diff': 0},
    'pimf_b_vector_copy@boot': {'_boot': True, 'matched': 199928762, 'stop': ('DIFF', 199928762, 'e007c707', 'b_vector'), 'end_diff': 1},
    'pimf_bb_susp_dcode_next@boot': {'_boot': True, 'matched': 199208932, 'stop': ('DIFF', 199208932, '000002c0', 'b_add'), 'end_diff': 0},
    'pimf_bignum_empty_copy@boot': {'_boot': True, 'matched': 199333776, 'stop': ('DIFF', 199333776, 'e03ffaae', 'multiply_bignum_word'), 'end_diff': 1},
    'pimf_bignum_ref_off@boot': {'_boot': True, 'matched': 199333776, 'stop': ('pimf', 199333776, 'e03ffaae', 'multiply_bignum_word'), 'end_diff': 0},
    'pimf_bind_code_mark@boot': {'_boot': True, 'matched': 199216739, 'stop': ('DIFF', 199216739, 'e04f8e37', 'get_value'), 'end_diff': 1},
    'pimf_bo_chain2_off@boot': {'_boot': True, 'matched': 200104815, 'stop': ('pimf', 200104815, 'e0529a8a', 'change_element_size'), 'end_diff': 0},
    'pimf_bo_refo_code_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_bo_refo_mrb_on_off@boot': {'_boot': True, 'matched': 199311618, 'stop': ('DIFF', 199311618, 'e05298ef', 'change_element_size'), 'end_diff': 1},
    'pimf_bve_refo2_strg_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_bve_refo_code_off@boot': {'_boot': True, 'matched': 199891519, 'stop': ('pimf', 199891519, 'e044274e', 'b_vector_element'), 'end_diff': 0},
    'pimf_bve_refo_empty_off@boot': {'_boot': True, 'matched': 199891546, 'stop': ('DIFF', 199891546, 'e044274e', 'b_vector_element'), 'end_diff': 1},
    'pimf_bve_refx_var_off@boot': {'_boot': True, 'matched': 199811327, 'stop': ('pimf', 199811327, 'e00b363a', 'b_vector_element'), 'end_diff': 0},
    'pimf_bve_rows_off@boot': {'_boot': True, 'matched': 199246556, 'stop': ('pimf', 199246556, 'e0074a4f', 'b_vector_element'), 'end_diff': 0},
    'pimf_c2p_off@boot': {'_boot': True, 'matched': 199257567, 'stop': ('pimf', 199257567, 'e007c750', 'code_to_predicate'), 'end_diff': 0},
    'pimf_code_vect_off@boot': {'_boot': True, 'matched': 199793732, 'stop': ('pimf', 199793732, 'e0132418', 'code'), 'end_diff': 0},
    'pimf_collect_v0_off@boot': {'_boot': True, 'matched': 199197978, 'stop': ('pimf', 199197978, 'e014bab7', 'collect_vector'), 'end_diff': 0},
    'pimf_collect_v1_off@boot': {'_boot': True, 'matched': 199188320, 'stop': ('pimf', 199188320, 'e00561a2', 'collect_vector'), 'end_diff': 0},
    'pimf_console_int_off@boot': {'_boot': True, 'matched': 199704269, 'stop': ('pimf', 199704269, 'e042c1dd', 'display_console'), 'end_diff': 0},
    'pimf_console_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_create_shoen_no_weight@boot': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 1},
    'pimf_create_shoen_off@boot': {'_boot': True, 'matched': 27, 'stop': ('pimf', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 0},
    'pimf_create_shoen_r03_off@boot': {'_boot': True, 'matched': 1699, 'stop': ('DIFF', 1699, 'e0003cc1', 'create_shoen'), 'end_diff': 0},
    'pimf_create_shoen_range_lo@boot': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 1},
    'pimf_create_shoen_ring_off@boot': {'_boot': True, 'matched': 199212569, 'stop': ('pimf', 199212569, 'e00250b0', 'create_shoen'), 'end_diff': 178},
    'pimf_create_shoen_susp_off@boot': {'_boot': True, 'matched': 199257661, 'stop': ('pimf', 199257661, 'e00250b0', 'create_shoen'), 'end_diff': 0},
    'pimf_create_shoen_two_off@boot': {'_boot': True, 'matched': 199908199, 'stop': ('pimf', 199908199, '0000027c', 'create_shoen'), 'end_diff': 1},
    'pimf_create_shoen_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_crr_tag_goal@boot': {'_boot': True, 'matched': 12, 'stop': ('DIFF', 12, 'e0001e8e', 'enqueue_goal_external'), 'end_diff': 0},
    'pimf_cval_chain2_var_off@boot': {'_boot': True, 'matched': 199875242, 'stop': ('pimf', 199875242, 'e0438a34', 'collect_value'), 'end_diff': 0},
    'pimf_cval_code_off@boot': {'_boot': True, 'matched': 199249048, 'stop': ('pimf', 199249048, 'e0035fc7', 'collect_value'), 'end_diff': 0},
    'pimf_cval_refo_v0_off@boot': {'_boot': True, 'matched': 199433095, 'stop': ('pimf', 199433095, 'e03ec8e4', 'collect_value'), 'end_diff': 0},
    'pimf_cval_refo_v1_off@boot': {'_boot': True, 'matched': 199381426, 'stop': ('pimf', 199381426, 'e013e932', 'collect_value'), 'end_diff': 0},
    'pimf_cval_refo_v2_off@boot': {'_boot': True, 'matched': 199273018, 'stop': ('pimf', 199273018, 'e013e9e8', 'collect_value'), 'end_diff': 0},
    'pimf_cval_refo_v3_off@boot': {'_boot': True, 'matched': 199201550, 'stop': ('pimf', 199201550, 'e013dfc3', 'collect_value'), 'end_diff': 0},
    'pimf_cval_refo_v4_off@boot': {'_boot': True, 'matched': 191661565, 'stop': ('pimf', 191661565, 'e04655bb', 'collect_value'), 'end_diff': 0},
    'pimf_cval_refo_v6_off@boot': {'_boot': True, 'matched': 199246167, 'stop': ('pimf', 199246167, 'e0078ed9', 'collect_value'), 'end_diff': 0},
    'pimf_cval_strg1_off@boot': {'_boot': True, 'matched': 199397597, 'stop': ('pimf', 199397597, 'e00f231e', 'collect_value'), 'end_diff': 0},
    'pimf_cval_v1_stamp_off@boot': {'_boot': True, 'matched': 199204741, 'stop': ('DIFF', 199204741, 'e013e0ca', 'collect_value'), 'end_diff': 1},
    'pimf_cval_v5_off@boot': {'_boot': True, 'matched': 199204824, 'stop': ('pimf', 199204824, 'e0484fcb', 'collect_value'), 'end_diff': 0},
    'pimf_di_tail_off@boot': {'_boot': True, 'matched': 199194831, 'stop': ('pimf', 199194831, '00000201', 'proceed'), 'end_diff': 21},
    'pimf_eex_crr_goal@boot': {'_boot': True, 'matched': 132130558, 'stop': ('DIFF', 132130558, 'e0000103', 'execute_external'), 'end_diff': 0},
    'pimf_eex_runout_off@boot': {'_boot': True, 'matched': 62354957, 'stop': ('DIFF', 62354957, 'e0001950', 'execute_external'), 'end_diff': 7},
    'pimf_eex_slit_cached_off@boot': {'_boot': True, 'matched': 190375085, 'stop': ('pimf', 190375085, 'e00027e9', 'execute_external'), 'end_diff': 0},
    'pimf_eex_slit_cached_w10_off@boot': {'_boot': True, 'matched': 195378673, 'stop': ('DIFF', 195378673, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_egp_slit_off@boot': {'_boot': True, 'matched': 13395246, 'stop': ('pimf', 13395246, 'e00027ce', 'enqueue_goal_with_priority'), 'end_diff': 0},
    'pimf_egp_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_egx_slit_off@boot': {'_boot': True, 'matched': 199208036, 'stop': ('pimf', 199208036, 'e002751d', 'enqueue_goal_external'), 'end_diff': 0},
    'pimf_egx_w10_off@boot': {'_boot': True, 'matched': 200096908, 'stop': ('DIFF', 200096908, 'e038a334', 'raise'), 'end_diff': 1},
    'pimf_entry_below_event@boot': {'_boot': True, 'matched': 61361, 'stop': ('DIFF', 61361, 'e00027ce', 'enqueue_goal_with_priority'), 'end_diff': 6},
    'pimf_exec_runout_neg4_off@boot': {'_boot': True, 'matched': 30492241, 'stop': ('pimf', 30492241, 'e0003106', 'execute'), 'end_diff': 0},
    'pimf_exec_slit_long14_off@boot': {'_boot': True, 'matched': 199248069, 'stop': ('pimf', 199248069, 'e0529060', 'execute'), 'end_diff': 1},
    'pimf_exec_slit_long_off@boot': {'_boot': True, 'matched': 192462721, 'stop': ('DIFF', 192462721, 'e013e8e9', 'execute'), 'end_diff': 3},
    'pimf_export_borrow_off@boot': {'_boot': True, 'matched': 170789381, 'stop': ('DIFF', 170789381, 'e0002956', 'otherwise'), 'end_diff': 1},
    'pimf_exported_var_off@boot': {'_boot': True, 'matched': 191665092, 'stop': ('pimf', 191665092, 'e002554e', 'get_value'), 'end_diff': 0},
    'pimf_fp_park_off@boot': {'_boot': True, 'matched': 33, 'stop': ('pimf', 33, '00000201', 'proceed'), 'end_diff': 2},
    'pimf_fp_runs_whole@boot': {'_boot': True, 'matched': 191664385, 'stop': ('pimf', 191664385, '00000201', 'proceed'), 'end_diff': 159},
    'pimf_gbv_chain2_head_stamp@boot': {'_boot': True, 'matched': 13395293, 'stop': ('DIFF', 13395293, 'e0001cf9', 'get_bound_value'), 'end_diff': 1},
    'pimf_gbv_hook_chain3_off@boot': {'_boot': True, 'matched': 199350381, 'stop': ('pimf', 199350381, 'e0083939', 'get_bound_value'), 'end_diff': 0},
    'pimf_gbv_list_dcode_off@boot': {'_boot': True, 'matched': 199378264, 'stop': ('pimf', 199378264, 'e011df8f', 'get_bound_value'), 'end_diff': 0},
    'pimf_gbv_list_dcode_ref_off@boot': {'_boot': True, 'matched': 199811065, 'stop': ('pimf', 199811065, 'e009cbeb', 'get_bound_value'), 'end_diff': 0},
    'pimf_gbv_long_dcode_off@boot': {'_boot': True, 'matched': 199257633, 'stop': ('pimf', 199257633, 'e007c786', 'get_bound_value'), 'end_diff': 0},
    'pimf_gbv_vect_mrb_off@boot': {'_boot': True, 'matched': 199208834, 'stop': ('pimf', 199208834, 'e008d712', 'get_bound_value'), 'end_diff': 0},
    'pimf_gc_hook_off@boot': {'_boot': True, 'matched': 199255156, 'stop': ('pimf', 199255156, 'e03b8dfe', 'get_constant'), 'end_diff': 0},
    'pimf_get_nil_chain2_off@boot': {'_boot': True, 'matched': 191096499, 'stop': ('pimf', 191096499, 'e0003554', 'get_nil'), 'end_diff': 0},
    'pimf_get_nil_hook2_off@boot': {'_boot': True, 'matched': 190956853, 'stop': ('pimf', 190956853, 'e0003554', 'get_nil'), 'end_diff': 0},
    'pimf_get_nil_merger_refx_off@boot': {'_boot': True, 'matched': 199309684, 'stop': ('pimf', 199309684, 'e04787c8', 'get_nil'), 'end_diff': 0},
    'pimf_get_nil_nil_off@boot': {'_boot': True, 'matched': 199309690, 'stop': ('pimf', 199309690, 'e046ba2a', 'get_nil'), 'end_diff': 0},
    'pimf_gi_chain2_free_off@boot': {'_boot': True, 'matched': 191063880, 'stop': ('DIFF', 191063880, 'e0001cdc', 'get_integer'), 'end_diff': 1},
    'pimf_gi_hook_off@boot': {'_boot': True, 'matched': 2871, 'stop': ('pimf', 2871, 'e0001376', 'get_integer'), 'end_diff': 0},
    'pimf_goal_ext4_off@boot': {'_boot': True, 'matched': 199212067, 'stop': ('pimf', 199212067, 'e008a4ed', 'suspend'), 'end_diff': 23},
    'pimf_goal_ext5_off@boot': {'_boot': True, 'matched': 199249024, 'stop': ('pimf', 199249024, 'e013e938', 'otherwise'), 'end_diff': 7},
    'pimf_goal_ext6_off@boot': {'_boot': True, 'matched': 199371550, 'stop': ('pimf', 199371550, 'e0533213', 'suspend'), 'end_diff': 7},
    'pimf_goal_ext_long_off@boot': {'_boot': True, 'matched': 200104010, 'stop': ('pimf', 200104010, 'e00870a4', 'proceed'), 'end_diff': 7},
    'pimf_guard_code_off@boot': {'_boot': True, 'matched': 191653989, 'stop': ('pimf', 191653989, 'e000285a', 'code'), 'end_diff': 0},
    'pimf_guard_code_pos@boot': {'_boot': True, 'matched': 191653989, 'stop': ('DIFF', 191653989, 'e000285a', 'code'), 'end_diff': 0},
    'pimf_guard_module_off@boot': {'_boot': True, 'matched': 199793730, 'stop': ('pimf', 199793730, 'e0132408', 'module'), 'end_diff': 0},
    'pimf_guard_module_whole@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_gv_hook_chain2_order_off@boot': {'_boot': True, 'matched': 191658533, 'stop': ('DIFF', 191658533, 'e0001db7', 'get_value'), 'end_diff': 2},
    'pimf_gv_hook_chain3_x_off@boot': {'_boot': True, 'matched': 199828852, 'stop': ('pimf', 199828852, 'e013e3d3', 'get_value'), 'end_diff': 1},
    'pimf_gv_hook_var_ychain_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_gv_hookx_var_ref_off@boot': {'_boot': True, 'matched': 199860198, 'stop': ('DIFF', 199860198, 'e0004aac', 'get_value'), 'end_diff': 1},
    'pimf_gv_list_dcode_off@boot': {'_boot': True, 'matched': 199895481, 'stop': ('pimf', 199895481, '00000239', 'get_value'), 'end_diff': 0},
    'pimf_gv_merger_chain2_var_off@boot': {'_boot': True, 'matched': 199213722, 'stop': ('pimf', 199213722, 'e002763a', 'get_value'), 'end_diff': 1},
    'pimf_gv_merger_nil_chain2_off@boot': {'_boot': True, 'matched': 199194868, 'stop': ('DIFF', 199194868, 'e0483d09', 'get_value'), 'end_diff': 3},
    'pimf_gv_merger_nil_direct2_off@boot': {'_boot': True, 'matched': 199380307, 'stop': ('DIFF', 199380307, 'e011dfac', 'get_value'), 'end_diff': 2},
    'pimf_gv_merger_value_first_off@boot': {'_boot': True, 'matched': 200215229, 'stop': ('DIFF', 200215229, 'e00af597', 'get_value'), 'end_diff': 5},
    'pimf_gv_merger_value_free_off@boot': {'_boot': True, 'matched': 191661573, 'stop': ('DIFF', 191661573, '00000210', 'get_value'), 'end_diff': 4},
    'pimf_gv_merger_var_off@boot': {'_boot': True, 'matched': 199198083, 'stop': ('pimf', 199198083, '0000022b', 'get_value'), 'end_diff': 0},
    'pimf_gv_merger_x_stamp@boot': {'_boot': True, 'matched': 199213722, 'stop': ('DIFF', 199213722, 'e002763a', 'get_value'), 'end_diff': 0},
    'pimf_gv_merger_yvalue_free_off@boot': {'_boot': True, 'matched': 199345763, 'stop': ('DIFF', 199345763, '00000253', 'get_value'), 'end_diff': 3},
    'pimf_gv_mhook_chain2_order_off@boot': {'_boot': True, 'matched': 200001433, 'stop': ('DIFF', 200001433, 'e009a3b4', 'get_value'), 'end_diff': 2},
    'pimf_gv_mhook_var_off@boot': {'_boot': True, 'matched': 199259530, 'stop': ('pimf', 199259530, 'e003e9d5', 'get_value'), 'end_diff': 0},
    'pimf_gv_mhook_xchain2_var_off@boot': {'_boot': True, 'matched': 200001524, 'stop': ('pimf', 200001524, 'e009a9c3', 'get_value'), 'end_diff': 0},
    'pimf_gv_refx_atomicx_off@boot': {'_boot': True, 'matched': 199313673, 'stop': ('DIFF', 199313673, 'e0529a87', 'get_value'), 'end_diff': 1},
    'pimf_gv_var_hook3_off@boot': {'_boot': True, 'matched': 199470756, 'stop': ('pimf', 199470756, 'e008464d', 'get_value'), 'end_diff': 0},
    'pimf_gv_var_mhook2_off@boot': {'_boot': True, 'matched': 199372224, 'stop': ('pimf', 199372224, 'e008464d', 'get_value'), 'end_diff': 0},
    'pimf_gv_vv_xrefx_off@boot': {'_boot': True, 'matched': 1431011, 'stop': ('pimf', 1431011, 'e0002f9d', 'get_value'), 'end_diff': 0},
    'pimf_gv_xrefx_hook_var_off@boot': {'_boot': True, 'matched': 199259530, 'stop': ('pimf', 199259530, 'e003e9d5', 'get_value'), 'end_diff': 0},
    'pimf_gv_xx2_hook_var_off@boot': {'_boot': True, 'matched': 199805281, 'stop': ('pimf', 199805281, 'e003e9d5', 'get_value'), 'end_diff': 0},
    'pimf_gv_xx_var_hook_off@boot': {'_boot': True, 'matched': 199210798, 'stop': ('pimf', 199210798, 'e008d7e8', 'get_value'), 'end_diff': 0},
    'pimf_hash_atomic_off@boot': {'_boot': True, 'matched': 199206562, 'stop': ('pimf', 199206562, 'e04eedc6', 'hash'), 'end_diff': 0},
    'pimf_hoc_ref_off@boot': {'_boot': True, 'matched': 199892778, 'stop': ('pimf', 199892778, 'e0169790', 'hash_on_constant'), 'end_diff': 0},
    'pimf_import_weight_carry_off@boot': {'_boot': True, 'matched': 170789381, 'stop': ('DIFF', 170789381, 'e0002956', 'otherwise'), 'end_diff': 19},
    'pimf_iy_intx_off@boot': {'_boot': True, 'matched': 199397615, 'stop': ('pimf', 199397615, '000002c0', 'b_add'), 'end_diff': 0},
    'pimf_many_refx_off@boot': {'_boot': True, 'matched': 199253872, 'stop': ('pimf', 199253872, 'e03b8bf8', 'predicate_to_code'), 'end_diff': 0},
    'pimf_me_empty_off@boot': {'_boot': True, 'matched': 199257774, 'stop': ('DIFF', 199257774, '00000228', 'mark_element'), 'end_diff': 1},
    'pimf_merge_refill_r03@boot': {'_boot': True, 'matched': 2777, 'stop': ('DIFF', 2777, 'e0003233', 'merge'), 'end_diff': 0},
    'pimf_merge_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_merger_chain3_off@boot': {'_boot': True, 'matched': 199434450, 'stop': ('pimf', 199434450, 'e0086f57', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_close_chain3_off@boot': {'_boot': True, 'matched': 199433305, 'stop': ('pimf', 199433305, 'e041a015', 'get_nil'), 'end_diff': 5},
    'pimf_merger_close_merger_off@boot': {'_boot': True, 'matched': 199304841, 'stop': ('pimf', 199304841, 'e0027557', 'get_nil'), 'end_diff': 5},
    'pimf_merger_close_off@boot': {'_boot': True, 'matched': 199211598, 'stop': ('pimf', 199211598, 'e0078bad', 'get_nil'), 'end_diff': 0},
    'pimf_merger_close_r16_off@boot': {'_boot': True, 'matched': 13395065, 'stop': ('DIFF', 13395065, 'e0002b5c', 'get_nil'), 'end_diff': 0},
    'pimf_merger_goal_fp_off@boot': {'_boot': True, 'matched': 199223608, 'stop': ('DIFF', 199223608, 'e002763a', 'get_value'), 'end_diff': 3},
    'pimf_merger_other_fp_off@boot': {'_boot': True, 'matched': 191665100, 'stop': ('pimf', 191665100, 'e045dac8', 'get_value'), 'end_diff': 1},
    'pimf_merger_out_chain_off@boot': {'_boot': True, 'matched': 199376489, 'stop': ('DIFF', 199376489, 'e012d98a', 'get_bound_value'), 'end_diff': 2},
    'pimf_merger_out_hookx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_merger_out_merger1_off@boot': {'_boot': True, 'matched': 199261468, 'stop': ('pimf', 199261468, 'e008d7f9', 'get_bound_value'), 'end_diff': 3},
    'pimf_merger_out_merger_off@boot': {'_boot': True, 'matched': 191661583, 'stop': ('pimf', 191661583, '00000210', 'get_value'), 'end_diff': 3},
    'pimf_merger_push_nonempty_off@boot': {'_boot': True, 'matched': 199207977, 'stop': ('pimf', 199207977, 'e00274e2', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_tail_list_off@boot': {'_boot': True, 'matched': 191064190, 'stop': ('pimf', 191064190, 'e000284a', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_tail_nil_off@boot': {'_boot': True, 'matched': 190375103, 'stop': ('pimf', 190375103, 'e00025d9', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_tail_ref_nil_off@boot': {'_boot': True, 'matched': 199194980, 'stop': ('pimf', 199194980, '00000210', 'get_value'), 'end_diff': 0},
    'pimf_merger_tail_refvect_off@boot': {'_boot': True, 'matched': 199263960, 'stop': ('pimf', 199263960, 'e007ff43', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_tail_vect_off@boot': {'_boot': True, 'matched': 199209609, 'stop': ('pimf', 199209609, 'e0086f80', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_vect3_off@boot': {'_boot': True, 'matched': 191660249, 'stop': ('pimf', 191660249, 'e04653e6', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_vect_elem_value_off@boot': {'_boot': True, 'matched': 200105883, 'stop': ('pimf', 200105883, 'e009cd0b', 'get_bound_value'), 'end_diff': 1},
    'pimf_merger_vect_first_direct_off@boot': {'_boot': True, 'matched': 199247033, 'stop': ('pimf', 199247033, 'e04f8b6d', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_vect_first_list_off@boot': {'_boot': True, 'matched': 191663066, 'stop': ('pimf', 191663066, '00000210', 'get_value'), 'end_diff': 1},
    'pimf_merger_vect_first_nil_off@boot': {'_boot': True, 'matched': 199256770, 'stop': ('pimf', 199256770, 'e03ba1e9', 'get_bound_value'), 'end_diff': 1},
    'pimf_merger_vect_first_vect_off@boot': {'_boot': True, 'matched': 199421796, 'stop': ('pimf', 199421796, '00000210', 'get_value'), 'end_diff': 1},
    'pimf_merger_vect_n_off@boot': {'_boot': True, 'matched': 199214000, 'stop': ('pimf', 199214000, 'e04f89f1', 'get_bound_value'), 'end_diff': 0},
    'pimf_merger_vect_off@boot': {'_boot': True, 'matched': 199421796, 'stop': ('pimf', 199421796, '00000210', 'get_value'), 'end_diff': 6},
    'pimf_merger_x_tail_off@boot': {'_boot': True, 'matched': 199860018, 'stop': ('pimf', 199860018, 'e042c3e1', 'get_bound_value'), 'end_diff': 13},
    'pimf_mhook_mid_hook_off@boot': {'_boot': True, 'matched': 199270884, 'stop': ('pimf', 199270884, 'e007c260', 'get_bound_value'), 'end_diff': 1},
    'pimf_mhook_mid_older_off@boot': {'_boot': True, 'matched': 199219323, 'stop': ('pimf', 199219323, 'e007c17f', 'get_nil'), 'end_diff': 1},
    'pimf_mhook_mid_record_hook_off@boot': {'_boot': True, 'matched': 199332198, 'stop': ('pimf', 199332198, 'e0074015', 'get_nil'), 'end_diff': 1},
    'pimf_mhook_mid_record_off@boot': {'_boot': True, 'matched': 199249717, 'stop': ('pimf', 199249717, 'e00735b0', 'get_bound_value'), 'end_diff': 4},
    'pimf_mhook_other_entry_off@boot': {'_boot': True, 'matched': 199247785, 'stop': ('pimf', 199247785, 'e045d74a', 'get_bound_value'), 'end_diff': 0},
    'pimf_mhook_static_walk@boot': {'_boot': True, 'matched': 199211465, 'stop': ('pimf', 199211465, 'e008394c', 'get_bound_value'), 'end_diff': 12},
    'pimf_module_vect_off@boot': {'_boot': True, 'matched': 199793730, 'stop': ('pimf', 199793730, 'e0132408', 'module'), 'end_diff': 0},
    'pimf_mv_chain2_off@boot': {'_boot': True, 'matched': 199721502, 'stop': ('pimf', 199721502, 'e0413b3d', 'write_marked_value'), 'end_diff': 0},
    'pimf_mv_refo_intx_free@boot': {'_boot': True, 'matched': 199197864, 'stop': ('DIFF', 199197864, 'e04658d4', 'write_marked_value'), 'end_diff': 1},
    'pimf_mv_refx_mhook_off@boot': {'_boot': True, 'matched': 199259638, 'stop': ('pimf', 199259638, 'e003a2a1', 'write_marked_value'), 'end_diff': 0},
    'pimf_new_atom_w10_off@boot': {'_boot': True, 'matched': 32504561, 'stop': ('DIFF', 32504561, 'e0002c08', 'proceed'), 'end_diff': 1},
    'pimf_ns_r19_refill_off@boot': {'_boot': True, 'matched': 199752143, 'stop': ('pimf', 199752143, 'e05334fc', 'change_element_size'), 'end_diff': 0},
    'pimf_ns_r1b_refill_off@boot': {'_boot': True, 'matched': 200099154, 'stop': ('pimf', 200099154, 'e0004a67', 'new_string'), 'end_diff': 0},
    'pimf_nv_class10_off@boot': {'_boot': True, 'matched': 199792749, 'stop': ('pimf', 199792749, 'e0137c3e', 'new_vector'), 'end_diff': 0},
    'pimf_nv_top_header_first@boot': {'_boot': True, 'matched': 70042677, 'stop': ('DIFF', 70042677, 'e0003013', 'new_vector'), 'end_diff': 51},
    'pimf_p2c_suspend_off@boot': {'_boot': True, 'matched': 191064192, 'stop': ('pimf', 191064192, 'e000284c', 'predicate_to_code'), 'end_diff': 0},
    'pimf_pk_budget_high_off@boot': {'_boot': True, 'matched': 199998588, 'stop': ('DIFF', 199998588, '00000201', 'proceed'), 'end_diff': 3},
    'pimf_pk_exception_fp_kept@boot': {'_boot': True, 'matched': 199258047, 'stop': ('DIFF', 199258047, 'e00252d1', 'proceed'), 'end_diff': 2},
    'pimf_pk_exception_off@boot': {'_boot': True, 'matched': 191664946, 'stop': ('pimf', 191664946, 'e00252d1', 'proceed'), 'end_diff': 4},
    'pimf_pk_high_off@boot': {'_boot': True, 'matched': 199845522, 'stop': ('pimf', 199845522, '00000201', 'proceed'), 'end_diff': 0},
    'pimf_pk_return_wtc_off@boot': {'_boot': True, 'matched': 170789381, 'stop': ('pimf', 170789381, 'e0002956', 'otherwise'), 'end_diff': 43},
    'pimf_pmv_chain2_hook_off@boot': {'_boot': True, 'matched': 199894353, 'stop': ('pimf', 199894353, 'e005b049', 'put_marked_value'), 'end_diff': 0},
    'pimf_pmv_chain2_merger_off@boot': {'_boot': True, 'matched': 199309683, 'stop': ('pimf', 199309683, 'e04787c7', 'put_marked_value'), 'end_diff': 0},
    'pimf_pmv_mod_off@boot': {'_boot': True, 'matched': 199423672, 'stop': ('pimf', 199423672, 'e03955b0', 'put_marked_value'), 'end_diff': 0},
    'pimf_pmv_refo_code_off@boot': {'_boot': True, 'matched': 199746369, 'stop': ('pimf', 199746369, 'e003e9c1', 'put_marked_value'), 'end_diff': 0},
    'pimf_pmv_refx_mhook_off@boot': {'_boot': True, 'matched': 199212127, 'stop': ('pimf', 199212127, 'e002750b', 'write_marked_value'), 'end_diff': 0},
    'pimf_pmv_refx_ptr_off@boot': {'_boot': True, 'matched': 199417345, 'stop': ('pimf', 199417345, 'e0120f58', 'put_marked_value'), 'end_diff': 0},
    'pimf_prs_copy_r03_off@boot': {'_boot': True, 'matched': 191665365, 'stop': ('DIFF', 191665365, 'e005001d', 'put_reused_structure'), 'end_diff': 0},
    'pimf_psc_refo_off@boot': {'_boot': True, 'matched': 191659745, 'stop': ('pimf', 191659745, 'e045d281', 'put_structured_constant'), 'end_diff': 0},
    'pimf_push_prio_lower_off@boot': {'_boot': True, 'matched': 191664282, 'stop': ('pimf', 191664282, 'e00250b0', 'create_shoen'), 'end_diff': 0},
    'pimf_put_int_no_sign@boot': {'_boot': True, 'matched': 25, 'stop': ('pimf', 25, 'e0003cbf', 'put_integer'), 'end_diff': 0},
    'pimf_put_vector_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_pv1_refill_off@boot': {'_boot': True, 'matched': 199433025, 'stop': ('pimf', 199433025, 'e03ec881', 'put_vector_N[01]'), 'end_diff': 0},
    'pimf_pv_r1b_refill_off@boot': {'_boot': True, 'matched': 146693912, 'stop': ('pimf', 146693912, 'e0000118', 'put_vector'), 'end_diff': 1},
    'pimf_raise_data_ref_off@boot': {'_boot': True, 'matched': 199213421, 'stop': ('pimf', 199213421, 'e00252d0', 'raise'), 'end_diff': 0},
    'pimf_raise_data_value_off@boot': {'_boot': True, 'matched': 200072082, 'stop': ('pimf', 200072082, 'e00252d0', 'raise'), 'end_diff': 0},
    'pimf_raise_off@boot': {'_boot': True, 'matched': 191664945, 'stop': ('pimf', 191664945, 'e00252d0', 'raise'), 'end_diff': 0},
    'pimf_raise_r06_off@boot': {'_boot': True, 'matched': 199213421, 'stop': ('DIFF', 199213421, 'e00252d0', 'raise'), 'end_diff': 0},
    'pimf_raise_w10_info@boot': {'_boot': True, 'matched': 199341550, 'stop': ('DIFF', 199341550, 'e038a334', 'raise'), 'end_diff': 1},
    'pimf_read_eagerly_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_read_refx_refo_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_read_refx_vect_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_runout_budget_high_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_rv_chain2_mghok_off@boot': {'_boot': True, 'matched': 191063946, 'stop': ('pimf', 191063946, 'e00027fe', 'read_variable'), 'end_diff': 0},
    'pimf_rv_chain2_refx_hook_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_rv_chain2_unbound_off@boot': {'_boot': True, 'matched': 2276473, 'stop': ('pimf', 2276473, 'e000313c', 'read_variable'), 'end_diff': 0},
    'pimf_rv_shared_01_off@boot': {'_boot': True, 'matched': 199198967, 'stop': ('pimf', 199198967, 'e04654b6', 'read_variable'), 'end_diff': 0},
    'pimf_rv_shared_1c_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_rvwd_mod_off@boot': {'_boot': True, 'matched': 199061561, 'stop': ('pimf', 199061561, 'e00560e3', 'read_variable_without_deref'), 'end_diff': 0},
    'pimf_scsi_absent_off@boot': {'_boot': True, 'matched': 191662962, 'stop': ('pimf', 191662962, 'e048423a', 'scsi_command'), 'end_diff': 0},
    'pimf_scsi_absent_result@boot': {'_boot': True, 'matched': 191662962, 'stop': ('DIFF', 191662962, 'e048423a', 'scsi_command'), 'end_diff': 1},
    'pimf_scsi_cmd_vectx_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_scsi_copy_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_scsi_copy_out_too@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_scsi_disconnect_off@boot': {'_boot': True, 'matched': 199204755, 'stop': ('pimf', 199204755, '00000201', 'proceed'), 'end_diff': 8},
    'pimf_scsi_fep_tail_const@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_scsi_identify_off@boot': {'_boot': True, 'matched': 199204868, 'stop': ('pimf', 199204868, '00000201', 'proceed'), 'end_diff': 25},
    'pimf_scsi_queue_r0e@boot': {'_boot': True, 'matched': 199204605, 'stop': ('DIFF', 199204605, 'e048423a', 'scsi_command'), 'end_diff': 0},
    'pimf_scsi_where_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_set_timer_off@boot': {'_boot': True, 'matched': 199202529, 'stop': ('pimf', 199202529, 'e0467a69', 'modname_to_module'), 'end_diff': 0},
    'pimf_shoen_ref@boot': {'_boot': True, 'matched': 27, 'stop': ('DIFF', 27, 'e0003cc1', 'create_shoen'), 'end_diff': 3},
    'pimf_slit_unlink_off@boot': {'_boot': True, 'matched': 199448640, 'stop': ('DIFF', 199448640, 'e007c180', 'proceed'), 'end_diff': 4},
    'pimf_smv_chain2_off@boot': {'_boot': True, 'matched': 200156302, 'stop': ('pimf', 200156302, 'e00af3fe', 'set_marked_value'), 'end_diff': 0},
    'pimf_smv_refo_refx_mhook_off@boot': {'_boot': True, 'matched': 199267736, 'stop': ('pimf', 199267736, 'e00790c4', 'set_marked_value'), 'end_diff': 0},
    'pimf_smv_unbound_o_off@boot': {'_boot': True, 'matched': 1957, 'stop': ('pimf', 1957, 'e00046aa', 'set_marked_value'), 'end_diff': 0},
    'pimf_so_elem_chain2_off@boot': {'_boot': True, 'matched': 199892948, 'stop': ('pimf', 199892948, '00000240', 'string_operation'), 'end_diff': 1},
    'pimf_so_elem_strgx_off@boot': {'_boot': True, 'matched': 199892938, 'stop': ('pimf', 199892938, '00000240', 'string_operation'), 'end_diff': 1},
    'pimf_so_susp_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_soc_chain2_off@boot': {'_boot': True, 'matched': 199506750, 'stop': ('pimf', 199506750, 'e0121570', 'switch_on_constant'), 'end_diff': 0},
    'pimf_soc_refx_mrb_off@boot': {'_boot': True, 'matched': 199205761, 'stop': ('pimf', 199205761, 'e046ba23', 'switch_on_constant'), 'end_diff': 0},
    'pimf_soc_vecto_off@boot': {'_boot': True, 'matched': 199378215, 'stop': ('pimf', 199378215, 'e0120c34', 'switch_on_constant'), 'end_diff': 0},
    'pimf_sona_refo_intx_off@boot': {'_boot': True, 'matched': 2049, 'stop': ('DIFF', 2049, 'e00046e1', 'switch_on_non_atom'), 'end_diff': 0},
    'pimf_sona_refx_vecto_off@boot': {'_boot': True, 'matched': 199421292, 'stop': ('pimf', 199421292, 'e01379ec', 'switch_on_non_atom'), 'end_diff': 0},
    'pimf_soni_chain2_off@boot': {'_boot': True, 'matched': 199194896, 'stop': ('pimf', 199194896, 'e0483c43', 'switch_on_non_integer'), 'end_diff': 0},
    'pimf_soni_refo_intx_off@boot': {'_boot': True, 'matched': 199894358, 'stop': ('pimf', 199894358, 'e0439b4a', 'switch_on_non_integer'), 'end_diff': 0},
    'pimf_soni_refx_ptr_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_sonl_chain2_list_off@boot': {'_boot': True, 'matched': 199259822, 'stop': ('pimf', 199259822, 'e007ff85', 'switch_on_non_list'), 'end_diff': 0},
    'pimf_sonl_chain_n_list_off@boot': {'_boot': True, 'matched': 200074256, 'stop': ('pimf', 200074256, 'e008fda2', 'switch_on_non_list'), 'end_diff': 0},
    'pimf_sonl_chain_unbound_off@boot': {'_boot': True, 'matched': 199848518, 'stop': ('DIFF', 199848518, 'e042c703', 'switch_on_non_list'), 'end_diff': 1},
    'pimf_sonl_intx_off@boot': {'_boot': True, 'matched': 199247255, 'stop': ('DIFF', 199247255, 'e04eedc1', 'switch_on_non_list'), 'end_diff': 0},
    'pimf_sonl_refo_atomx_off@boot': {'_boot': True, 'matched': 199245716, 'stop': ('DIFF', 199245716, 'e005afc7', 'switch_on_non_list'), 'end_diff': 0},
    'pimf_sonl_refo_refx_unbound_off@boot': {'_boot': True, 'matched': 199265941, 'stop': ('DIFF', 199265941, 'e00749ce', 'switch_on_non_list'), 'end_diff': 0},
    'pimf_sonl_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_sonv_reroot_off@boot': {'_boot': True, 'matched': 199426290, 'stop': ('pimf', 199426290, 'e007fc13', 'switch_on_non_vector'), 'end_diff': 0},
    'pimf_sonv_w10_after@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_sr_second_child_off@boot': {'_boot': True, 'matched': 199213102, 'stop': ('pimf', 199213102, '00000201', 'proceed'), 'end_diff': 24},
    'pimf_start_shoen_chain2_off@boot': {'_boot': True, 'matched': 199427742, 'stop': ('pimf', 199427742, 'e0025165', 'start_shoen'), 'end_diff': 0},
    'pimf_start_shoen_off@boot': {'_boot': True, 'matched': 44, 'stop': ('pimf', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 0},
    'pimf_start_shoen_ref_off@boot': {'_boot': True, 'matched': 199427742, 'stop': ('pimf', 199427742, 'e0025165', 'start_shoen'), 'end_diff': 0},
    'pimf_start_shoen_unbound_off@boot': {'_boot': True, 'matched': 199257989, 'stop': ('pimf', 199257989, 'e0025165', 'start_shoen'), 'end_diff': 0},
    'pimf_start_shoen_w10_nil@boot': {'_boot': True, 'matched': 44, 'stop': ('DIFF', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 1},
    'pimf_start_shoen_w10_off@boot': {'_boot': True, 'matched': 44, 'stop': ('pimf', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 0},
    'pimf_start_shoen_weight_off@boot': {'_boot': True, 'matched': 44, 'stop': ('DIFF', 44, 'e0003d8b', 'start_shoen'), 'end_diff': 1},
    'pimf_start_shoen_y_off@boot': {'_boot': True, 'matched': 191664299, 'stop': ('DIFF', 191664299, 'e0025165', 'start_shoen'), 'end_diff': 0},
    'pimf_string_fail_list_off@boot': {'_boot': True, 'matched': 199217659, 'stop': ('pimf', 199217659, 'e005b09f', 'string'), 'end_diff': 0},
    'pimf_string_fail_listx_off@boot': {'_boot': True, 'matched': 199209770, 'stop': ('pimf', 199209770, 'e005b09f', 'string'), 'end_diff': 0},
    'pimf_string_fail_vect_off@boot': {'_boot': True, 'matched': 199259275, 'stop': ('pimf', 199259275, 'e005b09f', 'string'), 'end_diff': 0},
    'pimf_supply_full_off@boot': {'_boot': True, 'matched': 2053, 'stop': ('pimf', 2053, 'e00046eb', 'supply_atom_number'), 'end_diff': 0},
    'pimf_supply_no_pe_off@boot': {'_boot': True, 'matched': 199213102, 'stop': ('DIFF', 199213102, '00000201', 'proceed'), 'end_diff': 1},
    'pimf_supply_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_susp_ext_long_off@boot': {'_boot': True, 'matched': 200104088, 'stop': ('pimf', 200104088, 'e00af462', 'otherwise'), 'end_diff': 0},
    'pimf_susp_multi_w10_off@boot': {'_boot': True, 'matched': 199208989, 'stop': ('DIFF', 199208989, 'e002518a', 'add_shoen_resource'), 'end_diff': 1},
    'pimf_suspend_empty_arm_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_sve_copy2_off@boot': {'_boot': True, 'matched': 199260015, 'stop': ('pimf', 199260015, 'e008d80f', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_copy_off@boot': {'_boot': True, 'matched': 199206528, 'stop': ('pimf', 199206528, 'e04eee6f', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_copy_ref_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_sve_copy_walk_off@boot': {'_boot': True, 'matched': 199312198, 'stop': ('pimf', 199312198, 'e04f8cba', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_diff_body_off@boot': {'_boot': True, 'matched': 199734038, 'stop': ('pimf', 199734038, 'e007fb17', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_diff_off@boot': {'_boot': True, 'matched': 199426225, 'stop': ('pimf', 199426225, 'e007fb22', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_index_ref_off@boot': {'_boot': True, 'matched': 199345739, 'stop': ('pimf', 199345739, 'e038c60a', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_old_chain2_off@boot': {'_boot': True, 'matched': 199206090, 'stop': ('pimf', 199206090, 'e0467ad6', 'set_vector_element'), 'end_diff': 1},
    'pimf_sve_old_chain_n_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_sve_old_hook_off@boot': {'_boot': True, 'matched': 199202436, 'stop': ('pimf', 199202436, 'e045d5c2', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_old_mhook_off@boot': {'_boot': True, 'matched': 199206090, 'stop': ('pimf', 199206090, 'e0467ad6', 'set_vector_element'), 'end_diff': 1},
    'pimf_sve_old_refo_atomicx_off@boot': {'_boot': True, 'matched': 199799770, 'stop': ('DIFF', 199799770, 'e04eee6f', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_old_refo_mrb_off@boot': {'_boot': True, 'matched': 199209213, 'stop': ('DIFF', 199209213, 'e008d446', 'set_vector_element'), 'end_diff': 1},
    'pimf_sve_old_refx_off@boot': {'_boot': True, 'matched': 191661807, 'stop': ('pimf', 191661807, 'e0484145', 'set_vector_element'), 'end_diff': 1},
    'pimf_sve_old_refx_unbound_off@boot': {'_boot': True, 'matched': 199210797, 'stop': ('pimf', 199210797, 'e008d7e6', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_old_version_ref_off@boot': {'_boot': True, 'matched': 199792853, 'stop': ('pimf', 199792853, 'e0137dbc', 'set_vector_element'), 'end_diff': 0},
    'pimf_sve_version_off@boot': {'_boot': True, 'matched': 199256400, 'stop': ('pimf', 199256400, 'e007faeb', 'set_vector_element'), 'end_diff': 0},
    'pimf_system_timer_off@boot': {'_boot': True, 'matched': 199202527, 'stop': ('pimf', 199202527, 'e0467a67', 'system_timer'), 'end_diff': 0},
    'pimf_system_timer_r0e_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_to_proc_any_pe@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_to_proc_high_prio_off@boot': {'_boot': True, 'matched': 199741754, 'stop': ('pimf', 199741754, 'e0036663', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'pimf_to_proc_refo_off@boot': {'_boot': True, 'matched': 199757631, 'stop': ('pimf', 199757631, 'e003629a', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'pimf_to_proc_susp_hook_off@boot': {'_boot': True, 'matched': 199262823, 'stop': ('pimf', 199262823, 'e003a3c8', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'pimf_to_proc_susp_mid_off@boot': {'_boot': True, 'matched': 199256885, 'stop': ('pimf', 199256885, 'e007fd7a', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'pimf_to_proc_susp_off@boot': {'_boot': True, 'matched': 199201708, 'stop': ('pimf', 199201708, 'e0465b02', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'pimf_to_proc_susp_refill_off@boot': {'_boot': True, 'matched': 199993911, 'stop': ('pimf', 199993911, 'e003a3c8', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'pimf_to_proc_susp_short_off@boot': {'_boot': True, 'matched': 199238691, 'stop': ('pimf', 199238691, 'e038c5ef', 'enqueue_goal_to_processor'), 'end_diff': 0},
    'pimf_to_proc_susp_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_to_proc_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_two_ref_off@boot': {'_boot': True, 'matched': 3, 'stop': ('pimf', 3, 'e0001e84', 'predicate_to_code'), 'end_diff': 0},
    'pimf_two_refx_off@boot': {'_boot': True, 'matched': 191665076, 'stop': ('pimf', 191665076, 'e045dac0', 'predicate_to_code'), 'end_diff': 0},
    'pimf_unbound_off@boot': {'_boot': True, 'matched': 199792450, 'stop': ('pimf', 199792450, 'e0137ba0', 'unbound'), 'end_diff': 0},
    'pimf_unbound_refx_off@boot': {'_boot': True, 'matched': 199793432, 'stop': ('pimf', 199793432, 'e0137dc1', 'unbound'), 'end_diff': 0},
    'pimf_unbound_w10_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_velem_chain2_off@boot': {'_boot': True, 'matched': 199198079, 'stop': ('DIFF', 199198079, '00000227', 'vector_element'), 'end_diff': 2},
    'pimf_velem_chain2_value_off@boot': {'_boot': True, 'matched': 199265800, 'stop': ('DIFF', 199265800, '00000227', 'vector_element'), 'end_diff': 3},
    'pimf_velem_chain2_var_off@boot': {'_boot': True, 'matched': 199271623, 'stop': ('DIFF', 199271623, '00000227', 'vector_element'), 'end_diff': 2},
    'pimf_velem_intx_off@boot': {'_boot': True, 'matched': 199622456, 'stop': ('DIFF', 199622456, 'e0438e18', 'vector_element'), 'end_diff': 1},
    'pimf_velem_mrb_kept_off@boot': {'_boot': True, 'matched': 199265193, 'stop': ('DIFF', 199265193, 'e005b07e', 'vector_element'), 'end_diff': 1},
    'pimf_velem_refx_atom_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_velem_refx_int_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: reached, no difference
    'pimf_velem_walk_off@boot': {'_boot': True, 'matched': 199420543, 'stop': ('DIFF', 199420543, 'e0137b35', 'vector_element'), 'end_diff': 1},
    'pimf_velem_x_unbound_off@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_wait_chain2_strg_off@boot': {'_boot': True, 'matched': 191658801, 'stop': ('pimf', 191658801, 'e045e792', 'wait'), 'end_diff': 0},
    'pimf_wait_intx_off@boot': {'_boot': True, 'matched': 200148597, 'stop': ('DIFF', 200148597, 'e00b6e1b', 'wait'), 'end_diff': 0},
    'pimf_wait_refx_chain2_hook_off@boot': {'_boot': True, 'matched': 199801134, 'stop': ('pimf', 199801134, 'e0078930', 'wait'), 'end_diff': 0},
    'pimf_wait_refx_chain2_off@boot': {'_boot': True, 'matched': 199210145, 'stop': ('DIFF', 199210145, 'e0078930', 'wait'), 'end_diff': 0},
    'pimf_wait_refx_code_off@boot': {'_boot': True, 'matched': 199234391, 'stop': ('pimf', 199234391, 'e00739ed', 'wait'), 'end_diff': 0},
    'pimf_wait_refx_keep_off@boot': {'_boot': True, 'matched': 199245766, 'stop': ('DIFF', 199245766, 'e008a5ed', 'wait_integer'), 'end_diff': 1},
    'pimf_wait_unbound_off@boot': {'_boot': True, 'matched': 19, 'stop': ('pimf', 19, 'e00020e6', 'wait'), 'end_diff': 0},
    'pimf_walk_r03_plain@boot': {'_boot': True, 'matched': 12, 'stop': ('DIFF', 12, 'e0001e8e', 'enqueue_goal_external'), 'end_diff': 0},
    'pimf_watom_chain_note_off@boot': {'_boot': True, 'matched': 199506376, 'stop': ('DIFF', 199506376, 'e012124a', 'wait_atom'), 'end_diff': 0},
    'pimf_watom_direct_mrb_off@boot': {'_boot': True, 'matched': 199417352, 'stop': ('pimf', 199417352, 'e0121007', 'wait_atom'), 'end_diff': 0},
    'pimf_watom_fail_off@boot': {'_boot': True, 'matched': 199189150, 'stop': ('pimf', 199189150, 'e013e238', 'wait_atom'), 'end_diff': 0},
    'pimf_watom_int_fail_off@boot': {'_boot': True, 'matched': 199859020, 'stop': ('pimf', 199859020, 'e0439bd2', 'wait_atom'), 'end_diff': 0},
    'pimf_watom_list_fail_off@boot': {'_boot': True, 'matched': 199210075, 'stop': ('pimf', 199210075, 'e0084268', 'wait_atom[08]'), 'end_diff': 0},
    'pimf_watom_ref_code_off@boot': {'_boot': True, 'matched': 200105841, 'stop': ('pimf', 200105841, 'e00b3653', 'wait_atom'), 'end_diff': 0},
    'pimf_watom_ref_mrb_off@boot': {'_boot': True, 'matched': 199506011, 'stop': ('pimf', 199506011, 'e0121007', 'wait_atom'), 'end_diff': 0},
    'pimf_watom_refo_atom_off@boot': {'_boot': True, 'matched': 199245112, 'stop': ('pimf', 199245112, 'e008a199', 'wait_atom'), 'end_diff': 1},
    'pimf_watom_refo_list_off@boot': {'_boot': True, 'matched': 199198817, 'stop': ('pimf', 199198817, 'e0532f8d', 'wait_atom'), 'end_diff': 1},
    'pimf_watom_refo_vect_off@boot': {'_boot': True, 'matched': 199256836, 'stop': ('pimf', 199256836, 'e007fd3b', 'wait_atom'), 'end_diff': 1},
    'pimf_watom_refx_atomx_off@boot': {'_boot': True, 'matched': 200071965, 'stop': ('pimf', 200071965, 'e00af01e', 'wait_atom'), 'end_diff': 0},
    'pimf_watom_refx_fail_off@boot': {'_boot': True, 'matched': 199795066, 'stop': ('pimf', 199795066, 'e0132a28', 'wait_atom[01]'), 'end_diff': 0},
    'pimf_watom_vect_fail_off@boot': {'_boot': True, 'matched': 199331486, 'stop': ('pimf', 199331486, 'e04f8c1b', 'wait_atom'), 'end_diff': 0},
    'pimf_wint_direct_mrb_plus1@boot': {'_boot': True, 'matched': 200226415, 'stop': ('idle', 200226415, '00000202', 'execute'), 'end_diff': 0},   # NOT caught: not reached on the corrected route
    'pimf_wint_neg_equal_off@boot': {'_boot': True, 'matched': 191660539, 'stop': ('pimf', 191660539, 'e005b113', 'wait_integer'), 'end_diff': 0},
    'pimf_wint_ref_pointer_plus1@boot': {'_boot': True, 'matched': 199312128, 'stop': ('DIFF', 199312128, 'e013e239', 'wait_integer'), 'end_diff': 0},
    'pimf_wint_refo_intx_off@boot': {'_boot': True, 'matched': 199205724, 'stop': ('DIFF', 199205724, 'e045402f', 'wait_integer'), 'end_diff': 0},
    'pimf_wint_refx_chain2_off@boot': {'_boot': True, 'matched': 199245178, 'stop': ('pimf', 199245178, 'e008a5ed', 'wait_integer'), 'end_diff': 0},
    'pimf_wl_refo_atom_off@boot': {'_boot': True, 'matched': 191063910, 'stop': ('pimf', 191063910, 'e000157d', 'wait_list'), 'end_diff': 0},
    'pimf_wmv_code_off@boot': {'_boot': True, 'matched': 199211710, 'stop': ('pimf', 199211710, 'e03d7c8e', 'write_marked_value'), 'end_diff': 0},
    'pimf_wmv_mod_off@boot': {'_boot': True, 'matched': 199188324, 'stop': ('pimf', 199188324, 'e00561a6', 'write_marked_value'), 'end_diff': 0},
    'pimf_wmv_refo_code_lost@boot': {'_boot': True, 'matched': 199840195, 'stop': ('DIFF', 199840195, 'e003e9db', 'write_marked_value'), 'end_diff': 1},
    'pimf_wmv_refx2_off@boot': {'_boot': True, 'matched': 199840187, 'stop': ('pimf', 199840187, 'e003e9d3', 'put_marked_value'), 'end_diff': 0},
    'pimf_wmv_refx_code_off@boot': {'_boot': True, 'matched': 199246909, 'stop': ('pimf', 199246909, 'e00365f1', 'write_marked_value'), 'end_diff': 0},
    'pimf_write_int_no_sign@boot': {'_boot': True, 'matched': 199203744, 'stop': ('pimf', 199203744, 'e05334df', 'write_integer'), 'end_diff': 0},
    'pimf_wv0_refo_off@boot': {'_boot': True, 'matched': 199205118, 'stop': ('pimf', 199205118, 'e0533637', 'wait_vector_0'), 'end_diff': 0},
    'pimf_wv_atom_other_off@boot': {'_boot': True, 'matched': 199247315, 'stop': ('pimf', 199247315, 'e013e9d5', 'wait_value'), 'end_diff': 0},
    'pimf_wv_atoms_same_off@boot': {'_boot': True, 'matched': 174936037, 'stop': ('pimf', 174936037, 'e000347f', 'wait_value'), 'end_diff': 0},
    'pimf_wv_int_other_off@boot': {'_boot': True, 'matched': 199296133, 'stop': ('pimf', 199296133, 'e013e9d5', 'wait_value'), 'end_diff': 0},
    'pimf_wv_intx_off@boot': {'_boot': True, 'matched': 200148351, 'stop': ('pimf', 200148351, 'e00b69fa', 'wait_value'), 'end_diff': 0},
    'pimf_wv_ref_strg_free_off@boot': {'_boot': True, 'matched': 199855830, 'stop': ('pimf', 199855830, 'e013e620', 'wait_value'), 'end_diff': 0},
    'pimf_wv_refo_int_direct_off@boot': {'_boot': True, 'matched': 170306718, 'stop': ('pimf', 170306718, 'e000008b', 'wait_value'), 'end_diff': 0},
    'pimf_wv_refo_int_fail_off@boot': {'_boot': True, 'matched': 170306716, 'stop': ('pimf', 170306716, 'e000006c', 'wait_value'), 'end_diff': 0},
    'pimf_wv_tags_differ_off@boot': {'_boot': True, 'matched': 199314251, 'stop': ('pimf', 199314251, 'e013e54e', 'wait_value'), 'end_diff': 0},
    'pimf_wv_vectors_atom_off@boot': {'_boot': True, 'matched': 199245369, 'stop': ('pimf', 199245369, 'e013e620', 'wait_value'), 'end_diff': 0},
    'pimf_wv_vectors_fail_off@boot': {'_boot': True, 'matched': 199264638, 'stop': ('pimf', 199264638, 'e013e620', 'wait_value'), 'end_diff': 0},
    'pimf_wv_vectors_off@boot': {'_boot': True, 'matched': 199199206, 'stop': ('pimf', 199199206, 'e013dfcc', 'wait_value'), 'end_diff': 0},
    'pimf_wv_x_ref_off@boot': {'_boot': True, 'matched': 199709786, 'stop': ('DIFF', 199709786, 'e042c656', 'wait_value'), 'end_diff': 0},
    'pimf_wv_xchain2_strg_off@boot': {'_boot': True, 'matched': 200149019, 'stop': ('pimf', 200149019, 'e00af8e1', 'wait_value'), 'end_diff': 0},
    'pimf_wv_xref_strgx_off@boot': {'_boot': True, 'matched': 200148869, 'stop': ('pimf', 200148869, 'e00b6dd5', 'wait_value'), 'end_diff': 0},
    'pimf_wv_xrefx_intx_off@boot': {'_boot': True, 'matched': 200148351, 'stop': ('pimf', 200148351, 'e00b69fa', 'wait_value'), 'end_diff': 0},
    'pimf_wvect_refo_off@boot': {'_boot': True, 'matched': 199257822, 'stop': ('pimf', 199257822, 'e007fe32', 'wait_vector'), 'end_diff': 0},
    'pimf_wvect_refo_x_off@boot': {'_boot': True, 'matched': 200095854, 'stop': ('pimf', 200095854, 'e04f8dc9', 'wait_vector'), 'end_diff': 0},
    'pimf_wvn_refo_fail_off@boot': {'_boot': True, 'matched': 199063316, 'stop': ('pimf', 199063316, 'e013e54a', 'wait_vector_N[03]'), 'end_diff': 0},
    'pimf_wvn_refo_size_off@boot': {'_boot': True, 'matched': 199758612, 'stop': ('pimf', 199758612, 'e0036340', 'wait_vector_N[03]'), 'end_diff': 0},
    'pimf_xr_carry_exec_off@boot': {'_boot': True, '_from': 191000000, 'matched': 192003340, 'stop': ('pimf', 192003340, 'e013e54e', 'wait_value'), 'end_diff': 0},
    'pimf_xr_otherwise_off@boot': {'_boot': True, 'matched': 199871994, 'stop': ('pimf', 199871994, 'e03d9869', 'wait_value'), 'end_diff': 0},
    'pimf_xr_proceed_off@boot': {'_boot': True, '_from': 199000000, 'matched': 199709916, 'stop': ('pimf', 199709916, 'e042c656', 'wait_value'), 'end_diff': 1},
    'pimf_xr_soni_off@boot': {'_boot': True, 'matched': 199378145, 'stop': ('pimf', 199378145, 'e013dfcc', 'wait_value'), 'end_diff': 0},
    'predicate_to_code_susp_cont_off@boot': {'_boot': True, 'matched': 191653983, 'stop': ('pimf', 191653983, '000002f3', '?'), 'end_diff': 0},
    'predicate_to_code_susp_getv_off@boot': {'_boot': True, 'matched': 191658547, 'stop': ('idle', 191658547, '00000202', 'execute'), 'end_diff': 0},
    'predicate_to_code_susp_unlaid@boot': {'_boot': True, 'matched': 191064192, 'stop': ('pimf', 191064192, 'e000284c', 'predicate_to_code'), 'end_diff': 0},
    'toproc_mar1_off@boot': {'_boot': True, '_from': 199000000, 'matched': 199198865, 'stop': ('ref/pu', 199198865, 'e0532fc5', 'enqueue_goal_to_processor'), 'end_diff': 3},
}


class _Got(Exception):
    pass


FAMILIES = [True]       # --no-families: pu.py's pinned decisions only
_APPLIED = [False]


def apply_families():
    """the F3 families' set-up forms and word-scoped readings (SYNTHETIC
    in their own runs, ref/pu/readme/family_*.md), applied as each
    family's runner applies them.  On this run they are met at REACHED
    shapes, and each instruction they carry is still compared with pimf.
    Order: synth_data's set-up wrapper captured SU.setup at import, so it
    is re-pointed at the chain the others built before apply_famg.
    Applied once per process: a second call would wrap the families'
    rules in themselves (their saved originals are the wrappers)."""
    if _APPLIED[0]:
        return
    _APPLIED[0] = True
    import synth_check as SC
    import synth_shoen as SH
    import synth_scsi as SS
    import synth_code as SCo
    import synth_float as SF
    import synth_data as SD
    SC.apply_famb2()
    SC.apply_fama3()
    keep = SC.apply_fama3       # apply_famh re-applies fama3, which chains
    SC.apply_fama3 = lambda: None   # set-up wrappers: a second call loops
    try:
        SH.apply_famh()
    finally:
        SC.apply_fama3 = keep
    SS.apply_famd2()
    SS.apply_famd3()
    SCo.apply_fame()
    SF.apply_famf()
    SD._SETUP = SU.setup
    SD.apply_famg()
    apply_f4()


# F4's own readings (word-scoped, INFERENCE, each the reading family (B)
# made of the twin word at 1f0c / 1f0d / 1ea0 / 2525; ref/pu/readme/f4.md
# "new_string past 7 cells"), met on the run's own new_string of 17 cells
# (instruction 51, ipl's make_boot_info0):
#   1f07 'XR <- as1_3 shift_left YR'   shift_left (GSET_SHIFT_WORDS, rassy
#        name HELD-SOURCE), the cell count into the size-class key;
#   1f08 'alu <- prior(XR)'            prior = the leading zeros
#        (PRIOR_WORDS, the Am29332 PRIORITIZE, as 2525);
#   1f09 'R0e <- 0' (DSTF e, EM1 10)   jr := the previous word's ALU result
#        (SPECIAL_DST_WORDS, as 1f0c);
#   1f0a 'jump 1e38' (JMPF 1, EM3 d)  base(goto(jr), 1e38) = 1e38 | jr
#        (MULTIWAY_JR_WORDS, as 1f0d).
# The 17-cell record goes 1e3b -> 3356-3363: the head (10 : 0a), popped.
F4_SHIFT_WORDS = {0x1f07}
F4_PRIOR_WORDS = {0x1f08}
F4_JR_WORDS = {0x1f09}
F4_MULTIWAY_WORDS = {0x1f0a}
F4_OFF = set()          # injections: the reading left out

# F4 second milestone (2026-12-08; ref/pu/readme/f4.md "string_operation"):
# string_operation 5400 (instruction 71, ipl's make_boot_info0: Op 3, the
# five-element vector, S1 with its MRB off).  Each reading word-scoped,
# INFERENCE unless named, the reading the twin words already carry:
#   5403 'alu <- MDR1 - YR' (YR = #wide 10)  CNDF 1 = carry, a >= b
#        unsigned (CND1_WORDS, as 2981 / 5020): Op >= 16 to 5747;
#   5407 / 5408 JMPF 8 CNDF d               'goto if' the previous word's
#        tag test (JMPF8_FAMA_WORDS, as 3b0d): 5406 tests VECT5, 5407 VECT4,
#        5408 VECT3 (EM1 1a / 18 / 16), the vector's size dispatch;
#   5430-5432, 5541, 5544, 5549, 554a, 54a8 shift_left (GSET_SHIFT_WORDS,
#        rassy name HELD-SOURCE): the bit offsets and the word merges;
#   5431 S2 select 0 = rassy 'ir' (IR_S2_WORDS + IR_S2_WRBF_WORDS; key 0 'ir' HELD-SOURCE,
#        as 4e85): the instruction word, kept in R02 (5433) and made RFAR
#        (5438);
#   5432 SC2F 3 with WRBF set = the pull (PULL_WRBF_WORDS, as 500b / 3ae9):
#        543a's opd8 is then the second cell's w4;
#   5439 '++ rfar' by RFAR's low byte (RFAR_LOW_WORDS): A[z];
#   544a DSTF e EM1 10 = jr := the previous word's ALU result (5449's XR =
#        Op; SPECIAL_DST_WORDS, as 1f09);
#   544d sub_with_one = a - b - 1 (SUB_WITH_ONE_WORDS, family (D)'s reading);
#   555f JMPF 1 goto jr = 5560 | jr (MULTIWAY_JR_WORDS, as 1f0a): the
#        16-way dispatch 5560-556f on Op, whose arms are the 16 operations
#        of VPIM's table word for word (f4.md).
F4_STROP = (('strop_cnd1', {0x5403}, 'CND1_WORDS'),
            ('strop_jmpf8', {0x5407, 0x5408}, 'JMPF8_FAMA_WORDS'),
            ('strop_shift', {0x5430, 0x5431, 0x5432, 0x5541, 0x5544, 0x5549, 0x554a, 0x54a8,
                              0x54ae, 0x54ba, 0x5486, 0x5491},
             'GSET_SHIFT_WORDS'),
            ('strop_ir', {0x5431}, 'IR_S2_WORDS'),
            ('strop_ir', {0x5431}, 'IR_S2_WRBF_WORDS'),
            ('strop_pull', {0x5432}, 'PULL_WRBF_WORDS'),
            ('strop_rfar', {0x5439}, 'RFAR_LOW_WORDS'),
            ('strop_jr', {0x544a}, 'SPECIAL_DST_WORDS'),
            ('strop_sub1', {0x544d}, 'SUB_WITH_ONE_WORDS'),
            ('strop_multiway', {0x555f}, 'MULTIWAY_JR_WORDS'),
            # enqueue_goal_to_processor 4c67 (instruction 83): 4c6a shift_left
            # (MAR1 := (0a + N) shift_left 28 = (10 : 0) for N = 0, the PE's
            # parameter area: the read of peno), 4c70's ALU constant EM2
            # shared with SC2F 9's immediate (R16 + 1)
            ('toproc_shift', {0x4c6a}, 'GSET_SHIFT_WORDS'),
            # F4 thirty-third milestone: 4d21 'alu <- YR; return?' (YR =
            # 4d1c's C - E, the current goal stack entry less the goal's)
            # forms its own CNDF 3, negative, for 4d22's 'goto 4d24 if': E
            # above C takes the event arm, E below C 4d23 -> 4d2d, the list
            # below C (VPIM f_PushGoalToStackWithPriority_Sub (2.a) / (1.c),
            # HELD-SOURCE).  J1_CNDF_WORDS, INFERENCE, word-scoped.  Without
            # it 4d22 tests 4d20's 'E empty' and a goal below the current
            # one runs before it (pimf.link_entry)
            ('entry_below_j1', {0x4d21}, 'J1_CNDF_WORDS'),
            # the walk down the list: 4d30 'goto 4d35 if' 4d2f's CNDF b (the
            # lower link nil, the end of the list), beside its own alf
            # condition for 4d31 (JMPF8_SETUP_GOTO_WORDS: rassy's arm 8 in a
            # CNDF 7 word, as 34a1; INFERENCE, word-scoped)
            ('entry_below_jmpf8', {0x4d30}, 'JMPF8_SETUP_GOTO_WORDS'),
            ('toproc_const', {0x4c70}, 'ALU_CONST_EM2_SHARED_WORDS'),
            # switch_on_non_vector through a REFo to a short vector (instruction
            # 110): 24a1's cancel keeps MDR2 (2497's MAR2, the REFo's cell),
            # which 24a2 makes R19
            ('sonv_cancel_mdr2', {0x24a1}, 'CANCEL_KEEP_MDR2_WORDS'),
            # decision 9, the two-reference chain (ipl:boot/0 instruction 3,
            # predicate_to_code's Module: {REFx, e0004779} -> {REFo,
            # e0001e24} -> {MOD, ..}): 0da3, the row of 0d9c's tag case for
            # the module word, the same word as 0da2 (w3 <- MAR2; MDR2 <-
            # [MAR2++]; return): ADF 3 = (mdr1, mar1) := the value reached
            # (rassy's pair, as pu.FAMB_ADF3_WORDS)
            ('boot_adf3', {0x0da3}, 'ADF3_WORDS'),
            # F4 twenty-third milestone: 0dc4, the same word in 0d90's tag
            # case (0dc0 | row 4; new_string's operand through a REFo, met
            # on f4_segments 67565 / 69924 since 34a1's goto): ADF 3 as
            # 0da3 (INFERENCE, word-scoped; MODEL-STARTED only)
            ('nstr_adf3_0dc4', {0x0dc4}, 'ADF3_WORDS'),
            # F4 fifth milestone (2026-12-08): switch_on_constant through a
            # REFo to an INT or ATOM (segment 2980, instruction +74):
            # 2470 MAR2 := W10 (the operand as held, X_TDAR_MAR2), 2481
            # MDR2 := MAR2, 248b (the same word as 24a1: cancel, MAR1 := YR
            # = W10, MDR1 := R19) keeps MDR2, so 248c R19 := {REFo, cell},
            # [cell] := the old head: the REFo's cell freed as 24a1-24a2
            # free switch_on_non_vector's (INFERENCE, word-scoped)
            ('soc_cancel_mdr2', {0x248b}, 'CANCEL_KEEP_MDR2_WORDS'),
            # 2488, the two-REF walk's twin (2484 2485 2488-248a; F4
            # thirty-third milestone, boot/0 199591286)
            ('soc_cancel_mdr2_2', {0x2488}, 'CANCEL_KEEP_MDR2_WORDS'),
            # F4 seventh milestone (2026-12-09): enqueue_goal with the slit
            # event pending (boot0 instruction 266, after the merger vector
            # arm's enqueue_goal_with_priority set pstr bit 16): 4c00 XR :=
            # W1f (pstr), 4c01 goes to 4c08 on slit_check, 4c08 'xr
            # shift_left d' (AS1F 3 / AS2F 1, ALF 3, EM2 c, CNDF 3; the ALU
            # reads the XR 4c00 loaded, its own XR := R16 lands after), the
            # sign = pstr bit 18, the form of execute's 4cc5 (rassy's 'xr
            # shift_left N', HELD-SOURCE name; the operation INFERENCE).  Bit
            # 18 clear: 4c09's conditional jump back to 4c03, the plain
            # enqueue (crr - 1 at 4c09, the record 4c03-4c07): the event
            # stays pending.  NOT discriminated: any amount but 15 (bit 16,
            # the one set) gives the same run; bit 18 set (4c0a -> 4c1a ->
            # 4d3f) NOT run.
            ('enq_slit_shift', {0x4c08}, 'GSET_SHIFT_WORDS'),
            # and execute_external with it pending (instruction 273): 4cdf XR
            # := W1f and a call to 4ce4 (JMPF b on slit_check, as 4cc1),
            # 4ce4 'xr shift_left d' / 4ce5 'xr shift_left a' (pstr bits 18
            # / 21 on the sign: 4cc5 / 4cc6's twins, the same EM), then the
            # requeue as execute's; the instruction ends at 4c15 with
            # 4cdf's frame (return 4ce0) pending, as 4cc1's
            # (END_PENDING_FRAMES).  NOT discriminated: the amounts, as
            # 4cc5 / 4cc6 (any but 15 gives the same run).
            ('eex_slit_shift', {0x4ce4, 0x4ce5}, 'GSET_SHIFT_WORDS'),
            ('eex_slit_frame', {0x4ce0}, 'END_PENDING_FRAMES'),
            # put_vector x, n (instruction 335, n 7): the size class as
            # new_string's 1f07-1f0a, the same four words' twins: 320c 'xr
            # shift_left 18' (GSET_SHIFT_WORDS, EM 60c0 as 1f07), 320d
            # prior (PRIOR_WORDS, as 1f08), 320e DSTF e EM1 10 = jr
            # (SPECIAL_DST_WORDS, as 1f09), 3210 goto 31c0 | jr
            # (MULTIWAY_JR_WORDS, as 1f0a); 320d's S2 select d with WRBF
            # set = the immediate EM3 (S2_IMM_WRBF_WORDS: rassy sc2f/8 arm d
            # prints hex(EM3), HELD-SOURCE, as 4c5f): YR := 7.  n 7 takes
            # 31c5 -> 333d, the size-7 pop: only n 7 discriminated by the
            # run (other sizes raise in pimf)
            ('pv_shift', {0x320c}, 'GSET_SHIFT_WORDS'),
            ('pv_prior', {0x320d}, 'PRIOR_WORDS'),
            ('pv_jr', {0x320e}, 'SPECIAL_DST_WORDS'),
            ('pv_multiway', {0x3210}, 'MULTIWAY_JR_WORDS'),
            ('pv_s2_imm', {0x320d}, 'S2_IMM_WRBF_WORDS'),
            # 1f80 'YR <- #4', as its twin 1f7b's 'YR <- #3' (the export
            # table's entry searched by another cell; F4 thirty-third
            # milestone, boot/0 199718896, a foster parent's end)
            ('fp_end_s2_imm', {0x1f80}, 'S2_IMM_WRBF_WORDS'),
            # F4 seventeenth milestone (boot/0 instruction 3179, collect_vector
            # on the long vector put_reused_structure reused at 2986): the
            # size class of the body freed, the same four words' twins:
            # 30c1 'xr shift_left' (EM 60c7, EM2 as 320c / 1f07), 30c2
            # prior (on MDR2, 30c1's result), 30c3 DSTF e EM1 10 = jr,
            # 30c4 goto 30a0 | jr
            # 31b1-31b5, the sized pop's class (30c1-30c4's twin), on the
            # suspension of enqueue_goal_to_processor (4e48 -> 31dd);
            # boot/0 199286583
            ('sp_shift', {0x31b4}, 'GSET_SHIFT_WORDS'),
            ('sp_prior', {0x31b5}, 'PRIOR_WORDS'),
            ('sp_jr', {0x31b3}, 'SPECIAL_DST_WORDS'),
            ('sp_multiway', {0x31b1}, 'MULTIWAY_JR_WORDS'),
            ('cv_shift', {0x30c1}, 'GSET_SHIFT_WORDS'),
            ('cv_prior', {0x30c2}, 'PRIOR_WORDS'),
            ('cv_jr', {0x30c3}, 'SPECIAL_DST_WORDS'),
            ('cv_multiway', {0x30c4}, 'MULTIWAY_JR_WORDS'),
            # F4 thirtieth milestone (owner decision 2026-12-16, "do
            # recommended"): 30c0 'alu <- as1_3 shift_right_32m YR' (L >> 8,
            # the page count) forms its own CNDF 2 (zero), and 30c1's
            # conditional return (EM 60c7, bit 0 set: taken when COND is
            # false, RULES['j1_bit0_false']) tests it: a record of 256 words
            # or more returns before the class words 30c2-30c4, to the
            # caller (3076's call -> 3077 end), so it goes on no free list
            # (VPIM s_ReclaimString's page arm, HELD-SOURCE for the
            # algorithm).  INFERENCE, word-scoped (J1_CNDF_WORDS, as 1ef6)
            ('cv_page_cnd', {0x30c0}, 'J1_CNDF_WORDS'),
            # read_variable on an element held as VECTo (instruction 370, the
            # put_vector's long vector read back): 34a1's dereference set-up
            # (EM1 2d, EM2 1e) gives the 'imm' row, 3490 (pu.DEREF_IMM_WORDS;
            # the row order INFERENCE as the 'other' / 'refo' / 'refx' rows)
            ('rv_imm_row', {0x34a1}, 'DEREF_IMM_WORDS'),
            # the wake's middle unlink (0aa9 -> 0ab0's case on the ring
            # block's cell 0, the row 0ab8 / 0ab9: a block whose cell 0 is an
            # MHOOK, not at its variable's head): 0ab8's S2 select d with
            # WRBF set = the immediate EM3 (S2_IMM_WRBF_WORDS, rassy sc2f/8
            # arm d prints hex(EM3), HELD-SOURCE; pu.py's own census names
            # 0ab4-0abc among the 21 such words): YR := 3, so 0ab9 writes
            # [W1d + 3], the newer block's ring cell
            ('mid_unlink_s2', {0x0ab8}, 'S2_IMM_WRBF_WORDS'),
            # F4 thirty-third milestone: the HOOKo row 0ab4 (the newer one a
            # goal record), the same word but EM2 f for 1: the immediate 15,
            # the record's link cell (199334592)
            ('mid_unlink_rec_s2', {0x0ab4}, 'S2_IMM_WRBF_WORDS'),
            # (wait_value's vector loop, 'YR <- the immediate 1': EM3 1; the
            # next element, 199349513)
            ('wv_vect_next_s2', {0x357c}, 'S2_IMM_WRBF_WORDS'),
            # (two elements that differ: 357e 'XR <- tag_to_value(XR)', the
            # tag of A[x]'s element, then the test of 3580 / 3584)
            ('wv_vect_ttv', {0x357e}, 'TAG_TO_VALUE_WORDS'),
            # (3587 CNDF 7 EM1 05 alf_equal on 354a's latch, the two
            # vectors; 3588's jump goes on only when they are one, else
            # 3589 / 358a, the fail exit.  INFERENCE, one case)
            ('wv_vect_alf_equal', {0x3587}, 'ALF_EQUAL_WORDS'),
            # F4 eighth milestone (2026-12-09): create_shoen on ipl:boot/0
            # (instruction 27; the held words alone, pimf has no routine).
            # 1699 CNDF 1 = carry (MaxPrio - MinPrio, CND1_WORDS' reading:
            # a >= b, no exception for ffffffff >= 0); 156c 'w2 <- XR
            # shift_left YR' (the bit 1 << (n & 31) set in a CDESC bitmap
            # block, 1564 / 1573's twins: GSET_SHIFT_WORDS) and 171c (W12
            # shift_left 18: MaxPrio into the record word's top byte);
            # 1fc5 / 1f78 ADF 3 = (mdr1, mar1) (rassy's pair, the export
            # table's bucket walk 1fc1-1fc5 and its insert 1f75-1f78, as
            # 3d02); 1f63 sub_with_one (0 - YR - 1 = ~YR, as 544d); 16ec
            # SC2F 3 with WRBF set = dpt_ir_pull (the second cell into IR,
            # so opd8..opdb are Code, Argv, ^Report, ^Shoen: as 3ae9 /
            # 500b; without it the outputs land in A5 / A6, the first
            # cell's y / z).  All INFERENCE, word-scoped; each discriminated
            # only by the run reaching create_shoen's end (423 words, 'held'
            # in F4_BOOT_PINNED); the shift amounts and the carry's
            # direction on other operands NOT discriminated.
            ('cs_cnd1', {0x1699}, 'CND1_WORDS'),
            ('cs_shift', {0x156c, 0x171c}, 'GSET_SHIFT_WORDS'),
            ('cs_adf3', {0x1fc5, 0x1f78}, 'ADF3_WORDS'),
            ('cs_sub1', {0x1f63}, 'SUB_WITH_ONE_WORDS'),
            ('cs_pull', {0x16ec}, 'PULL_WRBF_WORDS'),
            # F4 ninth milestone (2026-12-09, decision 13 "Held path"):
            # scsi_command's FEP hand-off (unit 7: 65f5 -> 6671 -> 468d, the
            # packet builder) with the held CSP initialize's network words
            # laid (net_words).  468f-469b (10 : 2c) := the target byte ff;
            # 469c-469d peno 0 against ff (not this PE: 46bd); 46bd MDR2 :=
            # ff sign-extended (-1); 46be 'MAR1 <- as1_2 shift_left YR' = -1
            # << 2 (GSET_SHIFT_WORDS, rassy's name HELD-SOURCE), with MDR2 :=
            # [a1] pmp_ncab (30000004), so 46bf MAR1 := 30000000: PE -1's
            # entry, the FIRST entry of the held init's table (start
            # 30000008, limit 30001808, write / read pointers): the amount
            # and the sign discriminated by the address landing on it.
            # 46c5 XR := limit - wp (1800); 46c6 'alu <- XR - YR' (YR = W1d:
            # 46c5's 'call 46d5 if not cond' (W1d := 50) tests exsw01, which
            # 4690 on this path sets, so it is not taken; corrected at the
            # thirtieth milestone, which read 'YR = 50' here) CNDF 1 = carry
            # (CND1_WORDS: room >= W1d): 46c7's
            # jump to 469e (the full-buffer arm, NOT run) not taken.  46ca
            # 'MDR2 <- as1_2 shift_left YR' = 1 << 8 = 100, the head mark
            # (shift_left as 46be), written at the packet's first byte (46cb);
            # the tail mark 180 comes from 473e (R0c).  The held CSP's
            # read_receive_buffer reads both packets at that entry
            # (psi/csp_to_fep.py): the entry discriminated; the marks
            # NOT (it reads the words between the pointers whatever their
            # marks), 46ca's amount only by write_packet's own 100.
            # 66ab XR := R03 - 2, CNDF 1 (CND1_WORDS) before 66ac's copy
            # loop: NOT discriminated (R03 as modelled is the write pointer
            # counted down by 4764's lc, so the carry holds either way).
            # 65fe, the zero word 65fd's call returns to: a no-operation
            # (pu.ZERO_NOP_WORDS, INFERENCE), so 65ff's jr is 0 and 60b7 goes
            # to 6000 -> 60b8 (family D's dispatch).  All word-scoped.
            ('fep_pkt_shift', {0x46be, 0x46ca}, 'GSET_SHIFT_WORDS'),
            ('fep_pkt_cnd1', {0x46c6, 0x66ab}, 'CND1_WORDS'),
            ('zero_nop', {0x65fe}, 'ZERO_NOP_WORDS'),
            # F4 tenth milestone (2026-12-09): get_value on two unbound
            # variables (boot0 instruction 378, scsi:command_executer/2;
            # 16 held words).  0c10's set-up (CNDF 7 EM1 33: case_tag_setup
            # mdr2 1, column 6, A[y]'s cell) and 0800's case_branch on it:
            # UNDF row 0950, a JMPF 1 'end if' (0800's CNDF 2: MAR1 - YR
            # zero, the same variable) whose CNDF 7 EM1 3a is read as
            # case_tag_setup mdr1 5 (column 2, MDR1 = A[x]'s cell) for
            # 2e0f, the JMPF 3 case_branch 0951 jumps to (J1_CNDF_WORDS:
            # a JMPF 1 word's CNDF forms its own set-up, as 1ef6 / 297a;
            # rassy's special_jump/8 is keyed on EM3, not CNDF, and prints
            # the word's own CNDF beside the jump, HELD-SOURCE; that the
            # hardware forms it INFERENCE, word-scoped).  Support: the
            # twin rows 0952 / 0954 / 0956 are JMPF 0 words with the same
            # CNDF 7 EM1 3a followed by 'jump 2e0f', and 0990 (the same
            # set-up, JMPF 0, get_value's hook-var arm at 381) runs with no
            # new reading; the 2e00 table's rows match column 2's bytes (00
            # UNDF, 01 / 02 EUNDF, 03 HOOK, .. 0b-0d the 2e0b-2e0e traps,
            # 0e the rest).  UNDF row 2e00 -> 2e6f: [A[x]'s cell] := {REFo,
            # A[y]'s cell}.  Discriminated by the run (pimf's var-var arm
            # compared at 378); the ninth milestone's TDAR from 0c10 (16:
            # 2e10 -> 2e7a, a variable bound to its own address) is wrong.
            ('gv_vv_cts', {0x0950}, 'J1_CNDF_WORDS'),
            # F4 tenth milestone: the dispatch of a goal whose foster parent
            # is not R13 (ipl:boot/0 instruction 33, proceed at 201: the new
            # shoen's apply goal under its foster parent C).  2214 compares
            # the goal's cell 14 with R13; 2215 'call 2250 if not' (R06 := 0)
            # parks the goal on C's queue (229c-229f: [C + 2] := {HOOKo, g},
            # [g + 15] := C's old queue) and goes back into the dispatch
            # loop by a jump (22a4 -> 220e -> 2210 -> 21b5, the empty arm,
            # -> 2211), not a return; the next goal's foster parent is R13,
            # so 2215 does not call and the instruction ends at 2224 with
            # 2215's frame (return 2216) unused.  Dropped at the end
            # (END_PENDING_FRAMES, as 4cc2 / 4ce0; INFERENCE, word-scoped:
            # the 32-word MSTK with its own address register)
            ('fp_frame', {0x2216}, 'END_PENDING_FRAMES'),
            # F4 seventeenth milestone (boot/0 instruction 3667, wait_value on
            # two strings of different descriptors): 354c calls the compare
            # loop 353f, which leaves by the fail exit 3543 -> 3546 (R04 :=
            # R11 + 1, end), not a return: 354c's frame (return 354d)
            # dropped at the end (END_PENDING_FRAMES, as 4cc2 / 2216;
            # INFERENCE, word-scoped)
            ('wv_str_frame', {0x354d}, 'END_PENDING_FRAMES'),
            # F4 eighteenth milestone, owner decision 25 (a standing rule
            # for a suspended body built-in): the shared suspension code
            # 4d80-4dbc.  4d82 'MAR1 <- R04; YR <- #1; R15 <- XR - const'
            # takes its ALU constant from EM2 (= 1, the 4c70 reading,
            # ALU_CONST_EM2_SHARED_WORDS), not EM1 (4): owner decision 25,
            # labelled NOT DISCRIMINATED (both run the same path; only
            # crr differs, fe33 against fe30, and nothing on the route
            # reads crr's low bits before the next goal)
            ('bb_susp_const', {0x4d82}, 'ALU_CONST_EM2_SHARED_WORDS'),
            # 4dbc ends the instruction with the frame of the built-in's own
            # call into the operand subroutine 0d87 pending (new_string 1e8a
            # 'call 0d87', return 1e8b: 0dd9 goes to 4d80 on an unbound
            # operand, not back).  Dropped at the end (END_PENDING_FRAMES,
            # as 4cc2 / 2216 / 354d; INFERENCE, word-scoped: no MCF stack
            # reset is printed in 4d80-4dbc).  Each further built-in that
            # suspends brings its own return address here
            ('bb_susp_frame_ns', {0x1e8b}, 'END_PENDING_FRAMES'),
            # b_string's (boot/0 4118, 3adb 'call 0d87', return 3adc; as above)
            ('bb_susp_frame_bs', {0x3adc}, 'END_PENDING_FRAMES'),
            # new_vector's (boot/0 5128, F4 twentieth milestone: 1e7a 'call
            # 0d87', return 1e7b; as above)
            ('bb_susp_frame_nv', {0x1e7b}, 'END_PENDING_FRAMES'),
            # b_add's (boot/0 5131, F4 twenty-first milestone, owner
            # decision 31: the unbound row 292c 'call 0d87', return 292d;
            # as above)
            ('bb_susp_frame_ba', {0x292d}, 'END_PENDING_FRAMES'),
            # set_vector_element's (boot/0 5134, F4 twenty-first: 5007
            # 'call 0d87', return 5008; as above)
            ('bb_susp_frame_sve', {0x5008}, 'END_PENDING_FRAMES'),
            ('bb_susp_frame_sve_y', {0x5009}, 'END_PENDING_FRAMES'),    # (its index: 199430182)
            # F4 twenty-seventh milestone: b_vector_element's (boot/0
            # 13475527, V unbound: 5000 'call 0d87', return 5001; as above)
            ('bb_susp_frame_bve', {0x5001}, 'END_PENDING_FRAMES'),
            # b_multiply's (boot/0 5138: the unbound row 294c 'call 0d87',
            # return 294d; as above)
            ('bb_susp_frame_bm', {0x294d}, 'END_PENDING_FRAMES'),
            # F4 twenty-third milestone: set_string_element's (boot/0
            # 247030, z unbound: 5064 'call 0d89', return 5065; as above)
            ('bb_susp_frame_sse', {0x5065}, 'END_PENDING_FRAMES'),
            # b_and's (boot/0 556199, owner decision 31: the unbound row
            # 29a4 'call 0d87', return 29a5; as above)
            ('bb_susp_frame_band', {0x29a5}, 'END_PENDING_FRAMES'),
            # b_add's y unbound (boot/0 562454: 2929 'call 2930', 2930 'call
            # 0d88': both frames, returns 292a and 2931, left; as above)
            ('bb_susp_frame_ba_y', {0x292a, 0x2931}, 'END_PENDING_FRAMES'),
            # b_and's y unbound (boot/0 568907: 29a1 'call 29ba', 29ba 'call
            # 0d88': returns 29a2 and 29bb left; as above)
            ('bb_susp_frame_band_y', {0x29a2, 0x29bb}, 'END_PENDING_FRAMES'),
            # b_or's y unbound (boot/0 568908: returns 29aa and 29bb left)
            ('bb_susp_frame_bor_y', {0x29aa}, 'END_PENDING_FRAMES'),
            # b_or's (boot/0 556206: 29ac 'call 0d87', return 29ad)
            ('bb_susp_frame_bor', {0x29ad}, 'END_PENDING_FRAMES'),
            # new_instruction's (boot/0 556211, operand 2: 1eab 'call
            # 0d88', return 1eac; as above)
            ('bb_susp_frame_ni', {0x1eac}, 'END_PENDING_FRAMES'),
            # F4 twenty-fifth milestone: b_shift_left's (boot/0 760052, x a
            # REFx to an unbound variable, decision 31's row 2984 'call
            # 0d87', return 2985; as above)
            ('bb_susp_frame_bshl', {0x2985}, 'END_PENDING_FRAMES'),
            # F4 twenty-eighth milestone: b_subtract's (boot/0 15191589, x a
            # REFx to a hooked variable, decision 31's row 293c 'call
            # 0d87', return 293d; as above)
            ('bb_susp_frame_bsub', {0x293d}, 'END_PENDING_FRAMES'),
            # b_modulo's (boot/0 199481998, x a REFo to an unbound variable:
            # 296c 'call 0d87', return 296d; F4 thirty-third)
            ('bb_susp_frame_bmod', {0x296d}, 'END_PENDING_FRAMES'),
            # b_shift_right's (boot/0 760056, x a REFo to an unbound
            # variable: 2994 'call 0d87', return 2995)
            ('bb_susp_frame_bshr', {0x2995}, 'END_PENDING_FRAMES'),
            # F4 thirty-third milestone: predicate_to_code's x (its 'call
            # 0d87' at 1ae4; boot/0 191143235)
            # 0da5, the dereference column's ATOMx row ('w3 <- MAR2 ..;
            # MDR2 <- [MAR2++]; return', bit for bit 0da4's word): ADF 3 as
            # 0da3's and 0dc4's (boot/0 191180459, predicate_to_code's Name
            # through a REFx); INFERENCE, word-scoped
            ('deref_adf3_0da5', {0x0da5}, 'ADF3_WORDS'),
            # the merger's output itself a merger input (boot/0 191746458):
            # 3d4d is 3d64's word less its store: the pair (mdr1, mar1);
            # INFERENCE, word-scoped
            ('merger_out_adf3', {0x3d4d}, 'ADF3_WORDS'),
            ('bb_susp_frame_p2c', {0x1ae5}, 'END_PENDING_FRAMES'),
            # add_extended's y (boot/0 199293725: 29c9 'call 0d88', return 29ca)
            ('bb_susp_frame_addx', {0x29ca}, 'END_PENDING_FRAMES'),
            # create_shoen's ExcepMask (169b's call 0d89), 199342536
            ('bb_susp_frame_cs', {0x169c}, 'END_PENDING_FRAMES'),
            # enqueue_goal_to_processor's (boot/0 199286583): 4c68 'call
            # 4caa', 4caa 'call 0d87', then 4d83 'call 4e9c' and 4e9c 'call
            # 4e84', whose D-code goal arm 4dbd-4dd3 jumps back into 4d86
            # (4dd3) instead of returning
            # wait_value's element pair, both vectors (boot/0 199287136): 3569
            # SC2F 9 'YR <- #EM2' and the ALU's constant (AS1F 2) share EM2
            # = 1 (EM1 = 13 is the branch's tag), as 4d82
            # set_timer (boot/0 199287404): CCF 1b at 2a16 / 2a17 (the pairs
            # [3c] := 0, the alarm counter stopped; [10] := 1000, flag 12
            # cleared), 2a24 / 2a26 (the alarm counter loaded)
            # system_timer (boot/0 199287402): 2156 reads the timer's upper
            # half in main memory (pu.TIMER_HIGH_WORDS)
            ('timer_high', {0x2156}, 'TIMER_HIGH_WORDS'),
            # the alarm's event arm (pstr bit 23; boot/0 199288014): 21f2
            # tests the next pstr bit as 21ed
            ('alarm_shift', {0x21f2}, 'GSET_SHIFT_WORDS'),
            # the FEP's DISCONNECT (boot/0 199289583): 65d7 'return if' 65d6's
            # condition (no command waiting) forms its own CNDF 9 (the tag
            # ATOMx, a record) for 65d8's jump to the send 60b6, not the
            # trap 65d9
            ('disconnect_j1', {0x65d7}, 'J1_CNDF_WORDS'),
            # the D-code goal's parent record with the slit event pending
            # (boot/0 199294507): 4ede 'return if' 4edd's condition (no
            # event) forms its own CNDF 3 (pstr's bit 18, as 4c92's) for
            # 4ee1's return
            ('dcode_goal_slit_j1', {0x4ede}, 'J1_CNDF_WORDS'),
            # its IDENTIFY (boot/0 199289696): 6278 'return if' the list's
            # end (6277) likewise tests the tag ATOMx for 6279's jump
            ('identify_j1', {0x6278}, 'J1_CNDF_WORDS'),
            ('timer_ecr', {0x2a16, 0x2a17, 0x2a24, 0x2a26}, 'ECR_WRITE_WORDS'),
            ('wv_const', {0x3569}, 'ALU_CONST_EM2_SHARED_WORDS'),
            # and its JMPF 8: 'goto 3575 if' 3568's condition (rassy's arm
            # 8), with a CNDF 7 of its own, as 4d30
            ('wv_jmpf8', {0x3569}, 'JMPF8_SETUP_GOTO_WORDS'),
            ('to_proc_susp_frames', {0x4c69, 0x4cab, 0x4d84, 0x4e9d}, 'END_PENDING_FRAMES'),
            # ... and its y (the 'call 0d88' at 1ae5; the D-code's second
            # suspension, boot/0 191143321)
            ('bb_susp_frame_p2c_y', {0x1ae6}, 'END_PENDING_FRAMES'),
            # set_string_element's x (operand 1) unbound (boot/0 760084:
            # 5062 'call 0d87', return 5063)
            ('bb_susp_frame_sse_x', {0x5063}, 'END_PENDING_FRAMES'),
            # the operand subroutine's exit for an operand at position 2 or
            # 3 (boot/0 247030, set_string_element's z, position 3): 0dd2
            # 'XR <- W03' (R03 = the position), 0de0 'alu <- XR' (the
            # branch to 0dd9 not taken: not position 1), 0de1 'R0e <- 0'
            # (DSTF e, EM1 10) = jr := the previous word's ALU result, the
            # position (SPECIAL_DST_WORDS, as 1c39 / 1f09 / 544a), 0de2
            # 'jump 0dd8' (JMPF 1 EM bit 2) = 0dd8 | jr (MULTIWAY_JR_WORDS,
            # as 1c3e / 1f0a / 555f): position 3 -> 0ddb.  INFERENCE,
            # word-scoped; rival jr as it stood
            ('bb_susp_pos_jr', {0x0de1}, 'SPECIAL_DST_WORDS'),
            ('bb_susp_pos_multiway', {0x0de2}, 'MULTIWAY_JR_WORDS'),
            # F4 thirty-third milestone: the argument vector of
            # enqueue_goal_to_processor's suspension (199323566): 4e38 'R0e
            # <- 0' = jr := 4e37's ALU result, the arity, 4e39 'jump 4e40 |
            # jr': 4e41 R19 .. 4e46 333a, the pop by size, as 1c39 / 1c3e.
            # INFERENCE, word-scoped
            ('to_proc_args_jr', {0x4e38}, 'SPECIAL_DST_WORDS'),
            ('to_proc_args_multiway', {0x4e39}, 'MULTIWAY_JR_WORDS'),
            # 0ddb 'XR <- R0d; opd9 <- XR' (WRBF clear, EM1 12, a long jump
            # to 0de4): opd9 := XR as it stood (0de0's R11, operand 1's
            # value) and XR := select d = W12, operand 2's value (5064 'W12
            # <- MDR1') (LONG_EM1_FREE_W_WORDS, as 0e08 / 0e0b / 572e;
            # INFERENCE, word-scoped); 0de4 opda := XR, 0de5 opdb := MAR1
            # (the REF) before 4d80.  Discriminated: the suspended goal's
            # cell 2 (boot/0 247070, where S came through a REFo)
            ('bb_susp_pos3_w12', {0x0ddb}, 'LONG_EM1_FREE_W_WORDS'),
            # F4 twenty-first milestone: 0dca, the row of 0d90's tag case
            # for a short vector of two (VECT2o, the woken
            # set_vector_element's V through a REFo, boot/0 5213), the same
            # word as 0dcf / 0dcb (MDR2 := R19, R19 := {VECT1o, MAR1}, CCF
            # f cancel): MAR2 kept (as FAMB_CANCEL_WORDS; INFERENCE,
            # word-scoped), so 0d95 returns the vector reached
            ('sve_cancel_vect2', {0x0dca}, 'CANCEL_KEEP_MAR2_WORDS'),
            # string_operation on a vector element unbound (boot/0 3853, S1
            # new_string's deferred output): 540f's call 5728 frame (return
            # 5410) is left pending when 4d70's tag case goes 0df0 -> 0e12 ->
            # 572a-572f -> 4d80 (as above; INFERENCE, word-scoped)
            ('bb_susp_frame_so', {0x5410}, 'END_PENDING_FRAMES'),
            # the same at element 2, Len (boot/0 4172: 5417 'call 5728',
            # return 5418; as above)
            ('bb_susp_frame_so2', {0x5418}, 'END_PENDING_FRAMES'),
            # and at element 4, S2 (199977356: 5423 'call 5728')
            ('bb_susp_frame_so4', {0x5424}, 'END_PENDING_FRAMES'),
            # 572e 'MDR1 <- select d; opd9 <- XR' (WRBF clear, EM1 1d, with a
            # long JMPF to 572f): select d = W1d, the element's REF that the
            # tag case 0e12 left there (LONG_EM1_FREE_W_WORDS, as 0e0b /
            # 3443 / 3364; INFERENCE, word-scoped).  Discriminated: 572f
            # writes it back into the element cell and takes it as W17, the
            # variable 4d88-4dbc hooks (the goal is woken through it)
            ('so_susp_w1d', {0x572e}, 'LONG_EM1_FREE_W_WORDS'),
            # the STRGo row 0e10 of the tag table 0e00-0e11 (an element a
            # REFo to a bound string, boot/0 4048; 0e02 the INTo row, 4213):
            # 'MDR2 <- R19; R0d <-
            # MDR1' with select d = W1d as its twin 0e0b (LONG_EM1_FREE_W_
            # WORDS; INFERENCE, word-scoped); 0dfb then frees the cell
            ('so_elem_w1d', {0x0e10, 0x0e02}, 'LONG_EM1_FREE_W_WORDS'),
            # F4 twenty-first milestone: 0e08, the same word's REFo row (an
            # element a REFo, the OURS vector unifier's vector_element at
            # boot/0 5395; as above, INFERENCE, word-scoped)
            ('ve_elem_refo_w1d', {0x0e08}, 'LONG_EM1_FREE_W_WORDS'),
            # F4 twenty-third milestone: 0e0a, the same word's VECT2o row (a
            # b_vector_element's element a REFo to a VECT2o, boot/0 555517;
            # as above, INFERENCE, word-scoped)
            ('bve_elem_vect2_w1d', {0x0e0a}, 'LONG_EM1_FREE_W_WORDS'),
            # F4 twenty-eighth milestone: 0e09, the same word's VECT1o row (a
            # b_vector_element's element a REFo to a VECT1o, boot/0
            # 17629360; as above, INFERENCE, word-scoped)
            ('bve_elem_vect1_w1d', {0x0e09}, 'LONG_EM1_FREE_W_WORDS'),
            # F4 thirty-second milestone: 0e0c, the same word's VECT4o row
            # (observed: VECT1o 0e09, VECT2o 0e0a, VECT3o 0e0b, VECT4o 0e0c,
            # with the 3e0b / 3e0c twins; a b_vector_element's element a
            # REFo to a VECT4o, boot/0 58619151, which pimf's read with V's
            # MRB ORed printed as {REFx, e0139806}).  The held word 0cdc8282030075fb
            # (pimm.MEkbn kl1_wcs, mekbn.fmt: CCF 3, DSTF d, SC1F 19, SD1F
            # 5, AS1F 4, JMPF 6, EM 75fb: EM1 1d, a long jump to 0dfb) is
            # bit for bit the word at 0e02, 0e08-0e0b, 0e0d-0e11, the rows
            # already read W1d := MDR1 (u3e eighteenth step, 0e0b); as
            # above, INFERENCE, word-scoped
            ('bve_elem_vect4_w1d', {0x0e0c}, 'LONG_EM1_FREE_W_WORDS'),
            # F4 thirty-third milestone: 0e0e, the same word's VECT6o row
            # (set_vector_element's old element, 199302380)
            ('sve_old_vect6_w1d', {0x0e0e}, 'LONG_EM1_FREE_W_WORDS'),
            # 0e0f, its VECTo row (vector_element, 199575729)
            ('velem_vect_w1d', {0x0e0f}, 'LONG_EM1_FREE_W_WORDS'),
            # 0dce, VECT6o's row of set_vector_element's vector, as 0dca /
            # 0dcc (199295547); 0da4, as 0da3 / 0da5 (199294772)
            ('sve_cancel_v6', {0x0dce}, 'CANCEL_KEEP_MAR2_WORDS'),
            ('deref_adf3_0da4', {0x0da4}, 'ADF3_WORDS'),
            # (the twin rows, one per tag: 0dc3 a VECT5x, 0dac a VECT4x, 0d65
            # an ATOMx; run at 199382162, 199410320, 199394770)
            ('deref_adf3_0dc3', {0x0dc3}, 'ADF3_WORDS'),
            ('deref_adf3_0dac', {0x0dac}, 'ADF3_WORDS'),
            ('deref_adf3_0d64', {0xd64}, 'ADF3_WORDS'),       # 199481952
            ('deref_adf3_0d65', {0x0d65}, 'ADF3_WORDS'),
            ('deref_adf3_0d68', {0x0d68}, 'ADF3_WORDS'),       # 199505037
            ('sve_cancel_v5', {0x0dcd}, 'CANCEL_KEEP_MAR2_WORDS'),
            # F4 twenty-first milestone: otherwise's goal save of arity 13
            # (boot/0 64887; 1c36-1c38 W1a = 2 past the ten cells, alu :=
            # W1a - 1): 1c39 'R0e <- 0' (DSTF e, EM1 10) = jr := the
            # previous word's ALU result (SPECIAL_DST_WORDS, as 1f09 /
            # 544a), 1c3e 'jump 1c40' (JMPF 1 EM bit 2) = 1c40 | jr
            # (MULTIWAY_JR_WORDS, as 1f0a / 555f): the table 1c40-1c44 ->
            # 332c VECT2 / 3331 VECT3o / 3334 / 3337 / 333a, the pop by
            # the extension's size (jr 1 -> 3331, the 3-cell record the
            # dispatch frees to (10 : 3), OBSERVED 64884).  INFERENCE,
            # word-scoped; rival JR as it stood (15) -> 1c4f, no table entry
            ('otw_ext_jr', {0x1c39}, 'SPECIAL_DST_WORDS'),
            ('otw_ext_multiway', {0x1c3e}, 'MULTIWAY_JR_WORDS'),
            # F4 twenty-first milestone, item 1 (segments 1282 / 2000):
            # scsi_command's copy of an MRB-on string, 6109-610c: 610a
            # 'alu <- as1_3 - YR' CNDF 2 (zero: nothing to copy), 610b
            # 'R03 <- as1_3 - YR' JMPF 8 CNDF 1: 'goto 610f if' 610a's COND
            # (the U3 third step's reading of a JMPF 8 word with a CNDF of
            # its own, as 3a3c's CNDF 2; carried by JMPF8_CTS_WORDS, whose
            # pu.py and Bluespec reading is exactly that 'goto if' on the
            # previous COND, so the lockstep mirror needs no new set) and
            # its own CNDF 1 = carry, a >= b unsigned (CND1_WORDS, as 2981 /
            # 5020 / 5403) for 610c's conditional jump.  INFERENCE,
            # word-scoped
            ('scsi_copy_jmpf8', {0x610b}, 'JMPF8_CTS_WORDS'),
            ('scsi_copy_cnd1', {0x610b}, 'CND1_WORDS'),
            # F4 nineteenth milestone: 6669 'alu <- 1 | return' (JMPF 1,
            # CNDF 2), the busy arm of the FEP send's check 6662-6669
            # ((10 : 5c) holds a command: the record queued on (10 : 56)
            # by 6242): its CNDF forms the condition, ALU zero, false
            # (J1_CNDF_WORDS, as 1ef6 / 0950 / 15a4 / 4707: rassy's
            # special_jump/8 keys a JMPF 1 word on EM3 and does not mark
            # cndf_used; INFERENCE, word-scoped), so 65fb (taken when COND
            # is false) goes to 6600: alu 7, 60b7 -> 6007, the command
            # queued, nothing sent.  Without it COND is 624b's ((10 : 56)
            # was empty) and the queued record is sent as well, on both
            # (10 : 56) and (10 : 5c): the scout's DISCONNECT then moved it
            # to (10 : 58) and 62b9's dequeue from (10 : 56) read its
            # overwritten back pointer (a0000058).  Discriminated: the
            # route from the READ (boot/0 4556) on
            ('fep_busy_cnd', {0x6669}, 'J1_CNDF_WORDS'),
            # and its other end: COMMAND COMPLETE's 6620 -> 62b9 takes the
            # next waiting record off (10 : 56) into MDR1; 6621 W18 := it
            # (CNDF 2: zero, the queue was empty), 6622 'return if COND'
            # whose own CNDF 9 EM1 3 forms COND := MDR1's tag is ATOMx (a
            # record) for 6623 'jump 60b6 if COND': the waiting command
            # is sent (60b6, the send).  Without it 6623 tests 6621's COND
            # (false on a record) and falls to 6624 -> 665f, the trap.
            # J1_CNDF_WORDS (INFERENCE, word-scoped, as 6669); the scout's
            # status + COMMAND COMPLETE on the WRITE discriminates it
            ('fep_next_cnd', {0x6622}, 'J1_CNDF_WORDS'),
            # F4 twentieth milestone (owner decision 30; f4.md "twentieth
            # milestone"), each INFERENCE, word-scoped:
            #   a FINDING on the nineteenth: the dequeue 62b9-62c8's 62c4
            #   'alu <- MDR1 - MDR2 | return if COND' (JMPF 1, CNDF 5) forms
            #   its own COND (tail = head: the record the only one) for 62c5's
            #   JMPF 8 'goto 62c9 if cond', whose 62c9-62cb empty the queue
            #   ((10 : 57) := {ATOM, 0}).  Without it 62c5 tests 62c3's COND
            #   (false whenever 62c4 is reached: 62c5's branch dead), the
            #   unlink leaves (10 : 57) = the head cell {INT, 56}, and the
            #   next completion's empty test 6620-6624 traps at 665f.
            #   Discriminated: the READ's completion (DIFF 4614 at (10 : 57)
            #   with pimf's new write; the trap with the old)
            ('fep_deq_cnd', {0x62c4}, 'J1_CNDF_WORDS'),
            #   the data_in arm 6410.. and the Direction 2 completion's copy
            #   639e-63dc: four jr := the previous ALU / goto base | jr pairs
            #   (as sc_jr / sc_dispatch): 6428 / 6429 (the record's byte
            #   position & 3 -> 6440-6443), 6445 / 6446 (the packet's offset
            #   & 3 -> 6448-644b), 6524 / 6526 (-> 6528-652b), 63a7 / 63aa
            #   (the Data's position -> 63ac-63af); each table has four
            #   entries with code at the fifth, so two bits are used: the
            #   width beyond two bits is NOT discriminated (every value run
            #   is 0 on the route; SYNTHETIC: offsets 1-3 give 6445 jr 1-3,
            #   each to its own entry 6449-644b, which stop at the
            #   shift_left words 6450 / 6457 / 645e; lengths 17-19 give
            #   6524 jr 1-3 (6529-652b, stop: a STALE MAR2); 6428 and
            #   63a7 are 0 in every case: f4_count --data-in-offsets)
            ('di_jr', {0x6428, 0x6445, 0x6524, 0x63a7}, 'SPECIAL_DST_WORDS'),
            ('di_dispatch', {0x6429, 0x6446, 0x6526, 0x63aa}, 'MULTIWAY_JR_WORDS'),
            #   63d6, the copy loop's word: S2 select d with WRBF set = the
            #   immediate EM3 (S2_IMM_WRBF_WORDS, rassy sc2f/8 arm d prints
            #   EM3, HELD-SOURCE, as 4c5f / 320d / 0ab8 / 4829), YR := 3, the
            #   mask 63d7 ands the byte count with; EM1 0d is the word's own
            #   CNDF 7 'cond lc_zero' (the loop's end), so R(10 | EM1) is
            #   not the reading (R1d is never written).  NOT discriminated on
            #   the route against W1d / R0d (16 bytes: the remainder 0 under
            #   each); nor by the SYNTHETIC lengths 17-19 (--data-in-
            #   offsets): 6524's jr is then length & 3 (1-3, its two bits
            #   discriminated), and 6529-652b stop on a STALE MAR2 before
            #   the completion's copy is reached
            # F4 thirty-third milestone (boot/0 199279706, a data_in of 5
            # bytes): 6506's CCF 0f 'cancel' keeps MAR2, the cell after the
            # last whole word, which 6529 reads and 6530 writes back with
            # the tail's bytes over its top ones (652c-652f, shift_left)
            ('di_tail_cancel', {0x6506}, 'CANCEL_KEEP_MAR2_WORDS'),
            ('di_tail_shift', {0x652e, 0x6533, 0x6538, 0x63e1, 0x63e6, 0x63eb}, 'GSET_SHIFT_WORDS'),   # 63e1..: the completion's copy
            ('di_s2imm', {0x63d6}, 'S2_IMM_WRBF_WORDS'),
            #   a fifth pair, not in the brief: 63d8 jr := 63d7's ALU (the
            #   bytes & 3), 63d9 goto 63dc | jr (63dc-63df; 63e0 code).
            #   63d8 NOT discriminated (off: jr is already 0 from 63a7, the
            #   run unchanged); 63d9 is (off: STOP at the goto jr)
            ('di_rem_jr', {0x63d8}, 'SPECIAL_DST_WORDS'),
            ('di_rem_dispatch', {0x63d9}, 'MULTIWAY_JR_WORDS'),
            # create_shoen's 32-cell record S (1e3b-style pop 3354-3363,
            # boot/0 instruction 27): 3355 / 3360 form W1c = {SHREC, S}
            # (TGIF 2, EM1 38), and 3363 (TGIF 3, SD1F 2, SC1F d = W1c) is
            # 3346's 32-cell twin: its S1 value goes to MDR1 / MAR1 WITHOUT
            # the EM2 stamp (TGIF3_S1_PLAIN_WORDS, INFERENCE as 3346),
            # R1f's stamp stays.  create_shoen's ^Shoen (176c := W15 :=
            # MDR1) is then {SHREC, S}, which start_shoen accepts (VPIM
            # kblt_b_start_shoen: a SHREC); with the stamp it was {REFo, S},
            # whose dereference is S's cell 0, an INT (illegal_input on
            # both sides).  Discriminated: start_shoen at 44 accepts.
            # The other 32-cell pop on the route (boot0's new_string at 51)
            # stamps MDR1 itself: no boot0 pin moves
            ('pop32_plain', {0x3363}, 'TGIF3_S1_PLAIN_WORDS'),
            # start_shoen's unify (2c00-2c09, then 2c04 / 2c05, boot/0 44):
            # 2c05 is a JMPF 3 case_branch whose own CNDF 7 EM1 31 is a
            # case_tag_setup (mdr2 0) for the next case_branch (2c12); it
            # branches on 2c04's set-up (mdr1 0, column 7), as 3d8a
            # (CASE_OLD_TDAR_WORDS, INFERENCE, word-scoped).  Discriminated
            # only by the held words going on (to 1464), not compared
            ('ss_old_tdar', {0x2c05}, 'CASE_OLD_TDAR_WORDS'),
            # F4 eleventh milestone (owner decision 14 item 3): start_shoen's
            # walk of the shoen's PE bitmap (1461 XR := W1a = S, 1462 MAR2 :=
            # S + 2 (EM2 2), 1463 MDR2 := [S + 2] = {STRGx, A}, create_shoen's
            # bitmap block {CDESC, ..}, A's bit peno set).  1464 'MAR2, R02
            # <- as1_2 + const' with CNDF d (EM1 0e: the AS1 input's tag is
            # STRG, cndd_tag5's reading: the tag compare takes EM1) and EM2
            # 1: em2_busy counts CNDF d as an EM2 user, but under cndd_tag5
            # its tag is EM1, so EM2 is free and is the constant: MAR2 := A
            # + 1, the bitmap word past the descriptor (1465 MDR1 :=
            # [MAR2++]).  The set is ALU_CONST_EM2_SHARED_WORDS' (the
            # constant EM2 while EM2 is counted busy).  INFERENCE,
            # word-scoped; discriminated by the run: with EM1 (A + e) the
            # loop reads other words as the bitmap and the held words stop
            # at 46c4 in another PE's (the host's) send arm (OBSERVED)
            ('ss_bitmap_const', {0x1464}, 'ALU_CONST_EM2_SHARED_WORDS'),
            # start_shoen's message to each PE of the bitmap (1461-146d, one
            # PE here: bit 0), each word-scoped, INFERENCE, the reading its
            # twin carries; discriminated together by the held words reaching
            # start_shoen's end (228 words) with pimf's arm equal:
            #   147b 'MDR1 <- as1_3 shift_left YR' (GSET_SHIFT_WORDS, rassy's
            #        name HELD-SOURCE): the bit index into the PE number;
            #   147d / 147f value_to_tag on XR (pu.VALUE_TO_TAG_WORDS) and 1483 /
            #        1484 tag_to_value (TAG_TO_VALUE_WORDS, as 0f32): R02's
            #        and R03's loop state stashed in a tag across the call
            #        1485 and taken back (the run: R02, R03 after the loop);
            #   4697 'alu <- XR - YR' (YR = 50) CNDF 1 = carry (CND1_WORDS):
            #        the target PE against 50, the host arm 469e not taken;
            #   46db S1 select 0 = the previous word's ALU result
            #        (pu.DR_PREV_ALU_WORDS): MAR2 := 46da's (10 : 2f) - 15 =
            #        (10 : 1a), so 46de / 46df read rpkbwp / rpkbrp (the own
            #        PE's receive ring, the pair 46eb reads; as 0, [0] is
            #        read, never written);
            #   46e2 'alu <- XR - MDR2' (MDR2 = 49) CNDF 1 = carry: the
            #        ring's room against the packet's 49 bytes;
            #   4418 'MDR2 <- MDR2 - YR' CNDF 1 = carry, the export entry's
            #        weight against the weight sent, and 4419 its JMPF 8
            #        'goto if' 4418's COND with its own CNDF 9 forming the
            #        next (JMPF8_FAMA_WORDS, as 3b0d).
            #   NOT discriminated: the carries' direction on other operands
            #   (one instance, each test true), the shift amount (PE 0)
            ('ss_pe_shift', {0x147b}, 'GSET_SHIFT_WORDS'),
            ('ss_ttv', {0x1483, 0x1484}, 'TAG_TO_VALUE_WORDS'),
            ('ss_cnd1', {0x4697, 0x46e2, 0x4418}, 'CND1_WORDS'),
            ('ss_dr_prev_alu', {0x46db}, 'DR_PREV_ALU_WORDS'),
            ('ss_jmpf8', {0x4419}, 'JMPF8_FAMA_WORDS'),
            # F4 twelfth milestone: the packet event arm on the counted run
            # (proceed at 201, pstr bit 20: start_shoen's %start in the own
            # ring).  u3e_packet.py's readings, word-scoped, INFERENCE as
            # there (its module docstring "THE EVENT ARM PAST 4828"): 4828
            # DR, 4829 EM3, the shifts, 482b / 1f63 sub_with_one, 4832
            # carry, 4847 jr, 4848 goto 4800 | jr, 41fd-4200 '++ sr', 4258
            # 'goto if cond'.  Only the words the arm runs (u3e_packet's
            # receive-routine words 46f1-4709 are not on this path); 1fc5's
            # ADF 3 and the exsw02 pair are already in pu.py's tables
            # through the F3 families (apply_families), so they need no
            # entry.  Each with an off_ injection.
            ('pk_cnd1', {0x4832}, 'CND1_WORDS'),
            ('pk_shift', {0x4829, 0x482f, 0x4835, 0x41ee, 0x41fb, 0x41fc, 0x41fe, 0x424e},
             'GSET_SHIFT_WORDS'),
            ('pk_sub1', {0x482b}, 'SUB_WITH_ONE_WORDS'),     # 1f63: cs_sub1's
            ('pk_dr', {0x4828}, 'DR_SEL_WRBF_WORDS'),
            ('pk_s2imm', {0x4829}, 'S2_IMM_WRBF_WORDS'),
            ('pk_jr', {0x4847}, 'SPECIAL_DST_WORDS'),
            ('pk_dispatch', {0x4848}, 'MULTIWAY_JR_WORDS'),
            ('pk_mcf30', {0x41fd, 0x41fe, 0x41ff, 0x4200}, 'MCF_30_SR_WORDS'),
            ('pk_tag0', {0x4258}, 'JMPF8_TAG0_WORDS'),
            # and the arm's words past u3e_packet's stop, each the reading its
            # twin carries (INFERENCE, word-scoped; f4.md "twelfth milestone"):
            #   4848 takes five bits of JR (pu.MULTIWAY_JR5_WORDS: the table
            #        4800-481f has 32 entries; type 11 = VPIM's
            #        %request_resource -> 4811 -> 13bf).  NOT discriminated
            #        by the run: with '& f' type 11 goes to 4801 -> 148b
            #        (VPIM's %ready), which also sets the bit in S + 2's
            #        block (e00047d1 := 1, the value start_shoen's bitmap
            #        already holds) and shares the tail 13c2: the same state
            #        at the boundary (injection off_pk_dispatch5, not caught,
            #        not pinned); the reading rests on the table's layout;
            #   1f6d 'MDR1 <- MDR1 + YR' CNDF 1 = carry (CND1_WORDS, the add
            #        form: the import entry's weight + the weight received,
            #        overflow -> 6c21) and 1f6f ADF 3 (the store back);
            #   420c MCF EM1 30 '++ sr' (as 41fd-4200: the packet's last word);
            #   42f1 sub_with_one (0 - mask - 1 = ~mask: pstr bit 20 cleared);
            #   4823 / 4235 / 4236 shift_left (pstr's bit 20 again; the
            #        id's PE byte against peno);
            #   136c prior (PRIOR_WORDS, the Am29332 PRIORITIZE as 2525: the
            #        PE bitmap's first set bit) and 136d shift_left;
            #   2278 JMPF 8 'goto if' 2277's COND (JMPF8_FAMA_WORDS, as 4419).
            #   NOT discriminated: the carries on other operands (one
            #   instance, no overflow), the shift amounts (PE 0), prior on a
            #   word with more than one bit.
            ('pk_dispatch5', {0x4848}, 'MULTIWAY_JR5_WORDS'),
            # F4 thirty-third milestone, raise's %exception packet (f4_ahead.md
            # secs. 1 and 2, the scouting probe's readings; each INFERENCE,
            # word-scoped): the encoder's tag_to_value of the term (4475, 4479,
            # 4677), jr := it (4476, as 4847), 'goto 44c0 | jr' by six bits
            # (4477), and the PE byte's shift_left 18 (4582, 461d: peno is 0,
            # NOT discriminated); the receiver's decoder (4042 jr := the tag
            # byte, 4043 'goto 4000 | jr'), the export id's shifts (410d, 4113,
            # the entry's free 1f35) and 1a50 (1 << number, not run by raise)
            ('ex_ttv', {0x4475, 0x4479, 0x4677}, 'TAG_TO_VALUE_WORDS'),
            ('ex_jr', {0x4476, 0x4042}, 'SPECIAL_DST_WORDS'),
            ('ex_jr6', {0x4477, 0x4043}, 'MULTIWAY_JR_WORDS'),
            ('ex_jr6', {0x4477, 0x4043}, 'MULTIWAY_JR6_WORDS'),
            ('ex_shift', {0x4582, 0x461d, 0x410d, 0x4113, 0x1f35, 0x1a50}, 'GSET_SHIFT_WORDS'),
            ('pk_weight_cnd1', {0x1f6d}, 'CND1_WORDS'),
            ('pk_weight_adf3', {0x1f6f}, 'ADF3_WORDS'),
            # F4 thirty-third milestone (met at ipl:boot/0 170548717): 1f70,
            # 1f6f's twin on 1f6e's other branch ('w3 <- as1_2 - MDR1;
            # return', the same ADF 3 destination; mekbn rtl).  INFERENCE,
            # word-scoped
            ('pk_weight_adf3_carry', {0x1f70}, 'ADF3_WORDS'),
            # 4241 'MDR1 <- XR + MDR1' CNDF 1 = carry, the export entry's
            # weight and the packet's, as 1f6d's and 4418's (the same
            # suspend, 170548717); INFERENCE, word-scoped
            ('pk_export_weight_cnd1', {0x4241}, 'CND1_WORDS'),
            # packet type 10 (4810 -> 485a-485c -> 14d8; met in the same
            # suspend): 14da 'MDR1 <- as1_2 shift_left 0', as 4236's and
            # 424e's immediate shifts; INFERENCE, word-scoped
            ('pk_type10_shift', {0x14da}, 'GSET_SHIFT_WORDS'),
            # code_to_predicate's 1b0a 'YR <- #2; MAR2 <- MDR1 - 2' with EM1
            # the COD tag its CNDF 9 tests: the constant is EM2, shared
            # with S2's, as the other shared words; INFERENCE, word-scoped
            ('c2p_const_em2', {0x1b0a}, 'ALU_CONST_EM2_SHARED_WORDS'),
            ('pk_mcf30_end', {0x420c}, 'MCF_30_SR_WORDS'),
            ('pk_pstr_sub1', {0x42f1}, 'SUB_WITH_ONE_WORDS'),
            ('pk_loop_shift', {0x4823}, 'GSET_SHIFT_WORDS'),
            ('pk_id_shift', {0x4235, 0x4236}, 'GSET_SHIFT_WORDS'),
            ('pk_scan_prior', {0x136c}, 'PRIOR_WORDS'),
            ('pk_scan_shift', {0x136d}, 'GSET_SHIFT_WORDS'),
            ('pk_jmpf8', {0x2278}, 'JMPF8_FAMA_WORDS'),
            # add_shoen_resource's body (twelfth milestone item 2; boot/0 122,
            # boot0 1676), each INFERENCE, word-scoped:
            #   15d3 'MDR1 <- MDR1 + YR' CNDF 1 = carry (as 1f6d: the low
            #        resource word + Low, carried into the high word 15d7);
            #   1329 CNDF 7 EM1 03 alf_overflow on 15d7's latch
            #        (ALF_OVF_WORDS, as 2528: the high word overflowed);
            #   15a4 'MDR2 <- MDR2 - MDR1' forms CNDF 1 = carry for 15a5's
            #        'return ?' (J1_CNDF_WORDS + CND1_WORDS: the 64-bit
            #        subtract's borrow).  Without it 15a5 tests 15a3's
            #        CNDF 2 (the amount zero: false) and the high word is
            #        decremented on every call: create_shoen's weight
            #        (0 - wt, a borrow) cannot tell the two apart, the
            #        quota taken here from S's and R13's resource can
            #        (ffffffff - 10000: no borrow).
            #   NOT discriminated: the carry 15d3 and the overflow (one
            #   instance, neither set).
            ('asr_cnd1', {0x15d3}, 'CND1_WORDS'),
            # F4 thirty-third milestone: 1329 SC2F 3 with WRBF set = the pull
            # of the second cell into IR (PULL_WRBF_WORDS, as 16ec), so
            # 1336's opd8 is ^New, the second cell's top byte, not the first
            # cell's y (High).  Support: pimm.py i_add_shoen_resource (w4);
            # PIMOS's shoen manager goes on with A[w4] (ipl:boot/0
            # 191749258, 'put_value A1 := A3'), and with the old reading the
            # next use of the shoen was an atom (illegal_input at 191749268)
            ('asr_pull', {0x1329}, 'PULL_WRBF_WORDS'),
            ('asr_ovf', {0x1329}, 'ALF_OVF_WORDS'),
            ('asr_borrow', {0x15a4}, 'CND1_WORDS'),
            ('asr_borrow', {0x15a4}, 'J1_CNDF_WORDS'),
            # F4 thirty-third milestone (boot/0 199718896, a foster parent's
            # end: the goal count's bit cleared, the ident made an index, the
            # resources handed back, 15c7-15d1): the same readings
            ('fp_end_shift', {0x1573, 0x14ae}, 'GSET_SHIFT_WORDS'),
            ('fp_end_borrow', {0x15ca}, 'CND1_WORDS'),
            # create_shoen with {MinPrio, MaxPrio}, {MinNode, NumNode} (kernel
            # shoen.kl1's execute/9; ipl:boot/0 199992950): 16be MaxPrio -
            # MinPrio, its exception 16bf -> 1736 on a borrow (as 1699 tests
            # the plain form's); 16d0 the priority entry's shift; 16d8 the
            # second node element's tag test (EM1 1), its goto 16dd over the
            # suspension 16d9-16dc, as 16c6's branch to 16cb for the first
            ('cs_two_range', {0x16be}, 'CND1_WORDS'),
            ('cs_two_shift', {0x16d0}, 'GSET_SHIFT_WORDS'),
            ('cs_two_jmpf8', {0x16d8}, 'JMPF8_SETUP_GOTO_WORDS'),
            # suspend at arity 17 and more (200188963, 18): 1c46's shift and
            # 1c49 prior (arity - 10, less one or not: its size class)
            ('otw_ext_long_shift', {0x1c46}, 'GSET_SHIFT_WORDS'),
            ('otw_ext_long_prior', {0x1c49}, 'PRIOR_WORDS'),
            ('otw_ext_long_jr', {0x1c4a}, 'SPECIAL_DST_WORDS'),
            ('otw_ext_long_multiway', {0x1c54}, 'MULTIWAY_JR_WORDS'),
            # (ExcepMask unbound there: 16e2's 'call 0d89' inside 16a9's call)
            ('bb_susp_frame_cs_two', {0x16e3, 0x16aa}, 'END_PENDING_FRAMES'),
            # %supply_resource (4812 -> 1000, the packet add_shoen_resource
            # sent): 101f alf_overflow on 101e's set_alf add (as 1329).
            # (The twelfth milestone wrote 1020's condition as 'EM1 20': a
            # misreading of EM = 2033, whose EM1 (bits 15-10) is 08; EM1 20
            # would be rassy's 'cond interrupt', which pu.FLAG_CONDS names.)
            ('sr_ovf', {0x101f}, 'ALF_OVF_WORDS'),
            # F4 thirteenth milestone: 1020 (JMPF a, the 1033 overflow arm
            # on 101f's COND) forms CNDF 7 EM1 08 = rassy position 8 'cond
            # alf_less_zero' (HELD-SOURCE name) on 101e's set_alf latch, the
            # foster parent's C + 6 + the quota, tested by 1021's 'jump
            # 102d ?' (taken: the stopped goals not resumed).  Read as the
            # exact sum below zero, sign XOR overflow (pu.ALF_LESS_ZERO_WORDS;
            # INFERENCE: the name beside alf_sign, position 1, the sign bit
            # alone).  VPIM f_FPReceiveSupplyResource resumes only when the
            # resource is positive ('> 0' vs '=< 0'), which a 'less or
            # zero' reading ((N xor V) or Z) would fit as well.  Discriminated
            # only as a decided COND that is false (off: STOP 1021): the
            # two instances (ffffffff + 10000, ffff + 10000) have no sign,
            # no overflow and no zero, so sign alone, N xor V and 'less or
            # zero' agree; the taken arm 1021 -> 102d is NOT run.
            ('sr_lz', {0x1020}, 'ALF_LESS_ZERO_WORDS'),
            # F4 fourteenth milestone (owner decision 17): apply 1aa6-1ad4
            # (22:F1, the OURS D-code at 2f1; boot/0 126 Argv VECT0, boot0
            # 1680 Argv VECT4o), each INFERENCE, word-scoped, the reading
            # its twin carries (f4.md "fourteenth milestone" §1):
            #   1ad6 'MAR1 <- tag_to_value(MAR1)' in the size routine
            #        1ad5-1ad8 (the shape of 0b67-0b6e: then 1ad7's >> 1
            #        and 1ad8's 'and 7' give n of VECTn, tag 10h + 2n), and
            #        its CCF f cancel keeps MDR2 (as 24a1 / 248b): MDR2 is
            #        the predicate header 1aab read at code - 2, whose top
            #        byte 1aad takes (the arity) and 1ab5 compares with n.
            #        Discriminated by the arity compare (0 = 0, 4 = 4).  Each
            #        reading off (OBSERVED, INJECT): ref/pu stops on the apply
            #        instruction at 2f1 on both runs (the word left
            #        undecided), the end diff 11 / 5 cells;
            #   1aae / 1ac7 'xr shift_left d' on XR = W1f (pstr), the sign =
            #        bit 18, the form of 4c08 / 4cc5 (GSET_SHIFT_WORDS):
            #        pstr is 0 on both instances, so the amount is NOT
            #        discriminated (any amount gives the same run); off,
            #        ref/pu stops at 2f1 (the shift left undecided);
            #   1ac6 'MAR1 <- as1_2 + const' with an S2 immediate (SC2F 9)
            #        and CNDF 7 EM1 19: the constant is EM2 1, shared with
            #        the immediate (ALU_CONST_EM2_SHARED_WORDS, as 4c70 /
            #        1464): MAR1 := record + 14, where 1acb writes R13 (the
            #        foster parent: the dispatch reads it at cell 14);
            #   19f6 'MDR1 <- tag_to_value(MAR1)' (the argument count for
            #        19f7-19f8, as 1ad6) and its JMPF 8 'goto if' 19f5's
            #        COND (19f5's CNDF c EM1 1e: Argv is a long vector ->
            #        19fb; JMPF8_FAMA_WORDS, as 4419).
            #   NOT run: 1aaf-1ab4 / 1ac8-1aca (pstr bit 18, the event
            #   arms), 1b22 / 1b2a (not a code, the arity mismatch), 19fb
            #   (a long Argv), a vector with its MRB on (30b4 keeps it).
            ('ap_size_ttv', {0x1ad6}, 'TAG_TO_VALUE_WORDS'),
            ('ap_cancel_mdr2', {0x1ad6}, 'CANCEL_KEEP_MDR2_WORDS'),
            ('ap_slit_shift', {0x1aae, 0x1ac7}, 'GSET_SHIFT_WORDS'),
            ('ap_fp_const', {0x1ac6}, 'ALU_CONST_EM2_SHARED_WORDS'),
            ('ap_argc_ttv', {0x19f6}, 'TAG_TO_VALUE_WORDS'),
            ('ap_long_jmpf8', {0x19f6}, 'JMPF8_FAMA_WORDS'),
            # set_marked_value through a REFo to an MHOOKed variable (boot0
            # 1703, past apply): 32bd's JMPF 2 on the tag goes to 32d2, a
            # select d with WRBF clear and EM1 09, the one such word in the
            # census: R(10 | EM1) = R19, as with WRBF set
            # (pu.SEL_D_LOW_R_WORDS, INFERENCE, word-scoped): MAR2 := the
            # cell 32ba pushed on R19, R19 := 32ba's XR (the push undone),
            # 32d4 writes the MHOOK word back and A[y], argv[x] := {REFx,
            # cell}.  Discriminated by the compare (off: STOP 32d2)
            ('smv_mhook_r19', {0x32d2}, 'SEL_D_LOW_R_WORDS'),
            # Owner decision 18 (the runs past 2d2): the F4 scout's `beyond`
            # readings (ref/pu/readme/f4_ahead.md section 5), each INFERENCE,
            # word-scoped:
            #   3364 select d with WRBF clear, EM1 1d, JMPF 6: MAR1 := W1d,
            #        the shoen-record pool (10 : a) refill's saved list head
            #        (LONG_EM1_FREE_W_WORDS, as 3452 / 0e0b).  Discriminated
            #        by the compare (off: STOP 3364 in create_shoen);
            #   2225 (proceed 201's tail) and 1c22 / 1c24 (suspend 1c00):
            #        W1f shift_left by a / d, alu-only event-bit tests with
            #        CNDF 3 (GSET_SHIFT_WORDS, as 21d8-21fb).  NOT
            #        discriminated beyond 'the select is decided': with W1f
            #        = 00100000 bits a and d are clear either way
            ('na_refill_w1d', {0x3364}, 'LONG_EM1_FREE_W_WORDS'),
            ('na_event_shift', {0x2225}, 'GSET_SHIFT_WORDS'),
            ('na_ext_event_shift', {0x2233}, 'GSET_SHIFT_WORDS'),   # 2225's twin past ten arguments; boot/0 192547597
            ('egp_slit_shift', {0x4c92}, 'GSET_SHIFT_WORDS'),       # pstr << d (bit 18, as 4cc5); boot/0 13395143
            # 34be's other bound exits (pu.J1_CNDF_WORDS' note at 34db: CNDF 1
            # on the value, so 390c does not suspend); boot/0 199284081, a
            # VECT3x through a REFo
            ('wv_exit_j1', set(range(0x34c8, 0x34d2)), 'J1_CNDF_WORDS'),
            ('wv_exit_cnd1', set(range(0x34c8, 0x34d2)), 'CND1_NOADD_WORDS'),
            ('na_ext_event_j1', {0x2233}, 'J1_CNDF_WORDS'),         # 2233 packs 2224's end? and 2225's test: 2234 ends on its COND
            ('na_suspend_shift', {0x1c22, 0x1c24}, 'GSET_SHIFT_WORDS'),
            # F4 sixteenth milestone (owner decisions 19-22; ref/pu/readme/
            # f4.md "sixteenth milestone"), each INFERENCE, word-scoped:
            #   the network receive 46eb-4706 (proceed 201 with pstr bit 19,
            #   decision 20's wake): u3e_packet's PACKET_* readings on the
            #   words this route runs (46f1 / 4707 / 4709 carry, 4707's own
            #   CNDF, 46f5 / 21df shift_left, 46fe ADF 3, 4704 a - b - 1);
            ('nr_cnd1', {0x46f1, 0x4707, 0x4709}, 'CND1_WORDS'),
            ('nr_j1', {0x4707}, 'J1_CNDF_WORDS'),
            ('nr_shift', {0x46f5, 0x21df}, 'GSET_SHIFT_WORDS'),
            ('nr_adf3', {0x46fe}, 'ADF3_WORDS'),
            ('nr_sub1', {0x4704}, 'SUB_WITH_ONE_WORDS'),
            #   the SCSI reply arm 6400.. (type 1d), the F4 second scout's
            #   twins (f4_ahead2.md section 3; only the words run: status 3
            #   and message_in 7): 4210 '++ sr' (as 420c), 6403 / 65a9 jr :=
            #   the previous ALU (as 4847), 6404 / 65aa goto base | jr (four
            #   bits, as 1da3; the width NOT discriminated), 65a6 / 65a7
            #   carry (message >= the immediate; only message 0 run);
            ('sc_mcf30', {0x4210}, 'MCF_30_SR_WORDS'),
            ('sc_jr', {0x6403, 0x65a9}, 'SPECIAL_DST_WORDS'),
            ('sc_dispatch', {0x6404, 0x65aa}, 'MULTIWAY_JR_WORDS'),
            ('sc_cnd1', {0x65a6, 0x65a7}, 'CND1_WORDS'),
            #   decision 21's uni_v body: 0e0d select d = W1d (vector_
            #   element's dereference, as 0e0b / 3452 / 3364); 0841
            #   alf_equal on 0802's latch (pu.ALF_EQUAL_WORDS: the two
            #   values equal; get_value 3, 4 on two atoms)
            ('uv_w1d', {0x0e0d}, 'LONG_EM1_FREE_W_WORDS'),
            ('uv_alf_equal', {0x0841}, 'ALF_EQUAL_WORDS'),
            # F4 twenty-second milestone: 34c2, the INTo exit of the freeing
            # dereference 34be-34dd (wait_value 391c's call, boot/0 67963):
            # its own CNDF 1 forms the COND the routine returns (as 34db,
            # pu.J1_CNDF_WORDS), carry of 'W1d <- MDR1' (MDR1 + 0: false),
            # so 391d's branch to the suspension 3a36 is not taken and 391e
            # ends on 391d's equal (CNDF 5)
            ('wv_deref_j1', {0x34c2}, 'J1_CNDF_WORDS'),
            # F4 twenty-third milestone: 502f 'MAR1 <- W1c; MDR1 <- W1d |
            # return' (JMPF 1, CNDF 7 EM1 11 = sw01): its CNDF forms the
            # COND it returns with (J1_CNDF_WORDS, as 34c2 / 34db / 6669;
            # INFERENCE, word-scoped).  sw01 is reset at 5022 (MCF EM1 04)
            # and set at 5031 (MCF EM1 0c) only for a VECTx (the shared
            # vector), so the callers' conditional jumps after the vector
            # walk 501a-502f test V's MRB: vector_element 5012 -> 5018 (the
            # element marked, 3df6), set_vector_element 500a / 5032.
            # Without it they tested a COND left by an earlier word (boot/0
            # 556677: a VECTo took 5032's branch to 5034, and 557189 handed
            # an element of a VECTx out unmarked, a use-after-free at
            # 568367).  Discriminated at 556677
            ('sve_walk_j1', {0x502f}, 'J1_CNDF_WORDS'),
            # 502b, the same walk's other return (an element found in a
            # difference, 5026-502a), with 502f's CNDF and EM1 (sw01): F4
            # thirty-third milestone, boot/0 199510691 / 199510708.  Without
            # it the caller tested 4d71's COND (is the element a pointer)
            ('sve_diff_walk_j1', {0x502b}, 'J1_CNDF_WORDS'),
            # F4 twenty-third milestone: 34a1 (read_variable; JMPF 8, EM3 b,
            # CNDF 7 EM1 2d the dereference set-up) read as rassy's arm 8,
            # 'goto short if cond' (as JMPF8_CTS_WORDS' 32b8 / 32bc / 610b):
            # 34a0's CNDF 7 EM1 28 (em1_28_s1_mrb: R02's MRB, the structure
            # read shared) takes it to 34a1 - 5 = 349c, the REFx row (follow
            # without freeing, the MRB put on), the tension pu.py records
            # ('34a1 (jmpf8_setup) still falls through').  INFERENCE,
            # word-scoped
            ('rv_shared_jmpf8', {0x34a1}, 'JMPF8_SETUP_GOTO_WORDS'),
            ('wv_deref_cnd1', {0x34c2}, 'CND1_WORDS'),
            # F4 twenty-fourth milestone: new_module (1eb3; boot/0 754232):
            # 1ed6 'XR <- MDR2 sub_with_one MDR1' = a - b - 1 (as 544d,
            # family (D)'s reading): the module's CDESC count (n - 1, 1ed5's
            # low 24 bits) less its cell 1 less one.  INFERENCE, word-scoped
            ('nm_sub1', {0x1ed6}, 'SUB_WITH_ONE_WORDS'),
            # 1ed7 'alu <- XR - YR' CNDF 1 = carry (a >= b, CND1_WORDS): the
            # code length against 1ed4's 1000 (rassy's SC2F b immediate),
            # its JMPF b calling the trap 6c22 when it is not below
            ('nm_cnd1', {0x1ed7}, 'CND1_WORDS'),
            # 1edc-1ede: CCF 0e / 1f, rassy's set_misc_command / exec_misc_write,
            # read as per-line commands to the misc unit with no memory
            # effect (pu.MISC_NOP_WORDS, INFERENCE: the stride 4)
            ('nm_misc', {0x1edc, 0x1edd, 0x1ede}, 'MISC_NOP_WORDS'),
            # F4 twenty-fifth milestone: 0dcc, 0d90's tag-case row for a
            # VECT4o reached through a REFo (set_vector_element's V, boot/0
            # 1430352), the same word as 0dcb / 0dcf / 0dd0 (MDR2 := R19, R19
            # := {VECT1o, MAR1}, CCF f cancel): MAR2 kept, so 0d95 returns
            # the vector (as F3 family (B)'s FAMB_CANCEL_WORDS).  INFERENCE,
            # word-scoped
            ('sve_cancel_v4', {0x0dcc}, 'CANCEL_KEEP_MAR2_WORDS'),
            # ... and the VECT1o row (boot/0 199287286)
            ('sve_cancel_v1', {0x0dc9}, 'CANCEL_KEEP_MAR2_WORDS'),
            # F4 twenty-seventh milestone (owner decision 35, the twenty-
            # sixth's section 5 rival 1): 0d94, the operand walk's JMPF 3
            # (base 0dc0, 0d90's word less MCF EM1 03 reset_sw00), on a
            # chain of two REFo.  The set-up is HELD: the trace 0d90 0dc0
            # 0d93 0d94, and 0dc0 is CNDF 7 EM1 35, case_tag_setup mdr2 2
            # (rassy, HELD-SOURCE; 0d8f's own set-up for 0d90) on MDR2 =
            # the cell 0d90 read; 0d93 (JMPF 0, CNDF 0) forms none.  So 0d94
            # cases on the tag of the cell the walk last read, as 0d90 does,
            # through the TDAR held across 0d93 (TDAR_HELD_WORDS, as 354a's
            # 3548 / 3549).  INFERENCE, word-scoped
            ('sve_chain2_tdar_held', {0x0d94}, 'TDAR_HELD_WORDS'),
            # 0d93 'MAR1 <- W1d; W0d <- MAR1; [MAR1] <- MDR1' (TGIF 3, EM2
            # 12 = VECT1o): the free of the middle cell; the stamp goes on
            # the ALU's value (the old MAR1, the freed cell, as R19's new
            # head {VECT1o, cell}, 0dc2's stamp) and NOT on the S1 value
            # (MAR1 := W1d = the second REFo as read), as 3346's
            # (TGIF3_S1_PLAIN_WORDS).  0dd9 'opd9 <- MAR1' makes it the
            # suspended goal's V: {REFo, the variable} as for one REFo; the
            # stamp would hand the goal a VECT1o.  INFERENCE, word-scoped
            ('sve_chain2_s1_plain', {0x0d93}, 'TGIF3_S1_PLAIN_WORDS'),
            # 3457 'MAR1 <- select d; R19 <- XR' (WRBF clear, EM1 1c, JMPF 3
            # case_branch, page-relative: EM1 not the target's), the 3440
            # table's row after 3456 'MDR2, W1c <- MDR1': select d = W1c,
            # the word 3456 just wrote (as 3452 / 3443 read W1d).
            # read_variable through a REFo to a REFx (ipl:boot/0
            # 13474825).  INFERENCE, word-scoped
            ('rv_refo_refx_w1c', {0x3457}, 'LONG_EM1_FREE_W_WORDS'),
            # 1c3d 'MDR1 <- R0c (++ rfar); -- lc; return' (JMPF 1, EM bit 3
            # clear: a return, CNDF 6 not an address) forms 'cond lc_one' on
            # lc as it stood (= W1a, the extension's size less one), which
            # 1c30's first pass ('goto 1c30 if not cond') tests (J1_CNDF_
            # WORDS, as new_vector's 1ef6 / 1ef8).  Without it 1c30 tests
            # the allocator's list-end COND (332e, false) and runs on: for
            # arity 12 (W1a 1, lc 0 at 1c30) it never ends (boot/0
            # 13475689, the read of A12 never set).  With it the copy is
            # W1a + 1 cells for arity 12 and 13 alike (13: as before).
            # INFERENCE, word-scoped
            ('otw_ext_lc_j1', {0x1c3d}, 'J1_CNDF_WORDS'))
# F4 sixteenth milestone: entry-scoped S-stage rules (setup.py, INFERENCE,
# inert outside F4): name -> (setup set, the entry)
F4_SETUP = {'gv_odsf2_mar1': ('S_MAR1_ODSF2_ENTRIES', 'get_value'),
            'wat_direct_mrb': ('S_DIRECT_MRB_ODPF4_ENTRIES', 'wait_atom'),       # 199501798, a LISTx
            'wint_direct_mrb': ('S_DIRECT_MRB_ODPF4_ENTRIES', 'wait_integer'),   # 199411270, a LISTx
            'gbv_direct_mrb': ('S_DIRECT_MRB_ODPF4_ENTRIES', 'get_bound_value'),  # 199293709
            'gbv_odpf4_other': ('S_OTHER_ODPF4_ENTRIES', 'get_bound_value'),
            'wat_odpf4_other': ('S_OTHER_ODPF4_ENTRIES', 'wait_atom'),    # 199294950, a LISTo held directly
            'wint_odpf4_other': ('S_OTHER_ODPF4_ENTRIES', 'wait_integer'),    # 199757931, an ATOM held directly
            'gat_odpf4_other': ('S_OTHER_ODPF4_ENTRIES', 'get_atom'),    # 199126059, the atom held directly
            # F4 twenty-ninth milestone: wait_value's ODPF 6 ODSF 2 entry
            # (38d2) on an operand held directly, MAR1 := its value field,
            # as get_value's (boot/0 21850822, two unequal ATOMo held
            # directly: 3900 XR := MAR1, the fail exit)
            'wv_odsf2_mar1': ('S_MAR1_ODSF2_ENTRIES', 'wait_value'),
            # F4 seventeenth milestone (decision 23): put_reused_structure's
            # own row on a VECTo held directly, MAR1 := its address
            # (setup.S_MAR1_ODPF3_ENTRIES; boot/0 instruction 2986)
            'prs_odsf1_mar1': ('S_MAR1_ODPF3_ENTRIES', 'put_reused_structure'),
            # F4 twenty-first milestone (owner decision 31): an ODPF 2
            # entry whose operand's dereference ends at an unbound variable
            # starts at its unbound row, entry | 4 = 'call 0d87'
            # (setup.ODPF2_UNBOUND_ROW, INFERENCE): each (kind, x as held,
            # the end) met on ipl:boot/0
            'odpf2_unbound_add_refx': ('ODPF2_UNBOUND', ('b_add', 0x07, 0x08)),       # 5131
            'odpf2_unbound_mul_hookx': ('ODPF2_UNBOUND', ('b_multiply', 0x07, 0x0b)),  # 5138
            'odpf2_unbound_add_refo': ('ODPF2_UNBOUND', ('b_add', 0x06, 0x08)),       # 5140
            'odpf2_unbound_mul_refx': ('ODPF2_UNBOUND', ('b_multiply', 0x07, 0x08)),  # 72596 (F4 twenty-second)
            'odpf2_unbound_and_refo': ('ODPF2_UNBOUND', ('b_and', 0x06, 0x08)),       # 556199 (F4 twenty-third)
            'odpf2_unbound_or_refo': ('ODPF2_UNBOUND', ('b_or', 0x06, 0x08)),         # 556206 (F4 twenty-third)
            'odpf2_unbound_and_refx': ('ODPF2_UNBOUND', ('b_and', 0x07, 0x08)),       # 556208 (F4 twenty-third)
            'odpf2_unbound_mul_refo': ('ODPF2_UNBOUND', ('b_multiply', 0x06, 0x08)),  # 562452 (F4 twenty-third)
            'odpf2_unbound_shl_refx': ('ODPF2_UNBOUND', ('b_shift_left', 0x07, 0x08)),  # 760052 (F4 twenty-fifth)
            'odpf2_unbound_shr_refo': ('ODPF2_UNBOUND', ('b_shift_right', 0x06, 0x08)),  # 760056 (F4 twenty-fifth)
            'odpf2_unbound_shl_hookx': ('ODPF2_UNBOUND', ('b_shift_left', 0x07, 0x0b)),  # 760078 (F4 twenty-fifth)
            'odpf2_unbound_sub_refx': ('ODPF2_UNBOUND', ('b_subtract', 0x07, 0x08)),  # 199418388 (F4 thirty-third)
            'odpf2_unbound_mod_refo': ('ODPF2_UNBOUND', ('b_modulo', 0x06, 0x08)),    # 199481998 (F4 thirty-third)
            'odpf2_unbound_sub_hookx': ('ODPF2_UNBOUND', ('b_subtract', 0x07, 0x0b)),  # 15191589 (F4 twenty-eighth)
            # wait_integer on a REFx to an INTx, row 1 (5229;
            # setup.S_MATCH_MRB_ODPF4, INFERENCE)
            # a packed guard entry runs its own branch (199878605, 199878607)
            # hash_on_constant through a REF (199977653): the S stage's
            # dereference, as switch_on_constant's and pimm.py's g_word
            'hoc_deref': ('X_TDAR_DEREF', 'hash_on_constant'),
            'module_at_entry': ('S_OTHER_AT_ENTRY', 'module'),
            'watom_mrb_match': ('S_MATCH_MRB_ODPF4', 'wait_atom'),    # 199879941, a REFx to an ATOMx
            'code_at_entry': ('S_OTHER_AT_ENTRY', 'code'),
            'wint_chain_match': ('S_CHAIN_MATCH_ODPF4', 'wait_integer'),
            'watom_chain_match': ('S_CHAIN_MATCH_ODPF4', 'wait_atom'),       # 199504818
            'wint_mrb_match': ('S_MATCH_MRB_ODPF4', 'wait_integer'),
            # F4 twenty-second milestone (owner decision 32): put_marked_value
            # (ODPF 0, immediate REFo) on a REFx starts at the other row,
            # entry | 4 (setup.ODPF0_REFX_ROW, INFERENCE): each (kind, A[y]
            # as held, the end) met on ipl:boot/0
            'odpf0_refx_hooko': ('ODPF0_REFX', ('put_marked_value', 0x07, 0x0a)),   # 66757
            'odpf0_refx_undf': ('ODPF0_REFX', ('put_marked_value', 0x07, 0x08)),    # 68715
            # F4 twenty-fifth: a REFx to a HOOKx (the variable b_shift_left's
            # suspended goal hooks; column 5's row as HOOKo's)
            'odpf0_refx_hookx': ('ODPF0_REFX', ('put_marked_value', 0x07, 0x0b)),   # 760077
            # write_marked_value (3238, the same ODPF 0 / TDPF 2 nano-code;
            # 323c -> 3241 -> 323d / 323e -> 3252 / 3257)
            'odpf0_refx_wmv_undf': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x08)),   # 72418
            # F4 twenty-seventh: write_marked_value on a REFx to a HOOKx
            # (read_variable's {REFx, the variable} handed on; HOOKx's row
            # as put_marked_value's)
            'odpf0_refx_wmv_hookx': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x0b)),   # 13475096
            # F4 twenty-eighth milestone: write_marked_value on a REFx to a
            # HOOKo (boot/0 15260231; decision 32's row, as the others)
            'odpf0_refx_wmv_hooko': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x0a)),   # 15260231
            # F4 thirty-third milestone: write_marked_value on a REFx to an
            # ATOMx (decision 32's row, as the others)
            'odpf0_refx_wmv_atomo': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x02)),   # 199499708
            'odpf0_refx_listx': ('ODPF0_REFX', ('put_marked_value', 0x07, 0x05)),   # 199501791
            'odpf0_refx_mhook': ('ODPF0_REFX', ('put_marked_value', 0x07, 0x0c)),   # 199514019
            'odpf0_refx_strgx': ('ODPF0_REFX', ('put_marked_value', 0x07, 0x0f)),   # 199883660
            'odpf0_refx_wmv_strgx': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x0f)),   # 199994109
            'odpf0_refx_wmv_code': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x26)),   # 199331784
            'odpf0_refx_wmv_intx': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x01)),   # 199284979
            'odpf0_refx_wmv_mhook': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x0c)),   # 199297002
            'odpf0_refx_wmv_atomx': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x03)),   # 191143119
            # MC-F4 (2026-12-30): write_marked_value on a REFx to an INTo
            # (decision 32's row, as the others; the sweep's MC-F4-4 row,
            # 43 MODEL-STARTED segments, the first at census 3660)
            'odpf0_refx_wmv_into': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x00)),   # seg 3660
            # and put_marked_value on a REFx to an INTo (f4_arms pmv_refx_into's
            # triple, SYNTHETIC since the twenty-second milestone; the sweep's
            # put_marked_value row, 11 segments, the first at census 242023)
            'odpf0_refx_into': ('ODPF0_REFX', ('put_marked_value', 0x07, 0x00)),   # seg 242023
            # write_marked_value on a REFx to an MRB-off pointer: a LISTo and a
            # VECT3o (the sweep's census 200500310, 200664795; f4_arms
            # wmv_refx_listo / wmv_refx_vect3o) and a CODx (200646000)
            'odpf0_refx_wmv_listo': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x04)),
            'odpf0_refx_wmv_vect3o': ('ODPF0_REFX', ('write_marked_value', 0x07, 0x16)),
            # an operand held directly, MRB off: MRP false (setup.S_OTHER_ROW_MRP;
            # switch_on_non_atom on a VECT2o, 68014)
            'sona_direct_mrp': ('S_OTHER_ROW_MRP', 'switch_on_non_atom'),
            'sonl_direct_mrp': ('S_OTHER_ROW_MRP', 'switch_on_non_list'),       # 68434
            'soni_direct_mrp': ('S_OTHER_ROW_MRP', 'switch_on_non_integer')}    # 72398
# set-up forms F4 adds (applied with the readings, not in setup.FORMS):
#   string_operation (None, None): its nano-code is all zero but EMO2 21
#   (no S-stage operand, as scsi_init's); OURS, with support: 5400 / 5405
#   call 0d87 / 0d88, which load the operands themselves.
#   enqueue_goal_to_processor ('label', None): its nano-code (DFF 1, ODPF
#   1, OS1F 4, EMO1 3, ODSF 3) is enqueue_goal's but ODSF / EMO1, so the
#   label in MDR1 (INFERENCE as enqueue_goal's; support: 4c67 keeps the
#   S-stage MDR1 in R0d, the record's code cell later); ODSF 3: MAR1 :=
#   R(10 | EMO1) = R13, the foster parent (F4 thirty-third milestone;
#   INFERENCE as ENQ_HEAD's 2, ODSF 3 = MAR1 as LABEL_ODSF_MAR's).
#   Support: 4c69 reads MAR1 (+ 0f), and 4cab, the arm that dereferences
#   N and returns to 4c69, reloads 'MAR1 <- R13' itself.  [R13 + f] =
#   {INT, base << 16 | count}: 4c6e adds the base to N, 4c6f compares with
#   peno, 4c75 the count.  It was left unloaded (OURS) until boot/0
#   191749026, where the previous instruction's MAR1 (a goal record) gave a
#   base of e000 and the stop 4c75.
# FINDINGs the counted run follows (pimf.FOLLOW_WORDS; f4.md "FINDINGs"):
#   gi_mrb_reg  get_integer binding a variable reached through an MRB-on
#               pointer writes {INTx, c16} (3844-3845, row 1; family (G)'s
#               GI_F, synth_data.KNOWN_UNEQUAL).  PDSS agrees (SetAll(..,
#               Mrbof(reg))); VPIM gives INTo (s_TurnMRBoffIfAtomic).  Met
#               at a reached shape: boot0 instruction 177 (A3 a REFx).
#   me_atom     (F4 sixteenth milestone) mark_element on an atom held MRB
#               off writes it back unmarked (3df6-3e02; family (G)'s ME_F).
#               Met at boot/0 instruction 2743 (the uni_v body).
F4_FOLLOW = ('gi_mrb_reg', 'me_atom')
F4_FORMS = {'string_operation': (None, None), 'enqueue_goal_to_processor': ('label', None),
            'put_vector': ('c16', None),
            # F4 eighth milestone: create_shoen (None, None), as scsi_command's
            # r7 form (synth_scsi FAMD2_FORMS): 1694 / 1697 / 169b call 0d87 /
            # 0d88 / 0d89, which load MinPrio, MaxPrio, ExcepMask themselves,
            # and 16ec pulls the second cell; INFERENCE
            'create_shoen': (None, None),
            # F4 fourteenth milestone: apply (None, None): its nano-code is
            # all zero but EMO2 6 (as raise's); 1aa7 / 1aa8 call 0d87 / 0d88,
            # which load Code (A[x]) and Argv (A[y]) themselves; INFERENCE
            'apply': (None, None),
            # supply_atom_number (None, None): u3e_atom.FORM's (OURS, as
            # new_atom's: 1e5c / 1e5f call 0d87 / 0d88, which load A[x] /
            # A[y] themselves)
            'supply_atom_number': (None, None),
            # F4 twenty-fourth milestone: new_module (None, None): its
            # nano-code (decode 2d6) is new_vector's (ACF 0, DFF 2, ODPF 0,
            # EMO2 7), and 1eb3 calls 0d87, which loads A[x] itself;
            # INFERENCE, as new_vector's form.  Injection 'new_module_form_off'
            'new_module': (None, None)}


# F4 eleventh milestone ('ss_v2t' -> pu.VALUE_TO_TAG_WORDS): value_to_tag on XR (start_shoen's PE loop 147d /
# 147f 'XR <- value_to_tag(XR)', ALF 2 EM2 10, AS1F 1): synth_code's
# reading of 1ead (the result's tag := the AS1 input's value & ff, its value
# AS1's; HELD-SOURCE name, INFERENCE width) on the one-operand form with XR
# in, word-scoped.  The pair 147d-147e / 147f-1480 stashes R02's and R03's
# loop state in a tag across the call 1485 (147e / 1480 'pass_as2' keep
# MDR2's value under the new tag) and 1483 / 1484 take them back with
# tag_to_value (TAG_TO_VALUE_WORDS): the round trip is what the run
# discriminates (R03, R02 after the call), not the value half.
def apply_f4():
    # owner decision 18's run: the packet arm's proceed at boot/0 2082 runs
    # 2715 held words (a resource exchange of several packets), past the
    # 2000-word default: a run limit, not a reading
    U3.STEP_LIMIT.setdefault('proceed', 8000)
    # F4 twenty-second milestone: getb's second data_in (7956 bytes, boot/0
    # 66893) copies 1989 words in 644c / 644d: a run limit, not a reading
    U3.STEP_LIMIT['proceed'] = max(U3.STEP_LIMIT['proceed'], 20000)
    # F4 sixteenth milestone: new_string of 4097 cells (the SCSI driver's
    # buffer) runs 4178 held words: a run limit, not a reading
    U3.STEP_LIMIT.setdefault('new_string', 20000)
    U3.STEP_LIMIT.setdefault('otherwise', 20000)    # (the packets handled on its way: 199342871)
    for _k in ('suspend', 'get_value', 'get_bound_value', 'get_nil', 'get_list', 'execute',
               'execute_external', 'enqueue_goal', 'set_vector_element', 'raise'):
        U3.STEP_LIMIT.setdefault(_k, 20000)         # (long merger lists, wakes, packets)
    # F4 nineteenth milestone: string_operation's f_CopyStringMRB copy of a
    # 4001-cell string (f4_segments start 2000) runs past 2000 held words:
    # a run limit, not a reading
    U3.STEP_LIMIT.setdefault('string_operation', 40000)
    # F4 twenty-first milestone: scsi_command's copy of an MRB-on string
    # (6109-6110, segments 1282 / 2000, the 4001-cell buffer): two held
    # words a cell; a run limit, not a reading
    U3.STEP_LIMIT.setdefault('scsi_command', 40000)
    if 'ss_v2t' not in F4_OFF:
        PU.VALUE_TO_TAG_WORDS.update({0x147d, 0x147f})
    # F4 twenty-third milestone: synth_code's 1ead (new_instruction's
    # value_to_tag on MDR1, its own _alf2 wrapper under apply_families) in
    # pu.py's set too, so the Bluespec PU's mirror (wValueToTag) has it:
    # segment 516267 now reaches new_instruction (the lockstep's f4_seg.21)
    PU.VALUE_TO_TAG_WORDS.add(0x1ead)
    for name, words, tgt in (('shift', F4_SHIFT_WORDS, PU.GSET_SHIFT_WORDS),
                             ('prior', F4_PRIOR_WORDS, PU.PRIOR_WORDS),
                             ('jr', F4_JR_WORDS, PU.SPECIAL_DST_WORDS),
                             ('multiway', F4_MULTIWAY_WORDS, PU.MULTIWAY_JR_WORDS)):
        if name not in F4_OFF:
            tgt.update(words)
    for name, words, tgt in F4_STROP:
        if name not in F4_OFF:
            getattr(PU, tgt).update(words)
    for name, (tgt, entry) in F4_SETUP.items():
        if name not in F4_OFF:
            getattr(SU, tgt).add(entry)
    for k, v in F4_FORMS.items():
        if k not in F4_OFF:
            SU.FORMS.setdefault(k, v)
    if 'enqueue_goal_to_processor' not in F4_OFF:
        if TOPROC_STALE[0]:
            SU.ENQ_HEAD_STALE.add(3)
        else:
            SU.ENQ_HEAD[3] = 'MAR1'
    if 'psc_cond' not in F4_OFF:        # thirty-third milestone: 31db's end? (INFERENCE)
        SU.LABEL_CELL_COND = True
    for k in F4_FOLLOW:
        if k not in F4_OFF:
            pimf.FOLLOW_WORDS.add(k)
    # F4 fifth milestone: the s_tag forms' MAR2 and set_marked_value's other
    # tags (setup.S_TAG_MAR2, setup.ODPF7_TAGS_F5; INFERENCE, inert outside F4)
    if 's_tag_mar2' not in F4_OFF:
        SU.S_TAG_MAR2 = True
    if 'smv_tags5' not in F4_OFF:
        SU.ODPF7_TAGS_RUN.update(SU.ODPF7_TAGS_F5)


def start_pu():
    """ref/pu's PU after the held boot, as u3e_ipl's pinned run makes it"""
    got = {}
    orig = SU.setup

    def grab(pu, name):
        got['p'] = pu
        raise _Got()
    import contextlib
    import io
    SU.setup = grab
    U3.PARAM_OURS[u3e_ipl.VECTOR_LIMIT_N] = u3e_ipl.VECTOR_LIMIT[0]
    for k, v in zip(u3e_ipl.ATOM_SUPPLY_N, u3e_ipl.ATOM_SUPPLY):
        U3.PARAM_OURS[k] = v
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            U3.run(False, prog='ipl')
    except _Got:
        pass
    finally:
        SU.setup = orig
        U3.PARAM_OURS.pop(u3e_ipl.VECTOR_LIMIT_N, None)
        for k in u3e_ipl.ATOM_SUPPLY_N:
            U3.PARAM_OURS.pop(k, None)
    if 'p' not in got:
        raise SystemExit('f4_count: u3e\'s boot did not reach its first set-up')
    return got['p']


# peno (10 : 0) = PE 0's number, laid as the held CSP's initialize writes
# it (psi/csp_after_start.pe0_param_words, pinned by
# psi/test_csp_after_start.py test_init; as u3e_packet.py lays it).  The
# u3e state lacks it (u3e stops before the CSP's network set-up).  Laid
# since 2026-12-31 as part of the held initialize's whole image
# (init_words(); the boot row closed); this is its mask.  First reader
# on boot0: enqueue_goal_to_processor's 4c6c (instruction 83), which
# compares the target processor with it.  Injection 'peno_unlaid'.
NO_PENO = [False]


def peno_words():
    sys.path.insert(0, os.path.join(PIM, 'psi'))
    import csp_after_start as A
    return A.pe0_param_words()


# pecx / pecy (plain cells a4 / a5), the mesh's width and height, laid as
# the held CSP's initialize writes them ({INT, 1} each: csp_after_start
# INIT_PECXY, pinned by check_init; laid in init_words()'s image since
# 2026-12-31, this is its mask).
# The u3e state lacks them.  First reader on the route: current_processor
# 1db0 (A[y], A[z] := pecx, pecy; family_h.md), and scsi_where's PMPF-clear
# arm.  F4 eighth milestone; injection 'pecxy_unlaid'.
NO_PECXY = [False]


def pecxy_words():
    sys.path.insert(0, os.path.join(PIM, 'psi'))
    import csp_after_start as A
    return dict(A.INIT_PECXY)


# The SCSI command-record pool (F4 eighth milestone).  START's 2062 jumps to
# 6323, which calls the held pool init 6342 (synth_scsi.POOL_INIT,
# family_d.md "cmdrecn / screcb"): (10 : 50) .. (10 : 63) cleared, then
# cmdrecn (d2 = 5) records of 1030h from screcb (d3 = a0015c00) on (10 : 5d),
# and the d4 / d5 lists.  u3e's boot stops START at 2062 (u3_goals
# START_CLEARS_END), so the pool was never built and scsi_command's pop at
# 61fd read (10 : 5d) unwritten (the seventh milestone's "device" stop was
# this).  Laid here by running the held words 6342 on the boot state, after
# apply_families (synth_scsi's decisions: 3347 W1d) and before boot0 (it
# must precede scsi_init, which writes (10 : 61) / (10 : 63)).
#   HELD         the words 6342-6366 and d2 / d3 (the held CSP initialize
#                writes the same values as u3e's PARAMS: initcmp, f4.md)
#   OURS         d4 = d5 = {INT, 0} (synth_scsi.POOL_D4_D5: neither the
#                CSP's table nor PIMM.PARAM names them, and the held
#                initialize does not write them); running 6342 directly
#                rather than 6323's test of (10 : 64) (INFERENCE: START's
#                2062 path, not run whole)
# Injection 'scsi_pool_unbuilt'.  Rows in boot_assumptions.md.
# (10 : 9) = [a0000009] := {INT, 0}, as u3e_packet's event_arm_c9 lays it
# (CELL9_VALUE: OURS, cleared memory; no held writer, u3e_packet's CELL9
# note).  F4 twelfth milestone: the packet event arm's 4833 reads it and
# 4837 adds one per packet.  A boot_assumptions row (the u3e_packet row's
# path extended to F4).  Injection 'cell9_unlaid'.
CELL9 = 0xa0000009
CELL9_VALUE = (pimm.INT, 0)
NO_CELL9 = [False]
# F4 twenty-fourth milestone (owner decision 33): ECR cell 10 (area 5's
# 'Extended Control Registers (constant area)', PIMM.PARAM, PRINTED) :=
# {INT, 1800}, the value the held cold start writes (200e calls 2038;
# 203c loads MAR2 := 10 (S1 select 5, the EM1 immediate) and MDR2 := 1800
# (SC2F b, rassy's immediate (1 << 4 | 8) ror 8), and the CCF 1b words
# 203a-203d write each loaded pair once, the last at 203d).  The other
# held writer, 2a16-2a17 (decode 2a0e), writes 1000.  Both have bit 0
# clear, the only bit read on the route (219e-219f, proceed's run-out
# arm: bit 0 set would set pstr bit 19 at 21a1).  Value DERIVED from the
# held words, its timing (CCF 1b writes the pair loaded before it)
# INFERENCE; u3e's boot does not run the cold start (it enters START at
# 209f).  First reader: 219e, ipl:boot/0 660895.  Only bit 0 is
# discriminated (injections 'ecr10_unlaid', 'ecr10_bit0').  A
# boot_assumptions row.
ECR10 = 0x10
# F4 thirty-third milestone: bit 11 (800) is now read too, by system_timer
# (2156, ipl:boot/0 199287402): when set, 2158-2159 write 800 back to cell 10
# (CCF 1b) and one more than [3a] to [3a].  A bit answered by writing it
# back is a flag cleared by writing 1, so the cold start's 1800 is the
# clearing of flags 11 and 12, not the value read later (INFERENCE).  Read
# as 1000: bit 11 clear, the rest as decision 33 laid it (1000 is also what
# the other held writer, 2a16-2a17, writes).  This changes the literal value
# of decision 33: recorded for the owner.  Injection 'ecr10_bit11' (1800)
ECR10_VALUE = (pimm.INT, 0x1000)
NO_ECR10 = [False]
# F4 thirty-third milestone: ECR cell 3a, the hardware timer system_timer
# reads (2152-2160, first on ipl:boot/0 at 199287402; 215a-215d read it
# until two reads agree): it counts down, X2 := 0 - [3a], and X1 := the
# main memory cell 3a (pu.TIMER_HIGH_WORDS), the upper half.  No held source
# gives the rate.  OURS: both start at 0 (the cold start's 203b-203c write
# -1 to [3a], one tick; u3e's boot does not run it) and the timer stands
# still while instructions run; it moves on to an alarm's time when the
# machine waits for one (fire_alarm), as pimm.py's alarm_skip.  pimm.py's
# own clock also counts instructions, at an OURS rate.  What the timer
# should read is an owner decision.  Injections 'ecr3a_unlaid', 'ecr3a_one'
ECR3A = 0x3a
ECR3A_VALUE = [(pimm.INT, 0)]
NO_ECR3A = [False]
NO_POOL = [False]
POOL_RUN = [None]
POOL_INIT = 0x6342
POOL_D4_D5 = (pimm.INT, 0)


def build_pool(p):
    """the held pool init on a copy of the boot state; only its memory
    writes are kept, so the u3e boot's registers, W file and latches stay as
    pinned (in START's order 6323 runs before 209f-20c0 and 20e7, which set
    the registers afresh: OURS, the order not run whole) -> held words run"""
    import copy
    for a in (0xd4, 0xd5):
        assert a not in p.mem, 'the u3e state already holds %x' % a
        p.mem[a] = POOL_D4_D5
    q = copy.deepcopy(p)
    n = q.call(POOL_INIT, limit=4000)
    for a, v in q.mem.items():
        if p.mem.get(a) != v:
            p.mem[a] = v
    return n


# The network table (F4 ninth milestone, decision 13 "Held path"): [a1]
# pmp_ncab := 30000004, [a2] pmp_ncas := 1800 and the two entries
# 30000000-30000007 (PE -1's, the host's: start 30000008, limit 30001808,
# write / read pointers 30000008; PE 0's: 30001808, 30003008, 30001808,
# 30001808) [a2 is already u3e's PARAMS' 1800], as the held CSP initialize (csp_sys_init init_reg/3) writes
# them: psi/csp_after_start.NET_INIT, pinned by check_deliver ('init's
# network words').  HELD values, laid in init_words()'s image since
# 2026-12-31 (this is its mask; u3e's start lacks them);
# the physical alias of a1 / a2 / area 3 onto PE 0's words INFERENCE (as
# u3e_packet.py's probes).  First reader on boot0: scsi_command's packet
# builder 46be ([a1]) at instruction 377, which writes the FEP command's two
# packets at the host entry's write pointer.  Injection 'net_unlaid'.
NO_NET = [False]


def net_words():
    sys.path.insert(0, os.path.join(PIM, 'psi'))
    import csp_after_start as A
    return {a: (0, v) for a, v in A.NET_INIT.items()}


# The held CSP initialize's whole image (boot row closure, 2026-12-31;
# ref/pu/readme/f4.md "The boot rows from the held initialize"): the 89
# words psi/csp_after_start.py's run_init() observes the held pimmcsp
# initialize write (csp_sys_init syspara_init / init_reg and the pseudo
# netinit, run on psi/kl0.py; INIT_IMAGE, pinned by check_init), laid as
# the start's base.  The held boot order is boot.init's clear, init, impl,
# the patch step, ipl, start: the image is older than every u3e word, so a
# cell u3e's state holds keeps u3e's word (equal, or the ipl's later write:
# INIT_LATER).  It replaces the rows peno, pecx / pecy, pmp_pes and the
# network table, each of which laid a part of it (OURS placement of HELD
# values).  The masks keep the old injections: NO_PENO drops peno,
# NO_PECXY pecx / pecy, NO_NET the network table.  The 39 words no row laid
# before (a3, a6, a7, (10 : 1), (10 : 40-42), (10 : 48), (10 : 70-76),
# (10 : 80-97)) are NOT discriminated: no pinned run reads them (ref/pu
# stops on a read of a cell never written, and boot/0 ran to Shell>> without
# them; two pimf arm-off injections now DIFF at a wrong write to (10 : 1)
# instead of stopping in pimf: re-pinned, f4.md).
INIT_LATER = (0xa0000049, 0xa000004a, 0xa000004b)


def init_words():
    sys.path.insert(0, os.path.join(PIM, 'psi'))
    import csp_after_start as A
    assert tuple(A.INIT_LATER_WRITTEN) == INIT_LATER
    w = A.init_image_words()
    drop = set()
    if NO_PENO[0]:
        drop |= set(peno_words())
    if NO_PECXY[0]:
        drop |= set(pecxy_words())
    if NO_NET[0]:
        drop |= set(net_words())
    return {a: v for a, v in w.items() if a not in drop}


# Code 210 (owner decision 11, 2026-12-09; ref/pu/readme/boot_assumptions.md):
# the merger's vector / out_input goal is {COD, 210} (3d6d's immediate) and
# no held source gives what lies at 210, so pimm.py's $merger_unify code is
# laid there, OURS: get_value 0, 1; proceed (asm/pimm_stubs.py).  First
# consumer: the goal boot0's instruction 257 enqueues (dispatched at 210).
# Injection 'code210_unlaid'.
NO_CODE210 = [False]
CODE210 = 0x210


def code210_words():
    sys.path.insert(0, os.path.join(PIM, 'asm'))
    import pimm_stubs as PS
    return {CODE210: (PS.GET_VALUE[0], PS.GET_VALUE[1] << 24 | 0 << 16 | 1 << 8),
            CODE210 + 1: (PS.PROCEED[0], PS.PROCEED[1] << 24)}


# Decision 12 (owner, 2026-12-09, "search, then OURS"): the D-code table
# cell 3f1 := {COD, 2f1}.  4eef-4ef4 read [300 + index] (4ef0's immediate
# 300, u3e_blttbl's 'dcode_table'); raise (19ef) and create_shoen (1761)
# both pass index f1, the CSP's blttbl name 2f1 'apply' (pimmcsp
# csp_kl1_blt_table, HELD-SOURCE): the goal record each makes is VPIM's
# D-code apply goal (f_Raise_Sub's f_DcodeEnqueue2OpeWithoutParentInfo_II(
# BLT_B_APPLY, NewCode, NewArgv); kblt_b_create_shoen's apply(Code, Argv)).
# No held source writes 300-3ff for PIM/m (the search: f4.md "eighth
# milestone"); laid least-committal as decision 8's 3d2 := {COD, 2d2}: the
# code cell 2f1 is NOT laid, so a dispatch of the goal stops loud.
# Row in boot_assumptions.md; injection 'dcode_apply_unlaid' (create_shoen
# stops at 4ef3 on boot/0).
NO_DCODE = [False]
DCODE_APPLY = {0x3f1: (0x26, 0x2f1)}

# Owner decision 17 (2026-12-10, in-session; docs/pu_fast_plan.md): the
# apply D-code cell 2f1 := apply 0, 1 (22:F1, Code in A0, Argv in A1: the
# goal create_shoen / raise build is {GOAL, 2}, A0 the code, A1 the
# vector), and its continuation a proceed laid at APPLY_CONT, NOT at 2f2
# (raise's D-code cell, left alone).  The held apply (1aa6-1ad4, run to its
# end here) leaves R04 as the A stage set it, so the A stage at 2f1 sets
# R04 := {COD, APPLY_CONT} (state.A_STAGE_NEXT, an OURS rule: not held).
# The proceed's cell: 212, after decision 11's OURS code 210-211; index 12
# has no name in the CSP's blttbl (named indices are 2c0-2ff), and nothing
# on either start state holds it (asserted).  The cells as pimm.py's stub
# for apply (asm/pimm_stubs: the built-in, then proceed).  Rows in
# boot_assumptions.md (the rows "code cell 2f1" and "code cell 212 and the A
# stage at 2f1"); injections 'apply_unlaid' (both
# cells and the rule left out: the runs stop at 2f1 again), 'apply_cont_off'
# (the rule left out: the next cell is 2f2, never written).
NO_APPLY = [False]
NO_APPLY_CONT = [False]
APPLY_CELL, APPLY_CONT = 0x2f1, 0x214      # owner decision 21: the proceed moved 212 -> 214

# Owner decision 18 (2026-12-10, docs/pu_fast_plan.md; the form of decision
# 17): new_atom's deferred-goal D-code cell 2d2 (decision 8's 3d2 := {COD,
# 2d2}) := new_atom 0 (22:d2, A0: pimm_stubs' encoding, as pimm.py's stub),
# its continuation the OURS proceed at 213 (after 212), reached by the OURS
# A-stage rule state.A_STAGE_NEXT[2d2] = 213 (the held A stage would give
# 2d3, opcode d3's D-code cell, never written).  Rows in boot_assumptions.md
# ("code cell 2d2", "code cell 213 and the A stage at 2d2"); injections
# 'new_atom_unlaid' (both cells and the rule left out: the runs stop at 2d2
# again, the fifteenth milestone's stop) and 'new_atom_cont_off' (the rule
# left out: the runs reach 2d3, never written).
# Owner decision 27 (2026-12-11, the nineteenth milestone): decision 26's
# stub form applied to 2d2 as well: 2d2 := new_atom 1 (the atom into the
# spare register n + 0 = A1, the goal's one argument being the fresh output
# variable in A0), its continuation get_value 1, 0 (the variable bound) and
# proceed, at the OURS free cells 24b / 24c (213 alone has no room for two
# cells: 214 is decision 21's apply proceed); 213 is no longer laid.  The
# A-stage rule state.A_STAGE_NEXT[2d2] = 24b.  Injection 'new_atom_getv_off'
# (the get_value left out: 24b proceed, the variable never bound).
NEWATOM_CELL, NEWATOM_CONT = 0x2d2, 0x24b
NO_NEWATOM = [False]
NO_NEWATOM_CONT = [False]
NO_NEWATOM_GETV = [False]


def new_atom_words():
    sys.path.insert(0, os.path.join(PIM, 'asm'))
    import pimm_stubs as PS
    if NO_NEWATOM_GETV[0]:
        (cell,) = PS.encode(0x22, 0xd2, [0])
        return {NEWATOM_CELL: cell, NEWATOM_CONT: (PS.PROCEED[0], PS.PROCEED[1] << 24)}
    (cell,) = PS.encode(0x22, 0xd2, [1])
    return {NEWATOM_CELL: cell,
            NEWATOM_CONT: (PS.GET_VALUE[0], PS.GET_VALUE[1] << 24 | 1 << 16 | 0 << 8),
            NEWATOM_CONT + 1: (PS.PROCEED[0], PS.PROCEED[1] << 24)}


# Owner decisions 19-22 (2026-12-10/11, docs/pu_fast_plan.md; ref/pu/readme/
# f4.md "sixteenth milestone"; the F4 second scout ref/pu/readme/
# f4_ahead2.md).
# 19: the boot goal record's code cell 202 := execute 0 to itself, the
#     idle goal (OURS form, the encoding the scout's EXEC_SELF: label =
#     here + 2 + offset, asm/kbndis): VPIM's 'dcode_idle_goal :- true |
#     dcode_idle_goal' (vpim DOCUMENT/TM-1044.j/s5.tex, HELD-SOURCE for the
#     clause).  Not HALT (u3_goals' PROBE 202 stays a probe), not proceed
#     (it frees the idle record and reads [nil + 2] at 21ca).  Injection
#     'idle_unlaid' (the runs stop at 202 never written again).
# 21: the firmware's own D-code cells, as decisions 11, 17, 18 laid 210,
#     2f1, 2d2: 21d (081d's S2 immediate, the general unify's vector arm)
#     := an OURS body of VPIM's _Dcode_vect_unifier uni_v/3 (klb_unify_
#     main.psl.c, HELD-SOURCE for the clauses) in the compiler's shape (the
#     scout's unify_vector_words: 17 cells 21d-22d); 212 (0808's immediate,
#     the list-list arm) := jump to an OURS body of VPIM's
#     _Dcode_list_unifier (car = car, cdr = cdr) at 22f-23b, because 213 is
#     decision 18's; decision 17's apply continuation moved 212 -> 214.
#     Injections 'unify_vector_unlaid', 'list_unifier_unlaid'.
IDLE_CELL = 0x202
EXEC_SELF = (0x23, 0x6100fffe)      # execute 0, label 202 (here + 2 - 2)
VECT_UNIFIER, LIST_UNIFIER, LIST_BODY = 0x21d, 0x212, 0x22f
NO_IDLE = [False]
IDLE_PROCEED = [False]      # injection 'idle_proceed': 202 := proceed (the scout's other form)


def idle_word():
    return (EXEC_SELF[0], 0x60 << 24) if IDLE_PROCEED[0] else EXEC_SELF

NO_VECT_UNIFIER = [False]
TOPROC_STALE = [False]      # injection 'toproc_mar1_off': ODSF 3's head register not loaded
GMI_UNSET = [False]         # injection 'gmi_unset': 60c7's flag left without a value
NO_LIST_UNIFIER = [False]

# Owner decision 25 (2026-12-11, docs/pu_fast_plan.md; ref/pu/readme/f4.md
# "eighteenth milestone"): a standing rule for any suspended body built-in
# (the shared suspension code 4d80-4dbc, which reads the builtin table's
# [3200 + opcode] at 4e84-4e88 and the D-code cell [300 + opcode] at
# 4eec-4ef2, neither with a held writer, as 32d2 / 3d2 before):
#   32xx := the CSP rule table's entry (u3e_blttbl.rule_table: inputs and
#           outputs DERIVED from blt.kl1, MRB 0) with V as 32d2's
#           (BLT_BODY_BUILTIN_V 1000, INFERENCE).  Where the CSP names no
#           entry for the index (string_operation, 2b0), the same rule on
#           asm/bltdir's directions (DERIVED; that the entry has the
#           CSP-named entries' form is INFERENCE);
#   3xx  := {COD, 2xx};
#   2xx  := an OURS instruction on the goal's arguments (the inputs in r0..,
#           each output into a spare register n + j), then get_value n + j,
#           k per output k (pimm_stubs' stub form: the goal's output
#           argument is the fresh variable the clause goes on with, and the
#           built-in writes a register, so without it the variable is never
#           bound: an extension of the decision's "instruction plus
#           proceed", reported), then proceed.
#           Form 'astage' (one-cell instruction, decision 18's form): the
#           instruction at 2xx, the rest at an OURS free cell reached by
#           the A-stage rule state.A_STAGE_NEXT[2xx] (2xx + 1 is the next
#           opcode's D-code cell).  Form 'jump' (a two-cell instruction,
#           whose second cell must follow it: decision 21's 212 form):
#           2xx := jump body, all of it at body.
# Each cell was checked free: no S2 immediate in the KL1 WCS names it
# (f4_ahead2 dsites: 210 212 21d 22e 23f 258 2ba only), no other OURS cell
# (210-214, 21d-22d, 22f-23b, 202, 2d2, 2f1), and start() asserts the start
# state does not hold it.
# Rows in ref/pu/readme/boot_assumptions.md; injections '<name>_susp_unlaid'
# (the cells and the rule left out), '<name>_susp_cont_off' (the A-stage
# rule or the jump left out), '<name>_susp_getv_off' (the get_value left
# out: proceed at once).
BB_SUSPEND = {0xd4: dict(name='new_string', form='astage', at=0x215),
              0xb0: dict(name='string_operation', form='jump', at=0x240),
              0xcb: dict(name='b_string', form='jump', at=0x245),
              # F4 twentieth milestone: new_vector on an unbound Size (boot/0
              # 5128), its continuation at 24d / 24e (free: after decision
              # 27's 24b / 24c, named by no S2 immediate)
              0xd3: dict(name='new_vector', form='astage', at=0x24d),
              # F4 twenty-first milestone (owner decision 31): b_add on a
              # REFx to an unbound variable (boot/0 5131), its continuation
              # at 24f / 250 (free: after new_vector's 24d / 24e, named by
              # no S2 immediate)
              0xc0: dict(name='b_add', form='astage', at=0x24f),
              # F4 twenty-first milestone: set_vector_element on a REFo to
              # an unbound V (boot/0 5134, new_vector's deferred output),
              # a two-cell instruction: 2d0 := jump 251, the instruction at
              # 251 / 252, get_value 253 / 254, proceed 255 (free: named by
              # no S2 immediate)
              0xd0: dict(name='set_vector_element', form='jump', at=0x251),
              # b_multiply on the same variable, now hooked by b_add's goal
              # (boot/0 5138): continuation 256 / 257
              0xc2: dict(name='b_multiply', form='astage', at=0x256),
              # F4 twenty-third milestone: set_string_element on a REFo to
              # an unbound E (operand 3; boot/0 247030), a two-cell
              # instruction (3 in, 1 out): 2d1 := jump 259, the instruction
              # at 259 / 25a, get_value 25b, proceed 25c (free: 258 is named
              # by an S2 immediate (f4_ahead2 dsites: 1a5a), so skipped)
              0xd1: dict(name='set_string_element', form='jump', at=0x259),
              # b_and on a REFo to an unbound variable (boot/0 556199, owner
              # decision 31's unbound row): continuation 25d / 25e (free:
              # named by no S2 immediate)
              0xc7: dict(name='b_and', form='astage', at=0x25d),
              # b_or on a REFo to an unbound variable (boot/0 556206; as
              # b_and): continuation 25f / 260
              0xc8: dict(name='b_or', form='astage', at=0x25f),
              # new_instruction on a REFx to a hooked variable (operand 2,
              # boot/0 556211): continuation 261 / 262
              0xd5: dict(name='new_instruction', form='astage', at=0x261),
              # F4 twenty-fifth milestone: b_shift_left on a REFx to an
              # unbound variable (x; boot/0 760052, owner decision 31's
              # unbound row): continuation 263 / 264 (free: named by no S2
              # immediate, f4_ahead2 dsites)
              0xc5: dict(name='b_shift_left', form='astage', at=0x263),
              # b_shift_right on a REFo to an unbound variable (x; boot/0
              # 760056): continuation 265 / 266 (free, as 263)
              0xc6: dict(name='b_shift_right', form='astage', at=0x265),
              # F4 twenty-seventh milestone: b_vector_element on an unbound
              # operand (boot/0 13475527), a two-cell instruction (2 in, 2
              # out, as set_vector_element's form): 2cc := jump 267, the
              # instruction at 267 / 268, get_value 269 / 26a, proceed 26b
              # (free: named by no S2 immediate, f4_ahead2 dsites)
              0xcc: dict(name='b_vector_element', form='jump', at=0x267),
              # F4 twenty-eighth milestone: b_subtract on a REFx to a hooked
              # variable (x; boot/0 15191589, owner decision 31's unbound
              # row): continuation 26c / 26d (free: named by no S2
              # immediate, f4_ahead2 dsites)
              0xc1: dict(name='b_subtract', form='astage', at=0x26c),
              # F4 thirty-third milestone: predicate_to_code on a REFo to an
              # unbound Module (x; boot/0 191143235), a two-cell instruction
              # (3 in, 1 out): 2f3 := jump 26e, the instruction at 26e /
              # 26f, get_value 270, proceed 271 (free: named by no S2
              # immediate, f4_ahead2 dsites)
              0xf3: dict(name='predicate_to_code', form='jump', at=0x26e),
              # (272-276 are DCODE_TO_PROC's below) add_extended on a REFo to
              # an unbound Y (boot/0 199293725), a two-cell instruction (2
              # in, 2 out): 2b2 := jump 277, the instruction at 277 / 278,
              # get_value 279 / 27a, proceed 27b (free, as 26e)
              0xb2: dict(name='add_extended', form='jump', at=0x277),
              # create_shoen on a REFo to an unbound ExcepMask (z; boot/0
              # 199342536), a two-cell instruction (5 in, 2 out): 2e0 := jump
              # 27c, the instruction at 27c / 27d, get_value 27e / 27f,
              # proceed 280 (free, as 26e)
              0xe0: dict(name='create_shoen', form='jump', at=0x27c),
              # (b_modulo: x a REFo to an unbound variable, 199481998)
              0xc4: dict(name='b_modulo', form='astage', at=0x281)}

# F4 thirty-third milestone: enqueue_goal_to_processor on an unbound N
# (boot/0 199286583).  The held words (4d80-4dcf) make the goal's arguments
# a vector and build the D-code goal {GOAL, 3} (N, the code, the vector)
# whose code is {COD, [2ff]}: 4dcc / 4dcd name cell 2ff (HELD).  Its code is
# VPIM's (klb_fork.psl.c, klb_enqueue_to_processor's explanation, HELD-
# SOURCE): dcode_enqueue_processor(Processor, Code, Argv) :-
# integer(Processor) | dcode_apply(Code, Argv)@processor(Processor).  No
# held source writes 2ff or the code (the CSP's table names index 2ff
# 'monmod', the encoding set_timer), so the cells are OURS: [2ff] := {COD,
# 272}, and at 272-276 set_value 1, A1; set_value 2, A2;
# enqueue_goal_to_processor A0, 2f1 (decision 17's apply), arity 2;
# proceed.  The guard integer(Processor) is left to the instruction, which
# dereferences and suspends by itself.  272-276 are free (named by no S2
# immediate, f4_ahead2 dsites).  Injection 'dcode_to_proc_unlaid'
NO_DCODE_TO_PROC = [False]
DCODE_TO_PROC, DCODE_TO_PROC_AT = 0x2ff, 0x272


def dcode_to_proc_words():
    a = DCODE_TO_PROC_AT
    return {DCODE_TO_PROC: (0x26, a),
            a: (0x23, 0x14010100), a + 1: (0x23, 0x14020200),
            a + 2: (0x23, 0x65000000 | _lab(a + 2, APPLY_CELL)), a + 3: (0x00, 0x02000000),
            a + 4: (0x23, 0x60000000)}


BB_SUSPEND_OFF = set()           # opcodes whose cells are left out
BB_SUSPEND_CONT_OFF = set()      # opcodes whose A-stage rule / jump is left out
BB_SUSPEND_GETV_OFF = set()      # opcodes whose get_value is left out


def bb_suspend_words(op):
    """{cell: word} of decision 25's cells for opcode op"""
    sys.path.insert(0, os.path.join(PIM, 'asm'))
    import pimm_stubs as PS
    import u3e_blttbl as BT
    import bltdir
    d = BB_SUSPEND[op]
    row = BT.rule_table().get(0x200 | op)
    if row is not None:
        nm, ins, dirs, ent = row
        assert ins == d['name'] and ent is not None, (nm, ins)
    else:
        dirs = {n: dd for k, n, dd, _s in bltdir.table()[0] if k == 'body'}[d['name']]
        ent = BT.entry(dirs.count('i'), dirs.count('o'))
    n = len(dirs)
    regs, outs = [], []
    for k, c in enumerate(dirs):
        if c == 'i':
            regs.append(k)
        else:
            regs.append(n + len(outs))
            outs.append((n + len(outs), k))
    ins = PS.encode(0x22, op, regs)
    out = {0x3200 + op: (0x00, ent | BT.BLT_BODY_BUILTIN_V),
           0x300 + op: (BT.COD_TAG, 0x200 + op)}
    if d['form'] == 'astage':
        assert len(ins) == 1
        out[0x200 + op] = ins[0]
        a = d['at']
    else:
        if op not in BB_SUSPEND_CONT_OFF:
            out[0x200 + op] = (0x23, 0x67000000 | _lab(0x200 + op, d['at']))    # jump at
        a = d['at']
        for w in ins:
            out[a] = w
            a += 1
    if op not in BB_SUSPEND_GETV_OFF:
        for r, k in outs:
            out[a] = (PS.GET_VALUE[0], PS.GET_VALUE[1] << 24 | r << 16 | k << 8)
            a += 1
    out[a] = (PS.PROCEED[0], PS.PROCEED[1] << 24)
    return out


def _lab(here, target):
    return (target - (here + 2)) & 0xffff


def unify_vector_words(base=VECT_UNIFIER):
    """uni_v(N, V1, V2) (OURS encoding, the F4 second scout's
    f4_ahead2.unify_vector_words): N = 0 ends; else N1 := N - 1, the
    elements N1 of V1 and V2 (each marked after its read, as the compiler
    does for a vector used again) unified, and uni_v(N1, V1, V2)"""
    n = 17
    c = [None] * n
    b, susp = base, base + n - 1
    c[0] = (0x23, 0x68000000 | _lab(b + 0, susp))           # try_me_else 0, susp
    c[1] = (0x23, 0x28000000 | _lab(b + 1, susp))           # switch_on_non_integer 0, susp
    c[2] = (0x23, 0x68000000 | _lab(b + 2, b + 5))          # try_me_else 0, clause 2
    c[3] = (0x23, 0xa1000000)                               # wait_integer 0, 0
    c[4] = (0x23, 0x60000000)                               # proceed
    c[5] = (0x23, 0x68000000 | _lab(b + 5, susp))           # try_me_else 0, susp
    c[6] = (0x23, 0x31030000)                               # put_integer 3, 0
    c[7] = (0x23, 0xf0030000)                               # less_than 3, 0
    c[8] = (0x23, 0x31030001)                               # put_integer 3, 1
    c[9] = (0x23, 0xf5000300)                               # subtract 0, 3, 0
    c[10] = (0x23, 0xee010003)                              # vector_element 1, 0, 3
    c[11] = (0x23, 0x1c010000)                              # mark_element 1, 0
    c[12] = (0x23, 0xee020004)                              # vector_element 2, 0, 4
    c[13] = (0x23, 0x1c020000)                              # mark_element 2, 0
    c[14] = (0x23, 0xbc030400)                              # get_value 3, 4
    c[15] = (0x23, 0x61030000 | _lab(b + 15, b))            # execute 3, uni_v
    c[16] = (0x23, 0x69030000 | _lab(b + 16, b))            # suspend 3, uni_v
    return {b + i: w for i, w in enumerate(c)}


def list_unifier_words():
    """212 := jump 22f; 22f-23b: VPIM _Dcode_list_unifier's body (A0, A1
    two lists: wait_list, the car and cdr read (read_variable after
    wait_list's R02), both lists collected, car = car, cdr = cdr; else
    suspend).  OURS encoding (opcodes asm/unlsav: wait_list a6,
    read_variable b4, collect_list 1e, get_value bc); NOT run on this
    route (no counted run unifies two lists yet)"""
    b, susp = LIST_BODY, LIST_BODY + 12
    c = [(0x23, 0x68000000 | _lab(b, susp)),                # try_me_else 0, susp
         (0x23, 0xa6000000),                                # wait_list 0
         (0x23, 0xb4020000),                                # read_variable 2 (car)
         (0x23, 0xb4030000),                                # read_variable 3 (cdr)
         (0x23, 0xa6010000),                                # wait_list 1
         (0x23, 0xb4040000),                                # read_variable 4
         (0x23, 0xb4050000),                                # read_variable 5
         (0x23, 0x1e000000),                                # collect_list 0
         (0x23, 0x1e010000),                                # collect_list 1
         (0x23, 0xbc020400),                                # get_value 2, 4
         (0x23, 0xbc030500),                                # get_value 3, 5
         (0x23, 0x60000000),                                # proceed
         (0x23, 0x69020000 | _lab(susp, LIST_UNIFIER))]     # suspend 2, 212
    out = {b + i: w for i, w in enumerate(c)}
    out[LIST_UNIFIER] = (0x23, 0x67000000 | _lab(LIST_UNIFIER, b))   # jump 22f
    return out


# 20: the wake.  pstr bit 19 and slit_check set by hand when the reply is
#     laid, an OURS boundary, until the 'interrupt' condition and the
#     network poll 0353-0366 are read (no held writer is run from idle;
#     crr's run-out 21a1 is ~1.9e9 loops away).  Decision 13's reply bytes
#     stay OURS: the TEST UNIT READY reply in the firmware's frame
#     [100, PE 00, type 1d, phase, byte, 00, 180] (the frame OBSERVED on
#     659c / 65a4 / 42e2; the phases HELD-SOURCE pimscsi##pseudo_scsi_macro),
#     status GOOD then message_in COMMAND COMPLETE, laid one byte a cell at
#     NET_AT as the held CSP's write_packet/3 lays a packet (u3e_packet),
#     at the first dispatch of the idle cell.  Injections 'wake_off' (the
#     reply laid, no wake: the idle loop never leaves 202), 'reply_unlaid'.
# 22: only boot/0 is carried past 202.  boot0's goals all sit at the idle
#     goal's priority 0 (our entry runs boot0 outside a shoen), so boot0
#     stops at its first idle (stop 'idle').
PSTR_NET = 1 << 19
PSTR_PKT = 1 << 20          # the packets in the ring (the receive sets it)
IDLE_PENDING_STOP = [False]
NET_ENTRY = 0x30000004
NET_AT = 0x30001808
TUR_REPLY = ((0x00, 0x00, 0x1d, 3, 0x00, 0x00, 0x00),
             (0x00, 0x00, 0x1d, 7, 0x00, 0x00, 0x00))
NO_WAKE = [False]
NO_REPLY = [False]
# F4 thirtieth milestone: the host drains its network entry.  The held
# CSP's pseudo_memory read_receive_buffer/2 reads the words between the
# host entry's pointers and sets its write pointer [30000002] back to the
# start [30000000] (psi/csp_to_fep.py READS / WRITES: HELD-SOURCE, run on
# kl0).  The counted run has no CSP, so the drain is applied, on both
# sides, where the FEP model's reply is laid (deliver_reply): the timing is
# OURS (the CSP reads on its own poll; the PE reads the pointer only at its
# next send's room test 46c4-46c7, so any time before it is the same to
# the PE).  Without it the entry (1800h cells) fills after about 28.5M
# instructions and the held words take the full-entry arm 469e (OBSERVED
# ipl:boot/0 28572542: 469e .. 0352 -> 787e, a read of memory never
# written).  Injection 'host_drain_off'
HOST_START, HOST_WP = 0x30000000, 0x30000002
NO_HOST_DRAIN = [False]
PACKET_END = 0x180
# F4 nineteenth milestone (decision 13, OURS): the reply is laid not only at
# the first idle but at every idle with no event pending while a command is
# connected ((10 : 5c) holds a record, {ATOMx, rec}): the record's
# Direction 0 (TEST UNIT READY) or 1 (the WRITE, data sent with it) takes
# the same status GOOD + COMMAND COMPLETE; Direction 2 (data in: the FEP's
# answer bytes) is not laid: the run stops 'idle' with the reason.  The
# ring must be drained (the entry's e+2 = e+3 = its start, NET_AT).
# Injection 'reply_once' (the sixteenth's rule: the first idle only).
REPLY_ONCE = [False]
SCSI_CONNECTED = 0xa000005c


def reply_wanted(m):
    """None, or (rec, why): the command a reply is laid for at this idle,
    why None when its reply is laid, else the reason it is not"""
    head = m.s.mem.get(SCSI_CONNECTED)
    if (not head or head[0] != 3) and EVENTS.get('disconnected'):
        # (F4 thirty-third milestone: no command connected, one or more the
        # FEP has disconnected: reselect())
        e = [m.s.mem.get(NET_ENTRY + k, (0, None))[1] for k in range(4)]
        return EVENTS['disconnected'][0], \
            None if e[0] == e[2] == e[3] == NET_AT else 'the network entry not drained (%s)' % e
    if not head or head[0] != 3:
        return None
    rec = head[1]
    d = m.s.mem.get(rec + 0xe)
    if d not in ((0, 0), (0, 1), (0, 2)) or d == (0, 2) and DATA_IN_UNLAID[0]:
        return rec, 'the connected command %08x has Direction %s (data in): its reply not laid' \
            % (rec, ST.fmt(d))
    e = [m.s.mem.get(NET_ENTRY + k, (0, None))[1] for k in range(4)]
    if not e[0] == e[2] == e[3] == NET_AT:
        return rec, 'the network entry not drained (%s)' % e
    return rec, None


# F4 twentieth milestone (owner decision 30): every reply comes from the FEP
# model ref/pimm/fep.py, driven with each command as the held words built
# it (the CDB from [rec + 17h ..], Length [rec + 0dh], Direction [rec +
# 0eh], the Data words of a Direction 1 command from [rec + 1ch ..]): a
# SEND (the WRITE) is fed to it so that the RECEIVE (the READ) gets its
# answer (read_open's, 16 bytes: 0, 0, 1, 0).  The files are the IPL's
# own (ref_scsi.py's: pimos:pimos.ipl the held list, the .sav files the
# held object set).  A Direction 2 reply is laid as decision 30's data_in
# packet [100, PE 00, 1d, phase 1, offset 0, length, one word a cell, the
# tail 00, 180] (OURS: no held sender; the layout inferred from the
# receiver 6410-6419, the frame the send side's data packet's), then
# status GOOD and COMMAND COMPLETE as before.  fep.py's command() None (a
# RECEIVE with nothing queued) stops the run 'idle' with the reason.
# Injections 'data_in_unlaid' (the nineteenth's stop), 'data_in_words_zero'
# (the data words laid as 0), 'data_in_status_only' (no data_in packet).
DATA_IN_UNLAID = [False]
DATA_IN_ZERO = [False]
DATA_IN_STATUS_ONLY = [False]
SCSI_DATA_IN = 1


def fep_device():
    """the FEP model with the IPL's files (as ref_scsi.boot's open_file)"""
    import struct
    import fep as fepm
    import lockstep_cons as cons
    import lockstep_file as lfile
    import lockstep_ipll as ipll
    import ref_scsi

    def open_file(path):
        name = cons.ascii_of(struct.unpack('>%dH' % (len(path) // 2), path))
        EVENTS.setdefault('opened', []).append(name)
        if name == ref_scsi.LIST:
            return ref_scsi.words_bytes(ipll.list_words())
        if name.startswith(ref_scsi.DIR):
            if name not in ref_scsi.FILES:
                ref_scsi.FILES[name] = ref_scsi.words_bytes(
                    lfile.file_words(name[len(ref_scsi.DIR):]))
            return ref_scsi.FILES[name]
        return None

    # F4 thirty-third milestone: after the link the kernel asks too.  Its
    # files and directories are longrun_ipl's go phase's (kernel_file,
    # home_listing: the held object files as pimos:NAME, the OURS home
    # directory), and its getb counts 16-bit characters (getb_unit 2, OURS,
    # 2026-11-24, longrun_ipl.go) where the IPL's counts bytes: the unit
    # follows the file opened last (the IPL has closed its own by then)
    import longrun_ipl as LR

    def any_file(path):
        got = open_file(path)
        dev.getb_unit = 2 if got is None else 1
        if got is not None:
            return got
        return LR.kernel_file(path)
    dev = fepm.Fep(any_file, list_dir=LR.home_listing)
    return dev


def fep_answer(m, rec):
    """the FEP model's answer to the command in record rec -> (result, the
    bytes received), or None (fep.py holds it)"""
    import struct
    fep = EVENTS.get('fep')
    if fep is None:
        fep = EVENTS['fep'] = fep_device()
    M = lambda a: m.s.mem.get(a, (0, 0))[1]      # noqa: E731
    unit, lun, length, d = M(rec + 9), M(rec + 0xa), M(rec + 0xd), M(rec + 0xe)
    cdb = b''.join(struct.pack('>I', M(rec + 0x17 + k)) for k in range(2))[:M(rec + 0xc) - 1]
    data = b''
    if d == 1:
        data = b''.join(struct.pack('>I', M(rec + 0x1c + k))
                        for k in range((length + 3) >> 2))[:length]
    got = fep.command(unit, lun, cdb, length, d, data)
    EVENTS.setdefault('wire', []).append((cdb.hex(), d, length, None if got is None else got[1].hex()))
    return got


DATA_IN_SHAPE = [None]      # --data-in-offsets (SYNTHETIC): (offset, length) laid instead


def data_in_packet(out):
    """decision 30's data_in packet for the bytes out (one word a cell)"""
    off = 0
    if DATA_IN_SHAPE[0]:
        off, ln = DATA_IN_SHAPE[0]
        out = (bytes(off) + out + bytes(ln))[:off + ln]
    words = [int.from_bytes(out[i:i + 4].ljust(4, b'\0'), 'big') for i in range(0, len(out), 4)]
    if DATA_IN_ZERO[0]:
        words = [0] * len(words)
    return (0x00, 0x00, 0x1d, SCSI_DATA_IN, off, len(out) - off) + tuple(words) + (0x00, 0x00)


# --data-in-offsets (F4 twentieth milestone, SYNTHETIC: shapes the route
# does not run, held words alone at the proceed that takes the reply):
# the packet's offset 1-3 (6445 / 6446's jr, 'di_jr' / 'di_dispatch') and
# lengths 17-19 under 63d6's adopted reading (S2 select d = EM3, 'di_s2imm')
# and its rivals W1d and R0d (the select read as that register).  Prints
# per shape the jr values written and the held words' stop.
DATA_IN_SHAPES = ((0, 16), (1, 16), (2, 16), (3, 16), (0, 17), (0, 18), (0, 19))


def data_in_offsets():
    import copy
    rows = []
    for rival in (None, ('W', 0x1d), ('R', 0x0d)):
        for shape in DATA_IN_SHAPES if rival is None else DATA_IN_SHAPES[4:]:
            DATA_IN_SHAPE[0] = shape
            saved = PU.PU.sel_name
            if rival:
                PU.S2_IMM_WRBF_WORDS.discard(0x63d6)

                def sel(self, x, sel, _r=rival, _o=saved):
                    if self._upc == 0x63d6 and sel == 0xd:
                        return _r
                    return _o(self, x, sel)
                PU.PU.sel_name = sel
            try:
                out = run(BOOT_ENTRY, order=False)
                p, m = _LAST_RUN[0]
                jr = ' '.join('%04x:%x' % (u, v[1]) for u, nm, v, _j in p.sreg_log
                              if nm == 'jr' and 0x6300 <= u < 0x6600 and not is_stale_v(v))
                rows.append((rival and '%s%02x' % rival or 'EM3', shape, out['stop'][:2],
                             out.get('held_at_stop'), jr))
            finally:
                PU.PU.sel_name = saved
                PU.S2_IMM_WRBF_WORDS.add(0x63d6)
                DATA_IN_SHAPE[0] = None
    for r in rows:
        print('63d6 %-4s offset %d length %2d: run stop %s; held at the stop: %s; jr %s' % (
            r[0], r[1][0], r[1][1], r[2], r[3], r[4] or '-'))
    return 0


def is_stale_v(v):
    return v is None or PU.is_stale(v) or PU.is_poison(v)


def reply_cells(pkts=TUR_REPLY):
    out, at = {}, NET_AT
    for pk in pkts:
        for i, b in enumerate(pk):
            out[at + i] = (0, b | (0x100 if i == 0 else 0) | (PACKET_END if i == len(pk) - 1 else 0))
        at += len(pk)
    out[NET_ENTRY + 3] = (0, NET_AT)
    out[NET_ENTRY + 2] = (0, at)
    return out


# F4 thirty-third milestone: the alarm set_timer arms (2a0e-2a28).  On the
# machine the alarm counter [3e] runs out and raises an interrupt; the
# held event arm 21eb-21f0 -> 2a29-2a32 (pstr bit 23, HELD) then binds the
# Wakeup variable (10 : 47) to the timer.  The interrupt's own path to pstr is
# not run: as decision 20's wake for a reply, the harness writes pstr bit
# 23 and slit_check on both sides, and only when the machine has nothing
# else to do and no SCSI command finishes (pimm.py's alarm_skip, longrun_
# ipl.go's order).  The timer moves on by the count: [3a] := [3a] - [3e].
# OURS.  Injections 'alarm_off', 'alarm_time_still'
PSTR_ALARM = 1 << 23
ALARM_VAR, ALARM_COUNT = 0xa0000047, 0x3e


def fire_alarm(p, m):
    """True if an alarm was armed and its event is now pending"""
    v = m.s.mem.get(ALARM_VAR)
    if not v or v[0] != pimm.REF or 'alarm_off' in pimf.INJECTED:
        return False
    if 'alarm_time_still' not in pimf.INJECTED:
        t = m.s.mem[ECR3A]
        for mem in (p.mem, m.s.mem):
            mem[ECR3A] = (t[0], (t[1] - m.s.mem[ALARM_COUNT][1]) & 0xffffffff)
    w = p.w.get(0x1f) or (0, 0)
    p.w[0x1f] = (w[0], w[1] | PSTR_ALARM)
    p.flags['slit_check'] = True
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | PSTR_ALARM)
    m.s.flags['slit_check'] = True
    EVENTS['alarms'] = EVENTS.get('alarms', 0) + 1
    return True


def deliver_reply(p, m):
    """decision 20's boundary: the reply into PE 0's network entry and the
    wake, on both sides (the held PU and pimf), between two instructions.
    -> None, or the reason no reply is laid (the FEP model holds it)"""
    pkts = ()               # ('reply_unlaid': the wake alone)
    if not NO_REPLY[0]:
        pkts = TUR_REPLY
        import fep as fepm
        head = m.s.mem[SCSI_CONNECTED]
        if head[0] != 3:
            recs = list(EVENTS['disconnected'])
        else:
            recs = [head[1]]
        got = None
        try:
            for rec in recs:
                got = fep_answer(m, rec)
                if got is not None:
                    break
        except fepm.FepError as e:
            return 'the FEP model refuses the command %08x: %s' % (rec, e)
        if got is None and head[0] == 3 and m.s.mem[SCSI_WAITING][0] == 3 \
                and 'disconnect_off' not in pimf.INJECTED:
            # the FEP lets the bus go (DISCONNECT below)
            EVENTS.setdefault('disconnected', []).append(rec)
            return lay_packets(p, m, (DISCONNECT,))
        if got is None and fire_alarm(p, m):
            return None
        if got is None and 'fep_event_off' not in pimf.INJECTED and EVENTS['fep'].idle():
            # F4 thirty-third milestone: the machine idles and no alarm is
            # armed: the FEP's next scripted event (fep.py's, OURS: the
            # login) answers a held request, as longrun_ipl.go does; the
            # command is then asked again.  Injection 'fep_event_off'
            for rec in recs:
                got = fep_answer(m, rec)
                if got is not None:
                    break
        if got is None:
            return 'the FEP model holds the command %08x (fep.py: no reply queued)' % rec
        if got[0] != 0:
            return 'the FEP model answers the command %08x with result %d: not laid' % (rec, got[0])
        if m.s.mem.get(rec + 0xe) == (0, 2) and got[1] and not DATA_IN_STATUS_ONLY[0]:
            pkts = (data_in_packet(got[1]),) + TUR_REPLY
        if head[0] != 3:
            EVENTS['disconnected'].remove(rec)
            pkts = (identify_packet(m, rec),) + pkts
    return lay_packets(p, m, pkts)


# F4 thirty-third milestone: the FEP disconnects.  At ipl:boot/0 199289582
# the RECEIVE (the READ, nothing to give yet) is connected and the next SEND
# waits behind it on (10 : 56): on one SCSI bus the target must let the bus
# go before the SEND can reach it.  The held receiver has the arms: message
# 04 (DISCONNECT, 65b4 -> 65d2-65d8: the record onto (10 : 5a), the next
# waiting command sent) and a message of 80 or more (IDENTIFY, 65bd-65c6:
# the record found on (10 : 5a) by unit and LUN and connected again).  The
# bench lays message 04 when the FEP model holds the connected command and
# another waits, and IDENTIFY with the reply once fep.py has one and no
# command is connected.  OURS: the timing and that it only disconnects then;
# the message bytes are SCSI's (bsc_scsi_const.psl.c), the layout TUR_REPLY's.
# Injections 'disconnect_off'
SCSI_WAITING = 0xa0000056
DISCONNECT = (0x00, 0x00, 0x1d, 7, 0x04, 0x00, 0x00)


def identify_packet(m, rec):
    unit, lun = m.s.mem[rec + 9][1], m.s.mem[rec + 0xa][1]
    return (0x00, 0x00, 0x1d, 7, 0x80 | unit << 3 | lun, 0x00, 0x00)


def lay_packets(p, m, pkts):
    """the packets into PE 0's network entry and the wake, on both sides"""
    if not NO_REPLY[0]:
        for a, v in reply_cells(pkts).items():
            p.mem[a] = v
            m.s.mem[a] = v
        if not NO_HOST_DRAIN[0]:
            # the host's read of its entry (HOST_DRAIN)
            for mem in (p.mem, m.s.mem):
                w = mem.get(HOST_WP)
                if w is not None:
                    mem[HOST_WP] = (w[0], mem[HOST_START][1])
    if NO_WAKE[0]:
        return
    w = p.w.get(0x1f) or (0, 0)
    p.w[0x1f] = (w[0], w[1] | PSTR_NET)
    p.flags['slit_check'] = not WAKE_NO_SLIT[0]
    if not GMI_UNSET[0]:
        # F4 thirty-third milestone: 60c7's 'cond GMI' (scsi_command to a
        # unit other than the FEP's, boot/0 191747837): clear, as
        # synth_scsi's GMI_DEFAULT (OURS: no collection is in progress; the
        # flag's writers 05c5 / 0700 are the collector's)
        p.flags['GMI'] = False
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | PSTR_NET)
    m.s.flags['slit_check'] = not WAKE_NO_SLIT[0]


WAKE_NO_SLIT = [False]      # injection 'wake_no_slit': pstr bit 19 without slit_check
EVENTS = {}       # per run: 'replied' (the reply delivered)


def apply_words():
    sys.path.insert(0, os.path.join(PIM, 'asm'))
    import pimm_stubs as PS
    (cell,) = PS.encode(0x22, 0xf1, [0, 1])
    return {APPLY_CELL: cell, APPLY_CONT: (PS.PROCEED[0], PS.PROCEED[1] << 24)}

# Decision 8 on the counted run (F4 eleventh milestone, owner decision 14
# item 1): u3e_blttbl's word-scoped readings (BLT_RULES: 4e85 'ir', 4e8a
# carry, the entry's shift_left fields 4e91 / 4e94 / 4e96 / 4ede, 4e96's
# shared constant; INFERENCE, inert outside F4 and the probe) applied, and
# its OURS cells laid (BLT_OURS: 32d2 := {INTo, 00011000}, 3d2 := {COD,
# 2d2}; rows in boot_assumptions.md), so new_atom's slow arm runs on the
# held words.  Injection 'blt_unlaid' (neither: boot0's held words stop at
# 4e8a again, pimf at the table read).
NO_BLT = [False]


def entry_address(pred):
    im = pimm.kbndis.Image()
    return 0xe0000000 + pimm.predicate(im, *pred)


def start(pred):
    """-> (p, m): ref/pu's PU and pimf's Machine, the same state, at pred's code"""
    p = start_pu()          # the boot on pu.py's own decisions, as u3e's
    if FAMILIES[0]:
        apply_families()
    for a in [a for a in p.mem if BENCH_HEAP[0] <= a < BENCH_HEAP[1]]:
        del p.mem[a]
    for k in list(p.an):
        p.an[k] = (pimm.INT, 0)
    for a, v in init_words().items():
        # the held initialize's image, the start's base (boot row closure,
        # 2026-12-31): where u3e's state holds a cell, it is the same word
        # (u3e's PARAMS, PARAM_A0) or one the ipl writes later (bmadr,
        # (10 : 4a), stadr), and the later writer wins
        if a in p.mem:
            # (a0: u3_goals.PARAM_A0, pinned equal by psi/test_csp_impl.py,
            # moved by the injection 'pmp_pes_zero')
            assert a in INIT_LATER or a == 0xa0 or RU.plain(p.mem[a])[1] == v[1], \
                'the u3e state holds %x, not the held initialize\'s word' % a
            continue
        p.mem[a] = v
    if not NO_CODE210[0]:
        for a, v in code210_words().items():
            assert a not in p.mem, 'the u3e state already holds %x' % a
            p.mem[a] = v
    if not NO_DCODE[0]:
        for a, v in DCODE_APPLY.items():
            assert a not in p.mem, 'the u3e state already holds %x' % a
            p.mem[a] = v
    if not NO_DCODE_TO_PROC[0]:
        for a, v in dcode_to_proc_words().items():
            assert a not in p.mem, 'the u3e state already holds %x' % a
            p.mem[a] = v
    ST.A_STAGE_NEXT.pop(APPLY_CELL, None)
    if not NO_APPLY[0]:
        for a, v in apply_words().items():
            assert a not in p.mem, 'the u3e state already holds %x' % a
            p.mem[a] = v
        if not NO_APPLY_CONT[0]:
            ST.A_STAGE_NEXT[APPLY_CELL] = APPLY_CONT
    ST.A_STAGE_NEXT.pop(NEWATOM_CELL, None)
    if not NO_NEWATOM[0]:
        for a, v in new_atom_words().items():
            assert a not in p.mem, 'the u3e state already holds %x' % a
            p.mem[a] = v
        if not NO_NEWATOM_CONT[0]:
            ST.A_STAGE_NEXT[NEWATOM_CELL] = NEWATOM_CONT
    if not NO_IDLE[0]:
        assert IDLE_CELL not in p.mem, 'the u3e state already holds %x' % IDLE_CELL
        p.mem[IDLE_CELL] = idle_word()
    for off, words in ((NO_VECT_UNIFIER, unify_vector_words), (NO_LIST_UNIFIER, list_unifier_words)):
        if not off[0]:
            for a, v in words().items():
                assert a not in p.mem, 'the u3e state already holds %x' % a
                p.mem[a] = v
    for op, d in BB_SUSPEND.items():
        ST.A_STAGE_NEXT.pop(0x200 + op, None)
        if op in BB_SUSPEND_OFF:
            continue
        for a, v in bb_suspend_words(op).items():
            assert a not in p.mem, 'the u3e state already holds %x' % a
            p.mem[a] = v
        if d['form'] == 'astage' and op not in BB_SUSPEND_CONT_OFF:
            ST.A_STAGE_NEXT[0x200 + op] = d['at']
    EVENTS.clear()
    EVENTS['pred'] = pred
    if not NO_BLT[0]:
        import u3e_blttbl
        for a, v in u3e_blttbl.apply_blttbl(on=True).items():
            assert a not in p.mem, 'the u3e state already holds %x' % a
            p.mem[a] = v
    if not NO_CELL9[0]:
        assert CELL9 not in p.mem, 'the u3e state already holds %x' % CELL9
        p.mem[CELL9] = CELL9_VALUE
    if not NO_ECR10[0]:
        assert ECR10 not in p.mem, 'the u3e state already holds %x' % ECR10
        p.mem[ECR10] = ECR10_VALUE
    if not NO_ECR3A[0]:
        assert ECR3A not in p.mem, 'the u3e state already holds %x' % ECR3A
        p.mem[ECR3A] = ECR3A_VALUE[0]
        p.mem[PU.TIMER_HIGH] = (pimm.INT, 0)
    if not NO_POOL[0]:
        POOL_RUN[0] = build_pool(p)
    del p.trace[:]
    del p.cycles[:]
    del p.writes[:]
    pc = entry_address(pred)
    st = ST.State(r={k: RU.plain(v) for k, v in p.r.items()}, an=dict(p.an), mem=dict(p.mem),
                  w1f=RU.plain(p.w.get(0x1f)), istr=RU.plain(p.sreg.get('istr')),
                  flags=dict(p.flags))
    return p, pimf.Machine(st, pc)


def pimm_order(n=ORDER_N):
    """pimm.py on held ipl:boot0/0, the device attached as u3e_atom.order
    attaches it -> the first n instruction addresses (firmware form)"""
    import u3e_atom
    holder = {}
    base = pimm.Machine

    class M(base):
        def __init__(self, *a, **k):
            base.__init__(self, *a, **k)
            holder['m'] = self
    keep = u3e_atom.ORDER_LIMIT
    pimm.Machine = M
    u3e_atom.ORDER_LIMIT = n
    try:
        u3e_atom.order()
    finally:
        pimm.Machine = base
        u3e_atom.ORDER_LIMIT = keep
    m = holder['m']
    _LAST_PIMM[0] = m
    return [0xe0000000 + pc for pc in list(m.tr)[:n]]


_LAST_PIMM = [None]


def compare_step(m, p, pc):
    """pimf's post-state against ref/pu's, on the written cells"""
    st = m.s
    plain = RU.plain
    diffs = []
    for part in ('r', 'an'):
        a, b = getattr(st, part), getattr(p, part)
        for key in sorted(set(a) | set(b)):
            if a.get(key) != plain(b.get(key)):
                diffs.append('%s %x pimf %s, held %s' % (part, key, ST.fmt(a.get(key)),
                                                         ST.fmt(plain(b.get(key)))))
    cells = set(m.log['mem']) | {a for _u, a, _d in p.writes}
    for key in sorted(cells):
        if st.mem.get(key) != plain(p.mem.get(key)):
            diffs.append('mem %08x pimf %s, held %s' % (key, ST.fmt(st.mem.get(key)),
                                                        ST.fmt(plain(p.mem.get(key)))))
    for what, a, b in (('w1f', st.w1f, plain(p.w.get(0x1f))),
                       ('istr', st.istr, plain(p.sreg.get('istr')))):
        if a != b:
            diffs.append('%s pimf %s, held %s' % (what, ST.fmt(a), ST.fmt(b)))
    # the XR shadow (F4 twenty-sixth milestone, decision 34): a known
    # shadow is compared with the held words' XR; an unknown one is not
    # state (pimf.Machine.xr_in raises on its read)
    if getattr(m, 'xr', None) is not None and m.xr != plain(p.wr.get(PU.XR)):
        diffs.append('xr pimf %s, held %s' % (ST.fmt(m.xr), ST.fmt(plain(p.wr.get(PU.XR)))))
    for f in ST.FLAGS:
        if st.flags.get(f) != p.flags.get(f):
            diffs.append('flag %s pimf %s, held %s' % (f, st.flags.get(f), p.flags.get(f)))
    hn = RC.held_npc(p, pc)
    if hn != st.npc:
        diffs.append('next pc pimf %08x, held %s' % (st.npc, '%08x' % hn if isinstance(hn, int)
                                                       else ST.fmt(plain(hn))))
    return diffs


STOP_FORM_NONE = [False]    # --stop-form-none: the probe below with FORMS (None, None) (OURS)


def held_alone(p, pc):
    """the held words on the instruction the model stops at (not compared):
    -> 'N words' or 'STOP reason'"""
    p.ir, p.pc = p.mem.get(pc), pc
    if p.ir is None:
        return 'STOP the instruction cell %08x never written' % pc
    if STOP_FORM_NONE[0]:
        try:
            SU.FORMS.setdefault(SU.base(SU.decode(p)), (None, None))
        except KeyError:
            pass
    p.r[ST.R_PC] = ST.a_stage_r04(pc)
    an0 = {k: RU.plain(v) for k, v in p.an.items()}
    try:
        dname = SU.decode(p)
        n = p.run(SU.setup(p, dname), limit=U3.STEP_LIMIT.get(SU.base(dname), 2000))
    except (PU.Unmodelled, KeyError) as e:
        return 'STOP %s' % e
    # the argument registers it wrote (F4 eighth milestone: create_shoen's
    # outputs, the second cell's ^Report / ^Shoen, discriminate 16ec's pull)
    out = sorted(k for k in p.an if RU.plain(p.an[k]) != an0.get(k))
    if os.environ.get('F4_TRACE'):
        # F4_TRACE: the held words' microaddresses and writes at a pimf stop
        # (a diagnostic, F4 thirtieth milestone)
        print('TRACE %s' % ' '.join('%04x' % u for u, _x in p.trace))
        print('WRITES %s' % ' '.join(repr(w) for w in p.writes[-40:]))
    return '%d words, A %s written' % (n, ','.join('%x' % k for k in out) or 'none')


def events_state():
    """EVENTS as a checkpoint keeps it (the FEP model's data, not its
    callables; f4_ckpt)"""
    ev = {}
    for k, v in EVENTS.items():
        ev[k] = {a: b for a, b in vars(v).items() if not callable(b)} if k == 'fep' else v
    return ev


def events_restore(ev):
    EVENTS.clear()
    for k, v in ev.items():
        if k == 'fep':
            fe = fep_device()
            vars(fe).update(v)
            EVENTS[k] = fe
        else:
            EVENTS[k] = v


def ckpt_flags(pred):
    """what besides the code decides a --boot run (f4_ckpt's fingerprint)"""
    return dict(pred=list(pred), families=FAMILIES[0], stop_form_none=STOP_FORM_NONE[0],
                limit=LIMIT)


def run(pred=BOOT0_ENTRY, limit=LIMIT, verbose=False, order=True, record=False, resume=None, cells=None):
    """record: save f4_ckpt checkpoints (a plain --boot run); resume: a
    checkpoint count to start from (f4_ckpt.load) instead of the start;
    cells: the recorded run's start cells, where an injection's start has
    others they are put in the checkpoint (f4_ckpt.patch)"""
    t0 = time.time()
    rec = CK.Recorder(pred, ckpt_flags(pred)) if record else None
    p, m = start(pred)
    if rec is not None:
        rec.loaded(p)
        CK.key_logs(SU, sorted({t_ for t_, _e in F4_SETUP.values()}))
        CK.key_logs(PU, ['END_PENDING_FRAMES'])
    out0 = None
    if resume is not None:
        own = CK.start_cells(p) if cells is not None else None
        if cells is not None and CK.start_sig(p) != cells['sig']:
            sys.stderr.write('f4_count: the injected start differs: run from the start\n')
            resume = None
    if resume is not None:
        ck = CK.load(pred, resume)
        p, m = ck['p'], ck['m']
        if cells is not None:
            CK.patch(p, m, cells['cells'], own)
            if GMI_UNSET[0]:
                p.flags.pop('GMI', None)
        events_restore(ck['events'])
        out0 = ck['out']
    out = loop(p, m, limit, verbose, idle=pred, ckpt=rec, out0=out0, pcs=pred == BOOT0_ENTRY)
    _LAST_RUN[0] = (p, m)
    end = PU.changed_cells({a: RU.plain(v) for a, v in p.mem.items()}, m.s.mem)
    out['end_diff'] = len(end)
    out['end_first'] = end[:3]
    if out.get('stop_pc') is not None:
        out['held_at_stop'] = held_alone(p, out['stop_pc'])     # after the end compare
    out['seconds'] = time.time() - t0
    if order and pred == BOOT0_ENTRY:
        ref = pimm_order(max(ORDER_N, len(out['pcs'])))
        for i, (a, b) in enumerate(zip(out['pcs'], ref)):
            if a != b:
                out['order_diff'] = (i, a, b)
                break
        out['order_n'] = min(len(out['pcs']), len(ref))
    if rec is not None:
        out['ckpt_dir'] = rec.finish(summary(out))
    return out


def loop(p, m, limit=LIMIT, verbose=False, guard=None, catch=(), idle=None, ckpt=None, out0=None,
         pcs=True):
    """the counted steps from (p, m) until a stop or the limit -> out.
    guard(pc): None, or a stop reason checked before each step
    (f4_segments: the projection's limits); catch: more exceptions of
    the held words' run taken as a ref/pu stop (f4_segments: Exception,
    an engine error on a projected state is a stop, not a crash); ckpt:
    an f4_ckpt.Recorder (saves where f4_ckpt.due says);
    out0: the counts a checkpoint carries (matched, words, kinds); pcs:
    keep each instruction's address in out['pcs'] (boot0's order check,
    f4_segments; --boot does not keep them, 19M of them)"""
    caught = (PU.Unmodelled, KeyError) + tuple(catch)
    caught_cmp = tuple(catch)
    out = dict(matched=0, words=0, kinds={}, stop=None, order_diff=None, pcs=[])
    if out0:
        out.update(matched=out0['matched'], words=out0['words'], kinds=dict(out0['kinds']))
    step_no = CK.STEP
    while out['matched'] < limit:
        pc = m.npc
        n = out['matched']
        step_no[0] = n
        if ckpt is not None and CK.due(n):
            ckpt.save(n, p, m, out, events_state())
        if guard is not None:
            why = guard(pc)
            if why:
                out['stop'] = ('start', n, pc, '-', why)
                break
        if pc == IDLE_CELL and m.s.mem.get(pc) == EXEC_SELF:
            # owner decisions 19, 20, 22: at the idle goal, boot/0's first
            # arrival takes the FEP's reply and the OURS wake; otherwise
            # (boot0, or no event left) the run stops at the idle goal
            # F4 nineteenth milestone: an event the packet arm left pending
            # (its budget exit, (10 : 9) + 1 & f zero: pstr bit 20 and
            # slit_check still set) is taken by the idle goal's execute,
            # as at the first arrival; only with none pending is it the
            # stop (decision 19's "no event pending"; boot0 unchanged).
            # Injection 'idle_pending_stop' (the old rule: stop anyway)
            pending = m.s.flags.get('slit_check') and m.s.w1f[1] & (PSTR_NET | PSTR_PKT | PSTR_ALARM) \
                and not IDLE_PENDING_STOP[0]
            want = reply_wanted(m) if idle == BOOT_ENTRY and not pending else None
            if REPLY_ONCE[0] and EVENTS.get('replied'):
                want = None
            held = None
            if idle == BOOT_ENTRY and want and want[1] is None:
                EVENTS['replied'] = EVENTS.get('replied', 0) + 1
                held = deliver_reply(p, m)
            if held:
                out['stop'] = ('idle', n, pc, 'execute', 'the idle goal: %s' % held)
                out['stop_pc'] = pc
                break
            elif idle == BOOT_ENTRY and want and want[1] is None:
                pass
            elif idle == BOOT_ENTRY and pending:
                pass
            elif idle == BOOT_ENTRY and not want and fire_alarm(p, m):
                pass            # (no command connected, an alarm armed)
            elif want:
                out['stop'] = ('idle', n, pc, 'execute', 'the idle goal: %s' % want[1])
                out['stop_pc'] = pc
                break
            else:
                out['stop'] = ('idle', n, pc, 'execute',
                               'the idle goal (decision 19), no event pending%s'
                               % (' (boot0 pinned here, decision 22)' if idle == BOOT0_ENTRY else ''))
                out['stop_pc'] = pc
                break
        cell = m.s.mem.get(pc)
        try:
            name = m.step()
        except (pimf.Unreached,) + tuple(catch) as e:
            out['stop'] = ('pimf', n, pc, m.dec.get((cell[0], cell[1] >> 24 & 255), ('?',))[0]
                           if cell else '?', str(e) if isinstance(e, pimf.Unreached)
                           else '%s: %s' % (type(e).__name__, e))
            out['stop_pc'] = pc
            break
        p.ir, p.pc = p.mem.get(pc), pc
        p.r[ST.R_PC] = ST.a_stage_r04(pc)
        try:
            dname = SU.decode(p)
            w = p.run(SU.setup(p, dname), limit=U3.STEP_LIMIT.get(SU.base(dname), 2000))
        except caught as e:
            out['stop'] = ('ref/pu', n, pc, name, str(e) if isinstance(e, (PU.Unmodelled, KeyError))
                           else '%s: %s' % (type(e).__name__, e))
            break
        try:
            diffs = compare_step(m, p, pc)
        except caught_cmp as e:
            diffs = ['the compare failed: %s: %s' % (type(e).__name__, e)]
        if diffs:
            # F4_NDIFF: how many differences the stop line names (6);
            # F4_TRACE: print the held words' microaddresses at the DIFF
            # (a diagnostic, F4 twenty-third milestone)
            out['stop'] = ('DIFF', n, pc, name, '; '.join(diffs[:int(os.environ.get('F4_NDIFF', 6))]))
            if os.environ.get('F4_TRACE'):
                print('TRACE %s' % ' '.join('%04x' % u for u, _x in p.trace))
            break
        if os.environ.get('F4_TRACE_AT') and str(n) in os.environ['F4_TRACE_AT'].split(','):
            print('TRACE %d %s R11 %r R1b %r' % (n, ' '.join('%04x' % u for u, _x in p.trace), p.r.get(0x11) if hasattr(p.r, 'get') else p.r[0x11], p.r.get(0x1b) if hasattr(p.r, 'get') else p.r[0x1b]))
        if ckpt is not None:
            CK.note(n, p.trace, name)
        out['matched'] += 1
        out['words'] += w
        out['kinds'][name] = out['kinds'].get(name, 0) + 1
        if pcs:
            out['pcs'].append(pc)
        if verbose:
            print('ok   %6d %08x %-28s %4d words' % (n, pc, name, w))
        # the run's logs grow without bound: only this step's are read
        del p.trace[:]
        del p.cycles[:]
        del p.writes[:]
        del p.sreg_log[:]
        del p.mcf_log[:]
    return out


def summary(out):
    s = out['stop']
    return dict(matched=out['matched'], words=out['words'], kinds=len(out['kinds']),
                stop=s and (s[0], s[1], '%08x' % s[2], s[3]),
                order_diff=out['order_diff'] and out['order_diff'][0],
                end_diff=out['end_diff'], held=out.get('held_at_stop'))


# -- injections: each breaks one thing the compare must see ----------------
INJECT_FNS = {}


def injection(name):
    def deco(fn):
        INJECT_FNS[name] = fn
        return fn
    return deco


@injection('set_integer_plus1')
def _inj_set_integer():
    """pimf's set_integer writes c16 + 1 (the written-cells compare: mem)"""
    orig = pimf.ROUTINES['set_integer']

    def bad(m):
        orig(m)
        a = m.R(0x10)[1] + m.x
        m.setM(a, (pimf.INT, m.c16 + 1))
    pimf.ROUTINES['set_integer'] = bad


@injection('no_written_cells')
def _inj_no_written():
    """the compare reads no written cell, and pimf's set_integer is off by
    one: only the end-of-run memory compare can see it"""
    _inj_set_integer()
    global compare_step
    orig = compare_step

    def blind(m, p, pc):
        m.log['mem'].clear()
        del p.writes[:]
        return orig(m, p, pc)
    compare_step = blind


def _off(name):
    def fn():
        F4_OFF.add(name)
    fn.__doc__ = 'F4 reading %s left out' % name
    return fn


for _n in ('shift', 'prior', 'jr', 'multiway'):
    injection('f4_%s_off' % _n)(_off(_n))


@injection('f4_jr_plus1')
def _inj_jr_plus1():
    """1f09 writes jr + 1 (a WRONG VALUE: the next size-class entry)"""
    orig = PU.PU.commit

    def commit(self, c):
        if c['micro_pc'] == 0x1f09:
            c['sregw'] = [(n, (v[0], v[1] + 1) if n == 'jr' and isinstance(v, tuple) else v)
                          for n, v in c['sregw']]
        return orig(self, c)
    PU.PU.commit = commit


@injection('sve_chain2_tdar_0d93')
def _inj_chain2_tdar_0d93():
    """F4 twenty-seventh milestone, the rival 2 of decision 35: 0d94's case
    on tag 09, the TGIF 3 tag 0d93 writes (TDAR := the TGT column 5 byte of
    tag 09, set at 0d93), not 0dc0's held set-up"""
    orig = PU.PU.step

    def step(self, upc):
        if upc == 0x0d94:
            self.tdar = (len(self.trace) - 1, self.tgt[5][0x09])
        return orig(self, upc)
    PU.PU.step = step


# F4 second milestone: each word-scoped reading, set-up form and FINDING
# the run adds (F4_STROP, F4_FORMS, F4_FOLLOW) left out, and each new pimf
# arm turned off (pimf.INJECTED; ref/pimf/f4.py and the arms marked "F4
# second milestone")
for _n in [t[0] for t in F4_STROP] + list(F4_FORMS) + list(F4_FOLLOW) + list(F4_SETUP) + ['ss_v2t']:
    injection('off_%s' % _n)(_off(_n))


def _pimf_inj(name):
    def fn():
        pimf.INJECTED.add(name)
    fn.__doc__ = 'pimf injection %s' % name
    fn.pimf_name = name     # f4_ckpt: a --boot run of it may resume from a checkpoint
    return fn


# the harness's events (F4 thirty-third milestone), asked as pimf's arms are so
# that f4_ckpt knows when each first decides:
#   alarm_off         the alarm never goes off
#   alarm_time_still  its event without the timer moving on
#   disconnect_off    the FEP never disconnects or identifies
#   fep_event_off     the FEP's scripted events (the login) never come
for _n in ('alarm_off', 'alarm_time_still', 'disconnect_off', 'fep_event_off'):
    injection(_n)(_pimf_inj(_n))


for _n in ('strop_low_first', 'strop_r03_zero', 'to_proc_cell13_off', 'to_proc_any_pe',
           'suspend_13_14_off', 'suspend_link_off', 'sonv_bound_ref_off', 'read_hooked_off',
           'wait_atom_reg_x', 'bind_hook_off', 'wait_vect_pass_off', 'collect_v2_off',
           'collect_v3_off', 'wmv_int_off', 'prs_other_reg_off', 'read_refx_atomic_off',
           'two_ref_off', 'crr_tag_goal', 'walk_r03_plain', 'wait_unbound_off',
           'put_int_no_sign', 'merger_vect_off', 'enq_slit_bit18', 'eex_slit_label',
           'proceed_empty_off', 'collect_v6_off', 'put_vector_off', 'scsi_fep_off',
           'scsi_fep_goal_ref', 'create_shoen_off', 'create_shoen_no_weight',
           'create_shoen_r03_off', 'gv_var_var_off', 'gv_var_var_swap', 'gv_hook_var_off',
           'gv_hook_var_swap', 'new_atom_slow_off', 'fp_park_off', 'shoen_ref',
           # F4 eleventh milestone
           'new_atom_defer_off', 'new_atom_r13_cell14', 'new_atom_var_zero', 'sized_refill_off',
           'sized_refill_seven', 'gv_vv_refx_off', 'gv_vv_refx_plain', 'free_pop_vect0x_off',
           'slit_refill_off', 'start_shoen_off', 'start_shoen_weight_off', 'start_shoen_w10_off',
           'start_shoen_w10_nil',
           # F4 twelfth milestone (shoen.packet_event_arm)
           'pk_arm_off', 'pk_load_off', 'pk_wtc_off', 'pk_req_type', 'pk_bitmap_off',
           'pk_report_started', 'asr_arm_off', 'asr_borrow_off', 'asr_weight_off',
           # F4 thirteenth milestone (shoen._pk_supply_resource, the second
           # %request_resource shape, the arm's exit with pstr bit 16)
           'sr_arm_off', 'sr_flag_off', 'sr_resume_off', 'sr_rerequest_off', 'sr_cc_off',
           'rr_supply_off', 'pk_exit_high_off',
           # F4 fourteenth milestone (f4.apply_1aa6)
           'apply_off', 'apply_free_off', 'apply_prio_r12', 'apply_crr_off', 'apply_args_rev',
           # F4 fourteenth milestone, the runs past 2f1
           'proceed_crr_goal', 'enq_cell13_off', 'egx_cached_off', 'smv_mhook_o_off',
           'push_prio_nonempty_off', 'push_prio_same_off', 'supply_atom_off', 'supply_wake_off',
           'pv1_refill_off', 'ns_r1b_refill_off', 'to_proc_susp_refill_off', 'apply_mrb_atom_off',
           'merger_close_off', 'merger_close_r16_off', 'gi_hook_off', 'import_hash_noshift',
           'ss_packet_ident_old', 'asr_parent_req_off', 'asr_parent_pending_off',
           'fp_load_low_off', 'merger_vect_push_off', 'new_atom_refill_off',
           'new_atom_cell13_off', 'smv_unbound_o_off', 'merge_refill_r03',
           # F4 fifteenth milestone (the seven packets, allow, the child switch)
           'pk_multi_off', 'pk_ring_more_off', 'pk_append_off', 'pk_short_off',
           'pk_short_flag_off', 'sr_distribute_off', 'sr_dist_flag_off', 'allow_arm_off',
           'allow_state_off', 'allow_report_added', 'fp_switch_off', 'fp_switch_nosave',
           'fp_vect3o_same_off', 'shoen_refill_off', 'pk_budget_off',
           'suspend_arm_off', 'rr_supply_s1_off',
           'fp_vect3o_off',
           # F4 sixteenth milestone (decisions 19-22: the wake, the FEP's
           # SCSI reply, the D-code vector goal, boot/0 past 202)
           'exec_slit_zero_off', 'net_receive_off', 'scsi_status_off', 'scsi_complete_off',
           'scsi_goal_order', 'scsi_pool_off', 'gv_hook_chain_free_off', 'gv_atoms_equal_off',
           'gbv_vect_dcode_off', 'new_string_top_off', 'sized_refill4_off', 'sized_refill5_off',
           'suspend_refill_off', 'wait_nil_unbound_off', 'velem_deref_free_off', 'me_atom_off',
           'collect_v5_off', 'prs_long_raise_off',
           # F4 seventeenth milestone (decision 23: the long vector reused in
           # place, and the route past it)
           'sve_old_unbound_off', 'merger_out_mhook_off', 'wait_nil_undf_self_off',
           'collect_long_off', 'me_int_off', 'string_fail_int_off', 'new_string_r1b_off',
           'wait_value_str_fail_off', 'rv_free_retag_off',
           # F4 eighteenth milestone (decision 25: a suspended body built-in)
           'bb_suspend_off', 'bb_susp_hook_old', 'bb_susp_r04_one', 'bb_susp_refill_off',
           'so_suspend_off', 'so_elem_ref_off', 'gv_var_chain_free_off', 'bb_susp_dcode_parent',
           # F4 nineteenth milestone (decisions 26-28, 13: the general FEP
           # command, the WRITE's reply, the waiting READ, the woken goals)
           'scsi_fep_tail_const', 'scsi_fep_data_off', 'scsi_fep_free_tag_old',
           'scsi_fep_queue_off', 'scsi_fep_cdb_const', 'scsi_fep_sent_off', 'scsi_fep_w10_7',
           'scsi_next_off', 'scsi_complete_dir1_off', 'wint_hooked_off', 'wait_ref_intx_off',
           'pmv_hook_off', 'merger_close_k_off', 'gv_merger_nil_off', 'cval_v4_off',
           'wait_chain2_off', 'rv_chain2_off', 'so_copy_off',
           # F4 twentieth milestone (decision 30: the READ's data-in reply)
           'scsi_deq_last_off', 'scsi_data_in_off', 'scsi_complete_dir2_off',
           'scsi_complete_copy_off', 'scsi_data_in_count_off', 'nv_operand_off', 'pmvar_refo',
           # F4 twenty-first milestone (decision 31: body built-ins on an
           # unbound or hooked x; the woken goals)
           'ba_unbound_off', 'ba_hooked_off', 'bb_susp_hookx_off', 'bb_susp_hooked_off',
           'sve_unbound_off', 'refx_intx_off', 'nv_small_off', 'wint_refx_intx_off',
           'cval_head_stamp_off', 'cval_refo_strg_off', 'gv_vect_dcode_off',
           'gv_ints_equal_off', 'smv_hook_o_off', 'gv_var_mhook_off', 'cval_v3_off',
           'new_string_top424_off', 'cval_strg_off', 'scsi_queue_r03_13',
           'pv2_pop2_off', 'cval_v2_off', 'soc_refo_mrb_off', 'get_nil_hook_off',
           'big_refill_off', 'egp_below_raise', 'gbv_chain2_free_off',
           'wait_nil_refo_off', 'enq_tag_r10', 'goal_ext_off', 'rv_unbound_retag_off',
           'cval_strg0_off', 'wait_nil_refo_fail_off', 'clist_stamp_off',
           'wait_nil_list_fail_off', 'wint_hooked_refx_off', 'scsi_copy_off',
           'gi_chain2_free_off', 'read_refx_refo_off',
           'r1a_refill_off', 'pmv_refx_hook_off', 'get_nil_merger2_off', 'wc_refo_off', 'wait_value_refo_int_off', 'cpfm_r03_three', 'egp_same_off', 'wake_same_entry_off', 'wake_other_entry_off', 'slit_crr_goal', 'wake_nonempty_off', 'pmv_refx_undf_off', 'nv_class8_off', 'gv_var_hook2_off', 'sonv_refo_atomic_off', 'new_string_r1b11_off', 'gv_vv_chain2_off', 'gbv_hook_chain2_free_off', 'wait_value_same_r03', 'soni_hooked_refx_off', 'wait_value_ref_fail_off', 'cv2_r1a_tag_keep', 'new_string_class8_off', 'wait_value_content_fail_off', 'eex_crr_goal',
           # F4 twenty-third milestone (set_string_element's operand-3
           # suspension, the woken D-codes' sizes, decision 25 / 31 for
           # b_and / b_or / new_instruction, the vector version record)
           'bb_suspend_pos3_off', 'bb_suspend_prior_off', 'bb_suspend_pos2_off',
           'cval_strg_class_minus1', 'cval_strg_r1b_off', 'sized_refill6_off',
           'sized_refill7_off', 'sized_refill8_off', 'rv_refo_atomicx_off',
           'cv_long_r1b_off', 'nv_top_ceb_off', 'nv_top_past_cell', 'bve_refo_atomic_off',
           'bve_refo2_off',
           'string_fail_atom_off', 'nv_r1b_off', 'ni_hooked_off', 'gv_y_hookx_mark',
           'rv_shared_rows_off',
           'ba_y_unbound_off', 'cval_long_off', 'rv_shared_off', 'ni_unbound_off', 'nv_class_b_off', 'big_refill_b_off', 'cv_long_b_off', 'exec_runout_off', 'wint_refo_intx_off', 'soni_refo_intx_off', 'soni_refx_ptr_off', 'bo_refo_mrb_on_off', 'scsi_cmd_vectx_off', 'scsi_copy_out_too', 'gv_vv_xrefx_off', 'gv_xrefx_hook_var_off', 'merger_out_hookx_off', 'rv_shared_1c_off',
           # F4 twenty-fourth milestone (decision 33's run-out arm, the long
           # vectors of 32 / 128, new_vector 32, a 12-argument goal)
           'runout_off', 'runout_no_request', 'runout_no_charge', 'nv_class_a_off',
           'cv_long_c_off', 'cv_long_a_off', 'goal_ext2_off', 'new_module_off',
           'nm_r1a_off', 'runout_r06',
           # F4 twenty-fifth milestone
           'bshl_unbound_off', 'bshr_unbound_off', 'bshl_hookx_off', 'rv_hookx_off',
           'read_refx_mod_off', 'nv_top_58f_off', 'si_no_sign',
           'sonl_chain2_free_off', 'rv_chain2_strg_off', 'bve_refo_atomicx_off',
           'nv_class_d_off', 'cv_long_8_off', 'nm_r1f_stamp',
           'nv_small6_off', 'nv_small6_r03', 'exec_runout2_off',
           'runout_r0e_off', 'nv_top_464_off', 'nv_class_d_9f_off',
           'nv_class_a17_off', 'nv_class_rule_off',
           'nv_small4_off', 'nv_top_10f_off', 'wv_content_last_r03',
           'nv_top_rule_off', 'rv_chain2_atomicx_off',
           # F4 twenty-sixth milestone (decision 34, the XR shadow)
           'xr_shadow_off', 'wv_last_xr_r19', 'xr_rv_off', 'xr_rv_tag', 'xr_rv_chain2_first',
           'xr_wv_fail_r19',
           # F4 twenty-sixth milestone, the run past 2730960
           'runout_budget_off', 'runout_budget_clear', 'runout_fp_state_low16_off',
           'w10_arm_top12', 'nm_long_off', 'nm_long_r03_cdesc', 'nv_class9_off',
           'di_len_rule_off', 'ns_top_rule_off', 'cval_strg_rule_off', 'cval_refo_long_off',
           'cval_refo_long_stamp', 'cv_long_d_off', 'egp_nonempty_off', 'gv_vv_xx_off',
           # F4 twenty-seventh milestone (decision 35 and the run past 13474512)
           'sve_chain2_off', 'bb_suspend_chain2_off', 'bve_refo_refx_unbound_off',
           'rv_refo_refx_unbound_off', 'rv_refx_hookx_off', 'sonl_chain2_unbound_off',
           'sonl_refx_hookx_off', 'goal_ext12_off', 'rv_refx_chain_off',
           # F4 twenty-eighth milestone (the merger reuse arm's loop and the
           # run past 13476457)
           'merger_reuse_loop_off', 'merger_reuse_loop_keep', 'sonl_refx_atomx_off',
           'sve_chain2_bound_off', 'wake_many_other_off', 'xr_sonv_off', 'xr_carry_wint_off',
           'xr_carry_rv_off', 'bve_refo2_unbound_off', 'gv_hook_chain2_free_off',
           'gv_vv_xchain2_off', 'gv_vh_xchain2_off', 'gat_hook_chain2_free_off',
           'sonv_refx_hookx_off', 'rv_refo_refx_atomic_off', 'wait_refx_hookx_off',
           'bve_refo_refx_atomic_off', 'bve_refo_vect3_off', 'rv_shared_chain3_off',
           'smv_refx_undf_off', 'wait_refo_hookx_off', 'smv_refx_hookx_off', 'bve_refx_atomic_off',
           'wait_ref_atomx_off', 'sonv_refo_hookx_off', 'gv_hook_chain3_free_off', 'nv_small1_off',
           'bve_refo_unbound_off', 'bve_refo_hookx_off', 'bsub_hookx_off', 'gv_xrefx_var_hook_off', 'gv_vv_xychain2_off', 'ns_class_b_off', 'gv_value_ychain2_free_off', 'gv_value_ychain3_free_off', 'gv_vv_chain3_off', 'gv_hook_value_ychain2_free_off', 'bve_refo_vect1_off', 'exec_runout_neg_off', 'proceed_runout_neg_off',
           # F4 twenty-ninth milestone
           'wake_mixed_off', 'gv_xrefx_hook_yrefx_off', 'gv_hook_xchain2_var_off',
           'gv_xx_hook_var_off', 'wait_value_atoms_fail_off', 'rv_refx2_atomic_off', 'cval_strg_big_off',
           # F4 thirtieth milestone
           'big_refill_d_off', 'cv_long_page_off', 'fp_load_eq_off',
           'gv_xchain2_var_hook2_off', 'host_room_floor', 'nv_small5_off',
           'xr_carry_rv_refx_off', 'runout_fp_precheck_off',
           # F4 thirty-first milestone
           'runout_fp_vect3o_off', 'so_w10_off', 'ns_class_cd_off',
           'bve_refo2_flt_off', 'string_fail_flt_off',
           'enq_w10_off', 'susp_w10_off', 'susp_slit_arm_off',
           # F4 thirty-second milestone
           'bve_refo_vect4_off', 'nv_small0_off', 'exec_runout0_off',
           'bve_refo_vect0_off', 'gv_xrefx_var_yrefx_off',
           'gv_var_chain3_free_off', 'rv_chain2_refx_atomic_off',
           'rv_shared_1a_off', 'sderef_64', 'scsi_wait_r0e_off',
           'cv_long_page_edge_off', 'runout_before_slit_off',
           'runout_exit_high_off', 'nv_class7_off', 'soc_w10_off',
           # F4 thirty-third milestone
           'rv_chain2_unbound_off', 'sonv_w10_after', 'sonl_w10_off', 'new_atom_w10_off',
           'supply_w10_off', 'console_w10_off', 'put_vector_w10_off', 'bve_refo2_strg_off',
           'egx_w10_off', 'read_eagerly_w10_off', 'egp_w10_off', 'susp_multi_w10_off',
           'merge_w10_off', 'so_susp_w10_off', 'to_proc_w10_off', 'create_shoen_w10_off',
           'wv_refo_int_fail_off', 'wv_refo_int_direct_off', 'runout_budget_high_off',
           'suspend_empty_arm_off', 'import_weight_carry_off', 'pk_return_wtc_off',
           'export_borrow_off', 'wv_atoms_same_off', 'unbound_w10_off'):
    injection('pimf_%s' % _n)(_pimf_inj(_n))


# F4 thirty-third milestone: the arms the run past 146,682,101 met; each
# name's first instruction on ipl:boot/0 is in its INJECT row (or in the
# f4.md section's "not discriminated" list)
for _n in (
    'addx_y_unbound_off', 'alarm_arm_off', 'allow_hook_off', 'allow_running_off',
    'allow_supply_off', 'apply_deref0_off', 'apply_deref_long_off', 'apply_deref_off',
    'apply_free1_off', 'apply_free_stamp', 'apply_high_prio_off', 'apply_long_off',
    'apply_mrb_off', 'apply_packet_off', 'arm_budget_top_old', 'arm_high_req_off',
    'arm_high_top_old', 'arm_top_old', 'arm_vect3o_off', 'asr_dormant_off', 'asr_new_y',
    'asr_running_off', 'b_string_mrb_off', 'b_vector_copy', 'bb_susp_dcode_next',
    'bignum_empty_copy', 'bignum_ref_off', 'bind_code_mark', 'bo_chain2_off',
    'bve_refo_code_off', 'bve_refo_empty_off', 'bve_refx_var_off', 'bve_rows_off', 'c2p_off',
    'code_vect_off', 'collect_v0_off', 'collect_v1_off', 'console_int_off',
    'create_shoen_range_lo', 'create_shoen_ring_off', 'create_shoen_susp_off',
    'create_shoen_two_off', 'cval_chain2_var_off', 'cval_code_off', 'cval_refo_v0_off',
    'cval_refo_v1_off', 'cval_refo_v2_off', 'cval_refo_v3_off', 'cval_refo_v4_off',
    'cval_refo_v6_off', 'cval_strg1_off', 'cval_v1_stamp_off', 'cval_v5_off', 'di_tail_off',
    'eex_runout_off', 'eex_slit_cached_off', 'eex_slit_cached_w10_off', 'egp_slit_off',
    'egx_slit_off', 'entry_below_event', 'exec_runout_neg4_off', 'exec_slit_long14_off',
    'exec_slit_long_off', 'exported_var_off', 'fp_runs_whole', 'gbv_chain2_head_stamp',
    'gbv_hook_chain3_off', 'gbv_list_dcode_off', 'gbv_list_dcode_ref_off', 'gbv_long_dcode_off',
    'gbv_vect_mrb_off', 'gc_hook_off', 'get_nil_chain2_off', 'get_nil_hook2_off',
    'get_nil_merger_refx_off', 'get_nil_nil_off', 'goal_ext4_off', 'goal_ext5_off',
    'goal_ext6_off', 'goal_ext_long_off', 'guard_code_off', 'guard_code_pos',
    'guard_module_off', 'guard_module_whole', 'gv_hook_chain2_order_off',
    'gv_hook_chain3_x_off', 'gv_hook_var_ychain_off', 'gv_hookx_var_ref_off',
    'gv_list_dcode_off', 'gv_merger_chain2_var_off', 'gv_merger_nil_chain2_off',
    'gv_merger_nil_direct2_off', 'gv_merger_value_first_off', 'gv_merger_value_free_off',
    'gv_merger_var_off', 'gv_merger_x_stamp', 'gv_merger_yvalue_free_off',
    'gv_mhook_chain2_order_off', 'gv_mhook_var_off', 'gv_mhook_xchain2_var_off',
    'gv_refx_atomicx_off', 'gv_var_hook3_off', 'gv_var_mhook2_off', 'gv_xx2_hook_var_off',
    'gv_xx_var_hook_off', 'hash_atomic_off', 'hoc_ref_off', 'iy_intx_off', 'many_refx_off',
    'me_empty_off', 'merger_chain3_off', 'merger_close_chain3_off', 'merger_close_merger_off',
    'merger_goal_fp_off', 'merger_other_fp_off', 'merger_out_chain_off',
    'merger_out_merger1_off', 'merger_out_merger_off', 'merger_push_nonempty_off',
    'merger_tail_list_off', 'merger_tail_nil_off', 'merger_tail_ref_nil_off',
    'merger_tail_refvect_off', 'merger_tail_vect_off', 'merger_vect3_off',
    'merger_vect_elem_value_off', 'merger_vect_first_direct_off', 'merger_vect_first_list_off',
    'merger_vect_first_nil_off', 'merger_vect_first_vect_off', 'merger_vect_n_off',
    'merger_x_tail_off', 'mhook_mid_hook_off', 'mhook_mid_older_off',
    'mhook_mid_record_hook_off', 'mhook_mid_record_off', 'mhook_other_entry_off',
    'mhook_static_walk', 'module_vect_off', 'mv_chain2_off', 'mv_refo_intx_free',
    'mv_refx_mhook_off', 'ns_r19_refill_off', 'nv_class10_off', 'nv_top_header_first',
    'p2c_suspend_off', 'pk_budget_high_off', 'pk_exception_fp_kept', 'pk_exception_off',
    'pk_high_off', 'pmv_chain2_hook_off', 'pmv_chain2_merger_off', 'pmv_mod_off',
    'pmv_refo_code_off', 'pmv_refx_mhook_off', 'pmv_refx_ptr_off', 'prs_copy_r03_off',
    'psc_refo_off', 'push_prio_lower_off', 'pv_r1b_refill_off', 'raise_data_ref_off',
    'raise_data_value_off', 'raise_off', 'raise_r06_off', 'raise_w10_info',
    'read_refx_vect_off', 'rv_chain2_mghok_off', 'rv_chain2_refx_hook_off', 'rv_shared_01_off',
    'rvwd_mod_off', 'scsi_absent_off', 'scsi_absent_result', 'scsi_disconnect_off',
    'scsi_identify_off', 'scsi_queue_r0e', 'scsi_where_w10_off', 'set_timer_off',
    'slit_unlink_off', 'smv_chain2_off', 'smv_refo_refx_mhook_off', 'so_elem_chain2_off',
    'so_elem_strgx_off', 'soc_chain2_off', 'soc_refx_mrb_off', 'soc_vecto_off',
    'sona_refo_intx_off', 'sona_refx_vecto_off', 'soni_chain2_off', 'sonl_chain2_list_off',
    'sonl_chain_n_list_off', 'sonl_chain_unbound_off', 'sonl_intx_off', 'sonl_refo_atomx_off',
    'sonl_refo_refx_unbound_off', 'sonv_reroot_off', 'sr_second_child_off',
    'start_shoen_chain2_off', 'start_shoen_ref_off', 'start_shoen_unbound_off',
    'start_shoen_y_off', 'string_fail_list_off', 'string_fail_listx_off',
    'string_fail_vect_off', 'supply_full_off', 'supply_no_pe_off', 'susp_ext_long_off',
    'sve_copy2_off', 'sve_copy_off', 'sve_copy_ref_off', 'sve_copy_walk_off',
    'sve_diff_body_off', 'sve_diff_off', 'sve_index_ref_off', 'sve_old_chain2_off',
    'sve_old_chain_n_off', 'sve_old_hook_off', 'sve_old_mhook_off', 'sve_old_refo_atomicx_off',
    'sve_old_refo_mrb_off', 'sve_old_refx_off', 'sve_old_refx_unbound_off',
    'sve_old_version_ref_off', 'sve_version_off', 'system_timer_off', 'system_timer_r0e_off', 'velem_x_unbound_off', 'bo_refo_code_off', 'to_proc_high_prio_off',
    'to_proc_refo_off', 'to_proc_susp_hook_off', 'to_proc_susp_mid_off', 'to_proc_susp_off',
    'to_proc_susp_short_off', 'to_proc_susp_w10_off', 'two_refx_off', 'unbound_off',
    'unbound_refx_off', 'velem_chain2_off', 'velem_chain2_value_off', 'velem_chain2_var_off',
    'velem_intx_off', 'velem_mrb_kept_off', 'velem_refx_atom_off', 'velem_refx_int_off',
    'velem_walk_off', 'wait_chain2_strg_off', 'wait_intx_off', 'wait_refx_chain2_hook_off',
    'wait_refx_chain2_off', 'wait_refx_code_off', 'wait_refx_keep_off', 'watom_chain_note_off',
    'watom_direct_mrb_off', 'watom_fail_off', 'watom_int_fail_off', 'watom_list_fail_off',
    'watom_ref_code_off', 'watom_ref_mrb_off', 'watom_refo_atom_off', 'watom_refo_list_off',
    'watom_refo_vect_off', 'watom_refx_atomx_off', 'watom_refx_fail_off', 'watom_vect_fail_off',
    'wint_direct_mrb_plus1', 'wint_neg_equal_off', 'wint_ref_pointer_plus1',
    'wint_refx_chain2_off', 'wl_refo_atom_off', 'wmv_code_off', 'wmv_mod_off',
    'wmv_refo_code_lost', 'wmv_refx2_off', 'wmv_refx_code_off', 'write_int_no_sign',
    'wv0_refo_off', 'wv_atom_other_off', 'wv_int_other_off', 'wv_intx_off',
    'wv_ref_strg_free_off', 'wv_tags_differ_off', 'wv_vectors_atom_off', 'wv_vectors_fail_off',
    'wv_vectors_off', 'wv_x_ref_off', 'wv_xchain2_strg_off', 'wv_xref_strgx_off',
    'wv_xrefx_intx_off', 'wvect_refo_off', 'wvect_refo_x_off', 'wvn_refo_fail_off',
    'wvn_refo_size_off', 'xr_carry_exec_off', 'xr_otherwise_off', 'xr_proceed_off',
    'xr_soni_off'):
    injection('pimf_%s' % _n)(_pimf_inj(_n))


def _switch_inj(name, cell, doc):
    def f():
        cell[0] = True
    f.__doc__ = doc
    injection(name)(f)


_switch_inj('gmi_unset', GMI_UNSET, "GMI's initial flag left without a value (60c7)")
_switch_inj('toproc_mar1_off', TOPROC_STALE, "ODSF 3's head register not loaded (enqueue_goal_to_processor)")
_switch_inj('dcode_to_proc_unlaid', NO_DCODE_TO_PROC, "the D-code words 2ff, 272-276 (OURS) not laid")


@injection('pmp_pes_zero')
def _inj_pmp_pes_zero():
    """cell a0, the node count, back to {INT, 0} (one PE is 1)"""
    import u3_goals
    u3_goals.PARAM_A0 = (0, 0)


@injection('odpf2_unbound_row7')
def _inj_odpf2_unbound_row7():
    """decision 31's rival row: entry | 7 (the jump to the illegal-x exit
    2975, family (A)'s row 4 vs 7 question) instead of entry | 4 ('call
    0d87')"""
    SU.ODPF2_UNBOUND_ROW = 7


@injection('odpf0_refx_row0')
def _inj_odpf0_refx_row0():
    """decision 32's rival: the entry (3278, the own row's freeing walk,
    MAR1 := the REFx's pointer) instead of entry | 4"""
    SU.ODPF0_REFX_ROW = 0


@injection('odpf0_refx_mar1_stale')
def _inj_odpf0_refx_mar1_stale():
    """decision 32's S-stage MAR1 not given (STALE): write_marked_value's
    3241 reads [MAR1]"""
    SU.ODPF0_REFX_MAR1 = False


@injection('odpf0_refx_row3')
def _inj_odpf0_refx_row3():
    """decision 32's second rival: entry | 3 (327b, TGT column 0's byte for
    REFx), the other row's S-stage form"""
    SU.ODPF0_REFX_ROW = 3


@injection('sona_direct_mrp_true')
def _inj_sona_direct_mrp_true():
    """S_OTHER_ROW_MRP's rival: MRP true for an MRB-off operand held directly"""
    SU.S_OTHER_ROW_MRP_VALUE = True


@injection('sr_lz_sign')
def _inj_sr_lz_sign():
    """1020's alf_less_zero read as the sign bit alone (pu.ALF_LESS_ZERO_MODE
    'sign'): NOT caught (no overflow on either instance), not pinned"""
    PU.ALF_LESS_ZERO_MODE[0] = 'sign'


@injection('code210_unlaid')
def _inj_code210():
    """decision 11's code 210 not laid: the merger's goal reads memory never written"""
    NO_CODE210[0] = True


@injection('cell9_unlaid')
def _inj_cell9():
    """(10 : 9) not laid: the packet event arm's 4833 reads it unwritten
    (u3e_packet's event_arm stop)"""
    NO_CELL9[0] = True


@injection('ecr10_unlaid')
def _inj_ecr10():
    """ECR cell 10 not laid: proceed's run-out reads it unwritten at 219e
    (the twenty-third milestone's stop)"""
    NO_ECR10[0] = True


@injection('ecr3a_unlaid')
def _inj_ecr3a():
    """the timer cell 3a not laid: system_timer reads it unwritten at 2156"""
    NO_ECR3A[0] = True


@injection('ecr3a_one')
def _inj_ecr3a_one():
    """the timer cell 3a holds 1"""
    ECR3A_VALUE[0] = (pimm.INT, 1)


@injection('ecr10_bit0')
def _inj_ecr10_bit0():
    """ECR cell 10's bit 0 set (1801): 21a1 sets pstr bit 19 (the rival
    the value's bit 0 decides)"""
    global ECR10_VALUE
    ECR10_VALUE = (pimm.INT, 0x1001)


@injection('ecr10_bit11')
def _inj_ecr10_bit11():
    """ECR cell 10 as the cold start writes it (1800, decision 33's value):
    system_timer takes 2158-2159 and stops at 2159's CCF 1b"""
    global ECR10_VALUE
    ECR10_VALUE = (pimm.INT, 0x1800)


@injection('blt_unlaid')
def _inj_blt():
    """decision 8's builtin table not applied on the run (BLT_RULES off,
    32d2 / 3d2 not laid): new_atom's slow arm reads [32d2] unwritten"""
    NO_BLT[0] = True


@injection('scsi_pool_unbuilt')
def _inj_pool():
    """the SCSI command-record pool not built: scsi_command's pop at 61fd
    reads (10 : 5d) unwritten (the seventh milestone's stop)"""
    NO_POOL[0] = True


@injection('dcode_apply_unlaid')
def _inj_dcode():
    """decision 12's D-code cell 3f1 not laid: create_shoen's 4ef3 reads
    a word never written"""
    NO_DCODE[0] = True


@injection('apply_unlaid')
def _inj_apply():
    """decision 17's cells 2f1 / 212 and the A-stage rule not laid: both
    runs stop at 2f1 again (the thirteenth milestone's stop)"""
    NO_APPLY[0] = True


@injection('apply_cont_off')
def _inj_apply_cont():
    """decision 17's A-stage rule left out (the cells laid): the held apply
    leaves R04 = 2f2, raise's D-code cell, never written"""
    NO_APPLY_CONT[0] = True


@injection('new_atom_unlaid')
def _inj_new_atom():
    """decision 18's cells 2d2 / 213 and the A-stage rule not laid: both
    runs stop at 2d2 again (the fifteenth milestone's stop)"""
    NO_NEWATOM[0] = True


@injection('new_atom_cont_off')
def _inj_new_atom_cont():
    """decision 18's A-stage rule left out (the cells laid): new_atom
    leaves R04 = 2d3, opcode d3's D-code cell, never written"""
    NO_NEWATOM_CONT[0] = True


@injection('new_atom_getv_off')
def _inj_new_atom_getv():
    """decision 27's get_value left out: 2d2 := new_atom 0 (decision 18's
    form, A0 overwritten), 24b proceed: the goal's output variable is never
    bound"""
    NO_NEWATOM_GETV[0] = True


def _bb_inj(op, which, doc):
    def fn():
        which.add(op)
    fn.__doc__ = doc
    return fn


for _op, _d in BB_SUSPEND.items():
    injection('%s_susp_unlaid' % _d['name'])(_bb_inj(
        _op, BB_SUSPEND_OFF, "decision 25's cells for %s (32xx, 3xx, 2xx, the continuation) and "
        "the A-stage rule not laid: the run stops at the suspension again" % _d['name']))
    injection('%s_susp_cont_off' % _d['name'])(_bb_inj(
        _op, BB_SUSPEND_CONT_OFF, "decision 25's A-stage rule for %s left out (the cells laid): "
        "the D-code goes on at the next opcode's D-code cell, never written" % _d['name']))
    injection('%s_susp_getv_off' % _d['name'])(_bb_inj(
        _op, BB_SUSPEND_GETV_OFF, "decision 25's get_value for %s left out (proceed at once): "
        "the goal's output variable is never bound" % _d['name']))


@injection('idle_unlaid')
def _inj_idle():
    """decision 19's cell 202 (execute 0 to itself) not laid: both runs
    stop at 202 again, never written (the fifteenth milestone's stop)"""
    NO_IDLE[0] = True


@injection('unify_vector_unlaid')
def _inj_unify_vector():
    """decision 21's 21d body (VPIM _Dcode_vect_unifier) not laid: boot/0
    stops at 21d, never written"""
    NO_VECT_UNIFIER[0] = True


@injection('list_unifier_unlaid')
def _inj_list_unifier():
    """decision 21's 212 jump and 22f-23b body (VPIM _Dcode_list_unifier)
    not laid (NOT reached by either counted run: see the synthetic check)"""
    NO_LIST_UNIFIER[0] = True


@injection('wake_off')
def _inj_wake():
    """decision 20's boundary writes the reply but not pstr bit 19 /
    slit_check: boot/0 stops at 202 with the reply in the network area"""
    NO_WAKE[0] = True


@injection('reply_unlaid')
def _inj_reply():
    """decision 20's wake without the reply packets (decision 13: OURS
    bytes): the network receive finds nothing"""
    NO_REPLY[0] = True


@injection('host_drain_off')
def _inj_host_drain_off():
    """the thirtieth milestone's host drain off: the host entry fills, and
    the held words take the full-entry arm 469e"""
    NO_HOST_DRAIN[0] = True


@injection('reply_once')
def _inj_reply_once():
    """the nineteenth milestone's reply rule off: the reply laid at the
    first idle only (the sixteenth's): boot/0 stops idle with the WRITE
    connected"""
    REPLY_ONCE[0] = True


@injection('data_in_unlaid')
def _inj_data_in_unlaid():
    """decision 30 off: a Direction 2 command's reply not laid (the
    nineteenth milestone's stop, idle at 4722)"""
    DATA_IN_UNLAID[0] = True


@injection('data_in_words_zero')
def _inj_data_in_words_zero():
    """the data_in packet's words laid as 0 (not fep.py's answer)"""
    DATA_IN_ZERO[0] = True


@injection('data_in_status_only')
def _inj_data_in_status_only():
    """a Direction 2 reply without its data_in packet (status GOOD and
    COMMAND COMPLETE only)"""
    DATA_IN_STATUS_ONLY[0] = True


@injection('idle_pending_stop')
def _inj_idle_pending_stop():
    """the idle goal stops even with an event pending (the packet arm's
    budget exit left pstr bit 20 and slit_check set)"""
    IDLE_PENDING_STOP[0] = True


@injection('idle_proceed')
def _inj_idle_proceed():
    """202 laid as a proceed instead of decision 19's execute-self (the
    scout's other candidate, f4_ahead2 'idle_proceed')"""
    IDLE_PROCEED[0] = True


@injection('wake_no_slit')
def _inj_wake_no_slit():
    """decision 20's wake sets pstr bit 19 but not slit_check"""
    WAKE_NO_SLIT[0] = True


@injection('net_unlaid')
def _inj_net():
    """the held initialize's network table not laid: 46be reads [a1]
    never written (the eighth milestone's held stop)"""
    NO_NET[0] = True


@injection('peno_unlaid')
def _inj_peno():
    """the OURS peno cell (10 : 0) not laid: 4c6f reads it STALE"""
    NO_PENO[0] = True


@injection('strop_jr_plus1')
def _inj_strop_jr():
    """544a writes jr + 1 (a WRONG VALUE: the next op's arm of 5560)"""
    orig = PU.PU.commit

    def commit(self, c):
        if c['micro_pc'] == 0x544a:
            c['sregw'] = [(n, (v[0], v[1] + 1) if n == 'jr' and isinstance(v, tuple) else v)
                          for n, v in c['sregw']]
        return orig(self, c)
    PU.PU.commit = commit


@injection('pimf_big_off')
def _inj_big():
    """pimf's new_string without the 17..32-cell class"""
    pimf.INJECTED.add('new_string_big_off')


@injection('pimf_big_r1f')
def _inj_big_r1f():
    """pimf's big pop leaves R1f's tag (3363's retag dropped)"""
    import vector
    orig = vector._pop_big

    def bad(m, k):
        r1f = m.R(0x1f)
        c = orig(m, k)
        m.setR(0x1f, r1f)
        return c
    vector._pop_big = bad


@injection('order_skip')
def _inj_order():
    """pimm.py's order compare sees pimf's pcs shifted by one"""
    global pimm_order
    orig = pimm_order

    def shifted(n=ORDER_N):
        return orig(n)[1:]
    pimm_order = shifted


_LAST_RUN = [None]      # (p, m) where the last run() stopped


# -- SYNTHETIC cases at a reached instruction ------------------------------
# The counted run is stopped at instruction `at` (a real, carried state);
# each case changes some operands or cells there, in both machines alike,
# and runs the one instruction on both: pimf's routine (from the contract)
# and the held words.  The outcome per case:
#   equal       both ran; the boundary compare (compare_step) found nothing
#   exc-equal   pimf raises for the exception, the held words reach the
#               exception routine 1924 / 1925 (as synth_check's bodies)
#   DIFF / pimf-stop / held-stop   anything else (a FAIL unless pinned)
# MODEL-STARTED only in that the pre-state is the run's own; the change
# is SYNTHETIC (labelled per case).
SYN_FREE = 0xe0f00000       # synthetic strings: cells no run reaches (OURS)
EXC_ENTRIES = {0x1924, 0x1925}


def syn_string(cells, a, size, elems, mrb=False):
    """lay a string of `size`-bit elements at a: {CDESC, pad << 27 | type
    << 24 | words}, then the words (element 0 at the top) -> its word"""
    typ = {1: 0, 8: 3, 16: 4, 32: 5}[size]
    per = 32 // size
    words = (len(elems) + per - 1) // per
    pad = words * per - len(elems)
    cells[a] = (ST.CDESC, pad << 27 | typ << 24 | words)
    for k in range(words):
        w = 0
        for j in range(per):
            i = k * per + j
            w = w << size | (elems[i] if i < len(elems) else 0)
        cells[a + 1 + k] = (ST.INT, w & ST.M32)
    return (0x0f if mrb else 0x0e, a)


def syn_run(at, cases):
    """-> [(name, outcome, detail)]: each case (name, fn) where fn(p_an,
    p_mem) returns {('A', n) or ('M', a): value} to lay in both"""
    import copy
    out = run(limit=at, order=False)
    if out['matched'] != at:
        raise SystemExit('f4_count: the run stopped before %d: %s' % (at, out['stop']))
    p0, m0 = _LAST_RUN[0]
    res = []
    for name, fn in cases:
        p = copy.deepcopy(p0)
        st = copy.deepcopy(m0.s)
        for (kind, k), v in fn(dict(st.an), dict(st.mem)).items():
            if kind == 'A':
                p.an[k] = v
                st.an[k] = v
            elif kind == 'R':
                p.r[k] = v
                st.r[k] = v
            elif kind == 'F':           # a flag (F4 fifth milestone: SUSPF)
                p.flags[k] = v
                st.flags[k] = v
            elif kind == 'W':           # a W register, held words only (MC-F4 2027-01-01: W1b STALE)
                p.w[k] = v
            else:
                p.mem[k] = v
                st.mem[k] = v
        m = pimf.Machine(st, m0.npc)
        pc = m.npc
        perr = None
        try:
            m.step()
        except pimf.Unreached as e:
            perr = str(e)
        p.ir, p.pc = p.mem.get(pc), pc
        p.r[ST.R_PC] = ST.a_stage_r04(pc)
        herr = None
        del p.trace[:]
        del p.writes[:]
        try:
            dname = SU.decode(p)
            p.run(SU.setup(p, dname), limit=U3.STEP_LIMIT.get(SU.base(dname), 4000))
        except (PU.Unmodelled, KeyError) as e:
            herr = str(e)
        exc = [u for u, _w in p.trace if u in EXC_ENTRIES]
        if perr is None and herr is None:
            d = compare_step(m, p, pc)
            res.append((name, 'DIFF' if d else 'equal', '; '.join(d[:4])))
        elif perr is not None and 'exception' in perr and exc:
            res.append((name, 'exc-equal', 'pimf: %s; held: %04x' % (perr, exc[0])))
        elif perr is not None and herr is None:
            res.append((name, 'pimf-stop', perr))
        else:
            res.append((name, 'held-stop', '%s (pimf: %s)' % (herr, perr)))
    return res


def strop_cases():
    """string_operation at instruction 71 (SYNTHETIC; f4.md): the real
    shape with each of the 16 operations, then alignments, lengths, sizes,
    an overlapping S1 = S2, and the exceptions"""
    STROP_AT = 71
    cases = []

    def real(op):
        return lambda an, mem: {("A", 4): (ST.INT, op & ST.M32)}
    for op in range(16):
        cases.append(('op%d' % op, real(op)))

    def shape(op, p1, ln, p2, size=16, n1=32, n2=20, same=False, mrb1=False, mrb2=False,
              size2=None, vec=None):
        def fn(an, mem):
            ch = {}
            cells = {}
            e1 = [(i * 7 + 3) & ((1 << size) - 1) for i in range(n1)]
            e2 = [(i * 13 + 5) & ((1 << (size2 or size)) - 1) for i in range(n2)]
            s1 = syn_string(cells, SYN_FREE, size, e1, mrb1)
            s2 = s1 if same else syn_string(cells, SYN_FREE + 0x100, size2 or size, e2, mrb2)
            if same and mrb2:
                s2 = (0x0f, s1[1])
            v = an[3][1]
            vals = vec or [(ST.INT, p1 & ST.M32), s1, (ST.INT, ln & ST.M32), (ST.INT, p2 & ST.M32),
                           s2]
            for i, w in enumerate(vals):
                ch[('M', v + i)] = w
            for a, w in cells.items():
                ch[('M', a)] = w
            ch[('A', 4)] = (ST.INT, op & ST.M32)
            return ch
        return fn
    for op in range(16):
        cases.append(('aligned_op%d' % op, shape(op, 0, 20, 0)))
        cases.append(('p1_odd_op%d' % op, shape(op, 1, 12, 0)))
        cases.append(('p2_odd_op%d' % op, shape(op, 0, 12, 1)))
    cases += [
        ('len0', shape(3, 5, 0, 2)),
        ('len1', shape(3, 5, 1, 2)),
        ('mis_len1', shape(6, 5, 1, 2)),
        ('mis_len2', shape(6, 5, 2, 2)),
        ('mis_len3', shape(6, 1, 3, 0)),
        ('mis_len4', shape(6, 1, 4, 0)),
        ('mis_s2_two', shape(6, 0, 2, 1)),
        ('mis_s1_two', shape(6, 1, 2, 0)),
        ('mis_bits8_one', shape(6, 1, 2, 0, size=8, n1=24, n2=16)),
        ('al_len1', shape(6, 4, 1, 2)),
        ('len0_op5', shape(5, 5, 0, 2)),
        ('len0_op6', shape(6, 5, 0, 2)),
        ('len1_op5', shape(5, 5, 1, 2)),
        ('end_of_s1', shape(3, 12, 20, 0)),
        ('end_of_s2', shape(3, 0, 20, 0, n2=20)),
        ('bits8', shape(6, 3, 9, 1, size=8, n1=24, n2=16)),
        ('bits1', shape(7, 5, 40, 3, size=1, n1=96, n2=64)),
        ('bits32', shape(3, 1, 3, 0, size=32, n1=6, n2=5)),
        ('same_fwd', shape(3, 0, 10, 2, same=True)),
        ('same_back', shape(3, 2, 10, 0, same=True)),
        ('s2_mrb_on', shape(3, 1, 5, 0, mrb2=True)),
        # the exceptions and the arms not run
        ('op16', real(16)),
        ('op_neg', real(-1)),
        ('past_s1', shape(3, 13, 20, 0)),
        ('past_s2', shape(3, 0, 21, 0)),
        ('sizes_differ', shape(3, 0, 4, 0, size2=8)),
        ('s1_mrb_on', shape(3, 1, 5, 0, mrb1=True)),
    ]
    return STROP_AT, cases


# OBSERVED 2026-12-08 (--string-ops): every case 'equal' but these.
# s1_mrb_on: the held words take f_CopyStringMRB's copy arm; pinned
# pimf-stop until the F4 nineteenth milestone modelled it (vector.copy_string
# from string_operation): now 'equal', a SYNTHETIC second instance beside
# the segments' 4000-word copy (injection 'so_copy_off': pimf-stop again).
STROP_PINNED = {'op16': 'exc-equal', 'op_neg': 'exc-equal', 'past_s1': 'exc-equal',
                'past_s2': 'exc-equal', 'sizes_differ': 'exc-equal'}
STROP_N = 91


def string_ops():
    at, cases = strop_cases()
    res = syn_run(at, cases)
    cnt = {}
    for name, outcome, detail in res:
        cnt[outcome] = cnt.get(outcome, 0) + 1
        print('%-14s %-10s %s' % (name, outcome, detail[:150]))
    got = {name: outcome for name, outcome, _d in res}
    ok = len(res) == STROP_N and all(got[k] == STROP_PINNED.get(k, 'equal') for k in got)
    print('f4_count string_operation (SYNTHETIC at instruction %d, boot0): %d cases, %s: %s'
          % (at, len(res), ', '.join('%s %d' % kv for kv in sorted(cnt.items())),
             'PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def toproc_cases():
    """enqueue_goal_to_processor at instruction 83 (boot0: N = A0 = peno
    = 0, R12 {INT, 0}, arity 2; SYNTHETIC): R12 non-zero (cell 13 := R12,
    told apart from the processor number, 0 here), another arity, and the
    arms pimf does not run (another PE, N unbound, N an atom)"""
    at = 83
    pc = 0xe00014ab
    unb = SYN_FREE + 0x200
    cases = [
        ('real', lambda an, mem: {}),
        ('r12_5', lambda an, mem: {('R', 0x12): (ST.INT, 5)}),
        ('r12_1234', lambda an, mem: {('R', 0x12): (ST.INT, 0x1234)}),
        ('arity_3', lambda an, mem: {('M', pc + 1): (mem[pc + 1][0], 3 << 24 | mem[pc + 1][1] & 0xffffff)}),
        ('arity_0', lambda an, mem: {('M', pc + 1): (mem[pc + 1][0], mem[pc + 1][1] & 0xffffff)}),
        # the arms not run
        ('n_other_pe', lambda an, mem: {('A', 0): (ST.INT, 1)}),
        ('n_unbound', lambda an, mem: {('A', 0): (ST.REF, unb), ('M', unb): (ST.UNDF, unb)}),
    ]
    return at, cases


# OBSERVED 2026-12-08 (--to-processor)
# (n_unbound 'held-stop' until the thirty-third milestone's suspension arm)
TOPROC_PINNED = {'n_other_pe': 'held-stop'}
TOPROC_N = 7


def to_processor():
    at, cases = toproc_cases()
    res = syn_run(at, cases)
    cnt = {}
    for name, outcome, detail in res:
        cnt[outcome] = cnt.get(outcome, 0) + 1
        print('%-14s %-10s %s' % (name, outcome, detail[:200]))
    got = {name: outcome for name, outcome, _d in res}
    ok = len(res) == TOPROC_N and all(got[k] == TOPROC_PINNED.get(k, 'equal') for k in got)
    print('f4_count enqueue_goal_to_processor (SYNTHETIC at instruction %d, boot0): %d cases, %s: %s'
          % (at, len(res), ', '.join('%s %d' % kv for kv in sorted(cnt.items())),
             'PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def bench(n=3):
    """the F4 profile's throughput measure: u3e_ipl's two pinned runs, best
    of n by CPU; the engine's share is the time inside PU.run / PU.call"""
    import contextlib
    import io
    acc = {'t': 0.0, 'w': 0}

    def wrap(f):
        def g(self, upc, limit=2000):
            t = time.perf_counter()
            n0 = len(self.trace)
            try:
                return f(self, upc, limit)
            finally:
                acc['t'] += time.perf_counter() - t
                acc['w'] += len(self.trace) - n0
        return g
    run0, call0 = PU.PU.run, PU.PU.call
    PU.PU.run, PU.PU.call = wrap(run0), wrap(call0)
    best = None
    try:
        for _ in range(n):
            acc.update(t=0.0, w=0)
            c0 = time.process_time()
            with contextlib.redirect_stdout(io.StringIO()):
                u3e_ipl.main(['u3e_ipl.py'])
            r = (time.process_time() - c0, acc['t'], acc['w'])
            best = r if best is None or r[0] < best[0] else best
    finally:
        PU.PU.run, PU.PU.call = run0, call0
    cpu, et, w = best
    ins = u3e_ipl.IPL_PINNED['matched'] + u3e_ipl.IPL_OLD_ORDER_PINNED['matched']
    print('f4_count bench: u3e_ipl\'s two runs, best of %d: %.2f s CPU, %d matched instructions'
          ' (%.0f/s); engine %.2f s for %d words (%.0f words/s)'
          % (n, cpu, ins, ins / cpu, et, w, w / et))
    return 0


def census(n=ORDER_N):
    """what stands between the stop and pimm.py's instruction n on this
    route: pimm.py's first n instructions on held boot0, each cell named
    by the firmware's decode table (pimf.decode_table), with the
    families applied -> per kind (first index, count, set-up form?, pimf
    routine?)"""
    if FAMILIES[0]:
        apply_families()
    dec = pimf.decode_table()
    rows = {}
    pcs = pimm_order(n)
    m = _LAST_PIMM[0]
    nimg = len(m.im.cells)
    for i, a in enumerate(pcs):
        pc = a - 0xe0000000
        if pc >= nimg:          # pimm.py's own stub cells past the image
            name, base = 'pimm.py stub %s' % m.opname(pc), '?'
        else:
            cell = m.cells[pc]
            name, base, _fam = dec.get((cell[0], cell[1] >> 24 & 255), ('?', '?', None))
        r = rows.setdefault(name, [i, 0, base])
        r[1] += 1
    out = []
    for name, (first, cnt, base) in sorted(rows.items(), key=lambda kv: kv[1][0]):
        out.append((first, cnt, name, SU.base(name) in SU.FORMS, base in pimf.ROUTINES))
    return out


# F4 sixteenth milestone: the OURS cells (decisions 17-21) decoded with the
# held encoding table's names (asm/unlsav.load_opcodes, the table entry of
# the cell's tag; branch targets as here + 2 + c16).  SYNTHETIC: the list
# unifier 212 / 22f-23b is reached by neither counted run, so this is the
# check that catches 'list_unifier_unlaid' (and an opcode or label typo in
# any laid body); it does NOT run the bodies.  --unifier-cells.
UNIFIER_CELLS_PINNED = (
    '0202 execute ->202', '0212 jump ->22f', '0214 proceed', '021d try_me_else ->22d',
    '021e switch_on_non_integer', '021f try_me_else ->222', '0220 wait_integer',
    '0221 proceed', '0222 try_me_else ->22d', '0223 put_integer', '0224 less_than',
    '0225 put_integer', '0226 subtract', '0227 vector_element', '0228 mark_element',
    '0229 vector_element', '022a mark_element', '022b get_value', '022c execute ->21d',
    '022d suspend ->21d', '022f try_me_else ->23b', '0230 wait_list', '0231 read_variable',
    '0232 read_variable', '0233 wait_list', '0234 read_variable', '0235 read_variable',
    '0236 collect_list', '0237 collect_list', '0238 get_value', '0239 get_value',
    '023a proceed', '023b suspend ->212', '02f1 apply')


def unifier_cells():
    sys.path.insert(0, os.path.join(PIM, 'asm'))
    import unlsav
    ops = unlsav.load_opcodes()
    cells = {} if NO_IDLE[0] else {IDLE_CELL: idle_word()}
    for off, fn in ((NO_VECT_UNIFIER, unify_vector_words), (NO_LIST_UNIFIER, list_unifier_words),
                    (NO_APPLY, apply_words)):
        if not off[0]:
            cells.update(fn())
    out = []
    for a in sorted(cells):
        tag, v = cells[a]
        op = v >> 24
        ent = [e for e in ops.get(op, ()) if e[2] == tag] or ops.get(op, [('?', '', 0)])
        txt = '%04x %s' % (a, ent[0][0])
        if ent[0][0] in ('execute', 'jump', 'try_me_else', 'suspend'):
            c = v & 0xffff
            txt += ' ->%x' % (a + 2 + (c - 0x10000 if c & 0x8000 else c))
        out.append(txt)
    return tuple(out)


def unifier_cells_main():
    got = unifier_cells()
    ok = got == UNIFIER_CELLS_PINNED
    if not ok:
        print('got', got)
    print('f4_count unifier cells (SYNTHETIC decode of the OURS cells 202, 212 / 22f-23b, 214,'
          ' 21d-22d, 2f1): %d cells: %s' % (len(got), 'PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def injections():
    import ast
    import subprocess
    bad = 0
    from concurrent.futures import ThreadPoolExecutor

    def one(item):
        name, want = item
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--inject',
                            name.split('@')[0].split('#')[0]]
                           + (['--boot'] if want.get('_boot') else [])
                           + ([want['_mode']] if want.get('_mode') else [])
                           + (['--from', str(want['_from'])] if '_from' in want else [])
                           + ([str(want['_limit'])] if '_limit' in want else []),
                           capture_output=True, text=True)
        if want.get('_mode'):
            last = (r.stdout.strip().splitlines() or [''])[-1]
            return {'synth': 'not caught' if last.endswith('PASS') else 'caught'}
        got = [ln for ln in r.stdout.splitlines() if ln.startswith('SUMMARY ')]
        return ast.literal_eval(got[0][8:]) if got else {}
    # F4_INJ_ONLY=a,b: only these names (a milestone's new injections,
    # observed before the full table is re-run; F4 twenty-seventh)
    only = set(filter(None, os.environ.get('F4_INJ_ONLY', '').split(',')))
    items = [kv for kv in INJECT.items() if not only or kv[0] in only]
    with ThreadPoolExecutor(int(os.environ.get('F4_JOBS', '6'))) as ex:
        # (the longest runs first; the results in the table's order)
        fut = {kv[0]: ex.submit(one, kv)
               for kv in sorted(items, key=lambda kv: -kv[1].get('matched', 0) * bool(kv[1].get('_boot')))}
        res = [fut[kv[0]].result() for kv in items]
    for (name, want), got in zip(items, res):
        keys = [k for k in want if not k.startswith('_')]
        ok = all(got.get(k) == want[k] for k in keys)
        bad += not ok
        print('%-4s %-24s %s%s' % ('ok' if ok else 'FAIL', name, '(boot) ' if want.get('_boot') else '',
                                   ', '.join('%s %s' % (k, got.get(k)) for k in keys)))
    print('f4_count injections: %d of %d as pinned: %s'
          % (len(items) - bad, len(items), 'PASS' if not bad else 'FAIL'))
    return 1 if bad else 0


# Old injections that no longer discriminate on the thirty-third milestone's
# run (their @boot rows are pinned at the run's own end, NOT caught):
# (a) a later, more general rule covers the arm: with both off the run differs
#     at the instruction given, with one off it does not (pimf alone, the whole
#     route); (b) the corrected route (f4.md thirty-third, section 1) does not
#     run the arm, or not with an effect: the old pin was observed on the
#     route before the correction (its matched count there is given).  And (c)
#     four rows of boot0's that its new order does not reach, caught @boot.
# tools/inject_rediff.sh reads the names (SUPERSEDED, not LOST).
SUPERSEDED = {
    'pimf_bve_refo2_unbound_off': 'bve_rows_off (both off: 1115936; old route 13478943)',
    'pimf_bve_refo_atomic_off': 'bve_rows_off (both off: 508420; old route 555246)',
    'pimf_bve_refo_atomicx_off': 'bve_rows_off (both off: 1028781; old route 1030003)',
    'pimf_bve_refo_refx_unbound_off': 'bve_rows_off (both off: 1113533; old route 13474774)',
    'pimf_bve_refo_unbound_off': 'bve_rows_off (both off: 1113533; old route 15187528)',
    'pimf_bve_refo_vect0_off': 'bve_rows_off (both off: 62658870; old route 62663362)',
    'pimf_bve_refo_vect1_off': 'bve_rows_off (both off: 17637625; old route 17629360)',
    'pimf_bve_refo_vect3_off': 'bve_rows_off (both off: 14276428; old route 14251402)',
    'pimf_bve_refo_vect4_off': 'bve_rows_off (both off: 58631563; old route 58619151)',
    'pimf_bve_refx_atomic_off': 'bve_rows_off (both off: 1117477; old route 14421869)',
    'pimf_merger_vect_push_off': 'merger_push_nonempty_off (both off: 385; old route 385)',
    'pimf_wait_refx_hookx_off': 'wait_refx_chain2_hook_off (both off: 199340938; old route 13483373)',
    'pimf_merger_vect_off': 'caught @boot (boot0 does not reach it any more)',
    'pimf_merger_close_off': 'caught @boot (boot0 does not reach it any more)',
    'pimf_merger_close_r16_off': 'caught @boot (boot0 does not reach it any more)',
    'pimf_gi_hook_off': 'caught @boot (boot0 does not reach it any more)',
}
OFF_ROUTE = {      # name: the old route's instruction
    'pimf_bve_refo_hookx_off': 15187893,
    'pimf_bve_refo_refx_atomic_off': 14250643,
    'pimf_egp_nonempty_off': 13390285,
    'pimf_gv_hook_value_ychain2_free_off': 16581866,
    'pimf_gv_value_ychain2_free_off': 16574145,
    'pimf_gv_value_ychain3_free_off': 16574904,
    'pimf_gv_vv_chain3_off': 16574934,
    'pimf_gv_xchain2_var_hook2_off': 26644008,
    'pimf_rv_chain2_refx_atomic_off': 87173880,
    'pimf_rv_refo_refx_atomic_off': 13482764,
    'pimf_rv_refo_refx_unbound_off': 13474825,
    'pimf_rv_refx2_atomic_off': 23304225,
    'pimf_rv_refx_chain_off': 13475645,
    'pimf_rv_refx_hookx_off': 13474966,
    'pimf_rv_shared_chain3_off': 14350830,
    'pimf_sderef_64': 90803978,
    'pimf_so_w10_off': 35408447,
    'pimf_sonl_refx_hookx_off': 13475075,
    'pimf_sonv_refo_hookx_off': 15140930,
    'pimf_sonv_refx_hookx_off': 13480291,
    'pimf_wake_many_other_off': 13477443,
}

# the injections that lay other cells at the start, or leave a flag: the
# question whose first asking is their first use (f4_ckpt)
CKPT_CELLS = {'dcode_to_proc_unlaid': ('to_proc_susp_off',),
              'ecr3a_unlaid': ('system_timer_off', 'set_timer_off', 'alarm_off'),
              'ecr3a_one': ('system_timer_off', 'set_timer_off', 'alarm_off'),
              'ecr10_bit11': ('system_timer_off',),     # (2156 tests bit 11; 219e reads the cell for bit 0)
              'gmi_unset': ('w:60c7',),
              'toproc_mar1_off': ('w:4c67',)}           # (its entry: ODSF 3 is this routine's alone)


def ckpt_questions(name):
    """the questions (f4_ckpt FIRSTQ) before the first of which the run with
    injection name is the recorded run, or () (not known: from the start)"""
    fn = INJECT_FNS[name]
    if getattr(fn, 'pimf_name', None):
        return (fn.pimf_name,)
    if name in CKPT_CELLS:
        return CKPT_CELLS[name]
    for d in BB_SUSPEND.values():
        if name.startswith(d['name'] + '_susp_') and name[len(d['name']):] in (
                '_susp_unlaid', '_susp_cont_off', '_susp_getv_off'):
            return ('s:' + d['name'],)
    if name.startswith('off_'):
        us = sorted({(t, u) for n, words, t in F4_STROP if n == name[4:] for u in words})
        if us:
            return tuple('k:%s:%r' % (t, u) if t == 'END_PENDING_FRAMES' else 'w:%04x' % (u - k)
                         for t, u in us for k in (0, 1))
        if name[4:] in F4_SETUP:
            t, key = F4_SETUP[name[4:]]
            return ('k:%s:%r' % (t, key),)
    return ()


def ckpt_verify(counts):
    """f4_ckpt: resume --boot from checkpoints (default: the first, the
    middle and the last saved), each in its own process, and compare each
    SUMMARY with the full run's (the manifest's)"""
    import ast
    import json
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    man = CK.manifest(BOOT_ENTRY, ckpt_flags(BOOT_ENTRY))
    if man is None:
        print('f4_count --ckpt-verify: no checkpoint set for this code: FAIL')
        return 1
    saved = man['saved']
    counts = counts or sorted({saved[0], saved[len(saved) // 2], saved[-1]})
    want = json.loads(json.dumps(man['summary']))

    def one(n):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--boot', '--from', str(n)],
                           capture_output=True, text=True)
        got = [ln for ln in r.stdout.splitlines() if ln.startswith('SUMMARY ')]
        return json.loads(json.dumps(ast.literal_eval(got[0][8:]))) if got else None
    with ThreadPoolExecutor(int(os.environ.get('F4_JOBS', '6'))) as ex:
        res = list(ex.map(one, counts))
    bad = 0
    for n, got in zip(counts, res):
        bad += got != want
        print('%-4s from %d: %s' % ('ok' if got == want else 'FAIL', n, got))
    print('f4_count --ckpt-verify: %d of %d checkpoints resume to the full run\'s summary: %s'
          % (len(counts) - bad, len(counts), 'PASS' if not bad else 'FAIL'))
    return 1 if bad else 0


# Decision 10 (owner, 2026-12-08): every F3 family's runner must still pass
# with apply_families on.  --families-check runs each runner's --suite in
# its own process after apply_families() (all families and F4's word-scoped
# readings and set-up forms), the runner's own apply_* made no-ops (each
# already applied; a second call loops the chained set-up wrappers), and
# pimf.FOLLOW_WORDS cleared: the runners compare with the contract and pin
# the FINDINGs the counted run follows (synth_data's GI_F).
# OBSERVED 2026-12-08: with every family on, synth_scsi's case outcomes
# are unchanged (27 equal, 46 class-equal), but the held words run further
# on two of its pins: scsi_command's distinct words 373 -> 380, and unit 7's
# hand-off into the packet builder stops at 46be instead of 4690 (another
# family's word-scoped readings carry it on).  Those two FAIL lines, and no
# other, are expected; any other FAIL line fails the check.
# F4 ninth milestone (2026-12-09): with F4's packet-builder readings on too
# (46be shift_left, 'fep_pkt_shift'), the synthetic unit-7 case, which lays
# no network table, runs one word further: 380 -> 381 distinct words, stop
# 46be -> 46bf (the read of [a1] pmp_ncab, never written there).
# F4 seventeenth milestone: under apply_families (with F4's cv_* readings,
# collect_vector's long-body size class 30c1-30c4) the injection that flips
# 30b9's carry sends 3 bignum reclaim cases into 30c1-30c4, which now run as
# the model does: 44 cases changed, not 47 (the cause INFERENCE, not
# separated by a run; the runner alone keeps its pin of 47)
# F4 eighteenth milestone (decision 25): with F4's 4d82 constant and the
# frames on, the runners' suspension cases no longer stop at 4d82: they run
# 4d82-4d8x and on to 4e8a / 4e8b (the runners lay no builtin table), so
# the distinct held words grow and one held-only stop moves, case outcomes
# unchanged (OBSERVED): synth_scsi scsi_command 381 -> 390, scsi_abort 53
# -> 62; synth_code new_instruction 50 -> 59, predicate_to_code 88 -> 97,
# distinct 136 -> 145; synth_shoen add_shoen_resource 38 -> 47,
# allow_shoen_resource_report / start_shoen 36 -> 45,
# calculate_priority_from_current 76 -> 85, raise 52 -> 61, its case 20
# STOP 4d82 -> STOP 4e8a (CNDF 1: the families do not carry blttbl's 4e8a)
# F4 twentieth milestone: with F4's 62c4 reading (fep_deq_cnd, its own COND
# tail = head) the GC exit's drain 60d8 no longer runs 62c5 -> 60db into the
# trap 665f / 6c81: it returns (STOP None), the three goals unchanged
# (OBSERVED: with off_fep_deq_cnd applied before apply_families it stops at
# 6c81 again); scsi_command's distinct held words 390 -> 397 (the twentieth's
# readings on; the case outcomes unchanged)
FAMILY_MOVED = {'synth_scsi': ("'scsi_command': (41, 0, 37, 397), 'scsi_abort': (6, 3, 3, 62)",
                               "drain 60d8 of a pending command (STOP None",
                               "STOP ref/pu STOP 46bf"),
                # F4 twenty-third milestone: 502f's J1_CNDF reading
                # (sve_walk_j1) is on vector_element's path too: on the two
                # MRB-on vectors the held words now OR V's MRB into A[x]
                # (pimf's rule: the A[x] FINDING gone) and write the element
                # back with its MRB on (a mem FINDING instead; 9 equal as
                # before, 28 -> 29 held words), so model_vect_no_mrb_or no
                # longer changes a case's class
                # F4 thirty-third: pimf's velem_walk arm writes the element back
                # the same way, so the two FINDINGs are gone (11 equal) and
                # two injections change the two cases more
                'synth_check': ("synth_bnb_reclaim_cnd1_borrow 44 cases changed",
                                "'vector_element': (11, 11, 29)",
                                "KNOWN_UNEQUAL (24",
                                "model_vect_r03_off       25 cases changed",
                                "synth_ttv_501a_plus2     16 cases changed"),
                # F4 twenty-third: set_string_element's 0de1 / 0de2 / 0ddb
                # readings carry predicate_to_code 32 (operand 3 unbound)
                # to the suspension, class-equal (7 -> 8; it leaves the
                # OBSERVED list); 145 -> 149 distinct held words
                # F4 thirty-third: 0dc3 read (the MOD row), so predicate_to_code
                # 20 equal; with pimf's suspension arms 30-32 are held only
                'synth_code': ("'predicate_to_code': (33, 23, 5, 102)",
                               "5 cases where the held words and the contract differ",
                               "13 cases pimf does not model, the held exits pinned",
                               "158 distinct held words run (pinned 144)",
                               "synth_code_p2c_shl_off     25 cases changed",
                               "model_p2c_key_no_plus      17 cases changed"),
                # F4 thirty-third: get_integer 13 (INTx 5; 0d64, 0d65 read)
                # runs to its end and is equal
                'synth_data': ("'get_integer': (15, 10, 27)",
                               "9 cases UNREACHED in pimf or STOPped"),
                'synth_shoen': ("'calculate_priority_from_current': (21, 14, 6, 0, 0, 0, 0, 1, 0, 85)",
                                "(20, 'UNREACHED', 'ref/pu STOP 4e8a: CNDF 1 (condition not known)')")}
FAMILY_RUNNERS = ('synth_check', 'synth_scsi', 'synth_code', 'synth_shoen', 'synth_data',
                  'synth_float')


def family_run(mod, argv):
    import importlib
    import synth_check as SC
    import synth_shoen as SH
    import synth_scsi as SS
    import synth_code as SCo
    import synth_float as SF
    import synth_data as SD
    apply_families()
    pimf.FOLLOW_WORDS.clear()
    for m_, names in ((SC, ('apply_famb2', 'apply_fama3')), (SH, ('apply_famh',)),
                      (SS, ('apply_famd2', 'apply_famd3')), (SCo, ('apply_fame',)),
                      (SF, ('apply_famf',)), (SD, ('apply_famg',))):
        for n in names:
            setattr(m_, n, lambda: None)
    return importlib.import_module(mod).main(argv)


def families_check():
    import subprocess
    from concurrent.futures import ThreadPoolExecutor

    def one(mod):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--family-run', mod, '--suite'],
                           capture_output=True, text=True)
        tail = [ln for ln in r.stdout.splitlines() if ln.strip()][-1:] or [r.stderr[-200:]]
        fails = [ln for ln in r.stdout.splitlines() if ln.startswith('FAIL ')]
        moved = FAMILY_MOVED.get(mod)
        if moved and r.returncode and len(fails) == len(moved) and \
                all(any(k in ln for ln in fails) for k in moved):
            return 0, 'the %d pinned moves only (FAMILY_MOVED), case outcomes unchanged' % len(moved)
        return r.returncode, tail[0]
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(one, FAMILY_RUNNERS))
    for mod, (rc, tail) in zip(FAMILY_RUNNERS, res):
        print('%-4s %-12s %s' % ('ok' if rc == 0 else 'FAIL', mod, tail[:160]))
    bad = sum(1 for rc, _t in res if rc)
    print('f4_count families check (decision 10): %d of %d F3 runners pass with apply_families on: %s'
          % (len(res) - bad, len(res), 'PASS' if not bad else 'FAIL'))
    return 1 if bad else 0


CENSUS_KINDS = os.path.join(PIM, 'tools', 'boot_census', 'full_kinds.tsv')


def census_kind_map(path=CENSUS_KINDS):
    """the census's kinds and pimf decode name -> census kind: column 5's
    names ('name:count', a '!' after a count marks a shape note), and
    otherwise the name with its '[NN]' family stripped"""
    kinds, names = [], {}
    with open(path) as f:
        for ln in f.read().splitlines()[1:]:
            col = ln.split('\t')
            if len(col) < 5:
                continue
            kinds.append(col[2])
            for item in col[4].split():
                names[item.split(':')[0]] = col[2]
    return kinds, names


def census_kind(name, names):
    return names.get(name, name.split('[')[0])


def missing_kinds(boot=True, limit=LIMIT):
    """--missing-kinds (F4 twenty-sixth milestone): the census kinds
    (tools/boot_census/full_kinds.tsv, pimm.py's whole boot) that the
    counted run has not executed, and the run's kinds not in the census"""
    kinds, names = census_kind_map()
    out = run(BOOT_ENTRY if boot else BOOT0_ENTRY, limit, False, order=False)
    ran = {}
    for name, cnt in out['kinds'].items():
        k = census_kind(name, names)
        ran[k] = ran.get(k, 0) + cnt
    have = [k for k in kinds if k in ran]
    miss = [k for k in kinds if k not in ran]
    extra = sorted(k for k in ran if k not in kinds)
    for k in miss:
        print('missing  %s' % k)
    for k in extra:
        print('extra    %s (%d)' % (k, ran[k]))
    print('f4_count missing kinds (%s, %d matched, stop %s): %d census kinds, %d executed,'
          ' %d missing; %d run kind(s) not in the census'
          % ('boot/0' if boot else 'boot0/0', out['matched'],
             out['stop'] and out['stop'][3], len(kinds), len(have), len(miss), len(extra)))
    return 0


def main(argv):
    if '--family-run' in argv:
        i = argv.index('--family-run')
        return family_run(argv[i + 1], [argv[0]] + argv[i + 2:])
    if '--segments' in argv or '--segments-check' in argv or '--segments-injections' in argv:
        import f4_segments       # F4 third milestone: segmented runs (MODEL-STARTED)
        return f4_segments.main([a for a in argv if a != '--segments'])
    if '--families-check' in argv:
        return families_check()
    injected = None
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT_FNS[name]()
        injected = INJECT_FNS[name]
        print('injected: %s' % name)
    if '--injections' in argv:
        return injections()
    if '--ckpt-verify' in argv:
        return ckpt_verify([int(a) for a in argv[argv.index('--ckpt-verify') + 1:] if a.isdigit()])
    if '--bench' in argv:
        return bench(int(argv[-1]) if argv[-1].isdigit() else 3)
    if '--stop-form-none' in argv:
        STOP_FORM_NONE[0] = True
    if '--unifier-cells' in argv:
        return unifier_cells_main()
    if '--data-in-offsets' in argv:
        return data_in_offsets()
    if '--string-ops' in argv:
        return string_ops()
    if '--to-processor' in argv:
        return to_processor()
    if '--census' in argv:
        n = int(argv[-1]) if argv[-1].isdigit() else ORDER_N
        rows = census(n)
        for first, cnt, name, form, rt in rows:
            if not (form and rt):
                print('%6d %7d %-34s form %-3s pimf %s' % (first, cnt, name, 'yes' if form else 'NO',
                                                          'yes' if rt else 'NO'))
        stub = [r for r in rows if r[2].startswith('pimm.py stub')]
        miss = [r for r in rows if not (r[3] and r[4]) and r not in stub]
        print('f4_count census: pimm.py\'s first %d instructions on held boot0, %d firmware kinds;'
              ' %d lack a set-up form or a pimf routine (%d instructions), the first at %d;'
              ' pimm.py\'s own stubs (its suspensions, not firmware cells) %d kinds, %d'
              ' instructions, the first at %d'
              % (n, len(rows) - len(stub), len(miss), sum(r[1] for r in miss),
                 miss[0][0] if miss else -1, len(stub), sum(r[1] for r in stub),
                 stub[0][0] if stub else -1))
        return 0
    if '--missing-kinds' in argv:
        return missing_kinds('--boot0' not in argv, int(argv[-1]) if argv[-1].isdigit() else LIMIT)
    limit = int(argv[-1]) if argv[-1].isdigit() and argv[-2:-1] != ['--from'] else LIMIT
    if '--no-families' in argv:
        FAMILIES[0] = False
    pred = BOOT_ENTRY if '--boot' in argv else BOOT0_ENTRY
    # f4_ckpt (F4 twenty-ninth milestone, speed only): a plain --boot run
    # saves checkpoints; a --boot run of a pimf injection resumes from the
    # latest one before the injection's name is first asked about; --from
    # N resumes from checkpoint N (a probe: F4_CKPT_ANY=1 takes a set whose
    # fingerprint is stale, i.e. edited code; never a pin)
    use = os.environ.get('F4_CKPT', '1') != '0' and pred == BOOT_ENTRY
    # (a plain run records only when this code has no set yet: a set in
    # use by injection runs is not replaced under them; F4_CKPT=record
    # forces it)
    record = use and injected is None and limit == LIMIT and '--from' not in argv \
        and (os.environ.get('F4_CKPT') == 'record' or CK.manifest(pred, ckpt_flags(pred)) is None)
    resume = cells = None
    if use and '--from' in argv:
        man = CK.manifest(pred, ckpt_flags(pred), check=not os.environ.get('F4_CKPT_ANY'))
        if man is None:
            print('f4_count: no checkpoint set for this code (F4_CKPT_ANY=1 for a stale one)')
            return 2
        want = argv[argv.index('--from') + 1]
        resume = max(man['saved']) if want == 'last' else int(want)
        record = False
        sys.stderr.write('f4_count: resumed from checkpoint %d%s\n' % (
            resume, '' if CK.fresh(man) else ' (STALE fingerprint: a probe, not a pin)'))
        if injected is not None and not getattr(injected, 'pimf_name', None):
            cells = dict(sig=man['start_sig'], cells={a: tuple(w) for a, w in man['start_cells']})
    elif use and injected is not None and ckpt_questions(name):
        man = CK.manifest(pred, ckpt_flags(pred), check=not os.environ.get('F4_CKPT_ANY'))
        qs = ckpt_questions(name)
        resume = man and CK.choose(man, qs)
        if resume:
            sys.stderr.write('f4_count: resumed from checkpoint %d (first asked at %s)\n'
                             % (resume, CK.first(man, qs)))
            if not getattr(injected, 'pimf_name', None):
                cells = dict(sig=man['start_sig'], cells={a: tuple(w) for a, w in man['start_cells']})
        else:
            resume = None
    out = run(pred, limit, '-v' in argv, record=record, resume=resume, cells=cells)
    got = summary(out)
    s = out['stop']
    if s:
        print('STOP %s at instruction %d, %08x %s: %s' % s)
        if out.get('held_at_stop'):
            print('     the held words alone on it (not compared): %s' % out['held_at_stop'])
    if out['order_diff']:
        i, a, b = out['order_diff']
        print('order: pimf and pimm.py differ first at instruction %d (pimf %08x, pimm.py %08x)'
              % (i, a, b))
    elif pred == BOOT0_ENTRY:
        print('order: pimf\'s %d instruction addresses = pimm.py\'s on held ipl:boot0/0'
              % out['order_n'])
    top = sorted(out['kinds'].items(), key=lambda kv: -kv[1])
    print('kinds matched (%d): %s' % (len(top), ', '.join('%s %d' % kv for kv in top)))
    print('SUMMARY %r' % (got,))
    eff_rc = 0
    if record and out.get('ckpt_dir') and pred == BOOT_ENTRY:
        # where each pimf injection first has an effect (f4_effects.py):
        # its --inject runs start from the checkpoint there
        import subprocess
        sys.stdout.flush()
        eff_rc = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                             'f4_effects.py')]).returncode
        if eff_rc:
            print('f4_effects: FAIL (exit %d): the injection table would start from the first questions' % eff_rc)
    # an injected run is judged against the same pin: PASS = NOT caught
    # (tools/inject_rediff.sh reads the exit code and the lines)
    pin = F4_BOOT_PINNED if pred == BOOT_ENTRY else F4_PINNED
    ok = pin is None or got == pin
    print('f4_count %s: %d instructions matched (pimf = held words at every boundary), %d held words,'
          ' %d kinds; stop %s; end memory %d cell(s) differ: %s'
          % ('/'.join(pred), got['matched'], got['words'], got['kinds'], got['stop'],
             got['end_diff'],
             ('PASS' if ok else 'FAIL (pinned %s, got %s)' % (pin, got)) if pin is not None
             else 'NOT PINNED %s' % (got,)))
    return 0 if ok and pin is not None and not eff_rc else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
