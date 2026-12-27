# kl1graph ("PP"): the second SIMPOS + PIMOS application (milestones K1, K2)

kl1graph (IFS No.7, `symbolic-proc/pimos/kl1graph.tar.Z`, ICOT 1992) is
ICOT's graphical KL1 programming environment, "PP": a KL1 half (12
`.kl1`, the model, run on PIMOS) and an ESP half (8 `.esp`, the windows,
run on the PSI under SIMPOS), linked by PIMOS's string I/O to
`user##pp_window_mnger` (window.kl1:16). It is the second program after
MENDELS to run on both machines of this project at once. Code:
`psi/kl1graph.py` (install, run, replay), `psi/kl1graph_simpos.py` (the
SIMPOS methods it needs as kl0 models); tests `psi/test_kl1graph.py`;
tape `psi/kl1graph_tapes/clause.json`; screens
`docs/simpos/screens/kl1graph_*.png`.

**State (2026-12-26): done, RUNS-NO-ORACLE to the documented session's end**
(ppuserman.tex §7.4, a program that terminates), by a second runner,
`psi/kl1graph_link.py`: see "To the end" next. The first runner's drives
and its pinned stop, below, are unchanged.

## To the end (2026-12-26)

    python3 psi/kl1graph_link.py live SNAP --record psi/app_tapes/kl1graph_append.json
    python3 psi/kl1graph_link.py replay psi/app_tapes/kl1graph_append.json

On `psi/app_link.py` and `ref/native` (SNAP is `native_pim.py`'s): the
compile, the start and the whole session in 16 s; no stand-in was added.

The first runner stopped because its queue held a goal the executor has no
clause for (`pred`, the manual's) beside `demo_app`. The executor's clauses
are the held class `clauses`' (run.esp), and its `append/4` has just the
arguments of Figure 7.1-1: a list of four, a datum, one output. So the
figure's picture is drawn click for click with the goal named `append`
(OURS, the one change): `append([1,2,3,4],100,:,C)`.

- Five presses of the step button: 1, 2, 3 and 4 leave the list in turn,
  `append([],100,:,C)` is reduced to nothing, and the queue window shows one
  goal, `end`. The manual (§7.4) says "no goal appears"; the held executor
  names the empty queue `end` (exec.esp:62-63, HELD-SOURCE).
- `halt` in the system menu (§4 "Exits PP"): the held halves disagree.
  screen.esp sends `shell(halt(on))`, pp.kl1:35 has a clause for
  `shell(halt,_,_)` alone, so PIMOS prints a reduction failure, aborts the
  job and is back at `Shell>>`. HELD-SOURCE; not mended.

Screens `kl1graph_14_append`, `_15_append_step_2`, `_16_append_end.png`;
test `psi/test_kl1graph_link.py` (each queue worked out there from append's
two clauses); injections `tools/injections/kl1graph_link.json`, 6 of 6
caught. Not driven: `load`, move and remove (§5.5), the two scheduling
buttons.

Labels as in `tools/agent_rules.md`: HELD-SOURCE (the archive's code),
PRINTED (its manual, `DOC/ppuserman.tex`), INFERENCE, OURS.

## The held copies

The archive (48 members) and the CMU copy
`docs/nonlocal/cmu/symbolic/pimos/kl1graph.tgz` (29 files) agree: every
file they share is byte-identical. The CMU copy lacks COPYRIGHT and DOC's
figures, and carries a nested `kl1graph.tar` with the same sources; only
its two `.tex` files differ, by the missing 5-line copyright header.
Third-party files: on disk only, never committed (the repo is public;
`docs/nonlocal/LIT_MANIFEST.md`).

## Plan (milestone K1) and state

1. **Install** (README:19-23, ppuserman.tex §2 "Compile And Catalogue").
   DONE. The 12 `.kl1` compiled by PIMOS's own compiler on the model from
   the shell's prompt (PROMPT.pkl): `setenv task:package=work` then
   `compile([...])` (OURS: the files placed in the user's home through
   fep.py's file store, the sweep route). 12/12 "Compile Succeeded", 0
   errors; warnings: 12 "no with_macro" (assumed `pimos`), 5 "register
   shortage in the guard", 2 unused predicates. 294,020,498 PIMOS
   instructions, 1188 s; the machine is saved as COMPILED.pkl
   (`kl1graph.py install PROMPT.pkl COMPILED.pkl`); summary pinned in
   `psi/kl1graph_tapes/install.json`. The 8 `.esp` are compiled by
   `psi/espc.py` into the package `user` (INFERENCE: window.kl1:16 names
   `user##pp_window_mnger`; README:23 "Catalogue all files with suffix
   'esp' to SIMPOS Librarian" names no package): 22 classes, 0 failed, 0
   items dropped, 18 predicates refused (K2, 2026-12-03; 62 in K1).
   K1 said the 62 were "none reached by the run": WRONG. ghc_exec's io/4
   (exec.esp) was among them (`structure/1`), so `run` started a PP job
   whose executor could not be loaded; the K1 PIMOS window ended
   `Reduction failure ... exec:exec0(abnormal,A,B)`, `Job 2 was aborted`,
   while the PSI side waited for a click as pinned. K2 fixed it: blt 15
   `structure/1` is witnessed (kl0_opcodes.tsv, KNOWN-PLAINTEXT: kappa2
   RDOTERM.ESP:516-520 against its held cell `15 00 00 00`; which terms
   it accepts, a vector or a list cell, INFERENCE), and espc.py no longer
   takes a call of a local `'=:='/3` (exec.esp:341) for the unwitnessed
   comparison `=:=`/2. Still refused (18): solve_system/7 and /3, exec/8
   and /10 (`reduce/7`), trans_builtin's boundx/deref/search_cell (a real
   `=:=`), ghc_clause_window write/trans/change_var_names (set_substring/4,
   arithmetic in a head); none is on io/4's path, and the run below
   reaches none.  CHAL (2026-12-08, psi/espc.py): 18 -> 9.
   trans_builtin's search_cell/3 compiles (`=:=` as blt 64), and with it
   deref/3, deref1/4, boundx/2,3.  ghc_clause_window's get_new_name/3
   compiles too, because a singleton built-in input is now a new variable
   (NS), and with it change_var_name1/6, change_var_name/2 and
   change_var_names/2.  The tapes are unchanged: the run reaches none of
   them.
2. **Start** (ppuserman.tex:29-30 "input the goal 'pp:pp' to PIMOS").
   DONE. PIMOS from COMPILED.pkl with `pp:pp` typed; the PSI boots the
   stand-ins and the ESP half (mendels.PsiSide's way). First screen: the
   system window "Future Environment 92" with the PP circle top right
   (`kl1graph_1_first_screen.png`). PP's own menu asks for
   `font:test_11.font` (screen.esp cmdmn create/2, :471; pp_font :1691), the font we
   load. The title ends in a box: screen.esp:25
   reads `title("Future Environment 92`")`, an ASCII backquote (0x60,
   HELD-SOURCE, the same in both copies), which espc makes JIS 0x212E (the
   grave accent); the held font we substitute, psdpim `test_11.font`, has
   no record for 0x212E, so winfb draws its 0xFFFF placeholder. A missing
   glyph on our side (the PSI's own system font is not held), not a wrong
   character.
3. **Drive the manual** (scripted input, `kl1graph.ACTIONS`, each with its
   manual line), REACHED:
   - §4 system window: one left click on the PP button (:38-39) shows the
     "PP command" menu, run / halt / define_clause / load
     (`kl1graph_2_pp_command_menu.png`).
   - §5 "When define clause is selected from the system menu a clause
     window appears" (:65-66): PIMOS gets `shell(define_clause(on))` and
     the PSI draws ghc_clause_window, its program window (a pmacs_window),
     its graphic window (ptestw) and the W M S D Q C H buttons
     (`kl1graph_3_clause_window.png`).
   - §6.1 "Textual representation input is obtained by one click of the
     left mouse button in the textual input button" (:313-315): the `W`
     button. A first click only selects the system window (TM-115 p111;
     OURS: the manual counts clicks on a selected window), the second is
     the manual's (`kl1graph_4_textual_input.png`: the program window
     waits).
   - "which must end with newline" (:316-318): the manual's own clause
     (code2.ps, PRINTED) `head(A, B, C, :, D):- guard(A, B, :)| body1(B,
     :, E), body2(C, :, F), body3(E, F, :, D).` typed, RETURN. The ESP
     parser (parser.esp) turns it into the model's data, PIMOS's KL1 model
     lays it out, and the PSI draws head, guard, body1-3 and their links:
     the graphic representation of §5.1 (`kl1graph_5_clause_graph.png`).
   - §7 "When run is selected form the system menu a queue window is
     appears" (:320-321): the PP button again (`kl1graph_6_run_menu.png`,
     the menu over the clause window), then `run`: the queue window of
     Figure 7-1 (fig12.ps), five buttons along its top and two at its right
     (S, A), over the clause window (`kl1graph_7_queue_window.png`). No new
     stand-in was needed.
   load: its file name is not in the manual.
4. **§5.3-5.5 and §7.1-7.2, the graphic editor in the queue window**
   (milestone K2, 2026-12-03; owner decision "Do your recommendation on
   blockers": the editor's clicks scripted from the manual's figures).
   The goals in the queue window are drawn "by the graphic editor in the
   same way as in the clause window" (:354-356); the held code has no
   text way in. How a click is taken is HELD-SOURCE (kl1graph.py's
   comment above `QUEUE_INSIDE`: screen.esp's `$ptestw` input,
   pp.kl1 graphic_controller, q_map.kl1 search_position1, map.kl1
   get_compo_area's areas, pp.kl1 get_command_type1/2/3). WHERE each
   click goes is INFERENCE, each with its source:
   - the icons' centres: Figure 7.1-1 (fig13.ps) scaled to our graphic
     window (x 2.44, y 3.26): data 1 2 3 4 at (146|376|610|874, 134),
     100 at (878, 365), the list at (281, 381), pred at (376, 587)
     (`FIG_*`);
   - a goal: one left click in an empty place (:214-215, :187-190);
     the graph menu: a left click on the goal (:216-218), `atomic` or
     `[...]` picked at the menu row's centre (`MENU_ITEM`, OBSERVED on
     the stand-in menu; `kl1graph_8_graph_menu.png`);
   - a name: a double click on the icon (:244-245; a `mouse#ll` click, a
     coordinator addition, OURS), the name typed with RETURN into the
     name window (:246-247; `kl1graph_9_name_window.png`);
   - the list's four in-arguments 16 dots apart on its top edge
     (`LIST_ARGS`), pred's two in-arguments on its top (Y - 25, X +- 20)
     and its out-argument on its bottom (Y + 25): the figure's
     triangles, placed inside map.kl1's near areas and outside the icons'
     own (:205-207, :223-226);
   - each linkline: a click on the datum, then 5 dots inside the
     argument's 10-dot area (:228-229);
   - the step button: `S` at (1060, 50), 30 x 30 (queue.esp:78-79), which
     pp.kl1 queue_controller takes as do_exec at X >= 1060, Y 50-80:
     HELD-SOURCE, the manual's "button 3" (:337-348). The graphic window's
     inside on the device, (29, 77), OBSERVED.
   REACHED: Figure 7.1-1's goal (`kl1graph_10_figure_7_1_1.png`).
   The executor has no clause for `pred`: ghc_exec takes its program from
   the held class `clauses` (run.esp, HELD-SOURCE: filter, sift, sift2,
   generator, append, result, test, demo_app), nor for Figure 7.2-1's
   a, b, c. Stepping `pred` alone gives ghc_exec's `undefined(pred(...),
   NG)`, and the held queue_parser cannot re-parse a goal with a
   structure argument: parse_data has no clause for one, so it backtracks
   into univ/2's third clause with the list unbound and make_structure/3
   recurses without end (q_parser.esp:243-259, HELD-SOURCE; OBSERVED as
   the PSI's step limit, Units.test_pred_parse_runaway). So, departing
   from the figure, the held `demo_app` is drawn left of pred (OURS
   place (146, 587); "from left to right", :357-358; "The user can add
   new goals to the queue", :391-394; `kl1graph_11_demo_app.png`).
   - **Step 1** (`kl1graph_12_step_1.png`): demo_app is reduced by
     run.esp's clause to `append([1,2],[3,4],:,C)` and `result(C,:)`;
     PIMOS lays the new queue out (q_model change_clause) and the PSI
     draws it: pred, marked as the head by a black square
     (`first(Name)`, queue.esp:183-190), append with its two lists, and
     result linked to append's output. A real reduction by the held
     executor. Figure 7.2-1 (fig14) shows no head mark and outlined
     buttons; ours are the held code's drawing.
5. **The stop** (pinned), at step 2: the held layout puts result
   leftmost, so the queue sent (left to right) is result, `first(pred)`,
   append. exec.esp trans/2 strips `first` only from the first goal
   (:79-94), so `first(pred)` stays as pred's name; result is reduced to
   itself (`result(A,:) :- true | result(A,:)`); and the redraw marks the
   new head again, `first(first(pred))`. queue_window draw/4 (queue.esp
   :183-190) then asks `get_atom_string` of `first(pred)`
   (`kl1graph_13_stop.png`, the redraw cut after the data). HELD-SOURCE
   chain. It does not match Figure 7.2-1, which steps a, b, c three
   times.
   - Until 2026-12-10 kl0 refused a structure there (169 exchanges,
     2,831,779 PIMOS instructions).
   - Since owner decision 4 of psi/readme/fuzclust.md (2026-12-10,
     INFERENCE from GRAPE syncer.grape:103-107) get_atom_string/3 fails
     on a structure. draw/4's `first(Name)` clause fails past its cut
     (:184, :189); the PSI answers PIMOS's redraw request with
     fep#abnormal (status 5). PIMOS's `work::window:window1/6` has no
     clause for `abnormal`: "Reduction failure occurred !!", Job 2 is
     aborted, and the shell is back at `Shell>>`. Every process then
     waits. The screen is unchanged. 171 exchanges, the first 169 the
     2026-12-03 tape's byte for byte; 2,899,024 PIMOS instructions. What
     the real PSI did with a structure there is still INFERENCE.
   The live run's final screen equals the replay's byte for byte.
   PIMOS's heap: COMPILED.pkl's heap starts 100,024,655 cells into its
   134,217,728, so the sweep's limit (50M) asked for no collection before
   the memory's end (`heap full` at the first linkline click, OBSERVED);
   kl1graph's run used 30M (`kl1graph.HEAP_LIMIT`, OURS). On 2026-12-10
   COMPILED.pkl, remade on master 56089251 (the same 294,020,498 install
   instructions), arrived after 4 collections with 33,536,189 cells in
   use, past 30M (the run ended at once); with 40M the memory's end came
   first. The limit is now 34.15M (OURS), between the two. Why it grew:
   pimm.py's write_variable in the firmware's layout (03abbd3a), "The
   install's heap drift, explained" below.

## Against the manual's figures (rendered with gs -dSAFER -dEPSCrop)

- **The text pane** shows the keys typed, echoed by the program window
  (pmacs_window getl/2), not text PP wrote back. What was typed is
  code2.ps, the form §6 prescribes (:291-298: "All input arguments are
  grouped together and separated from output arguments by a colon"),
  PRINTED; code1.ps (:110-112) is the same clause in ordinary KL1, the
  text of Figure 5.1-2. parser.esp consumes the `:` (parse_arg/16's third
  clause, :153-155, switches the arguments after it to `out`), so the
  colon is the manual's input form, not our unparse. Nothing in the run
  unparses a clause into the program window.
- **Figure 5.1-2 (fig5.ps) against `kl1graph_5_clause_graph.png`**: the
  same graph (head with three inputs A B C and output D; guard on A and B;
  body1 on B, body2 on C; body1's and body2's outputs into body3; body3's
  output to D), placed differently: the figure has body1 under the 2nd
  head argument and body2 to the right, lower; ours has body1 left and
  body2 beside it, body3 below between them. Our positions come from held
  code, not from our input: a typed clause is laid out by PIMOS running
  position.kl1 get_body_position/9 (x = IX + 80*ME/2, y = IY + 70*UD + 35,
  per area) and get_guard_position/9. The figure is a picture drawn in
  the graphic editor (§5.3), where each icon goes where the user clicks.
  The ellipses' outlines look broken in ours (window_pane.esp's ellipse
  dots, OURS rasterisation; the figure's are solid): open.
- **Figure 7.1-1 (fig13.ps) against `kl1graph_10_figure_7_1_1.png`**:
  the same icons and links (four data into the list's four in-arguments,
  the list and 100 into pred's two in-arguments, pred's out-argument), at
  the figure's places (they are scaled from it). Differences: the list's
  `[...]` overflows its box to the right (PP's small font tiny_7 drawn
  as test_11, OURS substitution: the display device draws font 0 only);
  each linkline has a dot at its middle (map.kl1's linkline area, the
  held drawing; the figure has none); the ellipses' outlines are dotted
  (above).
- **Figure 7.2-1 (fig14, fig16) against `kl1graph_12_step_1.png`**: no
  comparison of goals: the figure steps a, b, c (fig14), then a reduced
  to d and e (fig16), which the held executor cannot reduce; ours steps
  demo_app to append and result. Same in kind: the queue redrawn after a
  step, the new goals linked by their arguments. Ours adds the head's
  black square (queue.esp:183-190) and draws the data icons the goals'
  arguments carry. fig15.ps renders as a bar only with gs -dEPSCrop here,
  so it is not compared.
- **Figure 7-1 (fig12.ps)**: the same parts, a row of five buttons over
  the graphic window and two buttons at the right. Ours are solid with
  round ends where the figure has outlined boxes and trapezoids: that is
  the held code's drawing, queue.esp:82-88 (five `draw_filled_rectangle`
  30 x 30 at x 440-600, `draw_filled_circle` radius 15 at x 440 and 630),
  and :78-81 the S and A buttons (`%write`, `%link`), HELD-SOURCE. The
  figure shows another version's buttons (or the manual's own drawing).
  Which of S and A is the manual's "button 3" (step) is not settled from
  the code read so far.

Run it: `python3 -I psi/kl1graph.py replay psi/kl1graph_tapes/clause.json
--shots PREFIX` (8 s), or live from COMPILED.pkl (`live COMPILED.pkl
--record T.json`, about 100 s; KL1GRAPH_LIVE=COMPILED.pkl for the test).

## What the run needed

SIMPOS methods (kl0 models, `psi/kl1graph_simpos.py`): symbolizer
`get_object_string/3` (an instance as `$` + its class name, INFERENCE
from screen.esp:262-281's comparisons), `get_variable_string/5` and
`get_variable_token/5` (USAGE parser.esp:40-41), pmacs_window
`term_of_line/5` (OURS reader, with the ESP manual's system operators
`|` xfx 1150 and `:-` xfx 1100, PRINTED program-e.tex:7816-7852, so the
clause reads as parser.esp:20's ``((H:-G|B))).

New stand-in classes (psi/standin/): standard_superior_window,
as_mouse_input (read_click_with_position/4, /5), as_on_off_menu (read/2
answers `{Id, Status}`, HELD-SOURCE celplace main.esp:461),
essential_on_off_menu. Additive edits to shared stand-ins:
standard_io_buffer create/3; as_graphics draw_string/4, /5, unbound
width/style defaults on draw_line/8 and draw_rectangle/8, draw_graph/5,
draw_ellipse/8 (an unbound op is `set`: INFERENCE from remove/4's
`reset`, screen.esp:968-971); pmacs_window set_input_buffer/2 on an
inferior, set_name/2, name/2, gett/4, keys passed over from a
superior that sends its input up; standard_io_window's `superior(S)`
create option and the draw methods delegated to the inferior form;
inferior_io_form as_graphics; basic_window set_name/2 and name/2.
kl0.py: class `class` get_slot/3 and set_slot/3 (program-e.tex:5987-5988).

K2 (2026-12-03), additive: kl0.py blt 15 `structure/1` (and its
kl0_opcodes.tsv row and espc.py BUILTINS entry); espc.py: a goal named
like an unwitnessed comparison is refused only at arity 2; coordinator
`click(_, ll, ...)` (a double click on the selected window delivers
`mouse#ll`, basic_window double_click/3) and mouse_position/3;
basic_window activate/2 (`mouse`: at the mouse); standard_io_window
gains the slot input_to (`self`; the mixin with_superior_input_buffer's
`superior` wins when first, as for pmacs_window) and passes `superior`
on to its inferior form (ptestw's clicks
reached the form's own buffer); a new stand-in
popup_standard_io_window (the name window's nature, USAGE screen.esp
:1809: change_font/2, activate at the mouse and selected so its keys
reach its getl, set_size/set_position after a deactivate). PP's small
font tiny_7 is entered for test_11.font's file (kl1graph
SUBSTITUTE_FONTS, OURS, as MENDELS's kanji_16 was until 2026-12-09;
since then winfb draws fonts other than test_11, so this substitution
could be lifted, which is left open).

**espc.py fix** (found by this run, 2026-12-02): a call passing one
variable twice while the other arguments come out of a structure
(parser.esp link/6, `link(_,_,_,[],[(Num,Type,IO)|List],LL) :-
link(Num,Type,IO,List,List,LL)`) passed its 2nd argument as the 5th:
`clear_way` took an argument register already placed as free scratch.
test_espc's held-cell matches are unchanged by the fix;
test_kl1graph Compile.test_espc_repeated_argument pins it.

## Census (esp_census.py --write, kl1graph row)

SIMPOS classes provided 16 -> 19, missing 7 -> 4, beyond MENDELS 5 -> 4,
"no method" 9 -> 5. Other rows moved with the new stand-ins too
(docs/apps_plan.md E5).

The new pmacs_window and as_graphics methods are inherited by held
classes the other censuses count, with no existing row changing outcome:
test_espc's FEP census gains 3 rows (pimos_window set_name/2 success,
name/2 failure, gett/4 refused: 1,566 rows), and P5b's CSP census
(psi/test_csp.py, not edited here) 11 rows, 9,922 -> 9,933 (run +8,
artefact +3): set_name/2 and name/2 on fep_window, pimos_physical_window
and fep_monitor_window, set_name/2 on csp_schedule_rule_temporary_
superior_window, gett/4 on the first three, csp_eyecon draw_graph/5.

K2 (2026-12-03, `esp_census.py --write`, columns as docs/apps_plan.md
E5): refused over all rows 10,518 -> 10,471; SIMPOS classes provided 99
-> 100 distinct, missing 241 -> 240 distinct (popup_standard_io_window);
built-ins lacking 271 -> 270 distinct (structure/1). Per row: kl1graph
refused 62 -> 18, provided 19 -> 20, missing 4 -> 3 (beyond MENDELS 4 ->
3), built-ins 2 -> 1; cbcdss refused 393 -> 392, provided +1, missing
and beyond -1, built-ins 8 -> 7; sme refused 79 -> 78, provided +1,
missing and beyond -1, built-ins 5 -> 4; dulcinea provided +1, missing
8 -> 7 (beyond 7 -> 6); kappa2 refused 3,793 -> 3,792, built-ins 52 ->
51; cil built-ins 142 -> 141 (refused unchanged).  Merged with P1/T5 (master f426ac3e, regenerated on the combined tree): refused 8,781 -> 8,734, built-ins lacking 269 -> 268 distinct; kl1graph's row 18 refused, built-ins 0. P5b's CSP census
(test_csp) 9,964 -> 9,966 (9,968 on the combined tree with P1's two
written/3 rows): basic_window's activate/2 (success) and
double_click/3 (failure) inherited by
csp_schedule_rule_temporary_superior_window; test_espc's FEP census
unchanged; test_espc's kappa2 macro bank 16,676 -> 16,677 compared, 1,834
exact (none lost); kl0's handler table 183 -> 184 rows (blt 15).

## Injections, OBSERVED

`tools/injections/kl1graph.json`, 13/13 caught (2026-12-03) as documented in
`psi/test_kl1graph.py`'s header (K1: espc move, clause operators, object
string, W button position, draw_graph width, superior keys; K2:
structure/1, the `=:=` arity, the heap limit, the double click, the
inherited input, the name window's selection, the graph menu's row).

The owner decisions of 2026-12-10 in kl0.py (decision 9, item 7, and
fuzclust's decision 4) have their own spec,
`tools/injections/kl0_owner_2026_12_10.json` (tests: test_espc.py
Language, test_gog_esp.py, test_fuzclust.py, test_kl1graph.py), run
2026-12-10 by `python3 tools/inject_run.py`: 5/5 caught as documented
(OBSERVED):

| injection | failed (OBSERVED) |
|---|---|
| objects_unordered (two objects refused again) | test_compare_floats, test_score_route |
| objects_reverse_order (later object first) | test_compare_floats (the score route stops in the same place either way) |
| atom_string_structure_refused | test_replay (kl1graph), test_self_route (fuzclust) |
| refused_primary_silent (the refused primary left out) | test_refused_primary_loud |
| all_refused_as_no_method | test_refused_primary_loud |

## Next

1. Past the stop: the held code cannot take a second step while the
   head mark survives on a goal that is not leftmost (above). Whether a
   fuller PP (another version of exec.esp or q_model.kl1) strips it is
   not known; patching held code is not done. A step with only goals the
   layout keeps in order may get further (an owner decision: which goals).
2. The ellipse outline rasterisation (above).
3. §7.3-7.5 (the other queue buttons, schedule head/tail at the top) not
   driven.

## The install's heap drift, explained (2026-12-10)

The question: COMPILED.pkl remade on master ends the install with
33,536,189 cells in use, where the 2026-12-03 one was under kl1graph's
30M limit, with the same 294,020,498 instructions. Answer: **pimm.py
allocates more heap per instruction since 2026-12-03, by a deliberate
change to the firmware's layout. It is not a bug and nothing was fixed.**

How it was measured (scratch scripts, OURS, nothing kept): the install
(`kl1graph.install`) from today's `~/pim-checkpoints/PROMPT.pkl`, every
collection logged (from, to, live, instruction), the machine not saved.
- Today's tree: collections at instructions 0, 81,007,704, 161,800,541
  and 246,020,473 (live after each 1.26M, 1.74M, 1.92M, 2.08M cells).
  The install ends 48M instructions after the fourth with 33,536,189
  cells in use (heap_lo 100,024,582; where the last collection puts
  the heap is set by the 50M limit, not by the run, so it barely moves).
- The tree of 3fd230d9 (the K1 install, 2026-12-02) on the SAME
  PROMPT.pkl: collections at 0, 83,126,442, 164,703,816 and
  251,218,469. It ends with 29,919,998 in use (under 30M less the
  4096 insurance), after the same 294,020,498 instructions. So the
  checkpoint (rebuilt 2026-12-09) is not the cause, and neither is the
  collector (the live sizes are alike): the same run fills the 50M
  limit sooner, the last collection comes earlier, and more garbage is
  left at the end.
- The second collection's instruction, per commit (today's
  PROMPT.pkl): 73e3a32b 83,126,442; 80,305,924 from 03abbd3a on
  (e02d7347, 386cda1b, e493bddd, 0b53a368 deadlock detection,
  0baeeead and af3e2a33 do not move it); 81,007,704 from 941c1f91
  (put_list MRB off) on, unchanged since (87ec38d5, the S0 commits,
  6fc11235, HEAD).

The cause is **03abbd3a** (U3e fifteenth step, 2026-12-03): pimm.py's
`write_variable` / `write_marked_variable` take the firmware's layout,
a new variable cell with the element and r[x] both a reference to it
(HELD-SOURCE, pimm.MEkbn 3195-3199, run by `ref/pu/check_pu.py`). That
is one heap cell more per new variable in a structure than the
element-is-the-variable layout it replaced. 941c1f91 took back a little
(81.0M against 80.3M). The 30M limit had been chosen on 2026-12-03 just
under the end of an install run on the pimm.py of before that change.
34.15M (`kl1graph.HEAP_LIMIT`, OURS) stays as the F6 agent set it. On
the real machine a PIMOS heap limit is a PIMM.PARAM value, not a fixed
figure (pimm_gc.py's header), so any value between the install's end
plus the insurance and the memory's end serves.

How narrow that is today (from the same log): the install ends with hp
at 133,560,771 of the 134,217,728-cell memory, 656,957 cells short of
a plain `heap full`, so the window for `HEAP_LIMIT` is about 650K cells
(33,540,285 to 34,193,146). The fourth collection's to-space lands
above the heap rather than at its base by two cells (the collector's
`to = base if hp - lo <= lo - base`: 49,995,908 against 49,995,906);
at the base there would be 100M cells of room. The next pimm.py change
that allocates more could make the install end in `heap full` or leave
no valid limit. Open (an owner decision, recommended: the install ends
with one collection before COMPILED.pkl is saved, an OURS step in
kl1graph.install only, so the saved heap starts small; not done here).
