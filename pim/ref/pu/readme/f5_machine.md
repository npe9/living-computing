# F5: the machine around the Bluespec PU, and the boot to Shell>> in Bluesim

Plan: `../../../docs/pu_fast_plan.md` F5. The E stage alone: `u4a.md`.

## What runs

| Part | Where | Source |
|---|---|---|
| E stage (the held microinstructions) | `bsv/PimKl1Pu.bsv` `mkKl1Pu` | HELD words; readings as `pu.py` |
| D stage: the instruction cell, its decode entry | `bsv/PimKl1Machine.bsv` `mkSStage` | HELD decode table (start, tag immediate, nano-code) |
| A stage: the next address in R04, the second cell (dpt_ir) | `mkSStage` | OURS, as `state.a_stage_r04` (`A_STAGE_NEXT` in `anext.hex`) |
| S stage: operand set-up, dereference, chain reports, TDAR, the start row | `mkSStage` | `setup.py` form by form, OURS / INFERENCE as labelled there |
| Instruction loop, the next address (`routine_check.held_npc`) | `bsv/PimKl1MachineTb.bsv` | OURS |
| Memory | `bsv/PimKl1Cu.bsv` `mkPimCU` (2026-12-22): the I- and D-caches, split-phase; main memory `bsv/PimKl1PuMem.c` behind it | CITED sizes and mapping; INFERENCE / OURS timing (`f5_cu.md`); main memory OURS: a Bluesim-only store in C, 4096-cell pages |
| FEP, SCSI bus, alarm, keystrokes | `f5_machine.py` with `f4_count.deliver_reply` / `fire_alarm` and `ref/pimm/fep.py`, over `bsv/PimKl1Bridge.c` | OURS (owner decisions 19-22, 30, 36, 39) |

**From a tape: nothing.** The pokes U4a recorded between two instructions
are computed by `mkSStage`.

**From Python, at run time:** the start state (f4_count's start: the cold
start's registers and the boot's cells), and the devices at the idle goal.
The devices run only there, with no event pending: they read and write the
machine's memory, set W1f's event bit and the flags slit_check and GMI.

**From Python, at build time:** the tables in `build/f5_machine/tables`
(gitignored: they hold words of the held stores). Which form an entry has
is looked up by instruction name in `setup.py`, in Python; the Bluespec does
not derive it from the nano-code. `sdec.hex` packs, for each
decode entry, the held start, immediate and nano fields with the form and
entry sets `setup.py` gives it. `stags.hex` holds the tags that word-scoped
triples admit (owner decisions 31 and 32). `f5_machine.readings()` refuses to
build them when a switch of `setup.py` stands otherwise than the Bluespec
reads it, so a later milestone cannot move one side alone.

A start `setup.py` raises SStageUnknown for stops the machine ('S stage'
event with a reason); a held word `pu.py` does not model stops the PU, as in
U4a.

## Third batch in `PimKl1Pu.bsv` (2026-12-20)

What the Shell>> route uses and the PU did not have: the zero word 65fe as
a no-operation (`ZERO_NOP_WORDS`), the misc-unit words 1edc-1ede, the timer's
upper cell (2156), cond GMI (60c7), TDAR held at 0d94, the set_alf latch's
carry (51b9 / 51bc), the previous ALU result with its tag. The lockstep cut
at 65fe is gone: image-2 coverage 3526 -> 4037 words in `u4_lockstep.py`.
Not mirrored, not reached by the boot, still loud stops: FAMB6 56e8 / 56ea /
56ef / 559b, FAMA5 256e, FAMA6 50d5, FAMA7's carry chain 5136 / 513a / 5121 /
519f / 51a3 / 5142 / 51ae, FAMF's LOAD_JR, JR_PLUS_N, LC_ALF, ALF_CARRY and
END_DROPS words, 50be.

## Segments (`f5_segments.py`)

The E stage against `ref/pu` from each of f4_ckpt's checkpoints, 2000
instructions each with the S stage's pokes recorded, then four instructions
around the first use of every held word those did not reach. 2026-12-20:
**458 segments, 2,626,717 microinstructions equal, 5049 of the boot's 5049
distinct held words executed.**

## The boot (2026-12-20)

`f5_machine.py --counted --check`: one machine from instruction 0.
- **200,226,415 instructions, 1,094,520,003 microinstructions, 219
  instruction kinds**, stopping at the idle goal with the FEP model holding
  the shell window's GETL: F4's counts and stop.
- Equal to `ref/pu` at all 229 checkpoints and at the stop: the registers
  (R, W, A, the work registers), flags, COND, TDAR, the set_alf latch, istr,
  jr, IR, the next address, the counts (in all and per decode entry), every
  memory cell (5.9 million at the end, compared one by one, not by digest)
  and the devices' log.
- The console ends `Good luck!`, `Shell>> `.
- 2,284 s in the simulator (479,000 microinstructions/s, with four other
  heavy processes on the 16 cores), 38 minutes in all.

`--pieces`: the same boot as 230 stretches, each from one of `ref/pu`'s
checkpoints to the next, 200,226,415 instructions, 1,094,520,003
microinstructions, all equal (about 12 minutes with 4 jobs).

Speed, 2026-12-20, load about 10 of 16 cores: the E stage alone 480,000
microinstructions/s untraced and 14,000 with every record printed; the
machine 464,000 over the first 500,000 instructions. No throughput work was
needed; only the records must not be printed in a long run (1.09 G of them
would take about 21 hours).

**Restart.** Every 10,000,000 instructions the machine's whole state and
memory and the devices' are saved (`build/f5_machine/save`, two kept, about
115 MB each); `--resume` goes on from the last. Checked: a run killed with
SIGKILL at 200,100,000 and resumed ended equal at the stop.

## Running it

| Command | What | Time |
|---|---|---|
| `bsv/run_pu_machine.sh` | in `run_tests.sh`: instructions 0 to 10000 record by record; 200,200,000 to the idle stop when the checkpoint set is there | 32 s and the build |
| `bsv/run_pu_machine.sh --counted --check` | the whole boot, MANUAL | 40 min |
| `bsv/run_pu_machine.sh --counted --check --resume` | go on after an interruption | |
| `bsv/run_pu_machine.sh --pieces --jobs 4` | the boot cut at the checkpoints, MANUAL | 13 min |
| `bsv/run_pu_machine.sh --trace START N` | N instructions record by record, to look into a difference | |
| `pypy3 ref/pu/f5_segments.py --jobs 4` | the E stage's segments, MANUAL (after `run_pu_lockstep.sh`) | 20 min |
| `pypy3 ref/pu/f5_inject.py --jobs 3` | the injections, MANUAL | 45 min |

All but the first need the checkpoint set of `f4_count.py --boot` (PyPy).

## Injections, OBSERVED 2026-12-20

`f5_inject.py`, each in a private copy of the sources, run on 52 stretches
(the 100,000-instruction ones of the millions 0, 191, 199 and 200, and every
tenth 1M stretch) until one differs. **44 of 45 caught**; the control, with
nothing injected, is equal on all 52.

| Injection | First difference in |
|---|---|
| imm_tag_off, label_plus1, label_odsf_mdr2_off, dpt_as_ir, col_one_unbound_off, chain_mar1_untagged, mdr2_own_off | stretch 0, a stop within 100 instructions |
| zero_nop_off (at 502), direct_mrb_row_off, anext_off, m1direct_off, xtdar_mar1_untagged, other_row_off, walk_one_hop, col_always, mrp_srp | stretch 0, a stop before instruction 1000 |
| match_direct_mrb_off, cond_s_inverted, tdar_held_off, smv_mar1_x1, npc_end_word_off, c16_zero_ext, mdr2y_off, tag_mar2_off, chain_match_off, odpf2_deref_off, odpf2_unbound_off | stretch 0, a stop before 10000 |
| mrp_data_only, other_mrp_off | stretch 0, a stop at 66773, 68115 |
| misc_nop_off | 800,000, a stop at 819,247 |
| g4match_off (2 words, 1 cell), prev_alu_untagged (jr's tag), mem_tag_bit (5 cells) | stretch 0, only at the compare of 100000 |
| refx_row_off (1 word) | 191,000,000, at the compare |
| gmi_off | 191,662,962, its one use |
| idle_alarm_bit_off | 199,200,000: the run does not end (killed after 180 s) |
| xy_row_off, at_entry_off, timer_high_off | 199,200,000, 199,700,000, 199,300,000, at the compare |
| alf_carry_off | 199,892,008, its one use |
| bn_mar2_x (5 words) | 199,800,000, at the compare |
| label_cell_cond_off, coll_other_off, const_c16_zero_ext | 200,000,000 (stops at 200,017,657 and 200,002,563 for the last two) |
| fama3_row_off | NOT caught, all 52 equal: the boot never takes the row (with the arm made a stop, all 230 stretches of the boot run equal) |

`idle_alarm_bit_off` is caught by the time limit, not by a compare.
Re-run 2026-12-22 on the machine with the CU (23edecb3), with the CU's own
14: 60 of 60 as expected, every one of the 44 above caught again
(`f5_cu.md` "Injections").
Re-run 2026-12-22 on the pipeline (39a13226, `f5_pipeline.md`
"Injections"): the 44 caught again, with the CU's and eleven pipeline
injections.
Eleven of the 44 are caught only past 191 million: the first instructions
of the boot alone would not have shown them.

## Open

- Done 2026-12-22: the CU under the PU, split-phase (`f5_cu.md`). Main
  memory behind it is still the C store.
- Done 2026-12-22: the PU in stages, D / A / R / S / E with F, E a
  microinstruction a cycle, D fetching ahead (`f5_pipeline.md`).
- Done 2026-12-24: R and S overlap E, with the interlock of
  `f5_pipeline.md` row 16.
- The devices act only at the idle goal (owner decision 39). A device on the
  machine's own network interface, answering while instructions run, would
  change the order of events and needs a new oracle.
- The start state is `f4_count.start`'s; the held cold start (sysinit, 2000
  on) does not run before instruction 0.
- `mkSStage` follows `setup.py`: its INFERENCE rows are not better founded
  for running in Bluespec. They are equal, not independent evidence.
