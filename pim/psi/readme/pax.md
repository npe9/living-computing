# `psi/`: PAX (IFS No.39) on PIMOS and SIMPOS together (2026-12-26)

Part of `psi/`; the index is [`../README.md`](../README.md). PAX is ICOT's
parallel left-corner parser: a translator in ESP turns a DCG into KL1, and
PIMOS compiles and runs the KL1. Archive
`docs/nonlocal/ifs/natural-lang/pimos/pax.tar.Z`. The run: `../pax.py` on
`../app_link.py`; the tape `../app_tapes/pax.json`; the test
`../test_pax.py`.

**State: done, RUNS-MATCHES.** The README's four steps run in order. The
oracle is the archive's own paper (doc.tex): the number of parses of each
of its 11 test sentences. All 11 agree:

| sentence | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| words (PRINTED) | 4 | 5 | 7 | 10 | 11 | 18 | 21 | 19 | 20 | 86 | 107 |
| parses, PRINTED and here | 1 | 1 | 2 | 1 | 2 | 1 | 5 | 1 | 6 | 460 | 402 |

The link is the file store, not string I/O: the translator writes ten
files in `me:PAX>SF15` on the PSI, and PIMOS's compiler reads them through
the held `pimfep##pimos_file` (FEP codes 201-205). 295,299,756 PIMOS
instructions; about 40 s replayed.

Not compared: the paper's reductions and times per sentence (its three
versions of the parser, an earlier grammar: its program sizes, 5,933 lines
at the best level, are not the 4,386 made here), and N above 1 PE.

## What it needed

- symbolizer `get_atom_token/3` as the atom's character codes
  (`linked_simpos.LINKED_LABELS`). **FINDING:** the shared model's answer,
  the atom's interning number (decision F6-9), fits cal2.12 alone; pax,
  icotext, kwic, cbcdss, desq and examds all take a list of codes
  (HELD-SOURCE, places cited there). Changed for `app_link` runs only.
  Owner question: make it the shared model? Recommended: yes. cal2.12
  only orders by the token, so its orders, and pinned answers, may move.
  **Owner decision (2026-12-26, "do recommended"):** yes, the list of codes is
  the shared model. Not made yet: CAL's pinned answers are re-read with it,
  a step of its own after the cloud branches land.
- directory `pathname/2` (`standin/directory.esp`): the selector HELD
  (pimfep##pimos_directory pathname/3), asked by the Listener's `cd`.
- `util.kl1`, which exc.kl1 calls and the README's compile list omits;
  `count.kl1` (OURS) counts the parses.
