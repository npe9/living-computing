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


## F5 first batch: the harness-filled readings in the Bluespec PU (2026-12-08)

Plan F5, decision 2 (`docs/pu_fast_plan.md`): the Bluespec mirror is
batched at milestones. Since the last catch-up (F3 family (D), af5fd0ba)
every new reading of `pu.py` is word-scoped and **inert in pu.py**: a
harness puts its words into pu.py's sets while it runs
(`u3e_blttbl.apply_blttbl`, `f4_count.apply_families` with F4's
`apply_f4`, `u3e_packet.admitted`). The Bluespec PU mirrors them the same
way.

- `bsv/PimKl1PuWords.bsv` (GENERATED by `u4_lockstep.py words`, checked
  by every `record`): one function per mirrored pu.py set, the words pu.py
  starts with and, per group, the words each harness adds: `blt` (bit 0),
  `fam` (bit 1), `pkt` (bit 2). `PimKl1Pu.bsv` reads every word scope
  through these functions (the inline `upc ==` chains of the earlier
  steps moved there); the readings themselves are hand-written there.
- The bench's MODE register says which groups are on. The recorder pokes it
  before each held word from pu.py's own sets (all of a group's words in:
  on; none: off; some: the record fails), so the gate follows the harness.
- New Bluespec readings: S2 select 0 = IR (`IR_S2_WORDS`, with WRBF
  `IR_S2_WRBF_WORDS`), DSTF c at RFAR's low byte (`RFAR_LOW_WORDS`), the
  ALU constant EM2 / EM1 though the field is shared
  (`ALU_CONST_EM2_SHARED_WORDS`, `ALU_CONST_EM1_SHARED_WORDS`), cancel
  keeping MDR2 (`CANCEL_KEEP_MDR2_WORDS`), sub_with_one a - b - 1
  (`SUB_WITH_ONE_WORDS`), shift by b & 31 (`SHIFT_LOW5_WORDS`), CNDF 1 on
  an add (the carry out; was a stop), DSTF e generalised (jr := the
  previous word's ALU at any SPECIAL_DST word naming jr; an unnamed EM1
  stops), TTV_STAMP; the rest are word lists for mechanisms the PU had.
- Copied PUs (f4_segments' projections, u3e_blttbl's new_atom run, the
  packet probes) are runs of their own: the recorder hooks
  `PU.__deepcopy__`; the copy's whole state and memory are initial pokes
  (new pokes: jr as SREG 16, the set_alf latch, ALFP; a projection's
  View-backed memory is materialised once, `adopt`).
- New lockstep runs (pinned in `u4_lockstep.py` PINNED): `na_run`
  (decision 8's new_atom run from 4e85, 100 words: the BLT words 4e8a
  CNDF 1, the 4e91 / 4e94 / 4e96 / 4ede shifts, 4e96's EM1 constant),
  `f4_count` (F4's counted run from BOOT0_ENTRY, 26079 words) and
  `f4_boot` (from BOOT_ENTRY, 24174 words, reaches ADF 3 at 0da3), and
  `f4_seg.00-12` (the f4 segments' 13 pinned starts after F4's fourth
  milestone, 28267 words, five stops as ref: 2212, 30c1, 3498, 4d82,
  4e8a; 8 segments and 20999 words before that merge). `sweep_on` is the whole-WCS sweep again with the
  blt and fam words on (21454 records, 2101 stops), so every mirrored
  word is checked, including words no census run reaches; like `sweep`
  it is left out of the coverage.
- Result: 22 runs, every held word and stop equal to ref/pu; Bluespec
  coverage of image 2 1220 -> 1623 words, 1724 on F4's fourth milestone
  (74c8c8c2, its new arms matched with no Bluespec change) (syspsi 0, no syspsi run).
- Injections (OBSERVED in the module docstring): 14 new, 12 caught; two
  are reached but undiscriminated (UNCAUGHT): `f5_const_em1_off` (no
  reached state has EM1 otherwise busy while EM2 is) and `f5_low5_off`
  (5092 / 50b3 shift by 1 in the sweeps). Three older injections whose
  text was stale were re-targeted (jmpf8_cndfc_off, wsel_d_no_upper,
  dpt_ir_pull_kept), and the three word-list ones now edit the
  generated list.
- Not mirrored (fam words no census run reaches, with new mechanisms):
  ALF_CARRY (3768), ALU_EM2_MRB_OP (6051), DEREF_SETUP (3439),
  END_DROPS_MSTK (37f5), MCF_LC_ALF (3765, 37b6), MSTK_READ_POP (50be),
  JR_PLUS_N, LOAD_JR, the exsw01 / exsw02 / GMI flag readings, and the
  method patches of FAMB6 / FAMA5-7 / FAMB3-4. The packet group
  (`u3e_packet`: DR_SEL_WRBF, MCF_30_SR, JMPF8_TAG0, exsw02) is the next
  batch; its MODE bit 2 is wired but has no words yet.

## F5 second batch: the packet group in the Bluespec PU (2026-12-09)

The readings `u3e_packet.admitted()` puts into pu.py's sets while a probe
runs (F3 (C) past 4828) are mirrored in `bsv/PimKl1Pu.bsv`, gated by MODE
bit 2 (`pkt`), their words generated into `PimKl1PuWords.bsv` as before.

- New Bluespec readings: S1 select 0 = DR at `DR_SEL_WRBF_WORDS` (4828,
  whatever the word's WRBF, as pu.read_sel); MCF EM1 30 '++ sr' (R01 + 1)
  at `MCF_30_SR_WORDS` (41fd-4200; stop reason 69 when R01 is not a known
  value); JMPF 8 'goto if cond' at `JMPF8_TAG0_WORDS` (4258); the flag
  exsw02 (`PACKET_MCF_FLAGS` set / reset, MCF 0a / 02 sub 17, and
  `PACKET_FLAG_CONDS` 17, as a condition and as a JMPF 8 flag goto), flag
  index 14, after the sorted thirteen. The other packet words (CND1,
  J1_CNDF, shifts, ADF 3, sub_with_one, S2 immediate with WRBF, DSTF e jr,
  goto jr) are word lists for mechanisms the first batch mirrored.
- New lockstep run group `pkt`: `u3e_packet.PROBES`, each a copy of u3e's
  state at 1157 (OURS order, as the probes are pinned), every cell an
  initial poke, checked against `u3e_packet.PINNED`: 8 PU instances, 1378
  held words, the three pinned stops (46f0 and 4833 a read of memory never
  written, 11f9 JMPF 9 with no usable condition) equal. `sweep_on` has the
  pkt group in too (MODE 7): 21501 records, 2054 stops, all identical.
- Result: 23 runs, every held word and stop equal; Bluespec coverage of
  image 2 1724 -> 1893 words (1945 after merging F4 fifth, whose own was 1776; its 17 f4 segments matched with no Bluespec change; the receive routine 46eb-4710, the poll
  035c-0366, START's network set-up, the event arm and past 4828 to 11f9).
- The fam mechanisms still not mirrored (the first batch's list) are
  reached by no lockstep run. Their words (`f4_count.apply_families`'
  additions to unmirrored sets: 3439, 35f0, 366b-367e, 36c3, 36f7, 3727,
  3731, 3765, 3768, 377b, 3784, 37b6, 37f5, 50be, 6051) appear only in the
  two sweeps' output; and f4_count / f4_boot / f4_seg, which run with every
  family applied (the method patches too), match word for word. The fam
  flag readings (synth_float's exsw01 / exsw02, MCF sub 16 / 17 and
  conditions 16 / 17; synth_scsi's GMI condition 1c) stay unmirrored under
  MODE bit 1: the Bluespec exsw02 is gated on bit 2 alone (the same
  reading as fam's exsw02, which no fam run reaches).
- Injections (OBSERVED in `u4_lockstep.py`'s docstring): 9 new, 8 caught
  (the pkt gate by the sweep at 46f1; DR with WRBF, MCF 30 off and + 2,
  TAG0 off, exsw02 set inverted / MCF off / condition off by sweep_on and
  pkt.01, DR also by pkt.00). `f5_exsw02_jmpf8_off` is UNCAUGHT: no word of
  the WCS has JMPF 8 with CNDF 7 EM1 17, so the JMPF 8 flag-goto arm for
  exsw02 (pu.py's RULES['jmpf8_flag']) is mirrored but unreachable.
