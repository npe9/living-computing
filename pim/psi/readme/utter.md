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

**Done bar reached on the repair route (2026-12-26): RUNS-NO-ORACLE to
USAGE's last step.** `python3 -I psi/utter.py run --route repair` runs
USAGE 1-4.4: the first turn (current_goal_and_plan; the generator's three
sentences), the second (それで: `[bel(system,それで)]`, `utterances=`
`[]`), then USAGE 4.4 "Quiting the System": a double click in the
dialogue window opens the editor's menu, `halt` (its eighth row) and
RETURN. The held tt_top_level (PTF/tour.ptf, held object code) writes
`halt system !!` and `return debugger`, `:start(#tt_top_level)` succeeds
and the debugger prints `> Success !!` and its prompt (screens
`utter_10_menu_3.png` to `utter_12_turn_3.png`; pinned by
`RepairRoute.test_repair_halt`). USAGE prints no screen, so nothing is
compared. Not done as USAGE words them: step 2 (the debugger's
Package menu, then "tour"; the debugger stand-in has no menu, the class
is found by name, OURS) and step 3's trace menu ("select NO"; it did not
appear on our run, so nothing was chosen). The held route (default)
still ends at the held code's own exception below; its done bar is that
exception, since the slip is in held code.

Before (2026-12-13):
**RUNS-NO-ORACLE through the first turn's utterance selection and into
the surface generator; then it stops in the held fts##estimate on an
empty input, with the cause in the held code.** That is the default
(held) route. The opt-in OURS route `--route repair` (owner decision
(b), 2026-12-10; "Decision (b): the repair route" below) repairs the
held slip, writes the generator's input structures for four nodes, and
stopped at KL0 row `blt e5` (fts##cts @4da) until kl0.py gave it a row
(F6 sixth milestone, 2026-12-10: if_list, KNOWN-PLAINTEXT on CTS.esp);
it now runs fts's traces to `set_connect_mode 11`, passes
fts##estimate @359's blt f4 on two floats (F6 seventh milestone,
2026-12-11: f4 compares as blt 66), and since the F6 eighth milestone
(2026-12-11: rows blt 39 first_location, 2d set_location_element) runs
through qxt, which writes the turn's m_content / m_gen terms. It then
failed in tour##sancho_driver, whose response window needs
font:kanji_28.font (held by no file): the turn backtracked (16 generator
runs) and the session idled at the situation menu. Since the F6 ninth
milestone (2026-12-11/12: kanji_28 a substitute for kanji_16, and kl0
reading a pool's code reference as one cell) sancho2's generator runs
and stops in sancho5 jgmor_subname/2 at blt 6a,
search_string_difference/3, which has no KL0 row ("Done (2026-12-11/12"
below).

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
   held editor's menu, in the font MAN.esp:320-321 gives it (kanji_16,
   since the font sweep 2026-12-12: 18-dot rows, the click at y 261).
   current_goal_and_plan is chosen. The held
   editor writes the term after the `>>` prompt, and RETURN sends it.
4. The turn: `tt_analyze`, `tt_recog_user_plan`, `tt_renew_belief`
   (three asserta traces on the debugger window, the program's standard
   output), `tt_domain_plan`, `tt_generate_goal`, `tt_generate_plan`,
   `tt_decide_utter`. The inference graph is printed on standard output
   (5 nodes, 4 connectors). The dialogue window shows `utterances=` and
   `[inform(system,user,$node)]`.
5. `:utter(#generator, Utter)` starts the surface generator. The held
   `tour##knowledge_evaluater` @6f compares the threshold 4 with an
   unbound variable (the FINDING below); blt 66 takes the variable as
   the less (PRINTED, "less_than with an unbound operand" below), so
   only the graph's root is evaluated and the remover leaves nothing.
   fts2/5 (fts.esp, held source) writes its traces on standard output:
   `create_tree_structure 0`, `estimate_and_reduce_order`,
   `convert_cts 0`, `determine_attribute_mode 0`, `set_connect_mode 0`.
6. The stop: `fts##estimate` @274, `vector_element index 0 of 0`.
   EST2.esp sort_est_vector/2 (held source) runs `for(0,J,N-1)` with
   N = 0: for/3's first clause stops only at J = N, so J = 0 is tried,
   and min_est_vector/5 reads element 0 of the empty estimate vector.
   That is an index outside the vector, and kl0 stops loudly. On the
   PSI it is an exception (INFERENCE). The cause is the empty input,
   which comes from the held slip below.

## The stop: owner question (2026-12-10)

Re-run 2026-12-10 (`python3 -I psi/utter.py run`, about 4 s): the stop
is still `built-in: vector_element index 0 of 0` in fts##estimate @274,
after fts2/5's five traces (Verdict, step 6). It is not a gap in our
model. Every step to it is held code or printed: the held for/3 in
EST2.esp:350-352 (`for(N,_,N):- !,fail; for(I,I,_); for(I,J,N):-
for(I+1,J,N);`) gives J = 0 for `for(0,J,N-1)` with N = 0, and the
empty vector comes from the held slip (FINDING below) under TM-388's
printed order. On the PSI this would be a vector-index exception
(INFERENCE), which the debugger reports. So the held program, as held,
ends here on this situation.

Options:
- (a) Stop here. Utter stays PARTIAL, and its end is the held program's
  own exception. Nothing to change.
- (b) An opt-in OURS route that repairs the slip: `evaluate_node/3`
  passes `Eval` on to `evaluate_node_internal`, as the knowledge table
  reached only through clause 1 suggests the authors meant (INFERENCE).
  The held-code route stays the default and stays pinned; the repaired
  route is labelled OURS and drives the generator further.
- (c) Unbound as the greater (no source). Not offered as a fix. A
  scratch run (the `unbound_greatest` injection applied, then restored,
  `cmp` clean) went past the estimate, wrote fts's sentence structures
  for four nodes (`good('申請'(...)) ti(...)`, `'休み'(銀行) ti(...)`,
  ...) and stopped at KL0 row `blt e5` (fts##cts @4da). That is
  evidence of what lies behind the slip, not a route.

**Decided (b)** by the owner, 2026-12-10 (next section).

**Recommendation was (b)**, an opt-in route beside the held one. It keeps
the held behaviour as the default, labels the one-line repair OURS, and
reaches the surface generator's output, which is what the application
is for. The next KL0 row it needs is probably blt e5 (as in the (c)
scratch run; not measured on (b)).

## Decision (b): the repair route (2026-12-10)

The owner chose (b), 2026-12-10: an opt-in OURS route past the held
program's slip; the held route stays the default and stays pinned.

`python3 -I psi/utter.py run --route repair` (about 4 s):
- **The repair (OURS).** `utter.recompile_evaluater` takes the held text
  of class `knowledge_evaluater` (soc_IF.esp:103-, read in memory),
  adds `Eval` at the slip's three sites (`utter.SLIP`: the call at line
  113, the heads at 115 and 122; the count is asserted), compiles it with
  psi/espc.py in package tour, and replaces the held template before
  login. That the authors meant Eval passed on is INFERENCE (the
  knowledge table, FINDING below). So on this route **the whole class is
  espc's code, not ICOT's** (compiled unrepaired, 7 of its 14
  predicates differ from the held template under `espc.semantic` and 9
  are not cell for cell the same: indexing, choice and last-call forms;
  measured 2026-12-10). Every other class is still held. No repaired source is written
  anywhere.
- **The control (`--route control`).** The same class compiled by espc
  with no change. Its whole report (stop, `where`, every window's text)
  is byte-identical to the held route's (`test_control_is_held`). So on
  this session espc's class behaves as the held one, and the three
  added `Eval`s are the only change in behaviour.
- **What it does.** The turn is as on the held route up to tour_6's two
  traces. Then the evaluator keeps four nodes, and convert.esp:62
  (`putf(standard#output,"\q \q\n",[Content,ObjectTerm])`, held)
  writes one line per node: n5's `good('申請'(...)) ti('申請'(obj=...,
  inst=...),[mood=..,modality=..],...)`, n4's `'開いている'(..) ti(..)`
  (with `[fov=..,pov=..]`), n2's `'休み'(銀行) ti('だ'(cont=..),
  [mood=..,attention=..],..)` and n3's `'イースターの休日'(今日) ti(..)`.
  fts2/5 (FTS.esp:51-75) then runs create_tree_structure, which stops
  before its first trace (FTS.esp:62).
- **The stop: `opcode: blt e5 (fts##cts @4da)`**, `where`
  fts##cts @4da < @2b4 < @f8 < fts##fts_internal @28b < @f1 <
  tour##generator @46. The cell is `blt e5 01 00 00` in fts##cts
  `$or$6/2`, called from get_right_structure/3; the source is
  CTS.esp:196 `( list(Value), !,true ; V = Value )` (HELD; the same
  form at CTS.esp:190 is `$or$5/2` @4d2 `blt e5 01 00 00`, and
  fts##post_cts `$or$0/1` @9d is `blt e5 00 00 00`: three sites in
  the four packages). kl0_opcodes.tsv has no `blt e5` row. **Owner
  question for kl0.py's owner** (F6 holds kl0.py; not edited here): add
  `blt e5`, by its witnesses the type test list/1 (KNOWN-PLAINTEXT
  candidate: CTS.esp:190/196 compile to it; the operand byte read as
  the register is INFERENCE), then re-run this route.
- **Done (F6 sixth milestone, 2026-12-10)**: kl0_opcodes.tsv's `blt e5`
  if_list (KNOWN-PLAINTEXT on CTS.esp:190/196; register byte and jump
  INFERENCE). Re-run: the route writes the four node lines, then fts's
  traces `create_tree_structure 4`, `1 2 3 4 estimate_and_reduce_order`,
  `convert_cts 4`, `determine_attribute_mode 11`, `set_connect_mode 11`,
  and stops at `built-in: if_less_than on 5`, where fts##estimate @359
  < @296 < @255 < @4d < fts##fts_internal @1bc: blt f4's operand is a
  float (`Flt` 5) and kl0.py's if_less_than takes integers only. Next: a
  kl0.py question (does the firmware's f4 compare floats; source
  needed), not an app one.
- Screen: `utter_5_repair_turn.png` (the turn's screen at the stop: the
  dialogue window as on the held route; the debugger window behind it
  holds the four lines; its kanji were boxes until the font sweep,
  2026-12-12, now the default font's partner's, M+ j12r).
- Pinned in psi/test_utter.py `RepairRoute` (stop, `where`, the four
  lines as ASCII fragments) and `Units.test_repair_source`. Injection
  `repair_off` (the repair route compiles the class unrepaired) brings
  back the held stop on that route and is caught.

- **Done (F6 seventh milestone, 2026-12-11)**: the operands at
  fts##estimate @359 are two floats, `5.0 < 4.0` (A0 and A3). kl0.py's
  f4 / f5 now compare as blt 66 / 67 (`Machine._lt_keys`: an unbound
  operand the less, two floats by value, an integer below a float). The
  reason is MEASURED on the held syspsi words (ref/psi3/README.md
  "Seventh milestone"): jmpULET's non-integer arm is LESST's word for
  word but for branch targets, so whatever blt 66 does there, f4 does.
  What blt 66 does on two floats stays its INFERENCE (by value; the held
  arm was run only to 1561). Re-run: the same four node lines and five
  fts traces, no more output; `where` moves to qxt##lib @2da < @192 <
  qxt##objterm @e5 < qxt##object_table @6b < qxt##qxt @2c <
  tour##generator @4a, stop `opcode: blt 39`. syspsi's mnemonic table
  names blt 39 FRSTloc (sysidat entry 139, start 1220); its meaning is
  not read. Next: a kl0.py question (a witness and a source for blt 39),
  then this route again. Pinned in `RepairRoute.test_repair_stop`.

- **Done (F6 eighth milestone, 2026-12-11)**: blt 39 is
  first_location/2 (owner decision 20: a witness and a primary source
  first). Witness: source/QXT/lib.esp new_obj_term_cell/2 is qxt##lib
  @2d7-2df, `39 00 00 00` then `2d 01 00 00` (KNOWN-PLAINTEXT). Name:
  syspsi's mnemonic table (139 FRSTloc, 12d stLCelm, 125 LOCelm) and cil
  src/cil_kl0.esp:128 / 238 (HELD). A location is a term the debugger
  prints `loc@1:25C066` (Giho 8609 p16, SCREENSHOT). kl0.py: `Loc`, rows
  blt 39 and 2d, and blt 25 (class_object) reads a location's element
  (location_element, syspsi LOCelm). The meanings are INFERENCE from the
  names (ref/psi3/README.md "Eighth milestone").
  - Also the debugger_window stand-in's putc/2 (s_IF.esp:99
    `:putc(standard#output,10)`; INTERPOLATED, window.md §2.4).
  - Re-run: past qxt##lib to tour##sancho_interface write_to_qxt, which
    writes a blank line and qxt's terms for the turn (three m_gen per
    run, e.g. `m_gen(id=1)::top(1=top(mood= 丁寧,attention= 今日,...),
    2=top(...,connective= から))`), then tour##sancho_driver show_surface/3
    (s_drive.esp:14-45). Its initialize creates font:kanji_16.font (placed
    by install_fonts) and font:kanji_28.font, which no held file holds.
    create/3 fails, so :utter fails (soc_IF.esp:19-31), the turn
    backtracks into its other answers (16 generator runs, 48 m_gen in
    all), tour_top.esp start/0's repeat makes the windows anew and the
    session idles reading the next situation (tt_situation @91). Pinned in
    `RepairRoute.test_repair_stop` / `test_repair_output`.
  - Scratch (not committed): with kanji_28 entered as kanji_16's file
    (`mendels.substitute_font`, as the owner's 2026-12-03 substitute
    rule), the run reaches sancho2##sancho5 / sancho_display / sancho and
    fails again later (in a pmacs_window send, simpos##pmacs_window
    @6af / @6c2); not followed.
  - Next: font:kanji_28.font (a substitute), then sancho2's surface
    generation.

- **Done (2026-12-11/12, F6 ninth milestone; owner "do recommended")**:
  font:kanji_28.font is entered for kanji_16.font's file in
  `utter.install` on every route (`mendels.substitute_font`,
  OURS-SUBSTITUTE, as psi/gog_esp.py, icotext.py and sum.py; gaps row
  FONT-kanji28). sancho_driver's response window is made (activate,
  show) and sancho2's surface generator runs.
  - **Then a kl0 pool bug, fixed.** With the font alone, each generator
    run sent `:assert(#qxt, ...)` a display string where sancho5.esp
    (sancho_perspective's third clause, @26c `pmi a9 01 fd af`) has the
    structure `sancho(perspective=none)`; qxt's objterm create/4 has no
    clause for a string, so the run failed and the turn backtracked (16
    runs). The cause was kl0.py's pool reader: sancho5's pool holds the
    two words `0c00 0546`, ONE cell, a code reference (@546 is
    `$sancho_connective/2$0`, the hook goal of sancho5.esp's
    `bind_hook(Hook, :sancho_utter(...))`), and kl0 read them as two
    'raw' constants, so every later constant of the class was read one
    cell late. Read as one cell (`kl0._pterm`, POOL_CODE_REF;
    KNOWN-PLAINTEXT: its seven later references then agree with the
    source's argument types, lists for sancho_utter, strings for
    display_string/3, the structure at @26c), and a code-reference
    constant refuses if built (none is built on the route; since
    2026-12-16 it builds as kl0.CodeRef, bind_hook/2's goal,
    psi/readme/cil.md). The same
    two-word form is held in kappa and pimscsi classes, and there it is a
    second witness: espc's kappa2 comparison (which reads the held pool
    with the same reader) moves 7 predicates out of 'other', one of them
    to exact (kappaUPT_ACC_KP make_CON_data/5; psi/test_espc.py
    test_kappa2, 2,011 -> 2,012 exact); the other pool
    words kl0 reads as 'raw' (8b00, 8c00, 9800 ...) are not understood
    and are left as they were.
  - **The stop now**: `opcode: blt 6a (sancho2##sancho5 @f4)`, the turn's
    first generator run, in sancho5 jgmor_subname/2 (sancho5.esp:217-221,
    `:get_atom_string(#symbolizer,X,X1), :get_atom_string(#symbolizer,
    Y,Y1), search_string_difference(X1,Y1,P), P>0`). blt 6a is schSTdf
    in syspsi's mnemonic table (asm/pu_sysinit.py --mnemonics 16a);
    search_string_difference/3 is in TM-388 App D's list (KL0.md) but no
    held text gives its meaning, so it has no kl0_opcodes.tsv row (a KL0
    question: read the held SchSTdf words, or an owner decision on an
    INFERENCE). The dialogue window now holds the turn as on the held
    route (no backtracking repeat), and the debugger window one
    generator run's traces (3 m_gen).
  - Is a string atomic? kl0.py's blt 14 says no (OURS). syspsi's ATMIC?
    (sysidat 114, start 1085, TDPF 6: a case branch at 1050 | 5280 column
    1) agrees under the KL0.md tag pairing (strg 3): the integer, atom and
    float rows (1054) end, the tag-3 row (1058) goes to the fail word 08c3
    (HELD words, read, not run). The same table's STRCT? (1051 | column 1)
    ends on the tag-3 row: a string is a structure on the held words,
    where kl0.py's blt 15 takes only a vector or a list cell (a kl0.py
    question; ref/psi3/README.md "Ninth milestone"; no route reaches it
    now).
  - Pinned in `RepairRoute.test_repair_sancho` (2 sancho_gen sends, no
    string asserted), `test_pool_code_ref` (sancho5's pool cells),
    `test_repair_stop` and `test_repair_output`. Injections
    `kanji_28_not_substituted` and `pool_code_ref_split` are caught
    (tools/injections/utter.json).
  - **F6 tenth milestone (2026-12-12, decision F6-11):** blt 6a
    search_string_difference/3 has a kl0_opcodes.tsv row: equal strings
    fail; else P is the first differing index k, or ~k when the first
    string orders first (shape KNOWN-PLAINTEXT: cil es_gin.esp:3849-3855,
    quixote subDirs, kappa comp_string; syspsi schSTdf's fail word and
    W13 / ~W13 result arms; the sign INFERENCE from kappa's sort template
    and sancho5.esp:217-219 / mor_eng.esp:130; ref/psi3/README.md "Tenth
    milestone"). blt 15 structure/1 now accepts a string (STRCT?'s tag-3
    row); nothing on the route met it. The repair route then runs the
    whole turn: the generator writes, in pmacs window 6,
    今日はイースターの休日ですから、銀行は休みです. /
    しかし、マネーチェンジャはあいています. /
    したがって、トラベラーズチェックの換金はマネーチェンジャで申請してください.
    and the session ends waiting for the next input (every process waits;
    no kl0 stop). The rival sign (`kl0.SSD_SIGN_SWAPPED`) writes
    あいている in the second sentence, whose m_gen asks mood 丁寧.
    RUNS-NO-ORACLE (USAGE prints no dialogue). Screen
    `utter_5_repair_turn.png` re-rendered.
  - F6 eleventh milestone (2026-12-12): the next turn. The script has
    a stage `menu_2`, USAGE 4.3's "Click twice the left button of the
    mouse" in the dialogue window. The double click raises the dialogue
    window; the coordinator lifts the panes over it (their dots saved)
    and lays the dialogue window back with window_pane.esp `lay/1`'s
    last clause, which saves the whole rectangle under it. **New stop
    (FINDING, the window stand-ins, OURS):** the save memory (65,536
    words, winfb's number, OURS) is full: six areas in use end at word
    66,930, so `bitmap_display save/7` refuses the base
    (`argument 6 is 66930`; save_memory @6a, window_pane @3d6,
    coordinator @a7e). No kl0 row is involved. Recommendation: bring
    `lay/1` and `create/7` over to save_under's rule (save only the
    part that holds other windows; TM-225 p10, the open item in
    save_memory.esp's head comment), in the window stand-ins' own
    milestone; then the menu opens and the item ("それで" after a
    statement, USAGE 4.3) is the next step. No screen: the frame at the
    stop is mid-restack (the two lifted windows gone).
  - Window clean-up milestone (2026-12-13): the save memory stop is
    gone. window_pane.esp `create/7` and `lay/1` now save only the part
    of a pane's rectangle that holds other windows (save_memory.esp
    `save_under/6`, and `save_under_laid/7` for lay/1: the windows below
    the pane's own window, or every window for a pane not on the stack,
    such as the coordinator's pop-up menu; TM-225 p10). At the stop the
    pmacs window (1,446 x 281) was laid back with 25,571 words; its under
    is now the debugger windows' part, 490 x 165 dots. menu_2's first
    click selects (raises) the dialogue window, so the script's next
    stage `menu_ll_2` double-clicks again (as `select` and `menu_ll` did
    for the first turn) and the editor's menu (選択メニュー) opens.
    `item_2` chooses それで (USAGE 4.3, after a statement) and `turn_2`
    sends it with RETURN: the dialogue window shows `>>それで.`,
    `[bel(system,それで)]`, `utterances=` `[]` and the next `>>`, and
    every process waits (RUNS-NO-ORACLE: USAGE prints no dialogue; the
    empty utterance list is what the held code gives). Screens
    `utter_6_menu_2.png`, `utter_7_menu_ll_2.png`, `utter_8_item_2.png`,
    `utter_9_turn_2.png`.
  - The pool word forms 8b00 / 8c00 / 9800 were followed for tour##
    tt_belief_system: its constants and dynamic cells lie at the end of
    the class record, not where kl0's read_pool looks (ref/psi3/README.md
    "Tenth milestone"; not laid, a recommendation). The route does not
    read those cells.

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

The comparison's outcome is decided by a printed source (next section).
The held knowledge table (`get_knowledge_level/2`: the
travellers'-cheque `ef`/`pr` rows) is reached only through clause 1.
This suggests that the authors meant `Eval` to be bound. That is
INFERENCE.

## less_than with an unbound operand (2026-12-09)

The owner's question was what blt 66 does with an unbound operand. A
printed source answers it.

- **PRINTED, TM-388 pp.67-68 (PDF pp.79-80).** The section "Unification,
  comparison" lists `X < Y ... less_than(X, Y)` and
  `X > Y ... less_than(Y, X)`. Its "(iv) Comparison of different data
  types" gives the order "(less) undefined variable - atom - integer
  number - floating-point number - vector - string (greater)". It adds
  that the order is "not made on any logical basis but just for
  convenience" and should be avoided. This paragraph sits in the same
  section as the `<` and `>` rows, so it is stated for less_than. The
  old reading (INFERENCE, "stated for the comparison of terms") missed
  page 67.
- **PRINTED, the ESP manual.** program-j.tex:6898 (program-e.tex:7179
  in English) says to avoid comparing different data types, because the
  order has no logical ground. It says "avoid", not "error". The manual
  counts "undefined variable" as a data type (program-e.tex:1180).
- **The held firmware does not decide it, because it was not executed.**
  syspsi LESST (sysidat entry 166) starts at 1028. A non-integer operand
  enters at 102c (the `start | 4` rule, INFERENCE as in
  `ref/psi3/kl0_pu.py`). 102c dereferences a tag-6 operand (call 104a,
  the loop at 104a-104b) and then reaches a table of exits at 1050-105f:
  `call 6c07` (the class-3 trap), `jump 08c3` (fail) and `end`. Which
  exit tags 4 and 5 (KL0's unbound variables, INFERENCE) take depends on
  JMPF c at 104c and on the timing of conditional returns. Both are
  UNKNOWN (`docs/pu_microcode_inference.md` 5a and 6.3). This was a
  scratch read only; no `ref/psi3` pin moved.

**Implemented** in `psi/kl0.py` `Machine._unbound_least`, used by
op_less_than and op_not_less_than (blt 66, 67) before `_ordered`. One
unbound operand with an atom, integer, float, vector or string: the
variable is the less. PRINTED (above). Two unbound variables, or one
with an object (an order TM-388 does not give), still refuse (OURS).
`_ordered` and `_collate` are unchanged, so no other order moved. The
test-and-branch forms f4 and f5 stay integer-only.

Before, kl0 refused: `built-in: less_than on 4 (a slot constant), _G..`.
The outcome is the first of the two options the owner was given (the
"unbound-as-less" scratch run). The second option, unbound-as-greater,
had no source.

On the way, debugger_window flash/1 was added (INTERPOLATED: selector
USAGE fts.esp:80-82 `:flash(standard#output)`, window.md Appendix A;
body OURS, a no-op, because the stand-in draws every write at once).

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
  the stop (re-rendered 2026-12-09: fts2/5's traces down to
  `set_connect_mode 0`).
- `utter_5_repair_turn.png`: `--route repair` (decision (b)), the turn's
  screen at the stop; re-rendered 2026-12-11 at the blt 39 stop (the
  debugger window's tail now shows fts's traces down to
  `set_connect_mode 11`; the shot before was taken at the blt e5 stop);
  re-rendered again 2026-12-11 (F6 eighth milestone) at the new end: the
  situation menu open again over the remade dialogue window, the
  debugger window's tail showing qxt's last m_gen lines. Re-rendered
  2026-12-12 (F6 tenth milestone): the response window (応答文) holds the
  three generated sentences, the dialogue window the next `>>`.
- `utter_6_menu_2.png` to `utter_9_turn_2.png` (window clean-up
  milestone, 2026-12-13): the second menu click, the editor's selection
  menu (選択メニュー) open over the dialogue window after the double
  click, the item それで chosen, and the turn: `>>それで.`,
  `[bel(system,それで)]`, `utterances=`, `[]`, the next `>>`.
- `utter_10_menu_3.png` to `utter_12_turn_3.png` (2026-12-26): USAGE
  4.4, the editor's menu after one double click (the dialogue window is
  still selected), `>>halt.` chosen, and after RETURN `halt system !!`,
  `return debugger` (the debugger's `> Success !!` is in its window,
  under the dialogue window).

## Injections

`python3 tools/inject_run.py tools/injections/utter.json`. The OBSERVED
failed set of each injection is recorded there, under "expect": 18 of 18 caught (2026-12-10; three added 2026-12-09 with less_than and flash/1: unbound_least_off, unbound_greatest, flash_missing; repair_off added 2026-12-10 with the repair route; re-observed after the F6 e5 row, 2026-12-11: float_slot_zero and flash_missing now also fail the repair tests; re-observed after the F6 eighth milestone, 2026-12-11: no_standard_output's OLD text brought to the shell merge's debugger.esp `exec(D, Goal)`; output_end_unused, double_click_passed_over, accessor_writes_nothing and c7_const_other_swapped no longer fail test_repair_stop (the repair route now ends at the same situation-menu idle), float_slot_zero also fails test_repair_output, dynamic_fact_args_from_0 also test_repair_stop, unbound_greatest also test_dialogue; 18 of 18 still caught). Re-observed after the F6 tenth milestone (2026-12-12): ssd_sign_swapped added (test_repair_stop), unbound_greatest also fails test_repair_output; 21 of 21 caught. 2026-12-26: halt_row_missed added (the halt click on the menu's next row, exit), and no_standard_output's OLD brought to debugger.esp's present run/4 (F6-22 had moved `exec`); the table's results are in the json's expect lists. Re-observed 2026-12-26 on 10ceef5e: 22 of 22 caught; the new test_repair_halt fails with every injection that breaks the repair route (test_utter.py's header lists the sets). `lay_saves_whole` was dropped: NOT caught on master 95ab25e5 already, and the repair route's screens are byte-identical with it planted (nothing on the route lays one window over another).
