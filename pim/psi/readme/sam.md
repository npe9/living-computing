# SAM: the computer algebra system, reconstructed (2026-12-27)

SAM, "A Symbolic and Algebraic Manipulation System on PSI" (IFS No.27;
Fujitsu for ICOT, finished March 1989), was a 600 KB ESP program for
SIMPOS. **It is lost**: no source, no manual (`docs/recreation_plan.md` A3).
This is a reconstruction in ESP, not SAM. Code: `psi/sam_esp/` (16
classes, package `sam`), driver `psi/sam.py`, test `psi/test_sam.py`.

    python3 -I psi/sam.py run [--png DIR]     # the system menu's SAM item, a typed session
    python3 -I psi/sam.py do 'factor(x^4-1).' # commands without the window
    SAM_LONG=1 python3 psi/test_sam.py        # with TM-698's f1 and f4 (about 2 min more)

Labels as in `tools/agent_rules.md`; every file's head says what it takes
from which page.

## The documents

Read on the page images, all in git: the IFS 27 abstract
(`docs/nonlocal/ifs/_catalogue/abst/027.html`), TR-155, TR-181, TR-194,
TR-329, TR-365, TR-463, TM-418, TM-475, TM-698 (`docs/nonlocal/lit/trtm/`).

**Not reached**: the two documents about SAM itself, IPSJ 39th 5L-10
(1989) and Takeshima's thesis (Kobe 2005) §3.3.2 pp. 59-64. They are not
in git, and the session's network policy refused both hosts. What this
page says of them is only what `recreation_plan.md` A3 records: a
Prolog-like user language, up to 80 MB of memory, factorisation over
algebraic extension fields as the distinctive feature. **The command
names and the syntax must be checked against 5L-10** where it can be read.

TM-475 and TM-698 describe the group's C prototype on UNIX, not SAM.

## Source to code

| Documented | Where | Code (`psi/sam_esp/`) | Label |
|---|---|---|---|
| Integers and rationals of any size | abstract | `sam_integer`, `sam_value` | OURS (data documented) |
| GF(p): Frobenius matrix, its characteristic polynomial, degrees, separability, roots, GCD of known degree | TR-181 pp. 2-12, TR-194 pp. 3-18 | `sam_galois` | RECONSTRUCTED-FROM-MANUAL |
| Multivariate GCD by a large integer value | TM-418 p. 2 (4)(4) | `sam_polynomial` `by_value/5` | RECONSTRUCTED-FROM-MANUAL; the growth of the value INFERENCE |
| Univariate factorisation: five primes, rank, lifting, early detection, trial division | TM-698 p. 4, TR-155 p. 8 | `sam_factor` | RECONSTRUCTED-FROM-MANUAL |
| Multivariate factorisation | problem only | `sam_factor` `by_value/4` | INFERENCE (after TM-418) |
| Lattice reduction, factorisation, integer GCD | TR-155 pp. 2-7, TR-365 pp. 7-23 | `sam_lattice` | RECONSTRUCTED-FROM-MANUAL |
| Q(a), norms | TM-475 p. 3, TR-329 pp. 2-5 | `sam_algebraic` | RECONSTRUCTED-FROM-MANUAL |
| Primitive elements (algorithms 1, 2, 3, 5), splitting fields (8) | TR-329 pp. 15-24 | `sam_algebraic`, `sam_field` | RECONSTRUCTED-FROM-MANUAL |
| Factors over the algebraic closure, homogeneous case | TR-463 pp. 4-5 | `sam_algebraic` `over_closure/6` | RECONSTRUCTED-FROM-MANUAL |
| Resultants | named throughout | `sam_polynomial`, `sam_galois` | OURS |
| Derivatives, integrals, exp, log | abstract; TM-475 p. 1 (Risch) | `sam_value`, `sam_integral` | INFERENCE (Hermite, Rothstein-Trager, Risch's polynomial part) |
| Vectors, matrices, lists, arrays | abstract | `sam_value`, `sam_interpreter` | OURS |
| Output form `((2)*y)*x^5+...` | TM-698 Fig. 4, p. 8 | `sam_output` | INFERENCE (the C prototype's form) |
| The language: Prolog-like, expressions and commands | abstract, A3 | `sam_reader`, `sam_interpreter` | INFERENCE; messages, prompt OURS |
| The start from the system menu, the window | CHAL's pattern | `sam`, `sam_window` | INFERENCE / OURS |

## The language

Commands end with a full stop. `V := E.` gives V the value of E; an
expression alone prints its value; `H :- B.` adds a clause; `load("f").`
reads a file; `halt.` ends. Goals: `,` `;` `->` `!` `not`, `=`, `:=`,
`==`, `\==`, `<`, `>`, `=<`, `>=`, `write`, `true`, `fail`. A predicate
with one argument more serves as a function.

Functions: `+ - * / ^ mod`, `sqrt exp log`, `algebraic(w, M)`, `gcd`,
`factor(F)`, `factor(F, [numbers])`, `factor_c`, `square_free`,
`resultant(F, G, x)`, `discriminant`, `degree`, `coefficient`, `quotient`,
`remainder`, `numerator`, `denominator`, `diff`, `integral`, `subst`,
`determinant`, `transpose`, `inverse`, `array`, `put`, `element`, `length`,
`primitive_element`, `splitting_field`, `factor_lattice`, `gcd_lattice`,
`gcd_degree`. Only `resultant/3` is printed (TM-698 p. 6).

## The printed results

| Printed | Result |
|---|---|
| TM-698 p. 6 f1, f2, f3 as products | RUNS-MATCHES: `factor` gives those factors (f3's first has the content 2, taken into the number: 4, not 2) |
| TM-698 p. 6 f4, a resultant; its factors not printed | computed; 8 irreducible factors of degree 8, as its roots require (DERIVED) |
| TM-698 Fig. 4: G and H on the screen | RUNS-MATCHES on every visible run of text |
| TM-698 Fig. 5: the degree n, six rows, two columns | RUNS-MATCHES; the first evaluation at y = u = 1 is INFERENCE, and gives all six first numbers |
| TR-463 p. 5: x^5 - y^5 into five linear factors; x^5 - y^4 irreducible | RUNS-MATCHES |
| TR-329 theorem 2, on two fields | holds |

The other reports print algorithms and proofs, no worked numbers. Not
reproduced: TM-698's times and its counts of failed sub-processes (Figs. 1,
2, 5), which belong to its machines. After `test(G+H)` Fig. 4 shows `1`, `1`
where Fig. 5 has 1 and 0; the report does not explain the screen's two lines.

## Findings in the reports

- **TR-194 p. 11, step 2** prints s(p^j m) = (v_j - v_(j-1) - sum) /
  p^(j-1)(p-1). Its Proposition 3.9 counts with the GCD (p^i m, p^j m) =
  p^min(i,j) m, which gives (v_j - v_(j-1)) / (m p^(j-1)(p-1)) - sum. The
  second is used; the printed one miscounts (injection
  `printed_distinct_degrees`).
- **TR-329 p. 8, Remark**: the exponent of D_a in lc(L) is printed
  N(m-1)/n(n-1); it must be N(N/M-1)/n(n-1). They agree when m = N/M; for
  x^3 - 2 and x^2 + x + 1 only the second holds.
- `LIT_MANIFEST.md` had TR-194 as "primitive elements"; it is the
  English version of TR-181 (corrected).

## Limits

- Extension fields GF(p^n) (TR-194's general q) are not done; p < 32768.
- `factor` over algebraic numbers takes one variable. `factor_c` takes the
  homogeneous case and the case its homogenisation makes linear.
- A number whose minimal polynomial splits into factors of degree above 1
  over the numbers there are is refused (TR-329 §3.7).
- Integrals: `?? cannot compute` does not mean that none exists.
- Speed on kl0 (Python): f1 about 35 s, f4 about 100 s with its resultant.
  A dense GCD in four variables can take minutes, as can `factor_lattice`
  from degree 6 (TR-365's bound).
- The first fault met while building: a predicate called with its result
  already given can pass a clause it should not, so each public method
  unifies its result last.

## Tests

`psi/test_sam.py` (about 100 s) and `tools/injections/sam.json`. No shared
file (`kl0.py`, `espc.py`, `standin/`) was changed for SAM.

## Screens

`docs/simpos/screens/sam_1_menu.png`, `sam_2_session.png` (`psi/sam.py run --png`).
