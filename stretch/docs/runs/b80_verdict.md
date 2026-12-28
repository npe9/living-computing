# Suite b80: GREEN, 1358 of 1358 sections

**For the merge:** no unexpected FAIL, no stale pin, nothing killed for memory and nothing rerun. Eight sections'
clocks moved against b78 and all eight are explained by the branch.

- Under test: `cloud/stretch-b80` at 84c7b1177d31b07eb7459fcf6e0d95c832bc00cd (phase 1b). `bsv/`, `emu/`, decks, checks
  and pins were not changed before, during or after the run.
- Platform: Ubuntu 24.04.5 x86-64, 4 cores, 15 GB, no swap; the commands' memory cgroup is limited to 14002228 kB.
  Python 3.13.18. bsc 2026.01 (build 9bd39e6f), the official ubuntu-24.04 build; its SHA-256 matches
  bsc-2026.01.SHA256SUM.
- `tests/suite_parallel.sh $HOME/stretch-suites/b80/b80 3`, start 2026-12-28 11:34:38 UTC. All five core builds were
  warmed before it (build, build-hosttape, build-loader, build-diskstall, build-loader-reel). Nothing else was run
  beside the suite but status polls and the push of a partial record.
- A first start at 11:24:56 was stopped at 11:34:13 and is not used: the image had no libtcl8.6, so every Bluesim program
  ended with exit 127. `apt-get install libtcl8.6` cured it. A new machine needs that package besides bsc.

## b80.done

```
end=2026-12-28 17:25:06
verdict=GREEN
sections=1358
unexpected=0
expected=4
why=
last=All regression tests passed.
```

17860 PASS lines in the log. Expected: the two UNREPRODUCED literals of p.359, each printed twice.

The kernel log holds no out-of-memory kill. MCP GO,FORTRAN (`check_bss_mcp_go.py`) passed inside the suite this time, in
3381 s; that it fitted beside the other parts is luck of the order, not a change (b78_verdict.md has its needs).

## Moved clocks (`b80_haltreports.txt` against `b78_haltreports.txt`)

| section | cycles b78 -> b80 | memreads | explained by |
|---|---|---|---|
| MCP'S OWN BOOTSTRAP RUNS (M3) | 6091481 -> 6091441 | 598258 -> 598254 | 059b0a42 (1b.5), the console's END code |
| PAST T MOVE (XERR29) | 6109584 -> 6109544 | 600007 -> 600003 | the same |
| MCP's OWN IOD DECK (p.1) | 6513123 -> 6513083 | 636639 -> 636635 | the same |
| MCP's IPL WITH OPTIONS | 6383435 -> 6383395 | 626357 -> 626353 | the same |
| REWIND: not ready, UNRJ, then ready | 77432 -> 77400 | 6357 -> 6362 | deck (a1cf5257) and model (5a4e42e2, F6) |
| Input-Output (reader/printer) | 315 -> 315 | 27 -> 28 | 3837b6a2 (F4): a wrong unit's control word is fetched |
| THE DISK: LOCATE, arcs | 2092 -> 2156 | 46 -> 52 | 15218f31 (1b.3), mostly its new deck |
| THE DISK, with write back-pressure | 6690 -> 6756 | 46 -> 52 | the same deck |

What was measured, after the suite, in scratch copies outside the repository:

- **MCP boots.** With `conEnd` forced False in `StretchCore.bsv` and nothing else changed, all four give b78's cycles and
  memreads exactly. The WRITE stops at the END code four words early (40 clocks, 4 reads). M3's words 17-20 are typed
  again in that build, and only their four checks fail; the other three sections pass either way.
- **b78's decks and generators on the b80 model.** Reader/printer 315/28: the model's change alone. Disk 2091/45 and, with
  back-pressure, 6689/45: the model takes one clock and one read off, the deck's rewritten steps 6 to 8 add the rest.
  REWIND 74472/6037: the model's change takes 2960 clocks off, and the tape mark the deck now writes first adds 2928.
- The commit named for a model change is read from the diffs. The commits were not built one by one: 1b.3 to 1b.6 do not
  compile by themselves, as their messages say.

## New sections with a halt report (19), and one gone

| section | cycles / memreads | commit |
|---|---|---|
| A chained INITIAL PROGRAM LOAD | 263 / 38 | 059b0a42 (1b.5) |
| Unit Ready is the unit's | 793 / 76 | 059b0a42 |
| A console WRITE ends at its END code | 848 / 83 | 059b0a42 |
| INITIAL PROGRAM LOAD pressed in a hung program | 837 / 29 | a1cf5257 (1b.7) |
| The same from the tape, where it stands | 840 / 29 | a1cf5257 |
| EKJ vs UNRJ: which channels are installed | 949 / 68 | 09909d88 (1b.1) |
| COPY CONTROL WORD into protected storage | 685 / 52 | ca3d59bc (1b.2) |
| The end of the disk | 8259 / 606 | 15218f31 (1b.3) |
| The same at arc 4095 of a whole 353 | 8259 / 606 | 15218f31 |
| AD for a control word, EPGK for a data word or refill | 2410 / 111 | a3ce4258 (1b.4) |
| A READ that ends inside a disk arc | 2225 / 19 | 893e2adf (1b.6) |
| REFILL and REFILL ON COUNT ZERO set the index indicators | 629 / 50 | 893e2adf |
| Exchange Program Check never comes with End of Operation | 259 / 20 | 3837b6a2 (F1) |
| End Exception and End of Operation | 488 / 37 | 848677f1 (F2) |
| A console READ with the keyboard not enabled | 206 / 15 | c116bfe2 (F3) |
| CONTROL sends eight bits | 1011 / 85 | 6abdd1a7 (F5, F8) |
| A rewind's channel signal waits for nobody | 3504 / 345 | 5a4e42e2 (F6) |
| LOCATE, RELEASE and COPY CONTROL WORD with no unit | 638 / 47 | 0467b7f9 (F7) |
| An I/O instruction's right half, bits 32-50 | 111 / 10 | 93fede76 (F9) |

Gone: "EKJ vs UNRJ -- no channel and no unit are different rejects" (210 / 17); 09909d88 rewrote its deck, and it is the
renamed section above. That accounts for 1340 -> 1358 sections.

502 reports from 501 sections were compared. The other sections print no halt report, so this comparison says nothing
about their clocks.
