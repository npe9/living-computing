---
name: pim-inject-run
description: Run PSI-side fault injections for the living-computing pim/ project in one command - plant a text patch in a psi/ or tools/ source file, run the named psi/test_*.py files, restore by reversing the exact patch (never git checkout), and print one line per injection (caught / NOT caught, the failed tests, match against the documented set). Use whenever a pim test must be proven discriminating, or a documented "Injections, OBSERVED" table needs re-running.
---

# PSI injections, one command

```sh
cd /Users/npe/src/living-computing/pim     # or the agent's worktree pim/
python3 tools/inject_run.py tools/injections/mendels_top_menu.json
python3 tools/inject_run.py --name NAME --file psi/mendels.py \
    --old 'exact text' --new 'bug' --test psi/test_mendels.py [--expect test_a,test_b]
```

- A spec is JSON (`tools/injections/*.json`): default `tests`, then
  `injections` with `name`, `file`/`old`/`new` (or `patches`), optional
  `tests` and `expect`. `FILE::k1,k2` passes `-k` filters to unittest.
- It runs the tests clean first and stops if anything fails there.
- OLD must occur exactly once. The backup goes to
  `$TMPDIR/pim_inject_run/`. A backup left over from an interrupted run
  blocks the next run until you restore or remove it by hand.
- Restore reverses the patch at its offset, compares the bytes with the
  backup and puts the mtime back, so no stale .pyc survives.
- Exit 0 means every injection was caught and every `expect` matched.
  Write the OBSERVED failed set (the `failed:` column) into the test
  header.
- One injection at a time runs in the tree, so do not run a suite, or
  anything else that reads the patched file, in the same tree meanwhile.
- For ref/pu's in-process `--inject` set, use `tools/inject_rediff.sh`.
