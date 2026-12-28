# Qute version 1.0 (REC-A4, IFS 26), rebuilt from TR-106

Written 2026-12-27. Qute is a functional language based on unification (M.
Sato and T. Sakurai, University of Tokyo). The 1985 system was written in
DEC-10 Prolog and ran on a DEC-2060 under TOPS-20 (TR-106 p. 18), which is
not one of this project's machines. IFS 26 is a catalogue page with no
archive, and no Qute system code is held.

- Sources: TR-106 *Qute 処理系操作説明書*
  (`docs/nonlocal/lit/trtm/tr0106.pdf`, 50 pp.), all pages read on the
  image. Page numbers here are its PRINTED pages (PDF page = printed + 3).
  TR-016 (`tr0016.pdf`) is the older language paper. TR-106 pp. 8 and 11
  name where it differs, and TR-106 is followed.
- Host: **OURS**, a standalone Python interpreter. It is not a PSI or PIM
  program and nothing in the SIMPOS or PIMOS side uses it.

| File | What |
|---|---|
| `psi/qute.py` | reader (appendix A's grammar, p. 47), evaluator (Part 1), top level, tracer and built-ins (Part 2) |
| `psi/qute/*.q` | the seven example programs of pp. 29-42, **PRINTED**, transcribed from the page images (quick sort has two) |
| `psi/test_qute.py` | 18 tests, under a second; injections in `tools/injections/qute.json` |

Run: `python3 -I psi/qute.py [--log prolog.log] [FILE.q ...]`.

## Against the print

| TR-106 | Result |
|---|---|
| p. 24 debugger session (define, `trace`, a traced `app`) | RUNS-MATCHES, line for line |
| p. 20 `cons(1, 2)`, the syntax error; p. 21 the unknown procedure | RUNS-MATCHES |
| p. 28 `queen(8)` | RUNS-MATCHES `[5, 7, 2, 6, 3, 1, 4, 8]` |
| p. 30 `qsort`, parallel and sequential | RUNS-MATCHES, both |
| p. 32 `primes()` (endless; stopped by the test) | RUNS-MATCHES, the 20 printed |
| p. 34 `m_c()` | RUNS-MATCHES, the 12 states and `succ: ()` |
| p. 37 `magic_series(321)` | matches but for the print's last `1` |
| p. 39 `hamming()` (endless) | matches but for three slips of the print |
| p. 41 expansion of function | RUNS-MATCHES `succ: 6`, `succ: 3` |
| Part 1's examples, pp. 3-17 (41 in the test) | as stated on the page |

Spacing is the report's typesetting and is not compared.

**FINDING: two printed results are not what the printed programs give.**

- p. 37 ends `4 2 1 1`. The program on p. 38 puts `[1]` last, once.
- p. 39's rows start at 2, though p. 40's stream is `[1 . ST]`. They repeat
  `45 48` across a line break, and they go from 81 to 96 without 90. Those
  rows were typeset by hand (the page says the real output is one number
  per line). Our output is the Hamming sequence, checked by arithmetic.

## Labels

| Behaviour | Label |
|---|---|
| Syntax, scopes and `#`, unification, evaluable subexpressions, the five rewriting rules, suspension | RM, pp. 2-17, 47 |
| `-` and `/` group to the right: `7 - 2 - 1` is 6 | RM, appendix A prints them so. p. 24 says the operators' strength is "the usual", which speaks of precedence |
| An if part and a negation are evaluated once; later only their bindings are compared | RM p. 17; the mechanism (a World with a table of outer bindings) OURS |
| Both sides of `,` run in parallel, by one first-in first-out queue | RM p. 1 ("can be evaluated in parallel"); the queue OURS |
| Banner, prompts, `succ:` `fail:` `suspend:`, the messages of pp. 20-24 | RM |
| The call number starts at 0 for each top-level expression | INFERENCE (p. 24) |
| A failing branch reports its open traced calls, the last first | INFERENCE (p. 23 gives the line's form) |
| `read()` reads one expression to its full stop and evaluates it | INFERENCE (p. 25 names it only) |
| `write`, `trace`, `consult` ... return their argument | `trace` RM (p. 24 `succ: app`); the others INFERENCE |
| Words of `notrace`, `timer`, a missing file, an interrupt; `listing`'s layout; division by zero fails | OURS |
| `compile` | takes definitions and ignores statements (RM p. 20). It is not faster here |
| `abort()`, C-Z: Prolog's `?-`, which answers `qute.` only | RM pp. 18, 21; no Prolog behind it, OURS |

The unknown-procedure line reads `Sappend/5` on the page image. A `$` was
possibly meant; the printed letter is kept.

## Injections, OBSERVED 2026-12-27

`python3 tools/inject_run.py tools/injections/qute.json --timeout 20`: 12
of 12 caught (13 s). The failed sets are the `expect` lists in the file.
