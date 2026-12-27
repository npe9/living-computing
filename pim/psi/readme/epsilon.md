# EPSILON/One (RCN-epsilon), rebuilt from TM-746

Written 2026-12-27. EPSILON/One (ICOT) asks an expert for a model of a
task: the operations, their order, their inputs, the formulas that decide
them, and the elements they work on. It then runs the model and compares it
with a part-of structure to find what was forgotten. The program is lost.
TM-746 is its operation manual.

- Source: TM-746 *知識獲得支援システム EPSILON/One 操作マニュアル*
  (`docs/nonlocal/lit/trtm/tm0746.pdf`, 52 pp.), all pages read on the
  image. Page numbers here are its PRINTED pages (PDF page = printed + 3).
  Not reached: TM-688 (EPSILON/EM) is not in ICOT's archive. TR-253
  (EPSILON's expert model, held) was not used.
- Host: a PSI-II under SIMPOS (RM p. 3). Here: ESP compiled by
  `psi/espc.py`, run by `psi/kl0.py` with the SIMPOS stand-ins. No shared
  file was changed for it.

| File | What |
|---|---|
| `psi/epsilon/windows.esp` | the windows: the clickable pane, the input/output window, a term as text |
| `psi/epsilon/program.esp` | the program, class `epsilon`, in the manual's order |
| `psi/epsilon/gear.japanese` | the gear reducer's model (name p. 48; operations pp. 44-47; elements p. 46; the teeth, materials and ratios are OURS) |
| `psi/epsilon/conditions.eps` | a model for the sorts and operators, OURS |
| `psi/epsilon.py` | install, a driver that finds things by their text, six drives |
| `psi/test_epsilon.py` | 27 tests, about 35 s (the drives run side by side) |

Run: `python3 -I psi/epsilon.py run DRIVE [--png DIR]`, DRIVE one of
`extraction`, `evaluation`, `structure`, `missing`, `types`, `conditions`.
On the live SIMPOS it is the system menu's `EPSILON` item (p. 3).

## What runs

| TM-746 | Result |
|---|---|
| pp. 4-5 the windows and both command menus | as printed; drawn in the 16-dot kanji font |
| pp. 6-16 names, pre-post tree, types, sources, classification items, input groups | the gear model given step by step, in kanji; questions as printed; `----` is or, a number in the tree is and |
| pp. 17-29 evaluators of all seven types | each made and then run: the formula window, and / or, the three sort orders, new elements, numeric and logical forms |
| pp. 30-31 elements and attributes, 未定 and 無関係 | runs |
| p. 32 修正 | runs; the same second half of each step |
| pp. 34-38 the structure, class and instance | RUNS-MATCHES: the PSI network dialogue, line for line where it is printed (its blank lines left out) |
| pp. 39-41 element comparison | the printed messages, on the gear model (the manual's PSI-88 model is not printed) |
| pp. 41-43 refine, show, save, load | runs; `psinet.ref` |
| pp. 44-45 evaluation, node menus | runs; done operations black |
| pp. 45-46 the simulator | the printed figure, its ovals filled as the model runs |
| pp. 47-49 save, load, reference | runs; a saved model is the loaded one's text |

The model given by hand equals the loaded `gear.japanese`. Its evaluation
gives six pairs, two of them (60 : 20 and 45 : 15 teeth) at the ratio 3;
the test works these out for itself.

Screens: `docs/simpos/screens/epsilon_1_menu.png` to
`epsilon_16_other_types.png`.

## Labels

| Behaviour | Label |
|---|---|
| Menus, questions, messages, windows, the directories and `.ref` | RM, the pages above |
| 昇順 puts the largest first, 降順 the smallest | RM p. 22, as printed; the words usually mean the opposite |
| A name over the width shows a star: 7 letters and a star in rows (p. 10), 9 in the level menu (p. 42) | RM; that a name of exactly 8 is not cut INFERENCE |
| The next operation: the first in the order given whose pre-operations are done | INFERENCE (p. 44 says "the next") |
| Of or-related inputs the first that is not empty is taken | INFERENCE (p. 15 "one of them") |
| The attributes asked are those the formulas use | INFERENCE (p. 31 does not say) |
| 変換's new elements: elements not named are not passed on | INFERENCE (p. 25) |
| What is compared with the elements: instance parts that have no parts | INFERENCE (p. 39) |
| The system's name is left out of a question about its own parts | RM p. 38 |
| A combined element has its parts' attributes, the first part's where both have one; 未定 and 無関係 give way | OURS |
| `*` and `/` before `+` and `-`; whole numbers stay whole; two figures shown | OURS |
| An operation without inputs takes its sources, else its pre-operations' outputs | OURS |
| A link that would close a ring is not made | OURS |
| The files' form (a line an entry); a step that cannot go on says so | OURS |
| The simulator runs `gear.japanese`; its last two ovals are the pairs by the first and the second check | the figure RM p. 46; this reading INFERENCE |

Some words of the small screens cannot be read for certain on the scan: the
line above the evaluator menus, 評価－実行's end, the simulator window's
title (read as `GREEN`). They are INFERENCE.

## Not done

- 参照 is answered only while the command menu is up, not in the middle of
  a step (p. 49 does not say which).
- The manual's file list names four models (p. 48). Their contents are not
  printed; only `gear.japanese` is made.
- The part tree's boxes are as wide as their names; the manual's are equal.

## Injections, OBSERVED 2026-12-27

`python3 tools/inject_run.py tools/injections/epsilon.json --timeout 150`:
16 of 16 caught (about 9 min; two only after the test was made sharper, and
those two were run again alone). The failed sets are the `expect` lists in
the file.
