# PROTON: ICOT's expert-system tool on the PSI (RCN-proton, 2026-12-27)

PROTON (PROtotype of expert system building TOol for the Next generation)
is lost: no source or binary is held. It is rebuilt here from its four
reports, all in git and read on the page images:

| report | what it gives |
|---|---|
| TR-281 `trtm/tr0281.pdf` (16 PDF pages) | the 1987 syntax (PDF p5-p8), Tables 1 and 2, the translated ESP PRINTED (PDF p10-p12), the screen (PDF p14 Fig. 6), the query window (PDF p7 Fig. 2) |
| TR-226 `trtm/tr0226.pdf` (21) | the frame and rule systems (PDF p5-p12), the interface (PDF p14-p16), Fig. 4's te and tr (PDF p19), Fig. 6's farmer program (PDF p20) |
| TR-227 `trtm/tr0227.pdf` (5) | WMMS, parts, interprets, the cut of the relation search (PDF p3-p5) |
| TM-189 `trtm/tm0189.pdf` (9, Japanese) | `u-set` (PDF p4), the MIXED cycle (PDF p7), the probing menus (PDF p9 Fig. 1) |

| piece | file |
|---|---|
| the translator (te / tr / ks / meta to ESP) | `psi/proton/translator.esp` |
| the frame and rule systems | `psi/proton/kernel.esp` |
| the windows, the browser, the queries, the reports | `psi/proton/interface.esp` |
| install, the two models, the drive | `psi/proton.py` |
| the knowledge files | `psi/proton/kb/*.kb` |
| test (26), injections (18) | `psi/test_proton.py`, `tools/injections/proton.json` |
| screens | `docs/simpos/screens/proton_<n>_*.png` |

    python3 -I psi/proton.py run --png DIR           # the session on the screen
    python3 -I psi/proton.py infer psi/proton/kb/farmer.kb
    python3 -I psi/proton.py esp psi/proton/kb/cars.kb

On the screen: the system menu's `PROTON`, `load`, a file name (the
knowledge files are in `me:`), `inference`.

## What matches the print

- **RUNS-MATCHES, the translated ESP** (TR-281 PDF p10-p12): from the
  printed frames and rule, `class mark_car`, `class prototype-of` with its
  `:request_subst`, and rule r1's `:rule_bc` come out token for token as
  printed. ESP needs `prototype-of` and `has-prototype` in quotes; the
  page has none.
- **RUNS-MATCHES, the probing menus** (TM-189 Fig. 1): nine menus, line for
  line: `te:king:6`, `hori(king_2,queen_3)[t=33]`,
  `hori(king^[x:5,y:7,value:0],`, and so on. The figure's `queen: 3`
  cannot be kept: the figure itself names queen_8. Elements the figure
  does not list are ours (`kb/chess.kb`).
- **The farmer program** (TR-226 Fig. 6): the page loads as it is printed,
  missing commas included (`farmer_printed.kb`). It is a fragment, so its
  *run* is not an oracle: `farmer.kb` completes it (its three rules PRINTED
  or repaired from the print, the checks, the goal and the templates OURS)
  and finds a seven-crossing answer, shortest by a breadth-first search in
  the test.
- **A finding.** The printed `preparation` makes safe-check and
  repeat-check *after* the two opposite-sides. By LEX recency the rules that
  test a new hypothesis then come before those that cross from it, with no
  priority. That is why the completed rules need none.
- **A slip of the page.** `farmer-and-fox-to-another-bank` never binds
  `Opposite-bank`: the condition on opposite-side is missing.
- The commands of the inference window, in order, and its lines `crs`,
  `INT>...` (TR-281 Fig. 6, read at 350 dpi; the scan is coarse).

## What is built

- **Frames**: super (depth first, left most), defaults, null, has-part and
  the search in parts of parts; attached procedures (if_got, if_modified,
  if_error_occurred; null or any value; before, after) as an ESP goal, an
  assignment, or `u-set`; time-tags, renewed at each change.
- **Relations**: any number of arguments, restrict (classes, and Fig. 4's
  comparison), substitution, search of the subordinate relations, the cut
  of an endless search, interpret with the chain watched.
- **Rules**: `do1` and `crs`; `fc`, `bc`, `mixed`; `hit`; priority; the
  exit condition; negation; meta-KS with `call-ks` and `halt`; a failed
  backward source ends the right-hand side. A strategy of the user's own is
  a class of that name with `:select/3` (TR-281 PDF p12).
- **The interface**: the stops, WM, change of a slot, `make`, `remove`;
  trace, history, the proof as an AND-tree (How), statistics, a rule chosen
  from the agenda, `why` in a query, the browser.

## Labels

PRINTED: the names and arguments listed in `kernel.esp`'s head.
RECONSTRUCTED-FROM-MANUAL: every function above, at the page its comment
cites. INFERENCE: the other attached-procedure method names (by analogy
with `modify_after_set`); refraction (TM-189 PDF p6 calls CRS "nearly the
same" as OPS5's LEX); severity as the number of tests; Skip (as the
debugger's); a `-` inside a name with no blank beside it. OURS: the syntax
of `restriction(...)`, `priority:`, `exit:`, `not`, `tr:` in rules and the
top-level `make`; the windows' places; the commands below the printed
seven; `load` and `exit`; the browser's text in place of a graph.

## Not built

The return to a past state and the change of rules while stopped (TR-226
PDF p15-p16); the graph of hypotheses in Fig. 6 (the lens system's own);
the communicative models of TR-227 §4. Rules are edited in Pmacs. The
rule-form attached procedure of TR-281 PDF p6 has no printed syntax.

## Shared files touched

None. The menu item goes into this session's `login.com`, as the font
editor's.
