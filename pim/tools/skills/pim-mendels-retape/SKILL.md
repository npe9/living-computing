---
name: pim-mendels-retape
description: Re-record the MENDELS tape (psi/mendels_tapes/doc.json, PIMOS's packets for the MENDELS run) live from PROMPT.pkl and diff it against the committed pin in one line. Use after any change to psi/mendels.py, the PSI side, the FEP bridge or PIMOS that could change what MENDELS exchanges, and before claiming "tape re-recorded, N exchanges, the first N-1 identical".
---

# MENDELS re-tape

```sh
cd /Users/npe/src/living-computing/pim     # or the agent's worktree pim/
python3 tools/mendels_retape.py PROMPT.pkl [--keep REC.json]   # about 2 min
python3 tools/mendels_retape.py --rec REC.json                 # compare a kept recording
```

- PROMPT.pkl (about 1.1 GB, the PIMOS shell-prompt checkpoint) is only
  read. Its current path is in the latest `pim/docs/handoff/` file.
- It prints one line: `retape: 105 exchanges, ...: identical to
  psi/mendels_tapes/doc.json (byte for byte)`, or `retape: DIFFERS ...`
  naming the exchange counts, the first differing exchange and the
  differing result fields. It exits 0 only when the two are identical.
- `--write` replaces the pin. Use it only when the change is meant, then
  move `psi/test_mendels.py`'s pins (EXCHANGES, TOP_AT, ...) and run
  `tools/state.py --write`.
