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
- U3e ipl (ref/pu/u3e_ipl.py, ipl_loader:load/4): 34/1173, 132 words, stop 34 execute_external 'no set-up form for execute_external'

## U4a: the Bluespec PU (bsv/PimKl1Pu.bsv; bsv/run_pu_lockstep.sh, pins in ref/pu/u4_lockstep.py)
- lockstep: 14 runs, 192238 held words matched word for word, stops 1d94, 203a, 216c,21b3,31ee, 219f, 336a,3378,337d matched
- sweep of the whole WCS (each non-zero word once): 21119 records and 2436 stops identical
- coverage, ref/pu pinned runs (ref/pu/pu_coverage.py): image 2 609 of 18343 non-zero words (3.3%), syspsi 0 of 5213
- coverage, Bluespec PU in lockstep: image 2 609 of 18343, syspsi 0 of 5213

## Injections (--inject NAME; tools/inject_rediff.sh re-runs them all)
- 230 in all: check_pu 10, u2_append 81, u3_goals 116, u3e_ipl 23

## Open undecoded fields (hand-kept in tools/state.py PU_OPEN)
- 203a CCF 1b unify_write: semantics undecided (cell 10, ECR probe, crr_proceed_short)
- 1da3 JMPF 1 goto jr: JR the source (rassy), base/JR combination undecided (prio probes)
- 1d94 CNDF 1: carry or borrow, not decidable by value here (prio stop)
- 2269 ALU operation em2_01: not decoded (crr_proceed entered at 2003, PMPF-set only; not pinned)
- ALF 2 EM2 0 / 10 (rassy tag_to_value / value_to_tag) and 8 (prior): named, not modelled (the sweep's ALF 2 stops); EM2 1-7, 9-f decided (byte_operation), EM2 3's half NOT discriminated by a run
- u3e stop 34 execute_external: no set-up form (enqueue_goal_external's writes declared: R10's record, cache 4c3a, module 4c33)
- u3e R15 (crr) STALE after enqueue_goal_external: 4c0e reads the S stage's MDR2, undecided (crr - 1 by execute's reading, not adopted: not discriminated)
