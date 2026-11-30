---
name: pim-state
description: Get the current state of the pim/ microcode work (ref/pu - U3/U3d stop addresses, matched counts, APPEND16, open undecoded fields) or of MENDELS (manual.j step, tape length, stop, screen) from two short generated STATE files instead of re-reading the long READMEs. Use at the start of any pim microcode or MENDELS task, when briefing an agent, or after moving a pin (to regenerate them).
---

# pim STATE files

Read these first. Each is under 40 lines and generated from the pins:

- `pim/ref/pu/STATE.md` - every ref/pu run's pinned matched count and stop,
  APPEND16, the injection counts, the open undecoded fields.
- `pim/psi/MENDELS_STATE.md` - the last manual.j step done, the pick, the
  tape's length, the stop, the screen, what comes next.

```sh
cd /Users/npe/src/living-computing/pim     # or the agent's worktree pim/
python3 tools/state.py --check    # PASS, or STALE / HAND-KEPT / DISAGREE lines
python3 tools/state.py --write    # after moving a pin, regenerate both
```

- `--check` is one of `tools/quick_checks.sh`'s checks, so a pin moved
  without `--write` fails the quick checks (and merge_agent.sh).
- The hand-kept parts are `PU_OPEN` and `MENDELS_NEXT` in
  `tools/state.py`. Each item's key must appear in its README page
  section, `PU_SECTION` / `MENDELS_SECTION`, (page, head) pairs
  (ref/pu/readme/rassy.md "The rassy-decoding step" and
  ref/pu/readme/u3e.md "U3e"; psi/readme/mendels_drives.md "The create
  step's drives" and after). When a new step's section replaces that
  one, update the section names and the lists in the same commit.
- Never edit the STATE files by hand: `--check` flags it.
