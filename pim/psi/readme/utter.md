# Utter: the fourth SIMPOS-only application (2026-12-09)

Utter, the Experimental Dialogue System with Pragmatics-based Utterance
Selection Mechanism (IFS No.48, `natural-lang/simpos/utter.tar.Z`, ICOT
1992), is a travel-agency dialogue system. It reads the user's
utterance, recognises the user's plan, revises its beliefs, plans a
reply, and chooses the utterances. Then it generates Japanese text from
them: the generator `fts` (FTS) builds sentence structures, and `qxt`
and `sancho2` supply the knowledge. It runs on SIMPOS alone
(`docs/apps_plan.md` §4).

- Code: `psi/utter.py` (install, run); `psi/apps_simpos.py` and
  `psi/simpos_files.py` (kl0 models); `psi/kl0.py` (KL0 rows); the
  stand-ins in `psi/standin/`.
- Test: `psi/test_utter.py`. Injections: `tools/injections/utter.json`.
- The archive is read in memory only. Nothing from it is in the
  repository.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-NO-ORACLE through the first turn's utterance selection; then it
stops at X, with the cause in the held code.**

No printed dialogue is held: USAGE names the steps but prints no screen.
The README cites two IPSJ 44th-meeting papers, which are not held. So
nothing is compared line for line. The output is pinned as it runs.

The session `python3 -I psi/utter.py run` takes about 4 s. It runs
USAGE 1-4.2:
1. The debugger from the system menu, then `:start(#tt_top_level).`.
2. The situation menu lists the 25 files of `source/sit` and exit.
   sit_go.txt is chosen, and its facts are asserted through
   library_utility.
3. A double click of the left button in the dialogue window pops up the
   held editor's menu. current_goal_and_plan is chosen. The held
   editor writes the term after the `>>` prompt, and RETURN sends it.
4. The turn: `tt_analyze`, `tt_recog_user_plan`, `tt_renew_belief`
   (three asserta traces on the debugger window, the program's standard
   output), `tt_domain_plan`, `tt_generate_goal`, `tt_generate_plan`,
   `tt_decide_utter`. The inference graph is printed on standard output
   (5 nodes, 4 connectors). The dialogue window shows `utterances=` and
   `[inform(system,user,$node)]`.
5. `:utter(#generator, Utter)` starts the surface generator and stops
   in the held `tour##knowledge_evaluater` @6f. There, blt 66
   less_than is given the threshold 4 and an unbound variable, and kl0
   refuses (`built-in: less_than on 4 (a slot constant), _G..`).

## FINDING: the knowledge evaluator compares a fresh variable (HELD)

`source/Tour/soc_IF.esp:111-116` (class `knowledge_evaluater`, held
source, cited not quoted): `evaluate_node/3` computes the node's
evaluation `Eval` with `evaluate_knowledge/2`, then calls
`evaluate_node_internal/2` with the node and the avoided connections
only, and that predicate's first clause compares `Eval` with the
`fts_generator` threshold.

`Eval` is not passed on. In `evaluate_node_internal/2` it is a new
variable, so the comparison is between the threshold and an unbound
variable. The held template does the same: @69-6f is `a1 03 03` (a new
variable) and then `blt 66 02 03`. So this is not a decompiler slip.

What the PSI's less_than does with an unbound operand is not known here.
**This is an owner decision, still open:**
- TM-388 p.68 (PRINTED) gives an order of types with "(less) undefined
  variable - atom - integer ...", but it is stated for the comparison of
  terms. Applying it to blt 66 is INFERENCE. Under that order, `4 <
  Eval` fails, so clause 2 always runs, and only the root of the
  inference graph is evaluated. The remover then drops the decomposed
  graph, whose root was never evaluated. The generator gets an empty FTS
  (`create_tree_structure 0`). Then `fts##estimate` sort_est_vector/2
  reads element 0 of an empty heap vector (`for(0,J,N-1)` with N = 0
  does not end), and kl0 stops loudly. OBSERVED in a scratch run,
  2026-12-09.
- With an unbound operand compared greater (scratch only, no source),
  every node is evaluated and fts gets a non-empty input. It runs on to
  `fts##cts` @4da, where blt e5 has no handler yet. OBSERVED in a
  scratch run, 2026-12-09.
- A trap on an unbound operand would stop where kl0 stops now.

kl0 keeps its refusal, so the stop is loud and is pinned in
`test_utter.py`. The held knowledge table (`get_knowledge_level/2`: the
travellers'-cheque `ef`/`pr` rows) is reached only through clause 1.
This suggests that the authors meant `Eval` to be bound. That is
INFERENCE.

## The route

The held package templates run: `PTF/qxt.ptf`, `fts.ptf`, `sancho2.ptf`
and `tour.ptf`, in `package.dir`'s order. They are loaded before login
(OURS). INSTALL 2.1 copies the text files of `source/Tour` and
`source/sit`, with trailing NULs dropped (MEASURED: sit_1.txt is 28
bytes of text and 100 NULs). INSTALL 3 adds the worlds `tour` and `sit`
to this session's login.com. Fonts: kanji_16 is psi/kanji_font.py's 16-dot
JIS font (held grape_16 glyphs, Shinonome for level 2; 2026-12-09),
installed by mendels.install_fonts, so the screens draw kanji; text in
a few window labels (the turn window's title) are still boxes.

At each initialize, `tt_belief_manager` catalogues
`source/Tour/tour_bel.esp` through the held `spec_ds` copy of
library_utility (`psi/librarian_simpos.py`). So espc compiles that one
file at run time. Its 19 `:- dynamic(P/N)` predicates become stubs
(`c4 N ffff; fd; c0; fe`, the held form: `tour##tt_belief_system`).
The clauses go to a per-class store, which library_utility
assert/asserta/retract/retract_all change.

## What it took

KL0 rows (`kl0_opcodes.tsv`; `asm/pu_sysinit.py` and
`ref/psi3/sysidat.py` re-pinned):
- **pmi fd jump_external** (INFERENCE): a dynamic predicate's stub
  enters its clauses in the store: source clauses (`P$source`, compiled)
  and facts asserted (each copied fresh, its arguments unified).
- **pmi 2c, 2e, 3c** get_var_varp_list, get_varp_varp_list,
  get_val_varp_list (KNOWN-PLAINTEXT); **pmi 25, a6** with A ≠ Y
  (witnesses added).
- **pmi 6d** deallocate_execute_local_switch (KNOWN-PLAINTEXT), and
  pmi 6c/6d into a **c7** entry (`tt_top_level` step2/3 on `end`,
  `exit`, `halt`; MEASURED: all 500 held 6c/6d calls into a c7 entry
  name c7's own targets).
- **pmi 28 get_integer_word** (KNOWN-PLAINTEXT, tour_6.esp:126-129
  `goal_type_importance_table(ac,10.0)`): a float cell after it.
- **blt 63 not_identical_63** (KNOWN-PLAINTEXT, tour_sit.esp:30).
- A class slot's float initial value (fts EST2.esp `kg := 1.0`).

espc: `:- dynamic(P/N)` directives, and the stub above for each.

Writer: an object is written `$` and its class's name (`$node`), as the
debugger's Variable Window writes one (SCREENSHOT TM-134 Fig. 6-4). That
it is also putt/2's form is INFERENCE.

Models (`psi/apps_simpos.py`, LABELS): directory
retrieve_with_wildcard/4, which builds the situation menu; and
library_utility assert/3, asserta/3, retract/3, retract_all/4 (facts
only: a rule refuses).

Stand-ins (`psi/standin/`, each method labelled):
- new: `menu` (nature standard_menu), `screen` get_size/3,
  `essential_window` (the natures of the status line),
  `standard_output_text_buffer_accessor` (create/3, putt/2, putf/2).
- pmacs_window: create_with_input/4,5, set_label_font/2, background/2
  (kept, not drawn), and two reading rules. (1) While a line is read,
  the left button's double click `mouse#ll` runs the editor's binding
  for it (`tt_tour_editor` `:command(Editor,mouse#ll,get_term)`). (2)
  getl/2 reads from where the program's own last output ended on the
  line. MAN.esp read/3 writes `>>` with putf/2 and reads with gett/2
  without set_input_position/1 (INFERENCE: Pmacs reads the user's
  text).
- as_graphics transfer/8; window_pane transfer_in clipped at the
  inside's edge (OURS).
- process standard_output/2 and standard_input/2. The debugger sets its
  window as both while a goal runs (OURS selector set_standard_output/2;
  INFERENCE from TM-134 Fig. 6-4).
- debugger_window putt/2 of a term, new_line/1, putf/2,3.

## Screens (docs/simpos/screens)

- `utter_1_start.png`: the situation menu (25 files and exit).
- `utter_2_menu_ll.png`: the editor's menu after the double click.
- `utter_3_goal.png`: the chosen term after `>>`.
- `utter_4_turn.png`: the turn's output, `utterances=` and
  `[inform(system,user,$node)]`, and the debugger window's traces at
  the stop.

## Injections

`python3 tools/inject_run.py tools/injections/utter.json`. The OBSERVED
failed set of each injection is recorded there, under "expect": 14 of 14 caught (2026-12-09).
