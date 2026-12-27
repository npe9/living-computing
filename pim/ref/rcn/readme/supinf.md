# The parallel SUP-INF solver (RCN-supinf), rebuilt from TM-882

Written 2026-12-27. The solver takes linear equations and inequalities over
real variables and gives each variable's upper and lower bound. It was
written in KL1 for the Multi-PSI (TM-882 p. 1).

- Sources: TM-882, *並列SUP-INF法による線形不等式制約ソルバー・ユーザーズ
  マニュアル* (`docs/nonlocal/lit/trtm/tm0882.pdf`), and TM-825
  (`tm0825.pdf`), the method's paper. All pages of TM-882 and pp. 2-7 of
  TM-825 were read on the image. Page numbers are printed ones (PDF page =
  printed + 1).
- Host: KL1, as documented. It runs on **PIMOS** (the held 3.6 objects on
  `ref/native`, compiled there by the held compiler) and on **PDSS**, from
  the same files.

## What is printed and what is rebuilt

| Module (`supinf/`) | Label |
|---|---|
| `supgo` | **PRINTED**: `supgo/4`, example 21 (pp. 1-2). Examples 1-5 OURS |
| `supinf` | **PRINTED**: `supinf/7`, `supinf/8`, `supinf1`, `sup_inf`, `sup_inf2`, `sup_inf3` (pp. 2-3). `sup`, `inf` and below: **RM** (RECONSTRUCTED-FROM-MANUAL) from rules s1-s6, i1-i6 (p. 6). The manual omits their code (p. 3) |
| `formula_proc` | **RM**: `supp`, `inff` (p. 5) and the operations on forms |
| `put_in_dic` | names, arguments and the dictionary's layout **PRINTED** (p. 2); bodies **RM** |
| `assign_value`, `s_util` | purpose (p. 1) and `sync_copy/3`'s call **PRINTED**; bodies **RM** |
| `host_pdss`, `host_pimos` | **OURS**: the one FLIB call used, `fel:open_file/4` (p. 2 says FLIB is not strictly needed), and an atom's name |

Choices where the manual is silent:

- **DataStream.** The print passes one variable to all the processes under
  the comment "get a stream for DataStream". Here it is a list with one
  stream for each `sup(X)` and `inf(X)` process, written by that process and
  read by the others. **OURS**; the printed argument lists are unchanged.
- **Working memory** (`RegSw` = `on`): keyed by ([X], Vs) as p. 7 says. A
  miss asks the `comm_manager`, which looks at what the others have sent. A
  result is sent only if it cost more than a limit (p. 8 **RM**; the limit,
  2 subgoals, **OURS**).
- `<` and `>` are read as `=<` and `>=`: the bounds are the same
  **INFERENCE**. `=` is two inequalities **RM** p. 4.
- `unknown` for a value not determined, and `N` in `Tree/N` as the number of
  nodes **INFERENCE** (p. 2 gives `nil/0`).
- Two coefficients nearer than 0.00001 are equal (32-bit floats) **OURS**.
- A false inequality between numbers gives `fail` **OURS**.

## Results

TM-882 prints example 21 and its call but not its answer, so the oracle is
**DERIVED**: `supinf.py` eliminates variables exactly over fractions
(Fourier-Motzkin), sharing nothing with the KL1 program.

`supgo:supgo(21,8,result_file,off)`: `success`, x in [-5, 6], y in [-8, 5],
z unbounded. PIMOS and PDSS agree with each other and with the oracle:

- examples 21 and 1-5, switch `off` and `on`, on both hosts;
- 80 random systems of 2 to 4 variables, `off` and `on`, on PDSS, with and
  without a solution.

With the switch on, example 1 takes at least 10% fewer reductions on PDSS
for the same answer (the test asserts it): the sharing p. 7 describes.

Not done: a run on several PEs. The `@processor` placement compiles and is
accepted, but both hosts ran as one PE, so no speed-up is claimed.

## Tests

`python3 ref/rcn/test_supinf.py`: 7 tests, under a second.
`--pin SNAP` runs PIMOS and rewrites `pins/supinf.json` (3 s).
`python3 tools/inject_run.py tools/injections/supinf.json`: 12 of 12 caught,
OBSERVED 2026-12-27. The source-digest test is left out of the injection
run, since it fails on any edit.
