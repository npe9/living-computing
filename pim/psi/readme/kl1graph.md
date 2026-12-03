# kl1graph ("PP"): the second SIMPOS + PIMOS application (milestone K1)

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
   items dropped, 62 predicates refused (11 `structure/1`, 2 `reduce/7`,
   2 `=:=`, 1 arithmetic in a head, 46 callers of those; all in the ESP
   side's own interpreter paths, none reached by the run below).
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
   NOT REACHED: §5.3-5.5 graphic editing and §7.1 on (Figures 7.1-1 and
   7.2-1, fig13-16). The goals in the queue window are drawn "by the
   graphic editor in the same way as in the clause window" (:354-356), and
   the held code has no other way in: a click in the queue window goes to
   KL1 only as `c(Number, c(Click, (X, Y)))` (screen.esp:283-284,
   input2/7 :369-376), with no text read; queue_parser (q_parser.esp) is
   ghc_exec's, re-parsing the queue after a reduction (exec.esp:17, :28),
   not typed input. Figure 7.1-1 (fig13.ps) pictures the goal: `pred`
   with a list built from the data 1 2 3 4 and the datum 100. The editor's
   areas are given by figure only (Figure 5.3-1, fig4a.ps: input argument
   above the head tab, guard goal, body goal, output argument below),
   with no positions, so scripting those clicks would be INFERENCE from a
   picture: an owner decision (Next 1). The step button on an empty
   queue was not tried. load: its file name is not in the manual.
4. **The stop** (pinned): PP waits for the next click
   (`simpos##as_mouse_input` read_click_with_position under
   `user##pp_window_mnger` io/4, HELD-SOURCE screen.esp's command loop);
   18 exchanges, 558,065 PIMOS instructions. The live run's final screen
   equals the replay's byte for byte.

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
--shots PREFIX` (3 s), or live from COMPILED.pkl (`live COMPILED.pkl
--record T.json`, about 60 s; KL1GRAPH_LIVE=COMPILED.pkl for the test).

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

## Injections, OBSERVED

`tools/injections/kl1graph.json`, 6/6 caught as documented in
`psi/test_kl1graph.py`'s header (espc move, clause operators, object
string, W button position, draw_graph width, superior keys).

## Next

1. §7.1 on needs goals drawn in the queue window (no held text path,
   above). An owner decision: script the graphic editor's clicks from
   Figures 5.3-1 and 7.1-1 (INFERENCE from pictures, positions from
   model.kl1 search_position/5 and map.kl1's areas), then the step
   button for Figure 7.2-1.
2. The ellipse outline rasterisation (above).
