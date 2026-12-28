# ASTRON (RCN-astron), rebuilt from TM-587

Built 2026-12-27. ASTRON is ICOT's hypothetical-reasoning system: an ATMS
(an assumption-based truth maintenance system) and a rule solver, in ESP
on SIMPOS. No source is held. Every body is OURS, written to **TM-587**
(藤原遠, 1988, `docs/nonlocal/lit/trtm/tm0587.pdf`, 44 PDF pages, in git,
read on the page images). Page numbers here are the printed ones; the
PDF page is one more.

**TM-467** (飯島, 井上, "ESPによるATMS 第1版"), to which TM-587 refers for
the ATMS's classes and its own interface (p25, p35), is not held. Those
parts are INFERENCE or OURS.

- Program: `psi/astron/*.esp` (18 files), examples `psi/astron/tests/`
- Driver: `psi/astron.py`; test: `psi/test_astron.py` (about 18 s)
- Injections: `tools/injections/astron.json` (12 of 12 caught)
- Screens: `docs/simpos/screens/astron_*.png`

## Verdict

**RUNS-MATCHES against the three printed figures.**

| Oracle | Result |
|---|---|
| Fig. 9 (p39), Tweety | the facts, and `fly(name(tweety))` in, then out once the penguin is asserted |
| Fig. 10 (p40), Huckleberry Finn | node1-node10 with their facts and in/out, just1-just6, ENV2 = {ASS1}: all equal |
| Fig. 11 (p42), logic rules | node1-node16 and just1-just10: every number and fact drawn is equal |
| p33, the labels of `justify_choose` | equal: `ci` {{A,Ci}}, `or(c1..cn)` {{A}} |
| 12 random networks | the labels equal a brute-force reading of p6 (5) (DERIVED) |

Fig. 11 draws no node10 and no Just5. Here they are `not(data(a))` and
its modus tollens justification, which fill exactly those two numbers.
Just9, drawn beside node13's arrow, is here `{node15,node14} -> node12`.
The figure prints `dataa(c)`, read as `data(c)`.

The figures fix three things the text leaves open (INFERENCE):
- facts are taken from the working memory first in, first out;
- rules with the same key are tried in the order entered;
- in A.3 the contradiction rule was entered first, as A.1 and A.2 print
  it (p43 lists it as rule8), and the facts in the three groups that
  `tests/atre_test3` shows.

## How it runs

`python3 -I psi/astron.py run [--png DIR]` follows §8.2 (p34):

1. The Librarian's Execute runs `atms_load.com`, then `atre_load.com`.
   p34 picks them from a "user defined" menu; here the command file is
   typed at `Command>`, as other held manuals do (OURS).
2. The debugger types `:init(#init),:tre_init(#tre_init).` as printed.
3. `:consult(#user##user,"me:astron>atre_test2").` runs an example, and
   `:nodes(#print).`, `:check_node(#node,node6).` and so on show it.
   (`user##` is needed: SIMPOS has a class `user` of its own.)

`python3 -I psi/astron.py example atre_test3` prints one example without
the screens.

## What is reconstructed, by label

| Part | Label | Source |
|---|---|---|
| file names; the classes assertion, inference, interface_atre, translator, tre_init with their slots, methods and most predicates | RECONSTRUCTED-FROM-MANUAL | §7.2 (p25-30), §8.1 (p34) |
| the rule engine | RECONSTRUCTED-FROM-MANUAL | Version 2, p11 |
| nodes, environments, labels, nogoods | RECONSTRUCTED-FROM-MANUAL | p6-7, p16; de Kleer's basic algorithm (p24) |
| rule form and actions: justify, justify_assume, nogood, assertion, assume, contradiction | RECONSTRUCTED-FROM-MANUAL | §8.3 (p35), p20-22, A.1-A.3 |
| `:assertion`, `:assertions`, `:pmac` of `#print`; `:check_node` and its four kin | RECONSTRUCTED-FROM-MANUAL | p35-36 |
| `choose`, `justify_choose`, computed constraints | RECONSTRUCTED-FROM-MANUAL | **planned** in the report: §6.3, §7.4 |
| `less_than(x,5)` meeting `less_than(x,10)` | RECONSTRUCTED-FROM-MANUAL | planned, p22; off unless `:inequality(#inference,on)` |
| `not(P,A)` read as `not(P(A))` | INFERENCE | Fig. 10's Just6 needs it |
| `bind_check` | INFERENCE | p29 as worded would drop `[not(X),X]`, which the figures fire |
| class `solver`: contexts, interpretations | INFERENCE | the file is named, nothing more |
| the listings' form; `:nodes`, `:justifications`, `:assumptions`, `:environments`, `:nogoods`; the example files' format; `interface`'s selectors | OURS | not printed |
| which example is which `atre_test`; all of `test1`-`test3`, `atre_test4`, `atre_test5` | OURS | only the names are printed (p34) |

## Findings

- p11 puts new facts in working memory 1; p26 describes the two slots
  the other way round. p11 is followed.
- A fact matched only by a variable condition does not fire a rule when
  it arrives last (premise_search2, p29). So `not(p)` then `p` gives no
  contradiction, while `p` then `not(p)` does. This is the report's own
  limit, kept and tested.
- p35 draws the conditions separated by `|`; every example uses commas,
  which is what is read.

## Limits

- An action may be any ESP term by p35. Here an action is one of the
  words above or a fact; an ESP method call in a rule is not run.
- `:gett(#print!print_obj,Xn)` (p36) is not typed in the drive: the
  debugger stand-in does not read `Obj!slot`.
- `save.com` and `librarian.com` (p34) are named only, and not made.
