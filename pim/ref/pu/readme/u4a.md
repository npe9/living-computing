# `ref/pu/`: U4a: the Bluespec PU in lockstep

Part of `ref/pu/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `ref/pu/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: ref/pu/README.md@80154f73 lines 1756-1835 -->
## U4a: the Bluespec PU in lockstep (2026-11-28)

`bsv/PimKl1Pu.bsv` (`mkKl1Pu`, about 1000 lines with its types and
decode functions) is the PU's E stage in Bluespec, executing the held
control store: the WCS (32 K x 64, image 2 then syspsi from `6800`,
`pu_store.Stores.kl1_wcs`) and the TGT (sysinit's KL1 table at `5300`)
are RAMs loaded at elaboration from `build/pu/wcs.hex` / `tgt.hex`,
which `u4_lockstep.py record` writes from the held archive at build time
(gitignored; no word of the image is committed). It models exactly
`PU.evaluate` / `PU.commit` under the decided `RULES` (their default
values, no injection arm), each reading labelled with its `RULES` key or
table; every undecided field value is a loud stop (`X upc reason`): the
decoder is a whitelist. A word runs in five rules: fetch, phase 1 (the
S1 / S2 buses), the ALU with ADF / DSTF, MCF and the memory operation,
the condition and the sequencer, and the commit of everything at once.
Memory is a separate unit behind `PuMem` (the CU's place), here a
Bluesim-only BDPI sparse store (`bsv/PimKl1PuMem.c`, ref/pu's flat dict,
OURS). Values carry a kind (none / value / POISON / STALE / UNKNOWN):
ref/pu's markers, carried as bench instrumentation (OURS, like X bits)
so the PU stops where ref/pu does for the same reason.

The lockstep (`bsv/run_pu_lockstep.sh`, in `run_tests.sh`; the method
is `ref/pu/u4_lockstep.py`'s docstring) replays the harness and lets the
Bluespec PU compute the firmware: `PU.__init__` / `evaluate` / `commit`
are wrapped from outside (no line of ref/pu changed), whatever the
harness wrote between held words becomes a poke, and every cycle record
(reads, work-register and register-file writes, memory, COND and its
cycle, TDAR, MCF, flags, the alf latch, push / pop, and the next
micro-PC the PU computed itself) is compared as text. Pinned in
`u4_lockstep.PINNED`:

| run | held words matched | stop (both) | pokes between words |
|---|---|---|---|
| append2 | 17310 | none | 212 |
| suspend | 17362 | none | 136 |
| stream | 17544 | none | 356 |
| slice | 17801 | none | 132 |
| crr_proceed | 17569 | none | 113 |
| slice_short | 17554 | none (its pinned stop, cell 201, is the harness's) | 94 |
| crr_proceed_short | 17426 | `219f` ALU input from a read of memory never written | 91 |
| twovar | 17420 | none | 134 |
| prio | 17154 | `1d94` CNDF 1, undecided | 37 |
| ECR probe | 3 | `203a` CCF 1b, not modelled | 2 |
| append2, PMPF set | 17312 | none | 212 |
| sweep (every non-zero WCS word once) | 20761 | 2794 stops, ref's reason among the PU's each | 44712 |

The sweep (`u4_lockstep.sweep`) runs each of the 23,555 non-zero WCS
words but `6c21` once, from a synthetic state (OURS: every register,
An, IR and flag set, COND and TDAR the S stage's), restored after each
word: it checks the whitelist on the whole store, not only on the 515
words the pinned runs reach. A stop matches when the microaddress is the
same and ref's reason (its message, mapped by `u4_lockstep.REASONS`) is
among the stop bits the PU set.

The pokes are the harness's: the S stage's set-up (IR, the operand
registers, MDR / MAR loads, TDAR 'S', COND 'S', the MRP / COL reports),
the calls' -1 sentinel on the micro stack, the boot's OURS cells and
flags; none is a value a held word wrote. The boot is about 17,000 of
each run's words. Injections into a private copy of the Bluespec PU
(`u4_lockstep.py inject`, OBSERVED in its docstring, each also caught by
the sweep): SC2F rotate by 4k (the boot runs FAIL at `204c`), CNDF 5
inverted (8 runs at `2214`), JMPF a / b polarity reversed (`336e`),
case_tag_setup column k (`0c0c`, `1c65`), and the stop path: CNDF 1
forming False instead of stopping (prio at `1d94`). Select d's EM1 upper
bound, removed, is not caught (no held word reaches it).

Coverage (`ref/pu/pu_coverage.py`, pinned, shown by `tools/state.py`):
the pinned ref/pu runs execute 565 of the 18,343 non-zero image-2 words
(3.1 %) and none of syspsi's 5,213; the Bluespec PU 515 of them in
lockstep (u3_goals' runs; check_pu's and u2_append's are not replayed).

What blocks removing `mkPimmExec`'s sequencer (the plan's U4 "done"):
the core suite (`bsv/PimmStages.bsv`, the PIMOS lockstep tests) runs
KL1-B instructions whose held routines ref/pu has never executed (97 % of
image 2: the built-ins beyond the scheduler, GC, the shoen, the SCSI and
network paths), and the D/A/R/S stages are still the harness's stand-ins
(`setup.py`, OURS), not Bluespec stages. Next: replay check_pu and
u2_append as well; a Bluespec S stage in place of `setup.py`'s pokes;
U3e (the PIMOS boot) for coverage.

<!-- end verbatim -->
