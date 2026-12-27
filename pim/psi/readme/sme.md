# `psi/`: SME (IFS No.32) on PIMOS and SIMPOS together (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). SME is the
Structure-Mapping Engine, an analogy finder: the matcher in KL1, a tree
editor for the two descriptions and a browser of the results in ESP. The
run: `../sme.py` on `../app_link.py`; the tape `../app_tapes/sme.json`; the
test `../test_sme.py`.

**State: done, RUNS-NO-ORACLE.** `sme.doc`'s session runs to its end: both
trees entered with the mouse, saved, SME on PIMOS, the browser's trees
scrolled, its menus closed, EXIT, the Listener's prompt. `sme.doc` prints no
result.

The example entered is OURS: the water flow and heat flow of the paper SME
comes from (Falkenhainer, Forbus and Gentner, AIJ 41, 1989). The answer is
the published one:

| | here |
|---|---|
| Gmaps | 1, score 5.6664 |
| pairs | beaker-coffee, vial-ice, water-heat, pipe-bar |
| inference | `cause(greater(temperature2,temperature1), flow(coffee,ice,heat,bar))` |
| PIMOS instructions | 224,675,516 on 1 PE |

![the two trees](../../docs/simpos/screens/sme_3_gmaps.png)

## Found

- The hatched frame round the target tree's window (`sme_1_target.png`; the
  held `util_scroll.esp` `gakubuchi/3`, "picture frame") is drawn since
  cbcdss's `copy/9` clears only the block it copies (2026-12-27); before,
  the copy of the tree took the frame away.

- With one Gmap the KL1 half writes the inference as `{1,[..]}`; the held
  `put_inference_data/2` takes only a list, so the menu item GMAPS1 fails in
  held code and shows nothing.
- `b_tree.esp` calls its font's name `font`, the slot in which our windows
  keep the font object. SIMPOS's own slot name is not known, so the runner
  renames the program's (`../sme.py` `mends`).
- A string begun left of a window's edge is not drawn (a stand-in's limit;
  seen when the tree is scrolled right).
- Not driven: the Edit menu's load and image, Sample.
