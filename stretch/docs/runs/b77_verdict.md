# Suite b77: RED, 19 of 1340 sections; every failure is explained below

- Under test: 27c4bd77 on `cloud/stretch-rewind` (REWIND and UNRJ, on 4fb779a9), a clean tree;
  `tests/suite_parallel.sh`, 4 parts, 2026-12-27 04:35 to 08:26 UTC. 17,616 PASS lines, 27 unexpected
  FAIL lines, 4 expected (UNREPRODUCED). The run has NOT been repeated on the commits that fix it.
- Platform: Ubuntu 24.04.5 x86-64, 4 cores, 14.3 GB for the shell, bsc 2026.01 (build 9bd39e6f, the
  official ubuntu-24.04 build, SHA-256 checked). The bsv/build directories held cores compiled
  beforehand from the same sources (four parts building it at once run out of memory).

## Stale pins: 9 sections, fixed after the run, each re-run alone and green

| section's deck or check | was pinned | now | cause |
|---|---|---|---|
| cwf_df_fetch_type | 6842 / 609 | 6830 / 605 | 4fb779a9 |
| fp_mplus_ds_not_df | 1102 / 128 | 1096 / 126 | 4fb779a9 |
| preclear_test_level | 760 / 71 | 672 / 61 | 4fb779a9 |
| store_row_levels | 926 / 83 | 838 / 73 | 4fb779a9 |
| vfl_cross_protect | 1640 | 1632 | 4fb779a9 |
| vfl_refill_df | 1506 | 1482 | 4fb779a9 |
| ex_usa | 10639 | 10642 | 4fb779a9 |
| check_strap2_punch.py, check_strap2_vletable.py | 946 decks | 947 | io_rewind_signal is new |

(cycles / memory reads.) Only clocks and counts failed; every value check in these sections passed.

## Failures of the sandbox: 10 sections

- Ubuntu's `sh` is dash, which refuses `8#1003 * 2` in run_ja_bp6a.sh, run_ja_bm6a.sh and
  run_ja_bb6b.sh (macOS's sh is bash): JA BP6A B3, B4, A3, A4 and LOOP; JA BM6A UPPER and PASS;
  JA BB6B CHECK and PASS.
- bsc was killed at the memory limit (6.3 GB, kernel log): "FORTRAN IV IOCS decimal tape through MCP".

Re-run after the suite, the JA scripts with bash in their first line and the other with memory free:
all ten pass, and the nine JA sections give exactly b75's clocks and reads. The scripts here are
unchanged, so a run on Ubuntu will fail the nine again.

## Clocks against b75 (docs/runs/b75_haltreports.txt on cloud/stretch-b76-suite)

473 sections report in both; 453 are the same and 20 moved.

- 16 are the interruption change's: 4fb779a9 built alone gives exactly b77's clocks for all 16, so
  REWIND did not move them.
- 4 rewind and now wait for the unit: io_tape_mark 295 -> 6598, io_tape 913 -> 16408, io_tape_reels
  679 -> 9846, io_channel_busy_reject 932 -> 3347.
- Nothing else moved: the change did not alter the schedule for a deck without a REWIND.
