# Suite b76: RED, and the only failures of the change are seven stale pins

**For the merge:** no architectural check failed because of `intRisingHolds`. Seven sections fail on
CYCLES or MEMREADS alone and need a re-pin in `tests/run_tests.sh` (table 1). The pins are NOT changed
on this branch. Eleven more sections failed because of the sandbox (table 2).

- Under test: `stretch-int-hold` 4fb779a9, on `cloud/stretch-b76-suite`. The suite ran at 0ec6276d, which adds
  to it only docs and a `cp -Rp` in `tests/suite_parallel.sh`; `bsv/`, decks and checks are 4fb779a9's.
- Platform: Ubuntu 24.04.5 x86-64, 4 cores, 15 GB, no swap, Python 3.13.18. bsc 2026.01 (build 9bd39e6f), the
  official ubuntu-24.04 build; its SHA-256 matches bsc-2026.01.SHA256SUM.
- `tests/suite_parallel.sh $HOME/stretch-suites/b76/b76 4`, start 2026-12-27 03:20:10 UTC. A first start at
  03:02:45 was lost to a container restart after 75 sections (none failed) and is not used here.

## b76.done

```
end=2026-12-27 08:11:42
verdict=RED
sections=1339
unexpected=25
expected=4
why= part1-exit1 part3-exit1 part4-exit1
last=*** ONE OR MORE TESTS FAILED *** part1-exit1 part3-exit1 part4-exit1
```

1339 of 1339 sections ran, 18 failed. The 25 unexpected FAIL lines are 13 distinct ones, most printed twice; the nine
JA sections print none. The four expected lines are the two UNREPRODUCED literals of p.359, printed twice.

## Table 1: failures of the change (stale pins; every other check in these sections passes)

| section's deck or name | CYCLES pinned -> now | MEMREADS pinned -> now |
|---|---|---|
| cwf_df_fetch_type (DF APPLIES TO EVERY FETCH-TYPE VFL OPERATION) | 6842 -> 6830 | 609 -> 605 |
| FP M+ / M+MG ON A PROTECTED WORD | 1102 -> 1096 | 128 -> 126 |
| T, SWAP AND RNX: PRE-CLEARED BY A TEST LEVEL (switch OFF) | 760 -> 672 | 71 -> 61 |
| T, SWAP AND RNX: EACH STORED WORD IN A STORE LEVEL | 926 -> 838 | 83 -> 73 |
| VFL refill DF suppressed with the store | 1506 -> 1482 | not a failure (113 -> 107) |
| VFL protection: crossing M+ and CM | 1640 -> 1632 | not a failure (116 -> 114) |
| EX/EXIC: AN ENDLESS CHAIN ENDS AT 1 MS WITH USA | 10639 -> 10642 | unchanged (1155) |

Cause shown by an A/B build: with `intRisingHolds = False` and nothing else changed, all seven give the old
pins; with True they give the new numbers.

## Table 2: failures of the sandbox only

| section | cause | rerun alone |
|---|---|---|
| JA BP6A: B3, B4, A3, A4, LOOP; JA BM6A: UPPER, PASS; JA BB6B: CHECK, PASS (nine) | `$((8#1003 * 2))` under `#!/bin/sh`: Ubuntu's sh is dash, so the script stopped before the model ran. Fixed in a4f42393 (`#!/bin/bash`) | eight pass with b75's exact cycles and memreads; BB6B PASS STILL RUNNING at this commit |
| KA UL1 loads a punched deck, writes an IPL tape | out of memory: the kernel killed its bsc at 8.4 GB (05:29:43). Two A/B runs of mine were loaded beside the suite then | passes, all checks |
| MCP runs GO,FORTRAN from the post-IPL image | out of memory: a bsc was killed at 7.2 GB (07:34:52) during stage 3's compile (StretchBssGoLoadTb), with other suite sections compiling | STILL RUNNING at this commit |

## Moved clocks (`b76_haltreports.txt` against `b75_haltreports.txt`)

16 sections moved; the other reports are identical. b76's file is the suite's own log, so the nine JA sections are
absent from it. "Slower" is marked.

| section | cycles b75 -> b76 | memreads |
|---|---|---|
| mvm_lve_refill_df (predicted, deck changed) | 974 -> 925 | 90 -> 76 |
| div_box_release (predicted, deck changed) | 921 -> 913 | 72 -> 68 |
| int_recovery_store (predicted) | 584 -> 578 | 62 -> 60 |
| int_recovery_levels (predicted, deck changed) | 475 -> 442 | 49 -> 45 |
| int_recovery_index_stores (predicted, deck changed) SLOWER | 1478 -> 1484 | 159 -> 154 |
| DS terminates the whole operation SLOWER | 412 -> 415 | 37 -> 37 |
| Clause 1's DS survives a protected branch target SLOWER | 736 -> 739 | 75 -> 75 |
| DF class 1's FIFTH site, read-only BRANCH ON BIT SLOWER | 770 -> 772 | 74 -> 74 |
| EX/EXIC endless chain, USA SLOWER | 10639 -> 10642 | 1155 -> 1155 |
| DF SUPPRESSED: the mask-dependent half | 1445 -> 1439 | 140 -> 138 |
| cwf_df_fetch_type | 6842 -> 6830 | 609 -> 605 |
| FP M+ / M+MG on a protected word | 1102 -> 1096 | 128 -> 126 |
| T, SWAP, RNX: pre-cleared (switch OFF) | 760 -> 672 | 71 -> 61 |
| T, SWAP, RNX: store levels | 926 -> 838 | 83 -> 73 |
| VFL protection: crossing M+ and CM | 1640 -> 1632 | 116 -> 114 |
| VFL refill DF suppressed with the store | 1506 -> 1482 | 113 -> 107 |

**The prediction holds:** every moved section takes an enabled interruption. Traced per clock in scratch copies
(a read-only $display rule, switch on against off) for 13 of the 16; the three not traced are
mvm_lve_refill_df, div_box_release and int_recovery_levels, all predicted. What the prediction
did not say is that seven more decks carry pins that move.

**Why some got slower.** Without the change the I-box started one more instruction in the clock before the latch, and
the interruption was taken after it, with the counter one instruction late. Example, "DS terminates": the
indicator rises at clock 243; before, the interruption came at 252 with the counter at 4246; now at 246 with
4245, the next instruction, as Ref. Manual p.48 asks. That instruction then runs after the routine returns instead of
beside the interruption, a net 2 or 3 clocks. The same shift by one instruction shows in Clause 1's DS, DF class 1's
FIFTH site and EX/EXIC (4242 -> 4241). int_recovery_index_stores is slower only against b75's deck: on the new deck
it is 1510 with the switch off and 1484 with it on.

**Why the others got faster.** One to a few instructions started too many no longer have to be cancelled and
fetched again (T/SWAP/RNX: the interruption comes 14 to 44 clocks earlier in each of three cases).
