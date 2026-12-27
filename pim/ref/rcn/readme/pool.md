# POOL and ESCOPS (RCN-pool), rebuilt from TM-803

Written 2026-12-27. POOL (Parallel Object Oriented Language) is a language
of classes, slots and methods whose method bodies are FGHC. A translator
turns each class into an FGHC module, and a run-time system runs the
objects. ESCOPS, a cooperative portfolio-selection program, was written in
POOL to try it.

- Sources: TM-803, *並列オブジェクト指向言語POOLシステムおよび評価用
  プログラム使用手引き* (`docs/nonlocal/lit/trtm/tm0803.pdf`, 45 pp.), all
  read on the image; page numbers are printed ones (PDF page = printed + 3).
  ESCOPS's class tree is from the FGCS'88 R&D report, §8.8
  (`88eRandD-6.pdf`, printed p. 107).
- Host. TM-803's was the Pseudo Multi-PSI-V1, an FGHC system on SIMPOS,
  altered for POOL (p. 9) and not held. Here the same KL1 runs on **PIMOS**
  (`ref/native`, compiled by the held compiler) and on **PDSS**. KL1
  replaces the V1 FGHC: `Module@Goal` in a POOL program becomes
  `Module:Goal`, and a module is loaded by the host's own compiler.

| File (`pool/`) | What | Label |
|---|---|---|
| `goala.odl` | appendix 2's sample class (p. 36) | **PRINTED** |
| `odl_translator_top.kl1` | the translator, `go(R)` | **RM** |
| `odl_runtime.kl1` | the run-time system | **RM** |
| `escops.odl`, `escops_calc.kl1`, `escops_io.kl1` | ESCOPS | **RM**, with OURS data (below) |
| `goal.odl`, `trials.odl`, `test_out.kl1` | the sample's missing super class, test classes | OURS |
| `pool_util.kl1`, `host_pdss.kl1`, `host_pimos.kl1` | helpers, the two hosts | OURS |

Run (typed goals as TM-803 types them):

    python3 ref/rcn/pool.py translate ref/rcn/pool/goala.odl
    python3 ref/rcn/pool.py run 'try@top_new(t,[do(t)])' ref/rcn/pool/goal.odl ref/rcn/pool/goala.odl

## Against the print

| TM-803 | Result |
|---|---|
| Figs. 5-8 (pp. 14-16): the translator's window, `ODL-FileName:`, `end` | RUNS-MATCHES, but for the number of `o`s |
| Fig. 11 (p. 17): the predicates of a compiled class, `name/1` ... `user_method_32314_58866755/5`, `local/5` | RUNS-MATCHES: PDSS's compiler lists the same, in the same order |
| Appendix 2: the sample class | translates and runs; its answers follow from its clauses |
| Appendix 3: 13 translator messages | 11 produced as printed. 4 and 5 (disk write and close failures) are not made |
| Appendix 4: 20 run-time messages | 12 produced as printed: 1, 6-13, 15-17. See below |
| Fig. 21 (p. 26): nine bonds' money, groups #9-#13 | RUNS-MATCHES, with the figure's pairs given and five fitted correlations. See the finding |
| Figs. 14, 19: the menu's commands, the conditions | the same commands and values, as text |
| Fig. 25 (p. 31): proposals, votes, levels | the same kind of dialogue; its numbers need data the report does not print |

Messages 2-5, 14 and 18-20 report faults inside the original's own stream
and dictionary code. This run-time has no such code, so it cannot raise
them.

**FINDING: the objective of p. 3 explains Fig. 21.** With F = E - S²/k, each
split of money between two partners fixes one correlation. All five printed
splits give correlations within [-1, 1] only for k from 1.19 to 1.25, and
they are then 0.87 to 0.999, plausible for government bonds. So k for the
risk tolerance "medium" was probably about 1.2 (**INFERENCE**; used here).
The five correlations are **DERIVED** from the figure, so the match shows
that the formula can give the figure. It is not independent evidence.

## Labels

| Behaviour | Label |
|---|---|
| Syntax, slots with default 0, depth-first slot inheritance, the built-in goals and methods, `ok`/`fail` flags | RM, pp. 5-8 |
| Methods: the class's own, then the super classes in order | RM p. 5 says the search is parallel from below; the fixed order is OURS |
| A new object with a used name takes the name over | INFERENCE |
| After `kill_all`, `new` too answers `killed_gdic` | INFERENCE |
| `esp_link@...` always answers `fail` | OURS: neither host has a link to SIMPOS |
| The arguments of the generated predicates; `agent_group/1` is `[]` | OURS; the report prints names and arities only |
| ESCOPS: partners are each other's best by gain in F | OURS. The report does not state its rule, and this rule does not give Fig. 21's pairs, so that test names them |
| ESCOPS: a proposal passes with more votes for than against, when no strategy newly falls below its acceptable level | INFERENCE, Fig. 25 |
| ESCOPS: other correlations, interest forecast, yield curve, k for large and small, blocks of 500 | OURS |

**Not done.** ESCOPS's screens (Figs. 14-25) were ESP programs called through
`esp_link`. They are lines of text here. Bonds can not be selected from a
table: the nine of Fig. 20 are always used, since risks are printed for
those only. Entering the working plan's percentages is left out; Fig. 24's
values are the defaults.

## FINDING: the collector on `ref/native`

A PIMOS run sometimes ends in `heap full`, or allocates without end, right
after a collection. It depends only on when the collection happens.
OBSERVED 2026-12-27: with `'top-syntax'(X)` (quoted) in place of
`top-syntax(X)` in `odl_translator_top.kl1`, `goala`, `goal` and `trials`
compile at heap limits of 36, 39 and 41 million cells and fail at 40
million. The cause was not looked for. `kl1host.pimos` tries the next limit
when it meets this.

## Tests

- `python3 ref/rcn/test_pool.py`: 21 tests, about 3 s; the PIMOS half reads
  `pins/pool.json`. `--pin SNAP` makes that file again (2.5 min).
- `python3 tools/inject_run.py tools/injections/pool.json --timeout 60`: 15
  of 15 caught, OBSERVED 2026-12-27 (1.6 min).
