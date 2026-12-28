# `cloud/integrate-4`: three cloud branches on integrate-3 (2026-12-28)

Base: master `ea5ddf5d8` (rounds 1 to 3). Each branch merged with `--no-ff`.

| Branch | Tip | Merge | What |
|---|---|---|---|
| held-oracles | `b0e93062` | `8dc5d6b3` | FGCS'88's demonstrations as oracles: EUODHILOS 6A, GOG 18, CAL 5B; 9B, 3 and 1 compared |
| net-n1-n3 | `2f30445a` | `34ecfb19` | PIMOS on 127.0.0.1: sockets, TELNET, the tcpip login, SIMPOS's login over it (`network.md`) |
| f5-rs-split | `d116dc84` | `47329121` | its two commits past `ef19efbf`: the split's injection table, 107 rows |

After the merges: `a9f69cc5` (a fault of the merged tree, below), `ed41239a`
(ref/psinative's pin), `9a092102` and the commit after it (injection tables).

## Conflicts, and how each was settled

| Merge | Where | Settled |
|---|---|---|
| held-oracles | 31 files. The branch had merged apps-leftovers and lit-review on its own, as integrate-3 did | integrate-3's settlement kept, and the branch's work since its own merge (`cfc78683`) laid on it. That merge also held one change of its own, kept: putf's `\d` writes a floating-point number |
| | `test_euod.py` | the branch's: every route started at once, one time limit for all |
| | `tools/injections/euod.json` | the union, 61. Where both sides had changed an expected set, the two sets together (13), run again: all match |
| net-n1-n3 | `ref/native/demo.py` | both: `--fep`/`--node` choose the FEP's class, `--net` puts `NetFep` before it |
| | `ref/native/shell_check.py` | both: `CASE_SETUP`, and script lines that are not strings |
| f5-rs-split | none | |

`apps_plan.md`, `esp_census.md`, `gaps.md`, `run_everything_plan.md`,
`standin_audit.tsv` and the STATE files were written again by their tools.

## What broke only once merged, and was mended here

- **`--net` with `--node`.** The tcpip login service takes any node name it
  does not know for a user's node, so a FEP given by `--node` was refused.
  `fep_remote.py` now asks the FEP first. New test `test_fep_net.py`
  `test_other_feps`, which fails without the change.
- **`ref/psinative`'s pin of `espc.py`**: the merged text is new, `src/` had
  both sides' changes already. Renewed after `espc_check.py` and
  `lockstep_all.py`.
- **Two planted texts moved** (cal_esp `catalogue_missing`, quixote
  `accept_not_claimed`): renewed and run, both caught. The 30 stale ones from
  before this round are still stale; none are new.
- **`fep_net.json`**: three expected sets renewed: two gained
  `test_other_feps`, `net_odd_not_padded` gained `test_quiet`.
- **`gog_esp.json`**: 19 sets gained the tests of demonstration 18. Three rows
  (`read_with_click_4_missing`, `multi_column_menu_read_missing`,
  `clock_wait_never_yields`) were seen only as a timeout of `test_gog_esp.py`;
  their sets are as they were.

No other pin moved.

## Checks

On a 4-core cloud machine. `J`: jobs side by side on `47329121`.

| Check | On | Last line / result |
|---|---|---|
| `tools/quick_checks.sh`, the script itself | `ed41239a` | `quick_checks: PASS (141 checks)` |
| its checks and all 113 `psi/test_*.py`, with `run_everything.py --check`, `esp_census.py --check` and `test_fep_net.py`: 141 jobs | J | 140 pass; `test_psinative.py` failed on the pin above, and passes since `ed41239a` |
| `test_euod.py` (6A), `test_gog_esp.py` (18), `test_cal_esp.py` (5B), `test_icotext_lax.py` (9B) | J | OK, each |
| `test_fep_net.py` (23), `test_tcplogin.py` | `a9f69cc5` | OK; OK |
| `shell_check.py --n 4`, all cases | `9a092102` | 39 of 40 in one run; `baduser` lost its server to the machine's memory limit (status -9) and passes alone |
| the same, `mfep` with `--net`, `telnet` and `rlogin` with `--fep --node` | `a9f69cc5`'s code | PASS |
| `cargo test --release`, `ref/native` | `ed41239a`'s code | `test result: ok.`, 33 passed, 0 failed |
| `cargo test --release`, `ref/psinative` | the same | `test result: ok.`, 6 passed, 0 failed |
| `bsv/run_psi3_lockstep.sh check` (bsc 2026.01) | the same | `PASS psi3 lockstep check` (13,984 words equal) |
| `state.py --check` | the same | `state: PASS (ref/pu/STATE.md 40 lines, psi/MENDELS_STATE.md 21 lines)` |
| `gaps.py --check` | the same | `gaps: PASS (758 rows, 2361 methods audited)` |
| `bsv/run_fepemu.sh`, with the new tape `direct_socket` | J | `run_fepemu: PASS` (10 tapes) |
| `ref/rcn/test_pool.py`, `test_supinf.py` | J | OK; OK |
| `espc_check.py`; `lockstep_all.py` | J | all 50 the same; 371,456,321 instructions, no difference |
| injections: `fep_net.json` | `9a092102`'s code | 22, all caught |
| injections: `cal_esp.json`, the three new; `quixote.json` `accept_not_claimed` | `9a092102`'s code | 4, all caught |
| injections: `euod.json` | `ed41239a` | `inject_run: 61 injections, all caught, as documented` |
| injections: `icotext_lax.json` | `ed41239a` | `inject_run: 24 injections, all caught, as documented` |
| injections: `gog_esp.json` | `ed41239a` | 41, all caught; 19 sets renewed, below |

## For the local full suite

`run_tests.sh` was not run, as asked. Not covered here:

- F4 and F5's counted runs, and the Bluesim benches other than the FEP
  emulator's and psi3's `check` job.
- `split_second_lost`'s path is in no run at all (question 9).
- KWIC's injection table was not run again. Its planted texts are each found
  once.

`lockstep.py` reports DIFFERENT when one engine prints `9s` and the other
`10s`: it takes the number out but not the padding before it. `kappa2` did
so in both runs, `cal_esp` in one of two. Not changed here.

## Questions for the owner

The branches put few of these as questions; most are what they left open.

From held-oracles:

1. **SAX finds no parse of folio 9B-2's sentence.** The branch left it until
   TM-756 and TR-362 are read. Both are held since integrate-3
   (`nonlocal/lit/trtm/`). Recommended: read them next, then do the parse.
2. **GOG's candidate values** are 8.1's, not the page's 3.0; no 3.0 source is
   held. Recommended: accept the difference and keep the finding.
3. **FGCS'88 demonstration 1** shows another performance meter than the held
   `pmeter`. Recommended: rebuild it from the page as a small milestone of its
   own, RECONSTRUCTED, and leave the held one as it is.
4. **The window's own font in `draw_string/4`** is used only under EUODHILOS's
   switch. Recommended: keep it per program until a font sweep covers the rest.
5. **EUODHILOS's decisions 2 and 5** were answered on 2026-12-27 ("do
   recommended") and are not made yet: `dotted_names` into `kl0.py`, and the
   login reading login.com's `package` line. Recommended: one step of its own.

From net-n1-n3:

6. **An address other than 127.0.0.1**, which N4 between two hosts needs. The
   held `pimos.logins` has empty passwords, so whoever reaches the port is in.
   Recommended: keep 127.0.0.1 as the only default; allow another address only
   by an explicit option, and only with passwords set.
7. **N4 or N5 next.** Recommended: N4, on one host first (MENDELS's route over
   TCP, its tape compared); then N5. The board's Ethernet after both.
8. **TELNET's 0.1 s wait** (`fep_net.QUIET`, OURS), without which the held code
   echoes a quick caller's password. Recommended: keep it.

From f5-rs-split:

9. **R's first read for the second operand** is reached by no run, the whole
   boot included. Recommended: a small directed test before F5 goes on.
10. **The next F5 step.** Recommended: D keeping its second cell for the next
    instruction (`f5_pipeline.md` "Open"), as the branch says, after 9.

## Landed locally (2026-12-28, worktree agent-a3f11b0176339475c)

On master `9ca15264c`: `cloud/integrate-4` at `ed41239a` (merge `c71daefd`), then `cloud/trtm-read`'s three commits
(`2e26df1e`, `05b7c687`, `71f0aa95`: TXTSTRCT TR-806 Fig. 8 oracle, DISC
TM-657's worked example, KWIC's shade from TM-644; merge `d7cff50b`). No
conflicts. One regeneration: `standin_audit.tsv` (`337d0954`), since
trtm-read moved `with_cwi.esp`'s methods five lines down and left the tsv
stale (`gaps.py --check` and `test_gaps.py` failed on the merge alone).
Then integrate-4's later commits (`9a092102` .. `b844f35f`: this document
and four injection tables, no code; merge `794a933f`). No pin moved.

`standard_superior_window` losing its one method (gaps 759 -> 758) is
intended (`aea4c51d`): `read_with_click/4` now comes from `as_mouse_input`.

| Check | On | Result |
|---|---|---|
| `run_tests.sh`, detached (410 min under load ~45-60) | `337d0954` | `suite_verdict.py`: `PASS (21 expected FAIL lines)`; log `~/pim-suites/integrate4/suite.log` (stripped: `suite_stripped.log`) |
| `ref/pimm/record_fep.py --check` | `337d0954` | `record_fep: PASS` (six parts) |
| `record_fep.py --kernel ~/pim-checkpoints/LINK.pkl --type shutdown --type yes --check` | `337d0954` | `record_fep: PASS`, 217 calls (154 answered), to PIMOS END |
| `f5_inject.py split_r_any_answer split_s_takes_late none`, `F5_INJECT_LIFE=1200`, on the suite's checkpoint set | `337d0954` | `3 of 3 as expected`: `split_s_takes_late` caught by the pins, stretch 0 (Bluesim 419,420 -> 419,787); `split_r_any_answer` caught, stretch 200,100,000; `none` 52 equal. As `f5_pipeline.md`'s table |
| `quick_checks.sh`; `state.py --check` | the final commit | below the commit message |

Not merged: `cloud/trtm-read` moved on during the suite (`c08b16fa`..
`4ddf39cc`, about ten commits: APRICOT/0 on TM-676, the TR-796 load
balancer in `run_tests.sh`, EUODHILOS TR-886, PAPYRUS TR-809, COGITO,
TM-078, a ref/psinative lexer change, labels and a step pin). It holds
code and suite changes, so it goes in the next round with its own suite.
`docs/trtm_findings_2026-12-28.md`, which the handoff expected, is not on
either branch as merged here (trtm-read's later `b8ae112d` "what the 73
new TR/TM reports change" may be it).

11. **Delete the merged cloud/* branches** (integrate-4, the three it
    holds, and trtm-read once its rest lands)? Recommended: yes, after the
    lead's merge, with the other 50 (needs the owner's OK: branch deletion).
