# PHI (RCN-phi)

**What it was.** A deductive database system of ICOT and Oki (H. Haniuda,
Y. Abiru, N. Miyazaki and others, 1985-91): Datalog queries rewritten, then
computed bottom-up by relational operations. ESP on the PSI. Not held.
`phi.kl1` is a reconstruction in KL1 on PIMOS (OURS code), so the language
and the machine are not the original's.

**Sources, in git, read on the page:** TR-716 (`lit/trtm/tr0716.pdf`; page
numbers are PDF pages), TM-255 (`tm0255.pdf`, p. 8 as printed: PHI/K2, the
DEC-10 Prolog forerunner). TR-280, TR-299, TR-293, TM-174, TM-292 are in
git; I looked at the first two only by a poor OCR and used neither.

## What is rebuilt, and from where

| Part | Source | Label |
|---|---|---|
| HCT/P: non-recursive derived predicates resolved away | TR-716 4.2 | RECONSTRUCTED-FROM-MANUAL |
| HCT/S: constants put into the rules where the recursion lets them through | 4.3 | RECONSTRUCTED-FROM-MANUAL; a predicate in a wider recursion is left alone (INFERENCE) |
| HCT/R: restrictors, adornments, the initial restrictor clause | 4.4 | RECONSTRUCTED-FROM-MANUAL; the order of a body (first atom with a bound argument) INFERENCE from the sg example |
| fixpoint by strong components | TM-255 example 2 | RECONSTRUCTED-FROM-MANUAL |
| semi-naive for linear, naive for non-linear queries | TR-716 p. 4 | RECONSTRUCTED-FROM-MANUAL |
| the relational engine: select, hash join, project, union, iteration | p. 4 names the operations, no syntax | OURS, the smallest that serves |
| a rule a node in each round | - | OURS (the PSI had one processor) |

**Not built.** The distributed database (TR-280, TR-299), superimposed
codes (TR-293, TM-255 paper 3K-7), negation, the ESP interface `:refute`
with answers by backtracking (the whole answer set comes back at once).

## Results (2026-12-27)

RUNS-MATCHES:
- the printed output of every transformation in TR-716: HCT/P (4.2), HCT/S
  (4.3) and the case where `hanako` cannot go in, HCT/R for the same
  generation and for the mutually recursive p and q: the same rules up to
  the names of variables and their order;
- TM-255 Fig. 4, the four rules for `ancestor(X, mayumi)`; Fig. 6, the
  components; the tuple counts of p. 8 for three generations, 34 and 14.

TR-716 Fig. 2, on 512 tuples in a cylinder and 4 PEs, in thousands of
reductions (the paper: seconds on a PSI; only the shape can be compared):

| query | none | P | S | PS | R | PR |
|---|---|---|---|---|---|---|
| descendant | 569 | 745 | 570 | 745 | 240 | 163 |
| linear ancestor | 585 | 761 | 94 | 74 | 262 | 92 |
| non-linear ancestor | 3045 | 3052 | 3050 | 3051 | 391 | 197 |

As the text says: P, S and PS do nothing for the descendant and the
non-linear query, P nothing for the linear one; S helps it and PS more; R
helps all three and PR more; PR stays a little above PS.
**One difference:** the paper found non-linear PR faster than descendant
PR because it converges in fewer rounds. Ours does take fewer rounds (10
against 11) but costs more. On a PSI a round cost more against a tuple
than here.

## Running it

    python3 recon/phi/test_phi.py            # 16 checks, about 50 s
    python3 recon/phi/test_phi.py --quick    # 9 checks

At the Listener: `phi_ex:q(mayumi,G,I), phi_ex:edb(kin,E),
phi:query(G,I,E,[p,s],R).` gives {rules, components, answers, counts}.
