# ref/pu STATE (generated: python3 tools/state.py --write; do not edit)

Pins: ref/pu/u3_goals.py, u2_append.py, check_pu.py. Story: ref/pu/README.md "U3d, fourth step".

## Runs (pinned)
- append2 (U3): 41 of 41 matched, 3 picks, no stop
- APPEND16: 16/16 (try_me_else .. proceed, pick 2 reads only firmware-written state)
- u2_append standalone: 15/16, 49 words, stop at instruction 15 (seeds the scheduler)
- suspend: 22 of 23 matched (1 skipped), 4 picks, 1 suspends, 1 wakes, no stop
- stream: 64 of 68 matched (4 skipped), 5 picks, 2 suspends, 2 wakes, no stop
- slice: 16/33, 417 words, stop 16 cell 33
- crr_proceed: 16/26, 289 words, stop 16 219f: ALU input from a read of memory never written
- twovar: 11/18, 181 words, stop 11 0ae2: CNDF f (condition not known)
- prio: 2/15, 17 words, stop 2 1d94: CNDF 1 (condition not known)
- ECR probe (crr_proceed + 2038): 203a: CCF 1b (rassy unify_write mar2 mdr2): not modelled

## Injections (--inject NAME; tools/inject_rediff.sh re-runs them all)
- 200 in all: check_pu 10, u2_append 81, u3_goals 109

## Open undecoded fields (hand-kept in tools/state.py PU_OPEN)
- 0ae2 CNDF f: rassy arm f packs mask and value in EM1, not decoded (twovar stop)
- 33a4 SC1F 5 with WRBF set (W05): R05 or the EM1 immediate, not decided
- 203a CCF 1b unify_write mar2 mdr2: semantics undecided (cell 10, ECR probe)
- 2039 SC2F c: an immediate (HELD-SOURCE); its bit assembly not decoded
- 1da3 JMPF 1 multiway: the low-bit source unknown (prio probes)
- 1d94 CNDF 1: carry or borrow, not decidable by value here (prio stop)
- cell 33: no lead (slice stop)
