# pim handoff, 2026-11-26 (late)

## Goal
The whole ICOT environment. Owner's priorities (2026-11-26): **PIM/m and SIMPOS first**; Multi-PSI and the other PIMs
are deferred. The PIM/m core must run ICOT's held microcode, not a hand-written interpreter (memory
`pimm-real-microcode.md`). Rules: `AGENTS.md`, `pim/tools/agent_rules.md`, memory index `MEMORY.md`.

## Done today (merged and pushed; master f156a51b; full suite PASS at ca8e15c0, 44 min)
- e9960148 other_pims; 7e0da0e4 M4/M5; 9214abd5 espc `->`; a9d1ffee SIMPOS 3o; ba41e458 m8_stops; ffcf7e45 MP1(a)
- c3b72719 window H5/H6/H7s + `tools/winview` (OPEN: the board top with the input box does not route)
- 297de08f PSI line geometry (0 differing dots on 6 held images); KL1 floating point (docs/float.md, Flute FPU)
- PU microcode: inference (docs/pu_microcode_inference.md), 465473dc U1, then U2 progress
  (`ref/pu/u2_append.py`: 2 of append's 16 instructions; first stop read_variable `34a0`, TGT column for EM1 28)
- multi-PE M6 (MGTP/N `unsat` on 1/2/5/6 PEs, `m6_mgtpn.py`); ca8e15c0 Bluesim live-view fix
- f156a51b IFS sweep (`docs/ifs_apps.md`): 0 of 46 match; stops set_constant 14, float 8. **The sweep ran before the
  float merge, which added set_constant (23:10) and the float built-ins.**

## Running agents (started 2026-11-27 by session 01b03f2f; they report there)
| branch `worktree-agent-…` | task (= Next items 1-3) |
|---|---|
| ab3f618aab47ba7cd | IFS sweep rerun on master; build the top new stops (wait_value on a structure, float suspend) |
| a2088cb2b1d34a4a8 | microcode U2 past read_variable 34a0 (TGT column EM1 28, JMPF 8, DFF 2, R05/W0d, cjump timing) |
| aea2126332ba34c67 | mendels SIMPOS demo: answer package>>, link its ESP half; then aligndp/logisim |
Merge each with merge_agent.sh in the background, one at a time.

## Next, in order
1. Rerun the IFS sweep on master (`python3 -I ref/pimm/ifs_sweep.py --help`; about 42 min, ten rows at a time), then
   build the new top stops (`wait_value` on a structure; body float on an unbound input should suspend).
2. Microcode U2, continued from `docs/pu_microcode_plan.md` and `ref/pu/README.md`: the TGT column EM1 28 names, JMPF 8,
   and nano-code DFF 2 (where MAR1 comes from); then R05/W0d init and cjump timing. Use `asm/pu_smt.py`.
3. SIMPOS demo: mendels (IFS No.61) answers its `package>>` prompt; then aligndp/logisim; the missing system-menu classes.
4. Owner's live commands: Bluesim `cd pim/bsv && PATH=/opt/homebrew/Cellar/bsc/2026.01/bin:$PATH ./run_win_live.sh live`;
   software `tools/winview/build.sh; python3 -I tools/simpos_live.py live`.

## Decisions for the user
- Budget: more than 75% of the weekly quota used (resets Mon 08:00 UTC). Run 2-3 agents at a time.

## Watch out
- Merges in the master tree go one at a time, and never during a suite there. A conflicted merge leaves the tree
  mid-merge: resolve it, or run `git merge --abort`.
- Two stray winviews from a stopped agent (PIDs 8313, 9846): the auto-mode classifier blocked killing them; the owner may close them.
