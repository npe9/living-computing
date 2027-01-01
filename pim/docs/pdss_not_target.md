# PDSS-only rows: NOT-TARGET (owner decision 2026-12-31)

The owner's decision, relayed by the lead on 2026-12-31: mark the PDSS-only
`D:` rows of `docs/run_everything_plan.md` NOT-TARGET. These programs use
features PIMOS lacks: min/max in `:=`, `intern_atom`, `unbound/4`, and float
in guards. The reason is that the goal is PIMOS on PIM/m. A row that uses no
PDSS-only feature stays as it is. Each row was checked on its own, not by
group.

The brief expected about 50 rows, the number of `D:` rows not DONE on
2026-12-31. **21 of the 50 qualify.** The other 29 use none of the four
features and stay as they are (see the second table).

## How each row was checked

- The source read is the held `pdss.tar.Z` member (`test/X.kl1`,
  `sample/X.kl1`), not B3's `_b3.kl1` port. Line numbers are that member's.
- PIMOS's expressions are those in the table "Arithmetic Operation Macro"
  in the PIMOS manual, `pimosman.tar.Z` `Eman/e-syntax.tex` 676-708:
  `+ - * / mod << >> \/ /\ xor \( ) int( ) float( )`. Any other function in
  `:=` or `$:=` (min, max, abs, floor, sqrt, ln, log, exp, sin, cos, ..., and
  the operator `**`) is PDSS's. The owner named min/max; abs, sin and the
  rest are the same feature, in the same class `PDSS-only` in
  `docs/oracle_suite.md` "PDSS-only and PIMOS causes".
- `intern_atom/2` and `unbound/4` are not PIMOS built-ins. PIMOS has
  `unbound/2`.
- A `float(X)` type test in a guard is refused by the held compiler
  (`invalid guard goal`). `float(I)` as a conversion inside `$:=` is in
  PIMOS's table and does not count.
- The scan was a scratch script: it matched those tokens with comments
  stripped, parsed each right-hand side of `:=`, and read each guard (from
  `:-` to `|`). Every hit was then read by hand. kl1cmp1's hits
  (`[K:=atomic(Y)]` built as data, `&usedtbl(F)` in its own `-->` macros)
  are not uses, so it stays.
- `tools/run_everything.py` `PDSS_NOT_TARGET` holds the table below. On every
  run it re-reads the member and refuses a row whose cited line lacks the
  token.
  - Injections (OBSERVED 2026-12-31, a backup restored with cp and cmp):
    b_type's cite moved from line 53 to 54 is refused
    (`'unbound(X,A,B,C)' not at test/b_type.kl1:54`). is_type dropped from
    the table makes `--check` FAIL (`docs/run_everything_plan.md differs`).

## The 21 NOT-TARGET rows

The first line in the member that uses the feature is given. The B3 outcome
and cause before the change are from `ref/pimm/oracle_suite.py` EXPECTED, and
the row's status text keeps them.

| row | feature PIMOS lacks | first use | B3 before |
|---|---|---|---|
| D:test/b_atom | `intern_atom/2` | `test/b_atom.kl1:25` | STOPS, PDSS-only |
| D:test/b_atom_e | `intern_atom/2` | `test/b_atom_e.kl1:138` | STOPS, PDSS-only |
| D:test/b_atom_s | `intern_atom/2` | `test/b_atom_s.kl1:13` | STOPS, PDSS-only |
| D:test/b_type | `unbound/4` | `test/b_type.kl1:53` | STOPS, PDSS-only |
| D:test/is_type | `float(X)` in a guard | `test/is_type.kl1:173` | STOPS, PDSS-only |
| D:test/b_f_func1 | abs, floor, sqrt, ln, log, exp in `$:=` | `test/b_f_func1.kl1:19` | DIFFERS, PDSS-only |
| D:test/b_f_func1_e | abs, floor, sqrt, ln, log, exp in `$:=` | `test/b_f_func1_e.kl1:368` | STOPS, **model** (see below) |
| D:test/b_f_func1_s | abs, floor, sqrt, ln, log, exp in `$:=` | `test/b_f_func1_s.kl1:18` | DIFFERS, PDSS-only |
| D:test/b_f_func2 | min, max (and `**`) in `$:=` | `test/b_f_func2.kl1:14` | DIFFERS, PDSS-only |
| D:test/b_f_func2_e | min, max in `$:=` | `test/b_f_func2_e.kl1:205` | DIFFERS, PDSS-only |
| D:test/b_f_func2_s | min, max (and `**`) in `$:=` | `test/b_f_func2_s.kl1:13` | DIFFERS, PDSS-only |
| D:test/b_f_tfunc | sin, cos, tan, asin, acos, atan, sinh, cosh, tanh in `$:=` | `test/b_f_tfunc.kl1:21` | DIFFERS, PDSS-only |
| D:test/b_f_tfunc_e | the same | `test/b_f_tfunc_e.kl1:450` | DIFFERS, PDSS-only |
| D:test/b_f_tfunc_s | the same | `test/b_f_tfunc_s.kl1:20` | DIFFERS, PDSS-only |
| D:test/b_func | min, max, abs in `:=` | `test/b_func.kl1:14` | DIFFERS, PDSS-only |
| D:test/b_func_e | min, max, abs in `:=` | `test/b_func_e.kl1:197` | DIFFERS, PDSS-only |
| D:test/b_func_s | min, max, abs in `:=` | `test/b_func_s.kl1:13` | DIFFERS, PDSS-only |
| D:test/g_f_func1 | abs, floor, sqrt, ln, log, exp in `$:=`, in guards | `test/g_f_func1.kl1:19` | STOPS, PDSS-only |
| D:test/g_f_func2 | min, max (and `**`) in `$:=`, in guards | `test/g_f_func2.kl1:14` | STOPS, PDSS-only |
| D:test/g_f_tfunc | sin, cos, ... in `$:=`, in guards | `test/g_f_tfunc.kl1:21` | STOPS, PDSS-only |
| D:test/g_func | min, max, abs in `:=`, in guards | `test/g_func.kl1:14` | STOPS, PDSS-only |

**b_f_func1_e.** B3 records a model stop (`refused: built-in exception: not
an integer: (48, 1120403456)`). Its first case, `abs00`, runs `do_abs`, which
is `Z$:=abs(X)` at line 368, so the program depends on a PDSS feature
throughout. It is marked NOT-TARGET by use. Its model stop is kept in the
row's status text and in `docs/oracle_suite.md`. It leaves `docs/gaps.md`
with the row, so it is named here for the lead.

## The 29 rows that stay (no PDSS-only feature found)

| rows | B3 outcome, cause |
|---|---|
| D:sample/bestpath | STOPS, held (the sample is incomplete as held) |
| D:sample/kl1cmp1 | STOPS, model (scan hits are data and macros, above) |
| D:test/b_arith_e, b_code, b_code_e, b_code_s, b_f_arith_e, b_logic_e, b_pri_e, b_pri_pro, b_pri_s, b_string_e, b_vector_e, check_cnst, g_diff, g_logic, get_cnst_e, get_val_e, jnon_type, jnon_type_s, test_cnst, wait_cnst, wait_cnst_s | STOPS, model |
| D:test/g_arith | DIFFERS, model |
| D:test/b_raise_e, b_raise_s | STOPS, unsettled |
| D:test/b_type_s | DIFFERS, unsettled (PDSS's string hash, or the string-unify gap) |
| D:test/g_f_arith | DIFFERS, PIMOS (float overflow gives infinity, a documented semantic difference, not a missing feature) |
| D:test/g_vec_str | STOPS, PDSS-only in B3 (see below) |

**g_vec_str.** B3 classes it PDSS-only: the held compiler refuses a predicate
with no clause after `otherwise` (`vel03/2`, `_b3.kl1@62`). That is none of
the owner's four features, and the scan finds none, so the row stays as it
is. It is left for the lead or the owner to decide whether it is
NOT-TARGET too.

**b_type_s and g_f_arith** stay, and are open items. One is unsettled and the
other is a semantic difference that PIMOS documents.
