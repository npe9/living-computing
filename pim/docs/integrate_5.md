# Integration round 5: `cloud/trtm-read` on master (2026-12-29)

Base: master `11cbf1abc`. That is rounds 1 to 4, the TR and TM sweeps
(`docs/trtm_sweep_T{R,M}_2026-12-28.md`) and putl/2 newline-first
(`docs/simpos/putl_order.md`). `origin/cloud/trtm-read` (tip `4ddf39cc5`) was
merged with `--no-ff` as `be243a101`. Round 4 had already taken its first
three commits. The other 17 land here:

| Commit | What |
|---|---|
| `a3bf36af6` | GRAPE: trees, menus and weights as TR-795, TM-860 and TM-997 print them |
| `432ad0e9b` | GOG: the held searches take the moves TR-720 prints |
| `0aeef72c3` | ICOTEXT: LAX and SAX read against their own reports; two defects fixed |
| `373e23333` | CIL: the LTB manual's 51 printed examples on the held CIL 4.0 (TM-756) |
| `ee2f667d5` | system tracer rebuilt after its own paper (TM-078 pp.46-47) |
| `8810af77e` | kana-kanji: the conversion keys and learning of TM-090 pp.72-73 |
| `fff454da7` | Edips: three corrections from its paper (TM-090 pp.52-53) |
| `ce7c38731` | PIMOS: the multi-level load balancer on its manual's programs (TR-796) |
| `70bf603d4` | docs: TM-078 holds the five 1984 SIMPOS papers; IPL names, CAL 1.4 |
| `eb30caea7` | COGITO: the importance evaluation gives the held values |
| `1033c1f7b` | PAPYRUS: the proof of manual 3.9 against TR-809 fig. 11 |
| `73d70a67f` | EUODHILOS: the top level and sessions of its own manual (TR-886) |
| `277ee50b4` | APRICOT/0: the held system on its manual's examples (TM-676) |
| `b8ae112d1` | docs: `docs/trtm_findings_2026-12-28.md` |
| `3ef270aff` | run_tests.sh: APRICOT/0 and the TR-796 load balancer |
| `c08b16fab` | labels and a step pin after the TR/TM stand-in changes |
| `4ddf39cc5` | ref/psinative: the lexer's `::(` in the native engine too |

After the merge: `e8f71fb5f` (GRAPE re-pin, 6A screens, the TR/TM docs
reconciled), `5a8a9bf0f` (this page), `16ca7ac06` (euod injection table
re-observed, two duplicate mechanisms dropped), `ad35ce4f5` (kl0_count and
psi3 lockstep re-pinned) and the commit that fills in the verification.

## EUODHILOS was done twice

Master's FGCS'88 demonstration 6A (`aea4c51da`, 2026-12-27) and the cloud's
TR-886 commit (`73d70a67f`, 2026-12-28) worked on the same program on the
same days, and they solved several of the same problems in different ways.
Some of those overlaps merged without a conflict marker. Each was settled
as follows:

| Overlap | Master (6A) | Cloud (TR-886) | Settled |
|---|---|---|---|
| top level | LOGIC menu from the 1989 slides (`intu_type`, `** new **`, `** end **`) | the TR-886 menus: `** new **`, `** font_editor **`, `** calculator **`, `** exit **`, the logics; a logic's manipulation menu | the cloud's, because the manual is the stronger source. The 6A routes were re-aimed at it: the theory's row (60, 92), then `activate` (130, 136) |
| layout switches | none | `keep_margins`, `later_menus`, `middle_button`, `line_first` | the cloud's. The 6A routes were re-measured: the sheet's rows are 17 dots higher (its name is at its foot), the rule menu's rewriting column is at +300 (it was +250), and the menus that are kept on the screen did not move. The 6A tree reader's box is 5 dots wider. Hoare's first leaf is at x 32 (it was 30) |
| the calculator | an OURS system-menu item `logic_desk_calculator` | the LOGIC menu's `** calculator **` (TR-886 Fig. 2) | the cloud's way in. The `calculator` route goes through EUODHILOS; `install(calculator=)` and `CALC_ITEM` are left unused (question 2) |
| the calculator's `read/2` | ADDITIONS: a `read/2` in the class | REPAIRS: `as_input` added to its natures | master's. Both together would answer twice |
| codes 0x01xx | `esplex.jis_decode` `PUA_USER` (also 0x02xx; ported to psinative) | a regex in `euod.text()` and `espc.USER_ROW` (0x01xx only) | master's. The cloud's code was removed; `espc.py` is master's |
| `#symbolizer` written | `'#' + cid` | `'#' + name`, package left out | the cloud's (all 47 tests pass with it) |
| superior window | `as_mouse_input` among the natures | `read_click_with_position/5` of its own | master's. The nature supplies both methods |
| putl/2 | owner's rule: a newline, then the string, none on an empty window | `line_first`: always a newline | the owner's. The `line_first` putl/2 clause was dropped; its getl/2 parts stay (no newline after an empty answer; rub-out to the line's start) |
| `F(X)` key | `two_three_tree._one_key` (strings in a structure by their text) | (absent) | master's. With it the `types` route is asked for no place holder or template: the menu TEMPLATE comes at once, as in 6A's `intu_type`. The route was changed so (question 4) |
| middle button | ADDITIONS: the sheet owns `m`/`mm` (`own_middle`); a disable_abort_key/disable_help_key model loop | the switch `middle_button` (TR-886 folios 18, 47); the keys in basic_window.esp | the cloud's. Master's two were duplicates, shown by their injections going uncaught, and were dropped with those injections (question 3) |

`test_euod.py` now runs 47 tests over 15 routes, four at a time
(`GROUPS`). Starting all 15 at once would not finish inside `LIMIT` on a
busy machine.

## Other conflicts

| File | Settled |
|---|---|
| `psi/test_grape.py` DOTS | the cloud's counts, except `same_yes`: 148355 → 149666 (+1311), the same move master's putl re-pin made (148299 → 149610) |
| `psi/test_euod.py` `test_figure_45_test_window` | under the owner's putl rule the first prompt is on the window's first line, with no blank above it. The region starts a line higher and `>?` (the prompt and the cursor) is its last line (question 1) |
| `tools/injections/icotext_lax.json` | master's observed set. It was not re-run here, because another agent owns ICOTEXT (question 5) |
| `tools/injections/euod.json` | the union by name, 76 entries, then 74 (two duplicates dropped, question 3). Where only the cloud's patch still applied it was taken (6). The cloud's `user_font_row_refused` and `calculator_clicks_not_read` were dropped, because their code was dropped. Re-observed, below |
| `ref/psinative/loading.py` | `esplex.py` pin recomputed after rebuilding with both ports (`compile.rs` `PUA_USER`, `esp.rs` `::(`); `espc.py` unchanged |
| `docs/run_everything_plan.md` E:euod | the cloud's text plus master's 6A clause |
| `docs/gaps.md`, `docs/simpos/standin_audit.tsv` | regenerated (`gaps.py --write`, 759 rows) |
| `psi/readme/euod.md` | both verdicts in one table, both screen lists |

## The two TR/TM write-ups

`docs/trtm_findings_2026-12-28.md` (cloud) and the two sweeps (master) both
read 16 reports. They were compared claim by claim: none contradicts the
other. The new section "Against the TR and TM sweeps" in the findings page
gives the comparison for each report, citing both pages. Two stale-line
items of the TM sweep were acted on. 4E-6 is now marked held in
`simpos/subsystems/gaps.md` and `recreation_plan.md`. The sweep's list now
says which of its lines were fixed (three by the cloud's `70bf603d4`). The
findings' owner question 5 (putl/2 for everyone) is marked settled by the
putl rule.

## Verification

Every check below ran in this worktree. Logs are in `~/pim-suites/round5/`,
outside the repository.

- **Full suite: PASS (21 expected FAIL lines)**, `tools/suite_verdict.py`
  on `combined.log`. The suite ran in two parts. Part 1 (`suite.log`, on
  `16ca7ac06`) stopped (`set -eu`) at `FAIL kl0_count`: our recreated SIMPOS
  went from 75815 to 75858 instructions. A bisect over the merge's stand-in
  changes puts the whole move in one file, `standard_input_file.esp`: the
  cloud's `parsing_op_pool` slot for APRICOT/0 (TM-676). So it is expected,
  and the pin was moved (below). Part 2 (`suite_part2.log`, on `ad35ce4f5`)
  is `run_tests.sh` from line 82, kl0_count onward, and ends
  `=== pim suite: PASS ===`. `combined.log` is part 1's first 4533 lines
  (up to the F6 checks before kl0_count) followed by part 2. Nothing in
  the suite's code changed between the two parts except the two pins.
- `tools/quick_checks.sh`: PASS (144 checks). `tools/state.py --check`,
  `tools/run_everything.py --check` (411 rows) and `tools/gaps.py --check`:
  PASS.
- `psi/test_euod.py`: 47 tests OK. The 23 test files the merge touched
  (APRICOT, CIL, Edips, fuzclust, GOG, GRAPE, ICOTEXT LAX, PAPYRUS, PMACS,
  the system tracer, CSP, espc, CAL, `ref/pdss/test_mllb`,
  `ref/psinative/test_psinative` among them) exit 0.
- euod injections: 74, all caught, and every `expect` equals the observed
  set (`psi/readme/euod.md` "Injections").

Re-pins, each with its cause:

| Pin | Was | Now | Why |
|---|---|---|---|
| `ref/psi3/kl0_count.py` simpos | 75815 instructions, 360764 held words, 1274 steps, new 88 | 75858, 359672, 1279, new 89 | APRICOT/0's `parsing_op_pool` slot (bisected to `standard_input_file.esp`) |
| `ref/psi3/kl0_bsv.py` simpos lockstep | 77161 | 77210 | the same slot, on the Bluespec PSI-III |
| `psi/test_grape.py` `same_yes` | 148355 | 149666 | putl newline-first (as master's own re-pin) |
| `psi/test_euod.py` figure 45, `test_one`, hoare layout | the cloud's | re-measured on the merged tree | putl newline-first (figure 45, question 1) and the TR-886 layout with the 6A keep_margins origin (`test_one`, hoare) |
| `ref/psinative/loading.py` `esplex.py` | the cloud's | rebuilt with both ports | the lexer's `::(` |

## Owner questions

Decided 2026-12-29 under "do recommended" (relayed by the coordinator):
question 1 keep the putl rule, question 2 delete the calculator item (done
after the master merge, below), question 4 keep `_one_key`. Question 3 was
settled in the merge. Question 5 is done in the master merge below.

1. **TR-886 Figure 45's first line (DECIDED: keep the rule).** The cloud pinned a blank line above
   the first prompt, which its `line_first` putl/2 always wrote. The owner's
   rule writes none on an empty window, and the pin now follows the rule.
   RECOMMENDED: keep the rule. If the figure's page image shows a blank first
   line, record it as an exception for that window, not a change to the rule.
2. **The OURS calculator item (DECIDED: deleted).** `login_com_text(calculator=)` and
   `CALC_ITEM` are no longer used, since TR-886 gives the real way in.
   RECOMMENDED: delete them in the next EUODHILOS step.
3. **Two ways to the middle button (settled here).** Master's `own_middle`
   ADDITION and its abort/help-key model loop duplicated the cloud's
   `middle_button` switch and basic_window.esp's keys: their injections
   (`middle_button_not_owned`, `abort_key_model_missing`) went uncaught on
   the merged tree. Both were dropped, together with their injections.
   RECOMMENDED: nothing more to do. If the owner prefers master's
   mechanism, reverting `16ca7ac06`'s euod.py hunk restores it.
4. **The place-holder dialogue (DECIDED: keep `_one_key`).** With master's `_one_key` (an INFERENCE from
   the held `add_sub/5` / `get_substed/3`), applying `^-I` asks nothing
   before the menu TEMPLATE. The cloud's route had typed a place holder and
   a template, but its source gives no figure for that dialogue.
   RECOMMENDED: keep `_one_key`, and check TR-748 section 4's figures for a
   printed dialogue when it is next read.
5. **ICOTEXT's injection table (DONE in the master merge).** The cloud's ICOTEXT commit (LAX/SAX, two
   defects fixed) lands here, but `icotext_lax.json` keeps master's observed
   sets, since another agent is reading TM-756 for LAX/SAX.
   RECOMMENDED: that agent re-observes `icotext_lax.json` when it merges.
   `test_icotext_lax.py` itself passes on this tree.
6. **The cloud's own questions** (`trtm_findings_2026-12-28.md`, "Owner
   questions"; its question 5 is settled). Each is carried over with its
   recommendation:
   1. rebuild SAX's parser from TR-200 / TR-367: no, not now;
   2. lift the "no new LAX/SAX OURS work" rule: yes, citing the pages read;
   3. GOG's candidate scores (TR-837 p.113) as the next oracle: yes;
   4. window titles white on black (GRAPE, TM-1086, TM-644): yes, in a window
      round of its own;
   6. the blank before a bracketed operand: change the shared term writer,
      in a step of its own;
   7. Edips's macro and grammar forms: replace ours with TM-090's;
   8. EUODHILOS's switches (centred menus, middle button, margins kept): keep
      them per session;
   9. delete the old tracer screens `system_tracer_6_instructions`, `_7_redo`
      and `_10_fail`: yes.

## Merging master `3c0b56507` (2026-12-29)

Master moved while the round was verified. It brought the paper, the deep
sweep doc, ICOTEXT LAX/SAX against TM-756 (`7988b9b98`) and the microcode
findings (`f748bf502`, trail entries address-only in `kl0_count` and
Psi3MBox, the psi3 sweep re-pinned). Master was merged into this branch.

| File | Settled |
|---|---|
| `psi/standin/icotext/sax_starter.esp` | master's result vector `{[sentence, [Root]], [P, Relations], [], [0]}`. Both sides read TM-756 p.341. The cloud (`0aeef72c3`) took slot 1 as a list of trees `[[sentence]]`. Master took it as one tree `[node, Subtrees]`, as the execution window prints it (`docs/simpos/ltb_lax_sax.md`), and builds it with `tree/3`. Both header readings are kept |
| `psi/test_icotext_lax.py` | both oracle lists in the docstring. The cloud's `test_printed_result_vector` now checks master's shape (`trees[0] == 'sentence'`, a subtree list), and `test_parse_out_vector` pins it |
| `psi/icotext_lax.py` | one docstring with both readings of `same` (p.255) and the omitted token (p.256) |
| `psi/readme/icotext.md` | master's "The LTB 1.1 manual" section, with the cloud's count line kept |
| `tools/injections/icotext_lax.json` | the union: master's 28 and the cloud's 7. The cloud's `result_vector_unprinted` now plants against master's vector. Re-observed on the merged tree, below |
| `docs/gaps.md`, `docs/simpos/standin_audit.tsv` | regenerated with `tools/gaps.py --write` |
| `ref/psi3/kl0_count.py`, `kl0_bsv.py` | auto-merged: master's trail-word change beside this branch's simpos pins |

Also done on the merged tree: the OURS calculator item (`CALC_ITEM`,
`login_com_text(calculator=)`, `install(calculator=)`) was deleted from
`psi/euod.py` (question 2).

Verification on the merged head (`315265e27`), in one run:
- **Full suite: PASS (21 expected FAIL lines)**, `tools/suite_verdict.py
  ~/pim-suites/round5/suite_merged.log` (8908 lines, ends `=== pim suite:
  PASS ===`). The 2026-12-29 two-part run above is superseded by this one.
- `tools/quick_checks.sh`: PASS, 144 checks (`~/pim-suites/round5/qc3.log`; an earlier run under load 188 hit its own 3000 s timeout).
  `tools/gaps.py`, `tools/state.py` and `tools/run_everything.py --check`:
  PASS.
- `psi/test_icotext_lax.py` 28 OK, `psi/test_euod.py` 47 OK,
  `ref/psi3/kl0_count.py --check` PASS.
- `tools/inject_run.py tools/injections/icotext_lax.json`: 35 injections,
  all caught (`~/pim-suites/round5/icotext_inject.log`). Each `expect` is
  the observed set.
- No pin moved in the master merge: kl0_count simpos stays 75858 and the
  psi3 lockstep simpos stays 77210. Master's trail-word change leaves both
  unchanged, and master's own sweep re-pin came in unchanged.
