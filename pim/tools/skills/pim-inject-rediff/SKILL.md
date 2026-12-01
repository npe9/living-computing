---
name: pim-inject-rediff
description: Re-run every ref/pu --inject fault injection (check_pu, u2_append, u3_goals, about 200) on the current pim/ tree and on a clean master checkout, and print only the injections whose outcome changed (LOST, GAINED, CHANGED, ADDED, REMOVED) plus one summary line. Use before handing back or merging any ref/pu microcode change, to back the "N injections re-run vs <sha>, none lost" claim.
---

# ref/pu injection re-diff

```sh
/Users/npe/src/living-computing/pim/tools/inject_rediff.sh [REF] [-j N]   # REF default master
```

(or the agent's worktree `pim/tools/inject_rediff.sh`: "this tree" is the
tree the script is in).

- It makes a temporary detached worktree of REF under `$TMPDIR` and runs
  both trees' injections and uninjected baselines as its own child
  processes, `-j` at a time (default 8). Then it removes that worktree,
  on exit or on interrupt. It touches no other worktree.
- The last line is `inject_rediff: N injections re-run vs SHA: none
  changed (caught in both C; uncaught in both U: ...)`. The uncaught
  ones are injections documented as not discriminated, for example
  `u3_goals cndd_exact`.
- A run counts as caught when it exits non-zero or its output leaves the
  baseline's. CHANGED compares the lines not in each tree's own baseline,
  so a pin that moved everywhere (a new stop) cancels out.
- It exits 1 on any LOST or REMOVED, or when a baseline fails in either
  tree. CHANGED and GAINED are for the re-diff paragraph of the step's
  page (ref/pu/readme/*.md).
