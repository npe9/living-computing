# `cloud/integrate-3`: ten cloud branches on integrate-2 and master (2026-12-27)

Base: `cloud/integrate-2` (`0948c0fa`) merged with master (`f76b6c7e`, later
`d28ff999`; neither brought anything new in `pim/`).

## What it holds

In the order merged.

| Branch | Tip | What |
|---|---|---|
| lit-review | `85a21ca2` | the literature review of 2026-12-27; DISC's nemuri text against FGCS'92 |
| a7a0-review | `f0e8a71f` | F6: the stricter held words (melt, frozen lists, unbound variables stored) |
| papyrus-pterm | `c61bd402` | PAPYRUS with its P_TERM execution system on PIMOS; Save, press, Delete |
| leftover-psi-tools | `a806b972` | the magnetic tape system, the KL0 tracer, Edips's macros and undo |
| leftover-pim-side | `a4566682` | several FEPs and a remote one, a PIMOS file system in KL1, the CSP console, lost goals reported at a collection |
| missing-interp-gc | `66565c9c` | its one later commit: the PSI tests with collections forced |
| leftover-lit-fetch | `41408b6e` | 73 ICOT reports (TR, TM), each checked against SHA256SUMS |
| apps-leftovers | `33300340` | EUODHILOS's rest of p107, KWIC's search, save and results window, CIL's trace |
| f5-rs-split | `ef19efbf` | F5: R and S as two stages |
| tutorial | `84636ca7` | `docs/tutorial.md` and its check; a class catalogued again on `ref/psinative` |

The last three were said to be still worked on at 20:30Z. Their tips did not
move from 20:33Z to the merge and were 1 h 13 min to 3 h 58 min old at 21:18Z.
Not merged, since their names are not of the kinds asked for and they moved
during the round: `cloud/held-oracles` (it holds apps-leftovers) and
`cloud/net-n1-n3`.

## Conflicts, and how each was settled

The generated documents (`gaps.md`, `run_everything_plan.md`,
`standin_audit.tsv`, `apps_plan.md`, `esp_census.md`, the STATE files) were
written again by their tools. README and status lines keep both sides.

| Merge | Where | Settled |
|---|---|---|
| a7a0-review | the numbers F6-38..F6-41, taken since by the eighteenth milestone | its four decisions are **F6-45..F6-48** here (one commit before the merge does that alone) |
| | `kl0.py` | both sides: the eighteenth's code and the stricter words |
| | pins of the censuses, the boot, `kl0_check`, `kl0_count` | measured again on this tree (below) |
| papyrus-pterm | `kl0.py` dynclause, `apps_simpos.py` assert | an asserted fact or rule is copied as a stack vector (PAPYRUS); a rule runs by the interpreter (integrate-2) |
| | `library_utility.esp` | both sides' local predicates |
| leftover-psi-tools | documents and pins only | |
| leftover-pim-side | `demo.py` | the other FEPs' lines, and the login by `--password` alone |
| missing-interp-gc | `test_tutorial_me.py` | the collection asked for is looked for among forced ones; nothing is asked for with no heap model |
| apps-leftovers | KWIC's search, made on both sides | integrate-2's `espc.py` (macro vectors, `or_string_elements/5`) and shared stand-ins; the branch's own coordinator, lock, `parent/2`, `login_user/2`, `assign/2` and `find/3` in the driver are gone. Its results window, save and search route stay beside the print route |
| | `basic_window.esp`, `as_menu.esp` and six more stand-ins | one definition of what both had, and the branch's new parts (`key_source`, `a_pmacs_window`) |
| | EUODHILOS | both routes, `print` and `p107` |
| lit-review, f5-rs-split, tutorial, leftover-lit-fetch | at most one line of `run_tests.sh` | |

## What broke only once merged, and was mended here

- **The stricter words met newer code.** `list_index.esp` melted a list inside
  the vector it had frozen, and read a list its caller had frozen; FORMULA
  stored a stack vector and melted it; ASTRON melted what was not frozen;
  `as_menu.esp` compared ids holding frozen lists.
- **`ref/psinative` follows `kl0.py`** in F6-45..F6-47 (its README).
- **`with_lock` `locked/2` was wrong on integrate-2.** It answered 0 for an
  object nobody has locked. ICOT's `functions.esp` `lock/3` has a second clause
  for that case, so it must fail. With both clauses open KWIC's search gave
  every match twice; the print route's 53 pages do not change.
- **The KL0 tracer** passed `enter_pred/1` an argument that is gone (gap G1).
  It cannot trace on `ref/psinative`: attaching fails there, and the window
  says so.
- **`string_buffer`** was made twice (tapes, floppies): one stand-in now.
- **The Bluespec PSI-III** ran on past 682d, stsubVC's exception entry, where
  `ref/psi3` stops since F6-47: `Psi3Pu.bsv` stops there too. Its lockstep's
  counts are pinned again (reasons in `ref/psi3/kl0_bsv.py`).
- PROTON failed on `ref/psinative` on integrate-2 already (its class catalogued
  twice ran the old code); the tutorial branch's fix mends it.

## Pins moved

| Pin | From | To | Why |
|---|---|---|---|
| `test_csp` outcomes: success / failure / refused / exception | 4201 / 1483 / 5928 / 36 | 3340 / 1480 / 5802 / 1026 | F6-47: 990 rows stop at the store of the census's own unbound argument; `locked/2`: 2 rows success -> failure |
| `test_csp` categories run / artefact / files; supplied | 5720 / 5683 / 132; 2177, 2144 | 5846 / 5563 / 126; 2171, 2138 | F6-47, the same rows |
| `test_espc` FEP census: success / failure / refused / exception | 911 / 290 / 558 / 17 | 614 / 295 / 537 / 330 | F6-47: 313 rows; `get_class_object/3` fails on a class not loaded: 3 rows; `locked/2`: 3 rows |
| the same with recipes | 993 / 364 / 402 / 17 | 684 / 369 / 381 / 342 | F6-47: 325 rows; the same 3 and 3 |
| their slot-constant counts | 325, 122 | 310, 107 | F6-47: 15 rows each |
| `test_kl0` census: success / refused / exception | 332 / 164 / 18 | 250 / 162 / 102 | F6-47: 89 rows |
| `test_csp_impl` steps: init, boot, `impl` pins | 49,560; 16,613,358; 14,714,816 | +10; +42; +12 | `pmacs_request` freezes, `post_queue` marks (the branch's own differences) |
| `test_csp_ipl`, `test_csp_pmp` steps | 1,843,863; 7,894 | +12; +2 | the same |
| `kl0_check` cells, with a form | 28,929, 14,525 | 28,462, 14,324 | the 89 rows run fewer cells |
| `kl0_count` held census | 433 of 522 alike, 192 stores refused | 522 of 522, 0 | F6-47 |
| `kl0_count` boot | 75,738 instructions | 76,513 | +588 the queue's third element; +187 PAPYRUS's window sweeps in the coordinator |
| `test_simpos_disk` stand-ins | 310 | 324 | 13 (tapes, tracer) and CIL's `scrolling_on_off_menu` |
| `test_system_tracer` box numbers, one address | (7), @8b | (8), @8c | `post_queue` given/3; `process.esp` grew on integrate-1 |
| six screens: three of the tracer, three of PAPYRUS | | | the same; PAPYRUS's pane shows the text round the point, as integrate-2's Pmacs windows do |

Each census was dumped row by row before and after every merge that moved it.

## Checks

On `b2`: `d3f45c89`, the last commit that changes code; after it only this file and one
injection table changed. On `9c`: `9c59f5f1`'s code, or the commit before it;
between the two only `Psi3Pu.bsv`, `kl0_bsv.py` and tables changed.

| Check | On | Result |
|---|---|---|
| every check of `quick_checks.sh`, `run_everything.py --check`, `esp_census.py --check`, all `psi/test_*.py` on `kl0.py`, a class a job (run as jobs, not by the script itself) | b2 | 219 of 219, and `ref/rcn/test_supinf.py` alone |
| `state.py --check`, `gaps.py --check` | b2 | PASS (in the above) |
| `bsv/run_psi3_lockstep.sh`, six jobs | b2 | PASS, every compared word equal |
| `kl0_check.py --suite`; `kl0_count.py --check` | 9c | PASS (3,636 samples; no store refused) |
| `kl0_check.py --injections --check` | 9c | 126, 115 caught, as pinned |
| `kl0_count.py --inject` | b2 | 116, 103 caught (integrate-2's 13 are still not caught) |
| `ref/native` `cargo test --release` | 9c | PASS |
| `shell_check.py --n 4` | 9c | 36 of 36 |
| `demo.py --n 16 --heap 10000000` | 9c | PASS, 26 steps, nq13 73712 |
| `gc_crosscheck.py 2`; row 47's `crosscheck.py 2 rmonitor` | 9c | traces identical; exit 0 |
| `record_fep.py --check`, `fep_multi.py` | 9c | PASS |
| `lockstep_all.py` | 9c | 371,455,955 instructions, no difference; `papyrus` is reported DIFFERENT for the padding of a printed time only |
| Bluesim, bsc 2026.01: pu_lockstep, pu_machine (bounded), pimm_lockstep, smoke, neg, kl1b, nu, link, nu_routed, mesh, sdram, fepemu, win | 9c | all PASS |
| `tutorial_check.py`, all 15 sessions | b2 | PASS |
| injections: held_stricter 11, papyrus_link 8, papyrus_edit 8, system_tracer 16, printer, clause_args_unshared | 9c | all caught, as documented |
| injections: KWIC's 14 touched ones | b2 | all caught; two texts or sets corrected since |
| injections: EUODHILOS 49 | 9c, b2 | all caught; 13 sets gained the print route's tests; `sheet_kick_missing` seen only as a timeout |
| injections: interpreter 12 | 9c | 11 caught; `frozen_term_copied` changes nothing since F6-46 and was taken out |

## For the local full suite

`run_tests.sh` was not run. Not covered above, so for it to confirm:

- F4: `f4_count.py --boot` and `--injections`; the F5 counted boot
  (`run_pu_machine.sh --counted --check`, by hand) was run on f5-rs-split only.
- `bsv/run_u4b_compare.sh` and what `run_tests.sh` runs around the benches.
- Session time limits: here the PSI tests ran three or four at a time.
- 29 test files are not named in `run_tests.sh` (`test_euod`, `test_sum`,
  `test_gog_esp`, `test_printer`, `test_gc`, ...); `quick_checks.sh` runs them.
- Two test files that build PDSS at the same moment (`ref/rcn`) disturb each
  other: `test_supinf.py` failed so once and passes alone.

Still to be run on f5-rs-split's own injection table: `split_r_any_answer`,
`split_s_takes_late`.

## Questions for the owner

1. **A frozen list met by a list pattern.** F6-46 stops the run; F6-43 (the
   later decision, not made yet) wants a silent failure, as the held words do.
   Recommended: keep the stop; it found four faults in this round.
2. **A stack vector stored in a slot** (F6-47's open half). The cut that made
   CAL do it is settled since gap G1. Recommended: refuse it too, in a step of
   its own.
3. **The KL0 tracer on `ref/psinative`** cannot trace. Recommended: leave it to
   `tools/simpos.sh` for now.
4. **The 29 tests outside `run_tests.sh`.** Recommended: have it run
   `quick_checks.sh`'s list.
