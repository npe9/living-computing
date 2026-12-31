# Deep sweep 2026-12-29: follow-up

What was done with each finding of `docs/deep_sweep_2026-12-29.md` §3
(rows 1-35) and §4 (C1-C15). Each row is one of:
- **FIXED**: behaviour changed, with a test and an injection;
- **LABEL**: a doc, header or label corrected, with no behaviour change;
- **LISTED**: not done, with the reason.

Every page named FIXED or LABEL was read on the page image unless the row
says "not re-read".

## §3 findings

| Row | Source | Outcome | What changed |
|---|---|---|---|
| 1 | TR-792 p.24 Fig. 8 | FIXED | Owner decision 2026-12-29: adopt. New drive ROBOT, `psi/test_mendels_robot.py` (5 tests; added to `run_tests.sh`), tapes `psi/mendels_tapes/robot.json` (384 exchanges) and `robot_next.json` (391), screens `docs/simpos/screens/mendels_robot_{net,adjust,tsl,graph,mdl}.png`. The TSL input is the printed set: the domain, three formulas, EXTERN's six rows, `Robot.tsl`. Our EXTERN and formula panes match the page row for row. The decision is recorded at `psi/readme/mendels_drives.md` "(d)", with a new section "The Robot set (2026-12-29)". **FINDING:** the held tableau gives an empty automaton for the printed formulas (`WAR: TSL graph data not exist`). The earlier OURS drives (EDGES, SAVE, CONSTRAIN) and `doc.json` are unchanged and stay pinned. The net is drawn FLAT, an INFERENCE (the subprocess nets are not printed); the hierarchical net is LISTED (owner question 1). Why the automaton is empty is not traced (in plain LTL the formulas are satisfiable): INFERENCE. Injections (`tools/injections/mendels_robot.json`): `two_byte_operator_in_a_name` (esp_reader) was caught by test_printed_run and test_next_run. `first_click_not_only_selects` (the double save click) was NOT caught (the replay is lenient), so it was dropped and recorded in the spec and the test header |
| 2 | TR-500 p.10 (PDF p.11) | FIXED | ROBOT_NEXT types formulas 2-3 in TR-500's printed "fire alternately" form, with ○. The tableau gives a 5-state automaton; graph and mdl run on it. TR-500's conjunction form for CONSTRAIN (example1) was not re-run: CONSTRAIN stays OURS. LISTED |
| 3 | TR-792 p.22 Fig. 6 | LISTED | Read on the page image: a matrix (free and busy states, slot data, external ports input and output; get: from free to busy, write:X, pop:X, guard X>0, body true; put: read:X, push:Y, guard true, body Y:=X+1) and the net drawn from it. Not done because it is a new drive and its own milestone: the slot element, plus guard and body edits in the method editor for two methods (CONSTRAIN edits one method, t1). The figure prints the result, not the keystrokes |
| 4 | TM-078 p.46-47 | FIXED (on master) | This branch first marked the paper held, with a PRINTED table, and LISTED the rebuild. Master's round 5 had already rebuilt the stand-in on the paper (2026-12-28). At the merge (2026-12-30) master's `psi/readme/system_tracer.md` and `system_tracer.esp` were kept, and this branch's text was dropped |
| 5 | TM-090 p.48 | FIXED | `psi/standin/interpreter.esp` interprets `on_backtrack/1`, `/2` and `reset_on_backtrack/1`, and its header cites TM-090 p.48 as PRINTED (C3). `psi/espc.py` compiles `on_backtrack/2` (blt 89) and `reset_on_backtrack/1` (blt 8e). New `test_on_backtrack`. Injections `on_backtrack_not_interpreted` and `espc_on_backtrack_no_shared` were both caught by test_on_backtrack. Limit (OURS): when the choice stack is empty, kl0 drops the goals. Ported to the Rust emulator (`ref/psinative/src/espc.rs`, a BUILTINS array of 100) with the PORTED pin moved. `espc_check.py`: all 50 the same. `lockstep_all.py`: 371,674,876 instructions, no difference. `test_psinative.py` passes |
| 6 | TM-354 p.1-2 | LABEL | `psi/kl0_opcodes.tsv` rows blt 89, 8e and 8a are now PRINTED (PSI-II), covering the rule, the Id meaning and the trap mechanism (C5). Built-in census: `on_backtrack/2` and `reset_on_backtrack/1` left the gap register; `absolute_cut/1` is now "named by TM-354" (C6) |
| 7 | TM-353 p.1 Fig. 2 | LABEL | `docs/simpos/layers/KL0.md` §5 (the UNKNOWN line): the descriptor, table layout and key are now PRINTED for PSI-II. That PSI-III keeps them is INFERENCE. KL0.md:266 was not touched |
| 8 | TM-211 p.2 | LABEL | `psi/kl0_opcodes.tsv` row pmi ca: the unbound case is now PRINTED (PSI-II). That ca is this instruction stays INFERENCE |
| 9 | TM-078 p.33 Fig. 2-3 | LABEL | The headers of `psi/standin/priority_channel.esp` (C4) and `port_set.esp` now cite the figure. 10 NAMED rows (TM-078 p.33), with arrows checked at 400 dpi, were added to `docs/simpos/printed/parts/tm0078.classes.tsv` and `classes.tsv`. priority_channel has one arrow, to as_priority_stream, and no line to channel. priority_port's line to priority_channel is dotted, so it may not be inheritance |
| 10 | TM-078 p.34-35 | LABEL | `psi/standin/list_bucket.esp` header: list_bucket is a printed SIMPOS pool class, and positions follow p.34. 7 NAMED rows (TM-078 p.35, arrows checked at 400 dpi) |
| 11 | TM-090 p.53, p.50-51 | FIXED (small) | `psi/edips.py`: `mode` is no longer a macro order, because meta-commands are not allowed (C7). `test_reading` was updated; injection `macro_mode_allowed` is caught by test_reading. `psi/readme/edips.md`: the macro and grammar rows now cite the pages. Macros in clause syntax are LISTED (it would mean a new macro reader) |
| 12 | TM-078 p.45 4E-9 | LABEL | `docs/simpos/layers/FORMATS.md:175`: 4E-9 is held (C9). Reading the file and code-word format against FORMATS is LISTED |
| 13 | TM-078 p.30-31 4E-2 | LISTED | The resource-management classes (processor, context, area, devices) are not yet compared with the stand-ins. The not-held lines are corrected (C9) |
| 14 | TR-686 p.7 Fig. 14 | LISTED | A formula-to-automaton pair would be a tableau oracle with no net. It needs a new drive whose net has those method names |
| 15 | TM-627 p.1-2 | LISTED | MENDEL/88 notation, and not matched with TR-449 (C15) |
| 16 | TR-449 p.17, p.8, p.12 | LISTED | An older release with ASCII operators (C14). Not input for 5.0 |
| 17 | TR-789 p.5 Fig. 4 | LISTED | A plant-expert net with kanji method names. A future drive |
| 18 | TM-1241 p.3; TR-792 p.5 | LISTED | The 9-argument method form (C13). Not checked against the held `object_mdl.esp` |
| 19 | TM-090 p.40-41 | LISTED | Exceptions and situations are not compared with the stand-ins |
| 20 | TM-078 p.36-37 4E-5 | LABEL | Rows permanent_directory and world added as NAMED (DESCRIBED in prose). `tools/gaps.py` now writes "described in prose, no method printed" for such classes (C8) |
| 21 | TM-503 ch. 6 | LISTED | PIMOS 1 message formats are not compared with the FEP stand-in |
| 22 | TM-503 p.54-56 | LISTED | The lineage for BOOT-16's producer lives in `ref/pu/readme/boot_assumptions.md`, and ref/pu is another agent's area |
| 23 | TM-261 p.1-2 | LISTED | BOOT-08's D-code wording is in `ref/pu/readme/boot_assumptions.md` (ref/pu, out of scope) |
| 24 | TM-213 p.1-2 | LABEL | C1 fixed. The ref/psi3 crePROC note is left alone |
| 25 | TM-232 p.2 | LABEL | `docs/pu_acquisition_targets.md` target 1: a PSI-II assembler built on the general one existed. Fig. 1 shows a machine definition as its input. Read on the page image |
| 26 | TM-572 p.1 | LABEL | `psi/kl0_opcodes.tsv` row blt f4: added the PSI-II mnemonic, from Fig. 3 `jump_unless_less_than X1 X0 Else`. Read on the page image |
| 27 | TM-090 p.54-55, p.44-45, p.42-43 | LISTED | 1985 login menu and compiler. History for the login stand-in, not compared |
| 28 | TR-556 PDF p.4 §2.3, p.6 §4.1 | FIXED (2026-12-30) | `docs/pimm_semantics.md`, the resource_low paragraph: the report comes NEAR the limit (PRINTED). ref/pimm is not changed (C11, owner question 3) |
| 29 | TR-327 p.8-9 | LISTED | A cross-check for the TR-709 CU codes, which is another agent's item (ref/pu) |
| 30 | TR-741 p.10, TR-879 p.25/28 | LISTED | Used as context for row 1: TR-741 Fig. 6 shows the Ver. 4.0 subprocesses. The deadlock trace is not run |
| 31 | TR-353 p.5 §4.2 | LABEL | `psi/standin/as_resource.esp` header cites it as a second print; the file subsystem's code does the registering. Read on the page image |
| 32 | TR-353 p.6-7 | LISTED | History only |
| 33 | TM-078 p.11 | LISTED | C12, undecided |
| 34 | TM-078 p.40-41 | LISTED | Already in `docs/lia_net.md`. Lineage only |
| 35 | lineage | LISTED | Already covered |

## §4 contradictions

| C | Outcome | What changed |
|---|---|---|
| C1 | LABEL | `docs/trtm_sweep_TM_2026-12-28.md:33`: the gray page is the LAST page of each area, per TM-213 p.2 §4.2-4.3 |
| C2 | FIXED (on master) | row 4: master's rebuild kept at the merge |
| C3 | FIXED | row 5 |
| C4 | LABEL | row 9 |
| C5 | LABEL | row 6 |
| C6 | LABEL | row 6. The `on_backtrack/2` gap row closed because espc now has it |
| C7 | FIXED | row 11 |
| C8 | LABEL | row 20. The CLS-permanent_directory evidence was regenerated |
| C9 | LABEL | 4E-2, 4E-6, 4E-7, 4E-8 and 4E-9 are marked held in TM-078 at PDF pp.30, 38, 40, 42 and 44 (titles read on the page images). Files: `docs/simpos/subsystems/gaps.md:59,116`, `FORMATS.md:175`, `named_not_held.md:388-392`, `file_system.md:406-407` |
| C10 | NO CHANGE | The contradiction is mistaken. In `named_not_held.md`, CITED-ONLY means "only the reports name it", and the row already counts TR-061 as on disk ("1/1"). The Coordinator program itself is not held |
| C11 | FIXED (2026-12-30) | row 28; see "Decisions" below |
| C12 | LISTED | TM-078 p.11 does not fix the operand order. Left undecided in `kl0_opcodes.tsv:176` |
| C13 | LISTED | The held `object_mdl.esp`'s 8-argument form against the printed 9-argument form. Not checked |
| C14 | LISTED | An older release. No change |
| C15 | LISTED | The two nets are not matched. Neither is an oracle |

## Gap register

The register went from 758 to 756 rows. Two rows closed: `BLT-on_backtrack_2` and `BLT-reset_on_backtrack_1`, because espc now compiles both.

Evidence cells that changed:
- `CLS-permanent_directory`: "described in prose, no method printed: TM-078 PDF p37".
- `CLS-channel_set`: "named only in tm0078", where before it said no report names it.
- `BLT-absolute_cut_1`: "named by TM-354 PDF p1".
- `SI-interpreter_builtin`: 113 methods, 111 of them HELD.

The stand-in audit went from 2363 to 2364 methods.

`docs/esp_census.md` and the census table in `docs/apps_plan.md` were regenerated, and so was `psi/MENDELS_STATE.md` (a Robot line in `tools/state.py` MENDELS_NEXT).

## Re-pins

- `psi/test_espc.py` test_kappa2:
  - predicates compared went from 20,558 to 20,567; exact matches are unchanged at 2,310;
  - compiled-only rows went from 89 to 95. These are the six on_backtrack local predicates. Our names follow bind_hook's rule; the held names are `$exec_kappa/4$2,$3`, `$close_table/2$17`, `$open_table/3$10` and `$exec_kappa/6$0,$1`. LISTED: following the held naming rule.
- `psi/test_kappa2.py` test_compile: HELD-COMPILED classes went from 11 to 8. kappaLUU_as_kappa_interface, kappa_delete_record_tool and kappaUPT_ACC_KP now compile from source, and the manual's session passes on them.

## Suite

The first full run on 8080aaa02 (`~/pim-suites/deepfix/LOG`) passed everything up to test_espc, including the f4_count `--boot` step (3 h on the loaded machine). It then stopped at the test_kappa2 pin above.

A second run, resumed from the font-sweep setup (`run_tests.sh:104`), stopped at test_kappa2 test_compile (`LOG2.first`). A third resumed run on 2f9f2e93a (`LOG2`) passed.

`LOG_STITCHED` is LOG's lines before the resume point plus LOG2. `tools/suite_verdict.py LOG_STITCHED` gives `PASS (21 expected FAIL lines)`. No single uninterrupted suite run covers all three commits. LOG's part ran on 8080aaa02, which already had every code change (espc, espc.rs, kl0_opcodes, interpreter.esp, edips). The two later commits change only test pins and `psi/readme/kappa2.md`, so the first part's code equals the final code.

`tools/quick_checks.sh` on 2f9f2e93a: `quick_checks: PASS (142 checks)` (`~/pim-suites/deepfix/quick2.log`).

## Decisions (owner, 2026-12-30: "do recommended")

1. No hierarchical Robot net now.
2. Both Robot runs stay pinned; later TSL phases follow ROBOT_NEXT (recorded in `psi/readme/mendels_drives.md`).
3. resource_low is now reported near the limit, in all four models:
   - `ref/pimm/pimm.py` `near_report` (and the priority path in `pimm_pe.py`);
   - `ref/native/src/machine.rs`;
   - `bsv/PimmShBox.bsv` check12/check13.

   The margin `RSC_NEAR` = 10000h (`asm/pimm_layout.py`, generated into the Bluespec) is one resource supply unit. This differs from the decision as first recorded, which named VPIM's unit (2^24); **owner decision 2026-12-30: keep 10000h**. The reasons for 10000h:
   - Pseudo PIM/m PARAM `rscsu` 16'10000 is PRINTED (`docs/multi_pe.md` §5).
   - `pimm_pe.RSC_SUPPLY` already uses it, preferring it to VPIM's 2^16/2^24.
   - The held firmware's quota [c3] is 10000h in the F4 run (`ref/pimf/shoen.py` QUOTA_C, OBSERVED).

   Who writes [c3] was not traced. Using one unit as one PE's margin is INFERENCE. Moving to 2^24 (not chosen) would mean changing one constant (`asm/pimm_layout.py`, `ref/native/src/word.rs`, `test_resource_near.py`); no pin moves, because the tests fund 1000 and 2, which are under both. The rule itself is PRINTED (TR-556). The multi-PE foster-parent path (`pimm_pe` request/supply, `pe.rs`) is unchanged: it already reports when a request cannot be supplied.

   Tests and pins:
   - `lockstep_shoen3.py`: `add_resource` (funded 1000) now reports `[started, resource_added, resource_low]`. Two new parts, "resource: near the limit" and ", bound". Re-pinned from 22 parts and 13,283 lines to 24 parts and 13,876 lines; WAITING went from 18 to 20.
   - New `ref/pimm/test_resource_near.py`.

   Injections:
   - `tools/injections/resource_near.json`: `near_not_checked` and `near_flag_ignored` were both caught by test_shoen3_reference. `near_outermost` was NOT caught (no script nests two near shoens), so it was dropped and recorded.
   - In Bluespec, by hand: the near check in check8 was replaced by `False`. `run_pimm_lockstep.sh shoen3` then failed at part 15 (add_resource), line 177 of its trace. The file was restored from a copy and cmp'd.
   - ref/native's change is a port of pimm.py with no trace test of its own; `cargo test` passes.

   Bluesim lockstep passes for shoen, shoen2, shoen3, prio and atom. synth_shoen `--suite` and m4_shoen pass, and native cargo test is 0 failed. No ref/pu file changed, so pim-inject-rediff was not needed.

## Owner questions (answered 2026-12-30, above)

1. **The hierarchical Robot net.** Should Robot be built with four subprocess classes and M-plug links, taking the subprocess nets from TR-741 Fig. 6 (Ver. 4.0)? *Recommendation:* not now. Those internals belong to another version, and nothing in Fig. 8 depends on them.
2. **The route of record for TSL [4].** Option (a) is the printed formulas, giving the empty automaton. Option (b) is ROBOT_NEXT, using TR-500's ○ form. *Recommendation:* keep both pinned and use (b) for later phases.
3. **When resource_low is reported.** ref/pimm reports when no resource is left (OURS). TR-556 prints "near the limit". *Recommendation:* change it to VPIM's one supply unit below the bound, since that matches both texts. It would be a ref/pimm change, with re-pins of any resource_low timing.
