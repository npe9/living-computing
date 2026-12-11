# PAPYRUS (papyrus): the ninth SIMPOS-only application (2026-12-10)

PAPYRUS, the program generation system (IFS No.23,
`solver-prover/simpos/papyrus.tar.Z`, ICOT 1992), is a proof editor for
constructive logics on PSI-II under SIMPOS 7. You type a theorem, expand
its proof (by hand, or with a prover program), and extract a program.

- Code: `psi/papyrus.py` (install, run, report). The stand-ins are in
  `psi/standin/`.
- Test: `psi/test_papyrus.py`. Injections: `tools/injections/papyrus.json`.
- The archive is read in memory only. Nothing from it is in the
  repository. The test pins ASCII fragments and counts. Without the
  archive on disk, the session tests are skipped.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-NO-ORACLE from manual 3.1 ("PAPYRUS" in the system menu) through
manual 3.9 2(a)i-iv: Load, the theorem name, the theorem, and the first
superclass prompt.**

- The PROOF EDITOR is drawn as in manual Fig. 4:
  - the main menu (Load, Save, seT up, Utility, lemmA, deFinition, Help,
    Mode) and the TEXT menu (pretty);
  - the text window, ASSUMPTION and LEMMA POOL;
  - clear / do it / abort, INPUT and VARIABLE.
- Load shows ` - load - ` and `Theorem Name >>`. `implication` is typed and
  answered `<NEW-THEOREM>`, then `Input theorem >>`.
- `a=>(a=>b)=>b` is typed and drawn in the text window as goal 1,
  `a=>(a=>b)=>b.`, as the manual prints it (3.9 2(b)).
- Next comes `filter class(system(nj)) does not exist.Create type
  definition.Nature >>`. This is HELD behaviour: the held `system_filter`
  package holds `mu` only, and the default logic is `nj`. The route
  skipped manual step 1 (defining `implication_logic` and setting it as the
  default logic).
- RETURN is pressed for the superclass (manual 3.9 2(a)iv).

**The stop.** RETURN reaches the held `papyrus##papyrus_library`
`create_data_class/4` (demo/DATA_BASE/library.esp.1:135-139). It makes the
theorem's type-definition class at run time:

- It sends `:make_package(UT, Package, simpos)` (stood in, below).
- It then sends `:catalogue(UT, [use_package(Package), Term], _)` with the
  class as a TERM: ``` ``((class Name has nature(N); :data(_,L,R) :-
  data(L,R); local :- dynamic(data/2); end)) ```.
- The held Librarian copy (cil ds_bep.esp, `spec_ds##library_utility`)
  reads the term and sends `make_class_template_from_internal_format/4`.
  Its model (`psi/librarian_simpos.py`) takes source text only, so it
  refuses:
  `simpos: make_class_template_from_internal_format/4 on {class,{has,implication,{local,...}}}`.

To go past this, a class term must be turned into a catalogued class
(open decision 1). Then the class's `dynamic data/2` must be asserted and
retracted at run time.

## The run

`python3 -I psi/papyrus.py run [--png DIR] [--report]`, about 3 s.

The installation (INSTALL, HELD) is done before login:

- The ten held `.pak` files are loaded by `psi/librarian.py`.
- The text files are put under `me:demo`.
- login.com gets the define, `package :- papyrus.` and the PAPYRUS item
  (the places are OURS).
- The five fonts are placed through `fuzclust.f822_of`.

The script (`SESSION`, the coordinates MEASURED on the drawn screens):

1. system menu, PAPYRUS;
2. Load (45,298);
3. a click in INPUT (400,820), then `implication` RETURN. The click is
   OURS: the manual does not ask for one. Here the keys go to the
   window last clicked (see the key routing below);
4. `a=>(a=>b)=>b` RETURN;
5. RETURN.

## FINDINGS

- **The eleven "missing app classes" are not missing.** The census counts
  match, proof_tree, eval_top, type_parse, goal_menu, subgoals_menu,
  variable_menu, assumption_menu, goal_number_window, my_pmacs and
  string_utility as app classes it could not find. All eleven are in the
  held `papyrus.pak.1`, and their sources are in the archive (ML/, TREE/,
  UTILITY/). MEASURED 2026-12-10 with asm/ptfdump. Nothing of the
  application is lost. The census misses them because their source file
  names differ from the class names. This is for `esp_census.py`'s owner.
- **The code run is ICOT's own compiled objects** (the held .pak files,
  as utter.py runs its .ptf), not our compilation.
  - kl0 reads a held class's constant pool from its ptfdump record,
    found through `held.PTF`. The .pak files are nested in source.tar and
    are not in that table, so `papyrus.install` enters their records into
    `kl0._RECORDS` itself. This is OURS and belongs in kl0.py, which is
    the F6 agent's file.
  - **`package_name/2`** (a method of every class, sent by the held
    `papyrus##editor_library`, demo/EDITOR/editor_lib.esp.1:9-13,
    119-130) is a session-only model in `papyrus.py` (INFERENCE, the
    answer an atom as `class_name/2`'s). It also belongs in kl0.py.
- **Four opcodes in papyrus.pak had no kl0 row** (rows since the F6
  sixth milestone, 2026-12-10: e5 if_list KNOWN-PLAINTEXT, f3
  if_not_identical KNOWN-PLAINTEXT, e9 if_atomic and pmi 31
  get_vector_1 INFERENCE; psi/kl0_opcodes.tsv):
  - blt e5 (rule_pat_printer)
  - blt e9 (ml_parser)
  - blt f3 (my_papyrus_lemma)
  - pmi 31 (nj_prover)

  The route reaches none of them. If one is hit, it is a stop for kl0's
  owner. The prover path (nj_prover) needs pmi 31.
- `<NEW-THEOREM>` comes from `library_utility check/3` (stood in, below):
  it answers `file none` for every class, so no proof file exists for
  `implication`.

## Stand-ins and models added or changed

All in `psi/standin/` unless named. Each is labelled in its file.

### New classes

The papyrus classes that were opaque natures, by count:

- **sash** (8): `border_flag` and `margin_flag` on.
  RECONSTRUCTED-FROM-MANUAL, TM-125 p10 "border and margins". The main
  menu now has its border, as in Fig. 4.
- **with_bell** (14): `beep/1` counts the bells. INFERENCE from the name
  and the held `:beep` sends.
- **as_single_select** (14): empty. TM-125 p11. The single selection is
  as_menu's own here.
- **as_multiple_select**, **as_choice**: empty. TM-125 p11, the name and
  the role only.
- **with_no_execute_choice_item**, **select_notifier**,
  **reshape_notifier**: empty. INFERENCE from the name; no route reaches
  them.
- **esp_operator_pool**: nature operator_pool, `create/2`. INFERENCE from
  the call sites in papyrus, euod, kwic-esp and sum.
- **mathematical_functions**: `max/3`, `min/3` over a list, answering a
  float. INFERENCE: the held callers convert with
  `floating_point_to_integer`.
- **cascade_index**: `create/3`, `add_at/3`, `get_at/3`, `remove_at/3`,
  `remove/3`. INTERPOLATED from demo/EDITOR/macro_pool.esp.1.

### Changed classes

- **pmacs_window**:
  - a window made in a superior with `nature([with_superior_input_buffer])`
    has its command loop read the buffer its superior's input reaches.
    INFERENCE, TM-125 p11; txtstrct's `create_with_input/4` rule;
  - `buffer_class(Class)` create option;
  - `get/set_unparsing_operator/2`, `get_label_height/2`,
    `set_echo_font/2`.
- **basic_window**: a key goes to the input buffer of the window last
  clicked, when that window keeps a buffer of its own (OURS; TM-125 p18
  "the selected window"). See the key routing note below.
- **standard_output_text_buffer_accessor**: the unparsing and parsing
  pools, `putl/1,2`, `putb/3`, `close_output/1`. INFERENCE from
  pretty.esp.1 and pmacs_pretty.esp.1.
- **standard_io_buffer** (and `psi/mendels_simpos.py` putt/2): a buffer
  given an unparsing pool writes with it. This is what gives
  `a=>(a=>b)=>b.` rather than `a=>((a=>b)=>b).`: `=>` is xfy 700 in
  papyrus's pool, xfx 1099 in ESP's.
- `psi/apps_simpos.py` window_written: the same rule for a window.
- **editor_text_buffer**: `set_region/5`, `remove_region/2` (buffer_region
  objects, not drawn). INFERENCE from pdl_print.esp.1:236-239.
- **as_menu**: `background/2`, `enable_menu_help_click/1`.
- **operator_pool**: `remove_operator` remembers the removed names. Models
  in `psi/apps_simpos.py` for `operator/4`, `is_prefix/2`, `is_infix/2`.
- **editor_command_interpreter**: `get_editor/2`.
- `psi/librarian_simpos.py`:
  - **library_utility `check/3`**: the Check screen's labels
    (librarian.md §3.2, §5.5). `file none`, `object present` for a
    loaded class. OURS.
  - **`make_package/3`**: enters the package in the library's table.

**Key routing (basic_window typed/2).** The held input_editor_window is a
standard_superior_window with its own buffer. It reads its INPUT pane with
`getl/2`, while the top window (proof_editor_window) is the one selected.
The rule (OURS, INFERENCE from TM-125 p18 "the selected window"):

- A click on a window whose buffer owner is not the top window records
  that owner as the top window's key owner.
- A key goes to the key owner only while a process waits on its buffer.
  The keys that follow such a key go there too, until the next click,
  because the reader is resumed by the first key.
- Otherwise the key goes to the top window, as before.

The first form (every key to the clicked owner) broke KNOV (5 tests): its
sheets' menus keep buffers nobody reads once the item is taken, and its
answers are typed to the top window's reader. With the waiting-reader
condition, KNOV passes unchanged.

## Owner decisions (2026-12-10)

None taken in this milestone. GOG's decisions 8 and 10 are recorded on
`psi/readme/gog_esp.md`.

## Open decisions (recommendation first)

1. **Classes made at run time from a term** (the stop). Recommendation:
   have the Librarian model unparse a `{class, {has, Name, Body}}` term
   to source text (the writer `simpos_files.unparse`, OURS) and compile
   it with espc as a catalogued file is compiled. Then stand in
   `assert/3` and `retract/3` on a class for `dynamic data/2`. The
   alternative is to stop PAPYRUS here.
2. **Manual step 1 first.** Recommendation: script 3.9 1 (the definition
   window: macro, type and extraction compiles of `implication_logic`,
   then seT up's default logic) before Load, so the route follows the
   manual. It needs the definition window's compile, which also
   catalogues classes at run time, so it waits on decision 1.
3. **kanji_16.** The held `kanji_16.font.1` is passed over for
   `psi/kanji_font.py`'s, as every app run does. Recommendation: keep it.
4. **The cap fonts' conversion** (`fuzclust.f822_of` on cap_11, cap_7,
   cap_7b, test_11b). The PROOF EDITOR's text draws in them as expected.
   Recommendation: keep.

## Screens

`docs/simpos/screens/`:

- `papyrus_1_menu.png`: the system menu with PAPYRUS.
- `papyrus_2_papyrus.png`: the PROOF EDITOR (manual Fig. 4).
- `papyrus_3_load.png`: ` - load - `, `Theorem Name >>`.
- `papyrus_4_name.png`: `implication`, `<NEW-THEOREM>`, `Input theorem >>`.
- `papyrus_5_theorem.png`: goal 1 `a=>(a=>b)=>b.`, "filter class(system(nj))
  does not exist.Create type definition.Nature >>".
- `papyrus_6_superclass_stop.png`: after RETURN, the stop.

## Pins moved (row by row against e4342c6c)

- `test_espc` test_compiled_whole: the 11 new stand-in classes.
- `test_espc` fep census (test_fep_census, test_step3f_census_recipes,
  test_step3i_census_order): 1,600 to 1,604 rows. The 4 new rows are
  pimos_window's inherited pmacs_window get_label_height/2,
  set_echo_font/2, get_unparsing_operator/2 and set_unparsing_operator/2,
  all success. Nothing else changed.
- `test_csp`: 10,973 to 10,996 rows. The 23 new rows are inherited new
  stand-in methods, all success: as_menu background/2 (7) and
  enable_menu_help_click/1 (3); the four pmacs_window methods above (3
  each); with_bell beep/1 (1). 114 rows that stopped at
  standard_io_buffer get_unparsing_operator/2 (not stood in) now stop
  later (80 no slot, 28 a slot-constant receiver, 6 no method). So the
  categories move (run +23, standin -114, artefact +114), the standin
  category's top key changes, and the mixin-supplied count goes from
  (2,090, 2,057) to (2,176, 2,143).
- Every other PSI test passes unchanged: gog_esp, fuzclust, icotext,
  txtstrct, disc, knov, chal, utter, kl0, esp_census, mendels, librarian,
  tutorial, live, kl1graph, winfb, winscan, mendels_drive, fep_bridge.
  The sash border appears on held fuzclust, icotext and kappa2 classes too;
  their tests pin no dots that change.

## Injections

Run by `python3 tools/inject_run.py tools/injections/papyrus.json`,
2026-12-10: all 13 caught as documented (OBSERVED), the failed tests:

- records_not_entered: test_route
- superior_input_not_shared: test_route
- keys_not_to_clicked_window: test_route
- keys_without_a_reader (with psi/test_knov.py): test_ends,
  test_fig_4_13_hypotheses, test_fig_4_15_atms, test_infer_contra_modify,
  test_verification (all KNOV's)
- library_utility_check_missing: test_library_utility_check, test_route
- make_package_missing: test_library_utility_make_package, test_route
- accessor_unparsing_missing: test_route
- buffer_ignores_unparsing_pool: test_buffer_unparsing_pool, test_route
- set_region_missing: test_region, test_route
- sash_flags_off: test_route
- cascade_remove_at_fails: test_cascade_index
- max_answers_integer: test_mathematical_functions_max, test_route
- esp_operator_pool_not_a_pool: test_buffer_unparsing_pool, test_esp_operator_pool
