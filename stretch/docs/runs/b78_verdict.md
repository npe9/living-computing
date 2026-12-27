# Suite b78: RED, by two sections the sandbox killed; both pass when run alone

**For the merge:** no failure comes from the change, and no pin is stale. 1338 of 1340 sections passed in the
suite; the other two lost a `bsc` process to the kernel's memory limit and pass in full alone, on the same
tree. The suite's own verdict stays RED: it was not rerun as a whole.

- Under test: `cloud/stretch-b78` at b327d8df8a19b06c7ef9255e7a0927b8376fcb3c (interruption fix 4fb779a9 plus
  the REWIND channel signal). `bsv/`, decks, checks and pins were not changed before, during or after the run.
- Platform: Ubuntu 24.04.5 x86-64, 4 cores, 15 GB, no swap; the commands' memory cgroup is limited to
  14002232 kB. Python 3.13.18. bsc 2026.01 (build 9bd39e6f), the official ubuntu-24.04 build; its SHA-256
  matches bsc-2026.01.SHA256SUM.
- `tests/suite_parallel.sh $HOME/stretch-suites/b78/b78 3`, start 2026-12-27 09:03:39 UTC, first and only start.
  Four core builds were warmed before it (build, build-hosttape, build-loader, build-diskstall), pins matching.
  `build-loader-reel`, a fifth, was not. Nothing else was run beside the suite but status polls.

## b78.done

```
end=2026-12-27 15:29:34
verdict=RED
sections=1340
unexpected=3
expected=4
why= part1-exit1 part3-exit1
last=*** ONE OR MORE TESTS FAILED *** part1-exit1 part3-exit1
```

Expected: the two UNREPRODUCED literals of p.359, each printed twice. Unexpected: two distinct lines, one printed twice.

## The two failures

| section (check) | FAIL line | cause | rerun alone, same commit |
|---|---|---|---|
| The 7030 STRAP II on the model: GETFLD (`check_strap2_7030_getfld.py`) | "82 as a note, the field coded as the host's" | out of memory: the kernel killed a 1.3 GB bsc (pid 13466) about 09:45 | exit 0, ALL CHECKS PASSED, 1387 s |
| MCP runs GO,FORTRAN from the post-IPL image (`check_bss_mcp_go.py`) | "8: the job-2 bench ran", its output ending at bsc's "code generation ... starts" | out of memory: the kernel killed the bsc (pid 27033) at 11.3 GB about 14:13 | exit 0, ALL CHECKS PASSED, 4378 s |

- The kernel log holds exactly these two kills ("Memory cgroup out of memory", usage at the limit both times).
- 09:45: ten bsc processes, 11.8 GB together, and nine C++ compilers were running: some STRAP II checks start
  several model builds at once. The log does not name the killed process's parent. That it was GETFLD's is
  inferred: that check was running, builds each case separately, counts a failed build as that one check's
  failure, and is the only section of those running then that failed.
- 14:13: the job-2 bench (StretchBssGoJob2Tb) compiled beside another bsc of 2.5 GB. Alone, its bsc peaked at
  11.8 GB (sampled every 3 s), and StretchBssGoLoadTb's at 8.5 GB. So this section does not fit beside
  other builds under a 14 GB limit, with any number of parts above one.

## Moved clocks (`b78_haltreports.txt` against `b76_haltreports.txt`)

**The pre-registered prediction holds exactly:** four sections moved, all named in it, and one is new. No other section
with a halt report moved, so there was nothing else to trace.

| section | cycles b76 -> b78 | memreads |
|---|---|---|
| Input-Output (tape) | 913 -> 16408 | 65 -> 1638 |
| TAPE CONTROL: WRITE TAPE MARK (io_tape_mark) | 295 -> 6598 | 25 -> 725 |
| CBJ: an operation while status bits wait (io_channel_busy_reject) | 932 -> 3347 | 69 -> 328 |
| TAPE UNITS: each unit's own reel (check_tape_reels.py), both reports | 679 -> 9846 | 56 -> 1056 |
| REWIND: not ready, UNRJ, then ready (io_rewind_signal) | new: 77432 | new: 6357 |

The nine JA sections (BP6A B3, B4, A3, A4, LOOP; BM6A UPPER, PASS; BB6B CHECK, PASS) are absent from b76's file. All
nine passed in the suite and equal `b75_haltreports.txt` in cycles and memreads, BB6B PASS included (148655240 cycles),
which b76's session had left running.

484 reports from 483 sections were compared. The other sections print no halt report, so this comparison says nothing
about their clocks; the GO,FORTRAN section is one of them.
