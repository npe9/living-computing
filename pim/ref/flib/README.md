# FLIB, a KL1 utility library (RCN-flib), rebuilt from TR-529

Built 2026-12-27. FLIB v1.0 (November 1989) is Bernard Burg's library for
KL1 programs, on PDSS and on the Multi-PSI. No source is held. Every body
is OURS, written to **TR-529**, the *FLIB User Manual*
(`docs/nonlocal/lit/trtm/tr0529.pdf`, 41 pages, in git, read on the page
images). Page numbers here are the printed ones.

- Library: `src/*.kl1`, seven modules (`fel`, `list`, `vect`, `matrix`,
  `par`, `string`, `util`); `fel` has one file for each host
- Printed programs: `tests/ex1.kl1`, `ex2.kl1`, `ex3.kl1` (section 9)
- Driver: `flib.py`; test: `test_flib.py` (10 tests on each host)
- Injections: `tools/injections/flib.json` (16 of 16 caught, on PDSS),
  `tools/injections/flib_pimos.json` (6 of 6 caught, on PIMOS)

## Verdict

**RUNS on both of its documented hosts. The manual's own two example
programs run on it and give the right answers.** The manual prints no
output, only timings, so the answers are checked against Python (DERIVED).

| Host | How | Result |
|---|---|---|
| PDSS V2.52.20, ICOT's own | `ref/pdss/modern.sh native`, then `flib.py build` | all 10 tests, about 1.5 s |
| PIMOS 3.6, ICOT's own, on `ref/native` | compiled by ICOT's compiler into package `work` | all 10 tests, about 45 s |

The tests cover every predicate of the manual's index (pp. iii-iv), on
random data; the difference between a plain predicate and its `sync_` twin
(p. 4); and section 9's searches and sorts on 1 to 15 processors.

## How to run it

```
sh ref/pdss/modern.sh native                      # once: PDSS
python3 -I ref/flib/flib.py goal 'list:reverse([1,2,3],R)' R
python3 -I ref/flib/test_flib.py

python3 ref/native/export_image.py PROMPT.pkl SNAP    # once: PIMOS (held)
python3 -I ref/flib/flib.py pimos SNAP 'list:reverse([1,2,3],R)' R
FLIB_SNAP=SNAP python3 -I ref/flib/test_flib.py Pimos
```

PDSS has one processor here, whatever number a goal is sent to. The
PIMOS runs use one PE too, so FLIB's measured speed-ups (pp. 32-41) are
**not** reproduced.

## What is reconstructed, by label

RECONSTRUCTED-FROM-MANUAL: every name, argument list and meaning of
sections 2-7; the distributed list (Fig. 3, p. 14) and tree (Fig. 4,
p. 16); the ten special atoms of `apply_list_of_p` and
`apply_2_tree_of_p` (pp. 15-17); the four requests of `start_stats`
(p. 23). The program text of section 9 (pp. 26-39) is PRINTED.

INFERENCE:

- `string:split/4` cuts after Pos characters. `list` and `vect` cut after
  the element at Pos, as their text says; p. 34 needs the other meaning.
- `string_to_object` gives an atom back as its number (p. 22), but keeps
  the `[]` that ends a list, or no list would come back.

OURS: the form of a tree node, `{P, Data, Left, Right}`; the format of
`object_to_string`; the random generator (Marsaglia's xorshift, the manual
names no method); the order of atoms and of unlike objects in the sorts;
what `start_stats` does with an exception (it reports it, and the rest of
the program goes on); `merge_result/4` in `ex2.kl1`, which p. 33 calls and
does not print; the predicates marked OURS at the end of `fel`.

## Findings

- **The printed second sort (p. 38) does not run as printed.** It hands a
  string to `list:split`. One added line, marked `% REPAIR` in
  `ex3.kl1`, makes it run, and a test shows that it fails without it.
- The same program can hand back an unsorted half when a node has no right
  child, so our `merge_result` sorts what it is given.
- `rec_remove/4`'s text repeats `remove/4`'s, and `bas_name_to_int`'s first
  argument is misprinted as `Int` (p. 21).
- `sync_reverse/2` is in the text but not in the index.

## Limits

- `get_code` looks in package `work` on PIMOS, where FLIB is compiled
  here. The manual names no package.
- PIMOS finds a deadlock only when it collects garbage, so a goal that
  waits for ever inside `start_stats` is reported on PDSS but not in a
  short PIMOS run.
