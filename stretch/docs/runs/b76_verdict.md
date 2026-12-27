# Suite b76: INTERIM, the suite has not finished yet

- Under test: `stretch-int-hold` 4fb779a9 (StretchCore `intRisingHolds`), on `cloud/stretch-b76-suite`.
- Platform: Ubuntu 24.04.5 x86-64, 4 cores, 15 GB, Python 3.13.18. bsc 2026.01 (build 9bd39e6f), the
  official ubuntu-24.04 build; its SHA-256 matches bsc-2026.01.SHA256SUM.
- Setup check, each section run alone; every clock is as expected (PASS lines only, no FAIL):

| section's deck | cycles | memreads | pinned in run_tests.sh |
|---|---|---|---|
| div_box_release | 913 | 68 | 913, 68 |
| int_recovery_levels | 442 | 45 | 442, 45 |
| mvm_lve_refill_df | 925 | 76 | not pinned (b75: 974, 90) |

- The 554 suite sections that are a plain `python3 verify_*.py` all pass on Linux.
- `tests/suite_parallel.sh` now copies with `cp -Rp` off APFS. A bsc build of the core takes about
  20 minutes and 4 GB here; with new file times all four parts would repeat it at once.
